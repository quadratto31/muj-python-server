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
  <title>__INSTANCE__ — VaultGrid Horizon Pro VR OS</title>
  <script src="https://cdn.jsdelivr.net/npm/three@0.158.0/build/three.min.js"></script>
  <style>
    * { box-sizing: border-box; user-select: none; }
    body { margin: 0; overflow: hidden; background: #010308; font-family: Inter, system-ui, sans-serif; color: #f8fafc; }
    #hud {
      position: fixed; top: 10px; left: 50%; transform: translateX(-50%); z-index: 120;
      display: flex; gap: 6px; flex-wrap: wrap; justify-content: center;
      background: rgba(6, 10, 22, 0.86); backdrop-filter: blur(18px);
      border: 1px solid rgba(56, 189, 248, 0.45); border-radius: 14px; padding: 6px 10px;
      transition: opacity 0.25s; max-width: 96vw;
    }
    .hbtn {
      padding: 6px 10px; border-radius: 8px; border: 1px solid rgba(255,255,255,0.14);
      background: rgba(255,255,255,0.08); color: #f8fafc; font-size: 11.5px; font-weight: 700;
      cursor: pointer; text-decoration: none;
    }
    .hbtn.on { background: #38bdf8; color: #040711; border-color: #38bdf8; }
    #vr-divider { display: none; position: fixed; top: 0; bottom: 0; left: 50%; width: 2px; background: rgba(56,189,248,0.55); z-index: 50; pointer-events: none; }
    #status-bar {
      position: fixed; bottom: 10px; left: 50%; transform: translateX(-50%); z-index: 120;
      padding: 6px 14px; border-radius: 99px; background: rgba(10, 15, 30, 0.88);
      border: 1px solid rgba(56, 189, 248, 0.4); font-size: 11.5px; font-weight: 600;
      white-space: nowrap; max-width: 95vw; overflow: hidden; text-overflow: ellipsis;
    }
  </style>
</head>
<body>
  <div id="hud">
    <button class="hbtn" id="btn-webxr" onclick="enterOfficialWebXR()" style="display:none; background:#10b981; color:#040711;">🥽 WebXR (Quest)</button>
    <button class="hbtn" id="btn-pass" onclick="togglePassthrough()">📷 Passthrough MR</button>
    <button class="hbtn" id="btn-stereo" onclick="toggleStereo()">👓 VR Split</button>
    <button class="hbtn" id="btn-gyro" onclick="enableGyro()">🧭 Gyro</button>
    <button class="hbtn" onclick="recenterHead()">🎯 Centr</button>
    <button class="hbtn" id="btn-imax" onclick="toggleImax()">🎬 IMAX</button>
    <button class="hbtn" onclick="toggleKb()">⌨️ Kláv.</button>
    <button class="hbtn" onclick="askAiWithCamera()" style="background:#6366f1;">👁️ AI Kamera</button>
    <a class="hbtn" href="/vr-remote" target="_blank">📱 Ovladač</a>
    <button class="hbtn" onclick="toggleHud()">👁️</button>
    <a class="hbtn" href="/">OMV</a>
  </div>
  <div id="vr-divider"></div>
  <div id="status-bar">🎮 Horizon Pro OS • 3 Nezávislá Okna • Mixed Reality Kamera • Dwell-Click (1.1s) / Xbox / /vr-remote</div>
  <video id="vr-video" playsinline crossorigin="anonymous" style="display:none;"></video>
  <video id="pass-video" autoplay playsinline muted style="display:none;"></video>
  <canvas id="pass-canvas" style="display:none;"></canvas>
  <audio id="vr-audio" crossorigin="anonymous" style="display:none;"></audio>

  <script>
    // =========================================================================
    // 1. NASTAVENÍ, AKCELERACE & WEBXR / STEREO RIG + PASSTHROUGH KAMERA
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

    const reticleMat = new THREE.MeshBasicMaterial({ color: 0x38bdf8, side: THREE.DoubleSide, transparent: true, opacity: 0.9, depthTest: false });
    const headReticle = new THREE.Mesh(new THREE.RingGeometry(0.016, 0.026, 32), reticleMat);
    headReticle.position.set(0, 0, -1.6);
    headReticle.renderOrder = 999;
    cameraRig.add(headReticle);

    const passVid = document.getElementById('pass-video');
    const passTex = new THREE.VideoTexture(passVid);
    passTex.minFilter = THREE.LinearFilter;
    let passthroughActive = false;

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

    async function startPassthroughCamera() {
      try {
        const st = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment', width: { ideal: 1280 }, height: { ideal: 720 } } });
        passVid.srcObject = st;
        await passVid.play();
        passthroughActive = true;
        return true;
      } catch (err) {
        alert('Kamera pro Mixed Reality není dostupná (povolte kameru v prohlížeči): ' + err.message);
        return false;
      }
    }

    function stopPassthroughCamera() {
      if (passVid.srcObject) {
        passVid.srcObject.getTracks().forEach(t => t.stop());
        passVid.srcObject = null;
      }
      passthroughActive = false;
    }

    async function togglePassthrough() {
      if (CFG.env === 'passthrough') {
        await saveVrCfg({ env: 'space' });
      } else {
        const ok = await startPassthroughCamera();
        if (ok) await saveVrCfg({ env: 'passthrough' });
      }
    }

    function grabCameraB64() {
      if (!passVid.srcObject || !passVid.videoWidth) return '';
      const c = document.getElementById('pass-canvas');
      c.width = passVid.videoWidth; c.height = passVid.videoHeight;
      c.getContext('2d').drawImage(passVid, 0, 0, c.width, c.height);
      return c.toDataURL('image/jpeg', 0.80).split(',')[1];
    }

    // =========================================================================
    // 2. 6 PROSTŘEDÍ VČETNĚ MIXED REALITY PASSTHROUGH KAMERY
    // =========================================================================
    const envGroup = new THREE.Group();
    scene.add(envGroup);
    let animEnvFn = () => {};

    async function buildEnvironment(envName) {
      while (envGroup.children.length) envGroup.remove(envGroup.children[0]);
      animEnvFn = () => {};
      document.getElementById('btn-pass').classList.toggle('on', envName === 'passthrough');

      if (envName === 'passthrough') {
        if (!passthroughActive) await startPassthroughCamera();
        if (passthroughActive) {
          scene.background = passTex;
          scene.fog = null;
          return;
        }
        envName = 'space';
      } else if (passthroughActive) {
        stopPassthroughCamera();
      }

      if (envName === 'oled') {
        scene.background = new THREE.Color(0x000000);
        scene.fog = null;
        return;
      }
      if (envName === 'cinema') {
        scene.background = new THREE.Color(0x040208);
        scene.fog = new THREE.FogExp2(0x040208, 0.025);
        const floor = new THREE.Mesh(new THREE.PlaneGeometry(30, 30), new THREE.MeshBasicMaterial({ color: 0x160a12 }));
        floor.rotation.x = -Math.PI / 2; floor.position.y = -0.3; envGroup.add(floor);
        return;
      }
      if (envName === 'cyber') {
        scene.background = new THREE.Color(0x060214);
        scene.fog = new THREE.FogExp2(0x060214, 0.022);
        const grid = new THREE.GridHelper(90, 90, 0xf43f5e, 0x311042);
        grid.position.y = -0.25; envGroup.add(grid);
        for (let i = 0; i < 24; i++) {
          const h = 4 + Math.random() * 14, ang = (i / 24) * Math.PI * 2, d = 16 + Math.random() * 12;
          const b = new THREE.Mesh(new THREE.BoxGeometry(1.4, h, 1.4), new THREE.MeshBasicMaterial({ color: 0x110726, wireframe: i % 2 === 0 }));
          b.position.set(Math.cos(ang) * d, h / 2 - 0.3, Math.sin(ang) * d); envGroup.add(b);
        }
        return;
      }
      if (envName === 'aurora') {
        scene.background = new THREE.Color(0x021210);
        scene.fog = new THREE.FogExp2(0x021210, 0.015);
        const grid = new THREE.GridHelper(70, 50, 0x10b981, 0x042f2e);
        grid.position.y = -0.25; envGroup.add(grid);
        const dome = new THREE.Mesh(new THREE.TorusGeometry(22, 1.4, 16, 80), new THREE.MeshBasicMaterial({ color: 0x34d399, transparent: true, opacity: 0.22 }));
        dome.position.set(0, 14, -18); dome.rotation.x = 0.7; envGroup.add(dome);
        animEnvFn = (t) => { dome.rotation.z = Math.sin(t * 0.3) * 0.2; };
        return;
      }

      // Space Station
      scene.background = new THREE.Color(0x020612);
      scene.fog = new THREE.FogExp2(0x020612, 0.012);
      const starGeo = new THREE.BufferGeometry();
      const sp = new Float32Array(2600 * 3);
      for (let i = 0; i < 2600; i++) {
        const r = 35 + Math.random() * 90, th = Math.random() * Math.PI * 2, ph = Math.acos(2 * Math.random() - 1);
        sp[i*3] = r * Math.sin(ph) * Math.cos(th); sp[i*3+1] = r * Math.cos(ph); sp[i*3+2] = r * Math.sin(ph) * Math.sin(th);
      }
      starGeo.setAttribute('position', new THREE.BufferAttribute(sp, 3));
      const stars = new THREE.Points(starGeo, new THREE.PointsMaterial({ color: 0x7dd3fc, size: 0.28, transparent: true, opacity: 0.88 }));
      envGroup.add(stars);
      const planet = new THREE.Mesh(new THREE.SphereGeometry(8, 32, 32), new THREE.MeshBasicMaterial({ color: 0x1d4ed8, wireframe: true, transparent: true, opacity: 0.24 }));
      planet.position.set(-18, 9, -32); envGroup.add(planet);
      const grid = new THREE.GridHelper(60, 60, 0x38bdf8, 0x0f172a);
      grid.position.y = -0.25; envGroup.add(grid);
      animEnvFn = (t) => { planet.rotation.y = t * 0.05; stars.rotation.y = t * 0.004; };
    }

    // =========================================================================
    // 3. MULTI-WINDOW KOKPIT (3 NEZÁVISLÉ PLOCHY + DOCK + KLÁVESNICE + IMAX)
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

    // Všechny 3 hlavní plochy mají jednotný poměr 16:10 (1440x960), takže libovolná aplikace běží na jakékoliv ploše!
    const leftPanel   = createPanel('left',   1440, 960, 2.95, 1.97, 5.2, -2.85, 1.80, -3.15,  0.62);
    const centerPanel = createPanel('center', 1440, 960, 3.60, 2.40, 5.5,  0.00, 1.85, -3.65,  0.00);
    const rightPanel  = createPanel('right',  1440, 960, 2.95, 1.97, 5.2,  2.85, 1.80, -3.15, -0.62);
    const dockPanel   = createPanel('dock',   1500, 240, 3.00, 0.48, 4.5,  0.00, 0.34, -2.55,  0.00, -0.45);
    const kbPanel     = createPanel('kb',     1400, 620, 2.70, 1.20, 4.0,  0.00, 0.85, -2.15,  0.00, -0.35);
    kbPanel.mesh.visible = false;

    const videoEl = document.getElementById('vr-video');
    const audioEl = document.getElementById('vr-audio');
    const videoTex = new THREE.VideoTexture(videoEl);
    const imaxMesh = new THREE.Mesh(makeCurvedGeo(7.0, 3.9, 6.5), new THREE.MeshBasicMaterial({ map: videoTex }));
    imaxMesh.position.set(0, 2.2, -4.6);
    imaxMesh.visible = false;
    cockpitGroup.add(imaxMesh);

    const laserDot = new THREE.Mesh(new THREE.SphereGeometry(0.030, 16, 16), new THREE.MeshBasicMaterial({ color: 0x38bdf8 }));
    scene.add(laserDot);

    let stereoMode = !!CFG.stereo;
    let imaxMode = false;
    let kbVisible = false;
    let headYaw = 0, headPitch = 0;
    let gyroEnabled = false, gyroBaseAlpha = null;
    let cursorNDC = new THREE.Vector2(0, 0);

    // STAV VÍCE PLOCH (QUEST PRO MULTI-WINDOW MANAGER)
    let slots = { left: 'browser', center: 'home', right: 'ai' };
    let targetSlot = 'center'; // Kam se otevřou aplikace z Docku
    let BOOT = { files: [], config: {}, fleet_nodes: {}, users: [] };
    let PC_LIST = [];
    let APPS_CATALOG = [], APPS_INSTALLED = [];
    let currentBrowserUrl = 'https://cs.wikipedia.org/wiki/Umělá_inteligence';
    let browserData = { title: 'VR Prohlížeč', text: 'Klikněte na URL nebo záložku.', links: [] };
    let browserScroll = 0, filesFolderId = null, filesScroll = 0;
    let previewImg = new Image(), previewImgReady = false, previewImgName = '';
    let aiAnswer = 'Zapněte Mixed Reality kameru a klikněte na "👁️ Co vidím?" nebo se zeptejte hlasem / klávesnicí.';
    let activePcId = null, pcScreenImg = new Image(), pcScreenReady = false, pcLoopBusy = false, pcAutoStream = true;
    let calcExpr = '0', noteDraft = '', musicIdx = 0;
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

    function swapSlots(s1, s2) {
      const tmp = slots[s1]; slots[s1] = slots[s2]; slots[s2] = tmp;
      renderAllPanels();
    }

    function drawWindowBar(p, slotName, title) {
      const { ctx, cw, ch } = p;
      p.buttons = [];
      const isTarget = targetSlot === slotName;
      ctx.fillStyle = passthroughActive ? 'rgba(6, 11, 22, 0.84)' : '#060b16';
      ctx.fillRect(0, 0, cw, ch);
      ctx.strokeStyle = isTarget ? '#38bdf8' : 'rgba(148, 163, 184, 0.45)';
      ctx.lineWidth = isTarget ? 7 : 3;
      ctx.strokeRect(4, 4, cw - 8, ch - 8);

      ctx.fillStyle = isTarget ? '#0f223d' : '#0f172a';
      ctx.fillRect(8, 8, cw - 16, 74);
      ctx.fillStyle = isTarget ? '#38bdf8' : '#e2e8f0';
      ctx.font = 'bold 28px Inter, sans-serif';
      ctx.fillText(title, 26, 54);

      if (slotName !== 'left') addBtn(p, 'swl', cw - 410, 16, 120, 56, '◀ Vlevo', '#1e293b', '#cbd5e1', () => swapSlots(slotName, 'left'));
      if (slotName !== 'right') addBtn(p, 'swr', cw - 280, 16, 125, 56, 'Vpravo ▶', '#1e293b', '#cbd5e1', () => swapSlots(slotName, 'right'));
      addBtn(p, 'tgt', cw - 146, 16, 124, 56, isTarget ? '🎯 AKTIVNÍ' : '🎯 Vybrat', isTarget ? '#38bdf8' : '#1e293b', isTarget ? '#040711' : '#fff', () => { targetSlot = slotName; renderAllPanels(); });
    }

    function addBtn(p, key, x, y, w, h, label, bg, fg, onClick) {
      const { ctx } = p;
      const isHov = hoveredBtnKey === (p.name + ':' + key);
      ctx.fillStyle = isHov ? '#1d4ed8' : bg;
      ctx.beginPath();
      ctx.roundRect(x, y, w, h, 13);
      ctx.fill();
      ctx.strokeStyle = isHov ? '#ffffff' : 'rgba(56,189,248,0.45)';
      ctx.lineWidth = isHov ? 4 : 2;
      ctx.stroke();
      ctx.fillStyle = isHov ? '#ffffff' : fg;
      ctx.font = 'bold 21px Inter, sans-serif';
      ctx.fillText(label, x + 16, y + h / 2 + 7);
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
      lines.slice(skipLines, skipLines + maxLines).forEach((ln, idx) => ctx.fillText(ln, x, y + idx * lh));
    }

    function renderDockPanel() {
      const { ctx, cw, ch } = dockPanel;
      dockPanel.buttons = [];
      ctx.fillStyle = 'rgba(8, 13, 28, 0.94)';
      ctx.fillRect(0, 0, cw, ch);
      ctx.strokeStyle = 'rgba(56,189,248,0.65)';
      ctx.lineWidth = 4;
      ctx.strokeRect(4, 4, cw - 8, ch - 8);
      const items = [
        ['home', '🏠 Domů'], ['browser', '🌐 Web'], ['files', '📁 Soubory'],
        ['tv', '🍿 Kino'], ['mypc', '🖥️ PC'], ['ai', '🤖 AI'],
        ['notes', '📝 Pozn.'], ['music', '🎵 Hudba'], ['calc', '🧮 Kalk.'],
        ['settings', '⚙️ Nastav.']
      ];
      items.forEach(([id, lbl], i) => {
        const isOpen = Object.values(slots).includes(id);
        addBtn(dockPanel, 'dk_' + id, 18 + i * 147, 36, 138, 168, lbl, isOpen ? '#38bdf8' : '#16223b', isOpen ? '#040711' : '#f8fafc', () => {
          previewImgReady = false;
          slots[targetSlot] = id;
          if (id === 'browser' && !browserData.links.length) loadVrWeb(currentBrowserUrl);
          if (id === 'mypc') refreshPcStatus();
          renderAllPanels();
        });
      });
      dockPanel.tex.needsUpdate = true;
    }

    function renderAppIntoPanel(p, appId, slotName) {
      const { ctx } = p;
      if (appId === 'files' && previewImgReady && slotName === targetSlot) {
        drawWindowBar(p, slotName, '🖼️ FOTKA: ' + previewImgName.slice(0, 26));
        ctx.drawImage(previewImg, 40, 100, 1360, 740);
        addBtn(p, 'cls_img', 520, 864, 400, 72, '⬅️ Zavřít fotku', '#ef4444', '#fff', () => { previewImgReady = false; renderAllPanels(); });
        p.tex.needsUpdate = true;
        return;
      }

      if (appId === 'home') {
        drawWindowBar(p, slotName, '✨ HORIZON PRO OS');
        ctx.fillStyle = '#f8fafc'; ctx.font = 'bold 34px Inter, sans-serif';
        ctx.fillText(`Ahoj ${(BOOT.user || {}).display_name || 'Tomáši'} • FPS: ${currentFps}`, 36, 140);
        ctx.fillStyle = '#94a3b8'; ctx.font = '21px Inter, sans-serif';
        ctx.fillText(`Okno: ${slotName.toUpperCase()} • Klikni na aplikaci níže (otevře se v aktivním okně)`, 36, 180);

        addBtn(p, 'hm_mr', 36, 215, 670, 115, passthroughActive ? '📷 Passthrough MR: ZAPNUTO' : '📷 Zapnout Mixed Reality Kameru', passthroughActive ? '#10b981' : '#6366f1', '#fff', togglePassthrough);
        addBtn(p, 'hm_ai', 730, 215, 670, 115, '👁️ AI: Podívej se na kameru!', '#38bdf8', '#040711', askAiWithCamera);
        addBtn(p, 'hm_pc', 36, 350, 440, 115, '🖥️ Moje PC', '#16223b', '#34d399', () => { slots[slotName] = 'mypc'; refreshPcStatus(); renderAllPanels(); });
        addBtn(p, 'hm_br', 500, 350, 440, 115, '🌐 Prohlížeč', '#16223b', '#38bdf8', () => { slots[slotName] = 'browser'; loadVrWeb(currentBrowserUrl); renderAllPanels(); });
        addBtn(p, 'hm_tv', 964, 350, 436, 115, '🍿 IMAX Kino', '#16223b', '#f8fafc', () => { slots[slotName] = 'tv'; renderAllPanels(); });
        addBtn(p, 'hm_fl', 36, 485, 440, 115, '📁 Soubory', '#16223b', '#f8fafc', () => { slots[slotName] = 'files'; renderAllPanels(); });
        addBtn(p, 'hm_nt', 500, 485, 440, 115, '📝 Poznámky', '#16223b', '#f8fafc', () => { slots[slotName] = 'notes'; renderAllPanels(); });
        addBtn(p, 'hm_st', 964, 485, 436, 115, '📦 App Store', '#16223b', '#f8fafc', () => { slots[slotName] = 'store'; renderAllPanels(); });
        addBtn(p, 'hm_ms', 36, 620, 440, 115, '🎵 Hudba', '#16223b', '#f8fafc', () => { slots[slotName] = 'music'; renderAllPanels(); });
        addBtn(p, 'hm_cl', 500, 620, 440, 115, '🧮 Kalkulačka', '#16223b', '#f8fafc', () => { slots[slotName] = 'calc'; renderAllPanels(); });
        addBtn(p, 'hm_cf', 964, 620, 436, 115, '⚙️ Nastavení VR', '#16223b', '#fbbf24', () => { slots[slotName] = 'settings'; renderAllPanels(); });

        ctx.fillStyle = '#38bdf8'; ctx.font = 'bold 21px Inter, sans-serif';
        ctx.fillText('Připojená PC:', 36, 785);
        PC_LIST.slice(0, 2).forEach((pc, idx) => {
          addBtn(p, 'hpc_' + idx, 36 + idx * 690, 805, 670, 90, (pc.online ? '🟢 Ovládat: ' : '⚡ Zapnout WoL: ') + pc.pc_name, '#16223b', pc.online ? '#34d399' : '#fbbf24', () => {
            if (pc.online) { slots[slotName] = 'mypc'; activePcId = pc.agent_id; refreshPcFrame(); renderAllPanels(); }
            else fetch('/api/pc/wake', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: pc.agent_id }) });
          });
        });
      } else if (appId === 'browser') {
        drawWindowBar(p, slotName, '🌐 VR WEB PROHLÍŽEČ');
        addBtn(p, 'br_u', 28, 96, 1040, 60, '🔗 ' + currentBrowserUrl.slice(0, 52), '#0f172a', '#38bdf8', () => { kbTarget = 'browser'; kbText = ''; if (!kbVisible) toggleKb(); });
        addBtn(p, 'br_g', 1084, 96, 326, 60, '⌨️ Zadat URL', '#38bdf8', '#040711', () => { kbTarget = 'browser'; kbText = ''; if (!kbVisible) toggleKb(); });
        addBtn(p, 'b1', 28, 170, 220, 52, 'Wikipedia', '#1e293b', '#fff', () => loadVrWeb('https://cs.wikipedia.org/wiki/Hlavní_strana'));
        addBtn(p, 'b2', 260, 170, 220, 52, 'ČT24', '#1e293b', '#fff', () => loadVrWeb('https://ct24.ceskatelevize.cz'));
        addBtn(p, 'b3', 492, 170, 240, 52, 'HackerNews', '#1e293b', '#fff', () => loadVrWeb('https://news.ycombinator.com'));
        addBtn(p, 'bu', 970, 170, 210, 52, '⬆️ Nahoru', '#1e293b', '#38bdf8', () => { browserScroll = Math.max(0, browserScroll - 4); renderAllPanels(); });
        addBtn(p, 'bd', 1196, 170, 214, 52, '⬇️ Dolů', '#1e293b', '#38bdf8', () => { browserScroll += 4; renderAllPanels(); });

        ctx.fillStyle = '#f8fafc'; ctx.font = 'bold 26px Inter, sans-serif';
        ctx.fillText((browserData.title || '').slice(0, 60), 32, 268);
        ctx.fillStyle = '#cbd5e1'; ctx.font = '21px Inter, sans-serif';
        drawWrapped(ctx, browserData.text || '', 32, 314, 1370, 31, 11, browserScroll);
        let lx = 32, ly = 695;
        (browserData.links || []).slice(0, 6).forEach((lnk, i) => {
          addBtn(p, 'l_' + i, lx, ly, 678, 62, '↗ ' + (lnk.text || lnk.url).slice(0, 36), '#16223b', '#7dd3fc', () => loadVrWeb(lnk.url));
          if (i % 2 === 1) { lx = 32; ly += 76; } else lx = 730;
        });
      } else if (appId === 'files') {
        drawWindowBar(p, slotName, '📁 SOUBORY & FOTKY');
        addBtn(p, 'fu', 28, 96, 260, 54, '⬆️ Zpět', '#1e293b', '#38bdf8', () => {
          const cur = (BOOT.files || []).find(x => x.id === filesFolderId);
          filesFolderId = cur ? (cur.parent_id || null) : null; filesScroll = 0; renderAllPanels();
        });
        addBtn(p, 'fp', 940, 96, 220, 54, '◀ Předchozí', '#1e293b', '#fff', () => { filesScroll = Math.max(0, filesScroll - 10); renderAllPanels(); });
        addBtn(p, 'fn', 1180, 96, 230, 54, 'Další ▶', '#1e293b', '#fff', () => { filesScroll += 10; renderAllPanels(); });
        const items = (BOOT.files || []).filter(f => !f.trashed && (f.parent_id || null) === filesFolderId).slice(filesScroll, filesScroll + 10);
        let y = 172;
        items.forEach((f, idx) => {
          const x = (idx % 2 === 0) ? 28 : 730;
          if (idx > 0 && idx % 2 === 0) y += 110;
          const isDir = f.type === 'folder', isVid = /\.(mp4|webm|mov|mkv)$/i.test(f.name), isImg = /\.(png|jpg|jpeg|webp|gif)$/i.test(f.name);
          const ic = isDir ? '📁 ' : (isVid ? '🎬 ' : (isImg ? '🖼️ ' : '📄 '));
          addBtn(p, 'f_' + f.id, x, y, 680, 92, ic + f.name.slice(0, 34), '#16223b', isDir ? '#38bdf8' : '#f8fafc', () => {
            if (isDir) { filesFolderId = f.id; filesScroll = 0; renderAllPanels(); }
            else if (isVid) playVrMovie('/api/files/raw/' + encodeURIComponent(f.id));
            else if (isImg) { targetSlot = slotName; previewImgName = f.name; previewImg.onload = () => { previewImgReady = true; renderAllPanels(); }; previewImg.src = '/api/files/raw/' + encodeURIComponent(f.id); }
            else window.open('/api/files/raw/' + encodeURIComponent(f.id), '_blank');
          });
        });
      } else if (appId === 'tv') {
        drawWindowBar(p, slotName, '🍿 VAULTFLIX IMAX KINO');
        const vids = (BOOT.files || []).filter(f => !f.trashed && /\.(mp4|webm|mov|mkv)$/i.test(f.name));
        if (!vids.length) { ctx.fillStyle = '#94a3b8'; ctx.font = '26px Inter, sans-serif'; ctx.fillText('V cloudu zatím není žádné video.', 40, 180); }
        else vids.slice(0, 7).forEach((v, idx) => addBtn(p, 'v_' + v.id, 32, 102 + idx * 100, 1376, 86, '▶ 100" IMAX: ' + v.name, '#16223b', '#38bdf8', () => playVrMovie('/api/files/raw/' + encodeURIComponent(v.id))));
      } else if (appId === 'mypc') {
        drawWindowBar(p, slotName, '🖥️ MOJE PC (TEAMVIEWER)');
        if (!activePcId && PC_LIST.length) { const onl = PC_LIST.find(x => x.online); if (onl) activePcId = onl.agent_id; }
        if (pcScreenReady) {
          ctx.drawImage(pcScreenImg, 28, 96, 1384, 750);
          p.buttons.push({
            key: p.name + ':pcscr', x: 28, y: 96, w: 1384, h: 750,
            onClick: (cx, cy) => fetch('/api/pc/input', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activePcId, cmd: 'mouse_click', x_pct: (cx - 28) / 1384, y_pct: (cy - 96) / 750, button: 'left' }) })
          });
          addBtn(p, 'ps', 28, 866, 300, 68, pcAutoStream ? '⏸️ Živě: ZAP' : '▶️ Živě: VYP', pcAutoStream ? '#10b981' : '#1e293b', '#040711', () => { pcAutoStream = !pcAutoStream; renderAllPanels(); });
          addBtn(p, 'pi', 344, 866, 390, 68, '🎬 Na 100" IMAX', '#38bdf8', '#040711', () => { imaxMesh.material.map = p.tex; imaxMesh.material.needsUpdate = true; toggleImax(); });
          addBtn(p, 'pk', 750, 866, 330, 68, '⌨️ Klávesnice PC', '#6366f1', '#fff', () => { kbTarget = 'pc_text'; kbText = ''; if (!kbVisible) toggleKb(); });
          addBtn(p, 'pw', 1096, 866, 314, 68, '🪟 Win Klávesa', '#1e293b', '#fff', () => fetch('/api/pc/input', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activePcId, cmd: 'key_combo', combo: 'win' }) }));
        } else {
          ctx.fillStyle = '#94a3b8'; ctx.font = '25px Inter, sans-serif';
          ctx.fillText(activePcId ? 'Připojuji živou plochu PC...' : 'Žádné PC není online.', 40, 180);
          PC_LIST.forEach((pc, i) => addBtn(p, 'pl_' + i, 40, 220 + i * 98, 700, 82, (pc.online ? '🟢 ' : '⚡ Zapnout WoL: ') + pc.pc_name, '#16223b', '#fff', () => {
            if (pc.online) { activePcId = pc.agent_id; refreshPcFrame(); }
            else fetch('/api/pc/wake', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: pc.agent_id }) });
          }));
        }
      } else if (appId === 'ai') {
        drawWindowBar(p, slotName, '🤖 VAULTAI + VIDĚNÍ KAMERY');
        addBtn(p, 'ai_cam', 28, 98, 460, 74, '👁️ AI: Co vidím? (Kamera)', '#10b981', '#040711', askAiWithCamera);
        addBtn(p, 'ai_mic', 504, 98, 360, 74, '🎤 Hlasový dotaz', '#6366f1', '#fff', startVrVoice);
        addBtn(p, 'ai_k', 880, 98, 340, 74, '⌨️ Napsat dotaz', '#38bdf8', '#040711', () => { kbTarget = 'ai'; kbText = ''; if (!kbVisible) toggleKb(); });
        addBtn(p, 'ai_sp', 1236, 98, 174, 74, '🔊 Číst', '#1e293b', '#fff', () => speakText(aiAnswer));
        ctx.fillStyle = '#e2e8f0'; ctx.font = '23px Inter, sans-serif';
        drawWrapped(ctx, aiAnswer, 36, 220, 1360, 34, 20);
      } else if (appId === 'notes') {
        drawWindowBar(p, slotName, '📝 3D POZNÁMKY (VAULTDOCS)');
        addBtn(p, 'nt_add', 28, 98, 1384, 68, '⌨️ Napsat novou poznámku do cloudu', '#38bdf8', '#040711', () => { kbTarget = 'note'; kbText = ''; if (!kbVisible) toggleKb(); });
        (BOOT.docs_notes || []).slice(0, 6).forEach((d, i) => {
          ctx.fillStyle = '#16223b'; ctx.fillRect(28, 188 + i * 115, 1384, 98);
          ctx.fillStyle = '#38bdf8'; ctx.font = 'bold 23px Inter, sans-serif'; ctx.fillText(d.title || 'Poznámka', 48, 226 + i * 115);
          ctx.fillStyle = '#cbd5e1'; ctx.font = '19px Inter, sans-serif'; ctx.fillText((d.content || '').slice(0, 85), 48, 264 + i * 115);
        });
      } else if (appId === 'music') {
        drawWindowBar(p, slotName, '🎵 VAULTBEATS 3D HUDBA');
        const tracks = (BOOT.files || []).filter(f => !f.trashed && /\.(mp3|wav|flac|ogg|m4a)$/i.test(f.name));
        addBtn(p, 'ms_pp', 28, 98, 440, 74, audioEl.paused ? '▶️ Přehrát' : '⏸️ Pauza', '#38bdf8', '#040711', () => {
          if (audioEl.src) { if (audioEl.paused) audioEl.play(); else audioEl.pause(); } else if (tracks.length) { audioEl.src = '/api/files/raw/' + tracks[0].id; audioEl.play(); }
          renderAllPanels();
        });
        addBtn(p, 'ms_nx', 488, 98, 440, 74, '⏭️ Další skladba', '#1e293b', '#fff', () => {
          if (!tracks.length) return; musicIdx = (musicIdx + 1) % tracks.length; audioEl.src = '/api/files/raw/' + tracks[musicIdx].id; audioEl.play(); renderAllPanels();
        });
        tracks.slice(0, 6).forEach((t, i) => addBtn(p, 'tr_' + i, 28, 194 + i * 96, 1384, 82, '🎵 ' + t.name, '#16223b', '#f8fafc', () => { musicIdx = i; audioEl.src = '/api/files/raw/' + t.id; audioEl.play(); renderAllPanels(); }));
      } else if (appId === 'calc') {
        drawWindowBar(p, slotName, '🧮 3D KALKULAČKA');
        ctx.fillStyle = '#0f172a'; ctx.fillRect(40, 106, 1360, 100);
        ctx.fillStyle = '#38bdf8'; ctx.font = 'bold 48px monospace'; ctx.fillText(calcExpr, 64, 174);
        const keys = [['7','8','9','/'], ['4','5','6','*'], ['1','2','3','-'], ['C','0','=','+']];
        keys.forEach((row, r) => row.forEach((k, c) => {
          addBtn(p, `cl_${r}_${c}`, 40 + c * 344, 226 + r * 150, 326, 132, k, k === '=' ? '#10b981' : (k === 'C' ? '#ef4444' : '#16223b'), '#fff', () => {
            if (k === 'C') calcExpr = '0';
            else if (k === '=') { try { calcExpr = String(Function('"use strict";return (' + calcExpr + ')')()); } catch { calcExpr = 'Chyba'; } }
            else calcExpr = (calcExpr === '0' || calcExpr === 'Chyba') ? k : calcExpr + k;
            renderAllPanels();
          });
        }));
      } else if (appId === 'store') {
        drawWindowBar(p, slotName, '📦 1-CLICK APP STORE');
        const list = [{id:'pihole', name:'🛡️ Pi-hole AdBlock'}, {id:'qbittorrent', name:'⚡ qBittorrent'}, {id:'homeassistant', name:'🏠 Home Assistant'}, {id:'minecraft', name:'⛏️ Minecraft Server'}, {id:'ollama', name:'🧠 Ollama AI'}];
        list.forEach((a, i) => {
          const on = APPS_INSTALLED.includes(a.id);
          addBtn(p, 'as_' + a.id, 36, 106 + i * 116, 1368, 96, `${a.name} — ${on ? '✅ SPUŠTĚNO' : '⚡ Spustit'}`, on ? '#065f46' : '#16223b', '#fff', async () => {
            const r = await (await fetch('/api/apps/toggle', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ app_id: a.id }) })).json();
            APPS_INSTALLED = r.installed || []; renderAllPanels();
          });
        });
      } else if (appId === 'settings') {
        drawWindowBar(p, slotName, '⚙️ NASTAVENÍ VR, POZADÍ & OPTIKY');
        addBtn(p, 'si1', 36, 100, 420, 74, 'IPD - (Užší)', '#16223b', '#fff', () => saveVrCfg({ ipd: Math.max(0.052, (CFG.ipd||0.064) - 0.002) }));
        addBtn(p, 'si2', 476, 100, 488, 74, `IPD: ${Math.round((CFG.ipd||0.064)*1000)} mm`, '#0f172a', '#38bdf8', () => {});
        addBtn(p, 'si3', 984, 100, 420, 74, 'IPD + (Širší)', '#16223b', '#fff', () => saveVrCfg({ ipd: Math.min(0.078, (CFG.ipd||0.064) + 0.002) }));

        addBtn(p, 'sf1', 36, 190, 420, 74, 'FOV -', '#16223b', '#fff', () => saveVrCfg({ fov: Math.max(60, (CFG.fov||78) - 4) }));
        addBtn(p, 'sf2', 476, 190, 488, 74, `Zorné pole: ${CFG.fov||78}°`, '#0f172a', '#38bdf8', () => {});
        addBtn(p, 'sf3', 984, 190, 420, 74, 'FOV +', '#16223b', '#fff', () => saveVrCfg({ fov: Math.min(110, (CFG.fov||78) + 4) }));

        addBtn(p, 'sd1', 36, 280, 420, 74, 'Přiblížit okna', '#16223b', '#fff', () => saveVrCfg({ dist: Math.max(2.2, (CFG.dist||3.6) - 0.3) }));
        addBtn(p, 'sd2', 476, 280, 488, 74, `Vzdálenost: ${(CFG.dist||3.6).toFixed(1)} m`, '#0f172a', '#38bdf8', () => {});
        addBtn(p, 'sd3', 984, 280, 420, 74, 'Oddálit okna', '#16223b', '#fff', () => saveVrCfg({ dist: Math.min(5.8, (CFG.dist||3.6) + 0.3) }));

        addBtn(p, 'sdw', 36, 374, 675, 78, CFG.dwell ? '👁️ Dwell-Click: ZAPNUTO' : '👁️ Dwell-Click: VYPNUTO', CFG.dwell ? '#10b981' : '#1e293b', '#040711', () => saveVrCfg({ dwell: !CFG.dwell }));
        addBtn(p, 'spr', 729, 374, 675, 78, `⚡ Akcelerace: ${CFG.pixel_ratio||1.5}x`, '#6366f1', '#fff', () => saveVrCfg({ pixel_ratio: CFG.pixel_ratio===1?1.5:(CFG.pixel_ratio===1.5?2:1) }));

        ctx.fillStyle = '#38bdf8'; ctx.font = 'bold 24px Inter, sans-serif'; ctx.fillText('Pozadí / Prostředí (včetně Mixed Reality):', 36, 502);
        const envs = [['passthrough','📷 Passthrough Kamera'],['space','🛸 Vesmír'],['cyber','🌃 Neon'],['cinema','🎥 Kinosál'],['aurora','🏔️ Polární záře'],['oled','⚫ OLED Max FPS']];
        envs.forEach(([eid, elbl], i) => {
          const x = 36 + (i % 3) * 462, y = 526 + Math.floor(i / 3) * 96;
          addBtn(p, 'ev_' + eid, x, y, 444, 80, elbl, CFG.env === eid ? '#38bdf8' : '#16223b', CFG.env === eid ? '#040711' : '#f8fafc', () => saveVrCfg({ env: eid }));
        });
      }
      p.tex.needsUpdate = true;
    }

    function renderKbPanel() {
      drawWindowBar(kbPanel, 'kb', '⌨️ 3D VIRTUÁLNÍ KLÁVESNICE (' + kbTarget.toUpperCase() + ')');
      const { ctx } = kbPanel;
      ctx.fillStyle = '#0f172a'; ctx.fillRect(30, 96, 1340, 66);
      ctx.fillStyle = '#38bdf8'; ctx.font = 'bold 30px monospace';
      ctx.fillText(kbText + '_', 48, 140);
      const rows = ['1234567890./:', 'qwertyuiop-_', 'asdfghjkl@?', 'zxcvbnm '];
      rows.forEach((r, ri) => {
        for (let ci = 0; ci < r.length; ci++) {
          const ch = r[ci], w = ch === ' ' ? 220 : 86;
          addBtn(kbPanel, `k_${ri}_${ci}`, 30 + ci * 94, 182 + ri * 94, w, 82, ch === ' ' ? 'MEZERA' : ch.toUpperCase(), '#16223b', '#f8fafc', () => { kbText += ch; renderKbPanel(); });
        }
      });
      addBtn(kbPanel, 'k_del', 1020, 464, 160, 82, '⌫ SMAZAT', '#ef4444', '#fff', () => { kbText = kbText.slice(0, -1); renderKbPanel(); });
      addBtn(kbPanel, 'k_ok', 1200, 464, 170, 82, '✅ ODESLAT', '#10b981', '#040711', () => submitKb());
      kbPanel.tex.needsUpdate = true;
    }

    function renderAllPanels() {
      renderAppIntoPanel(leftPanel, slots.left, 'left');
      renderAppIntoPanel(centerPanel, slots.center, 'center');
      renderAppIntoPanel(rightPanel, slots.right, 'right');
      renderDockPanel();
      if (kbVisible) renderKbPanel();
    }

    // =========================================================================
    // 5. AKCE, AI KAMERA VISION & WEBSOCKET SYNC (/vr-remote)
    // =========================================================================
    function speakText(txt) {
      if (!txt || !window.speechSynthesis) return;
      window.speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(txt.replace(/[*#`]/g, ''));
      u.lang = 'cs-CZ';
      window.speechSynthesis.speak(u);
    }

    async function askAiWithCamera(customPrompt = '') {
      if (!passthroughActive) {
        const ok = await startPassthroughCamera();
        if (ok) await new Promise(r => setTimeout(r, 500));
      }
      const b64 = grabCameraB64();
      slots.right = 'ai';
      aiAnswer = b64 ? '👁️ Analyzuji obraz z vaší kamery...' : 'Kamera není zapnutá — odpovídám jen na textový dotaz...';
      renderAllPanels();

      const d = await (await fetch('/api/astra/analyze', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({
          image_b64: b64, mode: 'memory',
          prompt: customPrompt || 'Podívej se na to, co právě vidím přes kameru ve VR brýlích, popiš to a poraď mi nebo pomoz!'
        })
      })).json();
      aiAnswer = `[${d.provider}]\n\n${d.answer}`;
      renderAllPanels();
      speakText(d.answer);
    }

    function startVrVoice() {
      const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SR) { alert('Hlasové zadávání není v tomto prohlížeči podporováno.'); return; }
      const rec = new SR(); rec.lang = 'cs-CZ';
      rec.onresult = (e) => askAiWithCamera(e.results[0][0].transcript);
      rec.start();
    }

    async function saveVrCfg(partial) {
      applyVisualSettings(partial);
      fetch('/api/vr/settings', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(partial) }).catch(()=>{});
    }
    async function loadSystemData() {
      const b = await fetch('/api/bootstrap'); if (b.ok) BOOT = await b.json();
      await refreshPcStatus();
      await buildEnvironment(CFG.env || 'space');
      renderAllPanels();
    }
    async function refreshPcStatus() { const r = await fetch('/api/pc/status'); if (r.ok) PC_LIST = (await r.json()).agents || []; }
    async function refreshPcFrame() {
      if (!activePcId || pcLoopBusy) return; pcLoopBusy = true;
      try {
        const d = await (await fetch('/api/pc/screenshot', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activePcId }) })).json();
        if (d.ok && d.b64) {
          pcScreenImg.onload = () => { pcScreenReady = true; if (Object.values(slots).includes('mypc')) renderAllPanels(); };
          pcScreenImg.src = 'data:image/jpeg;base64,' + d.b64;
        }
      } finally { pcLoopBusy = false; }
    }
    setInterval(() => { if (Object.values(slots).includes('mypc') && pcAutoStream && activePcId) refreshPcFrame(); }, 180);

    async function loadVrWeb(url) {
      if (!url.startsWith('http')) url = 'https://cs.wikipedia.org/w/index.php?search=' + encodeURIComponent(url);
      currentBrowserUrl = url; browserScroll = 0;
      browserData = { title: 'Načítám...', text: 'Stahuji web...', links: [] }; renderAllPanels();
      browserData = await (await fetch('/api/vr/web-proxy?url=' + encodeURIComponent(url))).json();
      renderAllPanels();
    }
    async function submitKb(overrideTxt) {
      const txt = (overrideTxt || kbText).trim();
      if (!overrideTxt) toggleKb();
      if (!txt) return;
      if (kbTarget === 'browser' || txt.startsWith('http')) { slots[targetSlot] = 'browser'; loadVrWeb(txt); }
      else if (kbTarget === 'note') {
        await fetch('/api/docs/save', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ title: 'VR Poznámka', content: txt }) });
        await loadSystemData();
      } else if (kbTarget === 'pc_text' && activePcId) {
        await fetch('/api/pc/input', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activePcId, cmd: 'key_text', text: txt }) });
      } else {
        askAiWithCamera(txt);
      }
    }
    function playVrMovie(url) { imaxMesh.material.map = videoTex; imaxMesh.material.needsUpdate = true; videoEl.src = url; videoEl.play(); if (!imaxMode) toggleImax(); }
    function toggleStereo(force) {
      stereoMode = (typeof force === 'boolean') ? force : !stereoMode;
      document.getElementById('btn-stereo').classList.toggle('on', stereoMode);
      document.getElementById('vr-divider').style.display = stereoMode ? 'block' : 'none';
      if (stereoMode && document.documentElement.requestFullscreen) document.documentElement.requestFullscreen().catch(()=>{});
    }
    function toggleImax() {
      imaxMode = !imaxMode; document.getElementById('btn-imax').classList.toggle('on', imaxMode);
      imaxMesh.visible = imaxMode; centerPanel.mesh.visible = !imaxMode;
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
        if (e.alpha === null) return; if (gyroBaseAlpha === null) gyroBaseAlpha = e.alpha;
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
        else if (msg.type === 'back') { if (imaxMode) toggleImax(); else { slots[targetSlot] = 'home'; renderAllPanels(); } }
        else if (msg.type === 'recenter') recenterHead();
        else if (msg.type === 'scroll') { browserScroll = Math.max(0, browserScroll + (d.dy > 0 ? 3 : -3)); renderAllPanels(); }
        else if (msg.type === 'app') { slots[targetSlot] = d.app; if (d.app === 'browser') loadVrWeb(currentBrowserUrl); if (d.app === 'mypc') refreshPcStatus(); renderAllPanels(); }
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
      const ndc = (stereoMode && gyroEnabled) ? new THREE.Vector2(0, 0) : cursorNDC;
      camMono.aspect = window.innerWidth / window.innerHeight;
      camMono.updateMatrixWorld();
      raycaster.setFromCamera(ndc, camMono);
      const hits = raycaster.intersectObjects(interactiveMeshes.filter(m => m.visible));
      return hits.length ? hits[0] : null;
    }

    function triggerCursorClick() {
      if (imaxMode && !Object.values(slots).includes('mypc')) { if (videoEl.paused) videoEl.play(); else videoEl.pause(); return; }
      const hit = getPointerHit(); if (!hit) return;
      const p = hit.object.userData, cx = hit.uv.x * p.cw, cy = (1 - hit.uv.y) * p.ch;
      for (const b of p.buttons) {
        if (cx >= b.x && cx <= b.x + b.w && cy >= b.y && cy <= b.y + b.h) {
          dwellCooldownUntil = performance.now() + 900;
          b.onClick(cx, cy); break;
        }
      }
    }

    renderer.domElement.addEventListener('mousemove', (e) => {
      cursorNDC.x = (e.clientX / window.innerWidth) * 2 - 1;
      cursorNDC.y = -(e.clientY / window.innerHeight) * 2 + 1;
    });
    renderer.domElement.addEventListener('click', triggerCursorClick);

    window.addEventListener('keydown', (e) => {
      if (Object.values(slots).includes('mypc') && activePcId && !kbVisible) {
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
      headYaw -= rx * 0.032; headPitch = Math.max(-1.1, Math.min(1.1, headPitch - ry * 0.024));
      const edge = (i) => gp.buttons[i] && gp.buttons[i].pressed && !prevBtn[i];
      if (edge(0)) triggerCursorClick();
      if (edge(1)) { if (imaxMode) toggleImax(); else recenterHead(); }
      if (edge(2)) toggleKb();
      if (edge(3)) toggleImax();
      if (edge(4) && !videoEl.paused) videoEl.currentTime = Math.max(0, videoEl.currentTime - 10);
      if (edge(5) && !videoEl.paused) videoEl.currentTime += 10;
      if (edge(9)) toggleStereo();
      gp.buttons.forEach((b, i) => prevBtn[i] = b.pressed);
    }

    renderer.setAnimationLoop((now) => {
      fpsCounter++;
      if (now - lastFpsTs >= 1000) { currentFps = fpsCounter; fpsCounter = 0; lastFpsTs = now; }
      animEnvFn(now * 0.001);
      pollXbox();

      if (!renderer.xr.isPresenting) {
        cameraRig.rotation.order = 'YXZ'; cameraRig.rotation.y = headYaw; cameraRig.rotation.x = headPitch;
      }

      const hit = getPointerHit();
      if (hit) {
        laserDot.position.copy(hit.point);
        const p = hit.object.userData, cx = hit.uv.x * p.cw, cy = (1 - hit.uv.y) * p.ch;
        const foundBtn = p.buttons.find(b => cx >= b.x && cx <= b.x + b.w && cy >= b.y && cy <= b.y + b.h);
        const newKey = foundBtn ? foundBtn.key : null;
        if (newKey !== hoveredBtnKey) { hoveredBtnKey = newKey; hoverStartTs = now; renderAllPanels(); }
        else if (CFG.dwell && foundBtn && now > dwellCooldownUntil && (now - hoverStartTs) > 1100) {
          reticleMat.color.setHex(0x10b981); dwellCooldownUntil = now + 1300; foundBtn.onClick(cx, cy);
        } else reticleMat.color.setHex(foundBtn ? 0xf59e0b : 0x38bdf8);
      } else {
        raycaster.ray.at(3.4, laserDot.position);
        if (hoveredBtnKey !== null) { hoveredBtnKey = null; renderAllPanels(); }
        reticleMat.color.setHex(0x38bdf8);
      }

      const w = window.innerWidth, h = window.innerHeight;
      if (renderer.xr.isPresenting) renderer.render(scene, camMono);
      else if (stereoMode) {
        renderer.setScissorTest(true);
        renderer.setViewport(0, 0, w / 2, h); renderer.setScissor(0, 0, w / 2, h);
        camL.aspect = (w / 2) / h; camL.updateProjectionMatrix(); renderer.render(scene, camL);
        renderer.setViewport(w / 2, 0, w / 2, h); renderer.setScissor(w / 2, 0, w / 2, h);
        camR.aspect = (w / 2) / h; camR.updateProjectionMatrix(); renderer.render(scene, camR);
      } else {
        renderer.setScissorTest(false); renderer.setViewport(0, 0, w, h);
        camMono.aspect = w / h; camMono.updateProjectionMatrix(); renderer.render(scene, camMono);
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
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 VaultGrid-VR/3.4"})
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
