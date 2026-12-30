import os
import re
import sys
import json
import uuid
import sqlite3
import urllib.parse
import urllib.request
import urllib.error
from typing import Dict, Any, List, Optional, Tuple
from fastapi import APIRouter, Request, HTTPException, UploadFile, File, Form
from fastapi.responses import HTMLResponse, Response, RedirectResponse, StreamingResponse


VIDEO_EXTS = (".mp4", ".mkv", ".webm", ".mov", ".avi", ".m4v")
AUDIO_EXTS = (".mp3", ".flac", ".wav", ".ogg", ".m4a", ".aac", ".opus")
SUB_EXTS = (".srt", ".vtt")
IMG_EXTS = (".jpg", ".jpeg", ".png", ".webp")
MAX_OPEN_RANGE_CHUNK = 4 * 1024 * 1024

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


def _get_main_mod():
    m = sys.modules.get("main") or sys.modules.get("__main__")
    if m is None:
        import main as m
    return m


def _slugify(val: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", (val or "").lower()).strip("-") or "item"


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
    cleaned: List[str] = []
    for tok in re.split(r"\s+", s):
        if not tok:
            continue
        if tok.lower().strip("-,:;") in NOISE_TOKENS:
            break
        cleaned.append(tok)
    res = " ".join(cleaned).strip(" -–—.,")
    return (res or raw.strip()), year


def parse_video_metadata(filename: str, folder_path: str) -> Dict[str, Any]:
    stem = filename.rsplit(".", 1)[0]
    badges = _extract_badges(folder_path + "/" + stem)
    low_fp = folder_path.lower()
    is_kids_folder = any(k in low_fp for k in ("pohadk", "pohádk", "kids", "deti", "děti", "anim"))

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
        ep_title = "Epizoda " + str(episode)
        if after:
            ep_parsed, _ = _clean_title(after)
            if ep_parsed and ep_parsed.lower() not in NOISE_TOKENS:
                ep_title = ep_parsed
        return {
            "kind": "episode",
            "media_key": "tv:" + _slugify(show_title),
            "show_title": show_title,
            "season": season,
            "episode": episode,
            "title": ep_title,
            "year": year,
            "badges": badges,
            "kids_hint": is_kids_folder,
        }

    parts = [p for p in folder_path.strip("/").split("/") if p]
    if len(parts) >= 2:
        m_dir_s = re.match(r"(?i)^(?:season|s[eé]rie|[řr]ada|s)\s*(\d{1,2})$", parts[-1])
        m_ep = re.match(r"^(\d{1,3})(?:\s*[-._ ]\s*(.+))?$", stem)
        if m_dir_s and m_ep:
            season = int(m_dir_s.group(1))
            episode = int(m_ep.group(1))
            show_title, year = _clean_title(parts[-2])
            ep_raw = m_ep.group(2) or ""
            ep_title = "Epizoda " + str(episode)
            if ep_raw:
                ep_title, _ = _clean_title(ep_raw)
            return {
                "kind": "episode",
                "media_key": "tv:" + _slugify(show_title),
                "show_title": show_title,
                "season": season,
                "episode": episode,
                "title": ep_title,
                "year": year,
                "badges": badges,
                "kids_hint": is_kids_folder,
            }

    movie_title, year = _clean_title(stem)
    yr_part = str(year) if year else "x"
    return {
        "kind": "movie",
        "media_key": "movie:" + _slugify(movie_title) + "_" + yr_part,
        "title": movie_title,
        "year": year,
        "badges": badges,
        "kids_hint": is_kids_folder,
    }


def parse_audio_metadata(filename: str, folder_path: str) -> Dict[str, Any]:
    stem = filename.rsplit(".", 1)[0]
    ext = filename.rsplit(".", 1)[-1].upper() if "." in filename else "AUDIO"
    parts = [p for p in folder_path.strip("/").split("/") if p]
    track_no = 0
    work = stem
    m_tr = re.match(r"^(\d{1,3})\s*[-._ ]\s*(.+)$", stem)
    if m_tr:
        track_no = int(m_tr.group(1))
        work = m_tr.group(2).strip()
    artist = "Neznámý interpret"
    album = "Neznámé album"
    title = work
    segs = [x.strip() for x in work.split(" - ") if x.strip()]
    if len(segs) >= 3:
        artist = segs[0]
        album = segs[1]
        title = " - ".join(segs[2:])
    elif len(segs) == 2:
        artist = segs[0]
        title = segs[1]
        if parts:
            album = parts[-1]
    elif len(parts) >= 2:
        artist = parts[-2]
        album = parts[-1]
    elif len(parts) == 1:
        album = parts[-1]
    return {
        "kind": "track",
        "media_key": "album:" + _slugify(artist) + "_" + _slugify(album),
        "artist": artist,
        "album": album,
        "track_no": track_no,
        "title": title,
        "codec": ext,
    }


def _decode_subtitle_bytes(raw: bytes) -> str:
    for enc in ("utf-8-sig", "utf-8", "cp1250", "iso-8859-2", "latin-1"):
        try:
            return raw.decode(enc)
        except Exception:
            continue
    return raw.decode("utf-8", errors="ignore")


def _shift_vtt_ts(ts_str: str, offset_sec: float) -> str:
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
    out: List[str] = ["WEBVTT", ""]
    ts_re = re.compile(r"(\d{1,2}:\d{2}:\d{2}[,.]\d{3})\s*-->\s*(\d{1,2}:\d{2}:\d{2}[,.]\d{3})(.*)")
    for line in text.split("\n"):
        m = ts_re.match(line.strip())
        if m:
            t1 = _shift_vtt_ts(m.group(1), offset_sec)
            t2 = _shift_vtt_ts(m.group(2), offset_sec)
            rest = m.group(3) or ""
            out.append(t1 + " --> " + t2 + rest)
        elif line.strip() != "WEBVTT":
            out.append(line)
    return "\n".join(out) + "\n"


def detect_sub_lang(sub_name: str, video_stem: str) -> Tuple[str, str]:
    sub_stem = sub_name.rsplit(".", 1)[0]
    suffix = ""
    if sub_stem.lower().startswith(video_stem.lower()):
        suffix = sub_stem[len(video_stem) :].strip(" ._-").lower()
    code = suffix.split(".")[0].split("_")[0] if suffix else "cs"
    if not code or len(code) > 6:
        code = "cs"
    return code, LANG_NAMES.get(code, code.upper())


# ==============================================================================
# BLESKOVÝ ZERO-RAM RANGE STREAMING (LOKÁLNÍ DISK I HUGGING FACE)
# ==============================================================================
def _parse_range_header(range_header: Optional[str], total: int) -> Tuple[int, int, int]:
    if not range_header or not range_header.startswith("bytes="):
        if total > MAX_OPEN_RANGE_CHUNK:
            return 0, MAX_OPEN_RANGE_CHUNK - 1, 206
        return 0, max(0, total - 1), 200
    spec = range_header.replace("bytes=", "", 1).split(",")[0].strip()
    if "-" in spec:
        s_str, e_str = spec.split("-", 1)
    else:
        s_str, e_str = spec, ""
    start = int(s_str) if s_str else max(0, total - int(e_str))
    if e_str and s_str:
        end = int(e_str)
    else:
        end = min(total - 1, start + MAX_OPEN_RANGE_CHUNK - 1)
    start = max(0, min(start, max(0, total - 1)))
    end = max(start, min(end, max(0, total - 1)))
    return start, end, 206


def _stream_local_file_fast(path: str, media_type: str, range_header: Optional[str]) -> Response:
    total = os.path.getsize(path)
    if total == 0:
        return Response(content=b"", media_type=media_type)
    start, end, status_code = _parse_range_header(range_header, total)
    length = end - start + 1

    def _gen():
        remaining = length
        with open(path, "rb") as fp:
            fp.seek(start)
            while remaining > 0:
                chunk = fp.read(min(262144, remaining))
                if not chunk:
                    break
                remaining -= len(chunk)
                yield chunk

    headers = {
        "Accept-Ranges": "bytes",
        "Content-Length": str(length),
        "Cache-Control": "private, max-age=3600",
    }
    if status_code == 206:
        headers["Content-Range"] = "bytes " + str(start) + "-" + str(end) + "/" + str(total)
    return StreamingResponse(_gen(), status_code=status_code, media_type=media_type, headers=headers)


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _stream_hf_fast(repo_id: str, hf_path: str, repo_type: str, hf_token: str, media_type: str, range_header: Optional[str]) -> Optional[Response]:
    quoted = urllib.parse.quote(hf_path.lstrip("/"), safe="/")
    if repo_type == "dataset":
        base = "https://huggingface.co/datasets/" + repo_id + "/resolve/main/" + quoted
    else:
        base = "https://huggingface.co/" + repo_id + "/resolve/main/" + quoted

    target_url = base
    req_headers: Dict[str, str] = {"User-Agent": "VaultMedia-Stream/2.0"}
    if hf_token:
        req_headers["Authorization"] = "Bearer " + hf_token

    try:
        opener = urllib.request.build_opener(_NoRedirectHandler())
        probe_req = urllib.request.Request(base, method="HEAD", headers=req_headers)
        try:
            with opener.open(probe_req, timeout=6):
                pass
        except urllib.error.HTTPError as he:
            loc = he.headers.get("Location")
            if he.code in (301, 302, 303, 307, 308) and loc:
                target_url = loc if loc.startswith("http") else urllib.parse.urljoin(base, loc)
                req_headers = {"User-Agent": "VaultMedia-Stream/2.0"}
    except Exception:
        pass

    fwd_range = range_header
    if not fwd_range:
        fwd_range = "bytes=0-" + str(MAX_OPEN_RANGE_CHUNK - 1)
    elif fwd_range.endswith("-"):
        try:
            s_val = int(fwd_range.replace("bytes=", "", 1)[:-1])
            fwd_range = "bytes=" + str(s_val) + "-" + str(s_val + MAX_OPEN_RANGE_CHUNK - 1)
        except Exception:
            pass
    req_headers["Range"] = fwd_range

    try:
        req = urllib.request.Request(target_url, headers=req_headers, method="GET")
        upstream = urllib.request.urlopen(req, timeout=15)
    except urllib.error.HTTPError as he:
        if he.code == 416:
            return Response(status_code=416)
        return None
    except Exception:
        return None

    status_code = upstream.getcode() or 200
    resp_headers: Dict[str, str] = {"Accept-Ranges": "bytes", "Cache-Control": "private, max-age=3600"}
    for h_name in ("Content-Range", "Content-Length"):
        val = upstream.headers.get(h_name)
        if val:
            resp_headers[h_name] = val

    def _gen_hf():
        try:
            while True:
                buf = upstream.read(262144)
                if not buf:
                    break
                yield buf
        finally:
            try:
                upstream.close()
            except Exception:
                pass

    return StreamingResponse(_gen_hf(), status_code=status_code, media_type=media_type, headers=resp_headers)


# ==============================================================================
# TMDB API
# ==============================================================================
def _tmdb_get(path: str, api_key: str, params: Optional[Dict[str, str]] = None) -> Optional[Dict[str, Any]]:
    if not api_key:
        return None
    q = {"api_key": api_key}
    if params:
        q.update(params)
    url = "https://api.themoviedb.org/3" + path + "?" + urllib.parse.urlencode(q)
    try:
        req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "VaultMedia/2.0"})
        with urllib.request.urlopen(req, timeout=5.0) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def _tmdb_enrich_item(tmdb_id: int, kind: str, api_key: str) -> Dict[str, Any]:
    ep = ("/tv/" if kind in ("tv", "episode") else "/movie/") + str(tmdb_id)
    det = _tmdb_get(ep, api_key, {"language": "cs-CZ", "append_to_response": "credits,videos"})
    if not det:
        return {}
    genres = [g["name"] for g in (det.get("genres") or []) if g.get("name")][:5]
    cred = det.get("credits") or {}
    director = ""
    for c in (cred.get("crew") or []):
        if c.get("job") in ("Director", "Creator"):
            director = c.get("name", "")
            break
    if not director and det.get("created_by"):
        director = det["created_by"][0].get("name", "")
    cast = []
    for a in (cred.get("cast") or [])[:8]:
        pp = a.get("profile_path")
        cast.append({
            "name": a.get("name", ""),
            "role": a.get("character", ""),
            "photo": ("https://image.tmdb.org/t/p/w185" + pp) if pp else "",
        })
    trailer = ""
    for v in ((det.get("videos") or {}).get("results") or []):
        if v.get("site") == "YouTube" and v.get("type") in ("Trailer", "Teaser"):
            trailer = "https://www.youtube.com/embed/" + str(v.get("key", "")) + "?autoplay=1"
            break
    kids_safe = 0
    if det.get("adult") is False:
        for g in genres:
            gl = g.lower()
            if "anim" in gl or "rodinn" in gl or "family" in gl:
                kids_safe = 1
                break
    return {
        "genres": genres,
        "director": director,
        "cast": cast,
        "trailer_url": trailer,
        "kids_safe": kids_safe,
        "age_rating": 6 if kids_safe else (18 if det.get("adult") else 12),
    }


def _tmdb_search(query: str, kind: str, api_key: str, year: Optional[int] = None) -> List[Dict[str, Any]]:
    ep = "/search/tv" if kind in ("tv", "episode") else "/search/movie"
    params = {"query": query, "language": "cs-CZ", "include_adult": "false"}
    if year and ep == "/search/movie":
        params["year"] = str(year)
    data = _tmdb_get(ep, api_key, params)
    results = (data or {}).get("results") or []
    if not results and year:
        params.pop("year", None)
        data = _tmdb_get(ep, api_key, params)
        results = (data or {}).get("results") or []
    out = []
    for r in results[:8]:
        is_tv = ep == "/search/tv"
        dt = r.get("first_air_date") if is_tv else r.get("release_date")
        pp = r.get("poster_path")
        bp = r.get("backdrop_path")
        out.append({
            "tmdb_id": r.get("id"),
            "kind": "tv" if is_tv else "movie",
            "title": r.get("name") if is_tv else r.get("title"),
            "original_title": r.get("original_name") if is_tv else r.get("original_title"),
            "year": int(dt[:4]) if dt and len(dt) >= 4 else None,
            "overview": r.get("overview") or "",
            "rating": round(float(r.get("vote_average") or 0), 1),
            "poster_url": ("https://image.tmdb.org/t/p/w500" + pp) if pp else "",
            "backdrop_url": ("https://image.tmdb.org/t/p/w1280" + bp) if bp else "",
        })
    return out


# ==============================================================================
# REGISTRACE ROUTERU PRO VAULTMEDIA SERVER
# ==============================================================================
def register_media_server_api(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    STATE_LOCK = ctx["STATE_LOCK"]
    NODE_ID = ctx["NODE_ID"]
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    save_state = ctx["save_state"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]
    _read_item_bytes = ctx["_read_item_bytes"]
    _folder_path_str = ctx["_folder_path_str"]

    def _get_conn() -> sqlite3.Connection:
        data_dir = os.getenv("DATA_DIR", "/data")
        if not os.path.isdir(data_dir) or not os.access(data_dir, os.W_OK):
            data_dir = "/tmp"
        db_path = os.path.join(data_dir, "vaultgrid_ultra_" + NODE_ID + ".db")
        conn = sqlite3.connect(db_path, timeout=15, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS media_meta (
                media_key TEXT PRIMARY KEY, kind TEXT NOT NULL, title TEXT NOT NULL, original_title TEXT DEFAULT '',
                year INTEGER, overview TEXT DEFAULT '', poster_url TEXT DEFAULT '', backdrop_url TEXT DEFAULT '',
                rating REAL DEFAULT 0, genres_json TEXT DEFAULT '[]', tmdb_id INTEGER,
                age_rating INTEGER DEFAULT 0, kids_safe INTEGER DEFAULT 0,
                intro_start INTEGER DEFAULT 0, intro_end INTEGER DEFAULT 0, credits_start INTEGER DEFAULT 0,
                director TEXT DEFAULT '', cast_json TEXT DEFAULT '[]', trailer_url TEXT DEFAULT '', updated_at TEXT NOT NULL
            )
        """)
        existing_cols = {r["name"] for r in conn.execute("PRAGMA table_info(media_meta)").fetchall()}
        for col_name, col_def in (
            ("age_rating", "INTEGER DEFAULT 0"),
            ("kids_safe", "INTEGER DEFAULT 0"),
            ("intro_start", "INTEGER DEFAULT 0"),
            ("intro_end", "INTEGER DEFAULT 0"),
            ("credits_start", "INTEGER DEFAULT 0"),
            ("director", "TEXT DEFAULT ''"),
            ("cast_json", "TEXT DEFAULT '[]'"),
            ("trailer_url", "TEXT DEFAULT ''"),
        ):
            if col_name not in existing_cols:
                conn.execute("ALTER TABLE media_meta ADD COLUMN " + col_name + " " + col_def)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS media_progress (
                username TEXT NOT NULL, file_id TEXT NOT NULL, position_sec REAL DEFAULT 0,
                duration_sec REAL DEFAULT 0, completed INTEGER DEFAULT 0, updated_at TEXT NOT NULL,
                PRIMARY KEY (username, file_id)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS media_collections (
                id TEXT PRIMARY KEY, owner TEXT NOT NULL, name TEXT NOT NULL,
                kind TEXT NOT NULL, items_json TEXT DEFAULT '[]', created_at TEXT NOT NULL
            )
        """)
        conn.commit()
        return conn

    def _active_profile(request: Request, user: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if hasattr(app.state, "get_active_profile"):
            return app.state.get_active_profile(request, user)
        return {
            "id": "u_" + user["username"].lower(),
            "name": user.get("display_name") or user["username"],
            "role": "parent",
            "max_rating": 18,
            "kids_mode": False,
            "can_upload_media": True,
            "can_manage_family": True,
            "bedtime_locked": False,
            "limit_reached": False,
            "family_owner": user["username"].lower(),
        }

    def _require_profile(request: Request) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        u = require_user(request)
        prof = _active_profile(request, u)
        if not prof:
            raise HTTPException(status_code=403, detail="Vyžadován výběr profilu na /profiles")
        return u, prof

    def _require_media_admin(request: Request) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        u, prof = _require_profile(request)
        if not (prof.get("can_upload_media") or prof.get("can_manage_family")):
            raise HTTPException(status_code=403, detail="Přístup pouze pro hlavního rodiče nebo správce médií.")
        return u, prof

    def _profile_scope_key(prof: Dict[str, Any]) -> str:
        return "prof:" + str(prof["id"])

    def _tmdb_key() -> str:
        return getattr(_get_main_mod(), "TMDB_API_KEY", os.getenv("TMDB_API_KEY", "")).strip()

    def _load_meta_map(conn: sqlite3.Connection) -> Dict[str, Dict[str, Any]]:
        out = {}
        for r in conn.execute("SELECT * FROM media_meta").fetchall():
            d = dict(r)
            for jf, key in (("genres_json", "genres"), ("cast_json", "cast")):
                try:
                    d[key] = json.loads(d.get(jf) or "[]")
                except Exception:
                    d[key] = []
            out[d["media_key"]] = d
        return out

    def _load_progress_map(conn: sqlite3.Connection, scope_key: str) -> Dict[str, Dict[str, Any]]:
        rows = conn.execute("SELECT * FROM media_progress WHERE username=?", (scope_key,)).fetchall()
        return {r["file_id"]: dict(r) for r in rows}

    def _scan_library(u: Dict[str, Any], prof: Dict[str, Any], apply_parental_filter: bool = True) -> Dict[str, Any]:
        _m = _get_main_mod()
        fam_owner = prof.get("family_owner", "")
        can_access = getattr(_m, "can_access_item", lambda usr, it: True)
        all_files = []
        for f in STATE.get("files", []):
            if f.get("type") == "file" and not f.get("trashed") and not f.get("encrypted"):
                if bool(fam_owner) or can_access(u, f):
                    all_files.append(f)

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
                folder_lrc[(pid, low.rsplit(".", 1)[0])] = f["id"]

        scope_key = _profile_scope_key(prof)
        max_rating = int(prof.get("max_rating", 18))
        kids_only = bool(prof.get("kids_mode", False))
        with _get_conn() as conn:
            meta_map = _load_meta_map(conn)
            prog_map = _load_progress_map(conn, scope_key)

        movies, series_map, albums_map, tracks_all = [], {}, {}, []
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
                            "id": sf["id"], "name": sf["name"], "lang": code,
                            "label": lbl, "url": "/api/media/subtitles/" + sf["id"] + ".vtt",
                        })
                prog = prog_map.get(f["id"]) or {}
                mkey = parsed["media_key"]
                meta = meta_map.get(mkey, {})
                default_age = 0 if parsed.get("kids_hint") else 12
                age_rating = int(meta["age_rating"]) if meta.get("age_rating") is not None else default_age
                kids_safe = bool(meta.get("kids_safe") or parsed.get("kids_hint"))
                if apply_parental_filter:
                    if age_rating > max_rating:
                        continue
                    if kids_only and not kids_safe and age_rating > 6:
                        continue
                stream_url = "/api/media/stream/" + f["id"]
                if parsed["kind"] == "movie":
                    movies.append({
                        "file_id": f["id"], "media_key": mkey, "kind": "movie", "filename": f["name"], "folder": fpath,
                        "title": meta.get("title") or parsed["title"], "year": meta.get("year") or parsed.get("year"),
                        "overview": meta.get("overview") or "", "poster_url": meta.get("poster_url") or "",
                        "backdrop_url": meta.get("backdrop_url") or "", "rating": meta.get("rating") or 0,
                        "genres": meta.get("genres") or [], "director": meta.get("director") or "",
                        "cast": meta.get("cast") or [], "trailer_url": meta.get("trailer_url") or "",
                        "tmdb_id": meta.get("tmdb_id"), "age_rating": age_rating, "kids_safe": kids_safe,
                        "intro_start": int(meta.get("intro_start") or 0), "intro_end": int(meta.get("intro_end") or 0),
                        "credits_start": int(meta.get("credits_start") or 0), "badges": parsed["badges"],
                        "size_bytes": int(f.get("size_bytes", 0)), "stream_url": stream_url,
                        "subtitles": subs, "progress": prog, "created_at": f.get("created_at") or "",
                    })
                else:
                    sh = series_map.setdefault(mkey, {
                        "media_key": mkey, "kind": "tv", "title": meta.get("title") or parsed["show_title"],
                        "year": meta.get("year") or parsed.get("year"), "overview": meta.get("overview") or "",
                        "poster_url": meta.get("poster_url") or "", "backdrop_url": meta.get("backdrop_url") or "",
                        "rating": meta.get("rating") or 0, "genres": meta.get("genres") or [],
                        "director": meta.get("director") or "", "cast": meta.get("cast") or [],
                        "trailer_url": meta.get("trailer_url") or "", "tmdb_id": meta.get("tmdb_id"),
                        "age_rating": age_rating, "kids_safe": kids_safe,
                        "intro_start": int(meta.get("intro_start") or 0), "intro_end": int(meta.get("intro_end") or 0),
                        "seasons": {}, "episodes_count": 0, "watched_count": 0, "created_at": f.get("created_at") or "",
                    })
                    sh["seasons"].setdefault(str(parsed["season"]), []).append({
                        "file_id": f["id"], "filename": f["name"], "season": parsed["season"], "episode": parsed["episode"],
                        "title": parsed["title"], "badges": parsed["badges"], "size_bytes": int(f.get("size_bytes", 0)),
                        "stream_url": stream_url, "subtitles": subs, "progress": prog,
                        "intro_start": int(meta.get("intro_start") or 0), "intro_end": int(meta.get("intro_end") or 0),
                        "created_at": f.get("created_at") or "",
                    })
                    sh["episodes_count"] += 1
                    if prog.get("completed"):
                        sh["watched_count"] += 1
            elif low.endswith(AUDIO_EXTS):
                parsed = parse_audio_metadata(f["name"], fpath)
                lrc_id = folder_lrc.get((pid, low.rsplit(".", 1)[0]))
                imgs = folder_images.get(pid, [])
                cover_file = None
                if imgs:
                    for im in imgs:
                        if im["name"].lower().startswith(("cover", "folder", "front", "album")):
                            cover_file = im
                            break
                    if not cover_file:
                        cover_file = imgs[0]
                akey = parsed["media_key"]
                meta = meta_map.get(akey, {})
                cover_url = meta.get("poster_url") or (("/api/media/stream/" + cover_file["id"]) if cover_file else "")
                tr_obj = {
                    "file_id": f["id"], "media_key": akey, "title": parsed["title"], "artist": parsed["artist"],
                    "album": parsed["album"], "track_no": parsed["track_no"], "codec": parsed["codec"],
                    "size_bytes": int(f.get("size_bytes", 0)), "stream_url": "/api/media/stream/" + f["id"],
                    "cover_url": cover_url, "lrc_url": ("/api/media/lyrics/" + lrc_id) if lrc_id else "", "folder": fpath,
                }
                tracks_all.append(tr_obj)
                alb = albums_map.setdefault(akey, {
                    "media_key": akey, "kind": "album", "title": meta.get("title") or parsed["album"],
                    "artist": parsed["artist"], "cover_url": cover_url, "codec": parsed["codec"], "tracks": [],
                })
                if cover_url and not alb["cover_url"]:
                    alb["cover_url"] = cover_url
                alb["tracks"].append(tr_obj)

        series_list = []
        for sh in series_map.values():
            new_seasons = {}
            for sk in sorted(sh["seasons"].keys(), key=lambda x: int(x)):
                new_seasons[sk] = sorted(sh["seasons"][sk], key=lambda e: (e["episode"], e["filename"]))
            sh["seasons"] = new_seasons
            sh["seasons_count"] = len(new_seasons)
            series_list.append(sh)
        albums_list = []
        for alb in albums_map.values():
            alb["tracks"].sort(key=lambda t: (t["track_no"] or 999, t["title"]))
            alb["tracks_count"] = len(alb["tracks"])
            albums_list.append(alb)
        movies.sort(key=lambda m: m.get("created_at", ""), reverse=True)
        series_list.sort(key=lambda s: s.get("title", "").lower())
        albums_list.sort(key=lambda a: (a.get("artist", "").lower(), a.get("title", "").lower()))
        return {"movies": movies, "series": series_list, "albums": albums_list, "tracks": tracks_all, "tmdb_configured": bool(_tmdb_key())}

    @router.get("/api/media/stream/{file_id}")
    def media_stream(file_id: str, request: Request):
        _m = _get_main_mod()
        u, prof = _require_profile(request)
        if not prof.get("can_manage_family") and (prof.get("bedtime_locked") or prof.get("limit_reached")):
            raise HTTPException(status_code=403, detail="Přehrávání uzamčeno rodičovskou kontrolou")

        item = next((f for f in STATE.get("files", []) if f["id"] == file_id and f.get("type") == "file"), None)
        if not item:
            raise HTTPException(status_code=404, detail="Médium nenalezeno")
        fam_owner = prof.get("family_owner", "")
        can_access = getattr(_m, "can_access_item", lambda usr, it: True)
        if not fam_owner and not can_access(u, item):
            raise HTTPException(status_code=403)
        if item.get("is_delta"):
            return RedirectResponse(url="/api/delta/stream/" + file_id, status_code=307)

        mime = item.get("mime") or "application/octet-stream"
        range_hdr = request.headers.get("Range")

        lp = item.get("local_path")
        if lp and os.path.exists(lp):
            return _stream_local_file_fast(lp, mime, range_hdr)

        hf_token = getattr(_m, "HF_TOKEN", os.getenv("HF_TOKEN", "")).strip()
        hf_type = getattr(_m, "HF_REPO_TYPE", os.getenv("HF_REPO_TYPE", "dataset")).strip()
        for repo_try, path_try in ((item.get("hf_repo"), item.get("hf_path")), (item.get("mirror_repo"), item.get("mirror_path"))):
            if repo_try and path_try:
                resp = _stream_hf_fast(repo_try, path_try, hf_type, hf_token, mime, range_hdr)
                if resp is not None:
                    return resp

        if "inline_content" in item and item["inline_content"] is not None:
            return Response(content=item["inline_content"].encode("utf-8"), media_type=mime)
        raise HTTPException(status_code=404, detail="Stream není dostupný")

    @router.get("/api/media/subtitles/{file_id}.vtt")
    def media_subtitle_vtt(file_id: str, request: Request, offset: float = 0.0):
        require_user(request)
        item = next((f for f in STATE.get("files", []) if f["id"] == file_id and f.get("type") == "file"), None)
        if not item:
            raise HTTPException(status_code=404)
        return Response(content=convert_to_vtt(_read_item_bytes(item), offset_sec=offset), media_type="text/vtt; charset=utf-8")

    @router.post("/api/media/subtitles/upload")
    async def media_subtitle_upload(request: Request, video_file_id: str = Form(...), lang: str = Form("cs"), file: UploadFile = File(...)):
        _m = _get_main_mod()
        u, _ = _require_media_admin(request)
        vid = next((f for f in STATE.get("files", []) if f["id"] == video_file_id and f.get("type") == "file"), None)
        if not vid:
            raise HTTPException(status_code=404, detail="Video nenalezeno")
        raw = await file.read()
        ext = "vtt" if (file.filename or "").lower().endswith(".vtt") else "srt"
        v_stem = vid["name"].rsplit(".", 1)[0]
        clean_lang = re.sub(r"[^a-z]", "", (lang or "cs").lower())[:4] or "cs"
        sub_name = v_stem + "." + clean_lang + "." + ext
        fid = "file_" + uuid.uuid4().hex[:8]
        blob_dir = getattr(_m, "LOCAL_BLOB_DIR", "/tmp")
        os.makedirs(blob_dir, exist_ok=True)
        local_path = os.path.join(blob_dir, fid + "_" + sub_name)
        with open(local_path, "wb") as fp:
            fp.write(raw)
        upload_raid = ctx.get("_upload_blob_with_raid1")
        is_raid = ctx.get("is_folder_raid1")
        pid = vid.get("parent_id")
        hf_info = upload_raid(local_path, fid, sub_name, raid1=is_raid(pid) if is_raid else False) if upload_raid else {}
        with STATE_LOCK:
            STATE["files"].append({
                "id": fid, "name": sub_name, "type": "file", "mime": "text/vtt" if ext == "vtt" else "application/x-subrip",
                "parent_id": pid, "slug": _slugify(sub_name), "locked": False, "encrypted": False, "trashed": False,
                "acl": vid.get("acl", "private"), "allowed_users": list(vid.get("allowed_users", [])),
                "tags": ["subtitles"], "share_token": uuid.uuid4().hex[:10], "size_bytes": len(raw),
                "hf_repo": hf_info.get("hf_repo", ""), "hf_path": hf_info.get("hf_path", ""),
                "local_path": local_path, "versions": [], "created_at": now_iso(), "updated_at": now_iso(),
            })
        save_state(STATE, sync_hf=True)
        add_audit(u["username"], "MEDIA_SUB_UPLOAD", "INFO", "Nahrány titulky: " + sub_name)
        return {"ok": True, "id": fid, "name": sub_name, "url": "/api/media/subtitles/" + fid + ".vtt"}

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
                sec = int(m.group(1)) * 60 + int(m.group(2)) + int(m.group(3) or 0) / 100.0
                lines.append({"time": round(sec, 2), "text": m.group(4)})
        return {"ok": True, "raw": text, "lines": lines}

    @router.get("/api/media/home")
    def media_home(request: Request):
        u, prof = _require_profile(request)
        lib = _scan_library(u, prof, apply_parental_filter=True)
        movies, series, albums = lib["movies"], lib["series"], lib["albums"]
        continue_watching, up_next = [], []
        for m in movies:
            p = m.get("progress") or {}
            if p.get("position_sec", 0) > 5 and not p.get("completed"):
                continue_watching.append({
                    "kind": "movie", "media_key": m["media_key"], "file_id": m["file_id"],
                    "title": m["title"], "subtitle": str(m.get("year") or "Film"),
                    "poster_url": m.get("poster_url") or "", "backdrop_url": m.get("backdrop_url") or "",
                    "progress": p, "updated_at": p.get("updated_at") or "",
                })
        for sh in series:
            all_eps = []
            for sk in sorted(sh["seasons"].keys(), key=lambda x: int(x)):
                all_eps.extend(sh["seasons"][sk])
            if not all_eps:
                continue
            in_prog = [e for e in all_eps if (e.get("progress") or {}).get("position_sec", 0) > 5 and not (e.get("progress") or {}).get("completed")]
            if in_prog:
                ep = in_prog[-1]
                ep_code = "S%02dE%02d" % (ep["season"], ep["episode"])
                continue_watching.append({
                    "kind": "episode", "media_key": sh["media_key"], "file_id": ep["file_id"],
                    "title": sh["title"], "subtitle": ep_code + " • " + ep["title"],
                    "poster_url": sh.get("poster_url") or "", "backdrop_url": sh.get("backdrop_url") or "",
                    "progress": ep["progress"], "updated_at": ep["progress"].get("updated_at") or "",
                })
            elif any((e.get("progress") or {}).get("completed") for e in all_eps):
                nxt = next((e for e in all_eps if not (e.get("progress") or {}).get("completed")), None)
                if nxt:
                    nxt_code = "S%02dE%02d" % (nxt["season"], nxt["episode"])
                    up_next.append({
                        "kind": "episode", "media_key": sh["media_key"], "file_id": nxt["file_id"],
                        "title": sh["title"], "subtitle": "Další: " + nxt_code + " • " + nxt["title"],
                        "poster_url": sh.get("poster_url") or "", "backdrop_url": sh.get("backdrop_url") or "",
                    })
        continue_watching.sort(key=lambda x: x.get("updated_at", ""), reverse=True)
        hero = continue_watching[0] if continue_watching else None
        if not hero and movies:
            m0 = movies[0]
            b_txt = " ".join(m0.get("badges") or [])
            sub_txt = m0.get("overview") or (str(m0.get("year") or "") + " • " + b_txt)
            hero = {
                "kind": "movie", "media_key": m0["media_key"], "file_id": m0["file_id"],
                "title": m0["title"], "subtitle": sub_txt,
                "poster_url": m0.get("poster_url") or "", "backdrop_url": m0.get("backdrop_url") or "",
                "rating": m0.get("rating") or 0,
            }
        elif not hero and series:
            s0 = series[0]
            ep0 = next((eps[0] for eps in s0["seasons"].values() if eps), None)
            sub_txt = s0.get("overview") or (str(s0["seasons_count"]) + " řad • " + str(s0["episodes_count"]) + " epizod")
            hero = {
                "kind": "tv", "media_key": s0["media_key"], "file_id": ep0["file_id"] if ep0 else "",
                "title": s0["title"], "subtitle": sub_txt,
                "poster_url": s0.get("poster_url") or "", "backdrop_url": s0.get("backdrop_url") or "",
                "rating": s0.get("rating") or 0,
            }
        with _get_conn() as conn:
            cols = [dict(r) for r in conn.execute("SELECT * FROM media_collections WHERE owner=? ORDER BY created_at DESC", (_profile_scope_key(prof),)).fetchall()]
            for c in cols:
                c["items"] = json.loads(c.get("items_json") or "[]")
        return {
            "ok": True, "active_profile": prof, "hero": hero,
            "continue_watching": continue_watching[:12], "up_next": up_next[:12],
            "recent_movies": movies[:18], "recent_series": series[:18], "recent_albums": albums[:18],
            "collections": cols, "tmdb_configured": lib["tmdb_configured"],
            "stats": {
                "movies": len(movies), "series": len(series),
                "episodes": sum(s["episodes_count"] for s in series),
                "albums": len(albums), "tracks": len(lib["tracks"]),
            },
        }

    @router.get("/api/media/library")
    def media_library(request: Request):
        u, prof = _require_profile(request)
        lib = _scan_library(u, prof, apply_parental_filter=True)
        with _get_conn() as conn:
            cols = [dict(r) for r in conn.execute("SELECT * FROM media_collections WHERE owner=? ORDER BY created_at DESC", (_profile_scope_key(prof),)).fetchall()]
            for c in cols:
                c["items"] = json.loads(c.get("items_json") or "[]")
        lib["collections"] = cols
        lib["active_profile"] = prof
        return {"ok": True, **lib}

    @router.post("/api/media/progress")
    async def media_save_progress(request: Request):
        _, prof = _require_profile(request)
        body = await request.json()
        fid = str(body.get("file_id") or "").strip()
        pos = max(0.0, float(body.get("position") or 0.0))
        dur = max(0.0, float(body.get("duration") or 0.0))
        completed = 1 if (body.get("completed") or (dur > 30 and pos / dur >= 0.90)) else 0
        if not fid:
            raise HTTPException(status_code=400)
        with _get_conn() as conn:
            conn.execute(
                "INSERT INTO media_progress (username, file_id, position_sec, duration_sec, completed, updated_at) VALUES (?,?,?,?,?,?) ON CONFLICT(username, file_id) DO UPDATE SET position_sec=excluded.position_sec, duration_sec=excluded.duration_sec, completed=excluded.completed, updated_at=excluded.updated_at",
                (_profile_scope_key(prof), fid, round(pos, 1), round(dur, 1), completed, now_iso()),
            )
            conn.commit()
        return {"ok": True, "completed": bool(completed)}

    @router.post("/api/media/watched")
    async def media_toggle_watched(request: Request):
        _, prof = _require_profile(request)
        body = await request.json()
        file_ids = body.get("file_ids") or ([body.get("file_id")] if body.get("file_id") else [])
        watched = 1 if body.get("watched", True) else 0
        with _get_conn() as conn:
            for fid in file_ids:
                if fid:
                    conn.execute(
                        "INSERT INTO media_progress (username, file_id, position_sec, duration_sec, completed, updated_at) VALUES (?,?,?,?,?,?) ON CONFLICT(username, file_id) DO UPDATE SET completed=excluded.completed, position_sec=CASE WHEN excluded.completed=0 THEN 0 ELSE position_sec END, updated_at=excluded.updated_at",
                        (_profile_scope_key(prof), str(fid), 0, 0, watched, now_iso()),
                    )
            conn.commit()
        return {"ok": True}

    @router.post("/api/media/collection/toggle")
    async def media_collection_toggle(request: Request):
        _, prof = _require_profile(request)
        body = await request.json()
        cname = str(body.get("name") or "Můj seznam").strip()[:60]
        kind = str(body.get("kind") or "watchlist")
        item_key = str(body.get("item_key") or "").strip()
        if not item_key:
            raise HTTPException(status_code=400)
        scope_key = _profile_scope_key(prof)
        with _get_conn() as conn:
            row = conn.execute("SELECT * FROM media_collections WHERE owner=? AND name=?", (scope_key, cname)).fetchone()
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
                    ("col_" + uuid.uuid4().hex[:8], scope_key, cname, kind, json.dumps(items), now_iso()),
                )
            conn.commit()
        return {"ok": True, "added": added, "items": items}

    @router.get("/api/media/studio/overview")
    def media_studio_overview(request: Request):
        u, prof = _require_media_admin(request)
        lib = _scan_library(u, prof, apply_parental_filter=False)
        total_bytes = sum(m["size_bytes"] for m in lib["movies"])
        for s in lib["series"]:
            for eps in s["seasons"].values():
                for ep in eps:
                    total_bytes += ep["size_bytes"]
        total_bytes += sum(t["size_bytes"] for t in lib["tracks"])
        return {"ok": True, "profile": prof, "total_bytes": total_bytes, **lib}

    @router.post("/api/media/tmdb-search")
    async def media_tmdb_search(request: Request):
        _require_media_admin(request)
        body = await request.json()
        key = _tmdb_key()
        if not key:
            return {"ok": True, "tmdb_configured": False, "results": []}
        yr = int(body["year"]) if body.get("year") else None
        return {"ok": True, "tmdb_configured": True, "results": _tmdb_search(str(body.get("query") or "").strip(), str(body.get("kind") or "movie"), key, yr)}

    @router.post("/api/media/meta")
    async def media_save_meta(request: Request):
        u, _ = _require_media_admin(request)
        body = await request.json()
        mkey = str(body.get("media_key") or "").strip()
        if not mkey:
            raise HTTPException(status_code=400, detail="Chybí media_key")
        extra = {}
        if body.get("tmdb_id") and _tmdb_key() and not body.get("cast"):
            extra = _tmdb_enrich_item(int(body["tmdb_id"]), str(body.get("kind") or "movie"), _tmdb_key())
        age_rating = int(body["age_rating"]) if body.get("age_rating") is not None else int(extra.get("age_rating", 0))
        kids_safe = 1 if (body.get("kids_safe") if "kids_safe" in body else extra.get("kids_safe", 0)) else 0
        with _get_conn() as conn:
            conn.execute(
                """INSERT INTO media_meta (media_key, kind, title, original_title, year, overview, poster_url, backdrop_url, rating, genres_json, tmdb_id, age_rating, kids_safe, intro_start, intro_end, credits_start, director, cast_json, trailer_url, updated_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                   ON CONFLICT(media_key) DO UPDATE SET title=excluded.title, original_title=excluded.original_title, year=excluded.year, overview=excluded.overview, poster_url=excluded.poster_url, backdrop_url=excluded.backdrop_url, rating=excluded.rating, genres_json=excluded.genres_json, tmdb_id=excluded.tmdb_id, age_rating=excluded.age_rating, kids_safe=excluded.kids_safe, intro_start=excluded.intro_start, intro_end=excluded.intro_end, credits_start=excluded.credits_start, director=excluded.director, cast_json=excluded.cast_json, trailer_url=excluded.trailer_url, updated_at=excluded.updated_at""",
                (
                    mkey, str(body.get("kind") or "movie"), str(body.get("title") or "Bez názvu")[:160],
                    str(body.get("original_title") or "")[:160], int(body["year"]) if body.get("year") else None,
                    str(body.get("overview") or "")[:2000], str(body.get("poster_url") or "")[:500],
                    str(body.get("backdrop_url") or "")[:500], float(body.get("rating") or 0),
                    json.dumps(body.get("genres") or extra.get("genres") or [], ensure_ascii=False),
                    int(body["tmdb_id"]) if body.get("tmdb_id") else None, age_rating, kids_safe,
                    int(body.get("intro_start") or 0), int(body.get("intro_end") or 0), int(body.get("credits_start") or 0),
                    str(body.get("director") or extra.get("director") or "")[:120],
                    json.dumps(body.get("cast") or extra.get("cast") or [], ensure_ascii=False),
                    str(body.get("trailer_url") or extra.get("trailer_url") or "")[:300], now_iso(),
                ),
            )
            conn.commit()
        add_audit(u["username"], "MEDIA_META_SAVE", "INFO", "Upravena metadata " + mkey)
        return {"ok": True}

    @router.post("/api/media/auto-enrich")
    def media_auto_enrich(request: Request):
        u, prof = _require_media_admin(request)
        key = _tmdb_key()
        if not key:
            raise HTTPException(status_code=400, detail="Na serveru není nastavený TMDB_API_KEY")
        lib = _scan_library(u, prof, apply_parental_filter=False)
        enriched = 0
        with _get_conn() as conn:
            for item in (lib["movies"] + lib["series"])[:40]:
                if item.get("tmdb_id") or item.get("poster_url"):
                    continue
                res = _tmdb_search(item["title"], item["kind"], key, item.get("year"))
                if res:
                    top = res[0]
                    extra = _tmdb_enrich_item(int(top["tmdb_id"]), item["kind"], key)
                    conn.execute(
                        """INSERT INTO media_meta (media_key, kind, title, original_title, year, overview, poster_url, backdrop_url, rating, genres_json, tmdb_id, age_rating, kids_safe, director, cast_json, trailer_url, updated_at)
                           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                           ON CONFLICT(media_key) DO UPDATE SET title=excluded.title, year=excluded.year, overview=excluded.overview, poster_url=excluded.poster_url, backdrop_url=excluded.backdrop_url, rating=excluded.rating, genres_json=excluded.genres_json, tmdb_id=excluded.tmdb_id, age_rating=excluded.age_rating, kids_safe=excluded.kids_safe, director=excluded.director, cast_json=excluded.cast_json, trailer_url=excluded.trailer_url, updated_at=excluded.updated_at""",
                        (
                            item["media_key"], item["kind"], top["title"] or item["title"],
                            top.get("original_title") or "", top.get("year") or item.get("year"),
                            top.get("overview") or "", top.get("poster_url") or "",
                            top.get("backdrop_url") or "", top.get("rating") or 0,
                            json.dumps(extra.get("genres") or [], ensure_ascii=False), top.get("tmdb_id"),
                            extra.get("age_rating", 12), extra.get("kids_safe", 0), extra.get("director", ""),
                            json.dumps(extra.get("cast") or [], ensure_ascii=False), extra.get("trailer_url", ""), now_iso(),
                        ),
                    )
                    enriched += 1
            conn.commit()
        return {"ok": True, "enriched": enriched}

    @router.delete("/api/media/file/{file_id}")
    def media_delete_file(file_id: str, request: Request):
        u, _ = _require_media_admin(request)
        with STATE_LOCK:
            for f in STATE.get("files", []):
                if f["id"] == file_id:
                    f["trashed"] = True
                    f["updated_at"] = now_iso()
        save_state(STATE, sync_hf=True)
        add_audit(u["username"], "MEDIA_DELETE", "WARN", "Soubor " + file_id + " přesunut do koše")
        return {"ok": True}

    @router.get("/media/studio", response_class=HTMLResponse)
    def media_studio_page(request: Request):
        u = current_user(request)
        if not u:
            return RedirectResponse(url="/", status_code=302)
        prof = _active_profile(request, u)
        if not prof or not (prof.get("can_upload_media") or prof.get("can_manage_family")):
            return RedirectResponse(url="/profiles?next=/media/studio", status_code=302)
        return HTMLResponse(MEDIA_STUDIO_HTML)

    app.include_router(router)


MEDIA_STUDIO_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>VaultMedia Studio — Správa pro Rodiče & Adminy</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@500;600;700;800;900&family=JetBrains+Mono:wght@500;600&display=swap" rel="stylesheet">
  <style>
    :root { --bg:#05070C; --card:#0D121E; --border:rgba(255,255,255,0.09); --text:#F8FAFC; --muted:#94A3B8; --amber:#E5A00D; --cyan:#38BDF8; --ok:#22C55E; --bad:#EF4444; }
    * { box-sizing:border-box; }
    body { margin:0; background:var(--bg); color:var(--text); font-family:Inter,system-ui,sans-serif; padding:24px; }
    .mono { font-family:'JetBrains Mono', monospace; }
    .wrap { max-width:1240px; margin:0 auto; }
    .card { background:var(--card); border:1px solid var(--border); border-radius:20px; padding:22px; margin-bottom:16px; }
    .btn { padding:9px 14px; border-radius:10px; border:1px solid var(--border); background:rgba(255,255,255,0.06); color:#fff; font-weight:700; font-size:12.5px; cursor:pointer; text-decoration:none; display:inline-flex; align-items:center; gap:6px; }
    .btn-amber { background:linear-gradient(135deg,var(--amber),#F97316); color:#090B10; border:none; font-weight:800; }
    .btn-pri { background:linear-gradient(135deg,var(--cyan),#6366F1); border:none; }
    .btn-bad { background:rgba(239,68,68,0.16); color:#fca5a5; border-color:rgba(239,68,68,0.35); }
    .inp, .sel, .txt { width:100%; padding:10px 12px; border-radius:10px; background:#03050a; border:1px solid rgba(255,255,255,0.14); color:#fff; font-size:13px; margin-bottom:9px; outline:none; }
    .pill { padding:3px 9px; border-radius:99px; font-size:10.5px; font-weight:800; background:rgba(229,160,13,0.16); color:var(--amber); }
    .pill.ok { background:rgba(34,197,94,0.15); color:var(--ok); }
    .grid-2 { display:grid; grid-template-columns:1fr 1.2fr; gap:16px; }
    @media (max-width:940px) { .grid-2 { grid-template-columns:1fr; } }
    .modal-bg { position:fixed; inset:0; background:rgba(2,4,10,0.82); backdrop-filter:blur(10px); display:none; place-items:center; z-index:100; padding:16px; }
    .modal-bg.open { display:grid; }
    .modal { width:min(620px,95vw); max-height:90vh; overflow:auto; background:var(--card); border:1px solid rgba(255,255,255,0.16); border-radius:20px; padding:24px; }
  </style>
</head>
<body>
  <div class="wrap">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:20px; flex-wrap:wrap; gap:12px;">
      <div>
        <span class="pill">POUZE RODIČ / SPRÁVCE MÉDIÍ</span>
        <h1 style="margin:6px 0 4px; font-size:24px; font-weight:900;">VaultMedia Studio — Správa knihovny</h1>
        <div style="font-size:13px; color:var(--muted);">Nahrávání 4K filmů, seriálů a hudby, věkové limity (0+–18+), titulky a časování Skip Intro</div>
      </div>
      <div style="display:flex; gap:8px; flex-wrap:wrap;">
        <button class="btn btn-pri" onclick="autoEnrich()">Doplnit vše z TMDB</button>
        <a class="btn" href="/family">Rodina & PINy</a>
        <a class="btn btn-amber" href="/media">Otevřít Kino /media</a>
        <a class="btn" href="/">← VaultGrid OS</a>
      </div>
    </div>
    <div class="grid-2">
      <div class="card">
        <h3 style="margin:0 0 10px;">Nahrát nové filmy, seriály, hudbu & .SRT</h3>
        <select class="sel" id="up-folder"><option value="">Kořen (/)</option></select>
        <div style="display:flex; gap:6px; margin-bottom:10px;"><input class="inp" id="up-new-fld" placeholder="Nová složka (např. Pohádky)" style="margin:0;"><button class="btn" onclick="mkFld()">Vytvořit</button></div>
        <div id="up-drop" onclick="document.getElementById('up-f').click()" style="border:2px dashed rgba(229,160,13,0.45); border-radius:16px; padding:32px 16px; text-align:center; cursor:pointer; background:rgba(229,160,13,0.04);"><strong>Klikni nebo sem přetáhni média (.mp4, .mkv, .flac, .srt)</strong><input id="up-f" type="file" multiple style="display:none;" onchange="doUpload(this.files)"></div>
        <div id="up-prog" style="display:none; margin-top:12px;"><div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:4px;"><strong id="up-st">Nahrávám...</strong><span class="mono" id="up-pct">0%</span></div><div style="height:7px;background:#03050a;border-radius:99px;overflow:hidden;"><div id="up-bar" style="height:100%;width:0%;background:var(--amber);"></div></div></div>
      </div>
      <div class="card">
        <h3 style="margin:0 0 12px;">Přehled knihovny</h3>
        <div id="st-kpis" style="display:grid; grid-template-columns:repeat(2,1fr); gap:10px; margin-bottom:14px;"></div>
        <input class="inp" id="st-q" placeholder="Filtrovat filmy a seriály..." oninput="renderCatalog()">
        <div id="st-list" style="max-height:360px; overflow-y:auto;"></div>
      </div>
    </div>
  </div>
  <div class="modal-bg" id="ed-bg" onclick="if(event.target===this)this.classList.remove('open')"><div class="modal" id="ed-box"></div></div>
  <script>
    let DATA = { movies:[], series:[], albums:[] };
    function esc(s) { return String(s||'').replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    function fmtB(n) { return (n/(1024*1024*1024)>=1 ? (n/(1024*1024*1024)).toFixed(2)+' GB' : (n/(1024*1024)).toFixed(1)+' MB'); }
    async function load() {
      const [ov, boot] = await Promise.all([(await fetch('/api/media/studio/overview')).json(), (await fetch('/api/bootstrap')).json()]);
      DATA = ov;
      document.getElementById('up-folder').innerHTML = '<option value="">Kořen (/)</option>' + (boot.files||[]).filter(f=>f.type==='folder'&&!f.trashed).map(f=>`<option value="${esc(f.id)}">${esc(f.name)}</option>`).join('');
      document.getElementById('st-kpis').innerHTML = `<div style="padding:12px;border-radius:12px;background:rgba(255,255,255,0.03);border:1px solid var(--border);"><strong>${(ov.movies||[]).length} Filmů</strong></div><div style="padding:12px;border-radius:12px;background:rgba(255,255,255,0.03);border:1px solid var(--border);"><strong>${(ov.series||[]).length} Seriálů</strong></div><div style="padding:12px;border-radius:12px;background:rgba(255,255,255,0.03);border:1px solid var(--border);"><strong>${(ov.albums||[]).length} Alb Hi-Fi</strong></div><div style="padding:12px;border-radius:12px;background:rgba(255,255,255,0.03);border:1px solid var(--border);"><strong class="mono">${fmtB(ov.total_bytes||0)}</strong></div>`;
      renderCatalog();
    }
    function renderCatalog() {
      const q = (document.getElementById('st-q').value || '').trim().toLowerCase();
      document.getElementById('st-list').innerHTML = [...(DATA.movies||[]), ...(DATA.series||[])].filter(x=>!q||x.title.toLowerCase().includes(q)).map(it=>`<div style="display:flex;justify-content:space-between;align-items:center;padding:10px;border:1px solid var(--border);border-radius:12px;margin-bottom:7px;gap:10px;"><div style="min-width:0;"><strong>${esc(it.title)}</strong><div style="font-size:11px;color:var(--muted);"><span class="pill ${it.kids_safe?'ok':''}">${it.age_rating}+ ${it.kids_safe?'• DĚTI':''}</span> ${it.kind==='tv'?it.episodes_count+' epizod':fmtB(it.size_bytes)}</div></div><div style="display:flex;gap:5px;"><button class="btn" style="padding:5px 10px;font-size:11.5px;" onclick="editItem('${esc(it.media_key)}')">Nastavení</button>${it.file_id?`<button class="btn btn-bad" style="padding:5px 10px;font-size:11.5px;" onclick="delFile('${esc(it.file_id)}')">Smazat</button>`:''}</div></div>`).join('') || '<div style="color:var(--muted);">Žádná videa.</div>';
    }
    function editItem(mkey) {
      const it = [...(DATA.movies||[]), ...(DATA.series||[])].find(x=>x.media_key===mkey); if(!it) return;
      document.getElementById('ed-box').innerHTML = `<h3 style="margin:0 0 12px;">Správa: ${esc(it.title)}</h3>${DATA.tmdb_configured?`<div style="display:flex;gap:6px;margin-bottom:8px;"><input class="inp" id="tm-q" value="${esc(it.title)}" style="margin:0;"><button class="btn btn-pri" onclick="findTmdb('${esc(mkey)}','${esc(it.kind)}')">TMDB</button></div><div id="tm-out" style="max-height:140px;overflow:auto;margin-bottom:8px;"></div>`:''}<input class="inp" id="e-title" value="${esc(it.title)}"><div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;"><select class="sel" id="e-age">${[0,6,12,15,18].map(v=>`<option value="${v}" ${it.age_rating===v?'selected':''}>${v}+ let</option>`).join('')}</select><input class="inp" id="e-year" value="${it.year||''}" placeholder="Rok"></div><label style="display:flex;gap:8px;margin-bottom:10px;"><input type="checkbox" id="e-kids" ${it.kids_safe?'checked':''}> Bezpečné pro děti</label><div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;"><input class="inp mono" id="e-is" type="number" value="${it.intro_start||0}" placeholder="Intro od (s)"><input class="inp mono" id="e-ie" type="number" value="${it.intro_end||0}" placeholder="Intro do (s)"></div><input class="inp" id="e-post" value="${esc(it.poster_url||'')}" placeholder="Plakát URL"><input class="inp" id="e-back" value="${esc(it.backdrop_url||'')}" placeholder="Pozadí URL"><textarea class="txt" id="e-ov" rows="3">${esc(it.overview||'')}</textarea><div style="display:flex;justify-content:flex-end;gap:8px;"><button class="btn" onclick="document.getElementById('ed-bg').classList.remove('open')">Zavřít</button><button class="btn btn-amber" onclick="saveItem('${esc(mkey)}','${esc(it.kind)}')">Uložit</button></div>`;
      document.getElementById('ed-bg').classList.add('open');
    }
    async function findTmdb(mkey, kind) { const d = await (await fetch('/api/media/tmdb-search',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({query:document.getElementById('tm-q').value,kind})})).json(); window._TRES = d.results||[]; document.getElementById('tm-out').innerHTML = window._TRES.map((r,i)=>`<div style="display:flex;justify-content:space-between;padding:6px;border-bottom:1px solid var(--border);font-size:12px;"><span>${esc(r.title)} (${r.year||'-'})</span><button class="btn" style="padding:3px 8px;font-size:11px;" onclick="pickTmdb('${esc(mkey)}','${esc(kind)}',${i})">Vybrat</button></div>`).join(''); }
    async function pickTmdb(mkey, kind, i) { await fetch('/api/media/meta',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({media_key:mkey,kind,...window._TRES[i]})}); document.getElementById('ed-bg').classList.remove('open'); load(); }
    async function saveItem(mkey, kind) { await fetch('/api/media/meta',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({media_key:mkey,kind,title:document.getElementById('e-title').value,year:document.getElementById('e-year').value||null,age_rating:Number(document.getElementById('e-age').value),kids_safe:document.getElementById('e-kids').checked,intro_start:Number(document.getElementById('e-is').value||0),intro_end:Number(document.getElementById('e-ie').value||0),poster_url:document.getElementById('e-post').value,backdrop_url:document.getElementById('e-back').value,overview:document.getElementById('e-ov').value})}); document.getElementById('ed-bg').classList.remove('open'); load(); }
    async function autoEnrich() { const r = await fetch('/api/media/auto-enrich',{method:'POST'}); if(r.ok){ alert('Doplněno: '+(await r.json()).enriched); load(); } else alert('Nastav TMDB_API_KEY.'); }
    async function delFile(fid) { if(!confirm('Do koše?')) return; await fetch('/api/media/file/'+encodeURIComponent(fid),{method:'DELETE'}); load(); }
    async function mkFld() { const name = document.getElementById('up-new-fld').value.trim(); if(!name) return; await fetch('/api/ultra/files/mkdir',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name,parent_id:document.getElementById('up-folder').value||null})}); document.getElementById('up-new-fld').value=''; load(); }
    async function doUpload(files) {
      if(!files||!files.length) return;
      const pid = document.getElementById('up-folder').value||null, box=document.getElementById('up-prog'), st=document.getElementById('up-st'), bar=document.getElementById('up-bar'), pct=document.getElementById('up-pct'); box.style.display='block';
      for(const f of Array.from(files)){
        st.textContent='Nahrávám: '+f.name;
        if(f.size>20*1024*1024){
          const CS=4*1024*1024, tot=Math.max(1,Math.ceil(f.size/CS)), hs=[];
          for(let i=0;i<tot;i++){ const dg=await crypto.subtle.digest('SHA-256',await f.slice(i*CS,Math.min(f.size,(i+1)*CS)).arrayBuffer()); hs.push(Array.from(new Uint8Array(dg)).map(b=>b.toString(16).padStart(2,'0')).join('')); }
          const plan=await (await fetch('/api/delta/plan',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({hashes:hs})})).json();
          const miss=new Set(plan.missing||[]), sent=new Set();
          for(let i=0;i<tot;i++){ if(miss.has(hs[i])&&!sent.has(hs[i])){ await fetch('/api/delta/chunk/'+hs[i],{method:'PUT',body:f.slice(i*CS,Math.min(f.size,(i+1)*CS))}); sent.add(hs[i]); } const p=Math.round(((i+1)/tot)*100); bar.style.width=p+'%'; pct.textContent=p+'%'; }
          await fetch('/api/delta/commit',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:f.name,mime:f.type,size_bytes:f.size,chunk_size:CS,chunks:hs,parent_id:pid})});
        } else {
          const fd=new FormData(); fd.append('file',f); if(pid) fd.append('parent_id',pid);
          await fetch('/api/files/upload',{method:'POST',body:fd}); bar.style.width='100%'; pct.textContent='100%';
        }
      }
      st.textContent='Hotovo!'; load();
    }
    const dz=document.getElementById('up-drop'); dz.addEventListener('dragover',e=>{e.preventDefault();dz.style.borderColor='#22C55E';}); dz.addEventListener('drop',e=>{e.preventDefault();doUpload(e.dataTransfer.files);});
    load();
  </script>
</body>
</html>
"""
