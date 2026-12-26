import os
import json
import uuid
import html
import urllib.parse
from typing import Dict, Any, List
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Request
from fastapi.responses import HTMLResponse, RedirectResponse

# Aktivní WebRTC hostitelé (PC): { host_id: {"host_id", "owner", "pc_name", "ws", "viewers": {viewer_id: ws}} }
RTC_HOSTS: Dict[str, Dict[str, Any]] = {}

RTC_VIEWER_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>VaultGrid RTC — Low-Latency P2P Remote Desktop</title>
  <style>
    :root { --bg:#05070b; --panel:#0d111a; --border:rgba(255,255,255,0.1); --text:#f1f5f9; --muted:#94a3b8; --accent:#38bdf8; --ok:#10b981; --warn:#f59e0b; --bad:#ef4444; }
    * { box-sizing:border-box; }
    body { margin:0; font-family:Inter,system-ui,-apple-system,sans-serif; background:var(--bg); color:var(--text); height:100vh; display:flex; flex-direction:column; overflow:hidden; }
    .mono { font-family:ui-monospace,SFMono-Regular,Consolas,monospace; }
    .bar { height:48px; padding:0 14px; background:var(--panel); border-bottom:1px solid var(--border); display:flex; align-items:center; justify-content:space-between; gap:10px; flex-shrink:0; }
    .grp { display:flex; align-items:center; gap:8px; flex-wrap:wrap; }
    .btn { padding:6px 11px; border-radius:7px; border:1px solid var(--border); background:rgba(255,255,255,0.06); color:var(--text); font-size:12px; font-weight:600; cursor:pointer; text-decoration:none; }
    .btn:hover { background:rgba(255,255,255,0.12); }
    .btn-primary { background:var(--accent); color:#040711; border:none; }
    .btn-danger { background:rgba(239,68,68,0.18); color:#fca5a5; border-color:rgba(239,68,68,0.4); }
    select { padding:5px 9px; border-radius:7px; background:#06090f; color:var(--text); border:1px solid var(--border); font-size:12px; }
    .badge { padding:3px 8px; border-radius:99px; font-size:11px; font-weight:700; background:rgba(255,255,255,0.08); color:var(--muted); }
    .badge.ok { background:rgba(16,185,129,0.18); color:#34d399; }
    .badge.warn { background:rgba(245,158,11,0.18); color:#fbbf24; }
    .badge.bad { background:rgba(239,68,68,0.18); color:#fca5a5; }
    .stage { position:relative; flex:1; background:#000; display:grid; place-items:center; overflow:hidden; outline:none; }
    video { max-width:100%; max-height:100%; width:100%; height:100%; object-fit:contain; display:none; cursor:crosshair; }
    .overlay-msg { max-width:520px; text-align:center; padding:28px; border-radius:14px; background:rgba(13,17,26,0.92); border:1px solid var(--border); color:var(--muted); font-size:13.5px; line-height:1.6; }
    .stats-hud { position:absolute; top:10px; left:10px; padding:6px 10px; border-radius:8px; background:rgba(0,0,0,0.68); border:1px solid rgba(255,255,255,0.14); font-size:11px; color:#cbd5e1; display:none; pointer-events:none; backdrop-filter:blur(6px); }
    .chk { display:inline-flex; align-items:center; gap:5px; font-size:12px; color:#cbd5e1; cursor:pointer; }
  </style>
</head>
<body>
  <header class="bar">
    <div class="grp">
      <strong style="font-size:13.5px;">⚡ VaultGrid RTC</strong>
      <select id="host-sel"></select>
      <button class="btn btn-primary" id="btn-conn" onclick="toggleConnect()">Připojit</button>
      <span class="badge" id="state-badge">OFFLINE</span>
      <label class="chk"><input type="checkbox" id="chk-input" checked> Vstup (Myš + Klávesnice)</label>
      <label class="chk"><input type="checkbox" id="chk-stats" checked onchange="toggleStatsHud()"> HUD</label>
    </div>
    <div class="grp">
      <button class="btn" onclick="sendCombo('win+d')">Win+D</button>
      <button class="btn" onclick="sendCombo('ctrl+shift+esc')">TaskMgr</button>
      <button class="btn" onclick="sendCombo('alt+tab')">Alt+Tab</button>
      <button class="btn" onclick="document.getElementById('stage').requestFullscreen().catch(()=>{})">Fullscreen</button>
      <a class="btn" href="/my-pc">WS Fallback</a>
      <a class="btn" href="/">OS</a>
    </div>
  </header>

  <main class="stage" id="stage" tabindex="0">
    <video id="remote-video" autoplay playsinline muted></video>
    <div class="stats-hud mono" id="stats-hud">Čekám na WebRTC metriky...</div>
    <div class="overlay-msg" id="overlay-msg">
      <strong style="color:#f8fafc; font-size:15px;">Přímé P2P WebRTC spojení</strong><br><br>
      Vyber online PC nahoře a klikni na <strong>Připojit</strong>.<br>
      Hosta na Windows spustíš přes <code>python vaultgrid_rtc_host.py</code>.<br>
      <span style="font-size:12px; color:#64748b;">Video i vstup běží napřímo mezi zařízeními — nulový přenos přes Render server.</span>
    </div>
  </main>

  <script>
    let pc = null, ws = null, dcMove = null, dcCtrl = null;
    let statsTimer = null, lastBytes = 0, lastTs = 0, lastMoveTs = 0;

    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    function setStatus(text, cls) {
      const b = document.getElementById('state-badge');
      b.textContent = text;
      b.className = 'badge ' + (cls || '');
    }
    function toggleStatsHud() {
      const show = document.getElementById('chk-stats').checked && pc !== null;
      document.getElementById('stats-hud').style.display = show ? 'block' : 'none';
    }

    async function loadHosts() {
      const r = await fetch('/api/webrtc/hosts');
      if (!r.ok) { location.href = '/'; return; }
      const d = await r.json();
      const sel = document.getElementById('host-sel');
      const list = d.hosts || [];
      if (!list.length) {
        sel.innerHTML = '<option value="">Žádný RTC Host online</option>';
        return;
      }
      sel.innerHTML = list.map(h => `<option value="${esc(h.host_id)}">${esc(h.pc_name)} (${esc(h.owner)})</option>`).join('');
    }

    function cleanup() {
      if (statsTimer) { clearInterval(statsTimer); statsTimer = null; }
      try { if (dcMove) dcMove.close(); } catch (e) {}
      try { if (dcCtrl) dcCtrl.close(); } catch (e) {}
      try { if (pc) pc.close(); } catch (e) {}
      try { if (ws) ws.close(); } catch (e) {}
      pc = ws = dcMove = dcCtrl = null;
      const vid = document.getElementById('remote-video');
      vid.srcObject = null;
      vid.style.display = 'none';
      document.getElementById('overlay-msg').style.display = 'block';
      document.getElementById('stats-hud').style.display = 'none';
      document.getElementById('btn-conn').textContent = 'Připojit';
      document.getElementById('btn-conn').className = 'btn btn-primary';
      setStatus('OFFLINE', '');
    }

    async function toggleConnect() {
      if (pc || ws) { cleanup(); return; }
      const hostId = document.getElementById('host-sel').value;
      if (!hostId) { alert('Nejprve spusť vaultgrid_rtc_host.py na svém Windows PC.'); return; }

      setStatus('SIGNALLING...', 'warn');
      document.getElementById('btn-conn').textContent = 'Odpojit';
      document.getElementById('btn-conn').className = 'btn btn-danger';

      const iceCfg = await (await fetch('/api/webrtc/ice-config')).json();
      pc = new RTCPeerConnection({ iceServers: iceCfg.iceServers });

      // Transceiver pouze pro příjem videa
      pc.addTransceiver('video', { direction: 'recvonly' });

      // 1. Nespolehlivý rychlý kanál pro pohyb myší (0 blokování)
      dcMove = pc.createDataChannel('move', { ordered: false, maxRetransmits: 0 });
      // 2. Spolehlivý kanál pro kliky, kolečko a klávesy
      dcCtrl = pc.createDataChannel('ctrl', { ordered: true });

      pc.ontrack = (ev) => {
        const vid = document.getElementById('remote-video');
        vid.srcObject = ev.streams[0] || new MediaStream([ev.track]);
        vid.style.display = 'block';
        document.getElementById('overlay-msg').style.display = 'none';
        toggleStatsHud();
        vid.play().catch(() => {});
      };

      pc.oniceconnectionstatechange = () => {
        const st = pc.iceConnectionState;
        if (st === 'connected' || st === 'completed') setStatus('P2P CONNECTED', 'ok');
        else if (st === 'checking') setStatus('NEGOTIATING ICE...', 'warn');
        else if (st === 'disconnected') setStatus('DISCONNECTED', 'warn');
        else if (st === 'failed') { setStatus('ICE FAILED (NAT)', 'bad'); }
      };

      pc.onicecandidate = (ev) => {
        if (ev.candidate && ws && ws.readyState === WebSocket.OPEN) {
          ws.send(JSON.stringify({ type: 'ice', candidate: ev.candidate }));
        }
      };

      const wsProto = location.protocol === 'https:' ? 'wss://' : 'ws://';
      ws = new WebSocket(`${wsProto}${location.host}/ws/webrtc?role=viewer&host_id=${encodeURIComponent(hostId)}`);

      ws.onopen = async () => {
        const offer = await pc.createOffer();
        await pc.setLocalDescription(offer);
        ws.send(JSON.stringify({ type: 'offer', sdp: offer.sdp, sdpType: offer.type }));
        startStatsLoop();
      };

      ws.onmessage = async (ev) => {
        const msg = JSON.parse(ev.data);
        if (msg.type === 'answer' && pc) {
          await pc.setRemoteDescription({ type: msg.sdpType || 'answer', sdp: msg.sdp });
        } else if (msg.type === 'ice' && msg.candidate && pc) {
          try { await pc.addIceCandidate(msg.candidate); } catch (e) {}
        } else if (msg.type === 'error') {
          alert(msg.message || 'Signalling chyba');
          cleanup();
        }
      };

      ws.onclose = () => { if (pc) cleanup(); };
    }

    function startStatsLoop() {
      lastBytes = 0; lastTs = performance.now();
      statsTimer = setInterval(async () => {
        if (!pc) return;
        const stats = await pc.getStats();
        let fps = '-', kbps = '-', rtt = '-', pathType = '-';
        let localCandId = '', resStr = '';
        stats.forEach(s => {
          if (s.type === 'inbound-rtp' && s.kind === 'video') {
            if (typeof s.framesPerSecond === 'number') fps = Math.round(s.framesPerSecond);
            if (s.frameWidth && s.frameHeight) resStr = `${s.frameWidth}x${s.frameHeight}`;
            const now = performance.now();
            if (lastBytes > 0 && now > lastTs) {
              const dt = (now - lastTs) / 1000;
              kbps = (((s.bytesReceived - lastBytes) * 8) / 1000 / dt).toFixed(0);
            }
            lastBytes = s.bytesReceived || 0;
            lastTs = now;
          }
          if (s.type === 'candidate-pair' && s.state === 'succeeded') {
            if (typeof s.currentRoundTripTime === 'number') rtt = Math.round(s.currentRoundTripTime * 1000);
            localCandId = s.localCandidateId || '';
          }
        });
        if (localCandId && stats.get(localCandId)) {
          pathType = stats.get(localCandId).candidateType || '-';
        }
        document.getElementById('stats-hud').textContent = `${resStr || 'Video'} | ${fps} FPS | ${kbps} kbps | RTT ${rtt} ms | ${pathType.toUpperCase()}`;
      }, 1000);
    }

    // === VSTUPY PŘES WEBRTC DATACHANNEL ===
    function videoNormCoords(ev) {
      const vid = document.getElementById('remote-video');
      const r = vid.getBoundingClientRect();
      if (!vid.videoWidth || !vid.videoHeight) return null;
      const vidRatio = vid.videoWidth / vid.videoHeight;
      const boxRatio = r.width / r.height;
      let drawW = r.width, drawH = r.height, offX = 0, offY = 0;
      if (vidRatio > boxRatio) {
        drawH = r.width / vidRatio;
        offY = (r.height - drawH) / 2;
      } else {
        drawW = r.height * vidRatio;
        offX = (r.width - drawW) / 2;
      }
      const x = (ev.clientX - r.left - offX) / drawW;
      const y = (ev.clientY - r.top - offY) / drawH;
      if (x < 0 || x > 1 || y < 0 || y > 1) return null;
      return { x: Number(x.toFixed(4)), y: Number(y.toFixed(4)) };
    }

    function sendCtrl(obj) {
      if (!document.getElementById('chk-input').checked) return;
      if (dcCtrl && dcCtrl.readyState === 'open') dcCtrl.send(JSON.stringify(obj));
    }

    const vidEl = document.getElementById('remote-video');
    vidEl.addEventListener('mousemove', (ev) => {
      if (!document.getElementById('chk-input').checked) return;
      if (!dcMove || dcMove.readyState !== 'open') return;
      const now = performance.now();
      if (now - lastMoveTs < 14) return;
      lastMoveTs = now;
      const pt = videoNormCoords(ev);
      if (pt) dcMove.send(JSON.stringify({ t: 'mm', x: pt.x, y: pt.y }));
    });
    vidEl.addEventListener('mousedown', (ev) => {
      document.getElementById('stage').focus();
      const pt = videoNormCoords(ev);
      if (pt) sendCtrl({ t: 'md', x: pt.x, y: pt.y, b: ev.button });
    });
    vidEl.addEventListener('mouseup', (ev) => {
      const pt = videoNormCoords(ev);
      if (pt) sendCtrl({ t: 'mu', x: pt.x, y: pt.y, b: ev.button });
    });
    vidEl.addEventListener('contextmenu', (ev) => ev.preventDefault());
    vidEl.addEventListener('wheel', (ev) => {
      ev.preventDefault();
      sendCtrl({ t: 'wh', dy: Math.round(ev.deltaY) });
    }, { passive: false });

    const stage = document.getElementById('stage');
    stage.addEventListener('keydown', (ev) => {
      if (!document.getElementById('chk-input').checked || !dcCtrl || dcCtrl.readyState !== 'open') return;
      ev.preventDefault();
      sendCtrl({ t: 'kd', code: ev.code, key: ev.key });
    });
    stage.addEventListener('keyup', (ev) => {
      if (!document.getElementById('chk-input').checked || !dcCtrl || dcCtrl.readyState !== 'open') return;
      ev.preventDefault();
      sendCtrl({ t: 'ku', code: ev.code, key: ev.key });
    });

    function sendCombo(combo) {
      sendCtrl({ t: 'combo', combo });
    }

    loadHosts();
    setInterval(() => { if (!pc && !ws) loadHosts(); }, 6000);
  </script>
</body>
</html>
"""


def register_webrtc_engine(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    verify_session = ctx["verify_session"]
    resolve_api_token = ctx["resolve_api_token"]

    @router.get("/rtc-pc", response_class=HTMLResponse)
    def rtc_viewer_page(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(RTC_VIEWER_HTML)

    @router.get("/api/webrtc/ice-config")
    def rtc_ice_config(request: Request):
        require_user(request)
        servers: List[Dict[str, Any]] = [
            {"urls": ["stun:stun.l.google.com:19302", "stun:stun1.l.google.com:19302", "stun:stun.cloudflare.com:3478"]}
        ]
        turn_url = os.getenv("TURN_URL", "").strip()
        if turn_url:
            entry: Dict[str, Any] = {"urls": [u.strip() for u in turn_url.split(",") if u.strip()]}
            if os.getenv("TURN_USER"):
                entry["username"] = os.getenv("TURN_USER").strip()
            if os.getenv("TURN_PASS"):
                entry["credential"] = os.getenv("TURN_PASS").strip()
            servers.append(entry)
        return {"ok": True, "iceServers": servers}

    @router.get("/api/webrtc/hosts")
    def rtc_list_hosts(request: Request):
        u = require_user(request)
        out = [
            {"host_id": hid, "owner": h["owner"], "pc_name": h["pc_name"], "viewers": len(h["viewers"])}
            for hid, h in RTC_HOSTS.items()
            if u.get("role") in ("admin", "superadmin") or h["owner"].lower() == u["username"].lower()
        ]
        return {"ok": True, "hosts": out}

    @router.websocket("/ws/webrtc")
    async def ws_webrtc_signalling(websocket: WebSocket):
        role = (websocket.query_params.get("role") or "").strip().lower()

        if role == "host":
            token = websocket.query_params.get("token", "")
            owner = resolve_api_token(f"Bearer {token}") if token else None
            if not owner:
                await websocket.close(code=4001)
                return
            pc_name = (websocket.query_params.get("pc") or "Windows-PC").strip()[:40]
            host_id = f"{owner}:{pc_name}"
            await websocket.accept()
            RTC_HOSTS[host_id] = {"host_id": host_id, "owner": owner, "pc_name": pc_name, "ws": websocket, "viewers": {}}
            try:
                while True:
                    msg = json.loads(await websocket.receive_text())
                    vid = msg.get("viewer_id")
                    v_ws = RTC_HOSTS[host_id]["viewers"].get(vid)
                    if v_ws:
                        await v_ws.send_text(json.dumps({k: v for k, v in msg.items() if k != "viewer_id"}))
            except (WebSocketDisconnect, Exception):
                pass
            finally:
                RTC_HOSTS.pop(host_id, None)
            return

        if role == "viewer":
            sess = verify_session(websocket.cookies.get("vg_session"))
            if not sess:
                await websocket.close(code=4001)
                return
            host_id = websocket.query_params.get("host_id", "")
            host = RTC_HOSTS.get(host_id)
            if not host:
                await websocket.accept()
                await websocket.send_text(json.dumps({"type": "error", "message": "RTC Host není online."}))
                await websocket.close()
                return
            if sess["role"] not in ("admin", "superadmin") and host["owner"].lower() != sess["username"].lower():
                await websocket.close(code=4003)
                return

            viewer_id = uuid.uuid4().hex[:8]
            await websocket.accept()
            host["viewers"][viewer_id] = websocket
            try:
                while True:
                    msg = json.loads(await websocket.receive_text())
                    msg["viewer_id"] = viewer_id
                    await host["ws"].send_text(json.dumps(msg))
            except (WebSocketDisconnect, Exception):
                pass
            finally:
                if host_id in RTC_HOSTS:
                    RTC_HOSTS[host_id]["viewers"].pop(viewer_id, None)
                try:
                    await host["ws"].send_text(json.dumps({"type": "viewer_left", "viewer_id": viewer_id}))
                except Exception:
                    pass
            return

        await websocket.close(code=4000)

    app.include_router(router)
