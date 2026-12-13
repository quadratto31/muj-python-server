import html
import json
from typing import Dict, Any
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app._vr_env import VR_ENV_AND_HANDS_JS
from app.vr_backend import DEFAULT_HORIZON_STATE

VR_OS_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <link rel="manifest" href="/manifest.json">
  <title>__INSTANCE__ — VaultGrid Horizon OS Pro</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
  <script src="https://cdn.jsdelivr.net/npm/three@0.147.0/build/three.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/three@0.147.0/examples/js/renderers/CSS3DRenderer.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/@mediapipe/hands@0.4.1675469240/hands.js" crossorigin="anonymous"></script>
  <style>
    * { box-sizing: border-box; }
    html, body {
      margin: 0; width: 100%; height: 100%; overflow: hidden;
      background: #02050c; color: #f8fafc;
      font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }
    #gl-layer { position: fixed; inset: 0; z-index: 1; pointer-events: none; }
    #css-layer-l { position: fixed; top: 0; left: 0; width: 100vw; height: 100vh; z-index: 2; pointer-events: none; }
    #css-layer-r { position: fixed; top: 0; left: 50vw; width: 50vw; height: 100vh; z-index: 2; pointer-events: none; display: none; }
    #vr-divider { display: none; position: fixed; top: 0; bottom: 0; left: 50%; width: 2px; background: rgba(56,189,248,0.55); z-index: 50; pointer-events: none; }

    /* HORNÍ KOMPAKTNÍ LIŠTA */
    #hud {
      position: fixed; top: 10px; left: 50%; transform: translateX(-50%); z-index: 200;
      display: flex; gap: 6px; flex-wrap: wrap; justify-content: center;
      background: rgba(10, 16, 30, 0.72); backdrop-filter: blur(24px) saturate(180%);
      -webkit-backdrop-filter: blur(24px) saturate(180%);
      border: 1px solid rgba(255,255,255,0.18); border-radius: 99px; padding: 6px 12px;
      box-shadow: 0 12px 32px rgba(0,0,0,0.5); transition: opacity 0.25s; max-width: 96vw;
    }
    .hbtn {
      padding: 6px 11px; border-radius: 99px; border: 1px solid rgba(255,255,255,0.14);
      background: rgba(255,255,255,0.08); color: #f8fafc; font-size: 11.5px; font-weight: 600;
      cursor: pointer; text-decoration: none; white-space: nowrap; transition: 0.14s;
    }
    .hbtn:hover { background: rgba(255,255,255,0.18); }
    .hbtn.on { background: #38bdf8; color: #040711; border-color: #38bdf8; }

    /* APPLE LIQUID GLASS 3D OKNA */
    .vg-win {
      width: 780px; height: 520px; pointer-events: auto;
      display: flex; flex-direction: column;
      background: rgba(15, 23, 42, 0.58);
      backdrop-filter: blur(34px) saturate(190%);
      -webkit-backdrop-filter: blur(34px) saturate(190%);
      border: 1.5px solid rgba(255, 255, 255, 0.24);
      border-radius: 26px;
      box-shadow: 0 28px 70px rgba(0,0,0,0.62), inset 0 1px 0 rgba(255,255,255,0.32);
      overflow: hidden; color: #f8fafc;
    }
    .vg-win.dock-win { width: 880px; height: 92px; border-radius: 99px; flex-direction: row; align-items: center; justify-content: space-around; padding: 0 18px; }
    .vg-win.oobe-win { width: 720px; height: 540px; }

    .vg-whead {
      height: 48px; padding: 0 16px; display: flex; align-items: center; justify-content: space-between;
      background: rgba(255,255,255,0.06); border-bottom: 1px solid rgba(255,255,255,0.12);
      flex-shrink: 0; cursor: grab;
    }
    .vg-whead:active { cursor: grabbing; }
    .vg-wtitle { font-weight: 700; font-size: 14px; display: flex; align-items: center; gap: 8px; }
    .vg-wctrls { display: flex; gap: 6px; align-items: center; }
    .wbtn {
      padding: 4px 9px; border-radius: 8px; border: 1px solid rgba(255,255,255,0.16);
      background: rgba(255,255,255,0.09); color: #fff; font-size: 12px; font-weight: 600; cursor: pointer;
    }
    .wbtn:hover, .wbtn.vg-hover { background: #38bdf8; color: #040711; border-color: #38bdf8; }
    .wbtn.red:hover { background: #ef4444; color: #fff; border-color: #ef4444; }

    .vg-wbody { flex: 1; padding: 16px; overflow-y: auto; font-size: 13.5px; position: relative; }
    .vg-grab-bar {
      height: 22px; display: grid; place-items: center; cursor: grab; flex-shrink: 0;
      background: rgba(255,255,255,0.02);
    }
    .vg-grab-pill {
      width: 140px; height: 5px; border-radius: 99px; background: rgba(255,255,255,0.45);
      transition: 0.15s;
    }
    .vg-grab-bar:hover .vg-grab-pill { width: 190px; background: #38bdf8; }

    /* OVLÁDACÍ PRVKY UVNITŘ LIQUID GLASS */
    .g-btn {
      display: inline-flex; align-items: center; justify-content: center; gap: 6px;
      padding: 10px 15px; border-radius: 13px; border: 1px solid rgba(255,255,255,0.18);
      background: rgba(255,255,255,0.10); color: #fff; font-size: 13px; font-weight: 600;
      cursor: pointer; text-decoration: none; transition: 0.14s;
    }
    .g-btn:hover, .g-btn.vg-hover { background: rgba(56,189,248,0.28); border-color: #38bdf8; transform: scale(1.02); }
    .g-btn.pri { background: linear-gradient(135deg, #38bdf8, #6366f1); border: none; }
    .g-btn.ok { background: rgba(16,185,129,0.25); border-color: rgba(16,185,129,0.55); color: #6ee7b7; }
    .g-inp, .g-sel {
      width: 100%; padding: 10px 13px; border-radius: 12px;
      border: 1px solid rgba(255,255,255,0.2); background: rgba(4, 7, 17, 0.55);
      color: #fff; font-size: 13.5px; outline: none;
    }
    .g-inp:focus { border-color: #38bdf8; }
    .g-grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
    .g-grid3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
    .g-card {
      padding: 13px; border-radius: 16px; background: rgba(255,255,255,0.06);
      border: 1px solid rgba(255,255,255,0.14); cursor: pointer; transition: 0.14s;
    }
    .g-card:hover, .g-card.vg-hover { border-color: #38bdf8; background: rgba(56,189,248,0.16); transform: translateY(-2px); }

    .dock-ic {
      width: 60px; height: 60px; border-radius: 18px; display: flex; flex-direction: column;
      align-items: center; justify-content: center; gap: 2px; cursor: pointer;
      background: rgba(255,255,255,0.09); border: 1px solid rgba(255,255,255,0.16);
      font-size: 22px; transition: 0.15s; color: #fff;
    }
    .dock-ic span { font-size: 10px; font-weight: 600; }
    .dock-ic:hover, .dock-ic.vg-hover { transform: translateY(-6px) scale(1.1); background: rgba(56,189,248,0.3); border-color: #38bdf8; }

    /* VIRTUÁLNÍ LASEROVÝ KURZOR PRO RUKU / XBOX / DWELL */
    #vr-pointer {
      position: fixed; width: 22px; height: 22px; border-radius: 50%;
      border: 3px solid #38bdf8; background: rgba(56,189,248,0.28);
      box-shadow: 0 0 18px rgba(56,189,248,0.85); pointer-events: none; z-index: 300;
      transform: translate(-50%, -50%); display: none; transition: transform 0.08s, border-color 0.1s;
    }
    #vr-pointer.pinch { border-color: #34d399; background: rgba(52,211,153,0.45); transform: translate(-50%, -50%) scale(0.78); }
    #status-bar {
      position: fixed; bottom: 10px; left: 50%; transform: translateX(-50%); z-index: 200;
      padding: 5px 14px; border-radius: 99px; background: rgba(10, 16, 30, 0.85);
      border: 1px solid rgba(255,255,255,0.16); font-size: 11.5px; color: #94a3b8;
      white-space: nowrap; pointer-events: none;
    }
  </style>
</head>
<body>
  <div id="hud">
    <button class="hbtn" id="btn-webxr" onclick="enterWebXR()" style="display:none; background:#10b981; color:#040711;">🥽 WebXR</button>
    <button class="hbtn" id="btn-hands" onclick="toggleHandTracking()">🖐️ Ovládání Rukou</button>
    <button class="hbtn" id="btn-pass" onclick="togglePassthrough()">📷 Passthrough MR</button>
    <button class="hbtn" id="btn-stereo" onclick="toggleStereo()">👓 VR Split</button>
    <button class="hbtn" id="btn-gyro" onclick="enableGyro()">🧭 Gyro</button>
    <button class="hbtn" onclick="recenterHead()">🎯 Centr</button>
    <button class="hbtn" onclick="askAiWithCamera()" style="background:#6366f1;">👁️ AI Kamera</button>
    <button class="hbtn" onclick="openOobeWizard()">✨ Průvodce</button>
    <a class="hbtn" href="/vr-remote" target="_blank">📱 Ovladač</a>
    <a class="hbtn" href="/">OMV</a>
  </div>

  <div id="gl-layer"></div>
  <div id="css-layer-l"></div>
  <div id="css-layer-r"></div>
  <div id="vr-divider"></div>
  <div id="vr-pointer"></div>
  <div id="status-bar">Horizon Pro OS • Chyťte okno za lištu a táhněte v 3D • Štípnutí prsty = Klik / Tahání</div>

  <video id="pass-video" autoplay playsinline muted style="display:none;"></video>
  <canvas id="pass-canvas" style="display:none;"></canvas>
  <audio id="vr-audio" crossorigin="anonymous" style="display:none;"></audio>

  <script>
    __VR_ENV_AND_HANDS_JS__

    // =========================================================================
    // 4. INICIALIZACE HORIZON OS (WEBGL + DUAL CSS3D LIQUID GLASS RENDERER)
    // =========================================================================
    let VR = __VR_STATE_JSON__;
    let LOGGED_IN = __LOGGED_IN__;
    let CUR_USER = __USER_JSON__;
    let BOOT = { files: [], config: {}, users: [], docs_notes: [] };
    let PC_LIST = [];

    const scene = new THREE.Scene();
    scene.add(envGroup);

    const glRenderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' });
    glRenderer.setSize(window.innerWidth, window.innerHeight);
    glRenderer.setPixelRatio(Math.min(window.devicePixelRatio, VR.pixel_ratio || 1.5));
    glRenderer.xr.enabled = true;
    document.getElementById('gl-layer').appendChild(glRenderer.domElement);

    const cssSceneL = new THREE.Scene();
    const cssSceneR = new THREE.Scene();
    const cssRendererL = new THREE.CSS3DRenderer();
    const cssRendererR = new THREE.CSS3DRenderer();
    cssRendererL.setSize(window.innerWidth, window.innerHeight);
    cssRendererR.setSize(window.innerWidth / 2, window.innerHeight);
    document.getElementById('css-layer-l').appendChild(cssRendererL.domElement);
    document.getElementById('css-layer-r').appendChild(cssRendererR.domElement);

    const cameraRig = new THREE.Group();
    cameraRig.position.set(0, 1.65, 0);
    scene.add(cameraRig);
    HandTracker.initSkeleton(cameraRig);

    const camMono = new THREE.PerspectiveCamera(VR.fov || 78, window.innerWidth / window.innerHeight, 0.1, 250);
    const camL = new THREE.PerspectiveCamera(VR.fov || 78, (window.innerWidth / 2) / window.innerHeight, 0.1, 250);
    const camR = new THREE.PerspectiveCamera(VR.fov || 78, (window.innerWidth / 2) / window.innerHeight, 0.1, 250);
    camL.position.x = -(VR.ipd || 0.064) / 2;
    camR.position.x = (VR.ipd || 0.064) / 2;
    cameraRig.add(camMono, camL, camR);

    const cockpitRoot = new THREE.Group();
    cssSceneL.add(cockpitRoot);
    const cockpitRootR = new THREE.Group();
    cssSceneR.add(cockpitRootR);

    let stereoMode = !!VR.stereo;
    let headYaw = 0, headPitch = 0, gyroEnabled = false, gyroBaseAlpha = null;
    let ptrX = window.innerWidth / 2, ptrY = window.innerHeight / 2;
    let pointerActive = false;

    if (navigator.xr) {
      navigator.xr.isSessionSupported('immersive-vr').then(ok => {
        if (ok) document.getElementById('btn-webxr').style.display = 'inline-flex';
      }).catch(() => {});
    }
    async function enterWebXR() {
      try {
        const s = await navigator.xr.requestSession('immersive-vr', { optionalFeatures: ['local-floor', 'hand-tracking'] });
        glRenderer.xr.setSession(s);
      } catch (e) { alert('WebXR: ' + e.message); }
    }

    // =========================================================================
    // 5. SPATIAL WINDOW MANAGER (POHYBLIVÁ 3D OKNA + DOCK + MIRROR PRO OBĚ OČI)
    // =========================================================================
    const WIN_OBJS = {}; // id -> { cfg, el, objL, objR }
    let dragState = null; // { id, startX, startY, origYaw, origPitch }
    let oobeObjL = null, oobeObjR = null, oobeStep = 1, oobePairCode = '';

    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }

    function placeObjInSphere(obj, yaw, pitch, dist, scale) {
      const cp = Math.cos(pitch);
      obj.position.set(
        -Math.sin(yaw) * cp * dist,
        1.65 + Math.sin(pitch) * dist,
        -Math.cos(yaw) * cp * dist
      );
      obj.lookAt(0, 1.65, 0);
      const s = 0.0032 * (scale || 1.0);
      obj.scale.set(s, s, s);
    }

    function syncAllWindowTransforms() {
      Object.values(WIN_OBJS).forEach(w => {
        if (w.cfg.minimized) { w.objL.visible = false; w.objR.visible = false; return; }
        w.objL.visible = true; w.objR.visible = stereoMode;
        placeObjInSphere(w.objL, w.cfg.yaw, w.cfg.pitch, w.cfg.dist, w.cfg.scale);
        placeObjInSphere(w.objR, w.cfg.yaw, w.cfg.pitch, w.cfg.dist, w.cfg.scale);
      });
      if (stereoMode) syncStereoMirrors();
    }

    function syncStereoMirrors() {
      if (!stereoMode) return;
      Object.values(WIN_OBJS).forEach(w => {
        if (w.elR && w.el && !w.el.querySelector('iframe')) {
          w.elR.innerHTML = w.el.innerHTML;
        }
      });
      if (oobeObjL && oobeObjR && oobeObjL.element && oobeObjR.element) {
        oobeObjR.element.innerHTML = oobeObjL.element.innerHTML;
      }
    }

    function createDock3D() {
      const el = document.createElement('div');
      el.className = 'vg-win dock-win';
      const dockApps = [
        ['home', '🏠', 'Domů'], ['browser', '🌐', 'YouTube'], ['mypc', '🖥️', 'Moje PC'],
        ['files', '📁', 'Soubory'], ['ai', '🤖', 'AI Kamera'], ['notes', '📝', 'Poznámky'],
        ['music', '🎵', 'Hudba'], ['apps', '📦', 'Apps'], ['settings', '⚙️', 'Nastavení']
      ];
      el.innerHTML = dockApps.map(([id, ic, lbl]) => `
        <div class="dock-ic" onclick="spawnOrFocusApp('${id}', '${lbl}')">${ic}<span>${lbl}</span></div>
      `).join('');
      const objL = new THREE.CSS3DObject(el);
      const elR = el.cloneNode(true);
      const objR = new THREE.CSS3DObject(elR);
      placeObjInSphere(objL, 0, -0.42, 2.55, 0.85);
      placeObjInSphere(objR, 0, -0.42, 2.55, 0.85);
      cockpitRoot.add(objL); cockpitRootR.add(objR);
    }

    function createSpatialWindow(cfg) {
      if (WIN_OBJS[cfg.id]) {
        WIN_OBJS[cfg.id].cfg = cfg;
        syncAllWindowTransforms();
        return WIN_OBJS[cfg.id];
      }
      const el = document.createElement('div');
      el.className = 'vg-win';
      el.id = 'win-' + cfg.id;
      el.innerHTML = `
        <div class="vg-whead" data-drag="${esc(cfg.id)}">
          <div class="vg-wtitle"><span>${esc(cfg.title)}</span></div>
          <div class="vg-wctrls">
            <button class="wbtn" onclick="nudgeWin('${esc(cfg.id)}', -0.4, 0)">Bliž</button>
            <button class="wbtn" onclick="nudgeWin('${esc(cfg.id)}', 0.4, 0)">Dál</button>
            <button class="wbtn" onclick="nudgeWin('${esc(cfg.id)}', 0, 0.12)">+</button>
            <button class="wbtn" onclick="nudgeWin('${esc(cfg.id)}', 0, -0.12)">-</button>
            <button class="wbtn" onclick="minWin('${esc(cfg.id)}')">_</button>
            <button class="wbtn red" onclick="closeWin('${esc(cfg.id)}')">✕</button>
          </div>
        </div>
        <div class="vg-wbody" id="wbody-${esc(cfg.id)}"></div>
        <div class="vg-grab-bar" data-drag="${esc(cfg.id)}"><div class="vg-grab-pill"></div></div>
      `;

      // Umožní táhnout okno myší / dotykem za hlavičku i spodní Vision Pro pilulku!
      el.querySelectorAll('[data-drag]').forEach(handle => {
        handle.addEventListener('pointerdown', (e) => {
          if (e.target.closest('button')) return;
          e.preventDefault();
          VGSound.whoosh();
          dragState = { id: cfg.id, startX: e.clientX, startY: e.clientY, origYaw: cfg.yaw, origPitch: cfg.pitch };
        });
      });

      const objL = new THREE.CSS3DObject(el);
      const elR = el.cloneNode(true);
      const objR = new THREE.CSS3DObject(elR);
      cockpitRoot.add(objL); cockpitRootR.add(objR);
      WIN_OBJS[cfg.id] = { cfg, el, elR, objL, objR };
      syncAllWindowTransforms();
      renderWindowContent(cfg.id);
      return WIN_OBJS[cfg.id];
    }

    function nudgeWin(id, dDist, dScale) {
      const w = WIN_OBJS[id]; if (!w) return;
      VGSound.click();
      w.cfg.dist = Math.max(1.5, Math.min(6.0, (w.cfg.dist || 3.4) + dDist));
      w.cfg.scale = Math.max(0.55, Math.min(2.2, (w.cfg.scale || 1.0) + dScale));
      syncAllWindowTransforms();
      saveHorizonState();
    }
    function minWin(id) { const w = WIN_OBJS[id]; if (w) { w.cfg.minimized = true; syncAllWindowTransforms(); saveHorizonState(); } }
    function closeWin(id) {
      const w = WIN_OBJS[id]; if (!w) return;
      cockpitRoot.remove(w.objL); cockpitRootR.remove(w.objR);
      delete WIN_OBJS[id];
      VR.windows = (VR.windows || []).filter(x => x.id !== id);
      saveHorizonState();
    }
    function spawnOrFocusApp(appId, title) {
      VGSound.click();
      let existing = (VR.windows || []).find(w => w.app === appId);
      if (existing) {
        existing.minimized = false;
        existing.yaw = -headYaw;
        existing.pitch = headPitch;
        createSpatialWindow(existing);
        renderWindowContent(existing.id);
      } else {
        const nw = { id: 'w_' + Date.now(), app: appId, title, yaw: -headYaw, pitch: headPitch, dist: 3.1, scale: 1.0, minimized: false };
        VR.windows.push(nw);
        createSpatialWindow(nw);
      }
      saveHorizonState();
    }

    // =========================================================================
    // 6. OBSAH APLIKACÍ (YOUTUBE, PROHLÍŽEČ, PC TEAMVIEWER, AI, SOUBORY...)
    // =========================================================================
    let ytResults = [], currentWebUrl = '', pcScreenSrc = '', pcInterval = null, activePcId = null;

    function renderWindowContent(winId) {
      const w = WIN_OBJS[winId]; if (!w) return;
      const body = document.getElementById('wbody-' + winId); if (!body) return;
      const app = w.cfg.app;

      if (app === 'home') {
        body.innerHTML = `
          <h2 style="margin:0 0 6px;">Vítejte ve VaultGrid Horizon Pro</h2>
          <p style="margin:0 0 14px; color:#94a3b8;">Uživatel: <strong>${esc((CUR_USER||{}).display_name || 'Host')}</strong> • Uchopte spodní bílou čáru okna a posuňte ho kamkoliv do 3D prostoru.</p>
          <div class="g-grid3" style="margin-bottom:14px;">
            <div class="g-card" onclick="spawnOrFocusApp('browser','YouTube & Web')"><strong>🌐 YouTube & Web</strong><div style="font-size:11.5px;color:#94a3b8;">Reálné HD video & weby</div></div>
            <div class="g-card" onclick="spawnOrFocusApp('mypc','Moje PC')"><strong>🖥️ Moje PC</strong><div style="font-size:11.5px;color:#94a3b8;">Živé Windows & TeamViewer</div></div>
            <div class="g-card" onclick="askAiWithCamera()"><strong>👁️ AI Kamera</strong><div style="font-size:11.5px;color:#94a3b8;">AI vidí váš pokoj</div></div>
            <div class="g-card" onclick="spawnOrFocusApp('files','Soubory')"><strong>📁 Soubory VFS</strong><div style="font-size:11.5px;color:#94a3b8;">Filmy, fotky, dokumenty</div></div>
            <div class="g-card" onclick="togglePassthrough()"><strong>📷 Passthrough</strong><div style="font-size:11.5px;color:#94a3b8;">Smíšená realita</div></div>
            <div class="g-card" onclick="spawnOrFocusApp('settings','Nastavení VR')"><strong>⚙️ Nastavení</strong><div style="font-size:11.5px;color:#94a3b8;">IPD, FOV, Světy, Ruce</div></div>
          </div>
          <div style="display:flex; gap:8px; flex-wrap:wrap;">
            <button class="g-btn pri" onclick="applyPreset('triad')">Rozložení: Kokpit (3 okna)</button>
            <button class="g-btn" onclick="applyPreset('imax')">Rozložení: 120" Kino</button>
            <button class="g-btn" onclick="openOobeWizard()">✨ Spustit Průvodce nastavením</button>
          </div>`;
      } else if (app === 'browser') {
        body.innerHTML = `
          <div style="display:flex; gap:8px; margin-bottom:10px;">
            <input class="g-inp" id="yt-q-${winId}" placeholder="Hledat na YouTube NEBO zadat https:// adresu webu..." onkeydown="if(event.key==='Enter') runBrowserGo('${winId}')">
            <button class="g-btn pri" onclick="runBrowserGo('${winId}')">Hledat / Otevřít</button>
          </div>
          <div style="display:flex; gap:6px; flex-wrap:wrap; margin-bottom:10px;">
            <button class="g-btn" style="padding:5px 10px;font-size:12px;" onclick="searchYt('${winId}','4K HDR relaxing space')">🎬 YouTube 4K</button>
            <button class="g-btn" style="padding:5px 10px;font-size:12px;" onclick="searchYt('${winId}','lofi hip hop radio')">🎵 Lo-Fi Beats</button>
            <button class="g-btn" style="padding:5px 10px;font-size:12px;" onclick="openWebInWin('${winId}','https://cs.wikipedia.org/wiki/Hlavní_strana')">📖 Wikipedia</button>
            <button class="g-btn" style="padding:5px 10px;font-size:12px;" onclick="openWebInWin('${winId}','https://ct24.ceskatelevize.cz')">📰 ČT24</button>
          </div>
          <div id="br-stage-${winId}" style="height:330px; overflow-y:auto; border-radius:14px; background:rgba(0,0,0,0.4); border:1px solid rgba(255,255,255,0.12);">
            <div style="padding:20px; color:#94a3b8;">Zadejte cokoliv pro vyhledání na YouTube nebo vložte libovolnou URL adresu (např. https://seznam.cz).</div>
          </div>`;
      } else if (app === 'mypc') {
        if (!activePcId && PC_LIST.length) { const o = PC_LIST.find(x => x.online); if (o) activePcId = o.agent_id; }
        body.innerHTML = activePcId ? `
          <div style="display:flex; justify-content:space-between; margin-bottom:8px;">
            <strong>Připojeno: ${esc(activePcId)}</strong>
            <div style="display:flex; gap:6px;">
              <button class="g-btn" style="padding:5px 10px;font-size:12px;" onclick="pcInput('${activePcId}','key_combo',{combo:'win'})">🪟 Win</button>
              <button class="g-btn" style="padding:5px 10px;font-size:12px;" onclick="pcTypePrompt('${activePcId}')">⌨️ Napsat</button>
              <button class="g-btn pri" style="padding:5px 10px;font-size:12px;" onclick="nudgeWin('${winId}',-0.6,0.45)">🎬 Zvětšit na IMAX</button>
            </div>
          </div>
          <img id="pc-img-${winId}" src="${pcScreenSrc}" style="width:100%; height:350px; object-fit:contain; background:#000; border-radius:12px; cursor:crosshair;" onclick="pcScreenClick(event,'${activePcId}')">
        ` : `
          <h3>Připojená Windows PC</h3>
          ${PC_LIST.map(p => `<div class="g-card" style="margin-bottom:8px; display:flex; justify-content:space-between; align-items:center;">
            <span>${p.online ? '🟢' : '🔴'} <strong>${esc(p.pc_name)}</strong></span>
            ${p.online ? `<button class="g-btn pri" onclick="activePcId='${esc(p.agent_id)}'; renderWindowContent('${winId}')">Ovládat</button>` : `<button class="g-btn ok" onclick="wakePc('${esc(p.agent_id)}')">⚡ Zapnout WoL</button>`}
          </div>`).join('') || '<p style="color:#94a3b8;">Žádné PC zatím není připojené přes VaultGrid-Agent.exe.</p>'}`;
      } else if (app === 'files') {
        const files = (BOOT.files || []).filter(f => !f.trashed && f.type === 'file').slice(0, 24);
        body.innerHTML = `<div class="g-grid2">${files.map(f => {
          const isVid = /\.(mp4|webm|mov|mkv)$/i.test(f.name);
          return `<div class="g-card" onclick="${isVid ? `playVideoInWin('${winId}','/api/files/raw/${esc(f.id)}','${esc(f.name)}')` : `window.open('/api/files/raw/${esc(f.id)}','_blank')`}">
            <strong>${isVid ? '🎬 ' : '📄 '}${esc(f.name)}</strong>
          </div>`;
        }).join('') || '<p style="color:#94a3b8;">Žádné soubory.</p>'}</div>`;
      } else if (app === 'ai') {
        body.innerHTML = `
          <div style="display:flex; gap:8px; flex-wrap:wrap; margin-bottom:10px;">
            <button class="g-btn ok" onclick="askAiWithCamera()">👁️ Co vidím přes kameru?</button>
            <button class="g-btn pri" onclick="startVrVoice()">🎤 Mluvit česky</button>
          </div>
          <div style="display:flex; gap:8px; margin-bottom:10px;">
            <input class="g-inp" id="ai-in-${winId}" placeholder="Zeptejte se VaultAI..." onkeydown="if(event.key==='Enter') askAiWithCamera(this.value)">
            <button class="g-btn pri" onclick="askAiWithCamera(document.getElementById('ai-in-${winId}').value)">Odeslat</button>
          </div>
          <div id="vr-ai-out" style="padding:14px; border-radius:14px; background:rgba(0,0,0,0.45); border:1px solid rgba(56,189,248,0.3); white-space:pre-wrap; line-height:1.6; min-height:230px;">${esc(window._lastAiText || 'Zapněte Mixed Reality kameru nebo se zeptejte na cokoliv!')}</div>`;
      } else if (app === 'notes') {
        body.innerHTML = `
          <textarea class="g-inp" id="vr-note-${winId}" rows="4" placeholder="Napište 3D poznámku..." style="margin-bottom:8px;"></textarea>
          <button class="g-btn pri" onclick="saveVrNote('${winId}')">💾 Uložit do VaultDocs</button>
          <div style="margin-top:12px;">${(BOOT.docs_notes||[]).slice(0,5).map(d => `<div class="g-card" style="margin-bottom:6px;"><strong>${esc(d.title)}</strong><div style="font-size:12px;color:#94a3b8;">${esc((d.content||'').slice(0,80))}</div></div>`).join('')}</div>`;
      } else if (app === 'music') {
        const tracks = (BOOT.files || []).filter(f => !f.trashed && /\.(mp3|wav|flac|ogg|m4a)$/i.test(f.name));
        body.innerHTML = `<div style="margin-bottom:10px;"><strong>Přehrávač hudby v prostoru</strong></div>` + (tracks.map(t => `<div class="g-card" style="margin-bottom:6px;" onclick="playVrAudio('/api/files/raw/${esc(t.id)}')">🎵 ${esc(t.name)}</div>`).join('') || '<p style="color:#94a3b8;">Žádná hudba v cloudu.</p>');
      } else if (app === 'apps') {
        body.innerHTML = `<iframe src="/apps" style="width:100%; height:100%; border:none; border-radius:12px;"></iframe>`;
      } else if (app === 'settings') {
        body.innerHTML = `
          <div class="g-grid2">
            <div><label>Prostředí / Realita</label>
              <select class="g-sel" onchange="updateVrSetting('env', this.value)">
                <option value="alpine" ${VR.env==='alpine'?'selected':''}>🏔️ Alpské Jezero (Vision Pro)</option>
                <option value="passthrough" ${VR.env==='passthrough'?'selected':''}>📷 Mixed Reality (Kamera)</option>
                <option value="space" ${VR.env==='space'?'selected':''}>🛸 Vesmírná Stanice</option>
                <option value="cyber" ${VR.env==='cyber'?'selected':''}>🌃 Cyberpunk Město</option>
                <option value="cinema" ${VR.env==='cinema'?'selected':''}>🎥 Tmavý IMAX Sál</option>
                <option value="oled" ${VR.env==='oled'?'selected':''}>⚫ Černé OLED (Max FPS)</option>
              </select>
            </div>
            <div><label>Kamera pro ruce</label>
              <select class="g-sel" onchange="updateVrSetting('hand_cam', this.value); startCameraStream(this.value);">
                <option value="environment" ${VR.hand_cam==='environment'?'selected':''}>Zadní kamera (do VR brýlí)</option>
                <option value="user" ${VR.hand_cam==='user'?'selected':''}>Přední kamera (notebook/stůl)</option>
              </select>
            </div>
          </div>
          <label style="display:block; margin-top:10px;">Rozteč očí (IPD): <strong id="lbl-ipd">${Math.round((VR.ipd||0.064)*1000)} mm</strong></label>
          <input type="range" min="54" max="76" value="${Math.round((VR.ipd||0.064)*1000)}" style="width:100%;" oninput="document.getElementById('lbl-ipd').textContent=this.value+' mm'; updateVrSetting('ipd', this.value/1000)">
          <label style="display:block; margin-top:8px;">Zorné pole (FOV): <strong id="lbl-fov">${VR.fov||78}°</strong></label>
          <input type="range" min="60" max="110" value="${VR.fov||78}" style="width:100%;" oninput="document.getElementById('lbl-fov').textContent=this.value+'°'; updateVrSetting('fov', Number(this.value))">
          <div style="display:flex; gap:10px; flex-wrap:wrap; margin-top:12px;">
            <button class="g-btn ${VR.hand_tracking?'ok':''}" onclick="updateVrSetting('hand_tracking', !VR.hand_tracking); renderWindowContent('${winId}')">🖐️ Ovládání rukou: ${VR.hand_tracking?'ZAP':'VYP'}</button>
            <button class="g-btn ${VR.dwell?'ok':''}" onclick="updateVrSetting('dwell', !VR.dwell); renderWindowContent('${winId}')">👁️ Dwell-Click: ${VR.dwell?'ZAP':'VYP'}</button>
            <button class="g-btn pri" onclick="toggleStereo()">👓 VR Split-Screen</button>
          </div>`;
      }
      if (stereoMode) syncStereoMirrors();
    }

    async function runBrowserGo(winId) {
      const val = document.getElementById('yt-q-' + winId).value.trim();
      if (!val) return;
      if (val.startsWith('http://') || val.startsWith('https://')) openWebInWin(winId, val);
      else searchYt(winId, val);
    }
    async function searchYt(winId, q) {
      const st = document.getElementById('br-stage-' + winId);
      st.innerHTML = '<div style="padding:20px;color:#38bdf8;">Hledám na YouTube...</div>';
      const d = await (await fetch('/api/vr/yt-search?q=' + encodeURIComponent(q))).json();
      const vids = d.videos || [];
      st.innerHTML = `<div class="g-grid2" style="padding:10px;">${vids.map(v => `
        <div class="g-card" onclick="playYtInWin('${winId}','${esc(v.embed_url)}')">
          <img src="${esc(v.thumb)}" style="width:100%;height:115px;object-fit:cover;border-radius:10px;margin-bottom:6px;">
          <div style="font-weight:700;font-size:12.5px;line-height:1.3;">${esc(v.title)}</div>
          <div style="font-size:11px;color:#94a3b8;margin-top:3px;">${esc(v.channel)} ${esc(v.duration)}</div>
        </div>`).join('') || '<div style="padding:20px;">Nic nenalezeno.</div>'}</div>`;
    }
    function playYtInWin(winId, embedUrl) {
      VGSound.click();
      document.getElementById('br-stage-' + winId).innerHTML = `<iframe src="${embedUrl}" style="width:100%;height:100%;border:none;border-radius:12px;" allow="autoplay; encrypted-media; fullscreen" allowfullscreen></iframe>`;
    }
    function openWebInWin(winId, url) {
      VGSound.click();
      document.getElementById('br-stage-' + winId).innerHTML = `<iframe src="/api/vr/web-frame?url=${encodeURIComponent(url)}" style="width:100%;height:100%;border:none;border-radius:12px;"></iframe>`;
    }
    function playVideoInWin(winId, url, name) {
      document.getElementById('wbody-' + winId).innerHTML = `<video src="${url}" controls autoplay style="width:100%;height:100%;border-radius:12px;background:#000;"></video>`;
    }
    function playVrAudio(url) { audioEl.src = url; audioEl.play(); }
    async function saveVrNote(winId) {
      const txt = document.getElementById('vr-note-' + winId).value.trim(); if (!txt) return;
      await fetch('/api/docs/save', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ title: 'VR Poznámka', content: txt }) });
      await loadSystemData(); renderWindowContent(winId);
    }

    // =========================================================================
    // 7. APPLE VISION PRO 3D OOBE PRŮVODCE (PRVNÍ SPUŠTĚNÍ & PÁROVÁNÍ ÚČTU)
    // =========================================================================
    function openOobeWizard() {
      oobeStep = 1;
      if (!oobeObjL) {
        const el = document.createElement('div');
        el.className = 'vg-win oobe-win';
        oobeObjL = new THREE.CSS3DObject(el);
        oobeObjR = new THREE.CSS3DObject(el.cloneNode(true));
        cockpitRoot.add(oobeObjL); cockpitRootR.add(oobeObjR);
      }
      placeObjInSphere(oobeObjL, 0, 0.04, 2.75, 1.0);
      placeObjInSphere(oobeObjR, 0, 0.04, 2.75, 1.0);
      oobeObjL.visible = true; oobeObjR.visible = stereoMode;
      renderOobeStep();
    }

    async function renderOobeStep() {
      const el = oobeObjL.element;
      let htmlBody = '';
      if (oobeStep === 1) {
        htmlBody = `
          <div style="text-align:center;padding:24px 10px;">
            <div style="font-size:46px;margin-bottom:8px;">🥽</div>
            <h1 style="margin:0 0 8px;">Vítejte ve VaultGrid Horizon Pro</h1>
            <p style="color:#94a3b8;max-width:480px;margin:0 auto 22px;">Průvodce nastavením vašich nových VR brýlí — kalibrace očí, ovládání rukou a připojení cloudu.</p>
            <div class="g-grid2" style="max-width:500px;margin:0 auto 20px;">
              <button class="g-btn" onclick="toggleStereo(true); oobeStep=2; renderOobeStep();">👓 Mám telefon ve VR brýlích (Split)</button>
              <button class="g-btn pri" onclick="toggleStereo(false); oobeStep=2; renderOobeStep();">🖥️ Jsem na Desktopu / Questu</button>
            </div>
          </div>`;
      } else if (oobeStep === 2) {
        htmlBody = `
          <h2 style="margin:0 0 6px;">Krok 2: Kalibrace očí a čoček</h2>
          <p style="color:#94a3b8;margin:0 0 14px;">Posuňte rozteč očí (IPD) tak, abyste text viděli ostře jedním pohledem:</p>
          <label>Rozteč očí (IPD): <strong id="ob-ipd">${Math.round((VR.ipd||0.064)*1000)} mm</strong></label>
          <input type="range" min="54" max="76" value="${Math.round((VR.ipd||0.064)*1000)}" style="width:100%;margin-bottom:14px;" oninput="document.getElementById('ob-ipd').textContent=this.value+' mm'; updateVrSetting('ipd', this.value/1000)">
          <label>Zorné pole (FOV): <strong id="ob-fov">${VR.fov||78}°</strong></label>
          <input type="range" min="60" max="110" value="${VR.fov||78}" style="width:100%;margin-bottom:20px;" oninput="document.getElementById('ob-fov').textContent=this.value+'°'; updateVrSetting('fov', Number(this.value))">
          <div style="display:flex;justify-content:space-between;"><button class="g-btn" onclick="oobeStep=1;renderOobeStep()">Zpět</button><button class="g-btn pri" onclick="oobeStep=3;renderOobeStep()">Pokračovat →</button></div>`;
      } else if (oobeStep === 3) {
        htmlBody = `
          <h2 style="margin:0 0 6px;">Krok 3: Ovládání rukou & Realita</h2>
          <p style="color:#94a3b8;margin:0 0 12px;">Zapněte sledování rukou kamerou (štípnutí palce a ukazováčku = klik/tahání) a vyberte prostředí:</p>
          <div class="g-grid2" style="margin-bottom:12px;">
            <button class="g-btn ok" onclick="toggleHandTracking(true)">🖐️ Zapnout Sledování Rukou</button>
            <button class="g-btn pri" onclick="togglePassthrough()">📷 Zapnout Mixed Reality Kameru</button>
          </div>
          <div class="g-grid3" style="margin-bottom:16px;">
            <button class="g-btn" onclick="updateVrSetting('env','alpine')">🏔️ Alpské jezero</button>
            <button class="g-btn" onclick="updateVrSetting('env','space')">🛸 Vesmír</button>
            <button class="g-btn" onclick="updateVrSetting('env','cyber')">🌃 Cyberpunk</button>
          </div>
          <div style="display:flex;justify-content:space-between;"><button class="g-btn" onclick="oobeStep=2;renderOobeStep()">Zpět</button><button class="g-btn pri" onclick="oobeStep=4;renderOobeStep()">Připojit účet →</button></div>`;
      } else if (oobeStep === 4) {
        if (LOGGED_IN) {
          htmlBody = `
            <h2 style="margin:0 0 8px;">✅ Účet je připojen (${esc((CUR_USER||{}).username)})</h2>
            <p style="color:#94a3b8;">Všechny vaše soubory, fotky, VaultAI i propojená PC jsou připraveny v cloudu.</p>
            <button class="g-btn pri" style="width:100%;margin-top:20px;" onclick="finishOobe()">🚀 Spustit VaultGrid Horizon OS</button>`;
        } else {
          if (!oobePairCode) {
            fetch('/api/vr/qr-pair/create', { method: 'POST' }).then(r=>r.json()).then(d=>{ oobePairCode = d.code; renderOobeStep(); });
          }
          const pairUrl = window.location.origin + '/vr-pair/' + oobePairCode;
          const qrSrc = oobePairCode ? `https://api.qrserver.com/v1/create-qr-code/?size=140x140&data=${encodeURIComponent(pairUrl)}` : '';
          htmlBody = `
            <h2 style="margin:0 0 8px;">Krok 4: Připojit účet VaultGrid</h2>
            <div class="g-grid2">
              <div>
                <input class="g-inp" id="ob-u" placeholder="Uživatelské jméno" style="margin-bottom:8px;">
                <input class="g-inp" id="ob-p" type="password" placeholder="Heslo" style="margin-bottom:8px;">
                <button class="g-btn pri" style="width:100%;margin-bottom:6px;" onclick="oobeLogin()">Přihlásit se</button>
                <button class="g-btn" style="width:100%;" onclick="oobeRegister()">Vytvořit nový účet</button>
                <div id="ob-err" style="color:#fca5a5;font-size:12px;margin-top:6px;"></div>
              </div>
              <div style="text-align:center;background:rgba(255,255,255,0.05);padding:12px;border-radius:14px;">
                <div style="font-size:12px;color:#38bdf8;font-weight:700;margin-bottom:6px;">Nebo naskenujte QR mobilem:</div>
                ${qrSrc ? `<img src="${qrSrc}" style="width:130px;height:130px;border-radius:8px;background:#fff;padding:4px;">` : 'Generuji QR...'}
              </div>
            </div>`;
        }
      }
      el.innerHTML = `<div class="vg-whead"><div class="vg-wtitle">✨ Apple Vision Pro Setup</div><button class="wbtn" onclick="finishOobe()">Přeskočit</button></div><div class="vg-wbody">${htmlBody}</div>`;
      if (stereoMode) syncStereoMirrors();
    }

    async function oobeLogin() {
      const r = await fetch('/api/vr/oobe-login', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ username: document.getElementById('ob-u').value, password: document.getElementById('ob-p').value }) });
      const d = await r.json();
      if (r.ok && d.ok) { LOGGED_IN = true; CUR_USER = d.user; finishOobe(); }
      else document.getElementById('ob-err').textContent = d.detail || 'Chyba přihlášení';
    }
    async function oobeRegister() {
      const r = await fetch('/api/vr/oobe-register', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ username: document.getElementById('ob-u').value, password: document.getElementById('ob-p').value }) });
      const d = await r.json();
      if (r.ok && d.ok) { LOGGED_IN = true; CUR_USER = d.user; finishOobe(); }
      else document.getElementById('ob-err').textContent = d.detail || 'Chyba registrace';
    }
    setInterval(async () => {
      if (!LOGGED_IN && oobePairCode && oobeStep === 4) {
        const d = await (await fetch('/api/vr/qr-pair/poll?code=' + oobePairCode)).json();
        if (d.paired) { LOGGED_IN = true; CUR_USER = { username: d.username, display_name: d.username }; finishOobe(); }
      }
    }, 2000);

    function finishOobe() {
      VGSound.boot();
      if (oobeObjL) { oobeObjL.visible = false; oobeObjR.visible = false; }
      VR.oobe_done = true;
      saveHorizonState();
      loadSystemData();
    }

    // =========================================================================
    // 8. POMOCNÉ AKCE, PC STREAM, AI KAMERA & HLAVNÍ SMYČKA (60 FPS)
    // =========================================================================
    async function saveHorizonState() {
      fetch('/api/vr/horizon/state', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(VR) }).catch(()=>{});
    }
    async function updateVrSetting(k, v) {
      VR[k] = v;
      applyVisualSettings({ [k]: v });
      saveHorizonState();
    }
    function applyPreset(p) {
      VGSound.whoosh();
      if (p === 'triad') {
        VR.windows = [
          { id: 'w_home', app: 'home', title: 'Horizon Domů', yaw: 0.0, pitch: 0.04, dist: 3.4, scale: 1.0, minimized: false },
          { id: 'w_browser', app: 'browser', title: 'YouTube & Web', yaw: 0.72, pitch: 0.04, dist: 3.4, scale: 0.95, minimized: false },
          { id: 'w_ai', app: 'ai', title: 'VaultAI Vision', yaw: -0.72, pitch: 0.04, dist: 3.4, scale: 0.95, minimized: false },
        ];
      } else if (p === 'imax') {
        VR.windows = [{ id: 'w_imax', app: 'browser', title: '120" IMAX Kino', yaw: 0.0, pitch: 0.08, dist: 3.6, scale: 1.75, minimized: false }];
      }
      Object.keys(WIN_OBJS).forEach(id => { cockpitRoot.remove(WIN_OBJS[id].objL); cockpitRootR.remove(WIN_OBJS[id].objR); delete WIN_OBJS[id]; });
      VR.windows.forEach(createSpatialWindow);
      saveHorizonState();
    }

    async function loadSystemData() {
      try {
        const b = await fetch('/api/bootstrap');
        if (b.ok) { BOOT = await b.json(); LOGGED_IN = true; CUR_USER = BOOT.user; }
        const p = await fetch('/api/pc/status');
        if (p.ok) PC_LIST = (await p.json()).agents || [];
      } catch (e) {}
      Object.keys(WIN_OBJS).forEach(id => renderWindowContent(id));
    }

    async function askAiWithCamera(customPrompt = '') {
      if (!passthroughActive) {
        const ok = await startCameraStream(VR.hand_cam || 'environment');
        if (ok) await new Promise(r => setTimeout(r, 450));
      }
      const b64 = grabCameraB64();
      spawnOrFocusApp('ai', 'VaultAI Vision');
      window._lastAiText = b64 ? '👁️ Analyzuji obraz z vaší kamery...' : 'Kamera není zapnutá — odpovídám textově...';
      Object.values(WIN_OBJS).filter(w => w.cfg.app === 'ai').forEach(w => renderWindowContent(w.cfg.id));

      const d = await (await fetch('/api/astra/analyze', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ image_b64: b64, mode: 'memory', prompt: customPrompt || 'Podívej se na to, co vidím přes kameru ve VR brýlích, popiš to a pomoz mi!' })
      })).json();
      window._lastAiText = `[${d.provider}]\n\n${d.answer}`;
      Object.values(WIN_OBJS).filter(w => w.cfg.app === 'ai').forEach(w => renderWindowContent(w.cfg.id));
      if (window.speechSynthesis) {
        window.speechSynthesis.cancel();
        const u = new SpeechSynthesisUtterance(String(d.answer||'').replace(/[*#`]/g,''));
        u.lang = 'cs-CZ'; window.speechSynthesis.speak(u);
      }
    }

    function startVrVoice() {
      const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SR) return alert('Hlasové zadávání není podporováno.');
      const rec = new SR(); rec.lang = 'cs-CZ';
      rec.onresult = (e) => askAiWithCamera(e.results[0][0].transcript);
      rec.start();
    }

    async function pcInput(aid, cmd, extra) {
      await fetch('/api/pc/input', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: aid, cmd, ...extra }) });
    }
    function pcScreenClick(ev, aid) {
      const r = ev.target.getBoundingClientRect();
      pcInput(aid, 'mouse_click', { x_pct: (ev.clientX - r.left) / r.width, y_pct: (ev.clientY - r.top) / r.height, button: 'left' });
    }
    function pcTypePrompt(aid) { const t = prompt('Text k napsání na PC:'); if (t) pcInput(aid, 'key_text', { text: t }); }
    function wakePc(aid) { fetch('/api/pc/wake', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: aid }) }); }

    setInterval(async () => {
      const pcWin = Object.values(WIN_OBJS).find(w => w.cfg.app === 'mypc' && !w.cfg.minimized);
      if (pcWin && activePcId) {
        try {
          const d = await (await fetch('/api/pc/screenshot', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activePcId }) })).json();
          if (d.ok && d.b64) {
            pcScreenSrc = 'data:image/jpeg;base64,' + d.b64;
            const img = document.getElementById('pc-img-' + pcWin.cfg.id);
            if (img) img.src = pcScreenSrc;
          }
        } catch (e) {}
      }
    }, 220);

    function togglePassthrough() { togglePassthroughAsync(); }
    async function togglePassthroughAsync() {
      if (VR.env === 'passthrough') await updateVrSetting('env', 'alpine');
      else await updateVrSetting('env', 'passthrough');
    }
    function toggleHandTracking(force) {
      const next = typeof force === 'boolean' ? force : !VR.hand_tracking;
      VR.hand_tracking = next;
      document.getElementById('btn-hands').classList.toggle('on', next);
      if (next) HandTracker.start();
      saveHorizonState();
    }
    function toggleStereo(force) {
      stereoMode = typeof force === 'boolean' ? force : !stereoMode;
      document.getElementById('btn-stereo').classList.toggle('on', stereoMode);
      document.getElementById('vr-divider').style.display = stereoMode ? 'block' : 'none';
      document.getElementById('css-layer-l').style.width = stereoMode ? '50vw' : '100vw';
      document.getElementById('css-layer-r').style.display = stereoMode ? 'block' : 'none';
      syncAllWindowTransforms();
      if (stereoMode && document.documentElement.requestFullscreen) document.documentElement.requestFullscreen().catch(()=>{});
    }
    function toggleImax() { applyPreset('imax'); }
    function toggleKb() { spawnOrFocusApp('ai', 'VaultAI'); }
    function toggleHud() { const h = document.getElementById('hud'); h.style.opacity = h.style.opacity === '0' ? '1' : '0'; }
    function recenterHead() { cockpitRoot.rotation.y = headYaw; cockpitRootR.rotation.y = headYaw; VGSound.whoosh(); }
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

    // Tahání oken myší / dotykem
    window.addEventListener('pointermove', (e) => {
      if (!dragState) return;
      const w = WIN_OBJS[dragState.id]; if (!w) return;
      w.cfg.yaw = dragState.origYaw - (e.clientX - dragState.startX) * 0.0032;
      w.cfg.pitch = Math.max(-0.85, Math.min(0.95, dragState.origPitch - (e.clientY - dragState.startY) * 0.0025));
      syncAllWindowTransforms();
    });
    window.addEventListener('pointerup', () => { if (dragState) { dragState = null; saveHorizonState(); } });

    // Ovládání rukou (MediaPipe Pinch -> Klik & Tahání) + Xbox ovladač + Dwell Click
    let lastHoverEl = null, hoverSince = 0, handDragWin = null, handPrevX = 0, handPrevY = 0;
    const ptrEl = document.getElementById('vr-pointer');

    function handleVirtualPointer(nx, ny, isPinch, wasPinch) {
      ptrX = (nx * 0.5 + 0.5) * (stereoMode ? window.innerWidth / 2 : window.innerWidth);
      ptrY = (-ny * 0.5 + 0.5) * window.innerHeight;
      ptrEl.style.display = 'block';
      ptrEl.style.left = ptrX + 'px';
      ptrEl.style.top = ptrY + 'px';
      ptrEl.classList.toggle('pinch', isPinch);

      const el = document.elementFromPoint(ptrX, ptrY);
      if (el !== lastHoverEl) {
        if (lastHoverEl && lastHoverEl.classList) lastHoverEl.classList.remove('vg-hover');
        lastHoverEl = el;
        hoverSince = performance.now();
        if (el && el.classList && (el.classList.contains('g-btn') || el.classList.contains('g-card') || el.classList.contains('dock-ic') || el.classList.contains('wbtn'))) {
          el.classList.add('vg-hover');
          VGSound.hover();
        }
      }

      if (isPinch && !wasPinch) {
        VGSound.pinch();
        const dragHandle = el ? el.closest('[data-drag]') : null;
        if (dragHandle) {
          const wid = dragHandle.dataset.drag;
          const w = WIN_OBJS[wid];
          if (w) { handDragWin = w; handPrevX = nx; handPrevY = ny; }
        } else if (el) {
          el.click();
        }
      } else if (isPinch && handDragWin) {
        handDragWin.cfg.yaw -= (nx - handPrevX) * 1.6;
        handDragWin.cfg.pitch = Math.max(-0.85, Math.min(0.95, handDragWin.cfg.pitch + (ny - handPrevY) * 1.2));
        handPrevX = nx; handPrevY = ny;
        syncAllWindowTransforms();
      } else if (!isPinch && handDragWin) {
        handDragWin = null;
        saveHorizonState();
      }
    }

    let prevBtn = {};
    function pollXbox() {
      const gps = navigator.getGamepads ? navigator.getGamepads() : [];
      if (!gps || !gps[0]) return;
      const gp = gps[0];
      const lx = Math.abs(gp.axes[0]) > 0.14 ? gp.axes[0] : 0, ly = Math.abs(gp.axes[1]) > 0.14 ? gp.axes[1] : 0;
      const rx = Math.abs(gp.axes[2]) > 0.14 ? gp.axes[2] : 0, ry = Math.abs(gp.axes[3]) > 0.14 ? gp.axes[3] : 0;
      headYaw -= rx * 0.032; headPitch = Math.max(-1.1, Math.min(1.1, headPitch - ry * 0.024));
      if (lx || ly) {
        pointerActive = true;
        const curNx = (ptrX / (stereoMode ? window.innerWidth / 2 : window.innerWidth)) * 2 - 1 + lx * 0.025;
        const curNy = -(ptrY / window.innerHeight) * 2 + 1 - ly * 0.025;
        handleVirtualPointer(Math.max(-0.95, Math.min(0.95, curNx)), Math.max(-0.95, Math.min(0.95, curNy)), !!(gp.buttons[0] && gp.buttons[0].pressed), !!prevBtn[0]);
      } else if (gp.buttons[0] && gp.buttons[0].pressed && !prevBtn[0]) {
        const el = document.elementFromPoint(ptrX, ptrY); if (el) { VGSound.click(); el.click(); }
      }
      if (gp.buttons[1] && gp.buttons[1].pressed && !prevBtn[1]) recenterHead();
      if (gp.buttons[9] && gp.buttons[9].pressed && !prevBtn[9]) toggleStereo();
      gp.buttons.forEach((b, i) => prevBtn[i] = b.pressed);
    }

    // WebSocket sync pro /vr-remote
    const proto = location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsSync = new WebSocket(`${proto}//${location.host}/ws/vr-sync?role=headset`);
    wsSync.onmessage = (ev) => {
      const m = JSON.parse(ev.data), d = m.data || {};
      if (m.type === 'cursor_delta') {
        const curNx = (ptrX / (stereoMode ? window.innerWidth / 2 : window.innerWidth)) * 2 - 1 + (d.dx || 0);
        const curNy = -(ptrY / window.innerHeight) * 2 + 1 + (d.dy || 0);
        handleVirtualPointer(Math.max(-0.95, Math.min(0.95, curNx)), Math.max(-0.95, Math.min(0.95, curNy)), false, false);
      } else if (m.type === 'click') { const el = document.elementFromPoint(ptrX, ptrY); if (el) { VGSound.click(); el.click(); } }
      else if (m.type === 'recenter') recenterHead();
      else if (m.type === 'app') spawnOrFocusApp(d.app, d.app.toUpperCase());
      else if (m.type === 'setting') updateVrSetting(Object.keys(d)[0], Object.values(d)[0]);
    };

    glRenderer.setAnimationLoop((now) => {
      animEnvFn(now * 0.001);
      pollXbox();

      if (HandTracker.handDetected && VR.hand_tracking) {
        handleVirtualPointer(HandTracker.cursorX, HandTracker.cursorY, HandTracker.pinching, HandTracker.wasPinching);
      } else if (stereoMode && gyroEnabled && VR.dwell && !pointerActive) {
        handleVirtualPointer(0, 0, false, false);
        if (lastHoverEl && (now - hoverSince) > 1100 && lastHoverEl.classList && lastHoverEl.classList.contains('vg-hover')) {
          hoverSince = now + 1500; VGSound.click(); lastHoverEl.click();
        }
      }

      if (!glRenderer.xr.isPresenting) {
        cameraRig.rotation.order = 'YXZ'; cameraRig.rotation.y = headYaw; cameraRig.rotation.x = headPitch;
      }

      const w = window.innerWidth, h = window.innerHeight;
      if (glRenderer.xr.isPresenting) {
        glRenderer.render(scene, camMono);
      } else if (stereoMode) {
        glRenderer.setScissorTest(true);
        glRenderer.setViewport(0, 0, w / 2, h); glRenderer.setScissor(0, 0, w / 2, h);
        camL.aspect = (w / 2) / h; camL.updateProjectionMatrix();
        glRenderer.render(scene, camL); cssRendererL.setSize(w / 2, h); cssRendererL.render(cssSceneL, camL);

        glRenderer.setViewport(w / 2, 0, w / 2, h); glRenderer.setScissor(w / 2, 0, w / 2, h);
        camR.aspect = (w / 2) / h; camR.updateProjectionMatrix();
        glRenderer.render(scene, camR); cssRendererR.setSize(w / 2, h); cssRendererR.render(cssSceneR, camR);
      } else {
        glRenderer.setScissorTest(false); glRenderer.setViewport(0, 0, w, h);
        camMono.aspect = w / h; camMono.updateProjectionMatrix();
        glRenderer.render(scene, camMono); cssRendererL.setSize(w, h); cssRendererL.render(cssSceneL, camMono);
      }
    });

    window.addEventListener('resize', () => {
      glRenderer.setSize(window.innerWidth, window.innerHeight);
      cssRendererL.setSize(stereoMode ? window.innerWidth / 2 : window.innerWidth, window.innerHeight);
      cssRendererR.setSize(window.innerWidth / 2, window.innerHeight);
    });

    // START HORIZON PRO OS
    (async function bootHorizon() {
      createDock3D();
      (VR.windows || []).forEach(createSpatialWindow);
      await buildEnvironment(VR.env || 'alpine', !!VR.hand_tracking, VR.hand_cam || 'environment');
      if (VR.hand_tracking) { document.getElementById('btn-hands').classList.add('on'); HandTracker.start(); }
      if (stereoMode) toggleStereo(true);
      await loadSystemData();
      if (!LOGGED_IN || !VR.oobe_done) openOobeWizard();
      else VGSound.boot();
    })();
  </script>
</body>
</html>
"""


def register_vr_os(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    current_user = ctx["current_user"]

    @router.get("/vr", response_class=HTMLResponse)
    def vr_os_page(request: Request):
        u = current_user(request)
        vr_state = {**DEFAULT_HORIZON_STATE, **(STATE.get("vr_horizon") or {})}
        user_json = json.dumps({k: v for k, v in u.items() if k not in ("password_hash", "totp_secret")}) if u else "null"
        page = (
            VR_OS_HTML
            .replace("__INSTANCE__", html.escape(STATE["config"].get("instance_name", "VaultGrid")))
            .replace("__VR_STATE_JSON__", json.dumps(vr_state))
            .replace("__LOGGED_IN__", "true" if u else "false")
            .replace("__USER_JSON__", user_json)
            .replace("__VR_ENV_AND_HANDS_JS__", VR_ENV_AND_HANDS_JS)
        )
        return HTMLResponse(page)

    app.include_router(router)
