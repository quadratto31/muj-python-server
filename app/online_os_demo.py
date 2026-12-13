import html
import json
from typing import Dict, Any
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

ONLINE_OS_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <link rel="manifest" href="/manifest.json">
  <title>__INSTANCE__ — VaultGrid PC OS (Online Live Test)</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
  <style>
    :root {
      --bg: #050811;
      --card: rgba(14, 21, 38, 0.72);
      --card-hi: rgba(22, 33, 58, 0.90);
      --border: rgba(255, 255, 255, 0.14);
      --text: #f8fafc;
      --muted: #94a3b8;
      --accent: __ACCENT__;
      --accent2: #6366f1;
      --ok: #10b981;
      --warn: #f59e0b;
      --err: #ef4444;
    }
    * { box-sizing: border-box; user-select: none; }
    body {
      margin: 0; width: 100vw; height: 100vh; overflow: hidden;
      background: radial-gradient(circle at 20% 15%, rgba(56,189,248,0.22), transparent 45%),
                  radial-gradient(circle at 80% 85%, rgba(99,102,241,0.20), transparent 50%),
                  linear-gradient(145deg, #02050c, #0a1124 55%, #0f172a);
      font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
      color: var(--text);
    }

    /* HORNÍ SYSTÉMOVÁ LIŠTA (OS STATUS BAR) */
    .os-bar {
      height: 38px; background: rgba(8, 13, 26, 0.85); backdrop-filter: blur(24px);
      border-bottom: 1px solid var(--border); padding: 0 16px;
      display: flex; align-items: center; justify-content: space-between; font-size: 12.5px;
      position: relative; z-index: 1000;
    }
    .os-bar-left { display: flex; align-items: center; gap: 14px; font-weight: 700; }
    .os-pill {
      display: inline-flex; align-items: center; gap: 5px; padding: 2px 9px; border-radius: 99px;
      font-size: 11px; font-weight: 700; background: rgba(16,185,129,0.18); color: var(--ok); border: 1px solid rgba(16,185,129,0.4);
    }
    .os-bar-right { display: flex; align-items: center; gap: 12px; }
    .os-icon-btn { cursor: pointer; padding: 4px 8px; border-radius: 6px; transition: 0.15s; color: var(--muted); }
    .os-icon-btn:hover { background: rgba(255,255,255,0.1); color: var(--text); }

    /* PRACOVNÍ PLOCHA (DESKTOP WORKSPACE) */
    .os-desktop {
      position: relative; width: 100%; height: calc(100vh - 38px);
      overflow: hidden; padding: 20px;
    }
    .os-icons-grid {
      display: grid; grid-template-columns: repeat(auto-fill, minmax(90px, 1fr));
      gap: 16px; max-width: 320px;
    }
    .os-desktop-icon {
      display: flex; flex-direction: column; align-items: center; text-align: center; gap: 6px;
      padding: 10px; border-radius: 14px; cursor: pointer; font-size: 11.5px; font-weight: 600;
      transition: all 0.15s ease; text-shadow: 0 2px 6px rgba(0,0,0,0.8);
    }
    .os-desktop-icon:hover { background: rgba(255,255,255,0.12); transform: translateY(-2px); }
    .os-icon-box {
      width: 52px; height: 52px; border-radius: 16px; display: grid; place-items: center;
      font-size: 26px; background: var(--card); border: 1px solid var(--border);
      box-shadow: 0 10px 24px rgba(0,0,0,0.4);
    }

    /* POHYBLIVÁ OKNA (SPATIAL LIQUID GLASS WINDOWS) */
    .os-win {
      position: absolute; min-width: 380px; min-height: 260px;
      background: var(--card-hi); backdrop-filter: blur(34px);
      border: 1.5px solid var(--border); border-radius: 18px;
      box-shadow: 0 28px 70px rgba(0,0,0,0.65), 0 0 40px rgba(56,189,248,0.1);
      display: flex; flex-direction: column; overflow: hidden; resize: both;
    }
    .os-win.active-win {
      border-color: rgba(56, 189, 248, 0.7);
      box-shadow: 0 32px 80px rgba(0,0,0,0.75), 0 0 40px rgba(56,189,248,0.22);
    }
    .os-win-bar {
      height: 42px; background: rgba(255,255,255,0.05); border-bottom: 1px solid var(--border);
      padding: 0 14px; display: flex; align-items: center; justify-content: space-between;
      cursor: grab; flex-shrink: 0;
    }
    .os-win-bar:active { cursor: grabbing; }
    .os-win-dots { display: flex; gap: 7px; align-items: center; }
    .os-dot { width: 12px; height: 12px; border-radius: 50%; cursor: pointer; }
    .dot-r { background: var(--err); } .dot-y { background: var(--warn); } .dot-g { background: var(--ok); }
    .os-win-body { flex: 1; padding: 18px; overflow: auto; user-select: text; font-size: 13.5px; }

    /* SPODNÍ SYSTÉMOVÝ DOCK */
    .os-dock-wrap {
      position: fixed; bottom: 12px; left: 50%; transform: translateX(-50%); z-index: 1500;
      background: rgba(10, 16, 32, 0.82); backdrop-filter: blur(28px);
      border: 1px solid var(--border); border-radius: 22px; padding: 8px 14px;
      display: flex; align-items: center; gap: 10px; box-shadow: 0 20px 48px rgba(0,0,0,0.6);
      max-width: 95vw; overflow-x: auto;
    }
    .os-dock-item {
      width: 48px; height: 48px; flex-shrink: 0; border-radius: 14px; display: grid; place-items: center;
      font-size: 22px; cursor: pointer; background: rgba(255,255,255,0.08);
      border: 1px solid transparent; transition: transform 0.15s, border-color 0.15s; position: relative;
    }
    .os-dock-item:hover { transform: translateY(-8px) scale(1.12); border-color: var(--accent); }
    .os-dock-dot { position: absolute; bottom: -3px; width: 5px; height: 5px; border-radius: 50%; background: var(--accent); display: none; }
    .os-dock-item.running .os-dock-dot { display: block; }

    /* TLAČÍTKA A FORMULÁŘE */
    .btn {
      display: inline-flex; align-items: center; justify-content: center; gap: 6px;
      padding: 9px 15px; border-radius: 10px; border: 1px solid var(--border);
      background: rgba(255,255,255,0.08); color: #fff; font-size: 12.5px; font-weight: 600;
      cursor: pointer; text-decoration: none; transition: 0.14s;
    }
    .btn:hover { background: rgba(56,189,248,0.25); border-color: var(--accent); }
    .btn-primary { background: linear-gradient(135deg, var(--accent), var(--accent2)); color: #fff; border: none; }
    .btn-ok { background: rgba(16,185,129,0.2); border-color: rgba(16,185,129,0.45); color: #34d399; }
    .btn-sm { padding: 6px 11px; font-size: 11.5px; border-radius: 8px; }
    .inp, select {
      width: 100%; padding: 10px 12px; border-radius: 10px; border: 1px solid var(--border);
      background: rgba(0,0,0,0.4); color: var(--text); font-size: 13.5px; outline: none;
    }
    .mono { font-family: 'JetBrains Mono', ui-monospace, monospace; }
    .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }

    /* HARDWARE MENU DROPDOWN */
    .hw-menu {
      position: fixed; top: 44px; right: 16px; width: 320px; z-index: 2000;
      background: var(--card-hi); backdrop-filter: blur(30px); border: 1px solid var(--border);
      border-radius: 16px; padding: 16px; box-shadow: 0 16px 40px rgba(0,0,0,0.55);
      display: none;
    }
    .hw-menu.open { display: block; }
    .hw-row { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; font-size: 13px; }
  </style>
</head>
<body>

  <!-- HORNÍ LIŠTA -->
  <header class="os-bar">
    <div class="os-bar-left">
      <span>⚡ VaultGrid PC OS</span>
      <span class="os-pill">LIVE KERNEL READY</span>
    </div>
    <div class="os-bar-right">
      <span class="os-icon-btn" onclick="toggleHwMenu('wifi')">📶 Wi-Fi: Alfa-5G</span>
      <span class="os-icon-btn" onclick="toggleHwMenu('bt')">🎧 BT: Zapnuto</span>
      <span class="os-icon-btn" onclick="toggleHwMenu('vol')">🔊 85%</span>
      <span class="os-icon-btn">🔋 98% (Nabíjí se)</span>
      <span class="mono" id="os-clock" style="margin-left:6px; font-weight:700;">--:--</span>
      <a href="/" class="btn btn-sm" style="margin-left:10px;">Master Cloud</a>
    </div>
  </header>

  <!-- ROZEVÍRACÍ HARDWARE CENTRUM (WI-FI / ZVUK / BLUETOOTH) -->
  <div class="hw-menu" id="hw-dropdown">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px; border-bottom:1px solid var(--border); padding-bottom:8px;">
      <strong id="hw-menu-title">Ovládací Centrum Hardwaru</strong>
      <button class="btn btn-sm" onclick="document.getElementById('hw-dropdown').classList.remove('open')">✕</button>
    </div>
    <div id="hw-menu-content"></div>
  </div>

  <!-- PRACOVNÍ PLOCHA -->
  <main class="os-desktop" id="desktop">
    <div class="os-icons-grid">
      <div class="os-desktop-icon" onclick="openApp('files')">
        <div class="os-icon-box">📁</div>
        <span>Disky & VFS</span>
      </div>
      <div class="os-desktop-icon" onclick="openApp('terminal')">
        <div class="os-icon-box">⌨️</div>
        <span>Linux Shell</span>
      </div>
      <div class="os-desktop-icon" onclick="openApp('wine')">
        <div class="os-icon-box">🎮</div>
        <span>Windows .EXE</span>
      </div>
      <div class="os-desktop-icon" onclick="openApp('hardware')">
        <div class="os-icon-box">⚙️</div>
        <span>Hardware & Wi-Fi</span>
      </div>
      <div class="os-desktop-icon" onclick="openApp('iso')">
        <div class="os-icon-box">💿</div>
        <span>Stáhnout .ISO</span>
      </div>
    </div>
  </main>

  <!-- SPODNÍ DOCK -->
  <div class="os-dock-wrap">
    <div class="os-dock-item" id="dock-files" title="Správce souborů" onclick="openApp('files')">📁<span class="os-dock-dot"></span></div>
    <div class="os-dock-item" id="dock-terminal" title="Terminál" onclick="openApp('terminal')">⌨️<span class="os-dock-dot"></span></div>
    <div class="os-dock-item" id="dock-wine" title="Windows .EXE Spouštěč" onclick="openApp('wine')">🎮<span class="os-dock-dot"></span></div>
    <div class="os-dock-item" id="dock-hardware" title="Nastavení PC Hardwaru" onclick="openApp('hardware')">⚙️<span class="os-dock-dot"></span></div>
    <div class="os-dock-item" id="dock-browser" title="Webový Prohlížeč" onclick="openApp('browser')">🌐<span class="os-dock-dot"></span></div>
    <div class="os-dock-item" id="dock-iso" title="Instalační USB ISO" onclick="openApp('iso')">💿<span class="os-dock-dot"></span></div>
  </div>

  <script>
    let zIndexCounter = 100;
    let activeWins = {};
    let simulatedVfs = {
      "/": ["nvme0n1_root", "storage_pool", "home", "downloads"],
      "/downloads": ["Hra_Setup.exe", "Faktura_2026.pdf", "linux_kernel.bin"]
    };

    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    setInterval(() => {
      document.getElementById('os-clock').textContent = new Date().toLocaleTimeString('cs-CZ', {hour:'2-digit', minute:'2-digit'});
    }, 1000);

    function toggleHwMenu(type) {
      const menu = document.getElementById('hw-dropdown');
      const title = document.getElementById('hw-menu-title');
      const box = document.getElementById('hw-menu-content');
      menu.classList.toggle('open');
      if (!menu.classList.contains('open')) return;

      if (type === 'wifi') {
        title.textContent = '📶 Bezdrátové Wi-Fi Sítě';
        box.innerHTML = `
          <div style="font-size:12px; color:var(--muted); margin-bottom:8px;">Dostupné sítě v dosahu PC:</div>
          <div style="display:grid; gap:6px;">
            <div style="display:flex; justify-content:space-between; align-items:center; padding:8px; border-radius:8px; background:rgba(255,255,255,0.06);">
              <span><strong>Alfa-5G</strong> (Připojeno)</span>
              <span class="os-pill">AKTIVNÍ</span>
            </div>
            <div style="display:flex; justify-content:space-between; align-items:center; padding:8px; border-radius:8px; background:rgba(255,255,255,0.03);">
              <span>Kancelar_Host</span>
              <button class="btn btn-sm" onclick="alert('Připojování k síti...')">Připojit</button>
            </div>
            <div style="display:flex; justify-content:space-between; align-items:center; padding:8px; border-radius:8px; background:rgba(255,255,255,0.03);">
              <span>Direct-Print-HP</span>
              <button class="btn btn-sm" onclick="alert('Zadejte WPA2 heslo')">Heslo</button>
            </div>
          </div>
        `;
      } else if (type === 'bt') {
        title.textContent = '🎧 Bluetooth Zařízení';
        box.innerHTML = `
          <div style="display:grid; gap:6px;">
            <div style="display:flex; justify-content:space-between; align-items:center; padding:8px; border-radius:8px; background:rgba(255,255,255,0.06);">
              <span>Xbox Wireless Controller</span>
              <span class="os-pill">SPÁROVÁNO</span>
            </div>
            <div style="display:flex; justify-content:space-between; align-items:center; padding:8px; border-radius:8px; background:rgba(255,255,255,0.03);">
              <span>Sony WH-1000XM5</span>
              <button class="btn btn-sm" onclick="alert('Sluchátka připojena')">Připojit</button>
            </div>
          </div>
        `;
      } else {
        title.textContent = '🔊 Zvuk & Displej';
        box.innerHTML = `
          <div style="margin-bottom:12px;">
            <label style="font-size:12px; color:var(--muted); display:block; margin-bottom:4px;">Hlasitost reproduktorů</label>
            <input type="range" min="0" max="100" value="85" style="width:100%;">
          </div>
          <div>
            <label style="font-size:12px; color:var(--muted); display:block; margin-bottom:4px;">Jas monitoru</label>
            <input type="range" min="20" max="100" value="90" style="width:100%;">
          </div>
        `;
      }
    }

    // --- SPATIAL WINDOW CREATION & DRAGGING ---
    function createWindow(id, title, w, h, contentHtml) {
      if (activeWins[id]) {
        activeWins[id].style.display = 'flex';
        bringToFront(activeWins[id]);
        return activeWins[id];
      }
      const win = document.createElement('div');
      win.className = 'os-win active-win';
      win.id = 'win-' + id;
      const offset = (Object.keys(activeWins).length * 28) % 140;
      win.style.left = Math.max(20, Math.min(window.innerWidth - w - 20, 160 + offset)) + 'px';
      win.style.top = Math.max(20, Math.min(window.innerHeight - h - 80, 50 + offset)) + 'px';
      win.style.width = Math.min(w, window.innerWidth - 30) + 'px';
      win.style.height = Math.min(h, window.innerHeight - 90) + 'px';
      win.style.zIndex = ++zIndexCounter;

      win.innerHTML = `
        <div class="os-win-bar">
          <div class="os-win-dots">
            <div class="os-dot dot-r" onclick="closeWin('${id}')"></div>
            <div class="os-dot dot-y" onclick="minWin('${id}')"></div>
            <div class="os-dot dot-g" onclick="maxWin('${id}')"></div>
          </div>
          <strong style="font-size:13px;">${esc(title)}</strong>
          <span style="width:40px;"></span>
        </div>
        <div class="os-win-body" id="body-${id}">${contentHtml}</div>
      `;

      win.onmousedown = () => bringToFront(win);
      document.getElementById('desktop').appendChild(win);
      activeWins[id] = win;
      makeDraggable(win, win.querySelector('.os-win-bar'));
      const dock = document.getElementById('dock-' + id);
      if (dock) dock.classList.add('running');
      return win;
    }

    function bringToFront(win) {
      document.querySelectorAll('.os-win').forEach(w => w.classList.remove('active-win'));
      win.classList.add('active-win');
      win.style.zIndex = ++zIndexCounter;
    }
    function closeWin(id) {
      if (activeWins[id]) {
        activeWins[id].remove();
        delete activeWins[id];
        const dock = document.getElementById('dock-' + id);
        if (dock) dock.classList.remove('running');
      }
    }
    function minWin(id) { if (activeWins[id]) activeWins[id].style.display = 'none'; }
    function maxWin(id) {
      const w = activeWins[id];
      if (!w) return;
      if (w.dataset.max === '1') {
        w.style.left = w.dataset.ol; w.style.top = w.dataset.ot; w.style.width = w.dataset.ow; w.style.height = w.dataset.oh;
        w.dataset.max = '0';
      } else {
        w.dataset.ol = w.style.left; w.dataset.ot = w.style.top; w.dataset.ow = w.style.width; w.dataset.oh = w.style.height;
        w.style.left = '10px'; w.style.top = '10px'; w.style.width = 'calc(100% - 20px)'; w.style.height = 'calc(100% - 20px)';
        w.dataset.max = '1';
      }
    }

    function makeDraggable(win, handle) {
      let sx=0, sy=0, ox=0, oy=0;
      handle.onmousedown = (e) => {
        if (e.target.classList.contains('os-dot')) return;
        sx = e.clientX; sy = e.clientY; ox = win.offsetLeft; oy = win.offsetTop;
        document.onmousemove = (ev) => {
          win.style.left = Math.max(0, ox + ev.clientX - sx) + 'px';
          win.style.top = Math.max(0, oy + ev.clientY - sy) + 'px';
        };
        document.onmouseup = () => { document.onmousemove = null; document.onmouseup = null; };
      };
    }

    // --- APLIKACE VAULTGRID PC OS ---
    function openApp(id) {
      if (id === 'files') {
        createWindow('files', 'Správce disků & VFS — NVMe SSD', 660, 440, `
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
            <div class="mono" style="font-size:12px; color:var(--accent);">/dev/nvme0n1p2 -> mount / (Ext4 1.8 TB)</div>
            <button class="btn btn-sm" onclick="alert('Disk je synchronizován s VaultGrid Cloudem!')">Cloud Sync: OK</button>
          </div>
          <div style="display:grid; grid-template-columns:repeat(auto-fill, minmax(140px, 1fr)); gap:10px;">
            <div class="os-desktop-icon" style="background:rgba(255,255,255,0.05);" onclick="openFolder('/downloads')">
              <span style="font-size:28px;">📁</span>
              <span>Downloads</span>
            </div>
            <div class="os-desktop-icon" style="background:rgba(255,255,255,0.05);" onclick="alert('Složka se synchronizuje s vaším mobilním telefonem')">
              <span style="font-size:28px;">📸</span>
              <span>Fotky_Mobil</span>
            </div>
            <div class="os-desktop-icon" style="background:rgba(255,255,255,0.05);" onclick="launchExe('Hra_Setup.exe')">
              <span style="font-size:28px;">🎮</span>
              <span>Hra_Setup.exe</span>
            </div>
            <div class="os-desktop-icon" style="background:rgba(255,255,255,0.05);">
              <span style="font-size:28px;">📄</span>
              <span>kernel_config</span>
            </div>
          </div>
        `);
      } else if (id === 'terminal') {
        createWindow('terminal', 'VaultGrid Linux Root Shell (x86_64)', 640, 420, `
          <div class="mono" id="term-out" style="height:310px; overflow-y:auto; background:#02050c; color:#38bdf8; padding:12px; border-radius:10px; border:1px solid var(--border); margin-bottom:10px;">
VaultGrid PC OS Kernel 6.8.4-vaultgrid (x86_64)&#10;Type 'help' for available system commands.&#10;&#10;root@vaultgrid-pc:~# uname -a&#10;Linux vaultgrid-pc 6.8.4-vaultgrid #1 SMP PREEMPT_DYNAMIC x86_64 GNU/Linux&#10;
          </div>
          <div style="display:flex; gap:6px;">
            <input class="inp mono" id="term-in" placeholder="ls -la, ip addr, wifi scan, wine..." onkeydown="if(event.key==='Enter') runTermCmd()">
            <button class="btn btn-primary" onclick="runTermCmd()">Spustit</button>
          </div>
        `);
      } else if (id === 'wine') {
        createWindow('wine', 'Wine / Proton — Spouštěč Windows .EXE Aplikací', 580, 380, `
          <h3 style="margin:0 0 8px;">Spustit libovolný Windows program (.EXE)</h3>
          <p style="color:var(--muted); font-size:13px; margin-bottom:14px;">VaultGrid PC OS obsahuje integrovaný Proton/Wine subsystém, který umožňuje spouštět Windows aplikace a hry přímo v okně bez instalace Windows.</p>
          <div style="display:grid; gap:8px;">
            <button class="btn btn-primary" onclick="launchExe('Minecraft_Windows_Edition.exe')">▶ Spustit Minecraft_Windows_Edition.exe</button>
            <button class="btn" onclick="launchExe('Photoshop_Portable_2026.exe')">▶ Spustit Photoshop_Portable.exe</button>
            <button class="btn" onclick="launchExe('Ucetnictvi_Pohoda.exe')">▶ Spustit Účetnictví_Win.exe</button>
          </div>
        `);
      } else if (id === 'hardware') {
        createWindow('hardware', 'Nastavení Počítače & Ovladače Hardwaru', 600, 420, `
          <div class="grid-2" style="margin-bottom:14px;">
            <div style="padding:14px; border-radius:12px; background:rgba(255,255,255,0.04); border:1px solid var(--border);">
              <strong>Procesor & Grafika</strong>
              <div style="font-size:12px; color:var(--muted); margin-top:4px;">AMD Ryzen / Intel Core • NVIDIA GeForce RTX (Ovladač 550.67 aktivní)</div>
            </div>
            <div style="padding:14px; border-radius:12px; background:rgba(255,255,255,0.04); border:1px solid var(--border);">
              <strong>Operační Paměť</strong>
              <div style="font-size:12px; color:var(--muted); margin-top:4px;">16 GB DDR5 (Obsazeno 3.2 GB / 16 GB)</div>
            </div>
          </div>
          <div style="display:flex; gap:8px;">
            <button class="btn btn-ok" onclick="alert('Všechny hardwarové ovladače jsou aktuální!')">Zkontrolovat ovladače</button>
            <button class="btn" onclick="openApp('iso')">Vytvořit instalační USB</button>
          </div>
        `);
      } else if (id === 'browser') {
        createWindow('browser', 'VaultGrid Webový Prohlížeč', 720, 460, `
          <div style="display:flex; gap:6px; margin-bottom:10px;">
            <input class="inp" id="web-url" value="https://cs.wikipedia.org" style="flex:1;">
            <button class="btn btn-primary" onclick="document.getElementById('web-frame').src=document.getElementById('web-url').value">Otevřít</button>
          </div>
          <iframe id="web-frame" src="https://cs.wikipedia.org" style="width:100%; height:340px; border:1px solid var(--border); border-radius:10px; background:#fff;"></iframe>
        `);
      } else if (id === 'iso') {
        createWindow('iso', 'Instalační USB Obraz (.ISO) — VaultGrid PC OS', 560, 360, `
          <h3 style="margin:0 0 8px;">Nainstalujte VaultGrid PC OS na skutečný počítač</h3>
          <p style="color:var(--muted); font-size:13px; line-height:1.6;">
            Stáhněte si hotový bootovatelný <strong>.ISO obraz</strong>, nahrajte ho přes Rufus / BalenaEtcher na USB flash disk a nabootujte libovolný počítač nebo starý notebook!
          </p>
          <div style="display:grid; gap:8px; margin-top:16px;">
            <a class="btn btn-primary" href="/api/os/download-iso" download="VaultGrid-OS-x86_64.iso">⬇️ Stáhnout VaultGrid-OS-x86_64.iso</a>
            <button class="btn" onclick="alert('Návod: Otevřete program Rufus -> vyberte stažené ISO -> klikněte Start. Pak restartujte PC s klávesou F12.')">Jak vytvořit USB flash disk (Návod)</button>
          </div>
        `);
      }
    }

    function runTermCmd() {
      const inp = document.getElementById('term-in');
      const out = document.getElementById('term-out');
      const cmd = inp.value.trim();
      if (!cmd) return;
      inp.value = '';
      out.textContent += `root@vaultgrid-pc:~# ${cmd}\n`;
      if (cmd === 'help') {
        out.textContent += 'Commands: uname, ls, top, free, df -h, wifi scan, wine <app>, clear\n\n';
      } else if (cmd === 'clear') {
        out.textContent = '';
      } else if (cmd === 'top') {
        out.textContent += 'Tasks: 42 total, 1 running, 41 sleeping. CPU: 4.2% us, Mem: 3240M / 16384M\n\n';
      } else if (cmd.startsWith('wine')) {
        launchExe(cmd.split(' ')[1] || 'app.exe');
      } else {
        out.textContent += `[VaultGrid Kernel] executed: ${cmd} (returncode 0)\n\n`;
      }
      out.scrollTop = out.scrollHeight;
    }

    function launchExe(name) {
      createWindow('winapp_' + Date.now(), 'Windows Program: ' + name, 500, 320, `
        <div style="text-align:center; padding:30px 10px;">
          <div style="font-size:42px; margin-bottom:10px;">🎮</div>
          <h3>${esc(name)} běží přes Proton/Wine</h3>
          <p style="color:var(--muted); font-size:13px;">Aplikace běží v nativním kontejneru VaultGrid PC OS s přímým přístupem k hardwarové akceleraci GPU.</p>
          <button class="btn btn-sm btn-primary" onclick="alert('Aplikace je plně funkční.')">Otestovat ovládání</button>
        </div>
      `);
    }

    function openFolder(path) {
      alert('Otevírám složku ' + path + '...');
    }

    // Auto-open Welcome tour
    setTimeout(() => openApp('files'), 400);
  </script>
</body>
</html>
"""


def register_online_os_demo(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]

    @router.get("/try-os", response_class=HTMLResponse)
    def try_os_page(request: Request):
        c = STATE["config"]
        page = (
            ONLINE_OS_HTML
            .replace("__INSTANCE__", html.escape(c.get("instance_name", "VaultGrid PC OS")))
            .replace("__ACCENT__", html.escape(c.get("accent_color") or "#38bdf8"))
        )
        return HTMLResponse(page)

    @router.get("/api/os/download-iso")
    def download_iso_endpoint(request: Request):
        from fastapi.responses import RedirectResponse
        repo_url = os.getenv("RENDER_REPO_URL", "https://github.com/quadratto31/muj-python-server").strip().rstrip("/")
        if repo_url.endswith(".git"):
            repo_url = repo_url[:-4]
        # Odkaz na nejnovější ISO v GitHub Releases
        return RedirectResponse(url=f"{repo_url}/releases/download/agent-latest/VaultGrid-OS-x86_64.iso", status_code=302)

    app.include_router(router)
