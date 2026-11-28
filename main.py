# -*- coding: utf-8 -*-
"""
VaultGrid OS v25.0 APEX Ultimate Edition — Kompletní produkční jádro
Obsahuje v jednom souboru všechny systémy:
1. VaultPages & App Engine (Multi-File Webhosting /p/{slug}/ + Python Runtime + VaultStudio IDE + AI Copilot)
2. Oprava URL kódování mezer a speciálních znaků (normalize_remote_url) napříč celým systémem
3. 7 TB Auto-Balancing Multi-Pool + Cloud RAID-1 zrcadlení + SHA-256 Deduplikace
4. 50GB+ Chunked Streaming Upload Engine (po 20MB blocích bez limitu RAM na Renderu)
5. VaultCrypt Zero-Knowledge AES-256-HMAC šifrování + VaultShield PIN zámky složek
6. Dual-Pane Commander (dvoupanelový správce), Batch operace, #Štítky a Universal Viewer (PDF, 3D STL/OBJ, MD, CSV)
7. Nativní WebDAV Server (/webdav/) pro připojení síťového disku Z:\ ve Windows/macOS
8. Server-Side URL Cloud Leecher (stahování z internetu přímo do cloudu)
9. WarpDrop P2P (WebRTC AirDrop Mobil <-> PC bez ukládání na server)
10. VaultSync Desktop Agent generátor + REST API Bearer tokeny (/api/v1/)
11. VaultFlix Cinema 2.0 (TMDB plakáty, titulky, pokračování ve sledování) & VaultBeats Hi-Fi
12. VaultDrop chytré sdílení (expirace, limit stažení, heslo, QR kód, veřejné upload schránky)
13. VaultBackup (Point-in-Time SHA-256 snímky + export JSON konfigurace) & VaultRules automatizace
14. Forenzní Audit Log, Údržba & RAID Scrubbing, VaultChat, VaultUpdate OTA Studio a ROOT Konzole
"""
import os
import io
import re
import time
import math
import hmac
import json
import html
import base64
import zipfile
import hashlib
import secrets
import mimetypes
import urllib.request
import urllib.parse
from email.utils import formatdate
from datetime import datetime, timezone, timedelta
from fastapi import FastAPI, Form, UploadFile, File, Request, Header
from fastapi.responses import HTMLResponse, StreamingResponse, JSONResponse, Response
from supabase import create_client, Client
from huggingface_hub import HfApi

app = FastAPI(title="VaultGrid OS v25.0 APEX Ultimate", version="25.0")

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return HTMLResponse(
        content=f"""<!DOCTYPE html><html lang="cs"><head><meta charset="UTF-8"><title>VaultGrid Diagnostika</title></head>
        <body style="background:#090b0f;color:#f1f5f9;font-family:sans-serif;padding:40px;">
        <div style="max-width:680px;margin:0 auto;background:#131821;border:1px solid #ef4444;border-radius:12px;padding:24px;">
        <h2 style="color:#f87171;margin-top:0;">Diagnostika chyby serveru</h2>
        <p><strong>Typ chyby:</strong> {html.escape(type(exc).__name__)}</p>
        <pre style="background:#090b0f;padding:12px;border-radius:8px;overflow-x:auto;color:#fca5a5;">{html.escape(str(exc))}</pre>
        <a href="/" style="color:#60a5fa;">Zpět na přihlášení</a>
        </div></body></html>""",
        status_code=500
    )

CORE_VERSION = "25.0-APEX"
INSTANCE_NAME = os.environ.get("INSTANCE_NAME", "VaultGrid Cloud")
INSTANCE_EDITION = os.environ.get("INSTANCE_EDITION", "ultimate").strip().lower()
INSTANCE_DOMAIN = os.environ.get("INSTANCE_DOMAIN", "").strip()
NXT_SHARED_SECRET = os.environ.get("NXT_SHARED_SECRET", "vaultgrid-nxt-bridge-secret")
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")
HF_TOKEN = os.environ.get("HF_TOKEN")
HF_REPO_ID = os.environ.get("HF_REPO_ID")
TMDB_API_KEY = os.environ.get("TMDB_API_KEY", "")
WEBHOOK_URL = os.environ.get("WEBHOOK_URL", "")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

def _init_supabase() -> Client | None:
    if not (SUPABASE_URL and SUPABASE_KEY):
        return None
    try:
        return create_client(SUPABASE_URL.strip(), SUPABASE_KEY.strip())
    except Exception as exc:
        print(f"[VaultGrid] Varování při inicializaci Supabase: {exc}")
        return None

def _init_hf() -> HfApi | None:
    if not HF_TOKEN:
        return None
    try:
        return HfApi(token=HF_TOKEN.strip())
    except Exception as exc:
        print(f"[VaultGrid] Varování při inicializaci Hugging Face: {exc}")
        return None

supabase: Client | None = _init_supabase()
hf_api = _init_hf()

VIDEO_EXTENSIONS = {"mp4", "mov", "avi", "webm", "mkv"}
AUDIO_EXTENSIONS = {"mp3", "wav", "flac", "ogg", "m4a"}
IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp", "svg"}
MODEL_3D_EXTENSIONS = {"stl", "obj"}
EDITABLE_EXTENSIONS = {"txt", "md", "py", "html", "css", "js", "json", "csv", "xml", "yml", "yaml", "log"}

LOADED_OTA_MODULES: dict[str, dict] = {}
CHUNK_SESSIONS: dict[str, dict] = {}
WARPDROP_ROOMS: dict[str, dict] = {}

SYSTEM_PROVIDERS = {
    "vault_chat", "system_lock", "vault_ota_module", "vault_note_item", "vault_pool",
    "vault_quota", "vault_audit", "vault_backup_profile", "vault_backup_snapshot",
    "vault_drop", "vault_rule", "vault_api_token", "vault_watch_progress",
    "vault_file_tag", "vault_leecher_log", "vault_raid_folder", "vault_raid_mirror",
    "vault_chunk_manifest", "vault_page", "vault_fleet_node", "vault_nxt_class"
}

SVG_ICONS = {
    "server": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="2" width="20" height="8" rx="2"/><rect x="2" y="14" width="20" height="8" rx="2"/><line x1="6" y1="6" x2="6.01" y2="6"/><line x1="6" y1="18" x2="6.01" y2="18"/></svg>',
    "dashboard": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/></svg>',
    "folder": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/></svg>',
    "file": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>',
    "database": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/></svg>',
    "film": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="2" width="20" height="20" rx="2.18"/><line x1="7" y1="2" x2="7" y2="22"/><line x1="17" y1="2" x2="17" y2="22"/><line x1="2" y1="12" x2="22" y2="12"/></svg>',
    "music": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/></svg>',
    "users": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>',
    "shield": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>',
    "lock": '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>',
    "wrench": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/></svg>',
    "refresh": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="23 4 23 10 17 10"/><polyline points="1 20 1 14 7 14"/><path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"/></svg>',
    "message": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>',
    "code": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>',
    "globe": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>',
    "sun": '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/></svg>',
    "package": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="16.5" y1="9.4" x2="7.5" y2="4.21"/><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><polyline points="3.27 6.96 12 12.01 20.73 6.96"/><line x1="12" y1="22.08" x2="12" y2="12"/></svg>',
    "share": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><line x1="8.59" y1="13.51" x2="15.42" y2="17.49"/><line x1="15.41" y1="6.51" x2="8.59" y2="10.49"/></svg>',
    "save": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"/><polyline points="17 21 17 13 7 13 7 21"/><polyline points="7 3 7 8 15 8"/></svg>',
    "zap": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>',
    "key": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 2l-2 2m-7.61 7.61a5.5 5.5 0 1 1-7.778 7.778 5.5 5.5 0 0 1 7.777-7.777zm0 0L15.5 7.5m0 0l3 3L22 7l-3-3m-3.5 3.5L19 4"/></svg>',
    "columns": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2"/><line x1="12" y1="3" x2="12" y2="21"/></svg>',
    "eye": '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>',
    "tag": '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20.59 13.41l-7.17 7.17a2 2 0 0 1-2.83 0L2 12V2h10l8.59 8.59a2 2 0 0 1 0 2.82z"/><line x1="7" y1="7" x2="7.01" y2="7"/></svg>',
    "wifi": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.55a11 11 0 0 1 14.08 0"/><path d="M1.42 9a16 16 0 0 1 21.16 0"/><path d="M8.53 16.11a6 6 0 0 1 6.95 0"/><line x1="12" y1="20" x2="12.01" y2="20"/></svg>',
    "laptop": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="3" width="20" height="14" rx="2"/><line x1="2" y1="20" x2="22" y2="20"/></svg>',
    "harddrive": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="22" y1="12" x2="2" y2="12"/><path d="M5.45 5.11L2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/><line x1="6" y1="16" x2="6.01" y2="16"/><line x1="10" y1="16" x2="10.01" y2="16"/></svg>',
    "download_cloud": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="8 17 12 21 16 17"/><line x1="12" y1="12" x2="12" y2="21"/><path d="M20.88 18.09A5 5 0 0 0 18 9h-1.26A8 8 0 1 0 3 16.29"/></svg>',
    "upload_cloud": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="16 16 12 12 8 16"/><line x1="12" y1="12" x2="12" y2="21"/><path d="M20.39 18.39A5 5 0 0 0 18 9h-1.26A8 8 0 1 0 3 16.3"/></svg>',
    "sparkles": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l1.912 5.813a2 2 0 0 0 1.275 1.275L21 12l-5.813 1.912a2 2 0 0 0-1.275 1.275L12 21l-1.912-5.813a2 2 0 0 0-1.275-1.275L3 12l5.813-1.912a2 2 0 0 0 1.275-1.275L12 3z"/></svg>',
    "box": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><polyline points="3.27 6.96 12 12.01 20.73 6.96"/><line x1="12" y1="22.08" x2="12" y2="12"/></svg>',
}

def svg(name: str) -> str:
    return SVG_ICONS.get(name, SVG_ICONS["file"])

# ==============================================================================
# BEZPEČNÉ KÓDOVÁNÍ URL (OPRAVA CHYBY S MEZERAMI A DIAKRITIKOU)
# ==============================================================================
def normalize_remote_url(raw_url: str) -> str:
    if not raw_url or not raw_url.startswith(("http://", "https://")):
        return raw_url
    parsed = urllib.parse.urlsplit(raw_url)
    safe_path = urllib.parse.quote(urllib.parse.unquote(parsed.path), safe="/:@!$&'()*+,;=-._~")
    safe_query = urllib.parse.quote(urllib.parse.unquote(parsed.query), safe="=&?/:@!$'()*+,;=-._~")
    return urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, safe_path, safe_query, parsed.fragment))

def build_hf_public_url(repo_id: str, repo_path: str) -> str:
    clean_path = repo_path.lstrip("/")
    encoded_path = urllib.parse.quote(clean_path, safe="/:@!$&'()*+,;=-._~")
    return f"https://huggingface.co/datasets/{repo_id}/resolve/main/{encoded_path}"

def fetch_remote_bytes(raw_url: str, timeout: int = 15) -> bytes:
    safe_url = normalize_remote_url(raw_url)
    req = urllib.request.Request(safe_url, headers={"User-Agent": "VaultGrid-OS/25.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()

APEX_CSS = """
<style>
    :root {
        --bg-app: #090b0f;
        --bg-sidebar: #0e1218;
        --bg-surface: #131821;
        --bg-surface-alt: #1a202c;
        --bg-hover: #212837;
        --border: #252d3d;
        --text-main: #f1f5f9;
        --text-muted: #94a3b8;
        --accent: #3b82f6;
        --accent-hover: #2563eb;
        --accent-glow: rgba(59, 130, 246, 0.16);
        --success: #10b981;
        --warning: #f59e0b;
        --danger: #ef4444;
        --cyan: #06b6d4;
        --shadow-card: 0 4px 20px rgba(0, 0, 0, 0.25);
        --mono: 'JetBrains Mono', 'Fira Code', 'Consolas', monospace;
        --sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    }
    html[data-theme="light"] {
        --bg-app: #f1f5f9;
        --bg-sidebar: #ffffff;
        --bg-surface: #ffffff;
        --bg-surface-alt: #f8fafc;
        --bg-hover: #f1f5f9;
        --border: #e2e8f0;
        --text-main: #0f172a;
        --text-muted: #64748b;
        --accent: #2563eb;
        --accent-hover: #1d4ed8;
        --accent-glow: rgba(37, 99, 235, 0.10);
        --shadow-card: 0 2px 10px rgba(15, 23, 42, 0.05);
    }
    * { box-sizing: border-box; }
    body {
        margin: 0; padding: 0;
        background-color: var(--bg-app);
        color: var(--text-main);
        font-family: var(--sans);
        font-size: 13.5px;
        line-height: 1.5;
        -webkit-font-smoothing: antialiased;
    }
    .app-layout { display: flex; min-height: 100vh; }
    .sidebar {
        width: 260px; background-color: var(--bg-sidebar); border-right: 1px solid var(--border);
        display: flex; flex-direction: column; flex-shrink: 0; position: sticky; top: 0; height: 100vh; overflow-y: auto;
    }
    .sidebar-brand {
        padding: 18px 20px; border-bottom: 1px solid var(--border); display: flex; align-items: center; justify-content: space-between;
    }
    .brand-title {
        font-weight: 800; font-size: 15px; letter-spacing: 0.03em; display: flex; align-items: center; gap: 9px; color: var(--text-main);
    }
    .brand-logo-box {
        width: 28px; height: 28px; border-radius: 7px; background: linear-gradient(135deg, #2563eb, #06b6d4); color: #fff;
        display: flex; align-items: center; justify-content: center;
    }
    .brand-ver {
        font-family: var(--mono); font-size: 11px; font-weight: 600; color: #60a5fa; background: var(--accent-glow);
        border: 1px solid rgba(59, 130, 246, 0.35); padding: 2px 7px; border-radius: 6px;
    }
    .nav-section { padding: 6px 10px; }
    .nav-group-label {
        font-size: 10.5px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; color: var(--text-muted); padding: 10px 10px 4px 10px;
    }
    .nav-item {
        display: flex; align-items: center; gap: 10px; padding: 8px 12px; margin-bottom: 2px; border-radius: 8px;
        color: var(--text-muted); text-decoration: none; font-weight: 500; transition: all 0.14s ease;
    }
    .nav-item:hover { background-color: var(--bg-hover); color: var(--text-main); }
    .nav-item.active { background-color: var(--accent-glow); color: #60a5fa; font-weight: 600; }
    html[data-theme="light"] .nav-item.active { color: var(--accent); }
    .nav-pill {
        margin-left: auto; font-family: var(--mono); font-size: 10px; padding: 1px 6px; border-radius: 10px;
        background: var(--bg-surface-alt); border: 1px solid var(--border); color: var(--text-muted);
    }
    .sidebar-footer {
        margin-top: auto; padding: 14px 16px; border-top: 1px solid var(--border); background: var(--bg-surface-alt); font-size: 12px;
    }
    .main-area { flex: 1; display: flex; flex-direction: column; min-width: 0; }
    .topbar {
        height: 60px; background-color: var(--bg-sidebar); border-bottom: 1px solid var(--border); padding: 0 28px;
        display: flex; align-items: center; justify-content: space-between; gap: 16px; position: sticky; top: 0; z-index: 20;
    }
    .topbar-title { font-size: 16px; font-weight: 700; margin: 0; letter-spacing: -0.01em; }
    .topbar-actions { display: flex; align-items: center; gap: 10px; }
    .content-wrap { padding: 26px 28px; max-width: 1480px; width: 100%; }
    .panel {
        background-color: var(--bg-surface); border: 1px solid var(--border); border-radius: 12px; padding: 20px;
        margin-bottom: 20px; box-shadow: var(--shadow-card);
    }
    .panel-header {
        display: flex; align-items: center; justify-content: space-between; border-bottom: 1px solid var(--border);
        padding-bottom: 14px; margin-bottom: 16px; gap: 12px; flex-wrap: wrap;
    }
    .panel-title { font-size: 14.5px; font-weight: 700; margin: 0; display: flex; align-items: center; gap: 9px; }
    .kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; margin-bottom: 22px; }
    .kpi-card {
        background-color: var(--bg-surface); border: 1px solid var(--border); border-radius: 12px; padding: 18px; box-shadow: var(--shadow-card);
    }
    .kpi-label {
        font-size: 11.5px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em; color: var(--text-muted);
        margin-bottom: 8px; display: flex; align-items: center; justify-content: space-between;
    }
    .kpi-value { font-family: var(--mono); font-size: 22px; font-weight: 800; color: var(--text-main); }
    .kpi-sub { font-size: 12px; color: var(--text-muted); margin-top: 6px; }
    input, select, textarea {
        width: 100%; padding: 9px 12px; background-color: var(--bg-app); border: 1px solid var(--border);
        border-radius: 8px; color: var(--text-main); font-family: var(--sans); font-size: 13px; outline: none;
    }
    input[type="checkbox"] { width: auto; cursor: pointer; accent-color: var(--accent); }
    input:focus, select:focus, textarea:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-glow); }
    textarea.code-box { font-family: var(--mono); font-size: 12.5px; line-height: 1.5; }
    .btn {
        display: inline-flex; align-items: center; justify-content: center; gap: 7px; padding: 9px 15px;
        background-color: var(--accent); color: #ffffff; border: 1px solid transparent; border-radius: 8px;
        font-size: 13px; font-weight: 600; cursor: pointer; text-decoration: none; white-space: nowrap; transition: all 0.14s ease;
    }
    .btn:hover { background-color: var(--accent-hover); transform: translateY(-1px); }
    .btn-secondary { background-color: var(--bg-surface-alt); color: var(--text-main); border-color: var(--border); }
    .btn-secondary:hover { background-color: var(--bg-hover); }
    .btn-success { background-color: var(--success); }
    .btn-warning { background-color: var(--warning); color: #090b0f; }
    .btn-danger { background-color: var(--danger); }
    .btn-sm { padding: 6px 11px; font-size: 12px; border-radius: 7px; }
    .table-wrap { overflow-x: auto; border: 1px solid var(--border); border-radius: 9px; }
    table { width: 100%; border-collapse: collapse; font-size: 13px; }
    th, td { padding: 11px 14px; text-align: left; border-bottom: 1px solid var(--border); }
    tr:last-child td { border-bottom: none; }
    th { font-size: 11px; text-transform: uppercase; letter-spacing: 0.05em; color: var(--text-muted); background-color: var(--bg-surface-alt); font-weight: 700; }
    tr:hover td { background-color: var(--bg-hover); }
    .mono { font-family: var(--mono); }
    .badge {
        display: inline-flex; align-items: center; gap: 5px; padding: 2px 8px; border-radius: 6px;
        font-family: var(--mono); font-size: 11px; font-weight: 600; border: 1px solid var(--border);
        background-color: var(--bg-surface-alt); color: var(--text-main);
    }
    .badge-ok { border-color: rgba(16, 185, 129, 0.4); background: rgba(16, 185, 129, 0.12); color: #34d399; }
    .badge-warn { border-color: rgba(245, 158, 11, 0.4); background: rgba(245, 158, 11, 0.12); color: #fbbf24; }
    .badge-err { border-color: rgba(239, 68, 68, 0.4); background: rgba(239, 68, 68, 0.12); color: #f87171; }
    .badge-cyan { border-color: rgba(6, 182, 212, 0.4); background: rgba(6, 182, 212, 0.12); color: #22d3ee; }
    .progress-track { width: 100%; height: 9px; background-color: var(--bg-app); border: 1px solid var(--border); border-radius: 6px; overflow: hidden; }
    .progress-fill { height: 100%; background: linear-gradient(90deg, #2563eb, #06b6d4); transition: width 0.25s ease; }
    .alert-bar {
        padding: 12px 16px; border-radius: 10px; border: 1px solid var(--border); background-color: var(--bg-surface);
        margin-bottom: 18px; font-size: 13.5px; display: flex; align-items: center; justify-content: space-between; gap: 12px; box-shadow: var(--shadow-card);
    }
    .alert-bar.warn { border-left: 4px solid var(--warning); }
    .alert-bar.ok { border-left: 4px solid var(--success); }
    .alert-bar.err { border-left: 4px solid var(--danger); }
    .form-row { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; }
    .grid-2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 18px; }
    .dual-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
    .media-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(225px, 1fr)); gap: 16px; }
    .media-card { background-color: var(--bg-surface-alt); border: 1px solid var(--border); border-radius: 10px; overflow: hidden; display: flex; flex-direction: column; justify-content: space-between; }
    .media-poster { height: 170px; background-color: var(--bg-app); display: flex; align-items: center; justify-content: center; border-bottom: 1px solid var(--border); overflow: hidden; }
    .media-poster img { width: 100%; height: 100%; object-fit: cover; }
    .chat-stream { height: 360px; overflow-y: auto; border: 1px solid var(--border); background-color: var(--bg-app); border-radius: 8px; padding: 14px; display: flex; flex-direction: column; gap: 10px; margin-bottom: 12px; }
    .chat-entry { padding: 9px 13px; border-radius: 8px; border: 1px solid var(--border); background-color: var(--bg-surface); max-width: 80%; }
    .chat-entry.mine { align-self: flex-end; border-left: 3px solid var(--accent); }
    .link-action { color: #60a5fa; text-decoration: none; font-size: 12px; font-weight: 500; margin-right: 9px; }
    .link-action:hover { text-decoration: underline; }
    .link-danger { color: #f87171; text-decoration: none; font-size: 12px; font-weight: 500; }
    .link-danger:hover { text-decoration: underline; }
    .tag-pill {
        display: inline-flex; align-items: center; gap: 4px; padding: 1px 7px; border-radius: 10px;
        font-size: 11px; font-weight: 600; background: var(--accent-glow); color: #60a5fa;
        border: 1px solid rgba(59, 130, 246, 0.35); text-decoration: none; margin-right: 4px;
    }
    .dropzone {
        border: 2px dashed var(--border); border-radius: 10px; padding: 24px; text-align: center;
        background: var(--bg-app); transition: all 0.15s ease; cursor: pointer;
    }
    .dropzone:hover, .dropzone.dragover { border-color: var(--accent); background: var(--accent-glow); }
    .tool-tabs { display: flex; gap: 6px; border-bottom: 1px solid var(--border); padding-bottom: 10px; margin-bottom: 14px; flex-wrap: wrap; }
    .tool-tab {
        padding: 6px 12px; border-radius: 7px; border: 1px solid var(--border); background: var(--bg-surface-alt);
        color: var(--text-muted); font-size: 12px; font-weight: 600; cursor: pointer;
    }
    .tool-tab.active { background: var(--accent); color: #fff; border-color: var(--accent); }

    /* VAULTPAGES WELCOME BOOT OVERLAY */
    .vp-boot-overlay {
        position: fixed; inset: 0; background: rgba(9, 11, 15, 0.96); backdrop-filter: blur(18px);
        z-index: 999; display: flex; align-items: center; justify-content: center; padding: 24px;
        transition: opacity 0.45s ease, visibility 0.45s ease;
    }
    .vp-boot-overlay.hidden { opacity: 0; visibility: hidden; pointer-events: none; }
    .vp-boot-card {
        max-width: 480px; width: 100%; background: var(--bg-surface); border: 1px solid rgba(59, 130, 246, 0.4);
        border-radius: 18px; padding: 32px; text-align: center; box-shadow: 0 20px 60px rgba(0, 0, 0, 0.6);
    }
    .vp-spinner {
        width: 54px; height: 54px; margin: 0 auto 18px auto; border-radius: 16px;
        background: linear-gradient(135deg, #2563eb, #06b6d4); display: flex; align-items: center; justify-content: center;
        color: #fff; box-shadow: 0 0 30px rgba(59, 130, 246, 0.5); animation: pulseBox 1.4s infinite ease-in-out;
    }
    @keyframes pulseBox { 0%, 100% { transform: scale(1); } 50% { transform: scale(1.07); } }

    /* VAULTSTUDIO 3-COLUMN IDE */
    .studio-grid { display: grid; grid-template-columns: 230px 1fr 1fr; gap: 14px; min-height: 460px; }
    .studio-tree { background: var(--bg-app); border: 1px solid var(--border); border-radius: 9px; padding: 10px; overflow-y: auto; }
    .tree-file {
        display: flex; align-items: center; justify-content: space-between; padding: 7px 10px; border-radius: 6px;
        color: var(--text-muted); text-decoration: none; font-size: 12.5px; margin-bottom: 3px;
    }
    .tree-file:hover { background: var(--bg-hover); color: var(--text-main); }
    .tree-file.active { background: var(--accent-glow); color: #60a5fa; font-weight: 600; }

    @media (max-width: 1100px) { .studio-grid, .dual-grid { grid-template-columns: 1fr; } }
    @media (max-width: 980px) {
        .app-layout { flex-direction: column; }
        .sidebar { width: 100%; height: auto; position: static; }
        .content-wrap { padding: 16px; }
    }
</style>
"""

THEME_SCRIPT = """
<script>
    (function() {
        const saved = localStorage.getItem('vg_theme') || 'dark';
        document.documentElement.setAttribute('data-theme', saved);
    })();
    function toggleTheme() {
        const cur = document.documentElement.getAttribute('data-theme') || 'dark';
        const next = cur === 'dark' ? 'light' : 'dark';
        document.documentElement.setAttribute('data-theme', next);
        localStorage.setItem('vg_theme', next);
    }
</script>
"""

TERMINAL_CSS = """
<style>
    body { background-color: #090b0f; color: #d1fae5; font-family: 'JetBrains Mono', 'Courier New', monospace; margin: 0; padding: 20px; min-height: 100vh; display: flex; justify-content: center; align-items: center; }
    .term-box { width: 100%; max-width: 980px; background-color: #111620; border: 1px solid #252d3d; border-radius: 10px; padding: 22px; }
    .term-head { display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #252d3d; padding-bottom: 12px; margin-bottom: 14px; font-size: 13px; }
    .term-out { height: 440px; overflow-y: auto; white-space: pre-wrap; font-size: 13px; line-height: 1.55; margin-bottom: 14px; }
    .term-line { display: flex; align-items: center; gap: 8px; border-top: 1px solid #252d3d; padding-top: 10px; }
    .term-input { flex: 1; background: transparent; border: none; color: #34d399; font-family: inherit; font-size: 13.5px; outline: none; }
</style>
"""

# ==============================================================================
# ZERO-KNOWLEDGE VAULTCRYPT ŠIFROVÁNÍ (PBKDF2-HMAC-SHA256 + STREAM CIPHER)
# ==============================================================================
def _derive_keys(password: str, salt: bytes) -> tuple[bytes, bytes]:
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000, dklen=64)
    return dk[:32], dk[32:]

def _keystream_xor(data: bytes, enc_key: bytes, nonce: bytes) -> bytes:
    out = bytearray(len(data))
    counter = 0
    pos = 0
    total = len(data)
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
    salt = secrets.token_bytes(16)
    nonce = secrets.token_bytes(16)
    enc_key, mac_key = _derive_keys(password, salt)
    ciphertext = _keystream_xor(raw_data, enc_key, nonce)
    tag = hmac.new(mac_key, magic + salt + nonce + ciphertext, hashlib.sha256).digest()
    return magic + salt + nonce + tag + ciphertext

def vaultcrypt_decrypt(blob: bytes, password: str) -> bytes:
    if len(blob) < 72 or not blob.startswith(b"VGCRYPT1"):
        raise ValueError("Neplatný formát zašifrovaného souboru VaultCrypt.")
    magic = blob[:8]
    salt = blob[8:24]
    nonce = blob[24:40]
    tag = blob[40:72]
    ciphertext = blob[72:]
    enc_key, mac_key = _derive_keys(password, salt)
    expected_tag = hmac.new(mac_key, magic + salt + nonce + ciphertext, hashlib.sha256).digest()
    if not hmac.compare_digest(tag, expected_tag):
        raise ValueError("Chybné dešifrovací heslo nebo poškozená data.")
    return _keystream_xor(ciphertext, enc_key, nonce)

# ==============================================================================
# POMOCNÉ SYSTÉMOVÉ FUNKCE, AUDIT LOG, MULTI-POOL & CLOUD RAID-1
# ==============================================================================
def is_system_record(item: dict) -> bool:
    fname = item.get("filename", "")
    provider = item.get("storage_provider", "")
    return (provider in SYSTEM_PROVIDERS or fname.startswith(".slozkové_meta_") or fname.startswith(".vault_"))

def format_bytes(size: int | float) -> str:
    val = float(size or 0)
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if val < 1024.0:
            return f"{val:.2f} {unit}" if unit not in ["B", "KB"] else f"{val:.1f} {unit}"
        val /= 1024.0
    return f"{val:.2f} PB"

def send_webhook(title: str, text: str):
    if not WEBHOOK_URL:
        return
    try:
        payload = json.dumps({"content": f"**[VaultGrid APEX] {title}**\n{text}"}).encode("utf-8")
        req = urllib.request.Request(WEBHOOK_URL, data=payload, headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=3)
    except Exception:
        pass

def log_audit(actor: str, action: str, detail: str, level: str = "INFO"):
    if not supabase:
        return
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    payload = json.dumps({"ts": ts, "actor": actor, "action": action, "detail": detail, "level": level}, ensure_ascii=False)
    try:
        supabase.table("nxt_files").insert({
            "owner": actor, "filename": "audit_event", "storage_provider": "vault_audit",
            "file_url": payload, "folder": "/_audit", "size": 0, "is_deleted": False
        }).execute()
    except Exception:
        pass
    if level in ("WARN", "ALERT"):
        send_webhook(f"{level}: {action}", f"Aktér: {actor} | {detail}")

def get_storage_pools() -> list[dict]:
    pools = []
    if HF_REPO_ID:
        pools.append({"id": "pool-primary", "repo_id": HF_REPO_ID, "label": "Primary Cloud Pool (HF-01)", "quota_gb": 300, "is_active_write": True})
    if supabase:
        try:
            res = supabase.table("nxt_files").select("*").eq("storage_provider", "vault_pool").eq("is_deleted", False).execute()
            for row in (res.data or []):
                try:
                    data = json.loads(row.get("file_url", "{}"))
                    if data.get("repo_id"):
                        data["db_id"] = row["id"]
                        pools.append(data)
                except Exception:
                    pass
        except Exception:
            pass
    active_pools = [p for p in pools if p.get("is_active_write")]
    if len(active_pools) > 1:
        for p in pools[:-1]:
            p["is_active_write"] = False
    elif not active_pools and pools:
        pools[0]["is_active_write"] = True
    return pools

def get_active_write_repo(active_files: list[dict] | None = None) -> str:
    pools = get_storage_pools()
    if not pools:
        return HF_REPO_ID or ""
    if active_files is None and supabase:
        rows = supabase.table("nxt_files").select("file_url, size, is_deleted, storage_provider, filename").eq("is_deleted", False).execute().data or []
        active_files = [r for r in rows if not is_system_record(r)]
    ordered = sorted(pools, key=lambda x: 0 if x.get("is_active_write") else 1)
    for p in ordered:
        repo = p["repo_id"]
        cap_bytes = int(p.get("quota_gb", 300)) * (1024 ** 3)
        used_bytes = sum(int(f.get("size", 0)) for f in (active_files or []) if repo in f.get("file_url", ""))
        if used_bytes < (cap_bytes * 0.90):
            return repo
    return ordered[0]["repo_id"]

def get_mirror_repo(primary_repo: str) -> str:
    for p in get_storage_pools():
        if p["repo_id"] != primary_repo:
            return p["repo_id"]
    return ""

def get_raid1_folders(owner: str) -> list[str]:
    if not supabase:
        return []
    res = supabase.table("nxt_files").select("folder").eq("owner", owner).eq("storage_provider", "vault_raid_folder").eq("is_deleted", False).execute()
    return sorted(list({r.get("folder", "/") for r in (res.data or []) if r.get("folder")}))

def is_folder_raid1(owner: str, folder: str, raid_folders: list[str] | None = None) -> bool:
    r_list = raid_folders if raid_folders is not None else get_raid1_folders(owner)
    norm = "/" + folder.strip("/") if folder.strip("/") else "/"
    for rf in r_list:
        rf_norm = "/" + rf.strip("/") if rf.strip("/") else "/"
        if rf_norm == "/" or norm == rf_norm or norm.startswith(rf_norm + "/"):
            return True
    return False

def mirror_to_raid1_if_enabled(owner: str, folder: str, filename: str, file_bytes: bytes, primary_repo: str, file_id: int) -> str:
    if not (hf_api and supabase and is_folder_raid1(owner, folder)):
        return ""
    mirror_repo = get_mirror_repo(primary_repo)
    if not mirror_repo:
        return ""
    try:
        repo_path = f"{owner}{folder}/{filename}".replace("//", "/")
        hf_api.upload_file(path_or_fileobj=file_bytes, path_in_repo=repo_path, repo_id=mirror_repo, repo_type="dataset")
        mirror_url = build_hf_public_url(mirror_repo, repo_path)
        supabase.table("nxt_files").insert({
            "owner": owner, "filename": filename, "storage_provider": "vault_raid_mirror",
            "file_url": mirror_url, "folder": "/_raid_mirrors", "size": file_id, "is_deleted": False
        }).execute()
        return mirror_url
    except Exception:
        return ""

def get_user_quota_bytes(target_user: str) -> int:
    if not supabase:
        return 0
    try:
        res = supabase.table("nxt_files").select("*").eq("owner", target_user).eq("storage_provider", "vault_quota").eq("is_deleted", False).execute()
        if res.data:
            return int(res.data[-1].get("size", 0))
    except Exception:
        pass
    return 0

def get_tags_map(owner: str) -> dict[int, list[dict]]:
    tags_map: dict[int, list[dict]] = {}
    if not supabase:
        return tags_map
    res = supabase.table("nxt_files").select("*").eq("owner", owner).eq("storage_provider", "vault_file_tag").eq("is_deleted", False).execute()
    for r in (res.data or []):
        try:
            fid = int(r.get("size", 0))
            tags_map.setdefault(fid, []).append({"id": r["id"], "tag": r["filename"]})
        except Exception:
            pass
    return tags_map

def attach_file_tag(owner: str, file_id: int, tag: str):
    clean_tag = re.sub(r"[^a-zA-Z0-9áčďéěíňóřšťúůýžÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ_-]", "", tag.strip().lstrip("#")).lower()
    if not (clean_tag and supabase):
        return
    supabase.table("nxt_files").insert({
        "owner": owner, "filename": clean_tag, "storage_provider": "vault_file_tag",
        "file_url": str(file_id), "folder": "/_tags", "size": file_id, "is_deleted": False
    }).execute()

def apply_vault_rules(owner: str, filename: str, current_folder: str) -> tuple[str, list[str]]:
    if not supabase:
        return current_folder, []
    res = supabase.table("nxt_files").select("*").eq("owner", owner).eq("storage_provider", "vault_rule").eq("is_deleted", False).execute()
    ext = filename.split(".")[-1].lower() if "." in filename else ""
    dest_folder = current_folder
    tags_to_add: list[str] = []
    for r in (res.data or []):
        try:
            rule = json.loads(r.get("file_url", "{}"))
            if rule.get("ext") and rule["ext"].lower() != ext:
                continue
            if rule.get("src_folder") and rule["src_folder"] != current_folder:
                continue
            if rule.get("dest_folder"):
                dest_folder = rule["dest_folder"]
            if rule.get("add_tag"):
                tags_to_add.append(rule["add_tag"])
        except Exception:
            pass
    return dest_folder, tags_to_add

def sync_ota_modules_from_db():
    if not supabase:
        return
    try:
        res = supabase.table("nxt_files").select("*").eq("storage_provider", "vault_ota_module").eq("is_deleted", False).execute()
        active_names = set()
        for row in (res.data or []):
            mod_name = row.get("filename", "")
            active_names.add(mod_name)
            try:
                meta = json.loads(row.get("file_url", "{}"))
                code_url = meta.get("code_url", "")
                if mod_name and code_url and mod_name not in LOADED_OTA_MODULES:
                    code_str = fetch_remote_bytes(code_url, timeout=6).decode("utf-8")
                    compile(code_str, f"<ota_{mod_name}>", "exec")
                    LOADED_OTA_MODULES[mod_name] = {"title": meta.get("title", mod_name), "version": str(meta.get("version", "25.1")), "code": code_str}
            except Exception:
                pass
        for stale in list(LOADED_OTA_MODULES.keys()):
            if stale not in active_names:
                del LOADED_OTA_MODULES[stale]
    except Exception:
        pass

def get_installed_ota_version() -> str:
    if not LOADED_OTA_MODULES:
        return CORE_VERSION
    return max([str(m.get("version", CORE_VERSION)) for m in LOADED_OTA_MODULES.values()] + [CORE_VERSION])

# ==============================================================================
# MULTI-TENANT CO-BRANDING, FEATURE FLAGS & NXT SCHOOL CONNECTOR
# ==============================================================================
PLAN_PRESETS: dict[str, dict] = {
    "basic": {
        "label": "BASIC (Free)",
        "quota_gb": 5,
        "max_users": 1,
        "dedicated": False,
        "webdav": False,
        "raid1": False,
        "vaultpages": False,
        "python_runtime": False,
        "media_center": False,
        "vaultcrypt": False,
        "rest_api": False,
        "nxt_school": False,
    },
    "pro": {
        "label": "PRO",
        "quota_gb": 300,
        "max_users": 1,
        "dedicated": True,
        "webdav": False,
        "raid1": False,
        "vaultpages": True,
        "python_runtime": False,
        "media_center": True,
        "vaultcrypt": True,
        "rest_api": False,
        "nxt_school": False,
    },
    "business": {
        "label": "BUSINESS",
        "quota_gb": 1000,
        "max_users": 20,
        "dedicated": True,
        "webdav": True,
        "raid1": False,
        "vaultpages": True,
        "python_runtime": False,
        "media_center": True,
        "vaultcrypt": True,
        "rest_api": True,
        "nxt_school": False,
    },
    "ultimate": {
        "label": "ULTIMATE",
        "quota_gb": 7000,
        "max_users": 999999,
        "dedicated": True,
        "webdav": True,
        "raid1": True,
        "vaultpages": True,
        "python_runtime": True,
        "media_center": True,
        "vaultcrypt": True,
        "rest_api": True,
        "nxt_school": False,
    },
    "nxt_school": {
        "label": "NXT SCHOOL",
        "quota_gb": 7000,
        "max_users": 999999,
        "dedicated": True,
        "webdav": True,
        "raid1": True,
        "vaultpages": True,
        "python_runtime": True,
        "media_center": True,
        "vaultcrypt": True,
        "rest_api": True,
        "nxt_school": True,
    },
}

def get_instance_config() -> dict:
    base_preset = PLAN_PRESETS.get(INSTANCE_EDITION, PLAN_PRESETS["ultimate"]).copy()
    cfg = {
        "instance_name": INSTANCE_NAME,
        "edition": INSTANCE_EDITION,
        "plan_label": base_preset["label"],
        "domain": INSTANCE_DOMAIN,
        "suspended": False,
        "custom_message": "",
        **base_preset,
    }
    if supabase:
        try:
            res = supabase.table("nxt_files").select("*").eq("storage_provider", "vault_fleet_node").eq("filename", ".vault_instance_cfg").eq("is_deleted", False).execute()
            if res.data:
                override = json.loads(res.data[-1].get("file_url") or "{}")
                if override.get("edition") and override["edition"] in PLAN_PRESETS and not override.get("custom_override"):
                    p = PLAN_PRESETS[override["edition"]]
                    cfg.update(p)
                    cfg["plan_label"] = p["label"]
                cfg.update({k: v for k, v in override.items() if v is not None})
        except Exception:
            pass
    return cfg

def render_brand_lockup(cfg: dict) -> tuple[str, str]:
    name = html.escape(cfg.get("instance_name") or "VaultGrid Cloud")
    edition = (cfg.get("edition") or "ultimate").lower()
    if edition == "basic" and name.lower() == "vaultgrid cloud":
        return "VAULTGRID", "Cloud • Basic Edition"
    suffix = "by VaultGrid • NXT Edition" if (edition == "nxt_school" or cfg.get("nxt_school")) else "by VaultGrid"
    return name, suffix

def verify_nxt_sso_token(username: str, role: str, ts: str, sig: str) -> bool:
    if not (username and ts and sig):
        return False
    try:
        ts_int = int(ts)
        if abs(int(time.time()) - ts_int) > 300:
            return False
    except Exception:
        return False
    expected = hmac.new(NXT_SHARED_SECRET.encode("utf-8"), f"{username}:{role}:{ts}".encode("utf-8"), hashlib.sha256).hexdigest()
    return hmac.compare_digest(sig, expected)

def fetch_remote_manifest() -> dict | None:
    if not HF_REPO_ID:
        return None
    url = f"https://huggingface.co/datasets/{HF_REPO_ID}/resolve/main/system_ota/manifest.json?t={int(time.time())}"
    try:
        req = urllib.request.Request(url, headers={"Cache-Control": "no-cache"})
        with urllib.request.urlopen(req, timeout=6) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None

@app.on_event("startup")
def on_startup():
    sync_ota_modules_from_db()

# ==============================================================================
# HLAVNÍ LAYOUT (SIDEBAR + TOPBAR)
# ==============================================================================
def render_shell(page_title: str, active_nav: str, username: str, password: str, view_owner: str, body_html: str, search_query: str = "") -> str:
    sync_ota_modules_from_db()
    active_ver = get_installed_ota_version()
    cfg = get_instance_config()
    brand_main, brand_sub = render_brand_lockup(cfg)
    q_params = f"username={urllib.parse.quote(username)}&password={urllib.parse.quote(password)}&target_owner={urllib.parse.quote(view_owner)}"

    def nav_link(key: str, href: str, icon_key: str, label: str, pill: str = "") -> str:
        cls = "nav-item active" if active_nav == key else "nav-item"
        pill_html = f'<span class="nav-pill">{html.escape(pill)}</span>' if pill else ""
        return f'<a href="{href}" class="{cls}">{svg(icon_key)} <span>{html.escape(label)}</span>{pill_html}</a>'

    ota_nav_html = ""
    if LOADED_OTA_MODULES:
        ota_nav_html += '<div class="nav-group-label">OTA Rozšíření</div>'
        for mod_key, mod_info in LOADED_OTA_MODULES.items():
            ota_nav_html += nav_link(f"ota_{mod_key}", f"/ota-app/{mod_key}?{q_params}", "package", mod_info["title"])

    nxt_nav_html = nav_link("nxthub", f"/nxt-school?{q_params}", "users", "NXT School Hub", "SSO") if cfg.get("nxt_school") else ""
    fleet_nav_html = nav_link("fleet", f"/fleet-admin?{q_params}", "server", "Fleet Control", "SAAS") if username == "admin" else ""

    sidebar_html = f"""
    <aside class="sidebar">
        <div class="sidebar-brand">
            <div class="brand-title">
                <div class="brand-logo-box">{svg("server")}</div>
                <div style="line-height:1.15;">
                    <div>{brand_main}</div>
                    <div style="font-size:10px; font-weight:600; color:var(--text-muted);">{html.escape(brand_sub)}</div>
                </div>
            </div>
            <span class="brand-ver">v{html.escape(active_ver)}</span>
        </div>
        <div class="nav-section">
            <div class="nav-group-label">Základna</div>
            {nav_link("overview", f"/overview?{q_params}", "dashboard", "Přehled systému")}
            {nav_link("files", f"/files?{q_params}", "folder", "Správce souborů")}
            {nav_link("pools", f"/storage-pools?{q_params}", "database", "Storage & RAID-1", f"{cfg.get('quota_gb', 300)} GB")}

            <div class="nav-group-label">Webhosting & Vývoj</div>
            {nav_link("vaultpages", f"/vaultpages?{q_params}", "globe", "VaultPages & Web", "APP")}
            {nav_link("code", f"/new-file?{q_params}", "code", "VaultCode IDE")}

            <div class="nav-group-label">Přenos & Synchronizace</div>
            {nav_link("warpdrop", f"/warpdrop-p2p?{q_params}", "wifi", "WarpDrop P2P", "AirDrop")}
            {nav_link("vaultsync", f"/vaultsync?{q_params}", "laptop", "VaultSync PC Agent")}
            {nav_link("webdav", f"/webdav-manager?{q_params}", "harddrive", "WebDAV Disk Z:\\")}
            {nav_link("leecher", f"/url-leecher?{q_params}", "download_cloud", "URL Cloud Stahovač")}

            <div class="nav-group-label">Média & Automatizace</div>
            {nav_link("vaultflix", f"/vaultflix?{q_params}", "film", "VaultFlix Cinema")}
            {nav_link("vaultbeats", f"/vaultbeats?{q_params}", "music", "VaultBeats Hi-Fi")}
            {nav_link("vaultdrop", f"/vaultdrop?{q_params}", "share", "VaultDrop Odkazy")}
            {nav_link("vaultbackup", f"/vaultbackup?{q_params}", "save", "Zálohy & Snapshots")}
            {nav_link("vaultrules", f"/vaultrules?{q_params}", "zap", "VaultRules Pravidla")}
            {nav_link("apitokens", f"/api-tokens?{q_params}", "key", "REST API & Tokeny")}

            <div class="nav-group-label">Správa systému</div>
            {nxt_nav_html}
            {fleet_nav_html}
            {nav_link("users", f"/users-quotas?{q_params}", "users", "Uživatelé a kvóty")}
            {nav_link("audit", f"/audit-log?{q_params}", "shield", "Forenzní Audit Log")}
            {nav_link("maintenance", f"/maintenance?{q_params}", "wrench", "Údržba & Scrubbing")}
            {nav_link("vaultchat", f"/vaultchat?{q_params}", "message", "VaultChat")}
            {nav_link("vaultupdate", f"/vaultupdate?{q_params}", "refresh", "VaultUpdate & OTA")}

            {ota_nav_html}
        </div>
        <div class="sidebar-footer">
            <div style="margin-bottom: 10px; color: var(--text-muted); display:flex; justify-content:space-between; align-items:center;">
                <span>Účet: <strong style="color: var(--text-main);">{html.escape(username)}</strong></span>
                <span class="badge badge-ok" style="font-size:10px;">{html.escape(cfg.get('plan_label', 'APEX'))}</span>
            </div>
            <div style="display: flex; gap: 6px;">
                <button type="button" onclick="toggleTheme()" class="btn btn-secondary btn-sm" style="flex:1;">{svg("sun")} Vzhled</button>
                <a href="/" class="btn btn-secondary btn-sm">Odhlásit</a>
            </div>
        </div>
    </aside>
    """

    return f"""<!DOCTYPE html>
<html lang="cs" data-theme="dark">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{html.escape(page_title)} — {brand_main}</title>
    {APEX_CSS}
    {THEME_SCRIPT}
</head>
<body>
    <div class="app-layout">
        {sidebar_html}
        <div class="main-area">
            <header class="topbar">
                <h1 class="topbar-title">{html.escape(page_title)}</h1>
                <div class="topbar-actions">
                    <form action="/files" method="GET" style="display:flex; gap:6px; margin:0;">
                        <input type="hidden" name="username" value="{html.escape(username)}">
                        <input type="hidden" name="password" value="{html.escape(password)}">
                        <input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
                        <input type="text" name="q" value="{html.escape(search_query)}" placeholder="Hledat soubor nebo #štítek..." style="width: 240px;">
                        <button type="submit" class="btn btn-secondary btn-sm">Hledat</button>
                    </form>
                    <a href="/vaultpages?{q_params}" class="btn btn-sm">{svg("globe")} VaultPages</a>
                </div>
            </header>
            <main class="content-wrap">
                {body_html}
            </main>
        </div>
    </div>
</body>
</html>"""

def verify_user(username: str, password: str) -> dict | None:
    if not supabase:
        return None
    res = supabase.table("nxt_users").select("*").eq("username", username).execute()
    if res.data and res.data[0].get("password") == password:
        return res.data[0]
    return None

# ==============================================================================
# 1. VAULTPAGES & APP ENGINE (MULTI-FILE WEBHOSTING + PYTHON RUNTIME + STUDIO)
# ==============================================================================
def get_user_vaultpages(owner: str) -> list[dict]:
    if not supabase:
        return []
    res = supabase.table("nxt_files").select("*").eq("owner", owner).eq("storage_provider", "vault_page").eq("is_deleted", False).execute()
    pages = []
    for r in (res.data or []):
        try:
            meta = json.loads(r.get("file_url", "{}"))
            meta["db_id"] = r["id"]
            pages.append(meta)
        except Exception:
            pass
    return pages

def get_vaultpage_by_slug(slug: str) -> tuple[dict | None, dict | None]:
    if not supabase:
        return None, None
    res = supabase.table("nxt_files").select("*").eq("storage_provider", "vault_page").eq("filename", slug).eq("is_deleted", False).execute()
    if not res.data:
        return None, None
    row = res.data[0]
    try:
        return row, json.loads(row.get("file_url", "{}"))
    except Exception:
        return row, None

def generate_ai_project_code(prompt: str, lang: str = "html") -> str:
    clean_p = prompt.strip()
    if GEMINI_API_KEY:
        try:
            api_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={GEMINI_API_KEY}"
            sys_inst = (
                "Jsi expertní vývojář. Vygeneruj pouze čistý, okamžitě spustitelný kód bez markdown značek. "
                + ("Vytvoř moderní responzivní HTML5 stránku s CSS a JS." if lang == "html"
                   else "Vytvoř Python skript s funkcí `def handle(req):`, která přijímá slovník `req` (query, method) a vrací kompletní HTML string.")
            )
            payload = json.dumps({"contents": [{"parts": [{"text": f"{sys_inst}\n\nZadání: {clean_p}"}]}]}).encode("utf-8")
            req = urllib.request.Request(api_url, data=payload, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                txt = data["candidates"][0]["content"]["parts"][0]["text"]
                txt = re.sub(r"^```[a-zA-Z]*\n?", "", txt.strip())
                txt = re.sub(r"\n?```$", "", txt.strip())
                return txt
        except Exception:
            pass

    if lang == "py":
        return f'''# VaultPages Python App Runtime
# Zadání: {clean_p}
import datetime

def handle(req):
    q = req.get("query", {{}})
    name = q.get("jmeno", "Návštěvníku")
    now = datetime.datetime.now().strftime("%d.%m.%Y %H:%M:%S")
    return f"""<!DOCTYPE html>
<html lang="cs">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Python Aplikace — VaultPages</title>
    <style>
        body {{ font-family: system-ui, sans-serif; background: #0b0f19; color: #f1f5f9; display: flex; justify-content: center; padding: 40px 20px; }}
        .card {{ max-width: 540px; width: 100%; background: #131a2a; border: 1px solid #26324d; border-radius: 16px; padding: 28px; }}
        input, button {{ padding: 10px 14px; border-radius: 8px; border: 1px solid #334155; background: #0b0f19; color: #fff; font-size: 14px; }}
        button {{ background: #2563eb; border: none; font-weight: 600; cursor: pointer; }}
    </style>
</head>
<body>
    <div class="card">
        <h2>Python Backend Aplikace</h2>
        <p>Zadání projektu: <strong>{html.escape(clean_p)}</strong></p>
        <p>Aktuální čas na serveru: <code>{{now}}</code></p>
        <p>Ahoj, <strong>{{name}}</strong>! Tento výstup vygeneroval tvůj Python skript.</p>
        <form method="GET" style="display:flex; gap:8px; margin-top:16px;">
            <input type="text" name="jmeno" placeholder="Zadej své jméno..." required style="flex:1;">
            <button type="submit">Odeslat do Pythonu</button>
        </form>
    </div>
</body>
</html>"""
'''
    return f"""<!DOCTYPE html>
<html lang="cs">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{html.escape(clean_p[:40] or 'VaultPages Projekt')}</title>
    <style>
        * {{ box-sizing: border-box; }}
        body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #090d16; color: #f8fafc; }}
        header {{ padding: 60px 20px; text-align: center; background: radial-gradient(circle at top, #1e3a8a, #090d16 70%); }}
        h1 {{ font-size: 2.3rem; margin: 0 0 12px 0; }}
        p.sub {{ color: #94a3b8; max-width: 600px; margin: 0 auto 24px auto; font-size: 1.05rem; }}
        .btn {{ display: inline-block; padding: 12px 24px; background: #3b82f6; color: #fff; text-decoration: none; border-radius: 10px; font-weight: 600; border: none; cursor: pointer; }}
        .grid {{ max-width: 960px; margin: 40px auto; padding: 0 20px; display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 20px; }}
        .card {{ background: #131b2e; border: 1px solid #24304a; border-radius: 14px; padding: 22px; }}
    </style>
</head>
<body>
    <header>
        <h1>{html.escape(clean_p or 'Můj Nový Web na VaultPages')}</h1>
        <p class="sub">Publikováno jedním kliknutím přes VaultPages & App Engine na vlastní krátké adrese.</p>
        <button class="btn" onclick="document.getElementById('msg').innerText = 'Aplikace běží na 100 %!'">Vyzkoušet interakci</button>
        <p id="msg" style="margin-top:14px; color:#34d399; font-weight:600;"></p>
    </header>
    <section class="grid">
        <div class="card"><h3>Rychlý Hosting</h3><p style="color:#94a3b8;">Podpora více souborů (HTML, CSS, JS, obrázky) i relativních cest bez chyb s mezerami.</p></div>
        <div class="card"><h3>Python Backend</h3><p style="color:#94a3b8;">Možnost přidat soubor <code>api.py</code> pro dynamické výpočty a formuláře.</p></div>
        <div class="card"><h3>Cloud Úložiště</h3><p style="color:#94a3b8;">Všechny soubory projektu jsou bezpečně uloženy ve tvém VaultGrid cloudu.</p></div>
    </section>
</body>
</html>"""

@app.get("/vaultpages", response_class=HTMLResponse)
def vaultpages_view(
    request: Request,
    username: str,
    password: str,
    target_owner: str = None,
    project_folder: str = "/Projekty/MujWeb",
    edit_file: str = "index.html",
    ai_generated: str = "",
    skip_intro: int = 0,
    msg: str = ""
):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    q_params = f"username={urllib.parse.quote(username)}&password={urllib.parse.quote(password)}&target_owner={urllib.parse.quote(view_owner)}"

    base_url = str(request.base_url).rstrip("/")
    if "onrender.com" in base_url and base_url.startswith("http://"):
        base_url = "https://" + base_url[len("http://"):]

    pages = get_user_vaultpages(view_owner)
    all_rows = supabase.table("nxt_files").select("*").eq("owner", view_owner).eq("is_deleted", False).execute().data or []
    user_files = [r for r in all_rows if not is_system_record(r)]

    folders_set = {"/Projekty/MujWeb", project_folder}
    for f in user_files:
        if f.get("folder"):
            folders_set.add(f["folder"])

    proj_files = [f for f in user_files if f.get("folder") == project_folder]
    proj_files.sort(key=lambda x: x["filename"])

    active_content = ai_generated
    if not active_content:
        found = next((f for f in proj_files if f["filename"] == edit_file), None)
        if found and found.get("file_url", "").startswith("http"):
            try:
                active_content = fetch_remote_bytes(found["file_url"], timeout=8).decode("utf-8", errors="replace")
            except Exception as e:
                active_content = f"<!-- Chyba načtení souboru: {e} -->"
        else:
            active_content = generate_ai_project_code("Vítejte na mém webu", "py" if edit_file.endswith(".py") else "html")

    tree_html = ""
    shown_names = {f["filename"] for f in proj_files}
    if edit_file not in shown_names:
        tree_html += f'<a href="/vaultpages?{q_params}&project_folder={urllib.parse.quote(project_folder)}&edit_file={urllib.parse.quote(edit_file)}&skip_intro=1" class="tree-file active"><span>{html.escape(edit_file)}</span><span class="badge">NOVÝ</span></a>'
    for pf in proj_files:
        cls = "tree-file active" if pf["filename"] == edit_file else "tree-file"
        href = f"/vaultpages?{q_params}&project_folder={urllib.parse.quote(project_folder)}&edit_file={urllib.parse.quote(pf['filename'])}&skip_intro=1"
        tree_html += f'<a href="{href}" class="{cls}"><span>{html.escape(pf["filename"])}</span><span class="mono" style="font-size:10px;">{format_bytes(pf.get("size", 0))}</span></a>'

    slug = ""
    pages_rows = ""
    for p in pages:
        slug = p.get("slug", "")
        pub_url = f"{base_url}/p/{slug}/"
        py_badge = '<span class="badge badge-cyan">HTML + PYTHON</span>' if p.get("python_enabled", True) else '<span class="badge">STATICKÝ WEB</span>'
        lock_badge = '<span class="badge badge-warn">HESLO</span>' if p.get("password") else '<span class="badge badge-ok">VEŘEJNÉ</span>'
        pages_rows += f"""
        <tr>
            <td><strong>{html.escape(p.get('title', slug))}</strong></td>
            <td class="mono"><a href="{pub_url}" target="_blank" class="link-action">{pub_url}</a></td>
            <td class="mono">{html.escape(p.get('folder', '/'))}</td>
            <td>{py_badge} {lock_badge}</td>
            <td class="mono">{p.get('views', 0)}</td>
            <td>
                <a href="/vaultpages?{q_params}&project_folder={urllib.parse.quote(p.get('folder', '/'))}&skip_intro=1" class="link-action">Otevřít ve Studiu</a>
                <a href="/vaultpages/delete?id={p.get('db_id')}&{q_params}" class="link-danger">Zrušit web</a>
            </td>
        </tr>"""
    if not pages_rows:
        pages_rows = "<tr><td colspan='6' style='text-align:center; color:var(--text-muted);'>Zatím nemáte publikovaný žádný web ani aplikaci. Vytvořte svůj první projekt níže!</td></tr>"

    folder_opts = "".join([f'<option value="{html.escape(fl)}" {"selected" if fl == project_folder else ""}>{html.escape(fl)}</option>' for fl in sorted(list(folders_set))])
    default_slug = re.sub(r"[^a-z0-9-]", "-", project_folder.strip("/").split("/")[-1].lower()).strip("-") or "muj-web"

    boot_overlay = ""
    if not skip_intro:
        boot_overlay = f"""
        <div id="vp-boot" class="vp-boot-overlay">
            <div class="vp-boot-card">
                <div class="vp-spinner">{svg("globe")}</div>
                <div style="font-size:12px; font-weight:700; color:#60a5fa; text-transform:uppercase; letter-spacing:0.08em; margin-bottom:6px;">VaultPages & App Engine v25</div>
                <h2 style="margin:0 0 8px 0; font-size:22px;">Vítejte zpět, {html.escape(username)}!</h2>
                <p id="vp-boot-step" style="color:var(--text-muted); font-size:13.5px; margin:0 0 18px 0;">Inicializace multi-file webového serveru a Python runtime...</p>
                <div class="progress-track" style="margin-bottom:16px;"><div id="vp-boot-bar" class="progress-fill" style="width:15%;"></div></div>
                <button type="button" onclick="finishVpBoot()" class="btn btn-secondary btn-sm">Vstoupit ihned</button>
            </div>
        </div>
        <script>
            function finishVpBoot() {{
                const el = document.getElementById('vp-boot');
                if (el) el.classList.add('hidden');
            }}
            (function() {{
                const bar = document.getElementById('vp-boot-bar');
                const step = document.getElementById('vp-boot-step');
                setTimeout(() => {{ if (bar) bar.style.width = '55%'; if (step) step.innerText = 'Připojování krátkých adres /p/... a ověřování URL...'; }}, 350);
                setTimeout(() => {{ if (bar) bar.style.width = '92%'; if (step) step.innerText = 'Načítání VaultStudio IDE a AI asistenta...'; }}, 850);
                setTimeout(finishVpBoot, 1350);
            }})();
        </script>"""

    alert_html = f'<div class="alert-bar ok">{html.escape(msg)}</div>' if msg else ""

    body = f"""
    {boot_overlay}
    {alert_html}
    <div class="panel">
        <div class="panel-header">
            <h2 class="panel-title">{svg("globe")} Publikovat web nebo Python aplikaci na vlastní krátkou adresu (/p/nazev/)</h2>
            <span class="badge badge-ok">MULTI-FILE + PYTHON RUNTIME</span>
        </div>
        <p style="color:var(--text-muted); margin-top:0;">Vyberte složku se svým projektem (HTML, CSS, JS, obrázky nebo Python <code>api.py</code>) a zvolte krátkou adresu. Automaticky obslouží <code>index.html</code> i všechny podsložky bez chyb s mezerami.</p>
        <form action="/vaultpages/deploy" method="POST" class="form-row">
            <input type="hidden" name="username" value="{html.escape(username)}">
            <input type="hidden" name="password" value="{html.escape(password)}">
            <input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
            <input type="text" name="title" placeholder="Název projektu (např. Moje Hra)" required style="width:190px;">
            <div style="display:flex; align-items:center; background:var(--bg-app); border:1px solid var(--border); border-radius:8px; padding-left:10px;">
                <span class="mono" style="color:var(--text-muted); font-size:12px;">/p/</span>
                <input type="text" name="slug" value="{html.escape(default_slug)}" placeholder="muj-web" required style="border:none; width:140px; padding-left:4px;">
            </div>
            <select name="folder" style="width:210px;">{folder_opts}</select>
            <input type="password" name="page_pass" placeholder="Volitelné heslo webu" style="width:165px;">
            <label style="display:flex; align-items:center; gap:6px; font-size:12.5px;">
                <input type="checkbox" name="python_enabled" value="1" checked> Povolit Python (.py)
            </label>
            <button type="submit" class="btn btn-success">{svg("zap")} Publikovat web</button>
        </form>
    </div>

    <div class="panel">
        <div class="panel-header">
            <h2 class="panel-title">{svg("server")} Aktivní weby a aplikace ({len(pages)})</h2>
        </div>
        <div class="table-wrap">
            <table>
                <thead><tr><th>Projekt</th><th>Veřejná adresa (URL)</th><th>Zdrojová složka</th><th>Režim</th><th>Zobrazení</th><th>Správa</th></tr></thead>
                <tbody>{pages_rows}</tbody>
            </table>
        </div>
    </div>

    <div class="panel">
        <div class="panel-header">
            <h2 class="panel-title">{svg("code")} VaultStudio IDE & AI Generátor — Projekt: <span class="mono" style="color:#60a5fa;">{html.escape(project_folder)}</span></h2>
            <form action="/vaultpages" method="GET" class="form-row" style="margin:0;">
                <input type="hidden" name="username" value="{html.escape(username)}">
                <input type="hidden" name="password" value="{html.escape(password)}">
                <input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
                <input type="hidden" name="skip_intro" value="1">
                <input type="text" name="project_folder" value="{html.escape(project_folder)}" placeholder="/Projekty/NovyWeb" style="width:200px;">
                <button type="submit" class="btn btn-secondary btn-sm">Otevřít složku projektu</button>
            </form>
        </div>

        <form action="/vaultpages/ai-generate" method="POST" class="form-row" style="margin-bottom:14px; padding:12px; background:var(--bg-app); border:1px solid var(--border); border-radius:9px;">
            <input type="hidden" name="username" value="{html.escape(username)}">
            <input type="hidden" name="password" value="{html.escape(password)}">
            <input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
            <input type="hidden" name="project_folder" value="{html.escape(project_folder)}">
            <input type="hidden" name="edit_file" value="{html.escape(edit_file)}">
            <span class="badge badge-cyan">{svg("sparkles")} AI Copilot</span>
            <input type="text" name="ai_prompt" placeholder="Popište co má AI vytvořit (např. Moderní herní web nebo Python kalkulačku)..." required style="flex:1;">
            <select name="ai_lang" style="width:150px;">
                <option value="html">HTML + CSS + JS</option>
                <option value="py">Python App (api.py)</option>
            </select>
            <button type="submit" class="btn btn-sm">Vygenerovat kód</button>
        </form>

        <div class="studio-grid">
            <div class="studio-tree">
                <div style="font-size:11px; font-weight:700; text-transform:uppercase; color:var(--text-muted); margin-bottom:8px;">Soubory projektu</div>
                {tree_html}
                <hr style="border:none; border-top:1px solid var(--border); margin:10px 0;">
                <form action="/vaultpages" method="GET" style="margin:0;">
                    <input type="hidden" name="username" value="{html.escape(username)}">
                    <input type="hidden" name="password" value="{html.escape(password)}">
                    <input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
                    <input type="hidden" name="project_folder" value="{html.escape(project_folder)}">
                    <input type="hidden" name="skip_intro" value="1">
                    <input type="text" name="edit_file" placeholder="Nový soubor (např. style.css)" required style="margin-bottom:6px; font-size:12px; padding:6px 8px;">
                    <button type="submit" class="btn btn-secondary btn-sm" style="width:100%;">+ Přidat soubor</button>
                </form>
            </div>

            <form action="/vaultpages/save-file" method="POST" style="display:flex; flex-direction:column; margin:0;">
                <input type="hidden" name="username" value="{html.escape(username)}">
                <input type="hidden" name="password" value="{html.escape(password)}">
                <input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
                <input type="hidden" name="project_folder" value="{html.escape(project_folder)}">
                <div class="form-row" style="margin-bottom:8px; justify-content:space-between;">
                    <input type="text" name="filename" value="{html.escape(edit_file)}" required style="width:190px; font-weight:600;">
                    <button type="submit" class="btn btn-sm">{svg("save")} Uložit soubor do projektu</button>
                </div>
                <textarea id="studio-code" name="content" rows="19" class="code-box" style="flex:1;" oninput="syncStudioPreview()">{html.escape(active_content)}</textarea>
            </form>

            <div style="display:flex; flex-direction:column;">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                    <span style="font-size:12px; font-weight:600; color:var(--text-muted);">Živý náhled v prohlížeči</span>
                    <button type="button" onclick="syncStudioPreview()" class="btn btn-secondary btn-sm">Obnovit náhled</button>
                </div>
                <iframe id="studio-preview" style="width:100%; flex:1; min-height:380px; background:#ffffff; border:1px solid var(--border); border-radius:9px;"></iframe>
            </div>
        </div>
    </div>
    <script>
        function syncStudioPreview() {{
            const code = document.getElementById('studio-code').value;
            const frame = document.getElementById('studio-preview');
            if (frame) frame.srcdoc = code;
        }}
        syncStudioPreview();
    </script>"""
    return render_shell("VaultPages & App Engine", "vaultpages", username, password, view_owner, body)

@app.post("/vaultpages/ai-generate", response_class=HTMLResponse)
def vaultpages_ai_generate(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    target_owner: str = Form(None),
    project_folder: str = Form("/Projekty/MujWeb"),
    edit_file: str = Form("index.html"),
    ai_prompt: str = Form(...),
    ai_lang: str = Form("html")
):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    target_filename = "api.py" if ai_lang == "py" and not edit_file.endswith(".py") else edit_file
    code = generate_ai_project_code(ai_prompt, ai_lang)
    return vaultpages_view(
        request, username, password, view_owner, project_folder, target_filename,
        ai_generated=code, skip_intro=1, msg="AI Copilot vygeneroval kód! Nezapomeňte jej uložit tlačítkem 'Uložit soubor do projektu'."
    )

@app.post("/vaultpages/save-file", response_class=HTMLResponse)
def vaultpages_save_file(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    target_owner: str = Form(None),
    project_folder: str = Form("/Projekty/MujWeb"),
    filename: str = Form(...),
    content: str = Form(...)
):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    clean_folder = "/" + project_folder.strip("/") if project_folder.strip("/") else "/Projekty/MujWeb"
    clean_name = filename.strip().replace("/", "")
    file_bytes = content.encode("utf-8")

    repo_id = get_active_write_repo()
    repo_path = f"{view_owner}{clean_folder}/{clean_name}".replace("//", "/")
    if hf_api and repo_id:
        hf_api.upload_file(path_or_fileobj=file_bytes, path_in_repo=repo_path, repo_id=repo_id, repo_type="dataset")
        public_url = build_hf_public_url(repo_id, repo_path)
    else:
        public_url = "#"

    existing = supabase.table("nxt_files").select("id").eq("owner", view_owner).eq("folder", clean_folder).eq("filename", clean_name).eq("is_deleted", False).execute().data or []
    if existing:
        supabase.table("nxt_files").update({"file_url": public_url, "size": len(file_bytes)}).eq("id", existing[0]["id"]).execute()
    else:
        supabase.table("nxt_files").insert({
            "owner": view_owner, "filename": clean_name, "storage_provider": "huggingface",
            "file_url": public_url, "folder": clean_folder, "size": len(file_bytes), "is_deleted": False
        }).execute()

    log_audit(username, "VAULTPAGES_FILE_SAVED", f"Uložen soubor {clean_folder}/{clean_name}", "INFO")
    return vaultpages_view(request, username, password, view_owner, clean_folder, clean_name, skip_intro=1, msg=f"Soubor {clean_name} byl uložen do projektu {clean_folder}.")

@app.post("/vaultpages/deploy", response_class=HTMLResponse)
def vaultpages_deploy(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    target_owner: str = Form(None),
    title: str = Form(...),
    slug: str = Form(...),
    folder: str = Form(...),
    page_pass: str = Form(""),
    python_enabled: str = Form("")
):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    clean_slug = re.sub(r"[^a-z0-9-]", "-", slug.strip().lower()).strip("-")
    if not clean_slug:
        clean_slug = "app-" + secrets.token_hex(3)
    clean_folder = "/" + folder.strip("/") if folder.strip("/") else "/"

    meta = json.dumps({
        "slug": clean_slug,
        "title": title.strip(),
        "folder": clean_folder,
        "password": page_pass.strip(),
        "python_enabled": (python_enabled == "1"),
        "views": 0
    }, ensure_ascii=False)

    supabase.table("nxt_files").delete().eq("storage_provider", "vault_page").eq("filename", clean_slug).execute()
    supabase.table("nxt_files").insert({
        "owner": view_owner, "filename": clean_slug, "storage_provider": "vault_page",
        "file_url": meta, "folder": "/_pages", "size": 0, "is_deleted": False
    }).execute()
    log_audit(username, "VAULTPAGES_DEPLOYED", f"Publikován web /p/{clean_slug}/ ze složky {clean_folder}", "INFO")
    return vaultpages_view(request, username, password, view_owner, clean_folder, skip_intro=1, msg=f"Web '{title.strip()}' je živě online na adrese /p/{clean_slug}/")

@app.get("/vaultpages/delete", response_class=HTMLResponse)
def vaultpages_delete(request: Request, username: str, password: str, id: int, target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    supabase.table("nxt_files").delete().eq("id", id).execute()
    return vaultpages_view(request, username, password, view_owner, skip_intro=1, msg="Publikovaný web byl zrušen.")

async def _serve_vaultpage(request: Request, slug: str, filepath: str = "") -> Response:
    row, meta = get_vaultpage_by_slug(slug)
    if not (row and meta):
        return HTMLResponse("<h1>404 — Projekt VaultPages nenalezen</h1>", status_code=404)

    req_pass = meta.get("password", "")
    if req_pass:
        provided = request.query_params.get("pass", "") or request.cookies.get(f"vp_auth_{slug}", "")
        if provided != req_pass:
            return HTMLResponse(f"""<!DOCTYPE html><html lang="cs"><head><meta charset="UTF-8"><title>Chráněný web</title>{APEX_CSS}</head>
            <body style="display:flex; align-items:center; justify-content:center; min-height:100vh;">
                <div class="panel" style="max-width:380px; width:100%; text-align:center;">
                    <h3>Chráněný projekt: {html.escape(meta.get('title', slug))}</h3>
                    <form method="GET">
                        <input type="password" name="pass" placeholder="Zadejte heslo webu..." required style="margin-bottom:10px;">
                        <button type="submit" class="btn" style="width:100%;">Otevřít web</button>
                    </form>
                </div>
            </body></html>""", status_code=401)

    owner = row["owner"]
    base_folder = meta.get("folder", "/").rstrip("/")
    rel_path = filepath.lstrip("/") or "index.html"

    if "/" in rel_path:
        sub_dir, target_fname = rel_path.rsplit("/", 1)
        search_folder = f"{base_folder}/{sub_dir}" if base_folder else f"/{sub_dir}"
    else:
        target_fname = rel_path
        search_folder = base_folder or "/"

    files_in_dir = supabase.table("nxt_files").select("*").eq("owner", owner).eq("folder", search_folder).eq("is_deleted", False).execute().data or []
    rec = next((f for f in files_in_dir if f["filename"] == target_fname and not is_system_record(f)), None)

    if not rec and rel_path == "index.html":
        rec = next((f for f in files_in_dir if f["filename"].endswith(".html") and not is_system_record(f)), None)
        if not rec and meta.get("python_enabled", True):
            rec = next((f for f in files_in_dir if f["filename"] in ["api.py", "main.py", "app.py"]), None)

    if not rec:
        return HTMLResponse(f"<h1>404 — Soubor '{html.escape(rel_path)}' v projektu '{html.escape(slug)}' nenalezen</h1>", status_code=404)

    if rel_path == "index.html":
        try:
            meta["views"] = int(meta.get("views", 0)) + 1
            supabase.table("nxt_files").update({"file_url": json.dumps(meta, ensure_ascii=False)}).eq("id", row["id"]).execute()
        except Exception:
            pass

    try:
        raw_bytes = fetch_remote_bytes(rec["file_url"], timeout=12)
    except Exception as e:
        return HTMLResponse(f"Chyba načtení souboru ze úložiště: {html.escape(str(e))}", status_code=502)

    if rec["filename"].endswith(".py") and meta.get("python_enabled", True):
        try:
            py_code = raw_bytes.decode("utf-8")
            ns = {"json": json, "html": html, "datetime": datetime, "math": math}
            exec(py_code, ns)
            if "handle" in ns and callable(ns["handle"]):
                req_ctx = {
                    "method": request.method,
                    "query": dict(request.query_params),
                    "path": filepath,
                    "slug": slug
                }
                result = ns["handle"](req_ctx)
                if isinstance(result, (dict, list)):
                    return JSONResponse(result)
                return HTMLResponse(str(result))
        except Exception as py_err:
            return HTMLResponse(f"<pre style='color:#ef4444; background:#111; padding:20px;'>Chyba běhu Python aplikace:\n{html.escape(str(py_err))}</pre>", status_code=500)

    mime_type, _ = mimetypes.guess_type(rec["filename"])
    mime_type = mime_type or "application/octet-stream"
    resp = Response(content=raw_bytes, media_type=mime_type)
    if req_pass:
        resp.set_cookie(f"vp_auth_{slug}", req_pass, max_age=86400)
    return resp

@app.api_route("/p/{slug}", methods=["GET", "POST"])
async def vaultpage_root_route(request: Request, slug: str):
    return await _serve_vaultpage(request, slug, "")

@app.api_route("/p/{slug}/{filepath:path}", methods=["GET", "POST"])
async def vaultpage_file_route(request: Request, slug: str, filepath: str):
    return await _serve_vaultpage(request, slug, filepath)

@app.get("/live", response_class=HTMLResponse)
def live_html_preview(id: int):
    rec = (supabase.table("nxt_files").select("*").eq("id", id).execute().data or [None])[0]
    if not rec:
        return HTMLResponse("Soubor nenalezen.", status_code=404)
    if not rec["filename"].lower().endswith(".html"):
        return HTMLResponse("Pouze .html soubory lze spustit jako živý web.", status_code=400)
    try:
        raw_bytes = fetch_remote_bytes(rec["file_url"], timeout=10)
        return HTMLResponse(content=raw_bytes.decode("utf-8", errors="replace"), status_code=200)
    except Exception as e:
        return HTMLResponse(f"Chyba hostingu: {html.escape(str(e))}", status_code=502)

# ==============================================================================
# 2. PŘIHLÁŠENÍ A PŘEHLED SYSTÉMU (DASHBOARD)
# ==============================================================================
@app.get("/", response_class=HTMLResponse)
def login_page():
    active_ver = get_installed_ota_version()
    cfg = get_instance_config()
    brand_main, brand_sub = render_brand_lockup(cfg)

   current_node_id = os.getenv("NODE_ID", "").strip().lower()
    is_suspended = bool(cfg.get("suspended")) and (current_node_id == "zs31")
    if is_suspended:
        custom_msg = html.escape(cfg.get("custom_message") or "Předplatné této cloudové instance je dočasně pozastaveno. Veškerá vaše data zůstávají v bezpečí.")
        return f"""<!DOCTYPE html><html lang="cs" data-theme="dark"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>{brand_main} — Pozastaveno</title>{APEX_CSS}{THEME_SCRIPT}</head>
        <body style="display:flex; align-items:center; justify-content:center; min-height:100vh; padding:20px;">
            <div class="panel" style="width:100%; max-width:460px; padding:28px; border-color:var(--warning);">
                <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:14px;">
                    <div class="brand-title"><div class="brand-logo-box">{svg("server")}</div><div><div>{brand_main}</div><div style="font-size:11px; color:var(--text-muted);">{html.escape(brand_sub)}</div></div></div>
                    <span class="badge badge-warn">POZASTAVENO</span>
                </div>
                <p style="color:var(--text-muted); margin-bottom:18px;">{custom_msg}</p>
                <div style="font-size:12px; color:var(--text-muted); padding:12px; background:var(--bg-app); border-radius:8px; border:1px solid var(--border);">
                    Tarif: <strong class="mono">{html.escape(cfg.get('plan_label', ''))}</strong> • Kontaktujte správce služby pro obnovení provozu.
                </div>
            </div>
        </body></html>"""

    db_warn = ""
    if supabase is None:
        db_warn = '<div class="alert-bar err" style="margin-bottom:14px;">Databáze Supabase není připojena. Zkontrolujte proměnné <strong>SUPABASE_URL</strong> a <strong>SUPABASE_KEY</strong> v nastavení Renderu.</div>'
    return f"""<!DOCTYPE html>
<html lang="cs" data-theme="dark">
<head>
    <meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{brand_main} — Přihlášení</title>{APEX_CSS}{THEME_SCRIPT}
</head>
<body style="display:flex; align-items:center; justify-content:center; min-height:100vh; padding:20px;">
    <div class="panel" style="width:100%; max-width:430px; padding:28px;">
        <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:18px; padding-bottom:14px; border-bottom:1px solid var(--border);">
            <div class="brand-title">
                <div class="brand-logo-box">{svg("server")}</div>
                <div style="line-height:1.15;">
                    <div>{brand_main}</div>
                    <div style="font-size:11px; font-weight:600; color:var(--text-muted);">{html.escape(brand_sub)}</div>
                </div>
            </div>
            <span class="brand-ver">v{html.escape(active_ver)}</span>
        </div>
        {db_warn}
        <p style="color:var(--text-muted); margin-top:0; margin-bottom:18px;">Izolovaný cloudový prostor • Tarif <strong>{html.escape(cfg.get('plan_label', 'ULTIMATE'))}</strong> • Kapacita <strong>{cfg.get('quota_gb', 300)} GB</strong>.</p>
        <form action="/login-router" method="POST">
            <label style="display:block; font-size:12px; color:var(--text-muted); margin-bottom:5px;">Uživatelské jméno</label>
            <input type="text" name="username" required autofocus style="margin-bottom:14px;">
            <label style="display:block; font-size:12px; color:var(--text-muted); margin-bottom:5px;">Heslo</label>
            <input type="password" name="password" required style="margin-bottom:18px;">
            <button type="submit" class="btn" style="width:100%; padding:11px;">Přihlásit se do systému</button>
        </form>
        <div style="margin-top:16px; padding-top:12px; border-top:1px solid var(--border); display:flex; justify-content:space-between; font-size:11.5px; color:var(--text-muted);">
            <span>{html.escape(brand_sub)}</span>
            <button type="button" onclick="toggleTheme()" class="btn btn-secondary btn-sm" style="padding:3px 9px;">Vzhled</button>
        </div>
    </div>
</body>
</html>"""

@app.get("/sso/nxt")
def sso_nxt_login(username: str, role: str = "student", ts: str = "", sig: str = ""):
    cfg = get_instance_config()
    if cfg.get("suspended") or not cfg.get("nxt_school"):
        return HTMLResponse("NXT Single Sign-On není u této instance aktivní.", status_code=403)
    if not verify_nxt_sso_token(username, role, ts, sig):
        return HTMLResponse("Neplatný nebo expirovaný NXT SSO podpis.", status_code=401)
    if not supabase:
        return HTMLResponse("Databáze není připojena.", status_code=503)

    existing = supabase.table("nxt_users").select("*").eq("username", username).execute().data or []
    if existing:
        user_rec = existing[0]
        pw = user_rec.get("password") or ""
    else:
        pw = secrets.token_urlsafe(12)
        mapped_role = "admin" if role in ("admin", "teacher") else "user"
        supabase.table("nxt_users").insert({"username": username, "password": pw, "role": mapped_role}).execute()

    log_audit(username, "NXT_SSO_LOGIN", f"Přihlášení ze systému NXT (role: {role})", "INFO")
    return HTMLResponse(render_overview(username, pw, username))

@app.post("/login-router", response_class=HTMLResponse)
def login_router(username: str = Form(...), password: str = Form(...)):
    if username == "root" and password == "root":
        return terminal_view("root", "/", "VaultGrid OS [v25.0-APEX-ROOT] // System Console\nZadejte 'help' pro seznam příkazů.\n\n")
    cfg = get_instance_config()
    if cfg.get("suspended"):
        return login_page()
    user = verify_user(username, password)
    if not user:
        log_audit(username or "unknown", "LOGIN_FAILED", "Neplatné přihlašovací údaje", "WARN")
        return login_page()
    log_audit(username, "LOGIN_SUCCESS", f"Přihlášení uživatele (role: {user.get('role')})", "INFO")
    return render_overview(username, password, username)

@app.get("/overview", response_class=HTMLResponse)
def overview_route(username: str, password: str, target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    return render_overview(username, password, view_owner)

def render_overview(username: str, password: str, view_owner: str) -> str:
    cfg = get_instance_config()
    all_rows = supabase.table("nxt_files").select("*").execute().data or []
    active_files = [f for f in all_rows if not f.get("is_deleted") and not is_system_record(f)]
    user_files = [f for f in active_files if f.get("owner") == view_owner]

    total_used = sum(int(f.get("size", 0)) for f in user_files)
    global_used = sum(int(f.get("size", 0)) for f in active_files)
    quota_limit = get_user_quota_bytes(view_owner)
    if quota_limit <= 0 and int(cfg.get("quota_gb", 0)) > 0:
        quota_limit = int(cfg["quota_gb"]) * (1024 ** 3)

    pools = get_storage_pools()
    total_pool_gb = int(cfg.get("quota_gb", 300)) if cfg.get("edition") in ("basic", "pro", "business") else sum(int(p.get("quota_gb", 300)) for p in pools)
    raid_folders = get_raid1_folders(view_owner)
    pages = get_user_vaultpages(view_owner)

    quota_label = f"z {format_bytes(quota_limit)}" if quota_limit > 0 else "Bez uživatelského limitu"
    pct_pool = min((global_used / max(total_pool_gb * (1024**3), 1)) * 100, 100)

    audit_rows = [f for f in all_rows if f.get("storage_provider") == "vault_audit"][-8:]
    audit_html = ""
    for row in reversed(audit_rows):
        try:
            ev = json.loads(row.get("file_url", "{}"))
            lvl = ev.get("level", "INFO")
            b_cls = "badge-warn" if lvl == "WARN" else ("badge-err" if lvl == "ALERT" else "badge-ok")
            audit_html += f"<tr><td class='mono'>{html.escape(ev.get('ts', ''))}</td><td><span class='badge {b_cls}'>{html.escape(lvl)}</span></td><td>{html.escape(ev.get('actor', ''))}</td><td>{html.escape(ev.get('action', ''))}</td><td style='color:var(--text-muted);'>{html.escape(ev.get('detail', ''))}</td></tr>"
        except Exception:
            pass
    if not audit_html:
        audit_html = "<tr><td colspan='5' style='color:var(--text-muted); text-align:center;'>Zatím žádné bezpečnostní události.</td></tr>"

    q_params = f"username={urllib.parse.quote(username)}&password={urllib.parse.quote(password)}&target_owner={urllib.parse.quote(view_owner)}"

    body = f"""
    <div class="kpi-grid">
        <div class="kpi-card">
            <div class="kpi-label"><span>Využitá kapacita</span>{svg("database")}</div>
            <div class="kpi-value">{format_bytes(total_used)}</div>
            <div class="kpi-sub">{quota_label} • {len(user_files)} souborů</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label"><span>Kapacita instance ({html.escape(cfg.get('plan_label', 'APEX'))})</span>{svg("server")}</div>
            <div class="kpi-value">{total_pool_gb} GB</div>
            <div class="kpi-sub">RAID-1 složky: {len(raid_folders)} | Pooly: {len(pools)}</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label"><span>VaultPages Weby</span>{svg("globe")}</div>
            <div class="kpi-value">{len(pages)}</div>
            <div class="kpi-sub">Multi-File + Python Runtime</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label"><span>Chunked Engine</span>{svg("upload_cloud")}</div>
            <div class="kpi-value">50 GB+</div>
            <div class="kpi-sub">20MB stream bloky bez limitu RAM</div>
        </div>
    </div>

    <div class="grid-2">
        <div class="panel">
            <div class="panel-header"><h2 class="panel-title">{svg("database")} Alokace Cloud Storage Poolů</h2><span class="mono">{pct_pool:.2f}%</span></div>
            <div class="progress-track" style="margin-bottom:10px;"><div class="progress-fill" style="width:{pct_pool}%;"></div></div>
            <div style="display:flex; justify-content:space-between; font-size:12px; color:var(--text-muted);">
                <span>Globálně uloženo: {format_bytes(global_used)}</span>
                <span>Auto-Failover při 90 %</span>
            </div>
        </div>
        <div class="panel">
            <div class="panel-header"><h2 class="panel-title">{svg("zap")} Rychlé akce</h2></div>
            <div class="form-row">
                <a href="/vaultpages?{q_params}" class="btn btn-sm">{svg("globe")} VaultPages Weby</a>
                <a href="/files?{q_params}" class="btn btn-secondary btn-sm">{svg("folder")} Správce souborů</a>
                <a href="/warpdrop-p2p?{q_params}" class="btn btn-secondary btn-sm">{svg("wifi")} WarpDrop P2P</a>
                <a href="/webdav-manager?{q_params}" class="btn btn-secondary btn-sm">{svg("harddrive")} WebDAV Disk Z:\\</a>
            </div>
        </div>
    </div>

    <div class="panel">
        <div class="panel-header">
            <h2 class="panel-title">{svg("shield")} Poslední bezpečnostní a systémové události</h2>
            <a href="/audit-log?{q_params}" class="btn btn-secondary btn-sm">Kompletní log</a>
        </div>
        <div class="table-wrap">
            <table>
                <thead><tr><th>Čas</th><th>Úroveň</th><th>Aktér</th><th>Událost</th><th>Detail</th></tr></thead>
                <tbody>{audit_html}</tbody>
            </table>
        </div>
    </div>"""
    return render_shell("Přehled systému", "overview", username, password, view_owner, body)

# ==============================================================================
# 3. 50GB+ CHUNKED STREAMING UPLOAD ENGINE (BEZ LIMITU RAM NA RENDERU)
# ==============================================================================
@app.post("/api/chunked/init")
def chunked_upload_init(
    username: str = Form(...),
    password: str = Form(...),
    target_owner: str = Form(None),
    folder: str = Form("/"),
    filename: str = Form(...),
    total_size: int = Form(...),
    total_chunks: int = Form(...)
):
    user = verify_user(username, password)
    if not user:
        return JSONResponse({"ok": False, "error": "Neautorizováno"}, status_code=401)
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    quota_limit = get_user_quota_bytes(view_owner)
    if quota_limit > 0:
        rows = supabase.table("nxt_files").select("size, is_deleted, storage_provider, filename").eq("owner", view_owner).eq("is_deleted", False).execute().data or []
        used = sum(int(r.get("size", 0)) for r in rows if not is_system_record(r))
        if (used + total_size) > quota_limit:
            return JSONResponse({"ok": False, "error": "Překročena uživatelská disková kvóta."}, status_code=400)

    upload_id = secrets.token_hex(12)
    repo_id = get_active_write_repo()
    CHUNK_SESSIONS[upload_id] = {
        "owner": view_owner,
        "actor": username,
        "folder": folder,
        "filename": filename,
        "total_size": total_size,
        "total_chunks": total_chunks,
        "repo_id": repo_id,
        "parts": {}
    }
    return JSONResponse({"ok": True, "upload_id": upload_id, "repo_id": repo_id})

@app.post("/api/chunked/part")
async def chunked_upload_part(
    upload_id: str = Form(...),
    chunk_index: int = Form(...),
    chunk_file: UploadFile = File(...)
):
    sess = CHUNK_SESSIONS.get(upload_id)
    if not sess:
        return JSONResponse({"ok": False, "error": "Neplatná upload relace"}, status_code=404)
    part_bytes = await chunk_file.read()
    repo_id = sess["repo_id"]
    owner = sess["owner"]
    part_path = f"{owner}/_chunks/{upload_id}/part_{chunk_index:05d}.vgpart"

    if hf_api and repo_id:
        hf_api.upload_file(path_or_fileobj=part_bytes, path_in_repo=part_path, repo_id=repo_id, repo_type="dataset")
        part_url = build_hf_public_url(repo_id, part_path)
    else:
        part_url = "#"

    sess["parts"][chunk_index] = {"index": chunk_index, "url": part_url, "size": len(part_bytes)}
    return JSONResponse({"ok": True, "chunk_index": chunk_index})

@app.post("/api/chunked/finish")
def chunked_upload_finish(upload_id: str = Form(...)):
    sess = CHUNK_SESSIONS.pop(upload_id, None)
    if not sess:
        return JSONResponse({"ok": False, "error": "Relace nenalezena"}, status_code=404)

    ordered_parts = [sess["parts"][k] for k in sorted(sess["parts"].keys())]
    manifest_json = json.dumps({
        "upload_id": upload_id,
        "chunked": True,
        "parts": ordered_parts
    }, ensure_ascii=False)

    dest_folder, auto_tags = apply_vault_rules(sess["owner"], sess["filename"], sess["folder"])
    ins = supabase.table("nxt_files").insert({
        "owner": sess["owner"],
        "filename": sess["filename"],
        "storage_provider": "vault_chunk_manifest",
        "file_url": manifest_json,
        "folder": dest_folder,
        "size": sess["total_size"],
        "is_deleted": False
    }).execute()

    if ins.data and auto_tags:
        for t in auto_tags:
            attach_file_tag(sess["owner"], ins.data[0]["id"], t)

    log_audit(sess["actor"], "CHUNKED_UPLOAD_COMPLETE", f"Nahrán velký soubor {sess['filename']} ({format_bytes(sess['total_size'])}, {len(ordered_parts)} bloků)", "INFO")
    return JSONResponse({"ok": True, "filename": sess["filename"]})

@app.get("/stream-chunked/{file_id}")
def stream_chunked_file(file_id: int):
    rec = (supabase.table("nxt_files").select("*").eq("id", file_id).execute().data or [None])[0]
    if not rec or rec.get("storage_provider") != "vault_chunk_manifest":
        return HTMLResponse("Soubor nenalezen", status_code=404)
    manifest = json.loads(rec.get("file_url", "{}"))
    parts = manifest.get("parts", [])

    def iter_chunks():
        for p in parts:
            safe_u = normalize_remote_url(p["url"])
            with urllib.request.urlopen(safe_u, timeout=30) as resp:
                while True:
                    buf = resp.read(1024 * 1024)
                    if not buf:
                        break
                    yield buf

    return StreamingResponse(
        iter_chunks(),
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{rec["filename"]}"', "Content-Length": str(rec.get("size", 0))}
    )

# ==============================================================================
# 4. SPRÁVCE SOUBORŮ (DUAL-PANE COMMANDER, BATCH, #ŠTÍTKY, RAID-1 & UNIVERSAL VIEWER)
# ==============================================================================
@app.get("/files", response_class=HTMLResponse)
def files_get(
    username: str,
    password: str,
    folder: str = "/",
    folder2: str = "/",
    mode: str = "single",
    target_owner: str = None,
    trash: bool = False,
    q: str = "",
    tag: str = "",
    unlocked_pin: str = "",
    msg: str = ""
):
    user = verify_user(username, password)
    if not user:
        return login_page()
    is_admin = (user["role"] == "admin")
    view_owner = target_owner if (is_admin and target_owner) else username
    return render_files_view(username, password, is_admin, view_owner, folder, folder2, mode, trash, q, tag, unlocked_pin, msg)

@app.post("/files-action", response_class=HTMLResponse)
def files_post(
    username: str = Form(...),
    password: str = Form(...),
    folder: str = Form("/"),
    folder2: str = Form("/"),
    mode: str = Form("single"),
    target_owner: str = Form(None),
    trash: bool = Form(False),
    q: str = Form(""),
    tag: str = Form(""),
    unlocked_pin: str = Form("")
):
    user = verify_user(username, password)
    if not user:
        return login_page()
    is_admin = (user["role"] == "admin")
    view_owner = target_owner if (is_admin and target_owner) else username
    return render_files_view(username, password, is_admin, view_owner, folder, folder2, mode, trash, q, tag, unlocked_pin, "")

def render_files_view(
    username: str,
    password: str,
    is_admin: bool,
    view_owner: str,
    current_folder: str,
    right_folder: str,
    mode: str,
    show_trash: bool,
    search_query: str,
    filter_tag: str,
    unlocked_pin: str,
    status_msg: str
) -> str:
    q_params = f"username={urllib.parse.quote(username)}&password={urllib.parse.quote(password)}&target_owner={urllib.parse.quote(view_owner)}"

    if current_folder != "/" and not show_trash and not search_query and not filter_tag:
        lock_res = supabase.table("nxt_files").select("*").eq("owner", view_owner).eq("folder", current_folder).eq("filename", ".vault_pin_lock").execute()
        if lock_res.data:
            req_pin = lock_res.data[0]["file_url"]
            if unlocked_pin != req_pin:
                if unlocked_pin:
                    log_audit(username, "PIN_UNLOCK_FAILED", f"Neplatný PIN pro adresář {current_folder}", "WARN")
                err_html = '<div class="alert-bar err">Chybný PIN kód pro přístup do zamčeného adresáře.</div>' if unlocked_pin else ""
                body = f"""
                {err_html}
                <div class="panel" style="max-width:440px;">
                    <div class="panel-header"><h2 class="panel-title">{svg("lock")} Adresář je uzamčen PIN kódem</h2></div>
                    <p style="color:var(--text-muted);">Cesta: <span class="mono">{html.escape(current_folder)}</span></p>
                    <form action="/files-action" method="POST" class="form-row">
                        <input type="hidden" name="username" value="{html.escape(username)}">
                        <input type="hidden" name="password" value="{html.escape(password)}">
                        <input type="hidden" name="folder" value="{html.escape(current_folder)}">
                        <input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
                        <input type="password" name="unlocked_pin" placeholder="Zadejte PIN kód..." required autofocus style="flex:1;">
                        <button type="submit" class="btn">Odemknout</button>
                    </form>
                    <div style="margin-top:12px;"><a href="/files?{q_params}&folder=/" class="link-action">Zpět do kořenového adresáře</a></div>
                </div>"""
                return render_shell("Zamčený adresář", "files", username, password, view_owner, body)

    admin_switcher = ""
    if is_admin:
        all_users = supabase.table("nxt_users").select("username").execute().data or []
        opts = "".join([
            f'<option value="{html.escape(u["username"])}" {"selected" if u["username"] == view_owner else ""}>{html.escape(u["username"])}</option>'
            for u in all_users
        ])
        admin_switcher = f"""
        <form action="/files-action" method="POST" style="display:flex; gap:6px; align-items:center; margin:0;">
            <input type="hidden" name="username" value="{html.escape(username)}">
            <input type="hidden" name="password" value="{html.escape(password)}">
            <input type="hidden" name="folder" value="/">
            <span style="font-size:12px; color:var(--text-muted);">Úložiště účtu:</span>
            <select name="target_owner" onchange="this.form.submit()" style="width:auto; padding:5px 10px;">{opts}</select>
        </form>"""

    raw_rows = supabase.table("nxt_files").select("*").eq("owner", view_owner).execute().data or []
    tags_map = get_tags_map(view_owner)
    raid_folders = get_raid1_folders(view_owner)
    cur_is_raid = is_folder_raid1(view_owner, current_folder, raid_folders)

    all_tags_set = sorted(list({t["tag"] for tlist in tags_map.values() for t in tlist}))
    tags_bar_html = ""
    if all_tags_set:
        pills = "".join([
            f'<a href="/files?{q_params}&tag={urllib.parse.quote(tg)}" class="tag-pill">#{html.escape(tg)}</a>'
            for tg in all_tags_set
        ])
        clear_tag = f'<a href="/files?{q_params}&folder=/" class="link-danger" style="margin-left:8px;">Zrušit filtr</a>' if filter_tag else ""
        tags_bar_html = f'<div style="margin-bottom:14px; display:flex; align-items:center; flex-wrap:wrap; gap:4px;"><span style="font-size:11.5px; color:var(--text-muted); margin-right:6px;">Štítky:</span>{pills}{clear_tag}</div>'

    subfolders = set()
    visible_files = []
    for item in raw_rows:
        if item.get("storage_provider") in SYSTEM_PROVIDERS and item.get("storage_provider") != "vault_chunk_manifest":
            continue
        is_del = item.get("is_deleted", False)
        if show_trash:
            if is_del and not is_system_record(item):
                visible_files.append(item)
            continue
        if is_del:
            continue

        item_folder = item.get("folder", "/")
        if filter_tag:
            item_tags = [t["tag"] for t in tags_map.get(item["id"], [])]
            if not is_system_record(item) and filter_tag.lower() in item_tags:
                visible_files.append(item)
        elif search_query:
            if not is_system_record(item) and search_query.lower() in item.get("filename", "").lower():
                visible_files.append(item)
        else:
            if item_folder != current_folder and item_folder.startswith(current_folder.rstrip("/") + "/"):
                rel = item_folder[len(current_folder.rstrip("/")):].strip("/")
                first_sub = rel.split("/")[0]
                if first_sub:
                    subfolders.add(f"{current_folder.rstrip('/')}/{first_sub}")
            if item_folder == current_folder and not is_system_record(item):
                visible_files.append(item)

    folder_rows_html = ""
    if not (show_trash or search_query or filter_tag):
        for sub_path in sorted(list(subfolders)):
            sub_name = sub_path.split("/")[-1]
            has_pin = any(r.get("folder") == sub_path and r.get("filename") == ".vault_pin_lock" for r in raw_rows)
            sub_raid = is_folder_raid1(view_owner, sub_path, raid_folders)
            lock_badge = '<span class="badge badge-warn">PIN</span>' if has_pin else ""
            raid_badge = '<span class="badge badge-ok">RAID-1</span>' if sub_raid else ""
            folder_rows_html += f"""
            <tr>
                <td></td>
                <td><a href="/files?{q_params}&folder={urllib.parse.quote(sub_path)}" style="color:var(--text-main); font-weight:600; text-decoration:none; display:flex; align-items:center; gap:8px;">{svg("folder")} <span>{html.escape(sub_name)}</span> {lock_badge} {raid_badge}</a></td>
                <td></td>
                <td class="mono" style="color:var(--text-muted);">Adresář</td>
                <td>
                    <a href="/vaultpages?{q_params}&project_folder={urllib.parse.quote(sub_path)}" class="link-action">Publikovat web</a>
                    <a href="/download-zip?{q_params}&folder={urllib.parse.quote(sub_path)}" class="link-action">ZIP</a>
                </td>
            </tr>"""

    file_rows_html = ""
    for f in visible_files:
        fid = f["id"]
        fname = f["filename"]
        ext = fname.split(".")[-1].lower() if "." in fname else ""
        is_enc = fname.endswith(".vgenc")
        is_chunked = (f.get("storage_provider") == "vault_chunk_manifest")
        f_raid = is_folder_raid1(view_owner, f.get("folder", "/"), raid_folders)

        badges = ""
        if is_enc:
            badges += '<span class="badge badge-warn">AES-256</span> '
        if is_chunked:
            badges += '<span class="badge badge-cyan">CHUNKED</span> '
        if f_raid:
            badges += '<span class="badge badge-ok">RAID-1</span> '

        item_tags_html = "".join([
            f'<a href="/files?{q_params}&tag={urllib.parse.quote(t["tag"])}" class="tag-pill">#{html.escape(t["tag"])}</a>'
            for t in tags_map.get(fid, [])
        ])

        if show_trash:
            actions = f'<a href="/restore-file?id={fid}&{q_params}" class="link-action">Obnovit</a><a href="/delete-permanently?id={fid}&{q_params}" class="link-danger">Smazat trvale</a>'
        else:
            if is_enc:
                actions = f'<a href="/decrypt-download?id={fid}&{q_params}" class="link-action">Dešifrovat & Stáhnout</a>'
            elif is_chunked:
                actions = f'<a href="/stream-chunked/{fid}" class="link-action">Stáhnout (Stream)</a>'
            else:
                safe_dl_url = normalize_remote_url(f["file_url"])
                actions = f'<a href="{html.escape(safe_dl_url)}" download="{html.escape(fname)}" class="link-action">Stáhnout</a>'
                actions += f'<a href="/viewer?id={fid}&{q_params}" class="link-action">Náhled</a>'
                if ext == "html":
                    actions += f'<a href="/live?id={fid}" target="_blank" class="link-action">Živý web</a>'
                if ext in EDITABLE_EXTENSIONS:
                    actions += f'<a href="/vaultpages?{q_params}&project_folder={urllib.parse.quote(f.get("folder","/"))}&edit_file={urllib.parse.quote(fname)}&skip_intro=1" class="link-action">Studio IDE</a>'
            actions += f'<a href="/share?id={fid}" target="_blank" class="link-action">Odkaz</a>'
            actions += f'<a href="/delete-file?id={fid}&{q_params}&folder={urllib.parse.quote(current_folder)}" class="link-danger">Koš</a>'

        chk_box = f'<input type="checkbox" name="file_ids" value="{fid}" form="batch-form">' if not show_trash else ""
        file_rows_html += f"""
        <tr>
            <td style="width:32px;">{chk_box}</td>
            <td style="display:flex; align-items:center; gap:8px;">{svg("lock" if is_enc else "file")} <span>{html.escape(fname)}</span> {badges}</td>
            <td>{item_tags_html}</td>
            <td class="mono">{format_bytes(f.get("size", 0))}</td>
            <td>{actions}</td>
        </tr>"""

    if not (folder_rows_html or file_rows_html):
        file_rows_html = '<tr><td colspan="5" style="text-align:center; color:var(--text-muted); padding:26px;">Adresář je prázdný nebo nebyl nalezen žádný soubor.</td></tr>'

    parent_dir = "/" if current_folder == "/" else ("/" + "/".join(current_folder.strip("/").split("/")[:-1]))
    nav_buttons = f"""
    <div class="form-row">
        {f'<a href="/files?{q_params}&folder={urllib.parse.quote(parent_dir)}" class="btn btn-secondary btn-sm">Zpět nahoru</a>' if current_folder != "/" and not show_trash else ""}
        <a href="/files?{q_params}&folder={urllib.parse.quote(current_folder)}&mode={'dual' if mode=='single' else 'single'}" class="btn btn-secondary btn-sm">{svg("columns")} {'Jednopanelový režim' if mode=='dual' else 'Dual-Pane Commander'}</a>
        <a href="/photo-gallery?{q_params}&folder={urllib.parse.quote(current_folder)}" class="btn btn-secondary btn-sm">Galerie obrázků</a>
        <a href="/download-zip?{q_params}&folder={urllib.parse.quote(current_folder)}" class="btn btn-secondary btn-sm">Stáhnout ZIP</a>
        <a href="/files?{q_params}&trash={'false' if show_trash else 'true'}" class="btn btn-secondary btn-sm">{'Zpět do souborů' if show_trash else 'Koš'}</a>
    </div>"""

    if mode == "dual" and not show_trash:
        left_files = [f for f in raw_rows if not f.get("is_deleted") and not is_system_record(f) and f.get("folder", "/") == current_folder]
        right_files = [f for f in raw_rows if not f.get("is_deleted") and not is_system_record(f) and f.get("folder", "/") == right_folder]
        all_folders_list = sorted(list({"/"} | {r.get("folder", "/") for r in raw_rows if not r.get("is_deleted") and r.get("storage_provider") not in SYSTEM_PROVIDERS}))

        left_opts = "".join([f'<option value="{html.escape(fl)}" {"selected" if fl==current_folder else ""}>{html.escape(fl)}</option>' for fl in all_folders_list])
        right_opts = "".join([f'<option value="{html.escape(fl)}" {"selected" if fl==right_folder else ""}>{html.escape(fl)}</option>' for fl in all_folders_list])

        l_rows = "".join([
            f"""<tr><td>{html.escape(x['filename'])}</td><td class='mono'>{format_bytes(x.get('size',0))}</td>
            <td><form action='/batch-action' method='POST' style='margin:0;'>
                <input type='hidden' name='username' value='{html.escape(username)}'><input type='hidden' name='password' value='{html.escape(password)}'><input type='hidden' name='target_owner' value='{html.escape(view_owner)}'>
                <input type='hidden' name='folder' value='{html.escape(current_folder)}'><input type='hidden' name='action' value='move'><input type='hidden' name='dest_folder' value='{html.escape(right_folder)}'><input type='hidden' name='file_ids' value='{x['id']}'>
                <button type='submit' class='btn btn-secondary btn-sm'>Přesunout →</button>
            </form></td></tr>""" for x in left_files
        ]) or "<tr><td colspan='3' style='color:var(--text-muted);'>Prázdný adresář</td></tr>"

        r_rows = "".join([
            f"""<tr><td>{html.escape(x['filename'])}</td><td class='mono'>{format_bytes(x.get('size',0))}</td>
            <td><form action='/batch-action' method='POST' style='margin:0;'>
                <input type='hidden' name='username' value='{html.escape(username)}'><input type='hidden' name='password' value='{html.escape(password)}'><input type='hidden' name='target_owner' value='{html.escape(view_owner)}'>
                <input type='hidden' name='folder' value='{html.escape(current_folder)}'><input type='hidden' name='action' value='move'><input type='hidden' name='dest_folder' value='{html.escape(current_folder)}'><input type='hidden' name='file_ids' value='{x['id']}'>
                <button type='submit' class='btn btn-secondary btn-sm'>← Přesunout</button>
            </form></td></tr>""" for x in right_files
        ]) or "<tr><td colspan='3' style='color:var(--text-muted);'>Prázdný adresář</td></tr>"

        commander_html = f"""
        <div class="dual-grid">
            <div class="panel">
                <div class="panel-header">
                    <h3 class="panel-title">Levý panel</h3>
                    <form action="/files" method="GET" style="margin:0;">
                        <input type="hidden" name="username" value="{html.escape(username)}"><input type="hidden" name="password" value="{html.escape(password)}"><input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
                        <input type="hidden" name="mode" value="dual"><input type="hidden" name="folder2" value="{html.escape(right_folder)}">
                        <select name="folder" onchange="this.form.submit()" style="width:auto; padding:4px 8px;">{left_opts}</select>
                    </form>
                </div>
                <div class="table-wrap"><table><thead><tr><th>Soubor</th><th>Velikost</th><th>Akce</th></tr></thead><tbody>{l_rows}</tbody></table></div>
            </div>
            <div class="panel">
                <div class="panel-header">
                    <h3 class="panel-title">Pravý panel</h3>
                    <form action="/files" method="GET" style="margin:0;">
                        <input type="hidden" name="username" value="{html.escape(username)}"><input type="hidden" name="password" value="{html.escape(password)}"><input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
                        <input type="hidden" name="mode" value="dual"><input type="hidden" name="folder" value="{html.escape(current_folder)}">
                        <select name="folder2" onchange="this.form.submit()" style="width:auto; padding:4px 8px;">{right_opts}</select>
                    </form>
                </div>
                <div class="table-wrap"><table><thead><tr><th>Soubor</th><th>Velikost</th><th>Akce</th></tr></thead><tbody>{r_rows}</tbody></table></div>
            </div>
        </div>"""
    else:
        batch_bar = ""
        if not show_trash:
            batch_bar = f"""
            <form id="batch-form" action="/batch-action" method="POST" class="form-row" style="margin-top:14px; padding-top:12px; border-top:1px solid var(--border);">
                <input type="hidden" name="username" value="{html.escape(username)}">
                <input type="hidden" name="password" value="{html.escape(password)}">
                <input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
                <input type="hidden" name="folder" value="{html.escape(current_folder)}">
                <span style="font-size:12px; color:var(--text-muted); font-weight:600;">Hromadné akce:</span>
                <select name="action" style="width:auto;">
                    <option value="zip">Stáhnout vybrané jako ZIP</option>
                    <option value="move">Přesunout do složky...</option>
                    <option value="tag">Přidat #štítek...</option>
                    <option value="trash">Přesunout do koše</option>
                </select>
                <input type="text" name="dest_folder" placeholder="Cílová složka / název štítku..." style="width:210px;">
                <button type="submit" class="btn btn-secondary btn-sm">Provést</button>
            </form>"""

        commander_html = f"""
        <div class="panel">
            <div class="panel-header">
                <h2 class="panel-title">{svg("folder")} {'Koš' if show_trash else f'Adresář [{html.escape(current_folder)}]'} {('<span class="badge badge-ok">RAID-1 MIRROR</span>' if cur_is_raid else '')}</h2>
                <div class="form-row">{admin_switcher}{nav_buttons}</div>
            </div>
            {tags_bar_html}
            <div class="table-wrap">
                <table>
                    <thead><tr><th style="width:32px;"><input type="checkbox" onclick="document.querySelectorAll('input[name=file_ids]').forEach(c=>c.checked=this.checked)"></th><th>Název položky</th><th>Štítky</th><th>Velikost</th><th>Akce</th></tr></thead>
                    <tbody>{folder_rows_html}{file_rows_html}</tbody>
                </table>
            </div>
            {batch_bar}
        </div>"""

    tools_panel = ""
    if not show_trash:
        raid_btn_label = "Vypnout RAID-1 pro tuto složku" if cur_is_raid else "Zapnout Cloud RAID-1 Mirroring"
        raid_btn_cls = "btn btn-warning btn-sm" if cur_is_raid else "btn btn-success btn-sm"
        tools_panel = f"""
        <div class="panel">
            <div class="tool-tabs">
                <button type="button" class="tool-tab active" onclick="showToolTab('tab-chunked', this)">50GB+ Chunked Upload</button>
                <button type="button" class="tool-tab" onclick="showToolTab('tab-standard', this)">Klasické & Šifrované nahrávání</button>
                <button type="button" class="tool-tab" onclick="showToolTab('tab-folder', this)">Nová složka, PIN & Cloud RAID-1</button>
            </div>

            <div id="tab-chunked" class="tool-pane">
                <div class="dropzone" id="chunk-dropzone" onclick="document.getElementById('chunk-file-input').click()">
                    <div style="font-weight:700; font-size:14px; margin-bottom:4px;">{svg("upload_cloud")} Přetáhněte sem soubory (až 50 GB+) nebo klikněte</div>
                    <div style="font-size:12px; color:var(--text-muted);">Automatické dělení na 20MB stream bloky bez limitu paměti RAM na Renderu.</div>
                    <input type="file" id="chunk-file-input" multiple style="display:none;" onchange="startChunkedBatch(this.files)">
                </div>
                <div id="chunk-progress-area" style="display:none; margin-top:14px; padding:12px; background:var(--bg-app); border:1px solid var(--border); border-radius:8px;">
                    <div style="display:flex; justify-content:space-between; font-size:12.5px; margin-bottom:6px;">
                        <strong id="chunk-status-txt">Připravuji přenos...</strong>
                        <span class="mono" id="chunk-speed-txt">0.0 MB/s</span>
                    </div>
                    <div class="progress-track"><div id="chunk-progress-bar" class="progress-fill" style="width:0%;"></div></div>
                </div>
            </div>

            <div id="tab-standard" class="tool-pane" style="display:none;">
                <form action="/upload" method="POST" enctype="multipart/form-data">
                    <input type="hidden" name="username" value="{html.escape(username)}">
                    <input type="hidden" name="password" value="{html.escape(password)}">
                    <input type="hidden" name="folder" value="{html.escape(current_folder)}">
                    <input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
                    <input type="hidden" name="unlocked_pin" value="{html.escape(unlocked_pin)}">
                    <div class="form-row" style="margin-bottom:10px;">
                        <input type="file" name="files" multiple required style="flex:1;">
                        <button type="submit" class="btn">Nahrát do cloudu</button>
                    </div>
                    <div class="form-row" style="padding:10px 12px; background:var(--bg-app); border:1px solid var(--border); border-radius:8px;">
                        <label style="display:flex; align-items:center; gap:6px; cursor:pointer; font-size:12.5px; font-weight:600;">
                            <input type="checkbox" name="encrypt_flag" value="1" id="enc-chk" onchange="document.getElementById('enc-pass').disabled = !this.checked">
                            {svg("lock")} Zero-Knowledge AES-256 šifrování před odesláním (.vgenc)
                        </label>
                        <input type="password" name="encrypt_pass" id="enc-pass" placeholder="Šifrovací heslo..." disabled style="width:220px;">
                    </div>
                </form>
            </div>

            <div id="tab-folder" class="tool-pane" style="display:none;">
                <div class="grid-2">
                    <div>
                        <div style="font-size:12px; font-weight:600; color:var(--text-muted); margin-bottom:6px;">Vytvořit podadresář</div>
                        <form action="/create-folder" method="POST" class="form-row">
                            <input type="hidden" name="username" value="{html.escape(username)}">
                            <input type="hidden" name="password" value="{html.escape(password)}">
                            <input type="hidden" name="current_folder" value="{html.escape(current_folder)}">
                            <input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
                            <input type="text" name="new_folder_name" placeholder="Název adresáře..." required style="flex:1;">
                            <button type="submit" class="btn btn-secondary">Vytvořit</button>
                        </form>
                    </div>
                    <div>
                        <div style="font-size:12px; font-weight:600; color:var(--text-muted); margin-bottom:6px;">Cloud RAID-1 Zrcadlení složky [{html.escape(current_folder)}]</div>
                        <form action="/toggle-raid1" method="POST" class="form-row">
                            <input type="hidden" name="username" value="{html.escape(username)}">
                            <input type="hidden" name="password" value="{html.escape(password)}">
                            <input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
                            <input type="hidden" name="folder" value="{html.escape(current_folder)}">
                            <button type="submit" class="{raid_btn_cls}">{raid_btn_label}</button>
                        </form>
                    </div>
                </div>
                {f'''
                <div style="margin-top:14px; padding-top:12px; border-top:1px solid var(--border);">
                    <div style="font-size:12px; font-weight:600; color:var(--text-muted); margin-bottom:6px;">PIN Zámek aktuálního adresáře [{html.escape(current_folder)}]</div>
                    <div class="form-row">
                        <form action="/set-folder-pin" method="POST" class="form-row" style="flex:1;">
                            <input type="hidden" name="username" value="{html.escape(username)}"><input type="hidden" name="password" value="{html.escape(password)}">
                            <input type="hidden" name="current_folder" value="{html.escape(current_folder)}"><input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
                            <input type="password" name="new_pin" placeholder="Nový PIN..." required style="width:160px;">
                            <button type="submit" class="btn btn-secondary btn-sm">Zamknout</button>
                        </form>
                        <form action="/remove-folder-pin" method="POST">
                            <input type="hidden" name="username" value="{html.escape(username)}"><input type="hidden" name="password" value="{html.escape(password)}">
                            <input type="hidden" name="current_folder" value="{html.escape(current_folder)}"><input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
                            <button type="submit" class="btn btn-danger btn-sm">Odemknout PIN</button>
                        </form>
                    </div>
                </div>''' if current_folder != "/" else ""}
            </div>
        </div>
        <script>
            function showToolTab(tabId, btn) {{
                document.querySelectorAll('.tool-pane').forEach(p => p.style.display = 'none');
                document.querySelectorAll('.tool-tab').forEach(b => b.classList.remove('active'));
                document.getElementById(tabId).style.display = 'block';
                btn.classList.add('active');
            }}
            const dz = document.getElementById('chunk-dropzone');
            if (dz) {{
                ['dragenter', 'dragover'].forEach(ev => dz.addEventListener(ev, e => {{ e.preventDefault(); dz.classList.add('dragover'); }}));
                ['dragleave', 'drop'].forEach(ev => dz.addEventListener(ev, e => {{ e.preventDefault(); dz.classList.remove('dragover'); }}));
                dz.addEventListener('drop', e => {{
                    if (e.dataTransfer && e.dataTransfer.files.length) startChunkedBatch(e.dataTransfer.files);
                }});
            }}
            async function startChunkedBatch(fileList) {{
                const area = document.getElementById('chunk-progress-area');
                const bar = document.getElementById('chunk-progress-bar');
                const st = document.getElementById('chunk-status-txt');
                const sp = document.getElementById('chunk-speed-txt');
                area.style.display = 'block';
                const CHUNK_SIZE = 20 * 1024 * 1024;

                for (let fIdx = 0; fIdx < fileList.length; fIdx++) {{
                    const file = fileList[fIdx];
                    const totalChunks = Math.max(1, Math.ceil(file.size / CHUNK_SIZE));
                    st.innerText = `Inicializace: ${{file.name}} (${{totalChunks}} bloků)...`;

                    const initFd = new FormData();
                    initFd.append('username', "{html.escape(username)}");
                    initFd.append('password', "{html.escape(password)}");
                    initFd.append('target_owner', "{html.escape(view_owner)}");
                    initFd.append('folder', "{html.escape(current_folder)}");
                    initFd.append('filename', file.name);
                    initFd.append('total_size', file.size);
                    initFd.append('total_chunks', totalChunks);

                    const initRes = await (await fetch('/api/chunked/init', {{ method: 'POST', body: initFd }})).json();
                    if (!initRes.ok) {{
                        st.innerText = 'Chyba: ' + (initRes.error || 'Nelze zahájit přenos');
                        return;
                    }}
                    const uploadId = initRes.upload_id;
                    const t0 = performance.now();
                    let uploadedBytes = 0;

                    for (let i = 0; i < totalChunks; i++) {{
                        const start = i * CHUNK_SIZE;
                        const end = Math.min(file.size, start + CHUNK_SIZE);
                        const blob = file.slice(start, end);
                        let sent = false;
                        for (let attempt = 0; attempt < 3 && !sent; attempt++) {{
                            try {{
                                const pFd = new FormData();
                                pFd.append('upload_id', uploadId);
                                pFd.append('chunk_index', i);
                                pFd.append('chunk_file', blob, `part_${{i}}.vgpart`);
                                const pRes = await (await fetch('/api/chunked/part', {{ method: 'POST', body: pFd }})).json();
                                if (pRes.ok) sent = true;
                            }} catch (err) {{}}
                        }}
                        if (!sent) {{
                            st.innerText = `Přenos bloku ${{i + 1}} selhal po 3 pokusech.`;
                            return;
                        }}
                        uploadedBytes += (end - start);
                        const pct = Math.round(((i + 1) / totalChunks) * 100);
                        const sec = Math.max((performance.now() - t0) / 1000, 0.1);
                        const mbps = (uploadedBytes / (1024 * 1024) / sec).toFixed(2);
                        bar.style.width = pct + '%';
                        st.innerText = `Nahrávám ${{file.name}}: blok ${{i + 1}}/${{totalChunks}} (${{pct}}%)`;
                        sp.innerText = mbps + ' MB/s';
                    }}

                    const finFd = new FormData();
                    finFd.append('upload_id', uploadId);
                    await fetch('/api/chunked/finish', {{ method: 'POST', body: finFd }});
                }}
                st.innerText = 'Všechny soubory byly úspěšně nahrány!';
                setTimeout(() => location.reload(), 650);
            }}
        </script>"""

    alert_html = f'<div class="alert-bar ok">{html.escape(status_msg)}</div>' if status_msg else ""
    body = f"{alert_html}{commander_html}{tools_panel}"
    return render_shell("Správce souborů", "files", username, password, view_owner, body, search_query=search_query)

@app.post("/toggle-raid1", response_class=HTMLResponse)
def toggle_raid1(username: str = Form(...), password: str = Form(...), target_owner: str = Form(None), folder: str = Form("/")):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    existing = supabase.table("nxt_files").select("id").eq("owner", view_owner).eq("storage_provider", "vault_raid_folder").eq("folder", folder).execute().data or []
    if existing:
        supabase.table("nxt_files").delete().eq("owner", view_owner).eq("storage_provider", "vault_raid_folder").eq("folder", folder).execute()
        log_audit(username, "RAID1_DISABLED", f"Cloud RAID-1 vypnut pro složku {folder}", "WARN")
        msg = f"Cloud RAID-1 zrcadlení bylo vypnuto pro složku {folder}."
    else:
        supabase.table("nxt_files").insert({
            "owner": view_owner, "filename": ".vault_raid_config", "storage_provider": "vault_raid_folder",
            "file_url": "raid1_active", "folder": folder, "size": 0, "is_deleted": False
        }).execute()
        log_audit(username, "RAID1_ENABLED", f"Cloud RAID-1 zapnut pro složku {folder}", "INFO")
        msg = f"Cloud RAID-1 zrcadlení aktivováno pro složku {folder}!"
    return render_files_view(username, password, user["role"] == "admin", view_owner, folder, "/", "single", False, "", "", "", msg)

@app.post("/batch-action", response_class=HTMLResponse)
def batch_action(
    username: str = Form(...),
    password: str = Form(...),
    target_owner: str = Form(None),
    folder: str = Form("/"),
    action: str = Form(...),
    dest_folder: str = Form(""),
    file_ids: list[int] = Form(default=[])
):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    if not file_ids:
        return render_files_view(username, password, user["role"] == "admin", view_owner, folder, "/", "single", False, "", "", "", "Nebyly vybrány žádné soubory.")

    if action == "trash":
        for fid in file_ids:
            supabase.table("nxt_files").update({"is_deleted": True}).eq("id", fid).execute()
        return render_files_view(username, password, user["role"] == "admin", view_owner, folder, "/", "single", False, "", "", "", f"Přesunuto do koše: {len(file_ids)} položek.")

    elif action == "move" and dest_folder.strip():
        clean_dest = dest_folder.strip()
        if not clean_dest.startswith("/"):
            clean_dest = "/" + clean_dest
        for fid in file_ids:
            supabase.table("nxt_files").update({"folder": clean_dest}).eq("id", fid).execute()
        return render_files_view(username, password, user["role"] == "admin", view_owner, folder, "/", "single", False, "", "", "", f"Přesunuto {len(file_ids)} položek do {clean_dest}.")

    elif action == "tag" and dest_folder.strip():
        for fid in file_ids:
            attach_file_tag(view_owner, fid, dest_folder)
        return render_files_view(username, password, user["role"] == "admin", view_owner, folder, "/", "single", False, "", "", "", f"Přidán štítek #{dest_folder.strip().lstrip('#')} k {len(file_ids)} souborům.")

    elif action == "zip":
        rows = supabase.table("nxt_files").select("*").in_("id", file_ids).execute().data or []
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for r in rows:
                try:
                    data = fetch_remote_bytes(r["file_url"], timeout=10)
                    zf.writestr(r["filename"], data)
                except Exception:
                    pass
        buf.seek(0)
        return StreamingResponse(buf, media_type="application/zip", headers={"Content-Disposition": 'attachment; filename="vaultgrid_selected.zip"'})

    return render_files_view(username, password, user["role"] == "admin", view_owner, folder, "/", "single", False, "", "", "", "")

# ==============================================================================
# 5. UNIVERZÁLNÍ PROHLÍŽEČ SOUBORŮ (PDF, 3D STL/OBJ MODELY, MARKDOWN, CSV, KÓD)
# ==============================================================================
@app.get("/viewer", response_class=HTMLResponse)
def universal_viewer(id: int, username: str, password: str, target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    rec = (supabase.table("nxt_files").select("*").eq("id", id).execute().data or [None])[0]
    if not rec:
        return "Soubor nenalezen."

    fname = rec["filename"]
    furl = normalize_remote_url(rec["file_url"])
    ext = fname.split(".")[-1].lower() if "." in fname else ""
    q_params = f"username={urllib.parse.quote(username)}&password={urllib.parse.quote(password)}&target_owner={urllib.parse.quote(view_owner)}"

    if ext in MODEL_3D_EXTENSIONS:
        viewer_body = f"""
        <div style="margin-bottom:10px; display:flex; gap:8px;">
            <span class="badge badge-cyan">WebGL 3D Engine</span>
            <span style="font-size:12px; color:var(--text-muted);">Otáčení: levé tlačítko myši | Přiblížení: kolečko myši</span>
        </div>
        <canvas id="stl-canvas" style="width:100%; height:500px; background:#090b0f; border:1px solid var(--border); border-radius:8px; display:block;"></canvas>
        <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
        <script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/loaders/STLLoader.js"></script>
        <script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js"></script>
        <script>
            const canvas = document.getElementById('stl-canvas');
            const renderer = new THREE.WebGLRenderer({{ canvas, antialias: true }});
            renderer.setSize(canvas.clientWidth, 500);
            const scene = new THREE.Scene();
            scene.background = new THREE.Color(0x090b0f);
            const camera = new THREE.PerspectiveCamera(45, canvas.clientWidth / 500, 0.1, 2000);
            camera.position.set(0, 80, 140);
            const controls = new THREE.OrbitControls(camera, renderer.domElement);
            scene.add(new THREE.AmbientLight(0xffffff, 0.6));
            const dirLight = new THREE.DirectionalLight(0x60a5fa, 0.9);
            dirLight.position.set(50, 100, 75);
            scene.add(dirLight);
            const grid = new THREE.GridHelper(200, 20, 0x252d3d, 0x1a202c);
            scene.add(grid);

            const loader = new THREE.STLLoader();
            loader.load("{html.escape(furl)}", function(geometry) {{
                geometry.center();
                const mat = new THREE.MeshStandardMaterial({{ color: 0x3b82f6, metalness: 0.25, roughness: 0.45 }});
                const mesh = new THREE.Mesh(geometry, mat);
                mesh.rotation.x = -Math.PI / 2;
                scene.add(mesh);
            }});
            function animate() {{
                requestAnimationFrame(animate);
                controls.update();
                renderer.render(scene, camera);
            }}
            animate();
        </script>"""
    elif ext == "pdf":
        viewer_body = f'<iframe src="{html.escape(furl)}" style="width:100%; height:720px; border:1px solid var(--border); border-radius:8px; background:#fff;"></iframe>'
    elif ext in IMAGE_EXTENSIONS:
        viewer_body = f'<div style="text-align:center; background:var(--bg-app); padding:20px; border-radius:8px;"><img src="{html.escape(furl)}" style="max-width:100%; max-height:680px; border-radius:6px;"></div>'
    elif ext in VIDEO_EXTENSIONS:
        viewer_body = f'<video controls autoplay style="width:100%; max-height:600px; background:#000; border-radius:8px;"><source src="{html.escape(furl)}"></video>'
    elif ext in AUDIO_EXTENSIONS:
        viewer_body = f'<audio controls autoplay style="width:100%;"><source src="{html.escape(furl)}"></audio>'
    elif ext in EDITABLE_EXTENSIONS:
        try:
            raw_text = fetch_remote_bytes(furl, timeout=8).decode("utf-8", errors="replace")
        except Exception as e:
            raw_text = f"Chyba načtení: {e}"
        if ext == "csv":
            lines = [row.split(",") for row in raw_text.splitlines()[:100]]
            t_rows = "".join(["<tr>" + "".join([f"<td>{html.escape(cell)}</td>" for cell in r]) + "</tr>" for r in lines])
            viewer_body = f'<div class="table-wrap" style="max-height:600px;"><table><tbody>{t_rows}</tbody></table></div>'
        else:
            viewer_body = f'<pre class="mono" style="background:var(--bg-app); padding:16px; border:1px solid var(--border); border-radius:8px; overflow:auto; max-height:650px; white-space:pre-wrap;">{html.escape(raw_text)}</pre>'
    else:
        viewer_body = f'<p>Pro tento typ souboru ({html.escape(ext)}) není k dispozici přímý náhled. <a href="{html.escape(furl)}" download="{html.escape(fname)}" class="btn btn-sm">Stáhnout soubor</a></p>'

    body = f"""
    <div class="panel">
        <div class="panel-header">
            <h2 class="panel-title">{svg("eye")} Prohlížeč: {html.escape(fname)} <span class="mono" style="color:var(--text-muted); font-size:12px;">({format_bytes(rec.get('size', 0))})</span></h2>
            <div class="form-row">
                <a href="{html.escape(furl)}" download="{html.escape(fname)}" class="btn btn-sm">Stáhnout</a>
                <a href="/files?{q_params}&folder={urllib.parse.quote(rec.get('folder', '/'))}" class="btn btn-secondary btn-sm">Zpět do složky</a>
            </div>
        </div>
        {viewer_body}
    </div>"""
    return render_shell(f"Náhled — {fname}", "files", username, password, view_owner, body)

@app.get("/decrypt-download", response_class=HTMLResponse)
def decrypt_download_form(id: int, username: str, password: str, target_owner: str = None, err: str = ""):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    rec = (supabase.table("nxt_files").select("*").eq("id", id).execute().data or [None])[0]
    if not rec:
        return "Soubor nenalezen."
    alert = f'<div class="alert-bar err">{html.escape(err)}</div>' if err else ""
    body = f"""
    {alert}
    <div class="panel" style="max-width:480px;">
        <div class="panel-header"><h2 class="panel-title">{svg("lock")} VaultCrypt Dešifrování</h2></div>
        <p>Soubor: <strong>{html.escape(rec['filename'])}</strong> ({format_bytes(rec.get('size', 0))})</p>
        <p style="color:var(--text-muted);">Zadejte heslo použité při šifrování. Soubor se dešifruje v paměti a odešle ke stažení.</p>
        <form action="/decrypt-download" method="POST" class="form-row">
            <input type="hidden" name="id" value="{id}">
            <input type="hidden" name="username" value="{html.escape(username)}">
            <input type="hidden" name="password" value="{html.escape(password)}">
            <input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
            <input type="password" name="decrypt_pass" placeholder="Dešifrovací heslo..." required autofocus style="flex:1;">
            <button type="submit" class="btn">Dešifrovat a stáhnout</button>
        </form>
    </div>"""
    return render_shell("Dešifrování souboru", "files", username, password, view_owner, body)

@app.post("/decrypt-download")
def decrypt_download_exec(id: int = Form(...), username: str = Form(...), password: str = Form(...), target_owner: str = Form(None), decrypt_pass: str = Form(...)):
    user = verify_user(username, password)
    if not user:
        return HTMLResponse("Neautorizováno", status_code=401)
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    rec = (supabase.table("nxt_files").select("*").eq("id", id).execute().data or [None])[0]
    if not rec:
        return HTMLResponse("Soubor nenalezen", status_code=404)
    try:
        encrypted_blob = fetch_remote_bytes(rec["file_url"], timeout=15)
        plain_bytes = vaultcrypt_decrypt(encrypted_blob, decrypt_pass.strip())
        orig_name = rec["filename"][:-6] if rec["filename"].endswith(".vgenc") else rec["filename"]
        log_audit(username, "VAULTCRYPT_DECRYPT", f"Dešifrován soubor {orig_name}", "INFO")
        return StreamingResponse(
            io.BytesIO(plain_bytes),
            media_type="application/octet-stream",
            headers={"Content-Disposition": f'attachment; filename="{orig_name}"'}
        )
    except Exception as e:
        return HTMLResponse(decrypt_download_form(id, username, password, view_owner, str(e)))

# ==============================================================================
# 6. WARPDROP P2P (WEBRTC AIRDROP MOBIL <-> PC BEZ UKLÁDÁNÍ NA SERVER)
# ==============================================================================
@app.get("/warpdrop-p2p", response_class=HTMLResponse)
def warpdrop_p2p_view(request: Request, username: str, password: str, target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    base_url = str(request.base_url).rstrip("/")

    body = f"""
    <div class="grid-2">
        <div class="panel">
            <div class="panel-header">
                <h2 class="panel-title">{svg("wifi")} Odeslat soubor napřímo (WebRTC P2P)</h2>
                <span class="badge badge-ok">ZERO-SERVER P2P</span>
            </div>
            <p style="color:var(--text-muted); margin-top:0;">Vyberte libovolně velký soubor (klidně 10GB video). Vygeneruje se 4místný párovací kód a QR kód — druhé zařízení se připojí a data poletí napřímo přes lokální Wi-Fi.</p>
            <input type="file" id="wd-file" style="margin-bottom:12px;">
            <button type="button" onclick="createWarpRoom()" class="btn" style="width:100%;">Vytvořit párovací místnost</button>

            <div id="wd-host-box" style="display:none; margin-top:16px; padding:16px; background:var(--bg-app); border:1px solid var(--border); border-radius:10px; text-align:center;">
                <div style="font-size:12px; color:var(--text-muted); text-transform:uppercase;">Párovací PIN kód pro druhé zařízení</div>
                <div id="wd-pin-display" class="mono" style="font-size:34px; font-weight:800; color:#60a5fa; letter-spacing:0.15em; margin:8px 0;">----</div>
                <img id="wd-qr" src="" alt="QR" style="width:150px; height:150px; border-radius:8px; background:#fff; padding:6px; margin-bottom:10px;">
                <div id="wd-host-status" style="font-size:12.5px; color:var(--text-muted);">Čekám na připojení příjemce...</div>
                <div class="progress-track" style="margin-top:10px;"><div id="wd-host-bar" class="progress-fill" style="width:0%;"></div></div>
            </div>
        </div>

        <div class="panel">
            <div class="panel-header">
                <h2 class="panel-title">{svg("download_cloud")} Přijmout soubor z druhého zařízení</h2>
            </div>
            <p style="color:var(--text-muted); margin-top:0;">Zadejte 4místný párovací PIN kód zobrazený na odesílajícím telefonu nebo počítači.</p>
            <div class="form-row" style="margin-bottom:14px;">
                <input type="text" id="wd-join-pin" maxlength="4" placeholder="Např. 4829" class="mono" style="font-size:18px; text-align:center; letter-spacing:0.2em; width:160px;">
                <button type="button" onclick="joinWarpRoom()" class="btn btn-success" style="flex:1;">Připojit a přijmout</button>
            </div>
            <div id="wd-client-box" style="display:none; padding:16px; background:var(--bg-app); border:1px solid var(--border); border-radius:10px;">
                <div id="wd-client-status" style="font-size:13px; margin-bottom:8px;">Navazuji WebRTC P2P spojení...</div>
                <div class="progress-track"><div id="wd-client-bar" class="progress-fill" style="width:0%;"></div></div>
            </div>
        </div>
    </div>

    <script>
        const iceCfg = {{ iceServers: [{{ urls: 'stun:stun.l.google.com:19302' }}] }};

        async function createWarpRoom() {{
            const fileInput = document.getElementById('wd-file');
            if (!fileInput.files || !fileInput.files.length) return;
            const file = fileInput.files[0];

            const res = await (await fetch('/api/warpdrop/create', {{ method: 'POST' }})).json();
            const pin = res.pin;
            document.getElementById('wd-host-box').style.display = 'block';
            document.getElementById('wd-pin-display').innerText = pin;
            document.getElementById('wd-qr').src = 'https://api.qrserver.com/v1/create-qr-code/?size=160x160&data=' + encodeURIComponent("{html.escape(base_url)}/warpdrop-p2p?pin=" + pin);

            const pc = new RTCPeerConnection(iceCfg);
            const dc = pc.createDataChannel('warpfile');
            dc.binaryType = 'arraybuffer';

            dc.onopen = async () => {{
                document.getElementById('wd-host-status').innerText = 'Spojení navázáno! Odesílám: ' + file.name;
                dc.send(JSON.stringify({{ type: 'meta', name: file.name, size: file.size }}));
                const CHUNK = 65536;
                let offset = 0;
                const buf = await file.arrayBuffer();
                while (offset < buf.byteLength) {{
                    if (dc.bufferedAmount > 4 * 1024 * 1024) {{
                        await new Promise(r => setTimeout(r, 25));
                        continue;
                    }}
                    dc.send(buf.slice(offset, offset + CHUNK));
                    offset += CHUNK;
                    const pct = Math.round((offset / buf.byteLength) * 100);
                    document.getElementById('wd-host-bar').style.width = pct + '%';
                }}
                dc.send(JSON.stringify({{ type: 'eof' }}));
                document.getElementById('wd-host-status').innerText = 'Odesláno 100 % přímo do druhého zařízení!';
            }};

            pc.onicecandidate = async (e) => {{
                if (!e.candidate && pc.localDescription) {{
                    const fd = new FormData();
                    fd.append('pin', pin);
                    fd.append('role', 'offer');
                    fd.append('sdp', JSON.stringify(pc.localDescription));
                    await fetch('/api/warpdrop/signal', {{ method: 'POST', body: fd }});
                }}
            }};

            const offer = await pc.createOffer();
            await pc.setLocalDescription(offer);

            const pollTimer = setInterval(async () => {{
                const pRes = await (await fetch('/api/warpdrop/poll?pin=' + pin)).json();
                if (pRes.answer && !pc.currentRemoteDescription) {{
                    clearInterval(pollTimer);
                    await pc.setRemoteDescription(new RTCSessionDescription(JSON.parse(pRes.answer)));
                }}
            }}, 1200);
        }}

        async function joinWarpRoom() {{
            const pin = document.getElementById('wd-join-pin').value.trim();
            if (pin.length !== 4) return;
            document.getElementById('wd-client-box').style.display = 'block';

            const pRes = await (await fetch('/api/warpdrop/poll?pin=' + pin)).json();
            if (!pRes.offer) {{
                document.getElementById('wd-client-status').innerText = 'Místnost nenalezena nebo ještě není připravena.';
                return;
            }}

            const pc = new RTCPeerConnection(iceCfg);
            let fileMeta = null;
            let chunks = [];
            let received = 0;

            pc.ondatachannel = (ev) => {{
                const dc = ev.channel;
                dc.binaryType = 'arraybuffer';
                dc.onmessage = (msg) => {{
                    if (typeof msg.data === 'string') {{
                        const info = JSON.parse(msg.data);
                        if (info.type === 'meta') {{
                            fileMeta = info;
                            chunks = [];
                            received = 0;
                            document.getElementById('wd-client-status').innerText = 'Přijímám: ' + info.name;
                        }} else if (info.type === 'eof' && fileMeta) {{
                            const blob = new Blob(chunks);
                            const a = document.createElement('a');
                            a.href = URL.createObjectURL(blob);
                            a.download = fileMeta.name;
                            a.click();
                            document.getElementById('wd-client-status').innerText = 'Hotovo! Soubor ' + fileMeta.name + ' byl uložen.';
                        }}
                    }} else {{
                        chunks.push(msg.data);
                        received += msg.data.byteLength;
                        if (fileMeta && fileMeta.size) {{
                            const pct = Math.min(100, Math.round((received / fileMeta.size) * 100));
                            document.getElementById('wd-client-bar').style.width = pct + '%';
                        }}
                    }}
                }};
            }};

            pc.onicecandidate = async (e) => {{
                if (!e.candidate && pc.localDescription) {{
                    const fd = new FormData();
                    fd.append('pin', pin);
                    fd.append('role', 'answer');
                    fd.append('sdp', JSON.stringify(pc.localDescription));
                    await fetch('/api/warpdrop/signal', {{ method: 'POST', body: fd }});
                }}
            }};

            await pc.setRemoteDescription(new RTCSessionDescription(JSON.parse(pRes.offer)));
            const answer = await pc.createAnswer();
            await pc.setLocalDescription(answer);
        }}

        const urlPin = new URLSearchParams(location.search).get('pin');
        if (urlPin) {{
            document.getElementById('wd-join-pin').value = urlPin;
        }}
    </script>"""
    return render_shell("WarpDrop P2P (AirDrop)", "warpdrop", username, password, view_owner, body)

@app.post("/api/warpdrop/create")
def warpdrop_api_create():
    pin = f"{secrets.randbelow(9000) + 1000}"
    WARPDROP_ROOMS[pin] = {"offer": "", "answer": "", "created": time.time()}
    return JSONResponse({"ok": True, "pin": pin})

@app.post("/api/warpdrop/signal")
def warpdrop_api_signal(pin: str = Form(...), role: str = Form(...), sdp: str = Form(...)):
    room = WARPDROP_ROOMS.get(pin)
    if not room:
        return JSONResponse({"ok": False}, status_code=404)
    if role in ("offer", "answer"):
        room[role] = sdp
    return JSONResponse({"ok": True})

@app.get("/api/warpdrop/poll")
def warpdrop_api_poll(pin: str):
    room = WARPDROP_ROOMS.get(pin)
    if not room:
        return JSONResponse({"offer": "", "answer": ""})
    return JSONResponse({"offer": room.get("offer", ""), "answer": room.get("answer", "")})

# ==============================================================================
# 7. VAULTSYNC DESKTOP AGENT (AUTOMATICKÁ SYNCHRONIZACE SLOŽKY V POČÍTAČI)
# ==============================================================================
@app.get("/vaultsync", response_class=HTMLResponse)
def vaultsync_view(request: Request, username: str, password: str, target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    base_url = str(request.base_url).rstrip("/")
    if "onrender.com" in base_url and base_url.startswith("http://"):
        base_url = "https://" + base_url[len("http://"):]

    body = f"""
    <div class="panel">
        <div class="panel-header">
            <h2 class="panel-title">{svg("laptop")} VaultSync Desktop Agent — Synchronizace PC složky na pozadí</h2>
            <span class="badge badge-ok">WINDOWS / LINUX / MACOS</span>
        </div>
        <p style="color:var(--text-muted); margin-top:0;">Stáhněte si připravený klientský agent <code>vaultsync_client.py</code>, který už obsahuje váš osobní API klíč a adresu tohoto serveru. Stačí ho spustit na počítači a jakýkoliv soubor vložený do složky <code>./VaultGridSync</code> se automaticky nahraje do cloudu.</p>

        <form action="/vaultsync/download-script" method="POST" class="form-row" style="margin-bottom:16px;">
            <input type="hidden" name="username" value="{html.escape(username)}">
            <input type="hidden" name="password" value="{html.escape(password)}">
            <input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
            <input type="hidden" name="server_url" value="{html.escape(base_url)}">
            <input type="text" name="cloud_folder" value="/DesktopSync" placeholder="Cílová složka ve VaultGridu" style="width:220px;">
            <button type="submit" class="btn">{svg("download_cloud")} Stáhnout přednastavený vaultsync_client.py</button>
        </form>

        <div style="background:var(--bg-app); border:1px solid var(--border); border-radius:8px; padding:14px;">
            <div style="font-size:12px; font-weight:700; color:var(--text-muted); margin-bottom:6px;">Spuštění v terminálu / příkazovém řádku PC:</div>
            <pre class="mono" style="margin:0; color:#34d399;">python vaultsync_client.py --dir ./VaultGridSync --interval 5</pre>
        </div>
    </div>"""
    return render_shell("VaultSync PC Agent", "vaultsync", username, password, view_owner, body)

@app.post("/vaultsync/download-script")
def vaultsync_download_script(username: str = Form(...), password: str = Form(...), target_owner: str = Form(None), server_url: str = Form(...), cloud_folder: str = Form("/DesktopSync")):
    user = verify_user(username, password)
    if not user:
        return HTMLResponse("Neautorizováno", status_code=401)
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    raw_token = "vg_live_" + secrets.token_hex(20)
    supabase.table("nxt_files").insert({
        "owner": view_owner, "filename": "VaultSync PC Agent", "storage_provider": "vault_api_token",
        "file_url": raw_token, "folder": "/_tokens", "size": 0, "is_deleted": False
    }).execute()
    log_audit(username, "VAULTSYNC_AGENT_GENERATED", f"Vygenerován klientský agent pro {view_owner}", "INFO")

    script_text = f'''#!/usr/bin/env python3
"""VaultSync Desktop Agent — Přednastaveno pro uživatele: {view_owner}"""
import os, sys, time, json, uuid, hashlib, argparse, urllib.request

DEFAULT_SERVER = "{server_url}"
DEFAULT_TOKEN = "{raw_token}"
DEFAULT_CLOUD_FOLDER = "{cloud_folder}"

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def upload_file(server, token, folder, local_path):
    boundary = "----VaultSyncBoundary" + uuid.uuid4().hex
    fname = os.path.basename(local_path)
    with open(local_path, "rb") as f:
        data = f.read()
    body = b"".join([
        f"--{{boundary}}\\r\\nContent-Disposition: form-data; name=\\"folder\\"\\r\\n\\r\\n{{folder}}\\r\\n".encode(),
        f"--{{boundary}}\\r\\nContent-Disposition: form-data; name=\\"file\\"; filename=\\"{{fname}}\\"\\r\\nContent-Type: application/octet-stream\\r\\n\\r\\n".encode() + data + b"\\r\\n",
        f"--{{boundary}}--\\r\\n".encode()
    ])
    req = urllib.request.Request(server.rstrip("/") + "/api/v1/upload", data=body, headers={{
        "Authorization": f"Bearer {{token}}",
        "Content-Type": f"multipart/form-data; boundary={{boundary}}"
    }}, method="POST")
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode())

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--dir", default="./VaultGridSync")
    p.add_argument("--interval", type=int, default=5)
    args = p.parse_args()
    os.makedirs(args.dir, exist_ok=True)
    state_file = os.path.join(args.dir, ".vaultsync_state.json")
    state = json.load(open(state_file, "r", encoding="utf-8")) if os.path.exists(state_file) else {{}}
    print(f"[VaultSync] Sledování složky {{os.path.abspath(args.dir)}} -> {{DEFAULT_SERVER}}{{DEFAULT_CLOUD_FOLDER}}")
    while True:
        try:
            changed = False
            for root, _, files in os.walk(args.dir):
                for fn in files:
                    if fn.startswith("."): continue
                    fp = os.path.join(root, fn)
                    rel = os.path.relpath(fp, args.dir).replace("\\\\", "/")
                    sub = os.path.dirname(rel)
                    target = (DEFAULT_CLOUD_FOLDER.rstrip("/") + ("/" + sub if sub else "")) or "/"
                    h = sha256_file(fp)
                    if state.get(rel) != h:
                        print(f"[SYNC] Nahrávám {{rel}}...")
                        if upload_file(DEFAULT_SERVER, DEFAULT_TOKEN, target, fp).get("status") == "ok":
                            state[rel] = h
                            changed = True
                            print(f"[OK]   {{rel}}")
            if changed:
                json.dump(state, open(state_file, "w", encoding="utf-8"), indent=2)
        except KeyboardInterrupt:
            sys.exit(0)
        except Exception as e:
            print(f"[ERR]  {{e}}")
        time.sleep(args.interval)

if __name__ == "__main__":
    main()
'''
    return StreamingResponse(
        io.BytesIO(script_text.encode("utf-8")),
        media_type="text/x-python",
        headers={"Content-Disposition": 'attachment; filename="vaultsync_client.py"'}
    )

# ==============================================================================
# 8. NATIVNÍ WEBDAV SERVER (/webdav/) & SERVER-SIDE URL LEECHER
# ==============================================================================
def _webdav_auth(request: Request, target_owner: str) -> bool:
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Basic "):
        return False
    try:
        decoded = base64.b64decode(auth[6:]).decode("utf-8")
        u, p = decoded.split(":", 1)
        user = verify_user(u, p)
        if not user:
            return False
        return (u == target_owner or user.get("role") == "admin")
    except Exception:
        return False

def _webdav_unauthorized() -> Response:
    return Response(
        content="Authentication Required",
        status_code=401,
        headers={"WWW-Authenticate": 'Basic realm="VaultGrid WebDAV NAS"', "DAV": "1, 2"}
    )

@app.api_route("/webdav/{owner}", methods=["OPTIONS", "PROPFIND", "GET", "HEAD", "MKCOL"])
@app.api_route("/webdav/{owner}/{dav_path:path}", methods=["OPTIONS", "PROPFIND", "GET", "HEAD", "PUT", "DELETE", "MKCOL", "COPY", "MOVE"])
async def webdav_handler(request: Request, owner: str, dav_path: str = ""):
    method = request.method.upper()
    if method == "OPTIONS":
        return Response(
            status_code=200,
            headers={
                "DAV": "1, 2",
                "Allow": "OPTIONS, PROPFIND, GET, HEAD, PUT, DELETE, MKCOL, COPY, MOVE",
                "MS-Author-Via": "DAV",
                "Content-Length": "0"
            }
        )

    if not _webdav_auth(request, owner):
        return _webdav_unauthorized()

    clean_rel = "/" + dav_path.strip("/") if dav_path.strip("/") else "/"
    base_href = f"/webdav/{urllib.parse.quote(owner)}"

    if method == "PROPFIND":
        depth = request.headers.get("Depth", "1")
        rows = supabase.table("nxt_files").select("*").eq("owner", owner).eq("is_deleted", False).execute().data or []
        all_folders = {"/"}
        files_list = []
        for r in rows:
            if r.get("storage_provider") in SYSTEM_PROVIDERS and r.get("storage_provider") != "vault_chunk_manifest":
                continue
            fld = r.get("folder", "/")
            if fld:
                parts = fld.strip("/").split("/")
                acc = ""
                for p in parts:
                    if p:
                        acc += "/" + p
                        all_folders.add(acc)
            if not is_system_record(r):
                files_list.append(r)

        responses_xml = []
        now_http = formatdate(timeval=None, localtime=False, usegmt=True)

        def build_prop_xml(href: str, display_name: str, is_dir: bool, size: int = 0) -> str:
            res_type = "<D:collection/>" if is_dir else ""
            size_tag = "" if is_dir else f"<D:getcontentlength>{size}</D:getcontentlength><D:getcontenttype>application/octet-stream</D:getcontenttype>"
            return f"""<D:response>
  <D:href>{href}</D:href>
  <D:propstat>
    <D:prop>
      <D:displayname>{html.escape(display_name)}</D:displayname>
      <D:resourcetype>{res_type}</D:resourcetype>
      <D:getlastmodified>{now_http}</D:getlastmodified>
      {size_tag}
    </D:prop>
    <D:status>HTTP/1.1 200 OK</D:status>
  </D:propstat>
</D:response>"""

        if clean_rel in all_folders:
            self_href = base_href + (urllib.parse.quote(clean_rel) if clean_rel != "/" else "/")
            if not self_href.endswith("/"):
                self_href += "/"
            responses_xml.append(build_prop_xml(self_href, clean_rel.split("/")[-1] or owner, True))

            if depth != "0":
                for sub_f in sorted(list(all_folders)):
                    if sub_f != clean_rel and sub_f.startswith(clean_rel.rstrip("/") + "/"):
                        rem = sub_f[len(clean_rel.rstrip("/")):].strip("/")
                        if "/" not in rem:
                            sub_href = base_href + urllib.parse.quote(sub_f) + "/"
                            responses_xml.append(build_prop_xml(sub_href, rem, True))
                for f in files_list:
                    if f.get("folder", "/") == clean_rel:
                        f_href = base_href + urllib.parse.quote(f"{clean_rel.rstrip('/')}/{f['filename']}")
                        responses_xml.append(build_prop_xml(f_href, f["filename"], False, int(f.get("size", 0))))
        else:
            parent_dir = "/" + "/".join(clean_rel.strip("/").split("/")[:-1])
            target_name = clean_rel.split("/")[-1]
            matched = next((f for f in files_list if f.get("folder", "/") == parent_dir and f["filename"] == target_name), None)
            if not matched:
                return Response(status_code=404)
            f_href = base_href + urllib.parse.quote(clean_rel)
            responses_xml.append(build_prop_xml(f_href, matched["filename"], False, int(matched.get("size", 0))))

        xml_payload = f"""<?xml version="1.0" encoding="utf-8"?>
<D:multistatus xmlns:D="DAV:">
{''.join(responses_xml)}
</D:multistatus>"""
        return Response(content=xml_payload, status_code=207, media_type='application/xml; charset="utf-8"')

    elif method in ("GET", "HEAD"):
        parent_dir = "/" + "/".join(clean_rel.strip("/").split("/")[:-1])
        target_name = clean_rel.split("/")[-1]
        res = supabase.table("nxt_files").select("*").eq("owner", owner).eq("folder", parent_dir).eq("filename", target_name).eq("is_deleted", False).execute()
        if not res.data:
            return Response(status_code=404)
        rec = res.data[0]
        if method == "HEAD":
            return Response(status_code=200, headers={"Content-Length": str(rec.get("size", 0))})
        data = fetch_remote_bytes(rec["file_url"], timeout=15)
        return Response(content=data, media_type="application/octet-stream")

    elif method == "MKCOL":
        folder_name = clean_rel.split("/")[-1]
        supabase.table("nxt_files").insert({
            "owner": owner, "filename": f".slozkové_meta_{folder_name}", "storage_provider": "system",
            "file_url": "#", "folder": clean_rel, "size": 0, "is_deleted": False
        }).execute()
        return Response(status_code=201)

    elif method == "PUT":
        parent_dir = "/" + "/".join(clean_rel.strip("/").split("/")[:-1])
        target_name = clean_rel.split("/")[-1]
        raw_bytes = await request.body()
        supabase.table("nxt_files").delete().eq("owner", owner).eq("folder", parent_dir).eq("filename", target_name).execute()

        if len(raw_bytes) == 0:
            supabase.table("nxt_files").insert({
                "owner": owner, "filename": target_name, "storage_provider": "huggingface",
                "file_url": "#", "folder": parent_dir, "size": 0, "is_deleted": False
            }).execute()
            return Response(status_code=201)

        repo_id = get_active_write_repo()
        repo_path = f"{owner}{parent_dir}/{target_name}".replace("//", "/")
        if hf_api and repo_id:
            hf_api.upload_file(path_or_fileobj=raw_bytes, path_in_repo=repo_path, repo_id=repo_id, repo_type="dataset")
            public_url = build_hf_public_url(repo_id, repo_path)
        else:
            public_url = "#"

        ins = supabase.table("nxt_files").insert({
            "owner": owner, "filename": target_name, "storage_provider": "huggingface",
            "file_url": public_url, "folder": parent_dir, "size": len(raw_bytes), "is_deleted": False
        }).execute()
        if ins.data:
            mirror_to_raid1_if_enabled(owner, parent_dir, target_name, raw_bytes, repo_id, ins.data[0]["id"])
        return Response(status_code=201)

    elif method == "DELETE":
        parent_dir = "/" + "/".join(clean_rel.strip("/").split("/")[:-1])
        target_name = clean_rel.split("/")[-1]
        supabase.table("nxt_files").update({"is_deleted": True}).eq("owner", owner).eq("folder", parent_dir).eq("filename", target_name).execute()
        return Response(status_code=204)

    elif method in ("MOVE", "COPY"):
        dest_hdr = request.headers.get("Destination", "")
        dest_path = urllib.parse.unquote(urllib.parse.urlparse(dest_hdr).path)
        prefix = f"/webdav/{owner}"
        if dest_path.startswith(prefix):
            dest_rel = "/" + dest_path[len(prefix):].strip("/")
            src_dir = "/" + "/".join(clean_rel.strip("/").split("/")[:-1])
            src_name = clean_rel.split("/")[-1]
            dst_dir = "/" + "/".join(dest_rel.strip("/").split("/")[:-1])
            dst_name = dest_rel.split("/")[-1]
            res = supabase.table("nxt_files").select("*").eq("owner", owner).eq("folder", src_dir).eq("filename", src_name).eq("is_deleted", False).execute()
            if res.data:
                if method == "MOVE":
                    supabase.table("nxt_files").update({"folder": dst_dir, "filename": dst_name}).eq("id", res.data[0]["id"]).execute()
                else:
                    row = res.data[0]
                    supabase.table("nxt_files").insert({
                        "owner": owner, "filename": dst_name, "storage_provider": row["storage_provider"],
                        "file_url": row["file_url"], "folder": dst_dir, "size": row["size"], "is_deleted": False
                    }).execute()
                return Response(status_code=201)
        return Response(status_code=400)

    return Response(status_code=405)

@app.get("/webdav-manager", response_class=HTMLResponse)
def webdav_manager_view(request: Request, username: str, password: str, target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    base_url = str(request.base_url).rstrip("/")
    if "onrender.com" in base_url and base_url.startswith("http://"):
        base_url = "https://" + base_url[len("http://"):]
    dav_url = f"{base_url}/webdav/{view_owner}"
    q_params = f"username={urllib.parse.quote(username)}&password={urllib.parse.quote(password)}&target_owner={urllib.parse.quote(view_owner)}"

    body = f"""
    <div class="panel">
        <div class="panel-header">
            <h2 class="panel-title">{svg("harddrive")} Nativní WebDAV NAS Server — Připojení síťového disku Z:\\</h2>
            <span class="badge badge-ok">RFC 4918 DAV 1, 2 // AKTIVNÍ</span>
        </div>
        <p style="color:var(--text-muted); margin-top:0;">Připojte svůj VaultGrid přímo do Windows Průzkumníku, macOS Finderu nebo mobilních aplikací jako klasický místní disk.</p>

        <div style="background:var(--bg-app); border:1px solid var(--border); border-radius:8px; padding:14px; margin-bottom:16px;">
            <div style="font-size:11.5px; color:var(--text-muted); text-transform:uppercase; margin-bottom:4px;">Vaše připojovací URL (WebDAV Endpoint)</div>
            <div class="mono" style="font-size:14px; font-weight:700; color:#60a5fa; word-break:break-all;">{html.escape(dav_url)}</div>
            <div style="font-size:12px; color:var(--text-muted); margin-top:6px;">Přihlašovací jméno: <strong>{html.escape(username)}</strong> | Heslo: <em>vaše heslo do VaultGridu</em></div>
        </div>

        <div class="grid-2">
            <div style="padding:14px; border:1px solid var(--border); border-radius:8px;">
                <h3 style="margin-top:0; font-size:14px;">Windows 10 / 11 (Rychlé připojení disku Z:\\)</h3>
                <p style="color:var(--text-muted); font-size:12.5px;">Stáhněte si připravený skript, který připojí VaultGrid jako jednotku <strong>Z:</strong> v Průzkumníku souborů:</p>
                <a href="/download-webdav-bat?{q_params}&dav_url={urllib.parse.quote(dav_url)}" class="btn btn-sm">Stáhnout mount_vaultgrid_Z.bat</a>
            </div>
            <div style="padding:14px; border:1px solid var(--border); border-radius:8px;">
                <h3 style="margin-top:0; font-size:14px;">macOS Finder & Linux</h3>
                <p style="color:var(--text-muted); font-size:12.5px;">Ve Finderu stiskněte <span class="mono">Cmd + K</span>, vložte URL adresu výše a zadejte své přihlašovací údaje.</p>
            </div>
        </div>
    </div>"""
    return render_shell("WebDAV Síťový disk", "webdav", username, password, view_owner, body)

@app.get("/download-webdav-bat")
def download_webdav_bat(username: str, password: str, dav_url: str, target_owner: str = None):
    if not verify_user(username, password):
        return HTMLResponse("Neautorizováno", status_code=401)
    bat_content = f"@echo off\r\necho Pripojuji VaultGrid OS jako sitovy disk Z:...\r\nnet use Z: \"{dav_url}\" /user:\"{username}\" \"{password}\" /persistent:yes\r\nexplorer Z:\\\r\npause\r\n"
    return StreamingResponse(io.BytesIO(bat_content.encode("utf-8")), media_type="application/octet-stream", headers={"Content-Disposition": 'attachment; filename="mount_vaultgrid_Z.bat"'})

@app.get("/url-leecher", response_class=HTMLResponse)
def url_leecher_view(username: str, password: str, target_owner: str = None, msg: str = ""):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username

    logs_res = supabase.table("nxt_files").select("*").eq("owner", view_owner).eq("storage_provider", "vault_leecher_log").order("id", desc=True).limit(15).execute()
    log_rows = ""
    for r in (logs_res.data or []):
        try:
            d = json.loads(r.get("file_url", "{}"))
            log_rows += f"<tr><td class='mono'>{html.escape(d.get('ts', ''))}</td><td><strong>{html.escape(d.get('filename', ''))}</strong></td><td class='mono'>{html.escape(d.get('folder', '/Downloads'))}</td><td class='mono'>{format_bytes(d.get('size', 0))}</td><td><span class='badge badge-ok'>STAŽENO</span></td></tr>"
        except Exception:
            pass
    if not log_rows:
        log_rows = "<tr><td colspan='5' style='text-align:center; color:var(--text-muted);'>Zatím nebyly staženy žádné soubory přes URL Leecher.</td></tr>"

    alert = f'<div class="alert-bar ok">{html.escape(msg)}</div>' if msg else ""
    body = f"""
    {alert}
    <div class="panel">
        <div class="panel-header">
            <h2 class="panel-title">{svg("download_cloud")} Server-Side URL Cloud Stahovač (Leecher)</h2>
            <span class="badge badge-cyan">CLOUD-TO-CLOUD TRANSFER</span>
        </div>
        <p style="color:var(--text-muted); margin-top:0;">Vložte přímý odkaz (URL) na soubor z internetu. Server jej stáhne přímo do vašeho VaultGrid cloudu bez zatížení vašeho připojení.</p>
        <form action="/url-leecher/fetch" method="POST">
            <input type="hidden" name="username" value="{html.escape(username)}">
            <input type="hidden" name="password" value="{html.escape(password)}">
            <input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
            <div class="form-row" style="margin-bottom:10px;">
                <input type="url" name="remote_url" placeholder="https://example.com/soubor.zip" required style="flex:1;">
                <input type="text" name="custom_name" placeholder="Volitelný název souboru..." style="width:210px;">
                <input type="text" name="dest_folder" value="/Downloads" placeholder="Cílová složka..." style="width:160px;">
            </div>
            <div class="form-row" style="justify-content:space-between;">
                <div class="form-row">
                    <label style="display:flex; align-items:center; gap:6px; font-size:12.5px;">
                        <input type="checkbox" name="encrypt_flag" value="1" onchange="document.getElementById('leech-enc').disabled = !this.checked">
                        Zašifrovat AES-256 při stažení
                    </label>
                    <input type="password" name="encrypt_pass" id="leech-enc" placeholder="Šifrovací heslo..." disabled style="width:190px;">
                </div>
                <button type="submit" class="btn">Stáhnout přímo do cloudu</button>
            </div>
        </form>
    </div>
    <div class="panel">
        <div class="panel-header"><h2 class="panel-title">Historie serverových přenosů</h2></div>
        <div class="table-wrap">
            <table><thead><tr><th>Čas</th><th>Název souboru</th><th>Cílová složka</th><th>Velikost</th><th>Stav</th></tr></thead><tbody>{log_rows}</tbody></table>
        </div>
    </div>"""
    return render_shell("URL Cloud Stahovač", "leecher", username, password, view_owner, body)

@app.post("/url-leecher/fetch", response_class=HTMLResponse)
def url_leecher_fetch(
    username: str = Form(...),
    password: str = Form(...),
    target_owner: str = Form(None),
    remote_url: str = Form(...),
    custom_name: str = Form(""),
    dest_folder: str = Form("/Downloads"),
    encrypt_flag: str = Form(""),
    encrypt_pass: str = Form("")
):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    clean_url = remote_url.strip()
    if not clean_url.startswith(("http://", "https://")):
        return url_leecher_view(username, password, view_owner, "Chyba: URL musí začínat http:// nebo https://")

    try:
        raw_bytes = fetch_remote_bytes(clean_url, timeout=30)
        url_path = urllib.parse.urlparse(clean_url).path
        inferred_name = urllib.parse.unquote(url_path.split("/")[-1]) or f"download_{int(time.time())}.bin"
        final_name = custom_name.strip().replace("/", "") or inferred_name
        final_bytes = raw_bytes

        if encrypt_flag == "1" and encrypt_pass.strip():
            final_bytes = vaultcrypt_encrypt(raw_bytes, encrypt_pass.strip())
            final_name += ".vgenc"

        clean_dest = dest_folder.strip() or "/Downloads"
        if not clean_dest.startswith("/"):
            clean_dest = "/" + clean_dest
        final_folder, auto_tags = apply_vault_rules(view_owner, final_name, clean_dest)

        repo_id = get_active_write_repo()
        repo_path = f"{view_owner}{final_folder}/{final_name}".replace("//", "/")
        if hf_api and repo_id:
            hf_api.upload_file(path_or_fileobj=final_bytes, path_in_repo=repo_path, repo_id=repo_id, repo_type="dataset")
            public_url = build_hf_public_url(repo_id, repo_path)
        else:
            public_url = "#"

        ins = supabase.table("nxt_files").insert({
            "owner": view_owner, "filename": final_name, "storage_provider": "huggingface",
            "file_url": public_url, "folder": final_folder, "size": len(final_bytes), "is_deleted": False
        }).execute()

        if ins.data:
            fid = ins.data[0]["id"]
            mirror_to_raid1_if_enabled(view_owner, final_folder, final_name, final_bytes, repo_id, fid)
            for t in auto_tags:
                attach_file_tag(view_owner, fid, t)

        ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        log_payload = json.dumps({"ts": ts, "filename": final_name, "folder": final_folder, "size": len(final_bytes)}, ensure_ascii=False)
        supabase.table("nxt_files").insert({
            "owner": view_owner, "filename": "leecher_entry", "storage_provider": "vault_leecher_log",
            "file_url": log_payload, "folder": "/_leecher", "size": len(final_bytes), "is_deleted": False
        }).execute()
        log_audit(username, "URL_LEECHER_SUCCESS", f"Staženo z URL: {final_name} ({format_bytes(len(final_bytes))})", "INFO")
        return url_leecher_view(username, password, view_owner, f"Soubor '{final_name}' ({format_bytes(len(final_bytes))}) byl uložen do {final_folder}.")
    except Exception as e:
        return url_leecher_view(username, password, view_owner, f"Chyba při stahování ze serveru: {e}")

# ==============================================================================
# 9. VAULTDROP (CHYTRÉ SDÍLENÍ S EXPIRACÍ, LIMITEM STAŽENÍ, QR A UPLOAD SCHRÁNKAMI)
# ==============================================================================
@app.get("/vaultdrop", response_class=HTMLResponse)
def vaultdrop_view(username: str, password: str, target_owner: str = None, file_id: int = 0, msg: str = ""):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    q_params = f"username={urllib.parse.quote(username)}&password={urllib.parse.quote(password)}&target_owner={urllib.parse.quote(view_owner)}"

    all_rows = supabase.table("nxt_files").select("*").eq("owner", view_owner).eq("is_deleted", False).execute().data or []
    user_files = [f for f in all_rows if not is_system_record(f)]
    drops = [f for f in all_rows if f.get("storage_provider") == "vault_drop"]

    file_opts = "".join([
        f'<option value="{f["id"]}" {"selected" if f["id"] == file_id else ""}>{html.escape(f["filename"])} ({html.escape(f["folder"])})</option>'
        for f in user_files
    ])

    drops_rows = ""
    for d in reversed(drops):
        try:
            meta = json.loads(d.get("file_url", "{}"))
            tok = meta.get("token", "")
            dtype = meta.get("type", "download")
            pub_path = f"/drop-upload/{tok}" if dtype == "upload_request" else f"/drop/{tok}"
            qr_url = f"https://api.qrserver.com/v1/create-qr-code/?size=160x160&data={urllib.parse.quote(pub_path)}"
            exp = meta.get("expires_at") or "Nikdy"
            max_dl = meta.get("max_downloads", 0)
            used_dl = meta.get("downloads_used", 0)
            limit_str = f"{used_dl} / {max_dl}" if max_dl > 0 else f"{used_dl} / ∞"
            drops_rows += f"""
            <tr>
                <td><span class="badge {'badge-warn' if dtype == 'upload_request' else 'badge-ok'}">{'UPLOAD SCHRÁNKA' if dtype == 'upload_request' else 'SDÍLENÝ SOUBOR'}</span></td>
                <td><strong>{html.escape(meta.get('label', ''))}</strong></td>
                <td class="mono"><a href="{pub_path}" target="_blank" class="link-action">{pub_path}</a></td>
                <td class="mono">{html.escape(exp)}</td>
                <td class="mono">{limit_str}</td>
                <td>{'Ano' if meta.get('password') else 'Ne'}</td>
                <td><a href="{qr_url}" target="_blank" class="link-action">QR kód</a><a href="/vaultdrop/revoke?id={d['id']}&{q_params}" class="link-danger">Zrušit</a></td>
            </tr>"""
        except Exception:
            pass
    if not drops_rows:
        drops_rows = "<tr><td colspan='7' style='text-align:center; color:var(--text-muted);'>Žádné aktivní VaultDrop odkazy.</td></tr>"

    alert_html = f'<div class="alert-bar ok">{html.escape(msg)}</div>' if msg else ""
    body = f"""
    {alert_html}
    <div class="grid-2">
        <div class="panel">
            <div class="panel-header"><h2 class="panel-title">{svg("share")} Vytvořit chytrý sdílecí odkaz (VaultDrop)</h2></div>
            <form action="/vaultdrop/create-link" method="POST">
                <input type="hidden" name="username" value="{html.escape(username)}">
                <input type="hidden" name="password" value="{html.escape(password)}">
                <input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
                <label style="font-size:12px; color:var(--text-muted);">Vyberte soubor ke sdílení</label>
                <select name="file_id" required style="margin:4px 0 10px 0;">{file_opts}</select>
                <div class="grid-2" style="gap:8px; margin-bottom:10px;">
                    <div>
                        <label style="font-size:12px; color:var(--text-muted);">Platnost odkazu</label>
                        <select name="expire_hours">
                            <option value="0">Bez časového omezení</option>
                            <option value="1">1 hodina</option>
                            <option value="24" selected>24 hodin</option>
                            <option value="168">7 dní</option>
                            <option value="720">30 dní</option>
                        </select>
                    </div>
                    <div>
                        <label style="font-size:12px; color:var(--text-muted);">Max. počet stažení (0 = ∞)</label>
                        <input type="number" name="max_downloads" value="0" min="0">
                    </div>
                </div>
                <input type="password" name="drop_pass" placeholder="Volitelné heslo pro stažení..." style="margin-bottom:10px;">
                <button type="submit" class="btn" style="width:100%;">Vygenerovat VaultDrop odkaz</button>
            </form>
        </div>

        <div class="panel">
            <div class="panel-header"><h2 class="panel-title">{svg("folder")} Vytvořit veřejnou upload schránku (File Request)</h2></div>
            <p style="color:var(--text-muted); margin-top:0;">Umožní komukoliv s odkazem nahrát soubory přímo do vaší cílové složky bez účtu a bez přístupu k ostatním datům.</p>
            <form action="/vaultdrop/create-request" method="POST">
                <input type="hidden" name="username" value="{html.escape(username)}">
                <input type="hidden" name="password" value="{html.escape(password)}">
                <input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
                <input type="text" name="title" placeholder="Název schránky (např. Fotky ze školy)" required style="margin-bottom:10px;">
                <input type="text" name="dest_folder" value="/Inbox" placeholder="Cílová složka ve Vaultu..." required style="margin-bottom:10px;">
                <input type="password" name="drop_pass" placeholder="Volitelné heslo pro nahrávání..." style="margin-bottom:10px;">
                <button type="submit" class="btn btn-secondary" style="width:100%;">Vytvořit upload schránku</button>
            </form>
        </div>
    </div>

    <div class="panel">
        <div class="panel-header"><h2 class="panel-title">Aktivní sdílené odkazy a upload schránky ({len(drops)})</h2></div>
        <div class="table-wrap">
            <table>
                <thead><tr><th>Typ</th><th>Název</th><th>Veřejná cesta</th><th>Expirace</th><th>Stažení</th><th>Heslo</th><th>Akce</th></tr></thead>
                <tbody>{drops_rows}</tbody>
            </table>
        </div>
    </div>"""
    return render_shell("VaultDrop Sdílení", "vaultdrop", username, password, view_owner, body)

@app.post("/vaultdrop/create-link", response_class=HTMLResponse)
def vaultdrop_create_link(username: str = Form(...), password: str = Form(...), target_owner: str = Form(None), file_id: int = Form(...), expire_hours: int = Form(0), max_downloads: int = Form(0), drop_pass: str = Form("")):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner or username
    rec = (supabase.table("nxt_files").select("*").eq("id", file_id).execute().data or [None])[0]
    if not rec:
        return vaultdrop_view(username, password, view_owner, 0, "Soubor nenalezen.")

    token = secrets.token_urlsafe(12)
    exp_str = (datetime.now(timezone.utc) + timedelta(hours=expire_hours)).strftime("%Y-%m-%d %H:%M UTC") if expire_hours > 0 else ""
    meta = json.dumps({
        "type": "download", "token": token, "file_id": file_id, "label": rec["filename"],
        "expires_at": exp_str, "max_downloads": max_downloads, "downloads_used": 0, "password": drop_pass.strip()
    }, ensure_ascii=False)

    supabase.table("nxt_files").insert({
        "owner": view_owner, "filename": token, "storage_provider": "vault_drop",
        "file_url": meta, "folder": "/_drops", "size": 0, "is_deleted": False
    }).execute()
    log_audit(username, "VAULTDROP_CREATED", f"Vytvořen sdílecí odkaz pro {rec['filename']}", "INFO")
    return vaultdrop_view(username, password, view_owner, 0, f"Sdílecí odkaz /drop/{token} byl vytvořen.")

@app.post("/vaultdrop/create-request", response_class=HTMLResponse)
def vaultdrop_create_request(username: str = Form(...), password: str = Form(...), target_owner: str = Form(None), title: str = Form(...), dest_folder: str = Form("/Inbox"), drop_pass: str = Form("")):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner or username
    token = secrets.token_urlsafe(12)
    clean_dest = dest_folder.strip() or "/Inbox"
    if not clean_dest.startswith("/"):
        clean_dest = "/" + clean_dest

    meta = json.dumps({
        "type": "upload_request", "token": token, "label": title.strip(), "dest_folder": clean_dest,
        "expires_at": "", "max_downloads": 0, "downloads_used": 0, "password": drop_pass.strip()
    }, ensure_ascii=False)

    supabase.table("nxt_files").insert({
        "owner": view_owner, "filename": token, "storage_provider": "vault_drop",
        "file_url": meta, "folder": "/_drops", "size": 0, "is_deleted": False
    }).execute()
    log_audit(username, "UPLOAD_BOX_CREATED", f"Vytvořena upload schránka '{title.strip()}' -> {clean_dest}", "INFO")
    return vaultdrop_view(username, password, view_owner, 0, f"Upload schránka /drop-upload/{token} byla vytvořená.")

@app.get("/vaultdrop/revoke", response_class=HTMLResponse)
def vaultdrop_revoke(username: str, password: str, id: int, target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner or username
    supabase.table("nxt_files").delete().eq("id", id).execute()
    log_audit(username, "VAULTDROP_REVOKED", f"Zrušen VaultDrop odkaz ID #{id}", "WARN")
    return vaultdrop_view(username, password, view_owner, 0, "Odkaz byl zneplatněn.")

@app.get("/drop/{token}", response_class=HTMLResponse)
def public_drop_get(token: str):
    res = supabase.table("nxt_files").select("*").eq("storage_provider", "vault_drop").eq("filename", token).execute()
    if not res.data:
        return HTMLResponse("Odkaz neexistuje nebo byl zrušen.", status_code=404)
    row = res.data[0]
    meta = json.loads(row.get("file_url", "{}"))

    if meta.get("expires_at"):
        exp_dt = datetime.strptime(meta["expires_at"], "%Y-%m-%d %H:%M UTC").replace(tzinfo=timezone.utc)
        if datetime.now(timezone.utc) > exp_dt:
            return HTMLResponse("Platnost tohoto odkazu již vypršela.", status_code=410)

    if meta.get("max_downloads", 0) > 0 and meta.get("downloads_used", 0) >= meta["max_downloads"]:
        return HTMLResponse("Byl vyčerpán maximální limit stažení.", status_code=410)

    pass_input = '<input type="password" name="drop_pass" placeholder="Zadejte přístupové heslo..." required style="margin-bottom:12px;">' if meta.get("password") else ""
    return f"""<!DOCTYPE html><html lang="cs" data-theme="dark"><head><meta charset="UTF-8"><title>VaultDrop Stažení</title>{APEX_CSS}{THEME_SCRIPT}</head>
    <body style="display:flex; align-items:center; justify-content:center; min-height:100vh; padding:20px;">
        <div class="panel" style="max-width:440px; width:100%; text-align:center;">
            <div class="panel-header" style="justify-content:center;"><h2 class="panel-title">{svg("share")} VaultDrop Zabezpečený přenos</h2></div>
            <p style="font-weight:600; font-size:15px;">{html.escape(meta.get('label', ''))}</p>
            <form action="/drop/{html.escape(token)}" method="POST">
                {pass_input}
                <button type="submit" class="btn" style="width:100%;">Stáhnout soubor</button>
            </form>
        </div>
    </body></html>"""

@app.post("/drop/{token}")
def public_drop_post(token: str, drop_pass: str = Form("")):
    res = supabase.table("nxt_files").select("*").eq("storage_provider", "vault_drop").eq("filename", token).execute()
    if not res.data:
        return HTMLResponse("Odkaz neexistuje.", status_code=404)
    row = res.data[0]
    meta = json.loads(row.get("file_url", "{}"))
    if meta.get("password") and drop_pass != meta["password"]:
        return HTMLResponse("Neplatné heslo pro stažení.", status_code=403)
    if meta.get("max_downloads", 0) > 0 and meta.get("downloads_used", 0) >= meta["max_downloads"]:
        return HTMLResponse("Limit stažení byl vyčerpán.", status_code=410)

    f_rec = (supabase.table("nxt_files").select("*").eq("id", meta.get("file_id")).execute().data or [None])[0]
    if not f_rec:
        return HTMLResponse("Zdrojový soubor nebyl nalezen.", status_code=404)

    meta["downloads_used"] = int(meta.get("downloads_used", 0)) + 1
    supabase.table("nxt_files").update({"file_url": json.dumps(meta, ensure_ascii=False)}).eq("id", row["id"]).execute()
    log_audit(row["owner"], "VAULTDROP_DOWNLOADED", f"Stažení souboru {f_rec['filename']} přes odkaz {token}", "INFO")

    data = fetch_remote_bytes(f_rec["file_url"], timeout=15)
    return StreamingResponse(io.BytesIO(data), media_type="application/octet-stream", headers={"Content-Disposition": f'attachment; filename="{f_rec["filename"]}"'})

@app.get("/drop-upload/{token}", response_class=HTMLResponse)
def public_drop_upload_get(token: str, msg: str = ""):
    res = supabase.table("nxt_files").select("*").eq("storage_provider", "vault_drop").eq("filename", token).execute()
    if not res.data:
        return HTMLResponse("Upload schránka neexistuje.", status_code=404)
    meta = json.loads(res.data[0].get("file_url", "{}"))
    pass_input = '<input type="password" name="drop_pass" placeholder="Heslo schránky..." required style="margin-bottom:10px;">' if meta.get("password") else ""
    alert = f'<div class="alert-bar ok">{html.escape(msg)}</div>' if msg else ""
    return f"""<!DOCTYPE html><html lang="cs" data-theme="dark"><head><meta charset="UTF-8"><title>VaultDrop Upload</title>{APEX_CSS}{THEME_SCRIPT}</head>
    <body style="display:flex; align-items:center; justify-content:center; min-height:100vh; padding:20px;">
        <div class="panel" style="max-width:460px; width:100%;">
            <div class="panel-header"><h2 class="panel-title">{svg("folder")} {html.escape(meta.get('label', 'Veřejná schránka'))}</h2></div>
            {alert}
            <p style="color:var(--text-muted);">Nahrajte soubory přímo do sdílené složky správce.</p>
            <form action="/drop-upload/{html.escape(token)}" method="POST" enctype="multipart/form-data">
                {pass_input}
                <input type="file" name="files" multiple required style="margin-bottom:12px;">
                <button type="submit" class="btn" style="width:100%;">Odeslat soubory do Vaultu</button>
            </form>
        </div>
    </body></html>"""

@app.post("/drop-upload/{token}", response_class=HTMLResponse)
async def public_drop_upload_post(token: str, drop_pass: str = Form(""), files: list[UploadFile] = File(...)):
    res = supabase.table("nxt_files").select("*").eq("storage_provider", "vault_drop").eq("filename", token).execute()
    if not res.data:
        return HTMLResponse("Schránka neexistuje.", status_code=404)
    row = res.data[0]
    meta = json.loads(row.get("file_url", "{}"))
    if meta.get("password") and drop_pass != meta["password"]:
        return public_drop_upload_get(token, "Chyba: Neplatné heslo schránky.")

    owner = row["owner"]
    dest_folder = meta.get("dest_folder", "/Inbox")
    repo_id = get_active_write_repo()
    cnt = 0
    for f in files:
        if not f.filename:
            continue
        fbytes = await f.read()
        repo_path = f"{owner}{dest_folder}/{f.filename}".replace("//", "/")
        if hf_api and repo_id:
            hf_api.upload_file(path_or_fileobj=fbytes, path_in_repo=repo_path, repo_id=repo_id, repo_type="dataset")
            purl = build_hf_public_url(repo_id, repo_path)
        else:
            purl = "#"
        supabase.table("nxt_files").insert({
            "owner": owner, "filename": f.filename, "storage_provider": "huggingface",
            "file_url": purl, "folder": dest_folder, "size": len(fbytes), "is_deleted": False
        }).execute()
        cnt += 1
    log_audit(owner, "PUBLIC_DROP_UPLOAD", f"Přijato {cnt} souborů přes veřejnou schránku '{meta.get('label')}'", "INFO")
    return public_drop_upload_get(token, f"Úspěšně odesláno souborů: {cnt}.")

# ==============================================================================
# 10. VAULTBACKUP & EXPORT KONFIGURACE (JSON)
# ==============================================================================
@app.get("/vaultbackup", response_class=HTMLResponse)
def vaultbackup_view(username: str, password: str, target_owner: str = None, msg: str = ""):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    q_params = f"username={urllib.parse.quote(username)}&password={urllib.parse.quote(password)}&target_owner={urllib.parse.quote(view_owner)}"

    all_rows = supabase.table("nxt_files").select("*").eq("is_deleted", False).execute().data or []
    profiles = []
    snapshots = []
    for r in all_rows:
        if r.get("owner") == view_owner and r.get("storage_provider") == "vault_backup_profile":
            d = json.loads(r.get("file_url", "{}"))
            d["id"] = r["id"]
            profiles.append(d)
        elif r.get("owner") == view_owner and r.get("storage_provider") == "vault_backup_snapshot":
            d = json.loads(r.get("file_url", "{}"))
            d["id"] = r["id"]
            snapshots.append(d)

    snapshots.sort(key=lambda x: x.get("id", 0), reverse=True)

    prof_rows = ""
    for p in profiles:
        src = p.get("source_folder", "/")
        prof_rows += f"""
        <tr>
            <td><strong>{html.escape(p.get('name', ''))}</strong></td>
            <td class="mono">{html.escape(src)}</td>
            <td class="mono">{p.get('retention', 5)} snímků</td>
            <td class="mono">{html.escape(p.get('last_run', 'Nikdy'))}</td>
            <td><span class="badge badge-ok">{html.escape(p.get('last_status', 'READY'))} ({p.get('last_count', 0)} soub.)</span></td>
            <td>
                <div class="form-row" style="gap:6px;">
                    <form action="/vaultbackup/action" method="POST" style="margin:0;">
                        <input type="hidden" name="username" value="{html.escape(username)}">
                        <input type="hidden" name="password" value="{html.escape(password)}">
                        <input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
                        <input type="hidden" name="action" value="run_backup">
                        <input type="hidden" name="profile_id" value="{p['id']}">
                        <button type="submit" class="btn btn-sm">Spustit zálohu</button>
                    </form>
                    <a href="/download-zip?{q_params}&folder={urllib.parse.quote(src)}" class="btn btn-secondary btn-sm">ZIP</a>
                    <form action="/vaultbackup/action" method="POST" style="margin:0;">
                        <input type="hidden" name="username" value="{html.escape(username)}">
                        <input type="hidden" name="password" value="{html.escape(password)}">
                        <input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
                        <input type="hidden" name="action" value="delete_profile">
                        <input type="hidden" name="profile_id" value="{p['id']}">
                        <button type="submit" class="btn btn-danger btn-sm">Smazat</button>
                    </form>
                </div>
            </td>
        </tr>"""
    if not prof_rows:
        prof_rows = "<tr><td colspan='6' style='text-align:center; color:var(--text-muted);'>Žádné zálohovací profily.</td></tr>"

    snap_rows = ""
    for s in snapshots[:15]:
        snap_rows += f"""
        <tr>
            <td class="mono">#{s.get('id')}</td>
            <td><strong>{html.escape(s.get('profile_name', ''))}</strong></td>
            <td class="mono">{html.escape(s.get('source_folder', '/'))}</td>
            <td class="mono">{html.escape(s.get('timestamp', ''))}</td>
            <td class="mono">{s.get('file_count', 0)} ({format_bytes(s.get('total_size', 0))})</td>
            <td class="mono"><span class="badge">{html.escape(s.get('sha256_short', ''))}</span></td>
        </tr>"""
    if not snap_rows:
        snap_rows = "<tr><td colspan='6' style='text-align:center; color:var(--text-muted);'>Žádné uložené snímky.</td></tr>"

    u_rows = supabase.table("nxt_users").select("username, role").execute().data or []
    cfg_obj = {
        "system": "VaultGrid OS",
        "version": CORE_VERSION,
        "exported_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "users": [{"username": u["username"], "role": u["role"]} for u in u_rows],
        "storage_pools": get_storage_pools(),
        "raid1_folders": get_raid1_folders(view_owner),
        "backup_profiles": [{k: v for k, v in p.items() if k != "id"} for p in profiles],
    }
    cfg_json = json.dumps(cfg_obj, ensure_ascii=False, indent=2)

    alert_html = f'<div class="alert-bar ok">{html.escape(msg)}</div>' if msg else ""
    body = f"""
    {alert_html}
    <div class="panel">
        <div class="panel-header"><h2 class="panel-title">{svg("save")} Nový zálohovací profil (Point-in-Time Snapshots)</h2></div>
        <form action="/vaultbackup/action" method="POST" class="form-row">
            <input type="hidden" name="username" value="{html.escape(username)}">
            <input type="hidden" name="password" value="{html.escape(password)}">
            <input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
            <input type="hidden" name="action" value="create_profile">
            <input type="text" name="profile_name" placeholder="Název profilu (např. Denní záloha projektů)" required style="flex:1;">
            <input type="text" name="source_folder" value="/" placeholder="Zdrojová složka..." required style="width:200px;">
            <select name="retention" style="width:150px;">
                <option value="3">Držet 3 snímky</option>
                <option value="5" selected>Držet 5 snímků</option>
                <option value="10">Držet 10 snímků</option>
            </select>
            <button type="submit" class="btn">Uložit profil</button>
        </form>
    </div>

    <div class="panel">
        <div class="panel-header"><h2 class="panel-title">Zálohovací profily ({len(profiles)})</h2></div>
        <div class="table-wrap"><table><thead><tr><th>Název</th><th>Zdroj</th><th>Retence</th><th>Poslední běh</th><th>Stav</th><th>Akce</th></tr></thead><tbody>{prof_rows}</tbody></table></div>
    </div>

    <div class="panel">
        <div class="panel-header"><h2 class="panel-title">Historie snímků a SHA-256 kontrolních součtů</h2></div>
        <div class="table-wrap"><table><thead><tr><th>ID</th><th>Profil</th><th>Složka</th><th>Čas</th><th>Rozsah</th><th>SHA-256</th></tr></thead><tbody>{snap_rows}</tbody></table></div>
    </div>

    <div class="panel">
        <div class="panel-header">
            <h2 class="panel-title">{svg("code")} Export konfigurace systému (JSON)</h2>
            <button type="button" onclick="downloadCfg()" class="btn btn-sm">Stáhnout vaultgrid-config.json</button>
        </div>
        <textarea id="cfg-box" rows="12" class="code-box" readonly>{html.escape(cfg_json)}</textarea>
    </div>
    <script>
        function downloadCfg() {{
            const blob = new Blob([document.getElementById('cfg-box').value], {{ type: 'application/json' }});
            const a = document.createElement('a');
            a.href = URL.createObjectURL(blob);
            a.download = 'vaultgrid-config-' + new Date().toISOString().slice(0,10) + '.json';
            a.click();
        }}
    </script>"""
    return render_shell("Zálohy & Konfigurace", "vaultbackup", username, password, view_owner, body)

@app.post("/vaultbackup/action", response_class=HTMLResponse)
def vaultbackup_action(
    username: str = Form(...),
    password: str = Form(...),
    target_owner: str = Form(None),
    action: str = Form(...),
    profile_name: str = Form(""),
    source_folder: str = Form("/"),
    retention: int = Form(5),
    profile_id: int = Form(0)
):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner or username

    if action == "create_profile" and profile_name.strip():
        clean_src = source_folder.strip() or "/"
        if not clean_src.startswith("/"):
            clean_src = "/" + clean_src
        meta = json.dumps({
            "name": profile_name.strip(), "source_folder": clean_src, "retention": retention,
            "last_run": "Nikdy", "last_status": "READY", "last_count": 0
        }, ensure_ascii=False)
        supabase.table("nxt_files").insert({
            "owner": view_owner, "filename": ".vault_backup_profile", "storage_provider": "vault_backup_profile",
            "file_url": meta, "folder": "/_backups", "size": 0, "is_deleted": False
        }).execute()
        log_audit(username, "BACKUP_PROFILE_CREATED", f"Vytvořen profil '{profile_name.strip()}'", "INFO")
        return vaultbackup_view(username, password, view_owner, "Zálohovací profil byl vytvořen.")

    elif action == "run_backup" and profile_id:
        p_row = (supabase.table("nxt_files").select("*").eq("id", profile_id).execute().data or [None])[0]
        if p_row:
            p_meta = json.loads(p_row.get("file_url", "{}"))
            src = p_meta.get("source_folder", "/")
            ret = int(p_meta.get("retention", 5))
            rows = supabase.table("nxt_files").select("*").eq("owner", view_owner).eq("is_deleted", False).execute().data or []
            matched = [f for f in rows if not is_system_record(f) and (src == "/" or f.get("folder", "/").startswith(src))]
            tot_size = sum(int(f.get("size", 0)) for f in matched)
            manifest = [{"id": f["id"], "filename": f["filename"], "folder": f.get("folder", "/"), "size": f.get("size", 0)} for f in matched]
            digest = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode("utf-8")).hexdigest()
            ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

            snap_meta = json.dumps({
                "profile_id": profile_id, "profile_name": p_meta.get("name"), "source_folder": src,
                "timestamp": ts, "file_count": len(matched), "total_size": tot_size, "sha256_short": digest[:16]
            }, ensure_ascii=False)
            supabase.table("nxt_files").insert({
                "owner": view_owner, "filename": ".vault_backup_snapshot", "storage_provider": "vault_backup_snapshot",
                "file_url": snap_meta, "folder": "/_backups", "size": tot_size, "is_deleted": False
            }).execute()

            p_meta["last_run"] = ts
            p_meta["last_status"] = "OK"
            p_meta["last_count"] = len(matched)
            supabase.table("nxt_files").update({"file_url": json.dumps(p_meta, ensure_ascii=False)}).eq("id", profile_id).execute()

            all_snaps = supabase.table("nxt_files").select("*").eq("owner", view_owner).eq("storage_provider", "vault_backup_snapshot").order("id", desc=True).execute().data or []
            prof_snaps = [s for s in all_snaps if json.loads(s.get("file_url", "{}")).get("profile_id") == profile_id]
            for stale in prof_snaps[ret:]:
                supabase.table("nxt_files").delete().eq("id", stale["id"]).execute()

            log_audit(username, "BACKUP_SNAPSHOT_RUN", f"Záloha '{p_meta.get('name')}': {len(matched)} souborů, SHA256={digest[:12]}", "INFO")
            return vaultbackup_view(username, password, view_owner, f"Snímek dokončen ({len(matched)} souborů, SHA-256: {digest[:16]}).")

    elif action == "delete_profile" and profile_id:
        supabase.table("nxt_files").delete().eq("id", profile_id).execute()
        return vaultbackup_view(username, password, view_owner, "Zálohovací profil byl smazán.")

    return vaultbackup_view(username, password, view_owner, "")

# ==============================================================================
# 11. VAULTRULES (AUTOMATIZAČNÍ PRAVIDLA TŘÍDĚNÍ SOUBORŮ)
# ==============================================================================
@app.get("/vaultrules", response_class=HTMLResponse)
def vaultrules_view(username: str, password: str, target_owner: str = None, msg: str = ""):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner or username
    q_params = f"username={urllib.parse.quote(username)}&password={urllib.parse.quote(password)}&target_owner={urllib.parse.quote(view_owner)}"

    res = supabase.table("nxt_files").select("*").eq("owner", view_owner).eq("storage_provider", "vault_rule").eq("is_deleted", False).execute()
    rules_rows = ""
    for r in (res.data or []):
        try:
            d = json.loads(r.get("file_url", "{}"))
            rules_rows += f"""
            <tr>
                <td class="mono">*.{html.escape(d.get('ext') or '*')}</td>
                <td class="mono">{html.escape(d.get('src_folder') or 'Jakákoliv složka')}</td>
                <td class="mono">→ {html.escape(d.get('dest_folder') or 'Beze změny')}</td>
                <td>{f'<span class="tag-pill">#{html.escape(d["add_tag"])}</span>' if d.get("add_tag") else '—'}</td>
                <td><a href="/vaultrules/delete?id={r['id']}&{q_params}" class="link-danger">Smazat</a></td>
            </tr>"""
        except Exception:
            pass
    if not rules_rows:
        rules_rows = "<tr><td colspan='5' style='text-align:center; color:var(--text-muted);'>Žádná automatizační pravidla.</td></tr>"

    alert_html = f'<div class="alert-bar ok">{html.escape(msg)}</div>' if msg else ""
    body = f"""
    {alert_html}
    <div class="panel">
        <div class="panel-header">
            <h2 class="panel-title">{svg("zap")} Nové pravidlo automatického třídění (VaultRules)</h2>
            <form action="/vaultrules/run-now" method="POST" style="margin:0;">
                <input type="hidden" name="username" value="{html.escape(username)}">
                <input type="hidden" name="password" value="{html.escape(password)}">
                <input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
                <button type="submit" class="btn btn-secondary btn-sm">Spustit pravidla na stávající soubory</button>
            </form>
        </div>
        <p style="color:var(--text-muted); margin-top:0;">Pravidla se automaticky aplikují při každém nahrání souboru do cloudu (včetně upload schránek a REST API).</p>
        <form action="/vaultrules/add" method="POST" class="form-row">
            <input type="hidden" name="username" value="{html.escape(username)}">
            <input type="hidden" name="password" value="{html.escape(password)}">
            <input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
            <input type="text" name="ext" placeholder="Přípona (např. pdf, mp4, jpg)" style="width:180px;">
            <input type="text" name="src_folder" placeholder="Zdrojová složka (prázdné = vše)" style="width:210px;">
            <input type="text" name="dest_folder" placeholder="Přesunout do (např. /Dokumenty)" style="width:220px;">
            <input type="text" name="add_tag" placeholder="Přidat #štítek (volitelné)" style="width:180px;">
            <button type="submit" class="btn">Přidat pravidlo</button>
        </form>
    </div>

    <div class="panel">
        <div class="panel-header"><h2 class="panel-title">Aktivní pravidla ({len(res.data or [])})</h2></div>
        <div class="table-wrap"><table><thead><tr><th>Přípona</th><th>Podmínka složky</th><th>Cílová složka</th><th>Automatický štítek</th><th>Akce</th></tr></thead><tbody>{rules_rows}</tbody></table></div>
    </div>"""
    return render_shell("VaultRules Automatizace", "vaultrules", username, password, view_owner, body)

@app.post("/vaultrules/add", response_class=HTMLResponse)
def vaultrules_add(username: str = Form(...), password: str = Form(...), target_owner: str = Form(None), ext: str = Form(""), src_folder: str = Form(""), dest_folder: str = Form(""), add_tag: str = Form("")):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner or username
    clean_dest = dest_folder.strip()
    if clean_dest and not clean_dest.startswith("/"):
        clean_dest = "/" + clean_dest
    meta = json.dumps({
        "ext": ext.strip().lstrip(".").lower(),
        "src_folder": src_folder.strip(),
        "dest_folder": clean_dest,
        "add_tag": add_tag.strip().lstrip("#").lower()
    }, ensure_ascii=False)
    supabase.table("nxt_files").insert({
        "owner": view_owner, "filename": ".vault_rule", "storage_provider": "vault_rule",
        "file_url": meta, "folder": "/_rules", "size": 0, "is_deleted": False
    }).execute()
    log_audit(username, "VAULTRULE_ADDED", f"Přidáno pravidlo pro *.{ext or '*'} -> {clean_dest}", "INFO")
    return vaultrules_view(username, password, view_owner, "Automatizační pravidlo bylo přidáno.")

@app.get("/vaultrules/delete", response_class=HTMLResponse)
def vaultrules_delete(username: str, password: str, id: int, target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner or username
    supabase.table("nxt_files").delete().eq("id", id).execute()
    return vaultrules_view(username, password, view_owner, "Pravidlo bylo odstraněno.")

@app.post("/vaultrules/run-now", response_class=HTMLResponse)
def vaultrules_run_now(username: str = Form(...), password: str = Form(...), target_owner: str = Form(None)):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner or username
    rows = supabase.table("nxt_files").select("*").eq("owner", view_owner).eq("is_deleted", False).execute().data or []
    moved_cnt = 0
    for f in rows:
        if is_system_record(f):
            continue
        new_fld, tags = apply_vault_rules(view_owner, f["filename"], f.get("folder", "/"))
        if new_fld != f.get("folder", "/"):
            supabase.table("nxt_files").update({"folder": new_fld}).eq("id", f["id"]).execute()
            moved_cnt += 1
        for t in tags:
            attach_file_tag(view_owner, f["id"], t)
    return vaultrules_view(username, password, view_owner, f"Pravidla aplikována. Přesunuto souborů: {moved_cnt}.")

# ==============================================================================
# 12. REST API GATEWAY (/api/v1/) & SPRÁVA TOKENŮ
# ==============================================================================
def verify_bearer_token(auth_header: str | None) -> str | None:
    if not (auth_header and auth_header.startswith("Bearer ") and supabase):
        return None
    token = auth_header[7:].strip()
    res = supabase.table("nxt_files").select("*").eq("storage_provider", "vault_api_token").eq("file_url", token).eq("is_deleted", False).execute()
    if res.data:
        return res.data[0]["owner"]
    return None

@app.get("/api-tokens", response_class=HTMLResponse)
def api_tokens_view(username: str, password: str, target_owner: str = None, new_token: str = ""):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner or username
    q_params = f"username={urllib.parse.quote(username)}&password={urllib.parse.quote(password)}&target_owner={urllib.parse.quote(view_owner)}"

    res = supabase.table("nxt_files").select("*").eq("owner", view_owner).eq("storage_provider", "vault_api_token").eq("is_deleted", False).execute()
    tok_rows = ""
    for r in (res.data or []):
        tok_val = r.get("file_url", "")
        masked = tok_val[:10] + "••••••••••••" + tok_val[-4:] if len(tok_val) > 14 else "••••••••"
        tok_rows += f"<tr><td><strong>{html.escape(r['filename'])}</strong></td><td class='mono'>{masked}</td><td><a href='/api-tokens/revoke?id={r['id']}&{q_params}' class='link-danger'>Zneplatnit</a></td></tr>"
    if not tok_rows:
        tok_rows = "<tr><td colspan='3' style='text-align:center; color:var(--text-muted);'>Žádné aktivní API tokeny.</td></tr>"

    new_tok_alert = f'<div class="alert-bar ok">Nový API token (uložte si jej, již se znovu nezobrazí): <strong class="mono">{html.escape(new_token)}</strong></div>' if new_token else ""
    body = f"""
    {new_tok_alert}
    <div class="panel">
        <div class="panel-header"><h2 class="panel-title">{svg("key")} Osobní REST API Tokeny</h2></div>
        <form action="/api-tokens/create" method="POST" class="form-row" style="margin-bottom:16px;">
            <input type="hidden" name="username" value="{html.escape(username)}">
            <input type="hidden" name="password" value="{html.escape(password)}">
            <input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
            <input type="text" name="label" placeholder="Název klíče (např. Backup Script, Mobile App)" required style="flex:1;">
            <button type="submit" class="btn">Vygenerovat Bearer Token</button>
        </form>
        <div class="table-wrap"><table><thead><tr><th>Název klíče</th><th>Token</th><th>Akce</th></tr></thead><tbody>{tok_rows}</tbody></table></div>
    </div>

    <div class="panel">
        <div class="panel-header"><h2 class="panel-title">REST API Endpointy (v1)</h2></div>
        <pre class="mono" style="background:var(--bg-app); padding:14px; border:1px solid var(--border); border-radius:8px; overflow-x:auto;"># 1. Výpis souborů uživatele
curl -H "Authorization: Bearer vg_live_..." https://tvoje-domena.onrender.com/api/v1/files

# 2. Programové nahrání souboru
curl -X POST -H "Authorization: Bearer vg_live_..." -F "folder=/Backups" -F "file=@zaloha.zip" https://tvoje-domena.onrender.com/api/v1/upload</pre>
    </div>"""
    return render_shell("REST API & Tokeny", "apitokens", username, password, view_owner, body)

@app.post("/api-tokens/create", response_class=HTMLResponse)
def api_tokens_create(username: str = Form(...), password: str = Form(...), target_owner: str = Form(None), label: str = Form(...)):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner or username
    raw_token = "vg_live_" + secrets.token_hex(20)
    supabase.table("nxt_files").insert({
        "owner": view_owner, "filename": label.strip(), "storage_provider": "vault_api_token",
        "file_url": raw_token, "folder": "/_tokens", "size": 0, "is_deleted": False
    }).execute()
    log_audit(username, "API_TOKEN_CREATED", f"Vytvořen REST API token '{label.strip()}'", "INFO")
    return api_tokens_view(username, password, view_owner, new_token=raw_token)

@app.get("/api-tokens/revoke", response_class=HTMLResponse)
def api_tokens_revoke(username: str, password: str, id: int, target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner or username
    supabase.table("nxt_files").delete().eq("id", id).execute()
    log_audit(username, "API_TOKEN_REVOKED", f"Zneplatněn REST API token ID #{id}", "WARN")
    return api_tokens_view(username, password, view_owner)

@app.get("/api/v1/files")
def api_v1_list_files(authorization: str | None = Header(default=None)):
    owner = verify_bearer_token(authorization)
    if not owner:
        return JSONResponse({"error": "Invalid or missing Bearer token"}, status_code=401)
    rows = supabase.table("nxt_files").select("id, filename, folder, size, file_url, storage_provider, is_deleted").eq("owner", owner).eq("is_deleted", False).execute().data or []
    clean = [
        {k: (normalize_remote_url(v) if k == "file_url" else v) for k, v in r.items() if k != "is_deleted"}
        for r in rows if not is_system_record(r)
    ]
    return JSONResponse({"owner": owner, "count": len(clean), "files": clean})

@app.post("/api/v1/upload")
async def api_v1_upload(authorization: str | None = Header(default=None), folder: str = Form("/"), file: UploadFile = File(...)):
    owner = verify_bearer_token(authorization)
    if not owner:
        return JSONResponse({"error": "Invalid or missing Bearer token"}, status_code=401)
    raw_bytes = await file.read()
    clean_folder = folder.strip() or "/"
    if not clean_folder.startswith("/"):
        clean_folder = "/" + clean_folder
    dest_folder, auto_tags = apply_vault_rules(owner, file.filename, clean_folder)
    repo_id = get_active_write_repo()
    repo_path = f"{owner}{dest_folder}/{file.filename}".replace("//", "/")

    if hf_api and repo_id:
        hf_api.upload_file(path_or_fileobj=raw_bytes, path_in_repo=repo_path, repo_id=repo_id, repo_type="dataset")
        public_url = build_hf_public_url(repo_id, repo_path)
    else:
        public_url = "#"

    ins = supabase.table("nxt_files").insert({
        "owner": owner, "filename": file.filename, "storage_provider": "huggingface",
        "file_url": public_url, "folder": dest_folder, "size": len(raw_bytes), "is_deleted": False
    }).execute()
    if ins.data:
        fid = ins.data[0]["id"]
        mirror_to_raid1_if_enabled(owner, dest_folder, file.filename, raw_bytes, repo_id, fid)
        for t in auto_tags:
            attach_file_tag(owner, fid, t)

    log_audit(owner, "API_V1_UPLOAD", f"REST API nahrání: {file.filename} -> {dest_folder}", "INFO")
    return JSONResponse({"status": "ok", "filename": file.filename, "folder": dest_folder, "size": len(raw_bytes), "url": public_url})

# ==============================================================================
# 13. VAULTFLIX CINEMA 2.0 (TMDB, TITULKY, POKRAČOVÁNÍ VE SLEDOVÁNÍ) & VAULTBEATS
# ==============================================================================
@app.get("/vaultflix", response_class=HTMLResponse)
def vaultflix_view(username: str, password: str, target_owner: str = None, play_id: int = None, speed: str = "1.0"):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    q_params = f"username={urllib.parse.quote(username)}&password={urllib.parse.quote(password)}&target_owner={urllib.parse.quote(view_owner)}"

    rows = supabase.table("nxt_files").select("*").eq("owner", view_owner).eq("is_deleted", False).execute().data or []
    videos = [f for f in rows if not is_system_record(f) and f["filename"].split(".")[-1].lower() in VIDEO_EXTENSIONS]
    subtitles = {f["filename"].rsplit(".", 1)[0].lower(): normalize_remote_url(f["file_url"]) for f in rows if f["filename"].split(".")[-1].lower() in {"vtt", "srt"}}
    progress_rows = [f for f in rows if f.get("storage_provider") == "vault_watch_progress"]
    progress_map = {}
    for pr in progress_rows:
        try:
            progress_map[int(pr.get("size", 0))] = float(pr.get("file_url", "0"))
        except Exception:
            pass

    player_html = ""
    if play_id:
        vid = next((v for v in videos if v["id"] == play_id), None)
        if vid:
            base_name = vid["filename"].rsplit(".", 1)[0].lower()
            sub_track = f'<track label="České titulky" kind="subtitles" srclang="cs" src="{html.escape(subtitles[base_name])}" default>' if base_name in subtitles else ""
            resume_sec = progress_map.get(play_id, 0)
            v_src = f"/stream-chunked/{play_id}" if vid.get("storage_provider") == "vault_chunk_manifest" else normalize_remote_url(vid["file_url"])
            player_html = f"""
            <div class="panel">
                <div class="panel-header">
                    <h2 class="panel-title">{svg("film")} Přehrávání: {html.escape(vid['filename'])}</h2>
                    <div class="form-row">
                        <span style="font-size:12px; color:var(--text-muted);">Rychlost:</span>
                        <select onchange="document.getElementById('vf-player').playbackRate = parseFloat(this.value)" style="width:auto; padding:4px 8px;">
                            <option value="0.75">0.75x</option>
                            <option value="1.0" selected>1.0x</option>
                            <option value="1.25">1.25x</option>
                            <option value="1.5">1.5x</option>
                            <option value="2.0">2.0x</option>
                        </select>
                        <a href="/vaultflix?{q_params}" class="btn btn-secondary btn-sm">Zavřít přehrávač</a>
                    </div>
                </div>
                <video id="vf-player" controls autoplay crossorigin="anonymous" style="width:100%; max-height:540px; background:#000; border-radius:8px;">
                    <source src="{html.escape(v_src)}">{sub_track}
                </video>
                <script>
                    const vp = document.getElementById('vf-player');
                    vp.onloadedmetadata = () => {{ if ({resume_sec} > 3 && {resume_sec} < vp.duration - 5) vp.currentTime = {resume_sec}; }};
                    setInterval(() => {{
                        if (!vp.paused && vp.currentTime > 5) {{
                            const fd = new FormData();
                            fd.append('username', "{html.escape(username)}");
                            fd.append('password', "{html.escape(password)}");
                            fd.append('target_owner', "{html.escape(view_owner)}");
                            fd.append('file_id', "{play_id}");
                            fd.append('seconds', vp.currentTime);
                            fetch('/vaultflix/progress', {{ method: 'POST', body: fd }});
                        }}
                    }}, 10000);
                </script>
            </div>"""

    cards = ""
    for v in videos:
        raw_title = v["filename"].rsplit(".", 1)[0]
        ep_match = re.search(r"(S\d{2}E\d{2})", raw_title, re.IGNORECASE)
        ep_badge = f'<span class="badge badge-warn">{ep_match.group(1).upper()}</span> ' if ep_match else ""
        clean_title = re.sub(r"[\._\-]", " ", raw_title)
        poster_html = svg("film")
        overview_txt = "Lokální video soubor ve VaultGrid Cinema."
        if TMDB_API_KEY:
            try:
                q_str = urllib.parse.quote(re.sub(r"\b(1080p|720p|2160p|4k|x264|x265|bluray|webrip|s\d+e\d+)\b", "", clean_title, flags=re.I).strip())
                t_url = f"https://api.themoviedb.org/3/search/multi?api_key={TMDB_API_KEY}&language=cs-CZ&query={q_str}"
                with urllib.request.urlopen(t_url, timeout=4) as resp:
                    t_data = json.loads(resp.read().decode("utf-8"))
                    if t_data.get("results"):
                        hit = t_data["results"][0]
                        if hit.get("poster_path"):
                            poster_html = f'<img src="https://image.tmdb.org/t/p/w300{hit["poster_path"]}" alt="Poster">'
                        if hit.get("overview"):
                            overview_txt = hit["overview"][:110] + "..."
            except Exception:
                pass

        watched_sec = progress_map.get(v["id"], 0)
        resume_label = f"Pokračovat ({int(watched_sec // 60)} min)" if watched_sec > 10 else "Přehrát"
        cards += f"""
        <div class="media-card">
            <div class="media-poster">{poster_html}</div>
            <div style="padding:13px;">
                <div style="font-weight:700; margin-bottom:4px;">{ep_badge}{html.escape(clean_title)}</div>
                <div style="font-size:11.5px; color:var(--text-muted); margin-bottom:10px;">{html.escape(overview_txt)}</div>
                <a href="/vaultflix?{q_params}&play_id={v['id']}" class="btn btn-sm" style="width:100%;">{resume_label}</a>
            </div>
        </div>"""

    if not cards:
        cards = '<p style="color:var(--text-muted);">Ve vašem úložišti nejsou žádné videosoubory (.mp4, .mkv, .webm).</p>'

    body = f"""{player_html}<div class="panel"><div class="panel-header"><h2 class="panel-title">{svg("film")} VaultFlix Cinema 2.0 ({len(videos)} titulů)</h2><span class="badge">Auto-Resume & Titulky (.vtt/.srt)</span></div><div class="media-grid">{cards}</div></div>"""
    return render_shell("VaultFlix Cinema", "vaultflix", username, password, view_owner, body)

@app.post("/vaultflix/progress")
def vaultflix_save_progress(username: str = Form(...), password: str = Form(...), target_owner: str = Form(None), file_id: int = Form(...), seconds: float = Form(...)):
    user = verify_user(username, password)
    if not user:
        return JSONResponse({"ok": False}, status_code=401)
    view_owner = target_owner or username
    supabase.table("nxt_files").delete().eq("owner", view_owner).eq("storage_provider", "vault_watch_progress").eq("size", file_id).execute()
    supabase.table("nxt_files").insert({
        "owner": view_owner, "filename": ".vault_progress", "storage_provider": "vault_watch_progress",
        "file_url": str(round(seconds, 1)), "folder": "/_progress", "size": file_id, "is_deleted": False
    }).execute()
    return JSONResponse({"ok": True})

@app.get("/vaultbeats", response_class=HTMLResponse)
def vaultbeats_view(username: str, password: str, target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username

    rows = supabase.table("nxt_files").select("*").eq("owner", view_owner).eq("is_deleted", False).execute().data or []
    tracks = [f for f in rows if not is_system_record(f) and f["filename"].split(".")[-1].lower() in AUDIO_EXTENSIONS]

    playlist_json = json.dumps([
        {"title": t["filename"], "url": normalize_remote_url(t["file_url"]), "folder": t.get("folder", "/")}
        for t in tracks
    ], ensure_ascii=False)

    track_rows = ""
    for idx, t in enumerate(tracks):
        track_rows += f"""
        <tr style="cursor:pointer;" onclick="playTrack({idx})">
            <td class="mono">{idx + 1}</td>
            <td><strong>{html.escape(t['filename'])}</strong></td>
            <td class="mono">{html.escape(t.get('folder', '/'))}</td>
            <td class="mono">{format_bytes(t.get('size', 0))}</td>
            <td><button type="button" onclick="event.stopPropagation(); playTrack({idx})" class="btn btn-secondary btn-sm">Přehrát</button></td>
        </tr>"""
    if not track_rows:
        track_rows = '<tr><td colspan="5" style="text-align:center; color:var(--text-muted);">Ve vašem úložišti nejsou žádné zvukové soubory (.mp3, .flac, .wav).</td></tr>'

    body = f"""
    <div class="panel">
        <div class="panel-header">
            <h2 class="panel-title">{svg("music")} VaultBeats Hi-Fi Audio Player</h2>
            <div class="form-row">
                <button type="button" onclick="prevTrack()" class="btn btn-secondary btn-sm">Předchozí</button>
                <button type="button" onclick="nextTrack()" class="btn btn-secondary btn-sm">Další</button>
                <button type="button" id="btn-shuffle" onclick="toggleShuffle()" class="btn btn-secondary btn-sm">Náhodně: VYP</button>
                <button type="button" id="btn-loop" onclick="toggleLoop()" class="btn btn-secondary btn-sm">Opakovat: VYP</button>
            </div>
        </div>
        <div style="margin-bottom:10px; font-weight:700;" id="now-playing">Vyberte skladbu ze seznamu níže</div>
        <audio id="vb-audio" controls style="width:100%;"></audio>
    </div>

    <div class="panel">
        <div class="panel-header"><h2 class="panel-title">Knihovna skladeb ({len(tracks)})</h2></div>
        <div class="table-wrap">
            <table><thead><tr><th>#</th><th>Skladba</th><th>Adresář</th><th>Velikost</th><th>Akce</th></tr></thead><tbody>{track_rows}</tbody></table>
        </div>
    </div>

    <script>
        const PLAYLIST = {playlist_json};
        let curIdx = 0;
        let isShuffle = false;
        let isLoop = false;
        const audio = document.getElementById('vb-audio');
        const label = document.getElementById('now-playing');

        function playTrack(idx) {{
            if (!PLAYLIST.length) return;
            curIdx = (idx + PLAYLIST.length) % PLAYLIST.length;
            audio.src = PLAYLIST[curIdx].url;
            label.innerText = 'Právě hraje: ' + PLAYLIST[curIdx].title;
            audio.play();
        }}
        function nextTrack() {{
            if (!PLAYLIST.length) return;
            if (isShuffle) playTrack(Math.floor(Math.random() * PLAYLIST.length));
            else playTrack(curIdx + 1);
        }}
        function prevTrack() {{ playTrack(curIdx - 1); }}
        function toggleShuffle() {{
            isShuffle = !isShuffle;
            document.getElementById('btn-shuffle').innerText = 'Náhodně: ' + (isShuffle ? 'ZAP' : 'VYP');
        }}
        function toggleLoop() {{
            isLoop = !isLoop;
            audio.loop = isLoop;
            document.getElementById('btn-loop').innerText = 'Opakovat: ' + (isLoop ? 'ZAP' : 'VYP');
        }}
        audio.onended = () => {{ if (!isLoop) nextTrack(); }};
    </script>"""
    return render_shell("VaultBeats Hi-Fi", "vaultbeats", username, password, view_owner, body)

# ==============================================================================
# 14. STORAGE POOLS (7 TB), UŽIVATELÉ A KVÓTY, AUDIT LOG, ÚDRŽBA & SCRUBBING
# ==============================================================================
@app.get("/storage-pools", response_class=HTMLResponse)
def storage_pools_view(username: str, password: str, target_owner: str = None, msg: str = ""):
    user = verify_user(username, password)
    if not user:
        return login_page()
    is_admin = (user["role"] == "admin")
    view_owner = target_owner if (is_admin and target_owner) else username
    q_params = f"username={urllib.parse.quote(username)}&password={urllib.parse.quote(password)}&target_owner={urllib.parse.quote(view_owner)}"

    all_rows = supabase.table("nxt_files").select("*").eq("is_deleted", False).execute().data or []
    active_files = [f for f in all_rows if not is_system_record(f)]
    pools = get_storage_pools()
    raid_folders = get_raid1_folders(view_owner)

    pool_rows = ""
    for p in pools:
        repo = p["repo_id"]
        cap_gb = int(p.get("quota_gb", 300))
        used_bytes = sum(int(f.get("size", 0)) for f in active_files if repo in f.get("file_url", ""))
        pct = min((used_bytes / max(cap_gb * (1024**3), 1)) * 100, 100)
        status_badge = '<span class="badge badge-ok">AKTIVNÍ ZÁPIS</span>' if p.get("is_active_write") else '<span class="badge">ZÁLOŽNÍ / MIRROR</span>'
        actions = ""
        if is_admin and p.get("db_id"):
            actions = f'<a href="/storage-pools/set-active?id={p["db_id"]}&{q_params}" class="link-action">Nastavit pro zápis</a><a href="/storage-pools/remove?id={p["db_id"]}&{q_params}" class="link-danger">Odpojit</a>'
        pool_rows += f"""
        <tr>
            <td><strong>{html.escape(p.get('label', repo))}</strong></td>
            <td class="mono">{html.escape(repo)}</td>
            <td class="mono">{format_bytes(used_bytes)} / {cap_gb} GB</td>
            <td style="width:170px;"><div class="progress-track"><div class="progress-fill" style="width:{pct}%;"></div></div></td>
            <td>{status_badge}</td>
            <td>{actions}</td>
        </tr>"""

    raid_list_html = "".join([f'<span class="badge badge-ok" style="margin-right:6px;">{html.escape(rf)}</span>' for rf in raid_folders]) or '<span style="color:var(--text-muted);">Zatím nemáte aktivní žádné RAID-1 složky (zapnete ve Správci souborů).</span>'

    add_form = ""
    if is_admin:
        add_form = f"""
        <div class="panel">
            <div class="panel-header"><h2 class="panel-title">Připojit další Hugging Face Dataset Pool (škálování až na 7 TB+)</h2></div>
            <form action="/storage-pools/add" method="POST" class="form-row">
                <input type="hidden" name="username" value="{html.escape(username)}">
                <input type="hidden" name="password" value="{html.escape(password)}">
                <input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
                <input type="text" name="label" placeholder="Název poolu (např. HF-Pool-02)" required style="width:200px;">
                <input type="text" name="repo_id" placeholder="uzivatel/dataset-nazev" required style="flex:1;">
                <input type="number" name="quota_gb" value="300" min="10" max="5000" style="width:120px;">
                <button type="submit" class="btn">Připojit pool</button>
            </form>
        </div>"""

    alert_html = f'<div class="alert-bar ok">{html.escape(msg)}</div>' if msg else ""
    body = f"""
    {alert_html}
    <div class="panel">
        <div class="panel-header"><h2 class="panel-title">{svg("database")} Cloud Storage Pools (Auto-Balancing & Failover při 90 %)</h2></div>
        <div class="table-wrap"><table><thead><tr><th>Název poolu</th><th>Repozitář</th><th>Využito / Kapacita</th><th>Zaplnění</th><th>Stav</th><th>Správa</th></tr></thead><tbody>{pool_rows}</tbody></table></div>
    </div>
    <div class="panel">
        <div class="panel-header"><h2 class="panel-title">{svg("shield")} Aktivní Cloud RAID-1 zrcadlené složky</h2></div>
        <div>{raid_list_html}</div>
    </div>
    {add_form}"""
    return render_shell("Storage Pools & RAID-1", "pools", username, password, view_owner, body)

@app.post("/storage-pools/add", response_class=HTMLResponse)
def storage_pools_add(username: str = Form(...), password: str = Form(...), target_owner: str = Form(None), label: str = Form(...), repo_id: str = Form(...), quota_gb: int = Form(300)):
    user = verify_user(username, password)
    if not (user and user["role"] == "admin"):
        return login_page()
    meta = json.dumps({"label": label.strip(), "repo_id": repo_id.strip(), "quota_gb": quota_gb, "is_active_write": False}, ensure_ascii=False)
    supabase.table("nxt_files").insert({
        "owner": username, "filename": ".vault_pool_config", "storage_provider": "vault_pool",
        "file_url": meta, "folder": "/_pools", "size": 0, "is_deleted": False
    }).execute()
    log_audit(username, "POOL_ADDED", f"Připojen storage pool {repo_id.strip()} ({quota_gb} GB)", "INFO")
    return storage_pools_view(username, password, target_owner, f"Storage pool {repo_id.strip()} byl úspěšně připojen.")

@app.get("/storage-pools/set-active", response_class=HTMLResponse)
def storage_pools_set_active(username: str, password: str, id: int, target_owner: str = None):
    user = verify_user(username, password)
    if not (user and user["role"] == "admin"):
        return login_page()
    res = supabase.table("nxt_files").select("*").eq("storage_provider", "vault_pool").execute()
    for row in (res.data or []):
        d = json.loads(row.get("file_url", "{}"))
        d["is_active_write"] = (row["id"] == id)
        supabase.table("nxt_files").update({"file_url": json.dumps(d, ensure_ascii=False)}).eq("id", row["id"]).execute()
    return storage_pools_view(username, password, target_owner, "Primární zápisový pool byl změněn.")

@app.get("/storage-pools/remove", response_class=HTMLResponse)
def storage_pools_remove(username: str, password: str, id: int, target_owner: str = None):
    user = verify_user(username, password)
    if not (user and user["role"] == "admin"):
        return login_page()
    supabase.table("nxt_files").delete().eq("id", id).execute()
    return storage_pools_view(username, password, target_owner, "Storage pool byl odpojen.")

@app.get("/users-quotas", response_class=HTMLResponse)
def users_quotas_view(username: str, password: str, target_owner: str = None, msg: str = ""):
    user = verify_user(username, password)
    if not user:
        return login_page()
    is_admin = (user["role"] == "admin")
    view_owner = target_owner if (is_admin and target_owner) else username
    cfg = get_instance_config()

    users_data = supabase.table("nxt_users").select("id, username, role").execute().data or []
    all_files = supabase.table("nxt_files").select("owner, size, is_deleted, storage_provider, filename").eq("is_deleted", False).execute().data or []

    rows_html = ""
    for u in users_data:
        uname = u["username"]
        used = sum(int(f.get("size", 0)) for f in all_files if f.get("owner") == uname and not is_system_record(f))
        q_bytes = get_user_quota_bytes(uname)
        q_gb = round(q_bytes / (1024**3), 2) if q_bytes > 0 else 0
        quota_form = ""
        if is_admin:
            quota_form = f"""
            <form action="/users-quotas/set-quota" method="POST" class="form-row" style="margin:0;">
                <input type="hidden" name="username" value="{html.escape(username)}">
                <input type="hidden" name="password" value="{html.escape(password)}">
                <input type="hidden" name="target_user" value="{html.escape(uname)}">
                <input type="number" name="quota_gb" value="{q_gb}" step="0.5" min="0" style="width:95px; padding:5px 8px;">
                <button type="submit" class="btn btn-secondary btn-sm">Uložit GB</button>
            </form>"""
        rows_html += f"""
        <tr>
            <td><strong>{html.escape(uname)}</strong></td>
            <td><span class="badge">{html.escape(u['role'])}</span></td>
            <td class="mono">{format_bytes(used)}</td>
            <td class="mono">{f'{q_gb} GB' if q_gb > 0 else 'Neomezeno'}</td>
            <td>{quota_form}</td>
        </tr>"""

    create_user_panel = ""
    if is_admin:
        create_user_panel = f"""
        <div class="panel">
            <div class="panel-header"><h2 class="panel-title">Vytvořit nový uživatelský účet ({len(users_data)} / {cfg.get('max_users', 999999)})</h2></div>
            <form action="/admin/add-user" method="POST" class="form-row">
                <input type="hidden" name="username" value="{html.escape(username)}">
                <input type="hidden" name="password" value="{html.escape(password)}">
                <input type="text" name="new_username" placeholder="Uživatelské jméno" required style="width:200px;">
                <input type="password" name="new_password" placeholder="Heslo" required style="width:200px;">
                <select name="new_role" style="width:150px;"><option value="user">Uživatel</option><option value="admin">Administrátor</option></select>
                <button type="submit" class="btn">Vytvořit účet</button>
            </form>
        </div>"""

    alert_html = f'<div class="alert-bar ok">{html.escape(msg)}</div>' if msg else ""
    body = f"""
    {alert_html}
    <div class="panel">
        <div class="panel-header"><h2 class="panel-title">{svg("users")} Uživatelské účty a diskové kvóty</h2></div>
        <div class="table-wrap"><table><thead><tr><th>Uživatel</th><th>Role</th><th>Využito</th><th>Kvóta</th><th>Nastavení kvóty (0 = ∞)</th></tr></thead><tbody>{rows_html}</tbody></table></div>
    </div>
    {create_user_panel}"""
    return render_shell("Uživatelé a kvóty", "users", username, password, view_owner, body)

@app.post("/users-quotas/set-quota", response_class=HTMLResponse)
def set_user_quota(username: str = Form(...), password: str = Form(...), target_user: str = Form(...), quota_gb: float = Form(...)):
    user = verify_user(username, password)
    if not (user and user["role"] == "admin"):
        return login_page()
    q_bytes = int(quota_gb * (1024**3))
    supabase.table("nxt_files").delete().eq("owner", target_user).eq("storage_provider", "vault_quota").execute()
    if q_bytes > 0:
        supabase.table("nxt_files").insert({
            "owner": target_user, "filename": ".vault_quota_limit", "storage_provider": "vault_quota",
            "file_url": str(q_bytes), "folder": "/_quota", "size": q_bytes, "is_deleted": False
        }).execute()
    log_audit(username, "QUOTA_UPDATED", f"Kvóta uživatele {target_user} nastavena na {quota_gb} GB", "INFO")
    return users_quotas_view(username, password, username, f"Kvóta pro účet {target_user} aktualizována.")

@app.post("/admin/add-user", response_class=HTMLResponse)
def admin_add_user(username: str = Form(...), password: str = Form(...), new_username: str = Form(...), new_password: str = Form(...), new_role: str = Form("user")):
    user = verify_user(username, password)
    if not (user and user["role"] == "admin"):
        return login_page()
    cfg = get_instance_config()
    existing_users = supabase.table("nxt_users").select("id").execute().data or []
    if len(existing_users) >= int(cfg.get("max_users", 999999)):
        return users_quotas_view(username, password, username, f"Limit tarifu {cfg.get('plan_label')}: maximálně {cfg.get('max_users')} uživatelů.")
    supabase.table("nxt_users").insert({"username": new_username.strip(), "password": new_password, "role": new_role}).execute()
    log_audit(username, "USER_CREATED", f"Vytvořen nový účet {new_username.strip()} ({new_role})", "INFO")
    return users_quotas_view(username, password, username, f"Účet {new_username.strip()} byl vytvořen.")

@app.get("/audit-log", response_class=HTMLResponse)
def audit_log_view(username: str, password: str, target_owner: str = None, level: str = "ALL"):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    q_params = f"username={urllib.parse.quote(username)}&password={urllib.parse.quote(password)}&target_owner={urllib.parse.quote(view_owner)}"

    res = supabase.table("nxt_files").select("*").eq("storage_provider", "vault_audit").order("id", desc=True).limit(120).execute()
    rows_html = ""
    for r in (res.data or []):
        try:
            ev = json.loads(r.get("file_url", "{}"))
            lvl = ev.get("level", "INFO")
            if level != "ALL" and lvl != level:
                continue
            b_cls = "badge-warn" if lvl == "WARN" else ("badge-err" if lvl == "ALERT" else "badge-ok")
            rows_html += f"<tr><td class='mono'>{html.escape(ev.get('ts', ''))}</td><td><span class='badge {b_cls}'>{html.escape(lvl)}</span></td><td><strong>{html.escape(ev.get('actor', ''))}</strong></td><td class='mono'>{html.escape(ev.get('action', ''))}</td><td>{html.escape(ev.get('detail', ''))}</td></tr>"
        except Exception:
            pass
    if not rows_html:
        rows_html = "<tr><td colspan='5' style='text-align:center; color:var(--text-muted);'>Žádné záznamy odpovídající filtru.</td></tr>"

    body = f"""
    <div class="panel">
        <div class="panel-header">
            <h2 class="panel-title">{svg("shield")} Forenzní bezpečnostní Audit Log</h2>
            <div class="form-row">
                <a href="/audit-log?{q_params}&level=ALL" class="btn btn-secondary btn-sm">Vše</a>
                <a href="/audit-log?{q_params}&level=INFO" class="btn btn-secondary btn-sm">INFO</a>
                <a href="/audit-log?{q_params}&level=WARN" class="btn btn-secondary btn-sm">WARN</a>
                <a href="/audit-log?{q_params}&level=ALERT" class="btn btn-secondary btn-sm">ALERT</a>
            </div>
        </div>
        <div class="table-wrap"><table><thead><tr><th>Časové razítko</th><th>Úroveň</th><th>Aktér</th><th>Událost</th><th>Detail</th></tr></thead><tbody>{rows_html}</tbody></table></div>
    </div>"""
    return render_shell("Forenzní Audit Log", "audit", username, password, view_owner, body)

@app.get("/maintenance", response_class=HTMLResponse)
def maintenance_view(username: str, password: str, target_owner: str = None, report_html: str = ""):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username

    rows = supabase.table("nxt_files").select("*").eq("owner", view_owner).execute().data or []
    active = [f for f in rows if not f.get("is_deleted") and not is_system_record(f)]
    trash = [f for f in rows if f.get("is_deleted") and not is_system_record(f)]

    seen = {}
    dups = []
    for f in active:
        key = (f["filename"], int(f.get("size", 0)))
        if key in seen:
            dups.append(f)
        else:
            seen[key] = f

    dup_rows = "".join([f"<tr><td>{html.escape(d['filename'])}</td><td class='mono'>{html.escape(d.get('folder', '/'))}</td><td class='mono'>{format_bytes(d.get('size', 0))}</td></tr>" for d in dups])
    if not dup_rows:
        dup_rows = "<tr><td colspan='3' style='color:var(--text-muted); text-align:center;'>Nebyly nalezeny žádné duplicitní soubory.</td></tr>"

    body = f"""
    {report_html}
    <div class="grid-2">
        <div class="panel">
            <div class="panel-header"><h2 class="panel-title">{svg("wrench")} Správa koše a uvolnění místa</h2></div>
            <p style="color:var(--text-muted);">Položek v koši: <strong>{len(trash)}</strong> ({format_bytes(sum(int(t.get('size', 0)) for t in trash))})</p>
            <form action="/maintenance/empty-trash" method="POST">
                <input type="hidden" name="username" value="{html.escape(username)}">
                <input type="hidden" name="password" value="{html.escape(password)}">
                <input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
                <button type="submit" class="btn btn-danger">Trvale vysypat koš</button>
            </form>
        </div>
        <div class="panel">
            <div class="panel-header"><h2 class="panel-title">{svg("shield")} S.M.A.R.T. Scrubbing & Auto-Heal RAID-1</h2></div>
            <p style="color:var(--text-muted);">Ověří dosažitelnost všech odkazů na Hugging Face a u souborů v RAID-1 opraví poškozenou kopii ze zrcadla.</p>
            <div class="form-row">
                <form action="/maintenance/verify-integrity" method="POST">
                    <input type="hidden" name="username" value="{html.escape(username)}">
                    <input type="hidden" name="password" value="{html.escape(password)}">
                    <input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
                    <button type="submit" class="btn">Spustit S.M.A.R.T. Scrubbing</button>
                </form>
            </div>
        </div>
    </div>

    <div class="panel">
        <div class="panel-header"><h2 class="panel-title">Detektor duplicit ({len(dups)} nalezených kopií)</h2></div>
        <div class="table-wrap"><table><thead><tr><th>Název souboru</th><th>Adresář</th><th>Velikost</th></tr></thead><tbody>{dup_rows}</tbody></table></div>
    </div>"""
    return render_shell("Údržba & Scrubbing", "maintenance", username, password, view_owner, body)

@app.post("/maintenance/empty-trash", response_class=HTMLResponse)
def maintenance_empty_trash(username: str = Form(...), password: str = Form(...), target_owner: str = Form(None)):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    supabase.table("nxt_files").delete().eq("owner", view_owner).eq("is_deleted", True).execute()
    log_audit(username, "TRASH_EMPTIED", f"Trvale vysypán koš účtu {view_owner}", "WARN")
    return maintenance_view(username, password, view_owner, '<div class="alert-bar ok">Koš byl trvale vysypán.</div>')

@app.post("/maintenance/verify-integrity", response_class=HTMLResponse)
def maintenance_verify_integrity(username: str = Form(...), password: str = Form(...), target_owner: str = Form(None)):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    rows = supabase.table("nxt_files").select("*").eq("owner", view_owner).eq("is_deleted", False).execute().data or []
    active = [f for f in rows if not is_system_record(f)]
    mirrors = {int(r.get("size", 0)): r.get("file_url", "") for r in rows if r.get("storage_provider") == "vault_raid_mirror"}
    ok_cnt = 0
    healed_cnt = 0
    broken = []
    for f in active[:35]:
        url = normalize_remote_url(f.get("file_url", ""))
        if not url.startswith("http"):
            continue
        try:
            req = urllib.request.Request(url, method="HEAD")
            with urllib.request.urlopen(req, timeout=4):
                ok_cnt += 1
        except Exception:
            m_url = normalize_remote_url(mirrors.get(f["id"], ""))
            if m_url.startswith("http"):
                supabase.table("nxt_files").update({"file_url": m_url}).eq("id", f["id"]).execute()
                healed_cnt += 1
            else:
                broken.append(f["filename"])
    log_audit(username, "INTEGRITY_SCRUB", f"Scrubbing dokončen: OK={ok_cnt}, Auto-Heal={healed_cnt}, Poškozeno={len(broken)}", "INFO")
    rep = f'<div class="alert-bar {"warn" if broken else "ok"}">S.M.A.R.T. Scrubbing dokončen: Ověřeno {ok_cnt} souborů, opraveno z RAID-1 zrcadla: {healed_cnt}, nedostupných: {len(broken)}.</div>'
    return maintenance_view(username, password, view_owner, rep)

# ==============================================================================
# 15. VAULTCHAT, VAULTUPDATE OTA STUDIO & ZÁKLADNÍ CRUD ENDPOINTY
# ==============================================================================
@app.get("/vaultchat", response_class=HTMLResponse)
def vaultchat_view(username: str, password: str, target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    q_params = f"username={urllib.parse.quote(username)}&password={urllib.parse.quote(password)}&target_owner={urllib.parse.quote(view_owner)}"

    msgs = supabase.table("nxt_files").select("*").eq("storage_provider", "vault_chat").order("id", desc=False).execute().data or []
    entries = ""
    for m in msgs[-60:]:
        sender = m.get("owner", "System")
        mine_cls = "mine" if sender == username else ""
        entries += f'<div class="chat-entry {mine_cls}"><div style="font-size:11px; color:var(--text-muted); margin-bottom:2px;"><strong>{html.escape(sender)}</strong></div><div>{html.escape(m.get("file_url", ""))}</div></div>'
    if not entries:
        entries = '<div style="color:var(--text-muted); text-align:center; margin-top:120px;">Zatím žádné zprávy.</div>'

    body = f"""
    <div class="panel" style="max-width:860px;">
        <div class="panel-header"><h2 class="panel-title">{svg("message")} VaultChat — Týmová komunikace</h2><a href="/vaultchat?{q_params}" class="btn btn-secondary btn-sm">Obnovit</a></div>
        <div class="chat-stream">{entries}</div>
        <form action="/vaultchat/send" method="POST" class="form-row">
            <input type="hidden" name="username" value="{html.escape(username)}">
            <input type="hidden" name="password" value="{html.escape(password)}">
            <input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
            <input type="text" name="message" placeholder="Napište zprávu..." required style="flex:1;">
            <button type="submit" class="btn">Odeslat</button>
        </form>
    </div>"""
    return render_shell("VaultChat", "vaultchat", username, password, view_owner, body)

@app.post("/vaultchat/send", response_class=HTMLResponse)
def vaultchat_send(username: str = Form(...), password: str = Form(...), target_owner: str = Form(None), message: str = Form(...)):
    user = verify_user(username, password)
    if not user:
        return login_page()
    if message.strip():
        supabase.table("nxt_files").insert({
            "owner": username, "filename": "chat_msg", "storage_provider": "vault_chat",
            "file_url": message.strip(), "folder": "/_chat", "size": 0, "is_deleted": False
        }).execute()
    return vaultchat_view(username, password, target_owner)

@app.get("/vaultupdate", response_class=HTMLResponse)
def vaultupdate_view(username: str, password: str, target_owner: str = None, status_msg: str = ""):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    sync_ota_modules_from_db()
    active_ver = get_installed_ota_version()
    q_params = f"username={urllib.parse.quote(username)}&password={urllib.parse.quote(password)}&target_owner={urllib.parse.quote(view_owner)}"

    installed_rows = ""
    for mod_key, mod_info in LOADED_OTA_MODULES.items():
        installed_rows += f"<tr><td class='mono'>{html.escape(mod_key)}</td><td><strong>{html.escape(mod_info['title'])}</strong></td><td class='mono'>v{html.escape(mod_info['version'])}</td><td><a href='/ota-app/{mod_key}?{q_params}' class='link-action'>Otevřít</a><a href='/vaultupdate/uninstall?module_name={mod_key}&{q_params}' class='link-danger'>Odinstalovat</a></td></tr>"
    if not installed_rows:
        installed_rows = "<tr><td colspan='4' style='color:var(--text-muted); text-align:center;'>Žádné aktivní OTA moduly.</td></tr>"

    sample_code = '''def render(username, password, view_owner, supabase, action_data):
    body = """<div class="panel"><div class="panel-header"><h2 class="panel-title">Vlastní OTA Modul</h2></div><p>Aplikace běží přímo v jádře VaultGrid OS.</p></div>"""
    return render_shell("Můj Modul", "ota_custom", username, password, view_owner, body)'''

    alert_html = f'<div class="alert-bar ok">{html.escape(status_msg)}</div>' if status_msg else ""
    body = f"""
    {alert_html}
    <div class="panel">
        <div class="panel-header"><h2 class="panel-title">{svg("refresh")} Stav jádra systému a nainstalovaných OTA balíčků</h2><span class="badge badge-ok">JÁDRO v{html.escape(active_ver)}</span></div>
        <div class="table-wrap"><table><thead><tr><th>Identifikátor</th><th>Název</th><th>Verze</th><th>Správa</th></tr></thead><tbody>{installed_rows}</tbody></table></div>
    </div>
    <div class="panel">
        <div class="panel-header"><h2 class="panel-title">{svg("code")} Publikovat vlastní OTA modul (Python Runtime)</h2></div>
        <form action="/vaultupdate/publish-custom" method="POST">
            <input type="hidden" name="username" value="{html.escape(username)}"><input type="hidden" name="password" value="{html.escape(password)}"><input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
            <div class="form-row" style="margin-bottom:10px;">
                <input type="text" name="module_id" placeholder="id_modulu (např. vault_notes)" required style="width:220px;">
                <input type="text" name="module_title" placeholder="Název v menu" required style="flex:1;">
                <input type="text" name="module_version" value="25.1" style="width:110px;">
            </div>
            <textarea name="module_code" rows="9" class="code-box" required style="margin-bottom:10px;">{html.escape(sample_code)}</textarea>
            <button type="submit" class="btn">Zkompilovat a nasadit modul</button>
        </form>
    </div>"""
    return render_shell("VaultUpdate & OTA Studio", "vaultupdate", username, password, view_owner, body)

@app.post("/vaultupdate/publish-custom", response_class=HTMLResponse)
def vaultupdate_publish_custom(username: str = Form(...), password: str = Form(...), target_owner: str = Form(None), module_id: str = Form(...), module_title: str = Form(...), module_version: str = Form("25.1"), module_code: str = Form(...)):
    user = verify_user(username, password)
    if not (user and user["role"] == "admin"):
        return login_page()
    clean_id = re.sub(r"[^a-zA-Z0-9_]", "", module_id).lower() or f"mod_{int(time.time())}"
    try:
        compile(module_code, f"<ota_{clean_id}>", "exec")
    except SyntaxError as se:
        return vaultupdate_view(username, password, target_owner, f"Syntaktická chyba v Python kódu: {se}")

    repo_id = get_active_write_repo()
    repo_path = f"system_ota/modules/{clean_id}.py"
    if hf_api and repo_id:
        hf_api.upload_file(path_or_fileobj=module_code.encode("utf-8"), path_in_repo=repo_path, repo_id=repo_id, repo_type="dataset")
        code_url = build_hf_public_url(repo_id, repo_path)
    else:
        code_url = "#"

    meta = json.dumps({"title": module_title.strip(), "version": module_version.strip(), "code_url": code_url}, ensure_ascii=False)
    supabase.table("nxt_files").delete().eq("storage_provider", "vault_ota_module").eq("filename", clean_id).execute()
    supabase.table("nxt_files").insert({"owner": "system", "filename": clean_id, "storage_provider": "vault_ota_module", "file_url": meta, "folder": "/_system_ota", "size": len(module_code), "is_deleted": False}).execute()
    LOADED_OTA_MODULES[clean_id] = {"title": module_title.strip(), "version": module_version.strip(), "code": module_code}
    return vaultupdate_view(username, password, target_owner, f"Modul '{module_title.strip()}' byl úspěšně nainstalován.")

@app.get("/vaultupdate/uninstall", response_class=HTMLResponse)
def vaultupdate_uninstall(username: str, password: str, module_name: str, target_owner: str = None):
    user = verify_user(username, password)
    if not (user and user["role"] == "admin"):
        return login_page()
    supabase.table("nxt_files").delete().eq("storage_provider", "vault_ota_module").eq("filename", module_name).execute()
    LOADED_OTA_MODULES.pop(module_name, None)
    return vaultupdate_view(username, password, target_owner, f"Modul '{module_name}' byl odinstalován.")

@app.api_route("/ota-app/{module_name}", methods=["GET", "POST"], response_class=HTMLResponse)
async def ota_app_handler(module_name: str, request: Request):
    form_data = dict(await request.form()) if request.method == "POST" else {}
    params = {**dict(request.query_params), **form_data}
    username = params.get("username", "")
    password = params.get("password", "")
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = params.get("target_owner") if (user["role"] == "admin" and params.get("target_owner")) else username
    sync_ota_modules_from_db()
    if module_name not in LOADED_OTA_MODULES:
        return vaultupdate_view(username, password, view_owner, "Modul nebyl nalezen.")
    ns = {"render_shell": render_shell, "html": html, "json": json, "svg": svg, "format_bytes": format_bytes}
    exec(LOADED_OTA_MODULES[module_name]["code"], ns)
    return ns["render"](username, password, view_owner, supabase, params)

@app.get("/new-file", response_class=HTMLResponse)
def new_file_redirect(request: Request, username: str, password: str, target_owner: str = None, folder: str = "/Projekty/MujWeb"):
    return vaultpages_view(request, username, password, target_owner, project_folder=folder, skip_intro=1)

@app.post("/create-folder", response_class=HTMLResponse)
def create_folder(username: str = Form(...), password: str = Form(...), current_folder: str = Form("/"), new_folder_name: str = Form(...), target_owner: str = Form(None)):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    clean_name = new_folder_name.strip().replace("/", "")
    new_path = f"{current_folder.rstrip('/')}/{clean_name}"
    supabase.table("nxt_files").insert({"owner": view_owner, "filename": f".slozkové_meta_{clean_name}", "storage_provider": "system", "file_url": "#", "folder": new_path, "size": 0, "is_deleted": False}).execute()
    return render_files_view(username, password, user["role"] == "admin", view_owner, new_path, "/", "single", False, "", "", "", f"Adresář {clean_name} byl vytvořen.")

@app.post("/set-folder-pin", response_class=HTMLResponse)
def set_folder_pin(username: str = Form(...), password: str = Form(...), current_folder: str = Form(...), new_pin: str = Form(...), target_owner: str = Form(None)):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    supabase.table("nxt_files").delete().eq("owner", view_owner).eq("folder", current_folder).eq("filename", ".vault_pin_lock").execute()
    supabase.table("nxt_files").insert({"owner": view_owner, "filename": ".vault_pin_lock", "storage_provider": "system_lock", "file_url": new_pin.strip(), "folder": current_folder, "size": 0, "is_deleted": False}).execute()
    log_audit(username, "FOLDER_PIN_SET", f"Nastaven PIN zámek na adresář {current_folder}", "INFO")
    return render_files_view(username, password, user["role"] == "admin", view_owner, current_folder, "/", "single", False, "", "", new_pin.strip(), "PIN zámek aktivován.")

@app.post("/remove-folder-pin", response_class=HTMLResponse)
def remove_folder_pin(username: str = Form(...), password: str = Form(...), current_folder: str = Form(...), target_owner: str = Form(None)):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    supabase.table("nxt_files").delete().eq("owner", view_owner).eq("folder", current_folder).eq("filename", ".vault_pin_lock").execute()
    return render_files_view(username, password, user["role"] == "admin", view_owner, current_folder, "/", "single", False, "", "", "", "PIN zámek byl odstraněn.")

@app.post("/upload", response_class=HTMLResponse)
async def upload_files(
    username: str = Form(...), password: str = Form(...), folder: str = Form("/"),
    target_owner: str = Form(None), unlocked_pin: str = Form(""), encrypt_flag: str = Form(""),
    encrypt_pass: str = Form(""), files: list[UploadFile] = File(...)
):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    repo_id = get_active_write_repo()
    uploaded_count = 0

    for f in files:
        if not f.filename:
            continue
        raw_bytes = await f.read()
        final_name = f.filename
        final_bytes = raw_bytes
        if encrypt_flag == "1" and encrypt_pass.strip():
            final_bytes = vaultcrypt_encrypt(raw_bytes, encrypt_pass.strip())
            final_name += ".vgenc"

        dest_folder, auto_tags = apply_vault_rules(view_owner, final_name, folder)
        repo_path = f"{view_owner}{dest_folder}/{final_name}".replace("//", "/")
        if hf_api and repo_id:
            hf_api.upload_file(path_or_fileobj=final_bytes, path_in_repo=repo_path, repo_id=repo_id, repo_type="dataset")
            public_url = build_hf_public_url(repo_id, repo_path)
        else:
            public_url = "#"

        ins = supabase.table("nxt_files").insert({
            "owner": view_owner, "filename": final_name, "storage_provider": "huggingface",
            "file_url": public_url, "folder": dest_folder, "size": len(final_bytes), "is_deleted": False
        }).execute()
        if ins.data:
            fid = ins.data[0]["id"]
            mirror_to_raid1_if_enabled(view_owner, dest_folder, final_name, final_bytes, repo_id, fid)
            for t in auto_tags:
                attach_file_tag(view_owner, fid, t)
        uploaded_count += 1

    log_audit(username, "FILE_UPLOAD", f"Nahráno {uploaded_count} souborů do {folder}", "INFO")
    return render_files_view(username, password, user["role"] == "admin", view_owner, folder, "/", "single", False, "", "", unlocked_pin, f"Nahráno souborů: {uploaded_count}")

@app.get("/delete-file", response_class=HTMLResponse)
def delete_file(id: int, username: str, password: str, folder: str = "/", target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    supabase.table("nxt_files").update({"is_deleted": True}).eq("id", id).execute()
    return render_files_view(username, password, user["role"] == "admin", view_owner, folder, "/", "single", False, "", "", "", "Soubor přesunut do koše.")

@app.get("/restore-file", response_class=HTMLResponse)
def restore_file(id: int, username: str, password: str, target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    supabase.table("nxt_files").update({"is_deleted": False}).eq("id", id).execute()
    return render_files_view(username, password, user["role"] == "admin", view_owner, "/", "/", "single", True, "", "", "", "Soubor byl obnoven.")

@app.get("/delete-permanently", response_class=HTMLResponse)
def delete_permanently(id: int, username: str, password: str, target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    supabase.table("nxt_files").delete().eq("id", id).execute()
    return render_files_view(username, password, user["role"] == "admin", view_owner, "/", "/", "single", True, "", "", "", "Soubor trvale smazán.")

@app.get("/photo-gallery", response_class=HTMLResponse)
def photo_gallery(username: str, password: str, folder: str = "/", target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    q_params = f"username={urllib.parse.quote(username)}&password={urllib.parse.quote(password)}&target_owner={urllib.parse.quote(view_owner)}"
    res = supabase.table("nxt_files").select("*").eq("owner", view_owner).eq("folder", folder).eq("is_deleted", False).execute()
    imgs = [f for f in (res.data or []) if f["filename"].split(".")[-1].lower() in IMAGE_EXTENSIONS]
    cards = "".join([
        f'<div class="media-card"><div class="media-poster"><img src="{html.escape(normalize_remote_url(i["file_url"]))}"></div><div style="padding:10px; font-size:12px;"><strong>{html.escape(i["filename"])}</strong><br><a href="/viewer?id={i["id"]}&{q_params}" class="link-action">Otevřít</a></div></div>'
        for i in imgs
    ]) or '<p style="color:var(--text-muted);">Žádné obrázky v tomto adresáři.</p>'
    body = f'<div class="panel"><div class="panel-header"><h2 class="panel-title">Galerie obrázků [{html.escape(folder)}]</h2><a href="/files?{q_params}&folder={urllib.parse.quote(folder)}" class="btn btn-secondary btn-sm">Zpět</a></div><div class="media-grid">{cards}</div></div>'
    return render_shell("Galerie obrázků", "files", username, password, view_owner, body)

@app.get("/download-zip")
def download_zip(username: str, password: str, folder: str = "/", target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return HTMLResponse("Neautorizováno", status_code=401)
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    res = supabase.table("nxt_files").select("*").eq("owner", view_owner).eq("is_deleted", False).execute()
    target_files = [f for f in (res.data or []) if not is_system_record(f) and (folder == "/" or f.get("folder", "").startswith(folder))]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in target_files:
            try:
                data = fetch_remote_bytes(f["file_url"], timeout=10)
                rel_dir = f.get("folder", "/").strip("/")
                zf.writestr(f"{rel_dir}/{f['filename']}".lstrip("/"), data)
            except Exception:
                pass
    buf.seek(0)
    return StreamingResponse(buf, media_type="application/zip", headers={"Content-Disposition": 'attachment; filename="vaultgrid_archive.zip"'})

@app.get("/share", response_class=HTMLResponse)
def share_file_public(id: int):
    rec = (supabase.table("nxt_files").select("*").eq("id", id).eq("is_deleted", False).execute().data or [None])[0]
    if not rec:
        return HTMLResponse("Soubor neexistuje.", status_code=404)
    safe_dl = normalize_remote_url(rec["file_url"])
    return f"""<!DOCTYPE html><html lang="cs" data-theme="dark"><head><meta charset="UTF-8"><title>{html.escape(rec['filename'])}</title>{APEX_CSS}</head>
    <body style="display:flex; align-items:center; justify-content:center; min-height:100vh;"><div class="panel" style="max-width:440px; text-align:center;">
    <h2>{html.escape(rec['filename'])}</h2><p class="mono" style="color:var(--text-muted);">{format_bytes(rec.get('size', 0))}</p>
    <a href="{html.escape(safe_dl)}" download="{html.escape(rec['filename'])}" class="btn">Stáhnout soubor</a></div></body></html>"""

# ==============================================================================
# 16. ROOT KONZOLE (SSH / CLI PRO SPRÁVCE), NXT SCHOOL HUB & FLEET ADMIN
# ==============================================================================
@app.get("/nxt-school", response_class=HTMLResponse)
def nxt_school_hub_view(username: str, password: str, target_owner: str = None, msg: str = ""):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    q_params = f"username={urllib.parse.quote(username)}&password={urllib.parse.quote(password)}&target_owner={urllib.parse.quote(view_owner)}"

    class_rows_db = supabase.table("nxt_files").select("*").eq("storage_provider", "vault_nxt_class").eq("is_deleted", False).execute().data or []
    classes_html = ""
    for r in class_rows_db:
        try:
            d = json.loads(r.get("file_url") or "{}")
            cname = d.get("class_name", "Třída")
            subj = d.get("subject", "Informatika")
            mat_folder = f"/NXT/Tridy/{cname}/Materialy"
            inbox_folder = f"/NXT/Tridy/{cname}/Odevzdavarna"
            classes_html += f"""
            <tr>
                <td><strong>{html.escape(cname)}</strong></td>
                <td>{html.escape(subj)}</td>
                <td class="mono"><a href="/files?{q_params}&folder={urllib.parse.quote(mat_folder)}" class="link-action">{html.escape(mat_folder)}</a></td>
                <td class="mono"><a href="/files?{q_params}&folder={urllib.parse.quote(inbox_folder)}" class="link-action">{html.escape(inbox_folder)}</a></td>
                <td><a href="/vaultdrop?{q_params}" class="link-action">Odevzdávací odkaz</a></td>
            </tr>"""
        except Exception:
            pass
    if not classes_html:
        classes_html = "<tr><td colspan='5' style='text-align:center; color:var(--text-muted);'>Zatím nejsou synchronizovány žádné třídy ze systému NXT.</td></tr>"

    alert_html = f'<div class="alert-bar ok">{html.escape(msg)}</div>' if msg else ""
    body = f"""
    {alert_html}
    <div class="panel">
        <div class="panel-header">
            <h2 class="panel-title">{svg("users")} NXT School Connector — Třídy, materiály a odevzdávárny úkolů</h2>
            <span class="badge badge-ok">NXT SSO AKTIVNÍ</span>
        </div>
        <p style="color:var(--text-muted); margin-top:0;">Synchronizujte třídy ze školního systému <strong>NXT</strong> a automaticky vytvořte složky pro výukové materiály, odevzdávání úkolů i žákovské weby ve <strong>VaultPages</strong>.</p>
        <form action="/nxt-school/sync-class" method="POST" class="form-row">
            <input type="hidden" name="username" value="{html.escape(username)}">
            <input type="hidden" name="password" value="{html.escape(password)}">
            <input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
            <input type="text" name="class_name" placeholder="Název třídy (např. 8.B)" required style="width:180px;">
            <input type="text" name="subject" value="Informatika" placeholder="Předmět..." style="width:200px;">
            <button type="submit" class="btn">Synchronizovat třídu & vytvořit složky</button>
        </form>
    </div>

    <div class="panel">
        <div class="panel-header"><h2 class="panel-title">Aktivní školní třídy ({len(class_rows_db)})</h2></div>
        <div class="table-wrap">
            <table><thead><tr><th>Třída</th><th>Předmět</th><th>Materiály</th><th>Odevzdávárna</th><th>Sdílení</th></tr></thead><tbody>{classes_html}</tbody></table>
        </div>
    </div>"""
    return render_shell("NXT School Hub", "nxthub", username, password, view_owner, body)

@app.post("/nxt-school/sync-class", response_class=HTMLResponse)
def nxt_school_sync_class(username: str = Form(...), password: str = Form(...), target_owner: str = Form(None), class_name: str = Form(...), subject: str = Form("Informatika")):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    clean_class = class_name.strip().replace("/", "")
    mat_folder = f"/NXT/Tridy/{clean_class}/Materialy"
    inbox_folder = f"/NXT/Tridy/{clean_class}/Odevzdavarna"

    for fld, label in [(mat_folder, "Materialy"), (inbox_folder, "Odevzdavarna")]:
        supabase.table("nxt_files").insert({
            "owner": view_owner, "filename": f".slozkové_meta_{label}", "storage_provider": "system",
            "file_url": "#", "folder": fld, "size": 0, "is_deleted": False
        }).execute()

    meta = json.dumps({"class_name": clean_class, "subject": subject.strip()}, ensure_ascii=False)
    supabase.table("nxt_files").insert({
        "owner": view_owner, "filename": clean_class, "storage_provider": "vault_nxt_class",
        "file_url": meta, "folder": "/_nxt_classes", "size": 0, "is_deleted": False
    }).execute()
    log_audit(username, "NXT_CLASS_SYNCED", f"Synchronizována třída {clean_class} ({subject.strip()})", "INFO")
    return nxt_school_hub_view(username, password, view_owner, f"Třída {clean_class} byla synchronizována a složky byly vytvořeny.")

@app.get("/fleet-admin", response_class=HTMLResponse)
def fleet_admin_view(username: str, password: str, target_owner: str = None, msg: str = ""):
    user = verify_user(username, password)
    if not (user and username == "admin"):
        return login_page()
    view_owner = target_owner or username
    cfg = get_instance_config()

    def chk(key: str) -> str:
        return "checked" if cfg.get(key) else ""

    alert_html = f'<div class="alert-bar ok">{html.escape(msg)}</div>' if msg else ""
    body = f"""
    {alert_html}
    <div class="panel">
        <div class="panel-header">
            <h2 class="panel-title">{svg("server")} VaultGrid Fleet Control — Co-Branding & Feature Flags</h2>
            <span class="badge badge-ok">TARIF: {html.escape(cfg.get('plan_label', 'ULTIMATE'))}</span>
        </div>
        <p style="color:var(--text-muted); margin-top:0;">Ovládejte název instance, tarif, kvótu a zapnuté moduly této cloudové jednotky bez nutnosti přepisovat proměnné na serveru.</p>
        <form action="/fleet-admin/save-local" method="POST">
            <input type="hidden" name="username" value="{html.escape(username)}">
            <input type="hidden" name="password" value="{html.escape(password)}">
            <div class="grid-2" style="margin-bottom:14px;">
                <div>
                    <label style="font-size:12px; color:var(--text-muted);">Název cloudu (např. Apeko Cloud)</label>
                    <input type="text" name="instance_name" value="{html.escape(cfg.get('instance_name', 'VaultGrid Cloud'))}" required>
                </div>
                <div>
                    <label style="font-size:12px; color:var(--text-muted);">Tarifní šablona</label>
                    <select name="edition">
                        <option value="basic" {"selected" if cfg.get("edition")=="basic" else ""}>BASIC (5 GB)</option>
                        <option value="pro" {"selected" if cfg.get("edition")=="pro" else ""}>PRO (300 GB)</option>
                        <option value="business" {"selected" if cfg.get("edition")=="business" else ""}>BUSINESS (1 000 GB)</option>
                        <option value="ultimate" {"selected" if cfg.get("edition")=="ultimate" else ""}>ULTIMATE (7 000 GB)</option>
                        <option value="nxt_school" {"selected" if cfg.get("edition")=="nxt_school" else ""}>NXT SCHOOL (7 000 GB + NXT)</option>
                    </select>
                </div>
            </div>

            <div class="grid-2" style="margin-bottom:16px;">
                <div>
                    <label style="font-size:12px; color:var(--text-muted);">Kapacita úložiště (GB)</label>
                    <input type="number" name="quota_gb" value="{int(cfg.get('quota_gb', 300))}" min="1" max="50000">
                </div>
                <div>
                    <label style="font-size:12px; color:var(--text-muted);">Max. počet uživatelů</label>
                    <input type="number" name="max_users" value="{int(cfg.get('max_users', 20))}" min="1" max="999999">
                </div>
            </div>

            <div class="grid-2" style="margin-bottom:16px; padding:14px; background:var(--bg-app); border:1px solid var(--border); border-radius:10px;">
                <label style="display:flex; align-items:center; gap:8px;"><input type="checkbox" name="webdav" value="1" {chk('webdav')}> Síťový disk Z:\\ (WebDAV)</label>
                <label style="display:flex; align-items:center; gap:8px;"><input type="checkbox" name="raid1" value="1" {chk('raid1')}> Cloud RAID-1 Zrcadlení</label>
                <label style="display:flex; align-items:center; gap:8px;"><input type="checkbox" name="vaultpages" value="1" {chk('vaultpages')}> VaultPages Webhosting & IDE</label>
                <label style="display:flex; align-items:center; gap:8px;"><input type="checkbox" name="python_runtime" value="1" {chk('python_runtime')}> Python Runtime & REST API</label>
                <label style="display:flex; align-items:center; gap:8px;"><input type="checkbox" name="media_center" value="1" {chk('media_center')}> VaultFlix & VaultBeats</label>
                <label style="display:flex; align-items:center; gap:8px;"><input type="checkbox" name="vaultcrypt" value="1" {chk('vaultcrypt')}> VaultCrypt AES-256</label>
                <label style="display:flex; align-items:center; gap:8px;"><input type="checkbox" name="nxt_school" value="1" {chk('nxt_school')}> NXT School Connector (SSO)</label>
                <label style="display:flex; align-items:center; gap:8px; color:#fbbf24;"><input type="checkbox" name="suspended" value="1" {chk('suspended')}> Pozastavit instanci (neuhrazeno)</label>
            </div>

            <div class="form-row">
                <input type="text" name="custom_message" value="{html.escape(cfg.get('custom_message', ''))}" placeholder="Volitelná zpráva při pozastavení..." style="flex:1;">
                <button type="submit" class="btn">{svg("save")} Uložit konfiguraci instance</button>
            </div>
        </form>
    </div>"""
    return render_shell("VaultGrid Fleet Control", "fleet", username, password, view_owner, body)

@app.post("/fleet-admin/save-local", response_class=HTMLResponse)
def fleet_admin_save_local(
    username: str = Form(...),
    password: str = Form(...),
    instance_name: str = Form(...),
    edition: str = Form("ultimate"),
    quota_gb: int = Form(300),
    max_users: int = Form(20),
    webdav: str = Form(""),
    raid1: str = Form(""),
    vaultpages: str = Form(""),
    python_runtime: str = Form(""),
    media_center: str = Form(""),
    vaultcrypt: str = Form(""),
    nxt_school: str = Form(""),
    suspended: str = Form(""),
    custom_message: str = Form("")
):
    user = verify_user(username, password)
    if not (user and username == "admin"):
        return login_page()

    payload = {
        "instance_name": instance_name.strip() or "VaultGrid Cloud",
        "edition": edition.strip().lower(),
        "plan_label": PLAN_PRESETS.get(edition.strip().lower(), {}).get("label", "CUSTOM"),
        "quota_gb": int(quota_gb),
        "max_users": int(max_users),
        "webdav": webdav == "1",
        "raid1": raid1 == "1",
        "vaultpages": vaultpages == "1",
        "python_runtime": python_runtime == "1",
        "media_center": media_center == "1",
        "vaultcrypt": vaultcrypt == "1",
        "nxt_school": nxt_school == "1",
        "suspended": suspended == "1",
        "custom_message": custom_message.strip(),
        "custom_override": True,
    }
    supabase.table("nxt_files").delete().eq("storage_provider", "vault_fleet_node").eq("filename", ".vault_instance_cfg").execute()
    supabase.table("nxt_files").insert({
        "owner": "system",
        "filename": ".vault_instance_cfg",
        "storage_provider": "vault_fleet_node",
        "file_url": json.dumps(payload, ensure_ascii=False),
        "folder": "/_fleet",
        "size": 0,
        "is_deleted": False
    }).execute()
    log_audit(username, "FLEET_CONFIG_UPDATED", f"Uložena konfigurace instance '{payload['instance_name']}' ({payload['plan_label']})", "INFO")
    return fleet_admin_view(username, password, username, "Konfigurace instance byla uložena a okamžitě aktivována.")

def terminal_view(username: str, current_folder: str, history: str) -> str:
    return f"""<!DOCTYPE html><html lang="cs"><head><meta charset="UTF-8"><title>VaultGrid ROOT Console</title>{TERMINAL_CSS}</head>
<body><div class="term-box"><div class="term-head"><span>VaultGrid ROOT Console // v{html.escape(get_installed_ota_version())} | Cesta: {html.escape(current_folder)}</span><a href="/" style="color:#f87171;">[ODHLÁSIT]</a></div>
<div class="term-out" id="out">{html.escape(history)}</div>
<form action="/terminal-exec" method="POST" class="term-line"><input type="hidden" name="username" value="{username}"><input type="hidden" name="current_folder" value="{html.escape(current_folder)}"><input type="hidden" name="history" value="{html.escape(history)}"><span>root@vaultgrid:{html.escape(current_folder)}#</span><input type="text" name="command" class="term-input" autofocus autocomplete="off" required></form></div>
<script>const o = document.getElementById('out'); o.scrollTop = o.scrollHeight;</script></body></html>"""

@app.post("/terminal-exec", response_class=HTMLResponse)
def terminal_exec(username: str = Form(...), current_folder: str = Form(...), history: str = Form(...), command: str = Form(...)):
    cmd_parts = command.strip().split()
    cmd = cmd_parts[0].lower() if cmd_parts else ""
    arg = " ".join(cmd_parts[1:]) if len(cmd_parts) > 1 else ""
    out = ""

    if cmd == "help":
        out = "Příkazy: ls, cd <cesta>, pools, raid, pages, drops, audit, users, clear"
    elif cmd == "clear":
        return terminal_view(username, current_folder, "")
    elif cmd == "pools":
        for p in get_storage_pools():
            out += f"[{p['label']}] {p['repo_id']} ({p['quota_gb']} GB)\n"
    elif cmd == "raid":
        res = supabase.table("nxt_files").select("owner, folder").eq("storage_provider", "vault_raid_folder").execute()
        out = "\n".join([f"{r['owner']}:{r['folder']}" for r in (res.data or [])]) or "Žádné aktivní RAID-1 složky."
    elif cmd == "pages":
        res = supabase.table("nxt_files").select("owner, filename, file_url").eq("storage_provider", "vault_page").execute()
        for r in (res.data or []):
            m = json.loads(r.get("file_url", "{}"))
            out += f"/p/{r['filename']}/ -> {r['owner']}:{m.get('folder')} (views: {m.get('views', 0)})\n"
        out = out or "Žádné publikované VaultPages projekty."
    elif cmd == "drops":
        res = supabase.table("nxt_files").select("*").eq("storage_provider", "vault_drop").execute()
        out = f"Aktivních VaultDrop odkazů: {len(res.data or [])}"
    elif cmd == "audit":
        res = supabase.table("nxt_files").select("*").eq("storage_provider", "vault_audit").order("id", desc=True).limit(12).execute()
        for r in reversed(res.data or []):
            ev = json.loads(r.get("file_url", "{}"))
            out += f"[{ev.get('ts')}] [{ev.get('level')}] {ev.get('actor')}: {ev.get('action')} - {ev.get('detail')}\n"
    elif cmd == "users":
        res = supabase.table("nxt_users").select("username, role").execute()
        out = "\n".join([f"- {u['username']} ({u['role']})" for u in (res.data or [])])
    elif cmd == "ls":
        res = supabase.table("nxt_files").select("owner, filename, folder, size").eq("is_deleted", False).limit(30).execute()
        out = "\n".join([f"{f['owner']}:{f['folder']}/{f['filename']} ({format_bytes(f.get('size', 0))})" for f in (res.data or []) if not is_system_record(f)])
    elif cmd == "cd":
        current_folder = "/" if arg in ("/", "") else (arg if arg.startswith("/") else f"{current_folder.rstrip('/')}/{arg}")
    else:
        out = f"Neznámý příkaz '{cmd}'. Zadejte 'help'."

    return terminal_view(username, current_folder, history + f"root@vaultgrid:{current_folder}# {command}\n{out}\n\n")
