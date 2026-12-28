from typing import Dict, Any

APPS_CORE_HTML = r"""
<!-- ==================== 1. LOXONE x NETFLIX HUB ==================== -->
<section class="hx-view active" id="v-hub">
  <div class="nf-hero">
    <div class="nf-hero-bg"></div>
    <div class="nf-hero-vignette"></div>
    <div class="nf-hero-content">
      <span class="hx-pill ok" id="hub-live-pill">● HORIZON v6.0 ONLINE</span>
      <h1 class="nf-hero-title">VaultGrid <span style="color:var(--accent);">Horizon</span></h1>
      <p style="margin:0; color:var(--muted); font-size:14px; max-width:560px;">
        Unified Cloud OS bez reloadu stránek. Soubory, poznámky, úkoly, hudba, kino i vzdálená plocha na jednom místě.
      </p>
    </div>
    <div class="nf-hero-actions" style="display:flex; gap:9px; flex-wrap:wrap;">
      <button class="hx-btn hx-btn-lox" style="padding:10px 18px;" onclick="openApp('vfs')">▶ VFS Explorer 5.0</button>
      <button class="hx-btn hx-btn-pri" style="padding:10px 18px;" onclick="openFrameApp('/rtc-pc', 'P2P WebRTC Desktop')">⚡ P2P WebRTC</button>
      <button class="hx-btn" style="padding:10px 14px;" onclick="openApp('notes')">📝 Notes</button>
      <button class="hx-btn" style="padding:10px 14px;" onclick="openApp('kanban')">📋 Kanban</button>
    </div>
  </div>

  <div class="lx-hd">
    <div class="lx-title">🎛️ Loxone Telemetry Grid</div>
    <span class="hx-pill ok" id="sse-badge">● SSE STREAM</span>
  </div>
  <div class="lx-grid">
    <div class="lx-tile" onmousemove="hxSpot(event, this)">
      <div style="display:flex; justify-content:space-between; margin-bottom:10px;">
        <span style="font-size:11.5px; font-weight:700; color:var(--muted);">CPU ZATÍŽENÍ</span><span class="lx-led"></span>
      </div>
      <div style="display:flex; justify-content:space-between; align-items:center;">
        <div><div style="font-size:25px; font-weight:900;" class="mono" id="h-cpu">0%</div><div style="font-size:11px; color:var(--muted);" id="h-uptime">Uptime: --</div></div>
        <svg class="lx-gauge-svg" viewBox="0 0 60 60"><circle class="lx-gauge-track" cx="30" cy="30" r="23"/><circle class="lx-gauge-fill" id="g-cpu" cx="30" cy="30" r="23" stroke-dasharray="144.5" stroke-dashoffset="140"/></svg>
      </div>
    </div>
    <div class="lx-tile" onmousemove="hxSpot(event, this)">
      <div style="display:flex; justify-content:space-between; margin-bottom:10px;">
        <span style="font-size:11.5px; font-weight:700; color:var(--muted);">PAMĚŤ RAM</span><span class="lx-led cyan"></span>
      </div>
      <div style="display:flex; justify-content:space-between; align-items:center;">
        <div><div style="font-size:25px; font-weight:900;" class="mono" id="h-ram">0%</div><div style="font-size:11px; color:var(--muted);" class="mono" id="h-ram-sub">0/0 MB</div></div>
        <svg class="lx-gauge-svg" viewBox="0 0 60 60"><circle class="lx-gauge-track" cx="30" cy="30" r="23"/><circle class="lx-gauge-fill" id="g-ram" cx="30" cy="30" r="23" style="stroke:var(--accent);" stroke-dasharray="144.5" stroke-dashoffset="140"/></svg>
      </div>
    </div>
    <div class="lx-tile" onmousemove="hxSpot(event, this)" onclick="openApp('vfs')">
      <div style="display:flex; justify-content:space-between; margin-bottom:10px;">
        <span style="font-size:11.5px; font-weight:700; color:var(--muted);">VFS CLOUD</span><span class="lx-led"></span>
      </div>
      <div style="display:flex; justify-content:space-between; align-items:center;">
        <div><div style="font-size:23px; font-weight:900;" class="mono" id="h-storage">0 MB</div><div style="font-size:11px; color:var(--muted);" id="h-files">0 položek</div></div>
        <svg class="lx-gauge-svg" viewBox="0 0 60 60"><circle class="lx-gauge-track" cx="30" cy="30" r="23"/><circle class="lx-gauge-fill" id="g-vfs" cx="30" cy="30" r="23" stroke-dasharray="144.5" stroke-dashoffset="138"/></svg>
      </div>
    </div>
    <div class="lx-tile" onmousemove="hxSpot(event, this)" onclick="openApp('admin')">
      <div style="display:flex; justify-content:space-between; margin-bottom:10px;">
        <span style="font-size:11.5px; font-weight:700; color:var(--muted);">P2P & DB</span><span class="lx-led cyan"></span>
      </div>
      <div style="display:flex; justify-content:space-between; align-items:center;">
        <div><div style="font-size:25px; font-weight:900;" class="mono" id="h-peers">0</div><div style="font-size:11px; color:var(--muted);" id="h-net">↓0 ↑0 KB/s</div></div>
        <span class="hx-pill ac mono" id="h-dbms">-- ms</span>
      </div>
    </div>
  </div>

  <div class="lx-hd"><div class="lx-title">✨ Produktivita & Tvorba (Nativní Appky)</div></div>
  <div class="nf-row">
    <div class="nf-card" onclick="openApp('vfs')"><div class="nf-art blue"><span class="hx-pill ac">DUAL-PANE</span><div style="font-size:30px;">📁</div></div><div class="nf-body"><strong>VFS Explorer 5.0</strong><span style="font-size:12px;color:var(--muted);">2 panely vedle sebe, Spacebar Quick-Look, 4MB Delta.</span></div></div>
    <div class="nf-card" onclick="openApp('notes')"><div class="nf-art green"><span class="hx-pill ok">MARKDOWN</span><div style="font-size:30px;">📝</div></div><div class="nf-body"><strong>VaultNotes Pro</strong><span style="font-size:12px;color:var(--muted);">Živý Markdown editor s checklisty a exportem.</span></div></div>
    <div class="nf-card" onclick="openApp('kanban')"><div class="nf-art purple"><span class="hx-pill">DRAG & DROP</span><div style="font-size:30px;">📋</div></div><div class="nf-body"><strong>VaultKanban</strong><span style="font-size:12px;color:var(--muted);">Linear/Trello nástěnka úkolů s prioritami.</span></div></div>
    <div class="nf-card" onclick="openApp('calendar')"><div class="nf-art gold"><span class="hx-pill">PLÁNOVAČ</span><div style="font-size:30px;">📅</div></div><div class="nf-body"><strong>Smart Calendar</strong><span style="font-size:12px;color:var(--muted);">Měsíční přehled událostí a termínů.</span></div></div>
    <div class="nf-card" onclick="openApp('toolkit')"><div class="nf-art blue"><span class="hx-pill">8 V 1</span><div style="font-size:30px;">🧰</div></div><div class="nf-body"><strong>Dev & System Toolkit</strong><span style="font-size:12px;color:var(--muted);">JSON, SHA-256, Base64, Hesla, SPAYD QR.</span></div></div>
  </div>

  <div class="lx-hd"><div class="lx-title">🍿 Média, Remote & Infrastruktura</div></div>
  <div class="nf-row">
    <div class="nf-card" onclick="openApp('music')"><div class="nf-art green"><span class="hx-pill ok">VISUALIZER</span><div style="font-size:30px;">🎵</div></div><div class="nf-body"><strong>VaultBeats Player</strong><span style="font-size:12px;color:var(--muted);">Hudba na pozadí napříč OS + spektrum.</span></div></div>
    <div class="nf-card" onclick="openApp('cinema')"><div class="nf-art red"><span class="hx-pill">AMBILIGHT</span><div style="font-size:30px;">🎬</div></div><div class="nf-body"><strong>VaultFlix Cinema</strong><span style="font-size:12px;color:var(--muted);">Vestavěný přehrávač videí ze VFS.</span></div></div>
    <div class="nf-card" onclick="openApp('gallery')"><div class="nf-art purple"><span class="hx-pill">LIGHTBOX</span><div style="font-size:30px;">🖼️</div></div><div class="nf-body"><strong>Photo Gallery</strong><span style="font-size:12px;color:var(--muted);">Prohlížeč fotek s lupou a slideshow.</span></div></div>
    <div class="nf-card" onclick="openFrameApp('/rtc-pc', 'P2P WebRTC Desktop')"><div class="nf-art blue"><span class="hx-pill ac">60 FPS</span><div style="font-size:30px;">⚡</div></div><div class="nf-body"><strong>P2P WebRTC PC</strong><span style="font-size:12px;color:var(--muted);">Otevře se přímo uvnitř OS okna.</span></div></div>
    <div class="nf-card" onclick="openFrameApp('/pass', 'VaultPass Trezor')"><div class="nf-art green"><span class="hx-pill ok">AES-256</span><div style="font-size:30px;">🔐</div></div><div class="nf-body"><strong>VaultPass Trezor</strong><span style="font-size:12px;color:var(--muted);">Zero-Knowledge hesla & dědictví.</span></div></div>
    <div class="nf-card" onclick="openFrameApp('/shop', 'VaultCommerce 2.0')"><div class="nf-art gold"><span class="hx-pill ok">0% QR</span><div style="font-size:30px;">🏪</div></div><div class="nf-body"><strong>E-Shop 2.0</strong><span style="font-size:12px;color:var(--muted);">Prodej ze složky s bankovním QR.</span></div></div>
  </div>
</section>

<!-- ==================== 2. DUAL-PANE VFS EXPLORER 5.0 ==================== -->
<section class="hx-view" id="v-vfs">
  <div class="hx-card-hd">
    <div>
      <h2 style="margin:0; font-size:20px;">📁 VFS Explorer 5.0</h2>
      <div class="mono" id="vfs-crumb" style="font-size:12px; color:var(--accent);">/</div>
    </div>
    <div style="display:flex; gap:7px; flex-wrap:wrap; align-items:center;">
      <input class="hx-inp" id="vfs-q" placeholder="🔍 Hledat..." style="width:170px;" oninput="renderVfs()">
      <button class="hx-btn hx-btn-sm" onclick="toggleDualPane()" id="btn-dual">◫ Dual-Pane</button>
      <button class="hx-btn hx-btn-sm" onclick="vfsUp()" id="btn-vfs-up" style="display:none;">⬆️ Nahoru</button>
      <button class="hx-btn hx-btn-sm" onclick="vfsMkdirModal()">+ Složka</button>
      <button class="hx-btn hx-btn-sm" onclick="vfsNewFileModal()">+ Soubor</button>
      <label class="hx-btn hx-btn-sm hx-btn-lox" style="cursor:pointer;">⬆️ Nahrát<input type="file" multiple style="display:none;" onchange="vfsUpload(this.files)"></label>
    </div>
  </div>

  <div id="vfs-drop" class="hx-card" style="text-align:center; padding:12px; margin-bottom:12px; border-style:dashed; color:var(--muted); font-size:12.5px;">
    Přetáhni soubory sem (nad 20 MB automaticky přes 4MB Delta Engine) • Označ soubor a stiskni <span class="hx-kbd">Space</span> pro Quick-Look!
    <div id="vfs-prog" style="display:none; margin-top:8px;"><div class="hx-meter"><div class="hx-meter-bar" id="vfs-pbar"></div></div><span class="mono" id="vfs-ptxt" style="font-size:11px;"></span></div>
  </div>

  <div class="vfs-shell" id="vfs-shell">
    <div class="hx-card" id="vfs-tree-box" style="padding:12px;">
      <div style="font-size:10.5px; font-weight:800; color:var(--dim); text-transform:uppercase; margin-bottom:6px;">Složky</div>
      <div id="vfs-tree"></div>
    </div>
    <div id="vfs-grid-a"></div>
    <div class="hx-card" id="vfs-insp" style="padding:15px;">
      <div style="color:var(--dim); font-size:12.5px;">Vyber soubor pro detaily, hvězdičku ★ nebo Quick-Look.</div>
    </div>
  </div>
</section>

<!-- ==================== 3. VAULTNOTES PRO (MARKDOWN WIKI) ==================== -->
<section class="hx-view" id="v-notes">
  <div class="hx-card-hd">
    <h2 style="margin:0; font-size:20px;">📝 VaultNotes Pro (Markdown Wiki)</h2>
    <div style="display:flex; gap:7px;">
      <button class="hx-btn hx-btn-sm" onclick="newNote()">+ Nová poznámka</button>
      <button class="hx-btn hx-btn-sm" onclick="exportNoteMd()">⬇️ Export .MD</button>
      <button class="hx-btn hx-btn-sm hx-btn-lox" onclick="saveCurrentNote()">💾 Uložit</button>
      <button class="hx-btn hx-btn-sm hx-btn-bad" onclick="deleteCurrentNote()">Smazat</button>
    </div>
  </div>
  <div class="notes-shell">
    <div class="hx-card" style="padding:10px; overflow-y:auto;" id="notes-list"></div>
    <div style="display:flex; flex-direction:column; gap:8px;">
      <input class="hx-inp" id="note-title" placeholder="Název poznámky..." style="font-weight:700;">
      <textarea class="hx-txt mono" id="note-body" style="flex:1; resize:none; line-height:1.55;" placeholder="# Nadpis&#10;&#10;Napiš poznámku v **Markdownu**..." oninput="renderMdPreview()"></textarea>
    </div>
    <div class="md-preview" id="note-preview"></div>
  </div>
</section>

<!-- ==================== 4. VAULTKANBAN ==================== -->
<section class="hx-view" id="v-kanban">
  <div class="hx-card-hd">
    <h2 style="margin:0; font-size:20px;">📋 VaultKanban & Úkoly</h2>
    <button class="hx-btn hx-btn-lox" onclick="addKanbanModal()">+ Přidat úkol</button>
  </div>
  <div class="kb-board" id="kb-board"></div>
</section>

<!-- ==================== 5. SMART CALENDAR ==================== -->
<section class="hx-view" id="v-calendar">
  <div class="hx-card-hd">
    <h2 style="margin:0; font-size:20px;">📅 Smart Calendar — <span id="cal-month-lbl"></span></h2>
    <div style="display:flex; gap:6px;">
      <button class="hx-btn hx-btn-sm" onclick="shiftCal(-1)">← Předchozí</button>
      <button class="hx-btn hx-btn-sm" onclick="calNow()">Dnes</button>
      <button class="hx-btn hx-btn-sm" onclick="shiftCal(1)">Další →</button>
    </div>
  </div>
  <div class="hx-card">
    <div class="cal-grid" id="cal-heads"></div>
    <div class="cal-grid" id="cal-cells" style="margin-top:6px;"></div>
  </div>
</section>
"""

APPS_CORE_JS = r"""
let VFS_DIR = null, VFS_DUAL = false, VFS_SEL_ID = null, VFS_FAVS = [];
let NOTES = [], CUR_NOTE_ID = null;
let KANBAN = [];
let CAL_EVENTS = [], CAL_YEAR = new Date().getFullYear(), CAL_MONTH = new Date().getMonth();

function hxSpot(ev, el) {
  const r = el.getBoundingClientRect();
  el.style.setProperty('--mx', (ev.clientX - r.left) + 'px');
  el.style.setProperty('--my', (ev.clientY - r.top) + 'px');
}

function setSvgGauge(id, pct) {
  const el = document.getElementById(id);
  if (el) el.style.strokeDashoffset = (144.5 * (1 - Math.max(2, Math.min(100, pct)) / 100)).toFixed(1);
}

function fileIcon(it) {
  if (it.type === 'folder') return '📁';
  const n = (it.name || '').toLowerCase();
  if (/\.(mp4|mov|mkv|webm|avi)$/.test(n)) return '🎬';
  if (/\.(mp3|wav|flac|ogg|m4a)$/.test(n)) return '🎵';
  if (/\.(png|jpg|jpeg|gif|webp|svg)$/.test(n)) return '🖼️';
  if (/\.(html|css|js|py|json|md|txt)$/.test(n)) return '💻';
  if (/\.(pdf)$/.test(n)) return '📕';
  if (/\.(zip|7z|iso|rar)$/.test(n)) return '📦';
  return '📄';
}

function fileDlUrl(it) {
  if (it.is_delta) return '/api/delta/stream/' + encodeURIComponent(it.id);
  return '/api/files/raw/' + encodeURIComponent(it.id) + (it.share_token ? '?token=' + encodeURIComponent(it.share_token) : '');
}

function renderHub() {
  const files = (BOOT.files || []).filter(f => !f.trashed);
  const used = BOOT.storage_used_bytes || 0;
  const qMb = (BOOT.config && BOOT.config.quota_mb) || 2048;
  const pct = Math.min(100, Math.max(2, (used / (1024 * 1024) / qMb) * 100));
  document.getElementById('h-storage').textContent = fmtBytes(used);
  document.getElementById('h-files').textContent = files.length + ' položek';
  setSvgGauge('g-vfs', pct);
  document.getElementById('sb-quota').textContent = (used / (1024 * 1024)).toFixed(1) + ' MB';
  document.getElementById('sb-meter').style.width = pct + '%';
  document.getElementById('sb-trash-cnt').textContent = (BOOT.files || []).filter(f => f.trashed).length;
}

// ==================== DUAL-PANE VFS 5.0 ====================
function toggleDualPane() {
  VFS_DUAL = !VFS_DUAL;
  document.getElementById('vfs-shell').classList.toggle('dual', VFS_DUAL);
  document.getElementById('vfs-tree-box').style.display = VFS_DUAL ? 'none' : 'block';
  document.getElementById('btn-dual').classList.toggle('hx-btn-pri', VFS_DUAL);
  renderVfs();
}

function vfsOpenDir(id) { VFS_DIR = id; renderVfs(); }
function vfsUp() {
  const cur = (BOOT.files || []).find(f => f.id === VFS_DIR);
  vfsOpenDir(cur ? (cur.parent_id || null) : null);
}

function renderVfs() {
  const all = (BOOT.files || []).filter(f => !f.trashed);
  const q = (document.getElementById('vfs-q')?.value || '').trim().toLowerCase();
  const chain = [];
  let p = VFS_DIR ? all.find(f => f.id === VFS_DIR) : null;
  while (p) { chain.unshift(p); p = p.parent_id ? all.find(f => f.id === p.parent_id) : null; }
  document.getElementById('vfs-crumb').textContent = '/' + chain.map(c => c.name).join('/');
  document.getElementById('btn-vfs-up').style.display = VFS_DIR ? 'inline-flex' : 'none';

  const tree = document.getElementById('vfs-tree');
  if (tree) {
    tree.innerHTML = `<div class="note-item ${!VFS_DIR ? 'active' : ''}" onclick="vfsOpenDir(null)">🏠 Kořen (/)</div>` +
      all.filter(f => f.type === 'folder').map(f => `<div class="note-item ${VFS_DIR === f.id ? 'active' : ''}" onclick="vfsOpenDir('${esc(f.id)}')">📁 ${esc(f.name)}</div>`).join('');
  }

  let list = q ? all.filter(f => f.name.toLowerCase().includes(q)) : all.filter(f => (f.parent_id || null) === VFS_DIR);
  list.sort((a, b) => a.type === b.type ? a.name.localeCompare(b.name, 'cs') : (a.type === 'folder' ? -1 : 1));

  const grid = document.getElementById('vfs-grid-a');
  grid.innerHTML = list.length ? `<div class="vfs-grid">${list.map(it => {
    const isFav = VFS_FAVS.includes(it.id);
    return `<div class="vfs-card ${VFS_SEL_ID === it.id ? 'sel' : ''}" onclick="selectVfs('${esc(it.id)}')" ondblclick="dblVfs('${esc(it.id)}')">
      <div style="display:flex; justify-content:space-between;"><span style="font-size:26px;">${fileIcon(it)}</span><span onclick="event.stopPropagation(); toggleFav('${esc(it.id)}')" style="cursor:pointer;">${isFav ? '⭐' : '☆'}</span></div>
      <strong style="font-size:12.5px; word-break:break-word;">${esc(it.name)}</strong>
      <div style="font-size:11px; color:var(--dim);">${it.type === 'folder' ? 'Složka' : fmtBytes(it.size_bytes)}</div>
    </div>`;
  }).join('')}</div>` : '<div class="hx-card" style="text-align:center; color:var(--dim);">Prázdná složka.</div>';
}

function selectVfs(id) {
  VFS_SEL_ID = id;
  renderVfs();
  const it = (BOOT.files || []).find(f => f.id === id);
  const el = document.getElementById('vfs-insp');
  if (!it || !el) return;
  if (it.type === 'folder') {
    el.innerHTML = `<div style="font-size:32px;">📁</div><h3 style="margin:6px 0;">${esc(it.name)}</h3>
      <button class="hx-btn hx-btn-pri" style="width:100%; margin-bottom:6px;" onclick="vfsOpenDir('${esc(it.id)}')">Otevřít</button>
      <button class="hx-btn hx-btn-bad" style="width:100%;" onclick="vfsTrash('${esc(it.id)}')">Do koše</button>`;
    return;
  }
  const u = fileDlUrl(it);
  el.innerHTML = `<div style="font-size:30px;">${fileIcon(it)}</div><h3 style="margin:6px 0; word-break:break-word;">${esc(it.name)}</h3>
    <div class="mono" style="font-size:11px; color:var(--muted); margin-bottom:12px;">${fmtBytes(it.size_bytes)} • ${esc(it.acl)}</div>
    <div style="display:flex; flex-direction:column; gap:6px;">
      <button class="hx-btn hx-btn-lox" onclick="openQuickLook('${esc(it.id)}')">👁️ Quick-Look (Space)</button>
      <a class="hx-btn hx-btn-pri" href="${u}" target="_blank">⬇️ Stáhnout</a>
      <button class="hx-btn" onclick="navigator.clipboard.writeText(location.origin + '${u}'); toast('Odkaz zkopírován!');">🔗 Kopírovat odkaz</button>
      <button class="hx-btn hx-btn-bad" onclick="vfsTrash('${esc(it.id)}')">🗑️ Do koše</button>
    </div>`;
}

function dblVfs(id) {
  const it = (BOOT.files || []).find(f => f.id === id);
  if (!it) return;
  if (it.type === 'folder') vfsOpenDir(it.id);
  else openQuickLook(id);
}

function openQuickLook(id) {
  const it = (BOOT.files || []).find(f => f.id === id);
  if (!it || it.type !== 'file') return;
  const u = fileDlUrl(it), n = it.name.toLowerCase();
  let body = `<p style="color:var(--muted);">Náhled není pro tento typ k dispozici.</p><a class="hx-btn hx-btn-pri" href="${u}" target="_blank">Stáhnout soubor</a>`;
  if (/\.(png|jpg|jpeg|gif|webp|svg)$/.test(n)) body = `<img src="${u}" style="max-width:100%; max-height:70vh; display:block; margin:auto; border-radius:12px;">`;
  else if (/\.(mp4|webm|mov|mkv)$/.test(n)) body = `<video src="${u}" controls autoplay style="width:100%; max-height:70vh; border-radius:12px; background:#000;"></video>`;
  else if (/\.(mp3|wav|ogg|m4a)$/.test(n)) body = `<audio src="${u}" controls autoplay style="width:100%;"></audio>`;
  else if (/\.(pdf)$/.test(n)) body = `<iframe src="${u}" style="width:100%; height:70vh; border:none; border-radius:10px; background:#fff;"></iframe>`;
  openModal(`<div class="hx-card-hd"><strong>${fileIcon(it)} ${esc(it.name)}</strong><button class="hx-btn hx-btn-sm" onclick="closeModal()">✕ Zavřít</button></div>${body}`, true);
}

async function toggleFav(id) {
  const d = await (await fetch('/api/v6/favorites/toggle', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ id }) })).json();
  VFS_FAVS = d.items || [];
  renderVfs();
}

function vfsMkdirModal() {
  openModal(`<h3>Nová složka</h3><input class="hx-inp" id="nm-fld" placeholder="Název..." style="margin-bottom:12px;"><button class="hx-btn hx-btn-lox" style="width:100%;" onclick="vfsMkdirDo()">Vytvořit</button>`);
}
async function vfsMkdirDo() {
  const name = document.getElementById('nm-fld').value.trim(); if (!name) return;
  await fetch('/api/ultra/files/mkdir', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ name, parent_id: VFS_DIR }) });
  closeModal(); toast('Složka vytvořena'); refreshBootstrap();
}
function vfsNewFileModal() {
  openModal(`<h3>Nový soubor</h3><input class="hx-inp" id="nm-fl" placeholder="index.html nebo poznamka.md" style="margin-bottom:12px;"><button class="hx-btn hx-btn-lox" style="width:100%;" onclick="vfsNewFileDo()">Vytvořit</button>`);
}
async function vfsNewFileDo() {
  const name = document.getElementById('nm-fl').value.trim(); if (!name) return;
  await fetch('/api/ultra/files/create', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ name, parent_id: VFS_DIR, content: '' }) });
  closeModal(); toast('Soubor vytvořen'); refreshBootstrap();
}
async function vfsTrash(id) {
  await fetch('/api/ultra/files/trash', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ ids: [id], trashed: true }) });
  toast('Přesunuto do koše'); refreshBootstrap();
}

async function vfsUpload(files) {
  if (!files || !files.length) return;
  const p = document.getElementById('vfs-prog'), pb = document.getElementById('vfs-pbar'), pt = document.getElementById('vfs-ptxt');
  p.style.display = 'block';
  for (const f of Array.from(files)) {
    pt.textContent = 'Nahrávám ' + f.name; pb.style.width = '40%';
    if (f.size > 20 * 1024 * 1024) {
      const CS = 4 * 1024 * 1024, tot = Math.max(1, Math.ceil(f.size / CS)), hs = [];
      for (let i = 0; i < tot; i++) {
        const dg = await crypto.subtle.digest('SHA-256', await f.slice(i * CS, Math.min(f.size, (i + 1) * CS)).arrayBuffer());
        hs.push(Array.from(new Uint8Array(dg)).map(b => b.toString(16).padStart(2, '0')).join(''));
      }
      const plan = await (await fetch('/api/delta/plan', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ hashes: hs }) })).json();
      const miss = new Set(plan.missing || []), sent = new Set();
      for (let i = 0; i < tot; i++) {
        if (miss.has(hs[i]) && !sent.has(hs[i])) {
          await fetch('/api/delta/chunk/' + hs[i], { method: 'PUT', body: f.slice(i * CS, Math.min(f.size, (i + 1) * CS)) });
          sent.add(hs[i]);
        }
        pb.style.width = Math.round(((i + 1) / tot) * 100) + '%';
      }
      await fetch('/api/delta/commit', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ name: f.name, mime: f.type, size_bytes: f.size, chunk_size: CS, chunks: hs, parent_id: VFS_DIR }) });
    } else {
      const fd = new FormData(); fd.append('file', f); if (VFS_DIR) fd.append('parent_id', VFS_DIR);
      await fetch('/api/files/upload', { method: 'POST', body: fd });
      pb.style.width = '100%';
    }
  }
  setTimeout(() => p.style.display = 'none', 1000);
  toast('Nahráno!'); refreshBootstrap();
}

const vDrop = document.getElementById('vfs-drop');
if (vDrop) {
  vDrop.addEventListener('dragover', e => { e.preventDefault(); vDrop.style.borderColor = 'var(--loxone)'; });
  vDrop.addEventListener('dragleave', () => vDrop.style.borderColor = '');
  vDrop.addEventListener('drop', e => { e.preventDefault(); vDrop.style.borderColor = ''; vfsUpload(e.dataTransfer.files); });
}

// ==================== VAULTNOTES PRO ====================
function mdToHtml(md) {
  let h = esc(md || '');
  h = h.replace(/^### (.*)$/gm, '<h3>$1</h3>').replace(/^## (.*)$/gm, '<h2>$1</h2>').replace(/^# (.*)$/gm, '<h1>$1</h1>');
  h = h.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>').replace(/\*(.+?)\*/g, '<em>$1</em>').replace(/`(.+?)`/g, '<code>$1</code>');
  h = h.replace(/^- \[x\] (.*)$/gm, '<div>✅ <span style="text-decoration:line-through;color:var(--dim);">$1</span></div>');
  h = h.replace(/^- \[ \] (.*)$/gm, '<div>⬜ $1</div>').replace(/^- (.*)$/gm, '<div>• $1</div>');
  return h.replace(/\n/g, '<br>');
}

async function loadNotes() {
  const d = await (await fetch('/api/v6/notes')).json();
  NOTES = d.notes || [];
  if (!CUR_NOTE_ID && NOTES.length) CUR_NOTE_ID = NOTES[0].id;
  renderNotes();
}

function renderNotes() {
  document.getElementById('notes-list').innerHTML = NOTES.map(n =>
    `<div class="note-item ${n.id === CUR_NOTE_ID ? 'active' : ''}" onclick="pickNote('${esc(n.id)}')"><strong>${esc(n.title)}</strong><div style="font-size:10.5px;color:var(--dim);">${esc((n.updated_at||'').slice(0,10))}</div></div>`
  ).join('') || '<div style="color:var(--dim);font-size:12px;">Žádné poznámky.</div>';
  const cur = NOTES.find(n => n.id === CUR_NOTE_ID);
  document.getElementById('note-title').value = cur ? cur.title : '';
  document.getElementById('note-body').value = cur ? cur.content : '';
  renderMdPreview();
}
function pickNote(id) { CUR_NOTE_ID = id; renderNotes(); }
function renderMdPreview() { document.getElementById('note-preview').innerHTML = mdToHtml(document.getElementById('note-body').value); }
function newNote() { CUR_NOTE_ID = ''; document.getElementById('note-title').value = ''; document.getElementById('note-body').value = '# Nová poznámka\n\n'; renderMdPreview(); }
async function saveCurrentNote() {
  const r = await fetch('/api/v6/notes', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({ id: CUR_NOTE_ID, title: document.getElementById('note-title').value || 'Poznámka', content: document.getElementById('note-body').value })
  });
  const d = await r.json();
  if (d.note) CUR_NOTE_ID = d.note.id;
  toast('Poznámka uložena'); loadNotes();
}
async function deleteCurrentNote() {
  if (!CUR_NOTE_ID || !confirm('Smazat poznámku?')) return;
  await fetch('/api/v6/notes/' + encodeURIComponent(CUR_NOTE_ID), { method: 'DELETE' });
  CUR_NOTE_ID = null; loadNotes();
}
function exportNoteMd() {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([document.getElementById('note-body').value], { type: 'text/markdown' }));
  a.download = (document.getElementById('note-title').value || 'poznamka') + '.md';
  a.click();
}

// ==================== VAULTKANBAN ====================
async function loadKanban() {
  const d = await (await fetch('/api/v6/kanban')).json();
  KANBAN = d.tasks || [];
  renderKanban();
}
function renderKanban() {
  const cols = [
    { id: 'backlog', name: '📥 Backlog' },
    { id: 'todo', name: '📝 K udělení' },
    { id: 'doing', name: '⚡ V práci' },
    { id: 'done', name: '✅ Hotovo' }
  ];
  document.getElementById('kb-board').innerHTML = cols.map(c => {
    const items = KANBAN.filter(t => t.col === c.id);
    return `<div class="kb-col" ondragover="event.preventDefault(); this.classList.add('drag-over')" ondragleave="this.classList.remove('drag-over')" ondrop="dropTask(event, '${c.id}', this)">
      <div style="display:flex; justify-content:space-between; font-weight:800; font-size:13px; margin-bottom:4px;"><span>${c.name}</span><span class="hx-pill">${items.length}</span></div>
      ${items.map(t => `<div class="kb-card" draggable="true" ondragstart="event.dataTransfer.setData('text/plain', '${esc(t.id)}')">
        <div style="display:flex; justify-content:space-between; margin-bottom:5px;"><span class="hx-pill ${t.priority==='high'?'bad':(t.priority==='low'?'ok':'warn')}">${esc(t.tag)}</span><span onclick="delTask('${esc(t.id)}')" style="cursor:pointer;color:var(--dim);">✕</span></div>
        <strong style="font-size:13px;">${esc(t.title)}</strong>
      </div>`).join('')}
    </div>`;
  }).join('');
}
async function dropTask(ev, col, el) {
  ev.preventDefault(); el.classList.remove('drag-over');
  const tid = ev.dataTransfer.getData('text/plain');
  await fetch('/api/v6/kanban', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ id: tid, col }) });
  loadKanban();
}
function addKanbanModal() {
  openModal(`<h3>Nový úkol</h3><input class="hx-inp" id="kb-t" placeholder="Název úkolu..." style="margin-bottom:8px;">
    <input class="hx-inp" id="kb-tag" value="Task" style="margin-bottom:8px;">
    <select class="hx-sel" id="kb-pr" style="margin-bottom:12px;"><option value="high">Vysoká priorita</option><option value="med" selected>Střední</option><option value="low">Nízká</option></select>
    <button class="hx-btn hx-btn-lox" style="width:100%;" onclick="createTask()">Přidat</button>`);
}
async function createTask() {
  await fetch('/api/v6/kanban', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ title: document.getElementById('kb-t').value, tag: document.getElementById('kb-tag').value, priority: document.getElementById('kb-pr').value, col: 'todo' }) });
  closeModal(); loadKanban();
}
async function delTask(id) { await fetch('/api/v6/kanban/' + encodeURIComponent(id), { method: 'DELETE' }); loadKanban(); }

// ==================== SMART CALENDAR ====================
async function loadCalendar() {
  const d = await (await fetch('/api/v6/calendar')).json();
  CAL_EVENTS = d.events || [];
  renderCalendar();
}
function shiftCal(dm) { CAL_MONTH += dm; if (CAL_MONTH < 0) { CAL_MONTH = 11; CAL_YEAR--; } if (CAL_MONTH > 11) { CAL_MONTH = 0; CAL_YEAR++; } renderCalendar(); }
function calNow() { const n = new Date(); CAL_YEAR = n.getFullYear(); CAL_MONTH = n.getMonth(); renderCalendar(); }
function renderCalendar() {
  const months = ['Leden','Únor','Březen','Duben','Květen','Červen','Červenec','Srpen','Září','Říjen','Listopad','Prosinec'];
  document.getElementById('cal-month-lbl').textContent = `${months[CAL_MONTH]} ${CAL_YEAR}`;
  document.getElementById('cal-heads').innerHTML = ['Po','Út','St','Čt','Pá','So','Ne'].map(x => `<div class="cal-head">${x}</div>`).join('');
  const first = (new Date(CAL_YEAR, CAL_MONTH, 1).getDay() + 6) % 7;
  const days = new Date(CAL_YEAR, CAL_MONTH + 1, 0).getDate();
  const todayStr = new Date().toISOString().slice(0, 10);
  let html = '<div></div>'.repeat(first);
  for (let d = 1; d <= days; d++) {
    const ds = `${CAL_YEAR}-${String(CAL_MONTH+1).padStart(2,'0')}-${String(d).padStart(2,'0')}`;
    const evs = CAL_EVENTS.filter(e => e.date === ds);
    html += `<div class="cal-cell ${ds===todayStr?'today':''}" onclick="addCalModal('${ds}')">
      <strong style="font-size:12px;">${d}</strong>
      ${evs.map(e => `<div class="cal-ev">${esc(e.title)}</div>`).join('')}
    </div>`;
  }
  document.getElementById('cal-cells').innerHTML = html;
}
function addCalModal(ds) {
  const evs = CAL_EVENTS.filter(e => e.date === ds);
  openModal(`<h3>📅 ${ds}</h3>
    ${evs.map(e => `<div style="display:flex;justify-content:space-between;margin-bottom:6px;"><span>${esc(e.title)}</span><button class="hx-btn hx-btn-sm hx-btn-bad" onclick="delCalEv('${esc(e.id)}')">✕</button></div>`).join('')}
    <input class="hx-inp" id="ce-t" placeholder="Nová událost..." style="margin:10px 0;">
    <button class="hx-btn hx-btn-lox" style="width:100%;" onclick="saveCalEv('${ds}')">Přidat událost</button>`);
}
async function saveCalEv(ds) {
  const title = document.getElementById('ce-t').value.trim(); if (!title) return;
  await fetch('/api/v6/calendar', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ date: ds, title }) });
  closeModal(); loadCalendar();
}
async function delCalEv(id) { await fetch('/api/v6/calendar/' + encodeURIComponent(id), { method: 'DELETE' }); closeModal(); loadCalendar(); }
"""


def register_os_v6_apps_core(app, ctx: Dict[str, Any]) -> None:
    return None
