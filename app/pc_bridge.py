import os
import re
import json
import uuid
import html
import socket
import base64
import asyncio
import mimetypes
from typing import Dict, Any, Optional
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Request, HTTPException, UploadFile, File, Form
from fastapi.responses import HTMLResponse, Response, RedirectResponse, StreamingResponse

PC_AGENTS: Dict[str, Dict[str, Any]] = {}

MY_PC_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>__INSTANCE__ — Moje PC 4.0 (TeamViewer, Herní Stream & WoL)</title>
  <style>
    :root { --bg:#070b12; --card:#111928; --elev:#172133; --border:rgba(255,255,255,0.1); --text:#f1f5f9; --muted:#94a3b8; --accent:#38bdf8; }
    * { box-sizing:border-box; }
    body { margin:0; font-family:Inter,system-ui,sans-serif; background:var(--bg); color:var(--text); padding:18px; }
    .wrap { max-width:1280px; margin:0 auto; }
    .top { display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:16px; }
    .panel { background:var(--card); border:1px solid var(--border); border-radius:14px; padding:18px; margin-bottom:16px; }
    .btn { display:inline-flex; align-items:center; gap:6px; padding:8px 13px; border-radius:9px; border:1px solid var(--border); background:var(--elev); color:var(--text); font-size:12.5px; font-weight:600; cursor:pointer; text-decoration:none; }
    .btn:hover { filter:brightness(1.12); }
    .btn-primary { background:var(--accent); color:#050a14; border:none; }
    .btn-ok { background:rgba(16,185,129,0.2); border-color:rgba(16,185,129,0.45); color:#34d399; }
    .btn-danger { background:rgba(239,68,68,0.16); border-color:rgba(239,68,68,0.45); color:#fca5a5; }
    .btn-sm { padding:5px 10px; font-size:11.5px; }
    .grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(270px,1fr)); gap:14px; margin-bottom:16px; }
    .tabs { display:flex; gap:6px; flex-wrap:wrap; border-bottom:1px solid var(--border); padding-bottom:10px; margin-bottom:14px; }
    .tab { padding:7px 13px; border-radius:8px; background:var(--elev); border:1px solid var(--border); color:var(--muted); cursor:pointer; font-size:12.5px; font-weight:600; }
    .tab.active { background:rgba(56,189,248,0.15); border-color:var(--accent); color:var(--text); }
    .pane { display:none; }
    .pane.active { display:block; }
    .mono { font-family:ui-monospace,SFMono-Regular,Consolas,monospace; }
    .pill { padding:3px 9px; border-radius:99px; font-size:11px; font-weight:700; }
    .pill-ok { background:rgba(16,185,129,0.16); color:#34d399; }
    .pill-off { background:rgba(239,68,68,0.16); color:#fca5a5; }
    .inp, select { padding:9px 11px; border-radius:9px; border:1px solid var(--border); background:var(--bg); color:var(--text); font-size:13px; }
    .inp { width:100%; }
    table { width:100%; border-collapse:collapse; font-size:13px; }
    th, td { padding:9px 10px; border-bottom:1px solid var(--border); text-align:left; }
    th { color:var(--muted); font-size:11px; text-transform:uppercase; background:var(--elev); }
    tr:hover td { background:rgba(255,255,255,0.03); }
    .tv-screen-wrap { background:#000; border-radius:10px; border:1px solid var(--border); min-height:280px; display:grid; place-items:center; overflow:hidden; margin-bottom:10px; position:relative; }
    .tv-screen { max-width:100%; max-height:76vh; display:none; cursor:crosshair; user-select:none; }
    .tv-screen-wrap:fullscreen .tv-screen { max-height:100vh; width:auto; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="top">
      <div>
        <h1 style="margin:0; font-size:21px;">🖥️ Moje PC 4.0 — TeamViewer, Herní Stream, Wake-on-LAN & Disky</h1>
        <div style="font-size:12.5px; color:var(--muted);">Neomezené ovládání bez 5minutových limitů, sdílená schránka, Gamepad mód a kopírování do Cloudu</div>
      </div>
      <div style="display:flex; gap:8px; flex-wrap:wrap;">
        <a href="/byos" class="btn btn-primary">🔗 Spárovat nové PC (Kód)</a>
        <a href="/desktop" class="btn">OS Desktop</a>
        <a href="/" class="btn">Dashboard</a>
        <button class="btn" onclick="loadAgents()">🔄 Obnovit</button>
      </div>
    </div>

    <div id="agents-grid" class="grid"></div>

    <div class="panel" id="pc-workspace" style="display:none;">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:12px;">
        <div style="display:flex; align-items:center; gap:10px;">
          <strong id="pc-title" style="font-size:16px;">Počítač</strong>
          <span class="pill pill-ok mono" id="pc-latency">Odezva: -- ms</span>
        </div>
        <div style="display:flex; gap:6px; flex-wrap:wrap;">
          <button class="btn btn-sm" onclick="pcAction('mount_webdav')">Připojit WebDAV Z:\</button>
          <button class="btn btn-sm" onclick="pcAction('lock_pc')">Zamknout Windows</button>
          <button class="btn btn-sm btn-danger" onclick="if(confirm('Uspat počítač?')) pcAction('sleep_pc')">Uspat PC</button>
        </div>
      </div>

      <div class="tabs">
        <button class="tab active" onclick="switchTab('p-screen', this); takeScreenshot();">🖱️ TeamViewer & Gaming</button>
        <button class="tab" onclick="switchTab('p-files', this)">📁 Soubory & Disky</button>
        <button class="tab" onclick="switchTab('p-shell', this)">⌨️ Vzdálený PowerShell</button>
        <button class="tab" onclick="switchTab('p-procs', this); loadProcs();">📊 Správce úloh</button>
      </div>

      <!-- 1. TEAMVIEWER ŽIVÉ OVLÁDÁNÍ -->
      <div class="pane active" id="p-screen">
        <div style="display:flex; gap:8px; flex-wrap:wrap; align-items:center; margin-bottom:10px;">
          <button class="btn btn-primary" onclick="takeScreenshot()">📸 Obnovit</button>
          <select id="fps-mode" onchange="restartLiveIfRunning()">
            <option value="500">2 FPS (Úsporný)</option>
            <option value="110" selected>10 FPS (Turbo)</option>
            <option value="50">20 FPS (Herní Ultra)</option>
          </select>
          <button class="btn btn-ok" id="btn-live-scr" onclick="toggleLiveScreen()">▶️ Zapnout živý přenos</button>
          <button class="btn" onclick="toggleFullscreen()">⛶ Celá obrazovka</button>
          <label style="display:inline-flex; align-items:center; gap:5px; font-size:12.5px; cursor:pointer;">
            <input type="checkbox" id="chk-tv-mouse" checked style="width:auto;"> Myš
          </label>
          <label style="display:inline-flex; align-items:center; gap:5px; font-size:12.5px; cursor:pointer;">
            <input type="checkbox" id="chk-live-kbd" style="width:auto;"> Živá klávesnice
          </label>
          <label style="display:inline-flex; align-items:center; gap:5px; font-size:12.5px; cursor:pointer;">
            <input type="checkbox" id="chk-gamepad" onchange="toggleGamepad(this.checked)" style="width:auto;"> 🎮 Gamepad
          </label>
        </div>

        <div class="tv-screen-wrap" id="tv-wrap" tabindex="0">
          <img id="scr-img" class="tv-screen" src=""
               onclick="onScreenClick(event, 'left')"
               ondblclick="onScreenClick(event, 'double')"
               oncontextmenu="event.preventDefault(); onScreenClick(event, 'right');">
          <span id="scr-hint" style="color:var(--muted);">Klikněte na „Obnovit“ nebo „Zapnout živý přenos“.</span>
        </div>

        <div style="display:flex; gap:8px; flex-wrap:wrap; align-items:center; margin-bottom:8px;">
          <input class="inp" id="tv-text" placeholder="Napsat text na vzdáleném PC..." style="flex:1;" onkeydown="if(event.key==='Enter') sendKeyText()">
          <button class="btn btn-primary" onclick="sendKeyText()">Odeslat text</button>
          <button class="btn" onclick="pushClipboardToPc()">📋 Vložit moji schránku do PC</button>
          <button class="btn" onclick="pullClipboardFromPc()">📥 Zkopírovat schránku z PC</button>
        </div>
        <div style="display:flex; gap:6px; flex-wrap:wrap;">
          <button class="btn btn-sm" onclick="sendKeyCombo('enter')">Enter</button>
          <button class="btn btn-sm" onclick="sendKeyCombo('backspace')">Backspace</button>
          <button class="btn btn-sm" onclick="sendKeyCombo('esc')">Esc</button>
          <button class="btn btn-sm" onclick="sendKeyCombo('win')">Win</button>
          <button class="btn btn-sm" onclick="sendKeyCombo('win+d')">Plocha (Win+D)</button>
          <button class="btn btn-sm" onclick="sendKeyCombo('alt+tab')">Alt + Tab</button>
          <button class="btn btn-sm" onclick="sendKeyCombo('alt+f4')">Alt + F4</button>
          <button class="btn btn-sm" onclick="sendKeyCombo('ctrl+shift+esc')">Správce úloh</button>
          <button class="btn btn-sm" onclick="sendKeyCombo('ctrl+c')">Ctrl + C</button>
          <button class="btn btn-sm" onclick="sendKeyCombo('ctrl+v')">Ctrl + V</button>
        </div>
      </div>

      <!-- 2. SOUBORY -->
      <div class="pane" id="p-files">
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:10px;">
          <div class="mono" id="pc-path" style="font-size:12.5px; color:var(--accent);"></div>
          <div style="display:flex; gap:6px; flex-wrap:wrap;">
            <button class="btn btn-sm" onclick="goParent()">⬆️ O úroveň výš</button>
            <button class="btn btn-sm" onclick="listPcDir('')">💾 Všechny disky</button>
            <label class="btn btn-sm btn-primary" style="cursor:pointer;">
              ⬆️ Nahrát do PC <input type="file" style="display:none;" onchange="uploadToPc(this.files)">
            </label>
          </div>
        </div>
        <div id="pc-media-box" style="display:none; margin-bottom:14px; padding:12px; border-radius:10px; background:var(--bg); border:1px solid var(--border);"></div>
        <div id="pc-files"></div>
      </div>

      <!-- 3. POWERSHELL -->
      <div class="pane" id="p-shell">
        <pre id="sh-out" class="mono" style="height:340px; overflow-y:auto; background:#02050c; color:#38bdf8; padding:12px; border-radius:10px; border:1px solid var(--border); margin:0 0 10px;">PowerShell připraven.\n</pre>
        <div style="display:flex; gap:8px;">
          <input class="inp mono" id="sh-in" placeholder="Např.: Get-Process | Select -First 10" onkeydown="if(event.key==='Enter') runShell()">
          <button class="btn btn-primary" onclick="runShell()">Spustit na PC</button>
        </div>
      </div>

      <!-- 4. SPRÁVCE ÚLOH -->
      <div class="pane" id="p-procs">
        <div style="display:flex; justify-content:space-between; margin-bottom:10px;">
          <strong>Top běžící procesy</strong>
          <button class="btn btn-sm" onclick="loadProcs()">Obnovit</button>
        </div>
        <div id="procs-wrap"></div>
      </div>
    </div>
  </div>

  <script>
    let activeAgent = null, currentPath = '', liveTimer = null, scrBusy = false, gpTimer = null;

    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    function fmtBytes(n) { let v=Number(n||0), u=['B','KB','MB','GB','TB'], i=0; while(v>=1024&&i<u.length-1){v/=1024;i++;} return (i<2?v.toFixed(1):v.toFixed(2))+' '+u[i]; }

    function switchTab(id, btn) {
      document.querySelectorAll('.pane').forEach(p => p.classList.remove('active'));
      document.querySelectorAll('.tab').forEach(b => b.classList.remove('active'));
      document.getElementById(id).classList.add('active'); btn.classList.add('active');
    }

    async function loadAgents() {
      const d = await (await fetch('/api/pc/status')).json();
      const g = document.getElementById('agents-grid'), list = d.agents || [];
      if (!list.length) {
        g.innerHTML = `<div class="panel" style="grid-column:1/-1;"><strong>Žádné PC zatím nebylo připojeno.</strong><p style="color:var(--muted); margin:6px 0 10px;">Stáhni si <code>VaultGrid-Setup.exe</code> nebo spáruj PC jedním 6místným kódem.</p><a class="btn btn-primary btn-sm" href="/byos">🔗 Spárovat PC teď</a></div>`;
        return;
      }
      g.innerHTML = list.map(a => a.online ? `
        <div class="panel" style="margin:0; cursor:pointer;" onclick="openPc('${esc(a.agent_id)}')">
          <div style="display:flex; justify-content:space-between; align-items:center;"><strong>💻 ${esc(a.pc_name)}</strong><span class="pill pill-ok">ONLINE</span></div>
          <div style="font-size:12px; color:var(--muted); margin-top:8px;">CPU: <strong>${esc(a.stats.cpu||'-')}%</strong> • RAM: <strong>${esc(a.stats.ram||'-')}%</strong><br>MAC: <span class="mono">${esc(a.mac||'-')}</span></div>
          <button class="btn btn-sm btn-primary" style="margin-top:12px; width:100%;">Ovládat PC (TeamViewer & Disky)</button>
        </div>` : `
        <div class="panel" style="margin:0; opacity:0.88;">
          <div style="display:flex; justify-content:space-between; align-items:center;"><strong>💻 ${esc(a.pc_name)}</strong><span class="pill pill-off">OFFLINE</span></div>
          <div style="font-size:12px; color:var(--muted); margin-top:8px;">MAC: <span class="mono">${esc(a.mac||'neznámá')}</span> • IP: <span class="mono">${esc(a.local_ip||'-')}</span></div>
          <button class="btn btn-sm btn-ok" style="margin-top:12px; width:100%;" onclick="wakePc('${esc(a.agent_id)}')">⚡ Zapnout PC (Wake-on-LAN)</button>
        </div>`).join('');
    }

    async function wakePc(aid) {
      const r = await fetch('/api/pc/wake', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: aid }) });
      const d = await r.json();
      alert(d.message || d.detail || 'Wake-on-LAN paket odeslán.');
    }

    function openPc(aid) {
      activeAgent = aid;
      document.getElementById('pc-workspace').style.display = 'block';
      document.getElementById('pc-title').textContent = '💻 ' + aid.split(':').slice(1).join(':');
      takeScreenshot();
      listPcDir('');
    }

    async function takeScreenshot() {
      if (!activeAgent || scrBusy) return;
      scrBusy = true;
      const t0 = performance.now();
      try {
        const r = await fetch('/api/pc/screenshot', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activeAgent }) });
        const d = await r.json();
        if (d.ok && d.b64) {
          const img = document.getElementById('scr-img');
          img.src = 'data:image/jpeg;base64,' + d.b64;
          img.style.display = 'block';
          document.getElementById('scr-hint').style.display = 'none';
          document.getElementById('pc-latency').textContent = 'Odezva: ' + Math.round(performance.now() - t0) + ' ms';
        }
      } catch (e) {} finally { scrBusy = false; }
    }

    function toggleLiveScreen() {
      const btn = document.getElementById('btn-live-scr');
      if (liveTimer) {
        clearInterval(liveTimer); liveTimer = null;
        btn.textContent = '▶️ Zapnout živý přenos';
      } else {
        const ms = Number(document.getElementById('fps-mode').value || 110);
        takeScreenshot();
        liveTimer = setInterval(takeScreenshot, ms);
        btn.textContent = '⏹️ Zastavit přenos';
      }
    }

    function restartLiveIfRunning() {
      if (!liveTimer) return;
      clearInterval(liveTimer);
      const ms = Number(document.getElementById('fps-mode').value || 110);
      liveTimer = setInterval(takeScreenshot, ms);
    }

    function toggleFullscreen() {
      const el = document.getElementById('tv-wrap');
      if (!document.fullscreenElement) el.requestFullscreen().catch(() => {});
      else document.exitFullscreen();
    }

    async function onScreenClick(ev, btnType) {
      if (!activeAgent || !document.getElementById('chk-tv-mouse').checked) return;
      document.getElementById('tv-wrap').focus();
      const img = ev.target;
      const rect = img.getBoundingClientRect();
      const xPct = Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width));
      const yPct = Math.max(0, Math.min(1, (ev.clientY - rect.top) / rect.height));
      await fetch('/api/pc/input', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ agent_id: activeAgent, cmd: 'mouse_click', x_pct: xPct, y_pct: yPct, button: btnType })
      });
      setTimeout(takeScreenshot, 120);
    }

    // ŽIVÁ KLÁVESNICE NAD OBRAZOVKOU
    document.getElementById('tv-wrap').addEventListener('keydown', async function(e) {
      if (!activeAgent || !document.getElementById('chk-live-kbd').checked) return;
      e.preventDefault();
      if (e.key === 'Enter') return sendKeyCombo('enter');
      if (e.key === 'Backspace') return sendKeyCombo('backspace');
      if (e.key === 'Escape') return sendKeyCombo('esc');
      if (e.key === 'Tab') return sendKeyCombo('tab');
      if (e.ctrlKey && e.key.toLowerCase() === 'c') return sendKeyCombo('ctrl+c');
      if (e.ctrlKey && e.key.toLowerCase() === 'v') return sendKeyCombo('ctrl+v');
      if (e.key.length === 1) {
        await fetch('/api/pc/input', {
          method: 'POST', headers: {'Content-Type':'application/json'},
          body: JSON.stringify({ agent_id: activeAgent, cmd: 'key_text', text: e.key })
        });
      }
    });

    // GAMEPAD HERNÍ MÓD
    function toggleGamepad(on) {
      if (gpTimer) { clearInterval(gpTimer); gpTimer = null; }
      if (!on) return;
      gpTimer = setInterval(async () => {
        if (!activeAgent) return;
        const pads = navigator.getGamepads ? navigator.getGamepads() : [];
        const gp = pads[0];
        if (!gp) return;
        if (gp.buttons[0] && gp.buttons[0].pressed) sendKeyCombo('space');
        if (gp.buttons[1] && gp.buttons[1].pressed) sendKeyCombo('esc');
        if (gp.axes[0] < -0.5) await fetch('/api/pc/input', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({agent_id:activeAgent, cmd:'key_text', text:'a'}) });
        if (gp.axes[0] > 0.5) await fetch('/api/pc/input', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({agent_id:activeAgent, cmd:'key_text', text:'d'}) });
        if (gp.axes[1] < -0.5) await fetch('/api/pc/input', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({agent_id:activeAgent, cmd:'key_text', text:'w'}) });
        if (gp.axes[1] > 0.5) await fetch('/api/pc/input', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({agent_id:activeAgent, cmd:'key_text', text:'s'}) });
      }, 140);
    }

    async function sendKeyText() {
      const inp = document.getElementById('tv-text'), txt = inp.value;
      if (!activeAgent || !txt) return;
      inp.value = '';
      await fetch('/api/pc/input', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activeAgent, cmd: 'key_text', text: txt }) });
      setTimeout(takeScreenshot, 150);
    }

    async function sendKeyCombo(combo) {
      if (!activeAgent) return;
      await fetch('/api/pc/input', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activeAgent, cmd: 'key_combo', combo }) });
      setTimeout(takeScreenshot, 160);
    }

    async function pushClipboardToPc() {
      if (!activeAgent) return;
      try {
        const txt = await navigator.clipboard.readText();
        if (!txt) { alert('Tvoje schránka je prázdná.'); return; }
        await fetch('/api/pc/input', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activeAgent, cmd: 'key_text', text: txt }) });
        alert('Text odeslán na vzdálené PC.');
      } catch (e) { alert('Povol prohlížeči čtení schránky nebo použij políčko vedle.'); }
    }

    async function pullClipboardFromPc() {
      if (!activeAgent) return;
      const r = await fetch('/api/pc/exec', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activeAgent, command: 'Get-Clipboard' }) });
      const d = await r.json();
      const txt = (d.output || '').trim();
      if (txt) {
        await navigator.clipboard.writeText(txt);
        alert('Schránka ze vzdáleného PC zkopírována k tobě!');
      } else {
        alert('Schránka na PC je prázdná.');
      }
    }

    function goParent() {
      if (!currentPath) return;
      const clean = currentPath.replace(/[\\/]+$/, '');
      const idx = Math.max(clean.lastIndexOf('\\'), clean.lastIndexOf('/'));
      if (idx <= 2) listPcDir(/^[A-Za-z]:$/.test(clean) ? '' : clean.slice(0, 3));
      else listPcDir(clean.slice(0, idx));
    }

    async function listPcDir(path) {
      if (!activeAgent) return;
      currentPath = path;
      document.getElementById('pc-path').textContent = path || 'Tento počítač (Disky)';
      const box = document.getElementById('pc-files');
      box.innerHTML = '<div style="color:var(--muted);">Načítám obsah z PC...</div>';
      const r = await fetch('/api/pc/ls', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activeAgent, path }) });
      if (!r.ok) { box.innerHTML = '<div style="color:#fca5a5;">Chyba komunikace s PC.</div>'; return; }
      const items = (await r.json()).items || [];
      if (!items.length) { box.innerHTML = '<div style="color:var(--muted);">Složka je prázdná.</div>'; return; }
      box.innerHTML = `<table><thead><tr><th>Název</th><th>Velikost</th><th>Akce</th></tr></thead><tbody>${items.map(it => {
        const streamUrl = `/api/pc/stream?agent_id=${encodeURIComponent(activeAgent)}&path=${encodeURIComponent(it.path)}`;
        const isMedia = !it.is_dir && /\.(mp4|mov|webm|mkv|mp3|wav|png|jpg|jpeg|gif|webp|pdf)$/i.test(it.name);
        return `<tr>
          <td style="cursor:pointer;" onclick="${it.is_dir ? `listPcDir('${esc(it.path.replace(/\\/g,'\\\\'))}')` : ''}"><strong>${it.is_dir?'📁 ':'📄 '}${esc(it.name)}</strong></td>
          <td class="mono">${it.is_dir?(it.info||'SLOŽKA'):fmtBytes(it.size)}</td>
          <td style="display:flex; gap:5px; flex-wrap:wrap;">${it.is_dir
            ? `<button class="btn btn-sm" onclick="listPcDir('${esc(it.path.replace(/\\/g,'\\\\'))}')">Otevřít</button>`
            : `${isMedia ? `<button class="btn btn-sm" onclick="previewPcFile('${esc(streamUrl)}','${esc(it.name)}')">Přehrát</button>` : ''}
               <button class="btn btn-sm" onclick="copyPcToCloud('${esc(it.path.replace(/\\/g,'\\\\'))}','${esc(it.name)}')">☁️ Do Cloudu</button>
               <a class="btn btn-sm btn-primary" href="${streamUrl}" download="${esc(it.name)}">Stáhnout</a>`
          }</td>
        </tr>`;
      }).join('')}</tbody></table>`;
    }

    async function copyPcToCloud(path, name) {
      const r = await fetch('/api/pc/copy-to-cloud', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ agent_id: activeAgent, path, name })
      });
      const d = await r.json();
      if (r.ok) alert('✅ Soubor "' + name + '" byl zkopírován do tvého VaultGrid Cloudu!');
      else alert(d.detail || 'Chyba při kopírování');
    }

    function previewPcFile(url, name) {
      const box = document.getElementById('pc-media-box'); box.style.display = 'block';
      let inner = `<iframe src="${url}" style="width:100%; height:420px; border:none; background:#fff; border-radius:8px;"></iframe>`;
      if (/\.(mp4|mov|webm|mkv)$/i.test(name)) inner = `<video src="${url}" controls autoplay style="width:100%; max-height:460px; border-radius:8px;"></video>`;
      else if (/\.(mp3|wav)$/i.test(name)) inner = `<audio src="${url}" controls autoplay style="width:100%;"></audio>`;
      else if (/\.(png|jpg|jpeg|gif|webp)$/i.test(name)) inner = `<img src="${url}" style="max-width:100%; max-height:460px; display:block; margin:auto; border-radius:8px;">`;
      box.innerHTML = `<div style="display:flex; justify-content:space-between; margin-bottom:8px;"><strong>${esc(name)}</strong><button class="btn btn-sm" onclick="document.getElementById('pc-media-box').style.display='none'; document.getElementById('pc-media-box').innerHTML='';">Zavřít</button></div>${inner}`;
    }

    async function uploadToPc(files) {
      if (!activeAgent || !currentPath || !files.length) { alert('Otevřete nejprve složku na PC.'); return; }
      for (const f of files) { const fd = new FormData(); fd.append('agent_id', activeAgent); fd.append('dir_path', currentPath); fd.append('file', f); await fetch('/api/pc/upload', { method: 'POST', body: fd }); }
      listPcDir(currentPath);
    }

    async function runShell() {
      const inp = document.getElementById('sh-in'), out = document.getElementById('sh-out'), cmd = inp.value.trim();
      if (!cmd || !activeAgent) return;
      inp.value = ''; out.textContent += `PS> ${cmd}\n`;
      const d = await (await fetch('/api/pc/exec', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activeAgent, command: cmd }) })).json();
      out.textContent += (d.output || '') + '\n\n'; out.scrollTop = out.scrollHeight;
    }

    async function loadProcs() {
      if (!activeAgent) return;
      const d = await (await fetch('/api/pc/procs', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activeAgent }) })).json();
      document.getElementById('procs-wrap').innerHTML = `<table><thead><tr><th>PID</th><th>Proces</th><th>RAM</th><th>Akce</th></tr></thead><tbody>${(d.procs||[]).map(p => `<tr><td class="mono">${p.pid}</td><td><strong>${esc(p.name)}</strong></td><td class="mono">${p.mem_mb} MB</td><td><button class="btn btn-sm btn-danger" onclick="killProc(${p.pid})">Ukončit</button></td></tr>`).join('')}</tbody></table>`;
    }

    async function killProc(pid) { if (!confirm('Ukončit PID ' + pid + '?')) return; await fetch('/api/pc/action', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activeAgent, action: 'kill', pid }) }); loadProcs(); }
    async function pcAction(action) { if (!activeAgent) return; const d = await (await fetch('/api/pc/action', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activeAgent, action }) })).json(); alert(d.message || 'Odesláno.'); }

    loadAgents();
  </script>
</body>
</html>
"""


def _send_wol_magic_packet(mac: str) -> None:
    clean = mac.replace(":", "").replace("-", "").strip()
    if len(clean) != 12:
        raise ValueError("Neplatná MAC adresa")
    packet = b"\xff" * 6 + bytes.fromhex(clean) * 16
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.sendto(packet, ("255.255.255.255", 9))


def register_pc_bridge(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    save_state = ctx["save_state"]
    add_audit = ctx["add_audit"]
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    resolve_api_token = ctx["resolve_api_token"]
    now_iso = ctx["now_iso"]
    _upload_blob_with_raid1 = ctx["_upload_blob_with_raid1"]
    index_item_for_ai = ctx["index_item_for_ai"]

    async def _rpc_call(agent_id: str, payload: Dict[str, Any], timeout: float = 25.0) -> Dict[str, Any]:
        agent = PC_AGENTS.get(agent_id)
        if not agent:
            raise HTTPException(status_code=404, detail="PC agent není připojen")
        req_id = uuid.uuid4().hex[:10]
        fut = asyncio.get_running_loop().create_future()
        agent["pending"][req_id] = fut
        try:
            await agent["ws"].send_text(json.dumps({"req_id": req_id, **payload}))
            return await asyncio.wait_for(fut, timeout=timeout)
        finally:
            agent["pending"].pop(req_id, None)

    def _check_agent_access(u: Dict[str, Any], agent_id: str) -> Dict[str, Any]:
        agent = PC_AGENTS.get(agent_id)
        if not agent:
            raise HTTPException(status_code=404, detail="PC je offline")
        if u.get("role") not in ("admin", "superadmin") and agent["owner"].lower() != u["username"].lower():
            raise HTTPException(status_code=403, detail="Přístup k cizímu PC zakázán")
        return agent

    @router.websocket("/ws/pc-bridge")
    async def ws_pc_bridge(websocket: WebSocket):
        token = websocket.query_params.get("token", "")
        owner = resolve_api_token(f"Bearer {token}") if token else None
        if not owner:
            await websocket.close(code=4001)
            return
        pc_name = (websocket.query_params.get("pc") or "Windows-PC").strip()[:40]
        agent_id = f"{owner}:{pc_name}"
        await websocket.accept()
        PC_AGENTS[agent_id] = {"agent_id": agent_id, "owner": owner, "pc_name": pc_name, "ws": websocket, "stats": {}, "pending": {}, "connected_at": now_iso()}
        try:
            while True:
                msg = json.loads(await websocket.receive_text())
                if msg.get("type") == "heartbeat":
                    st = msg.get("stats") or {}
                    PC_AGENTS[agent_id]["stats"] = st
                    saved = STATE.setdefault("saved_pcs", {})
                    prev = saved.get(agent_id, {})
                    if st.get("mac") and (prev.get("mac") != st.get("mac") or prev.get("local_ip") != st.get("local_ip")):
                        saved[agent_id] = {
                            "agent_id": agent_id, "owner": owner, "pc_name": pc_name,
                            "mac": st.get("mac", ""), "local_ip": st.get("local_ip", ""), "last_seen": now_iso(),
                        }
                        save_state(STATE, sync_hf=False)
                elif msg.get("req_id") and msg["req_id"] in PC_AGENTS[agent_id]["pending"]:
                    fut = PC_AGENTS[agent_id]["pending"][msg["req_id"]]
                    if not fut.done():
                        fut.set_result(msg)
        except (WebSocketDisconnect, Exception):
            pass
        finally:
            PC_AGENTS.pop(agent_id, None)

    @router.get("/my-pc", response_class=HTMLResponse)
    def my_pc_page(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(MY_PC_HTML.replace("__INSTANCE__", html.escape(STATE["config"].get("instance_name", "VaultGrid"))))

    @router.get("/api/pc/status")
    def pc_status(request: Request):
        u = require_user(request)
        merged: Dict[str, Dict[str, Any]] = {}
        for aid, sp in (STATE.get("saved_pcs") or {}).items():
            if u.get("role") in ("admin", "superadmin") or sp["owner"].lower() == u["username"].lower():
                merged[aid] = {"agent_id": aid, "owner": sp["owner"], "pc_name": sp["pc_name"], "mac": sp.get("mac", ""), "local_ip": sp.get("local_ip", ""), "stats": {}, "online": False}
        for aid, a in PC_AGENTS.items():
            if u.get("role") in ("admin", "superadmin") or a["owner"].lower() == u["username"].lower():
                merged[aid] = {
                    "agent_id": aid, "owner": a["owner"], "pc_name": a["pc_name"],
                    "mac": (a["stats"] or {}).get("mac", ""), "local_ip": (a["stats"] or {}).get("local_ip", ""),
                    "stats": a["stats"], "online": True,
                }
        return {"ok": True, "agents": list(merged.values())}

    @router.post("/api/pc/wake")
    async def pc_wake(request: Request):
        u = require_user(request)
        aid = (await request.json()).get("agent_id", "")
        sp = (STATE.get("saved_pcs") or {}).get(aid)
        if not sp or not sp.get("mac"):
            raise HTTPException(status_code=404, detail="Pro tento počítač není uložena MAC adresa pro Wake-on-LAN.")
        if u.get("role") not in ("admin", "superadmin") and sp["owner"].lower() != u["username"].lower():
            raise HTTPException(status_code=403)

        mac = sp["mac"]
        relayed = 0
        for other_id, other_a in PC_AGENTS.items():
            if other_id != aid and other_a["owner"].lower() == sp["owner"].lower():
                try:
                    res = await _rpc_call(other_id, {"cmd": "wol_send", "mac": mac}, timeout=10.0)
                    if res.get("ok"):
                        relayed += 1
                except Exception:
                    pass
        if relayed == 0:
            try:
                _send_wol_magic_packet(mac)
            except Exception:
                pass
        add_audit(u["username"], "WAKE_ON_LAN", "INFO", f"WoL pro {aid} ({mac}), přes {relayed} LAN agentů")
        msg = f"Wake-on-LAN Magic Packet ({mac}) byl odeslán přes {relayed} běžící PC ve vaší síti!" if relayed else "Magic Packet odeslán (pro probuzení přes internet mějte v domácí síti zapnutý alespoň 1 další PC/mini-PC s Agentem)."
        return {"ok": True, "message": msg}

    @router.post("/api/pc/input")
    async def pc_input(request: Request):
        u = require_user(request)
        body = await request.json()
        aid = body.get("agent_id", "")
        _check_agent_access(u, aid)
        return await _rpc_call(aid, {k: v for k, v in body.items() if k != "agent_id"}, timeout=10.0)

    @router.post("/api/pc/ls")
    async def pc_ls(request: Request):
        u = require_user(request)
        body = await request.json()
        _check_agent_access(u, body.get("agent_id", ""))
        res = await _rpc_call(body["agent_id"], {"cmd": "ls", "path": body.get("path", "")})
        return {"ok": True, "items": res.get("items", [])}

    @router.post("/api/pc/copy-to-cloud")
    async def pc_copy_to_cloud(request: Request):
        import main as _m
        u = require_user(request)
        body = await request.json()
        aid = body.get("agent_id", "")
        path = body.get("path", "")
        safe_name = os.path.basename(body.get("name") or path or "pc_file.bin")
        _check_agent_access(u, aid)

        chunks = []
        off = 0
        total = None
        while total is None or off < total:
            res = await _rpc_call(aid, {"cmd": "read_chunk", "path": path, "offset": off, "length": 1024 * 1024}, timeout=35.0)
            if not res.get("ok"):
                raise HTTPException(status_code=404, detail=res.get("error", "Nelze přečíst soubor z PC"))
            total = int(res.get("total_size", 0))
            if total > 40 * 1024 * 1024:
                raise HTTPException(status_code=413, detail="Pro přímý převod přes web je limit 40 MB (větší soubory nahraj přes disk V:\\).")
            b = base64.b64decode(res.get("b64", ""))
            if not b:
                break
            chunks.append(b)
            off += len(b)

        raw = b"".join(chunks)
        fid = f"file_{uuid.uuid4().hex[:8]}"
        blob_dir = getattr(_m, "LOCAL_BLOB_DIR", "/tmp")
        local_path = os.path.join(blob_dir, f"{fid}_{safe_name}")
        with open(local_path, "wb") as fp:
            fp.write(raw)

        hf_info = _upload_blob_with_raid1(local_path, fid, safe_name, raid1=False)
        slug = re.sub(r"[^a-z0-9-]+", "-", safe_name.lower().rsplit(".", 1)[0]).strip("-") or fid
        item = {
            "id": fid, "name": safe_name, "type": "file",
            "mime": mimetypes.guess_type(safe_name)[0] or "application/octet-stream",
            "parent_id": None, "slug": slug, "locked": False, "encrypted": False,
            "trashed": False, "acl": "private", "allowed_users": [], "tags": ["from-pc"],
            "share_token": uuid.uuid4().hex[:10], "size_bytes": len(raw),
            "hf_repo": hf_info["hf_repo"], "hf_path": hf_info["hf_path"],
            "mirror_repo": hf_info["mirror_repo"], "mirror_path": hf_info["mirror_path"],
            "local_path": local_path, "versions": [], "created_at": now_iso(), "updated_at": now_iso(),
        }
        STATE["files"].append(item)
        index_item_for_ai(item, raw)
        add_audit(u["username"], "PC_TO_CLOUD", "INFO", f"Soubor '{safe_name}' zkopírován z PC do Cloudu")
        save_state(STATE, sync_hf=True)
        return {"ok": True, "id": fid}

    @router.get("/api/pc/stream")
    @router.get("/api/pc/download")
    async def pc_stream(agent_id: str, path: str, request: Request):
        u = require_user(request)
        _check_agent_access(u, agent_id)
        mime, _ = mimetypes.guess_type(path)
        mime = mime or "application/octet-stream"
        range_hdr: Optional[str] = request.headers.get("Range")
        start, length = 0, 1024 * 1024
        if range_hdr and range_hdr.startswith("bytes="):
            try:
                s_str, e_str = range_hdr.replace("bytes=", "", 1).split(",")[0].strip().split("-", 1)
                start = int(s_str) if s_str else 0
                if e_str:
                    length = min(4 * 1024 * 1024, max(1, int(e_str) - start + 1))
            except Exception:
                pass
        res = await _rpc_call(agent_id, {"cmd": "read_chunk", "path": path, "offset": start, "length": length}, timeout=35.0)
        if not res.get("ok"):
            raise HTTPException(status_code=404, detail=res.get("error", "Nelze číst"))
        data = base64.b64decode(res.get("b64", ""))
        total = int(res.get("total_size", len(data)))
        if range_hdr and total > 0:
            end = min(total - 1, start + len(data) - 1)
            return Response(content=data, status_code=206, media_type=mime, headers={"Content-Range": f"bytes {start}-{end}/{total}", "Accept-Ranges": "bytes", "Content-Length": str(len(data))})
        if total <= len(data):
            return Response(content=data, media_type=mime, headers={"Accept-Ranges": "bytes", "Content-Length": str(len(data))})

        async def stream_rest():
            yield data
            off = len(data)
            while off < total:
                chunk_res = await _rpc_call(agent_id, {"cmd": "read_chunk", "path": path, "offset": off, "length": 1024 * 1024}, timeout=35.0)
                if not chunk_res.get("ok"):
                    break
                b = base64.b64decode(chunk_res.get("b64", ""))
                if not b:
                    break
                yield b
                off += len(b)

        return StreamingResponse(stream_rest(), media_type=mime, headers={"Accept-Ranges": "bytes", "Content-Length": str(total)})

    @router.post("/api/pc/upload")
    async def pc_upload(request: Request, agent_id: str = Form(...), dir_path: str = Form(...), file: UploadFile = File(...)):
        u = require_user(request)
        _check_agent_access(u, agent_id)
        b64 = base64.b64encode(await file.read()).decode("ascii")
        res = await _rpc_call(agent_id, {"cmd": "write", "dir_path": dir_path, "name": file.filename or "upload.bin", "b64": b64}, timeout=45.0)
        return {"ok": bool(res.get("ok"))}

    @router.post("/api/pc/screenshot")
    async def pc_screenshot(request: Request):
        u = require_user(request)
        aid = (await request.json()).get("agent_id", "")
        _check_agent_access(u, aid)
        return await _rpc_call(aid, {"cmd": "screenshot"}, timeout=20.0)

    @router.post("/api/pc/exec")
    async def pc_exec(request: Request):
        u = require_user(request)
        body = await request.json()
        _check_agent_access(u, body.get("agent_id", ""))
        return await _rpc_call(body["agent_id"], {"cmd": "exec", "command": body.get("command", "")}, timeout=25.0)

    @router.post("/api/pc/procs")
    async def pc_procs(request: Request):
        u = require_user(request)
        aid = (await request.json()).get("agent_id", "")
        _check_agent_access(u, aid)
        return await _rpc_call(aid, {"cmd": "procs"}, timeout=15.0)

    @router.post("/api/pc/action")
    async def pc_action(request: Request):
        u = require_user(request)
        body = await request.json()
        _check_agent_access(u, body.get("agent_id", ""))
        return await _rpc_call(body["agent_id"], {"cmd": body.get("action", ""), "pid": body.get("pid")})

    app.include_router(router)
