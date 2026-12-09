import json
import html
from typing import Dict, Any, List
from fastapi import APIRouter, Request, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse

VR_SYNC_PEERS: Dict[str, List[Dict[str, Any]]] = {}

DEFAULT_VR_CFG: Dict[str, Any] = {
    "ipd": 0.064,
    "fov": 78,
    "dist": 3.6,
    "curve": 5.5,
    "scale": 1.0,
    "env": "space",
    "dwell": True,
    "pixel_ratio": 1.5,
    "stereo": False,
}

VR_REMOTE_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <link rel="manifest" href="/manifest.json">
  <title>__INSTANCE__ — VR Ovladač & Nastavení</title>
  <style>
    :root { --bg:#040711; --card:#0d1526; --elev:#16223b; --border:rgba(255,255,255,0.12); --text:#f8fafc; --muted:#94a3b8; --accent:#38bdf8; }
    * { box-sizing:border-box; }
    body { margin:0; font-family:Inter,-apple-system,sans-serif; background:var(--bg); color:var(--text); padding:14px; padding-bottom:40px; }
    .wrap { max-width:680px; margin:0 auto; }
    .panel { background:var(--card); border:1px solid var(--border); border-radius:16px; padding:16px; margin-bottom:14px; }
    .tabs { display:flex; gap:6px; overflow-x:auto; margin-bottom:14px; }
    .tab { padding:9px 14px; border-radius:10px; background:var(--elev); border:1px solid var(--border); color:var(--muted); font-weight:700; font-size:13px; cursor:pointer; white-space:nowrap; }
    .tab.active { background:rgba(56,189,248,0.18); border-color:var(--accent); color:#fff; }
    .pane { display:none; }
    .pane.active { display:block; }
    .btn { display:inline-flex; align-items:center; justify-content:center; gap:6px; padding:11px 14px; border-radius:11px; border:1px solid var(--border); background:var(--elev); color:var(--text); font-weight:700; font-size:13px; cursor:pointer; text-decoration:none; }
    .btn-primary { background:linear-gradient(135deg,var(--accent),#6366f1); color:#fff; border:none; }
    .trackpad {
      width:100%; height:240px; border-radius:16px; border:2px dashed rgba(56,189,248,0.45);
      background:radial-gradient(circle at center, rgba(56,189,248,0.12), rgba(4,7,17,0.9));
      display:grid; place-items:center; touch-action:none; color:var(--muted); font-weight:600;
      margin-bottom:10px; position:relative;
    }
    .grid-2 { display:grid; grid-template-columns:1fr 1fr; gap:8px; }
    .grid-3 { display:grid; grid-template-columns:repeat(3,1fr); gap:8px; }
    .inp, select { width:100%; padding:11px; border-radius:10px; border:1px solid var(--border); background:var(--bg); color:var(--text); font-size:14px; }
    label { display:flex; justify-content:space-between; font-size:12.5px; color:var(--muted); margin:10px 0 4px; }
    input[type="range"] { width:100%; accent-color:var(--accent); }
    .pill { padding:3px 9px; border-radius:99px; font-size:11px; font-weight:700; background:rgba(16,185,129,0.18); color:#34d399; }
  </style>
</head>
<body>
  <div class="wrap">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
      <div>
        <strong style="font-size:17px;">📱 VR Ovladač & Nastavení</strong>
        <div style="font-size:11.5px; color:var(--muted);">Živé řízení vašich VR brýlí přes WebSocket</div>
      </div>
      <span class="pill" id="ws-st">Připojování...</span>
    </div>

    <div class="tabs">
      <button class="tab active" onclick="sw('p-pad', this)">🖱️ Trackpad & Myš</button>
      <button class="tab" onclick="sw('p-apps', this)">🚀 Aplikace & Kino</button>
      <button class="tab" onclick="sw('p-cfg', this)">⚙️ Nastavení VR & Pozadí</button>
    </div>

    <!-- 1. TRACKPAD & KLÁVESNICE -->
    <div class="pane active" id="p-pad">
      <div class="panel">
        <div class="trackpad" id="pad">
          <div style="text-align:center; pointer-events:none;">
            <div style="font-size:24px;">👆</div>
            <div>Pohyb prstem = Laser v VR<br><small>Klepnutí = Kliknutí</small></div>
          </div>
        </div>
        <div class="grid-2" style="margin-bottom:10px;">
          <button class="btn btn-primary" onclick="sendCmd('click', {button:'left'})">Kliknout (A)</button>
          <button class="btn" onclick="sendCmd('recenter', {})">🎯 Vycentrovat pohled</button>
        </div>
        <div class="grid-3">
          <button class="btn" onclick="sendCmd('scroll', {dy: -120})">⬆️ Nahoru</button>
          <button class="btn" onclick="sendCmd('back', {})">⬅️ Zpět (B)</button>
          <button class="btn" onclick="sendCmd('scroll', {dy: 120})">⬇️ Dolů</button>
        </div>
      </div>

      <div class="panel">
        <strong style="font-size:14px;">⌨️ Psát z mobilu rovnou do VR</strong>
        <div style="display:flex; gap:8px; margin-top:8px;">
          <input class="inp" id="rm-txt" placeholder="URL webu, dotaz pro AI nebo text do PC..." onkeydown="if(event.key==='Enter') sendTxt()">
          <button class="btn btn-primary" onclick="sendTxt()">Odeslat</button>
        </div>
      </div>
    </div>

    <!-- 2. APLIKACE & KINO -->
    <div class="pane" id="p-apps">
      <div class="panel">
        <strong style="display:block; margin-bottom:10px;">Otevřít aplikaci ve VR brýlích:</strong>
        <div class="grid-2">
          <button class="btn" onclick="sendCmd('app', {app:'home'})">🏠 Horizon Domů</button>
          <button class="btn" onclick="sendCmd('app', {app:'browser'})">🌐 VR Prohlížeč</button>
          <button class="btn" onclick="sendCmd('app', {app:'tv'})">🍿 IMAX Kino</button>
          <button class="btn" onclick="sendCmd('app', {app:'mypc'})">🖥️ Moje PC (Windows)</button>
          <button class="btn" onclick="sendCmd('app', {app:'files'})">📁 Soubory & Fotky</button>
          <button class="btn" onclick="sendCmd('app', {app:'ai'})">🤖 VaultAI</button>
          <button class="btn" onclick="sendCmd('app', {app:'store'})">📦 App Store</button>
          <button class="btn" onclick="sendCmd('app', {app:'settings'})">⚙️ Nastavení v VR</button>
        </div>
      </div>
      <div class="panel">
        <strong style="display:block; margin-bottom:10px;">Ovládání IMAX Kina & Médií:</strong>
        <div class="grid-3">
          <button class="btn" onclick="sendCmd('media', {act:'seek', sec:-15})">⏪ -15s</button>
          <button class="btn btn-primary" onclick="sendCmd('media', {act:'toggle'})">⏯️ Play/Pauza</button>
          <button class="btn" onclick="sendCmd('media', {act:'seek', sec:15})">⏩ +15s</button>
        </div>
        <button class="btn" style="width:100%; margin-top:8px;" onclick="sendCmd('imax', {})">🎬 Přepnout IMAX Zatemnění (Y)</button>
      </div>
    </div>

    <!-- 3. NASTAVENÍ VR BRÝLÍ, AKCELERACE & POZADÍ -->
    <div class="pane" id="p-cfg">
      <div class="panel">
        <strong style="font-size:15px;">👓 Optika & Stereo VR Brýle</strong>
        <label>Režim obrazovky</label>
        <div class="grid-2" style="margin-bottom:8px;">
          <button class="btn btn-primary" onclick="setCfg('stereo', true)">👓 Split-Screen VR</button>
          <button class="btn" onclick="setCfg('stereo', false)">🖥️ Celá obrazovka</button>
        </div>
        <label>Rozteč očí (IPD) <span id="v-ipd">64 mm</span></label>
        <input type="range" min="54" max="76" value="64" oninput="document.getElementById('v-ipd').textContent=this.value+' mm'; setCfg('ipd', this.value/1000)">

        <label>Zorné pole (FOV) <span id="v-fov">78°</span></label>
        <input type="range" min="60" max="110" value="78" oninput="document.getElementById('v-fov').textContent=this.value+'°'; setCfg('fov', Number(this.value))">

        <label>Vzdálenost obrazovek <span id="v-dist">3.6 m</span></label>
        <input type="range" min="20" max="60" value="36" oninput="document.getElementById('v-dist').textContent=(this.value/10)+' m'; setCfg('dist', this.value/10)">

        <label>Velikost oken <span id="v-scale">100%</span></label>
        <input type="range" min="70" max="150" value="100" oninput="document.getElementById('v-scale').textContent=this.value+'%'; setCfg('scale', this.value/100)">
      </div>

      <div class="panel">
        <strong style="font-size:15px;">🌌 VR Prostředí (Pozadí) & Akcelerace</strong>
        <label>Vyberte 3D svět kolem vás:</label>
        <select id="cfg-env" onchange="setCfg('env', this.value)" style="margin-bottom:10px;">
          <option value="passthrough">📷 Mixed Reality (Živá Kamera)</option>
          <option value="space">🛸 Orbitální Vesmírná Stanice (Hvězdy + Planeta)</option>
          <option value="cyber">🌃 Kybernetická Neonová Aréna</option>
          <option value="cinema">🎥 Tmavý IMAX Kinosál</option>
          <option value="aurora">🏔️ Noční Polární Záře</option>
          <option value="oled">⚫ Černé OLED Studio (Max FPS Akcelerace)</option>
        </select>

        <label>Kvalita & Hardware Akcelerace (Pixel Ratio):</label>
        <select id="cfg-pr" onchange="setCfg('pixel_ratio', Number(this.value))" style="margin-bottom:10px;">
          <option value="1">⚡ Max Rychlost (60-120 FPS, 1.0x)</option>
          <option value="1.5" selected>⚖️ Vyvážená (1.5x)</option>
          <option value="2">💎 Ultra Ostré písmo (2.0x)</option>
        </select>

        <label style="justify-content:flex-start; gap:10px; cursor:pointer; color:var(--text);">
          <input type="checkbox" id="cfg-dwell" checked style="width:auto;" onchange="setCfg('dwell', this.checked)">
          Klikat podržením pohledu (Dwell-Click 1.1s — bez ovladače)
        </label>
      </div>
    </div>
  </div>

  <script>
    let ws = null;
    function sw(id, btn) {
      document.querySelectorAll('.pane').forEach(p => p.classList.remove('active'));
      document.querySelectorAll('.tab').forEach(b => b.classList.remove('active'));
      document.getElementById(id).classList.add('active'); btn.classList.add('active');
    }
    function connect() {
      const proto = location.protocol === 'https:' ? 'wss:' : 'ws:';
      ws = new WebSocket(`${proto}//${location.host}/ws/vr-sync?role=remote`);
      ws.onopen = () => { document.getElementById('ws-st').textContent = 'PŘIPOJENO K VR'; };
      ws.onclose = () => { document.getElementById('ws-st').textContent = 'Odpojeno...'; setTimeout(connect, 2000); };
    }
    function sendCmd(type, data) {
      if (ws && ws.readyState === 1) ws.send(JSON.stringify({ type, data }));
    }
    function setCfg(key, val) {
      sendCmd('setting', { [key]: val });
      fetch('/api/vr/settings', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ [key]: val }) }).catch(()=>{});
    }
    function sendTxt() {
      const i = document.getElementById('rm-txt');
      if (i.value.trim()) { sendCmd('text', { text: i.value.trim() }); i.value = ''; }
    }

    // Trackpad dotyková gesta
    const pad = document.getElementById('pad');
    let lx = 0, ly = 0, moved = false;
    pad.addEventListener('touchstart', e => {
      const t = e.touches[0]; lx = t.clientX; ly = t.clientY; moved = false;
    });
    pad.addEventListener('touchmove', e => {
      e.preventDefault();
      const t = e.touches[0];
      const dx = (t.clientX - lx) / pad.clientWidth * 2.2;
      const dy = -(t.clientY - ly) / pad.clientHeight * 2.2;
      lx = t.clientX; ly = t.clientY;
      if (Math.abs(dx) > 0.002 || Math.abs(dy) > 0.002) { moved = true; sendCmd('cursor_delta', { dx, dy }); }
    }, { passive: false });
    pad.addEventListener('touchend', () => { if (!moved) sendCmd('click', { button: 'left' }); });

    // Podpora i pro myš na desktopu
    let down = false;
    pad.addEventListener('mousedown', e => { down = true; lx = e.clientX; ly = e.clientY; moved = false; });
    window.addEventListener('mouseup', () => { if (down && !moved) sendCmd('click', { button: 'left' }); down = false; });
    pad.addEventListener('mousemove', e => {
      if (!down) return;
      const dx = (e.clientX - lx) / pad.clientWidth * 2.2, dy = -(e.clientY - ly) / pad.clientHeight * 2.2;
      lx = e.clientX; ly = e.clientY; moved = true; sendCmd('cursor_delta', { dx, dy });
    });

    connect();
  </script>
</body>
</html>
"""


def register_vr_remote(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    save_state = ctx["save_state"]
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    verify_session = ctx["verify_session"]

    @router.get("/vr-remote", response_class=HTMLResponse)
    def vr_remote_page(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(VR_REMOTE_HTML.replace("__INSTANCE__", html.escape(STATE["config"].get("instance_name", "VaultGrid"))))

    @router.get("/api/vr/settings")
    def get_vr_settings(request: Request):
        require_user(request)
        cfg = {**DEFAULT_VR_CFG, **(STATE.get("vr_config") or {})}
        return {"ok": True, "settings": cfg}

    @router.post("/api/vr/settings")
    async def save_vr_settings(request: Request):
        u = require_user(request)
        body = await request.json()
        cur = STATE.setdefault("vr_config", dict(DEFAULT_VR_CFG))
        for k, v in body.items():
            if k in DEFAULT_VR_CFG:
                cur[k] = v
        save_state(STATE, sync_hf=False)
        for peer in list(VR_SYNC_PEERS.get(u["username"], [])):
            if peer["role"] == "headset":
                try:
                    await peer["ws"].send_text(json.dumps({"type": "setting", "data": body}))
                except Exception:
                    pass
        return {"ok": True, "settings": cur}

    @router.websocket("/ws/vr-sync")
    async def ws_vr_sync(websocket: WebSocket):
        sess = verify_session(websocket.cookies.get("vg_session"))
        uname = sess["username"] if sess else "default"
        role = websocket.query_params.get("role", "headset")
        await websocket.accept()
        peers = VR_SYNC_PEERS.setdefault(uname, [])
        entry = {"ws": websocket, "role": role}
        peers.append(entry)
        try:
            while True:
                raw = await websocket.receive_text()
                for p in list(peers):
                    if p["ws"] is not websocket and p["role"] != role:
                        try:
                            await p["ws"].send_text(raw)
                        except Exception:
                            pass
        except WebSocketDisconnect:
            pass
        finally:
            if entry in peers:
                peers.remove(entry)

    app.include_router(router)
