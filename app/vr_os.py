import re
import json
import html
import urllib.request
import urllib.parse
from typing import Dict, Any, List
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse

VR_OS_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <link rel="manifest" href="/manifest.json">
  <title>__INSTANCE__ — VaultGrid VR OS Ultra</title>
  <script src="https://cdn.jsdelivr.net/npm/three@0.158.0/build/three.min.js"></script>
  <style>
    * { box-sizing: border-box; user-select: none; }
    body { margin: 0; overflow: hidden; background: #02050c; font-family: Inter, system-ui, sans-serif; color: #f8fafc; }
    #hud {
      position: fixed; top: 10px; left: 50%; transform: translateX(-50%); z-index: 100;
      display: flex; gap: 8px; flex-wrap: wrap; justify-content: center;
      background: rgba(8, 13, 26, 0.82); backdrop-filter: blur(16px);
      border: 1px solid rgba(56, 189, 248, 0.4); border-radius: 14px; padding: 7px 12px;
      transition: opacity 0.3s;
    }
    .hbtn {
      padding: 6px 11px; border-radius: 8px; border: 1px solid rgba(255,255,255,0.14);
      background: rgba(255,255,255,0.08); color: #f8fafc; font-size: 12px; font-weight: 700;
      cursor: pointer; text-decoration: none;
    }
    .hbtn.on { background: #38bdf8; color: #040711; border-color: #38bdf8; }
    #vr-divider {
      display: none; position: fixed; top: 0; bottom: 0; left: 50%; width: 2px;
      background: rgba(56, 189, 248, 0.5); z-index: 50; pointer-events: none;
    }
    #gamepad-toast {
      position: fixed; bottom: 16px; left: 50%; transform: translateX(-50%); z-index: 100;
      padding: 8px 16px; border-radius: 99px; background: rgba(15, 23, 42, 0.88);
      border: 1px solid rgba(56, 189, 248, 0.5); font-size: 12px; font-weight: 600;
    }
  </style>
</head>
<body>
  <div id="hud">
    <button class="hbtn" id="btn-stereo" onclick="toggleStereo()">👓 VR Brýle (Split)</button>
    <button class="hbtn" id="btn-gyro" onclick="enableGyro()">🧭 Gyroskop</button>
    <button class="hbtn" id="btn-imax" onclick="toggleImax()">🎬 IMAX Režim (Y)</button>
    <button class="hbtn" onclick="toggleKb()">⌨️ Klávesnice (X)</button>
    <button class="hbtn" onclick="toggleHud()">👁️ Skrýt lištu</button>
    <a class="hbtn" href="/">OMV</a>
  </div>
  <div id="vr-divider"></div>
  <div id="gamepad-toast">🎮 Připojte Xbox ovladač (nebo použijte myš/dotyk) • Levý stick: Kurzor • Pravý stick: Rozhlížení • A: Klik • X: Klávesnice • Y: IMAX</div>
  <video id="vr-video" playsinline crossorigin="anonymous" style="display:none;"></video>

  <script>
    // =========================================================================
    // 1. ZÁKLAD SCÉNY & STEREOSKOPICKÝ KAMEROVÝ RIG
    // =========================================================================
    const scene = new THREE.Scene();
    scene.fog = new THREE.FogExp2(0x030712, 0.018);

    const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    document.body.appendChild(renderer.domElement);

    const cameraRig = new THREE.Group();
    cameraRig.position.set(0, 1.6, 0);
    scene.add(cameraRig);

    const camMono = new THREE.PerspectiveCamera(72, window.innerWidth / window.innerHeight, 0.1, 200);
    const camL = new THREE.PerspectiveCamera(78, (window.innerWidth / 2) / window.innerHeight, 0.1, 200);
    const camR = new THREE.PerspectiveCamera(78, (window.innerWidth / 2) / window.innerHeight, 0.1, 200);
    const IPD = 0.064;
    camL.position.x = -IPD / 2;
    camR.position.x = IPD / 2;
    cameraRig.add(camMono, camL, camR);

    let stereoMode = false;
    let imaxMode = false;
    let kbVisible = false;
    let headYaw = 0, headPitch = 0;
    let gyroEnabled = false, gyroBaseAlpha = null;

    // =========================================================================
    // 2. FUTURISTICKÉ 3D PROSTŘEDÍ (HVĚZDNÁ STANICE + SVĚTELNÁ MŘÍŽKA)
    // =========================================================================
    const starGeo = new THREE.BufferGeometry();
    const starPos = new Float32Array(2400 * 3);
    for (let i = 0; i < 2400; i++) {
      const r = 35 + Math.random() * 80;
      const th = Math.random() * Math.PI * 2;
      const ph = Math.acos(2 * Math.random() - 1);
      starPos[i*3] = r * Math.sin(ph) * Math.cos(th);
      starPos[i*3+1] = r * Math.cos(ph);
      starPos[i*3+2] = r * Math.sin(ph) * Math.sin(th);
    }
    starGeo.setAttribute('position', new THREE.BufferAttribute(starPos, 3));
    const stars = new THREE.Points(starGeo, new THREE.PointsMaterial({ color: 0x7dd3fc, size: 0.28, transparent: true, opacity: 0.85 }));
    scene.add(stars);

    const gridHelper = new THREE.GridHelper(60, 60, 0x38bdf8, 0x0f172a);
    gridHelper.position.y = -0.2;
    scene.add(gridHelper);

    const ringGeo = new THREE.RingGeometry(4.2, 4.28, 96);
    const ringMat = new THREE.MeshBasicMaterial({ color: 0x38bdf8, side: THREE.DoubleSide, transparent: true, opacity: 0.45 });
    const floorRing = new THREE.Mesh(ringGeo, ringMat);
    floorRing.rotation.x = Math.PI / 2;
    floorRing.position.y = -0.18;
    scene.add(floorRing);

    function makeCurvedGeo(w, h, r) {
      const geo = new THREE.PlaneGeometry(w, h, 32, 1);
      const pos = geo.attributes.position;
      for (let i = 0; i < pos.count; i++) {
        const x = pos.getX(i);
        const a = x / r;
        pos.setX(i, r * Math.sin(a));
        pos.setZ(i, r * (1 - Math.cos(a)));
      }
      geo.computeVertexNormals();
      return geo;
    }

    // =========================================================================
    // 3. INTERAKTIVNÍ 3D PANELY (LEVÝ: MENU/SOUBORY | STŘED: HLAVNÍ | PRAVÝ: PC/AI)
    // =========================================================================
    const interactiveMeshes = [];

    function createCanvasPanel(name, cw, ch, mw, mh, radius, x, y, z, ry) {
      const canvas = document.createElement('canvas');
      canvas.width = cw; canvas.height = ch;
      const ctx = canvas.getContext('2d');
      const tex = new THREE.CanvasTexture(canvas);
      tex.minFilter = THREE.LinearFilter;
      const geo = makeCurvedGeo(mw, mh, radius);
      const mat = new THREE.MeshBasicMaterial({ map: tex, transparent: true });
      const mesh = new THREE.Mesh(geo, mat);
      mesh.position.set(x, y, z);
      mesh.rotation.y = ry;
      mesh.userData = { name, canvas, ctx, tex, buttons: [], cw, ch };
      scene.add(mesh);
      interactiveMeshes.push(mesh);
      return mesh.userData;
    }

    // Tři zakřivené monitory v kokpitu kolem uživatele
    const leftPanel   = createCanvasPanel('left',   1024, 1280, 2.3, 2.7, 5.2, -2.55, 1.7, -3.1, 0.58);
    const centerPanel = createCanvasPanel('center', 1600, 1000, 4.0, 2.5, 5.5,  0.00, 1.75, -3.7, 0.0);
    const rightPanel  = createCanvasPanel('right',  1024, 1280, 2.3, 2.7, 5.2,  2.55, 1.7, -3.1, -0.58);
    const kbPanel     = createCanvasPanel('kb',     1400, 620,  2.7, 1.2, 4.0,  0.00, 0.72, -2.4, 0.0);
    scene.getObjectByProperty('userData', kbPanel).rotation.x = -0.35;
    scene.getObjectByProperty('userData', kbPanel).visible = false;

    // Video IMAX rovina (nahrazuje obsah centerPanel při přehrávání filmu)
    const videoEl = document.getElementById('vr-video');
    const videoTex = new THREE.VideoTexture(videoEl);
    const imaxMesh = new THREE.Mesh(makeCurvedGeo(6.4, 3.6, 6.2), new THREE.MeshBasicMaterial({ map: videoTex }));
    imaxMesh.position.set(0, 2.1, -4.4);
    imaxMesh.visible = false;
    scene.add(imaxMesh);

    // Laserový kurzor
    const cursorDot = new THREE.Mesh(new THREE.SphereGeometry(0.035, 16, 16), new THREE.MeshBasicMaterial({ color: 0x38bdf8 }));
    scene.add(cursorDot);
    let cursorNDC = new THREE.Vector2(0, 0);

    // =========================================================================
    // 4. STAV APLIKACÍ UVNITŘ VR OS
    // =========================================================================
    let BOOT = { files: [], config: {}, fleet_nodes: {}, users: [] };
    let PC_LIST = [];
    let activeApp = 'home'; // home | files | browser | tv | mypc | ai
    let currentBrowserUrl = 'https://cs.wikipedia.org/wiki/Umělá_inteligence';
    let browserData = { title: 'VR Webový Prohlížeč', text: 'Klikněte na adresní řádek nebo použijte 3D klávesnici (tlačítko X) pro zadání libovolné webové adresy nebo vyhledávání.', links: [] };
    let aiAnswer = 'Stiskněte tlačítko X (3D klávesnice) a zeptejte se VaultAI na cokoliv.';
    let activePcId = null;
    let pcScreenImg = new Image();
    let pcLoopBusy = false;
    let pcAutoStream = true;
    let gameControlMode = false;
    let pcScreenReady = false;
    let kbText = '';
    let kbTarget = 'browser'; // browser | ai | pc_text

    function drawBg(p, title) {
      const { ctx, cw, ch } = p;
      p.buttons = [];
      ctx.fillStyle = '#070c18';
      ctx.fillRect(0, 0, cw, ch);
      ctx.strokeStyle = '#38bdf8';
      ctx.lineWidth = 6;
      ctx.strokeRect(4, 4, cw - 8, ch - 8);
      ctx.fillStyle = '#0f172a';
      ctx.fillRect(8, 8, cw - 16, 76);
      ctx.fillStyle = '#38bdf8';
      ctx.font = 'bold 34px Inter, sans-serif';
      ctx.fillText(title, 30, 58);
    }

    function addBtn(p, x, y, w, h, label, bg, fg, onClick) {
      const { ctx } = p;
      ctx.fillStyle = bg;
      ctx.beginPath();
      ctx.roundRect(x, y, w, h, 14);
      ctx.fill();
      ctx.strokeStyle = 'rgba(56,189,248,0.45)';
      ctx.lineWidth = 2;
      ctx.stroke();
      ctx.fillStyle = fg;
      ctx.font = 'bold 24px Inter, sans-serif';
      ctx.fillText(label, x + 20, y + h / 2 + 9);
      p.buttons.push({ x, y, w, h, onClick });
    }

    function drawWrapped(ctx, text, x, y, maxW, lh, maxLines = 18) {
      const words = String(text || '').split(/\s+/);
      let line = '', count = 0;
      for (const w of words) {
        const test = line + w + ' ';
        if (ctx.measureText(test).width > maxW && line) {
          ctx.fillText(line, x, y);
          line = w + ' ';
          y += lh;
          if (++count >= maxLines) break;
        } else line = test;
      }
      if (count < maxLines) ctx.fillText(line, x, y);
    }

    function renderLeftPanel() {
      drawBg(leftPanel, '⚡ VAULTGRID VR DOCK');
      const apps = [
        ['home', '🏠 Přehled OS & Aplikace'],
        ['browser', '🌐 VR Webový Prohlížeč'],
        ['files', '📁 Soubory v Cloudu (VFS)'],
        ['tv', '🍿 VaultFlix IMAX Kino'],
        ['mypc', '🖥️ Moje PC (TeamViewer)'],
        ['ai', '🤖 VaultAI Asistent']
      ];
      let y = 115;
      for (const [id, lbl] of apps) {
        addBtn(leftPanel, 34, y, 956, 86, lbl, activeApp === id ? '#38bdf8' : '#16223b', activeApp === id ? '#040711' : '#f8fafc', () => {
          activeApp = id;
          if (id === 'browser' && !browserData.links.length) loadVrWeb(currentBrowserUrl);
          if (id === 'mypc') refreshPcStatus();
          renderAllPanels();
        });
        y += 102;
      }
      addBtn(leftPanel, 34, 760, 956, 86, stereoMode ? '👓 Režim: VR BRÝLE (ZAP)' : '👓 Přepnout na VR Brýle', '#6366f1', '#fff', toggleStereo);
      addBtn(leftPanel, 34, 864, 956, 86, imaxMode ? '🎬 Ukončit IMAX Kino' : '🎬 IMAX Režim (Y)', '#1e293b', '#38bdf8', toggleImax);
      addBtn(leftPanel, 34, 968, 956, 86, '⌨️ Otevřít 3D Klávesnici (X)', '#10b981', '#040711', toggleKb);
      addBtn(leftPanel, 34, 1080, 956, 86, '🔄 Obnovit data systému', '#1e293b', '#94a3b8', loadSystemData);
      leftPanel.tex.needsUpdate = true;
    }

    function renderCenterPanel() {
      const { ctx } = centerPanel;
      if (activeApp === 'home') {
        drawBg(centerPanel, '✨ VAULTGRID SPATIAL OS ULTRA (2027)');
        ctx.fillStyle = '#f8fafc';
        ctx.font = 'bold 42px Inter, sans-serif';
        ctx.fillText(`Vítejte, ${(BOOT.user || {}).display_name || 'Administrátore'}`, 50, 165);
        ctx.fillStyle = '#94a3b8';
        ctx.font = '26px Inter, sans-serif';
        ctx.fillText(`Uzel: ${(BOOT.config || {}).node_id || 'master'} • Soubory: ${(BOOT.files || []).length} • Připojená PC: ${PC_LIST.filter(x=>x.online).length}`, 50, 215);

        addBtn(centerPanel, 50, 280, 720, 150, '🌐 Spustit VR Web Prohlížeč', '#16223b', '#38bdf8', () => { activeApp = 'browser'; loadVrWeb(currentBrowserUrl); renderAllPanels(); });
        addBtn(centerPanel, 820, 280, 720, 150, '🍿 Spustit IMAX Kino', '#16223b', '#f8fafc', () => { activeApp = 'tv'; renderAllPanels(); });
        addBtn(centerPanel, 50, 460, 720, 150, '🖥️ Ovládat domácí PC (TeamViewer)', '#16223b', '#34d399', () => { activeApp = 'mypc'; refreshPcStatus(); renderAllPanels(); });
        addBtn(centerPanel, 820, 460, 720, 150, '📁 Procházet soubory & fotky', '#16223b', '#f8fafc', () => { activeApp = 'files'; renderAllPanels(); });

        ctx.fillStyle = '#38bdf8';
        ctx.font = 'bold 24px Inter, sans-serif';
        ctx.fillText('Ovládání Xbox ovladačem:', 50, 690);
        ctx.fillStyle = '#cbd5e1';
        ctx.font = '22px Inter, sans-serif';
        ctx.fillText('• Levý stick: Pohyb laserového kurzoru  |  Pravý stick / Hlava: Rozhlížení v 3D', 50, 740);
        ctx.fillText('• Tlačítko A: Kliknout / Přehrát      |  X: 3D Klávesnice  |  Y: IMAX Kino', 50, 785);
      } else if (activeApp === 'browser') {
        drawBg(centerPanel, '🌐 VR WEBOVÝ PROHLÍŽEČ');
        addBtn(centerPanel, 30, 105, 1180, 64, '🔗 ' + currentBrowserUrl.slice(0, 65), '#0f172a', '#38bdf8', () => { kbTarget = 'browser'; kbText = ''; if (!kbVisible) toggleKb(); });
        addBtn(centerPanel, 1230, 105, 340, 64, '⌨️ Zadat URL / Hledat', '#38bdf8', '#040711', () => { kbTarget = 'browser'; kbText = ''; if (!kbVisible) toggleKb(); });
        addBtn(centerPanel, 30, 185, 290, 56, 'Google / Hledat', '#1e293b', '#fff', () => loadVrWeb('https://cs.wikipedia.org/wiki/Hlavní_strana'));
        addBtn(centerPanel, 340, 185, 290, 56, 'ČT24 Zprávy', '#1e293b', '#fff', () => loadVrWeb('https://ct24.ceskatelevize.cz'));
        addBtn(centerPanel, 650, 185, 290, 56, 'Hacker News', '#1e293b', '#fff', () => loadVrWeb('https://news.ycombinator.com'));

        ctx.fillStyle = '#f8fafc';
        ctx.font = 'bold 28px Inter, sans-serif';
        ctx.fillText((browserData.title || '').slice(0, 65), 36, 290);
        ctx.fillStyle = '#cbd5e1';
        ctx.font = '22px Inter, sans-serif';
        drawWrapped(ctx, browserData.text || '', 36, 340, 1520, 32, 11);

        let lx = 36, ly = 720;
        (browserData.links || []).slice(0, 6).forEach((lnk, i) => {
          addBtn(centerPanel, lx, ly, 740, 64, '↗ ' + (lnk.text || lnk.url).slice(0, 42), '#16223b', '#7dd3fc', () => loadVrWeb(lnk.url));
          if (i % 2 === 1) { lx = 36; ly += 80; } else { lx = 800; }
        });
      } else if (activeApp === 'files') {
        drawBg(centerPanel, '📁 3D SPRÁVCE SOUBORŮ (CLOUD VFS)');
        const files = (BOOT.files || []).filter(f => !f.trashed && f.type === 'file').slice(0, 12);
        let y = 110;
        files.forEach((f, idx) => {
          const x = (idx % 2 === 0) ? 36 : 810;
          if (idx > 0 && idx % 2 === 0) y += 110;
          const isVid = /\.(mp4|webm|mov|mkv)$/i.test(f.name);
          addBtn(centerPanel, x, y, 750, 92, (isVid ? '🎬 ' : '📄 ') + f.name.slice(0, 38), '#16223b', '#f8fafc', () => {
            if (isVid) playVrMovie('/api/files/raw/' + encodeURIComponent(f.id));
            else window.open('/api/files/raw/' + encodeURIComponent(f.id), '_blank');
          });
        });
      } else if (activeApp === 'tv') {
        drawBg(centerPanel, '🍿 VAULTFLIX IMAX KINO');
        const vids = (BOOT.files || []).filter(f => !f.trashed && /\.(mp4|webm|mov|mkv)$/i.test(f.name));
        if (!vids.length) {
          ctx.fillStyle = '#94a3b8'; ctx.font = '28px Inter, sans-serif';
          ctx.fillText('V cloudu zatím není žádné video (.mp4 / .webm).', 50, 200);
        } else {
          vids.slice(0, 8).forEach((v, idx) => {
            addBtn(centerPanel, 40, 115 + idx * 102, 1520, 88, '▶ Přehrát v 100" IMAX: ' + v.name, '#16223b', '#38bdf8', () => playVrMovie('/api/files/raw/' + encodeURIComponent(v.id)));
          });
        }
      } else if (activeApp === 'mypc') {
        drawBg(centerPanel, '🖥️ MOJE PC — TEAMVIEWER V 3D');
        if (!activePcId && PC_LIST.length) {
          const onl = PC_LIST.find(p => p.online);
          if (onl) activePcId = onl.agent_id;
        }
        if (pcScreenReady) {
          ctx.drawImage(pcScreenImg, 30, 100, 1540, 800);
          // Kliknutí na obrazovku PC pošle klik na reálné Windows!
          centerPanel.buttons.push({
            x: 30, y: 100, w: 1540, h: 800,
            onClick: (cx, cy) => {
              const xp = (cx - 30) / 1540, yp = (cy - 100) / 800;
              fetch('/api/pc/input', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activePcId, cmd: 'mouse_click', x_pct: xp, y_pct: yp, button: 'left' }) });
              setTimeout(refreshPcFrame, 250);
            }
          });
          addBtn(centerPanel, 30, 916, 480, 64, '🔄 Obnovit obrazovku PC', '#38bdf8', '#040711', refreshPcFrame);
          addBtn(centerPanel, 530, 916, 480, 64, '⌨️ Psát na PC (Klávesnice)', '#10b981', '#040711', () => { kbTarget = 'pc_text'; kbText = ''; if (!kbVisible) toggleKb(); });
        } else {
          ctx.fillStyle = '#94a3b8'; ctx.font = '26px Inter, sans-serif';
          ctx.fillText(activePcId ? 'Načítám plochu PC...' : 'Žádné PC s VaultGrid-Agent.exe není online.', 50, 200);
          PC_LIST.forEach((p, i) => {
            addBtn(centerPanel, 50, 260 + i * 100, 720, 84, (p.online ? '🟢 ' : '🔴 ') + p.pc_name, '#16223b', '#fff', () => {
              if (p.online) { activePcId = p.agent_id; refreshPcFrame(); }
              else fetch('/api/pc/wake', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: p.agent_id }) });
            });
          });
        }
      } else if (activeApp === 'ai') {
        drawBg(centerPanel, '🤖 VAULTAI PROSTOROVÝ ASISTENT');
        addBtn(centerPanel, 40, 110, 1520, 74, '⌨️ Zeptat se AI (Klávesnice X)', '#38bdf8', '#040711', () => { kbTarget = 'ai'; kbText = ''; if (!kbVisible) toggleKb(); });
        ctx.fillStyle = '#e2e8f0'; ctx.font = '25px Inter, sans-serif';
        drawWrapped(ctx, aiAnswer, 44, 240, 1500, 36, 18);
      }
      centerPanel.tex.needsUpdate = true;
    }

    function renderRightPanel() {
      drawBg(rightPanel, '📊 SYSTÉM, PC & OVLÁDÁNÍ');
      const { ctx } = rightPanel;
      ctx.fillStyle = '#cbd5e1'; ctx.font = '24px Inter, sans-serif';
      const usedMb = ((BOOT.storage_used_bytes || 0) / (1024 * 1024)).toFixed(1);
      ctx.fillText(`Úložiště: ${usedMb} MB`, 34, 140);
      ctx.fillText(`Uživatelů: ${(BOOT.users || []).length}`, 34, 185);
      ctx.fillText(`Gyroskop: ${gyroEnabled ? 'AKTIVNÍ' : 'VYP (Klikni Gyroskop)'}`, 34, 230);

      ctx.fillStyle = '#38bdf8'; ctx.font = 'bold 26px Inter, sans-serif';
      ctx.fillText('Připojená PC (Wake-on-LAN):', 34, 300);
      let y = 330;
      PC_LIST.slice(0, 5).forEach(p => {
        addBtn(rightPanel, 34, y, 956, 86, (p.online ? '🟢 ' : '⚡ Zapnout: ') + p.pc_name, '#16223b', p.online ? '#34d399' : '#fbbf24', () => {
          if (p.online) { activeApp = 'mypc'; activePcId = p.agent_id; refreshPcFrame(); renderAllPanels(); }
          else { fetch('/api/pc/wake', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: p.agent_id }) }); }
        });
        y += 100;
      });
      rightPanel.tex.needsUpdate = true;
    }

    function renderKbPanel() {
      drawBg(kbPanel, '⌨️ 3D VIRTUÁLNÍ KLÁVESNICE (' + kbTarget.toUpperCase() + ')');
      const { ctx } = kbPanel;
      ctx.fillStyle = '#0f172a'; ctx.fillRect(30, 100, 1340, 68);
      ctx.fillStyle = '#38bdf8'; ctx.font = 'bold 30px monospace';
      ctx.fillText(kbText + '_', 48, 144);

      const rows = ['1234567890./:', 'qwertyuiop-_', 'asdfghjkl@?', 'zxcvbnm '];
      rows.forEach((r, ri) => {
        for (let ci = 0; ci < r.length; ci++) {
          const ch = r[ci];
          const w = ch === ' ' ? 220 : 86;
          const x = 30 + ci * 94;
          const y = 190 + ri * 94;
          addBtn(kbPanel, x, y, w, 82, ch === ' ' ? 'MEZERNÍK' : ch.toUpperCase(), '#16223b', '#f8fafc', () => {
            kbText += ch; renderKbPanel();
          });
        }
      });
      addBtn(kbPanel, 1020, 472, 160, 82, '⌫ SMAZAT', '#ef4444', '#fff', () => { kbText = kbText.slice(0, -1); renderKbPanel(); });
      addBtn(kbPanel, 1200, 472, 170, 82, '✅ ODESLAT', '#10b981', '#040711', submitKb);
      kbPanel.tex.needsUpdate = true;
    }

    function renderAllPanels() {
      renderLeftPanel(); renderCenterPanel(); renderRightPanel();
      if (kbVisible) renderKbPanel();
    }

    // =========================================================================
    // 5. AKCE (WEB PROHLÍŽEČ, TEAMVIEWER, IMAX VIDEO, AI)
    // =========================================================================
    async function loadSystemData() {
      const b = await fetch('/api/bootstrap');
      if (b.ok) BOOT = await b.json();
      await refreshPcStatus();
      renderAllPanels();
    }
    async function refreshPcStatus() {
      const r = await fetch('/api/pc/status');
      if (r.ok) PC_LIST = (await r.json()).agents || [];
    }
    async function refreshPcFrame() {
      if (!activePcId) return;
      const r = await fetch('/api/pc/screenshot', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activePcId }) });
      const d = await r.json();
      if (d.ok && d.b64) {
        pcScreenImg.onload = () => { pcScreenReady = true; if (activeApp === 'mypc') renderCenterPanel(); };
        pcScreenImg.src = 'data:image/jpeg;base64,' + d.b64;
      }
    }
    async function loadVrWeb(url) {
      if (!url.startsWith('http')) url = 'https://cs.wikipedia.org/w/index.php?search=' + encodeURIComponent(url);
      currentBrowserUrl = url;
      browserData = { title: 'Načítám...', text: 'Stahuji obsah stránky...', links: [] };
      renderCenterPanel();
      const d = await (await fetch('/api/vr/web-proxy?url=' + encodeURIComponent(url))).json();
      browserData = d;
      renderCenterPanel();
    }
    async function submitKb() {
      const txt = kbText.trim();
      toggleKb();
      if (!txt) return;
      if (kbTarget === 'browser') { activeApp = 'browser'; loadVrWeb(txt); }
      else if (kbTarget === 'ai') {
        activeApp = 'ai'; aiAnswer = 'Přemýšlím...'; renderCenterPanel();
        const d = await (await fetch('/api/ai/query', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ prompt: txt }) })).json();
        aiAnswer = `[${d.provider}]\n\n${d.answer}`;
        renderCenterPanel();
      } else if (kbTarget === 'pc_text' && activePcId) {
        await fetch('/api/pc/input', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activePcId, cmd: 'key_text', text: txt }) });
        setTimeout(refreshPcFrame, 300);
      }
    }
    function playVrMovie(url) {
      videoEl.src = url;
      videoEl.play();
      if (!imaxMode) toggleImax();
    }
    function toggleStereo() {
      stereoMode = !stereoMode;
      document.getElementById('btn-stereo').classList.toggle('on', stereoMode);
      document.getElementById('vr-divider').style.display = stereoMode ? 'block' : 'none';
      if (stereoMode && document.documentElement.requestFullscreen) document.documentElement.requestFullscreen().catch(()=>{});
    }
    function toggleImax() {
      imaxMode = !imaxMode;
      document.getElementById('btn-imax').classList.toggle('on', imaxMode);
      imaxMesh.visible = imaxMode;
      scene.getObjectByProperty('userData', centerPanel).visible = !imaxMode;
      stars.material.opacity = imaxMode ? 0.2 : 0.85;
      if (!imaxMode && !videoEl.paused) videoEl.pause();
    }
    function toggleKb() {
      kbVisible = !kbVisible;
      scene.getObjectByProperty('userData', kbPanel).visible = kbVisible;
      if (kbVisible) renderKbPanel();
    }
    function toggleHud() {
      const h = document.getElementById('hud');
      h.style.opacity = h.style.opacity === '0' ? '1' : '0';
    }
    function enableGyro() {
      if (typeof DeviceOrientationEvent !== 'undefined' && typeof DeviceOrientationEvent.requestPermission === 'function') {
        DeviceOrientationEvent.requestPermission().then(st => { if (st === 'granted') bindGyro(); });
      } else bindGyro();
    }
    function bindGyro() {
      gyroEnabled = true;
      document.getElementById('btn-gyro').classList.add('on');
      window.addEventListener('deviceorientation', (e) => {
        if (e.alpha === null) return;
        if (gyroBaseAlpha === null) gyroBaseAlpha = e.alpha;
        const yaw = THREE.MathUtils.degToRad(e.alpha - gyroBaseAlpha);
        const pitch = THREE.MathUtils.degToRad((e.beta || 90) - 90);
        headYaw = yaw;
        headPitch = Math.max(-1.1, Math.min(1.1, pitch));
      });
    }

    // =========================================================================
    // 6. RAYCASTER + XBOX GAMEPAD + MYŠ
    // =========================================================================
    const raycaster = new THREE.Raycaster();
    function triggerCursorClick() {
      if (imaxMode) { if (videoEl.paused) videoEl.play(); else videoEl.pause(); return; }
      raycaster.setFromCamera(cursorNDC, camMono);
      const visMeshes = interactiveMeshes.filter(m => m.visible);
      const hits = raycaster.intersectObjects(visMeshes);
      if (hits.length) {
        const hit = hits[0], uv = hit.uv, p = hit.object.userData;
        const cx = uv.x * p.cw, cy = (1 - uv.y) * p.ch;
        for (const b of p.buttons) {
          if (cx >= b.x && cx <= b.x + b.w && cy >= b.y && cy <= b.y + b.h) {
            b.onClick(cx, cy);
            break;
          }
        }
      }
    }

    renderer.domElement.addEventListener('mousemove', (e) => {
      cursorNDC.x = (e.clientX / window.innerWidth) * 2 - 1;
      cursorNDC.y = -(e.clientY / window.innerHeight) * 2 + 1;
    });
    renderer.domElement.addEventListener('click', triggerCursorClick);

    window.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowLeft') headYaw += 0.08;
      if (e.key === 'ArrowRight') headYaw -= 0.08;
      if (e.key === 'ArrowUp') headPitch = Math.min(1.0, headPitch + 0.06);
      if (e.key === 'ArrowDown') headPitch = Math.max(-1.0, headPitch - 0.06);
      if (e.key.toLowerCase() === 'x') toggleKb();
      if (e.key.toLowerCase() === 'y') toggleImax();
    });

    let prevBtn = {};
    function pollXbox() {
      const gps = navigator.getGamepads ? navigator.getGamepads() : [];
      if (!gps || !gps[0]) return;
      const gp = gps[0];
      document.getElementById('gamepad-toast').textContent = '🎮 Xbox Ovladač PŘIPOJEN (Stick: Kurzor/Pohled • A: Klik • X: Klávesnice • Y: IMAX)';
      const lx = Math.abs(gp.axes[0]) > 0.14 ? gp.axes[0] : 0;
      const ly = Math.abs(gp.axes[1]) > 0.14 ? gp.axes[1] : 0;
      const rx = Math.abs(gp.axes[2]) > 0.14 ? gp.axes[2] : 0;
      const ry = Math.abs(gp.axes[3]) > 0.14 ? gp.axes[3] : 0;

      cursorNDC.x = Math.max(-0.95, Math.min(0.95, cursorNDC.x + lx * 0.03));
      cursorNDC.y = Math.max(-0.95, Math.min(0.95, cursorNDC.y - ly * 0.03));
      headYaw -= rx * 0.035;
      headPitch = Math.max(-1.1, Math.min(1.1, headPitch - ry * 0.025));

      const edge = (idx) => gp.buttons[idx] && gp.buttons[idx].pressed && !prevBtn[idx];
      if (edge(0)) triggerCursorClick(); // A
      if (edge(1) && imaxMode) toggleImax(); // B
      if (edge(2)) toggleKb(); // X
      if (edge(3)) toggleImax(); // Y
      if (edge(9)) toggleStereo(); // Start

      gp.buttons.forEach((b, i) => prevBtn[i] = b.pressed);
    }

    function animate() {
      requestAnimationFrame(animate);
      pollXbox();
      cameraRig.rotation.order = 'YXZ';
      cameraRig.rotation.y = headYaw;
      cameraRig.rotation.x = headPitch;

      // Posune 3D laserový bod podle kurzoru
      raycaster.setFromCamera(cursorNDC, camMono);
      const hits = raycaster.intersectObjects(interactiveMeshes.filter(m => m.visible));
      if (hits.length) cursorDot.position.copy(hits[0].point);
      else raycaster.ray.at(3.4, cursorDot.position);

      const w = window.innerWidth, h = window.innerHeight;
      if (stereoMode) {
        renderer.setScissorTest(true);
        renderer.setViewport(0, 0, w / 2, h); renderer.setScissor(0, 0, w / 2, h);
        camL.aspect = (w / 2) / h; camL.updateProjectionMatrix();
        renderer.render(scene, camL);

        renderer.setViewport(w / 2, 0, w / 2, h); renderer.setScissor(w / 2, 0, w / 2, h);
        camR.aspect = (w / 2) / h; camR.updateProjectionMatrix();
        renderer.render(scene, camR);
      } else {
        renderer.setScissorTest(false);
        renderer.setViewport(0, 0, w, h);
        camMono.aspect = w / h; camMono.updateProjectionMatrix();
        renderer.render(scene, camMono);
      }
    }

    window.addEventListener('resize', () => renderer.setSize(window.innerWidth, window.innerHeight));
    loadSystemData();
    animate();
  </script>
</body>
</html>
"""


def register_vr_os(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]

    @router.get("/vr", response_class=HTMLResponse)
    def vr_os_page(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(VR_OS_HTML.replace("__INSTANCE__", html.escape(STATE["config"].get("instance_name", "VaultGrid"))))

    @router.get("/api/vr/web-proxy")
    def vr_web_proxy(url: str, request: Request):
        require_user(request)
        if not (url.startswith("http://") or url.startswith("https://")):
            raise HTTPException(status_code=400)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 VaultGrid-VR/3.2"})
            with urllib.request.urlopen(req, timeout=10) as r:
                raw = r.read().decode("utf-8", errors="ignore")
        except Exception as exc:
            return {"title": "Chyba načtení stránky", "text": str(exc), "links": []}

        title_m = re.search(r"<title[^>]*>(.*?)</title>", raw, re.I | re.S)
        title = html.unescape(title_m.group(1)).strip() if title_m else url

        links: List[Dict[str, str]] = []
        for href, ltxt in re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', raw, re.I | re.S):
            clean_txt = html.unescape(re.sub(r"<[^>]+>", "", ltxt)).strip()
            if len(clean_txt) > 3 and not href.startswith("#") and not href.startswith("javascript"):
                abs_url = urllib.parse.urljoin(url, href)
                if abs_url.startswith("http"):
                    links.append({"text": clean_txt, "url": abs_url})
            if len(links) >= 12:
                break

        cleaned = re.sub(r"<(script|style|noscript)[^>]*>.*?</\1>", " ", raw, flags=re.I | re.S)
        text = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", cleaned))).strip()
        return {"title": title, "text": text[:2800], "links": links}

    app.include_router(router)
