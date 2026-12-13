# Kompletní 3D Window Manager, OOBE Průvodce a Ovládání (Ruce + Xbox + Dwell + Mobilní Ovladač)

VR_WM_JS = r"""
// ============================================================================
// 1. INICIALIZACE SCÉNY, DUAL CSS3D STEREO & GLOBÁLNÍ STAV
// ============================================================================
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

const CSS_UNIT = 320;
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

// Ostrá 1:1 kamera pro CSS3D (žádné scale 0.0031 -> ostré písmo a funkční klikání!)
const cssCameraRig = new THREE.Group();
cssCameraRig.position.set(0, 1.65 * CSS_UNIT, 0);
const cssCamMono = new THREE.PerspectiveCamera(VR.fov || 78, window.innerWidth / window.innerHeight, 10, 80000);
const cssCamL = new THREE.PerspectiveCamera(VR.fov || 78, (window.innerWidth / 2) / window.innerHeight, 10, 80000);
const cssCamR = new THREE.PerspectiveCamera(VR.fov || 78, (window.innerWidth / 2) / window.innerHeight, 10, 80000);
cssCamL.position.x = -((VR.ipd || 0.064) / 2) * CSS_UNIT;
cssCamR.position.x = ((VR.ipd || 0.064) / 2) * CSS_UNIT;
cssCameraRig.add(cssCamMono, cssCamL, cssCamR);
cssSceneL.add(cssCameraRig);

const cockpitRoot = new THREE.Group();
cssSceneL.add(cockpitRoot);
const cockpitRootR = new THREE.Group();
cssSceneR.add(cockpitRootR);
cssSceneR.add(cockpitRootR);

let stereoMode = !!VR.stereo;
let headYaw = 0, headPitch = 0, gyroEnabled = false, gyroBaseAlpha = null;
let ptrX = window.innerWidth / 2, ptrY = window.innerHeight / 2;
let pointerVisible = false;
let activeWinId = null;

function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
function fmtBytes(n) { let v=Number(n||0), u=['B','KB','MB','GB','TB'], i=0; while(v>=1024&&i<u.length-1){v/=1024;i++;} return (i<2?v.toFixed(1):v.toFixed(2))+' '+u[i]; }

function vrToast(msg) {
  const box = document.getElementById('vr-toasts');
  const el = document.createElement('div');
  el.className = 'vr-toast';
  el.textContent = msg;
  box.appendChild(el);
  setTimeout(() => el.remove(), 3400);
}

if (navigator.xr) {
  navigator.xr.isSessionSupported('immersive-vr').then(ok => {
    if (ok) document.getElementById('btn-webxr').style.display = 'inline-flex';
  }).catch(() => {});
}
async function enterWebXR() {
  try {
    const s = await navigator.xr.requestSession('immersive-vr', { optionalFeatures: ['local-floor', 'bounded-floor', 'hand-tracking'] });
    glRenderer.xr.setSession(s);
    vrToast('Spuštěn oficiální WebXR režim');
  } catch (e) { alert('WebXR: ' + e.message); }
}

// ============================================================================
// 2. SPATIAL WINDOW MANAGER (POHYB, ŠKÁLOVÁNÍ, PINNING, DUAL STEREO MIRROR)
// ============================================================================
const WIN_OBJS = {};
let dragState = null;
let dockObjL = null, dockObjR = null;
let kbObjL = null, kbObjR = null, kbVisible = false, kbText = '', kbCallback = null;
let oobeObjL = null, oobeObjR = null, oobeStep = 1, oobePairCode = '';

function placeObjInSphere(obj, yaw, pitch, dist, scale) {
  const D = dist * CSS_UNIT;
  const cp = Math.cos(pitch);
  obj.position.set(
    -Math.sin(yaw) * cp * D,
    1.65 * CSS_UNIT + Math.sin(pitch) * D,
    -Math.cos(yaw) * cp * D
  );
  obj.lookAt(0, 1.65 * CSS_UNIT, 0);
  const s = scale || 1.0;
  obj.scale.set(s, s, s);
}

function syncAllWindowTransforms() {
  const oobeOpen = !!(oobeObjL && oobeObjL.visible);
  Object.values(WIN_OBJS).forEach(w => {
    w.el.classList.toggle('active-win', w.cfg.id === activeWinId);
    if (w.cfg.minimized || oobeOpen) {
      w.objL.visible = false; w.objR.visible = false;
      return;
    }
    w.objL.visible = true;
    w.objR.visible = stereoMode;
    const effYaw = w.cfg.pinned ? (-headYaw + (w.cfg.pinYawOffset || 0)) : w.cfg.yaw;
    const effPitch = w.cfg.pinned ? (headPitch + (w.cfg.pinPitchOffset || 0)) : w.cfg.pitch;
    placeObjInSphere(w.objL, effYaw, effPitch, w.cfg.dist, w.cfg.scale);
    placeObjInSphere(w.objR, effYaw, effPitch, w.cfg.dist, w.cfg.scale);
  });

  if (dockObjL && dockObjR) {
    dockObjL.visible = !oobeOpen; dockObjR.visible = !oobeOpen && stereoMode;
    placeObjInSphere(dockObjL, -headYaw, Math.max(-0.55, headPitch - 0.44), 2.55, 0.85);
    placeObjInSphere(dockObjR, -headYaw, Math.max(-0.55, headPitch - 0.44), 2.55, 0.85);
  }
  if (kbObjL && kbObjR) {
    kbObjL.visible = kbVisible; kbObjR.visible = kbVisible && stereoMode;
    if (kbVisible) {
      placeObjInSphere(kbObjL, -headYaw, headPitch - 0.24, 2.25, 0.92);
      placeObjInSphere(kbObjR, -headYaw, headPitch - 0.24, 2.25, 0.92);
    }
  }
  if (oobeObjL && oobeObjR && oobeObjL.visible) {
    oobeObjR.visible = stereoMode;
    placeObjInSphere(oobeObjL, -headYaw, headPitch, 2.75, 1.0);
    placeObjInSphere(oobeObjR, -headYaw, headPitch, 2.75, 1.0);
  }
}
function syncStereoMirrors() {
  if (!stereoMode) return;
  Object.values(WIN_OBJS).forEach(w => {
    if (w.elR && w.el && !w.el.querySelector('iframe')) {
      w.elR.innerHTML = w.el.innerHTML;
    }
  });
  if (dockObjL && dockObjR) dockObjR.element.innerHTML = dockObjL.element.innerHTML;
  if (kbObjL && kbObjR && kbVisible) kbObjR.element.innerHTML = kbObjL.element.innerHTML;
  if (oobeObjL && oobeObjR && oobeObjL.visible) oobeObjR.element.innerHTML = oobeObjL.element.innerHTML;
}

function createDock3D() {
  const el = document.createElement('div');
  el.className = 'vg-win dock-win';
  dockObjL = new THREE.CSS3DObject(el);
  dockObjR = new THREE.CSS3DObject(el.cloneNode(true));
  cockpitRoot.add(dockObjL); cockpitRootR.add(dockObjR);
  renderDock3D();
}

function renderDock3D() {
  if (!dockObjL) return;
  const dockApps = [
    ['home', '🏠', 'Domů'], ['browser', '🌐', 'YouTube'], ['mypc', '🖥️', 'Moje PC'],
    ['files', '📁', 'Soubory'], ['cinema', '🍿', 'Kino'], ['ai', '🤖', 'AI Kamera'],
    ['notes', '📝', 'Poznámky'], ['music', '🎵', 'Hudba'], ['calc', '🧮', 'Kalk.'],
    ['apps', '📦', 'Apps'], ['settings', '⚙️', 'Nastavení']
  ];
  const openSet = new Set((VR.windows || []).filter(w => !w.minimized).map(w => w.app));
  dockObjL.element.innerHTML = dockApps.map(([id, ic, lbl]) => `
    <div class="dock-ic vg-interactive ${openSet.has(id) ? 'open' : ''}" onclick="spawnOrFocusApp('${id}', '${lbl}')">
      ${ic}<span>${lbl}</span><div class="dock-dot"></div>
    </div>
  `).join('');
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
        <button class="wbtn vg-interactive ${cfg.pinned?'on':''}" id="wpin-${esc(cfg.id)}" onclick="togglePinWin('${esc(cfg.id)}')" title="Připnout okno k pohledu">📌</button>
        <button class="wbtn vg-interactive" onclick="nudgeWin('${esc(cfg.id)}', -0.45, 0)">Bliž</button>
        <button class="wbtn vg-interactive" onclick="nudgeWin('${esc(cfg.id)}', 0.45, 0)">Dál</button>
        <button class="wbtn vg-interactive" onclick="nudgeWin('${esc(cfg.id)}', 0, 0.14)">+</button>
        <button class="wbtn vg-interactive" onclick="nudgeWin('${esc(cfg.id)}', 0, -0.14)">-</button>
        <button class="wbtn vg-interactive" onclick="minWin('${esc(cfg.id)}')">_</button>
        <button class="wbtn red vg-interactive" onclick="closeWin('${esc(cfg.id)}')">✕</button>
      </div>
    </div>
    <div class="vg-wbody" id="wbody-${esc(cfg.id)}"></div>
    <div class="vg-grab-bar vg-interactive" data-drag="${esc(cfg.id)}"><div class="vg-grab-pill"></div></div>
  `;

  el.addEventListener('pointerdown', () => { activeWinId = cfg.id; syncAllWindowTransforms(); });
  el.querySelectorAll('[data-drag]').forEach(handle => {
    handle.addEventListener('pointerdown', (e) => {
      if (e.target.closest('button')) return;
      e.preventDefault();
      VGSound.whoosh();
      document.body.classList.add('is-dragging');
      dragState = { id: cfg.id, startX: e.clientX, startY: e.clientY, origYaw: cfg.yaw, origPitch: cfg.pitch };
    });
  });

  const objL = new THREE.CSS3DObject(el);
  const elR = el.cloneNode(true);
  const objR = new THREE.CSS3DObject(elR);
  cockpitRoot.add(objL); cockpitRootR.add(objR);
  WIN_OBJS[cfg.id] = { cfg, el, elR, objL, objR };
  activeWinId = cfg.id;
  syncAllWindowTransforms();
  renderWindowContent(cfg.id);
  renderDock3D();
  return WIN_OBJS[cfg.id];
  if (stereoMode) syncStereoMirrors();
}

function togglePinWin(id) {
  const w = WIN_OBJS[id]; if (!w) return;
  w.cfg.pinned = !w.cfg.pinned;
  if (w.cfg.pinned) {
    w.cfg.pinYawOffset = w.cfg.yaw + headYaw;
    w.cfg.pinPitchOffset = w.cfg.pitch - headPitch;
  } else {
    w.cfg.yaw = -headYaw + (w.cfg.pinYawOffset || 0);
    w.cfg.pitch = headPitch + (w.cfg.pinPitchOffset || 0);
  }
  const pb = document.getElementById('wpin-' + id);
  if (pb) pb.classList.toggle('on', w.cfg.pinned);
  VGSound.click();
  syncAllWindowTransforms();
  saveHorizonState();
}

function nudgeWin(id, dDist, dScale) {
  const w = WIN_OBJS[id]; if (!w) return;
  VGSound.click();
  w.cfg.dist = Math.max(1.4, Math.min(6.2, (w.cfg.dist || 3.4) + dDist));
  w.cfg.scale = Math.max(0.55, Math.min(2.3, (w.cfg.scale || 1.0) + dScale));
  syncAllWindowTransforms();
  saveHorizonState();
}

function minWin(id) {
  const w = WIN_OBJS[id]; if (!w) return;
  VGSound.whoosh();
  w.cfg.minimized = true;
  syncAllWindowTransforms();
  renderDock3D();
  saveHorizonState();
}

function closeWin(id) {
  const w = WIN_OBJS[id]; if (!w) return;
  VGSound.whoosh();
  cockpitRoot.remove(w.objL); cockpitRootR.remove(w.objR);
  delete WIN_OBJS[id];
  VR.windows = (VR.windows || []).filter(x => x.id !== id);
  renderDock3D();
  saveHorizonState();
}

function spawnOrFocusApp(appId, title) {
  VGSound.click();
  let existing = (VR.windows || []).find(w => w.app === appId);
  if (existing) {
    existing.minimized = false;
    existing.yaw = -headYaw;
    existing.pitch = Math.max(-0.35, Math.min(0.45, headPitch));
    activeWinId = existing.id;
    createSpatialWindow(existing);
    renderWindowContent(existing.id);
  } else {
    const nw = { id: 'w_' + Date.now(), app: appId, title, yaw: -headYaw, pitch: Math.max(-0.35, Math.min(0.45, headPitch)), dist: 3.15, scale: 1.0, minimized: false };
    VR.windows.push(nw);
    createSpatialWindow(nw);
  }
  renderDock3D();
  saveHorizonState();
}

// ============================================================================
// 3. 3D VIRTUÁLNÍ KLÁVESNICE (PRO RUKU, XBOX, MYŠ I DWELL)
// ============================================================================
function open3DKeyboard(initialText, onSubmit) {
  kbText = initialText || '';
  kbCallback = onSubmit;
  if (!kbObjL) {
    const el = document.createElement('div');
    el.className = 'vg-win kb-win';
    kbObjL = new THREE.CSS3DObject(el);
    kbObjR = new THREE.CSS3DObject(el.cloneNode(true));
    cockpitRoot.add(kbObjL); cockpitRootR.add(kbObjR);
  }
  kbVisible = true;
  render3DKeyboard();
  syncAllWindowTransforms();
}

function close3DKeyboard() { kbVisible = false; syncAllWindowTransforms(); }

function render3DKeyboard() {
  if (!kbObjL) return;
  const rows = [
    ['1','2','3','4','5','6','7','8','9','0','.','/'],
    ['q','w','e','r','t','y','u','i','o','p','-','_'],
    ['a','s','d','f','g','h','j','k','l','@','?','!'],
    ['z','x','c','v','b','n','m',':','SPACE','DEL','OK']
  ];
  const rowsHtml = rows.map(r => `<div class="kb-row">${r.map(k => {
    if (k === 'SPACE') return `<button class="kb-key vg-interactive" style="min-width:160px;" onclick="kbType(' ')">MEZERNÍK</button>`;
    if (k === 'DEL') return `<button class="kb-key vg-interactive" style="min-width:86px;background:rgba(239,68,68,0.35);" onclick="kbBack()">⌫</button>`;
    if (k === 'OK') return `<button class="kb-key vg-interactive" style="min-width:96px;background:#10b981;color:#040711;" onclick="kbSubmit()">HOTOVO</button>`;
    return `<button class="kb-key vg-interactive" onclick="kbType('${k}')">${k.toUpperCase()}</button>`;
  }).join('')}</div>`).join('');

  kbObjL.element.innerHTML = `
    <div class="vg-whead"><div class="vg-wtitle">⌨️ Prostorová klávesnice</div><button class="wbtn red vg-interactive" onclick="close3DKeyboard()">✕</button></div>
    <div class="vg-wbody" style="padding:12px;">
      <div class="mono" style="padding:10px 14px;border-radius:11px;background:rgba(0,0,0,0.55);border:1px solid #38bdf8;margin-bottom:10px;font-size:16px;min-height:42px;">${esc(kbText)}<span style="color:#38bdf8;">|</span></div>
      ${rowsHtml}
    </div>`;
}
function kbType(ch) { VGSound.click(); kbText += ch; render3DKeyboard(); }
function kbBack() { VGSound.click(); kbText = kbText.slice(0, -1); render3DKeyboard(); }
function kbSubmit() { VGSound.pinch(); const cb = kbCallback; const val = kbText; close3DKeyboard(); if (cb) cb(val); }

// ============================================================================
// 4. APPLE VISION PRO 6KROKOVÝ PRŮVODCE PRVNÍM SPUŠTĚNÍM (OOBE)
// ============================================================================
function openOobeWizard() {
  oobeStep = 1;
  if (!oobeObjL) {
    const el = document.createElement('div');
    el.className = 'vg-win oobe-win';
    oobeObjL = new THREE.CSS3DObject(el);
    oobeObjR = new THREE.CSS3DObject(el.cloneNode(true));
    cockpitRoot.add(oobeObjL); cockpitRootR.add(oobeObjR);
  }
  oobeObjL.visible = true;
  oobeObjR.visible = stereoMode;
  syncAllWindowTransforms();
  renderOobeStep();
}

function renderOobeStep() {
  if (!oobeObjL) return;
  let body = '';
  if (oobeStep === 1) {
    body = `
      <div style="text-align:center; padding:18px 10px;">
        <div style="font-size:52px; margin-bottom:10px;">🥽</div>
        <h1 style="margin:0 0 8px; font-size:26px;">Vítejte ve VaultGrid Horizon Pro</h1>
        <p style="color:#94a3b8; max-width:500px; margin:0 auto 24px;">Nastavení vašeho nového VR systému — kalibrace očí, ovládání rukou kamerou a připojení účtu VaultGrid.</p>
        <div class="g-grid2" style="max-width:520px; margin:0 auto 18px;">
          <button class="g-btn pri vg-interactive" onclick="toggleStereo(true); oobeStep=2; renderOobeStep();">👓 Mobil v VR Brýlích (Split)</button>
          <button class="g-btn vg-interactive" onclick="toggleStereo(false); oobeStep=2; renderOobeStep();">🖥️ Desktop / Tablet / Quest</button>
        </div>
      </div>`;
  } else if (oobeStep === 2) {
    body = `
      <h2 style="margin:0 0 6px;">Krok 2/5: Optická kalibrace očí</h2>
      <p style="color:#94a3b8; margin:0 0 14px;">Upravte rozteč čoček (IPD) a zorné pole (FOV) tak, aby byl text ostrý bez rozdvojení:</p>
      <div style="display:flex; justify-content:center; gap:40px; padding:12px; margin-bottom:14px; background:rgba(0,0,0,0.4); border-radius:14px;">
        <span style="font-size:20px; font-weight:800; color:#38bdf8;">┃</span>
        <span style="font-size:14px; color:#fff;">KALIBRACE OSTROSTI TEXTU</span>
        <span style="font-size:20px; font-weight:800; color:#38bdf8;">┃</span>
      </div>
      <label>Rozteč očí (IPD): <strong id="ob-ipd">${Math.round((VR.ipd||0.064)*1000)} mm</strong></label>
      <input type="range" min="54" max="76" value="${Math.round((VR.ipd||0.064)*1000)}" style="width:100%;margin-bottom:12px;" oninput="document.getElementById('ob-ipd').textContent=this.value+' mm'; updateVrSetting('ipd', this.value/1000)">
      <label>Zorné pole (FOV): <strong id="ob-fov">${VR.fov||78}°</strong></label>
      <input type="range" min="60" max="110" value="${VR.fov||78}" style="width:100%;margin-bottom:18px;" oninput="document.getElementById('ob-fov').textContent=this.value+'°'; updateVrSetting('fov', Number(this.value))">
      <div style="display:flex; justify-content:space-between;"><button class="g-btn vg-interactive" onclick="oobeStep=1;renderOobeStep()">← Zpět</button><button class="g-btn pri vg-interactive" onclick="oobeStep=3;renderOobeStep()">Pokračovat →</button></div>`;
  } else if (oobeStep === 3) {
    body = `
      <h2 style="margin:0 0 6px;">Krok 3/5: Ovládání rukou kamerou & Gyroskop</h2>
      <p style="color:#94a3b8; margin:0 0 12px;">Zapněte sledování rukou (ukazováček + palec k sobě = klik a tahání oken). Pokud jste na telefonu bez kamery, zapněte Gyroskop a Dwell-Click.</p>
      <div class="g-grid2" style="margin-bottom:12px;">
        <button class="g-btn ok vg-interactive" onclick="toggleHandTracking(true); vrToast('Sledování rukou spuštěno — ukažte ruku před kameru!');">🖐️ Zapnout Ruce (Kamera)</button>
        <button class="g-btn vg-interactive" onclick="enableGyro(); vrToast('Gyroskop zapnut');">🧭 Zapnout Gyroskop</button>
      </div>
      <div class="g-grid2" style="margin-bottom:16px;">
        <button class="g-btn vg-interactive" onclick="updateVrSetting('hand_cam','environment'); startCameraStream('environment');">📷 Zadní kamera (v brýlích)</button>
        <button class="g-btn vg-interactive" onclick="updateVrSetting('hand_cam','user'); startCameraStream('user');">🤳 Přední kamera (stůl/PC)</button>
      </div>
      <div style="display:flex; justify-content:space-between;"><button class="g-btn vg-interactive" onclick="oobeStep=2;renderOobeStep()">← Zpět</button><button class="g-btn pri vg-interactive" onclick="oobeStep=4;renderOobeStep()">Vybrat prostředí →</button></div>`;
  } else if (oobeStep === 4) {
    body = `
      <h2 style="margin:0 0 6px;">Krok 4/5: Vyberte své 3D prostředí</h2>
      <p style="color:#94a3b8; margin:0 0 14px;">Zvolte si svět kolem sebe nebo zapněte Mixed Reality kameru, abyste viděli pokoj:</p>
      <div class="g-grid3" style="margin-bottom:18px;">
        <div class="g-card vg-interactive" onclick="updateVrSetting('env','passthrough')"><strong>📷 Passthrough</strong><div style="font-size:11px;color:#34d399;">Živý pokoj + okna</div></div>
        <div class="g-card vg-interactive" onclick="updateVrSetting('env','alpine')"><strong>🏔️ Alpské jezero</strong><div style="font-size:11px;color:#38bdf8;">Vision Pro styl</div></div>
        <div class="g-card vg-interactive" onclick="updateVrSetting('env','space')"><strong>🛸 Vesmír</strong><div style="font-size:11px;color:#94a3b8;">Planeta Země</div></div>
        <div class="g-card vg-interactive" onclick="updateVrSetting('env','cyber')"><strong>🌃 Cyberpunk</strong><div style="font-size:11px;color:#f43f5e;">Neonové město</div></div>
        <div class="g-card vg-interactive" onclick="updateVrSetting('env','cinema')"><strong>🎥 Kinosál</strong><div style="font-size:11px;color:#94a3b8;">Tmavý sál</div></div>
        <div class="g-card vg-interactive" onclick="updateVrSetting('env','oled')"><strong>⚫ OLED Max FPS</strong><div style="font-size:11px;color:#94a3b8;">Nejvyšší výkon</div></div>
      </div>
      <div style="display:flex; justify-content:space-between;"><button class="g-btn vg-interactive" onclick="oobeStep=3;renderOobeStep()">← Zpět</button><button class="g-btn pri vg-interactive" onclick="oobeStep=5;renderOobeStep()">Připojit VaultGrid účet →</button></div>`;
  } else if (oobeStep === 5) {
    if (LOGGED_IN) {
      body = `
        <div style="text-align:center; padding:24px 10px;">
          <div style="font-size:48px;">✅</div>
          <h2 style="margin:8px 0;">Účet připojen (${esc((CUR_USER||{}).username)})</h2>
          <p style="color:#94a3b8;">Cloudové soubory, YouTube, VaultAI i vaše PC jsou synchronizované.</p>
          <button class="g-btn pri vg-interactive" style="width:100%; max-width:340px; margin-top:14px;" onclick="finishOobe()">🚀 Spustit Horizon Pro OS</button>
        </div>`;
    } else {
      if (!oobePairCode) fetch('/api/vr/qr-pair/create', { method: 'POST' }).then(r=>r.json()).then(d=>{ oobePairCode = d.code; renderOobeStep(); });
      const qrUrl = oobePairCode ? `https://api.qrserver.com/v1/create-qr-code/?size=140x140&data=${encodeURIComponent(window.location.origin + '/vr-pair/' + oobePairCode)}` : '';
      body = `
        <h2 style="margin:0 0 6px;">Krok 5/5: Připojení účtu VaultGrid</h2>
        <div class="g-grid2" style="margin-top:10px;">
          <div>
            <input class="g-inp" id="ob-u" placeholder="Uživatelské jméno" style="margin-bottom:8px;">
            <input class="g-inp" id="ob-p" type="password" placeholder="Heslo" style="margin-bottom:8px;">
            <button class="g-btn pri vg-interactive" style="width:100%; margin-bottom:6px;" onclick="oobeLogin()">Přihlásit se</button>
            <button class="g-btn vg-interactive" style="width:100%;" onclick="oobeRegister()">Vytvořit nový účet</button>
            <div id="ob-err" style="color:#fca5a5; font-size:12px; margin-top:6px;"></div>
          </div>
          <div style="text-align:center; background:rgba(255,255,255,0.05); padding:12px; border-radius:14px;">
            <div style="font-size:12px; color:#38bdf8; font-weight:700; margin-bottom:6px;">Nebo naskenujte QR mobilem:</div>
            ${qrUrl ? `<img src="${qrUrl}" style="width:130px; height:130px; border-radius:8px; background:#fff; padding:4px;">` : 'Generuji QR...'}
          </div>
        </div>
        <div style="margin-top:12px;"><button class="g-btn vg-interactive" onclick="oobeStep=4;renderOobeStep()">← Zpět</button></div>`;
    }
  }

  oobeObjL.element.innerHTML = `
    <div class="vg-whead"><div class="vg-wtitle">✨ Apple Vision Pro Průvodce (Krok ${oobeStep}/5)</div><button class="wbtn vg-interactive" onclick="finishOobe()">Dokončit</button></div>
    <div class="vg-wbody">${body}</div>`;
  if (stereoMode) syncStereoMirrors();
  syncAllWindowTransforms()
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
  if (!LOGGED_IN && oobePairCode && oobeStep === 5) {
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
"""
