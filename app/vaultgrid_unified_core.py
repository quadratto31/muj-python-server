#!/usr/bin/env python3
"""
VaultGrid P2P WebRTC Host (Windows 10/11)
- Skutečné přímé P2P video (H.264 / VP8, 30–60 FPS) přes aiortc + PyAV + mss
- Nulový přenos videa přes Render server (pouze 2 KB JSON signalling)
- 2 oddělené DataChannely: 'move' (rychlá myš) a 'ctrl' (spolehlivé kliky, scroll, klávesy se ScanCode)
- Automaticky načítá konfiguraci z %LOCALAPPDATA%\\VaultGrid\\config.json

Závislosti:
    pip install aiortc av mss numpy websockets
"""
import os
import sys
import json
import time
import ctypes
import asyncio
import argparse
import fractions
import urllib.parse
from typing import Dict, Any, Optional

import av
import mss
import numpy as np
import websockets
from aiortc import (
    RTCPeerConnection,
    RTCSessionDescription,
    RTCConfiguration,
    RTCIceServer,
    VideoStreamTrack,
)
from aiortc.sdp import candidate_from_sdp

CONFIG_PATH = os.path.join(
    os.environ.get("LOCALAPPDATA", os.path.expanduser("~")),
    "VaultGrid",
    "config.json",
)

if os.name == "nt":
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def load_agent_cfg() -> Dict[str, Any]:
    default = {
        "server_url": "https://vault-grid.onrender.com",
        "api_token": "",
        "pc_name": os.environ.get("COMPUTERNAME", "Windows-PC"),
    }
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                default.update(json.load(f))
        except Exception:
            pass
    return default


# ==============================================================================
# NATIVNÍ WINDOWS VSTUP (MYŠ, KOLEČKO, KLÁVESY SE SCANCODE)
# ==============================================================================
def _screen_size() -> tuple[int, int]:
    if os.name != "nt":
        return 1920, 1080
    u32 = ctypes.windll.user32
    return int(u32.GetSystemMetrics(0)), int(u32.GetSystemMetrics(1))


def _move_mouse_norm(x: float, y: float) -> None:
    if os.name != "nt":
        return
    sw, sh = _screen_size()
    px = max(0, min(sw - 1, int(float(x) * sw)))
    py = max(0, min(sh - 1, int(float(y) * sh)))
    ctypes.windll.user32.SetCursorPos(px, py)


def _mouse_button(x: float, y: float, btn: int, down: bool) -> None:
    if os.name != "nt":
        return
    _move_mouse_norm(x, y)
    u32 = ctypes.windll.user32
    if btn == 2:  # Right
        flag = 0x0008 if down else 0x0010
    elif btn == 1:  # Middle
        flag = 0x0020 if down else 0x0040
    else:  # Left
        flag = 0x0002 if down else 0x0004
    u32.mouse_event(flag, 0, 0, 0, 0)


def _mouse_wheel(dy: int) -> None:
    if os.name != "nt":
        return
    # Web deltaY > 0 je scroll dolů -> Windows wheel delta je záporná
    delta = -120 if dy > 0 else 120
    ctypes.windll.user32.mouse_event(0x0800, 0, 0, delta, 0)


def _js_code_to_vk(code: str, key: str) -> Optional[int]:
    if len(code) == 4 and code.startswith("Key"):
        return ord(code[3].upper())
    if len(code) == 6 and code.startswith("Digit"):
        return ord(code[5])
    if code.startswith("F") and code[1:].isdigit():
        num = int(code[1:])
        if 1 <= num <= 12:
            return 0x70 + (num - 1)
    vk_map = {
        "Space": 0x20, "Enter": 0x0D, "NumpadEnter": 0x0D, "Backspace": 0x08,
        "Tab": 0x09, "Escape": 0x1B, "Delete": 0x2E, "Insert": 0x2D,
        "Home": 0x24, "End": 0x23, "PageUp": 0x21, "PageDown": 0x22,
        "ArrowLeft": 0x25, "ArrowUp": 0x26, "ArrowRight": 0x27, "ArrowDown": 0x28,
        "ShiftLeft": 0xA0, "ShiftRight": 0xA1,
        "ControlLeft": 0xA2, "ControlRight": 0xA3,
        "AltLeft": 0xA4, "AltRight": 0xA5,
        "MetaLeft": 0x5B, "MetaRight": 0x5C, "CapsLock": 0x14,
        "Minus": 0xBD, "Equal": 0xBB, "Comma": 0xBC, "Period": 0xBE,
        "Slash": 0xBF, "Semicolon": 0xBA, "Quote": 0xDE,
        "BracketLeft": 0xDB, "BracketRight": 0xDD, "Backslash": 0xDC, "Backquote": 0xC0,
    }
    if code in vk_map:
        return vk_map[code]
    if len(key) == 1 and key.isascii():
        return ord(key.upper())
    return None


def _send_vk(vk: int, down: bool) -> None:
    if os.name != "nt":
        return
    u32 = ctypes.windll.user32
    scan = u32.MapVirtualKeyW(vk, 0)
    flags = 0 if down else 0x0002
    u32.keybd_event(vk, scan, flags, 0)


def _send_combo(combo: str) -> None:
    c = combo.lower()
    if c == "win+d":
        _send_vk(0x5B, True); _send_vk(0x44, True)
        _send_vk(0x44, False); _send_vk(0x5B, False)
    elif c == "alt+tab":
        _send_vk(0x12, True); _send_vk(0x09, True)
        _send_vk(0x09, False); _send_vk(0x12, False)
    elif c == "ctrl+shift+esc":
        _send_vk(0x11, True); _send_vk(0x10, True); _send_vk(0x1B, True)
        _send_vk(0x1B, False); _send_vk(0x10, False); _send_vk(0x11, False)


def handle_input_packet(raw: str) -> None:
    try:
        msg = json.loads(raw)
    except Exception:
        return
    t = msg.get("t")
    if t == "mm":
        _move_mouse_norm(msg["x"], msg["y"])
    elif t == "md":
        _mouse_button(msg["x"], msg["y"], int(msg.get("b", 0)), True)
    elif t == "mu":
        _mouse_button(msg["x"], msg["y"], int(msg.get("b", 0)), False)
    elif t == "wh":
        _mouse_wheel(int(msg.get("dy", 0)))
    elif t == "kd":
        vk = _js_code_to_vk(str(msg.get("code") or ""), str(msg.get("key") or ""))
        if vk is not None:
            _send_vk(vk, True)
    elif t == "ku":
        vk = _js_code_to_vk(str(msg.get("code") or ""), str(msg.get("key") or ""))
        if vk is not None:
            _send_vk(vk, False)
    elif t == "combo":
        _send_combo(str(msg.get("combo") or ""))


# ==============================================================================
# RYCHLÝ WEBRTC VIDEO TRACK (MSS -> BGRA -> PYAV SWSCALE YUV420P)
# ==============================================================================
class ScreenVideoTrack(VideoStreamTrack):
    kind = "video"

    def __init__(self, fps: int = 30, max_width: int = 1280, monitor_index: int = 1):
        super().__init__()
        self.fps = max(10, min(60, fps))
        self.max_width = max_width
        self.monitor_index = monitor_index
        self._sct: Optional[mss.mss] = None
        self._mon: Optional[Dict[str, int]] = None
        self._target_size: Optional[tuple[int, int]] = None
        self._frame_interval = 1.0 / self.fps
        self._start_time: Optional[float] = None
        self._frame_idx = 0

    def _ensure_sct(self) -> None:
        if self._sct is None:
            self._sct = mss.mss()
            idx = self.monitor_index if len(self._sct.monitors) > self.monitor_index else 0
            self._mon = self._sct.monitors[idx]
            w, h = self._mon["width"], self._mon["height"]
            if w > self.max_width:
                scale = self.max_width / float(w)
                tw = (int(w * scale) // 2) * 2
                th = (int(h * scale) // 2) * 2
            else:
                tw = (w // 2) * 2
                th = (h // 2) * 2
            self._target_size = (tw, th)

    async def recv(self) -> av.VideoFrame:
        now = time.perf_counter()
        if self._start_time is None:
            self._start_time = now
            self._frame_idx = 0
        else:
            self._frame_idx += 1
            target = self._start_time + (self._frame_idx * self._frame_interval)
            delay = target - now
            if delay > 0:
                await asyncio.sleep(delay)

        self._ensure_sct()
        shot = self._sct.grab(self._mon)
        arr = np.frombuffer(shot.bgra, dtype=np.uint8).reshape((shot.height, shot.width, 4))
        frame = av.VideoFrame.from_ndarray(arr, format="bgra")
        tw, th = self._target_size
        frame = frame.reformat(width=tw, height=th, format="yuv420p")

        frame.pts = int(self._frame_idx * (90000 / self.fps))
        frame.time_base = fractions.Fraction(1, 90000)
        return frame

    def stop(self) -> None:
        super().stop()
        if self._sct is not None:
            try:
                self._sct.close()
            except Exception:
                pass
            self._sct = None


# ==============================================================================
# SIGNALLING SMYČKA & SPRÁVA PEER CONNECTIONS
# ==============================================================================
def _build_ice_config() -> RTCConfiguration:
    servers = [
        RTCIceServer(urls=["stun:stun.l.google.com:19302", "stun:stun1.l.google.com:19302", "stun:stun.cloudflare.com:3478"])
    ]
    turn_url = os.getenv("TURN_URL", "").strip()
    if turn_url:
        servers.append(
            RTCIceServer(
                urls=[u.strip() for u in turn_url.split(",") if u.strip()],
                username=os.getenv("TURN_USER", "").strip() or None,
                credential=os.getenv("TURN_PASS", "").strip() or None,
            )
        )
    return RTCConfiguration(iceServers=servers)


async def run_host(server_url: str, api_token: str, pc_name: str, fps: int, max_width: int, monitor: int) -> None:
    ws_base = server_url.rstrip("/").replace("https://", "wss://").replace("http://", "ws://")
    sig_url = f"{ws_base}/ws/webrtc?role=host&token={urllib.parse.quote(api_token)}&pc={urllib.parse.quote(pc_name)}"
    peers: Dict[str, tuple[RTCPeerConnection, ScreenVideoTrack]] = {}

    async def close_peer(vid: str) -> None:
        entry = peers.pop(vid, None)
        if entry:
            pc, track = entry
            track.stop()
            try:
                await pc.close()
            except Exception:
                pass
            print(f"[RTC] Viewer {vid} odpojen.")

    while True:
        try:
            print(f"[RTC] Připojuji signalling na {server_url} jako '{pc_name}' ({fps} FPS, max {max_width}px)...")
            async with websockets.connect(sig_url, max_size=8 * 1024 * 1024) as ws:
                print(f"[RTC] ONLINE! Otevři v prohlížeči: {server_url.rstrip('/')}/rtc-pc")
                async for raw in ws:
                    msg = json.loads(raw)
                    mtype = msg.get("type")
                    vid = msg.get("viewer_id")
                    if not vid:
                        continue

                    if mtype == "offer":
                        await close_peer(vid)
                        pc = RTCPeerConnection(configuration=_build_ice_config())
                        track = ScreenVideoTrack(fps=fps, max_width=max_width, monitor_index=monitor)
                        peers[vid] = (pc, track)

                        @pc.on("datachannel")
                        def on_dc(channel):
                            print(f"[RTC] DataChannel otevřen: '{channel.label}' (viewer {vid})")
                            @channel.on("message")
                            def on_msg(data):
                                if isinstance(data, str):
                                    handle_input_packet(data)

                        @pc.on("connectionstatechange")
                        async def on_state():
                            print(f"[RTC] Stav spojení ({vid}): {pc.connectionState}")
                            if pc.connectionState in ("failed", "closed"):
                                await close_peer(vid)

                        pc.addTrack(track)
                        offer = RTCSessionDescription(sdp=msg["sdp"], type=msg.get("sdpType", "offer"))
                        await pc.setRemoteDescription(offer)
                        answer = await pc.createAnswer()
                        await pc.setLocalDescription(answer)

                        await ws.send(json.dumps({
                            "viewer_id": vid,
                            "type": "answer",
                            "sdp": pc.localDescription.sdp,
                            "sdpType": pc.localDescription.type,
                        }))
                        print(f"[RTC] Odeslán SDP Answer pro viewer {vid}.")

                    elif mtype == "ice":
                        entry = peers.get(vid)
                        cand = msg.get("candidate")
                        if entry and isinstance(cand, dict) and cand.get("candidate"):
                            try:
                                c = candidate_from_sdp(cand["candidate"])
                                c.sdpMid = cand.get("sdpMid")
                                c.sdpMLineIndex = cand.get("sdpMLineIndex")
                                await entry[0].addIceCandidate(c)
                            except Exception:
                                pass

                    elif mtype == "viewer_left":
                        await close_peer(vid)

        except Exception as exc:
            print(f"[RTC] Signalling odpojen ({exc}). Znovu za 4s...")
            for vid in list(peers.keys()):
                await close_peer(vid)
            await asyncio.sleep(4)


def main() -> None:
    cfg = load_agent_cfg()
    p = argparse.ArgumentParser(description="VaultGrid P2P WebRTC Host")
    p.add_argument("--server", default=cfg["server_url"])
    p.add_argument("--token", default=cfg["api_token"])
    p.add_argument("--pc", default=cfg["pc_name"])
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--monitor", type=int, default=1)
    args = p.parse_args()

    if not args.token:
        print("Chyba: Chybí API token. Spáruj PC přes VaultGrid-Agent.exe nebo předej --token <tvuj_token>.")
        sys.exit(1)

    asyncio.run(run_host(args.server, args.token, args.pc, args.fps, args.width, args.monitor))


if __name__ == "__main__":
    main()
