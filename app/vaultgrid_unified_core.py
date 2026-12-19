import os
import re
import json
import uuid
import html
import time
import inspect
import traceback
import urllib.parse
from typing import Dict, Any
from fastapi import APIRouter, Request, Response, HTTPException
from fastapi.responses import HTMLResponse, PlainTextResponse

# ==============================================================================
# 1. LIQUID GLASS 3.0 DESIGN SYSTEM (CSS)
# ==============================================================================
UNIFIED_V3_CSS = r"""
<style id="vg-unified-v3">
  :root { --vg-accent: #38bdf8; --vg-accent2: #6366f1; }
  body { font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important; }
  .app-layout { grid-template-columns: 256px 1fr !important; }
  @media (max-width: 980px) { .app-layout { grid-template-columns: 1fr !important; } }

  .sidebar {
    background: linear-gradient(180deg, #0b111f 0%, #060912 100%) !important;
    border-right: 1px solid rgba(255,255,255,0.08) !important;
    padding: 18px 14px !important;
  }
  [data-theme="light"] .sidebar { background: #ffffff !important; border-right: 1px solid rgba(15,23,42,0.08) !important; }

  .topbar {
    display: flex !important; align-items: center !important; justify-content: space-between !important;
    background: rgba(9, 14, 26, 0.92) !important; backdrop-filter: blur(22px) !important;
    border-bottom: 1px solid rgba(255,255,255,0.08) !important; padding: 10px 22px !important;
    gap: 12px !important; flex-wrap: wrap !important;
  }
  [data-theme="light"] .topbar { background: rgba(255,255,255,0.92) !important; }

  .vg-v3-omnibar-btn {
    display: flex; align-items: center; gap: 10px; padding: 8px 15px; border-radius: 12px;
    background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.14);
    color: #94a3b8; font-size: 13px; cursor: pointer; min-width: 260px; transition: 0.15s;
  }
  .vg-v3-omnibar-btn:hover { background: rgba(255,255,255,0.11); border-color: var(--vg-accent); color: #fff; }
  .vg-v3-kbd { padding: 2px 7px; border-radius: 6px; background: rgba(0,0,0,0.45); font-size: 11px; font-weight: 700; color: #cbd5e1; border: 1px solid rgba(255,255,255,0.14); }

  .vg-hub-btn {
    display: flex; align-items: center; gap: 11px; padding: 10px 12px; border-radius: 11px;
    color: var(--muted); font-size: 13.5px; font-weight: 600; cursor: pointer;
    margin-bottom: 4px; border: 1px solid transparent; transition: 0.15s;
  }
  .vg-hub-btn:hover { background: rgba(255,255,255,0.06); color: var(--text); }
  .vg-hub-btn.active {
    background: linear-gradient(90deg, rgba(56,189,248,0.18), rgba(99,102,241,0.08));
    color: #fff; border-color: rgba(56,189,248,0.45); box-shadow: inset 3px 0 0 var(--vg-accent);
  }
  [data-theme="light"] .vg-hub-btn.active { color: #0f172a; }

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
  .vg-subtab.active { background: rgba(56,189,248,0.16); color: var(--vg-accent); border-color: rgba(56,189,248,0.4); }

  .vg-v3-nav { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }
  .vg-v3-nav-item {
    display: inline-flex; align-items: center; gap: 6px; padding: 7px 12px; border-radius: 10px;
    color: #94a3b8; text-decoration: none; font-size: 12.5px; font-weight: 600; cursor: pointer;
    border: 1px solid rgba(255,255,255,0.08); background: rgba(255,255,255,0.04); transition: 0.14s; white-space: nowrap;
  }
  .vg-v3-nav-item:hover { background: rgba(56,189,248,0.16); border-color: rgba(56,189,248,0.4); color: #fff; }

  .vg-prod-suite {
    display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px; margin-bottom: 18px;
  }
  .vg-prod-card {
    padding: 18px; border-radius: 16px; border: 1px solid rgba(255,255,255,0.1);
    background: linear-gradient(145deg, rgba(17,25,40,0.95), rgba(10,15,28,0.95));
    display: flex; flex-direction: column; justify-content: space-between; gap: 10px;
  }
  .vg-prod-card.hi { border-color: rgba(56,189,248,0.45); background: linear-gradient(145deg, rgba(56,189,248,0.12), rgba(17,25,40,0.95)); }
  .vg-app-grid {
    display: grid; grid-template-columns: repeat(auto-fill, minmax(175px, 1fr)); gap: 10px; margin-bottom: 20px;
  }
  .vg-app-tile {
    padding: 13px; border-radius: 14px; border: 1px solid var(--border); background: var(--bg-card);
    cursor: pointer; text-decoration: none; color: var(--text); transition: 0.14s; display: flex; flex-direction: column; gap: 4px;
  }
  .vg-app-tile:hover { border-color: var(--vg-accent); transform: translateY(-2px); background: rgba(56,189,248,0.08); }

  .panel, .kpi-card, .vfs-card { border-radius: 16px !important; }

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

# ==============================================================================
# 2. UNIFIED V3 UI + 5-HUB NAVIGACE + LAUNCHPAD + OMNIBAR (JS)
# ==============================================================================
UNIFIED_V3_SCRIPT = r"""
<div id="vg-omnibar-overlay" onclick="if(event.target===this) closeOmnibar()">
  <div id="vg-omnibar-box">
    <input class="vg-omni-input" id="vg-omni-input" placeholder="Hledat soubory, příkazy, AI, PC, filmy..." oninput="onOmniInput(this.value)" onkeydown="onOmniKey(event)">
    <div class="vg-omni-results" id="vg-omni-results"></div>
  </div>
</div>
<script>
function initVaultGridV3UI() {
  try {
    function _esc(s) { return String(s ?? '').replace(/[&<>"']/g, function(c) { return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]; }); }

    var topbar = document.querySelector('.topbar');
    if (topbar) {
      topbar.innerHTML =
        '<div style="display:flex; align-items:center; gap:12px; flex-wrap:wrap;">' +
          '<div class="vg-v3-omnibar-btn" onclick="openOmnibar()">' +
            '<span>🔍 Omnibar — Hledat & Akce...</span>' +
            '<span class="vg-v3-kbd" style="margin-left:auto;">Ctrl+K</span>' +
          '</div>' +
        '</div>' +
        '<div class="vg-v3-nav">' +
          '<span class="pill pill-ok" id="ui-user-pill" style="display:none;">Admin</span>' +
          '<a class="vg-v3-nav-item" href="/desktop">✨ OS Desktop</a>' +
          '<a class="vg-v3-nav-item" href="/my-pc">🖥️ Moje PC</a>' +
          '<a class="vg-v3-nav-item" href="/tv">📺 TV Kino</a>' +
          '<a class="vg-v3-nav-item" href="/vr">🥽 VR OS</a>' +
          '<a class="vg-v3-nav-item" href="/meet">🎥 Meet</a>' +
          '<a class="vg-v3-nav-item" href="/commerce">🛒 E-Shop</a>' +
          '<a class="vg-v3-nav-item" href="/security" style="color:#34d399;">🛡️ A+</a>' +
          '<a class="vg-v3-nav-item" href="/api/agent/download-exe" style="background:#38bdf8; color:#040711; font-weight:700;">⬇️ .EXE</a>' +
        '</div>';
    }

    var HUBS = [
      {
        id: 'home', icon: '🏠', label: 'Přehled & Produkty',
        tabs: [
          { type: 'view', target: 'dashboard', label: '🚀 Launchpad & Přehled' },
          { type: 'link', href: '/desktop', label: '✨ OS Desktop' },
          { type: 'link', href: '/pocket', label: '📱 Pocket' },
          { type: 'link', href: '/guides', label: '📖 Návody' }
        ]
      },
      {
        id: 'files', icon: '📁', label: 'VaultGrid Cloud',
        tabs: [
          { type: 'view', target: 'files', label: 'Správce souborů (VFS)' },
          { type: 'link', href: '/astra', label: '👁️ Astra Kamera AI' },
          { type: 'view', target: 'trash', label: 'Koš' }
        ]
      },
      {
        id: 'pc', icon: '🖥️', label: 'VaultGrid Core & PC',
        tabs: [
          { type: 'link', href: '/my-pc', label: '🖱️ Moje PC (TeamViewer)' },
          { type: 'link', href: '/tunnels', label: '🌐 Edge Tunely & VPN' },
          { type: 'link', href: '/apps', label: '📦 Docker Store' }
        ]
      },
      {
        id: 'media', icon: '🍿', label: 'Kino, Web & Byznys',
        tabs: [
          { type: 'view', target: 'studio', label: 'Code Studio & Weby' },
          { type: 'link', href: '/tv', label: '📺 Smart TV Režim' },
          { type: 'link', href: '/watch', label: '🍿 Watch Party' },
          { type: 'link', href: '/photos', label: '📸 Mobilní Fotky' },
          { type: 'link', href: '/meet', label: '🎥 Meet' },
          { type: 'link', href: '/commerce', label: '🛒 E-Shop' }
        ]
      },
      {
        id: 'sys', icon: '🛡️', label: 'Bezpečnost & Systém',
        tabs: [
          { type: 'link', href: '/security', label: '🛡️ Security Shield (A+)' },
          { type: 'view', target: 'fleet', label: '🌐 UniFi Fleet Control' },
          { type: 'view', target: 'users', label: 'Uživatelé & 2FA' },
          { type: 'view', target: 'terminal', label: 'Root Konzole' },
          { type: 'view', target: 'plans', label: 'Tarify' },
          { type: 'view', target: 'settings', label: 'Nastavení' }
        ]
      }
    ];

    function renderV3Subtabs(hubId, activeView) {
      var subBar = document.getElementById('vg-v3-subtabs');
      if (!subBar) return;
      var hub = HUBS.find(function(h) { return h.id === hubId; }) || HUBS[0];
      subBar.innerHTML = hub.tabs.map(function(t) {
        if (t.type === 'link') return '<a class="vg-subtab" href="' + t.href + '">' + t.label + ' ↗</a>';
        return '<div class="vg-subtab ' + (t.target === activeView ? 'active' : '') + '" onclick="goView(\'' + t.target + '\')">' + t.label + '</div>';
      }).join('');
    }

    window.selectV3Hub = function(hubId) {
      var hub = HUBS.find(function(h) { return h.id === hubId; }) || HUBS[0];
      var firstView = hub.tabs.find(function(t) { return t.type === 'view'; });
      if (firstView) window.goView(firstView.target);
      else renderV3Subtabs(hubId, '');
    };

    var origGoView = window.goView;
    window.goView = function(v) {
      if (typeof origGoView === 'function') origGoView(v);
      var ownerHub = HUBS.find(function(h) { return h.tabs.some(function(t) { return t.type === 'view' && t.target === v; }); }) || HUBS[0];
      document.querySelectorAll('.vg-hub-btn').forEach(function(b) { b.classList.toggle('active', b.id === 'hub-btn-' + ownerHub.id); });
      renderV3Subtabs(ownerHub.id, v);
    };

    window.openCoreInstallModal = function() {
      var cmd = 'curl -sSL ' + window.location.origin + '/core/install.sh | bash';
      openModal(
        '<h3 style="margin:0 0 8px;">Nasadit VaultGrid Core na vlastní PC / Server</h3>' +
        '<p style="font-size:13px; color:#94a3b8;">Spusťte tento příkaz na svém Linux/Ubuntu/WSL serveru:</p>' +
        '<input class="input mono" value="' + _esc(cmd) + '" readonly onclick="this.select(); navigator.clipboard.writeText(this.value); toast(\'Zkopírováno.\');" style="margin-bottom:12px;">' +
        '<a class="btn btn-primary" href="/api/agent/download-exe">Stáhnout Windows 11 .EXE Instalátor</a>'
      );
    };

    window.openCoreLicenseModal = function() {
      openModal(
        '<h3 style="margin:0 0 8px;">Aktivovat licenci VaultGrid Core</h3>' +
        '<p style="font-size:13px; color:#94a3b8;">Během Bety použijte bezplatný klíč <code>VG-CORE-BETA-2027-FREE</code>:</p>' +
        '<input class="input mono" id="core-lic-inp" value="VG-CORE-BETA-2027-FREE" style="margin-bottom:12px;">' +
        '<button class="btn btn-primary" onclick="submitCoreLicense()">Aktivovat licenci</button>'
      );
    };

    window.submitCoreLicense = async function() {
      var r = await fetch('/api/core/activate-license', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ license_key: document.getElementById('core-lic-inp').value })
      });
      var d = await r.json();
      if (r.ok) { closeModal(); toast(d.message || 'Aktivováno!'); }
      else toast(d.detail || 'Chyba', true);
    };

    // Omnibar
    var overlay = document.getElementById('vg-omnibar-overlay');
    var input = document.getElementById('vg-omni-input');
    var results = document.getElementById('vg-omni-results');
    var omniItems = [], omniSelIdx = 0;

    window.openOmnibar = function() { overlay.style.display = 'flex'; input.value = ''; onOmniInput(''); input.focus(); };
    window.closeOmnibar = function() { overlay.style.display = 'none'; };

    document.addEventListener('keydown', function(e) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        if (overlay.style.display === 'flex') closeOmnibar(); else openOmnibar();
      } else if (e.key === 'Escape' && overlay.style.display === 'flex') { closeOmnibar(); }
    });

    window.onOmniInput = async function(q) {
      try {
        var r = await fetch('/api/unified/omni-search?q=' + encodeURIComponent((q || '').trim()));
        var d = await r.json();
        omniItems = d.items || []; omniSelIdx = 0; renderOmniResults();
      } catch (err) {}
    };

    function renderOmniResults() {
      if (!omniItems.length) { results.innerHTML = '<div style="padding:16px; text-align:center; color:#94a3b8;">Nic nenalezeno.</div>'; return; }
      results.innerHTML = omniItems.map(function(it, idx) {
        return '<div class="vg-omni-item ' + (idx===omniSelIdx?'sel':'') + '" onclick="runOmniAction(' + idx + ')">' +
          '<div><span style="font-weight:600;">' + (it.icon || '⚡') + ' ' + _esc(it.title) + '</span><div class="vg-omni-sub">' + _esc(it.desc || '') + '</div></div>' +
          '<span class="vg-v3-kbd">' + _esc(it.category || 'Akce') + '</span></div>';
      }).join('');
    }

    window.onOmniKey = function(e) {
      if (e.key === 'ArrowDown') { e.preventDefault(); omniSelIdx = (omniSelIdx + 1) % Math.max(1, omniItems.length); renderOmniResults(); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); omniSelIdx = (omniSelIdx - 1 + omniItems.length) % Math.max(1, omniItems.length); renderOmniResults(); }
      else if (e.key === 'Enter' && omniItems[omniSelIdx]) { e.preventDefault(); runOmniAction(omniSelIdx); }
    };

    window.runOmniAction = function(idx) {
      var it = omniItems[idx]; if (!it) return;
      closeOmnibar();
      if (it.action === 'url') window.location.href = it.url;
      else if (it.action === 'view') goView(it.view);
    };

    renderV3Subtabs('home', 'dashboard');
  } catch (ex) { console.error('V3 init error:', ex); }
}

if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', initVaultGridV3UI);
else initVaultGridV3UI();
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


# ==============================================================================
# PŘÍMÉ PŘEPSÁNÍ ROUTY '/' PŘÍMO V JÁDŘE FASTAPI
# ==============================================================================
def register_vaultgrid_unified_core(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    PUBLIC_URL = ctx.get("PUBLIC_URL") or "https://vault-grid.onrender.com"
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    save_state = ctx["save_state"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]

    # Odstraní VŠECHNY staré varianty routy '/' v celém FastAPI
    app.router.routes[:] = [
        r for r in app.router.routes
        if not (getattr(r, "path", None) == "/" and "GET" in (getattr(r, "methods", set()) or set()))
    ]

    # Zaregistruje novou nativní Titan 3.0 šablonu jako JEDINOU routu '/'
    @app.get("/", response_class=HTMLResponse)
    def titan_v3_index(request: Request):
        import main as _m
        try:
            is_master = getattr(_m, "IS_MASTER_NODE", True)
            if not is_master and not STATE.get("config", {}).get("setup_completed", False):
                from fastapi.responses import RedirectResponse
                return RedirectResponse(url="/setup", status_code=302)

            user = current_user(request)
            def_name = getattr(_m, "DEFAULT_INSTANCE_NAME", "VaultGrid Cloud")
            def_tag = getattr(_m, "DEFAULT_EDITION_TAG", "APEX Titan OS")
            nid = getattr(_m, "NODE_ID", "master")

            # Získání CSS bezpečně bez pádu na AttributeError
            css = ""
            if hasattr(_m, "_render_css"):
                try: css = _m._render_css()
                except Exception: pass
            if not css and hasattr(_m, "UNIFIED_CSS"):
                css = _m.UNIFIED_CSS
            if not css and hasattr(_m, "CLASSIC_OMV_GLASS_CSS"):
                css = _m.CLASSIC_OMV_GLASS_CSS

            if not user:
                logo_url = STATE.get("config", {}).get("brand_logo_url", "")
                logo_html = f'<img src="{html.escape(logo_url)}" style="width:36px;height:36px;border-radius:9px;object-fit:cover;">' if logo_url else ""
                login_tpl = getattr(_m, "LOGIN_HTML", "<h2>Přihlášení</h2>")
                return HTMLResponse(
                    login_tpl
                    .replace("__CSS__", css)
                    .replace("__THEME__", html.escape(STATE.get("config", {}).get("theme", "dark")))
                    .replace("__BRAND_MAIN__", html.escape(STATE.get("config", {}).get("instance_name", def_name)))
                    .replace("__BRAND_SUB__", html.escape(STATE.get("config", {}).get("edition_tag", def_tag)))
                    .replace("__BRAND_LOGO__", logo_html)
                    .replace("__NODE_ID__", html.escape(nid))
                )

            boot = _m.build_bootstrap(user)
            raw_ws = getattr(_m, "WORKSTATION_HTML", "")
            js_start = raw_ws.find("<script>")
            js_end = raw_ws.rfind("</script>")
            main_js = raw_ws[js_start + 8:js_end] if (js_start != -1 and js_end != -1) else ""

            safe_json_fn = getattr(_m, "safe_json_for_html", lambda x: json.dumps(x, default=str))

            page = (
                WORKSTATION_V3_HTML
                .replace("__CSS__", css)
                .replace("__THEME__", html.escape(user.get("theme") or STATE.get("config", {}).get("theme", "dark")))
                .replace("__BRAND_MAIN__", html.escape(STATE.get("config", {}).get("instance_name", def_name)))
                .replace("__BRAND_SUB__", html.escape(STATE.get("config", {}).get("edition_tag", def_tag)))
                .replace("__NODE_ID__", html.escape(nid))
                .replace("__MAIN_JS__", main_js)
                .replace("__BOOTSTRAP_JSON__", safe_json_fn(boot))
            )
            return HTMLResponse(page)
        except Exception as exc:
            trace = traceback.format_exc()
            return HTMLResponse(
                f"<pre style='color:#ef4444;background:#060a12;padding:30px;font-size:14px;font-family:monospace;'><h1>500 Error v VaultGrid V3</h1>{html.escape(trace)}</pre>",
                status_code=500
            )

    @router.get("/api/unified/omni-search")
    def omni_search(request: Request, q: str = ""):
        require_user(request)
        query = (q or "").strip().lower()
        items = []
        default_actions = [
            {"title": "Moje PC (TeamViewer & Wake-on-LAN)", "desc": "Ovládání plochy a disků PC", "icon": "🖥️", "category": "PC", "action": "url", "url": "/my-pc"},
            {"title": "VaultGrid Meet (Videohovory)", "desc": "Neomezené WebRTC videohovory bez limitu", "icon": "🎥", "category": "Komunikace", "action": "url", "url": "/meet"},
            {"title": "VaultGrid Commerce (E-Shop)", "desc": "Vlastní obchod ze složky VFS", "icon": "🛒", "category": "Byznys", "action": "url", "url": "/commerce"},
            {"title": "OS Desktop s okny", "desc": "Prostorová pracovní plocha", "icon": "✨", "category": "OS", "action": "url", "url": "/desktop"},
            {"title": "VaultGrid VR OS", "desc": "3D Brýle & Mixed Reality", "icon": "🥽", "category": "VR", "action": "url", "url": "/vr"},
            {"title": "Security Shield (A+)", "desc": "WAF, Audit & Ochrana proti útokům", "icon": "🛡️", "category": "Bezpečnost", "action": "url", "url": "/security"},
            {"title": "VaultFlix Kino & TV", "desc": "Filmy a Watch Party", "icon": "🍿", "category": "Média", "action": "url", "url": "/tv"},
            {"title": "VaultAstra AI Kamera", "desc": "Živý AI asistent a učitel", "icon": "🤖", "category": "AI", "action": "url", "url": "/astra"},
            {"title": "1-Click App Store", "desc": "Docker aplikace & Smart Home", "icon": "📦", "category": "Apps", "action": "url", "url": "/apps"},
            {"title": "Stáhnout Windows 11 .EXE", "desc": "Virtuální disk V:\\ a PC Agent", "icon": "💻", "category": "Stažení", "action": "url", "url": "/api/agent/download-exe"},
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
