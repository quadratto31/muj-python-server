import os
import re
import io
import ssl
import time
import uuid
import socket
import zipfile
import hashlib
import secrets
import tempfile
import mimetypes
import ipaddress
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Request, HTTPException, UploadFile, File, Form
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse, Response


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


def register_os_v6_api(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    STATE_LOCK = ctx["STATE_LOCK"]
    require_user = ctx["require_user"]
    save_state = ctx["save_state"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]
    _read_item_bytes = ctx["_read_item_bytes"]

    STATE.setdefault("v6_notes", [
        {
            "id": "note_welcome",
            "owner": "admin",
            "title": "Vítej ve VaultNotes Wiki",
            "content": "# VaultGrid Suite\n\nToto je tvůj soukromý **Markdown editor** s okamžitým náhledem.\n\n- [x] Titanium Glass rozhraní\n- [x] Dual-Pane VaultDrive VFS\n- [ ] Vyzkoušej VaultDrop portál, ZIP export nebo SSL probe!",
            "updated_at": now_iso(),
        }
    ])
    STATE.setdefault("v6_kanban", [
        {"id": "kb_1", "owner": "admin", "title": "Otestovat P2P WebRTC stream", "col": "doing", "priority": "high", "tag": "Remote"},
        {"id": "kb_2", "owner": "admin", "title": "Nastavit VaultDrop upload portál", "col": "todo", "priority": "med", "tag": "Storage"},
        {"id": "kb_3", "owner": "admin", "title": "Zapnout WORM zálohy dokumentů", "col": "done", "priority": "low", "tag": "Security"},
    ])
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

    # ==================== VAULTNOTES PRO ====================
    @router.get("/api/v6/notes")
    def v6_list_notes(request: Request):
        u = require_user(request)
        notes = [n for n in STATE.get("v6_notes", []) if _can_see(u, n.get("owner", ""))]
        return {"ok": True, "notes": notes}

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
                existing["title"] = title
                existing["content"] = content
                existing["updated_at"] = now_iso()
                rec = existing
            else:
                rec = {
                    "id": f"note_{uuid.uuid4().hex[:8]}",
                    "owner": u["username"],
                    "title": title,
                    "content": content,
                    "updated_at": now_iso(),
                }
                notes.insert(0, rec)
        save_state(STATE, sync_hf=True)
        return {"ok": True, "note": rec}

    @router.delete("/api/v6/notes/{nid}")
    def v6_del_note(nid: str, request: Request):
        u = require_user(request)
        with STATE_LOCK:
            STATE["v6_notes"] = [
                n for n in STATE.get("v6_notes", [])
                if not (n["id"] == nid and _can_see(u, n.get("owner", "")))
            ]
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    # ==================== VAULTBOARD ====================
    @router.get("/api/v6/kanban")
    def v6_list_kanban(request: Request):
        u = require_user(request)
        tasks = [t for t in STATE.get("v6_kanban", []) if _can_see(u, t.get("owner", ""))]
        return {"ok": True, "tasks": tasks}

    @router.post("/api/v6/kanban")
    async def v6_save_kanban(request: Request):
        u = require_user(request)
        body = await request.json()
        tid = str(body.get("id") or "").strip()
        col = str(body.get("col") or "todo")
        if col not in ("backlog", "todo", "doing", "done"):
            col = "todo"
        prio = str(body.get("priority") or "med")
        if prio not in ("low", "med", "high"):
            prio = "med"
        with STATE_LOCK:
            tasks = STATE.setdefault("v6_kanban", [])
            existing = next((t for t in tasks if t["id"] == tid), None) if tid else None
            if existing:
                if not _can_see(u, existing.get("owner", "")):
                    raise HTTPException(status_code=403)
                if body.get("title"):
                    existing["title"] = str(body["title"]).strip()[:120]
                existing["col"] = col
                existing["priority"] = prio
                if "tag" in body:
                    existing["tag"] = str(body["tag"]).strip()[:24]
                rec = existing
            else:
                rec = {
                    "id": f"kb_{uuid.uuid4().hex[:8]}",
                    "owner": u["username"],
                    "title": str(body.get("title") or "Úkol").strip()[:120],
                    "col": col,
                    "priority": prio,
                    "tag": str(body.get("tag") or "General").strip()[:24],
                    "created_at": now_iso(),
                }
                tasks.insert(0, rec)
        save_state(STATE, sync_hf=True)
        return {"ok": True, "task": rec}

    @router.delete("/api/v6/kanban/{tid}")
    def v6_del_kanban(tid: str, request: Request):
        u = require_user(request)
        with STATE_LOCK:
            STATE["v6_kanban"] = [
                t for t in STATE.get("v6_kanban", [])
                if not (t["id"] == tid and _can_see(u, t.get("owner", "")))
            ]
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    # ==================== VAULTCAL ====================
    @router.get("/api/v6/calendar")
    def v6_list_cal(request: Request):
        u = require_user(request)
        evs = [e for e in STATE.get("v6_calendar", []) if _can_see(u, e.get("owner", ""))]
        return {"ok": True, "events": evs}

    @router.post("/api/v6/calendar")
    async def v6_add_cal(request: Request):
        u = require_user(request)
        body = await request.json()
        date_str = str(body.get("date") or "")[:10]
        title = str(body.get("title") or "").strip()[:100]
        if not date_str or not title:
            raise HTTPException(status_code=400, detail="Zadej datum a název události.")
        rec = {
            "id": f"ev_{uuid.uuid4().hex[:8]}",
            "owner": u["username"],
            "date": date_str,
            "time": str(body.get("time") or "")[:8],
            "title": title,
            "color": str(body.get("color") or "cyan")[:16],
        }
        with STATE_LOCK:
            STATE.setdefault("v6_calendar", []).append(rec)
        save_state(STATE, sync_hf=True)
        return {"ok": True, "event": rec}

    @router.delete("/api/v6/calendar/{eid}")
    def v6_del_cal(eid: str, request: Request):
        u = require_user(request)
        with STATE_LOCK:
            STATE["v6_calendar"] = [
                e for e in STATE.get("v6_calendar", [])
                if not (e["id"] == eid and _can_see(u, e.get("owner", "")))
            ]
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    # ==================== FAVORITES & PREFS ====================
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

    # ==================== MÉDIA + TITULKY + WATCH PROGRESS ====================
    @router.get("/api/v6/media")
    def v6_media_scan(request: Request):
        import main as _m
        u = require_user(request)
        can_access = getattr(_m, "can_access_item", lambda usr, it: True)
        uname = u["username"].lower()
        progress_map = STATE.get("v6_media_progress", {}).get(uname, {})
        all_files = [
            f for f in STATE.get("files", [])
            if f.get("type") == "file" and not f.get("trashed") and not f.get("encrypted") and can_access(u, f)
        ]

        sub_lookup = {}
        for f in all_files:
            low = f["name"].lower()
            if low.endswith((".srt", ".vtt")):
                stem = low.rsplit(".", 1)[0]
                sub_lookup[(f.get("parent_id") or "", stem)] = f["id"]

        audios, videos, images = [], [], []
        for f in all_files:
            low = f["name"].lower()
            url = f"/api/delta/stream/{f['id']}" if f.get("is_delta") else f"/api/files/raw/{f['id']}?token={f.get('share_token', '')}"
            row = {
                "id": f["id"],
                "name": f["name"],
                "size_bytes": int(f.get("size_bytes", 0)),
                "url": url,
                "progress": progress_map.get(f["id"]),
            }
            if low.endswith((".mp3", ".wav", ".ogg", ".m4a", ".flac")):
                audios.append(row)
            elif low.endswith((".mp4", ".webm", ".mov", ".mkv")):
                stem = low.rsplit(".", 1)[0]
                sub_id = sub_lookup.get((f.get("parent_id") or "", stem))
                if sub_id:
                    row["subtitle_url"] = f"/api/v6/subtitles/{sub_id}.vtt"
                videos.append(row)
            elif low.endswith((".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg")):
                images.append(row)
        return {"ok": True, "audio": audios, "video": videos, "images": images}

    @router.get("/api/v6/subtitles/{file_id}.vtt")
    def v6_subtitle_vtt(file_id: str, request: Request):
        require_user(request)
        item = next((f for f in STATE.get("files", []) if f["id"] == file_id and f.get("type") == "file"), None)
        if not item:
            raise HTTPException(status_code=404, detail="Titulky nenalezeny")
        raw = _read_item_bytes(item).decode("utf-8", errors="ignore")
        return Response(content=_srt_to_vtt(raw), media_type="text/vtt; charset=utf-8")

    @router.post("/api/v6/media/progress")
    async def v6_media_progress(request: Request):
        u = require_user(request)
        body = await request.json()
        fid = str(body.get("id") or "").strip()
        pos = float(body.get("position") or 0)
        dur = float(body.get("duration") or 0)
        if not fid:
            raise HTTPException(status_code=400)
        uname = u["username"].lower()
        with STATE_LOCK:
            STATE.setdefault("v6_media_progress", {}).setdefault(uname, {})[fid] = {
                "position": round(pos, 1),
                "duration": round(dur, 1),
                "updated_at": now_iso(),
            }
        save_state(STATE, sync_hf=False)
        return {"ok": True}

    # ==================== VFS MEGA AKCE: MOVE / COPY / RENAME / STREAM ZIP ====================
    @router.post("/api/v6/vfs/action")
    async def v6_vfs_action(request: Request):
        import main as _m
        u = require_user(request)
        body = await request.json()
        op = str(body.get("op") or "").strip().lower()
        fid = str(body.get("id") or "").strip()
        target_pid = body.get("target_parent_id") or None
        new_name = str(body.get("name") or "").strip()

        item = next((f for f in STATE.get("files", []) if f["id"] == fid), None)
        if not item:
            raise HTTPException(status_code=404, detail="Položka nenalezena")

        if op == "rename":
            if not new_name:
                raise HTTPException(status_code=400, detail="Zadej nový název")
            with STATE_LOCK:
                item["name"] = os.path.basename(new_name)
                item["updated_at"] = now_iso()
            add_audit(u["username"], "VFS_RENAME", "INFO", f"Přejmenováno na {item['name']}")
        elif op == "move":
            if target_pid == fid:
                raise HTTPException(status_code=400, detail="Nelze přesunout složku do sebe samé")
            with STATE_LOCK:
                item["parent_id"] = target_pid
                item["updated_at"] = now_iso()
            add_audit(u["username"], "VFS_MOVE", "INFO", f"Přesunuto '{item['name']}'")
        elif op == "copy":
            if item.get("type") != "file":
                raise HTTPException(status_code=400, detail="Kopírování je podporováno pro soubory")
            clone = dict(item)
            clone["id"] = f"file_{uuid.uuid4().hex[:8]}"
            clone["name"] = new_name or f"Kopie - {item['name']}"
            clone["parent_id"] = target_pid if "target_parent_id" in body else item.get("parent_id")
            clone["share_token"] = uuid.uuid4().hex[:10]
            clone["created_at"] = now_iso()
            clone["updated_at"] = now_iso()
            with STATE_LOCK:
                STATE["files"].append(clone)
            add_audit(u["username"], "VFS_COPY", "INFO", f"Zkopírováno '{clone['name']}'")
        elif op == "restore":
            with STATE_LOCK:
                item["trashed"] = False
                item["updated_at"] = now_iso()
        else:
            raise HTTPException(status_code=400, detail="Neznámá operace")

        save_state(STATE, sync_hf=True)
        return {"ok": True}

    @router.get("/api/v6/vfs/zip")
    def v6_vfs_zip(request: Request, folder_id: Optional[str] = None, ids: Optional[str] = None):
        import main as _m
        u = require_user(request)
        can_access = getattr(_m, "can_access_item", lambda usr, it: True)
        all_items = [f for f in STATE.get("files", []) if not f.get("trashed") and can_access(u, f)]
        by_id = {f["id"]: f for f in all_items}

        entries: List[tuple[str, Dict[str, Any]]] = []

        def _collect(item_id: str, prefix: str = ""):
            it = by_id.get(item_id)
            if not it:
                return
            if it["type"] == "file":
                if not it.get("encrypted"):
                    entries.append((f"{prefix}{it['name']}", it))
            else:
                sub_prefix = f"{prefix}{it['name']}/"
                for ch in all_items:
                    if (ch.get("parent_id") or None) == item_id:
                        _collect(ch["id"], sub_prefix)

        if ids:
            for iid in [x.strip() for x in ids.split(",") if x.strip()]:
                _collect(iid, "")
            zip_name = "vaultgrid_export.zip"
        elif folder_id and folder_id in by_id:
            _collect(folder_id, "")
            zip_name = f"{by_id[folder_id]['name']}.zip"
        else:
            for it in all_items:
                if (it.get("parent_id") or None) is None:
                    _collect(it["id"], "")
            zip_name = "vaultdrive_root.zip"

        spool = tempfile.SpooledTemporaryFile(max_size=32 * 1024 * 1024)
        with zipfile.ZipFile(spool, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for arc_path, f_item in entries[:250]:
                try:
                    data = _read_item_bytes(f_item)
                    zf.writestr(arc_path, data)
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
        return StreamingResponse(
            _iter(),
            media_type="application/zip",
            headers={"Content-Disposition": f'attachment; filename="{safe_zip}"'},
        )

    # ==================== CHYTRÉ SDÍLECÍ ODKAZY S HESLEM & EXPIRACÍ ====================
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
        slug = secrets.token_urlsafe(6).replace("-", "").replace("_", "")[:8]
        exp_iso = (datetime.now(timezone.utc) + timedelta(hours=hours)).isoformat() if hours > 0 else ""

        rec = {
            "slug": slug,
            "file_id": fid,
            "owner": u["username"],
            "password_hash": hashlib.sha256(password.encode("utf-8")).hexdigest() if password else "",
            "expires_at": exp_iso,
            "max_downloads": max_dl,
            "downloads": 0,
            "created_at": now_iso(),
        }
        with STATE_LOCK:
            STATE.setdefault("v6_shares", {})[slug] = rec
        save_state(STATE, sync_hf=True)
        add_audit(u["username"], "SHARE_CREATE", "INFO", f"Sdílený odkaz /s/{slug} ({item['name']})")
        return {"ok": True, "slug": slug, "url": f"/s/{slug}", "share": {k: v for k, v in rec.items() if k != "password_hash"}}

    @router.get("/s/{slug}", response_class=HTMLResponse)
    def v6_share_page(slug: str):
        sh = STATE.get("v6_shares", {}).get(slug)
        if not sh or _is_expired(sh.get("expires_at", "")):
            return HTMLResponse("<body style='background:#05070C;color:#f8fafc;font-family:Inter,sans-serif;display:grid;place-items:center;min-height:100vh;margin:0;'><h2>Odkaz vypršel nebo neexistuje</h2></body>", status_code=404)
        if sh.get("max_downloads", 0) > 0 and sh.get("downloads", 0) >= sh["max_downloads"]:
            return HTMLResponse("<body style='background:#05070C;color:#f8fafc;font-family:Inter,sans-serif;display:grid;place-items:center;min-height:100vh;margin:0;'><h2>Limit stažení tohoto odkazu byl vyčerpán</h2></body>", status_code=410)
        item = next((f for f in STATE.get("files", []) if f["id"] == sh["file_id"] and not f.get("trashed")), None)
        if not item:
            return HTMLResponse("<h2>Soubor již neexistuje</h2>", status_code=404)

        need_pw = bool(sh.get("password_hash"))
        rem = f"{sh['max_downloads'] - sh['downloads']}× zbývá" if sh.get("max_downloads", 0) > 0 else "Neomezeně"
        size_mb = round(int(item.get("size_bytes", 0)) / (1024 * 1024), 2)
        import html as _h
        return HTMLResponse(f"""<!DOCTYPE html><html lang="cs"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{_h.escape(item['name'])} — VaultGrid Share</title>
<style>body{{margin:0;min-height:100vh;display:grid;place-items:center;background:#05070C;color:#f8fafc;font-family:Inter,system-ui,sans-serif;}}
.card{{width:min(420px,92vw);padding:28px;border-radius:20px;background:#0d121e;border:1px solid rgba(255,255,255,0.12);box-shadow:0 24px 60px rgba(0,0,0,0.65);}}
.inp{{width:100%;box-sizing:border-box;padding:11px;border-radius:10px;background:#03050a;border:1px solid rgba(255,255,255,0.16);color:#fff;margin:10px 0;}}
.btn{{width:100%;padding:12px;border-radius:10px;border:none;background:linear-gradient(135deg,#38BDF8,#6366F1);color:#fff;font-weight:800;cursor:pointer;font-size:14px;}}
</style></head><body><div class="card">
<div style="font-size:11px;font-weight:800;color:#38BDF8;letter-spacing:0.06em;">VAULTGRID SECURE SHARE</div>
<h2 style="margin:8px 0 4px;word-break:break-word;">{_h.escape(item['name'])}</h2>
<div style="font-size:12.5px;color:#94A3B8;margin-bottom:18px;">Velikost: {size_mb} MB • Stažení: {_h.escape(rem)}</div>
<form method="POST" action="/s/{_h.escape(slug)}/download">
{('<input class="inp" type="password" name="password" placeholder="Zadej heslo pro stažení" required>' if need_pw else '')}
<button class="btn" type="submit">Stáhnout soubor</button>
</form></div></body></html>""")

    @router.post("/s/{slug}/download")
    async def v6_share_download(slug: str, password: str = Form("")):
        sh = STATE.get("v6_shares", {}).get(slug)
        if not sh or _is_expired(sh.get("expires_at", "")):
            raise HTTPException(status_code=404, detail="Odkaz vypršel")
        if sh.get("max_downloads", 0) > 0 and sh.get("downloads", 0) >= sh["max_downloads"]:
            raise HTTPException(status_code=410, detail="Limit stažení vyčerpán")
        if sh.get("password_hash"):
            if hashlib.sha256(password.strip().encode("utf-8")).hexdigest() != sh["password_hash"]:
                raise HTTPException(status_code=403, detail="Chybné heslo")
        item = next((f for f in STATE.get("files", []) if f["id"] == sh["file_id"] and not f.get("trashed")), None)
        if not item:
            raise HTTPException(status_code=404, detail="Soubor nenalezen")
        with STATE_LOCK:
            sh["downloads"] = int(sh.get("downloads", 0)) + 1
        save_state(STATE, sync_hf=False)
        raw = _read_item_bytes(item)
        return Response(
            content=raw,
            media_type=item.get("mime", "application/octet-stream"),
            headers={"Content-Disposition": f'attachment; filename="{item["name"]}"'},
        )

    # ==================== VAULTDROP UPLOAD PORTÁLY (/drop/{slug}) ====================
    @router.get("/api/v6/dropzone/list")
    def v6_dropzone_list(request: Request):
        u = require_user(request)
        dzs = [d for d in STATE.get("v6_dropzones", []) if _can_see(u, d.get("owner", ""))]
        return {"ok": True, "dropzones": [{k: v for k, v in d.items() if k != "pin_hash"} for d in dzs]}

    @router.post("/api/v6/dropzone/create")
    async def v6_dropzone_create(request: Request):
        u = require_user(request)
        body = await request.json()
        title = str(body.get("title") or "Příjem souborů").strip()[:80]
        folder_id = body.get("folder_id") or None
        pin = str(body.get("pin") or "").strip()
        hours = int(body.get("hours") or 168)
        slug = secrets.token_urlsafe(5).replace("-", "").replace("_", "")[:7]
        rec = {
            "id": f"dz_{uuid.uuid4().hex[:8]}",
            "slug": slug,
            "title": title,
            "folder_id": folder_id,
            "owner": u["username"],
            "pin_hash": hashlib.sha256(pin.encode("utf-8")).hexdigest() if pin else "",
            "has_pin": bool(pin),
            "uploads_count": 0,
            "expires_at": (datetime.now(timezone.utc) + timedelta(hours=hours)).isoformat() if hours > 0 else "",
            "created_at": now_iso(),
        }
        with STATE_LOCK:
            STATE.setdefault("v6_dropzones", []).insert(0, rec)
        save_state(STATE, sync_hf=True)
        add_audit(u["username"], "DROPZONE_CREATE", "INFO", f"Vytvořen VaultDrop /drop/{slug}")
        return {"ok": True, "dropzone": {k: v for k, v in rec.items() if k != "pin_hash"}, "url": f"/drop/{slug}"}

    @router.delete("/api/v6/dropzone/{dz_id}")
    def v6_dropzone_del(dz_id: str, request: Request):
        u = require_user(request)
        with STATE_LOCK:
            STATE["v6_dropzones"] = [
                d for d in STATE.get("v6_dropzones", [])
                if not (d["id"] == dz_id and _can_see(u, d.get("owner", "")))
            ]
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    @router.get("/drop/{slug}", response_class=HTMLResponse)
    def v6_dropzone_page(slug: str):
        dz = next((d for d in STATE.get("v6_dropzones", []) if d["slug"] == slug), None)
        if not dz or _is_expired(dz.get("expires_at", "")):
            return HTMLResponse("<body style='background:#05070C;color:#f8fafc;font-family:Inter,sans-serif;display:grid;place-items:center;min-height:100vh;margin:0;'><h2>Upload portál neexistuje nebo vypršel</h2></body>", status_code=404)
        import html as _h
        pin_html = '<input class="inp" id="dz-pin" type="password" placeholder="PIN / Heslo pro nahrání">' if dz.get("has_pin") else ""
        return HTMLResponse(f"""<!DOCTYPE html><html lang="cs"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{_h.escape(dz['title'])} — VaultDrop</title>
<style>body{{margin:0;min-height:100vh;display:grid;place-items:center;background:#05070C;color:#f8fafc;font-family:Inter,system-ui,sans-serif;}}
.card{{width:min(480px,92vw);padding:28px;border-radius:22px;background:#0d121e;border:1px solid rgba(255,255,255,0.12);box-shadow:0 24px 60px rgba(0,0,0,0.65);}}
.drop{{border:2px dashed rgba(56,189,248,0.4);border-radius:16px;padding:28px 16px;text-align:center;margin:14px 0;cursor:pointer;background:rgba(56,189,248,0.04);}}
.inp{{width:100%;box-sizing:border-box;padding:11px;border-radius:10px;background:#03050a;border:1px solid rgba(255,255,255,0.16);color:#fff;margin-bottom:10px;}}
.btn{{width:100%;padding:12px;border-radius:10px;border:none;background:linear-gradient(135deg,#22C55E,#10B981);color:#031108;font-weight:800;cursor:pointer;font-size:14px;}}
</style></head><body><div class="card">
<div style="font-size:11px;font-weight:800;color:#38BDF8;letter-spacing:0.06em;">VAULTDROP SECURE PORTAL</div>
<h2 style="margin:8px 0 4px;">{_h.escape(dz['title'])}</h2>
<div style="font-size:12.5px;color:#94A3B8;">Příjemce: {_h.escape(dz['owner'])} • Soubory se uloží přímo do zabezpečeného cloudu</div>
<div class="drop" onclick="document.getElementById('dz-f').click()">
  <strong id="dz-lbl">Klikni nebo sem přetáhni soubory</strong>
  <input id="dz-f" type="file" multiple style="display:none" onchange="document.getElementById('dz-lbl').textContent=this.files.length+' vybraných souborů'">
</div>
{pin_html}
<button class="btn" onclick="up()">Nahrát soubory</button>
<div id="dz-st" style="margin-top:12px;font-size:12.5px;color:#94A3B8;"></div>
<script>
async function up(){{
  const files = document.getElementById('dz-f').files; if(!files.length) return alert('Vyber soubory');
  const pin = document.getElementById('dz-pin') ? document.getElementById('dz-pin').value : '';
  const st = document.getElementById('dz-st');
  for(const f of files){{
    st.textContent = 'Nahrávám ' + f.name + '...';
    const fd = new FormData(); fd.append('file', f); fd.append('pin', pin);
    const r = await fetch('/drop/{_h.escape(slug)}/upload', {{method:'POST', body:fd}});
    if(!r.ok){{ const t = await r.text(); st.style.color='#EF4444'; st.textContent='Chyba: '+t; return; }}
  }}
  st.style.color='#22C55E'; st.textContent='Hotovo! Soubory byly bezpečně doručeny.';
}}
</script></div></body></html>""")

    @router.post("/drop/{slug}/upload")
    async def v6_dropzone_upload(slug: str, file: UploadFile = File(...), pin: str = Form("")):
        import main as _m
        dz = next((d for d in STATE.get("v6_dropzones", []) if d["slug"] == slug), None)
        if not dz or _is_expired(dz.get("expires_at", "")):
            raise HTTPException(status_code=404, detail="Portál vypršel")
        if dz.get("pin_hash"):
            if hashlib.sha256(pin.strip().encode("utf-8")).hexdigest() != dz["pin_hash"]:
                raise HTTPException(status_code=403, detail="Neplatný PIN")

        raw = await file.read()
        safe_name = os.path.basename(file.filename or "drop_file.bin")
        fid = f"file_{uuid.uuid4().hex[:8]}"
        blob_dir = getattr(_m, "LOCAL_BLOB_DIR", "/tmp")
        os.makedirs(blob_dir, exist_ok=True)
        local_path = os.path.join(blob_dir, f"{fid}_{safe_name}")
        with open(local_path, "wb") as fp:
            fp.write(raw)

        upload_raid = ctx.get("_upload_blob_with_raid1")
        is_raid = ctx.get("is_folder_raid1")
        dest_pid = dz.get("folder_id") or None
        hf_info = upload_raid(local_path, fid, safe_name, raid1=is_raid(dest_pid) if is_raid else False) if upload_raid else {"hf_repo": "", "hf_path": "", "mirror_repo": "", "mirror_path": ""}

        item = {
            "id": fid,
            "name": safe_name,
            "type": "file",
            "mime": file.content_type or mimetypes.guess_type(safe_name)[0] or "application/octet-stream",
            "parent_id": dest_pid,
            "slug": re.sub(r"[^a-z0-9-]", "-", safe_name.lower().rsplit(".", 1)[0]).strip("-"),
            "locked": False,
            "encrypted": False,
            "trashed": False,
            "acl": "private",
            "allowed_users": [dz["owner"]],
            "tags": ["vaultdrop"],
            "share_token": uuid.uuid4().hex[:10],
            "size_bytes": len(raw),
            "hf_repo": hf_info.get("hf_repo", ""),
            "hf_path": hf_info.get("hf_path", ""),
            "mirror_repo": hf_info.get("mirror_repo", ""),
            "mirror_path": hf_info.get("mirror_path", ""),
            "local_path": local_path,
            "versions": [],
            "created_at": now_iso(),
            "updated_at": now_iso(),
        }
        with STATE_LOCK:
            STATE["files"].append(item)
            dz["uploads_count"] = int(dz.get("uploads_count", 0)) + 1
        idx_fn = ctx.get("index_item_for_ai")
        if idx_fn:
            idx_fn(item, raw)
        add_audit(f"drop:{slug}", "VAULTDROP_UPLOAD", "INFO", f"Doručen soubor '{safe_name}' ({len(raw)} B)")
        save_state(STATE, sync_hf=True)
        return {"ok": True, "id": fid, "name": safe_name}

    # ==================== VAULTOPS NETWORK LAB (SSL / HTTP / DNS / WEBHOOK) ====================
    @router.post("/api/v6/netlab/probe")
    async def v6_netlab_probe(request: Request):
        require_user(request)
        body = await request.json()
        raw_url = str(body.get("url") or "").strip()
        if not raw_url.startswith(("http://", "https://")):
            raw_url = "https://" + raw_url
        parsed = urllib.parse.urlparse(raw_url)
        host = parsed.hostname
        if not host:
            raise HTTPException(status_code=400, detail="Neplatná URL nebo doména")
        if not _is_public_host(host):
            raise HTTPException(status_code=403, detail="Cílová adresa je interní nebo nedostupná (SSRF ochrana)")

        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        resolved_ips = sorted({info[4][0] for info in socket.getaddrinfo(host, port)})
        ssl_info: Dict[str, Any] = {"enabled": parsed.scheme == "https"}

        if parsed.scheme == "https":
            try:
                s_ctx = ssl.create_default_context()
                with socket.create_connection((host, port), timeout=5) as sock:
                    with s_ctx.wrap_socket(sock, server_hostname=host) as ssock:
                        cert = ssock.getpeercert()
                        not_after = cert.get("notAfter", "")
                        days_left = None
                        if not_after:
                            exp_dt = datetime.strptime(not_after, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
                            days_left = (exp_dt - datetime.now(timezone.utc)).days
                        issuer = dict(x[0] for x in cert.get("issuer", ()))
                        ssl_info = {
                            "enabled": True,
                            "valid": True,
                            "issuer": issuer.get("organizationName") or issuer.get("commonName") or "Unknown",
                            "expires": not_after,
                            "days_left": days_left,
                            "protocol": ssock.version(),
                        }
            except Exception as exc:
                ssl_info = {"enabled": True, "valid": False, "error": str(exc)[:180]}

        t0 = time.perf_counter()
        http_info: Dict[str, Any] = {}
        try:
            req = urllib.request.Request(raw_url, method="GET", headers={"User-Agent": "VaultGrid-NetLab/1.0"})
            with urllib.request.urlopen(req, timeout=6) as resp:
                ms = round((time.perf_counter() - t0) * 1000, 1)
                http_info = {
                    "status": resp.status,
                    "latency_ms": ms,
                    "final_url": resp.geturl(),
                    "server": resp.headers.get("Server", ""),
                    "content_type": resp.headers.get("Content-Type", ""),
                }
        except urllib.error.HTTPError as herr:
            ms = round((time.perf_counter() - t0) * 1000, 1)
            http_info = {"status": herr.code, "latency_ms": ms, "error": str(herr.reason)}
        except Exception as exc:
            ms = round((time.perf_counter() - t0) * 1000, 1)
            http_info = {"status": 0, "latency_ms": ms, "error": str(exc)[:180]}

        return {"ok": True, "host": host, "ips": resolved_ips, "ssl": ssl_info, "http": http_info}

    @router.post("/api/v6/webhook/create")
    def v6_webhook_create(request: Request):
        u = require_user(request)
        wid = secrets.token_hex(5)
        with STATE_LOCK:
            STATE.setdefault("v6_webhooks", {})[wid] = {"owner": u["username"], "events": []}
        return {"ok": True, "hook_id": wid, "url": f"/wh/{wid}"}

    @router.api_route("/wh/{hook_id}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
    async def v6_webhook_catch(hook_id: str, request: Request):
        box = STATE.get("v6_webhooks", {}).get(hook_id)
        if box is None:
            raise HTTPException(status_code=404, detail="Webhook nenalezen")
        raw_body = (await request.body()).decode("utf-8", errors="ignore")[:8000]
        ev = {
            "id": uuid.uuid4().hex[:6],
            "method": request.method,
            "ip": request.client.host if request.client else "",
            "query": dict(request.query_params),
            "headers": {k: v for k, v in list(request.headers.items())[:20]},
            "body": raw_body,
            "at": now_iso(),
        }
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

    # ==================== AUTOMATIZAČNÍ PRAVIDLA ====================
    @router.get("/api/v6/rules")
    def v6_rules_list(request: Request):
        require_user(request)
        return {"ok": True, "rules": STATE.get("vault_rules", [])}

    @router.post("/api/v6/rules")
    async def v6_rules_add(request: Request):
        u = require_user(request)
        body = await request.json()
        ext = str(body.get("ext") or "").strip().lower().lstrip(".")
        dest_folder = str(body.get("dest_folder") or "").strip()
        add_tag = str(body.get("add_tag") or "").strip().lstrip("#").lower()
        if not ext and not dest_folder and not add_tag:
            raise HTTPException(status_code=400, detail="Zadej alespoň příponu, cílovou složku nebo štítek")
        rec = {
            "id": f"rule_{uuid.uuid4().hex[:6]}",
            "ext": ext,
            "src_folder": str(body.get("src_folder") or "").strip(),
            "dest_folder": dest_folder,
            "add_tag": add_tag,
            "created_at": now_iso(),
        }
        with STATE_LOCK:
            STATE.setdefault("vault_rules", []).append(rec)
        save_state(STATE, sync_hf=True)
        add_audit(u["username"], "RULE_CREATE", "INFO", f"Pravidlo .{ext or '*'} -> {dest_folder or 'tag:' + add_tag}")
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
        import main as _m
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
        add_audit(u["username"], "RULES_RUN", "INFO", f"Aplikováno na {moved} položek")
        return {"ok": True, "updated": moved}

    app.include_router(router)
