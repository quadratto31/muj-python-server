`python
import os
import json
import uuid
import time
import hmac
import html
import shutil
import base64
import hashlib
import mimetypes
import threading
import urllib.request
import urllib.parse
from datetime import datetime, date, timezone
from typing import Optional, Dict, Any, List

from fastapi import FastAPI, Request, Response, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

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
# 1. KONFIGURACE PROSTŘEDÍ & IZOLACE UZLŮ (NODE_ID)
# ==============================================================================
APP_VERSION = "29.1.0-APEX-ENTERPRISE"
OTA_VERSION_DEFAULT = "29.1.0-apex"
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
FLEET_SYNC_TOKEN = os.getenv("FLEET_SYNC_TOKEN", "vaultgrid-apex-platinum-sync").strip()

# Hlavní pojistný účet SuperAdmin pro Master uzel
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

# Supabase Primární Databáze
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
# 2. TARIFY, KVÓTY A LOKALIZACE (CS / EN / DE / SK)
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
        "welcome_sub": "Nakonfigurujte svou cloudovou pracovní stanici a databázové úložiště.",
        "next": "Pokračovat",
        "back": "Zpět",
        "finish_btn": "Spustit VaultGrid OS",
    },
    "en": {
        "lang_name": "English",
        "welcome_title": "Welcome to VaultGrid OS",
        "welcome_sub": "Configure your cloud workstation and database storage.",
        "next": "Continue",
        "back": "Back",
        "finish_btn": "Launch VaultGrid OS",
    },
    "de": {
        "lang_name": "Deutsch",
        "welcome_title": "Willkommen bei VaultGrid OS",
        "welcome_sub": "Konfigurieren Sie Ihre Cloud-Workstation.",
        "next": "Weiter",
        "back": "Zurück",
        "finish_btn": "VaultGrid OS starten",
    },
    "sk": {
        "lang_name": "Slovenčina",
        "welcome_title": "Vitajte vo VaultGrid OS",
        "welcome_sub": "Nakonfigurujte svoju cloudovú pracovnú stanicu.",
        "next": "Pokračovať",
        "back": "Späť",
        "finish_btn": "Spustiť VaultGrid OS",
    },
}

# ==============================================================================
# 3. KRYPTOGRAFIE, BEZPEČNÁ SERIALIZACE & SUPABASE + HUGGING FACE SYNC
# ==============================================================================
LOCAL_STATE_FILE = f"/tmp/vaultgrid_v29_{NODE_ID}.json"
LOCAL_BLOB_DIR = f"/tmp/vaultgrid_blobs_{NODE_ID}"
os.makedirs(LOCAL_BLOB_DIR, exist_ok=True)
BOOT_TS = time.time()
STATE_LOCK = threading.RLock()
COLD_HYDRATION_STATUS = {"completed": False, "restored": 0, "failed": 0, "last_run": None}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _json_default(o: Any) -> Any:
    if isinstance(o, (datetime, date)):
        return o.isoformat()
    if isinstance(o, uuid.UUID):
        return str(o)
    if isinstance(o, bytes):
        return base64.b64encode(o).decode("ascii")
    return str(o)


def safe_json_for_html(data: Any) -> str:
    raw = json.dumps(data, ensure_ascii=False, default=_json_default)
    return raw.replace("</", "<\\/").replace("<!--", "<\\!--")


def sha256_plain(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def sha256_salted(raw: str) -> str:
    return hashlib.sha256(f"vg_salt_{NODE_ID}:{raw}".encode("utf-8")).hexdigest()


def check_password_match(raw: str, stored: str) -> bool:
    if not stored:
        return False
    s_bytes = str(stored).strip().encode("utf-8")
    raw_bytes = raw.encode("utf-8")
    return (
        hmac.compare_digest(s_bytes, raw_bytes)
        or hmac.compare_digest(s_bytes, sha256_plain(raw).encode("utf-8"))
        or hmac.compare_digest(s_bytes, sha256_salted(raw).encode("utf-8"))
    )


def xor_seal_bytes(data: bytes, pin: str) -> bytes:
    key = hashlib.sha256(f"vg_vault_{NODE_ID}_{pin}".encode("utf-8")).digest()
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(data))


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
    if not hmac.compare_digest(sig.encode("utf-8"), expected.encode("utf-8")):
        return None
    return {"node_id": n_id, "username": user, "role": role}


# --- SUPABASE USER REPOSITORY (NULL-SAFE) ---
def _normalize_user_row(r: Dict[str, Any], table_name: str) -> Optional[Dict[str, Any]]:
    uname = str(r.get("username") or r.get("email") or r.get("login") or "").strip()
    if not uname:
        return None
    raw_role = str(r.get("role") or "").strip().lower()
    if IS_MASTER_NODE and uname.lower() == MASTER_ADMIN_USER.lower():
        role = "superadmin"
    elif raw_role in ("superadmin", "admin", "editor", "member"):
        role = raw_role
    else:
        role = "superadmin" if (IS_MASTER_NODE and uname.lower() == "admin") else "member"

    return {
        "id": str(r.get("id") or uuid.uuid4().hex[:8]),
        "username": uname,
        "display_name": str(r.get("display_name") or r.get("full_name") or r.get("name") or uname),
        "email": str(r.get("email") or f"{uname}@{NODE_ID}.vaultgrid"),
        "password_hash": str(r.get("password_hash") or r.get("password") or r.get("pass") or ""),
        "role": role,
        "pin": str(r.get("pin") or r.get("vault_pin") or "1234"),
        "language": str(r.get("language") or "cs"),
        "theme": str(r.get("theme") or "dark"),
        "node_id": str(r.get("node_id") or NODE_ID).strip().lower(),
        "source": f"supabase:{table_name}",
        "created_at": str(r.get("created_at") or now_iso()),
    }


def sb_list_users() -> List[Dict[str, Any]]:
    users: List[Dict[str, Any]] = []
    if supabase:
        for table_name in ("users", "profiles", "accounts"):
            try:
                res = supabase.table(table_name).select("*").limit(2000).execute()
                rows = res.data or []
                for r in rows:
                    row_node = str(r.get("node_id") or "").strip().lower()
                    if not IS_MASTER_NODE and row_node and row_node not in (NODE_ID, "global", "all"):
                        continue
                    norm = _normalize_user_row(r, table_name)
                    if norm and not any(
                        u["username"].lower() == norm["username"].lower() and u["node_id"] == norm["node_id"]
                        for u in users
                    ):
                        users.append(norm)
                if rows:
                    break
            except Exception:
                continue

    for lu in STATE.get("local_users", []):
        if not any(u["username"].lower() == lu["username"].lower() for u in users):
            safe_lu = dict(lu)
            safe_lu["role"] = str(safe_lu.get("role") or "member")
            safe_lu["display_name"] = str(safe_lu.get("display_name") or safe_lu["username"])
            safe_lu["source"] = "node_local"
            users.append(safe_lu)

    if IS_MASTER_NODE and not any(u["username"].lower() == MASTER_ADMIN_USER.lower() for u in users):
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

    if IS_MASTER_NODE and ident == MASTER_ADMIN_USER.lower() and hmac.compare_digest(password.encode("utf-8"), MASTER_ADMIN_PASS.encode("utf-8")):
        all_u = sb_list_users()
        found = next((u for u in all_u if u["username"].lower() == ident), None)
        if found:
            found["role"] = "superadmin"
            return found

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
                            return _normalize_user_row(r, table_name)
            except Exception:
                continue

    for lu in STATE.get("local_users", []):
        if ident in (lu["username"].lower(), lu.get("email", "").lower()):
            if check_password_match(password, lu.get("password_hash", "")):
                safe_lu = dict(lu)
                safe_lu["role"] = str(safe_lu.get("role") or "member")
                return safe_lu

    return None


def sb_create_user(
    username: str,
    display_name: str,
    password: str,
    role: str = "member",
    email: str = "",
    pin: str = "1234",
) -> Dict[str, Any]:
    pw_hash = sha256_plain(password)
    clean_email = email.strip() or f"{username}@{NODE_ID}.vaultgrid"
    clean_role = role if role in ("superadmin", "admin", "editor", "member") else "member"
    record = {
        "username": username,
        "display_name": display_name,
        "email": clean_email,
        "password_hash": pw_hash,
        "role": clean_role,
        "pin": pin,
        "language": STATE["config"].get("language", "cs"),
        "theme": STATE["config"].get("theme", "dark"),
        "node_id": NODE_ID,
        "created_at": now_iso(),
    }
    inserted_to_sb = False
    if supabase:
        for attempt in (
            lambda: supabase.table("users").upsert(record, on_conflict="node_id,username").execute(),
            lambda: supabase.table("users").insert(record).execute(),
            lambda: supabase.table("users").insert({k: v for k, v in record.items() if k not in ("node_id", "language", "theme")}).execute(),
            lambda: supabase.table("users").insert({"username": username, "email": clean_email, "password": pw_hash, "role": clean_role}).execute(),
        ):
            try:
                attempt()
                inserted_to_sb = True
                break
            except Exception:
                continue

    user_obj = {
        "id": f"u_{uuid.uuid4().hex[:8]}",
        **record,
        "source": "supabase:users" if inserted_to_sb else "node_local",
    }
    with STATE_LOCK:
        STATE.setdefault("local_users", [])
        STATE["local_users"] = [u for u in STATE["local_users"] if u["username"].lower() != username.lower()]
        STATE["local_users"].append(user_obj)
    save_state(STATE, sync_hf=True)
    return user_obj


# --- VÝCHOZÍ SYSTÉMOVÉ SLOŽKY A SOUBORY ---
def default_seed_files() -> List[Dict[str, Any]]:
    return [
        {
            "id": "fld_docs",
            "name": "Dokumenty & Projekty",
            "type": "folder",
            "parent_id": None,
            "locked": False,
            "encrypted": False,
            "trashed": False,
            "acl": "team",
            "allowed_users": [],
            "share_token": "",
            "size_bytes": 0,
            "versions": [],
            "created_at": now_iso(),
            "updated_at": now_iso(),
        },
        {
            "id": "fld_web",
            "name": "Webové aplikace (Live HTML)",
            "type": "folder",
            "parent_id": None,
            "locked": False,
            "encrypted": False,
            "trashed": False,
            "acl": "public",
            "allowed_users": [],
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
            "encrypted": True,
            "trashed": False,
            "acl": "private",
            "allowed_users": [],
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
            "locked": False,
            "encrypted": False,
            "trashed": False,
            "acl": "public",
            "allowed_users": [],
            "share_token": uuid.uuid4().hex[:10],
            "size_bytes": 620,
            "hf_repo": HF_STORAGE_POOL[0],
            "hf_path": "",
            "versions": [],
            "inline_content": f"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <title>{html.escape(DEFAULT_INSTANCE_NAME)} — Live Web</title>
  <link rel="stylesheet" href="style.css">
</head>
<body>
  <div class="glass-hero">
    <span class="badge">LIVE HOSTING • {html.escape(NODE_ID.upper())}</span>
    <h1>{html.escape(DEFAULT_INSTANCE_NAME)}</h1>
    <p>Produkční cloudová pracovní stanice VaultGrid OS v29.1 APEX Enterprise.</p>
  </div>
</body>
</html>""",
            "created_at": now_iso(),
            "updated_at": now_iso(),
        },
        {
            "id": "file_style_css",
            "name": "style.css",
            "type": "file",
            "mime": "text/css",
            "parent_id": None,
            "slug": f"{NODE_ID}-style",
            "locked": False,
            "encrypted": False,
            "trashed": False,
            "acl": "public",
            "allowed_users": [],
            "share_token": uuid.uuid4().hex[:10],
            "size_bytes": 430,
            "hf_repo": HF_STORAGE_POOL[0],
            "hf_path": "",
            "versions": [],
            "inline_content": """body { margin: 0; min-height: 100vh; display: grid; place-items: center; background: #040711; color: #f8fafc; font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", sans-serif; }
.glass-hero { background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.16); backdrop-filter: blur(30px); padding: 44px; border-radius: 28px; text-align: center; max-width: 580px; box-shadow: 0 28px 70px rgba(0,0,0,0.55); }
.badge { font-size: 11px; letter-spacing: 0.08em; padding: 5px 12px; border-radius: 99px; background: rgba(56,189,248,0.14); color: #38bdf8; border: 1px solid rgba(56,189,248,0.35); }
h1 { margin: 16px 0 10px; font-size: 32px; background: linear-gradient(135deg, #38bdf8, #a855f7); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }""",
            "created_at": now_iso(),
            "updated_at": now_iso(),
        },
    ]


def default_state() -> Dict[str, Any]:
    default_plan = "enterprise" if IS_MASTER_NODE else "free"
    sample_files = default_seed_files()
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
            "ota_version": OTA_VERSION_DEFAULT,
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
            "ota_version": OTA_VERSION_DEFAULT,
            "ota_notes": "VaultGrid OS v29.1 APEX Enterprise • Cold Start Sync + WebDAV HF + Supabase SQL",
            "created_at": now_iso(),
        },
        "local_users": [],
        "files": sample_files,
        "audit_logs": [
            {"id": "log_1", "actor": "system", "action": f"Inicializace jádra VaultGrid OS {APP_VERSION}", "at": now_iso()}
        ],
        "fleet_nodes": fleet_nodes,
        "fleet_orders": [],
        "fleet_errors": [],
        "ota_manifest": {
            "latest_version": OTA_VERSION_DEFAULT,
            "channel": "stable",
            "released_at": now_iso(),
            "changelog": f"Produkční jádro VaultGrid OS {APP_VERSION}",
        },
    }


def _hf_state_path() -> str:
    return f"tenants/{NODE_ID}/system_state.json"


def _sync_vfs_to_supabase(files: List[Dict[str, Any]]) -> None:
    if not supabase or not files:
        return
    rows = []
    for f in files:
        rows.append({
            "id": f["id"],
            "node_id": NODE_ID,
            "name": f["name"],
            "type": f["type"],
            "mime": f.get("mime", "application/octet-stream"),
            "parent_id": f.get("parent_id"),
            "slug": f.get("slug", ""),
            "acl": f.get("acl", "private"),
            "allowed_users": f.get("allowed_users", []),
            "share_token": f.get("share_token", ""),
            "locked": bool(f.get("locked", False)),
            "encrypted": bool(f.get("encrypted", False)),
            "trashed": bool(f.get("trashed", False)),
            "size_bytes": int(f.get("size_bytes", 0)),
            "hf_repo": f.get("hf_repo", ""),
            "hf_path": f.get("hf_path", ""),
            "updated_at": f.get("updated_at", now_iso()),
        })
    try:
        supabase.table("vfs_items").upsert(rows, on_conflict="id").execute()
    except Exception:
        for row in rows:
            try:
                supabase.table("vfs_items").upsert(row, on_conflict="id").execute()
            except Exception:
                continue


def _delete_vfs_from_supabase(item_ids: List[str]) -> None:
    if not supabase or not item_ids:
        return
    try:
        supabase.table("vfs_items").delete().in_("id", item_ids).execute()
    except Exception:
        for iid in item_ids:
            try:
                supabase.table("vfs_items").delete().eq("id", iid).execute()
            except Exception:
                continue


def _hydrate_state(data: Dict[str, Any]) -> Dict[str, Any]:
    data.setdefault("config", {})
    data["config"]["node_id"] = NODE_ID
    data["config"]["is_master"] = IS_MASTER_NODE
    if IS_MASTER_NODE:
        data["config"]["setup_completed"] = True
        data["config"]["plan"] = "enterprise"
        data["config"]["quota_mb"] = PLANS["enterprise"]["quota_mb"]
        data["config"]["modules"] = PLANS["enterprise"]["modules"]
        data["config"]["edition_tag"] = "APEX Enterprise OS"
    if not data.get("files"):
        data["files"] = default_seed_files()
    data.setdefault("audit_logs", [])
    data.setdefault("fleet_nodes", {})
    data.setdefault("fleet_orders", [])
    data.setdefault("fleet_errors", [])
    return data


def load_state() -> Dict[str, Any]:
    if os.path.exists(LOCAL_STATE_FILE):
        try:
            with open(LOCAL_STATE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict) and "config" in data:
                    return _hydrate_state(data)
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
                    hydrated = _hydrate_state(data)
                    with open(LOCAL_STATE_FILE, "w", encoding="utf-8") as lf:
                        json.dump(hydrated, lf, ensure_ascii=False, indent=2, default=_json_default)
                    return hydrated
        except Exception:
            pass

    st = default_state()
    save_state(st, sync_hf=True)
    return st


def save_state(state: Dict[str, Any], sync_hf: bool = True) -> None:
    with STATE_LOCK:
        _hydrate_state(state)
        try:
            with open(LOCAL_STATE_FILE, "w", encoding="utf-8") as f:
                json.dump(state, f, ensure_ascii=False, indent=2, default=_json_default)
        except Exception:
            pass
        files_snapshot = list(state.get("files", []))

    _sync_vfs_to_supabase(files_snapshot)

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


def _upload_blob_to_hf(local_path: str, fid: str, safe_name: str, file_idx: int = 0) -> Dict[str, str]:
    repo_target = HF_STORAGE_POOL[file_idx % len(HF_STORAGE_POOL)]
    hf_path = f"tenants/{NODE_ID}/files/{fid}_{safe_name}"
    if hf_api:
        try:
            hf_api.upload_file(
                path_or_fileobj=local_path,
                path_in_repo=hf_path,
                repo_id=repo_target,
                repo_type=HF_REPO_TYPE,
                commit_message=f"Upload {safe_name} ({NODE_ID})",
            )
            return {"hf_repo": repo_target, "hf_path": hf_path}
        except Exception as exc:
            report_error_to_fleet("hf_upload", str(exc))
    return {"hf_repo": "", "hf_path": ""}


def hydrate_missing_blobs() -> None:
    """Cold Start Sync: stáhne chybějící binární soubory z Hugging Face do /tmp."""
    if not (hf_hub_download and HF_TOKEN):
        COLD_HYDRATION_STATUS["completed"] = True
        COLD_HYDRATION_STATUS["last_run"] = now_iso()
        return

    restored = 0
    failed = 0
    with STATE_LOCK:
        candidates = [
            f for f in STATE.get("files", [])
            if f.get("type") == "file"
            and not f.get("trashed")
            and f.get("hf_path")
            and f.get("hf_repo")
            and "inline_content" not in f
        ]

    for item in candidates:
        safe_name = os.path.basename(item.get("name") or "file.bin")
        expected_lp = item.get("local_path") or os.path.join(LOCAL_BLOB_DIR, f"{item['id']}_{safe_name}")
        if os.path.exists(expected_lp):
            continue
        try:
            dl = hf_hub_download(
                repo_id=item["hf_repo"],
                filename=item["hf_path"],
                repo_type=HF_REPO_TYPE,
                token=HF_TOKEN,
            )
            os.makedirs(os.path.dirname(expected_lp), exist_ok=True)
            shutil.copy2(dl, expected_lp)
            item["local_path"] = expected_lp
            restored += 1
        except Exception:
            failed += 1

    COLD_HYDRATION_STATUS["completed"] = True
    COLD_HYDRATION_STATUS["restored"] = restored
    COLD_HYDRATION_STATUS["failed"] = failed
    COLD_HYDRATION_STATUS["last_run"] = now_iso()


def add_audit(actor: str, action: str) -> None:
    with STATE_LOCK:
        STATE.setdefault("audit_logs", []).insert(0, {
            "id": f"log_{uuid.uuid4().hex[:6]}",
            "actor": actor,
            "action": action,
            "at": now_iso(),
        })
        STATE["audit_logs"] = STATE["audit_logs"][:80]


def get_storage_used_bytes() -> int:
    return sum(
        int(f.get("size_bytes", 0))
        for f in STATE.get("files", [])
        if f.get("type") == "file" and not f.get("trashed")
    )


def _post_json_quiet(url: str, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(payload, default=_json_default).encode("utf-8"),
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
        with STATE_LOCK:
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
        "base_url": PUBLIC_URL or ("https://vault-grid.onrender.com" if IS_MASTER_NODE else ""),
        "plan": STATE["config"].get("plan", "enterprise" if IS_MASTER_NODE else "free"),
        "quota_mb": STATE["config"].get("quota_mb", 2048),
        "modules": STATE["config"].get("modules", []),
        "status": "online" if STATE["config"].get("setup_completed") else "setup_pending",
        "version": APP_VERSION,
        "ota_version": STATE["config"].get("ota_version", OTA_VERSION_DEFAULT),
        "storage_used_mb": used_mb,
        "users_count": users_count,
        "files_count": len([f for f in STATE.get("files", []) if not f.get("trashed")]),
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
            try:
                ord_res = supabase.table("fleet_orders").select("*").eq("status", "pending").order("created_at", desc=True).limit(50).execute()
                if ord_res.data is not None:
                    STATE["fleet_orders"] = ord_res.data
            except Exception:
                pass
            try:
                err_res = supabase.table("fleet_errors").select("*").order("created_at", desc=True).limit(50).execute()
                if err_res.data is not None:
                    STATE["fleet_errors"] = err_res.data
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
# 4. FASTAPI & AUTH HELPERS
# ==============================================================================
app = FastAPI(title=f"VaultGrid OS {APP_VERSION}", version=APP_VERSION)


def _startup_background_worker() -> None:
    try:
        hydrate_missing_blobs()
    except Exception:
        pass
    try:
        sync_with_fleet_master()
    except Exception:
        pass


@app.on_event("startup")
def on_startup():
    threading.Thread(target=_startup_background_worker, daemon=True).start()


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


def can_access_item(user: Dict[str, Any], item: Dict[str, Any]) -> bool:
    if user.get("role") in ("superadmin", "admin"):
        return True
    acl = item.get("acl", "private")
    if acl in ("public", "team"):
        return True
    allowed = [x.lower() for x in item.get("allowed_users", [])]
    return user.get("username", "").lower() in allowed


# ==============================================================================
# 5. KLASICKÝ OPENMEDIAVAULT + APPLE LIQUID GLASS CSS
# ==============================================================================
CLASSIC_OMV_GLASS_CSS = """
:root {
  --bg-base: #070b14;
  --bg-grad: #0d1526;
  --glass-sidebar: rgba(11, 17, 32, 0.84);
  --glass-card: rgba(16, 24, 44, 0.76);
  --glass-modal: rgba(14, 21, 38, 0.94);
  --glass-hover: rgba(255, 255, 255, 0.06);
  --glass-active: rgba(56, 189, 248, 0.16);
  --border: rgba(255, 255, 255, 0.1);
  --border-hi: rgba(56, 189, 248, 0.45);
  --text: #f1f5f9;
  --muted: #94a3b8;
  --accent: #38bdf8;
  --accent-2: #6366f1;
  --ok: #10b981;
  --warn: #f59e0b;
  --err: #ef4444;
}
[data-theme="light"] {
  --bg-base: #e2e8f0;
  --bg-grad: #f8fafc;
  --glass-sidebar: rgba(255, 255, 255, 0.88);
  --glass-card: rgba(255, 255, 255, 0.84);
  --glass-modal: rgba(255, 255, 255, 0.96);
  --glass-hover: rgba(15, 23, 42, 0.05);
  --glass-active: rgba(2, 132, 199, 0.12);
  --border: rgba(15, 23, 42, 0.1);
  --border-hi: rgba(2, 132, 199, 0.45);
  --text: #0f172a;
  --muted: #475569;
  --accent: #0284c7;
  --accent-2: #4f46e5;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", Roboto, sans-serif;
  color: var(--text);
  background:
    radial-gradient(circle at 12% 10%, rgba(56, 189, 248, 0.14), transparent 40%),
    radial-gradient(circle at 88% 85%, rgba(99, 102, 241, 0.14), transparent 45%),
    linear-gradient(160deg, var(--bg-base), var(--bg-grad));
  min-height: 100vh;
}
.panel {
  background: var(--glass-card);
  backdrop-filter: blur(26px) saturate(180%);
  -webkit-backdrop-filter: blur(26px) saturate(180%);
  border: 1px solid var(--border);
  border-radius: 18px;
  box-shadow: 0 18px 44px rgba(0, 0, 0, 0.36);
}
.btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 6px;
  padding: 8px 13px; border-radius: 10px; border: 1px solid var(--border);
  background: var(--glass-hover); color: var(--text); font-size: 12.5px; font-weight: 500;
  cursor: pointer; text-decoration: none; transition: 0.15s;
}
.btn:hover { border-color: var(--border-hi); background: rgba(255,255,255,0.1); }
.btn-primary {
  background: linear-gradient(135deg, var(--accent), var(--accent-2));
  border: none; color: #fff; font-weight: 600;
}
.btn-danger { background: rgba(239, 68, 68, 0.14); border-color: rgba(239, 68, 68, 0.35); color: #fca5a5; }
.input, select, textarea {
  width: 100%; padding: 9px 12px; border-radius: 10px;
  border: 1px solid var(--border); background: rgba(0, 0, 0, 0.28);
  color: var(--text); font-size: 13px; outline: none;
}
[data-theme="light"] .input, [data-theme="light"] select, [data-theme="light"] textarea { background: #fff; }
.input:focus, select:focus, textarea:focus { border-color: var(--accent); }
.pill {
  display: inline-flex; align-items: center; gap: 5px; padding: 3px 9px; border-radius: 99px;
  font-size: 11px; font-weight: 600; border: 1px solid var(--border); background: rgba(255,255,255,0.05);
}
.pill-ok { color: #34d399; border-color: rgba(16, 185, 129, 0.35); background: rgba(16, 185, 129, 0.1); }
.pill-accent { color: var(--accent); border-color: var(--border-hi); background: rgba(56, 189, 248, 0.1); }
.pill-warn { color: #fbbf24; border-color: rgba(245, 158, 11, 0.35); background: rgba(245, 158, 11, 0.1); }
.mono { font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }
.toast-stack { position: fixed; bottom: 20px; right: 20px; z-index: 3000; display: flex; flex-direction: column; gap: 8px; }
.toast-item {
  padding: 12px 15px; border-radius: 12px; background: var(--glass-modal); border: 1px solid var(--border-hi);
  box-shadow: 0 14px 34px rgba(0,0,0,0.45); font-size: 13px; display: flex; align-items: center; gap: 12px;
}
"""

# ==============================================================================
# 6. OOBE FIRST-BOOT WIZARD (/setup)
# ==============================================================================
SETUP_WIZARD_HTML = """<!DOCTYPE html>
<html lang="cs" data-theme="dark">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>VaultGrid OS — Průvodce nastavením</title>
  <style>__CSS__
    body { display: flex; align-items: center; justify-content: center; padding: 24px; }
    .wizard { width: 100%; max-width: 760px; padding: 36px; }
    .progress { display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px; margin-bottom: 24px; }
    .bar { height: 5px; border-radius: 99px; background: rgba(255,255,255,0.1); }
    .bar.on { background: linear-gradient(90deg, var(--accent), var(--accent-2)); }
    .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin: 14px 0; }
    .sel-card { padding: 15px; border-radius: 14px; border: 1px solid var(--border); background: rgba(255,255,255,0.03); cursor: pointer; }
    .sel-card.active { border-color: var(--accent); background: var(--glass-active); }
    .step { display: none; }
    .step.active { display: block; }
    .field { margin-bottom: 13px; }
    .field label { display: block; font-size: 12px; color: var(--muted); margin-bottom: 5px; }
  </style>
</head>
<body>
  <div class="panel wizard">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:16px;">
      <span class="pill pill-accent">VaultGrid OS v29.1 • Průvodce nastavením</span>
      <span class="pill mono">NODE: __NODE_ID__</span>
    </div>
    <div class="progress">
      <div class="bar on" id="b1"></div><div class="bar" id="b2"></div><div class="bar" id="b3"></div><div class="bar" id="b4"></div><div class="bar" id="b5"></div>
    </div>

    <div class="step active" id="s1">
      <h1 id="w-title" style="margin:0 0 6px; font-size:24px;">Vítejte ve VaultGrid OS</h1>
      <p id="w-sub" style="margin:0 0 16px; color:var(--muted); font-size:13.5px;">Zvolte výchozí jazyk systému a pracovní stanice.</p>
      <div class="grid-2">
        <div class="sel-card active" data-lang="cs" onclick="pickLang('cs')"><strong>Čeština</strong><div style="font-size:12px; color:var(--muted);">Česká republika (CS)</div></div>
        <div class="sel-card" data-lang="en" onclick="pickLang('en')"><strong>English</strong><div style="font-size:12px; color:var(--muted);">International (EN)</div></div>
        <div class="sel-card" data-lang="de" onclick="pickLang('de')"><strong>Deutsch</strong><div style="font-size:12px; color:var(--muted);">Deutschland / AT (DE)</div></div>
        <div class="sel-card" data-lang="sk" onclick="pickLang('sk')"><strong>Slovenčina</strong><div style="font-size:12px; color:var(--muted);">Slovenská republika (SK)</div></div>
      </div>
    </div>

    <div class="step" id="s2">
      <h2 style="margin:0 0 6px;">Identita cloudové instance</h2>
      <div class="field"><label>Název instance</label><input class="input" id="c-name" value="__DEFAULT_NAME__"></div>
      <div class="field"><label>Podtitul / Edice</label><input class="input" id="c-ed" value="__DEFAULT_EDITION__"></div>
      <div class="field"><label>Motiv</label>
        <select id="c-theme" onchange="document.documentElement.setAttribute('data-theme', this.value)">
          <option value="dark">Liquid Dark</option>
          <option value="light">Frosted Light</option>
        </select>
      </div>
    </div>

    <div class="step" id="s3">
      <h2 style="margin:0 0 6px;">Tarif a propojení s UniFi Fleet Control</h2>
      <div class="grid-2">
        <div class="sel-card active" data-plan="free" onclick="pickPlan('free')"><strong>Starter Free</strong><div style="font-size:12px; color:var(--accent);">2 GB • 10 uživatelů</div></div>
        <div class="sel-card" data-plan="pro" onclick="pickPlan('pro')"><strong>Pro Workstation</strong><div style="font-size:12px; color:var(--accent);">50 GB • WebDAV + PIN Vault</div></div>
        <div class="sel-card" data-plan="nxt_school" onclick="pickPlan('nxt_school')"><strong>NXT School Edition</strong><div style="font-size:12px; color:var(--accent);">500 GB • Školní licence</div></div>
        <div class="sel-card" data-plan="enterprise" onclick="pickPlan('enterprise')"><strong>Enterprise APEX</strong><div style="font-size:12px; color:var(--accent);">2 TB • Plná výbava</div></div>
      </div>
      <div class="field"><label>URL centrálního Fleet Control serveru</label><input class="input" id="c-master" value="__FLEET_MASTER__" placeholder="https://vault-grid.onrender.com"></div>
    </div>

    <div class="step" id="s4">
      <h2 style="margin:0 0 6px;">Účet správce instance (Supabase)</h2>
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
      <h2 style="margin:0 0 6px;">Souhrn nastavení</h2>
      <div id="sum" style="padding:16px; border-radius:12px; background:rgba(255,255,255,0.04); border:1px solid var(--border); line-height:1.8; font-size:13px;"></div>
    </div>

    <div id="wiz-err" style="display:none; margin-top:14px; padding:10px; border-radius:10px; background:rgba(239,68,68,0.14); border:1px solid rgba(239,68,68,0.35); color:#fca5a5; font-size:12.5px;"></div>

    <div style="display:flex; justify-content:space-between; align-items:center; margin-top:22px; padding-top:16px; border-top:1px solid var(--border);">
      <button class="btn" id="btn-back" onclick="nav(-1)" style="visibility:hidden;">Zpět</button>
      <span style="font-size:12px; color:var(--muted);">Krok <span id="step-idx">1</span> / 5</span>
      <button class="btn btn-primary" id="btn-next" onclick="nav(1)">Pokračovat</button>
    </div>
  </div>
  <script>
    const DICT = __I18N_JSON__;
    let step = 1, lang = 'cs', plan = 'free';
    function esc(s) {
      return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    }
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
          <div><strong>Instance:</strong> ${esc(document.getElementById('c-name').value)}</div>
          <div><strong>Tarif:</strong> ${esc(plan.toUpperCase())}</div>
          <div><strong>Správce:</strong> ${esc(document.getElementById('u-login').value)}</div>
        `;
      }
    }
    async function submitSetup() {
      const errBox = document.getElementById('wiz-err');
      errBox.style.display = 'none';
      const btn = document.getElementById('btn-next');
      btn.disabled = true;
      try {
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
        if (r.ok) {
          window.location.href = '/';
        } else {
          errBox.textContent = 'Nepodařilo se uložit nastavení instance.';
          errBox.style.display = 'block';
        }
      } catch (e) {
        errBox.textContent = 'Chyba spojení se serverem.';
        errBox.style.display = 'block';
      } finally {
        btn.disabled = false;
      }
    }
  </script>
</body>
</html>
"""

# ==============================================================================
# 7. LOGIN SCREEN
# ==============================================================================
LOGIN_HTML = """<!DOCTYPE html>
<html lang="cs" data-theme="__THEME__">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>__BRAND_MAIN__ — Přihlášení</title>
  <style>__CSS__
    body { display: flex; align-items: center; justify-content: center; padding: 20px; }
    .auth-box { width: 100%; max-width: 420px; padding: 34px; }
    .field { margin-bottom: 15px; }
    .field label { display: block; font-size: 12px; color: var(--muted); margin-bottom: 5px; }
  </style>
</head>
<body>
  <div class="panel auth-box">
    <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:22px;">
      <div>
        <div style="font-size:21px; font-weight:700;">__BRAND_MAIN__</div>
        <div style="font-size:12px; color:var(--muted); margin-top:2px;">__BRAND_SUB__ • <span class="mono">__NODE_ID__</span></div>
      </div>
      <span class="pill pill-ok">SUPABASE AUTH</span>
    </div>
    <div id="err" style="display:none; padding:10px; border-radius:10px; background:rgba(239,68,68,0.14); border:1px solid rgba(239,68,68,0.35); color:#fca5a5; font-size:12.5px; margin-bottom:14px;"></div>
    <form onsubmit="login(event)">
      <div class="field">
        <label>Uživatelské jméno nebo e-mail</label>
        <input class="input" id="u" autocomplete="username" required placeholder="admin">
      </div>
      <div class="field">
        <label>Heslo</label>
        <input class="input" type="password" id="p" autocomplete="current-password" required placeholder="••••••••">
      </div>
      <button class="btn btn-primary" type="submit" style="width:100%; padding:11px; margin-top:4px;">Přihlásit se do VaultGrid OS</button>
    </form>
  </div>
  <script>
    async function login(e) {
      e.preventDefault();
      const el = document.getElementById('err');
      el.style.display = 'none';
      try {
        const r = await fetch('/api/auth/login', {
          method: 'POST', headers: {'Content-Type':'application/json'},
          body: JSON.stringify({ username: document.getElementById('u').value, password: document.getElementById('p').value })
        });
        if (r.ok) {
          window.location.href = '/';
        } else {
          el.style.display = 'block';
          el.textContent = 'Neplatné přihlašovací údaje v databázi Supabase.';
        }
      } catch (err) {
        el.style.display = 'block';
        el.textContent = 'Chyba spojení se serverem.';
      }
    }
  </script>
</body>
</html>
"""

# ==============================================================================
# 8. HLAVNÍ WORKSTATION UI (KLASICKÝ OMV + LIQUID GLASS DESKTOP + INSPEKTOR)
# ==============================================================================
WORKSTATION_HTML = """<!DOCTYPE html>
<html lang="cs" data-theme="__THEME__">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>__BRAND_MAIN__ — VaultGrid OS v29.1 APEX</title>
  <style>__CSS__
    .app-layout { display: grid; grid-template-columns: 265px 1fr; min-height: 100vh; gap: 14px; padding: 14px; }
    @media (max-width: 960px) { .app-layout { grid-template-columns: 1fr; } }

    .sidebar {
      background: var(--glass-sidebar); backdrop-filter: blur(28px);
      border: 1px solid var(--border); border-radius: 18px; padding: 18px;
      display: flex; flex-direction: column; justify-content: space-between;
    }
    .sec-title {
      font-size: 10.5px; text-transform: uppercase; letter-spacing: 0.08em;
      color: var(--muted); margin: 14px 0 6px 8px; font-weight: 700;
    }
    .nav-btn {
      display: flex; align-items: center; gap: 10px; padding: 9px 11px; border-radius: 11px;
      color: var(--muted); font-size: 13px; font-weight: 500; cursor: pointer;
      transition: 0.14s; margin-bottom: 3px; border: 1px solid transparent;
    }
    .nav-btn:hover { background: var(--glass-hover); color: var(--text); }
    .nav-btn.active { background: var(--glass-active); color: var(--text); border-color: var(--border-hi); font-weight: 600; }
    .nav-btn svg { width: 16px; height: 16px; stroke: currentColor; fill: none; stroke-width: 1.9; flex-shrink: 0; }
    .tree-node {
      display: flex; align-items: center; gap: 6px; padding: 5px 9px; border-radius: 8px;
      font-size: 12.5px; color: var(--muted); cursor: pointer;
    }
    .tree-node:hover, .tree-node.active { background: var(--glass-hover); color: var(--text); }

    .main-col { display: flex; flex-direction: column; gap: 14px; min-width: 0; }
    .topbar {
      display: flex; align-items: center; justify-content: space-between; gap: 12px;
      padding: 12px 18px; flex-wrap: wrap;
    }
    .workspace { padding: 20px; flex: 1; }
    .view { display: none; }
    .view.active { display: block; }

    /* OMV DASHBOARD WIDGETS */
    .kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(215px, 1fr)); gap: 14px; margin-bottom: 18px; }
    .kpi-card {
      padding: 16px; border-radius: 15px; border: 1px solid var(--border);
      background: rgba(255,255,255,0.03);
    }
    .kpi-val { font-size: 22px; font-weight: 700; margin: 6px 0 4px; }
    .dash-split { display: grid; grid-template-columns: 1.2fr 1fr; gap: 16px; }
    @media (max-width: 1024px) { .dash-split { grid-template-columns: 1fr; } }

    /* DUAL-PANE FILE MANAGER + INSPECTOR */
    .fm-split { display: grid; grid-template-columns: 1fr 290px; gap: 16px; margin-top: 14px; }
    @media (max-width: 1120px) { .fm-split { grid-template-columns: 1fr; } }
    .vfs-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap: 12px; }
    .vfs-card {
      position: relative; padding: 14px; border-radius: 14px; border: 1px solid var(--border);
      background: rgba(255, 255, 255, 0.03); cursor: pointer; transition: 0.15s;
    }
    .vfs-card:hover, .vfs-card.inspected { border-color: var(--border-hi); background: rgba(56, 189, 248, 0.09); }
    .vfs-card.selected { border-color: var(--accent); background: rgba(56, 189, 248, 0.16); }
    .vfs-chk { position: absolute; top: 12px; left: 12px; width: 15px; height: 15px; accent-color: var(--accent); }
    .inspector-box {
      padding: 16px; border-radius: 15px; border: 1px solid var(--border);
      background: rgba(255,255,255,0.025); height: fit-content;
    }

    .batch-bar {
      display: none; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
      padding: 10px 14px; border-radius: 12px; margin-top: 12px;
      background: var(--glass-active); border: 1px solid var(--border-hi);
    }
    .batch-bar.show { display: flex; }

    .drop-area {
      border: 1.5px dashed var(--border); border-radius: 12px; padding: 11px;
      text-align: center; color: var(--muted); font-size: 12px; margin-top: 12px;
    }
    .drop-area.over { border-color: var(--accent); background: var(--glass-active); color: var(--text); }

    /* STUDIO */
    .tab-bar { display: flex; gap: 6px; overflow-x: auto; padding-bottom: 8px; margin-top: 12px; border-bottom: 1px solid var(--border); }
    .ed-tab {
      display: inline-flex; align-items: center; gap: 7px; padding: 6px 12px; border-radius: 9px;
      font-size: 12px; background: rgba(255,255,255,0.04); border: 1px solid var(--border);
      color: var(--muted); cursor: pointer; white-space: nowrap;
    }
    .ed-tab.active { background: var(--glass-active); color: var(--text); border-color: var(--border-hi); font-weight: 600; }
    .studio-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; height: 500px; margin-top: 12px; }
    @media (max-width: 980px) { .studio-grid { grid-template-columns: 1fr; height: auto; } }
    .editor-box { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 13px; height: 100%; resize: none; line-height: 1.5; }
    .preview-wrap { display: flex; justify-content: center; background: rgba(0,0,0,0.22); border-radius: 10px; border: 1px solid var(--border); overflow: hidden; }
    .preview-box { width: 100%; height: 100%; border: none; background: #fff; }

    /* TERMINAL */
    .terminal-box {
      background: #02050c; border: 1px solid var(--border); border-radius: 14px;
      padding: 15px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 13px;
      color: #38bdf8; height: 410px; overflow-y: auto; line-height: 1.6; white-space: pre-wrap;
    }

    .meter { height: 6px; border-radius: 99px; background: rgba(255,255,255,0.09); overflow: hidden; margin: 7px 0; }
    .meter-bar { height: 100%; background: linear-gradient(90deg, var(--accent), var(--accent-2)); }

    .modal-bg {
      position: fixed; inset: 0; background: rgba(2, 6, 15, 0.72); backdrop-filter: blur(12px);
      display: none; align-items: center; justify-content: center; z-index: 2000; padding: 20px;
    }
    .modal-bg.open { display: flex; }
    .modal-card { width: 100%; max-width: 560px; padding: 24px; max-height: 90vh; overflow-y: auto; background: var(--glass-modal); }
    .pin-pad { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; max-width: 250px; margin: 14px auto 0; }
    .pin-key { padding: 13px; border-radius: 12px; border: 1px solid var(--border); background: rgba(255,255,255,0.05); font-size: 18px; font-weight: 600; cursor: pointer; text-align: center; }
    .pin-key:hover { border-color: var(--accent); background: var(--glass-active); }

    .ctx-menu {
      position: fixed; z-index: 2500; min-width: 195px; padding: 6px; border-radius: 13px;
      background: var(--glass-modal); border: 1px solid var(--border-hi); box-shadow: 0 18px 44px rgba(0,0,0,0.55);
      display: none; flex-direction: column; gap: 2px;
    }
    .ctx-menu.open { display: flex; }
    .ctx-item { padding: 8px 11px; border-radius: 8px; font-size: 12.5px; cursor: pointer; }
    .ctx-item:hover { background: var(--glass-active); }

    table { width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 10px; }
    th, td { text-align: left; padding: 10px 11px; border-bottom: 1px solid var(--border); }
    th { color: var(--muted); font-weight: 600; font-size: 11px; text-transform: uppercase; letter-spacing: 0.04em; }
  </style>
</head>
<body onclick="closeCtxMenu()">
  <div class="app-layout">
    <!-- LEVÝ PANEL (OPENMEDIAVAULT + MACOS LIQUID GLASS) -->
    <aside class="sidebar">
      <div>
        <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:14px;">
          <div>
            <div id="ui-brand" style="font-weight:700; font-size:16.5px;">__BRAND_MAIN__</div>
            <div id="ui-sub" style="font-size:11px; color:var(--muted);">__BRAND_SUB__</div>
          </div>
          <span class="pill pill-accent mono" id="ui-node">__NODE_ID__</span>
        </div>

        <div class="sec-title">Systém & Přehled</div>
        <div class="nav-btn active" data-v="dashboard" onclick="goView('dashboard')">
          <svg viewBox="0 0 24 24"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/></svg>
          <span>Dashboard (Přehled)</span>
        </div>
        <div class="nav-btn" data-v="fleet" onclick="goView('fleet')" id="nav-fleet" style="display:none;">
          <svg viewBox="0 0 24 24"><rect x="2" y="2" width="20" height="8" rx="2"/><rect x="2" y="14" width="20" height="8" rx="2"/><line x1="6" y1="6" x2="6.01" y2="6"/><line x1="6" y1="18" x2="6.01" y2="18"/></svg>
          <span>UniFi Fleet Control</span>
        </div>

        <div class="sec-title">Úložiště & VFS</div>
        <div class="nav-btn" data-v="files" onclick="goView('files')">
          <svg viewBox="0 0 24 24"><path d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z"/></svg>
          <span>Správce souborů (VFS)</span>
        </div>
        <div class="nav-btn" data-v="studio" onclick="goView('studio')">
          <svg viewBox="0 0 24 24"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>
          <span>Code & Live Web Studio</span>
        </div>
        <div class="nav-btn" data-v="trash" onclick="goView('trash')">
          <svg viewBox="0 0 24 24"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 01-2 2H8a2 2 0 01-2-2L5 6"/></svg>
          <span>Koš obnovení</span>
          <span class="pill" id="trash-badge" style="margin-left:auto;">0</span>
        </div>

        <div class="sec-title">Správa & Nástroje</div>
        <div class="nav-btn" data-v="users" onclick="goView('users')">
          <svg viewBox="0 0 24 24"><path d="M17 21v-2a4 4 0 00-4-4H5a4 4 0 00-4 4v2"/><circle cx="9" cy="7" r="4"/></svg>
          <span>Uživatelé (Supabase)</span>
        </div>
        <div class="nav-btn" data-v="terminal" onclick="goView('terminal')">
          <svg viewBox="0 0 24 24"><polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/></svg>
          <span>Root Konzole</span>
        </div>
        <div class="nav-btn" data-v="plans" onclick="goView('plans')">
          <svg viewBox="0 0 24 24"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/></svg>
          <span>Tarify & Kvóty</span>
        </div>
        <div class="nav-btn" data-v="settings" onclick="goView('settings')">
          <svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 00.33 1.82l.06.06a2 2 0 010 2.83 2 2 0 01-2.83 0l-.06-.06a1.65 1.65 0 00-1.82-.33 1.65 1.65 0 00-1 1.51V21a2 2 0 01-4 0v-.09A1.65 1.65 0 009 19.4a1.65 1.65 0 00-1.82.33l-.06.06a2 2 0 01-2.83-2.83l.06-.06a1.65 1.65 0 00.33-1.82 1.65 1.65 0 00-1.51-1H3a2 2 0 010-4h.09A1.65 1.65 0 004.6 9a1.65 1.65 0 00-.33-1.82l-.06-.06a2 2 0 012.83-2.83l.06.06a1.65 1.65 0 001.82.33H9a1.65 1.65 0 001-1.51V3a2 2 0 014 0v.09a1.65 1.65 0 001 1.51 1.65 1.65 0 001.82-.33l.06-.06a2 2 0 012.83 2.83l-.06.06a1.65 1.65 0 00-.33 1.82V9a1.65 1.65 0 001.51 1H21a2 2 0 010 4h-.09a1.65 1.65 0 00-1.51 1z"/></svg>
          <span>Nastavení & OTA</span>
        </div>

        <div class="sec-title">Strom adresářů</div>
        <div id="folder-tree" style="max-height:150px; overflow-y:auto;"></div>
      </div>

      <div style="margin-top:14px;">
        <div style="padding:12px; border-radius:12px; background:rgba(255,255,255,0.035); border:1px solid var(--border); margin-bottom:10px;">
          <div style="display:flex; justify-content:space-between; font-size:11.5px;">
            <span style="color:var(--muted);">Využitá kapacita</span>
            <strong id="ui-quota">0 MB</strong>
          </div>
          <div class="meter"><div class="meter-bar" id="ui-meter" style="width:4%;"></div></div>
          <div style="display:flex; justify-content:space-between; font-size:10.5px; color:var(--muted);">
            <span>DB: <strong id="ui-sb-status" style="color:var(--ok);">ONLINE</strong></span>
            <span>Tarif: <strong id="ui-plan">ENTERPRISE</strong></span>
          </div>
        </div>
        <button class="btn" style="width:100%;" onclick="logout()">Odhlásit se</button>
      </div>
    </aside>

    <!-- PRAVÁ ČÁST: HORNÍ LIŠTA + PRACOVNÍ PLOCHA -->
    <div class="main-col">
      <header class="panel topbar">
        <div style="flex:1; min-width:220px; display:flex; gap:8px;">
          <input class="input" id="vfs-search" oninput="if(document.getElementById('v-files').classList.contains('active')) renderVfs()" placeholder="Hledat soubory, složky nebo příkazy (Ctrl + K)...">
          <button class="btn" onclick="openSpotlight()">Ctrl+K</button>
        </div>
        <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
          <span class="pill pill-ok" id="ui-user-pill">SuperAdmin</span>
          <button class="btn" onclick="openWebDavModal()">Síťový disk (WebDAV)</button>
        </div>
      </header>

      <main class="panel workspace">
        <!-- 0. DASHBOARD (KLASICKÝ OMV SYSTEM MONITOR) -->
        <section class="view active" id="v-dashboard">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:16px;">
            <div>
              <h2 style="margin:0; font-size:20px;">Systémový přehled — VaultGrid OS</h2>
              <div style="font-size:12px; color:var(--muted);">Centrální stav úložiště, databáze Supabase, Hugging Face poolu a aktivních démonů.</div>
            </div>
            <div style="display:flex; gap:8px;">
              <button class="btn" onclick="goView('files')">Otevřít správce souborů</button>
              <button class="btn btn-primary" onclick="goView('studio')">Otevřít Live Web Studio</button>
            </div>
          </div>

          <div class="kpi-grid">
            <div class="kpi-card">
              <div style="font-size:11.5px; color:var(--muted);">Využité úložiště</div>
              <div class="kpi-val" id="dash-storage">0 MB</div>
              <div style="font-size:11.5px; color:var(--accent);" id="dash-quota-sub">Kvóta tarifu</div>
            </div>
            <div class="kpi-card">
              <div style="font-size:11.5px; color:var(--muted);">Uživatelé v Supabase</div>
              <div class="kpi-val" id="dash-users">0</div>
              <div style="font-size:11.5px; color:var(--ok);" id="dash-sb-sub">Tabulka users připojena</div>
            </div>
            <div class="kpi-card">
              <div style="font-size:11.5px; color:var(--muted);">Položky ve VFS</div>
              <div class="kpi-val" id="dash-files">0</div>
              <div style="font-size:11.5px; color:var(--muted);">Složky, weby a soubory</div>
            </div>
            <div class="kpi-card">
              <div style="font-size:11.5px; color:var(--muted);">Uzel & Jádro OTA</div>
              <div class="kpi-val mono" style="font-size:18px;" id="dash-node">master</div>
              <div style="font-size:11.5px; color:var(--accent);" id="dash-ota">v29.1.0-apex</div>
            </div>
          </div>

          <div class="dash-split">
            <div class="kpi-card">
              <h3 style="margin:0 0 10px; font-size:15px;">Systémové služby (OpenMediaVault Daemons)</h3>
              <table>
                <thead><tr><th>Služba</th><th>Endpoint / Zdroj</th><th>Stav</th></tr></thead>
                <tbody>
                  <tr><td><strong>Supabase Auth & DB</strong></td><td class="mono" style="font-size:11.5px;">users / vfs_items</td><td><span class="pill pill-ok" id="svc-sb">BĚŽÍ</span></td></tr>
                  <tr><td><strong>Hugging Face Storage</strong></td><td class="mono" style="font-size:11.5px;" id="svc-hf-repo">dataset</td><td><span class="pill pill-ok" id="svc-hf">PŘIPOJENO</span></td></tr>
                  <tr><td><strong>Cold Start Blob Sync</strong></td><td class="mono" style="font-size:11.5px;">/tmp/vaultgrid_blobs</td><td><span class="pill pill-ok" id="svc-cold">SYNCHRONIZOVÁNO</span></td></tr>
                  <tr><td><strong>WebDAV Server (Win11)</strong></td><td class="mono" style="font-size:11.5px;">/webdav/</td><td><span class="pill pill-ok">AKTIVNÍ</span></td></tr>
                  <tr><td><strong>Live HTML Hosting</strong></td><td class="mono" style="font-size:11.5px;">/p/{slug}/</td><td><span class="pill pill-ok">AKTIVNÍ</span></td></tr>
                  <tr><td><strong>UniFi Fleet Control</strong></td><td class="mono" style="font-size:11.5px;">/api/fleet/heartbeat</td><td><span class="pill pill-accent" id="svc-fleet">MASTER NOC</span></td></tr>
                </tbody>
              </table>
            </div>

            <div class="kpi-card">
              <h3 style="margin:0 0 10px; font-size:15px;">Poslední události & Audit Log</h3>
              <div id="dash-audit" style="max-height:260px; overflow-y:auto; font-size:12px; color:var(--muted);"></div>
            </div>
          </div>
        </section>

        <!-- 1. SPRÁVCE SOUBORŮ (VFS + INSPEKTOR + BATCH + PIN + ACL + SHARE) -->
        <section class="view" id="v-files">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
            <div>
              <h2 style="margin:0; font-size:20px;">Správce souborů (VaultGrid VFS)</h2>
              <div id="vfs-crumb" style="font-size:12px; color:var(--muted); margin-top:3px;">/ (Kořenový adresář)</div>
            </div>
            <div style="display:flex; gap:7px; flex-wrap:wrap;">
              <button class="btn" id="btn-vfs-up" onclick="vfsGoUp()" style="display:none;">O úroveň výš</button>
              <button class="btn" onclick="toggleViewMode()" id="btn-view-mode">Zobrazení: Mřížka</button>
              <button class="btn" onclick="openNewFolderModal()">+ Nová složka</button>
              <button class="btn" onclick="openNewFileModal()">+ Nový soubor</button>
              <label class="btn btn-primary" style="cursor:pointer;">
                Nahrát soubory
                <input type="file" multiple style="display:none;" onchange="uploadFiles(this.files)">
              </label>
            </div>
          </div>

          <div class="batch-bar" id="batch-bar">
            <span style="font-size:12.5px;"><strong id="batch-count">0</strong> vybraných položek</span>
            <div style="display:flex; gap:7px; flex-wrap:wrap;">
              <button class="btn" onclick="batchSetAcl('public')">Public</button>
              <button class="btn" onclick="batchSetAcl('private')">Private</button>
              <button class="btn" onclick="openBatchMoveModal()">Přesunout</button>
              <button class="btn btn-danger" onclick="batchTrash()">Do koše</button>
              <button class="btn" onclick="clearSelection()">Zrušit</button>
            </div>
          </div>

          <div class="drop-area" id="drop-area">
            Přetáhněte sem soubory z počítače nebo klikněte pravým tlačítkem na položku pro ACL, sdílení a PIN trezor (<span class="mono">tenants/__NODE_ID__/</span>)
          </div>

          <div class="fm-split">
            <div id="vfs-container"></div>
            <div class="inspector-box" id="vfs-inspector">
              <div style="font-size:12px; color:var(--muted);">Klikněte na soubor pro zobrazení detailů, oprávnění ACL a veřejného odkazu.</div>
            </div>
          </div>
        </section>

        <!-- 2. KOŠ OBNOVENÍ -->
        <section class="view" id="v-trash">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:14px;">
            <div>
              <h2 style="margin:0; font-size:20px;">Koš obnovení</h2>
              <div style="font-size:12px; color:var(--muted);">Smazané položky lze obnovit zpět do VFS nebo trvale odstranit.</div>
            </div>
            <button class="btn btn-danger" onclick="emptyTrash()">Vysypat koš</button>
          </div>
          <div class="vfs-grid" id="trash-grid"></div>
        </section>

        <!-- 3. MULTI-TAB CODE & LIVE WEB STUDIO -->
        <section class="view" id="v-studio">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
            <div>
              <h2 style="margin:0; font-size:20px;">Code & Live Web Studio</h2>
              <div style="font-size:12px; color:var(--muted);">Multi-tab editor s historií verzí a okamžitým živým hostingem.</div>
            </div>
            <div style="display:flex; gap:7px; align-items:center; flex-wrap:wrap;">
              <select id="studio-sel" style="width:185px;" onchange="openStudioTab(this.value)"></select>
              <select id="preview-vp" style="width:125px;" onchange="setPreviewWidth(this.value)">
                <option value="100%">Desktop</option>
                <option value="768px">Tablet</option>
                <option value="390px">Mobil</option>
              </select>
              <button class="btn" onclick="showVersionsModal()">Revize</button>
              <button class="btn btn-primary" onclick="saveStudio()">Uložit & Publikovat</button>
              <a class="btn" id="studio-url" href="#" target="_blank">Živý web</a>
            </div>
          </div>
          <div class="tab-bar" id="studio-tabs"></div>
          <div class="studio-grid">
            <textarea class="input editor-box" id="studio-code" oninput="onStudioEdit()"></textarea>
            <div class="preview-wrap"><iframe class="preview-box" id="studio-frame"></iframe></div>
          </div>
        </section>

        <!-- 4. ROOT KONZOLE -->
        <section class="view" id="v-terminal">
          <h2 style="margin:0 0 6px; font-size:20px;">Root Command Konzole</h2>
          <p style="margin:0 0 12px; font-size:12.5px; color:var(--muted);">Plnohodnotný terminál (šipky nahoru/dolů pro historii příkazů, napište <span class="mono">help</span>).</p>
          <div class="terminal-box" id="cli-out">VaultGrid OS v29.1 APEX Enterprise Shell [NODE: __NODE_ID__]&#10;Napište 'help' pro přehled všech systémových příkazů.&#10;&#10;</div>
          <div style="display:flex; gap:8px; margin-top:10px;">
            <input class="input mono" id="cli-in" placeholder="root@vaultgrid:~# ls" onkeydown="cliKey(event)">
            <button class="btn btn-primary" onclick="runCli()">Spustit</button>
          </div>
        </section>

        <!-- 5. UŽIVATELÉ ZE SUPABASE -->
        <section class="view" id="v-users">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
            <div>
              <h2 style="margin:0; font-size:20px;">Správa uživatelů a rolí (Supabase)</h2>
              <div style="font-size:12px; color:var(--muted);">Účty načtené přímo z databáze Supabase (<span id="users-count-lbl">0</span> účtů).</div>
            </div>
            <button class="btn btn-primary" onclick="openAddUserModal()">+ Nový uživatel v Supabase</button>
          </div>
          <div style="overflow-x:auto;">
            <table>
              <thead><tr><th>Uživatel</th><th>E-mail</th><th>Role</th><th>Zdroj</th><th>Změna role</th></tr></thead>
              <tbody id="users-tbody"></tbody>
            </table>
          </div>
        </section>

        <!-- 6. TARIFY A KVÓTY -->
        <section class="view" id="v-plans">
          <h2 style="margin:0 0 14px; font-size:20px;">Předplatné, kvóty a aktivní moduly</h2>
          <div class="kpi-grid" id="plans-grid"></div>
        </section>

        <!-- 7. UNIFI FLEET CONTROL -->
        <section class="view" id="v-fleet">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
            <div>
              <h2 style="margin:0; font-size:20px;">UniFi Fleet Control — Centrální správa flotily</h2>
              <div style="font-size:12px; color:var(--muted);">Monitoring připojených serverů, vzdálené řízení tarifů, OTA aktualizací a Error Radar.</div>
            </div>
            <div style="display:flex; gap:8px;">
              <button class="btn" onclick="openOtaModal()">Vydat OTA aktualizaci</button>
              <button class="btn btn-primary" onclick="openProvisionModal()">+ Nasadit nový server</button>
            </div>
          </div>
          <div class="kpi-grid" id="fleet-grid" style="margin-top:14px;"></div>
          <div class="dash-split" style="margin-top:16px;">
            <div class="kpi-card">
              <h4 style="margin:0 0 8px;">Objednávky změny tarifu</h4>
              <div id="fleet-orders" style="font-size:12.5px; color:var(--muted);">Žádné nevyřízené požadavky.</div>
            </div>
            <div class="kpi-card">
              <h4 style="margin:0 0 8px;">Error Radar (Telemetrie chyb)</h4>
              <div id="fleet-errors" style="font-size:12.5px; color:var(--muted);">Systém běží bez chyb.</div>
            </div>
          </div>
        </section>

        <!-- 8. NASTAVENÍ & OTA -->
        <section class="view" id="v-settings">
          <h2 style="margin:0 0 14px; font-size:20px;">Nastavení účtu, OTA jádro a obnova</h2>
          <div class="kpi-grid">
            <div class="kpi-card">
              <h3 style="margin:0 0 12px; font-size:15px;">Osobní předvolby</h3>
              <div style="margin-bottom:10px;"><label style="font-size:12px; color:var(--muted);">Zobrazované jméno</label><input class="input" id="set-name"></div>
              <div style="margin-bottom:10px;"><label style="font-size:12px; color:var(--muted);">Jazyk</label>
                <select id="set-lang"><option value="cs">Čeština</option><option value="en">English</option><option value="de">Deutsch</option><option value="sk">Slovenčina</option></select>
              </div>
              <div style="margin-bottom:10px;"><label style="font-size:12px; color:var(--muted);">Motiv</label>
                <select id="set-theme"><option value="dark">Liquid Dark</option><option value="light">Frosted Light</option></select>
              </div>
              <div style="margin-bottom:14px;"><label style="font-size:12px; color:var(--muted);">4-místný PIN trezoru</label><input class="input" id="set-pin" maxlength="4"></div>
              <button class="btn btn-primary" onclick="saveProfile()">Uložit nastavení</button>
            </div>
            <div class="kpi-card">
              <h3 style="margin:0 0 10px; font-size:15px;">OTA Jádro & Průvodce nastavením</h3>
              <p style="font-size:13px; color:var(--muted); line-height:1.6;">
                Verze jádra: <strong id="ota-ver-lbl" class="mono">29.1.0-apex</strong><br>
                Poznámky: <span id="ota-notes-lbl">-</span>
              </p>
              <div style="display:flex; gap:8px; flex-wrap:wrap; margin-top:12px;">
                <button class="btn btn-primary" onclick="syncOta()">Zkontrolovat OTA</button>
                <button class="btn btn-danger" onclick="openResetConfirmModal()">Spustit průvodce (/setup)</button>
              </div>
            </div>
          </div>
        </section>
      </main>
    </div>
  </div>

  <!-- MODAL, CONTEXT MENU & TOAST -->
  <div class="modal-bg" id="modal-bg" onclick="if(event.target===this) closeModal()">
    <div class="panel modal-card" id="modal-body"></div>
  </div>
  <div class="ctx-menu" id="ctx-menu"></div>
  <div class="toast-stack" id="toast-stack"></div>

  <script>
    let BOOT = __BOOTSTRAP_JSON__;
    let curFolder = null;
    let unlocked = new Set();
    let selectedIds = new Set();
    let inspectedId = null;
    let listMode = false;
    let openTabs = [];
    let activeTabId = null;
    let tabBuffers = {};
    let cliHistory = [];
    let cliHistIdx = -1;

    function esc(s) {
      return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    }

    function toast(msg, isErr = false) {
      const stack = document.getElementById('toast-stack');
      const el = document.createElement('div');
      el.className = 'toast-item';
      el.style.borderColor = isErr ? 'rgba(239,68,68,0.5)' : 'var(--border-hi)';
      el.innerHTML = `<span>${esc(msg)}</span><span style="cursor:pointer; opacity:0.65;" onclick="this.parentElement.remove()">✕</span>`;
      stack.appendChild(el);
      setTimeout(() => { if (el.parentElement) el.remove(); }, 3600);
    }

    function renderAll() {
      try {
        const c = BOOT.config || {};
        const u = BOOT.user || {};
        const roleStr = String(u.role || 'member').toUpperCase();
        const planStr = String(c.plan || 'enterprise').toUpperCase();
        const dispName = String(u.display_name || u.username || 'Admin');

        document.documentElement.setAttribute('data-theme', u.theme || c.theme || 'dark');
        document.getElementById('ui-brand').textContent = c.instance_name || 'VaultGrid Cloud';
        document.getElementById('ui-sub').textContent = c.edition_tag || 'APEX Enterprise OS';
        document.getElementById('ui-node').textContent = c.node_id || 'master';
        document.getElementById('ui-user-pill').textContent = `${dispName} • ${roleStr}`;
        document.getElementById('ui-plan').textContent = planStr;
        document.getElementById('ui-sb-status').textContent = BOOT.supabase_connected ? 'ONLINE' : 'FALLBACK';

        const usedMb = ((BOOT.storage_used_bytes || 0) / (1024 * 1024)).toFixed(2);
        const qMb = c.quota_mb || 2048;
        document.getElementById('ui-quota').textContent = `${usedMb} / ${qMb} MB`;
        document.getElementById('ui-meter').style.width = Math.min(100, Math.max(3, (usedMb / qMb) * 100)) + '%';

        // Dashboard KPIs
        document.getElementById('dash-storage').textContent = `${usedMb} MB`;
        document.getElementById('dash-quota-sub').textContent = `Kvóta: ${Math.round(qMb / 1024)} GB (${planStr})`;
        document.getElementById('dash-users').textContent = (BOOT.users || []).length;
        document.getElementById('dash-sb-sub').textContent = BOOT.supabase_connected ? 'Supabase připojena' : 'Lokální režim';
        const activeFiles = (BOOT.files || []).filter(f => !f.trashed);
        document.getElementById('dash-files').textContent = activeFiles.length;
        document.getElementById('dash-node').textContent = c.node_id || 'master';
        document.getElementById('dash-ota').textContent = `v${c.ota_version || '29.1.0-apex'}`;

        document.getElementById('svc-sb').textContent = BOOT.supabase_connected ? 'BĚŽÍ' : 'FALLBACK';
        document.getElementById('svc-hf-repo').textContent = BOOT.hf_repo || 'dataset';
        document.getElementById('svc-hf').textContent = BOOT.hf_connected ? 'PŘIPOJENO' : 'CACHE';
        const cold = BOOT.cold_hydration || {};
        document.getElementById('svc-cold').textContent = cold.completed ? `OK (${cold.restored || 0} obnoveno)` : 'PROBÍHÁ';
        document.getElementById('svc-fleet').textContent = c.is_master ? 'MASTER NOC' : 'CLIENT NODE';

        const trashedCount = (BOOT.files || []).filter(f => f.trashed).length;
        document.getElementById('trash-badge').textContent = trashedCount;

        if (c.is_master || roleStr === 'SUPERADMIN') {
          document.getElementById('nav-fleet').style.display = 'flex';
        }

        document.getElementById('set-name').value = dispName;
        document.getElementById('set-lang').value = u.language || c.language || 'cs';
        document.getElementById('set-theme').value = u.theme || c.theme || 'dark';
        document.getElementById('set-pin').value = u.pin || '1234';
        document.getElementById('ota-ver-lbl').textContent = c.ota_version || '29.1.0-apex';
        document.getElementById('ota-notes-lbl').textContent = c.ota_notes || '';

        renderFolderTree();
        renderVfs();
        renderInspector();
        renderTrash();
        renderStudioList();
        renderUsersTable();
        renderPlans();
        renderFleet();
        renderAudit();
      } catch (err) {
        console.error('Render error:', err);
        toast('Chyba vykreslení: ' + err.message, true);
      }
    }

    function goView(v) {
      document.querySelectorAll('.nav-btn').forEach(b => b.classList.toggle('active', b.dataset.v === v));
      document.querySelectorAll('.view').forEach(s => s.classList.toggle('active', s.id === 'v-' + v));
    }

    // --- STROM SLOŽEK ---
    function renderFolderTree() {
      const box = document.getElementById('folder-tree');
      const dirs = (BOOT.files || []).filter(f => f.type === 'folder' && !f.trashed);
      let html = `<div class="tree-node ${curFolder===null?'active':''}" onclick="jumpFolder(null)">/ (Kořenový adresář)</div>`;
      function buildLevel(pid, depth) {
        dirs.filter(d => (d.parent_id || null) === pid).forEach(d => {
          html += `<div class="tree-node ${curFolder===d.id?'active':''}" style="padding-left:${9 + depth*13}px;" onclick="openVfsItem('${esc(d.id)}')">📁 ${esc(d.name)}</div>`;
          buildLevel(d.id, depth + 1);
        });
      }
      buildLevel(null, 1);
      box.innerHTML = html;
    }

    function jumpFolder(fid) {
      curFolder = fid;
      goView('files');
      updateCrumb();
      renderFolderTree();
      renderVfs();
    }

    function updateCrumb() {
      document.getElementById('btn-vfs-up').style.display = curFolder ? 'inline-flex' : 'none';
      if (!curFolder) {
        document.getElementById('vfs-crumb').textContent = '/ (Kořenový adresář)';
        return;
      }
      const chain = [];
      let ptr = (BOOT.files || []).find(f => f.id === curFolder);
      while (ptr) {
        chain.unshift(ptr.name);
        ptr = ptr.parent_id ? (BOOT.files || []).find(f => f.id === ptr.parent_id) : null;
      }
      document.getElementById('vfs-crumb').textContent = '/ ' + chain.join(' / ') + ' /';
    }

    function vfsGoUp() {
      const cur = (BOOT.files || []).find(f => f.id === curFolder);
      curFolder = cur ? (cur.parent_id || null) : null;
      updateCrumb();
      renderFolderTree();
      renderVfs();
    }

    function toggleViewMode() {
      listMode = !listMode;
      document.getElementById('btn-view-mode').textContent = listMode ? 'Zobrazení: Seznam' : 'Zobrazení: Mřížka';
      renderVfs();
    }

    // --- VFS RENDER & INSPECTOR ---
    function renderVfs() {
      const box = document.getElementById('vfs-container');
      const q = (document.getElementById('vfs-search').value || '').trim().toLowerCase();
      const items = (BOOT.files || []).filter(f => !f.trashed && (q ? f.name.toLowerCase().includes(q) : (f.parent_id || null) === curFolder));

      const bar = document.getElementById('batch-bar');
      document.getElementById('batch-count').textContent = selectedIds.size;
      bar.classList.toggle('show', selectedIds.size > 0);

      if (!items.length) {
        box.innerHTML = `<div style="text-align:center; padding:34px; color:var(--muted); font-size:13px; border:1px solid var(--border); border-radius:14px;">Tento adresář je prázdný. Nahrajte soubory nebo vytvořte novou složku.</div>`;
        return;
      }

      if (listMode) {
        box.innerHTML = `
          <table>
            <thead><tr><th style="width:28px;"></th><th>Název</th><th>ACL</th><th>Velikost</th><th>Akce</th></tr></thead>
            <tbody>
              ${items.map(it => `
                <tr onclick="selectInspect('${esc(it.id)}')" ondblclick="openVfsItem('${esc(it.id)}')" oncontextmenu="showCtxMenu(event, '${esc(it.id)}')" style="cursor:pointer;">
                  <td onclick="event.stopPropagation()"><input type="checkbox" ${selectedIds.has(it.id)?'checked':''} onclick="toggleSelect(event, '${esc(it.id)}')"></td>
                  <td><strong>${it.type==='folder'?'📁 ':'📄 '}${esc(it.name)}</strong></td>
                  <td><span class="pill">${esc(String(it.acl||'private').toUpperCase())}</span></td>
                  <td>${it.type==='folder'?'-':Math.max(1, Math.round((it.size_bytes||0)/1024))+' KB'}</td>
                  <td onclick="event.stopPropagation()">
                    <button class="btn" style="padding:3px 8px; font-size:11px;" onclick="openVfsItem('${esc(it.id)}')">Otevřít</button>
                  </td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        `;
        return;
      }

      box.innerHTML = `<div class="vfs-grid">${items.map(it => {
        const isDir = it.type === 'folder';
        const sel = selectedIds.has(it.id);
        const insp = inspectedId === it.id;
        const badge = isDir
          ? (it.locked ? '<span class="pill pill-warn">PIN LOCK</span>' : '<span class="pill">SLOŽKA</span>')
          : `<span class="pill">${esc(String(it.acl||'private').toUpperCase())}</span>`;
        const sizeTxt = isDir ? 'Adresář' : `${Math.max(1, Math.round((it.size_bytes||0)/1024))} KB`;
        return `
          <div class="vfs-card ${sel?'selected':''} ${insp?'inspected':''}" onclick="selectInspect('${esc(it.id)}')" ondblclick="openVfsItem('${esc(it.id)}')" oncontextmenu="showCtxMenu(event, '${esc(it.id)}')">
            <input type="checkbox" class="vfs-chk" ${sel?'checked':''} onclick="toggleSelect(event, '${esc(it.id)}')">
            <div style="display:flex; justify-content:space-between; align-items:center; margin:16px 0 8px;">
              <strong style="font-size:13.5px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${isDir ? '📁 ' : '📄 '}${esc(it.name)}</strong>
              ${badge}
            </div>
            <div style="font-size:11.5px; color:var(--muted);">${sizeTxt}</div>
            <div style="display:flex; gap:5px; margin-top:11px; flex-wrap:wrap;" onclick="event.stopPropagation()">
              <button class="btn" style="padding:4px 8px; font-size:11px;" onclick="openVfsItem('${esc(it.id)}')">Otevřít</button>
              ${!isDir ? `<button class="btn" style="padding:4px 8px; font-size:11px;" onclick="shareFile('${esc(it.id)}')">Sdílet</button>` : ''}
              <button class="btn" style="padding:4px 8px; font-size:11px;" onclick="openAclModal('${esc(it.id)}')">ACL</button>
            </div>
          </div>
        `;
      }).join('')}</div>`;
    }

    function selectInspect(id) {
      inspectedId = id;
      renderVfs();
      renderInspector();
    }

    function renderInspector() {
      const box = document.getElementById('vfs-inspector');
      const it = (BOOT.files || []).find(f => f.id === inspectedId && !f.trashed);
      if (!it) {
        box.innerHTML = `<div style="font-size:12.5px; color:var(--muted); line-height:1.6;"><strong>Inspektor vlastností</strong><br>Klikněte na libovolnou složku nebo soubor pro detailní informace, sdílení a oprávnění ACL. Dvojklikem položku otevřete.</div>`;
        return;
      }
      const isDir = it.type === 'folder';
      const shareUrl = it.share_token ? `${window.location.origin}/s/${it.share_token}` : '';
      const liveUrl = (!isDir && it.slug) ? `${window.location.origin}/p/${BOOT.config.node_id}/${it.slug}/` : '';
      box.innerHTML = `
        <div style="font-size:11px; text-transform:uppercase; letter-spacing:0.06em; color:var(--accent); font-weight:700;">Inspektor položky</div>
        <h3 style="margin:6px 0 10px; font-size:15px; word-break:break-all;">${esc(it.name)}</h3>
        <div style="font-size:12px; color:var(--muted); line-height:1.8;">
          <div>Typ: <strong style="color:var(--text);">${isDir ? 'Složka' : esc(it.mime || 'Soubor')}</strong></div>
          <div>ACL: <strong style="color:var(--text);">${esc(String(it.acl||'private').toUpperCase())}</strong></div>
          <div>Velikost: <strong style="color:var(--text);">${isDir ? '-' : (it.size_bytes||0) + ' B'}</strong></div>
          <div>PIN zámek: <strong style="color:var(--text);">${it.locked ? 'Ano' : 'Ne'}</strong></div>
          <div>HF záloha: <strong style="color:var(--text);">${it.hf_path ? 'Ano' : (it.inline_content !== undefined ? 'Inline DB' : 'Lokální')}</strong></div>
        </div>
        <div style="display:grid; gap:7px; margin-top:14px;">
          <button class="btn btn-primary" onclick="openVfsItem('${esc(it.id)}')">Otevřít</button>
          <button class="btn" onclick="openAclModal('${esc(it.id)}')">Nastavit ACL & Zámek</button>
          <button class="btn" onclick="openRenameModal('${esc(it.id)}')">Přejmenovat</button>
          ${!isDir ? `<button class="btn" onclick="shareFile('${esc(it.id)}')">Vygenerovat odkaz /s/</button>` : ''}
          ${liveUrl && it.name.endsWith('.html') ? `<a class="btn" href="${esc(liveUrl)}" target="_blank">Otevřít živý web</a>` : ''}
          <button class="btn btn-danger" onclick="trashItem('${esc(it.id)}')">Přesunout do koše</button>
        </div>
        ${shareUrl ? `<div style="margin-top:12px;"><label style="font-size:11px; color:var(--muted);">Veřejný odkaz:</label><input class="input mono" style="font-size:11px; margin-top:4px;" value="${esc(shareUrl)}" readonly onclick="this.select(); navigator.clipboard.writeText(this.value); toast('Odkaz zkopírován.');"></div>` : ''}
      `;
    }

    function toggleSelect(e, id) {
      e.stopPropagation();
      if (selectedIds.has(id)) selectedIds.delete(id);
      else selectedIds.add(id);
      renderVfs();
    }
    function clearSelection() { selectedIds.clear(); renderVfs(); }

    async function batchSetAcl(acl) {
      await fetch('/api/files/batch', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ ids: Array.from(selectedIds), action: 'acl', acl })
      });
      clearSelection();
      toast('ACL oprávnění aktualizováno.');
      await reloadBoot();
    }
    async function batchTrash() {
      await fetch('/api/files/batch', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ ids: Array.from(selectedIds), action: 'trash' })
      });
      clearSelection();
      toast('Položky přesunuty do koše.');
      await reloadBoot();
    }
    function openBatchMoveModal() {
      const dirs = (BOOT.files || []).filter(f => f.type === 'folder' && !f.trashed && !selectedIds.has(f.id));
      openModal(`
        <h3 style="margin:0 0 10px;">Přesunout ${selectedIds.size} položek do složky</h3>
        <select id="bm-target" style="margin-bottom:14px;">
          <option value="">/ (Kořenový adresář)</option>
          ${dirs.map(d => `<option value="${esc(d.id)}">${esc(d.name)}</option>`).join('')}
        </select>
        <button class="btn btn-primary" onclick="submitBatchMove()">Přesunout</button>
      `);
    }
    async function submitBatchMove() {
      const target = document.getElementById('bm-target').value || null;
      await fetch('/api/files/batch', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ ids: Array.from(selectedIds), action: 'move', target_id: target })
      });
      closeModal();
      clearSelection();
      toast('Položky přesunuty.');
      await reloadBoot();
    }

    function openPinKeypadModal(onSuccess) {
      let pinVal = '';
      openModal(`
        <h3 style="margin:0 0 6px; text-align:center;">Šifrovaný trezor VaultGrid</h3>
        <p style="margin:0 0 12px; text-align:center; font-size:12.5px; color:var(--muted);">Zadejte 4-místný bezpečnostní PIN (výchozí 1234)</p>
        <div id="pin-dots" style="text-align:center; font-size:24px; letter-spacing:10px; height:32px; color:var(--accent);">○ ○ ○ ○</div>
        <div class="pin-pad">
          ${[1,2,3,4,5,6,7,8,9,'C',0,'OK'].map(k => `<div class="pin-key" onclick="pressPin('${k}')">${k}</div>`).join('')}
        </div>
      `);
      window.pressPin = async (k) => {
        if (k === 'C') pinVal = '';
        else if (k === 'OK' || pinVal.length === 3) {
          if (k !== 'OK') pinVal += k;
          const r = await fetch('/api/vault/verify-pin', {
            method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ pin: pinVal })
          });
          if (r.ok) {
            closeModal();
            onSuccess();
          } else {
            pinVal = '';
            toast('Chybný 4-místný PIN.', true);
          }
        } else if (pinVal.length < 4) {
          pinVal += k;
        }
        const dots = document.getElementById('pin-dots');
        if (dots) dots.textContent = Array.from({length:4}, (_,i) => i < pinVal.length ? '●' : '○').join(' ');
      };
    }

    async function openVfsItem(id) {
      const it = (BOOT.files || []).find(f => f.id === id);
      if (!it) return;
      if (it.locked && !unlocked.has(it.id)) {
        openPinKeypadModal(() => {
          unlocked.add(it.id);
          openVfsItem(id);
        });
        return;
      }
      if (it.type === 'folder') {
        curFolder = it.id;
        goView('files');
        updateCrumb();
        renderFolderTree();
        renderVfs();
      } else if (it.name.match(/\.(html|htm|css|js|py|md|txt|json)$/i)) {
        goView('studio');
        openStudioTab(it.id);
      } else {
        previewMedia(it.id);
      }
    }

    function showCtxMenu(e, id) {
      e.preventDefault();
      e.stopPropagation();
      const it = (BOOT.files || []).find(f => f.id === id);
      if (!it) return;
      const menu = document.getElementById('ctx-menu');
      menu.innerHTML = `
        <div class="ctx-item" onclick="openVfsItem('${esc(id)}')">Otevřít položku</div>
        ${it.type==='file' ? `<div class="ctx-item" onclick="shareFile('${esc(id)}')">Veřejný odkaz (/s/...)</div>` : ''}
        <div class="ctx-item" onclick="openAclModal('${esc(id)}')">ACL & Zabezpečení</div>
        <div class="ctx-item" onclick="openRenameModal('${esc(id)}')">Přejmenovat</div>
        <div class="ctx-item" style="color:#fca5a5;" onclick="trashItem('${esc(id)}')">Přesunout do koše</div>
      `;
      menu.style.left = Math.min(window.innerWidth - 210, e.clientX) + 'px';
      menu.style.top = Math.min(window.innerHeight - 190, e.clientY) + 'px';
      menu.classList.add('open');
    }
    function closeCtxMenu() { document.getElementById('ctx-menu').classList.remove('open'); }

    function openNewFolderModal() {
      openModal(`
        <h3 style="margin:0 0 12px;">Nová složka ve VFS</h3>
        <div style="margin-bottom:10px;"><label style="font-size:12px;">Název složky</label><input class="input" id="nf-name" placeholder="Např. Projekty 2026"></div>
        <label style="display:flex; align-items:center; gap:8px; font-size:13px; margin-bottom:16px; cursor:pointer;">
          <input type="checkbox" id="nf-lock"> Uzamknout 4-místným PINem a šifrovat obsah
        </label>
        <button class="btn btn-primary" onclick="submitNewFolder()">Vytvořit složku</button>
      `);
    }
    async function submitNewFolder() {
      const name = document.getElementById('nf-name').value.trim();
      if (!name) return;
      await fetch('/api/files/folder', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ name, parent_id: curFolder, locked: document.getElementById('nf-lock').checked })
      });
      closeModal();
      toast('Složka vytvořena.');
      await reloadBoot();
    }

    function openNewFileModal() {
      openModal(`
        <h3 style="margin:0 0 12px;">Nový soubor / živá webová stránka</h3>
        <div style="margin-bottom:12px;"><label style="font-size:12px;">Název souboru (např. web.html, script.py, poznamky.md)</label><input class="input" id="nc-name" value="projekt.html"></div>
        <button class="btn btn-primary" onclick="submitNewFile()">Vytvořit a otevřít ve Studiu</button>
      `);
    }
    async function submitNewFile() {
      const name = document.getElementById('nc-name').value.trim();
      if (!name) return;
      const r = await fetch('/api/files/create', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ name, parent_id: curFolder, content: name.endsWith('.html') ? '<h1>VaultGrid Live Page</h1>' : '' })
      });
      const d = await r.json();
      closeModal();
      toast('Soubor vytvořen.');
      await reloadBoot();
      if (d.id) { goView('studio'); openStudioTab(d.id); }
    }

    function openRenameModal(id) {
      const it = (BOOT.files || []).find(f => f.id === id);
      if (!it) return;
      openModal(`
        <h3 style="margin:0 0 12px;">Přejmenovat položku</h3>
        <input class="input" id="rn-name" value="${esc(it.name)}" style="margin-bottom:14px;">
        <button class="btn btn-primary" onclick="submitRename('${esc(id)}')">Uložit název</button>
      `);
    }
    async function submitRename(id) {
      await fetch('/api/files/rename', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ id, name: document.getElementById('rn-name').value })
      });
      closeModal();
      toast('Položka přejmenována.');
      await reloadBoot();
    }

    function openAclModal(id) {
      const it = (BOOT.files || []).find(f => f.id === id);
      if (!it) return;
      openModal(`
        <h3 style="margin:0 0 8px;">ACL Oprávnění & Zabezpečení: ${esc(it.name)}</h3>
        <div style="margin-bottom:10px;"><label style="font-size:12px;">Režim přístupu</label>
          <select id="acl-mode">
            <option value="private" ${it.acl==='private'?'selected':''}>Private (Pouze vlastník a vybraní uživatelé)</option>
            <option value="team" ${it.acl==='team'?'selected':''}>Team (Všichni uživatelé v Supabase)</option>
            <option value="public" ${it.acl==='public'?'selected':''}>Public (Veřejně přístupné přes URL)</option>
          </select>
        </div>
        <div style="margin-bottom:10px;"><label style="font-size:12px;">Povolená uživatelská jména (oddělená čárkou)</label>
          <input class="input" id="acl-users" value="${esc((it.allowed_users||[]).join(', '))}" placeholder="jan, petr">
        </div>
        <label style="display:flex; align-items:center; gap:8px; font-size:13px; margin-bottom:16px; cursor:pointer;">
          <input type="checkbox" id="acl-lock" ${it.locked?'checked':''}> Vyžadovat 4-místný PIN trezoru
        </label>
        <button class="btn btn-primary" onclick="submitAcl('${esc(id)}')">Uložit oprávnění</button>
      `);
    }
    async function submitAcl(id) {
      const users = document.getElementById('acl-users').value.split(',').map(s => s.trim()).filter(Boolean);
      await fetch('/api/files/acl', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({
          id,
          acl: document.getElementById('acl-mode').value,
          allowed_users: users,
          locked: document.getElementById('acl-lock').checked
        })
      });
      closeModal();
      toast('ACL oprávnění uloženo.');
      await reloadBoot();
    }

    function previewMedia(id) {
      const it = (BOOT.files || []).find(f => f.id === id);
      if (!it) return;
      const url = '/api/files/raw/' + encodeURIComponent(id);
      let embed = `<iframe src="${url}" style="width:100%; height:440px; border:none; border-radius:10px; background:#fff;"></iframe>`;
      if ((it.mime||'').startsWith('image/')) embed = `<img src="${url}" style="max-width:100%; max-height:460px; border-radius:10px; display:block; margin:auto;">`;
      if ((it.mime||'').startsWith('video/')) embed = `<video src="${url}" controls autoplay style="width:100%; max-height:460px; border-radius:10px;"></video>`;
      if ((it.mime||'').startsWith('audio/')) embed = `<audio src="${url}" controls autoplay style="width:100%; margin:20px 0;"></audio>`;
      openModal(`
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
          <strong>${esc(it.name)}</strong>
          <a class="btn btn-primary" href="${url}" download="${esc(it.name)}">Stáhnout soubor</a>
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
        <p style="font-size:12.5px; color:var(--muted);">Kdokoliv s tímto odkazem si může soubor zobrazit nebo stáhnout:</p>
        <input class="input mono" value="${esc(link)}" readonly onclick="this.select(); navigator.clipboard.writeText(this.value); toast('Odkaz zkopírován.');">
      `);
      await reloadBoot();
    }

    async function uploadFiles(files) {
      for (const f of files) {
        const fd = new FormData();
        fd.append('file', f);
        if (curFolder) fd.append('parent_id', curFolder);
        const r = await fetch('/api/files/upload', { method: 'POST', body: fd });
        if (!r.ok) { const e = await r.json(); toast(e.detail || 'Chyba uploadu', true); }
        else { toast(`Nahráno: ${f.name}`); }
      }
      await reloadBoot();
    }

    async function trashItem(id) {
      await fetch('/api/files/trash', {
        method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ id, trashed: true })
      });
      if (inspectedId === id) inspectedId = null;
      toast('Přesunuto do koše.');
      await reloadBoot();
    }

    function renderTrash() {
      const grid = document.getElementById('trash-grid');
      const items = (BOOT.files || []).filter(f => f.trashed);
      if (!items.length) {
        grid.innerHTML = `<div style="grid-column:1/-1; text-align:center; padding:30px; color:var(--muted); font-size:13px;">Koš je prázdný.</div>`;
        return;
      }
      grid.innerHTML = items.map(it => `
        <div class="vfs-card">
          <strong>${esc(it.name)}</strong>
          <div style="display:flex; gap:6px; margin-top:12px;">
            <button class="btn" style="padding:4px 9px; font-size:11px;" onclick="restoreTrash('${esc(it.id)}')">Obnovit</button>
            <button class="btn btn-danger" style="padding:4px 9px; font-size:11px;" onclick="permDelete('${esc(it.id)}')">Trvale smazat</button>
          </div>
        </div>
      `).join('');
    }
    async function restoreTrash(id) {
      await fetch('/api/files/trash', {
        method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ id, trashed: false })
      });
      toast('Položka obnovena.');
      await reloadBoot();
    }
    async function permDelete(id) {
      await fetch('/api/files/delete', {
        method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ id })
      });
      toast('Trvale odstraněno.');
      await reloadBoot();
    }
    async function emptyTrash() {
      await fetch('/api/files/empty-trash', { method: 'POST' });
      toast('Koš vysypán.');
      await reloadBoot();
    }

    const da = document.getElementById('drop-area');
    da.addEventListener('dragover', e => { e.preventDefault(); da.classList.add('over'); });
    da.addEventListener('dragleave', () => da.classList.remove('over'));
    da.addEventListener('drop', e => { e.preventDefault(); da.classList.remove('over'); if (e.dataTransfer.files.length) uploadFiles(e.dataTransfer.files); });

    // --- MULTI-TAB STUDIO ---
    function renderStudioList() {
      const sel = document.getElementById('studio-sel');
      const list = (BOOT.files || []).filter(f => f.type === 'file' && !f.trashed);
      sel.innerHTML = list.map(f => `<option value="${esc(f.id)}">${esc(f.name)}</option>`).join('');
      if (list.length && !openTabs.length) openStudioTab(list[0].id);
      renderTabsBar();
    }
    function renderTabsBar() {
      const bar = document.getElementById('studio-tabs');
      bar.innerHTML = openTabs.map(tid => {
        const f = (BOOT.files || []).find(x => x.id === tid);
        if (!f) return '';
        return `<div class="ed-tab ${tid===activeTabId?'active':''}" onclick="openStudioTab('${esc(tid)}')">
          <span>${esc(f.name)}</span>
          <span onclick="closeStudioTab(event, '${esc(tid)}')" style="opacity:0.65;">✕</span>
        </div>`;
      }).join('');
    }
    async function openStudioTab(id) {
      if (!openTabs.includes(id)) openTabs.push(id);
      activeTabId = id;
      document.getElementById('studio-sel').value = id;
      renderTabsBar();
      const it = (BOOT.files || []).find(f => f.id === id);
      if (!it) return;
      if (tabBuffers[id] === undefined) {
        const r = await fetch('/api/files/raw/' + encodeURIComponent(id));
        tabBuffers[id] = await r.text();
      }
      document.getElementById('studio-code').value = tabBuffers[id];
      renderPreview();
      if (it.slug) document.getElementById('studio-url').href = `/p/${BOOT.config.node_id}/${it.slug}/`;
    }
    function closeStudioTab(e, id) {
      e.stopPropagation();
      openTabs = openTabs.filter(x => x !== id);
      delete tabBuffers[id];
      if (activeTabId === id) activeTabId = openTabs[0] || null;
      renderTabsBar();
      if (activeTabId) openStudioTab(activeTabId);
      else { document.getElementById('studio-code').value = ''; document.getElementById('studio-frame').srcdoc = ''; }
    }
    function onStudioEdit() {
      if (activeTabId) tabBuffers[activeTabId] = document.getElementById('studio-code').value;
      renderPreview();
    }
    function setPreviewWidth(w) { document.getElementById('studio-frame').style.width = w; }
    function renderPreview() {
      let code = document.getElementById('studio-code').value;
      const cssFile = (BOOT.files || []).find(f => f.name === 'style.css' && !f.trashed);
      if (cssFile && tabBuffers[cssFile.id]) {
        code = code.replace('<link rel="stylesheet" href="style.css">', `<style>${tabBuffers[cssFile.id]}</style>`);
      }
      document.getElementById('studio-frame').srcdoc = code;
    }
    async function saveStudio() {
      if (!activeTabId) return;
      await fetch('/api/files/update', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ id: activeTabId, content: document.getElementById('studio-code').value })
      });
      toast('Uloženo a vytvořena nová revize souboru.');
      await reloadBoot();
    }
    function showVersionsModal() {
      const it = (BOOT.files || []).find(f => f.id === activeTabId);
      const vers = (it && it.versions) || [];
      openModal(`
        <h3 style="margin:0 0 10px;">Historie revizí: ${esc(it ? it.name : '')}</h3>
        ${vers.length ? vers.map((v, idx) => `
          <div style="padding:9px; border-bottom:1px solid var(--border); display:flex; justify-content:space-between; align-items:center;">
            <span>Revize #${vers.length - idx} (${esc(v.saved_at)})</span>
            <button class="btn" onclick="restoreVersion(${idx})">Obnovit</button>
          </div>
        `).join('') : '<p style="color:var(--muted); font-size:13px;">Zatím nejsou uloženy žádné starší revize.</p>'}
      `);
    }
    function restoreVersion(idx) {
      const it = (BOOT.files || []).find(f => f.id === activeTabId);
      if (it && it.versions && it.versions[idx]) {
        tabBuffers[activeTabId] = it.versions[idx].content;
        document.getElementById('studio-code').value = tabBuffers[activeTabId];
        renderPreview();
        closeModal();
        toast('Revize načtena do editoru.');
      }
    }

    // --- ROOT KONZOLE ---
    function cliKey(e) {
      const inp = document.getElementById('cli-in');
      if (e.key === 'Enter') { runCli(); return; }
      if (e.key === 'ArrowUp' && cliHistory.length) {
        e.preventDefault();
        cliHistIdx = Math.min(cliHistory.length - 1, cliHistIdx + 1);
        inp.value = cliHistory[cliHistIdx];
      } else if (e.key === 'ArrowDown') {
        e.preventDefault();
        cliHistIdx = Math.max(-1, cliHistIdx - 1);
        inp.value = cliHistIdx >= 0 ? cliHistory[cliHistIdx] : '';
      }
    }
    async function runCli() {
      const inp = document.getElementById('cli-in');
      const out = document.getElementById('cli-out');
      const cmd = inp.value.trim();
      if (!cmd) return;
      cliHistory.unshift(cmd);
      cliHistIdx = -1;
      inp.value = '';
      if (cmd.toLowerCase() === 'clear') { out.textContent = ''; return; }
      out.textContent += `root@${BOOT.config.node_id}:~# ${cmd}\n`;
      const r = await fetch('/api/cli/exec', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ command: cmd, current_folder: curFolder })
      });
      const d = await r.json();
      out.textContent += (d.output || '') + '\n\n';
      out.scrollTop = out.scrollHeight;
      if (d.mutated) await reloadBoot();
    }

    // --- SUPABASE USERS ---
    function renderUsersTable() {
      document.getElementById('users-count-lbl').textContent = (BOOT.users || []).length;
      document.getElementById('users-tbody').innerHTML = (BOOT.users || []).map(u => {
        const r = String(u.role || 'member');
        return `
          <tr>
            <td><strong>${esc(u.display_name || u.username)}</strong> <span class="mono" style="color:var(--muted);">(@${esc(u.username)})</span></td>
            <td>${esc(u.email || '-')}</td>
            <td><span class="pill pill-accent">${esc(r.toUpperCase())}</span></td>
            <td class="mono" style="font-size:11.5px; color:var(--muted);">${esc(u.source || 'supabase')}</td>
            <td>
              <select style="width:auto; padding:4px 8px; font-size:12px;" onchange="changeUserRole('${esc(u.username)}', this.value)">
                <option value="member" ${r==='member'?'selected':''}>MEMBER</option>
                <option value="editor" ${r==='editor'?'selected':''}>EDITOR</option>
                <option value="admin" ${r==='admin'?'selected':''}>ADMIN</option>
                <option value="superadmin" ${r==='superadmin'?'selected':''}>SUPERADMIN</option>
              </select>
            </td>
          </tr>
        `;
      }).join('');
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
      toast('Uživatel uložen do Supabase.');
      await reloadBoot();
    }
    async function changeUserRole(username, role) {
      await fetch('/api/users/role', {
        method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ username, role })
      });
      toast('Role aktualizována.');
      await reloadBoot();
    }

    // --- TARIFY & FLEET ---
    function renderPlans() {
      const cur = BOOT.config.plan;
      document.getElementById('plans-grid').innerHTML = Object.values(BOOT.plans || {}).map(p => `
        <div class="kpi-card" style="${p.id===cur?'border-color:var(--accent);':''}">
          <div style="display:flex; justify-content:space-between; align-items:center;">
            <strong>${esc(p.name)}</strong>
            ${p.id===cur?'<span class="pill pill-ok">AKTIVNÍ</span>':`<span class="pill">${esc(p.price_label)}</span>`}
          </div>
          <div style="font-size:13px; color:var(--accent); margin:8px 0;">${Math.round(p.quota_mb/1024)} GB • až ${p.max_users} uživatelů</div>
          <div style="font-size:12px; color:var(--muted); margin-bottom:12px;">Moduly: ${esc((p.modules||[]).join(', '))}</div>
          ${p.id!==cur?`<button class="btn" onclick="reqUpgrade('${esc(p.id)}')">Požádat o tarif ${esc(p.name)}</button>`:''}
        </div>
      `).join('');
    }
    async function reqUpgrade(plan) {
      await fetch('/api/subscription/request-upgrade', {
        method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ requested_plan: plan })
      });
      toast('Požadavek na změnu tarifu byl odeslán.');
      await reloadBoot();
    }

    function renderFleet() {
      const g = document.getElementById('fleet-grid');
      if (!g) return;
      g.innerHTML = Object.values(BOOT.fleet_nodes || {}).map(n => `
        <div class="kpi-card">
          <div style="display:flex; justify-content:space-between; align-items:center;">
            <div>
              <strong>${esc(n.instance_name)}</strong>
              <div class="mono" style="font-size:11px; color:var(--muted);">ID: ${esc(n.node_id)} • OTA: ${esc(n.ota_version||'29.1')}</div>
            </div>
            <span class="pill pill-ok">${esc(String(n.status||'online').toUpperCase())}</span>
          </div>
          <div style="margin-top:10px; font-size:12.5px;">
            <div>Tarif: <strong>${esc(String(n.plan||'free').toUpperCase())}</strong> • Úložiště: ${n.storage_used_mb||0} / ${n.quota_mb||2048} MB</div>
            <div class="meter"><div class="meter-bar" style="width:${Math.min(100, Math.max(4, ((n.storage_used_mb||0)/(n.quota_mb||2048))*100))}%"></div></div>
            <div style="color:var(--muted);">Uživatelé: ${n.users_count||1} • Soubory: ${n.files_count||0}</div>
          </div>
          <div style="display:flex; gap:6px; flex-wrap:wrap; margin-top:10px;">
            <select style="width:auto; padding:5px 9px; font-size:12px;" onchange="updateNode('${esc(n.node_id)}', this.value, false)">
              ${Object.keys(BOOT.plans || {}).map(k => `<option value="${esc(k)}" ${k===n.plan?'selected':''}>${esc(k.toUpperCase())}</option>`).join('')}
            </select>
            ${n.base_url ? `<a class="btn" style="padding:5px 9px; font-size:12px;" href="${esc(n.base_url)}" target="_blank">Otevřít</a>` : ''}
            ${n.node_id !== 'master' ? `<button class="btn btn-danger" style="padding:5px 9px; font-size:12px;" onclick="updateNode('${esc(n.node_id)}', '${esc(n.plan)}', true)">Reset průvodce</button>` : ''}
          </div>
        </div>
      `).join('');

      document.getElementById('fleet-orders').innerHTML = (BOOT.fleet_orders||[]).length ? BOOT.fleet_orders.map(o => `
        <div style="padding:7px 0; border-bottom:1px solid var(--border); display:flex; justify-content:space-between; align-items:center;">
          <span>Uzel <strong>${esc(o.node_id)}</strong> -> <strong>${esc(String(o.requested_plan||'pro').toUpperCase())}</strong></span>
          <button class="btn btn-primary" style="padding:4px 10px; font-size:11px;" onclick="resolveOrder('${esc(o.id)}','${esc(o.node_id)}','${esc(o.requested_plan)}')">Schválit</button>
        </div>
      `).join('') : 'Žádné nevyřízené požadavky.';

      document.getElementById('fleet-errors').innerHTML = (BOOT.fleet_errors||[]).length ? BOOT.fleet_errors.slice(0, 8).map(e => `
        <div style="padding:6px 0; border-bottom:1px solid var(--border); font-size:12px;">
          <strong style="color:#fca5a5;">[${esc(e.node_id)}]</strong> ${esc(e.path)}: ${esc(e.message)}
        </div>
      `).join('') : 'Systém běží bez chyb.';
    }

    function renderAudit() {
      const box = document.getElementById('dash-audit');
      if (!box) return;
      box.innerHTML = (BOOT.audit_logs || []).map(l => `
        <div style="padding:7px 0; border-bottom:1px solid var(--border);">
          <strong style="color:var(--text);">${esc(l.actor)}</strong>: ${esc(l.action)}
          <div class="mono" style="font-size:10.5px; opacity:0.7;">${esc(l.at)}</div>
        </div>
      `).join('') || 'Žádné záznamy.';
    }

    function openProvisionModal() {
      openModal(`
        <h3 style="margin:0 0 8px;">Nasadit nový server</h3>
        <p style="font-size:12.5px; color:var(--muted);">Vygeneruje izolované NODE_ID a proměnné prostředí pro Render.</p>
        <div style="margin-bottom:10px;"><label style="font-size:12px;">NODE_ID</label><input class="input" id="pn-id" placeholder="apeko"></div>
        <div style="margin-bottom:10px;"><label style="font-size:12px;">Název instance</label><input class="input" id="pn-name" placeholder="Apsko Cloud"></div>
        <div style="margin-bottom:10px;"><label style="font-size:12px;">URL na Renderu</label><input class="input" id="pn-url" placeholder="https://apeko.onrender.com"></div>
        <div style="margin-bottom:14px;"><label style="font-size:12px;">Tarif</label>
          <select id="pn-plan"><option value="free">Starter Free</option><option value="pro">Pro Workstation</option><option value="nxt_school">NXT School</option><option value="enterprise">Enterprise</option></select>
        </div>
        <button class="btn btn-primary" onclick="submitProvision()">Vytvořit uzel a vygenerovat ENV</button>
        <pre id="pn-out" class="mono" style="display:none; margin-top:12px; padding:12px; border-radius:10px; background:rgba(0,0,0,0.45); font-size:12px; overflow-x:auto;"></pre>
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
      toast('Uzel registrován ve Fleet Control.');
      await reloadBoot();
    }
    async function updateNode(node_id, plan, force_reset) {
      await fetch('/api/fleet/nodes/update', {
        method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ node_id, plan, force_reset })
      });
      toast('Uzel aktualizován.');
      await reloadBoot();
    }
    async function resolveOrder(order_id, node_id, plan) {
      await fetch('/api/fleet/orders/resolve', {
        method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ order_id, node_id, plan })
      });
      toast('Tarif uzlu schválen.');
      await reloadBoot();
    }

    function openOtaModal() {
      openModal(`
        <h3 style="margin:0 0 8px;">Vydat OTA aktualizaci</h3>
        <div style="margin-bottom:10px;"><label style="font-size:12px;">Verze</label><input class="input" id="ota-v" value="29.1.1-apex"></div>
        <div style="margin-bottom:14px;"><label style="font-size:12px;">Poznámky</label><textarea class="input" id="ota-c" rows="3">Aktualizace systému VaultGrid OS.</textarea></div>
        <button class="btn btn-primary" onclick="publishOta()">Publikovat OTA</button>
      `);
    }
    async function publishOta() {
      await fetch('/api/ota/publish', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ version: document.getElementById('ota-v').value, changelog: document.getElementById('ota-c').value })
      });
      closeModal();
      toast('OTA aktualizace publikována.');
      await reloadBoot();
    }
    async function syncOta() {
      const r = await fetch('/api/ota/sync', { method: 'POST' });
      const d = await r.json();
      toast('OTA synchronizováno: ' + d.ota_version);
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
      toast('Osobní nastavení uloženo.');
      await reloadBoot();
    }
    function openResetConfirmModal() {
      openModal(`
        <h3 style="margin:0 0 8px; color:#fca5a5;">Spustit průvodce prvním nastavením?</h3>
        <p style="font-size:13px; color:var(--muted); margin-bottom:16px;">Instance přejde do režimu /setup pro nové nastavení názvu, jazyka a tarifu.</p>
        <div style="display:flex; gap:10px; justify-content:flex-end;">
          <button class="btn" onclick="closeModal()">Zrušit</button>
          <button class="btn btn-danger" onclick="resetWizard()">Potvrdit a spustit průvodce</button>
        </div>
      `);
    }
    async function resetWizard() {
      const r = await fetch('/api/account/factory-reset', { method: 'POST' });
      if (r.ok) window.location.href = '/setup';
    }

    function openWebDavModal() {
      openModal(`
        <h3 style="margin:0 0 8px;">Připojit VaultGrid jako síťový disk ve Windows 11</h3>
        <p style="font-size:13px; color:var(--muted);">Otevřete Tento počítač -> Připojit síťovou jednotku a zadejte tuto WebDAV adresu (přihlašovací údaje jsou vaše jméno a heslo ze Supabase):</p>
        <input class="input mono" value="${esc(window.location.origin)}/webdav/" readonly onclick="this.select(); navigator.clipboard.writeText(this.value); toast('WebDAV URL zkopírována.');">
      `);
    }
    function openSpotlight() {
      openModal(`
        <h3 style="margin:0 0 12px;">Spotlight Command Palette (Ctrl + K)</h3>
        <div style="display:grid; gap:8px;">
          <button class="btn" onclick="closeModal(); goView('dashboard');">Dashboard (Přehled systému)</button>
          <button class="btn" onclick="closeModal(); goView('files');">Správce souborů (VFS & Inspektor)</button>
          <button class="btn" onclick="closeModal(); goView('studio');">Multi-Tab Code & Live Web Studio</button>
          <button class="btn" onclick="closeModal(); goView('terminal');">Root Command Konzole</button>
          <button class="btn" onclick="closeModal(); goView('users');">Správa uživatelů v Supabase</button>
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
    visible_files = [f for f in STATE.get("files", []) if can_access_item(user, f)]
    return {
        "config": STATE["config"],
        "user": {k: v for k, v in user.items() if k != "password_hash"},
        "supabase_connected": bool(supabase),
        "hf_connected": bool(hf_api),
        "hf_repo": HF_STORAGE_POOL[0],
        "cold_hydration": COLD_HYDRATION_STATUS,
        "storage_used_bytes": get_storage_used_bytes(),
        "plans": PLANS,
        "i18n": I18N,
        "files": visible_files,
        "users": safe_users,
        "audit_logs": STATE.get("audit_logs", [])[:40],
        "fleet_nodes": STATE.get("fleet_nodes", {}) if (IS_MASTER_NODE or user.get("role") == "superadmin") else {},
        "fleet_orders": STATE.get("fleet_orders", []) if (IS_MASTER_NODE or user.get("role") == "superadmin") else [],
        "fleet_errors": STATE.get("fleet_errors", []) if (IS_MASTER_NODE or user.get("role") == "superadmin") else [],
    }


@app.get("/health")
def health():
    cached_blobs = 0
    try:
        cached_blobs = len(os.listdir(LOCAL_BLOB_DIR))
    except Exception:
        pass
    return {
        "status": "ok",
        "node_id": NODE_ID,
        "version": APP_VERSION,
        "uptime_sec": round(time.time() - BOOT_TS, 1),
        "supabase": bool(supabase),
        "huggingface": bool(hf_api),
        "cold_hydration": COLD_HYDRATION_STATUS,
        "blobs_cached": cached_blobs,
    }


@app.get("/", response_class=HTMLResponse)
def index_route(request: Request):
    if not IS_MASTER_NODE and not STATE["config"].get("setup_completed", False):
        return RedirectResponse(url="/setup", status_code=302)

    user = current_user(request)
    if not user:
        page = (
            LOGIN_HTML
            .replace("__CSS__", CLASSIC_OMV_GLASS_CSS)
            .replace("__THEME__", html.escape(STATE["config"].get("theme", "dark")))
            .replace("__BRAND_MAIN__", html.escape(STATE["config"].get("instance_name", DEFAULT_INSTANCE_NAME)))
            .replace("__BRAND_SUB__", html.escape(STATE["config"].get("edition_tag", DEFAULT_EDITION_TAG)))
            .replace("__NODE_ID__", html.escape(NODE_ID))
        )
        return HTMLResponse(page)

    boot = build_bootstrap(user)
    page = (
        WORKSTATION_HTML
        .replace("__CSS__", CLASSIC_OMV_GLASS_CSS)
        .replace("__THEME__", html.escape(user.get("theme") or STATE["config"].get("theme", "dark")))
        .replace("__BRAND_MAIN__", html.escape(STATE["config"].get("instance_name", DEFAULT_INSTANCE_NAME)))
        .replace("__BRAND_SUB__", html.escape(STATE["config"].get("edition_tag", DEFAULT_EDITION_TAG)))
        .replace("__NODE_ID__", html.escape(NODE_ID))
        .replace("__BOOTSTRAP_JSON__", safe_json_for_html(boot))
    )
    return HTMLResponse(page)


@app.get("/setup", response_class=HTMLResponse)
def setup_route():
    page = (
        SETUP_WIZARD_HTML
        .replace("__CSS__", CLASSIC_OMV_GLASS_CSS)
        .replace("__NODE_ID__", html.escape(NODE_ID))
        .replace("__DEFAULT_NAME__", html.escape(STATE["config"].get("instance_name", DEFAULT_INSTANCE_NAME)))
        .replace("__DEFAULT_EDITION__", html.escape(STATE["config"].get("edition_tag", DEFAULT_EDITION_TAG)))
        .replace("__FLEET_MASTER__", html.escape(STATE["config"].get("fleet_master_url") or FLEET_MASTER_URL))
        .replace("__I18N_JSON__", safe_json_for_html(I18N))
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
    add_audit(adm_user, "Dokončen OOBE průvodce nastavením instance")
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

    add_audit(matched["username"], f"Úspěšné přihlášení ({matched.get('source', 'supabase')})")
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


# --- VFS SOUBORY, SLOŽKY, BATCH, KOŠ, ACL & SDÍLENÍ ---
@app.post("/api/files/folder")
async def vfs_mkdir(request: Request):
    u = require_user(request)
    body = await request.json()
    name = (body.get("name") or "Nová složka").strip()
    locked = bool(body.get("locked", False))
    STATE["files"].append({
        "id": f"fld_{uuid.uuid4().hex[:8]}",
        "name": name,
        "type": "folder",
        "parent_id": body.get("parent_id"),
        "locked": locked,
        "encrypted": locked,
        "trashed": False,
        "acl": "private" if locked else "team",
        "allowed_users": [],
        "share_token": "",
        "size_bytes": 0,
        "versions": [],
        "created_at": now_iso(),
        "updated_at": now_iso(),
    })
    add_audit(u["username"], f"Vytvořena složka '{name}'")
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/files/create")
async def vfs_create_file(request: Request):
    u = require_user(request)
    body = await request.json()
    name = (body.get("name") or "soubor.html").strip()
    content = body.get("content", "")
    slug = "".join(c if c.isalnum() or c == "-" else "-" for c in name.lower().rsplit(".", 1)[0]).strip("-")
    fid = f"file_{uuid.uuid4().hex[:8]}"
    STATE["files"].append({
        "id": fid,
        "name": name,
        "type": "file",
        "mime": mimetypes.guess_type(name)[0] or "text/plain",
        "parent_id": body.get("parent_id"),
        "slug": slug,
        "locked": False,
        "encrypted": False,
        "trashed": False,
        "acl": "public" if name.endswith(".html") else "private",
        "allowed_users": [],
        "share_token": uuid.uuid4().hex[:10],
        "size_bytes": len(content.encode("utf-8")),
        "hf_repo": HF_STORAGE_POOL[0],
        "hf_path": "",
        "versions": [],
        "inline_content": content,
        "created_at": now_iso(),
        "updated_at": now_iso(),
    })
    add_audit(u["username"], f"Vytvořen soubor '{name}'")
    save_state(STATE, sync_hf=True)
    return {"ok": True, "id": fid}


@app.post("/api/files/upload")
async def vfs_upload(request: Request, file: UploadFile = File(...), parent_id: Optional[str] = Form(None)):
    u = require_user(request)
    raw = await file.read()
    quota_bytes = int(STATE["config"].get("quota_mb", 2048)) * 1024 * 1024
    if get_storage_used_bytes() + len(raw) > quota_bytes:
        raise HTTPException(status_code=403, detail="Překročena kvóta tarifu")

    parent_dir = next((f for f in STATE["files"] if f["id"] == parent_id), None)
    is_encrypted = bool(parent_dir and parent_dir.get("locked"))
    stored_bytes = xor_seal_bytes(raw, u.get("pin", "1234")) if is_encrypted else raw

    fid = f"file_{uuid.uuid4().hex[:8]}"
    safe_name = os.path.basename(file.filename or "file.bin")
    local_path = os.path.join(LOCAL_BLOB_DIR, f"{fid}_{safe_name}")
    with open(local_path, "wb") as f:
        f.write(stored_bytes)

    hf_info = _upload_blob_to_hf(local_path, fid, safe_name, file_idx=len(STATE["files"]))
    slug = "".join(c if c.isalnum() or c == "-" else "-" for c in safe_name.lower().rsplit(".", 1)[0]).strip("-")
    STATE["files"].append({
        "id": fid,
        "name": safe_name,
        "type": "file",
        "mime": file.content_type or mimetypes.guess_type(safe_name)[0] or "application/octet-stream",
        "parent_id": parent_id,
        "slug": slug,
        "locked": is_encrypted,
        "encrypted": is_encrypted,
        "trashed": False,
        "acl": "private",
        "allowed_users": [],
        "share_token": uuid.uuid4().hex[:10],
        "size_bytes": len(raw),
        "hf_repo": hf_info["hf_repo"],
        "hf_path": hf_info["hf_path"],
        "local_path": local_path,
        "versions": [],
        "created_at": now_iso(),
        "updated_at": now_iso(),
    })
    add_audit(u["username"], f"Nahrán soubor '{safe_name}' ({len(raw)} B)")
    save_state(STATE, sync_hf=True)
    return {"ok": True, "id": fid}


@app.post("/api/files/update")
async def vfs_update_file(request: Request):
    u = require_user(request)
    body = await request.json()
    item = next((f for f in STATE["files"] if f["id"] == body.get("id")), None)
    if not item:
        raise HTTPException(status_code=404, detail="Soubor nenalezen")
    if "inline_content" in item:
        item.setdefault("versions", []).insert(0, {"saved_at": now_iso(), "content": item["inline_content"]})
        item["versions"] = item["versions"][:25]
    new_content = body.get("content", "")
    item["inline_content"] = new_content
    item["size_bytes"] = len(new_content.encode("utf-8"))
    item["updated_at"] = now_iso()
    add_audit(u["username"], f"Uložen a publikován soubor '{item['name']}'")
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/files/rename")
async def vfs_rename(request: Request):
    u = require_user(request)
    body = await request.json()
    item = next((f for f in STATE["files"] if f["id"] == body.get("id")), None)
    if not item:
        raise HTTPException(status_code=404)
    new_name = (body.get("name") or item["name"]).strip()
    item["name"] = new_name
    if item["type"] == "file":
        item["slug"] = "".join(c if c.isalnum() or c == "-" else "-" for c in new_name.lower().rsplit(".", 1)[0]).strip("-")
    item["updated_at"] = now_iso()
    add_audit(u["username"], f"Přejmenováno na '{new_name}'")
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/files/acl")
async def vfs_acl(request: Request):
    u = require_user(request)
    body = await request.json()
    item = next((f for f in STATE["files"] if f["id"] == body.get("id")), None)
    if not item:
        raise HTTPException(status_code=404)
    item["acl"] = body.get("acl", item.get("acl", "private"))
    item["allowed_users"] = body.get("allowed_users", [])
    item["locked"] = bool(body.get("locked", False))
    item["updated_at"] = now_iso()
    add_audit(u["username"], f"Změna ACL pro '{item['name']}' -> {item['acl']}")
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/files/batch")
async def vfs_batch(request: Request):
    u = require_user(request)
    body = await request.json()
    ids = set(body.get("ids") or [])
    act = body.get("action")
    for it in STATE["files"]:
        if it["id"] in ids:
            if act == "acl":
                it["acl"] = body.get("acl", "private")
            elif act == "trash":
                it["trashed"] = True
            elif act == "move":
                it["parent_id"] = body.get("target_id")
            it["updated_at"] = now_iso()
    add_audit(u["username"], f"Hromadná operace ({act}) na {len(ids)} položkách")
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/files/trash")
async def vfs_trash(request: Request):
    u = require_user(request)
    body = await request.json()
    tid = body.get("id")
    state_flag = bool(body.get("trashed", True))
    for f in STATE["files"]:
        if f["id"] == tid or f.get("parent_id") == tid:
            f["trashed"] = state_flag
            f["updated_at"] = now_iso()
    add_audit(u["username"], f"{'Přesunuto do koše' if state_flag else 'Obnoveno z koše'}: {tid}")
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/files/empty-trash")
async def vfs_empty_trash(request: Request):
    u = require_user(request)
    removed_ids = [f["id"] for f in STATE["files"] if f.get("trashed")]
    STATE["files"] = [f for f in STATE["files"] if not f.get("trashed")]
    _delete_vfs_from_supabase(removed_ids)
    add_audit(u["username"], f"Koš obnovení byl vysypán ({len(removed_ids)} položek)")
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
    u = require_user(request)
    body = await request.json()
    tid = body.get("id")
    removed_ids = [f["id"] for f in STATE["files"] if f["id"] == tid or f.get("parent_id") == tid]
    STATE["files"] = [f for f in STATE["files"] if f["id"] != tid and f.get("parent_id") != tid]
    _delete_vfs_from_supabase(removed_ids)
    add_audit(u["username"], f"Trvale odstraněna položka {tid}")
    save_state(STATE, sync_hf=True)
    return {"ok": True}


def _stream_file_item(item: Dict[str, Any], pin: str = "1234"):
    if "inline_content" in item and item["inline_content"] is not None:
        return Response(content=item["inline_content"], media_type=item.get("mime", "text/plain"))
    lp = item.get("local_path")
    if lp and os.path.exists(lp):
        with open(lp, "rb") as fp:
            raw = fp.read()
        if item.get("encrypted"):
            raw = xor_seal_bytes(raw, pin)
        return Response(content=raw, media_type=item.get("mime", "application/octet-stream"))
    if hf_hub_download and item.get("hf_path") and item.get("hf_repo"):
        dl = hf_hub_download(repo_id=item["hf_repo"], filename=item["hf_path"], repo_type=HF_REPO_TYPE, token=HF_TOKEN)
        safe_name = os.path.basename(item.get("name") or "file.bin")
        cache_lp = lp or os.path.join(LOCAL_BLOB_DIR, f"{item['id']}_{safe_name}")
        try:
            os.makedirs(os.path.dirname(cache_lp), exist_ok=True)
            shutil.copy2(dl, cache_lp)
            item["local_path"] = cache_lp
        except Exception:
            pass
        with open(dl, "rb") as fp:
            raw = fp.read()
        if item.get("encrypted"):
            raw = xor_seal_bytes(raw, pin)
        return Response(content=raw, media_type=item.get("mime", "application/octet-stream"))
    raise HTTPException(status_code=404, detail="Obsah nenalezen")


@app.get("/api/files/raw/{file_id}")
def raw_file_route(file_id: str, request: Request):
    u = current_user(request)
    item = next((f for f in STATE["files"] if f["id"] == file_id and f["type"] == "file"), None)
    if not item:
        raise HTTPException(status_code=404, detail="Soubor nenalezen")
    return _stream_file_item(item, pin=(u.get("pin", "1234") if u else "1234"))


@app.get("/s/{share_token}")
def public_share_route(share_token: str):
    item = next((f for f in STATE["files"] if f["type"] == "file" and not f.get("trashed") and f.get("share_token") == share_token), None)
    if not item:
        return HTMLResponse("<h2>Sdílený odkaz neexistuje nebo vypršel.</h2>", status_code=404)
    return _stream_file_item(item)


@app.get("/p/{node_slug}/{slug}/{asset_name}")
@app.get("/p/{slug}/{asset_name}")
def live_html_asset_route(slug: str, asset_name: str, node_slug: Optional[str] = None):
    asset = next((f for f in STATE["files"] if f["type"] == "file" and not f.get("trashed") and f["name"] == asset_name), None)
    if not asset:
        raise HTTPException(status_code=404)
    return _stream_file_item(asset)


@app.get("/p/{node_slug}/{slug}/", response_class=HTMLResponse)
@app.get("/p/{slug}/", response_class=HTMLResponse)
def live_html_route(slug: str, node_slug: Optional[str] = None):
    item = next((f for f in STATE["files"] if f["type"] == "file" and not f.get("trashed") and f.get("slug") == slug), None)
    if not item:
        return HTMLResponse(f"<h2>Stránka '{html.escape(slug)}' nebyla nalezena.</h2>", status_code=404)
    return HTMLResponse(item.get("inline_content", ""))


@app.post("/api/vault/verify-pin")
async def verify_pin_route(request: Request):
    user = require_user(request)
    body = await request.json()
    if hmac.compare_digest(str(body.get("pin", "")).strip().encode("utf-8"), str(user.get("pin", "1234")).encode("utf-8")):
        return {"ok": True}
    raise HTTPException(status_code=403, detail="Chybný PIN")


# --- SERVEROVÁ ROOT CLI KONZOLE ---
@app.post("/api/cli/exec")
async def cli_exec_route(request: Request):
    u = require_user(request)
    body = await request.json()
    cmd = (body.get("command") or "").strip()
    cur_fid = body.get("current_folder")
    parts = cmd.split()
    if not parts:
        return {"output": "", "mutated": False}
    op = parts[0].lower()

    if op == "help":
        return {
            "output": (
                "Příkazy VaultGrid Root Shell:\n"
                "  ls                  - vypíše soubory a složky v aktuálním adresáři\n"
                "  mkdir <nazev>       - vytvoří novou složku\n"
                "  touch <nazev>       - vytvoří prázdný soubor\n"
                "  cat <nazev>         - zobrazí textový obsah souboru\n"
                "  rm <nazev>          - přesune položku do koše\n"
                "  chmod <acl> <nazev> - změní ACL (private | team | public)\n"
                "  share <nazev>       - vygeneruje veřejný odkaz /s/...\n"
                "  users               - seznam účtů ze Supabase\n"
                "  useradd <u> <p> <r> - přidá uživatele do Supabase\n"
                "  quota               - využití úložiště a tarifu\n"
                "  nodes               - přehled uzlů ve Fleet Control\n"
                "  ota                 - informace o verzi jádra"
            ),
            "mutated": False,
        }
    if op == "ls":
        items = [f for f in STATE["files"] if not f.get("trashed") and (f.get("parent_id") or None) == cur_fid]
        if not items:
            return {"output": "(prázdný adresář)", "mutated": False}
        lines = [
            f"{'[DIR] ' if f['type']=='folder' else '[FILE]'} {f['name']:<26} acl={f.get('acl','private'):<8} {f.get('size_bytes',0)} B"
            for f in items
        ]
        return {"output": "\n".join(lines), "mutated": False}
    if op == "mkdir" and len(parts) > 1:
        name = " ".join(parts[1:])
        STATE["files"].append({
            "id": f"fld_{uuid.uuid4().hex[:8]}", "name": name, "type": "folder",
            "parent_id": cur_fid, "locked": False, "encrypted": False, "trashed": False,
            "acl": "team", "allowed_users": [], "share_token": "", "size_bytes": 0,
            "versions": [], "created_at": now_iso(), "updated_at": now_iso(),
        })
        save_state(STATE, sync_hf=True)
        return {"output": f"Složka '{name}' vytvořena.", "mutated": True}
    if op == "touch" and len(parts) > 1:
        name = parts[1]
        STATE["files"].append({
            "id": f"file_{uuid.uuid4().hex[:8]}", "name": name, "type": "file",
            "mime": mimetypes.guess_type(name)[0] or "text/plain", "parent_id": cur_fid,
            "slug": name.lower().rsplit(".", 1)[0], "locked": False, "encrypted": False,
            "trashed": False, "acl": "private", "allowed_users": [],
            "share_token": uuid.uuid4().hex[:10], "size_bytes": 0, "versions": [],
            "inline_content": "", "created_at": now_iso(), "updated_at": now_iso(),
        })
        save_state(STATE, sync_hf=True)
        return {"output": f"Soubor '{name}' vytvořen.", "mutated": True}
    if op == "cat" and len(parts) > 1:
        it = next((f for f in STATE["files"] if not f.get("trashed") and f["name"] == parts[1]), None)
        if not it:
            return {"output": f"Soubor '{parts[1]}' nenalezen.", "mutated": False}
        return {"output": str(it.get("inline_content", "(binární soubor)")), "mutated": False}
    if op == "rm" and len(parts) > 1:
        it = next((f for f in STATE["files"] if not f.get("trashed") and f["name"] == parts[1]), None)
        if not it:
            return {"output": f"Položka '{parts[1]}' nenalezena.", "mutated": False}
        it["trashed"] = True
        it["updated_at"] = now_iso()
        save_state(STATE, sync_hf=True)
        return {"output": f"Položka '{parts[1]}' přesunuta do koše.", "mutated": True}
    if op == "chmod" and len(parts) > 2:
        acl_val, target_name = parts[1].lower(), parts[2]
        it = next((f for f in STATE["files"] if not f.get("trashed") and f["name"] == target_name), None)
        if not it or acl_val not in ("private", "team", "public"):
            return {"output": "Použití: chmod <private|team|public> <nazev>", "mutated": False}
        it["acl"] = acl_val
        it["updated_at"] = now_iso()
        save_state(STATE, sync_hf=True)
        return {"output": f"ACL pro '{target_name}' nastaveno na {acl_val}.", "mutated": True}
    if op == "share" and len(parts) > 1:
        it = next((f for f in STATE["files"] if not f.get("trashed") and f["name"] == parts[1]), None)
        if not it:
            return {"output": "Soubor nenalezen.", "mutated": False}
        if not it.get("share_token"):
            it["share_token"] = uuid.uuid4().hex[:10]
            save_state(STATE, sync_hf=True)
        return {"output": f"Veřejná cesta: /s/{it['share_token']}", "mutated": True}
    if op == "users":
        lines = [f"{x['username']:<18} role={x['role']:<12} source={x.get('source','supabase')}" for x in sb_list_users()]
        return {"output": "\n".join(lines), "mutated": False}
    if op == "useradd" and len(parts) >= 3:
        if u.get("role") not in ("admin", "superadmin"):
            return {"output": "Přístup odepřen (vyžaduje roli admin/superadmin).", "mutated": False}
        role = parts[3] if len(parts) > 3 else "member"
        sb_create_user(parts[1], parts[1], parts[2], role=role)
        return {"output": f"Uživatel '{parts[1]}' uložen do Supabase (role={role}).", "mutated": True}
    if op == "quota":
        return {"output": f"tarif={STATE['config']['plan']} vyuzito={get_storage_used_bytes()} B limit={STATE['config']['quota_mb']} MB", "mutated": False}
    if op == "nodes":
        lines = [f"{n['node_id']:<14} {n['instance_name']:<24} plan={n['plan']}" for n in STATE.get("fleet_nodes", {}).values()]
        return {"output": "\n".join(lines) or "Žádné uzly.", "mutated": False}
    if op == "ota":
        return {"output": f"version={STATE['config'].get('ota_version')} ({STATE['config'].get('ota_notes')})", "mutated": False}

    return {"output": f"Neznámý příkaz '{op}'. Zadejte 'help'.", "mutated": False}


# --- PLNÝ WEBDAV ENDPOINT PRO WINDOWS 11 ---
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
    raise HTTPException(
        status_code=401,
        detail="WebDAV vyžaduje přihlášení",
        headers={"WWW-Authenticate": 'Basic realm="VaultGrid WebDAV"'},
    )


@app.api_route("/webdav/{path:path}", methods=["OPTIONS", "PROPFIND", "MKCOL", "GET", "HEAD", "PUT", "MOVE", "DELETE"])
async def webdav_handler(request: Request, path: str = ""):
    if request.method == "OPTIONS":
        return Response(
            status_code=200,
            headers={"DAV": "1, 2", "Allow": "OPTIONS, PROPFIND, MKCOL, GET, HEAD, PUT, MOVE, DELETE"},
        )

    dav_user = _webdav_auth(request)
    clean_name = urllib.parse.unquote(path).strip("/")

    if request.method == "PROPFIND":
        items = [f for f in STATE["files"] if not f.get("trashed")]
        responses_xml = [
            "<D:response><D:href>/webdav/</D:href><D:propstat><D:prop><D:resourcetype><D:collection/></D:resourcetype></D:prop><D:status>HTTP/1.1 200 OK</D:status></D:propstat></D:response>"
        ]
        for f in items:
            href = "/webdav/" + urllib.parse.quote(f["name"]) + ("/" if f["type"] == "folder" else "")
            if f["type"] == "folder":
                responses_xml.append(
                    f"<D:response><D:href>{href}</D:href><D:propstat><D:prop><D:resourcetype><D:collection/></D:resourcetype></D:prop><D:status>HTTP/1.1 200 OK</D:status></D:propstat></D:response>"
                )
            else:
                responses_xml.append(
                    f"<D:response><D:href>{href}</D:href><D:propstat><D:prop><D:getcontentlength>{int(f.get('size_bytes',0))}</D:getcontentlength><D:resourcetype/></D:prop><D:status>HTTP/1.1 200 OK</D:status></D:propstat></D:response>"
                )
        xml_body = f"<?xml version=\"1.0\" encoding=\"utf-8\"?><D:multistatus xmlns:D=\"DAV:\">{''.join(responses_xml)}</D:multistatus>"
        return Response(content=xml_body, status_code=207, media_type="application/xml")

    if request.method == "MKCOL" and clean_name:
        folder_name = os.path.basename(clean_name)
        if not any(f["name"] == folder_name and not f.get("trashed") for f in STATE["files"]):
            STATE["files"].append({
                "id": f"fld_{uuid.uuid4().hex[:8]}",
                "name": folder_name,
                "type": "folder",
                "parent_id": None,
                "locked": False,
                "encrypted": False,
                "trashed": False,
                "acl": "team",
                "allowed_users": [],
                "share_token": "",
                "size_bytes": 0,
                "versions": [],
                "created_at": now_iso(),
                "updated_at": now_iso(),
            })
            add_audit(dav_user["username"], f"WebDAV vytvořena složka '{folder_name}'")
            save_state(STATE, sync_hf=True)
        return Response(status_code=201)

    if request.method in ("GET", "HEAD") and clean_name:
        base_n = os.path.basename(clean_name)
        item = next((f for f in STATE["files"] if f["type"] == "file" and not f.get("trashed") and f["name"] == base_n), None)
        if not item:
            raise HTTPException(status_code=404)
        return _stream_file_item(item, pin=dav_user.get("pin", "1234"))

    if request.method == "PUT" and clean_name:
        base_n = os.path.basename(clean_name)
        raw = await request.body()
        quota_bytes = int(STATE["config"].get("quota_mb", 2048)) * 1024 * 1024
        if get_storage_used_bytes() + len(raw) > quota_bytes:
            raise HTTPException(status_code=507, detail="Překročena kvóta úložiště")

        fid = f"file_{uuid.uuid4().hex[:8]}"
        lp = os.path.join(LOCAL_BLOB_DIR, f"{fid}_{base_n}")
        with open(lp, "wb") as fp:
            fp.write(raw)

        hf_info = _upload_blob_to_hf(lp, fid, base_n, file_idx=len(STATE["files"]))
        replaced_ids = [f["id"] for f in STATE["files"] if f.get("name") == base_n and not f.get("trashed")]
        STATE["files"] = [f for f in STATE["files"] if not (f.get("name") == base_n and not f.get("trashed"))]
        if replaced_ids:
            _delete_vfs_from_supabase(replaced_ids)

        slug = "".join(c if c.isalnum() or c == "-" else "-" for c in base_n.lower().rsplit(".", 1)[0]).strip("-")
        STATE["files"].append({
            "id": fid,
            "name": base_n,
            "type": "file",
            "mime": mimetypes.guess_type(base_n)[0] or "application/octet-stream",
            "parent_id": None,
            "slug": slug,
            "locked": False,
            "encrypted": False,
            "trashed": False,
            "acl": "private",
            "allowed_users": [],
            "share_token": uuid.uuid4().hex[:10],
            "size_bytes": len(raw),
            "hf_repo": hf_info["hf_repo"],
            "hf_path": hf_info["hf_path"],
            "local_path": lp,
            "versions": [],
            "created_at": now_iso(),
            "updated_at": now_iso(),
        })
        add_audit(dav_user["username"], f"WebDAV nahrán soubor '{base_n}' ({len(raw)} B)")
        save_state(STATE, sync_hf=True)
        return Response(status_code=201)

    if request.method == "MOVE" and clean_name:
        dest_hdr = request.headers.get("Destination", "")
        dest_name = os.path.basename(urllib.parse.unquote(urllib.parse.urlparse(dest_hdr).path).strip("/"))
        src_name = os.path.basename(clean_name)
        item = next((f for f in STATE["files"] if not f.get("trashed") and f["name"] == src_name), None)
        if not item or not dest_name:
            raise HTTPException(status_code=404)
        item["name"] = dest_name
        item["updated_at"] = now_iso()
        save_state(STATE, sync_hf=True)
        return Response(status_code=201)

    if request.method == "DELETE" and clean_name:
        base_n = os.path.basename(clean_name)
        for f in STATE["files"]:
            if f.get("name") == base_n and not f.get("trashed"):
                f["trashed"] = True
                f["updated_at"] = now_iso()
        add_audit(dav_user["username"], f"WebDAV přesunuto do koše '{base_n}'")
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
    add_audit(u["username"], f"Vytvořen uživatel '{uname}' v Supabase")
    return {"ok": True}


@app.post("/api/users/role")
async def users_role_api(request: Request):
    u = require_user(request)
    if u.get("role") not in ("admin", "superadmin"):
        raise HTTPException(status_code=403, detail="Nedostatečná práva")
    body = await request.json()
    uname = (body.get("username") or "").strip()
    role = body.get("role", "member")
    if role not in ("superadmin", "admin", "editor", "member"):
        raise HTTPException(status_code=400, detail="Neplatná role")
    if supabase:
        try:
            q = supabase.table("users").update({"role": role}).eq("username", uname)
            if not IS_MASTER_NODE:
                q = q.eq("node_id", NODE_ID)
            q.execute()
        except Exception:
            try:
                supabase.table("users").update({"role": role}).eq("username", uname).execute()
            except Exception:
                pass
    for lu in STATE.get("local_users", []):
        if lu["username"] == uname:
            lu["role"] = role
    add_audit(u["username"], f"Změněna role uživatele '{uname}' -> {role}")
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
            payload = {
                "display_name": body.get("display_name", user.get("display_name")),
                "pin": body.get("pin", user.get("pin", "1234")),
                "language": body.get("language", user.get("language", "cs")),
                "theme": body.get("theme", user.get("theme", "dark")),
            }
            q = supabase.table("users").update(payload).eq("username", user["username"])
            if not IS_MASTER_NODE:
                q = q.eq("node_id", NODE_ID)
            q.execute()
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
    add_audit(user["username"], "Spuštěn reset průvodce nastavením")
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
    ver = body.get("version", OTA_VERSION_DEFAULT)
    log = body.get("changelog", "")
    STATE["config"]["ota_version"] = ver
    STATE["config"]["ota_notes"] = log
    STATE["ota_manifest"] = {"latest_version": ver, "changelog": log, "released_at": now_iso()}
    for nid, n in STATE.get("fleet_nodes", {}).items():
        if nid != "master":
            n["force_ota_sync"] = True
            n["ota_version"] = ver
    add_audit(user["username"], f"Publikována OTA verze {ver}")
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
        "status": "pending",
        "created_at": now_iso(),
    }
    if supabase:
        try:
            supabase.table("fleet_orders").upsert(order, on_conflict="id").execute()
        except Exception:
            pass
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
    if FLEET_SYNC_TOKEN and not hmac.compare_digest(
        request.headers.get("X-Fleet-Token", "").encode("utf-8"),
        FLEET_SYNC_TOKEN.encode("utf-8"),
    ):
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
        "ota_version": STATE["config"].get("ota_version", OTA_VERSION_DEFAULT),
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
    if supabase:
        try:
            supabase.table("fleet_nodes").upsert(body, on_conflict="node_id").execute()
        except Exception:
            pass
    save_state(STATE, sync_hf=False)
    return {"ok": True, "directive": directive}


@app.post("/api/fleet/orders")
async def fleet_orders_rx(request: Request):
    _verify_fleet(request)
    order = await request.json()
    order.setdefault("status", "pending")
    if supabase:
        try:
            supabase.table("fleet_orders").upsert(order, on_conflict="id").execute()
        except Exception:
            pass
    STATE.setdefault("fleet_orders", []).insert(0, order)
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/fleet/error")
async def fleet_error_rx(request: Request):
    _verify_fleet(request)
    entry = await request.json()
    if supabase:
        try:
            supabase.table("fleet_errors").upsert(entry, on_conflict="id").execute()
        except Exception:
            pass
    STATE.setdefault("fleet_errors", []).insert(0, entry)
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
    node_obj = {
        "node_id": nid,
        "instance_name": body.get("instance_name") or f"VaultGrid ({nid})",
        "edition": DEFAULT_EDITION_TAG,
        "base_url": body.get("base_url") or f"https://{nid}.onrender.com",
        "plan": plan,
        "quota_mb": PLANS[plan]["quota_mb"],
        "modules": PLANS[plan]["modules"],
        "status": "setup_pending",
        "version": APP_VERSION,
        "ota_version": STATE["config"].get("ota_version", OTA_VERSION_DEFAULT),
        "storage_used_mb": 0,
        "users_count": 0,
        "files_count": 0,
        "force_reset": False,
        "force_ota_sync": False,
        "last_seen": now_iso(),
    }
    STATE.setdefault("fleet_nodes", {})[nid] = node_obj
    if supabase:
        try:
            supabase.table("fleet_nodes").upsert(node_obj, on_conflict="node_id").execute()
        except Exception:
            pass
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
    if supabase:
        try:
            supabase.table("fleet_nodes").upsert(node, on_conflict="node_id").execute()
        except Exception:
            pass
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/fleet/orders/resolve")
async def fleet_order_res(request: Request):
    u = require_user(request)
    if not (IS_MASTER_NODE or u.get("role") == "superadmin"):
        raise HTTPException(status_code=403)
    body = await request.json()
    order_id = body.get("order_id")
    STATE["fleet_orders"] = [o for o in STATE.get("fleet_orders", []) if o.get("id") != order_id]
    if supabase and order_id:
        try:
            supabase.table("fleet_orders").update({"status": "approved", "resolved_at": now_iso()}).eq("id", order_id).execute()
        except Exception:
            pass
    nid = body.get("node_id")
    plan = body.get("plan", "pro")
    if nid in STATE.get("fleet_nodes", {}) and plan in PLANS:
        STATE["fleet_nodes"][nid]["plan"] = plan
        STATE["fleet_nodes"][nid]["quota_mb"] = PLANS[plan]["quota_mb"]
        STATE["fleet_nodes"][nid]["modules"] = PLANS[plan]["modules"]
        if supabase:
            try:
                supabase.table("fleet_nodes").upsert(STATE["fleet_nodes"][nid], on_conflict="node_id").execute()
            except Exception:
                pass
    save_state(STATE, sync_hf=True)
    return {"ok": True}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
