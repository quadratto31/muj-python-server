import os
import uuid
import hashlib
import secrets
from typing import Dict, Any
from fastapi import APIRouter, Request, Response, Header, HTTPException
from fastapi.responses import RedirectResponse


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

    @router.get("/api/agent/download-exe")
    def download_win_exe(request: Request):
        require_user(request)
        custom_url = os.getenv("AGENT_EXE_URL", "").strip()
        if custom_url:
            return RedirectResponse(url=custom_url, status_code=302)
        repo_url = os.getenv("RENDER_REPO_URL", "https://github.com/quadratto31/muj-python-server").strip().rstrip("/")
        if repo_url.endswith(".git"):
            repo_url = repo_url[:-4]
        return RedirectResponse(url=f"{repo_url}/releases/download/agent-latest/VaultGrid-Setup.exe", status_code=302)

    @router.get("/api/agent/download-admin-exe")
    def download_admin_exe(request: Request):
        require_user(request)
        repo_url = os.getenv("RENDER_REPO_URL", "https://github.com/quadratto31/muj-python-server").strip().rstrip("/")
        if repo_url.endswith(".git"):
            repo_url = repo_url[:-4]
        return RedirectResponse(url=f"{repo_url}/releases/download/agent-latest/VaultGrid-Admin.exe", status_code=302)

    @router.get("/api/agent/download-apk")
    @router.get("/api/agent/download-tv-apk")
    def download_android_apk(request: Request):
        require_user(request)
        repo_url = os.getenv("RENDER_REPO_URL", "https://github.com/quadratto31/muj-python-server").strip().rstrip("/")
        if repo_url.endswith(".git"):
            repo_url = repo_url[:-4]
        return RedirectResponse(url=f"{repo_url}/releases/download/agent-latest/VaultGrid-Omni-TV-Mobile.apk", status_code=302)

    @router.get("/api/agent/download-windows-sync")
    def download_win_agent(request: Request):
        u = require_user(request)
        existing = next((t for t in STATE.get("api_tokens", []) if t.get("owner") == u["username"]), None)
        if existing:
            tok = existing["token"]
        else:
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
"""VaultGrid Windows 11 Desktop Sync & Core Agent 2.0"""
import os, sys, json, time, uuid, shutil, socket, hashlib, argparse, threading, subprocess, urllib.request

SERVER_URL = "{server_url}"
API_TOKEN = "{tok}"
INSTANCE_NAME = "{node_name}"
USERNAME = "{u['username']}"
CFG_FILE = os.path.join(os.path.expanduser("~"), ".vaultgrid_agent.json")

def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            c = f.read(1048576)
            if not c: break
            h.update(c)
    return h.hexdigest()

def pair_with_code(server: str, code: str) -> dict:
    clean = "".join(c for c in code if c.isdigit())
    free_gb = max(10, int(shutil.disk_usage(os.path.expanduser("~")).free / (1024**3)))
    payload = json.dumps({{
        "code": clean,
        "device_name": socket.gethostname(),
        "os": "Windows 11" if os.name == "nt" else sys.platform,
        "disk_free_gb": free_gb,
    }}).encode("utf-8")
    req = urllib.request.Request(server.rstrip("/") + "/api/core/pair/claim", data=payload, headers={{"Content-Type": "application/json"}}, method="POST")
    with urllib.request.urlopen(req, timeout=20) as r:
        res = json.loads(r.read().decode("utf-8"))
    with open(CFG_FILE, "w", encoding="utf-8") as cf:
        json.dump({{"server_url": server, "api_token": res["api_token"], "device_id": res["device_id"]}}, cf, indent=2)
    print(f"✅ Spárováno! Device ID: {{res['device_id']}}")
    return res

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
    req = urllib.request.Request(server.rstrip("/") + "/api/v1/upload", data=body, headers={{"Authorization": f"Bearer {{token}}", "Content-Type": f"multipart/form-data; boundary={{boundary}}"}}, method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))

def mount_webdav_z(server: str, username: str) -> None:
    if os.name != "nt": return
    url = server.rstrip("/") + "/webdav/"
    subprocess.run(f'net use Z: "{{url}}" /user:{{username}} /persistent:yes', shell=True)

def sync_loop(watch_dir: str, server: str, token: str, device_id: str, interval: int, stop_event: threading.Event):
    state_path = os.path.join(watch_dir, ".vg_sync_state.json")
    known = json.load(open(state_path, "r", encoding="utf-8")) if os.path.exists(state_path) else {{}}
    while not stop_event.is_set():
        try:
            if device_id:
                free_gb = max(1, int(shutil.disk_usage(watch_dir).free / (1024**3)))
                hb_req = urllib.request.Request(
                    server.rstrip("/") + "/api/core/heartbeat",
                    data=json.dumps({{"device_id": device_id, "disk_free_gb": free_gb}}).encode("utf-8"),
                    headers={{"Authorization": f"Bearer {{token}}", "Content-Type": "application/json"}},
                    method="POST",
                )
                try: urllib.request.urlopen(hb_req, timeout=8)
                except Exception: pass

            manifest = api_get_json(server.rstrip("/") + "/api/v1/sync-manifest", token)
            for rf in manifest.get("files", []):
                rel, r_hash = rf["rel_path"], rf.get("sha256", "")
                if not r_hash: continue
                lfp = os.path.join(watch_dir, rel.replace("/", os.sep))
                if not os.path.exists(lfp) or (sha256_file(lfp) != r_hash and sha256_file(lfp) == known.get(rel, "")):
                    os.makedirs(os.path.dirname(lfp), exist_ok=True)
                    raw = api_download_bytes(server.rstrip("/") + f"/api/v1/download/{{rf['id']}}", token)
                    with open(lfp, "wb") as fp: fp.write(raw)
                    known[rel] = r_hash
                    print(f"[CLOUD -> PC] {{rel}}")
            for root, _, files in os.walk(watch_dir):
                for fn in files:
                    if fn.startswith(".") or fn.endswith(".tmp"): continue
                    fp = os.path.join(root, fn)
                    rel = os.path.relpath(fp, watch_dir).replace("\\\\", "/")
                    lh = sha256_file(fp)
                    if known.get(rel) != lh:
                        cdir = "/" + os.path.dirname(rel) if os.path.dirname(rel) else "/"
                        if api_upload_file(server, token, cdir, fp).get("status") == "ok":
                            known[rel] = lh
                            print(f"[PC -> Cloud] {{rel}}")
            with open(state_path, "w", encoding="utf-8") as sf: json.dump(known, sf, indent=2)
        except Exception as exc:
            print(f"[SYNC] {{exc}}")
        stop_event.wait(interval)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--dir", default=os.path.join(os.path.expanduser("~"), "VaultGridSync"))
    p.add_argument("--interval", type=int, default=6)
    p.add_argument("--mount-z", action="store_true")
    p.add_argument("--pair", default="")
    args = p.parse_args()
    tok = API_TOKEN
    srv = SERVER_URL
    dev_id = ""
    if args.pair:
        res = pair_with_code(srv, args.pair)
        tok = res.get("api_token", tok)
        dev_id = res.get("device_id", "")
    elif os.path.exists(CFG_FILE):
        cfg = json.load(open(CFG_FILE, "r", encoding="utf-8"))
        tok = cfg.get("api_token", tok)
        dev_id = cfg.get("device_id", "")
    wd = os.path.abspath(args.dir); os.makedirs(wd, exist_ok=True)
    if args.mount_z: mount_webdav_z(srv, USERNAME)
    sync_loop(wd, srv, tok, dev_id, args.interval, threading.Event())

if __name__ == "__main__":
    main()
'''
        return Response(
            content=agent_code.encode("utf-8"),
            media_type="text/x-python",
            headers={"Content-Disposition": 'attachment; filename="vaultgrid_win_agent.py"'},
        )

    app.include_router(router)
