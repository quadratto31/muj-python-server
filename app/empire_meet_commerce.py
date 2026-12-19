import json
import uuid
import html
from typing import Dict, Any, List
from fastapi import APIRouter, Request, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse

MEET_ROOMS: Dict[str, List[Dict[str, Any]]] = {}

MEET_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>__INSTANCE__ — VaultGrid Meet (Videohovory bez limitu)</title>
  <style>
    :root { --bg:#050811; --card:#0e1628; --elev:#16223b; --border:rgba(255,255,255,0.12); --text:#f8fafc; --muted:#94a3b8; --accent:#38bdf8; }
    * { box-sizing:border-box; }
    body { margin:0; font-family:Inter,system-ui,sans-serif; background:var(--bg); color:var(--text); padding:20px; }
    .wrap { max-width:1100px; margin:0 auto; }
    .panel { background:var(--card); border:1px solid var(--border); border-radius:16px; padding:20px; margin-bottom:16px; }
    .btn { display:inline-flex; align-items:center; gap:6px; padding:10px 16px; border-radius:10px; border:1px solid var(--border); background:var(--elev); color:#fff; font-weight:600; cursor:pointer; text-decoration:none; }
    .btn-pri { background:linear-gradient(135deg,var(--accent),#6366f1); border:none; }
    .btn-err { background:rgba(239,68,68,0.2); border-color:rgba(239,68,68,0.45); color:#fca5a5; }
    .vgrid { display:grid; grid-template-columns:repeat(auto-fit,minmax(320px,1fr)); gap:14px; }
    video { width:100%; height:280px; background:#000; border-radius:14px; object-fit:cover; border:1px solid var(--border); }
    .inp { padding:10px 12px; border-radius:10px; border:1px solid var(--border); background:var(--bg); color:#fff; width:260px; }
  </style>
</head>
<body>
  <div class="wrap">
    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:16px;">
      <div>
        <h1 style="margin:0; font-size:22px;">🎥 VaultGrid Meet — Šifrované Videohovory (Bez limitu minut)</h1>
        <div style="font-size:12.5px; color:var(--muted);">P2P WebRTC videohovory & sdílení obrazovky zdarma pro týmy i rodiny</div>
      </div>
      <a href="/" class="btn">Zpět do VaultGrid</a>
    </div>

    <div class="panel">
      <div style="display:flex; gap:10px; flex-wrap:wrap; align-items:center;">
        <input class="inp" id="rm-id" value="__ROOM_ID__" placeholder="Název místnosti (např. porada)">
        <button class="btn btn-pri" onclick="joinMeet()">Připojit se s kamerou</button>
        <button class="btn" onclick="shareScreen()">🖥️ Sdílet obrazovku</button>
        <button class="btn btn-err" onclick="leaveMeet()">Ukončit hovor</button>
      </div>
      <div id="meet-link" style="margin-top:10px; font-size:12.5px; color:var(--accent);"></div>
    </div>

    <div class="vgrid" id="videos">
      <div><video id="local-vid" autoplay muted playsinline></video><div style="margin-top:6px;font-size:12px;color:var(--muted);">Vy (Lokální kamera)</div></div>
    </div>
  </div>

  <script>
    let localStream = null, ws = null, peers = {}, myId = Math.random().toString(36).slice(2, 8);
    async function joinMeet() {
      const rid = (document.getElementById('rm-id').value.trim() || 'porada').replace(/[^a-zA-Z0-9_-]/g,'');
      document.getElementById('meet-link').textContent = 'Odkaz pro pozvání dalších lidí: ' + window.location.origin + '/meet/' + rid;
      localStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
      document.getElementById('local-vid').srcObject = localStream;

      const proto = location.protocol === 'https:' ? 'wss:' : 'ws:';
      ws = new WebSocket(`${proto}//${location.host}/ws/meet/${rid}?pid=${myId}`);
      ws.onmessage = async (ev) => {
        const m = JSON.parse(ev.data);
        if (m.from === myId) return;
        if (m.type === 'join') {
          const pc = makePeer(m.from);
          const off = await pc.createOffer(); await pc.setLocalDescription(off);
          ws.send(JSON.stringify({ to: m.from, from: myId, type: 'offer', sdp: off }));
        } else if (m.type === 'offer' && m.to === myId) {
          const pc = makePeer(m.from);
          await pc.setRemoteDescription(new RTCSessionDescription(m.sdp));
          const ans = await pc.createAnswer(); await pc.setLocalDescription(ans);
          ws.send(JSON.stringify({ to: m.from, from: myId, type: 'answer', sdp: ans }));
        } else if (m.type === 'answer' && m.to === myId) {
          await peers[m.from].setRemoteDescription(new RTCSessionDescription(m.sdp));
        } else if (m.type === 'ice' && m.to === myId && peers[m.from]) {
          await peers[m.from].addIceCandidate(new RTCIceCandidate(m.cand));
        }
      };
    }
    function makePeer(pid) {
      if (peers[pid]) return peers[pid];
      const pc = new RTCPeerConnection({ iceServers: [{ urls: 'stun:stun.l.google.com:19302' }] });
      peers[pid] = pc;
      localStream.getTracks().forEach(t => pc.addTrack(t, localStream));
      pc.onicecandidate = e => { if (e.candidate && ws) ws.send(JSON.stringify({ to: pid, from: myId, type: 'ice', cand: e.candidate })); };
      pc.ontrack = e => {
        let v = document.getElementById('rv-' + pid);
        if (!v) {
          const wrap = document.createElement('div');
          wrap.innerHTML = `<video id="rv-${pid}" autoplay playsinline></video><div style="margin-top:6px;font-size:12px;color:#38bdf8;">Účastník ${pid}</div>`;
          document.getElementById('videos').appendChild(wrap);
          v = document.getElementById('rv-' + pid);
        }
        v.srcObject = e.streams[0];
      };
      return pc;
    }
    async function shareScreen() {
      const scr = await navigator.mediaDevices.getDisplayMedia({ video: true });
      const track = scr.getVideoTracks()[0];
      document.getElementById('local-vid').srcObject = scr;
      Object.values(peers).forEach(pc => {
        const sender = pc.getSenders().find(s => s.track && s.track.kind === 'video');
        if (sender) sender.replaceTrack(track);
      });
    }
    function leaveMeet() { location.reload(); }
    if (window.location.pathname.split('/').length > 2) joinMeet();
  </script>
</body>
</html>
"""

COMMERCE_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>__INSTANCE__ — VaultGrid Commerce (E-Shop Builder)</title>
  <style>
    :root { --bg:#050811; --card:#0e1628; --elev:#16223b; --border:rgba(255,255,255,0.12); --text:#f8fafc; --muted:#94a3b8; --accent:#38bdf8; }
    * { box-sizing:border-box; }
    body { margin:0; font-family:Inter,system-ui,sans-serif; background:var(--bg); color:var(--text); padding:20px; }
    .wrap { max-width:1060px; margin:0 auto; }
    .panel { background:var(--card); border:1px solid var(--border); border-radius:16px; padding:20px; margin-bottom:16px; }
    .btn { display:inline-flex; align-items:center; gap:6px; padding:10px 15px; border-radius:10px; border:1px solid var(--border); background:var(--elev); color:#fff; font-weight:600; cursor:pointer; text-decoration:none; }
    .btn-pri { background:linear-gradient(135deg,var(--accent),#6366f1); border:none; }
    .inp { width:100%; padding:10px 12px; border-radius:10px; border:1px solid var(--border); background:var(--bg); color:#fff; }
    .grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(240px,1fr)); gap:14px; }
  </style>
</head>
<body>
  <div class="wrap">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:16px;">
      <div>
        <h1 style="margin:0; font-size:22px;">🛒 VaultGrid Commerce — Vytvořte si vlastní E-Shop</h1>
        <div style="font-size:12.5px; color:var(--muted);">Zadejte produkty, zveřejněte veřejný obchod /shop/ a přijímejte objednávky</div>
      </div>
      <div style="display:flex; gap:8px;">
        <a href="/shop/main" target="_blank" class="btn btn-pri">Otevřít živý E-Shop</a>
        <a href="/" class="btn">OMV Panel</a>
      </div>
    </div>

    <div class="panel">
      <h3 style="margin:0 0 10px;">Přidat nový produkt do obchodu</h3>
      <div style="display:flex; gap:8px; flex-wrap:wrap;">
        <input class="inp" id="p-name" placeholder="Název produktu (např. Tričko VaultGrid)" style="flex:1;">
        <input class="inp" id="p-price" type="number" placeholder="Cena (Kč)" style="width:140px;">
        <input class="inp" id="p-desc" placeholder="Krátký popis..." style="flex:1;">
        <button class="btn btn-pri" onclick="addProduct()">+ Přidat produkt</button>
      </div>
    </div>

    <div class="panel"><h3 style="margin:0 0 12px;">Katalog produktů</h3><div class="grid" id="p-grid"></div></div>
    <div class="panel"><h3 style="margin:0 0 12px;">Přijaté objednávky zákazníků</h3><div id="o-list"></div></div>
  </div>

  <script>
    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    async function loadShop() {
      const d = await (await fetch('/api/commerce/data')).json();
      document.getElementById('p-grid').innerHTML = (d.products || []).map(p => `
        <div style="padding:14px; border-radius:12px; background:var(--elev); border:1px solid var(--border);">
          <strong>${esc(p.name)}</strong>
          <div style="font-size:20px; font-weight:800; color:#38bdf8; margin:6px 0;">${p.price} Kč</div>
          <div style="font-size:12px; color:var(--muted);">${esc(p.desc)}</div>
        </div>
      `).join('') || '<div style="color:var(--muted);">Zatím žádné produkty.</div>';
      document.getElementById('o-list').innerHTML = (d.orders || []).map(o => `<div style="padding:8px 0; border-bottom:1px solid var(--border);"><strong>${esc(o.customer)}</strong> — ${esc(o.product)} (${o.price} Kč)</div>`).join('') || '<div style="color:var(--muted);">Zatím žádné objednávky.</div>';
    }
    async function addProduct() {
      await fetch('/api/commerce/add-product', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ name: document.getElementById('p-name').value, price: Number(document.getElementById('p-price').value || 0), desc: document.getElementById('p-desc').value }) });
      loadShop();
    }
    loadShop();
  </script>
</body>
</html>
"""


def register_empire_meet_commerce(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    save_state = ctx["save_state"]
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]

    # --- 1. VAULTGRID MEET ---
    @router.get("/meet", response_class=HTMLResponse)
    @router.get("/meet/{room_id}", response_class=HTMLResponse)
    def meet_page(request: Request, room_id: str = "porada"):
        return HTMLResponse(
            MEET_HTML
            .replace("__INSTANCE__", html.escape(STATE["config"].get("instance_name", "VaultGrid")))
            .replace("__ROOM_ID__", html.escape(room_id))
        )

    @router.websocket("/ws/meet/{room_id}")
    async def ws_meet(websocket: WebSocket, room_id: str):
        pid = websocket.query_params.get("pid", uuid.uuid4().hex[:6])
        await websocket.accept()
        peers = MEET_ROOMS.setdefault(room_id, [])
        entry = {"ws": websocket, "pid": pid}
        peers.append(entry)
        for p in list(peers):
            if p["ws"] is not websocket:
                try:
                    await p["ws"].send_text(json.dumps({"type": "join", "from": pid}))
                except Exception:
                    pass
        try:
            while True:
                raw = await websocket.receive_text()
                for p in list(peers):
                    if p["ws"] is not websocket:
                        await p["ws"].send_text(raw)
        except WebSocketDisconnect:
            if entry in peers:
                peers.remove(entry)

    # --- 2. VAULTGRID COMMERCE ---
    @router.get("/commerce", response_class=HTMLResponse)
    def commerce_admin(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(COMMERCE_HTML.replace("__INSTANCE__", html.escape(STATE["config"].get("instance_name", "VaultGrid"))))

    @router.get("/api/commerce/data")
    def commerce_data(request: Request):
        require_user(request)
        return {"ok": True, "products": STATE.get("shop_products", []), "orders": STATE.get("shop_orders", [])}

    @router.post("/api/commerce/add-product")
    async def commerce_add(request: Request):
        require_user(request)
        body = await request.json()
        STATE.setdefault("shop_products", []).insert(0, {
            "id": f"prd_{uuid.uuid4().hex[:6]}",
            "name": (body.get("name") or "Produkt").strip(),
            "price": float(body.get("price") or 0),
            "desc": (body.get("desc") or "").strip(),
        })
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    @router.get("/shop/{slug}", response_class=HTMLResponse)
    def public_shop(slug: str):
        prods = STATE.get("shop_products", [])
        cards = "".join(f"""
          <div style="background:#0e1628;padding:20px;border-radius:16px;border:1px solid rgba(255,255,255,0.1);">
            <h3>{html.escape(p['name'])}</h3>
            <div style="font-size:24px;font-weight:800;color:#38bdf8;margin:8px 0;">{p['price']} Kč</div>
            <p style="color:#94a3b8;font-size:13px;">{html.escape(p['desc'])}</p>
            <button onclick="order('{html.escape(p['name'])}', {p['price']})" style="width:100%;padding:10px;border:none;border-radius:10px;background:#38bdf8;font-weight:700;cursor:pointer;">Objednat ihned</button>
          </div>""" for p in prods)
        return HTMLResponse(f"""<html><body style="background:#050811;color:#fff;font-family:Inter,sans-serif;padding:30px;">
          <div style="max-width:960px;margin:0 auto;">
            <h1>🛒 {html.escape(STATE['config'].get('instance_name','VaultGrid'))} — Obchod</h1>
            <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:16px;margin-top:20px;">{cards or '<p>Obchod je zatím prázdný.</p>'}</div>
          </div>
          <script>
            async function order(product, price) {{
              const customer = prompt('Zadejte vaše jméno a e-mail pro objednávku:');
              if (!customer) return;
              await fetch('/api/commerce/order', {{ method:'POST', headers:{{'Content-Type':'application/json'}}, body:JSON.stringify({{ customer, product, price }}) }});
              alert('Objednávka přijata! Děkujeme.');
            }}
          </script></body></html>""")

    @router.post("/api/commerce/order")
    async def commerce_order(request: Request):
        body = await request.json()
        STATE.setdefault("shop_orders", []).insert(0, body)
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    app.include_router(router)
