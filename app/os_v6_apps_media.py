from typing import Dict, Any

APPS_MEDIA_HTML = r"""
<!-- ==================== 6. VAULTBEATS AUDIO PLAYER ==================== -->
<section class="hx-view" id="v-music">
  <div class="hx-card-hd">
    <div>
      <h2 style="margin:0; font-size:20px; font-weight:900;">VaultBeats Hi-Fi Player</h2>
      <div style="font-size:12px; color:var(--muted);">Bezztrátové streamování z VFS a externích streamů</div>
    </div>
    <div style="display:flex; gap:7px; flex-wrap:wrap;">
      <input class="hx-inp" id="vb-q" placeholder="Filtrovat skladby..." style="width:170px;" oninput="renderMusicList()">
      <input class="hx-inp" id="vb-ext-url" placeholder="Přímá MP3 / Stream URL..." style="width:220px;">
      <button class="hx-btn hx-btn-sm hx-btn-lox" onclick="playCustomAudio()">Přehrát URL</button>
    </div>
  </div>
  <div class="hx-card" style="margin-bottom:14px;">
    <canvas class="vb-viz" id="vb-canvas" width="900" height="120"></canvas>
    <div style="display:flex; align-items:center; gap:10px; margin-top:12px;">
      <span class="mono" id="vb-cur-t" style="font-size:11px; color:var(--muted); min-width:42px;">0:00</span>
      <input type="range" id="vb-seek" min="0" max="100" value="0" style="flex:1; accent-color:var(--accent); cursor:pointer;" oninput="vbSeekTo(this.value)">
      <span class="mono" id="vb-dur-t" style="font-size:11px; color:var(--muted); min-width:42px; text-align:right;">0:00</span>
    </div>
    <div style="display:flex; justify-content:space-between; align-items:center; margin-top:10px; flex-wrap:wrap; gap:10px;">
      <strong id="vb-now-title" style="font-size:14px;">Vyber skladbu ze seznamu níže</strong>
      <div style="display:flex; gap:7px; flex-wrap:wrap; align-items:center;">
        <button class="hx-btn hx-btn-sm" id="vb-shuf-btn" onclick="vbToggleShuffle()">Náhodně</button>
        <button class="hx-btn hx-btn-sm" id="vb-rep-btn" onclick="vbToggleRepeat()">Opakovat</button>
        <button class="hx-btn hx-btn-sm" onclick="vbPrev()">Předchozí</button>
        <button class="hx-btn hx-btn-sm hx-btn-lox" onclick="vbToggle()" id="vb-play-btn">Play</button>
        <button class="hx-btn hx-btn-sm" onclick="vbNext()">Další</button>
      </div>
    </div>
  </div>
  <div class="hx-card" id="vb-list"></div>
</section>

<!-- ==================== 7. VAULTFLIX CINEMA PRO ==================== -->
<section class="hx-view" id="v-cinema">
  <div class="hx-card-hd">
    <div>
      <h2 style="margin:0; font-size:20px; font-weight:900;">VaultFlix Cinema</h2>
      <div style="font-size:12px; color:var(--muted);" id="vx-now-lbl">HTTP 206 streaming • Automatické .SRT/.VTT titulky • Paměť pozice</div>
    </div>
    <div style="display:flex; gap:7px; flex-wrap:wrap;">
      <button class="hx-btn hx-btn-sm" onclick="vxTogglePip()">Obraz v obraze</button>
      <button class="hx-btn hx-btn-pri hx-btn-sm" onclick="openFrameApp('/cinema', 'VaultCinema Watch Party')">Watch Party Sál</button>
    </div>
  </div>
  <div class="hx-card" style="background:#020408; margin-bottom:14px; padding:12px;">
    <video id="vx-video" controls crossorigin="anonymous" style="width:100%; max-height:62vh; border-radius:12px; background:#000;"></video>
    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-top:10px;">
      <span style="font-size:12px; color:var(--muted);" id="vx-sub-status">Titulky: automatická detekce podle názvu videa</span>
      <div style="display:flex; gap:6px; align-items:center;">
        <span style="font-size:11.5px; color:var(--muted);">Rychlost:</span>
        <button class="hx-btn hx-btn-sm" onclick="vxSpeed(0.75)">0.75×</button>
        <button class="hx-btn hx-btn-sm" onclick="vxSpeed(1)">1×</button>
        <button class="hx-btn hx-btn-sm" onclick="vxSpeed(1.25)">1.25×</button>
        <button class="hx-btn hx-btn-sm" onclick="vxSpeed(1.5)">1.5×</button>
        <button class="hx-btn hx-btn-sm" onclick="vxSpeed(2)">2×</button>
      </div>
    </div>
  </div>
  <div class="vfs-grid" id="vx-grid"></div>
</section>

<!-- ==================== 8. VAULTPHOTOS GALLERY ==================== -->
<section class="hx-view" id="v-gallery">
  <div class="hx-card-hd">
    <div>
      <h2 style="margin:0; font-size:20px; font-weight:900;">VaultPhotos Galerie</h2>
      <div style="font-size:12px; color:var(--muted);" id="gal-cnt">0 obrázků</div>
    </div>
    <input class="hx-inp" id="gal-q" placeholder="Filtrovat fotky..." style="width:220px;" oninput="renderGallery()">
  </div>
  <div class="gal-grid" id="gal-grid"></div>
</section>

<!-- ==================== 9. VAULTOPS NETWORK & SECURITY LAB ==================== -->
<section class="hx-view" id="v-toolkit">
  <div class="hx-card-hd">
    <div>
      <h2 style="margin:0; font-size:20px; font-weight:900;">VaultOps & Network Lab</h2>
      <div style="font-size:12px; color:var(--muted);">Serverová diagnostika SSL/HTTP/DNS, živý Webhook Catcher, JWT/HMAC inspektor a VaultDrop portály</div>
    </div>
  </div>

  <div class="tk-grid">
    <!-- 1. SSL / HTTP / DNS PROBE -->
    <div class="hx-card">
      <div class="hx-card-hd" style="margin-bottom:8px;">
        <strong>SSL / HTTP & DNS Probe</strong>
        <span class="hx-pill ac">SERVER-SIDE</span>
      </div>
      <div style="font-size:12px; color:var(--muted); margin-bottom:8px;">Ověř platnost SSL certifikátu, odezvu TTFB a DNS záznamy přímo ze serveru.</div>
      <div style="display:flex; gap:6px; margin-bottom:10px;">
        <input class="hx-inp mono" id="nl-url" placeholder="https://tvoje-domena.cz" value="https://github.com">
        <button class="hx-btn hx-btn-pri" onclick="nlRunProbe()">Testovat</button>
      </div>
      <div id="nl-out" class="mono" style="font-size:11.5px; color:var(--muted); background:var(--bg-input); border:1px solid var(--border); border-radius:10px; padding:10px; min-height:110px; white-space:pre-wrap;">Zadej doménu a klikni na Testovat.</div>
    </div>

    <!-- 2. LIVE WEBHOOK CATCHER -->
    <div class="hx-card">
      <div class="hx-card-hd" style="margin-bottom:8px;">
        <strong>Live Webhook Catcher</strong>
        <span class="hx-pill ok">REALTIME</span>
      </div>
      <div style="font-size:12px; color:var(--muted); margin-bottom:8px;">Vygeneruj dočasnou URL pro ladění příchozích POST/GET webhooků.</div>
      <div style="display:flex; gap:6px; margin-bottom:8px;">
        <button class="hx-btn hx-btn-lox hx-btn-sm" onclick="whCreate()">+ Nový Webhook</button>
        <button class="hx-btn hx-btn-sm" onclick="whRefresh()">Obnovit</button>
      </div>
      <input class="hx-inp mono" id="wh-url" readonly placeholder="Zatím nevytvořen..." style="margin-bottom:8px; font-size:11.5px;" onclick="if(this.value){navigator.clipboard.writeText(this.value);toast('Webhook URL zkopírována');}">
      <div id="wh-events" class="mono" style="font-size:11px; max-height:140px; overflow:auto; background:var(--bg-input); border:1px solid var(--border); border-radius:10px; padding:10px; color:var(--muted);">Žádné zachycené požadavky.</div>
    </div>

    <!-- 3. JWT / HMAC / JSON INSPECTOR -->
    <div class="hx-card">
      <div class="hx-card-hd" style="margin-bottom:8px;">
        <strong>JWT & JSON / SHA-256 Inspektor</strong>
        <span class="hx-pill">CRYPTO</span>
      </div>
      <textarea class="hx-txt mono" id="tk-json" rows="4" placeholder="Vlož JWT token (eyJ...) nebo surový JSON..." style="margin-bottom:8px; font-size:12px;"></textarea>
      <div style="display:flex; gap:6px; flex-wrap:wrap; margin-bottom:8px;">
        <button class="hx-btn hx-btn-pri hx-btn-sm" onclick="tkDecodeJwt()">Dekódovat JWT</button>
        <button class="hx-btn hx-btn-sm" onclick="tkFormatJson()">Formátovat JSON</button>
        <button class="hx-btn hx-btn-lox hx-btn-sm" onclick="tkHashText()">SHA-256</button>
      </div>
      <input class="hx-inp mono" id="tk-hash-out" readonly placeholder="Výstup SHA-256..." style="font-size:11.5px;">
    </div>

    <!-- 4. VAULTDROP RYCHLÝ PORTÁL -->
    <div class="hx-card">
      <div class="hx-card-hd" style="margin-bottom:8px;">
        <strong>VaultDrop Upload Portál</strong>
        <span class="hx-pill ok">DROPZONE</span>
      </div>
      <div style="font-size:12px; color:var(--muted); margin-bottom:8px;">Vytvoř veřejný odkaz chráněný PINem, kam ti kdokoliv nahraje soubory přímo do VFS.</div>
      <input class="hx-inp" id="dz-title" placeholder="Název portálu (např. Fotky z akce)" style="margin-bottom:7px;">
      <div style="display:flex; gap:6px; margin-bottom:8px;">
        <input class="hx-inp" id="dz-pin" type="password" placeholder="Volitelný PIN">
        <button class="hx-btn hx-btn-lox" onclick="dzCreateQuick()">Vytvořit</button>
      </div>
      <div id="dz-quick-out" style="font-size:12px; color:var(--muted);"></div>
    </div>
  </div>
</section>

<!-- ==================== 10. VAULTSTUDIO CODE & WEB ==================== -->
<section class="hx-view" id="v-studio">
  <div class="hx-card-hd">
    <div>
      <h2 style="margin:0; font-size:20px; font-weight:900;">VaultStudio Code & Live Web</h2>
      <div style="font-size:12px; color:var(--muted);">Úprava HTML/CSS/JS/Python/MD přímo na serveru s živým náhledem</div>
    </div>
    <div style="display:flex; gap:7px; flex-wrap:wrap; align-items:center;">
      <select class="hx-sel" id="st-sel" style="width:210px;" onchange="stLoad(this.value)"></select>
      <button class="hx-btn hx-btn-sm" onclick="stNewQuick()">+ Nový HTML</button>
      <button class="hx-btn hx-btn-sm" onclick="stOpenExt()">Otevřít živě ↗</button>
      <button class="hx-btn hx-btn-lox" onclick="stSave()">Uložit změny</button>
    </div>
  </div>
  <div class="hx-grid-eq" style="height:calc(100vh - 175px); min-height:420px;">
    <textarea class="hx-txt mono" id="st-ed" style="height:100%; resize:none; line-height:1.55;" oninput="document.getElementById('st-prev').srcdoc=this.value"></textarea>
    <iframe id="st-prev" sandbox="allow-scripts" style="width:100%; height:100%; border:1px solid var(--border); border-radius:14px; background:#fff;"></iframe>
  </div>
</section>

<!-- ==================== 11. VAULTSHELL TERMINAL ==================== -->
<section class="hx-view" id="v-terminal">
  <div class="hx-card-hd">
    <div>
      <h2 style="margin:0; font-size:20px; font-weight:900;">VaultShell Diagnostic Console</h2>
      <div style="font-size:12px; color:var(--muted);">Historie příkazů pomocí šipek ↑ / ↓</div>
    </div>
    <div style="display:flex; gap:6px; flex-wrap:wrap;">
      <button class="hx-btn hx-btn-sm" onclick="runQuickTm('stats')">stats</button>
      <button class="hx-btn hx-btn-sm" onclick="runQuickTm('db')">db</button>
      <button class="hx-btn hx-btn-sm" onclick="runQuickTm('ls')">ls</button>
      <button class="hx-btn hx-btn-sm" onclick="runQuickTm('audit')">audit</button>
      <button class="hx-btn hx-btn-sm" onclick="document.getElementById('tm-out').textContent=''">Vymazat</button>
    </div>
  </div>
  <div class="hx-term" id="tm-out">VaultGrid OS Shell — napiš 'help' pro seznam příkazů.

</div>
  <div style="display:flex; gap:8px; margin-top:8px;">
    <input class="hx-inp mono" id="tm-in" placeholder="help | stats | db | ls | users | audit" onkeydown="tmKeyDown(event)">
    <button class="hx-btn hx-btn-pri" onclick="runTm()">Spustit</button>
  </div>
</section>

<!-- ==================== 12. VAULTAUTH, DROPZONES & AUTOMATIZACE ==================== -->
<section class="hx-view" id="v-admin">
  <div class="hx-grid-eq" style="margin-bottom:16px;">
    <div class="hx-card">
      <div class="hx-card-hd"><strong>Uživatelé & Role</strong><button class="hx-btn hx-btn-sm hx-btn-lox" onclick="openAddUserModal()">+ Nový uživatel</button></div>
      <div style="overflow-x:auto;"><table class="hx-tbl"><thead><tr><th>Uživatel</th><th>Role</th><th>Zdroj</th></tr></thead><tbody id="adm-users"></tbody></table></div>
    </div>
    <div class="hx-card">
      <div class="hx-card-hd"><strong>API Tokeny pro Agenty</strong><button class="hx-btn hx-btn-sm hx-btn-pri" onclick="mkToken()">+ Vytvořit token</button></div>
      <div id="adm-tok-new" style="display:none; margin-bottom:10px;"><input class="hx-inp mono" id="adm-tok-val" readonly onclick="this.select(); navigator.clipboard.writeText(this.value); toast('Token zkopírován!');"></div>
      <div id="adm-tokens"></div>
    </div>
  </div>

  <div class="hx-grid-eq">
    <div class="hx-card">
      <div class="hx-card-hd"><strong>VaultDrop Upload Portály</strong><button class="hx-btn hx-btn-sm" onclick="openApp('toolkit')">+ Nový v Ops Lab</button></div>
      <div id="adm-dropzones"></div>
    </div>
    <div class="hx-card">
      <div class="hx-card-hd">
        <strong>Automatizační Pravidla VFS</strong>
        <div style="display:flex; gap:6px;">
          <button class="hx-btn hx-btn-sm" onclick="runAllRules()">Spustit teď</button>
          <button class="hx-btn hx-btn-sm hx-btn-lox" onclick="openAddRuleModal()">+ Pravidlo</button>
        </div>
      </div>
      <div id="adm-rules"></div>
    </div>
  </div>
</section>
"""

APPS_MEDIA_JS = r"""
let MEDIA_DATA = { audio: [], video: [], images: [] };
let VB_AUDIO = new Audio(), VB_IDX = 0, VB_CTX = null, VB_ANALYSER = null;
let VB_SHUFFLE = false, VB_REPEAT = false;
let VX_CUR_ID = null, VX_SAVE_TICK = 0;

function fmtSec(sec) {
  sec = Math.max(0, Math.floor(sec || 0));
  const m = Math.floor(sec / 60), s = sec % 60;
  return `${m}:${String(s).padStart(2, '0')}`;
}

async function loadMedia() {
  const d = await (await fetch('/api/v6/media')).json();
  MEDIA_DATA = d || { audio: [], video: [], images: [] };
  renderMusicList();
  renderCinemaList();
  renderGallery();
}

function renderMusicList() {
  const box = document.getElementById('vb-list');
  if (!box) return;
  const q = (document.getElementById('vb-q')?.value || '').trim().toLowerCase();
  const list = MEDIA_DATA.audio.filter(a => !q || a.name.toLowerCase().includes(q));
  box.innerHTML = list.length ? list.map(a => {
    const i = MEDIA_DATA.audio.indexOf(a);
    return `<div class="note-item ${i===VB_IDX && VB_AUDIO.src ? 'active' : ''}" style="display:flex; justify-content:space-between; align-items:center;" onclick="vbPlay(${i})">
      <strong>${esc(a.name)}</strong><span class="mono" style="font-size:11px; color:var(--dim);">${fmtBytes(a.size_bytes)}</span>
    </div>`;
  }).join('') : '<div style="color:var(--dim);font-size:13px;">Ve VFS zatím nejsou žádné audio soubory (.mp3/.wav/.flac). Můžeš výše vložit přímou URL streamu.</div>';
}

function initViz() {
  if (VB_CTX || !window.AudioContext) return;
  try {
    VB_CTX = new (window.AudioContext || window.webkitAudioContext)();
    const src = VB_CTX.createMediaElementSource(VB_AUDIO);
    VB_ANALYSER = VB_CTX.createAnalyser();
    VB_ANALYSER.fftSize = 128;
    src.connect(VB_ANALYSER);
    VB_ANALYSER.connect(VB_CTX.destination);
    const cv = document.getElementById('vb-canvas'), ctx = cv.getContext('2d');
    const data = new Uint8Array(VB_ANALYSER.frequencyBinCount);
    function draw() {
      requestAnimationFrame(draw);
      VB_ANALYSER.getByteFrequencyData(data);
      ctx.clearRect(0, 0, cv.width, cv.height);
      const bw = cv.width / data.length;
      for (let i = 0; i < data.length; i++) {
        const h = (data[i] / 255) * cv.height;
        ctx.fillStyle = i % 2 === 0 ? '#38BDF8' : '#22C55E';
        ctx.fillRect(i * bw, cv.height - h, bw - 2, h);
      }
    }
    draw();
  } catch (e) {}
}

VB_AUDIO.addEventListener('timeupdate', () => {
  const sk = document.getElementById('vb-seek');
  const ct = document.getElementById('vb-cur-t');
  const dt = document.getElementById('vb-dur-t');
  if (ct) ct.textContent = fmtSec(VB_AUDIO.currentTime);
  if (dt) dt.textContent = fmtSec(VB_AUDIO.duration);
  if (sk && VB_AUDIO.duration) sk.value = Math.round((VB_AUDIO.currentTime / VB_AUDIO.duration) * 100);
});
VB_AUDIO.addEventListener('ended', () => {
  if (VB_REPEAT) { VB_AUDIO.currentTime = 0; VB_AUDIO.play().catch(() => {}); }
  else vbNext();
});

function vbSeekTo(pct) {
  if (VB_AUDIO.duration) VB_AUDIO.currentTime = (Number(pct) / 100) * VB_AUDIO.duration;
}
function vbToggleShuffle() {
  VB_SHUFFLE = !VB_SHUFFLE;
  const b = document.getElementById('vb-shuf-btn');
  if (b) b.classList.toggle('hx-btn-pri', VB_SHUFFLE);
}
function vbToggleRepeat() {
  VB_REPEAT = !VB_REPEAT;
  const b = document.getElementById('vb-rep-btn');
  if (b) b.classList.toggle('hx-btn-pri', VB_REPEAT);
}

function vbPlay(idx) {
  const tr = MEDIA_DATA.audio[idx]; if (!tr) return;
  VB_IDX = idx;
  VB_AUDIO.src = tr.url;
  initViz();
  if (VB_CTX && VB_CTX.state === 'suspended') VB_CTX.resume();
  VB_AUDIO.play().catch(() => {});
  document.getElementById('vb-now-title').textContent = tr.name;
  document.getElementById('vb-play-btn').textContent = 'Pauza';
  document.getElementById('mp-title').textContent = tr.name;
  document.getElementById('hx-miniplayer').classList.add('show');
  updateIsland('Hraje: ' + tr.name, true);
  renderMusicList();
}

function playCustomAudio() {
  const u = document.getElementById('vb-ext-url').value.trim(); if (!u) return;
  VB_AUDIO.src = u; VB_AUDIO.play().catch(() => {});
  document.getElementById('vb-now-title').textContent = u;
  document.getElementById('mp-title').textContent = 'Externí stream';
  document.getElementById('hx-miniplayer').classList.add('show');
  updateIsland('Audio stream aktivní', true);
}

function vbToggle() {
  if (VB_AUDIO.paused) { VB_AUDIO.play().catch(() => {}); document.getElementById('vb-play-btn').textContent = 'Pauza'; }
  else { VB_AUDIO.pause(); document.getElementById('vb-play-btn').textContent = 'Play'; }
}
function vbPrev() { if (MEDIA_DATA.audio.length) vbPlay((VB_IDX - 1 + MEDIA_DATA.audio.length) % MEDIA_DATA.audio.length); }
function vbNext() {
  if (!MEDIA_DATA.audio.length) return;
  const next = VB_SHUFFLE ? Math.floor(Math.random() * MEDIA_DATA.audio.length) : (VB_IDX + 1) % MEDIA_DATA.audio.length;
  vbPlay(next);
}

// ==================== VAULTFLIX CINEMA (TITULKY + PROGRESS) ====================
function playCinemaVideo(idx) {
  const v = MEDIA_DATA.video[idx];
  const vid = document.getElementById('vx-video');
  if (!v || !vid) return;
  VX_CUR_ID = v.id;
  vid.innerHTML = '';
  vid.src = v.url;
  const subSt = document.getElementById('vx-sub-status');
  if (v.subtitle_url) {
    const tr = document.createElement('track');
    tr.kind = 'subtitles';
    tr.label = 'Česky / Auto';
    tr.srclang = 'cs';
    tr.src = v.subtitle_url;
    tr.default = true;
    vid.appendChild(tr);
    if (subSt) subSt.textContent = 'Titulky připojeny automaticky (.VTT)';
  } else if (subSt) {
    subSt.textContent = 'Titulky: žádný .srt/.vtt soubor se stejným názvem';
  }
  const lbl = document.getElementById('vx-now-lbl');
  if (lbl) lbl.textContent = 'Přehrává se: ' + v.name;
  vid.onloadedmetadata = () => {
    if (v.progress && v.progress.position > 5 && v.progress.position < (vid.duration - 10)) {
      vid.currentTime = v.progress.position;
      toast('Pokračuji od ' + fmtSec(v.progress.position));
    }
  };
  vid.play().catch(() => {});
}

const vxVidEl = document.getElementById('vx-video');
if (vxVidEl) {
  vxVidEl.addEventListener('timeupdate', () => {
    const now = Date.now();
    if (!VX_CUR_ID || now - VX_SAVE_TICK < 8000 || !vxVidEl.duration) return;
    VX_SAVE_TICK = now;
    fetch('/api/v6/media/progress', {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ id: VX_CUR_ID, position: vxVidEl.currentTime, duration: vxVidEl.duration })
    }).catch(() => {});
  });
}

function vxSpeed(rate) {
  const vid = document.getElementById('vx-video');
  if (vid) { vid.playbackRate = rate; toast('Rychlost: ' + rate + '×'); }
}
function vxTogglePip() {
  const vid = document.getElementById('vx-video');
  if (vid && document.pictureInPictureEnabled) {
    if (document.pictureInPictureElement) document.exitPictureInPicture();
    else vid.requestPictureInPicture().catch(() => {});
  }
}

function renderCinemaList() {
  const g = document.getElementById('vx-grid'); if (!g) return;
  g.innerHTML = MEDIA_DATA.video.map((v, i) => {
    const prog = v.progress && v.progress.duration ? Math.min(100, Math.round((v.progress.position / v.progress.duration) * 100)) : 0;
    return `<div class="vfs-card" onclick="playCinemaVideo(${i})">
      <div style="display:flex; justify-content:space-between; align-items:center;">
        <span class="hx-pill ac">${v.subtitle_url ? 'TITULKY' : 'VIDEO'}</span>
        <span class="mono" style="font-size:10.5px; color:var(--dim);">${fmtBytes(v.size_bytes)}</span>
      </div>
      <strong style="font-size:12.5px; word-break:break-word; margin-top:4px;">${esc(v.name)}</strong>
      ${prog ? `<div class="hx-meter" style="margin:4px 0 0;"><div class="hx-meter-bar" style="width:${prog}%;"></div></div>` : ''}
    </div>`;
  }).join('') || '<div class="hx-card" style="grid-column:1/-1; color:var(--dim);">Nahraj video do VFS pro okamžité přehrávání.</div>';
}

// ==================== VAULTPHOTOS LIGHTBOX ====================
let GAL_LIST = [], GAL_IDX = 0;
function openGalleryLightbox(idx) {
  GAL_IDX = idx;
  const im = GAL_LIST[GAL_IDX];
  if (!im) return;
  openModal(`
    <div class="hx-card-hd">
      <div><strong>${esc(im.name)}</strong> <span class="mono" style="font-size:11px;color:var(--muted);">(${GAL_IDX+1}/${GAL_LIST.length} • ${fmtBytes(im.size_bytes)})</span></div>
      <div style="display:flex; gap:6px;">
        <button class="hx-btn hx-btn-sm" onclick="openGalleryLightbox((GAL_IDX-1+GAL_LIST.length)%GAL_LIST.length)">← Předchozí</button>
        <button class="hx-btn hx-btn-sm" onclick="openGalleryLightbox((GAL_IDX+1)%GAL_LIST.length)">Další →</button>
        <a class="hx-btn hx-btn-sm hx-btn-pri" href="${esc(im.url)}" target="_blank">Stáhnout</a>
        <button class="hx-btn hx-btn-sm" onclick="closeModal()">✕</button>
      </div>
    </div>
    <img src="${esc(im.url)}" style="max-width:100%; max-height:74vh; display:block; margin:auto; border-radius:12px;">
  `, true);
}

function renderGallery() {
  const g = document.getElementById('gal-grid'); if (!g) return;
  const q = (document.getElementById('gal-q')?.value || '').trim().toLowerCase();
  GAL_LIST = MEDIA_DATA.images.filter(im => !q || im.name.toLowerCase().includes(q));
  const cnt = document.getElementById('gal-cnt');
  if (cnt) cnt.textContent = GAL_LIST.length + ' obrázků ve VFS';
  g.innerHTML = GAL_LIST.map((im, i) => `<div class="gal-tile" onclick="openGalleryLightbox(${i})"><img src="${esc(im.url)}" loading="lazy" alt="${esc(im.name)}"></div>`).join('')
    || '<div class="hx-card" style="grid-column:1/-1; color:var(--dim);">Žádné obrázky ve VFS.</div>';
}

// ==================== VAULTOPS NETWORK LAB ====================
let ACTIVE_WH_ID = '';
async function nlRunProbe() {
  const url = document.getElementById('nl-url').value.trim();
  const out = document.getElementById('nl-out');
  if (!url) return;
  out.textContent = 'Testuji doménu, SSL a odezvu...';
  const r = await fetch('/api/v6/netlab/probe', {
    method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ url })
  });
  const d = await r.json();
  if (!r.ok) { out.textContent = 'Chyba: ' + (d.detail || r.status); return; }
  const sslTxt = d.ssl && d.ssl.enabled
    ? (d.ssl.valid ? `PLATNÝ (${d.ssl.protocol}, zbývá ${d.ssl.days_left} dní)\nVydavatel: ${d.ssl.issuer}\nExpirace: ${d.ssl.expires}` : `NEPLATNÝ (${d.ssl.error})`)
    : 'Bez HTTPS';
  out.textContent = `Host: ${d.host}\nDNS IP: ${(d.ips||[]).join(', ')}\nHTTP Status: ${d.http.status} (${d.http.latency_ms} ms)\nSSL/TLS: ${sslTxt}`;
}

async function whCreate() {
  const d = await (await fetch('/api/v6/webhook/create', { method: 'POST' })).json();
  ACTIVE_WH_ID = d.hook_id;
  document.getElementById('wh-url').value = location.origin + d.url;
  toast('Webhook připraven');
  whRefresh();
}
async function whRefresh() {
  if (!ACTIVE_WH_ID) return;
  const d = await (await fetch('/api/v6/webhook/' + encodeURIComponent(ACTIVE_WH_ID))).json();
  const box = document.getElementById('wh-events');
  box.textContent = (d.events || []).length
    ? d.events.map(e => `[${e.at.slice(11,19)}] ${e.method} z ${e.ip}\n${e.body || '(prázdné tělo)'}`).join('\n---\n')
    : 'Zatím žádné příchozí požadavky na tuto URL.';
}

function tkFormatJson() {
  try { const el = document.getElementById('tk-json'); el.value = JSON.stringify(JSON.parse(el.value), null, 2); toast('JSON naformátován'); }
  catch (e) { toast('Neplatný JSON', true); }
}
function tkDecodeJwt() {
  try {
    const raw = document.getElementById('tk-json').value.trim();
    const parts = raw.split('.');
    if (parts.length < 2) throw new Error('Není JWT');
    const dec = (s) => JSON.parse(decodeURIComponent(escape(atob(s.replace(/-/g, '+').replace(/_/g, '/')))));
    document.getElementById('tk-json').value = JSON.stringify({ header: dec(parts[0]), payload: dec(parts[1]) }, null, 2);
    toast('JWT dekódován');
  } catch (e) { toast('Vlož platný JWT token (header.payload.sig)', true); }
}
async function tkHashText() {
  const dg = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(document.getElementById('tk-json').value));
  document.getElementById('tk-hash-out').value = Array.from(new Uint8Array(dg)).map(b => b.toString(16).padStart(2, '0')).join('');
}

async function dzCreateQuick() {
  const title = document.getElementById('dz-title').value.trim() || 'Příjem souborů';
  const pin = document.getElementById('dz-pin').value.trim();
  const r = await fetch('/api/v6/dropzone/create', {
    method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ title, pin })
  });
  const d = await r.json();
  if (d.url) {
    const full = location.origin + d.url;
    document.getElementById('dz-quick-out').innerHTML = `Portál aktivní: <a href="${esc(d.url)}" target="_blank" style="color:var(--accent);">${esc(full)}</a> <button class="hx-btn hx-btn-sm" onclick="navigator.clipboard.writeText('${esc(full)}');toast('Zkopírováno')">Kopírovat</button>`;
    toast('VaultDrop vytvořen');
  }
}

// ==================== VAULTSTUDIO CODE & WEB ====================
let ST_CUR = '';
function renderStSel() {
  const ed = (BOOT.files || []).filter(f => f.type === 'file' && !f.trashed && !f.is_delta && /\.(html|css|js|py|json|md|txt)$/i.test(f.name));
  document.getElementById('st-sel').innerHTML = '<option value="">-- Vyber soubor --</option>' + ed.map(f => `<option value="${esc(f.id)}">${esc(f.name)}</option>`).join('');
  if (ST_CUR) document.getElementById('st-sel').value = ST_CUR;
}
async function stLoad(id) {
  if (!id) return; ST_CUR = id;
  const d = await (await fetch('/api/ultra/studio/read/' + encodeURIComponent(id))).json();
  document.getElementById('st-ed').value = d.content || '';
  document.getElementById('st-prev').srcdoc = d.content || '';
}
async function stSave() {
  if (!ST_CUR) return;
  await fetch('/api/ultra/files/save-text', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ id: ST_CUR, content: document.getElementById('st-ed').value }) });
  toast('Soubor uložen'); refreshBootstrap();
}
function stNewQuick() {
  openModal(`<h3>Nový HTML/Kód soubor</h3><input class="hx-inp" id="st-new-n" placeholder="stranka.html" style="margin-bottom:10px;"><button class="hx-btn hx-btn-lox" style="width:100%;" onclick="stNewDo()">Vytvořit a otevřít</button>`);
}
async function stNewDo() {
  const name = document.getElementById('st-new-n').value.trim(); if (!name) return;
  const r = await fetch('/api/ultra/files/create', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ name, content: '<!DOCTYPE html>\n<html><body style="font-family:sans-serif;padding:40px;">\n  <h1>Nová stránka</h1>\n</body></html>' }) });
  const d = await r.json();
  closeModal();
  await refreshBootstrap();
  if (d.id) { ST_CUR = d.id; renderStSel(); stLoad(d.id); }
}
function stOpenExt() {
  if (ST_CUR) window.open('/api/files/raw/' + encodeURIComponent(ST_CUR), '_blank');
}

// ==================== VAULTSHELL & ADMIN ====================
let TM_HIST = [], TM_HPTR = -1;
function tmKeyDown(e) {
  const inp = document.getElementById('tm-in');
  if (e.key === 'Enter') { runTm(); return; }
  if (e.key === 'ArrowUp' && TM_HIST.length) {
    e.preventDefault();
    TM_HPTR = Math.min(TM_HIST.length - 1, TM_HPTR + 1);
    inp.value = TM_HIST[TM_HPTR];
  } else if (e.key === 'ArrowDown') {
    e.preventDefault();
    TM_HPTR = Math.max(-1, TM_HPTR - 1);
    inp.value = TM_HPTR >= 0 ? TM_HIST[TM_HPTR] : '';
  }
}
function runQuickTm(cmd) {
  document.getElementById('tm-in').value = cmd;
  runTm();
}
async function runTm() {
  const inp = document.getElementById('tm-in'), out = document.getElementById('tm-out'), cmd = inp.value.trim();
  if (!cmd) return;
  TM_HIST.unshift(cmd); TM_HPTR = -1;
  inp.value = '';
  if (cmd === 'clear') { out.textContent = ''; return; }
  out.textContent += `vaultgrid@core:~# ${cmd}\n`;
  const d = await (await fetch('/api/ultra/terminal', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ command: cmd }) })).json();
  out.textContent += (d.output || '') + '\n\n';
  out.scrollTop = out.scrollHeight;
}

async function renderAdmin() {
  document.getElementById('adm-users').innerHTML = (BOOT.users || []).map(u => `<tr><td><strong>${esc(u.username)}</strong></td><td><span class="hx-pill ac">${esc(u.role)}</span></td><td class="mono">${esc(u.source||'local')}</td></tr>`).join('');
  const d = await (await fetch('/api/ultra/tokens')).json();
  document.getElementById('adm-tokens').innerHTML = (d.tokens || []).map(t => `<div class="note-item" style="display:flex;justify-content:space-between;align-items:center;"><span><strong>${esc(t.label)}</strong> (${esc(t.masked)})</span><button class="hx-btn hx-btn-sm hx-btn-bad" onclick="delTok('${esc(t.id)}')">✕</button></div>`).join('') || '<div style="color:var(--dim);">Žádné tokeny.</div>';

  const dzRes = await (await fetch('/api/v6/dropzone/list')).json();
  const dzEl = document.getElementById('adm-dropzones');
  if (dzEl) {
    dzEl.innerHTML = (dzRes.dropzones || []).map(z => `<div class="note-item" style="display:flex;justify-content:space-between;align-items:center;">
      <div><strong>${esc(z.title)}</strong><div class="mono" style="font-size:11px;color:var(--accent);">/drop/${esc(z.slug)} (${z.uploads_count||0} souborů)</div></div>
      <div style="display:flex;gap:5px;"><a class="hx-btn hx-btn-sm" href="/drop/${esc(z.slug)}" target="_blank">Otevřít</a><button class="hx-btn hx-btn-sm hx-btn-bad" onclick="delDropzone('${esc(z.id)}')">✕</button></div>
    </div>`).join('') || '<div style="color:var(--dim);font-size:12.5px;">Zatím žádné VaultDrop portály.</div>';
  }

  const rRes = await (await fetch('/api/v6/rules')).json();
  const rEl = document.getElementById('adm-rules');
  if (rEl) {
    rEl.innerHTML = (rRes.rules || []).map(r => `<div class="note-item" style="display:flex;justify-content:space-between;align-items:center;">
      <span><strong>.${esc(r.ext||'*')}</strong> → ${esc(r.dest_folder||'(původní)')} ${r.add_tag?'#'+esc(r.add_tag):''}</span>
      <button class="hx-btn hx-btn-sm hx-btn-bad" onclick="delRule('${esc(r.id)}')">✕</button>
    </div>`).join('') || '<div style="color:var(--dim);font-size:12.5px;">Zatím žádná automatizační pravidla.</div>';
  }
}

async function mkToken() {
  const d = await (await fetch('/api/ultra/tokens/create', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ label: 'VaultGrid-Agent' }) })).json();
  if (d.token) { document.getElementById('adm-tok-new').style.display = 'block'; document.getElementById('adm-tok-val').value = d.token; renderAdmin(); }
}
async function delTok(id) { await fetch('/api/ultra/tokens/' + encodeURIComponent(id), { method: 'DELETE' }); renderAdmin(); }
async function delDropzone(id) { await fetch('/api/v6/dropzone/' + encodeURIComponent(id), { method: 'DELETE' }); renderAdmin(); }
async function delRule(id) { await fetch('/api/v6/rules/' + encodeURIComponent(id), { method: 'DELETE' }); renderAdmin(); }
async function runAllRules() {
  const d = await (await fetch('/api/v6/rules/run', { method: 'POST' })).json();
  toast('Pravidla aplikována (' + (d.updated || 0) + ' změn)');
  refreshBootstrap();
}
function openAddRuleModal() {
  openModal(`<h3>Nové automatizační pravidlo</h3>
    <input class="hx-inp" id="rl-ext" placeholder="Přípona (např. pdf, mp4, jpg)" style="margin-bottom:8px;">
    <input class="hx-inp" id="rl-dest" placeholder="Cílová složka (např. /Faktury)" style="margin-bottom:8px;">
    <input class="hx-inp" id="rl-tag" placeholder="Přidat štítek (např. faktura)" style="margin-bottom:12px;">
    <button class="hx-btn hx-btn-lox" style="width:100%;" onclick="addRuleDo()">Uložit pravidlo</button>`);
}
async function addRuleDo() {
  await fetch('/api/v6/rules', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({ ext: document.getElementById('rl-ext').value, dest_folder: document.getElementById('rl-dest').value, add_tag: document.getElementById('rl-tag').value })
  });
  closeModal(); renderAdmin();
}
function openAddUserModal() {
  openModal(`<h3>Nový uživatel</h3><input class="hx-inp" id="au-u" placeholder="Uživatelské jméno" style="margin-bottom:8px;"><input class="hx-inp" id="au-p" type="password" placeholder="Heslo" style="margin-bottom:10px;"><button class="hx-btn hx-btn-lox" style="width:100%;" onclick="addUserDo()">Vytvořit</button>`);
}
async function addUserDo() {
  await fetch('/api/ultra/users/create', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ username: document.getElementById('au-u').value, password: document.getElementById('au-p').value, role: 'member' }) });
  closeModal(); refreshBootstrap();
}
"""


def register_os_v6_apps_media(app, ctx: Dict[str, Any]) -> None:
    return None
