import os
import re
import json
import uuid
import time
import sqlite3
import mimetypes
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Tuple
from fastapi import APIRouter, Request, HTTPException, UploadFile, File, Form
from fastapi.responses import Response, RedirectResponse


# ==============================================================================
# 1. CHYTRÝ PARSER NÁZVŮ FILMŮ, SERIÁLŮ A HUDBY
# ==============================================================================
VIDEO_EXTS = (".mp4", ".mkv", ".webm", ".mov", ".avi", ".m4v")
AUDIO_EXTS = (".mp3", ".flac", ".wav", ".ogg", ".m4a", ".aac", ".opus")
SUB_EXTS = (".srt", ".vtt")
IMG_EXTS = (".jpg", ".jpeg", ".png", ".webp")

NOISE_TOKENS = {
    "2160p", "1080p", "720p", "480p", "4k", "uhd", "hd", "fhd", "hdr", "hdr10",
    "dv", "dolby", "vision", "atmos", "bluray", "bdrip", "brrip", "webrip",
    "web-dl", "webdl", "web", "hdtv", "dvdrip", "x264", "x265", "h264", "h265",
    "hevc", "av1", "aac", "ac3", "dts", "dd5", "ddp5", "10bit", "8bit",
    "yify", "rarbg", "czdub", "dabing", "titulky", "extended", "remastered",
    "unrated", "directors", "cut", "proper", "repack", "multi",
}

LANG_NAMES = {
    "cs": "Čeština", "cz": "Čeština", "cze": "Čeština",
    "sk": "Slovenština", "slk": "Slovenština",
    "en": "Angličtina", "eng": "Angličtina",
    "de": "Němčina", "ger": "Němčina",
    "fr": "Francouzština", "es": "Španělština",
    "forced": "Forced (jen cizí řeč)",
}


def _slugify(val: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", (val or "").lower()).strip("-")
    return s or "item"


def _extract_badges(raw: str) -> List[str]:
    low = raw.lower()
    badges: List[str] = []
    if re.search(r"\b(2160p|4k|uhd)\b", low):
        badges.append("4K")
    elif re.search(r"\b(1080p|fhd)\b", low):
        badges.append("1080p")
    elif re.search(r"\b(720p|hd)\b", low):
        badges.append("720p")
    if re.search(r"\b(hdr|hdr10|dv)\b", low):
        badges.append("HDR")
    if re.search(r"\b(hevc|x265|h265)\b", low):
        badges.append("HEVC")
    if re.search(r"\b(cz|cze|czdub|dabing)\b", low):
        badges.append("CZ")
    if re.search(r"\b(sk|slk)\b", low):
        badges.append("SK")
    if re.search(r"\b(en|eng)\b", low):
        badges.append("EN")
    return badges


def _clean_title(raw: str) -> Tuple[str, Optional[int]]:
    s = re.sub(r"[._]+", " ", raw)
    s = re.sub(r"[\[\(][^\]\)]*[\]\)]", lambda m: " " + m.group(0)[1:-1] + " ", s)
    year = None
    ym = re.findall(r"\b(19\d{2}|20[0-3]\d)\b", s)
    if ym:
        year = int(ym[-1])
        s = s[: s.rfind(ym[-1])].strip()

    tokens = [t for t in re.split(r"\s+", s) if t]
    cleaned: List[str] = []
    for tok in tokens:
        low = tok.lower().strip("-,:;")
        if low in NOISE_TOKENS:
            break
        cleaned.append(tok)
    title = " ".join(cleaned).strip(" -–—.,")
    return (title or raw.strip()), year


def parse_video_metadata(filename: str, folder_path: str) -> Dict[str, Any]:
    stem = filename.rsplit(".", 1)[0]
    full_ctx = f"{folder_path}/{stem}"
    badges = _extract_badges(full_ctx)

    # Detekce seriálu: S01E05, 1x05, Season 2/05, Série 2/Epizoda 3
    m_se = re.search(r"(?i)\bS(\d{1,2})\s*[._ -]?\s*E(\d{1,3})\b", stem)
    if not m_se:
        m_se = re.search(r"(?i)\b(\d{1,2})x(\d{1,3})\b", stem)
    if m_se:
        season = int(m_se.group(1))
        episode = int(m_se.group(2))
        before = stem[: m_se.start()].strip(" ._-")
        after = stem[m_se.end() :].strip(" ._-")
        show_raw = before
        if not show_raw:
            parts = [p for p in folder_path.strip("/").split("/") if p]
            for part in reversed(parts):
                if not re.match(r"(?i)^(season|s[eé]rie|[řr]ada|s)\s*\d+$", part):
                    show_raw = part
                    break
        show_title, year = _clean_title(show_raw or "Neznámý seriál")
        ep_title, _ = _clean_title(after) if after else (f"Epizoda {episode}", None)
        if ep_title.lower() in NOISE_TOKENS or not ep_title:
            ep_title = f"Epizoda {episode}"
        return {
            "kind": "episode",
            "media_key": f"tv:{_slugify(show_title)}",
            "show_title": show_title,
            "season": season,
            "episode": episode,
            "title": ep_title,
            "year": year,
            "badges": badges,
        }

    # Záloha: složková struktura /Seriály/Název/Série 1/05.mp4
    parts = [p for p in folder_path.strip("/").split("/") if p]
    if len(parts) >= 2:
        last_dir = parts[-1]
        m_dir_s = re.match(r"(?i)^(?:season|s[eé]rie|[řr]ada|s)\s*(\d{1,2})$", last_dir)
        m_ep = re.match(r"^(\d{1,3})(?:\s*[-._ ]\s*(.+))?$", stem)
        if m_dir_s and m_ep:
            season = int(m_dir_s.group(1))
            episode = int(m_ep.group(1))
            show_title, year = _clean_title(parts[-2])
            ep_raw = m_ep.group(2) or ""
            ep_title, _ = _clean_title(ep_raw) if ep_raw else (f"Epizoda {episode}", None)
            return {
                "kind": "episode",
                "media_key": f"tv:{_slugify(show_title)}",
                "show_title": show_title,
                "season": season,
                "episode": episode,
                "title": ep_title,
                "year": year,
                "badges": badges,
            }

    movie_title, year = _clean_title(stem)
    return {
        "kind": "movie",
        "media_key": f"movie:{_slugify(movie_title)}_{year or 'x'}",
        "title": movie_title,
        "year": year,
        "badges": badges,
    }


def parse_audio_metadata(filename: str, folder_path: str) -> Dict[str, Any]:
    stem = filename.rsplit(".", 1)[0]
    ext = filename.rsplit(".", 1)[-1].upper() if "." in filename else "AUDIO"
    parts = [p for p in folder_path.strip("/").split("/") if p]

    track_no = 0
    m_tr = re.match(r"^(\d{1,3})\s*[-._ ]\s*(.+)$", stem)
    work = stem
    if m_tr:
        track_no = int(m_tr.group(1))
        work = m_tr.group(2).strip()

    artist = "Neznámý interpret"
    album = "Neznámé album"
    title = work

    segs = [x.strip() for x in work.split(" - ") if x.strip()]
    if len(segs) >= 3:
        artist, album, title = segs[0], segs[1], " - ".join(segs[2:])
    elif len(segs) == 2:
        artist, title = segs[0], segs[1]
        if parts:
            album = parts[-1]
    else:
        if len(parts) >= 2:
            artist, album = parts[-2], parts[-1]
        elif len(parts) == 1:
            album = parts[-1]

    album_key = f"album:{_slugify(artist)}_{_slugify(album)}"
    return {
        "kind": "track",
        "media_key": album_key,
        "artist": artist,
        "album": album,
        "track_no": track_no,
        "title": title,
        "codec": ext,
    }


# ==============================================================================
# 2. TITULKY (.SRT -> .VTT + KÓDOVÁNÍ CZ + ČASOVÝ POSUN)
# ==============================================================================
def _decode_subtitle_bytes(raw: bytes) -> str:
    for enc in ("utf-8-sig", "utf-8", "cp1250", "iso-8859-2", "latin-1"):
        try:
            return raw.decode(enc)
        except Exception:
            continue
    return raw.decode("utf-8", errors="ignore")


def _shift_vtt_ts(ts_str: str, offset_sec: float) -> str:
    # Podporuje HH:MM:SS.mmm nebo MM:SS.mmm
    parts = ts_str.replace(",", ".").split(":")
    if len(parts) == 3:
        h, m, s = int(parts[0]), int(parts[1]), float(parts[2])
    elif len(parts) == 2:
        h, m, s = 0, int(parts[0]), float(parts[1])
    else:
        return ts_str
    total = max(0.0, h * 3600 + m * 60 + s + offset_sec)
    nh = int(total // 3600)
    nm = int((total % 3600) // 60)
    ns = total % 60
    return f"{nh:02d}:{nm:02d}:{ns:06.3f}"


def convert_to_vtt(raw_bytes: bytes, offset_sec: float = 0.0) -> str:
    text = _decode_subtitle_bytes(raw_bytes).replace("\r\n", "\n").replace("\r", "\n").strip()
    lines = text.split("\n")
    out: List[str] = ["WEBVTT", ""]
    ts_re = re.compile(r"(\d{1,2}:\d{2}:\d{2}[,.]\d{3})\s*-->\s*(\d{1,2}:\d{2}:\d{2}[,.]\d{3})(.*)")
    for line in lines:
        m = ts_re.match(line.strip())
        if m:
            t1 = _shift_vtt_ts(m.group(1), offset_sec)
            t2 = _shift_vtt_ts(m.group(2), offset_sec)
            rest = m.group(3) or ""
            out.append(f"{t1} --> {t2}{rest}")
        elif line.strip() == "WEBVTT":
            continue
        else:
            out.append(line)
    return "\n".join(out) + "\n"


def detect_sub_lang(sub_name: str, video_stem: str) -> Tuple[str, str]:
    sub_stem = sub_name.rsplit(".", 1)[0]
    suffix = sub_stem[len(video_stem) :].strip(" ._-").lower() if sub_stem.lower().startswith(video_stem.lower()) else ""
    code = suffix.split(".")[0].split("_")[0] if suffix else "cs"
    if not code or len(code) > 6:
        code = "cs"
    label = LANG_NAMES.get(code, code.upper())
    return code, label


# ==============================================================================
# 3. TMDB API + SQLITE METADATA CACHE
# ==============================================================================
def _tmdb_get(path: str, api_key: str, params: Optional[Dict[str, str]] = None) -> Optional[Dict[str, Any]]:
    if not api_key:
        return None
    q = {"api_key": api_key, **(params or {})}
    url = f"https://api.themoviedb.org/3{path}?{urllib.parse.urlencode(q)}"
    try:
        req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "VaultMedia/1.0"})
        with urllib.request.urlopen(req, timeout=4.5) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def _tmdb_search(query: str, kind: str, api_key: str, year: Optional[int] = None) -> List[Dict[str, Any]]:
    ep = "/search/tv" if kind in ("tv", "episode") else "/search/movie"
    params = {"query": query, "language": "cs-CZ", "include_adult": "false"}
    if year and ep == "/search/movie":
        params["year"] = str(year)
    data = _tmdb_get(ep, api_key, params)
    results = (data or {}).get("results") or []
    if not results and year:
        params.pop("year", None)
        results = (_tmdb_get(ep, api_key, params) or {}).get("results") or []
    out = []
    for r in results[:8]:
        is_tv = ep == "/search/tv"
        dt = r.get("first_air_date") if is_tv else r.get("release_date")
        out.append({
            "tmdb_id": r.get("id"),
            "kind": "tv" if is_tv else "movie",
            "title": r.get("name") if is_tv else r.get("title"),
            "original_title": r.get("original_name") if is_tv else r.get("original_title"),
            "year": int(dt[:4]) if dt and len(dt) >= 4 else None,
            "overview": r.get("overview") or "",
            "rating": round(float(r.get("vote_average") or 0), 1),
            "poster_url": f"https://image.tmdb.org/t/p/w500{r['poster_path']}" if r.get("poster_path") else "",
            "backdrop_url": f"https://image.tmdb.org/t/p/w1280{r['backdrop_path']}" if r.get("backdrop_path") else "",
        })
    return out


# ==============================================================================
# 4. REGISTRACE ROUTERU PRO VAULTMEDIA SERVER
# ==============================================================================
def register_media_server_api(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    STATE_LOCK = ctx["STATE_LOCK"]
    NODE_ID = ctx["NODE_ID"]
    require_user = ctx["require_user"]
    save_state = ctx["save_state"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]
    _read_item_bytes = ctx["_read_item_bytes"]
    _folder_path_str = ctx["_folder_path_str"]

    def _get_conn() -> sqlite3.Connection:
        data_dir = os.getenv("DATA_DIR", "/data")
        if not os.path.isdir(data_dir) or not os.access(data_dir, os.W_OK):
            data_dir = "/tmp"
        db_path = os.path.join(data_dir, f"vaultgrid_ultra_{NODE_ID}.db")
        conn = sqlite3.connect(db_path, timeout=15, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS media_meta (
                media_key TEXT PRIMARY KEY,
                kind TEXT NOT NULL,
                title TEXT NOT NULL,
                original_title TEXT DEFAULT '',
                year INTEGER,
                overview TEXT DEFAULT '',
                poster_url TEXT DEFAULT '',
                backdrop_url TEXT DEFAULT '',
                rating REAL DEFAULT 0,
                genres_json TEXT DEFAULT '[]',
                tmdb_id INTEGER,
                updated_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS media_progress (
                username TEXT NOT NULL,
                file_id TEXT NOT NULL,
                position_sec REAL DEFAULT 0,
                duration_sec REAL DEFAULT 0,
                completed INTEGER DEFAULT 0,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (username, file_id)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS media_collections (
                id TEXT PRIMARY KEY,
                owner TEXT NOT NULL,
                name TEXT NOT NULL,
                kind TEXT NOT NULL,
                items_json TEXT DEFAULT '[]',
                created_at TEXT NOT NULL
            )
        """)
        conn.commit()
        return conn

    def _tmdb_key() -> str:
        import main as _m
        return getattr(_m, "TMDB_API_KEY", os.getenv("TMDB_API_KEY", "")).strip()

    def _file_url(f: Dict[str, Any]) -> str:
        return f"/api/media/stream/{f['id']}"

    def _load_meta_map(conn: sqlite3.Connection) -> Dict[str, Dict[str, Any]]:
        rows = conn.execute("SELECT * FROM media_meta").fetchall()
        out = {}
        for r in rows:
            d = dict(r)
            try:
                d["genres"] = json.loads(d.get("genres_json") or "[]")
            except Exception:
                d["genres"] = []
            out[d["media_key"]] = d
        return out

    def _load_progress_map(conn: sqlite3.Connection, username: str) -> Dict[str, Dict[str, Any]]:
        rows = conn.execute("SELECT * FROM media_progress WHERE username=?", (username.lower(),)).fetchall()
        return {r["file_id"]: dict(r) for r in rows}

    def _scan_library(u: Dict[str, Any]) -> Dict[str, Any]:
        import main as _m
        can_access = getattr(_m, "can_access_item", lambda usr, it: True)
        all_files = [
            f for f in STATE.get("files", [])
            if f.get("type") == "file" and not f.get("trashed") and not f.get("encrypted") and can_access(u, f)
        ]

        # Index obrázků pro obaly alb a plakáty ve stejné složce + titulky + .lrc texty
        folder_images: Dict[Optional[str], List[Dict[str, Any]]] = {}
        folder_subs: Dict[Optional[str], List[Dict[str, Any]]] = {}
        folder_lrc: Dict[Tuple[Optional[str], str], str] = {}

        for f in all_files:
            low = f["name"].lower()
            pid = f.get("parent_id") or None
            if low.endswith(IMG_EXTS):
                folder_images.setdefault(pid, []).append(f)
            elif low.endswith(SUB_EXTS):
                folder_subs.setdefault(pid, []).append(f)
            elif low.endswith(".lrc"):
                stem = low.rsplit(".", 1)[0]
                folder_lrc[(pid, stem)] = f["id"]

        with _get_conn() as conn:
            meta_map = _load_meta_map(conn)
            prog_map = _load_progress_map(conn, u["username"])

        movies: List[Dict[str, Any]] = []
        series_map: Dict[str, Dict[str, Any]] = {}
        albums_map: Dict[str, Dict[str, Any]] = {}
        tracks_all: List[Dict[str, Any]] = []

        for f in all_files:
            low = f["name"].lower()
            pid = f.get("parent_id") or None
            fpath = _folder_path_str(pid)

            if low.endswith(VIDEO_EXTS):
                parsed = parse_video_metadata(f["name"], fpath)
                v_stem = f["name"].rsplit(".", 1)[0]
                subs = []
                for sf in folder_subs.get(pid, []):
                    if sf["name"].lower().startswith(v_stem.lower()):
                        code, lbl = detect_sub_lang(sf["name"], v_stem)
                        subs.append({
                            "id": sf["id"],
                            "name": sf["name"],
                            "lang": code,
                            "label": lbl,
                            "url": f"/api/media/subtitles/{sf['id']}.vtt",
                        })

                prog = prog_map.get(f["id"]) or {}
                mkey = parsed["media_key"]
                meta = meta_map.get(mkey, {})

                if parsed["kind"] == "movie":
                    movies.append({
                        "file_id": f["id"],
                        "media_key": mkey,
                        "kind": "movie",
                        "filename": f["name"],
                        "folder": fpath,
                        "title": meta.get("title") or parsed["title"],
                        "year": meta.get("year") or parsed.get("year"),
                        "overview": meta.get("overview") or "",
                        "poster_url": meta.get("poster_url") or "",
                        "backdrop_url": meta.get("backdrop_url") or "",
                        "rating": meta.get("rating") or 0,
                        "genres": meta.get("genres") or [],
                        "tmdb_id": meta.get("tmdb_id"),
                        "badges": parsed["badges"],
                        "size_bytes": int(f.get("size_bytes", 0)),
                        "stream_url": _file_url(f),
                        "subtitles": subs,
                        "progress": prog,
                        "created_at": f.get("created_at") or "",
                    })
                else:
                    sh = series_map.setdefault(mkey, {
                        "media_key": mkey,
                        "kind": "tv",
                        "title": meta.get("title") or parsed["show_title"],
                        "year": meta.get("year") or parsed.get("year"),
                        "overview": meta.get("overview") or "",
                        "poster_url": meta.get("poster_url") or "",
                        "backdrop_url": meta.get("backdrop_url") or "",
                        "rating": meta.get("rating") or 0,
                        "genres": meta.get("genres") or [],
                        "tmdb_id": meta.get("tmdb_id"),
                        "seasons": {},
                        "episodes_count": 0,
                        "watched_count": 0,
                        "created_at": f.get("created_at") or "",
                    })
                    s_num = parsed["season"]
                    ep_obj = {
                        "file_id": f["id"],
                        "filename": f["name"],
                        "season": s_num,
                        "episode": parsed["episode"],
                        "title": parsed["title"],
                        "badges": parsed["badges"],
                        "size_bytes": int(f.get("size_bytes", 0)),
                        "stream_url": _file_url(f),
                        "subtitles": subs,
                        "progress": prog,
                        "created_at": f.get("created_at") or "",
                    }
                    sh["seasons"].setdefault(str(s_num), []).append(ep_obj)
                    sh["episodes_count"] += 1
                    if prog.get("completed"):
                        sh["watched_count"] += 1

            elif low.endswith(AUDIO_EXTS):
                parsed = parse_audio_metadata(f["name"], fpath)
                a_stem = low.rsplit(".", 1)[0]
                lrc_id = folder_lrc.get((pid, a_stem))
                cover_file = None
                imgs = folder_images.get(pid, [])
                if imgs:
                    cover_file = next(
                        (im for im in imgs if im["name"].lower().startswith(("cover", "folder", "front", "album"))),
                        imgs[0],
                    )
                akey = parsed["media_key"]
                meta = meta_map.get(akey, {})
                cover_url = meta.get("poster_url") or (f"/api/media/stream/{cover_file['id']}" if cover_file else "")

                tr_obj = {
                    "file_id": f["id"],
                    "media_key": akey,
                    "title": parsed["title"],
                    "artist": parsed["artist"],
                    "album": parsed["album"],
                    "track_no": parsed["track_no"],
                    "codec": parsed["codec"],
                    "size_bytes": int(f.get("size_bytes", 0)),
                    "stream_url": _file_url(f),
                    "cover_url": cover_url,
                    "lrc_url": f"/api/media/lyrics/{lrc_id}" if lrc_id else "",
                    "folder": fpath,
                }
                tracks_all.append(tr_obj)

                alb = albums_map.setdefault(akey, {
                    "media_key": akey,
                    "kind": "album",
                    "title": meta.get("title") or parsed["album"],
                    "artist": parsed["artist"],
                    "cover_url": cover_url,
                    "codec": parsed["codec"],
                    "tracks": [],
                })
                if cover_url and not alb["cover_url"]:
                    alb["cover_url"] = cover_url
                alb["tracks"].append(tr_obj)

        # Seřadit série a epizody
        series_list: List[Dict[str, Any]] = []
        for sh in series_map.values():
            sorted_seasons = {}
            for s_k in sorted(sh["seasons"].keys(), key=lambda x: int(x)):
                eps = sorted(sh["seasons"][s_k], key=lambda e: (e["episode"], e["filename"]))
                sorted_seasons[s_k] = eps
            sh["seasons"] = sorted_seasons
            sh["seasons_count"] = len(sorted_seasons)
            series_list.append(sh)

        # Seřadit alba a skladby
        albums_list = []
        for alb in albums_map.values():
            alb["tracks"].sort(key=lambda t: (t["track_no"] or 999, t["title"]))
            alb["tracks_count"] = len(alb["tracks"])
            albums_list.append(alb)

        movies.sort(key=lambda m: m.get("created_at", ""), reverse=True)
        series_list.sort(key=lambda s: s.get("title", "").lower())
        albums_list.sort(key=lambda a: (a.get("artist", "").lower(), a.get("title", "").lower()))

        return {
            "movies": movies,
            "series": series_list,
            "albums": albums_list,
            "tracks": tracks_all,
            "tmdb_configured": bool(_tmdb_key()),
        }

    # ==================== STREAMING & TITULKY & TEXTY ====================
    @router.get("/api/media/stream/{file_id}")
    def media_stream(file_id: str, request: Request):
        import main as _m
        u = require_user(request)
        item = next((f for f in STATE.get("files", []) if f["id"] == file_id and f.get("type") == "file"), None)
        if not item:
            raise HTTPException(status_code=404, detail="Médium nenalezeno")
        can_access = getattr(_m, "can_access_item", lambda usr, it: True)
        if not can_access(u, item):
            raise HTTPException(status_code=403, detail="Přístup odepřen")
        if item.get("is_delta"):
            return RedirectResponse(url=f"/api/delta/stream/{file_id}", status_code=307)
        stream_fn = getattr(_m, "_stream_file_item", None)
        if stream_fn:
            return stream_fn(item, range_header=request.headers.get("Range"))
        raw = _read_item_bytes(item)
        return Response(content=raw, media_type=item.get("mime", "application/octet-stream"))

    @router.get("/api/media/subtitles/{file_id}.vtt")
    def media_subtitle_vtt(file_id: str, request: Request, offset: float = 0.0):
        require_user(request)
        item = next((f for f in STATE.get("files", []) if f["id"] == file_id and f.get("type") == "file"), None)
        if not item:
            raise HTTPException(status_code=404, detail="Titulky nenalezeny")
        raw = _read_item_bytes(item)
        vtt = convert_to_vtt(raw, offset_sec=offset)
        return Response(content=vtt, media_type="text/vtt; charset=utf-8")

    @router.post("/api/media/subtitles/upload")
    async def media_subtitle_upload(
        request: Request,
        video_file_id: str = Form(...),
        lang: str = Form("cs"),
        file: UploadFile = File(...),
    ):
        import main as _m
        u = require_user(request)
        vid = next((f for f in STATE.get("files", []) if f["id"] == video_file_id and f.get("type") == "file"), None)
        if not vid:
            raise HTTPException(status_code=404, detail="Video nenalezeno")

        raw = await file.read()
        ext = "vtt" if (file.filename or "").lower().endswith(".vtt") else "srt"
        v_stem = vid["name"].rsplit(".", 1)[0]
        clean_lang = re.sub(r"[^a-z]", "", (lang or "cs").lower())[:4] or "cs"
        sub_name = f"{v_stem}.{clean_lang}.{ext}"
        fid = f"file_{uuid.uuid4().hex[:8]}"

        blob_dir = getattr(_m, "LOCAL_BLOB_DIR", "/tmp")
        os.makedirs(blob_dir, exist_ok=True)
        local_path = os.path.join(blob_dir, f"{fid}_{sub_name}")
        with open(local_path, "wb") as fp:
            fp.write(raw)

        upload_raid = ctx.get("_upload_blob_with_raid1")
        is_raid = ctx.get("is_folder_raid1")
        pid = vid.get("parent_id")
        hf_info = upload_raid(local_path, fid, sub_name, raid1=is_raid(pid) if is_raid else False) if upload_raid else {}

        sub_item = {
            "id": fid,
            "name": sub_name,
            "type": "file",
            "mime": "text/vtt" if ext == "vtt" else "application/x-subrip",
            "parent_id": pid,
            "slug": _slugify(sub_name),
            "locked": False,
            "encrypted": False,
            "trashed": False,
            "acl": vid.get("acl", "private"),
            "allowed_users": list(vid.get("allowed_users", [])),
            "tags": ["subtitles"],
            "share_token": uuid.uuid4().hex[:10],
            "size_bytes": len(raw),
            "hf_repo": hf_info.get("hf_repo", ""),
            "hf_path": hf_info.get("hf_path", ""),
            "local_path": local_path,
            "versions": [],
            "created_at": now_iso(),
            "updated_at": now_iso(),
        }
        with STATE_LOCK:
            STATE["files"].append(sub_item)
        save_state(STATE, sync_hf=True)
        add_audit(u["username"], "MEDIA_SUB_UPLOAD", "INFO", f"Nahrány titulky '{sub_name}'")
        return {"ok": True, "id": fid, "name": sub_name, "url": f"/api/media/subtitles/{fid}.vtt"}

    @router.get("/api/media/lyrics/{file_id}")
    def media_lyrics(file_id: str, request: Request):
        require_user(request)
        item = next((f for f in STATE.get("files", []) if f["id"] == file_id and f.get("type") == "file"), None)
        if not item:
            raise HTTPException(status_code=404)
        text = _decode_subtitle_bytes(_read_item_bytes(item))
        lines = []
        for raw_line in text.splitlines():
            m = re.match(r"^\[(\d{1,2}):(\d{2})(?:[.:](\d{1,3}))?\]\s*(.*)$", raw_line.strip())
            if m:
                sec = int(m.group(1)) * 60 + int(m.group(2)) + (int(m.group(3) or 0) / 100.0)
                lines.append({"time": round(sec, 2), "text": m.group(4)})
        return {"ok": True, "raw": text, "lines": lines}

    # ==================== KNIHOVNA, DOMŮ, PROGRESS, WATCHLIST ====================
    @router.get("/api/media/home")
    def media_home(request: Request):
        u = require_user(request)
        lib = _scan_library(u)
        movies = lib["movies"]
        series = lib["series"]
        albums = lib["albums"]

        continue_watching = []
        for m in movies:
            p = m.get("progress") or {}
            if p.get("position_sec", 0) > 5 and not p.get("completed"):
                continue_watching.append({
                    "kind": "movie",
                    "media_key": m["media_key"],
                    "file_id": m["file_id"],
                    "title": m["title"],
                    "subtitle": str(m.get("year") or "Film"),
                    "poster_url": m.get("poster_url") or "",
                    "backdrop_url": m.get("backdrop_url") or "",
                    "progress": p,
                    "updated_at": p.get("updated_at") or "",
                })

        up_next = []
        for sh in series:
            all_eps = []
            for sk in sorted(sh["seasons"].keys(), key=lambda x: int(x)):
                all_eps.extend(sh["seasons"][sk])
            if not all_eps:
                continue
            in_prog = [e for e in all_eps if (e.get("progress") or {}).get("position_sec", 0) > 5 and not (e.get("progress") or {}).get("completed")]
            watched_any = any((e.get("progress") or {}).get("completed") for e in all_eps)
            if in_prog:
                ep = in_prog[-1]
                continue_watching.append({
                    "kind": "episode",
                    "media_key": sh["media_key"],
                    "file_id": ep["file_id"],
                    "title": sh["title"],
                    "subtitle": f"S{ep['season']:02d}E{ep['episode']:02d} • {ep['title']}",
                    "poster_url": sh.get("poster_url") or "",
                    "backdrop_url": sh.get("backdrop_url") or "",
                    "progress": ep["progress"],
                    "updated_at": ep["progress"].get("updated_at") or "",
                })
            elif watched_any:
                nxt = next((e for e in all_eps if not (e.get("progress") or {}).get("completed")), None)
                if nxt:
                    up_next.append({
                        "kind": "episode",
                        "media_key": sh["media_key"],
                        "file_id": nxt["file_id"],
                        "title": sh["title"],
                        "subtitle": f"Další: S{nxt['season']:02d}E{nxt['episode']:02d} • {nxt['title']}",
                        "poster_url": sh.get("poster_url") or "",
                        "backdrop_url": sh.get("backdrop_url") or "",
                    })

        continue_watching.sort(key=lambda x: x.get("updated_at", ""), reverse=True)
        hero = None
        if continue_watching:
            hero = continue_watching[0]
        elif movies:
            m0 = movies[0]
            hero = {
                "kind": "movie", "media_key": m0["media_key"], "file_id": m0["file_id"],
                "title": m0["title"], "subtitle": m0.get("overview") or f"{m0.get('year') or ''} • {' '.join(m0.get('badges',[]))}",
                "poster_url": m0.get("poster_url") or "", "backdrop_url": m0.get("backdrop_url") or "",
                "rating": m0.get("rating") or 0,
            }
        elif series:
            s0 = series[0]
            first_ep = next((eps[0] for eps in s0["seasons"].values() if eps), None)
            hero = {
                "kind": "tv", "media_key": s0["media_key"], "file_id": first_ep["file_id"] if first_ep else "",
                "title": s0["title"], "subtitle": s0.get("overview") or f"{s0['seasons_count']} řad • {s0['episodes_count']} epizod",
                "poster_url": s0.get("poster_url") or "", "backdrop_url": s0.get("backdrop_url") or "",
                "rating": s0.get("rating") or 0,
            }

        with _get_conn() as conn:
            cols = [dict(r) for r in conn.execute("SELECT * FROM media_collections WHERE owner=? ORDER BY created_at DESC", (u["username"],)).fetchall()]
            for c in cols:
                c["items"] = json.loads(c.get("items_json") or "[]")

        return {
            "ok": True,
            "hero": hero,
            "continue_watching": continue_watching[:12],
            "up_next": up_next[:12],
            "recent_movies": movies[:18],
            "recent_series": series[:18],
            "recent_albums": albums[:18],
            "collections": cols,
            "tmdb_configured": lib["tmdb_configured"],
            "stats": {
                "movies": len(movies),
                "series": len(series),
                "episodes": sum(s["episodes_count"] for s in series),
                "albums": len(albums),
                "tracks": len(lib["tracks"]),
            },
        }

    @router.get("/api/media/library")
    def media_library(request: Request):
        u = require_user(request)
        lib = _scan_library(u)
        with _get_conn() as conn:
            cols = [dict(r) for r in conn.execute("SELECT * FROM media_collections WHERE owner=? ORDER BY created_at DESC", (u["username"],)).fetchall()]
            for c in cols:
                c["items"] = json.loads(c.get("items_json") or "[]")
        lib["collections"] = cols
        return {"ok": True, **lib}

    @router.post("/api/media/progress")
    async def media_save_progress(request: Request):
        u = require_user(request)
        body = await request.json()
        fid = str(body.get("file_id") or "").strip()
        pos = max(0.0, float(body.get("position") or 0.0))
        dur = max(0.0, float(body.get("duration") or 0.0))
        completed = 1 if (body.get("completed") or (dur > 30 and pos / dur >= 0.90)) else 0
        if not fid:
            raise HTTPException(status_code=400)
        with _get_conn() as conn:
            conn.execute(
                """INSERT INTO media_progress (username, file_id, position_sec, duration_sec, completed, updated_at)
                   VALUES (?,?,?,?,?,?)
                   ON CONFLICT(username, file_id) DO UPDATE SET
                     position_sec=excluded.position_sec,
                     duration_sec=excluded.duration_sec,
                     completed=excluded.completed,
                     updated_at=excluded.updated_at""",
                (u["username"].lower(), fid, round(pos, 1), round(dur, 1), completed, now_iso()),
            )
            conn.commit()
        return {"ok": True, "completed": bool(completed)}

    @router.post("/api/media/watched")
    async def media_toggle_watched(request: Request):
        u = require_user(request)
        body = await request.json()
        file_ids = body.get("file_ids") or ([body.get("file_id")] if body.get("file_id") else [])
        watched = 1 if body.get("watched", True) else 0
        with _get_conn() as conn:
            for fid in file_ids:
                if not fid:
                    continue
                conn.execute(
                    """INSERT INTO media_progress (username, file_id, position_sec, duration_sec, completed, updated_at)
                       VALUES (?,?,?,?,?,?)
                       ON CONFLICT(username, file_id) DO UPDATE SET
                         completed=excluded.completed,
                         position_sec=CASE WHEN excluded.completed=0 THEN 0 ELSE position_sec END,
                         updated_at=excluded.updated_at""",
                    (u["username"].lower(), str(fid), 0, 0, watched, now_iso()),
                )
            conn.commit()
        return {"ok": True}

    # ==================== TMDB MATCHING & METADATA EDITING ====================
    @router.post("/api/media/tmdb-search")
    async def media_tmdb_search(request: Request):
        require_user(request)
        body = await request.json()
        key = _tmdb_key()
        if not key:
            return {"ok": True, "tmdb_configured": False, "results": []}
        q = str(body.get("query") or "").strip()
        kind = str(body.get("kind") or "movie")
        year = body.get("year")
        results = _tmdb_search(q, kind, key, int(year) if year else None)
        return {"ok": True, "tmdb_configured": True, "results": results}

    @router.post("/api/media/meta")
    async def media_save_meta(request: Request):
        u = require_user(request)
        body = await request.json()
        mkey = str(body.get("media_key") or "").strip()
        if not mkey:
            raise HTTPException(status_code=400, detail="Chybí media_key")
        with _get_conn() as conn:
            conn.execute(
                """INSERT INTO media_meta (media_key, kind, title, original_title, year, overview, poster_url, backdrop_url, rating, genres_json, tmdb_id, updated_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
                   ON CONFLICT(media_key) DO UPDATE SET
                     title=excluded.title, original_title=excluded.original_title, year=excluded.year,
                     overview=excluded.overview, poster_url=excluded.poster_url, backdrop_url=excluded.backdrop_url,
                     rating=excluded.rating, genres_json=excluded.genres_json, tmdb_id=excluded.tmdb_id, updated_at=excluded.updated_at""",
                (
                    mkey,
                    str(body.get("kind") or "movie"),
                    str(body.get("title") or "Bez názvu")[:160],
                    str(body.get("original_title") or "")[:160],
                    int(body["year"]) if body.get("year") else None,
                    str(body.get("overview") or "")[:2000],
                    str(body.get("poster_url") or "")[:500],
                    str(body.get("backdrop_url") or "")[:500],
                    float(body.get("rating") or 0),
                    json.dumps(body.get("genres") or [], ensure_ascii=False),
                    int(body["tmdb_id"]) if body.get("tmdb_id") else None,
                    now_iso(),
                ),
            )
            conn.commit()
        add_audit(u["username"], "MEDIA_META_SAVE", "INFO", f"Upravena metadata pro {mkey}")
        return {"ok": True}

    @router.post("/api/media/auto-enrich")
    def media_auto_enrich(request: Request):
        u = require_user(request)
        key = _tmdb_key()
        if not key:
            raise HTTPException(status_code=400, detail="Na serveru není nastavený TMDB_API_KEY")
        lib = _scan_library(u)
        enriched = 0
        with _get_conn() as conn:
            for item in (lib["movies"] + lib["series"])[:40]:
                if item.get("tmdb_id") or item.get("poster_url"):
                    continue
                res = _tmdb_search(item["title"], item["kind"], key, item.get("year"))
                if res:
                    top = res[0]
                    conn.execute(
                        """INSERT INTO media_meta (media_key, kind, title, original_title, year, overview, poster_url, backdrop_url, rating, genres_json, tmdb_id, updated_at)
                           VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
                           ON CONFLICT(media_key) DO UPDATE SET
                             title=excluded.title, year=excluded.year, overview=excluded.overview,
                             poster_url=excluded.poster_url, backdrop_url=excluded.backdrop_url,
                             rating=excluded.rating, tmdb_id=excluded.tmdb_id, updated_at=excluded.updated_at""",
                        (
                            item["media_key"], item["kind"], top["title"] or item["title"],
                            top.get("original_title") or "", top.get("year") or item.get("year"),
                            top.get("overview") or "", top.get("poster_url") or "",
                            top.get("backdrop_url") or "", top.get("rating") or 0,
                            "[]", top.get("tmdb_id"), now_iso(),
                        ),
                    )
                    enriched += 1
            conn.commit()
        return {"ok": True, "enriched": enriched}

    # ==================== WATCHLIST & PLAYLISTY ====================
    @router.post("/api/media/collection/toggle")
    async def media_collection_toggle(request: Request):
        u = require_user(request)
        body = await request.json()
        cname = str(body.get("name") or "Můj seznam").strip()[:60]
        kind = str(body.get("kind") or "watchlist")
        item_key = str(body.get("item_key") or "").strip()
        if not item_key:
            raise HTTPException(status_code=400)
        with _get_conn() as conn:
            row = conn.execute("SELECT * FROM media_collections WHERE owner=? AND name=?", (u["username"], cname)).fetchone()
            if row:
                items = json.loads(row["items_json"] or "[]")
                if item_key in items:
                    items.remove(item_key)
                    added = False
                else:
                    items.append(item_key)
                    added = True
                conn.execute("UPDATE media_collections SET items_json=? WHERE id=?", (json.dumps(items), row["id"]))
            else:
                items = [item_key]
                added = True
                conn.execute(
                    "INSERT INTO media_collections (id, owner, name, kind, items_json, created_at) VALUES (?,?,?,?,?,?)",
                    (f"col_{uuid.uuid4().hex[:8]}", u["username"], cname, kind, json.dumps(items), now_iso()),
                )
            conn.commit()
        return {"ok": True, "added": added, "items": items}

    app.include_router(router)
