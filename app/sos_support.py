import re
import html
import json
import time
import base64
import secrets
from typing import Dict, Any, List
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, Response, RedirectResponse

# Relace uloženy pouze v RAM (po restartu nebo ukončení zmizí)
SOS_SESSIONS: Dict[str, Dict[str, Any]] = {}

SOS_HELPER_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>VaultGrid SOS — Vzdálená Pomoc jedním odkazem</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@400;700&display=swap" rel="stylesheet">
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; font-family: 'Inter', sans-serif; background: #050811; color: #f8fafc; padding: 22px 18px 80px; }
    .mono { font-family: 'JetBrains Mono', monospace; }
    .wrap { max-width: 1220px; margin: 0 auto; }
    .top { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; margin-bottom: 18px; }
    .card { background: rgba(13,19,34,0.92); border: 1px solid rgba(255,255,255,0.1); border-radius: 18px; padding: 20px; margin-bottom: 16px; }
    .btn { display: inline-flex; align-items: center; justify-content: center; gap: 6px; padding: 9px 15px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.14); background: rgba(255,255,255,0.06); color: #fff; font-weight: 600; font-size: 13px; cursor: pointer; text-decoration: none; font-family: inherit; }
    .btn:hover { background: rgba(255,255,255,0.12); }
    .btn-primary { background: linear-gradient(135deg, #38bdf8, #6366f1); border: none; }
    .btn-danger { background: rgba(239,68,68,0.18); border-color: rgba(239,68,68,0.45); color: #fca5a5; }
    .btn-sm { padding: 6px 10px; font-size: 12px; border-radius: 8px; }
    .pill { display: inline-block; padding: 3px 10px; border-radius: 99px; font-size: 11px; font-weight: 700; background: rgba(56,189,248,0.15); color: #38bdf8; }
    .pill-ok { background: rgba(16,185,129,0.16); color: #34d399; }
    .input { width: 100%; padding: 10px 12px; border-radius: 10px; background: #040711; border: 1px solid rgba(255,255,255,0.15); color: #fff; font-size: 13.5px; outline: none; font-family: inherit; }
    .sos-grid { display: grid; grid-template-columns: 1fr 320px; gap: 16px; }
    @media (max-width: 960px) { .sos-grid { grid-template-columns: 1fr; } }
    .screen-stage { background: #000; border: 1px solid rgba(255,255,255,0.12); border-radius: 14px; min-height: 360px; display: grid; place-items: center; overflow: hidden; position: relative; }
    .screen-img { max-width: 100%; max-height: 72vh; cursor: crosshair; display: none; user-select: none; }
    .chat-box { display: flex; flex-direction: column; height: 100%; min-height: 380px; max-height: 72vh; }
    .chat-log { flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: 8px; margin: 10px 0; font-size: 13px; }
    .chat-msg { padding: 8px 10px; border-radius: 10px; background: rgba(255,255,255,0.04); }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="top">
      <div>
        <h1 style="margin:0; font-size:24px;">🆘 VaultGrid SOS — Vzdálená Pomoc jedním odkazem</h1>
        <div style="color:#94a3b8; font-size:13px; margin-top:4px;">Pošli odkaz rodičům nebo klientovi — bez registrace jim uvidíš obrazovku nebo převezmeš myš.</div>
      </div>
      <div style="display:flex; gap:8px;">
        <button class="btn btn-primary" onclick="createSos()">➕ Nová SOS relace</button>
        <a class="btn" href="/">← Dashboard</a>
      </div>
    </div>

    <div class="card" id="invite-card" style="display:none; border-color:rgba(56,189,248,0.45);">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;">
        <div>
          <span class="pill" id="sos-status-pill">ČEKÁ NA PŘIPOJENÍ KLIENTA</span>
          <div style="font-size:15px; font-weight:700; margin-top:8px;">Pošli tento odkaz člověku, kterému pomáháš:</div>
          <div style="display:flex; gap:8px; margin-top:8px; flex-wrap:wrap; align-items:center;">
            <input class="input mono" id="sos-link" readonly style="width:360px; max-width:100%;">
            <button class="btn btn-sm btn-primary" onclick="copySos()">📋 Kopírovat odkaz</button>
            <a class="btn btn-sm" id="sos-wa" target="_blank">💬 WhatsApp</a>
          </div>
        </div>
        <button class="btn btn-danger btn-sm" onclick="closeSos()">🛑 Ukončit SOS relaci</button>
      </div>
    </div>

    <div class="sos-grid" id="sos-workspace" style="display:none;">
      <div class="card" style="margin:0;">
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:10px;">
          <strong id="sos-mode-lbl">🖥️ Živá obrazovka klienta</strong>
          <div style="display:flex; gap:8px; align-items:center;">
            <label style="font-size:12.5px; cursor:pointer;">
              <input type="radio" name="clickmode" value="control" checked> 🖱️ Ovládat myš (Mini-Klient)
            </label>
            <label style="font-size:12.5px; cursor:pointer;">
              <input type="radio" name="clickmode" value="laser"> 🔴 Laserové ukazovátko (Prohlížeč)
            </label>
          </div>
        </div>

        <div class="screen-stage">
          <img id="sos-img" class="screen-img" onclick="onImgClick(event, 'left')" oncontextmenu="event.preventDefault(); onImgClick(event, 'right');">
          <span id="sos-wait-hint" style="color:#94a3b8; padding:20px; text-align:center;">Čekám, až druhá strana otevře odkaz a spustí sdílení nebo Mini-Klienta...</span>
        </div>

        <div style="display:flex; gap:8px; margin-top:10px; flex-wrap:wrap;">
          <input class="input" id="sos-key-txt" placeholder="Napsat text na vzdáleném PC..." style="flex:1;" onkeydown="if(event.key==='Enter') sendSosText()">
          <button class="btn btn-sm btn-primary" onclick="sendSosText()">Odeslat text</button>
          <button class="btn btn-sm" onclick="sendSosCombo('enter')">Enter</button>
          <button class="btn btn-sm" onclick="sendSosCombo('backspace')">Backspace</button>
          <button class="btn btn-sm" onclick="sendSosCombo('win')">Win</button>
          <button class="btn btn-sm" onclick="sendSosCombo('ctrl+c')">Ctrl+C</button>
          <button class="btn btn-sm" onclick="sendSosCombo('ctrl+v')">Ctrl+V</button>
        </div>
      </div>

      <aside class="card chat-box" style="margin:0;">
        <strong>💬 SOS Chat s uživatelem</strong>
        <div class="chat-log" id="sos-chat"></div>
        <form onsubmit="sendChat(event)" style="display:flex; gap:6px;">
          <input class="input" id="chat-inp" placeholder="Napsat zprávu..." required>
          <button class="btn btn-sm btn-primary" type="submit">Poslat</button>
        </form>
      </aside>
    </div>
  </div>

  <script>
    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    let activeCode = '', pollTimer = null;

    async function loadActive() {
      const r = await fetch('/api/sos/my-sessions');
      if (!r.ok) { location.href = '/'; return; }
      const d = await r.json();
      if (d.sessions && d.sessions.length) {
        activateUi(d.sessions[0].code);
      }
    }

    async function createSos() {
      const r = await fetch('/api/sos/create', { method: 'POST' });
      const d = await r.json();
      if (!r.ok) { alert(d.detail || 'Chyba'); return; }
      activateUi(d.code);
    }

    function activateUi(code) {
      activeCode = code;
      const url = location.origin + '/help/' + code;
      document.getElementById('invite-card').style.display = 'block';
      document.getElementById('sos-workspace').style.display = 'grid';
      document.getElementById('sos-link').value = url;
      document.getElementById('sos-wa').href = 'https://wa.me/?text=' + encodeURIComponent('Ahoj, otevři tento bezpečný odkaz pro vzdálenou pomoc na počítači: ' + url);
      if (pollTimer) clearInterval(pollTimer);
      pollTimer = setInterval(pollSession, 450);
      pollSession();
    }

    function copySos() {
      const inp = document.getElementById('sos-link');
      inp.select();
      navigator.clipboard.writeText(inp.value);
      alert('Odkaz zkopírován! Pošli ho druhé osobě.');
    }

    async function pollSession() {
      if (!activeCode) return;
      try {
        const r = await fetch('/api/sos/helper-poll/' + encodeURIComponent(activeCode));
        if (!r.ok) return;
        const d = await r.json();
        const st = document.getElementById('sos-status-pill');
        if (d.client_mode === 'agent') {
          st.textContent = '🟢 PŘIPOJENO (PLNÉ OVLÁDÁNÍ MYŠÍ: ' + (d.pc_name || 'Windows') + ')';
          st.className = 'pill pill-ok';
        } else if (d.client_mode === 'browser') {
          st.textContent = '🟡 PŘIPOJENO (POUZE OBRAZOVKA Z PROHLÍŽEČE)';
          st.className = 'pill pill-ok';
        } else {
          st.textContent = '⚪ ČEKÁ NA PŘIPOJENÍ KLIENTA';
          st.className = 'pill';
        }
        if (d.frame_b64) {
          const img = document.getElementById('sos-img');
          img.src = 'data:image/jpeg;base64,' + d.frame_b64;
          img.style.display = 'block';
          document.getElementById('sos-wait-hint').style.display = 'none';
        }
        document.getElementById('sos-chat').innerHTML = (d.messages || []).map(m =>
          `<div class="chat-msg"><strong>${esc(m.sender)}:</strong> ${esc(m.text)}</div>`
        ).join('');
      } catch (e) {}
    }

    async function onImgClick(ev, btn) {
      if (!activeCode) return;
      const img = ev.target;
      const rect = img.getBoundingClientRect();
      const xp = Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width));
      const yp = Math.max(0, Math.min(1, (ev.clientY - rect.top) / rect.height));
      const mode = document.querySelector('input[name="clickmode"]:checked').value;
      if (mode === 'laser') {
        await fetch('/api/sos/laser/' + encodeURIComponent(activeCode), {
          method: 'POST', headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({ x_pct: xp, y_pct: yp })
        });
      } else {
        await fetch('/api/sos/command/' + encodeURIComponent(activeCode), {
          method: 'POST', headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({ cmd: 'mouse_click', x_pct: xp, y_pct: yp, button: btn })
        });
      }
    }

    async function sendSosText() {
      const inp = document.getElementById('sos-key-txt');
      const txt = inp.value;
      if (!activeCode || !txt) return;
      inp.value = '';
      await fetch('/api/sos/command/' + encodeURIComponent(activeCode), {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ cmd: 'key_text', text: txt })
      });
    }

    async function sendSosCombo(combo) {
      if (!activeCode) return;
      await fetch('/api/sos/command/' + encodeURIComponent(activeCode), {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ cmd: 'key_combo', combo })
      });
    }

    async function sendChat(e) {
      e.preventDefault();
      const inp = document.getElementById('chat-inp');
      const txt = inp.value.trim();
      if (!activeCode || !txt) return;
      inp.value = '';
      await fetch('/api/sos/chat/' + encodeURIComponent(activeCode), {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ sender: 'Podpora', text: txt })
      });
      pollSession();
    }

    async function closeSos() {
      if (!activeCode) return;
      await fetch('/api/sos/close/' + encodeURIComponent(activeCode), { method: 'POST' });
      clearInterval(pollTimer);
      activeCode = '';
      document.getElementById('invite-card').style.display = 'none';
      document.getElementById('sos-workspace').style.display = 'none';
    }

    loadActive();
  </script>
</body>
</html>
"""

SOS_GUEST_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Vzdálená pomoc — VaultGrid SOS</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800;900&display=swap" rel="stylesheet">
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; font-family: 'Inter', sans-serif; background: #040711; color: #f8fafc; padding: 26px 18px 80px; }
    .wrap { max-width: 820px; margin: 0 auto; }
    .card { background: rgba(13,19,34,0.92); border: 1px solid rgba(255,255,255,0.12); border-radius: 20px; padding: 26px; margin-bottom: 18px; }
    .btn { display: inline-flex; align-items: center; justify-content: center; gap: 8px; padding: 13px 20px; border-radius: 12px; border: 1px solid rgba(255,255,255,0.14); background: rgba(255,255,255,0.06); color: #fff; font-weight: 700; font-size: 14.5px; cursor: pointer; text-decoration: none; font-family: inherit; width: 100%; }
    .btn-primary { background: linear-gradient(135deg, #38bdf8, #6366f1); border: none; }
    .btn-ok { background: linear-gradient(135deg, #10b981, #059669); border: none; }
    .pill { display: inline-block; padding: 4px 10px; border-radius: 99px; font-size: 11.5px; font-weight: 700; background: rgba(56,189,248,0.15); color: #38bdf8; }
    .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
    @media (max-width: 720px) { .grid-2 { grid-template-columns: 1fr; } }
    .input { width: 100%; padding: 11px 13px; border-radius: 10px; background: #040711; border: 1px solid rgba(255,255,255,0.16); color: #fff; font-size: 14px; outline: none; font-family: inherit; }
    .preview-wrap { position: relative; display: none; margin-top: 14px; border-radius: 14px; overflow: hidden; border: 1px solid rgba(255,255,255,0.14); }
    #laser-dot { position: absolute; width: 30px; height: 30px; border-radius: 50%; border: 4px solid #ef4444; background: rgba(239,68,68,0.35); transform: translate(-50%, -50%); pointer-events: none; display: none; box-shadow: 0 0 20px #ef4444; }
  </style>
</head>
<body>
  <div class="wrap">
    <div style="text-align:center; margin-bottom:24px;">
      <span class="pill">BEZPEČNÁ VZDÁLENÁ POMOC • KÓD __CODE__</span>
      <h1 style="margin:10px 0 6px; font-size:28px;">🆘 Pomoc od @__HOST__</h1>
      <p style="color:#94a3b8; margin:0;">Vyber si jeden ze 2 bezpečných způsobů, jak ukázat svou obrazovku. Relaci můžeš kdykoli jedním klikem ukončit.</p>
    </div>

    <div class="grid-2">
      <div class="card" style="border-color:rgba(56,189,248,0.4);">
        <span class="pill">DOPORUČENO PRO UKÁZÁNÍ PROBLÉMU</span>
        <h2 style="margin:10px 0 6px; font-size:18px;">📺 1. Jen ukázat obrazovku</h2>
        <p style="font-size:13.5px; color:#94a3b8;">Nic nestahuješ. Pomocník uvidí tvou obrazovku a může ti červeným laserem ukazovat, kam máš kliknout.</p>
        <button class="btn btn-primary" id="btn-share-scr" onclick="startBrowserShare()">▶️ Sdílet obrazovku teď</button>
      </div>

      <div class="card" style="border-color:rgba(16,185,129,0.4);">
        <span class="pill" style="background:rgba(16,185,129,0.16); color:#34d399;">PLNÉ OVLÁDÁNÍ MYŠÍ (WINDOWS 10/11)</span>
        <h2 style="margin:10px 0 6px; font-size:18px;">🖱️ 2. Povolit ovládání myší</h2>
        <p style="font-size:13.5px; color:#94a3b8;">Stáhne malý dočasný spouštěč (4 KB, bez instalace). Otevři stažený soubor a pomocník za tebe vše nakliká.</p>
        <a class="btn btn-ok" href="/api/sos/client/__CODE__.cmd" download="VaultGrid-SOS-__CODE__.cmd">⬇️ Stáhnout & Spustit SOS</a>
      </div>
    </div>

    <div class="preview-wrap" id="preview-wrap">
      <video id="local-vid" autoplay muted playsinline style="width:100%; display:block;"></video>
      <div id="laser-dot"></div>
    </div>

    <div class="card">
      <h3 style="margin:0 0 10px;">💬 Chat s pomocníkem (@__HOST__)</h3>
      <div id="g-chat" style="max-height:200px; overflow-y:auto; margin-bottom:10px; font-size:13.5px;"></div>
      <form onsubmit="sendGuestChat(event)" style="display:flex; gap:8px;">
        <input class="input" id="g-inp" placeholder="Napsat zprávu..." required>
        <button class="btn btn-primary" type="submit" style="width:auto;">Poslat</button>
      </form>
    </div>
  </div>

  <script>
    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    const CODE = __CODE_JSON__;
    let shareStream = null, capTimer = null;

    async function startBrowserShare() {
      try {
        shareStream = await navigator.mediaDevices.getDisplayMedia({ video: true, audio: false });
        const vid = document.getElementById('local-vid');
        vid.srcObject = shareStream;
        document.getElementById('preview-wrap').style.display = 'block';
        document.getElementById('btn-share-scr').textContent = '🟢 Obrazovka se sdílí';

        const canvas = document.createElement('canvas');
        const ctx = canvas.getContext('2d');
        capTimer = setInterval(async () => {
          if (!vid.videoWidth) return;
          const scale = Math.min(1, 1280 / vid.videoWidth);
          canvas.width = Math.round(vid.videoWidth * scale);
          canvas.height = Math.round(vid.videoHeight * scale);
          ctx.drawImage(vid, 0, 0, canvas.width, canvas.height);
          const b64 = canvas.toDataURL('image/jpeg', 0.55).split(',')[1];
          await fetch('/api/sos/browser-frame/' + CODE, {
            method: 'POST', headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ b64 })
          }).catch(() => {});
        }, 650);

        shareStream.getVideoTracks()[0].onended = () => {
          clearInterval(capTimer);
          document.getElementById('btn-share-scr').textContent = '▶️ Sdílet obrazovku teď';
        };
      } catch (e) {
        alert('Sdílení obrazovky bylo zrušeno nebo není podporováno.');
      }
    }

    async function pollGuest() {
      try {
        const r = await fetch('/api/sos/guest-poll/' + CODE);
        if (!r.ok) {
          document.body.innerHTML = '<div style="text-align:center;padding:60px;font-family:sans-serif;"><h2>Relace byla ukončena.</h2><p>Vzdálená pomoc byla bezpečně odpojena.</p></div>';
          return;
        }
        const d = await r.json();
        document.getElementById('g-chat').innerHTML = (d.messages || []).map(m =>
          `<div style="padding:6px 0; border-bottom:1px solid rgba(255,255,255,0.06);"><strong>${esc(m.sender)}:</strong> ${esc(m.text)}</div>`
        ).join('');
        const dot = document.getElementById('laser-dot');
        if (d.laser && d.laser.active) {
          dot.style.left = (d.laser.x_pct * 100) + '%';
          dot.style.top = (d.laser.y_pct * 100) + '%';
          dot.style.display = 'block';
        } else {
          dot.style.display = 'none';
        }
      } catch (e) {}
    }

    async function sendGuestChat(e) {
      e.preventDefault();
      const inp = document.getElementById('g-inp');
      const txt = inp.value.trim();
      if (!txt) return;
      inp.value = '';
      await fetch('/api/sos/chat/' + CODE, {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ sender: 'Uživatel', text: txt })
      });
      pollGuest();
    }

    setInterval(pollGuest, 1000);
    pollGuest();
  </script>
</body>
</html>
"""

SOS_POWERSHELL_TEMPLATE = r"""
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
Add-Type -AssemblyName System.Windows.Forms, System.Drawing

$codeDef = @"
using System;
using System.Runtime.InteropServices;
public class VGSosWin32 {
    [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
    [DllImport("user32.dll")] public static extern int GetSystemMetrics(int nIndex);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int X, int Y);
    [DllImport("user32.dll")] public static extern void mouse_event(uint dwFlags, uint dx, uint dy, uint dwData, int dwExtraInfo);
    [DllImport("user32.dll")] public static extern void keybd_event(byte bVk, byte bScan, uint dwFlags, int dwExtraInfo);
}
"@
Add-Type -TypeDefinition $codeDef -ErrorAction SilentlyContinue
try { [VGSosWin32]::SetProcessDPIAware() | Out-Null } catch {}

$endpoint = "__ENDPOINT__"
$codec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq "image/jpeg" } | Select-Object -First 1
$ep = New-Object System.Drawing.Imaging.EncoderParameters(1)
$ep.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality, [long]52)

Write-Host "VaultGrid SOS Podpora aktivni! Pro ukonceni zavrete toto okno." -ForegroundColor Cyan

while ($true) {
    try {
        $sw = [VGSosWin32]::GetSystemMetrics(0)
        $sh = [VGSosWin32]::GetSystemMetrics(1)
        if ($sw -le 0) { $sw = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds.Width }
        if ($sh -le 0) { $sh = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds.Height }

        $bmp = New-Object System.Drawing.Bitmap($sw, $sh)
        $g = [System.Drawing.Graphics]::FromImage($bmp)
        $g.CopyFromScreen(0, 0, 0, 0, $bmp.Size)
        $g.Dispose()

        $sendBmp = $bmp
        if ($sw -gt 1280) {
            $nh = [int]($sh * (1280.0 / $sw))
            $sendBmp = New-Object System.Drawing.Bitmap(1280, $nh)
            $g2 = [System.Drawing.Graphics]::FromImage($sendBmp)
            $g2.DrawImage($bmp, 0, 0, 1280, $nh)
            $g2.Dispose()
            $bmp.Dispose()
        }

        $ms = New-Object System.IO.MemoryStream
        $sendBmp.Save($ms, $codec, $ep)
        $sendBmp.Dispose()
        $b64 = [Convert]::ToBase64String($ms.ToArray())
        $ms.Dispose()

        $body = @{ b64 = $b64; pc_name = $env:COMPUTERNAME } | ConvertTo-Json -Compress
        $resp = Invoke-RestMethod -Uri $endpoint -Method Post -ContentType "application/json" -Body $body -TimeoutSec 10
        if (-not $resp.active) { break }

        foreach ($c in $resp.commands) {
            if ($c.cmd -eq "mouse_click") {
                $px = [int]($c.x_pct * $sw)
                $py = [int]($c.y_pct * $sh)
                [VGSosWin32]::SetCursorPos($px, $py) | Out-Null
                if ($c.button -eq "right") {
                    [VGSosWin32]::mouse_event(0x0008, 0, 0, 0, 0)
                    [VGSosWin32]::mouse_event(0x0010, 0, 0, 0, 0)
                } else {
                    [VGSosWin32]::mouse_event(0x0002, 0, 0, 0, 0)
                    [VGSosWin32]::mouse_event(0x0004, 0, 0, 0, 0)
                }
            } elseif ($c.cmd -eq "key_text" -and $c.text) {
                [System.Windows.Forms.SendKeys]::SendWait($c.text)
            } elseif ($c.cmd -eq "key_combo") {
                $k = [string]$c.combo
                if ($k -eq "enter") { [System.Windows.Forms.SendKeys]::SendWait("{ENTER}") }
                elseif ($k -eq "backspace") { [System.Windows.Forms.SendKeys]::SendWait("{BACKSPACE}") }
                elseif ($k -eq "ctrl+c") { [System.Windows.Forms.SendKeys]::SendWait("^c") }
                elseif ($k -eq "ctrl+v") { [System.Windows.Forms.SendKeys]::SendWait("^v") }
                elseif ($k -eq "win") {
                    [VGSosWin32]::keybd_event(0x5B, 0, 0, 0)
                    [VGSosWin32]::keybd_event(0x5B, 0, 2, 0)
                }
            }
        }
    } catch {
        Start-Sleep -Milliseconds 700
    }
    Start-Sleep -Milliseconds 240
}
"""


def register_sos_support(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]

    def _cleanup_expired() -> None:
        now = time.time()
        for k in list(SOS_SESSIONS.keys()):
            if now - SOS_SESSIONS[k]["created_ts"] > 7200:
                SOS_SESSIONS.pop(k, None)

    @router.get("/sos", response_class=HTMLResponse)
    def sos_helper_page(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(SOS_HELPER_HTML)

    @router.get("/help/{code}", response_class=HTMLResponse)
    def sos_guest_page(code: str):
        clean = re.sub(r"[^0-9]", "", code)
        sess = SOS_SESSIONS.get(clean)
        if not sess:
            return HTMLResponse("<h2 style='font-family:sans-serif;text-align:center;padding:60px;'>Tento SOS odkaz vypršel nebo neexistuje.</h2>", status_code=404)
        page = (
            SOS_GUEST_HTML
            .replace("__CODE__", html.escape(clean))
            .replace("__CODE_JSON__", json.dumps(clean))
            .replace("__HOST__", html.escape(sess["host"]))
        )
        return HTMLResponse(page)

    @router.get("/api/sos/my-sessions")
    def sos_my_sessions(request: Request):
        _cleanup_expired()
        u = require_user(request)
        mine = [
            {"code": k, "created_at": v["created_at"]}
            for k, v in SOS_SESSIONS.items()
            if v["host"].lower() == u["username"].lower()
        ]
        return {"ok": True, "sessions": mine}

    @router.post("/api/sos/create")
    def sos_create(request: Request):
        _cleanup_expired()
        u = require_user(request)
        code = f"{secrets.randbelow(900000) + 100000}"
        SOS_SESSIONS[code] = {
            "code": code,
            "host": u["username"],
            "created_ts": time.time(),
            "created_at": now_iso(),
            "client_mode": "",
            "pc_name": "",
            "frame_b64": "",
            "commands": [],
            "messages": [{"sender": "System", "text": f"SOS relace {code} připravena.", "at": now_iso()}],
            "laser": {"active": False, "x_pct": 0.5, "y_pct": 0.5, "ts": 0.0},
        }
        add_audit(u["username"], "SOS_CREATE", "INFO", f"Vytvořena SOS podpora {code}")
        return {"ok": True, "code": code}

    @router.post("/api/sos/close/{code}")
    def sos_close(code: str, request: Request):
        u = require_user(request)
        clean = re.sub(r"[^0-9]", "", code)
        sess = SOS_SESSIONS.get(clean)
        if sess and (sess["host"].lower() == u["username"].lower() or u.get("role") in ("admin", "superadmin")):
            SOS_SESSIONS.pop(clean, None)
        return {"ok": True}

    @router.get("/api/sos/helper-poll/{code}")
    def sos_helper_poll(code: str, request: Request):
        u = require_user(request)
        clean = re.sub(r"[^0-9]", "", code)
        sess = SOS_SESSIONS.get(clean)
        if not sess:
            raise HTTPException(status_code=404)
        if sess["host"].lower() != u["username"].lower() and u.get("role") not in ("admin", "superadmin"):
            raise HTTPException(status_code=403)
        return {
            "ok": True,
            "client_mode": sess["client_mode"],
            "pc_name": sess["pc_name"],
            "frame_b64": sess["frame_b64"],
            "messages": sess["messages"][-30:],
        }

    @router.post("/api/sos/command/{code}")
    async def sos_add_command(code: str, request: Request):
        u = require_user(request)
        clean = re.sub(r"[^0-9]", "", code)
        sess = SOS_SESSIONS.get(clean)
        if not sess:
            raise HTTPException(status_code=404)
        if sess["host"].lower() != u["username"].lower() and u.get("role") not in ("admin", "superadmin"):
            raise HTTPException(status_code=403)
        cmd = await request.json()
        sess["commands"].append(cmd)
        sess["commands"] = sess["commands"][-20:]
        return {"ok": True}

    @router.post("/api/sos/laser/{code}")
    async def sos_laser(code: str, request: Request):
        u = require_user(request)
        clean = re.sub(r"[^0-9]", "", code)
        sess = SOS_SESSIONS.get(clean)
        if not sess:
            raise HTTPException(status_code=404)
        if sess["host"].lower() != u["username"].lower() and u.get("role") not in ("admin", "superadmin"):
            raise HTTPException(status_code=403)
        body = await request.json()
        sess["laser"] = {
            "active": True,
            "x_pct": float(body.get("x_pct") or 0.5),
            "y_pct": float(body.get("y_pct") or 0.5),
            "ts": time.time(),
        }
        return {"ok": True}

    @router.post("/api/sos/chat/{code}")
    async def sos_chat(code: str, request: Request):
        clean = re.sub(r"[^0-9]", "", code)
        sess = SOS_SESSIONS.get(clean)
        if not sess:
            raise HTTPException(status_code=404)
        body = await request.json()
        txt = str(body.get("text") or "").strip()[:300]
        sender = str(body.get("sender") or "Host")[:24]
        if txt:
            sess["messages"].append({"sender": sender, "text": txt, "at": now_iso()})
            sess["messages"] = sess["messages"][-40:]
        return {"ok": True}

    @router.get("/api/sos/guest-poll/{code}")
    def sos_guest_poll(code: str):
        clean = re.sub(r"[^0-9]", "", code)
        sess = SOS_SESSIONS.get(clean)
        if not sess:
            raise HTTPException(status_code=404)
        laser = dict(sess["laser"])
        if time.time() - laser.get("ts", 0) > 4.0:
            laser["active"] = False
        return {"ok": True, "messages": sess["messages"][-30:], "laser": laser}

    @router.post("/api/sos/browser-frame/{code}")
    async def sos_browser_frame(code: str, request: Request):
        clean = re.sub(r"[^0-9]", "", code)
        sess = SOS_SESSIONS.get(clean)
        if not sess:
            raise HTTPException(status_code=404)
        body = await request.json()
        sess["frame_b64"] = str(body.get("b64") or "")
        sess["client_mode"] = "browser"
        return {"ok": True}

    @router.post("/api/sos/agent/{code}")
    async def sos_agent_sync(code: str, request: Request):
        clean = re.sub(r"[^0-9]", "", code)
        sess = SOS_SESSIONS.get(clean)
        if not sess:
            return {"active": False, "commands": []}
        body = await request.json()
        sess["frame_b64"] = str(body.get("b64") or "")
        sess["client_mode"] = "agent"
        sess["pc_name"] = str(body.get("pc_name") or "Windows PC")[:40]
        cmds = list(sess["commands"])
        sess["commands"].clear()
        return {"active": True, "commands": cmds}

    @router.get("/api/sos/client/{code}.cmd")
    def sos_download_cmd(code: str, request: Request):
        clean = re.sub(r"[^0-9]", "", code)
        if clean not in SOS_SESSIONS:
            raise HTTPException(status_code=404, detail="Neplatný SOS kód")
        base_url = str(request.base_url).rstrip("/")
        ps_code = SOS_POWERSHELL_TEMPLATE.replace("__ENDPOINT__", f"{base_url}/api/sos/agent/{clean}")
        b64_ps = base64.b64encode(ps_code.encode("utf-16-le")).decode("ascii")
        cmd_body = (
            "@echo off\r\n"
            f"title VaultGrid SOS Podpora ({clean})\r\n"
            "echo Spoustim docasnou vzdalenou pomoc VaultGrid SOS...\r\n"
            "echo Pro okamzite odpojeni podpory zavrete toto okno.\r\n"
            f"powershell -NoProfile -ExecutionPolicy Bypass -EncodedCommand {b64_ps}\r\n"
        )
        return Response(
            content=cmd_body.encode("ascii"),
            media_type="application/octet-stream",
            headers={"Content-Disposition": f'attachment; filename="VaultGrid-SOS-{clean}.cmd"'},
        )

    app.include_router(router)
