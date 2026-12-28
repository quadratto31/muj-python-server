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
        return {
            "config": STATE.get("config", {}),
            "user": {k: v for k, v in user.items() if k not in ("password_hash", "totp_secret")},
            "supabase_connected": bool(_m.supabase),
            "hf_connected": bool(_m.hf_api),
            "hf_repo": _m.HF_STORAGE_POOL[0] if _m.HF_STORAGE_POOL else "local",
            "storage_used_bytes": sum(int(f.get("size_bytes", 0)) for f in STATE.get("files", []) if f.get("type") == "file" and not f.get("trashed")),
            "plans": _m.PLANS,
            "files": [f for f in STATE.get("files", []) if not f.get("trashed")],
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
    def horizon_v6_index(request: Request):
        try:
            is_master = getattr(_m, "IS_MASTER_NODE", True)
            if not is_master and not STATE.get("config", {}).get("setup_completed", False):
                return RedirectResponse(url="/setup", status_code=302)

            user = current_user(request)
            def_name = getattr(_m, "DEFAULT_INSTANCE_NAME", "VaultGrid Horizon")
            nid = getattr(_m, "NODE_ID", "master")

            if not user:
                return HTMLResponse(f"""<!DOCTYPE html>
<html lang="cs" data-theme="obsidian">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Přihlášení — {html.escape(def_name)}</title>
  <style>
    body {{ margin:0; min-height:100vh; display:grid; place-items:center; background:#04060A; background-image:radial-gradient(circle at 20% 20%, rgba(56,189,248,0.18), transparent 45%), radial-gradient(circle at 80% 80%, rgba(105,195,80,0.16), transparent 45%); color:#f8fafc; font-family:Inter,system-ui,sans-serif; }}
    .box {{ width:360px; padding:34px; border-radius:24px; background:rgba(12,17,29,0.92); border:1px solid rgba(255,255,255,0.12); border-top:1px solid rgba(255,255,255,0.22); backdrop-filter:blur(26px); box-shadow:0 30px 80px rgba(0,0,0,0.75); }}
    .inp {{ width:100%; box-sizing:border-box; padding:12px 14px; border-radius:11px; background:#030509; border:1px solid rgba(255,255,255,0.16); color:#fff; font-size:13.5px; margin-bottom:12px; outline:none; }}
    .inp:focus {{ border-color:#38bdf8; }}
    .btn {{ width:100%; padding:13px; border-radius:11px; border:none; background:linear-gradient(135deg,#69C350,#10B981); color:#04070B; font-weight:800; font-size:14px; cursor:pointer; }}
  </style>
</head>
<body>
  <div class="box">
    <div style="width:48px;height:48px;margin:0 auto 12px;border-radius:14px;background:linear-gradient(135deg,#69C350,#38bdf8);display:grid;place-items:center;font-weight:900;color:#04070B;font-size:18px;">VG</div>
    <h2 style="margin:0 0 4px; text-align:center; font-size:21px;">{html.escape(def_name)}</h2>
    <div style="font-size:12px; color:#94a3b8; text-align:center; margin-bottom:22px;">Horizon v6.0 ({html.escape(nid)})</div>
    <form onsubmit="event.preventDefault(); fetch('/api/auth/login', {{method:'POST', headers:{{'Content-Type':'application/json'}}, body:JSON.stringify({{username:document.getElementById('u').value, password:document.getElementById('p').value}})}}).then(r=>r.ok ? location.reload() : alert('Neplatné údaje'));">
      <input class="inp" id="u" placeholder="Uživatel (admin)" required>
      <input class="inp" id="p" type="password" placeholder="Heslo" required>
      <button class="btn" type="submit">Vstoupit do Horizon OS</button>
    </form>
  </div>
</body>
</html>""")

            boot = _safe_bootstrap(user)
            safe_json = getattr(_m, "safe_json_for_html", lambda x: json.dumps(x, default=str))

            page = (
                HORIZON_SHELL_HTML
                .replace("__THEME__", html.escape(user.get("theme") or STATE.get("config", {}).get("theme", "obsidian")))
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
                f"<pre style='color:#ef4444;background:#04060A;padding:30px;font-family:monospace;font-size:13px;'><h1>500 Horizon v6.0</h1>{html.escape(trace)}</pre>",
                status_code=500,
            )

    app.include_router(router)
