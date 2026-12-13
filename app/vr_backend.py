import re
import json
import uuid
import html
import time
import urllib.request
import urllib.parse
from typing import Dict, Any, List
from fastapi import APIRouter, Request, Response, HTTPException
from fastapi.responses import JSONResponse, HTMLResponse

VR_PAIR_CODES: Dict[str, Dict[str, Any]] = {}

DEFAULT_HORIZON_STATE: Dict[str, Any] = {
    "oobe_done": False,
    "ipd": 0.064,
    "fov": 78,
    "curve": 5.5,
    "env": "alpine",
    "hand_tracking": False,
    "hand_cam": "environment",
    "dwell": True,
    "pixel_ratio": 1.5,
    "stereo": False,
    "sound": True,
    "dimmer": 0.2,
    "windows": [
        {"id": "w_home", "app": "home", "title": "Horizon Domů", "yaw": 0.0, "pitch": 0.04, "dist": 3.4, "scale": 1.0, "minimized": False},
        {"id": "w_browser", "app": "browser", "title": "Prohlížeč & YouTube", "yaw": 0.72, "pitch": 0.04, "dist": 3.4, "scale": 0.95, "minimized": False},
        {"id": "w_ai", "app": "ai", "title": "VaultAI Vision", "yaw": -0.72, "pitch": 0.04, "dist": 3.4, "scale": 0.95, "minimized": False},
    ],
}


def _rewrite_html_for_frame(raw_html: str, base_url: str) -> str:
    cleaned = re.sub(r"<meta[^>]+http-equiv=[\"']Content-Security-Policy[\"'][^>]*>", "", raw_html, flags=re.I)
    base_tag = f'<base href="{html.escape(base_url)}">'
    dark_scrollbar = (
        "<style>"
        "::-webkit-scrollbar{width:8px;height:8px;}"
        "::-webkit-scrollbar-track{background:#0b1120;}"
        "::-webkit-scrollbar-thumb{background:#38bdf8;border-radius:4px;}"
        "</style>"
    )
    if re.search(r"<head[^>]*>", cleaned, re.I):
        cleaned = re.sub(r"(<head[^>]*>)", r"\1\n" + base_tag + dark_scrollbar, cleaned, count=1, flags=re.I)
    else:
        cleaned = base_tag + dark_scrollbar + cleaned

    intercept_js = f"""
    <script>
      document.addEventListener('click', function(e) {{
        var a = e.target.closest('a');
        if (!a) return;
        var href = a.getAttribute('href');
        if (!href || href.startsWith('#') || href.startsWith('javascript:')) return;
        e.preventDefault();
        try {{
          var abs = new URL(href, {json.dumps(base_url)}).href;
          window.parent.postMessage({{ type: 'vg_vr_nav', url: abs }}, '*');
        }} catch(err) {{}}
      }}, true);
    </script>
    """
    if "</body>" in cleaned.lower():
        cleaned = re.sub(r"(</body>)", intercept_js + r"\1", cleaned, count=1, flags=re.I)
    else:
        cleaned += intercept_js
    return cleaned


def register_vr_backend(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    save_state = ctx["save_state"]
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]

    @router.get("/api/vr/horizon/state")
    def vr_get_horizon_state(request: Request):
        u = current_user(request)
        cur = {**DEFAULT_HORIZON_STATE, **(STATE.get("vr_horizon") or {})}
        return {
            "ok": True,
            "logged_in": bool(u),
            "user": {k: v for k, v in u.items() if k not in ("password_hash", "totp_secret")} if u else None,
            "state": cur,
        }

    @router.post("/api/vr/horizon/state")
    async def vr_save_horizon_state(request: Request):
        body = await request.json()
        cur = STATE.setdefault("vr_horizon", dict(DEFAULT_HORIZON_STATE))
        for k, v in body.items():
            if k in DEFAULT_HORIZON_STATE:
                cur[k] = v
        save_state(STATE, sync_hf=False)
        return {"ok": True, "state": cur}

    # --- PŘIHLÁŠENÍ / REGISTRACE / QR PÁROVÁNÍ PŘÍMO V PRŮVODCI VE VR ---
    @router.post("/api/vr/oobe-login")
    async def vr_oobe_login(request: Request):
        import main as _m
        body = await request.json()
        uname = str(body.get("username") or "").strip()
        pw = str(body.get("password") or "")
        user = _m.sb_authenticate(uname, pw)
        if not user:
            raise HTTPException(status_code=401, detail="Neplatné uživatelské jméno nebo heslo")
        resp = JSONResponse({"ok": True, "user": {"username": user["username"], "display_name": user.get("display_name", user["username"]), "role": user["role"]}})
        resp.set_cookie("vg_session", _m.sign_session(user["username"], user["role"]), httponly=True, samesite="lax", max_age=86400 * 30)
        return resp

    @router.post("/api/vr/oobe-register")
    async def vr_oobe_register(request: Request):
        import main as _m
        body = await request.json()
        uname = re.sub(r"[^a-zA-Z0-9_-]", "", str(body.get("username") or "").strip())
        pw = str(body.get("password") or "")
        dname = str(body.get("display_name") or uname).strip()
        if len(uname) < 2 or len(pw) < 3:
            raise HTTPException(status_code=400, detail="Jméno (min 2 znaky) a heslo (min 3 znaky) jsou povinné")
        if any(u["username"].lower() == uname.lower() for u in _m.sb_list_users()):
            raise HTTPException(status_code=409, detail="Uživatel s tímto jménem už existuje")
        user = _m.sb_create_user(uname, dname, pw, role="member")
        resp = JSONResponse({"ok": True, "user": {"username": user["username"], "display_name": dname, "role": user["role"]}})
        resp.set_cookie("vg_session", _m.sign_session(user["username"], user["role"]), httponly=True, samesite="lax", max_age=86400 * 30)
        return resp

    @router.post("/api/vr/qr-pair/create")
    def vr_qr_create():
        code = uuid.uuid4().hex[:8].upper()
        VR_PAIR_CODES[code] = {"created": time.time(), "username": None, "role": None}
        now = time.time()
        for k in list(VR_PAIR_CODES.keys()):
            if now - VR_PAIR_CODES[k]["created"] > 600:
                del VR_PAIR_CODES[k]
        return {"ok": True, "code": code}

    @router.get("/api/vr/qr-pair/poll")
    def vr_qr_poll(code: str):
        import main as _m
        entry = VR_PAIR_CODES.get(code.strip().upper())
        if not entry:
            return {"ok": False, "paired": False}
        if not entry.get("username"):
            return {"ok": True, "paired": False}
        resp = JSONResponse({"ok": True, "paired": True, "username": entry["username"]})
        resp.set_cookie("vg_session", _m.sign_session(entry["username"], entry["role"]), httponly=True, samesite="lax", max_age=86400 * 30)
        VR_PAIR_CODES.pop(code.strip().upper(), None)
        return resp

    @router.get("/vr-pair/{code}", response_class=HTMLResponse)
    def vr_qr_claim_page(code: str, request: Request):
        u = current_user(request)
        if not u:
            return HTMLResponse("<html><body style='background:#040711;color:#fff;font-family:sans-serif;padding:30px;text-align:center;'><h2>Nejprve se v prohlížeči přihlaste do VaultGridu na <a href='/' style='color:#38bdf8;'>hlavní stránce</a> a pak znovu naskenujte QR kód.</h2></body></html>")
        entry = VR_PAIR_CODES.get(code.strip().upper())
        if not entry:
            return HTMLResponse("<h2>Párovací kód vypršel.</h2>", status_code=404)
        entry["username"] = u["username"]
        entry["role"] = u["role"]
        return HTMLResponse(f"<html><body style='background:#040711;color:#34d399;font-family:sans-serif;padding:40px;text-align:center;'><h1>✅ Headset spárován!</h1><p style='color:#fff;'>Účet <strong>{html.escape(u['username'])}</strong> byl přihlášen do vašich VR brýlí.</p></body></html>")

    # --- REÁLNÝ YOUTUBE VYHLEDÁVAČ & WEB PROXY ---
    @router.get("/api/vr/yt-search")
    def vr_youtube_search(q: str, request: Request):
        query = urllib.parse.quote(q.strip() or "relaxing 4k space")
        url = f"https://www.youtube.com/results?search_query={query}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0.0.0 Safari/537.36", "Accept-Language": "cs-CZ,cs;q=0.9,en;q=0.8"})
            with urllib.request.urlopen(req, timeout=12) as resp:
                raw = resp.read().decode("utf-8", errors="ignore")
        except Exception as exc:
            return {"ok": False, "videos": [], "error": str(exc)}

        videos: List[Dict[str, str]] = []
        seen = set()
        m = re.search(r"var ytInitialData\s*=\s*(\{.*?\});</script>", raw, re.S)
        if m:
            try:
                data = json.loads(m.group(1))
                contents = data.get("contents", {}).get("twoColumnSearchResultsRenderer", {}).get("primaryContents", {}).get("sectionListRenderer", {}).get("contents", [])
                for sec in contents:
                    for it in sec.get("itemSectionRenderer", {}).get("contents", []):
                        vr = it.get("videoRenderer")
                        if not vr:
                            continue
                        vid = vr.get("videoId")
                        if not vid or vid in seen:
                            continue
                        seen.add(vid)
                        title = "".join(r.get("text", "") for r in vr.get("title", {}).get("runs", [])) or f"Video {vid}"
                        channel = "".join(r.get("text", "") for r in vr.get("ownerText", {}).get("runs", [])) or "YouTube"
                        dur = vr.get("lengthText", {}).get("simpleText", "")
                        videos.append({"id": vid, "title": title, "channel": channel, "duration": dur, "thumb": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg", "embed_url": f"https://www.youtube.com/embed/{vid}?autoplay=1&rel=0"})
                        if len(videos) >= 16:
                            break
                    if len(videos) >= 16:
                        break
            except Exception:
                pass
        if not videos:
            for vid in re.findall(r'"videoId":"([a-zA-Z0-9_-]{11})"', raw):
                if vid not in seen:
                    seen.add(vid)
                    videos.append({"id": vid, "title": f"YouTube Video ({vid})", "channel": "YouTube", "duration": "", "thumb": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg", "embed_url": f"https://www.youtube.com/embed/{vid}?autoplay=1&rel=0"})
                if len(videos) >= 12:
                    break
        return {"ok": True, "videos": videos}

    @router.get("/api/vr/web-frame")
    def vr_web_frame(url: str, request: Request):
        clean_url = url.strip()
        if not (clean_url.startswith("http://") or clean_url.startswith("https://")):
            raise HTTPException(status_code=400, detail="Neplatná URL")
        yt_m = re.search(r"(?:youtube\.com/watch\?v=|youtu\.be/)([a-zA-Z0-9_-]{11})", clean_url)
        if yt_m:
            vid = yt_m.group(1)
            return Response(content=f'<!DOCTYPE html><html><body style="margin:0;background:#000;overflow:hidden;"><iframe src="https://www.youtube.com/embed/{vid}?autoplay=1&rel=0" style="width:100vw;height:100vh;border:none;" allow="autoplay; encrypted-media; fullscreen" allowfullscreen></iframe></body></html>', media_type="text/html")
        try:
            req = urllib.request.Request(clean_url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0.0.0 Safari/537.36", "Accept-Language": "cs-CZ,cs;q=0.9,en;q=0.8"})
            with urllib.request.urlopen(req, timeout=12) as resp:
                ctype = resp.headers.get("Content-Type", "text/html")
                raw_bytes = resp.read()
                if "text/html" not in ctype.lower():
                    return Response(content=raw_bytes, media_type=ctype)
                return Response(content=_rewrite_html_for_frame(raw_bytes.decode("utf-8", errors="ignore"), resp.geturl() or clean_url), media_type="text/html; charset=utf-8")
        except Exception as exc:
            return Response(content=f"<html><body style='background:#070b14;color:#f8fafc;font-family:sans-serif;padding:30px;'><h2>Stránku nelze načíst</h2><p>{html.escape(str(exc))}</p></body></html>", media_type="text/html")

    app.include_router(router)
