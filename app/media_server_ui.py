from typing import Dict, Any
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse


def register_media_server_ui(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    current_user = ctx["current_user"]

    @router.get("/media", response_class=HTMLResponse)
    def media_server_page(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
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
      --bg-0: #06080E;
      --bg-1: #0D121D;
      --bg-2: #151C2C;
      --bg-glass: rgba(10, 14, 24, 0.84);
      --border: rgba(255, 255, 255, 0.085);
      --border-hi: rgba(255, 255, 255, 0.18);
      --text: #F8FAFC;
      --muted: #94A3B8;
      --dim: #64748B;
      --amber: #E5A00D;
      --amber-soft: rgba(229, 160, 13, 0.16);
      --cyan: #38BDF8;
      --cyan-soft: rgba(56, 189, 248, 0.15);
      --ok: #22C55E;
      --spring: cubic-bezier(0.22, 1, 0.36, 1);
    }
    body.kids-mode {
      --bg-0: #071318;
      --bg-1: #0D1F28;
      --bg-2: #132D3A;
      --amber: #22C55E;
      --amber-soft: rgba(34, 197, 94, 0.2);
      --cyan: #38BDF8;
    }
    body.tv-mode { font-size: 16px; }
    body.tv-mode .vm-rail { grid-auto-columns: 215px; gap: 20px; }
    body.tv-mode .vm-rail.wide { grid-auto-columns: 330px; }
    body.tv-mode .vm-grid { grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap: 20px; }

    * { box-sizing: border-box; }
    html, body { height: 100%; }
    body {
      margin: 0; font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
      background: var(--bg-0); color: var(--text); overflow: hidden;
      -webkit-font-smoothing: antialiased; font-size: 13.5px;
    }
    .mono { font-family: 'JetBrains Mono', monospace; font-variant-numeric: tabular-nums; }
    ::-webkit-scrollbar { width: 7px; height: 7px; }
    ::-webkit-scrollbar-thumb { background: rgba(148,163,184,0.24); border-radius: 99px; }

    /* FOCUS ENGINE PRO TV DÁLKOVÝ OVLADAČ */
    .vm-focusable:focus, .vm-focusable:focus-visible, .btn:focus-visible, .vm-nav-btn:focus-visible {
      outline: none !important;
      box-shadow: 0 0 0 3px var(--amber), 0 0 28px rgba(229,160,13,0.45) !important;
      border-color: var(--amber) !important;
    }

    /* AMBIENT BACKDROP */
    .vm-backdrop {
      position: fixed; inset: 0; z-index: 0; pointer-events: none;
      background-size: cover; background-position: center;
      filter: blur(60px) saturate(1.4) brightness(0.28);
      transform: scale(1.14); opacity: 0.58; transition: background-image 0.6s ease, opacity 0.5s ease;
    }
    .vm-backdrop-grad {
      position: fixed; inset: 0; z-index: 0; pointer-events: none;
      background: radial-gradient(circle at 78% 15%, var(--amber-soft), transparent 48%),
                  radial-gradient(circle at 18% 85%, var(--cyan-soft), transparent 52%),
                  linear-gradient(180deg, rgba(6,8,14,0.5) 0%, var(--bg-0) 84%);
    }

    /* LAYOUT */
    .vm-shell {
      position: relative; z-index: 1;
      display: grid; grid-template-columns: 235px 1fr;
      height: 100vh; width: 100vw; overflow: hidden;
    }
    @media (max-width: 860px) {
      .vm-shell { grid-template-columns: 1fr; grid-template-rows: 1fr 60px; }
      .vm-side {
        order: 2; flex-direction: row !important; width: 100% !important; height: 60px !important;
        border-right: none !important; border-top: 1px solid var(--border);
        padding: 6px 10px !important; overflow-x: auto; justify-content: space-around !important;
      }
      .vm-side-brand, .vm-side-foot, .vm-side-sep, .vm-nav-lbl { display: none !important; }
      .vm-nav { flex-direction: row !important; gap: 4px; }
    }

    .vm-side {
      background: var(--bg-glass); backdrop-filter: blur(28px);
      border-right: 1px solid var(--border);
      padding: 18px 12px; display: flex; flex-direction: column; justify-content: space-between;
      overflow-y: auto; z-index: 30;
    }
    .vm-side-brand { display: flex; align-items: center; gap: 11px; padding: 4px 8px 16px; cursor: pointer; }
    .vm-logo-box {
      width: 36px; height: 36px; border-radius: 10px;
      background: linear-gradient(135deg, var(--amber), #F97316);
      display: grid; place-items: center; color: #090B10; font-weight: 900;
      box-shadow: 0 8px 22px var(--amber-soft); flex-shrink: 0;
    }
    .vm-nav { display: flex; flex-direction: column; gap: 4px; }
    .vm-nav-btn {
      display: flex; align-items: center; gap: 11px; padding: 10px 12px;
      border-radius: 11px; border: 1px solid transparent; background: transparent;
      color: var(--muted); font-weight: 600; font-size: 13.5px; cursor: pointer;
      transition: 0.16s var(--spring); text-align: left; text-decoration: none;
    }
    .vm-nav-btn:hover { background: rgba(255,255,255,0.06); color: var(--text); }
    .vm-nav-btn.active { background: var(--amber-soft); border-color: rgba(229,160,13,0.4); color: var(--amber); }
    .vm-nav-btn svg { width: 18px; height: 18px; flex-shrink: 0; stroke-width: 2; }
    .vm-side-sep { height: 1px; background: var(--border); margin: 12px 6px; }

    /* MAIN + TOPBAR */
    .vm-main { display: flex; flex-direction: column; min-width: 0; height: 100%; overflow: hidden; }
    .vm-top {
      height: 62px; padding: 0 24px; flex-shrink: 0;
      background: rgba(6,8,14,0.72); backdrop-filter: blur(22px);
      border-bottom: 1px solid var(--border);
      display: flex; align-items: center; justify-content: space-between; gap: 12px; z-index: 25;
    }
    .vm-search-wrap { position: relative; flex: 1; max-width: 420px; }
    .vm-search {
      width: 100%; padding: 9px 14px 9px 36px; border-radius: 99px;
      background: rgba(255,255,255,0.06); border: 1px solid var(--border);
      color: var(--text); font-size: 13px; outline: none; transition: 0.18s;
    }
    .vm-search:focus { border-color: var(--amber); background: rgba(255,255,255,0.1); }
    .vm-search-ico { position: absolute; left: 12px; top: 10px; color: var(--dim); pointer-events: none; }

    .vm-stage { flex: 1; overflow-y: auto; padding: 24px 28px 110px; }
    .vm-view { display: none; max-width: 1580px; margin: 0 auto; animation: vmIn 0.24s var(--spring); }
    .vm-view.active { display: block; }
    @keyframes vmIn { from { opacity:0; transform:translateY(8px); } to { opacity:1; transform:translateY(0); } }

    .btn {
      display: inline-flex; align-items: center; justify-content: center; gap: 7px;
      padding: 9px 16px; border-radius: 10px; border: 1px solid var(--border-hi);
      background: rgba(255,255,255,0.07); color: var(--text); font-weight: 700; font-size: 12.5px;
      cursor: pointer; text-decoration: none; transition: 0.18s var(--spring); white-space: nowrap;
    }
    .btn:hover { background: rgba(255,255,255,0.14); transform: translateY(-1px); }
    .btn-sm { padding: 6px 11px; font-size: 11.5px; border-radius: 8px; }
    .btn-amber { background: linear-gradient(135deg, var(--amber), #F59E0B); color: #090B10; border: none; font-weight: 800; box-shadow: 0 8px 24px var(--amber-soft); }
    .btn-cyan { background: linear-gradient(135deg, var(--cyan), #6366F1); color: #fff; border: none; }
    .pill { padding: 3px 9px; border-radius: 99px; font-size: 10.5px; font-weight: 800; background: rgba(255,255,255,0.08); border: 1px solid var(--border); color: var(--muted); }
    .pill.amber { background: var(--amber-soft); color: var(--amber); border-color: rgba(229,160,13,0.35); }
    .pill.cyan { background: var(--cyan-soft); color: var(--cyan); border-color: rgba(56,189,248,0.35); }
    .pill.ok { background: rgba(34,197,94,0.15); color: var(--ok); border-color: rgba(34,197,94,0.35); }
    .sel { padding: 7px 11px; border-radius: 9px; background: #05070B; border: 1px solid var(--border-hi); color: var(--text); font-size: 12.5px; outline: none; }

    /* HERO BANNER */
    .vm-hero {
      position: relative; border-radius: 24px; overflow: hidden; min-height: 320px;
      border: 1px solid var(--border-hi); margin-bottom: 28px; padding: 36px;
      display: flex; align-items: flex-end; justify-content: space-between; gap: 22px; flex-wrap: wrap;
      background: #0B0F18; box-shadow: 0 28px 70px rgba(0,0,0,0.72);
    }
    .vm-hero-img { position: absolute; inset: 0; background-size: cover; background-position: center 22%; opacity: 0.58; transition: transform 0.8s ease; }
    .vm-hero:hover .vm-hero-img { transform: scale(1.03); }
    .vm-hero-ov {
      position: absolute; inset: 0;
      background: linear-gradient(90deg, rgba(6,8,14,0.96) 0%, rgba(6,8,14,0.68) 55%, rgba(6,8,14,0.15) 100%),
                  linear-gradient(180deg, transparent 35%, rgba(6,8,14,0.96) 100%);
    }
    .vm-hero-body { position: relative; z-index: 2; max-width: 640px; }
    .vm-hero-title { margin: 10px 0 8px; font-size: clamp(26px, 3.6vw, 46px); font-weight: 900; letter-spacing: -0.03em; line-height: 1.06; }

    /* RAILS & POSTER CARDS */
    .vm-sec-hd { display: flex; align-items: center; justify-content: space-between; margin: 22px 0 12px; gap: 10px; }
    .vm-sec-title { font-size: 16.5px; font-weight: 800; letter-spacing: -0.01em; display: flex; align-items: center; gap: 8px; }
    .vm-rail { display: grid; grid-auto-flow: column; grid-auto-columns: 175px; gap: 16px; overflow-x: auto; padding: 6px 4px 16px; scroll-snap-type: x mandatory; }
    .vm-rail.wide { grid-auto-columns: 270px; }
    .vm-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(175px, 1fr)); gap: 16px; }
    .vm-grid.albums { grid-template-columns: repeat(auto-fill, minmax(190px, 1fr)); }

    .vm-card { scroll-snap-align: start; cursor: pointer; display: flex; flex-direction: column; gap: 8px; transition: transform 0.24s var(--spring); border-radius: 16px; padding: 3px; }
    .vm-card:hover, .vm-card:focus { transform: translateY(-4px); }
    .vm-poster {
      position: relative; aspect-ratio: 2/3; border-radius: 14px; overflow: hidden;
      background: linear-gradient(155deg, #161E2E, #0B0F18);
      border: 1px solid var(--border); box-shadow: 0 10px 26px rgba(0,0,0,0.5);
    }
    .vm-poster.sq { aspect-ratio: 1/1; }
    .vm-poster.land { aspect-ratio: 16/9; }
    .vm-poster img { width: 100%; height: 100%; object-fit: cover; display: block; transition: transform 0.35s var(--spring); }
    .vm-card:hover .vm-poster, .vm-card:focus .vm-poster { border-color: var(--amber); box-shadow: 0 16px 34px rgba(0,0,0,0.75); }
    .vm-card:hover .vm-poster img { transform: scale(1.05); }

    .vm-poster-fallback {
      width: 100%; height: 100%; padding: 14px; display: flex; flex-direction: column; justify-content: flex-end;
      background: radial-gradient(circle at 80% 18%, var(--amber-soft), transparent 55%),
                  radial-gradient(circle at 18% 82%, var(--cyan-soft), transparent 55%),
                  linear-gradient(160deg, #182032, #0A0D14);
    }
    .vm-play-ov { position: absolute; inset: 0; background: rgba(6,8,14,0.45); opacity: 0; display: grid; place-items: center; transition: opacity 0.2s; }
    .vm-card:hover .vm-play-ov, .vm-card:focus .vm-play-ov { opacity: 1; }
    .vm-play-circle { width: 48px; height: 48px; border-radius: 50%; background: var(--amber); color: #090B10; display: grid; place-items: center; box-shadow: 0 8px 24px rgba(0,0,0,0.5); }
    .vm-prog-bar { position: absolute; left: 0; right: 0; bottom: 0; height: 4px; background: rgba(255,255,255,0.2); }
    .vm-prog-fill { height: 100%; background: var(--amber); }
    .vm-top-badge { position: absolute; top: 8px; right: 8px; padding: 2px 7px; border-radius: 6px; background: rgba(6,8,14,0.84); border: 1px solid var(--border); font-size: 10px; font-weight: 800; color: var(--amber); }
    .vm-watched-badge { position: absolute; top: 8px; left: 8px; width: 22px; height: 22px; border-radius: 50%; background: var(--ok); color: #041208; display: grid; place-items: center; font-size: 12px; font-weight: 900; }

    /* DETAIL PAGE & CAST */
    .vm-detail-head {
      display: grid; grid-template-columns: 235px 1fr; gap: 28px; align-items: end;
      padding: 28px; border-radius: 22px; background: rgba(13,18,29,0.8);
      border: 1px solid var(--border-hi); backdrop-filter: blur(22px); margin-bottom: 22px;
    }
    @media (max-width: 720px) { .vm-detail-head { grid-template-columns: 1fr; } }
    .vm-cast-row { display: grid; grid-auto-flow: column; grid-auto-columns: 112px; gap: 12px; overflow-x: auto; padding-bottom: 10px; margin-bottom: 18px; }
    .vm-cast-card { text-align: center; }
    .vm-cast-ava { width: 82px; height: 82px; border-radius: 50%; object-fit: cover; background: var(--bg-2); border: 1px solid var(--border-hi); margin: 0 auto 6px; display: block; }
    .vm-ep-row {
      display: grid; grid-template-columns: 56px 1fr auto; gap: 14px; align-items: center;
      padding: 13px 16px; border-radius: 14px; background: var(--bg-1); border: 1px solid var(--border);
      margin-bottom: 8px; transition: 0.16s;
    }
    .vm-ep-row:hover { border-color: var(--amber); background: var(--bg-2); }

    /* CUSTOM CINEMA VIDEO PLAYER */
    .vm-player-wrap { position: fixed; inset: 0; z-index: 300; background: #000; display: none; flex-direction: column; }
    .vm-player-wrap.open { display: flex; }
    .vm-video { width: 100%; height: 100%; object-fit: contain; background: #000; }
    .vm-osd {
      position: absolute; inset: 0; display: flex; flex-direction: column; justify-content: space-between;
      padding: 20px 26px; pointer-events: none;
      background: linear-gradient(180deg, rgba(0,0,0,0.78) 0%, transparent 22%, transparent 72%, rgba(0,0,0,0.88) 100%);
      transition: opacity 0.28s ease;
    }
    .vm-osd.hidden { opacity: 0; }
    .vm-osd-top, .vm-osd-bot, .vm-osd-mid { pointer-events: auto; }
    .vm-player-wrap.hide-cursor { cursor: none; }
    .vm-osd-top { display: flex; justify-content: space-between; align-items: center; gap: 12px; }
    .vm-osd-mid { display: flex; justify-content: center; align-items: center; gap: 28px; }
    .vm-osd-btn {
      width: 56px; height: 56px; border-radius: 50%; border: 1px solid rgba(255,255,255,0.24);
      background: rgba(13,18,29,0.72); backdrop-filter: blur(10px); color: #fff;
      display: grid; place-items: center; cursor: pointer; font-weight: 800; transition: 0.16s;
    }
    .vm-osd-btn:hover, .vm-osd-btn:focus-visible { transform: scale(1.08); border-color: var(--amber); outline: none; }
    .vm-osd-btn.big { width: 74px; height: 74px; background: var(--amber); color: #090B10; border: none; }
    .vm-seek-bar { width: 100%; accent-color: var(--amber); cursor: pointer; height: 6px; margin-bottom: 10px; }
    .vm-osd-controls { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; }

    .vm-skip-intro {
      position: absolute; right: 28px; bottom: 112px; z-index: 22; display: none; pointer-events: auto;
      padding: 11px 20px; border-radius: 12px; background: rgba(13,18,29,0.92); border: 2px solid var(--amber);
      color: #fff; font-weight: 800; font-size: 13.5px; cursor: pointer; box-shadow: 0 12px 32px rgba(0,0,0,0.75);
    }
    .vm-upnext-box {
      position: absolute; right: 28px; bottom: 112px; width: 320px; z-index: 20;
      padding: 16px; border-radius: 16px; background: rgba(13,18,29,0.94);
      border: 1px solid var(--amber); box-shadow: 0 20px 50px rgba(0,0,0,0.85);
      display: none; pointer-events: auto;
    }

    /* HI-FI BAR & NOW PLAYING */
    .vm-music-bar {
      position: fixed; left: 235px; right: 0; bottom: 0; height: 74px; z-index: 90;
      background: rgba(10,14,24,0.94); backdrop-filter: blur(26px);
      border-top: 1px solid var(--border-hi); padding: 0 22px;
      display: none; align-items: center; justify-content: space-between; gap: 16px;
    }
    .vm-music-bar.show { display: flex; }
    @media (max-width: 860px) { .vm-music-bar { left: 0; bottom: 60px; } }

    .vm-np-modal { position: fixed; inset: 0; z-index: 260; background: rgba(6,8,14,0.96); backdrop-filter: blur(30px); display: none; flex-direction: column; padding: 24px 32px; overflow-y: auto; }
    .vm-np-modal.open { display: flex; }
    .vm-eq-grid { display: grid; grid-template-columns: repeat(10, 1fr); gap: 8px; align-items: end; height: 140px; padding: 12px; background: rgba(255,255,255,0.03); border-radius: 14px; border: 1px solid var(--border); }
    .vm-eq-col { display: flex; flex-direction: column; align-items: center; gap: 6px; height: 100%; justify-content: flex-end; }
    .vm-eq-col input[type="range"] { writing-mode: vertical-lr; direction: rtl; height: 90px; accent-color: var(--cyan); cursor: pointer; }

    /* BEDTIME OVERLAY, MODAL & TOAST */
    .vm-lock-ov {
      position: fixed; inset: 0; z-index: 450; background: rgba(5,7,12,0.96); backdrop-filter: blur(18px);
      display: none; place-items: center; text-align: center; padding: 24px;
    }
    .vm-lock-ov.open { display: grid; }
    .vm-modal-bg { position: fixed; inset: 0; z-index: 350; background: rgba(2,4,10,0.84); backdrop-filter: blur(10px); display: none; place-items: center; padding: 16px; }
    .vm-modal-bg.open { display: grid; }
    .vm-modal { width: min(760px, 95vw); max-height: 90vh; overflow-y: auto; background: var(--bg-1); border: 1px solid var(--border-hi); border-radius: 20px; padding: 22px; }
    .vm-toast { position: fixed; top: 18px; right: 22px; z-index: 500; padding: 10px 16px; border-radius: 11px; background: var(--bg-2); border: 1px solid var(--amber); font-weight: 700; font-size: 13px; box-shadow: 0 12px 32px rgba(0,0,0,0.6); display: none; }
  </style>
</head>
<body>
  <div class="vm-backdrop" id="vm-bg"></div>
  <div class="vm-backdrop-grad"></div>

  <div class="vm-shell">
    <!-- LEVÝ SIDEBAR -->
    <aside class="vm-side">
      <div>
        <div class="vm-side-brand" onclick="openTab('home')">
          <div class="vm-logo-box">
            <svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor"><polygon points="6 4 20 12 6 20 6 4"/></svg>
          </div>
          <div>
            <strong style="font-size:15.5px; display:block; letter-spacing:-0.02em;">VaultMedia</strong>
            <span style="font-size:11px; color:var(--muted);" id="vm-brand-sub">Cinema & TV Server</span>
          </div>
        </div>

        <nav class="vm-nav">
          <button class="vm-nav-btn vm-focusable active" id="nav-home" onclick="openTab('home')">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/></svg>
            <span class="vm-nav-lbl">Domů</span>
          </button>
          <button class="vm-nav-btn vm-focusable" id="nav-movies" onclick="openTab('movies')">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><rect x="2" y="4" width="20" height="16" rx="2"/><line x1="7" y1="4" x2="7" y2="20"/><line x1="17" y1="4" x2="17" y2="20"/></svg>
            <span class="vm-nav-lbl">Filmy</span>
          </button>
          <button class="vm-nav-btn vm-focusable" id="nav-series" onclick="openTab('series')">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><rect x="2" y="7" width="20" height="13" rx="2"/><polyline points="17 2 12 7 7 2"/></svg>
            <span class="vm-nav-lbl">Seriály</span>
          </button>
          <button class="vm-nav-btn vm-focusable" id="nav-music" onclick="openTab('music')">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/></svg>
            <span class="vm-nav-lbl">Hudba Hi-Fi</span>
          </button>
          <button class="vm-nav-btn vm-focusable" id="nav-watchlist" onclick="openTab('watchlist')">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/></svg>
            <span class="vm-nav-lbl">Můj seznam</span>
          </button>
          <a class="vm-nav-btn vm-focusable" id="nav-studio" href="/media/studio" style="display:none; color:var(--amber);">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/></svg>
            <span class="vm-nav-lbl">Media Studio (Rodič)</span>
          </a>
        </nav>
      </div>

      <div class="vm-side-foot">
        <div class="vm-side-sep"></div>
        <a class="vm-nav-btn vm-focusable" id="vm-prof-card" href="/profiles?next=/media" style="background:rgba(255,255,255,0.04); border-color:var(--border); margin-bottom:6px;">
          <span id="prof-dot" style="width:24px;height:24px;border-radius:7px;background:var(--cyan);display:grid;place-items:center;color:#05070C;font-weight:900;font-size:12px;">P</span>
          <div style="min-width:0;">
            <strong id="prof-name" style="display:block;font-size:12.5px;color:#fff;">Profil</strong>
            <span id="prof-meta" style="font-size:10.5px;color:var(--muted);">Přepnout (PIN)</span>
          </div>
        </a>
        <a class="vm-nav-btn vm-focusable" href="/">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><line x1="19" y1="12" x2="5" y2="12"/><polyline points="12 19 5 12 12 5"/></svg>
          <span class="vm-nav-lbl">Zpět do VaultGrid OS</span>
        </a>
      </div>
    </aside>

    <!-- HLAVNÍ PLOCHA -->
    <div class="vm-main">
      <header class="vm-top">
        <div class="vm-search-wrap">
          <svg class="vm-search-ico" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
          <input class="vm-search" id="vm-q" placeholder="Hledat film, seriál, herce nebo album..." oninput="onGlobalSearch(this.value)">
        </div>
        <div style="display:flex; gap:8px; align-items:center;">
          <button class="btn btn-sm vm-focusable" id="btn-tv-mode" onclick="toggleTvMode()">TV Režim</button>
          <a class="btn btn-sm btn-amber vm-focusable" id="top-studio-btn" href="/media/studio" style="display:none;">+ Media Studio</a>
          <a class="btn btn-sm vm-focusable" href="/profiles?next=/media">Profily</a>
        </div>
      </header>

      <main class="vm-stage" id="vm-stage">
        <section class="vm-view active" id="view-home"></section>
        <section class="vm-view" id="view-movies"></section>
        <section class="vm-view" id="view-series"></section>
        <section class="vm-view" id="view-music"></section>
        <section class="vm-view" id="view-watchlist"></section>
        <section class="vm-view" id="view-detail"></section>
      </main>
    </div>
  </div>

  <!-- VLASTNÍ KINO VIDEO PŘEHRÁVAČ -->
  <div class="vm-player-wrap" id="vm-player" onmousemove="osdWake()">
    <video class="vm-video" id="vm-video" crossorigin="anonymous" onclick="vpToggle()"></video>

    <button class="vm-skip-intro vm-focusable" id="vm-skip-intro" onclick="vpSkipIntro()">Přeskočit intro (S) →</button>

    <div class="vm-upnext-box" id="vm-upnext">
      <div style="font-size:11px; font-weight:800; color:var(--amber); text-transform:uppercase;">Další epizoda za <span id="upn-sec">8</span> s</div>
      <strong id="upn-title" style="display:block; margin:6px 0 12px; font-size:14px;">S01E02</strong>
      <div style="display:flex; gap:8px;">
        <button class="btn btn-amber btn-sm vm-focusable" style="flex:1;" onclick="vpPlayNextEp()">Přehrát hned</button>
        <button class="btn btn-sm vm-focusable" onclick="vpCancelNext()">Zrušit</button>
      </div>
    </div>

    <div class="vm-osd" id="vm-osd">
      <div class="vm-osd-top">
        <div style="display:flex; align-items:center; gap:12px;">
          <button class="btn btn-sm vm-focusable" onclick="vpClose()">← Zpět</button>
          <div>
            <strong id="vp-title" style="font-size:16px; display:block;">Název videa</strong>
            <span id="vp-sub" style="font-size:12px; color:var(--muted);"></span>
          </div>
        </div>
        <div style="display:flex; gap:7px; align-items:center;">
          <select class="sel" id="vp-sleep" style="width:auto; padding:5px 8px; font-size:11.5px;" onchange="vpSetSleep(this.value)">
            <option value="0">Časovač: Vypnuto</option>
            <option value="15">Vypnout za 15 min</option>
            <option value="30">Vypnout za 30 min</option>
            <option value="60">Vypnout za 60 min</option>
          </select>
          <button class="btn btn-sm vm-focusable" onclick="vpPip()">Obraz v obraze</button>
          <button class="btn btn-sm vm-focusable" onclick="vpFullscreen()">Celá obrazovka (F)</button>
        </div>
      </div>

      <div class="vm-osd-mid">
        <button class="vm-osd-btn vm-focusable" onclick="vpSkip(-10)" title="-10s (←)">-10s</button>
        <button class="vm-osd-btn big vm-focusable" id="vp-big-btn" onclick="vpToggle()" title="Play/Pauza (Space)">▶</button>
        <button class="vm-osd-btn vm-focusable" onclick="vpSkip(10)" title="+10s (→)">+10s</button>
      </div>

      <div class="vm-osd-bot">
        <input class="vm-seek-bar" id="vp-seek" type="range" min="0" max="1000" value="0" oninput="vpSeek(this.value)">
        <div class="vm-osd-controls">
          <div style="display:flex; align-items:center; gap:10px;">
            <button class="btn btn-sm vm-focusable" id="vp-play-sm" onclick="vpToggle()">Pauza</button>
            <span class="mono" style="font-size:12px;"><span id="vp-t-cur">0:00</span> / <span id="vp-t-dur">0:00</span></span>
            <button class="btn btn-sm vm-focusable" onclick="vpToggleMute()" id="vp-mute-btn">Zvuk</button>
            <input type="range" id="vp-vol" min="0" max="1" step="0.05" value="1" style="width:85px; accent-color:var(--amber);" oninput="vpSetVol(this.value)">
          </div>

          <div style="display:flex; align-items:center; gap:7px; flex-wrap:wrap;">
            <select class="sel" id="vp-sub-sel" style="width:auto; padding:5px 9px; font-size:11.5px;" onchange="vpSelectSub(this.value)">
              <option value="">Titulky: Vypnuto</option>
            </select>
            <button class="btn btn-sm vm-focusable" onclick="vpShiftSub(-0.5)">Tit -0.5s</button>
            <span class="mono" id="vp-sub-off" style="font-size:11px; color:var(--amber);">0.0s</span>
            <button class="btn btn-sm vm-focusable" onclick="vpShiftSub(0.5)">Tit +0.5s</button>
            <select class="sel" style="width:auto; padding:5px 8px; font-size:11.5px;" onchange="vpSubSize(this.value)">
              <option value="18">Písmo: S</option>
              <option value="22" selected>Písmo: M</option>
              <option value="28">Písmo: L</option>
            </select>
            <select class="sel" id="vp-spd" style="width:auto; padding:5px 8px; font-size:11.5px;" onchange="vpSetSpeed(this.value)">
              <option value="0.75">0.75×</option>
              <option value="1" selected>1×</option>
              <option value="1.25">1.25×</option>
              <option value="1.5">1.5×</option>
              <option value="2">2×</option>
            </select>
            <button class="btn btn-sm btn-amber vm-focusable" id="vp-next-btn" style="display:none;" onclick="vpPlayNextEp()">Další díl (N) →</button>
          </div>
        </div>
      </div>
    </div>
  </div>

  <!-- TRVALÝ SPODNÍ HI-FI PŘEHRÁVAČ -->
  <footer class="vm-music-bar" id="vm-music-bar">
    <div style="display:flex; align-items:center; gap:12px; min-width:200px; cursor:pointer;" onclick="openNowPlaying()">
      <img id="mb-cover" src="" style="width:46px; height:46px; border-radius:9px; object-fit:cover; background:#151B28; display:none;">
      <div id="mb-cover-fb" style="width:46px; height:46px; border-radius:9px; background:linear-gradient(135deg,var(--cyan),#6366F1); display:grid; place-items:center; font-weight:900;">♪</div>
      <div style="min-width:0;">
        <strong id="mb-title" style="display:block; font-size:13px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; max-width:230px;">Skladba</strong>
        <span id="mb-artist" style="font-size:11.5px; color:var(--muted);">Interpret</span>
      </div>
    </div>
    <div style="flex:1; max-width:520px; display:flex; flex-direction:column; gap:4px;">
      <div style="display:flex; justify-content:center; align-items:center; gap:8px;">
        <button class="btn btn-sm" id="mb-shuf" onclick="apToggleShuffle()">Náhodně</button>
        <button class="btn btn-sm" onclick="apPrev()">⏮</button>
        <button class="btn btn-sm btn-amber" id="mb-play" onclick="apToggle()">▶</button>
        <button class="btn btn-sm" onclick="apNext()">⏭</button>
        <button class="btn btn-sm" id="mb-rep" onclick="apToggleRepeat()">Opakovat</button>
      </div>
      <div style="display:flex; align-items:center; gap:8px;">
        <span class="mono" id="mb-cur" style="font-size:10.5px; color:var(--muted);">0:00</span>
        <input type="range" id="mb-seek" min="0" max="1000" value="0" style="flex:1; accent-color:var(--cyan); cursor:pointer;" oninput="apSeek(this.value)">
        <span class="mono" id="mb-dur" style="font-size:10.5px; color:var(--muted);">0:00</span>
      </div>
    </div>
    <div style="display:flex; align-items:center; gap:8px;">
      <button class="btn btn-sm btn-cyan" onclick="openNowPlaying()">Now Playing & EQ</button>
    </div>
  </footer>

  <!-- NOW PLAYING & 10-BAND EQ -->
  <div class="vm-np-modal" id="vm-np">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:20px;">
      <strong style="font-size:16px;">VaultMedia Hi-Fi Studio • Now Playing</strong>
      <button class="btn btn-sm" onclick="closeNowPlaying()">✕ Minimalizovat</button>
    </div>
    <div style="display:grid; grid-template-columns:1fr 1.2fr; gap:28px; max-width:1200px; width:100%; margin:0 auto; align-items:start;">
      <div>
        <div style="width:100%; max-width:360px; aspect-ratio:1/1; border-radius:20px; overflow:hidden; border:1px solid var(--border-hi); margin:0 auto 16px; background:var(--bg-1); display:grid; place-items:center;">
          <img id="np-img" src="" style="width:100%; height:100%; object-fit:cover; display:none;">
          <span id="np-img-fb" style="font-size:70px; color:var(--cyan);">♫</span>
        </div>
        <div style="text-align:center;">
          <h2 id="np-title" style="margin:0 0 4px;">Název skladby</h2>
          <div id="np-sub" style="color:var(--muted); font-size:13.5px; margin-bottom:12px;">Interpret • Album</div>
          <canvas id="np-viz" width="420" height="75" style="width:100%; max-width:380px; height:70px; border-radius:12px; background:#05070B; border:1px solid var(--border);"></canvas>
        </div>
      </div>
      <div style="display:flex; flex-direction:column; gap:16px;">
        <div style="padding:18px; border-radius:18px; background:var(--bg-1); border:1px solid var(--border);">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px; flex-wrap:wrap; gap:8px;">
            <strong>10pásmový Hi-Fi Ekvalizér</strong>
            <div style="display:flex; gap:5px; flex-wrap:wrap;">
              <button class="btn btn-sm" onclick="eqPreset('flat')">Flat</button>
              <button class="btn btn-sm" onclick="eqPreset('warm')">Hi-Fi Warm</button>
              <button class="btn btn-sm" onclick="eqPreset('bass')">Bass Boost</button>
              <button class="btn btn-sm" onclick="eqPreset('vocal')">Vocal</button>
              <button class="btn btn-sm" onclick="eqPreset('club')">Electronic</button>
            </div>
          </div>
          <div class="vm-eq-grid" id="np-eq-grid"></div>
        </div>
        <div style="padding:18px; border-radius:18px; background:var(--bg-1); border:1px solid var(--border);">
          <strong style="display:block; margin-bottom:10px;">Text písně (.LRC)</strong>
          <div id="np-lyrics" style="max-height:210px; overflow-y:auto; font-size:13px; color:var(--muted); line-height:1.8;"></div>
        </div>
      </div>
    </div>
  </div>

  <!-- RODIČOVSKÁ KONTROLA ZÁMEK -->
  <div class="vm-lock-ov" id="vm-lock-ov">
    <div style="max-width:440px; padding:32px; border-radius:24px; background:var(--bg-1); border:1px solid var(--amber);">
      <div style="font-size:11px; font-weight:800; color:var(--amber); letter-spacing:0.08em;">RODIČOVSKÁ KONTROLA</div>
      <h2 style="margin:10px 0 8px;" id="lk-title">Čas vypršel</h2>
      <p style="color:var(--muted); line-height:1.6;" id="lk-msg">Aktivní večerka nebo denní limit sledování.</p>
      <a class="btn btn-amber" style="margin-top:14px;" href="/profiles?next=/media">Přepnout na profil Rodiče (PIN)</a>
    </div>
  </div>

  <!-- TRAILER MODÁL & TOAST -->
  <div class="vm-modal-bg" id="vm-modal-bg" onclick="if(event.target===this)closeVmModal()">
    <div class="vm-modal" id="vm-modal"></div>
  </div>
  <div class="vm-toast" id="vm-toast"></div>

  <script>
    let LIB = { movies:[], series:[], albums:[], tracks:[], collections:[], active_profile:null };
    let HOME = {};
    let CUR_TAB = 'home';
    let CUR_DETAIL = null;
    let TV_MODE = localStorage.getItem('vm_tv_mode') === '1';

    function esc(s) { return String(s??'').replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    function fmtBytes(n) {
      let v = Number(n||0), u=['B','KB','MB','GB','TB'], i=0;
      while(v>=1024 && i<u.length-1){ v/=1024; i++; }
      return (i<2 ? v.toFixed(1) : v.toFixed(2)) + ' ' + u[i];
    }
    function fmtSec(sec) {
      sec = Math.max(0, Math.floor(sec||0));
      const h = Math.floor(sec/3600), m = Math.floor((sec%3600)/60), s = sec%60;
      return h ? `${h}:${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}` : `${m}:${String(s).padStart(2,'0')}`;
    }
    function toast(msg) {
      const el = document.getElementById('vm-toast');
      el.textContent = msg; el.style.display = 'block';
      clearTimeout(window._vmT); window._vmT = setTimeout(() => el.style.display = 'none', 2800);
    }
    function openVmModal(htmlStr) { document.getElementById('vm-modal').innerHTML = htmlStr; document.getElementById('vm-modal-bg').classList.add('open'); }
    function closeVmModal() { document.getElementById('vm-modal').classList.remove('open'); document.getElementById('vm-modal').innerHTML = ''; }
    function setBackdrop(url) {
      const bg = document.getElementById('vm-bg');
      bg.style.backgroundImage = url ? `url('${url.replace(/'/g, "\\'")}')` : 'none';
      bg.style.opacity = url ? '0.62' : '0';
    }

    function applyTvMode() {
      document.body.classList.toggle('tv-mode', TV_MODE);
      const b = document.getElementById('btn-tv-mode');
      if (b) b.classList.toggle('btn-amber', TV_MODE);
    }
    function toggleTvMode() {
      TV_MODE = !TV_MODE;
      localStorage.setItem('vm_tv_mode', TV_MODE ? '1' : '0');
      applyTvMode();
      toast(TV_MODE ? 'TV Režim zapnut (ovládání šipkami)' : 'Klasický režim');
    }

    function applyProfileUi(prof) {
      if (!prof) return;
      document.body.classList.toggle('kids-mode', Boolean(prof.kids_mode));
      const pDot = document.getElementById('prof-dot');
      const pName = document.getElementById('prof-name');
      const pMeta = document.getElementById('prof-meta');
      const bSub = document.getElementById('vm-brand-sub');
      if (pDot) {
        pDot.textContent = (prof.name || 'P')[0].toUpperCase();
        pDot.style.background = prof.avatar_c1 || '#38BDF8';
      }
      if (pName) pName.textContent = prof.name;
      if (pMeta) pMeta.textContent = prof.kids_mode ? `Dětský (${prof.max_rating}+)` : `${prof.role} (${prof.max_rating}+)`;
      if (bSub) bSub.textContent = prof.kids_mode ? 'Dětské bezpečné kino' : 'Cinema & TV Server';

      const canUpload = Boolean(prof.can_upload_media || prof.can_manage_family);
      const nSt = document.getElementById('nav-studio');
      const tSt = document.getElementById('top-studio-btn');
      if (nSt) nSt.style.display = canUpload ? 'flex' : 'none';
      if (tSt) tSt.style.display = canUpload ? 'inline-flex' : 'none';

      if (!prof.can_manage_family && (prof.bedtime_locked || prof.limit_reached)) {
        if (!VP.paused) vpClose();
        document.getElementById('lk-title').textContent = prof.bedtime_locked ? 'Aktivní večerka' : 'Denní limit vyčerpán';
        document.getElementById('lk-msg').textContent = prof.bedtime_reason || 'Dnešní čas sledování vypršel.';
        document.getElementById('vm-lock-ov').classList.add('open');
      } else {
        document.getElementById('vm-lock-ov').classList.remove('open');
      }
    }

    function isInWatchlist(key) {
      const wl = (LIB.collections || []).find(c => c.kind === 'watchlist');
      return wl ? (wl.items || []).includes(key) : false;
    }

    async function toggleWatchlist(key) {
      await fetch('/api/media/collection/toggle', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({ name:'Můj seznam', kind:'watchlist', item_key:key })
      });
      await loadAll();
      if (CUR_TAB === 'detail' && CUR_DETAIL) {
        if (CUR_DETAIL.kind === 'movie') openMovieDetail(CUR_DETAIL.key);
        else if (CUR_DETAIL.kind === 'tv') openSeriesDetail(CUR_DETAIL.key, CUR_SEASON_TAB);
      }
      toast('Můj seznam aktualizován');
    }

    // ==================== DATA LOADING ====================
    async function loadAll() {
      const [hRes, lRes] = await Promise.all([fetch('/api/media/home'), fetch('/api/media/library')]);
      HOME = await hRes.json();
      LIB = await lRes.json();
      applyProfileUi(HOME.active_profile || LIB.active_profile);
      renderActiveTab();
    }

    function openTab(tab) {
      CUR_TAB = tab;
      document.querySelectorAll('.vm-view').forEach(v => v.classList.toggle('active', v.id === 'view-' + tab));
      document.querySelectorAll('.vm-nav-btn').forEach(b => b.classList.toggle('active', b.id === 'nav-' + tab));
      renderActiveTab();
    }

    function renderActiveTab() {
      const q = (document.getElementById('vm-q')?.value || '').trim().toLowerCase();
      if (CUR_TAB === 'home') renderHome();
      else if (CUR_TAB === 'movies') renderMovies(q);
      else if (CUR_TAB === 'series') renderSeries(q);
      else if (CUR_TAB === 'music') renderMusic(q);
      else if (CUR_TAB === 'watchlist') renderWatchlist();
    }

    function onGlobalSearch(q) {
      if (CUR_TAB === 'home' && q.trim()) openTab('movies');
      else renderActiveTab();
    }

    // ==================== KARTY & DOMŮ ====================
    function posterHtml(item, badgeTxt, progObj) {
      const img = item.poster_url || item.cover_url || '';
      const pct = progObj && progObj.duration_sec > 10 ? Math.min(100, Math.round((progObj.position_sec / progObj.duration_sec) * 100)) : 0;
      const done = progObj && progObj.completed;
      return `<div class="vm-poster">
        ${img ? `<img src="${esc(img)}" loading="lazy" alt="${esc(item.title)}">`
              : `<div class="vm-poster-fallback"><span style="font-size:10px;color:var(--amber);font-weight:800;margin-bottom:4px;">${esc(item.kind==='tv'?'SERIÁL':'FILM')}</span><strong style="font-size:14px;line-height:1.25;">${esc(item.title)}</strong><span style="font-size:11px;color:var(--muted);margin-top:3px;">${esc(item.year||'')}</span></div>`}
        <div class="vm-play-ov"><div class="vm-play-circle">▶</div></div>
        ${badgeTxt ? `<span class="vm-top-badge">${esc(badgeTxt)}</span>` : ''}
        ${done ? `<span class="vm-watched-badge">✓</span>` : ''}
        ${pct > 0 && !done ? `<div class="vm-prog-bar"><div class="vm-prog-fill" style="width:${pct}%"></div></div>` : ''}
      </div>`;
    }

    function renderHome() {
      const el = document.getElementById('view-home');
      const hero = HOME.hero;
      const prof = HOME.active_profile || {};
      setBackdrop(hero ? (hero.backdrop_url || hero.poster_url) : '');

      let heroHtml = '';
      if (hero) {
        const bgImg = hero.backdrop_url || hero.poster_url || '';
        heroHtml = `<div class="vm-hero">
          ${bgImg ? `<div class="vm-hero-img" style="background-image:url('${esc(bgImg)}')"></div>` : ''}
          <div class="vm-hero-ov"></div>
          <div class="vm-hero-body">
            <div style="display:flex; gap:8px; align-items:center; flex-wrap:wrap;">
              <span class="pill amber">${prof.kids_mode ? 'DĚTSKÉ KINO' : (hero.kind==='movie'?'DOPORUČENÝ FILM':'SERIÁL')}</span>
              ${hero.rating ? `<span class="pill">★ ${hero.rating}</span>` : ''}
            </div>
            <h1 class="vm-hero-title">${esc(hero.title)}</h1>
            <p style="margin:0; color:var(--muted); font-size:14px; line-height:1.55; max-height:66px; overflow:hidden;">${esc(hero.subtitle || '')}</p>
          </div>
          <div style="position:relative; z-index:2; display:flex; gap:10px; flex-wrap:wrap;">
            ${hero.file_id ? `<button class="btn btn-amber vm-focusable" onclick="playFileById('${esc(hero.file_id)}')">▶ Přehrát</button>` : ''}
            <button class="btn vm-focusable" onclick="${hero.kind==='movie'?`openMovieDetail('${esc(hero.media_key)}')`:`openSeriesDetail('${esc(hero.media_key)}')`}">Detail & Epizody</button>
          </div>
        </div>`;
      } else {
        const canUp = prof.can_upload_media || prof.can_manage_family;
        heroHtml = `<div class="vm-hero"><div class="vm-hero-ov"></div><div class="vm-hero-body">
          <span class="pill amber">VAULTMEDIA</span>
          <h1 class="vm-hero-title">${prof.kids_mode ? 'Ahoj! Zatím tu nejsou žádné pohádky' : 'Knihovna je připravena'}</h1>
          <p style="margin:0; color:var(--muted);">${canUp ? 'Nahraj první filmy, seriály nebo alba přes Media Studio pro rodiče.' : 'Požádej rodiče o přidání filmů v Media Studiu.'}</p>
        </div>${canUp ? '<div style="position:relative;z-index:2;"><a class="btn btn-amber vm-focusable" href="/media/studio">Otevřít Media Studio →</a></div>' : ''}</div>`;
      }

      const cw = HOME.continue_watching || [];
      const upn = HOME.up_next || [];
      const movies = HOME.recent_movies || [];
      const series = HOME.recent_series || [];
      const albums = HOME.recent_albums || [];

      const cwHtml = cw.length ? `<div class="vm-sec-hd"><div class="vm-sec-title">Pokračovat ve sledování</div></div>
        <div class="vm-rail wide">${cw.map(c => {
          const pct = c.progress && c.progress.duration_sec ? Math.round((c.progress.position_sec/c.progress.duration_sec)*100) : 0;
          const img = c.backdrop_url || c.poster_url || '';
          return `<div class="vm-card vm-focusable" tabindex="0" onclick="playFileById('${esc(c.file_id)}')">
            <div class="vm-poster land">
              ${img ? `<img src="${esc(img)}">` : `<div class="vm-poster-fallback"><strong>${esc(c.title)}</strong></div>`}
              <div class="vm-play-ov"><div class="vm-play-circle">▶</div></div>
              <div class="vm-prog-bar"><div class="vm-prog-fill" style="width:${pct}%"></div></div>
            </div>
            <div><strong style="font-size:13px; display:block;">${esc(c.title)}</strong><span style="font-size:11.5px; color:var(--muted);">${esc(c.subtitle)}</span></div>
          </div>`;
        }).join('')}</div>` : '';

      const upnHtml = upn.length ? `<div class="vm-sec-hd"><div class="vm-sec-title">Další díly v pořadí</div></div>
        <div class="vm-rail">${upn.map(u => `<div class="vm-card vm-focusable" tabindex="0" onclick="playFileById('${esc(u.file_id)}')">
          ${posterHtml({title:u.title, poster_url:u.poster_url, kind:'tv'}, 'DALŠÍ')}
          <div><strong style="font-size:13px; display:block;">${esc(u.title)}</strong><span style="font-size:11.5px; color:var(--amber);">${esc(u.subtitle)}</span></div>
        </div>`).join('')}</div>` : '';

      const movHtml = movies.length ? `<div class="vm-sec-hd"><div class="vm-sec-title">Filmy</div><button class="btn btn-sm vm-focusable" onclick="openTab('movies')">Všechny (${movies.length}) →</button></div>
        <div class="vm-rail">${movies.map(m => `<div class="vm-card vm-focusable" tabindex="0" onclick="openMovieDetail('${esc(m.media_key)}')">
          ${posterHtml(m, (m.badges||[])[0] || (m.age_rating+'+'), m.progress)}
          <div><strong style="font-size:13px; display:block; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(m.title)}</strong><span style="font-size:11.5px; color:var(--muted);">${esc(m.year||'Film')}</span></div>
        </div>`).join('')}</div>` : '';

      const serHtml = series.length ? `<div class="vm-sec-hd"><div class="vm-sec-title">Seriály</div><button class="btn btn-sm vm-focusable" onclick="openTab('series')">Všechny (${series.length}) →</button></div>
        <div class="vm-rail">${series.map(s => `<div class="vm-card vm-focusable" tabindex="0" onclick="openSeriesDetail('${esc(s.media_key)}')">
          ${posterHtml(s, `${s.seasons_count} řad`)}
          <div><strong style="font-size:13px; display:block; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(s.title)}</strong><span style="font-size:11.5px; color:var(--muted);">${s.watched_count}/${s.episodes_count} dílů</span></div>
        </div>`).join('')}</div>` : '';

      const albHtml = albums.length ? `<div class="vm-sec-hd"><div class="vm-sec-title">Hi-Fi Hudební alba</div><button class="btn btn-sm vm-focusable" onclick="openTab('music')">Hudba →</button></div>
        <div class="vm-rail">${albums.map(a => `<div class="vm-card vm-focusable" tabindex="0" onclick="openAlbumDetail('${esc(a.media_key)}')">
          <div class="vm-poster sq">
            ${a.cover_url ? `<img src="${esc(a.cover_url)}">` : `<div class="vm-poster-fallback"><strong>${esc(a.title)}</strong></div>`}
            <div class="vm-play-ov"><div class="vm-play-circle">▶</div></div>
            <span class="vm-top-badge">${esc(a.codec)}</span>
          </div>
          <div><strong style="font-size:13px; display:block; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(a.title)}</strong><span style="font-size:11.5px; color:var(--muted);">${esc(a.artist)}</span></div>
        </div>`).join('')}</div>` : '';

      el.innerHTML = heroHtml + cwHtml + upnHtml + movHtml + serHtml + albHtml;
    }

    // ==================== FILMY, SERIÁLY, WATCHLIST ====================
    function renderMovies(q) {
      setBackdrop('');
      const el = document.getElementById('view-movies');
      const list = (LIB.movies || []).filter(m => !q || m.title.toLowerCase().includes(q) || m.filename.toLowerCase().includes(q) || (m.cast||[]).some(c=>c.name.toLowerCase().includes(q)));
      el.innerHTML = `<div class="vm-sec-hd" style="margin-top:0;"><h2 style="margin:0; font-size:22px;">Filmy (${list.length})</h2></div>
        <div class="vm-grid">${list.map(m => `<div class="vm-card vm-focusable" tabindex="0" onclick="openMovieDetail('${esc(m.media_key)}')">
          ${posterHtml(m, (m.badges||[])[0] || (m.age_rating+'+'), m.progress)}
          <div><strong style="font-size:13px; display:block; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(m.title)}</strong><span style="font-size:11.5px; color:var(--muted);">${esc(m.year||'')} ${(m.subtitles||[]).length?'• Titulky':''}</span></div>
        </div>`).join('') || '<div style="color:var(--muted);">Žádné filmy nenalezeny.</div>'}</div>`;
    }

    function renderSeries(q) {
      setBackdrop('');
      const el = document.getElementById('view-series');
      const list = (LIB.series || []).filter(s => !q || s.title.toLowerCase().includes(q));
      el.innerHTML = `<div class="vm-sec-hd" style="margin-top:0;"><h2 style="margin:0; font-size:22px;">Seriály (${list.length})</h2></div>
        <div class="vm-grid">${list.map(s => `<div class="vm-card vm-focusable" tabindex="0" onclick="openSeriesDetail('${esc(s.media_key)}')">
          ${posterHtml(s, `${s.seasons_count} řad`)}
          <div><strong style="font-size:13px; display:block; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(s.title)}</strong><span style="font-size:11.5px; color:var(--muted);">${s.episodes_count} epizod • ${s.watched_count} zhlédnuto</span></div>
        </div>`).join('') || '<div style="color:var(--muted);">Žádné seriály nenalezeny.</div>'}</div>`;
    }

    function renderWatchlist() {
      setBackdrop('');
      const el = document.getElementById('view-watchlist');
      const wl = (LIB.collections || []).find(c => c.kind === 'watchlist');
      const keys = wl ? (wl.items || []) : [];
      const items = [...(LIB.movies || []).filter(m => keys.includes(m.media_key)), ...(LIB.series || []).filter(s => keys.includes(s.media_key))];
      el.innerHTML = `<div class="vm-sec-hd" style="margin-top:0;"><h2 style="margin:0; font-size:22px;">Můj seznam (${items.length})</h2></div>
        <div class="vm-grid">${items.map(it => `<div class="vm-card vm-focusable" tabindex="0" onclick="${it.kind==='movie'?`openMovieDetail('${esc(it.media_key)}')`:`openSeriesDetail('${esc(it.media_key)}')`}">
          ${posterHtml(it, it.kind==='tv'?'SERIÁL':'FILM', it.progress)}
          <strong>${esc(it.title)}</strong>
        </div>`).join('') || '<div style="color:var(--muted);">Tvůj seznam je prázdný.</div>'}</div>`;
    }

    function castHtml(item) {
      const cast = item.cast || [];
      if (!cast.length) return '';
      return `<div class="vm-sec-hd"><div class="vm-sec-title">Obsazení</div></div>
        <div class="vm-cast-row">${cast.map(a => `<div class="vm-cast-card">
          ${a.photo ? `<img class="vm-cast-ava" src="${esc(a.photo)}" loading="lazy">` : `<div class="vm-cast-ava" style="display:grid;place-items:center;font-weight:900;font-size:22px;">${esc((a.name||'A')[0])}</div>`}
          <strong style="font-size:12px; display:block;">${esc(a.name)}</strong>
          <span style="font-size:10.5px; color:var(--muted);">${esc(a.role||'')}</span>
        </div>`).join('')}</div>`;
    }

    function openTrailer(url, title) {
      openVmModal(`<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;"><strong>Trailer: ${esc(title)}</strong><button class="btn btn-sm" onclick="closeVmModal()">Zavřít</button></div>
        <iframe src="${esc(url)}" style="width:100%;aspect-ratio:16/9;border:none;border-radius:12px;" allowfullscreen allow="autoplay"></iframe>`);
    }

    // ==================== DETAIL FILMU & SERIÁLU ====================
    function openMovieDetail(mediaKey) {
      const m = (LIB.movies || []).find(x => x.media_key === mediaKey);
      if (!m) return;
      CUR_DETAIL = { kind:'movie', key:mediaKey };
      document.querySelectorAll('.vm-view').forEach(v => v.classList.toggle('active', v.id === 'view-detail'));
      CUR_TAB = 'detail';
      setBackdrop(m.backdrop_url || m.poster_url);

      const pos = (m.progress && m.progress.position_sec) || 0;
      const inWl = isInWatchlist(m.media_key);
      const isWatched = m.progress && m.progress.completed;

      document.getElementById('view-detail').innerHTML = `
        <button class="btn btn-sm vm-focusable" style="margin-bottom:14px;" onclick="openTab('movies')">← Zpět na filmy</button>
        <div class="vm-detail-head">
          <div class="vm-poster">${m.poster_url ? `<img src="${esc(m.poster_url)}">` : `<div class="vm-poster-fallback"><strong>${esc(m.title)}</strong></div>`}</div>
          <div>
            <div style="display:flex; gap:7px; flex-wrap:wrap; margin-bottom:10px;">
              <span class="pill ok">${m.age_rating}+</span>
              ${m.year ? `<span class="pill">${m.year}</span>` : ''}
              ${m.rating ? `<span class="pill amber">★ ${m.rating}</span>` : ''}
              ${(m.genres||[]).map(g => `<span class="pill">${esc(g)}</span>`).join('')}
              ${(m.badges||[]).map(b => `<span class="pill cyan">${esc(b)}</span>`).join('')}
            </div>
            <h1 style="margin:0 0 8px; font-size:clamp(24px,3.2vw,40px); font-weight:900;">${esc(m.title)}</h1>
            ${m.director ? `<div style="font-size:12.5px;color:var(--amber);margin-bottom:10px;">Režie: <strong>${esc(m.director)}</strong></div>` : ''}
            <p style="margin:0 0 18px; color:var(--muted); line-height:1.62; max-width:700px;">${esc(m.overview || 'Připraveno ke spuštění v plné kvalitě.')}</p>
            <div style="display:flex; gap:9px; flex-wrap:wrap;">
              <button class="btn btn-amber vm-focusable" onclick="startVideoPlayer('${esc(m.file_id)}', false)">${pos>10 && !isWatched ? `▶ Pokračovat (${fmtSec(pos)})` : '▶ Přehrát film'}</button>
              ${pos>10 ? `<button class="btn vm-focusable" onclick="startVideoPlayer('${esc(m.file_id)}', true)">Od začátku</button>` : ''}
              ${m.trailer_url ? `<button class="btn vm-focusable" onclick="openTrailer('${esc(m.trailer_url)}','${esc(m.title)}')">Trailer</button>` : ''}
              <button class="btn vm-focusable" onclick="toggleWatchlist('${esc(m.media_key)}')">${inWl ? '✓ V seznamu' : '+ Můj seznam'}</button>
              <button class="btn vm-focusable" onclick="toggleWatched(['${esc(m.file_id)}'], ${!isWatched})">${isWatched ? '✓ Zhlédnuto' : 'Označit zhlédnuto'}</button>
            </div>
          </div>
        </div>
        ${castHtml(m)}
      `;
    }

    let CUR_SEASON_TAB = null;
    function openSeriesDetail(mediaKey, seasonKey) {
      const s = (LIB.series || []).find(x => x.media_key === mediaKey);
      if (!s) return;
      CUR_DETAIL = { kind:'tv', key:mediaKey };
      document.querySelectorAll('.vm-view').forEach(v => v.classList.toggle('active', v.id === 'view-detail'));
      CUR_TAB = 'detail';
      setBackdrop(s.backdrop_url || s.poster_url);

      const sKeys = Object.keys(s.seasons).sort((a,b) => Number(a) - Number(b));
      CUR_SEASON_TAB = seasonKey && s.seasons[seasonKey] ? seasonKey : sKeys[0];
      const eps = s.seasons[CUR_SEASON_TAB] || [];
      const allEpIds = eps.map(e => e.file_id);

      let nextEp = eps[0];
      for (const sk of sKeys) {
        const un = s.seasons[sk].find(e => !(e.progress && e.progress.completed));
        if (un) { nextEp = un; break; }
      }
      const inWl = isInWatchlist(s.media_key);

      document.getElementById('view-detail').innerHTML = `
        <button class="btn btn-sm vm-focusable" style="margin-bottom:14px;" onclick="openTab('series')">← Zpět na seriály</button>
        <div class="vm-detail-head">
          <div class="vm-poster">${s.poster_url ? `<img src="${esc(s.poster_url)}">` : `<div class="vm-poster-fallback"><strong>${esc(s.title)}</strong></div>`}</div>
          <div>
            <div style="display:flex; gap:7px; flex-wrap:wrap; margin-bottom:10px;">
              <span class="pill ok">${s.age_rating}+</span>
              <span class="pill amber">${s.seasons_count} řad • ${s.episodes_count} epizod</span>
              ${s.rating ? `<span class="pill">★ ${s.rating}</span>` : ''}
              ${(s.genres||[]).map(g => `<span class="pill">${esc(g)}</span>`).join('')}
            </div>
            <h1 style="margin:0 0 8px; font-size:clamp(24px,3.2vw,40px); font-weight:900;">${esc(s.title)}</h1>
            <p style="margin:0 0 18px; color:var(--muted); line-height:1.62; max-width:700px;">${esc(s.overview || 'Seriál připravený ke sledování.')}</p>
            <div style="display:flex; gap:9px; flex-wrap:wrap;">
              ${nextEp ? `<button class="btn btn-amber vm-focusable" onclick="startVideoPlayer('${esc(nextEp.file_id)}', false)">▶ Přehrát S${String(nextEp.season).padStart(2,'0')}E${String(nextEp.episode).padStart(2,'0')}</button>` : ''}
              ${s.trailer_url ? `<button class="btn vm-focusable" onclick="openTrailer('${esc(s.trailer_url)}','${esc(s.title)}')">Trailer</button>` : ''}
              <button class="btn vm-focusable" onclick="toggleWatchlist('${esc(s.media_key)}')">${inWl ? '✓ V seznamu' : '+ Můj seznam'}</button>
            </div>
          </div>
        </div>

        ${castHtml(s)}

        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:14px;">
          <div style="display:flex; gap:7px; flex-wrap:wrap;">
            ${sKeys.map(sk => `<button class="btn btn-sm vm-focusable ${sk===CUR_SEASON_TAB?'btn-amber':''}" onclick="openSeriesDetail('${esc(s.media_key)}', '${esc(sk)}')">Série ${esc(sk)} (${s.seasons[sk].length})</button>`).join('')}
          </div>
          <button class="btn btn-sm vm-focusable" onclick="toggleWatched(${JSON.stringify(allEpIds)}, true)">Označit sérii S${esc(CUR_SEASON_TAB)} za zhlédnutou</button>
        </div>

        <div>
          ${eps.map(ep => {
            const done = ep.progress && ep.progress.completed;
            const pos = (ep.progress && ep.progress.position_sec) || 0;
            const dur = (ep.progress && ep.progress.duration_sec) || 0;
            const pct = dur > 10 ? Math.min(100, Math.round((pos/dur)*100)) : 0;
            return `<div class="vm-ep-row">
              <div class="mono" style="font-size:16px; font-weight:800; color:var(--amber); text-align:center;">E${String(ep.episode).padStart(2,'0')}</div>
              <div style="min-width:0; cursor:pointer;" onclick="startVideoPlayer('${esc(ep.file_id)}', false)">
                <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
                  <strong style="font-size:14.5px;">${esc(ep.title)}</strong>
                  ${(ep.badges||[]).map(b => `<span class="pill">${esc(b)}</span>`).join('')}
                  ${(ep.subtitles||[]).length ? `<span class="pill ok">Titulky</span>` : ''}
                  ${done ? `<span class="pill ok">✓ Zhlédnuto</span>` : ''}
                </div>
                ${pct > 0 && !done ? `<div style="height:3px;width:160px;background:rgba(255,255,255,0.12);border-radius:99px;margin-top:6px;"><div style="height:100%;width:${pct}%;background:var(--amber);"></div></div>` : ''}
              </div>
              <div style="display:flex; gap:6px; flex-wrap:wrap;">
                <button class="btn btn-sm btn-amber vm-focusable" onclick="startVideoPlayer('${esc(ep.file_id)}', false)">▶ Přehrát</button>
                <button class="btn btn-sm vm-focusable" onclick="toggleWatched(['${esc(ep.file_id)}'], ${!done})">${done ? 'Nezhlédnuto' : '✓'}</button>
              </div>
            </div>`;
          }).join('')}
        </div>
      `;
    }

    async function toggleWatched(fileIds, watched) {
      await fetch('/api/media/watched', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({ file_ids:fileIds, watched }) });
      await loadAll();
      if (CUR_TAB === 'detail' && CUR_DETAIL) {
        if (CUR_DETAIL.kind === 'movie') openMovieDetail(CUR_DETAIL.key);
        else if (CUR_DETAIL.kind === 'tv') openSeriesDetail(CUR_DETAIL.key, CUR_SEASON_TAB);
      }
      toast(watched ? 'Označeno jako zhlédnuto' : 'Zhlédnutí zrušeno');
    }

    // ==================== VLASTNÍ KINO VIDEO PŘEHRÁVAČ ====================
    const VP = document.getElementById('vm-video');
    let VP_CUR_ITEM = null, VP_EP_QUEUE = [], VP_EP_IDX = -1, VP_SUB_OFFSET = 0.0, VP_CUR_SUB_ID = '';
    let VP_SAVE_TICK = 0, VP_OSD_TIMER = null, VP_UPNEXT_TIMER = null, VP_UPNEXT_CANCELLED = false;
    let VP_SLEEP_TIMER = null;

    function findVideoEntry(fileId) {
      for (const m of (LIB.movies || [])) {
        if (m.file_id === fileId) return { item: m, title: m.title, sub: String(m.year || 'Film'), queue: [], idx: -1 };
      }
      for (const s of (LIB.series || [])) {
        const flat = [];
        Object.keys(s.seasons).sort((a,b) => Number(a)-Number(b)).forEach(sk => flat.push(...s.seasons[sk]));
        const idx = flat.findIndex(e => e.file_id === fileId);
        if (idx >= 0) {
          const ep = flat[idx];
          return { item: ep, title: `${s.title} • S${String(ep.season).padStart(2,'0')}E${String(ep.episode).padStart(2,'0')}`, sub: ep.title, queue: flat, idx };
        }
      }
      return null;
    }

    function startVideoPlayer(fileId, fromStart) {
      const found = findVideoEntry(fileId);
      if (!found) return;
      if (!AUDIO_EL.paused) AUDIO_EL.pause();

      VP_CUR_ITEM = found.item;
      VP_EP_QUEUE = found.queue;
      VP_EP_IDX = found.idx;
      VP_SUB_OFFSET = 0.0;
      VP_UPNEXT_CANCELLED = false;
      clearInterval(VP_UPNEXT_TIMER);
      document.getElementById('vm-upnext').style.display = 'none';
      document.getElementById('vm-skip-intro').style.display = 'none';
      document.getElementById('vp-sub-off').textContent = '0.0s';
      document.getElementById('vp-title').textContent = found.title;
      document.getElementById('vp-sub').textContent = found.sub;

      const hasNext = VP_EP_QUEUE.length > 0 && VP_EP_IDX >= 0 && VP_EP_IDX + 1 < VP_EP_QUEUE.length;
      document.getElementById('vp-next-btn').style.display = hasNext ? 'inline-flex' : 'none';

      const subs = found.item.subtitles || [];
      const subSel = document.getElementById('vp-sub-sel');
      subSel.innerHTML = '<option value="">Titulky: Vypnuto</option>' + subs.map(s => `<option value="${esc(s.id)}">${esc(s.label)} (${esc(s.name)})</option>`).join('');

      VP.innerHTML = '';
      VP.src = found.item.stream_url;
      if (subs.length) { subSel.value = subs[0].id; vpSelectSub(subs[0].id); }
      else VP_CUR_SUB_ID = '';

      VP.onloadedmetadata = () => {
        const pos = (!fromStart && found.item.progress && found.item.progress.position_sec) || 0;
        if (pos > 5 && pos < (VP.duration - 12)) {
          VP.currentTime = pos;
          toast('Pokračuji od ' + fmtSec(pos));
        }
        VP.play().catch(() => {});
      };

      document.getElementById('vm-player').classList.add('open');
      osdWake();
    }

    function vpSelectSub(subId) {
      VP_CUR_SUB_ID = subId;
      Array.from(VP.querySelectorAll('track')).forEach(t => t.remove());
      if (!subId) return;
      const tr = document.createElement('track');
      tr.kind = 'subtitles'; tr.label = 'Titulky'; tr.srclang = 'cs';
      tr.src = `/api/media/subtitles/${encodeURIComponent(subId)}.vtt?offset=${VP_SUB_OFFSET.toFixed(1)}`;
      tr.default = true;
      VP.appendChild(tr);
      if (VP.textTracks && VP.textTracks[0]) VP.textTracks[0].mode = 'showing';
    }
    function vpShiftSub(delta) {
      VP_SUB_OFFSET = Math.round((VP_SUB_OFFSET + delta) * 10) / 10;
      document.getElementById('vp-sub-off').textContent = (VP_SUB_OFFSET > 0 ? '+' : '') + VP_SUB_OFFSET.toFixed(1) + 's';
      if (VP_CUR_SUB_ID) vpSelectSub(VP_CUR_SUB_ID);
    }
    function vpSubSize(px) {
      document.getElementById('vm-cue-style').textContent = `video::cue { background:rgba(5,7,12,0.8); color:#F8FAFC; font-family:Inter,sans-serif; font-size:${px}px; line-height:1.4; text-shadow:0 2px 6px rgba(0,0,0,0.95); }`;
    }
    function vpSetSleep(mins) {
      clearTimeout(VP_SLEEP_TIMER);
      const m = Number(mins || 0);
      if (m > 0) {
        VP_SLEEP_TIMER = setTimeout(() => { vpClose(); toast('Časovač spánku vypnul přehrávání'); }, m * 60000);
        toast(`Přehrávání se vypne za ${m} min`);
      }
    }
    function vpSkipIntro() {
      if (VP_CUR_ITEM && VP_CUR_ITEM.intro_end > 0) {
        VP.currentTime = VP_CUR_ITEM.intro_end;
        document.getElementById('vm-skip-intro').style.display = 'none';
      }
    }

    function vpToggle() { if (VP.paused) VP.play().catch(()=>{}); else VP.pause(); }
    function vpSkip(sec) { VP.currentTime = Math.max(0, Math.min(VP.duration||0, VP.currentTime + sec)); osdWake(); }
    function vpSeek(val) { if (VP.duration) VP.currentTime = (Number(val)/1000) * VP.duration; }
    function vpSetVol(v) { VP.volume = Number(v); VP.muted = (VP.volume === 0); }
    function vpToggleMute() { VP.muted = !VP.muted; document.getElementById('vp-mute-btn').textContent = VP.muted ? 'Ztlumeno' : 'Zvuk'; }
    function vpSetSpeed(r) { VP.playbackRate = Number(r); }
    function vpPip() { if (document.pictureInPictureEnabled) { if (document.pictureInPictureElement) document.exitPictureInPicture(); else VP.requestPictureInPicture().catch(()=>{}); } }
    function vpFullscreen() {
      const p = document.getElementById('vm-player');
      if (!document.fullscreenElement) p.requestFullscreen().catch(()=>{});
      else document.exitFullscreen();
    }

    function vpSaveProgress(force) {
      if (!VP_CUR_ITEM || !VP.duration) return;
      const now = Date.now();
      if (!force && now - VP_SAVE_TICK < 7000) return;
      VP_SAVE_TICK = now;
      fetch('/api/media/progress', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({ file_id: VP_CUR_ITEM.file_id, position: VP.currentTime, duration: VP.duration })
      }).catch(()=>{});
    }

    function vpClose() {
      vpSaveProgress(true);
      VP.pause(); VP.src = '';
      clearInterval(VP_UPNEXT_TIMER); clearTimeout(VP_SLEEP_TIMER);
      document.getElementById('vm-upnext').style.display = 'none';
      document.getElementById('vm-skip-intro').style.display = 'none';
      document.getElementById('vm-player').classList.remove('open');
      if (document.fullscreenElement) document.exitFullscreen().catch(()=>{});
      loadAll();
    }

    function vpPlayNextEp() {
      if (VP_EP_IDX >= 0 && VP_EP_IDX + 1 < VP_EP_QUEUE.length) startVideoPlayer(VP_EP_QUEUE[VP_EP_IDX + 1].file_id, true);
    }
    function vpCancelNext() { VP_UPNEXT_CANCELLED = true; clearInterval(VP_UPNEXT_TIMER); document.getElementById('vm-upnext').style.display = 'none'; }

    VP.addEventListener('play', () => { document.getElementById('vp-big-btn').textContent = '❚❚'; document.getElementById('vp-play-sm').textContent = 'Pauza'; osdWake(); });
    VP.addEventListener('pause', () => { document.getElementById('vp-big-btn').textContent = '▶'; document.getElementById('vp-play-sm').textContent = 'Přehrát'; vpSaveProgress(true); osdWake(); });
    VP.addEventListener('timeupdate', () => {
      document.getElementById('vp-t-cur').textContent = fmtSec(VP.currentTime);
      document.getElementById('vp-t-dur').textContent = fmtSec(VP.duration);
      if (VP.duration) document.getElementById('vp-seek').value = Math.round((VP.currentTime / VP.duration) * 1000);
      vpSaveProgress(false);

      // Skip Intro tlačítko
      const skBtn = document.getElementById('vm-skip-intro');
      if (VP_CUR_ITEM && VP_CUR_ITEM.intro_end > VP_CUR_ITEM.intro_start && VP.currentTime >= VP_CUR_ITEM.intro_start && VP.currentTime < VP_CUR_ITEM.intro_end) {
        skBtn.style.display = 'block';
      } else {
        skBtn.style.display = 'none';
      }

      // Auto-Play další díl
      if (VP.duration > 30 && !VP_UPNEXT_CANCELLED && VP_EP_IDX >= 0 && VP_EP_IDX + 1 < VP_EP_QUEUE.length) {
        const rem = VP.duration - VP.currentTime;
        const box = document.getElementById('vm-upnext');
        if (rem <= 10 && rem > 0 && box.style.display !== 'block') {
          const nxt = VP_EP_QUEUE[VP_EP_IDX + 1];
          document.getElementById('upn-title').textContent = `S${String(nxt.season).padStart(2,'0')}E${String(nxt.episode).padStart(2,'0')} • ${nxt.title}`;
          let sec = Math.max(2, Math.round(rem));
          document.getElementById('upn-sec').textContent = sec;
          box.style.display = 'block';
          clearInterval(VP_UPNEXT_TIMER);
          VP_UPNEXT_TIMER = setInterval(() => {
            sec--;
            document.getElementById('upn-sec').textContent = Math.max(0, sec);
            if (sec <= 0) { clearInterval(VP_UPNEXT_TIMER); vpPlayNextEp(); }
          }, 1000);
        }
      }
    });
    VP.addEventListener('ended', () => {
      vpSaveProgress(true);
      if (!VP_UPNEXT_CANCELLED && VP_EP_IDX >= 0 && VP_EP_IDX + 1 < VP_EP_QUEUE.length) vpPlayNextEp();
    });

    function osdWake() {
      const osd = document.getElementById('vm-osd'), wrap = document.getElementById('vm-player');
      osd.classList.remove('hidden'); wrap.classList.remove('hide-cursor');
      clearTimeout(VP_OSD_TIMER);
      if (!VP.paused) VP_OSD_TIMER = setTimeout(() => { osd.classList.add('hidden'); wrap.classList.add('hide-cursor'); }, 2800);
    }

    // ==================== HI-FI HUDBA & 10-BAND EKVALIZÉR ====================
    let MUSIC_SUB = 'albums';
    const AUDIO_EL = new Audio(); AUDIO_EL.crossOrigin = 'anonymous';
    let AP_QUEUE = [], AP_IDX = 0, AP_SHUF = false, AP_REP = false;
    let EQ_CTX = null, EQ_FILTERS = [], EQ_ANALYSER = null, EQ_GAINS = [0,0,0,0,0,0,0,0,0,0], LRC_LINES = [];
    const EQ_BANDS = [32, 64, 125, 250, 500, 1000, 2000, 4000, 8000, 16000];
    const EQ_PRESETS = { flat:[0,0,0,0,0,0,0,0,0,0], warm:[3,2,1,0,0,0,1,2,2,1], bass:[6,5,4,2,0,0,0,1,1,0], vocal:[-2,-1,0,2,4,4,3,1,0,-1], club:[5,4,2,0,-1,1,3,4,4,3] };

    function initAudioGraph() {
      if (EQ_CTX || !window.AudioContext) return;
      try {
        EQ_CTX = new (window.AudioContext || window.webkitAudioContext)();
        let prev = EQ_CTX.createMediaElementSource(AUDIO_EL);
        EQ_FILTERS = EQ_BANDS.map((freq, idx) => {
          const f = EQ_CTX.createBiquadFilter();
          f.type = idx===0?'lowshelf':(idx===EQ_BANDS.length-1?'highshelf':'peaking');
          f.frequency.value = freq; f.Q.value = 1.4; f.gain.value = EQ_GAINS[idx];
          prev.connect(f); prev = f; return f;
        });
        EQ_ANALYSER = EQ_CTX.createAnalyser(); EQ_ANALYSER.fftSize = 128;
        prev.connect(EQ_ANALYSER); EQ_ANALYSER.connect(EQ_CTX.destination);
        drawVizLoop();
      } catch (e) {}
    }
    function drawVizLoop() {
      const cv = document.getElementById('np-viz'); if (!cv || !EQ_ANALYSER) return;
      const ctx = cv.getContext('2d'), data = new Uint8Array(EQ_ANALYSER.frequencyBinCount);
      function frame() {
        requestAnimationFrame(frame);
        EQ_ANALYSER.getByteFrequencyData(data);
        ctx.clearRect(0,0,cv.width,cv.height);
        const bw = cv.width / data.length;
        for (let i=0;i<data.length;i++) {
          const h = (data[i]/255)*cv.height;
          ctx.fillStyle = i%2===0?'#38BDF8':'#E5A00D';
          ctx.fillRect(i*bw, cv.height-h, bw-2, h);
        }
      }
      frame();
    }
    function renderEqSliders() {
      const box = document.getElementById('np-eq-grid'); if (!box) return;
      box.innerHTML = EQ_BANDS.map((f, i) => `<div class="vm-eq-col"><input type="range" min="-12" max="12" step="1" value="${EQ_GAINS[i]}" oninput="setEqBand(${i},this.value)"><span class="mono" style="font-size:10px;color:var(--muted);">${f>=1000?(f/1000)+'k':f}</span></div>`).join('');
    }
    function setEqBand(i, val) { EQ_GAINS[i] = Number(val); if (EQ_FILTERS[i]) EQ_FILTERS[i].gain.value = EQ_GAINS[i]; }
    function eqPreset(name) { const p = EQ_PRESETS[name]; if (!p) return; EQ_GAINS=[...p]; EQ_FILTERS.forEach((f,i)=>{f.gain.value=EQ_GAINS[i];}); renderEqSliders(); toast('EQ: '+name); }

    function renderMusic(q) {
      setBackdrop('');
      const el = document.getElementById('view-music');
      const albums = (LIB.albums || []).filter(a => !q || a.title.toLowerCase().includes(q) || a.artist.toLowerCase().includes(q));
      const tracks = (LIB.tracks || []).filter(t => !q || t.title.toLowerCase().includes(q) || t.artist.toLowerCase().includes(q) || t.album.toLowerCase().includes(q));
      el.innerHTML = `
        <div class="vm-sec-hd" style="margin-top:0;">
          <h2 style="margin:0; font-size:22px;">Hi-Fi Hudba</h2>
          <div style="display:flex; gap:7px;">
            <button class="btn btn-sm vm-focusable ${MUSIC_SUB==='albums'?'btn-cyan':''}" onclick="MUSIC_SUB='albums';renderMusic('${esc(q)}')">Alba (${albums.length})</button>
            <button class="btn btn-sm vm-focusable ${MUSIC_SUB==='tracks'?'btn-cyan':''}" onclick="MUSIC_SUB='tracks';renderMusic('${esc(q)}')">Skladby (${tracks.length})</button>
          </div>
        </div>
        ${MUSIC_SUB === 'albums'
          ? `<div class="vm-grid albums">${albums.map(a => `<div class="vm-card vm-focusable" tabindex="0" onclick="openAlbumDetail('${esc(a.media_key)}')">
              <div class="vm-poster sq">${a.cover_url ? `<img src="${esc(a.cover_url)}">` : `<div class="vm-poster-fallback"><strong>${esc(a.title)}</strong></div>`}<div class="vm-play-ov"><div class="vm-play-circle">▶</div></div><span class="vm-top-badge">${esc(a.codec)}</span></div>
              <div><strong style="font-size:13px; display:block; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(a.title)}</strong><span style="font-size:11.5px; color:var(--muted);">${esc(a.artist)} • ${a.tracks_count} skladeb</span></div>
            </div>`).join('') || '<div style="color:var(--muted);">Žádná hudební alba.</div>'}</div>`
          : `<div>${tracks.map((t, idx) => `<div class="vm-ep-row vm-focusable" tabindex="0" onclick="playTrackQueue(${idx})">
              <div class="mono" style="color:var(--cyan); text-align:center;">${t.track_no || (idx+1)}</div>
              <div><strong>${esc(t.title)}</strong><div style="font-size:11.5px;color:var(--muted);">${esc(t.artist)} • ${esc(t.album)}</div></div>
              <span class="pill cyan">${esc(t.codec)}</span>
            </div>`).join('') || '<div style="color:var(--muted);">Žádné skladby.</div>'}</div>`
        }`;
    }

    function openAlbumDetail(albumKey) {
      const a = (LIB.albums || []).find(x => x.media_key === albumKey); if (!a) return;
      CUR_DETAIL = { kind:'album', key:albumKey };
      document.querySelectorAll('.vm-view').forEach(v => v.classList.toggle('active', v.id === 'view-detail'));
      CUR_TAB = 'detail'; setBackdrop(a.cover_url);
      window._ALB_TRACKS = a.tracks;
      document.getElementById('view-detail').innerHTML = `
        <button class="btn btn-sm vm-focusable" style="margin-bottom:14px;" onclick="openTab('music')">← Zpět na hudbu</button>
        <div class="vm-detail-head" style="grid-template-columns:210px 1fr;">
          <div class="vm-poster sq">${a.cover_url ? `<img src="${esc(a.cover_url)}">` : `<div class="vm-poster-fallback"><strong>${esc(a.title)}</strong></div>`}</div>
          <div>
            <span class="pill cyan">${esc(a.codec)} HI-FI ALBUM</span>
            <h1 style="margin:10px 0 6px; font-size:clamp(24px,3vw,36px); font-weight:900;">${esc(a.title)}</h1>
            <div style="font-size:15px; color:var(--muted); margin-bottom:18px;">${esc(a.artist)} • ${a.tracks_count} skladeb</div>
            <button class="btn btn-amber vm-focusable" onclick="playAlbumList(0)">▶ Přehrát celé album</button>
          </div>
        </div>
        <div>${a.tracks.map((t, i) => `<div class="vm-ep-row vm-focusable" tabindex="0" style="cursor:pointer;" onclick="playAlbumList(${i})">
          <div class="mono" style="color:var(--cyan); text-align:center;">${t.track_no || (i+1)}</div>
          <div><strong>${esc(t.title)}</strong><div style="font-size:11.5px; color:var(--muted);">${esc(t.artist)}</div></div>
          <span class="pill">${fmtBytes(t.size_bytes)}</span>
        </div>`).join('')}</div>`;
    }

    function playAlbumList(i) { AP_QUEUE = window._ALB_TRACKS || []; apPlayAt(i); }
    function playTrackQueue(i) { AP_QUEUE = LIB.tracks || []; apPlayAt(i); }

    async function apPlayAt(idx) {
      const tr = AP_QUEUE[idx]; if (!tr) return;
      AP_IDX = idx; initAudioGraph();
      if (EQ_CTX && EQ_CTX.state === 'suspended') EQ_CTX.resume();
      AUDIO_EL.src = tr.stream_url; AUDIO_EL.play().catch(()=>{});
      document.getElementById('vm-music-bar').classList.add('show');
      document.getElementById('mb-title').textContent = tr.title;
      document.getElementById('mb-artist').textContent = `${tr.artist} • ${tr.album}`;
      document.getElementById('mb-play').textContent = '❚❚';
      document.getElementById('np-title').textContent = tr.title;
      document.getElementById('np-sub').textContent = `${tr.artist} • ${tr.album} (${tr.codec})`;

      const cImg=document.getElementById('mb-cover'), cFb=document.getElementById('mb-cover-fb'), nImg=document.getElementById('np-img'), nFb=document.getElementById('np-img-fb');
      if (tr.cover_url) { cImg.src=tr.cover_url; cImg.style.display='block'; cFb.style.display='none'; nImg.src=tr.cover_url; nImg.style.display='block'; nFb.style.display='none'; }
      else { cImg.style.display='none'; cFb.style.display='grid'; nImg.style.display='none'; nFb.style.display='grid'; }

      LRC_LINES = [];
      const lyrBox = document.getElementById('np-lyrics');
      if (tr.lrc_url) {
        try {
          const ld = await (await fetch(tr.lrc_url)).json(); LRC_LINES = ld.lines || [];
          lyrBox.innerHTML = LRC_LINES.length ? LRC_LINES.map((l, i) => `<div id="lrc-${i}">${esc(l.text||'♪')}</div>`).join('') : `<pre style="white-space:pre-wrap;margin:0;">${esc(ld.raw||'')}</pre>`;
        } catch(e) { lyrBox.textContent = 'Text písně nedostupný.'; }
      } else lyrBox.textContent = 'Nahraj .lrc soubor do složky alba pro synchronní texty.';
    }
    function apToggle() { if (AUDIO_EL.paused) { AUDIO_EL.play().catch(()=>{}); document.getElementById('mb-play').textContent='❚❚'; } else { AUDIO_EL.pause(); document.getElementById('mb-play').textContent='▶'; } }
    function apPrev() { if (AP_QUEUE.length) apPlayAt((AP_IDX-1+AP_QUEUE.length)%AP_QUEUE.length); }
    function apNext() { if (!AP_QUEUE.length) return; apPlayAt(AP_SHUF ? Math.floor(Math.random()*AP_QUEUE.length) : (AP_IDX+1)%AP_QUEUE.length); }
    function apSeek(val) { if (AUDIO_EL.duration) AUDIO_EL.currentTime = (Number(val)/1000)*AUDIO_EL.duration; }
    function apToggleShuffle() { AP_SHUF = !AP_SHUF; document.getElementById('mb-shuf').classList.toggle('btn-cyan', AP_SHUF); }
    function apToggleRepeat() { AP_REP = !AP_REP; document.getElementById('mb-rep').classList.toggle('btn-cyan', AP_REP); }
    AUDIO_EL.addEventListener('timeupdate', () => {
      document.getElementById('mb-cur').textContent = fmtSec(AUDIO_EL.currentTime);
      document.getElementById('mb-dur').textContent = fmtSec(AUDIO_EL.duration);
      if (AUDIO_EL.duration) document.getElementById('mb-seek').value = Math.round((AUDIO_EL.currentTime/AUDIO_EL.duration)*1000);
      if (LRC_LINES.length) {
        let act = -1;
        for (let i=0; i<LRC_LINES.length; i++) if (AUDIO_EL.currentTime >= LRC_LINES[i].time) act = i;
        LRC_LINES.forEach((_, i) => { const r=document.getElementById('lrc-'+i); if(r){ r.style.color=i===act?'var(--amber)':'var(--muted)'; r.style.fontWeight=i===act?'800':'400'; } });
      }
    });
    AUDIO_EL.addEventListener('ended', () => { if (AP_REP) { AUDIO_EL.currentTime=0; AUDIO_EL.play().catch(()=>{}); } else apNext(); });
    function openNowPlaying() { renderEqSliders(); document.getElementById('vm-np').classList.add('open'); }
    function closeNowPlaying() { document.getElementById('vm-np').classList.remove('open'); }

    // ==================== TV DÁLKOVÝ OVLADAČ: PROSTOROVÝ D-PAD + GAMEPAD ====================
    function moveSpatialFocus(dir) {
      const cands = Array.from(document.querySelectorAll('.vm-focusable, .btn, .vm-nav-btn')).filter(el => {
        const r = el.getBoundingClientRect();
        return r.width > 0 && r.height > 0 && el.offsetParent !== null;
      });
      if (!cands.length) return;
      const cur = document.activeElement;
      if (!cur || !cands.includes(cur)) { cands[0].focus(); cands[0].scrollIntoView({ block:'nearest', inline:'nearest', behavior:'smooth' }); return; }
      const cr = cur.getBoundingClientRect();
      const cx = cr.left + cr.width / 2, cy = cr.top + cr.height / 2;

      let best = null, bestScore = Infinity;
      for (const el of cands) {
        if (el === cur) continue;
        const r = el.getBoundingClientRect();
        const ex = r.left + r.width / 2, ey = r.top + r.height / 2;
        const dx = ex - cx, dy = ey - cy;
        if (dir === 'right' && dx <= 12) continue;
        if (dir === 'left' && dx >= -12) continue;
        if (dir === 'down' && dy <= 12) continue;
        if (dir === 'up' && dy >= -12) continue;
        const primary = (dir === 'left' || dir === 'right') ? Math.abs(dx) : Math.abs(dy);
        const cross = (dir === 'left' || dir === 'right') ? Math.abs(dy) : Math.abs(dx);
        const score = primary + cross * 2.4;
        if (score < bestScore) { bestScore = score; best = el; }
      }
      if (best) {
        best.focus();
        best.scrollIntoView({ block:'nearest', inline:'nearest', behavior:'smooth' });
      }
    }

    function handleBackAction() {
      if (document.getElementById('vm-modal-bg').classList.contains('open')) { closeVmModal(); return; }
      if (document.getElementById('vm-np').classList.contains('open')) { closeNowPlaying(); return; }
      if (document.getElementById('vm-player').classList.contains('open')) { vpClose(); return; }
      if (CUR_TAB === 'detail') { openTab('home'); return; }
    }

    document.addEventListener('keydown', (e) => {
      if (document.activeElement && document.activeElement.tagName === 'INPUT' && document.activeElement.type !== 'range') {
        if (e.key === 'Escape') document.activeElement.blur();
        return;
      }

      // Hardwarová tlačítka TV ovladačů
      if (e.key === 'MediaPlayPause') { e.preventDefault(); if (document.getElementById('vm-player').classList.contains('open')) vpToggle(); else apToggle(); return; }
      if (e.key === 'MediaTrackNext') { e.preventDefault(); if (document.getElementById('vm-player').classList.contains('open')) vpPlayNextEp(); else apNext(); return; }
      if (e.key === 'MediaTrackPrevious') { e.preventDefault(); apPrev(); return; }

      if (document.getElementById('vm-player').classList.contains('open')) {
        osdWake();
        if (e.code === 'Space') { e.preventDefault(); vpToggle(); }
        else if (e.key === 'ArrowLeft') { e.preventDefault(); vpSkip(-10); }
        else if (e.key === 'ArrowRight') { e.preventDefault(); vpSkip(10); }
        else if (e.key.toLowerCase() === 's') { e.preventDefault(); vpSkipIntro(); }
        else if (e.key.toLowerCase() === 'f') { e.preventDefault(); vpFullscreen(); }
        else if (e.key.toLowerCase() === 'm') { e.preventDefault(); vpToggleMute(); }
        else if (e.key.toLowerCase() === 'n') { e.preventDefault(); vpPlayNextEp(); }
        else if (e.key === 'Escape' || e.key === 'Backspace') { e.preventDefault(); vpClose(); }
        return;
      }

      if (e.key === 'ArrowRight') { e.preventDefault(); moveSpatialFocus('right'); }
      else if (e.key === 'ArrowLeft') { e.preventDefault(); moveSpatialFocus('left'); }
      else if (e.key === 'ArrowDown') { e.preventDefault(); moveSpatialFocus('down'); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); moveSpatialFocus('up'); }
      else if (e.key === 'Enter' && document.activeElement && document.activeElement.classList.contains('vm-card')) { e.preventDefault(); document.activeElement.click(); }
      else if (e.key === 'Escape' || e.key === 'Backspace') { e.preventDefault(); handleBackAction(); }
      else if (e.key.toLowerCase() === 't') { toggleTvMode(); }
    });

    // Gamepad API pro TV ovladače / herní ovladače
    let GP_LAST = 0;
    setInterval(() => {
      const gps = navigator.getGamepads ? navigator.getGamepads() : [];
      const gp = gps && gps[0];
      if (!gp || Date.now() - GP_LAST < 210) return;
      const b = gp.buttons;
      if (b[12]?.pressed) { GP_LAST = Date.now(); moveSpatialFocus('up'); }
      else if (b[13]?.pressed) { GP_LAST = Date.now(); moveSpatialFocus('down'); }
      else if (b[14]?.pressed) { GP_LAST = Date.now(); moveSpatialFocus('left'); }
      else if (b[15]?.pressed) { GP_LAST = Date.now(); moveSpatialFocus('right'); }
      else if (b[0]?.pressed) { GP_LAST = Date.now(); if (document.activeElement) document.activeElement.click(); }
      else if (b[1]?.pressed) { GP_LAST = Date.now(); handleBackAction(); }
    }, 90);

    // Hlídač denního limitu & večerky (každých 60 s při sledování)
    setInterval(async () => {
      if (!VP.paused && document.getElementById('vm-player').classList.contains('open')) {
        try {
          const d = await (await fetch('/api/family/usage/ping', { method:'POST' })).json();
          if ((d.limit_reached || d.bedtime_locked) && HOME.active_profile && !HOME.active_profile.can_manage_family) {
            vpClose();
            loadAll();
          }
        } catch (e) {}
      }
    }, 60000);

    function playFileById(fid) { startVideoPlayer(fid, false); }

    applyTvMode();
    loadAll();
  </script>
</body>
</html>
"""
