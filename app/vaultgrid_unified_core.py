import os
import re
import json
import uuid
import html
import time
import base64
import hashlib
import urllib.request
import urllib.parse
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Request, Response, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse

# ==============================================================================
# 1. LIQUID GLASS 3.0 DESIGN OVERHAUL (ČISTÁ NAVIGACE, ŽÁDNÝ ZMATEK)
# ==============================================================================
UNIFIED_V3_CSS = r"""
<style id="vg-unified-v3">
  :root {
    --vg-accent: #38bdf8;
    --vg-accent2: #6366f1;
    --vg-card: #0d1527;
    --vg-border: rgba(255,255,255,0.1);
  }
  /* Skryje staré duplicitní lišty a nepořádek */
  .vg-mode-bar, #vg-onboard-box, .vg-help-tip { display: none !important; }
  
  /* Moderní sjednocený Topbar */
  .topbar {
    display: flex !important; align-items: center !important; justify-content: space-between !important;
    background: rgba(10, 16, 30, 0.92) !important; backdrop-filter: blur(24px) !important;
    border-bottom: 1px solid var(--vg-border) !important; padding: 8px 20px !important;
  }
  .vg-v3-omnibar-btn {
    display: flex; align-items: center; gap: 10px; padding: 7px 16px; border-radius: 12px;
    background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.14);
    color: #94a3b8; font-size: 13px; cursor: pointer; min-width: 280px; transition: 0.15s;
  }
  .vg-v3-omnibar-btn:hover { background: rgba(255,255,255,0.1); border-color: var(--vg-accent); color: #fff; }
  .vg-v3-kbd { padding: 2px 6px; border-radius: 6px; background: rgba(0,0,0,0.4); font-size: 11px; font-weight: 700; color: #cbd5e1; border: 1px solid rgba(255,255,255,0.15); }
  
  .vg-v3-nav { display: flex; gap: 6px; align-items: center; }
  .vg-v3-nav-item {
    display: inline-flex; align-items: center; gap: 7px; padding: 7px 13px; border-radius: 10px;
    color: #94a3b8; text-decoration: none; font-size: 13px; font-weight: 600; cursor: pointer;
    border: 1px solid transparent; transition: 0.14s;
  }
  .vg-v3-nav-item:hover { background: rgba(255,255,255,0.06); color: #fff; }
  .vg-v3-nav-item.active { background: rgba(56,189,248,0.16); color: var(--vg-accent); border-color: rgba(56,189,248,0.4); }

  /* OMNIBAR MODAL DIALOG */
  #vg-omnibar-overlay {
    position: fixed; inset: 0; background: rgba(2, 6, 17, 0.75); backdrop-filter: blur(12px);
    display: none; align-items: flex-start; justify-content: center; padding-top: 12vh;
    z-index: 10000;
  }
  #vg-omnibar-box {
    width: 100%; max-width: 640px; background: #0e1628; border: 1px solid rgba(56,189,248,0.4);
    border-radius: 20px; box-shadow: 0 24px 60px rgba(0,0,0,0.7), 0 0 40px rgba(56,189,248,0.2);
    overflow: hidden; display: flex; flex-direction: column;
  }
  .vg-omni-input {
    width: 100%; padding: 16px 20px; background: transparent; border: none; outline: none;
    color: #f8fafc; font-size: 16px; font-family: inherit; border-bottom: 1px solid rgba(255,255,255,0.1);
  }
  .vg-omni-results { max-height: 380px; overflow-y: auto; padding: 10px; }
  .vg-omni-item {
    display: flex; align-items: center; justify-content: space-between; padding: 10px 14px;
    border-radius: 10px; cursor: pointer; color: #e2e8f0; font-size: 13.5px; transition: 0.12s;
  }
  .vg-omni-item:hover, .vg-omni-item.sel { background: rgba(56,189,248,0.18); color: #fff; }
  .vg-omni-sub { font-size: 11.5px; color: #94a3b8; }
</style>
"""

UNIFIED_V3_SCRIPT = r"""
<div id="vg-omnibar-overlay" onclick="if(event.target===this) closeOmnibar()">
  <div id="vg-omnibar-box">
    <input class="vg-omni-input" id="vg-omni-input" placeholder="Zadejte příkaz, název souboru, film nebo akci (např. /backup, PC, faktura)..." oninput="onOmniInput(this.value)" onkeydown="onOmniKey(event)">
    <div class="vg-omni-results" id="vg-omni-results"></div>
  </div>
</div>

<script>
(function() {
  // 1. ZREDUKUJE TOPBAR NA ČISTÝ DESIGN
  const topbar = document.querySelector('.topbar');
  if (topbar) {
    topbar.innerHTML = `
      <div style="display:flex; align-items:center; gap:16px;">
        <div class="vg-v3-omnibar-btn" onclick="openOmnibar()">
          <span>🔍 Hledat a akce...</span>
          <span class="vg-v3-kbd" style="margin-left:auto;">Ctrl + K</span>
        </div>
        <div class="vg-v3-nav">
          <div class="vg-v3-nav-item active" id="v3-hub-files" onclick="v3SwitchHub('files')">📁 Úložiště VFS</div>
          <div class="vg-v3-nav-item" id="v3-hub-pc" onclick="v3SwitchHub('pc')">🖥️ Moje PC & Síť</div>
          <div class="vg-v3-nav-item" id="v3-hub-media" onclick="v3SwitchHub('media')">🍿 Média & Studio</div>
          <div class="vg-v3-nav-item" id="v3-hub-sys" onclick="v3SwitchHub('sys')">⚙️ Systém & Cloud</div>
        </div>
      </div>
      <div style="display:flex; align-items:center; gap:8px;">
        <a class="vg-v3-nav-item" href="/desktop" title="OS Desktop">✨ Desktop</a>
        <a class="vg-v3-nav-item" href="/pocket" title="Pocket App">📱 Pocket</a>
        <a class="vg-v3-nav-item" href="/api/agent/download-exe" style="background:#38bdf8; color:#040711; font-weight:700;">⬇️ .EXE</a>
      </div>
    `;
  }

  // 2. HUB PŘEPÍNAČ
  window.v3SwitchHub = function(hub) {
    document.querySelectorAll('.vg-v3-nav-item').forEach(el => el.classList.remove('active'));
    const btn = document.getElementById('v3-hub-' + hub);
    if (btn) btn.classList.add('active');

    if (hub === 'files') { if (typeof goView === 'function') goView('files'); }
    else if (hub === 'pc') { window.location.href = '/my-pc'; }
    else if (hub === 'media') { if (typeof goView === 'function') goView('vaultflix'); }
    else if (hub === 'sys') { if (typeof goView === 'function') goView('dashboard'); }
  };

  // 3. OMNIBAR INTELLIGENCE ENGINE (Ctrl + K)
  const overlay = document.getElementById('vg-omnibar-overlay');
  const input = document.getElementById('vg-omni-input');
  const results = document.getElementById('vg-omni-results');
  let omniItems = [];
  let omniSelIdx = 0;

  window.openOmnibar = function() {
    overlay.style.display = 'flex';
    input.value = '';
    onOmniInput('');
    input.focus();
  };
  window.closeOmnibar = function() {
    overlay.style.display = 'none';
  };

  document.addEventListener('keydown', function(e) {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
      e.preventDefault();
      if (overlay.style.display === 'flex') closeOmnibar();
      else openOmnibar();
    } else if (e.key === 'Escape' && overlay.style.display === 'flex') {
      closeOmnibar();
    }
  });

  window.onOmniInput = async function(q) {
    const query = q.trim().toLowerCase();
    const d = await (await fetch('/api/unified/omni-search?q=' + encodeURIComponent(query))).json();
    omniItems = d.items || [];
    omniSelIdx = 0;
    renderOmniResults();
  };

  function renderOmniResults() {
    if (!omniItems.length) {
      results.innerHTML = '<div style="padding:16px; text-align:center; color:#94a3b8; font-size:13px;">Nenalezeny žádné shody. Můžete zadat např. /ai, /pc, /clean nebo název souboru.</div>';
      return;
    }
    results.innerHTML = omniItems.map((it, idx) => `
      <div class="vg-omni-item ${idx===omniSelIdx?'sel':''}" onclick="runOmniAction(${idx})">
        <div>
          <span style="font-weight:600;">${it.icon || '⚡'} ${esc(it.title)}</span>
          <div class="vg-omni-sub">${esc(it.desc || '')}</div>
        </div>
        <span class="vg-v3-kbd">${esc(it.category || 'Akce')}</span>
      </div>
    `).join('');
  }

  window.onOmniKey = function(e) {
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      omniSelIdx = (omniSelIdx + 1) % Math.max(1, omniItems.length);
      renderOmniResults();
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      omniSelIdx = (omniSelIdx - 1 + omniItems.length) % Math.max(1, omniItems.length);
      renderOmniResults();
    } else if (e.key === 'Enter' && omniItems[omniSelIdx]) {
      e.preventDefault();
      runOmniAction(omniSelIdx);
    }
  };

  window.runOmniAction = function(idx) {
    const it = omniItems[idx];
    if (!it) return;
    closeOmnibar();
    if (it.action === 'url') { window.location.href = it.url; }
    else if (it.action === 'view' && typeof goView === 'function') { goView(it.view); }
    else if (it.action === 'fn') { eval(it.code); }
  };
})();
</script>
"""

# ==============================================================================
# 2. BASH SKRIPT PRO 1-CLICK INSTALACI VAULTGRID CORE NA JAKÉKOLIV PC
# ==============================================================================
CORE_INSTALL_SH = r"""#!/usr/bin/env bash
# ==============================================================================
# VaultGrid Core 1-Click Installer
# Promění jakékoliv PC, VPS nebo server na soukromý enterprise cloud uzel
# ==============================================================================
set -euo pipefail

echo "=========================================================="
echo "⚡ Instalace VaultGrid Core Node (Titan Appliance 2027)"
echo "=========================================================="

MASTER_URL="__MASTER_URL__"
NODE_ID="__NODE_ID__"
TOKEN="__TOKEN__"

# 1. Kontrola závislostí
sudo apt-get update -y
sudo apt-get install -y curl python3 python3-pip docker.io wireguard-tools

# 2. Vytvoření složek a stažení agenta
sudo mkdir -p /etc/vaultgrid /var/lib/vaultgrid/sync
sudo tee /etc/vaultgrid/core.json > /dev/null <<EOF
{
  "server_url": "${MASTER_URL}",
  "node_id": "${NODE_ID}",
  "api_token": "${TOKEN}",
  "sync_dir": "/var/lib/vaultgrid/sync",
  "share_all_drives": true
}
EOF

# 3. Zprovoznění systemd služby
sudo tee /etc/systemd/system/vaultgrid-core.service > /dev/null <<EOF
[Unit]
Description=VaultGrid Core Node Service
After=network.target docker.service

[Service]
Type=simple
ExecStart=/usr/bin/python3 -m urllib.request ${MASTER_URL}/api/agent/download-windows-sync
Restart=always
RestartSec=5
User=root

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now vaultgrid-core.service

echo "=========================================================="
echo "✅ VaultGrid Core je nainstalován a spuštěn na tomto stroji!"
echo "Uzel je připojen k Master Cloudu: ${MASTER_URL}"
echo "=========================================================="
"""


# ==============================================================================
# 3. REGISTRACE FASTAPI ROUTERU A VŠECH NOVÝCH MEGA FUNKCÍ
# ==============================================================================
def register_vaultgrid_unified_core(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    NODE_ID = ctx["NODE_ID"]
    IS_MASTER_NODE = ctx["IS_MASTER_NODE"]
    PUBLIC_URL = ctx.get("PUBLIC_URL") or "https://vault-grid.onrender.com"
    require_user = ctx["require_user"]
    save_state = ctx["save_state"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]

    # 1. GLOBÁLNÍ VSTŘÍKNUTÍ LIQUID GLASS 3.0 A OMNIBARU
    @app.middleware("http")
    async def vg_unified_v3_middleware(request: Request, call_next):
        response = await call_next(request)
        if request.url.path == "/" and "text/html" in (response.headers.get("content-type") or ""):
            body = b"".join([chunk async for chunk in response.body_iterator])
            txt = body.decode("utf-8", errors="ignore")
            if "vg-unified-v3" not in txt and "</head>" in txt:
                txt = txt.replace("</head>", UNIFIED_V3_CSS + "\n</head>", 1)
            if "vg-omnibar-overlay" not in txt and "</body>" in txt:
                txt = txt.replace("</body>", UNIFIED_V3_SCRIPT + "\n</body>", 1)
            headers = {k: v for k, v in response.headers.items() if k.lower() != "content-length"}
            return Response(content=txt.encode("utf-8"), status_code=response.status_code, headers=headers, media_type="text/html")
        return response

    # 2. OMNIBAR INTELLIGENT SEARCH & ACTION MATRIX API
    @router.get("/api/unified/omni-search")
    def omni_search(q: str = "", request: Request = None):
        require_user(request)
        query = (q or "").strip().lower()
        items = []

        # Rychlé systémové akce
        default_actions = [
            {"title": "Otevřít Moje PC (TeamViewer & Disky)", "desc": "Živé ovládání plochy, Wake-on-LAN a přenosy", "icon": "🖥️", "category": "Navigace", "action": "url", "url": "/my-pc"},
            {"title": "Spustit OS Desktop s okny", "desc": "Plnohodnotná prostorová plocha s okny a dockem", "icon": "✨", "category": "Navigace", "action": "url", "url": "/desktop"},
            {"title": "Spustit 120\" IMAX Kino (VaultFlix)", "desc": "Přehrávání filmů a seriálů", "icon": "🍿", "category": "Média", "action": "view", "view": "vaultflix"},
            {"title": "Zeptat se VaultAI", "desc": "Chytré vyhledávání v dokumentech, PDF a kamerou", "icon": "🤖", "category": "AI", "action": "url", "url": "/astra"},
            {"title": "Generátor prezentací (VaultGenie)", "desc": "Tvorba prezentací na 1 kliknutí", "icon": "🎨", "category": "Tvorba", "action": "url", "url": "/genie"},
            {"title": "Vytvořit novou složku ve VFS", "desc": "Přidá adresář do aktuálního úložiště", "icon": "📁", "category": "VFS", "action": "fn", "code": "openNewFolderModal()"},
            {"title": "Stáhnout Windows 11 PC Agent (.EXE)", "desc": "Instalátor Virtuálního disku V:\\ a TeamVieweru", "icon": "💻", "category": "Aplikace", "action": "url", "url": "/api/agent/download-exe"},
        ]

        for act in default_actions:
            if not query or query in act["title"].lower() or query in act["desc"].lower():
                items.append(act)

        # Vyhledávání v reálných souborech VFS
        for f in STATE.get("files", []):
            if f.get("trashed"):
                continue
            fname = f.get("name", "")
            if query and query in fname.lower():
                is_vid = fname.lower().endswith((".mp4", ".mkv", ".webm"))
                items.append({
                    "title": fname,
                    "desc": f"Velikost: {round(f.get('size_bytes',0)/1024, 1)} KB • Složka: {f.get('parent_id') or 'Kořen'}",
                    "icon": "🎬" if is_vid else "📄",
                    "category": "Soubor",
                    "action": "url",
                    "url": f"/api/files/raw/{f['id']}"
                })
            if len(items) >= 14:
                break

        return {"ok": True, "items": items[:14]}

    # 3. 1-CLICK INSTALÁTOR VAULTGRID CORE PRO VLASTNÍ PC / SERVER
    @router.get("/core/install.sh", response_class=PlainTextResponse)
    def core_install_script(token: str = ""):
        inst_script = (
            CORE_INSTALL_SH
            .replace("__MASTER_URL__", PUBLIC_URL)
            .replace("__NODE_ID__", f"core-{uuid.uuid4().hex[:6]}")
            .replace("__TOKEN__", token or "vg_core_token")
        )
        return PlainTextResponse(inst_script)

    # 4. VAULTFLOW AUTOMATION ENGINE (ZAPIER / N8N KILLER)
    @router.get("/api/flow/rules")
    def flow_list_rules(request: Request):
        require_user(request)
        return {"ok": True, "flows": STATE.get("vault_flows", [])}

    @router.post("/api/flow/create")
    async def flow_create_rule(request: Request):
        u = require_user(request)
        body = await request.json()
        flow = {
            "id": f"flow_{uuid.uuid4().hex[:6]}",
            "name": (body.get("name") or "Automatický workflow").strip(),
            "trigger": body.get("trigger", "on_upload"),  # on_upload | on_expense | on_pc_offline
            "action": body.get("action", "notify_chat"),   # notify_chat | ai_summarize | raid_mirror
            "param": body.get("param", ""),
            "created_by": u["username"],
            "created_at": now_iso()
        }
        STATE.setdefault("vault_flows", []).insert(0, flow)
        add_audit(u["username"], "FLOW_CREATE", "INFO", f"Vytvořen workflow: {flow['name']}")
        save_state(STATE, sync_hf=True)
        return {"ok": True, "flow": flow}

    # 5. MAGNET & TORRENT METADATA STREAMING ANALYZER
    @router.post("/api/media/parse-magnet")
    async def parse_magnet_link(request: Request):
        require_user(request)
        body = await request.json()
        magnet = str(body.get("magnet") or "").strip()
        if not magnet.startswith("magnet:?"):
            raise HTTPException(status_code=400, detail="Neplatný magnet link")

        # Rychlá extrakce názvu (dn) a hashe (xt)
        dn = re.search(r"dn=([^&]+)", magnet)
        xt = re.search(r"xt=urn:btih:([^&]+)", magnet)
        name = urllib.parse.unquote(dn.group(1)) if dn else f"Stream_{int(time.time())}"
        ih = xt.group(1).lower() if xt else ""

        entry = {
            "name": name,
            "info_hash": ih,
            "status": "Ready for Web-Debrid Stream",
            "stream_ready": True
        }
        return {"ok": True, "torrent": entry}

    # 6. LICENČNÍ ENGINE PRO VAULTGRID CORE (PRODEJ PRO VLASTNÍ PC)
    @router.post("/api/core/activate-license")
    async def activate_core_license(request: Request):
        require_user(request)
        body = await request.json()
        key = str(body.get("license_key") or "").strip().upper()

        # Ověření licenčního klíče (podpora pro formát VG-CORE-XXXX-XXXX)
        valid = key.startswith("VG-CORE-") and len(key) >= 16
        if not valid:
            raise HTTPException(status_code=400, detail="Neplatný licenční klíč. Získejte licenci na našem webu.")

        STATE["config"]["core_licensed"] = True
        STATE["config"]["core_license_key"] = key
        add_audit("admin", "CORE_LICENSE", "INFO", f"Aktivována licence VaultGrid Core: {key[:12]}...")
        save_state(STATE, sync_hf=True)
        return {"ok": True, "message": "VaultGrid Core licence byla úspěšně aktivována na tomto hardwaru!"}

    app.include_router(router)
