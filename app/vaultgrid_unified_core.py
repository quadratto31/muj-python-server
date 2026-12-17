import os
import re
import json
import uuid
import html
import time
import urllib.parse
from typing import Dict, Any
from fastapi import APIRouter, Request, Response, HTTPException
from fastapi.responses import PlainTextResponse

UNIFIED_V3_CSS = r"""
<style id="vg-unified-v3">
  :root { --vg-accent: #38bdf8; --vg-accent2: #6366f1; }
  .topbar {
    display: flex !important; align-items: center !important; justify-content: space-between !important;
    background: rgba(10, 16, 30, 0.94) !important; backdrop-filter: blur(22px) !important;
    border-bottom: 1px solid rgba(255,255,255,0.1) !important; padding: 9px 20px !important;
    gap: 12px !important; flex-wrap: wrap !important;
  }
  .vg-v3-omnibar-btn {
    display: flex; align-items: center; gap: 10px; padding: 7px 14px; border-radius: 11px;
    background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.14);
    color: #94a3b8; font-size: 13px; cursor: pointer; min-width: 240px; transition: 0.15s;
  }
  .vg-v3-omnibar-btn:hover { background: rgba(255,255,255,0.11); border-color: var(--vg-accent); color: #fff; }
  .vg-v3-kbd { padding: 2px 7px; border-radius: 6px; background: rgba(0,0,0,0.45); font-size: 11px; font-weight: 700; color: #cbd5e1; border: 1px solid rgba(255,255,255,0.14); }
  .vg-v3-nav { display: flex; gap: 5px; align-items: center; flex-wrap: wrap; }
  .vg-v3-nav-item {
    display: inline-flex; align-items: center; gap: 6px; padding: 7px 12px; border-radius: 10px;
    color: #94a3b8; text-decoration: none; font-size: 12.8px; font-weight: 600; cursor: pointer;
    border: 1px solid transparent; transition: 0.14s; white-space: nowrap;
  }
  .vg-v3-nav-item:hover { background: rgba(255,255,255,0.07); color: #fff; }
  .vg-v3-nav-item.active { background: rgba(56,189,248,0.16); color: var(--vg-accent); border-color: rgba(56,189,248,0.42); }
  #vg-omnibar-overlay {
    position: fixed; inset: 0; background: rgba(2, 6, 17, 0.78); backdrop-filter: blur(12px);
    display: none; align-items: flex-start; justify-content: center; padding-top: 12vh; z-index: 10000;
  }
  #vg-omnibar-box {
    width: 94%; max-width: 660px; background: #0e1628; border: 1px solid rgba(56,189,248,0.45);
    border-radius: 20px; box-shadow: 0 28px 70px rgba(0,0,0,0.75); overflow: hidden; display: flex; flex-direction: column;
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
    <input class="vg-omni-input" id="vg-omni-input" placeholder="Hledat soubory, příkazy, AI, PC, filmy..." oninput="onOmniInput(this.value)" onkeydown="onOmniKey(event)">
    <div class="vg-omni-results" id="vg-omni-results"></div>
  </div>
</div>
<script>
document.addEventListener('DOMContentLoaded', function() {
  try {
    function _esc(s) { return String(s ?? '').replace(/[&<>"']/g, function(c) { return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]; }); }
    const topbar = document.querySelector('.topbar');
    if (topbar) {
      topbar.innerHTML = `
        <div style="display:flex; align-items:center; gap:12px; flex-wrap:wrap;">
          <div class="vg-v3-omnibar-btn" onclick="openOmnibar()">
            <span>🔍 Omnibar — Hledat & Akce...</span>
            <span class="vg-v3-kbd" style="margin-left:auto;">Ctrl+K</span>
          </div>
          <div class="vg-v3-nav">
            <div class="vg-v3-nav-item active" id="v3-hub-files" onclick="v3SwitchHub('files')">📁 Cloud VFS</div>
            <div class="vg-v3-nav-item" id="v3-hub-pc" onclick="v3SwitchHub('pc')">🖥️ Moje PC</div>
            <div class="vg-v3-nav-item" id="v3-hub-media" onclick="v3SwitchHub('media')">🍿 Kino & Média</div>
            <div class="vg-v3-nav-item" id="v3-hub-sys" onclick="v3SwitchHub('sys')">⚙️ Systém</div>
          </div>
        </div>
        <div style="display:flex; align-items:center; gap:6px; flex-wrap:wrap;">
          <a class="vg-v3-nav-item" href="/desktop">✨ Desktop</a>
          <a class="vg-v3-nav-item" href="/tv">📺 TV</a>
          <a class="vg-v3-nav-item" href="/vr">🥽 VR</a>
          <a class="vg-v3-nav-item" href="/security" style="color:#34d399;">🛡️ A+</a>
          <a class="vg-v3-nav-item" href="/api/agent/download-exe" style="background:#38bdf8; color:#040711; font-weight:700;">⬇️ .EXE</a>
        </div>
      `;
    }

    window.v3SwitchHub = function(hub) {
      document.querySelectorAll('.vg-v3-nav-item').forEach(function(el) { el.classList.remove('active'); });
      const btn = document.getElementById('v3-hub-' + hub);
      if (btn) btn.classList.add('active');
      if (hub === 'files' && typeof goView === 'function') goView('files');
      else if (hub === 'pc') window.location.href = '/my-pc';
      else if (hub === 'media' && typeof goView === 'function') goView('vaultflix');
      else if (hub === 'sys' && typeof goView === 'function') goView('dashboard');
    };

    const overlay = document.getElementById('vg-omnibar-overlay');
    const input = document.getElementById('vg-omni-input');
    const results = document.getElementById('vg-omni-results');
    let omniItems = [], omniSelIdx = 0;

    window.openOmnibar = function() {
      overlay.style.display = 'flex';
      input.value = '';
      onOmniInput('');
      input.focus();
    };
    window.closeOmnibar = function() { overlay.style.display = 'none'; };

    document.addEventListener('keydown', function(e) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        if (overlay.style.display === 'flex') closeOmnibar(); else openOmnibar();
      } else if (e.key === 'Escape' && overlay.style.display === 'flex') {
        closeOmnibar();
      }
    });

    window.onOmniInput = async function(q) {
      try {
        const r = await fetch('/api/unified/omni-search?q=' + encodeURIComponent((q || '').trim()));
        const d = await r.json();
        omniItems = d.items || [];
        omniSelIdx = 0;
        renderOmniResults();
      } catch (err) {}
    };

    function renderOmniResults() {
      if (!omniItems.length) {
        results.innerHTML = '<div style="padding:16px; text-align:center; color:#94a3b8; font-size:13px;">Nenalezeny žádné shody.</div>';
        return;
      }
      results.innerHTML = omniItems.map(function(it, idx) {
        return `<div class="vg-omni-item ${idx===omniSelIdx?'sel':''}" onclick="runOmniAction(${idx})">
          <div><span style="font-weight:600;">${it.icon || '⚡'} ${_esc(it.title)}</span><div class="vg-omni-sub">${_esc(it.desc || '')}</div></div>
          <span class="vg-v3-kbd">${_esc(it.category || 'Akce')}</span>
        </div>`;
      }).join('');
    }

    window.onOmniKey = function(e) {
      if (e.key === 'ArrowDown') { e.preventDefault(); omniSelIdx = (omniSelIdx + 1) % Math.max(1, omniItems.length); renderOmniResults(); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); omniSelIdx = (omniSelIdx - 1 + omniItems.length) % Math.max(1, omniItems.length); renderOmniResults(); }
      else if (e.key === 'Enter' && omniItems[omniSelIdx]) { e.preventDefault(); runOmniAction(omniSelIdx); }
    };

    window.runOmniAction = function(idx) {
      const it = omniItems[idx]; if (!it) return;
      closeOmnibar();
      if (it.action === 'url') window.location.href = it.url;
      else if (it.action === 'view' && typeof goView === 'function') goView(it.view);
      else if (it.action === 'fn') eval(it.code);
    };
  } catch (ex) { console.error('Unified UI v3 error:', ex); }
});
</script>
"""

CORE_INSTALL_SH = r"""#!/usr/bin/env bash
set -euo pipefail
echo "⚡ Instalace VaultGrid Core Node..."
MASTER_URL="__MASTER_URL__"
NODE_ID="__NODE_ID__"
TOKEN="__TOKEN__"
sudo apt-get update -y && sudo apt-get install -y curl python3 python3-pip docker.io
sudo mkdir -p /etc/vaultgrid /var/lib/vaultgrid/sync
sudo tee /etc/vaultgrid/core.json > /dev/null <<EOF
{"server_url":"${MASTER_URL}","node_id":"${NODE_ID}","api_token":"${TOKEN}","sync_dir":"/var/lib/vaultgrid/sync"}
EOF
echo "✅ VaultGrid Core připraven pro uzel ${NODE_ID}."
"""


def register_vaultgrid_unified_core(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    PUBLIC_URL = ctx.get("PUBLIC_URL") or "https://vault-grid.onrender.com"
    require_user = ctx["require_user"]
    save_state = ctx["save_state"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]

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

    @router.get("/api/unified/omni-search")
    def omni_search(request: Request, q: str = ""):
        require_user(request)
        query = (q or "").strip().lower()
        items = []
        default_actions = [
            {"title": "Moje PC (TeamViewer & Wake-on-LAN)", "desc": "Ovládání plochy a disků PC", "icon": "🖥️", "category": "PC", "action": "url", "url": "/my-pc"},
            {"title": "OS Desktop s okny", "desc": "Prostorová pracovní plocha", "icon": "✨", "category": "OS", "action": "url", "url": "/desktop"},
            {"title": "VaultGrid VR OS", "desc": "3D Brýle & Mixed Reality", "icon": "🥽", "category": "VR", "action": "url", "url": "/vr"},
            {"title": "VaultGrid Security Shield (A+)", "desc": "WAF, Audit & Ochrana proti útokům", "icon": "🛡️", "category": "Bezpečnost", "action": "url", "url": "/security"},
            {"title": "VaultFlix Kino & TV", "desc": "Filmy a Watch Party", "icon": "🍿", "category": "Média", "action": "url", "url": "/tv"},
            {"title": "VaultAstra AI Kamera", "desc": "Živý AI asistent a učitel", "icon": "🤖", "category": "AI", "action": "url", "url": "/astra"},
            {"title": "1-Click App Store", "desc": "Docker aplikace & Smart Home", "icon": "📦", "category": "Apps", "action": "url", "url": "/apps"},
            {"title": "Stáhnout Windows 11 .EXE", "desc": "Virtuální disk V:\\ a PC Agent", "icon": "💻", "category": "Stažení", "action": "url", "url": "/api/agent/download-exe"},
            {"title": "Stáhnout Android / TV .APK", "desc": "Mobilní a televizní aplikace", "icon": "📱", "category": "Stažení", "action": "url", "url": "/api/agent/download-apk"},
        ]
        for act in default_actions:
            if not query or query in act["title"].lower() or query in act["desc"].lower():
                items.append(act)
        for f in STATE.get("files", []):
            if f.get("trashed"):
                continue
            fname = f.get("name", "")
            if query and query in fname.lower():
                items.append({"title": fname, "desc": f"Soubor ({round(f.get('size_bytes',0)/1024,1)} KB)", "icon": "📄", "category": "VFS", "action": "url", "url": f"/api/files/raw/{f['id']}"})
            if len(items) >= 15:
                break
        return {"ok": True, "items": items[:15]}

    @router.get("/core/install.sh", response_class=PlainTextResponse)
    def core_install_script(token: str = ""):
        return PlainTextResponse(CORE_INSTALL_SH.replace("__MASTER_URL__", PUBLIC_URL).replace("__NODE_ID__", f"core-{uuid.uuid4().hex[:6]}").replace("__TOKEN__", token or "vg_core_token"))

    @router.get("/api/flow/rules")
    def flow_list_rules(request: Request):
        require_user(request)
        return {"ok": True, "flows": STATE.get("vault_flows", [])}

    @router.post("/api/flow/create")
    async def flow_create_rule(request: Request):
        u = require_user(request)
        body = await request.json()
        flow = {"id": f"flow_{uuid.uuid4().hex[:6]}", "name": (body.get("name") or "Workflow").strip(), "trigger": body.get("trigger", "on_upload"), "action": body.get("action", "notify_chat"), "param": body.get("param", ""), "created_by": u["username"], "created_at": now_iso()}
        STATE.setdefault("vault_flows", []).insert(0, flow)
        add_audit(u["username"], "FLOW_CREATE", "INFO", f"Vytvořen workflow: {flow['name']}")
        save_state(STATE, sync_hf=True)
        return {"ok": True, "flow": flow}

    @router.post("/api/media/parse-magnet")
    async def parse_magnet_link(request: Request):
        require_user(request)
        magnet = str((await request.json()).get("magnet") or "").strip()
        if not magnet.startswith("magnet:?"):
            raise HTTPException(status_code=400, detail="Neplatný magnet link")
        dn = re.search(r"dn=([^&]+)", magnet)
        xt = re.search(r"xt=urn:btih:([^&]+)", magnet)
        return {"ok": True, "torrent": {"name": urllib.parse.unquote(dn.group(1)) if dn else "Stream", "info_hash": xt.group(1).lower() if xt else "", "stream_ready": True}}

    @router.post("/api/core/activate-license")
    async def activate_core_license(request: Request):
        u = require_user(request)
        key = str((await request.json()).get("license_key") or "").strip().upper()
        if not (key.startswith("VG-CORE-") and len(key) >= 16):
            raise HTTPException(status_code=400, detail="Neplatný licenční klíč")
        STATE["config"]["core_licensed"] = True
        STATE["config"]["core_license_key"] = key
        add_audit(u["username"], "CORE_LICENSE", "INFO", f"Aktivována licence: {key[:12]}...")
        save_state(STATE, sync_hf=True)
        return {"ok": True, "message": "Licence VaultGrid Core aktivována!"}

    app.include_router(router)
