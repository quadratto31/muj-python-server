import os
import sys
import uuid
import hmac
import time
import hashlib
import secrets
import sqlite3
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional, Tuple
from fastapi import APIRouter, Request, HTTPException, UploadFile, File
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response


FAMILY_PLANS = {
    "family_free": {"name": "Rodina Start", "max_profiles": 4, "max_storage_gb": 50, "price": "0 Kč"},
    "family_plus": {"name": "Rodina Plus", "max_profiles": 8, "max_storage_gb": 500, "price": "199 Kč / měs"},
    "family_pro": {"name": "Rodina Pro 4K", "max_profiles": 15, "max_storage_gb": 2048, "price": "399 Kč / měs"},
    "enterprise": {"name": "VaultGrid Titan Unlimited", "max_profiles": 100, "max_storage_gb": 10240, "price": "Custom"},
}


def _get_main_mod():
    m = sys.modules.get("main") or sys.modules.get("__main__")
    if m is None:
        import main as m
    return m


def _hash_pin(profile_id: str, pin: str) -> str:
    clean = str(pin or "").strip()
    if not clean:
        return ""
    return hashlib.sha256(f"vg_pin:{profile_id}:{clean}".encode("utf-8")).hexdigest()


def is_bedtime_locked(profile: Optional[Dict[str, Any]]) -> Tuple[bool, str]:
    if not profile:
        return False, ""
    b_start = str(profile.get("bedtime_start") or "").strip()
    b_end = str(profile.get("bedtime_end") or "").strip()
    if not (b_start and b_end):
        return False, ""
    try:
        sh, sm = [int(x) for x in b_start.split(":")]
        eh, em = [int(x) for x in b_end.split(":")]
        now = datetime.now()
        cur_m = now.hour * 60 + now.minute
        s_m = sh * 60 + sm
        e_m = eh * 60 + em
        locked = (cur_m >= s_m or cur_m < e_m) if s_m > e_m else (s_m <= cur_m < e_m)
        if locked:
            return True, f"Aktivní večerka ({b_start} – {b_end}). Přístup je pro tento profil dočasně uzamčen."
    except Exception:
        pass
    return False, ""


def register_family_core(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    NODE_ID = ctx["NODE_ID"]
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]

    _m = _get_main_mod()
    SIGN_SECRET = getattr(_m, "FLEET_SYNC_TOKEN", "vaultgrid-family-secret")

    def _get_conn() -> sqlite3.Connection:
        data_dir = os.getenv("DATA_DIR", "/data")
        if not os.path.isdir(data_dir) or not os.access(data_dir, os.W_OK):
            data_dir = "/tmp"
        db_path = os.path.join(data_dir, f"vaultgrid_ultra_{NODE_ID}.db")
        conn = sqlite3.connect(db_path, timeout=15, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS family_profiles (
                id TEXT PRIMARY KEY,
                owner_username TEXT NOT NULL,
                name TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'member',
                avatar_c1 TEXT DEFAULT '#38BDF8',
                avatar_c2 TEXT DEFAULT '#2563EB',
                avatar_icon TEXT DEFAULT 'user',
                avatar_url TEXT DEFAULT '',
                linked_username TEXT DEFAULT '',
                pin_hash TEXT DEFAULT '',
                max_rating INTEGER DEFAULT 18,
                kids_mode INTEGER DEFAULT 0,
                can_upload_media INTEGER DEFAULT 0,
                can_access_vfs INTEGER DEFAULT 1,
                can_access_pc INTEGER DEFAULT 0,
                can_manage_family INTEGER DEFAULT 0,
                bedtime_start TEXT DEFAULT '',
                bedtime_end TEXT DEFAULT '',
                daily_limit_min INTEGER DEFAULT 0,
                quota_mb INTEGER DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)
        existing_cols = {r["name"] for r in conn.execute("PRAGMA table_info(family_profiles)").fetchall()}
        for col, cdef in (("avatar_url", "TEXT DEFAULT ''"), ("linked_username", "TEXT DEFAULT ''")):
            if col not in existing_cols:
                conn.execute(f"ALTER TABLE family_profiles ADD COLUMN {col} {cdef}")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS family_links (
                member_username TEXT PRIMARY KEY,
                family_owner TEXT NOT NULL,
                profile_id TEXT DEFAULT '',
                joined_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS family_invites (
                code TEXT PRIMARY KEY,
                family_owner TEXT NOT NULL,
                role TEXT DEFAULT 'adult',
                max_rating INTEGER DEFAULT 18,
                expires_at TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_avatars (
                avatar_key TEXT PRIMARY KEY,
                mime TEXT NOT NULL,
                data BLOB NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS family_license (
                owner_username TEXT PRIMARY KEY,
                plan_id TEXT DEFAULT 'family_plus',
                license_key TEXT NOT NULL,
                max_profiles INTEGER DEFAULT 8,
                max_storage_gb INTEGER DEFAULT 500,
                status TEXT DEFAULT 'active',
                expires_at TEXT DEFAULT '',
                updated_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS family_watch_time (
                profile_id TEXT NOT NULL,
                day_str TEXT NOT NULL,
                minutes_used INTEGER DEFAULT 0,
                PRIMARY KEY (profile_id, day_str)
            )
        """)
        conn.commit()
        return conn

    def resolve_family_owner(conn: sqlite3.Connection, username: str) -> str:
        uname = username.strip().lower()
        row = conn.execute("SELECT family_owner FROM family_links WHERE member_username=?", (uname,)).fetchone()
        return row["family_owner"] if row else uname

    def _ensure_owner_defaults(conn: sqlite3.Connection, user: Dict[str, Any]) -> str:
        uname = user["username"].lower()
        fam_owner = resolve_family_owner(conn, uname)
        cnt = conn.execute("SELECT COUNT(*) FROM family_profiles WHERE owner_username=?", (fam_owner,)).fetchone()[0]
        if cnt == 0:
            pid = f"prof_{uuid.uuid4().hex[:8]}"
            disp = user.get("display_name") or user["username"]
            conn.execute(
                """INSERT INTO family_profiles
                   (id, owner_username, name, role, avatar_c1, avatar_c2, avatar_icon, linked_username, pin_hash,
                    max_rating, kids_mode, can_upload_media, can_access_vfs, can_access_pc, can_manage_family, created_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (pid, fam_owner, disp, "parent", "#38BDF8", "#2563EB", "crown", fam_owner, "", 18, 0, 1, 1, 1, 1, now_iso()),
            )
        lic = conn.execute("SELECT * FROM family_license WHERE owner_username=?", (fam_owner,)).fetchone()
        if not lic:
            plan_id = "enterprise" if user.get("role") in ("superadmin", "admin") else "family_plus"
            p_info = FAMILY_PLANS[plan_id]
            lkey = f"VG-{NODE_ID.upper()[:4]}-{uuid.uuid4().hex[:4].upper()}-{uuid.uuid4().hex[:4].upper()}"
            conn.execute(
                """INSERT INTO family_license
                   (owner_username, plan_id, license_key, max_profiles, max_storage_gb, status, expires_at, updated_at)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (fam_owner, plan_id, lkey, p_info["max_profiles"], p_info["max_storage_gb"], "active", "", now_iso()),
            )
        conn.commit()
        return fam_owner

    def _sign_profile_cookie(session_user: str, fam_owner: str, profile_id: str) -> str:
        payload = f"{NODE_ID}|{session_user.lower()}|{fam_owner.lower()}|{profile_id}|{int(time.time())}"
        sig = hmac.new(SIGN_SECRET.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()[:24]
        return f"{payload}|{sig}"

    def _verify_profile_cookie(token: Optional[str], session_user: str) -> Optional[Tuple[str, str]]:
        if not token:
            return None
        parts = token.split("|")
        if len(parts) != 6:
            return None
        n_id, tok_user, fam_owner, pid, ts, sig = parts
        if n_id != NODE_ID or tok_user != session_user.lower():
            return None
        expected = hmac.new(
            SIGN_SECRET.encode("utf-8"),
            f"{n_id}|{tok_user}|{fam_owner}|{pid}|{ts}".encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()[:24]
        if not hmac.compare_digest(sig.encode("utf-8"), expected.encode("utf-8")):
            return None
        return fam_owner, pid

    def _public_profile(row: sqlite3.Row, conn: Optional[sqlite3.Connection] = None) -> Dict[str, Any]:
        d = dict(row)
        d["has_pin"] = bool(d.pop("pin_hash", ""))
        d["kids_mode"] = bool(d.get("kids_mode"))
        d["can_upload_media"] = bool(d.get("can_upload_media"))
        d["can_access_vfs"] = bool(d.get("can_access_vfs"))
        d["can_access_pc"] = bool(d.get("can_access_pc"))
        d["can_manage_family"] = bool(d.get("can_manage_family"))
        d["family_owner"] = d.get("owner_username")
        if not d.get("avatar_url") and d.get("linked_username") and conn:
            av_key = f"user:{d['linked_username'].lower()}"
            if conn.execute("SELECT 1 FROM user_avatars WHERE avatar_key=?", (av_key,)).fetchone():
                d["avatar_url"] = f"/api/account/avatar/{av_key}"
        if not d.get("avatar_url") and conn:
            av_key = f"prof:{d['id']}"
            if conn.execute("SELECT 1 FROM user_avatars WHERE avatar_key=?", (av_key,)).fetchone():
                d["avatar_url"] = f"/api/account/avatar/{av_key}"

        locked, reason = is_bedtime_locked(d)
        d["bedtime_locked"] = locked
        d["bedtime_reason"] = reason
        if conn:
            today = datetime.now().strftime("%Y-%m-%d")
            wt = conn.execute("SELECT minutes_used FROM family_watch_time WHERE profile_id=? AND day_str=?", (d["id"], today)).fetchone()
            d["minutes_used_today"] = wt["minutes_used"] if wt else 0
            lim = int(d.get("daily_limit_min") or 0)
            d["limit_reached"] = (lim > 0 and d["minutes_used_today"] >= lim)
        return d

    # PŘÍSNÝ PROFILOVÝ ZÁMEK: Bez platné cookie vg_profile vrací None (nikdy nevrací automaticky Rodiče!)
    def get_active_profile(request: Request, user: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        u = user or current_user(request)
        if not u:
            return None
        uname = u["username"].lower()
        with _get_conn() as conn:
            fam_owner = _ensure_owner_defaults(conn, u)
            verified = _verify_profile_cookie(request.cookies.get("vg_profile"), uname)
            if not verified:
                return None
            cookie_owner, pid = verified
            if cookie_owner != fam_owner:
                return None
            row = conn.execute("SELECT * FROM family_profiles WHERE id=? AND owner_username=?", (pid, fam_owner)).fetchone()
            return _public_profile(row, conn) if row else None

    def get_user_family_owner(user: Dict[str, Any]) -> str:
        with _get_conn() as conn:
            return _ensure_owner_defaults(conn, user)

    def require_family_admin(request: Request) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        u = require_user(request)
        prof = get_active_profile(request, u)
        if not prof or not prof.get("can_manage_family"):
            raise HTTPException(status_code=403, detail="Vyžadován aktivní profil Rodiče nebo Správce rodiny.")
        return u, prof

    ctx["get_active_profile"] = get_active_profile
    ctx["get_user_family_owner"] = get_user_family_owner
    app.state.get_active_profile = get_active_profile
    app.state.get_user_family_owner = get_user_family_owner
    app.state.family_plans = FAMILY_PLANS

    # ==================== PROFILOVÉ OBRÁZKY (AVATARY) ====================
    @router.get("/api/account/avatar/{avatar_key:path}")
    def api_get_avatar(avatar_key: str):
        with _get_conn() as conn:
            row = conn.execute("SELECT mime, data FROM user_avatars WHERE avatar_key=?", (avatar_key,)).fetchone()
        if not row:
            raise HTTPException(status_code=404)
        return Response(content=bytes(row["data"]), media_type=row["mime"], headers={"Cache-Control": "public, max-age=3600"})

    @router.post("/api/account/avatar")
    async def api_upload_avatar(request: Request, file: UploadFile = File(...), profile_id: str = ""):
        u = require_user(request)
        raw = await file.read()
        if len(raw) > 2 * 1024 * 1024:
            raise HTTPException(status_code=400, detail="Profilový obrázek může mít maximálně 2 MB.")
        mime = file.content_type or "image/png"
        if not mime.startswith("image/"):
            raise HTTPException(status_code=400, detail="Nahraj obrázek (PNG, JPG, WEBP).")

        with _get_conn() as conn:
            if profile_id.strip():
                prof = get_active_profile(request, u)
                if not prof or not prof.get("can_manage_family"):
                    raise HTTPException(status_code=403)
                av_key = f"prof:{profile_id.strip()}"
                conn.execute("UPDATE family_profiles SET avatar_url=? WHERE id=?", (f"/api/account/avatar/{av_key}", profile_id.strip()))
            else:
                av_key = f"user:{u['username'].lower()}"
                conn.execute("UPDATE family_profiles SET avatar_url=? WHERE linked_username=?", (f"/api/account/avatar/{av_key}", u["username"].lower()))
            conn.execute(
                "INSERT INTO user_avatars (avatar_key, mime, data, updated_at) VALUES (?,?,?,?) ON CONFLICT(avatar_key) DO UPDATE SET mime=excluded.mime, data=excluded.data, updated_at=excluded.updated_at",
                (av_key, mime, raw, now_iso()),
            )
            conn.commit()
        return {"ok": True, "avatar_url": f"/api/account/avatar/{av_key}?v={int(time.time())}"}

    # ==================== NASTAVENÍ ÚČTU (/account) ====================
    @router.get("/api/account/me")
    def api_account_me(request: Request):
        u = require_user(request)
        uname = u["username"].lower()
        with _get_conn() as conn:
            fam_owner = _ensure_owner_defaults(conn, u)
            has_av = bool(conn.execute("SELECT 1 FROM user_avatars WHERE avatar_key=?", (f"user:{uname}",)).fetchone())
            link_row = conn.execute("SELECT * FROM family_links WHERE member_username=?", (uname,)).fetchone()
            lic = dict(conn.execute("SELECT * FROM family_license WHERE owner_username=?", (fam_owner,)).fetchone())
        return {
            "ok": True,
            "user": {k: v for k, v in u.items() if k not in ("password_hash", "totp_secret")},
            "avatar_url": f"/api/account/avatar/user:{uname}" if has_av else "",
            "family_owner": fam_owner,
            "is_family_owner": fam_owner == uname,
            "linked_row": dict(link_row) if link_row else None,
            "license": lic,
            "active_profile": get_active_profile(request, u),
        }

    @router.post("/api/account/update")
    async def api_account_update(request: Request):
        u = require_user(request)
        _m = _get_main_mod()
        body = await request.json()
        disp = str(body.get("display_name") or u.get("display_name") or u["username"]).strip()[:60]
        email = str(body.get("email") or u.get("email") or "").strip()[:120]
        new_pw = str(body.get("new_password") or "")
        cur_pw = str(body.get("current_password") or "")

        STATE = ctx["STATE"]
        with ctx["STATE_LOCK"]:
            for lu in STATE.get("local_users", []):
                if lu["username"].lower() == u["username"].lower():
                    lu["display_name"] = disp
                    lu["email"] = email
                    if new_pw:
                        if len(new_pw) < 6:
                            raise HTTPException(status_code=400, detail="Nové heslo musí mít min. 6 znaků.")
                        if not _m.check_password_match(cur_pw, lu.get("password_hash", "")):
                            raise HTTPException(status_code=403, detail="Současné heslo nesouhlasí.")
                        lu["password_hash"] = _m.sha256_plain(new_pw)

        if _m.supabase:
            upd = {"display_name": disp, "email": email}
            if new_pw:
                if len(new_pw) < 6:
                    raise HTTPException(status_code=400, detail="Nové heslo musí mít min. 6 znaků.")
                if not _m.sb_authenticate(u["username"], cur_pw):
                    raise HTTPException(status_code=403, detail="Současné heslo nesouhlasí.")
                upd["password_hash"] = _m.sha256_plain(new_pw)
            try:
                _m.supabase.table("users").update(upd).eq("node_id", NODE_ID).eq("username", u["username"]).execute()
            except Exception:
                pass
        ctx["save_state"](STATE, sync_hf=True)
        add_audit(u["username"], "ACCOUNT_UPDATE", "INFO", "Upraveno nastavení účtu")
        return {"ok": True}

    # ==================== RODINNÉ PROFILY & PŘIDÁNÍ JINÝCH ÚČTŮ ====================
    @router.get("/api/family/profiles")
    def api_list_profiles(request: Request):
        u = require_user(request)
        uname = u["username"].lower()
        with _get_conn() as conn:
            fam_owner = _ensure_owner_defaults(conn, u)
            rows = conn.execute("SELECT * FROM family_profiles WHERE owner_username=? ORDER BY can_manage_family DESC, created_at ASC", (fam_owner,)).fetchall()
            verified = _verify_profile_cookie(request.cookies.get("vg_profile"), uname)
            active_id = verified[1] if verified else None
            profs = [_public_profile(r, conn) for r in rows]
            lic = dict(conn.execute("SELECT * FROM family_license WHERE owner_username=?", (fam_owner,)).fetchone())
            links = [dict(r) for r in conn.execute("SELECT * FROM family_links WHERE family_owner=?", (fam_owner,)).fetchall()]
            invites = [dict(r) for r in conn.execute("SELECT * FROM family_invites WHERE family_owner=? ORDER BY created_at DESC LIMIT 10", (fam_owner,)).fetchall()]
        return {
            "ok": True,
            "family_owner": fam_owner,
            "profiles": profs,
            "active_profile_id": active_id,
            "license": lic,
            "plans": FAMILY_PLANS,
            "linked_accounts": links,
            "invites": invites,
        }

    @router.post("/api/family/profiles/select")
    async def api_select_profile(request: Request):
        u = require_user(request)
        _m = _get_main_mod()
        body = await request.json()
        pid = str(body.get("profile_id") or "").strip()
        secret = str(body.get("pin") or "").strip()
        remember = bool(body.get("remember", False))
        uname = u["username"].lower()

        with _get_conn() as conn:
            fam_owner = _ensure_owner_defaults(conn, u)
            row = conn.execute("SELECT * FROM family_profiles WHERE id=? AND owner_username=?", (pid, fam_owner)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Profil nenalezen")

            # Ochrana: Pokud uživatel není správce rodiny a zkouší přepnout na profil rodiče/jiného člena, musí znát PIN nebo heslo majitele účtu
            need_auth = bool(row["pin_hash"]) or (row["can_manage_family"] and uname != fam_owner)
            if need_auth:
                pin_ok = bool(row["pin_hash"]) and (_hash_pin(pid, secret) == row["pin_hash"])
                # Povolit i heslo účtu (pokud je profil svázán s tímto uživatelem nebo jde o vlastníka rodiny)
                target_user_for_pw = row["linked_username"] or fam_owner
                pw_ok = False
                if secret and (uname == target_user_for_pw.lower() or not row["can_manage_family"] or uname == fam_owner):
                    pw_ok = bool(_m.sb_authenticate(target_user_for_pw, secret))
                if not (pin_ok or pw_ok):
                    raise HTTPException(status_code=403, detail="Nesprávný PIN nebo heslo profilu")

            prof = _public_profile(row, conn)

        resp = JSONResponse({"ok": True, "profile": prof})
        cookie_kw = {"httponly": True, "samesite": "lax"}
        if remember:
            cookie_kw["max_age"] = 86400 * 7
        resp.set_cookie("vg_profile", _sign_profile_cookie(uname, fam_owner, pid), **cookie_kw)
        return resp

    @router.post("/api/family/profiles/lock")
    def api_lock_profile():
        resp = JSONResponse({"ok": True})
        resp.delete_cookie("vg_profile")
        return resp

    @router.post("/api/family/profiles/save")
    async def api_save_profile(request: Request):
        u, admin_prof = require_family_admin(request)
        fam_owner = admin_prof["family_owner"]
        body = await request.json()
        pid = str(body.get("id") or "").strip()
        name = str(body.get("name") or "Člen rodiny").strip()[:40]
        role = str(body.get("role") or "adult").strip().lower()
        if role not in ("parent", "adult", "teen", "kid"):
            role = "adult"

        c1 = str(body.get("avatar_c1") or "#38BDF8")[:16]
        c2 = str(body.get("avatar_c2") or "#2563EB")[:16]
        linked_u = str(body.get("linked_username") or "").strip().lower()
        max_rating = int(body.get("max_rating") if body.get("max_rating") is not None else (6 if role == "kid" else (12 if role == "teen" else 18)))
        kids_mode = 1 if (body.get("kids_mode") or role == "kid") else 0
        can_upload = 1 if body.get("can_upload_media", role == "parent") else 0
        can_vfs = 1 if body.get("can_access_vfs", role != "kid") else 0
        can_pc = 1 if body.get("can_access_pc", role == "parent") else 0
        can_fam = 1 if body.get("can_manage_family", role == "parent") else 0
        b_start = str(body.get("bedtime_start") or "")[:5]
        b_end = str(body.get("bedtime_end") or "")[:5]
        daily_lim = max(0, int(body.get("daily_limit_min") or 0))
        new_pin = body.get("pin")

        with _get_conn() as conn:
            lic = conn.execute("SELECT max_profiles FROM family_license WHERE owner_username=?", (fam_owner,)).fetchone()
            max_p = lic["max_profiles"] if lic else 8

            existing = conn.execute("SELECT * FROM family_profiles WHERE id=? AND owner_username=?", (pid, fam_owner)).fetchone() if pid else None
            if existing:
                pin_hash = existing["pin_hash"]
                if new_pin is not None:
                    pin_hash = _hash_pin(pid, str(new_pin)) if str(new_pin).strip() else ""
                conn.execute(
                    """UPDATE family_profiles SET name=?, role=?, avatar_c1=?, avatar_c2=?, linked_username=?, pin_hash=?,
                       max_rating=?, kids_mode=?, can_upload_media=?, can_access_vfs=?, can_access_pc=?, can_manage_family=?,
                       bedtime_start=?, bedtime_end=?, daily_limit_min=? WHERE id=?""",
                    (name, role, c1, c2, linked_u, pin_hash, max_rating, kids_mode, can_upload, can_vfs, can_pc, can_fam, b_start, b_end, daily_lim, pid),
                )
            else:
                cur_cnt = conn.execute("SELECT COUNT(*) FROM family_profiles WHERE owner_username=?", (fam_owner,)).fetchone()[0]
                if cur_cnt >= max_p:
                    raise HTTPException(status_code=403, detail=f"Dosažen limit licence ({max_p} profilů).")
                pid = f"prof_{uuid.uuid4().hex[:8]}"
                pin_hash = _hash_pin(pid, str(new_pin or "")) if new_pin else ""
                conn.execute(
                    """INSERT INTO family_profiles
                       (id, owner_username, name, role, avatar_c1, avatar_c2, linked_username, pin_hash,
                        max_rating, kids_mode, can_upload_media, can_access_vfs, can_access_pc, can_manage_family,
                        bedtime_start, bedtime_end, daily_limit_min, created_at)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (pid, fam_owner, name, role, c1, c2, linked_u, pin_hash, max_rating, kids_mode, can_upload, can_vfs, can_pc, can_fam, b_start, b_end, daily_lim, now_iso()),
                )
            if linked_u and linked_u != fam_owner:
                conn.execute(
                    "INSERT INTO family_links (member_username, family_owner, profile_id, joined_at) VALUES (?,?,?,?) ON CONFLICT(member_username) DO UPDATE SET family_owner=excluded.family_owner, profile_id=excluded.profile_id",
                    (linked_u, fam_owner, pid, now_iso()),
                )
            conn.commit()
            saved = _public_profile(conn.execute("SELECT * FROM family_profiles WHERE id=?", (pid,)).fetchone(), conn)

        add_audit(u["username"], "FAMILY_PROFILE_SAVE", "INFO", f"Profil '{name}' ({role})")
        return {"ok": True, "profile": saved}

    # PŘIDÁNÍ JINÉHO VAULTGRID ÚČTU (EXISTUJÍCÍHO NEBO VYTVOŘENÍ NOVÉHO ÚČTU PRO ČLENA)
    @router.post("/api/family/add-account")
    async def api_family_add_account(request: Request):
        u, admin_prof = require_family_admin(request)
        fam_owner = admin_prof["family_owner"]
        _m = _get_main_mod()
        body = await request.json()
        mode = str(body.get("mode") or "existing")
        ident = str(body.get("username") or "").strip().lower()
        name = str(body.get("name") or ident).strip()[:40]
        role = str(body.get("role") or "adult").strip().lower()
        if role not in ("parent", "adult", "teen", "kid"):
            role = "adult"
        pin = str(body.get("pin") or "").strip()

        if not ident:
            raise HTTPException(status_code=400, detail="Zadej uživatelské jméno nebo e-mail.")

        users = _m.sb_list_users()
        target_u = next((x for x in users if x["username"].lower() == ident or x.get("email", "").lower() == ident), None)

        if mode == "create":
            pw = str(body.get("password") or "")
            email = str(body.get("email") or "").strip()
            if target_u:
                raise HTTPException(status_code=409, detail="Tento uživatel již ve VaultGridu existuje (přepni na 'Připojit existující účet').")
            if len(pw) < 6:
                raise HTTPException(status_code=400, detail="Heslo nového účtu musí mít min. 6 znaků.")
            target_u = _m.sb_create_user(ident, name or ident, pw, role="member", email=email)
        else:
            if not target_u:
                raise HTTPException(status_code=404, detail=f"Účet '{ident}' nebyl na tomto serveru nalezen.")

        target_uname = target_u["username"].lower()
        if target_uname == fam_owner:
            raise HTTPException(status_code=400, detail="Tento účet je již vlastníkem této rodiny.")

        max_rating = 6 if role == "kid" else (12 if role == "teen" else 18)
        with _get_conn() as conn:
            lic = conn.execute("SELECT max_profiles FROM family_license WHERE owner_username=?", (fam_owner,)).fetchone()
            max_p = lic["max_profiles"] if lic else 8
            cur_cnt = conn.execute("SELECT COUNT(*) FROM family_profiles WHERE owner_username=?", (fam_owner,)).fetchone()[0]
            if cur_cnt >= max_p:
                raise HTTPException(status_code=403, detail=f"Dosažen limit licence ({max_p} profilů).")

            pid = f"prof_{uuid.uuid4().hex[:8]}"
            pin_hash = _hash_pin(pid, pin) if pin else ""
            conn.execute(
                """INSERT INTO family_profiles
                   (id, owner_username, name, role, avatar_c1, avatar_c2, linked_username, pin_hash,
                    max_rating, kids_mode, can_upload_media, can_access_vfs, can_access_pc, can_manage_family, created_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    pid, fam_owner, name or target_u["display_name"], role, "#10B981" if role == "kid" else "#6366F1", "#059669" if role == "kid" else "#4F46E5",
                    target_uname, pin_hash, max_rating, 1 if role == "kid" else 0,
                    1 if role == "parent" else 0, 1 if role != "kid" else 0, 1 if role == "parent" else 0, 1 if role == "parent" else 0, now_iso(),
                ),
            )
            conn.execute(
                "INSERT INTO family_links (member_username, family_owner, profile_id, joined_at) VALUES (?,?,?,?) ON CONFLICT(member_username) DO UPDATE SET family_owner=excluded.family_owner, profile_id=excluded.profile_id",
                (target_uname, fam_owner, pid, now_iso()),
            )
            conn.commit()
        add_audit(u["username"], "FAMILY_LINK_ACCOUNT", "INFO", f"Účet '{target_uname}' připojen do rodiny jako {role}")
        return {"ok": True, "username": target_uname, "profile_id": pid}

    @router.post("/api/family/invite-code")
    async def api_create_invite_code(request: Request):
        u, admin_prof = require_family_admin(request)
        fam_owner = admin_prof["family_owner"]
        body = await request.json()
        role = str(body.get("role") or "adult")
        if role not in ("parent", "adult", "teen", "kid"):
            role = "adult"
        code = "FAM-" + secrets.token_hex(3).upper()
        exp = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
        with _get_conn() as conn:
            conn.execute(
                "INSERT INTO family_invites (code, family_owner, role, max_rating, expires_at, created_at) VALUES (?,?,?,?,?,?)",
                (code, fam_owner, role, 6 if role == "kid" else (12 if role == "teen" else 18), exp, now_iso()),
            )
            conn.commit()
        return {"ok": True, "code": code, "expires_at": exp}

    @router.post("/api/family/join")
    async def api_join_by_code(request: Request):
        u = require_user(request)
        uname = u["username"].lower()
        body = await request.json()
        code = str(body.get("code") or "").strip().upper()
        with _get_conn() as conn:
            inv = conn.execute("SELECT * FROM family_invites WHERE code=?", (code,)).fetchone()
            if not inv:
                raise HTTPException(status_code=404, detail="Pozvánkový kód neexistuje.")
            fam_owner = inv["family_owner"]
            if fam_owner == uname:
                raise HTTPException(status_code=400, detail="Jsi již vlastníkem této rodiny.")
            pid = f"prof_{uuid.uuid4().hex[:8]}"
            role = inv["role"]
            conn.execute(
                """INSERT INTO family_profiles
                   (id, owner_username, name, role, avatar_c1, avatar_c2, linked_username, pin_hash,
                    max_rating, kids_mode, can_upload_media, can_access_vfs, can_access_pc, can_manage_family, created_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    pid, fam_owner, u.get("display_name") or u["username"], role, "#38BDF8", "#6366F1", uname, "",
                    inv["max_rating"], 1 if role == "kid" else 0, 1 if role == "parent" else 0,
                    1 if role != "kid" else 0, 0, 1 if role == "parent" else 0, now_iso(),
                ),
            )
            conn.execute(
                "INSERT INTO family_links (member_username, family_owner, profile_id, joined_at) VALUES (?,?,?,?) ON CONFLICT(member_username) DO UPDATE SET family_owner=excluded.family_owner, profile_id=excluded.profile_id",
                (uname, fam_owner, pid, now_iso()),
            )
            conn.execute("DELETE FROM family_invites WHERE code=?", (code,))
            conn.commit()
        resp = JSONResponse({"ok": True, "family_owner": fam_owner})
        resp.delete_cookie("vg_profile")
        return resp

    @router.delete("/api/family/profiles/{pid}")
    def api_delete_profile(pid: str, request: Request):
        u, admin_prof = require_family_admin(request)
        fam_owner = admin_prof["family_owner"]
        with _get_conn() as conn:
            parents = conn.execute("SELECT id FROM family_profiles WHERE owner_username=? AND can_manage_family=1", (fam_owner,)).fetchall()
            if len(parents) <= 1 and any(p["id"] == pid for p in parents):
                raise HTTPException(status_code=400, detail="Nelze smazat posledního hlavního rodiče.")
            conn.execute("DELETE FROM family_links WHERE profile_id=?", (pid,))
            conn.execute("DELETE FROM family_profiles WHERE id=? AND owner_username=?", (pid, fam_owner))
            conn.commit()
        return {"ok": True}

    @router.post("/api/family/license")
    async def api_update_license(request: Request):
        u, admin_prof = require_family_admin(request)
        fam_owner = admin_prof["family_owner"]
        body = await request.json()
        plan_id = str(body.get("plan_id") or "").strip()
        lkey = str(body.get("license_key") or "").strip()
        with _get_conn() as conn:
            if plan_id in FAMILY_PLANS:
                p = FAMILY_PLANS[plan_id]
                conn.execute(
                    "UPDATE family_license SET plan_id=?, max_profiles=?, max_storage_gb=?, updated_at=? WHERE owner_username=?",
                    (plan_id, p["max_profiles"], p["max_storage_gb"], now_iso(), fam_owner),
                )
            if lkey:
                conn.execute("UPDATE family_license SET license_key=?, status='active', updated_at=? WHERE owner_username=?", (lkey, now_iso(), fam_owner))
            conn.commit()
            lic = dict(conn.execute("SELECT * FROM family_license WHERE owner_username=?", (fam_owner,)).fetchone())
        return {"ok": True, "license": lic}

    @router.post("/api/family/usage/ping")
    async def api_usage_ping(request: Request):
        u = require_user(request)
        prof = get_active_profile(request, u)
        if not prof:
            return {"ok": True}
        today = datetime.now().strftime("%Y-%m-%d")
        with _get_conn() as conn:
            conn.execute(
                "INSERT INTO family_watch_time (profile_id, day_str, minutes_used) VALUES (?,?,1) ON CONFLICT(profile_id, day_str) DO UPDATE SET minutes_used = minutes_used + 1",
                (prof["id"], today),
            )
            conn.commit()
            wt = conn.execute("SELECT minutes_used FROM family_watch_time WHERE profile_id=? AND day_str=?", (prof["id"], today)).fetchone()
        used = wt["minutes_used"] if wt else 0
        lim = int(prof.get("daily_limit_min") or 0)
        b_locked, b_reason = is_bedtime_locked(prof)
        return {"ok": True, "minutes_used_today": used, "limit_reached": (lim > 0 and used >= lim), "bedtime_locked": b_locked, "bedtime_reason": b_reason}

    # ==================== UI STRÁNKY: /profiles, /family, /account ====================
    @router.get("/profiles", response_class=HTMLResponse)
    def profiles_gate_page(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(PROFILES_GATE_HTML)

    @router.get("/family", response_class=HTMLResponse)
    def family_admin_page(request: Request):
        u = current_user(request)
        if not u:
            return RedirectResponse(url="/", status_code=302)
        prof = get_active_profile(request, u)
        if not prof or not prof.get("can_manage_family"):
            return RedirectResponse(url="/profiles?next=/family", status_code=302)
        return HTMLResponse(FAMILY_ADMIN_HTML)

    @router.get("/account", response_class=HTMLResponse)
    def account_settings_page(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(ACCOUNT_SETTINGS_HTML)

    app.include_router(router)


PROFILES_GATE_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Vyber profil — VaultGrid Rodina</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@500;600;700;800;900&display=swap" rel="stylesheet">
  <style>
    :root { --bg:#06080F; --card:#101522; --border:rgba(255,255,255,0.1); --text:#F8FAFC; --muted:#94A3B8; --accent:#38BDF8; --amber:#E5A00D; }
    * { box-sizing:border-box; }
    body {
      margin:0; min-height:100vh; display:grid; place-items:center; background:var(--bg);
      background-image: radial-gradient(circle at 22% 18%, rgba(56,189,248,0.14), transparent 46%),
                        radial-gradient(circle at 80% 82%, rgba(229,160,13,0.12), transparent 48%);
      color:var(--text); font-family:Inter,system-ui,sans-serif; padding:28px;
    }
    .wrap { width:100%; max-width:980px; text-align:center; }
    .grid { display:flex; flex-wrap:wrap; justify-content:center; gap:24px; margin:34px 0; }
    .prof-card {
      width:176px; padding:18px 14px; border-radius:22px; background:rgba(16,21,34,0.84);
      border:2px solid var(--border); cursor:pointer; outline:none; color:#fff;
      transition: transform 0.22s cubic-bezier(0.22,1,0.36,1), border-color 0.18s, box-shadow 0.22s;
    }
    .prof-card:hover, .prof-card:focus-visible {
      transform: translateY(-6px) scale(1.06); border-color: var(--accent);
      box-shadow: 0 20px 44px rgba(56,189,248,0.28);
    }
    .ava {
      width:88px; height:88px; border-radius:22px; margin:0 auto 14px; overflow:hidden;
      display:grid; place-items:center; color:#fff; font-size:32px; font-weight:900;
      box-shadow: 0 12px 26px rgba(0,0,0,0.45);
    }
    .ava img { width:100%; height:100%; object-fit:cover; display:block; }
    .tag { display:inline-block; margin-top:6px; padding:2px 8px; border-radius:99px; font-size:10.5px; font-weight:800; background:rgba(255,255,255,0.08); color:var(--muted); }
    .tag.kid { background:rgba(34,197,94,0.18); color:#4ade80; }
    .tag.parent { background:rgba(229,160,13,0.18); color:#fbbf24; }
    .btn { padding:10px 18px; border-radius:11px; border:1px solid var(--border); background:rgba(255,255,255,0.06); color:#fff; font-weight:700; cursor:pointer; text-decoration:none; display:inline-flex; align-items:center; gap:7px; }
    .btn:focus-visible, .btn:hover { border-color:var(--accent); background:rgba(56,189,248,0.15); }
    .pin-bg { position:fixed; inset:0; background:rgba(3,5,10,0.86); backdrop-filter:blur(14px); display:none; place-items:center; z-index:50; }
    .pin-bg.open { display:grid; }
    .pin-box { width:min(360px,92vw); padding:28px; border-radius:22px; background:var(--card); border:1px solid rgba(255,255,255,0.16); text-align:center; }
    .pin-inp { width:100%; padding:13px; border-radius:12px; background:#04060b; border:1px solid var(--border); color:#fff; font-size:18px; text-align:center; letter-spacing:0.15em; margin:12px 0; outline:none; }
    .pin-inp:focus { border-color:var(--accent); }
    .pad { display:grid; grid-template-columns:repeat(3,1fr); gap:8px; margin-bottom:12px; }
    .pad button { padding:13px; border-radius:12px; border:1px solid var(--border); background:rgba(255,255,255,0.06); color:#fff; font-size:16px; font-weight:800; cursor:pointer; }
    .pad button:hover, .pad button:focus-visible { border-color:var(--accent); background:rgba(56,189,248,0.2); }
  </style>
</head>
<body>
  <div class="wrap">
    <div style="font-size:11.5px; font-weight:800; color:var(--accent); letter-spacing:0.08em; margin-bottom:8px;">VAULTGRID RODINA & ZABEZPEČENÍ</div>
    <h1 style="margin:0; font-size:clamp(26px,4vw,40px); font-weight:900;">Kdo právě používá VaultGrid?</h1>
    <div style="font-size:13px; color:var(--muted); margin-top:8px;">Vyber profil a potvrď PINem nebo heslem účtu (ovládání šipkami + OK)</div>

    <div class="grid" id="p-grid"></div>

    <div style="display:flex; justify-content:center; gap:10px; flex-wrap:wrap;">
      <a class="btn" href="/account">Nastavení účtu & Profilovka</a>
      <button class="btn" onclick="fetch('/api/auth/logout',{method:'POST'}).then(()=>location.href='/')">Odhlásit účet</button>
    </div>
  </div>

  <div class="pin-bg" id="pin-bg" onclick="if(event.target===this)closePin()">
    <div class="pin-box">
      <h3 style="margin:0 0 4px;" id="pin-name">Zadej PIN nebo heslo</h3>
      <div style="font-size:12px; color:var(--muted);" id="pin-err">Zadej PIN profilu nebo heslo k účtu</div>
      <input class="pin-inp" id="pin-val" type="password" placeholder="PIN nebo heslo">
      <div class="pad">
        <button onclick="addDigit('1')">1</button><button onclick="addDigit('2')">2</button><button onclick="addDigit('3')">3</button>
        <button onclick="addDigit('4')">4</button><button onclick="addDigit('5')">5</button><button onclick="addDigit('6')">6</button>
        <button onclick="addDigit('7')">7</button><button onclick="addDigit('8')">8</button><button onclick="addDigit('9')">9</button>
        <button onclick="document.getElementById('pin-val').value=''">C</button><button onclick="addDigit('0')">0</button><button onclick="submitPin()" style="background:var(--accent);color:#040812;">OK</button>
      </div>
      <label style="display:flex;align-items:center;justify-content:center;gap:7px;font-size:12px;color:var(--muted);margin-bottom:12px;cursor:pointer;">
        <input type="checkbox" id="pin-rem"> Pamatovat profil na tomto zařízení (7 dní)
      </label>
      <button class="btn" style="width:100%; justify-content:center;" onclick="closePin()">Zrušit</button>
    </div>
  </div>

  <script>
    const NEXT_URL = new URLSearchParams(location.search).get('next') || '/';
    let PROFS = [], SEL_PID = '', FOCUS_I = 0;
    function esc(s) { return String(s||'').replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    function roleLbl(p) {
      if (p.role === 'parent') return 'Rodič / Správce';
      if (p.kids_mode || p.role === 'kid') return 'Dětský (' + p.max_rating + '+)';
      if (p.role === 'teen') return 'Teen (' + p.max_rating + '+)';
      return 'Člen rodiny';
    }

    async function load() {
      const d = await (await fetch('/api/family/profiles')).json();
      PROFS = d.profiles || [];
      const grid = document.getElementById('p-grid');
      grid.innerHTML = PROFS.map((p, idx) => `
        <button class="prof-card" tabindex="0" data-idx="${idx}" onclick="pickProfile('${esc(p.id)}')">
          <div class="ava" style="background:linear-gradient(135deg,${esc(p.avatar_c1)},${esc(p.avatar_c2)});">
            ${p.avatar_url ? `<img src="${esc(p.avatar_url)}">` : esc((p.name||'U')[0].toUpperCase())}
          </div>
          <strong style="font-size:16px; display:block;">${esc(p.name)}</strong>
          <span class="tag ${p.role==='parent'?'parent':(p.kids_mode?'kid':'')}">${esc(roleLbl(p))}</span>
          <div style="font-size:11px; color:var(--muted); margin-top:7px;">
            ${p.has_pin ? 'Vyžaduje PIN / Heslo' : (p.can_manage_family ? 'Rodič (vstup jedním klikem)' : 'Volný vstup')}
            ${p.linked_username ? `<br>@${esc(p.linked_username)}` : ''}
            ${p.bedtime_locked ? '<br><span style="color:#f87171;">Večerka aktivní</span>' : ''}
          </div>
        </button>
      `).join('');
      const first = grid.querySelector('.prof-card');
      if (first) first.focus();
    }

    function pickProfile(pid) {
      const p = PROFS.find(x => x.id === pid);
      if (!p) return;
      if (p.has_pin) {
        SEL_PID = pid;
        document.getElementById('pin-name').textContent = 'Ověřit profil: ' + p.name;
        document.getElementById('pin-err').textContent = 'Zadej PIN profilu nebo heslo účtu';
        document.getElementById('pin-err').style.color = '#94A3B8';
        document.getElementById('pin-val').value = '';
        document.getElementById('pin-bg').classList.add('open');
        document.getElementById('pin-val').focus();
      } else {
        confirmSelect(pid, '');
      }
    }
    function addDigit(d) { const inp = document.getElementById('pin-val'); inp.value += d; }
    function closePin() { document.getElementById('pin-bg').classList.remove('open'); }
    function submitPin() { confirmSelect(SEL_PID, document.getElementById('pin-val').value); }

    async function confirmSelect(pid, pin) {
      const r = await fetch('/api/family/profiles/select', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({ profile_id: pid, pin, remember: document.getElementById('pin-rem').checked })
      });
      if (r.ok) {
        location.href = NEXT_URL;
      } else {
        if (!document.getElementById('pin-bg').classList.contains('open')) {
          SEL_PID = pid;
          document.getElementById('pin-name').textContent = 'Vyžadováno ověření';
          document.getElementById('pin-bg').classList.add('open');
        }
        const err = document.getElementById('pin-err');
        err.textContent = 'Nesprávný PIN nebo heslo';
        err.style.color = '#EF4444';
        document.getElementById('pin-val').value = '';
      }
    }

    document.addEventListener('keydown', (e) => {
      if (document.getElementById('pin-bg').classList.contains('open')) {
        if (e.key === 'Enter') { e.preventDefault(); submitPin(); }
        else if (e.key === 'Escape') closePin();
        return;
      }
      const cards = Array.from(document.querySelectorAll('.prof-card'));
      if (!cards.length) return;
      if (e.key === 'ArrowRight') { e.preventDefault(); FOCUS_I = (FOCUS_I + 1) % cards.length; cards[FOCUS_I].focus(); }
      else if (e.key === 'ArrowLeft') { e.preventDefault(); FOCUS_I = (FOCUS_I - 1 + cards.length) % cards.length; cards[FOCUS_I].focus(); }
    });
    load();
  </script>
</body>
</html>
"""


FAMILY_ADMIN_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Rodina, Účty, Dětská kontrola & Licence — VaultGrid</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@500;600;700;800;900&family=JetBrains+Mono:wght@500;600&display=swap" rel="stylesheet">
  <style>
    :root { --bg:#05070C; --card:#0D121E; --border:rgba(255,255,255,0.09); --text:#F8FAFC; --muted:#94A3B8; --accent:#38BDF8; --ok:#22C55E; --amber:#E5A00D; --bad:#EF4444; }
    * { box-sizing:border-box; }
    body { margin:0; background:var(--bg); color:var(--text); font-family:Inter,system-ui,sans-serif; padding:24px; }
    .mono { font-family:'JetBrains Mono', monospace; }
    .wrap { max-width:1240px; margin:0 auto; }
    .grid { display:grid; grid-template-columns:1.25fr 1fr; gap:18px; }
    @media (max-width:960px) { .grid { grid-template-columns:1fr; } }
    .card { background:var(--card); border:1px solid var(--border); border-radius:20px; padding:22px; margin-bottom:16px; }
    .btn { padding:9px 14px; border-radius:10px; border:1px solid var(--border); background:rgba(255,255,255,0.06); color:#fff; font-weight:700; font-size:12.5px; cursor:pointer; text-decoration:none; display:inline-flex; align-items:center; gap:6px; }
    .btn-pri { background:linear-gradient(135deg,#38BDF8,#6366F1); border:none; }
    .btn-ok { background:linear-gradient(135deg,#22C55E,#10B981); color:#031108; border:none; font-weight:800; }
    .btn-bad { background:rgba(239,68,68,0.16); color:#fca5a5; border-color:rgba(239,68,68,0.35); }
    .inp, .sel { width:100%; padding:10px 12px; border-radius:10px; background:#03050a; border:1px solid rgba(255,255,255,0.14); color:#fff; font-size:13px; margin-bottom:10px; outline:none; }
    .pill { padding:3px 9px; border-radius:99px; font-size:10.5px; font-weight:800; background:rgba(56,189,248,0.15); color:var(--accent); }
    .pill.ok { background:rgba(34,197,94,0.15); color:var(--ok); }
    .pill.amber { background:rgba(229,160,13,0.16); color:var(--amber); }
    .chk { display:flex; align-items:center; gap:8px; font-size:13px; margin-bottom:8px; cursor:pointer; }
  </style>
</head>
<body>
  <div class="wrap">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:20px; flex-wrap:wrap; gap:12px;">
      <div>
        <h1 style="margin:0; font-size:24px; font-weight:900;">Rodina, Účty, Dětská kontrola & Licence</h1>
        <div style="font-size:13px; color:var(--muted);">Připojuj jiné VaultGrid účty do rodiny, nastavuj profily s PINy, večerky a licence</div>
      </div>
      <div style="display:flex; gap:8px; flex-wrap:wrap;">
        <a class="btn" href="/account">Můj účet & Profilovka</a>
        <a class="btn" href="/profiles">Přepnout profil</a>
        <a class="btn" href="/media/studio">Media Studio</a>
        <a class="btn btn-pri" href="/">← Zpět do OS</a>
      </div>
    </div>

    <div class="grid">
      <div>
        <div class="card">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:14px;">
            <h3 style="margin:0;">Členové rodiny & Profily</h3>
            <button class="btn btn-ok" onclick="newProfileForm()">+ TV / Místní profil</button>
          </div>
          <div id="fam-list">Načítám...</div>
        </div>

        <!-- PŘIDAT JINÝ VAULTGRID ÚČET DO RODINY -->
        <div class="card">
          <h3 style="margin:0 0 8px;">Přidat jiný VaultGrid účet do rodiny</h3>
          <p style="font-size:12.5px; color:var(--muted); margin:0 0 12px;">Připoj existující účet (podle jména/e-mailu) nebo mu rovnou založ nový vlastní login s heslem, nebo vygeneruj pozvánkový kód.</p>
          <div style="display:flex; gap:7px; margin-bottom:12px;">
            <button class="btn btn-pri" id="tab-ex" onclick="setAccMode('existing')">Připojit existující účet</button>
            <button class="btn" id="tab-cr" onclick="setAccMode('create')">Vytvořit nový účet</button>
            <button class="btn" onclick="genInvite()">Pozvánkový kód</button>
          </div>
          <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px;">
            <input class="inp" id="acc-u" placeholder="Uživatelské jméno nebo e-mail">
            <input class="inp" id="acc-name" placeholder="Jméno v rodině (např. Jana)">
          </div>
          <div id="acc-create-fields" style="display:none; grid-template-columns:1fr 1fr; gap:8px;">
            <input class="inp" id="acc-email" type="email" placeholder="E-mail nového účtu">
            <input class="inp" id="acc-pw" type="password" placeholder="Heslo účtu (min. 6 znaků)">
          </div>
          <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px;">
            <select class="sel" id="acc-role">
              <option value="parent">Rodič / Správce</option>
              <option value="adult" selected>Dospělý člen</option>
              <option value="teen">Teen (12+)</option>
              <option value="kid">Dítě (6+ bezpečný režim)</option>
            </select>
            <input class="inp mono" id="acc-pin" placeholder="PIN profilu (volitelné)">
          </div>
          <button class="btn btn-ok" onclick="addAccountToFamily()">Přidat účet do rodiny</button>
          <div id="inv-out" style="margin-top:12px; font-size:12.5px; color:var(--accent);"></div>
        </div>

        <div class="card">
          <h3 style="margin:0 0 12px;">Licence & Rodinný tarif</h3>
          <div id="lic-info" style="margin-bottom:14px;"></div>
          <div style="display:grid; grid-template-columns:1fr 1fr; gap:10px;">
            <select class="sel" id="lic-plan"></select>
            <input class="inp mono" id="lic-key" placeholder="VG-...">
          </div>
          <button class="btn btn-pri" onclick="saveLicense()">Uložit licenci</button>
        </div>
      </div>

      <!-- PRAVÝ PANEL: DETAIL PROFILU & PROFILOVKA -->
      <div class="card">
        <h3 style="margin:0 0 14px;" id="form-title">Upravit / Vytvořit profil</h3>
        <input type="hidden" id="f-id">
        <label style="font-size:11.5px; color:var(--muted);">Jméno profilu</label>
        <input class="inp" id="f-name" placeholder="Např. Tomáš, Ema...">
        <label style="font-size:11.5px; color:var(--muted);">Svázaný VaultGrid účet (volitelné)</label>
        <input class="inp" id="f-linked" placeholder="Uživatelské jméno účtu (např. jana)">

        <div style="display:grid; grid-template-columns:1fr 1fr; gap:10px;">
          <div>
            <label style="font-size:11.5px; color:var(--muted);">Role v rodině</label>
            <select class="sel" id="f-role" onchange="applyRolePresets(this.value)">
              <option value="parent">Hlavní rodič / Admin</option>
              <option value="adult">Dospělý člen</option>
              <option value="teen">Teen (12+)</option>
              <option value="kid">Dítě (bezpečný režim)</option>
            </select>
          </div>
          <div>
            <label style="font-size:11.5px; color:var(--muted);">PIN zámek profilu</label>
            <input class="inp mono" id="f-pin" type="password" placeholder="Ponech prázdné = beze změny">
          </div>
        </div>

        <div style="display:grid; grid-template-columns:1fr 1fr; gap:10px;">
          <div>
            <label style="font-size:11.5px; color:var(--muted);">Věkové omezení médií</label>
            <select class="sel" id="f-rating">
              <option value="0">Jen 0+ (Pohádky)</option>
              <option value="6">Do 6+ let</option>
              <option value="12">Do 12+ let</option>
              <option value="15">Do 15+ let</option>
              <option value="18" selected>18+ (Vše)</option>
            </select>
          </div>
          <div>
            <label style="font-size:11.5px; color:var(--muted);">Denní limit (min, 0=neomezeně)</label>
            <input class="inp mono" id="f-limit" type="number" min="0" value="0">
          </div>
        </div>

        <div style="display:grid; grid-template-columns:1fr 1fr; gap:10px;">
          <div><label style="font-size:11.5px; color:var(--muted);">Večerka OD</label><input class="inp mono" id="f-bstart" placeholder="21:00"></div>
          <div><label style="font-size:11.5px; color:var(--muted);">Večerka DO</label><input class="inp mono" id="f-bend" placeholder="07:00"></div>
        </div>

        <div style="padding:12px; border-radius:12px; background:rgba(255,255,255,0.03); border:1px solid var(--border); margin:8px 0 14px;">
          <div style="font-size:11px; font-weight:800; color:var(--muted); margin-bottom:8px;">OPRÁVNĚNÍ V SYSTÉMU</div>
          <label class="chk"><input type="checkbox" id="f-kids"> Dětský bezpečný režim rozhraní</label>
          <label class="chk"><input type="checkbox" id="f-up"> Smí nahrávat & spravovat Media Studio</label>
          <label class="chk"><input type="checkbox" id="f-vfs" checked> Přístup k souborům VaultDrive (VFS)</label>
          <label class="chk"><input type="checkbox" id="f-pc"> Vzdálené ovládání PC (WebRTC)</label>
          <label class="chk"><input type="checkbox" id="f-fam"> Správce rodiny, PINů & Licencí</label>
        </div>

        <button class="btn btn-ok" style="width:100%; justify-content:center; margin-bottom:12px;" onclick="saveProfile()">Uložit profil člena</button>

        <div id="prof-av-box" style="display:none; padding-top:12px; border-top:1px solid var(--border);">
          <label style="font-size:11.5px; color:var(--muted); display:block; margin-bottom:6px;">Nahrát profilovou fotku pro tento profil</label>
          <input type="file" accept="image/*" onchange="uploadProfAvatar(this.files[0])">
        </div>
      </div>
    </div>
  </div>

  <script>
    let DATA = {}, ACC_MODE = 'existing';
    const COLORS = [['#38BDF8','#2563EB'],['#F59E0B','#EA580C'],['#10B981','#059669'],['#A855F7','#6366F1'],['#EC4899','#DB2777']];
    function esc(s) { return String(s||'').replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }

    function setAccMode(m) {
      ACC_MODE = m;
      document.getElementById('tab-ex').className = 'btn ' + (m==='existing'?'btn-pri':'');
      document.getElementById('tab-cr').className = 'btn ' + (m==='create'?'btn-pri':'');
      document.getElementById('acc-create-fields').style.display = m==='create' ? 'grid' : 'none';
    }

    async function load() {
      DATA = await (await fetch('/api/family/profiles')).json();
      const profs = DATA.profiles || [];
      document.getElementById('fam-list').innerHTML = profs.map(p => `
        <div style="display:flex; justify-content:space-between; align-items:center; padding:12px; border:1px solid var(--border); border-radius:14px; margin-bottom:8px; flex-wrap:wrap; gap:10px;">
          <div style="display:flex; align-items:center; gap:12px;">
            <div style="width:44px; height:44px; border-radius:12px; overflow:hidden; background:linear-gradient(135deg,${esc(p.avatar_c1)},${esc(p.avatar_c2)}); display:grid; place-items:center; font-weight:900;">
              ${p.avatar_url ? `<img src="${esc(p.avatar_url)}" style="width:100%;height:100%;object-fit:cover;">` : esc((p.name||'U')[0].toUpperCase())}
            </div>
            <div>
              <strong>${esc(p.name)}</strong>
              <span class="pill ${p.role==='parent'?'amber':(p.kids_mode?'ok':'')}" style="margin-left:6px;">${esc(p.role.toUpperCase())} • ${p.max_rating}+</span>
              <div style="font-size:11.5px; color:var(--muted); margin-top:3px;">
                ${p.linked_username ? `Účet: @${esc(p.linked_username)} • ` : ''}
                ${p.has_pin ? 'PIN zapnut' : 'Bez PINu'}
                ${p.bedtime_start ? ` • Večerka ${p.bedtime_start}-${p.bedtime_end}` : ''}
              </div>
            </div>
          </div>
          <div style="display:flex; gap:6px;">
            <button class="btn" onclick="editProfile('${esc(p.id)}')">Upravit</button>
            <button class="btn btn-bad" onclick="delProfile('${esc(p.id)}')">Smazat</button>
          </div>
        </div>
      `).join('');

      const lic = DATA.license || {}, plans = DATA.plans || {};
      document.getElementById('lic-info').innerHTML = `<span class="pill ok">Aktivní</span> <span class="pill">Profily: ${profs.length} / ${lic.max_profiles||8}</span> <span class="pill">Úložiště: ${lic.max_storage_gb||500} GB</span>`;
      document.getElementById('lic-plan').innerHTML = Object.entries(plans).map(([k, v]) => `<option value="${k}" ${lic.plan_id===k?'selected':''}>${esc(v.name)} (${v.max_profiles} profilů • ${v.price})</option>`).join('');
      document.getElementById('lic-key').value = lic.license_key || '';
    }

    async function addAccountToFamily() {
      const r = await fetch('/api/family/add-account', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({
          mode: ACC_MODE,
          username: document.getElementById('acc-u').value,
          name: document.getElementById('acc-name').value,
          email: document.getElementById('acc-email').value,
          password: document.getElementById('acc-pw').value,
          role: document.getElementById('acc-role').value,
          pin: document.getElementById('acc-pin').value
        })
      });
      const d = await r.json().catch(()=>({}));
      if (!r.ok) { alert(d.detail || 'Chyba'); return; }
      alert('Účet @' + d.username + ' byl přidán do rodiny!');
      document.getElementById('acc-u').value = ''; document.getElementById('acc-pw').value = '';
      load();
    }

    async function genInvite() {
      const r = await fetch('/api/family/invite-code', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({ role: document.getElementById('acc-role').value }) });
      const d = await r.json();
      document.getElementById('inv-out').innerHTML = `Pozvánkový kód pro člena (zadá v Nastavení účtu → Připojit se k rodině): <strong class="mono" style="font-size:15px; color:#fff;">${esc(d.code)}</strong>`;
    }

    function applyRolePresets(role) {
      document.getElementById('f-kids').checked = (role === 'kid');
      document.getElementById('f-up').checked = (role === 'parent');
      document.getElementById('f-vfs').checked = (role !== 'kid');
      document.getElementById('f-pc').checked = (role === 'parent');
      document.getElementById('f-fam').checked = (role === 'parent');
      document.getElementById('f-rating').value = role === 'kid' ? '6' : (role === 'teen' ? '12' : '18');
    }

    function newProfileForm() {
      document.getElementById('form-title').textContent = 'Nový profil';
      document.getElementById('f-id').value = ''; document.getElementById('f-name').value = ''; document.getElementById('f-linked').value = '';
      document.getElementById('f-pin').value = ''; document.getElementById('f-bstart').value = ''; document.getElementById('f-bend').value = '';
      document.getElementById('f-limit').value = '0';
      document.getElementById('prof-av-box').style.display = 'none';
      applyRolePresets('kid');
    }

    function editProfile(pid) {
      const p = (DATA.profiles || []).find(x => x.id === pid); if (!p) return;
      document.getElementById('form-title').textContent = 'Upravit profil: ' + p.name;
      document.getElementById('f-id').value = p.id;
      document.getElementById('f-name').value = p.name;
      document.getElementById('f-linked').value = p.linked_username || '';
      document.getElementById('f-role').value = p.role;
      document.getElementById('f-pin').value = '';
      document.getElementById('f-rating').value = String(p.max_rating);
      document.getElementById('f-limit').value = String(p.daily_limit_min || 0);
      document.getElementById('f-bstart').value = p.bedtime_start || '';
      document.getElementById('f-bend').value = p.bedtime_end || '';
      document.getElementById('f-kids').checked = Boolean(p.kids_mode);
      document.getElementById('f-up').checked = Boolean(p.can_upload_media);
      document.getElementById('f-vfs').checked = Boolean(p.can_access_vfs);
      document.getElementById('f-pc').checked = Boolean(p.can_access_pc);
      document.getElementById('f-fam').checked = Boolean(p.can_manage_family);
      document.getElementById('prof-av-box').style.display = 'block';
    }

    async function uploadProfAvatar(f) {
      const pid = document.getElementById('f-id').value; if (!f || !pid) return;
      const fd = new FormData(); fd.append('file', f);
      const r = await fetch('/api/account/avatar?profile_id=' + encodeURIComponent(pid), { method:'POST', body:fd });
      if (r.ok) { alert('Profilová fotka nahrána'); load(); }
    }

    async function saveProfile() {
      const id = document.getElementById('f-id').value;
      const col = COLORS[Math.floor(Math.random() * COLORS.length)];
      const payload = {
        id, name: document.getElementById('f-name').value, linked_username: document.getElementById('f-linked').value,
        role: document.getElementById('f-role').value, max_rating: Number(document.getElementById('f-rating').value),
        daily_limit_min: Number(document.getElementById('f-limit').value || 0),
        bedtime_start: document.getElementById('f-bstart').value.trim(), bedtime_end: document.getElementById('f-bend').value.trim(),
        kids_mode: document.getElementById('f-kids').checked, can_upload_media: document.getElementById('f-up').checked,
        can_access_vfs: document.getElementById('f-vfs').checked, can_access_pc: document.getElementById('f-pc').checked,
        can_manage_family: document.getElementById('f-fam').checked, avatar_c1: col[0], avatar_c2: col[1]
      };
      const pinVal = document.getElementById('f-pin').value;
      if (pinVal.trim() || !id) payload.pin = pinVal.trim();
      const r = await fetch('/api/family/profiles/save', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload) });
      if (!r.ok) { alert((await r.json()).detail); return; }
      newProfileForm(); load();
    }

    async function delProfile(pid) {
      if (!confirm('Smazat tento profil?')) return;
      const r = await fetch('/api/family/profiles/' + encodeURIComponent(pid), { method:'DELETE' });
      if (!r.ok) alert((await r.json()).detail);
      load();
    }

    async function saveLicense() {
      await fetch('/api/family/license', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({ plan_id:document.getElementById('lic-plan').value, license_key:document.getElementById('lic-key').value }) });
      alert('Licence uložena'); load();
    }
    load();
  </script>
</body>
</html>
"""


ACCOUNT_SETTINGS_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Nastavení účtu & Profilovka — VaultGrid</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@500;600;700;800;900&family=JetBrains+Mono:wght@500;600&display=swap" rel="stylesheet">
  <style>
    :root { --bg:#05070C; --card:#0D121E; --border:rgba(255,255,255,0.09); --text:#F8FAFC; --muted:#94A3B8; --accent:#38BDF8; --ok:#22C55E; }
    * { box-sizing:border-box; }
    body { margin:0; background:var(--bg); color:var(--text); font-family:Inter,system-ui,sans-serif; padding:24px; }
    .wrap { max-width:860px; margin:0 auto; }
    .card { background:var(--card); border:1px solid var(--border); border-radius:20px; padding:24px; margin-bottom:16px; }
    .btn { padding:10px 15px; border-radius:10px; border:1px solid var(--border); background:rgba(255,255,255,0.06); color:#fff; font-weight:700; font-size:13px; cursor:pointer; text-decoration:none; display:inline-flex; align-items:center; gap:6px; }
    .btn-pri { background:linear-gradient(135deg,#38BDF8,#6366F1); border:none; }
    .btn-ok { background:linear-gradient(135deg,#22C55E,#10B981); color:#031108; border:none; font-weight:800; }
    .inp { width:100%; padding:10px 12px; border-radius:10px; background:#03050a; border:1px solid rgba(255,255,255,0.14); color:#fff; font-size:13px; margin-bottom:10px; outline:none; }
    .ava { width:84px; height:84px; border-radius:22px; overflow:hidden; background:linear-gradient(135deg,#38BDF8,#6366F1); display:grid; place-items:center; font-size:32px; font-weight:900; flex-shrink:0; }
    .ava img { width:100%; height:100%; object-fit:cover; }
  </style>
</head>
<body>
  <div class="wrap">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:18px; flex-wrap:wrap; gap:10px;">
      <h1 style="margin:0; font-size:24px; font-weight:900;">Nastavení účtu VaultGrid</h1>
      <div style="display:flex; gap:8px;">
        <a class="btn" href="/profiles">Výběr profilu</a>
        <a class="btn btn-pri" href="/">← Zpět do OS</a>
      </div>
    </div>

    <div class="card" style="display:flex; align-items:center; gap:20px; flex-wrap:wrap;">
      <div class="ava" id="av-box">U</div>
      <div style="flex:1; min-width:220px;">
        <strong id="u-lbl" style="font-size:18px; display:block;">Načítám...</strong>
        <span id="u-fam" style="font-size:12.5px; color:var(--muted);">Rodina</span>
        <div style="margin-top:10px;">
          <label class="btn btn-pri" style="cursor:pointer;">Nahrát profilovou fotku<input type="file" accept="image/*" style="display:none;" onchange="uploadAv(this.files[0])"></label>
        </div>
      </div>
    </div>

    <div class="card">
      <h3 style="margin:0 0 12px;">Osobní údaje & Změna hesla</h3>
      <label style="font-size:11.5px; color:var(--muted);">Zobrazované jméno</label>
      <input class="inp" id="ac-name">
      <label style="font-size:11.5px; color:var(--muted);">E-mail</label>
      <input class="inp" id="ac-email" type="email">
      <div style="display:grid; grid-template-columns:1fr 1fr; gap:10px;">
        <div><label style="font-size:11.5px; color:var(--muted);">Současné heslo (jen při změně hesla)</label><input class="inp" id="ac-cpw" type="password"></div>
        <div><label style="font-size:11.5px; color:var(--muted);">Nové heslo (min. 6 znaků)</label><input class="inp" id="ac-npw" type="password"></div>
      </div>
      <button class="btn btn-ok" onclick="saveAccount()">Uložit změny účtu</button>
    </div>

    <div class="card">
      <h3 style="margin:0 0 8px;">Připojit se k jiné rodině</h3>
      <p style="font-size:12.5px; color:var(--muted); margin:0 0 10px;">Máš pozvánkový kód od správce rodiny (např. FAM-8K2P1A)? Zadej ho níže a sdílej společné kino a licenci.</p>
      <div style="display:flex; gap:8px;">
        <input class="inp" id="fam-code" placeholder="FAM-XXXXXX" style="margin:0;">
        <button class="btn btn-pri" onclick="joinFamily()">Připojit se</button>
      </div>
    </div>
  </div>

  <script>
    async function load() {
      const d = await (await fetch('/api/account/me')).json();
      const u = d.user || {};
      document.getElementById('u-lbl').textContent = `${u.display_name || u.username} (@${u.username})`;
      document.getElementById('u-fam').textContent = d.is_family_owner ? 'Jsi hlavním vlastníkem své rodiny' : `Člen rodiny vlastníka @${d.family_owner}`;
      document.getElementById('ac-name').value = u.display_name || '';
      document.getElementById('ac-email').value = u.email || '';
      const av = document.getElementById('av-box');
      if (d.avatar_url) av.innerHTML = `<img src="${d.avatar_url}">`;
      else av.textContent = (u.username || 'U')[0].toUpperCase();
    }

    async function uploadAv(file) {
      if (!file) return;
      const fd = new FormData(); fd.append('file', file);
      const r = await fetch('/api/account/avatar', { method:'POST', body:fd });
      if (r.ok) { alert('Profilová fotka uložena!'); load(); }
      else alert((await r.json()).detail);
    }

    async function saveAccount() {
      const r = await fetch('/api/account/update', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({
          display_name: document.getElementById('ac-name').value,
          email: document.getElementById('ac-email').value,
          current_password: document.getElementById('ac-cpw').value,
          new_password: document.getElementById('ac-npw').value
        })
      });
      const d = await r.json().catch(()=>({}));
      if (r.ok) { alert('Uloženo!'); document.getElementById('ac-cpw').value=''; document.getElementById('ac-npw').value=''; load(); }
      else alert(d.detail || 'Chyba');
    }

    async function joinFamily() {
      const r = await fetch('/api/family/join', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({code:document.getElementById('fam-code').value}) });
      const d = await r.json().catch(()=>({}));
      if (r.ok) { alert('Připojeno k rodině @' + d.family_owner); location.href = '/profiles'; }
      else alert(d.detail || 'Neplatný kód');
    }
    load();
  </script>
</body>
</html>
"""
