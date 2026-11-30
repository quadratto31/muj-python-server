import os
import uuid
import hashlib
from typing import Dict, Any
from fastapi import APIRouter, Request, Response, Header, HTTPException


def register_desktop_agent(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    save_state = ctx["save_state"]
    now_iso = ctx["now_iso"]
    require_user = ctx["require_user"]
    resolve_api_token = ctx["resolve_api_token"]
    _read_item_bytes = ctx["_read_item_bytes"]
    _folder_path_str = ctx["_folder_path_str"]

    @router.get("/api/v1/sync-manifest")
    def api_v1_sync_manifest(authorization: str | None = Header(default=None)):
        owner = resolve_api_token(authorization)
        if not owner:
            raise HTTPException(status_code=401, detail="Neplatný Bearer token")
        items = []
        for f in STATE.get("files", []):
            if f.get("type") != "file" or f.get("trashed") or f.get("is_chunked"):
                continue
            parent_path = _folder_path_str(f.get("parent_id"))
            rel_path = (parent_path.rstrip("/") + "/" + f["name"]).lstrip("/")
            digest = f.get("sha256") or ""
            if not digest:
                try:
                    digest = hashlib.sha256(_read_item_bytes(f)).hexdigest()
                    f["sha256"] = digest
                except Exception:
                    digest = ""
            items.append({
                "id": f["id"],
                "name": f["name"],
                "rel_path": rel_path,
                "size_bytes": int(f.get("size_bytes", 0)),
                "sha256": digest,
                "updated_at": f.get("updated_at", ""),
            })
        return {"ok": True, "owner": owner, "files": items}

    @router.get("/api/v1/download/{file_id}")
    def api_v1_download(file_id: str, authorization: str | None = Header(default=None)):
        owner = resolve_api_token(authorization)
        if not owner:
            raise HTTPException(status_code=401)
        item = next((f for f in STATE.get("files", []) if f["id"] == file_id and f["type"] == "file" and not f.get("trashed")), None)
        if not item:
            raise HTTPException(status_code=404)
        data = _read_item_bytes(item)
        return Response(content=data, media_type=item.get("mime", "application/octet-stream"))

    @router.get("/api/agent/download-windows-sync")
    def download_win_agent(request: Request):
        u = require_user(request)
        existing = next((t for t in STATE.get("api_tokens", []) if t.get("owner") == u["username"]), None)
        if existing:
            tok = existing["token"]
        else:
            import secrets
            tok = "vg_live_" + secrets.token_hex(20)
            STATE.setdefault("api_tokens", []).append({
                "id": f"tok_{uuid.uuid4().hex[:6]}",
                "owner": u["username"],
                "label": "VaultGrid-Win11-Bidirectional",
                "token": tok,
                "created_at": now_iso(),
            })
            save_state(STATE, sync_hf=True)

        server_url = str(request.base_url).rstrip("/")
        node_name = STATE["config"].get("instance_name", "VaultGrid")
        agent_code = f'''#!/usr/bin/env python3
"""
VaultGrid Windows 11 Desktop Sync & Tray Agent
- Obousměrná synchronizace (PC <-> Cloud) s SHA-256 detekcí změn
- Volitelná systémová ikona vedle hodin (pokud je nainstalováno pystray + pillow)
- Volitelné automatické připojení síťového disku Z:\\ (--mount-z)

Spuštění:
  python vaultgrid_win_agent.py --dir "%USERPROFILE%\\VaultGrid"
  (Pro ikonu v liště: pip install pystray pillow)
"""
import os
import sys
import json
import time
import uuid
import hashlib
import argparse
import threading
import subprocess
import urllib.request

SERVER_URL = "{server_url}"
API_TOKEN = "{tok}"
INSTANCE_NAME = "{node_name}"
USERNAME = "{u['username']}"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            c = f.read(1048576)
            if not c:
                break
            h.update(c)
    return h.hexdigest()


def api_get_json(url: str, token: str) -> dict:
    req = urllib.request.Request(url, headers={{"Authorization": f"Bearer {{token}}"}})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def api_download_bytes(url: str, token: str) -> bytes:
    req = urllib.request.Request(url, headers={{"Authorization": f"Bearer {{token}}"}})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def api_upload_file(server: str, token: str, cloud_folder: str, local_path: str) -> dict:
    boundary = "----VGAgent" + uuid.uuid4().hex
    fn = os.path.basename(local_path)
    with open(local_path, "rb") as f:
        data = f.read()
    body = b"".join([
        f"--{{boundary}}\\r\\nContent-Disposition: form-data; name=\\"folder\\"\\r\\n\\r\\n{{cloud_folder}}\\r\\n".encode("utf-8"),
        f"--{{boundary}}\\r\\nContent-Disposition: form-data; name=\\"file\\"; filename=\\"{{fn}}\\"\\r\\nContent-Type: application/octet-stream\\r\\n\\r\\n".encode("utf-8") + data + b"\\r\\n",
        f"--{{boundary}}--\\r\\n".encode("utf-8"),
    ])
    req = urllib.request.Request(
        server.rstrip("/") + "/api/v1/upload",
        data=body,
        headers={{"Authorization": f"Bearer {{token}}", "Content-Type": f"multipart/form-data; boundary={{boundary}}"}},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def mount_webdav_z(server: str, username: str) -> None:
    if os.name != "nt":
        return
    url = server.rstrip("/") + "/webdav/"
    subprocess.run(f'net use Z: "{{url}}" /user:{{username}} /persistent:yes', shell=True)


def sync_loop(watch_dir: str, server: str, token: str, interval: int, stop_event: threading.Event, status_cb=None):
    state_path = os.path.join(watch_dir, ".vg_sync_state.json")
    known = json.load(open(state_path, "r", encoding="utf-8")) if os.path.exists(state_path) else {{}}

    while not stop_event.is_set():
        try:
            # 1. CLOUD -> PC (stáhne nové nebo změněné soubory z cloudu)
            manifest = api_get_json(server.rstrip("/") + "/api/v1/sync-manifest", token)
            remote_map = {{}}
            for rf in manifest.get("files", []):
                rel = rf["rel_path"]
                remote_map[rel] = rf
                local_fp = os.path.join(watch_dir, rel.replace("/", os.sep))
                r_hash = rf.get("sha256", "")
                if not r_hash:
                    continue
                if not os.path.exists(local_fp):
                    os.makedirs(os.path.dirname(local_fp), exist_ok=True)
                    raw = api_download_bytes(server.rstrip("/") + f"/api/v1/download/{{rf['id']}}", token)
                    with open(local_fp, "wb") as fp:
                        fp.write(raw)
                    known[rel] = r_hash
                    print(f"[CLOUD -> PC] Staženo: {{rel}}")
                else:
                    l_hash = sha256_file(local_fp)
                    prev_hash = known.get(rel, "")
                    if l_hash != r_hash and l_hash == prev_hash:
                        raw = api_download_bytes(server.rstrip("/") + f"/api/v1/download/{{rf['id']}}", token)
                        with open(local_fp, "wb") as fp:
                            fp.write(raw)
                        known[rel] = r_hash
                        print(f"[CLOUD -> PC] Aktualizováno: {{rel}}")

            # 2. PC -> CLOUD (nahraje nové nebo změněné soubory z PC)
            for root, _, files in os.walk(watch_dir):
                for fn in files:
                    if fn.startswith(".") or fn.endswith(".tmp"):
                        continue
                    fp = os.path.join(root, fn)
                    rel = os.path.relpath(fp, watch_dir).replace("\\\\", "/")
                    l_hash = sha256_file(fp)
                    if known.get(rel) != l_hash:
                        cloud_dir = "/" + os.path.dirname(rel) if os.path.dirname(rel) else "/"
                        res = api_upload_file(server, token, cloud_dir, fp)
                        if res.get("status") == "ok":
                            known[rel] = l_hash
                            print(f"[PC -> CLOUD] Nahráno: {{rel}}")

            with open(state_path, "w", encoding="utf-8") as sf:
                json.dump(known, sf, indent=2)
            if status_cb:
                status_cb(f"Synchronizováno ({{len(known)}} souborů)")
        except Exception as exc:
            print(f"[SYNC CHYBA] {{exc}}")
            if status_cb:
                status_cb(f"Chyba: {{exc}}")
        stop_event.wait(interval)


def main():
    p = argparse.ArgumentParser(description="VaultGrid Windows 11 Bidirectional Agent")
    p.add_argument("--dir", default=os.path.join(os.path.expanduser("~"), "VaultGridSync"))
    p.add_argument("--interval", type=int, default=6)
    p.add_argument("--mount-z", action="store_true", help="Připojí síťový disk Z:\\")
    args = p.parse_args()

    watch_dir = os.path.abspath(args.dir)
    os.makedirs(watch_dir, exist_ok=True)
    if args.mount_z:
        mount_webdav_z(SERVER_URL, USERNAME)

    stop_event = threading.Event()
    print(f"[{{INSTANCE_NAME}}] Obousměrná synchronizace aktivní: {{watch_dir}} <-> {{SERVER_URL}}")

    try:
        import pystray
        from PIL import Image, ImageDraw
        img = Image.new("RGB", (64, 64), (12, 18, 30))
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle([8, 8, 56, 56], radius=12, fill=(56, 189, 248))
        draw.text((20, 22), "VG", fill=(7, 11, 18))

        t = threading.Thread(target=sync_loop, args=(watch_dir, SERVER_URL, API_TOKEN, args.interval, stop_event), daemon=True)
        t.start()

        def open_folder(icon, item):
            os.startfile(watch_dir) if os.name == "nt" else None

        def quit_app(icon, item):
            stop_event.set()
            icon.stop()

        icon = pystray.Icon("VaultGrid", img, f"{{INSTANCE_NAME}} Sync", menu=pystray.Menu(
            pystray.MenuItem("Otevřít složku VaultGrid", open_folder),
            pystray.MenuItem("Připojit disk Z:\\", lambda i, it: mount_webdav_z(SERVER_URL, USERNAME)),
            pystray.MenuItem("Ukončit", quit_app),
        ))
        icon.run()
    except Exception:
        sync_loop(watch_dir, SERVER_URL, API_TOKEN, args.interval, stop_event)


if __name__ == "__main__":
    main()
'''
        return Response(
            content=agent_code.encode("utf-8"),
            media_type="text/x-python",
            headers={"Content-Disposition": 'attachment; filename="vaultgrid_win_agent.py"'},
        )
@router.get("/api/agent/download-exe")
    def download_win_exe(request: Request):
        require_user(request)
        from fastapi.responses import RedirectResponse
        custom_url = os.getenv("AGENT_EXE_URL", "").strip()
        if custom_url:
            return RedirectResponse(url=custom_url, status_code=302)
        repo_url = os.getenv("RENDER_REPO_URL", "https://github.com/quadratto31/muj-python-server").strip().rstrip("/")
        if repo_url.endswith(".git"):
            repo_url = repo_url[:-4]
        release_exe = f"{repo_url}/releases/download/agent-latest/VaultGrid-Agent.exe"
        return RedirectResponse(url=release_exe, status_code=302)
    app.include_router(router)
