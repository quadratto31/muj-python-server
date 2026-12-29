import json
import uuid
import sqlite3
from typing import Dict, Any, List
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse


SUSPICIOUS_EXTS = (".locked", ".enc", ".crypt", ".wannacry", ".ryuk", ".lockbit")


def register_time_machine(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    STATE_LOCK = ctx["STATE_LOCK"]
    require_user = ctx["require_user"]
    save_state = ctx["save_state"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]

    STATE.setdefault("tm_canary", {"armed": True, "triggered": False, "last_check": "", "reason": ""})

    def _get_conn() -> sqlite3.Connection:
        import os
        node_id = ctx["NODE_ID"]
        data_dir = os.getenv("DATA_DIR", "/data")
        if not os.path.isdir(data_dir) or not os.access(data_dir, os.W_OK):
            data_dir = "/tmp"
        db_path = os.path.join(data_dir, f"vaultgrid_ultra_{node_id}.db")
        conn = sqlite3.connect(db_path, timeout=15, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tm_snapshots (
                id TEXT PRIMARY KEY,
                owner TEXT NOT NULL,
                label TEXT NOT NULL,
                source TEXT NOT NULL,
                files_json TEXT NOT NULL,
                total_bytes INTEGER DEFAULT 0,
                worm_locked INTEGER DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)
        conn.commit()
        return conn

    def _lock_all_snapshots_worm(conn: sqlite3.Connection) -> int:
        cur = conn.execute("UPDATE tm_snapshots SET worm_locked = 1 WHERE worm_locked = 0")
        conn.commit()
        return cur.rowcount

    @router.post("/api/tm/snapshot")
    async def tm_create_snapshot(request: Request):
        u = require_user(request)
        body = await request.json()
        label = (body.get("label") or f"Snapshot {now_iso()[:16]}").strip()
        source = (body.get("source") or "vfs").strip()
        worm = 1 if body.get("worm_locked") else 0

        if source == "vfs":
            files = [
                {
                    "id": f["id"],
                    "name": f["name"],
                    "parent_id": f.get("parent_id"),
                    "size_bytes": int(f.get("size_bytes", 0)),
                    "type": f["type"],
                }
                for f in STATE.get("files", [])
                if not f.get("trashed")
            ]
        else:
            files = body.get("files", [])

        tot = sum(int(x.get("size_bytes", 0)) for x in files)
        sid = f"snap_{uuid.uuid4().hex[:10]}"
        with _get_conn() as conn:
            conn.execute(
                "INSERT INTO tm_snapshots (id, owner, label, source, files_json, total_bytes, worm_locked, created_at) VALUES (?,?,?,?,?,?,?,?)",
                (sid, u["username"], label, source, json.dumps(files, ensure_ascii=False), tot, worm, now_iso()),
            )
            conn.commit()
        add_audit(u["username"], "TM_SNAPSHOT", "INFO", f"Time Machine snímek '{label}' ({len(files)} položek)")
        return {"ok": True, "id": sid, "count": len(files), "total_bytes": tot}

    @router.get("/api/tm/snapshots")
    def tm_list_snapshots(request: Request):
        require_user(request)
        with _get_conn() as conn:
            rows = conn.execute("SELECT id, owner, label, source, total_bytes, worm_locked, created_at, files_json FROM tm_snapshots ORDER BY created_at DESC LIMIT 60").fetchall()
        out = []
        for r in rows:
            try:
                cnt = len(json.loads(r["files_json"]))
            except Exception:
                cnt = 0
            out.append({
                "id": r["id"],
                "owner": r["owner"],
                "label": r["label"],
                "source": r["source"],
                "total_bytes": r["total_bytes"],
                "worm_locked": bool(r["worm_locked"]),
                "files_count": cnt,
                "created_at": r["created_at"],
            })
        return {"ok": True, "snapshots": out, "canary": STATE.get("tm_canary", {})}

    @router.get("/api/tm/diff/{snap_id}")
    def tm_diff_snapshot(snap_id: str, request: Request):
        require_user(request)
        with _get_conn() as conn:
            row = conn.execute("SELECT * FROM tm_snapshots WHERE id=?", (snap_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Snímek nenalezen")
        snap_files = json.loads(row["files_json"])
        snap_by_id = {x["id"]: x for x in snap_files if x.get("id")}
        live_by_id = {f["id"]: f for f in STATE.get("files", []) if not f.get("trashed")}

        missing_in_live = [x for fid, x in snap_by_id.items() if fid not in live_by_id]
        added_since = [
            {"id": f["id"], "name": f["name"], "size_bytes": int(f.get("size_bytes", 0)), "type": f["type"]}
            for fid, f in live_by_id.items() if fid not in snap_by_id
        ]
        changed = [
            {
                "id": fid,
                "name": x["name"],
                "snap_bytes": int(x.get("size_bytes", 0)),
                "live_bytes": int(live_by_id[fid].get("size_bytes", 0)),
            }
            for fid, x in snap_by_id.items()
            if fid in live_by_id and int(x.get("size_bytes", 0)) != int(live_by_id[fid].get("size_bytes", 0))
        ]
        return {
            "ok": True,
            "label": row["label"],
            "missing": missing_in_live,
            "added": added_since,
            "changed": changed,
            "files": snap_files[:200],
        }

    @router.post("/api/tm/restore-file/{snap_id}")
    async def tm_restore_single(snap_id: str, request: Request):
        u = require_user(request)
        body = await request.json()
        target_fid = str(body.get("file_id") or "").strip()
        with _get_conn() as conn:
            row = conn.execute("SELECT * FROM tm_snapshots WHERE id=?", (snap_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Snímek nenalezen")
        snap_files = json.loads(row["files_json"])
        sf = next((x for x in snap_files if x.get("id") == target_fid), None)
        if not sf:
            raise HTTPException(status_code=404, detail="Soubor nebyl ve snímku nalezen")

        existing = next((f for f in STATE.get("files", []) if f["id"] == target_fid), None)
        with STATE_LOCK:
            if existing:
                existing["trashed"] = False
                existing["updated_at"] = now_iso()
            else:
                STATE["files"].append({
                    "id": sf["id"],
                    "name": sf["name"],
                    "type": sf.get("type", "file"),
                    "parent_id": sf.get("parent_id"),
                    "size_bytes": sf.get("size_bytes", 0),
                    "trashed": False,
                    "acl": "private",
                    "created_at": now_iso(),
                    "updated_at": now_iso(),
                })
        save_state(STATE, sync_hf=True)
        add_audit(u["username"], "TM_RESTORE_FILE", "INFO", f"Obnoven soubor '{sf['name']}' ze snímku '{row['label']}'")
        return {"ok": True, "name": sf["name"]}

    @router.post("/api/tm/restore/{snap_id}")
    def tm_restore_snapshot(snap_id: str, request: Request):
        u = require_user(request)
        with _get_conn() as conn:
            row = conn.execute("SELECT * FROM tm_snapshots WHERE id=?", (snap_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Snímek nenalezen")

        snap_files = json.loads(row["files_json"])
        snap_ids = {f["id"] for f in snap_files}
        restored = 0
        with STATE_LOCK:
            for f in STATE.get("files", []):
                if f["id"] in snap_ids and f.get("trashed"):
                    f["trashed"] = False
                    f["updated_at"] = now_iso()
                    restored += 1
            live_ids = {f["id"] for f in STATE.get("files", [])}
            for sf in snap_files:
                if sf["id"] not in live_ids:
                    STATE["files"].append({
                        "id": sf["id"],
                        "name": sf["name"],
                        "type": sf.get("type", "file"),
                        "parent_id": sf.get("parent_id"),
                        "size_bytes": sf.get("size_bytes", 0),
                        "trashed": False,
                        "acl": "private",
                        "created_at": now_iso(),
                        "updated_at": now_iso(),
                    })
                    restored += 1
        save_state(STATE, sync_hf=True)
        add_audit(u["username"], "TM_RESTORE", "WARN", f"Obnoveno {restored} položek ze snímku '{row['label']}'")
        return {"ok": True, "restored": restored, "label": row["label"]}

    @router.post("/api/tm/worm/{snap_id}")
    def tm_lock_worm(snap_id: str, request: Request):
        u = require_user(request)
        with _get_conn() as conn:
            conn.execute("UPDATE tm_snapshots SET worm_locked=1 WHERE id=?", (snap_id,))
            conn.commit()
        add_audit(u["username"], "TM_WORM_LOCK", "INFO", f"Snímek {snap_id} uzamčen proti smazání (WORM)")
        return {"ok": True}

    @router.delete("/api/tm/snapshot/{snap_id}")
    def tm_delete_snapshot(snap_id: str, request: Request):
        require_user(request)
        with _get_conn() as conn:
            row = conn.execute("SELECT worm_locked FROM tm_snapshots WHERE id=?", (snap_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404)
            if row["worm_locked"]:
                raise HTTPException(status_code=403, detail="WORM ochrana: Snímek je neměnný a nelze jej smazat!")
            conn.execute("DELETE FROM tm_snapshots WHERE id=?", (snap_id,))
            conn.commit()
        return {"ok": True}

    # ==================== RANSOMWARE CANARY SHIELD ====================
    @router.post("/api/tm/canary/arm")
    async def tm_canary_arm(request: Request):
        u = require_user(request)
        body = await request.json()
        armed = bool(body.get("armed", True))
        with STATE_LOCK:
            STATE["tm_canary"] = {"armed": armed, "triggered": False, "last_check": now_iso(), "reason": ""}
        add_audit(u["username"], "TM_CANARY", "INFO", f"Ransomware Canary Shield {'aktivován' if armed else 'vypnut'}")
        return {"ok": True, "canary": STATE["tm_canary"]}

    @router.post("/api/tm/canary/check")
    def tm_canary_check(request: Request):
        u = require_user(request)
        suspicious = [
            f["name"] for f in STATE.get("files", [])
            if not f.get("trashed") and str(f.get("name", "")).lower().endswith(SUSPICIOUS_EXTS)
        ]
        trashed_recent = len([f for f in STATE.get("files", []) if f.get("trashed")])
        reason = ""
        if suspicious:
            reason = f"Detekovány podezřelé zašifrované soubory: {', '.join(suspicious[:5])}"
        elif trashed_recent > 100:
            reason = f"Podezřelé hromadné mazání ({trashed_recent} položek v koši)"

        locked_cnt = 0
        if reason:
            with _get_conn() as conn:
                locked_cnt = _lock_all_snapshots_worm(conn)
            with STATE_LOCK:
                STATE["tm_canary"] = {"armed": True, "triggered": True, "last_check": now_iso(), "reason": reason}
            add_audit(u["username"], "CANARY_ALERT", "ALERT", f"{reason} — WORM zamkl {locked_cnt} snímků")
        else:
            with STATE_LOCK:
                STATE["tm_canary"]["last_check"] = now_iso()
                STATE["tm_canary"]["triggered"] = False
                STATE["tm_canary"]["reason"] = ""
        return {"ok": True, "canary": STATE["tm_canary"], "worm_locked_now": locked_cnt}

    @router.get("/timemachine", response_class=HTMLResponse)
    def tm_page(request: Request):
        require_user(request)
        return HTMLResponse(TIME_MACHINE_HTML)

    app.include_router(router)


TIME_MACHINE_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>VaultTime Machine — WORM & Ransomware Canary Shield</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@500;600;700;800&family=JetBrains+Mono:wght@500;600&display=swap" rel="stylesheet">
  <style>
    :root { --bg:#05070C; --card:rgba(13,18,30,0.92); --border:rgba(255,255,255,0.09); --text:#f8fafc; --muted:#94a3b8; --accent:#38bdf8; --ok:#22c55e; --bad:#ef4444; --warn:#f59e0b; }
    * { box-sizing:border-box; }
    body { margin:0; font-family:Inter,system-ui,sans-serif; background:var(--bg); color:var(--text); padding:24px; }
    .mono { font-family:'JetBrains Mono', monospace; font-variant-numeric:tabular-nums; }
    .wrap { max-width:1100px; margin:0 auto; }
    .card { background:var(--card); border:1px solid var(--border); border-radius:18px; padding:20px; margin-bottom:16px; }
    .btn { padding:8px 13px; border-radius:9px; border:1px solid var(--border); background:rgba(255,255,255,0.06); color:#fff; font-weight:700; font-size:12px; cursor:pointer; text-decoration:none; display:inline-flex; align-items:center; gap:5px; }
    .btn-ok { background:linear-gradient(135deg,#22c55e,#10b981); color:#031108; border:none; }
    .btn-pri { background:linear-gradient(135deg,#38bdf8,#6366f1); border:none; }
    .btn-warn { background:rgba(245,158,11,0.16); color:#fbbf24; border-color:rgba(245,158,11,0.4); }
    .btn-bad { background:rgba(239,68,68,0.16); color:#fca5a5; border-color:rgba(239,68,68,0.35); }
    .inp { padding:9px 12px; border-radius:9px; background:#03050a; border:1px solid var(--border); color:#fff; font-size:13px; }
    .pill { padding:3px 9px; border-radius:99px; font-size:10.5px; font-weight:700; background:rgba(34,197,94,0.15); color:var(--ok); }
    .pill.warn { background:rgba(245,158,11,0.15); color:var(--warn); }
    .pill.bad { background:rgba(239,68,68,0.18); color:#fca5a5; }
    .modal-bg { position:fixed; inset:0; background:rgba(2,4,10,0.82); backdrop-filter:blur(10px); display:none; place-items:center; z-index:100; padding:16px; }
    .modal { width:min(760px,95vw); max-height:85vh; overflow:auto; background:#0d121e; border:1px solid var(--border); border-radius:18px; padding:22px; }
  </style>
</head>
<body>
  <div class="wrap">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:18px; flex-wrap:wrap; gap:10px;">
      <div>
        <h2 style="margin:0; font-size:22px;">VaultTime Machine • WORM & Canary Shield</h2>
        <div style="font-size:12.5px; color:var(--muted);">Neměnné časové snímky, porovnání změn (Diff) a ochrana před ransomwarem</div>
      </div>
      <a class="btn btn-pri" href="/">← Zpět do OS</a>
    </div>

    <div class="card" id="canary-card" style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;">
      <div>
        <div style="display:flex; align-items:center; gap:8px;">
          <strong>Ransomware Canary Shield</strong>
          <span class="pill" id="can-pill">STRÁŽCE AKTIVNÍ</span>
        </div>
        <div id="can-desc" style="font-size:12px; color:var(--muted); margin-top:4px;">Kontroluje podezřelé koncovky a hromadné mazání. Při útoku automaticky uzamkne zálohy do WORM.</div>
      </div>
      <div style="display:flex; gap:8px;">
        <button class="btn btn-pri" onclick="checkCanary()">Spustit kontrolu teď</button>
        <button class="btn" onclick="armCanary(true)">Reset / Aktivovat</button>
      </div>
    </div>

    <div class="card" style="display:flex; gap:10px; flex-wrap:wrap; align-items:center;">
      <input class="inp" id="tm-lbl" placeholder="Název snímku (např. Před aktualizací)" style="flex:1; min-width:220px;">
      <label style="font-size:12.5px; display:flex; align-items:center; gap:6px; cursor:pointer;"><input type="checkbox" id="tm-worm"> Rovnou uzamknout WORM</label>
      <button class="btn btn-ok" onclick="mkSnap()">+ Vytvořit časový snímek</button>
    </div>

    <div class="card" id="tm-list">Načítám...</div>
  </div>

  <div class="modal-bg" id="diff-bg" onclick="if(event.target===this)this.style.display='none'">
    <div class="modal" id="diff-box"></div>
  </div>

  <script>
    function esc(s) { return String(s||'').replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    function fmtB(n) { return (n / (1024*1024)).toFixed(2) + ' MB'; }

    async function load() {
      const d = await (await fetch('/api/tm/snapshots')).json();
      const c = d.canary || {};
      const cp = document.getElementById('can-pill');
      const cd = document.getElementById('can-desc');
      if (c.triggered) {
        cp.textContent = 'POPLACH — WORM ZAMČENO'; cp.className = 'pill bad';
        cd.textContent = c.reason || 'Detekována podezřelá aktivita!';
      } else {
        cp.textContent = c.armed ? 'STRÁŽCE AKTIVNÍ' : 'POZASTAVENO';
        cp.className = c.armed ? 'pill' : 'pill warn';
        cd.textContent = 'Poslední kontrola: ' + (c.last_check ? c.last_check.slice(0,19).replace('T',' ') : 'zatím neproběhla');
      }

      document.getElementById('tm-list').innerHTML = (d.snapshots || []).map(s => `
        <div style="display:flex; justify-content:space-between; align-items:center; padding:12px; border:1px solid var(--border); border-radius:12px; margin-bottom:8px; flex-wrap:wrap; gap:10px;">
          <div>
            <strong>${esc(s.label)}</strong>
            ${s.worm_locked ? '<span class="pill warn" style="margin-left:6px;">WORM ZAMČENO</span>' : '<span class="pill" style="margin-left:6px;">Standard</span>'}
            <div class="mono" style="font-size:11.5px; color:var(--muted); margin-top:4px;">${esc(s.created_at.slice(0,19).replace('T',' '))} • ${s.files_count} položek • ${fmtB(s.total_bytes)}</div>
          </div>
          <div style="display:flex; gap:6px; flex-wrap:wrap;">
            <button class="btn" onclick="inspectDiff('${esc(s.id)}')">Porovnat změny (Diff)</button>
            <button class="btn btn-pri" onclick="restoreSnap('${esc(s.id)}')">Obnovit vše</button>
            ${s.worm_locked ? '' : `<button class="btn btn-warn" onclick="wormLock('${esc(s.id)}')">Zamknout WORM</button>`}
            ${s.worm_locked ? '' : `<button class="btn btn-bad" onclick="delSnap('${esc(s.id)}')">Smazat</button>`}
          </div>
        </div>
      `).join('') || '<div style="color:var(--muted);">Zatím žádné snímky.</div>';
    }

    async function inspectDiff(id) {
      const d = await (await fetch('/api/tm/diff/' + encodeURIComponent(id))).json();
      const box = document.getElementById('diff-box');
      const missHtml = (d.missing || []).map(f => `
        <div style="display:flex;justify-content:space-between;align-items:center;padding:6px 8px;border-bottom:1px solid var(--border);">
          <span style="color:#fca5a5;">Smazáno od snímku: <strong>${esc(f.name)}</strong></span>
          <button class="btn btn-ok" style="padding:4px 9px;font-size:11px;" onclick="restoreOne('${esc(id)}','${esc(f.id)}')">Obnovit jen tento</button>
        </div>`).join('') || '<div style="color:var(--muted);font-size:12px;">Žádné smazané soubory od tohoto snímku.</div>';
      const chgHtml = (d.changed || []).map(f => `<div style="padding:5px 8px;font-size:12px;">Změněno: <strong>${esc(f.name)}</strong> (${fmtB(f.snap_bytes)} → ${fmtB(f.live_bytes)})</div>`).join('');
      const allHtml = (d.files || []).slice(0, 40).map(f => `
        <div style="display:flex;justify-content:space-between;align-items:center;padding:5px 8px;border-bottom:1px solid var(--border);font-size:12px;">
          <span>${esc(f.name)}</span>
          <button class="btn" style="padding:3px 8px;font-size:11px;" onclick="restoreOne('${esc(id)}','${esc(f.id)}')">Obnovit</button>
        </div>`).join('');

      box.innerHTML = `<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
          <h3 style="margin:0;">Diff & Soubory: ${esc(d.label)}</h3>
          <button class="btn" onclick="document.getElementById('diff-bg').style.display='none'">Zavřít</button>
        </div>
        <div style="margin-bottom:12px;"><strong>Chybějící / smazané soubory (${(d.missing||[]).length}):</strong>${missHtml}</div>
        ${chgHtml ? `<div style="margin-bottom:12px;"><strong>Změněné velikosti:</strong>${chgHtml}</div>` : ''}
        <div><strong>Obsah snímku (ukázka):</strong><div style="max-height:220px;overflow:auto;border:1px solid var(--border);border-radius:10px;margin-top:6px;">${allHtml}</div></div>`;
      document.getElementById('diff-bg').style.display = 'grid';
    }

    async function restoreOne(snapId, fileId) {
      const r = await fetch('/api/tm/restore-file/' + encodeURIComponent(snapId), { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({file_id: fileId}) });
      if (r.ok) { const d = await r.json(); alert('Obnoveno: ' + d.name); }
    }
    async function mkSnap() {
      await fetch('/api/tm/snapshot', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({label:document.getElementById('tm-lbl').value, worm_locked:document.getElementById('tm-worm').checked}) });
      document.getElementById('tm-lbl').value = ''; load();
    }
    async function restoreSnap(id) {
      if (!confirm('Obnovit všechny soubory z tohoto snímku?')) return;
      const d = await (await fetch('/api/tm/restore/' + id, { method:'POST' })).json();
      alert('Obnoveno položek: ' + d.restored); load();
    }
    async function wormLock(id) { await fetch('/api/tm/worm/' + id, { method:'POST' }); load(); }
    async function delSnap(id) {
      const r = await fetch('/api/tm/snapshot/' + id, { method:'DELETE' });
      if (!r.ok) alert((await r.json()).detail);
      load();
    }
    async function checkCanary() { await fetch('/api/tm/canary/check', { method:'POST' }); load(); }
    async function armCanary(flag) { await fetch('/api/tm/canary/arm', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({armed:flag}) }); load(); }
    load();
  </script>
</body>
</html>
"""
