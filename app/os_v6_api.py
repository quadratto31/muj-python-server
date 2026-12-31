import os
import re
import ssl
import sys
import html
import time
import uuid
import json
import socket
import sqlite3
import zipfile
import hashlib
import secrets
import tempfile
import mimetypes
import ipaddress
import urllib.parse
import urllib.request
import urllib.error
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Request, HTTPException, UploadFile, File, Form
from fastapi.responses import HTMLResponse, StreamingResponse, Response


def _get_main_mod():
    m = sys.modules.get("main") or sys.modules.get("__main__")
    if m is None:
        import main as m
    return m


def _srt_to_vtt(text: str) -> str:
    clean = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    clean = re.sub(r"(\d{2}:\d{2}:\d{2}),(\d{3})", r"\1.\2", clean)
    if not clean.startswith("WEBVTT"):
        return "WEBVTT\n\n" + clean + "\n"
    return clean + "\n"


def _is_public_host(hostname: str) -> bool:
    try:
        infos = socket.getaddrinfo(hostname, None)
    except Exception:
        return False
    for info in infos:
        ip_str = info[4][0].split("%")[0]
        try:
            ip_obj = ipaddress.ip_address(ip_str)
            if (
                ip_obj.is_private
                or ip_obj.is_loopback
                or ip_obj.is_link_local
                or ip_obj.is_multicast
                or ip_obj.is_reserved
                or ip_obj.is_unspecified
            ):
                return False
        except Exception:
            return False
    return bool(infos)


def _stream_item_response(item: Dict[str, Any], as_attachment: bool = False) -> Response:
    _m = _get_main_mod()
    mime = item.get("mime") or mimetypes.guess_type(item.get("name", ""))[0] or "application/octet-stream"
    headers: Dict[str, str] = {}
    if as_attachment:
        safe_fn = re.sub(r'["\r\n]', "_", item.get("name", "file.bin"))
        headers["Content-Disposition"] = 'attachment; filename="' + safe_fn + '"'

    lp = item.get("local_path")
    if lp and os.path.exists(lp):
        size = os.path.getsize(lp)
        headers["Content-Length"] = str(size)
        def _gen_loc():
            with open(lp, "rb") as fp:
                while True:
                    ch = fp.read(262144)
                    if not ch:
                        break
                    yield ch
        return StreamingResponse(_gen_loc(), media_type=mime, headers=headers)

    if "inline_content" in item and item["inline_content"] is not None:
        return Response(content=item["inline_content"].encode("utf-8"), media_type=mime, headers=headers)

    hf_dl = getattr(_m, "hf_hub_download", None)
    hf_tok = getattr(_m, "HF_TOKEN", os.getenv("HF_TOKEN", "")).strip()
    hf_type = getattr(_m, "HF_REPO_TYPE", os.getenv("HF_REPO_TYPE", "dataset")).strip()
    if hf_dl and item.get("hf_repo") and item.get("hf_path"):
        cached = hf_dl(repo_id=item["hf_repo"], filename=item["hf_path"], repo_type=hf_type, token=hf_tok or None)
        if cached and os.path.exists(cached):
            size = os.path.getsize(cached)
            headers["Content-Length"] = str(size)
            def _gen_hf():
                with open(cached, "rb") as fp:
                    while True:
                        ch = fp.read(262144)
                        if not ch:
                            break
                        yield ch
            return StreamingResponse(_gen_hf(), media_type=mime, headers=headers)
    raise HTTPException(status_code=404, detail="Obsah souboru není dostupný")


def register_os_v6_api(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    STATE_LOCK = ctx["STATE_LOCK"]
    NODE_ID = ctx["NODE_ID"]
    require_user = ctx["require_user"]
    save_state = ctx["save_state"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]
    _read_item_bytes = ctx["_read_item_bytes"]

    def _get_conn() -> sqlite3.Connection:
        data_dir = os.getenv("DATA_DIR", "/data")
        if not os.path.isdir(data_dir) or not os.access(data_dir, os.W_OK):
            data_dir = "/tmp"
        db_path = os.path.join(data_dir, "vaultgrid_ultra_" + NODE_ID + ".db")
        conn = sqlite3.connect(db_path, timeout=15, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS v6_shares (
                slug TEXT PRIMARY KEY,
                file_id TEXT NOT NULL,
                owner TEXT NOT NULL,
                password_hash TEXT DEFAULT '',
                expires_at TEXT DEFAULT '',
                max_downloads INTEGER DEFAULT 0,
                downloads INTEGER DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS v6_dropzones (
                id TEXT PRIMARY KEY,
                slug TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                folder_id TEXT DEFAULT '',
                owner TEXT NOT NULL,
                pin_hash TEXT DEFAULT '',
                has_pin INTEGER DEFAULT 0,
                uploads_count INTEGER DEFAULT 0,
                expires_at TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)
        conn.commit()
        return conn

    STATE.setdefault("v6_notes", [{"id": "note_welcome", "owner": "admin", "title": "Vítej ve VaultNotes Wiki", "content": "# VaultGrid Suite\n\nSoukromý **Markdown editor**.", "updated_at": now_iso()}])
    STATE.setdefault("v6_kanban", [{"id": "kb_1", "owner": "admin", "title": "Otestovat P2P WebRTC stream", "col": "doing", "priority": "high", "tag": "Remote"}])
    STATE.setdefault("v6_calendar", [])
    STATE.setdefault("v6_favorites", {})
    STATE.setdefault("v6_prefs", {})
    STATE.setdefault("v6_shares", {})
    STATE.setdefault("v6_dropzones", [])
    STATE.setdefault("v6_media_progress", {})
    STATE.setdefault("v6_webhooks", {})

    def _can_see(u: Dict[str, Any], owner: str) -> bool:
        if u.get("role") in ("superadmin", "admin"):
            return True
        return str(owner or "").lower() == u["username"].lower()

    def _is_expired(iso_str: str) -> bool:
        if not iso_str:
            return False
        try:
            dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
            return datetime.now(timezone.utc) > dt
        except Exception:
            return False

    def _find_share(slug: str) -> Optional[Dict[str, Any]]:
        clean = slug.strip().strip("/").lower()
        with _get_conn() as conn:
            row = conn.execute("SELECT * FROM v6_shares WHERE lower(slug)=?", (clean,)).fetchone()
            if row:
                return dict(row)
        for k, v in STATE.get("v6_shares", {}).items():
            if k.lower() == clean:
                return v
        # Fallback na share_token přímo u souboru ve VFS
        for f in STATE.get("files", []):
            if not f.get("trashed") and str(f.get("share_token") or "").lower() == clean:
                return {"slug": clean, "file_id": f["id"], "owner": "vfs", "password_hash": "", "expires_at": "", "max_downloads": 0, "downloads": 0}
        return None

    # ==================== VAULTNOTES, VAULTBOARD, VAULTCAL ====================
    @router.get("/api/v6/notes")
    def v6_list_notes(request: Request):
        u = require_user(request)
        return {"ok": True, "notes": [n for n in STATE.get("v6_notes", []) if _can_see(u, n.get("owner", ""))]}

    @router.post("/api/v6/notes")
    async def v6_save_note(request: Request):
        u = require_user(request)
        body = await request.json()
        nid = str(body.get("id") or "").strip()
        title = str(body.get("title") or "Nová poznámka").strip()[:120]
        content = str(body.get("content") or "")
        with STATE_LOCK:
            notes = STATE.setdefault("v6_notes", [])
            existing = next((n for n in notes if n["id"] == nid), None) if nid else None
            if existing:
                if not _can_see(u, existing.get("owner", "")):
                    raise HTTPException(status_code=403)
                existing["title"], existing["content"], existing["updated_at"] = title, content, now_iso()
                rec = existing
            else:
                rec = {"id": "note_" + uuid.uuid4().hex[:8], "owner": u["username"], "title": title, "content": content, "updated_at": now_iso()}
                notes.insert(0, rec)
        save_state(STATE, sync_hf=True)
        return {"ok": True, "note": rec}

    @router.delete("/api/v6/notes/{nid}")
    def v6_del_note(nid: str, request: Request):
        u = require_user(request)
        with STATE_LOCK:
            STATE["v6_notes"] = [n for n in STATE.get("v6_notes", []) if not (n["id"] == nid and _can_see(u, n.get("owner", "")))]
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    @router.get("/api/v6/kanban")
    def v6_list_kanban(request: Request):
        u = require_user(request)
        return {"ok": True, "tasks": [t for t in STATE.get("v6_kanban", []) if _can_see(u, t.get("owner", ""))]}

    @router.post("/api/v6/kanban")
    async def v6_save_kanban(request: Request):
        u = require_user(request)
        body = await request.json()
        tid = str(body.get("id") or "").strip()
        col = str(body.get("col") or "todo")
        col = col if col in ("backlog", "todo", "doing", "done") else "todo"
        prio = str(body.get("priority") or "med")
        prio = prio if prio in ("low", "med", "high") else "med"
        with STATE_LOCK:
            tasks = STATE.setdefault("v6_kanban", [])
            existing = next((t for t in tasks if t["id"] == tid), None) if tid else None
            if existing:
                if not _can_see(u, existing.get("owner", "")):
                    raise HTTPException(status_code=403)
                if body.get("title"):
                    existing["title"] = str(body["title"]).strip()[:120]
                existing["col"], existing["priority"] = col, prio
                if "tag" in body:
                    existing["tag"] = str(body["tag"]).strip()[:24]
                rec = existing
            else:
                rec = {"id": "kb_" + uuid.uuid4().hex[:8], "owner": u["username"], "title": str(body.get("title") or "Úkol").strip()[:120], "col": col, "priority": prio, "tag": str(body.get("tag") or "General").strip()[:24], "created_at": now_iso()}
                tasks.insert(0, rec)
        save_state(STATE, sync_hf=True)
        return {"ok": True, "task": rec}

    @router.delete("/api/v6/kanban/{tid}")
    def v6_del_kanban(tid: str, request: Request):
        u = require_user(request)
        with STATE_LOCK:
            STATE["v6_kanban"] = [t for t in STATE.get("v6_kanban", []) if not (t["id"] == tid and _can_see(u, t.get("owner", "")))]
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    @router.get("/api/v6/calendar")
    def v6_list_cal(request: Request):
        u = require_user(request)
        return {"ok": True, "events": [e for e in STATE.get("v6_calendar", []) if _can_see(u, e.get("owner", ""))]}

    @router.post("/api/v6/calendar")
    async def v6_add_cal(request: Request):
        u = require_user(request)
        body = await request.json()
        date_str, title = str(body.get("date") or "")[:10], str(body.get("title") or "").strip()[:100]
        if not date_str or not title:
            raise HTTPException(status_code=400, detail="Zadej datum a název události.")
        rec = {"id": "ev_" + uuid.uuid4().hex[:8], "owner": u["username"], "date": date_str, "time": str(body.get("time") or "")[:8], "title": title, "color": str(body.get("color") or "cyan")[:16]}
        with STATE_LOCK:
            STATE.setdefault("v6_calendar", []).append(rec)
        save_state(STATE, sync_hf=True)
        return {"ok": True, "event": rec}

    @router.delete("/api/v6/calendar/{eid}")
    def v6_del_cal(eid: str, request: Request):
        u = require_user(request)
        with STATE_LOCK:
            STATE["v6_calendar"] = [e for e in STATE.get("v6_calendar", []) if not (e["id"] == eid and _can_see(u, e.get("owner", "")))]
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    @router.get("/api/v6/favorites")
    def v6_get_favs(request: Request):
        u = require_user(request)
        return {"ok": True, "items": STATE.get("v6_favorites", {}).get(u["username"].lower(), [])}

    @router.post("/api/v6/favorites/toggle")
    async def v6_toggle_fav(request: Request):
        u = require_user(request)
        fid = str((await request.json()).get("id") or "").strip()
        uname = u["username"].lower()
        with STATE_LOCK:
            favs = STATE.setdefault("v6_favorites", {}).setdefault(uname, [])
            if fid in favs:
                favs.remove(fid)
            else:
                favs.append(fid)
        save_state(STATE, sync_hf=False)
        return {"ok": True, "items": favs}

    @router.post("/api/v6/prefs")
    async def v6_save_prefs(request: Request):
        u = require_user(request)
        body = await request.json()
        uname = u["username"].lower()
        with STATE_LOCK:
            cur = STATE.setdefault("v6_prefs", {}).setdefault(uname, {})
            for k in ("theme", "sound_fx", "reduce_motion", "focus_mode"):
                if k in body:
                    cur[k] = body[k]
        save_state(STATE, sync_hf=False)
        return {"ok": True, "prefs": cur}

    # ==================== MÉDIA (RYCHLÉ V OS) ====================
    @router.get("/api/v6/media")
    def v6_media_scan(request: Request):
        _m = _get_main_mod()
        u = require_user(request)
        can_access = getattr(_m, "can_access_item", lambda usr, it: True)
        progress_map = STATE.get("v6_media_progress", {}).get(u["username"].lower(), {})
        all_files = [f for f in STATE.get("files", []) if f.get("type") == "file" and not f.get("trashed") and not f.get("encrypted") and can_access(u, f)]
        sub_lookup = {}
        for f in all_files:
            low = f["name"].lower()
            if low.endswith((".srt", ".vtt")):
                sub_lookup[(f.get("parent_id") or "", low.rsplit(".", 1)[0])] = f["id"]
        audios, videos, images = [], [], []
        for f in all_files:
            low = f["name"].lower()
            url = "/api/media/stream/" + f["id"]
            row = {"id": f["id"], "name": f["name"], "size_bytes": int(f.get("size_bytes", 0)), "url": url, "progress": progress_map.get(f["id"])}
            if low.endswith((".mp3", ".wav", ".ogg", ".m4a", ".flac")):
                audios.append(row)
            elif low.endswith((".mp4", ".webm", ".mov", ".mkv")):
                sub_id = sub_lookup.get((f.get("parent_id") or "", low.rsplit(".", 1)[0]))
                if sub_id:
                    row["subtitle_url"] = "/api/v6/subtitles/" + sub_id + ".vtt"
                videos.append(row)
            elif low.endswith((".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg")):
                images.append(row)
        return {"ok": True, "audio": audios, "video": videos, "images": images}

    @router.get("/api/v6/subtitles/{file_id}.vtt")
    def v6_subtitle_vtt(file_id: str, request: Request):
        require_user(request)
        item = next((f for f in STATE.get("files", []) if f["id"] == file_id and f.get("type") == "file"), None)
        if not item:
            raise HTTPException(status_code=404)
        return Response(content=_srt_to_vtt(_read_item_bytes(item).decode("utf-8", errors="ignore")), media_type="text/vtt; charset=utf-8")

    @router.post("/api/v6/media/progress")
    async def v6_media_progress(request: Request):
        u = require_user(request)
        body = await request.json()
        fid = str(body.get("id") or "").strip()
        if not fid:
            raise HTTPException(status_code=400)
        with STATE_LOCK:
            STATE.setdefault("v6_media_progress", {}).setdefault(u["username"].lower(), {})[fid] = {
                "position": round(float(body.get("position") or 0), 1),
                "duration": round(float(body.get("duration") or 0), 1),
                "updated_at": now_iso(),
            }
        save_state(STATE, sync_hf=False)
        return {"ok": True}

    # ==================== VFS AKCE & STREAMOVANÝ ZIP ====================
    @router.post("/api/v6/vfs/action")
    async def v6_vfs_action(request: Request):
        u = require_user(request)
        body = await request.json()
        op = str(body.get("op") or "").strip().lower()
        fid = str(body.get("id") or "").strip()
        item = next((f for f in STATE.get("files", []) if f["id"] == fid), None)
        if not item:
            raise HTTPException(status_code=404, detail="Položka nenalezena")
        if op == "rename":
            new_name = str(body.get("name") or "").strip()
            if not new_name:
                raise HTTPException(status_code=400)
            with STATE_LOCK:
                item["name"], item["updated_at"] = os.path.basename(new_name), now_iso()
        elif op == "move":
            target_pid = body.get("target_parent_id") or None
            if target_pid == fid:
                raise HTTPException(status_code=400)
            with STATE_LOCK:
                item["parent_id"], item["updated_at"] = target_pid, now_iso()
        elif op == "copy":
            if item.get("type") != "file":
                raise HTTPException(status_code=400)
            clone = dict(item)
            clone["id"] = "file_" + uuid.uuid4().hex[:8]
            clone["name"] = str(body.get("name") or ("Kopie - " + item["name"]))
            clone["parent_id"] = body.get("target_parent_id") if "target_parent_id" in body else item.get("parent_id")
            clone["share_token"] = uuid.uuid4().hex[:10]
            clone["created_at"] = clone["updated_at"] = now_iso()
            with STATE_LOCK:
                STATE["files"].append(clone)
        elif op == "restore":
            with STATE_LOCK:
                item["trashed"], item["updated_at"] = False, now_iso()
        else:
            raise HTTPException(status_code=400)
        save_state(STATE, sync_hf=True)
        add_audit(u["username"], "VFS_" + op.upper(), "INFO", item["name"])
        return {"ok": True}

    @router.get("/api/v6/vfs/zip")
    def v6_vfs_zip(request: Request, folder_id: Optional[str] = None, ids: Optional[str] = None):
        _m = _get_main_mod()
        u = require_user(request)
        can_access = getattr(_m, "can_access_item", lambda usr, it: True)
        all_items = [f for f in STATE.get("files", []) if not f.get("trashed") and can_access(u, f)]
        by_id = {f["id"]: f for f in all_items}
        entries: List[tuple] = []

        def _collect(item_id: str, prefix: str = ""):
            it = by_id.get(item_id)
            if not it:
                return
            if it["type"] == "file":
                if not it.get("encrypted"):
                    entries.append((prefix + it["name"], it))
            else:
                for ch in all_items:
                    if (ch.get("parent_id") or None) == item_id:
                        _collect(ch["id"], prefix + it["name"] + "/")

        if ids:
            for iid in [x.strip() for x in ids.split(",") if x.strip()]:
                _collect(iid, "")
            zip_name = "vaultgrid_export.zip"
        elif folder_id and folder_id in by_id:
            _collect(folder_id, "")
            zip_name = by_id[folder_id]["name"] + ".zip"
        else:
            for it in all_items:
                if (it.get("parent_id") or None) is None:
                    _collect(it["id"], "")
            zip_name = "vaultdrive_root.zip"

        spool = tempfile.SpooledTemporaryFile(max_size=32 * 1024 * 1024)
        with zipfile.ZipFile(spool, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for arc_path, f_item in entries[:250]:
                try:
                    zf.writestr(arc_path, _read_item_bytes(f_item))
                except Exception:
                    continue
        spool.seek(0)

        def _iter():
            try:
                while True:
                    chunk = spool.read(65536)
                    if not chunk:
                        break
                    yield chunk
            finally:
                spool.close()

        safe_zip = re.sub(r"[^a-zA-Z0-9._-]", "_", zip_name)
        return StreamingResponse(_iter(), media_type="application/zip", headers={"Content-Disposition": 'attachment; filename="' + safe_zip + '"'})

    # ==================== TRVALÉ SDÍLECÍ ODKAZY (SQLITE + /s/ + /share/) ====================
    @router.get("/api/v6/share/list")
    def v6_share_list(request: Request):
        u = require_user(request)
        with _get_conn() as conn:
            rows = conn.execute("SELECT slug, file_id, owner, expires_at, max_downloads, downloads, created_at FROM v6_shares ORDER BY created_at DESC LIMIT 100").fetchall()
        out = [dict(r) for r in rows if _can_see(u, r["owner"])]
        return {"ok": True, "shares": out}

    @router.delete("/api/v6/share/{slug}")
    def v6_share_revoke(slug: str, request: Request):
        u = require_user(request)
        with _get_conn() as conn:
            row = conn.execute("SELECT owner FROM v6_shares WHERE lower(slug)=?", (slug.lower(),)).fetchone()
            if row and not _can_see(u, row["owner"]):
                raise HTTPException(status_code=403)
            conn.execute("DELETE FROM v6_shares WHERE lower(slug)=?", (slug.lower(),))
            conn.commit()
        STATE.get("v6_shares", {}).pop(slug.lower(), None)
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    @router.post("/api/v6/share/create")
    async def v6_share_create(request: Request):
        u = require_user(request)
        body = await request.json()
        fid = str(body.get("file_id") or "").strip()
        item = next((f for f in STATE.get("files", []) if f["id"] == fid and f.get("type") == "file"), None)
        if not item:
            raise HTTPException(status_code=404, detail="Soubor nenalezen")
        hours = int(body.get("hours") or 0)
        max_dl = int(body.get("max_downloads") or 0)
        password = str(body.get("password") or "").strip()
        slug = secrets.token_urlsafe(6).replace("-", "").replace("_", "")[:8].lower()
        exp_iso = (datetime.now(timezone.utc) + timedelta(hours=hours)).isoformat() if hours > 0 else ""
        pw_hash = hashlib.sha256(password.encode("utf-8")).hexdigest() if password else ""
        created = now_iso()

        with _get_conn() as conn:
            conn.execute(
                "INSERT INTO v6_shares (slug, file_id, owner, password_hash, expires_at, max_downloads, downloads, created_at) VALUES (?,?,?,?,?,?,?,?)",
                (slug, fid, u["username"], pw_hash, exp_iso, max_dl, 0, created),
            )
            conn.commit()
        with STATE_LOCK:
            STATE.setdefault("v6_shares", {})[slug] = {
                "slug": slug, "file_id": fid, "owner": u["username"],
                "password_hash": pw_hash, "expires_at": exp_iso, "max_downloads": max_dl, "downloads": 0, "created_at": created,
            }
        save_state(STATE, sync_hf=True)
        add_audit(u["username"], "SHARE_CREATE", "INFO", "Sdílený odkaz /s/" + slug + " (" + item["name"] + ")")
        return {"ok": True, "slug": slug, "url": "/s/" + slug}

    @router.get("/s/{slug}", response_class=HTMLResponse)
    @router.get("/share/{slug}", response_class=HTMLResponse)
    def v6_share_page(slug: str):
        sh = _find_share(slug)
        if not sh or _is_expired(sh.get("expires_at", "")):
            return HTMLResponse("<body style='background:#05070C;color:#f8fafc;font-family:Inter,sans-serif;display:grid;place-items:center;min-height:100vh;margin:0;'><h2>Odkaz vypršel nebo neexistuje</h2></body>", status_code=404)
        if int(sh.get("max_downloads") or 0) > 0 and int(sh.get("downloads") or 0) >= int(sh["max_downloads"]):
            return HTMLResponse("<body style='background:#05070C;color:#f8fafc;font-family:Inter,sans-serif;display:grid;place-items:center;min-height:100vh;margin:0;'><h2>Limit stažení byl vyčerpán</h2></body>", status_code=410)
        item = next((f for f in STATE.get("files", []) if f["id"] == sh["file_id"] and not f.get("trashed")), None)
        if not item:
            return HTMLResponse("<body style='background:#05070C;color:#f8fafc;font-family:Inter,sans-serif;display:grid;place-items:center;min-height:100vh;margin:0;'><h2>Soubor již neexistuje</h2></body>", status_code=404)
        need_pw = bool(sh.get("password_hash"))
        rem = (str(int(sh["max_downloads"]) - int(sh["downloads"])) + "× zbývá") if int(sh.get("max_downloads") or 0) > 0 else "Neomezeně"
        size_mb = round(int(item.get("size_bytes", 0)) / (1024 * 1024), 2)
        pw_inp = '<input class="inp" type="password" name="password" placeholder="Zadej heslo pro stažení" required>' if need_pw else ""
        return HTMLResponse(
            '<!DOCTYPE html><html lang="cs"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>' + html.escape(item["name"]) + ' — VaultGrid Share</title>'
            '<style>body{margin:0;min-height:100vh;display:grid;place-items:center;background:#05070C;color:#f8fafc;font-family:Inter,system-ui,sans-serif;}'
            '.card{width:min(420px,92vw);padding:28px;border-radius:20px;background:#0d121e;border:1px solid rgba(255,255,255,0.12);}'
            '.inp{width:100%;box-sizing:border-box;padding:11px;border-radius:10px;background:#03050a;border:1px solid rgba(255,255,255,0.16);color:#fff;margin:10px 0;}'
            '.btn{width:100%;padding:12px;border-radius:10px;border:none;background:linear-gradient(135deg,#38BDF8,#6366F1);color:#fff;font-weight:800;cursor:pointer;font-size:14px;}</style></head>'
            '<body><div class="card"><div style="font-size:11px;font-weight:800;color:#38BDF8;">VAULTGRID SECURE SHARE</div>'
            '<h2 style="margin:8px 0 4px;word-break:break-word;">' + html.escape(item["name"]) + '</h2>'
            '<div style="font-size:12.5px;color:#94A3B8;margin-bottom:18px;">Velikost: ' + str(size_mb) + ' MB • Stažení: ' + html.escape(rem) + '</div>'
            '<form method="POST" action="/s/' + html.escape(sh["slug"]) + '/download">' + pw_inp + '<button class="btn" type="submit">Stáhnout soubor</button></form></div></body></html>'
        )

    @router.post("/s/{slug}/download")
    @router.post("/share/{slug}/download")
    async def v6_share_download(slug: str, password: str = Form("")):
        sh = _find_share(slug)
        if not sh or _is_expired(sh.get("expires_at", "")):
            raise HTTPException(status_code=404, detail="Odkaz vypršel")
        if int(sh.get("max_downloads") or 0) > 0 and int(sh.get("downloads") or 0) >= int(sh["max_downloads"]):
            raise HTTPException(status_code=410, detail="Limit stažení vyčerpán")
        if sh.get("password_hash") and hashlib.sha256(password.strip().encode("utf-8")).hexdigest() != sh["password_hash"]:
            raise HTTPException(status_code=403, detail="Chybné heslo")
        item = next((f for f in STATE.get("files", []) if f["id"] == sh["file_id"] and not f.get("trashed")), None)
        if not item:
            raise HTTPException(status_code=404, detail="Soubor nenalezen")
        with _get_conn() as conn:
            conn.execute("UPDATE v6_shares SET downloads = downloads + 1 WHERE lower(slug)=?", (sh["slug"].lower(),))
            conn.commit()
        if sh["slug"].lower() in STATE.get("v6_shares", {}):
            STATE["v6_shares"][sh["slug"].lower()]["downloads"] = int(STATE["v6_shares"][sh["slug"].lower()].get("downloads", 0)) + 1
        return _stream_item_response(item, as_attachment=True)

    # ==================== TRVALÉ VAULTDROP UPLOAD PORTÁLY (SQLITE) ====================
    @router.get("/api/v6/dropzone/list")
    def v6_dropzone_list(request: Request):
        u = require_user(request)
        with _get_conn() as conn:
            rows = conn.execute("SELECT id, slug, title, folder_id, owner, has_pin, uploads_count, expires_at, created_at FROM v6_dropzones ORDER BY created_at DESC LIMIT 50").fetchall()
        return {"ok": True, "dropzones": [dict(r) for r in rows if _can_see(u, r["owner"])]}

    @router.post("/api/v6/dropzone/create")
    async def v6_dropzone_create(request: Request):
        u = require_user(request)
        body = await request.json()
        title = str(body.get("title") or "Příjem souborů").strip()[:80]
        folder_id = str(body.get("folder_id") or "")
        pin = str(body.get("pin") or "").strip()
        hours = int(body.get("hours") or 168)
        slug = secrets.token_urlsafe(5).replace("-", "").replace("_", "")[:7].lower()
        pin_hash = hashlib.sha256(pin.encode("utf-8")).hexdigest() if pin else ""
        exp = (datetime.now(timezone.utc) + timedelta(hours=hours)).isoformat() if hours > 0 else ""
        dz_id = "dz_" + uuid.uuid4().hex[:8]
        created = now_iso()
        with _get_conn() as conn:
            conn.execute(
                "INSERT INTO v6_dropzones (id, slug, title, folder_id, owner, pin_hash, has_pin, uploads_count, expires_at, created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                (dz_id, slug, title, folder_id, u["username"], pin_hash, 1 if pin else 0, 0, exp, created),
            )
            conn.commit()
        add_audit(u["username"], "DROPZONE_CREATE", "INFO", "Vytvořen VaultDrop /drop/" + slug)
        return {"ok": True, "url": "/drop/" + slug, "dropzone": {"id": dz_id, "slug": slug, "title": title, "has_pin": bool(pin), "uploads_count": 0}}

    @router.delete("/api/v6/dropzone/{dz_id}")
    def v6_dropzone_del(dz_id: str, request: Request):
        u = require_user(request)
        with _get_conn() as conn:
            row = conn.execute("SELECT owner FROM v6_dropzones WHERE id=?", (dz_id,)).fetchone()
            if row and not _can_see(u, row["owner"]):
                raise HTTPException(status_code=403)
            conn.execute("DELETE FROM v6_dropzones WHERE id=?", (dz_id,))
            conn.commit()
        return {"ok": True}

    @router.get("/drop/{slug}", response_class=HTMLResponse)
    def v6_dropzone_page(slug: str):
        with _get_conn() as conn:
            row = conn.execute("SELECT * FROM v6_dropzones WHERE lower(slug)=?", (slug.lower(),)).fetchone()
        dz = dict(row) if row else None
        if not dz or _is_expired(dz.get("expires_at", "")):
            return HTMLResponse("<body style='background:#05070C;color:#f8fafc;font-family:Inter,sans-serif;display:grid;place-items:center;min-height:100vh;margin:0;'><h2>Upload portál neexistuje nebo vypršel</h2></body>", status_code=404)
        pin_html = '<input class="inp" id="dz-pin" type="password" placeholder="PIN / Heslo pro nahrání">' if dz.get("has_pin") else ""
        esc_slug = html.escape(dz["slug"])
        return HTMLResponse(
            '<!DOCTYPE html><html lang="cs"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>' + html.escape(dz["title"]) + ' — VaultDrop</title>'
            '<style>body{margin:0;min-height:100vh;display:grid;place-items:center;background:#05070C;color:#f8fafc;font-family:Inter,system-ui,sans-serif;}'
            '.card{width:min(480px,92vw);padding:28px;border-radius:22px;background:#0d121e;border:1px solid rgba(255,255,255,0.12);}'
            '.drop{border:2px dashed rgba(56,189,248,0.4);border-radius:16px;padding:28px 16px;text-align:center;margin:14px 0;cursor:pointer;background:rgba(56,189,248,0.04);}'
            '.inp{width:100%;box-sizing:border-box;padding:11px;border-radius:10px;background:#03050a;border:1px solid rgba(255,255,255,0.16);color:#fff;margin-bottom:10px;}'
            '.btn{width:100%;padding:12px;border-radius:10px;border:none;background:linear-gradient(135deg,#22C55E,#10B981);color:#031108;font-weight:800;cursor:pointer;font-size:14px;}</style></head>'
            '<body><div class="card"><div style="font-size:11px;font-weight:800;color:#38BDF8;">VAULTDROP SECURE PORTAL</div>'
            '<h2 style="margin:8px 0 4px;">' + html.escape(dz["title"]) + '</h2>'
            '<div style="font-size:12.5px;color:#94A3B8;">Příjemce: ' + html.escape(dz["owner"]) + '</div>'
            '<div class="drop" onclick="document.getElementById(\'dz-f\').click()"><strong id="dz-lbl">Klikni nebo přetáhni soubory</strong><input id="dz-f" type="file" multiple style="display:none" onchange="document.getElementById(\'dz-lbl\').textContent=this.files.length+\' souborů vybráno\'"></div>'
            + pin_html + '<button class="btn" onclick="up()">Nahrát soubory</button><div id="dz-st" style="margin-top:12px;font-size:12.5px;color:#94A3B8;"></div>'
            '<script>async function up(){const files=document.getElementById("dz-f").files;if(!files.length)return alert("Vyber soubory");const pin=document.getElementById("dz-pin")?document.getElementById("dz-pin").value:"";const st=document.getElementById("dz-st");for(const f of files){st.textContent="Nahrávám "+f.name+"...";const fd=new FormData();fd.append("file",f);fd.append("pin",pin);const r=await fetch("/drop/' + esc_slug + '/upload",{method:"POST",body:fd});if(!r.ok){st.style.color="#EF4444";st.textContent="Chyba: "+await r.text();return;}}st.style.color="#22C55E";st.textContent="Hotovo! Doručeno.";}</script></div></body></html>'
        )

    @router.post("/drop/{slug}/upload")
    async def v6_dropzone_upload(slug: str, file: UploadFile = File(...), pin: str = Form("")):
        _m = _get_main_mod()
        with _get_conn() as conn:
            row = conn.execute("SELECT * FROM v6_dropzones WHERE lower(slug)=?", (slug.lower(),)).fetchone()
        dz = dict(row) if row else None
        if not dz or _is_expired(dz.get("expires_at", "")):
            raise HTTPException(status_code=404, detail="Portál vypršel")
        if dz.get("pin_hash") and hashlib.sha256(pin.strip().encode("utf-8")).hexdigest() != dz["pin_hash"]:
            raise HTTPException(status_code=403, detail="Neplatný PIN")

        raw = await file.read()
        safe_name = os.path.basename(file.filename or "drop_file.bin")
        fid = "file_" + uuid.uuid4().hex[:8]
        blob_dir = getattr(_m, "LOCAL_BLOB_DIR", "/tmp")
        os.makedirs(blob_dir, exist_ok=True)
        local_path = os.path.join(blob_dir, fid + "_" + safe_name)
        with open(local_path, "wb") as fp:
            fp.write(raw)

        upload_raid = ctx.get("_upload_blob_with_raid1")
        is_raid = ctx.get("is_folder_raid1")
        dest_pid = dz.get("folder_id") or None
        hf_info = upload_raid(local_path, fid, safe_name, raid1=is_raid(dest_pid) if is_raid else False) if upload_raid else {}
        item = {
            "id": fid, "name": safe_name, "type": "file",
            "mime": file.content_type or mimetypes.guess_type(safe_name)[0] or "application/octet-stream",
            "parent_id": dest_pid, "slug": re.sub(r"[^a-z0-9-]", "-", safe_name.lower().rsplit(".", 1)[0]).strip("-"),
            "locked": False, "encrypted": False, "trashed": False, "acl": "private",
            "allowed_users": [dz["owner"]], "tags": ["vaultdrop"], "share_token": uuid.uuid4().hex[:10],
            "size_bytes": len(raw), "hf_repo": hf_info.get("hf_repo", ""), "hf_path": hf_info.get("hf_path", ""),
            "local_path": local_path, "versions": [], "created_at": now_iso(), "updated_at": now_iso(),
        }
        with STATE_LOCK:
            STATE["files"].append(item)
        with _get_conn() as conn:
            conn.execute("UPDATE v6_dropzones SET uploads_count = uploads_count + 1 WHERE id=?", (dz["id"],))
            conn.commit()
        idx_fn = ctx.get("index_item_for_ai")
        if idx_fn:
            idx_fn(item, raw)
        save_state(STATE, sync_hf=True)
        add_audit("drop:" + slug, "VAULTDROP_UPLOAD", "INFO", "Doručen soubor " + safe_name)
        return {"ok": True, "id": fid, "name": safe_name}

    # ==================== NETLAB (SSL/HTTP/DNS) & WEBHOOK & PRAVIDLA ====================
    @router.post("/api/v6/netlab/probe")
    async def v6_netlab_probe(request: Request):
        require_user(request)
        raw_url = str((await request.json()).get("url") or "").strip()
        if not raw_url.startswith(("http://", "https://")):
            raw_url = "https://" + raw_url
        parsed = urllib.parse.urlparse(raw_url)
        host = parsed.hostname
        if not host:
            raise HTTPException(status_code=400, detail="Neplatná doména")
        if not _is_public_host(host):
            raise HTTPException(status_code=403, detail="Interní adresa zakázána (SSRF ochrana)")
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        resolved_ips = sorted({info[4][0] for info in socket.getaddrinfo(host, port)})
        ssl_info: Dict[str, Any] = {"enabled": parsed.scheme == "https"}
        if parsed.scheme == "https":
            try:
                s_ctx = ssl.create_default_context()
                with socket.create_connection((host, port), timeout=5) as sock:
                    with s_ctx.wrap_socket(sock, server_hostname=host) as ssock:
                        cert = ssock.getpeercert()
                        na = cert.get("notAfter", "")
                        dl = (datetime.strptime(na, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc) - datetime.now(timezone.utc)).days if na else None
                        iss = dict(x[0] for x in cert.get("issuer", ()))
                        ssl_info = {"enabled": True, "valid": True, "issuer": iss.get("organizationName") or iss.get("commonName") or "OK", "expires": na, "days_left": dl, "protocol": ssock.version()}
            except Exception as exc:
                ssl_info = {"enabled": True, "valid": False, "error": str(exc)[:160]}
        t0 = time.perf_counter()
        try:
            with urllib.request.urlopen(urllib.request.Request(raw_url, headers={"User-Agent": "VaultGrid-NetLab/1.0"}), timeout=6) as resp:
                http_info = {"status": resp.status, "latency_ms": round((time.perf_counter() - t0) * 1000, 1)}
        except urllib.error.HTTPError as herr:
            http_info = {"status": herr.code, "latency_ms": round((time.perf_counter() - t0) * 1000, 1), "error": str(herr.reason)}
        except Exception as exc:
            http_info = {"status": 0, "latency_ms": round((time.perf_counter() - t0) * 1000, 1), "error": str(exc)[:160]}
        return {"ok": True, "host": host, "ips": resolved_ips, "ssl": ssl_info, "http": http_info}

    @router.post("/api/v6/webhook/create")
    def v6_webhook_create(request: Request):
        u = require_user(request)
        wid = secrets.token_hex(5)
        with STATE_LOCK:
            STATE.setdefault("v6_webhooks", {})[wid] = {"owner": u["username"], "events": []}
        return {"ok": True, "hook_id": wid, "url": "/wh/" + wid}

    @router.api_route("/wh/{hook_id}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
    async def v6_webhook_catch(hook_id: str, request: Request):
        box = STATE.get("v6_webhooks", {}).get(hook_id)
        if box is None:
            raise HTTPException(status_code=404)
        ev = {"id": uuid.uuid4().hex[:6], "method": request.method, "ip": request.client.host if request.client else "", "query": dict(request.query_params), "body": (await request.body()).decode("utf-8", errors="ignore")[:8000], "at": now_iso()}
        with STATE_LOCK:
            box["events"].insert(0, ev)
            box["events"] = box["events"][:30]
        return {"ok": True, "captured": ev["id"]}

    @router.get("/api/v6/webhook/{hook_id}")
    def v6_webhook_read(hook_id: str, request: Request):
        require_user(request)
        box = STATE.get("v6_webhooks", {}).get(hook_id)
        if box is None:
            raise HTTPException(status_code=404)
        return {"ok": True, "events": box.get("events", [])}

    @router.get("/api/v6/rules")
    def v6_rules_list(request: Request):
        require_user(request)
        return {"ok": True, "rules": STATE.get("vault_rules", [])}

    @router.post("/api/v6/rules")
    async def v6_rules_add(request: Request):
        u = require_user(request)
        body = await request.json()
        ext = str(body.get("ext") or "").strip().lower().lstrip(".")
        dest = str(body.get("dest_folder") or "").strip()
        tag = str(body.get("add_tag") or "").strip().lstrip("#").lower()
        if not (ext or dest or tag):
            raise HTTPException(status_code=400)
        rec = {"id": "rule_" + uuid.uuid4().hex[:6], "ext": ext, "src_folder": str(body.get("src_folder") or "").strip(), "dest_folder": dest, "add_tag": tag, "created_at": now_iso()}
        with STATE_LOCK:
            STATE.setdefault("vault_rules", []).append(rec)
        save_state(STATE, sync_hf=True)
        return {"ok": True, "rule": rec}

    @router.delete("/api/v6/rules/{rid}")
    def v6_rules_del(rid: str, request: Request):
        require_user(request)
        with STATE_LOCK:
            STATE["vault_rules"] = [r for r in STATE.get("vault_rules", []) if r.get("id") != rid]
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    @router.post("/api/v6/rules/run")
    def v6_rules_run(request: Request):
        _m = _get_main_mod()
        u = require_user(request)
        apply_fn = getattr(_m, "apply_vault_rules", None)
        moved = 0
        if apply_fn:
            with STATE_LOCK:
                for f in STATE.get("files", []):
                    if f.get("type") != "file" or f.get("trashed"):
                        continue
                    dest_pid, tags = apply_fn(f["name"], f.get("parent_id"))
                    if dest_pid != f.get("parent_id"):
                        f["parent_id"] = dest_pid
                        moved += 1
                    for t in tags:
                        if t not in f.setdefault("tags", []):
                            f["tags"].append(t)
                            moved += 1
            save_state(STATE, sync_hf=True)
        add_audit(u["username"], "RULES_RUN", "INFO", "Aplikováno: " + str(moved))
        return {"ok": True, "updated": moved}

    app.include_router(router)
