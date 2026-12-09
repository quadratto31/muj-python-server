# Modul 3D prostředí, MediaPipe Hand-Trackingu přes kameru a Prostorového zvuku pro Horizon OS

VR_ENV_AND_HANDS_JS = r"""
// ============================================================================
// 1. WEBAUDIO PROSTOROVÝ ZVUKOVÝ SYNTETIZÁTOR (ZERO LATENCY APPLE GLASS AUDIO)
// ============================================================================
const VGSound = {
  ctx: null,
  enabled: true,
  init() {
    if (!this.ctx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (AC) this.ctx = new AC();
    }
    if (this.ctx && this.ctx.state === 'suspended') this.ctx.resume().catch(()=>{});
  },
  playTone(freq, dur, type = 'sine', vol = 0.08, slideTo = null) {
    if (!this.enabled) return;
    try {
      this.init();
      if (!this.ctx) return;
      const now = this.ctx.currentTime;
      const osc = this.ctx.createOscillator();
      const gain = this.ctx.createGain();
      osc.type = type;
      osc.frequency.setValueAtTime(freq, now);
      if (slideTo) osc.frequency.exponentialRampToValueAtTime(slideTo, now + dur);
      gain.gain.setValueAtTime(0.0001, now);
      gain.gain.exponentialRampToValueAtTime(vol, now + 0.012);
      gain.gain.exponentialRampToValueAtTime(0.0001, now + dur);
      osc.connect(gain); gain.connect(this.ctx.destination);
      osc.start(now); osc.stop(now + dur + 0.02);
    } catch (e) {}
  },
  hover() { this.playTone(620, 0.045, 'sine', 0.03, 760); },
  click() { this.playTone(880, 0.08, 'triangle', 0.09, 1320); },
  pinch() { this.playTone(1040, 0.09, 'sine', 0.11, 1560); },
  whoosh() { this.playTone(220, 0.18, 'sine', 0.06, 440); },
  boot() {
    this.playTone(523.25, 0.35, 'sine', 0.09);
    setTimeout(() => this.playTone(659.25, 0.35, 'sine', 0.09), 110);
    setTimeout(() => this.playTone(783.99, 0.45, 'sine', 0.09), 220);
    setTimeout(() => this.playTone(1046.5, 0.70, 'triangle', 0.11), 340);
  }
};

// ============================================================================
// 2. 6 BOHATÝCH 3D SVĚTŮ (ALPINE VISION PRO, SPACE, CYBER, CINEMA, PASSTHROUGH)
// ============================================================================
const envGroup = new THREE.Group();
let animEnvFn = () => {};
const passVid = document.getElementById('pass-video');
const passTex = new THREE.VideoTexture(passVid);
passTex.minFilter = THREE.LinearFilter;
let passthroughActive = false;
let activeCamMode = 'environment';

async function startCameraStream(facing = 'environment') {
  activeCamMode = facing;
  try {
    if (passVid.srcObject) {
      passVid.srcObject.getTracks().forEach(t => t.stop());
    }
    const stream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: facing, width: { ideal: 1280 }, height: { ideal: 720 } },
      audio: false
    });
    passVid.srcObject = stream;
    await passVid.play();
    passthroughActive = true;
    return true;
  } catch (err) {
    try {
      // Fallback na jakoukoliv dostupnou kameru (např. webkamera notebooku)
      const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
      passVid.srcObject = stream;
      await passVid.play();
      passthroughActive = true;
      return true;
    } catch (e2) {
      console.warn('Kamera nedostupná:', e2);
      return false;
    }
  }
}

function stopCameraStream() {
  if (passVid.srcObject) {
    passVid.srcObject.getTracks().forEach(t => t.stop());
    passVid.srcObject = null;
  }
  passthroughActive = false;
}

function grabCameraB64() {
  if (!passVid.srcObject || !passVid.videoWidth) return '';
  const c = document.getElementById('pass-canvas');
  c.width = passVid.videoWidth;
  c.height = passVid.videoHeight;
  c.getContext('2d').drawImage(passVid, 0, 0, c.width, c.height);
  return c.toDataURL('image/jpeg', 0.82).split(',')[1];
}

async function buildEnvironment(scene, envName, needHandCam, handFacing) {
  while (envGroup.children.length) envGroup.remove(envGroup.children[0]);
  animEnvFn = () => {};

  if (envName === 'passthrough') {
    if (!passthroughActive) await startCameraStream(handFacing || 'environment');
    if (passthroughActive) {
      scene.background = passTex;
      scene.fog = null;
      return;
    }
    envName = 'alpine';
  } else if (needHandCam && !passthroughActive) {
    await startCameraStream(handFacing || 'environment');
    scene.background = new THREE.Color(0x030712);
  } else if (!needHandCam && passthroughActive) {
    stopCameraStream();
  }

  if (envName === 'oled') {
    scene.background = new THREE.Color(0x000000);
    scene.fog = null;
    return;
  }

  if (envName === 'alpine') {
    // Apple Vision Pro inspirované Alpské jezero za soumraku
    scene.background = new THREE.Color(0x071124);
    scene.fog = new THREE.FogExp2(0x09162e, 0.012);

    const lake = new THREE.Mesh(
      new THREE.PlaneGeometry(160, 160),
      new THREE.MeshBasicMaterial({ color: 0x0b223d, transparent: true, opacity: 0.88 })
    );
    lake.rotation.x = -Math.PI / 2;
    lake.position.y = -0.5;
    envGroup.add(lake);

    const ring = new THREE.Mesh(
      new THREE.RingGeometry(4.5, 4.62, 96),
      new THREE.MeshBasicMaterial({ color: 0x7dd3fc, side: THREE.DoubleSide, transparent: true, opacity: 0.35 })
    );
    ring.rotation.x = Math.PI / 2;
    ring.position.y = -0.45;
    envGroup.add(ring);

    // 3D Hory kolem jezera
    for (let i = 0; i < 36; i++) {
      const ang = (i / 36) * Math.PI * 2;
      const dist = 34 + Math.random() * 18;
      const h = 10 + Math.random() * 18;
      const r = 7 + Math.random() * 5;
      const mnt = new THREE.Mesh(
        new THREE.ConeGeometry(r, h, 5),
        new THREE.MeshBasicMaterial({ color: i % 2 === 0 ? 0x16294a : 0x1e3a5f, wireframe: false })
      );
      mnt.position.set(Math.cos(ang) * dist, h / 2 - 1.0, Math.sin(ang) * dist);
      mnt.rotation.y = Math.random() * Math.PI;
      envGroup.add(mnt);
    }

    // Jemné padající vločky / světlušky
    const pGeo = new THREE.BufferGeometry();
    const pArr = new Float32Array(900 * 3);
    for (let i = 0; i < 900; i++) {
      pArr[i*3] = (Math.random() - 0.5) * 45;
      pArr[i*3+1] = Math.random() * 20;
      pArr[i*3+2] = (Math.random() - 0.5) * 45;
    }
    pGeo.setAttribute('position', new THREE.BufferAttribute(pArr, 3));
    const snow = new THREE.Points(pGeo, new THREE.PointsMaterial({ color: 0xe0f2fe, size: 0.12, transparent: true, opacity: 0.65 }));
    envGroup.add(snow);
    animEnvFn = (t) => { snow.rotation.y = t * 0.012; };
    return;
  }

  if (envName === 'cinema') {
    scene.background = new THREE.Color(0x040208);
    scene.fog = new THREE.FogExp2(0x040208, 0.024);
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(40, 40), new THREE.MeshBasicMaterial({ color: 0x160a12 }));
    floor.rotation.x = -Math.PI / 2; floor.position.y = -0.35;
    envGroup.add(floor);
    for (let row = 0; row < 4; row++) {
      const seatRow = new THREE.Mesh(new THREE.BoxGeometry(12, 0.5, 0.75), new THREE.MeshBasicMaterial({ color: 0x3f0a17 }));
      seatRow.position.set(0, -0.05 + row * 0.3, 2.0 + row * 1.4);
      envGroup.add(seatRow);
    }
    return;
  }

  if (envName === 'cyber') {
    scene.background = new THREE.Color(0x060214);
    scene.fog = new THREE.FogExp2(0x060214, 0.02);
    const grid = new THREE.GridHelper(100, 100, 0xf43f5e, 0x3b0764);
    grid.position.y = -0.3; envGroup.add(grid);
    for (let i = 0; i < 32; i++) {
      const h = 5 + Math.random() * 18, ang = (i / 32) * Math.PI * 2, d = 18 + Math.random() * 14;
      const b = new THREE.Mesh(new THREE.BoxGeometry(1.6, h, 1.6), new THREE.MeshBasicMaterial({ color: i % 2 === 0 ? 0x1e1b4b : 0x311042, wireframe: i % 3 === 0 }));
      b.position.set(Math.cos(ang) * d, h / 2 - 0.3, Math.sin(ang) * d); envGroup.add(b);
    }
    return;
  }

  // Default: Orbital Space Station
  scene.background = new THREE.Color(0x020612);
  scene.fog = new THREE.FogExp2(0x020612, 0.011);
  const starGeo = new THREE.BufferGeometry();
  const sp = new Float32Array(2800 * 3);
  for (let i = 0; i < 2800; i++) {
    const r = 38 + Math.random() * 95, th = Math.random() * Math.PI * 2, ph = Math.acos(2 * Math.random() - 1);
    sp[i*3] = r * Math.sin(ph) * Math.cos(th);
    sp[i*3+1] = r * Math.cos(ph);
    sp[i*3+2] = r * Math.sin(ph) * Math.sin(th);
  }
  starGeo.setAttribute('position', new THREE.BufferAttribute(sp, 3));
  const stars = new THREE.Points(starGeo, new THREE.PointsMaterial({ color: 0xbae6fd, size: 0.28, transparent: true, opacity: 0.9 }));
  envGroup.add(stars);

  const earth = new THREE.Mesh(new THREE.SphereGeometry(9, 36, 36), new THREE.MeshBasicMaterial({ color: 0x1d4ed8, wireframe: true, transparent: true, opacity: 0.28 }));
  earth.position.set(-20, 10, -34); envGroup.add(earth);
  const atmos = new THREE.Mesh(new THREE.SphereGeometry(9.4, 36, 36), new THREE.MeshBasicMaterial({ color: 0x38bdf8, transparent: true, opacity: 0.09 }));
  atmos.position.copy(earth.position); envGroup.add(atmos);

  const grid = new THREE.GridHelper(60, 60, 0x38bdf8, 0x0f172a);
  grid.position.y = -0.35; envGroup.add(grid);
  animEnvFn = (t) => { earth.rotation.y = t * 0.04; stars.rotation.y = t * 0.003; };
}

// ============================================================================
// 3. MEDIAPIPE HAND-TRACKING ENGINE (ŠTÍPNUTÍ PRSTY = KLIK & TAHÁNÍ OKEN)
// ============================================================================
const HandTracker = {
  ready: false,
  running: false,
  hands: null,
  pinching: false,
  wasPinching: false,
  handDetected: false,
  cursorX: 0,
  cursorY: 0,
  landmarks: null,
  skeletonGroup: new THREE.Group(),
  jointMeshes: [],

  initSkeleton(cameraRig) {
    for (let i = 0; i < 21; i++) {
      const m = new THREE.Mesh(
        new THREE.SphereGeometry(i === 4 || i === 8 ? 0.018 : 0.011, 10, 10),
        new THREE.MeshBasicMaterial({ color: i === 4 || i === 8 ? 0x34d399 : 0x38bdf8, transparent: true, opacity: 0.9, depthTest: false })
      );
      m.renderOrder = 998;
      m.visible = false;
      this.skeletonGroup.add(m);
      this.jointMeshes.push(m);
    }
    cameraRig.add(this.skeletonGroup);
  },

  async start() {
    if (this.running) return;
    if (typeof window.Hands === 'undefined') {
      console.warn('MediaPipe Hands knihovna se ještě načítá...');
      return;
    }
    if (!passthroughActive) await startCameraStream(CFG.hand_cam || 'environment');
    if (!passthroughActive) return;

    this.hands = new window.Hands({
      locateFile: (file) => `https://cdn.jsdelivr.net/npm/@mediapipe/hands@0.4.1675469240/${file}`
    });
    this.hands.setOptions({
      maxNumHands: 1,
      modelComplexity: 0,
      minDetectionConfidence: 0.62,
      minTrackingConfidence: 0.55
    });
    this.hands.onResults((res) => this.onResults(res));
    this.ready = true;
    this.running = true;
    this.loop();
  },

  async loop() {
    while (this.running) {
      if (CFG.hand_tracking && passVid.readyState >= 2 && this.hands) {
        try { await this.hands.send({ image: passVid }); } catch (e) {}
      }
      await new Promise(r => setTimeout(r, 45)); // ~22 FPS tracking pro plynulost bez přehřívání mobilu
    }
  },

  onResults(res) {
    const lms = (res.multiHandLandmarks && res.multiHandLandmarks[0]) || null;
    if (!lms) {
      this.handDetected = false;
      this.wasPinching = this.pinching;
      this.pinching = false;
      this.jointMeshes.forEach(m => m.visible = false);
      return;
    }
    this.handDetected = true;
    this.landmarks = lms;

    // Pokud je zapnutá přední kamera, zrcadlí X; zadní kamera je přirozená
    const mirrorX = activeCamMode === 'user' ? -1 : 1;
    const idxTip = lms[8];
    const thumbTip = lms[4];
    const pinchDist = Math.hypot(idxTip.x - thumbTip.x, idxTip.y - thumbTip.y);

    this.wasPinching = this.pinching;
    this.pinching = pinchDist < 0.058;

    // Namapuje špičku ukazováčku na NDC kurzor (-1..1) s vyhlazením
    const rawX = mirrorX * ((idxTip.x - 0.5) * 2.4);
    const rawY = -(idxTip.y - 0.5) * 2.4;
    this.cursorX = this.cursorX * 0.55 + Math.max(-0.96, Math.min(0.96, rawX)) * 0.45;
    this.cursorY = this.cursorY * 0.55 + Math.max(-0.96, Math.min(0.96, rawY)) * 0.45;

    // Vykreslí 3D hologram tvé ruky přímo před tebou!
    for (let i = 0; i < 21; i++) {
      const lm = lms[i];
      const jm = this.jointMeshes[i];
      jm.visible = true;
      jm.position.set(
        mirrorX * (lm.x - 0.5) * 1.15,
        -(lm.y - 0.5) * 0.85 - 0.12,
        -0.95 - (lm.z || 0) * 0.8
      );
      if (i === 4 || i === 8) {
        jm.material.color.setHex(this.pinching ? 0xf59e0b : 0x34d399);
      }
    }
  }
};
"""
