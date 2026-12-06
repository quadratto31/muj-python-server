from typing import Dict, Any
from fastapi import Request, Response

PRO_UI_HEAD = r"""
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
<style id="vg-pro-design">
  body {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif !important;
    letter-spacing: -0.01em;
  }
  .sidebar {
    background: linear-gradient(180deg, rgba(12,18,30,0.98), rgba(7,11,18,0.99)) !important;
    border-right: 1px solid rgba(255,255,255,0.08) !important;
    scrollbar-width: thin;
  }
  [data-theme="light"] .sidebar {
    background: #ffffff !important;
    border-right: 1px solid rgba(15,23,42,0.09) !important;
  }
  .nav-btn {
    border-radius: 10px !important;
    padding: 8px 11px !important;
    transition: all 0.16s ease !important;
  }
  .nav-btn.active {
    background: linear-gradient(90deg, rgba(56,189,248,0.18), rgba(99,102,241,0.08)) !important;
    border-color: rgba(56,189,248,0.45) !important;
    box-shadow: inset 3px 0 0 var(--accent);
  }
  .topbar {
    backdrop-filter: blur(20px) !important;
    background: rgba(12,18,30,0.84) !important;
    border-bottom: 1px solid rgba(255,255,255,0.08) !important;
    padding: 11px 22px !important;
  }
  [data-theme="light"] .topbar {
    background: rgba(255,255,255,0.88) !important;
  }
  .panel, .kpi-card, .vfs-card, .media-card {
    border-radius: 15px !important;
    border: 1px solid rgba(255,255,255,0.085) !important;
    box-shadow: 0 10px 28px rgba(0,0,0,0.22) !important;
    transition: transform 0.15s ease, border-color 0.15s ease !important;
  }
  [data-theme="light"] .panel, [data-theme="light"] .kpi-card, [data-theme="light"] .vfs-card {
    border: 1px solid rgba(15,23,42,0.08) !important;
    box-shadow: 0 6px 20px rgba(15,23,42,0.05) !important;
  }
  .kpi-card:hover, .vfs-card:hover {
    border-color: rgba(56,189,248,0.42) !important;
    transform: translateY(-1px);
  }
  .vg-mode-bar {
    display: flex; align-items: center; gap: 6px; flex-wrap: wrap;
    background: rgba(255,255,255,0.04); padding: 4px; border-radius: 11px;
    border: 1px solid rgba(255,255,255,0.08);
  }
  [data-theme="light"] .vg-mode-bar {
    background: rgba(15,23,42,0.04); border-color: rgba(15,23,42,0.08);
  }
  .vg-mode-pill {
    display: inline-flex; align-items: center; gap: 5px;
    padding: 5px 10px; border-radius: 8px; font-size: 12px; font-weight: 600;
    color: var(--text); text-decoration: none; transition: 0.14s;
  }
  .vg-mode-pill:hover { background: rgba(56,189,248,0.16); color: var(--accent); }
  .vg-mode-pill.hi { background: linear-gradient(135deg, var(--accent), #4f46e5); color: #fff; }
  .vg-mode-pill.hi:hover { filter: brightness(1.1); color: #fff; }

  .vg-onboard {
    background: linear-gradient(135deg, rgba(56,189,248,0.12), rgba(99,102,241,0.10));
    border: 1px solid rgba(56,189,248,0.35); border-radius: 16px; padding: 18px 20px;
    margin-bottom: 18px;
  }
  .vg-onboard-grid {
    display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 10px; margin-top: 12px;
  }
  .vg-step-card {
    background: rgba(7,11,18,0.55); border: 1px solid rgba(255,255,255,0.09);
    border-radius: 12px; padding: 12px; cursor: pointer; transition: 0.14s;
    text-decoration: none; color: var(--text); display: block;
  }
  [data-theme="light"] .vg-step-card { background: rgba(255,255,255,0.8); border-color: rgba(15,23,42,0.08); }
  .vg-step-card:hover { border-color: var(--accent); transform: translateY(-2px); }

  .vg-help-tip {
    display: flex; align-items: center; justify-content: space-between; gap: 12px;
    padding: 11px 15px; border-radius: 11px; margin-bottom: 14px;
    background: rgba(56,189,248,0.08); border-left: 3px solid var(--accent);
    font-size: 12.8px; color: var(--muted);
  }
  .vg-help-tip strong { color: var(--text); }
</style>
"""

PRO_UI_SCRIPT = r"""
<script>
document.addEventListener('DOMContentLoaded', function() {
  // 1. Onboarding Rychlý start na Dashboardu
  const dash = document.getElementById('v-dashboard');
  if (dash && !document.getElementById('vg-onboard-box') && localStorage.getItem('vg_hide_onboard') !== '1') {
    const ob = document.createElement('div');
    ob.id = 'vg-onboard-box';
    ob.className = 'vg-onboard';
    ob.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:center; gap:10px;">
        <div>
          <strong style="font-size:15px;">🚀 Rychlý start VaultGrid OS (4 kroky k plné síle)</strong>
          <div style="font-size:12.5px; color:var(--muted); margin-top:2px;">Přehledný průvodce, jak propojit cloud, domácí PC, mobil a zabezpečení.</div>
        </div>
        <button class="btn btn-sm" onclick="localStorage.setItem('vg_hide_onboard','1'); document.getElementById('vg-onboard-box').remove();">Skrýt ✕</button>
      </div>
      <div class="vg-onboard-grid">
        <a class="vg-step-card" href="/api/agent/download-exe">
          <strong>1. Stáhněte PC Agenta (.EXE)</strong>
          <div style="font-size:11.8px; color:var(--muted); margin-top:4px;">Připojí Virtuální disk V:\\ (0 MB SSD), TeamViewer i zálohy.</div>
        </a>
        <div class="vg-step-card" onclick="goView('apitokens')">
          <strong>2. Zkopírujte API Token</strong>
          <div style="font-size:11.8px; color:var(--muted); margin-top:4px;">Vložte ho do VaultGrid-Agent.exe na Windows 11.</div>
        </div>
        <a class="vg-step-card" href="/my-pc">
          <strong>3. Ovládejte PC z mobilu</strong>
          <div style="font-size:11.8px; color:var(--muted); margin-top:4px;">TeamViewer myš/klávesnice, zapnutí přes Wake-on-LAN a disky.</div>
        </a>
        <a class="vg-step-card" href="/guides">
          <strong>4. Kompletní Návody & Tipy</strong>
          <div style="font-size:11.8px; color:var(--muted); margin-top:4px;">Edge Tunely /t/..., Zero-Trust VPN, 2FA a WORM ochrana.</div>
        </a>
      </div>
    `;
    const kpi = dash.querySelector('.kpi-grid');
    if (kpi) dash.insertBefore(ob, kpi);
    else dash.prepend(ob);
  }

  // 2. Srozumitelné vysvětlivky do jednotlivých sekcí systému
  const TIPS = {
    'v-files': ['Správce souborů (VFS)', 'Soubory nad 20 MB nahrávejte v první záložce (50GB+ Chunked Engine). Pravým tlačítkem na položku nastavíte sdílení, štítky a PIN trezor.'],
    'v-pools': ['Multi-Pool & Cloud RAID-1', 'Připojte více Hugging Face datasetů (až 7 TB). Zapnutím RAID-1 pro složku se každý soubor automaticky zrcadlí do dvou poolů zároveň.'],
    'v-warpdrop': ['WarpDrop P2P (AirDrop)', 'Přímý přenos mezi mobilem a PC přes lokální síť/WebRTC bez ukládání na server a bez limitu velikosti.'],
    'v-webdav': ['WebDAV Síťový disk Z:\\', 'Pro nejvyšší rychlost a 0 MB zabraného SSD doporučujeme stáhnout VaultGrid-Agent.exe a zapnout Virtuální disk V:\\.'],
    'v-vaultbackup': ['WORM Ransomware Shield', 'Zálohy se zapnutým WORM zámkem nelze 14 dní smazat ani s administrátorským heslem — 100% ochrana před zašifrováním dat.'],
    'v-vaultrules': ['Automatizace VaultRules', 'Nastavte pravidla (např. všechny .mp4 automaticky přesunout do /Média & Filmy a přidat štítek #video).'],
    'v-fleet': ['UniFi Fleet Control 2.0', 'Centrální řízení všech zákaznických serverů. Nový uzel se automaticky nasadí na Render přes Render API a spustí /setup průvodce.'],
    'v-users': ['Izolovaní uživatelé & 2FA', 'Účty jsou přísně izolované pro tento uzel (NODE_ID). Doporučujeme zapnout 2FA (Google/Microsoft Authenticator) pro všechny správce.']
  };

  Object.entries(TIPS).forEach(([vid, [title, desc]]) => {
    const sec = document.getElementById(vid);
    if (!sec || sec.querySelector('.vg-help-tip')) return;
    const tip = document.createElement('div');
    tip.className = 'vg-help-tip';
    tip.innerHTML = `<div><strong>💡 ${title}:</strong> ${desc}</div><a href="/guides" class="btn btn-sm" style="flex-shrink:0;">Návod</a>`;
    sec.prepend(tip);
  });
});
</script>
"""


def register_nav_injector(app, ctx: Dict[str, Any]) -> None:
    MODE_BAR = (
        '<div class="vg-mode-bar">'
        '<a class="vg-mode-pill hi" href="/desktop" title="Pohyblivá okna a Dock">✨ OS Desktop</a>'
        '<a class="vg-mode-pill" href="/pocket" title="Mobilní přehled">📱 Pocket</a>'
        '<a class="vg-mode-pill" href="/my-pc" title="TeamViewer, disky PC a Wake-on-LAN">🖥️ Moje PC</a>'
        '<a class="vg-mode-pill" href="/photos" title="Záloha fotek a Mesh přenos">📸 Fotky</a>'
        '<a class="vg-mode-pill" href="/tunnels" title="Edge Tunely a Zero-Trust VPN">🌐 Tunely</a>'
        '<a class="vg-mode-pill" href="/guides" title="Podrobné návody krok za krokem">📖 Návody</a>'
        '<a class="vg-mode-pill" href="/status" target="_blank" title="Veřejný stav serverů">🟢 Status</a>'
        '<a class="vg-mode-pill hi" href="/api/agent/download-exe" title="Windows 11 Agent & Disk V:\\">⬇️ .EXE</a>'
        '</div>'
    )

    @app.middleware("http")
    async def vg_inject_pro_design(request: Request, call_next):
        response = await call_next(request)
        if request.url.path == "/" and "text/html" in (response.headers.get("content-type") or ""):
            body = b"".join([chunk async for chunk in response.body_iterator])
            txt = body.decode("utf-8", errors="ignore")

            if "vg-pro-design" not in txt and "</head>" in txt:
                txt = txt.replace("</head>", PRO_UI_HEAD + "\n</head>", 1)

            # Vloží sjednocenou lištu režimů do topbaru (a schová případné starší rozházené odkazy)
            anchor = '<button class="btn btn-sm" onclick="goView(\'vaultai\')">'
            if anchor in txt and "vg-mode-bar" not in txt:
                txt = txt.replace(anchor, MODE_BAR + anchor, 1)

            if "vg-onboard-box" not in txt and "</body>" in txt:
                txt = txt.replace("</body>", PRO_UI_SCRIPT + "\n</body>", 1)

            headers = {k: v for k, v in response.headers.items() if k.lower() != "content-length"}
            return Response(content=txt.encode("utf-8"), status_code=response.status_code, headers=headers, media_type="text/html")
        return response
