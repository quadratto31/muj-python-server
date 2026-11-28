import os
import json
import uuid
import time
import hmac
import html
import hashlib
import mimetypes
import urllib.request
import urllib.error
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List

from fastapi import FastAPI, Request, Response, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, StreamingResponse

# Volitelné knihovny (pokud chybí, systém běží dál přes lokální + HF úložiště bez pádu)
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
APP_VERSION = "26.0.0-APEX-UNIFI"
NODE_ID = os.getenv("NODE_ID", "master").strip().lower() or "master"
IS_MASTER_NODE = (NODE_ID == "master")

DEFAULT_INSTANCE_NAME = os.getenv("INSTANCE_NAME", "VaultGrid Cloud" if IS_MASTER_NODE else f"VaultGrid ({NODE_ID})").strip()
DEFAULT_EDITION_TAG = os.getenv("EDITION_TAG", "APEX Enterprise" if IS_MASTER_NODE else "by VaultGrid").strip()
PUBLIC_URL = os.getenv("RENDER_EXTERNAL_URL", os.getenv("NODE_URL", "")).strip().rstrip("/")
FLEET_MASTER_URL = os.getenv("FLEET_MASTER_URL", "").strip().rstrip("/")
FLEET_SYNC_TOKEN = os.getenv("FLEET_SYNC_TOKEN", "vaultgrid-default-sync-key").strip()

# Master SuperAdmin účet (vždy dostupný na masteru pro nouzovou správu)
MASTER_ADMIN_USER = os.getenv("ADMIN_USER", "admin").strip()
MASTER_ADMIN_PASS = os.getenv("ADMIN_PASS", "admin123").strip()

# Hugging Face Storage Pool (oddělené složky tenants/{NODE_ID}/)
HF_TOKEN = os.getenv("HF_TOKEN", "").strip()
HF_REPO_ID = os.getenv("HF_REPO_ID", "31quadratto/nxt-link-storage").strip()
HF_REPO_TYPE = os.getenv("HF_REPO_TYPE", "dataset").strip()
HF_STORAGE_POOL = [
    r.strip() for r in os.getenv("HF_STORAGE_POOL", HF_REPO_ID).split(",") if r.strip()
]
if not HF_STORAGE_POOL:
    HF_STORAGE_POOL = [HF_REPO_ID]

# Supabase (volitelné zrcadlení metadat)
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
# 2. DEFINICE TARIFŮ & KVÓT
# ==============================================================================
PLANS: Dict[str, Dict[str, Any]] = {
    "free": {
        "id": "free",
        "name": "Free Starter",
        "quota_mb": 1024,
        "max_users": 5,
        "price_label": "0 Kč / měs.",
        "modules": ["pocket", "code_studio", "live_html"],
    },
    "pro": {
        "id": "pro",
        "name": "Pro Creator",
        "quota_mb": 25600,
        "max_users": 25,
        "price_label": "199 Kč / měs.",
        "modules": ["pocket", "code_studio", "live_html", "vault_pin", "webdav"],
    },
    "business": {
        "id": "business",
        "name": "Business Team",
        "quota_mb": 102400,
        "max_users": 100,
        "price_label": "599 Kč / měs.",
        "modules": ["pocket", "code_studio", "live_html", "vault_pin", "webdav", "rbac_roles"],
    },
    "nxt_school": {
        "id": "nxt_school",
        "name": "NXT School Edition",
        "quota_mb": 256000,
        "max_users": 500,
        "price_label": "Školní licence",
        "modules": ["pocket", "code_studio", "live_html", "vault_pin", "webdav", "rbac_roles", "nxt_school"],
    },
    "enterprise": {
        "id": "enterprise",
        "name": "Enterprise Unlimited",
        "quota_mb": 1048576,
        "max_users": 99999,
        "price_label": "Individuální",
        "modules": ["pocket", "code_studio", "live_html", "vault_pin", "webdav", "rbac_roles", "nxt_school", "fleet_control"],
    },
}

# ==============================================================================
# 3. VÍCEJAZYČNÉ PŘEKLADY (CZ, EN, DE, SK)
# ==============================================================================
I18N: Dict[str, Dict[str, str]] = {
    "cs": {
        "lang_name": "Čeština",
        "welcome_title": "Vítejte ve VaultGrid OS",
        "welcome_sub": "Nastavte svůj cloudový server v několika krocích.",
        "step_lang": "Jazyk systému",
        "step_brand": "Identita serveru",
        "step_plan": "Tarif a propojení",
        "step_admin": "Účet správce",
        "step_finish": "Dokončení",
        "next": "Pokračovat",
        "back": "Zpět",
        "finish_btn": "Dokončit a spustit VaultGrid",
        "login_title": "Přihlášení do systému",
        "username": "Uživatelské jméno",
        "password": "Heslo",
        "login_btn": "Vstoupit do prostředí",
        "nav_pocket": "VaultGrid Pocket",
        "nav_studio": "Code & Live Web",
        "nav_users": "Uživatelé a role",
        "nav_plans": "Tarif a kvóty",
        "nav_fleet": "UniFi Fleet Control",
        "nav_settings": "Nastavení účtu",
        "new_folder": "Nová složka",
        "new_file": "Nový soubor",
        "upload": "Nahrát soubory",
        "search_placeholder": "Hledat soubory, příkazy nebo servery (Ctrl+K)...",
        "storage_used": "Využité úložiště",
        "factory_reset": "Tovární reset a průvodce nastavením",
        "logout": "Odhlásit se",
    },
    "en": {
        "lang_name": "English",
        "welcome_title": "Welcome to VaultGrid OS",
        "welcome_sub": "Configure your cloud server in a few simple steps.",
        "step_lang": "System Language",
        "step_brand": "Server Identity",
        "step_plan": "Plan & Fleet Link",
        "step_admin": "Admin Account",
        "step_finish": "Finish",
        "next": "Continue",
        "back": "Back",
        "finish_btn": "Finish & Launch VaultGrid",
        "login_title": "Sign In",
        "username": "Username",
        "password": "Password",
        "login_btn": "Enter Workspace",
        "nav_pocket": "VaultGrid Pocket",
        "nav_studio": "Code & Live Web",
        "nav_users": "Users & Roles",
        "nav_plans": "Plan & Quotas",
        "nav_fleet": "UniFi Fleet Control",
        "nav_settings": "Account Settings",
        "new_folder": "New Folder",
        "new_file": "New File",
        "upload": "Upload Files",
        "search_placeholder": "Search files, commands or nodes (Ctrl+K)...",
        "storage_used": "Storage Used",
        "factory_reset": "Factory Reset & Re-run Setup Wizard",
        "logout": "Sign Out",
    },
    "de": {
        "lang_name": "Deutsch",
        "welcome_title": "Willkommen bei VaultGrid OS",
        "welcome_sub": "Richten Sie Ihren Cloud-Server in wenigen Schritten ein.",
        "step_lang": "Systemsprache",
        "step_brand": "Server-Identität",
        "step_plan": "Tarif & Flotte",
        "step_admin": "Admin-Konto",
        "step_finish": "Abschluss",
        "next": "Weiter",
        "back": "Zurück",
        "finish_btn": "Abschließen & VaultGrid starten",
        "login_title": "Anmeldung",
        "username": "Benutzername",
        "password": "Passwort",
        "login_btn": "Arbeitsbereich öffnen",
        "nav_pocket": "VaultGrid Pocket",
        "nav_studio": "Code & Live Web",
        "nav_users": "Benutzer & Rollen",
        "nav_plans": "Tarif & Kontingent",
        "nav_fleet": "UniFi Fleet Control",
        "nav_settings": "Kontoeinstellungen",
        "new_folder": "Neuer Ordner",
        "new_file": "Neue Datei",
        "upload": "Dateien hochladen",
        "search_placeholder": "Dateien, Befehle oder Server suchen (Ctrl+K)...",
        "storage_used": "Belegter Speicher",
        "factory_reset": "Werksreset & Einrichtungsassistent starten",
        "logout": "Abmelden",
    },
    "sk": {
        "lang_name": "Slovenčina",
        "welcome_title": "Vitajte vo VaultGrid OS",
        "welcome_sub": "Nastavte svoj cloudový server v niekoľkých krokoch.",
        "step_lang": "Jazyk systému",
        "step_brand": "Identita servera",
        "step_plan": "Tarifa a prepojenie",
        "step_admin": "Účet správcu",
        "step_finish": "Dokončenie",
        "next": "Pokračovať",
        "back": "Späť",
        "finish_btn": "Dokončiť a spustiť VaultGrid",
        "login_title": "Prihlásenie do systému",
        "username": "Používateľské meno",
        "password": "Heslo",
        "login_btn": "Vstúpiť do prostredia",
        "nav_pocket": "VaultGrid Pocket",
        "nav_studio": "Code & Live Web",
        "nav_users": "Používatelia a roly",
        "nav_plans": "Tarifa a kvóty",
        "nav_fleet": "UniFi Fleet Control",
        "nav_settings": "Nastavenia účtu",
        "new_folder": "Nový priečinok",
        "new_file": "Nový súbor",
        "upload": "Nahrať súbory",
        "search_placeholder": "Hľadať súbory, príkazy alebo servery (Ctrl+K)...",
        "storage_used": "Využité úložisko",
        "factory_reset": "Továrenský reset a sprievodca nastavením",
        "logout": "Odhlásiť sa",
    },
}

# ==============================================================================
# 4. PERZISTENTNÍ ÚLOŽIŠTĚ STAVU (LOKÁLNÍ CACHE + HUGGING FACE TENANT ISOLATION)
# ==============================================================================
LOCAL_STATE_FILE = f"/tmp/vaultgrid_state_{NODE_ID}.json"
LOCAL_BLOB_DIR = f"/tmp/vaultgrid_blobs_{NODE_ID}"
os.makedirs(LOCAL_BLOB_DIR, exist_ok=True)


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def hash_password(raw: str) -> str:
    return hashlib.sha256(f"vg_salt_{NODE_ID}:{raw}".encode("utf-8")).hexdigest()


def sign_session(username: str, role: str) -> str:
    payload = f"{NODE_ID}|{username}|{role}|{int(time.time())}"
    sig = hmac.new(FLEET_SYNC_TOKEN.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()[:24]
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
    ).hexdigest()[:24]
    if not hmac.compare_digest(sig, expected):
        return None
    return {"node_id": n_id, "username": user, "role": role}


def default_state() -> Dict[str, Any]:
    # Hlavní server (master) je ihned připravený; každý nový uzel (např. apeko, zs31) spustí průvodce nastavením!
    default_plan = "enterprise" if IS_MASTER_NODE else "free"
    users = []
    if IS_MASTER_NODE:
        users.append({
            "id": "u_master",
            "username": MASTER_ADMIN_USER,
            "display_name": "SuperAdmin",
            "email": "admin@vaultgrid.cloud",
            "password_hash": hash_password(MASTER_ADMIN_PASS),
            "role": "superadmin",
            "pin": "1234",
            "language": "cs",
            "theme": "dark",
            "created_at": now_iso(),
        })

    sample_files = [
        {
            "id": "fld_docs",
            "name": "Dokumenty",
            "type": "folder",
            "parent_id": None,
            "locked": False,
            "size_bytes": 0,
            "created_at": now_iso(),
            "updated_at": now_iso(),
        },
        {
            "id": "fld_vault",
            "name": "Soukromý Trezor (PIN)",
            "type": "folder",
            "parent_id": None,
            "locked": True,
            "size_bytes": 0,
            "created_at": now_iso(),
            "updated_at": now_iso(),
        },
        {
            "id": "file_welcome_html",
            "name": "index.html",
            "type": "file",
            "mime": "text/html",
            "parent_id": None,
            "slug": f"{NODE_ID}-home",
            "size_bytes": 420,
            "hf_repo": HF_STORAGE_POOL[0],
            "hf_path": "",
            "inline_content": f"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <title>{DEFAULT_INSTANCE_NAME} — Live Web</title>
  <style>
    body {{ font-family: system-ui, sans-serif; background: #090d16; color: #f8fafc; display: grid; place-items: center; min-height: 100vh; margin: 0; }}
    .card {{ background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.15); backdrop-filter: blur(20px); padding: 36px; border-radius: 24px; max-width: 520px; text-align: center; }}
    h1 {{ margin: 0 0 10px; background: linear-gradient(135deg, #38bdf8, #818cf8); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }}
  </style>
</head>
<body>
  <div class="card">
    <h1>{html.escape(DEFAULT_INSTANCE_NAME)}</h1>
    <p>Živý web publikovaný přímo z <strong>VaultGrid Code & Live Web Studia</strong> (uzel <code>{html.escape(NODE_ID)}</code>).</p>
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
            "storage_used_mb": 0.1,
            "users_count": 1,
            "files_count": len(sample_files),
            "force_reset": False,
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
            "accent_color": "#38bdf8",
            "plan": default_plan,
            "quota_mb": PLANS[default_plan]["quota_mb"],
            "modules": PLANS[default_plan]["modules"],
            "fleet_master_url": FLEET_MASTER_URL,
            "created_at": now_iso(),
        },
        "users": users,
        "files": sample_files,
        "fleet_nodes": fleet_nodes,
        "fleet_orders": [],
        "fleet_errors": [],
    }


def _hf_state_path() -> str:
    return f"tenants/{NODE_ID}/system_state.json"


def load_state() -> Dict[str, Any]:
    # 1. Lokální cache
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

    # 2. Obnova z Hugging Face pro konkrétní NODE_ID
    if hf_api and hf_hub_download:
        try:
            downloaded = hf_hub_download(
                repo_id=HF_STORAGE_POOL[0],
                filename=_hf_state_path(),
                repo_type=HF_REPO_TYPE,
                token=HF_TOKEN,
            )
            with open(downloaded, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict) and "config" in data:
                    data["config"]["node_id"] = NODE_ID
                    data["config"]["is_master"] = IS_MASTER_NODE
                    with open(LOCAL_STATE_FILE, "w", encoding="utf-8") as lf:
                        json.dump(data, lf, ensure_ascii=False, indent=2)
                    return data
        except Exception:
            pass

    # 3. Výchozí čistý stav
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
                commit_message=f"Sync state for tenant {NODE_ID}",
            )
        except Exception:
            pass


STATE: Dict[str, Any] = load_state()


def get_storage_used_bytes() -> int:
    total = 0
    for item in STATE.get("files", []):
        if item.get("type") == "file":
            total += int(item.get("size_bytes", 0))
    return total


def report_error_to_fleet(path: str, message: str) -> None:
    entry = {
        "id": uuid.uuid4().hex[:8],
        "node_id": NODE_ID,
        "path": path,
        "message": message[:400],
        "created_at": now_iso(),
    }
    if IS_MASTER_NODE:
        STATE.setdefault("fleet_errors", []).insert(0, entry)
        STATE["fleet_errors"] = STATE["fleet_errors"][:100]
        save_state(STATE, sync_hf=False)
    else:
        master_url = STATE["config"].get("fleet_master_url") or FLEET_MASTER_URL
        if master_url:
            _post_json_quiet(f"{master_url}/api/fleet/error", entry)


def _post_json_quiet(url: str, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "X-Fleet-Token": FLEET_SYNC_TOKEN,
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def sync_with_fleet_master() -> None:
    used_mb = round(get_storage_used_bytes() / (1024 * 1024), 2)
    telemetry = {
        "node_id": NODE_ID,
        "instance_name": STATE["config"].get("instance_name", DEFAULT_INSTANCE_NAME),
        "edition": STATE["config"].get("edition_tag", DEFAULT_EDITION_TAG),
        "base_url": PUBLIC_URL,
        "plan": STATE["config"].get("plan", "free"),
        "quota_mb": STATE["config"].get("quota_mb", 1024),
        "modules": STATE["config"].get("modules", []),
        "status": "online" if STATE["config"].get("setup_completed") else "setup_pending",
        "version": APP_VERSION,
        "storage_used_mb": used_mb,
        "users_count": len(STATE.get("users", [])),
        "files_count": len(STATE.get("files", [])),
        "last_seen": now_iso(),
    }
    if IS_MASTER_NODE:
        STATE.setdefault("fleet_nodes", {})["master"] = telemetry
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
        if changed:
            save_state(STATE, sync_hf=True)


# ==============================================================================
# 5. FASTAPI APLIKACE & MIDDLEWARE
# ==============================================================================
app = FastAPI(title="VaultGrid OS v26.0 APEX", version=APP_VERSION)


@app.on_event("startup")
def on_startup():
    sync_with_fleet_master()


def current_user(request: Request) -> Optional[Dict[str, Any]]:
    sess = verify_session(request.cookies.get("vg_session"))
    if not sess:
        return None
    uname = sess["username"]
    for u in STATE.get("users", []):
        if u["username"] == uname:
            return u
    if IS_MASTER_NODE and uname == MASTER_ADMIN_USER:
        return {
            "id": "u_master",
            "username": MASTER_ADMIN_USER,
            "display_name": "SuperAdmin",
            "email": "admin@vaultgrid.cloud",
            "role": "superadmin",
            "pin": "1234",
            "language": STATE["config"].get("language", "cs"),
            "theme": STATE["config"].get("theme", "dark"),
        }
    return None


def require_user(request: Request) -> Dict[str, Any]:
    u = current_user(request)
    if not u:
        raise HTTPException(status_code=401, detail="Nepřihlášený uživatel")
    return u


# ==============================================================================
# 6. SDÍLENÝ LIQUID GLASS CSS ENGINE
# ==============================================================================
LIQUID_GLASS_CSS = """
:root {
  --bg-1: #060913;
  --bg-2: #0d1426;
  --glass: rgba(18, 25, 42, 0.62);
  --glass-strong: rgba(15, 22, 38, 0.84);
  --glass-hover: rgba(255, 255, 255, 0.08);
  --border: rgba(255, 255, 255, 0.13);
  --border-glow: rgba(56, 189, 248, 0.45);
  --text: #f8fafc;
  --muted: #94a3b8;
  --accent: #38bdf8;
  --accent-2: #818cf8;
  --ok: #10b981;
  --warn: #f59e0b;
  --err: #ef4444;
  --radius: 20px;
}
[data-theme="light"] {
  --bg-1: #e2e8f0;
  --bg-2: #f8fafc;
  --glass: rgba(255, 255, 255, 0.68);
  --glass-strong: rgba(255, 255, 255, 0.88);
  --glass-hover: rgba(15, 23, 42, 0.06);
  --border: rgba(15, 23, 42, 0.12);
  --border-glow: rgba(2, 132, 199, 0.45);
  --text: #0f172a;
  --muted: #475569;
  --accent: #0284c7;
  --accent-2: #6366f1;
}
[data-theme="neon"] {
  --bg-1: #030712;
  --bg-2: #090d16;
  --glass: rgba(10, 18, 32, 0.68);
  --glass-strong: rgba(8, 15, 28, 0.9);
  --glass-hover: rgba(34, 211, 238, 0.1);
  --border: rgba(34, 211, 238, 0.22);
  --border-glow: rgba(34, 211, 238, 0.65);
  --text: #ecfeff;
  --muted: #67e8f9;
  --accent: #22d3ee;
  --accent-2: #a855f7;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", Roboto, sans-serif;
  color: var(--text);
  background: radial-gradient(circle at 15% 15%, rgba(56, 189, 248, 0.18), transparent 40%),
              radial-gradient(circle at 85% 80%, rgba(129, 140, 248, 0.18), transparent 42%),
              linear-gradient(135deg, var(--bg-1), var(--bg-2));
  min-height: 100vh;
  overflow-x: hidden;
}
.glass-panel {
  background: var(--glass);
  backdrop-filter: blur(26px) saturate(180%);
  -webkit-backdrop-filter: blur(26px) saturate(180%);
  border: 1px solid var(--border);
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.35), inset 0 1px 0 rgba(255, 255, 255, 0.16);
  border-radius: var(--radius);
}
.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 10px 16px;
  border-radius: 12px;
  border: 1px solid var(--border);
  background: var(--glass-hover);
  color: var(--text);
  font-weight: 600;
  font-size: 13px;
  cursor: pointer;
  transition: all 0.18s ease;
}
.btn:hover { transform: translateY(-1px); border-color: var(--border-glow); background: rgba(255,255,255,0.13); }
.btn-primary {
  background: linear-gradient(135deg, var(--accent), var(--accent-2));
  color: #fff;
  border: none;
  box-shadow: 0 8px 24px rgba(56, 189, 248, 0.3);
}
.btn-primary:hover { filter: brightness(1.08); }
.btn-danger { background: rgba(239, 68, 68, 0.18); border-color: rgba(239, 68, 68, 0.4); color: #fca5a5; }
.input, select, textarea {
  width: 100%;
  padding: 11px 14px;
  border-radius: 12px;
  border: 1px solid var(--border);
  background: rgba(0, 0, 0, 0.24);
  color: var(--text);
  font-size: 14px;
  outline: none;
  transition: border-color 0.18s;
}
[data-theme="light"] .input, [data-theme="light"] select, [data-theme="light"] textarea {
  background: rgba(255, 255, 255, 0.75);
}
.input:focus, select:focus, textarea:focus { border-color: var(--accent); }
.badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.03em;
  border: 1px solid var(--border);
  background: rgba(255,255,255,0.06);
}
.badge-ok { color: #34d399; border-color: rgba(16,185,129,0.4); background: rgba(16,185,129,0.12); }
.badge-warn { color: #fbbf24; border-color: rgba(245,158,11,0.4); background: rgba(245,158,11,0.12); }
.badge-accent { color: var(--accent); border-color: var(--border-glow); background: rgba(56,189,248,0.12); }
"""

# ==============================================================================
# 7. WINDOWS-STYLE LIQUID GLASS FIRST-BOOT PRŮVODCE NASTAVENÍM (/setup)
# ==============================================================================
SETUP_WIZARD_HTML = """<!DOCTYPE html>
<html lang="cs" data-theme="dark">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>VaultGrid OS — Průvodce prvním spuštěním</title>
  <style>__LIQUID_GLASS_CSS__
    body { display: flex; align-items: center; justify-content: center; padding: 24px; }
    .oobe-shell { width: 100%; max-width: 760px; padding: 36px; position: relative; overflow: hidden; }
    .step-bar { display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px; margin-bottom: 28px; }
    .step-pill { height: 6px; border-radius: 99px; background: rgba(255,255,255,0.12); transition: all 0.3s; }
    .step-pill.active { background: linear-gradient(90deg, var(--accent), var(--accent-2)); box-shadow: 0 0 12px var(--accent); }
    .lang-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; margin: 18px 0; }
    .lang-card {
      padding: 18px; border-radius: 16px; border: 1px solid var(--border);
      background: rgba(255,255,255,0.04); cursor: pointer; display: flex; align-items: center; justify-content: space-between;
      transition: all 0.2s;
    }
    .lang-card.selected { border-color: var(--accent); background: rgba(56,189,248,0.14); box-shadow: 0 0 0 2px rgba(56,189,248,0.25); }
    .plan-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 12px; margin: 16px 0; }
    .plan-card {
      padding: 16px; border-radius: 16px; border: 1px solid var(--border);
      background: rgba(255,255,255,0.04); cursor: pointer; transition: all 0.2s;
    }
    .plan-card.selected { border-color: var(--accent); background: rgba(56,189,248,0.14); }
    .field { margin-bottom: 14px; }
    .field label { display: block; font-size: 12px; font-weight: 600; color: var(--muted); margin-bottom: 6px; }
    .oobe-footer { display: flex; justify-content: space-between; align-items: center; margin-top: 26px; padding-top: 18px; border-top: 1px solid var(--border); }
    .step-view { display: none; animation: fadeIn 0.28s ease; }
    .step-view.active { display: block; }
    @keyframes fadeIn { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }
  </style>
</head>
<body>
  <div class="glass-panel oobe-shell">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:16px;">
      <span class="badge badge-accent">VaultGrid OS • OOBE Setup</span>
      <span class="badge">NODE_ID: <strong>__NODE_ID__</strong></span>
    </div>

    <div class="step-bar">
      <div class="step-pill active" id="pill-1"></div>
      <div class="step-pill" id="pill-2"></div>
      <div class="step-pill" id="pill-3"></div>
      <div class="step-pill" id="pill-4"></div>
      <div class="step-pill" id="pill-5"></div>
    </div>

    <!-- KROK 1: JAZYK -->
    <div class="step-view active" id="step-1">
      <h1 id="t-welcome" style="margin:0 0 6px; font-size:28px;">Vítejte ve VaultGrid OS</h1>
      <p id="t-sub" style="margin:0 0 18px; color:var(--muted);">Vyberte jazyk rozhraní pro tento server a jeho uživatele.</p>
      <div class="lang-grid">
        <div class="lang-card selected" data-lang="cs" onclick="selectLang('cs')">
          <div><strong>Čeština</strong><div style="font-size:12px; color:var(--muted);">Česká republika</div></div>
          <span style="font-size:22px;">🇨🇿</span>
        </div>
        <div class="lang-card" data-lang="en" onclick="selectLang('en')">
          <div><strong>English</strong><div style="font-size:12px; color:var(--muted);">International</div></div>
          <span style="font-size:22px;">🇬🇧</span>
        </div>
        <div class="lang-card" data-lang="de" onclick="selectLang('de')">
          <div><strong>Deutsch</strong><div style="font-size:12px; color:var(--muted);">Deutschland / Österreich</div></div>
          <span style="font-size:22px;">🇩🇪</span>
        </div>
        <div class="lang-card" data-lang="sk" onclick="selectLang('sk')">
          <div><strong>Slovenčina</strong><div style="font-size:12px; color:var(--muted);">Slovenská republika</div></div>
          <span style="font-size:22px;">🇸🇰</span>
        </div>
      </div>
    </div>

    <!-- KROK 2: IDENTITA SERVERU -->
    <div class="step-view" id="step-2">
      <h2 style="margin:0 0 6px;">Identita a vzhled instance</h2>
      <p style="margin:0 0 18px; color:var(--muted);">Nastavte název organizace, školy nebo projektu (např. Apsko Cloud nebo 31. ZŠ Plzeň).</p>
      <div class="field">
        <label>Název serveru / organizace</label>
        <input class="input" id="cfg-name" value="__DEFAULT_NAME__" placeholder="Např. Apsko Cloud">
      </div>
      <div class="field">
        <label>Podtitulek / Edice</label>
        <input class="input" id="cfg-edition" value="__DEFAULT_EDITION__" placeholder="by VaultGrid">
      </div>
      <div class="field">
        <label>Výchozí motiv Liquid Glass</label>
        <select id="cfg-theme" onchange="document.documentElement.setAttribute('data-theme', this.value)">
          <option value="dark">Liquid Dark (Tmavé sklo)</option>
          <option value="light">Frosted Light (Světlé sklo)</option>
          <option value="neon">Midnight Cyan (Kontrastní)</option>
        </select>
      </div>
    </div>

    <!-- KROK 3: TARIF & FLEET MASTER -->
    <div class="step-view" id="step-3">
      <h2 style="margin:0 0 6px;">Tarif a propojení s UniFi Fleet Control</h2>
      <p style="margin:0 0 14px; color:var(--muted);">Zvolte plán úložiště a volitelně propojte uzel s hlavním řídicím serverem.</p>
      <div class="plan-grid">
        <div class="plan-card selected" data-plan="free" onclick="selectPlan('free')">
          <strong>Free Starter</strong>
          <div style="font-size:12px; color:var(--accent); margin:4px 0;">1 GB • 5 uživatelů</div>
          <div style="font-size:11px; color:var(--muted);">Pocket + Code Studio</div>
        </div>
        <div class="plan-card" data-plan="pro" onclick="selectPlan('pro')">
          <strong>Pro Creator</strong>
          <div style="font-size:12px; color:var(--accent); margin:4px 0;">25 GB • 25 uživatelů</div>
          <div style="font-size:11px; color:var(--muted);">+ Vault PIN & WebDAV</div>
        </div>
        <div class="plan-card" data-plan="nxt_school" onclick="selectPlan('nxt_school')">
          <strong>NXT School</strong>
          <div style="font-size:12px; color:var(--accent); margin:4px 0;">250 GB • 500 uživatelů</div>
          <div style="font-size:11px; color:var(--muted);">Školní role & třídy</div>
        </div>
        <div class="plan-card" data-plan="enterprise" onclick="selectPlan('enterprise')">
          <strong>Enterprise</strong>
          <div style="font-size:12px; color:var(--accent); margin:4px 0;">1 TB+ • Neomezeně</div>
          <div style="font-size:11px; color:var(--muted);">Plná výbava</div>
        </div>
      </div>
      <div class="field">
        <label>Adresa hlavního Fleet Control serveru (nepovinné)</label>
        <input class="input" id="cfg-master" value="__FLEET_MASTER__" placeholder="https://vault-grid.onrender.com">
      </div>
    </div>

    <!-- KROK 4: SPRÁVCE INSTANCE -->
    <div class="step-view" id="step-4">
      <h2 style="margin:0 0 6px;">Vytvoření účtu správce</h2>
      <p style="margin:0 0 18px; color:var(--muted);">Tento účet bude mít plná administrátorská práva pro tuto instanci.</p>
      <div style="display:grid; grid-template-columns:1fr 1fr; gap:12px;">
        <div class="field">
          <label>Uživatelské jméno</label>
          <input class="input" id="adm-user" value="admin" placeholder="admin">
        </div>
        <div class="field">
          <label>Zobrazované jméno</label>
          <input class="input" id="adm-display" value="Správce systému" placeholder="Jan Novák">
        </div>
      </div>
      <div style="display:grid; grid-template-columns:1fr 1fr; gap:12px;">
        <div class="field">
          <label>Heslo správce</label>
          <input class="input" type="password" id="adm-pass" value="admin123" placeholder="Zadejte heslo">
        </div>
        <div class="field">
          <label>4-místný PIN pro zamčené složky</label>
          <input class="input" id="adm-pin" maxlength="4" value="1234" placeholder="1234">
        </div>
      </div>
    </div>

    <!-- KROK 5: REKAPITULACE -->
    <div class="step-view" id="step-5">
      <h2 style="margin:0 0 6px;">Vše je připraveno ke spuštění</h2>
      <p style="margin:0 0 18px; color:var(--muted);">Zkontrolujte souhrn konfigurace. Kdykoliv ji můžete upravit nebo provést tovární reset v nastavení účtu.</p>
      <div id="summary-box" style="padding:18px; border-radius:16px; background:rgba(255,255,255,0.05); border:1px solid var(--border); line-height:1.8; font-size:14px;"></div>
    </div>

    <div class="oobe-footer">
      <button class="btn" id="btn-prev" onclick="moveStep(-1)" style="visibility:hidden;">Zpět</button>
      <div style="font-size:12px; color:var(--muted);">Krok <span id="step-num">1</span> z 5</div>
      <button class="btn btn-primary" id="btn-next" onclick="moveStep(1)">Pokračovat</button>
    </div>
  </div>

  <script>
    const DICT = __I18N_JSON__;
    let currentStep = 1;
    let selectedLang = "cs";
    let selectedPlan = "free";

    function selectLang(lang) {
      selectedLang = lang;
      document.querySelectorAll('.lang-card').forEach(el => el.classList.toggle('selected', el.dataset.lang === lang));
      const t = DICT[lang] || DICT.cs;
      document.getElementById('t-welcome').textContent = t.welcome_title;
      document.getElementById('t-sub').textContent = t.welcome_sub;
      document.getElementById('btn-prev').textContent = t.back;
      document.getElementById('btn-next').textContent = currentStep === 5 ? t.finish_btn : t.next;
    }

    function selectPlan(plan) {
      selectedPlan = plan;
      document.querySelectorAll('.plan-card').forEach(el => el.classList.toggle('selected', el.dataset.plan === plan));
    }

    function moveStep(delta) {
      if (currentStep === 5 && delta === 1) {
        finishSetup();
        return;
      }
      currentStep = Math.max(1, Math.min(5, currentStep + delta));
      for (let i = 1; i <= 5; i++) {
        document.getElementById('step-' + i).classList.toggle('active', i === currentStep);
        document.getElementById('pill-' + i).classList.toggle('active', i <= currentStep);
      }
      document.getElementById('step-num').textContent = currentStep;
      document.getElementById('btn-prev').style.visibility = currentStep > 1 ? 'visible' : 'hidden';
      const t = DICT[selectedLang] || DICT.cs;
      document.getElementById('btn-next').textContent = currentStep === 5 ? t.finish_btn : t.next;

      if (currentStep === 5) {
        document.getElementById('summary-box').innerHTML = `
          <div><strong>NODE ID:</strong> __NODE_ID__</div>
          <div><strong>Název instance:</strong> ${document.getElementById('cfg-name').value}</div>
          <div><strong>Jazyk:</strong> ${(DICT[selectedLang]||DICT.cs).lang_name}</div>
          <div><strong>Tarif:</strong> ${selectedPlan.toUpperCase()}</div>
          <div><strong>Správce:</strong> ${document.getElementById('adm-user').value}</div>
        `;
      }
    }

    async function finishSetup() {
      const btn = document.getElementById('btn-next');
      btn.disabled = true;
      btn.textContent = "Ukládám konfiguraci...";
      const payload = {
        language: selectedLang,
        instance_name: document.getElementById('cfg-name').value.trim() || "VaultGrid Cloud",
        edition_tag: document.getElementById('cfg-edition').value.trim() || "by VaultGrid",
        theme: document.getElementById('cfg-theme').value,
        plan: selectedPlan,
        fleet_master_url: document.getElementById('cfg-master').value.trim(),
        admin_username: document.getElementById('adm-user').value.trim() || "admin",
        admin_display: document.getElementById('adm-display').value.trim() || "Admin",
        admin_password: document.getElementById('adm-pass').value || "admin123",
        admin_pin: document.getElementById('adm-pin').value.trim() || "1234",
      };
      const res = await fetch('/api/setup/complete', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      if (res.ok) {
        window.location.href = '/';
      } else {
        alert("Chyba při ukládání nastavení.");
        btn.disabled = false;
      }
    }
  </script>
</body>
</html>
"""

# ==============================================================================
# 8. PŘIHLAŠOVACÍ OBRAZOVKA (LIQUID GLASS LOGIN)
# ==============================================================================
LOGIN_HTML = """<!DOCTYPE html>
<html lang="cs" data-theme="__THEME__">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>__BRAND_MAIN__ — Přihlášení</title>
  <style>__LIQUID_GLASS_CSS__
    body { display: flex; align-items: center; justify-content: center; padding: 20px; }
    .login-card { width: 100%; max-width: 420px; padding: 34px; }
    .field { margin-bottom: 14px; }
    .field label { display: block; font-size: 12px; color: var(--muted); margin-bottom: 6px; font-weight: 600; }
  </style>
</head>
<body>
  <div class="glass-panel login-card">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:20px;">
      <div>
        <div style="font-size:22px; font-weight:800;">__BRAND_MAIN__</div>
        <div style="font-size:12px; color:var(--muted);">__BRAND_SUB__ • <code>__NODE_ID__</code></div>
      </div>
      <span class="badge badge-ok">ONLINE</span>
    </div>
    <div id="err-box" style="display:none; padding:10px 12px; border-radius:10px; background:rgba(239,68,68,0.16); border:1px solid rgba(239,68,68,0.4); color:#fca5a5; font-size:13px; margin-bottom:14px;"></div>
    <form onsubmit="doLogin(event)">
      <div class="field">
        <label>Uživatelské jméno</label>
        <input class="input" id="u" autocomplete="username" required placeholder="admin">
      </div>
      <div class="field">
        <label>Heslo</label>
        <input class="input" type="password" id="p" autocomplete="current-password" required placeholder="••••••••">
      </div>
      <button class="btn btn-primary" type="submit" style="width:100%; padding:12px; margin-top:6px;">Vstoupit do VaultGrid OS</button>
    </form>
  </div>
  <script>
    async function doLogin(e) {
      e.preventDefault();
      const res = await fetch('/api/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username: document.getElementById('u').value, password: document.getElementById('p').value })
      });
      if (res.ok) {
        window.location.href = '/';
      } else {
        const box = document.getElementById('err-box');
        box.style.display = 'block';
        box.textContent = 'Neplatné přihlašovací údaje.';
      }
    }
  </script>
</body>
</html>
"""

# ==============================================================================
# 9. HLAVNÍ DESKTOP APLIKACE: VAULTGRID POCKET + UNIFI FLEET CONTROL
# ==============================================================================
DESKTOP_APP_HTML = """<!DOCTYPE html>
<html lang="cs" data-theme="__THEME__">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>__BRAND_MAIN__ — VaultGrid OS</title>
  <style>__LIQUID_GLASS_CSS__
    .app-layout { display: grid; grid-template-columns: 270px 1fr; min-height: 100vh; gap: 16px; padding: 16px; }
    @media (max-width: 900px) { .app-layout { grid-template-columns: 1fr; } }
    .sidebar { display: flex; flex-direction: column; justify-content: space-between; padding: 20px; }
    .nav-item {
      display: flex; align-items: center; gap: 10px; padding: 11px 14px; border-radius: 13px;
      color: var(--muted); font-weight: 600; font-size: 13.5px; cursor: pointer; transition: all 0.16s; margin-bottom: 4px;
    }
    .nav-item:hover { background: var(--glass-hover); color: var(--text); }
    .nav-item.active { background: linear-gradient(135deg, rgba(56,189,248,0.22), rgba(129,140,248,0.22)); color: var(--text); border: 1px solid var(--border-glow); }
    .main-area { display: flex; flex-direction: column; gap: 16px; }
    .topbar { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 14px 20px; flex-wrap: wrap; }
    .workspace { padding: 22px; flex: 1; }
    .view-section { display: none; }
    .view-section.active { display: block; }
    .file-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap: 14px; margin-top: 16px; }
    .file-card {
      padding: 16px; border-radius: 16px; border: 1px solid var(--border); background: rgba(255,255,255,0.035);
      cursor: pointer; transition: all 0.18s; position: relative;
    }
    .file-card:hover { transform: translateY(-2px); border-color: var(--border-glow); background: rgba(255,255,255,0.07); }
    .dropzone {
      border: 1.5px dashed var(--border); border-radius: 16px; padding: 16px; text-align: center;
      color: var(--muted); font-size: 13px; transition: all 0.2s; margin-top: 12px;
    }
    .dropzone.dragover { border-color: var(--accent); background: rgba(56,189,248,0.12); color: var(--text); }
    /* UniFi Fleet Cards */
    .unifi-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(310px, 1fr)); gap: 16px; margin-top: 16px; }
    .unifi-node { padding: 18px; border-radius: 18px; border: 1px solid var(--border); background: rgba(255,255,255,0.04); }
    .meter { height: 7px; border-radius: 99px; background: rgba(255,255,255,0.1); overflow: hidden; margin: 8px 0; }
    .meter-fill { height: 100%; background: linear-gradient(90deg, var(--accent), var(--accent-2)); }
    /* Code Studio */
    .studio-split { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; height: 520px; margin-top: 14px; }
    @media (max-width: 960px) { .studio-split { grid-template-columns: 1fr; height: auto; } }
    .code-area { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 13px; height: 100%; resize: none; }
    .preview-frame { width: 100%; height: 100%; border: 1px solid var(--border); border-radius: 14px; background: #fff; }
    /* Command Palette Modal */
    .modal-backdrop {
      position: fixed; inset: 0; background: rgba(0,0,0,0.62); backdrop-filter: blur(8px);
      display: none; align-items: center; justify-content: center; z-index: 999; padding: 20px;
    }
    .modal-backdrop.open { display: flex; }
    .modal-box { width: 100%; max-width: 560px; padding: 24px; }
  </style>
</head>
<body>
  <div class="app-layout">
    <!-- LEVÝ PANEL -->
    <aside class="glass-panel sidebar">
      <div>
        <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:20px;">
          <div>
            <div id="sb-brand" style="font-weight:800; font-size:17px;">__BRAND_MAIN__</div>
            <div id="sb-sub" style="font-size:11px; color:var(--muted);">__BRAND_SUB__</div>
          </div>
          <span class="badge badge-accent" id="sb-node">__NODE_ID__</span>
        </div>

        <nav>
          <div class="nav-item active" data-view="pocket" onclick="switchView('pocket')">📁 <span data-i18n="nav_pocket">VaultGrid Pocket</span></div>
          <div class="nav-item" data-view="studio" onclick="switchView('studio')">💻 <span data-i18n="nav_studio">Code & Live Web</span></div>
          <div class="nav-item" data-view="users" onclick="switchView('users')" id="nav-users">👥 <span data-i18n="nav_users">Uživatelé a role</span></div>
          <div class="nav-item" data-view="plans" onclick="switchView('plans')">💎 <span data-i18n="nav_plans">Tarif a kvóty</span></div>
          <div class="nav-item" data-view="fleet" onclick="switchView('fleet')" id="nav-fleet" style="display:none;">🛰️ <span data-i18n="nav_fleet">UniFi Fleet Control</span></div>
          <div class="nav-item" data-view="settings" onclick="switchView('settings')">⚙️ <span data-i18n="nav_settings">Nastavení účtu</span></div>
        </nav>
      </div>

      <div>
        <div style="padding:14px; border-radius:14px; background:rgba(255,255,255,0.04); border:1px solid var(--border); margin-bottom:12px;">
          <div style="display:flex; justify-content:space-between; font-size:12px;">
            <span data-i18n="storage_used">Využité úložiště</span>
            <strong id="sb-quota-text">0 MB</strong>
          </div>
          <div class="meter"><div class="meter-fill" id="sb-quota-bar" style="width:5%;"></div></div>
          <div style="font-size:11px; color:var(--muted);">Tarif: <strong id="sb-plan-name">FREE</strong></div>
        </div>
        <button class="btn" style="width:100%;" onclick="logout()">🚪 <span data-i18n="logout">Odhlásit se</span></button>
      </div>
    </aside>

    <!-- PRAVÁ PRACOVNÍ PLOCHA -->
    <main class="main-area">
      <header class="glass-panel topbar">
        <div style="flex:1; min-width:220px;">
          <input class="input" id="global-search" onclick="openCmdPalette()" readonly placeholder="Hledat soubory, příkazy nebo servery (Ctrl+K)...">
        </div>
        <div style="display:flex; align-items:center; gap:10px;">
          <span class="badge badge-ok" id="user-badge">Admin</span>
          <button class="btn" onclick="openWebDavInfo()">🖥️ Připojit k PC (WebDAV)</button>
        </div>
      </header>

      <section class="glass-panel workspace">
        <!-- 1. VAULTGRID POCKET -->
        <div class="view-section active" id="view-pocket">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
            <div>
              <h2 style="margin:0;">VaultGrid Pocket</h2>
              <div id="breadcrumb" style="font-size:12px; color:var(--muted); margin-top:4px;">Kořenová složka /</div>
            </div>
            <div style="display:flex; gap:8px; flex-wrap:wrap;">
              <button class="btn" id="btn-up-folder" onclick="goParentFolder()" style="display:none;">⬆️ Nadřazená složka</button>
              <button class="btn" onclick="createFolderPrompt()">📁 <span data-i18n="new_folder">Nová složka</span></button>
              <button class="btn" onclick="createFilePrompt()">📄 <span data-i18n="new_file">Nový soubor</span></button>
              <label class="btn btn-primary" style="cursor:pointer;">
                ⬆️ <span data-i18n="upload">Nahrát soubory</span>
                <input type="file" id="file-upload-input" multiple style="display:none;" onchange="uploadFiles(this.files)">
              </label>
            </div>
          </div>

          <div class="dropzone" id="dropzone">
            Přetáhněte sem soubory z počítače pro okamžité nahrání do izolovaného cloudu (<code>tenants/__NODE_ID__/</code>)
          </div>

          <div class="file-grid" id="file-grid"></div>
        </div>

        <!-- 2. CODE & LIVE WEB STUDIO -->
        <div class="view-section" id="view-studio">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
            <div>
              <h2 style="margin:0;">Code & Live Web Studio</h2>
              <div style="font-size:12px; color:var(--muted);">Upravujte HTML/CSS/JS/Python soubory a publikujte je jako živý web.</div>
            </div>
            <div style="display:flex; gap:8px; align-items:center;">
              <select id="studio-file-select" style="width:220px;" onchange="loadStudioFile(this.value)"></select>
              <button class="btn btn-primary" onclick="saveStudioFile()">💾 Uložit a publikovat</button>
              <a class="btn" id="studio-live-link" href="#" target="_blank">🌐 Otevřít živý web</a>
            </div>
          </div>
          <div class="studio-split">
            <textarea class="input code-area" id="studio-editor" oninput="updateLivePreview()" placeholder="Vyberte nebo vytvořte HTML/kód soubor..."></textarea>
            <iframe class="preview-frame" id="studio-preview"></iframe>
          </div>
        </div>

        <!-- 3. UŽIVATELÉ A ROLE -->
        <div class="view-section" id="view-users">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
            <div>
              <h2 style="margin:0;">Uživatelé a oprávnění (RBAC)</h2>
              <div style="font-size:12px; color:var(--muted);">Spravujte role členů vaší instance (Admin, Editor/Učitel, Člen/Žák).</div>
            </div>
            <button class="btn btn-primary" onclick="openNewUserModal()">+ Přidat uživatele</button>
          </div>
          <div id="users-list" style="margin-top:16px; display:grid; gap:10px;"></div>
        </div>

        <!-- 4. TARIF A KVÓTY -->
        <div class="view-section" id="view-plans">
          <h2 style="margin:0 0 6px;">Tarif a dostupné moduly</h2>
          <p style="color:var(--muted); font-size:13px; margin:0 0 16px;">Aktuální plán vaší instance a přehled aktivních funkcí.</p>
          <div id="plans-grid" class="unifi-grid"></div>
        </div>

        <!-- 5. UNIFI FLEET CONTROL (POUZE MASTER) -->
        <div class="view-section" id="view-fleet">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
            <div>
              <h2 style="margin:0;">UniFi Fleet Control — Centrální správa serverů</h2>
              <div style="font-size:12px; color:var(--muted);">Živá topologie uzlů, vzdálená správa tarifů, reset instancí a Error Radar.</div>
            </div>
            <button class="btn btn-primary" onclick="openProvisionModal()">+ Nasadit nový server (3 kliknutí)</button>
          </div>

          <h3 style="margin:20px 0 8px; font-size:15px;">Aktivní uzly ve flotile</h3>
          <div id="fleet-nodes-grid" class="unifi-grid"></div>

          <div style="display:grid; grid-template-columns:1fr 1fr; gap:16px; margin-top:22px;">
            <div style="padding:16px; border-radius:16px; border:1px solid var(--border); background:rgba(255,255,255,0.03);">
              <h4 style="margin:0 0 10px;">Požadavky na navýšení tarifu</h4>
              <div id="fleet-orders-list" style="font-size:13px; color:var(--muted);">Žádné nevyřízené požadavky.</div>
            </div>
            <div style="padding:16px; border-radius:16px; border:1px solid var(--border); background:rgba(255,255,255,0.03);">
              <h4 style="margin:0 0 10px;">Error Radar (Živé chyby uzlů)</h4>
              <div id="fleet-errors-list" style="font-size:13px; color:var(--muted);">Všechny uzly běží bez chyb.</div>
            </div>
          </div>
        </div>

        <!-- 6. NASTAVENÍ ÚČTU & TOVÁRNÍ RESET -->
        <div class="view-section" id="view-settings">
          <h2 style="margin:0 0 14px;">Nastavení účtu a instance</h2>
          <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(280px, 1fr)); gap:16px;">
            <div style="padding:18px; border-radius:16px; border:1px solid var(--border); background:rgba(255,255,255,0.03);">
              <h3 style="margin:0 0 12px; font-size:15px;">Osobní profil & rozhraní</h3>
              <div style="margin-bottom:10px;"><label style="font-size:12px; color:var(--muted);">Zobrazované jméno</label><input class="input" id="set-display"></div>
              <div style="margin-bottom:10px;"><label style="font-size:12px; color:var(--muted);">Jazyk rozhraní</label>
                <select id="set-lang">
                  <option value="cs">Čeština 🇨🇿</option>
                  <option value="en">English 🇬🇧</option>
                  <option value="de">Deutsch 🇩🇪</option>
                  <option value="sk">Slovenčina 🇸🇰</option>
                </select>
              </div>
              <div style="margin-bottom:10px;"><label style="font-size:12px; color:var(--muted);">Motiv Liquid Glass</label>
                <select id="set-theme">
                  <option value="dark">Liquid Dark</option>
                  <option value="light">Frosted Light</option>
                  <option value="neon">Midnight Cyan</option>
                </select>
              </div>
              <div style="margin-bottom:12px;"><label style="font-size:12px; color:var(--muted);">PIN pro zamčené složky (4 číslice)</label><input class="input" id="set-pin" maxlength="4"></div>
              <button class="btn btn-primary" onclick="saveAccountSettings()">Uložit změny</button>
            </div>

            <div style="padding:18px; border-radius:16px; border:1px solid rgba(239,68,68,0.35); background:rgba(239,68,68,0.06);">
              <h3 style="margin:0 0 8px; font-size:15px; color:#fca5a5;">Správa instance a Tovární reset</h3>
              <p style="font-size:13px; color:var(--muted); line-height:1.5;">
                Chcete-li znovu spustit <strong>Windows-style průvodce prvním spuštěním</strong> (změna jazyka, názvu serveru, tarifu nebo účtu správce), můžete provést bezpečný reset konfigurace.
              </p>
              <button class="btn btn-danger" onclick="factoryReset()">🔄 <span data-i18n="factory_reset">Tovární reset a průvodce nastavením</span></button>
            </div>
          </div>
        </div>
      </section>
    </main>
  </div>

  <!-- UNIVERZÁLNÍ MODÁLNÍ OKNO -->
  <div class="modal-backdrop" id="modal-backdrop" onclick="if(event.target===this) closeModal()">
    <div class="glass-panel modal-box" id="modal-content"></div>
  </div>

  <script>
    let BOOT = __BOOTSTRAP_JSON__;
    let currentFolderId = null;
    let unlockedFolders = new Set();
    let activeStudioFileId = null;

    function applyTranslations() {
      const lang = (BOOT.user && BOOT.user.language) || BOOT.config.language || "cs";
      const dict = BOOT.i18n[lang] || BOOT.i18n.cs;
      document.querySelectorAll('[data-i18n]').forEach(el => {
        const key = el.getAttribute('data-i18n');
        if (dict[key]) el.textContent = dict[key];
      });
      document.getElementById('global-search').placeholder = dict.search_placeholder;
    }

    function renderAll() {
      const cfg = BOOT.config;
      const usr = BOOT.user;
      document.documentElement.setAttribute('data-theme', usr.theme || cfg.theme || 'dark');
      document.getElementById('sb-brand').textContent = cfg.instance_name;
      document.getElementById('sb-sub').textContent = cfg.edition_tag;
      document.getElementById('sb-node').textContent = cfg.node_id;
      document.getElementById('user-badge').textContent = `${usr.display_name} (${usr.role})`;

      const usedMb = (BOOT.storage_used_bytes / (1024 * 1024)).toFixed(2);
      const quotaMb = cfg.quota_mb || 1024;
      const pct = Math.min(100, Math.max(2, (usedMb / quotaMb) * 100));
      document.getElementById('sb-quota-text').textContent = `${usedMb} / ${quotaMb} MB`;
      document.getElementById('sb-quota-bar').style.width = pct + '%';
      document.getElementById('sb-plan-name').textContent = cfg.plan.toUpperCase();

      if (cfg.is_master || usr.role === 'superadmin') {
        document.getElementById('nav-fleet').style.display = 'flex';
      }

      document.getElementById('set-display').value = usr.display_name || '';
      document.getElementById('set-lang').value = usr.language || cfg.language || 'cs';
      document.getElementById('set-theme').value = usr.theme || cfg.theme || 'dark';
      document.getElementById('set-pin').value = usr.pin || '1234';

      applyTranslations();
      renderFiles();
      renderStudioSelect();
      renderUsers();
      renderPlans();
      renderFleet();
    }

    function switchView(view) {
      document.querySelectorAll('.nav-item').forEach(el => el.classList.toggle('active', el.dataset.view === view));
      document.querySelectorAll('.view-section').forEach(el => el.classList.toggle('active', el.id === 'view-' + view));
    }

    // --- VAULTGRID POCKET ---
    function renderFiles() {
      const grid = document.getElementById('file-grid');
      document.getElementById('btn-up-folder').style.display = currentFolderId ? 'inline-flex' : 'none';
      const items = BOOT.files.filter(f => (f.parent_id || null) === currentFolderId);
      if (!items.length) {
        grid.innerHTML = `<div style="color:var(--muted); font-size:13px; grid-column:1/-1; padding:24px; text-align:center;">Tato složka je zatím prázdná.</div>`;
        return;
      }
      grid.innerHTML = items.map(item => {
        const isFolder = item.type === 'folder';
        const icon = isFolder ? (item.locked ? '🔒' : '📁') : '📄';
        const meta = isFolder ? (item.locked ? 'Chráněno PINem' : 'Složka') : `${Math.max(1, Math.round((item.size_bytes||0)/1024))} KB`;
        return `
          <div class="file-card" onclick="openItem('${item.id}')">
            <div style="font-size:28px; margin-bottom:8px;">${icon}</div>
            <div style="font-weight:700; font-size:14px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${item.name}</div>
            <div style="font-size:11px; color:var(--muted); margin-top:4px;">${meta}</div>
            <div style="display:flex; gap:6px; margin-top:12px;" onclick="event.stopPropagation()">
              ${!isFolder ? `<a class="btn" style="padding:5px 8px; font-size:11px;" href="/api/files/raw/${item.id}" target="_blank">⬇️</a>` : ''}
              <button class="btn btn-danger" style="padding:5px 8px; font-size:11px;" onclick="deleteItem('${item.id}')">🗑️</button>
            </div>
          </div>
        `;
      }).join('');
    }

    async function openItem(id) {
      const item = BOOT.files.find(f => f.id === id);
      if (!item) return;
      if (item.type === 'folder') {
        if (item.locked && !unlockedFolders.has(item.id)) {
          const pin = prompt("Zadejte 4-místný PIN pro odemčení složky:");
          if (!pin) return;
          const res = await fetch('/api/vault/verify-pin', {
            method: 'POST', headers: {'Content-Type':'application/json'},
            body: JSON.stringify({ pin })
          });
          if (!res.ok) { alert("Nesprávný PIN."); return; }
          unlockedFolders.add(item.id);
        }
        currentFolderId = item.id;
        document.getElementById('breadcrumb').textContent = `Kořenová složka / ${item.name} /`;
        renderFiles();
      } else {
        if (item.name.match(/\.(html|htm|css|js|py|md|txt|json)$/i)) {
          switchView('studio');
          loadStudioFile(item.id);
        } else {
          window.open('/api/files/raw/' + item.id, '_blank');
        }
      }
    }

    function goParentFolder() {
      currentFolderId = null;
      document.getElementById('breadcrumb').textContent = "Kořenová složka /";
      renderFiles();
    }

    async function createFolderPrompt() {
      const name = prompt("Název nové složky:");
      if (!name) return;
      const locked = confirm("Chcete složku uzamknout 4-místným PINem?");
      await fetch('/api/files/folder', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ name, parent_id: currentFolderId, locked })
      });
      await refreshBootstrap();
    }

    async function createFilePrompt() {
      const name = prompt("Název souboru (např. web.html, poznamky.md, skript.py):", "novy-web.html");
      if (!name) return;
      await fetch('/api/files/create', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ name, parent_id: currentFolderId, content: "<h1>Nový dokument ve VaultGrid</h1>" })
      });
      await refreshBootstrap();
    }

    async function uploadFiles(fileList) {
      for (const file of fileList) {
        const fd = new FormData();
        fd.append('file', file);
        if (currentFolderId) fd.append('parent_id', currentFolderId);
        const res = await fetch('/api/files/upload', { method: 'POST', body: fd });
        if (!res.ok) {
          const err = await res.json();
          alert(err.detail || "Chyba při nahrávání");
        }
      }
      await refreshBootstrap();
    }

    async function deleteItem(id) {
      if (!confirm("Opravdu smazat tuto položku?")) return;
      await fetch('/api/files/delete', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ id })
      });
      await refreshBootstrap();
    }

    // Drag & Drop
    const dz = document.getElementById('dropzone');
    dz.addEventListener('dragover', e => { e.preventDefault(); dz.classList.add('dragover'); });
    dz.addEventListener('dragleave', () => dz.classList.remove('dragover'));
    dz.addEventListener('drop', e => {
      e.preventDefault(); dz.classList.remove('dragover');
      if (e.dataTransfer.files.length) uploadFiles(e.dataTransfer.files);
    });

    // --- CODE & LIVE WEB STUDIO ---
    function renderStudioSelect() {
      const sel = document.getElementById('studio-file-select');
      const codeFiles = BOOT.files.filter(f => f.type === 'file');
      sel.innerHTML = codeFiles.map(f => `<option value="${f.id}">${f.name}</option>`).join('');
      if (codeFiles.length && (!activeStudioFileId || !codeFiles.find(f => f.id === activeStudioFileId))) {
        loadStudioFile(codeFiles[0].id);
      }
    }

    async function loadStudioFile(id) {
      activeStudioFileId = id;
      document.getElementById('studio-file-select').value = id;
      const item = BOOT.files.find(f => f.id === id);
      if (!item) return;
      const res = await fetch('/api/files/raw/' + id);
      const txt = await res.text();
      document.getElementById('studio-editor').value = txt;
      updateLivePreview();
      if (item.slug) {
        document.getElementById('studio-live-link').href = `/p/${BOOT.config.node_id}/${item.slug}/`;
      }
    }

    function updateLivePreview() {
      const code = document.getElementById('studio-editor').value;
      document.getElementById('studio-preview').srcdoc = code;
    }

    async function saveStudioFile() {
      if (!activeStudioFileId) return;
      await fetch('/api/files/update', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ id: activeStudioFileId, content: document.getElementById('studio-editor').value })
      });
      alert("Soubor uložen a publikován na živý web!");
      await refreshBootstrap();
    }

    // --- UŽIVATELÉ A ROLE ---
    function renderUsers() {
      const box = document.getElementById('users-list');
      box.innerHTML = BOOT.users.map(u => `
        <div style="display:flex; justify-content:space-between; align-items:center; padding:14px 16px; border-radius:14px; border:1px solid var(--border); background:rgba(255,255,255,0.03);">
          <div>
            <strong>${u.display_name}</strong> <span style="color:var(--muted);">(@${u.username})</span>
            <div style="font-size:12px; color:var(--muted);">${u.email || ''}</div>
          </div>
          <span class="badge badge-accent">${u.role.toUpperCase()}</span>
        </div>
      `).join('');
    }

    function openNewUserModal() {
      openModal(`
        <h3 style="margin:0 0 14px;">Přidat nového uživatele</h3>
        <div style="margin-bottom:10px;"><label style="font-size:12px;">Uživatelské jméno</label><input class="input" id="nu-user"></div>
        <div style="margin-bottom:10px;"><label style="font-size:12px;">Jméno</label><input class="input" id="nu-name"></div>
        <div style="margin-bottom:10px;"><label style="font-size:12px;">Heslo</label><input class="input" type="password" id="nu-pass"></div>
        <div style="margin-bottom:14px;"><label style="font-size:12px;">Role</label>
          <select id="nu-role">
            <option value="member">Člen / Žák</option>
            <option value="editor">Editor / Učitel</option>
            <option value="admin">Správce instance</option>
          </select>
        </div>
        <button class="btn btn-primary" onclick="submitNewUser()">Vytvořit účet</button>
      `);
    }

    async function submitNewUser() {
      await fetch('/api/users/create', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({
          username: document.getElementById('nu-user').value,
          display_name: document.getElementById('nu-name').value,
          password: document.getElementById('nu-pass').value,
          role: document.getElementById('nu-role').value,
        })
      });
      closeModal();
      await refreshBootstrap();
    }

    // --- TARIFY ---
    function renderPlans() {
      const grid = document.getElementById('plans-grid');
      const current = BOOT.config.plan;
      grid.innerHTML = Object.values(BOOT.plans).map(p => `
        <div class="unifi-node" style="${p.id===current ? 'border-color:var(--accent);' : ''}">
          <div style="display:flex; justify-content:space-between; align-items:center;">
            <strong>${p.name}</strong>
            ${p.id===current ? '<span class="badge badge-ok">AKTIVNÍ</span>' : `<span class="badge">${p.price_label}</span>`}
          </div>
          <div style="font-size:13px; color:var(--accent); margin:8px 0;">${Math.round(p.quota_mb/1024)} GB úložiště • až ${p.max_users} uživatelů</div>
          <div style="font-size:12px; color:var(--muted); margin-bottom:12px;">Moduly: ${p.modules.join(', ')}</div>
          ${p.id!==current ? `<button class="btn" onclick="requestPlanUpgrade('${p.id}')">Požádat o přechod na ${p.name}</button>` : ''}
        </div>
      `).join('');
    }

    async function requestPlanUpgrade(planId) {
      await fetch('/api/subscription/request-upgrade', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ requested_plan: planId })
      });
      alert("Požadavek na změnu tarifu byl odeslán do UniFi Fleet Control!");
    }

    // --- UNIFI FLEET CONTROL ---
    function renderFleet() {
      const grid = document.getElementById('fleet-nodes-grid');
      if (!grid) return;
      const nodes = Object.values(BOOT.fleet_nodes || {});
      grid.innerHTML = nodes.map(n => `
        <div class="unifi-node">
          <div style="display:flex; justify-content:space-between; align-items:center;">
            <div>
              <strong>${n.instance_name}</strong>
              <div style="font-size:11px; color:var(--muted);">ID: <code>${n.node_id}</code> • ${n.base_url || 'lokální'}</div>
            </div>
            <span class="badge ${n.status==='online' ? 'badge-ok' : 'badge-warn'}">${(n.status||'online').toUpperCase()}</span>
          </div>
          <div style="margin-top:12px; font-size:12px;">
            <div>Tarif: <strong>${(n.plan||'free').toUpperCase()}</strong> • Úložiště: ${n.storage_used_mb||0} / ${n.quota_mb||1024} MB</div>
            <div class="meter"><div class="meter-fill" style="width:${Math.min(100, Math.max(4, ((n.storage_used_mb||0)/(n.quota_mb||1024))*100))}%"></div></div>
            <div style="color:var(--muted);">Uživatelé: ${n.users_count||1} • Soubory: ${n.files_count||0}</div>
          </div>
          <div style="display:flex; gap:6px; flex-wrap:wrap; margin-top:12px;">
            <select style="width:auto; padding:6px 10px; font-size:12px;" onchange="remoteUpdateNode('${n.node_id}', this.value, false)">
              ${Object.keys(BOOT.plans).map(pk => `<option value="${pk}" ${pk===n.plan?'selected':''}>Tarif: ${pk.toUpperCase()}</option>`).join('')}
            </select>
            ${n.base_url ? `<a class="btn" style="padding:6px 10px; font-size:12px;" href="${n.base_url}" target="_blank">🌐 Otevřít</a>` : ''}
            ${n.node_id !== 'master' ? `<button class="btn btn-danger" style="padding:6px 10px; font-size:12px;" onclick="remoteUpdateNode('${n.node_id}', '${n.plan}', true)">🔄 Reset průvodce</button>` : ''}
          </div>
        </div>
      `).join('');

      const orders = BOOT.fleet_orders || [];
      document.getElementById('fleet-orders-list').innerHTML = orders.length ? orders.map(o => `
        <div style="padding:8px 0; border-bottom:1px solid var(--border); display:flex; justify-content:space-between; align-items:center;">
          <span>Uzel <strong>${o.node_id}</strong> žádá o <strong>${o.requested_plan.toUpperCase()}</strong></span>
          <button class="btn btn-primary" style="padding:4px 10px; font-size:11px;" onclick="resolveOrder('${o.id}', '${o.node_id}', '${o.requested_plan}')">Schválit</button>
        </div>
      `).join('') : 'Žádné nevyřízené požadavky.';

      const errs = BOOT.fleet_errors || [];
      document.getElementById('fleet-errors-list').innerHTML = errs.length ? errs.slice(0, 8).map(e => `
        <div style="padding:6px 0; border-bottom:1px solid var(--border); font-size:12px;">
          <strong style="color:#fca5a5;">[${e.node_id}]</strong> ${e.path}: ${e.message}
        </div>
      `).join('') : 'Všechny uzly běží bez chyb.';
    }

    function openProvisionModal() {
      openModal(`
        <h3 style="margin:0 0 8px;">Nasadit nový klientský server</h3>
        <p style="font-size:12px; color:var(--muted); margin:0 0 14px;">Zadejte údaje nového serveru (např. apeko.onrender.com). Při prvním spuštění se zákazníkovi automaticky otevře Windows-style průvodce nastavením.</p>
        <div style="margin-bottom:10px;"><label style="font-size:12px;">NODE_ID (malá písmena bez mezer)</label><input class="input" id="pn-id" placeholder="apeko"></div>
        <div style="margin-bottom:10px;"><label style="font-size:12px;">Název serveru</label><input class="input" id="pn-name" placeholder="Apsko Cloud"></div>
        <div style="margin-bottom:10px;"><label style="font-size:12px;">URL adresa na Renderu</label><input class="input" id="pn-url" placeholder="https://apeko.onrender.com"></div>
        <div style="margin-bottom:14px;"><label style="font-size:12px;">Výchozí tarif</label>
          <select id="pn-plan">
            <option value="free">Free Starter (1 GB)</option>
            <option value="pro">Pro Creator (25 GB)</option>
            <option value="nxt_school">NXT School (250 GB)</option>
            <option value="enterprise">Enterprise (1 TB)</option>
          </select>
        </div>
        <button class="btn btn-primary" onclick="submitProvisionNode()">Vytvořit uzel a vygenerovat proměnné pro Render</button>
        <pre id="pn-env-out" style="display:none; margin-top:14px; padding:12px; border-radius:12px; background:rgba(0,0,0,0.4); font-size:12px; overflow-x:auto;"></pre>
      `);
    }

    async function submitProvisionNode() {
      const payload = {
        node_id: document.getElementById('pn-id').value.trim().toLowerCase(),
        instance_name: document.getElementById('pn-name').value.trim(),
        base_url: document.getElementById('pn-url').value.trim(),
        plan: document.getElementById('pn-plan').value,
      };
      const res = await fetch('/api/fleet/nodes/provision', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify(payload)
      });
      const data = await res.json();
      const out = document.getElementById('pn-env-out');
      out.style.display = 'block';
      out.textContent = data.env_block;
      await refreshBootstrap();
    }

    async function remoteUpdateNode(nodeId, plan, forceReset) {
      await fetch('/api/fleet/nodes/update', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ node_id: nodeId, plan, force_reset: forceReset })
      });
      await refreshBootstrap();
    }

    async function resolveOrder(orderId, nodeId, plan) {
      await fetch('/api/fleet/orders/resolve', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ order_id: orderId, node_id: nodeId, plan })
      });
      await refreshBootstrap();
    }

    // --- NASTAVENÍ ÚČTU & RESET ---
    async function saveAccountSettings() {
      await fetch('/api/account/update', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({
          display_name: document.getElementById('set-display').value,
          language: document.getElementById('set-lang').value,
          theme: document.getElementById('set-theme').value,
          pin: document.getElementById('set-pin').value,
        })
      });
      alert("Nastavení uloženo!");
      await refreshBootstrap();
    }

    async function factoryReset() {
      if (!confirm("Opravdu chcete provést tovární reset konfigurace a spustit znovu průvodce prvním nastavením?")) return;
      const res = await fetch('/api/account/factory-reset', { method: 'POST' });
      if (res.ok) window.location.href = '/setup';
    }

    function openWebDavInfo() {
      openModal(`
        <h3 style="margin:0 0 8px;">Připojení VaultGrid Pocket k PC (Windows 11)</h3>
        <p style="font-size:13px; color:var(--muted);">Svůj cloud můžete ovládat přímo z prohlížeče nebo jej připojit do Průzkumníka Windows bez administrátorských práv:</p>
        <div style="padding:12px; border-radius:12px; background:rgba(0,0,0,0.35); font-size:12px; line-height:1.7;">
          <div><strong>Uzel:</strong> ${BOOT.config.node_id}</div>
          <div><strong>Živý hosting složka:</strong> ${window.location.origin}/p/${BOOT.config.node_id}/</div>
          <div><strong>Klávesová zkratka v aplikaci:</strong> <code>Ctrl + K</code> pro rychlý příkazový panel</div>
        </div>
      `);
    }

    function openCmdPalette() {
      openModal(`
        <h3 style="margin:0 0 10px;">Rychlý příkazový panel (Ctrl + K)</h3>
        <div style="display:grid; gap:8px;">
          <button class="btn" onclick="closeModal(); switchView('pocket');">📁 Přejít do VaultGrid Pocket</button>
          <button class="btn" onclick="closeModal(); switchView('studio');">💻 Otevřít Code & Live Web Studio</button>
          <button class="btn" onclick="closeModal(); createFilePrompt();">📄 Vytvořit nový HTML / kód soubor</button>
          <button class="btn" onclick="closeModal(); switchView('settings');">⚙️ Nastavení účtu & Tovární reset</button>
        </div>
      `);
    }

    document.addEventListener('keydown', e => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        openCmdPalette();
      }
    });

    function openModal(html) {
      document.getElementById('modal-content').innerHTML = html;
      document.getElementById('modal-backdrop').classList.add('open');
    }
    function closeModal() { document.getElementById('modal-backdrop').classList.remove('open'); }

    async function refreshBootstrap() {
      const res = await fetch('/api/bootstrap');
      if (res.ok) {
        BOOT = await res.json();
        renderAll();
      }
    }

    async function logout() {
      await fetch('/api/auth/logout', { method: 'POST' });
      window.location.href = '/';
    }

    renderAll();
  </script>
</body>
</html>
"""

# ==============================================================================
# 10. HTTP ENDPOINTY (STRÁNKY & REST API)
# ==============================================================================
def build_bootstrap_payload(user: Dict[str, Any]) -> Dict[str, Any]:
    sync_with_fleet_master()
    safe_users = [
        {k: v for k, v in u.items() if k != "password_hash"}
        for u in STATE.get("users", [])
    ]
    return {
        "config": STATE["config"],
        "user": {k: v for k, v in user.items() if k != "password_hash"},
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
    return {"status": "ok", "node_id": NODE_ID, "version": APP_VERSION, "setup_completed": STATE["config"].get("setup_completed")}


@app.get("/", response_class=HTMLResponse)
def root_page(request: Request):
    # Pokud nový server ještě neprošel průvodcem prvního spuštění, otevře Windows-style OOBE Wizard
    if not STATE["config"].get("setup_completed", False):
        return RedirectResponse(url="/setup", status_code=302)

    user = current_user(request)
    if not user:
        page = (
            LOGIN_HTML
            .replace("__LIQUID_GLASS_CSS__", LIQUID_GLASS_CSS)
            .replace("__THEME__", html.escape(STATE["config"].get("theme", "dark")))
            .replace("__BRAND_MAIN__", html.escape(STATE["config"].get("instance_name", DEFAULT_INSTANCE_NAME)))
            .replace("__BRAND_SUB__", html.escape(STATE["config"].get("edition_tag", DEFAULT_EDITION_TAG)))
            .replace("__NODE_ID__", html.escape(NODE_ID))
        )
        return HTMLResponse(page)

    boot = build_bootstrap_payload(user)
    page = (
        DESKTOP_APP_HTML
        .replace("__LIQUID_GLASS_CSS__", LIQUID_GLASS_CSS)
        .replace("__THEME__", html.escape(user.get("theme") or STATE["config"].get("theme", "dark")))
        .replace("__BRAND_MAIN__", html.escape(STATE["config"].get("instance_name", DEFAULT_INSTANCE_NAME)))
        .replace("__BRAND_SUB__", html.escape(STATE["config"].get("edition_tag", DEFAULT_EDITION_TAG)))
        .replace("__NODE_ID__", html.escape(NODE_ID))
        .replace("__BOOTSTRAP_JSON__", json.dumps(boot, ensure_ascii=False))
    )
    return HTMLResponse(page)


@app.get("/setup", response_class=HTMLResponse)
def setup_page():
    page = (
        SETUP_WIZARD_HTML
        .replace("__LIQUID_GLASS_CSS__", LIQUID_GLASS_CSS)
        .replace("__NODE_ID__", html.escape(NODE_ID))
        .replace("__DEFAULT_NAME__", html.escape(STATE["config"].get("instance_name", DEFAULT_INSTANCE_NAME)))
        .replace("__DEFAULT_EDITION__", html.escape(STATE["config"].get("edition_tag", DEFAULT_EDITION_TAG)))
        .replace("__FLEET_MASTER__", html.escape(STATE["config"].get("fleet_master_url") or FLEET_MASTER_URL))
        .replace("__I18N_JSON__", json.dumps(I18N, ensure_ascii=False))
    )
    return HTMLResponse(page)


@app.post("/api/setup/complete")
async def complete_setup(request: Request):
    body = await request.json()
    lang = body.get("language", "cs")
    if lang not in I18N:
        lang = "cs"
    plan = body.get("plan", "free")
    if plan not in PLANS:
        plan = "free"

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
    adm_display = (body.get("admin_display") or "Správce").strip()
    adm_pin = (body.get("admin_pin") or "1234").strip()[:4]

    role = "superadmin" if IS_MASTER_NODE else "admin"
    existing = next((u for u in STATE["users"] if u["username"] == adm_user), None)
    if existing:
        existing["password_hash"] = hash_password(adm_pass)
        existing["display_name"] = adm_display
        existing["pin"] = adm_pin
        existing["language"] = lang
        existing["theme"] = STATE["config"]["theme"]
    else:
        STATE["users"].append({
            "id": f"u_{uuid.uuid4().hex[:6]}",
            "username": adm_user,
            "display_name": adm_display,
            "email": f"{adm_user}@{NODE_ID}.vaultgrid",
            "password_hash": hash_password(adm_pass),
            "role": role,
            "pin": adm_pin,
            "language": lang,
            "theme": STATE["config"]["theme"],
            "created_at": now_iso(),
        })

    save_state(STATE, sync_hf=True)
    sync_with_fleet_master()

    resp = JSONResponse({"ok": True})
    resp.set_cookie("vg_session", sign_session(adm_user, role), httponly=True, samesite="lax", max_age=86400 * 7)
    return resp


@app.post("/api/auth/login")
async def login_api(request: Request):
    body = await request.json()
    uname = (body.get("username") or "").strip()
    pw = body.get("password") or ""
    pw_hash = hash_password(pw)

    matched = next((u for u in STATE.get("users", []) if u["username"] == uname and u["password_hash"] == pw_hash), None)
    if not matched and IS_MASTER_NODE and uname == MASTER_ADMIN_USER and pw == MASTER_ADMIN_PASS:
        matched = {"username": MASTER_ADMIN_USER, "role": "superadmin"}

    if not matched:
        raise HTTPException(status_code=401, detail="Neplatné údaje")

    resp = JSONResponse({"ok": True})
    resp.set_cookie("vg_session", sign_session(matched["username"], matched["role"]), httponly=True, samesite="lax", max_age=86400 * 7)
    return resp


@app.post("/api/auth/logout")
def logout_api():
    resp = JSONResponse({"ok": True})
    resp.delete_cookie("vg_session")
    return resp


@app.get("/api/bootstrap")
def bootstrap_api(request: Request):
    user = require_user(request)
    return build_bootstrap_payload(user)


# --- SOUBORY & VAULTGRID POCKET ---
@app.post("/api/files/folder")
async def create_folder(request: Request):
    require_user(request)
    body = await request.json()
    name = (body.get("name") or "Nová složka").strip()
    STATE["files"].append({
        "id": f"fld_{uuid.uuid4().hex[:8]}",
        "name": name,
        "type": "folder",
        "parent_id": body.get("parent_id"),
        "locked": bool(body.get("locked", False)),
        "size_bytes": 0,
        "created_at": now_iso(),
        "updated_at": now_iso(),
    })
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/files/create")
async def create_text_file(request: Request):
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
        "size_bytes": len(content.encode("utf-8")),
        "hf_repo": HF_STORAGE_POOL[0],
        "hf_path": "",
        "inline_content": content,
        "created_at": now_iso(),
        "updated_at": now_iso(),
    })
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/files/upload")
async def upload_file(request: Request, file: UploadFile = File(...), parent_id: Optional[str] = Form(None)):
    require_user(request)
    raw = await file.read()
    quota_bytes = int(STATE["config"].get("quota_mb", 1024)) * 1024 * 1024
    if get_storage_used_bytes() + len(raw) > quota_bytes:
        raise HTTPException(status_code=403, detail="Překročena kvóta úložiště vašeho tarifu!")

    file_id = f"file_{uuid.uuid4().hex[:8]}"
    safe_name = os.path.basename(file.filename or "soubor.bin")
    local_path = os.path.join(LOCAL_BLOB_DIR, f"{file_id}_{safe_name}")
    with open(local_path, "wb") as f:
        f.write(raw)

    # Výběr repozitáře ze Storage Poolu
    repo_target = HF_STORAGE_POOL[len(STATE["files"]) % len(HF_STORAGE_POOL)]
    hf_path = f"tenants/{NODE_ID}/files/{file_id}_{safe_name}"
    uploaded_to_hf = False
    if hf_api:
        try:
            hf_api.upload_file(
                path_or_fileobj=local_path,
                path_in_repo=hf_path,
                repo_id=repo_target,
                repo_type=HF_REPO_TYPE,
                commit_message=f"Upload {safe_name} ({NODE_ID})",
            )
            uploaded_to_hf = True
        except Exception as exc:
            report_error_to_fleet("/api/files/upload", str(exc))

    slug = "".join(c if c.isalnum() or c == "-" else "-" for c in safe_name.lower().rsplit(".", 1)[0]).strip("-")
    STATE["files"].append({
        "id": file_id,
        "name": safe_name,
        "type": "file",
        "mime": file.content_type or mimetypes.guess_type(safe_name)[0] or "application/octet-stream",
        "parent_id": parent_id,
        "slug": slug,
        "size_bytes": len(raw),
        "hf_repo": repo_target if uploaded_to_hf else "",
        "hf_path": hf_path if uploaded_to_hf else "",
        "local_path": local_path,
        "created_at": now_iso(),
        "updated_at": now_iso(),
    })
    save_state(STATE, sync_hf=True)
    return {"ok": True, "id": file_id}


@app.post("/api/files/update")
async def update_text_file(request: Request):
    require_user(request)
    body = await request.json()
    fid = body.get("id")
    content = body.get("content", "")
    item = next((f for f in STATE["files"] if f["id"] == fid), None)
    if not item:
        raise HTTPException(status_code=404, detail="Soubor nenalezen")
    item["inline_content"] = content
    item["size_bytes"] = len(content.encode("utf-8"))
    item["updated_at"] = now_iso()
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/files/delete")
async def delete_file_or_folder(request: Request):
    require_user(request)
    body = await request.json()
    target_id = body.get("id")
    STATE["files"] = [f for f in STATE["files"] if f["id"] != target_id and f.get("parent_id") != target_id]
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.get("/api/files/raw/{file_id}")
def get_raw_file(file_id: str):
    item = next((f for f in STATE["files"] if f["id"] == file_id and f["type"] == "file"), None)
    if not item:
        raise HTTPException(status_code=404, detail="Soubor nenalezen")

    if "inline_content" in item and item["inline_content"] is not None:
        return Response(content=item["inline_content"], media_type=item.get("mime", "text/plain"))

    local_path = item.get("local_path")
    if local_path and os.path.exists(local_path):
        return StreamingResponse(open(local_path, "rb"), media_type=item.get("mime", "application/octet-stream"))

    if hf_hub_download and item.get("hf_path") and item.get("hf_repo"):
        try:
            dl = hf_hub_download(
                repo_id=item["hf_repo"],
                filename=item["hf_path"],
                repo_type=HF_REPO_TYPE,
                token=HF_TOKEN,
            )
            return StreamingResponse(open(dl, "rb"), media_type=item.get("mime", "application/octet-stream"))
        except Exception as exc:
            report_error_to_fleet(f"/api/files/raw/{file_id}", str(exc))

    raise HTTPException(status_code=404, detail="Obsah souboru není dostupný")


@app.post("/api/vault/verify-pin")
async def verify_vault_pin(request: Request):
    user = require_user(request)
    body = await request.json()
    if str(body.get("pin", "")).strip() == str(user.get("pin", "1234")):
        return {"ok": True}
    raise HTTPException(status_code=403, detail="Chybný PIN")


# --- ŽIVÝ HTML HOSTING (/p/{node_id}/{slug}/ i /p/{slug}/) ---
@app.get("/p/{node_slug}/{slug}/", response_class=HTMLResponse)
@app.get("/p/{slug}/", response_class=HTMLResponse)
def live_html_hosting(slug: str, node_slug: Optional[str] = None):
    item = next(
        (f for f in STATE["files"] if f["type"] == "file" and f.get("slug") == slug),
        None,
    )
    if not item:
        return HTMLResponse(f"<h2>Stránka '{html.escape(slug)}' nebyla na uzlu {html.escape(NODE_ID)} nalezena.</h2>", status_code=404)
    if "inline_content" in item:
        return HTMLResponse(item["inline_content"])
    return HTMLResponse("<p>Binární soubor nelze vykreslit jako HTML.</p>")


# --- UŽIVATELÉ, ROLE & NASTAVENÍ ÚČTU ---
@app.post("/api/users/create")
async def create_user_api(request: Request):
    user = require_user(request)
    if user.get("role") not in ("admin", "superadmin"):
        raise HTTPException(status_code=403, detail="Nedostatečná práva")
    body = await request.json()
    uname = (body.get("username") or "").strip()
    if not uname or any(u["username"] == uname for u in STATE["users"]):
        raise HTTPException(status_code=400, detail="Uživatel již existuje nebo je neplatný")
    STATE["users"].append({
        "id": f"u_{uuid.uuid4().hex[:6]}",
        "username": uname,
        "display_name": (body.get("display_name") or uname).strip(),
        "email": f"{uname}@{NODE_ID}.vaultgrid",
        "password_hash": hash_password(body.get("password") or "123456"),
        "role": body.get("role", "member"),
        "pin": "1234",
        "language": STATE["config"].get("language", "cs"),
        "theme": STATE["config"].get("theme", "dark"),
        "created_at": now_iso(),
    })
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/account/update")
async def update_account_api(request: Request):
    user = require_user(request)
    body = await request.json()
    target = next((u for u in STATE["users"] if u["username"] == user["username"]), None)
    if target:
        if body.get("display_name"):
            target["display_name"] = body["display_name"].strip()
        if body.get("language") in I18N:
            target["language"] = body["language"]
            STATE["config"]["language"] = body["language"]
        if body.get("theme"):
            target["theme"] = body["theme"]
            STATE["config"]["theme"] = body["theme"]
        if body.get("pin") and len(str(body["pin"]).strip()) == 4:
            target["pin"] = str(body["pin"]).strip()
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/account/factory-reset")
def factory_reset_api(request: Request):
    user = require_user(request)
    if user.get("role") not in ("admin", "superadmin"):
        raise HTTPException(status_code=403, detail="Pouze správce může provést tovární reset")
    STATE["config"]["setup_completed"] = False
    save_state(STATE, sync_hf=True)
    resp = JSONResponse({"ok": True})
    resp.delete_cookie("vg_session")
    return resp


@app.post("/api/subscription/request-upgrade")
async def request_upgrade_api(request: Request):
    require_user(request)
    body = await request.json()
    order = {
        "id": f"ord_{uuid.uuid4().hex[:6]}",
        "node_id": NODE_ID,
        "instance_name": STATE["config"].get("instance_name"),
        "requested_plan": body.get("requested_plan", "pro"),
        "created_at": now_iso(),
    }
    if IS_MASTER_NODE:
        STATE.setdefault("fleet_orders", []).insert(0, order)
        save_state(STATE, sync_hf=True)
    else:
        master_url = (STATE["config"].get("fleet_master_url") or FLEET_MASTER_URL).strip().rstrip("/")
        if master_url:
            _post_json_quiet(f"{master_url}/api/fleet/orders", order)
    return {"ok": True}


# --- UNIFI FLEET CONTROL API ---
def _check_fleet_token(request: Request) -> None:
    tok = request.headers.get("X-Fleet-Token", "")
    if FLEET_SYNC_TOKEN and tok != FLEET_SYNC_TOKEN:
        raise HTTPException(status_code=401, detail="Neplatný FLEET_SYNC_TOKEN")


@app.post("/api/fleet/heartbeat")
async def fleet_heartbeat_api(request: Request):
    _check_fleet_token(request)
    body = await request.json()
    nid = (body.get("node_id") or "").strip().lower()
    if not nid:
        raise HTTPException(status_code=400, detail="Chybí node_id")

    nodes = STATE.setdefault("fleet_nodes", {})
    existing = nodes.get(nid, {})
    directive = {
        "plan": existing.get("plan") or body.get("plan", "free"),
        "quota_mb": existing.get("quota_mb") or body.get("quota_mb", 1024),
        "modules": existing.get("modules") or body.get("modules", []),
        "force_reset": bool(existing.get("force_reset", False)),
    }
    body["plan"] = directive["plan"]
    body["quota_mb"] = directive["quota_mb"]
    body["modules"] = directive["modules"]
    body["force_reset"] = False
    body["last_seen"] = now_iso()
    nodes[nid] = body
    save_state(STATE, sync_hf=False)
    return {"ok": True, "directive": directive}


@app.post("/api/fleet/orders")
async def fleet_receive_order(request: Request):
    _check_fleet_token(request)
    body = await request.json()
    STATE.setdefault("fleet_orders", []).insert(0, body)
    save_state(STATE, sync_hf=True)
    return {"ok": True}


@app.post("/api/fleet/error")
async def fleet_receive_error(request: Request):
    _check_fleet_token(request)
    body = await request.json()
    STATE.setdefault("fleet_errors", []).insert(0, body)
    STATE["fleet_errors"] = STATE["fleet_errors"][:100]
    save_state(STATE, sync_hf=False)
    return {"ok": True}


@app.post("/api/fleet/nodes/provision")
async def fleet_provision_node(request: Request):
    user = require_user(request)
    if not (IS_MASTER_NODE or user.get("role") == "superadmin"):
        raise HTTPException(status_code=403, detail="Pouze Master SuperAdmin")
    body = await request.json()
    nid = (body.get("node_id") or "novy-uzel").strip().lower()
    plan = body.get("plan", "free")
    if plan not in PLANS:
        plan = "free"

    STATE.setdefault("fleet_nodes", {})[nid] = {
        "node_id": nid,
        "instance_name": body.get("instance_name") or f"VaultGrid ({nid})",
        "edition": "by VaultGrid",
        "base_url": body.get("base_url") or f"https://{nid}.onrender.com",
        "plan": plan,
        "quota_mb": PLANS[plan]["quota_mb"],
        "modules": PLANS[plan]["modules"],
        "status": "setup_pending",
        "version": APP_VERSION,
        "storage_used_mb": 0,
        "users_count": 0,
        "files_count": 0,
        "force_reset": False,
        "last_seen": now_iso(),
    }
    save_state(STATE, sync_hf=True)

    master_url = PUBLIC_URL or "https://vault-grid.onrender.com"
    env_block = (
        f"NODE_ID={nid}\n"
        f"FLEET_MASTER_URL={master_url}\n"
        f"FLEET_SYNC_TOKEN={FLEET_SYNC_TOKEN}\n"
        f"HF_TOKEN={HF_TOKEN or '<tvuj_hf_token>'}\n"
        f"HF_REPO_ID={HF_REPO_ID}\n"
    )
    return {"ok": True, "env_block": env_block}


@app.post("/api/fleet/nodes/update")
async def fleet_update_node(request: Request):
    user = require_user(request)
    if not (IS_MASTER_NODE or user.get("role") == "superadmin"):
        raise HTTPException(status_code=403, detail="Pouze Master SuperAdmin")
    body = await request.json()
    nid = (body.get("node_id") or "").strip().lower()
    node = STATE.setdefault("fleet_nodes", {}).get(nid)
    if not node:
        raise HTTPException(status_code=404, detail="Uzel nenalezen")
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
async def fleet_resolve_order(request: Request):
    user = require_user(request)
    if not (IS_MASTER_NODE or user.get("role") == "superadmin"):
        raise HTTPException(status_code=403, detail="Pouze Master SuperAdmin")
    body = await request.json()
    oid = body.get("order_id")
    nid = body.get("node_id")
    plan = body.get("plan", "pro")
    STATE["fleet_orders"] = [o for o in STATE.get("fleet_orders", []) if o.get("id") != oid]
    if nid in STATE.get("fleet_nodes", {}) and plan in PLANS:
        STATE["fleet_nodes"][nid]["plan"] = plan
        STATE["fleet_nodes"][nid]["quota_mb"] = PLANS[plan]["quota_mb"]
        STATE["fleet_nodes"][nid]["modules"] = PLANS[plan]["modules"]
    save_state(STATE, sync_hf=True)
    return {"ok": True}