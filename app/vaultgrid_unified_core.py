import os
import re
import json
import uuid
import html
import time
import inspect
import urllib.parse
from typing import Dict, Any
from fastapi import APIRouter, Request, HTTPException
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
          { type: 'view', target: 'vaultdocs', label: 'VaultDocs (Poznámky)' },
          { type: 'view', target: 'vaultai', label: '🤖 VaultAI' },
          { type: 'link', href: '/astra', label: '👁️ Astra Kamera AI' },
          { type: 'view', target: 'trash', label: 'Koš' }
        ]
      },
      {
        id: 'pc', icon: '🖥️', label: 'VaultGrid Core & PC',
        tabs: [
          { type: 'link', href: '/my-pc', label: '🖱️ Moje PC (TeamViewer & WoL)' },
          { type: 'link', href: '/tunnels', label: '🌐 Edge Tunely & Mesh VPN' },
          { type: 'link', href: '/apps', label: '📦 1-Click Docker Store' },
          { type: 'view', target: 'pools', label: 'Storage Pools & RAID-1' },
          { type: 'view', target: 'webdav', label: 'Disk V:\\ & WebDAV Z:\\' },
          { type: 'view', target: 'vaultsync', label: 'Win11 .EXE Agent' },
          { type: 'view', target: 'warpdrop', label: 'WarpDrop P2P' },
          { type: 'view', target: 'leecher', label: 'URL Stahovač' }
        ]
      },
      {
        id: 'media', icon: '🍿', label: 'Kino, Web & Byznys',
        tabs: [
          { type: 'view', target: 'vaultflix', label: 'VaultFlix Kino' },
          { type: 'link', href: '/tv', label: '📺 Smart TV Režim' },
          { type: 'link', href: '/watch', label: '🍿 Watch Party' },
          { type: 'view', target: 'vaultbeats', label: 'Hudba' },
          { type: 'link', href: '/photos', label: '📸 Mobilní Fotky' },
          { type: 'view', target: 'studio', label: 'Code Studio & Weby' },
          { type: 'link', href: '/meet', label: '🎥 Videohovory Meet' },
          { type: 'link', href: '/commerce', label: '🛒 Vlastní E-shop' },
          { type: 'view', target: 'school', label: '🎓 NXT School' }
        ]
      },
      {
        id: 'sys', icon: '🛡️', label: 'Bezpečnost & Systém',
        tabs: [
          { type: 'link', href: '/security', label: '🛡️ Security Shield (A+)' },
          { type: 'view', target: 'fleet', label: '🌐 UniFi Fleet Control', masterOnly: true },
          { type: 'view', target: 'vaultdrop', label: 'VaultDrop Odkazy' },
          { type: 'view', target: 'vaultbackup', label: 'WORM Zálohy' },
          { type: 'view', target: 'vaultrules', label: 'Automatizace' },
          { type: 'view', target: 'apitokens', label: 'API Tokeny' },
          { type: 'view', target: 'users', label: 'Uživatelé & 2FA' },
          { type: 'view', target: 'audit', label: 'Audit Log' },
          { type: 'view', target: 'terminal', label: 'Root Konzole' },
          { type: 'view', target: 'plans', label: 'Tarify (Beta 0 Kč)' },
          { type: 'view', target: 'settings', label: 'Nastavení' }
        ]
      }
    ];

    var sidebarFirst = document.querySelector('.sidebar > div:first-child');
    if (sidebarFirst && !document.getElementById('vg-hub-nav')) {
      var brandHeader = sidebarFirst.firstElementChild;
      var treeTitle = Array.from(sidebarFirst.querySelectorAll('.sec-title')).find(function(e) { return e.textContent.indexOf('Strom') !== -1; });
      var treeBox = document.getElementById('folder-tree');

      Array.from(sidebarFirst.children).forEach(function(ch) {
        if (ch !== brandHeader && ch !== treeTitle && ch !== treeBox) ch.remove();
      });

      var hubBox = document.createElement('div');
      hubBox.id = 'vg-hub-nav';
      hubBox.style.marginTop = '14px';
      hubBox.innerHTML = HUBS.map(function(h) {
        return '<div class="vg-hub-btn ' + (h.id === 'home' ? 'active' : '') + '" id="hub-btn-' + h.id + '" onclick="selectV3Hub(\'' + h.id + '\')">' +
          '<span style="font-size:17px;">' + h.icon + '</span><span>' + h.label + '</span></div>';
      }).join('');

      if (treeTitle) sidebarFirst.insertBefore(hubBox, treeTitle);
      else sidebarFirst.appendChild(hubBox);
    }

    var ws = document.querySelector('.workspace');
    var subBar = document.getElementById('vg-v3-subtabs');
    if (ws && !subBar) {
      subBar = document.createElement('div');
      subBar.id = 'vg-v3-subtabs';
      subBar.className = 'vg-subtabs';
      ws.prepend(subBar);
    }

    function renderV3Subtabs(hubId, activeView) {
      if (!subBar) return;
      var hub = HUBS.find(function(h) { return h.id === hubId; }) || HUBS[0];
      var bObj = (typeof BOOT !== 'undefined') ? BOOT : null;
      var isMaster = (bObj && bObj.config && (bObj.config.is_master || String((bObj.user || {}).role).toUpperCase() === 'SUPERADMIN'));
      subBar.innerHTML = hub.tabs.filter(function(t) { return !t.masterOnly || isMaster; }).map(function(t) {
        if (t.type === 'link') return '<a class="vg-subtab" href="' + t.href + '">' + t.label + ' ↗</a>';
        return '<div class="vg-subtab ' + (t.target === activeView ? 'active' : '') + '" onclick="goView(\'' + t.target + '\')">' + t.label + '</div>';
      }).join('');
    }

    window.selectV3Hub = function(hubId) {
      var hub = HUBS.find(function(h) { return h.id === hubId; }) || HUBS[0];
      var firstView = hub.tabs.find(function(t) { return t.type === 'view'; });
      if (firstView && typeof goView === 'function') goView(firstView.target);
      else renderV3Subtabs(hubId, '');
    };

    var origGoView = window.goView;
    window.goView = function(v) {
      if (typeof origGoView === 'function') origGoView(v);
      var ownerHub = HUBS.find(function(h) { return h.tabs.some(function(t) { return t.type === 'view' && t.target === v; }); }) || HUBS[0];
      document.querySelectorAll('.vg-hub-btn').forEach(function(b) { b.classList.toggle('active', b.id === 'hub-btn-' + ownerHub.id); });
      renderV3Subtabs(ownerHub.id, v);
    };
    renderV3Subtabs('home', 'dashboard');

    var dash = document.getElementById('v-dashboard');
    if (dash && !document.getElementById('vg-empire-suite')) {
      var suite = document.createElement('div');
      suite.id = 'vg-empire-suite';
      suite.innerHTML =
        '<div class="vg-prod-suite">' +
          '<div class="vg-prod-card hi">' +
            '<div><span class="pill pill-ok">BETA 0 Kč ZDARMA</span><h3 style="margin:8px 0 4px;">☁️ VaultGrid Cloud</h3><div style="font-size:12.5px; color:var(--muted);">Spravovaný cloud (50GB Chunked, RAID-1, AI, WORM zálohy, školy & firmy).</div></div>' +
            '<div style="display:flex; gap:6px;"><button class="btn btn-sm btn-primary" onclick="goView(\'files\')">Otevřít VFS</button><button class="btn btn-sm" onclick="goView(\'fleet\')">Flotila</button></div>' +
          '</div>' +
          '<div class="vg-prod-card">' +
            '<div><span class="pill pill-accent">VLASTNÍ HARDWARE</span><h3 style="margin:8px 0 4px;">🖥️ VaultGrid Core (Pro vaše PC)</h3><div style="font-size:12.5px; color:var(--muted);">Přeměňte vlastní PC/server na privátní cloud bez placení za gigabajty.</div></div>' +
            '<div style="display:flex; gap:6px;"><button class="btn btn-sm btn-primary" onclick="openCoreInstallModal()">Nainstalovat Core</button><button class="btn btn-sm" onclick="openCoreLicenseModal()">Aktivovat licenci</button></div>' +
          '</div>' +
          '<div class="vg-prod-card">' +
            '<div><span class="pill">MULTI-DEVICE</span><h3 style="margin:8px 0 4px;">📱 Aplikace pro Všechny Obrazovky</h3><div style="font-size:12.5px; color:var(--muted);">Virtuální disk V:\\ na Windows 11, Android/TV .APK, OS Desktop i VR.</div></div>' +
            '<div style="display:flex; gap:6px;"><a class="btn btn-sm btn-primary" href="/api/agent/download-exe">Windows .EXE</a><a class="btn btn-sm" href="/api/agent/download-apk">Android .APK</a></div>' +
          '</div>' +
        '</div>' +
        '<div class="vg-app-grid">' +
          '<a class="vg-app-tile" href="/my-pc"><strong>🖥️ Moje PC</strong><span style="font-size:11.5px;color:var(--muted);">TeamViewer & Wake-on-LAN</span></a>' +
          '<a class="vg-app-tile" href="/meet"><strong>🎥 VaultGrid Meet</strong><span style="font-size:11.5px;color:var(--muted);">Videohovory bez limitu</span></a>' +
          '<a class="vg-app-tile" href="/commerce"><strong>🛒 E-Shop Engine</strong><span style="font-size:11.5px;color:var(--muted);">Prodej ze složky VFS</span></a>' +
          '<a class="vg-app-tile" href="/tv"><strong>📺 Smart TV Kino</strong><span style="font-size:11.5px;color:var(--muted);">Filmy & Watch Party</span></a>' +
          '<a class="vg-app-tile" href="/astra"><strong>🧠 Astra Kamera AI</strong><span style="font-size:11.5px;color:var(--muted);">AI vidění & učitel</span></a>' +
          '<a class="vg-app-tile" href="/security"><strong>🛡️ Security Shield</strong><span style="font-size:11.5px;color:var(--muted);">WAF A+ & Audit</span></a>' +
        '</div>';
      var kpi = dash.querySelector('.kpi-grid');
      if (kpi) dash.insertBefore(suite, kpi); else dash.prepend(suite);
    }

    window.openCoreInstallModal = function() {
      var cmd = 'curl -sSL ' + window.location.origin + '/core/install.sh | bash';
      openModal(
        '<h3 style="margin:0 0 8px;">Nasadit VaultGrid Core na vlastní PC / Server</h3>' +
        '<p style="font-size:13px; color:var(--muted);">Spusťte tento příkaz na svém Linux/Ubuntu/WSL serveru:</p>' +
        '<input class="input mono" value="' + _esc(cmd) + '" readonly onclick="this.select(); navigator.clipboard.writeText(this.value); toast(\'Zkopírováno.\');" style="margin-bottom:12px;">' +
        '<a class="btn btn-primary" href="/api/agent/download-exe">Stáhnout Windows 11 .EXE Instalátor</a>'
      );
    };

    window.openCoreLicenseModal = function() {
      openModal(
        '<h3 style="margin:0 0 8px;">Aktivovat licenci VaultGrid Core</h3>' +
        '<p style="font-size:13px; color:var(--muted);">Během Bety použijte bezplatný klíč <code>VG-CORE-BETA-2027-FREE</code>:</p>' +
        '<input class="input mono" id="core-lic-inp" value="VG-CORE-BETA-2027-FREE" style="margin-bottom:12px;">' +
        '<button class="btn btn-primary" onclick="submitCoreLicense()">Aktivovat na tomto hardwaru</button>'
      );
    };

    window.submitCoreLicense = async function() {
      var r = await fetch('/api/core/activate-license', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ license_key: document.getElementById('core-lic-inp').value })
      });
      var d = await r.json();
      if (r.ok) { closeModal(); toast(d.message || 'Licence aktivována!'); }
      else toast(d.detail || 'Neplatný klíč', true);
    };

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
      else if (it.action === 'view' && typeof goView === 'function') goView(it.view);
      else if (it.action === 'fn') eval(it.code);
    };
  } catch (ex) {
    if (typeof toast === 'function') toast('UI v3 chyba: ' + ex.message, true);
    else alert('UI v3 chyba: ' + ex.message);
  }
}

if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', initVaultGridV3UI);
else initVaultGridV3UI();
</script>
"""

# ==============================================================================
# 3. 1-CLICK BASH INSTALÁTOR PRO VAULTGRID CORE NODE
# ==============================================================================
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
# 4. REGISTRACE ROUTERU & PŘÍMÉ NAPOJENÍ NA '/' (BEZ MIDDLEWARE KONFLIKTŮ)
# ==============================================================================
def register_vaultgrid_unified_core(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    PUBLIC_URL = ctx.get("PUBLIC_URL") or "https://vault-grid.onrender.com"
    require_user = ctx["require_user"]
    save_state = ctx["save_state"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]

    orig_index = None
    for idx, r in enumerate(list(app.router.routes)):
        if getattr(r, "path", None) == "/" and "GET" in (getattr(r, "methods", set()) or set()):
            orig_index = r.endpoint
            app.router.routes.pop(idx)
            break

    @app.get("/", response_class=HTMLResponse)
    async def unified_index_route(request: Request):
        if not orig_index:
            return HTMLResponse("Missing root handler", status_code=500)
        resp = await orig_index(request) if inspect.iscoroutinefunction(orig_index) else orig_index(request)
        if getattr(resp, "status_code", 200) == 200 and isinstance(resp, HTMLResponse):
            txt = resp.body.decode("utf-8", errors="ignore")
            if 'class="topbar"' in txt or 'class="panel topbar"' in txt:
                if "vg-unified-v3" not in txt and "</head>" in txt:
                    txt = txt.replace("</head>", UNIFIED_V3_CSS + "\n</head>", 1)
                if "vg-omnibar-overlay" not in txt and "</body>" in txt:
                    txt = txt.replace("</body>", UNIFIED_V3_SCRIPT + "\n</body>", 1)
                return HTMLResponse(txt)
        return resp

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
