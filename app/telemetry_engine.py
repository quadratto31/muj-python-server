import os
import json
import time
import shutil
import asyncio
import threading
from typing import Dict, Any, Tuple
from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

_BOOT_TS = time.time()
_PREV_CPU: Tuple[int, int] = (0, 0)
_PREV_NET: Tuple[int, int, float] = (0, 0, 0.0)
_LATEST_SNAPSHOT: Dict[str, Any] = {
    "cpu_pct": 0.0,
    "ram_pct": 0.0,
    "ram_used_mb": 0,
    "ram_total_mb": 0,
    "disk_pct": 0.0,
    "disk_free_gb": 0.0,
    "disk_total_gb": 0.0,
    "net_rx_kb": 0.0,
    "net_tx_kb": 0.0,
    "active_peers": 0,
    "rtc_hosts": 0,
    "ws_agents": 0,
    "uptime_sec": 0,
}


def _read_linux_cpu() -> float:
    global _PREV_CPU
    try:
        with open("/proc/stat", "r", encoding="utf-8") as f:
            line = f.readline()
        parts = [int(x) for x in line.split()[1:8]]
        idle = parts[3] + (parts[4] if len(parts) > 4 else 0)
        total = sum(parts)
        prev_idle, prev_total = _PREV_CPU
        _PREV_CPU = (idle, total)
        if prev_total == 0 or total <= prev_total:
            return 0.0
        d_total = total - prev_total
        d_idle = idle - prev_idle
        return round(max(0.0, min(100.0, ((d_total - d_idle) / d_total) * 100.0)), 1)
    except Exception:
        try:
            import psutil
            return round(float(psutil.cpu_percent(interval=None)), 1)
        except Exception:
            return 0.0


def _read_linux_ram() -> Tuple[float, int, int]:
    try:
        mem: Dict[str, int] = {}
        with open("/proc/meminfo", "r", encoding="utf-8") as f:
            for line in f:
                if ":" in line:
                    k, v = line.split(":", 1)
                    mem[k.strip()] = int(v.strip().split()[0])
        total_kb = mem.get("MemTotal", 0)
        avail_kb = mem.get("MemAvailable", mem.get("MemFree", 0))
        if total_kb > 0:
            used_kb = max(0, total_kb - avail_kb)
            pct = round((used_kb / total_kb) * 100.0, 1)
            return pct, used_kb // 1024, total_kb // 1024
    except Exception:
        pass
    try:
        import psutil
        vm = psutil.virtual_memory()
        return round(float(vm.percent), 1), int(vm.used / (1024 * 1024)), int(vm.total / (1024 * 1024))
    except Exception:
        return 0.0, 0, 512


def _read_linux_net() -> Tuple[float, float]:
    global _PREV_NET
    try:
        rx_total = tx_total = 0
        with open("/proc/net/dev", "r", encoding="utf-8") as f:
            lines = f.readlines()[2:]
        for ln in lines:
            if ":" not in ln:
                continue
            iface, data = ln.split(":", 1)
            if iface.strip() == "lo":
                continue
            cols = data.split()
            if len(cols) >= 9:
                rx_total += int(cols[0])
                tx_total += int(cols[8])
        now = time.time()
        prx, ptx, pts = _PREV_NET
        _PREV_NET = (rx_total, tx_total, now)
        if pts == 0.0 or now <= pts:
            return 0.0, 0.0
        dt = now - pts
        return round(max(0.0, (rx_total - prx) / 1024.0 / dt), 1), round(max(0.0, (tx_total - ptx) / 1024.0 / dt), 1)
    except Exception:
        return 0.0, 0.0


def _read_disk_usage() -> Tuple[float, float, float]:
    target = "/data" if os.path.isdir("/data") else "/"
    try:
        du = shutil.disk_usage(target)
        pct = round((du.used / du.total) * 100.0, 1) if du.total > 0 else 0.0
        return pct, round(du.free / (1024 ** 3), 2), round(du.total / (1024 ** 3), 2)
    except Exception:
        return 0.0, 0.0, 0.0


def _count_live_peers() -> Tuple[int, int]:
    rtc_cnt = ws_cnt = 0
    try:
        from app.webrtc_engine import RTC_HOSTS
        rtc_cnt = len(RTC_HOSTS)
    except Exception:
        pass
    try:
        from app.pc_bridge import PC_AGENTS
        ws_cnt = len(PC_AGENTS)
    except Exception:
        pass
    return rtc_cnt, ws_cnt


def collect_sample(db) -> Dict[str, Any]:
    cpu = _read_linux_cpu()
    ram_pct, ram_used, ram_total = _read_linux_ram()
    disk_pct, disk_free, disk_total = _read_disk_usage()
    rx_kb, tx_kb = _read_linux_net()
    rtc_cnt, ws_cnt = _count_live_peers()
    peers = rtc_cnt + ws_cnt

    snap = {
        "cpu_pct": cpu,
        "ram_pct": ram_pct,
        "ram_used_mb": ram_used,
        "ram_total_mb": ram_total,
        "disk_pct": disk_pct,
        "disk_free_gb": disk_free,
        "disk_total_gb": disk_total,
        "net_rx_kb": rx_kb,
        "net_tx_kb": tx_kb,
        "active_peers": peers,
        "rtc_hosts": rtc_cnt,
        "ws_agents": ws_cnt,
        "uptime_sec": int(time.time() - _BOOT_TS),
    }
    _LATEST_SNAPSHOT.update(snap)
    if db is not None:
        try:
            db.push_telemetry(cpu, ram_pct, disk_pct, rx_kb, tx_kb, peers)
        except Exception:
            pass
    return snap


def register_telemetry_engine(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    require_user = ctx["require_user"]
    db = ctx.get("DB")

    def _bg_sampler() -> None:
        # Úvodní kalibrace /proc/stat
        _read_linux_cpu()
        _read_linux_net()
        time.sleep(1.0)
        while True:
            try:
                collect_sample(ctx.get("DB") or db)
            except Exception:
                pass
            time.sleep(4.0)

    threading.Thread(target=_bg_sampler, daemon=True).start()

    @router.get("/api/telemetry/live")
    def telemetry_live(request: Request):
        require_user(request)
        active_db = ctx.get("DB") or db
        history = active_db.get_telemetry(limit=48) if active_db else []
        db_info = active_db.stats() if active_db else {}
        return {
            "ok": True,
            "current": dict(_LATEST_SNAPSHOT),
            "history": history,
            "db": db_info,
        }

    @router.get("/api/telemetry/stream")
    async def telemetry_sse(request: Request):
        require_user(request)

        async def event_gen():
            while True:
                if await request.is_disconnected():
                    break
                active_db = ctx.get("DB") or db
                payload = {
                    "current": dict(_LATEST_SNAPSHOT),
                    "history": active_db.get_telemetry(limit=36) if active_db else [],
                    "db": active_db.stats() if active_db else {},
                }
                yield f"data: {json.dumps(payload)}\n\n"
                await asyncio.sleep(3.0)

        return StreamingResponse(
            event_gen(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    app.include_router(router)
