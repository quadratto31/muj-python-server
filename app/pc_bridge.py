import json
import uuid
import html
import base64
import asyncio
from typing import Dict, Any
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Request, HTTPException, UploadFile, File, Form
from fastapi.responses import HTMLResponse, Response, RedirectResponse

PC_AGENTS: Dict[str, Dict[str, Any]] = {}

MY_PC_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>__INSTANCE__ — Moje PC (Vzdálený přístup)</title>
  <style>
    :root { --bg:#070b12; --card:#111928; --elev:#172133; --border:rgba(255,255,255,0.1); --text:#f1f5f9; --muted:#94a3b8; --accent:#38bdf8; }
    * { box-sizing:border-box; }
    body { margin:0; font-family:Inter,system-ui,sans-serif; background:var(--bg); color:var(--text); padding:20px; }
    .wrap { max-width:1200px; margin:0 auto; }
    .top { display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:18px; }
    .panel { background:var(--card); border:1px solid var(--border); border-radius:14px; padding:18px; margin-bottom:16px; }
    .btn { display:inline-flex; align-items:center; gap:6px; padding:8px 13px; border-radius:9px; border:1px solid var(--border); background:var(--elev); color:var(--text); font-size:12.5px; font-weight:600; cursor:pointer; text-decoration:none; }
    .btn-primary { background:var(--accent); color:#050a14; border:none; }
    .btn-sm { padding:5px 10px; font-size:11.5px; }
    .grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(260px,1fr)); gap:14px; margin-bottom:16px; }
    .mono { font-family:ui-monospace,SFMono-Regular,Consolas,monospace; }
    .pill { padding:3px 9px; border-radius:99px; font-size:11px; font-weight:700; background:rgba(16,185,129,0.16); color:#34d399; }
    table { width:100%; border-collapse:collapse; font-size:13px; }
    th, td { padding:10px; border-bottom:1px solid var(--border); text-align:left; }
    th { color:var(--muted); font-size:11px; text-transform:uppercase; background:var(--elev); }
    tr:hover td { background:rgba(255,255,255,0.03); }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="top">
      <div>
        <h1 style="margin:0; font-size:22px;">Moje PC — Vzdálený přístup k diskům</h1>
        <div style="font-size:12.5px; color:var(--muted);">Šifrovaný WebSocket tunel k vašim Windows počítačům s VaultGrid Agentem</div>
      </div>
      <div style="display:flex; gap:8px;">
        <a href="/desktop" class="btn">OS Desktop</a>
        <a href="/" class="btn">OMV Panel</a>
        <button class="btn btn-primary" onclick="loadAgents()">Obnovit</button>
      </div>
    </div>

    <div id="agents-grid" class="grid"></div>

    <div class="panel" id="browser-panel" style="display:none;">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:12px;">
        <div>
          <strong id="pc-title">Počítač</strong>
          <div class="mono" id="pc-path" style="font-size:12px; color:var(--accent); margin-top:3px;"></div>
        </div>
        <div style="display:flex; gap:7px; flex-wrap:wrap;">
          <button class="btn btn-sm" onclick="goParent()">O úroveň výš</button>
          <button class="btn btn-sm" onclick="goDrives()">Všechny disky</button>
          <button class="btn btn-sm" onclick="pcAction('mount_webdav')">Připojit disk Z:\ na PC</button>
          <label class="btn btn-sm btn-primary" style="cursor:pointer;">
            Nahrát soubor do PC
            <input type="file" style="display:none;" onchange="uploadToPc(this.files)">
          </label>
        </div>
      </div>
      <div id="pc-files"></div>
    </div>
  </div>

  <script>
    let activeAgent = null;
    let currentPath = '';

    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    function fmtBytes(n) {
      let v = Number(n || 0); const u = ['B', 'KB', 'MB', 'GB', 'TB']; let i = 0;
      while (v >= 1024 && i < u.length - 1) { v /= 1024; i++; }
      return (i < 2 ? v.toFixed(1) : v.toFixed(2)) + ' ' + u[i];
    }

    async function loadAgents() {
      const r = await fetch('/api/pc/status');
      const d = await r.json();
      const g = document.getElementById('agents-grid');
      const list = d.agents || [];
      if (!list.length) {
        g.innerHTML = `<div class="panel" style="grid-column:1/-1;">
          <strong>Žádné Windows PC zatím není připojené.</strong>
          <p style="color:var(--muted); margin:6px 0 0;">Stáhněte si a spusťte <code>VaultGrid-Agent.exe</code> na svém Windows 11 PC a zadejte svůj API token.</p>
        </div>`;
        return;
      }
      g.innerHTML = list.map(a => `
        <div class="panel" style="margin:0; cursor:pointer;" onclick="openPc('${esc(a.agent_id)}')">
          <div style="display:flex; justify-content:space-between; align-items:center;">
            <strong>💻 ${esc(a.pc_name)}</strong>
            <span class="pill">ONLINE</span>
          </div>
          <div style="font-size:12px; color:var(--muted); margin-top:8px;">
            CPU: <strong>${esc(a.stats.cpu || '-')}%</strong> • RAM: <strong>${esc(a.stats.ram || '-')}%</strong><br>
            Disky: <span class="mono">${esc((a.stats.drives || []).join(', '))}</span>
          </div>
          <button class="btn btn-sm btn-primary" style="margin-top:12px; width:100%;">Procházet soubory v PC</button>
        </div>
      `).join('');
    }

    function openPc(aid) {
      activeAgent = aid;
      currentPath = '';
      document.getElementById('browser-panel').style.display = 'block';
      document.getElementById('pc-title').textContent = 'Připojeno k: ' + aid.split(':').slice(1).join(':');
      listPcDir('');
    }

    function goDrives() { listPcDir(''); }
    function goParent() {
      if (!currentPath) return;
      const clean = currentPath.replace(/[\\/]+$/, '');
      const idx = Math.max(clean.lastIndexOf('\\'), clean.lastIndexOf('/'));
      if (idx <= 2) {
        if (/^[A-Za-z]:$/.test(clean)) listPcDir('');
        else listPcDir(clean.slice(0, 3));
      } else {
        listPcDir(clean.slice(0, idx));
      }
    }

    async function listPcDir(path) {
      if (!activeAgent) return;
      currentPath = path;
      document.getElementById('pc-path').textContent = path || 'Tento počítač (Disky)';
      const box = document.getElementById('pc-files');
      box.innerHTML = '<div style="color:var(--muted);">Načítám obsah z PC...</div>';
      const r = await fetch('/api/pc/ls', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ agent_id: activeAgent, path })
      });
      if (!r.ok) { box.innerHTML = '<div style="color:#fca5a5;">Chyba komunikace s PC agentem.</div>'; return; }
      const d = await r.json();
      const items = d.items || [];
      if (!items.length) { box.innerHTML = '<div style="color:var(--muted);">Složka je prázdná.</div>'; return; }
      box.innerHTML = `<table><thead><tr><th>Název</th><th>Velikost</th><th>Akce</th></tr></thead><tbody>${items.map(it => `
        <tr>
          <td style="cursor:pointer;" onclick="${it.is_dir ? `listPcDir('${esc(it.path.replace(/\\/g,'\\\\'))}')` : ''}">
            <strong>${it.is_dir ? '📁 ' : '📄 '}${esc(it.name)}</strong>
          </td>
          <td class="mono">${it.is_dir ? (it.info || 'SLOŽKA') : fmtBytes(it.size)}</td>
          <td>
            ${it.is_dir
              ? `<button class="btn btn-sm" onclick="listPcDir('${esc(it.path.replace(/\\/g,'\\\\'))}')">Otevřít</button>`
              : `<a class="btn btn-sm btn-primary" href="/api/pc/download?agent_id=${encodeURIComponent(activeAgent)}&path=${encodeURIComponent(it.path)}" download="${esc(it.name)}">Stáhnout do tohoto zařízení</a>`
            }
          </td>
        </tr>`).join('')}</tbody></table>`;
    }

    async function uploadToPc(files) {
      if (!activeAgent || !currentPath || !files.length) { alert('Otevřete nejprve cílovou složku na PC.'); return; }
      for (const f of files) {
        const fd = new FormData();
        fd.append('agent_id', activeAgent);
        fd.append('dir_path', currentPath);
        fd.append('file', f);
        await fetch('/api/pc/upload', { method: 'POST', body: fd });
      }
      listPcDir(currentPath);
    }

    async function pcAction(action) {
      if (!activeAgent) return;
      const r = await fetch('/api/pc/action', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ agent_id: activeAgent, action })
      });
      const d = await r.json();
      alert(d.message || 'Příkaz odeslán na PC.');
    }

    loadAgents();
  </script>
</body>
</html>
"""


def register_pc_bridge(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    resolve_api_token = ctx["resolve_api_token"]
    now_iso = ctx["now_iso"]

    async def _rpc_call(agent_id: str, payload: Dict[str, Any], timeout: float = 25.0) -> Dict[str, Any]:
        agent = PC_AGENTS.get(agent_id)
        if not agent:
            raise HTTPException(status_code=404, detail="PC agent není připojen")
        req_id = uuid.uuid4().hex[:10]
        fut = asyncio.get_running_loop().create_future()
        agent["pending"][req_id] = fut
        try:
            await agent["ws"].send_text(json.dumps({"req_id": req_id, **payload}))
            return await asyncio.wait_for(fut, timeout=timeout)
        finally:
            agent["pending"].pop(req_id, None)

    def _check_agent_access(u: Dict[str, Any], agent_id: str) -> Dict[str, Any]:
        agent = PC_AGENTS.get(agent_id)
        if not agent:
            raise HTTPException(status_code=404, detail="PC je offline")
        if u.get("role") not in ("admin", "superadmin") and agent["owner"].lower() != u["username"].lower():
            raise HTTPException(status_code=403, detail="Přístup k cizímu PC zakázán")
        return agent

    @router.websocket("/ws/pc-bridge")
    async def ws_pc_bridge(websocket: WebSocket):
        token = websocket.query_params.get("token", "")
        owner = resolve_api_token(f"Bearer {token}") if token else None
        if not owner:
            await websocket.close(code=4001)
            return
        pc_name = (websocket.query_params.get("pc") or "Windows-PC").strip()[:40]
        agent_id = f"{owner}:{pc_name}"
        await websocket.accept()
        PC_AGENTS[agent_id] = {
            "agent_id": agent_id, "owner": owner, "pc_name": pc_name,
            "ws": websocket, "stats": {}, "pending": {}, "connected_at": now_iso(),
        }
        try:
            while True:
                raw = await websocket.receive_text()
                msg = json.loads(raw)
                if msg.get("type") == "heartbeat":
                    PC_AGENTS[agent_id]["stats"] = msg.get("stats") or {}
                elif msg.get("req_id") and msg["req_id"] in PC_AGENTS[agent_id]["pending"]:
                    fut = PC_AGENTS[agent_id]["pending"][msg["req_id"]]
                    if not fut.done():
                        fut.set_result(msg)
        except WebSocketDisconnect:
            pass
        except Exception:
            pass
        finally:
            PC_AGENTS.pop(agent_id, None)

    @router.get("/my-pc", response_class=HTMLResponse)
    def my_pc_page(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(MY_PC_HTML.replace("__INSTANCE__", html.escape(STATE["config"].get("instance_name", "VaultGrid"))))

    @router.get("/api/pc/status")
    def pc_status(request: Request):
        u = require_user(request)
        visible = []
        for aid, a in PC_AGENTS.items():
            if u.get("role") in ("admin", "superadmin") or a["owner"].lower() == u["username"].lower():
                visible.append({"agent_id": aid, "owner": a["owner"], "pc_name": a["pc_name"], "stats": a["stats"], "connected_at": a["connected_at"]})
        return {"ok": True, "agents": visible}

    @router.post("/api/pc/ls")
    async def pc_ls(request: Request):
        u = require_user(request)
        body = await request.json()
        aid = body.get("agent_id", "")
        _check_agent_access(u, aid)
        res = await _rpc_call(aid, {"cmd": "ls", "path": body.get("path", "")})
        return {"ok": True, "items": res.get("items", [])}

    @router.get("/api/pc/download")
    async def pc_download(agent_id: str, path: str, request: Request):
        u = require_user(request)
        _check_agent_access(u, agent_id)
        res = await _rpc_call(agent_id, {"cmd": "read", "path": path}, timeout=45.0)
        if not res.get("ok"):
            raise HTTPException(status_code=404, detail=res.get("error", "Soubor nelze přečíst"))
        data = base64.b64decode(res.get("b64", ""))
        fname = res.get("name") or "file.bin"
        return Response(content=data, media_type="application/octet-stream", headers={"Content-Disposition": f'attachment; filename="{fname}"'})

    @router.post("/api/pc/upload")
    async def pc_upload(request: Request, agent_id: str = Form(...), dir_path: str = Form(...), file: UploadFile = File(...)):
        u = require_user(request)
        _check_agent_access(u, agent_id)
        raw = await file.read()
        b64 = base64.b64encode(raw).decode("ascii")
        res = await _rpc_call(agent_id, {"cmd": "write", "dir_path": dir_path, "name": file.filename or "upload.bin", "b64": b64}, timeout=45.0)
        return {"ok": bool(res.get("ok"))}

    @router.post("/api/pc/action")
    async def pc_action(request: Request):
        u = require_user(request)
        body = await request.json()
        aid = body.get("agent_id", "")
        _check_agent_access(u, aid)
        return await _rpc_call(aid, {"cmd": body.get("action", "")})

    app.include_router(router)
