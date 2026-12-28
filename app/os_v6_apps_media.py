from typing import Dict, Any

APPS_MEDIA_HTML = r"""
<!-- ==================== 6. VAULTBEATS AUDIO PLAYER ==================== -->
<section class="hx-view" id="v-music">
  <div class="hx-card-hd">
    <h2 style="margin:0; font-size:20px;">🎵 VaultBeats Audio Player</h2>
    <div style="display:flex; gap:7px; flex-wrap:wrap;">
      <input class="hx-inp" id="vb-ext-url" placeholder="Přímá MP3 / Stream URL..." style="width:230px;">
      <button class="hx-btn hx-btn-sm hx-btn-lox" onclick="playCustomAudio()">Přehrát URL</button>
    </div>
  </div>
  <div class="hx-card" style="margin-bottom:14px;">
    <canvas class="vb-viz" id="vb-canvas" width="900" height="120"></canvas>
    <div style="display:flex; justify-content:space-between; align-items:center; margin-top:12px; flex-wrap:wrap; gap:10px;">
      <strong id="vb-now-title">Vyber skladbu ze seznamu níže</strong>
      <div style="display:flex; gap:8px;">
        <button class="hx-btn hx-btn-sm" onclick="vbPrev()">⏮️</button>
        <button class="hx-btn hx-btn-sm hx-btn-lox" onclick="vbToggle()" id="vb-play-btn">▶️ Play</button>
        <button class="hx-btn hx-btn-sm" onclick="vbNext()">⏭️</button>
      </div>
    </div>
  </div>
  <div class="hx-card" id="vb-list"></div>
</section>

<!-- ==================== 7. VAULTFLIX CINEMA DRAWER ==================== -->
<section class="hx-view" id="v-cinema">
  <div class="hx-card-hd">
    <h2 style="margin:0; font-size:20px;">🍿 VaultFlix Cinema</h2>
    <button class="hx-btn hx-btn-pri" onclick="openFrameApp('/cinema', 'Cinema Watch Party PRO')">Otevřít Watch Party & 3D Sál</button>
  </div>
  <div class="hx-card" style="background:#000; margin-bottom:14px; text-align:center;">
    <video id="vx-video" controls style="width:100%; max-height:62vh; border-radius:12px;"></video>
  </div>
  <div class="vfs-grid" id="vx-grid"></div>
</section>

<!-- ==================== 8. PHOTO GALLERY & LIGHTBOX ==================== -->
<section class="hx-view" id="v-gallery">
  <div class="hx-card-hd"><h2 style="margin:0; font-size:20px;">🖼️ Photo Gallery</h2></div>
  <div class="gal-grid" id="gal-grid"></div>
</section>

<!-- ==================== 9. DEV & SYSTEM TOOLKIT ==================== -->
<section class="hx-view" id="v-toolkit">
  <h2 style="margin:0 0 14px; font-size:20px;">🧰 Dev & System Toolkit (Offline)</h2>
  <div class="tk-grid">
    <div class="hx-card">
      <strong>JSON Formatter & Validator</strong>
      <textarea class="hx-txt mono" id="tk-json" rows="5" placeholder='{"a":1,"b":2}' style="margin:8px 0;"></textarea>
      <button class="hx-btn hx-btn-pri hx-btn-sm" onclick="tkFormatJson()">Formátovat JSON</button>
    </div>
    <div class="hx-card">
      <strong>Base64 & SHA-256 Hash</strong>
      <textarea class="hx-txt mono" id="tk-hash-in" rows="3" placeholder="Text..." style="margin:8px 0;"></textarea>
      <div style="display:flex; gap:6px; margin-bottom:8px;">
        <button class="hx-btn hx-btn-sm" onclick="tkB64Enc()">Base64 +</button>
        <button class="hx-btn hx-btn-sm" onclick="tkB64Dec()">Base64 -</button>
        <button class="hx-btn hx-btn-sm hx-btn-lox" onclick="tkSha()">SHA-256</button>
      </div>
      <input class="hx-inp mono" id="tk-hash-out" readonly>
    </div>
    <div class="hx-card">
      <strong>Generátor hesel</strong>
      <input class="hx-inp mono" id="tk-pw-out" readonly style="margin:8px 0;">
      <div style="display:flex; gap:6px;">
        <button class="hx-btn hx-btn-lox hx-btn-sm" onclick="tkGenPw(20)">20 znaků</button>
        <button class="hx-btn hx-btn-sm" onclick="tkGenPw(32)">32 znaků</button>
        <button class="hx-btn hx-btn-sm" onclick="navigator.clipboard.writeText(document.getElementById('tk-pw-out').value); toast('Zkopírováno!');">📋</button>
      </div>
    </div>
    <div class="hx-card">
      <strong>Převodník dat (MB / GB / TB)</strong>
      <input class="hx-inp mono" id="tk-bytes" type="number" value="1024" oninput="tkCalcBytes()" style="margin:8px 0;">
      <div class="mono" id="tk-bytes-out" style="font-size:12px; color:var(--accent);"></div>
    </div>
  </div>
</section>

<!-- ==================== 10. CODE STUDIO PRO ==================== -->
<section class="hx-view" id="v-studio">
  <div class="hx-card-hd">
    <h2 style="margin:0; font-size:20px;">💻 Code & Live Web Studio</h2>
    <div style="display:flex; gap:7px; flex-wrap:wrap;">
      <select class="hx-sel" id="st-sel" style="width:200px;" onchange="stLoad(this.value)"></select>
      <button class="hx-btn hx-btn-lox" onclick="stSave()">💾 Uložit</button>
    </div>
  </div>
  <div class="hx-grid-eq" style="height:calc(100vh - 160px);">
    <textarea class="hx-txt mono" id="st-ed" style="height:100%; resize:none;" oninput="document.getElementById('st-prev').srcdoc=this.value"></textarea>
    <iframe id="st-prev" sandbox="allow-scripts" style="width:100%; height:100%; border:1px solid var(--border); border-radius:14px; background:#fff;"></iframe>
  </div>
</section>

<!-- ==================== 11. TERMINAL & ADMIN ==================== -->
<section class="hx-view" id="v-terminal">
  <div class="hx-card-hd"><h2 style="margin:0; font-size:20px;">⌨️ Diagnostic Shell</h2><button class="hx-btn hx-btn-sm" onclick="document.getElementById('tm-out').textContent=''">Clear</button></div>
  <div class="hx-term" id="tm-out">VaultGrid Horizon v6.0 Shell — napiš 'help' pro seznam příkazů.

</div>
  <div style="display:flex; gap:8px; margin-top:8px;">
    <input class="hx-inp mono" id="tm-in" placeholder="help | stats | db | ls | users | audit" onkeydown="if(event.key==='Enter') runTm()">
    <button class="hx-btn hx-btn-pri" onclick="runTm()">Spustit</button>
  </div>
</section>

<section class="hx-view" id="v-admin">
  <div class="hx-grid-eq">
    <div class="hx-card">
      <div class="hx-card-hd"><strong>Uživatelé & Role</strong><button class="hx-btn hx-btn-sm hx-btn-lox" onclick="openAddUserModal()">+ Nový</button></div>
      <div style="overflow-x:auto;"><table class="hx-tbl"><thead><tr><th>Uživatel</th><th>Role</th><th>Zdroj</th></tr></thead><tbody id="adm-users"></tbody></table></div>
    </div>
    <div class="hx-card">
      <div class="hx-card-hd"><strong>API Tokeny</strong><button class="hx-btn hx-btn-sm hx-btn-pri" onclick="mkToken()">+ Token</button></div>
      <div id="adm-tok-new" style="display:none; margin-bottom:10px;"><input class="hx-inp mono" id="adm-tok-val" readonly onclick="this.select(); navigator.clipboard.writeText(this.value); toast('Zkopírováno!');"></div>
      <div id="adm-tokens"></div>
    </div>
  </div>
</section>
"""

APPS_MEDIA_JS = r"""
let MEDIA_DATA = { audio: [], video: [], images: [] };
let VB_AUDIO = new Audio(), VB_IDX = 0, VB_CTX = null, VB_ANALYSER = null;

async function loadMedia() {
  const d = await (await fetch('/api/v6/media')).json();
  MEDIA_DATA = d || { audio: [], video: [], images: [] };
  renderMusicList(); renderCinemaList(); renderGallery();
}

function renderMusicList() {
  const box = document.getElementById('vb-list');
  if (!box) return;
  box.innerHTML = MEDIA_DATA.audio.length ? MEDIA_DATA.audio.map((a, i) => `
    <div class="note-item" style="display:flex; justify-content:space-between;" onclick="vbPlay(${i})">
      <strong>🎵 ${esc(a.name)}</strong><span class="mono" style="font-size:11px; color:var(--dim);">${fmtBytes(a.size_bytes)}</span>
    </div>`).join('') : '<div style="color:var(--dim);font-size:13px;">Ve VFS zatím nejsou žádné audio soubory (.mp3/.wav/.flac). Můžeš výše vložit přímou URL streamu!</div>';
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
        ctx.fillStyle = i % 2 === 0 ? '#38BDF8' : '#69C350';
        ctx.fillRect(i * bw, cv.height - h, bw - 2, h);
      }
    }
    draw();
  } catch (e) {}
}

function vbPlay(idx) {
  const tr = MEDIA_DATA.audio[idx]; if (!tr) return;
  VB_IDX = idx;
  VB_AUDIO.src = tr.url;
  initViz();
  if (VB_CTX && VB_CTX.state === 'suspended') VB_CTX.resume();
  VB_AUDIO.play().catch(() => {});
  document.getElementById('vb-now-title').textContent = tr.name;
  document.getElementById('mp-title').textContent = '🎵 ' + tr.name;
  document.getElementById('hx-miniplayer').classList.add('show');
  updateIsland('🎵 ' + tr.name, true);
}
function playCustomAudio() {
  const u = document.getElementById('vb-ext-url').value.trim(); if (!u) return;
  VB_AUDIO.src = u; VB_AUDIO.play().catch(() => {});
  document.getElementById('vb-now-title').textContent = u;
  document.getElementById('mp-title').textContent = '🎵 Stream';
  document.getElementById('hx-miniplayer').classList.add('show');
  updateIsland('🎵 Hraje audio stream', true);
}
function vbToggle() {
  if (VB_AUDIO.paused) { VB_AUDIO.play().catch(() => {}); document.getElementById('vb-play-btn').textContent = '⏸️ Pause'; }
  else { VB_AUDIO.pause(); document.getElementById('vb-play-btn').textContent = '▶️ Play'; }
}
function vbPrev() { if (MEDIA_DATA.audio.length) vbPlay((VB_IDX - 1 + MEDIA_DATA.audio.length) % MEDIA_DATA.audio.length); }
function vbNext() { if (MEDIA_DATA.audio.length) vbPlay((VB_IDX + 1) % MEDIA_DATA.audio.length); }

function renderCinemaList() {
  const g = document.getElementById('vx-grid'); if (!g) return;
  g.innerHTML = MEDIA_DATA.video.map(v => `<div class="vfs-card" onclick="document.getElementById('vx-video').src='${esc(v.url)}'; document.getElementById('vx-video').play().catch(()=>{})">
    <div style="font-size:28px;">🎬</div><strong style="font-size:12.5px; word-break:break-word;">${esc(v.name)}</strong><div style="font-size:11px; color:var(--dim);">${fmtBytes(v.size_bytes)}</div>
  </div>`).join('') || '<div class="hx-card" style="grid-column:1/-1; color:var(--dim);">Nahraj video do VFS pro okamžité přehrávání.</div>';
}

function renderGallery() {
  const g = document.getElementById('gal-grid'); if (!g) return;
  g.innerHTML = MEDIA_DATA.images.map(im => `<div class="gal-tile" onclick="openModal('<img src=\\'${esc(im.url)}\\' style=\\'max-width:100%;max-height:78vh;display:block;margin:auto;border-radius:12px;\\'>', true)"><img src="${esc(im.url)}" loading="lazy" alt="${esc(im.name)}"></div>`).join('')
    || '<div class="hx-card" style="grid-column:1/-1; color:var(--dim);">Žádné obrázky ve VFS.</div>';
}

// ==================== DEV TOOLKIT ====================
function tkFormatJson() {
  try { const el = document.getElementById('tk-json'); el.value = JSON.stringify(JSON.parse(el.value), null, 2); toast('JSON OK'); }
  catch (e) { toast('Neplatný JSON', true); }
}
function tkB64Enc() { document.getElementById('tk-hash-out').value = btoa(unescape(encodeURIComponent(document.getElementById('tk-hash-in').value))); }
function tkB64Dec() { try { document.getElementById('tk-hash-out').value = decodeURIComponent(escape(atob(document.getElementById('tk-hash-in').value))); } catch (e) { toast('Chyba Base64', true); } }
async function tkSha() {
  const dg = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(document.getElementById('tk-hash-in').value));
  document.getElementById('tk-hash-out').value = Array.from(new Uint8Array(dg)).map(b => b.toString(16).padStart(2, '0')).join('');
}
function tkGenPw(len) {
  const ch = 'abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789!@#$%&*-_';
  const a = crypto.getRandomValues(new Uint32Array(len));
  document.getElementById('tk-pw-out').value = Array.from(a, x => ch[x % ch.length]).join('');
}
function tkCalcBytes() {
  const mb = Number(document.getElementById('tk-bytes').value || 0);
  document.getElementById('tk-bytes-out').textContent = `${(mb * 1024).toFixed(0)} KB  |  ${(mb / 1024).toFixed(3)} GB  |  ${(mb / 1048576).toFixed(5)} TB`;
}
tkCalcBytes();

// ==================== CODE STUDIO ====================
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
  toast('Uloženo!'); refreshBootstrap();
}

// ==================== TERMINAL & ADMIN ====================
async function runTm() {
  const inp = document.getElementById('tm-in'), out = document.getElementById('tm-out'), cmd = inp.value.trim();
  if (!cmd) return; inp.value = ''; if (cmd === 'clear') { out.textContent = ''; return; }
  out.textContent += `horizon@core:~# ${cmd}\n`;
  const d = await (await fetch('/api/ultra/terminal', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ command: cmd }) })).json();
  out.textContent += (d.output || '') + '\n\n'; out.scrollTop = out.scrollHeight;
}
async function renderAdmin() {
  document.getElementById('adm-users').innerHTML = (BOOT.users || []).map(u => `<tr><td><strong>${esc(u.username)}</strong></td><td><span class="hx-pill ac">${esc(u.role)}</span></td><td class="mono">${esc(u.source||'local')}</td></tr>`).join('');
  const d = await (await fetch('/api/ultra/tokens')).json();
  document.getElementById('adm-tokens').innerHTML = (d.tokens || []).map(t => `<div class="note-item" style="display:flex;justify-content:space-between;"><span><strong>${esc(t.label)}</strong> (${esc(t.masked)})</span><button class="hx-btn hx-btn-sm hx-btn-bad" onclick="delTok('${esc(t.id)}')">✕</button></div>`).join('') || '<div style="color:var(--dim);">Žádné tokeny.</div>';
}
async function mkToken() {
  const d = await (await fetch('/api/ultra/tokens/create', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ label: 'Horizon-Token' }) })).json();
  if (d.token) { document.getElementById('adm-tok-new').style.display = 'block'; document.getElementById('adm-tok-val').value = d.token; renderAdmin(); }
}
async function delTok(id) { await fetch('/api/ultra/tokens/' + encodeURIComponent(id), { method: 'DELETE' }); renderAdmin(); }
function openAddUserModal() {
  openModal(`<h3>Nový uživatel</h3><input class="hx-inp" id="au-u" placeholder="Jméno" style="margin-bottom:8px;"><input class="hx-inp" id="au-p" type="password" placeholder="Heslo" style="margin-bottom:10px;"><button class="hx-btn hx-btn-lox" style="width:100%;" onclick="addUserDo()">Vytvořit</button>`);
}
async function addUserDo() {
  await fetch('/api/ultra/users/create', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ username: document.getElementById('au-u').value, password: document.getElementById('au-p').value, role: 'member' }) });
  closeModal(); refreshBootstrap();
}
"""


def register_os_v6_apps_media(app, ctx: Dict[str, Any]) -> None:
    return None
