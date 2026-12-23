import os
import re
import json
import uuid
import math
import html
import base64
import asyncio
import secrets
import hashlib
from typing import Dict, Any, List
from fastapi import APIRouter, Request, HTTPException, UploadFile, File, Form
from fastapi.responses import HTMLResponse, Response, RedirectResponse

VAULTSWARM_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>VaultSwarm — Decentralizovaný Cloud Přátel (0 Kč)</title>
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
    .btn-sm { padding: 6px 10px; font-size: 12px; border-radius: 8px; }
    .pill { display: inline-block; padding: 3px 9px; border-radius: 99px; font-size: 11px; font-weight: 700; background: rgba(56,189,248,0.15); color: #38bdf8; }
    .pill-ok { background: rgba(16,185,129,0.16); color: #34d399; }
    .input, select { width: 100%; padding: 10px 12px; border-radius: 10px; background: #040711; border: 1px solid rgba(255,255,255,0.15); color: #fff; font-size: 13.5px; margin-bottom: 10px; outline: none; font-family: inherit; }
    .row-item { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; padding: 12px 14px; border-radius: 12px; background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08); margin-bottom: 8px; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="top">
      <div>
        <h1 style="margin:0; font-size:25px;">🌐 VaultSwarm — Decentralizovaný Cloud Přátel</h1>
        <div style="color:#94a3b8; font-size:13px; margin-top:4px;">Šifrované rozdělení souborů na disky přátel a rodiny (Zero-Knowledge Sharding, 0 Kč)</div>
      </div>
      <div style="display:flex; gap:8px;">
        <button class="btn btn-sm" onclick="loadSwarm()">🔄 Obnovit síť</button>
        <a class="btn btn-primary btn-sm" href="/">← Dashboard</a>
      </div>
    </div>

    <div class="grid-2">
      <!-- KRUH PŘÁTEL -->
      <div class="card" style="border-color:rgba(56,189,248,0.4);">
        <span class="pill">1. TVŮJ SWARM KRUH</span>
        <h2 style="margin:10px 0 6px; font-size:18px;">Připojit nebo založit kruh přátel</h2>
        <div id="circle-info" style="margin-bottom:12px;"></div>

        <form onsubmit="createCircle(event)" style="margin-bottom:12px;">
          <div style="display:flex; gap:8px;">
            <input class="input" id="c-name" placeholder="Název nového kruhu (např. Rodina)" style="margin:0; flex:1;" required>
            <button class="btn btn-primary" type="submit">Založit kruh</button>
          </div>
        </form>

        <form onsubmit="joinCircle(event)">
          <div style="display:flex; gap:8px;">
            <input class="input mono" id="c-code" placeholder="Kód kruhu od kamaráda (SWARM-XXXX)" style="margin:0; flex:1;" required>
            <button class="btn btn-ok" type="submit">Připojit se</button>
          </div>
        </form>
      </div>

      <!-- NAHRÁNÍ SOUBORU DO ROJE -->
      <div class="card">
        <span class="pill pill-ok">2. ŠIFROVANÉ ROZSEJUTÍ DO ROJE</span>
        <h2 style="margin:10px 0 6px; font-size:18px;">Nahrát soubor do VaultSwarmu</h2>
        <p style="font-size:12.5px; color:#94a3b8; margin-top:0;">Soubor se zašifruje tvým heslem, rozdělí na kousky a uloží na online počítače v tvém kruhu (nikdo jiný obsah nepřečte).</p>
        <form onsubmit="uploadSwarm(event)">
          <input class="input" id="sw-pass" type="password" placeholder="Tvoje šifrovací heslo VaultSwarm (zapamatuj si ho!)" required minlength="4">
          <input class="input" id="sw-file" type="file" required>
          <button class="btn btn-primary" type="submit" style="width:100%;" id="sw-up-btn">🌐 Zašifrovat & Rozdělit do sítě</button>
        </form>
        <div id="sw-msg" style="font-size:12.5px; color:#34d399; margin-top:8px;"></div>
      </div>
    </div>

    <!-- UZLY V KRUHU -->
    <div class="card">
      <h2 style="margin:0 0 10px; font-size:18px;">🖥️ Online uzly připravené ukládat šifrované shardy</h2>
      <div id="nodes-list"></div>
    </div>

    <!-- ULOŽENÉ SOUBORY VE SWARMU -->
    <div class="card">
      <h2 style="margin:0 0 10px; font-size:18px;">📦 Tvé soubory uložené v síti VaultSwarm</h2>
      <div id="files-list"></div>
    </div>
  </div>

  <script>
    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }

    async function loadSwarm() {
      const r = await fetch('/api/swarm/status');
      if (!r.ok) { location.href = '/'; return; }
      const d = await r.json();

      const ci = document.getElementById('circle-info');
      if (d.circle) {
        ci.innerHTML = `<div style="padding:12px; border-radius:12px; background:rgba(16,185,129,0.1); border:1px solid rgba(16,185,129,0.35);">
          <strong>🌐 Aktivní kruh: ${esc(d.circle.name)}</strong><br>
          <span style="font-size:12.5px; color:#cbd5e1;">Kód pro pozvání přátel: <strong class="mono" style="color:#38bdf8;">${esc(d.circle.code)}</strong> • Členů: ${d.circle.members.length}</span>
        </div>`;
      } else {
        ci.innerHTML = '<div style="color:#94a3b8; font-size:13px;">Zatím nejsi v žádném kruhu. Založ nový nebo vlož kód od přítele!</div>';
      }

      const nodes = d.nodes || [];
      document.getElementById('nodes-list').innerHTML = nodes.length ? nodes.map(n => `
        <div class="row-item">
          <div><strong>🟢 ${esc(n.pc_name)}</strong> <span class="pill">${esc(n.owner)}</span></div>
          <span class="mono" style="font-size:12px; color:#34d399;">ONLINE PRO SHARDY</span>
        </div>
      `).join('') : '<div style="color:#94a3b8; font-size:13px;">Žádné PC v kruhu není online (shardy se bezpečně uloží do lokální Swarm cache serveru, dokud se PC nepřipojí).</div>';

      const files = d.files || [];
      document.getElementById('files-list').innerHTML = files.length ? files.map(f => `
        <div class="row-item">
          <div>
            <strong>🔐 ${esc(f.name)}</strong>
            <div style="font-size:12px; color:#94a3b8; margin-top:3px;">Velikost: ${(f.size_bytes/1024).toFixed(1)} KB • Rozděleno na <strong>${f.shards.length} šifrovaných shardů</strong> • ${esc(f.created_at.slice(0,16).replace('T',' '))}</div>
          </div>
          <button class="btn btn-sm btn-primary" onclick="restoreFile('${esc(f.id)}', '${esc(f.name)}')">⬇️ Složit & Dešifrovat</button>
        </div>
      `).join('') : '<div style="color:#94a3b8; font-size:13px;">Ve VaultSwarmu zatím nemáš žádné soubory.</div>';
    }

    async function createCircle(e) {
      e.preventDefault();
      await fetch('/api/swarm/circle/create', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ name: document.getElementById('c-name').value.trim() })
      });
      document.getElementById('c-name').value = '';
      loadSwarm();
    }

    async function joinCircle(e) {
      e.preventDefault();
      const r = await fetch('/api/swarm/circle/join', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ code: document.getElementById('c-code').value.trim() })
      });
      const d = await r.json();
      if (!r.ok) { alert(d.detail || 'Kruh nenalezen'); return; }
      document.getElementById('c-code').value = '';
      loadSwarm();
    }

    async function uploadSwarm(e) {
      e.preventDefault();
      const fileInp = document.getElementById('sw-file');
      const pass = document.getElementById('sw-pass').value;
      if (!fileInp.files.length) return;
      const btn = document.getElementById('sw-up-btn');
      btn.disabled = true; btn.textContent = '⏳ Šifruji a rozesílám shardy...';
      const fd = new FormData();
      fd.append('password', pass);
      fd.append('file', fileInp.files[0]);
      const r = await fetch('/api/swarm/upload', { method: 'POST', body: fd });
      const d = await r.json();
      btn.disabled = false; btn.textContent = '🌐 Zašifrovat & Rozdělit do sítě';
      if (!r.ok) { alert(d.detail || 'Chyba uploadu'); return; }
      document.getElementById('sw-msg').textContent = `✅ Soubor rozdělen na ${d.shards_count} šifrovaných kusů a rozeslán do sítě!`;
      fileInp.value = '';
      loadSwarm();
    }

    async function restoreFile(id, name) {
      const pass = prompt('Zadej své šifrovací heslo VaultSwarm pro složení souboru "' + name + '":');
      if (!pass) return;
      const r = await fetch('/api/swarm/restore', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ file_id: id, password: pass })
      });
      if (!r.ok) {
        const d = await r.json().catch(() => ({}));
        alert(d.detail || 'Chyba dešifrování (špatné heslo nebo chybějící uzel)');
        return;
      }
      const blob = await r.blob();
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = name;
      a.click();
    }

    loadSwarm();
  </script>
</body>
</html>
"""


def register_vaultswarm(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    STATE_LOCK = ctx["STATE_LOCK"]
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    save_state = ctx["save_state"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]

    STATE.setdefault("swarm_circles", {})
    STATE.setdefault("swarm_files", [])

    def _get_user_circle(username: str):
        uname = username.lower()
        return next((c for c in STATE.get("swarm_circles", {}).values() if uname in [m.lower() for m in c.get("members", [])]), None)

    async def _pc_rpc(agent: Dict[str, Any], payload: Dict[str, Any], timeout: float = 20.0) -> Dict[str, Any]:
        req_id = uuid.uuid4().hex[:10]
        fut = asyncio.get_running_loop().create_future()
        agent["pending"][req_id] = fut
        try:
            await agent["ws"].send_text(json.dumps({"req_id": req_id, **payload}))
            return await asyncio.wait_for(fut, timeout=timeout)
        finally:
            agent["pending"].pop(req_id, None)

    @router.get("/swarm", response_class=HTMLResponse)
    def swarm_page(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(VAULTSWARM_HTML)

    @router.get("/api/swarm/status")
    def swarm_status(request: Request):
        from app.pc_bridge import PC_AGENTS
        u = require_user(request)
        circle = _get_user_circle(u["username"])
        members_low = set(m.lower() for m in (circle.get("members", []) if circle else [u["username"]]))
        nodes = [
            {"agent_id": aid, "owner": a["owner"], "pc_name": a["pc_name"]}
            for aid, a in PC_AGENTS.items()
            if a["owner"].lower() in members_low
        ]
        my_files = [
            f for f in STATE.get("swarm_files", [])
            if f.get("owner", "").lower() == u["username"].lower()
        ]
        return {"ok": True, "circle": circle, "nodes": nodes, "files": my_files}

    @router.post("/api/swarm/circle/create")
    async def swarm_create_circle(request: Request):
        u = require_user(request)
        name = str((await request.json()).get("name") or "Můj Roj").strip()[:60]
        code = f"SWARM-{secrets.token_hex(2).upper()}"
        with STATE_LOCK:
            STATE.setdefault("swarm_circles", {})[code] = {
                "code": code,
                "name": name,
                "creator": u["username"],
                "members": [u["username"]],
                "created_at": now_iso(),
            }
        save_state(STATE, sync_hf=True)
        return {"ok": True, "code": code}

    @router.post("/api/swarm/circle/join")
    async def swarm_join_circle(request: Request):
        u = require_user(request)
        code = str((await request.json()).get("code") or "").strip().upper()
        with STATE_LOCK:
            circle = STATE.get("swarm_circles", {}).get(code)
            if not circle:
                raise HTTPException(status_code=404, detail="Kruh s tímto kódem neexistuje.")
            if u["username"].lower() not in [m.lower() for m in circle["members"]]:
                circle["members"].append(u["username"])
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    @router.post("/api/swarm/upload")
    async def swarm_upload(request: Request, password: str = Form(...), file: UploadFile = File(...)):
        import main as _m
        from app.pc_bridge import PC_AGENTS
        u = require_user(request)
        raw = await file.read()
        if len(raw) > 25 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="Max velikost souboru přes webové rozdělení je 25 MB.")

        enc_fn = getattr(_m, "vaultcrypt_encrypt")
        encrypted_blob = enc_fn(raw, password)

        circle = _get_user_circle(u["username"])
        members_low = set(m.lower() for m in (circle.get("members", []) if circle else [u["username"]]))
        online_agents = [a for a in PC_AGENTS.values() if a["owner"].lower() in members_low]

        n_shards = max(2, min(4, len(online_agents) if online_agents else 2))
        chunk_size = math.ceil(len(encrypted_blob) / n_shards)
        shards_meta = []
        fid = f"sw_{uuid.uuid4().hex[:8]}"
        blob_dir = getattr(_m, "LOCAL_BLOB_DIR", "/tmp")

        for idx in range(n_shards):
            part = encrypted_blob[idx * chunk_size:(idx + 1) * chunk_size]
            shard_name = f"{fid}_part{idx}.vgshard"
            stored_on = "cloud_fallback"
            remote_path = ""

            if online_agents:
                target_agent = online_agents[idx % len(online_agents)]
                try:
                    dir_res = await _pc_rpc(target_agent, {"cmd": "exec", "command": "$d = Join-Path $env:LOCALAPPDATA 'VaultGrid\\Swarm'; New-Item -ItemType Directory -Force -Path $d | Out-Null; Write-Output $d"}, timeout=12.0)
                    rdir = (dir_res.get("output") or "").strip().splitlines()[-1]
                    if rdir:
                        w_res = await _pc_rpc(target_agent, {"cmd": "write", "dir_path": rdir, "name": shard_name, "b64": base64.b64encode(part).decode("ascii")}, timeout=25.0)
                        if w_res.get("ok"):
                            stored_on = target_agent["agent_id"]
                            remote_path = os.path.join(rdir, shard_name)
                except Exception:
                    pass

            if stored_on == "cloud_fallback":
                local_fp = os.path.join(blob_dir, shard_name)
                with open(local_fp, "wb") as fp:
                    fp.write(part)
                remote_path = local_fp

            shards_meta.append({"index": idx, "node": stored_on, "path": remote_path, "size": len(part)})

        rec = {
            "id": fid,
            "owner": u["username"],
            "name": os.path.basename(file.filename or "soubor.bin"),
            "size_bytes": len(raw),
            "shards": shards_meta,
            "created_at": now_iso(),
        }
        with STATE_LOCK:
            STATE.setdefault("swarm_files", []).insert(0, rec)
        add_audit(u["username"], "SWARM_UPLOAD", "INFO", f"Soubor '{rec['name']}' rozdělen na {n_shards} shardů")
        save_state(STATE, sync_hf=True)
        return {"ok": True, "id": fid, "shards_count": n_shards}

    @router.post("/api/swarm/restore")
    async def swarm_restore(request: Request):
        import main as _m
        from app.pc_bridge import PC_AGENTS
        u = require_user(request)
        body = await request.json()
        fid = str(body.get("file_id") or "")
        password = str(body.get("password") or "")
        rec = next((f for f in STATE.get("swarm_files", []) if f["id"] == fid and f.get("owner", "").lower() == u["username"].lower()), None)
        if not rec:
            raise HTTPException(status_code=404, detail="Soubor nenalezen.")

        assembled = bytearray()
        for sh in sorted(rec["shards"], key=lambda x: x["index"]):
            node = sh["node"]
            path = sh["path"]
            if node == "cloud_fallback":
                if not os.path.exists(path):
                    raise HTTPException(status_code=404, detail=f"Chybí shard #{sh['index']}.")
                with open(path, "rb") as fp:
                    assembled.extend(fp.read())
            else:
                agent = PC_AGENTS.get(node)
                if not agent:
                    raise HTTPException(status_code=503, detail=f"Počítač '{node}' je offline — nelze složit shard #{sh['index']}.")
                off = 0
                total = None
                while total is None or off < total:
                    res = await _pc_rpc(agent, {"cmd": "read_chunk", "path": path, "offset": off, "length": 1024 * 1024}, timeout=25.0)
                    if not res.get("ok"):
                        raise HTTPException(status_code=404, detail=f"Shard #{sh['index']} nenalezen na uzlu {node}.")
                    total = int(res.get("total_size", 0))
                    b = base64.b64decode(res.get("b64", ""))
                    if not b:
                        break
                    assembled.extend(b)
                    off += len(b)

        dec_fn = getattr(_m, "vaultcrypt_decrypt")
        try:
            plain = dec_fn(bytes(assembled), password)
        except Exception:
            raise HTTPException(status_code=400, detail="Chybné dešifrovací heslo nebo poškozený shard.")

        return Response(content=plain, media_type="application/octet-stream", headers={"Content-Disposition": f'attachment; filename="{rec["name"]}"'})

    app.include_router(router)
