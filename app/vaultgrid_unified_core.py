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

from app.ultra_ui_styles import ULTRA_CSS
from app.ultra_ui_app import ULTRA_CORE_VIEWS_HTML, ULTRA_CORE_JS
from app.ultra_ui_workspace import ULTRA_WORKSPACE_VIEWS_HTML, ULTRA_WORKSPACE_JS

ULTRA_SHELL_HTML = r"""<!DOCTYPE html>
<html lang="cs" data-theme="obsidian">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link rel="manifest" href="/manifest.json">
  <title>__BRAND_MAIN__ — VaultGrid OS v4.0 Ultra</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
  <style>__ULTRA_CSS__</style>
</head>
<body onclick="closeAllPopups()">
  <div class="vg-shell">
    <!-- SIDEBAR -->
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
          <span class="pill accent mono" style="font-size:10px;">__NODE_ID__</span>
        </div>

        <nav class="vg-nav-group">
          <div class="vg-nav-lbl">Správa systému</div>
          <div class="vg-nav-item active" id="nav-dashboard" onclick="goView('dashboard')">
            <span class="vg-nav-left"><span>⚡</span><span>Přehled & Telemetrie</span></span>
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
          <div class="vg-nav-item" id="nav-trash" onclick="goView('trash')">
            <span class="vg-nav-left"><span>🗑️</span><span>Koš</span></span>
          </div>
          <div class="vg-nav-item" id="nav-settings" onclick="goView('settings')">
            <span class="vg-nav-left"><span>⚙️</span><span>Nastavení & Témata</span></span>
          </div>
        </nav>

        <nav class="vg-nav-group">
          <div class="vg-nav-lbl">Moduly & Aplikace</div>
          <a class="vg-nav-item" href="/ai"><span class="vg-nav-left"><span>🤖</span><span>AI Studio</span></span></a>
          <a class="vg-nav-item" href="/rtc-pc"><span class="vg-nav-left"><span>⚡</span><span>P2P WebRTC Desktop</span></span></a>
          <a class="vg-nav-item" href="/delta"><span class="vg-nav-left"><span>📦</span><span>4MB Delta Sync</span></span></a>
          <a class="vg-nav-item" href="/my-pc"><span class="vg-nav-left"><span>🖥️</span><span>Moje PC (TeamViewer)</span></span></a>
          <a class="vg-nav-item" href="/byos"><span class="vg-nav-left"><span>🔗</span><span>Core & BYOS Pooly</span></span></a>
          <a class="vg-nav-item" href="/shop"><span class="vg-nav-left"><span>🏪</span><span>E-Shop 2.0 (QR 0%)</span></span></a>
          <a class="vg-nav-item" href="/pass"><span class="vg-nav-left"><span>🔐</span><span>VaultPass Trezor</span></span></a>
          <a class="vg-nav-item" href="/split"><span class="vg-nav-left"><span>💸</span><span>VaultSplit & Záruky</span></span></a>
          <a class="vg-nav-item" href="/factory"><span class="vg-nav-left"><span>🏭</span><span>Server Factory</span></span></a>
          <a class="vg-nav-item" href="/diagnostics"><span class="vg-nav-left"><span>🛡️</span><span>Self-Healing Strážce</span></span></a>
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
            <span>DB: <strong style="color:var(--ok);">SQLITE WAL</strong></span>
            <span>Uživatel: <strong id="sb-user-lbl" style="color:var(--text);">admin</strong></span>
          </div>
        </div>
        <button class="vg-btn" style="width:100%;" onclick="logoutNow()">Odhlásit se</button>
      </div>
    </aside>

    <!-- MAIN -->
    <div class="vg-main">
      <header class="vg-topbar">
        <div style="display:flex; align-items:center; gap:10px;">
          <button class="vg-btn vg-btn-sm" style="display:none;" id="btn-mobile-nav" onclick="event.stopPropagation(); toggleMobileNav()">☰</button>
          <div class="vg-omni-trigger" onclick="openOmnibar()">
            <span>🔍 Hledat soubory a akce...</span>
            <span class="vg-kbd" style="margin-left:auto;">Ctrl+K</span>
          </div>
        </div>

        <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
          <a class="vg-btn vg-btn-sm" href="/ai" style="color:#38bdf8;">🤖 AI Studio</a>
          <a class="vg-btn vg-btn-sm" href="/rtc-pc">⚡ WebRTC</a>
          <a class="vg-btn vg-btn-sm" href="/shop">🏪 E-Shop</a>
          <a class="vg-btn vg-btn-sm" href="/api/agent/download-exe" style="background:#38bdf8; color:#040711; font-weight:700;">⬇️ .EXE</a>
          <button class="vg-btn vg-btn-sm" onclick="cycleTheme()" title="Změnit téma vzhledu">🌓</button>
        </div>
      </header>

      <main class="vg-workspace">
        __CORE_VIEWS__
        __WORKSPACE_VIEWS__
      </main>
    </div>
  </div>

  <div class="vg-modal-bg" id="vg-modal-bg" onclick="if(event.target===this) closeModal()">
    <div class="vg-modal" id="vg-modal-body"></div>
  </div>
  <div class="vg-ctx" id="vg-ctx"></div>
  <div class="vg-omni-bg" id="vg-omni-bg" onclick="if(event.target===this) closeOmnibar()">
    <div class="vg-omni-box">
      <input class="vg-omni-inp" id="vg-omni-inp" placeholder="Napiš název souboru, funkci, příkaz..." oninput="onOmniInput(this.value)" onkeydown="onOmniKey(event)">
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
      d.style.borderColor = isErr ? 'var(--danger)' : 'var(--accent)';
      d.textContent = (isErr ? '⚠️ ' : '✅ ') + text;
      box.appendChild(d);
      setTimeout(() => { d.remove(); }, 3200);
    }

    function openModal(html) {
      document.getElementById('vg-modal-body').innerHTML = html;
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
        }
      } catch (e) {}
    }

    function cycleTheme() {
      const cur = document.documentElement.getAttribute('data-theme') || 'obsidian';
      const next = cur === 'obsidian' ? 'carbon' : (cur === 'carbon' ? 'light' : 'obsidian');
      document.documentElement.setAttribute('data-theme', next);
      localStorage.setItem('vg_theme', next);
      toast('Téma: ' + next);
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
      q = (q || '').trim().toLowerCase();
      omniIdx = 0;
      const staticActions = [
        { title: 'AI Studio', desc: 'Chytrý asistent a RAG nad soubory', icon: '🤖', action: () => location.href = '/ai' },
        { title: 'Přehled & Telemetrie', desc: 'Živé SVG grafy zatížení', icon: '⚡', action: () => goView('dashboard') },
        { title: 'VFS Explorer 4.0', desc: 'Správa souborů a delta upload', icon: '📁', action: () => goView('files') },
        { title: 'P2P WebRTC Desktop', desc: '60 FPS vzdálená plocha', icon: '⚡', action: () => location.href = '/rtc-pc' },
        { title: 'Server Factory', desc: 'Expedice nových uzlů', icon: '🏭', action: () => location.href = '/factory' },
        { title: 'VaultPass Trezor', desc: 'Šifrovaná hesla a dědictví', icon: '🔐', action: () => location.href = '/pass' },
        { title: 'VaultCommerce 2.0 (E-Shop)', desc: 'Prodej se 0% provizí', icon: '🏪', action: () => location.href = '/shop' },
      ];
      omniItems = staticActions.filter(a => !q || a.title.toLowerCase().includes(q) || a.desc.toLowerCase().includes(q));
      renderOmniList();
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
      it.action();
    }

    __ULTRA_CORE_JS__
    __ULTRA_WORKSPACE_JS__

    function initUltraApp() {
      const u = BOOT.user || {};
      const savedTheme = localStorage.getItem('vg_theme') || u.theme || 'obsidian';
      document.documentElement.setAttribute('data-theme', savedTheme);
      document.getElementById('sb-user-lbl').textContent = u.username || 'admin';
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
    current_user = ctx["current_user"]

    import main as _m

    # BULLSEYE FIX: Úplně přepíšeme build_bootstrap v main.py, aby nikdy nepadnul na chybějící 'label'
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
            def_tag = getattr(_m, "DEFAULT_EDITION_TAG", "Core Hardened")
            nid = getattr(_m, "NODE_ID", "master")

            if not user:
                return HTMLResponse(f"""<!DOCTYPE html>
<html lang="cs" data-theme="obsidian">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Přihlášení — {html.escape(def_name)}</title>
  <style>
    body {{ margin:0; min-height:100vh; display:grid; place-items:center; background:#050811; color:#f8fafc; font-family:Inter,system-ui,sans-serif; }}
    .box {{ width:340px; padding:32px; border-radius:18px; background:rgba(13,18,32,0.92); border:1px solid rgba(255,255,255,0.12); box-shadow:0 30px 70px rgba(0,0,0,0.6); }}
    .inp {{ width:100%; box-sizing:border-box; padding:11px 13px; border-radius:10px; background:#04060d; border:1px solid rgba(255,255,255,0.16); color:#fff; font-size:13.5px; margin-bottom:12px; outline:none; }}
    .inp:focus {{ border-color:#38bdf8; }}
    .btn {{ width:100%; padding:12px; border-radius:10px; border:none; background:linear-gradient(135deg,#38bdf8,#6366f1); color:#fff; font-weight:700; font-size:14px; cursor:pointer; }}
  </style>
</head>
<body>
  <div class="box">
    <div style="font-size:32px; text-align:center; margin-bottom:6px;">⚡</div>
    <h2 style="margin:0 0 4px; text-align:center; font-size:20px;">{html.escape(def_name)}</h2>
    <div style="font-size:12px; color:#94a3b8; text-align:center; margin-bottom:20px;">{html.escape(def_tag)} ({html.escape(nid)})</div>
    <form onsubmit="event.preventDefault(); fetch('/api/auth/login', {{method:'POST', headers:{{'Content-Type':'application/json'}}, body:JSON.stringify({{username:document.getElementById('u').value, password:document.getElementById('p').value}})}}).then(r=>r.ok ? location.reload() : alert('Neplatné jméno nebo heslo'));">
      <input class="inp" id="u" placeholder="Uživatel (admin)" required>
      <input class="inp" id="p" type="password" placeholder="Heslo" required>
      <button class="btn" type="submit">Přihlásit se do OS</button>
    </form>
    <div style="text-align:center; margin-top:16px; font-size:12px; color:#64748b;">VaultGrid OS v4.0 Ultra</div>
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
                f"<pre style='color:#ef4444;background:#050811;padding:30px;font-family:monospace;font-size:13px;'><h1>500 Internal Error v Ultra UI</h1>{html.escape(trace)}</pre>",
                status_code=500,
            )

    @router.get("/api/unified/omni-search")
    def omni_search(request: Request, q: str = ""):
        require_user(request)
        query = (q or "").strip().lower()
        items = [
            {"title": "P2P WebRTC Remote Desktop (30-60 FPS)", "desc": "Přímé PC ↔ Prohlížeč spojení bez bandwidthu přes server", "icon": "⚡", "category": "Remote", "action": "url", "url": "/rtc-pc"},
            {"title": "Moje PC (WS Fallback & WoL)", "desc": "Disky, PowerShell, Správce úloh a Wake-on-LAN", "icon": "🖥️", "category": "PC", "action": "url", "url": "/my-pc"},
            {"title": "Core & BYOS (1-Klik Párování & Pooly)", "desc": "Připoj vlastní PC 6místným kódem nebo vlastní HF/S3 úložiště", "icon": "🔗", "category": "Core", "action": "url", "url": "/byos"},
            {"title": "Edge Tunely & Zero-Trust Mesh VPN", "desc": "Vystav lokální služby přes HTTPS bez veřejné IP", "icon": "🌐", "category": "Síť", "action": "url", "url": "/tunnels"},
            {"title": "Time Machine (WORM Zálohy)", "desc": "Anti-Ransomware časové snímky Windows složek i Cloudu", "icon": "⏳", "category": "Zálohy", "action": "url", "url": "/timemachine"},
            {"title": "VaultSwarm (P2P Roj)", "desc": "Šifrované shardy na discích přátel", "icon": "🌐", "category": "Storage", "action": "url", "url": "/swarm"},
            {"title": "1-Click Docker App Store", "desc": "Nasazení služeb na vlastním uzlu", "icon": "📦", "category": "Apps", "action": "url", "url": "/apps"},
            {"title": "Security Shield (A+)", "desc": "WAF, Audit & Ochrana", "icon": "🛡️", "category": "Bezpečnost", "action": "url", "url": "/security"},
            {"title": "Stáhnout Windows .EXE Agent", "desc": "Virtuální disk V:\\ a PC Agent", "icon": "💻", "category": "Stažení", "action": "url", "url": "/api/agent/download-exe"},
        ]
        res = [it for it in items if not query or query in it["title"].lower() or query in it["desc"].lower()]
        for f in STATE.get("files", []):
            if f.get("trashed"):
                continue
            if not query or query in f["name"].lower():
                res.append({"title": f["name"], "desc": f.get("type") == "folder" ? "Složka ve VFS" : f"{f.get('size_bytes',0)} B", "icon": "📄", "category": "VFS", "action": "url", "url": f"/api/files/raw/{f['id']}"})
        return {"ok": True, "items": res[:15]}

    app.include_router(router)
