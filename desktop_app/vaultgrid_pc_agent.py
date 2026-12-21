#!/usr/bin/env python3
"""
VaultGrid PC Agent 4.2 TITAN (Cloud Gaming + Continuity + Core Edition)
- Cloud Gaming: Skutečné herní držení kláves (key_state down/up se ScanCode)
- Universal Continuity: Mobil <-> PC Schránka (UTF-8), WarpBeam AirDrop & Ovládání médií
- 1-Klik Párování 6místným kódem z /byos
- Ultrarychlé snímání obrazovky přes mss (15-20+ FPS) + Lock Screen (Winlogon)
- Virtuální disk V:\ (0 MB na SSD, HTTP Range stream)
- Edge HTTPS Tunely & Zero-Trust Mesh VPN
"""
import io
import os
import re
import sys
import json
import time
import uuid
import queue
import ctypes
import shutil
import socket
import base64
import asyncio
import hashlib
import argparse
import tempfile
import threading
import mimetypes
import subprocess
import webbrowser
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

try:
    import mss
    MSS_AVAILABLE = True
except Exception:
    MSS_AVAILABLE = False

from PIL import Image

if os.name == "nt":
    import winreg

AGENT_VERSION = "4.2.0"
DEFAULT_GITHUB_REPO = "quadratto31/muj-python-server"
APP_DIR = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "VaultGrid")
VDRIVE_CACHE_DIR = os.path.join(APP_DIR, "vdrive_cache")
BEAM_DIR = os.path.join(os.path.expanduser("~"), "Downloads", "VaultGridBeam")
os.makedirs(APP_DIR, exist_ok=True)
os.makedirs(VDRIVE_CACHE_DIR, exist_ok=True)

CONFIG_PATH = os.path.join(APP_DIR, "config.json")
LOG_QUEUE: "queue.Queue[str]" = queue.Queue()
STOP_EVENT = threading.Event()
NO_WIN = 0x08000000 if os.name == "nt" else 0
VDRIVE_PORT = 47888
VDRIVE_MAX_CACHE_BYTES = 1500 * 1024 * 1024
VDRIVE_MANIFEST_LOCK = threading.Lock()
VDRIVE_FILES: list[dict] = []


def log_msg(text: str) -> None:
    LOG_QUEUE.put(f"[{time.strftime('%H:%M:%S')}] {text}")


def load_cfg() -> dict:
    default = {
        "server_url": "https://vault-grid.onrender.com",
        "api_token": "",
        "device_id": "",
        "username": "admin",
        "pc_name": os.environ.get("COMPUTERNAME", "Windows-PC"),
        "sync_dir": os.path.join(os.path.expanduser("~"), "VaultGridSync"),
        "share_all_drives": True,
        "auto_mount_v": False,
        "github_repo": DEFAULT_GITHUB_REPO,
        "release_stamp": "",
        "tunnels": [],
        "tcp_forwards": [],
    }
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                default.update(json.load(f))
        except Exception:
            pass
    return default


def save_cfg(cfg: dict) -> None:
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)


def claim_pairing_code(server_url: str, code_raw: str, pc_name: str) -> dict:
    clean = "".join(c for c in str(code_raw) if c.isdigit())
    if len(clean) != 6:
        raise ValueError("Párovací kód musí mít přesně 6 číslic.")
    mac, _ = _get_mac_and_ip()
    try:
        free_gb = max(10, int(shutil.disk_usage(os.path.expanduser("~")).free / (1024 ** 3)))
    except Exception:
        free_gb = 250
    payload = json.dumps({
        "code": clean,
        "device_name": pc_name or os.environ.get("COMPUTERNAME", "Windows-PC"),
        "os": "Windows 11" if os.name == "nt" else sys.platform,
        "disk_free_gb": free_gb,
        "mac_address": mac,
    }).encode("utf-8")
    req = urllib.request.Request(
        server_url.rstrip("/") + "/api/core/pair/claim",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        res = json.loads(resp.read().decode("utf-8"))
    cfg = load_cfg()
    cfg["server_url"] = server_url.rstrip("/")
    cfg["api_token"] = res["api_token"]
    cfg["username"] = res.get("owner", cfg.get("username", "admin"))
    cfg["device_id"] = res.get("device_id", "")
    save_cfg(cfg)
    log_msg(f"Spárováno 1-klikem! Účet: {cfg['username']} | Device ID: {cfg['device_id']}")
    return res


def check_and_apply_update(silent: bool = False) -> None:
    cfg = load_cfg()
    repo = (cfg.get("github_repo") or DEFAULT_GITHUB_REPO).strip()
    api_url = f"https://api.github.com/repos/{repo}/releases/tags/agent-latest"
    try:
        req = urllib.request.Request(api_url, headers={"User-Agent": "VaultGrid-Updater/4.2"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            rel = json.loads(resp.read().decode("utf-8"))
        exe_asset = next((a for a in (rel.get("assets") or []) if a.get("name") == "VaultGrid-Agent.exe"), None)
        if not exe_asset:
            if not silent:
                messagebox.showinfo("Aktualizace", "Balíček VaultGrid-Agent.exe nebyl v Releases nalezen.")
            return
        stamp = str(exe_asset.get("updated_at") or rel.get("published_at") or "")
        if stamp and stamp == cfg.get("release_stamp"):
            if not silent:
                messagebox.showinfo("Aktualizace", f"Máte nejnovější verzi ({AGENT_VERSION}).")
            return
        if not getattr(sys, "frozen", False):
            if not silent:
                messagebox.showinfo("Aktualizace", "Auto-update funguje pouze u .EXE.")
            return
        if silent and not cfg.get("release_stamp"):
            cfg["release_stamp"] = stamp
            save_cfg(cfg)
            return
        if not messagebox.askyesno("Aktualizace", "Je dostupná nová verze! Stáhnout a aktualizovat?"):
            return

        new_exe = os.path.join(tempfile.gettempdir(), "VaultGrid-Agent.new.exe")
        urllib.request.urlretrieve(exe_asset["browser_download_url"], new_exe)
        cfg["release_stamp"] = stamp
        save_cfg(cfg)
        cur_exe = sys.executable
        bat_path = os.path.join(tempfile.gettempdir(), "vg_self_update.bat")
        with open(bat_path, "w", encoding="utf-8") as bf:
            bf.write(f'@echo off\r\ntimeout /t 2 /nobreak >nul\r\nmove /y "{new_exe}" "{cur_exe}"\r\nstart "" "{cur_exe}"\r\ndel "%~f0"\r\n')
        STOP_EVENT.set()
        subprocess.Popen(["cmd", "/c", bat_path], creationflags=NO_WIN)
        os._exit(0)
    except Exception as exc:
        if not silent:
            messagebox.showerror("Aktualizace", f"Chyba: {exc}")


def get_windows_drives() -> list[str]:
    if os.name != "nt":
        return ["/"]
    bitmask = ctypes.windll.kernel32.GetLogicalDrives()
    return [f"{chr(65 + i)}:\\" for i in range(26) if bitmask & (1 << i)]


def _get_mac_and_ip() -> tuple[str, str]:
    mac_int = uuid.getnode()
    mac = ":".join(f"{(mac_int >> ele) & 0xff:02x}" for ele in range(40, -1, -8)).upper()
    ip = ""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
    except Exception:
        pass
    return mac, ip


def get_system_stats() -> dict:
    cfg = load_cfg()
    cpu, ram = "-", "-"
    try:
        import psutil
        cpu = round(psutil.cpu_percent(interval=None), 1)
        ram = round(psutil.virtual_memory().percent, 1)
    except Exception:
        pass
    mac, ip = _get_mac_and_ip()
    return {"cpu": cpu, "ram": ram, "drives": get_windows_drives(), "tunnels": cfg.get("tunnels", []), "mac": mac, "local_ip": ip}


def capture_screen_turbo(quality: int = 52) -> str:
    q = max(25, min(85, int(quality or 52)))
    if os.name == "nt":
        try:
            hdesk = ctypes.windll.user32.OpenDesktopW("Winlogon", 0, False, 0x0100)
            if hdesk:
                ctypes.windll.user32.SetThreadDesktop(hdesk)
                ctypes.windll.user32.CloseDesktop(hdesk)
        except Exception:
            pass

    if MSS_AVAILABLE:
        try:
            with mss.mss() as sct:
                mon = sct.monitors[1] if len(sct.monitors) > 1 else sct.monitors[0]
                sct_img = sct.grab(mon)
                img = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")
                if img.width > 1280:
                    ratio = 1280.0 / img.width
                    img = img.resize((1280, int(img.height * ratio)), Image.Resampling.BILINEAR)
                buf = io.BytesIO()
                img.save(buf, format="JPEG", quality=q, optimize=False)
                return base64.b64encode(buf.getvalue()).decode("ascii")
        except Exception:
            pass

    try:
        from PIL import ImageGrab
        img = ImageGrab.grab()
        if img.width > 1280:
            ratio = 1280.0 / img.width
            img = img.resize((1280, int(img.height * ratio)))
        buf = io.BytesIO()
        img.convert("RGB").save(buf, format="JPEG", quality=q)
        return base64.b64encode(buf.getvalue()).decode("ascii")
    except Exception:
        return ""


def upload_single_file(server_url: str, token: str, cloud_folder: str, local_bytes_or_path, filename: str = "") -> dict:
    boundary = "----VGAgent" + uuid.uuid4().hex
    if isinstance(local_bytes_or_path, (bytes, bytearray)):
        data = bytes(local_bytes_or_path)
        fn = filename or "file.bin"
    else:
        fn = filename or os.path.basename(local_bytes_or_path)
        with open(local_bytes_or_path, "rb") as f:
            data = f.read()
    body = b"".join([
        f'--{boundary}\r\nContent-Disposition: form-data; name="folder"\r\n\r\n{cloud_folder}\r\n'.encode("utf-8"),
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{fn}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode("utf-8") + data + b"\r\n",
        f"--{boundary}--\r\n".encode("utf-8"),
    ])
    req = urllib.request.Request(server_url.rstrip("/") + "/api/v1/upload", data=body, headers={"Authorization": f"Bearer {token}", "Content-Type": f"multipart/form-data; boundary={boundary}"}, method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def refresh_vdrive_manifest() -> None:
    global VDRIVE_FILES
    cfg = load_cfg()
    srv, tok = cfg.get("server_url", "").rstrip("/"), cfg.get("api_token", "").strip()
    if not (srv and tok):
        return
    try:
        req = urllib.request.Request(f"{srv}/api/v1/sync-manifest", headers={"Authorization": f"Bearer {tok}"})
        with urllib.request.urlopen(req, timeout=15) as r:
            data = json.loads(r.read().decode("utf-8"))
        with VDRIVE_MANIFEST_LOCK:
            VDRIVE_FILES = data.get("files", [])
    except Exception:
        pass


def _evict_lru_cache() -> None:
    try:
        entries = []
        total = 0
        for fn in os.listdir(VDRIVE_CACHE_DIR):
            fp = os.path.join(VDRIVE_CACHE_DIR, fn)
            if os.path.isfile(fp):
                st = os.stat(fp)
                entries.append((st.st_atime, st.st_size, fp))
                total += st.st_size
        if total <= VDRIVE_MAX_CACHE_BYTES:
            return
        entries.sort(key=lambda x: x[0])
        for _, sz, fp in entries:
            if total <= VDRIVE_MAX_CACHE_BYTES * 0.75:
                break
            os.remove(fp)
            total -= sz
    except Exception:
        pass


def _fetch_vdrive_file_bytes(file_item: dict) -> bytes:
    cache_name = f"{file_item['id']}_{file_item.get('sha256', '')[:10]}.bin"
    cache_path = os.path.join(VDRIVE_CACHE_DIR, cache_name)
    if os.path.exists(cache_path):
        os.utime(cache_path, None)
        with open(cache_path, "rb") as fp:
            return fp.read()

    cfg = load_cfg()
    srv, tok = cfg.get("server_url", "").rstrip("/"), cfg.get("api_token", "").strip()
    req = urllib.request.Request(f"{srv}/api/v1/download/{file_item['id']}", headers={"Authorization": f"Bearer {tok}"})
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = r.read()
    with open(cache_path, "wb") as fp:
        fp.write(raw)
    threading.Thread(target=_evict_lru_cache, daemon=True).start()
    log_msg(f"[V:\\ On-Demand] Staženo do cache: {file_item['rel_path']}")
    return raw


class VirtualDriveWebDAVHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format, *args):
        return

    def _send_dav_headers(self):
        self.send_header("DAV", "1, 2")
        self.send_header("MS-Author-Via", "DAV")
        self.send_header("Allow", "OPTIONS, PROPFIND, GET, HEAD, PUT, MKCOL, DELETE")

    def do_OPTIONS(self):
        self.send_response(200)
        self._send_dav_headers()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_PROPFIND(self):
        clean = urllib.parse.unquote(self.path).strip("/")
        depth = self.headers.get("Depth", "1").strip()
        with VDRIVE_MANIFEST_LOCK:
            files = list(VDRIVE_FILES)

        matched_file = next((f for f in files if f["rel_path"].strip("/") == clean), None) if clean else None
        xml_rows = []
        if matched_file:
            href = "/" + urllib.parse.quote(matched_file["rel_path"])
            xml_rows.append(f"<D:response><D:href>{href}</D:href><D:propstat><D:prop><D:displayname>{html.escape(matched_file['name'])}</D:displayname><D:getcontentlength>{matched_file['size_bytes']}</D:getcontentlength><D:resourcetype/></D:prop><D:status>HTTP/1.1 200 OK</D:status></D:propstat></D:response>")
        else:
            prefix = (clean + "/") if clean else ""
            base_href = "/" + (urllib.parse.quote(clean) + "/" if clean else "")
            disp = os.path.basename(clean) if clean else "VaultGrid V:"
            xml_rows.append(f"<D:response><D:href>{base_href}</D:href><D:propstat><D:prop><D:displayname>{html.escape(disp)}</D:displayname><D:resourcetype><D:collection/></D:resourcetype></D:prop><D:status>HTTP/1.1 200 OK</D:status></D:propstat></D:response>")
            if depth != "0":
                subfolders = set()
                for f in files:
                    rp = f["rel_path"].strip("/")
                    if prefix and not rp.startswith(prefix):
                        continue
                    rel = rp[len(prefix):]
                    if "/" in rel:
                        subfolders.add(rel.split("/", 1)[0])
                    elif rel:
                        href = "/" + urllib.parse.quote(rp)
                        xml_rows.append(f"<D:response><D:href>{href}</D:href><D:propstat><D:prop><D:displayname>{html.escape(f['name'])}</D:displayname><D:getcontentlength>{f['size_bytes']}</D:getcontentlength><D:resourcetype/></D:prop><D:status>HTTP/1.1 200 OK</D:status></D:propstat></D:response>")
                for sf in sorted(subfolders):
                    sf_path = (prefix + sf).strip("/")
                    xml_rows.append(f"<D:response><D:href>/{urllib.parse.quote(sf_path)}/</D:href><D:propstat><D:prop><D:displayname>{html.escape(sf)}</D:displayname><D:resourcetype><D:collection/></D:resourcetype></D:prop><D:status>HTTP/1.1 200 OK</D:status></D:propstat></D:response>")

        body = ('<?xml version="1.0" encoding="utf-8"?><D:multistatus xmlns:D="DAV:">' + "".join(xml_rows) + "</D:multistatus>").encode("utf-8")
        self.send_response(207)
        self._send_dav_headers()
        self.send_header("Content-Type", 'application/xml; charset="utf-8"')
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_HEAD(self):
        self._handle_get(head_only=True)

    def do_GET(self):
        self._handle_get(head_only=False)

    def _handle_get(self, head_only: bool):
        clean = urllib.parse.unquote(self.path).strip("/")
        with VDRIVE_MANIFEST_LOCK:
            item = next((f for f in VDRIVE_FILES if f["rel_path"].strip("/") == clean), None)
        if not item:
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        mime, _ = mimetypes.guess_type(item["name"])
        if head_only:
            self.send_response(200)
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Type", mime or "application/octet-stream")
            self.send_header("Content-Length", str(item["size_bytes"]))
            self.end_headers()
            return
        try:
            raw = _fetch_vdrive_file_bytes(item)
            total = len(raw)
            rng = self.headers.get("Range", "")
            if rng.startswith("bytes=") and total > 0:
                try:
                    spec = rng.replace("bytes=", "", 1).split(",")[0].strip()
                    s_str, e_str = spec.split("-", 1)
                    start = int(s_str) if s_str else 0
                    end = int(e_str) if e_str else total - 1
                    start = max(0, min(start, total - 1))
                    end = max(start, min(end, total - 1))
                    part = raw[start:end + 1]
                    self.send_response(206)
                    self.send_header("Accept-Ranges", "bytes")
                    self.send_header("Content-Range", f"bytes {start}-{end}/{total}")
                    self.send_header("Content-Type", mime or "application/octet-stream")
                    self.send_header("Content-Length", str(len(part)))
                    self.end_headers()
                    self.wfile.write(part)
                    return
                except Exception:
                    pass

            self.send_response(200)
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Type", mime or "application/octet-stream")
            self.send_header("Content-Length", str(total))
            self.end_headers()
            self.wfile.write(raw)
        except Exception:
            self.send_response(502)
            self.send_header("Content-Length", "0")
            self.end_headers()

    def do_PUT(self):
        clean = urllib.parse.unquote(self.path).strip("/")
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length > 0 else b""
        cfg = load_cfg()
        srv, tok = cfg.get("server_url", "").rstrip("/"), cfg.get("api_token", "").strip()
        if srv and tok and clean and length > 0:
            cdir = "/" + os.path.dirname(clean) if os.path.dirname(clean) else "/"
            fn = os.path.basename(clean)
            try:
                upload_single_file(srv, tok, cdir, raw, filename=fn)
                refresh_vdrive_manifest()
                log_msg(f"[V:\\ -> Cloud] Nahráno: /{clean}")
            except Exception as exc:
                log_msg(f"[V:\\ Chyba uploadu] {exc}")
        self.send_response(201)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_MKCOL(self):
        self.send_response(201)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_DELETE(self):
        self.send_response(204)
        self.send_header("Content-Length", "0")
        self.end_headers()


def start_vdrive_server() -> None:
    def run_srv():
        try:
            srv = ThreadingHTTPServer(("127.0.0.1", VDRIVE_PORT), VirtualDriveWebDAVHandler)
            log_msg(f"Virtuální disk V:\\ engine připraven (http://localhost:{VDRIVE_PORT}/).")
            srv.serve_forever()
        except Exception as exc:
            log_msg(f"VDrive port {VDRIVE_PORT}: {exc}")

    def manifest_loop():
        while not STOP_EVENT.is_set():
            refresh_vdrive_manifest()
            STOP_EVENT.wait(15)

    threading.Thread(target=run_srv, daemon=True).start()
    threading.Thread(target=manifest_loop, daemon=True).start()


def mount_drive_letter(letter: str, url: str, user_arg: str = "") -> str:
    if os.name != "nt":
        return "Pouze pro Windows."
    try:
        subprocess.run(f"net use {letter} /delete /y", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NO_WIN)
        cmd = f'net use {letter} "{url}"' + (f" /user:{user_arg}" if user_arg else "") + " /persistent:no"
        res = subprocess.run(cmd, shell=True, capture_output=True, text=True, creationflags=NO_WIN)
        if res.returncode == 0:
            log_msg(f"Disk {letter} připojen ({url})")
            return f"Disk {letter} byl úspěšně připojen!"
        return (res.stderr or res.stdout or "Chyba připojení").strip()
    except Exception as exc:
        return str(exc)


def install_into_windows(cfg: dict) -> str:
    if os.name != "nt":
        return "Funguje pouze na Windows 10/11."
    try:
        if getattr(sys, "frozen", False):
            target_exe = os.path.join(APP_DIR, "VaultGrid-Agent.exe")
            if os.path.abspath(sys.executable).lower() != os.path.abspath(target_exe).lower():
                shutil.copy2(sys.executable, target_exe)
            launch_cmd = f'"{target_exe}" --tray'
            upload_cmd = f'"{target_exe}" --upload "%1"'
        else:
            target_py = os.path.join(APP_DIR, "vaultgrid_pc_agent.py")
            if os.path.abspath(__file__).lower() != os.path.abspath(target_py).lower():
                shutil.copy2(__file__, target_py)
            launch_cmd = f'"{sys.executable}" "{target_py}" --tray'
            upload_cmd = f'"{sys.executable}" "{target_py}" --upload "%1"'

        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run") as key:
            winreg.SetValueEx(key, "VaultGridAgent", 0, winreg.REG_SZ, launch_cmd)
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Classes\*\shell\VaultGridUpload") as key:
            winreg.SetValueEx(key, "", 0, winreg.REG_SZ, "Nahrát do VaultGrid")
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Classes\*\shell\VaultGridUpload\command") as key:
            winreg.SetValueEx(key, "", 0, winreg.REG_SZ, upload_cmd)

        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        if os.path.isdir(desktop) and getattr(sys, "frozen", False):
            ps = f'$s=(New-Object -COM WScript.Shell).CreateShortcut("{desktop}\\VaultGrid Agent.lnk");$s.TargetPath="{target_exe}";$s.Save()'
            subprocess.run(["powershell", "-NoProfile", "-Command", ps], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NO_WIN)

        log_msg("Nainstalováno do Windows (Auto-Start + Pravé tlačítko + Plocha).")
        return "Úspěšně nainstalováno!"
    except Exception as exc:
        return f"Chyba: {exc}"


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            c = f.read(1048576)
            if not c:
                break
            h.update(c)
    return h.hexdigest()


def sync_worker() -> None:
    last_core_hb = 0.0
    while not STOP_EVENT.is_set():
        cfg = load_cfg()
        srv, tok, wdir = cfg.get("server_url", "").rstrip("/"), cfg.get("api_token", "").strip(), cfg.get("sync_dir", "")
        dev_id = cfg.get("device_id", "").strip()

        if srv and tok and dev_id and (time.time() - last_core_hb > 30):
            try:
                free_gb = max(1, int(shutil.disk_usage(wdir or os.path.expanduser("~")).free / (1024 ** 3)))
                mac, _ = _get_mac_and_ip()
                hb_req = urllib.request.Request(
                    f"{srv}/api/core/heartbeat",
                    data=json.dumps({"device_id": dev_id, "disk_free_gb": free_gb, "mac_address": mac}).encode("utf-8"),
                    headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"},
                    method="POST",
                )
                urllib.request.urlopen(hb_req, timeout=8)
                last_core_hb = time.time()
            except Exception:
                pass

        if srv and tok and wdir:
            os.makedirs(wdir, exist_ok=True)
            st_file = os.path.join(wdir, ".vg_sync_state.json")
            known = json.load(open(st_file, "r", encoding="utf-8")) if os.path.exists(st_file) else {}
            try:
                req = urllib.request.Request(f"{srv}/api/v1/sync-manifest", headers={"Authorization": f"Bearer {tok}"})
                with urllib.request.urlopen(req, timeout=20) as r:
                    manifest = json.loads(r.read().decode("utf-8"))
                for rf in manifest.get("files", []):
                    rel, r_hash = rf["rel_path"], rf.get("sha256", "")
                    if not r_hash:
                        continue
                    lfp = os.path.join(wdir, rel.replace("/", os.sep))
                    if not os.path.exists(lfp) or (_sha256_file(lfp) != r_hash and _sha256_file(lfp) == known.get(rel, "")):
                        os.makedirs(os.path.dirname(lfp), exist_ok=True)
                        dreq = urllib.request.Request(f"{srv}/api/v1/download/{rf['id']}", headers={"Authorization": f"Bearer {tok}"})
                        with urllib.request.urlopen(dreq, timeout=60) as dr:
                            with open(lfp, "wb") as fp:
                                fp.write(dr.read())
                        known[rel] = r_hash
                        log_msg(f"[Cloud -> PC] {rel}")

                for root, _, files in os.walk(wdir):
                    for fn in files:
                        if fn.startswith(".") or fn.endswith(".tmp"):
                            continue
                        fp = os.path.join(root, fn)
                        rel = os.path.relpath(fp, wdir).replace("\\", "/")
                        lh = _sha256_file(fp)
                        if known.get(rel) != lh:
                            cdir = "/" + os.path.dirname(rel) if os.path.dirname(rel) else "/"
                            if upload_single_file(srv, tok, cdir, fp).get("status") == "ok":
                                known[rel] = lh
                                log_msg(f"[PC -> Cloud] {rel}")

                with open(st_file, "w", encoding="utf-8") as sf:
                    json.dump(known, sf, indent=2)
            except Exception:
                pass
        STOP_EVENT.wait(10)


def _is_path_allowed(path: str, cfg: dict) -> bool:
    if cfg.get("share_all_drives", True):
        return True
    base = os.path.abspath(cfg.get("sync_dir", os.path.expanduser("~")))
    return os.path.abspath(path).lower().startswith(base.lower())


def handle_rpc(msg: dict, cfg: dict) -> dict:
    req_id, cmd = msg.get("req_id", ""), msg.get("cmd", "")
    try:
        if cmd == "key_state" and os.name == "nt":
            u32 = ctypes.windll.user32
            k = str(msg.get("key") or "").lower()
            st = str(msg.get("state") or "down").lower()
            game_vk = {
                "w": 0x57, "a": 0x41, "s": 0x53, "d": 0x44,
                "e": 0x45, "f": 0x46, "q": 0x51, "r": 0x52,
                "space": 0x20, "shift": 0xA0, "ctrl": 0xA2,
                "esc": 0x1B, "enter": 0x0D, "tab": 0x09,
                "up": 0x26, "down": 0x28, "left": 0x25, "right": 0x27,
            }
            vk = game_vk.get(k)
            if vk:
                scan = u32.MapVirtualKeyW(vk, 0)
                flags = 0 if st == "down" else 2
                u32.keybd_event(vk, scan, flags, 0)
                return {"req_id": req_id, "ok": True}
            return {"req_id": req_id, "ok": False, "error": "Neznámá klávesa"}

        if cmd == "clipboard_set" and os.name == "nt":
            b64_txt = re.sub(r"[^A-Za-z0-9+/=]", "", str(msg.get("b64") or ""))
            ps = f"[System.Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('{b64_txt}')) | Set-Clipboard"
            subprocess.run(["powershell", "-NoProfile", "-Command", ps], creationflags=NO_WIN, timeout=8)
            log_msg("[Continuity] Text z mobilu uložen do schránky PC (Ctrl+V).")
            return {"req_id": req_id, "ok": True}

        if cmd == "clipboard_get" and os.name == "nt":
            ps = "$t = Get-Clipboard -Raw; if ($t) { [Convert]::ToBase64String([System.Text.Encoding]::UTF8.GetBytes($t)) }"
            res = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, creationflags=NO_WIN, timeout=8)
            return {"req_id": req_id, "ok": True, "b64": (res.stdout or "").strip()}

        if cmd == "beam_open":
            url = str(msg.get("url") or "").strip()
            if url and (url.startswith("http://") or url.startswith("https://")):
                webbrowser.open(url)
                log_msg(f"[WarpBeam] Otevřen odkaz z mobilu: {url}")
                return {"req_id": req_id, "ok": True}
            if msg.get("b64") and msg.get("name"):
                os.makedirs(BEAM_DIR, exist_ok=True)
                safe_fn = re.sub(r"[^a-zA-Z0-9._-]", "_", os.path.basename(msg["name"]))
                dest = os.path.join(BEAM_DIR, safe_fn)
                with open(dest, "wb") as fp:
                    fp.write(base64.b64decode(msg["b64"]))
                if os.name == "nt":
                    os.startfile(dest)
                log_msg(f"[WarpBeam] Přijat a otevřen soubor z mobilu: {safe_fn}")
                return {"req_id": req_id, "ok": True}
            return {"req_id": req_id, "ok": False, "error": "Neplatný WarpBeam požadavek"}

        if cmd == "media_key" and os.name == "nt":
            u32 = ctypes.windll.user32
            kmap = {"mute": 0xAD, "vol_down": 0xAE, "vol_up": 0xAF, "next": 0xB0, "prev": 0xB1, "play_pause": 0xB3}
            vk = kmap.get(str(msg.get("key") or "").lower())
            if vk:
                u32.keybd_event(vk, 0, 0, 0)
                u32.keybd_event(vk, 0, 2, 0)
                return {"req_id": req_id, "ok": True}
            return {"req_id": req_id, "ok": False, "error": "Neznámá mediální klávesa"}

        if cmd == "ls":
            path = (msg.get("path") or "").strip()
            if not path:
                if cfg.get("share_all_drives", True):
                    items = [{"name": f"Disk {d}", "path": d, "is_dir": True, "size": 0, "info": "LOKÁLNÍ DISK"} for d in get_windows_drives()]
                else:
                    sd = cfg.get("sync_dir", os.path.expanduser("~"))
                    items = [{"name": os.path.basename(sd), "path": sd, "is_dir": True, "size": 0, "info": "SDÍLENÁ SLOŽKA"}]
                return {"req_id": req_id, "ok": True, "items": items}
            if not _is_path_allowed(path, cfg):
                return {"req_id": req_id, "ok": False, "items": [], "error": "Cesta zakázána"}
            entries = []
            for name in sorted(os.listdir(path), key=lambda x: (not os.path.isdir(os.path.join(path, x)), x.lower())):
                full = os.path.join(path, name)
                is_dir = os.path.isdir(full)
                try:
                    sz = 0 if is_dir else os.path.getsize(full)
                except Exception:
                    sz = 0
                entries.append({"name": name, "path": full, "is_dir": is_dir, "size": sz})
            return {"req_id": req_id, "ok": True, "items": entries[:500]}

        if cmd == "read_chunk":
            path = msg.get("path", "")
            if not (_is_path_allowed(path, cfg) and os.path.isfile(path)):
                return {"req_id": req_id, "ok": False, "error": "Soubor nenalezen"}
            offset, length = int(msg.get("offset") or 0), min(4 * 1024 * 1024, int(msg.get("length") or 1048576))
            total_size = os.path.getsize(path)
            with open(path, "rb") as fp:
                fp.seek(offset)
                chunk = fp.read(length)
            return {"req_id": req_id, "ok": True, "total_size": total_size, "b64": base64.b64encode(chunk).decode("ascii")}

        if cmd == "write":
            dpath, name = msg.get("dir_path", ""), os.path.basename(msg.get("name") or "upload.bin")
            if not (_is_path_allowed(dpath, cfg) and os.path.isdir(dpath)):
                return {"req_id": req_id, "ok": False, "error": "Cíl nepovolen"}
            with open(os.path.join(dpath, name), "wb") as fp:
                fp.write(base64.b64decode(msg.get("b64", "")))
            log_msg(f"[Mobil/Cloud -> PC] Uloženo: {os.path.join(dpath, name)}")
            return {"req_id": req_id, "ok": True}

        if cmd == "http_proxy":
            target = msg.get("target", "").rstrip("/")
            path = msg.get("path", "/")
            query = msg.get("query", "")
            full_url = target + path + (f"?{query}" if query else "")
            body = base64.b64decode(msg["body_b64"]) if msg.get("body_b64") else None
            req = urllib.request.Request(full_url, data=body, headers=msg.get("headers") or {}, method=msg.get("method", "GET"))
            try:
                with urllib.request.urlopen(req, timeout=25) as r:
                    return {"req_id": req_id, "ok": True, "status": r.status, "headers": dict(r.headers), "body_b64": base64.b64encode(r.read()).decode("ascii")}
            except urllib.error.HTTPError as he:
                return {"req_id": req_id, "ok": True, "status": he.code, "headers": dict(he.headers), "body_b64": base64.b64encode(he.read()).decode("ascii")}

        if cmd == "screenshot":
            b64_img = capture_screen_turbo(int(msg.get("quality") or 52))
            return {"req_id": req_id, "ok": bool(b64_img), "b64": b64_img}

        if cmd == "mouse_click" and os.name == "nt":
            u32 = ctypes.windll.user32
            sw, sh = u32.GetSystemMetrics(0), u32.GetSystemMetrics(1)
            px = int(float(msg.get("x_pct", 0.5)) * sw)
            py = int(float(msg.get("y_pct", 0.5)) * sh)
            u32.SetCursorPos(px, py)
            btn = msg.get("button", "left")
            if btn == "right":
                u32.mouse_event(0x0008, 0, 0, 0, 0)
                u32.mouse_event(0x0010, 0, 0, 0, 0)
            elif btn == "double":
                for _ in range(2):
                    u32.mouse_event(0x0002, 0, 0, 0, 0)
                    u32.mouse_event(0x0004, 0, 0, 0, 0)
            else:
                u32.mouse_event(0x0002, 0, 0, 0, 0)
                u32.mouse_event(0x0004, 0, 0, 0, 0)
            return {"req_id": req_id, "ok": True}

        if cmd == "key_text" and os.name == "nt":
            txt = str(msg.get("text") or "")
            ps_txt = txt.replace("'", "''")
            ps_cmd = f"Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.SendKeys]::SendWait('{ps_txt}')"
            subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], creationflags=NO_WIN, timeout=8)
            return {"req_id": req_id, "ok": True}

        if cmd == "key_combo" and os.name == "nt":
            u32 = ctypes.windll.user32
            combo = str(msg.get("combo", "")).lower()
            vk_map = {"enter": 0x0D, "backspace": 0x08, "esc": 0x1B, "win": 0x5B, "tab": 0x09, "space": 0x20}
            if combo in vk_map:
                vk = vk_map[combo]
                u32.keybd_event(vk, 0, 0, 0)
                u32.keybd_event(vk, 0, 2, 0)
            elif combo == "win+d":
                u32.keybd_event(0x5B, 0, 0, 0); u32.keybd_event(0x44, 0, 0, 0)
                u32.keybd_event(0x44, 0, 2, 0); u32.keybd_event(0x5B, 0, 2, 0)
            elif combo == "alt+tab":
                u32.keybd_event(0x12, 0, 0, 0); u32.keybd_event(0x09, 0, 0, 0)
                u32.keybd_event(0x09, 0, 2, 0); u32.keybd_event(0x12, 0, 2, 0)
            elif combo == "alt+f4":
                u32.keybd_event(0x12, 0, 0, 0); u32.keybd_event(0x73, 0, 0, 0)
                u32.keybd_event(0x73, 0, 2, 0); u32.keybd_event(0x12, 0, 2, 0)
            elif combo == "ctrl+shift+esc":
                u32.keybd_event(0x11, 0, 0, 0); u32.keybd_event(0x10, 0, 0, 0); u32.keybd_event(0x1B, 0, 0, 0)
                u32.keybd_event(0x1B, 0, 2, 0); u32.keybd_event(0x10, 0, 2, 0); u32.keybd_event(0x11, 0, 2, 0)
            elif combo in ("ctrl+c", "ctrl+v", "ctrl+s", "ctrl+a", "ctrl+x", "ctrl+z"):
                k = ord(combo.split("+")[1].upper())
                u32.keybd_event(0x11, 0, 0, 0); u32.keybd_event(k, 0, 0, 0)
                u32.keybd_event(k, 0, 2, 0); u32.keybd_event(0x11, 0, 2, 0)
            return {"req_id": req_id, "ok": True}

        if cmd == "wol_send":
            mac_raw = str(msg.get("mac") or "").replace(":", "").replace("-", "").strip()
            if len(mac_raw) == 12:
                pkt = b"\xff" * 6 + bytes.fromhex(mac_raw) * 16
                with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                    s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                    s.sendto(pkt, ("255.255.255.255", 9))
                log_msg(f"[Wake-on-LAN] Magic Packet odeslán pro {mac_raw}")
                return {"req_id": req_id, "ok": True}
            return {"req_id": req_id, "ok": False, "error": "Neplatná MAC"}

        if cmd == "exec":
            ps_cmd = msg.get("command", "")
            res = subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True, text=True, timeout=18, creationflags=NO_WIN)
            return {"req_id": req_id, "ok": True, "output": ((res.stdout or "") + (res.stderr or "")).strip() or "(bez výstupu)"}

        if cmd == "procs":
            import psutil
            procs = []
            for p in psutil.process_iter(["pid", "name", "memory_info"]):
                try:
                    mi = p.info.get("memory_info")
                    procs.append({"pid": p.info["pid"], "name": p.info["name"] or "", "mem_mb": round((mi.rss / (1024 * 1024)), 1) if mi else 0})
                except Exception:
                    pass
            procs.sort(key=lambda x: x["mem_mb"], reverse=True)
            return {"req_id": req_id, "ok": True, "procs": procs[:25]}

        if cmd == "kill":
            import psutil
            psutil.Process(int(msg.get("pid") or 0)).terminate()
            return {"req_id": req_id, "ok": True, "message": "Proces ukončen."}

        if cmd == "lock_pc":
            if os.name == "nt":
                ctypes.windll.user32.LockWorkStation()
            return {"req_id": req_id, "ok": True, "message": "Počítač uzamčen."}

        if cmd == "sleep_pc":
            if os.name == "nt":
                subprocess.Popen("rundll32.exe powrprof.dll,SetSuspendState 0,1,0", shell=True, creationflags=NO_WIN)
            return {"req_id": req_id, "ok": True, "message": "Přechod do spánku."}

        if cmd == "mount_webdav":
            return {"req_id": req_id, "ok": True, "message": mount_drive_letter("Z:", cfg.get("server_url", "").rstrip("/") + "/webdav/", cfg.get("username", "admin"))}

        return {"req_id": req_id, "ok": False, "error": "Neznámý příkaz"}
    except Exception as exc:
        return {"req_id": req_id, "ok": False, "error": str(exc)}


async def tcp_target_bridge(srv: str, tok: str, conn_id: str, host: str, port: int) -> None:
    import websockets
    ws_base = srv.rstrip("/").replace("https://", "wss://").replace("http://", "ws://")
    url = f"{ws_base}/ws/tcp-target?token={tok}&conn_id={conn_id}"
    try:
        reader, writer = await asyncio.open_connection(host, port)
        async with websockets.connect(url, max_size=16 * 1024 * 1024) as ws:
            log_msg(f"[Mesh VPN] TCP spojení -> {host}:{port}")

            async def tcp_to_ws():
                try:
                    while True:
                        data = await reader.read(65536)
                        if not data:
                            break
                        await ws.send(data)
                except Exception:
                    pass

            async def ws_to_tcp():
                try:
                    async for raw in ws:
                        if isinstance(raw, (bytes, bytearray)):
                            writer.write(raw)
                            await writer.drain()
                except Exception:
                    pass

            await asyncio.gather(tcp_to_ws(), ws_to_tcp())
        writer.close()
    except Exception as exc:
        log_msg(f"[Mesh VPN chyba] {exc}")


async def start_local_tcp_forwarder(local_port: int, target_agent: str, remote_host: str, remote_port: int) -> None:
    import websockets

    async def handle_client(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        cfg = load_cfg()
        ws_base = cfg["server_url"].rstrip("/").replace("https://", "wss://").replace("http://", "ws://")
        tok = cfg["api_token"].strip()
        url = f"{ws_base}/ws/tcp-relay?token={tok}&target_agent={urllib.parse.quote(target_agent)}&host={urllib.parse.quote(remote_host)}&port={remote_port}"
        try:
            async with websockets.connect(url, max_size=16 * 1024 * 1024) as ws:
                async def c2ws():
                    try:
                        while True:
                            data = await reader.read(65536)
                            if not data:
                                break
                            await ws.send(data)
                    except Exception:
                        pass

                async def ws2c():
                    try:
                        async for raw in ws:
                            if isinstance(raw, (bytes, bytearray)):
                                writer.write(raw)
                                await writer.drain()
                    except Exception:
                        pass

                await asyncio.gather(c2ws(), ws2c())
        except Exception as exc:
            log_msg(f"[TCP Forwarder] {exc}")
        finally:
            writer.close()

    server = await asyncio.start_server(handle_client, "127.0.0.1", local_port)
    log_msg(f"[Mesh VPN] Naslouchám na 127.0.0.1:{local_port} -> {target_agent}")
    async with server:
        await server.serve_forever()


async def ws_bridge_loop() -> None:
    import websockets
    while not STOP_EVENT.is_set():
        cfg = load_cfg()
        srv, tok = cfg.get("server_url", "").rstrip("/"), cfg.get("api_token", "").strip()
        if not (srv and tok):
            await asyncio.sleep(3)
            continue
        ws_base = srv.replace("https://", "wss://").replace("http://", "ws://")
        url = f"{ws_base}/ws/pc-bridge?token={tok}&pc={urllib.parse.quote(cfg.get('pc_name', 'Windows-PC'))}"
        try:
            async with websockets.connect(url, max_size=64 * 1024 * 1024) as ws:
                log_msg("Bridge 4.2 Gaming & Continuity připojen.")
                async def hb():
                    while not STOP_EVENT.is_set():
                        await ws.send(json.dumps({"type": "heartbeat", "stats": get_system_stats()}))
                        await asyncio.sleep(5)
                hb_task = asyncio.create_task(hb())
                try:
                    async for raw in ws:
                        msg = json.loads(raw)
                        if msg.get("cmd") == "tcp_open":
                            asyncio.create_task(tcp_target_bridge(srv, tok, msg["conn_id"], msg["host"], int(msg["port"])))
                        else:
                            resp = await asyncio.to_thread(handle_rpc, msg, load_cfg())
                            await ws.send(json.dumps(resp))
                finally:
                    hb_task.cancel()
        except Exception as exc:
            log_msg(f"Tunel odpojen ({exc}), zkouším za 5s...")
            await asyncio.sleep(5)


class VaultGridApp:
    def __init__(self, start_minimized: bool = False) -> None:
        self.cfg = load_cfg()
        self.root = tk.Tk()
        self.root.title(f"VaultGrid PC Agent v{AGENT_VERSION} TITAN — Windows 11")
        self.root.geometry("780x670")
        self.root.configure(bg="#070b12")

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook", background="#070b12", borderwidth=0)
        style.configure("TNotebook.Tab", background="#111928", foreground="#cbd5e1", padding=[12, 6])
        style.map("TNotebook.Tab", background=[("selected", "#1e293b")], foreground=[("selected", "#38bdf8")])

        header = tk.Frame(self.root, bg="#070b12", padx=16, pady=10)
        header.pack(fill="x")
        tk.Label(header, text=f"⚡ VaultGrid PC Agent v{AGENT_VERSION} TITAN", fg="#38bdf8", bg="#070b12", font=("Segoe UI", 15, "bold")).pack(anchor="w")
        tk.Label(header, text="Cloud Gaming • Universal Continuity • 1-Klik Párování • Disk V:\\ • Tunely & VPN", fg="#94a3b8", bg="#070b12", font=("Segoe UI", 9)).pack(anchor="w")

        nb = ttk.Notebook(self.root)
        nb.pack(fill="both", expand=True, padx=14, pady=(0, 10))

        t1 = tk.Frame(nb, bg="#070b12", padx=12, pady=10)
        nb.add(t1, text="Připojení & Disky (V:\\ / Z:\\)")

        pair_box = tk.Frame(t1, bg="#0f172a", padx=10, pady=8, highlightbackground="#38bdf8", highlightthickness=1)
        pair_box.pack(fill="x", pady=(0, 10))
        tk.Label(pair_box, text="🔗 Rychlé 1-Klik Párování (zadej 6místný kód z /byos):", fg="#38bdf8", bg="#0f172a", font=("Segoe UI", 9, "bold")).pack(side="left", padx=(0, 8))
        self.pair_code_var = tk.StringVar()
        tk.Entry(pair_box, textvariable=self.pair_code_var, width=14, bg="#070b12", fg="#fff", font=("Consolas", 11, "bold"), relief="flat", insertbackground="#fff").pack(side="left", ipady=4, padx=4)
        tk.Button(pair_box, text="⚡ Spárovat PC", command=self.do_pair_code, bg="#38bdf8", fg="#050a14", font=("Segoe UI", 9, "bold"), relief="flat", padx=10, pady=4).pack(side="left", padx=4)
        tk.Button(pair_box, text="Získat kód", command=lambda: webbrowser.open(self.vars["server_url"].get().rstrip("/") + "/byos"), bg="#1e293b", fg="#cbd5e1", relief="flat", padx=8, pady=4).pack(side="right")

        self.vars = {}
        for label, key, secret in [
            ("URL VaultGrid serveru:", "server_url", False),
            ("Osobní API Token:", "api_token", True),
            ("Uživatelské jméno:", "username", False),
            ("Název tohoto PC:", "pc_name", False),
            ("Složka Sync (PC <-> Cloud):", "sync_dir", False),
        ]:
            row = tk.Frame(t1, bg="#070b12")
            row.pack(fill="x", pady=3)
            tk.Label(row, text=label, fg="#cbd5e1", bg="#070b12", width=26, anchor="w").pack(side="left")
            v = tk.StringVar(value=self.cfg.get(key, ""))
            self.vars[key] = v
            tk.Entry(row, textvariable=v, bg="#111928", fg="#f8fafc", insertbackground="#fff", show="*" if secret else "", relief="flat").pack(side="left", fill="x", expand=True, ipady=4, padx=4)
            if key == "sync_dir":
                tk.Button(row, text="Vybrat", command=self.pick_dir, bg="#1e293b", fg="#fff", relief="flat").pack(side="left")

        self.var_drives = tk.BooleanVar(value=self.cfg.get("share_all_drives", True))
        tk.Checkbutton(t1, text="Povolit vzdálený přístup ke všem diskům (C:\\, D:\\...) z /my-pc", variable=self.var_drives, bg="#070b12", fg="#e2e8f0", selectcolor="#111928").pack(anchor="w", pady=5)

        b1 = tk.Frame(t1, bg="#070b12")
        b1.pack(fill="x", pady=6)
        tk.Button(b1, text="💾 Uložit & Připojit", command=self.save_and_connect, bg="#38bdf8", fg="#050a14", font=("Segoe UI", 9, "bold"), relief="flat", padx=9, pady=6).pack(side="left", padx=(0, 5))
        tk.Button(b1, text="⚡ Virtuální disk V:\\ (0 MB)", command=self.do_mount_v, bg="#6366f1", fg="#fff", font=("Segoe UI", 9, "bold"), relief="flat", padx=9, pady=6).pack(side="left", padx=(0, 5))
        tk.Button(b1, text="💿 WebDAV Z:\\", command=self.do_mount_z, bg="#1e293b", fg="#f8fafc", relief="flat", padx=9, pady=6).pack(side="left", padx=(0, 5))
        tk.Button(b1, text="⚙️ Instalovat do Win", command=self.do_install, bg="#10b981", fg="#050a14", font=("Segoe UI", 9, "bold"), relief="flat", padx=9, pady=6).pack(side="left", padx=(0, 5))
        tk.Button(b1, text="🔄 Update", command=lambda: threading.Thread(target=check_and_apply_update, args=(False,), daemon=True).start(), bg="#1e293b", fg="#f8fafc", relief="flat", padx=9, pady=6).pack(side="left")

        self.log_box = tk.Text(t1, height=11, bg="#02050c", fg="#38bdf8", font=("Consolas", 9), relief="flat")
        self.log_box.pack(fill="both", expand=True, pady=(8, 0))

        t2 = tk.Frame(nb, bg="#070b12", padx=12, pady=10)
        nb.add(t2, text="Edge Tunely (/t/...)")
        tk.Label(t2, text="Vystavte lokální web nebo Docker z tohoto PC na veřejnou adresu /t/{slug}/", fg="#94a3b8", bg="#070b12").pack(anchor="w", pady=(0, 8))

        r2 = tk.Frame(t2, bg="#070b12")
        r2.pack(fill="x", pady=4)
        self.t_slug = tk.Entry(r2, bg="#111928", fg="#fff", relief="flat", width=14); self.t_slug.insert(0, "muj-web")
        self.t_target = tk.Entry(r2, bg="#111928", fg="#fff", relief="flat"); self.t_target.insert(0, "http://127.0.0.1:3000")
        self.t_pub = tk.BooleanVar(value=True)
        tk.Label(r2, text="Slug:", fg="#cbd5e1", bg="#070b12").pack(side="left")
        self.t_slug.pack(side="left", padx=4, ipady=4)
        tk.Label(r2, text="Cíl:", fg="#cbd5e1", bg="#070b12").pack(side="left")
        self.t_target.pack(side="left", fill="x", expand=True, padx=4, ipady=4)
        tk.Checkbutton(r2, text="Veřejný", variable=self.t_pub, bg="#070b12", fg="#e2e8f0", selectcolor="#111928").pack(side="left")
        tk.Button(r2, text="+ Přidat Tunel", command=self.add_tunnel, bg="#38bdf8", fg="#050a14", relief="flat", padx=10, pady=4).pack(side="left", padx=4)

        self.tun_list = tk.Listbox(t2, bg="#111928", fg="#f8fafc", relief="flat", height=10)
        self.tun_list.pack(fill="both", expand=True, pady=8)
        b2 = tk.Frame(t2, bg="#070b12")
        b2.pack(fill="x")
        tk.Button(b2, text="Smazat vybraný tunel", command=self.del_tunnel, bg="#ef4444", fg="#fff", relief="flat", padx=10, pady=5).pack(side="left")
        tk.Button(b2, text="Otevřít /tunnels v prohlížeči", command=lambda: webbrowser.open(self.vars["server_url"].get().rstrip("/") + "/tunnels"), bg="#1e293b", fg="#fff", relief="flat", padx=10, pady=5).pack(side="right")
        self.refresh_tunnel_list()

        t3 = tk.Frame(nb, bg="#070b12", padx=12, pady=10)
        nb.add(t3, text="Zero-Trust VPN (RDP / LAN)")
        tk.Label(t3, text="Připojte se z tohoto PC ke Vzdálené ploše (RDP 3389), routeru nebo NASu na jiném vašem PC:", fg="#94a3b8", bg="#070b12").pack(anchor="w", pady=(0, 10))

        self.v_lport = tk.StringVar(value="13389")
        self.v_tagent = tk.StringVar(value=f"{self.cfg.get('username','admin')}:Domaci-PC")
        self.v_rhost = tk.StringVar(value="127.0.0.1")
        self.v_rport = tk.StringVar(value="3389")

        for lbl, var in [
            ("Lokální port na tomto PC (např. 13389):", self.v_lport),
            ("Cílový Agent ID (uzivatel:Nazev-PC):", self.v_tagent),
            ("Vzdálená IP v domácí síti (127.0.0.1 / 192.168.1.1):", self.v_rhost),
            ("Vzdálený TCP port (3389=RDP, 80=Web, 22=SSH):", self.v_rport),
        ]:
            rf = tk.Frame(t3, bg="#070b12")
            rf.pack(fill="x", pady=4)
            tk.Label(rf, text=lbl, fg="#cbd5e1", bg="#070b12", width=42, anchor="w").pack(side="left")
            tk.Entry(rf, textvariable=var, bg="#111928", fg="#fff", relief="flat").pack(side="left", fill="x", expand=True, ipady=4)

        tk.Button(t3, text="🚀 Spustit TCP / RDP Mesh Tunel", command=self.start_tcp_mesh, bg="#10b981", fg="#050a14", font=("Segoe UI", 10, "bold"), relief="flat", padx=14, pady=8).pack(anchor="w", pady=12)
        tk.Label(t3, text="Po spuštění otevřete ve Windows 'Připojení ke vzdálené ploše' a zadejte: 127.0.0.1:13389", fg="#38bdf8", bg="#070b12").pack(anchor="w")

        self.root.protocol("WM_DELETE_WINDOW", self.root.withdraw)
        self.poll_logs()
        self.start_tray()
        self.root.after(4000, lambda: threading.Thread(target=check_and_apply_update, args=(True,), daemon=True).start())
        if start_minimized:
            self.root.withdraw()

    def do_pair_code(self):
        srv = self.vars["server_url"].get().strip().rstrip("/")
        code = self.pair_code_var.get().strip()
        pc_name = self.vars["pc_name"].get().strip()
        try:
            res = claim_pairing_code(srv, code, pc_name)
            self.cfg = load_cfg()
            self.vars["api_token"].set(res["api_token"])
            self.vars["username"].set(res.get("owner", "admin"))
            self.pair_code_var.set("")
            refresh_vdrive_manifest()
            messagebox.showinfo("Spárováno!", f"PC '{pc_name}' je propojeno s účtem {res.get('owner')}!")
        except Exception as exc:
            messagebox.showerror("Chyba párování", str(exc))

    def pick_dir(self):
        d = filedialog.askdirectory()
        if d:
            self.vars["sync_dir"].set(d)

    def save_and_connect(self):
        for k, v in self.vars.items():
            self.cfg[k] = v.get().strip()
        self.cfg["share_all_drives"] = self.var_drives.get()
        save_cfg(self.cfg)
        refresh_vdrive_manifest()
        log_msg("Nastavení uloženo.")

    def do_mount_v(self):
        self.save_and_connect()
        messagebox.showinfo("Virtuální disk V:\\", mount_drive_letter("V:", f"http://localhost:{VDRIVE_PORT}/"))

    def do_mount_z(self):
        self.save_and_connect()
        messagebox.showinfo("WebDAV Z:\\", mount_drive_letter("Z:", self.cfg["server_url"].rstrip("/") + "/webdav/", self.cfg["username"]))

    def do_install(self):
        self.save_and_connect()
        messagebox.showinfo("Instalace", install_into_windows(self.cfg))

    def refresh_tunnel_list(self):
        self.tun_list.delete(0, "end")
        for t in self.cfg.get("tunnels", []):
            self.tun_list.insert("end", f"/t/{t['slug']}/  ->  {t['target']}  ({'Veřejný' if t.get('public', True) else 'Soukromý'})")

    def add_tunnel(self):
        slug = self.t_slug.get().strip().lower()
        target = self.t_target.get().strip()
        if not (slug and target):
            return
        tunnels = [t for t in self.cfg.get("tunnels", []) if t["slug"] != slug]
        tunnels.append({"slug": slug, "target": target, "public": self.t_pub.get()})
        self.cfg["tunnels"] = tunnels
        save_cfg(self.cfg)
        self.refresh_tunnel_list()
        log_msg(f"Přidán Edge Tunel /t/{slug}/ -> {target}")

    def del_tunnel(self):
        sel = self.tun_list.curselection()
        if not sel:
            return
        idx = sel[0]
        tunnels = self.cfg.get("tunnels", [])
        if idx < len(tunnels):
            tunnels.pop(idx)
            self.cfg["tunnels"] = tunnels
            save_cfg(self.cfg)
            self.refresh_tunnel_list()

    def start_tcp_mesh(self):
        self.save_and_connect()
        lp = int(self.v_lport.get().strip())
        ta = self.v_tagent.get().strip()
        rh = self.v_rhost.get().strip()
        rp = int(self.v_rport.get().strip())
        threading.Thread(target=lambda: asyncio.run(start_local_tcp_forwarder(lp, ta, rh, rp)), daemon=True).start()
        messagebox.showinfo("Mesh VPN", f"Tunel aktivní na 127.0.0.1:{lp} -> {ta} ({rh}:{rp})")

    def start_tray(self):
        def run_tray():
            try:
                import pystray
                from PIL import Image, ImageDraw
                img = Image.new("RGB", (64, 64), (12, 18, 30))
                draw = ImageDraw.Draw(img)
                draw.rounded_rectangle([8, 8, 56, 56], radius=12, fill=(56, 189, 248))
                draw.text((20, 22), "VG", fill=(7, 11, 18))
                icon = pystray.Icon("VaultGrid", img, f"VaultGrid Agent v{AGENT_VERSION}", menu=pystray.Menu(
                    pystray.MenuItem("Otevřít VaultGrid Agent", lambda i, it: self.root.after(0, self.root.deiconify)),
                    pystray.MenuItem("Připojit Virtuální disk V:\\", lambda i, it: mount_drive_letter("V:", f"http://localhost:{VDRIVE_PORT}/")),
                    pystray.MenuItem("Otevřít složku Sync", lambda i, it: os.startfile(self.cfg["sync_dir"]) if os.name == "nt" else None),
                    pystray.MenuItem("Ukončit", lambda i, it: (icon.stop(), STOP_EVENT.set(), self.root.after(0, self.root.destroy))),
                ))
                icon.run()
            except Exception:
                pass
        threading.Thread(target=run_tray, daemon=True).start()

    def poll_logs(self):
        while not LOG_QUEUE.empty():
            self.log_box.insert("end", LOG_QUEUE.get_nowait() + "\n")
            self.log_box.see("end")
        self.root.after(300, self.poll_logs)

    def run(self):
        self.root.mainloop()


def main():
    if os.name == "nt":
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

    parser = argparse.ArgumentParser()
    parser.add_argument("--tray", action="store_true")
    parser.add_argument("--upload", default="")
    parser.add_argument("--pair", default="")
    args = parser.parse_args()
    cfg = load_cfg()

    if args.pair:
        try:
            claim_pairing_code(cfg["server_url"], args.pair, cfg.get("pc_name", "Windows-PC"))
            cfg = load_cfg()
        except Exception as exc:
            print(f"Chyba párování: {exc}")

    if args.upload:
        if not (cfg.get("server_url") and cfg.get("api_token")):
            messagebox.showerror("VaultGrid", "Nejprve v aplikaci nastavte URL a API token!")
            return
        try:
            res = upload_single_file(cfg["server_url"], cfg["api_token"], "/WindowsUploads", args.upload)
            messagebox.showinfo("VaultGrid", f"Soubor nahrán do /WindowsUploads!\n{res.get('filename', '')}")
        except Exception as exc:
            messagebox.showerror("VaultGrid", f"Chyba: {exc}")
        return

    start_vdrive_server()
    threading.Thread(target=sync_worker, daemon=True).start()
    threading.Thread(target=lambda: asyncio.run(ws_bridge_loop()), daemon=True).start()
    VaultGridApp(start_minimized=args.tray).run()


if __name__ == "__main__":
    main()
