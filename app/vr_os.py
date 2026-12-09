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
  <title>__INSTANCE__ — VaultGrid Horizon VR OS Ultra</title>
  <script src="https://cdn.jsdelivr.net/npm/three@0.158.0/build/three.min.js"></script>
  <style>
    * { box-sizing: border-box; user-select: none; }
    body { margin: 0; overflow: hidden; background: #010308; font-family: Inter, system-ui, sans-serif; color: #f8fafc; }
    #hud {
      position: fixed; top: 10px; left: 50%; transform: translateX(-50%); z-index: 120;
      display: flex; gap: 7px; flex-wrap: wrap; justify-content: center;
      background: rgba(6, 10, 22, 0.86); backdrop-filter: blur(18px);
      border: 1px solid rgba(56, 189, 248, 0.45); border-radius: 14px; padding: 7px 12px;
      transition: opacity 0.25s;
    }
    .hbtn {
      padding: 6px 11px; border-radius: 8px; border: 1px solid rgba(255,255,255,0.14);
      background: rgba(255,255,255,0.08); color: #f8fafc; font-size: 12px; font-weight: 700;
      cursor: pointer; text-decoration: none;
    }
    .hbtn.on { background: #38bdf8; color: #040711; border-color: #38bdf8; }
    #vr-divider { display: none; position: fixed; top: 0; bottom: 0; left: 50%; width: 2px; background: rgba(56,189,248,0.55); z-index: 50; pointer-events: none; }
    #status-bar {
      position: fixed; bottom: 12px; left: 50%; transform: translateX(-50%); z-index: 120;
      padding: 7px 15px; border-radius: 99px; background: rgba(10, 15, 30, 0.88);
      border: 1px solid rgba(56, 189, 248, 0.4); font-size: 12px; font-weight: 600;
      white-space: nowrap;
    }
  </style>
</head>
<body>
  <div id="hud">
    <button class="hbtn" id="btn-webxr" onclick="enterOfficialWebXR()" style="display:none; background:#10b981; color:#040711;">🥽 Oficiální WebXR (Quest)</button>
    <button class="hbtn" id="btn-stereo" onclick="toggleStereo()">👓 VR Brýle (Split)</button>
    <button class="hbtn" id="btn-gyro" onclick="enableGyro()">🧭 Gyroskop</button>
    <button class="hbtn" onclick="recenterHead()">🎯 Vycentrovat</button>
    <button class="hbtn" id="btn-imax" onclick="toggleImax()">🎬 IMAX (Y)</button>
    <button class="hbtn" onclick="toggleKb()">⌨️ Klávesnice (X)</button>
    <a class="hbtn" href="/vr-remote" target="_blank">📱 Mobilní Ovladač</a>
    <button class="hbtn" onclick="toggleHud()">👁️</button>
    <a class="hbtn" href="/">OMV</a>
  </div>
  <div id="vr-divider"></div>
  <div id="status-bar">🎮 Čekám na Xbox ovladač / Mobilní ovladač (/vr-remote) / Pohled (Dwell-Click 1.1s)</div>
  <video id="vr-video" playsinline crossorigin="anonymous" style="display:none;"></video>

  <script>
    // =========================================================================
    // 1. NASTAVENÍ, AKCELERACE & WEBXR / STEREO RIG
    // =========================================================================
    let CFG = __VR_CFG_JSON__;
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x020612);
    scene.fog = new THREE.FogExp2(0x020612, 0.014);

    const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, CFG.pixel_ratio || 1.5));
    renderer.xr.enabled = true;
    document.body.appendChild(renderer.domElement);

    const cameraRig = new THREE.Group();
    cameraRig.position.set(0, 1.65, 0);
    scene.add(cameraRig);

    const camMono = new THREE.PerspectiveCamera(CFG.fov || 78, window.innerWidth / window.innerHeight, 0.1, 250);
    const camL = new THREE.PerspectiveCamera(CFG.fov || 78, (window.innerWidth / 2) / window.innerHeight, 0.1, 250);
    const camR = new THREE.PerspectiveCamera(CFG.fov || 78, (window.innerWidth / 2) / window.innerHeight, 0.1, 250);
    camL.position.x = -(CFG.ipd || 0.064) / 2;
    camR.position.x = (CFG.ipd || 0.064) / 2;
    cameraRig.add(camMono, camL, camR);

    // Zaměřovací křížek + Dwell-Click kruh (přímo upevněný na hlavě pro pohledové ovládání!)
    const reticleRingGeo = new THREE.RingGeometry(0.018, 0.028, 32);
    const reticleMat = new THREE.MeshBasicMaterial({ color: 0x38bdf8, side: THREE.DoubleSide, transparent: true, opacity: 0.9, depthTest: false });
    const headReticle = new THREE.Mesh(reticleRingGeo, reticleMat);
    headReticle.position.set(0, 0, -1.6);
    headReticle.renderOrder = 999;
    cameraRig.add(headReticle);

    // Oficiální WebXR kontrola (Meta Quest / Pico / Vision Pro)
    if (navigator.xr) {
      navigator.xr.isSessionSupported('immersive-vr').then(ok => {
        if (ok) document.getElementById('btn-webxr').style.display = 'inline-flex';
      }).catch(() => {});
    }
    async function enterOfficialWebXR() {
      try {
        const sess = await navigator.xr.requestSession('immersive-vr', { optionalFeatures: ['local-floor', 'bounded-floor', 'hand-tracking'] });
        renderer.xr.setSession(sess);
        stereoMode = false;
        document.getElementById('vr-divider').style.display = 'none';
      } catch (err) { alert('WebXR nelze spustit: ' + err.message); }
    }

    // =========================================================================
    // 2. 5 PROCEDURÁLNÍCH 3D SVĚTŮ (PROSTŘEDÍ)
    // =========================================================================
    const envGroup = new THREE.Group();
    scene.add(envGroup);
    let animEnvFn = () => {};

    function buildEnvironment(envName) {
      while (envGroup.children.length) envGroup.remove(envGroup.children[0]);
      animEnvFn = () => {};

      if (envName === 'oled') {
        scene.background = new THREE.Color(0x000000);
        scene.fog = null;
        return;
      }

      if (envName === 'cinema') {
        scene.background = new THREE.Color(0x040208);
        scene.fog = new THREE.FogExp2(0x040208, 0.025);
        const floor = new THREE.Mesh(new THREE.PlaneGeometry(30, 30), new THREE.MeshBasicMaterial({ color: 0x160a12 }));
        floor.rotation.x = -Math.PI / 2; floor.position.y = -0.3;
        envGroup.add(floor);
        for (let row = 0; row < 4; row++) {
          const rowMesh = new THREE.Mesh(new THREE.BoxGeometry(10, 0.45, 0.7), new THREE.MeshBasicMaterial({ color: 0x3b0712 }));
          rowMesh.position.set(0, -0.1 + row * 0.25, 1.8 + row * 1.3);
          envGroup.add(rowMesh);
        }
        return;
      }

      if (envName === 'cyber') {
        scene.background = new THREE.Color(0x060214);
        scene.fog = new THREE.FogExp2(0x060214, 0.022);
        const grid = new THREE.GridHelper(90, 90, 0xf43f5e, 0x311042);
        grid.position.y = -0.25;
        envGroup.add(grid);
        for (let i = 0; i < 28; i++) {
          const h = 4 + Math.random() * 14;
          const b = new THREE.Mesh(new THREE.BoxGeometry(1.4, h, 1.4), new THREE.MeshBasicMaterial({ color: 0x110726, wireframe: i % 2 === 0 }));
          const ang = (i / 28) * Math.PI * 2;
          const dist = 16 + Math.random() * 12;
          b.position.set(Math.cos(ang) * dist, h / 2 - 0.3, Math.sin(ang) * dist);
          envGroup.add(b);
        }
        return;
      }

      if (envName === 'aurora') {
        scene.background = new THREE.Color(0x021210);
        scene.fog = new THREE.FogExp2(0x021210, 0.015);
        const grid = new THREE.GridHelper(70, 50, 0x10b981, 0x042f2e);
        grid.position.y = -0.25;
        envGroup.add(grid);
        const dome = new THREE.Mesh(new THREE.TorusGeometry(22, 1.4, 16, 80), new THREE.MeshBasicMaterial({ color: 0x34d399, transparent: true, opacity: 0.22 }));
        dome.position.set(0, 14, -18); dome.rotation.x = 0.7;
        envGroup.add(dome);
        animEnvFn = (t) => { dome.rotation.z = Math.sin(t * 0.3) * 0.2; };
        return;
      }

      // Výchozí: Vesmírná stanice (Space)
      scene.background = new THREE.Color(0x020612);
      scene.fog = new THREE.FogExp2(0x020612, 0.012);
      const starGeo = new THREE.BufferGeometry();
      const sp = new Float32Array(2600 * 3);
      for (let i = 0; i < 2600; i++) {
        const r = 35 + Math.random() * 90, th = Math.random() * Math.PI * 2, ph = Math.acos(2 * Math.random() - 1);
        sp[i*3] = r * Math.sin(ph) * Math.cos(th);
        sp[i*3+1] = r * Math.cos(ph);
        sp[i*3+2] = r * Math.sin(ph) * Math.sin(th);
      }
      starGeo.setAttribute('position', new THREE.BufferAttribute(sp, 3));
      const stars = new THREE.Points(starGeo, new THREE.PointsMaterial({ color: 0x7dd3fc, size: 0.28, transparent: true, opacity: 0.88 }));
      envGroup.add(stars);

      const planet = new THREE.Mesh(new THREE.SphereGeometry(8, 32, 32), new THREE.MeshBasicMaterial({ color: 0x1d4ed8, wireframe: true, transparent: true, opacity: 0.24 }));
      planet.position.set(-18, 9, -32);
      envGroup.add(planet);

      const grid = new THREE.GridHelper(60, 60, 0x38bdf8, 0x0f172a);
      grid.position.y = -0.25;
      envGroup.add(grid);
      animEnvFn = (t) => { planet.rotation.y = t * 0.05; stars.rotation.y = t * 0.004; };
    }
    buildEnvironment(CFG.env || 'space');

    // =========================================================================
    // 3. ZAKŘIVENÝ 3D KOKPIT (DOCK + 3 MONITORY + 3D KLÁVESNICE + IMAX)
    // =========================================================================
    const cockpitGroup = new THREE.Group();
    scene.add(cockpitGroup);
    const interactiveMeshes = [];

    function makeCurvedGeo(w, h, r) {
      const geo = new THREE.PlaneGeometry(w, h, 32, 1);
      const pos = geo.attributes.position;
      for (let i = 0; i < pos.count; i++) {
        const x = pos.getX(i), a = x / r;
        pos.setX(i, r * Math.sin(a));
        pos.setZ(i, r * (1 - Math.cos(a)));
      }
      geo.computeVertexNormals();
      return geo;
    }

    function createPanel(name, cw, ch, mw, mh, radius, x, y, z, ry, rx = 0) {
      const canvas = document.createElement('canvas');
      canvas.width = cw; canvas.height = ch;
      const ctx = canvas.getContext('2d');
      const tex = new THREE.CanvasTexture(canvas);
      tex.minFilter = THREE.LinearFilter;
      const mesh = new THREE.Mesh(makeCurvedGeo(mw, mh, radius), new THREE.MeshBasicMaterial({ map: tex, transparent: true }));
      mesh.position.set(x, y, z);
      mesh.rotation.set(rx, ry, 0);
      mesh.userData = { name, canvas, ctx, tex, buttons: [], cw, ch, mesh, basePos: new THREE.Vector3(x, y, z) };
      cockpitGroup.add(mesh);
      interactiveMeshes.push(mesh);
      return mesh.userData;
    }

    const leftPanel   = createPanel('left',   1024, 1280, 2.2, 2.6, 5.2, -2.55, 1.72, -3.0,  0.60);
    const centerPanel = createPanel('center', 1600, 1000, 4.0, 2.5, 5.5,  0.00, 1.82, -3.6,  0.00);
    const rightPanel  = createPanel('right',  1024, 1280, 2.2, 2.6, 5.2,  2.55, 1.72, -3.0, -0.60);
    const dockPanel   = createPanel('dock',   1400, 240,  2.8, 0.48, 4.5, 0.00, 0.34, -2.6,  0.00, -0.45);
    const kbPanel     = createPanel('kb',     1400, 620,  2.7, 1.2,  4.0, 0.00, 0.85, -2.2,  0.00, -0.35);
    kbPanel.mesh.visible = false;

    const videoEl = document.getElementById('vr-video');
    const videoTex = new THREE.VideoTexture(videoEl);
    const imaxMesh = new THREE.Mesh(makeCurvedGeo(7.0, 3.9, 6.5), new THREE.MeshBasicMaterial({ map: videoTex }));
    imaxMesh.position.set(0, 2.2, -4.6);
    imaxMesh.visible = false;
    cockpitGroup.add(imaxMesh);

    const laserDot = new THREE.Mesh(new THREE.SphereGeometry(0.032, 16, 16), new THREE.MeshBasicMaterial({ color: 0x38bdf8 }));
    scene.add(laserDot);
    let stereoMode = !!CFG.stereo;
    let imaxMode = false;
    let kbVisible = false;
    let headYaw = 0, headPitch = 0;
    let gyroEnabled = false, gyroBaseAlpha = null;
    let cursorNDC = new THREE.Vector2(0, 0);

    // =========================================================================
    // 4. STAV APLIKACÍ, HOVER & DWELL-CLICK (KLIKNUTÍ POHLEDEM)
    // =========================================================================
    let BOOT = { files: [], config: {}, fleet_nodes: {}, users: [] };
    let PC_LIST = [];
    let APPS_CATALOG = [];
    let APPS_INSTALLED = [];
    let activeApp = 'home'; // home | browser | files | tv | mypc | ai | store | settings
    let currentBrowserUrl = 'https://cs.wikipedia.org/wiki/Umělá_inteligence';
    let browserData = { title: 'VR Prohlížeč', text: 'Vyberte záložku nebo zadejte URL přes 3D klávesnici (X) či mobilní ovladač (/vr-remote).', links: [] };
    let browserScroll = 0;
    let filesFolderId = null, filesScroll = 0;
    let previewImg = new Image(), previewImgReady = false, previewImgName = '';
    let aiAnswer = 'Stiskněte tlačítko X (3D klávesnice) nebo použijte mobilní ovladač (/vr-remote) a zeptejte se VaultAI.';
    let activePcId = null, pcScreenImg = new Image(), pcScreenReady = false, pcLoopBusy = false, pcAutoStream = true;
    let kbText = '', kbTarget = 'browser';

    let hoveredBtnKey = null, hoverStartTs = 0, dwellCooldownUntil = 0;
    let fpsCounter = 0, currentFps = 60, lastFpsTs = performance.now();

    function applyVisualSettings(newCfg) {
      Object.assign(CFG, newCfg || {});
      if ('ipd' in newCfg) {
        camL.position.x = -(CFG.ipd || 0.064) / 2;
        camR.position.x = (CFG.ipd || 0.064) / 2;
      }
      if ('fov' in newCfg) {
        camMono.fov = CFG.fov; camL.fov = CFG.fov; camR.fov = CFG.fov;
        camMono.updateProjectionMatrix(); camL.updateProjectionMatrix(); camR.updateProjectionMatrix();
      }
      if ('pixel_ratio' in newCfg) {
        renderer.setPixelRatio(Math.min(window.devicePixelRatio, Number(CFG.pixel_ratio) || 1.5));
      }
      if ('dist' in newCfg || 'scale' in newCfg) {
        const dScale = (CFG.dist || 3.6) / 3.6;
        const s = (CFG.scale || 1.0);
        [leftPanel, centerPanel, rightPanel].forEach(p => {
          p.mesh.position.set(p.basePos.x * dScale, p.basePos.y, p.basePos.z * dScale);
          p.mesh.scale.set(s, s, 1);
        });
      }
      if ('env' in newCfg) buildEnvironment(CFG.env);
      if ('stereo' in newCfg && !!CFG.stereo !== stereoMode) toggleStereo(!!CFG.stereo);
      renderAllPanels();
    }

    function drawBg(p, title) {
      const { ctx, cw, ch } = p;
      p.buttons = [];
      ctx.fillStyle = '#060b16';
      ctx.fillRect(0, 0, cw, ch);
      ctx.strokeStyle = 'rgba(56, 189, 248, 0.75)';
      ctx.lineWidth = 5;
      ctx.strokeRect(4, 4, cw - 8, ch - 8);
      ctx.fillStyle = '#0f172a';
      ctx.fillRect(8, 8, cw - 16, 74);
      ctx.fillStyle = '#38bdf8';
      ctx.font = 'bold 32px Inter, sans-serif';
      ctx.fillText(title, 28, 56);
    }

    function addBtn(p, key, x, y, w, h, label, bg, fg, onClick) {
      const { ctx } = p;
      const isHov = hoveredBtnKey === (p.name + ':' + key);
      ctx.fillStyle = isHov ? '#1d4ed8' : bg;
      ctx.beginPath();
      ctx.roundRect(x, y, w, h, 14);
      ctx.fill();
      ctx.strokeStyle = isHov ? '#ffffff' : 'rgba(56,189,248,0.45)';
      ctx.lineWidth = isHov ? 4 : 2;
      ctx.stroke();
      ctx.fillStyle = isHov ? '#ffffff' : fg;
      ctx.font = 'bold 23px Inter, sans-serif';
      ctx.fillText(label, x + 18, y + h / 2 + 8);
      p.buttons.push({ key: p.name + ':' + key, x, y, w, h, onClick });
    }

    function drawWrapped(ctx, text, x, y, maxW, lh, maxLines = 16, skipLines = 0) {
      const words = String(text || '').split(/\s+/);
      let line = '', lines = [];
      for (const w of words) {
        const test = line + w + ' ';
        if (ctx.measureText(test).width > maxW && line) { lines.push(line); line = w + ' '; }
        else line = test;
      }
      if (line) lines.push(line);
      lines.slice(skipLines, skipLines + maxLines).forEach((ln, idx) => {
        ctx.fillText(ln, x, y + idx * lh);
      });
    }

    function renderDockPanel() {
      const { ctx, cw, ch } = dockPanel;
      dockPanel.buttons = [];
      ctx.fillStyle = 'rgba(8, 13, 28, 0.96)';
      ctx.fillRect(0, 0, cw, ch);
      ctx.strokeStyle = 'rgba(56,189,248,0.65)';
      ctx.lineWidth = 4;
      ctx.strokeRect(4, 4, cw - 8, ch - 8);
      const items = [
        ['home', '🏠 Domů'], ['browser', '🌐 Web'], ['files', '📁 Soubory'], ['tv', '🍿 Kino'],
        ['mypc', '🖥️ PC'], ['ai', '🤖 AI'], ['store', '📦 Apps'], ['settings', '⚙️ Nastavení']
      ];
      items.forEach(([id, lbl], i) => {
        addBtn(dockPanel, 'dk_' + id, 22 + i * 170, 34, 158, 172, lbl, activeApp === id ? '#38bdf8' : '#16223b', activeApp === id ? '#040711' : '#f8fafc', () => {
          previewImgReady = false;
          activeApp = id;
          if (id === 'browser' && !browserData.links.length) loadVrWeb(currentBrowserUrl);
          if (id === 'mypc') refreshPcStatus();
          renderAllPanels();
        });
      });
      dockPanel.tex.needsUpdate = true;
    }

    function renderLeftPanel() {
      drawBg(leftPanel, '⚡ OVLÁDÁNÍ & POZADÍ');
      let y = 108;
      addBtn(leftPanel, 'st', 32, y, 960, 84, stereoMode ? '👓 VR Brýle Split: ZAP' : '👓 Přepnout na VR Brýle', stereoMode ? '#10b981' : '#6366f1', '#fff', () => toggleStereo()); y += 98;
      addBtn(leftPanel, 'gy', 32, y, 960, 84, gyroEnabled ? '🧭 Gyroskop: AKTIVNÍ' : '🧭 Zapnout Gyroskop', '#1e293b', '#38bdf8', enableGyro); y += 98;
      addBtn(leftPanel, 'rc', 32, y, 960, 84, '🎯 Vycentrovat pohled (B)', '#1e293b', '#f8fafc', recenterHead); y += 98;
      addBtn(leftPanel, 'im', 32, y, 960, 84, imaxMode ? '🎬 Ukončit IMAX (Y)' : '🎬 Zapnout IMAX Kino (Y)', '#1e293b', '#f8fafc', toggleImax); y += 98;
      addBtn(leftPanel, 'kb', 32, y, 960, 84, '⌨️ 3D Klávesnice (X)', '#10b981', '#040711', toggleKb); y += 116;

      leftPanel.ctx.fillStyle = '#38bdf8'; leftPanel.ctx.font = 'bold 26px Inter, sans-serif';
      leftPanel.ctx.fillText('Rychlé přepnutí 3D prostředí:', 36, y); y += 22;
      const envs = [['space','🛸 Vesmír'],['cyber','🌃 Neon Cyber'],['cinema','🎥 Kinosál'],['aurora','🏔️ Polární záře'],['oled','⚫ OLED Max FPS']];
      envs.forEach(([eid, elbl]) => {
        addBtn(leftPanel, 'env_' + eid, 32, y, 960, 74, elbl, CFG.env === eid ? '#38bdf8' : '#16223b', CFG.env === eid ? '#040711' : '#f8fafc', () => saveVrCfg({ env: eid }));
        y += 84;
      });
      leftPanel.tex.needsUpdate = true;
    }

    function renderCenterPanel() {
      const { ctx } = centerPanel;
      if (previewImgReady) {
        drawBg(centerPanel, '🖼️ PROHLÍŽEČ FOTEK: ' + previewImgName);
        ctx.drawImage(previewImg, 60, 100, 1480, 780);
        addBtn(centerPanel, 'cls_img', 580, 900, 440, 72, '⬅️ Zavřít fotku', '#ef4444', '#fff', () => { previewImgReady = false; renderCenterPanel(); });
        centerPanel.tex.needsUpdate = true;
        return;
      }

      if (activeApp === 'home') {
        drawBg(centerPanel, '✨ VAULTGRID HORIZON VR OS ULTRA');
        ctx.fillStyle = '#f8fafc'; ctx.font = 'bold 40px Inter, sans-serif';
        ctx.fillText(`Vítejte, ${(BOOT.user || {}).display_name || 'Administrátore'}`, 46, 156);
        ctx.fillStyle = '#94a3b8'; ctx.font = '24px Inter, sans-serif';
        ctx.fillText(`Uzel: ${(BOOT.config || {}).node_id || 'master'} • Soubory: ${(BOOT.files || []).length} • Mobilní ovladač: /vr-remote`, 46, 204);

        addBtn(centerPanel, 'h_br', 46, 250, 730, 145, '🌐 VR Webový Prohlížeč', '#16223b', '#38bdf8', () => { activeApp = 'browser'; loadVrWeb(currentBrowserUrl); renderAllPanels(); });
        addBtn(centerPanel, 'h_pc', 820, 250, 730, 145, '🖥️ Moje PC (Živý TeamViewer)', '#16223b', '#34d399', () => { activeApp = 'mypc'; refreshPcStatus(); renderAllPanels(); });
        addBtn(centerPanel, 'h_tv', 46, 420, 730, 145, '🍿 VaultFlix IMAX Kino', '#16223b', '#f8fafc', () => { activeApp = 'tv'; renderAllPanels(); });
        addBtn(centerPanel, 'h_fl', 820, 420, 730, 145, '📁 Soubory & Fotky v 3D', '#16223b', '#f8fafc', () => { activeApp = 'files'; renderAllPanels(); });
        addBtn(centerPanel, 'h_ai', 46, 590, 730, 145, '🤖 VaultAI Asistent', '#16223b', '#a78bfa', () => { activeApp = 'ai'; renderAllPanels(); });
        addBtn(centerPanel, 'h_st', 820, 590, 730, 145, '⚙️ Nastavení VR & Akcelerace', '#16223b', '#fbbf24', () => { activeApp = 'settings'; renderAllPanels(); });

        ctx.fillStyle = '#38bdf8'; ctx.font = 'bold 23px Inter, sans-serif';
        ctx.fillText('Tip: Otevřete na druhém telefonu /vr-remote a získejte bezdrátový trackpad i nastavení v reálném čase!', 46, 800);
        ctx.fillStyle = '#94a3b8'; ctx.font = '21px Inter, sans-serif';
        ctx.fillText('Podporováno: Head-Gaze Dwell-Click (podržení pohledu 1.1s), Xbox Ovladač, Fyzická BT klávesnice i Meta Quest WebXR.', 46, 845);
      } else if (activeApp === 'browser') {
        drawBg(centerPanel, '🌐 VR WEBOVÝ PROHLÍŽEČ');
        addBtn(centerPanel, 'br_url', 30, 100, 1180, 62, '🔗 ' + currentBrowserUrl.slice(0, 62), '#0f172a', '#38bdf8', () => { kbTarget = 'browser'; kbText = ''; if (!kbVisible) toggleKb(); });
        addBtn(centerPanel, 'br_go', 1230, 100, 340, 62, '⌨️ Zadat URL / Hledat', '#38bdf8', '#040711', () => { kbTarget = 'browser'; kbText = ''; if (!kbVisible) toggleKb(); });
        addBtn(centerPanel, 'br_b1', 30, 178, 250, 54, 'Wikipedia', '#1e293b', '#fff', () => loadVrWeb('https://cs.wikipedia.org/wiki/Hlavní_strana'));
        addBtn(centerPanel, 'br_b2', 295, 178, 250, 54, 'ČT24 Zprávy', '#1e293b', '#fff', () => loadVrWeb('https://ct24.ceskatelevize.cz'));
        addBtn(centerPanel, 'br_b3', 560, 178, 250, 54, 'Hacker News', '#1e293b', '#fff', () => loadVrWeb('https://news.ycombinator.com'));
        addBtn(centerPanel, 'br_su', 1080, 178, 230, 54, '⬆️ Nahoru', '#1e293b', '#38bdf8', () => { browserScroll = Math.max(0, browserScroll - 4); renderCenterPanel(); });
        addBtn(centerPanel, 'br_sd', 1330, 178, 240, 54, '⬇️ Dolů', '#1e293b', '#38bdf8', () => { browserScroll += 4; renderCenterPanel(); });

        ctx.fillStyle = '#f8fafc'; ctx.font = 'bold 27px Inter, sans-serif';
        ctx.fillText((browserData.title || '').slice(0, 65), 36, 282);
        ctx.fillStyle = '#cbd5e1'; ctx.font = '22px Inter, sans-serif';
        drawWrapped(ctx, browserData.text || '', 36, 330, 1520, 32, 11, browserScroll);

        let lx = 36, ly = 720;
        (browserData.links || []).slice(0, 6).forEach((lnk, i) => {
          addBtn(centerPanel, 'lnk_' + i, lx, ly, 745, 64, '↗ ' + (lnk.text || lnk.url).slice(0, 42), '#16223b', '#7dd3fc', () => loadVrWeb(lnk.url));
          if (i % 2 === 1) { lx = 36; ly += 78; } else lx = 805;
        });
      } else if (activeApp === 'files') {
        drawBg(centerPanel, '📁 3D SPRÁVCE SOUBORŮ & FOTEK');
        addBtn(centerPanel, 'fl_up', 30, 100, 280, 56, '⬆️ O úroveň výš', '#1e293b', '#38bdf8', () => {
          const cur = (BOOT.files || []).find(x => x.id === filesFolderId);
          filesFolderId = cur ? (cur.parent_id || null) : null;
          filesScroll = 0; renderCenterPanel();
        });
        addBtn(centerPanel, 'fl_p1', 1100, 100, 220, 56, '◀ Předchozí', '#1e293b', '#fff', () => { filesScroll = Math.max(0, filesScroll - 10); renderCenterPanel(); });
        addBtn(centerPanel, 'fl_p2', 1340, 100, 230, 56, 'Další ▶', '#1e293b', '#fff', () => { filesScroll += 10; renderCenterPanel(); });

        const items = (BOOT.files || []).filter(f => !f.trashed && (f.parent_id || null) === filesFolderId).slice(filesScroll, filesScroll + 10);
        let y = 176;
        items.forEach((f, idx) => {
          const x = (idx % 2 === 0) ? 34 : 810;
          if (idx > 0 && idx % 2 === 0) y += 112;
          const isDir = f.type === 'folder', isVid = /\.(mp4|webm|mov|mkv)$/i.test(f.name), isImg = /\.(png|jpg|jpeg|webp|gif)$/i.test(f.name);
          const ic = isDir ? '📁 ' : (isVid ? '🎬 ' : (isImg ? '🖼️ ' : '📄 '));
          addBtn(centerPanel, 'f_' + f.id, x, y, 752, 94, ic + f.name.slice(0, 38), '#16223b', isDir ? '#38bdf8' : '#f8fafc', () => {
            if (isDir) { filesFolderId = f.id; filesScroll = 0; renderCenterPanel(); }
            else if (isVid) playVrMovie('/api/files/raw/' + encodeURIComponent(f.id));
            else if (isImg) { previewImgName = f.name; previewImg.onload = () => { previewImgReady = true; renderCenterPanel(); }; previewImg.src = '/api/files/raw/' + encodeURIComponent(f.id); }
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
          vids.slice(0, 7).forEach((v, idx) => {
            addBtn(centerPanel, 'vid_' + v.id, 40, 110 + idx * 102, 1520, 88, '▶ Přehrát v 100" IMAX: ' + v.name, '#16223b', '#38bdf8', () => playVrMovie('/api/files/raw/' + encodeURIComponent(v.id)));
          });
        }
      } else if (activeApp === 'mypc') {
        drawBg(centerPanel, '🖥️ MOJE PC — PRÁCE & TEAMVIEWER V 3D');
        if (!activePcId && PC_LIST.length) { const onl = PC_LIST.find(p => p.online); if (onl) activePcId = onl.agent_id; }
        if (pcScreenReady) {
          ctx.drawImage(pcScreenImg, 30, 96, 1540, 800);
          centerPanel.buttons.push({
            key: 'mypc:screen', x: 30, y: 96, w: 1540, h: 800,
            onClick: (cx, cy) => {
              const xp = (cx - 30) / 1540, yp = (cy - 96) / 800;
              fetch('/api/pc/input', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activePcId, cmd: 'mouse_click', x_pct: xp, y_pct: yp, button: 'left' }) });
            }
          });
          addBtn(centerPanel, 'pc_st', 30, 912, 340, 68, pcAutoStream ? '⏸️ Živě: ZAP' : '▶️ Živě: VYP', pcAutoStream ? '#10b981' : '#1e293b', '#040711', () => { pcAutoStream = !pcAutoStream; renderCenterPanel(); });
          addBtn(centerPanel, 'pc_ix', 390, 912, 420, 68, '🎬 Roztáhnout PC na 100" IMAX', '#38bdf8', '#040711', () => { imaxMesh.material.map = centerPanel.tex; imaxMesh.material.needsUpdate = true; toggleImax(); });
          addBtn(centerPanel, 'pc_kb', 830, 912, 360, 68, '⌨️ 3D Klávesnice na PC', '#6366f1', '#fff', () => { kbTarget = 'pc_text'; kbText = ''; if (!kbVisible) toggleKb(); });
          addBtn(centerPanel, 'pc_wn', 1210, 912, 360, 68, '🪟 Klávesa Win', '#1e293b', '#fff', () => fetch('/api/pc/input', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activePcId, cmd: 'key_combo', combo: 'win' }) }));
        } else {
          ctx.fillStyle = '#94a3b8'; ctx.font = '26px Inter, sans-serif';
          ctx.fillText(activePcId ? 'Připojuji živou plochu PC...' : 'Žádné PC s VaultGrid-Agent.exe není online.', 50, 200);
          PC_LIST.forEach((p, i) => {
            addBtn(centerPanel, 'pcl_' + i, 50, 260 + i * 100, 740, 84, (p.online ? '🟢 ' : '⚡ Zapnout WoL: ') + p.pc_name, '#16223b', '#fff', () => {
              if (p.online) { activePcId = p.agent_id; refreshPcFrame(); }
              else fetch('/api/pc/wake', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: p.agent_id }) });
            });
          });
        }
      } else if (activeApp === 'ai') {
        drawBg(centerPanel, '🤖 VAULTAI PROSTOROVÝ ASISTENT');
        addBtn(centerPanel, 'ai_kb', 40, 108, 1520, 74, '⌨️ Zeptat se AI (Klávesnice X)', '#38bdf8', '#040711', () => { kbTarget = 'ai'; kbText = ''; if (!kbVisible) toggleKb(); });
        ctx.fillStyle = '#e2e8f0'; ctx.font = '24px Inter, sans-serif';
        drawWrapped(ctx, aiAnswer, 44, 230, 1500, 36, 19);
      } else if (activeApp === 'store') {
        drawBg(centerPanel, '📦 1-CLICK APP STORE V VR');
        const list = APPS_CATALOG.length ? APPS_CATALOG : [
          {id:'pihole', name:'🛡️ Pi-hole AdBlock', desc:'Blokování reklam v celé síti'},
          {id:'qbittorrent', name:'⚡ qBittorrent Cloud', desc:'Stahovač filmů do cloudu'},
          {id:'homeassistant', name:'🏠 Home Assistant', desc:'Chytrá domácnost'},
          {id:'minecraft', name:'⛏️ Minecraft Server', desc:'Herní server na 1 klik'},
          {id:'ollama', name:'🧠 Ollama AI Engine', desc:'Lokální LLM na GPU'}
        ];
        list.slice(0, 6).forEach((a, i) => {
          const on = APPS_INSTALLED.includes(a.id);
          addBtn(centerPanel, 'ap_' + a.id, 40, 112 + i * 116, 1520, 96, `${a.name} — ${on ? '✅ SPUŠTĚNO' : '⚡ Spustit na 1 klik'}`, on ? '#065f46' : '#16223b', '#fff', async () => {
            const r = await (await fetch('/api/apps/toggle', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ app_id: a.id }) })).json();
            APPS_INSTALLED = r.installed || []; renderCenterPanel();
          });
        });
      } else if (activeApp === 'settings') {
        drawBg(centerPanel, '⚙️ KOMPLETNÍ NASTAVENÍ VR SYSTÉMU');
        addBtn(centerPanel, 's_ipd1', 40, 110, 480, 82, 'IPD - (Užší oči)', '#16223b', '#fff', () => saveVrCfg({ ipd: Math.max(0.052, (CFG.ipd||0.064) - 0.002) }));
        addBtn(centerPanel, 's_ipd2', 540, 110, 520, 82, `IPD: ${Math.round((CFG.ipd||0.064)*1000)} mm`, '#0f172a', '#38bdf8', () => {});
        addBtn(centerPanel, 's_ipd3', 1080, 110, 480, 82, 'IPD + (Širší oči)', '#16223b', '#fff', () => saveVrCfg({ ipd: Math.min(0.078, (CFG.ipd||0.064) + 0.002) }));

        addBtn(centerPanel, 's_fov1', 40, 212, 480, 82, 'FOV - (Užší pohled)', '#16223b', '#fff', () => saveVrCfg({ fov: Math.max(60, (CFG.fov||78) - 4) }));
        addBtn(centerPanel, 's_fov2', 540, 212, 520, 82, `Zorné pole: ${CFG.fov||78}°`, '#0f172a', '#38bdf8', () => {});
        addBtn(centerPanel, 's_fov3', 1080, 212, 480, 82, 'FOV + (Širší pohled)', '#16223b', '#fff', () => saveVrCfg({ fov: Math.min(110, (CFG.fov||78) + 4) }));

        addBtn(centerPanel, 's_dst1', 40, 314, 480, 82, 'Přiblížit obrazovky', '#16223b', '#fff', () => saveVrCfg({ dist: Math.max(2.2, (CFG.dist||3.6) - 0.3) }));
        addBtn(centerPanel, 's_dst2', 540, 314, 520, 82, `Vzdálenost: ${(CFG.dist||3.6).toFixed(1)} m`, '#0f172a', '#38bdf8', () => {});
        addBtn(centerPanel, 's_dst3', 1080, 314, 480, 82, 'Oddálit obrazovky', '#16223b', '#fff', () => saveVrCfg({ dist: Math.min(5.8, (CFG.dist||3.6) + 0.3) }));

        addBtn(centerPanel, 's_dwl', 40, 430, 740, 86, CFG.dwell ? '👁️ Dwell-Click (pohledem): ZAPNUTO' : '👁️ Dwell-Click: VYPNUTO', CFG.dwell ? '#10b981' : '#1e293b', '#040711', () => saveVrCfg({ dwell: !CFG.dwell }));
        addBtn(centerPanel, 's_pr', 820, 430, 740, 86, `⚡ Akcelerace rozlišení: ${CFG.pixel_ratio||1.5}x`, '#6366f1', '#fff', () => {
          const next = CFG.pixel_ratio === 1 ? 1.5 : (CFG.pixel_ratio === 1.5 ? 2 : 1);
          saveVrCfg({ pixel_ratio: next });
        });
      }
      centerPanel.tex.needsUpdate = true;
    }

    function renderRightPanel() {
      drawBg(rightPanel, '📊 VÝKON, FLOTILA & PC');
      const { ctx } = rightPanel;
      ctx.fillStyle = '#34d399'; ctx.font = 'bold 28px monospace';
      ctx.fillText(`FPS: ${currentFps} | Akcelerace: ${CFG.pixel_ratio||1.5}x`, 34, 138);
      ctx.fillStyle = '#cbd5e1'; ctx.font = '23px Inter, sans-serif';
      ctx.fillText(`Úložiště: ${((BOOT.storage_used_bytes||0)/(1024*1024)).toFixed(1)} MB`, 34, 184);
      ctx.fillText(`Dwell-Click: ${CFG.dwell ? 'ZAP (1.1s)' : 'VYP'}`, 34, 224);

      ctx.fillStyle = '#38bdf8'; ctx.font = 'bold 25px Inter, sans-serif';
      ctx.fillText('Připojená PC:', 34, 290);
      let y = 320;
      PC_LIST.slice(0, 5).forEach((p, i) => {
        addBtn(rightPanel, 'rpc_' + i, 34, y, 956, 86, (p.online ? '🟢 ' : '⚡ Zapnout: ') + p.pc_name, '#16223b', p.online ? '#34d399' : '#fbbf24', () => {
          if (p.online) { activeApp = 'mypc'; activePcId = p.agent_id; refreshPcFrame(); renderAllPanels(); }
          else fetch('/api/pc/wake', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: p.agent_id }) });
        });
        y += 100;
      });
      rightPanel.tex.needsUpdate = true;
    }

    function renderKbPanel() {
      drawBg(kbPanel, '⌨️ 3D VIRTUÁLNÍ KLÁVESNICE (' + kbTarget.toUpperCase() + ')');
      const { ctx } = kbPanel;
      ctx.fillStyle = '#0f172a'; ctx.fillRect(30, 100, 1340, 66);
      ctx.fillStyle = '#38bdf8'; ctx.font = 'bold 30px monospace';
      ctx.fillText(kbText + '_', 48, 144);
      const rows = ['1234567890./:', 'qwertyuiop-_', 'asdfghjkl@?', 'zxcvbnm '];
      rows.forEach((r, ri) => {
        for (let ci = 0; ci < r.length; ci++) {
          const ch = r[ci], w = ch === ' ' ? 220 : 86;
          addBtn(kbPanel, `k_${ri}_${ci}`, 30 + ci * 94, 186 + ri * 94, w, 82, ch === ' ' ? 'MEZERA' : ch.toUpperCase(), '#16223b', '#f8fafc', () => { kbText += ch; renderKbPanel(); });
        }
      });
      addBtn(kbPanel, 'k_del', 1020, 468, 160, 82, '⌫ SMAZAT', '#ef4444', '#fff', () => { kbText = kbText.slice(0, -1); renderKbPanel(); });
      addBtn(kbPanel, 'k_ok', 1200, 468, 170, 82, '✅ ODESLAT', '#10b981', '#040711', submitKb);
      kbPanel.tex.needsUpdate = true;
    }

    function renderAllPanels() {
      renderLeftPanel(); renderCenterPanel(); renderRightPanel(); renderDockPanel();
      if (kbVisible) renderKbPanel();
    }

    // =========================================================================
    // 5. AKCE & WEBSOCKET SYNC S MOBILNÍM OVLADAČEM (/vr-remote)
    // =========================================================================
    async function saveVrCfg(partial) {
      applyVisualSettings(partial);
      fetch('/api/vr/settings', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(partial) }).catch(()=>{});
    }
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
      if (!activePcId || pcLoopBusy) return;
      pcLoopBusy = true;
      try {
        const r = await fetch('/api/pc/screenshot', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activePcId }) });
        const d = await r.json();
        if (d.ok && d.b64) {
          pcScreenImg.onload = () => { pcScreenReady = true; if (activeApp === 'mypc') renderCenterPanel(); };
          pcScreenImg.src = 'data:image/jpeg;base64,' + d.b64;
        }
      } finally { pcLoopBusy = false; }
    }
    setInterval(() => { if (activeApp === 'mypc' && pcAutoStream && activePcId) refreshPcFrame(); }, 180);

    async function loadVrWeb(url) {
      if (!url.startsWith('http')) url = 'https://cs.wikipedia.org/w/index.php?search=' + encodeURIComponent(url);
      currentBrowserUrl = url; browserScroll = 0;
      browserData = { title: 'Načítám...', text: 'Stahuji web...', links: [] }; renderCenterPanel();
      browserData = await (await fetch('/api/vr/web-proxy?url=' + encodeURIComponent(url))).json();
      renderCenterPanel();
    }
    async function submitKb(overrideTxt) {
      const txt = (overrideTxt || kbText).trim();
      if (!overrideTxt) toggleKb();
      if (!txt) return;
      if (kbTarget === 'browser' || txt.startsWith('http')) { activeApp = 'browser'; loadVrWeb(txt); }
      else if (kbTarget === 'pc_text' && activePcId) {
        await fetch('/api/pc/input', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activePcId, cmd: 'key_text', text: txt }) });
      } else {
        activeApp = 'ai'; aiAnswer = 'Přemýšlím...'; renderCenterPanel();
        const d = await (await fetch('/api/ai/query', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ prompt: txt }) })).json();
        aiAnswer = `[${d.provider}]\n\n${d.answer}`; renderCenterPanel();
      }
    }
    function playVrMovie(url) {
      imaxMesh.material.map = videoTex; imaxMesh.material.needsUpdate = true;
      videoEl.src = url; videoEl.play();
      if (!imaxMode) toggleImax();
    }
    function toggleStereo(force) {
      stereoMode = (typeof force === 'boolean') ? force : !stereoMode;
      document.getElementById('btn-stereo').classList.toggle('on', stereoMode);
      document.getElementById('vr-divider').style.display = stereoMode ? 'block' : 'none';
      if (stereoMode && document.documentElement.requestFullscreen) document.documentElement.requestFullscreen().catch(()=>{});
    }
    function toggleImax() {
      imaxMode = !imaxMode;
      document.getElementById('btn-imax').classList.toggle('on', imaxMode);
      imaxMesh.visible = imaxMode;
      centerPanel.mesh.visible = !imaxMode;
      if (!imaxMode && !videoEl.paused) videoEl.pause();
    }
    function toggleKb() { kbVisible = !kbVisible; kbPanel.mesh.visible = kbVisible; if (kbVisible) renderKbPanel(); }
    function toggleHud() { const h = document.getElementById('hud'); h.style.opacity = h.style.opacity === '0' ? '1' : '0'; }
    function recenterHead() { cockpitGroup.rotation.y = headYaw; }
    function enableGyro() {
      if (typeof DeviceOrientationEvent !== 'undefined' && typeof DeviceOrientationEvent.requestPermission === 'function') {
        DeviceOrientationEvent.requestPermission().then(st => { if (st === 'granted') bindGyro(); });
      } else bindGyro();
    }
    function bindGyro() {
      gyroEnabled = true; document.getElementById('btn-gyro').classList.add('on');
      window.addEventListener('deviceorientation', (e) => {
        if (e.alpha === null) return;
        if (gyroBaseAlpha === null) gyroBaseAlpha = e.alpha;
        headYaw = THREE.MathUtils.degToRad(e.alpha - gyroBaseAlpha);
        headPitch = Math.max(-1.1, Math.min(1.1, THREE.MathUtils.degToRad((e.beta || 90) - 90)));
      });
    }

    function connectVrSync() {
      const proto = location.protocol === 'https:' ? 'wss:' : 'ws:';
      const ws = new WebSocket(`${proto}//${location.host}/ws/vr-sync?role=headset`);
      ws.onmessage = (ev) => {
        const msg = JSON.parse(ev.data), d = msg.data || {};
        if (msg.type === 'cursor_delta') {
          cursorNDC.x = Math.max(-0.95, Math.min(0.95, cursorNDC.x + (d.dx || 0)));
          cursorNDC.y = Math.max(-0.95, Math.min(0.95, cursorNDC.y + (d.dy || 0)));
        } else if (msg.type === 'click') triggerCursorClick();
        else if (msg.type === 'back') { if (imaxMode) toggleImax(); else { activeApp = 'home'; renderAllPanels(); } }
        else if (msg.type === 'recenter') recenterHead();
        else if (msg.type === 'scroll') { browserScroll = Math.max(0, browserScroll + (d.dy > 0 ? 3 : -3)); renderCenterPanel(); }
        else if (msg.type === 'app') { activeApp = d.app; if (d.app === 'browser') loadVrWeb(currentBrowserUrl); if (d.app === 'mypc') refreshPcStatus(); renderAllPanels(); }
        else if (msg.type === 'imax') toggleImax();
        else if (msg.type === 'text') submitKb(d.text);
        else if (msg.type === 'media') {
          if (d.act === 'toggle') { if (videoEl.paused) videoEl.play(); else videoEl.pause(); }
          else if (d.act === 'seek') videoEl.currentTime = Math.max(0, videoEl.currentTime + (d.sec || 0));
        } else if (msg.type === 'setting') applyVisualSettings(d);
      };
      ws.onclose = () => setTimeout(connectVrSync, 3000);
    }

    // =========================================================================
    // 6. RAYCASTER + HOVER + DWELL-CLICK + XBOX + FYZICKÁ KLÁVESNICE
    // =========================================================================
    const raycaster = new THREE.Raycaster();
    function getPointerHit() {
      // V režimu VR brýlí bez externího kurzoru míří středem hlavy (0,0) nebo laserem
      const ndc = (stereoMode && gyroEnabled) ? new THREE.Vector2(0, 0) : cursorNDC;
      camMono.aspect = window.innerWidth / window.innerHeight;
      camMono.updateMatrixWorld();
      raycaster.setFromCamera(ndc, camMono);
      const hits = raycaster.intersectObjects(interactiveMeshes.filter(m => m.visible));
      return hits.length ? hits[0] : null;
    }

    function triggerCursorClick() {
      if (imaxMode && activeApp !== 'mypc') { if (videoEl.paused) videoEl.play(); else videoEl.pause(); return; }
      const hit = getPointerHit();
      if (!hit) return;
      const p = hit.object.userData, cx = hit.uv.x * p.cw, cy = (1 - hit.uv.y) * p.ch;
      for (const b of p.buttons) {
        if (cx >= b.x && cx <= b.x + b.w && cy >= b.y && cy <= b.y + b.h) {
          dwellCooldownUntil = performance.now() + 900;
          b.onClick(cx, cy);
          break;
        }
      }
    }

    renderer.domElement.addEventListener('mousemove', (e) => {
      cursorNDC.x = (e.clientX / window.innerWidth) * 2 - 1;
      cursorNDC.y = -(e.clientY / window.innerHeight) * 2 + 1;
    });
    renderer.domElement.addEventListener('click', triggerCursorClick);

    window.addEventListener('keydown', (e) => {
      if (activeApp === 'mypc' && activePcId && !kbVisible) {
        if (e.key === 'Enter') { e.preventDefault(); fetch('/api/pc/input', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activePcId, cmd: 'key_combo', combo: 'enter' }) }); return; }
        if (e.key === 'Backspace') { e.preventDefault(); fetch('/api/pc/input', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activePcId, cmd: 'key_combo', combo: 'backspace' }) }); return; }
        if (e.key.length === 1 && !e.ctrlKey && !e.metaKey) { fetch('/api/pc/input', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activePcId, cmd: 'key_text', text: e.key }) }); return; }
      }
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
      document.getElementById('status-bar').textContent = '🎮 Xbox Ovladač PŘIPOJEN • Stick: Kurzor/Pohled • A: Klik • B: Vycentrovat • X: Klávesnice • Y: IMAX';
      const lx = Math.abs(gp.axes[0]) > 0.14 ? gp.axes[0] : 0;
      const ly = Math.abs(gp.axes[1]) > 0.14 ? gp.axes[1] : 0;
      const rx = Math.abs(gp.axes[2]) > 0.14 ? gp.axes[2] : 0;
      const ry = Math.abs(gp.axes[3]) > 0.14 ? gp.axes[3] : 0;

      cursorNDC.x = Math.max(-0.95, Math.min(0.95, cursorNDC.x + lx * 0.028));
      cursorNDC.y = Math.max(-0.95, Math.min(0.95, cursorNDC.y - ly * 0.028));
      headYaw -= rx * 0.032;
      headPitch = Math.max(-1.1, Math.min(1.1, headPitch - ry * 0.024));

      const edge = (i) => gp.buttons[i] && gp.buttons[i].pressed && !prevBtn[i];
      if (edge(0)) triggerCursorClick(); // A
      if (edge(1)) { if (imaxMode) toggleImax(); else recenterHead(); } // B
      if (edge(2)) toggleKb(); // X
      if (edge(3)) toggleImax(); // Y
      if (edge(4) && !videoEl.paused) videoEl.currentTime = Math.max(0, videoEl.currentTime - 10); // LB
      if (edge(5) && !videoEl.paused) videoEl.currentTime += 10; // RB
      if (edge(9)) toggleStereo(); // Start
      gp.buttons.forEach((b, i) => prevBtn[i] = b.pressed);
    }

    renderer.setAnimationLoop((now) => {
      fpsCounter++;
      if (now - lastFpsTs >= 1000) {
        currentFps = fpsCounter; fpsCounter = 0; lastFpsTs = now;
        if (activeApp === 'home' || activeApp === 'settings') renderRightPanel();
      }
      animEnvFn(now * 0.001);
      pollXbox();

      if (!renderer.xr.isPresenting) {
        cameraRig.rotation.order = 'YXZ';
        cameraRig.rotation.y = headYaw;
        cameraRig.rotation.x = headPitch;
      }

      const hit = getPointerHit();
      if (hit) {
        laserDot.position.copy(hit.point);
        const p = hit.object.userData, cx = hit.uv.x * p.cw, cy = (1 - hit.uv.y) * p.ch;
        const foundBtn = p.buttons.find(b => cx >= b.x && cx <= b.x + b.w && cy >= b.y && cy <= b.y + b.h);
        const newKey = foundBtn ? foundBtn.key : null;
        if (newKey !== hoveredBtnKey) {
          hoveredBtnKey = newKey;
          hoverStartTs = now;
          renderAllPanels();
        } else if (CFG.dwell && foundBtn && now > dwellCooldownUntil && (now - hoverStartTs) > 1100) {
          reticleMat.color.setHex(0x10b981);
          dwellCooldownUntil = now + 1300;
          foundBtn.onClick(cx, cy);
        } else {
          reticleMat.color.setHex(foundBtn ? 0xf59e0b : 0x38bdf8);
        }
      } else {
        raycaster.ray.at(3.4, laserDot.position);
        if (hoveredBtnKey !== null) { hoveredBtnKey = null; renderAllPanels(); }
        reticleMat.color.setHex(0x38bdf8);
      }

      const w = window.innerWidth, h = window.innerHeight;
      if (renderer.xr.isPresenting) {
        renderer.render(scene, camMono);
      } else if (stereoMode) {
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
    });

    window.addEventListener('resize', () => renderer.setSize(window.innerWidth, window.innerHeight));
    loadSystemData();
    connectVrSync();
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
        vr_cfg = {
            "ipd": 0.064, "fov": 78, "dist": 3.6, "curve": 5.5,
            "scale": 1.0, "env": "space", "dwell": True, "pixel_ratio": 1.5, "stereo": False,
            **(STATE.get("vr_config") or {}),
        }
        page = (
            VR_OS_HTML
            .replace("__INSTANCE__", html.escape(STATE["config"].get("instance_name", "VaultGrid")))
            .replace("__VR_CFG_JSON__", json.dumps(vr_cfg))
        )
        return HTMLResponse(page)

    @router.get("/api/vr/web-proxy")
    def vr_web_proxy(url: str, request: Request):
        require_user(request)
        if not (url.startswith("http://") or url.startswith("https://")):
            raise HTTPException(status_code=400)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 VaultGrid-VR/3.3"})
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
        return {"title": title, "text": text[:3000], "links": links}

    app.include_router(router)
