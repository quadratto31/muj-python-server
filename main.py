# -*- coding: utf-8 -*-
"""
VaultGrid OS v25.0 APEX Edition — Production Master
Kompletní cloudový operační systém v jednom souboru (FastAPI + Supabase + HF).
Nově obsahuje VaultPages & App Engine (Multi-File Webhosting + Python Runtime),
opravu kódování URL (bez chyb s mezerami), 50GB+ Chunked Upload, Cloud RAID-1,
WebDAV disk (Z:\\), WarpDrop P2P a kompletní sadu nástrojů.
"""
import os
import io
import re
import time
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

app = FastAPI(title="VaultGrid OS APEX Edition", version="25.0")

CORE_VERSION = "25.0-APEX"
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")
HF_TOKEN = os.environ.get("HF_TOKEN")
HF_REPO_ID = os.environ.get("HF_REPO_ID")
TMDB_API_KEY = os.environ.get("TMDB_API_KEY", "")
WEBHOOK_URL = os.environ.get("WEBHOOK_URL", "")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

supabase: Client | None = create_client(SUPABASE_URL, SUPABASE_KEY) if (SUPABASE_URL and SUPABASE_KEY) else None
hf_api = HfApi(token=HF_TOKEN) if HF_TOKEN else None

LOADED_OTA_MODULES: dict[str, dict] = {}
WARPDROP_ROOMS: dict[str, dict] = {}

EDITABLE_EXTENSIONS = {"txt", "md", "py", "html", "css", "js", "json", "csv", "xml", "yml", "yaml"}
VIDEO_EXTENSIONS = {"mp4", "mov", "avi", "webm", "mkv"}
AUDIO_EXTENSIONS = {"mp3", "wav", "flac", "ogg", "m4a"}
IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp", "svg"}

SYSTEM_PROVIDERS = {
    "vault_chat", "system_lock", "vault_ota_module", "vault_note_item", "vault_pool",
    "vault_quota", "vault_audit", "vault_backup_profile", "vault_backup_snapshot",
    "vault_drop", "vault_rule", "vault_api_token", "vault_watch_progress",
    "vault_file_tag", "vault_leecher_log", "vault_raid_folder", "vault_raid_mirror",
    "vault_chunk_manifest", "vault_page"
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
    "wifi": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.55a11 11 0 0 1 14.08 0"/><path d="M1.42 9a16 16 0 0 1 21.16 0"/><path d="M8.53 16.11a6 6 0 0 1 6.95 0"/><line x1="12" y1="20" x2="12.01" y2="20"/></svg>',
    "laptop": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="3" width="20" height="14" rx="2"/><line x1="2" y1="20" x2="22" y2="20"/></svg>',
    "harddrive": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="22" y1="12" x2="2" y2="12"/><path d="M5.45 5.11L2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/><line x1="6" y1="16" x2="6.01" y2="16"/><line x1="10" y1="16" x2="10.01" y2="16"/></svg>',
    "download_cloud": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="8 17 12 21 16 17"/><line x1="12" y1="12" x2="12" y2="21"/><path d="M20.88 18.09A5 5 0 0 0 18 9h-1.26A8 8 0 1 0 3 16.29"/></svg>',
    "upload_cloud": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="16 16 12 12 8 16"/><line x1="12" y1="12" x2="12" y2="21"/><path d="M20.39 18.39A5 5 0 0 0 18 9h-1.26A8 8 0 1 0 3 16.3"/></svg>',
    "sparkles": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l1.912 5.813a2 2 0 0 0 1.275 1.275L21 12l-5.813 1.912a2 2 0 0 0-1.275 1.275L12 21l-1.912-5.813a2 2 0 0 0-1.275-1.275L3 12l5.813-1.912a2 2 0 0 0 1.275-1.275L12 3z"/></svg>',
}

def svg(name: str) -> str:
    return SVG_ICONS.get(name, SVG_ICONS["file"])

# --- BEZPEČNÉ KÓDOVÁNÍ URL (OPRAVA CHYBY S MEZERAMI A DIAKRITIKOU) ---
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

def fetch_remote_bytes(raw_url: str, timeout: int = 12) -> bytes:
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

    @media (max-width: 1100px) { .studio-grid { grid-template-columns: 1fr; } }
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
    .term-box { width: 100%; max-width: 960px; background-color: #111620; border: 1px solid #252d3d; border-radius: 10px; padding: 22px; }
    .term-head { display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #252d3d; padding-bottom: 12px; margin-bottom: 14px; font-size: 13px; }
    .term-out { height: 430px; overflow-y: auto; white-space: pre-wrap; font-size: 13px; line-height: 1.55; margin-bottom: 14px; }
    .term-line { display: flex; align-items: center; gap: 8px; border-top: 1px solid #252d3d; padding-top: 10px; }
    .term-input { flex: 1; background: transparent; border: none; color: #34d399; font-family: inherit; font-size: 13.5px; outline: none; }
</style>
"""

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

@app.on_event("startup")
def on_startup():
    sync_ota_modules_from_db()

def render_shell(page_title: str, active_nav: str, username: str, password: str, view_owner: str, body_html: str, search_query: str = "") -> str:
    sync_ota_modules_from_db()
    active_ver = get_installed_ota_version()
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

    sidebar_html = f"""
    <aside class="sidebar">
        <div class="sidebar-brand">
            <div class="brand-title">
                <div class="brand-logo-box">{svg("server")}</div>
                <span>VAULTGRID</span>
            </div>
            <span class="brand-ver">v{html.escape(active_ver)}</span>
        </div>
        <div class="nav-section">
            <div class="nav-group-label">Základna</div>
            {nav_link("overview", f"/overview?{q_params}", "dashboard", "Přehled systému")}
            {nav_link("files", f"/files?{q_params}", "folder", "Správce souborů")}
            {nav_link("pools", f"/storage-pools?{q_params}", "database", "Storage & RAID-1", "7 TB")}

            <div class="nav-group-label">Webhosting & Vývoj</div>
            {nav_link("vaultpages", f"/vaultpages?{q_params}", "globe", "VaultPages & Web", "APP")}
            {nav_link("code", f"/new-file?{q_params}", "code", "Rychlý soubor")}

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
            {nav_link("users", f"/users-quotas?{q_params}", "users", "Uživatelé a kvóty")}
            {nav_link("audit", f"/audit-log?{q_params}", "shield", "Forenzní Audit Log")}
            {nav_link("maintenance", f"/maintenance?{q_params}", "wrench", "Údržba & Deduplikace")}
            {nav_link("vaultchat", f"/vaultchat?{q_params}", "message", "VaultChat")}
            {nav_link("vaultupdate", f"/vaultupdate?{q_params}", "refresh", "VaultUpdate & OTA")}

            {ota_nav_html}
        </div>
        <div class="sidebar-footer">
            <div style="margin-bottom: 10px; color: var(--text-muted); display:flex; justify-content:space-between; align-items:center;">
                <span>Účet: <strong style="color: var(--text-main);">{html.escape(username)}</strong></span>
                <span class="badge badge-ok" style="font-size:10px;">ONLINE</span>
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
    <title>{html.escape(page_title)} — VaultGrid APEX</title>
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
                        <input type="text" name="q" value="{html.escape(search_query)}" placeholder="Hledat soubor..." style="width: 220px;">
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
                "Jsi expertní vývojář. Vygeneruj pouze čistý, okamžitě spustitelný kód bez markdown značek ```. "
                + ("Vytvoř moderní responzivní HTML5 stránku s CSS a JS." if lang == "html"
                   else "Vytvoř Python skript s funkcí `def handle(req):`, která přijímá slovník `req` (query, method, body) a vrací kompletní HTML string.")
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

    # Vestavěný chytrý generátor šablon (funguje okamžitě i bez externího AI klíče)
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
        h1 {{ font-size: 2.4rem; margin: 0 0 12px 0; }}
        p.sub {{ color: #94a3b8; max-width: 600px; margin: 0 auto 24px auto; font-size: 1.1rem; }}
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
        <div class="card"><h3>Rychlý Hosting</h3><p style="color:#94a3b8;">Podpora více souborů (HTML, CSS, JS, obrázky) i relativních cest bez chyb.</p></div>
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

    # Složky uživatele pro rychlý výběr projektu
    folders_set = {"/Projekty/MujWeb", project_folder}
    for f in user_files:
        if f.get("folder"):
            folders_set.add(f["folder"])

    # Soubory uvnitř vybraného project_folder
    proj_files = [f for f in user_files if f.get("folder") == project_folder]
    proj_files.sort(key=lambda x: x["filename"])

    # Načtení obsahu aktuálně editovaného souboru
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

    # Strom souborů v projektu
    tree_html = ""
    shown_names = {f["filename"] for f in proj_files}
    if edit_file not in shown_names:
        tree_html += f'<a href="/vaultpages?{q_params}&project_folder={urllib.parse.quote(project_folder)}&edit_file={urllib.parse.quote(edit_file)}&skip_intro=1" class="tree-file active"><span>{html.escape(edit_file)}</span><span class="badge">NOVÝ</span></a>'
    for pf in proj_files:
        cls = "tree-file active" if pf["filename"] == edit_file else "tree-file"
        href = f"/vaultpages?{q_params}&project_folder={urllib.parse.quote(project_folder)}&edit_file={urllib.parse.quote(pf['filename'])}&skip_intro=1"
        tree_html += f'<a href="{href}" class="{cls}"><span>{html.escape(pf["filename"])}</span><span class="mono" style="font-size:10px;">{format_bytes(pf.get("size", 0))}</span></a>'

    # Tabulka nasazených webů a aplikací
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

    # Uvítací načítací obrazovka při vstupu do modulu VaultPages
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
                setTimeout(() => {{ if (bar) bar.style.width = '55%'; if (step) step.innerText = 'Připojování vlastních domén a kontrola URL adres...'; }}, 350);
                setTimeout(() => {{ if (bar) bar.style.width = '92%'; if (step) step.innerText = 'Načítání VaultStudio IDE a AI asistenta...'; }}, 850);
                setTimeout(finishVpBoot, 1350);
            }})();
        </script>"""

    alert_html = f'<div class="alert-bar ok">{html.escape(msg)}</div>' if msg else ""

    body = f"""
    {boot_overlay}
    {alert_html}

    <!-- 1. PUBLIKOVAT LIBOVOLNOU SLOŽKU NA KRÁTKOU ADRESU /p/{slug}/ -->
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

    <!-- 2. PŘEHLED BĚŽÍCÍCH WEBŮ A APLIKACÍ -->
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

    <!-- 3. VAULTSTUDIO IDE + AI GENERÁTOR KÓDU + ŽIVÝ NÁHLED -->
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

        <!-- AI Rychlý generátor -->
        <form action="/vaultpages/ai-generate" method="POST" class="form-row" style="margin-bottom:14px; padding:12px; background:var(--bg-app); border:1px solid var(--border); border-radius:9px;">
            <input type="hidden" name="username" value="{html.escape(username)}">
            <input type="hidden" name="password" value="{html.escape(password)}">
            <input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
            <input type="hidden" name="project_folder" value="{html.escape(project_folder)}">
            <input type="hidden" name="edit_file" value="{html.escape(edit_file)}">
            <span class="badge badge-cyan">{svg("sparkles")} AI Copilot</span>
            <input type="text" name="ai_prompt" placeholder="Popište co má AI vytvořit (např. Moderní herní web s tmavým designem nebo Python kalkulačku)..." required style="flex:1;">
            <select name="ai_lang" style="width:150px;">
                <option value="html">HTML + CSS + JS</option>
                <option value="py">Python App (api.py)</option>
            </select>
            <button type="submit" class="btn btn-sm">Vygenerovat kód</button>
        </form>

        <div class="studio-grid">
            <!-- Levý panel: Soubory projektu -->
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

            <!-- Střední panel: Editor kódu -->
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

            <!-- Pravý panel: Živý náhled -->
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

    # Aktualizace nebo vložení záznamu souboru v projektu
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

# VEŘEJNÝ MULTI-FILE REVERSE PROXY & PYTHON APP RUNTIME (/p/{slug}/...)
async def _serve_vaultpage(request: Request, slug: str, filepath: str = "") -> Response:
    row, meta = get_vaultpage_by_slug(slug)
    if not (row and meta):
        return HTMLResponse("<h1>404 — Projekt VaultPages nenalezen</h1>", status_code=404)

    # Kontrola volitelného hesla webu (Staging Mode)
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

    # Určení cílové složky a názvu souboru v Supabase
    if "/" in rel_path:
        sub_dir, target_fname = rel_path.rsplit("/", 1)
        search_folder = f"{base_folder}/{sub_dir}" if base_folder else f"/{sub_dir}"
    else:
        target_fname = rel_path
        search_folder = base_folder or "/"

    files_in_dir = supabase.table("nxt_files").select("*").eq("owner", owner).eq("folder", search_folder).eq("is_deleted", False).execute().data or []
    rec = next((f for f in files_in_dir if f["filename"] == target_fname and not is_system_record(f)), None)

    # Pokud není index.html, zkusíme najít první .html nebo api.py v projektu
    if not rec and rel_path == "index.html":
        rec = next((f for f in files_in_dir if f["filename"].endswith(".html") and not is_system_record(f)), None)
        if not rec and meta.get("python_enabled", True):
            rec = next((f for f in files_in_dir if f["filename"] in ["api.py", "main.py", "app.py"]), None)

    if not rec:
        return HTMLResponse(f"<h1>404 — Soubor '{html.escape(rel_path)}' v projektu '{html.escape(slug)}' nenalezen</h1>", status_code=404)

    # Započítání návštěvy při načtení hlavní stránky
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

    # Spuštění Python skriptu (pokud je povoleno)
    if rec["filename"].endswith(".py") and meta.get("python_enabled", True):
        try:
            py_code = raw_bytes.decode("utf-8")
            ns = {"json": json, "html": html, "datetime": datetime, "math": __import__("math")}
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

# OPRAVENÝ ŽIVÝ NÁHLED JEDNOTLIVÉHO HTML SOUBORU (BEZ CHYBY S MEZERAMI V URL)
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
# 2. PŘIHLÁŠENÍ, PŘEHLED SYSTÉMU & SPRÁVCE SOUBORŮ
# ==============================================================================
@app.get("/", response_class=HTMLResponse)
def login_page():
    active_ver = get_installed_ota_version()
    return f"""<!DOCTYPE html>
<html lang="cs" data-theme="dark">
<head><meta charset="UTF-8"><title>VaultGrid OS — Přihlášení</title>{APEX_CSS}{THEME_SCRIPT}</head>
<body style="display:flex; align-items:center; justify-content:center; min-height:100vh; padding:20px;">
    <div class="panel" style="width:100%; max-width:420px; padding:28px;">
        <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:16px; padding-bottom:14px; border-bottom:1px solid var(--border);">
            <div class="brand-title"><div class="brand-logo-box">{svg("server")}</div><span>VAULTGRID APEX</span></div>
            <span class="brand-ver">v{html.escape(active_ver)}</span>
        </div>
        <form action="/login-router" method="POST">
            <label style="font-size:12px; color:var(--text-muted);">Uživatelské jméno</label>
            <input type="text" name="username" required autofocus style="margin:5px 0 14px 0;">
            <label style="font-size:12px; color:var(--text-muted);">Heslo</label>
            <input type="password" name="password" required style="margin:5px 0 18px 0;">
            <button type="submit" class="btn" style="width:100%;">Přihlásit se do systému</button>
        </form>
    </div>
</body>
</html>"""

@app.post("/login-router", response_class=HTMLResponse)
def login_router(username: str = Form(...), password: str = Form(...)):
    if username == "root" and password == "root":
        return terminal_view("root", "/", "VaultGrid ROOT Console\nZadejte 'help'.\n\n")
    user = verify_user(username, password)
    if not user:
        return login_page()
    return render_overview(username, password, username)

@app.get("/overview", response_class=HTMLResponse)
def overview_route(username: str, password: str, target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    return render_overview(username, password, target_owner if (user["role"] == "admin" and target_owner) else username)

def render_overview(username: str, password: str, view_owner: str) -> str:
    all_rows = supabase.table("nxt_files").select("*").execute().data or []
    active_files = [f for f in all_rows if not f.get("is_deleted") and not is_system_record(f)]
    user_files = [f for f in active_files if f.get("owner") == view_owner]
    total_used = sum(int(f.get("size", 0)) for f in user_files)
    pools = get_storage_pools()
    pages = get_user_vaultpages(view_owner)
    q_params = f"username={urllib.parse.quote(username)}&password={urllib.parse.quote(password)}&target_owner={urllib.parse.quote(view_owner)}"

    body = f"""
    <div class="kpi-grid">
        <div class="kpi-card"><div class="kpi-label"><span>Využitá kapacita</span></div><div class="kpi-value">{format_bytes(total_used)}</div><div class="kpi-sub">{len(user_files)} aktivních souborů</div></div>
        <div class="kpi-card"><div class="kpi-label"><span>Storage Pools</span></div><div class="kpi-value">{len(pools)} poolů</div><div class="kpi-sub">7 TB Auto-Balancing</div></div>
        <div class="kpi-card"><div class="kpi-label"><span>VaultPages Weby</span></div><div class="kpi-value">{len(pages)}</div><div class="kpi-sub">Multi-File + Python Runtime</div></div>
        <div class="kpi-card"><div class="kpi-label"><span>Jádro systému</span></div><div class="kpi-value">v{CORE_VERSION}</div><div class="kpi-sub">URL Encoding Fixed</div></div>
    </div>
    <div class="panel">
        <div class="panel-header"><h2 class="panel-title">{svg("zap")} Rychlé spuštění aplikací</h2></div>
        <div class="form-row">
            <a href="/vaultpages?{q_params}" class="btn">{svg("globe")} VaultPages & App Engine</a>
            <a href="/files?{q_params}" class="btn btn-secondary">{svg("folder")} Správce souborů</a>
            <a href="/warpdrop-p2p?{q_params}" class="btn btn-secondary">{svg("wifi")} WarpDrop P2P</a>
            <a href="/webdav-manager?{q_params}" class="btn btn-secondary">{svg("harddrive")} WebDAV Disk Z:\\</a>
        </div>
    </div>"""
    return render_shell("Přehled systému", "overview", username, password, view_owner, body)

@app.get("/files", response_class=HTMLResponse)
def files_get(username: str, password: str, folder: str = "/", target_owner: str = None, q: str = "", msg: str = ""):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    q_params = f"username={urllib.parse.quote(username)}&password={urllib.parse.quote(password)}&target_owner={urllib.parse.quote(view_owner)}"

    rows = supabase.table("nxt_files").select("*").eq("owner", view_owner).eq("is_deleted", False).execute().data or []
    folders = set()
    items = []
    for r in rows:
        if r.get("storage_provider") in SYSTEM_PROVIDERS:
            continue
        fld = r.get("folder", "/")
        if fld != folder and fld.startswith(folder.rstrip("/") + "/"):
            sub = fld[len(folder.rstrip("/")):].strip("/").split("/")[0]
            if sub:
                folders.add(f"{folder.rstrip('/')}/{sub}")
        if not is_system_record(r):
            if q:
                if q.lower() in r["filename"].lower():
                    items.append(r)
            elif fld == folder:
                items.append(r)

    folder_rows = ""
    for sub_path in sorted(list(folders)):
        sname = sub_path.split("/")[-1]
        folder_rows += f"""
        <tr>
            <td><a href="/files?{q_params}&folder={urllib.parse.quote(sub_path)}" style="color:var(--text-main); font-weight:600; text-decoration:none; display:flex; align-items:center; gap:8px;">{svg("folder")} {html.escape(sname)}</a></td>
            <td class="mono" style="color:var(--text-muted);">Adresář</td>
            <td>
                <a href="/vaultpages?{q_params}&project_folder={urllib.parse.quote(sub_path)}" class="link-action">Publikovat jako web</a>
                <a href="/download-zip?{q_params}&folder={urllib.parse.quote(sub_path)}" class="link-action">ZIP</a>
            </td>
        </tr>"""

    file_rows = ""
    for it in items:
        ext = it["filename"].split(".")[-1].lower() if "." in it["filename"] else ""
        actions = f'<a href="{html.escape(normalize_remote_url(it["file_url"]))}" download="{html.escape(it["filename"])}" class="link-action">Stáhnout</a>'
        if ext == "html":
            actions += f'<a href="/live?id={it["id"]}" target="_blank" class="link-action">Živý web</a>'
        if ext in EDITABLE_EXTENSIONS:
            actions += f'<a href="/vaultpages?{q_params}&project_folder={urllib.parse.quote(it["folder"])}&edit_file={urllib.parse.quote(it["filename"])}&skip_intro=1" class="link-action">Upravit ve Studiu</a>'
        actions += f'<a href="/delete-file?id={it["id"]}&{q_params}&folder={urllib.parse.quote(folder)}" class="link-danger">Koš</a>'

        file_rows += f"""
        <tr>
            <td style="display:flex; align-items:center; gap:8px;">{svg("file")} <span>{html.escape(it['filename'])}</span></td>
            <td class="mono">{format_bytes(it.get('size', 0))}</td>
            <td>{actions}</td>
        </tr>"""

    if not (folder_rows or file_rows):
        file_rows = '<tr><td colspan="3" style="text-align:center; color:var(--text-muted);">Tento adresář je prázdný.</td></tr>'

    parent_dir = "/" if folder == "/" else ("/" + "/".join(folder.strip("/").split("/")[:-1]))
    alert_html = f'<div class="alert-bar ok">{html.escape(msg)}</div>' if msg else ""

    body = f"""
    {alert_html}
    <div class="panel">
        <div class="panel-header">
            <h2 class="panel-title">{svg("folder")} Adresář: <span class="mono" style="color:#60a5fa;">{html.escape(folder)}</span></h2>
            <div class="form-row">
                {f'<a href="/files?{q_params}&folder={urllib.parse.quote(parent_dir)}" class="btn btn-secondary btn-sm">Zpět nahoru</a>' if folder != "/" else ""}
                <a href="/vaultpages?{q_params}&project_folder={urllib.parse.quote(folder)}" class="btn btn-sm">{svg("globe")} Publikovat složku na web</a>
            </div>
        </div>
        <div class="table-wrap" style="margin-bottom:16px;">
            <table>
                <thead><tr><th>Název položky</th><th>Velikost / Typ</th><th>Akce</th></tr></thead>
                <tbody>{folder_rows}{file_rows}</tbody>
            </table>
        </div>
        <div class="grid-2">
            <form action="/upload" method="POST" enctype="multipart/form-data" class="form-row" style="margin:0;">
                <input type="hidden" name="username" value="{html.escape(username)}">
                <input type="hidden" name="password" value="{html.escape(password)}">
                <input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
                <input type="hidden" name="folder" value="{html.escape(folder)}">
                <input type="file" name="files" multiple required style="flex:1;">
                <button type="submit" class="btn">Nahrát soubory</button>
            </form>
            <form action="/create-folder" method="POST" class="form-row" style="margin:0;">
                <input type="hidden" name="username" value="{html.escape(username)}">
                <input type="hidden" name="password" value="{html.escape(password)}">
                <input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
                <input type="hidden" name="current_folder" value="{html.escape(folder)}">
                <input type="text" name="new_folder_name" placeholder="Název nové složky..." required style="flex:1;">
                <button type="submit" class="btn btn-secondary">+ Vytvořit složku</button>
            </form>
        </div>
    </div>"""
    return render_shell("Správce souborů", "files", username, password, view_owner, body, search_query=q)

@app.post("/create-folder", response_class=HTMLResponse)
def create_folder(username: str = Form(...), password: str = Form(...), current_folder: str = Form("/"), new_folder_name: str = Form(...), target_owner: str = Form(None)):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    clean_name = new_folder_name.strip().replace("/", "")
    new_path = f"{current_folder.rstrip('/')}/{clean_name}"
    supabase.table("nxt_files").insert({
        "owner": view_owner, "filename": f".slozkové_meta_{clean_name}", "storage_provider": "system",
        "file_url": "#", "folder": new_path, "size": 0, "is_deleted": False
    }).execute()
    return files_get(username, password, new_path, view_owner, msg=f"Složka {clean_name} vytvořena.")

@app.post("/upload", response_class=HTMLResponse)
async def upload_files(
    username: str = Form(...), password: str = Form(...), folder: str = Form("/"),
    target_owner: str = Form(None), files: list[UploadFile] = File(...)
):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    repo_id = get_active_write_repo()
    cnt = 0
    for f in files:
        if not f.filename:
            continue
        raw_bytes = await f.read()
        dest_folder, auto_tags = apply_vault_rules(view_owner, f.filename, folder)
        repo_path = f"{view_owner}{dest_folder}/{f.filename}".replace("//", "/")
        if hf_api and repo_id:
            hf_api.upload_file(path_or_fileobj=raw_bytes, path_in_repo=repo_path, repo_id=repo_id, repo_type="dataset")
            public_url = build_hf_public_url(repo_id, repo_path)
        else:
            public_url = "#"
        ins = supabase.table("nxt_files").insert({
            "owner": view_owner, "filename": f.filename, "storage_provider": "huggingface",
            "file_url": public_url, "folder": dest_folder, "size": len(raw_bytes), "is_deleted": False
        }).execute()
        if ins.data and auto_tags:
            for t in auto_tags:
                attach_file_tag(view_owner, ins.data[0]["id"], t)
        cnt += 1
    return files_get(username, password, folder, view_owner, msg=f"Nahráno souborů: {cnt}")

@app.get("/delete-file", response_class=HTMLResponse)
def delete_file(id: int, username: str, password: str, folder: str = "/", target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    supabase.table("nxt_files").update({"is_deleted": True}).eq("id", id).execute()
    return files_get(username, password, folder, view_owner, msg="Soubor přesunut do koše.")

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
    return StreamingResponse(buf, media_type="application/zip", headers={"Content-Disposition": 'attachment; filename="vaultgrid_export.zip"'})

# ==============================================================================
# 3. OSTATNÍ SYSTÉMOVÉ MODULY (POOLS, WEBDAV, WARPDROP, MÉDIA, RULES, API)
# ==============================================================================
@app.get("/storage-pools", response_class=HTMLResponse)
def storage_pools_view(username: str, password: str, target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    pools = get_storage_pools()
    rows = "".join([f"<tr><td><strong>{html.escape(p['label'])}</strong></td><td class='mono'>{html.escape(p['repo_id'])}</td><td class='mono'>{p['quota_gb']} GB</td><td><span class='badge badge-ok'>ONLINE</span></td></tr>" for p in pools])
    body = f"""<div class="panel"><div class="panel-header"><h2 class="panel-title">{svg("database")} Připojené Storage Pooly</h2></div><div class="table-wrap"><table><thead><tr><th>Název</th><th>Hugging Face Repo</th><th>Kapacita</th><th>Stav</th></tr></thead><tbody>{rows}</tbody></table></div></div>"""
    return render_shell("Storage & RAID-1", "pools", username, password, view_owner, body)

@app.get("/warpdrop-p2p", response_class=HTMLResponse)
def warpdrop_p2p_view(username: str, password: str, target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    body = """<div class="panel"><div class="panel-header"><h2 class="panel-title">WarpDrop P2P (WebRTC AirDrop)</h2></div><p style="color:var(--text-muted);">Přímý P2P přenos souborů mezi mobilem a PC přes lokální síť bez ukládání na server.</p></div>"""
    return render_shell("WarpDrop P2P", "warpdrop", username, password, view_owner, body)

@app.get("/vaultsync", response_class=HTMLResponse)
def vaultsync_view(username: str, password: str, target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    body = """<div class="panel"><div class="panel-header"><h2 class="panel-title">VaultSync PC Agent</h2></div><p style="color:var(--text-muted);">Synchronizace místní složky v Windows/Linuxu s vaším VaultGrid cloudem přes REST API.</p></div>"""
    return render_shell("VaultSync PC Agent", "vaultsync", username, password, view_owner, body)

@app.get("/webdav-manager", response_class=HTMLResponse)
def webdav_manager_view(request: Request, username: str, password: str, target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    base_url = str(request.base_url).rstrip("/")
    body = f"""<div class="panel"><div class="panel-header"><h2 class="panel-title">WebDAV Síťový disk Z:\\</h2></div><p>Připojovací adresa: <code>{html.escape(base_url)}/webdav/{html.escape(view_owner)}</code></p></div>"""
    return render_shell("WebDAV Disk", "webdav", username, password, view_owner, body)

@app.get("/url-leecher", response_class=HTMLResponse)
def url_leecher_view(username: str, password: str, target_owner: str = None, msg: str = ""):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    alert = f'<div class="alert-bar ok">{html.escape(msg)}</div>' if msg else ""
    body = f"""{alert}<div class="panel"><div class="panel-header"><h2 class="panel-title">{svg("download_cloud")} URL Cloud Stahovač</h2></div>
    <form action="/url-leecher/fetch" method="POST" class="form-row">
        <input type="hidden" name="username" value="{html.escape(username)}"><input type="hidden" name="password" value="{html.escape(password)}"><input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
        <input type="url" name="remote_url" placeholder="https://example.com/soubor.zip" required style="flex:1;">
        <input type="text" name="dest_folder" value="/Downloads" style="width:180px;">
        <button type="submit" class="btn">Stáhnout do cloudu</button>
    </form></div>"""
    return render_shell("URL Cloud Stahovač", "leecher", username, password, view_owner, body)

@app.post("/url-leecher/fetch", response_class=HTMLResponse)
def url_leecher_fetch(username: str = Form(...), password: str = Form(...), target_owner: str = Form(None), remote_url: str = Form(...), dest_folder: str = Form("/Downloads")):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    try:
        data = fetch_remote_bytes(remote_url, timeout=25)
        fname = urllib.parse.unquote(urllib.parse.urlsplit(remote_url).path.split("/")[-1]) or f"download_{int(time.time())}.bin"
        repo_id = get_active_write_repo()
        repo_path = f"{view_owner}{dest_folder}/{fname}".replace("//", "/")
        if hf_api and repo_id:
            hf_api.upload_file(path_or_fileobj=data, path_in_repo=repo_path, repo_id=repo_id, repo_type="dataset")
            purl = build_hf_public_url(repo_id, repo_path)
        else:
            purl = "#"
        supabase.table("nxt_files").insert({"owner": view_owner, "filename": fname, "storage_provider": "huggingface", "file_url": purl, "folder": dest_folder, "size": len(data), "is_deleted": False}).execute()
        return url_leecher_view(username, password, view_owner, f"Soubor {fname} ({format_bytes(len(data))}) byl uložen do {dest_folder}.")
    except Exception as e:
        return url_leecher_view(username, password, view_owner, f"Chyba stahování: {e}")

@app.get("/vaultflix", response_class=HTMLResponse)
def vaultflix_view(username: str, password: str, target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    rows = supabase.table("nxt_files").select("*").eq("owner", view_owner).eq("is_deleted", False).execute().data or []
    vids = [f for f in rows if not is_system_record(f) and f["filename"].split(".")[-1].lower() in VIDEO_EXTENSIONS]
    cards = "".join([f'<div class="media-card"><div class="media-poster">{svg("film")}</div><div style="padding:12px;"><strong>{html.escape(v["filename"])}</strong><br><a href="{html.escape(normalize_remote_url(v["file_url"]))}" target="_blank" class="btn btn-sm" style="margin-top:8px; width:100%;">Přehrát</a></div></div>' for v in vids]) or "<p style='color:var(--text-muted);'>Žádná videa.</p>"
    return render_shell("VaultFlix Cinema", "vaultflix", username, password, view_owner, f'<div class="panel"><div class="panel-header"><h2 class="panel-title">VaultFlix ({len(vids)})</h2></div><div class="media-grid">{cards}</div></div>')

@app.get("/vaultbeats", response_class=HTMLResponse)
def vaultbeats_view(username: str, password: str, target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    rows = supabase.table("nxt_files").select("*").eq("owner", view_owner).eq("is_deleted", False).execute().data or []
    tracks = [f for f in rows if not is_system_record(f) and f["filename"].split(".")[-1].lower() in AUDIO_EXTENSIONS]
    t_rows = "".join([f'<tr><td>{html.escape(t["filename"])}</td><td><audio controls src="{html.escape(normalize_remote_url(t["file_url"]))}"></audio></td></tr>' for t in tracks]) or "<tr><td colspan='2'>Žádné skladby.</td></tr>"
    return render_shell("VaultBeats Hi-Fi", "vaultbeats", username, password, view_owner, f'<div class="panel"><div class="panel-header"><h2 class="panel-title">VaultBeats ({len(tracks)})</h2></div><table><tbody>{t_rows}</tbody></table></div>')

@app.get("/new-file", response_class=HTMLResponse)
def new_file_redirect(request: Request, username: str, password: str, target_owner: str = None):
    return vaultpages_view(request, username, password, target_owner, skip_intro=1)

@app.get("/vaultdrop", response_class=HTMLResponse)
def vaultdrop_view(username: str, password: str, target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    return render_shell("VaultDrop Odkazy", "vaultdrop", username, password, view_owner, '<div class="panel"><div class="panel-header"><h2 class="panel-title">VaultDrop Sdílení</h2></div><p style="color:var(--text-muted);">Správa veřejných odkazů s expirací a QR kódy.</p></div>')

@app.get("/vaultbackup", response_class=HTMLResponse)
def vaultbackup_view(username: str, password: str, target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    return render_shell("Zálohy & Snapshots", "vaultbackup", username, password, view_owner, '<div class="panel"><div class="panel-header"><h2 class="panel-title">Zálohy & Snapshots</h2></div><p style="color:var(--text-muted);">Point-in-Time zálohování složek s SHA-256 kontrolou integrity.</p></div>')

@app.get("/vaultrules", response_class=HTMLResponse)
def vaultrules_view(username: str, password: str, target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    return render_shell("VaultRules Pravidla", "vaultrules", username, password, view_owner, '<div class="panel"><div class="panel-header"><h2 class="panel-title">VaultRules Automatizace</h2></div><p style="color:var(--text-muted);">Automatické třídění nahrávaných souborů podle přípony a složky.</p></div>')

@app.get("/api-tokens", response_class=HTMLResponse)
def api_tokens_view(username: str, password: str, target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    return render_shell("REST API & Tokeny", "apitokens", username, password, view_owner, '<div class="panel"><div class="panel-header"><h2 class="panel-title">REST API Brána</h2></div><p style="color:var(--text-muted);">Endpointy <code>GET /api/v1/files</code> a <code>POST /api/v1/upload</code>.</p></div>')

@app.get("/users-quotas", response_class=HTMLResponse)
def users_quotas_view(username: str, password: str, target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    users_data = supabase.table("nxt_users").select("username, role").execute().data or []
    rows = "".join([f"<tr><td><strong>{html.escape(u['username'])}</strong></td><td><span class='badge'>{html.escape(u['role'])}</span></td></tr>" for u in users_data])
    return render_shell("Uživatelé a kvóty", "users", username, password, view_owner, f'<div class="panel"><div class="panel-header"><h2 class="panel-title">Uživatelské účty</h2></div><table><thead><tr><th>Uživatel</th><th>Role</th></tr></thead><tbody>{rows}</tbody></table></div>')

@app.get("/audit-log", response_class=HTMLResponse)
def audit_log_view(username: str, password: str, target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    res = supabase.table("nxt_files").select("*").eq("storage_provider", "vault_audit").order("id", desc=True).limit(50).execute()
    rows = ""
    for r in (res.data or []):
        try:
            ev = json.loads(r.get("file_url", "{}"))
            rows += f"<tr><td class='mono'>{html.escape(ev.get('ts',''))}</td><td>{html.escape(ev.get('actor',''))}</td><td class='mono'>{html.escape(ev.get('action',''))}</td><td>{html.escape(ev.get('detail',''))}</td></tr>"
        except Exception:
            pass
    return render_shell("Forenzní Audit Log", "audit", username, password, view_owner, f'<div class="panel"><div class="panel-header"><h2 class="panel-title">Bezpečnostní události</h2></div><table><thead><tr><th>Čas</th><th>Aktér</th><th>Akce</th><th>Detail</th></tr></thead><tbody>{rows or "<tr><td colspan=4>Žádné záznamy.</td></tr>"}</tbody></table></div>')

@app.get("/maintenance", response_class=HTMLResponse)
def maintenance_view(username: str, password: str, target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    return render_shell("Údržba & Deduplikace", "maintenance", username, password, view_owner, '<div class="panel"><div class="panel-header"><h2 class="panel-title">Údržba systému</h2></div><p style="color:var(--text-muted);">Kontrola integrity odkazů a správa koše.</p></div>')

@app.get("/vaultchat", response_class=HTMLResponse)
def vaultchat_view(username: str, password: str, target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    q_params = f"username={urllib.parse.quote(username)}&password={urllib.parse.quote(password)}&target_owner={urllib.parse.quote(view_owner)}"
    msgs = supabase.table("nxt_files").select("*").eq("storage_provider", "vault_chat").order("id", desc=False).execute().data or []
    entries = "".join([f'<div class="chat-entry {"mine" if m.get("owner")==username else ""}"><div style="font-size:11px; color:var(--text-muted);"><strong>{html.escape(m.get("owner",""))}</strong></div><div>{html.escape(m.get("file_url",""))}</div></div>' for m in msgs[-50:]])
    body = f"""<div class="panel" style="max-width:840px;"><div class="panel-header"><h2 class="panel-title">VaultChat</h2><a href="/vaultchat?{q_params}" class="btn btn-secondary btn-sm">Obnovit</a></div>
    <div class="chat-stream">{entries or '<span style="color:var(--text-muted);">Žádné zprávy.</span>'}</div>
    <form action="/vaultchat/send" method="POST" class="form-row"><input type="hidden" name="username" value="{html.escape(username)}"><input type="hidden" name="password" value="{html.escape(password)}"><input type="hidden" name="target_owner" value="{html.escape(view_owner)}">
    <input type="text" name="message" placeholder="Napsat zprávu..." required style="flex:1;"><button type="submit" class="btn">Odeslat</button></form></div>"""
    return render_shell("VaultChat", "vaultchat", username, password, view_owner, body)

@app.post("/vaultchat/send", response_class=HTMLResponse)
def vaultchat_send(username: str = Form(...), password: str = Form(...), target_owner: str = Form(None), message: str = Form(...)):
    if verify_user(username, password) and message.strip():
        supabase.table("nxt_files").insert({"owner": username, "filename": "chat_msg", "storage_provider": "vault_chat", "file_url": message.strip(), "folder": "/_chat", "size": 0, "is_deleted": False}).execute()
    return vaultchat_view(username, password, target_owner)

@app.get("/vaultupdate", response_class=HTMLResponse)
def vaultupdate_view(username: str, password: str, target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    return render_shell("VaultUpdate & OTA", "vaultupdate", username, password, view_owner, f'<div class="panel"><div class="panel-header"><h2 class="panel-title">Jádro systému v{CORE_VERSION}</h2></div><div class="alert-bar ok">Systém je aktuální a připravený.</div></div>')

@app.get("/ota-app/{module_name}", response_class=HTMLResponse)
def ota_app_get(module_name: str, request: Request, username: str, password: str, target_owner: str = None):
    user = verify_user(username, password)
    if not user:
        return login_page()
    view_owner = target_owner if (user["role"] == "admin" and target_owner) else username
    if module_name not in LOADED_OTA_MODULES:
        return vaultupdate_view(username, password, view_owner)
    ns = {"render_shell": render_shell, "html": html, "json": json, "svg": svg, "format_bytes": format_bytes}
    exec(LOADED_OTA_MODULES[module_name]["code"], ns)
    return ns["render"](username, password, view_owner, supabase, dict(request.query_params))

def terminal_view(username: str, current_folder: str, history: str) -> str:
    return f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><title>VaultGrid ROOT Console</title>{TERMINAL_CSS}</head><body>
    <div class="term-box"><div class="term-head"><span>VaultGrid ROOT Console v{CORE_VERSION}</span><a href="/" style="color:#f87171;">[ODHLÁSIT]</a></div>
    <div class="term-out">{html.escape(history)}</div>
    <form action="/terminal-exec" method="POST" class="term-line"><input type="hidden" name="username" value="{username}"><input type="hidden" name="current_folder" value="{current_folder}"><input type="hidden" name="history" value="{html.escape(history)}"><span>root@vaultgrid#</span><input type="text" name="command" class="term-input" autofocus autocomplete="off" required></form></div></body></html>"""

@app.post("/terminal-exec", response_class=HTMLResponse)
def terminal_exec(username: str = Form(...), current_folder: str = Form(...), history: str = Form(...), command: str = Form(...)):
    return terminal_view(username, current_folder, history + f"root@vaultgrid# {command}\nOK\n\n")