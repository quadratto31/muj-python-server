import html
import json
from typing import Dict, Any
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app._vr_styles import VR_PRO_CSS
from app._vr_env import VR_ENV_AND_HANDS_JS
from app._vr_wm import VR_WM_JS
from app._vr_apps import VR_APPS_JS
from app.vr_backend import DEFAULT_HORIZON_STATE

VR_OS_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <link rel="manifest" href="/manifest.json">
  <title>__INSTANCE__ — VaultGrid Horizon Pro VR OS</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
  <script src="https://cdn.jsdelivr.net/npm/three@0.147.0/build/three.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/three@0.147.0/examples/js/renderers/CSS3DRenderer.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/@mediapipe/hands@0.4.1675469240/hands.js" crossorigin="anonymous"></script>
  <style>__VR_PRO_CSS__</style>
</head>
<body>
  <div id="hud">
    <button class="hbtn" id="btn-webxr" onclick="enterWebXR()" style="display:none; background:#10b981; color:#040711;">🥽 WebXR</button>
    <button class="hbtn" id="btn-hands" onclick="toggleHandTracking()">🖐️ Ruce</button>
    <button class="hbtn" id="btn-pass" onclick="togglePassthroughAsync()">📷 Passthrough MR</button>
    <button class="hbtn" id="btn-stereo" onclick="toggleStereo()">👓 VR Split</button>
    <button class="hbtn" id="btn-gyro" onclick="enableGyro()">🧭 Gyro</button>
    <button class="hbtn" onclick="recenterHead()">🎯 Centr</button>
    <button class="hbtn" onclick="askAiWithCamera()" style="background:#6366f1;">👁️ AI Kamera</button>
    <button class="hbtn" onclick="openOobeWizard()">✨ Průvodce</button>
    <a class="hbtn" href="/vr-remote" target="_blank">📱 Ovladač</a>
    <button class="hbtn" onclick="toggleHud()">👁️</button>
    <a class="hbtn" href="/">OMV</a>
  </div>

  <div id="vr-err-banner" style="display:none;position:fixed;top:64px;left:50%;transform:translateX(-50%);z-index:999;background:rgba(220,38,38,0.95);color:#fff;padding:12px 18px;border-radius:12px;max-width:92vw;font-family:monospace;font-size:12.5px;"></div>

  <div id="gl-layer"></div>
  <div id="css-layer-l"></div>
  <div id="css-layer-r"></div>
  <div id="vr-divider"></div>
  <div id="vr-pointer"></div>
  <div id="vr-toasts"></div>
  <div id="status-bar">Horizon Pro OS • Chyťte okno za lištu a táhněte v 3D • Štípnutí rukou / Dwell-Click / Xbox / /vr-remote</div>

  <video id="pass-video" autoplay playsinline muted style="display:none;"></video>
  <canvas id="pass-canvas" style="display:none;"></canvas>
  <audio id="vr-audio" crossorigin="anonymous" style="display:none;"></audio>

  <script>
    function showVrErr(msg) {
      var b = document.getElementById('vr-err-banner');
      if (b) { b.style.display = 'block'; b.textContent = msg; }
    }
    window.onerror = function(msg, src, line) {
      showVrErr('JS Error (radek ' + line + '): ' + msg);
    };
    window.addEventListener('unhandledrejection', function(e) {
      showVrErr('Promise Error: ' + (e.reason && e.reason.message ? e.reason.message : e.reason));
    });
    if (typeof THREE === 'undefined' || typeof THREE.CSS3DRenderer === 'undefined') {
      showVrErr('Chyba načtení Three.js / CSS3DRenderer z CDN (zkontrolujte internet nebo blokátor reklam).');
    }

    __VR_ENV_AND_HANDS_JS__
    __VR_WM_JS__
    __VR_APPS_JS__

    // =========================================================================
    // 6. HLAVNÍ AKCE, OVLÁDÁNÍ RUKOU, XBOX, DWELL-CLICK & 60 FPS RENDER SMYČKA
    // =========================================================================
    const audioEl = document.getElementById('vr-audio');

    function updateViewportSizes() {
      const w = window.innerWidth, h = window.innerHeight;
      glRenderer.setSize(w, h);
      camMono.aspect = w / h; camMono.updateProjectionMatrix();
      camL.aspect = (w / 2) / h; camL.updateProjectionMatrix();
      camR.aspect = (w / 2) / h; camR.updateProjectionMatrix();
      cssCamMono.aspect = w / h; cssCamMono.updateProjectionMatrix();
      cssCamL.aspect = (w / 2) / h; cssCamL.updateProjectionMatrix();
      cssCamR.aspect = (w / 2) / h; cssCamR.updateProjectionMatrix();
      cssRendererL.setSize(stereoMode ? w / 2 : w, h);
      cssRendererR.setSize(w / 2, h);
    }

    async function saveHorizonState() {
      fetch('/api/vr/horizon/state', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(VR) }).catch(()=>{});
    }
    async function updateVrSetting(k, v, rerenderSettings = true) {
      VR[k] = v;
      if (k === 'ipd') { camL.position.x = -v / 2; camR.position.x = v / 2; }
      if (k === 'fov') { camMono.fov = v; camL.fov = v; camR.fov = v; camMono.updateProjectionMatrix(); camL.updateProjectionMatrix(); camR.updateProjectionMatrix(); }
      if (k === 'pixel_ratio') { glRenderer.setPixelRatio(Math.min(window.devicePixelRatio, Number(v) || 1.5)); }
      if (k === 'env') { await buildEnvironment(scene, v, !!VR.hand_tracking, VR.hand_cam || 'environment'); document.getElementById('btn-pass').classList.toggle('on', v === 'passthrough'); }
      if (rerenderSettings) {
        Object.values(WIN_OBJS).filter(w => w.cfg.app === 'settings').forEach(w => renderWindowContent(w.cfg.id));
      }
      saveHorizonState();
    }

    function applyPreset(p) {
      VGSound.whoosh();
      if (p === 'triad') {
        VR.windows = [
          { id: 'w_home', app: 'home', title: 'Horizon Domů', yaw: 0.0, pitch: 0.04, dist: 3.4, scale: 1.0, minimized: false },
          { id: 'w_browser', app: 'browser', title: 'Prohlížeč & YouTube', yaw: 0.74, pitch: 0.04, dist: 3.4, scale: 0.95, minimized: false },
          { id: 'w_ai', app: 'ai', title: 'VaultAI Vision', yaw: -0.74, pitch: 0.04, dist: 3.4, scale: 0.95, minimized: false },
        ];
      } else if (p === 'work') {
        VR.windows = [
          { id: 'w_pc', app: 'mypc', title: 'Moje PC (TeamViewer)', yaw: 0.0, pitch: 0.05, dist: 3.1, scale: 1.15, minimized: false },
          { id: 'w_br', app: 'browser', title: 'YouTube & Web', yaw: 0.78, pitch: 0.05, dist: 3.3, scale: 0.95, minimized: false },
          { id: 'w_nt', app: 'notes', title: 'Poznámky', yaw: -0.78, pitch: 0.05, dist: 3.3, scale: 0.9, minimized: false },
        ];
      } else if (p === 'imax') {
        VR.windows = [{ id: 'w_imax', app: 'cinema', title: '120" IMAX Kino', yaw: 0.0, pitch: 0.08, dist: 3.5, scale: 1.65, minimized: false }];
      }
      Object.keys(WIN_OBJS).forEach(id => { cockpitRoot.remove(WIN_OBJS[id].objL); cockpitRootR.remove(WIN_OBJS[id].objR); delete WIN_OBJS[id]; });
      VR.windows.forEach(createSpatialWindow);
      renderDock3D();
      saveHorizonState();
    }

    async function loadSystemData() {
      try {
        const b = await fetch('/api/bootstrap');
        if (b.ok) { BOOT = await b.json(); LOGGED_IN = true; CUR_USER = BOOT.user; }
        const p = await fetch('/api/pc/status');
        if (p.ok) PC_LIST = (await p.json()).agents || [];
      } catch (e) {}
      Object.keys(WIN_OBJS).forEach(id => {
        if (!WIN_OBJS[id].el.querySelector('iframe')) renderWindowContent(id);
      });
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
      if (d.provider === 'MISSING_KEY' || String(d.answer || '').includes('GEMINI_API_KEY')) return;
      try {
        const ttsRes = await fetch('/api/astra/tts', {
          method: 'POST', headers: {'Content-Type':'application/json'},
          body: JSON.stringify({ text: String(d.answer || '').replace(/[*#`]/g, '') })
        });
        if (ttsRes.ok) {
          audioEl.src = URL.createObjectURL(await ttsRes.blob());
          audioEl.play();
        }
      } catch (e) {}
    }

    function startVrVoice() {
      const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SR) return vrToast('Hlasové zadávání není v tomto prohlížeči podporováno.');
      const rec = new SR(); rec.lang = 'cs-CZ';
      rec.onresult = (e) => askAiWithCamera(e.results[0][0].transcript);
      rec.start();
    }

    async function pcInput(aid, cmd, extra) {
      await fetch('/api/pc/input', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: aid, cmd, ...extra }) });
    }
    function pcScreenClick(ev, aid, btn = 'left') {
      const r = ev.target.getBoundingClientRect();
      pcInput(aid, 'mouse_click', { x_pct: (ev.clientX - r.left) / r.width, y_pct: (ev.clientY - r.top) / r.height, button: btn });
    }
    function pcTypePrompt(aid) { open3DKeyboard('', txt => pcInput(aid, 'key_text', { text: txt })); }
    function wakePc(aid) { fetch('/api/pc/wake', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: aid }) }); vrToast('Wake-on-LAN paket odeslán!'); }

    setInterval(async () => {
      const pcWin = Object.values(WIN_OBJS).find(w => w.cfg.app === 'mypc' && !w.cfg.minimized);
      if (pcWin && activePcId && !pcLoopBusy) {
        pcLoopBusy = true;
        try {
          const d = await (await fetch('/api/pc/screenshot', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: activePcId }) })).json();
          if (d.ok && d.b64) {
            pcScreenSrc = 'data:image/jpeg;base64,' + d.b64;
            const img = document.getElementById('pc-img-' + pcWin.cfg.id);
            if (img) img.src = pcScreenSrc;
          }
        } catch (e) {} finally { pcLoopBusy = false; }
      }
    }, 220);

    async function togglePassthroughAsync() {
      if (VR.env === 'passthrough') await updateVrSetting('env', 'alpine', true);
      else await updateVrSetting('env', 'passthrough', true);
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
      VR.stereo = stereoMode;
      document.getElementById('btn-stereo').classList.toggle('on', stereoMode);
      document.getElementById('vr-divider').style.display = stereoMode ? 'block' : 'none';
      document.getElementById('css-layer-l').style.width = stereoMode ? '50vw' : '100vw';
      document.getElementById('css-layer-r').style.display = stereoMode ? 'block' : 'none';
      updateViewportSizes();
      syncAllWindowTransforms();
      syncStereoMirrors();
      if (stereoMode && document.documentElement.requestFullscreen) document.documentElement.requestFullscreen().catch(()=>{});
      saveHorizonState();
    }
    function toggleHud() { const h = document.getElementById('hud'); h.style.opacity = h.style.opacity === '0' ? '1' : '0'; }
    function recenterHead() { cockpitRoot.rotation.y = headYaw; cockpitRootR.rotation.y = headYaw; VGSound.whoosh(); vrToast('Pohled vycentrován'); }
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

    window.addEventListener('pointermove', (e) => {
      if (!dragState) return;
      const w = WIN_OBJS[dragState.id]; if (!w) return;
      w.cfg.yaw = dragState.origYaw - (e.clientX - dragState.startX) * 0.0032;
      w.cfg.pitch = Math.max(-0.85, Math.min(0.95, dragState.origPitch - (e.clientY - dragState.startY) * 0.0025));
      if (w.cfg.pinned) { w.cfg.pinYawOffset = w.cfg.yaw + headYaw; w.cfg.pinPitchOffset = w.cfg.pitch - headPitch; }
      syncAllWindowTransforms();
    });
    window.addEventListener('pointerup', () => {
      if (dragState) { dragState = null; document.body.classList.remove('is-dragging'); saveHorizonState(); }
    });

    let lastHoverTarget = null, hoverSince = 0, handDragWin = null, handPrevX = 0, handPrevY = 0, lastHitCheck = 0;
    const ptrEl = document.getElementById('vr-pointer');

    function handleVirtualPointer(nx, ny, isPinch, wasPinch) {
      ptrX = (nx * 0.5 + 0.5) * (stereoMode ? window.innerWidth / 2 : window.innerWidth);
      ptrY = (-ny * 0.5 + 0.5) * window.innerHeight;
      ptrEl.style.display = 'block';
      ptrEl.style.left = ptrX + 'px';
      ptrEl.style.top = ptrY + 'px';
      ptrEl.classList.toggle('pinch', isPinch);

      const now = performance.now();
      let target = lastHoverTarget, rawEl = null;
      if (isPinch !== wasPinch || (now - lastHitCheck) > 85) {
        lastHitCheck = now;
        rawEl = document.elementFromPoint(ptrX, ptrY);
        target = rawEl ? (rawEl.closest('.vg-interactive') || rawEl) : null;
        if (target !== lastHoverTarget) {
          if (lastHoverTarget && lastHoverTarget.classList) lastHoverTarget.classList.remove('vg-hover');
          lastHoverTarget = target;
          hoverSince = now;
          if (target && target.classList && target.classList.contains('vg-interactive')) {
            target.classList.add('vg-hover');
            VGSound.hover();
          }
        }
      }

      if (isPinch && !wasPinch) {
        VGSound.pinch();
        if (!rawEl) rawEl = document.elementFromPoint(ptrX, ptrY);
        const dragHandle = rawEl ? rawEl.closest('[data-drag]') : null;
        if (dragHandle) {
          const w = WIN_OBJS[dragHandle.dataset.drag];
          if (w) { handDragWin = w; handPrevX = nx; handPrevY = ny; document.body.classList.add('is-dragging'); }
        } else if (target) {
          target.click();
        }
      } else if (isPinch && handDragWin) {
        handDragWin.cfg.yaw -= (nx - handPrevX) * 1.65;
        handDragWin.cfg.pitch = Math.max(-0.85, Math.min(0.95, handDragWin.cfg.pitch + (ny - handPrevY) * 1.25));
        handPrevX = nx; handPrevY = ny;
        syncAllWindowTransforms();
      } else if (!isPinch && handDragWin) {
        handDragWin = null; document.body.classList.remove('is-dragging'); saveHorizonState();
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
        pointerVisible = true;
        const curNx = (ptrX / (stereoMode ? window.innerWidth / 2 : window.innerWidth)) * 2 - 1 + lx * 0.025;
        const curNy = -(ptrY / window.innerHeight) * 2 + 1 - ly * 0.025;
        handleVirtualPointer(Math.max(-0.95, Math.min(0.95, curNx)), Math.max(-0.95, Math.min(0.95, curNy)), !!(gp.buttons[0] && gp.buttons[0].pressed), !!prevBtn[0]);
      } else if (gp.buttons[0] && gp.buttons[0].pressed && !prevBtn[0]) {
        const el = document.elementFromPoint(ptrX, ptrY);
        const t = el ? (el.closest('.vg-interactive') || el) : null;
        if (t) { VGSound.click(); t.click(); }
      }
      if (gp.buttons[1] && gp.buttons[1].pressed && !prevBtn[1]) recenterHead();
      if (gp.buttons[2] && gp.buttons[2].pressed && !prevBtn[2]) open3DKeyboard('', txt => askAiWithCamera(txt));
      if (gp.buttons[3] && gp.buttons[3].pressed && !prevBtn[3]) applyPreset('imax');
      if (gp.buttons[9] && gp.buttons[9].pressed && !prevBtn[9]) toggleStereo();
      gp.buttons.forEach((b, i) => prevBtn[i] = b.pressed);
    }

    const proto = location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsSync = new WebSocket(`${proto}//${location.host}/ws/vr-sync?role=headset`);
    wsSync.onmessage = (ev) => {
      const m = JSON.parse(ev.data), d = m.data || {};
      if (m.type === 'cursor_delta') {
        pointerVisible = true;
        const curNx = (ptrX / (stereoMode ? window.innerWidth / 2 : window.innerWidth)) * 2 - 1 + (d.dx || 0);
        const curNy = -(ptrY / window.innerHeight) * 2 + 1 + (d.dy || 0);
        handleVirtualPointer(Math.max(-0.95, Math.min(0.95, curNx)), Math.max(-0.95, Math.min(0.95, curNy)), false, false);
      } else if (m.type === 'click') {
        const el = document.elementFromPoint(ptrX, ptrY);
        const t = el ? (el.closest('.vg-interactive') || el) : null;
        if (t) { VGSound.click(); t.click(); }
      } else if (m.type === 'recenter') recenterHead();
      else if (m.type === 'app') spawnOrFocusApp(d.app, d.app.toUpperCase());
      else if (m.type === 'setting') updateVrSetting(Object.keys(d)[0], Object.values(d)[0], true);
      else if (m.type === 'text') askAiWithCamera(d.text);
    };

    glRenderer.setAnimationLoop((now) => {
      animEnvFn(now * 0.001);
      pollXbox();

      if (HandTracker.handDetected && VR.hand_tracking) {
        pointerVisible = true;
        handleVirtualPointer(HandTracker.cursorX, HandTracker.cursorY, HandTracker.pinching, HandTracker.wasPinching);
      } else if (stereoMode && gyroEnabled && VR.dwell && !pointerVisible) {
        handleVirtualPointer(0, 0, false, false);
        if (lastHoverTarget && lastHoverTarget.classList && lastHoverTarget.classList.contains('vg-interactive')) {
          const elapsed = now - hoverSince;
          ptrEl.classList.toggle('dwell', elapsed > 250);
          if (elapsed > 1100) { hoverSince = now + 1500; VGSound.click(); lastHoverTarget.click(); }
        } else {
          ptrEl.classList.remove('dwell');
        }
      }

      if (!glRenderer.xr.isPresenting) {
        cameraRig.rotation.order = 'YXZ'; cameraRig.rotation.y = headYaw; cameraRig.rotation.x = headPitch;
      }
      if (Object.values(WIN_OBJS).some(w => w.cfg.pinned) || kbVisible || (oobeObjL && oobeObjL.visible)) {
        syncAllWindowTransforms();
      }

      if (glRenderer.xr.isPresenting) {
        glRenderer.render(scene, camMono);
      } else if (stereoMode) {
        const w = window.innerWidth, h = window.innerHeight;
        glRenderer.setScissorTest(true);
        glRenderer.setViewport(0, 0, w / 2, h); glRenderer.setScissor(0, 0, w / 2, h);
        glRenderer.render(scene, camL); cssRendererL.render(cssSceneL, camL);

        glRenderer.setViewport(w / 2, 0, w / 2, h); glRenderer.setScissor(w / 2, 0, w / 2, h);
        glRenderer.render(scene, camR); cssRendererR.render(cssSceneR, camR);
      } else {
        const w = window.innerWidth, h = window.innerHeight;
        glRenderer.setScissorTest(false); glRenderer.setViewport(0, 0, w, h);
        glRenderer.render(scene, camMono); cssRendererL.render(cssSceneL, camMono);
      }
    });

    window.addEventListener('resize', updateViewportSizes);

    (async function bootHorizon() {
      updateViewportSizes();
      createDock3D();
      (VR.windows || []).forEach(createSpatialWindow);
      await buildEnvironment(scene, VR.env || 'alpine', !!VR.hand_tracking, VR.hand_cam || 'environment');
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
            .replace("__VR_PRO_CSS__", VR_PRO_CSS)
            .replace("__VR_ENV_AND_HANDS_JS__", VR_ENV_AND_HANDS_JS)
            .replace("__VR_WM_JS__", VR_WM_JS)
            .replace("__VR_APPS_JS__", VR_APPS_JS)
            .replace("__VR_STATE_JSON__", json.dumps(vr_state))
            .replace("__LOGGED_IN__", "true" if u else "false")
            .replace("__USER_JSON__", user_json)
        )
        return HTMLResponse(page)

    app.include_router(router)
