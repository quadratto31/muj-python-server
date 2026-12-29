import json
import html
import traceback
from typing import Dict, Any
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.os_v6_styles import OS_V6_CSS
from app.os_v6_apps_core import APPS_CORE_HTML, APPS_CORE_JS
from app.os_v6_apps_media import APPS_MEDIA_HTML, APPS_MEDIA_JS
from app.os_v6_shell import HORIZON_SHELL_HTML


def register_vaultgrid_unified_core(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    current_user = ctx["current_user"]

    import main as _m

    def _safe_bootstrap(user):
        can_access = getattr(_m, "can_access_item", lambda usr, it: True)
        uname = str(user.get("username") or "").lower()
        tokens = []
        for t in STATE.get("api_tokens", []):
            if not isinstance(t, dict):
                continue
            tok = str(t.get("token") or "")
            masked = (tok[:10] + "..." + tok[-4:]) if len(tok) > 14 else "****"
            tokens.append({
                "id": t.get("id", "tok_x"),
                "label": t.get("label") or t.get("name") or "Token",
                "masked": masked,
                "created_at": t.get("created_at", _m.now_iso()),
            })
        user_prefs = STATE.get("v6_prefs", {}).get(uname, {})
        safe_user = {k: v for k, v in user.items() if k not in ("password_hash", "totp_secret")}
        if user_prefs.get("theme"):
            safe_user["theme"] = user_prefs["theme"]

        return {
            "config": STATE.get("config", {}),
            "user": safe_user,
            "prefs": user_prefs,
            "v6_favorites": STATE.get("v6_favorites", {}).get(uname, []),
            "supabase_connected": bool(_m.supabase),
            "hf_connected": bool(_m.hf_api),
            "hf_repo": _m.HF_STORAGE_POOL[0] if _m.HF_STORAGE_POOL else "local",
            "storage_used_bytes": sum(int(f.get("size_bytes", 0)) for f in STATE.get("files", []) if f.get("type") == "file" and not f.get("trashed")),
            "plans": _m.PLANS,
            "files": [f for f in STATE.get("files", []) if can_access(user, f)],
            "storage_pools": [{k: v for k, v in p.items() if k != "token"} for p in STATE.get("storage_pools", [])],
            "users": [{k: v for k, v in usr.items() if k != "password_hash"} for usr in _m.sb_list_users()],
            "audit_logs": STATE.get("audit_logs", [])[:40],
            "fleet_nodes": STATE.get("fleet_nodes", {}),
            "api_tokens": tokens,
        }

    _m.build_bootstrap = _safe_bootstrap

    app.router.routes[:] = [
        r for r in app.router.routes
        if not (getattr(r, "path", None) == "/" and "GET" in (getattr(r, "methods", set()) or set()))
    ]

    @app.get("/", response_class=HTMLResponse)
    def vaultgrid_suite_index(request: Request):
        try:
            is_master = getattr(_m, "IS_MASTER_NODE", True)
            if not is_master and not STATE.get("config", {}).get("setup_completed", False):
                return RedirectResponse(url="/setup", status_code=302)

            user = current_user(request)
            def_name = getattr(_m, "DEFAULT_INSTANCE_NAME", "VaultGrid Cloud")
            nid = getattr(_m, "NODE_ID", "master")

            if not user:
                return HTMLResponse(f"""<!DOCTYPE html>
<html lang="cs" data-theme="obsidian">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Přihlášení — {html.escape(def_name)}</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@500;600;700;800;900&display=swap" rel="stylesheet">
  <style>
    body {{ margin:0; min-height:100vh; display:grid; place-items:center; background:#05070C;
      background-image:radial-gradient(circle at 18% 18%, rgba(56,189,248,0.16), transparent 45%),
                       radial-gradient(circle at 82% 82%, rgba(34,197,94,0.13), transparent 45%);
      color:#f8fafc; font-family:Inter,system-ui,sans-serif; }}
    .box {{ width:min(380px,92vw); padding:34px; border-radius:24px; background:rgba(13,18,30,0.92);
      border:1px solid rgba(255,255,255,0.1); border-top:1px solid rgba(255,255,255,0.2);
      backdrop-filter:blur(26px); box-shadow:0 30px 80px rgba(0,0,0,0.75); box-sizing:border-box; }}
    .logo {{ width:48px; height:48px; margin:0 auto 14px; border-radius:14px;
      background:linear-gradient(135deg,#38BDF8,#6366F1); display:grid; place-items:center;
      color:#fff; box-shadow:0 10px 28px rgba(56,189,248,0.3); }}
    .inp {{ width:100%; box-sizing:border-box; padding:12px 14px; border-radius:11px; background:#03050A;
      border:1px solid rgba(255,255,255,0.14); color:#fff; font-size:13.5px; margin-bottom:12px; outline:none; }}
    .inp:focus {{ border-color:#38BDF8; box-shadow:0 0 0 3px rgba(56,189,248,0.15); }}
    .btn {{ width:100%; padding:13px; border-radius:11px; border:none;
      background:linear-gradient(135deg,#38BDF8,#6366F1); color:#fff; font-weight:800; font-size:14px; cursor:pointer; }}
    .err {{ display:none; padding:9px 12px; border-radius:10px; background:rgba(239,68,68,0.15);
      border:1px solid rgba(239,68,68,0.35); color:#FCA5A5; font-size:12.5px; margin-bottom:12px; text-align:center; }}
  </style>
</head>
<body>
  <div class="box">
    <div class="logo">
      <svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2L3 7v10l9 5 9-5V7l-9-5z"/><path d="M3 7l9 5 9-5"/><path d="M12 22V12"/></svg>
    </div>
    <h2 style="margin:0 0 4px; text-align:center; font-size:21px; font-weight:900;">{html.escape(def_name)}</h2>
    <div style="font-size:12px; color:#94a3b8; text-align:center; margin-bottom:22px;">VaultGrid Suite • uzel {html.escape(nid)}</div>
    <div class="err" id="lg-err">Neplatné přihlašovací údaje</div>
    <form onsubmit="doLogin(event)">
      <input class="inp" id="u" placeholder="Uživatelské jméno nebo e-mail" autocomplete="username" required>
      <div style="position:relative;">
        <input class="inp" id="p" type="password" placeholder="Heslo" autocomplete="current-password" required style="padding-right:64px;">
        <button type="button" onclick="const el=document.getElementById('p');el.type=el.type==='password'?'text':'password';" style="position:absolute;right:10px;top:9px;background:none;border:none;color:#94a3b8;font-size:11.5px;font-weight:700;cursor:pointer;">Zobrazit</button>
      </div>
      <button class="btn" id="lg-btn" type="submit">Přihlásit se</button>
    </form>
  </div>
  <script>
    async function doLogin(e) {{
      e.preventDefault();
      const err = document.getElementById('lg-err'), btn = document.getElementById('lg-btn');
      err.style.display = 'none'; btn.disabled = true; btn.textContent = 'Ověřuji...';
      try {{
        const r = await fetch('/api/auth/login', {{
          method: 'POST', headers: {{'Content-Type': 'application/json'}},
          body: JSON.stringify({{username: document.getElementById('u').value, password: document.getElementById('p').value}})
        }});
        if (r.ok) location.reload();
        else {{ err.style.display = 'block'; btn.disabled = false; btn.textContent = 'Přihlásit se'; }}
      }} catch (ex) {{ err.style.display = 'block'; btn.disabled = false; btn.textContent = 'Přihlásit se'; }}
    }}
  </script>
</body>
</html>""")

            boot = _safe_bootstrap(user)
            safe_json = getattr(_m, "safe_json_for_html", lambda x: json.dumps(x, default=str))
            active_theme = boot["user"].get("theme") or STATE.get("config", {}).get("theme", "obsidian")

            page = (
                HORIZON_SHELL_HTML
                .replace("__THEME__", html.escape(active_theme))
                .replace("__INSTANCE__", html.escape(STATE.get("config", {}).get("instance_name", def_name)))
                .replace("__NODE_ID__", html.escape(nid))
                .replace("__OS_V6_CSS__", OS_V6_CSS)
                .replace("__APPS_CORE_HTML__", APPS_CORE_HTML)
                .replace("__APPS_MEDIA_HTML__", APPS_MEDIA_HTML)
                .replace("__APPS_CORE_JS__", APPS_CORE_JS)
                .replace("__APPS_MEDIA_JS__", APPS_MEDIA_JS)
                .replace("__BOOTSTRAP_JSON__", safe_json(boot))
            )
            return HTMLResponse(page)
        except Exception:
            trace = traceback.format_exc()
            return HTMLResponse(
                f"<pre style='color:#ef4444;background:#05070C;padding:30px;font-family:monospace;font-size:13px;'><h1>500 VaultGrid Core</h1>{html.escape(trace)}</pre>",
                status_code=500,
            )

    app.include_router(router)
