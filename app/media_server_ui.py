from typing import Dict, Any
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse


def register_media_server_ui(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    current_user = ctx["current_user"]

    @router.get("/media", response_class=HTMLResponse)
    def media_server_page(request: Request):
        u = current_user(request)
        if not u:
            return RedirectResponse(url="/", status_code=302)
        if hasattr(app.state, "get_active_profile"):
            if not app.state.get_active_profile(request, u):
                return RedirectResponse(url="/profiles?next=/media", status_code=302)
        return HTMLResponse(MEDIA_SERVER_HTML)

    app.include_router(router)


MEDIA_SERVER_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>VaultMedia — Cinema, TV & Hi-Fi</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@500;600&display=swap" rel="stylesheet">
  <style id="vm-cue-style">
    video::cue {
      background: rgba(5, 7, 12, 0.8);
      color: #F8FAFC;
      font-family: Inter, system-ui, sans-serif;
      font-size: 22px;
      line-height: 1.4;
      text-shadow: 0 2px 6px rgba(0,0,0,0.95);
    }
  </style>
  <style>
    :root {
      --bg-0: #06080E; --bg-1: #0D121D; --bg-2: #151C2C; --bg-glass: rgba(10, 14, 24, 0.84);
      --border: rgba(255, 255, 255, 0.085); --border-hi: rgba(255, 255, 255, 0.18);
      --text: #F8FAFC; --muted: #94A3B8; --dim: #64748B;
      --amber: #E5A00D; --amber-soft: rgba(229, 160, 13, 0.16);
      --cyan: #38BDF8; --cyan-soft: rgba(56, 189, 248, 0.15);
      --ok: #22C55E; --spring: cubic-bezier(0.22, 1, 0.36, 1);
    }
    body.kids-mode { --bg-0: #071318; --bg-1: #0D1F28; --bg-2: #132D3A; --amber: #22C55E; --amber-soft: rgba(34, 197, 94, 0.2); --cyan: #38BDF8; }
    body.tv-mode { font-size: 16px; }
    body.tv-mode .vm-rail { grid-auto-columns: 215px; gap: 20px; }
    body.tv-mode .vm-rail.wide { grid-auto-columns: 330px; }
    body.tv-mode .vm-grid { grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap: 20px; }

    * { box-sizing: border-box; }
    html, body { height: 100%; }
    body { margin: 0; font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; background: var(--bg-0); color: var(--text); overflow: hidden; -webkit-font-smoothing: antialiased; font-size: 13.5px; }
    .mono { font-family: 'JetBrains Mono', monospace; font-variant-numeric: tabular-nums; }
    ::-webkit-scrollbar { width: 7px; height: 7px; }
    ::-webkit-scrollbar-thumb { background: rgba(148,163,184,0.24); border-radius: 99px; }

    .vm-focusable:focus, .vm-focusable:focus-visible, .btn:focus-visible, .vm-nav-btn:focus-visible {
      outline: none !important; box-shadow: 0 0 0 3px var(--amber), 0 0 28px rgba(229,160,13,0.45) !important; border-color: var(--amber) !important;
    }

    .vm-backdrop { position: fixed; inset: 0; z-index: 0; pointer-events: none; background-size: cover; background-position: center; filter: blur(60px) saturate(1.4) brightness(0.28); transform: scale(1.14); opacity: 0.58; transition: background-image 0.6s ease, opacity 0.5s ease; }
    .vm-backdrop-grad { position: fixed; inset: 0; z-index: 0; pointer-events: none; background: radial-gradient(circle at 78% 15%, var(--amber-soft), transparent 48%), radial-gradient(circle at 18% 85%, var(--cyan-soft), transparent 52%), linear-gradient(180deg, rgba(6,8,14,0.5) 0%, var(--bg-0) 84%); }

    .vm-shell { position: relative; z-index: 1; display: grid; grid-template-columns: 235px 1fr; height: 100vh; width: 100vw; overflow: hidden; }
    @media (max-width: 860px) {
      .vm-shell { grid-template-columns: 1fr; grid-template-rows: 1fr 60px; }
      .vm-side { order: 2; flex-direction: row !important; width: 100% !important; height: 60px !important; border-right: none !important; border-top: 1px solid var(--border); padding: 6px 10px !important; overflow-x: auto; justify-content: space-around !important; }
      .vm-side-brand, .vm-side-foot, .vm-side-sep, .vm-nav-lbl { display: none !important; }
      .vm-nav { flex-direction: row !important; gap: 4px; }
    }

    .vm-side { background: var(--bg-glass); backdrop-filter: blur(28px); border-right: 1px solid var(--border); padding: 18px 12px; display: flex; flex-direction: column; justify-content: space-between; overflow-y: auto; z-index: 30; }
    .vm-side-brand { display: flex; align-items: center; gap: 11px; padding: 4px 8px 16px; cursor: pointer; }
    .vm-logo-box { width: 36px; height: 36px; border-radius: 10px; background: linear-gradient(135deg, var(--amber), #F97316); display: grid; place-items: center; color: #090B10; font-weight: 900; box-shadow: 0 8px 22px var(--amber-soft); flex-shrink: 0; }
    .vm-nav { display: flex; flex-direction: column; gap: 4px; }
    .vm-nav-btn { display: flex; align-items: center; gap: 11px; padding: 10px 12px; border-radius: 11px; border: 1px solid transparent; background: transparent; color: var(--muted); font-weight: 600; font-size: 13.5px; cursor: pointer; transition: 0.16s var(--spring); text-align: left; text-decoration: none; }
    .vm-nav-btn:hover { background: rgba(255,255,255,0.06); color: var(--text); }
    .vm-nav-btn.active { background: var(--amber-soft); border-color: rgba(229,160,13,0.4); color: var(--amber); }
    .vm-nav-btn svg { width: 18px; height: 18px; flex-shrink: 0; stroke-width:
