import os
import json
import time
import uuid
import socket
import asyncio
from typing import Dict, Any, Set, Optional
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Request, HTTPException
from fastapi.responses import HTMLResponse


RTC_HOSTS: Dict[str, Dict[str, Any]] = {}
RTC_VIEWERS: Dict[str, WebSocket] = {}


def _send_wol_magic(mac_str: str, broadcast_ip: str = "255.255.255.255", port: int = 9) -> bool:
    clean = mac_str.replace(":", "").replace("-", "").replace(".", "").strip()
    if len(clean) != 12:
        return False
    data = bytes.fromhex("FF" * 6 + clean * 16)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        s.sendto(data, (broadcast_ip, port))
    return True


def register_webrtc_engine(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    require_user = ctx["require_user"]
    verify_session = ctx["verify_session"]
    resolve_api_token = ctx["resolve_api_token"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]
    STATE = ctx["STATE"]
    STATE_LOCK = ctx["STATE_LOCK"]

    STATE.setdefault("rtc_saved_macs", [])

    @router.websocket("/ws/webrtc")
    async def ws_webrtc(websocket: WebSocket):
        role = websocket.query_params.get("role", "viewer")
        host_id = (websocket.query_params.get("host_id") or "default-pc").strip()
        host_name = websocket.query_params.get("name", host_id)
        token = websocket.query_params.get("token", "")

        u_sess = verify_session(websocket.cookies.get("vg_session"))
        if not u_sess and not resolve_api_token(f"Bearer {token}"):
            await websocket.close(code=4401)
            return

        await websocket.accept()
        viewer_id = f"vw_{uuid.uuid4().hex[:8]}"

        if role == "host":
            RTC_HOSTS[host_id] = {
                "host_id": host_id,
                "name": host_name,
                "ws": websocket,
                "viewers": set(),
                "stats": {},
                "connected_at": now_iso(),
            }
            add_audit("webrtc", "RTC_HOST_ONLINE", "INFO", f"PC '{host_name}' připraveno na P2P WebRTC")
        else:
            RTC_VIEWERS[viewer_id] = websocket
            if host_id in RTC_HOSTS:
                RTC_HOSTS[host_id]["viewers"].add(viewer_id)
                try:
                    await RTC_HOSTS[host_id]["ws"].send_text(json.dumps({
                        "type": "viewer_joined",
                        "viewer_id": viewer_id,
                    }))
                except Exception:
                    pass

        try:
            while True:
                raw = await websocket.receive_text()
                msg = json.loads(raw)
                mtype = msg.get("type")

                if role == "host":
                    if mtype == "stats":
                        RTC_HOSTS[host_id]["stats"] = msg.get("stats", {})
                        for vid in list(RTC_HOSTS[host_id]["viewers"]):
                            v_ws = RTC_VIEWERS.get(vid)
                            if v_ws:
                                try:
                                    await v_ws.send_text(raw)
                                except Exception:
                                    pass
                    else:
                        target_vid = msg.get("viewer_id")
                        if target_vid and target_vid in RTC_VIEWERS:
                            try:
                                await RTC_VIEWERS[target_vid].send_text(raw)
                            except Exception:
                                pass
                else:
                    msg["viewer_id"] = viewer_id
                    if host_id in RTC_HOSTS:
                        try:
                            await RTC_HOSTS[host_id]["ws"].send_text(json.dumps(msg))
                        except Exception:
                            pass
        except WebSocketDisconnect:
            pass
        except Exception:
            pass
        finally:
            if role == "host":
                if host_id in RTC_HOSTS and RTC_HOSTS[host_id]["ws"] is websocket:
                    for vid in list(RTC_HOSTS[host_id]["viewers"]):
                        v_ws = RTC_VIEWERS.get(vid)
                        if v_ws:
                            try:
                                await v_ws.send_text(json.dumps({"type": "host_offline"}))
                            except Exception:
                                pass
                    RTC_HOSTS.pop(host_id, None)
            else:
                RTC_VIEWERS.pop(viewer_id, None)
                if host_id in RTC_HOSTS:
                    RTC_HOSTS[host_id]["viewers"].discard(viewer_id)
                    try:
                        await RTC_HOSTS[host_id]["ws"].send_text(json.dumps({
                            "type": "viewer_left",
                            "viewer_id": viewer_id,
                        }))
                    except Exception:
                        pass

    @router.get("/api/webrtc/hosts")
    def api_rtc_hosts(request: Request):
        require_user(request)
        return {
            "ok": True,
            "hosts": [
                {
                    "host_id": k,
                    "name": v["name"],
                    "viewers": len(v["viewers"]),
                    "stats": v.get("stats", {}),
                    "connected_at": v["connected_at"],
                }
                for k, v in RTC_HOSTS.items()
            ],
            "saved_macs": STATE.get("rtc_saved_macs", []),
        }

    @router.post("/api/webrtc/wol")
    async def api_rtc_wol(request: Request):
        u = require_user(request)
        body = await request.json()
        mac = str(body.get("mac") or "").strip()
        label = str(body.get("label") or "Moje PC").strip()[:60]
        bcast = str(body.get("broadcast") or "255.255.255.255").strip()
        if not _send_wol_magic(mac, bcast):
            raise HTTPException(status_code=400, detail="Neplatný formát MAC adresy (použij AA:BB:CC:DD:EE:FF)")
        with STATE_LOCK:
            macs = STATE.setdefault("rtc_saved_macs", [])
            if not any(m["mac"].lower() == mac.lower() for m in macs):
                macs.append({"mac": mac.upper(), "label": label})
        add_audit(u["username"], "RTC_WOL", "INFO", f"Odeslán Wake-on-LAN paket na {mac} ({label})")
        return {"ok": True, "mac": mac.upper(), "label": label}

    @router.get("/api/webrtc/ice-config")
    def api_rtc_ice(request: Request):
        require_user(request)
        ice = [
            {"urls": "stun:stun.l.google.com:19302"},
            {"urls": "stun:stun1.l.google.com:19302"},
        ]
        turn_url = os.getenv("TURN_URL", "").strip()
        if turn_url:
            ice.append({
                "urls": turn_url,
                "username": os.getenv("TURN_USER", "vaultgrid"),
                "credential": os.getenv("TURN_PASS", ""),
            })
        return {"ok": True, "iceServers": ice}

    @router.get("/rtc-pc", response_class=HTMLResponse)
    def rtc_viewer_page(request: Request):
        require_user(request)
        return HTMLResponse(RTC_VIEWER_HTML)

    app.include_router(router)


RTC_VIEWER_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>VaultRemote P2P Desktop</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@500;600;700;800&family=JetBrains+Mono:wght@500;600&display=swap" rel="stylesheet">
  <style>
    :root { --bg:#05070C; --card:rgba(13,18,30,0.94); --border:rgba(255,255,255,0.1); --text:#f8fafc; --muted:#94a3b8; --accent:#38bdf8; --ok:#22c55e; --bad:#ef4444; }
    * { box-sizing:border-box; }
    body { margin:0; background:var(--bg); color:var(--text); font-family:Inter,system-ui,sans-serif; height:100vh; display:flex; flex-direction:column; overflow:hidden; }
    .mono { font-family:'JetBrains Mono', monospace; font-variant-numeric:tabular-nums; }
    .bar { min-height:52px; padding:6px 14px; background:var(--card); border-bottom:1px solid var(--border); display:flex; align-items:center; justify-content:space-between; gap:10px; flex-wrap:wrap; z-index:20; }
    .grp { display:flex; align-items:center; gap:7px; flex-wrap:wrap; }
    .btn { padding:7px 12px; border-radius:9px; border:1px solid var(--border); background:rgba(255,255,255,0.06); color:#fff; font-weight:700; font-size:12px; cursor:pointer; display:inline-flex; align-items:center; gap:5px; }
    .btn:hover { background:rgba(255,255,255,0.12); }
    .btn-pri { background:linear-gradient(135deg,#38bdf8,#6366f1); color:#fff; border:none; }
    .btn-ok { background:linear-gradient(135deg,#22c55e,#10b981); color:#031108; border:none; }
    .btn-warn { background:rgba(245,158,11,0.16); color:#fbbf24; border-color:rgba(245,158,11,0.4); }
    .sel, .inp { padding:6px 10px; border-radius:8px; background:#03050a; border:1px solid var(--border); color:#fff; font-size:12px; outline:none; }
    .stage { flex:1; position:relative; display:grid; place-items:center; background:#000; overflow:hidden; }
    .stage.drop-hi { outline:3px dashed var(--ok); outline-offset:-10px; }
    video { width:100%; height:100%; object-fit:contain; cursor:crosshair; }
    .hud { position:absolute; top:12px; right:12px; background:rgba(5,7,12,0.82); backdrop-filter:blur(12px); border:1px solid var(--border); border-radius:12px; padding:8px 13px; font-size:11.5px; pointer-events:none; display:flex; gap:12px; }
    .pill { padding:3px 9px; border-radius:99px; font-size:10.5px; font-weight:800; background:rgba(34,197,94,0.15); color:var(--ok); border:1px solid rgba(34,197,94,0.3); }
    .pill.off { background:rgba(239,68,68,0.15); color:var(--bad); border-color:rgba(239,68,68,0.3); }
    .modal-bg { position:fixed; inset:0; background:rgba(2,4,10,0.8); backdrop-filter:blur(10px); display:none; place-items:center; z-index:100; padding:16px; }
    .modal { width:min(440px,94vw); background:#0d121e; border:1px solid var(--border); border-radius:18px; padding:20px; }
  </style>
</head>
<body>
  <header class="bar">
    <div class="grp">
      <strong style="font-size:14px;">VaultRemote P2P</strong>
      <select class="sel" id="host-sel"></select>
      <button class="btn btn-ok" onclick="connectRtc()">Připojit</button>
      <button class="btn" onclick="refreshHosts()">Obnovit</button>
      <button class="btn btn-warn" onclick="openWolModal()">Wake-on-LAN</button>
    </div>
    <div class="grp">
      <span class="pill off" id="rtc-state">ODPOJENO</span>
      <select class="sel" id="qual-sel" onchange="sendHostCmd('set_quality', {mode:this.value})">
        <option value="smooth">Režim: 60 FPS Plynulý</option>
        <option value="text">Režim: Ostrý text (4K)</option>
      </select>
      <button class="btn" onclick="sendHostCmd('switch_monitor', {})" title="Přepnout monitor">Monitor</button>
      <button class="btn" id="btn-priv" onclick="togglePrivacy()" title="Zhasnout fyzický monitor doma">Clona</button>
      <button class="btn" onclick="openClipModal()">Schránka</button>
      <button class="btn" onclick="toggleFs()">Celá obrazovka</button>
    </div>
  </header>

  <div class="stage" id="rtc-stage">
    <video id="rtc-vid" autoplay playsinline muted></video>
    <div class="hud mono" id="rtc-hud">
      <span>FPS: <strong id="hud-fps" style="color:var(--ok);">0</strong></span>
      <span>RTT: <strong id="hud-rtt" style="color:var(--accent);">--</strong> ms</span>
      <span>TOK: <strong id="hud-bw">0</strong> kbps</span>
      <span id="hud-hint" style="color:var(--muted);">Přetáhni soubor pro přenos na PC</span>
    </div>
  </div>

  <!-- MODÁLY PRO WOL A SCHRÁNKU -->
  <div class="modal-bg" id="m-bg" onclick="if(event.target===this)this.style.display='none'">
    <div class="modal" id="m-box"></div>
  </div>

  <script>
    let pc = null, dc = null, ws = null, lastBytes = 0, lastTs = 0, statsTimer = null, privOn = false;
    const vid = document.getElementById('rtc-vid');
    const stage = document.getElementById('rtc-stage');

    async function refreshHosts() {
      const r = await fetch('/api/webrtc/hosts');
      const d = await r.json();
      const sel = document.getElementById('host-sel');
      sel.innerHTML = (d.hosts || []).map(h => `<option value="${h.host_id}">${h.name} (${h.host_id})</option>`).join('')
        || '<option value="">Žádné online PC</option>';
      window._savedMacs = d.saved_macs || [];
    }

    function setBadge(txt, ok) {
      const el = document.getElementById('rtc-state');
      el.textContent = txt;
      el.className = 'pill ' + (ok ? '' : 'off');
    }

    function sendCtrl(obj) {
      const raw = JSON.stringify(obj);
      if (dc && dc.readyState === 'open') dc.send(raw);
      else if (ws && ws.readyState === WebSocket.OPEN) ws.send(raw);
    }

    function sendHostCmd(action, payload) {
      sendCtrl({ type: 'cmd', action, ...payload });
    }

    function togglePrivacy() {
      privOn = !privOn;
      document.getElementById('btn-priv').classList.toggle('btn-pri', privOn);
      sendHostCmd('privacy_curtain', { enabled: privOn });
    }

    function openClipModal() {
      const m = document.getElementById('m-box');
      m.innerHTML = `<h3 style="margin:0 0 10px;">Odeslat text do schránky PC</h3>
        <textarea class="inp" id="clip-txt" rows="4" style="width:100%;margin-bottom:10px;" placeholder="Vlož text, heslo nebo odkaz..."></textarea>
        <div style="display:flex;gap:8px;justify-content:flex-end;">
          <button class="btn" onclick="document.getElementById('m-bg').style.display='none'">Zavřít</button>
          <button class="btn btn-ok" onclick="sendHostCmd('clipboard_paste',{text:document.getElementById('clip-txt').value});document.getElementById('m-bg').style.display='none'">Odeslat na PC</button>
        </div>`;
      document.getElementById('m-bg').style.display = 'grid';
    }

    function openWolModal() {
      const m = document.getElementById('m-box');
      const saved = (window._savedMacs || []).map(x => `<button class="btn" onclick="triggerWol('${x.mac}','${x.label}')">${x.label} (${x.mac})</button>`).join('');
      m.innerHTML = `<h3 style="margin:0 0 8px;">Smart Wake-on-LAN Chain</h3>
        <div style="font-size:12px;color:var(--muted);margin-bottom:10px;">Probudí PC po síti a automaticky se připojí, jakmile naběhne WebRTC Host.</div>
        ${saved ? `<div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:10px;">${saved}</div>` : ''}
        <input class="inp" id="wol-mac" placeholder="MAC adresa (AA:BB:CC:DD:EE:FF)" style="width:100%;margin-bottom:8px;">
        <input class="inp" id="wol-lbl" placeholder="Název PC" value="Moje PC" style="width:100%;margin-bottom:10px;">
        <button class="btn btn-ok" style="width:100%;" onclick="triggerWol(document.getElementById('wol-mac').value,document.getElementById('wol-lbl').value)">Probudit a čekat na PC</button>`;
      document.getElementById('m-bg').style.display = 'grid';
    }

    async function triggerWol(mac, label) {
      const r = await fetch('/api/webrtc/wol', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({mac, label}) });
      if (!r.ok) { alert('Neplatná MAC adresa'); return; }
      document.getElementById('m-bg').style.display = 'none';
      setBadge('PROBOUZÍM PC...', false);
      const timer = setInterval(async () => {
        await refreshHosts();
        const sel = document.getElementById('host-sel');
        if (sel.value) { clearInterval(timer); connectRtc(); }
      }, 2500);
      setTimeout(() => clearInterval(timer), 60000);
    }

    async function connectRtc() {
      const hostId = document.getElementById('host-sel').value;
      if (!hostId) return alert('Žádný WebRTC PC Host není online.');
      if (pc) pc.close();
      if (ws) ws.close();

      setBadge('PŘIPOJOVÁNÍ P2P...', false);
      const iceCfg = await (await fetch('/api/webrtc/ice-config')).json();
      pc = new RTCPeerConnection({ iceServers: iceCfg.iceServers });

      pc.ontrack = (ev) => {
        if (vid.srcObject !== ev.streams[0]) vid.srcObject = ev.streams[0];
      };
      pc.onconnectionstatechange = () => {
        if (pc.connectionState === 'connected') { setBadge('P2P AKTIVNÍ', true); startStats(); }
        else if (pc.connectionState === 'disconnected' || pc.connectionState === 'failed') setBadge('SPOJENÍ PŘERUŠENO', false);
      };

      dc = pc.createDataChannel('input', { ordered: false, maxRetransmits: 0 });
      pc.ondatachannel = (ev) => {
        ev.channel.onmessage = (m) => console.log('Host DC:', m.data);
      };

      const proto = location.protocol === 'https:' ? 'wss:' : 'ws:';
      ws = new WebSocket(`${proto}//${location.host}/ws/webrtc?role=viewer&host_id=${encodeURIComponent(hostId)}`);

      pc.onicecandidate = (ev) => {
        if (ev.candidate && ws.readyState === WebSocket.OPEN) {
          ws.send(JSON.stringify({ type: 'ice', candidate: ev.candidate }));
        }
      };

      ws.onopen = async () => {
        pc.addTransceiver('video', { direction: 'recvonly' });
        const offer = await pc.createOffer();
        await pc.setLocalDescription(offer);
        ws.send(JSON.stringify({ type: 'offer', sdp: offer.sdp, sdpType: offer.type }));
      };

      ws.onmessage = async (ev) => {
        const msg = JSON.parse(ev.data);
        if (msg.type === 'answer') {
          await pc.setRemoteDescription(new RTCSessionDescription({ type: 'answer', sdp: msg.sdp }));
        } else if (msg.type === 'ice' && msg.candidate) {
          try { await pc.addIceCandidate(new RTCIceCandidate(msg.candidate)); } catch(e) {}
        } else if (msg.type === 'host_offline') {
          setBadge('PC ODPOJENO', false);
        }
      };
    }

    function startStats() {
      if (statsTimer) clearInterval(statsTimer);
      statsTimer = setInterval(async () => {
        if (!pc) return;
        const rep = await pc.getStats();
        rep.forEach(s => {
          if (s.type === 'inbound-rtp' && s.kind === 'video') {
            document.getElementById('hud-fps').textContent = Math.round(s.framesPerSecond || 0);
            const now = performance.now();
            if (lastTs) {
              const kbps = Math.round(((s.bytesReceived - lastBytes) * 8) / (now - lastTs));
              document.getElementById('hud-bw').textContent = Math.max(0, kbps);
            }
            lastBytes = s.bytesReceived; lastTs = now;
          }
          if (s.type === 'candidate-pair' && s.state === 'succeeded') {
            document.getElementById('hud-rtt').textContent = Math.round((s.currentRoundTripTime || 0) * 1000);
          }
        });
      }, 1000);
    }

    function normCoords(e) {
      const r = vid.getBoundingClientRect();
      return { x: (e.clientX - r.left) / r.width, y: (e.clientY - r.top) / r.height };
    }
    vid.addEventListener('mousemove', (e) => { const p = normCoords(e); sendCtrl({ type:'mouse_move', x:p.x, y:p.y }); });
    vid.addEventListener('mousedown', (e) => { const p = normCoords(e); sendCtrl({ type:'mouse_down', button:e.button, x:p.x, y:p.y }); });
    vid.addEventListener('mouseup', (e) => { const p = normCoords(e); sendCtrl({ type:'mouse_up', button:e.button, x:p.x, y:p.y }); });
    vid.addEventListener('wheel', (e) => { e.preventDefault(); sendCtrl({ type:'wheel', dy:e.deltaY }); }, { passive: false });
    vid.addEventListener('contextmenu', (e) => e.preventDefault());
    window.addEventListener('keydown', (e) => {
      if (document.activeElement && ['INPUT','TEXTAREA','SELECT'].includes(document.activeElement.tagName)) return;
      if (pc && pc.connectionState === 'connected') { e.preventDefault(); sendCtrl({ type:'key_down', key:e.key, code:e.code }); }
    });
    window.addEventListener('keyup', (e) => {
      if (document.activeElement && ['INPUT','TEXTAREA','SELECT'].includes(document.activeElement.tagName)) return;
      if (pc && pc.connectionState === 'connected') { sendCtrl({ type:'key_up', key:e.key, code:e.code }); }
    });

    // Drag & drop souborů přímo na vzdálenou plochu
    stage.addEventListener('dragover', (e) => { e.preventDefault(); stage.classList.add('drop-hi'); });
    stage.addEventListener('dragleave', () => stage.classList.remove('drop-hi'));
    stage.addEventListener('drop', async (e) => {
      e.preventDefault(); stage.classList.remove('drop-hi');
      const files = e.dataTransfer.files; if (!files || !files.length) return;
      const hint = document.getElementById('hud-hint');
      for (const f of Array.from(files)) {
        hint.textContent = 'Odesílám ' + f.name + '...';
        const fd = new FormData(); fd.append('file', f);
        const r = await fetch('/api/files/upload', { method:'POST', body:fd });
        if (r.ok) {
          const d = await r.json();
          sendHostCmd('fetch_file', { file_id: d.id, name: f.name });
        }
      }
      hint.textContent = 'Soubor doručen!';
      setTimeout(() => { hint.textContent = 'Přetáhni soubor pro přenos na PC'; }, 3000);
    });

    function toggleFs() {
      if (!document.fullscreenElement) stage.requestFullscreen().catch(() => {});
      else document.exitFullscreen();
    }
    refreshHosts();
  </script>
</body>
</html>
"""
