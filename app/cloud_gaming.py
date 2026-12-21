import json
import uuid
import asyncio
from typing import Dict, Any
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse

GAMING_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>VaultGrid Cloud Gaming — Hraj své PC hry na mobilu</title>
  <style>
    * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; user-select: none; }
    body { margin: 0; font-family: Inter, system-ui, sans-serif; background: #02040a; color: #f8fafc; height: 100vh; overflow: hidden; display: flex; flex-direction: column; }
    .topbar { padding: 8px 14px; background: rgba(10,15,26,0.94); border-bottom: 1px solid rgba(255,255,255,0.1); display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; z-index: 30; }
    .btn { padding: 7px 12px; border-radius: 9px; border: 1px solid rgba(255,255,255,0.16); background: rgba(255,255,255,0.07); color: #fff; font-weight: 700; font-size: 12px; cursor: pointer; text-decoration: none; font-family: inherit; }
    .btn-primary { background: linear-gradient(135deg, #38bdf8, #6366f1); border: none; color: #fff; }
    .btn-ok { background: #10b981; border: none; color: #040711; }
    select { padding: 6px 10px; border-radius: 8px; background: #0b1120; color: #fff; border: 1px solid rgba(255,255,255,0.18); font-size: 12px; }

    .arena { position: relative; flex: 1; background: #000; display: grid; place-items: center; overflow: hidden; }
    #game-img { max-width: 100%; max-height: 100%; object-fit: contain; display: none; }
    #game-hint { color: #94a3b8; font-size: 14px; text-align: center; padding: 20px; }

    /* PRŮHLEDNÝ DOTYKOVÝ OVLADAČ PRO MOBIL / TABLET */
    .hud-overlay { position: absolute; inset: 0; pointer-events: none; z-index: 20; display: flex; justify-content: space-between; align-items: flex-end; padding: 18px; }
    .hud-overlay.hidden { display: none; }
    .pad-cluster { pointer-events: auto; display: grid; gap: 6px; opacity: 0.78; }
    .dpad { grid-template-columns: repeat(3, 56px); grid-template-rows: repeat(3, 56px); }
    .abxy { grid-template-columns: repeat(2, 64px); grid-template-rows: repeat(3, 54px); }
    .gbtn {
      border-radius: 14px; border: 2px solid rgba(56,189,248,0.55); background: rgba(15,23,42,0.72);
      color: #f8fafc; font-weight: 800; font-size: 13px; display: grid; place-items: center;
      backdrop-filter: blur(6px); touch-action: none; cursor: pointer;
    }
    .gbtn:active, .gbtn.pressed { background: rgba(56,189,248,0.65); color: #02040a; transform: scale(0.94); }
    .gbtn.fire { border-color: rgba(239,68,68,0.7); background: rgba(127,29,29,0.55); }
    .gbtn.jump { border-color: rgba(16,185,129,0.7); background: rgba(6,78,59,0.55); }
  </style>
</head>
<body>
  <header class="topbar">
    <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
      <strong>🎮 Cloud Gaming</strong>
      <select id="pc-sel"></select>
      <select id="preset-sel" onchange="applyPreset()">
        <option value="rpg">⚔️ RPG / Akční (WASD + Space + E)</option>
        <option value="race">🚗 Závodní / GTA (WASD + Shift + F)</option>
        <option value="strat">🖱️ Strategie (Myš + Esc + Space)</option>
      </select>
      <span id="lat-lbl" style="font-size:11.5px; color:#34d399; font-family:monospace;">-- ms</span>
    </div>
    <div style="display:flex; gap:6px; flex-wrap:wrap;">
      <button class="btn btn-ok" id="btn-play" onclick="toggleStream()">▶️ Spustit stream</button>
      <button class="btn" onclick="toggleTouchHud()">🕹️ Dotykový HUD</button>
      <button class="btn" onclick="document.documentElement.requestFullscreen().catch(()=>{})">⛶</button>
      <a class="btn" href="/my-pc">Moje PC</a>
      <a class="btn btn-primary" href="/">OS</a>
    </div>
  </header>

  <div class="arena">
    <img id="game-img" onclick="clickScreen(event, 'left')" oncontextmenu="event.preventDefault(); clickScreen(event, 'right');">
    <div id="game-hint">Vyber nahoře své zapnuté PC a klikni na <strong>Spustit stream</strong>.<br><br>Funguje s dotykovým ovladačem na displeji i s fyzickým Xbox/PlayStation Gamepadem!</div>

    <div class="hud-overlay" id="hud-overlay">
      <!-- LEVÝ D-PAD (POHYB) -->
      <div class="pad-cluster dpad">
        <div></div>
        <div class="gbtn" data-key="w">▲ W</div>
        <div></div>
        <div class="gbtn" data-key="a">◀ A</div>
        <div class="gbtn" data-key="s">▼ S</div>
        <div class="gbtn" data-key="d">▶ D</div>
        <div class="gbtn" data-key="esc" style="font-size:11px;">ESC</div>
        <div></div>
        <div class="gbtn" data-key="tab" style="font-size:11px;">TAB</div>
      </div>

      <!-- PRAVÁ AKČNÍ TLAČÍTKA -->
      <div class="pad-cluster abxy">
        <div class="gbtn fire" data-mouse="left">🖱️ ÚTOK</div>
        <div class="gbtn" data-mouse="right">🎯 MÍŘIT</div>
        <div class="gbtn" id="btn-act-1" data-key="e">E</div>
        <div class="gbtn" id="btn-act-2" data-key="shift">SHIFT</div>
        <div class="gbtn jump" id="btn-act-3" data-key="space">SKOK</div>
        <div class="gbtn" id="btn-act-4" data-key="enter">ENTER</div>
      </div>
    </div>
  </div>

  <script>
    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    let running = false, busy = false, activePc = '';

    async function loadPcs() {
      const r = await fetch('/api/pc/status');
      if (!r.ok) { location.href = '/'; return; }
      const d = await r.json();
      const online = (d.agents || []).filter(a => a.online);
      const sel = document.getElementById('pc-sel');
      if (!online.length) {
        sel.innerHTML = '<option value="">Žádné PC není online</option>';
        return;
      }
      sel.innerHTML = online.map(a => `<option value="${esc(a.agent_id)}">💻 ${esc(a.pc_name)}</option>`).join('');
      activePc = online[0].agent_id;
    }

    function applyPreset() {
      const p = document.getElementById('preset-sel').value;
      const b1 = document.getElementById('btn-act-1');
      const b2 = document.getElementById('btn-act-2');
      const b3 = document.getElementById('btn-act-3');
      if (p === 'race') {
        b1.dataset.key = 'f'; b1.textContent = 'F (Nast.)';
        b2.dataset.key = 'shift'; b2.textContent = 'NITRO';
        b3.dataset.key = 'space'; b3.textContent = 'BRZDA';
      } else if (p === 'strat') {
        b1.dataset.key = 'ctrl'; b1.textContent = 'CTRL';
        b2.dataset.key = 'shift'; b2.textContent = 'SHIFT';
        b3.dataset.key = 'space'; b3.textContent = 'PAUZA';
      } else {
        b1.dataset.key = 'e'; b1.textContent = 'E (Akce)';
        b2.dataset.key = 'shift'; b2.textContent = 'BĚH';
        b3.dataset.key = 'space'; b3.textContent = 'SKOK';
      }
    }

    function toggleTouchHud() {
      document.getElementById('hud-overlay').classList.toggle('hidden');
    }

    async function pumpFrame() {
      if (!running) return;
      activePc = document.getElementById('pc-sel').value;
      if (!activePc) { running = false; return; }
      if (!busy) {
        busy = true;
        const t0 = performance.now();
        try {
          const r = await fetch('/api/gaming/frame', {
            method: 'POST', headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ agent_id: activePc })
          });
          const d = await r.json();
          if (d.ok && d.b64) {
            const img = document.getElementById('game-img');
            img.src = 'data:image/jpeg;base64,' + d.b64;
            img.style.display = 'block';
            document.getElementById('game-hint').style.display = 'none';
            document.getElementById('lat-lbl').textContent = Math.round(performance.now() - t0) + ' ms';
          }
        } catch (e) {} finally { busy = false; }
      }
      if (running) setTimeout(pumpFrame, 45);
    }

    function toggleStream() {
      activePc = document.getElementById('pc-sel').value;
      if (!activePc) { alert('Nejprve zapni VaultGrid-Agent.exe na svém PC.'); return; }
      running = !running;
      const btn = document.getElementById('btn-play');
      btn.textContent = running ? '⏹️ Zastavit' : '▶️ Spustit stream';
      if (running) pumpFrame();
    }

    async function sendKeyState(key, state) {
      if (!activePc) activePc = document.getElementById('pc-sel').value;
      if (!activePc) return;
      await fetch('/api/gaming/input', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ agent_id: activePc, cmd: 'key_state', key, state })
      }).catch(() => {});
    }

    async function clickScreen(ev, button) {
      if (!activePc) return;
      const img = ev.target;
      const rect = img.getBoundingClientRect();
      const xp = Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width));
      const yp = Math.max(0, Math.min(1, (ev.clientY - rect.top) / rect.height));
      await fetch('/api/gaming/input', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ agent_id: activePc, cmd: 'mouse_click', x_pct: xp, y_pct: yp, button })
      }).catch(() => {});
    }

    // NABINDINGUJE DOTYKOVÁ TLAČÍTKA PRO DRŽENÍ (DOWN/UP)
    document.querySelectorAll('.gbtn').forEach(el => {
      const start = (e) => {
        e.preventDefault();
        el.classList.add('pressed');
        if (el.dataset.key) sendKeyState(el.dataset.key, 'down');
        else if (el.dataset.mouse) {
          fetch('/api/gaming/input', {
            method: 'POST', headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ agent_id: activePc, cmd: 'mouse_click', x_pct: 0.5, y_pct: 0.5, button: el.dataset.mouse })
          }).catch(() => {});
        }
      };
      const end = (e) => {
        e.preventDefault();
        el.classList.remove('pressed');
        if (el.dataset.key) sendKeyState(el.dataset.key, 'up');
      };
      el.addEventListener('touchstart', start, { passive: false });
      el.addEventListener('touchend', end, { passive: false });
      el.addEventListener('touchcancel', end, { passive: false });
      el.addEventListener('mousedown', start);
      el.addEventListener('mouseup', end);
      el.addEventListener('mouseleave', () => { if (el.classList.contains('pressed')) end(new Event('mouseup')); });
    });

    // FYZICKÝ GAMEPAD (XBOX / PS) S PODPOROU DRŽENÍ PÁČEK
    const heldGp = { w: false, s: false, a: false, d: false, space: false, shift: false, e: false };
    setInterval(() => {
      if (!running || !activePc) return;
      const gp = (navigator.getGamepads ? navigator.getGamepads() : [])[0];
      if (!gp) return;
      const want = {
        w: gp.axes[1] < -0.45, s: gp.axes[1] > 0.45,
        a: gp.axes[0] < -0.45, d: gp.axes[0] > 0.45,
        space: Boolean(gp.buttons[0]?.pressed),
        e: Boolean(gp.buttons[2]?.pressed),
        shift: Boolean(gp.buttons[4]?.pressed || gp.buttons[6]?.pressed)
      };
      for (const k in want) {
        if (want[k] !== heldGp[k]) {
          heldGp[k] = want[k];
          sendKeyState(k, want[k] ? 'down' : 'up');
        }
      }
    }, 70);

    loadPcs();
  </script>
</body>
</html>
"""


def register_cloud_gaming(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]

    async def _rpc_gaming(u: Dict[str, Any], agent_id: str, payload: Dict[str, Any], timeout: float = 10.0) -> Dict[str, Any]:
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

    @router.get("/gaming", response_class=HTMLResponse)
    def gaming_page(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(GAMING_HTML)

    @router.post("/api/gaming/frame")
    async def gaming_frame(request: Request):
        u = require_user(request)
        aid = str((await request.json()).get("agent_id") or "")
        return await _rpc_gaming(u, aid, {"cmd": "screenshot", "quality": 40}, timeout=12.0)

    @router.post("/api/gaming/input")
    async def gaming_input(request: Request):
        u = require_user(request)
        body = await request.json()
        aid = str(body.get("agent_id") or "")
        return await _rpc_gaming(u, aid, {k: v for k, v in body.items() if k != "agent_id"}, timeout=6.0)

    app.include_router(router)
