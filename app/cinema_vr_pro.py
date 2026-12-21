import re
import html
import json
import uuid
import time
from typing import Dict, Any, List
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse

CINEMA_PRO_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>VaultFlix Cinema PRO & 3D VR Sál</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap" rel="stylesheet">
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; font-family: 'Inter', sans-serif; background: #03050c; color: #f8fafc; min-height: 100vh; overflow-x: hidden; }
    .top { padding: 14px 24px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; border-bottom: 1px solid rgba(255,255,255,0.08); background: rgba(6,10,20,0.92); backdrop-filter: blur(16px); position: sticky; top: 0; z-index: 40; }
    .wrap { max-width: 1280px; margin: 0 auto; padding: 22px 20px 70px; }
    .btn { display: inline-flex; align-items: center; gap: 6px; padding: 9px 15px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.14); background: rgba(255,255,255,0.06); color: #fff; font-weight: 600; font-size: 13px; cursor: pointer; text-decoration: none; font-family: inherit; transition: 0.15s; }
    .btn:hover, .btn:focus { background: rgba(56,189,248,0.2); border-color: #38bdf8; outline: none; }
    .btn-primary { background: linear-gradient(135deg, #38bdf8, #6366f1); border: none; }
    .btn-sm { padding: 6px 11px; font-size: 12px; border-radius: 8px; }
    .pill { display: inline-block; padding: 3px 9px; border-radius: 99px; font-size: 11px; font-weight: 700; background: rgba(56,189,248,0.15); color: #38bdf8; }

    /* PŘEHRÁVAČ & 3D VR KINOSÁL */
    .cinema-layout { display: grid; grid-template-columns: 1fr 320px; gap: 16px; margin-bottom: 26px; }
    @media (max-width: 980px) { .cinema-layout { grid-template-columns: 1fr; } }
    .stage-box { position: relative; background: #000; border-radius: 20px; padding: 14px; border: 1px solid rgba(255,255,255,0.12); overflow: hidden; perspective: 1100px; }
    .ambilight { position: absolute; inset: -20px; filter: blur(60px); opacity: 0.42; pointer-events: none; transition: background 0.4s; background: radial-gradient(circle, rgba(56,189,248,0.45), transparent 70%); }
    .screen-3d { position: relative; z-index: 2; transition: transform 0.25s ease-out; transform-style: preserve-3d; }
    .stage-box.vr-mode { background: radial-gradient(circle at 50% 35%, #111827, #020308); padding: 38px 28px; box-shadow: inset 0 0 120px rgba(0,0,0,0.95); }
    .stage-box.vr-mode video { border-radius: 16px; box-shadow: 0 30px 90px rgba(56,189,248,0.28); border: 2px solid rgba(255,255,255,0.16); }
    video { width: 100%; max-height: 64vh; border-radius: 12px; background: #000; display: block; }

    .chat-box { background: rgba(13,19,34,0.9); border: 1px solid rgba(255,255,255,0.1); border-radius: 18px; padding: 16px; display: flex; flex-direction: column; height: 100%; min-height: 360px; max-height: 70vh; }
    .chat-msgs { flex: 1; overflow-y: auto; font-size: 13px; display: flex; flex-direction: column; gap: 8px; margin: 10px 0; }
    .msg-line { padding: 8px 10px; border-radius: 10px; background: rgba(255,255,255,0.04); }
    .input { width: 100%; padding: 9px 12px; border-radius: 10px; background: #040711; border: 1px solid rgba(255,255,255,0.15); color: #fff; font-size: 13px; outline: none; font-family: inherit; }

    .vid-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 14px; }
    .vid-card { background: rgba(13,19,34,0.9); border: 2px solid rgba(255,255,255,0.08); border-radius: 16px; padding: 16px; cursor: pointer; transition: 0.16s; display: flex; flex-direction: column; justify-content: space-between; gap: 10px; }
    .vid-card:hover, .vid-card.focused, .vid-card:focus { border-color: #38bdf8; transform: translateY(-3px) scale(1.01); background: rgba(56,189,248,0.09); outline: none; }
    .prog-bar { height: 5px; border-radius: 99px; background: rgba(255,255,255,0.1); overflow: hidden; }
    .prog-fill { height: 100%; background: #38bdf8; }
  </style>
</head>
<body>
  <header class="top">
    <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
      <strong style="font-size:18px;">🎬 VaultFlix Cinema PRO & 3D VR Sál</strong>
      <span class="pill" id="room-pill">SOLO KINO</span>
      <span class="pill" id="gp-pill" style="display:none; color:#34d399;">🎮 GAMEPAD AKTIVNÍ</span>
    </div>
    <div style="display:flex; gap:8px; flex-wrap:wrap;">
      <button class="btn btn-sm" onclick="toggleVrStage()">🥽 3D VR Kinosál</button>
      <button class="btn btn-sm btn-primary" onclick="createPartyRoom()">🍿 Watch Party s přáteli</button>
      <a class="btn btn-sm" href="/vr">VR OS 3D</a>
      <a class="btn btn-sm" href="/tv">TV Režim</a>
      <a class="btn btn-sm" href="/">← Zpět do OS</a>
    </div>
  </header>

  <div class="wrap">
    <div id="party-banner" style="display:none; padding:12px 16px; border-radius:14px; background:rgba(56,189,248,0.12); border:1px solid rgba(56,189,248,0.4); margin-bottom:16px; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
      <div><strong>🍿 Živá Watch Party místnost!</strong> Sdílej tento odkaz s přáteli (přehrávání je synchronizované): <span id="party-url" style="color:#38bdf8; font-family:monospace;"></span></div>
      <button class="btn btn-sm btn-primary" onclick="copyPartyUrl()">📋 Kopírovat pozvánku</button>
    </div>

    <div class="cinema-layout">
      <!-- KINO PLÁTNO -->
      <div class="stage-box" id="stage-box" onmousemove="onVrTilt(event)">
        <div class="ambilight" id="ambilight"></div>
        <div class="screen-3d" id="screen-3d">
          <video id="player" controls playsinline onplay="onPlayerSync('play')" onpause="onPlayerSync('pause')" onseeked="onPlayerSync('seek')"></video>
        </div>
        <div style="position:relative; z-index:3; display:flex; justify-content:space-between; align-items:center; margin-top:12px; flex-wrap:wrap; gap:8px;">
          <div>
            <strong id="now-title" style="font-size:16px;">Vyber film nebo video ze seznamu níže</strong>
            <div style="font-size:12px; color:#94a3b8;">Ovládání: Šipky / Enter (TV) • Gamepad • Mezerník = Play/Pause • F = Celá obrazovka</div>
          </div>
          <div style="display:flex; gap:6px;">
            <button class="btn btn-sm" id="btn-resume" style="display:none;" onclick="resumeLastPos()">▶️ Pokračovat</button>
            <button class="btn btn-sm" onclick="document.getElementById('player').requestFullscreen()">⛶ Celá obrazovka</button>
          </div>
        </div>
      </div>

      <!-- WATCH PARTY CHAT -->
      <aside class="chat-box">
        <div style="display:flex; justify-content:space-between; align-items:center;">
          <strong>💬 Kino Chat</strong>
          <span class="pill" id="chat-room-lbl">Lokální</span>
        </div>
        <div class="chat-msgs" id="chat-msgs">
          <div class="msg-line" style="color:#94a3b8;">Zapni Watch Party nahoře a pozvi přátele ke společnému sledování!</div>
        </div>
        <form onsubmit="sendChat(event)" style="display:flex; gap:6px;">
          <input class="input" id="chat-in" placeholder="Napsat zprávu..." required>
          <button class="btn btn-sm btn-primary" type="submit">Poslat</button>
        </form>
      </aside>
    </div>

    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:14px; flex-wrap:wrap; gap:10px;">
      <h2 style="margin:0; font-size:20px;">🎞️ Knihovna filmů a videí ze VFS</h2>
      <div style="display:flex; gap:8px;">
        <input class="input" id="ext-url" placeholder="Nebo vlož přímou .mp4 URL..." style="width:240px;">
        <button class="btn btn-sm" onclick="playExternal()">Přehrát URL</button>
      </div>
    </div>
    <div class="vid-grid" id="vid-grid"></div>
  </div>

  <script>
    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    function fmtTime(sec) { const s = Math.floor(sec || 0); return Math.floor(s/60) + ':' + String(s%60).padStart(2,'0'); }

    const player = document.getElementById('player');
    let VIDEOS = [], activeVideo = null, vrOn = false, roomCode = new URLSearchParams(location.search).get('room') || '';
    let isRemoteSync = false, lastProgressSave = 0, focusIdx = 0;

    async function loadVideos() {
      const r = await fetch('/api/cinema/videos' + (roomCode ? '?room=' + encodeURIComponent(roomCode) : ''));
      if (!r.ok) { location.href = '/welcome'; return; }
      const d = await r.json();
      VIDEOS = d.videos || [];
      renderGrid();
      if (roomCode) {
        initRoomUi();
      } else if (VIDEOS.length) {
        selectVideo(0, false);
      }
    }

    function renderGrid() {
      const g = document.getElementById('vid-grid');
      if (!VIDEOS.length) {
        g.innerHTML = '<div class="vid-card" style="grid-column:1/-1;"><strong>V tvém VFS zatím nejsou žádná videa (.mp4, .mkv, .webm).</strong><span style="color:#94a3b8;font-size:13px;">Nahraj video do VFS v dashboardu nebo vlož přímou MP4 URL výše.</span></div>';
        return;
      }
      g.innerHTML = VIDEOS.map((v, i) => {
        const pct = (v.duration > 0) ? Math.min(100, Math.round((v.position / v.duration) * 100)) : 0;
        return `<div class="vid-card ${i === focusIdx ? 'focused' : ''}" tabindex="0" onclick="selectVideo(${i}, true)" onkeydown="if(event.key==='Enter') selectVideo(${i}, true)">
          <div>
            <span class="pill">${esc(v.ext.toUpperCase())}</span>
            <h3 style="margin:10px 0 4px; font-size:15px; word-break:break-word;">${esc(v.name)}</h3>
            <div style="font-size:12px; color:#94a3b8;">${(v.size_bytes/(1024*1024)).toFixed(1)} MB ${v.position > 5 ? '• Uloženo v ' + fmtTime(v.position) : ''}</div>
          </div>
          <div class="prog-bar"><div class="prog-fill" style="width:${pct}%;"></div></div>
        </div>`;
      }).join('');
    }

    function selectVideo(idx, autoplay) {
      const v = VIDEOS[idx];
      if (!v) return;
      focusIdx = idx;
      activeVideo = v;
      renderGrid();
      player.src = v.url;
      document.getElementById('now-title').textContent = v.name;
      const resBtn = document.getElementById('btn-resume');
      if (v.position > 5) {
        resBtn.style.display = 'inline-flex';
        resBtn.textContent = '▶️ Pokračovat od ' + fmtTime(v.position);
      } else {
        resBtn.style.display = 'none';
      }
      if (autoplay) player.play().catch(() => {});
      if (roomCode) pushRoomState('load');
    }

    function resumeLastPos() {
      if (activeVideo && activeVideo.position > 5) {
        player.currentTime = activeVideo.position;
        player.play().catch(() => {});
      }
    }

    function playExternal() {
      const u = document.getElementById('ext-url').value.trim();
      if (!u) return;
      activeVideo = { id: 'ext', name: u.split('/').pop() || 'Externí stream', url: u, position: 0 };
      player.src = u;
      document.getElementById('now-title').textContent = activeVideo.name;
      player.play().catch(() => {});
    }

    // UKLÁDÁNÍ POZICE PŘEHRÁVÁNÍ
    player.addEventListener('timeupdate', () => {
      if (!activeVideo || activeVideo.id === 'ext') return;
      const now = Date.now();
      if (now - lastProgressSave > 5000 && player.currentTime > 3) {
        lastProgressSave = now;
        fetch('/api/cinema/progress', {
          method: 'POST', headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({ file_id: activeVideo.id, position: player.currentTime, duration: player.duration || 0 })
        }).catch(() => {});
      }
    });

    // 3D VR KINOSÁL + AMBILIGHT
    function toggleVrStage() {
      vrOn = !vrOn;
      document.getElementById('stage-box').classList.toggle('vr-mode', vrOn);
      if (!vrOn) document.getElementById('screen-3d').style.transform = 'none';
    }
    function onVrTilt(ev) {
      if (!vrOn) return;
      const r = ev.currentTarget.getBoundingClientRect();
      const dx = ((ev.clientX - r.left) / r.width - 0.5) * 14;
      const dy = ((ev.clientY - r.top) / r.height - 0.5) * -10;
      document.getElementById('screen-3d').style.transform = `rotateY(${dx.toFixed(1)}deg) rotateX(${dy.toFixed(1)}deg) scale(0.96)`;
    }

    // WATCH PARTY SYNCHRONIZACE
    async function createPartyRoom() {
      const fid = activeVideo ? activeVideo.id : (VIDEOS[0]?.id || '');
      const r = await fetch('/api/cinema/room/create', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ file_id: fid })
      });
      const d = await r.json();
      if (!r.ok) { alert(d.detail || 'Nelze vytvořit místnost'); return; }
      roomCode = d.room_code;
      history.replaceState(null, '', '?room=' + roomCode);
      initRoomUi();
    }

    function initRoomUi() {
      document.getElementById('room-pill').textContent = 'PARTY: ' + roomCode;
      document.getElementById('chat-room-lbl').textContent = roomCode;
      const ban = document.getElementById('party-banner');
      ban.style.display = 'flex';
      document.getElementById('party-url').textContent = location.origin + '/cinema?room=' + roomCode;
      setInterval(pollRoom, 2000);
      pollRoom();
    }

    function copyPartyUrl() {
      navigator.clipboard.writeText(location.origin + '/cinema?room=' + roomCode);
      alert('Pozvánka do Watch Party zkopírována!');
    }

    async function pushRoomState(evt) {
      if (!roomCode || isRemoteSync) return;
      await fetch('/api/cinema/room/' + encodeURIComponent(roomCode) + '/sync', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          file_id: activeVideo ? activeVideo.id : '',
          playing: !player.paused,
          time_pos: player.currentTime || 0,
          event: evt
        })
      }).catch(() => {});
    }

    function onPlayerSync(evt) { pushRoomState(evt); }

    async function pollRoom() {
      if (!roomCode) return;
      try {
        const r = await fetch('/api/cinema/room/' + encodeURIComponent(roomCode));
        if (!r.ok) return;
        const d = await r.json();
        isRemoteSync = true;
        if (d.file_id && (!activeVideo || activeVideo.id !== d.file_id)) {
          const idx = VIDEOS.findIndex(v => v.id === d.file_id);
          if (idx >= 0) selectVideo(idx, false);
        }
        if (typeof d.time_pos === 'number' && Math.abs((player.currentTime || 0) - d.time_pos) > 2.2) {
          player.currentTime = d.time_pos;
        }
        if (d.playing && player.paused) player.play().catch(() => {});
        if (!d.playing && !player.paused) player.pause();
        setTimeout(() => { isRemoteSync = false; }, 350);

        document.getElementById('chat-msgs').innerHTML = (d.messages || []).map(m =>
          `<div class="msg-line"><strong>${esc(m.sender)}:</strong> ${esc(m.text)}</div>`
        ).join('') || '<div class="msg-line" style="color:#94a3b8;">Místnost je připravena. Napiš první zprávu!</div>';
      } catch (e) {}
    }

    async function sendChat(e) {
      e.preventDefault();
      const inp = document.getElementById('chat-in');
      const txt = inp.value.trim();
      if (!txt) return;
      inp.value = '';
      if (!roomCode) {
        const box = document.getElementById('chat-msgs');
        box.innerHTML += `<div class="msg-line"><strong>Já:</strong> ${esc(txt)}</div>`;
        return;
      }
      await fetch('/api/cinema/room/' + encodeURIComponent(roomCode) + '/chat', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ text: txt })
      });
      pollRoom();
    }

    // TV KLÁVESNICE & GAMEPAD OVLÁDÁNÍ
    document.addEventListener('keydown', e => {
      if (document.activeElement && document.activeElement.tagName === 'INPUT') return;
      if (e.key === ' ') { e.preventDefault(); player.paused ? player.play() : player.pause(); }
      else if (e.key.toLowerCase() === 'f') { player.requestFullscreen(); }
      else if (e.key === 'ArrowRight' && VIDEOS.length) { focusIdx = (focusIdx + 1) % VIDEOS.length; renderGrid(); }
      else if (e.key === 'ArrowLeft' && VIDEOS.length) { focusIdx = (focusIdx - 1 + VIDEOS.length) % VIDEOS.length; renderGrid(); }
    });

    let lastGpAct = 0;
    setInterval(() => {
      const pads = navigator.getGamepads ? navigator.getGamepads() : [];
      const gp = pads[0];
      if (!gp) return;
      document.getElementById('gp-pill').style.display = 'inline-block';
      const now = Date.now();
      if (now - lastGpAct < 280) return;
      if (gp.buttons[0]?.pressed) { lastGpAct = now; selectVideo(focusIdx, true); }
      else if (gp.buttons[2]?.pressed) { lastGpAct = now; player.paused ? player.play() : player.pause(); }
      else if (gp.axes[0] > 0.6 && VIDEOS.length) { lastGpAct = now; focusIdx = (focusIdx + 1) % VIDEOS.length; renderGrid(); }
      else if (gp.axes[0] < -0.6 && VIDEOS.length) { lastGpAct = now; focusIdx = (focusIdx - 1 + VIDEOS.length) % VIDEOS.length; renderGrid(); }
    }, 120);

    loadVideos();
  </script>
</body>
</html>
"""


def register_cinema_vr_pro(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    STATE_LOCK = ctx["STATE_LOCK"]
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    save_state = ctx["save_state"]
    now_iso = ctx["now_iso"]

    STATE.setdefault("cinema_rooms", {})
    STATE.setdefault("watch_progress", {})

    @router.get("/cinema", response_class=HTMLResponse)
    def cinema_pro_page(request: Request, room: str = ""):
        if not current_user(request) and not (room and room in STATE.get("cinema_rooms", {})):
            return RedirectResponse(url="/welcome", status_code=302)
        return HTMLResponse(CINEMA_PRO_HTML)

    @router.get("/api/cinema/videos")
    def cinema_videos_api(request: Request, room: str = ""):
        import main as _m
        u = current_user(request)
        video_exts = getattr(_m, "VIDEO_EXTENSIONS", {"mp4", "mov", "avi", "webm", "mkv"})
        can_access = getattr(_m, "can_access_item", lambda usr, it: True)

        out: List[Dict[str, Any]] = []
        if u:
            prog_map = STATE.get("watch_progress", {})
            for f in STATE.get("files", []):
                if f.get("type") != "file" or f.get("trashed") or f.get("encrypted"):
                    continue
                ext = f["name"].rsplit(".", 1)[-1].lower() if "." in f["name"] else ""
                if ext in video_exts and can_access(u, f):
                    p = prog_map.get(f"{u['username'].lower()}:{f['id']}", {})
                    out.append({
                        "id": f["id"], "name": f["name"], "ext": ext,
                        "size_bytes": int(f.get("size_bytes", 0)),
                        "url": f"/api/files/raw/{f['id']}",
                        "position": float(p.get("position", 0)),
                        "duration": float(p.get("duration", 0)),
                    })
        elif room and room in STATE.get("cinema_rooms", {}):
            rm = STATE["cinema_rooms"][room]
            fid = rm.get("file_id")
            f = next((x for x in STATE.get("files", []) if x["id"] == fid and not x.get("trashed")), None)
            if f:
                ext = f["name"].rsplit(".", 1)[-1].lower() if "." in f["name"] else "mp4"
                out.append({
                    "id": f["id"], "name": f["name"], "ext": ext,
                    "size_bytes": int(f.get("size_bytes", 0)),
                    "url": f"/api/files/raw/{f['id']}",
                    "position": 0, "duration": 0,
                })
        else:
            raise HTTPException(status_code=401)
        return {"ok": True, "videos": out}

    @router.post("/api/cinema/progress")
    async def cinema_save_progress(request: Request):
        u = require_user(request)
        body = await request.json()
        fid = str(body.get("file_id") or "")
        pos = float(body.get("position") or 0)
        dur = float(body.get("duration") or 0)
        if fid:
            with STATE_LOCK:
                STATE.setdefault("watch_progress", {})[f"{u['username'].lower()}:{fid}"] = {
                    "position": pos, "duration": dur, "updated_at": now_iso()
                }
            save_state(STATE, sync_hf=False)
        return {"ok": True}

    @router.post("/api/cinema/room/create")
    async def cinema_room_create(request: Request):
        u = require_user(request)
        body = await request.json()
        code = uuid.uuid4().hex[:6].upper()
        with STATE_LOCK:
            STATE.setdefault("cinema_rooms", {})[code] = {
                "code": code, "host": u["username"],
                "file_id": str(body.get("file_id") or ""),
                "playing": False, "time_pos": 0.0,
                "messages": [{"sender": "System", "text": f"{u['username']} spustil Watch Party!", "at": now_iso()}],
                "created_at": now_iso(),
            }
        return {"ok": True, "room_code": code}

    @router.get("/api/cinema/room/{code}")
    def cinema_room_get(code: str):
        rm = STATE.get("cinema_rooms", {}).get(code.upper())
        if not rm:
            raise HTTPException(status_code=404, detail="Místnost neexistuje")
        return {"ok": True, **rm}

    @router.post("/api/cinema/room/{code}/sync")
    async def cinema_room_sync(code: str, request: Request):
        u = current_user(request)
        if not u:
            return {"ok": False}
        rm = STATE.get("cinema_rooms", {}).get(code.upper())
        if not rm:
            raise HTTPException(status_code=404)
        body = await request.json()
        with STATE_LOCK:
            if body.get("file_id"):
                rm["file_id"] = str(body["file_id"])
            if "playing" in body:
                rm["playing"] = bool(body["playing"])
            if "time_pos" in body:
                rm["time_pos"] = float(body["time_pos"])
        return {"ok": True}

    @router.post("/api/cinema/room/{code}/chat")
    async def cinema_room_chat(code: str, request: Request):
        u = current_user(request)
        rm = STATE.get("cinema_rooms", {}).get(code.upper())
        if not rm:
            raise HTTPException(status_code=404)
        txt = str((await request.json()).get("text") or "").strip()[:300]
        if txt:
            with STATE_LOCK:
                rm.setdefault("messages", []).append({
                    "sender": u["username"] if u else "Host",
                    "text": txt,
                    "at": now_iso(),
                })
                rm["messages"] = rm["messages"][-60:]
        return {"ok": True}

    app.include_router(router)
