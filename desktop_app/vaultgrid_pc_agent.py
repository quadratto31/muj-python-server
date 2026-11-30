#!/usr/bin/env python3
"""
VaultGrid PC Agent 2.0 for Windows 11
- Samo-instalátor + Auto-Start + Pravé tlačítko v Průzkumníku
- WebSocket tunel (/ws/pc-bridge): 4K streaming z PC, Živá obrazovka, PowerShell, Správce úloh, Zamknout/Uspat
- Auto WebDAV Z:\ + Obousměrná synchronizace (PC <-> Cloud) + Tray ikona
"""
import io
import os
import sys
import json
import time
import uuid
import queue
import ctypes
import shutil
import base64
import asyncio
import hashlib
import argparse
import threading
import subprocess
import webbrowser
import urllib.parse
import urllib.request
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

if os.name == "nt":
    import winreg

APP_DIR = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "VaultGrid")
os.makedirs(APP_DIR, exist_ok=True)
CONFIG_PATH = os.path.join(APP_DIR, "config.json")
LOG_QUEUE: "queue.Queue[str]" = queue.Queue()
STOP_EVENT = threading.Event()
NO_WIN = 0x08000000 if os.name == "nt" else 0


def log_msg(text: str) -> None:
    LOG_QUEUE.put(f"[{time.strftime('%H:%M:%S')}] {text}")


def load_cfg() -> dict:
    default = {
        "server_url": "https://vault-grid.onrender.com",
        "api_token": "",
        "username": "admin",
        "pc_name": os.environ.get("COMPUTERNAME", "Windows-PC"),
        "sync_dir": os.path.join(os.path.expanduser("~"), "VaultGridSync"),
        "share_all_drives": True,
        "auto_mount_z": False,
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


def get_windows_drives() -> list[str]:
    if os.name != "nt":
        return ["/"]
    drives = []
    bitmask = ctypes.windll.kernel32.GetLogicalDrives()
    for i in range(26):
        if bitmask & (1 << i):
            drives.append(f"{chr(65 + i)}:\\")
    return drives


def get_system_stats() -> dict:
    cpu, ram = "-", "-"
    try:
        import psutil
        cpu = round(psutil.cpu_percent(interval=None), 1)
        ram = round(psutil.virtual_memory().percent, 1)
    except Exception:
        pass
    return {"cpu": cpu, "ram": ram, "drives": get_windows_drives()}


def mount_webdav_z(server_url: str, username: str) -> str:
    if os.name != "nt":
        return "WebDAV Z:\\ je dostupné jen na Windows."
    url = server_url.rstrip("/") + "/webdav/"
    try:
        subprocess.run("net use Z: /delete /y", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NO_WIN)
        res = subprocess.run(f'net use Z: "{url}" /user:{username} /persistent:yes', shell=True, capture_output=True, text=True, creationflags=NO_WIN)
        if res.returncode == 0:
            log_msg(f"WebDAV Z:\\ připojen ({url})")
            return "Disk Z:\\ byl úspěšně připojen!"
        msg = (res.stderr or res.stdout or "Chyba připojení").strip()
        log_msg(f"WebDAV: {msg}")
        return msg
    except Exception as exc:
        return f"Chyba: {exc}"


def upload_single_file(server_url: str, token: str, cloud_folder: str, local_path: str) -> dict:
    boundary = "----VGAgent" + uuid.uuid4().hex
    fn = os.path.basename(local_path)
    with open(local_path, "rb") as f:
        data = f.read()
    body = b"".join([
        f'--{boundary}\r\nContent-Disposition: form-data; name="folder"\r\n\r\n{cloud_folder}\r\n'.encode("utf-8"),
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{fn}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode("utf-8") + data + b"\r\n",
        f"--{boundary}--\r\n".encode("utf-8"),
    ])
    req = urllib.request.Request(server_url.rstrip("/") + "/api/v1/upload", data=body, headers={"Authorization": f"Bearer {token}", "Content-Type": f"multipart/form-data; boundary={boundary}"}, method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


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
        return "Úspěšně nainstalováno! Auto-Start i pravé tlačítko v Průzkumníku jsou aktivní."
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
    while not STOP_EVENT.is_set():
        cfg = load_cfg()
        srv, tok, wdir = cfg.get("server_url", "").rstrip("/"), cfg.get("api_token", "").strip(), cfg.get("sync_dir", "")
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
            except Exception as exc:
                log_msg(f"Sync: {exc}")
        STOP_EVENT.wait(8)


def _is_path_allowed(path: str, cfg: dict) -> bool:
    if cfg.get("share_all_drives", True):
        return True
    base = os.path.abspath(cfg.get("sync_dir", os.path.expanduser("~")))
    return os.path.abspath(path).lower().startswith(base.lower())


def handle_rpc(msg: dict, cfg: dict) -> dict:
    req_id = msg.get("req_id", "")
    cmd = msg.get("cmd", "")
    try:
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
            offset = int(msg.get("offset") or 0)
            length = min(4 * 1024 * 1024, int(msg.get("length") or 1048576))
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
            log_msg(f"[Mobil -> PC] Uloženo: {os.path.join(dpath, name)}")
            return {"req_id": req_id, "ok": True}

        if cmd == "screenshot":
            from PIL import ImageGrab
            img = ImageGrab.grab()
            if img.width > 1440:
                ratio = 1440.0 / img.width
                img = img.resize((1440, int(img.height * ratio)))
            buf = io.BytesIO()
            img.convert("RGB").save(buf, format="JPEG", quality=68)
            return {"req_id": req_id, "ok": True, "b64": base64.b64encode(buf.getvalue()).decode("ascii")}

        if cmd == "exec":
            ps_cmd = msg.get("command", "")
            res = subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True, text=True, timeout=18, creationflags=NO_WIN)
            out = (res.stdout or "") + (res.stderr or "")
            log_msg(f"[PowerShell] {ps_cmd}")
            return {"req_id": req_id, "ok": True, "output": out.strip() or "(bez výstupu)"}

        if cmd == "procs":
            import psutil
            procs = []
            for p in psutil.process_iter(["pid", "name", "memory_info"]):
                try:
                    mi = p.info.get("memory_info")
                    mem_mb = round((mi.rss / (1024 * 1024)), 1) if mi else 0
                    procs.append({"pid": p.info["pid"], "name": p.info["name"] or "", "mem_mb": mem_mb})
                except Exception:
                    pass
            procs.sort(key=lambda x: x["mem_mb"], reverse=True)
            return {"req_id": req_id, "ok": True, "procs": procs[:25]}

        if cmd == "kill":
            import psutil
            pid = int(msg.get("pid") or 0)
            psutil.Process(pid).terminate()
            log_msg(f"Ukončen proces PID {pid}")
            return {"req_id": req_id, "ok": True, "message": f"Proces {pid} ukončen."}

        if cmd == "lock_pc":
            if os.name == "nt":
                ctypes.windll.user32.LockWorkStation()
            return {"req_id": req_id, "ok": True, "message": "Počítač byl uzamčen."}

        if cmd == "sleep_pc":
            if os.name == "nt":
                subprocess.Popen("rundll32.exe powrprof.dll,SetSuspendState 0,1,0", shell=True, creationflags=NO_WIN)
            return {"req_id": req_id, "ok": True, "message": "Počítač přechází do režimu spánku."}

        if cmd == "mount_webdav":
            return {"req_id": req_id, "ok": True, "message": mount_webdav_z(cfg.get("server_url", ""), cfg.get("username", "admin"))}

        return {"req_id": req_id, "ok": False, "error": "Neznámý příkaz"}
    except Exception as exc:
        return {"req_id": req_id, "ok": False, "error": str(exc)}


async def ws_bridge_loop() -> None:
    import websockets
    while not STOP_EVENT.is_set():
        cfg = load_cfg()
        srv, tok = cfg.get("server_url", "").rstrip("/"), cfg.get("api_token", "").strip()
        if not (srv and tok):
            await asyncio.sleep(3)
            continue
        ws_base = srv.replace("https://", "wss://").replace("http://", "ws://")
        pc_name = urllib.parse.quote(cfg.get("pc_name", "Windows-PC"))
        url = f"{ws_base}/ws/pc-bridge?token={tok}&pc={pc_name}"
        try:
            async with websockets.connect(url, max_size=64 * 1024 * 1024) as ws:
                log_msg("Bridge 2.0 připojen k VaultGrid (/my-pc je ONLINE).")
                async def hb():
                    while not STOP_EVENT.is_set():
                        await ws.send(json.dumps({"type": "heartbeat", "stats": get_system_stats()}))
                        await asyncio.sleep(6)
                hb_task = asyncio.create_task(hb())
                try:
                    async for raw in ws:
                        msg = json.loads(raw)
                        resp = await asyncio.to_thread(handle_rpc, msg, load_cfg())
                        await ws.send(json.dumps(resp))
                finally:
                    hb_task.cancel()
        except Exception as exc:
            log_msg(f"Tunel odpojen ({exc}), zkouším znovu za 5s...")
            await asyncio.sleep(5)


class VaultGridApp:
    def __init__(self, start_minimized: bool = False) -> None:
        self.cfg = load_cfg()
        self.root = tk.Tk()
        self.root.title("VaultGrid PC Agent 2.0 — Windows 11")
        self.root.geometry("690x560")
        self.root.configure(bg="#070b12")
        ttk.Style().theme_use("clam")

        frm = tk.Frame(self.root, bg="#070b12", padx=18, pady=14)
        frm.pack(fill="both", expand=True)

        tk.Label(frm, text="⚡ VaultGrid PC Agent 2.0 (Windows 11)", fg="#38bdf8", bg="#070b12", font=("Segoe UI", 15, "bold")).pack(anchor="w")
        tk.Label(frm, text="4K Streaming z PC • Živá obrazovka • Vzdálený PowerShell • Auto WebDAV Z:\\ • Sync", fg="#94a3b8", bg="#070b12", font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 10))

        self.vars = {}
        for label, key, secret in [
            ("URL VaultGrid serveru:", "server_url", False),
            ("Osobní API Token (REST API & Tokeny):", "api_token", True),
            ("Uživatelské jméno (pro WebDAV):", "username", False),
            ("Název tohoto PC:", "pc_name", False),
            ("Lokální složka pro synchronizaci:", "sync_dir", False),
        ]:
            row = tk.Frame(frm, bg="#070b12")
            row.pack(fill="x", pady=3)
            tk.Label(row, text=label, fg="#cbd5e1", bg="#070b12", width=32, anchor="w").pack(side="left")
            v = tk.StringVar(value=self.cfg.get(key, ""))
            self.vars[key] = v
            tk.Entry(row, textvariable=v, bg="#111928", fg="#f8fafc", insertbackground="#fff", show="*" if secret else "", relief="flat").pack(side="left", fill="x", expand=True, ipady=4, padx=4)
            if key == "sync_dir":
                tk.Button(row, text="Vybrat", command=self.pick_dir, bg="#1e293b", fg="#fff", relief="flat").pack(side="left")

        self.var_drives = tk.BooleanVar(value=self.cfg.get("share_all_drives", True))
        tk.Checkbutton(frm, text="Povolit vzdálený přístup ke všem diskům (C:\\, D:\\...) z /my-pc", variable=self.var_drives, bg="#070b12", fg="#e2e8f0", selectcolor="#111928", activebackground="#070b12").pack(anchor="w", pady=6)

        btns = tk.Frame(frm, bg="#070b12")
        btns.pack(fill="x", pady=8)
        tk.Button(btns, text="💾 Uložit & Připojit", command=self.save_and_connect, bg="#38bdf8", fg="#050a14", font=("Segoe UI", 9, "bold"), relief="flat", padx=10, pady=6).pack(side="left", padx=(0, 6))
        tk.Button(btns, text="💿 Připojit disk Z:\\", command=self.do_mount_z, bg="#1e293b", fg="#f8fafc", relief="flat", padx=10, pady=6).pack(side="left", padx=(0, 6))
        tk.Button(btns, text="⚙️ Nainstalovat do Windows", command=self.do_install, bg="#10b981", fg="#050a14", font=("Segoe UI", 9, "bold"), relief="flat", padx=10, pady=6).pack(side="left", padx=(0, 6))
        tk.Button(btns, text="🌐 Otevřít /my-pc", command=lambda: webbrowser.open(self.vars["server_url"].get().rstrip("/") + "/my-pc"), bg="#1e293b", fg="#f8fafc", relief="flat", padx=10, pady=6).pack(side="left")

        tk.Label(frm, text="Živý log agenta:", fg="#94a3b8", bg="#070b12", font=("Segoe UI", 9)).pack(anchor="w", pady=(6, 2))
        self.log_box = tk.Text(frm, height=11, bg="#02050c", fg="#38bdf8", font=("Consolas", 9), relief="flat")
        self.log_box.pack(fill="both", expand=True)

        self.root.protocol("WM_DELETE_WINDOW", self.root.withdraw)
        self.poll_logs()
        self.start_tray()
        if start_minimized:
            self.root.withdraw()

    def pick_dir(self):
        d = filedialog.askdirectory()
        if d:
            self.vars["sync_dir"].set(d)

    def save_and_connect(self):
        for k, v in self.vars.items():
            self.cfg[k] = v.get().strip()
        self.cfg["share_all_drives"] = self.var_drives.get()
        save_cfg(self.cfg)
        log_msg("Nastavení uloženo.")

    def do_mount_z(self):
        self.save_and_connect()
        messagebox.showinfo("WebDAV Z:\\", mount_webdav_z(self.cfg["server_url"], self.cfg["username"]))

    def do_install(self):
        self.save_and_connect()
        messagebox.showinfo("Instalace do Windows", install_into_windows(self.cfg))

    def start_tray(self):
        def run_tray():
            try:
                import pystray
                from PIL import Image, ImageDraw
                img = Image.new("RGB", (64, 64), (12, 18, 30))
                draw = ImageDraw.Draw(img)
                draw.rounded_rectangle([8, 8, 56, 56], radius=12, fill=(56, 189, 248))
                draw.text((20, 22), "VG", fill=(7, 11, 18))
                icon = pystray.Icon("VaultGrid", img, "VaultGrid PC Agent 2.0", menu=pystray.Menu(
                    pystray.MenuItem("Otevřít VaultGrid Agent", lambda i, it: self.root.after(0, self.root.deiconify)),
                    pystray.MenuItem("Otevřít složku Sync", lambda i, it: os.startfile(self.cfg["sync_dir"]) if os.name == "nt" else None),
                    pystray.MenuItem("Připojit disk Z:\\", lambda i, it: mount_webdav_z(self.cfg["server_url"], self.cfg["username"])),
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
    parser = argparse.ArgumentParser()
    parser.add_argument("--tray", action="store_true")
    parser.add_argument("--upload", default="")
    args = parser.parse_args()
    cfg = load_cfg()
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

    threading.Thread(target=sync_worker, daemon=True).start()
    threading.Thread(target=lambda: asyncio.run(ws_bridge_loop()), daemon=True).start()
    VaultGridApp(start_minimized=args.tray).run()


if __name__ == "__main__":
    main()
