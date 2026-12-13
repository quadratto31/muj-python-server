#!/usr/bin/env python3
"""
VaultGrid OS Hardware & Container Daemon (vaultgrid-osd)
Běží jako root Systemd služba na skutečném PC / Linuxovém jádře.
Poskytuje REST API na unix socketu a localhost:5000 pro ovládání železa.
"""
import os
import sys
import json
import shutil
import asyncio
import subprocess
from typing import Dict, Any, List
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn

app = FastAPI(title="VaultGrid OS Daemon", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

DOCKER_SOCK = "/var/run/docker.sock"
APPS_DIR = "/var/lib/vaultgrid/apps"
WINE_PREFIX = "/var/lib/vaultgrid/wineprefix"
os.makedirs(APPS_DIR, exist_ok=True)
os.makedirs(WINE_PREFIX, exist_ok=True)

# 1. REÁLNÉ SPOUŠTĚNÍ WINDOWS .EXE SOUBORŮ PŘES WINE
@app.post("/api/os/wine/execute")
async def wine_execute(exe_file: UploadFile = File(...)):
    """Nahraje skutečný .exe soubor a spustí ho přes Wine/Proton."""
    clean_name = os.path.basename(exe_file.filename or "app.exe")
    target_path = os.path.join(APPS_DIR, clean_name)
    with open(target_path, "wb") as fp:
        fp.write(await exe_file.read())
    
    # Spustí .exe proces přes wine na displeji :0
    cmd = f'DISPLAY=:0 WINEPREFIX="{WINE_PREFIX}" wine64 "{target_path}"'
    try:
        proc = subprocess.Popen(cmd, shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return {"ok": True, "message": f"Aplikace {clean_name} spuštěna přes Wine (PID: {proc.pid})"}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Chyba spuštění Wine: {exc}")

# 2. REÁLNÉ OVLÁDÁNÍ DOCKERU (SMART HOME, ADGUARD, MEDIA)
@app.get("/api/os/docker/containers")
def docker_list_containers():
    """Vypíše reálně běžící Docker kontejnery ze systémového socketu."""
    if not os.path.exists(DOCKER_SOCK):
        return {"ok": False, "error": "Docker socket není dostupný."}
    try:
        res = subprocess.run(["docker", "ps", "-a", "--format", "{{json .}}"], capture_output=True, text=True)
        containers = [json.loads(line) for line in res.stdout.strip().split("\n") if line]
        return {"ok": True, "containers": containers}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}

@app.post("/api/os/docker/deploy")
def docker_deploy_app(app_id: str = Form(...)):
    """Spustí reálný Docker kontejner na jedno kliknutí."""
    DOCKER_PRESETS = {
        "homeassistant": "docker run -d --name homeassistant --privileged --restart=unless-stopped -e TZ=Europe/Prague -v /var/lib/vaultgrid/homeassistant:/config --network=host ghcr.io/home-assistant/home-assistant:stable",
        "pihole": "docker run -d --name pihole -p 53:53/tcp -p 53:53/udp -p 8088:80 -e TZ=Europe/Prague -e WEBPASSWORD=admin --restart=unless-stopped pihole/pihole:latest",
        "qbittorrent": "docker run -d --name qbittorrent -p 8080:8080 -p 6881:6881 -p 6881:6881/udp -v /var/lib/vaultgrid/downloads:/downloads --restart=unless-stopped lscr.io/linuxserver/qbittorrent:latest"
    }
    cmd = DOCKER_PRESETS.get(app_id)
    if not cmd:
        raise HTTPException(status_code=400, detail="Neznámá šablona kontejneru")
    try:
        subprocess.run(cmd, shell=True, check=True)
        return {"ok": True, "message": f"Kontejner {app_id} byl úspěšně nasazen a běží."}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Chyba Dockeru: {exc}")

# 3. REÁLNÁ WI-FI A SÍŤ PŘES NETWORKMANAGER
@app.get("/api/os/network/wifi-scan")
def wifi_scan():
    """Skenuje skutečné fyzické Wi-Fi sítě přes nmcli."""
    try:
        res = subprocess.run(["nmcli", "-t", "-f", "SSID,SIGNAL,SECURITY,BARS", "device", "wifi", "list"], capture_output=True, text=True)
        networks = []
        for line in res.stdout.strip().split("\n"):
            if line:
                parts = line.split(":")
                if len(parts) >= 3 and parts[0]:
                    networks.append({"ssid": parts[0], "signal": parts[1], "security": parts[2]})
        return {"ok": True, "networks": networks}
    except Exception as exc:
        return {"ok": False, "error": str(exc), "networks": []}

@app.post("/api/os/network/wifi-connect")
def wifi_connect(ssid: str = Form(...), password: str = Form(...)):
    """Připojí PC k vybrané Wi-Fi síti."""
    try:
        res = subprocess.run(["nmcli", "device", "wifi", "connect", ssid, "password", password], capture_output=True, text=True)
        if res.returncode == 0:
            return {"ok": True, "message": f"Úspěšně připojeno k {ssid}"}
        return {"ok": False, "error": res.stderr}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}

# 4. SPRÁVA REÁLNÝCH DISKŮ (NVMe / SATA / USB)
@app.get("/api/os/storage/disks")
def get_physical_disks():
    """Získá reálný seznam pevných disků a oddílů přes lsblk."""
    try:
        res = subprocess.run(["lsblk", "-J", "-b", "-o", "NAME,SIZE,TYPE,MOUNTPOINT,FSTYPE,MODEL"], capture_output=True, text=True)
        return {"ok": True, "disks": json.loads(res.stdout).get("blockdevices", [])}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}

# 5. POWER MANAGEMENT (REÁLNÉ VYPNUTÍ / RESTART / JAS)
@app.post("/api/os/power/action")
def power_action(action: str = Form(...)):
    """Fyzicky vypne nebo restartuje počítač."""
    if action == "shutdown":
        subprocess.Popen(["systemctl", "poweroff"])
        return {"ok": True, "message": "Počítač se vypíná..."}
    elif action == "reboot":
        subprocess.Popen(["systemctl", "reboot"])
        return {"ok": True, "message": "Počítač se restartuje..."}
    raise HTTPException(status_code=400, detail="Neplatná akce")

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=5000)
