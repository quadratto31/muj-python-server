import uuid
import secrets
from typing import Dict, Any
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import JSONResponse


def register_pocket_api(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    IS_MASTER_NODE = ctx["IS_MASTER_NODE"]
    save_state = ctx["save_state"]
    now_iso = ctx["now_iso"]
    require_user = ctx["require_user"]
    supabase = ctx["supabase"]

    @router.post("/api/pocket/auth")
    async def pocket_auth(request: Request):
        import main as _m
        try:
            body = await request.json()
        except Exception:
            form = await request.form()
            body = dict(form)

        uname = str(body.get("username") or "").strip()
        pw = str(body.get("password") or "")
        user = _m.sb_authenticate(uname, pw)
        if not user:
            raise HTTPException(status_code=401, detail="Neplatné přihlašovací údaje")

        existing = next((t for t in STATE.get("api_tokens", []) if t.get("owner") == user["username"]), None)
        if existing:
            api_tok = existing["token"]
        else:
            api_tok = "vg_live_" + secrets.token_hex(20)
            STATE.setdefault("api_tokens", []).append({
                "id": f"tok_{uuid.uuid4().hex[:6]}",
                "owner": user["username"],
                "label": "VaultGrid-Pocket-App",
                "token": api_tok,
                "created_at": now_iso(),
            })
            save_state(STATE, sync_hf=True)

        resp = JSONResponse({
            "ok": True,
            "api_token": api_tok,
            "user": {k: v for k, v in user.items() if k not in ("password_hash", "totp_secret")},
            "instance_name": STATE["config"].get("instance_name", "VaultGrid"),
        })
        resp.set_cookie("vg_session", _m.sign_session(user["username"], user["role"]), httponly=True, samesite="lax", max_age=86400 * 30)
        return resp

    @router.post("/api/pocket/sync-legacy-users")
    def sync_legacy_users(request: Request):
        import main as _m
        u = require_user(request)
        if not (IS_MASTER_NODE and u.get("role") in ("admin", "superadmin")):
            raise HTTPException(status_code=403, detail="Pouze Master Admin")
        if not supabase:
            raise HTTPException(status_code=400, detail="Supabase není připojena")

        synced = 0
        try:
            old_rows = supabase.table("nxt_users").select("*").execute().data or []
            cur_users = {x["username"].lower() for x in _m.sb_list_users()}
            for r in old_rows:
                uname = str(r.get("username") or "").strip()
                pw = str(r.get("password") or "")
                role = "admin" if str(r.get("role", "")).lower() == "admin" else "member"
                if uname and uname.lower() not in cur_users:
                    _m.sb_create_user(uname, uname, pw, role=role)
                    synced += 1
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc))

        return {"ok": True, "synced_from_nxt_users": synced}

    app.include_router(router)
