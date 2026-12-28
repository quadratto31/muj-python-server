from typing import Dict, Any

HORIZON_SHELL_HTML = r"""<!DOCTYPE html>
<html lang="cs" data-theme="__THEME__">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link rel="manifest" href="/manifest.json">
  <title>__INSTANCE__ — VaultGrid Horizon v6.0</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
  <style>__OS_V6_CSS__</style>
</head>
<body>
  <div class="hx-ambient"></div>
  <div class="hx-grid-bg"></div>

  <div class="hx-os">
    <!-- LEVÝ MACOS / LOXONE DOCK -->
    <aside class="hx-dock">
      <div class="hx-dock-grp">
        <div class="hx-logo" onclick="openApp('hub')" title="__INSTANCE__">VG</div>
        <button class="hx-dock-btn active" id="dk-hub" data-tip="Loxone × Netflix Hub" onclick="openApp('hub')">🎛️</button>
        <button class="hx-dock-btn" id="dk-allapps" data-tip="Všechny aplikace (37+)" onclick="openApp('allapps')">⊞</button>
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
          <button class="hx-btn hx-btn-sm" onclick="openApp('allapps')">⊞ Všechny aplikace</button>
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

        <!-- KOMPLETNÍ LAUNCHPAD VŠECH 37+ PRODUKTŮ -->
        <section class="hx-view" id="v-allapps">
          <div class="hx-card-hd" style="margin-bottom:16px;">
            <div>
              <h2 style="margin:0; font-size:22px;">⊞ Všechny produkty & aplikace VaultGrid</h2>
              <div style="font-size:12.5px; color:var(--muted);">Kompletní ekosystém — vše se otevírá plynule uvnitř Horizon OS bez reloadu.</div>
            </div>
            <input class="hx-inp" id="allapps-q" placeholder="🔍 Filtrovat aplikace..." style="width:240px;" oninput="renderAllApps(this.value)">
          </div>
          <div id="allapps-container"></div>
        </section>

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

  <!-- PRAVÝ LOXONE CONTROL CENTER DRAWER -->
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
    <div class="hx-switch-row" onclick="togglePref('sound_fx')"><span>🔊 Micro-SFX Zvuky</span><div class="hx-sw" id="sw-sfx"></div></div>
    <div class="hx-switch-row" onclick="togglePref('reduce_motion')"><span>🔋 Šetřič pohybu</span><div class="hx-sw" id="sw-motion"></div></div>

    <div style="padding:12px; border-radius:14px; background:var(--bg-elev); border:1px solid var(--border); margin:14px 0;">
      <div style="display:flex; justify-content:space-between; font-size:11.5px; color:var(--muted);"><span>VFS Kapacita</span><strong id="sb-quota" class="mono">0 MB</strong></div>
      <div class="hx-meter"><div class="hx-meter-bar" id="sb-meter" style="width:4%;"></div></div>
      <div style="display:flex; justify-content:space-between; font-size:11px; color:var(--dim);"><span>V koši: <strong id="sb-trash-cnt">0</strong></span><span>Uživatel: <strong id="cc-user">admin</strong></span></div>
    </div>

    <div style="font-size:11px; font-weight:800; color:var(--dim); text-transform:uppercase; margin-bottom:8px;">Rychlé nástroje</div>
    <div style="display:grid; grid-template-columns:1fr 1fr; gap:6px; margin-bottom:14px;">
      <button class="hx-btn hx-btn-sm" onclick="toggleDrawer(); openApp('allapps')">⊞ Všechny appky</button>
      <button class="hx-btn hx-btn-sm" onclick="toggleDrawer(); openFrameApp('/byos', 'Core & BYOS')">🔗 BYOS</button>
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
      <input class="hx-omni-inp" id="hx-omni-inp" placeholder="Spustit jakoukoliv appku (všech 37+) nebo najít soubor..." oninput="onOmni(this.value)" onkeydown="omniKey(event)">
      <div class="hx-omni-list" id="hx-omni-list"></div>
    </div>
  </div>
  <div class="hx-toasts" id="hx-toasts"></div>

  <script>
    let BOOT = __BOOTSTRAP_JSON__;
    let ACTIVE_APP = 'hub';
    let PREFS = { sound_fx: false, reduce_motion: false };

    const ALL_PRODUCTS = [
      // 1. CLOUD, DATA & PRODUKTIVITA
      { cat: 'Cloud, Data & Produktivita', icon: '🎛️', t: 'Loxone × Netflix Hub', d: 'Hlavní přehled & kruhové budíky', type: 'app', target: 'hub', art: 'blue' },
      { cat: 'Cloud, Data & Produktivita', icon: '📁', t: 'VFS Explorer 5.0', d: 'Dual-Pane soubory & Quick-Look', type: 'app', target: 'vfs', art: 'blue' },
      { cat: 'Cloud, Data & Produktivita', icon: '📦', t: '4MB Delta Sync', d: 'Deduplikované nahrávání GB+ souborů', type: 'frame', target: '/delta', art: 'purple' },
      { cat: 'Cloud, Data & Produktivita', icon: '🌐', t: 'VaultSwarm P2P', d: 'Decentralizovaný cloud přátel (0 Kč)', type: 'frame', target: '/swarm', art: 'green' },
      { cat: 'Cloud, Data & Produktivita', icon: '⏳', t: 'WORM Time Machine', d: 'Anti-Ransomware časové snímky', type: 'frame', target: '/timemachine', art: 'green' },
      { cat: 'Cloud, Data & Produktivita', icon: '📝', t: 'VaultNotes Pro', d: 'Markdown Wiki & checklisty', type: 'app', target: 'notes', art: 'green' },
      { cat: 'Cloud, Data & Produktivita', icon: '📋', t: 'VaultKanban', d: 'Drag & Drop úkolová nástěnka', type: 'app', target: 'kanban', art: 'purple' },
      { cat: 'Cloud, Data & Produktivita', icon: '📅', t: 'Smart Calendar', d: 'Měsíční plánovač událostí', type: 'app', target: 'calendar', art: 'gold' },
      { cat: 'Cloud, Data & Produktivita', icon: '💻', t: 'Code & Web Studio', d: 'Live HTML/CSS/JS editor & náhled', type: 'app', target: 'studio', art: 'blue' },
      { cat: 'Cloud, Data & Produktivita', icon: '🧰', t: 'Dev Toolkit (8v1)', d: 'JSON, SHA-256, Base64, Hesla', type: 'app', target: 'toolkit', art: 'gold' },
      { cat: 'Cloud, Data & Produktivita', icon: '📸', t: 'Mobilní Fotky Mesh', d: 'SHA-256 deduplikace & účtenky', type: 'frame', target: '/photos', art: 'purple' },
      { cat: 'Cloud, Data & Produktivita', icon: '📱', t: 'VaultGrid Pocket PWA', d: 'Mobilní verze pro telefon', type: 'frame', target: '/pocket', art: 'blue' },

      // 2. PC, REMOTE, HARDWARE & SÍŤ
      { cat: 'PC, Remote, Hardware & Síť', icon: '⚡', t: 'P2P WebRTC Desktop', d: 'Přímé spojení 60 FPS bez serveru', type: 'frame', target: '/rtc-pc', art: 'blue' },
      { cat: 'PC, Remote, Hardware & Síť', icon: '🖥️', t: 'Moje PC 4.0', d: 'TeamViewer, WoL & disky C:\\ D:\\', type: 'frame', target: '/my-pc', art: 'green' },
      { cat: 'PC, Remote, Hardware & Síť', icon: '🎮', t: 'Cloud Gaming', d: 'Dotykový ovladač & Gamepad z mobilu', type: 'frame', target: '/gaming', art: 'red' },
      { cat: 'PC, Remote, Hardware & Síť', icon: '⚡', t: 'Universal Continuity', d: 'Mobil ↔ PC schránka & WarpBeam', type: 'frame', target: '/continuity', art: 'blue' },
      { cat: 'PC, Remote, Hardware & Síť', icon: '🆘', t: 'SOS Vzdálená Pomoc', d: 'Podpora jedním odkazem bez instalace', type: 'frame', target: '/sos', art: 'red' },
      { cat: 'PC, Remote, Hardware & Síť', icon: '🔗', t: 'Core 2.0 & BYOS', d: '1-Klik párování PC & vlastní pooly', type: 'frame', target: '/byos', art: 'blue' },
      { cat: 'PC, Remote, Hardware & Síť', icon: '🌐', t: 'Edge HTTPS Tunely', d: 'Reverzní tunely & RDP Mesh VPN', type: 'frame', target: '/tunnels', art: 'gold' },
      { cat: 'PC, Remote, Hardware & Síť', icon: '🐳', t: 'Docker App Store', d: '1-Klik nasazení aplikací', type: 'frame', target: '/apps', art: 'blue' },
      { cat: 'PC, Remote, Hardware & Síť', icon: '🤖', t: 'Arduino Hardware Hub', d: 'Servo, RGB maják & tlačítko', type: 'frame', target: '/hardware', art: 'green' },
      { cat: 'PC, Remote, Hardware & Síť', icon: '🪟', t: 'Klasický OS Desktop', d: 'Oknová pracovní plocha', type: 'frame', target: '/desktop', art: 'purple' },

      // 3. AI, MÉDIA, KINO & VR
      { cat: 'AI, Média, Kino & VR', icon: '🤖', t: 'VaultGrid AI Studio', d: 'Chat & LLM (Groq / lokální RAG)', type: 'frame', target: '/ai', art: 'blue' },
      { cat: 'AI, Média, Kino & VR', icon: '👁️', t: 'VaultAstra AI Kamera', d: 'AI vidění, učitel & kartičky', type: 'frame', target: '/astra', art: 'purple' },
      { cat: 'AI, Média, Kino & VR', icon: '✨', t: 'VaultGenie Prezentace', d: '1-Klik generátor prezentací', type: 'frame', target: '/genie', art: 'gold' },
      { cat: 'AI, Média, Kino & VR', icon: '🎵', t: 'VaultBeats Audio', d: 'Hudba na pozadí & vizualizér', type: 'app', target: 'music', art: 'green' },
      { cat: 'AI, Média, Kino & VR', icon: '🎬', t: 'VaultFlix Cinema (App)', d: 'Vestavěný přehrávač videí ze VFS', type: 'app', target: 'cinema', art: 'red' },
      { cat: 'AI, Média, Kino & VR', icon: '🍿', t: 'Cinema PRO & 3D Sál', d: 'Watch Party s přáteli & Ambilight', type: 'frame', target: '/cinema', art: 'red' },
      { cat: 'AI, Média, Kino & VR', icon: '📺', t: 'Smart TV Režim', d: '10-Foot filmové rozhraní pro ovladač', type: 'frame', target: '/tv', art: 'red' },
      { cat: 'AI, Média, Kino & VR', icon: '🎞️', t: 'Watch Party (Classic)', d: 'Synchronní kino místnost', type: 'frame', target: '/watch', art: 'red' },
      { cat: 'AI, Média, Kino & VR', icon: '🥽', t: 'Horizon Pro 3D VR OS', d: '3D prostorové brýle & MediaPipe ruce', type: 'frame', target: '/vr', art: 'purple' },
      { cat: 'AI, Média, Kino & VR', icon: '🖼️', t: 'Photo Gallery', d: 'Mřížka fotek & Lightbox', type: 'app', target: 'gallery', art: 'purple' },
      { cat: 'AI, Média, Kino & VR', icon: '🎥', t: 'VaultGrid Meet', d: 'Neomezené WebRTC videohovory', type: 'frame', target: '/meet', art: 'blue' },

      // 4. BYZNYS, FINANCE & MARKETING
      { cat: 'Byznys, Finance & Růst', icon: '🏪', t: 'VaultCommerce 2.0 (QR)', d: 'E-Shop ze VFS s 0% provize', type: 'frame', target: '/shop', art: 'gold' },
      { cat: 'Byznys, Finance & Růst', icon: '🛒', t: 'VaultStore (Classic)', d: 'Původní obchod & Stripe', type: 'frame', target: '/commerce', art: 'gold' },
      { cat: 'Byznys, Finance & Růst', icon: '💸', t: 'VaultSplit & Záruky', d: 'Účty s partou + QR & hlídač smluv', type: 'frame', target: '/split', art: 'green' },
      { cat: 'Byznys, Finance & Růst', icon: '🔗', t: 'VaultBio & Rezervace', d: 'Linktree + kalendář termínů', type: 'frame', target: '/bio-admin', art: 'blue' },
      { cat: 'Byznys, Finance & Růst', icon: '🤝', t: 'B2B Partners & White-Label', d: 'Provize pro servisy & firemní logo', type: 'frame', target: '/partners', art: 'purple' },
      { cat: 'Byznys, Finance & Růst', icon: '🎁', t: 'Pozvánky & Bonusy (+GB)', d: 'Referral systém & onboarding', type: 'frame', target: '/growth', art: 'green' },
      { cat: 'Byznys, Finance & Růst', icon: '🌟', t: 'Veřejný Portál (/welcome)', d: 'Kalkulačka úspor & registrace', type: 'ext', target: '/welcome', art: 'blue' },

      // 5. BEZPEČNOST, SYSTÉM & STAŽENÍ
      { cat: 'Bezpečnost, Systém & Stažení', icon: '🔐', t: 'VaultPass Trezor', d: 'AES-256-GCM hesla & dědictví', type: 'frame', target: '/pass', art: 'green' },
      { cat: 'Bezpečnost, Systém & Stažení', icon: '🛡️', t: 'Security Shield A+', d: 'WAF, IP ban & hlavičky', type: 'frame', target: '/security', art: 'green' },
      { cat: 'Bezpečnost, Systém & Stažení', icon: '🏭', t: 'Server Factory', d: 'Autonomní expedice uzlů flotily', type: 'frame', target: '/factory', art: 'blue' },
      { cat: 'Bezpečnost, Systém & Stažení', icon: '🩺', t: 'Self-Healing Diagnostika', d: 'Auto-opravy & Windows .reg patch', type: 'frame', target: '/diagnostics', art: 'gold' },
      { cat: 'Bezpečnost, Systém & Stažení', icon: '⌨️', t: 'Diagnostic Shell', d: 'Rychlá příkazová konzole', type: 'app', target: 'terminal', art: 'blue' },
      { cat: 'Bezpečnost, Systém & Stažení', icon: '👥', t: 'Uživatelé & API Tokeny', d: 'RBAC role & klíče pro agenty', type: 'app', target: 'admin', art: 'purple' },
      { cat: 'Bezpečnost, Systém & Stažení', icon: '📈', t: 'Status Portál', d: 'Veřejný stav dostupnosti', type: 'frame', target: '/status', art: 'green' },
      { cat: 'Bezpečnost, Systém & Stažení', icon: '📖', t: 'Centrum návodů', d: 'Dokumentace pro uživatele', type: 'frame', target: '/guides', art: 'blue' },
      { cat: 'Bezpečnost, Systém & Stažení', icon: '⬇️', t: 'Windows 11 Setup (.EXE)', d: 'Virtuální disk V:\\ & PC Agent', type: 'ext', target: '/api/agent/download-exe', art: 'blue' },
      { cat: 'Bezpečnost, Systém & Stažení', icon: '📱', t: 'Android & TV (.APK)', d: 'Mobilní & televizní aplikace', type: 'ext', target: '/api/agent/download-apk', art: 'green' },
      { cat: 'Cloud, Data & Produktivita', icon: '🧩', t: 'Mega Apps Suite (16 v 1)', d: 'Kalkulačka, Pomodoro, Excel, Whiteboard, Faktury, Rozpočet', type: 'frame', target: '/mega-apps', art: 'green' },
    ];

    function launchProduct(p) {
      if (p.type === 'app') openApp(p.target);
      else if (p.type === 'frame') openFrameApp(p.target, p.t);
      else window.open(p.target, '_blank');
    }

    function renderAllApps(q) {
      q = (q || '').trim().toLowerCase();
      const filtered = ALL_PRODUCTS.filter(p => !q || p.t.toLowerCase().includes(q) || p.d.toLowerCase().includes(q) || p.cat.toLowerCase().includes(q));
      const cats = [...new Set(filtered.map(p => p.cat))];
      const box = document.getElementById('allapps-container');
      if (!box) return;
      box.innerHTML = cats.map(c => {
        const items = filtered.filter(p => p.cat === c);
        return `<div class="lx-hd" style="margin-top:14px;"><div class="lx-title">${esc(c)} <span class="hx-pill">${items.length}</span></div></div>
          <div class="lx-grid" style="grid-template-columns:repeat(auto-fill,minmax(230px,1fr)); margin-bottom:14px;">
            ${items.map(p => {
              const idx = ALL_PRODUCTS.indexOf(p);
              return `<div class="lx-tile" onmousemove="hxSpot(event, this)" onclick="launchProduct(ALL_PRODUCTS[${idx}])" style="padding:14px 16px;">
                <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:6px;">
                  <span style="font-size:24px;">${p.icon}</span>
                  <span class="hx-pill ${p.type==='app'?'ok':(p.type==='frame'?'ac':'')}">${p.type==='app'?'NATIVE':(p.type==='frame'?'IN-OS':'EXT')}</span>
                </div>
                <strong style="font-size:13.5px; display:block;">${esc(p.t)}</strong>
                <div style="font-size:11.5px; color:var(--muted); margin-top:2px;">${esc(p.d)}</div>
              </div>`;
            }).join('')}
          </div>`;
      }).join('') || '<div class="hx-card" style="color:var(--dim);">Žádný produkt neodpovídá hledání.</div>';
    }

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
        o.type = 'sine'; o.frequency.value = 620; g.gain.value = 0.03;
        o.connect(g); g.connect(ac.destination); o.start(); o.stop(ac.currentTime + 0.04);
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

    function updateIsland(text, eqOn) {
      document.getElementById('island-txt').textContent = text;
      document.getElementById('island-eq').style.display = eqOn ? 'inline-flex' : 'none';
      document.getElementById('hx-island').classList.toggle('active', Boolean(eqOn));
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
      document.getElementById('sw-sfx').classList.toggle('on', PREFS.sound_fx);
      document.getElementById('sw-motion').classList.toggle('on', PREFS.reduce_motion);
    }

    function openApp(id) {
      playSfx();
      ACTIVE_APP = id;
      closeFrameApp(true);
      document.getElementById('hx-stage').classList.remove('frame-mode');
      document.querySelectorAll('.hx-view').forEach(v => v.classList.toggle('active', v.id === 'v-' + id));
      document.querySelectorAll('.hx-dock-btn').forEach(b => b.classList.toggle('active', b.id === 'dk-' + id));
      if (id === 'hub') renderHub();
      else if (id === 'allapps') renderAllApps(document.getElementById('allapps-q')?.value || '');
      else if (id === 'vfs') renderVfs();
      else if (id === 'notes') loadNotes();
      else if (id === 'kanban') loadKanban();
      else if (id === 'calendar') loadCalendar();
      else if (id === 'music' || id === 'cinema' || id === 'gallery') loadMedia();
      else if (id === 'studio') renderStSel();
      else if (id === 'admin') renderAdmin();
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
      document.getElementById('hx-frame').src = 'about:blank';
      document.getElementById('hx-stage').classList.remove('frame-mode');
      if (!silent) openApp('hub');
    }

    async function refreshBootstrap() {
      try {
        const r = await fetch('/api/bootstrap');
        if (r.ok) {
          BOOT = await r.json();
          renderHub();
          if (ACTIVE_APP === 'vfs') renderVfs();
          else if (ACTIVE_APP === 'admin') renderAdmin();
        }
      } catch (e) {}
    }

    function renderCcAudit() {
      document.getElementById('cc-audit').innerHTML = (BOOT.audit_logs || []).slice(0, 12).map(l =>
        `<div style="padding:5px 0; border-bottom:1px solid var(--border);"><strong>${esc(l.actor)}</strong>: ${esc(l.detail)}</div>`
      ).join('') || 'Žádné události.';
    }

    async function logout() { await fetch('/api/auth/logout', { method: 'POST' }); location.reload(); }

    function startTelemetry() {
      const apply = (p) => {
        const c = p.current || {}, db = p.db || {};
        document.getElementById('h-cpu').textContent = (c.cpu_pct ?? 0) + '%';
        document.getElementById('h-ram').textContent = (c.ram_pct ?? 0) + '%';
        document.getElementById('h-ram-sub').textContent = `${c.ram_used_mb||0}/${c.ram_total_mb||0} MB`;
        document.getElementById('h-peers').textContent = c.active_peers || 0;
        document.getElementById('h-net').textContent = `↓${c.net_rx_kb||0} ↑${c.net_tx_kb||0} KB/s`;
        document.getElementById('h-dbms').textContent = (db.query_ms ?? '-') + ' ms';
        document.getElementById('h-uptime').textContent = 'Uptime: ' + Math.floor((c.uptime_sec||0)/60) + 'm';
        setSvgGauge('g-cpu', c.cpu_pct || 0);
        setSvgGauge('g-ram', c.ram_pct || 0);
      };
      fetch('/api/telemetry/live').then(r => r.ok ? r.json() : null).then(d => { if (d) apply(d); }).catch(() => {});
      if (window.EventSource) {
        const es = new EventSource('/api/telemetry/stream');
        es.onmessage = (ev) => { try { apply(JSON.parse(ev.data)); } catch (e) {} };
      }
    }

    // OMNIBAR — VŠECH 37+ PRODUKTŮ + SOUBORY VFS
    let OMNI = [], OMNI_I = 0;
    function openOmnibar() { document.getElementById('hx-omni-bg').style.display = 'flex'; document.getElementById('hx-omni-inp').value = ''; onOmni(''); document.getElementById('hx-omni-inp').focus(); }
    function closeOmnibar() { document.getElementById('hx-omni-bg').style.display = 'none'; }
    function onOmni(q) {
      q = (q || '').trim().toLowerCase();
      OMNI = ALL_PRODUCTS.filter(p => !q || p.t.toLowerCase().includes(q) || p.d.toLowerCase().includes(q) || p.cat.toLowerCase().includes(q))
        .map(p => ({ icon: p.icon, t: p.t, d: p.d, fn: () => launchProduct(p) }));
      (BOOT.files || []).filter(f => !f.trashed && (!q || f.name.toLowerCase().includes(q))).slice(0, 6).forEach(f => {
        OMNI.push({ icon: fileIcon(f), t: f.name, d: 'Soubor VFS', fn: () => openQuickLook(f.id) });
      });
      OMNI = OMNI.slice(0, 18);
      OMNI_I = 0;
      document.getElementById('hx-omni-list').innerHTML = OMNI.map((it, i) =>
        `<div class="hx-omni-row ${i===0?'sel':''}" onclick="runOmni(${i})"><div>${it.icon} <strong>${esc(it.t)}</strong><div style="font-size:11px;color:var(--muted);">${esc(it.d||'')}</div></div><span class="hx-kbd">Enter</span></div>`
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
      if (e.code === 'Space' && ACTIVE_APP === 'vfs' && VFS_SEL_ID && !['INPUT','TEXTAREA'].includes(document.activeElement?.tagName)) {
        e.preventDefault(); openQuickLook(VFS_SEL_ID);
      }
    });

    __APPS_CORE_JS__
    __APPS_MEDIA_JS__

    const t = localStorage.getItem('vg_hx_theme') || (BOOT.user && BOOT.user.theme) || 'obsidian';
    document.documentElement.setAttribute('data-theme', t);
    PREFS.sound_fx = localStorage.getItem('vg_hx_sound_fx') === '1';
    PREFS.reduce_motion = localStorage.getItem('vg_hx_reduce_motion') === '1';
    applyPrefs();
    document.getElementById('cc-user').textContent = (BOOT.user && BOOT.user.username) || 'admin';
    fetch('/api/v6/favorites').then(r => r.ok ? r.json() : null).then(d => { if (d) VFS_FAVS = d.items || []; }).catch(() => {});
    openApp('hub');
    startTelemetry();
    setInterval(() => {
      if (VB_AUDIO.paused) updateIsland('● ' + new Date().toLocaleTimeString('cs-CZ', {hour:'2-digit', minute:'2-digit'}) + ' • ' + (BOOT.config?.node_id || 'master'), false);
    }, 5000);
  </script>
</body>
</html>
"""


def register_os_v6_shell(app, ctx: Dict[str, Any]) -> None:
    return None
