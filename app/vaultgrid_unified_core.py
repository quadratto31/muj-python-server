import os
import re
import json
import uuid
import html
import time
import traceback
from typing import Dict, Any
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.ultra_ui_styles import ULTRA_CSS
from app.ultra_ui_app import ULTRA_CORE_VIEWS_HTML, ULTRA_CORE_JS
from app.ultra_ui_workspace import ULTRA_WORKSPACE_VIEWS_HTML, ULTRA_WORKSPACE_JS

ULTRA_SHELL_HTML = r"""<!DOCTYPE html>
<html lang="cs" data-theme="__THEME__">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link rel="manifest" href="/manifest.json">
  <title>__BRAND_MAIN__ — VaultGrid OS v5.0 Loxone × Netflix Ultra</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
  <style>__ULTRA_CSS__</style>
</head>
<body onclick="closeAllPopups()">
  <div class="vg-shell">
    <!-- LEVÝ SIDEBAR -->
    <aside class="vg-sidebar" id="vg-sidebar">
      <div>
        <div class="vg-brand-row">
          <div style="display:flex; align-items:center; gap:9px;">
            <div class="vg-brand-logo">VG</div>
            <div>
              <strong style="font-size:14px; display:block; line-height:1.2;">__INSTANCE__</strong>
              <span style="font-size:11px; color:var(--text-dim);">__EDITION__</span>
            </div>
          </div>
          <span class="vg-pill accent mono" style="font-size:10px;">__NODE_ID__</span>
        </div>

        <nav class="vg-nav-group">
          <div class="vg-nav-lbl">Ovládací centrum</div>
          <div class="vg-nav-item active" id="nav-dashboard" onclick="goView('dashboard')">
            <span class="vg-nav-left"><span>🎛️</span><span>Loxone × Netflix Hub</span></span>
            <span class="vg-kbd">G D</span>
          </div>
          <div class="vg-nav-item" id="nav-files" onclick="goView('files')">
            <span class="vg-nav-left"><span>📁</span><span>VFS Explorer 4.0</span></span>
            <span class="vg-kbd">G F</span>
          </div>
          <div class="vg-nav-item" id="nav-studio" onclick="goView('studio')">
            <span class="vg-nav-left"><span>💻</span><span>Code & Web Studio</span></span>
            <span class="vg-kbd">G S</span>
          </div>
          <div class="vg-nav-item" id="nav-terminal" onclick="goView('terminal')">
            <span class="vg-nav-left"><span>⌨️</span><span>Konzole & Shell</span></span>
            <span class="vg-kbd">G T</span>
          </div>
          <div class="vg-nav-item" id="nav-users" onclick="goView('users')">
            <span class="vg-nav-left"><span>👥</span><span>Uživatelé & Tokeny</span></span>
          </div>
          <div class="vg-nav-item" id="nav-fleet" onclick="goView('fleet')">
            <span class="vg-nav-left"><span>🌐</span><span>UniFi Fleet NOC</span></span>
          </div>
          <div class="vg-nav-item" id="nav-trash" onclick="goView('trash')">
            <span class="vg-nav-left"><span>🗑️</span><span>Koš</span></span>
            <span class="vg-pill" id="sb-trash-cnt" style="font-size:10px;">0</span>
          </div>
          <div class="vg-nav-item" id="nav-settings" onclick="goView('settings')">
            <span class="vg-nav-left"><span>⚙️</span><span>Nastavení & Témata</span></span>
          </div>
        </nav>

        <nav class="vg-nav-group">
          <div class="vg-nav-lbl">Moduly & Systém</div>
          <a class="vg-nav-item" href="/rtc-pc"><span class="vg-nav-left"><span>⚡</span><span>P2P WebRTC (60 FPS)</span></span><span class="vg-pill ok" style="font-size:9px;">P2P</span></a>
          <a class="vg-nav-item" href="/delta"><span class="vg-nav-left"><span>📦</span><span>4MB Delta Sync</span></span></a>
          <a class="vg-nav-item" href="/my-pc"><span class="vg-nav-left"><span>🖥️</span><span>Moje PC & WoL</span></span></a>
          <a class="vg-nav-item" href="/byos"><span class="vg-nav-left"><span>🔗</span><span>Core & BYOS Pooly</span></span></a>
          <a class="vg-nav-item" href="/tunnels"><span class="vg-nav-left"><span>🌐</span><span>Edge Tunely</span></span></a>
          <a class="vg-nav-item" href="/timemachine"><span class="vg-nav-left"><span>⏳</span><span>WORM Time Machine</span></span></a>
          <a class="vg-nav-item" href="/ai"><span class="vg-nav-left"><span>🤖</span><span>AI Studio</span></span></a>
          <a class="vg-nav-item" href="/shop"><span class="vg-nav-left"><span>🏪</span><span>E-Shop 2.0 (QR 0%)</span></span></a>
          <a class="vg-nav-item" href="/pass"><span class="vg-nav-left"><span>🔐</span><span>VaultPass Trezor</span></span></a>
          <a class="vg-nav-item" href="/cinema"><span class="vg-nav-left"><span>🍿</span><span>Cinema PRO & VR</span></span></a>
          <a class="vg-nav-item" href="/factory"><span class="vg-nav-left"><span>🏭</span><span>Server Factory</span></span></a>
          <a class="vg-nav-item" href="/diagnostics"><span class="vg-nav-left"><span>🩺</span><span>Self-Healing Strážce</span></span></a>
        </nav>
      </div>

      <div>
        <div style="padding:12px; border-radius:12px; background:var(--bg-elev); border:1px solid var(--border); margin-bottom:10px;">
          <div style="display:flex; justify-content:space-between; font-size:11px; color:var(--text-muted);">
            <span>VFS Kapacita</span>
            <strong id="sb-quota" class="mono" style="color:var(--text);">0 MB</strong>
          </div>
          <div class="vg-meter"><div class="vg-meter-bar" id="sb-meter" style="width:3%;"></div></div>
          <div style="display:flex; justify-content:space-between; font-size:10.5px; color:var(--text-dim);">
            <span>DB: <strong style="color:var(--loxone);">SQLITE WAL</strong></span>
            <span>Uživatel: <strong id="sb-user-lbl" style="color:var(--text);">admin</strong></span>
          </div>
        </div>
        <button class="vg-btn" style="width:100%;" onclick="logoutNow()">Odhlásit se</button>
      </div>
    </aside>

    <!-- HLAVNÍ PANEL -->
    <div class="vg-main">
      <header class="vg-topbar">
        <div style="display:flex; align-items:center; gap:10px;">
          <button class="vg-btn vg-btn-sm" style="display:none;" id="btn-mobile-nav" onclick="event.stopPropagation(); toggleMobileNav()">☰</button>
          <div class="vg-omni-trigger" onclick="openOmnibar()">
            <span>🔍 Hledat soubory a funkce...</span>
            <span class="vg-kbd" style="margin-left:auto;">Ctrl+K</span>
          </div>
        </div>

        <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
          <a class="vg-btn vg-btn-sm" href="/rtc-pc" style="color:var(--accent);">⚡ WebRTC</a>
          <a class="vg-btn vg-btn-sm" href="/ai">🤖 AI</a>
          <a class="vg-btn vg-btn-sm" href="/cinema">🍿 Kino</a>
          <a class="vg-btn vg-btn-sm" href="/shop">🏪 E-Shop</a>
          <a class="vg-btn vg-btn-sm vg-btn-loxone" href="/api/agent/download-exe">⬇️ .EXE</a>
          <button class="vg-btn vg-btn-sm" onclick="cycleTheme()" title="Přepnout motiv (Obsidian / Cinema / Light)">🌓</button>
        </div>
      </header>

      <main class="vg-workspace">
        __CORE_VIEWS__
        __WORKSPACE_VIEWS__
      </main>
    </div>
  </div>

  <!-- MODALY, KONTEXTOVÉ MENU, OMNIBAR, TOASTY -->
  <div class="vg-modal-bg" id="vg-modal-bg" onclick="if(event.target===this) closeModal()">
    <div class="vg-modal" id="vg-modal-body"></div>
  </div>
  <div class="vg-ctx" id="vg-ctx"></div>
  <div class="vg-omni-bg" id="vg-omni-bg" onclick="if(event.target===this) closeOmnibar()">
    <div class="vg-omni-box">
      <input class="vg-omni-inp" id="vg-omni-inp" placeholder="Napiš název souboru, funkci nebo příkaz..." oninput="onOmniInput(this.value)" onkeydown="onOmniKey(event)">
      <div class="vg-omni-list" id="vg-omni-list"></div>
    </div>
  </div>
  <div class="vg-toast-stack" id="vg-toast-stack"></div>

  <script>
    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    let BOOT = __BOOTSTRAP_JSON__;
    let ACTIVE_VIEW = 'dashboard';

    function toast(text, isErr) {
      const box = document.getElementById('vg-toast-stack');
      const d = document.createElement('div');
      d.className = 'vg-toast';
      d.style.borderColor = isErr ? 'var(--danger)' : 'var(--loxone)';
      d.textContent = (isErr ? '⚠️ ' : '✅ ') + text;
      box.appendChild(d);
      setTimeout(() => { d.remove(); }, 3200);
    }

    function openModal(innerHtml) {
      document.getElementById('vg-modal-body').innerHTML = innerHtml;
      document.getElementById('vg-modal-bg').style.display = 'flex';
    }
    function closeModal() {
      document.getElementById('vg-modal-bg').style.display = 'none';
      document.getElementById('vg-modal-body').innerHTML = '';
    }
    function closeAllPopups() {
      const ctx = document.getElementById('vg-ctx');
      if (ctx) ctx.style.display = 'none';
    }
    function toggleMobileNav() {
      document.getElementById('vg-sidebar').classList.toggle('open');
    }

    function goView(viewId) {
      ACTIVE_VIEW = viewId;
      document.querySelectorAll('.vg-view').forEach(v => v.classList.toggle('active', v.id === 'v-' + viewId));
      document.querySelectorAll('.vg-nav-item').forEach(n => n.classList.toggle('active', n.id === 'nav-' + viewId));
      document.getElementById('vg-sidebar')?.classList.remove('open');
      window.scrollTo({ top: 0, behavior: 'smooth' });

      if (viewId === 'dashboard') renderDashboardCore();
      else if (viewId === 'files') renderVfs();
      else if (viewId === 'studio') { renderStudioSelect(); if (!STUDIO_CUR_ID && BOOT.files.length) openStudioTab(BOOT.files[0].id); }
      else if (viewId === 'users') renderUsersAndTokens();
      else if (viewId === 'fleet') renderFleetNoc();
      else if (viewId === 'trash') renderTrash();
      else if (viewId === 'settings') renderSettingsCore();
    }

    async function refreshBootstrap() {
      try {
        const r = await fetch('/api/bootstrap');
        if (r.ok) {
          BOOT = await r.json();
          renderDashboardCore();
          if (ACTIVE_VIEW === 'files') renderVfs();
          else if (ACTIVE_VIEW === 'trash') renderTrash();
          else if (ACTIVE_VIEW === 'users') renderUsersAndTokens();
          else if (ACTIVE_VIEW === 'fleet') renderFleetNoc();
        }
      } catch (e) {}
    }

    function cycleTheme() {
      const cur = document.documentElement.getAttribute('data-theme') || 'obsidian';
      const next = cur === 'obsidian' ? 'cinema' : (cur === 'cinema' ? 'light' : 'obsidian');
      document.documentElement.setAttribute('data-theme', next);
      localStorage.setItem('vg_theme', next);
      toast('Motiv: ' + next);
    }

    async function logoutNow() {
      await fetch('/api/auth/logout', { method: 'POST' });
      location.reload();
    }

    let omniItems = [], omniIdx = 0;
    const omniBg = document.getElementById('vg-omni-bg');
    const omniInp = document.getElementById('vg-omni-inp');
    const omniList = document.getElementById('vg-omni-list');

    function openOmnibar() {
      omniBg.style.display = 'flex';
      omniInp.value = '';
      onOmniInput('');
      omniInp.focus();
    }
    function closeOmnibar() { omniBg.style.display = 'none'; }

    async function onOmniInput(q) {
      try {
        const r = await fetch('/api/unified/omni-search?q=' + encodeURIComponent((q || '').trim()));
        const d = await r.json();
        omniItems = d.items || [];
        omniIdx = 0;
        renderOmniList();
      } catch (e) {}
    }

    function renderOmniList() {
      if (!omniItems.length) {
        omniList.innerHTML = '<div style="padding:16px; text-align:center; color:var(--text-dim);">Nic nenalezeno.</div>';
        return;
      }
      omniList.innerHTML = omniItems.map((it, idx) => `
        <div class="vg-omni-row ${idx === omniIdx ? 'sel' : ''}" onclick="runOmni(${idx})">
          <div>
            <strong style="font-size:13px;">${it.icon} ${esc(it.title)}</strong>
            <div style="font-size:11.5px; color:var(--text-muted);">${esc(it.desc)}</div>
          </div>
          <span class="vg-kbd">Enter</span>
        </div>
      `).join('');
    }

    function onOmniKey(e) {
      if (e.key === 'ArrowDown') { e.preventDefault(); omniIdx = (omniIdx + 1) % Math.max(1, omniItems.length); renderOmniList(); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); omniIdx = (omniIdx - 1 + omniItems.length) % Math.max(1, omniItems.length); renderOmniList(); }
      else if (e.key === 'Enter' && omniItems[omniIdx]) { e.preventDefault(); runOmni(omniIdx); }
      else if (e.key === 'Escape') { closeOmnibar(); }
    }

    function runOmni(idx) {
      const it = omniItems[idx];
      if (!it) return;
      closeOmnibar();
      if (it.action === 'url' && it.url) window.location.href = it.url;
      else if (it.action === 'view' && it.view) goView(it.view);
    }

    let gPrefix = false, gTimer = null;
    document.addEventListener('keydown', (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        omniBg.style.display === 'flex' ? closeOmnibar() : openOmnibar();
        return;
      }
      if (e.key === 'Escape') {
        closeOmnibar(); closeModal(); closeAllPopups();
        return;
      }
      if (document.activeElement && ['INPUT', 'TEXTAREA', 'SELECT'].includes(document.activeElement.tagName)) return;
      if (e.key.toLowerCase() === 'g') {
        gPrefix = true;
        clearTimeout(gTimer);
        gTimer = setTimeout(() => { gPrefix = false; }, 1000);
        return;
      }
      if (gPrefix) {
        gPrefix = false;
        const k = e.key.toLowerCase();
        if (k === 'd') goView('dashboard');
        else if (k === 'f') goView('files');
        else if (k === 's') goView('studio');
        else if (k === 't') goView('terminal');
      }
    });

    __ULTRA_CORE_JS__
    __ULTRA_WORKSPACE_JS__

    function initUltraApp() {
      const u = BOOT.user || {};
      const savedTheme = localStorage.getItem('vg_theme') || u.theme || 'obsidian';
      document.documentElement.setAttribute('data-theme', savedTheme);
      document.getElementById('sb-user-lbl').textContent = u.username || 'admin';
      if (window.innerWidth <= 960) {
        const mb = document.getElementById('btn-mobile-nav');
        if (mb) mb.style.display = 'inline-flex';
      }
      goView('dashboard');
      startTelemetryStream();
    }

    initUltraApp();
  </script>
</body>
</html>
"""


def register_vaultgrid_unified_core(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]

    import main as _m

    def _bulletproof_build_bootstrap(user):
        tokens = []
        for t in STATE.get("api_tokens", []):
            if not isinstance(t, dict):
                continue
            lbl = t.get("label") or t.get("name") or t.get("id") or "Token"
            tok = str(t.get("token") or "")
            masked = (tok[:10] + "..." + tok[-4:]) if len(tok) > 14 else "****************"
            tokens.append({
                "id": t.get("id", "tok_x"),
                "label": lbl,
                "masked": masked,
                "created_at": t.get("created_at", _m.now_iso()),
            })

        return {
            "config": STATE.get("config", {}),
            "user": {k: v for k, v in user.items() if k not in ("password_hash", "totp_secret")},
            "supabase_connected": bool(_m.supabase),
            "hf_connected": bool(_m.hf_api),
            "hf_repo": _m.HF_STORAGE_POOL[0] if _m.HF_STORAGE_POOL else "default",
            "storage_used_bytes": sum(int(f.get("size_bytes", 0)) for f in STATE.get("files", []) if f.get("type") == "file" and not f.get("trashed")),
            "plans": _m.PLANS,
            "files": [f for f in STATE.get("files", []) if not f.get("trashed")],
            "storage_pools": [{k: v for k, v in p.items() if k != "token"} for p in STATE.get("storage_pools", [])],
            "users": [{k: v for k, v in usr.items() if k != "password_hash"} for usr in _m.sb_list_users()],
            "audit_logs": STATE.get("audit_logs", [])[:40],
            "fleet_nodes": STATE.get("fleet_nodes", {}),
            "api_tokens": tokens,
        }

    _m.build_bootstrap = _bulletproof_build_bootstrap

    app.router.routes[:] = [
        r for r in app.router.routes
        if not (getattr(r, "path", None) == "/" and "GET" in (getattr(r, "methods", set()) or set()))
    ]

    @app.get("/", response_class=HTMLResponse)
    def ultra_index_route(request: Request):
        try:
            is_master = getattr(_m, "IS_MASTER_NODE", True)
            if not is_master and not STATE.get("config", {}).get("setup_completed", False):
                from fastapi.responses import RedirectResponse
                return RedirectResponse(url="/setup", status_code=302)

            user = current_user(request)
            def_name = getattr(_m, "DEFAULT_INSTANCE_NAME", "VaultGrid OS")
            def_tag = getattr(_m, "DEFAULT_EDITION_TAG", "Loxone × Netflix Ultra")
            nid = getattr(_m, "NODE_ID", "master")

            if not user:
                return HTMLResponse(f"""<!DOCTYPE html>
<html lang="cs" data-theme="obsidian">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Přihlášení — {html.escape(def_name)}</title>
  <style>
    body {{ margin:0; min-height:100vh; display:grid; place-items:center; background:#05070B; background-image:radial-gradient(circle at 20% 20%, rgba(56,189,248,0.16), transparent 45%), radial-gradient(circle at 80% 80%, rgba(105,195,80,0.14), transparent 45%); color:#f8fafc; font-family:Inter,system-ui,sans-serif; }}
    .box {{ width:360px; padding:34px; border-radius:22px; background:rgba(12,17,28,0.92); border:1px solid rgba(255,255,255,0.12); border-top:1px solid rgba(255,255,255,0.22); backdrop-filter:blur(24px); box-shadow:0 30px 80px rgba(0,0,0,0.7); }}
    .inp {{ width:100%; box-sizing:border-box; padding:12px 14px; border-radius:11px; background:#04060B; border:1px solid rgba(255,255,255,0.16); color:#fff; font-size:13.5px; margin-bottom:12px; outline:none; }}
    .inp:focus {{ border-color:#38bdf8; }}
    .btn {{ width:100%; padding:13px; border-radius:11px; border:none; background:linear-gradient(135deg,#69C350,#10B981); color:#04070B; font-weight:800; font-size:14px; cursor:pointer; }}
  </style>
</head>
<body>
  <div class="box">
    <div style="width:46px;height:46px;margin:0 auto 12px;border-radius:13px;background:linear-gradient(135deg,#69C350,#38bdf8);display:grid;place-items:center;font-weight:900;color:#04070B;font-size:18px;">VG</div>
    <h2 style="margin:0 0 4px; text-align:center; font-size:21px;">{html.escape(def_name)}</h2>
    <div style="font-size:12px; color:#94a3b8; text-align:center; margin-bottom:22px;">{html.escape(def_tag)} ({html.escape(nid)})</div>
    <form onsubmit="event.preventDefault(); fetch('/api/auth/login', {{method:'POST', headers:{{'Content-Type':'application/json'}}, body:JSON.stringify({{username:document.getElementById('u').value, password:document.getElementById('p').value}})}}).then(r=>r.ok ? location.reload() : alert('Neplatné jméno nebo heslo'));">
      <input class="inp" id="u" placeholder="Uživatel (admin)" required>
      <input class="inp" id="p" type="password" placeholder="Heslo" required>
      <button class="btn" type="submit">Vstoupit do systému</button>
    </form>
  </div>
</body>
</html>""")

            boot = _m.build_bootstrap(user)
            safe_json_fn = getattr(_m, "safe_json_for_html", lambda x: json.dumps(x, default=str))

            page = (
                ULTRA_SHELL_HTML
                .replace("__THEME__", html.escape(user.get("theme") or STATE.get("config", {}).get("theme", "obsidian")))
                .replace("__INSTANCE__", html.escape(STATE.get("config", {}).get("instance_name", def_name)))
                .replace("__EDITION__", html.escape(STATE.get("config", {}).get("edition_tag", def_tag)))
                .replace("__NODE_ID__", html.escape(nid))
                .replace("__ULTRA_CSS__", ULTRA_CSS)
                .replace("__CORE_VIEWS__", ULTRA_CORE_VIEWS_HTML)
                .replace("__WORKSPACE_VIEWS__", ULTRA_WORKSPACE_VIEWS_HTML)
                .replace("__BOOTSTRAP_JSON__", safe_json_fn(boot))
                .replace("__ULTRA_CORE_JS__", ULTRA_CORE_JS)
                .replace("__ULTRA_WORKSPACE_JS__", ULTRA_WORKSPACE_JS)
            )
            return HTMLResponse(page)
        except Exception:
            trace = traceback.format_exc()
            return HTMLResponse(
                f"<pre style='color:#ef4444;background:#05070B;padding:30px;font-family:monospace;font-size:13px;'><h1>500 Internal Error v Ultra UI</h1>{html.escape(trace)}</pre>",
                status_code=500,
            )

    @router.get("/api/unified/omni-search")
    def omni_search(request: Request, q: str = ""):
        require_user(request)
        query = (q or "").strip().lower()
        items = [
            {"title": "Loxone × Netflix Hub (Dashboard)", "desc": "Přehled, živé kruhové budíky a řady karet", "icon": "🎛️", "category": "Pohled", "action": "view", "view": "dashboard"},
            {"title": "VFS Explorer 4.0 (Soubory)", "desc": "Správce souborů a 4MB Delta nahrávání", "icon": "📁", "category": "Pohled", "action": "view", "view": "files"},
            {"title": "Code & Live Web Studio", "desc": "Editor kódu s živým náhledem", "icon": "💻", "category": "Pohled", "action": "view", "view": "studio"},
            {"title": "Konzole & Shell", "desc": "Diagnostické příkazy systému", "icon": "⌨️", "category": "Pohled", "action": "view", "view": "terminal"},
            {"title": "AI Studio", "desc": "Chytrý asistent a RAG nad soubory", "icon": "🤖", "category": "AI", "action": "url", "url": "/ai"},
            {"title": "P2P WebRTC Remote Desktop (60 FPS)", "desc": "Přímé PC ↔ Prohlížeč spojení", "icon": "⚡", "category": "Remote", "action": "url", "url": "/rtc-pc"},
            {"title": "4MB Block-Level Delta Sync", "desc": "Deduplikované nahrávání obřích souborů", "icon": "📦", "category": "Storage", "action": "url", "url": "/delta"},
            {"title": "Moje PC & Wake-on-LAN", "desc": "Disky PC, PowerShell, probuzení po síti", "icon": "🖥️", "category": "PC", "action": "url", "url": "/my-pc"},
            {"title": "Core & BYOS Pooly", "desc": "1-Klik párování a vlastní disky", "icon": "🔗", "category": "Core", "action": "url", "url": "/byos"},
            {"title": "Edge HTTPS Tunely", "desc": "Vystavení lokálních služeb bez veřejné IP", "icon": "🌐", "category": "Síť", "action": "url", "url": "/tunnels"},
            {"title": "WORM Time Machine", "desc": "Anti-Ransomware zálohy složek a cloudu", "icon": "⏳", "category": "Zálohy", "action": "url", "url": "/timemachine"},
            {"title": "VaultPass Trezor hesel", "desc": "AES-256-GCM šifrovaná hesla a dědictví", "icon": "🔐", "category": "Bezpečnost", "action": "url", "url": "/pass"},
            {"title": "VaultCommerce 2.0 (E-Shop)", "desc": "Prodej ze složky VFS s 0 % provize", "icon": "🏪", "category": "Byznys", "action": "url", "url": "/shop"},
            {"title": "VaultFlix Cinema PRO & VR", "desc": "Watch Party kino a 3D plátno", "icon": "🍿", "category": "Média", "action": "url", "url": "/cinema"},
            {"title": "Server Factory", "desc": "Autonomní expedice nových uzlů", "icon": "🏭", "category": "Fleet", "action": "url", "url": "/factory"},
            {"title": "Self-Healing & Diagnostika", "desc": "Samoopravný strážce a oprava WebDAV", "icon": "🩺", "category": "System", "action": "url", "url": "/diagnostics"},
            {"title": "Stáhnout Windows .EXE Agent", "desc": "Virtuální disk V:\\ a PC Agent", "icon": "⬇️", "category": "Stažení", "action": "url", "url": "/api/agent/download-exe"},
        ]
        res = []
        for it in items:
            if not query or query in it["title"].lower() or query in it["desc"].lower():
                res.append(it)
        for f in STATE.get("files", []):
            if f.get("trashed"):
                continue
            if not query or query in f["name"].lower():
                desc_str = "Složka ve VFS" if f.get("type") == "folder" else f"{f.get('size_bytes', 0)} B"
                res.append({"title": f["name"], "desc": desc_str, "icon": "📄", "category": "VFS", "action": "url", "url": f"/api/files/raw/{f['id']}"})
        return {"ok": True, "items": res[:15]}

    app.include_router(router)
