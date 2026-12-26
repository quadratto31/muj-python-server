import os
import io
import re
import json
import uuid
import time
import hmac
import html
import base64
import secrets
import hashlib
import mimetypes
import threading
import urllib.request
import pkgutil
import importlib
from datetime import datetime, date, timezone
from typing import Optional, Dict, Any, List

from fastapi import FastAPI, Request, Response, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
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

APP_VERSION = "32.0.0-CORE-HARDENED"
OTA_VERSION_DEFAULT = "32.0.0-core"
NODE_ID = os.getenv("NODE_ID", "master").strip().lower() or "master"
IS_MASTER_NODE = (NODE_ID == "master")

# Persistentní adresář: /data (Docker Compose), jinak /tmp
_default_data = "/data" if (os.path.isdir("/data") and os.access("/data", os.W_OK)) else "/tmp"
DATA_DIR = os.getenv("DATA_DIR", _default_data).strip() or "/tmp"
LOCAL_STATE_FILE = os.path.join(DATA_DIR, f"vaultgrid_state_{NODE_ID}.json")
LOCAL_BLOB_DIR = os.path.join(DATA_DIR, f"vaultgrid_blobs_{NODE_ID}")
SESSION_SECRET_FILE = os.path.join(DATA_DIR, f".vg_secret_{NODE_ID}")
os.makedirs(LOCAL_BLOB_DIR, exist_ok=True)


def _load_or_create_secret() -> str:
    env_tok = os.getenv("FLEET_SYNC_TOKEN", "").strip()
    if env_tok and env_tok != "vaultgrid-apex-platinum-sync":
        return env_tok
    if os.path.exists(SESSION_SECRET_FILE):
        try:
            with open(SESSION_SECRET_FILE, "r", encoding="utf-8") as f:
                val = f.read().strip()
                if len(val) >= 32:
                    return val
        except Exception:
            pass
    val = secrets.token_hex(32)
    try:
        with open(SESSION_SECRET_FILE, "w", encoding="utf-8") as f:
            f.write(val)
        os.chmod(SESSION_SECRET_FILE, 0o600)
    except Exception:
        pass
    print("[SECURITY] FLEET_SYNC_TOKEN nebyl nastaven — vygenerován náhodný per-node secret.")
    return val


DEFAULT_INSTANCE_NAME = os.getenv(
    "INSTANCE_NAME",
    "VaultGrid OS" if IS_MASTER_NODE else f"VaultGrid ({NODE_ID})",
).strip()
DEFAULT_EDITION_TAG = os.getenv(
    "EDITION_TAG",
    "Core Hardened" if IS_MASTER_NODE else "by VaultGrid",
).strip()
PUBLIC_URL = os.getenv("RENDER_EXTERNAL_URL", os.getenv("PUBLIC_URL", os.getenv("NODE_URL", ""))).strip().rstrip("/")
FLEET_MASTER_URL = os.getenv("FLEET_MASTER_URL", "").strip().rstrip("/")
FLEET_SYNC_TOKEN = _load_or_create_secret()

MASTER_ADMIN_USER = os.getenv("ADMIN_USER", "admin").strip()
MASTER_ADMIN_PASS = os.getenv("ADMIN_PASS", "").strip()
if not MASTER_ADMIN_PASS:
    MASTER_ADMIN_PASS = "admin123"
    print("[SECURITY WARNING] ADMIN_PASS není nastaven v env! Okamžitě ho změň pro produkci.")

HF_TOKEN = os.getenv("HF_TOKEN", "").strip()
HF_REPO_ID = os.getenv("HF_REPO_ID", "31quadratto/nxt-link-storage").strip()
HF_REPO_TYPE = os.getenv("HF_REPO_TYPE", "dataset").strip()
HF_STORAGE_POOL = [r.strip() for r in os.getenv("HF_STORAGE_POOL", HF_REPO_ID).split(",") if r.strip()] or [HF_REPO_ID]

SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip()
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "").strip()
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "").strip()

MAX_DIRECT_UPLOAD_BYTES = int(os.getenv("MAX_DIRECT_UPLOAD_MB", "100")) * 1024 * 1024
SESSION_TTL_SECONDS = 86400 * 7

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

STATE_LOCK = threading.RLock()
PLANS: Dict[str, Dict[str, Any]] = {
    "free": {"id": "free", "name": "Starter Free", "quota_mb": 2048, "max_users": 10, "price_label": "0 Kč", "modules": ["vfs", "code_studio", "webrtc", "delta"]},
    "pro": {"id": "pro", "name": "Pro Workstation", "quota_mb": 51200, "max_users": 50, "price_label": "0 Kč (Self-Hosted)", "modules": ["vfs", "code_studio", "webrtc", "delta", "vaultcrypt", "webdav", "2fa"]},
    "enterprise": {"id": "enterprise", "name": "Enterprise Core", "quota_mb": 2097152, "max_users": 999999, "price_label": "Self-Hosted / Custom", "modules": ["vfs", "code_studio", "webrtc", "delta", "vaultcrypt", "webdav", "raid1", "worm_shield", "rest_api", "2fa", "fleet_control"]},
}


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


# ==============================================================================
# KRYPTOGRAFIE (PBKDF2-HMAC-SHA256 + ZPĚTNÁ KOMPATIBILITA)
# ==============================================================================
def hash_password(raw: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", raw.encode("utf-8"), salt.encode("utf-8"), 200_000)
    return f"pbkdf2_sha256${salt}${dk.hex()}"


def sha256_plain(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def sha256_salted(raw: str) -> str:
    return hashlib.sha256(f"vg_salt_{NODE_ID}:{raw}".encode("utf-8")).hexdigest()


def check_password_match(raw: str, stored: str) -> bool:
    if not stored:
        return False
    s = str(stored).strip()
    if s.startswith("pbkdf2_sha256$"):
        parts = s.split("$")
        if len(parts) == 3:
            dk = hashlib.pbkdf2_hmac("sha256", raw.encode("utf-8"), parts[1].encode("utf-8"), 200_000)
            return hmac.compare_digest(dk.hex().encode("utf-8"), parts[2].encode("utf-8"))
        return False
    s_b = s.encode("utf-8")
    return (
        hmac.compare_digest(s_b, raw.encode("utf-8"))
        or hmac.compare_digest(s_b, sha256_plain(raw).encode("utf-8"))
        or hmac.compare_digest(s_b, sha256_salted(raw).encode("utf-8"))
    )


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


# ==============================================================================
# PODEPSANÉ SESSION COOKIES (S EXPIRACÍ A PLNÝM HMAC-SHA256)
# ==============================================================================
def sign_session(username: str, role: str) -> str:
    payload = f"{NODE_ID}|{username}|{role}|{int(time.time())}"
    sig = hmac.new(FLEET_SYNC_TOKEN.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{payload}|{sig}"


def verify_session(token: Optional[str]) -> Optional[Dict[str, str]]:
    if not token:
        return None
    parts = token.split("|")
    if len(parts) != 5:
        return None
    n_id, user, role, ts_str, sig = parts
    if n_id != NODE_ID:
        return None
    try:
        issued = int(ts_str)
    except ValueError:
        return None
    if issued <= 0 or (time.time() - issued) > SESSION_TTL_SECONDS or (issued - time.time()) > 300:
        return None
    expected = hmac.new(
        FLEET_SYNC_TOKEN.encode("utf-8"),
        f"{n_id}|{user}|{role}|{ts_str}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(sig.encode("utf-8"), expected.encode("utf-8")):
        return None
    return {"node_id": n_id, "username": user, "role": role}


# ==============================================================================
# SPRÁVA STAVU A ATOMICKÝ ZÁPIS
# ==============================================================================
def _hf_state_path() -> str:
    return f"tenants/{NODE_ID}/system_state.json"


def default_seed_files() -> List[Dict[str, Any]]:
    return [
        {"id": "fld_docs", "name": "Dokumenty & Projekty", "type": "folder", "parent_id": None, "locked": False, "encrypted": False, "trashed": False, "acl": "team", "allowed_users": [], "tags": ["prace"], "share_token": "", "size_bytes": 0, "versions": [], "created_at": now_iso(), "updated_at": now_iso()},
        {"id": "fld_media", "name": "Média & Filmy", "type": "folder", "parent_id": None, "locked": False, "encrypted": False, "trashed": False, "acl": "team", "allowed_users": [], "tags": ["media"], "share_token": "", "size_bytes": 0, "versions": [], "created_at": now_iso(), "updated_at": now_iso()},
    ]


def default_pools() -> List[Dict[str, Any]]:
    return [
        {"id": f"pool_{i+1}", "repo_id": repo, "label": f"Cloud Pool 0{i+1}", "quota_gb": 300, "is_active_write": (i == 0)}
        for i, repo in enumerate(HF_STORAGE_POOL)
    ]


def default_state() -> Dict[str, Any]:
    plan = "enterprise" if IS_MASTER_NODE else "free"
    return {
        "config": {
            "node_id": NODE_ID, "is_master": IS_MASTER_NODE,
            "setup_completed": True if IS_MASTER_NODE else False,
            "instance_name": DEFAULT_INSTANCE_NAME, "edition_tag": DEFAULT_EDITION_TAG,
            "brand_logo_url": "", "accent_color": "#38bdf8", "language": "cs", "theme": "dark",
            "plan": plan, "quota_mb": PLANS[plan]["quota_mb"], "modules": PLANS[plan]["modules"],
            "fleet_master_url": FLEET_MASTER_URL, "ota_version": OTA_VERSION_DEFAULT, "created_at": now_iso(),
        },
        "local_users": [], "user_quotas_mb": {}, "files": default_seed_files(),
        "storage_pools": default_pools(), "raid1_folders": [], "vault_drops": [],
        "backup_profiles": [], "backup_snapshots": [], "vault_rules": [], "api_tokens": [],
        "leecher_logs": [], "watch_progress": {}, "ai_index": {}, "school_assignments": [],
        "docs_notes": [], "chat_messages": [],
        "audit_logs": [{"id": "log_1", "actor": "system", "level": "INFO", "action": "BOOT", "detail": f"Start {APP_VERSION}", "at": now_iso()}],
        "fleet_nodes": {}, "fleet_orders": [], "fleet_errors": [],
    }


def _hydrate_state(data: Dict[str, Any]) -> Dict[str, Any]:
    data.setdefault("config", {})
    data["config"]["node_id"] = NODE_ID
    data["config"]["is_master"] = IS_MASTER_NODE
    if IS_MASTER_NODE:
        data["config"]["setup_completed"] = True
        data["config"]["plan"] = "enterprise"
        data["config"]["quota_mb"] = PLANS["enterprise"]["quota_mb"]
        data["config"]["modules"] = PLANS["enterprise"]["modules"]
    if not data.get("storage_pools"):
        data["storage_pools"] = default_pools()
    for k, v in (
        ("local_users", []), ("user_quotas_mb", {}), ("files", []), ("raid1_folders", []),
        ("vault_drops", []), ("backup_profiles", []), ("backup_snapshots", []),
        ("vault_rules", []), ("api_tokens", []), ("leecher_logs", []),
        ("watch_progress", {}), ("ai_index", {}), ("school_assignments", []),
        ("docs_notes", []), ("chat_messages", []), ("audit_logs", []),
        ("fleet_nodes", {}), ("fleet_orders", []), ("fleet_errors", []),
    ):
        data.setdefault(k, v)
    return data


def _atomic_write_json(path: str, payload: Dict[str, Any]) -> None:
    tmp_path = f"{path}.{uuid.uuid4().hex}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2, default=_json_default)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp_path, path)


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
                    _atomic_write_json(LOCAL_STATE_FILE, hydrated)
                    return hydrated
        except Exception:
            pass
    st = default_state()
    save_state(st, sync_hf=bool(hf_api))
    return st


def _sync_vfs_to_supabase(files: List[Dict[str, Any]]) -> None:
    if not supabase or not files:
        return
    rows = [
        {
            "id": f["id"], "node_id": NODE_ID, "name": f["name"], "type": f["type"],
            "mime": f.get("mime", "application/octet-stream"), "parent_id": f.get("parent_id"),
            "slug": f.get("slug", ""), "acl": f.get("acl", "private"),
            "allowed_users": f.get("allowed_users", []), "share_token": f.get("share_token", ""),
            "locked": bool(f.get("locked", False)), "encrypted": bool(f.get("encrypted", False)),
            "trashed": bool(f.get("trashed", False)), "size_bytes": int(f.get("size_bytes", 0)),
            "hf_repo": f.get("hf_repo", ""), "hf_path": f.get("hf_path", ""),
            "updated_at": f.get("updated_at", now_iso()),
        }
        for f in files
    ]
    try:
        supabase.table("vfs_items").upsert(rows, on_conflict="id").execute()
    except Exception:
        pass


def save_state(state: Dict[str, Any], sync_hf: bool = True) -> None:
    with STATE_LOCK:
        _hydrate_state(state)
        try:
            _atomic_write_json(LOCAL_STATE_FILE, state)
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
# UŽIVATELÉ (MULTI-TENANT IZOLACE PODLE NODE_ID)
# ==============================================================================
def _normalize_user_row(r: Dict[str, Any], table_name: str) -> Optional[Dict[str, Any]]:
    uname = str(r.get("username") or r.get("email") or r.get("login") or "").strip()
    if not uname:
        return None
    raw_role = str(r.get("role") or "").strip().lower()
    if IS_MASTER_NODE and uname.lower() == MASTER_ADMIN_USER.lower():
        role = "superadmin"
    elif raw_role in ("superadmin", "admin", "editor", "member", "teacher", "student"):
        role = raw_role if (IS_MASTER_NODE or raw_role != "superadmin") else "admin"
    else:
        role = "member"
    return {
        "id": str(r.get("id") or uuid.uuid4().hex[:8]),
        "username": uname,
        "display_name": str(r.get("display_name") or r.get("full_name") or r.get("name") or uname),
        "email": str(r.get("email") or f"{uname}@{NODE_ID}.vaultgrid"),
        "password_hash": str(r.get("password_hash") or r.get("password") or ""),
        "role": role,
        "pin": str(r.get("pin") or "1234"),
        "language": str(r.get("language") or "cs"),
        "theme": str(r.get("theme") or "dark"),
        "node_id": str(r.get("node_id") or NODE_ID).strip().lower(),
        "source": f"supabase:{table_name}",
        "created_at": str(r.get("created_at") or now_iso()),
    }


def sb_list_users() -> List[Dict[str, Any]]:
    users: List[Dict[str, Any]] = []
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
                    norm = _normalize_user_row(r, table_name)
                    if norm and not any(u["username"].lower() == norm["username"].lower() for u in users):
                        users.append(norm)
            except Exception:
                continue
    for lu in STATE.get("local_users", []):
        if str(lu.get("node_id") or NODE_ID).strip().lower() != NODE_ID:
            continue
        if not any(u["username"].lower() == lu["username"].lower() for u in users):
            users.append({**lu, "source": "node_local"})
    if IS_MASTER_NODE and not any(u["username"].lower() == MASTER_ADMIN_USER.lower() for u in users):
        users.insert(0, {
            "id": "u_master_root", "username": MASTER_ADMIN_USER, "display_name": "SuperAdmin Root",
            "email": "root@vaultgrid.local", "password_hash": hash_password(MASTER_ADMIN_PASS),
            "role": "superadmin", "pin": "1234", "language": "cs", "theme": "dark",
            "node_id": "master", "source": "master_env", "created_at": now_iso(),
        })
    return users


def sb_authenticate(username_or_email: str, password: str) -> Optional[Dict[str, Any]]:
    ident = username_or_email.strip().lower()
    if not ident:
        return None
    if IS_MASTER_NODE and ident == MASTER_ADMIN_USER.lower():
        if hmac.compare_digest(password.encode("utf-8"), MASTER_ADMIN_PASS.encode("utf-8")):
            return next((u for u in sb_list_users() if u["username"].lower() == ident), None)
    for u in sb_list_users():
        if ident in (u["username"].lower(), u.get("email", "").lower()):
            if check_password_match(password, u.get("password_hash", "")):
                return u
    return None


def sb_create_user(username: str, display_name: str, password: str, role: str = "member", email: str = "", pin: str = "1234") -> Dict[str, Any]:
    clean_role = role if role in ("admin", "editor", "member", "teacher", "student") else "member"
    if IS_MASTER_NODE and role == "superadmin":
        clean_role = "superadmin"
    record = {
        "username": username, "display_name": display_name,
        "email": email.strip() or f"{username}@{NODE_ID}.vaultgrid",
        "password_hash": hash_password(password), "role": clean_role, "pin": pin,
        "language": STATE["config"].get("language", "cs"),
        "theme": STATE["config"].get("theme", "dark"),
        "node_id": NODE_ID, "created_at": now_iso(),
    }
    inserted = False
    if supabase:
        try:
            supabase.table("users").upsert(record, on_conflict="node_id,username").execute()
            inserted = True
        except Exception:
            pass
    user_obj = {"id": f"u_{uuid.uuid4().hex[:8]}", **record, "source": "supabase:users" if inserted else "node_local"}
    with STATE_LOCK:
        STATE["local_users"] = [u for u in STATE.get("local_users", []) if u["username"].lower() != username.lower()]
        STATE["local_users"].append(user_obj)
    save_state(STATE, sync_hf=True)
    return user_obj


# ==============================================================================
# VFS POMOCNÉ FUNKCE
# ==============================================================================
def get_active_write_repo() -> str:
    pools = STATE.get("storage_pools") or default_pools()
    return next((p["repo_id"] for p in pools if p.get("is_active_write")), pools[0]["repo_id"])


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
    return folder_id in set(STATE.get("raid1_folders", []))


def _upload_blob_with_raid1(local_path: str, fid: str, safe_name: str, raid1: bool = False) -> Dict[str, str]:
    res = {"hf_repo": "", "hf_path": "", "mirror_repo": "", "mirror_path": ""}
    if hf_api:
        repo_target = get_active_write_repo()
        hf_path = f"tenants/{NODE_ID}/files/{fid}_{safe_name}"
        try:
            hf_api.upload_file(path_or_fileobj=local_path, path_in_repo=hf_path, repo_id=repo_target, repo_type=HF_REPO_TYPE, commit_message=f"Upload {safe_name}")
            res["hf_repo"] = repo_target
            res["hf_path"] = hf_path
        except Exception:
            pass
    return res


def index_item_for_ai(item: Dict[str, Any], raw_bytes: Optional[bytes] = None) -> None:
    if item.get("type") != "file" or item.get("encrypted"):
        return
    ext = item.get("name", "").rsplit(".", 1)[-1].lower() if "." in item.get("name", "") else ""
    text = str(item.get("inline_content") or "")
    if not text and raw_bytes is not None:
        if ext in EDITABLE_EXTENSIONS:
            text = raw_bytes.decode("utf-8", errors="ignore")
        elif ext == "pdf" and PYPDF_AVAILABLE:
            try:
                text = "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(raw_bytes)).pages[:15])
            except Exception:
                pass
    if text:
        STATE.setdefault("ai_index", {})[item["id"]] = {"name": item["name"], "snippet": text[:4000], "indexed_at": now_iso()}


def add_audit(actor: str, action: str, level: str = "INFO", detail: str = "") -> None:
    with STATE_LOCK:
        STATE.setdefault("audit_logs", []).insert(0, {"id": f"log_{uuid.uuid4().hex[:6]}", "actor": actor, "level": level, "action": action, "detail": detail or action, "at": now_iso()})
        STATE["audit_logs"] = STATE["audit_logs"][:200]
    if WEBHOOK_URL and level in ("WARN", "ALERT"):
        try:
            req = urllib.request.Request(WEBHOOK_URL, data=json.dumps({"content": f"[{NODE_ID} {level}] {actor} | {action}: {detail}"}).encode("utf-8"), headers={"Content-Type": "application/json"})
            urllib.request.urlopen(req, timeout=3)
        except Exception:
            pass


def get_storage_used_bytes() -> int:
    return sum(int(f.get("size_bytes", 0)) for f in STATE.get("files", []) if f.get("type") == "file" and not f.get("trashed"))


# ==============================================================================
# FASTAPI APP & MIDDLEWARE
# ==============================================================================
app = FastAPI(title=f"VaultGrid OS {APP_VERSION}", version=APP_VERSION)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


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
    match = next((t for t in STATE.get("api_tokens", []) if hmac.compare_digest(str(t.get("token", "")).encode("utf-8"), tok.encode("utf-8"))), None)
    return match.get("owner") if match else None


def can_access_item(user: Dict[str, Any], item: Dict[str, Any]) -> bool:
    if user.get("role") in ("superadmin", "admin", "teacher"):
        return True
    if item.get("acl", "private") in ("public", "team"):
        return True
    allowed = [x.lower() for x in item.get("allowed_users", [])]
    return user.get("username", "").lower() in allowed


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


def _stream_file_item(item: Dict[str, Any], range_header: Optional[str] = None) -> Response:
    data = _read_item_bytes(item)
    mime = item.get("mime", "application/octet-stream")
    total = len(data)
    if range_header and range_header.startswith("bytes=") and total > 0:
        try:
            s_str, e_str = range_header.replace("bytes=", "", 1).split(",")[0].strip().split("-", 1)
            start = max(0, min(int(s_str) if s_str else 0, total - 1))
            end = max(start, min(int(e_str) if e_str else total - 1, total - 1))
            chunk = data[start:end + 1]
            return Response(content=chunk, status_code=206, media_type=mime, headers={"Content-Range": f"bytes {start}-{end}/{total}", "Accept-Ranges": "bytes", "Content-Length": str(len(chunk))})
        except Exception:
            pass
    return Response(content=data, status_code=200, media_type=mime, headers={"Accept-Ranges": "bytes", "Content-Length": str(total)})


def build_bootstrap(user: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "config": STATE["config"],
        "user": {k: v for k, v in user.items() if k not in ("password_hash", "totp_secret")},
        "supabase_connected": bool(supabase),
        "hf_connected": bool(hf_api),
        "hf_repo": HF_STORAGE_POOL[0],
        "storage_used_bytes": get_storage_used_bytes(),
        "plans": PLANS,
        "files": [f for f in STATE.get("files", []) if can_access_item(user, f)],
        "storage_pools": [{k: v for k, v in p.items() if k != "token"} for p in STATE.get("storage_pools", [])],
        "users": [{k: v for k, v in usr.items() if k != "password_hash"} for usr in sb_list_users()],
        "audit_logs": STATE.get("audit_logs", [])[:40],
        "fleet_nodes": STATE.get("fleet_nodes", {}),
    }


@app.get("/api/files/raw/{file_id}")
@app.get("/api/files/download/{file_id}")
def raw_file_route(file_id: str, request: Request, token: str = ""):
    item = next((f for f in STATE["files"] if f["id"] == file_id and f["type"] == "file"), None)
    if not item:
        raise HTTPException(status_code=404, detail="Soubor nenalezen")
    if item.get("is_delta"):
        return RedirectResponse(url=f"/api/delta/stream/{file_id}", status_code=302)
    is_public = item.get("acl") == "public"
    valid_share = bool(token and item.get("share_token") and hmac.compare_digest(token.encode("utf-8"), str(item["share_token"]).encode("utf-8")))
    if not (is_public or valid_share):
        u = require_user(request)
        if not can_access_item(u, item):
            raise HTTPException(status_code=403, detail="Přístup odepřen")
    return _stream_file_item(item, range_header=request.headers.get("Range"))


@app.post("/api/files/upload")
async def vfs_upload(request: Request, file: UploadFile = File(...), parent_id: Optional[str] = Form(None), encrypt_pass: Optional[str] = Form(None)):
    u = require_user(request)
    safe_name = re.sub(r"[^a-zA-Z0-9._áčďéěíňóřšťúůýžÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ -]", "_", os.path.basename(file.filename or "file.bin"))
    fid = f"file_{uuid.uuid4().hex[:8]}"
    local_path = os.path.join(LOCAL_BLOB_DIR, f"{fid}_{safe_name}")
    written = 0

    try:
        with open(local_path, "wb") as fp:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                written += len(chunk)
                if written > MAX_DIRECT_UPLOAD_BYTES:
                    raise HTTPException(status_code=413, detail="Soubor přesahuje limit přímého uploadu — použij /delta (4 MB bloky).")
                fp.write(chunk)
    except Exception:
        if os.path.exists(local_path):
            os.remove(local_path)
        raise

    is_vc = False
    if encrypt_pass and encrypt_pass.strip():
        with open(local_path, "rb") as fp:
            enc = vaultcrypt_encrypt(fp.read(), encrypt_pass.strip())
        safe_name += ".vgenc"
        enc_path = os.path.join(LOCAL_BLOB_DIR, f"{fid}_{safe_name}")
        with open(enc_path, "wb") as fp:
            fp.write(enc)
        os.remove(local_path)
        local_path = enc_path
        written = len(enc)
        is_vc = True

    hf_info = _upload_blob_with_raid1(local_path, fid, safe_name, raid1=is_folder_raid1(parent_id))
    item = {
        "id": fid, "name": safe_name, "type": "file",
        "mime": file.content_type or mimetypes.guess_type(safe_name)[0] or "application/octet-stream",
        "parent_id": parent_id, "slug": re.sub(r"[^a-z0-9-]+", "-", safe_name.lower().rsplit(".", 1)[0]).strip("-") or fid,
        "locked": False, "encrypted": is_vc, "trashed": False, "acl": "private",
        "allowed_users": [], "tags": [], "share_token": uuid.uuid4().hex[:10],
        "size_bytes": written, "hf_repo": hf_info["hf_repo"], "hf_path": hf_info["hf_path"],
        "local_path": local_path, "versions": [], "created_at": now_iso(), "updated_at": now_iso(),
    }
    with STATE_LOCK:
        STATE["files"].append(item)
    add_audit(u["username"], "UPLOAD", "INFO", f"Nahrán '{safe_name}' ({written} B)")
    save_state(STATE, sync_hf=True)
    return {"ok": True, "id": fid}


@app.post("/api/auth/login")
async def auth_login_api(request: Request):
    body = await request.json()
    matched = sb_authenticate(str(body.get("username") or ""), str(body.get("password") or ""))
    if not matched:
        raise HTTPException(status_code=401, detail="Neplatné přihlašovací údaje")
    is_https = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
    add_audit(matched["username"], "LOGIN_OK", "INFO", "Přihlášení úspěšné")
    resp = JSONResponse({"ok": True})
    resp.set_cookie("vg_session", sign_session(matched["username"], matched["role"]), httponly=True, secure=is_https, samesite="lax", max_age=SESSION_TTL_SECONDS)
    return resp


@app.post("/api/auth/logout")
def auth_logout_api():
    resp = JSONResponse({"ok": True})
    resp.delete_cookie("vg_session")
    return resp


@app.get("/api/bootstrap")
def bootstrap_route(request: Request):
    return build_bootstrap(require_user(request))


@app.get("/", response_class=HTMLResponse)
def index_route(request: Request):
    if not current_user(request):
        return HTMLResponse("""<!DOCTYPE html><html><head><meta charset="UTF-8"><title>VaultGrid Login</title><style>body{margin:0;background:#05070b;color:#fff;display:grid;place-items:center;min-height:100vh;font-family:sans-serif;}form{background:#0d111a;border:1px solid rgba(255,255,255,0.1);border-radius:14px;padding:32px;width:320px;}input{width:100%;box-sizing:border-box;padding:10px;margin-bottom:12px;background:#05070b;border:1px solid #334155;border-radius:8px;color:#fff;}button{width:100%;padding:10px;background:#38bdf8;border:none;border-radius:8px;font-weight:700;cursor:pointer;}</style></head><body><form onsubmit="event.preventDefault();fetch('/api/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username:u.value,password:p.value})}).then(r=>r.ok?location.reload():alert('Chyba'))"><h3>VaultGrid OS</h3><input id="u" placeholder="admin" required><input id="p" type="password" placeholder="Heslo" required><button type="submit">Přihlásit se</button></form></body></html>""")
    return HTMLResponse("<h2>VaultGrid OS Ready</h2><a href='/rtc-pc'>WebRTC</a> | <a href='/delta'>Delta Sync</a>")


# ==============================================================================
# AUTO-DISCOVERY LOADER PRO APP/*.PY
# ==============================================================================
MODULE_STATUS: Dict[str, str] = {}
_APP_CTX = {
    "STATE": STATE, "STATE_LOCK": STATE_LOCK, "PLANS": PLANS,
    "NODE_ID": NODE_ID, "IS_MASTER_NODE": IS_MASTER_NODE,
    "PUBLIC_URL": PUBLIC_URL, "APP_VERSION": APP_VERSION,
    "save_state": save_state, "add_audit": add_audit, "now_iso": now_iso,
    "require_user": require_user, "current_user": current_user,
    "verify_session": verify_session, "resolve_api_token": resolve_api_token,
    "_ensure_folder_path": _ensure_folder_path,
    "_upload_blob_with_raid1": _upload_blob_with_raid1,
    "_read_item_bytes": _read_item_bytes,
    "_folder_path_str": _folder_path_str,
    "is_folder_raid1": is_folder_raid1,
    "index_item_for_ai": index_item_for_ai,
    "supabase": supabase, "hf_api": hf_api,
}

for _finder, _mod_name, _ispkg in sorted(pkgutil.iter_modules(["app"]), key=lambda x: x[1]):
    if _mod_name.startswith("_"):
        continue
    try:
        _mod = importlib.import_module(f"app.{_mod_name}")
        for _attr in dir(_mod):
            if _attr.startswith("register_") and callable(getattr(_mod, _attr)):
                getattr(_mod, _attr)(app, _APP_CTX)
                MODULE_STATUS[_mod_name] = "OK"
    except Exception as _exc:
        MODULE_STATUS[_mod_name] = f"ERROR: {_exc}"
        print(f"[VaultGrid Module {_mod_name}] {_exc}")


@app.get("/api/modules/status")
def api_modules_status():
    return {"node_id": NODE_ID, "version": APP_VERSION, "modules": MODULE_STATUS}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
