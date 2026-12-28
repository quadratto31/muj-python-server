import uuid
import secrets
from typing import Dict, Any
from fastapi import APIRouter, Request, HTTPException


def register_os_v6_api(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    STATE_LOCK = ctx["STATE_LOCK"]
    require_user = ctx["require_user"]
    save_state = ctx["save_state"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]

    STATE.setdefault("v6_notes", [
        {
            "id": "note_welcome",
            "owner": "admin",
            "title": "Vítej ve VaultNotes Pro",
            "content": "# VaultGrid Horizon v6.0\n\nToto je tvůj živý **Markdown editor** s okamžitým náhledem.\n\n- [x] Loxone × Netflix Ultra design\n- [x] Dual-Pane VFS 5.0\n- [ ] Vyzkoušej Kanban, VaultBeats a Quick-Look (Mezerník)!\n\nPodporuje `kód`, **tučné písmo** i *kurzívu*.",
            "updated_at": now_iso(),
        }
    ])
    STATE.setdefault("v6_kanban", [
        {"id": "kb_1", "owner": "admin", "title": "Otestovat P2P WebRTC stream", "col": "doing", "priority": "high", "tag": "Remote"},
        {"id": "kb_2", "owner": "admin", "title": "Nahrát velký soubor přes Delta Sync", "col": "todo", "priority": "med", "tag": "Storage"},
        {"id": "kb_3", "owner": "admin", "title": "Nastavit WORM zálohu Dokumentů", "col": "done", "priority": "low", "tag": "Security"},
    ])
    STATE.setdefault("v6_calendar", [])
    STATE.setdefault("v6_favorites", {})
    STATE.setdefault("v6_prefs", {})

    def _can_see(u: Dict[str, Any], owner: str) -> bool:
        if u.get("role") in ("superadmin", "admin"):
            return True
        return str(owner or "").lower() == u["username"].lower()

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

    # ==================== VAULTKANBAN ====================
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

    # ==================== SMART CALENDAR ====================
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

    @router.get("/api/v6/media")
    def v6_media_scan(request: Request):
        import main as _m
        u = require_user(request)
        can_access = getattr(_m, "can_access_item", lambda usr, it: True)
        audios, videos, images = [], [], []
        for f in STATE.get("files", []):
            if f.get("type") != "file" or f.get("trashed") or f.get("encrypted"):
                continue
            if not can_access(u, f):
                continue
            low = f["name"].lower()
            url = f"/api/delta/stream/{f['id']}" if f.get("is_delta") else f"/api/files/raw/{f['id']}?token={f.get('share_token', '')}"
            row = {"id": f["id"], "name": f["name"], "size_bytes": int(f.get("size_bytes", 0)), "url": url}
            if low.endswith((".mp3", ".wav", ".ogg", ".m4a", ".flac")):
                audios.append(row)
            elif low.endswith((".mp4", ".webm", ".mov", ".mkv")):
                videos.append(row)
            elif low.endswith((".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg")):
                images.append(row)
        return {"ok": True, "audio": audios, "video": videos, "images": images}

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

    app.include_router(router)
