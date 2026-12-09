import os
import json
import html
import urllib.request
import urllib.parse
from typing import Dict, Any, List
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

try:
    from app.pc_bridge import PC_AGENTS
except Exception:
    PC_AGENTS = {}

OMNI_TV_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <link rel="manifest" href="/manifest.json">
  <title>__INSTANCE__ — VaultGrid TV & Cinema</title>
  <style>
    :root {
      --bg: #030712;
      --card: rgba(15, 23, 42, 0.75);
      --card-focus: rgba(56, 189, 248, 0.25);
      --border: rgba(255, 255, 255, 0.12);
      --accent: __ACCENT__;
      --text: #f8fafc;
      --muted: #94a3b8;
    }
    * { box-sizing: border-box; user-select: none; }
    body {
      margin: 0; background: var(--bg); color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      overflow-x: hidden; min-height: 100vh;
    }
    
    /* TOPBAR PRO TV */
    .tv-header {
      position: fixed; top: 0; left: 0; right: 0; height: 70px;
      background: linear-gradient(180deg, rgba(3,7,18,0.95) 0%, rgba(3,7,18,0) 100%);
      display: flex; justify-content: space-between; align-items: center;
      padding: 0 40px; z-index: 100;
    }
    .tv-brand { font-size: 22px; font-weight: 900; letter-spacing: -0.02em; display: flex; align-items: center; gap: 12px; }
    .tv-badge { background: linear-gradient(135deg, var(--accent), #6366f1); color: #fff; padding: 4px 10px; border-radius: 6px; font-size: 11px; font-weight: 800; }
    .tv-nav { display: flex; gap: 20px; align-items: center; }
    .tv-nav-item {
      font-size: 15px; font-weight: 600; color: var(--muted); cursor: pointer;
      padding: 8px 16px; border-radius: 99px; transition: 0.15s;
    }
    .tv-nav-item.focus, .tv-nav-item:hover { color: #fff; background: rgba(255,255,255,0.12); }
    .tv-nav-item.active { color: #fff; background: var(--accent); color: #030712; }

    /* HERO BANNER (AKTUÁLNĚ VYBRANÝ FILM) */
    .hero-wrap {
      position: relative; height: 58vh; min-height: 380px; width: 100%;
      display: flex; align-items: flex-end; padding: 40px 50px; margin-top: 10px;
      background-size: cover; background-position: center;
      transition: background 0.4s ease;
    }
    .hero-gradient {
      position: absolute; inset: 0;
      background: linear-gradient(0deg, var(--bg) 0%, rgba(3,7,18,0.4) 60%, rgba(3,7,18,0.85) 100%),
                  linear-gradient(90deg, var(--bg) 0%, rgba(3,7,18,0.2) 60%, transparent 100%);
    }
    .hero-meta { position: relative; z-index: 10; max-width: 680px; }
    .hero-title { font-size: clamp(28px, 4vw, 48px); font-weight: 900; line-height: 1.1; margin: 0 0 10px; }
    .hero-tags { display: flex; gap: 8px; align-items: center; margin-bottom: 12px; font-size: 13px; font-weight: 700; color: var(--accent); }
    .hero-desc { font-size: 15px; color: var(--muted); line-height: 1.5; margin-bottom: 20px; max-height: 70px; overflow: hidden; }
    .hero-btn {
      display: inline-flex; align-items: center; gap: 8px; padding: 12px 28px;
      border-radius: 12px; font-size: 16px; font-weight: 800; border: none; cursor: pointer;
      background: #fff; color: #030712; box-shadow: 0 8px 24px rgba(0,0,0,0.5);
      transition: transform 0.15s, background 0.15s;
    }
    .hero-btn.focus, .hero-btn:hover { transform: scale(1.06); background: var(--accent); }

    /* FILMOVÉ ŘADY (NETFLIX CAROUSEL) */
    .rows-container { padding: 0 40px 60px; position: relative; z-index: 20; }
    .row-title { font-size: 19px; font-weight: 800; margin: 26px 0 14px 10px; display: flex; align-items: center; gap: 10px; }
    .media-scroll {
      display: flex; gap: 14px; overflow-x: auto; padding: 10px;
      scroll-behavior: smooth; scrollbar-width: none;
    }
    .media-scroll::-webkit-scrollbar { display: none; }
    
    /* FILMOVÁ KARTA */
    .tv-card {
      flex: 0 0 200px; height: 300px; border-radius: 14px;
      background: var(--card); border: 2px solid transparent;
      overflow: hidden; cursor: pointer; position: relative;
      transition: transform 0.18s cubic-bezier(0.16, 1, 0.3, 1), border-color 0.18s;
    }
    @media (max-width: 600px) { .tv-card { flex: 0 0 150px; height: 230px; } }
    .tv-card img { width: 100%; height: 100%; object-fit: cover; }
    .tv-card-noimg {
      width: 100%; height: 100%; display: flex; flex-direction: column;
      align-items: center; justify-content: center; padding: 16px; text-align: center;
      background: linear-gradient(145deg, #1e293b, #0f172a);
    }
    .tv-card-prog {
      position: absolute; bottom: 0; left: 0; right: 0; height: 5px;
      background: rgba(255,255,255,0.2);
    }
    .tv-card-prog-fill { height: 100%; background: var(--accent); }

    /* ACTIVE FOCUS (PRO TV OVLADAČ & ŠIPKY) */
    .tv-card.focus, .tv-card:hover {
      transform: scale(1.08) translateY(-4px);
      border-color: var(--accent);
      box-shadow: 0 16px 36px rgba(0,0,0,0.8), 0 0 20px rgba(56,189,248,0.4);
      z-index: 30;
    }

    /* FULLSCREEN VIDEO PŘEHRÁVAČ S OSD */
    .player-wrap {
      position: fixed; inset: 0; background: #000; z-index: 2000;
      display: none; align-items: center; justify-content: center;
    }
    .player-wrap.open { display: flex; }
    #tv-video { width: 100%; height: 100%; object-fit: contain; }
    .player-osd {
      position: absolute; bottom: 0; left: 0; right: 0; padding: 40px;
      background: linear-gradient(0deg, rgba(0,0,0,0.9) 0%, transparent 100%);
      opacity: 0; transition: opacity 0.3s; pointer-events: none;
    }
    .player-osd.show { opacity: 1; pointer-events: auto; }
  </style>
</head>
<body>

  <header class="tv-header">
    <div class="tv-brand">
      <span>🍿 VAULTFLIX</span>
      <span class="tv-badge">TV CINEMA</span>
    </div>
    <div class="tv-nav">
      <div class="tv-nav-item active" tabindex="0" onclick="filterCatalog('all')">Vše</div>
      <div class="tv-nav-item" tabindex="0" onclick="filterCatalog('movies')">Filmy</div>
      <div class="tv-nav-item" tabindex="0" onclick="filterCatalog('pc')">Z domácího PC</div>
      <div class="tv-nav-item" tabindex="0" onclick="filterCatalog('photos')">Rodinné fotky</div>
      <div class="tv-nav-item" tabindex="0" onclick="toggleFullscreen()">Fullscreen ⛶</div>
      <a class="tv-nav-item" href="/" style="text-decoration:none;">Konzole</a>
    </div>
  </header>

  <div class="hero-wrap" id="hero-banner">
    <div class="hero-gradient"></div>
    <div class="hero-meta">
      <div class="hero-tags" id="hero-tags">VAULTGRID CINEMA</div>
      <h1 class="hero-title" id="hero-title">Vyberte film ovladačem</h1>
      <div class="hero-desc" id="hero-desc">Pomocí šipek na ovladači, klávesnici nebo gamepadu procházejte svou knihovnu. Stiskem OK / Enter film ihned spustíte.</div>
      <button class="hero-btn" id="hero-play-btn" onclick="playSelectedMovie()">▶ PŘEHRÁT</button>
    </div>
  </div>

  <div class="rows-container" id="rows-box">
    <!-- Generuje se dynamicky přes API -->
  </div>

  <!-- FULLSCREEN PŘEHRÁVAČ -->
  <div class="player-wrap" id="player-modal">
    <video id="tv-video" controls crossorigin="anonymous"></video>
  </div>

  <script>
    let CATALOG = [];
    let FOCUSABLE = [];
    let focusIdx = 0;
    let selectedItem = null;
    let osdTimer = null;
    const vid = document.getElementById('tv-video');

    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    function fmtBytes(n) { let v=Number(n||0), u=['B','KB','MB','GB','TB'], i=0; while(v>=1024&&i<u.length-1){v/=1024;i++;} return (i<2?v.toFixed(1):v.toFixed(2))+' '+u[i]; }

    async function loadCatalog() {
      const r = await fetch('/api/tv/catalog');
      const d = await r.json();
      CATALOG = d.items || [];
      renderRows(d);
    }

    function renderRows(data) {
      const box = document.getElementById('rows-box');
      box.innerHTML = '';

      if (data.continue && data.continue.length) {
        buildRow(box, '⏱️ Pokračovat ve sledování', data.continue);
      }
      if (data.cloud_movies && data.cloud_movies.length) {
        buildRow(box, '☁️ Filmy z Cloudu (VFS)', data.cloud_movies);
      }
      if (data.pc_movies && data.pc_movies.length) {
        buildRow(box, '💻 Videa z Domácího PC (Nativní stream)', data.pc_movies);
      }
      if (data.photos && data.photos.length) {
        buildRow(box, '📸 Rodinné Fotky & Videa z mobilu', data.photos, true);
      }

      updateFocusables();
      if (FOCUSABLE.length > 0) {
        setFocus(0);
      }
    }

    function buildRow(container, title, items, isPhoto = false) {
      const row = document.createElement('div');
      row.innerHTML = `<div class="row-title">${title}</div>`;
      const scroll = document.createElement('div');
      scroll.className = 'media-scroll';

      items.forEach(it => {
        const card = document.createElement('div');
        card.className = 'tv-card';
        card.tabIndex = 0;
        card.dataset.id = it.id;
        card.dataset.type = isPhoto ? 'photo' : 'video';
        
        let progBar = '';
        if (it.progress && it.duration) {
          const pct = Math.min(100, Math.round((it.progress / it.duration) * 100));
          progBar = `<div class="tv-card-prog"><div class="tv-card-prog-fill" style="width:${pct}%"></div></div>`;
        }

        if (it.poster) {
          card.innerHTML = `<img src="${it.poster}" alt="${esc(it.name)}">${progBar}`;
        } else {
          card.innerHTML = `<div class="tv-card-noimg">
            <span style="font-size:34px; margin-bottom:8px;">${isPhoto ? '📷' : '🎬'}</span>
            <strong style="font-size:13px; line-height:1.3; overflow:hidden;">${esc(it.name)}</strong>
            <span style="font-size:11px; color:var(--muted); margin-top:6px;">${fmtBytes(it.size)}</span>
          </div>${progBar}`;
        }

        card.onmouseenter = () => updateHero(it);
        card.onclick = () => launchMedia(it);
        scroll.appendChild(card);
      });

      row.appendChild(scroll);
      container.appendChild(row);
    }

    function updateHero(it) {
      selectedItem = it;
      document.getElementById('hero-title').textContent = it.clean_name || it.name;
      document.getElementById('hero-desc').textContent = it.overview || `Soubor: ${it.name} • Velikost: ${fmtBytes(it.size)} • Zdroj: ${it.source}`;
      document.getElementById('hero-tags').textContent = `${it.source.toUpperCase()} • ${it.year || 'HD'} • ${it.rating ? '⭐ ' + it.rating : 'DOLBY DIGITAL'}`;
      if (it.backdrop) {
        document.getElementById('hero-banner').style.backgroundImage = `url('${it.backdrop}')`;
      }
    }

    function launchMedia(it) {
      if (!it) return;
      if (it.type === 'photo') {
        window.open(it.stream_url, '_blank');
        return;
      }
      const modal = document.getElementById('player-modal');
      modal.classList.add('open');
      vid.src = it.stream_url;
      if (it.progress) vid.currentTime = it.progress;
      vid.play();
      if (document.documentElement.requestFullscreen) {
        modal.requestFullscreen().catch(() => {});
      }
    }

    function playSelectedMovie() {
      if (selectedItem) launchMedia(selectedItem);
    }

    // --- OVLÁDÁNÍ TELEVIZNÍM OVLADAČEM / ŠIPKAMI / GAMEPADEM ---
    function updateFocusables() {
      FOCUSABLE = Array.from(document.querySelectorAll('.tv-card, .tv-nav-item, .hero-btn'));
    }

    function setFocus(idx) {
      if (idx < 0 || idx >= FOCUSABLE.length) return;
      FOCUSABLE.forEach(el => el.classList.remove('focus'));
      focusIdx = idx;
      const target = FOCUSABLE[focusIdx];
      target.classList.add('focus');
      target.focus();
      target.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'center' });

      const itId = target.dataset.id;
      if (itId) {
        const found = CATALOG.find(x => String(x.id) === String(itId));
        if (found) updateHero(found);
      }
    }

    window.addEventListener('keydown', (e) => {
      // Pokud běží video přehrávač
      if (document.getElementById('player-modal').classList.contains('open')) {
        if (e.key === 'Escape' || e.key === 'Back' || e.key === 'Backspace') {
          e.preventDefault();
          vid.pause();
          saveProgress();
          document.getElementById('player-modal').classList.remove('open');
          if (document.exitFullscreen) document.exitFullscreen().catch(()=>{});
        } else if (e.key === 'ArrowRight') {
          vid.currentTime += 10;
        } else if (e.key === 'ArrowLeft') {
          vid.currentTime -= 10;
        } else if (e.key === ' ' || e.key === 'Enter') {
          if (vid.paused) vid.play(); else vid.pause();
        }
        return;
      }

      if (e.key === 'ArrowRight') {
        e.preventDefault(); setFocus(focusIdx + 1);
      } else if (e.key === 'ArrowLeft') {
        e.preventDefault(); setFocus(focusIdx - 1);
      } else if (e.key === 'ArrowDown') {
        e.preventDefault(); setFocus(focusIdx + 5);
      } else if (e.key === 'ArrowUp') {
        e.preventDefault(); setFocus(Math.max(0, focusIdx - 5));
      } else if (e.key === 'Enter') {
        e.preventDefault();
        if (FOCUSABLE[focusIdx]) FOCUSABLE[focusIdx].click();
      }
    });

    // GAMEPAD POLLING PRO OVLADAČE (XBOX / PLAYSTATION NA TV)
    let lastPadTime = 0;
    function pollGamepads() {
      const gps = navigator.getGamepads ? navigator.getGamepads() : [];
      if (gps && gps[0] && (performance.now() - lastPadTime > 180)) {
        const gp = gps[0];
        if (gp.buttons[12] && gp.buttons[12].pressed) { setFocus(Math.max(0, focusIdx - 5)); lastPadTime = performance.now(); } // Up
        if (gp.buttons[13] && gp.buttons[13].pressed) { setFocus(focusIdx + 5); lastPadTime = performance.now(); } // Down
        if (gp.buttons[14] && gp.buttons[14].pressed) { setFocus(focusIdx - 1); lastPadTime = performance.now(); } // Left
        if (gp.buttons[15] && gp.buttons[15].pressed) { setFocus(focusIdx + 1); lastPadTime = performance.now(); } // Right
        if (gp.buttons[0] && gp.buttons[0].pressed) { FOCUSABLE[focusIdx].click(); lastPadTime = performance.now(); } // A / Cross
        if (gp.buttons[1] && gp.buttons[1].pressed) { // B / Circle
          if (document.getElementById('player-modal').classList.contains('open')) {
            vid.pause();
            document.getElementById('player-modal').classList.remove('open');
          }
          lastPadTime = performance.now();
        }
      }
      requestAnimationFrame(pollGamepads);
    }
    window.addEventListener('gamepadconnected', () => requestAnimationFrame(pollGamepads));

    function saveProgress() {
      if (!selectedItem || !vid.currentTime) return;
      fetch('/api/tv/progress', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ item_id: selectedItem.id, seconds: Math.floor(vid.currentTime), duration: Math.floor(vid.duration || 0) })
      }).catch(()=>{});
    }
    setInterval(saveProgress, 12000);

    function toggleFullscreen() {
      if (!document.fullscreenElement) document.documentElement.requestFullscreen().catch(()=>{});
      else document.exitFullscreen().catch(()=>{});
    }

    loadCatalog();
  </script>
</body>
</html>
"""


def _fetch_tmdb_tv_meta(clean_title: str, tmdb_key: str) -> Dict[str, str]:
    if not tmdb_key:
        return {}
    try:
        q = urllib.parse.quote(clean_title)
        url = f"https://api.themoviedb.org/3/search/multi?api_key={tmdb_key}&query={q}&language=cs-CZ"
        req = urllib.request.Request(url, headers={"User-Agent": "VaultFlix-TV/3.2"})
        with urllib.request.urlopen(req, timeout=4) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        res = data.get("results") or []
        if res:
            top = res[0]
            poster = f"https://image.tmdb.org/t/p/w500{top['poster_path']}" if top.get("poster_path") else ""
            backdrop = f"https://image.tmdb.org/t/p/original{top['backdrop_path']}" if top.get("backdrop_path") else ""
            return {
                "title": top.get("title") or top.get("name") or clean_title,
                "overview": top.get("overview") or "",
                "poster": poster,
                "backdrop": backdrop,
                "year": (top.get("release_date") or top.get("first_air_date") or "")[:4],
                "rating": str(round(top.get("vote_average", 0), 1)) if top.get("vote_average") else "",
            }
    except Exception:
        pass
    return {}


def register_omni_tv(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    TMDB_KEY = os.getenv("TMDB_API_KEY", "").strip()

    @router.get("/tv", response_class=HTMLResponse)
    @router.get("/cinema", response_class=HTMLResponse)
    def tv_page(request: Request):
        c = STATE["config"]
        page = (
            OMNI_TV_HTML
            .replace("__INSTANCE__", html.escape(c.get("instance_name", "VaultGrid TV")))
            .replace("__ACCENT__", html.escape(c.get("accent_color") or "#38bdf8"))
        )
        return HTMLResponse(page)

    @router.get("/api/tv/catalog")
    def tv_catalog(request: Request):
        cloud_movies = []
        photos = []
        continue_watching = []
        progress_map = STATE.get("watch_progress") or {}

        # 1. Cloud Movies & Photos from VFS
        for f in STATE.get("files", []):
            if f.get("trashed") or f.get("type") != "file":
                continue
            fname = f.get("name", "")
            ext = fname.rsplit(".", 1)[-1].lower() if "." in fname else ""
            clean_name = fname.rsplit(".", 1)[0].replace(".", " ").replace("_", " ").strip()

            if ext in ("mp4", "mkv", "webm", "mov"):
                tmdb = _fetch_tmdb_tv_meta(clean_name, TMDB_KEY)
                prog = progress_map.get(f["id"], {})
                item = {
                    "id": f["id"],
                    "name": fname,
                    "clean_name": tmdb.get("title") or clean_name,
                    "overview": tmdb.get("overview") or "",
                    "poster": tmdb.get("poster") or "",
                    "backdrop": tmdb.get("backdrop") or "",
                    "year": tmdb.get("year") or "",
                    "rating": tmdb.get("rating") or "",
                    "size": f.get("size_bytes", 0),
                    "source": "Cloud",
                    "stream_url": f"/api/files/raw/{f['id']}",
                    "progress": prog.get("seconds", 0) if isinstance(prog, dict) else prog,
                    "duration": prog.get("duration", 0) if isinstance(prog, dict) else 0,
                }
                cloud_movies.append(item)
                if item["progress"] and item["progress"] > 20:
                    continue_watching.append(item)

            elif ext in ("png", "jpg", "jpeg", "webp", "gif"):
                photos.append({
                    "id": f["id"],
                    "name": fname,
                    "size": f.get("size_bytes", 0),
                    "poster": f"/api/files/raw/{f['id']}",
                    "stream_url": f"/api/files/raw/{f['id']}",
                    "source": "Fotky",
                    "type": "photo",
                })

        # 2. Videa z Domácího PC (pokud je připojen Agent 3.1+)
        pc_movies = []
        for aid, a in PC_AGENTS.items():
            for drv in (a.get("stats") or {}).get("drives", []):
                # Označíme rychlý zástupce pro disk v PC
                pc_movies.append({
                    "id": f"pc_{aid}_{drv}",
                    "name": f"Disk {drv} na {a.get('pc_name')}",
                    "clean_name": f"Procházet {drv} ({a.get('pc_name')})",
                    "overview": f"Přímý streaming z pevného disku vašeho počítače {a.get('pc_name')}.",
                    "size": 0,
                    "source": a.get("pc_name"),
                    "stream_url": f"/my-pc",
                })

        all_items = cloud_movies + pc_movies + photos
        return {
            "ok": True,
            "items": all_items,
            "continue": continue_watching[:10],
            "cloud_movies": cloud_movies[:30],
            "pc_movies": pc_movies[:10],
            "photos": photos[:30],
        }

    @router.post("/api/tv/progress")
    async def tv_save_progress(request: Request):
        body = await request.json()
        item_id = str(body.get("item_id"))
        sec = int(body.get("seconds", 0))
        dur = int(body.get("duration", 0))
        STATE.setdefault("watch_progress", {})[item_id] = {"seconds": sec, "duration": dur}
        return {"ok": True}

    app.include_router(router)
