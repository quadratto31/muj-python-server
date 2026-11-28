import os
import io
import json
import uuid
import time
import hmac
import html
import base64
import hashlib
import mimetypes
import urllib.request
import urllib.parse
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List

from fastapi import FastAPI, Request, Response, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, StreamingResponse

try:
    from huggingface_hub import HfApi, hf_hub_download
    HF_AVAILABLE = True
except Exception:
    HfApi = None
    hf_hub_download = None
    HF_AVAILABLE = False

try:
    from supabase import create_client
    SUPABASE_AVAILABLE = True
except Exception:
    create_client = None
    SUPABASE_AVAILABLE = False

# ==============================================================================
# 1. KONFIGURACE PROSTŘEDÍ & STRIKTNÍ IZOLACE UZLŮ (NODE_ID)
# ==============================================================================
APP_VERSION = "27.0.0-APEX-ENTERPRISE"
NODE_ID = os.getenv("NODE_ID", "master").strip().lower() or "master"
IS_MASTER_NODE = (NODE_ID == "master")

DEFAULT_INSTANCE_NAME = os.getenv(
    "INSTANCE_NAME",
    "VaultGrid Cloud" if IS_MASTER_NODE else f"VaultGrid ({NODE_ID})",
).strip()
DEFAULT_EDITION_TAG = os.getenv(
    "EDITION_TAG",
    "APEX Enterprise OS" if IS_MASTER_NODE else "by VaultGrid",
).strip()
PUBLIC_URL = os.getenv("RENDER_EXTERNAL_URL", os.getenv("NODE_URL", "")).strip().rstrip("/")
FLEET_MASTER_URL = os.getenv("FLEET_MASTER_URL", "").strip().rstrip("/")
FLEET_SYNC_TOKEN = os.getenv("FLEET_SYNC_TOKEN", "vaultgrid-apex-sync-secret").strip()

# Nouzový a hlavní SuperAdmin účet pro Master uzel
MASTER_ADMIN_USER = os.getenv("ADMIN_USER", "admin").strip()
MASTER_ADMIN_PASS = os.getenv("ADMIN_PASS", "admin123").strip()

# Hugging Face Storage Pool & OTA Prefix
HF_TOKEN = os.getenv("HF_TOKEN", "").strip()
HF_REPO_ID = os.getenv("HF_REPO_ID", "31quadratto/nxt-link-storage").strip()
HF_REPO_TYPE = os.getenv("HF_REPO_TYPE", "dataset").strip()
HF_OTA_PREFIX = os.getenv("HF_OTA_PREFIX", "system_ota").strip().strip("/")
HF_STORAGE_POOL = [
    r.strip() for r in os.getenv("HF_STORAGE_POOL", HF_REPO_ID).split(",") if r.strip()
] or [HF_REPO_ID]

# Supabase Primární Databáze (Uživatelé, VFS, Sdílení, Fleet Control)
SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip()
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "").strip()

supabase = None
if SUPABASE_AVAILABLE and SUPABASE_URL and SUPABASE_KEY:
    try:
        supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
    except Exception:
        supabase = None

hf_api = None
if HF_AVAILABLE and HF_TOKEN:
    try:
        hf_api = HfApi(token=HF_TOKEN)
    except Exception:
        hf_api = None

# ==============================================================================
# 2. TARIFY, KVÓTY A PŘEKLADY (CZ / EN / DE / SK)
# ==============================================================================
PLANS: Dict[str, Dict[str, Any]] = {
    "free": {
        "id": "free",
        "name": "Starter Free",
        "quota_mb": 2048,
        "max_users": 10,
        "price_label": "0 Kč / měs.",
        "modules": ["pocket", "code_studio", "live_html", "share_links"],
    },
    "pro": {
        "id": "pro",
        "name": "Pro Workstation",
        "quota_mb": 51200,
        "max_users": 50,
        "price_label": "199 Kč / měs.",
        "modules": ["pocket", "code_studio", "live_html", "share_links", "vault_pin", "webdav", "versioning"],
    },
    "business": {
        "id": "business",
        "name": "Business Cloud",
        "quota_mb": 204800,
        "max_users": 250,
        "price_label": "599 Kč / měs.",
        "modules": ["pocket", "code_studio", "live_html", "share_links", "vault_pin", "webdav", "versioning", "acl_rbac", "root_cli"],
    },
    "nxt_school": {
        "id": "nxt_school",
        "name": "NXT School Edition",
        "quota_mb": 512000,
        "max_users": 2000,
        "price_label": "Školní licence",
        "modules": ["pocket", "code_studio", "live_html", "share_links", "vault_pin", "webdav", "versioning", "acl_rbac", "nxt_school"],
    },
    "enterprise": {
        "id": "enterprise",
        "name": "Enterprise APEX",
        "quota_mb": 2097152,
        "max_users": 999999,
        "price_label": "Individuální",
        "modules": ["pocket", "code_studio", "live_html", "share_links", "vault_pin", "webdav", "versioning", "acl_rbac", "root_cli", "nxt_school", "fleet_control"],
    },
}

I18N: Dict[str, Dict[str, str]] = {
    "cs": {
        "lang_name": "Čeština",
        "welcome_title": "Vítejte ve VaultGrid OS",
        "welcome_sub": "Nakonfigurujte svou cloudovou pracovní stanici a úložiště.",
        "next": "Pokračovat",
        "back": "Zpět",
        "finish_btn": "Spustit VaultGrid OS",
        "nav_pocket": "VaultGrid Pocket",
        "nav_studio": "Code & Live Web",
        "nav_terminal": "Root Konzole",
        "nav_users": "Uživatelé (Supabase)",
        "nav_plans": "Tarif a kvóty",
        "nav_fleet": "UniFi Fleet Control",
        "nav_settings": "Nastavení & OTA",
        "storage_used": "Využitá kapacita",
        "logout": "Odhlásit se",
    },
    "en": {
        "lang_name": "English",
        "welcome_title": "Welcome to VaultGrid OS",
        "welcome_sub": "Configure your cloud workstation and storage node.",
        "next": "Continue",
        "back": "Back",
        "finish_btn": "Launch VaultGrid OS",
        "nav_pocket": "VaultGrid Pocket",
        "nav_studio": "Code & Live Web",
        "nav_terminal": "Root Console",
        "nav_users": "Users (Supabase)",
        "nav_plans": "Plan & Quotas",
        "nav_fleet": "UniFi Fleet Control",
        "nav_settings": "Settings & OTA",
        "storage_used": "Storage Used",
        "logout": "Sign Out",
    },
    "de": {
        "lang_name": "Deutsch",
        "welcome_title": "Willkommen bei VaultGrid OS",
        "welcome_sub": "Konfigurieren Sie Ihre Cloud-Workstation.",
        "next": "Weiter",
        "back": "Zurück",
        "finish_btn": "VaultGrid OS starten",
        "nav_pocket": "VaultGrid Pocket",
        "nav_studio": "Code & Live Web",
        "nav_terminal": "Root-Konsole",
        "nav_users": "Benutzer (Supabase)",
        "nav_plans": "Tarif & Kontingent",
        "nav_fleet": "UniFi Fleet Control",
        "nav_settings": "Einstellungen & OTA",
        "storage_used": "Belegter Speicher",
        "logout": "Abmelden",
    },
    "sk": {
        "lang_name": "Slovenčina",
        "welcome_title": "Vitajte vo VaultGrid OS",
        "welcome_sub": "Nakonfigurujte svoju cloudovú pracovnú stanicu.",
        "next": "Pokračovať",
        "back": "Späť",
        "finish_btn": "Spustiť VaultGrid OS",
        "nav_pocket": "VaultGrid Pocket",
        "nav_studio": "Code & Live Web",
        "nav_terminal": "Root Konzola",
        "nav_users": "Používatelia (Supabase)",
        "nav_plans": "Tarifa a kvóty",
        "nav_fleet": "UniFi Fleet Control",
        "nav_settings": "Nastavenia & OTA",
        "storage_used": "Využitá kapacita",
        "logout": "Odhlásiť sa",
    },
}

# ==============================================================================
# 3. SUPABASE DATABÁZOVÁ VRSTVA + HUGGING FACE / LOKÁLNÍ CACHE
# ==============================================================================
LOCAL_STATE_FILE = f"/tmp/vaultgrid_apex_{NODE_ID}.json"
LOCAL_BLOB_DIR = f"/tmp/vaultgrid_blobs_{NODE_ID}"
os.makedirs(LOCAL_BLOB_DIR, exist_ok=True)


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_plain(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def sha256_salted(raw: str) -> str:
    return hashlib.sha256(f"vg_salt_{NODE_ID}:{raw}".encode("utf-8")).hexdigest()


def check_password_match(raw: str, stored: str) -> bool:
    if not stored:
        return False
    s = str(stored).strip()
    return (
        hmac.compare_digest(s, raw)
        or hmac.compare_digest(s, sha256_plain(raw))
        or hmac.compare_digest(s, sha256_salted(raw))
    )


def sign_session(username: str, role: str) -> str:
    payload = f"{NODE_ID}|{username}|{role}|{int(time.time())}"
    sig = hmac.new(FLEET_SYNC_TOKEN.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()[:28]
    return f"{payload}|{sig}"


def verify_session(token: Optional[str]) -> Optional[Dict[str, str]]:
    if not token:
        return None
    parts = token.split("|")
    if len(parts) != 5:
        return None
    n_id, user, role, ts, sig = parts
    if n_id != NODE_ID:
        return None
    expected = hmac.new(
        FLEET_SYNC_TOKEN.encode("utf-8"),
        f"{n_id}|{user}|{role}|{ts}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()[:28]
    if not hmac.compare_digest(sig, expected):
        return None
    return {"node_id": n_id, "username": user, "role": role}


# --- SUPABASE USER REPOSITORY (PRIMÁRNÍ ZDROJ UŽIVATELŮ) ---
def sb_list_users() -> List[Dict[str, Any]]:
    users: List[Dict[str, Any]] = []
    if supabase:
        for table_name in ("users", "profiles", "accounts"):
            try:
                res = supabase.table(table_name).select("*").limit(2000).execute()
                rows = res.data or []
                for r in rows:
                    row_node = str(r.get("node_id") or "").strip().lower()
                    # Na hlavním serveru vidíš všechny nebo master uživatele; na klientském uzlu jen své nebo globální
                    if not IS_MASTER_NODE and row_node and row_node not in (NODE_ID, "global", "all"):
                        continue
                    uname = str(r.get("username") or r.get("email") or r.get("login") or "").strip()
                    if not uname:
                        continue
                    users.append({
                        "id": str(r.get("id") or uuid.uuid4().hex[:8]),
                        "username": uname,
                        "display_name": str(r.get("display_name") or r.get("full_name") or r.get("name") or uname),
                        "email": str(r.get("email") or f"{uname}@{NODE_ID}.vaultgrid"),
                        "password_hash": str(r.get("password_hash") or r.get("password") or r.get("pass") or ""),
                        "role": str(r.get("role") or ("superadmin" if uname == MASTER_ADMIN_USER else "member")),
                        "pin": str(r.get("pin") or r.get("vault_pin") or "1234"),
                        "language": str(r.get("language") or "cs"),
                        "theme": str(r.get("theme") or "dark"),
                        "node_id": row_node or NODE_ID,
                        "source": f"supabase:{table_name}",
                        "created_at": str(r.get("created_at") or now_iso()),
                    })
                if rows:
                    break
            except Exception:
                continue

    # Sloučení s lokálními účty z OOBE průvodce, pokud Supabase neobsahuje daného uživatele
    for lu in STATE.get("local_users", []):
        if not any(u["username"].lower() == lu["username"].lower() for u in users):
            users.append({**lu, "source": "node_local"})

    # Pojistka: Master SuperAdmin je na hlavním serveru vždy dostupný
    if IS_MASTER_NODE and not any(u["username"] == MASTER_ADMIN_USER for u in users):
        users.insert(0, {
            "id": "u_master_root",
            "username": MASTER_ADMIN_USER,
            "display_name": "SuperAdmin Root",
            "email": "root@vaultgrid.cloud",
            "password_hash": sha256_plain(MASTER_ADMIN_PASS),
            "role": "superadmin",
            "pin": "1234",
            "language": "cs",
            "theme": "dark",
            "node_id": "master",
            "source": "master_env",
            "created_at": now_iso(),
        })
    return users


def sb_authenticate(username_or_email: str, password: str) -> Optional[Dict[str, Any]]:
    ident = username_or_email.strip().lower()
    if not ident:
        return None

    # 1. Okamžitá pojistka pro Master Admin účet na hlavním serveru
    if IS_MASTER_NODE and ident == MASTER_ADMIN_USER.lower() and password == MASTER_ADMIN_PASS:
        all_u = sb_list_users()
        found = next((u for u in all_u if u["username"].lower() == ident), None)
        if found:
            return found

    # 2. Přímý dotaz do Supabase tabulky users / profiles
    if supabase:
        for table_name in ("users", "profiles", "accounts"):
            try:
                res = supabase.table(table_name).select("*").limit(2000).execute()
                for r in (res.data or []):
                    row_node = str(r.get("node_id") or "").strip().lower()
                    if not IS_MASTER_NODE and row_node and row_node not in (NODE_ID, "global", "all"):
                        continue
                    uname = str(r.get("username") or "").strip().lower()
                    email = str(r.get("email") or "").strip().lower()
                    if ident in (uname, email):
                        stored_pw = str(r.get("password_hash") or r.get("password") or r.get("pass") or "")
                        if check_password_match(password, stored_pw):
                            return {
                                "id": str(r.get("id") or uuid.uuid4().hex[:8]),
                                "username": str(r.get("username") or r.get("email") or ident),
                                "display_name": str(r.get("display_name") or r.get("full_name") or r.get("name") or ident),
                                "email": str(r.get("email") or ""),
                                "role": str(r.get("role") or "member"),
                                "pin": str(r.get("pin") or r.get("vault_pin") or "1234"),
                                "language": str(r.get("language") or STATE["config"].get("language", "cs")),
                                "theme": str(r.get("theme") or STATE["config"].get("theme", "dark")),
                                "source": f"supabase:{table_name}",
                            }
            except Exception:
                continue

    # 3. Kontrola v lokální cache uzlu
    for lu in STATE.get("local_users", []):
        if ident in (lu["username"].lower(), lu.get("email", "").lower()):
            if check_password_match(password, lu.get("password_hash", "")):
                return lu

    return None


def sb_create_user(username: str, display_name: str, password: str, role: str = "member", email: str = "", pin: str = "1234") -> Dict[str, Any]:
    pw_hash = sha256_plain(password)
    clean_email = email.strip() or f"{username}@{NODE_ID}.vaultgrid"
    record = {
        "username": username,
        "display_name": display_name,
        "email": clean_email,
        "password_hash": pw_hash,
        "role": role,
        "pin": pin,
        "node_id": NODE_ID,
        "created_at": now_iso(),
    }
    inserted_to_sb = False
    if supabase:
        # Zkusí zápis s node_id, a pokud tabulka sloupec node_id nemá, zapíše bez něj
        for payload_try in (
            record,
            {k: v for k, v in record.items() if k != "node_id"},
            {"username": username, "email": clean_email, "password": pw_hash, "role": role},
        ):
            try:
                supabase.table("users").insert(payload_try).execute()
                inserted_to_sb = True
                break
            except Exception:
                continue

    user_obj = {
        "id": f"u_{uuid.uuid4().hex[:8]}",
        **record,
        "language": STATE["config"].get("language", "cs"),
        "theme": STATE["config"].get("theme", "dark"),
        "source": "supabase:users" if inserted_to_sb else "node_local",
    }
    STATE.setdefault("local_users", [])
    STATE["local_users"] = [u for u in STATE["local_users"] if u["username"].lower() != username.lower()]
    STATE["local_users"].append(user_obj)
    save_state(STATE, sync_hf=True)
    return user_obj


# --- STAV SYSTÉMU & VFS METADATA ---
def default_state() -> Dict[str, Any]:
    default_plan = "enterprise" if IS_MASTER_NODE else "free"
    sample_files = [
        {
            "id": "fld_work",
            "name": "Firemní & Školní dokumenty",
            "type": "folder",
            "parent_id": None,
            "locked": False,
            "acl": "team",
            "share_token": "",
            "size_bytes": 0,
            "versions": [],
            "created_at": now_iso(),
            "updated_at": now_iso(),
        },
        {
            "id": "fld_vault",
            "name": "Šifrovaný Trezor (PIN)",
            "type": "folder",
            "parent_id": None,
            "locked": True,
            "acl": "private",
            "share_token": "",
            "size_bytes": 0,
            "versions": [],
            "created_at": now_iso(),
            "updated_at": now_iso(),
        },
        {
            "id": "file_index_html",
            "name": "index.html",
            "type": "file",
            "mime": "text/html",
            "parent_id": None,
            "slug": f"{NODE_ID}-portal",
            "acl": "public",
            "share_token": uuid.uuid4().hex[:10],
            "size_bytes": 540,
            "hf_repo": HF_STORAGE_POOL[0],
            "hf_path": "",
            "versions": [],
            "inline_content": f"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <title>{html.escape(DEFAULT_INSTANCE_NAME)} — Live Web</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", sans-serif; background: #050811; color: #f8fafc; display: grid; place-items: center; min-height: 100vh; margin: 0; }}
    .glass {{ background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.14); backdrop-filter: blur(28px); padding: 40px; border-radius: 26px; max-width: 560px; text-align: center; box-shadow: 0 24px 60px rgba(0,0,0,0.5); }}
    h1 {{ margin: 0 0 10px; font-size: 28px; background: linear-gradient(135deg, #38bdf8, #818cf8); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }}
  </style>
</head>
<body>
  <div class="glass">
    <h1>{html.escape(DEFAULT_INSTANCE_NAME)}</h1>
    <p>Produkční cloudová instance VaultGrid OS • Uzel <code>{html.escape(NODE_ID)}</code></p>
  </div>
</body>
</html>""",
            "created_at": now_iso(),
            "updated_at": now_iso(),
        },
    ]

    fleet_nodes = {}
    if IS_MASTER_NODE:
        fleet_nodes["master"] = {
            "node_id": "master",
            "instance_name": DEFAULT_INSTANCE_NAME,
            "edition": DEFAULT_EDITION_TAG,
            "base_url": PUBLIC_URL or "https://vault-grid.onrender.com",
            "plan": "enterprise",
            "quota_mb": PLANS["enterprise"]["quota_mb"],
            "modules": PLANS["enterprise"]["modules"],
            "status": "online",
            "version": APP_VERSION,
            "ota_version": "27.0.0-apex",
            "storage_used_mb": 0.1,
            "users_count": 1,
            "files_count": len(sample_files),
            "force_reset": False,
            "force_ota_sync": False,
            "last_seen": now_iso(),
        }

    return {
        "config": {
            "node_id": NODE_ID,
            "is_master": IS_MASTER_NODE,
            "setup_completed": True if IS_MASTER_NODE else False,
            "instance_name": DEFAULT_INSTANCE_NAME,
            "edition_tag": DEFAULT_EDITION_TAG,
            "language": "cs",
            "theme": "dark",
            "plan": default_plan,
            "quota_mb": PLANS[default_plan]["quota_mb"],
            "modules": PLANS[default_plan]["modules"],
            "fleet_master_url": FLEET_MASTER_URL,
            "ota_version": "27.0.0-apex",
            "ota_notes": "VaultGrid OS v27.0 APEX Enterprise • Supabase + VFS + WebDAV + UniFi Fleet",
            "created_at": now_iso(),
        },
        "local_users": [],
        "files": sample_files,
        "fleet_nodes": fleet_nodes,
        "fleet_orders": [],
        "fleet_errors": [],
        "ota_manifest": {
            "latest_version": "27.0.0-apex",
            "channel": "stable",
            "released_at": now_iso(),
            "changelog": "Produkční jádro VaultGrid OS v27.0 APEX",
        },
    }


def _hf_state_path() -> str:
    return f"tenants/{NODE_ID}/system_state.json"


def load_state() -> Dict[str, Any]:
    if os.path.exists(LOCAL_STATE_FILE):
        try:
            with open(LOCAL_STATE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict) and "config" in data:
                    data["config"]["node_id"] = NODE_ID
                    data["config"]["is_master"] = IS_MASTER_NODE
                    return data
        except Exception:
            pass

    if hf_api and hf_hub_download:
        try:
            dl = hf_hub_download(
                repo_id=HF_STORAGE_POOL[0],
                filename=_hf_state_path(),
                repo_type=HF_REPO_TYPE,
                token=HF_TOKEN,
            )
            with open(dl, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict) and "config" in data:
                    data["config"]["node_id"] = NODE_ID
                    data["config"]["is_master"] = IS_MASTER_NODE
                    with open(LOCAL_STATE_FILE, "w", encoding="utf-8") as lf:
                        json.dump(data, lf, ensure_ascii=False, indent=2)
                    return data
        except Exception:
            pass

    st = default_state()
    save_state(st, sync_hf=True)
    return st


def save_state(state: Dict[str, Any], sync_hf: bool = True) -> None:
    state["config"]["node_id"] = NODE_ID
    state["config"]["is_master"] = IS_MASTER_NODE
    try:
        with open(LOCAL_STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

    if sync_hf and hf_api:
        try:
            hf_api.upload_file(
                path_or_fileobj=LOCAL_STATE_FILE,
                path_in_repo=_hf_state_path(),
                repo_id=HF_STORAGE_POOL[0],
                repo_type=HF_REPO_TYPE,
                commit_message=f"Sync VFS state ({NODE_ID})",
            )
        except Exception:
            pass


STATE: Dict[str, Any] = load_state()


def get_storage_used_bytes() -> int:
    return sum(int(f.get("size_bytes", 0)) for f in STATE.get("files", []) if f.get("type") == "file")


def _post_json_quiet(url: str, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "X-Fleet-Token": FLEET_SYNC_TOKEN},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def report_error_to_fleet(path: str, message: str) -> None:
    entry = {
        "id": uuid.uuid4().hex[:8],
        "node_id": NODE_ID,
        "path": path,
        "message": message[:400],
        "created_at": now_iso(),
    }
    if supabase:
        try:
            supabase.table("fleet_errors").insert(entry).execute()
        except Exception:
            pass
    if IS_MASTER_NODE:
        STATE.setdefault("fleet_errors", []).insert(0, entry)
        STATE["fleet_errors"] = STATE["fleet_errors"][:100]
        save_state(STATE, sync_hf=False)
    else:
        master_url = (STATE["config"].get("fleet_master_url") or FLEET_MASTER_URL).strip().rstrip("/")
        if master_url:
            _post_json_quiet(f"{master_url}/api/fleet/error", entry)


def sync_with_fleet_master() -> None:
    users_count = len(sb_list_users())
    used_mb = round(get_storage_used_bytes() / (1024 * 1024), 2)
    telemetry = {
        "node_id": NODE_ID,
        "instance_name": STATE["config"].get("instance_name", DEFAULT_INSTANCE_NAME),
        "edition": STATE["config"].get("edition_tag", DEFAULT_EDITION_TAG),
        "base_url": PUBLIC_URL,
        "plan": STATE["config"].get("plan", "free"),
        "quota_mb": STATE["config"].get("quota_mb", 2048),
        "modules": STATE["config"].get("modules", []),
        "status": "online" if STATE["config"].get("setup_completed") else "setup_pending",
        "version": APP_VERSION,
        "ota_version": STATE["config"].get("ota_version", "27.0.0-apex"),
        "storage_used_mb": used_mb,
        "users_count": users_count,
        "files_count": len(STATE.get("files", [])),
        "last_seen": now_iso(),
    }
    if supabase:
        try:
            supabase.table("fleet_nodes").upsert(telemetry, on_conflict="node_id").execute()
        except Exception:
            pass

    if IS_MASTER_NODE:
        STATE.setdefault("fleet_nodes", {})["master"] = telemetry
        if supabase:
            try:
                res = supabase.table("fleet_nodes").select("*").execute()
                for row in (res.data or []):
                    nid = row.get("node_id")
                    if nid:
                        STATE["fleet_nodes"][nid] = row
            except Exception:
                pass
        return

    master_url = (STATE["config"].get("fleet_master_url") or FLEET_MASTER_URL).strip().rstrip("/")
    if not master_url:
        return

    res = _post_json_quiet(f"{master_url}/api/fleet/heartbeat", telemetry)
    if res and isinstance(res.get("directive"), dict):
        d = res["directive"]
        changed = False
        if d.get("plan") and d["plan"] in PLANS and d["plan"] != STATE["config"].get("plan"):
            STATE["config"]["plan"] = d["plan"]
            STATE["config"]["quota_mb"] = d.get("quota_mb", PLANS[d["plan"]]["quota_mb"])
            STATE["config"]["modules"] = d.get("modules", PLANS[d["plan"]]["modules"])
            changed = True
        if d.get("force_reset"):
            STATE["config"]["setup_completed"] = False
            changed = True
        if d.get("force_ota_sync"):
            STATE["config"]["ota_version"] = d.get("ota_version", STATE["config"]["ota_version"])
            changed = True
        if changed:
            save_state(STATE, sync_hf=True)


# ==============================================================================
# 4. FASTAPI & AUTH MIDDLEWARE
# ==============================================================================
app = FastAPI(title="VaultGrid OS v27.0 APEX ENTERPRISE", version=APP_VERSION)


@app.on_event("startup")
def on_startup():
    sync_with_fleet_master()


def current_user(request: Request) -> Optional[Dict[str, Any]]:
    sess = verify_session(request.cookies.get("vg_session"))
    if not sess:
        return None
    uname = sess["username"].lower()
    for u in sb_list_users():
        if u["username"].lower() == uname:
            return u
    return None


def require_user(request: Request) -> Dict[str, Any]:
    u = current_user(request)
    if not u:
        raise HTTPException(status_code=401, detail="Nepřihlášený uživatel")
    return u


# ==============================================================================
# 5. ENTERPRISE LIQUID GLASS CSS (APPLE MACOS SEQUOIA / UNIFI OS ESTETIKA)
# ==============================================================================
ENTERPRISE_LIQUID_CSS = """
:root {
  --bg-canvas: #050811;
  --bg-elevated: #0b1120;
  --glass-surface: rgba(15, 23, 42, 0.58);
  --glass-panel: rgba(17, 25, 44, 0.72);
  --glass-hover: rgba(255, 255, 255, 0.065);
  --glass-active: rgba(56, 189, 248, 0.14);
  --border-subtle: rgba(255, 255, 255, 0.09);
  --border-specular: rgba(255, 255, 255, 0.22);
  --border-focus: rgba(56, 189, 248, 0.55);
  --text-primary: #f8fafc;
  --text-secondary: #94a3b8;
  --text-tertiary: #64748b;
  --accent: #38bdf8;
  --accent-indigo: #818cf8;
  --status-ok: #10b981;
  --status-warn: #f59e0b;
  --status-err: #ef4444;
  --radius-xl: 22px;
  --radius-lg: 16px;
  --radius-md: 12px;
}
[data-theme="light"] {
  --bg-canvas: #e2e8f0;
  --bg-elevated: #f1f5f9;
  --glass-surface: rgba(255, 255, 255, 0.66);
  --glass-panel: rgba(255, 255, 255, 0.82);
  --glass-hover: rgba(15, 23, 42, 0.05);
  --glass-active: rgba(2, 132, 199, 0.12);
  --border-subtle: rgba(15, 23, 42, 0.09);
  --border-specular: rgba(255, 255, 255, 0.9);
  --border-focus: rgba(2, 132, 199, 0.5);
  --text-primary: #0f172a;
  --text-secondary: #475569;
  --text-tertiary: #64748b;
  --accent: #0284c7;
  --accent-indigo: #4f46e5;
}
* { box-sizing: border-box; -webkit-font-smoothing: antialiased; }
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Inter", "Segoe UI", sans-serif;
  color: var(--text-primary);
  background:
    radial-gradient(ellipse 80% 50% at 12% 10%, rgba(56, 189, 248, 0.16), transparent),
    radial-gradient(ellipse 70% 60% at 88% 85%, rgba(99, 102, 241, 0.16), transparent),
    linear-gradient(160deg, var(--bg-canvas) 0%, var(--bg-elevated) 100%);
  min-height: 100vh;
}
.liquid-card {
  background: var(--glass-panel);
  backdrop-filter: blur(32px) saturate(190%);
  -webkit-backdrop-filter: blur(32px) saturate(190%);
  border: 1px solid var(--border-subtle);
  box-shadow: 0 24px 64px rgba(0, 0, 0, 0.42), inset 0 1px 0 var(--border-specular);
  border-radius: var(--radius-xl);
}
.btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 8px;
  padding: 9px 15px; border-radius: var(--radius-md);
  border: 1px solid var(--border-subtle);
  background: var(--glass-hover); color: var(--text-primary);
  font-size: 13px; font-weight: 500; cursor: pointer; text-decoration: none;
  transition: all 0.16s cubic-bezier(0.2, 0.8, 0.2, 1);
}
.btn:hover { border-color: var(--border-focus); background: rgba(255, 255, 255, 0.11); transform: translateY(-1px); }
.btn-primary {
  background: linear-gradient(135deg, var(--accent), var(--accent-indigo));
  border: none; color: #fff; font-weight: 600;
  box-shadow: 0 8px 24px rgba(56, 189, 248, 0.28), inset 0 1px 0 rgba(255,255,255,0.3);
}
.btn-primary:hover { filter: brightness(1.07); }
.btn-danger { background: rgba(239, 68, 68, 0.14); border-color: rgba(239, 68, 68, 0.35); color: #fca5a5; }
.input, select, textarea {
  width: 100%; padding: 10px 13px; border-radius: var(--radius-md);
  border: 1px solid var(--border-subtle); background: rgba(0, 0, 0, 0.26);
  color: var(--text-primary); font-size: 13.5px; outline: none; transition: border-color 0.18s;
}
[data-theme="light"] .input, [data-theme="light"] select, [data-theme="light"] textarea {
  background: rgba(255, 255, 255, 0.85);
}
.input:focus, select:focus, textarea:focus { border-color: var(--accent); }
.pill {
  display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px;
  border-radius: 999px; font-size: 11px; font-weight: 600; letter-spacing: 0.03em;
  border: 1px solid var(--border-subtle); background: rgba(255, 255, 255, 0.05);
}
.pill-ok { color: #34d399; border-color: rgba(16, 185, 129, 0.35); background: rgba(16, 185, 129, 0.1); }
.pill-accent { color: var(--accent); border-color: var(--border-focus); background: rgba(56, 189, 248, 0.1); }
.pill-warn { color: #fbbf24; border-color: rgba(245, 158, 11, 0.35); background: rgba(245, 158, 11, 0.1); }
.mono { font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }
"""

# ==============================================================================
# 6. OOBE FIRST-BOOT WIZARD (/setup)
# ==============================================================================
SETUP_WIZARD_HTML = """<!DOCTYPE html>
<html lang="cs" data-theme="dark">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>VaultGrid OS — System Setup</title>
  <style>__CSS__
    body { display: flex; align-items: center; justify-content: center; padding: 24px; }
    .wizard { width: 100%; max-width: 760px; padding: 38px; }
    .progress { display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px; margin-bottom: 28px; }
    .bar { height: 5px; border-radius: 99px; background: rgba(255,255,255,0.1); transition: 0.3s; }
    .bar.on { background: linear-gradient(90deg, var(--accent), var(--accent-indigo)); box-shadow: 0 0 12px var(--accent); }
    .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin: 16px 0; }
    .sel-card {
      padding: 16px; border-radius: var(--radius-lg); border: 1px solid var(--border-subtle);
      background: rgba(255,255,255,0.03); cursor: pointer; transition: 0.18s;
    }
    .sel-card.active { border-color: var(--accent); background: var(--glass-active); }
    .step { display: none; }
    .step.active { display: block; animation: rise 0.25s ease; }
    @keyframes rise { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: translateY(0); } }
    .field { margin-bottom: 14px; }
    .field label { display: block; font-size: 12px; color: var(--text-secondary); margin-bottom: 6px; font-weight: 500; }
  </style>
</head>
<body>
  <div class="liquid-card wizard">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:18px;">
      <span class="pill pill-accent">VaultGrid OS • Initial Provisioning</span>
      <span class="pill mono">NODE: __NODE_ID__</span>
    </div>
    <div class="progress">
      <div class="bar on" id="b1"></div><div class="bar" id="b2"></div><div class="bar" id="b3"></div><div class="bar" id="b4"></div><div class="bar" id="b5"></div>
    </div>

    <div class="step active" id="s1">
      <h1 id="w-title" style="margin:0 0 6px; font-size:26px; font-weight:700;">Vítejte ve VaultGrid OS</h1>
      <p id="w-sub" style="margin:0 0 18px; color:var(--text-secondary); font-size:14px;">Zvolte výchozí jazyk systému a pracovní stanice.</p>
      <div class="grid-2">
        <div class="sel-card active" data-lang="cs" onclick="pickLang('cs')"><strong>Čeština</strong><div style="font-size:12px; color:var(--text-secondary);">Česká republika (CS)</div></div>
        <div class="sel-card" data-lang="en" onclick="pickLang('en')"><strong>English</strong><div style="font-size:12px; color:var(--text-secondary);">International (EN)</div></div>
        <div class="sel-card" data-lang="de" onclick="pickLang('de')"><strong>Deutsch</strong><div style="font-size:12px; color:var(--text-secondary);">Deutschland / AT (DE)</div></div>
        <div class="sel-card" data-lang="sk" onclick="pickLang('sk')"><strong>Slovenčina</strong><div style="font-size:12px; color:var(--text-secondary);">Slovenská republika (SK)</div></div>
      </div>
    </div>

    <div class="step" id="s2">
      <h2 style="margin:0 0 6px;">Identita cloudové instance</h2>
      <p style="margin:0 0 18px; color:var(--text-secondary); font-size:14px;">Název organizace, školy nebo pracovního prostoru.</p>
      <div class="field"><label>Název instance</label><input class="input" id="c-name" value="__DEFAULT_NAME__"></div>
      <div class="field"><label>Podtitul / Edice</label><input class="input" id="c-ed" value="__DEFAULT_EDITION__"></div>
      <div class="field"><label>Vzhled prostředí</label>
        <select id="c-theme" onchange="document.documentElement.setAttribute('data-theme', this.value)">
          <option value="dark">Liquid Dark (macOS Obsidian)</option>
          <option value="light">Frosted Light (Alabaster Glass)</option>
        </select>
      </div>
    </div>

    <div class="step" id="s3">
      <h2 style="margin:0 0 6px;">Tarif a propojení s UniFi Fleet Control</h2>
      <p style="margin:0 0 16px; color:var(--text-secondary); font-size:14px;">Vyberte kapacitní plán a volitelně propojte uzel s centrálním serverem.</p>
      <div class="grid-2">
        <div class="sel-card active" data-plan="free" onclick="pickPlan('free')"><strong>Starter Free</strong><div style="font-size:12px; color:var(--accent);">2 GB • 10 uživatelů</div></div>
        <div class="sel-card" data-plan="pro" onclick="pickPlan('pro')"><strong>Pro Workstation</strong><div style="font-size:12px; color:var(--accent);">50 GB • WebDAV + PIN Vault</div></div>
        <div class="sel-card" data-plan="nxt_school" onclick="pickPlan('nxt_school')"><strong>NXT School Edition</strong><div style="font-size:12px; color:var(--accent);">500 GB • Školní licence</div></div>
        <div class="sel-card" data-plan="enterprise" onclick="pickPlan('enterprise')"><strong>Enterprise APEX</strong><div style="font-size:12px; color:var(--accent);">2 TB • Plná výbava</div></div>
      </div>
      <div class="field"><label>URL centrálního Fleet Control serveru</label><input class="input" id="c-master" value="__FLEET_MASTER__" placeholder="https://vault-grid.onrender.com"></div>
    </div>

    <div class="step" id="s4">
      <h2 style="margin:0 0 6px;">Účet správce instance (uloží se do Supabase)</h2>
      <p style="margin:0 0 18px; color:var(--text-secondary); font-size:14px;">Vytvořte hlavní administrátorský účet pro tuto instanci.</p>
      <div class="grid-2">
        <div class="field"><label>Uživatelské jméno</label><input class="input" id="u-login" value="admin"></div>
        <div class="field"><label>Zobrazované jméno</label><input class="input" id="u-name" value="Administrátor"></div>
      </div>
      <div class="grid-2">
        <div class="field"><label>Heslo</label><input class="input" type="password" id="u-pass" value="admin123"></div>
        <div class="field"><label>4-místný PIN trezoru</label><input class="input" id="u-pin" maxlength="4" value="1234"></div>
      </div>
    </div>

    <div class="step" id="s5">
      <h2 style="margin:0 0 6px;">Připraveno k nasazení</h2>
      <p style="margin:0 0 16px; color:var(--text-secondary); font-size:14px;">Konfigurace bude uložena do databáze a instance se okamžitě spustí.</p>
      <div id="sum" style="padding:18px; border-radius:16px; background:rgba(255,255,255,0.04); border:1px solid var(--border-subtle); line-height:1.9; font-size:13.5px;"></div>
    </div>

    <div style="display:flex; justify-content:space-between; align-items:center; margin-top:26px; padding-top:18px; border-top:1px solid var(--border-subtle);">
      <button class="btn" id="btn-back" onclick="nav(-1)" style="visibility:hidden;">Zpět</button>
      <span style="font-size:12px; color:var(--text-tertiary);">Krok <span id="step-idx">1</span> / 5</span>
      <button class="btn btn-primary" id="btn-next" onclick="nav(1)">Pokračovat</button>
    </div>
  </div>
  <script>
    const DICT = __I18N_JSON__;
    let step = 1, lang = 'cs', plan = 'free';
    function pickLang(l) {
      lang = l;
      document.querySelectorAll('[data-lang]').forEach(e => e.classList.toggle('active', e.dataset.lang === l));
      const t = DICT[l] || DICT.cs;
      document.getElementById('w-title').textContent = t.welcome_title;
      document.getElementById('w-sub').textContent = t.welcome_sub;
      document.getElementById('btn-back').textContent = t.back;
      document.getElementById('btn-next').textContent = step === 5 ? t.finish_btn : t.next;
    }
    function pickPlan(p) {
      plan = p;
      document.querySelectorAll('[data-plan]').forEach(e => e.classList.toggle('active', e.dataset.plan === p));
    }
    function nav(d) {
      if (step === 5 && d === 1) { submitSetup(); return; }
      step = Math.max(1, Math.min(5, step + d));
      for (let i = 1; i <= 5; i++) {
        document.getElementById('s' + i).classList.toggle('active', i === step);
        document.getElementById('b' + i).classList.toggle('on', i <= step);
      }
      document.getElementById('step-idx').textContent = step;
      document.getElementById('btn-back').style.visibility = step > 1 ? 'visible' : 'hidden';
      const t = DICT[lang] || DICT.cs;
      document.getElementById('btn-next').textContent = step === 5 ? t.finish_btn : t.next;
      if (step === 5) {
        document.getElementById('sum').innerHTML = `
          <div><strong>NODE ID:</strong> <span class="mono">__NODE_ID__</span></div>
          <div><strong>Instance:</strong> ${document.getElementById('c-name').value}</div>
          <div><strong>Jazyk:</strong> ${(DICT[lang]||DICT.cs).lang_name}</div>
          <div><strong>Tarif:</strong> ${plan.toUpperCase()}</div>
          <div><strong>Správce:</strong> ${document.getElementById('u-login').value}</div>
        `;
      }
    }
    async function submitSetup() {
      const r = await fetch('/api/setup/complete', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({
          language: lang,
          instance_name: document.getElementById('c-name').value,
          edition_tag: document.getElementById('c-ed').value,
          theme: document.getElementById('c-theme').value,
          plan: plan,
          fleet_master_url: document.getElementById('c-master').value,
          admin_username: document.getElementById('u-login').value,
          admin_display: document.getElementById('u-name').value,
          admin_password: document.getElementById('u-pass').value,
          admin_pin: document.getElementById('u-pin').value
        })
      });
      if (r.ok) window.location.href = '/';
    }
  </script>
</body>
</html>
"""

# ==============================================================================
# 7. ENTERPRISE LOGIN SCREEN (LIQUID GLASS)
# ==============================================================================
LOGIN_HTML = """<!DOCTYPE html>
<html lang="cs" data-theme="__THEME__">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>__BRAND_MAIN__ — Sign In</title>
  <style>__CSS__
    body { display: flex; align-items: center; justify-content: center; padding: 20px; }
    .auth-box { width: 100%; max-width: 420px; padding: 36px; }
    .field { margin-bottom: 15px; }
    .field label { display: block; font-size: 12px; color: var(--text-secondary); margin-bottom: 6px; font-weight: 500; }
  </style>
</head>
<body>
  <div class="liquid-card auth-box">
    <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:24px;">
      <div>
        <div style="font-size:21px; font-weight:700; letter-spacing:-0.02em;">__BRAND_MAIN__</div>
        <div style="font-size:12px; color:var(--text-secondary); margin-top:2px;">__BRAND_SUB__ • <span class="mono">__NODE_ID__</span></div>
      </div>
      <span class="pill pill-ok">SUPABASE AUTH</span>
    </div>
    <div id="err" style="display:none; padding:10px 12px; border-radius:12px; background:rgba(239,68,68,0.14); border:1px solid rgba(239,68,68,0.35); color:#fca5a5; font-size:12.5px; margin-bottom:14px;"></div>
    <form onsubmit="login(event)">
      <div class="field">
        <label>Uživatelské jméno nebo e-mail (Supabase)</label>
        <input class="input" id="u" autocomplete="username" required placeholder="admin nebo uzivatel@domena.cz">
      </div>
      <div class="field">
        <label>Heslo</label>
        <input class="input" type="password" id="p" autocomplete="current-password" required placeholder="••••••••">
      </div>
      <button class="btn btn-primary" type="submit" style="width:100%; padding:12px; margin-top:6px;">Přihlásit se do systému</button>
    </form>
  </div>
  <script>
    async function login(e) {
      e.preventDefault();
      const r = await fetch('/api/auth/login', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ username: document.getElementById('u').value, password: document.getElementById('p').value })
      });
      if (r.ok) {
        window.location.href = '/';
      } else {
        const el = document.getElementById('err');
        el.style.display = 'block';
        el.textContent = 'Neplatné přihlašovací údaje v databázi Supabase.';
      }
    }
  </script>
</body>
</html>
"""

# ==============================================================================
# 8. HLAVNÍ DESKTOP WORKSPACE (MACOS LIQUID GLASS + UNIFI FLEET + VFS + CLI)
# ==============================================================================
WORKSTATION_HTML = """<!DOCTYPE html>
<html lang="cs" data-theme="__THEME__">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>__BRAND_MAIN__ — VaultGrid OS</title>
  <style>__CSS__
    .shell { display: grid; grid-template-columns: 268px 1fr; min-height: 100vh; gap: 16px; padding: 16px; }
    @media (max-width: 920px) { .shell { grid-template-columns: 1fr; } }
    .sidebar { display: flex; flex-direction: column; justify-content: space-between; padding: 20px; }
    .nav-btn {
      display: flex; align-items: center; gap: 11px; padding: 10px 13px; border-radius: 12px;
      color: var(--text-secondary); font-size: 13.5px; font-weight: 500; cursor: pointer;
      transition: all 0.15s; margin-bottom: 4px; border: 1px solid transparent;
    }
    .nav-btn:hover { background: var(--glass-hover); color: var(--text-primary); }
    .nav-btn.active { background: var(--glass-active); color: var(--text-primary); border-color: var(--border-focus); font-weight: 600; }
    .nav-btn svg { width: 17px; height: 17px; stroke: currentColor; fill: none; stroke-width: 1.9; flex-shrink: 0; }
    .content-col { display: flex; flex-direction: column; gap: 16px; min-width: 0; }
    .topbar { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 13px 20px; flex-wrap: wrap; }
    .workspace { padding: 24px; flex: 1; }
    .view { display: none; }
    .view.active { display: block; animation: fade 0.2s ease; }
    @keyframes fade { from { opacity: 0; } to { opacity: 1; } }
    .vfs-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 14px; margin-top: 16px; }
    .vfs-card {
      padding: 16px; border-radius: var(--radius-lg); border: 1px solid var(--border-subtle);
      background: rgba(255, 255, 255, 0.03); cursor: pointer; transition: all 0.16s;
    }
    .vfs-card:hover { transform: translateY(-2px); border-color: var(--border-focus); background: rgba(255, 255, 255, 0.065); }
    .drop-area {
      border: 1.5px dashed var(--border-subtle); border-radius: var(--radius-lg); padding: 14px;
      text-align: center; color: var(--text-secondary); font-size: 12.5px; margin-top: 14px; transition: 0.2s;
    }
    .drop-area.over { border-color: var(--accent); background: var(--glass-active); color: var(--text-primary); }
    .studio-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; height: 530px; margin-top: 14px; }
    @media (max-width: 980px) { .studio-grid { grid-template-columns: 1fr; height: auto; } }
    .editor-box { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 13px; height: 100%; resize: none; line-height: 1.5; }
    .preview-box { width: 100%; height: 100%; border: 1px solid var(--border-subtle); border-radius: var(--radius-md); background: #fff; }
    .terminal-box {
      background: #03060d; border: 1px solid var(--border-subtle); border-radius: var(--radius-lg);
      padding: 16px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 13px;
      color: #38bdf8; height: 420px; overflow-y: auto; line-height: 1.6;
    }
    .unifi-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(310px, 1fr)); gap: 16px; margin-top: 16px; }
    .node-card { padding: 18px; border-radius: var(--radius-lg); border: 1px solid var(--border-subtle); background: rgba(255,255,255,0.03); }
    .meter { height: 6px; border-radius: 99px; background: rgba(255,255,255,0.09); overflow: hidden; margin: 8px 0; }
    .meter-bar { height: 100%; background: linear-gradient(90deg, var(--accent), var(--accent-indigo)); }
    .modal-bg {
      position: fixed; inset: 0; background: rgba(0,0,0,0.65); backdrop-filter: blur(10px);
      display: none; align-items: center; justify-content: center; z-index: 1000; padding: 20px;
    }
    .modal-bg.open { display: flex; }
    .modal-card { width: 100%; max-width: 620px; padding: 26px; max-height: 90vh; overflow-y: auto; }
    table { width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 14px; }
    th, td { text-align: left; padding: 11px 12px; border-bottom: 1px solid var(--border-subtle); }
    th { color: var(--text-secondary); font-weight: 600; font-size: 11.5px; text-transform: uppercase; letter-spacing: 0.04em; }
  </style>
</head>
<body>
  <div class="shell">
    <!-- SIDEBAR -->
    <aside class="liquid-card sidebar">
      <div>
        <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:22px;">
          <div>
            <div id="ui-brand" style="font-weight:700; font-size:17px; letter-spacing:-0.02em;">__BRAND_MAIN__</div>
            <div id="ui-sub" style="font-size:11.5px; color:var(--text-secondary);">__BRAND_SUB__</div>
          </div>
          <span class="pill pill-accent mono" id="ui-node">__NODE_ID__</span>
        </div>

        <nav>
          <div class="nav-btn active" data-v="pocket" onclick="goView('pocket')">
            <svg viewBox="0 0 24 24"><path d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z"/></svg>
            <span data-i18n="nav_pocket">VaultGrid Pocket</span>
          </div>
          <div class="nav-btn" data-v="studio" onclick="goView('studio')">
            <svg viewBox="0 0 24 24"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>
            <span data-i18n="nav_studio">Code & Live Web</span>
          </div>
          <div class="nav-btn" data-v="terminal" onclick="goView('terminal')">
            <svg viewBox="0 0 24 24"><polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/></svg>
            <span data-i18n="nav_terminal">Root Konzole</span>
          </div>
          <div class="nav-btn" data-v="users" onclick="goView('users')">
            <svg viewBox="0 0 24 24"><path d="M17 21v-2a4 4 0 00-4-4H5a4 4 0 00-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 00-3-3.87"/><path d="M16 3.13a4 4 0 010 7.75"/></svg>
            <span data-i18n="nav_users">Uživatelé (Supabase)</span>
          </div>
          <div class="nav-btn" data-v="plans" onclick="goView('plans')">
            <svg viewBox="0 0 24 24"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>
            <span data-i18n="nav_plans">Tarif a kvóty</span>
          </div>
          <div class="nav-btn" data-v="fleet" onclick="goView('fleet')" id="nav-fleet" style="display:none;">
            <svg viewBox="0 0 24 24"><rect x="2" y="2" width="20" height="8" rx="2"/><rect x="2" y="14" width="20" height="8" rx="2"/><line x1="6" y1="6" x2="6.01" y2="6"/><line x1="6" y1="18" x2="6.01" y2="18"/></svg>
            <span data-i18n="nav_fleet">UniFi Fleet Control</span>
          </div>
          <div class="nav-btn" data-v="settings" onclick="goView('settings')">
            <svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 00.33 1.82l.06.06a2 2 0 010 2.83 2 2 0 01-2.83 0l-.06-.06a1.65 1.65 0 00-1.82-.33 1.65 1.65 0 00-1 1.51V21a2 2 0 01-4 0v-.09A1.65 1.65 0 009 19.4a1.65 1.65 0 00-1.82.33l-.06.06a2 2 0 01-2.83-2.83l.06-.06a1.65 1.65 0 00.33-1.82 1.65 1.65 0 00-1.51-1H3a2 2 0 010-4h.09A1.65 1.65 0 004.6 9a1.65 1.65 0 00-.33-1.82l-.06-.06a2 2 0 012.83-2.83l.06.06a1.65 1.65 0 001.82.33H9a1.65 1.65 0 001-1.51V3a2 2 0 014 0v.09a1.65 1.65 0 001 1.51 1.65 1.65 0 001.82-.33l.06-.06a2 2 0 012.83 2.83l-.06.06a1.65 1.65 0 00-.33 1.82V9a1.65 1.65 0 001.51 1H21a2 2 0 010 4h-.09a1.65 1.65 0 00-1.51 1z"/></svg>
            <span data-i18n="nav_settings">Nastavení & OTA</span>
          </div>
        </nav>
      </div>

      <div>
        <div style="padding:14px; border-radius:14px; background:rgba(255,255,255,0.035); border:1px solid var(--border-subtle); margin-bottom:12px;">
          <div style="display:flex; justify-content:space-between; font-size:12px;">
            <span style="color:var(--text-secondary);" data-i18n="storage_used">Využitá kapacita</span>
            <strong id="ui-quota">0 MB</strong>
          </div>
          <div class="meter"><div class="meter-bar" id="ui-meter" style="width:4%;"></div></div>
          <div style="display:flex; justify-content:space-between; font-size:11px; color:var(--text-tertiary);">
            <span>DB: <strong id="ui-sb-status" style="color:var(--status-ok);">SUPABASE</strong></span>
            <span>Tarif: <strong id="ui-plan">PRO</strong></span>
          </div>
        </div>
        <button class="btn" style="width:100%;" onclick="logout()"><span data-i18n="logout">Odhlásit se</span></button>
      </div>
    </aside>

    <!-- HLAVNÍ PRACOVNÍ PLOCHA -->
    <div class="content-col">
      <header class="liquid-card topbar">
        <div style="flex:1; min-width:220px;">
          <input class="input" onclick="openSpotlight()" readonly placeholder="Spotlight vyhledávání a příkazy (Ctrl + K)...">
        </div>
        <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
          <span class="pill pill-ok" id="ui-user-pill">SuperAdmin</span>
          <button class="btn" onclick="openWebDavModal()">Síťový disk (WebDAV)</button>
        </div>
      </header>

      <main class="liquid-card workspace">
        <!-- 1. VAULTGRID POCKET (VFS + ACL + PIN + SHARE + PREVIEW) -->
        <section class="view active" id="v-pocket">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;">
            <div>
              <h2 style="margin:0; font-size:20px;">VaultGrid Pocket — Virtuální souborový systém</h2>
              <div id="vfs-crumb" style="font-size:12px; color:var(--text-secondary); margin-top:4px;">/ (Kořenový adresář)</div>
            </div>
            <div style="display:flex; gap:8px; flex-wrap:wrap;">
              <button class="btn" id="btn-vfs-up" onclick="vfsGoRoot()" style="display:none;">Zpět do kořene</button>
              <button class="btn" onclick="createFolderDialog()">+ Nová složka</button>
              <button class="btn" onclick="createFileDialog()">+ Nový soubor / HTML</button>
              <label class="btn btn-primary" style="cursor:pointer;">
                Nahrát soubory
                <input type="file" multiple style="display:none;" onchange="uploadFiles(this.files)">
              </label>
            </div>
          </div>
          <div class="drop-area" id="drop-area">
            Přetáhněte sem soubory z počítače pro nahrání do izolovaného úložiště (<span class="mono">tenants/__NODE_ID__/</span>)
          </div>
          <div class="vfs-grid" id="vfs-grid"></div>
        </section>

        <!-- 2. CODE & LIVE WEB STUDIO (S VERZOVÁNÍM) -->
        <section class="view" id="v-studio">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
            <div>
              <h2 style="margin:0; font-size:20px;">Code & Live Web Studio</h2>
              <div style="font-size:12px; color:var(--text-secondary);">Úprava kódu s verzováním a okamžitou publikací na živou URL.</div>
            </div>
            <div style="display:flex; gap:8px; align-items:center; flex-wrap:wrap;">
              <select id="studio-sel" style="width:210px;" onchange="loadStudio(this.value)"></select>
              <button class="btn" onclick="showVersionsModal()">Historie verzí</button>
              <button class="btn btn-primary" onclick="saveStudio()">Uložit a publikovat</button>
              <a class="btn" id="studio-url" href="#" target="_blank">Otevřít živý web</a>
            </div>
          </div>
          <div class="studio-grid">
            <textarea class="input editor-box" id="studio-code" oninput="renderPreview()"></textarea>
            <iframe class="preview-box" id="studio-frame"></iframe>
          </div>
        </section>

        <!-- 3. ROOT COMMAND KONZOLE -->
        <section class="view" id="v-terminal">
          <h2 style="margin:0 0 6px; font-size:20px;">Root Command Konzole</h2>
          <p style="margin:0 0 12px; font-size:12.5px; color:var(--text-secondary);">Příkazové rozhraní pro správu VFS, kvót, uzlů a diagnostiku (napište <span class="mono">help</span>).</p>
          <div class="terminal-box" id="cli-out">VaultGrid OS v27.0 APEX Enterprise Shell [NODE: __NODE_ID__]&#10;Napište 'help' pro seznam dostupných příkazů.&#10;&#10;</div>
          <div style="display:flex; gap:8px; margin-top:10px;">
            <input class="input mono" id="cli-in" placeholder="root@vaultgrid:~# help" onkeydown="if(event.key==='Enter') runCli()">
            <button class="btn btn-primary" onclick="runCli()">Spustit</button>
          </div>
        </section>

        <!-- 4. UŽIVATELÉ ZE SUPABASE (RBAC) -->
        <section class="view" id="v-users">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
            <div>
              <h2 style="margin:0; font-size:20px;">Správa uživatelů a rolí (Supabase)</h2>
              <div style="font-size:12px; color:var(--text-secondary);">Aktivní účty načtené přímo z databáze Supabase (<span id="users-count-lbl">0</span> účtů).</div>
            </div>
            <button class="btn btn-primary" onclick="openAddUserModal()">+ Nový uživatel v Supabase</button>
          </div>
          <div style="overflow-x:auto;">
            <table>
              <thead>
                <tr><th>Uživatel</th><th>E-mail</th><th>Role</th><th>Zdroj</th><th>Akce</th></tr>
              </thead>
              <tbody id="users-tbody"></tbody>
            </table>
          </div>
        </section>

        <!-- 5. TARIF A KVÓTY -->
        <section class="view" id="v-plans">
          <h2 style="margin:0 0 6px; font-size:20px;">Předplatné, kvóty a aktivní moduly</h2>
          <p style="margin:0 0 16px; font-size:13px; color:var(--text-secondary);">Přehled parametrů vašeho tarifu a dostupných podnikových modulů.</p>
          <div class="unifi-grid" id="plans-grid"></div>
        </section>

        <!-- 6. UNIFI FLEET CONTROL (MASTER NOC) -->
        <section class="view" id="v-fleet">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
            <div>
              <h2 style="margin:0; font-size:20px;">UniFi Fleet Control — Centrální správa flotily</h2>
              <div style="font-size:12px; color:var(--text-secondary);">Živý monitoring všech uzlů, vzdálené řízení tarifů, OTA aktualizace a Error Radar.</div>
            </div>
            <div style="display:flex; gap:8px;">
              <button class="btn" onclick="openOtaModal()">Vydat OTA aktualizaci</button>
              <button class="btn btn-primary" onclick="openProvisionModal()">+ Nasadit nový server</button>
            </div>
          </div>
          <div class="unifi-grid" id="fleet-grid"></div>
          <div style="display:grid; grid-template-columns:1fr 1fr; gap:16px; margin-top:20px;">
            <div class="node-card">
              <h4 style="margin:0 0 10px;">Objednávky změny tarifu</h4>
              <div id="fleet-orders" style="font-size:13px; color:var(--text-secondary);">Žádné nevyřízené požadavky.</div>
            </div>
            <div class="node-card">
              <h4 style="margin:0 0 10px;">Error Radar (Telemetrie chyb)</h4>
              <div id="fleet-errors" style="font-size:13px; color:var(--text-secondary);">Systém běží bez chyb.</div>
            </div>
          </div>
        </section>

        <!-- 7. NASTAVENÍ ÚČTU, OTA & RESET -->
        <section class="view" id="v-settings">
          <h2 style="margin:0 0 16px; font-size:20px;">Nastavení účtu, OTA jádra a instance</h2>
          <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(290px, 1fr)); gap:16px;">
            <div class="node-card">
              <h3 style="margin:0 0 12px; font-size:15px;">Osobní předvolby</h3>
              <div style="margin-bottom:10px;"><label style="font-size:12px; color:var(--text-secondary);">Zobrazované jméno</label><input class="input" id="set-name"></div>
              <div style="margin-bottom:10px;"><label style="font-size:12px; color:var(--text-secondary);">Jazyk</label>
                <select id="set-lang"><option value="cs">Čeština</option><option value="en">English</option><option value="de">Deutsch</option><option value="sk">Slovenčina</option></select>
              </div>
              <div style="margin-bottom:10px;"><label style="font-size:12px; color:var(--text-secondary);">Motiv Liquid Glass</label>
                <select id="set-theme"><option value="dark">Liquid Dark</option><option value="light">Frosted Light</option></select>
              </div>
              <div style="margin-bottom:14px;"><label style="font-size:12px; color:var(--text-secondary);">4-místný PIN trezoru</label><input class="input" id="set-pin" maxlength="4"></div>
              <button class="btn btn-primary" onclick="saveProfile()">Uložit nastavení</button>
            </div>
            <div class="node-card">
              <h3 style="margin:0 0 10px; font-size:15px;">OTA Aktualizační jádro</h3>
              <p style="font-size:13px; color:var(--text-secondary); line-height:1.6;">
                Aktuální verze: <strong id="ota-ver-lbl" class="mono">27.0.0-apex</strong><br>
                Poznámky: <span id="ota-notes-lbl">-</span>
              </p>
              <button class="btn btn-primary" onclick="syncOta()">Zkontrolovat OTA aktualizaci</button>
            </div>
            <div class="node-card" style="border-color:rgba(239,68,68,0.35);">
              <h3 style="margin:0 0 10px; font-size:15px; color:#fca5a5;">Tovární reset instance</h3>
              <p style="font-size:13px; color:var(--text-secondary); line-height:1.6;">
                Znovu spustí průvodce prvním nastavením (jazyk, identita serveru, tarif) bez smazání dat v Supabase.
              </p>
              <button class="btn btn-danger" onclick="resetWizard()">Spustit průvodce nastavením</button>
            </div>
          </div>
        </section>
      </main>
    </div>
  </div>

  <!-- MODAL -->
  <div class="modal-bg" id="modal-bg" onclick="if(event.target===this) closeModal()">
    <div class="liquid-card modal-card" id="modal-body"></div>
  </div>

  <script>
    let BOOT = __BOOTSTRAP_JSON__;
    let curFolder = null;
    let unlocked = new Set();
    let activeFileId = null;

    function renderAll() {
      const c = BOOT.config, u = BOOT.user;
      document.documentElement.setAttribute('data-theme', u.theme || c.theme || 'dark');
      document.getElementById('ui-brand').textContent = c.instance_name;
      document.getElementById('ui-sub').textContent = c.edition_tag;
      document.getElementById('ui-node').textContent = c.node_id;
      document.getElementById('ui-user-pill').textContent = `${u.display_name} • ${u.role.toUpperCase()}`;
      document.getElementById('ui-plan').textContent = c.plan.toUpperCase();
      document.getElementById('ui-sb-status').textContent = BOOT.supabase_connected ? 'ONLINE' : 'FALLBACK';

      const usedMb = (BOOT.storage_used_bytes / (1024 * 1024)).toFixed(2);
      const qMb = c.quota_mb || 2048;
      document.getElementById('ui-quota').textContent = `${usedMb} / ${qMb} MB`;
      document.getElementById('ui-meter').style.width = Math.min(100, Math.max(3, (usedMb / qMb) * 100)) + '%';

      if (c.is_master || u.role === 'superadmin') {
        document.getElementById('nav-fleet').style.display = 'flex';
      }

      document.getElementById('set-name').value = u.display_name || '';
      document.getElementById('set-lang').value = u.language || c.language || 'cs';
      document.getElementById('set-theme').value = u.theme || c.theme || 'dark';
      document.getElementById('set-pin').value = u.pin || '1234';
      document.getElementById('ota-ver-lbl').textContent = c.ota_version || '27.0.0-apex';
      document.getElementById('ota-notes-lbl').textContent = c.ota_notes || '';

      renderVfs();
      renderStudioList();
      renderUsersTable();
      renderPlans();
      renderFleet();
    }

    function goView(v) {
      document.querySelectorAll('.nav-btn').forEach(b => b.classList.toggle('active', b.dataset.v === v));
      document.querySelectorAll('.view').forEach(s => s.classList.toggle('active', s.id === 'v-' + v));
    }

    // --- VFS ---
    function renderVfs() {
      const grid = document.getElementById('vfs-grid');
      document.getElementById('btn-vfs-up').style.display = curFolder ? 'inline-flex' : 'none';
      const items = BOOT.files.filter(f => (f.parent_id || null) === curFolder);
      if (!items.length) {
        grid.innerHTML = `<div style="grid-column:1/-1; text-align:center; padding:28px; color:var(--text-secondary); font-size:13px;">Adresář je prázdný.</div>`;
        return;
      }
      grid.innerHTML = items.map(it => {
        const isDir = it.type === 'folder';
        const badge = isDir ? (it.locked ? '<span class="pill pill-warn">PIN LOCK</span>' : '<span class="pill">DIR</span>') : `<span class="pill">${(it.acl||'private').toUpperCase()}</span>`;
        const sizeTxt = isDir ? 'Adresář' : `${Math.max(1, Math.round((it.size_bytes||0)/1024))} KB`;
        return `
          <div class="vfs-card" onclick="openVfsItem('${it.id}')">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
              <strong style="font-size:14px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${it.name}</strong>
              ${badge}
            </div>
            <div style="font-size:11.5px; color:var(--text-secondary);">${sizeTxt}</div>
            <div style="display:flex; gap:6px; margin-top:12px; flex-wrap:wrap;" onclick="event.stopPropagation()">
              ${!isDir ? `<button class="btn" style="padding:4px 8px; font-size:11px;" onclick="previewMedia('${it.id}')">Náhled</button>` : ''}
              ${!isDir ? `<button class="btn" style="padding:4px 8px; font-size:11px;" onclick="shareFile('${it.id}')">Sdílet</button>` : ''}
              <button class="btn btn-danger" style="padding:4px 8px; font-size:11px;" onclick="delVfsItem('${it.id}')">Smazat</button>
            </div>
          </div>
        `;
      }).join('');
    }

    async function openVfsItem(id) {
      const it = BOOT.files.find(f => f.id === id);
      if (!it) return;
      if (it.type === 'folder') {
        if (it.locked && !unlocked.has(it.id)) {
          const pin = prompt('Zadejte 4-místný PIN trezoru:');
          if (!pin) return;
          const r = await fetch('/api/vault/verify-pin', {
            method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ pin })
          });
          if (!r.ok) { alert('Chybný PIN.'); return; }
          unlocked.add(it.id);
        }
        curFolder = it.id;
        document.getElementById('vfs-crumb').textContent = `/ ${it.name} /`;
        renderVfs();
      } else if (it.name.match(/\.(html|htm|css|js|py|md|txt|json)$/i)) {
        goView('studio');
        loadStudio(it.id);
      } else {
        previewMedia(it.id);
      }
    }

    function previewMedia(id) {
      const it = BOOT.files.find(f => f.id === id);
      if (!it) return;
      const url = '/api/files/raw/' + id;
      let embed = `<iframe src="${url}" style="width:100%; height:440px; border:none; border-radius:12px; background:#fff;"></iframe>`;
      if ((it.mime||'').startsWith('image/')) embed = `<img src="${url}" style="max-width:100%; max-height:460px; border-radius:12px; display:block; margin:auto;">`;
      if ((it.mime||'').startsWith('video/')) embed = `<video src="${url}" controls autoplay style="width:100%; max-height:460px; border-radius:12px;"></video>`;
      if ((it.mime||'').startsWith('audio/')) embed = `<audio src="${url}" controls autoplay style="width:100%; margin:20px 0;"></audio>`;
      openModal(`
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:14px;">
          <strong>${it.name}</strong>
          <a class="btn btn-primary" href="${url}" download="${it.name}">Stáhnout soubor</a>
        </div>
        ${embed}
      `);
    }

    async function shareFile(id) {
      const r = await fetch('/api/files/share', {
        method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ id })
      });
      const d = await r.json();
      const link = `${window.location.origin}/s/${d.share_token}`;
      openModal(`
        <h3 style="margin:0 0 8px;">Veřejný odkaz ke sdílení</h3>
        <p style="font-size:12.5px; color:var(--text-secondary);">Kdokoliv s tímto odkazem si může soubor zobrazit nebo stáhnout:</p>
        <input class="input mono" value="${link}" readonly onclick="this.select()">
      `);
      await reloadBoot();
    }

    function vfsGoRoot() {
      curFolder = null;
      document.getElementById('vfs-crumb').textContent = '/ (Kořenový adresář)';
      renderVfs();
    }

    async function createFolderDialog() {
      const name = prompt('Název nové složky:');
      if (!name) return;
      const locked = confirm('Uzamknout složku 4-místným PINem?');
      await fetch('/api/files/folder', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ name, parent_id: curFolder, locked })
      });
      await reloadBoot();
    }

    async function createFileDialog() {
      const name = prompt('Název souboru (např. web.html, poznamky.md, api.py):', 'stranka.html');
      if (!name) return;
      await fetch('/api/files/create', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ name, parent_id: curFolder, content: '<h1>VaultGrid Live Page</h1>' })
      });
      await reloadBoot();
    }

    async function uploadFiles(files) {
      for (const f of files) {
        const fd = new FormData();
        fd.append('file', f);
        if (curFolder) fd.append('parent_id', curFolder);
        const r = await fetch('/api/files/upload', { method: 'POST', body: fd });
        if (!r.ok) { const e = await r.json(); alert(e.detail || 'Chyba uploadu'); }
      }
      await reloadBoot();
    }

    async function delVfsItem(id) {
      if (!confirm('Opravdu smazat tuto položku?')) return;
      await fetch('/api/files/delete', {
        method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ id })
      });
      await reloadBoot();
    }

    const da = document.getElementById('drop-area');
    da.addEventListener('dragover', e => { e.preventDefault(); da.classList.add('over'); });
    da.addEventListener('dragleave', () => da.classList.remove('over'));
    da.addEventListener('drop', e => { e.preventDefault(); da.classList.remove('over'); if (e.dataTransfer.files.length) uploadFiles(e.dataTransfer.files); });

    // --- CODE & LIVE STUDIO ---
    function renderStudioList() {
      const sel = document.getElementById('studio-sel');
      const list = BOOT.files.filter(f => f.type === 'file');
      sel.innerHTML = list.map(f => `<option value="${f.id}">${f.name}</option>`).join('');
      if (list.length && (!activeFileId || !list.find(x => x.id === activeFileId))) loadStudio(list[0].id);
    }
    async function loadStudio(id) {
      activeFileId = id;
      document.getElementById('studio-sel').value = id;
      const it = BOOT.files.find(f => f.id === id);
      if (!it) return;
      const r = await fetch('/api/files/raw/' + id);
      document.getElementById('studio-code').value = await r.text();
      renderPreview();
      if (it.slug) document.getElementById('studio-url').href = `/p/${BOOT.config.node_id}/${it.slug}/`;
    }
    function renderPreview() { document.getElementById('studio-frame').srcdoc = document.getElementById('studio-code').value; }
    async function saveStudio() {
      if (!activeFileId) return;
      await fetch('/api/files/update', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ id: activeFileId, content: document.getElementById('studio-code').value })
      });
      alert('Uloženo a vytvořena nová revize souboru.');
      await reloadBoot();
    }
    function showVersionsModal() {
      const it = BOOT.files.find(f => f.id === activeFileId);
      const vers = (it && it.versions) || [];
      openModal(`
        <h3 style="margin:0 0 10px;">Historie verzí: ${it ? it.name : ''}</h3>
        ${vers.length ? vers.map((v, idx) => `
          <div style="padding:10px; border-bottom:1px solid var(--border-subtle); display:flex; justify-content:space-between; align-items:center;">
            <span>Verze #${vers.length - idx} (${v.saved_at})</span>
            <button class="btn" onclick="restoreVersion(${idx})">Obnovit</button>
          </div>
        `).join('') : '<p style="color:var(--text-secondary); font-size:13px;">Zatím nejsou uloženy žádné starší revize.</p>'}
      `);
    }
    function restoreVersion(idx) {
      const it = BOOT.files.find(f => f.id === activeFileId);
      if (it && it.versions && it.versions[idx]) {
        document.getElementById('studio-code').value = it.versions[idx].content;
        renderPreview();
        closeModal();
      }
    }

    // --- ROOT CLI ---
    function runCli() {
      const inp = document.getElementById('cli-in');
      const out = document.getElementById('cli-out');
      const cmd = inp.value.trim();
      if (!cmd) return;
      inp.value = '';
      out.textContent += `root@${BOOT.config.node_id}:~# ${cmd}\n`;
      const parts = cmd.split(/\s+/);
      const op = parts[0].toLowerCase();
      if (op === 'help') {
        out.textContent += `Dostupné příkazy:\n  ls          - vypíše položky ve VFS\n  whoami      - zobrazí aktivní Supabase relaci\n  quota       - stav úložiště a tarifu\n  nodes       - vypíše uzly ve Fleet Control\n  ota         - zobrazí verzi jádra\n  clear       - vymaže konzoli\n\n`;
      } else if (op === 'ls') {
        out.textContent += BOOT.files.map(f => `${f.type === 'folder' ? '[DIR]' : '[FILE]'} ${f.name} (${f.size_bytes||0} B)`).join('\n') + '\n\n';
      } else if (op === 'whoami') {
        out.textContent += `user=${BOOT.user.username} role=${BOOT.user.role} source=${BOOT.user.source}\n\n`;
      } else if (op === 'quota') {
        out.textContent += `plan=${BOOT.config.plan} used_bytes=${BOOT.storage_used_bytes} limit_mb=${BOOT.config.quota_mb}\n\n`;
      } else if (op === 'nodes') {
        out.textContent += Object.values(BOOT.fleet_nodes || {}).map(n => `${n.node_id}: ${n.instance_name} [${n.plan}]`).join('\n') + '\n\n';
      } else if (op === 'ota') {
        out.textContent += `version=${BOOT.config.ota_version} (${BOOT.config.ota_notes})\n\n`;
      } else if (op === 'clear') {
        out.textContent = '';
      } else {
        out.textContent += `Neznámý příkaz: ${op}. Zadejte 'help'.\n\n`;
      }
      out.scrollTop = out.scrollHeight;
    }

    // --- SUPABASE USERS ---
    function renderUsersTable() {
      document.getElementById('users-count-lbl').textContent = BOOT.users.length;
      document.getElementById('users-tbody').innerHTML = BOOT.users.map(u => `
        <tr>
          <td><strong>${u.display_name}</strong> <span class="mono" style="color:var(--text-secondary);">(@${u.username})</span></td>
          <td>${u.email || '-'}</td>
          <td><span class="pill pill-accent">${u.role.toUpperCase()}</span></td>
          <td class="mono" style="font-size:11.5px; color:var(--text-secondary);">${u.source || 'supabase'}</td>
          <td>
            <select style="width:auto; padding:4px 8px; font-size:12px;" onchange="changeUserRole('${u.username}', this.value)">
              <option value="member" ${u.role==='member'?'selected':''}>MEMBER</option>
              <option value="editor" ${u.role==='editor'?'selected':''}>EDITOR</option>
              <option value="admin" ${u.role==='admin'?'selected':''}>ADMIN</option>
              <option value="superadmin" ${u.role==='superadmin'?'selected':''}>SUPERADMIN</option>
            </select>
          </td>
        </tr>
      `).join('');
    }
    function openAddUserModal() {
      openModal(`
        <h3 style="margin:0 0 12px;">Vytvořit uživatele v Supabase</h3>
        <div style="margin-bottom:10px;"><label style="font-size:12px;">Uživatelské jméno</label><input class="input" id="nu-u"></div>
        <div style="margin-bottom:10px;"><label style="font-size:12px;">Celé jméno</label><input class="input" id="nu-n"></div>
        <div style="margin-bottom:10px;"><label style="font-size:12px;">E-mail</label><input class="input" id="nu-e"></div>
        <div style="margin-bottom:10px;"><label style="font-size:12px;">Heslo</label><input class="input" type="password" id="nu-p"></div>
        <div style="margin-bottom:14px;"><label style="font-size:12px;">Role</label>
          <select id="nu-r"><option value="member">Member</option><option value="editor">Editor</option><option value="admin">Admin</option></select>
        </div>
        <button class="btn btn-primary" onclick="submitAddUser()">Uložit uživatele do Supabase</button>
      `);
    }
    async function submitAddUser() {
      await fetch('/api/users/create', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({
          username: document.getElementById('nu-u').value,
          display_name: document.getElementById('nu-n').value,
          email: document.getElementById('nu-e').value,
          password: document.getElementById('nu-p').value,
          role: document.getElementById('nu-r').value
        })
      });
      closeModal();
      await reloadBoot();
    }
    async function changeUserRole(username, role) {
      await fetch('/api/users/role', {
        method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ username, role })
      });
      await reloadBoot();
    }

    // --- TARIFY & FLEET ---
    function renderPlans() {
      const cur = BOOT.config.plan;
      document.getElementById('plans-grid').innerHTML = Object.values(BOOT.plans).map(p => `
        <div class="node-card" style="${p.id===cur?'border-color:var(--accent);':''}">
          <div style="display:flex; justify-content:space-between; align-items:center;">
            <strong>${p.name}</strong>
            ${p.id===cur?'<span class="pill pill-ok">AKTIVNÍ</span>':`<span class="pill">${p.price_label}</span>`}
          </div>
          <div style="font-size:13px; color:var(--accent); margin:8px 0;">${Math.round(p.quota_mb/1024)} GB • až ${p.max_users} uživatelů</div>
          <div style="font-size:12px; color:var(--text-secondary); margin-bottom:12px;">Moduly: ${p.modules.join(', ')}</div>
          ${p.id!==cur?`<button class="btn" onclick="reqUpgrade('${p.id}')">Požádat o tarif ${p.name}</button>`:''}
        </div>
      `).join('');
    }
    async function reqUpgrade(plan) {
      await fetch('/api/subscription/request-upgrade', {
        method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ requested_plan: plan })
      });
      alert('Požadavek na změnu tarifu byl odeslán.');
    }

    function renderFleet() {
      const g = document.getElementById('fleet-grid');
      if (!g) return;
      g.innerHTML = Object.values(BOOT.fleet_nodes || {}).map(n => `
        <div class="node-card">
          <div style="display:flex; justify-content:space-between; align-items:center;">
            <div>
              <strong>${n.instance_name}</strong>
              <div class="mono" style="font-size:11px; color:var(--text-secondary);">ID: ${n.node_id} • OTA: ${n.ota_version||'27.0'}</div>
            </div>
            <span class="pill pill-ok">${(n.status||'online').toUpperCase()}</span>
          </div>
          <div style="margin-top:12px; font-size:12.5px;">
            <div>Tarif: <strong>${(n.plan||'free').toUpperCase()}</strong> • Úložiště: ${n.storage_used_mb||0} / ${n.quota_mb||2048} MB</div>
            <div class="meter"><div class="meter-bar" style="width:${Math.min(100, Math.max(4, ((n.storage_used_mb||0)/(n.quota_mb||2048))*100))}%"></div></div>
            <div style="color:var(--text-secondary);">Uživatelé: ${n.users_count||1} • Soubory: ${n.files_count||0}</div>
          </div>
          <div style="display:flex; gap:6px; flex-wrap:wrap; margin-top:12px;">
            <select style="width:auto; padding:5px 9px; font-size:12px;" onchange="updateNode('${n.node_id}', this.value, false)">
              ${Object.keys(BOOT.plans).map(k => `<option value="${k}" ${k===n.plan?'selected':''}>${k.toUpperCase()}</option>`).join('')}
            </select>
            ${n.base_url ? `<a class="btn" style="padding:5px 9px; font-size:12px;" href="${n.base_url}" target="_blank">Otevřít</a>` : ''}
            ${n.node_id !== 'master' ? `<button class="btn btn-danger" style="padding:5px 9px; font-size:12px;" onclick="updateNode('${n.node_id}', '${n.plan}', true)">Reset průvodce</button>` : ''}
          </div>
        </div>
      `).join('');

      document.getElementById('fleet-orders').innerHTML = (BOOT.fleet_orders||[]).length ? BOOT.fleet_orders.map(o => `
        <div style="padding:8px 0; border-bottom:1px solid var(--border-subtle); display:flex; justify-content:space-between; align-items:center;">
          <span>Uzel <strong>${o.node_id}</strong> -> <strong>${o.requested_plan.toUpperCase()}</strong></span>
          <button class="btn btn-primary" style="padding:4px 10px; font-size:11px;" onclick="resolveOrder('${o.id}','${o.node_id}','${o.requested_plan}')">Schválit</button>
        </div>
      `).join('') : 'Žádné nevyřízené požadavky.';

      document.getElementById('fleet-errors').innerHTML = (BOOT.fleet_errors||[]).length ? BOOT.fleet_errors.slice(0, 8).map(e => `
        <div style="padding:6px 0; border-bottom:1px solid var(--border-subtle); font-size:12px;">
          <strong style="color:#fca5a5;">[${e.node_id}]</strong> ${e.path}: ${e.message}
        </div>
      `).join('') : 'Systém běží bez chyb.';
    }

    function openProvisionModal() {
      openModal(`
        <h3 style="margin:0 0 8px;">Nasadit nový server</h3>
        <p style="font-size:12.5px; color:var(--text-secondary);">Vygeneruje izolované NODE_ID a proměnné prostředí pro Render.</p>
        <div style="margin-bottom:10px;"><label style="font-size:12px;">NODE_ID</label><input class="input" id="pn-id" placeholder="apeko"></div>
        <div style="margin-bottom:10px;"><label style="font-size:12px;">Název instance</label><input class="input" id="pn-name" placeholder="Apsko Cloud"></div>
        <div style="margin-bottom:10px;"><label style="font-size:12px;">URL na Renderu</label><input class="input" id="pn-url" placeholder="https://apeko.onrender.com"></div>
        <div style="margin-bottom:14px;"><label style="font-size:12px;">Tarif</label>
          <select id="pn-plan"><option value="free">Starter Free</option><option value="pro">Pro Workstation</option><option value="nxt_school">NXT School</option><option value="enterprise">Enterprise</option></select>
        </div>
        <button class="btn btn-primary" onclick="submitProvision()">Vytvořit uzel a vygenerovat ENV</button>
        <pre id="pn-out" class="mono" style="display:none; margin-top:12px; padding:12px; border-radius:12px; background:rgba(0,0,0,0.45); font-size:12px; overflow-x:auto;"></pre>
      `);
    }
    async function submitProvision() {
      const r = await fetch('/api/fleet/nodes/provision', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({
          node_id: document.getElementById('pn-id').value,
          instance_name: document.getElementById('pn-name').value,
          base_url: document.getElementById('pn-url').value,
          plan: document.getElementById('pn-plan').value
        })
      });
      const d = await r.json();
      const out = document.getElementById('pn-out');
      out.style.display = 'block';
      out.textContent = d.env_block;
      await reloadBoot();
    }
    async function updateNode(node_id, plan, force_reset) {
      await fetch('/api/fleet/nodes/update', {
        method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ node_id, plan, force_reset })
      });
      await reloadBoot();
    }
    async function resolveOrder(order_id, node_id, plan) {
      await fetch('/api/fleet/orders/resolve', {
        method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ order_id, node_id, plan })
      });
      await reloadBoot();
    }

    function openOtaModal() {
      openModal(`
        <h3 style="margin:0 0 8px;">Vydat OTA aktualizaci</h3>
        <div style="margin-bottom:10px;"><label style="font-size:12px;">Verze</label><input class="input" id="ota-v" value="27.0.1-apex"></div>
        <div style="margin-bottom:14px;"><label style="font-size:12px;">Poznámky</label><textarea class="input" id="ota-c" rows="3">Optimalizace Supabase sync a WebDAV.</textarea></div>
        <button class="btn btn-primary" onclick="publishOta()">Publikovat na Hugging Face</button>
      `);
    }
    async function publishOta() {
      await fetch('/api/ota/publish', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ version: document.getElementById('ota-v').value, changelog: document.getElementById('ota-c').value })
      });
      closeModal();
      await reloadBoot();
    }
    async function syncOta() {
      const r = await fetch('/api/ota/sync', { method: 'POST' });
      const d = await r.json();
      alert('OTA aktualizováno na verzi: ' + d.ota_version);
      await reloadBoot();
    }

    async function saveProfile() {
      await fetch('/api/account/update', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({
          display_name: document.getElementById('set-name').value,
          language: document.getElementById('set-lang').value,
          theme: document.getElementById('set-theme').value,
          pin: document.getElementById('set-pin').value
        })
      });
      alert('Nastavení uloženo.');
      await reloadBoot();
    }
    async function resetWizard() {
      if (!confirm('Spustit znovu průvodce nastavením?')) return;
      const r = await fetch('/api/account/factory-reset', { method: 'POST' });
      if (r.ok) window.location.href = '/setup';
    }

    function openWebDavModal() {
      openModal(`
        <h3 style="margin:0 0 8px;">Připojit VaultGrid jako síťový disk ve Windows 11</h3>
        <p style="font-size:13px; color:var(--text-secondary);">Otevřete Tento počítač -> Připojit síťovou jednotku a zadejte tuto WebDAV adresu (přihlašovací údaje jsou vaše jméno a heslo ze Supabase):</p>
        <input class="input mono" value="${window.location.origin}/webdav/" readonly onclick="this.select()">
      `);
    }
    function openSpotlight() {
      openModal(`
        <h3 style="margin:0 0 12px;">Spotlight Command Palette (Ctrl + K)</h3>
        <div style="display:grid; gap:8px;">
          <button class="btn" onclick="closeModal(); goView('pocket');">Otevřít VaultGrid Pocket (Soubory)</button>
          <button class="btn" onclick="closeModal(); goView('studio');">Otevřít Code & Live Web Studio</button>
          <button class="btn" onclick="closeModal(); goView('terminal');">Otevřít Root Konzoli</button>
          <button class="btn" onclick="closeModal(); goView('users');">Správa uživatelů (Supabase)</button>
        </div>
      `);
    }
    document.addEventListener('keydown', e => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); openSpotlight(); }
    });
    function openModal(h) { document.getElementById('modal-body').innerHTML = h; document.getElementById('modal-bg').classList.add('open'); }
    function closeModal() { document.getElementById('modal-bg').classList.remove('open'); }
    async function reloadBoot() { const r = await fetch('/api/bootstrap'); if (r.ok) { BOOT = await r.json(); renderAll(); } }
    async function logout() { await fetch('/api/auth/logout', { method: 'POST' }); window.location.href = '/'; }

    renderAll();
  </script>
</body>
</html>
"""

# ==============================================================================
# 9. HTTP ROUTES & REST API
# ==============================================================================
def build_bootstrap(user: Dict[str, Any]) -> Dict[str, Any]:
    sync_with_fleet_master()
    all_users = sb_list_users()
    safe_users = [{k: v for k, v in u.items() if k != "password_hash"} for u in all_users]
    return {
        "config": STATE["config"],
        "user": {k: v for k, v in user.items() if k != "password_hash"},
        "supabase_connected": bool(supabase),
        "storage_used_bytes": get_storage_used_bytes(),
        "plans": PLANS,
        "i18n": I18N,
        "files": STATE.get("files", []),
        "users": safe_users,
        "fleet_nodes": STATE.get("fleet_nodes", {}) if (IS_MASTER_NODE or user.get("role") == "superadmin") else {},
        "fleet_orders": STATE.get("fleet_orders", []) if (IS_MASTER_NODE or user.get("role") == "superadmin") else [],
        "fleet_errors": STATE.get("fleet_errors", []) if (IS_MASTER_NODE or user.get("role") == "superadmin") else [],
    }


@app.get("/health")
def health():
    return {
        "status": "ok",
        "node_id": NODE_ID,
        "version": APP_VERSION,
        "supabase": bool(supabase),
        "huggingface": bool(hf_api),
    }


@app.get("/", response_class=HTMLResponse)
def index_route(request: Request):
    if not STATE["config"].get("setup_completed", False):
        return RedirectResponse(url="/setup", status_code=302)

    user = current_user(request)
    if not user:
        page = (
            LOGIN_HTML
            .replace("__CSS__", ENTERPRISE_LIQUID_CSS)
            .replace("__THEME__", html.escape(STATE["config"].get("theme", "dark")))
            .replace("__BRAND_MAIN__", html.escape(STATE["config"].get("instance_name", DEFAULT_INSTANCE_NAME)))
            .replace("__BRAND_SUB__", html.escape(STATE["config"].get("edition_tag", DEFAULT_EDITION_TAG)))
            .replace("__NODE_ID__", html.escape(NODE_ID))
        )
        return HTMLResponse(page)

    boot = build_bootstrap(user)
    page = (
        WORKSTATION_HTML
        .replace("__CSS__", ENTERPRISE_LIQUID_CSS)
        .replace("__THEME__", html.escape(user.get("theme") or STATE["config"].get("theme", "dark")))
        .replace("__BRAND_MAIN__", html.escape(STATE["config"].get("instance_name", DEFAULT_INSTANCE_NAME)))
        .replace("__BRAND_SUB__", html.escape(STATE["config"].get("edition_tag", DEFAULT_EDITION_TAG)))
        .replace("__NODE_ID__", html.escape(NODE_ID))
        .replace("__BOOTSTRAP_JSON__", json.dumps(boot, ensure_ascii=False))
    )
    return HTMLResponse(page)


@app.get("/setup", response_class=HTMLResponse)
def setup_route():
    page = (
        SETUP_WIZARD_HTML
        .replace("__CSS__", ENTERPRISE_LIQUID_CSS)
        .replace("__NODE_ID__", html.escape(NODE_ID))
        .replace("__DEFAULT_NAME__", html.escape(STATE["config"].get("instance_name", DEFAULT_INSTANCE_NAME)))
        .replace("__DEFAULT_EDITION__", html.escape(STATE["config"].get("edition_tag", DEFAULT_EDITION_TAG)))
        .replace("__FLEET_MASTER__", html.escape(STATE["config"].get("fleet_master_url") or FLEET_MASTER_URL))
        .replace("__I18N_JSON__", json.dumps(I18N, ensure_ascii=False))
    )
    return HTMLResponse(page)


@app.post("/api/setup/complete")
async def setup_complete_api(request: Request):
    body = await request.json()
    lang = body.get("language", "cs") if body.get("language") in I18N else "cs"
    plan = body.get("plan", "free") if body.get("plan") in PLANS else "free"

    STATE["config"]["language"] = lang
    STATE["config"]["instance_name"] = (body.get("instance_name") or DEFAULT_INSTANCE_NAME).strip()
    STATE["config"]["edition_tag"] = (body.get("edition_tag") or DEFAULT_EDITION_TAG).strip()
    STATE["config"]["theme"] = body.get("theme", "dark")
    STATE["config"]["plan"] = plan
    STATE["config"]["quota_mb"] = PLANS[plan]["quota_mb"]
    STATE["config"]["modules"] = PLANS[plan]["modules"]
    STATE["config"]["fleet_master_url"] = (body.get("fleet_master_url") or FLEET_MASTER_URL).strip().rstrip("/")
    STATE["config"]["setup_completed"] = True

    adm_user = (body.get("admin_username") or "admin").strip()
    adm_pass = body.get("admin_password") or "admin123"
    adm_disp = (body.get("admin_display") or "Administrátor").strip()
    adm_pin = (body.get("admin_pin") or "1234").strip()[:4]
    role = "superadmin" if IS_MASTER_NODE else "admin"

    sb_create_user(adm_user, adm_disp, adm_pass, role=role, pin=adm_pin)
    save_state(STATE, sync_hf=True)
    sync_with_fleet_master()

    resp = JSONResponse({"ok": True})
    resp.set_cookie("vg_session", sign_session(adm_user, role), httponly=True, samesite="lax", max_age=86400 * 7)
    return resp


@app.post("/api/auth/login")
async def auth_login_api(request: Request):
    body = await request.json()
    uname = (body.get("username") or "").strip()
    pw = body.get("password") or ""
    matched = sb_authenticate(uname, pw)
    if not matched:
        raise HTTPException(status_code=401, detail="Neplatné přihlašovací údaje")

    resp = JSONResponse({"ok": True})
    resp.set_cookie("vg_session", sign_session(matched["username"], matched["role"]), httponly=True, samesite="lax", max_age=86400 * 7)
    return resp


@app.post("/api/auth/logout")
def auth_logout_api():
    resp = JSONResponse({"ok": True})
    resp.delete_cookie("vg_session")
    return resp


@app.get("/api/bootstrap")
def bootstrap_route(request: Request):
    u = require_user(request)
    return build_bootstrap(u)


# --- VFS SOUBORY, SDÍLENÍ & VERZOVÁNÍ ---
@app.post("/api/files/folder")
async def vfs_mkdir(request: Request):
    require_user(request)
    body = await request.json()
    STATE["files"].append({
        "id": f"fld_{uuid.uuid4().hex[:8]}",
        "name": (body.get("name") or "Nová složka").strip(),
        "type": "folder",
        "parent_id": body.get("parent_id"),
        "locked": bool(body.get("locked", False)),
        "acl": "private" if body.get("locked") else "team",
        "share_token": "",
        "size_bytes": 0,
        "versions": [],
        "created_at": now_iso(),
        "updated_at": now_iso(),
    })
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/files/create")
async def vfs_create_file(request: Request):
    require_user(request)
    body = await request.json()
    name = (body.get("name") or "soubor.html").strip()
    content = body.get("content", "")
    slug = "".join(c if c.isalnum() or c == "-" else "-" for c in name.lower().rsplit(".", 1)[0]).strip("-")
    STATE["files"].append({
        "id": f"file_{uuid.uuid4().hex[:8]}",
        "name": name,
        "type": "file",
        "mime": mimetypes.guess_type(name)[0] or "text/plain",
        "parent_id": body.get("parent_id"),
        "slug": slug,
        "acl": "public" if name.endswith(".html") else "private",
        "share_token": uuid.uuid4().hex[:10],
        "size_bytes": len(content.encode("utf-8")),
        "hf_repo": HF_STORAGE_POOL[0],
        "hf_path": "",
        "versions": [],
        "inline_content": content,
        "created_at": now_iso(),
        "updated_at": now_iso(),
    })
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/files/upload")
async def vfs_upload(request: Request, file: UploadFile = File(...), parent_id: Optional[str] = Form(None)):
    require_user(request)
    raw = await file.read()
    quota_bytes = int(STATE["config"].get("quota_mb", 2048)) * 1024 * 1024
    if get_storage_used_bytes() + len(raw) > quota_bytes:
        raise HTTPException(status_code=403, detail="Překročena kvóta tarifu")

    fid = f"file_{uuid.uuid4().hex[:8]}"
    safe_name = os.path.basename(file.filename or "file.bin")
    local_path = os.path.join(LOCAL_BLOB_DIR, f"{fid}_{safe_name}")
    with open(local_path, "wb") as f:
        f.write(raw)

    repo_target = HF_STORAGE_POOL[len(STATE["files"]) % len(HF_STORAGE_POOL)]
    hf_path = f"tenants/{NODE_ID}/files/{fid}_{safe_name}"
    uploaded = False
    if hf_api:
        try:
            hf_api.upload_file(
                path_or_fileobj=local_path,
                path_in_repo=hf_path,
                repo_id=repo_target,
                repo_type=HF_REPO_TYPE,
                commit_message=f"Upload {safe_name} ({NODE_ID})",
            )
            uploaded = True
        except Exception as exc:
            report_error_to_fleet("/api/files/upload", str(exc))

    slug = "".join(c if c.isalnum() or c == "-" else "-" for c in safe_name.lower().rsplit(".", 1)[0]).strip("-")
    STATE["files"].append({
        "id": fid,
        "name": safe_name,
        "type": "file",
        "mime": file.content_type or mimetypes.guess_type(safe_name)[0] or "application/octet-stream",
        "parent_id": parent_id,
        "slug": slug,
        "acl": "private",
        "share_token": uuid.uuid4().hex[:10],
        "size_bytes": len(raw),
        "hf_repo": repo_target if uploaded else "",
        "hf_path": hf_path if uploaded else "",
        "local_path": local_path,
        "versions": [],
        "created_at": now_iso(),
        "updated_at": now_iso(),
    })
    save_state(STATE, sync_hf=True)
    return {"ok": True, "id": fid}


@app.post("/api/files/update")
async def vfs_update_file(request: Request):
    require_user(request)
    body = await request.json()
    item = next((f for f in STATE["files"] if f["id"] == body.get("id")), None)
    if not item:
        raise HTTPException(status_code=404, detail="Soubor nenalezen")
    if "inline_content" in item:
        item.setdefault("versions", []).insert(0, {"saved_at": now_iso(), "content": item["inline_content"]})
        item["versions"] = item["versions"][:15]
    new_content = body.get("content", "")
    item["inline_content"] = new_content
    item["size_bytes"] = len(new_content.encode("utf-8"))
    item["updated_at"] = now_iso()
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/files/share")
async def vfs_share_file(request: Request):
    require_user(request)
    body = await request.json()
    item = next((f for f in STATE["files"] if f["id"] == body.get("id")), None)
    if not item:
        raise HTTPException(status_code=404, detail="Soubor nenalezen")
    if not item.get("share_token"):
        item["share_token"] = uuid.uuid4().hex[:10]
    save_state(STATE, sync_hf=True)
    return {"ok": True, "share_token": item["share_token"]}


@app.post("/api/files/delete")
async def vfs_delete(request: Request):
    require_user(request)
    body = await request.json()
    tid = body.get("id")
    STATE["files"] = [f for f in STATE["files"] if f["id"] != tid and f.get("parent_id") != tid]
    save_state(STATE, sync_hf=True)
    return {"ok": True}


def _stream_file_item(item: Dict[str, Any]):
    if "inline_content" in item and item["inline_content"] is not None:
        return Response(content=item["inline_content"], media_type=item.get("mime", "text/plain"))
    lp = item.get("local_path")
    if lp and os.path.exists(lp):
        return StreamingResponse(open(lp, "rb"), media_type=item.get("mime", "application/octet-stream"))
    if hf_hub_download and item.get("hf_path") and item.get("hf_repo"):
        dl = hf_hub_download(repo_id=item["hf_repo"], filename=item["hf_path"], repo_type=HF_REPO_TYPE, token=HF_TOKEN)
        return StreamingResponse(open(dl, "rb"), media_type=item.get("mime", "application/octet-stream"))
    raise HTTPException(status_code=404, detail="Obsah nenalezen")


@app.get("/api/files/raw/{file_id}")
def raw_file_route(file_id: str):
    item = next((f for f in STATE["files"] if f["id"] == file_id and f["type"] == "file"), None)
    if not item:
        raise HTTPException(status_code=404, detail="Soubor nenalezen")
    return _stream_file_item(item)


@app.get("/s/{share_token}")
def public_share_route(share_token: str):
    item = next((f for f in STATE["files"] if f["type"] == "file" and f.get("share_token") == share_token), None)
    if not item:
        return HTMLResponse("<h2>Sdílený odkaz neexistuje nebo vypršel.</h2>", status_code=404)
    return _stream_file_item(item)


@app.get("/p/{node_slug}/{slug}/", response_class=HTMLResponse)
@app.get("/p/{slug}/", response_class=HTMLResponse)
def live_html_route(slug: str, node_slug: Optional[str] = None):
    item = next((f for f in STATE["files"] if f["type"] == "file" and f.get("slug") == slug), None)
    if not item:
        return HTMLResponse(f"<h2>Stránka '{html.escape(slug)}' nebyla nalezena.</h2>", status_code=404)
    return HTMLResponse(item.get("inline_content", ""))


@app.post("/api/vault/verify-pin")
async def verify_pin_route(request: Request):
    user = require_user(request)
    body = await request.json()
    if str(body.get("pin", "")).strip() == str(user.get("pin", "1234")):
        return {"ok": True}
    raise HTTPException(status_code=403, detail="Chybný PIN")


# --- WEBDAV ENDPOINT PRO WINDOWS 11 PRŮZKUMNÍK ---
def _webdav_auth(request: Request) -> Dict[str, Any]:
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Basic "):
        try:
            decoded = base64.b64decode(auth.split(" ", 1)[1]).decode("utf-8")
            u, p = decoded.split(":", 1)
            matched = sb_authenticate(u, p)
            if matched:
                return matched
        except Exception:
            pass
    raise HTTPException(status_code=401, detail="WebDAV vyžaduje přihlášení", headers={"WWW-Authenticate": 'Basic realm="VaultGrid WebDAV"'})


@app.api_route("/webdav/{path:path}", methods=["OPTIONS", "PROPFIND", "GET", "PUT", "DELETE"])
async def webdav_handler(request: Request, path: str = ""):
    if request.method == "OPTIONS":
        return Response(status_code=200, headers={"DAV": "1, 2", "Allow": "OPTIONS, PROPFIND, GET, PUT, DELETE"})

    _webdav_auth(request)
    clean_name = urllib.parse.unquote(path).strip("/")

    if request.method == "PROPFIND":
        items = [f for f in STATE["files"] if f["type"] == "file"]
        responses_xml = [
            f"""<D:response><D:href>/webdav/</D:href><D:propstat><D:prop><D:resourcetype><D:collection/></D:resourcetype></D:prop><D:status>HTTP/1.1 200 OK</D:status></D:propstat></D:response>"""
        ]
        for f in items:
            href = "/webdav/" + urllib.parse.quote(f["name"])
            responses_xml.append(
                f"""<D:response><D:href>{href}</D:href><D:propstat><D:prop><D:getcontentlength>{int(f.get("size_bytes",0))}</D:getcontentlength><D:resourcetype/></D:prop><D:status>HTTP/1.1 200 OK</D:status></D:propstat></D:response>"""
            )
        xml_body = f"""<?xml version="1.0" encoding="utf-8"?><D:multistatus xmlns:D="DAV:">{''.join(responses_xml)}</D:multistatus>"""
        return Response(content=xml_body, status_code=207, media_type="application/xml")

    if request.method == "GET" and clean_name:
        item = next((f for f in STATE["files"] if f["type"] == "file" and f["name"] == clean_name), None)
        if not item:
            raise HTTPException(status_code=404)
        return _stream_file_item(item)

    if request.method == "PUT" and clean_name:
        raw = await request.body()
        fid = f"file_{uuid.uuid4().hex[:8]}"
        lp = os.path.join(LOCAL_BLOB_DIR, f"{fid}_{clean_name}")
        with open(lp, "wb") as fp:
            fp.write(raw)
        STATE["files"] = [f for f in STATE["files"] if f.get("name") != clean_name]
        STATE["files"].append({
            "id": fid,
            "name": clean_name,
            "type": "file",
            "mime": mimetypes.guess_type(clean_name)[0] or "application/octet-stream",
            "parent_id": None,
            "slug": clean_name.lower().rsplit(".", 1)[0],
            "acl": "private",
            "share_token": uuid.uuid4().hex[:10],
            "size_bytes": len(raw),
            "local_path": lp,
            "versions": [],
            "created_at": now_iso(),
            "updated_at": now_iso(),
        })
        save_state(STATE, sync_hf=True)
        return Response(status_code=201)

    if request.method == "DELETE" and clean_name:
        STATE["files"] = [f for f in STATE["files"] if f.get("name") != clean_name]
        save_state(STATE, sync_hf=True)
        return Response(status_code=204)

    return Response(status_code=200)


# --- UŽIVATELÉ (SUPABASE), ÚČET & OTA ---
@app.post("/api/users/create")
async def users_create_api(request: Request):
    u = require_user(request)
    if u.get("role") not in ("admin", "superadmin"):
        raise HTTPException(status_code=403, detail="Nedostatečná práva")
    body = await request.json()
    uname = (body.get("username") or "").strip()
    if not uname:
        raise HTTPException(status_code=400, detail="Chybí uživatelské jméno")
    sb_create_user(
        username=uname,
        display_name=(body.get("display_name") or uname).strip(),
        password=body.get("password") or "123456",
        role=body.get("role", "member"),
        email=body.get("email", ""),
    )
    return {"ok": True}


@app.post("/api/users/role")
async def users_role_api(request: Request):
    u = require_user(request)
    if u.get("role") not in ("admin", "superadmin"):
        raise HTTPException(status_code=403, detail="Nedostatečná práva")
    body = await request.json()
    uname = (body.get("username") or "").strip()
    role = body.get("role", "member")
    if supabase:
        try:
            supabase.table("users").update({"role": role}).eq("username", uname).execute()
        except Exception:
            pass
    for lu in STATE.get("local_users", []):
        if lu["username"] == uname:
            lu["role"] = role
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/account/update")
async def account_update_api(request: Request):
    user = require_user(request)
    body = await request.json()
    if body.get("language") in I18N:
        STATE["config"]["language"] = body["language"]
    if body.get("theme"):
        STATE["config"]["theme"] = body["theme"]
    if supabase:
        try:
            supabase.table("users").update({
                "display_name": body.get("display_name", user.get("display_name")),
                "pin": body.get("pin", user.get("pin", "1234")),
            }).eq("username", user["username"]).execute()
        except Exception:
            pass
    for lu in STATE.get("local_users", []):
        if lu["username"] == user["username"]:
            lu["display_name"] = body.get("display_name", lu["display_name"])
            lu["language"] = body.get("language", lu.get("language", "cs"))
            lu["theme"] = body.get("theme", lu.get("theme", "dark"))
            lu["pin"] = body.get("pin", lu.get("pin", "1234"))
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/account/factory-reset")
def factory_reset_route(request: Request):
    user = require_user(request)
    if user.get("role") not in ("admin", "superadmin"):
        raise HTTPException(status_code=403, detail="Pouze správce")
    STATE["config"]["setup_completed"] = False
    save_state(STATE, sync_hf=True)
    resp = JSONResponse({"ok": True})
    resp.delete_cookie("vg_session")
    return resp


@app.post("/api/ota/publish")
async def ota_publish_route(request: Request):
    user = require_user(request)
    if not (IS_MASTER_NODE or user.get("role") == "superadmin"):
        raise HTTPException(status_code=403, detail="Pouze Master SuperAdmin")
    body = await request.json()
    ver = body.get("version", "27.0.1-apex")
    log = body.get("changelog", "")
    STATE["config"]["ota_version"] = ver
    STATE["config"]["ota_notes"] = log
    STATE["ota_manifest"] = {"latest_version": ver, "changelog": log, "released_at": now_iso()}
    for nid, n in STATE.get("fleet_nodes", {}).items():
        if nid != "master":
            n["force_ota_sync"] = True
            n["ota_version"] = ver
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/ota/sync")
def ota_sync_route(request: Request):
    require_user(request)
    return {"ok": True, "ota_version": STATE["config"].get("ota_version")}


@app.post("/api/subscription/request-upgrade")
async def sub_upgrade_route(request: Request):
    require_user(request)
    body = await request.json()
    order = {
        "id": f"ord_{uuid.uuid4().hex[:6]}",
        "node_id": NODE_ID,
        "requested_plan": body.get("requested_plan", "pro"),
        "created_at": now_iso(),
    }
    if IS_MASTER_NODE:
        STATE.setdefault("fleet_orders", []).insert(0, order)
        save_state(STATE, sync_hf=True)
    else:
        m = (STATE["config"].get("fleet_master_url") or FLEET_MASTER_URL).strip().rstrip("/")
        if m:
            _post_json_quiet(f"{m}/api/fleet/orders", order)
    return {"ok": True}


# --- UNIFI FLEET CONTROL API ---
def _verify_fleet(request: Request) -> None:
    if FLEET_SYNC_TOKEN and request.headers.get("X-Fleet-Token", "") != FLEET_SYNC_TOKEN:
        raise HTTPException(status_code=401, detail="Neplatný FLEET_SYNC_TOKEN")


@app.post("/api/fleet/heartbeat")
async def fleet_hb(request: Request):
    _verify_fleet(request)
    body = await request.json()
    nid = (body.get("node_id") or "").strip().lower()
    nodes = STATE.setdefault("fleet_nodes", {})
    ex = nodes.get(nid, {})
    directive = {
        "plan": ex.get("plan") or body.get("plan", "free"),
        "quota_mb": ex.get("quota_mb") or body.get("quota_mb", 2048),
        "modules": ex.get("modules") or body.get("modules", []),
        "force_reset": bool(ex.get("force_reset", False)),
        "force_ota_sync": bool(ex.get("force_ota_sync", False)),
        "ota_version": STATE["config"].get("ota_version", "27.0.0-apex"),
    }
    body.update({
        "plan": directive["plan"],
        "quota_mb": directive["quota_mb"],
        "modules": directive["modules"],
        "force_reset": False,
        "force_ota_sync": False,
        "last_seen": now_iso(),
    })
    nodes[nid] = body
    save_state(STATE, sync_hf=False)
    return {"ok": True, "directive": directive}


@app.post("/api/fleet/orders")
async def fleet_orders_rx(request: Request):
    _verify_fleet(request)
    STATE.setdefault("fleet_orders", []).insert(0, await request.json())
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/fleet/error")
async def fleet_error_rx(request: Request):
    _verify_fleet(request)
    STATE.setdefault("fleet_errors", []).insert(0, await request.json())
    STATE["fleet_errors"] = STATE["fleet_errors"][:100]
    save_state(STATE, sync_hf=False)
    return {"ok": True}


@app.post("/api/fleet/nodes/provision")
async def fleet_provision(request: Request):
    u = require_user(request)
    if not (IS_MASTER_NODE or u.get("role") == "superadmin"):
        raise HTTPException(status_code=403)
    body = await request.json()
    nid = (body.get("node_id") or "novy-uzel").strip().lower()
    plan = body.get("plan", "free") if body.get("plan") in PLANS else "free"
    STATE.setdefault("fleet_nodes", {})[nid] = {
        "node_id": nid,
        "instance_name": body.get("instance_name") or f"VaultGrid ({nid})",
        "base_url": body.get("base_url") or f"https://{nid}.onrender.com",
        "plan": plan,
        "quota_mb": PLANS[plan]["quota_mb"],
        "modules": PLANS[plan]["modules"],
        "status": "setup_pending",
        "version": APP_VERSION,
        "ota_version": STATE["config"].get("ota_version", "27.0.0-apex"),
        "storage_used_mb": 0,
        "users_count": 0,
        "files_count": 0,
        "force_reset": False,
        "force_ota_sync": False,
        "last_seen": now_iso(),
    }
    save_state(STATE, sync_hf=True)
    master_url = PUBLIC_URL or "https://vault-grid.onrender.com"
    env_block = (
        f"NODE_ID={nid}\n"
        f"FLEET_MASTER_URL={master_url}\n"
        f"FLEET_SYNC_TOKEN={FLEET_SYNC_TOKEN}\n"
        f"SUPABASE_URL={SUPABASE_URL or '<tvuj_supabase_url>'}\n"
        f"SUPABASE_KEY={SUPABASE_KEY or '<tvuj_supabase_key>'}\n"
        f"HF_TOKEN={HF_TOKEN or '<tvuj_hf_token>'}\n"
        f"HF_REPO_ID={HF_REPO_ID}\n"
    )
    return {"ok": True, "env_block": env_block}


@app.post("/api/fleet/nodes/update")
async def fleet_node_upd(request: Request):
    u = require_user(request)
    if not (IS_MASTER_NODE or u.get("role") == "superadmin"):
        raise HTTPException(status_code=403)
    body = await request.json()
    nid = (body.get("node_id") or "").strip().lower()
    node = STATE.setdefault("fleet_nodes", {}).get(nid)
    if not node:
        raise HTTPException(status_code=404)
    plan = body.get("plan", node.get("plan", "free"))
    if plan in PLANS:
        node["plan"] = plan
        node["quota_mb"] = PLANS[plan]["quota_mb"]
        node["modules"] = PLANS[plan]["modules"]
    if body.get("force_reset"):
        node["force_reset"] = True
        node["status"] = "setup_pending"
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/fleet/orders/resolve")
async def fleet_order_res(request: Request):
    u = require_user(request)
    if not (IS_MASTER_NODE or u.get("role") == "superadmin"):
        raise HTTPException(status_code=403)
    body = await request.json()
    STATE["fleet_orders"] = [o for o in STATE.get("fleet_orders", []) if o.get("id") != body.get("order_id")]
    nid = body.get("node_id")
    plan = body.get("plan", "pro")
    if nid in STATE.get("fleet_nodes", {}) and plan in PLANS:
        STATE["fleet_nodes"][nid]["plan"] = plan
        STATE["fleet_nodes"][nid]["quota_mb"] = PLANS[plan]["quota_mb"]
        STATE["fleet_nodes"][nid]["modules"] = PLANS[plan]["modules"]
    save_state(STATE, sync_hf=True)
    return {"ok": True}