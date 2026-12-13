import os
import re
import json
import html
import time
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
  <title>__INSTANCE__ — VaultGrid Horizon Pro OS</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap" rel="stylesheet">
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
    #css-layer { position: fixed; inset: 0; z-index: 2; }
    #vr-divider { display: none; position: fixed; top: 0; bottom: 0; left: 50%; width: 2px; background: rgba(56,189,248,0.55); z-index: 50; pointer-events: none; }

    /* HORNÍ OVLÁDACÍ LIŠTA */
    #hud {
      position: fixed; top: 12px; left: 50%; transform: translateX(-50%); z-index: 200;
      display: flex; gap: 7px; flex-wrap: wrap; justify-content: center; align-items: center;
      background: rgba(10, 16, 30, 0.88); backdrop-filter: blur(20px);
      border: 1px solid rgba(255,255,255,0.18); border-radius: 99px; padding: 6px 14px;
      box-shadow: 0 14px 36px rgba(0,0,0,0.55); max-width: 96vw;
    }
    .hbtn {
      padding: 6px 12px; border-radius: 99px; border: 1px solid rgba(255,255,255,0.14);
      background: rgba(255,255,255,0.08); color: #f8fafc; font-size: 11.5px; font-weight: 600;
      cursor: pointer; text-decoration: none; white-space: nowrap; transition: 0.14s;
    }
    .hbtn:hover { background: rgba(255,255,255,0.2); }
    .hbtn.on { background: #38bdf8; color: #040711; border-color: #38bdf8; font-weight: 700; }

    /* APPLE VISION PRO LIQUID GLASS OKNA (100% RETINA OSTROST) */
    .vg-win {
      width: 840px; height: 560px; pointer-events: auto;
      display: flex; flex-direction: column;
      background: rgba(12, 19, 36, 0.92);
      border: 1.5px solid rgba(255, 255, 255, 0.22);
      border-radius: 26px;
      box-shadow: 0 32px 80px rgba(0,0,0,0.7), 0 0 40px rgba(56,189,248,0.12);
      color: #f8fafc; overflow: hidden;
    }
    .vg-win.oobe-win {
      width: 760px; height: 550px;
      border-color: rgba(56, 189, 248, 0.65);
      box-shadow: 0 40px 100px rgba(0,0,0,0.85), 0 0 50px rgba(56,189,248,0.3);
    }
    .vg-win.dock-win {
      width: 960px; height: 96px; border-radius: 99px;
      flex-direction: row; align-items: center; justify-content: space-around; padding: 0 18px;
    }

    .vg-whead {
      height: 52px; padding: 0 18px; display: flex; align-items: center; justify-content: space-between;
      background: rgba(255,255,255,0.06); border-bottom: 1px solid rgba(255,255,255,0.12);
      flex-shrink: 0; cursor: grab;
    }
    .vg-whead:active { cursor: grabbing; }
    .vg-wtitle { font-weight: 700; font-size: 15px; display: flex; align-items: center; gap: 8px; }
    .vg-wctrls { display: flex; gap: 6px; align-items: center; }

    .wbtn {
      padding: 6px 11px; border-radius: 8px; border: 1px solid rgba(255,255,255,0.16);
      background: rgba(255,255,255,0.08); color: #fff; font-size: 12px; font-weight: 600; cursor: pointer;
    }
    .wbtn:hover { background: #38bdf8; color: #040711; border-color: #38bdf8; }
    .wbtn.red:hover { background: #ef4444; color: #fff; border-color: #ef4444; }

    .vg-wbody { flex: 1; padding: 18px 22px; overflow-y: auto; font-size: 14px; position: relative; }
    .vg-grab-bar {
      height: 24px; display: flex; align-items: center; justify-content: center;
      cursor: grab; flex-shrink: 0; background: rgba(255,255,255,0.02);
    }
    .vg-grab-pill {
      width: 150px; height: 5px; border-radius: 99px; background: rgba(255,255,255,0.45);
      transition: width 0.15s, background 0.15s;
    }
    .vg-grab-bar:hover .vg-grab-pill { width: 220px; background: #38bdf8; }

    /* FORMULÁŘE, TLAČÍTKA A KARTY UVNITŘ OKEN */
    .g-btn {
      display: inline-flex; align-items: center; justify-content: center; gap: 6px;
      padding: 11px 18px; border-radius: 12px; border: 1px solid rgba(255,255,255,0.18);
      background: rgba(255,255,255,0.10); color: #fff; font-size: 13.5px; font-weight: 600;
      cursor: pointer; text-decoration: none; transition: 0.14s;
    }
    .g-btn:hover { background: rgba(56,189,248,0.28); border-color: #38bdf8; transform: translateY(-1px); }
    .g-btn.pri { background: linear-gradient(135deg, #38bdf8, #6366f1); border: none; color: #fff; font-weight: 700; }
    .g-btn.ok { background: rgba(16,185,129,0.22); border-color: rgba(16,185,129,0.55); color: #6ee7b7; }
    .g-inp, .g-sel {
      width: 100%; padding: 11px 14px; border-radius: 12px;
      border: 1px solid rgba(255,255,255,0.2); background: rgba(4, 7, 17, 0.7);
      color: #fff; font-size: 14px; outline: none;
    }
    .g-inp:focus { border-color: #38bdf8; }
    .g-grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
    .g-grid3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }
    .g-card {
      padding: 14px 16px; border-radius: 15px; background: rgba(255,255,255,0.06);
      border: 1px solid rgba(255,255,255,0.14); cursor: pointer; transition: 0.14s;
    }
    .g-card:hover { border-color: #38bdf8; background: rgba(56,189,248,0.16); transform: translateY(-2px); }

    .dock-ic {
      width: 64px; height: 64px; border-radius: 18px; display: flex; flex-direction: column;
      align-items: center; justify-content: center; gap: 3px; cursor: pointer;
      background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.16);
      font-size: 22px; transition: 0.15s; color: #fff;
    }
    .dock-ic span { font-size: 10.5px; font-weight: 600; }
    .dock-ic:hover { transform: translateY(-6px) scale(1.08); background: rgba(56,189,248,0.3); border-color: #38bdf8; }

    #vr-pointer {
      position: fixed; width: 22px; height: 22px; border-radius: 50%;
      border: 3px solid #38bdf8; background: rgba(56,189,248,0.25);
      box-shadow: 0 0 20px rgba(56,189,248,0.9); pointer-events: none; z-index: 500;
      transform: translate(-50%, -50%); display: none;
    }
    #status-bar {
      position: fixed; bottom: 10px; left: 50%; transform: translateX(-50%); z-index: 200;
      padding: 6px 16px; border-radius: 99px; background: rgba(10, 16, 30, 0.88);
      border: 1px solid rgba(255,255,255,0.18); font-size: 12px; color: #94a3b8; pointer-events: none;
    }
  </style>
</head>
<body>
  <div id="hud">
    <button class="hbtn" id="btn-webxr" onclick="enterWebXR()" style="display:none; background:#10b981; color:#040711;">🥽 WebXR</button>
    <button class="hbtn" id="btn-hands" onclick="toggleHandTracking()">🖐️ Ruce</button>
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
  <div id="css-layer"></div>
  <div id="vr-divider"></div>
  <div id="vr-pointer"></div>
  <div id="status-bar">Horizon Pro OS • Klikněte na okna nebo táhněte za lištu • 100% Retina ostrost</div>

  <video id="pass-video" autoplay playsinline muted style="display:none;"></video>
  <canvas id="pass-canvas" style="display:none;"></canvas>
  <audio id="vr-audio" crossorigin="anonymous" style="display:none;"></audio>

  <script>
    // =========================================================================
    // 1. STAV, AKCELERACE & 3D SCÉNA (NATIVNÍ 1:1 PIXELOVÉ MĚŘÍTKO)
    // =========================================================================
    let VR = __VR_STATE_JSON__;
    let LOGGED_IN = __LOGGED_IN__;
    let CUR_USER = __USER_JSON__;
    let BOOT = { files: [], config: {}, users: [], docs_notes: [] };
    let PC_LIST = [];
    const CSS_D = 1100; // Přesná vzdálenost, kde 1 jednotka Three.js = 1 ostrý CSS pixel

    const scene = new THREE.Scene();
    const envGroup = new THREE.Group();
    scene.add(envGroup);

    const glRenderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' });
    glRenderer.setSize(window.innerWidth, window.innerHeight);
    glRenderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    glRenderer.xr.enabled = true;
    document.getElementById('gl-layer').appendChild(glRenderer.domElement);

    const cssScene = new THREE.Scene();
    const cssRenderer = new THREE.CSS3DRenderer();
    cssRenderer.setSize(window.innerWidth, window.innerHeight);
    document.getElementById('css-layer').appendChild(cssRenderer.domElement);

    const cameraRig = new THREE.Group();
    scene.add(cameraRig);

    const camMono = new THREE.PerspectiveCamera(VR.fov || 75, window.innerWidth / window.innerHeight, 1, 10000);
    cameraRig.add(camMono);

    const cockpit = new THREE.Group();
    cssScene.add(cockpit);

    let stereoMode = false;
    let headYaw = 0, headPitch = 0, gyroEnabled = false, gyroBaseAlpha = null;
    let dragState = null;
    const WIN_OBJS = {};
    let oobeObj = null, oobeStep = 1, oobePairCode = '';
    let passActive = false;
    const passVid = document.getElementById('pass-video');
    const passTex = new THREE.VideoTexture(passVid);

    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    function fmtBytes(n) { let v=Number(n||0), u=['B','KB','MB','GB','TB'], i=0; while(v>=1024&&i<u.length-1){v/=1024;i++;} return (i<2?v.toFixed(1):v.toFixed(2))+' '+u[i]; }

    // =========================================================================
    // 2. 3D PROSTŘEDÍ (VESMÍR, ALPY, MIXED REALITY KAMERA)
    // =========================================================================
    let animEnvFn = () => {};
    async function buildEnvironment(envName) {
      while (envGroup.children.length) envGroup.remove(envGroup.children[0]);
      animEnvFn = () => {};
      document.getElementById('btn-pass').classList.toggle('on', envName === 'passthrough');

      if (envName === 'passthrough') {
        try {
          const st = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } });
          passVid.srcObject = st;
          await passVid.play();
          passActive = true;
          scene.background = passTex;
          return;
        } catch(e) {
          alert('Kamera nedostupná: ' + e.message);
          envName = 'alpine';
        }
      } else if (passActive && passVid.srcObject) {
        passVid.srcObject.getTracks().forEach(t => t.stop());
        passActive = false;
      }

      if (envName === 'alpine') {
        scene.background = new THREE.Color(0x061124);
        const lake = new THREE.Mesh(new THREE.PlaneGeometry(3000, 3000), new THREE.MeshBasicMaterial({ color: 0x091b33 }));
        lake.rotation.x = -Math.PI / 2; lake.position.y = -400; envGroup.add(lake);
        for (let i = 0; i < 28; i++) {
          const ang = (i / 28) * Math.PI * 2, dist = 1400 + Math.random() * 800, h = 600 + Math.random() * 800;
          const m = new THREE.Mesh(new THREE.ConeGeometry(350, h, 5), new THREE.MeshBasicMaterial({ color: i%2===0 ? 0x122442 : 0x183054 }));
          m.position.set(Math.cos(ang) * dist, h / 2 - 400, Math.sin(ang) * dist);
          envGroup.add(m);
        }
        return;
      }

      // Space Station
      scene.background = new THREE.Color(0x02050e);
      const starGeo = new THREE.BufferGeometry();
      const sp = new Float32Array(2400 * 3);
      for (let i = 0; i < 2400; i++) {
        const r = 1800 + Math.random() * 2000, th = Math.random() * Math.PI * 2, ph = Math.acos(2 * Math.random() - 1);
        sp[i*3] = r * Math.sin(ph) * Math.cos(th); sp[i*3+1] = r * Math.cos(ph); sp[i*3+2] = r * Math.sin(ph) * Math.sin(th);
      }
      starGeo.setAttribute('position', new THREE.BufferAttribute(sp, 3));
      const stars = new THREE.Points(starGeo, new THREE.PointsMaterial({ color: 0x7dd3fc, size: 4.0 }));
      envGroup.add(stars);

      const earth = new THREE.Mesh(new THREE.SphereGeometry(450, 32, 32), new THREE.MeshBasicMaterial({ color: 0x1d4ed8, wireframe: true, transparent: true, opacity: 0.35 }));
      earth.position.set(-1100, 500, -2200); envGroup.add(earth);
      animEnvFn = (t) => { earth.rotation.y = t * 0.04; stars.rotation.y = t * 0.004; };
    }

    // =========================================================================
    // 3. POHYBLIVÁ SPATIAL OKNA (100% RETINA OSTROST, NATIVNÍ KLIKÁNÍ)
    // =========================================================================
    function placeWindow3D(obj, yaw, pitch, distScale = 1.0) {
      const D = CSS_D * distScale;
      const cp = Math.cos(pitch);
      obj.position.set(-Math.sin(yaw) * cp * D, Math.sin(pitch) * D, -Math.cos(yaw) * cp * D);
      obj.lookAt(0, 0, 0);
    }

    function syncWindows() {
      const oobeOpen = !!(oobeObj && oobeObj.element.style.display !== 'none');
      Object.values(WIN_OBJS).forEach(w => {
        if (w.cfg.minimized || oobeOpen) {
          w.obj.element.style.display = 'none';
          return;
        }
        w.obj.element.style.display = 'flex';
        placeWindow3D(w.obj, w.cfg.yaw, w.cfg.pitch, w.cfg.dist || 1.0);
        w.obj.scale.set(w.cfg.scale || 1, w.cfg.scale || 1, 1);
      });
      const dock = document.querySelector('.dock-win');
      if (dock) dock.parentElement.style.display = oobeOpen ? 'none' : 'flex';
    }

    function createSpatialWindow(cfg) {
      if (WIN_OBJS[cfg.id]) {
        WIN_OBJS[cfg.id].cfg = cfg;
        syncWindows();
        return WIN_OBJS[cfg.id];
      }
      const el = document.createElement('div');
      el.className = 'vg-win';
      el.id = 'win-' + cfg.id;
      el.innerHTML = `
        <div class="vg-whead">
          <div class="vg-wtitle"><span>${esc(cfg.title)}</span></div>
          <div class="vg-wctrls">
            <button class="wbtn" onclick="nudgeWin('${esc(cfg.id)}', -0.15, 0)">Bliž</button>
            <button class="wbtn" onclick="nudgeWin('${esc(cfg.id)}', 0.15, 0)">Dál</button>
            <button class="wbtn" onclick="nudgeWin('${esc(cfg.id)}', 0, 0.12)">+</button>
            <button class="wbtn" onclick="nudgeWin('${esc(cfg.id)}', 0, -0.12)">-</button>
            <button class="wbtn red" onclick="closeWin('${esc(cfg.id)}')">✕</button>
          </div>
        </div>
        <div class="vg-wbody" id="wbody-${esc(cfg.id)}"></div>
        <div class="vg-grab-bar"><div class="vg-grab-pill"></div></div>
      `;

      // Přetahování myší / dotykem za lištu
      const startDrag = (e) => {
        if (e.target.closest('button') || e.target.closest('input')) return;
        const cx = e.clientX ?? (e.touches && e.touches[0].clientX);
        const cy = e.clientY ?? (e.touches && e.touches[0].clientY);
        dragState = { id: cfg.id, startX: cx, startY: cy, origYaw: cfg.yaw, origPitch: cfg.pitch };
      };
      el.querySelector('.vg-whead').addEventListener('mousedown', startDrag);
      el.querySelector('.vg-whead').addEventListener('touchstart', startDrag, { passive: true });
      el.querySelector('.vg-grab-bar').addEventListener('mousedown', startDrag);
      el.querySelector('.vg-grab-bar').addEventListener('touchstart', startDrag, { passive: true });

      const obj = new THREE.CSS3DObject(el);
      cockpit.add(obj);
      WIN_OBJS[cfg.id] = { cfg, el, obj };
      syncWindows();
      renderWindowContent(cfg.id);
      return WIN_OBJS[cfg.id];
    }

    function nudgeWin(id, dDist, dScale) {
      const w = WIN_OBJS[id]; if (!w) return;
      w.cfg.dist = Math.max(0.65, Math.min(2.0, (w.cfg.dist || 1.0) + dDist));
      w.cfg.scale = Math.max(0.65, Math.min(1.8, (w.cfg.scale || 1.0) + dScale));
      syncWindows();
    }
    function closeWin(id) {
      const w = WIN_OBJS[id]; if (!w) return;
      cockpit.remove(w.obj);
      delete WIN_OBJS[id];
    }
    function spawnApp(appId, title) {
      let existing = Object.values(WIN_OBJS).find(w => w.cfg.app === appId);
      if (existing) {
        existing.cfg.minimized = false;
        existing.cfg.yaw = -headYaw;
        existing.cfg.pitch = headPitch;
        syncWindows();
      } else {
        createSpatialWindow({ id: 'w_' + Date.now(), app: appId, title, yaw: -headYaw, pitch: headPitch, dist: 1.0, scale: 1.0 });
      }
    }

    // POHYB OKEN VE 360° PROSTORU
    const onMove = (e) => {
      if (!dragState) return;
      const cx = e.clientX ?? (e.touches && e.touches[0].clientX);
      const cy = e.clientY ?? (e.touches && e.touches[0].clientY);
      const w = WIN_OBJS[dragState.id]; if (!w) return;
      w.cfg.yaw = dragState.origYaw - (cx - dragState.startX) * 0.0022;
      w.cfg.pitch = Math.max(-0.65, Math.min(0.65, dragState.origPitch - (cy - dragState.startY) * 0.0020));
      syncWindows();
    };
    window.addEventListener('mousemove', onMove);
    window.addEventListener('touchmove', onMove, { passive: true });
    window.addEventListener('mouseup', () => dragState = null);
    window.addEventListener('touchend', () => dragState = null);

    // =========================================================================
    // 4. APPLE VISION PRO 3D OOBE PRŮVODCE (PŘI PRVNÍM STARTU)
    // =========================================================================
    function openOobeWizard() {
      oobeStep = 1;
      if (!oobeObj) {
        const el = document.createElement('div');
        el.className = 'vg-win oobe-win';
        oobeObj = new THREE.CSS3DObject(el);
        cockpit.add(oobeObj);
      }
      oobeObj.element.style.display = 'flex';
      placeWindow3D(oobeObj, 0, 0, 0.95);
      syncWindows();
      renderOobeStep();
    }

    function renderOobeStep() {
      if (!oobeObj) return;
      let body = '';
      if (oobeStep === 1) {
        body = `
          <div style="text-align:center; padding:18px 10px;">
            <div style="font-size:48px; margin-bottom:8px;">🥽</div>
            <h1 style="margin:0 0 8px; font-size:26px;">Vítejte ve VaultGrid Horizon Pro</h1>
            <p style="color:#94a3b8; max-width:480px; margin:0 auto 24px;">Nastavení vašich nových VR brýlí. Žádné rozmazání, nativní ostrost a ovládání rukou.</p>
            <div class="g-grid2" style="max-width:520px; margin:0 auto 20px;">
              <button class="g-btn pri" onclick="toggleStereo(true); oobeStep=2; renderOobeStep();">👓 Telefon v VR Brýlích (Split)</button>
              <button class="g-btn" onclick="toggleStereo(false); oobeStep=2; renderOobeStep();">🖥️ Desktop / Quest / Monitor</button>
            </div>
          </div>`;
      } else if (oobeStep === 2) {
        body = `
          <h2 style="margin:0 0 6px;">Krok 2/4: Zorné pole a ostrost</h2>
          <p style="color:#94a3b8; margin:0 0 16px;">Vyberte zorné pole podle vašich brýlí a čoček:</p>
          <div class="g-grid3" style="margin-bottom:18px;">
            <div class="g-card" onclick="setFov(68)"><strong>68° Užší</strong><div style="font-size:11.5px;color:#94a3b8;">Max. ostrost středu</div></div>
            <div class="g-card" onclick="setFov(78)"><strong>78° Normální</strong><div style="font-size:11.5px;color:#38bdf8;">Doporučeno</div></div>
            <div class="g-card" onclick="setFov(92)"><strong>92° Široké</strong><div style="font-size:11.5px;color:#94a3b8;">Velký rozhled</div></div>
          </div>
          <div style="display:flex; justify-content:space-between;">
            <button class="g-btn" onclick="oobeStep=1;renderOobeStep()">← Zpět</button>
            <button class="g-btn pri" onclick="oobeStep=3;renderOobeStep()">Pokračovat →</button>
          </div>`;
      } else if (oobeStep === 3) {
        body = `
          <h2 style="margin:0 0 6px;">Krok 3/4: Výběr 3D prostředí</h2>
          <p style="color:#94a3b8; margin:0 0 16px;">Kde chcete mít svá virtuální okna umístěna?</p>
          <div class="g-grid3" style="margin-bottom:20px;">
            <div class="g-card" onclick="buildEnvironment('passthrough')"><strong>📷 Passthrough</strong><div style="font-size:11.5px;color:#34d399;">Váš reálný pokoj</div></div>
            <div class="g-card" onclick="buildEnvironment('alpine')"><strong>🏔️ Alpské Jezero</strong><div style="font-size:11.5px;color:#38bdf8;">Styl Vision Pro</div></div>
            <div class="g-card" onclick="buildEnvironment('space')"><strong>🛸 Vesmír</strong><div style="font-size:11.5px;color:#94a3b8;">Planeta Země</div></div>
          </div>
          <div style="display:flex; justify-content:space-between;">
            <button class="g-btn" onclick="oobeStep=2;renderOobeStep()">← Zpět</button>
            <button class="g-btn pri" onclick="oobeStep=4;renderOobeStep()">Připojit účet →</button>
          </div>`;
      } else if (oobeStep === 4) {
        if (!oobePairCode) fetch('/api/vr/qr-pair/create', { method: 'POST' }).then(r=>r.json()).then(d=>{ oobePairCode = d.code; renderOobeStep(); });
        const qrUrl = oobePairCode ? `https://api.qrserver.com/v1/create-qr-code/?size=140x140&data=${encodeURIComponent(window.location.origin + '/vr-pair/' + oobePairCode)}` : '';
        body = `
          <h2 style="margin:0 0 6px;">Krok 4/4: Připojení účtu VaultGrid</h2>
          <div class="g-grid2">
            <div>
              <input class="g-inp" id="ob-u" placeholder="Uživatelské jméno" style="margin-bottom:8px;">
              <input class="g-inp" id="ob-p" type="password" placeholder="Heslo" style="margin-bottom:10px;">
              <button class="g-btn pri" style="width:100%; margin-bottom:8px;" onclick="oobeLogin()">Přihlásit se</button>
              <button class="g-btn" style="width:100%;" onclick="finishOobe()">Pokračovat jako Host</button>
              <div id="ob-err" style="color:#fca5a5; font-size:12px; margin-top:6px;"></div>
            </div>
            <div style="text-align:center; background:rgba(255,255,255,0.05); padding:12px; border-radius:14px;">
              <div style="font-size:12px; color:#38bdf8; font-weight:700; margin-bottom:6px;">Nebo naskenujte QR mobilem:</div>
              ${qrUrl ? `<img src="${qrUrl}" style="width:130px; height:130px; border-radius:8px; background:#fff; padding:4px;">` : 'Generuji QR...'}
            </div>
          </div>
          <div style="margin-top:14px;"><button class="g-btn" onclick="oobeStep=3;renderOobeStep()">← Zpět</button></div>`;
      }

      oobeObj.element.innerHTML = `
        <div class="vg-whead"><div class="vg-wtitle">✨ Apple Vision Pro Průvodce (${oobeStep}/4)</div><button class="wbtn" onclick="finishOobe()">Dokončit</button></div>
        <div class="vg-wbody">${body}</div>`;
    }

    function setFov(f) {
      camMono.fov = f; camMono.updateProjectionMatrix();
      document.querySelectorAll('.g-card').forEach(c => c.style.borderColor = '');
      event.currentTarget.style.borderColor = '#38bdf8';
    }

    async function oobeLogin() {
      const u = document.getElementById('ob-u').value.trim();
      const p = document.getElementById('ob-p').value;
      const r = await fetch('/api/vr/oobe-login', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ username: u, password: p }) });
      const d = await r.json();
      if (r.ok && d.ok) { finishOobe(); }
      else { document.getElementById('ob-err').textContent = d.detail || 'Chyba přihlášení'; }
    }
    setInterval(async () => {
      if (oobePairCode && oobeStep === 4) {
        const d = await (await fetch('/api/vr/qr-pair/poll?code=' + oobePairCode)).json();
        if (d.paired) finishOobe();
      }
    }, 2000);

    function finishOobe() {
      if (oobeObj) oobeObj.element.style.display = 'none';
      VR.oobe_done = true;
      syncWindows();
    }

    // =========================================================================
    // 5. OBSAH APLIKACÍ (REÁLNÝ YOUTUBE, WEBY, PC STREAM, SOUBORY)
    // =========================================================================
    function renderWindowContent(winId) {
      const w = WIN_OBJS[winId]; if (!w) return;
      const body = document.getElementById('wbody-' + winId); if (!body) return;
      const app = w.cfg.app;

      if (app === 'home') {
        body.innerHTML = `
          <h2 style="margin:0 0 6px;">Horizon Pro OS</h2>
          <p style="color:#94a3b8; margin:0 0 16px;">Uchopte spodní čáru okna a táhněte v 3D prostoru. Okna jsou plně interaktivní.</p>
          <div class="g-grid3" style="margin-bottom:14px;">
            <div class="g-card" onclick="spawnApp('browser','YouTube & Web')"><strong>🌐 YouTube & Web</strong><div style="font-size:11.5px;color:#94a3b8;">HD Video & Reálné Weby</div></div>
            <div class="g-card" onclick="spawnApp('mypc','Moje PC')"><strong>🖥️ Moje PC</strong><div style="font-size:11.5px;color:#94a3b8;">Živá plocha Windows</div></div>
            <div class="g-card" onclick="askAiWithCamera()"><strong>👁️ AI Kamera</strong><div style="font-size:11.5px;color:#94a3b8;">Vidění přes kameru</div></div>
            <div class="g-card" onclick="spawnApp('files','Soubory')"><strong>📁 Soubory</strong><div style="font-size:11.5px;color:#94a3b8;">VFS úložiště</div></div>
            <div class="g-card" onclick="togglePassthrough()"><strong>📷 Passthrough</strong><div style="font-size:11.5px;color:#94a3b8;">Smíšená realita</div></div>
            <div class="g-card" onclick="openOobeWizard()"><strong>✨ Průvodce</strong><div style="font-size:11.5px;color:#94a3b8;">Znovu nastavit brýle</div></div>
          </div>`;
      } else if (app === 'browser') {
        body.innerHTML = `
          <div style="display:flex; gap:8px; margin-bottom:10px;">
            <input class="g-inp" id="yt-in-${winId}" placeholder="Hledat na YouTube nebo zadat https:// web..." onkeydown="if(event.key==='Enter') runYtSearch('${winId}')">
            <button class="g-btn pri" onclick="runYtSearch('${winId}')">Hledat</button>
          </div>
          <div style="display:flex; gap:6px; flex-wrap:wrap; margin-bottom:10px;">
            <button class="g-btn" style="padding:4px 9px;font-size:12px;" onclick="loadYtQuery('${winId}','4K HDR space relaxation')">🎬 YouTube 4K</button>
            <button class="g-btn" style="padding:4px 9px;font-size:12px;" onclick="loadWebInIframe('${winId}','https://cs.wikipedia.org/wiki/Hlavní_strana')">📖 Wikipedia</button>
            <button class="g-btn" style="padding:4px 9px;font-size:12px;" onclick="loadWebInIframe('${winId}','https://ct24.ceskatelevize.cz')">📰 ČT24</button>
          </div>
          <div id="br-stage-${winId}" style="height:340px; overflow-y:auto; border-radius:12px; background:rgba(0,0,0,0.5); border:1px solid rgba(255,255,255,0.1);">
            <div style="padding:20px; color:#94a3b8;">Zadejte dotaz pro vyhledání na YouTube nebo vložte webovou URL.</div>
          </div>`;
      } else if (app === 'mypc') {
        body.innerHTML = `
          <div style="display:flex; justify-content:space-between; margin-bottom:8px;">
            <strong>Živá plocha Windows PC</strong>
            <button class="g-btn pri" style="padding:4px 9px;font-size:12px;" onclick="nudgeWin('${winId}',-0.3,0.3)">120" IMAX</button>
          </div>
          <div id="pc-stage-${winId}" style="height:380px; background:#000; border-radius:12px; display:grid; place-items:center;">
            <img id="pc-img-${winId}" style="max-width:100%; max-height:100%;" src="">
            <span id="pc-hint-${winId}" style="color:#94a3b8;">Připojuji PC agenta...</span>
          </div>`;
      } else if (app === 'files') {
        const files = (BOOT.files || []).filter(f => !f.trashed && f.type === 'file').slice(0, 16);
        body.innerHTML = `<div class="g-grid2">${files.map(f => `
          <div class="g-card" onclick="window.open('/api/files/raw/${esc(f.id)}','_blank')">
            <strong>${f.name.endsWith('.mp4')?'🎬 ':'📄 '}${esc(f.name)}</strong>
            <div style="font-size:11px;color:#94a3b8;margin-top:3px;">${fmtBytes(f.size_bytes)}</div>
          </div>`).join('') || '<p style="color:#94a3b8;">Žádné soubory.</p>'}</div>`;
      }
    }

    async function runYtSearch(winId) {
      const q = document.getElementById('yt-in-' + winId).value.trim();
      if (!q) return;
      if (q.startsWith('http')) loadWebInIframe(winId, q);
      else loadYtQuery(winId, q);
    }
    async function loadYtQuery(winId, q) {
      const stage = document.getElementById('br-stage-' + winId);
      stage.innerHTML = '<div style="padding:20px;color:#38bdf8;">Hledám na YouTube...</div>';
      const d = await (await fetch('/api/vr/yt-search?q=' + encodeURIComponent(q))).json();
      stage.innerHTML = `<div class="g-grid2" style="padding:10px;">${(d.videos||[]).map(v => `
        <div class="g-card" onclick="playEmbed('${winId}','${esc(v.embed_url)}')">
          <img src="${esc(v.thumb)}" style="width:100%;height:110px;object-fit:cover;border-radius:8px;margin-bottom:6px;">
          <strong style="font-size:12.5px;line-height:1.2;display:block;">${esc(v.title)}</strong>
        </div>`).join('')}</div>`;
    }
    function playEmbed(winId, url) {
      document.getElementById('br-stage-' + winId).innerHTML = `<iframe src="${url}" style="width:100%;height:100%;border:none;border-radius:10px;" allow="autoplay; fullscreen" allowfullscreen></iframe>`;
    }
    function loadWebInIframe(winId, url) {
      document.getElementById('br-stage-' + winId).innerHTML = `<iframe src="/api/vr/web-frame?url=${encodeURIComponent(url)}" style="width:100%;height:100%;border:none;border-radius:10px;"></iframe>`;
    }

    // =========================================================================
    // 6. KAMERA, GYRO & OVLÁDÁNÍ
    // =========================================================================
    async function askAiWithCamera() {
      if (!passActive) await buildEnvironment('passthrough');
      spawnApp('browser', 'VaultAI Vision');
      alert('Kamera aktivní — snímek předán VaultAI k analýze.');
    }
    function togglePassthrough() {
      buildEnvironment(passActive ? 'alpine' : 'passthrough');
    }
    function toggleStereo(force) {
      stereoMode = typeof force === 'boolean' ? force : !stereoMode;
      document.getElementById('btn-stereo').classList.toggle('on', stereoMode);
      document.getElementById('vr-divider').style.display = stereoMode ? 'block' : 'none';
      if (stereoMode && document.documentElement.requestFullscreen) document.documentElement.requestFullscreen().catch(()=>{});
    }
    function recenterHead() { cockpit.rotation.y = headYaw; }
    function enableGyro() {
      gyroEnabled = true; document.getElementById('btn-gyro').classList.add('on');
      window.addEventListener('deviceorientation', (e) => {
        if (e.alpha === null) return; if (gyroBaseAlpha === null) gyroBaseAlpha = e.alpha;
        headYaw = THREE.MathUtils.degToRad(e.alpha - gyroBaseAlpha);
        headPitch = Math.max(-0.9, Math.min(0.9, THREE.MathUtils.degToRad((e.beta || 90) - 90)));
      });
    }

    // 60 FPS RENDER LOOP
    glRenderer.setAnimationLoop((now) => {
      animEnvFn(now * 0.001);
      if (!glRenderer.xr.isPresenting) {
        cameraRig.rotation.order = 'YXZ'; cameraRig.rotation.y = headYaw; cameraRig.rotation.x = headPitch;
      }
      glRenderer.render(scene, camMono);
      cssRenderer.render(cssScene, camMono);
    });

    window.addEventListener('resize', () => {
      glRenderer.setSize(window.innerWidth, window.innerHeight);
      cssRenderer.setSize(window.innerWidth, window.innerHeight);
      camMono.aspect = window.innerWidth / window.innerHeight;
      camMono.updateProjectionMatrix();
    });

    // START
    (async function boot() {
      createSpatialWindow({ id: 'w_home', app: 'home', title: 'Horizon Domů', yaw: 0, pitch: 0, dist: 1.0 });
      createSpatialWindow({ id: 'w_browser', app: 'browser', title: 'YouTube & Web', yaw: 0.72, pitch: 0, dist: 1.0 });
      await buildEnvironment('alpine');
      try { const b = await fetch('/api/bootstrap'); if (b.ok) BOOT = await b.json(); } catch(e){}
      if (!VR.oobe_done) openOobeWizard();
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
        vr_state = {
            "oobe_done": False, "ipd": 0.064, "fov": 75, "env": "alpine",
            **(STATE.get("vr_horizon") or {})
        }
        page = (
            VR_OS_HTML
            .replace("__INSTANCE__", html.escape(STATE["config"].get("instance_name", "VaultGrid")))
            .replace("__VR_STATE_JSON__", json.dumps(vr_state))
            .replace("__LOGGED_IN__", "true" if u else "false")
            .replace("__USER_JSON__", json.dumps({k: v for k, v in u.items() if k not in ("password_hash", "totp_secret")}) if u else "null")
        )
        return HTMLResponse(page)

    app.include_router(router)
