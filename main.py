import os
import io
import re
import hmac
import json
import html
import uuid
import time
import math
import struct
import shutil
import base64
import secrets
import hashlib
import zipfile
import mimetypes
import threading
import urllib.request
import urllib.parse
import urllib.error
from datetime import datetime, date, timezone, timedelta
from typing import Optional, Dict, Any, List

from fastapi import FastAPI, Request, Response, UploadFile, File, Form, HTTPException, Header
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware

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

try:
    from pypdf import PdfReader
    PYPDF_AVAILABLE = True
except Exception:
    PdfReader = None
    PYPDF_AVAILABLE = False

try:
    from PIL import Image
    PIL_AVAILABLE = True
except Exception:
    Image = None
    PIL_AVAILABLE = False

# ==============================================================================
# 1. KONFIGURACE PROSTŘEDÍ & MULTI-TENANT IZOLACE (NODE_ID)
# ==============================================================================
APP_VERSION = "31.0.0-APEX-TITAN"
OTA_VERSION_DEFAULT = "31.0.0-titan"
NODE_ID = os.getenv("NODE_ID", "master").strip().lower() or "master"
IS_MASTER_NODE = (NODE_ID == "master")

DEFAULT_INSTANCE_NAME = os.getenv(
    "INSTANCE_NAME",
    "VaultGrid Cloud" if IS_MASTER_NODE else f"VaultGrid ({NODE_ID})",
).strip()
DEFAULT_EDITION_TAG = os.getenv(
    "EDITION_TAG",
    "APEX Titan OS" if IS_MASTER_NODE else "by VaultGrid",
).strip()
PUBLIC_URL = os.getenv("RENDER_EXTERNAL_URL", os.getenv("NODE_URL", "")).strip().rstrip("/")
FLEET_MASTER_URL = os.getenv("FLEET_MASTER_URL", "").strip().rstrip("/")
FLEET_SYNC_TOKEN = os.getenv("FLEET_SYNC_TOKEN", "vaultgrid-apex-platinum-sync").strip()

MASTER_ADMIN_USER = os.getenv("ADMIN_USER", "admin").strip()
MASTER_ADMIN_PASS = os.getenv("ADMIN_PASS", "admin123").strip()

# Hugging Face Storage Pool
HF_TOKEN = os.getenv("HF_TOKEN", "").strip()
HF_REPO_ID = os.getenv("HF_REPO_ID", "31quadratto/nxt-link-storage").strip()
HF_REPO_TYPE = os.getenv("HF_REPO_TYPE", "dataset").strip()
HF_STORAGE_POOL = [
    r.strip() for r in os.getenv("HF_STORAGE_POOL", HF_REPO_ID).split(",") if r.strip()
] or [HF_REPO_ID]

# Supabase Primární Databáze
SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip()
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "").strip()

# Volitelná externí API (VaultAI, Render Provisioner, Netlify, TMDB, Webhook)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
RENDER_API_KEY = os.getenv("RENDER_API_KEY", "").strip()
RENDER_OWNER_ID = os.getenv("RENDER_OWNER_ID", "").strip()
RENDER_REPO_URL = os.getenv("RENDER_REPO_URL", "").strip()
NETLIFY_WEBHOOK_SECRET = os.getenv("NETLIFY_WEBHOOK_SECRET", "").strip()
TMDB_API_KEY = os.getenv("TMDB_API_KEY", "").strip()
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "").strip()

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

EDITABLE_EXTENSIONS = {"txt", "md", "py", "html", "htm", "css", "js", "json", "csv", "xml", "yml", "yaml"}
VIDEO_EXTENSIONS = {"mp4", "mov", "avi", "webm", "mkv"}
AUDIO_EXTENSIONS = {"mp3", "wav", "flac", "ogg", "m4a"}
IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp", "svg"}

WARPDROP_ROOMS: Dict[str, Dict[str, Any]] = {}
LOCAL_STATE_FILE = f"/tmp/vaultgrid_v31_{NODE_ID}.json"
LOCAL_BLOB_DIR = f"/tmp/vaultgrid_blobs_{NODE_ID}"
os.makedirs(LOCAL_BLOB_DIR, exist_ok=True)
BOOT_TS = time.time()
STATE_LOCK = threading.RLock()
COLD_HYDRATION_STATUS = {"completed": False, "restored": 0, "failed": 0, "last_run": None}

# ==============================================================================
# 2. TARIFY, KVÓTY A LOKALIZACE (CS / EN / DE / SK)
# ==============================================================================
PLANS: Dict[str, Dict[str, Any]] = {
    "free": {
        "id": "free", "name": "Starter Free", "quota_mb": 2048, "max_users": 10,
        "price_label": "0 Kč / měs.",
        "modules": ["vfs", "code_studio", "live_html", "vaultdrop", "warpdrop", "vaultdocs"],
    },
    "pro": {
        "id": "pro", "name": "Pro Workstation", "quota_mb": 51200, "max_users": 50,
        "price_label": "199 Kč / měs.",
        "modules": ["vfs", "code_studio", "live_html", "vaultdrop", "warpdrop", "vaultcrypt", "webdav", "vaultflix", "vaultbeats", "vaultai", "2fa"],
    },
    "business": {
        "id": "business", "name": "Business Cloud", "quota_mb": 204800, "max_users": 250,
        "price_label": "599 Kč / měs.",
        "modules": ["vfs", "code_studio", "live_html", "vaultdrop", "warpdrop", "vaultcrypt", "webdav", "raid1", "vaultrules", "vaultbackup", "worm_shield", "rest_api", "vaultai", "2fa", "whitelabel"],
    },
    "nxt_school": {
        "id": "nxt_school", "name": "NXT School Edition", "quota_mb": 512000, "max_users": 2000,
        "price_label": "Školní licence",
        "modules": ["vfs", "code_studio", "live_html", "vaultdrop", "warpdrop", "vaultcrypt", "webdav", "vaultflix", "vaultdocs", "nxt_school", "vaultai", "whitelabel"],
    },
    "enterprise": {
        "id": "enterprise", "name": "Enterprise TITAN", "quota_mb": 2097152, "max_users": 999999,
        "price_label": "Individuální",
        "modules": ["vfs", "code_studio", "live_html", "vaultdrop", "warpdrop", "vaultcrypt", "webdav", "raid1", "chunked_50gb", "vaultrules", "vaultbackup", "worm_shield", "rest_api", "root_cli", "vaultai", "2fa", "nxt_school", "whitelabel", "fleet_control"],
    },
}

I18N: Dict[str, Dict[str, str]] = {
    "cs": {"lang_name": "Čeština", "welcome_title": "Vítejte ve VaultGrid OS", "welcome_sub": "Průvodce prvním spuštěním vaší cloudové pracovní stanice a NAS úložiště.", "next": "Pokračovat", "back": "Zpět", "finish_btn": "Dokončit a spustit VaultGrid OS"},
    "en": {"lang_name": "English", "welcome_title": "Welcome to VaultGrid OS", "welcome_sub": "First-boot setup wizard for your cloud workstation and NAS.", "next": "Continue", "back": "Back", "finish_btn": "Launch VaultGrid OS"},
    "de": {"lang_name": "Deutsch", "welcome_title": "Willkommen bei VaultGrid OS", "welcome_sub": "Ersteinrichtung Ihrer Cloud-Workstation.", "next": "Weiter", "back": "Zurück", "finish_btn": "VaultGrid OS starten"},
    "sk": {"lang_name": "Slovenčina", "welcome_title": "Vitajte vo VaultGrid OS", "welcome_sub": "Sprievodca prvým spustením vašej cloudovej pracovnej stanice.", "next": "Pokračovať", "back": "Späť", "finish_btn": "Spustiť VaultGrid OS"},
}


# ==============================================================================
# 3. KRYPTOGRAFIE (VAULTCRYPT AES-256 + RFC 6238 2FA TOTP + SESSION HMAC)
# ==============================================================================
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
    s_b = str(stored).strip().encode("utf-8")
    r_b = raw.encode("utf-8")
    return (
        hmac.compare_digest(s_b, r_b)
        or hmac.compare_digest(s_b, sha256_plain(raw).encode("utf-8"))
        or hmac.compare_digest(s_b, sha256_salted(raw).encode("utf-8"))
    )


def xor_seal_bytes(data: bytes, pin: str) -> bytes:
    key = hashlib.sha256(f"vg_vault_{NODE_ID}_{pin}".encode("utf-8")).digest()
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(data))


def _derive_vc_keys(password: str, salt: bytes) -> tuple[bytes, bytes]:
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000, dklen=64)
    return dk[:32], dk[32:]


def _keystream_xor(data: bytes, enc_key: bytes, nonce: bytes) -> bytes:
    out = bytearray(len(data))
    counter, pos, total = 0, 0, len(data)
    while pos < total:
        block = hashlib.sha256(enc_key + nonce + counter.to_bytes(8, "big")).digest()
        chunk_len = min(32, total - pos)
        for i in range(chunk_len):
            out[pos + i] = data[pos + i] ^ block[i]
        pos += chunk_len
        counter += 1
    return bytes(out)


def vaultcrypt_encrypt(raw_data: bytes, password: str) -> bytes:
    magic = b"VGCRYPT1"
    salt, nonce = secrets.token_bytes(16), secrets.token_bytes(16)
    enc_key, mac_key = _derive_vc_keys(password, salt)
    ciphertext = _keystream_xor(raw_data, enc_key, nonce)
    tag = hmac.new(mac_key, magic + salt + nonce + ciphertext, hashlib.sha256).digest()
    return magic + salt + nonce + tag + ciphertext


def vaultcrypt_decrypt(blob: bytes, password: str) -> bytes:
    if len(blob) < 72 or not blob.startswith(b"VGCRYPT1"):
        raise ValueError("Neplatný formát zašifrovaného souboru VaultCrypt.")
    magic, salt, nonce, tag, ciphertext = blob[:8], blob[8:24], blob[24:40], blob[40:72], blob[72:]
    enc_key, mac_key = _derive_vc_keys(password, salt)
    expected_tag = hmac.new(mac_key, magic + salt + nonce + ciphertext, hashlib.sha256).digest()
    if not hmac.compare_digest(tag, expected_tag):
        raise ValueError("Chybné dešifrovací heslo nebo poškozená data.")
    return _keystream_xor(ciphertext, enc_key, nonce)


# --- 2FA TOTP (RFC 6238 bez externích knihoven) ---
def totp_generate_secret() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode("ascii").rstrip("=")


def totp_code_at(secret_b32: str, counter: int) -> str:
    padded = secret_b32.upper() + "=" * ((8 - len(secret_b32) % 8) % 8)
    key = base64.b32decode(padded, casefold=True)
    msg = struct.pack(">Q", counter)
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code_int = struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7FFFFFFF
    return f"{code_int % 1_000_000:06d}"


def totp_verify(secret_b32: str, code: str) -> bool:
    clean = re.sub(r"\D", "", str(code or ""))
    if len(clean) != 6 or not secret_b32:
        return False
    now_step = int(time.time() // 30)
    for delta in (-1, 0, 1):
        try:
            expected = totp_code_at(secret_b32, now_step + delta)
            if hmac.compare_digest(clean.encode("utf-8"), expected.encode("utf-8")):
                return True
        except Exception:
            return False
    return False


def totp_uri(username: str, secret_b32: str, issuer: str) -> str:
    lbl = urllib.parse.quote(f"{issuer}:{username}")
    iss = urllib.parse.quote(issuer)
    return f"otpauth://totp/{lbl}?secret={secret_b32}&issuer={iss}&digits=6&period=30"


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


# ==============================================================================
# 4. SUPABASE USER REPOSITORY (users + nxt_users + profiles + accounts)
# ==============================================================================
def _normalize_user_row(r: Dict[str, Any], table_name: str) -> Optional[Dict[str, Any]]:
    uname = str(r.get("username") or r.get("email") or r.get("login") or "").strip()
    if not uname:
        return None
    raw_role = str(r.get("role") or "").strip().lower()
    if IS_MASTER_NODE and uname.lower() == MASTER_ADMIN_USER.lower():
        role = "superadmin"
    elif raw_role in ("superadmin", "admin", "editor", "member", "teacher", "student"):
        role = raw_role
    elif raw_role in ("uzivatel", "user"):
        role = "member"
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
        "totp_secret": str(r.get("totp_secret") or ""),
        "totp_enabled": bool(r.get("totp_enabled", False)),
        "node_id": str(r.get("node_id") or NODE_ID).strip().lower(),
        "source": f"supabase:{table_name}",
        "created_at": str(r.get("created_at") or now_iso()),
    }


def sb_list_users() -> List[Dict[str, Any]]:
    users: List[Dict[str, Any]] = []
    if supabase:
        # Klientské uzly čtou STRIKTNĚ jen své uživatele z tabulky users (podle node_id == NODE_ID)
        tables = ("users", "nxt_users") if IS_MASTER_NODE else ("users",)
        for table_name in tables:
            try:
                q = supabase.table(table_name).select("*")
                if table_name == "users":
                    q = q.eq("node_id", NODE_ID)
                res = q.limit(2000).execute()
                for r in (res.data or []):
                    if table_name == "users":
                        row_node = str(r.get("node_id") or "").strip().lower()
                        if row_node != NODE_ID:
                            continue
                    norm = _normalize_user_row(r, table_name)
                    if norm and not any(u["username"].lower() == norm["username"].lower() for u in users):
                        users.append(norm)
            except Exception:
                continue

    for lu in STATE.get("local_users", []):
        if str(lu.get("node_id") or NODE_ID).strip().lower() != NODE_ID:
            continue
        idx = next((i for i, u in enumerate(users) if u["username"].lower() == lu["username"].lower()), None)
        if idx is None:
            safe_lu = dict(lu)
            safe_lu["role"] = str(safe_lu.get("role") or "member")
            safe_lu["display_name"] = str(safe_lu.get("display_name") or safe_lu["username"])
            safe_lu["source"] = "node_local"
            users.append(safe_lu)
        else:
            users[idx]["role"] = str(lu.get("role") or users[idx]["role"])
            if lu.get("totp_enabled"):
                users[idx]["totp_enabled"] = True
                users[idx]["totp_secret"] = lu.get("totp_secret", "")

    if IS_MASTER_NODE and not any(u["username"].lower() == MASTER_ADMIN_USER.lower() for u in users):
        users.insert(0, {
            "id": "u_master_root", "username": MASTER_ADMIN_USER, "display_name": "SuperAdmin Root",
            "email": "root@vaultgrid.cloud", "password_hash": sha256_plain(MASTER_ADMIN_PASS),
            "role": "superadmin", "pin": "1234", "language": "cs", "theme": "dark",
            "totp_secret": "", "totp_enabled": False, "node_id": "master",
            "source": "master_env", "created_at": now_iso(),
        })
    return users


def sb_authenticate(username_or_email: str, password: str) -> Optional[Dict[str, Any]]:
    ident = username_or_email.strip().lower()
    if not ident:
        return None

    if IS_MASTER_NODE and ident == MASTER_ADMIN_USER.lower() and hmac.compare_digest(password.encode("utf-8"), MASTER_ADMIN_PASS.encode("utf-8")):
        found = next((u for u in sb_list_users() if u["username"].lower() == ident), None)
        if found:
            found["role"] = "superadmin"
            return found

    if supabase:
        tables = ("users", "nxt_users") if IS_MASTER_NODE else ("users",)
        for table_name in tables:
            try:
                q = supabase.table(table_name).select("*")
                if table_name == "users":
                    q = q.eq("node_id", NODE_ID)
                res = q.limit(2000).execute()
                for r in (res.data or []):
                    if table_name == "users" and str(r.get("node_id") or "").strip().lower() != NODE_ID:
                        continue
                    uname = str(r.get("username") or "").strip().lower()
                    email = str(r.get("email") or "").strip().lower()
                    if ident in (uname, email):
                        stored_pw = str(r.get("password_hash") or r.get("password") or r.get("pass") or "")
                        if check_password_match(password, stored_pw):
                            norm = _normalize_user_row(r, table_name)
                            if norm:
                                lu = next((x for x in STATE.get("local_users", []) if x["username"].lower() == norm["username"].lower()), None)
                                if lu:
                                    norm["role"] = str(lu.get("role") or norm["role"])
                                    if lu.get("totp_enabled"):
                                        norm["totp_enabled"] = True
                                        norm["totp_secret"] = lu.get("totp_secret", "")
                            return norm
            except Exception:
                continue

    for lu in STATE.get("local_users", []):
        if str(lu.get("node_id") or NODE_ID).strip().lower() != NODE_ID:
            continue
        if ident in (lu["username"].lower(), lu.get("email", "").lower()):
            if check_password_match(password, lu.get("password_hash", "")):
                safe_lu = dict(lu)
                safe_lu["role"] = str(safe_lu.get("role") or "member")
                return safe_lu

    ident = username_or_email.strip().lower()
    if not ident:
        return None

    if IS_MASTER_NODE and ident == MASTER_ADMIN_USER.lower() and hmac.compare_digest(password.encode("utf-8"), MASTER_ADMIN_PASS.encode("utf-8")):
        found = next((u for u in sb_list_users() if u["username"].lower() == ident), None)
        if found:
            found["role"] = "superadmin"
            return found

    if supabase:
        for table_name in ("users", "nxt_users", "profiles", "accounts"):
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
                            norm = _normalize_user_row(r, table_name)
                            if norm:
                                lu = next((x for x in STATE.get("local_users", []) if x["username"].lower() == norm["username"].lower()), None)
                                if lu and lu.get("totp_enabled") and not norm.get("totp_enabled"):
                                    norm["totp_enabled"] = True
                                    norm["totp_secret"] = lu.get("totp_secret", "")
                            return norm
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
    username: str, display_name: str, password: str,
    role: str = "member", email: str = "", pin: str = "1234",
) -> Dict[str, Any]:
    pw_hash = sha256_plain(password)
    clean_email = email.strip() or f"{username}@{NODE_ID}.vaultgrid"
    clean_role = role if role in ("superadmin", "admin", "editor", "member", "teacher", "student") else "member"
    record = {
        "username": username, "display_name": display_name, "email": clean_email,
        "password_hash": pw_hash, "role": clean_role, "pin": pin,
        "language": STATE["config"].get("language", "cs"),
        "theme": STATE["config"].get("theme", "dark"),
        "totp_secret": "", "totp_enabled": False,
        "node_id": NODE_ID, "created_at": now_iso(),
    }
    inserted_to_sb = False
    if supabase:
        for attempt in (
            lambda: supabase.table("users").upsert(record, on_conflict="node_id,username").execute(),
            lambda: supabase.table("users").insert(record).execute(),
            lambda: supabase.table("users").insert({k: v for k, v in record.items() if k not in ("totp_secret", "totp_enabled")}).execute(),
            lambda: supabase.table("nxt_users").insert({"username": username, "password": password, "role": "admin" if clean_role in ("admin", "superadmin") else "uzivatel"}).execute(),
        ):
            try:
                attempt()
                inserted_to_sb = True
                break
            except Exception:
                continue

    user_obj = {"id": f"u_{uuid.uuid4().hex[:8]}", **record, "source": "supabase:users" if inserted_to_sb else "node_local"}
    with STATE_LOCK:
        STATE.setdefault("local_users", [])
        STATE["local_users"] = [u for u in STATE["local_users"] if u["username"].lower() != username.lower()]
        STATE["local_users"].append(user_obj)
    save_state(STATE, sync_hf=True)
    return user_obj


# ==============================================================================
# 5. VÝCHOZÍ DATA, STAV & PERZISTENCE (HF + SUPABASE + COLD START SYNC)
# ==============================================================================
def default_seed_files() -> List[Dict[str, Any]]:
    return [
        {
            "id": "fld_docs", "name": "Dokumenty & Projekty", "type": "folder",
            "parent_id": None, "locked": False, "encrypted": False, "trashed": False,
            "acl": "team", "allowed_users": [], "tags": ["prace"], "share_token": "",
            "size_bytes": 0, "versions": [], "created_at": now_iso(), "updated_at": now_iso(),
        },
        {
            "id": "fld_media", "name": "Média & Filmy", "type": "folder",
            "parent_id": None, "locked": False, "encrypted": False, "trashed": False,
            "acl": "team", "allowed_users": [], "tags": ["media"], "share_token": "",
            "size_bytes": 0, "versions": [], "created_at": now_iso(), "updated_at": now_iso(),
        },
        {
            "id": "fld_vault", "name": "Šifrovaný Trezor (PIN)", "type": "folder",
            "parent_id": None, "locked": True, "encrypted": True, "trashed": False,
            "acl": "private", "allowed_users": [], "tags": ["trezor"], "share_token": "",
            "size_bytes": 0, "versions": [], "created_at": now_iso(), "updated_at": now_iso(),
        },
        {
            "id": "file_readme_md", "name": "Vitejte_VaultGrid.md", "type": "file", "mime": "text/markdown",
            "parent_id": "fld_docs", "slug": "vitejte-vaultgrid", "locked": False, "encrypted": False,
            "trashed": False, "acl": "team", "allowed_users": [], "tags": ["dokumentace"],
            "share_token": uuid.uuid4().hex[:10], "size_bytes": 420,
            "hf_repo": HF_STORAGE_POOL[0], "hf_path": "", "versions": [],
            "inline_content": "# VaultGrid OS APEX TITAN (v31.0)\n\nVítejte ve své cloudové pracovní stanici.\n\n## Novinky v31:\n- **VaultAI:** Chytré hledání a analýza dokumentů i PDF\n- **VaultDocs:** Poznámky a týmové dokumenty s historií revizí\n- **2FA TOTP:** Zabezpečení účtu přes Google/Microsoft Authenticator\n- **WORM Shield:** Ochrana záloh proti ransomwaru\n- **NXT School:** Školní odevzdávací úkoly s termíny\n",
            "created_at": now_iso(), "updated_at": now_iso(),
        },
        {
            "id": "file_index_html", "name": "index.html", "type": "file", "mime": "text/html",
            "parent_id": None, "slug": f"{NODE_ID}-portal", "locked": False, "encrypted": False,
            "trashed": False, "acl": "public", "allowed_users": [], "tags": ["web"],
            "share_token": uuid.uuid4().hex[:10], "size_bytes": 620, "views": 1,
            "hf_repo": HF_STORAGE_POOL[0], "hf_path": "", "versions": [],
            "inline_content": f"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <title>{html.escape(DEFAULT_INSTANCE_NAME)} — VaultSites Live</title>
  <link rel="stylesheet" href="style.css">
</head>
<body>
  <div class="glass-hero">
    <span class="badge">VAULTSITES LIVE • {html.escape(NODE_ID.upper())}</span>
    <h1>{html.escape(DEFAULT_INSTANCE_NAME)}</h1>
    <p>Produkční cloudová pracovní stanice VaultGrid OS {APP_VERSION}.</p>
  </div>
</body>
</html>""",
            "created_at": now_iso(), "updated_at": now_iso(),
        },
        {
            "id": "file_style_css", "name": "style.css", "type": "file", "mime": "text/css",
            "parent_id": None, "slug": f"{NODE_ID}-style", "locked": False, "encrypted": False,
            "trashed": False, "acl": "public", "allowed_users": [], "tags": ["web"],
            "share_token": uuid.uuid4().hex[:10], "size_bytes": 430,
            "hf_repo": HF_STORAGE_POOL[0], "hf_path": "", "versions": [],
            "inline_content": """body { margin: 0; min-height: 100vh; display: grid; place-items: center; background: #040711; color: #f8fafc; font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", sans-serif; }
.glass-hero { background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.16); backdrop-filter: blur(30px); padding: 44px; border-radius: 28px; text-align: center; max-width: 580px; box-shadow: 0 28px 70px rgba(0,0,0,0.55); }
.badge { font-size: 11px; letter-spacing: 0.08em; padding: 5px 12px; border-radius: 99px; background: rgba(56,189,248,0.14); color: #38bdf8; border: 1px solid rgba(56,189,248,0.35); }
h1 { margin: 16px 0 10px; font-size: 32px; background: linear-gradient(135deg, #38bdf8, #a855f7); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }""",
            "created_at": now_iso(), "updated_at": now_iso(),
        },
    ]


def default_pools() -> List[Dict[str, Any]]:
    return [
        {
            "id": f"pool_{i+1}", "repo_id": repo,
            "label": "Primary Cloud Pool (HF-01)" if i == 0 else f"Secondary Pool (HF-0{i+1})",
            "quota_gb": 300, "is_active_write": (i == 0),
        }
        for i, repo in enumerate(HF_STORAGE_POOL)
    ]


def default_state() -> Dict[str, Any]:
    default_plan = "enterprise" if IS_MASTER_NODE else "free"
    sample_files = default_seed_files()
    fleet_nodes = {}
    if IS_MASTER_NODE:
        fleet_nodes["master"] = {
            "node_id": "master", "instance_name": DEFAULT_INSTANCE_NAME, "edition": DEFAULT_EDITION_TAG,
            "base_url": PUBLIC_URL or "https://vault-grid.onrender.com",
            "plan": "enterprise", "quota_mb": PLANS["enterprise"]["quota_mb"],
            "modules": PLANS["enterprise"]["modules"], "status": "online",
            "version": APP_VERSION, "ota_version": OTA_VERSION_DEFAULT,
            "storage_used_mb": 0.1, "users_count": 1, "files_count": len(sample_files),
            "force_reset": False, "force_ota_sync": False, "last_seen": now_iso(),
        }

    return {
        "config": {
            "node_id": NODE_ID, "is_master": IS_MASTER_NODE,
            "setup_completed": True if IS_MASTER_NODE else False,
            "instance_name": DEFAULT_INSTANCE_NAME, "edition_tag": DEFAULT_EDITION_TAG,
            "brand_logo_url": "", "accent_color": "#38bdf8",
            "language": "cs", "theme": "dark",
            "plan": default_plan, "quota_mb": PLANS[default_plan]["quota_mb"],
            "modules": PLANS[default_plan]["modules"],
            "fleet_master_url": FLEET_MASTER_URL,
            "ota_version": OTA_VERSION_DEFAULT,
            "ota_notes": f"VaultGrid OS {APP_VERSION} • VaultAI + 2FA TOTP + HTTP 206 Streaming + WORM Shield + Render Auto-Provision",
            "created_at": now_iso(),
        },
        "local_users": [], "user_quotas_mb": {},
        "files": sample_files, "storage_pools": default_pools(),
        "raid1_folders": [], "vault_drops": [],
        "backup_profiles": [], "backup_snapshots": [],
        "vault_rules": [], "api_tokens": [], "leecher_logs": [],
        "watch_progress": {}, "ai_index": {}, "school_assignments": [],
        "docs_notes": [
            {"id": "doc_1", "title": "Poznámky ke startu VaultGrid OS", "content": "Zde můžete psát týmové poznámky, dokumentaci nebo checklisty v Markdownu.", "author": "system", "updated_at": now_iso()}
        ],
        "chat_messages": [
            {"id": "msg_1", "sender": "system", "text": f"Vítejte ve VaultChat na uzlu {NODE_ID} ({APP_VERSION})!", "at": now_iso()}
        ],
        "audit_logs": [
            {"id": "log_1", "actor": "system", "level": "INFO", "action": "BOOT", "detail": f"Inicializace jádra {APP_VERSION}", "at": now_iso()}
        ],
        "fleet_nodes": fleet_nodes, "fleet_orders": [], "fleet_errors": [],
        "ota_manifest": {"latest_version": OTA_VERSION_DEFAULT, "channel": "stable", "released_at": now_iso(), "changelog": f"VaultGrid OS {APP_VERSION}"},
    }


def _hf_state_path() -> str:
    return f"tenants/{NODE_ID}/system_state.json"


def _sync_vfs_to_supabase(files: List[Dict[str, Any]]) -> None:
    if not supabase or not files:
        return
    rows = []
    for f in files:
        rows.append({
            "id": f["id"], "node_id": NODE_ID, "name": f["name"], "type": f["type"],
            "mime": f.get("mime", "application/octet-stream"), "parent_id": f.get("parent_id"),
            "slug": f.get("slug", ""), "acl": f.get("acl", "private"),
            "allowed_users": f.get("allowed_users", []), "share_token": f.get("share_token", ""),
            "locked": bool(f.get("locked", False)), "encrypted": bool(f.get("encrypted", False)),
            "trashed": bool(f.get("trashed", False)), "size_bytes": int(f.get("size_bytes", 0)),
            "hf_repo": f.get("hf_repo", ""), "hf_path": f.get("hf_path", ""),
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
    data["config"].setdefault("brand_logo_url", "")
    data["config"].setdefault("accent_color", "#38bdf8")
    if IS_MASTER_NODE:
        data["config"]["setup_completed"] = True
        data["config"]["plan"] = "enterprise"
        data["config"]["quota_mb"] = PLANS["enterprise"]["quota_mb"]
        data["config"]["modules"] = PLANS["enterprise"]["modules"]
        data["config"]["edition_tag"] = "APEX Titan OS"
    if not data.get("files"):
        data["files"] = default_seed_files()
    if not data.get("storage_pools"):
        data["storage_pools"] = default_pools()
    for k, v in (
        ("local_users", []), ("user_quotas_mb", {}), ("raid1_folders", []),
        ("vault_drops", []), ("backup_profiles", []), ("backup_snapshots", []),
        ("vault_rules", []), ("api_tokens", []), ("leecher_logs", []),
        ("watch_progress", {}), ("ai_index", {}), ("school_assignments", []),
        ("docs_notes", []), ("chat_messages", []), ("audit_logs", []),
        ("fleet_nodes", {}), ("fleet_orders", []), ("fleet_errors", []),
    ):
        data.setdefault(k, v)
    return data
      for t in data.get("api_tokens", []):
        if "label" not in t:
            t["label"] = t.get("name", "API Token")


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
            dl = hf_hub_download(repo_id=HF_STORAGE_POOL[0], filename=_hf_state_path(), repo_type=HF_REPO_TYPE, token=HF_TOKEN)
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
                path_or_fileobj=LOCAL_STATE_FILE, path_in_repo=_hf_state_path(),
                repo_id=HF_STORAGE_POOL[0], repo_type=HF_REPO_TYPE,
                commit_message=f"Sync VFS state ({NODE_ID})",
            )
        except Exception:
            pass


STATE: Dict[str, Any] = load_state()


# ==============================================================================
# 6. MULTI-POOL 7TB, RAID-1, VAULTAI INDEXER, RENDER API & FLEET TELEMETRIE
# ==============================================================================
def get_active_write_repo() -> str:
    pools = STATE.get("storage_pools") or default_pools()
    ordered = sorted(pools, key=lambda x: 0 if x.get("is_active_write") else 1)
    files = [f for f in STATE.get("files", []) if not f.get("trashed")]
    for p in ordered:
        repo = p.get("repo_id", "")
        cap_b = int(p.get("quota_gb", 300)) * (1024 ** 3)
        used_b = sum(int(f.get("size_bytes", 0)) for f in files if f.get("hf_repo") == repo)
        if used_b < (cap_b * 0.90):
            return repo
    return ordered[0]["repo_id"] if ordered else HF_STORAGE_POOL[0]


def get_mirror_repo(primary_repo: str) -> str:
    for p in STATE.get("storage_pools", []):
        if p.get("repo_id") and p["repo_id"] != primary_repo:
            return p["repo_id"]
    return ""


def _folder_path_str(folder_id: Optional[str]) -> str:
    if not folder_id:
        return "/"
    chain = []
    ptr = next((f for f in STATE["files"] if f["id"] == folder_id), None)
    while ptr:
        chain.insert(0, ptr["name"])
        ptr = next((f for f in STATE["files"] if f["id"] == ptr.get("parent_id")), None) if ptr.get("parent_id") else None
    return "/" + "/".join(chain) if chain else "/"


def _ensure_folder_path(path_str: str) -> Optional[str]:
    clean = path_str.strip("/")
    if not clean:
        return None
    cur_pid = None
    for part in clean.split("/"):
        existing = next((f for f in STATE["files"] if f["type"] == "folder" and not f.get("trashed") and (f.get("parent_id") or None) == cur_pid and f["name"] == part), None)
        if existing:
            cur_pid = existing["id"]
        else:
            nid = f"fld_{uuid.uuid4().hex[:8]}"
            STATE["files"].append({
                "id": nid, "name": part, "type": "folder", "parent_id": cur_pid,
                "locked": False, "encrypted": False, "trashed": False, "acl": "team",
                "allowed_users": [], "tags": [], "share_token": "", "size_bytes": 0,
                "versions": [], "created_at": now_iso(), "updated_at": now_iso(),
            })
            cur_pid = nid
    return cur_pid


def is_folder_raid1(folder_id: Optional[str]) -> bool:
    raid_ids = set(STATE.get("raid1_folders", []))
    if "/" in raid_ids or "__ROOT__" in raid_ids:
        return True
    ptr_id = folder_id
    while ptr_id:
        if ptr_id in raid_ids:
            return True
        p = next((f for f in STATE["files"] if f["id"] == ptr_id), None)
        ptr_id = p.get("parent_id") if p else None
    return False


def apply_vault_rules(filename: str, parent_id: Optional[str]) -> tuple[Optional[str], List[str]]:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    cur_path = _folder_path_str(parent_id)
    dest_pid, tags = parent_id, []
    for r in STATE.get("vault_rules", []):
        r_ext = (r.get("ext") or "").strip().lower().lstrip(".")
        r_src = (r.get("src_folder") or "").strip()
        if r_ext and r_ext != ext:
            continue
        if r_src and r_src != cur_path:
            continue
        if r.get("dest_folder"):
            dest_pid = _ensure_folder_path(r["dest_folder"])
        if r.get("add_tag"):
            t = re.sub(r"[^a-zA-Z0-9áčďéěíňóřšťúůýžÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ_-]", "", r["add_tag"].strip().lstrip("#")).lower()
            if t and t not in tags:
                tags.append(t)
    return dest_pid, tags


def _upload_blob_with_raid1(local_path: str, fid: str, safe_name: str, raid1: bool = False) -> Dict[str, str]:
    repo_target = get_active_write_repo()
    hf_path = f"tenants/{NODE_ID}/files/{fid}_{safe_name}"
    res = {"hf_repo": "", "hf_path": "", "mirror_repo": "", "mirror_path": ""}
    if hf_api and repo_target:
        try:
            hf_api.upload_file(path_or_fileobj=local_path, path_in_repo=hf_path, repo_id=repo_target, repo_type=HF_REPO_TYPE, commit_message=f"Upload {safe_name} ({NODE_ID})")
            res["hf_repo"] = repo_target
            res["hf_path"] = hf_path
        except Exception as exc:
            report_error_to_fleet("hf_upload", str(exc))

    if raid1 and hf_api and res["hf_path"]:
        m_repo = get_mirror_repo(repo_target)
        if m_repo:
            try:
                hf_api.upload_file(path_or_fileobj=local_path, path_in_repo=hf_path, repo_id=m_repo, repo_type=HF_REPO_TYPE, commit_message=f"RAID-1 Mirror {safe_name} ({NODE_ID})")
                res["mirror_repo"] = m_repo
                res["mirror_path"] = hf_path
            except Exception:
                pass
    return res


def index_item_for_ai(item: Dict[str, Any], raw_bytes: Optional[bytes] = None) -> None:
    """Extrahuje text (z textových souborů i PDF) do interního VaultAI indexu."""
    if item.get("type") != "file" or item.get("encrypted"):
        return
    name = item.get("name", "")
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    text = ""
    if "inline_content" in item and item["inline_content"]:
        text = str(item["inline_content"])
    elif raw_bytes is not None:
        if ext in EDITABLE_EXTENSIONS:
            text = raw_bytes.decode("utf-8", errors="ignore")
        elif ext == "pdf" and PYPDF_AVAILABLE:
            try:
                reader = PdfReader(io.BytesIO(raw_bytes))
                text = "\n".join((page.extract_text() or "") for page in reader.pages[:20])
            except Exception:
                text = ""
    if text:
        STATE.setdefault("ai_index", {})[item["id"]] = {
            "name": name,
            "snippet": text[:4000],
            "indexed_at": now_iso(),
        }


def ai_query_assistant(prompt: str) -> Dict[str, Any]:
    """VaultAI: Kombinuje fulltextový index + externí LLM (Gemini / Groq / OpenAI) s lokálním fallbackem."""
    q = prompt.strip()
    q_words = [w.lower() for w in re.findall(r"[\wáčďéěíňóřšťúůýžÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ]+", q) if len(w) >= 2]
    matches: List[Dict[str, Any]] = []
    for f in STATE.get("files", []):
        if f.get("trashed") or f.get("type") != "file":
            continue
        idx_entry = STATE.get("ai_index", {}).get(f["id"], {})
        hay = (f["name"] + " " + " ".join(f.get("tags", [])) + " " + str(f.get("inline_content", "")) + " " + idx_entry.get("snippet", "")).lower()
        score = sum(hay.count(w) for w in q_words)
        if score > 0:
            matches.append({"id": f["id"], "name": f["name"], "score": score, "snippet": (idx_entry.get("snippet") or str(f.get("inline_content", "")))[:350]})
    matches.sort(key=lambda x: x["score"], reverse=True)
    top = matches[:5]

    context_txt = "\n\n".join(f"Soubor: {m['name']}\nObsah: {m['snippet']}" for m in top) or "Žádné přímé shody v souborech."
    sys_prompt = f"Jsi VaultAI asistent v systému VaultGrid OS (uzel {NODE_ID}). Odpověz česky, stručně a prakticky na základě nalezených souborů:\n\n{context_txt}"

    # 1. Gemini API
    if GEMINI_API_KEY:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={urllib.parse.quote(GEMINI_API_KEY)}"
            payload = {"contents": [{"parts": [{"text": sys_prompt + "\n\nDotaz uživatele: " + q}]}]}
            req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(req, timeout=15) as r:
                d = json.loads(r.read().decode("utf-8"))
                ans = d["candidates"][0]["content"]["parts"][0]["text"]
                return {"answer": ans, "provider": "Gemini Flash", "matches": top}
        except Exception:
            pass

    # 2. Groq nebo OpenAI API
    for key, endpoint, model, pname in (
        (GROQ_API_KEY, "https://api.groq.com/openai/v1/chat/completions", "llama-3.3-70b-versatile", "Groq Llama 3.3"),
        (OPENAI_API_KEY, "https://api.openai.com/v1/chat/completions", "gpt-4o-mini", "OpenAI GPT-4o-mini"),
    ):
        if key:
            try:
                payload = {"model": model, "messages": [{"role": "system", "content": sys_prompt}, {"role": "user", "content": q}]}
                req = urllib.request.Request(endpoint, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"}, method="POST")
                with urllib.request.urlopen(req, timeout=15) as r:
                    d = json.loads(r.read().decode("utf-8"))
                    ans = d["choices"][0]["message"]["content"]
                    return {"answer": ans, "provider": pname, "matches": top}
            except Exception:
                pass

    # 3. Lokální Zero-API fallback
    if top:
        lines = "\n".join(f"• {m['name']} (shoda {m['score']}x)" for m in top)
        ans = f"Lokální VaultAI index nalezl {len(top)} nejrelevantnějších souborů:\n{lines}\n\n(Pro pokročilé AI souhrny a generování webů stačí přidat GEMINI_API_KEY nebo GROQ_API_KEY do Render ENV.)"
    else:
        ans = "V indexovaných souborech nebyla nalezena žádná shoda pro tento dotaz."
    return {"answer": ans, "provider": "VaultAI Local Index", "matches": top}


def render_create_web_service(node_id: str, instance_name: str, env_vars: Dict[str, str]) -> Dict[str, Any]:
    """Automatické vytvoření klientského serveru přes Render REST API."""
    if not (RENDER_API_KEY and RENDER_OWNER_ID and RENDER_REPO_URL):
        return {"created": False, "reason": "RENDER_API_KEY / RENDER_OWNER_ID / RENDER_REPO_URL nejsou nastaveny — použijte vygenerované ENV."}
    payload = {
        "type": "web_service",
        "name": f"vaultgrid-{node_id}",
        "ownerId": RENDER_OWNER_ID,
        "repo": RENDER_REPO_URL,
        "autoDeploy": "yes",
        "branch": "main",
        "envVars": [{"key": k, "value": v} for k, v in env_vars.items()],
        "serviceDetails": {
            "env": "python",
            "plan": "free",
            "envSpecificDetails": {
                "buildCommand": "pip install -r requirements.txt",
                "startCommand": "uvicorn main:app --host 0.0.0.0 --port $PORT",
            },
        },
    }
    try:
        req = urllib.request.Request(
            "https://api.render.com/v1/services",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Authorization": f"Bearer {RENDER_API_KEY}", "Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            svc = data.get("service", data)
            svc_url = svc.get("serviceDetails", {}).get("url") or f"https://vaultgrid-{node_id}.onrender.com"
            return {"created": True, "service_id": svc.get("id", ""), "url": svc_url}
    except Exception as exc:
        return {"created": False, "reason": f"Render API chyba: {exc}"}


def hydrate_missing_blobs() -> None:
    if not (hf_hub_download and HF_TOKEN):
        COLD_HYDRATION_STATUS["completed"] = True
        COLD_HYDRATION_STATUS["last_run"] = now_iso()
        return

    restored, failed = 0, 0
    with STATE_LOCK:
        candidates = [
            f for f in STATE.get("files", [])
            if f.get("type") == "file" and not f.get("trashed")
            and f.get("hf_path") and f.get("hf_repo") and "inline_content" not in f and not f.get("is_chunked")
        ]

    for item in candidates:
        safe_name = os.path.basename(item.get("name") or "file.bin")
        expected_lp = item.get("local_path") or os.path.join(LOCAL_BLOB_DIR, f"{item['id']}_{safe_name}")
        if os.path.exists(expected_lp):
            continue
        try:
            dl = hf_hub_download(repo_id=item["hf_repo"], filename=item["hf_path"], repo_type=HF_REPO_TYPE, token=HF_TOKEN)
            os.makedirs(os.path.dirname(expected_lp), exist_ok=True)
            shutil.copy2(dl, expected_lp)
            item["local_path"] = expected_lp
            restored += 1
        except Exception:
            failed += 1

    # Doindexace textových/PDF souborů pro VaultAI
    for f in STATE.get("files", []):
        if f.get("type") == "file" and not f.get("trashed") and f["id"] not in STATE.get("ai_index", {}):
            if "inline_content" in f:
                index_item_for_ai(f)
            elif f.get("local_path") and os.path.exists(f["local_path"]) and os.path.getsize(f["local_path"]) < 5 * 1024 * 1024:
                try:
                    with open(f["local_path"], "rb") as fp:
                        index_item_for_ai(f, fp.read())
                except Exception:
                    pass

    COLD_HYDRATION_STATUS["completed"] = True
    COLD_HYDRATION_STATUS["restored"] = restored
    COLD_HYDRATION_STATUS["failed"] = failed
    COLD_HYDRATION_STATUS["last_run"] = now_iso()


def add_audit(actor: str, action: str, level: str = "INFO", detail: str = "") -> None:
    ts = now_iso()
    with STATE_LOCK:
        STATE.setdefault("audit_logs", []).insert(0, {"id": f"log_{uuid.uuid4().hex[:6]}", "actor": actor, "level": level, "action": action, "detail": detail or action, "at": ts})
        STATE["audit_logs"] = STATE["audit_logs"][:150]
    if WEBHOOK_URL and level in ("WARN", "ALERT"):
        try:
            body = json.dumps({"content": f"[VaultGrid {NODE_ID} {level}] {ts} | {actor} | {action}: {detail}"}).encode("utf-8")
            req = urllib.request.Request(WEBHOOK_URL, data=body, headers={"Content-Type": "application/json"})
            urllib.request.urlopen(req, timeout=3)
        except Exception:
            pass


def get_storage_used_bytes() -> int:
    return sum(int(f.get("size_bytes", 0)) for f in STATE.get("files", []) if f.get("type") == "file" and not f.get("trashed"))


def _post_json_quiet(url: str, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    try:
        req = urllib.request.Request(url, data=json.dumps(payload, default=_json_default).encode("utf-8"), headers={"Content-Type": "application/json", "X-Fleet-Token": FLEET_SYNC_TOKEN}, method="POST")
        with urllib.request.urlopen(req, timeout=5) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def report_error_to_fleet(path: str, message: str) -> None:
    entry = {"id": uuid.uuid4().hex[:8], "node_id": NODE_ID, "path": path, "message": message[:400], "created_at": now_iso()}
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
        "storage_used_mb": used_mb, "users_count": users_count,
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
                for row in (supabase.table("fleet_nodes").select("*").execute().data or []):
                    if row.get("node_id") and row["node_id"] != "master":
                        STATE["fleet_nodes"][row["node_id"]] = row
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
# 7. FASTAPI & AUTH
# ==============================================================================
app = FastAPI(title=f"VaultGrid OS {APP_VERSION}", version=APP_VERSION)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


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
    return next((u for u in sb_list_users() if u["username"].lower() == uname), None)


def require_user(request: Request) -> Dict[str, Any]:
    u = current_user(request)
    if not u:
        raise HTTPException(status_code=401, detail="Nepřihlášený uživatel")
    return u


def resolve_api_token(auth_header: Optional[str]) -> Optional[str]:
    if not (auth_header and auth_header.startswith("Bearer ")):
        return None
    tok = auth_header.replace("Bearer ", "", 1).strip()
    match = next((t for t in STATE.get("api_tokens", []) if t.get("token") == tok), None)
    return match.get("owner") if match else None


def can_access_item(user: Dict[str, Any], item: Dict[str, Any]) -> bool:
    if user.get("role") in ("superadmin", "admin", "teacher"):
        return True
    acl = item.get("acl", "private")
    if acl in ("public", "team"):
        return True
    allowed = [x.lower() for x in item.get("allowed_users", [])]
    return user.get("username", "").lower() in allowed# ==============================================================================
# 8. SPOLEČNÝ DESIGN SYSTEM (WHITE-LABEL + OMV TITAN DARK/LIGHT UI)
# ==============================================================================
UNIFIED_CSS = r"""
:root {
  --bg-app: #070b12;
  --bg-sidebar: #0c121e;
  --bg-card: #111928;
  --bg-elevated: #172133;
  --bg-modal: rgba(14, 21, 36, 0.96);
  --hover: rgba(255, 255, 255, 0.055);
  --active: rgba(56, 189, 248, 0.14);
  --border: rgba(255, 255, 255, 0.09);
  --border-hi: rgba(56, 189, 248, 0.45);
  --text: #f1f5f9;
  --muted: #94a3b8;
  --accent: __ACCENT_COLOR__;
  --accent-2: #4f46e5;
  --ok: #10b981;
  --warn: #f59e0b;
  --err: #ef4444;
}
[data-theme="light"] {
  --bg-app: #eef2f6;
  --bg-sidebar: #ffffff;
  --bg-card: #ffffff;
  --bg-elevated: #f8fafc;
  --bg-modal: rgba(255, 255, 255, 0.98);
  --hover: rgba(15, 23, 42, 0.05);
  --active: rgba(2, 132, 199, 0.12);
  --border: rgba(15, 23, 42, 0.1);
  --border-hi: rgba(2, 132, 199, 0.45);
  --text: #0f172a;
  --muted: #475569;
  --accent: __ACCENT_COLOR__;
  --accent-2: #4f46e5;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  color: var(--text);
  background: radial-gradient(circle at 15% 10%, rgba(56,189,248,0.09), transparent 35%), var(--bg-app);
  font-size: 13.5px;
  min-height: 100vh;
}
.panel {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 14px;
  box-shadow: 0 12px 32px rgba(0, 0, 0, 0.28);
}
.btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 6px;
  padding: 8px 13px; border-radius: 9px; border: 1px solid var(--border);
  background: var(--bg-elevated); color: var(--text); font-size: 12.5px; font-weight: 600;
  cursor: pointer; text-decoration: none; transition: 0.14s; white-space: nowrap;
}
.btn:hover { border-color: var(--border-hi); background: var(--hover); }
.btn-primary { background: linear-gradient(135deg, var(--accent), var(--accent-2)); border: none; color: #fff; }
.btn-primary:hover { filter: brightness(1.08); }
.btn-ok { background: rgba(16, 185, 129, 0.18); border-color: rgba(16, 185, 129, 0.45); color: #34d399; }
.btn-warn { background: rgba(245, 158, 11, 0.16); border-color: rgba(245, 158, 11, 0.45); color: #fbbf24; }
.btn-danger { background: rgba(239, 68, 68, 0.15); border-color: rgba(239, 68, 68, 0.4); color: #fca5a5; }
.btn-sm { padding: 5px 10px; font-size: 11.5px; border-radius: 7px; }
.input, select, textarea {
  width: 100%; padding: 9px 12px; border-radius: 9px;
  border: 1px solid var(--border); background: var(--bg-app);
  color: var(--text); font-size: 13px; outline: none;
}
.input:focus, select:focus, textarea:focus { border-color: var(--accent); }
.pill {
  display: inline-flex; align-items: center; gap: 5px; padding: 3px 9px; border-radius: 99px;
  font-size: 11px; font-weight: 600; border: 1px solid var(--border); background: var(--bg-elevated);
}
.pill-ok { color: #34d399; border-color: rgba(16, 185, 129, 0.38); background: rgba(16, 185, 129, 0.12); }
.pill-accent { color: var(--accent); border-color: var(--border-hi); background: rgba(56, 189, 248, 0.12); }
.pill-warn { color: #fbbf24; border-color: rgba(245, 158, 11, 0.38); background: rgba(245, 158, 11, 0.12); }
.pill-err { color: #fca5a5; border-color: rgba(239, 68, 68, 0.4); background: rgba(239, 68, 68, 0.12); }
.mono { font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
.toast-stack { position: fixed; bottom: 20px; right: 20px; z-index: 3500; display: flex; flex-direction: column; gap: 8px; }
.toast-item {
  padding: 11px 15px; border-radius: 11px; background: var(--bg-modal); border: 1px solid var(--border-hi);
  box-shadow: 0 14px 34px rgba(0,0,0,0.48); font-size: 13px; display: flex; align-items: center; gap: 12px;
}
"""

# ==============================================================================
# 9. KOMPLETNÍ WHITE-LABEL OOBE PRŮVODCE (/setup)
# ==============================================================================
SETUP_WIZARD_HTML = r"""<!DOCTYPE html>
<html lang="cs" data-theme="dark">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>VaultGrid OS — Průvodce prvním spuštěním</title>
  <style>__CSS__
    body { display: flex; align-items: center; justify-content: center; padding: 24px; }
    .wizard { width: 100%; max-width: 820px; padding: 34px; }
    .progress { display: grid; grid-template-columns: repeat(6, 1fr); gap: 8px; margin-bottom: 24px; }
    .bar { height: 5px; border-radius: 99px; background: rgba(255,255,255,0.1); transition: 0.2s; }
    .bar.on { background: linear-gradient(90deg, var(--accent), var(--accent-2)); }
    .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin: 14px 0; }
    @media (max-width: 680px) { .grid-2 { grid-template-columns: 1fr; } }
    .sel-card { padding: 15px; border-radius: 12px; border: 1px solid var(--border); background: var(--bg-elevated); cursor: pointer; transition: 0.15s; }
    .sel-card:hover { border-color: var(--border-hi); }
    .sel-card.active { border-color: var(--accent); background: var(--active); }
    .step { display: none; }
    .step.active { display: block; }
    .field { margin-bottom: 13px; }
    .field label { display: block; font-size: 12px; color: var(--muted); margin-bottom: 5px; }
  </style>
</head>
<body>
  <div class="panel wizard">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:16px; flex-wrap:wrap; gap:8px;">
      <span class="pill pill-accent">VaultGrid OS v31.0 TITAN • OOBE Průvodce nastavením</span>
      <span class="pill mono">NODE: __NODE_ID__</span>
    </div>
    <div class="progress">
      <div class="bar on" id="b1"></div><div class="bar" id="b2"></div><div class="bar" id="b3"></div>
      <div class="bar" id="b4"></div><div class="bar" id="b5"></div><div class="bar" id="b6"></div>
    </div>

    <div class="step active" id="s1">
      <h1 id="w-title" style="margin:0 0 6px; font-size:23px;">Vítejte ve VaultGrid OS</h1>
      <p id="w-sub" style="margin:0 0 16px; color:var(--muted);">Zvolte výchozí jazyk a region systému pro tuto cloudovou stanici.</p>
      <div class="grid-2">
        <div class="sel-card active" data-lang="cs" onclick="pickLang('cs')"><strong>Čeština</strong><div style="font-size:12px; color:var(--muted);">Česká republika (CS)</div></div>
        <div class="sel-card" data-lang="en" onclick="pickLang('en')"><strong>English</strong><div style="font-size:12px; color:var(--muted);">International (EN)</div></div>
        <div class="sel-card" data-lang="de" onclick="pickLang('de')"><strong>Deutsch</strong><div style="font-size:12px; color:var(--muted);">Deutschland / Österreich (DE)</div></div>
        <div class="sel-card" data-lang="sk" onclick="pickLang('sk')"><strong>Slovenčina</strong><div style="font-size:12px; color:var(--muted);">Slovenská republika (SK)</div></div>
      </div>
    </div>

    <div class="step" id="s2">
      <h2 style="margin:0 0 6px;">White-Label Identita & Vzhled</h2>
      <p style="margin:0 0 14px; color:var(--muted);">Přizpůsobte název, firemní/školní logo a akcentovou barvu.</p>
      <div class="grid-2">
        <div class="field"><label>Název instance</label><input class="input" id="c-name" value="__DEFAULT_NAME__"></div>
        <div class="field"><label>Podtitul / Edice</label><input class="input" id="c-ed" value="__DEFAULT_EDITION__"></div>
      </div>
      <div class="grid-2">
        <div class="field"><label>URL vlastního loga (volitelné)</label><input class="input" id="c-logo" placeholder="https://mojefirma.cz/logo.png"></div>
        <div class="field"><label>Hlavní barva (Accent)</label><input class="input" type="color" id="c-accent" value="#38bdf8" style="height:40px; padding:4px;"></div>
      </div>
      <div class="field"><label>Výchozí motiv rozhraní</label>
        <select id="c-theme" onchange="document.documentElement.setAttribute('data-theme', this.value)">
          <option value="dark">OMV Dark (Tmavý profesionální)</option>
          <option value="light">OMV Light (Světlý čistý)</option>
        </select>
      </div>
    </div>

    <div class="step" id="s3">
      <h2 style="margin:0 0 6px;">Volba edice a propojení s UniFi Fleet Control</h2>
      <div class="grid-2">
        <div class="sel-card active" data-plan="free" onclick="pickPlan('free')"><strong>Starter Free</strong><div style="font-size:12px; color:var(--accent);">2 GB • VFS, Docs, Studio, WarpDrop</div></div>
        <div class="sel-card" data-plan="pro" onclick="pickPlan('pro')"><strong>Pro Workstation</strong><div style="font-size:12px; color:var(--accent);">50 GB • WebDAV Z:\, VaultAI, 2FA</div></div>
        <div class="sel-card" data-plan="nxt_school" onclick="pickPlan('nxt_school')"><strong>NXT School Edition</strong><div style="font-size:12px; color:var(--accent);">500 GB • Třídní úkoly & 2000 účtů</div></div>
        <div class="sel-card" data-plan="enterprise" onclick="pickPlan('enterprise')"><strong>Enterprise TITAN</strong><div style="font-size:12px; color:var(--accent);">2 TB • RAID-1, 50GB Chunked, WORM Shield</div></div>
      </div>
      <div class="field"><label>URL centrálního Master serveru (UniFi Fleet Control)</label><input class="input" id="c-master" value="__FLEET_MASTER__" placeholder="https://vault-grid.onrender.com"></div>
    </div>

    <div class="step" id="s4">
      <h2 style="margin:0 0 6px;">Konfigurace služeb & ochrany dat</h2>
      <div class="sel-card" style="margin-bottom:10px; cursor:default;">
        <label style="display:flex; align-items:center; gap:10px; cursor:pointer;">
          <input type="checkbox" id="c-raid" checked style="width:auto;">
          <span><strong>Aktivovat Cloud RAID-1 & WORM Ransomware Shield</strong></span>
        </label>
      </div>
      <div class="sel-card" style="margin-bottom:10px; cursor:default;">
        <label style="display:flex; align-items:center; gap:10px; cursor:pointer;">
          <input type="checkbox" id="c-webdav" checked style="width:auto;">
          <span><strong>Aktivovat hierarchický WebDAV (Z:\) & PWA Instalaci</strong></span>
        </label>
      </div>
      <div class="sel-card" style="cursor:default;">
        <label style="display:flex; align-items:center; gap:10px; cursor:pointer;">
          <input type="checkbox" id="c-ai" checked style="width:auto;">
          <span><strong>Aktivovat VaultAI indexaci dokumentů (PDF/Text) & WarpDrop P2P</strong></span>
        </label>
      </div>
    </div>

    <div class="step" id="s5">
      <h2 style="margin:0 0 6px;">Vytvoření účtu správce (Supabase)</h2>
      <div class="grid-2">
        <div class="field"><label>Přihlašovací jméno</label><input class="input" id="u-login" value="admin"></div>
        <div class="field"><label>Celé / Zobrazované jméno</label><input class="input" id="u-name" value="Administrátor"></div>
      </div>
      <div class="grid-2">
        <div class="field"><label>Heslo</label><input class="input" type="password" id="u-pass" value="admin123"></div>
        <div class="field"><label>4místný bezpečnostní PIN trezoru</label><input class="input mono" id="u-pin" maxlength="4" value="1234"></div>
      </div>
    </div>

    <div class="step" id="s6">
      <h2 style="margin:0 0 6px;">Souhrn nastavení před spuštěním</h2>
      <div id="sum" style="padding:16px; border-radius:12px; background:var(--bg-elevated); border:1px solid var(--border); line-height:1.9; font-size:13px;"></div>
    </div>

    <div id="wiz-err" style="display:none; margin-top:14px; padding:10px; border-radius:10px; background:rgba(239,68,68,0.14); border:1px solid rgba(239,68,68,0.38); color:#fca5a5;"></div>

    <div style="display:flex; justify-content:space-between; align-items:center; margin-top:22px; padding-top:16px; border-top:1px solid var(--border);">
      <button class="btn" id="btn-back" onclick="nav(-1)" style="visibility:hidden;">Zpět</button>
      <span style="font-size:12px; color:var(--muted);">Krok <span id="step-idx">1</span> / 6</span>
      <button class="btn btn-primary" id="btn-next" onclick="nav(1)">Pokračovat</button>
    </div>
  </div>
  <script>
    const DICT = __I18N_JSON__;
    let step = 1, lang = 'cs', plan = 'free';
    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    function pickLang(l) {
      lang = l;
      document.querySelectorAll('[data-lang]').forEach(e => e.classList.toggle('active', e.dataset.lang === l));
      const t = DICT[l] || DICT.cs;
      document.getElementById('w-title').textContent = t.welcome_title;
      document.getElementById('w-sub').textContent = t.welcome_sub;
      document.getElementById('btn-back').textContent = t.back;
      document.getElementById('btn-next').textContent = step === 6 ? t.finish_btn : t.next;
    }
    function pickPlan(p) {
      plan = p;
      document.querySelectorAll('[data-plan]').forEach(e => e.classList.toggle('active', e.dataset.plan === p));
    }
    function nav(d) {
      if (step === 6 && d === 1) { submitSetup(); return; }
      step = Math.max(1, Math.min(6, step + d));
      for (let i = 1; i <= 6; i++) {
        document.getElementById('s' + i).classList.toggle('active', i === step);
        document.getElementById('b' + i).classList.toggle('on', i <= step);
      }
      document.getElementById('step-idx').textContent = step;
      document.getElementById('btn-back').style.visibility = step > 1 ? 'visible' : 'hidden';
      const t = DICT[lang] || DICT.cs;
      document.getElementById('btn-next').textContent = step === 6 ? t.finish_btn : t.next;
      if (step === 6) {
        document.getElementById('sum').innerHTML = `
          <div><strong>NODE ID:</strong> <span class="mono">__NODE_ID__</span></div>
          <div><strong>Instance:</strong> ${esc(document.getElementById('c-name').value)} (${esc(document.getElementById('c-ed').value)})</div>
          <div><strong>Jazyk & Motiv:</strong> ${esc(lang.toUpperCase())} • ${esc(document.getElementById('c-theme').value)}</div>
          <div><strong>Edice / Tarif:</strong> ${esc(plan.toUpperCase())}</div>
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
            brand_logo_url: document.getElementById('c-logo').value,
            accent_color: document.getElementById('c-accent').value,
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
        else { errBox.textContent = 'Nepodařilo se uložit nastavení.'; errBox.style.display = 'block'; }
      } catch (e) {
        errBox.textContent = 'Chyba komunikace se serverem.'; errBox.style.display = 'block';
      } finally { btn.disabled = false; }
    }
  </script>
</body>
</html>
"""

# ==============================================================================
# 10. LOGIN SCREEN (S PODPOROU 2FA TOTP & WHITE-LABEL LOGA)
# ==============================================================================
LOGIN_HTML = r"""<!DOCTYPE html>
<html lang="cs" data-theme="__THEME__">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link rel="manifest" href="/manifest.json">
  <title>__BRAND_MAIN__ — Přihlášení</title>
  <style>__CSS__
    body { display: flex; align-items: center; justify-content: center; padding: 20px; }
    .auth-box { width: 100%; max-width: 430px; padding: 34px; }
    .field { margin-bottom: 15px; }
    .field label { display: block; font-size: 12px; color: var(--muted); margin-bottom: 5px; }
  </style>
</head>
<body>
  <div class="panel auth-box">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:20px; padding-bottom:14px; border-bottom:1px solid var(--border); gap:10px;">
      <div style="display:flex; align-items:center; gap:10px;">
        __BRAND_LOGO__
        <div>
          <div style="font-size:20px; font-weight:800;">__BRAND_MAIN__</div>
          <div style="font-size:12px; color:var(--muted); margin-top:2px;">__BRAND_SUB__ • <span class="mono">__NODE_ID__</span></div>
        </div>
      </div>
      <span class="pill pill-ok">SUPABASE AUTH</span>
    </div>
    <div id="err" style="display:none; padding:10px; border-radius:10px; background:rgba(239,68,68,0.14); border:1px solid rgba(239,68,68,0.35); color:#fca5a5; font-size:12.5px; margin-bottom:14px;"></div>
    <form onsubmit="login(event)">
      <div class="field"><label>Uživatelské jméno nebo e-mail</label><input class="input" id="u" autocomplete="username" required placeholder="admin"></div>
      <div class="field"><label>Heslo</label><input class="input" type="password" id="p" autocomplete="current-password" required placeholder="••••••••"></div>
      <div class="field" id="totp-row" style="display:none;">
        <label style="color:var(--accent);">2FA Ověřovací kód (Google / Microsoft Authenticator)</label>
        <input class="input mono" id="totp" maxlength="6" inputmode="numeric" placeholder="000000" style="letter-spacing:6px; text-align:center; font-size:18px;">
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
          body: JSON.stringify({
            username: document.getElementById('u').value,
            password: document.getElementById('p').value,
            totp_code: document.getElementById('totp').value
          })
        });
        const d = await r.json().catch(() => ({}));
        if (r.ok) {
          window.location.href = '/';
        } else if (d.requires_2fa) {
          document.getElementById('totp-row').style.display = 'block';
          document.getElementById('totp').focus();
          el.style.display = 'block';
          el.textContent = 'Účet má aktivní 2FA. Zadejte 6místný kód z aplikace.';
        } else {
          el.style.display = 'block';
          el.textContent = d.detail || 'Neplatné přihlašovací údaje.';
        }
      } catch (err) {
        el.style.display = 'block'; el.textContent = 'Chyba spojení se serverem.';
      }
    }
  </script>
</body>
</html>
"""

# ==============================================================================
# 11. HLAVNÍ WORKSTATION UI (OMV TITAN OS v31 — HTML LAYOUT)
# ==============================================================================
WORKSTATION_HTML = r"""<!DOCTYPE html>
<html lang="cs" data-theme="__THEME__">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link rel="manifest" href="/manifest.json">
  <meta name="theme-color" content="#0c121e">
  <title>__BRAND_MAIN__ — VaultGrid OS TITAN</title>
  <style>__CSS__
    .app-layout { display: grid; grid-template-columns: 272px 1fr; min-height: 100vh; }
    @media (max-width: 980px) { .app-layout { grid-template-columns: 1fr; } }

    .sidebar {
      background: var(--bg-sidebar); border-right: 1px solid var(--border);
      padding: 15px 11px; display: flex; flex-direction: column; justify-content: space-between;
      position: sticky; top: 0; height: 100vh; overflow-y: auto;
    }
    @media (max-width: 980px) { .sidebar { position: static; height: auto; } }
    .sec-title { font-size: 10px; text-transform: uppercase; letter-spacing: 0.08em; color: var(--muted); margin: 12px 0 4px 10px; font-weight: 700; }
    .nav-btn {
      display: flex; align-items: center; gap: 9px; padding: 7px 10px; border-radius: 9px;
      color: var(--muted); font-size: 12.6px; font-weight: 500; cursor: pointer;
      transition: 0.13s; margin-bottom: 2px; border: 1px solid transparent;
    }
    .nav-btn:hover { background: var(--hover); color: var(--text); }
    .nav-btn.active { background: var(--active); color: var(--text); border-color: var(--border-hi); font-weight: 600; }
    .nav-btn svg { width: 15px; height: 15px; stroke: currentColor; fill: none; stroke-width: 2; flex-shrink: 0; }
    .tree-node { display: flex; align-items: center; gap: 6px; padding: 4px 9px; border-radius: 7px; font-size: 12px; color: var(--muted); cursor: pointer; }
    .tree-node:hover, .tree-node.active { background: var(--hover); color: var(--text); }

    .main-col { display: flex; flex-direction: column; min-width: 0; }
    .topbar {
      background: var(--bg-sidebar); border-bottom: 1px solid var(--border);
      padding: 10px 22px; display: flex; align-items: center; justify-content: space-between;
      gap: 12px; flex-wrap: wrap; position: sticky; top: 0; z-index: 50;
    }
    .workspace { padding: 22px; max-width: 1540px; width: 100%; }
    .view { display: none; }
    .view.active { display: block; }

    .kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; margin-bottom: 18px; }
    .kpi-card { padding: 16px; border-radius: 13px; border: 1px solid var(--border); background: var(--bg-card); }
    .kpi-val { font-size: 22px; font-weight: 800; margin: 6px 0 3px; }
    .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
    @media (max-width: 1024px) { .grid-2 { grid-template-columns: 1fr; } }

    .fm-split { display: grid; grid-template-columns: 1fr 290px; gap: 16px; margin-top: 14px; }
    @media (max-width: 1120px) { .fm-split { grid-template-columns: 1fr; } }
    .vfs-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(215px, 1fr)); gap: 12px; }
    .vfs-card { position: relative; padding: 14px; border-radius: 13px; border: 1px solid var(--border); background: var(--bg-card); cursor: pointer; transition: 0.14s; }
    .vfs-card:hover, .vfs-card.inspected { border-color: var(--border-hi); background: rgba(56, 189, 248, 0.08); }
    .vfs-card.selected { border-color: var(--accent); background: rgba(56, 189, 248, 0.15); }
    .vfs-chk { position: absolute; top: 12px; left: 12px; width: 15px; height: 15px; accent-color: var(--accent); }
    .inspector-box { padding: 16px; border-radius: 13px; border: 1px solid var(--border); background: var(--bg-card); height: fit-content; }

    .tool-tabs { display: flex; gap: 6px; flex-wrap: wrap; border-bottom: 1px solid var(--border); padding-bottom: 10px; margin-bottom: 12px; }
    .tool-tab { padding: 6px 12px; border-radius: 8px; border: 1px solid var(--border); background: var(--bg-elevated); color: var(--muted); font-size: 12px; font-weight: 600; cursor: pointer; }
    .tool-tab.active { background: var(--active); border-color: var(--border-hi); color: var(--text); }
    .tool-pane { display: none; }
    .tool-pane.active { display: block; }

    .batch-bar { display: none; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; padding: 10px 14px; border-radius: 11px; margin-top: 12px; background: var(--active); border: 1px solid var(--border-hi); }
    .batch-bar.show { display: flex; }

    .drop-area { border: 1.8px dashed var(--border); border-radius: 12px; padding: 16px; text-align: center; color: var(--muted); font-size: 12.5px; cursor: pointer; transition: 0.14s; }
    .drop-area:hover, .drop-area.over { border-color: var(--accent); background: var(--active); color: var(--text); }

    .tab-bar { display: flex; gap: 6px; overflow-x: auto; padding-bottom: 8px; margin-top: 12px; border-bottom: 1px solid var(--border); }
    .ed-tab { display: inline-flex; align-items: center; gap: 7px; padding: 6px 12px; border-radius: 8px; font-size: 12px; background: var(--bg-elevated); border: 1px solid var(--border); color: var(--muted); cursor: pointer; white-space: nowrap; }
    .ed-tab.active { background: var(--active); color: var(--text); border-color: var(--border-hi); font-weight: 600; }
    .studio-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; height: 490px; margin-top: 12px; }
    @media (max-width: 980px) { .studio-grid { grid-template-columns: 1fr; height: auto; } }
    .editor-box { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 13px; height: 100%; resize: none; line-height: 1.5; }
    .preview-wrap { display: flex; justify-content: center; background: rgba(0,0,0,0.22); border-radius: 10px; border: 1px solid var(--border); overflow: hidden; }
    .preview-box { width: 100%; height: 100%; border: none; background: #fff; }

    .terminal-box { background: #02050c; border: 1px solid var(--border); border-radius: 12px; padding: 15px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 13px; color: #38bdf8; height: 420px; overflow-y: auto; line-height: 1.6; white-space: pre-wrap; }
    .media-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(215px, 1fr)); gap: 14px; }
    .media-card { background: var(--bg-card); border: 1px solid var(--border); border-radius: 12px; overflow: hidden; display: flex; flex-direction: column; justify-content: space-between; }
    .media-poster { height: 155px; background: var(--bg-app); display: flex; align-items: center; justify-content: center; border-bottom: 1px solid var(--border); overflow: hidden; }
    .media-poster img { width: 100%; height: 100%; object-fit: cover; }

    .chat-stream { height: 350px; overflow-y: auto; border: 1px solid var(--border); background: var(--bg-app); border-radius: 10px; padding: 14px; display: flex; flex-direction: column; gap: 10px; margin-bottom: 12px; }
    .chat-msg { padding: 9px 13px; border-radius: 9px; border: 1px solid var(--border); background: var(--bg-card); max-width: 78%; }
    .chat-msg.mine { align-self: flex-end; border-left: 3px solid var(--accent); }

    .meter { height: 7px; border-radius: 99px; background: rgba(255,255,255,0.09); overflow: hidden; margin: 7px 0; }
    .meter-bar { height: 100%; background: linear-gradient(90deg, var(--accent), var(--accent-2)); }

    .modal-bg { position: fixed; inset: 0; background: rgba(2, 6, 15, 0.72); backdrop-filter: blur(10px); display: none; align-items: center; justify-content: center; z-index: 2000; padding: 20px; }
    .modal-bg.open { display: flex; }
    .modal-card { width: 100%; max-width: 620px; padding: 24px; max-height: 90vh; overflow-y: auto; background: var(--bg-modal); }
    .pin-pad { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; max-width: 250px; margin: 14px auto 0; }
    .pin-key { padding: 13px; border-radius: 11px; border: 1px solid var(--border); background: var(--bg-elevated); font-size: 18px; font-weight: 700; cursor: pointer; text-align: center; }
    .pin-key:hover { border-color: var(--accent); background: var(--active); }

    .ctx-menu { position: fixed; z-index: 2500; min-width: 205px; padding: 6px; border-radius: 12px; background: var(--bg-modal); border: 1px solid var(--border-hi); box-shadow: 0 18px 44px rgba(0,0,0,0.55); display: none; flex-direction: column; gap: 2px; }
    .ctx-menu.open { display: flex; }
    .ctx-item { padding: 8px 11px; border-radius: 8px; font-size: 12.5px; cursor: pointer; }
    .ctx-item:hover { background: var(--active); }

    table { width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 8px; }
    th, td { text-align: left; padding: 10px 11px; border-bottom: 1px solid var(--border); }
    th { color: var(--muted); font-weight: 700; font-size: 11px; text-transform: uppercase; letter-spacing: 0.04em; background: var(--bg-elevated); }
  </style>
</head>
<body onclick="closeCtxMenu()">
  <div class="app-layout">
    <aside class="sidebar">
      <div>
        <div style="display:flex; align-items:center; justify-content:space-between; padding:4px 6px 12px; border-bottom:1px solid var(--border); gap:8px;">
          <div style="display:flex; align-items:center; gap:8px; min-width:0;">
            <img id="ui-logo-img" src="" alt="" style="display:none; width:28px; height:28px; border-radius:7px; object-fit:cover;">
            <div style="min-width:0;">
              <div id="ui-brand" style="font-weight:800; font-size:15px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">__BRAND_MAIN__</div>
              <div id="ui-sub" style="font-size:11px; color:var(--muted);">__BRAND_SUB__</div>
            </div>
          </div>
          <span class="pill pill-accent mono" id="ui-node">__NODE_ID__</span>
        </div>

        <div class="sec-title">Základna</div>
        <div class="nav-btn active" data-v="dashboard" onclick="goView('dashboard')">
          <svg viewBox="0 0 24 24"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/></svg>
          <span>Dashboard (OMV Přehled)</span>
        </div>
        <div class="nav-btn" data-v="fleet" onclick="goView('fleet')" id="nav-fleet" style="display:none;">
          <svg viewBox="0 0 24 24"><rect x="2" y="2" width="20" height="8" rx="2"/><rect x="2" y="14" width="20" height="8" rx="2"/><line x1="6" y1="6" x2="6.01" y2="6"/><line x1="6" y1="18" x2="6.01" y2="18"/></svg>
          <span>UniFi Fleet Control</span>
        </div>
        <div class="nav-btn" data-v="vaultai" onclick="goView('vaultai')">
          <svg viewBox="0 0 24 24"><path d="M12 2a4 4 0 014 4v2h2a2 2 0 012 2v8a2 2 0 01-2 2H6a2 2 0 01-2-2v-8a2 2 0 012-2h2V6a4 4 0 014-4z"/></svg>
          <span>VaultAI Asistent</span>
        </div>

        <div class="sec-title">Úložiště & Dokumenty</div>
        <div class="nav-btn" data-v="files" onclick="goView('files')">
          <svg viewBox="0 0 24 24"><path d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z"/></svg>
          <span>Správce souborů (VFS)</span>
        </div>
        <div class="nav-btn" data-v="vaultdocs" onclick="goView('vaultdocs')">
          <svg viewBox="0 0 24 24"><path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>
          <span>VaultDocs (Poznámky)</span>
        </div>
        <div class="nav-btn" data-v="pools" onclick="goView('pools')">
          <svg viewBox="0 0 24 24"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/></svg>
          <span>Storage Pools & RAID-1</span>
        </div>
        <div class="nav-btn" data-v="trash" onclick="goView('trash')">
          <svg viewBox="0 0 24 24"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 01-2 2H8a2 2 0 01-2-2L5 6"/></svg>
          <span>Koš obnovení</span>
          <span class="pill" id="trash-badge" style="margin-left:auto;">0</span>
        </div>

        <div class="sec-title">Přenos & Synchronizace</div>
        <div class="nav-btn" data-v="warpdrop" onclick="goView('warpdrop')">
          <svg viewBox="0 0 24 24"><path d="M5 12.55a11 11 0 0114.08 0"/><path d="M1.42 9a16 16 0 0121.16 0"/><path d="M8.53 16.11a6 6 0 016.95 0"/><line x1="12" y1="20" x2="12.01" y2="20"/></svg>
          <span>WarpDrop P2P (AirDrop)</span>
        </div>
        <div class="nav-btn" data-v="vaultsync" onclick="goView('vaultsync')">
          <svg viewBox="0 0 24 24"><rect x="2" y="3" width="20" height="14" rx="2"/><line x1="2" y1="20" x2="22" y2="20"/></svg>
          <span>VaultSync PC Agent</span>
        </div>
        <div class="nav-btn" data-v="webdav" onclick="goView('webdav')">
          <svg viewBox="0 0 24 24"><line x1="22" y1="12" x2="2" y2="12"/><path d="M5.45 5.11L2 12v6a2 2 0 002 2h16a2 2 0 002-2v-6l-3.45-6.89A2 2 0 0016.76 4H7.24a2 2 0 00-1.79 1.11z"/></svg>
          <span>WebDAV Disk (Z:\)</span>
        </div>
        <div class="nav-btn" data-v="leecher" onclick="goView('leecher')">
          <svg viewBox="0 0 24 24"><polyline points="8 17 12 21 16 17"/><line x1="12" y1="12" x2="12" y2="21"/><path d="M20.88 18.09A5 5 0 0018 9h-1.26A8 8 0 103 16.29"/></svg>
          <span>URL Cloud Stahovač</span>
        </div>

        <div class="sec-title">Média, Web & Škola</div>
        <div class="nav-btn" data-v="vaultflix" onclick="goView('vaultflix')">
          <svg viewBox="0 0 24 24"><rect x="2" y="2" width="20" height="20" rx="2.18"/><line x1="7" y1="2" x2="7" y2="22"/><line x1="17" y1="2" x2="17" y2="22"/><line x1="2" y1="12" x2="22" y2="12"/></svg>
          <span>VaultFlix Cinema</span>
        </div>
        <div class="nav-btn" data-v="vaultbeats" onclick="goView('vaultbeats')">
          <svg viewBox="0 0 24 24"><path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/></svg>
          <span>VaultBeats Hi-Fi</span>
        </div>
        <div class="nav-btn" data-v="gallery" onclick="goView('gallery')">
          <svg viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/></svg>
          <span>VaultPhotos Galerie</span>
        </div>
        <div class="nav-btn" data-v="studio" onclick="goView('studio')">
          <svg viewBox="0 0 24 24"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>
          <span>Code Studio & VaultSites</span>
        </div>
        <div class="nav-btn" data-v="school" onclick="goView('school')">
          <svg viewBox="0 0 24 24"><path d="M22 10v6M2 10l10-5 10 5-10 5z"/><path d="M6 12v5c3 3 9 3 12 0v-5"/></svg>
          <span>NXT School (Úkoly)</span>
        </div>

        <div class="sec-title">Sdílení & Automatizace</div>
        <div class="nav-btn" data-v="vaultdrop" onclick="goView('vaultdrop')">
          <svg viewBox="0 0 24 24"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><line x1="8.59" y1="13.51" x2="15.42" y2="17.49"/><line x1="15.41" y1="6.51" x2="8.59" y2="10.49"/></svg>
          <span>VaultDrop Odkazy</span>
        </div>
        <div class="nav-btn" data-v="vaultbackup" onclick="goView('vaultbackup')">
          <svg viewBox="0 0 24 24"><path d="M19 21H5a2 2 0 01-2-2V5a2 2 0 012-2h11l5 5v11a2 2 0 01-2 2z"/><polyline points="17 21 17 13 7 13 7 21"/></svg>
          <span>Zálohy & WORM Shield</span>
        </div>
        <div class="nav-btn" data-v="vaultrules" onclick="goView('vaultrules')">
          <svg viewBox="0 0 24 24"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
          <span>VaultRules Pravidla</span>
        </div>
        <div class="nav-btn" data-v="apitokens" onclick="goView('apitokens')">
          <svg viewBox="0 0 24 24"><path d="M21 2l-2 2m-7.61 7.61a5.5 5.5 0 11-7.778 7.778 5.5 5.5 0 017.777-7.777zm0 0L15.5 7.5m0 0l3 3L22 7l-3-3"/></svg>
          <span>REST API & Tokeny</span>
        </div>

        <div class="sec-title">Správa systému</div>
        <div class="nav-btn" data-v="users" onclick="goView('users')">
          <svg viewBox="0 0 24 24"><path d="M17 21v-2a4 4 0 00-4-4H5a4 4 0 00-4 4v2"/><circle cx="9" cy="7" r="4"/></svg>
          <span>Uživatelé, Kvóty & 2FA</span>
        </div>
        <div class="nav-btn" data-v="audit" onclick="goView('audit')">
          <svg viewBox="0 0 24 24"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
          <span>Forenzní Audit Log</span>
        </div>
        <div class="nav-btn" data-v="maintenance" onclick="goView('maintenance')">
          <svg viewBox="0 0 24 24"><path d="M14.7 6.3a1 1 0 000 1.4l1.6 1.6a1 1 0 001.4 0l3.77-3.77a6 6 0 01-7.94 7.94l-6.91 6.91a2.12 2.12 0 01-3-3l6.91-6.91a6 6 0 017.94-7.94l-3.76 3.76z"/></svg>
          <span>Údržba & Deduplikace</span>
        </div>
        <div class="nav-btn" data-v="vaultchat" onclick="goView('vaultchat')">
          <svg viewBox="0 0 24 24"><path d="M21 15a2 2 0 01-2 2H7l-4 4V5a2 2 0 012-2h14a2 2 0 012 2z"/></svg>
          <span>VaultChat</span>
        </div>
        <div class="nav-btn" data-v="terminal" onclick="goView('terminal')">
          <svg viewBox="0 0 24 24"><polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/></svg>
          <span>Root Konzole</span>
        </div>
        <div class="nav-btn" data-v="plans" onclick="goView('plans')">
          <svg viewBox="0 0 24 24"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/></svg>
          <span>Tarify & Moduly</span>
        </div>
        <div class="nav-btn" data-v="settings" onclick="goView('settings')">
          <svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 00.33 1.82l.06.06a2 2 0 010 2.83 2 2 0 01-2.83 0l-.06-.06a1.65 1.65 0 00-1.82-.33 1.65 1.65 0 00-1 1.51V21a2 2 0 01-4 0v-.09A1.65 1.65 0 009 19.4a1.65 1.65 0 00-1.82.33l-.06.06a2 2 0 01-2.83-2.83l.06-.06a1.65 1.65 0 00.33-1.82 1.65 1.65 0 00-1.51-1H3a2 2 0 010-4h.09A1.65 1.65 0 004.6 9a1.65 1.65 0 00-.33-1.82l-.06-.06a2 2 0 012.83-2.83l.06.06a1.65 1.65 0 001.82.33H9a1.65 1.65 0 001-1.51V3a2 2 0 014 0v.09a1.65 1.65 0 001 1.51 1.65 1.65 0 001.82-.33l.06-.06a2 2 0 012.83 2.83l-.06.06a1.65 1.65 0 00-.33 1.82V9a1.65 1.65 0 001.51 1H21a2 2 0 010 4h-.09a1.65 1.65 0 00-1.51 1z"/></svg>
          <span>Nastavení, White-Label & OTA</span>
        </div>

        <div class="sec-title">Strom adresářů</div>
        <div id="folder-tree" style="max-height:120px; overflow-y:auto;"></div>
      </div>

      <div style="margin-top:14px;">
        <div style="padding:11px; border-radius:11px; background:var(--bg-elevated); border:1px solid var(--border); margin-bottom:8px;">
          <div style="display:flex; justify-content:space-between; font-size:11.5px;">
            <span style="color:var(--muted);">Kapacita</span>
            <strong id="ui-quota">0 MB</strong>
          </div>
          <div class="meter"><div class="meter-bar" id="ui-meter" style="width:4%;"></div></div>
          <div style="display:flex; justify-content:space-between; font-size:10.5px; color:var(--muted);">
            <span>DB: <strong id="ui-sb-status" style="color:var(--ok);">ONLINE</strong></span>
            <span>Tarif: <strong id="ui-plan">ENTERPRISE</strong></span>
          </div>
        </div>
        <div style="display:flex; gap:6px;">
          <button class="btn btn-sm" style="flex:1;" onclick="quickToggleTheme()">Vzhled</button>
          <button class="btn btn-sm" style="flex:1;" onclick="logout()">Odhlásit</button>
        </div>
      </div>
    </aside>

    <div class="main-col">
      <header class="topbar">
        <div style="flex:1; min-width:220px; display:flex; gap:8px;">
          <input class="input" id="vfs-search" oninput="onSearchInput()" placeholder="Hledat soubory, #štítky nebo dotaz na VaultAI (Ctrl + K)...">
          <button class="btn btn-sm" onclick="openSpotlight()">Ctrl+K</button>
        </div>
        <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
          <span class="pill pill-ok" id="ui-user-pill">SuperAdmin</span>
          <button class="btn btn-sm" id="btn-pwa-install" style="display:none;" onclick="installPwa()">Instalovat App</button>
          <a class="btn btn-sm btn-primary" href="/desktop">OS Desktop</a>
          <a class="btn btn-sm" href="/my-pc">Moje PC</a>
          <a class="btn btn-sm" href="/photos">Mobilní Fotky</a>
<a class="btn btn-sm btn-primary" href="/api/agent/download-exe">Stáhnout .EXE</a>
          <a class="btn btn-sm" href="/photos">Mobilní Fotky</a>
          <a class="btn btn-sm btn-primary" href="/api/agent/download-exe">Stáhnout .EXE</a>
          <button class="btn btn-sm" onclick="goView('vaultai')">VaultAI</button>
          <button class="btn btn-sm" onclick="goView('warpdrop')">WarpDrop P2P</button>
          <button class="btn btn-sm" onclick="goView('webdav')">Disk Z:\</button>
        </div>
      </header>

      <main class="workspace">
        <!-- 0. DASHBOARD -->
        <section class="view active" id="v-dashboard">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:16px;">
            <div>
              <h2 style="margin:0; font-size:20px;">Systémový přehled — VaultGrid OS TITAN</h2>
              <div style="font-size:12px; color:var(--muted);">OMV Monitor, 7 TB Multi-Pool, Cloud RAID-1, VaultAI, 2FA & UniFi Fleet Control.</div>
            </div>
            <div style="display:flex; gap:8px; flex-wrap:wrap;">
              <button class="btn" onclick="goView('files')">Nahrát soubory (50GB+)</button>
              <button class="btn" onclick="goView('vaultai')">Zeptat se VaultAI</button>
              <button class="btn btn-primary" onclick="goView('studio')">Otevřít VaultSites Studio</button>
            </div>
          </div>

          <div class="kpi-grid">
            <div class="kpi-card">
              <div style="font-size:11.5px; color:var(--muted);">Využité úložiště</div>
              <div class="kpi-val" id="dash-storage">0 MB</div>
              <div style="font-size:11.5px; color:var(--accent);" id="dash-quota-sub">Kvóta tarifu</div>
            </div>
            <div class="kpi-card">
              <div style="font-size:11.5px; color:var(--muted);">Multi-Pool & RAID-1</div>
              <div class="kpi-val" id="dash-pools">300 GB</div>
              <div style="font-size:11.5px; color:var(--ok);" id="dash-raid-sub">0 složek v RAID-1</div>
            </div>
            <div class="kpi-card">
              <div style="font-size:11.5px; color:var(--muted);">Uživatelé & 2FA</div>
              <div class="kpi-val" id="dash-users">0</div>
              <div style="font-size:11.5px; color:var(--ok);" id="dash-sb-sub">Databáze připojena</div>
            </div>
            <div class="kpi-card">
              <div style="font-size:11.5px; color:var(--muted);">Položky VFS & AI Index</div>
              <div class="kpi-val" id="dash-files">0</div>
              <div style="font-size:11.5px; color:var(--accent);" id="dash-ota">master • v31.0</div>
            </div>
          </div>

          <div class="grid-2">
            <div class="panel" style="padding:18px;">
              <h3 style="margin:0 0 10px; font-size:15px;">Systémové služby (OMV Daemons)</h3>
              <table>
                <thead><tr><th>Služba</th><th>Endpoint / Zdroj</th><th>Stav</th></tr></thead>
                <tbody>
                  <tr><td><strong>Supabase Auth & DB</strong></td><td class="mono" style="font-size:11.5px;">users / vfs_items</td><td><span class="pill pill-ok" id="svc-sb">BĚŽÍ</span></td></tr>
                  <tr><td><strong>Hugging Face Multi-Pool</strong></td><td class="mono" style="font-size:11.5px;" id="svc-hf-repo">dataset</td><td><span class="pill pill-ok" id="svc-hf">PŘIPOJENO</span></td></tr>
                  <tr><td><strong>Cold Start Blob Sync</strong></td><td class="mono" style="font-size:11.5px;">/tmp/vaultgrid_blobs</td><td><span class="pill pill-ok" id="svc-cold">OK</span></td></tr>
                  <tr><td><strong>VaultAI Indexer & LLM</strong></td><td class="mono" style="font-size:11.5px;" id="svc-ai-prov">Local Index</td><td><span class="pill pill-ok" id="svc-ai">AKTIVNÍ</span></td></tr>
                  <tr><td><strong>HTTP 206 Range Stream</strong></td><td class="mono" style="font-size:11.5px;">/api/files/raw/*</td><td><span class="pill pill-ok">AKTIVNÍ</span></td></tr>
                  <tr><td><strong>WebDAV (LOCK/HIERARCHY)</strong></td><td class="mono" style="font-size:11.5px;">/webdav/</td><td><span class="pill pill-ok">AKTIVNÍ</span></td></tr>
                  <tr><td><strong>UniFi Fleet Control</strong></td><td class="mono" style="font-size:11.5px;">/api/fleet/heartbeat</td><td><span class="pill pill-accent" id="svc-fleet">MASTER NOC</span></td></tr>
                </tbody>
              </table>
            </div>
            <div class="panel" style="padding:18px;">
              <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
                <h3 style="margin:0; font-size:15px;">Poslední události & Audit Log</h3>
                <button class="btn btn-sm" onclick="goView('audit')">Celý Audit</button>
              </div>
              <div id="dash-audit" style="max-height:290px; overflow-y:auto; font-size:12px; color:var(--muted);"></div>
            </div>
          </div>
        </section>

        <!-- 0B. VAULTAI ASISTENT -->
        <section class="view" id="v-vaultai">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:14px;">
            <div>
              <h2 style="margin:0; font-size:20px;">VaultAI — Chytrý asistent nad vašimi dokumenty</h2>
              <div style="font-size:12px; color:var(--muted);">Fulltextové vyhledávání v PDF, Markdownu i kódu + napojení na Gemini / Groq / OpenAI.</div>
            </div>
            <button class="btn btn-sm" onclick="reindexAi()">Přescenovat a indexovat VFS</button>
          </div>
          <div class="panel" style="padding:18px; margin-bottom:16px;">
            <div style="display:flex; gap:8px;">
              <input class="input" id="ai-prompt" placeholder="Např.: Najdi dokument o zálohách nebo shrň naše soubory..." onkeydown="if(event.key==='Enter') askVaultAi()">
              <button class="btn btn-primary" onclick="askVaultAi()">Zeptat se VaultAI</button>
            </div>
            <div id="ai-answer-box" style="display:none; margin-top:14px; padding:14px; border-radius:10px; background:var(--bg-app); border:1px solid var(--border-hi); white-space:pre-wrap; line-height:1.6;"></div>
          </div>
          <div class="panel" style="padding:18px;">
            <h3 style="margin:0 0 8px; font-size:15px;">Nalezené shody v dokumentech & Index (<span id="ai-idx-cnt">0</span> souborů)</h3>
            <div id="ai-matches-wrap" style="color:var(--muted);">Zadejte dotaz výše.</div>
          </div>
        </section>

        <!-- 1. SPRÁVCE SOUBORŮ (VFS) -->
        <section class="view" id="v-files">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
            <div>
              <h2 style="margin:0; font-size:20px;">Správce souborů (VaultGrid VFS)</h2>
              <div id="vfs-crumb" style="font-size:12px; color:var(--muted); margin-top:3px;">/ (Kořenový adresář)</div>
            </div>
            <div style="display:flex; gap:7px; flex-wrap:wrap;">
              <button class="btn btn-sm" id="btn-vfs-up" onclick="vfsGoUp()" style="display:none;">O úroveň výš</button>
              <button class="btn btn-sm" onclick="toggleViewMode()" id="btn-view-mode">Pohled: Mřížka</button>
              <button class="btn btn-sm" onclick="toggleDualPane()" id="btn-dual-pane">Dual-Pane</button>
              <button class="btn btn-sm" onclick="downloadFolderZip()">ZIP složky</button>
              <button class="btn btn-sm" onclick="openNewFolderModal()">+ Nová složka</button>
              <button class="btn btn-sm btn-primary" onclick="openNewFileModal()">+ Nový soubor</button>
            </div>
          </div>

          <div class="panel" style="padding:15px; margin-top:12px;">
            <div class="tool-tabs">
              <button class="tool-tab active" onclick="switchToolTab('tt-chunked', this)">50GB+ Chunked Nahrávání</button>
              <button class="tool-tab" onclick="switchToolTab('tt-standard', this)">Rychlé nahrání + VaultCrypt AES-256</button>
              <button class="tool-tab" onclick="switchToolTab('tt-raid', this)">RAID-1 & Zabezpečení aktuální složky</button>
            </div>
            <div class="tool-pane active" id="tt-chunked">
              <div class="drop-area" id="drop-area" onclick="document.getElementById('chunk-input').click()">
                <strong>Klikněte nebo přetáhněte soubory (až 50 GB+ přes 20MB bloky bez limitu RAM)</strong>
                <div style="margin-top:4px;">Ukládá se do aktivního poolu s podporou RAID-1, VaultRules třídění a VaultAI indexace.</div>
              </div>
              <input type="file" id="chunk-input" multiple style="display:none;" onchange="startChunkedUpload(this.files)">
              <div id="chunk-box" style="display:none; margin-top:12px; padding:12px; border-radius:10px; background:var(--bg-app); border:1px solid var(--border);">
                <div style="display:flex; justify-content:space-between; font-size:12.5px;">
                  <strong id="chunk-status">Inicializuji...</strong>
                  <span class="mono" id="chunk-speed" style="color:var(--accent);">0.00 MB/s</span>
                </div>
                <div class="meter"><div class="meter-bar" id="chunk-bar" style="width:0%;"></div></div>
                <div class="mono" style="display:flex; justify-content:space-between; font-size:11.5px; color:var(--muted);">
                  <span id="chunk-detail">Blok 0 / 0</span><span id="chunk-pct">0%</span>
                </div>
              </div>
            </div>
            <div class="tool-pane" id="tt-standard">
              <div style="display:flex; gap:10px; flex-wrap:wrap; align-items:center;">
                <input type="file" id="std-upload-input" multiple style="flex:1;">
                <label style="display:inline-flex; align-items:center; gap:6px; font-size:12.5px; cursor:pointer;">
                  <input type="checkbox" id="std-enc-chk" style="width:auto;" onchange="document.getElementById('std-enc-pass').style.display=this.checked?'block':'none'">
                  AES-256 VaultCrypt
                </label>
                <input type="password" class="input" id="std-enc-pass" placeholder="Šifrovací heslo..." style="display:none; width:190px;">
                <button class="btn btn-primary" onclick="uploadStandardFiles()">Nahrát do cloudu</button>
              </div>
            </div>
            <div class="tool-pane" id="tt-raid">
              <div style="display:flex; gap:10px; flex-wrap:wrap; align-items:center; justify-content:space-between;">
                <span style="color:var(--muted); font-size:12.5px;">Aktivní složka: <strong class="mono" id="tt-cur-path">/</strong></span>
                <div style="display:flex; gap:8px;">
                  <button class="btn btn-sm" id="btn-cur-raid" onclick="toggleCurrentFolderRaid1()">Přepnout RAID-1 pro složku</button>
                  <button class="btn btn-sm" onclick="openNewFolderModal()">+ Nová složka s PINem</button>
                </div>
              </div>
            </div>
          </div>

          <div class="batch-bar" id="batch-bar">
            <span style="font-size:12.5px;"><strong id="batch-count">0</strong> vybraných položek</span>
            <div style="display:flex; gap:6px; flex-wrap:wrap;">
              <button class="btn btn-sm" onclick="batchDownloadZip()">Stáhnout ZIP</button>
              <button class="btn btn-sm" onclick="openBatchTagModal()">Přidat #štítek</button>
              <button class="btn btn-sm" onclick="batchSetAcl('public')">Public</button>
              <button class="btn btn-sm" onclick="batchSetAcl('private')">Private</button>
              <button class="btn btn-sm" onclick="openBatchMoveModal()">Přesunout</button>
              <button class="btn btn-sm btn-danger" onclick="batchTrash()">Do koše</button>
              <button class="btn btn-sm" onclick="clearSelection()">Zrušit</button>
            </div>
          </div>

          <div id="dual-pane-wrap" style="display:none; margin-top:14px;"></div>
          <div class="fm-split" id="single-pane-wrap">
            <div id="vfs-container"></div>
            <div class="inspector-box" id="vfs-inspector">
              <div style="font-size:12px; color:var(--muted);">Klikněte na soubor pro zobrazení vlastností, štítků, ACL a sdílení.</div>
            </div>
          </div>
        </section>

        <!-- 1B. VAULTDOCS (POZNÁMKY & TÝMOVÉ DOKUMENTY) -->
        <section class="view" id="v-vaultdocs">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:14px;">
            <div>
              <h2 style="margin:0; font-size:20px;">VaultDocs — Týmové dokumenty a poznámky</h2>
              <div style="font-size:12px; color:var(--muted);">Rychlé vytváření dokumentace, zápisů z porad a sdílených poznámek.</div>
            </div>
            <button class="btn btn-primary" onclick="newVaultDoc()">+ Nový dokument</button>
          </div>
          <div class="grid-2">
            <div class="panel" style="padding:16px;" id="docs-list-wrap"></div>
            <div class="panel" style="padding:16px;">
              <input class="input" id="doc-title" placeholder="Název dokumentu..." style="margin-bottom:10px; font-weight:700;">
              <textarea class="input" id="doc-body" rows="15" placeholder="Pište obsah dokumentu (Markdown)..."></textarea>
              <div style="display:flex; gap:8px; margin-top:10px;">
                <button class="btn btn-primary" onclick="saveVaultDoc()">Uložit dokument</button>
                <button class="btn btn-danger" onclick="deleteVaultDoc()">Smazat</button>
              </div>
            </div>
          </div>
        </section>

        <!-- 2. STORAGE POOLS & RAID-1 -->
        <section class="view" id="v-pools">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:14px;">
            <div>
              <h2 style="margin:0; font-size:20px;">Storage Pools (7 TB Multi-Pool) & Cloud RAID-1</h2>
              <div style="font-size:12px; color:var(--muted);">Správa Hugging Face repozitářů a automatického zrcadlení složek mezi fondy.</div>
            </div>
            <button class="btn btn-primary" onclick="syncRaidMirrors()">Synchronizovat chybějící RAID-1 zrcadla</button>
          </div>
          <div class="panel" style="padding:18px; margin-bottom:16px;">
            <h3 style="margin:0 0 10px; font-size:15px;">Připojené Hugging Face Dataset Pooly</h3>
            <div id="pools-table-wrap"></div>
            <div style="display:flex; gap:8px; flex-wrap:wrap; margin-top:14px;">
              <input class="input" id="pool-lbl" placeholder="Název poolu" style="width:220px;">
              <input class="input" id="pool-repo" placeholder="Hugging Face Repo ID (např. uzivatel/dataset-2)" style="flex:1;">
              <input class="input" id="pool-gb" type="number" value="300" style="width:110px;">
              <button class="btn btn-primary" onclick="addStoragePool()">+ Připojit Pool</button>
            </div>
          </div>
          <div class="panel" style="padding:18px;">
            <h3 style="margin:0 0 10px; font-size:15px;">Složky chráněné Cloud RAID-1 zrcadlením</h3>
            <div id="raid-folders-wrap"></div>
          </div>
        </section>

        <!-- 3. KOŠ OBNOVENÍ -->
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

        <!-- 4. WARPDROP P2P -->
        <section class="view" id="v-warpdrop">
          <h2 style="margin:0 0 6px; font-size:20px;">WarpDrop P2P — Přímý WebRTC přenos (Mobil ↔ PC)</h2>
          <p style="margin:0 0 16px; color:var(--muted);">Soubory proudí napřímo mezi prohlížeči přes Wi-Fi / P2P bez ukládání na server.</p>
          <div class="grid-2">
            <div class="panel" style="padding:20px;">
              <h3 style="margin:0 0 10px; font-size:15px;">1. Odeslat soubory (Vytvořit místnost)</h3>
              <div class="drop-area" onclick="document.getElementById('p2p-files').click()">
                <strong>Klikněte pro výběr souborů k odeslání</strong>
                <div id="p2p-sel-info" style="margin-top:4px;">Žádné soubory zatím nevybrány</div>
              </div>
              <input type="file" id="p2p-files" multiple style="display:none;" onchange="onP2PFiles(this.files)">
              <button class="btn btn-primary" style="width:100%; margin-top:12px;" onclick="startP2PSender()">Vytvořit P2P místnost a QR kód</button>
              <div id="p2p-pair-box" style="display:none; margin-top:14px; padding:14px; border-radius:11px; background:var(--bg-app); border:1px solid var(--border); text-align:center;">
                <div style="font-size:11px; color:var(--muted); text-transform:uppercase;">Párovací PIN kód</div>
                <div id="p2p-pin-lbl" class="mono" style="font-size:32px; font-weight:800; letter-spacing:8px; color:var(--accent); margin:4px 0;">----</div>
                <img id="p2p-qr" src="" alt="QR" style="width:160px; height:160px; border-radius:8px; background:#fff; padding:6px; margin:8px auto; display:block;">
              </div>
            </div>
            <div class="panel" style="padding:20px;">
              <h3 style="margin:0 0 10px; font-size:15px;">2. Přijmout soubory (Připojit přes PIN)</h3>
              <div style="display:flex; gap:8px; margin-bottom:14px;">
                <input class="input mono" id="p2p-rx-pin" maxlength="4" placeholder="4829" style="font-size:20px; font-weight:700; letter-spacing:6px; text-align:center; width:160px;">
                <button class="btn btn-ok" style="flex:1;" onclick="joinP2PReceiver()">Připojit se a přijmout</button>
              </div>
              <div style="padding:14px; border-radius:11px; background:var(--bg-app); border:1px solid var(--border);">
                <div style="display:flex; justify-content:space-between; margin-bottom:6px;">
                  <span class="pill" id="p2p-state">STAV: PŘIPRAVENO</span>
                  <span class="mono" id="p2p-speed" style="font-size:12px; color:var(--muted);">0.0 MB/s</span>
                </div>
                <div id="p2p-lbl" style="font-size:12.5px; color:var(--muted); margin-bottom:6px;">Čeká se na zahájení přenosu...</div>
                <div class="meter"><div class="meter-bar" id="p2p-bar" style="width:0%;"></div></div>
              </div>
            </div>
          </div>
        </section>

        <!-- 5. VAULTSYNC PC AGENT -->
        <section class="view" id="v-vaultsync">
          <h2 style="margin:0 0 6px; font-size:20px;">VaultSync Desktop Agent — Synchronizace složky v PC</h2>
          <p style="margin:0 0 16px; color:var(--muted);">Lehký Python klient bez externích závislostí. Sleduje složku v PC a změny okamžitě nahrává do cloudu.</p>
          <div class="panel" style="padding:20px;">
            <a class="btn btn-primary" href="/api/vaultsync/download-agent" download="vaultsync_client.py">Stáhnout přednastavený vaultsync_client.py</a>
            <pre class="mono" style="margin-top:14px; padding:14px; border-radius:10px; background:var(--bg-app); border:1px solid var(--border); overflow-x:auto;">python vaultsync_client.py --dir ./VaultGridSync --cloud-folder /DesktopSync</pre>
          </div>
        </section>

        <!-- 6. WEBDAV SÍŤOVÝ DISK Z:\ -->
        <section class="view" id="v-webdav">
          <h2 style="margin:0 0 6px; font-size:20px;">WebDAV Síťový disk (Windows 11 Z:\ & macOS Finder)</h2>
          <p style="margin:0 0 16px; color:var(--muted);">Hierarchický WebDAV server s podporou podsložek, LOCK/UNLOCK a přímým ukládáním do Hugging Face.</p>
          <div class="panel" style="padding:20px;">
            <div style="margin-bottom:12px;">
              <label style="font-size:12px; color:var(--muted);">WebDAV URL adresa</label>
              <input class="input mono" id="webdav-url-box" readonly onclick="this.select(); navigator.clipboard.writeText(this.value); toast('WebDAV URL zkopírována.');">
            </div>
            <a class="btn btn-primary" href="/api/webdav/windows-bat" download="mount_vaultgrid_Z.bat">Stáhnout mount_vaultgrid_Z.bat (Windows 11)</a>
          </div>
        </section>

        <!-- 7. URL CLOUD STAHOVAČ (LEECHER) -->
        <section class="view" id="v-leecher">
          <h2 style="margin:0 0 6px; font-size:20px;">Server-Side URL Leecher (Cloud Stahovač)</h2>
          <p style="margin:0 0 16px; color:var(--muted);">Server stáhne soubor ze vzdáleného odkazu přímo do Hugging Face úložiště.</p>
          <div class="panel" style="padding:18px; margin-bottom:16px;">
            <div class="grid-2" style="margin-bottom:10px;">
              <div><label style="font-size:12px; color:var(--muted);">Zdrojová URL</label><input class="input" id="leech-url" placeholder="https://example.com/archiv.zip"></div>
              <div><label style="font-size:12px; color:var(--muted);">Cílová složka</label><input class="input" id="leech-folder" value="/Downloads"></div>
            </div>
            <div style="display:flex; gap:10px; flex-wrap:wrap; align-items:center;">
              <input class="input" id="leech-name" placeholder="Vlastní název souboru (volitelné)" style="flex:1;">
              <label style="display:inline-flex; align-items:center; gap:6px; font-size:12.5px;">
                <input type="checkbox" id="leech-enc" style="width:auto;" onchange="document.getElementById('leech-pass').style.display=this.checked?'block':'none'"> Zašifrovat AES-256
              </label>
              <input class="input" type="password" id="leech-pass" placeholder="Heslo..." style="display:none; width:170px;">
              <button class="btn btn-primary" onclick="runUrlLeecher()">Stáhnout do cloudu</button>
            </div>
          </div>
          <div class="panel" style="padding:18px;"><h3 style="margin:0 0 10px; font-size:15px;">Historie serverových stažení</h3><div id="leecher-history"></div></div>
        </section>

        <!-- 8. VAULTFLIX CINEMA 2.0 -->
        <section class="view" id="v-vaultflix">
          <h2 style="margin:0 0 14px; font-size:20px;">VaultFlix Cinema 2.0 (HTTP 206 Range Streaming)</h2>
          <div class="panel" id="vf-player-box" style="display:none; padding:18px; margin-bottom:16px;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
              <strong id="vf-title">Přehrávač</strong>
              <button class="btn btn-sm" onclick="closeVfPlayer()">Zavřít přehrávač</button>
            </div>
            <video id="vf-video" controls crossorigin="anonymous" style="width:100%; max-height:480px; background:#000; border-radius:10px;"></video>
          </div>
          <div class="media-grid" id="vf-grid"></div>
        </section>

        <!-- 9. VAULTBEATS HI-FI -->
        <section class="view" id="v-vaultbeats">
          <h2 style="margin:0 0 14px; font-size:20px;">VaultBeats Hi-Fi — Hudební knihovna</h2>
          <div class="panel" style="padding:18px; margin-bottom:16px;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
              <strong id="vb-now">Připraveno k přehrávání</strong>
              <span class="pill" id="vb-mode">Sekvenční</span>
            </div>
            <audio id="vb-audio" controls style="width:100%; margin-bottom:10px;"></audio>
            <div style="display:flex; gap:8px;">
              <button class="btn btn-sm" onclick="vbPrev()">Předchozí</button>
              <button class="btn btn-sm" onclick="vbNext()">Další</button>
              <button class="btn btn-sm" onclick="vbToggleShuffle()">Shuffle</button>
              <button class="btn btn-sm" onclick="vbToggleLoop()">Loop</button>
            </div>
          </div>
          <div class="panel" style="padding:18px;" id="vb-list"></div>
        </section>

        <!-- 10. VAULTPHOTOS GALERIE -->
        <section class="view" id="v-gallery">
          <h2 style="margin:0 0 14px; font-size:20px;">VaultPhotos Galerie & 3D Modely</h2>
          <div class="media-grid" id="gallery-grid"></div>
        </section>

        <!-- 11. CODE STUDIO & VAULTSITES -->
        <section class="view" id="v-studio">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
            <div>
              <h2 style="margin:0; font-size:20px;">Code Studio & VaultSites Live Hosting</h2>
              <div style="font-size:12px; color:var(--muted);">Multi-tab editor, AI generátor webů, historie revizí a živý hosting.</div>
            </div>
            <div style="display:flex; gap:7px; align-items:center; flex-wrap:wrap;">
              <select id="studio-sel" style="width:175px;" onchange="openStudioTab(this.value)"></select>
              <select id="preview-vp" style="width:110px;" onchange="setPreviewWidth(this.value)">
                <option value="100%">Desktop</option><option value="768px">Tablet</option><option value="390px">Mobil</option>
              </select>
              <button class="btn btn-sm" onclick="openAiWebGenModal()">AI Web Generátor</button>
              <button class="btn btn-sm" onclick="showVersionsModal()">Revize</button>
              <button class="btn btn-sm btn-primary" onclick="saveStudio()">Uložit & Publikovat</button>
              <a class="btn btn-sm" id="studio-url" href="#" target="_blank">Živý web</a>
            </div>
          </div>
          <div class="tab-bar" id="studio-tabs"></div>
          <div class="studio-grid">
            <textarea class="input editor-box" id="studio-code" oninput="onStudioEdit()"></textarea>
            <div class="preview-wrap"><iframe class="preview-box" id="studio-frame"></iframe></div>
          </div>
        </section>

        <!-- 11B. NXT SCHOOL EDITION (ÚKOLY & ODEVZDÁVÁNÍ) -->
        <section class="view" id="v-school">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:14px;">
            <div>
              <h2 style="margin:0; font-size:20px;">NXT School Edition — Třídní úkoly a odevzdávací schránky</h2>
              <div style="font-size:12px; color:var(--muted);">Učitel zadá úkol s termínem, studenti odevzdávají řešení přímo do zabezpečené složky třídy.</div>
            </div>
            <button class="btn btn-primary" onclick="openNewAssignmentModal()">+ Zadat nový úkol</button>
          </div>
          <div id="school-grid" class="kpi-grid"></div>
        </section>

        <!-- 12. VAULTDROP ODKAZY -->
        <section class="view" id="v-vaultdrop">
          <h2 style="margin:0 0 14px; font-size:20px;">VaultDrop — Chytré sdílecí odkazy & Upload schránky</h2>
          <div class="grid-2" style="margin-bottom:16px;">
            <div class="panel" style="padding:18px;">
              <h3 style="margin:0 0 10px; font-size:15px;">Vytvořit časovaný / chráněný odkaz</h3>
              <select id="vd-file" style="margin-bottom:8px;"></select>
              <div class="grid-2" style="margin-bottom:8px;">
                <select id="vd-exp"><option value="0">Bez expirace</option><option value="1">1 hodina</option><option value="24" selected>24 hodin</option><option value="168">7 dní</option></select>
                <input class="input" type="number" id="vd-max" value="0" placeholder="Max stažení (0 = ∞)">
              </div>
              <input class="input" type="password" id="vd-pass" placeholder="Volitelné heslo..." style="margin-bottom:10px;">
              <button class="btn btn-primary" style="width:100%;" onclick="createVaultDropLink()">Vygenerovat VaultDrop odkaz</button>
            </div>
            <div class="panel" style="padding:18px;">
              <h3 style="margin:0 0 10px; font-size:15px;">Vytvořit veřejnou upload schránku</h3>
              <input class="input" id="vdu-title" placeholder="Název schránky" style="margin-bottom:8px;">
              <input class="input" id="vdu-folder" value="/Inbox" style="margin-bottom:8px;">
              <input class="input" type="password" id="vdu-pass" placeholder="Volitelné heslo..." style="margin-bottom:10px;">
              <button class="btn" style="width:100%;" onclick="createVaultDropRequest()">Vytvořit upload schránku</button>
            </div>
          </div>
          <div class="panel" style="padding:18px;"><h3 style="margin:0 0 10px; font-size:15px;">Aktivní VaultDrop odkazy</h3><div id="vd-table-wrap"></div></div>
        </section>

        <!-- 13. VAULTBACKUP & WORM RANSOMWARE SHIELD -->
        <section class="view" id="v-vaultbackup">
          <h2 style="margin:0 0 14px; font-size:20px;">Zálohy, Snapshots & Immutable WORM Ransomware Shield</h2>
          <div class="panel" style="padding:18px; margin-bottom:16px;">
            <div style="display:flex; gap:8px; flex-wrap:wrap; align-items:center;">
              <input class="input" id="bk-name" placeholder="Název zálohovacího profilu" style="flex:1;">
              <input class="input" id="bk-src" value="/" placeholder="Zdrojová složka" style="width:160px;">
              <select id="bk-ret" style="width:130px;"><option value="3">3 snímky</option><option value="5" selected>5 snímků</option><option value="10">10 snímků</option></select>
              <label style="display:inline-flex; align-items:center; gap:6px; font-size:12.5px; cursor:pointer;">
                <input type="checkbox" id="bk-worm" checked style="width:auto;"> WORM Shield (14 dní nemazatelné)
              </label>
              <button class="btn btn-primary" onclick="createBackupProfile()">Vytvořit profil</button>
              <a class="btn" href="/api/backup/export-config" download="vaultgrid-config.json">Export JSON</a>
            </div>
          </div>
          <div class="panel" style="padding:18px; margin-bottom:16px;" id="bk-profiles-wrap"></div>
          <div class="panel" style="padding:18px;" id="bk-snaps-wrap"></div>
        </section>

        <!-- 14. VAULTRULES AUTOMATIZACE -->
        <section class="view" id="v-vaultrules">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:14px;">
            <h2 style="margin:0; font-size:20px;">VaultRules — Automatické třídění a tagování</h2>
            <button class="btn btn-primary" onclick="runVaultRulesNow()">Spustit pravidla na stávající soubory</button>
          </div>
          <div class="panel" style="padding:18px; margin-bottom:16px;">
            <div style="display:flex; gap:8px; flex-wrap:wrap;">
              <input class="input" id="vr-name" placeholder="Název pravidla" style="width:180px;">
              <input class="input" id="vr-ext" placeholder="Přípona (např. mp4)" style="width:130px;">
              <input class="input" id="vr-src" placeholder="Zdrojová složka" style="width:150px;">
              <input class="input" id="vr-dest" placeholder="Cílová složka (např. /Média & Filmy)" style="flex:1;">
              <input class="input" id="vr-tag" placeholder="#štítek" style="width:120px;">
              <button class="btn btn-primary" onclick="addVaultRule()">+ Přidat pravidlo</button>
            </div>
          </div>
          <div class="panel" style="padding:18px;" id="vr-table-wrap"></div>
        </section>

        <!-- 15. REST API & TOKENY -->
        <section class="view" id="v-apitokens">
          <h2 style="margin:0 0 14px; font-size:20px;">REST API & Osobní přístupové tokeny</h2>
          <div class="panel" style="padding:18px; margin-bottom:16px;">
            <div style="display:flex; gap:8px;">
              <input class="input" id="tok-lbl" placeholder="Název API tokenu" style="flex:1;">
              <button class="btn btn-primary" onclick="createApiToken()">Vygenerovat Bearer Token</button>
            </div>
            <div id="tok-created" style="display:none; margin-top:10px; padding:10px; border-radius:8px; background:var(--active); border:1px solid var(--border-hi);"></div>
          </div>
          <div class="panel" style="padding:18px; margin-bottom:16px;" id="tok-table-wrap"></div>
          <div class="panel" style="padding:18px;">
            <pre class="mono" style="margin:0; overflow-x:auto; color:var(--accent);">curl -X POST "__ORIGIN__/api/v1/upload" -H "Authorization: Bearer &lt;TOKEN&gt;" -F "folder=/Automatizace" -F "file=@zaloha.zip"</pre>
          </div>
        </section>

        <!-- 16. UŽIVATELÉ, KVÓTY & 2FA -->
        <section class="view" id="v-users">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:12px;">
            <div>
              <h2 style="margin:0; font-size:20px;">Správa uživatelů, rolí, kvót & 2FA (Supabase)</h2>
              <div style="font-size:12px; color:var(--muted);">Účty načtené ze Supabase (<span id="users-count-lbl">0</span> účtů).</div>
            </div>
            <div style="display:flex; gap:8px;">
              <button class="btn" onclick="open2faSetupModal()">Nastavit 2FA pro můj účet</button>
              <button class="btn btn-primary" onclick="openAddUserModal()">+ Nový uživatel v Supabase</button>
            </div>
          </div>
          <div class="panel" style="padding:16px; overflow-x:auto;">
            <table>
              <thead><tr><th>Uživatel</th><th>E-mail</th><th>Role</th><th>2FA</th><th>Kvóta (GB)</th><th>Změna role</th></tr></thead>
              <tbody id="users-tbody"></tbody>
            </table>
          </div>
        </section>

        <!-- 17. FORENZNÍ AUDIT LOG -->
        <section class="view" id="v-audit">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
            <h2 style="margin:0; font-size:20px;">Forenzní Audit Log systému</h2>
            <div style="display:flex; gap:6px;">
              <button class="btn btn-sm" onclick="renderAuditView('ALL')">Vše</button>
              <button class="btn btn-sm" onclick="renderAuditView('INFO')">INFO</button>
              <button class="btn btn-sm" onclick="renderAuditView('WARN')">WARN</button>
            </div>
          </div>
          <div class="panel" style="padding:16px; overflow-x:auto;" id="audit-full-wrap"></div>
        </section>

        <!-- 18. ÚDRŽBA & DEDUPLIKACE -->
        <section class="view" id="v-maintenance">
          <h2 style="margin:0 0 14px; font-size:20px;">Údržba úložiště, integrita & detekce duplicit</h2>
          <div class="grid-2" style="margin-bottom:16px;">
            <div class="panel" style="padding:18px;"><h3 style="margin:0 0 8px; font-size:15px;">Vyčištění koše</h3><p id="maint-trash-info" style="color:var(--muted);"></p><button class="btn btn-danger" onclick="emptyTrash()">Trvale vysypat koš</button></div>
            <div class="panel" style="padding:18px;"><h3 style="margin:0 0 8px; font-size:15px;">Kontrola integrity odkazů</h3><p style="color:var(--muted);">Ověří dostupnost všech záznamů ve VFS a Hugging Face.</p><button class="btn btn-primary" onclick="verifyIntegrity()">Spustit kontrolu integrity</button></div>
          </div>
          <div class="panel" style="padding:18px;"><h3 style="margin:0 0 10px; font-size:15px;">Detekce duplicitních souborů</h3><div id="maint-dups-wrap"></div></div>
        </section>

        <!-- 19. VAULTCHAT -->
        <section class="view" id="v-vaultchat">
          <h2 style="margin:0 0 14px; font-size:20px;">VaultChat — Interní týmový kanál</h2>
          <div class="panel" style="padding:18px; max-width:900px;">
            <div class="chat-stream" id="chat-stream"></div>
            <div style="display:flex; gap:8px;">
              <input class="input" id="chat-in" placeholder="Napsat zprávu..." onkeydown="if(event.key==='Enter') sendChat()">
              <button class="btn btn-primary" onclick="sendChat()">Odeslat</button>
            </div>
          </div>
        </section>

        <!-- 20. ROOT KONZOLE -->
        <section class="view" id="v-terminal">
          <h2 style="margin:0 0 6px; font-size:20px;">Root Command Konzole</h2>
          <p style="margin:0 0 12px; font-size:12.5px; color:var(--muted);">Šipky nahoru/dolů pro historii příkazů, napište <span class="mono">help</span>.</p>
          <div class="terminal-box" id="cli-out">VaultGrid OS v31.0 TITAN Shell [NODE: __NODE_ID__]\nNapište 'help' pro seznam příkazů.\n\n</div>
          <div style="display:flex; gap:8px; margin-top:10px;">
            <input class="input mono" id="cli-in" placeholder="root@vaultgrid:~# ls" onkeydown="cliKey(event)">
            <button class="btn btn-primary" onclick="runCli()">Spustit</button>
          </div>
        </section>

        <!-- 21. TARIFY & MODULY -->
        <section class="view" id="v-plans">
          <h2 style="margin:0 0 14px; font-size:20px;">Předplatné, kvóty a aktivní moduly</h2>
          <div class="kpi-grid" id="plans-grid"></div>
        </section>

        <!-- 22. UNIFI FLEET CONTROL 2.0 -->
        <section class="view" id="v-fleet">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:14px;">
            <div>
              <h2 style="margin:0; font-size:20px;">UniFi Fleet Control 2.0 — Centrální správa flotily</h2>
              <div style="font-size:12px; color:var(--muted);">Zakládání serverů přes Render API / Průvodce, vzdálené řízení tarifů, OTA a Error Radar.</div>
            </div>
            <div style="display:flex; gap:8px;">
              <button class="btn" onclick="openOtaModal()">Vydat OTA aktualizaci</button>
              <button class="btn btn-primary" onclick="openProvisionModal()">+ Průvodce nasazením serveru</button>
            </div>
          </div>
          <div class="kpi-grid" id="fleet-grid"></div>
          <div class="grid-2">
            <div class="panel" style="padding:18px;"><h4 style="margin:0 0 8px;">Objednávky změny tarifu</h4><div id="fleet-orders" style="font-size:12.5px; color:var(--muted);">Žádné nevyřízené požadavky.</div></div>
            <div class="panel" style="padding:18px;"><h4 style="margin:0 0 8px;">Error Radar (Telemetrie chyb)</h4><div id="fleet-errors" style="font-size:12.5px; color:var(--muted);">Systém běží bez chyb.</div></div>
          </div>
        </section>

        <!-- 23. NASTAVENÍ, WHITE-LABEL & OTA -->
        <section class="view" id="v-settings">
          <h2 style="margin:0 0 14px; font-size:20px;">Nastavení účtu, White-Label & OTA jádro</h2>
          <div class="grid-2">
            <div class="panel" style="padding:18px;">
              <h3 style="margin:0 0 12px; font-size:15px;">Osobní předvolby & White-Label</h3>
              <div style="margin-bottom:9px;"><label style="font-size:12px; color:var(--muted);">Zobrazované jméno</label><input class="input" id="set-name"></div>
              <div style="margin-bottom:9px;"><label style="font-size:12px; color:var(--muted);">Název instance (White-Label)</label><input class="input" id="set-inst"></div>
              <div style="margin-bottom:9px;"><label style="font-size:12px; color:var(--muted);">URL Loga</label><input class="input" id="set-logo" placeholder="https://..."></div>
              <div class="grid-2" style="margin-bottom:9px;">
                <div><label style="font-size:12px; color:var(--muted);">Jazyk</label><select id="set-lang"><option value="cs">Čeština</option><option value="en">English</option><option value="de">Deutsch</option><option value="sk">Slovenčina</option></select></div>
                <div><label style="font-size:12px; color:var(--muted);">Motiv</label><select id="set-theme"><option value="dark">OMV Dark</option><option value="light">OMV Light</option></select></div>
              </div>
              <div class="grid-2" style="margin-bottom:14px;">
                <div><label style="font-size:12px; color:var(--muted);">4místný PIN trezoru</label><input class="input mono" id="set-pin" maxlength="4"></div>
                <div><label style="font-size:12px; color:var(--muted);">Barva (Accent)</label><input class="input" type="color" id="set-accent" style="height:38px; padding:4px;"></div>
              </div>
              <button class="btn btn-primary" onclick="saveProfile()">Uložit nastavení & White-Label</button>
            </div>
            <div class="panel" style="padding:18px;">
              <h3 style="margin:0 0 10px; font-size:15px;">2FA Zabezpečení, OTA & Průvodce (/setup)</h3>
              <p style="font-size:13px; color:var(--muted); line-height:1.6;">
                Verze jádra: <strong id="ota-ver-lbl" class="mono">31.0.0-titan</strong><br>
                Poznámky: <span id="ota-notes-lbl">-</span>
              </p>
              <div style="display:flex; gap:8px; flex-wrap:wrap; margin-top:12px;">
                <button class="btn" onclick="open2faSetupModal()">Spravovat 2FA (TOTP)</button>
                <button class="btn btn-primary" onclick="syncOta()">Zkontrolovat OTA</button>
                <button class="btn btn-danger" onclick="openResetConfirmModal()">Spustit průvodce (/setup)</button>
              </div>
            </div>
          </div>
        </section>
      </main>
    </div>
  </div>

  <div class="modal-bg" id="modal-bg" onclick="if(event.target===this) closeModal()">
    <div class="panel modal-card" id="modal-body"></div>
  </div>
  <div class="ctx-menu" id="ctx-menu"></div>
  <div class="toast-stack" id="toast-stack"></div>
  <script>
    window.onerror = function(msg, src, line) {
      const s = document.getElementById('toast-stack');
      if (s) {
        const d = document.createElement('div');
        d.className = 'toast-item';
        d.style.borderColor = 'rgba(239,68,68,0.6)';
        d.textContent = 'JS Error (line ' + line + '): ' + msg;
        s.appendChild(d);
      }
    };

    let BOOT = __BOOTSTRAP_JSON__;
    let curFolder = null, folder2 = null, dualMode = false, listMode = false;
    let unlocked = new Set(), selectedIds = new Set(), inspectedId = null;
    let openTabs = [], activeTabId = null, tabBuffers = {};
    let cliHistory = [], cliHistIdx = -1;
    let p2pFiles = [], p2pPc = null, p2pDc = null, p2pPoll = null;
    let vbIdx = 0, vbShuffle = false, activeDocId = null, deferredPrompt = null;

    window.addEventListener('beforeinstallprompt', (e) => {
      e.preventDefault();
      deferredPrompt = e;
      const b = document.getElementById('btn-pwa-install');
      if (b) b.style.display = 'inline-flex';
    });
    async function installPwa() {
      if (!deferredPrompt) return;
      deferredPrompt.prompt();
      await deferredPrompt.userChoice;
      deferredPrompt = null;
      document.getElementById('btn-pwa-install').style.display = 'none';
    }
    if ('serviceWorker' in navigator) {
      navigator.serviceWorker.register('/sw.js').catch(() => {});
    }

    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    function fmtBytes(n) {
      let v = Number(n || 0); const u = ['B', 'KB', 'MB', 'GB', 'TB']; let i = 0;
      while (v >= 1024 && i < u.length - 1) { v /= 1024; i++; }
      return (i < 2 ? v.toFixed(1) : v.toFixed(2)) + ' ' + u[i];
    }
    function toast(msg, isErr = false) {
      const stack = document.getElementById('toast-stack');
      const el = document.createElement('div');
      el.className = 'toast-item';
      el.style.borderColor = isErr ? 'rgba(239,68,68,0.5)' : 'var(--border-hi)';
      el.innerHTML = `<span>${esc(msg)}</span><span style="cursor:pointer; opacity:0.65;" onclick="this.parentElement.remove()">✕</span>`;
      stack.appendChild(el);
      setTimeout(() => { if (el.parentElement) el.remove(); }, 3800);
    }

    function renderAll() {
      const c = BOOT.config || {};
      const u = BOOT.user || {};
      const roleStr = String(u.role || 'member').toUpperCase();
      const planStr = String(c.plan || 'enterprise').toUpperCase();
      const dispName = String(u.display_name || u.username || 'Admin');

      document.documentElement.setAttribute('data-theme', u.theme || c.theme || 'dark');
      if (c.accent_color) document.documentElement.style.setProperty('--accent', c.accent_color);
      const logoImg = document.getElementById('ui-logo-img');
      if (c.brand_logo_url) { logoImg.src = c.brand_logo_url; logoImg.style.display = 'block'; } else { logoImg.style.display = 'none'; }

      document.getElementById('ui-brand').textContent = c.instance_name || 'VaultGrid Cloud';
      document.getElementById('ui-sub').textContent = c.edition_tag || 'APEX Titan OS';
      document.getElementById('ui-node').textContent = c.node_id || 'master';
      document.getElementById('ui-user-pill').textContent = `${dispName} • ${roleStr}`;
      document.getElementById('ui-plan').textContent = planStr;
      document.getElementById('ui-sb-status').textContent = BOOT.supabase_connected ? 'ONLINE' : 'FALLBACK';

      const usedMb = ((BOOT.storage_used_bytes || 0) / (1024 * 1024)).toFixed(2);
      const qMb = c.quota_mb || 2048;
      document.getElementById('ui-quota').textContent = `${usedMb} / ${qMb} MB`;
      document.getElementById('ui-meter').style.width = Math.min(100, Math.max(3, (usedMb / qMb) * 100)) + '%';

      const pools = BOOT.storage_pools || [];
      const totalPoolGb = pools.reduce((a, p) => a + Number(p.quota_gb || 300), 0);
      const raidCount = (BOOT.raid1_folders || []).length;

      document.getElementById('dash-storage').textContent = fmtBytes(BOOT.storage_used_bytes || 0);
      document.getElementById('dash-quota-sub').textContent = `Kvóta: ${Math.round(qMb / 1024)} GB (${planStr})`;
      document.getElementById('dash-pools').textContent = `${totalPoolGb} GB`;
      document.getElementById('dash-raid-sub').textContent = `${pools.length} pooly • ${raidCount} složek v RAID-1`;
      document.getElementById('dash-users').textContent = (BOOT.users || []).length;
      document.getElementById('dash-sb-sub').textContent = BOOT.supabase_connected ? 'Supabase připojena' : 'Lokální režim';
      document.getElementById('dash-files').textContent = (BOOT.files || []).filter(f => !f.trashed).length;
      document.getElementById('dash-ota').textContent = `${c.node_id || 'master'} • v${c.ota_version || '31.0'}`;

      document.getElementById('svc-sb').textContent = BOOT.supabase_connected ? 'BĚŽÍ' : 'FALLBACK';
      document.getElementById('svc-hf-repo').textContent = BOOT.hf_repo || 'dataset';
      document.getElementById('svc-hf').textContent = BOOT.hf_connected ? 'PŘIPOJENO' : 'CACHE';
      const cold = BOOT.cold_hydration || {};
      document.getElementById('svc-cold').textContent = cold.completed ? `OK (${cold.restored || 0} obnoveno)` : 'PROBÍHÁ';
      document.getElementById('svc-ai-prov').textContent = BOOT.ai_provider || 'Local Index';
      document.getElementById('svc-fleet').textContent = c.is_master ? 'MASTER NOC' : 'CLIENT NODE';
      document.getElementById('ai-idx-cnt').textContent = BOOT.ai_indexed_count || 0;

      document.getElementById('trash-badge').textContent = (BOOT.files || []).filter(f => f.trashed).length;
      if (c.is_master || roleStr === 'SUPERADMIN') document.getElementById('nav-fleet').style.display = 'flex';

      document.getElementById('webdav-url-box').value = `${window.location.origin}/webdav/`;
      document.getElementById('set-name').value = dispName;
      document.getElementById('set-inst').value = c.instance_name || '';
      document.getElementById('set-logo').value = c.brand_logo_url || '';
      document.getElementById('set-accent').value = c.accent_color || '#38bdf8';
      document.getElementById('set-lang').value = u.language || c.language || 'cs';
      document.getElementById('set-theme').value = u.theme || c.theme || 'dark';
      document.getElementById('set-pin').value = u.pin || '1234';
      document.getElementById('ota-ver-lbl').textContent = c.ota_version || '31.0.0-titan';
      document.getElementById('ota-notes-lbl').textContent = c.ota_notes || '';

      renderFolderTree(); renderVfs(); renderInspector(); renderDocs();
      renderPools(); renderTrash(); renderLeecherHistory();
      renderVaultFlix(); renderVaultBeats(); renderGallery(); renderStudioList();
      renderSchool(); renderVaultDrop(); renderBackup(); renderRules(); renderTokens();
      renderUsersTable(); renderAudit(); renderAuditView('ALL'); renderMaintenance();
      renderChat(); renderPlans(); renderFleet();
    }

    function goView(v) {
      document.querySelectorAll('.nav-btn').forEach(b => b.classList.toggle('active', b.dataset.v === v));
      document.querySelectorAll('.view').forEach(s => s.classList.toggle('active', s.id === 'v-' + v));
    }
    function quickToggleTheme() {
      const cur = document.documentElement.getAttribute('data-theme') || 'dark';
      document.documentElement.setAttribute('data-theme', cur === 'dark' ? 'light' : 'dark');
    }
    function onSearchInput() {
      if (!document.getElementById('v-files').classList.contains('active')) goView('files');
      renderVfs();
    }
    function switchToolTab(id, btn) {
      document.querySelectorAll('.tool-pane').forEach(p => p.classList.remove('active'));
      document.querySelectorAll('.tool-tab').forEach(b => b.classList.remove('active'));
      document.getElementById(id).classList.add('active'); btn.classList.add('active');
    }

    // --- VAULTAI ---
    async function askVaultAi() {
      const q = document.getElementById('ai-prompt').value.trim(); if (!q) return;
      const box = document.getElementById('ai-answer-box');
      box.style.display = 'block'; box.textContent = 'Analyzuji soubory a přemýšlím...';
      const r = await fetch('/api/ai/query', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ prompt: q }) });
      const d = await r.json();
      box.innerHTML = `<div style="font-size:11px; color:var(--accent); margin-bottom:6px; font-weight:700;">ZDROJ: ${esc(d.provider)}</div><div>${esc(d.answer)}</div>`;
      const m = d.matches || [];
      document.getElementById('ai-matches-wrap').innerHTML = m.length ? m.map(x => `<div style="padding:8px 0; border-bottom:1px solid var(--border); display:flex; justify-content:space-between; align-items:center;">
        <div><strong>${esc(x.name)}</strong> <span class="pill">shoda ${x.score}x</span><div style="font-size:12px; color:var(--muted); margin-top:3px;">${esc(x.snippet)}</div></div>
        <button class="btn btn-sm" onclick="openVfsItem('${esc(x.id)}')">Otevřít</button>
      </div>`).join('') : '<div style="color:var(--muted);">Žádné přímé shody v souborech.</div>';
    }
    async function reindexAi() {
      const r = await fetch('/api/ai/reindex', { method: 'POST' });
      const d = await r.json();
      toast(`Indexováno souborů: ${d.indexed}`); await reloadBoot();
    }

    // --- VAULTDOCS ---
    function renderDocs() {
      const docs = BOOT.docs_notes || [];
      if (docs.length && !activeDocId) activeDocId = docs[0].id;
      document.getElementById('docs-list-wrap').innerHTML = `<h3 style="margin:0 0 10px; font-size:15px;">Dokumenty (${docs.length})</h3>` + (docs.map(d => `
        <div onclick="selectVaultDoc('${esc(d.id)}')" style="padding:10px; border-radius:9px; margin-bottom:6px; cursor:pointer; border:1px solid ${d.id===activeDocId?'var(--accent)':'var(--border)'}; background:${d.id===activeDocId?'var(--active)':'var(--bg-elevated)'};">
          <strong>${esc(d.title)}</strong>
          <div style="font-size:11px; color:var(--muted);">${esc(d.author)} • ${esc(d.updated_at)}</div>
        </div>`).join('') || '<div style="color:var(--muted);">Zatím žádné dokumenty.</div>');
      const cur = docs.find(x => x.id === activeDocId);
      if (cur) { document.getElementById('doc-title').value = cur.title; document.getElementById('doc-body').value = cur.content; }
    }
    function selectVaultDoc(id) { activeDocId = id; renderDocs(); }
    function newVaultDoc() { activeDocId = null; document.getElementById('doc-title').value = 'Nový dokument'; document.getElementById('doc-body').value = ''; }
    async function saveVaultDoc() {
      const r = await fetch('/api/docs/save', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ id: activeDocId, title: document.getElementById('doc-title').value, content: document.getElementById('doc-body').value }) });
      const d = await r.json(); activeDocId = d.id; toast('Dokument uložen.'); await reloadBoot();
    }
    async function deleteVaultDoc() {
      if (!activeDocId) return;
      await fetch('/api/docs/delete', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ id: activeDocId }) });
      activeDocId = null; toast('Dokument smazán.'); await reloadBoot();
    }

    // --- NXT SCHOOL ---
    function renderSchool() {
      const list = BOOT.school_assignments || [];
      document.getElementById('school-grid').innerHTML = list.length ? list.map(a => `
        <div class="kpi-card">
          <div style="display:flex; justify-content:space-between; align-items:center;"><strong>${esc(a.title)}</strong><span class="pill pill-accent">${esc(a.classroom)}</span></div>
          <div style="font-size:12px; color:var(--muted); margin:6px 0;">Termín: <strong>${esc(a.deadline || 'Bez termínu')}</strong> • Odevzdáno: ${(a.submissions||[]).length}x</div>
          <p style="font-size:12.5px; margin:8px 0;">${esc(a.description)}</p>
          <div style="display:flex; gap:6px; align-items:center; margin-top:10px;">
            <input type="file" id="sch-f-${esc(a.id)}" style="font-size:11px; padding:4px;">
            <button class="btn btn-sm btn-primary" onclick="submitStudentWork('${esc(a.id)}')">Odevzdat</button>
          </div>
          ${(a.submissions||[]).length ? `<div style="margin-top:8px; font-size:11.5px; color:var(--muted);">Odevzdali: ${(a.submissions||[]).map(s=>esc(s.student)+' ('+esc(s.filename)+')').join(', ')}</div>` : ''}
        </div>`).join('') : '<div class="panel" style="grid-column:1/-1; padding:24px; color:var(--muted);">Zatím nejsou zadané žádné školní úkoly.</div>';
    }
    function openNewAssignmentModal() {
      openModal(`
        <h3 style="margin:0 0 10px;">Nový školní úkol (NXT School)</h3>
        <input class="input" id="sc-t" placeholder="Název úkolu (např. Referát Python)" style="margin-bottom:9px;">
        <input class="input" id="sc-c" placeholder="Třída / Předmět (např. 4.B Informatika)" style="margin-bottom:9px;">
        <input class="input" type="date" id="sc-d" style="margin-bottom:9px;">
        <textarea class="input" id="sc-desc" rows="3" placeholder="Zadání pro studenty..." style="margin-bottom:12px;"></textarea>
        <button class="btn btn-primary" onclick="createSchoolAssignment()">Publikovat úkol</button>
      `);
    }
    async function createSchoolAssignment() {
      await fetch('/api/school/create', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ title: document.getElementById('sc-t').value, classroom: document.getElementById('sc-c').value, deadline: document.getElementById('sc-d').value, description: document.getElementById('sc-desc').value }) });
      closeModal(); toast('Úkol publikován.'); await reloadBoot();
    }
    async function submitStudentWork(aid) {
      const inp = document.getElementById('sch-f-' + aid);
      if (!inp || !inp.files.length) { toast('Vyberte soubor k odevzdání.', true); return; }
      const fd = new FormData(); fd.append('assignment_id', aid); fd.append('file', inp.files[0]);
      const r = await fetch('/api/school/submit', { method: 'POST', body: fd });
      if (r.ok) { toast('Úkol odevzdán!'); await reloadBoot(); }
    }

    // --- VFS, TREE, DUAL-PANE, CHUNKED UPLOAD, VAULTCRYPT ---
    function folderPathStr(fid) {
      if (!fid) return '/';
      const ch = []; let p = (BOOT.files || []).find(f => f.id === fid);
      while (p) { ch.unshift(p.name); p = p.parent_id ? (BOOT.files || []).find(f => f.id === p.parent_id) : null; }
      return '/' + ch.join('/');
    }
    function renderFolderTree() {
      const box = document.getElementById('folder-tree');
      const dirs = (BOOT.files || []).filter(f => f.type === 'folder' && !f.trashed);
      let h = `<div class="tree-node ${curFolder===null?'active':''}" onclick="jumpFolder(null)">/ (Kořen)</div>`;
      function walk(pid, d) {
        dirs.filter(x => (x.parent_id || null) === pid).forEach(x => {
          h += `<div class="tree-node ${curFolder===x.id?'active':''}" style="padding-left:${9 + d*12}px;" onclick="openVfsItem('${esc(x.id)}')">📁 ${esc(x.name)}</div>`;
          walk(x.id, d + 1);
        });
      }
      walk(null, 1); box.innerHTML = h;
    }
    function jumpFolder(fid) { curFolder = fid; goView('files'); updateCrumb(); renderFolderTree(); renderVfs(); }
    function updateCrumb() {
      document.getElementById('btn-vfs-up').style.display = curFolder ? 'inline-flex' : 'none';
      const p = folderPathStr(curFolder);
      document.getElementById('vfs-crumb').textContent = p === '/' ? '/ (Kořenový adresář)' : p + '/';
      document.getElementById('tt-cur-path').textContent = p;
    }
    function vfsGoUp() { const cur = (BOOT.files || []).find(f => f.id === curFolder); curFolder = cur ? (cur.parent_id || null) : null; updateCrumb(); renderFolderTree(); renderVfs(); }
    function toggleViewMode() { listMode = !listMode; document.getElementById('btn-view-mode').textContent = listMode ? 'Pohled: Seznam' : 'Pohled: Mřížka'; renderVfs(); }
    function toggleDualPane() {
      dualMode = !dualMode; document.getElementById('btn-dual-pane').textContent = dualMode ? 'Single-Pane' : 'Dual-Pane';
      document.getElementById('dual-pane-wrap').style.display = dualMode ? 'block' : 'none';
      document.getElementById('single-pane-wrap').style.display = dualMode ? 'none' : 'grid';
      renderVfs();
    }
    function renderVfs() {
      updateCrumb();
      const raidList = new Set(BOOT.raid1_folders || []);
      document.getElementById('btn-cur-raid').textContent = raidList.has(curFolder || '__ROOT__') ? 'RAID-1: ZAPNUTO (Vypnout)' : 'Zapnout RAID-1 pro tuto složku';
      document.getElementById('batch-count').textContent = selectedIds.size;
      document.getElementById('batch-bar').classList.toggle('show', selectedIds.size > 0);
      if (dualMode) { renderDualPane(); return; }
      const box = document.getElementById('vfs-container');
      const q = (document.getElementById('vfs-search').value || '').trim().toLowerCase();
      const items = (BOOT.files || []).filter(f => {
        if (f.trashed) return false;
        if (q) return q.startsWith('#') ? (f.tags || []).some(t => t.toLowerCase() === q.slice(1)) : (f.name.toLowerCase().includes(q) || (f.tags || []).some(t => t.toLowerCase().includes(q)));
        return (f.parent_id || null) === curFolder;
      });
      if (!items.length) { box.innerHTML = `<div class="panel" style="padding:32px; text-align:center; color:var(--muted);">Tento adresář je prázdný.</div>`; return; }
      if (listMode) {
        box.innerHTML = `<div class="panel" style="padding:10px; overflow-x:auto;"><table><thead><tr><th style="width:28px;"></th><th>Název</th><th>Štítky & Stav</th><th>Velikost</th><th>Akce</th></tr></thead><tbody>${items.map(it => {
          const tags = (it.tags || []).map(t => `<span class="pill pill-accent">#${esc(t)}</span>`).join(' ');
          const r1 = (it.mirror_path || raidList.has(it.id)) ? `<span class="pill pill-ok">RAID-1</span>` : '';
          return `<tr onclick="selectInspect('${esc(it.id)}')" ondblclick="openVfsItem('${esc(it.id)}')" oncontextmenu="showCtxMenu(event,'${esc(it.id)}')" style="cursor:pointer;">
            <td onclick="event.stopPropagation()"><input type="checkbox" ${selectedIds.has(it.id)?'checked':''} onclick="toggleSelect(event,'${esc(it.id)}')"></td>
            <td><strong>${it.type==='folder'?'📁 ':'📄 '}${esc(it.name)}</strong></td>
            <td>${r1} ${tags} <span class="pill">${esc(String(it.acl||'private').toUpperCase())}</span></td>
            <td class="mono">${it.type==='folder'?'-':fmtBytes(it.size_bytes)}</td>
            <td onclick="event.stopPropagation()"><button class="btn btn-sm" onclick="openVfsItem('${esc(it.id)}')">Otevřít</button></td>
          </tr>`;
        }).join('')}</tbody></table></div>`;
        return;
      }
      box.innerHTML = `<div class="vfs-grid">${items.map(it => {
        const isDir = it.type === 'folder', sel = selectedIds.has(it.id), insp = inspectedId === it.id;
        const badge = isDir ? (it.locked ? '<span class="pill pill-warn">PIN</span>' : (raidList.has(it.id) ? '<span class="pill pill-ok">RAID-1</span>' : '<span class="pill">SLOŽKA</span>')) : (it.name.endsWith('.vgenc') ? '<span class="pill pill-warn">AES-256</span>' : (it.is_chunked ? '<span class="pill pill-accent">CHUNKED</span>' : `<span class="pill">${esc(String(it.acl||'private').toUpperCase())}</span>`));
        const tags = (it.tags || []).map(t => `<span class="pill pill-accent" style="font-size:10px;">#${esc(t)}</span>`).join(' ');
        return `<div class="vfs-card ${sel?'selected':''} ${insp?'inspected':''}" onclick="selectInspect('${esc(it.id)}')" ondblclick="openVfsItem('${esc(it.id)}')" oncontextmenu="showCtxMenu(event,'${esc(it.id)}')">
          <input type="checkbox" class="vfs-chk" ${sel?'checked':''} onclick="toggleSelect(event,'${esc(it.id)}')">
          <div style="display:flex; justify-content:space-between; align-items:center; margin:16px 0 8px; gap:6px;"><strong style="font-size:13.5px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${isDir ? '📁 ' : '📄 '}${esc(it.name)}</strong>${badge}</div>
          <div style="font-size:11.5px; color:var(--muted); margin-bottom:6px;">${isDir ? 'Adresář' : fmtBytes(it.size_bytes)}</div>
          <div style="min-height:20px; margin-bottom:8px;">${tags}</div>
          <div style="display:flex; gap:5px; flex-wrap:wrap;" onclick="event.stopPropagation()">
            <button class="btn btn-sm" onclick="openVfsItem('${esc(it.id)}')">Otevřít</button>
            ${!isDir && it.name.endsWith('.vgenc') ? `<button class="btn btn-sm btn-warn" onclick="openDecryptModal('${esc(it.id)}')">Dešifrovat</button>` : ''}
            ${!isDir ? `<button class="btn btn-sm" onclick="shareFile('${esc(it.id)}')">Sdílet</button>` : ''}
          </div></div>`;
      }).join('')}</div>`;
    }
    function renderDualPane() {
      const wrap = document.getElementById('dual-pane-wrap');
      function buildPane(fid, side) {
        const items = (BOOT.files || []).filter(f => !f.trashed && (f.parent_id || null) === fid);
        const destId = side === 'left' ? folder2 : curFolder;
        return `<div class="panel" style="padding:14px;"><div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
          <strong class="mono">${side==='left'?'LEVÝ':'PRAVÝ'}: ${esc(folderPathStr(fid))}</strong>
          <button class="btn btn-sm" onclick="${side==='left'?'curFolder=null':'folder2=null'}; renderDualPane();">/root</button>
        </div><table><thead><tr><th>Název</th><th>Velikost</th><th>Přenos</th></tr></thead><tbody>${items.map(it => `<tr>
          <td><a href="#" onclick="event.preventDefault(); ${it.type==='folder'?(side==='left'?`curFolder='${esc(it.id)}'`:`folder2='${esc(it.id)}'`)+';renderDualPane()':`openVfsItem('${esc(it.id)}')`}" style="color:var(--text); text-decoration:none;">${it.type==='folder'?'📁 ':'📄 '}${esc(it.name)}</a></td>
          <td class="mono">${it.type==='folder'?'-':fmtBytes(it.size_bytes)}</td>
          <td>${it.type==='file'?`<button class="btn btn-sm" onclick="dualTransfer('${esc(it.id)}','move','${esc(destId||'')}')">Přesunout</button> <button class="btn btn-sm" onclick="dualTransfer('${esc(it.id)}','copy','${esc(destId||'')}')">Kopie</button>`:''}</td>
        </tr>`).join('') || '<tr><td colspan="3" style="color:var(--muted);">Prázdná složka</td></tr>'}</tbody></table></div>`;
      }
      wrap.innerHTML = `<div class="grid-2">${buildPane(curFolder, 'left')}${buildPane(folder2, 'right')}</div>`;
    }
    async function dualTransfer(id, op, destId) {
      await fetch('/api/files/transfer', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ id, op, target_id: destId || null }) });
      toast(op === 'move' ? 'Přesunuto.' : 'Zkopírováno.'); await reloadBoot();
    }
    function selectInspect(id) { inspectedId = id; renderVfs(); renderInspector(); }
    function renderInspector() {
      const box = document.getElementById('vfs-inspector');
      const it = (BOOT.files || []).find(f => f.id === inspectedId && !f.trashed);
      if (!it) { box.innerHTML = `<div style="font-size:12.5px; color:var(--muted);"><strong>Inspektor vlastností</strong><br>Klikněte na položku pro detaily, štítky a ACL.</div>`; return; }
      const isDir = it.type === 'folder';
      const shareUrl = it.share_token ? `${window.location.origin}/s/${it.share_token}` : '';
      const liveUrl = (!isDir && it.slug) ? `${window.location.origin}/p/${BOOT.config.node_id}/${it.slug}/` : '';
      box.innerHTML = `
        <div style="font-size:11px; text-transform:uppercase; color:var(--accent); font-weight:700;">Inspektor položky</div>
        <h3 style="margin:6px 0 10px; font-size:15px; word-break:break-all;">${esc(it.name)}</h3>
        <div style="font-size:12px; color:var(--muted); line-height:1.8;">
          <div>Typ: <strong style="color:var(--text);">${isDir ? 'Složka' : esc(it.mime || 'Soubor')}</strong></div>
          <div>ACL: <strong style="color:var(--text);">${esc(String(it.acl||'private').toUpperCase())}</strong></div>
          <div>Velikost: <strong style="color:var(--text);">${isDir ? '-' : fmtBytes(it.size_bytes)}</strong></div>
          <div>Štítky: <strong style="color:var(--accent);">${(it.tags||[]).map(t=>'#'+esc(t)).join(' ') || 'žádné'}</strong></div>
          <div>RAID-1: <strong style="color:var(--text);">${it.mirror_path ? 'Ano' : 'Ne'}</strong></div>
        </div>
        <div style="display:grid; gap:7px; margin-top:14px;">
          <button class="btn btn-primary" onclick="openVfsItem('${esc(it.id)}')">Otevřít</button>
          ${!isDir ? `<a class="btn" href="/api/files/download/${encodeURIComponent(it.id)}" download="${esc(it.name)}">Stáhnout (RAID-1 fallback)</a>` : ''}
          ${!isDir && it.name.endsWith('.vgenc') ? `<button class="btn btn-warn" onclick="openDecryptModal('${esc(it.id)}')">Dešifrovat</button>` : ''}
          <button class="btn" onclick="openAddTagModal('${esc(it.id)}')">+ Přidat #štítek</button>
          <button class="btn" onclick="openAclModal('${esc(it.id)}')">ACL & PIN</button>
          <button class="btn" onclick="openRenameModal('${esc(it.id)}')">Přejmenovat</button>
          ${!isDir ? `<button class="btn" onclick="shareFile('${esc(it.id)}')">Sdílet odkaz /s/</button>` : ''}
          ${liveUrl && it.name.endsWith('.html') ? `<a class="btn" href="${esc(liveUrl)}" target="_blank">VaultSites Live Web (${it.views||0}x)</a>` : ''}
          <button class="btn btn-danger" onclick="trashItem('${esc(it.id)}')">Do koše</button>
        </div>
        ${shareUrl ? `<div style="margin-top:12px;"><input class="input mono" style="font-size:11px;" value="${esc(shareUrl)}" readonly onclick="this.select(); navigator.clipboard.writeText(this.value); toast('Zkopírováno.');"></div>` : ''}`;
    }
    function toggleSelect(e, id) { e.stopPropagation(); if (selectedIds.has(id)) selectedIds.delete(id); else selectedIds.add(id); renderVfs(); }
    function clearSelection() { selectedIds.clear(); renderVfs(); }

    async function startChunkedUpload(fileList) {
      if (!fileList || !fileList.length) return;
      const CHUNK_SIZE = 20 * 1024 * 1024;
      const box = document.getElementById('chunk-box'), st = document.getElementById('chunk-status'), sp = document.getElementById('chunk-speed'), bar = document.getElementById('chunk-bar'), det = document.getElementById('chunk-detail'), pct = document.getElementById('chunk-pct');
      box.style.display = 'block';
      for (let i = 0; i < fileList.length; i++) {
        const file = fileList[i], totalChunks = Math.max(1, Math.ceil(file.size / CHUNK_SIZE));
        st.textContent = `Inicializuji (${i+1}/${fileList.length}): ${file.name}`;
        const ir = await fetch('/api/upload/chunk-init', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ filename: file.name, parent_id: curFolder, total_size: file.size, total_chunks: totalChunks }) });
        if (!ir.ok) { const e = await ir.json(); toast(e.detail || 'Chyba', true); return; }
        const init = await ir.json(), parts = [], mirrorParts = []; let uploaded = 0; const t0 = performance.now();
        for (let c = 0; c < totalChunks; c++) {
          const start = c * CHUNK_SIZE, end = Math.min(file.size, start + CHUNK_SIZE), blob = file.slice(start, end);
          st.textContent = `Nahrávám (${i+1}/${fileList.length}): ${file.name}`; det.textContent = `Blok ${c+1} / ${totalChunks}`;
          let ok = false;
          for (let att = 1; att <= 3; att++) {
            try {
              const fd = new FormData(); fd.append('upload_id', init.upload_id); fd.append('chunk_index', c); fd.append('repo_id', init.repo_id); fd.append('mirror_repo_id', init.mirror_repo_id || ''); fd.append('chunk', blob, `part_${c}.vgpart`);
              const pr = await fetch('/api/upload/chunk-part', { method: 'POST', body: fd }); const pd = await pr.json();
              if (pd.ok) { parts.push(pd.hf_path); mirrorParts.push(pd.mirror_path || ''); ok = true; break; }
            } catch (e) {}
            await new Promise(r => setTimeout(r, 700 * att));
          }
          if (!ok) { toast(`Selhal blok ${c+1}`, true); return; }
          uploaded += (end - start); const p = Math.round((uploaded / Math.max(file.size, 1)) * 100);
          bar.style.width = p + '%'; pct.textContent = p + '%'; sp.textContent = ((uploaded / (1024*1024)) / Math.max((performance.now()-t0)/1000, 0.05)).toFixed(2) + ' MB/s';
        }
        await fetch('/api/upload/chunk-finalize', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ upload_id: init.upload_id, filename: file.name, parent_id: init.dest_parent_id, total_size: file.size, repo_id: init.repo_id, mirror_repo_id: init.mirror_repo_id || '', parts, mirror_parts: mirrorParts, auto_tags: init.auto_tags || [] }) });
        toast(`Nahráno: ${file.name}`);
      }
      box.style.display = 'none'; await reloadBoot();
    }
    async function uploadStandardFiles() {
      const inp = document.getElementById('std-upload-input'); if (!inp.files.length) { toast('Vyberte soubory.', true); return; }
      const enc = document.getElementById('std-enc-chk').checked, pass = document.getElementById('std-enc-pass').value;
      for (const f of inp.files) {
        const fd = new FormData(); fd.append('file', f); if (curFolder) fd.append('parent_id', curFolder); if (enc && pass) fd.append('encrypt_pass', pass);
        const r = await fetch('/api/files/upload', { method: 'POST', body: fd });
        if (!r.ok) { const e = await r.json(); toast(e.detail || 'Chyba', true); } else toast(`Nahráno: ${f.name}`);
      }
      inp.value = ''; await reloadBoot();
    }
    const da = document.getElementById('drop-area');
    da.addEventListener('dragover', e => { e.preventDefault(); da.classList.add('over'); });
    da.addEventListener('dragleave', () => da.classList.remove('over'));
    da.addEventListener('drop', e => { e.preventDefault(); da.classList.remove('over'); if (e.dataTransfer.files.length) startChunkedUpload(e.dataTransfer.files); });

    function openDecryptModal(id) {
      const it = (BOOT.files || []).find(f => f.id === id); if (!it) return;
      openModal(`<h3 style="margin:0 0 8px;">VaultCrypt AES-256 — Dešifrovat</h3><p style="font-size:12.5px; color:var(--muted);">Soubor: <strong>${esc(it.name)}</strong></p><input class="input" type="password" id="dec-pass" placeholder="Heslo..." style="margin-bottom:14px;"><button class="btn btn-primary" onclick="submitDecrypt('${esc(id)}')">Dešifrovat & Stáhnout</button>`);
    }
    async function submitDecrypt(id) {
      const r = await fetch('/api/files/decrypt', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ id, password: document.getElementById('dec-pass').value }) });
      if (!r.ok) { toast('Chybné heslo.', true); return; }
      const it = (BOOT.files || []).find(f => f.id === id); const a = document.createElement('a'); a.href = URL.createObjectURL(await r.blob()); a.download = it ? it.name.replace(/\.vgenc$/, '') : 'decrypted.bin'; a.click(); closeModal(); toast('Dešifrováno.');
    }
    function openAddTagModal(id) { openModal(`<h3 style="margin:0 0 10px;">Přidat #štítek</h3><input class="input" id="tag-val" placeholder="např. faktura" style="margin-bottom:12px;"><button class="btn btn-primary" onclick="submitTag('${esc(id)}')">Uložit</button>`); }
    async function submitTag(id) { await fetch('/api/files/tag', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ id, tag: document.getElementById('tag-val').value }) }); closeModal(); toast('Štítek přidán.'); await reloadBoot(); }
    function openBatchTagModal() { openModal(`<h3 style="margin:0 0 10px;">Přidat #štítek</h3><input class="input" id="btag-val" style="margin-bottom:12px;"><button class="btn btn-primary" onclick="submitBatchTag()">Přidat</button>`); }
    async function submitBatchTag() { await fetch('/api/files/batch', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ ids: Array.from(selectedIds), action: 'tag', tag: document.getElementById('btag-val').value }) }); closeModal(); clearSelection(); await reloadBoot(); }
    async function batchDownloadZip() { const r = await fetch('/api/files/zip', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ ids: Array.from(selectedIds) }) }); const a = document.createElement('a'); a.href = URL.createObjectURL(await r.blob()); a.download = 'vaultgrid_selected.zip'; a.click(); }
    async function downloadFolderZip() { const r = await fetch('/api/files/zip', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ folder_id: curFolder }) }); const a = document.createElement('a'); a.href = URL.createObjectURL(await r.blob()); a.download = 'vaultgrid_folder.zip'; a.click(); }
    async function batchSetAcl(acl) { await fetch('/api/files/batch', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ ids: Array.from(selectedIds), action: 'acl', acl }) }); clearSelection(); await reloadBoot(); }
    async function batchTrash() { await fetch('/api/files/batch', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ ids: Array.from(selectedIds), action: 'trash' }) }); clearSelection(); await reloadBoot(); }
    function openBatchMoveModal() {
      const dirs = (BOOT.files || []).filter(f => f.type === 'folder' && !f.trashed && !selectedIds.has(f.id));
      openModal(`<h3 style="margin:0 0 10px;">Přesunout ${selectedIds.size} položek</h3><select id="bm-target" style="margin-bottom:14px;"><option value="">/ (Kořen)</option>${dirs.map(d => `<option value="${esc(d.id)}">${esc(d.name)}</option>`).join('')}</select><button class="btn btn-primary" onclick="submitBatchMove()">Přesunout</button>`);
    }
    async function submitBatchMove() { await fetch('/api/files/batch', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ ids: Array.from(selectedIds), action: 'move', target_id: document.getElementById('bm-target').value || null }) }); closeModal(); clearSelection(); await reloadBoot(); }

    function openPinKeypadModal(onSuccess) {
      let pinVal = '';
      openModal(`<h3 style="margin:0 0 6px; text-align:center;">Šifrovaný trezor VaultGrid</h3><p style="margin:0 0 12px; text-align:center; font-size:12.5px; color:var(--muted);">Zadejte 4místný PIN</p><div id="pin-dots" style="text-align:center; font-size:24px; letter-spacing:10px; height:32px; color:var(--accent);">○ ○ ○ ○</div><div class="pin-pad">${[1,2,3,4,5,6,7,8,9,'C',0,'OK'].map(k => `<div class="pin-key" onclick="pressPin('${k}')">${k}</div>`).join('')}</div>`);
      window.pressPin = async (k) => {
        if (k === 'C') pinVal = '';
        else if (k === 'OK' || pinVal.length === 3) {
          if (k !== 'OK') pinVal += k;
          const r = await fetch('/api/vault/verify-pin', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ pin: pinVal }) });
          if (r.ok) { closeModal(); onSuccess(); } else { pinVal = ''; toast('Chybný PIN.', true); }
        } else if (pinVal.length < 4) pinVal += k;
        const dots = document.getElementById('pin-dots'); if (dots) dots.textContent = Array.from({length:4}, (_,i) => i < pinVal.length ? '●' : '○').join(' ');
      };
    }
    async function openVfsItem(id) {
      const it = (BOOT.files || []).find(f => f.id === id); if (!it) return;
      if (it.locked && !unlocked.has(it.id)) { openPinKeypadModal(() => { unlocked.add(it.id); openVfsItem(id); }); return; }
      if (it.type === 'folder') { curFolder = it.id; goView('files'); updateCrumb(); renderFolderTree(); renderVfs(); }
      else if (it.name.match(/\.(html|htm|css|js|py|md|txt|json|csv|xml|yml|yaml)$/i)) { goView('studio'); openStudioTab(it.id); }
      else previewMedia(it.id);
    }
    function showCtxMenu(e, id) {
      e.preventDefault(); e.stopPropagation(); const it = (BOOT.files || []).find(f => f.id === id); if (!it) return;
      const menu = document.getElementById('ctx-menu');
      menu.innerHTML = `<div class="ctx-item" onclick="openVfsItem('${esc(id)}')">Otevřít</div>${it.type==='file'?`<div class="ctx-item" onclick="shareFile('${esc(id)}')">Veřejný odkaz</div>`:''}<div class="ctx-item" onclick="openAddTagModal('${esc(id)}')">Přidat #štítek</div><div class="ctx-item" onclick="openAclModal('${esc(id)}')">ACL & PIN</div><div class="ctx-item" onclick="openRenameModal('${esc(id)}')">Přejmenovat</div><div class="ctx-item" style="color:#fca5a5;" onclick="trashItem('${esc(id)}')">Do koše</div>`;
      menu.style.left = Math.min(window.innerWidth - 210, e.clientX) + 'px'; menu.style.top = Math.min(window.innerHeight - 210, e.clientY) + 'px'; menu.classList.add('open');
    }
    function closeCtxMenu() { document.getElementById('ctx-menu').classList.remove('open'); }
    function openNewFolderModal() { openModal(`<h3 style="margin:0 0 12px;">Nová složka</h3><input class="input" id="nf-name" placeholder="Název složky" style="margin-bottom:10px;"><label style="display:flex; align-items:center; gap:8px; margin-bottom:16px;"><input type="checkbox" id="nf-lock" style="width:auto;"> Uzamknout 4místným PINem</label><button class="btn btn-primary" onclick="submitNewFolder()">Vytvořit</button>`); }
    async function submitNewFolder() { const n = document.getElementById('nf-name').value.trim(); if (!n) return; await fetch('/api/files/folder', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ name: n, parent_id: curFolder, locked: document.getElementById('nf-lock').checked }) }); closeModal(); toast('Složka vytvořena.'); await reloadBoot(); }
    function openNewFileModal() { openModal(`<h3 style="margin:0 0 12px;">Nový soubor</h3><input class="input" id="nc-name" value="projekt.html" style="margin-bottom:12px;"><button class="btn btn-primary" onclick="submitNewFile()">Vytvořit a otevřít ve Studiu</button>`); }
    async function submitNewFile() { const n = document.getElementById('nc-name').value.trim(); if (!n) return; const r = await fetch('/api/files/create', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ name: n, parent_id: curFolder, content: n.endsWith('.html') ? '<h1>VaultSites Page</h1>' : '' }) }); const d = await r.json(); closeModal(); await reloadBoot(); if (d.id) { goView('studio'); openStudioTab(d.id); } }
    function openRenameModal(id) { const it = (BOOT.files || []).find(f => f.id === id); if (!it) return; openModal(`<h3 style="margin:0 0 12px;">Přejmenovat</h3><input class="input" id="rn-name" value="${esc(it.name)}" style="margin-bottom:14px;"><button class="btn btn-primary" onclick="submitRename('${esc(id)}')">Uložit</button>`); }
    async function submitRename(id) { await fetch('/api/files/rename', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ id, name: document.getElementById('rn-name').value }) }); closeModal(); await reloadBoot(); }
    function openAclModal(id) {
      const it = (BOOT.files || []).find(f => f.id === id); if (!it) return;
      openModal(`<h3 style="margin:0 0 10px;">ACL: ${esc(it.name)}</h3><select id="acl-mode" style="margin-bottom:10px;"><option value="private" ${it.acl==='private'?'selected':''}>Private</option><option value="team" ${it.acl==='team'?'selected':''}>Team</option><option value="public" ${it.acl==='public'?'selected':''}>Public</option></select><input class="input" id="acl-users" value="${esc((it.allowed_users||[]).join(', '))}" placeholder="jan, petr" style="margin-bottom:10px;"><label style="display:flex; align-items:center; gap:8px; margin-bottom:14px;"><input type="checkbox" id="acl-lock" style="width:auto;" ${it.locked?'checked':''}> Vyžadovat PIN</label><button class="btn btn-primary" onclick="submitAcl('${esc(id)}')">Uložit</button>`);
    }
    async function submitAcl(id) { const users = document.getElementById('acl-users').value.split(',').map(s => s.trim()).filter(Boolean); await fetch('/api/files/acl', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ id, acl: document.getElementById('acl-mode').value, allowed_users: users, locked: document.getElementById('acl-lock').checked }) }); closeModal(); await reloadBoot(); }
    function previewMedia(id) {
      const it = (BOOT.files || []).find(f => f.id === id); if (!it) return; const url = '/api/files/raw/' + encodeURIComponent(id);
      let embed = `<iframe src="${url}" style="width:100%; height:440px; border:none; border-radius:10px; background:#fff;"></iframe>`;
      if ((it.mime||'').startsWith('image/')) embed = `<img src="${url}" style="max-width:100%; max-height:460px; border-radius:10px; display:block; margin:auto;">`;
      if ((it.mime||'').startsWith('video/')) embed = `<video src="${url}" controls autoplay style="width:100%; max-height:460px; border-radius:10px;"></video>`;
      if ((it.mime||'').startsWith('audio/')) embed = `<audio src="${url}" controls autoplay style="width:100%; margin:20px 0;"></audio>`;
      openModal(`<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;"><strong>${esc(it.name)}</strong><a class="btn btn-primary" href="${url}" download="${esc(it.name)}">Stáhnout</a></div>${embed}`);
    }
    async function shareFile(id) { const r = await fetch('/api/files/share', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ id }) }); const d = await r.json(); openModal(`<h3 style="margin:0 0 8px;">Veřejný odkaz</h3><input class="input mono" value="${esc(window.location.origin+'/s/'+d.share_token)}" readonly onclick="this.select(); navigator.clipboard.writeText(this.value); toast('Zkopírováno.');">`); await reloadBoot(); }
    async function trashItem(id) { await fetch('/api/files/trash', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ id, trashed: true }) }); if (inspectedId === id) inspectedId = null; toast('Do koše.'); await reloadBoot(); }

    // --- POOLS, RAID-1, TRASH ---
    async function toggleCurrentFolderRaid1() { await fetch('/api/pools/toggle-raid', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ folder_id: curFolder || '__ROOT__' }) }); toast('RAID-1 přepnuto.'); await reloadBoot(); }
    function renderPools() {
      const pools = BOOT.storage_pools || [];
      document.getElementById('pools-table-wrap').innerHTML = `<table><thead><tr><th>Pool</th><th>Repozitář</th><th>Kapacita</th><th>Stav</th><th>Akce</th></tr></thead><tbody>${pools.map(p => `<tr><td><strong>${esc(p.label)}</strong></td><td class="mono">${esc(p.repo_id)}</td><td class="mono">${p.quota_gb} GB</td><td><span class="pill ${p.is_active_write?'pill-ok':'pill-accent'}">${p.is_active_write?'AKTIVNÍ ZÁPIS':'RAID-1 READY'}</span></td><td>${!p.is_active_write?`<button class="btn btn-sm" onclick="setActivePool('${esc(p.id)}')">Aktivovat</button>`:''} ${pools.length>1?`<button class="btn btn-sm btn-danger" onclick="removePool('${esc(p.id)}')">Odpojit</button>`:''}</td></tr>`).join('')}</tbody></table>`;
      const rf = BOOT.raid1_folders || [];
      document.getElementById('raid-folders-wrap').innerHTML = rf.length ? `<table><thead><tr><th>Složka</th><th>Stav</th><th>Akce</th></tr></thead><tbody>${rf.map(fid => `<tr><td class="mono">${fid==='__ROOT__'?'/ (Kořen)':esc(folderPathStr(fid))}</td><td><span class="pill pill-ok">RAID-1</span></td><td><button class="btn btn-sm btn-danger" onclick="toggleRaidById('${esc(fid)}')">Vypnout</button></td></tr>`).join('')}</tbody></table>` : '<div style="color:var(--muted);">Žádné RAID-1 složky.</div>';
    }
    async function addStoragePool() { await fetch('/api/pools/add', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ label: document.getElementById('pool-lbl').value, repo_id: document.getElementById('pool-repo').value, quota_gb: Number(document.getElementById('pool-gb').value || 300) }) }); toast('Pool připojen.'); await reloadBoot(); }
    async function setActivePool(id) { await fetch('/api/pools/set-active', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ id }) }); await reloadBoot(); }
    async function removePool(id) { await fetch('/api/pools/remove', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ id }) }); await reloadBoot(); }
    async function toggleRaidById(fid) { await fetch('/api/pools/toggle-raid', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ folder_id: fid }) }); await reloadBoot(); }
    async function syncRaidMirrors() { const r = await fetch('/api/pools/sync-raid', { method: 'POST' }); const d = await r.json(); toast(`Synchronizováno: ${d.replicated || 0}`); await reloadBoot(); }
    function renderTrash() {
      const grid = document.getElementById('trash-grid'), items = (BOOT.files || []).filter(f => f.trashed);
      if (!items.length) { grid.innerHTML = `<div class="panel" style="grid-column:1/-1; text-align:center; padding:30px; color:var(--muted);">Koš je prázdný.</div>`; return; }
      grid.innerHTML = items.map(it => `<div class="vfs-card"><strong>${esc(it.name)}</strong><div style="display:flex; gap:6px; margin-top:12px;"><button class="btn btn-sm" onclick="restoreTrash('${esc(it.id)}')">Obnovit</button><button class="btn btn-sm btn-danger" onclick="permDelete('${esc(it.id)}')">Smazat</button></div></div>`).join('');
    }
    async function restoreTrash(id) { await fetch('/api/files/trash', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ id, trashed: false }) }); await reloadBoot(); }
    async function permDelete(id) { await fetch('/api/files/delete', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ id }) }); await reloadBoot(); }
    async function emptyTrash() { await fetch('/api/files/empty-trash', { method: 'POST' }); toast('Koš vysypán.'); await reloadBoot(); }

    // --- WARPDROP, LEECHER, MEDIA ---
    function onP2PFiles(fl) { p2pFiles = Array.from(fl || []); document.getElementById('p2p-sel-info').textContent = p2pFiles.length ? `Vybráno: ${p2pFiles.length} (${fmtBytes(p2pFiles.reduce((a,b)=>a+b.size,0))})` : 'Žádné soubory'; }
    async function startP2PSender() {
      if (!p2pFiles.length) { toast('Vyberte soubory.', true); return; }
      document.getElementById('p2p-state').textContent = 'STAV: ČEKÁM NA PŘÍJEMCE';
      p2pPc = new RTCPeerConnection({ iceServers: [{ urls: 'stun:stun.l.google.com:19302' }] });
      p2pDc = p2pPc.createDataChannel('warpdrop', { ordered: true }); p2pDc.binaryType = 'arraybuffer';
      const cands = []; p2pPc.onicecandidate = e => { if (e.candidate) cands.push(e.candidate); };
      await p2pPc.setLocalDescription(await p2pPc.createOffer()); await new Promise(r => setTimeout(r, 800));
      const r = await fetch('/api/warpdrop/create', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ offer: JSON.stringify(p2pPc.localDescription), candidates: JSON.stringify(cands) }) });
      const d = await r.json(); document.getElementById('p2p-pin-lbl').textContent = d.pin;
      document.getElementById('p2p-qr').src = `https://api.qrserver.com/v1/create-qr-code/?size=180x180&data=${encodeURIComponent(window.location.origin+'/?warpdrop_pin='+d.pin)}`;
      document.getElementById('p2p-pair-box').style.display = 'block';
      p2pDc.onopen = async () => {
        document.getElementById('p2p-state').textContent = 'STAV: P2P AKTIVNÍ'; const CHUNK = 65536;
        for (const f of p2pFiles) {
          p2pDc.send(JSON.stringify({ type: 'meta', name: f.name, size: f.size, mime: f.type })); document.getElementById('p2p-lbl').textContent = `Odesílám: ${f.name}`;
          let off = 0; const t0 = performance.now();
          while (off < f.size) {
            if (p2pDc.bufferedAmount > 4194304) { await new Promise(x => setTimeout(x, 25)); continue; }
            const buf = await f.slice(off, off + CHUNK).arrayBuffer(); p2pDc.send(buf); off += buf.byteLength;
            document.getElementById('p2p-bar').style.width = Math.round((off/f.size)*100) + '%';
            document.getElementById('p2p-speed').textContent = ((off/1048576)/Math.max((performance.now()-t0)/1000,0.05)).toFixed(2) + ' MB/s';
          }
          p2pDc.send(JSON.stringify({ type: 'eof' }));
        }
        document.getElementById('p2p-lbl').textContent = 'Přenos dokončen!';
      };
      p2pPoll = setInterval(async () => {
        const pd = await (await fetch(`/api/warpdrop/poll?pin=${d.pin}`)).json();
        if (pd.answer && !p2pPc.currentRemoteDescription) {
          await p2pPc.setRemoteDescription(new RTCSessionDescription(JSON.parse(pd.answer)));
          for (const c of JSON.parse(pd.receiver_candidates || '[]')) await p2pPc.addIceCandidate(new RTCIceCandidate(c));
          clearInterval(p2pPoll);
        }
      }, 1200);
    }
    async function joinP2PReceiver() {
      const pin = document.getElementById('p2p-rx-pin').value.trim(); if (pin.length !== 4) { toast('Zadejte 4místný PIN.', true); return; }
      const pr = await fetch(`/api/warpdrop/poll?pin=${pin}`); if (!pr.ok) { toast('Místnost neexistuje.', true); return; }
      const pd = await pr.json(); p2pPc = new RTCPeerConnection({ iceServers: [{ urls: 'stun:stun.l.google.com:19302' }] });
      const rc = []; p2pPc.onicecandidate = e => { if (e.candidate) rc.push(e.candidate); };
      let meta = null, chunks = [], rx = 0, t0 = 0;
      p2pPc.ondatachannel = ev => {
        const ch = ev.channel; ch.binaryType = 'arraybuffer';
        ch.onopen = () => { document.getElementById('p2p-state').textContent = 'STAV: PŘIJÍMÁM'; };
        ch.onmessage = m => {
          if (typeof m.data === 'string') {
            const msg = JSON.parse(m.data);
            if (msg.type === 'meta') { meta = msg; chunks = []; rx = 0; t0 = performance.now(); document.getElementById('p2p-lbl').textContent = `Přijímám: ${msg.name}`; }
            else if (msg.type === 'eof' && meta) { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(chunks, { type: meta.mime || 'application/octet-stream' })); a.download = meta.name; a.click(); document.getElementById('p2p-lbl').textContent = `Uloženo: ${meta.name}`; }
          } else {
            chunks.push(m.data); rx += m.data.byteLength;
            if (meta && meta.size) { document.getElementById('p2p-bar').style.width = Math.round((rx/meta.size)*100)+'%'; document.getElementById('p2p-speed').textContent = ((rx/1048576)/Math.max((performance.now()-t0)/1000,0.05)).toFixed(2)+' MB/s'; }
          }
        };
      };
      await p2pPc.setRemoteDescription(new RTCSessionDescription(JSON.parse(pd.offer)));
      for (const c of JSON.parse(pd.sender_candidates || '[]')) await p2pPc.addIceCandidate(new RTCIceCandidate(c));
      await p2pPc.setLocalDescription(await p2pPc.createAnswer()); await new Promise(r => setTimeout(r, 800));
      await fetch('/api/warpdrop/join', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ pin, answer: JSON.stringify(p2pPc.localDescription), candidates: JSON.stringify(rc) }) });
    }
    async function runUrlLeecher() {
      const r = await fetch('/api/leecher/fetch', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ source_url: document.getElementById('leech-url').value, dest_folder: document.getElementById('leech-folder').value, custom_filename: document.getElementById('leech-name').value, encrypt_pass: document.getElementById('leech-enc').checked ? document.getElementById('leech-pass').value : '' }) });
      const d = await r.json(); if (!r.ok) { toast(d.detail || 'Chyba', true); return; } toast(`Staženo: ${d.filename}`); await reloadBoot();
    }
    function renderLeecherHistory() {
      const logs = BOOT.leecher_logs || [];
      document.getElementById('leecher-history').innerHTML = logs.length ? `<table><thead><tr><th>Čas</th><th>Soubor</th><th>URL</th><th>Velikost</th></tr></thead><tbody>${logs.map(l => `<tr><td class="mono">${esc(l.at)}</td><td><strong>${esc(l.filename)}</strong></td><td class="mono">${esc(l.source_url)}</td><td class="mono">${fmtBytes(l.size_bytes)}</td></tr>`).join('')}</tbody></table>` : '<div style="color:var(--muted);">Žádné přenosy.</div>';
    }
    function renderVaultFlix() {
      const vids = (BOOT.files || []).filter(f => !f.trashed && f.type === 'file' && /\.(mp4|mov|avi|webm|mkv)$/i.test(f.name));
      document.getElementById('vf-grid').innerHTML = vids.length ? vids.map(v => `<div class="media-card"><div class="media-poster">🎬</div><div style="padding:12px;"><strong>${esc(v.name)}</strong><div style="font-size:12px; color:var(--muted); margin:4px 0 10px;">${fmtBytes(v.size_bytes)}</div><button class="btn btn-sm btn-primary" style="width:100%;" onclick="playVf('${esc(v.id)}')">Přehrát</button></div></div>`).join('') : '<div class="panel" style="grid-column:1/-1; padding:24px; color:var(--muted);">Knihovna videí je prázdná.</div>';
    }
    function playVf(id) {
      const v = (BOOT.files || []).find(f => f.id === id); if (!v) return;
      document.getElementById('vf-player-box').style.display = 'block'; document.getElementById('vf-title').textContent = v.name;
      const el = document.getElementById('vf-video'); el.src = '/api/files/raw/' + encodeURIComponent(id); el.play();
    }
    function closeVfPlayer() { document.getElementById('vf-video').pause(); document.getElementById('vf-player-box').style.display = 'none'; }
    function getAudioTracks() { return (BOOT.files || []).filter(f => !f.trashed && f.type === 'file' && /\.(mp3|wav|flac|ogg|m4a)$/i.test(f.name)); }
    function renderVaultBeats() {
      const tr = getAudioTracks();
      document.getElementById('vb-list').innerHTML = tr.length ? `<table><thead><tr><th>#</th><th>Skladba</th><th>Velikost</th></tr></thead><tbody>${tr.map((t,i)=>`<tr style="cursor:pointer;" onclick="playVb(${i})"><td class="mono">${i+1}</td><td><strong>${esc(t.name)}</strong></td><td class="mono">${fmtBytes(t.size_bytes)}</td></tr>`).join('')}</tbody></table>` : '<div style="color:var(--muted);">Žádné skladby.</div>';
    }
    function playVb(i) { const tr = getAudioTracks(); if (!tr.length) return; vbIdx = (i + tr.length) % tr.length; const el = document.getElementById('vb-audio'); el.src = '/api/files/raw/' + encodeURIComponent(tr[vbIdx].id); document.getElementById('vb-now').textContent = tr[vbIdx].name; el.play(); }
    function vbNext() { const tr = getAudioTracks(); playVb(vbShuffle ? Math.floor(Math.random()*tr.length) : vbIdx + 1); }
    function vbPrev() { playVb(vbIdx - 1); }
    function vbToggleShuffle() { vbShuffle = !vbShuffle; document.getElementById('vb-mode').textContent = vbShuffle ? 'Shuffle' : 'Sekvenční'; }
    function vbToggleLoop() { const el = document.getElementById('vb-audio'); el.loop = !el.loop; }
    function renderGallery() {
      const imgs = (BOOT.files || []).filter(f => !f.trashed && f.type === 'file' && /\.(png|jpg|jpeg|gif|webp|svg)$/i.test(f.name));
      document.getElementById('gallery-grid').innerHTML = imgs.length ? imgs.map(im => `<div class="media-card" style="cursor:pointer;" onclick="previewMedia('${esc(im.id)}')"><div class="media-poster"><img src="/api/files/raw/${encodeURIComponent(im.id)}"></div><div style="padding:9px; font-size:12px;">${esc(im.name)}</div></div>`).join('') : '<div class="panel" style="grid-column:1/-1; padding:24px; color:var(--muted);">Žádné obrázky.</div>';
    }

    // --- CODE STUDIO + AI WEB GENERATOR ---
    function renderStudioList() {
      const sel = document.getElementById('studio-sel'), list = (BOOT.files || []).filter(f => f.type === 'file' && !f.trashed);
      sel.innerHTML = list.map(f => `<option value="${esc(f.id)}">${esc(f.name)}</option>`).join('');
      if (list.length && !openTabs.length) openStudioTab(list[0].id);
      renderTabsBar();
    }
    function renderTabsBar() {
      document.getElementById('studio-tabs').innerHTML = openTabs.map(tid => {
        const f = (BOOT.files || []).find(x => x.id === tid); if (!f) return '';
        return `<div class="ed-tab ${tid===activeTabId?'active':''}" onclick="openStudioTab('${esc(tid)}')"><span>${esc(f.name)}</span><span onclick="closeStudioTab(event,'${esc(tid)}')" style="opacity:0.65;">✕</span></div>`;
      }).join('');
    }
    async function openStudioTab(id) {
      if (!openTabs.includes(id)) openTabs.push(id);
      activeTabId = id; document.getElementById('studio-sel').value = id; renderTabsBar();
      const it = (BOOT.files || []).find(f => f.id === id); if (!it) return;
      if (tabBuffers[id] === undefined) { tabBuffers[id] = await (await fetch('/api/files/raw/' + encodeURIComponent(id))).text(); }
      document.getElementById('studio-code').value = tabBuffers[id]; renderPreview();
      if (it.slug) document.getElementById('studio-url').href = `/p/${BOOT.config.node_id}/${it.slug}/`;
    }
    function closeStudioTab(e, id) { e.stopPropagation(); openTabs = openTabs.filter(x => x !== id); delete tabBuffers[id]; if (activeTabId === id) activeTabId = openTabs[0] || null; renderTabsBar(); if (activeTabId) openStudioTab(activeTabId); else { document.getElementById('studio-code').value = ''; document.getElementById('studio-frame').srcdoc = ''; } }
    function onStudioEdit() { if (activeTabId) tabBuffers[activeTabId] = document.getElementById('studio-code').value; renderPreview(); }
    function setPreviewWidth(w) { document.getElementById('studio-frame').style.width = w; }
    function renderPreview() {
      let code = document.getElementById('studio-code').value;
      const cssFile = (BOOT.files || []).find(f => f.name === 'style.css' && !f.trashed);
      if (cssFile && tabBuffers[cssFile.id]) code = code.replace('<link rel="stylesheet" href="style.css">', `<style>${tabBuffers[cssFile.id]}</style>`);
      document.getElementById('studio-frame').srcdoc = code;
    }
    async function saveStudio() { if (!activeTabId) return; await fetch('/api/files/update', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ id: activeTabId, content: document.getElementById('studio-code').value }) }); toast('Uloženo a publikováno.'); await reloadBoot(); }
    function showVersionsModal() {
      const it = (BOOT.files || []).find(f => f.id === activeTabId), vers = (it && it.versions) || [];
      openModal(`<h3 style="margin:0 0 10px;">Revize: ${esc(it ? it.name : '')}</h3>${vers.length ? vers.map((v, i) => `<div style="padding:8px 0; border-bottom:1px solid var(--border); display:flex; justify-content:space-between;"><span>Revize #${vers.length-i} (${esc(v.saved_at)})</span><button class="btn btn-sm" onclick="restoreVersion(${i})">Obnovit</button></div>`).join('') : '<p style="color:var(--muted);">Žádné starší revize.</p>'}`);
    }
    function restoreVersion(i) { const it = (BOOT.files || []).find(f => f.id === activeTabId); if (it && it.versions && it.versions[i]) { tabBuffers[activeTabId] = it.versions[i].content; document.getElementById('studio-code').value = tabBuffers[activeTabId]; renderPreview(); closeModal(); } }
    function openAiWebGenModal() {
      openModal(`<h3 style="margin:0 0 8px;">AI Generátor webové stránky</h3><p style="font-size:12.5px; color:var(--muted);">Popište, jaký web chcete vygenerovat do aktivní záložky:</p><textarea class="input" id="ai-web-p" rows="3" placeholder="Např.: Moderní landing page pro autoservis s ceníkem a kontaktem..." style="margin-bottom:12px;"></textarea><button class="btn btn-primary" onclick="generateAiWeb()">Vygenerovat HTML/CSS</button>`);
    }
    async function generateAiWeb() {
      const r = await fetch('/api/ai/generate-web', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ prompt: document.getElementById('ai-web-p').value }) });
      const d = await r.json();
      if (d.html && activeTabId) { tabBuffers[activeTabId] = d.html; document.getElementById('studio-code').value = d.html; renderPreview(); closeModal(); toast('Web vygenerován!'); }
    }

    // --- VAULTDROP, BACKUP (WORM), RULES, TOKENS ---
    function renderVaultDrop() {
      const files = (BOOT.files || []).filter(f => f.type === 'file' && !f.trashed);
      document.getElementById('vd-file').innerHTML = files.map(f => `<option value="${esc(f.id)}">${esc(f.name)}</option>`).join('');
      const drops = BOOT.vault_drops || [];
      document.getElementById('vd-table-wrap').innerHTML = drops.length ? `<table><thead><tr><th>Typ</th><th>Název</th><th>Odkaz</th><th>Stažení</th><th>Akce</th></tr></thead><tbody>${drops.map(d => {
        const path = d.type === 'upload_request' ? `/drop-upload/${d.token}` : `/drop/${d.token}`;
        return `<tr><td><span class="pill ${d.type==='upload_request'?'pill-warn':'pill-ok'}">${d.type==='upload_request'?'UPLOAD':'SDÍLENÍ'}</span></td><td><strong>${esc(d.label)}</strong></td><td class="mono"><a href="${path}" target="_blank" style="color:var(--accent);">${path}</a></td><td class="mono">${d.downloads_used||0}/${d.max_downloads||'∞'}</td><td><button class="btn btn-sm btn-danger" onclick="revokeDrop('${esc(d.id)}')">Zrušit</button></td></tr>`;
      }).join('')}</tbody></table>` : '<div style="color:var(--muted);">Žádné odkazy.</div>';
    }
    async function createVaultDropLink() { await fetch('/api/vaultdrop/create-link', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ file_id: document.getElementById('vd-file').value, expire_hours: Number(document.getElementById('vd-exp').value), max_downloads: Number(document.getElementById('vd-max').value), password: document.getElementById('vd-pass').value }) }); toast('Odkaz vytvořen.'); await reloadBoot(); }
    async function createVaultDropRequest() { await fetch('/api/vaultdrop/create-request', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ label: document.getElementById('vdu-title').value, dest_folder: document.getElementById('vdu-folder').value, password: document.getElementById('vdu-pass').value }) }); toast('Schránka vytvořena.'); await reloadBoot(); }
    async function revokeDrop(id) { await fetch('/api/vaultdrop/revoke', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ id }) }); await reloadBoot(); }

    function renderBackup() {
      const profs = BOOT.backup_profiles || [];
      document.getElementById('bk-profiles-wrap').innerHTML = `<h3 style="margin:0 0 10px; font-size:15px;">Zálohovací profily</h3>` + (profs.length ? `<table><thead><tr><th>Profil</th><th>Zdroj</th><th>WORM Shield</th><th>Poslední běh</th><th>Akce</th></tr></thead><tbody>${profs.map(p => `<tr><td><strong>${esc(p.name)}</strong></td><td class="mono">${esc(p.source_folder)}</td><td>${p.worm_lock?'<span class="pill pill-ok">WORM 14d</span>':'-'}</td><td class="mono">${esc(p.last_run||'Nikdy')}</td><td><button class="btn btn-sm btn-primary" onclick="runBackup('${esc(p.id)}')">Spustit</button> <button class="btn btn-sm btn-danger" onclick="delBackup('${esc(p.id)}')">Smazat</button></td></tr>`).join('')}</tbody></table>` : '<div style="color:var(--muted);">Žádné profily.</div>');
      const snaps = BOOT.backup_snapshots || [];
      document.getElementById('bk-snaps-wrap').innerHTML = `<h3 style="margin:0 0 10px; font-size:15px;">Snímky & SHA-256</h3>` + (snaps.length ? `<table><thead><tr><th>Profil</th><th>Čas</th><th>Souborů</th><th>WORM Zámek</th><th>SHA-256</th></tr></thead><tbody>${snaps.map(s => `<tr><td><strong>${esc(s.profile_name)}</strong></td><td class="mono">${esc(s.timestamp)}</td><td class="mono">${s.file_count} (${fmtBytes(s.total_size)})</td><td>${s.worm_until?`<span class="pill pill-warn">Do ${esc(s.worm_until.slice(0,10))}</span>`:'-'}</td><td class="mono">${esc(s.sha256_short)}</td></tr>`).join('')}</tbody></table>` : '<div style="color:var(--muted);">Žádné snímky.</div>');
    }
    async function createBackupProfile() { await fetch('/api/backup/create-profile', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ name: document.getElementById('bk-name').value, source_folder: document.getElementById('bk-src').value, retention: Number(document.getElementById('bk-ret').value), worm_lock: document.getElementById('bk-worm').checked }) }); toast('Profil uložen.'); await reloadBoot(); }
    async function runBackup(id) { await fetch('/api/backup/run', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ id }) }); toast('Snímek vytvořen.'); await reloadBoot(); }
    async function delBackup(id) { const r = await fetch('/api/backup/delete-profile', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ id }) }); if (!r.ok) { const e = await r.json(); toast(e.detail || 'Blokováno WORM štítem', true); } await reloadBoot(); }

    function renderRules() {
      const rules = BOOT.vault_rules || [];
      document.getElementById('vr-table-wrap').innerHTML = rules.length ? `<table><thead><tr><th>Název</th><th>Podmínka</th><th>Akce</th><th>Správa</th></tr></thead><tbody>${rules.map(r => `<tr><td><strong>${esc(r.name)}</strong></td><td class="mono">*.${esc(r.ext||'*')} ve ${esc(r.src_folder||'kdekoli')}</td><td class="mono">-> ${esc(r.dest_folder||'-')} | #${esc(r.add_tag||'-')}</td><td><button class="btn btn-sm btn-danger" onclick="delRule('${esc(r.id)}')">Smazat</button></td></tr>`).join('')}</tbody></table>` : '<div style="color:var(--muted);">Žádná pravidla.</div>';
    }
    async function addVaultRule() { await fetch('/api/rules/add', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ name: document.getElementById('vr-name').value, ext: document.getElementById('vr-ext').value, src_folder: document.getElementById('vr-src').value, dest_folder: document.getElementById('vr-dest').value, add_tag: document.getElementById('vr-tag').value }) }); toast('Pravidlo uloženo.'); await reloadBoot(); }
    async function delRule(id) { await fetch('/api/rules/delete', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ id }) }); await reloadBoot(); }
    async function runVaultRulesNow() { const r = await fetch('/api/rules/run-now', { method: 'POST' }); const d = await r.json(); toast(`Pravidla aplikována (${d.affected || 0}).`); await reloadBoot(); }
    function renderTokens() {
      const toks = BOOT.api_tokens || [];
      document.getElementById('tok-table-wrap').innerHTML = toks.length ? `<table><thead><tr><th>Název</th><th>Token</th><th>Správa</th></tr></thead><tbody>${toks.map(t => `<tr><td><strong>${esc(t.label)}</strong></td><td class="mono">${esc(t.masked)}</td><td><button class="btn btn-sm btn-danger" onclick="revokeToken('${esc(t.id)}')">Zneplatnit</button></td></tr>`).join('')}</tbody></table>` : '<div style="color:var(--muted);">Žádné tokeny.</div>';
    }
    async function createApiToken() { const d = await (await fetch('/api/tokens/create', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ label: document.getElementById('tok-lbl').value }) })).json(); const b = document.getElementById('tok-created'); b.style.display = 'block'; b.innerHTML = `<strong>Token:</strong> <span class="mono">${esc(d.token)}</span>`; await reloadBoot(); }
    async function revokeToken(id) { await fetch('/api/tokens/revoke', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ id }) }); await reloadBoot(); }

    // --- USERS, 2FA TOTP, AUDIT, MAINTENANCE, CHAT, CLI, FLEET ---
    function renderUsersTable() {
      document.getElementById('users-count-lbl').textContent = (BOOT.users || []).length;
      const quotas = BOOT.user_quotas_mb || {};
      document.getElementById('users-tbody').innerHTML = (BOOT.users || []).map(u => {
        const r = String(u.role || 'member'), qGb = quotas[u.username] ? (Number(quotas[u.username]) / 1024).toFixed(1) : '0';
        return `<tr>
          <td><strong>${esc(u.display_name || u.username)}</strong> <span class="mono" style="color:var(--muted);">(@${esc(u.username)})</span></td>
          <td>${esc(u.email || '-')}</td>
          <td><span class="pill pill-accent">${esc(r.toUpperCase())}</span></td>
          <td>${u.totp_enabled ? '<span class="pill pill-ok">2FA ZAP</span>' : '<span class="pill">VYP</span>'}</td>
          <td><div style="display:flex; gap:5px;"><input type="number" step="0.5" min="0" value="${qGb}" id="uq-${esc(u.username)}" style="width:72px; padding:4px 7px;"><button class="btn btn-sm" onclick="setUserQuota('${esc(u.username)}')">Uložit</button></div></td>
          <td><select style="width:auto; padding:4px 8px; font-size:12px;" onchange="changeUserRole('${esc(u.username)}', this.value)">
            ${['member','editor','teacher','student','admin','superadmin'].map(x => `<option value="${x}" ${r===x?'selected':''}>${x.toUpperCase()}</option>`).join('')}
          </select></td>
        </tr>`;
      }).join('');
    }
    async function open2faSetupModal() {
      const r = await fetch('/api/auth/2fa/setup', { method: 'POST' });
      const d = await r.json();
      const qr = `https://api.qrserver.com/v1/create-qr-code/?size=180x180&data=${encodeURIComponent(d.uri)}`;
      openModal(`
        <h3 style="margin:0 0 8px;">Dvoufázové ověření (2FA TOTP)</h3>
        <p style="font-size:12.5px; color:var(--muted);">Naskenujte QR kód v aplikaci Google / Microsoft Authenticator a zadejte 6místný kód pro aktivaci:</p>
        <div style="text-align:center; margin:10px 0;"><img src="${qr}" style="width:170px; height:170px; background:#fff; padding:6px; border-radius:8px;"></div>
        <div class="mono" style="font-size:11.5px; text-align:center; margin-bottom:10px; color:var(--accent);">Secret: ${esc(d.secret)}</div>
        <div style="display:flex; gap:8px;">
          <input class="input mono" id="tfa-code" maxlength="6" placeholder="000000" style="text-align:center;">
          <button class="btn btn-primary" onclick="enable2fa('${esc(d.secret)}')">Aktivovat 2FA</button>
          ${(BOOT.user||{}).totp_enabled ? `<button class="btn btn-danger" onclick="disable2fa()">Vypnout</button>` : ''}
        </div>
      `);
    }
    async function enable2fa(secret) {
      const r = await fetch('/api/auth/2fa/enable', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ secret, code: document.getElementById('tfa-code').value }) });
      if (!r.ok) { toast('Neplatný 6místný kód.', true); return; }
      closeModal(); toast('2FA aktivováno!'); await reloadBoot();
    }
    async function disable2fa() { await fetch('/api/auth/2fa/disable', { method: 'POST' }); closeModal(); toast('2FA vypnuto.'); await reloadBoot(); }
    function openAddUserModal() { openModal(`<h3 style="margin:0 0 12px;">Nový uživatel v Supabase</h3><input class="input" id="nu-u" placeholder="Uživatelské jméno" style="margin-bottom:9px;"><input class="input" id="nu-n" placeholder="Celé jméno" style="margin-bottom:9px;"><input class="input" id="nu-e" placeholder="E-mail" style="margin-bottom:9px;"><input class="input" type="password" id="nu-p" placeholder="Heslo" style="margin-bottom:9px;"><select id="nu-r" style="margin-bottom:14px;"><option value="member">Member</option><option value="editor">Editor</option><option value="teacher">Učitel</option><option value="student">Student</option><option value="admin">Admin</option></select><button class="btn btn-primary" onclick="submitAddUser()">Uložit</button>`); }
    async function submitAddUser() { await fetch('/api/users/create', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ username: document.getElementById('nu-u').value, display_name: document.getElementById('nu-n').value, email: document.getElementById('nu-e').value, password: document.getElementById('nu-p').value, role: document.getElementById('nu-r').value }) }); closeModal(); toast('Uživatel uložen.'); await reloadBoot(); }
    async function changeUserRole(username, role) { await fetch('/api/users/role', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ username, role }) }); toast('Role změněna.'); await reloadBoot(); }
    async function setUserQuota(username) { const gb = Number(document.getElementById('uq-' + username).value || 0); await fetch('/api/users/quota', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ username, quota_gb: gb }) }); toast('Kvóta uložena.'); await reloadBoot(); }

    function renderAudit() {
      document.getElementById('dash-audit').innerHTML = (BOOT.audit_logs || []).slice(0, 15).map(l => `<div style="padding:7px 0; border-bottom:1px solid var(--border);"><span class="pill ${l.level==='WARN'?'pill-warn':(l.level==='ALERT'?'pill-err':'pill-ok')}">${esc(l.level||'INFO')}</span> <strong style="color:var(--text);">${esc(l.actor)}</strong>: ${esc(l.detail||l.action)}<div class="mono" style="font-size:10.5px; opacity:0.7;">${esc(l.at)}</div></div>`).join('') || 'Žádné záznamy.';
    }
    function renderAuditView(lvl) {
      const logs = (BOOT.audit_logs || []).filter(l => lvl === 'ALL' || (l.level || 'INFO') === lvl);
      document.getElementById('audit-full-wrap').innerHTML = `<table><thead><tr><th>Čas</th><th>Úroveň</th><th>Aktér</th><th>Akce</th><th>Detail</th></tr></thead><tbody>${logs.map(l => `<tr><td class="mono">${esc(l.at)}</td><td><span class="pill ${l.level==='WARN'?'pill-warn':(l.level==='ALERT'?'pill-err':'pill-ok')}">${esc(l.level||'INFO')}</span></td><td><strong>${esc(l.actor)}</strong></td><td class="mono">${esc(l.action)}</td><td>${esc(l.detail||'')}</td></tr>`).join('')}</tbody></table>`;
    }
    function renderMaintenance() {
      const trashed = (BOOT.files || []).filter(f => f.trashed);
      document.getElementById('maint-trash-info').textContent = `Položek v koši: ${trashed.length} (${fmtBytes(trashed.reduce((a,f)=>a+Number(f.size_bytes||0),0))})`;
      const seen = new Set(), dups = [];
      (BOOT.files || []).filter(f => !f.trashed && f.type === 'file').forEach(f => { const k = f.name+'|'+f.size_bytes; if (seen.has(k)) dups.push(f); else seen.add(k); });
      document.getElementById('maint-dups-wrap').innerHTML = dups.length ? `<table><thead><tr><th>Soubor</th><th>Velikost</th><th>Akce</th></tr></thead><tbody>${dups.map(d => `<tr><td><strong>${esc(d.name)}</strong></td><td class="mono">${fmtBytes(d.size_bytes)}</td><td><button class="btn btn-sm btn-danger" onclick="trashItem('${esc(d.id)}')">Do koše</button></td></tr>`).join('')}</tbody></table>` : '<div style="color:var(--muted);">Žádné duplicity.</div>';
    }
    async function verifyIntegrity() { const d = await (await fetch('/api/maintenance/verify-integrity', { method: 'POST' })).json(); toast(`Ověřeno ${d.checked}, poškozených: ${d.broken}`, d.broken > 0); }
    function renderChat() {
      const box = document.getElementById('chat-stream'), me = (BOOT.user || {}).username || '';
      box.innerHTML = (BOOT.chat_messages || []).map(m => `<div class="chat-msg ${m.sender===me?'mine':''}"><div style="font-size:11px; color:var(--muted);"><strong>${esc(m.sender)}</strong></div><div>${esc(m.text)}</div></div>`).join('') || '<div style="color:var(--muted); margin:auto;">Žádné zprávy.</div>';
      box.scrollTop = box.scrollHeight;
    }
    async function sendChat() { const i = document.getElementById('chat-in'), t = i.value.trim(); if (!t) return; i.value = ''; await fetch('/api/chat/send', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ text: t }) }); await reloadBoot(); }
    function cliKey(e) {
      const inp = document.getElementById('cli-in');
      if (e.key === 'Enter') { runCli(); return; }
      if (e.key === 'ArrowUp' && cliHistory.length) { e.preventDefault(); cliHistIdx = Math.min(cliHistory.length - 1, cliHistIdx + 1); inp.value = cliHistory[cliHistIdx]; }
      else if (e.key === 'ArrowDown') { e.preventDefault(); cliHistIdx = Math.max(-1, cliHistIdx - 1); inp.value = cliHistIdx >= 0 ? cliHistory[cliHistIdx] : ''; }
    }
    async function runCli() {
      const inp = document.getElementById('cli-in'), out = document.getElementById('cli-out'), cmd = inp.value.trim(); if (!cmd) return;
      cliHistory.unshift(cmd); cliHistIdx = -1; inp.value = '';
      if (cmd.toLowerCase() === 'clear') { out.textContent = ''; return; }
      out.textContent += `root@${BOOT.config.node_id}:~# ${cmd}\n`;
      const d = await (await fetch('/api/cli/exec', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ command: cmd, current_folder: curFolder }) })).json();
      out.textContent += (d.output || '') + '\n\n'; out.scrollTop = out.scrollHeight;
      if (d.mutated) await reloadBoot();
    }
    function renderPlans() {
      const cur = BOOT.config.plan;
      document.getElementById('plans-grid').innerHTML = Object.values(BOOT.plans || {}).map(p => `<div class="kpi-card" style="${p.id===cur?'border-color:var(--accent);':''}"><div style="display:flex; justify-content:space-between;"><strong>${esc(p.name)}</strong>${p.id===cur?'<span class="pill pill-ok">AKTIVNÍ</span>':`<span class="pill">${esc(p.price_label)}</span>`}</div><div style="font-size:13px; color:var(--accent); margin:8px 0;">${Math.round(p.quota_mb/1024)} GB • až ${p.max_users} účtů</div><div style="font-size:12px; color:var(--muted); margin-bottom:12px;">${esc((p.modules||[]).join(', '))}</div>${p.id!==cur?`<button class="btn btn-sm" onclick="reqUpgrade('${esc(p.id)}')">Požádat o tarif</button>`:''}</div>`).join('');
    }
    async function reqUpgrade(plan) { await fetch('/api/subscription/request-upgrade', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ requested_plan: plan }) }); toast('Požadavek odeslán.'); await reloadBoot(); }
    function renderFleet() {
      const g = document.getElementById('fleet-grid'); if (!g) return;
      g.innerHTML = Object.values(BOOT.fleet_nodes || {}).map(n => `<div class="kpi-card"><div style="display:flex; justify-content:space-between;"><div><strong>${esc(n.instance_name)}</strong><div class="mono" style="font-size:11px; color:var(--muted);">ID: ${esc(n.node_id)} • OTA: ${esc(n.ota_version||'31.0')}</div></div><span class="pill pill-ok">${esc(String(n.status||'online').toUpperCase())}</span></div><div style="margin-top:10px; font-size:12.5px;"><div>Tarif: <strong>${esc(String(n.plan||'free').toUpperCase())}</strong> • ${n.storage_used_mb||0} / ${n.quota_mb||2048} MB</div><div class="meter"><div class="meter-bar" style="width:${Math.min(100, Math.max(4, ((n.storage_used_mb||0)/(n.quota_mb||2048))*100))}%"></div></div></div><div style="display:flex; gap:6px; flex-wrap:wrap; margin-top:10px;"><select style="width:auto; padding:5px 9px; font-size:12px;" onchange="updateNode('${esc(n.node_id)}', this.value, false)">${Object.keys(BOOT.plans || {}).map(k => `<option value="${esc(k)}" ${k===n.plan?'selected':''}>${esc(k.toUpperCase())}</option>`).join('')}</select>${n.base_url?`<a class="btn btn-sm" href="${esc(n.base_url)}" target="_blank">Otevřít</a>`:''}${n.node_id!=='master'?`<button class="btn btn-sm btn-danger" onclick="updateNode('${esc(n.node_id)}','${esc(n.plan)}',true)">Reset /setup</button> <button class="btn btn-sm btn-danger" onclick="deleteNode('${esc(n.node_id)}')">Smazat</button>`:''}</div></div>`).join('');
      document.getElementById('fleet-orders').innerHTML = (BOOT.fleet_orders||[]).length ? BOOT.fleet_orders.map(o => `<div style="padding:7px 0; border-bottom:1px solid var(--border); display:flex; justify-content:space-between;"><span>Uzel <strong>${esc(o.node_id)}</strong> -> <strong>${esc(String(o.requested_plan||'pro').toUpperCase())}</strong></span><button class="btn btn-sm btn-primary" onclick="resolveOrder('${esc(o.id)}','${esc(o.node_id)}','${esc(o.requested_plan)}')">Schválit</button></div>`).join('') : 'Žádné požadavky.';
      document.getElementById('fleet-errors').innerHTML = (BOOT.fleet_errors||[]).length ? BOOT.fleet_errors.slice(0,8).map(e => `<div style="padding:6px 0; border-bottom:1px solid var(--border); font-size:12px;"><strong style="color:#fca5a5;">[${esc(e.node_id)}]</strong> ${esc(e.path)}: ${esc(e.message)}</div>`).join('') : 'Bez chyb.';
    }
    function openProvisionModal() {
      openModal(`<h3 style="margin:0 0 8px;">Průvodce nasazením nového serveru</h3><p style="font-size:12.5px; color:var(--muted);">Je-li nastaven RENDER_API_KEY, založí nový server přímo na Renderu automaticky (jinak vygeneruje ENV proměnné).</p><input class="input" id="pn-id" placeholder="NODE_ID (např. apeko)" style="margin-bottom:9px;"><input class="input" id="pn-name" placeholder="Název instance" style="margin-bottom:9px;"><input class="input" id="pn-url" placeholder="https://apeko.onrender.com (volitelné)" style="margin-bottom:9px;"><select id="pn-plan" style="margin-bottom:12px;"><option value="free">Starter Free</option><option value="pro">Pro</option><option value="business">Business</option><option value="nxt_school">NXT School</option><option value="enterprise">Enterprise</option></select><button class="btn btn-primary" onclick="submitProvision()">Založit server & Nasadit</button><pre id="pn-out" class="mono" style="display:none; margin-top:12px; padding:12px; border-radius:10px; background:var(--bg-app); border:1px solid var(--border); font-size:12px; overflow-x:auto;"></pre>`);
    }
    async function submitProvision() {
      const d = await (await fetch('/api/fleet/nodes/provision', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ node_id: document.getElementById('pn-id').value, instance_name: document.getElementById('pn-name').value, base_url: document.getElementById('pn-url').value, plan: document.getElementById('pn-plan').value }) })).json();
      const out = document.getElementById('pn-out'); out.style.display = 'block';
      out.textContent = (d.render_status ? `RENDER API: ${d.render_status}\n\n` : '') + d.env_block;
      toast('Uzel založen!'); await reloadBoot();
    }
    async function updateNode(node_id, plan, force_reset) { await fetch('/api/fleet/nodes/update', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ node_id, plan, force_reset }) }); toast('Uzel aktualizován.'); await reloadBoot(); }
    async function deleteNode(node_id) {
  await fetch('/api/fleet/nodes/delete', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ node_id }) });
  toast('Uzel odstraněn z Fleet Controlu.');
  await reloadBoot();
}
    async function resolveOrder(order_id, node_id, plan) { await fetch('/api/fleet/orders/resolve', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ order_id, node_id, plan }) }); toast('Schváleno.'); await reloadBoot(); }
    function openOtaModal() { openModal(`<h3 style="margin:0 0 8px;">Vydat OTA aktualizaci</h3><input class="input" id="ota-v" value="31.0.1-titan" style="margin-bottom:10px;"><textarea class="input" id="ota-c" rows="3" style="margin-bottom:14px;">Aktualizace VaultGrid OS.</textarea><button class="btn btn-primary" onclick="publishOta()">Publikovat</button>`); }
    async function publishOta() { await fetch('/api/ota/publish', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ version: document.getElementById('ota-v').value, changelog: document.getElementById('ota-c').value }) }); closeModal(); toast('OTA publikováno.'); await reloadBoot(); }
    async function syncOta() { const d = await (await fetch('/api/ota/sync', { method: 'POST' })).json(); toast('OTA verze: ' + d.ota_version); await reloadBoot(); }

    async function saveProfile() {
      await fetch('/api/account/update', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ display_name: document.getElementById('set-name').value, instance_name: document.getElementById('set-inst').value, brand_logo_url: document.getElementById('set-logo').value, accent_color: document.getElementById('set-accent').value, language: document.getElementById('set-lang').value, theme: document.getElementById('set-theme').value, pin: document.getElementById('set-pin').value }) });
      toast('Nastavení & White-Label uloženo.'); await reloadBoot();
    }
    function openResetConfirmModal() { openModal(`<h3 style="margin:0 0 8px; color:#fca5a5;">Spustit průvodce (/setup)?</h3><p style="font-size:13px; color:var(--muted); margin-bottom:16px;">Instance přejde do režimu prvního nastavení.</p><div style="display:flex; gap:10px; justify-content:flex-end;"><button class="btn" onclick="closeModal()">Zrušit</button><button class="btn btn-danger" onclick="resetWizard()">Potvrdit</button></div>`); }
    async function resetWizard() { if ((await fetch('/api/account/factory-reset', { method: 'POST' })).ok) window.location.href = '/setup'; }

    function openSpotlight() {
      openModal(`<h3 style="margin:0 0 12px;">Spotlight Command Palette (Ctrl + K)</h3><div style="display:grid; gap:8px;">
        <button class="btn" onclick="closeModal(); goView('dashboard');">Dashboard (Přehled systému)</button>
        <button class="btn" onclick="closeModal(); goView('vaultai');">VaultAI Asistent (Vyhledávání v PDF & dokumentech)</button>
        <button class="btn" onclick="closeModal(); goView('files');">Správce souborů (VFS & 50GB Chunked)</button>
        <button class="btn" onclick="closeModal(); goView('vaultdocs');">VaultDocs (Týmové dokumenty)</button>
        <button class="btn" onclick="closeModal(); goView('warpdrop');">WarpDrop P2P (AirDrop)</button>
        <button class="btn" onclick="closeModal(); goView('studio');">Code Studio & VaultSites</button>
        <button class="btn" onclick="closeModal(); goView('terminal');">Root Konzole</button>
      </div>`);
    }
    document.addEventListener('keydown', e => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); openSpotlight(); } });
    function openModal(h) { document.getElementById('modal-body').innerHTML = h; document.getElementById('modal-bg').classList.add('open'); }
    function closeModal() { document.getElementById('modal-bg').classList.remove('open'); }
    async function reloadBoot() { const r = await fetch('/api/bootstrap'); if (r.ok) { BOOT = await r.json(); renderAll(); } }
    async function logout() { await fetch('/api/auth/logout', { method: 'POST' }); window.location.href = '/'; }

    document.addEventListener('DOMContentLoaded', () => {
      renderAll();
      const wpPin = new URLSearchParams(window.location.search).get('warpdrop_pin');
      if (wpPin) { goView('warpdrop'); document.getElementById('p2p-rx-pin').value = wpPin; }
    });
  </script>
</body>
</html>
"""


# ==============================================================================
# 12. HTTP ROUTES, PWA, 2FA, VAULTAI, RANGE STREAMING & REST API
# ==============================================================================
def _render_css() -> str:
    accent = html.escape(STATE["config"].get("accent_color") or "#38bdf8")
    return UNIFIED_CSS.replace("__ACCENT_COLOR__", accent)


def _ai_provider_label() -> str:
    if GEMINI_API_KEY:
        return "Gemini 2.0 Flash"
    if GROQ_API_KEY:
        return "Groq Llama 3.3"
    if OPENAI_API_KEY:
        return "OpenAI GPT-4o-mini"
    return "Local TF-IDF Index"


def build_bootstrap(user: Dict[str, Any]) -> Dict[str, Any]:
    sync_with_fleet_master()
    all_users = sb_list_users()
    safe_users = [{k: v for k, v in u.items() if k != "password_hash" and k != "totp_secret"} for u in all_users]
    visible_files = [f for f in STATE.get("files", []) if can_access_item(user, f)]
    safe_tokens = [
        {"id": t["id"], "label": t["label"], "masked": t["token"][:10] + "..." + t["token"][-4:], "created_at": t["created_at"]}
        for t in STATE.get("api_tokens", [])
        if t.get("owner") == user["username"] or user.get("role") in ("admin", "superadmin")
    ]
    return {
        "config": STATE["config"],
        "user": {k: v for k, v in user.items() if k not in ("password_hash", "totp_secret")},
        "supabase_connected": bool(supabase),
        "hf_connected": bool(hf_api),
        "hf_repo": HF_STORAGE_POOL[0],
        "cold_hydration": COLD_HYDRATION_STATUS,
        "ai_provider": _ai_provider_label(),
        "ai_indexed_count": len(STATE.get("ai_index", {})),
        "storage_used_bytes": get_storage_used_bytes(),
        "plans": PLANS,
        "i18n": I18N,
        "files": visible_files,
        "docs_notes": STATE.get("docs_notes", []),
        "school_assignments": STATE.get("school_assignments", []),
        "storage_pools": STATE.get("storage_pools", []),
        "raid1_folders": STATE.get("raid1_folders", []),
        "vault_drops": STATE.get("vault_drops", []),
        "backup_profiles": STATE.get("backup_profiles", []),
        "backup_snapshots": STATE.get("backup_snapshots", []),
        "vault_rules": STATE.get("vault_rules", []),
        "api_tokens": safe_tokens,
        "leecher_logs": STATE.get("leecher_logs", [])[:30],
        "watch_progress": STATE.get("watch_progress", {}),
        "chat_messages": STATE.get("chat_messages", [])[-60:],
        "users": safe_users,
        "user_quotas_mb": STATE.get("user_quotas_mb", {}),
        "audit_logs": STATE.get("audit_logs", [])[:80],
        "fleet_nodes": STATE.get("fleet_nodes", {}) if (IS_MASTER_NODE or user.get("role") == "superadmin") else {},
        "fleet_orders": STATE.get("fleet_orders", []) if (IS_MASTER_NODE or user.get("role") == "superadmin") else [],
        "fleet_errors": STATE.get("fleet_errors", []) if (IS_MASTER_NODE or user.get("role") == "superadmin") else [],
    }


@app.get("/manifest.json")
def pwa_manifest():
    name = STATE["config"].get("instance_name", DEFAULT_INSTANCE_NAME)
    return JSONResponse({
        "name": f"{name} — VaultGrid OS",
        "short_name": name[:16],
        "start_url": "/",
        "display": "standalone",
        "background_color": "#070b12",
        "theme_color": STATE["config"].get("accent_color") or "#38bdf8",
        "icons": [],
    })


@app.get("/sw.js")
def pwa_sw():
    js = "self.addEventListener('install', () => self.skipWaiting()); self.addEventListener('fetch', () => {});"
    return Response(content=js, media_type="application/javascript")


@app.get("/health")
def health():
    cached = 0
    try:
        cached = len(os.listdir(LOCAL_BLOB_DIR))
    except Exception:
        pass
    return {
        "status": "ok", "node_id": NODE_ID, "version": APP_VERSION,
        "uptime_sec": round(time.time() - BOOT_TS, 1),
        "supabase": bool(supabase), "huggingface": bool(hf_api),
        "cold_hydration": COLD_HYDRATION_STATUS, "blobs_cached": cached,
        "render_auto_provision": bool(RENDER_API_KEY and RENDER_REPO_URL),
    }


@app.get("/", response_class=HTMLResponse)
def index_route(request: Request):
    if not IS_MASTER_NODE and not STATE["config"].get("setup_completed", False):
        return RedirectResponse(url="/setup", status_code=302)

    user = current_user(request)
    if not user:
        logo_url = STATE["config"].get("brand_logo_url", "")
        logo_html = f'<img src="{html.escape(logo_url)}" style="width:36px;height:36px;border-radius:9px;object-fit:cover;">' if logo_url else ""
        page = (
            LOGIN_HTML
            .replace("__CSS__", _render_css())
            .replace("__THEME__", html.escape(STATE["config"].get("theme", "dark")))
            .replace("__BRAND_MAIN__", html.escape(STATE["config"].get("instance_name", DEFAULT_INSTANCE_NAME)))
            .replace("__BRAND_SUB__", html.escape(STATE["config"].get("edition_tag", DEFAULT_EDITION_TAG)))
            .replace("__BRAND_LOGO__", logo_html)
            .replace("__NODE_ID__", html.escape(NODE_ID))
        )
        return HTMLResponse(page)

    boot = build_bootstrap(user)
    origin = str(request.base_url).rstrip("/")
    page = (
        WORKSTATION_HTML
        .replace("__CSS__", _render_css())
        .replace("__THEME__", html.escape(user.get("theme") or STATE["config"].get("theme", "dark")))
        .replace("__BRAND_MAIN__", html.escape(STATE["config"].get("instance_name", DEFAULT_INSTANCE_NAME)))
        .replace("__BRAND_SUB__", html.escape(STATE["config"].get("edition_tag", DEFAULT_EDITION_TAG)))
        .replace("__NODE_ID__", html.escape(NODE_ID))
        .replace("__ORIGIN__", html.escape(origin))
        .replace("__BOOTSTRAP_JSON__", safe_json_for_html(boot))
    )
    return HTMLResponse(page)


@app.get("/setup", response_class=HTMLResponse)
def setup_route():
    page = (
        SETUP_WIZARD_HTML
        .replace("__CSS__", _render_css())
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
    STATE["config"]["brand_logo_url"] = (body.get("brand_logo_url") or "").strip()
    STATE["config"]["accent_color"] = (body.get("accent_color") or "#38bdf8").strip()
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
    add_audit(adm_user, "OOBE_COMPLETE", "INFO", "Dokončen White-Label průvodce nastavením")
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
    totp_code = (body.get("totp_code") or "").strip()
    matched = sb_authenticate(uname, pw)
    if not matched:
        add_audit(uname or "unknown", "LOGIN_FAILED", "WARN", "Neplatné přihlašovací údaje")
        raise HTTPException(status_code=401, detail="Neplatné přihlašovací údaje")

    if matched.get("totp_enabled") and matched.get("totp_secret"):
        if not totp_code:
            return JSONResponse({"ok": False, "requires_2fa": True}, status_code=401)
        if not totp_verify(matched["totp_secret"], totp_code):
            add_audit(matched["username"], "2FA_FAILED", "WARN", "Chybný 2FA TOTP kód")
            return JSONResponse({"ok": False, "requires_2fa": True, "detail": "Neplatný 2FA kód"}, status_code=401)

    add_audit(matched["username"], "LOGIN_OK", "INFO", f"Přihlášení ({matched.get('source', 'supabase')})")
    resp = JSONResponse({"ok": True})
    resp.set_cookie("vg_session", sign_session(matched["username"], matched["role"]), httponly=True, samesite="lax", max_age=86400 * 7)
    return resp


@app.post("/api/auth/logout")
def auth_logout_api():
    resp = JSONResponse({"ok": True})
    resp.delete_cookie("vg_session")
    return resp


@app.post("/api/auth/2fa/setup")
def tfa_setup_route(request: Request):
    u = require_user(request)
    sec = totp_generate_secret()
    uri = totp_uri(u["username"], sec, STATE["config"].get("instance_name", DEFAULT_INSTANCE_NAME))
    return {"ok": True, "secret": sec, "uri": uri}


@app.post("/api/auth/2fa/enable")
async def tfa_enable_route(request: Request):
    u = require_user(request)
    body = await request.json()
    sec, code = str(body.get("secret") or "").strip(), str(body.get("code") or "").strip()
    if not totp_verify(sec, code):
        raise HTTPException(status_code=400, detail="Chybný 6místný kód")
    if supabase:
        try:
            supabase.table("users").update({"totp_secret": sec, "totp_enabled": True}).eq("username", u["username"]).execute()
        except Exception:
            pass
    lu = next((x for x in STATE.get("local_users", []) if x["username"].lower() == u["username"].lower()), None)
    if lu:
        lu["totp_secret"] = sec
        lu["totp_enabled"] = True
    else:
        STATE.setdefault("local_users", []).append({**u, "totp_secret": sec, "totp_enabled": True})
    add_audit(u["username"], "2FA_ENABLED", "INFO", "Aktivováno 2FA TOTP")
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/auth/2fa/disable")
def tfa_disable_route(request: Request):
    u = require_user(request)
    if supabase:
        try:
            supabase.table("users").update({"totp_secret": "", "totp_enabled": False}).eq("username", u["username"]).execute()
        except Exception:
            pass
    for lu in STATE.get("local_users", []):
        if lu["username"].lower() == u["username"].lower():
            lu["totp_secret"] = ""
            lu["totp_enabled"] = False
    add_audit(u["username"], "2FA_DISABLED", "WARN", "2FA TOTP vypnuto")
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.get("/api/bootstrap")
def bootstrap_route(request: Request):
    return build_bootstrap(require_user(request))


# --- VAULTAI, VAULTDOCS & NXT SCHOOL ---
@app.post("/api/ai/query")
async def ai_query_route(request: Request):
    require_user(request)
    body = await request.json()
    return ai_query_assistant(str(body.get("prompt") or ""))


@app.post("/api/ai/reindex")
def ai_reindex_route(request: Request):
    require_user(request)
    cnt = 0
    for f in STATE.get("files", []):
        if f.get("type") == "file" and not f.get("trashed"):
            if "inline_content" in f:
                index_item_for_ai(f)
                cnt += 1
            elif f.get("local_path") and os.path.exists(f["local_path"]) and os.path.getsize(f["local_path"]) < 5 * 1024 * 1024:
                try:
                    with open(f["local_path"], "rb") as fp:
                        index_item_for_ai(f, fp.read())
                    cnt += 1
                except Exception:
                    pass
    save_state(STATE, sync_hf=True)
    return {"ok": True, "indexed": cnt}


@app.post("/api/ai/generate-web")
async def ai_generate_web_route(request: Request):
    require_user(request)
    body = await request.json()
    desc = str(body.get("prompt") or "Moderní firemní prezentace").strip()
    if GEMINI_API_KEY or GROQ_API_KEY or OPENAI_API_KEY:
        res = ai_query_assistant(f"Vygeneruj kompletní čistý a responzivní HTML5 soubor (včetně <style> uvnitř, bez markdownu) pro tento web: {desc}")
        raw = res["answer"].strip()
        raw = re.sub(r"^```html?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)
        if "<html" in raw.lower() or "<body" in raw.lower():
            return {"ok": True, "html": raw}
    # Čistá vestavěná šablona bez AI klíče
    html_tpl = f"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(desc[:50])}</title>
  <style>
    body {{ margin:0; font-family:system-ui,sans-serif; background:#070b12; color:#f8fafc; }}
    .hero {{ max-width:900px; margin:70px auto; padding:40px; border-radius:20px; background:#111928; border:1px solid rgba(56,189,248,0.3); text-align:center; }}
    .btn {{ display:inline-block; margin-top:18px; padding:12px 24px; border-radius:10px; background:#38bdf8; color:#070b12; font-weight:700; text-decoration:none; }}
  </style>
</head>
<body>
  <div class="hero">
    <h1>{html.escape(desc)}</h1>
    <p>Vygenerováno pomocí VaultSites Studio ({html.escape(NODE_ID.upper())}).</p>
    <a href="#kontakt" class="btn">Kontaktujte nás</a>
  </div>
</body>
</html>"""
    return {"ok": True, "html": html_tpl}


@app.post("/api/docs/save")
async def docs_save_route(request: Request):
    u = require_user(request)
    body = await request.json()
    did = body.get("id")
    docs = STATE.setdefault("docs_notes", [])
    existing = next((d for d in docs if d["id"] == did), None) if did else None
    if existing:
        existing["title"] = (body.get("title") or "Bez názvu").strip()
        existing["content"] = body.get("content", "")
        existing["updated_at"] = now_iso()
    else:
        did = f"doc_{uuid.uuid4().hex[:6]}"
        docs.insert(0, {"id": did, "title": (body.get("title") or "Nový dokument").strip(), "content": body.get("content", ""), "author": u["username"], "updated_at": now_iso()})
    save_state(STATE, sync_hf=True)
    return {"ok": True, "id": did}


@app.post("/api/docs/delete")
async def docs_del_route(request: Request):
    require_user(request)
    body = await request.json()
    STATE["docs_notes"] = [d for d in STATE.get("docs_notes", []) if d["id"] != body.get("id")]
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/school/create")
async def school_create_route(request: Request):
    u = require_user(request)
    if u.get("role") not in ("superadmin", "admin", "teacher"):
        raise HTTPException(status_code=403, detail="Pouze učitel nebo správce")
    body = await request.json()
    STATE.setdefault("school_assignments", []).insert(0, {
        "id": f"sch_{uuid.uuid4().hex[:6]}",
        "title": (body.get("title") or "Školní úkol").strip(),
        "classroom": (body.get("classroom") or "Třída").strip(),
        "deadline": (body.get("deadline") or "").strip(),
        "description": (body.get("description") or "").strip(),
        "teacher": u["username"], "submissions": [], "created_at": now_iso(),
    })
    add_audit(u["username"], "SCHOOL_TASK", "INFO", f"Zadán úkol '{body.get('title')}'")
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/school/submit")
async def school_submit_route(request: Request, assignment_id: str = Form(...), file: UploadFile = File(...)):
    u = require_user(request)
    asg = next((a for a in STATE.get("school_assignments", []) if a["id"] == assignment_id), None)
    if not asg:
        raise HTTPException(status_code=404)
    raw = await file.read()
    sname = os.path.basename(file.filename or "ukol.bin")
    dest_pid = _ensure_folder_path(f"/NXT_School/{asg['classroom']}/{asg['title']}")
    fid = f"file_{uuid.uuid4().hex[:8]}"
    lp = os.path.join(LOCAL_BLOB_DIR, f"{fid}_{u['username']}_{sname}")
    with open(lp, "wb") as fp:
        fp.write(raw)
    hf_info = _upload_blob_with_raid1(lp, fid, f"{u['username']}_{sname}", raid1=True)
    STATE["files"].append({
        "id": fid, "name": f"{u['username']}_{sname}", "type": "file", "mime": file.content_type or "application/octet-stream",
        "parent_id": dest_pid, "slug": sname.lower().rsplit(".", 1)[0], "locked": False, "encrypted": False, "trashed": False,
        "acl": "private", "allowed_users": [asg.get("teacher", "admin"), u["username"]], "tags": ["nxt_school"],
        "share_token": uuid.uuid4().hex[:10], "size_bytes": len(raw),
        "hf_repo": hf_info["hf_repo"], "hf_path": hf_info["hf_path"], "local_path": lp, "versions": [],
        "created_at": now_iso(), "updated_at": now_iso(),
    })
    asg.setdefault("submissions", []).append({"student": u["username"], "filename": sname, "file_id": fid, "at": now_iso()})
    save_state(STATE, sync_hf=True)
    return {"ok": True}


# --- HTTP 206 RANGE STREAMING + VFS ENDPOINTY ---
def _stream_range_bytes(data: bytes, media_type: str, range_header: Optional[str]) -> Response:
    total = len(data)
    if range_header and range_header.startswith("bytes="):
        try:
            spec = range_header.replace("bytes=", "", 1).split(",")[0].strip()
            s_str, e_str = spec.split("-", 1)
            start = int(s_str) if s_str else 0
            end = int(e_str) if e_str else total - 1
            start = max(0, min(start, total - 1))
            end = max(start, min(end, total - 1))
            chunk = data[start:end + 1]
            return Response(
                content=chunk, status_code=206, media_type=media_type,
                headers={"Content-Range": f"bytes {start}-{end}/{total}", "Accept-Ranges": "bytes", "Content-Length": str(len(chunk))},
            )
        except Exception:
            pass
    return Response(content=data, status_code=200, media_type=media_type, headers={"Accept-Ranges": "bytes", "Content-Length": str(total)})


def _stream_file_item(item: Dict[str, Any], range_header: Optional[str] = None):
    mime = item.get("mime", "application/octet-stream")
    if "inline_content" in item and item["inline_content"] is not None:
        return _stream_range_bytes(item["inline_content"].encode("utf-8"), mime, range_header)

    if item.get("is_chunked"):
        parts = item.get("chunk_parts") or []
        m_parts = item.get("mirror_parts") or []
        uid = item.get("upload_id")

        def gen_chunks():
            for idx, hp in enumerate(parts):
                local_p = os.path.join(LOCAL_BLOB_DIR, f"chunk_{uid}_{idx:05d}.vgpart")
                if os.path.exists(local_p):
                    with open(local_p, "rb") as fp:
                        yield fp.read()
                    continue
                try:
                    dl = hf_hub_download(repo_id=item["hf_repo"], filename=hp, repo_type=HF_REPO_TYPE, token=HF_TOKEN)
                    with open(dl, "rb") as fp:
                        yield fp.read()
                except Exception:
                    if idx < len(m_parts) and m_parts[idx] and item.get("mirror_repo"):
                        dl = hf_hub_download(repo_id=item["mirror_repo"], filename=m_parts[idx], repo_type=HF_REPO_TYPE, token=HF_TOKEN)
                        with open(dl, "rb") as fp:
                            yield fp.read()

        return StreamingResponse(gen_chunks(), media_type=mime, headers={"Accept-Ranges": "bytes"})

    lp = item.get("local_path")
    if lp and os.path.exists(lp):
        with open(lp, "rb") as fp:
            return _stream_range_bytes(fp.read(), mime, range_header)

    if hf_hub_download and item.get("hf_path") and item.get("hf_repo"):
        for repo_try, path_try in ((item["hf_repo"], item["hf_path"]), (item.get("mirror_repo"), item.get("mirror_path"))):
            if not (repo_try and path_try):
                continue
            try:
                dl = hf_hub_download(repo_id=repo_try, filename=path_try, repo_type=HF_REPO_TYPE, token=HF_TOKEN)
                safe_name = os.path.basename(item.get("name") or "file.bin")
                cache_lp = lp or os.path.join(LOCAL_BLOB_DIR, f"{item['id']}_{safe_name}")
                try:
                    shutil.copy2(dl, cache_lp)
                    item["local_path"] = cache_lp
                except Exception:
                    pass
                with open(dl, "rb") as fp:
                    return _stream_range_bytes(fp.read(), mime, range_header)
            except Exception:
                continue
    raise HTTPException(status_code=404, detail="Obsah nenalezen")


def _read_item_bytes(item: Dict[str, Any]) -> bytes:
    if "inline_content" in item and item["inline_content"] is not None:
        return item["inline_content"].encode("utf-8")
    lp = item.get("local_path")
    if lp and os.path.exists(lp):
        with open(lp, "rb") as fp:
            return fp.read()
    if hf_hub_download and item.get("hf_path") and item.get("hf_repo"):
        dl = hf_hub_download(repo_id=item["hf_repo"], filename=item["hf_path"], repo_type=HF_REPO_TYPE, token=HF_TOKEN)
        with open(dl, "rb") as fp:
            return fp.read()
    raise HTTPException(status_code=404, detail="Soubor nenalezen")


@app.get("/api/files/raw/{file_id}")
@app.get("/api/files/download/{file_id}")
def raw_file_route(file_id: str, request: Request):
    item = next((f for f in STATE["files"] if f["id"] == file_id and f["type"] == "file"), None)
    if not item:
        raise HTTPException(status_code=404, detail="Soubor nenalezen")
    return _stream_file_item(item, range_header=request.headers.get("Range"))
@app.post("/api/files/folder")
async def vfs_mkdir(request: Request):
    u = require_user(request)
    body = await request.json()
    name = (body.get("name") or "Nová složka").strip()
    locked = bool(body.get("locked", False))
    STATE["files"].append({
        "id": f"fld_{uuid.uuid4().hex[:8]}", "name": name, "type": "folder",
        "parent_id": body.get("parent_id"), "locked": locked, "encrypted": locked,
        "trashed": False, "acl": "private" if locked else "team", "allowed_users": [],
        "tags": [], "share_token": "", "size_bytes": 0, "versions": [],
        "created_at": now_iso(), "updated_at": now_iso(),
    })
    add_audit(u["username"], "MKDIR", "INFO", f"Vytvořena složka '{name}'")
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
    item = {
        "id": fid, "name": name, "type": "file",
        "mime": mimetypes.guess_type(name)[0] or "text/plain",
        "parent_id": body.get("parent_id"), "slug": slug, "locked": False,
        "encrypted": False, "trashed": False, "acl": "public" if name.endswith(".html") else "private",
        "allowed_users": [], "tags": [], "share_token": uuid.uuid4().hex[:10],
        "size_bytes": len(content.encode("utf-8")), "hf_repo": HF_STORAGE_POOL[0], "hf_path": "",
        "views": 0, "versions": [], "inline_content": content, "created_at": now_iso(), "updated_at": now_iso(),
    }
    STATE["files"].append(item)
    index_item_for_ai(item)
    add_audit(u["username"], "CREATE_FILE", "INFO", f"Vytvořen soubor '{name}'")
    save_state(STATE, sync_hf=True)
    return {"ok": True, "id": fid}


@app.post("/api/files/upload")
async def vfs_upload(
    request: Request,
    file: UploadFile = File(...),
    parent_id: Optional[str] = Form(None),
    encrypt_pass: Optional[str] = Form(None),
):
    u = require_user(request)
    raw = await file.read()
    safe_name = os.path.basename(file.filename or "file.bin")

    if encrypt_pass and encrypt_pass.strip():
        stored_bytes = vaultcrypt_encrypt(raw, encrypt_pass.strip())
        safe_name = safe_name + ".vgenc"
        is_vc = True
    else:
        stored_bytes = raw
        is_vc = False

    quota_bytes = int(STATE["config"].get("quota_mb", 2048)) * 1024 * 1024
    if get_storage_used_bytes() + len(stored_bytes) > quota_bytes:
        raise HTTPException(status_code=403, detail="Překročena kvóta tarifu")

    dest_pid, auto_tags = apply_vault_rules(safe_name, parent_id)
    fid = f"file_{uuid.uuid4().hex[:8]}"
    local_path = os.path.join(LOCAL_BLOB_DIR, f"{fid}_{safe_name}")
    with open(local_path, "wb") as f:
        f.write(stored_bytes)

    hf_info = _upload_blob_with_raid1(local_path, fid, safe_name, raid1=is_folder_raid1(dest_pid))
    slug = "".join(c if c.isalnum() or c == "-" else "-" for c in safe_name.lower().rsplit(".", 1)[0]).strip("-")
    item = {
        "id": fid, "name": safe_name, "type": "file",
        "mime": file.content_type or mimetypes.guess_type(safe_name)[0] or "application/octet-stream",
        "parent_id": dest_pid, "slug": slug, "locked": False, "encrypted": is_vc,
        "trashed": False, "acl": "private", "allowed_users": [], "tags": auto_tags,
        "share_token": uuid.uuid4().hex[:10], "size_bytes": len(stored_bytes),
        "hf_repo": hf_info["hf_repo"], "hf_path": hf_info["hf_path"],
        "mirror_repo": hf_info["mirror_repo"], "mirror_path": hf_info["mirror_path"],
        "local_path": local_path, "versions": [], "created_at": now_iso(), "updated_at": now_iso(),
    }
    STATE["files"].append(item)
    if not is_vc:
        index_item_for_ai(item, raw)
    add_audit(u["username"], "UPLOAD", "INFO", f"Nahrán '{safe_name}' ({len(stored_bytes)} B)")
    save_state(STATE, sync_hf=True)
    return {"ok": True, "id": fid}


@app.post("/api/upload/chunk-init")
async def chunk_init_route(request: Request):
    require_user(request)
    body = await request.json()
    filename = os.path.basename(body.get("filename") or "bigfile.bin")
    total_size = int(body.get("total_size") or 0)
    quota_bytes = int(STATE["config"].get("quota_mb", 2048)) * 1024 * 1024
    if get_storage_used_bytes() + total_size > quota_bytes:
        raise HTTPException(status_code=413, detail="Překročena disková kvóta")

    dest_pid, auto_tags = apply_vault_rules(filename, body.get("parent_id"))
    repo_id = get_active_write_repo()
    mirror_repo_id = get_mirror_repo(repo_id) if is_folder_raid1(dest_pid) else ""
    return {
        "ok": True, "upload_id": secrets.token_hex(12), "repo_id": repo_id,
        "mirror_repo_id": mirror_repo_id, "dest_parent_id": dest_pid, "auto_tags": auto_tags,
    }


@app.post("/api/upload/chunk-part")
async def chunk_part_route(
    request: Request, upload_id: str = Form(...), chunk_index: int = Form(...),
    repo_id: str = Form(...), mirror_repo_id: str = Form(""), chunk: UploadFile = File(...),
):
    require_user(request)
    part_bytes = await chunk.read()
    hf_path = f"tenants/{NODE_ID}/chunks/{upload_id}/part_{chunk_index:05d}.vgpart"
    local_part = os.path.join(LOCAL_BLOB_DIR, f"chunk_{upload_id}_{chunk_index:05d}.vgpart")
    with open(local_part, "wb") as fp:
        fp.write(part_bytes)
    if hf_api and repo_id:
        hf_api.upload_file(path_or_fileobj=local_part, path_in_repo=hf_path, repo_id=repo_id, repo_type=HF_REPO_TYPE)
    mirror_path = ""
    if hf_api and mirror_repo_id:
        try:
            hf_api.upload_file(path_or_fileobj=local_part, path_in_repo=hf_path, repo_id=mirror_repo_id, repo_type=HF_REPO_TYPE)
            mirror_path = hf_path
        except Exception:
            pass
    return {"ok": True, "hf_path": hf_path, "mirror_path": mirror_path}


@app.post("/api/upload/chunk-finalize")
async def chunk_finalize_route(request: Request):
    u = require_user(request)
    body = await request.json()
    fid = f"file_{uuid.uuid4().hex[:8]}"
    fname = os.path.basename(body.get("filename") or "bigfile.bin")
    total_size = int(body.get("total_size") or 0)
    parts = body.get("parts") or []
    mirror_parts = body.get("mirror_parts") or []
    STATE["files"].append({
        "id": fid, "name": fname, "type": "file",
        "mime": mimetypes.guess_type(fname)[0] or "application/octet-stream",
        "parent_id": body.get("parent_id"), "slug": fname.lower().rsplit(".", 1)[0],
        "locked": False, "encrypted": False, "trashed": False, "acl": "private",
        "allowed_users": [], "tags": body.get("auto_tags") or [],
        "share_token": uuid.uuid4().hex[:10], "size_bytes": total_size,
        "is_chunked": True, "upload_id": body.get("upload_id"),
        "hf_repo": body.get("repo_id") or get_active_write_repo(), "hf_path": "", "chunk_parts": parts,
        "mirror_repo": body.get("mirror_repo_id") or "", "mirror_path": "chunked" if any(mirror_parts) else "",
        "mirror_parts": mirror_parts, "versions": [], "created_at": now_iso(), "updated_at": now_iso(),
    })
    add_audit(u["username"], "CHUNKED_UPLOAD", "INFO", f"Dokončen chunked upload '{fname}' ({total_size} B)")
    save_state(STATE, sync_hf=True)
    return {"ok": True, "id": fid}


@app.post("/api/files/decrypt")
async def decrypt_file_route(request: Request):
    require_user(request)
    body = await request.json()
    item = next((f for f in STATE["files"] if f["id"] == body.get("id") and f["type"] == "file"), None)
    if not item:
        raise HTTPException(status_code=404)
    try:
        plain = vaultcrypt_decrypt(_read_item_bytes(item), str(body.get("password") or ""))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    orig_name = item["name"][:-6] if item["name"].endswith(".vgenc") else item["name"]
    return Response(content=plain, media_type="application/octet-stream", headers={"Content-Disposition": f'attachment; filename="{orig_name}"'})


@app.post("/api/files/zip")
async def zip_files_route(request: Request):
    require_user(request)
    body = await request.json()
    ids, fid = set(body.get("ids") or []), body.get("folder_id")
    targets = [f for f in STATE["files"] if f["id"] in ids and f["type"] == "file" and not f.get("trashed")] if ids else [f for f in STATE["files"] if f["type"] == "file" and not f.get("trashed") and (fid is None or f.get("parent_id") == fid)]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for t in targets:
            try:
                zf.writestr(t["name"], _read_item_bytes(t))
            except Exception:
                pass
    buf.seek(0)
    return StreamingResponse(buf, media_type="application/zip", headers={"Content-Disposition": 'attachment; filename="vaultgrid_export.zip"'})


@app.post("/api/files/transfer")
async def transfer_file_route(request: Request):
    u = require_user(request)
    body = await request.json()
    item = next((f for f in STATE["files"] if f["id"] == body.get("id")), None)
    if not item:
        raise HTTPException(status_code=404)
    if body.get("op") == "move":
        item["parent_id"] = body.get("target_id")
        item["updated_at"] = now_iso()
    else:
        copy_item = dict(item)
        copy_item["id"] = f"file_{uuid.uuid4().hex[:8]}"
        copy_item["parent_id"] = body.get("target_id")
        copy_item["share_token"] = uuid.uuid4().hex[:10]
        copy_item["created_at"] = now_iso()
        copy_item["updated_at"] = now_iso()
        STATE["files"].append(copy_item)
    add_audit(u["username"], "TRANSFER", "INFO", f"{body.get('op')} '{item['name']}'")
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/files/tag")
async def tag_file_route(request: Request):
    require_user(request)
    body = await request.json()
    item = next((f for f in STATE["files"] if f["id"] == body.get("id")), None)
    if not item:
        raise HTTPException(status_code=404)
    t = re.sub(r"[^a-zA-Z0-9áčďéěíňóřšťúůýžÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ_-]", "", str(body.get("tag") or "").strip().lstrip("#")).lower()
    if t:
        item.setdefault("tags", [])
        if t not in item["tags"]:
            item["tags"].append(t)
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/files/update")
async def vfs_update_file(request: Request):
    u = require_user(request)
    body = await request.json()
    item = next((f for f in STATE["files"] if f["id"] == body.get("id")), None)
    if not item:
        raise HTTPException(status_code=404)
    if "inline_content" in item:
        item.setdefault("versions", []).insert(0, {"saved_at": now_iso(), "content": item["inline_content"]})
        item["versions"] = item["versions"][:25]
    new_content = body.get("content", "")
    item["inline_content"] = new_content
    item["size_bytes"] = len(new_content.encode("utf-8"))
    item["updated_at"] = now_iso()
    index_item_for_ai(item)
    add_audit(u["username"], "EDIT_SAVE", "INFO", f"Uložen '{item['name']}'")
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/files/rename")
async def vfs_rename(request: Request):
    require_user(request)
    body = await request.json()
    item = next((f for f in STATE["files"] if f["id"] == body.get("id")), None)
    if not item:
        raise HTTPException(status_code=404)
    new_name = (body.get("name") or item["name"]).strip()
    item["name"] = new_name
    if item["type"] == "file":
        item["slug"] = "".join(c if c.isalnum() or c == "-" else "-" for c in new_name.lower().rsplit(".", 1)[0]).strip("-")
    item["updated_at"] = now_iso()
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
    add_audit(u["username"], "ACL", "INFO", f"ACL '{item['name']}' -> {item['acl']}")
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/files/batch")
async def vfs_batch(request: Request):
    u = require_user(request)
    body = await request.json()
    ids, act = set(body.get("ids") or []), body.get("action")
    tag = re.sub(r"[^a-zA-Z0-9áčďéěíňóřšťúůýžÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ_-]", "", str(body.get("tag") or "").strip().lstrip("#")).lower()
    for it in STATE["files"]:
        if it["id"] in ids:
            if act == "acl":
                it["acl"] = body.get("acl", "private")
            elif act == "trash":
                it["trashed"] = True
            elif act == "move":
                it["parent_id"] = body.get("target_id")
            elif act == "tag" and tag:
                it.setdefault("tags", [])
                if tag not in it["tags"]:
                    it["tags"].append(tag)
            it["updated_at"] = now_iso()
    add_audit(u["username"], "BATCH", "INFO", f"Hromadně ({act}) na {len(ids)} položkách")
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/files/trash")
async def vfs_trash(request: Request):
    require_user(request)
    body = await request.json()
    tid, flag = body.get("id"), bool(body.get("trashed", True))
    for f in STATE["files"]:
        if f["id"] == tid or f.get("parent_id") == tid:
            f["trashed"] = flag
            f["updated_at"] = now_iso()
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/files/empty-trash")
async def vfs_empty_trash(request: Request):
    u = require_user(request)
    removed = [f["id"] for f in STATE["files"] if f.get("trashed")]
    STATE["files"] = [f for f in STATE["files"] if not f.get("trashed")]
    _delete_vfs_from_supabase(removed)
    add_audit(u["username"], "EMPTY_TRASH", "INFO", f"Vysypáno {len(removed)} položek")
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/files/share")
async def vfs_share_file(request: Request):
    require_user(request)
    body = await request.json()
    item = next((f for f in STATE["files"] if f["id"] == body.get("id")), None)
    if not item:
        raise HTTPException(status_code=404)
    if not item.get("share_token"):
        item["share_token"] = uuid.uuid4().hex[:10]
    save_state(STATE, sync_hf=True)
    return {"ok": True, "share_token": item["share_token"]}


@app.post("/api/files/delete")
async def vfs_delete(request: Request):
    require_user(request)
    body = await request.json()
    tid = body.get("id")
    removed = [f["id"] for f in STATE["files"] if f["id"] == tid or f.get("parent_id") == tid]
    STATE["files"] = [f for f in STATE["files"] if f["id"] != tid and f.get("parent_id") != tid]
    _delete_vfs_from_supabase(removed)
    save_state(STATE, sync_hf=True)
    return {"ok": True}


# --- STORAGE POOLS, RAID-1, WARPDROP, VAULTSYNC, LEECHER ---
@app.post("/api/pools/add")
async def pools_add(request: Request):
    u = require_user(request)
    body = await request.json()
    repo = (body.get("repo_id") or "").strip()
    if not repo:
        raise HTTPException(status_code=400)
    STATE.setdefault("storage_pools", []).append({
        "id": f"pool_{uuid.uuid4().hex[:6]}", "label": (body.get("label") or repo).strip(),
        "repo_id": repo, "quota_gb": int(body.get("quota_gb") or 300), "is_active_write": False,
    })
    add_audit(u["username"], "POOL_ADD", "INFO", f"Připojen pool {repo}")
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/pools/set-active")
async def pools_set_active(request: Request):
    require_user(request)
    pid = (await request.json()).get("id")
    for p in STATE.get("storage_pools", []):
        p["is_active_write"] = (p["id"] == pid)
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/pools/remove")
async def pools_remove(request: Request):
    require_user(request)
    pid = (await request.json()).get("id")
    STATE["storage_pools"] = [p for p in STATE.get("storage_pools", []) if p["id"] != pid]
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/pools/toggle-raid")
async def pools_toggle_raid(request: Request):
    u = require_user(request)
    fid = (await request.json()).get("folder_id") or "__ROOT__"
    rlist = STATE.setdefault("raid1_folders", [])
    if fid in rlist:
        rlist.remove(fid)
    else:
        rlist.append(fid)
    add_audit(u["username"], "RAID1_TOGGLE", "INFO", f"RAID-1 přepnuto pro {fid}")
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/pools/sync-raid")
def pools_sync_raid(request: Request):
    require_user(request)
    replicated = 0
    if hf_api:
        for f in STATE.get("files", []):
            if f.get("type") != "file" or f.get("trashed") or f.get("mirror_path") or not f.get("hf_path") or not is_folder_raid1(f.get("parent_id")):
                continue
            m_repo = get_mirror_repo(f.get("hf_repo", ""))
            if not m_repo:
                continue
            try:
                raw = _read_item_bytes(f)
                lp = os.path.join(LOCAL_BLOB_DIR, f"{f['id']}_{f['name']}")
                with open(lp, "wb") as fp:
                    fp.write(raw)
                hf_api.upload_file(path_or_fileobj=lp, path_in_repo=f["hf_path"], repo_id=m_repo, repo_type=HF_REPO_TYPE)
                f["mirror_repo"] = m_repo
                f["mirror_path"] = f["hf_path"]
                replicated += 1
            except Exception:
                pass
    save_state(STATE, sync_hf=True)
    return {"ok": True, "replicated": replicated}


@app.post("/api/warpdrop/create")
async def warpdrop_create(request: Request):
    body = await request.json()
    pin = f"{secrets.randbelow(9000) + 1000}"
    WARPDROP_ROOMS[pin] = {"offer": body.get("offer", ""), "sender_candidates": body.get("candidates", "[]"), "answer": "", "receiver_candidates": "[]", "created_at": time.time()}
    now = time.time()
    for k in list(WARPDROP_ROOMS.keys()):
        if now - WARPDROP_ROOMS[k]["created_at"] > 1800:
            del WARPDROP_ROOMS[k]
    return {"ok": True, "pin": pin}


@app.post("/api/warpdrop/join")
async def warpdrop_join(request: Request):
    body = await request.json()
    room = WARPDROP_ROOMS.get(str(body.get("pin", "")).strip())
    if not room:
        raise HTTPException(status_code=404)
    room["answer"] = body.get("answer", "")
    room["receiver_candidates"] = body.get("candidates", "[]")
    return {"ok": True}


@app.get("/api/warpdrop/poll")
def warpdrop_poll(pin: str):
    room = WARPDROP_ROOMS.get(pin.strip())
    if not room:
        raise HTTPException(status_code=404)
    return {"ok": True, **room}


@app.get("/api/vaultsync/download-agent")
def vaultsync_download(request: Request):
    u = require_user(request)
    existing = next((t for t in STATE.get("api_tokens", []) if t.get("owner") == u["username"]), None)
    if existing:
        tok = existing["token"]
    else:
        tok = "vg_live_" + secrets.token_hex(20)
        STATE.setdefault("api_tokens", []).append({"id": f"tok_{uuid.uuid4().hex[:6]}", "owner": u["username"], "label": "VaultSync-Agent", "token": tok, "created_at": now_iso()})
        save_state(STATE, sync_hf=True)
    server_url = str(request.base_url).rstrip("/")
    script = f'''#!/usr/bin/env python3
"""VaultSync Desktop Agent — Automatická synchronizace složky do VaultGrid OS"""
import os, sys, time, json, uuid, hashlib, argparse, urllib.request
DEFAULT_SERVER = "{server_url}"
DEFAULT_TOKEN = "{tok}"
def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while True:
            c = f.read(1048576)
            if not c: break
            h.update(c)
    return h.hexdigest()
def upload_file(srv, token, folder, path):
    b = "----VG" + uuid.uuid4().hex
    fn = os.path.basename(path)
    with open(path, "rb") as f: data = f.read()
    body = b"".join([
        f"--{{b}}\\r\\nContent-Disposition: form-data; name=\\"folder\\"\\r\\n\\r\\n{{folder}}\\r\\n".encode(),
        f"--{{b}}\\r\\nContent-Disposition: form-data; name=\\"file\\"; filename=\\"{{fn}}\\"\\r\\nContent-Type: application/octet-stream\\r\\n\\r\\n".encode() + data + b"\\r\\n",
        f"--{{b}}--\\r\\n".encode()
    ])
    req = urllib.request.Request(srv.rstrip("/") + "/api/v1/upload", data=body, headers={{"Authorization": f"Bearer {{token}}", "Content-Type": f"multipart/form-data; boundary={{b}}"}}, method="POST")
    with urllib.request.urlopen(req, timeout=60) as r: return json.loads(r.read().decode())
def main():
    p = argparse.ArgumentParser()
    p.add_argument("--dir", default="./VaultGridSync"); p.add_argument("--cloud-folder", default="/DesktopSync")
    p.add_argument("--interval", type=int, default=5); p.add_argument("--server", default=DEFAULT_SERVER); p.add_argument("--token", default=DEFAULT_TOKEN)
    a = p.parse_args(); wd = os.path.abspath(a.dir); os.makedirs(wd, exist_ok=True)
    sf = os.path.join(wd, ".vaultsync_state.json")
    st = json.load(open(sf)) if os.path.exists(sf) else {{}}
    print(f"[VaultSync] {{wd}} -> {{a.server}}{{a.cloud_folder}}")
    while True:
        try:
            chg = False
            for r, _, fs in os.walk(wd):
                for fn in fs:
                    if fn.startswith(".") or fn.endswith(".tmp"): continue
                    fp = os.path.join(r, fn); rel = os.path.relpath(fp, wd).replace("\\\\", "/")
                    rd = os.path.dirname(rel); tgt = (a.cloud_folder.rstrip("/") + ("/" + rd if rd else "")) or "/"
                    h = sha256_file(fp)
                    if st.get(rel) != h:
                        if upload_file(a.server, a.token, tgt, fp).get("status") == "ok":
                            st[rel] = h; chg = True; print(f"[OK] {{rel}}")
            if chg: json.dump(st, open(sf, "w"), indent=2)
        except KeyboardInterrupt: sys.exit(0)
        except Exception as e: print(f"[ERR] {{e}}")
        time.sleep(a.interval)
if __name__ == "__main__": main()
'''
    return Response(content=script.encode("utf-8"), media_type="text/x-python", headers={"Content-Disposition": 'attachment; filename="vaultsync_client.py"'})


@app.post("/api/leecher/fetch")
async def leecher_fetch_route(request: Request):
    u = require_user(request)
    body = await request.json()
    url = (body.get("source_url") or "").strip()
    if not (url.startswith("http://") or url.startswith("https://")):
        raise HTTPException(status_code=400, detail="Povoleny jsou pouze HTTP/HTTPS odkazy")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "VaultGrid-Leecher/31.0"})
        with urllib.request.urlopen(req, timeout=40) as resp:
            raw = resp.read()
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Chyba stahování: {exc}")

    fname = (body.get("custom_filename") or os.path.basename(urllib.parse.unquote(urllib.parse.urlparse(url).path)) or f"dl_{int(time.time())}.bin").strip()
    enc_pw = (body.get("encrypt_pass") or "").strip()
    stored = vaultcrypt_encrypt(raw, enc_pw) if enc_pw else raw
    if enc_pw:
        fname = fname + ".vgenc"
    dest_pid = _ensure_folder_path(body.get("dest_folder") or "/Downloads")
    fid = f"file_{uuid.uuid4().hex[:8]}"
    lp = os.path.join(LOCAL_BLOB_DIR, f"{fid}_{fname}")
    with open(lp, "wb") as fp:
        fp.write(stored)
    hf_info = _upload_blob_with_raid1(lp, fid, fname, raid1=is_folder_raid1(dest_pid))
    item = {
        "id": fid, "name": fname, "type": "file", "mime": mimetypes.guess_type(fname)[0] or "application/octet-stream",
        "parent_id": dest_pid, "slug": fname.lower().rsplit(".", 1)[0], "locked": False, "encrypted": bool(enc_pw),
        "trashed": False, "acl": "private", "allowed_users": [], "tags": ["leecher"],
        "share_token": uuid.uuid4().hex[:10], "size_bytes": len(stored), "hf_repo": hf_info["hf_repo"],
        "hf_path": hf_info["hf_path"], "mirror_repo": hf_info["mirror_repo"], "mirror_path": hf_info["mirror_path"],
        "local_path": lp, "versions": [], "created_at": now_iso(), "updated_at": now_iso(),
    }
    STATE["files"].append(item)
    if not enc_pw:
        index_item_for_ai(item, raw)
    STATE.setdefault("leecher_logs", []).insert(0, {"filename": fname, "source_url": url, "size_bytes": len(stored), "at": now_iso()})
    add_audit(u["username"], "LEECHER", "INFO", f"Staženo z URL: {fname}")
    save_state(STATE, sync_hf=True)
    return {"ok": True, "filename": fname}


# --- VAULTDROP, WORM BACKUP, VAULTRULES, REST API, PUBLIC HOSTING ---
@app.post("/api/vaultdrop/create-link")
async def vd_create_link(request: Request):
    require_user(request)
    body = await request.json()
    item = next((f for f in STATE["files"] if f["id"] == body.get("file_id")), None)
    if not item:
        raise HTTPException(status_code=404)
    hrs = int(body.get("expire_hours") or 0)
    exp = (datetime.now(timezone.utc) + timedelta(hours=hrs)).isoformat() if hrs > 0 else ""
    tok = secrets.token_urlsafe(10)
    STATE.setdefault("vault_drops", []).insert(0, {
        "id": f"vd_{uuid.uuid4().hex[:6]}", "type": "download", "token": tok, "file_id": item["id"],
        "label": item["name"], "expires_at": exp, "max_downloads": int(body.get("max_downloads") or 0),
        "downloads_used": 0, "password": (body.get("password") or "").strip(), "created_at": now_iso(),
    })
    save_state(STATE, sync_hf=True)
    return {"ok": True, "token": tok}


@app.post("/api/vaultdrop/create-request")
async def vd_create_req(request: Request):
    require_user(request)
    body = await request.json()
    tok = secrets.token_urlsafe(10)
    STATE.setdefault("vault_drops", []).insert(0, {
        "id": f"vd_{uuid.uuid4().hex[:6]}", "type": "upload_request", "token": tok,
        "label": (body.get("label") or "Upload schránka").strip(), "dest_folder": (body.get("dest_folder") or "/Inbox").strip(),
        "downloads_used": 0, "max_downloads": 0, "password": (body.get("password") or "").strip(), "created_at": now_iso(),
    })
    save_state(STATE, sync_hf=True)
    return {"ok": True, "token": tok}


@app.post("/api/vaultdrop/revoke")
async def vd_revoke(request: Request):
    require_user(request)
    did = (await request.json()).get("id")
    STATE["vault_drops"] = [d for d in STATE.get("vault_drops", []) if d["id"] != did]
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.get("/drop/{token}", response_class=HTMLResponse)
def public_drop_get(token: str):
    d = next((x for x in STATE.get("vault_drops", []) if x["token"] == token and x["type"] == "download"), None)
    if not d:
        return HTMLResponse("Odkaz neexistuje.", status_code=404)
    if d.get("expires_at") and datetime.now(timezone.utc) > datetime.fromisoformat(d["expires_at"]):
        return HTMLResponse("Platnost vypršela.", status_code=410)
    if d.get("max_downloads", 0) > 0 and d.get("downloads_used", 0) >= d["max_downloads"]:
        return HTMLResponse("Vyčerpán limit stažení.", status_code=410)
    pw_html = '<input type="password" name="drop_pass" placeholder="Heslo..." required style="width:100%;padding:10px;margin-bottom:12px;">' if d.get("password") else ""
    return HTMLResponse(f"<html><body style='background:#070b12;color:#f1f5f9;font-family:sans-serif;display:grid;place-items:center;min-height:100vh;'><form method='POST' style='background:#111928;padding:30px;border-radius:14px;width:360px;text-align:center;'><h3>{html.escape(d['label'])}</h3>{pw_html}<button type='submit' style='width:100%;padding:10px;background:#38bdf8;border:none;border-radius:8px;font-weight:700;cursor:pointer;'>Stáhnout</button></form></body></html>")


@app.post("/drop/{token}")
def public_drop_post(token: str, drop_pass: str = Form("")):
    d = next((x for x in STATE.get("vault_drops", []) if x["token"] == token and x["type"] == "download"), None)
    if not d:
        raise HTTPException(status_code=404)
    if d.get("password") and drop_pass != d["password"]:
        raise HTTPException(status_code=403)
    item = next((f for f in STATE["files"] if f["id"] == d["file_id"]), None)
    if not item:
        raise HTTPException(status_code=404)
    d["downloads_used"] = int(d.get("downloads_used", 0)) + 1
    save_state(STATE, sync_hf=True)
    return _stream_file_item(item)


@app.get("/drop-upload/{token}", response_class=HTMLResponse)
def public_drop_up_get(token: str):
    d = next((x for x in STATE.get("vault_drops", []) if x["token"] == token and x["type"] == "upload_request"), None)
    if not d:
        return HTMLResponse("Schránka neexistuje.", status_code=404)
    pw_html = '<input type="password" name="drop_pass" placeholder="Heslo..." required style="width:100%;padding:10px;margin-bottom:12px;">' if d.get("password") else ""
    return HTMLResponse(f"<html><body style='background:#070b12;color:#f1f5f9;font-family:sans-serif;display:grid;place-items:center;min-height:100vh;'><form method='POST' enctype='multipart/form-data' style='background:#111928;padding:30px;border-radius:14px;width:380px;'><h3>{html.escape(d['label'])}</h3>{pw_html}<input type='file' name='files' multiple required style='margin-bottom:14px;'><button type='submit' style='width:100%;padding:10px;background:#38bdf8;border:none;border-radius:8px;font-weight:700;cursor:pointer;'>Odeslat</button></form></body></html>")


@app.post("/drop-upload/{token}", response_class=HTMLResponse)
async def public_drop_up_post(token: str, drop_pass: str = Form(""), files: List[UploadFile] = File(...)):
    d = next((x for x in STATE.get("vault_drops", []) if x["token"] == token and x["type"] == "upload_request"), None)
    if not d:
        raise HTTPException(status_code=404)
    if d.get("password") and drop_pass != d["password"]:
        raise HTTPException(status_code=403)
    dest_pid = _ensure_folder_path(d.get("dest_folder") or "/Inbox")
    for f in files:
        raw = await f.read()
        fid = f"file_{uuid.uuid4().hex[:8]}"
        sname = os.path.basename(f.filename or "file.bin")
        lp = os.path.join(LOCAL_BLOB_DIR, f"{fid}_{sname}")
        with open(lp, "wb") as fp:
            fp.write(raw)
        hf_info = _upload_blob_with_raid1(lp, fid, sname, raid1=is_folder_raid1(dest_pid))
        STATE["files"].append({
            "id": fid, "name": sname, "type": "file", "mime": f.content_type or "application/octet-stream",
            "parent_id": dest_pid, "slug": sname.lower().rsplit(".", 1)[0], "locked": False, "encrypted": False,
            "trashed": False, "acl": "private", "allowed_users": [], "tags": ["vaultdrop"],
            "share_token": uuid.uuid4().hex[:10], "size_bytes": len(raw),
            "hf_repo": hf_info["hf_repo"], "hf_path": hf_info["hf_path"],
            "local_path": lp, "versions": [], "created_at": now_iso(), "updated_at": now_iso(),
        })
    save_state(STATE, sync_hf=True)
    return HTMLResponse("<h3>Soubory byly úspěšně nahrány.</h3>")


@app.post("/api/backup/create-profile")
async def bk_create(request: Request):
    require_user(request)
    body = await request.json()
    STATE.setdefault("backup_profiles", []).append({
        "id": f"bk_{uuid.uuid4().hex[:6]}", "name": (body.get("name") or "Záloha").strip(),
        "source_folder": (body.get("source_folder") or "/").strip(),
        "retention": int(body.get("retention") or 5), "worm_lock": bool(body.get("worm_lock", True)),
        "last_run": "Nikdy",
    })
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/backup/run")
async def bk_run(request: Request):
    require_user(request)
    body = await request.json()
    p = next((x for x in STATE.get("backup_profiles", []) if x["id"] == body.get("id")), None)
    if not p:
        raise HTTPException(status_code=404)
    matched = [f for f in STATE["files"] if f["type"] == "file" and not f.get("trashed")]
    tot = sum(int(f.get("size_bytes", 0)) for f in matched)
    digest = hashlib.sha256(json.dumps([(f["name"], f.get("size_bytes", 0)) for f in matched]).encode()).hexdigest()[:16]
    ts = now_iso()
    p["last_run"] = ts
    worm_until = (datetime.now(timezone.utc) + timedelta(days=14)).isoformat() if p.get("worm_lock") else ""
    STATE.setdefault("backup_snapshots", []).insert(0, {
        "id": f"snap_{uuid.uuid4().hex[:6]}", "profile_id": p["id"], "profile_name": p["name"],
        "timestamp": ts, "file_count": len(matched), "total_size": tot, "sha256_short": digest, "worm_until": worm_until,
    })
    STATE["backup_snapshots"] = STATE["backup_snapshots"][:60]
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/backup/delete-profile")
async def bk_del(request: Request):
    require_user(request)
    pid = (await request.json()).get("id")
    now = datetime.now(timezone.utc)
    for s in STATE.get("backup_snapshots", []):
        if s.get("profile_id") == pid and s.get("worm_until"):
            if datetime.fromisoformat(s["worm_until"]) > now:
                raise HTTPException(status_code=403, detail="Profil má aktivní nemazatelné WORM snímky proti ransomwaru!")
    STATE["backup_profiles"] = [x for x in STATE.get("backup_profiles", []) if x["id"] != pid]
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.get("/api/backup/export-config")
def bk_export(request: Request):
    require_user(request)
    payload = {
        "system": "VaultGrid OS TITAN", "version": APP_VERSION, "node_id": NODE_ID,
        "exported_at": now_iso(), "config": STATE["config"],
        "storage_pools": STATE.get("storage_pools", []), "raid1_folders": STATE.get("raid1_folders", []),
        "vault_rules": STATE.get("vault_rules", []), "backup_profiles": STATE.get("backup_profiles", []),
    }
    return Response(content=json.dumps(payload, indent=2, ensure_ascii=False, default=_json_default), media_type="application/json")


@app.post("/api/rules/add")
async def rules_add(request: Request):
    require_user(request)
    body = await request.json()
    STATE.setdefault("vault_rules", []).append({
        "id": f"vr_{uuid.uuid4().hex[:6]}", "name": (body.get("name") or "Pravidlo").strip(),
        "ext": (body.get("ext") or "").strip().lstrip("."), "src_folder": (body.get("src_folder") or "").strip(),
        "dest_folder": (body.get("dest_folder") or "").strip(), "add_tag": (body.get("add_tag") or "").strip().lstrip("#"),
    })
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/rules/delete")
async def rules_del(request: Request):
    require_user(request)
    rid = (await request.json()).get("id")
    STATE["vault_rules"] = [r for r in STATE.get("vault_rules", []) if r["id"] != rid]
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/rules/run-now")
def rules_run_now(request: Request):
    require_user(request)
    affected = 0
    for f in STATE.get("files", []):
        if f["type"] != "file" or f.get("trashed"):
            continue
        new_pid, tags = apply_vault_rules(f["name"], f.get("parent_id"))
        if new_pid != f.get("parent_id"):
            f["parent_id"] = new_pid
            affected += 1
        for t in tags:
            f.setdefault("tags", [])
            if t not in f["tags"]:
                f["tags"].append(t)
    save_state(STATE, sync_hf=True)
    return {"ok": True, "affected": affected}


@app.post("/api/tokens/create")
async def tok_create(request: Request):
    u = require_user(request)
    body = await request.json()
    tok = "vg_live_" + secrets.token_hex(20)
    STATE.setdefault("api_tokens", []).append({"id": f"tok_{uuid.uuid4().hex[:6]}", "owner": u["username"], "label": (body.get("label") or "API Token").strip(), "token": tok, "created_at": now_iso()})
    save_state(STATE, sync_hf=True)
    return {"ok": True, "token": tok}


@app.post("/api/tokens/revoke")
async def tok_revoke(request: Request):
    require_user(request)
    tid = (await request.json()).get("id")
    STATE["api_tokens"] = [t for t in STATE.get("api_tokens", []) if t["id"] != tid]
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.get("/api/v1/files")
def api_v1_files(authorization: Optional[str] = Header(default=None)):
    owner = resolve_api_token(authorization)
    if not owner:
        raise HTTPException(status_code=401)
    files = [{"id": f["id"], "name": f["name"], "type": f["type"], "size_bytes": f.get("size_bytes", 0)} for f in STATE["files"] if not f.get("trashed")]
    return {"owner": owner, "count": len(files), "files": files}


@app.post("/api/v1/upload")
async def api_v1_upload(authorization: Optional[str] = Header(default=None), folder: str = Form("/"), file: UploadFile = File(...)):
    owner = resolve_api_token(authorization)
    if not owner:
        raise HTTPException(status_code=401)
    raw = await file.read()
    sname = os.path.basename(file.filename or "file.bin")
    dest_pid, auto_tags = apply_vault_rules(sname, _ensure_folder_path(folder))
    fid = f"file_{uuid.uuid4().hex[:8]}"
    lp = os.path.join(LOCAL_BLOB_DIR, f"{fid}_{sname}")
    with open(lp, "wb") as fp:
        fp.write(raw)
    hf_info = _upload_blob_with_raid1(lp, fid, sname, raid1=is_folder_raid1(dest_pid))
    item = {
        "id": fid, "name": sname, "type": "file", "mime": file.content_type or "application/octet-stream",
        "parent_id": dest_pid, "slug": sname.lower().rsplit(".", 1)[0], "locked": False, "encrypted": False,
        "trashed": False, "acl": "private", "allowed_users": [], "tags": auto_tags,
        "share_token": uuid.uuid4().hex[:10], "size_bytes": len(raw), "hf_repo": hf_info["hf_repo"],
        "hf_path": hf_info["hf_path"], "local_path": lp, "versions": [], "created_at": now_iso(), "updated_at": now_iso(),
    }
    STATE["files"].append(item)
    index_item_for_ai(item, raw)
    add_audit(owner, "API_UPLOAD", "INFO", f"REST API nahrán '{sname}'")
    save_state(STATE, sync_hf=True)
    return {"status": "ok", "id": fid, "filename": sname}


@app.get("/s/{share_token}")
def public_share_route(share_token: str, request: Request):
    item = next((f for f in STATE["files"] if f["type"] == "file" and not f.get("trashed") and f.get("share_token") == share_token), None)
    if not item:
        return HTMLResponse("<h2>Sdílený odkaz neexistuje nebo vypršel.</h2>", status_code=404)
    return _stream_file_item(item, range_header=request.headers.get("Range"))


@app.get("/p/{node_slug}/{slug}/{asset_name}")
@app.get("/p/{slug}/{asset_name}")
def live_html_asset_route(slug: str, asset_name: str, request: Request, node_slug: Optional[str] = None):
    asset = next((f for f in STATE["files"] if f["type"] == "file" and not f.get("trashed") and f["name"] == asset_name), None)
    if not asset:
        raise HTTPException(status_code=404)
    return _stream_file_item(asset, range_header=request.headers.get("Range"))


@app.get("/p/{node_slug}/{slug}/", response_class=HTMLResponse)
@app.get("/p/{slug}/", response_class=HTMLResponse)
def live_html_route(slug: str, node_slug: Optional[str] = None):
    item = next((f for f in STATE["files"] if f["type"] == "file" and not f.get("trashed") and f.get("slug") == slug), None)
    if not item:
        return HTMLResponse(f"<h2>Stránka '{html.escape(slug)}' nebyla nalezena.</h2>", status_code=404)
    item["views"] = int(item.get("views", 0)) + 1
    return HTMLResponse(item.get("inline_content", ""))


@app.post("/api/vault/verify-pin")
async def verify_pin_route(request: Request):
    user = require_user(request)
    body = await request.json()
    if hmac.compare_digest(str(body.get("pin", "")).strip().encode("utf-8"), str(user.get("pin", "1234")).encode("utf-8")):
        return {"ok": True}
    raise HTTPException(status_code=403, detail="Chybný PIN")


@app.post("/api/maintenance/verify-integrity")
def maint_verify(request: Request):
    require_user(request)
    files = [f for f in STATE["files"] if f["type"] == "file" and not f.get("trashed")]
    broken = sum(1 for f in files if "inline_content" not in f and not f.get("hf_path") and not f.get("is_chunked") and not (f.get("local_path") and os.path.exists(f["local_path"])))
    return {"ok": True, "checked": len(files), "broken": broken}


@app.post("/api/chat/send")
async def chat_send(request: Request):
    u = require_user(request)
    txt = ((await request.json()).get("text") or "").strip()
    if txt:
        STATE.setdefault("chat_messages", []).append({"id": f"m_{uuid.uuid4().hex[:6]}", "sender": u["username"], "text": txt, "at": now_iso()})
        STATE["chat_messages"] = STATE["chat_messages"][-100:]
        save_state(STATE, sync_hf=True)
    return {"ok": True}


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
        return {"output": "Příkazy: ls, mkdir <nazev>, touch <nazev>, cat <nazev>, rm <nazev>, chmod <acl> <nazev>, share <nazev>, ai <dotaz>, pools, audit, users, useradd <u> <p> <r>, quota, nodes, ota, clear", "mutated": False}
    if op == "ls":
        items = [f for f in STATE["files"] if not f.get("trashed") and (f.get("parent_id") or None) == cur_fid]
        return {"output": "\n".join([f"{'[DIR] ' if f['type']=='folder' else '[FILE]'} {f['name']:<26} acl={f.get('acl','private'):<8} {f.get('size_bytes',0)} B" for f in items]) or "(prázdný adresář)", "mutated": False}
    if op == "ai" and len(parts) > 1:
        res = ai_query_assistant(" ".join(parts[1:]))
        return {"output": f"[{res['provider']}]\n{res['answer']}", "mutated": False}
    if op == "mkdir" and len(parts) > 1:
        name = " ".join(parts[1:])
        STATE["files"].append({"id": f"fld_{uuid.uuid4().hex[:8]}", "name": name, "type": "folder", "parent_id": cur_fid, "locked": False, "encrypted": False, "trashed": False, "acl": "team", "allowed_users": [], "tags": [], "share_token": "", "size_bytes": 0, "versions": [], "created_at": now_iso(), "updated_at": now_iso()})
        save_state(STATE, sync_hf=True)
        return {"output": f"Složka '{name}' vytvořena.", "mutated": True}
    if op == "touch" and len(parts) > 1:
        name = parts[1]
        STATE["files"].append({"id": f"file_{uuid.uuid4().hex[:8]}", "name": name, "type": "file", "mime": mimetypes.guess_type(name)[0] or "text/plain", "parent_id": cur_fid, "slug": name.lower().rsplit(".", 1)[0], "locked": False, "encrypted": False, "trashed": False, "acl": "private", "allowed_users": [], "tags": [], "share_token": uuid.uuid4().hex[:10], "size_bytes": 0, "versions": [], "inline_content": "", "created_at": now_iso(), "updated_at": now_iso()})
        save_state(STATE, sync_hf=True)
        return {"output": f"Soubor '{name}' vytvořen.", "mutated": True}
    if op == "cat" and len(parts) > 1:
        it = next((f for f in STATE["files"] if not f.get("trashed") and f["name"] == parts[1]), None)
        return {"output": str(it.get("inline_content", "(binární soubor)")) if it else "Nenalezeno.", "mutated": False}
    if op == "rm" and len(parts) > 1:
        it = next((f for f in STATE["files"] if not f.get("trashed") and f["name"] == parts[1]), None)
        if not it:
            return {"output": "Nenalezeno.", "mutated": False}
        it["trashed"] = True
        save_state(STATE, sync_hf=True)
        return {"output": f"'{parts[1]}' přesunuto do koše.", "mutated": True}
    if op == "chmod" and len(parts) > 2 and parts[1].lower() in ("private", "team", "public"):
        it = next((f for f in STATE["files"] if not f.get("trashed") and f["name"] == parts[2]), None)
        if not it:
            return {"output": "Nenalezeno.", "mutated": False}
        it["acl"] = parts[1].lower()
        save_state(STATE, sync_hf=True)
        return {"output": f"ACL nastaveno na {it['acl']}.", "mutated": True}
    if op == "share" and len(parts) > 1:
        it = next((f for f in STATE["files"] if not f.get("trashed") and f["name"] == parts[1]), None)
        return {"output": f"/s/{it['share_token']}" if it else "Nenalezeno.", "mutated": False}
    if op == "pools":
        return {"output": "\n".join([f"{p['label']:<25} [{p['repo_id']}] {p['quota_gb']} GB" for p in STATE.get("storage_pools", [])]), "mutated": False}
    if op == "audit":
        return {"output": "\n".join([f"[{l.get('level','INFO')}] {l['actor']}: {l.get('detail', l['action'])}" for l in STATE.get("audit_logs", [])[:8]]), "mutated": False}
    if op == "users":
        return {"output": "\n".join([f"{x['username']:<18} role={x['role']:<12} source={x.get('source','supabase')}" for x in sb_list_users()]), "mutated": False}
    if op == "useradd" and len(parts) >= 3:
        if u.get("role") not in ("admin", "superadmin"):
            return {"output": "Přístup odepřen.", "mutated": False}
        sb_create_user(parts[1], parts[1], parts[2], role=parts[3] if len(parts) > 3 else "member")
        return {"output": f"Uživatel '{parts[1]}' vytvořen.", "mutated": True}
    if op == "quota":
        return {"output": f"tarif={STATE['config']['plan']} vyuzito={get_storage_used_bytes()} B limit={STATE['config']['quota_mb']} MB", "mutated": False}
    if op == "nodes":
        return {"output": "\n".join([f"{n['node_id']:<14} {n['instance_name']:<24} plan={n['plan']}" for n in STATE.get("fleet_nodes", {}).values()]) or "Žádné uzly.", "mutated": False}
    if op == "ota":
        return {"output": f"version={STATE['config'].get('ota_version')}", "mutated": False}
    return {"output": f"Neznámý příkaz '{op}'. Zadejte 'help'.", "mutated": False}


# --- HIERARCHICKÝ WEBDAV SERVER (PODSLOŽKY + LOCK/UNLOCK + WINDOWS 11) ---
def _webdav_auth(request: Request) -> Dict[str, Any]:
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Basic "):
        try:
            u, p = base64.b64decode(auth.split(" ", 1)[1]).decode("utf-8").split(":", 1)
            matched = sb_authenticate(u, p)
            if matched:
                return matched
        except Exception:
            pass
    raise HTTPException(status_code=401, detail="WebDAV vyžaduje přihlášení", headers={"WWW-Authenticate": 'Basic realm="VaultGrid WebDAV"'})


def _dav_resolve(clean_path: str) -> tuple[Optional[Dict[str, Any]], Optional[str]]:
    if not clean_path:
        return None, None
    cur_pid = None
    parts = [p for p in clean_path.split("/") if p]
    for i, part in enumerate(parts):
        cand = next((f for f in STATE["files"] if not f.get("trashed") and (f.get("parent_id") or None) == cur_pid and f["name"] == part), None)
        if not cand:
            return None, cur_pid
        if i == len(parts) - 1:
            return cand, cur_pid
        if cand["type"] != "folder":
            return None, cur_pid
        cur_pid = cand["id"]
    return None, None


@app.get("/api/webdav/windows-bat")
def webdav_bat(request: Request):
    u = require_user(request)
    url = str(request.base_url).rstrip("/") + "/webdav/"
    bat = f'@echo off\r\nnet use Z: /delete /y >nul 2>&1\r\nnet use Z: "{url}" /user:{u["username"]} * /persistent:yes\r\nexplorer Z:\\\r\npause\r\n'
    return Response(content=bat.encode("utf-8"), media_type="application/octet-stream", headers={"Content-Disposition": 'attachment; filename="mount_vaultgrid_Z.bat"'})


@app.api_route("/webdav", methods=["OPTIONS", "PROPFIND", "MKCOL", "GET", "HEAD", "PUT", "MOVE", "DELETE", "LOCK", "UNLOCK"])
@app.api_route("/webdav/{path:path}", methods=["OPTIONS", "PROPFIND", "MKCOL", "GET", "HEAD", "PUT", "MOVE", "DELETE", "LOCK", "UNLOCK"])
async def webdav_handler(request: Request, path: str = ""):
    dav_headers = {"DAV": "1, 2", "MS-Author-Via": "DAV", "Allow": "OPTIONS, PROPFIND, MKCOL, GET, HEAD, PUT, MOVE, DELETE, LOCK, UNLOCK"}
    if request.method == "OPTIONS":
        return Response(status_code=200, headers=dav_headers)
    dav_user = _webdav_auth(request)
    clean_path = urllib.parse.unquote(path).strip("/")

    if request.method == "LOCK":
        tok = f"opaquelocktoken:{uuid.uuid4()}"
        xml_lock = f'<?xml version="1.0" encoding="utf-8"?><D:prop xmlns:D="DAV:"><D:lockdiscovery><D:activelock><D:locktoken><D:href>{tok}</D:href></D:locktoken></D:activelock></D:lockdiscovery></D:prop>'
        return Response(content=xml_lock, status_code=200, media_type="application/xml", headers={**dav_headers, "Lock-Token": f"<{tok}>"})
    if request.method == "UNLOCK":
        return Response(status_code=204, headers=dav_headers)

    if request.method == "PROPFIND":
        depth = request.headers.get("Depth", "1").strip()
        target_item, _ = _dav_resolve(clean_path)
        if clean_path and not target_item:
            raise HTTPException(status_code=404)
        base_href = "/webdav/" + (urllib.parse.quote(clean_path) + ("/" if not target_item or target_item["type"] == "folder" else "") if clean_path else "")
        xml_rows = []
        if not target_item or target_item["type"] == "folder":
            xml_rows.append(f"<D:response><D:href>{base_href}</D:href><D:propstat><D:prop><D:resourcetype><D:collection/></D:resourcetype></D:prop><D:status>HTTP/1.1 200 OK</D:status></D:propstat></D:response>")
            if depth != "0":
                pid = target_item["id"] if target_item else None
                for f in STATE["files"]:
                    if f.get("trashed") or (f.get("parent_id") or None) != pid:
                        continue
                    sub_p = (clean_path + "/" + f["name"]).strip("/")
                    href = "/webdav/" + urllib.parse.quote(sub_p) + ("/" if f["type"] == "folder" else "")
                    if f["type"] == "folder":
                        xml_rows.append(f"<D:response><D:href>{href}</D:href><D:propstat><D:prop><D:resourcetype><D:collection/></D:resourcetype></D:prop><D:status>HTTP/1.1 200 OK</D:status></D:propstat></D:response>")
                    else:
                        xml_rows.append(f"<D:response><D:href>{href}</D:href><D:propstat><D:prop><D:getcontentlength>{int(f.get('size_bytes',0))}</D:getcontentlength><D:resourcetype/></D:prop><D:status>HTTP/1.1 200 OK</D:status></D:propstat></D:response>")
        else:
            xml_rows.append(f"<D:response><D:href>{base_href}</D:href><D:propstat><D:prop><D:getcontentlength>{int(target_item.get('size_bytes',0))}</D:getcontentlength><D:resourcetype/></D:prop><D:status>HTTP/1.1 200 OK</D:status></D:propstat></D:response>")
        return Response(content=f'<?xml version="1.0" encoding="utf-8"?><D:multistatus xmlns:D="DAV:">{"".join(xml_rows)}</D:multistatus>', status_code=207, media_type="application/xml", headers=dav_headers)

    if request.method == "MKCOL" and clean_path:
        _ensure_folder_path(clean_path)
        save_state(STATE, sync_hf=True)
        return Response(status_code=201, headers=dav_headers)

    if request.method in ("GET", "HEAD") and clean_path:
        item, _ = _dav_resolve(clean_path)
        if not item or item["type"] != "file":
            raise HTTPException(status_code=404)
        return _stream_file_item(item, range_header=request.headers.get("Range"))

    if request.method == "PUT" and clean_path:
        parent_rel, bn = os.path.dirname(clean_path), os.path.basename(clean_path)
        parent_id = _ensure_folder_path(parent_rel) if parent_rel else None
        raw = await request.body()
        fid = f"file_{uuid.uuid4().hex[:8]}"
        lp = os.path.join(LOCAL_BLOB_DIR, f"{fid}_{bn}")
        with open(lp, "wb") as fp:
            fp.write(raw)
        hf_info = _upload_blob_with_raid1(lp, fid, bn, raid1=is_folder_raid1(parent_id))
        replaced = [f["id"] for f in STATE["files"] if not f.get("trashed") and (f.get("parent_id") or None) == parent_id and f.get("name") == bn]
        STATE["files"] = [f for f in STATE["files"] if f["id"] not in replaced]
        if replaced:
            _delete_vfs_from_supabase(replaced)
        item = {
            "id": fid, "name": bn, "type": "file", "mime": mimetypes.guess_type(bn)[0] or "application/octet-stream",
            "parent_id": parent_id, "slug": bn.lower().rsplit(".", 1)[0], "locked": False, "encrypted": False,
            "trashed": False, "acl": "private", "allowed_users": [], "tags": ["webdav"],
            "share_token": uuid.uuid4().hex[:10], "size_bytes": len(raw), "hf_repo": hf_info["hf_repo"],
            "hf_path": hf_info["hf_path"], "mirror_repo": hf_info["mirror_repo"], "mirror_path": hf_info["mirror_path"],
            "local_path": lp, "versions": [], "created_at": now_iso(), "updated_at": now_iso(),
        }
        STATE["files"].append(item)
        index_item_for_ai(item, raw)
        add_audit(dav_user["username"], "WEBDAV_PUT", "INFO", f"WebDAV upload '/{clean_path}'")
        save_state(STATE, sync_hf=True)
        return Response(status_code=201, headers=dav_headers)

    if request.method == "MOVE" and clean_path:
        dest_raw = urllib.parse.unquote(urllib.parse.urlparse(request.headers.get("Destination", "")).path).strip("/")
        dest_rel = dest_raw[len("webdav/"):].strip("/") if dest_raw.startswith("webdav/") else dest_raw
        item, _ = _dav_resolve(clean_path)
        if not item or not dest_rel:
            raise HTTPException(status_code=404)
        dest_parent_rel, dest_name = os.path.dirname(dest_rel), os.path.basename(dest_rel)
        item["parent_id"] = _ensure_folder_path(dest_parent_rel) if dest_parent_rel else None
        item["name"] = dest_name
        save_state(STATE, sync_hf=True)
        return Response(status_code=201, headers=dav_headers)

    if request.method == "DELETE" and clean_path:
        item, _ = _dav_resolve(clean_path)
        if not item:
            raise HTTPException(status_code=404)
        item["trashed"] = True
        save_state(STATE, sync_hf=True)
        return Response(status_code=204, headers=dav_headers)

    return Response(status_code=200, headers=dav_headers)


# --- UŽIVATELÉ, ÚČET, OTA & FLEET 2.0 (RENDER AUTO OWNER + NETLIFY) ---
@app.post("/api/users/create")
async def users_create_api(request: Request):
    u = require_user(request)
    if u.get("role") not in ("admin", "superadmin"):
        raise HTTPException(status_code=403)
    body = await request.json()
    uname = (body.get("username") or "").strip()
    if not uname:
        raise HTTPException(status_code=400)
    sb_create_user(uname, (body.get("display_name") or uname).strip(), body.get("password") or "123456", role=body.get("role", "member"), email=body.get("email", ""))
    add_audit(u["username"], "USER_CREATE", "INFO", f"Vytvořen uživatel '{uname}'")
    return {"ok": True}


@app.post("/api/users/role")
async def users_role_api(request: Request):
    u = require_user(request)
    if u.get("role") not in ("admin", "superadmin"):
        raise HTTPException(status_code=403, detail="Nedostatečná práva")
    body = await request.json()
    uname = (body.get("username") or "").strip()
    role = (body.get("role") or "member").strip().lower()
    allowed_roles = ("superadmin", "admin", "editor", "teacher", "student", "member") if IS_MASTER_NODE else ("admin", "editor", "teacher", "student", "member")
    if role not in allowed_roles:
        raise HTTPException(status_code=400, detail="Nepovolená role pro tento uzel")

    if supabase:
        try:
            supabase.table("users").update({"role": role}).eq("username", uname).eq("node_id", NODE_ID).execute()
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Chyba DB: {exc}")
        if IS_MASTER_NODE:
            try:
                nxt_role = "admin" if role in ("admin", "superadmin") else "uzivatel"
                supabase.table("nxt_users").update({"role": nxt_role}).eq("username", uname).execute()
            except Exception:
                pass

    lu = next((x for x in STATE.get("local_users", []) if x["username"].lower() == uname.lower()), None)
    if lu:
        lu["role"] = role
    else:
        existing = next((x for x in sb_list_users() if x["username"].lower() == uname.lower()), None)
        if existing:
            STATE.setdefault("local_users", []).append({**existing, "role": role, "node_id": NODE_ID})

    add_audit(u["username"], "USER_ROLE", "INFO", f"Role '{uname}' -> {role}")
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/users/quota")
async def users_quota_api(request: Request):
    u = require_user(request)
    if u.get("role") not in ("admin", "superadmin"):
        raise HTTPException(status_code=403)
    body = await request.json()
    STATE.setdefault("user_quotas_mb", {})[body.get("username")] = int(float(body.get("quota_gb") or 0) * 1024)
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
    if body.get("instance_name") and user.get("role") in ("admin", "superadmin"):
        STATE["config"]["instance_name"] = body["instance_name"].strip()
    if "brand_logo_url" in body and user.get("role") in ("admin", "superadmin"):
        STATE["config"]["brand_logo_url"] = (body["brand_logo_url"] or "").strip()
    if body.get("accent_color") and user.get("role") in ("admin", "superadmin"):
        STATE["config"]["accent_color"] = body["accent_color"].strip()
    if supabase:
        try:
            supabase.table("users").update({"display_name": body.get("display_name", user.get("display_name")), "pin": body.get("pin", user.get("pin", "1234"))}).eq("username", user["username"]).execute()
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
        raise HTTPException(status_code=403)
    STATE["config"]["setup_completed"] = False
    save_state(STATE, sync_hf=True)
    resp = JSONResponse({"ok": True})
    resp.delete_cookie("vg_session")
    return resp


@app.post("/api/ota/publish")
async def ota_publish_route(request: Request):
    user = require_user(request)
    if not (IS_MASTER_NODE or user.get("role") == "superadmin"):
        raise HTTPException(status_code=403)
    body = await request.json()
    ver = body.get("version", OTA_VERSION_DEFAULT)
    STATE["config"]["ota_version"] = ver
    STATE["config"]["ota_notes"] = body.get("changelog", "")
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
    order = {"id": f"ord_{uuid.uuid4().hex[:6]}", "node_id": NODE_ID, "requested_plan": body.get("requested_plan", "pro"), "status": "pending", "created_at": now_iso()}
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


def _verify_fleet(request: Request) -> None:
    if FLEET_SYNC_TOKEN and not hmac.compare_digest(request.headers.get("X-Fleet-Token", "").encode("utf-8"), FLEET_SYNC_TOKEN.encode("utf-8")):
        raise HTTPException(status_code=401)


def _resolve_render_owner_id() -> str:
    if RENDER_OWNER_ID:
        return RENDER_OWNER_ID
    if not RENDER_API_KEY:
        return ""
    try:
        req = urllib.request.Request("https://api.render.com/v1/owners?limit=5", headers={"Authorization": f"Bearer {RENDER_API_KEY}", "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            if isinstance(data, list) and data:
                return data[0].get("owner", {}).get("id", "")
    except Exception:
        pass
    return ""


def _provision_node_core(nid: str, instance_name: str, base_url: str, plan: str) -> Dict[str, Any]:
    clean_nid = re.sub(r"[^a-z0-9-]", "-", nid.strip().lower()).strip("-") or "novy-uzel"
    valid_plan = plan if plan in PLANS else "free"
    master_url = PUBLIC_URL or "https://vault-grid.onrender.com"
    env_vars = {
        "NODE_ID": clean_nid,
        "INSTANCE_NAME": instance_name or f"VaultGrid ({clean_nid})",
        "FLEET_MASTER_URL": master_url,
        "FLEET_SYNC_TOKEN": FLEET_SYNC_TOKEN,
        "SUPABASE_URL": SUPABASE_URL or "<tvuj_supabase_url>",
        "SUPABASE_KEY": SUPABASE_KEY or "<tvuj_supabase_key>",
        "HF_TOKEN": HF_TOKEN or "<tvuj_hf_token>",
        "HF_REPO_ID": HF_REPO_ID,
    }
    render_status = "Vygenerováno ENV pro ruční vložení na Render"
    final_url = base_url or f"https://vaultgrid-{clean_nid}.onrender.com"

    owner_id = _resolve_render_owner_id()
    clean_repo = RENDER_REPO_URL.strip().rstrip("/")
    if clean_repo.endswith(".git"):
        clean_repo = clean_repo[:-4]
    render_branch = os.getenv("RENDER_BRANCH", "").strip()

    if RENDER_API_KEY and owner_id and clean_repo:
        for runtime_key in ("runtime", "env"):
            service_details = {
                runtime_key: "python",
                "plan": "free",
                "envSpecificDetails": {
                    "buildCommand": "pip install -r requirements.txt",
                    "startCommand": "uvicorn main:app --host 0.0.0.0 --port $PORT",
                },
            }
            payload = {
                "type": "web_service",
                "name": f"vaultgrid-{clean_nid}",
                "ownerId": owner_id,
                "repo": clean_repo,
                "autoDeploy": "yes",
                "envVars": [{"key": k, "value": v} for k, v in env_vars.items()],
                "serviceDetails": service_details,
            }
            if render_branch:
                payload["branch"] = render_branch
            try:
                req = urllib.request.Request(
                    "https://api.render.com/v1/services",
                    data=json.dumps(payload).encode("utf-8"),
                    headers={"Authorization": f"Bearer {RENDER_API_KEY}", "Content-Type": "application/json", "Accept": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=20) as resp:
                    rd = json.loads(resp.read().decode("utf-8"))
                    svc = rd.get("service", rd)
                    final_url = svc.get("serviceDetails", {}).get("url") or final_url
                    render_status = f"Render Web Service automaticky vytvořen ({svc.get('id', 'OK')})"
                    break
            except urllib.error.HTTPError as he:
                err_body = he.read().decode("utf-8", errors="replace")
                render_status = f"Render API chyba ({he.code}): {err_body}"
                if he.code != 400:
                    break
            except Exception as exc:
                render_status = f"Render API chyba: {exc}"
                break

    node_obj = {
        "node_id": clean_nid, "instance_name": env_vars["INSTANCE_NAME"], "edition": DEFAULT_EDITION_TAG,
        "base_url": final_url, "plan": valid_plan, "quota_mb": PLANS[valid_plan]["quota_mb"],
        "modules": PLANS[valid_plan]["modules"], "status": "setup_pending", "version": APP_VERSION,
        "ota_version": STATE["config"].get("ota_version", OTA_VERSION_DEFAULT), "storage_used_mb": 0,
        "users_count": 0, "files_count": 0, "force_reset": False, "force_ota_sync": False, "last_seen": now_iso(),
    }
    STATE.setdefault("fleet_nodes", {})[clean_nid] = node_obj
    if supabase:
        try:
            supabase.table("fleet_nodes").upsert(node_obj, on_conflict="node_id").execute()
        except Exception:
            pass
    save_state(STATE, sync_hf=True)
    env_block = "\n".join(f"{k}={v}" for k, v in env_vars.items())
    return {"ok": True, "node_id": clean_nid, "base_url": final_url, "render_status": render_status, "env_block": env_block}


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
    body.update({"plan": directive["plan"], "quota_mb": directive["quota_mb"], "modules": directive["modules"], "force_reset": False, "force_ota_sync": False, "last_seen": now_iso()})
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
    return _provision_node_core(body.get("node_id") or "novy-uzel", body.get("instance_name") or "", body.get("base_url") or "", body.get("plan") or "free")


@app.post("/api/public/provision")
async def netlify_public_provision(request: Request):
    """Endpoint pro automatické zakládání serverů z prezentačního webu na Netlify."""
    if not IS_MASTER_NODE:
        raise HTTPException(status_code=403, detail="Pouze Master server")
    if NETLIFY_WEBHOOK_SECRET and not hmac.compare_digest(request.headers.get("X-Netlify-Secret", "").encode("utf-8"), NETLIFY_WEBHOOK_SECRET.encode("utf-8")):
        raise HTTPException(status_code=401, detail="Neplatný X-Netlify-Secret")
    body = await request.json()
    return _provision_node_core(body.get("node_id") or f"web-{uuid.uuid4().hex[:5]}", body.get("instance_name") or "", body.get("base_url") or "", body.get("plan") or "free")


@app.post("/api/public/provision")
async def netlify_public_provision(request: Request):
    """Endpoint pro automatické zakládání serverů z prezentačního webu na Netlify."""
    if not IS_MASTER_NODE:
        raise HTTPException(status_code=403, detail="Pouze Master server")
    if NETLIFY_WEBHOOK_SECRET and not hmac.compare_digest(
        request.headers.get("X-Netlify-Secret", "").encode("utf-8"),
        NETLIFY_WEBHOOK_SECRET.encode("utf-8"),
    ):
        raise HTTPException(status_code=401, detail="Neplatný X-Netlify-Secret")
    body = await request.json()
    res = _provision_node_core(
        body.get("node_id") or f"web-{uuid.uuid4().hex[:5]}",
        body.get("instance_name") or "",
        body.get("base_url") or "",
        body.get("plan") or "free",
    )
    return {
        "ok": True,
        "node_id": res["node_id"],
        "base_url": res["base_url"],
        "render_status": res["render_status"],
    }

@app.post("/api/fleet/nodes/delete")
async def fleet_node_del(request: Request):
    u = require_user(request)
    if not (IS_MASTER_NODE or u.get("role") == "superadmin"):
        raise HTTPException(status_code=403)
    nid = ((await request.json()).get("node_id") or "").strip().lower()
    if not nid or nid == "master":
        raise HTTPException(status_code=400, detail="Master uzel nelze smazat")
    STATE.get("fleet_nodes", {}).pop(nid, None)
    if supabase:
        try:
            supabase.table("fleet_nodes").delete().eq("node_id", nid).execute()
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
    oid = body.get("order_id")
    STATE["fleet_orders"] = [o for o in STATE.get("fleet_orders", []) if o.get("id") != oid]
    if supabase and oid:
        try:
            supabase.table("fleet_orders").update({"status": "approved", "resolved_at": now_iso()}).eq("id", oid).execute()
        except Exception:
            pass
    nid, plan = body.get("node_id"), body.get("plan", "pro")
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


# ==============================================================================
# 13. MODULÁRNÍ ROZŠÍŘENÍ (PLNÝ AUTO-DISCOVERY LOADER PRO APP/*.PY)
# ==============================================================================
import pkgutil
import importlib

MODULE_STATUS: Dict[str, str] = {}

_APP_CTX = {
    "STATE": STATE,
    "STATE_LOCK": STATE_LOCK,
    "PLANS": PLANS,
    "NODE_ID": NODE_ID,
    "IS_MASTER_NODE": IS_MASTER_NODE,
    "PUBLIC_URL": PUBLIC_URL,
    "APP_VERSION": APP_VERSION,
    "save_state": save_state,
    "add_audit": add_audit,
    "now_iso": now_iso,
    "require_user": require_user,
    "current_user": current_user,
    "verify_session": verify_session,
    "resolve_api_token": resolve_api_token,
    "_provision_node_core": _provision_node_core,
    "_ensure_folder_path": _ensure_folder_path,
    "_upload_blob_with_raid1": _upload_blob_with_raid1,
    "_read_item_bytes": _read_item_bytes,
    "_folder_path_str": _folder_path_str,
    "is_folder_raid1": is_folder_raid1,
    "index_item_for_ai": index_item_for_ai,
    "supabase": supabase,
    "hf_api": hf_api,
}

for _finder, _mod_name, _ispkg in sorted(pkgutil.iter_modules(["app"]), key=lambda x: x[1]):
    if _mod_name.startswith("_"):
        continue
    try:
        _mod = importlib.import_module(f"app.{_mod_name}")
        for _attr in dir(_mod):
            if _attr.startswith("register_") and callable(getattr(_mod, _attr)):
                _res = getattr(_mod, _attr)(app, _APP_CTX)
                if _mod_name == "realtime":
                    WS_HUB = _res
                MODULE_STATUS[_mod_name] = "OK"
    except Exception as _exc:
        MODULE_STATUS[_mod_name] = f"ERROR: {_exc}"
        print(f"[VaultGrid Module {_mod_name}] {_exc}")


@app.get("/api/modules/status")
def api_modules_status():
    return {"node_id": NODE_ID, "modules": MODULE_STATUS}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
