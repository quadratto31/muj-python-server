from typing import Dict, Any

APPS_CORE_HTML = r"""
<!-- ==================== 1. VAULTHUB COMMAND & LIVE TELEMETRIE ==================== -->
<section class="hx-view active" id="v-hub">
  <div class="nf-hero">
    <div class="nf-hero-bg"></div>
    <div class="nf-hero-vignette"></div>
    <div class="nf-hero-content">
      <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
        <span class="hx-pill ok" id="hub-live-pill">● VAULTGRID OS ONLINE</span>
        <span class="hx-pill ac mono" id="hub-node-badge">NODE: master</span>
      </div>
      <h1 class="nf-hero-title">VaultHub <span style="color:var(--accent);">Command</span></h1>
      <p style="margin:0; color:var(--muted); font-size:14px; max-width:580px; line-height:1.55;">
        Jednotné řídicí centrum tvého soukromého cloudu. Živá telemetrie, VFS úložiště, VaultDrop portály, média i P2P vzdálená správa.
      </p>
      <div style="display:flex; gap:14px; flex-wrap:wrap; margin-top:14px; font-size:12px; color:var(--muted);">
        <span>Služeb v Suite: <strong style="color:var(--text);" id="hub-apps-cnt">50</strong></span>
        <span>•</span>
        <span>Uživatelé uzlu: <strong style="color:var(--text);" id="hub-users-cnt">1</strong></span>
        <span>•</span>
        <span>Oblíbené soubory: <strong style="color:var(--text);" id="hub-favs-cnt">0</strong></span>
      </div>
    </div>
    <div class="nf-hero-actions" style="display:flex; gap:9px; flex-wrap:wrap;">
      <button class="hx-btn hx-btn-lox" style="padding:10px 18px;" onclick="openApp('vfs')">Otevřít VaultDrive</button>
      <button class="hx-btn hx-btn-pri" style="padding:10px 18px;" onclick="openFrameApp('/rtc-pc', 'VaultRemote P2P Desktop')">VaultRemote P2P</button>
      <a class="hx-btn" style="padding:10px 14px; border-color:rgba(229,160,13,0.45); color:#FBBF24;" href="/media">VaultMedia Kino</a>
      <button class="hx-btn" style="padding:10px 14px;" onclick="openApp('allapps')">Všechny služby (50)</button>
      <button class="hx-btn" style="padding:10px 14px;" onclick="openApp('toolkit')">Ops & NetLab</button>
    </div>
  </div>

  <div class="lx-hd">
    <div class="lx-title">
      <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="var(--accent)" stroke-width="2.2"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>
      VaultGrid Telemetry Grid
    </div>
    <span class="hx-pill ok" id="sse-badge">● SSE LIVE STREAM</span>
  </div>
  <div class="lx-grid">
    <div class="lx-tile" onmousemove="hxSpot(event, this)" onclick="openApp('terminal')">
      <div style="display:flex; justify-content:space-between; margin-bottom:10px;">
        <span style="font-size:11.5px; font-weight:800; color:var(--muted); letter-spacing:0.04em;">CPU ZATÍŽENÍ</span><span class="lx-led"></span>
      </div>
      <div style="display:flex; justify-content:space-between; align-items:center;">
        <div><div style="font-size:26px; font-weight:900;" class="mono" id="h-cpu">0%</div><div style="font-size:11px; color:var(--muted);" id="h-uptime">Uptime: --</div></div>
        <svg class="lx-gauge-svg" viewBox="0 0 60 60"><circle class="lx-gauge-track" cx="30" cy="30" r="23"/><circle class="lx-gauge-fill" id="g-cpu" cx="30" cy="30" r="23" stroke-dasharray="144.5" stroke-dashoffset="140"/></svg>
      </div>
    </div>
    <div class="lx-tile" onmousemove="hxSpot(event, this)" onclick="openApp('terminal')">
      <div style="display:flex; justify-content:space-between; margin-bottom:10px;">
        <span style="font-size:11.5px; font-weight:800; color:var(--muted); letter-spacing:0.04em;">PAMĚŤ RAM</span><span class="lx-led cyan"></span>
      </div>
      <div style="display:flex; justify-content:space-between; align-items:center;">
        <div><div style="font-size:26px; font-weight:900;" class="mono" id="h-ram">0%</div><div style="font-size:11px; color:var(--muted);" class="mono" id="h-ram-sub">0/0 MB</div></div>
        <svg class="lx-gauge-svg" viewBox="0 0 60 60"><circle class="lx-gauge-track" cx="30" cy="30" r="23"/><circle class="lx-gauge-fill" id="g-ram" cx="30" cy="30" r="23" style="stroke:var(--accent);" stroke-dasharray="144.5" stroke-dashoffset="140"/></svg>
      </div>
    </div>
    <div class="lx-tile" onmousemove="hxSpot(event, this)" onclick="openApp('vfs')">
      <div style="display:flex; justify-content:space-between; margin-bottom:10px;">
        <span style="font-size:11.5px; font-weight:800; color:var(--muted); letter-spacing:0.04em;">VAULTDRIVE VFS</span><span class="lx-led"></span>
      </div>
      <div style="display:flex; justify-content:space-between; align-items:center;">
        <div><div style="font-size:23px; font-weight:900;" class="mono" id="h-storage">0 MB</div><div style="font-size:11px; color:var(--muted);" id="h-files">0 položek</div></div>
        <svg class="lx-gauge-svg" viewBox="0 0 60 60"><circle class="lx-gauge-track" cx="30" cy="30" r="23"/><circle class="lx-gauge-fill" id="g-vfs" cx="30" cy="30" r="23" stroke-dasharray="144.5" stroke-dashoffset="138"/></svg>
      </div>
    </div>
    <div class="lx-tile" onmousemove="hxSpot(event, this)" onclick="openApp('admin')">
      <div style="display:flex; justify-content:space-between; margin-bottom:10px;">
        <span style="font-size:11.5px; font-weight:800; color:var(--muted); letter-spacing:0.04em;">P2P PEERS & SQLITE</span><span class="lx-led cyan"></span>
      </div>
      <div style="display:flex; justify-content:space-between; align-items:center;">
        <div><div style="font-size:26px; font-weight:900;" class="mono" id="h-peers">0</div><div style="font-size:11px; color:var(--muted);" class="mono" id="h-net">↓0 ↑0 KB/s</div></div>
        <span class="hx-pill ac mono" id="h-dbms">-- ms</span>
      </div>
    </div>
  </div>

  <!-- ŽIVÝ SPARKLINE GRAF HISTORIE CPU & RAM -->
  <div class="hx-card" style="padding:14px 18px; margin-bottom:22px;">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px; flex-wrap:wrap; gap:8px;">
      <strong style="font-size:13px;">Průběh zátěže serveru (živý stream)</strong>
      <div style="display:flex; gap:12px; font-size:11.5px;">
        <span style="color:#22C55E; font-weight:700;">● CPU %</span>
        <span style="color:#38BDF8; font-weight:700;">● RAM %</span>
      </div>
    </div>
    <svg id="hub-spark-svg" viewBox="0 0 600 90" preserveAspectRatio="none" style="width:100%; height:82px; display:block; background:var(--bg-input); border:1px solid var(--border); border-radius:12px;">
      <polyline id="spark-ram" fill="none" stroke="#38BDF8" stroke-width="2.2" stroke-linejoin="round" points="0,85 600,85"/>
      <polyline id="spark-cpu" fill="none" stroke="#22C55E" stroke-width="2.2" stroke-linejoin="round" points="0,85 600,85"/>
    </svg>
  </div>

  <!-- DYNAMICKÉ BRAND KARTY & POSLEDNÍ SOUBORY -->
  <div id="hub-dynamic-rows"></div>
</section>

<!-- ==================== 2. VAULTDRIVE VFS EXPLORER 5.0 ==================== -->
<section class="hx-view" id="v-vfs">
  <div class="hx-card-hd">
    <div>
      <div style="display:flex; align-items:center; gap:8px;">
        <h2 style="margin:0; font-size:20px; font-weight:900;">VaultDrive VFS 5.0</h2>
        <span class="hx-pill ac">4MB DELTA READY</span>
      </div>
      <div class="mono" id="vfs-crumb" style="font-size:12px; color:var(--accent); margin-top:2px;">/</div>
    </div>
    <div style="display:flex; gap:7px; flex-wrap:wrap; align-items:center;">
      <input class="hx-inp" id="vfs-q" placeholder="Hledat soubory..." style="width:165px;" oninput="renderVfs()">
      <select class="hx-sel" id="vfs-sort" style="width:auto; padding:6px 10px; font-size:12px;" onchange="renderVfs()">
        <option value="name">Řadit: Název</option>
        <option value="size">Řadit: Velikost</option>
        <option value="date">Řadit: Nejnovější</option>
      </select>
      <button class="hx-btn hx-btn-sm" onclick="vfsDownloadZip()">Stáhnout ZIP</button>
      <button class="hx-btn hx-btn-sm" onclick="toggleVfsViewMode()" id="btn-vfs-view">Tabulka</button>
      <button class="hx-btn hx-btn-sm" onclick="toggleDualPane()" id="btn-dual">Dual-Pane</button>
      <button class="hx-btn hx-btn-sm" onclick="vfsUp()" id="btn-vfs-up" style="display:none;">Nahoru</button>
      <button class="hx-btn hx-btn-sm" onclick="vfsMkdirModal()">+ Složka</button>
      <button class="hx-btn hx-btn-sm" onclick="vfsNewFileModal()">+ Soubor</button>
      <label class="hx-btn hx-btn-sm hx-btn-lox" style="cursor:pointer;">Nahrát<input type="file" multiple style="display:none;" onchange="vfsUpload(this.files)"></label>
    </div>
  </div>

  <!-- RYCHLÉ FILTRY VFS -->
  <div style="display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap; margin-bottom:12px;">
    <div style="display:flex; gap:6px; flex-wrap:wrap;">
      <button class="vg-cat-pill active" id="vfs-f-all" onclick="setVfsFilter('all')">Všechny soubory</button>
      <button class="vg-cat-pill" id="vfs-f-fav" onclick="setVfsFilter('fav')">Oblíbené</button>
      <button class="vg-cat-pill" id="vfs-f-trash" onclick="setVfsFilter('trash')">Koš (<span id="vfs-trash-badge">0</span>)</button>
    </div>
    <button class="hx-btn hx-btn-sm hx-btn-bad" id="btn-empty-trash" style="display:none;" onclick="vfsEmptyTrash()">Vysypat koš natrvalo</button>
  </div>

  <div id="vfs-drop" class="hx-card" style="text-align:center; padding:12px; margin-bottom:12px; border-style:dashed; color:var(--muted); font-size:12.5px;">
    Přetáhni soubory sem (nad 20 MB automaticky přes 4MB Delta Engine) • Označ soubor a stiskni <span class="hx-kbd">Space</span> pro Quick-Look
    <div id="vfs-prog" style="display:none; margin-top:8px;"><div class="hx-meter"><div class="hx-meter-bar" id="vfs-pbar"></div></div><span class="mono" id="vfs-ptxt" style="font-size:11px;"></span></div>
  </div>

  <div class="vfs-shell" id="vfs-shell">
    <div class="hx-card" id="vfs-tree-box" style="padding:12px;">
      <div style="font-size:10.5px; font-weight:800; color:var(--dim); text-transform:uppercase; margin-bottom:8px;">Struktura složek</div>
      <div id="vfs-tree"></div>
    </div>
    <div id="vfs-grid-a"></div>
    <div id="vfs-grid-b" style="display:none;"></div>
    <div class="hx-card" id="vfs-insp" style="padding:16px;">
      <div style="color:var(--dim); font-size:12.5px;">Vyber soubor nebo složku pro správu, přejmenování, přesun nebo chytré sdílení s heslem.</div>
    </div>
  </div>
</section>

<!-- ==================== 3. VAULTNOTES WIKI ==================== -->
<section class="hx-view" id="v-notes">
  <div class="hx-card-hd">
    <div>
      <h2 style="margin:0; font-size:20px; font-weight:900;">VaultNotes Wiki</h2>
      <div style="font-size:12px; color:var(--muted);" id="note-stats">0 slov • 0 znaků</div>
    </div>
    <div style="display:flex; gap:7px; flex-wrap:wrap;">
      <button class="hx-btn hx-btn-sm" onclick="mdWrap('## ', '')">H2</button>
      <button class="hx-btn hx-btn-sm" onclick="mdWrap('**', '**')">Tučně</button>
      <button class="hx-btn hx-btn-sm" onclick="mdWrap('- [ ] ', '')">Úkol</button>
      <button class="hx-btn hx-btn-sm" onclick="mdWrap('`', '`')">Kód</button>
      <button class="hx-btn hx-btn-sm hx-btn-pri" onclick="syncNoteTasksToBoard()">Úkoly → VaultBoard</button>
      <button class="hx-btn hx-btn-sm" onclick="newNote()">+ Nová</button>
      <button class="hx-btn hx-btn-sm" onclick="exportNoteMd()">Export .MD</button>
      <button class="hx-btn hx-btn-sm hx-btn-lox" onclick="saveCurrentNote()">Uložit</button>
      <button class="hx-btn hx-btn-sm hx-btn-bad" onclick="deleteCurrentNote()">Smazat</button>
    </div>
  </div>
  <div class="notes-shell">
    <div class="hx-card" style="padding:10px; overflow-y:auto; display:flex; flex-direction:column; gap:8px;">
      <input class="hx-inp" id="notes-q" placeholder="Filtrovat poznámky..." style="padding:7px 10px; font-size:12px;" oninput="renderNotes()">
      <div id="notes-list"></div>
    </div>
    <div style="display:flex; flex-direction:column; gap:8px;">
      <input class="hx-inp" id="note-title" placeholder="Název poznámky..." style="font-weight:700;">
      <textarea class="hx-txt mono" id="note-body" style="flex:1; resize:none; line-height:1.6;" placeholder="# Nadpis&#10;&#10;Napiš poznámku v **Markdownu**..." oninput="renderMdPreview()"></textarea>
    </div>
    <div class="md-preview" id="note-preview"></div>
  </div>
</section>

<!-- ==================== 4. VAULTBOARD (ÚKOLY & SPRINTY) ==================== -->
<section class="hx-view" id="v-kanban">
  <div class="hx-card-hd">
    <div>
      <h2 style="margin:0; font-size:20px; font-weight:900;">VaultBoard Projekty</h2>
      <div style="font-size:12px; color:var(--muted);" id="kb-summary">0 úkolů celkem</div>
    </div>
    <div style="display:flex; gap:8px; align-items:center; flex-wrap:wrap;">
      <input class="hx-inp" id="kb-q" placeholder="Filtrovat úkoly..." style="width:180px;" oninput="renderKanban()">
      <select class="hx-sel" id="kb-f-prio" style="width:auto; padding:7px 10px; font-size:12px;" onchange="renderKanban()">
        <option value="all">Všechny priority</option>
        <option value="high">Jen vysoká</option>
        <option value="med">Jen střední</option>
        <option value="low">Jen nízká</option>
      </select>
      <button class="hx-btn hx-btn-lox" onclick="addKanbanModal()">+ Přidat úkol</button>
    </div>
  </div>
  <div class="hx-meter" style="margin-bottom:14px;"><div class="hx-meter-bar" id="kb-prog" style="width:0%;"></div></div>
  <div class="kb-board" id="kb-board"></div>
</section>

<!-- ==================== 5. VAULTCAL PLÁNOVAČ ==================== -->
<section class="hx-view" id="v-calendar">
  <div class="hx-card-hd">
    <div>
      <h2 style="margin:0; font-size:20px; font-weight:900;">VaultCal — <span id="cal-month-lbl"></span></h2>
      <div style="font-size:12px; color:var(--muted);" id="cal-ev-cnt">0 událostí tento měsíc</div>
    </div>
    <div style="display:flex; gap:6px;">
      <button class="hx-btn hx-btn-sm" onclick="shiftCal(-1)">← Předchozí</button>
      <button class="hx-btn hx-btn-sm" onclick="calNow()">Dnes</button>
      <button class="hx-btn hx-btn-sm" onclick="shiftCal(1)">Další →</button>
    </div>
  </div>
  <div class="hx-grid-2">
    <div class="hx-card">
      <div class="cal-grid" id="cal-heads"></div>
      <div class="cal-grid" id="cal-cells" style="margin-top:6px;"></div>
    </div>
    <div class="hx-card">
      <div class="hx-card-hd"><strong style="font-size:14px;">Události tohoto měsíce</strong></div>
      <div id="cal-upcoming" style="display:flex; flex-direction:column; gap:7px;"></div>
    </div>
  </div>
</section>
"""

APPS_CORE_JS = r"""
let VFS_DIR = null, VFS_DIR_B = null, VFS_DUAL = false, VFS_VIEW = 'grid', VFS_FILTER = 'all', VFS_SEL_ID = null;
let VFS_FAVS = Array.isArray(BOOT.v6_favorites) ? [...BOOT.v6_favorites] : [];
let NOTES = [], CUR_NOTE_ID = null;
let KANBAN = [];
let CAL_EVENTS = [], CAL_YEAR = new Date().getFullYear(), CAL_MONTH = new Date().getMonth();
let SPARK_CPU = [], SPARK_RAM = [];

function hxSpot(ev, el) {
  if (!el) return;
  const r = el.getBoundingClientRect();
  el.style.setProperty('--mx', (ev.clientX - r.left) + 'px');
  el.style.setProperty('--my', (ev.clientY - r.top) + 'px');
}

function setSvgGauge(id, pct) {
  const el = document.getElementById(id);
  if (el) el.style.strokeDashoffset = (144.5 * (1 - Math.max(2, Math.min(100, pct)) / 100)).toFixed(1);
}

// Živý SVG Sparkline graf bez nutnosti měnit shell
(function initSparkObserver() {
  const drawPts = (arr) => {
    if (!arr.length) return '0,85 600,85';
    const maxN = 40;
    const step = 600 / Math.max(1, maxN - 1);
    const offset = Math.max(0, maxN - arr.length);
    return arr.map((v, i) => {
      const x = Math.round((offset + i) * step);
      const y = Math.round(84 - (Math.max(0, Math.min(100, v)) / 100) * 76);
      return `${x},${y}`;
    }).join(' ');
  };
  const pushSample = () => {
    const c = parseFloat((document.getElementById('h-cpu')?.textContent || '0').replace('%', '')) || 0;
    const r = parseFloat((document.getElementById('h-ram')?.textContent || '0').replace('%', '')) || 0;
    SPARK_CPU.push(c); if (SPARK_CPU.length > 40) SPARK_CPU.shift();
    SPARK_RAM.push(r); if (SPARK_RAM.length > 40) SPARK_RAM.shift();
    const pC = document.getElementById('spark-cpu'), pR = document.getElementById('spark-ram');
    if (pC) pC.setAttribute('points', drawPts(SPARK_CPU));
    if (pR) pR.setAttribute('points', drawPts(SPARK_RAM));
  };
  const target = document.getElementById('h-cpu');
  if (target && window.MutationObserver) {
    new MutationObserver(pushSample).observe(target, { childList: true, characterData: true, subtree: true });
  }
})();

function fileIcoKey(it) {
  if (it.type === 'folder') return 'drive';
  const n = (it.name || '').toLowerCase();
  if (/\.(mp4|mov|mkv|webm|avi)$/.test(n)) return 'film';
  if (/\.(mp3|wav|flac|ogg|m4a)$/.test(n)) return 'music';
  if (/\.(png|jpg|jpeg|gif|webp|svg)$/.test(n)) return 'photo';
  if (/\.(html|css|js|py|json|md|txt)$/.test(n)) return 'code';
  if (/\.(pdf)$/.test(n)) return 'notes';
  if (/\.(zip|7z|iso|rar)$/.test(n)) return 'delta';
  return 'notes';
}

function fileColor(it) {
  if (it.type === 'folder') return '#38BDF8';
  const n = (it.name || '').toLowerCase();
  if (/\.(mp4|mov|mkv|webm|avi)$/.test(n)) return '#F43F5E';
  if (/\.(mp3|wav|flac|ogg|m4a)$/.test(n)) return '#10B981';
  if (/\.(png|jpg|jpeg|gif|webp|svg)$/.test(n)) return '#A855F7';
  if (/\.(html|css|js|py|json|md|txt)$/.test(n)) return '#22D3EE';
  return '#94A3B8';
}

function fileDlUrl(it) {
  if (it.is_delta) return '/api/delta/stream/' + encodeURIComponent(it.id);
  return '/api/files/raw/' + encodeURIComponent(it.id) + (it.share_token ? '?token=' + encodeURIComponent(it.share_token) : '');
}

function renderHub() {
  if (Array.isArray(BOOT.v6_favorites) && !VFS_FAVS.length) VFS_FAVS = [...BOOT.v6_favorites];
  const all = BOOT.files || [];
  const files = all.filter(f => !f.trashed);
  const used = BOOT.storage_used_bytes || 0;
  const qMb = (BOOT.config && BOOT.config.quota_mb) || 2048;
  const pct = Math.min(100, Math.max(2, (used / (1024 * 1024) / qMb) * 100));
  const setT = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = v; };

  setT('h-storage', fmtBytes(used));
  setT('h-files', files.length + ' položek');
  setSvgGauge('g-vfs', pct);
  setT('sb-quota', (used / (1024 * 1024)).toFixed(1) + ' MB');
  const sbM = document.getElementById('sb-meter'); if (sbM) sbM.style.width = pct + '%';
  setT('sb-trash-cnt', all.filter(f => f.trashed).length);
  setT('hub-node-badge', 'NODE: ' + ((BOOT.config && BOOT.config.node_id) || 'master').toUpperCase());
  setT('hub-apps-cnt', typeof ALL_PRODUCTS !== 'undefined' ? ALL_PRODUCTS.length : 50);
  setT('hub-users-cnt', (BOOT.users || []).length || 1);
  setT('hub-favs-cnt', VFS_FAVS.length);

  const dyn = document.getElementById('hub-dynamic-rows');
  if (!dyn || typeof ALL_PRODUCTS === 'undefined' || typeof vgSvg !== 'function') return;

  const prodRows = [
    { title: 'Produktivita & Cloudová data', ids: ['vfs', 'notes', 'kanban', 'cal', 'toolkit', 'delta'] },
    { title: 'Vzdálený přístup, Média, AI & Bezpečnost', ids: ['media', 'rtc', 'ai', 'pass', 'music', 'shop', 'tunnels'] }
  ];

  const recentFiles = files.filter(f => f.type === 'file').slice(0, 5);
  const recentHtml = `
    <div class="lx-hd"><div class="lx-title">Poslední soubory ve VaultDrive</div><button class="hx-btn hx-btn-sm" onclick="openApp('vfs')">Otevřít VFS →</button></div>
    <div class="hx-card" style="padding:10px 14px; margin-bottom:20px;">
      ${recentFiles.length ? recentFiles.map(f => `
        <div style="display:flex; align-items:center; justify-content:space-between; gap:10px; padding:8px 6px; border-bottom:1px solid var(--border); cursor:pointer;" onclick="openQuickLook('${esc(f.id)}')">
          <div style="display:flex; align-items:center; gap:10px; min-width:0;">
            <span style="width:30px; height:30px; border-radius:9px; display:grid; place-items:center; background:${fileColor(f)}22; color:${fileColor(f)}; flex-shrink:0;">${vgSvg(fileIcoKey(f), 16)}</span>
            <div style="min-width:0;"><strong style="font-size:13px; display:block; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(f.name)}</strong><span style="font-size:11px; color:var(--dim);">${esc(f.acl || 'private')}</span></div>
          </div>
          <div style="display:flex; align-items:center; gap:8px;">
            <span class="mono" style="font-size:11.5px; color:var(--muted);">${fmtBytes(f.size_bytes)}</span>
            <span class="hx-pill">Náhled</span>
          </div>
        </div>
      `).join('') : '<div style="padding:12px; color:var(--dim); font-size:12.5px;">Zatím žádné soubory. Nahraj první soubor ve VaultDrive.</div>'}
    </div>
  `;

  dyn.innerHTML = prodRows.map(row => {
    const cards = row.ids.map(id => ALL_PRODUCTS.find(p => p.id === id)).filter(Boolean);
    return `<div class="lx-hd"><div class="lx-title">${esc(row.title)}</div><button class="hx-btn hx-btn-sm" onclick="openApp('allapps')">Celá Suite →</button></div>
      <div class="nf-row">
        ${cards.map(p => {
          const idx = ALL_PRODUCTS.indexOf(p);
          return `<div class="nf-card" onclick="launchProduct(ALL_PRODUCTS[${idx}])">
            <div class="nf-art" style="background:radial-gradient(circle at 86% 18%, ${p.c1}55, rgba(8,12,22,0.96) 72%);">
              <div style="display:flex; justify-content:space-between; align-items:center;">
                <span class="vg-badge-pro brand" style="--brand-color:${p.c1}; --brand-glow:${p.c1}26;">${esc(p.brand)}</span>
                <span class="vg-badge-pro">${esc(p.badge)}</span>
              </div>
              <div class="vg-app-logo" style="width:38px; height:38px; border-radius:11px; --brand-color:${p.c1}; --brand-color-2:${p.c2}; --brand-glow:${p.c1}44;">${vgSvg(p.ico, 19)}</div>
            </div>
            <div class="nf-body">
              <strong>${esc(p.t)}</strong>
              <span style="font-size:12px; color:var(--muted); line-height:1.45;">${esc(p.d)}</span>
            </div>
          </div>`;
        }).join('')}
      </div>`;
  }).join('') + recentHtml;
}

// ==================== VAULTDRIVE VFS 5.0 (REAL DUAL-PANE + ZIP + SHARE + MOVE) ====================
function setVfsFilter(f) {
  VFS_FILTER = f;
  ['all', 'fav', 'trash'].forEach(k => {
    const btn = document.getElementById('vfs-f-' + k);
    if (btn) btn.classList.toggle('active', k === f);
  });
  const emptyBtn = document.getElementById('btn-empty-trash');
  if (emptyBtn) emptyBtn.style.display = f === 'trash' ? 'inline-flex' : 'none';
  renderVfs();
}

function toggleVfsViewMode() {
  VFS_VIEW = VFS_VIEW === 'grid' ? 'table' : 'grid';
  const btn = document.getElementById('btn-vfs-view');
  if (btn) btn.textContent = VFS_VIEW === 'grid' ? 'Tabulka' : 'Mřížka';
  renderVfs();
}

function toggleDualPane() {
  VFS_DUAL = !VFS_DUAL;
  document.getElementById('vfs-shell').classList.toggle('dual', VFS_DUAL);
  document.getElementById('vfs-tree-box').style.display = VFS_DUAL ? 'none' : 'block';
  document.getElementById('vfs-insp').style.display = VFS_DUAL ? 'none' : 'block';
  document.getElementById('vfs-grid-b').style.display = VFS_DUAL ? 'block' : 'none';
  document.getElementById('btn-dual').classList.toggle('hx-btn-pri', VFS_DUAL);
  renderVfs();
}

function vfsOpenDir(id, pane) {
  if (pane === 'B') VFS_DIR_B = id;
  else VFS_DIR = id;
  renderVfs();
}
function vfsUp(pane) {
  const curId = pane === 'B' ? VFS_DIR_B : VFS_DIR;
  const cur = (BOOT.files || []).find(f => f.id === curId);
  vfsOpenDir(cur ? (cur.parent_id || null) : null, pane);
}
function vfsDownloadZip(folderId) {
  const fid = folderId !== undefined ? folderId : VFS_DIR;
  window.open('/api/v6/vfs/zip' + (fid ? '?folder_id=' + encodeURIComponent(fid) : ''), '_blank');
}

function sortVfsList(list) {
  const mode = document.getElementById('vfs-sort')?.value || 'name';
  return list.sort((a, b) => {
    if (a.type !== b.type) return a.type === 'folder' ? -1 : 1;
    if (mode === 'size') return (b.size_bytes || 0) - (a.size_bytes || 0);
    if (mode === 'date') return String(b.updated_at || '').localeCompare(String(a.updated_at || ''));
    return (a.name || '').localeCompare(b.name || '', 'cs');
  });
}

async function vfsDualMove(itemId, targetPane) {
  const targetPid = targetPane === 'B' ? VFS_DIR_B : VFS_DIR;
  const r = await fetch('/api/v6/vfs/action', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({ op: 'move', id: itemId, target_parent_id: targetPid })
  });
  if (r.ok) { toast('Přesunuto do panelu ' + targetPane); refreshBootstrap(); }
  else toast('Nelze přesunout', true);
}

function renderVfsPane(paneEl, dirId, paneKey, activeItems, q) {
  if (!paneEl) return;
  let list;
  if (VFS_FILTER === 'trash') {
    list = (BOOT.files || []).filter(f => f.trashed);
  } else if (VFS_FILTER === 'fav') {
    list = activeItems.filter(f => VFS_FAVS.includes(f.id));
  } else {
    list = q ? activeItems.filter(f => f.name.toLowerCase().includes(q)) : activeItems.filter(f => (f.parent_id || null) === dirId);
  }
  list = sortVfsList([...list]);

  const chain = [];
  let p = dirId ? activeItems.find(f => f.id === dirId) : null;
  while (p) { chain.unshift(p); p = p.parent_id ? activeItems.find(f => f.id === p.parent_id) : null; }
  const crumb = '/' + chain.map(c => c.name).join('/');
  const otherPane = paneKey === 'A' ? 'B' : 'A';

  const headerHtml = VFS_DUAL ? `
    <div style="display:flex; justify-content:space-between; align-items:center; padding:8px 12px; border-radius:12px; background:var(--bg-1); border:1px solid var(--border); margin-bottom:10px;">
      <span class="mono" style="font-size:11.5px; color:var(--accent);">Panel ${paneKey}: ${esc(crumb)}</span>
      <div style="display:flex; gap:5px;">
        ${dirId ? `<button class="hx-btn hx-btn-sm" onclick="vfsUp('${paneKey}')">↑ Nahoru</button>` : ''}
        <button class="hx-btn hx-btn-sm" onclick="vfsDownloadZip('${esc(dirId||'')}')">ZIP</button>
      </div>
    </div>` : '';

  const renderIcon = (it) => typeof vgSvg === 'function'
    ? `<span style="width:32px; height:32px; border-radius:9px; display:grid; place-items:center; background:${fileColor(it)}22; color:${fileColor(it)};">${vgSvg(fileIcoKey(it), 17)}</span>`
    : `<span>${it.type==='folder'?'📁':'📄'}</span>`;

  if (!list.length) {
    paneEl.innerHTML = headerHtml + '<div class="hx-card" style="text-align:center; color:var(--dim);">Žádné položky k zobrazení.</div>';
    return;
  }

  if (VFS_VIEW === 'table') {
    paneEl.innerHTML = headerHtml + `<div class="hx-card" style="padding:8px 12px; overflow-x:auto;">
      <table class="hx-tbl"><thead><tr><th>Název</th><th>Velikost</th><th>Přístup</th><th>Akce</th></tr></thead><tbody>
        ${list.map(it => `<tr style="cursor:pointer; ${VFS_SEL_ID===it.id?'background:var(--accent-soft);':''}" onclick="selectVfs('${esc(it.id)}')" ondblclick="dblVfs('${esc(it.id)}', '${paneKey}')">
          <td style="display:flex; align-items:center; gap:9px;">${renderIcon(it)}<strong>${esc(it.name)}</strong></td>
          <td class="mono">${it.type==='folder'?'Složka':fmtBytes(it.size_bytes)}</td>
          <td><span class="hx-pill">${esc(it.acl||'private')}</span></td>
          <td style="display:flex; gap:5px;">
            ${VFS_DUAL && !it.trashed ? `<button class="hx-btn hx-btn-sm" onclick="event.stopPropagation(); vfsDualMove('${esc(it.id)}', '${otherPane}')">${paneKey==='A'?'→ B':'← A'}</button>` : ''}
            ${it.trashed ? `<button class="hx-btn hx-btn-sm" onclick="event.stopPropagation(); vfsTrash('${esc(it.id)}', false)">Obnovit</button>` :
              (it.type==='file' ? `<button class="hx-btn hx-btn-sm" onclick="event.stopPropagation(); openQuickLook('${esc(it.id)}')">Náhled</button>` :
              `<button class="hx-btn hx-btn-sm" onclick="event.stopPropagation(); vfsOpenDir('${esc(it.id)}', '${paneKey}')">Otevřít</button>`)}
          </td>
        </tr>`).join('')}
      </tbody></table></div>`;
    return;
  }

  paneEl.innerHTML = headerHtml + `<div class="vfs-grid">${list.map(it => {
    const isFav = VFS_FAVS.includes(it.id);
    return `<div class="vfs-card ${VFS_SEL_ID === it.id ? 'sel' : ''}" onclick="selectVfs('${esc(it.id)}')" ondblclick="dblVfs('${esc(it.id)}', '${paneKey}')">
      <div style="display:flex; justify-content:space-between; align-items:center;">
        ${renderIcon(it)}
        <div style="display:flex; align-items:center; gap:5px;">
          ${VFS_DUAL && !it.trashed ? `<button class="vg-icon-btn" title="Přesunout do panelu ${otherPane}" onclick="event.stopPropagation(); vfsDualMove('${esc(it.id)}', '${otherPane}')">${paneKey==='A'?'→':'←'}</button>` : ''}
          <span onclick="event.stopPropagation(); toggleFav('${esc(it.id)}')" style="cursor:pointer; color:${isFav?'var(--warn)':'var(--dim)'}; font-size:15px;">${isFav ? '★' : '☆'}</span>
        </div>
      </div>
      <strong style="font-size:12.5px; word-break:break-word;">${esc(it.name)}</strong>
      <div style="display:flex; justify-content:space-between; font-size:11px; color:var(--dim);">
        <span>${it.type === 'folder' ? 'Složka' : fmtBytes(it.size_bytes)}</span>
        ${it.trashed ? '<span style="color:var(--danger);">Koš</span>' : ''}
      </div>
    </div>`;
  }).join('')}</div>`;
}

function renderVfs() {
  const allRaw = BOOT.files || [];
  const all = allRaw.filter(f => !f.trashed);
  const trashCnt = allRaw.filter(f => f.trashed).length;
  const tb = document.getElementById('vfs-trash-badge');
  if (tb) tb.textContent = trashCnt;

  const q = (document.getElementById('vfs-q')?.value || '').trim().toLowerCase();
  const chain = [];
  let p = VFS_DIR ? all.find(f => f.id === VFS_DIR) : null;
  while (p) { chain.unshift(p); p = p.parent_id ? all.find(f => f.id === p.parent_id) : null; }
  document.getElementById('vfs-crumb').textContent = '/' + chain.map(c => c.name).join('/');
  document.getElementById('btn-vfs-up').style.display = VFS_DIR ? 'inline-flex' : 'none';

  const tree = document.getElementById('vfs-tree');
  if (tree) {
    tree.innerHTML = `<div class="note-item ${!VFS_DIR ? 'active' : ''}" onclick="vfsOpenDir(null)">Kořen (/)</div>` +
      all.filter(f => f.type === 'folder').map(f => `<div class="note-item ${VFS_DIR === f.id ? 'active' : ''}" onclick="vfsOpenDir('${esc(f.id)}')">${esc(f.name)}</div>`).join('');
  }

  renderVfsPane(document.getElementById('vfs-grid-a'), VFS_DIR, 'A', all, q);
  if (VFS_DUAL) {
    renderVfsPane(document.getElementById('vfs-grid-b'), VFS_DIR_B, 'B', all, q);
  }
}

function selectVfs(id) {
  VFS_SEL_ID = id;
  renderVfs();
  const it = (BOOT.files || []).find(f => f.id === id);
  const el = document.getElementById('vfs-insp');
  if (!it || !el) return;
  const icoHtml = typeof vgSvg === 'function'
    ? `<div style="width:42px; height:42px; border-radius:12px; display:grid; place-items:center; background:${fileColor(it)}22; color:${fileColor(it)};">${vgSvg(fileIcoKey(it), 22)}</div>`
    : '';
  if (it.type === 'folder') {
    el.innerHTML = `${icoHtml}<h3 style="margin:10px 0 4px;">${esc(it.name)}</h3>
      <div style="font-size:11.5px; color:var(--muted); margin-bottom:12px;">Složka • ${esc(it.acl||'team')}</div>
      <div style="display:flex; flex-direction:column; gap:6px;">
        <button class="hx-btn hx-btn-pri" onclick="vfsOpenDir('${esc(it.id)}')">Otevřít složku</button>
        <button class="hx-btn" onclick="vfsDownloadZip('${esc(it.id)}')">Stáhnout jako .ZIP</button>
        <button class="hx-btn hx-btn-lox" onclick="vfsDropzoneModal('${esc(it.id)}', '${esc(it.name)}')">Vytvořit VaultDrop sem</button>
        <button class="hx-btn" onclick="vfsRenameModal('${esc(it.id)}', '${esc(it.name)}')">Přejmenovat</button>
        <button class="hx-btn" onclick="vfsMoveModal('${esc(it.id)}', 'move')">Přesunout do...</button>
        ${it.trashed ? `<button class="hx-btn hx-btn-lox" onclick="vfsTrash('${esc(it.id)}', false)">Obnovit z koše</button>`
                     : `<button class="hx-btn hx-btn-bad" onclick="vfsTrash('${esc(it.id)}', true)">Do koše</button>`}
      </div>`;
    return;
  }
  const u = fileDlUrl(it);
  el.innerHTML = `${icoHtml}<h3 style="margin:10px 0 4px; word-break:break-word;">${esc(it.name)}</h3>
    <div class="mono" style="font-size:11px; color:var(--muted); margin-bottom:12px;">${fmtBytes(it.size_bytes)} • ${esc(it.acl||'private')}</div>
    <div style="display:flex; flex-direction:column; gap:6px;">
      <button class="hx-btn hx-btn-lox" onclick="openQuickLook('${esc(it.id)}')">Quick-Look (Space)</button>
      <a class="hx-btn hx-btn-pri" href="${u}" target="_blank">Stáhnout soubor</a>
      <button class="hx-btn" onclick="vfsSmartShareModal('${esc(it.id)}', '${esc(it.name)}')">Chytrý odkaz (Heslo / Expirace)</button>
      <button class="hx-btn" onclick="vfsRenameModal('${esc(it.id)}', '${esc(it.name)}')">Přejmenovat</button>
      <button class="hx-btn" onclick="vfsMoveModal('${esc(it.id)}', 'move')">Přesunout do...</button>
      <button class="hx-btn" onclick="vfsMoveModal('${esc(it.id)}', 'copy')">Zkopírovat do...</button>
      ${it.trashed ? `<button class="hx-btn" onclick="vfsTrash('${esc(it.id)}', false)">Obnovit z koše</button>`
                   : `<button class="hx-btn hx-btn-bad" onclick="vfsTrash('${esc(it.id)}', true)">Do koše</button>`}
    </div>`;
}

function vfsRenameModal(id, curName) {
  openModal(`<h3>Přejmenovat položku</h3>
    <input class="hx-inp" id="vfs-rn-inp" value="${esc(curName)}" style="margin-bottom:12px;">
    <button class="hx-btn hx-btn-lox" style="width:100%;" onclick="vfsRenameDo('${esc(id)}')">Uložit název</button>`);
}
async function vfsRenameDo(id) {
  const name = document.getElementById('vfs-rn-inp').value.trim(); if (!name) return;
  await fetch('/api/v6/vfs/action', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({ op:'rename', id, name }) });
  closeModal(); toast('Přejmenováno'); refreshBootstrap();
}

function vfsMoveModal(id, op) {
  const folders = (BOOT.files || []).filter(f => f.type === 'folder' && !f.trashed && f.id !== id);
  openModal(`<h3>${op==='copy'?'Zkopírovat do složky':'Přesunout do složky'}</h3>
    <select class="hx-sel" id="vfs-mv-dest" style="margin-bottom:12px;">
      <option value="">Kořen (/)</option>
      ${folders.map(f => `<option value="${esc(f.id)}">${esc(f.name)}</option>`).join('')}
    </select>
    <button class="hx-btn hx-btn-pri" style="width:100%;" onclick="vfsMoveDo('${esc(id)}', '${op}')">Potvrdit</button>`);
}
async function vfsMoveDo(id, op) {
  const target_parent_id = document.getElementById('vfs-mv-dest').value || null;
  const r = await fetch('/api/v6/vfs/action', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({ op, id, target_parent_id }) });
  closeModal();
  if (r.ok) { toast(op==='copy'?'Zkopírováno':'Přesunuto'); refreshBootstrap(); }
  else toast('Operace selhala', true);
}

function vfsSmartShareModal(fid, name) {
  openModal(`<h3>Chytrý sdílecí odkaz</h3>
    <div style="font-size:12.5px; color:var(--muted); margin-bottom:10px;">Soubor: <strong>${esc(name)}</strong></div>
    <input class="hx-inp" id="sh-pw" type="password" placeholder="Heslo pro stažení (nepovinné)" style="margin-bottom:8px;">
    <select class="hx-sel" id="sh-exp" style="margin-bottom:8px;">
      <option value="24">Expirace: 24 hodin</option>
      <option value="1">Expirace: 1 hodina</option>
      <option value="168">Expirace: 7 dní</option>
      <option value="0">Bez časového omezení</option>
    </select>
    <select class="hx-sel" id="sh-max" style="margin-bottom:12px;">
      <option value="0">Počet stažení: Neomezeně</option>
      <option value="1">Jen 1 stažení (samodestrukce)</option>
      <option value="5">Max 5 stažení</option>
    </select>
    <button class="hx-btn hx-btn-lox" style="width:100%; margin-bottom:10px;" onclick="vfsSmartShareDo('${esc(fid)}')">Vytvořit zabezpečený odkaz</button>
    <div id="sh-out"></div>`);
}
async function vfsSmartShareDo(fid) {
  const r = await fetch('/api/v6/share/create', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body:JSON.stringify({
      file_id: fid,
      password: document.getElementById('sh-pw').value,
      hours: Number(document.getElementById('sh-exp').value),
      max_downloads: Number(document.getElementById('sh-max').value)
    })
  });
  const d = await r.json();
  if (d.url) {
    const full = location.origin + d.url;
    document.getElementById('sh-out').innerHTML = `<input class="hx-inp mono" value="${esc(full)}" readonly onclick="this.select();navigator.clipboard.writeText(this.value);toast('Zkopírováno');" style="font-size:12px;">`;
    toast('Sdílecí odkaz připraven');
  }
}

function vfsDropzoneModal(folderId, folderName) {
  openModal(`<h3>VaultDrop Upload Portál</h3>
    <div style="font-size:12.5px; color:var(--muted); margin-bottom:10px;">Nahrané soubory půjdou do složky <strong>${esc(folderName)}</strong></div>
    <input class="hx-inp" id="vdz-title" value="Nahrát do: ${esc(folderName)}" style="margin-bottom:8px;">
    <input class="hx-inp" id="vdz-pin" type="password" placeholder="PIN / Heslo (nepovinné)" style="margin-bottom:12px;">
    <button class="hx-btn hx-btn-lox" style="width:100%; margin-bottom:10px;" onclick="vfsDropzoneDo('${esc(folderId)}')">Vytvořit portál</button>
    <div id="vdz-out"></div>`);
}
async function vfsDropzoneDo(folderId) {
  const r = await fetch('/api/v6/dropzone/create', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body:JSON.stringify({ folder_id: folderId, title: document.getElementById('vdz-title').value, pin: document.getElementById('vdz-pin').value })
  });
  const d = await r.json();
  if (d.url) {
    const full = location.origin + d.url;
    document.getElementById('vdz-out').innerHTML = `<input class="hx-inp mono" value="${esc(full)}" readonly onclick="this.select();navigator.clipboard.writeText(this.value);toast('Zkopírováno');" style="font-size:12px;">`;
    toast('VaultDrop portál vytvořen');
  }
}

function dblVfs(id, paneKey) {
  const it = (BOOT.files || []).find(f => f.id === id);
  if (!it) return;
  if (it.type === 'folder') vfsOpenDir(it.id, paneKey);
  else openQuickLook(id);
}

async function openQuickLook(id) {
  const it = (BOOT.files || []).find(f => f.id === id);
  if (!it || it.type !== 'file') return;
  const u = fileDlUrl(it), n = it.name.toLowerCase();
  let body = `<p style="color:var(--muted);">Náhled není pro tento binární formát k dispozici.</p><a class="hx-btn hx-btn-pri" href="${u}" target="_blank">Stáhnout soubor</a>`;
  if (/\.(png|jpg|jpeg|gif|webp|svg)$/.test(n)) {
    body = `<img src="${u}" style="max-width:100%; max-height:72vh; display:block; margin:auto; border-radius:12px;">`;
  } else if (/\.(mp4|webm|mov|mkv)$/.test(n)) {
    body = `<video id="ql-vid" src="${u}" controls autoplay style="width:100%; max-height:68vh; border-radius:12px; background:#000;"></video>
      <div style="display:flex; justify-content:space-between; align-items:center; margin-top:10px; gap:8px;">
        <span style="font-size:12px; color:var(--muted);">Rychlost přehrávání:</span>
        <div style="display:flex; gap:6px;">
          ${[1, 1.25, 1.5, 2].map(r => `<button class="hx-btn hx-btn-sm" onclick="document.getElementById('ql-vid').playbackRate=${r}">${r}×</button>`).join('')}
        </div>
      </div>`;
  } else if (/\.(mp3|wav|ogg|m4a|flac)$/.test(n)) {
    body = `<audio src="${u}" controls autoplay style="width:100%;"></audio>`;
  } else if (/\.(pdf)$/.test(n)) {
    body = `<iframe src="${u}" style="width:100%; height:72vh; border:none; border-radius:10px; background:#fff;"></iframe>`;
  } else if (/\.(txt|md|json|csv|html|htm|css|js|py|xml|yml|yaml)$/.test(n) && (it.size_bytes || 0) < 512000) {
    openModal(`<div class="hx-card-hd"><strong>${esc(it.name)}</strong><button class="hx-btn hx-btn-sm" onclick="closeModal()">Zavřít</button></div><div style="padding:20px; color:var(--muted);">Načítám obsah...</div>`, true);
    try {
      const txt = await (await fetch(u)).text();
      const pretty = n.endsWith('.json') ? (() => { try { return JSON.stringify(JSON.parse(txt), null, 2); } catch(e) { return txt; } })() : txt;
      body = `<pre class="mono" style="background:var(--bg-input); border:1px solid var(--border); border-radius:12px; padding:14px; max-height:68vh; overflow:auto; font-size:12px; line-height:1.55; white-space:pre-wrap; margin:0;">${esc(pretty)}</pre>`;
    } catch (e) {}
  }
  openModal(`<div class="hx-card-hd"><div><strong>${esc(it.name)}</strong><span class="mono" style="font-size:11px; color:var(--muted); margin-left:8px;">${fmtBytes(it.size_bytes)}</span></div><div style="display:flex; gap:6px;"><a class="hx-btn hx-btn-sm hx-btn-pri" href="${u}" target="_blank">Stáhnout</a><button class="hx-btn hx-btn-sm" onclick="closeModal()">✕ Zavřít</button></div></div>${body}`, true);
}

async function toggleFav(id) {
  const d = await (await fetch('/api/v6/favorites/toggle', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ id }) })).json();
  VFS_FAVS = d.items || [];
  renderVfs();
  renderHub();
}

function vfsMkdirModal() {
  openModal(`<h3>Nová složka</h3><input class="hx-inp" id="nm-fld" placeholder="Název složky..." style="margin-bottom:12px;"><button class="hx-btn hx-btn-lox" style="width:100%;" onclick="vfsMkdirDo()">Vytvořit složku</button>`);
}
async function vfsMkdirDo() {
  const name = document.getElementById('nm-fld').value.trim(); if (!name) return;
  await fetch('/api/ultra/files/mkdir', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ name, parent_id: VFS_DIR }) });
  closeModal(); toast('Složka vytvořena'); refreshBootstrap();
}
function vfsNewFileModal() {
  openModal(`<h3>Nový soubor</h3><input class="hx-inp" id="nm-fl" placeholder="index.html nebo poznamka.md" style="margin-bottom:12px;"><button class="hx-btn hx-btn-lox" style="width:100%;" onclick="vfsNewFileDo()">Vytvořit soubor</button>`);
}
async function vfsNewFileDo() {
  const name = document.getElementById('nm-fl').value.trim(); if (!name) return;
  await fetch('/api/ultra/files/create', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ name, parent_id: VFS_DIR, content: '' }) });
  closeModal(); toast('Soubor vytvořen'); refreshBootstrap();
}
async function vfsTrash(id, flag) {
  await fetch('/api/ultra/files/trash', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ ids: [id], trashed: flag !== false }) });
  toast(flag === false ? 'Obnoveno z koše' : 'Přesunuto do koše'); refreshBootstrap();
}
async function vfsEmptyTrash() {
  if (!confirm('Opravdu trvale smazat všechny položky v koši?')) return;
  await fetch('/api/ultra/files/empty-trash', { method: 'POST' });
  toast('Koš vysypán'); refreshBootstrap();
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
  vDrop.addEventListener('dragover', e => { e.preventDefault(); vDrop.style.borderColor = 'var(--ok)'; });
  vDrop.addEventListener('dragleave', () => vDrop.style.borderColor = '');
  vDrop.addEventListener('drop', e => { e.preventDefault(); vDrop.style.borderColor = ''; vfsUpload(e.dataTransfer.files); });
}

// ==================== VAULTNOTES WIKI ====================
function mdToHtml(md) {
  let h = esc(md || '');
  h = h.replace(/```([\s\S]*?)```/g, '<pre style="background:var(--bg-input);padding:10px;border-radius:8px;overflow:auto;"><code>$1</code></pre>');
  h = h.replace(/^### (.*)$/gm, '<h3>$1</h3>').replace(/^## (.*)$/gm, '<h2>$1</h2>').replace(/^# (.*)$/gm, '<h1>$1</h1>');
  h = h.replace(/^&gt; (.*)$/gm, '<blockquote style="border-left:3px solid var(--accent);padding-left:10px;color:var(--muted);margin:6px 0;">$1</blockquote>');
  h = h.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>').replace(/\*(.+?)\*/g, '<em>$1</em>').replace(/`(.+?)`/g, '<code>$1</code>');
  h = h.replace(/^- \[x\] (.*)$/gm, '<div>☑ <span style="text-decoration:line-through;color:var(--dim);">$1</span></div>');
  h = h.replace(/^- \[ \] (.*)$/gm, '<div>☐ $1</div>').replace(/^- (.*)$/gm, '<div>• $1</div>');
  return h.replace(/\n/g, '<br>');
}

function mdWrap(pre, suf) {
  const ta = document.getElementById('note-body'); if (!ta) return;
  const s = ta.selectionStart, e = ta.selectionEnd, v = ta.value;
  ta.value = v.slice(0, s) + pre + v.slice(s, e) + suf + v.slice(e);
  ta.focus(); renderMdPreview();
}

async function syncNoteTasksToBoard() {
  const body = document.getElementById('note-body').value || '';
  const matches = [...body.matchAll(/^- \[ \] (.+)$/gm)].map(m => m[1].trim()).filter(Boolean);
  if (!matches.length) { toast('Žádné nezaškrtnuté "- [ ] úkoly" v poznámce', true); return; }
  for (const title of matches.slice(0, 15)) {
    await fetch('/api/v6/kanban', {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ title, tag: 'Z poznámky', priority: 'med', col: 'todo' })
    });
  }
  toast(`Odesláno ${matches.length} úkolů do VaultBoardu`);
}

async function loadNotes() {
  const d = await (await fetch('/api/v6/notes')).json();
  NOTES = d.notes || [];
  if (!CUR_NOTE_ID && NOTES.length) CUR_NOTE_ID = NOTES[0].id;
  renderNotes();
}

function renderNotes() {
  const nq = (document.getElementById('notes-q')?.value || '').trim().toLowerCase();
  const list = NOTES.filter(n => !nq || (n.title||'').toLowerCase().includes(nq) || (n.content||'').toLowerCase().includes(nq));
  document.getElementById('notes-list').innerHTML = list.map(n =>
    `<div class="note-item ${n.id === CUR_NOTE_ID ? 'active' : ''}" onclick="pickNote('${esc(n.id)}')"><strong>${esc(n.title)}</strong><div style="font-size:10.5px;color:var(--dim);">${esc((n.updated_at||'').slice(0,10))}</div></div>`
  ).join('') || '<div style="color:var(--dim);font-size:12px;">Žádné poznámky.</div>';
  const cur = NOTES.find(n => n.id === CUR_NOTE_ID);
  document.getElementById('note-title').value = cur ? cur.title : '';
  document.getElementById('note-body').value = cur ? cur.content : '';
  renderMdPreview();
}
function pickNote(id) { CUR_NOTE_ID = id; renderNotes(); }
function renderMdPreview() {
  const val = document.getElementById('note-body').value || '';
  document.getElementById('note-preview').innerHTML = mdToHtml(val);
  const words = val.trim() ? val.trim().split(/\s+/).length : 0;
  const st = document.getElementById('note-stats');
  if (st) st.textContent = `${words} slov • ${val.length} znaků`;
}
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

// ==================== VAULTBOARD ====================
async function loadKanban() {
  const d = await (await fetch('/api/v6/kanban')).json();
  KANBAN = d.tasks || [];
  renderKanban();
}
function renderKanban() {
  const cols = [
    { id: 'backlog', name: 'Návrhy' },
    { id: 'todo', name: 'K vyřízení' },
    { id: 'doing', name: 'Rozpracováno' },
    { id: 'done', name: 'Hotovo' }
  ];
  const q = (document.getElementById('kb-q')?.value || '').trim().toLowerCase();
  const pr = document.getElementById('kb-f-prio')?.value || 'all';
  const filtered = KANBAN.filter(t => (!q || (t.title||'').toLowerCase().includes(q) || (t.tag||'').toLowerCase().includes(q)) && (pr === 'all' || t.priority === pr));
  const doneCnt = KANBAN.filter(t => t.col === 'done').length;
  const sumEl = document.getElementById('kb-summary');
  const progEl = document.getElementById('kb-prog');
  if (sumEl) sumEl.textContent = `${KANBAN.length} úkolů • ${doneCnt} dokončeno`;
  if (progEl) progEl.style.width = (KANBAN.length ? Math.round((doneCnt / KANBAN.length) * 100) : 0) + '%';

  document.getElementById('kb-board').innerHTML = cols.map(c => {
    const items = filtered.filter(t => t.col === c.id);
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
    <button class="hx-btn hx-btn-lox" style="width:100%;" onclick="createTask()">Přidat úkol</button>`);
}
async function createTask() {
  await fetch('/api/v6/kanban', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ title: document.getElementById('kb-t').value, tag: document.getElementById('kb-tag').value, priority: document.getElementById('kb-pr').value, col: 'todo' }) });
  closeModal(); loadKanban();
}
async function delTask(id) { await fetch('/api/v6/kanban/' + encodeURIComponent(id), { method: 'DELETE' }); loadKanban(); }

// ==================== VAULTCAL ====================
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
  const ymPrefix = `${CAL_YEAR}-${String(CAL_MONTH+1).padStart(2,'0')}`;
  let html = '<div></div>'.repeat(first);
  for (let d = 1; d <= days; d++) {
    const ds = `${ymPrefix}-${String(d).padStart(2,'0')}`;
    const evs = CAL_EVENTS.filter(e => e.date === ds);
    html += `<div class="cal-cell ${ds===todayStr?'today':''}" onclick="addCalModal('${ds}')">
      <strong style="font-size:12px;">${d}</strong>
      ${evs.map(e => `<div class="cal-ev">${esc(e.title)}</div>`).join('')}
    </div>`;
  }
  document.getElementById('cal-cells').innerHTML = html;

  const monthEvs = CAL_EVENTS.filter(e => (e.date||'').startsWith(ymPrefix)).sort((a,b) => (a.date||'').localeCompare(b.date||''));
  const cntEl = document.getElementById('cal-ev-cnt');
  if (cntEl) cntEl.textContent = `${monthEvs.length} událostí v tomto měsíci`;
  const upEl = document.getElementById('cal-upcoming');
  if (upEl) {
    upEl.innerHTML = monthEvs.length ? monthEvs.map(e => `
      <div style="display:flex; justify-content:space-between; align-items:center; padding:9px 11px; border-radius:10px; background:var(--bg-elev); border:1px solid var(--border);">
        <div><strong style="font-size:13px; display:block;">${esc(e.title)}</strong><span class="mono" style="font-size:11px; color:var(--accent);">${esc(e.date)}</span></div>
        <button class="hx-btn hx-btn-sm hx-btn-bad" onclick="delCalEv('${esc(e.id)}')">✕</button>
      </div>
    `).join('') : '<div style="color:var(--dim); font-size:12.5px;">Tento měsíc zatím bez událostí. Klikni na libovolný den pro přidání.</div>';
  }
}
function addCalModal(ds) {
  const evs = CAL_EVENTS.filter(e => e.date === ds);
  openModal(`<h3>${ds}</h3>
    ${evs.map(e => `<div style="display:flex;justify-content:space-between;margin-bottom:6px;"><span>${esc(e.title)}</span><button class="hx-btn hx-btn-sm hx-btn-bad" onclick="delCalEv('${esc(e.id)}')">✕</button></div>`).join('')}
    <input class="hx-inp" id="ce-t" placeholder="Název události..." style="margin:10px 0;">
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
