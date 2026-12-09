from typing import Dict, Any
from fastapi import Request, Response

REDESIGN_HEAD = r"""
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
<style id="vg-redesign-v2">
  body { font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important; }
  .app-layout { grid-template-columns: 256px 1fr !important; }
  @media (max-width: 980px) { .app-layout { grid-template-columns: 1fr !important; } }

  .sidebar {
    background: linear-gradient(180deg, #0b111e 0%, #070b12 100%) !important;
    border-right: 1px solid rgba(255,255,255,0.08) !important;
    padding: 18px 14px !important;
  }
  [data-theme="light"] .sidebar { background: #ffffff !important; border-right: 1px solid rgba(15,23,42,0.08) !important; }

  .vg-hub-btn {
    display: flex; align-items: center; gap: 11px; padding: 10px 12px; border-radius: 11px;
    color: var(--muted); font-size: 13.5px; font-weight: 600; cursor: pointer;
    margin-bottom: 4px; border: 1px solid transparent; transition: all 0.15s ease;
  }
  .vg-hub-btn:hover { background: rgba(255,255,255,0.05); color: var(--text); }
  .vg-hub-btn.active {
    background: linear-gradient(90deg, rgba(56,189,248,0.18), rgba(99,102,241,0.08));
    color: #fff; border-color: rgba(56,189,248,0.45);
    box-shadow: inset 3px 0 0 var(--accent);
  }
  [data-theme="light"] .vg-hub-btn.active { color: #0f172a; }
  .vg-hub-ic { font-size: 16px; width: 22px; text-align: center; }

  .topbar {
    background: rgba(11,17,30,0.88) !important; backdrop-filter: blur(22px) !important;
    border-bottom: 1px solid rgba(255,255,255,0.08) !important;
    padding: 12px 24px !important;
  }
  [data-theme="light"] .topbar { background: rgba(255,255,255,0.92) !important; }

  .vg-subtabs {
    display: flex; gap: 6px; flex-wrap: wrap; align-items: center;
    padding: 8px; margin-bottom: 18px; border-radius: 14px;
    background: var(--bg-card); border: 1px solid var(--border);
  }
  .vg-subtab {
    padding: 7px 13px; border-radius: 9px; font-size: 12.5px; font-weight: 600;
    color: var(--muted); cursor: pointer; text-decoration: none; border: 1px solid transparent;
    transition: 0.14s; display: inline-flex; align-items: center; gap: 6px;
  }
  .vg-subtab:hover { background: var(--hover); color: var(--text); }
  .vg-subtab.active { background: rgba(56,189,248,0.16); color: var(--accent); border-color: rgba(56,189,248,0.38); }

  .panel, .kpi-card, .vfs-card {
    border-radius: 16px !important; border: 1px solid rgba(255,255,255,0.085) !important;
    box-shadow: 0 12px 30px rgba(0,0,0,0.22) !important;
  }
  .vg-help-tip {
    display: flex; align-items: center; justify-content: space-between; gap: 12px;
    padding: 12px 16px; border-radius: 12px; margin-bottom: 16px;
    background: rgba(56,189,248,0.08); border-left: 3px solid var(--accent);
    font-size: 13px; color: var(--muted);
  }
  .vg-help-tip strong { color: var(--text); }
  .vg-onboard {
    background: linear-gradient(135deg, rgba(56,189,248,0.12), rgba(99,102,241,0.10));
    border: 1px solid rgba(56,189,248,0.35); border-radius: 16px; padding: 18px 20px; margin-bottom: 18px;
  }
  .vg-onboard-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 10px; margin-top: 12px; }
  .vg-step-card {
    background: rgba(7,11,18,0.6); border: 1px solid rgba(255,255,255,0.09);
    border-radius: 12px; padding: 13px; cursor: pointer; text-decoration: none; color: var(--text); display: block; transition: 0.14s;
  }
  .vg-step-card:hover { border-color: var(--accent); transform: translateY(-2px); }
</style>
"""

REDESIGN_SCRIPT = r"""
<script>
document.addEventListener('DOMContentLoaded', function() {
  // 1. VYČISTÍ HORNÍ LIŠTU (konec 10 duplicitních tlačítek!)
  const userPill = document.getElementById('ui-user-pill');
  if (userPill && userPill.parentElement) {
    const rightBar = userPill.parentElement;
    rightBar.innerHTML = '';
    rightBar.appendChild(userPill);
    rightBar.insertAdjacentHTML('beforeend', `
      <a class="btn btn-sm btn-primary" href="/desktop" title="Pohyblivá okna a Dock">✨ OS Desktop</a>
      <a class="btn btn-sm" href="https://vaultgrid-pocket.onrender.com" target="_blank" title="Mobilní PWA aplikace">📱 Pocket App</a>
      <a class="btn btn-sm" href="/my-pc" title="TeamViewer a disky PC">🖥️ Moje PC</a>
      <a class="btn btn-sm btn-ok" href="/api/agent/download-exe" title="Windows 11 Agent & Disk V:\\">⬇️ .EXE</a>
      <a class="btn btn-sm" href="/astra" title="AI Kamera Učitel & Kartičky">🧠 Astra AI</a>
      <a class="btn btn-sm" href="/genie" title="Generátor prezentací">🎨 Prezentace</a>
      <a class="btn btn-sm" href="/tv" title="Smart TV Kino">📺 TV</a>
      <a class="btn btn-sm btn-primary" href="/vr" title="Horizon VR OS Ultra">🥽 VR OS</a>
      <a class="btn btn-sm" href="/vr-remote" title="Ovládání VR z mobilu">🎛️ VR Ovladač</a>
  }

  // 2. ZREDUKUJE 26 POLOŽEK LEVÉHO MENU NA 6 PŘEHLEDNÝCH HUBŮ
  const HUBS = [
    {
      id: 'home', icon: '🏠', label: 'Přehled',
      tabs: [
        { type: 'view', target: 'dashboard', label: 'Systémový přehled' },
        { type: 'link', href: '/desktop', label: '✨ Otevřít OS Desktop' },
        { type: 'link', href: '/pocket', label: '📱 Pocket Režim' },
        { type: 'link', href: '/guides', label: '📖 Návody & Start' }
      ]
    },
    {
      id: 'files', icon: '📁', label: 'Soubory & AI',
      tabs: [
        { type: 'view', target: 'files', label: 'Správce souborů (VFS)' },
        { type: 'view', target: 'vaultdocs', label: 'VaultDocs (Poznámky)' },
        { type: 'view', target: 'vaultai', label: '🤖 VaultAI Asistent' },
        { type: 'view', target: 'trash', label: 'Koš obnovení' }
      ]
    },
    {
      id: 'pc', icon: '🖥️', label: 'Moje PC & Síť',
      tabs: [
        { type: 'link', href: '/my-pc', label: '🖱️ TeamViewer & Wake-on-LAN' },
        { type: 'link', href: '/tunnels', label: '🌐 Edge Tunely & Mesh VPN' },
        { type: 'view', target: 'pools', label: 'Storage Pools & RAID-1' },
        { type: 'view', target: 'webdav', label: 'Disk V:\\ & WebDAV Z:\\' },
        { type: 'view', target: 'vaultsync', label: 'Win11 .EXE Agent' },
        { type: 'view', target: 'warpdrop', label: 'WarpDrop P2P' },
        { type: 'view', target: 'leecher', label: 'URL Cloud Stahovač' }
      ]
    },
    {
      id: 'media', icon: '🎬', label: 'Média, Web & Škola',
      tabs: [
        { type: 'view', target: 'vaultflix', label: 'VaultFlix Cinema' },
        { type: 'view', target: 'vaultbeats', label: 'VaultBeats Hi-Fi' },
        { type: 'view', target: 'gallery', label: 'Foto Galerie' },
        { type: 'link', href: '/photos', label: '📸 Mobilní záloha fotek' },
        { type: 'view', target: 'studio', label: 'Code Studio & VaultSites' },
        { type: 'view', target: 'school', label: '🎓 NXT School' }
      ]
    },
    {
      id: 'sec', icon: '🛡️', label: 'Zálohy & Bezpečnost',
      tabs: [
        { type: 'view', target: 'vaultdrop', label: 'VaultDrop Sdílení' },
        { type: 'view', target: 'vaultbackup', label: 'Zálohy & WORM Shield' },
        { type: 'view', target: 'vaultrules', label: 'VaultRules Automatizace' },
        { type: 'view', target: 'apitokens', label: 'REST API & Tokeny' },
        { type: 'view', target: 'users', label: 'Uživatelé, Kvóty & 2FA' },
        { type: 'view', target: 'audit', label: 'Audit Log' },
        { type: 'view', target: 'maintenance', label: 'Údržba' }
      ]
    },
    {
      id: 'sys', icon: '⚙️', label: 'Systém & Flotila',
      tabs: [
        { type: 'view', target: 'fleet', label: 'UniFi Fleet Control', masterOnly: true },
        { type: 'view', target: 'vaultchat', label: 'VaultChat' },
        { type: 'view', target: 'terminal', label: 'Root Konzole' },
        { type: 'view', target: 'plans', label: 'Edice (Free Beta)' },
        { type: 'view', target: 'settings', label: 'Nastavení & White-Label' }
      ]
    }
  ];

  const sidebar = document.querySelector('.sidebar > div:first-child');
  if (sidebar) {
    const brandHeader = sidebar.firstElementChild;
    const treeTitle = Array.from(sidebar.querySelectorAll('.sec-title')).find(e => e.textContent.includes('Strom'));
    const treeBox = document.getElementById('folder-tree');

    // Vyčistí starých 26 položek a vloží 6 čistých Hubů
    Array.from(sidebar.children).forEach(ch => {
      if (ch !== brandHeader && ch !== treeTitle && ch !== treeBox) ch.remove();
    });

    const hubBox = document.createElement('div');
    hubBox.id = 'vg-hub-nav';
    hubBox.style.marginTop = '14px';
    hubBox.innerHTML = HUBS.map(h => `
      <div class="vg-hub-btn ${h.id==='home'?'active':''}" id="hub-btn-${h.id}" onclick="selectHub('${h.id}')">
        <span class="vg-hub-ic">${h.icon}</span>
        <span>${h.label}</span>
      </div>
    `).join('');

    if (treeTitle) sidebar.insertBefore(hubBox, treeTitle);
    else sidebar.appendChild(hubBox);
  }

  // Vytvoří kontejner pro horizontální pod-záložky nad obsahem
  const ws = document.querySelector('.workspace');
  let subBar = document.getElementById('vg-subtabs');
  if (ws && !subBar) {
    subBar = document.createElement('div');
    subBar.id = 'vg-subtabs';
    subBar.className = 'vg-subtabs';
    ws.prepend(subBar);
  }

  function renderSubtabs(hubId, activeView) {
    if (!subBar) return;
    const hub = HUBS.find(h => h.id === hubId) || HUBS[0];
    const isMaster = (window.BOOT && BOOT.config && (BOOT.config.is_master || String((BOOT.user||{}).role).toUpperCase() === 'SUPERADMIN'));
    subBar.innerHTML = hub.tabs.filter(t => !t.masterOnly || isMaster).map(t => {
      if (t.type === 'link') {
        return `<a class="vg-subtab" href="${t.href}">${t.label} ↗</a>`;
      }
      return `<div class="vg-subtab ${t.target===activeView?'active':''}" onclick="goView('${t.target}')">${t.label}</div>`;
    }).join('');
  }

  window.selectHub = function(hubId) {
    const hub = HUBS.find(h => h.id === hubId) || HUBS[0];
    const firstView = hub.tabs.find(t => t.type === 'view');
    if (firstView) window.goView(firstView.target);
    else renderSubtabs(hubId, '');
  };

  // Přepíše goView tak, aby vždy synchronizovalo Hub + Subtabs
  const origGoView = window.goView;
  window.goView = function(v) {
    if (typeof origGoView === 'function') origGoView(v);
    const ownerHub = HUBS.find(h => h.tabs.some(t => t.type === 'view' && t.target === v)) || HUBS[0];
    document.querySelectorAll('.vg-hub-btn').forEach(b => b.classList.toggle('active', b.id === 'hub-btn-' + ownerHub.id));
    renderSubtabs(ownerHub.id, v);
  };
  renderSubtabs('home', 'dashboard');

  // 3. PŘEPNE CENÍK UVNITŘ SYSTÉMU NA "BETA ZDARMA (0 Kč)" + CUSTOM
  const origRenderPlans = window.renderPlans;
  window.renderPlans = function() {
    if (typeof origRenderPlans === 'function') origRenderPlans();
    const pg = document.getElementById('plans-grid');
    if (!pg) return;
    pg.querySelectorAll('.pill:not(.pill-ok)').forEach(p => {
      p.textContent = p.textContent.includes('Individu') ? 'Custom na míru' : '0 Kč (Beta Zdarma)';
    });
  };
  if (typeof window.renderPlans === 'function') window.renderPlans();

  // 4. RYCHLÝ START + VYSVĚTLIVKY DO SEKCÍ
  const dash = document.getElementById('v-dashboard');
  if (dash && !document.getElementById('vg-onboard-box') && localStorage.getItem('vg_hide_onboard') !== '1') {
    const ob = document.createElement('div');
    ob.id = 'vg-onboard-box'; ob.className = 'vg-onboard';
    ob.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:center; gap:10px;">
        <div><strong style="font-size:15px;">🚀 Rychlý start VaultGrid OS (Vše v Beta režimu ZDARMA)</strong><div style="font-size:12.5px; color:var(--muted);">4 jednoduché kroky, jak propojit cloud, váš počítač a mobil.</div></div>
        <button class="btn btn-sm" onclick="localStorage.setItem('vg_hide_onboard','1'); document.getElementById('vg-onboard-box').remove();">Skrýt ✕</button>
      </div>
      <div class="vg-onboard-grid">
        <a class="vg-step-card" href="/api/agent/download-exe"><strong>1. Stáhněte PC Agenta (.EXE)</strong><div style="font-size:11.8px; color:var(--muted); margin-top:4px;">Virtuální disk V:\\ (0 MB SSD), TeamViewer i zálohy.</div></a>
        <div class="vg-step-card" onclick="goView('apitokens')"><strong>2. Vložte API Token</strong><div style="font-size:11.8px; color:var(--muted); margin-top:4px;">Vygenerujte token a vložte ho do VaultGrid-Agent.exe.</div></a></div>
        <a class="vg-step-card" href="/my-pc"><strong>3. Ovládejte PC z mobilu</strong><div style="font-size:11.8px; color:var(--muted); margin-top:4px;">Klikání myší, klávesnice, disky C:\\ D:\\ i Wake-on-LAN.</div></a>
        <a class="vg-step-card" href="https://vaultgrid-pocket.onrender.com" target="_blank"><strong>4. Mobilní Pocket App</strong><div style="font-size:11.8px; color:var(--muted); margin-top:4px;">Otevřete VaultGrid Pocket PWA přímo v telefonu.</div></a>
      </div>`;
    const kpi = dash.querySelector('.kpi-grid');
    if (kpi) dash.insertBefore(ob, kpi); else dash.prepend(ob);
  }

  const TIPS = {
    'v-files': ['Správce souborů (VFS)', 'Soubory nad 20 MB nahrávejte v první záložce (50GB+ Chunked Engine). Pravým tlačítkem nastavíte sdílení, štítky a PIN trezor.'],
    'v-pools': ['Multi-Pool & Cloud RAID-1', 'Připojte více Hugging Face datasetů (až 7 TB). Zapnutím RAID-1 pro složku se každý soubor zrcadlí do dvou poolů zároveň.'],
    'v-warpdrop': ['WarpDrop P2P (AirDrop)', 'Přímý přenos mezi mobilem a PC přes WebRTC bez ukládání na server.'],
    'v-vaultbackup': ['WORM Ransomware Shield', 'Zálohy se zapnutým WORM zámkem nelze 14 dní smazat ani s admin heslem.'],
    'v-fleet': ['UniFi Fleet Control 2.0', 'Centrální řízení všech klientských serverů, nasazování nových uzlů na Render a dohled chyb.']
  };
  Object.entries(TIPS).forEach(([vid, [t, d]]) => {
    const sec = document.getElementById(vid);
    if (sec && !sec.querySelector('.vg-help-tip')) {
      const tip = document.createElement('div'); tip.className = 'vg-help-tip';
      tip.innerHTML = `<div><strong>💡 ${t}:</strong> ${d}</div><a href="/guides" class="btn btn-sm">Návod</a>`;
      sec.prepend(tip);
    }
  });
});
</script>
"""


def register_nav_injector(app, ctx: Dict[str, Any]) -> None:
    @app.middleware("http")
    async def vg_redesign_middleware(request: Request, call_next):
        response = await call_next(request)
        # Povolí volání z externí Pocket PWA aplikace (vaultgrid-pocket.onrender.com)
        origin = request.headers.get("origin", "")
        if "vaultgrid-pocket" in origin or "netlify.app" in origin:
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Access-Control-Allow-Credentials"] = "true"

        if request.url.path == "/" and "text/html" in (response.headers.get("content-type") or ""):
            body = b"".join([chunk async for chunk in response.body_iterator])
            txt = body.decode("utf-8", errors="ignore")
            if "vg-redesign-v2" not in txt and "</head>" in txt:
                txt = txt.replace("</head>", REDESIGN_HEAD + "\n</head>", 1)
            if "vg-hub-nav" not in txt and "</body>" in txt:
                txt = txt.replace("</body>", REDESIGN_SCRIPT + "\n</body>", 1)
            headers = {k: v for k, v in response.headers.items() if k.lower() != "content-length"}
            return Response(content=txt.encode("utf-8"), status_code=response.status_code, headers=headers, media_type="text/html")
        return response
