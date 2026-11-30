import html
from typing import Dict, Any
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse

DESKTOP_OS_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link rel="manifest" href="/manifest.json">
  <title>__INSTANCE_NAME__ — VaultGrid OS Desktop</title>
  <style>
    :root {
      --accent: __ACCENT__;
      --glass: rgba(15, 23, 42, 0.78);
      --glass-hi: rgba(24, 35, 58, 0.92);
      --border: rgba(255, 255, 255, 0.14);
      --text: #f8fafc;
      --muted: #94a3b8;
    }
    * { box-sizing: border-box; user-select: none; }
    body {
      margin: 0; height: 100vh; overflow: hidden; color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", sans-serif;
      background:
        radial-gradient(circle at 18% 20%, rgba(56, 189, 248, 0.28), transparent 45%),
        radial-gradient(circle at 82% 80%, rgba(99, 102, 241, 0.28), transparent 50%),
        linear-gradient(145deg, #030712, #0b1326 60%, #111827);
    }
    .menubar {
      height: 36px; background: rgba(6, 10, 20, 0.78); backdrop-filter: blur(20px);
      border-bottom: 1px solid var(--border); padding: 0 16px;
      display: flex; align-items: center; justify-content: space-between; font-size: 12.5px;
      position: relative; z-index: 1000;
    }
    .desktop-area { position: relative; width: 100%; height: calc(100vh - 36px); overflow: hidden; }
    .desktop-icons {
      position: absolute; top: 20px; left: 20px; display: grid; gap: 14px;
      grid-template-columns: repeat(2, 86px);
    }
    .d-icon {
      display: flex; flex-direction: column; align-items: center; text-align: center; gap: 5px;
      padding: 10px 6px; border-radius: 12px; cursor: pointer; font-size: 11.5px;
      transition: 0.14s; text-shadow: 0 2px 6px rgba(0,0,0,0.8);
    }
    .d-icon:hover { background: rgba(255,255,255,0.12); }
    .d-icon-box {
      width: 46px; height: 46px; border-radius: 13px; display: grid; place-items: center;
      font-size: 22px; background: var(--glass); border: 1px solid var(--border);
      box-shadow: 0 10px 22px rgba(0,0,0,0.35);
    }

    .os-win {
      position: absolute; min-width: 340px; min-height: 240px;
      background: var(--glass-hi); backdrop-filter: blur(28px);
      border: 1px solid var(--border); border-radius: 14px;
      box-shadow: 0 26px 65px rgba(0,0,0,0.62);
      display: flex; flex-direction: column; overflow: hidden;
      resize: both;
    }
    .win-bar {
      height: 38px; background: rgba(255,255,255,0.04); border-bottom: 1px solid var(--border);
      padding: 0 12px; display: flex; align-items: center; justify-content: space-between;
      cursor: grab; flex-shrink: 0;
    }
    .win-bar:active { cursor: grabbing; }
    .win-dots { display: flex; gap: 7px; }
    .dot { width: 12px; height: 12px; border-radius: 50%; cursor: pointer; }
    .dot-r { background: #ef4444; }
    .dot-y { background: #f59e0b; }
    .dot-g { background: #10b981; }
    .win-body { flex: 1; padding: 14px; overflow: auto; user-select: text; font-size: 13px; }

    .dock-wrap {
      position: fixed; bottom: 12px; left: 50%; transform: translateX(-50%); z-index: 1500;
      background: rgba(12, 18, 32, 0.78); backdrop-filter: blur(24px);
      border: 1px solid var(--border); border-radius: 18px; padding: 7px 12px;
      display: flex; align-items: center; gap: 8px; box-shadow: 0 18px 44px rgba(0,0,0,0.55);
    }
    .dock-item {
      width: 44px; height: 44px; border-radius: 12px; display: grid; place-items: center;
      font-size: 20px; cursor: pointer; background: rgba(255,255,255,0.06);
      border: 1px solid transparent; transition: transform 0.14s, border-color 0.14s;
      position: relative;
    }
    .dock-item:hover { transform: translateY(-6px) scale(1.1); border-color: var(--accent); }
    .dock-dot { position: absolute; bottom: -4px; width: 5px; height: 5px; border-radius: 50%; background: var(--accent); display: none; }
    .dock-item.running .dock-dot { display: block; }

    .btn {
      display: inline-flex; align-items: center; gap: 5px; padding: 7px 12px; border-radius: 8px;
      border: 1px solid var(--border); background: rgba(255,255,255,0.08); color: var(--text);
      font-size: 12px; font-weight: 600; cursor: pointer; text-decoration: none;
    }
    .btn-primary { background: var(--accent); color: #050a14; border: none; }
    .inp {
      width: 100%; padding: 8px 10px; border-radius: 8px; border: 1px solid var(--border);
      background: rgba(0,0,0,0.35); color: var(--text); font-size: 13px; outline: none;
    }
    .pill { padding: 2px 8px; border-radius: 99px; font-size: 11px; font-weight: 600; background: rgba(16,185,129,0.18); color: #34d399; }
    .toast-os {
      position: fixed; top: 48px; right: 16px; z-index: 2000; display: grid; gap: 8px;
    }
    .toast-box {
      padding: 10px 14px; border-radius: 10px; background: var(--glass-hi); border: 1px solid var(--accent);
      font-size: 12.5px; box-shadow: 0 12px 28px rgba(0,0,0,0.5);
    }
  </style>
</head>
<body>
  <header class="menubar">
    <div style="display:flex; align-items:center; gap:14px;">
      <strong>__INSTANCE_NAME__</strong>
      <span style="color:var(--muted);">NODE: __NODE_ID__</span>
      <span class="pill" id="ws-pill">Live WS: Připojování...</span>
    </div>
    <div style="display:flex; align-items:center; gap:10px;">
      <a href="/" class="btn" style="padding:4px 10px;">Přepnout do OMV Classic</a>
      <span id="clock" style="font-variant-numeric:tabular-nums;">--:--</span>
    </div>
  </header>

  <main class="desktop-area" id="desktop">
    <div class="desktop-icons">
      <div class="d-icon" onclick="openApp('files')"><div class="d-icon-box">📁</div><span>Soubory VFS</span></div>
      <div class="d-icon" onclick="openApp('ai')"><div class="d-icon-box">🤖</div><span>VaultAI</span></div>
      <div class="d-icon" onclick="openApp('store')"><div class="d-icon-box">🛍️</div><span>VaultStore</span></div>
      <div class="d-icon" onclick="openApp('chat')"><div class="d-icon-box">💬</div><span>Live Chat</span></div>
      <div class="d-icon" onclick="openApp('agent')"><div class="d-icon-box">💻</div><span>Win11 Agent</span></div>
      <div class="d-icon" onclick="openApp('mypc')"><div class="d-icon-box">🖥️</div><span>Moje PC</span></div>
      <div class="d-icon" onclick="window.open('/photos', '_blank')"><div class="d-icon-box">📸</div><span>VaultPhotos</span></div>
      <div class="d-icon" onclick="window.open('/photos', '_blank')"><div class="d-icon-box">📸</div><span>VaultPhotos</span></div>
      <div class="d-icon" onclick="openApp('omv')"><div class="d-icon-box">⚙️</div><span>OMV Klasik</span></div>
    </div>
  </main>

  <div class="dock-wrap">
    <div class="dock-item" id="dock-files" title="Správce souborů" onclick="openApp('files')">📁<span class="dock-dot"></span></div>
    <div class="dock-item" id="dock-ai" title="VaultAI" onclick="openApp('ai')">🤖<span class="dock-dot"></span></div>
    <div class="dock-item" id="dock-store" title="VaultStore App Store" onclick="openApp('store')">🛍️<span class="dock-dot"></span></div>
    <div class="dock-item" id="dock-invoices" title="Fakturace PDF" onclick="openApp('invoices')">🧾<span class="dock-dot"></span></div>
    <div class="dock-item" id="dock-chat" title="Real-Time Chat" onclick="openApp('chat')">💬<span class="dock-dot"></span></div>
    <div class="dock-item" id="dock-terminal" title="Root Konzole" onclick="openApp('terminal')">⌨️<span class="dock-dot"></span></div>
    <div class="dock-item" id="dock-agent" title="Windows 11 Sync Agent" onclick="openApp('agent')">💻<span class="dock-dot"></span></div>
  </div>

  <div class="toast-os" id="os-toasts"></div>

  <script>
    let zTop = 100;
    let BOOT = {};
    let ws = null;

    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    function notify(msg) {
      const box = document.createElement('div');
      box.className = 'toast-box';
      box.textContent = msg;
      document.getElementById('os-toasts').appendChild(box);
      setTimeout(() => box.remove(), 3500);
    }
    setInterval(() => {
      document.getElementById('clock').textContent = new Date().toLocaleTimeString('cs-CZ', {hour:'2-digit', minute:'2-digit'});
    }, 1000);

    async function loadBoot() {
      const r = await fetch('/api/bootstrap');
      if (r.ok) BOOT = await r.json();
    }

    function connectWS() {
      const proto = location.protocol === 'https:' ? 'wss:' : 'ws:';
      ws = new WebSocket(`${proto}//${location.host}/ws/live`);
      ws.onopen = () => { document.getElementById('ws-pill').textContent = 'Live WS: ONLINE'; };
      ws.onclose = () => {
        document.getElementById('ws-pill').textContent = 'Live WS: Odpojeno';
        setTimeout(connectWS, 3000);
      };
      ws.onmessage = (ev) => {
        const msg = JSON.parse(ev.data);
        if (msg.type === 'presence') {
          document.getElementById('ws-pill').textContent = `Live WS: ${msg.data.online_count} online`;
        } else if (msg.type === 'chat') {
          const box = document.getElementById('os-chat-log');
          if (box) {
            box.innerHTML += `<div style="margin-bottom:6px;"><strong>${esc(msg.data.sender)}:</strong> ${esc(msg.data.text)}</div>`;
            box.scrollTop = box.scrollHeight;
          } else {
            notify(`Nová zpráva (${msg.data.sender}): ${msg.data.text}`);
          }
        }
      };
    }

    function createWindow(id, title, w, h, htmlBody) {
      const existing = document.getElementById('win-' + id);
      if (existing) {
        existing.style.display = 'flex';
        existing.style.zIndex = ++zTop;
        return existing;
      }
      const win = document.createElement('div');
      win.id = 'win-' + id;
      win.className = 'os-win';
      const offset = (document.querySelectorAll('.os-win').length * 28) % 140;
      win.style.left = (150 + offset) + 'px';
      win.style.top = (40 + offset) + 'px';
      win.style.width = w + 'px';
      win.style.height = h + 'px';
      win.style.zIndex = ++zTop;
      win.onmousedown = () => { win.style.zIndex = ++zTop; };
      win.innerHTML = `
        <div class="win-bar" id="bar-${id}">
          <div class="win-dots">
            <div class="dot dot-r" onclick="closeWin('${id}')"></div>
            <div class="dot dot-y" onclick="minWin('${id}')"></div>
            <div class="dot dot-g" onclick="maxWin('${id}')"></div>
          </div>
          <strong style="font-size:12.5px;">${esc(title)}</strong>
          <span style="width:40px;"></span>
        </div>
        <div class="win-body" id="body-${id}">${htmlBody}</div>
      `;
      document.getElementById('desktop').appendChild(win);
      const dockEl = document.getElementById('dock-' + id);
      if (dockEl) dockEl.classList.add('running');
      makeDraggable(win, win.querySelector('.win-bar'));
      return win;
    }

    function closeWin(id) {
      const w = document.getElementById('win-' + id);
      if (w) w.remove();
      const d = document.getElementById('dock-' + id);
      if (d) d.classList.remove('running');
    }
    function minWin(id) { const w = document.getElementById('win-' + id); if (w) w.style.display = 'none'; }
    function maxWin(id) {
      const w = document.getElementById('win-' + id);
      if (!w) return;
      if (w.dataset.max === '1') {
        w.style.left = w.dataset.ol; w.style.top = w.dataset.ot; w.style.width = w.dataset.ow; w.style.height = w.dataset.oh;
        w.dataset.max = '0';
      } else {
        w.dataset.ol = w.style.left; w.dataset.ot = w.style.top; w.dataset.ow = w.style.width; w.dataset.oh = w.style.height;
        w.style.left = '0px'; w.style.top = '0px'; w.style.width = '100%'; w.style.height = '100%';
        w.dataset.max = '1';
      }
    }

    function makeDraggable(win, handle) {
      let sx=0, sy=0, ox=0, oy=0;
      handle.onmousedown = (e) => {
        if (e.target.classList.contains('dot')) return;
        sx = e.clientX; sy = e.clientY; ox = win.offsetLeft; oy = win.offsetTop;
        document.onmousemove = (ev) => {
          win.style.left = Math.max(0, ox + ev.clientX - sx) + 'px';
          win.style.top = Math.max(0, oy + ev.clientY - sy) + 'px';
        };
        document.onmouseup = () => { document.onmousemove = null; document.onmouseup = null; };
      };
    }

    async function openApp(id) {
      await loadBoot();
      if (id === 'omv') { location.href = '/'; return; }
      if (id === 'files') {
        const items = (BOOT.files || []).filter(f => !f.trashed);
        createWindow('files', 'Správce souborů VFS', 640, 420, `
          <div style="display:flex; justify-content:space-between; margin-bottom:10px;">
            <span>Celkem položek: <strong>${items.length}</strong></span>
            <a href="/" class="btn btn-primary">Otevřít plný VFS & Chunked Upload</a>
          </div>
          <div style="display:grid; grid-template-columns:repeat(auto-fill, minmax(150px,1fr)); gap:8px;">
            ${items.map(f => `<div style="padding:10px; border-radius:9px; background:rgba(255,255,255,0.05); border:1px solid var(--border);">
              <div style="font-weight:600; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${f.type==='folder'?'📁 ':'📄 '}${esc(f.name)}</div>
              ${f.type==='file'?`<a href="/api/files/raw/${encodeURIComponent(f.id)}" target="_blank" style="font-size:11px; color:var(--accent);">Otevřít</a>`:''}
            </div>`).join('')}
          </div>
        `);
      } else if (id === 'ai') {
        createWindow('ai', 'VaultAI Asistent', 540, 380, `
          <div style="display:flex; gap:8px; margin-bottom:10px;">
            <input class="inp" id="os-ai-q" placeholder="Zeptej se na soubory...">
            <button class="btn btn-primary" onclick="runOsAi()">Dotaz</button>
          </div>
          <div id="os-ai-ans" style="white-space:pre-wrap; line-height:1.5; color:var(--muted);">Zadejte dotaz nad vaším úložištěm.</div>
        `);
      } else if (id === 'store') {
        const res = await (await fetch('/api/store/catalog')).json();
        createWindow('store', 'VaultStore — App Store', 620, 420, `
          <div style="display:grid; gap:10px;">
            ${(res.catalog || []).map(a => `<div style="padding:12px; border-radius:10px; background:rgba(255,255,255,0.05); border:1px solid var(--border); display:flex; justify-content:space-between; align-items:center; gap:12px;">
              <div><strong>${esc(a.name)}</strong> <span style="font-size:11px; color:var(--accent);">v${esc(a.version)}</span><div style="font-size:12px; color:var(--muted);">${esc(a.desc)}</div></div>
              <button class="btn ${a.installed?'':'btn-primary'}" onclick="toggleStoreApp('${esc(a.id)}')">${a.installed?'Odinstalovat':'Instalovat'}</button>
            </div>`).join('')}
          </div>
        `);
      } else if (id === 'invoices') {
        createWindow('invoices', 'Fakturace & Generátor faktur', 460, 360, `
          <input class="inp" id="inv-no" placeholder="Číslo faktury (např. 2026-001)" style="margin-bottom:8px;">
          <input class="inp" id="inv-cl" placeholder="Odběratel (např. Firma s.r.o.)" style="margin-bottom:8px;">
          <input class="inp" id="inv-desc" value="Cloudové služby VaultGrid OS" style="margin-bottom:8px;">
          <input class="inp" type="number" id="inv-amt" value="1990" style="margin-bottom:12px;">
          <button class="btn btn-primary" onclick="genOsInvoice()">Vystavit a uložit do /Faktury</button>
          <div id="inv-out" style="margin-top:10px;"></div>
        `);
      } else if (id === 'chat') {
        const msgs = BOOT.chat_messages || [];
        createWindow('chat', 'Live VaultChat (WebSocket)', 440, 380, `
          <div id="os-chat-log" style="height:260px; overflow-y:auto; padding:8px; background:rgba(0,0,0,0.3); border-radius:8px; margin-bottom:10px;">
            ${msgs.map(m => `<div style="margin-bottom:6px;"><strong>${esc(m.sender)}:</strong> ${esc(m.text)}</div>`).join('')}
          </div>
          <div style="display:flex; gap:6px;">
            <input class="inp" id="os-chat-in" placeholder="Napsat zprávu..." onkeydown="if(event.key==='Enter') sendOsChat()">
            <button class="btn btn-primary" onclick="sendOsChat()">Poslat</button>
          </div>
        `);
      } else if (id === 'terminal') {
        createWindow('terminal', 'Root Command Konzole', 580, 380, `
          <pre id="os-cli-out" style="height:260px; overflow-y:auto; background:#02050c; color:#38bdf8; padding:10px; border-radius:8px; margin:0 0 8px;">VaultGrid OS Desktop Shell\n</pre>
          <div style="display:flex; gap:6px;"><input class="inp" id="os-cli-in" placeholder="help" onkeydown="if(event.key==='Enter') runOsCli()"><button class="btn btn-primary" onclick="runOsCli()">Spustit</button></div>
        `);
      } } else if (id === 'mypc') {
        createWindow('mypc', 'Moje PC (Vzdálený přístup Bridge 2.0)', 980, 620,
          `<iframe src="/my-pc" style="width:100%;height:100%;border:none;border-radius:8px;"></iframe>`
        ); else if (id === 'agent') {
        createWindow('agent', 'Windows 11 Sync & Tray Agent', 480, 300, `
          <p style="color:var(--muted); margin-top:0;">Stáhněte si obousměrného synchronizačního klienta pro Windows 11 (PC ↔ Cloud + Tray lišta + Auto-Mount disku Z:\\):</p>
          <a href="/api/agent/download-exe" class="btn btn-primary" style="margin-bottom:8px;">⬇️ Stáhnout VaultGrid-Agent.exe (Windows 11)</a><br>
          <a href="/api/agent/download-exe" class="btn btn-primary" style="margin-bottom:8px;">⬇️ Stáhnout VaultGrid-Agent.exe (Windows 11)</a><br>
          <a href="/api/agent/download-windows-sync" download="vaultgrid_win_agent.py" class="btn btn-primary">Stáhnout vaultgrid_win_agent.py</a>
          <pre style="margin-top:12px; padding:10px; background:rgba(0,0,0,0.35); border-radius:8px; font-size:11.5px; overflow-x:auto;">pip install pystray pillow\npython vaultgrid_win_agent.py --mount-z</pre>
        `);
      }
    }

    async function runOsAi() {
      const d = await (await fetch('/api/ai/query', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ prompt: document.getElementById('os-ai-q').value }) })).json();
      document.getElementById('os-ai-ans').textContent = `[${d.provider}]\n${d.answer}`;
    }
    async function toggleStoreApp(app_id) {
      await fetch('/api/store/toggle', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ app_id }) });
      closeWin('store'); openApp('store');
    }
    async function genOsInvoice() {
      const d = await (await fetch('/api/store/invoice-gen', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ number: document.getElementById('inv-no').value, client: document.getElementById('inv-cl').value, desc: document.getElementById('inv-desc').value, amount: document.getElementById('inv-amt').value }) })).json();
      document.getElementById('inv-out').innerHTML = `<a class="btn" href="${d.url}" target="_blank">Otevřít fakturu ${esc(d.filename)}</a>`;
      notify('Faktura vystavena: ' + d.filename);
    }
    function sendOsChat() {
      const inp = document.getElementById('os-chat-in');
      const txt = inp.value.trim();
      if (!txt || !ws) return;
      inp.value = '';
      ws.send(JSON.stringify({ type: 'chat', data: { text: txt } }));
    }
    async function runOsCli() {
      const inp = document.getElementById('os-cli-in'), out = document.getElementById('os-cli-out'), cmd = inp.value.trim();
      if (!cmd) return;
      inp.value = '';
      const d = await (await fetch('/api/cli/exec', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ command: cmd }) })).json();
      out.textContent += `# ${cmd}\n${d.output}\n\n`; out.scrollTop = out.scrollHeight;
    }

    loadBoot().then(connectWS);
  </script>
</body>
</html>
"""


def register_desktop_os_ui(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    current_user = ctx["current_user"]

    @router.get("/desktop", response_class=HTMLResponse)
    def desktop_os_route(request: Request):
        u = current_user(request)
        if not u:
            return RedirectResponse(url="/", status_code=302)
        c = STATE["config"]
        page = (
            DESKTOP_OS_HTML
            .replace("__INSTANCE_NAME__", html.escape(c.get("instance_name", "VaultGrid Cloud")))
            .replace("__NODE_ID__", html.escape(c.get("node_id", "master")))
            .replace("__ACCENT__", html.escape(c.get("accent_color") or "#38bdf8"))
        )
        return HTMLResponse(page)

    app.include_router(router)
