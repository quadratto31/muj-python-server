import os
import io
import re
import json
import uuid
import html
import base64
import asyncio
import zipfile
from typing import Dict, Any
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, Response, RedirectResponse

TIME_MACHINE_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>VaultGrid Time Machine — Anti-Ransomware & Obnova v čase</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; font-family: 'Inter', sans-serif; background: #050811; color: #f8fafc; padding: 22px 18px 80px; }
    .mono { font-family: 'JetBrains Mono', monospace; }
    .wrap { max-width: 1120px; margin: 0 auto; }
    .top { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; margin-bottom: 18px; }
    .card { background: rgba(13,19,34,0.92); border: 1px solid rgba(255,255,255,0.1); border-radius: 18px; padding: 20px; margin-bottom: 16px; }
    .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
    @media (max-width: 900px) { .grid-2 { grid-template-columns: 1fr; } }
    .btn { display: inline-flex; align-items: center; justify-content: center; gap: 6px; padding: 9px 15px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.14); background: rgba(255,255,255,0.06); color: #fff; font-weight: 600; font-size: 13px; cursor: pointer; text-decoration: none; font-family: inherit; }
    .btn-primary { background: linear-gradient(135deg, #38bdf8, #6366f1); border: none; color: #fff; }
    .btn-ok { background: rgba(16,185,129,0.2); border-color: rgba(16,185,129,0.45); color: #34d399; }
    .btn-danger { background: rgba(239,68,68,0.16); border-color: rgba(239,68,68,0.4); color: #fca5a5; }
    .btn-sm { padding: 6px 10px; font-size: 12px; border-radius: 8px; }
    .pill { display: inline-block; padding: 3px 9px; border-radius: 99px; font-size: 11px; font-weight: 700; background: rgba(56,189,248,0.15); color: #38bdf8; }
    .pill-ok { background: rgba(16,185,129,0.16); color: #34d399; }
    .input, select { width: 100%; padding: 10px 12px; border-radius: 10px; background: #040711; border: 1px solid rgba(255,255,255,0.15); color: #fff; font-size: 13.5px; margin-bottom: 10px; outline: none; font-family: inherit; }
    .row-item { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; padding: 13px 15px; border-radius: 12px; background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08); margin-bottom: 8px; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="top">
      <div>
        <h1 style="margin:0; font-size:25px;">🛡️ VaultGrid Time Machine (Časová kapsle)</h1>
        <div style="color:#94a3b8; font-size:13px; margin-top:4px;">Anti-Ransomware WORM zálohy Windows složek i Cloudu s obnovou v čase na 1 klik</div>
      </div>
      <div style="display:flex; gap:8px;">
        <button class="btn btn-sm" onclick="loadTm()">🔄 Obnovit</button>
        <a class="btn btn-primary btn-sm" href="/">← Dashboard</a>
      </div>
    </div>

    <div class="grid-2">
      <!-- ZÁLOHA SLOŽKY Z WINDOWS PC -->
      <div class="card" style="border-color:rgba(56,189,248,0.4);">
        <span class="pill">WINDOWS PC SNAPSHOT</span>
        <h2 style="margin:10px 0 6px; font-size:18px;">💻 Vytvořit snímek složky z PC</h2>
        <p style="font-size:12.5px; color:#94a3b8; margin-top:0;">Složka se zazipuje a bezpečně uloží mimo PC. Virus ve Windows se k ní nikdy nedostane.</p>
        <form onsubmit="snapPc(event)">
          <select id="tm-pc"></select>
          <select id="tm-preset" onchange="onPresetChange()">
            <option value="DESKTOP">🖥️ Plocha (Desktop)</option>
            <option value="DOCUMENTS">📄 Dokumenty (Documents)</option>
            <option value="CUSTOM">📁 Vlastní cesta na disku...</option>
          </select>
          <input class="input mono" id="tm-custom-path" placeholder="Např. D:\Projekty" style="display:none;">
          <label style="display:flex; align-items:center; gap:8px; font-size:12.5px; margin-bottom:12px; cursor:pointer;">
            <input type="checkbox" id="tm-worm" checked style="width:auto;"> 🔒 Zamknout WORM štítem (nelze smazat)
          </label>
          <button class="btn btn-primary" type="submit" style="width:100%;" id="btn-snap-pc">📸 Vytvořit Časový Snímek PC</button>
        </form>
        <div id="pc-snap-msg" style="font-size:12px; color:#34d399; margin-top:8px;"></div>
      </div>

      <!-- ZÁLOHA CELÉHO CLOUDU (VFS) -->
      <div class="card">
        <span class="pill pill-ok">CLOUD VFS SNAPSHOT</span>
        <h2 style="margin:10px 0 6px; font-size:18px;">☁️ Časový snímek VaultGrid Cloudu</h2>
        <p style="font-size:12.5px; color:#94a3b8; margin-top:0;">Okamžitá kopie všech aktuálních dokumentů, kódů a webů ve tvém VFS do jediného neměnného archivu.</p>
        <button class="btn btn-ok" style="width:100%; padding:13px;" onclick="snapVfs()">⏳ Vytvořit WORM Snímek Cloudu teď</button>
        <div id="vfs-snap-msg" style="font-size:12px; color:#34d399; margin-top:10px;"></div>
      </div>
    </div>

    <!-- ČASOVÁ OSA SNÍMKŮ -->
    <div class="card">
      <h2 style="margin:0 0 12px; font-size:18px;">⏳ Časová osa záloh (Obnova jedním klikem)</h2>
      <div id="snaps-list"></div>
    </div>
  </div>

  <script>
    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    let ONLINE_PCS = [];

    function onPresetChange() {
      document.getElementById('tm-custom-path').style.display =
        document.getElementById('tm-preset').value === 'CUSTOM' ? 'block' : 'none';
    }

    async function loadTm() {
      const r = await fetch('/api/tm/overview');
      if (!r.ok) { location.href = '/'; return; }
      const d = await r.json();

      ONLINE_PCS = d.online_pcs || [];
      const sel = document.getElementById('tm-pc');
      sel.innerHTML = ONLINE_PCS.length
        ? ONLINE_PCS.map(p => `<option value="${esc(p.agent_id)}">🟢 ${esc(p.pc_name)}</option>`).join('')
        : '<option value="">⚪ Žádné PC není online</option>';

      const snaps = d.snapshots || [];
      document.getElementById('snaps-list').innerHTML = snaps.length ? snaps.map(s => `
        <div class="row-item">
          <div>
            ${s.worm_locked ? '<span class="pill pill-ok">🔒 WORM ZAMČENO</span>' : '<span class="pill">ODEMČENO</span>'}
            <strong style="margin-left:6px;">${esc(s.label)}</strong>
            <div style="font-size:12px; color:#94a3b8; margin-top:4px;">
              Zdroj: ${esc(s.source)} • Velikost: ${(s.size_bytes/1024).toFixed(1)} KB • Vytvořeno: ${esc(s.created_at.slice(0,19).replace('T',' '))}
            </div>
          </div>
          <div style="display:flex; gap:6px; flex-wrap:wrap;">
            <a class="btn btn-sm" href="/api/tm/download/${esc(s.id)}">⬇️ Stáhnout .ZIP</a>
            ${s.kind === 'pc' && ONLINE_PCS.length ? `<button class="btn btn-sm btn-primary" onclick="restoreToPc('${esc(s.id)}')">⏪ Obnovit do PC</button>` : ''}
            <button class="btn btn-sm" onclick="toggleWorm('${esc(s.id)}')">${s.worm_locked ? '🔓 Odemknout' : '🔒 Zamknout'}</button>
            ${s.worm_locked ? '' : `<button class="btn btn-sm btn-danger" onclick="delSnap('${esc(s.id)}')">Smazat</button>`}
          </div>
        </div>
      `).join('') : '<div style="color:#94a3b8; font-size:13px;">Zatím žádné časové snímky. Vytvoř první výše!</div>';
    }

    async function snapPc(e) {
      e.preventDefault();
      const aid = document.getElementById('tm-pc').value;
      if (!aid) { alert('Nejprve zapni VaultGrid-Agent.exe na svém PC.'); return; }
      const btn = document.getElementById('btn-snap-pc');
      btn.disabled = true; btn.textContent = '⏳ Balím a přenáším snímek...';
      const r = await fetch('/api/tm/snap-pc', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          agent_id: aid,
          preset: document.getElementById('tm-preset').value,
          custom_path: document.getElementById('tm-custom-path').value.trim(),
          worm_locked: document.getElementById('tm-worm').checked
        })
      });
      const d = await r.json();
      btn.disabled = false; btn.textContent = '📸 Vytvořit Časový Snímek PC';
      if (!r.ok) { alert(d.detail || 'Chyba při vytváření snímku'); return; }
      document.getElementById('pc-snap-msg').textContent = '✅ Snímek složky z PC bezpečně uložen!';
      loadTm();
    }

    async function snapVfs() {
      const r = await fetch('/api/tm/snap-vfs', { method: 'POST' });
      const d = await r.json();
      if (r.ok) {
        document.getElementById('vfs-snap-msg').textContent = `✅ WORM snímek Cloudu uložen (${d.files_count} souborů)!`;
        loadTm();
      }
    }

    async function restoreToPc(id) {
      const aid = document.getElementById('tm-pc').value || ONLINE_PCS[0]?.agent_id;
      if (!aid) { alert('Žádné PC není online.'); return; }
      if (!confirm('Obnovit tento časový snímek na plochu/obnovovací složku vybraného PC?')) return;
      const r = await fetch('/api/tm/restore-pc', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ snapshot_id: id, agent_id: aid })
      });
      const d = await r.json();
      alert(r.ok ? (d.message || 'Obnoveno!') : (d.detail || 'Chyba obnovy'));
    }

    async function toggleWorm(id) {
      await fetch('/api/tm/worm/' + encodeURIComponent(id), { method: 'POST' });
      loadTm();
    }
    async function delSnap(id) {
      await fetch('/api/tm/' + encodeURIComponent(id), { method: 'DELETE' });
      loadTm();
    }

    loadTm();
  </script>
</body>
</html>
"""


def register_time_machine(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    STATE_LOCK = ctx["STATE_LOCK"]
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    save_state = ctx["save_state"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]
    _read_item_bytes = ctx["_read_item_bytes"]
    _upload_blob_with_raid1 = ctx["_upload_blob_with_raid1"]

    STATE.setdefault("tm_snapshots", [])

    async def _pc_rpc(u: Dict[str, Any], agent_id: str, payload: Dict[str, Any], timeout: float = 35.0) -> Dict[str, Any]:
        from app.pc_bridge import PC_AGENTS
        agent = PC_AGENTS.get(agent_id)
        if not agent:
            raise HTTPException(status_code=404, detail="PC není online")
        if u.get("role") not in ("admin", "superadmin") and agent["owner"].lower() != u["username"].lower():
            raise HTTPException(status_code=403)
        req_id = uuid.uuid4().hex[:10]
        fut = asyncio.get_running_loop().create_future()
        agent["pending"][req_id] = fut
        try:
            await agent["ws"].send_text(json.dumps({"req_id": req_id, **payload}))
            return await asyncio.wait_for(fut, timeout=timeout)
        finally:
            agent["pending"].pop(req_id, None)

    @router.get("/timemachine", response_class=HTMLResponse)
    def tm_page(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(TIME_MACHINE_HTML)

    @router.get("/api/tm/overview")
    def tm_overview(request: Request):
        from app.pc_bridge import PC_AGENTS
        u = require_user(request)
        online_pcs = [
            {"agent_id": aid, "pc_name": a["pc_name"]}
            for aid, a in PC_AGENTS.items()
            if u.get("role") in ("admin", "superadmin") or a["owner"].lower() == u["username"].lower()
        ]
        snaps = [
            s for s in STATE.get("tm_snapshots", [])
            if s.get("owner", "").lower() == u["username"].lower() or u.get("role") in ("admin", "superadmin")
        ]
        return {"ok": True, "online_pcs": online_pcs, "snapshots": snaps}

    @router.post("/api/tm/snap-pc")
    async def tm_snap_pc(request: Request):
        import main as _m
        u = require_user(request)
        body = await request.json()
        aid = str(body.get("agent_id") or "")
        preset = str(body.get("preset") or "DESKTOP")
        custom_path = re.sub(r"[\"'`$;&|<>]", "", str(body.get("custom_path") or "").strip())

        if preset == "DESKTOP":
            ps_src = "[Environment]::GetFolderPath('Desktop')"
            label = f"Plocha ({aid.split(':')[-1]})"
        elif preset == "DOCUMENTS":
            ps_src = "[Environment]::GetFolderPath('MyDocuments')"
            label = f"Dokumenty ({aid.split(':')[-1]})"
        else:
            if not custom_path:
                raise HTTPException(status_code=400, detail="Zadej platnou cestu.")
            ps_src = f"'{custom_path}'"
            label = f"{os.path.basename(custom_path) or custom_path} ({aid.split(':')[-1]})"

        sid = f"tm_{uuid.uuid4().hex[:8]}"
        ps_zip = (
            f"$src = {ps_src}; "
            f"$out = Join-Path $env:TEMP '{sid}.zip'; "
            f"if (Test-Path $out) {{ Remove-Item $out -Force }}; "
            f"Compress-Archive -Path (Join-Path $src '*') -DestinationPath $out -Force; "
            f"Write-Output $out"
        )
        res = await _pc_rpc(u, aid, {"cmd": "exec", "command": ps_zip}, timeout=45.0)
        zip_path = (res.get("output") or "").strip().splitlines()[-1] if res.get("output") else ""
        if not zip_path.lower().endswith(".zip"):
            raise HTTPException(status_code=500, detail=f"Nepodařilo se zabalit složku na PC: {res.get('output')}")

        chunks = []
        off = 0
        total = None
        while total is None or off < total:
            ch = await _pc_rpc(u, aid, {"cmd": "read_chunk", "path": zip_path, "offset": off, "length": 1024 * 1024}, timeout=35.0)
            if not ch.get("ok"):
                raise HTTPException(status_code=500, detail="Chyba čtení snímku z PC")
            total = int(ch.get("total_size", 0))
            if total > 35 * 1024 * 1024:
                raise HTTPException(status_code=413, detail="Složka je po zabalení větší než 35 MB (použij menší složku).")
            b = base64.b64decode(ch.get("b64", ""))
            if not b:
                break
            chunks.append(b)
            off += len(b)

        raw = b"".join(chunks)
        blob_dir = getattr(_m, "LOCAL_BLOB_DIR", "/tmp")
        local_fp = os.path.join(blob_dir, f"{sid}.zip")
        with open(local_fp, "wb") as fp:
            fp.write(raw)
        hf_info = _upload_blob_with_raid1(local_fp, sid, f"{sid}.zip", raid1=True)

        snap = {
            "id": sid, "owner": u["username"], "kind": "pc", "label": label,
            "source": aid, "size_bytes": len(raw), "worm_locked": bool(body.get("worm_locked", True)),
            "local_path": local_fp, "hf_repo": hf_info["hf_repo"], "hf_path": hf_info["hf_path"],
            "created_at": now_iso(),
        }
        with STATE_LOCK:
            STATE.setdefault("tm_snapshots", []).insert(0, snap)
        add_audit(u["username"], "TM_SNAP_PC", "INFO", f"Time Machine snímek '{label}' ({len(raw)} B)")
        save_state(STATE, sync_hf=True)
        return {"ok": True, "id": sid}

    @router.post("/api/tm/snap-vfs")
    def tm_snap_vfs(request: Request):
        import main as _m
        u = require_user(request)
        sid = f"tm_{uuid.uuid4().hex[:8]}"
        buf = io.BytesIO()
        cnt = 0
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for f in STATE.get("files", []):
                if f.get("type") == "file" and not f.get("trashed"):
                    try:
                        zf.writestr(f["name"], _read_item_bytes(f))
                        cnt += 1
                    except Exception:
                        continue
        raw = buf.getvalue()
        blob_dir = getattr(_m, "LOCAL_BLOB_DIR", "/tmp")
        local_fp = os.path.join(blob_dir, f"{sid}.zip")
        with open(local_fp, "wb") as fp:
            fp.write(raw)
        hf_info = _upload_blob_with_raid1(local_fp, sid, f"{sid}.zip", raid1=True)

        snap = {
            "id": sid, "owner": u["username"], "kind": "vfs",
            "label": f"VaultGrid Cloud ({cnt} souborů)", "source": "Cloud VFS",
            "size_bytes": len(raw), "worm_locked": True,
            "local_path": local_fp, "hf_repo": hf_info["hf_repo"], "hf_path": hf_info["hf_path"],
            "created_at": now_iso(),
        }
        with STATE_LOCK:
            STATE.setdefault("tm_snapshots", []).insert(0, snap)
        add_audit(u["username"], "TM_SNAP_VFS", "INFO", f"Cloud snímek ({cnt} souborů)")
        save_state(STATE, sync_hf=True)
        return {"ok": True, "id": sid, "files_count": cnt}

    def _load_snap_bytes(snap: Dict[str, Any]) -> bytes:
        import main as _m
        lp = snap.get("local_path")
        if lp and os.path.exists(lp):
            with open(lp, "rb") as fp:
                return fp.read()
        if _m.hf_hub_download and snap.get("hf_repo") and snap.get("hf_path"):
            dl = _m.hf_hub_download(repo_id=snap["hf_repo"], filename=snap["hf_path"], repo_type=_m.HF_REPO_TYPE, token=_m.HF_TOKEN)
            with open(dl, "rb") as fp:
                return fp.read()
        raise HTTPException(status_code=404, detail="Data snímku nenalezena")

    @router.get("/api/tm/download/{sid}")
    def tm_download(sid: str, request: Request):
        u = require_user(request)
        snap = next((s for s in STATE.get("tm_snapshots", []) if s["id"] == sid and (s.get("owner", "").lower() == u["username"].lower() or u.get("role") in ("admin", "superadmin"))), None)
        if not snap:
            raise HTTPException(status_code=404)
        raw = _load_snap_bytes(snap)
        return Response(content=raw, media_type="application/zip", headers={"Content-Disposition": f'attachment; filename="{sid}.zip"'})

    @router.post("/api/tm/restore-pc")
    async def tm_restore_pc(request: Request):
        u = require_user(request)
        body = await request.json()
        sid = str(body.get("snapshot_id") or "")
        aid = str(body.get("agent_id") or "")
        snap = next((s for s in STATE.get("tm_snapshots", []) if s["id"] == sid and s.get("owner", "").lower() == u["username"].lower()), None)
        if not snap:
            raise HTTPException(status_code=404)
        raw = _load_snap_bytes(snap)
        b64 = base64.b64encode(raw).decode("ascii")
        prep = await _pc_rpc(u, aid, {"cmd": "exec", "command": "$d = Join-Path ([Environment]::GetFolderPath('Desktop')) 'VaultGrid_Obnoveno'; New-Item -ItemType Directory -Force -Path $d | Out-Null; Write-Output $d"}, timeout=15.0)
        rdir = (prep.get("output") or "").strip().splitlines()[-1]
        await _pc_rpc(u, aid, {"cmd": "write", "dir_path": rdir, "name": f"{sid}.zip", "b64": b64}, timeout=35.0)
        await _pc_rpc(u, aid, {"cmd": "exec", "command": f"Expand-Archive -Path '{rdir}\\{sid}.zip' -DestinationPath '{rdir}\\{sid}' -Force"}, timeout=35.0)
        add_audit(u["username"], "TM_RESTORE", "WARN", f"Obnoven snímek {sid} do {aid}")
        return {"ok": True, "message": f"✅ Snímek bezpečně rozbalen na Plochu PC do složky VaultGrid_Obnoveno\\{sid}!"}

    @router.post("/api/tm/worm/{sid}")
    def tm_toggle_worm(sid: str, request: Request):
        u = require_user(request)
        with STATE_LOCK:
            snap = next((s for s in STATE.get("tm_snapshots", []) if s["id"] == sid and s.get("owner", "").lower() == u["username"].lower()), None)
            if snap:
                snap["worm_locked"] = not bool(snap.get("worm_locked"))
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    @router.delete("/api/tm/{sid}")
    def tm_delete(sid: str, request: Request):
        u = require_user(request)
        with STATE_LOCK:
            snap = next((s for s in STATE.get("tm_snapshots", []) if s["id"] == sid and s.get("owner", "").lower() == u["username"].lower()), None)
            if not snap:
                raise HTTPException(status_code=404)
            if snap.get("worm_locked"):
                raise HTTPException(status_code=403, detail="Snímek je chráněn zámkem WORM! Nejprve ho odemkni.")
            STATE["tm_snapshots"] = [s for s in STATE["tm_snapshots"] if s["id"] != sid]
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    app.include_router(router)
