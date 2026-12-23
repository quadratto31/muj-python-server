import re
import json
import uuid
import time
import asyncio
import secrets
from typing import Dict, Any, List
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse

HARDWARE_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>VaultGrid Hardware Hub — Arduino Uno, Servo, RGB & Tlačítko</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; font-family: 'Inter', sans-serif; background: #050811; color: #f8fafc; padding: 22px 18px 80px; }
    .mono { font-family: 'JetBrains Mono', monospace; }
    .wrap { max-width: 1120px; margin: 0 auto; }
    .top { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; margin-bottom: 18px; }
    .card { background: rgba(13,19,34,0.92); border: 1px solid rgba(255,255,255,0.1); border-radius: 18px; padding: 20px; margin-bottom: 16px; }
    .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
    @media (max-width: 880px) { .grid-2 { grid-template-columns: 1fr; } }
    .btn { display: inline-flex; align-items: center; justify-content: center; gap: 6px; padding: 9px 15px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.14); background: rgba(255,255,255,0.06); color: #fff; font-weight: 600; font-size: 13px; cursor: pointer; text-decoration: none; font-family: inherit; transition: 0.14s; }
    .btn:hover { background: rgba(255,255,255,0.12); }
    .btn-primary { background: linear-gradient(135deg, #38bdf8, #6366f1); border: none; color: #fff; }
    .btn-ok { background: rgba(16,185,129,0.2); border-color: rgba(16,185,129,0.45); color: #34d399; }
    .btn-danger { background: rgba(239,68,68,0.18); border-color: rgba(239,68,68,0.45); color: #fca5a5; }
    .btn-sm { padding: 6px 11px; font-size: 12px; border-radius: 8px; }
    .pill { display: inline-block; padding: 3px 9px; border-radius: 99px; font-size: 11px; font-weight: 700; background: rgba(56,189,248,0.15); color: #38bdf8; }
    .pill-ok { background: rgba(16,185,129,0.16); color: #34d399; }
    select, input[type=range] { width: 100%; margin: 8px 0 12px; }
    select { padding: 10px 12px; border-radius: 10px; background: #040711; border: 1px solid rgba(255,255,255,0.15); color: #fff; font-size: 13.5px; }
    .color-row { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 8px; }
    .swatch { width: 34px; height: 34px; border-radius: 10px; border: 2px solid rgba(255,255,255,0.2); cursor: pointer; }
    .log-box { background: #02040a; border: 1px solid rgba(255,255,255,0.1); border-radius: 12px; padding: 12px; height: 220px; overflow-y: auto; font-size: 12px; color: #34d399; white-space: pre-wrap; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="top">
      <div>
        <h1 style="margin:0; font-size:24px;">🤖 VaultGrid Hardware Hub (Arduino Uno)</h1>
        <div style="color:#94a3b8; font-size:13px; margin-top:4px;">Ovládej Servo, RGB LEDku a fyzické Tlačítko přes USB na PC i na dálku z mobilu</div>
      </div>
      <div style="display:flex; gap:8px;">
        <a class="btn btn-primary btn-sm" href="/">← Dashboard</a>
      </div>
    </div>

    <!-- PŘIPOJENÍ ARDUINA PŘES USB (WEB SERIAL) -->
    <div class="card" style="border-color:rgba(56,189,248,0.45);">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;">
        <div>
          <span class="pill" id="usb-pill">USB ARDUINO NEPŘIPOJENO</span>
          <div style="font-size:13px; color:#94a3b8; margin-top:6px;" id="usb-hint">Na PC s připojeným Arduino Uno klikni vpravo na Připojit (Chrome / Edge). Na mobilu rovnou ovládej tlačítky níže!</div>
        </div>
        <div style="display:flex; gap:8px;">
          <button class="btn btn-primary" id="btn-usb" onclick="connectUsb()">🔌 Připojit Arduino Uno (USB)</button>
        </div>
      </div>
    </div>

    <div class="grid-2">
      <!-- SERVO & AKCE -->
      <div class="card">
        <span class="pill">MINI SERVO MOTOR (PIN 9)</span>
        <h2 style="margin:10px 0 6px; font-size:18px;">⚙️ Úhel Serva: <span id="ang-lbl" class="mono" style="color:#38bdf8;">15°</span></h2>
        <input type="range" id="servo-rng" min="0" max="180" value="15" oninput="document.getElementById('ang-lbl').textContent=this.value+'°'" onchange="sendHwCmd('SERVO:' + this.value)">

        <div style="display:flex; gap:8px; flex-wrap:wrap; margin-bottom:14px;">
          <button class="btn btn-sm" onclick="setServo(15)">0° / Klid (15°)</button>
          <button class="btn btn-sm" onclick="setServo(90)">Střed (90°)</button>
          <button class="btn btn-sm" onclick="setServo(165)">Zakryto / Max (165°)</button>
        </div>

        <h3 style="margin:10px 0 8px; font-size:15px;">⚡ Rychlé hardwarové efekty</h3>
        <div style="display:flex; gap:8px; flex-wrap:wrap;">
          <button class="btn btn-ok" onclick="sendHwCmd('PRESS')">⚡ Stisknout Power PC (PRESS)</button>
          <button class="btn btn-primary" onclick="sendHwCmd('CASH')">🛎️ Cinknout Pokladnu (CASH)</button>
          <button class="btn btn-danger" onclick="sendHwCmd('ALARM')">🚨 Spustit Alarm</button>
        </div>
      </div>

      <!-- RGB LEDKA -->
      <div class="card">
        <span class="pill">RGB LED MODUL (PINY 3, 5, 6)</span>
        <h2 style="margin:10px 0 8px; font-size:18px;">🌈 Barva stavového majáku</h2>
        <div style="display:flex; gap:10px; align-items:center; margin-bottom:12px;">
          <input type="color" id="rgb-pick" value="#38bdf8" style="width:60px; height:40px; border:none; background:none; cursor:pointer;" onchange="sendColorHex(this.value)">
          <span style="font-size:13px; color:#94a3b8;">Vyber libovolnou barvu nebo klikni na předvolbu:</span>
        </div>
        <div class="color-row">
          <div class="swatch" style="background:#10b981;" onclick="sendRgb(0,255,80)" title="Online Zelená"></div>
          <div class="swatch" style="background:#38bdf8;" onclick="sendRgb(0,180,255)" title="Cloud Modrá"></div>
          <div class="swatch" style="background:#a855f7;" onclick="sendRgb(168,40,255)" title="Gaming Fialová"></div>
          <div class="swatch" style="background:#f59e0b;" onclick="sendRgb(255,160,0)" title="Zlatá"></div>
          <div class="swatch" style="background:#ef4444;" onclick="sendRgb(255,0,0)" title="Alarm Červená"></div>
          <div class="swatch" style="background:#ffffff;" onclick="sendRgb(255,255,255)" title="Bílá lampička"></div>
          <div class="swatch" style="background:#000000;" onclick="sendRgb(0,0,0)" title="Vypnout LED"></div>
        </div>

        <hr style="border:none; border-top:1px solid rgba(255,255,255,0.08); margin:16px 0;">
        <label style="display:flex; align-items:center; gap:8px; font-size:13px; cursor:pointer;">
          <input type="checkbox" id="chk-auto-shop" checked style="width:auto;"> 🛒 Automaticky mávnout servem při nové objednávce v E-Shopu (/shop)
        </label>
      </div>
    </div>

    <div class="grid-2">
      <!-- NASTAVENÍ FYZICKÉHO TLAČÍTKA -->
      <div class="card">
        <span class="pill pill-ok">FYZICKÉ TLAČÍTKO NA STOLE (PIN 2)</span>
        <h2 style="margin:10px 0 8px; font-size:18px;">🔘 Co má udělat stisk tlačítka?</h2>
        <label style="font-size:12px; color:#94a3b8;">Krátký stisk (BTN:CLICK):</label>
        <select id="act-click" onchange="saveBtnCfg()">
          <option value="media_play_pause">⏯️ Pauznout / Pustit hudbu a video na PC</option>
          <option value="create_sos">🆘 Vytvořit SOS odkaz vzdálené pomoci</option>
          <option value="cash_test">🛎️ Zkušební efekt Pokladna (CASH)</option>
          <option value="notify">📝 Pouze zapsat do logu</option>
        </select>

        <label style="font-size:12px; color:#94a3b8;">Dlouhé podržení 2 s (BTN:HOLD — Panic režim):</label>
        <select id="act-hold" onchange="saveBtnCfg()">
          <option value="lock_pc">🔒 Okamžitě zamknout Windows PC + červená LED</option>
          <option value="create_sos">🆘 Vytvořit SOS pomoc</option>
          <option value="notify">🚨 Pouze alarm do logu</option>
        </select>
        <div id="btn-cfg-msg" style="font-size:12px; color:#34d399;"></div>
      </div>

      <!-- ŽIVÝ LOG KOMUNIKACE -->
      <div class="card">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
          <h2 style="margin:0; font-size:17px;">📡 Živý Hardware Log</h2>
          <button class="btn btn-sm" onclick="document.getElementById('hw-log').textContent=''">Vyčistit</button>
        </div>
        <div class="log-box mono" id="hw-log">Čekám na příkazy nebo připojení Arduina...\n</div>
      </div>
    </div>
  </div>

  <script>
    let port = null, writer = null, serialConnected = false;
    const te = new TextEncoder(), td = new TextDecoder();

    function addLog(txt) {
      const box = document.getElementById('hw-log');
      box.textContent += `[${new Date().toLocaleTimeString()}] ${txt}\n`;
      box.scrollTop = box.scrollHeight;
    }

    if (!('serial' in navigator)) {
      document.getElementById('btn-usb').style.display = 'none';
      document.getElementById('usb-pill').textContent = 'REŽIM DÁLKOVÝ OVLADAČ (MOBIL)';
      document.getElementById('usb-hint').textContent = 'Tento prohlížeč ovládá Arduino na dálku přes internet (připoj Arduino USB kabelem v Chromu na PC).';
    }

    async function connectUsb() {
      try {
        port = await navigator.serial.requestPort();
        await port.open({ baudRate: 115200 });
        writer = port.writable.getWriter();
        serialConnected = true;
        const p = document.getElementById('usb-pill');
        p.textContent = '🟢 ARDUINO UNO PŘIPOJENO (USB)';
        p.className = 'pill pill-ok';
        document.getElementById('btn-usb').textContent = '🟢 Připojeno';
        addLog('Arduino Uno připojeno přes Web Serial (115200 baud).');
        readSerialLoop();
      } catch (e) {
        addLog('Chyba USB připojení: ' + e.message);
      }
    }

    async function writeSerial(line) {
      if (!writer) return;
      try {
        await writer.write(te.encode(line.trim() + '\n'));
        addLog('PC -> UNO: ' + line.trim());
      } catch (e) {
        addLog('Chyba zápisu do USB: ' + e.message);
      }
    }

    async function readSerialLoop() {
      let buf = '';
      while (port && port.readable) {
        const reader = port.readable.getReader();
        try {
          while (true) {
            const { value, done } = await reader.read();
            if (done) break;
            buf += td.decode(value);
            const lines = buf.split('\n');
            buf = lines.pop();
            for (const raw of lines) {
              const ln = raw.trim();
              if (!ln) continue;
              addLog('UNO -> PC: ' + ln);
              if (ln === 'BTN:CLICK' || ln === 'BTN:HOLD') {
                const r = await fetch('/api/hardware/event', {
                  method: 'POST', headers: {'Content-Type': 'application/json'},
                  body: JSON.stringify({ event: ln })
                });
                const d = await r.json();
                if (d.message) addLog('AKCE: ' + d.message);
              }
            }
          }
        } catch (e) {
          addLog('USB odpojeno.');
          break;
        } finally {
          reader.releaseLock();
        }
      }
    }

    async function sendHwCmd(cmd) {
      if (serialConnected) {
        await writeSerial(cmd);
      } else {
        await fetch('/api/hardware/cmd', {
          method: 'POST', headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({ cmd })
        });
        addLog('Mobil -> Cloud fronta: ' + cmd);
      }
    }

    function setServo(ang) {
      document.getElementById('servo-rng').value = ang;
      document.getElementById('ang-lbl').textContent = ang + '°';
      sendHwCmd('SERVO:' + ang);
    }

    function sendRgb(r, g, b) { sendHwCmd(`LED:${r},${g},${b}`); }
    function sendColorHex(hex) {
      const r = parseInt(hex.slice(1,3), 16), g = parseInt(hex.slice(3,5), 16), b = parseInt(hex.slice(5,7), 16);
      sendRgb(r, g, b);
    }

    async function saveBtnCfg() {
      await fetch('/api/hardware/config', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          click_action: document.getElementById('act-click').value,
          hold_action: document.getElementById('act-hold').value
        })
      });
      document.getElementById('btn-cfg-msg').textContent = '✅ Akce tlačítka uloženy.';
    }

    async function loadCfg() {
      const r = await fetch('/api/hardware/config');
      if (!r.ok) { location.href = '/'; return; }
      const d = await r.json();
      if (d.click_action) document.getElementById('act-click').value = d.click_action;
      if (d.hold_action) document.getElementById('act-hold').value = d.hold_action;
    }

    // POLLING PŘÍKAZŮ Z MOBILU & NOVÝCH OBJEDNÁVEK PRO PŘIPOJENÉ PC
    setInterval(async () => {
      if (!serialConnected) return;
      try {
        const autoShop = document.getElementById('chk-auto-shop').checked ? 1 : 0;
        const r = await fetch('/api/hardware/poll?auto_shop=' + autoShop);
        if (!r.ok) return;
        const d = await r.json();
        for (const cmd of (d.commands || [])) {
          await writeSerial(cmd);
        }
      } catch (e) {}
    }, 650);

    loadCfg();
  </script>
</body>
</html>
"""


def register_hardware_hub(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    STATE_LOCK = ctx["STATE_LOCK"]
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    save_state = ctx["save_state"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]

    HW_QUEUES: Dict[str, List[str]] = {}
    LAST_ORDER_COUNT: Dict[str, int] = {}

    STATE.setdefault("hardware_cfg", {})

    async def _trigger_pc_cmd(owner: str, cmd_payload: Dict[str, Any]) -> bool:
        try:
            from app.pc_bridge import PC_AGENTS
            target = next((a for a in PC_AGENTS.values() if a["owner"].lower() == owner.lower()), None)
            if not target:
                return False
            await target["ws"].send_text(json.dumps({"req_id": uuid.uuid4().hex[:8], **cmd_payload}))
            return True
        except Exception:
            return False

    @router.get("/hardware", response_class=HTMLResponse)
    def hardware_page(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(HARDWARE_HTML)

    @router.get("/api/hardware/config")
    def hw_get_cfg(request: Request):
        u = require_user(request)
        cfg = STATE.get("hardware_cfg", {}).get(u["username"].lower(), {})
        return {"ok": True, "click_action": cfg.get("click_action", "media_play_pause"), "hold_action": cfg.get("hold_action", "lock_pc")}

    @router.post("/api/hardware/config")
    async def hw_save_cfg(request: Request):
        u = require_user(request)
        body = await request.json()
        with STATE_LOCK:
            STATE.setdefault("hardware_cfg", {})[u["username"].lower()] = {
                "click_action": str(body.get("click_action") or "media_play_pause"),
                "hold_action": str(body.get("hold_action") or "lock_pc"),
            }
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    @router.post("/api/hardware/cmd")
    async def hw_enqueue_cmd(request: Request):
        u = require_user(request)
        cmd = str((await request.json()).get("cmd") or "").strip()[:60]
        if not re.match(r"^(LED:[0-9,]+|SERVO:[0-9]+|PRESS|CASH|ALARM|PING)$", cmd):
            raise HTTPException(status_code=400, detail="Nepovolený Arduino příkaz.")
        q = HW_QUEUES.setdefault(u["username"].lower(), [])
        q.append(cmd)
        HW_QUEUES[u["username"].lower()] = q[-20:]
        return {"ok": True}

    @router.get("/api/hardware/poll")
    def hw_poll_cmds(request: Request, auto_shop: int = 1):
        u = require_user(request)
        uname = u["username"].lower()
        cmds = list(HW_QUEUES.get(uname, []))
        HW_QUEUES[uname] = []

        if auto_shop:
            cur_orders = len(STATE.get("qr_orders", []))
            prev = LAST_ORDER_COUNT.get(uname)
            LAST_ORDER_COUNT[uname] = cur_orders
            if prev is not None and cur_orders > prev:
                cmds.append("CASH")

        return {"ok": True, "commands": cmds}

    @router.post("/api/hardware/event")
    async def hw_button_event(request: Request):
        u = require_user(request)
        uname = u["username"].lower()
        ev = str((await request.json()).get("event") or "")
        cfg = STATE.get("hardware_cfg", {}).get(uname, {})
        action = cfg.get("hold_action", "lock_pc") if ev == "BTN:HOLD" else cfg.get("click_action", "media_play_pause")

        msg = f"Událost {ev} zapsána."
        if action == "lock_pc":
            ok = await _trigger_pc_cmd(u["username"], {"cmd": "lock_pc"})
            msg = "🔒 Windows PC bylo zamknuto tlačítkem!" if ok else "PC není připojeno v /my-pc."
        elif action == "media_play_pause":
            ok = await _trigger_pc_cmd(u["username"], {"cmd": "media_key", "key": "play_pause"})
            msg = "⏯️ Play/Pause odesláno na PC!" if ok else "PC není připojeno v /my-pc."
        elif action == "cash_test":
            HW_QUEUES.setdefault(uname, []).append("CASH")
            msg = "🛎️ Spuštěn efekt Pokladna."
        elif action == "create_sos":
            try:
                from app.sos_support import SOS_SESSIONS
                code = f"{secrets.randbelow(900000) + 100000}"
                SOS_SESSIONS[code] = {
                    "code": code, "host": u["username"], "created_ts": time.time(),
                    "created_at": now_iso(), "client_mode": "", "pc_name": "",
                    "frame_b64": "", "commands": [], "messages": [],
                    "laser": {"active": False, "x_pct": 0.5, "y_pct": 0.5, "ts": 0.0},
                }
                msg = f"🆘 Vytvořen SOS odkaz /help/{code}"
            except Exception:
                msg = "SOS modul není aktivní."

        add_audit(u["username"], "HARDWARE_BTN", "INFO", f"{ev} -> {action}: {msg}")
        return {"ok": True, "message": msg}

    app.include_router(router)
