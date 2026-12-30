import os
import re
import json
import hmac
import time
import uuid
import hashlib
import sqlite3
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Tuple
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse


AVATAR_GRADIENTS = [
    ("#38BDF8", "#2563EB"),
    ("#F59E0B", "#EA580C"),
    ("#10B981", "#059669"),
    ("#A855F7", "#6366F1"),
    ("#EC4899", "#DB2777"),
    ("#14B8A6", "#0F766E"),
]

FAMILY_PLANS = {
    "family_free": {"name": "Rodina Start", "max_profiles": 4, "max_storage_gb": 50, "price": "0 Kč"},
    "family_plus": {"name": "Rodina Plus", "max_profiles": 8, "max_storage_gb": 500, "price": "199 Kč / měs"},
    "family_pro": {"name": "Rodina Pro 4K", "max_profiles": 15, "max_storage_gb": 2048, "price": "399 Kč / měs"},
    "enterprise": {"name": "VaultGrid Titan Unlimited", "max_profiles": 100, "max_storage_gb": 10240, "price": "Custom"},
}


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

    import main as _m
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

    def _ensure_owner_defaults(conn: sqlite3.Connection, user: Dict[str, Any]) -> None:
        uname = user["username"].lower()
        cnt = conn.execute("SELECT COUNT(*) FROM family_profiles WHERE owner_username=?", (uname,)).fetchone()[0]
        if cnt == 0:
            pid = f"prof_{uuid.uuid4().hex[:8]}"
            disp = user.get("display_name") or user["username"]
            conn.execute(
                """INSERT INTO family_profiles
                   (id, owner_username, name, role, avatar_c1, avatar_c2, avatar_icon, pin_hash,
                    max_rating, kids_mode, can_upload_media, can_access_vfs, can_access_pc, can_manage_family, created_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (pid, uname, disp, "parent", "#38BDF8", "#2563EB", "crown", "", 18, 0, 1, 1, 1, 1, now_iso()),
            )
        lic = conn.execute("SELECT * FROM family_license WHERE owner_username=?", (uname,)).fetchone()
        if not lic:
            plan_id = "enterprise" if user.get("role") in ("superadmin", "admin") else "family_plus"
            p_info = FAMILY_PLANS[plan_id]
            lkey = f"VG-{NODE_ID.upper()[:4]}-{uuid.uuid4().hex[:4].upper()}-{uuid.uuid4().hex[:4].upper()}"
            conn.execute(
                """INSERT INTO family_license
                   (owner_username, plan_id, license_key, max_profiles, max_storage_gb, status, expires_at, updated_at)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (uname, plan_id, lkey, p_info["max_profiles"], p_info["max_storage_gb"], "active", "", now_iso()),
            )
        conn.commit()

    def _sign_profile_cookie(owner: str, profile_id: str) -> str:
        payload = f"{NODE_ID}|{owner.lower()}|{profile_id}|{int(time.time())}"
        sig = hmac.new(SIGN_SECRET.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()[:24]
        return f"{payload}|{sig}"

    def _verify_profile_cookie(token: Optional[str], owner: str) -> Optional[str]:
        if not token:
            return None
        parts = token.split("|")
        if len(parts) != 5:
            return None
        n_id, tok_owner, pid, ts, sig = parts
        if n_id != NODE_ID or tok_owner != owner.lower():
            return None
        expected = hmac.new(
            SIGN_SECRET.encode("utf-8"), f"{n_id}|{tok_owner}|{pid}|{ts}".encode("utf-8"), hashlib.sha256
        ).hexdigest()[:24]
        if not hmac.compare_digest(sig.encode("utf-8"), expected.encode("utf-8")):
            return None
        return pid

    def _public_profile(row: sqlite3.Row, conn: Optional[sqlite3.Connection] = None) -> Dict[str, Any]:
        d = dict(row)
        d["has_pin"] = bool(d.pop("pin_hash", ""))
        d["kids_mode"] = bool(d.get("kids_mode"))
        d["can_upload_media"] = bool(d.get("can_upload_media"))
        d["can_access_vfs"] = bool(d.get("can_access_vfs"))
        d["can_access_pc"] = bool(d.get("can_access_pc"))
        d["can_manage_family"] = bool(d.get("can_manage_family"))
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

    def get_active_profile(request: Request, user: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        u = user or current_user(request)
        if not u:
            return None
        uname = u["username"].lower()
        with _get_conn() as conn:
            _ensure_owner_defaults(conn, u)
            pid = _verify_profile_cookie(request.cookies.get("vg_profile"), uname)
            row = None
            if pid:
                row = conn.execute("SELECT * FROM family_profiles WHERE id=? AND owner_username=?", (pid, uname)).fetchone()
            if not row:
                row = conn.execute("SELECT * FROM family_profiles WHERE owner_username=? ORDER BY can_manage_family DESC, created_at ASC LIMIT 1", (uname,)).fetchone()
            return _public_profile(row, conn) if row else None

    def require_family_admin(request: Request) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        u = require_user(request)
        prof = get_active_profile(request, u)
        if not prof or not prof.get("can_manage_family"):
            raise HTTPException(status_code=403, detail="Vyžadován profil Rodiče nebo Správce rodiny.")
        return u, prof

    # Export do kontextu pro VaultMedia a VaultGrid Core
    ctx["get_active_profile"] = get_active_profile
    app.state.get_active_profile = get_active_profile
    app.state.family_plans = FAMILY_PLANS

    # ==================== API ENDPOINTY ====================
    @router.get("/api/family/profiles")
    def api_list_profiles(request: Request):
        u = require_user(request)
        uname = u["username"].lower()
        with _get_conn() as conn:
            _ensure_owner_defaults(conn, u)
            rows = conn.execute("SELECT * FROM family_profiles WHERE owner_username=? ORDER BY can_manage_family DESC, created_at ASC", (uname,)).fetchall()
            active_id = _verify_profile_cookie(request.cookies.get("vg_profile"), uname)
            profs = [_public_profile(r, conn) for r in rows]
            if not active_id and profs:
                active_id = profs[0]["id"]
            lic = dict(conn.execute("SELECT * FROM family_license WHERE owner_username=?", (uname,)).fetchone())
        return {"ok": True, "profiles": profs, "active_profile_id": active_id, "license": lic, "plans": FAMILY_PLANS}

    @router.post("/api/family/profiles/select")
    async def api_select_profile(request: Request):
        u = require_user(request)
        body = await request.json()
        pid = str(body.get("profile_id") or "").strip()
        pin = str(body.get("pin") or "").strip()
        uname = u["username"].lower()
        with _get_conn() as conn:
            row = conn.execute("SELECT * FROM family_profiles WHERE id=? AND owner_username=?", (pid, uname)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Profil nenalezen")
            if row["pin_hash"]:
                if _hash_pin(pid, pin) != row["pin_hash"]:
                    raise HTTPException(status_code=403, detail="Nesprávný PIN profilu")
            prof = _public_profile(row, conn)

        resp = JSONResponse({"ok": True, "profile": prof})
        resp.set_cookie("vg_profile", _sign_profile_cookie(uname, pid), httponly=True, samesite="lax", max_age=86400 * 30)
        return resp

    @router.post("/api/family/profiles/save")
    async def api_save_profile(request: Request):
        u, _ = require_family_admin(request)
        uname = u["username"].lower()
        body = await request.json()
        pid = str(body.get("id") or "").strip()
        name = str(body.get("name") or "Člen rodiny").strip()[:40]
        role = str(body.get("role") or "member").strip().lower()
        if role not in ("parent", "adult", "teen", "kid"):
            role = "adult"

        c1 = str(body.get("avatar_c1") or "#38BDF8")[:16]
        c2 = str(body.get("avatar_c2") or "#2563EB")[:16]
        icon = str(body.get("avatar_icon") or ("smile" if role == "kid" else "user"))[:20]
        max_rating = int(body.get("max_rating") if body.get("max_rating") is not None else (6 if role == "kid" else (12 if role == "teen" else 18)))
        kids_mode = 1 if (body.get("kids_mode") or role == "kid") else 0
        can_upload = 1 if body.get("can_upload_media", role == "parent") else 0
        can_vfs = 1 if body.get("can_access_vfs", role != "kid") else 0
        can_pc = 1 if body.get("can_access_pc", role == "parent") else 0
        can_fam = 1 if body.get("can_manage_family", role == "parent") else 0
        b_start = str(body.get("bedtime_start") or "")[:5]
        b_end = str(body.get("bedtime_end") or "")[:5]
        daily_lim = max(0, int(body.get("daily_limit_min") or 0))
        quota_mb = max(0, int(body.get("quota_mb") or 0))
        new_pin = body.get("pin")

        with _get_conn() as conn:
            _ensure_owner_defaults(conn, u)
            lic = conn.execute("SELECT max_profiles FROM family_license WHERE owner_username=?", (uname,)).fetchone()
            max_p = lic["max_profiles"] if lic else 8

            existing = conn.execute("SELECT * FROM family_profiles WHERE id=? AND owner_username=?", (pid, uname)).fetchone() if pid else None
            if existing:
                pin_hash = existing["pin_hash"]
                if new_pin is not None:
                    pin_hash = _hash_pin(pid, str(new_pin)) if str(new_pin).strip() else ""
                conn.execute(
                    """UPDATE family_profiles SET name=?, role=?, avatar_c1=?, avatar_c2=?, avatar_icon=?, pin_hash=?,
                       max_rating=?, kids_mode=?, can_upload_media=?, can_access_vfs=?, can_access_pc=?, can_manage_family=?,
                       bedtime_start=?, bedtime_end=?, daily_limit_min=?, quota_mb=? WHERE id=?""",
                    (name, role, c1, c2, icon, pin_hash, max_rating, kids_mode, can_upload, can_vfs, can_pc, can_fam, b_start, b_end, daily_lim, quota_mb, pid),
                )
            else:
                cur_cnt = conn.execute("SELECT COUNT(*) FROM family_profiles WHERE owner_username=?", (uname,)).fetchone()[0]
                if cur_cnt >= max_p:
                    raise HTTPException(status_code=403, detail=f"Dosažen limit licence ({max_p} profilů). Zvyš tarif v sekci Licence.")
                pid = f"prof_{uuid.uuid4().hex[:8]}"
                pin_hash = _hash_pin(pid, str(new_pin or "")) if new_pin else ""
                conn.execute(
                    """INSERT INTO family_profiles
                       (id, owner_username, name, role, avatar_c1, avatar_c2, avatar_icon, pin_hash,
                        max_rating, kids_mode, can_upload_media, can_access_vfs, can_access_pc, can_manage_family,
                        bedtime_start, bedtime_end, daily_limit_min, quota_mb, created_at)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (pid, uname, name, role, c1, c2, icon, pin_hash, max_rating, kids_mode, can_upload, can_vfs, can_pc, can_fam, b_start, b_end, daily_lim, quota_mb, now_iso()),
                )
            conn.commit()
            saved = _public_profile(conn.execute("SELECT * FROM family_profiles WHERE id=?", (pid,)).fetchone(), conn)

        add_audit(u["username"], "FAMILY_PROFILE_SAVE", "INFO", f"Profil '{name}' ({role})")
        return {"ok": True, "profile": saved}

    @router.delete("/api/family/profiles/{pid}")
    def api_delete_profile(pid: str, request: Request):
        u, _ = require_family_admin(request)
        uname = u["username"].lower()
        with _get_conn() as conn:
            parents = conn.execute("SELECT id FROM family_profiles WHERE owner_username=? AND can_manage_family=1", (uname,)).fetchall()
            if len(parents) <= 1 and any(p["id"] == pid for p in parents):
                raise HTTPException(status_code=400, detail="Nelze smazat posledního hlavního rodiče/správce rodiny.")
            conn.execute("DELETE FROM family_profiles WHERE id=? AND owner_username=?", (pid, uname))
            conn.commit()
        return {"ok": True}

    @router.post("/api/family/license")
    async def api_update_license(request: Request):
        u, _ = require_family_admin(request)
        uname = u["username"].lower()
        body = await request.json()
        plan_id = str(body.get("plan_id") or "").strip()
        lkey = str(body.get("license_key") or "").strip()

        with _get_conn() as conn:
            _ensure_owner_defaults(conn, u)
            if plan_id in FAMILY_PLANS:
                p = FAMILY_PLANS[plan_id]
                conn.execute(
                    "UPDATE family_license SET plan_id=?, max_profiles=?, max_storage_gb=?, updated_at=? WHERE owner_username=?",
                    (plan_id, p["max_profiles"], p["max_storage_gb"], now_iso(), uname),
                )
            if lkey:
                conn.execute("UPDATE family_license SET license_key=?, status='active', updated_at=? WHERE owner_username=?", (lkey, now_iso(), uname))
            conn.commit()
            lic = dict(conn.execute("SELECT * FROM family_license WHERE owner_username=?", (uname,)).fetchone())
        add_audit(u["username"], "FAMILY_LICENSE", "INFO", f"Aktualizována licence {lic['plan_id']}")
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
                """INSERT INTO family_watch_time (profile_id, day_str, minutes_used) VALUES (?,?,1)
                   ON CONFLICT(profile_id, day_str) DO UPDATE SET minutes_used = minutes_used + 1""",
                (prof["id"], today),
            )
            conn.commit()
            wt = conn.execute("SELECT minutes_used FROM family_watch_time WHERE profile_id=? AND day_str=?", (prof["id"], today)).fetchone()
        used = wt["minutes_used"] if wt else 0
        lim = int(prof.get("daily_limit_min") or 0)
        b_locked, b_reason = is_bedtime_locked(prof)
        return {
            "ok": True,
            "minutes_used_today": used,
            "limit_reached": (lim > 0 and used >= lim),
            "bedtime_locked": b_locked,
            "bedtime_reason": b_reason,
        }

    # ==================== UI STRÁNKY: /profiles A /family ====================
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
      width:170px; padding:18px 14px; border-radius:22px; background:rgba(16,21,34,0.82);
      border:2px solid var(--border); cursor:pointer; outline:none;
      transition: transform 0.22s cubic-bezier(0.22,1,0.36,1), border-color 0.18s, box-shadow 0.22s;
    }
    .prof-card:hover, .prof-card:focus-visible, .prof-card.tv-focus {
      transform: translateY(-6px) scale(1.06);
      border-color: var(--accent);
      box-shadow: 0 20px 44px rgba(56,189,248,0.28);
    }
    .ava {
      width:86px; height:86px; border-radius:22px; margin:0 auto 14px;
      display:grid; place-items:center; color:#fff; font-size:32px; font-weight:900;
      box-shadow: 0 12px 26px rgba(0,0,0,0.45);
    }
    .tag { display:inline-block; margin-top:6px; padding:2px 8px; border-radius:99px; font-size:10.5px; font-weight:800; background:rgba(255,255,255,0.08); color:var(--muted); }
    .tag.kid { background:rgba(34,197,94,0.18); color:#4ade80; }
    .tag.parent { background:rgba(229,160,13,0.18); color:#fbbf24; }
    .btn { padding:10px 18px; border-radius:11px; border:1px solid var(--border); background:rgba(255,255,255,0.06); color:#fff; font-weight:700; cursor:pointer; text-decoration:none; display:inline-flex; align-items:center; gap:7px; }
    .btn:focus-visible, .btn:hover { border-color:var(--accent); background:rgba(56,189,248,0.15); }
    .pin-bg { position:fixed; inset:0; background:rgba(3,5,10,0.86); backdrop-filter:blur(14px); display:none; place-items:center; z-index:50; }
    .pin-bg.open { display:grid; }
    .pin-box { width:min(350px,92vw); padding:28px; border-radius:22px; background:var(--card); border:1px solid rgba(255,255,255,0.16); text-align:center; }
    .pin-inp { width:100%; padding:14px; border-radius:12px; background:#04060b; border:1px solid var(--border); color:#fff; font-size:22px; text-align:center; letter-spacing:0.35em; margin:14px 0; outline:none; }
    .pin-inp:focus { border-color:var(--accent); }
    .pad { display:grid; grid-template-columns:repeat(3,1fr); gap:8px; margin-bottom:14px; }
    .pad button { padding:14px; border-radius:12px; border:1px solid var(--border); background:rgba(255,255,255,0.06); color:#fff; font-size:17px; font-weight:800; cursor:pointer; }
    .pad button:hover, .pad button:focus-visible { border-color:var(--accent); background:rgba(56,189,248,0.2); }
  </style>
</head>
<body>
  <div class="wrap">
    <div style="font-size:11.5px; font-weight:800; color:var(--accent); letter-spacing:0.08em; margin-bottom:8px;">VAULTGRID RODINA & PROFILY</div>
    <h1 style="margin:0; font-size:clamp(26px,4vw,40px); font-weight:900;">Kdo právě používá VaultGrid?</h1>
    <div style="font-size:13px; color:var(--muted); margin-top:8px;">Ovládej myší, klávesnicí nebo TV dálkovým ovladačem (Šipky + OK)</div>

    <div class="grid" id="p-grid"></div>

    <div style="display:flex; justify-content:center; gap:12px; flex-wrap:wrap;">
      <a class="btn" href="/family">Správa rodiny, PINů & Licencí</a>
      <a class="btn" href="/">Zpět do OS</a>
    </div>
  </div>

  <div class="pin-bg" id="pin-bg" onclick="if(event.target===this)closePin()">
    <div class="pin-box">
      <h3 style="margin:0 0 4px;" id="pin-name">Zadej PIN profilu</h3>
      <div style="font-size:12px; color:var(--muted);" id="pin-err">Chráněno rodičovským PINem</div>
      <input class="pin-inp" id="pin-val" type="password" inputmode="numeric" maxlength="8" placeholder="••••">
      <div class="pad">
        <button onclick="addDigit('1')">1</button><button onclick="addDigit('2')">2</button><button onclick="addDigit('3')">3</button>
        <button onclick="addDigit('4')">4</button><button onclick="addDigit('5')">5</button><button onclick="addDigit('6')">6</button>
        <button onclick="addDigit('7')">7</button><button onclick="addDigit('8')">8</button><button onclick="addDigit('9')">9</button>
        <button onclick="document.getElementById('pin-val').value=''">C</button><button onclick="addDigit('0')">0</button><button onclick="submitPin()" style="background:var(--accent);color:#040812;">OK</button>
      </div>
      <button class="btn" style="width:100%; justify-content:center;" onclick="closePin()">Zrušit</button>
    </div>
  </div>

  <script>
    const NEXT_URL = new URLSearchParams(location.search).get('next') || '/';
    let PROFS = [], SEL_PID = '', FOCUS_I = 0;

    function esc(s) { return String(s||'').replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    function roleLbl(p) {
      if (p.role === 'parent') return 'Rodič / Správce';
      if (p.kids_mode || p.role === 'kid') return 'Dětský profil (' + p.max_rating + '+)';
      if (p.role === 'teen') return 'Teen (' + p.max_rating + '+)';
      return 'Člen rodiny';
    }

    async function load() {
      const d = await (await fetch('/api/family/profiles')).json();
      PROFS = d.profiles || [];
      const grid = document.getElementById('p-grid');
      grid.innerHTML = PROFS.map((p, idx) => `
        <button class="prof-card" tabindex="0" data-idx="${idx}" onclick="pickProfile('${esc(p.id)}')">
          <div class="ava" style="background:linear-gradient(135deg,${esc(p.avatar_c1)},${esc(p.avatar_c2)});">${esc((p.name||'U')[0].toUpperCase())}</div>
          <strong style="font-size:16px; display:block;">${esc(p.name)}</strong>
          <span class="tag ${p.role==='parent'?'parent':(p.kids_mode?'kid':'')}">${esc(roleLbl(p))}</span>
          <div style="font-size:11px; color:var(--muted); margin-top:7px;">
            ${p.has_pin ? 'Chráněno PINem' : 'Bez PINu'}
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
        document.getElementById('pin-name').textContent = 'PIN pro: ' + p.name;
        document.getElementById('pin-err').textContent = 'Zadej 4–6místný PIN';
        document.getElementById('pin-err').style.color = '#94A3B8';
        document.getElementById('pin-val').value = '';
        document.getElementById('pin-bg').classList.add('open');
        document.getElementById('pin-val').focus();
      } else {
        confirmSelect(pid, '');
      }
    }

    function addDigit(d) {
      const inp = document.getElementById('pin-val');
      inp.value = (inp.value + d).slice(0, 8);
    }
    function closePin() { document.getElementById('pin-bg').classList.remove('open'); }
    function submitPin() { confirmSelect(SEL_PID, document.getElementById('pin-val').value); }

    async function confirmSelect(pid, pin) {
      const r = await fetch('/api/family/profiles/select', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({ profile_id: pid, pin })
      });
      if (r.ok) {
        location.href = NEXT_URL;
      } else {
        const err = document.getElementById('pin-err');
        err.textContent = 'Nesprávný PIN, zkus to znovu';
        err.style.color = '#EF4444';
        document.getElementById('pin-val').value = '';
      }
    }

    // Plná podpora TV ovladače (Šipky + Enter + Zpět)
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
  <title>Rodina, Dětská kontrola & Licence — VaultGrid</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@500;600;700;800;900&family=JetBrains+Mono:wght@500;600&display=swap" rel="stylesheet">
  <style>
    :root { --bg:#05070C; --card:#0D121E; --border:rgba(255,255,255,0.09); --text:#F8FAFC; --muted:#94A3B8; --accent:#38BDF8; --ok:#22C55E; --amber:#E5A00D; --bad:#EF4444; }
    * { box-sizing:border-box; }
    body { margin:0; background:var(--bg); color:var(--text); font-family:Inter,system-ui,sans-serif; padding:24px; }
    .mono { font-family:'JetBrains Mono', monospace; }
    .wrap { max-width:1180px; margin:0 auto; }
    .grid { display:grid; grid-template-columns:1.35fr 1fr; gap:18px; }
    @media (max-width:920px) { .grid { grid-template-columns:1fr; } }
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
        <h1 style="margin:0; font-size:24px; font-weight:900;">Rodina, Dětská kontrola & Licence</h1>
        <div style="font-size:13px; color:var(--muted);">Správa rodinných profilů, PIN zámků, věkových limitů, večerky a oprávnění pro celý VaultGrid i Media Server</div>
      </div>
      <div style="display:flex; gap:8px; flex-wrap:wrap;">
        <a class="btn" href="/profiles">Přepnout profil</a>
        <a class="btn" href="/media/studio">Media Studio (Rodič)</a>
        <a class="btn btn-pri" href="/">← Zpět do OS</a>
      </div>
    </div>

    <div class="grid">
      <div>
        <div class="card">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:14px;">
            <h3 style="margin:0;">Členové rodiny & Profily</h3>
            <button class="btn btn-ok" onclick="newProfileForm()">+ Přidat člena</button>
          </div>
          <div id="fam-list">Načítám...</div>
        </div>

        <div class="card">
          <h3 style="margin:0 0 12px;">Licence & Rodinný tarif</h3>
          <div id="lic-info" style="margin-bottom:14px;"></div>
          <div style="display:grid; grid-template-columns:1fr 1fr; gap:10px;">
            <div>
              <label style="font-size:11.5px; color:var(--muted); display:block; margin-bottom:4px;">Změnit tarif rodiny</label>
              <select class="sel" id="lic-plan"></select>
            </div>
            <div>
              <label style="font-size:11.5px; color:var(--muted); display:block; margin-bottom:4px;">Licenční klíč</label>
              <input class="inp mono" id="lic-key" placeholder="VG-...">
            </div>
          </div>
          <button class="btn btn-pri" onclick="saveLicense()">Uložit licenci & tarif</button>
        </div>
      </div>

      <div class="card">
        <h3 style="margin:0 0 14px;" id="form-title">Nový rodinný profil</h3>
        <input type="hidden" id="f-id">
        <label style="font-size:11.5px; color:var(--muted);">Jméno člena</label>
        <input class="inp" id="f-name" placeholder="Např. Tomáš, Ema...">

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
              <option value="18" selected>18+ (Vše bez omezení)</option>
            </select>
          </div>
          <div>
            <label style="font-size:11.5px; color:var(--muted);">Denní limit sledování (min, 0=neomezeně)</label>
            <input class="inp mono" id="f-limit" type="number" min="0" value="0">
          </div>
        </div>

        <div style="display:grid; grid-template-columns:1fr 1fr; gap:10px;">
          <div>
            <label style="font-size:11.5px; color:var(--muted);">Večerka OD (např. 21:00)</label>
            <input class="inp mono" id="f-bstart" placeholder="21:00">
          </div>
          <div>
            <label style="font-size:11.5px; color:var(--muted);">Večerka DO (např. 07:00)</label>
            <input class="inp mono" id="f-bend" placeholder="07:00">
          </div>
        </div>

        <div style="padding:12px; border-radius:12px; background:rgba(255,255,255,0.03); border:1px solid var(--border); margin:8px 0 14px;">
          <div style="font-size:11px; font-weight:800; color:var(--muted); margin-bottom:8px;">OPRÁVNĚNÍ V SYSTÉMU</div>
          <label class="chk"><input type="checkbox" id="f-kids"> Dětský bezpečný režim rozhraní</label>
          <label class="chk"><input type="checkbox" id="f-up"> Smí nahrávat & spravovat Media Server (/media/studio)</label>
          <label class="chk"><input type="checkbox" id="f-vfs" checked> Přístup k souborům VaultDrive (VFS)</label>
          <label class="chk"><input type="checkbox" id="f-pc"> Vzdálené ovládání PC (WebRTC)</label>
          <label class="chk"><input type="checkbox" id="f-fam"> Správce rodiny, PINů & Licencí</label>
        </div>

        <button class="btn btn-ok" style="width:100%; justify-content:center;" onclick="saveProfile()">Uložit profil člena</button>
      </div>
    </div>
  </div>

  <script>
    let DATA = {};
    const COLORS = [['#38BDF8','#2563EB'],['#F59E0B','#EA580C'],['#10B981','#059669'],['#A855F7','#6366F1'],['#EC4899','#DB2777']];
    function esc(s) { return String(s||'').replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }

    async function load() {
      DATA = await (await fetch('/api/family/profiles')).json();
      const profs = DATA.profiles || [];
      document.getElementById('fam-list').innerHTML = profs.map(p => `
        <div style="display:flex; justify-content:space-between; align-items:center; padding:12px; border:1px solid var(--border); border-radius:14px; margin-bottom:8px; flex-wrap:wrap; gap:10px;">
          <div style="display:flex; align-items:center; gap:12px;">
            <div style="width:42px; height:42px; border-radius:12px; background:linear-gradient(135deg,${esc(p.avatar_c1)},${esc(p.avatar_c2)}); display:grid; place-items:center; font-weight:900;">${esc((p.name||'U')[0].toUpperCase())}</div>
            <div>
              <strong>${esc(p.name)}</strong>
              <span class="pill ${p.role==='parent'?'amber':(p.kids_mode?'ok':'')}" style="margin-left:6px;">${esc(p.role.toUpperCase())} • ${p.max_rating}+</span>
              <div style="font-size:11.5px; color:var(--muted); margin-top:3px;">
                ${p.has_pin ? 'PIN zapnut' : 'Bez PINu'}
                ${p.can_upload_media ? ' • Media Studio' : ''}
                ${p.bedtime_start ? ` • Večerka ${p.bedtime_start}-${p.bedtime_end}` : ''}
                ${p.daily_limit_min ? ` • Limit ${p.minutes_used_today||0}/${p.daily_limit_min} min` : ''}
              </div>
            </div>
          </div>
          <div style="display:flex; gap:6px;">
            <button class="btn" onclick="editProfile('${esc(p.id)}')">Upravit</button>
            <button class="btn btn-bad" onclick="delProfile('${esc(p.id)}')">Smazat</button>
          </div>
        </div>
      `).join('');

      const lic = DATA.license || {};
      const plans = DATA.plans || {};
      document.getElementById('lic-info').innerHTML = `
        <div style="display:flex; gap:12px; flex-wrap:wrap;">
          <span class="pill ok">Stav: ${esc((lic.status||'active').toUpperCase())}</span>
          <span class="pill">Profily: ${profs.length} / ${lic.max_profiles||8}</span>
          <span class="pill">Úložiště licence: ${lic.max_storage_gb||500} GB</span>
        </div>
      `;
      document.getElementById('lic-plan').innerHTML = Object.entries(plans).map(([k, v]) => `<option value="${k}" ${lic.plan_id===k?'selected':''}>${esc(v.name)} (${v.max_profiles} profilů • ${v.price})</option>`).join('');
      document.getElementById('lic-key').value = lic.license_key || '';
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
      document.getElementById('form-title').textContent = 'Nový rodinný profil';
      document.getElementById('f-id').value = '';
      document.getElementById('f-name').value = '';
      document.getElementById('f-role').value = 'kid';
      document.getElementById('f-pin').value = '';
      document.getElementById('f-bstart').value = '';
      document.getElementById('f-bend').value = '';
      document.getElementById('f-limit').value = '0';
      applyRolePresets('kid');
    }

    function editProfile(pid) {
      const p = (DATA.profiles || []).find(x => x.id === pid);
      if (!p) return;
      document.getElementById('form-title').textContent = 'Upravit profil: ' + p.name;
      document.getElementById('f-id').value = p.id;
      document.getElementById('f-name').value = p.name;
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
    }

    async function saveProfile() {
      const id = document.getElementById('f-id').value;
      const col = COLORS[Math.floor(Math.random() * COLORS.length)];
      const payload = {
        id,
        name: document.getElementById('f-name').value,
        role: document.getElementById('f-role').value,
        max_rating: Number(document.getElementById('f-rating').value),
        daily_limit_min: Number(document.getElementById('f-limit').value || 0),
        bedtime_start: document.getElementById('f-bstart').value.trim(),
        bedtime_end: document.getElementById('f-bend').value.trim(),
        kids_mode: document.getElementById('f-kids').checked,
        can_upload_media: document.getElementById('f-up').checked,
        can_access_vfs: document.getElementById('f-vfs').checked,
        can_access_pc: document.getElementById('f-pc').checked,
        can_manage_family: document.getElementById('f-fam').checked,
        avatar_c1: col[0], avatar_c2: col[1]
      };
      const pinVal = document.getElementById('f-pin').value;
      if (pinVal.trim() || !id) payload.pin = pinVal.trim();

      const r = await fetch('/api/family/profiles/save', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload) });
      if (!r.ok) { alert((await r.json()).detail); return; }
      newProfileForm();
      load();
    }

    async function delProfile(pid) {
      if (!confirm('Smazat tento rodinný profil?')) return;
      const r = await fetch('/api/family/profiles/' + encodeURIComponent(pid), { method:'DELETE' });
      if (!r.ok) alert((await r.json()).detail);
      load();
    }

    async function saveLicense() {
      await fetch('/api/family/license', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({ plan_id:document.getElementById('lic-plan').value, license_key:document.getElementById('lic-key').value })
      });
      alert('Licence uložena');
      load();
    }

    load();
  </script>
</body>
</html>
"""
