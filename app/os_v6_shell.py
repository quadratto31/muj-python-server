from typing import Dict, Any

HORIZON_SHELL_HTML = r"""<!DOCTYPE html>
<html lang="cs" data-theme="__THEME__">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link rel="manifest" href="/manifest.json">
  <title>__INSTANCE__ — VaultGrid Horizon v6.0</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
  <style>
    __OS_V6_CSS__
    /* Zajištění průchodnosti kliknutí při zavřených překryvech */
    .hx-drawer-bg, .hx-modal-bg, .hx-omni-bg {
      pointer-events: none !important;
    }
    .hx-drawer-bg.open, .hx-modal-bg[style*="display: flex"], .hx-omni-bg[style*="display: flex"] {
      pointer-events: auto !important;
    }
  </style>
</head>
<body onclick="closeAllPopups(event)">
  <div class="hx-ambient"></div>
  <div class="hx-grid-bg"></div>

  <div class="hx-os">
    <!-- LEVÝ MACOS / LOXONE DOCK -->
    <aside class="hx-dock">
      <div class="hx-dock-grp">
        <div class="hx-logo" onclick="openApp('hub')" title="__INSTANCE__">VG</div>
        <button class="hx-dock-btn active" id="dk-hub" data-tip="Loxone × Netflix Hub" onclick="openApp('hub')">🎛️</button>
        <button class="hx-dock-btn" id="dk-vfs" data-tip="VFS Explorer 5.0" onclick="openApp('vfs')">📁</button>
        <button class="hx-dock-btn" id="dk-notes" data-tip="VaultNotes Pro" onclick="openApp('notes')">📝</button>
        <button class="hx-dock-btn" id="dk-kanban" data-tip="VaultKanban Úkoly" onclick="openApp('kanban')">📋</button>
        <button class="hx-dock-btn" id="dk-calendar" data-tip="Smart Calendar" onclick="openApp('calendar')">📅</button>
        <div class="hx-dock-sep"></div>
        <button class="hx-dock-btn" id="dk-music" data-tip="VaultBeats Hudba" onclick="openApp('music')">🎵</button>
        <button class="hx-dock-btn" id="dk-cinema" data-tip="VaultFlix Kino" onclick="openApp('cinema')">🎬</button>
        <button class="hx-dock-btn" id="dk-gallery" data-tip="Photo Gallery" onclick="openApp('gallery')">🖼️</button>
        <div class="hx-dock-sep"></div>
        <button class="hx-dock-btn" id="dk-studio" data-tip="Code & Web Studio" onclick="openApp('studio')">💻</button>
        <button class="hx-dock-btn" id="dk-toolkit" data-tip="Dev Toolkit (8v1)" onclick="openApp('toolkit')">🧰</button>
        <button class="hx-dock-btn" id="dk-terminal" data-tip="Diagnostic Shell" onclick="openApp('terminal')">⌨️</button>
        <button class="hx-dock-btn" id="dk-admin" data-tip="Uživatelé & Tokeny" onclick="openApp('admin')">👥</button>
      </div>

      <div class="hx-dock-grp hx-dock-bottom">
        <div class="hx-dock-sep"></div>
        <button class="hx-dock-btn" data-tip="P2P WebRTC Desktop" onclick="openFrameApp('/rtc-pc', 'P2P WebRTC Desktop')">⚡</button>
        <button class="hx-dock-btn" data-tip="Control Center" onclick="toggleDrawer()">🎚️</button>
      </div>
    </aside>

    <!-- HLAVNÍ PRACOVNÍ PLOCHA -->
    <div class="hx-main">
      <header class="hx-topbar">
        <div class="hx-top-left">
          <button class="hx-btn hx-btn-sm" onclick="openOmnibar()">🔍 <span style="color:var(--muted);">Hledat...</span> <span class="hx-kbd">Ctrl+K</span></button>
          <span class="hx-pill ac mono" id="tb-node">__NODE_ID__</span>
        </div>

        <!-- DYNAMIC ISLAND -->
        <div class="hx-island" id="hx-island" onclick="toggleDrawer()">
          <span class="hx-eq" id="island-eq" style="display:none;"><i></i><i></i><i></i></span>
          <span id="island-txt">● ONLINE • __NODE_ID__</span>
        </div>

        <div class="hx-top-right">
          <button class="hx-btn hx-btn-sm" onclick="openFrameApp('/ai', 'VaultGrid AI Studio')">🤖 AI</button>
          <button class="hx-btn hx-btn-sm" onclick="openFrameApp('/rtc-pc', 'P2P WebRTC Desktop')">⚡ WebRTC</button>
          <button class="hx-btn hx-btn-sm hx-btn-lox" onclick="toggleDrawer()">🎚️ Control</button>
        </div>
      </header>

      <main class="hx-stage" id="hx-stage">
        __APPS_CORE_HTML__
        __APPS_MEDIA_HTML__

        <!-- SEAMLESS IFRAME APP BRIDGE -->
        <div class="hx-frame-wrap" id="hx-frame-wrap">
          <div class="hx-frame-bar">
            <strong id="hx-frame-title">Aplikace</strong>
            <div style="display:flex; gap:6px;">
              <a class="hx-btn hx-btn-sm" id="hx-frame-ext" href="#" target="_blank">↗ Otevřít zvlášť</a>
              <button class="hx-btn hx-btn-sm hx-btn-bad" onclick="closeFrameApp()">✕ Zavřít okno</button>
            </div>
          </div>
          <iframe class="hx-frame" id="hx-frame" src="about:blank"></iframe>
        </div>
      </main>

      <!-- TRVALÝ MINI-PLAYER -->
      <footer class="hx-miniplayer" id="hx-miniplayer">
        <div style="display:flex; align-items:center; gap:10px; min-width:0;">
          <span class="hx-eq"><i></i><i></i><i></i></span>
          <strong id="mp-title" style="font-size:12.5px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; max-width:260px;">Hudba</strong>
        </div>
        <div style="display:flex; gap:6px;">
          <button class="hx-btn hx-btn-sm" onclick="vbPrev()">⏮️</button>
          <button class="hx-btn hx-btn-sm hx-btn-lox" onclick="vbToggle()">⏯️</button>
          <button class="hx-btn hx-btn-sm" onclick="vbNext()">⏭️</button>
          <button class="hx-btn hx-btn-sm" onclick="openApp('music')">Otevřít</button>
        </div>
      </footer>
    </div>
  </div>

  <!-- PRAVÝ CONTROL CENTER DRAWER -->
  <div class="hx-drawer-bg" id="hx-drawer-bg" onclick="toggleDrawer()"></div>
  <aside class="hx-drawer" id="hx-drawer">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:16px;">
      <strong style="font-size:16px;">🎚️ Loxone Control Center</strong>
      <button class="hx-btn hx-btn-sm" onclick="toggleDrawer()">✕</button>
    </div>

    <div style="font-size:11px; font-weight:800; color:var(--dim); text-transform:uppercase; margin-bottom:8px;">Motiv vzhledu</div>
    <div style="display:grid; grid-template-columns:1fr 1fr; gap:7px; margin-bottom:16px;">
      <button class="hx-btn hx-btn-sm" onclick="setTheme('obsidian')">🌌 Obsidian</button>
      <button class="hx-btn hx-btn-sm" onclick="setTheme('cinema')">🍿 Cinema</button>
      <button class="hx-btn hx-btn-sm" onclick="setTheme('cobalt')">💠 Cobalt</button>
      <button class="hx-btn hx-btn-sm" onclick="setTheme('light')">☀️ Light</button>
    </div>

    <div style="font-size:11px; font-weight:800; color:var(--dim); text-transform:uppercase; margin-bottom:8px;">Systémové přepínače</div>
    <div class="hx-switch-row" onclick="togglePref('sound_fx')"><span>🔊 Zvukové efekty</span><div class="hx-sw" id="sw-sfx"></div></div>
    <div class="hx-switch-row" onclick="togglePref('reduce_motion')"><span>🔋 Šetřič pohybu</span><div class="hx-sw" id="sw-motion"></div></div>

    <div style="padding:12px; border-radius:14px; background:var(--bg-elev); border:1px solid var(--border); margin:14px 0;">
      <div style="display:flex; justify-content:space-between; font-size:11.5px; color:var(--muted);"><span>VFS Kapacita</span><strong id="sb-quota" class="mono">0 MB</strong></div>
      <div class="hx-meter"><div class="hx-meter-bar" id="sb-meter" style="width:4%;"></div></div>
      <div style="display:flex; justify-content:space-between; font-size:11px; color:var(--dim);"><span>V koši: <strong id="sb-trash-cnt">0</strong></span><span>Uživatel: <strong id="cc-user">admin</strong></span></div>
    </div>

    <div style="font-size:11px; font-weight:800; color:var(--dim); text-transform:uppercase; margin-bottom:8px;">Rychlé moduly</div>
    <div style="display:grid; grid-template-columns:1fr 1fr; gap:6px; margin-bottom:14px;">
      <button class="hx-btn hx-btn-sm" onclick="toggleDrawer(); openFrameApp('/byos', 'Core & BYOS')">🔗 BYOS</button>
      <button class="hx-btn hx-btn-sm" onclick="toggleDrawer(); openFrameApp('/tunnels', 'Edge Tunely')">🌐 Tunely</button>
      <button class="hx-btn hx-btn-sm" onclick="toggleDrawer(); openFrameApp('/factory', 'Server Factory')">🏭 Factory</button>
      <button class="hx-btn hx-btn-sm" onclick="toggleDrawer(); openFrameApp('/diagnostics', 'Self-Healing')">🩺 Opravy</button>
    </div>

    <div style="font-size:11px; font-weight:800; color:var(--dim); text-transform:uppercase; margin-bottom:6px;">Poslední události</div>
    <div id="cc-audit" style="font-size:11.5px; color:var(--muted); max-height:170px; overflow-y:auto; margin-bottom:14px;"></div>

    <button class="hx-btn hx-btn-bad" style="width:100%;" onclick="logout()">Odhlásit se</button>
  </aside>

  <!-- MODAL, OMNIBAR, TOASTS -->
  <div class="hx-modal-bg" id="hx-modal-bg" onclick="if(event.target===this) closeModal()">
    <div class="hx-modal" id="hx-modal"></div>
  </div>
  <div class="hx-omni-bg" id="hx-omni-bg" onclick="if(event.target===this) closeOmnibar()">
    <div class="hx-omni-box">
      <input class="hx-omni-inp" id="hx-omni-inp" placeholder="Hledat soubor nebo funkci..." oninput="onOmni(this.value)" onkeydown="omniKey(event)">
      <div class="hx-omni-list" id="hx-omni-list"></div>
    </div>
  </div>
  <div class="hx-toasts" id="hx-toasts"></div>

  <script>
    let BOOT = __BOOTSTRAP_JSON__;
    let ACTIVE_APP = 'hub';
    let PREFS = { sound_fx: false, reduce_motion: false };

    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    function fmtBytes(n) {
      let v = Number(n || 0), u = ['B','KB','MB','GB','TB'], i = 0;
      while (v >= 1024 && i < u.length - 1) { v /= 1024; i++; }
      return (i < 2 ? v.toFixed(1) : v.toFixed(2)) + ' ' + u[i];
    }

    function playSfx() {
      if (!PREFS.sound_fx || !window.AudioContext) return;
      try {
        const ac = new AudioContext(), o = ac.createOscillator(), g = ac.createGain();
        o.type = 'sine'; o.frequency.value = 600; g.gain.value = 0.02;
        o.connect(g); g.connect(ac.destination); o.start(); o.stop(ac.currentTime + 0.03);
      } catch (e) {}
    }

    function toast(msg, err) {
      const box = document.getElementById('hx-toasts'), d = document.createElement('div');
      d.className = 'hx-toast';
      d.style.borderColor = err ? 'var(--danger)' : 'var(--loxone)';
      d.textContent = (err ? '⚠️ ' : '✅ ') + msg;
      box.appendChild(d);
      setTimeout(() => d.remove(), 3000);
    }

    function openModal(htmlStr, wide) {
      const m = document.getElementById('hx-modal');
      m.className = 'hx-modal' + (wide ? ' wide' : '');
      m.innerHTML = htmlStr;
      document.getElementById('hx-modal-bg').style.display = 'flex';
    }
    function closeModal() {
      document.getElementById('hx-modal-bg').style.display = 'none';
      document.getElementById('hx-modal').innerHTML = '';
    }

    function closeAllPopups(e) {
      if (e && e.target && e.target.closest && (e.target.closest('.hx-modal') || e.target.closest('.hx-drawer') || e.target.closest('.hx-omni-box') || e.target.closest('.hx-dock') || e.target.closest('.hx-topbar'))) return;
      const ctx = document.getElementById('vg-ctx');
      if (ctx) ctx.style.display = 'none';
    }

    function updateIsland(text, eqOn) {
      const txt = document.getElementById('island-txt');
      const eq = document.getElementById('island-eq');
      const isl = document.getElementById('hx-island');
      if (txt) txt.textContent = text;
      if (eq) eq.style.display = eqOn ? 'inline-flex' : 'none';
      if (isl) isl.classList.toggle('active', Boolean(eqOn));
    }

    function toggleDrawer() {
      document.getElementById('hx-drawer').classList.toggle('open');
      document.getElementById('hx-drawer-bg').classList.toggle('open');
      renderCcAudit();
    }

    function setTheme(t) {
      document.documentElement.setAttribute('data-theme', t);
      localStorage.setItem('vg_hx_theme', t);
      fetch('/api/v6/prefs', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ theme: t }) }).catch(() => {});
      playSfx(); toast('Motiv: ' + t);
    }

    function togglePref(k) {
      PREFS[k] = !PREFS[k];
      localStorage.setItem('vg_hx_' + k, PREFS[k] ? '1' : '0');
      applyPrefs();
      fetch('/api/v6/prefs', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ [k]: PREFS[k] }) }).catch(() => {});
    }

    function applyPrefs() {
      document.body.classList.toggle('reduce-motion', PREFS.reduce_motion);
      const sfx = document.getElementById('sw-sfx');
      const mot = document.getElementById('sw-motion');
      if (sfx) sfx.classList.toggle('on', PREFS.sound_fx);
      if (mot) mot.classList.toggle('on', PREFS.reduce_motion);
    }

    function openApp(id) {
      playSfx();
      ACTIVE_APP = id;
      closeFrameApp(true);
      document.getElementById('hx-stage').classList.remove('frame-mode');
      document.querySelectorAll('.hx-view').forEach(v => v.classList.toggle('active', v.id === 'v-' + id));
      document.querySelectorAll('.hx-dock-btn').forEach(b => b.classList.toggle('active', b.id === 'dk-' + id));
      
      try {
        if (id === 'hub' && typeof renderHub === 'function') renderHub();
        else if (id === 'vfs' && typeof renderVfs === 'function') renderVfs();
        else if (id === 'notes' && typeof loadNotes === 'function') loadNotes();
        else if (id === 'kanban' && typeof loadKanban === 'function') loadKanban();
        else if (id === 'calendar' && typeof loadCalendar === 'function') loadCalendar();
        else if ((id === 'music' || id === 'cinema' || id === 'gallery') && typeof loadMedia === 'function') loadMedia();
        else if (id === 'studio' && typeof renderStSel === 'function') renderStSel();
        else if (id === 'admin' && typeof renderAdmin === 'function') renderAdmin();
      } catch (err) {
        console.warn('App open hook error:', err);
      }
    }

    function openFrameApp(url, title) {
      playSfx();
      ACTIVE_APP = 'frame';
      document.querySelectorAll('.hx-view').forEach(v => v.classList.remove('active'));
      document.getElementById('hx-stage').classList.add('frame-mode');
      document.getElementById('hx-frame-wrap').classList.add('active');
      document.getElementById('hx-frame-title').textContent = title || url;
      document.getElementById('hx-frame-ext').href = url;
      document.getElementById('hx-frame').src = url;
    }

    function closeFrameApp(silent) {
      const fw = document.getElementById('hx-frame-wrap');
      if (fw) fw.classList.remove('active');
      const fr = document.getElementById('hx-frame');
      if (fr) fr.src = 'about:blank';
      document.getElementById('hx-stage').classList.remove('frame-mode');
      if (!silent) openApp('hub');
    }

    async function refreshBootstrap() {
      try {
        const r = await fetch('/api/bootstrap');
        if (r.ok) {
          BOOT = await r.json();
          if (typeof renderHub === 'function') renderHub();
          if (ACTIVE_APP === 'vfs' && typeof renderVfs === 'function') renderVfs();
          else if (ACTIVE_APP === 'admin' && typeof renderAdmin === 'function') renderAdmin();
        }
      } catch (e) {}
    }

    function renderCcAudit() {
      const el = document.getElementById('cc-audit');
      if (!el) return;
      el.innerHTML = (BOOT.audit_logs || []).slice(0, 12).map(l =>
        `<div style="padding:5px 0; border-bottom:1px solid var(--border);"><strong>${esc(l.actor)}</strong>: ${esc(l.detail)}</div>`
      ).join('') || 'Žádné události.';
    }

    async function logout() { await fetch('/api/auth/logout', { method: 'POST' }); location.reload(); }

    function startTelemetry() {
      const apply = (p) => {
        const c = p.current || {}, db = p.db || {};
        const setT = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };
        setT('h-cpu', (c.cpu_pct ?? 0) + '%');
        setT('h-ram', (c.ram_pct ?? 0) + '%');
        setT('h-ram-sub', `${c.ram_used_mb||0}/${c.ram_total_mb||0} MB`);
        setT('h-peers', c.active_peers || 0);
        setT('h-net', `↓${c.net_rx_kb||0} ↑${c.net_tx_kb||0} KB/s`);
        setT('h-dbms', (db.query_ms ?? '-') + ' ms');
        setT('h-uptime', 'Uptime: ' + Math.floor((c.uptime_sec||0)/60) + 'm');
        if (typeof setSvgGauge === 'function') {
          setSvgGauge('g-cpu', c.cpu_pct || 0);
          setSvgGauge('g-ram', c.ram_pct || 0);
        }
      };
      fetch('/api/telemetry/live').then(r => r.ok ? r.json() : null).then(d => { if (d) apply(d); }).catch(() => {});
      if (window.EventSource) {
        const es = new EventSource('/api/telemetry/stream');
        es.onmessage = (ev) => { try { apply(JSON.parse(ev.data)); } catch (e) {} };
      }
    }

    // OMNIBAR
    let OMNI = [], OMNI_I = 0;
    function openOmnibar() {
      document.getElementById('hx-omni-bg').style.display = 'flex';
      const inp = document.getElementById('hx-omni-inp');
      inp.value = ''; onOmni(''); inp.focus();
    }
    function closeOmnibar() { document.getElementById('hx-omni-bg').style.display = 'none'; }

    function onOmni(q) {
      q = (q || '').trim().toLowerCase();
      const base = [
        { icon: '🎛️', t: 'Loxone × Netflix Hub', fn: () => openApp('hub') },
        { icon: '📁', t: 'VFS Explorer 5.0', fn: () => openApp('vfs') },
        { icon: '📝', t: 'VaultNotes Pro Wiki', fn: () => openApp('notes') },
        { icon: '📋', t: 'VaultKanban Úkoly', fn: () => openApp('kanban') },
        { icon: '📅', t: 'Smart Calendar', fn: () => openApp('calendar') },
        { icon: '🎵', t: 'VaultBeats Audio Player', fn: () => openApp('music') },
        { icon: '🎬', t: 'VaultFlix Cinema', fn: () => openApp('cinema') },
        { icon: '🖼️', t: 'Photo Gallery', fn: () => openApp('gallery') },
        { icon: '💻', t: 'Code & Web Studio', fn: () => openApp('studio') },
        { icon: '🧰', t: 'Dev Toolkit', fn: () => openApp('toolkit') },
        { icon: '⌨️', t: 'Diagnostic Shell', fn: () => openApp('terminal') },
        { icon: '👥', t: 'Uživatelé & Tokeny', fn: () => openApp('admin') },
        { icon: '⚡', t: 'P2P WebRTC Desktop (60 FPS)', fn: () => openFrameApp('/rtc-pc', 'WebRTC Desktop') },
        { icon: '🤖', t: 'VaultGrid AI Studio', fn: () => openFrameApp('/ai', 'AI Studio') },
        { icon: '🔐', t: 'VaultPass Trezor hesel', fn: () => openFrameApp('/pass', 'VaultPass') },
        { icon: '🏪', t: 'VaultCommerce 2.0 (E-Shop)', fn: () => openFrameApp('/shop', 'E-Shop 2.0') },
        { icon: '🏭', t: 'Server Factory', fn: () => openFrameApp('/factory', 'Server Factory') },
        { icon: '🩺', t: 'Self-Healing Diagnostika', fn: () => openFrameApp('/diagnostics', 'Self-Healing') }
      ];
      OMNI = base.filter(x => !q || x.t.toLowerCase().includes(q));
      (BOOT.files || []).filter(f => !f.trashed && (!q || f.name.toLowerCase().includes(q))).slice(0, 6).forEach(f => {
        OMNI.push({ icon: '📄', t: f.name, fn: () => { if (typeof openQuickLook === 'function') openQuickLook(f.id); } });
      });
      OMNI_I = 0;
      document.getElementById('hx-omni-list').innerHTML = OMNI.map((it, i) =>
        `<div class="hx-omni-row ${i===0?'sel':''}" onclick="runOmni(${i})"><span>${it.icon} <strong>${esc(it.t)}</strong></span><span class="hx-kbd">Enter</span></div>`
      ).join('');
    }

    function omniKey(e) {
      if (e.key === 'ArrowDown') { e.preventDefault(); OMNI_I = (OMNI_I + 1) % Math.max(1, OMNI.length); renderOmniSel(); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); OMNI_I = (OMNI_I - 1 + OMNI.length) % Math.max(1, OMNI.length); renderOmniSel(); }
      else if (e.key === 'Enter' && OMNI[OMNI_I]) { e.preventDefault(); runOmni(OMNI_I); }
    }
    function renderOmniSel() { document.querySelectorAll('.hx-omni-row').forEach((r, i) => r.classList.toggle('sel', i === OMNI_I)); }
    function runOmni(i) { const it = OMNI[i]; closeOmnibar(); if (it) it.fn(); }

    document.addEventListener('keydown', (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); openOmnibar(); return; }
      if (e.key === 'Escape') { closeOmnibar(); closeModal(); return; }
      if (e.code === 'Space' && ACTIVE_APP === 'vfs' && window.VFS_SEL_ID && !['INPUT','TEXTAREA'].includes(document.activeElement?.tagName)) {
        e.preventDefault(); if (typeof openQuickLook === 'function') openQuickLook(window.VFS_SEL_ID);
      }
    });

    __APPS_CORE_JS__
    __APPS_MEDIA_JS__

    // INICIALIZACE SYSTÉMU
    const th = localStorage.getItem('vg_hx_theme') || (BOOT.user && BOOT.user.theme) || 'obsidian';
    document.documentElement.setAttribute('data-theme', th);
    PREFS.sound_fx = localStorage.getItem('vg_hx_sound_fx') === '1';
    PREFS.reduce_motion = localStorage.getItem('vg_hx_reduce_motion') === '1';
    applyPrefs();
    const cu = document.getElementById('cc-user');
    if (cu) cu.textContent = (BOOT.user && BOOT.user.username) || 'admin';
    openApp('hub');
    startTelemetry();
    setInterval(() => {
      if (!window.VB_AUDIO || window.VB_AUDIO.paused) {
        updateIsland('● ' + new Date().toLocaleTimeString('cs-CZ', {hour:'2-digit', minute:'2-digit'}) + ' • ' + (BOOT.config?.node_id || 'master'), false);
      }
    }, 5000);
  </script>
</body>
</html>
"""

def register_os_v6_shell(app, ctx: Dict[str, Any]) -> None:
    return None
