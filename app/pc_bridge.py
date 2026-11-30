import json
import uuid
import html
import base64
import asyncio
from typing import Dict, Any, Optional
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Request, HTTPException, UploadFile, File, Form
from fastapi.responses import HTMLResponse, Response, RedirectResponse

PC_AGENTS: Dict[str, Dict[str, Any]] = {}

MY_PC_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>__INSTANCE__ — Moje PC (Bridge 2.0)</title>
  <style>
    :root { --bg:#070b12; --card:#111928; --elev:#172133; --border:rgba(255,255,255,0.1); --text:#f1f5f9; --muted:#94a3b8; --accent:#38bdf8; }
    * { box-sizing:border-box; }
    body { margin:0; font-family:Inter,system-ui,sans-serif; background:var(--bg); color:var(--text); padding:18px; }
    .wrap { max-width:1260px; margin:0 auto; }
    .top { display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:16px; }
    .panel { background:var(--card); border:1px solid var(--border); border-radius:14px; padding:18px; margin-bottom:16px; }
    .btn { display:inline-flex; align-items:center; gap:6px; padding:8px 13px; border-radius:9px; border:1px solid var(--border); background:var(--elev); color:var(--text); font-size:12.5px; font-weight:600; cursor:pointer; text-decoration:none; }
    .btn-primary { background:var(--accent); color:#050a14; border:none; }
    .btn-danger { background:rgba(239,68,68,0.16); border-color:rgba(239,68,68,0.45); color:#fca5a5; }
    .btn-sm { padding:5px 10px; font-size:11.5px; }
    .grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(260px,1fr)); gap:14px; margin-bottom:16px; }
    .tabs { display:flex; gap:6px; flex-wrap:wrap; border-bottom:1px solid var(--border); padding-bottom:10px; margin-bottom:14px; }
    .tab { padding:7px 13px; border-radius:8px; background:var(--elev); border:1px solid var(--border); color:var(--muted); cursor:pointer; font-size:12.5px; font-weight:600; }
    .tab.active { background:rgba(56,189,248,0.15); border-color:var(--accent); color:var(--text); }
    .pane { display:none; }
    .pane.active { display:block; }
    .mono { font-family:ui-monospace,SFMono-Regular,Consolas,monospace; }
    .pill { padding:3px 9px; border-radius:99px; font-size:11px; font-weight:700; background:rgba(16,185,129,0.16); color:#34d399; }
    .inp { width:100%; padding:9px 11px; border-radius:9px; border:1px solid var(--border); background:var(--bg); color:var(--text); font-size:13px; }
    table { width:100%; border-collapse:collapse; font-size:13px; }
    th, td { padding:9px 10px; border-bottom:1px solid var(--border); text-align:left; }
    th { color:var(--muted); font-size:11px; text-transform:uppercase; background:var(--elev); }
    tr:hover td { background:rgba(255,255,255,0.03); }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="top">
      <div>
        <h1 style="margin:0; font-size:21px;">Moje PC — Vzdálené ovládání & Disky (Bridge 2.0)</h1>
        <div style="font-size:12.5px; color:var(--muted);">Soubory z disků PC, 4K streamování, živá obrazovka, PowerShell a Správce úloh</div>
      </div>
      <div style="display:flex; gap:8px;">
        <a href="/desktop" class="btn">OS Desktop</a>
        <a href="/" class="btn">OMV Panel</a>
        <button class="btn btn-primary" onclick="loadAgents()">Obnovit</button>
      </div>
    </div>

    <div id="agents-grid" class="grid"></div>

    <div class="panel" id="pc-workspace" style="display:none;">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:12px;">
        <strong id="pc-title" style="font-size:16px;">Počítač</strong>
        <div style="display:flex; gap:6px; flex-wrap:wrap;">
          <button class="btn btn-sm" onclick="pcAction('mount_webdav')">Připojit WebDAV Z:\</button>
          <button class="btn btn-sm" onclick="pcAction('lock_pc')">Zamknout Windows</button>
          <button class="btn btn-sm btn-danger" onclick="if(confirm('Opravdu uspat počítač?')) pcAction('sleep_pc')">Uspat PC</button>
        </div>
      </div>

      <div class="tabs">
        <button class="tab active" onclick="switchTab('p-files', this)">📁 Soubory & Disky</button>
        <button class="tab" onclick="switchTab('p-screen', this)">🖥️ Živá obrazovka PC</button>
        <button class="tab" onclick="switchTab('p-shell', this)">⌨️ Vzdálený PowerShell</button>
        <button class="tab" onclick="switchTab('p-procs', this); loadProcs();">📊 Správce úloh (CPU/RAM)</button>
      </div>

      <!-- 1. SOUBORY -->
      <div class="pane active" id="p-files">
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:10px;">
          <div class="mono" id="pc-path" style="font-size:12.5px; color:var(--accent);"></div>
          <div style="display:flex; gap:6px; flex-wrap:wrap;">
            <button class="btn btn-sm" onclick="goParent()">O úroveň výš</button>
            <button class="btn btn-sm" onclick="listPcDir('')">Všechny disky</button>
            <label class="btn btn-sm btn-primary" style="cursor:pointer;">
              Nahrát do PC <input type="file" style="display:none;" onchange="uploadToPc(this.files)">
            </label>
          </div>
        </div>
        <div id="pc-media-box" style="display:none; margin-bottom:14px; padding:12px; border-radius:10px; background:var(--bg); border:1px solid var(--border);"></div>
        <div id="pc-files"></div>
      </div>

      <!-- 2. ŽIVÁ OBRAZOVKA -->
      <div class="pane" id="p-screen">
        <div style="display:flex; gap:8px; align-items:center; margin-bottom:12px;">
          <button class="btn btn-primary" onclick="takeScreenshot()">Pořídit snímek obrazovky</button>
          <button class="btn" id="btn-live-scr" onclick="toggleLiveScreen()">Zapnout živý přenos (1 FPS)</button>
        </div>
        <div style="background:#000; border-radius:10px; border:1px solid var(--border); min-height:280px; display:grid; place-items:center; overflow:hidden;">
          <img id="scr-img" src="" alt="Klikněte na Pořídit snímek obrazovky" style="max-width:100%; display:none;">
          <span id="scr-hint" style="color:var(--muted);">Klikněte na „Pořídit snímek obrazovky“ nebo „Zapnout živý přenos“.</span>
        </div>
      </div>

      <!-- 3. VZDÁLENÝ POWERSHELL -->
      <div class="pane" id="p-shell">
        <pre id="sh-out" class="mono" style="height:340px; overflow-y:auto; background:#02050c; color:#38bdf8; padding:12px; border-radius:10px; border:1px solid var(--border); margin:0 0 10px;">PowerShell připraven.\n</pre>
        <div style="display:flex; gap:8px;">
          <input class="inp mono" id="sh-in" placeholder="Např.: Get-Process | Select -First 10" onkeydown="if(event.key==='Enter') runShell()">
          <button class="btn btn-primary" onclick="runShell()">Spustit na PC</button>
        </div>
      </div>

      <!-- 4. SPRÁVCE ÚLOH -->
      <div class="pane" id="p-procs">
        <div style="display:flex; justify-content:space-between; margin-bottom:10px;">
          <strong>Top běžící procesy podle využití paměti</strong>
          <button class="btn btn-sm" onclick="loadProcs()">Obnovit procesy</button>
        </div>
        <div id="procs-wrap"></div>
      </div>
    </div>
  </div>

  <script>
    let activeAgent = null, currentPath = '', liveTimer = null;

    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    function fmtBytes(n) { let v=Number(n||0), u=['B','KB','MB','GB','TB'], i=0; while(v>=1024&&i<u.length-1){v/=1024;i++;} return (i<2?v.toFixed(1):v.toFixed(2))+' '+u[i]; }

    function switchTab(id, btn) {
      document.querySelectorAll('.pane').forEach(p => p.classList.remove('active'));
      document.querySelectorAll('.tab').forEach(b => b.classList.remove('active'));
      document.getElementById(id).classList.add('active'); btn.classList.add('active');
    }

    async function loadAgents() {
      const d = await (await fetch('/api/pc/status')).json();
      const g = document.getElementById('agents-grid'), list = d.agents || [];
      if (!list.length) {
        g.innerHTML = `<div class="panel" style="grid-column:1/-1;"><strong>Žádné Windows PC zatím není připojené.</strong><p style="color:var(--muted); margin:6px 0 0;">Spusťte <code>VaultGrid-Agent.exe</code> na svém PC a zadejte svůj API token.</p></div>`;
        return;
      }
      g.innerHTML = list.map(a => `<div class="panel" style="margin:0; cursor:pointer;" onclick="openPc('${esc(a.agent_id)}')">
        <div style="display:flex; justify-content:space-between; align-items:center;"><strong>💻 ${esc(a.pc_name)}</strong><span class="pill">ONLINE</span></div>
        <div style="font-size:12px; color:var(--muted); margin-top:8px;">CPU: <strong>${esc(a.stats.cpu||'-')}%</strong> • RAM: <strong>${esc(a.stats.ram||'-')}%</strong><br>Disky: <span class="mono">${esc((a.stats.drives||[]).join(', '))}</span></div>
        <button class="btn btn-sm btn-primary" style="margin-top:12px; width:100%;">Otevřít správu tohoto PC</button>
      </div>`).join('');
    }

    function openPc(aid) {
      activeAgent = aid;
      document.getElementById('pc-workspace').style.display = 'block';
      document.getElementById('pc-title').textContent = '💻 ' + aid.split(':').slice(1).join(':');
      listPcDir('');
    }

    function goParent() {
      if (!currentPath) return;
      const clean = currentPath.replace(/[\\/]+$/, '');
      const idx = Math.max(clean.lastIndexOf('\\'), clean.lastIndexOf('/'));
      if (idx <= 2) listPcDir(/^[A-Za-z]:$/.test(clean) ? '' : clean.slice(0, 3));
      else listPcDir(clean.slice(0, idx));
    }

    async function listPcDir(path) {
      if (!activeAgent) return;
      currentPath = path;
      document.getElementById('pc-path').textContent = path || 'Tento počítač (Disky)';
      const box = document.getElementById('pc-files');
      box.innerHTML = '<div style="color:var(--muted);">Načítám obsah z PC...</div>';
      const r = await fetch('/api/pc/ls', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activeAgent, path }) });
      if (!r.ok) { box.innerHTML = '<div style="color:#fca5a5;">Chyba komunikace s PC.</div>'; return; }
      const items = (await r.json()).items || [];
      if (!items.length) { box.innerHTML = '<div style="color:var(--muted);">Složka je prázdná.</div>'; return; }
      box.innerHTML = `<table><thead><tr><th>Název</th><th>Velikost</th><th>Akce</th></tr></thead><tbody>${items.map(it => {
        const streamUrl = `/api/pc/stream?agent_id=${encodeURIComponent(activeAgent)}&path=${encodeURIComponent(it.path)}`;
        const isMedia = !it.is_dir && /\.(mp4|mov|webm|mkv|mp3|wav|png|jpg|jpeg|gif|webp|pdf)$/i.test(it.name);
        return `<tr>
          <td style="cursor:pointer;" onclick="${it.is_dir ? `listPcDir('${esc(it.path.replace(/\\/g,'\\\\'))}')` : ''}"><strong>${it.is_dir?'📁 ':'📄 '}${esc(it.name)}</strong></td>
          <td class="mono">${it.is_dir?(it.info||'SLOŽKA'):fmtBytes(it.size)}</td>
          <td>${it.is_dir
            ? `<button class="btn btn-sm" onclick="listPcDir('${esc(it.path.replace(/\\/g,'\\\\'))}')">Otevřít</button>`
            : `${isMedia ? `<button class="btn btn-sm" onclick="previewPcFile('${esc(streamUrl)}','${esc(it.name)}')">Přehrát / Náhled</button> ` : ''}<a class="btn btn-sm btn-primary" href="${streamUrl}" download="${esc(it.name)}">Stáhnout</a>`
          }</td>
        </tr>`;
      }).join('')}</tbody></table>`;
    }

    function previewPcFile(url, name) {
      const box = document.getElementById('pc-media-box');
      box.style.display = 'block';
      let inner = `<iframe src="${url}" style="width:100%; height:420px; border:none; background:#fff; border-radius:8px;"></iframe>`;
      if (/\.(mp4|mov|webm|mkv)$/i.test(name)) inner = `<video src="${url}" controls autoplay style="width:100%; max-height:460px; border-radius:8px;"></video>`;
      else if (/\.(mp3|wav)$/i.test(name)) inner = `<audio src="${url}" controls autoplay style="width:100%;"></audio>`;
      else if (/\.(png|jpg|jpeg|gif|webp)$/i.test(name)) inner = `<img src="${url}" style="max-width:100%; max-height:460px; display:block; margin:auto; border-radius:8px;">`;
      box.innerHTML = `<div style="display:flex; justify-content:space-between; margin-bottom:8px;"><strong>${esc(name)}</strong><button class="btn btn-sm" onclick="document.getElementById('pc-media-box').style.display='none'; document.getElementById('pc-media-box').innerHTML='';">Zavřít</button></div>${inner}`;
    }

    async function uploadToPc(files) {
      if (!activeAgent || !currentPath || !files.length) { alert('Otevřete nejprve složku na PC.'); return; }
      for (const f of files) {
        const fd = new FormData(); fd.append('agent_id', activeAgent); fd.append('dir_path', currentPath); fd.append('file', f);
        await fetch('/api/pc/upload', { method: 'POST', body: fd });
      }
      listPcDir(currentPath);
    }

    async function takeScreenshot() {
      if (!activeAgent) return;
      const r = await fetch('/api/pc/screenshot', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activeAgent }) });
      const d = await r.json();
      if (d.ok && d.b64) {
        const img = document.getElementById('scr-img');
        img.src = 'data:image/jpeg;base64,' + d.b64;
        img.style.display = 'block';
        document.getElementById('scr-hint').style.display = 'none';
      }
    }
    function toggleLiveScreen() {
      const btn = document.getElementById('btn-live-scr');
      if (liveTimer) {
        clearInterval(liveTimer); liveTimer = null;
        btn.textContent = 'Zapnout živý přenos (1 FPS)';
      } else {
        takeScreenshot();
        liveTimer = setInterval(takeScreenshot, 1100);
        btn.textContent = 'Zastavit živý přenos';
      }
    }

    async function runShell() {
      const inp = document.getElementById('sh-in'), out = document.getElementById('sh-out'), cmd = inp.value.trim();
      if (!cmd || !activeAgent) return;
      inp.value = '';
      out.textContent += `PS> ${cmd}\n`;
      const d = await (await fetch('/api/pc/exec', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activeAgent, command: cmd }) })).json();
      out.textContent += (d.output || '') + '\n\n';
      out.scrollTop = out.scrollHeight;
    }

    async function loadProcs() {
      if (!activeAgent) return;
      const d = await (await fetch('/api/pc/procs', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activeAgent }) })).json();
      document.getElementById('procs-wrap').innerHTML = `<table><thead><tr><th>PID</th><th>Proces</th><th>RAM</th><th>Akce</th></tr></thead><tbody>${(d.procs||[]).map(p => `<tr>
        <td class="mono">${p.pid}</td><td><strong>${esc(p.name)}</strong></td><td class="mono">${p.mem_mb} MB</td>
        <td><button class="btn btn-sm btn-danger" onclick="killProc(${p.pid})">Ukončit</button></td>
      </tr>`).join('')}</tbody></table>`;
    }
    async function killProc(pid) {
      if (!confirm('Ukončit proces PID ' + pid + '?')) return;
      await fetch('/api/pc/action', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activeAgent, action: 'kill', pid }) });
      loadProcs();
    }

    async function pcAction(action) {
      if (!activeAgent) return;
      const d = await (await fetch('/api/pc/action', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activeAgent, action }) })).json();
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
        PC_AGENTS[agent_id] = {"agent_id": agent_id, "owner": owner, "pc_name": pc_name, "ws": websocket, "stats": {}, "pending": {}, "connected_at": now_iso()}
        try:
            while True:
                msg = json.loads(await websocket.receive_text())
                if msg.get("type") == "heartbeat":
                    PC_AGENTS[agent_id]["stats"] = msg.get("stats") or {}
                elif msg.get("req_id") and msg["req_id"] in PC_AGENTS[agent_id]["pending"]:
                    fut = PC_AGENTS[agent_id]["pending"][msg["req_id"]]
                    if not fut.done():
                        fut.set_result(msg)
        except (WebSocketDisconnect, Exception):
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
        visible = [
            {"agent_id": aid, "owner": a["owner"], "pc_name": a["pc_name"], "stats": a["stats"], "connected_at": a["connected_at"]}
            for aid, a in PC_AGENTS.items()
            if u.get("role") in ("admin", "superadmin") or a["owner"].lower() == u["username"].lower()
        ]
        return {"ok": True, "agents": visible}

    @router.post("/api/pc/ls")
    async def pc_ls(request: Request):
        u = require_user(request)
        body = await request.json()
        _check_agent_access(u, body.get("agent_id", ""))
        res = await _rpc_call(body["agent_id"], {"cmd": "ls", "path": body.get("path", "")})
        return {"ok": True, "items": res.get("items", [])}

    @router.get("/api/pc/stream")
    @router.get("/api/pc/download")
    async def pc_stream(agent_id: str, path: str, request: Request):
        u = require_user(request)
        _check_agent_access(u, agent_id)
        import mimetypes
        mime, _ = mimetypes.guess_type(path)
        mime = mime or "application/octet-stream"
        range_hdr: Optional[str] = request.headers.get("Range")

        # Zjistí velikost souboru a rovnou první blok (až 1 MB)
        start = 0
        length = 1024 * 1024
        if range_hdr and range_hdr.startswith("bytes="):
            try:
                spec = range_hdr.replace("bytes=", "", 1).split(",")[0].strip()
                s_str, e_str = spec.split("-", 1)
                start = int(s_str) if s_str else 0
                if e_str:
                    length = min(4 * 1024 * 1024, max(1, int(e_str) - start + 1))
            except Exception:
                pass

        res = await _rpc_call(agent_id, {"cmd": "read_chunk", "path": path, "offset": start, "length": length}, timeout=35.0)
        if not res.get("ok"):
            raise HTTPException(status_code=404, detail=res.get("error", "Nelze číst"))
        data = base64.b64decode(res.get("b64", ""))
        total = int(res.get("total_size", len(data)))

        if range_hdr and total > 0:
            end = min(total - 1, start + len(data) - 1)
            return Response(
                content=data, status_code=206, media_type=mime,
                headers={"Content-Range": f"bytes {start}-{end}/{total}", "Accept-Ranges": "bytes", "Content-Length": str(len(data))},
            )

        from fastapi.responses import StreamingResponse
        if total <= len(data):
            return Response(content=data, media_type=mime, headers={"Accept-Ranges": "bytes", "Content-Length": str(len(data))})

        async def stream_rest():
            yield data
            off = len(data)
            while off < total:
                chunk_res = await _rpc_call(agent_id, {"cmd": "read_chunk", "path": path, "offset": off, "length": 1024 * 1024}, timeout=35.0)
                if not chunk_res.get("ok"):
                    break
                b = base64.b64decode(chunk_res.get("b64", ""))
                if not b:
                    break
                yield b
                off += len(b)

        return StreamingResponse(stream_rest(), media_type=mime, headers={"Accept-Ranges": "bytes", "Content-Length": str(total)})

    @router.post("/api/pc/upload")
    async def pc_upload(request: Request, agent_id: str = Form(...), dir_path: str = Form(...), file: UploadFile = File(...)):
        u = require_user(request)
        _check_agent_access(u, agent_id)
        b64 = base64.b64encode(await file.read()).decode("ascii")
        res = await _rpc_call(agent_id, {"cmd": "write", "dir_path": dir_path, "name": file.filename or "upload.bin", "b64": b64}, timeout=45.0)
        return {"ok": bool(res.get("ok"))}

    @router.post("/api/pc/screenshot")
    async def pc_screenshot(request: Request):
        u = require_user(request)
        aid = (await request.json()).get("agent_id", "")
        _check_agent_access(u, aid)
        return await _rpc_call(aid, {"cmd": "screenshot"}, timeout=20.0)

    @router.post("/api/pc/exec")
    async def pc_exec(request: Request):
        u = require_user(request)
        body = await request.json()
        _check_agent_access(u, body.get("agent_id", ""))
        return await _rpc_call(body["agent_id"], {"cmd": "exec", "command": body.get("command", "")}, timeout=25.0)

    @router.post("/api/pc/procs")
    async def pc_procs(request: Request):
        u = require_user(request)
        aid = (await request.json()).get("agent_id", "")
        _check_agent_access(u, aid)
        return await _rpc_call(aid, {"cmd": "procs"}, timeout=15.0)

    @router.post("/api/pc/action")
    async def pc_action(request: Request):
        u = require_user(request)
        body = await request.json()
        _check_agent_access(u, body.get("agent_id", ""))
        return await _rpc_call(body["agent_id"], {"cmd": body.get("action", ""), "pid": body.get("pid")})

    app.include_router(router)
