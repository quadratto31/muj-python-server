import json
import uuid
import html
from typing import Dict, Any, List
from fastapi import APIRouter, Request, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse

WATCH_ROOMS: Dict[str, Dict[str, Any]] = {}

WATCH_LOBBY_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>__INSTANCE__ — VaultFlix Watch Party</title>
  <style>
    :root { --bg:#050811; --card:#101829; --elev:#172238; --border:rgba(255,255,255,0.1); --text:#f8fafc; --muted:#94a3b8; --accent:#38bdf8; }
    * { box-sizing:border-box; }
    body { margin:0; font-family:Inter,system-ui,sans-serif; background:var(--bg); color:var(--text); padding:20px; }
    .wrap { max-width:1100px; margin:0 auto; }
    .panel { background:var(--card); border:1px solid var(--border); border-radius:16px; padding:20px; margin-bottom:16px; }
    .btn { display:inline-flex; align-items:center; gap:6px; padding:9px 14px; border-radius:10px; border:1px solid var(--border); background:var(--elev); color:var(--text); font-weight:600; cursor:pointer; text-decoration:none; font-size:13px; }
    .btn-primary { background:linear-gradient(135deg,var(--accent),#6366f1); color:#fff; border:none; }
    .inp, select { width:100%; padding:10px 12px; border-radius:10px; border:1px solid var(--border); background:var(--bg); color:var(--text); font-size:13.5px; }
    .grid { display:grid; grid-template-columns:1.5fr 1fr; gap:16px; }
    @media (max-width:850px) { .grid { grid-template-columns:1fr; } }
    .chat-box { height:320px; overflow-y:auto; background:var(--bg); border:1px solid var(--border); border-radius:10px; padding:12px; margin-bottom:10px; font-size:13px; }
  </style>
</head>
<body>
  <div class="wrap">
    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:16px;">
      <div>
        <h1 style="margin:0; font-size:22px;">🍿 VaultFlix 3.0 — Watch Party (Společné kino)</h1>
        <div style="font-size:12.5px; color:var(--muted);">Sledujte filmy s přáteli synchronně na milisekundu + živý chat a reakce</div>
      </div>
      <div style="display:flex; gap:8px;">
        <a href="/desktop" class="btn">OS Desktop</a>
        <a href="/" class="btn">OMV Panel</a>
      </div>
    </div>

    <div class="panel" id="create-panel">
      <h3 style="margin:0 0 10px;">Vytvořit novou promítací místnost</h3>
      <div style="display:flex; gap:10px; flex-wrap:wrap;">
        <select id="wp-vid" style="flex:1;"></select>
        <input class="inp" id="wp-title" placeholder="Název místnosti (např. Páteční kino)" style="width:240px;">
        <button class="btn btn-primary" onclick="createParty()">Spustit Watch Party</button>
      </div>
      <div id="wp-rooms" style="margin-top:14px;"></div>
    </div>

    <div class="panel" id="room-panel" style="display:none;">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:12px;">
        <div>
          <strong id="rm-title" style="font-size:17px;">Kino místnost</strong>
          <span id="rm-users" style="margin-left:10px; font-size:12px; color:var(--accent);">1 divák</span>
        </div>
        <div style="display:flex; gap:8px;">
          <input class="inp" id="rm-share" readonly style="width:260px; font-size:12px;" onclick="this.select(); navigator.clipboard.writeText(this.value);">
          <button class="btn" onclick="syncToMe()">Vynutit sync všem</button>
        </div>
      </div>
      <div class="grid">
        <div>
          <video id="wp-player" controls style="width:100%; max-height:460px; background:#000; border-radius:12px;"></video>
          <div style="display:flex; gap:8px; margin-top:10px;">
            <button class="btn" onclick="sendReact('🔥')">🔥</button>
            <button class="btn" onclick="sendReact('😂')">😂</button>
            <button class="btn" onclick="sendReact('👏')">👏</button>
            <button class="btn" onclick="sendReact('😱')">😱</button>
          </div>
        </div>
        <div>
          <div class="chat-box" id="wp-chat"></div>
          <div style="display:flex; gap:6px;">
            <input class="inp" id="wp-msg" placeholder="Napsat do chatu..." onkeydown="if(event.key==='Enter') sendWpChat()">
            <button class="btn btn-primary" onclick="sendWpChat()">Poslat</button>
          </div>
        </div>
      </div>
    </div>
  </div>

  <script>
    let roomId = "__ROOM_ID__";
    let ws = null, ignoreSync = false;
    const vid = document.getElementById('wp-player');

    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }

    async function loadLobby() {
      const d = await (await fetch('/api/watch/lobby')).json();
      document.getElementById('wp-vid').innerHTML = (d.videos || []).map(v => `<option value="${esc(v.id)}">${esc(v.name)}</option>`).join('') || '<option value="">Žádné video ve VFS</option>';
      document.getElementById('wp-rooms').innerHTML = (d.rooms || []).map(r => `<div style="padding:8px 0; border-bottom:1px solid var(--border); display:flex; justify-content:space-between; align-items:center;"><span><strong>${esc(r.title)}</strong> (${esc(r.video_name)})</span><a class="btn btn-primary" href="/watch/${esc(r.id)}">Vstoupit</a></div>`).join('');
    }

    async function createParty() {
      const fid = document.getElementById('wp-vid').value;
      if (!fid) { alert('Nahrajte nejprve video (.mp4 / .webm) do VFS.'); return; }
      const d = await (await fetch('/api/watch/create', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ file_id: fid, title: document.getElementById('wp-title').value }) })).json();
      window.location.href = '/watch/' + d.room_id;
    }

    function joinRoom(rid) {
      document.getElementById('create-panel').style.display = 'none';
      document.getElementById('room-panel').style.display = 'block';
      document.getElementById('rm-share').value = window.location.origin + '/watch/' + rid;
      const proto = location.protocol === 'https:' ? 'wss:' : 'ws:';
      ws = new WebSocket(`${proto}//${location.host}/ws/watch/${rid}`);
      ws.onmessage = (ev) => {
        const msg = JSON.parse(ev.data);
        if (msg.type === 'init') {
          document.getElementById('rm-title').textContent = msg.title;
          vid.src = msg.video_url;
        } else if (msg.type === 'count') {
          document.getElementById('rm-users').textContent = msg.count + ' diváků v místnosti';
        } else if (msg.type === 'sync') {
          ignoreSync = true;
          if (Math.abs(vid.currentTime - msg.time) > 1.2) vid.currentTime = msg.time;
          if (msg.playing && vid.paused) vid.play().catch(()=>{});
          if (!msg.playing && !vid.paused) vid.pause();
          setTimeout(() => { ignoreSync = false; }, 400);
        } else if (msg.type === 'chat') {
          const c = document.getElementById('wp-chat');
          c.innerHTML += `<div style="margin-bottom:5px;"><strong>${esc(msg.sender)}:</strong> ${esc(msg.text)}</div>`;
          c.scrollTop = c.scrollHeight;
        }
      };
      vid.onplay = () => { if (!ignoreSync && ws) ws.send(JSON.stringify({ type: 'sync', playing: true, time: vid.currentTime })); };
      vid.onpause = () => { if (!ignoreSync && ws) ws.send(JSON.stringify({ type: 'sync', playing: false, time: vid.currentTime })); };
      vid.onseeked = () => { if (!ignoreSync && ws) ws.send(JSON.stringify({ type: 'sync', playing: !vid.paused, time: vid.currentTime })); };
    }
    function syncToMe() { if (ws) ws.send(JSON.stringify({ type: 'sync', playing: !vid.paused, time: vid.currentTime })); }
    function sendWpChat() { const i = document.getElementById('wp-msg'); if (i.value.trim() && ws) { ws.send(JSON.stringify({ type: 'chat', text: i.value.trim() })); i.value = ''; } }
    function sendReact(e) { if (ws) ws.send(JSON.stringify({ type: 'chat', text: e })); }

    if (roomId) joinRoom(roomId); else loadLobby();
  </script>
</body>
</html>
"""


def register_watch_party(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    verify_session = ctx["verify_session"]

    @router.get("/watch", response_class=HTMLResponse)
    @router.get("/watch/{room_id}", response_class=HTMLResponse)
    def watch_page(request: Request, room_id: str = ""):
        if not current_user(request) and not room_id:
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(
            WATCH_LOBBY_HTML
            .replace("__INSTANCE__", html.escape(STATE["config"].get("instance_name", "VaultGrid")))
            .replace("__ROOM_ID__", html.escape(room_id))
        )

    @router.get("/api/watch/lobby")
    def watch_lobby(request: Request):
        require_user(request)
        vids = [{"id": f["id"], "name": f["name"]} for f in STATE.get("files", []) if not f.get("trashed") and f["type"] == "file" and f["name"].lower().endswith((".mp4", ".webm", ".mov", ".mkv"))]
        rooms = [{"id": rid, "title": r["title"], "video_name": r["video_name"]} for rid, r in WATCH_ROOMS.items()]
        return {"ok": True, "videos": vids, "rooms": rooms}

    @router.post("/api/watch/create")
    async def watch_create(request: Request):
        u = require_user(request)
        body = await request.json()
        fid = body.get("file_id")
        item = next((f for f in STATE["files"] if f["id"] == fid and f["type"] == "file"), None)
        if not item:
            raise HTTPException(status_code=404)
        rid = uuid.uuid4().hex[:8]
        WATCH_ROOMS[rid] = {
            "id": rid, "title": (body.get("title") or item["name"]).strip(),
            "video_name": item["name"], "video_url": f"/api/files/raw/{fid}",
            "host": u["username"], "clients": [],
        }
        return {"ok": True, "room_id": rid}

    @router.websocket("/ws/watch/{room_id}")
    async def ws_watch(websocket: WebSocket, room_id: str):
        room = WATCH_ROOMS.get(room_id)
        if not room:
            await websocket.close(code=4004)
            return
        sess = verify_session(websocket.cookies.get("vg_session"))
        uname = sess["username"] if sess else "Divák"
        await websocket.accept()
        room["clients"].append(websocket)
        await websocket.send_text(json.dumps({"type": "init", "title": room["title"], "video_url": room["video_url"]}))
        for c in list(room["clients"]):
            try:
                await c.send_text(json.dumps({"type": "count", "count": len(room["clients"])}))
            except Exception:
                pass
        try:
            while True:
                msg = json.loads(await websocket.receive_text())
                if msg.get("type") == "chat":
                    out = json.dumps({"type": "chat", "sender": uname, "text": str(msg.get("text", ""))[:300]})
                    for c in list(room["clients"]):
                        await c.send_text(out)
                elif msg.get("type") == "sync":
                    out = json.dumps({"type": "sync", "playing": bool(msg.get("playing")), "time": float(msg.get("time", 0))})
                    for c in list(room["clients"]):
                        if c is not websocket:
                            await c.send_text(out)
        except WebSocketDisconnect:
            if websocket in room["clients"]:
                room["clients"].remove(websocket)

    app.include_router(router)
