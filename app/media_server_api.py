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
```

---

### 2. Opravený čistý `app/media_server_ui.py`

```python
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
    video::cue { background: rgba(5, 7, 12, 0.8); color: #F8FAFC; font-family: Inter, system-ui, sans-serif; font-size: 22px; line-height: 1.4; text-shadow: 0 2px 6px rgba(0,0,0,0.95); }
  </style>
  <style>
    :root { --bg-0:#06080E; --bg-1:#0D121D; --bg-2:#151C2C; --bg-glass:rgba(10,14,24,0.84); --border:rgba(255,255,255,0.085); --border-hi:rgba(255,255,255,0.18); --text:#F8FAFC; --muted:#94A3B8; --dim:#64748B; --amber:#E5A00D; --amber-soft:rgba(229,160,13,0.16); --cyan:#38BDF8; --cyan-soft:rgba(56,189,248,0.15); --ok:#22C55E; --spring:cubic-bezier(0.22,1,0.36,1); }
    body.kids-mode { --bg-0:#071318; --bg-1:#0D1F28; --bg-2:#132D3A; --amber:#22C55E; --amber-soft:rgba(34,197,94,0.2); --cyan:#38BDF8; }
    body.tv-mode { font-size:16px; }
    body.tv-mode .vm-rail { grid-auto-columns:215px; gap:20px; }
    body.tv-mode .vm-rail.wide { grid-auto-columns:330px; }
    body.tv-mode .vm-grid { grid-template-columns:repeat(auto-fill,minmax(210px,1fr)); gap:20px; }
    * { box-sizing:border-box; } html, body { height:100%; }
    body { margin:0; font-family:'Inter',system-ui,sans-serif; background:var(--bg-0); color:var(--text); overflow:hidden; -webkit-font-smoothing:antialiased; font-size:13.5px; }
    .mono { font-family:'JetBrains Mono',monospace; font-variant-numeric:tabular-nums; }
    ::-webkit-scrollbar { width:7px; height:7px; } ::-webkit-scrollbar-thumb { background:rgba(148,163,184,0.24); border-radius:99px; }
    .vm-focusable:focus, .vm-focusable:focus-visible, .btn:focus-visible, .vm-nav-btn:focus-visible { outline:none!important; box-shadow:0 0 0 3px var(--amber),0 0 28px rgba(229,160,13,0.45)!important; border-color:var(--amber)!important; }
    .vm-backdrop { position:fixed; inset:0; z-index:0; pointer-events:none; background-size:cover; background-position:center; filter:blur(60px) saturate(1.4) brightness(0.28); transform:scale(1.14); opacity:0.58; transition:background-image 0.6s,opacity 0.5s; }
    .vm-backdrop-grad { position:fixed; inset:0; z-index:0; pointer-events:none; background:radial-gradient(circle at 78% 15%,var(--amber-soft),transparent 48%),radial-gradient(circle at 18% 85%,var(--cyan-soft),transparent 52%),linear-gradient(180deg,rgba(6,8,14,0.5) 0%,var(--bg-0) 84%); }
    .vm-shell { position:relative; z-index:1; display:grid; grid-template-columns:235px 1fr; height:100vh; width:100vw; overflow:hidden; }
    @media (max-width:860px) { .vm-shell { grid-template-columns:1fr; grid-template-rows:1fr 60px; } .vm-side { order:2; flex-direction:row!important; width:100%!important; height:60px!important; border-right:none!important; border-top:1px solid var(--border); padding:6px 10px!important; overflow-x:auto; justify-content:space-around!important; } .vm-side-brand,.vm-side-foot,.vm-side-sep,.vm-nav-lbl { display:none!important; } .vm-nav { flex-direction:row!important; gap:4px; } }
    .vm-side { background:var(--bg-glass); backdrop-filter:blur(28px); border-right:1px solid var(--border); padding:18px 12px; display:flex; flex-direction:column; justify-content:space-between; overflow-y:auto; z-index:30; }
    .vm-side-brand { display:flex; align-items:center; gap:11px; padding:4px 8px 16px; cursor:pointer; }
    .vm-logo-box { width:36px; height:36px; border-radius:10px; background:linear-gradient(135deg,var(--amber),#F97316); display:grid; place-items:center; color:#090B10; font-weight:900; box-shadow:0 8px 22px var(--amber-soft); flex-shrink:0; }
    .vm-nav { display:flex; flex-direction:column; gap:4px; }
    .vm-nav-btn { display:flex; align-items:center; gap:11px; padding:10px 12px; border-radius:11px; border:1px solid transparent; background:transparent; color:var(--muted); font-weight:600; font-size:13.5px; cursor:pointer; transition:0.16s var(--spring); text-align:left; text-decoration:none; }
    .vm-nav-btn:hover { background:rgba(255,255,255,0.06); color:var(--text); }
    .vm-nav-btn.active { background:var(--amber-soft); border-color:rgba(229,160,13,0.4); color:var(--amber); }
    .vm-nav-btn svg { width:18px; height:18px; flex-shrink:0; stroke-width:2; }
    .vm-side-sep { height:1px; background:var(--border); margin:12px 6px; }
    .vm-main { display:flex; flex-direction:column; min-width:0; height:100%; overflow:hidden; }
    .vm-top { height:62px; padding:0 24px; flex-shrink:0; background:rgba(6,8,14,0.72); backdrop-filter:blur(22px); border-bottom:1px solid var(--border); display:flex; align-items:center; justify-content:space-between; gap:12px; z-index:25; }
    .vm-search-wrap { position:relative; flex:1; max-width:420px; }
    .vm-search { width:100%; padding:9px 14px 9px 36px; border-radius:99px; background:rgba(255,255,255,0.06); border:1px solid var(--border); color:var(--text); font-size:13px; outline:none; transition:0.18s; }
    .vm-search:focus { border-color:var(--amber); background:rgba(255,255,255,0.1); }
    .vm-search-ico { position:absolute; left:12px; top:10px; color:var(--dim); pointer-events:none; }
    .vm-stage { flex:1; overflow-y:auto; padding:24px 28px 110px; }
    .vm-view { display:none; max-width:1580px; margin:0 auto; animation:vmIn 0.24s var(--spring); }
    .vm-view.active { display:block; }
    @keyframes vmIn { from { opacity:0; transform:translateY(8px); } to { opacity:1; transform:translateY(0); } }
    .btn { display:inline-flex; align-items:center; justify-content:center; gap:7px; padding:9px 16px; border-radius:10px; border:1px solid var(--border-hi); background:rgba(255,255,255,0.07); color:var(--text); font-weight:700; font-size:12.5px; cursor:pointer; text-decoration:none; transition:0.18s var(--spring); white-space:nowrap; }
    .btn:hover { background:rgba(255,255,255,0.14); transform:translateY(-1px); }
    .btn-sm { padding:6px 11px; font-size:11.5px; border-radius:8px; }
    .btn-amber { background:linear-gradient(135deg,var(--amber),#F59E0B); color:#090B10; border:none; font-weight:800; box-shadow:0 8px 24px var(--amber-soft); }
    .btn-cyan { background:linear-gradient(135deg,var(--cyan),#6366F1); color:#fff; border:none; }
    .pill { padding:3px 9px; border-radius:99px; font-size:10.5px; font-weight:800; background:rgba(255,255,255,0.08); border:1px solid var(--border); color:var(--muted); }
    .pill.amber { background:var(--amber-soft); color:var(--amber); border-color:rgba(229,160,13,0.35); }
    .pill.cyan { background:var(--cyan-soft); color:var(--cyan); border-color:rgba(56,189,248,0.35); }
    .pill.ok { background:rgba(34,197,94,0.15); color:var(--ok); border-color:rgba(34,197,94,0.35); }
    .sel { padding:7px 11px; border-radius:9px; background:#05070B; border:1px solid var(--border-hi); color:var(--text); font-size:12.5px; outline:none; }
    .vm-hero { position:relative; border-radius:24px; overflow:hidden; min-height:320px; border:1px solid var(--border-hi); margin-bottom:28px; padding:36px; display:flex; align-items:flex-end; justify-content:space-between; gap:22px; flex-wrap:wrap; background:#0B0F18; box-shadow:0 28px 70px rgba(0,0,0,0.72); }
    .vm-hero-img { position:absolute; inset:0; background-size:cover; background-position:center 22%; opacity:0.58; transition:transform 0.8s ease; }
    .vm-hero:hover .vm-hero-img { transform:scale(1.03); }
    .vm-hero-ov { position:absolute; inset:0; background:linear-gradient(90deg,rgba(6,8,14,0.96) 0%,rgba(6,8,14,0.68) 55%,rgba(6,8,14,0.15) 100%),linear-gradient(180deg,transparent 35%,rgba(6,8,14,0.96) 100%); }
    .vm-hero-body { position:relative; z-index:2; max-width:640px; }
    .vm-hero-title { margin:10px 0 8px; font-size:clamp(26px,3.6vw,46px); font-weight:900; letter-spacing:-0.03em; line-height:1.06; }
    .vm-sec-hd { display:flex; align-items:center; justify-content:space-between; margin:22px 0 12px; gap:10px; }
    .vm-sec-title { font-size:16.5px; font-weight:800; display:flex; align-items:center; gap:8px; }
    .vm-rail { display:grid; grid-auto-flow:column; grid-auto-columns:175px; gap:16px; overflow-x:auto; padding:6px 4px 16px; scroll-snap-type:x mandatory; }
    .vm-rail.wide { grid-auto-columns:270px; }
    .vm-grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(175px,1fr)); gap:16px; }
    .vm-grid.albums { grid-template-columns:repeat(auto-fill,minmax(190px,1fr)); }
    .vm-card { scroll-snap-align:start; cursor:pointer; display:flex; flex-direction:column; gap:8px; transition:transform 0.24s var(--spring); border-radius:16px; padding:3px; }
    .vm-card:hover, .vm-card:focus { transform:translateY(-4px); }
    .vm-poster { position:relative; aspect-ratio:2/3; border-radius:14px; overflow:hidden; background:linear-gradient(155deg,#161E2E,#0B0F18); border:1px solid var(--border); box-shadow:0 10px 26px rgba(0,0,0,0.5); }
    .vm-poster.sq { aspect-ratio:1/1; } .vm-poster.land { aspect-ratio:16/9; }
    .vm-poster img { width:100%; height:100%; object-fit:cover; display:block; transition:transform 0.35s var(--spring); }
    .vm-card:hover .vm-poster, .vm-card:focus .vm-poster { border-color:var(--amber); box-shadow:0 16px 34px rgba(0,0,0,0.75); }
    .vm-poster-fallback { width:100%; height:100%; padding:14px; display:flex; flex-direction:column; justify-content:flex-end; background:radial-gradient(circle at 80% 18%,var(--amber-soft),transparent 55%),radial-gradient(circle at 18% 82%,var(--cyan-soft),transparent 55%),linear-gradient(160deg,#182032,#0A0D14); }
    .vm-play-ov { position:absolute; inset:0; background:rgba(6,8,14,0.45); opacity:0; display:grid; place-items:center; transition:opacity 0.2s; }
    .vm-card:hover .vm-play-ov, .vm-card:focus .vm-play-ov { opacity:1; }
    .vm-play-circle { width:48px; height:48px; border-radius:50%; background:var(--amber); color:#090B10; display:grid; place-items:center; }
    .vm-prog-bar { position:absolute; left:0; right:0; bottom:0; height:4px; background:rgba(255,255,255,0.2); }
    .vm-prog-fill { height:100%; background:var(--amber); }
    .vm-top-badge { position:absolute; top:8px; right:8px; padding:2px 7px; border-radius:6px; background:rgba(6,8,14,0.84); border:1px solid var(--border); font-size:10px; font-weight:800; color:var(--amber); }
    .vm-watched-badge { position:absolute; top:8px; left:8px; width:22px; height:22px; border-radius:50%; background:var(--ok); color:#041208; display:grid; place-items:center; font-size:12px; font-weight:900; }
    .vm-detail-head { display:grid; grid-template-columns:235px 1fr; gap:28px; align-items:end; padding:28px; border-radius:22px; background:rgba(13,18,29,0.8); border:1px solid var(--border-hi); backdrop-filter:blur(22px); margin-bottom:22px; }
    @media (max-width:720px) { .vm-detail-head { grid-template-columns:1fr; } }
    .vm-cast-row { display:grid; grid-auto-flow:column; grid-auto-columns:112px; gap:12px; overflow-x:auto; padding-bottom:10px; margin-bottom:18px; }
    .vm-cast-card { text-align:center; } .vm-cast-ava { width:82px; height:82px; border-radius:50%; object-fit:cover; background:var(--bg-2); border:1px solid var(--border-hi); margin:0 auto 6px; display:block; }
    .vm-ep-row { display:grid; grid-template-columns:56px 1fr auto; gap:14px; align-items:center; padding:13px 16px; border-radius:14px; background:var(--bg-1); border:1px solid var(--border); margin-bottom:8px; transition:0.16s; }
    .vm-ep-row:hover { border-color:var(--amber); background:var(--bg-2); }
    .vm-player-wrap { position:fixed; inset:0; z-index:300; background:#000; display:none; flex-direction:column; }
    .vm-player-wrap.open { display:flex; }
    .vm-video { width:100%; height:100%; object-fit:contain; background:#000; }
    .vm-spinner { position:absolute; top:50%; left:50%; transform:translate(-50%,-50%); display:none; flex-direction:column; align-items:center; gap:10px; z-index:15; pointer-events:none; }
    .vm-spinner.show { display:flex; }
    .vm-ring { width:46px; height:46px; border-radius:50%; border:4px solid rgba(255,255,255,0.16); border-top-color:var(--amber); animation:vmSpin 0.8s linear infinite; }
    @keyframes vmSpin { to { transform:rotate(360deg); } }
    .vm-osd { position:absolute; inset:0; display:flex; flex-direction:column; justify-content:space-between; padding:20px 26px; pointer-events:none; background:linear-gradient(180deg,rgba(0,0,0,0.78) 0%,transparent 22%,transparent 72%,rgba(0,0,0,0.88) 100%); transition:opacity 0.28s ease; z-index:18; }
    .vm-osd.hidden { opacity:0; } .vm-osd-top,.vm-osd-bot,.vm-osd-mid { pointer-events:auto; }
    .vm-player-wrap.hide-cursor { cursor:none; }
    .vm-osd-top { display:flex; justify-content:space-between; align-items:center; gap:12px; }
    .vm-osd-mid { display:flex; justify-content:center; align-items:center; gap:28px; }
    .vm-osd-btn { width:56px; height:56px; border-radius:50%; border:1px solid rgba(255,255,255,0.24); background:rgba(13,18,29,0.72); backdrop-filter:blur(10px); color:#fff; display:grid; place-items:center; cursor:pointer; font-weight:800; transition:0.16s; }
    .vm-osd-btn.big { width:74px; height:74px; background:var(--amber); color:#090B10; border:none; }
    .vm-seek-bar { width:100%; accent-color:var(--amber); cursor:pointer; height:6px; margin-bottom:10px; }
    .vm-osd-controls { display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; }
    .vm-skip-intro { position:absolute; right:28px; bottom:112px; z-index:22; display:none; pointer-events:auto; padding:11px 20px; border-radius:12px; background:rgba(13,18,29,0.92); border:2px solid var(--amber); color:#fff; font-weight:800; font-size:13.5px; cursor:pointer; }
    .vm-upnext-box { position:absolute; right:28px; bottom:112px; width:320px; z-index:20; padding:16px; border-radius:16px; background:rgba(13,18,29,0.94); border:1px solid var(--amber); display:none; pointer-events:auto; }
    .vm-music-bar { position:fixed; left:235px; right:0; bottom:0; height:74px; z-index:90; background:rgba(10,14,24,0.94); backdrop-filter:blur(26px); border-top:1px solid var(--border-hi); padding:0 22px; display:none; align-items:center; justify-content:space-between; gap:16px; }
    .vm-music-bar.show { display:flex; }
    @media (max-width:860px) { .vm-music-bar { left:0; bottom:60px; } }
    .vm-np-modal { position:fixed; inset:0; z-index:260; background:rgba(6,8,14,0.96); backdrop-filter:blur(30px); display:none; flex-direction:column; padding:24px 32px; overflow-y:auto; }
    .vm-np-modal.open { display:flex; }
    .vm-eq-grid { display:grid; grid-template-columns:repeat(10,1fr); gap:8px; align-items:end; height:140px; padding:12px; background:rgba(255,255,255,0.03); border-radius:14px; border:1px solid var(--border); }
    .vm-eq-col { display:flex; flex-direction:column; align-items:center; gap:6px; height:100%; justify-content:flex-end; }
    .vm-eq-col input[type="range"] { writing-mode:vertical-lr; direction:rtl; height:90px; accent-color:var(--cyan); cursor:pointer; }
    .vm-lock-ov { position:fixed; inset:0; z-index:450; background:rgba(5,7,12,0.96); backdrop-filter:blur(18px); display:none; place-items:center; text-align:center; padding:24px; }
    .vm-lock-ov.open { display:grid; }
    .vm-modal-bg { position:fixed; inset:0; z-index:350; background:rgba(2,4,10,0.84); backdrop-filter:blur(10px); display:none; place-items:center; padding:16px; }
    .vm-modal-bg.open { display:grid; }
    .vm-modal { width:min(760px,95vw); max-height:90vh; overflow-y:auto; background:var(--bg-1); border:1px solid var(--border-hi); border-radius:20px; padding:22px; }
    .vm-toast { position:fixed; top:18px; right:22px; z-index:500; padding:10px 16px; border-radius:11px; background:var(--bg-2); border:1px solid var(--amber); font-weight:700; font-size:13px; box-shadow:0 12px 32px rgba(0,0,0,0.6); display:none; }
  </style>
</head>
<body>
  <div class="vm-backdrop" id="vm-bg"></div>
  <div class="vm-backdrop-grad"></div>

  <div class="vm-shell">
    <aside class="vm-side">
      <div>
        <div class="vm-side-brand" onclick="openTab('home')">
          <div class="vm-logo-box"><svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor"><polygon points="6 4 20 12 6 20 6 4"/></svg></div>
          <div><strong style="font-size:15.5px; display:block;">VaultMedia</strong><span style="font-size:11px; color:var(--muted);" id="vm-brand-sub">Cinema & TV Server</span></div>
        </div>
        <nav class="vm-nav">
          <button class="vm-nav-btn vm-focusable active" id="nav-home" onclick="openTab('home')"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/></svg><span class="vm-nav-lbl">Domů</span></button>
          <button class="vm-nav-btn vm-focusable" id="nav-movies" onclick="openTab('movies')"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><rect x="2" y="4" width="20" height="16" rx="2"/><line x1="7" y1="4" x2="7" y2="20"/><line x1="17" y1="4" x2="17" y2="20"/></svg><span class="vm-nav-lbl">Filmy</span></button>
          <button class="vm-nav-btn vm-focusable" id="nav-series" onclick="openTab('series')"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><rect x="2" y="7" width="20" height="13" rx="2"/><polyline points="17 2 12 7 7 2"/></svg><span class="vm-nav-lbl">Seriály</span></button>
          <button class="vm-nav-btn vm-focusable" id="nav-music" onclick="openTab('music')"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/></svg><span class="vm-nav-lbl">Hudba Hi-Fi</span></button>
          <button class="vm-nav-btn vm-focusable" id="nav-watchlist" onclick="openTab('watchlist')"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/></svg><span class="vm-nav-lbl">Můj seznam</span></button>
          <a class="vm-nav-btn vm-focusable" id="nav-studio" href="/media/studio" style="display:none; color:var(--amber);"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/></svg><span class="vm-nav-lbl">Media Studio (Rodič)</span></a>
        </nav>
      </div>
      <div class="vm-side-foot">
        <div class="vm-side-sep"></div>
        <a class="vm-nav-btn vm-focusable" id="vm-prof-card" href="/profiles?next=/media" style="background:rgba(255,255,255,0.04); border-color:var(--border); margin-bottom:6px;">
          <span id="prof-dot" style="width:26px;height:26px;border-radius:7px;background:var(--cyan);display:grid;place-items:center;color:#05070C;font-weight:900;font-size:12px;overflow:hidden;flex-shrink:0;">P</span>
          <div style="min-width:0;"><strong id="prof-name" style="display:block;font-size:12.5px;color:#fff;">Profil</strong><span id="prof-meta" style="font-size:10.5px;color:var(--muted);">Přepnout (PIN)</span></div>
        </a>
        <a class="vm-nav-btn vm-focusable" href="/"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><line x1="19" y1="12" x2="5" y2="12"/><polyline points="12 19 5 12 12 5"/></svg><span class="vm-nav-lbl">Zpět do VaultGrid OS</span></a>
      </div>
    </aside>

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
          <button class="btn btn-sm vm-focusable" onclick="lockMediaProfile()">Zamknout</button>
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

  <div class="vm-player-wrap" id="vm-player" onmousemove="osdWake()">
    <video class="vm-video" id="vm-video" playsinline preload="auto" onclick="vpToggle()"></video>
    <div class="vm-spinner" id="vm-spinner"><div class="vm-ring"></div><span style="font-size:12.5px; color:var(--muted); font-weight:700;" id="vm-spin-txt">Načítám stream...</span></div>
    <button class="vm-skip-intro vm-focusable" id="vm-skip-intro" onclick="vpSkipIntro()">Přeskočit intro (S) →</button>
    <div class="vm-upnext-box" id="vm-upnext">
      <div style="font-size:11px; font-weight:800; color:var(--amber); text-transform:uppercase;">Další epizoda za <span id="upn-sec">8</span> s</div>
      <strong id="upn-title" style="display:block; margin:6px 0 12px; font-size:14px;">S01E02</strong>
      <div style="display:flex; gap:8px;"><button class="btn btn-amber btn-sm vm-focusable" style="flex:1;" onclick="vpPlayNextEp()">Přehrát hned</button><button class="btn btn-sm vm-focusable" onclick="vpCancelNext()">Zrušit</button></div>
    </div>
    <div class="vm-osd" id="vm-osd">
      <div class="vm-osd-top">
        <div style="display:flex; align-items:center; gap:12px;">
          <button class="btn btn-sm vm-focusable" onclick="vpClose()">← Zpět</button>
          <div><strong id="vp-title" style="font-size:16px; display:block;">Název videa</strong><span id="vp-sub" style="font-size:12px; color:var(--muted);"></span></div>
        </div>
        <div style="display:flex; gap:7px; align-items:center;">
          <select class="sel" id="vp-sleep" style="width:auto; padding:5px 8px; font-size:11.5px;" onchange="vpSetSleep(this.value)"><option value="0">Časovač: Vypnuto</option><option value="15">Vypnout za 15 min</option><option value="30">Vypnout za 30 min</option><option value="60">Vypnout za 60 min</option></select>
          <button class="btn btn-sm vm-focusable" onclick="vpPip()">Obraz v obraze</button>
          <button class="btn btn-sm vm-focusable" onclick="vpFullscreen()">Celá obrazovka (F)</button>
        </div>
      </div>
      <div class="vm-osd-mid">
        <button class="vm-osd-btn vm-focusable" onclick="vpSkip(-10)">-10s</button>
        <button class="vm-osd-btn big vm-focusable" id="vp-big-btn" onclick="vpToggle()">▶</button>
        <button class="vm-osd-btn vm-focusable" onclick="vpSkip(10)">+10s</button>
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
            <select class="sel" id="vp-sub-sel" style="width:auto; padding:5px 9px; font-size:11.5px;" onchange="vpSelectSub(this.value)"><option value="">Titulky: Vypnuto</option></select>
            <button class="btn btn-sm vm-focusable" onclick="vpShiftSub(-0.5)">Tit -0.5s</button>
            <span class="mono" id="vp-sub-off" style="font-size:11px; color:var(--amber);">0.0s</span>
            <button class="btn btn-sm vm-focusable" onclick="vpShiftSub(0.5)">Tit +0.5s</button>
            <select class="sel" style="width:auto; padding:5px 8px; font-size:11.5px;" onchange="vpSubSize(this.value)"><option value="18">Písmo: S</option><option value="22" selected>Písmo: M</option><option value="28">Písmo: L</option></select>
            <select class="sel" id="vp-spd" style="width:auto; padding:5px 8px; font-size:11.5px;" onchange="vpSetSpeed(this.value)"><option value="0.75">0.75×</option><option value="1" selected>1×</option><option value="1.25">1.25×</option><option value="1.5">1.5×</option><option value="2">2×</option></select>
            <button class="btn btn-sm btn-amber vm-focusable" id="vp-next-btn" style="display:none;" onclick="vpPlayNextEp()">Další díl (N) →</button>
          </div>
        </div>
      </div>
    </div>
  </div>

  <footer class="vm-music-bar" id="vm-music-bar">
    <div style="display:flex; align-items:center; gap:12px; min-width:200px; cursor:pointer;" onclick="openNowPlaying()">
      <img id="mb-cover" src="" style="width:46px; height:46px; border-radius:9px; object-fit:cover; background:#151B28; display:none;">
      <div id="mb-cover-fb" style="width:46px; height:46px; border-radius:9px; background:linear-gradient(135deg,var(--cyan),#6366F1); display:grid; place-items:center; font-weight:900;">♪</div>
      <div style="min-width:0;"><strong id="mb-title" style="display:block; font-size:13px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; max-width:230px;">Skladba</strong><span id="mb-artist" style="font-size:11.5px; color:var(--muted);">Interpret</span></div>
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
    <div><button class="btn btn-sm btn-cyan" onclick="openNowPlaying()">Now Playing & EQ</button></div>
  </footer>

  <div class="vm-np-modal" id="vm-np">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:20px;"><strong style="font-size:16px;">VaultMedia Hi-Fi Studio • Now Playing</strong><button class="btn btn-sm" onclick="closeNowPlaying()">✕ Minimalizovat</button></div>
    <div style="display:grid; grid-template-columns:1fr 1.2fr; gap:28px; max-width:1200px; width:100%; margin:0 auto; align-items:start;">
      <div>
        <div style="width:100%; max-width:360px; aspect-ratio:1/1; border-radius:20px; overflow:hidden; border:1px solid var(--border-hi); margin:0 auto 16px; background:var(--bg-1); display:grid; place-items:center;"><img id="np-img" src="" style="width:100%; height:100%; object-fit:cover; display:none;"><span id="np-img-fb" style="font-size:70px; color:var(--cyan);">♫</span></div>
        <div style="text-align:center;"><h2 id="np-title" style="margin:0 0 4px;">Název skladby</h2><div id="np-sub" style="color:var(--muted); font-size:13.5px; margin-bottom:12px;">Interpret • Album</div><canvas id="np-viz" width="420" height="75" style="width:100%; max-width:380px; height:70px; border-radius:12px; background:#05070B; border:1px solid var(--border);"></canvas></div>
      </div>
      <div style="display:flex; flex-direction:column; gap:16px;">
        <div style="padding:18px; border-radius:18px; background:var(--bg-1); border:1px solid var(--border);">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px; flex-wrap:wrap; gap:8px;"><strong>10pásmový Hi-Fi Ekvalizér</strong><div style="display:flex; gap:5px; flex-wrap:wrap;"><button class="btn btn-sm" onclick="eqPreset('flat')">Flat</button><button class="btn btn-sm" onclick="eqPreset('warm')">Hi-Fi Warm</button><button class="btn btn-sm" onclick="eqPreset('bass')">Bass Boost</button><button class="btn btn-sm" onclick="eqPreset('vocal')">Vocal</button><button class="btn btn-sm" onclick="eqPreset('club')">Electronic</button></div></div>
          <div class="vm-eq-grid" id="np-eq-grid"></div>
        </div>
        <div style="padding:18px; border-radius:18px; background:var(--bg-1); border:1px solid var(--border);"><strong style="display:block; margin-bottom:10px;">Text písně (.LRC)</strong><div id="np-lyrics" style="max-height:210px; overflow-y:auto; font-size:13px; color:var(--muted); line-height:1.8;"></div></div>
      </div>
    </div>
  </div>

  <div class="vm-lock-ov" id="vm-lock-ov">
    <div style="max-width:440px; padding:32px; border-radius:24px; background:var(--bg-1); border:1px solid var(--amber);">
      <div style="font-size:11px; font-weight:800; color:var(--amber); letter-spacing:0.08em;">RODIČOVSKÁ KONTROLA</div>
      <h2 style="margin:10px 0 8px;" id="lk-title">Čas vypršel</h2>
      <p style="color:var(--muted); line-height:1.6;" id="lk-msg">Aktivní večerka nebo denní limit sledování.</p>
      <a class="btn btn-amber" style="margin-top:14px;" href="/profiles?next=/media">Přepnout na profil Rodiče (PIN)</a>
    </div>
  </div>

  <div class="vm-modal-bg" id="vm-modal-bg" onclick="if(event.target===this)closeVmModal()"><div class="vm-modal" id="vm-modal"></div></div>
  <div class="vm-toast" id="vm-toast"></div>

  <script>
    let LIB = { movies:[], series:[], albums:[], tracks:[], collections:[], active_profile:null };
    let HOME = {}, CUR_TAB = 'home', CUR_DETAIL = null, TV_MODE = localStorage.getItem('vm_tv_mode') === '1';

    function esc(s) { return String(s??'').replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    function fmtBytes(n) { let v=Number(n||0), u=['B','KB','MB','GB','TB'], i=0; while(v>=1024&&i<u.length-1){v/=1024;i++;} return (i<2?v.toFixed(1):v.toFixed(2))+' '+u[i]; }
    function fmtSec(sec) { sec=Math.max(0,Math.floor(sec||0)); const h=Math.floor(sec/3600), m=Math.floor((sec%3600)/60), s=sec%60; return h?`${h}:${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}`:`${m}:${String(s).padStart(2,'0')}`; }
    function toast(msg) { const el=document.getElementById('vm-toast'); el.textContent=msg; el.style.display='block'; clearTimeout(window._vmT); window._vmT=setTimeout(()=>el.style.display='none',2800); }
    function openVmModal(h) { document.getElementById('vm-modal').innerHTML=h; document.getElementById('vm-modal-bg').classList.add('open'); }
    function closeVmModal() { document.getElementById('vm-modal-bg').classList.remove('open'); document.getElementById('vm-modal').innerHTML=''; }
    function setBackdrop(url) { const bg=document.getElementById('vm-bg'); bg.style.backgroundImage=url?`url('${url.replace(/'/g,"\\'")}')`:'none'; bg.style.opacity=url?'0.62':'0'; }
    async function lockMediaProfile() { await fetch('/api/family/profiles/lock',{method:'POST'}); location.href='/profiles?next=/media'; }
    function applyTvMode() { document.body.classList.toggle('tv-mode',TV_MODE); const b=document.getElementById('btn-tv-mode'); if(b) b.classList.toggle('btn-amber',TV_MODE); }
    function toggleTvMode() { TV_MODE=!TV_MODE; localStorage.setItem('vm_tv_mode',TV_MODE?'1':'0'); applyTvMode(); toast(TV_MODE?'TV Režim zapnut':'Klasický režim'); }

    function applyProfileUi(prof) {
      if (!prof) return;
      document.body.classList.toggle('kids-mode', Boolean(prof.kids_mode));
      const pDot=document.getElementById('prof-dot'), pName=document.getElementById('prof-name'), pMeta=document.getElementById('prof-meta'), bSub=document.getElementById('vm-brand-sub');
      if (pDot) {
        if (prof.avatar_url) pDot.innerHTML=`<img src="${esc(prof.avatar_url)}" style="width:100%;height:100%;object-fit:cover;border-radius:7px;">`;
        else { pDot.textContent=(prof.name||'P')[0].toUpperCase(); pDot.style.background=prof.avatar_c1||'#38BDF8'; }
      }
      if (pName) pName.textContent = prof.name;
      if (pMeta) pMeta.textContent = prof.kids_mode ? `Dětský (${prof.max_rating}+)` : `${prof.role} (${prof.max_rating}+)`;
      if (bSub) bSub.textContent = prof.kids_mode ? 'Dětské bezpečné kino' : 'Cinema & TV Server';
      const canUp = Boolean(prof.can_upload_media || prof.can_manage_family);
      const nSt=document.getElementById('nav-studio'), tSt=document.getElementById('top-studio-btn');
      if (nSt) nSt.style.display = canUp ? 'flex' : 'none';
      if (tSt) tSt.style.display = canUp ? 'inline-flex' : 'none';
      if (!prof.can_manage_family && (prof.bedtime_locked || prof.limit_reached)) {
        if (!VP.paused) vpClose();
        document.getElementById('lk-title').textContent = prof.bedtime_locked ? 'Aktivní večerka' : 'Denní limit vyčerpán';
        document.getElementById('lk-msg').textContent = prof.bedtime_reason || 'Dnešní čas vypršel.';
        document.getElementById('vm-lock-ov').classList.add('open');
      } else document.getElementById('vm-lock-ov').classList.remove('open');
    }

    function isInWatchlist(key) { const wl=(LIB.collections||[]).find(c=>c.kind==='watchlist'); return wl?(wl.items||[]).includes(key):false; }
    async function toggleWatchlist(key) {
      await fetch('/api/media/collection/toggle',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:'Můj seznam',kind:'watchlist',item_key:key})});
      await loadAll();
      if (CUR_TAB==='detail'&&CUR_DETAIL) { if(CUR_DETAIL.kind==='movie') openMovieDetail(CUR_DETAIL.key); else if(CUR_DETAIL.kind==='tv') openSeriesDetail(CUR_DETAIL.key,CUR_SEASON_TAB); }
      toast('Můj seznam aktualizován');
    }

    async function loadAll() {
      const [hRes, lRes] = await Promise.all([fetch('/api/media/home'), fetch('/api/media/library')]);
      if (hRes.status===403 || lRes.status===403) { location.href='/profiles?next=/media'; return; }
      HOME = await hRes.json(); LIB = await lRes.json();
      applyProfileUi(HOME.active_profile || LIB.active_profile);
      renderActiveTab();
    }

    function openTab(tab) {
      CUR_TAB = tab;
      document.querySelectorAll('.vm-view').forEach(v=>v.classList.toggle('active',v.id==='view-'+tab));
      document.querySelectorAll('.vm-nav-btn').forEach(b=>b.classList.toggle('active',b.id==='nav-'+tab));
      renderActiveTab();
    }
    function renderActiveTab() {
      const q=(document.getElementById('vm-q')?.value||'').trim().toLowerCase();
      if (CUR_TAB==='home') renderHome(); else if (CUR_TAB==='movies') renderMovies(q); else if (CUR_TAB==='series') renderSeries(q); else if (CUR_TAB==='music') renderMusic(q); else if (CUR_TAB==='watchlist') renderWatchlist();
    }
    function onGlobalSearch(q) { if (CUR_TAB==='home'&&q.trim()) openTab('movies'); else renderActiveTab(); }

    function posterHtml(item, badgeTxt, progObj) {
      const img=item.poster_url||item.cover_url||'';
      const pct=progObj&&progObj.duration_sec>10?Math.min(100,Math.round((progObj.position_sec/progObj.duration_sec)*100)):0;
      const done=progObj&&progObj.completed;
      return `<div class="vm-poster">${img?`<img src="${esc(img)}" loading="lazy" alt="${esc(item.title)}">`:`<div class="vm-poster-fallback"><span style="font-size:10px;color:var(--amber);font-weight:800;margin-bottom:4px;">${esc(item.kind==='tv'?'SERIÁL':'FILM')}</span><strong style="font-size:14px;">${esc(item.title)}</strong><span style="font-size:11px;color:var(--muted);">${esc(item.year||'')}</span></div>`}<div class="vm-play-ov"><div class="vm-play-circle">▶</div></div>${badgeTxt?`<span class="vm-top-badge">${esc(badgeTxt)}</span>`:''}${done?`<span class="vm-watched-badge">✓</span>`:''}${pct>0&&!done?`<div class="vm-prog-bar"><div class="vm-prog-fill" style="width:${pct}%"></div></div>`:''}</div>`;
    }

    function renderHome() {
      const el=document.getElementById('view-home'), hero=HOME.hero, prof=HOME.active_profile||{};
      setBackdrop(hero?(hero.backdrop_url||hero.poster_url):'');
      let heroHtml = hero ? `<div class="vm-hero">${(hero.backdrop_url||hero.poster_url)?`<div class="vm-hero-img" style="background-image:url('${esc(hero.backdrop_url||hero.poster_url)}')"></div>`:''}<div class="vm-hero-ov"></div><div class="vm-hero-body"><div style="display:flex;gap:8px;align-items:center;"><span class="pill amber">${prof.kids_mode?'DĚTSKÉ KINO':(hero.kind==='movie'?'FILM':'SERIÁL')}</span>${hero.rating?`<span class="pill">★ ${hero.rating}</span>`:''}</div><h1 class="vm-hero-title">${esc(hero.title)}</h1><p style="margin:0;color:var(--muted);font-size:14px;line-height:1.55;max-height:66px;overflow:hidden;">${esc(hero.subtitle||'')}</p></div><div style="position:relative;z-index:2;display:flex;gap:10px;">${hero.file_id?`<button class="btn btn-amber vm-focusable" onclick="playFileById('${esc(hero.file_id)}')">▶ Přehrát</button>`:''}<button class="btn vm-focusable" onclick="${hero.kind==='movie'?`openMovieDetail('${esc(hero.media_key)}')`:`openSeriesDetail('${esc(hero.media_key)}')`}">Detail & Epizody</button></div></div>`
        : `<div class="vm-hero"><div class="vm-hero-ov"></div><div class="vm-hero-body"><span class="pill amber">VAULTMEDIA</span><h1 class="vm-hero-title">${prof.kids_mode?'Zatím tu nejsou žádné pohádky':'Knihovna je připravena'}</h1><p style="margin:0;color:var(--muted);">${(prof.can_upload_media||prof.can_manage_family)?'Nahraj první filmy přes Media Studio.':'Požádej rodiče o přidání filmů.'}</p></div>${(prof.can_upload_media||prof.can_manage_family)?'<div style="position:relative;z-index:2;"><a class="btn btn-amber vm-focusable" href="/media/studio">Otevřít Media Studio →</a></div>':''}</div>`;
      const cw=HOME.continue_watching||[], upn=HOME.up_next||[], movies=HOME.recent_movies||[], series=HOME.recent_series||[], albums=HOME.recent_albums||[];
      el.innerHTML = heroHtml
        + (cw.length?`<div class="vm-sec-hd"><div class="vm-sec-title">Pokračovat ve sledování</div></div><div class="vm-rail wide">${cw.map(c=>{const pct=c.progress&&c.progress.duration_sec?Math.round((c.progress.position_sec/c.progress.duration_sec)*100):0;return `<div class="vm-card vm-focusable" tabindex="0" onclick="playFileById('${esc(c.file_id)}')"><div class="vm-poster land">${(c.backdrop_url||c.poster_url)?`<img src="${esc(c.backdrop_url||c.poster_url)}">`:`<div class="vm-poster-fallback"><strong>${esc(c.title)}</strong></div>`}<div class="vm-play-ov"><div class="vm-play-circle">▶</div></div><div class="vm-prog-bar"><div class="vm-prog-fill" style="width:${pct}%"></div></div></div><div><strong>${esc(c.title)}</strong><div style="font-size:11.5px;color:var(--muted);">${esc(c.subtitle)}</div></div></div>`;}).join('')}</div>`:'')
        + (upn.length?`<div class="vm-sec-hd"><div class="vm-sec-title">Další díly v pořadí</div></div><div class="vm-rail">${upn.map(u=>`<div class="vm-card vm-focusable" tabindex="0" onclick="playFileById('${esc(u.file_id)}')">${posterHtml({title:u.title,poster_url:u.poster_url,kind:'tv'},'DALŠÍ')}<div><strong>${esc(u.title)}</strong><div style="font-size:11.5px;color:var(--amber);">${esc(u.subtitle)}</div></div></div>`).join('')}</div>`:'')
        + (movies.length?`<div class="vm-sec-hd"><div class="vm-sec-title">Filmy</div><button class="btn btn-sm vm-focusable" onclick="openTab('movies')">Všechny (${movies.length}) →</button></div><div class="vm-rail">${movies.map(m=>`<div class="vm-card vm-focusable" tabindex="0" onclick="openMovieDetail('${esc(m.media_key)}')">${posterHtml(m,(m.badges||[])[0]||(m.age_rating+'+'),m.progress)}<div><strong style="display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${esc(m.title)}</strong><span style="font-size:11.5px;color:var(--muted);">${esc(m.year||'Film')}</span></div></div>`).join('')}</div>`:'')
        + (series.length?`<div class="vm-sec-hd"><div class="vm-sec-title">Seriály</div><button class="btn btn-sm vm-focusable" onclick="openTab('series')">Všechny (${series.length}) →</button></div><div class="vm-rail">${series.map(s=>`<div class="vm-card vm-focusable" tabindex="0" onclick="openSeriesDetail('${esc(s.media_key)}')">${posterHtml(s,`${s.seasons_count} řad`)}<div><strong style="display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${esc(s.title)}</strong><span style="font-size:11.5px;color:var(--muted);">${s.watched_count}/${s.episodes_count} dílů</span></div></div>`).join('')}</div>`:'')
        + (albums.length?`<div class="vm-sec-hd"><div class="vm-sec-title">Hi-Fi Alba</div><button class="btn btn-sm vm-focusable" onclick="openTab('music')">Hudba →</button></div><div class="vm-rail">${albums.map(a=>`<div class="vm-card vm-focusable" tabindex="0" onclick="openAlbumDetail('${esc(a.media_key)}')"><div class="vm-poster sq">${a.cover_url?`<img src="${esc(a.cover_url)}">`:`<div class="vm-poster-fallback"><strong>${esc(a.title)}</strong></div>`}<div class="vm-play-ov"><div class="vm-play-circle">▶</div></div><span class="vm-top-badge">${esc(a.codec)}</span></div><div><strong style="display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${esc(a.title)}</strong><span style="font-size:11.5px;color:var(--muted);">${esc(a.artist)}</span></div></div>`).join('')}</div>`:'');
    }

    function renderMovies(q) {
      setBackdrop('');
      const list=(LIB.movies||[]).filter(m=>!q||m.title.toLowerCase().includes(q)||m.filename.toLowerCase().includes(q)||(m.cast||[]).some(c=>c.name.toLowerCase().includes(q)));
      document.getElementById('view-movies').innerHTML = `<div class="vm-sec-hd" style="margin-top:0;"><h2 style="margin:0;">Filmy (${list.length})</h2></div><div class="vm-grid">${list.map(m=>`<div class="vm-card vm-focusable" tabindex="0" onclick="openMovieDetail('${esc(m.media_key)}')">${posterHtml(m,(m.badges||[])[0]||(m.age_rating+'+'),m.progress)}<div><strong>${esc(m.title)}</strong><div style="font-size:11.5px;color:var(--muted);">${esc(m.year||'')} ${(m.subtitles||[]).length?'• Titulky':''}</div></div></div>`).join('')||'<div style="color:var(--muted);">Žádné filmy.</div>'}</div>`;
    }
    function renderSeries(q) {
      setBackdrop('');
      const list=(LIB.series||[]).filter(s=>!q||s.title.toLowerCase().includes(q));
      document.getElementById('view-series').innerHTML = `<div class="vm-sec-hd" style="margin-top:0;"><h2 style="margin:0;">Seriály (${list.length})</h2></div><div class="vm-grid">${list.map(s=>`<div class="vm-card vm-focusable" tabindex="0" onclick="openSeriesDetail('${esc(s.media_key)}')">${posterHtml(s,`${s.seasons_count} řad`)}<div><strong>${esc(s.title)}</strong><div style="font-size:11.5px;color:var(--muted);">${s.episodes_count} epizod</div></div></div>`).join('')||'<div style="color:var(--muted);">Žádné seriály.</div>'}</div>`;
    }
    function renderWatchlist() {
      setBackdrop('');
      const wl=(LIB.collections||[]).find(c=>c.kind==='watchlist'), keys=wl?(wl.items||[]):[];
      const items=[...(LIB.movies||[]).filter(m=>keys.includes(m.media_key)),...(LIB.series||[]).filter(s=>keys.includes(s.media_key))];
      document.getElementById('view-watchlist').innerHTML = `<div class="vm-sec-hd" style="margin-top:0;"><h2 style="margin:0;">Můj seznam (${items.length})</h2></div><div class="vm-grid">${items.map(it=>`<div class="vm-card vm-focusable" tabindex="0" onclick="${it.kind==='movie'?`openMovieDetail('${esc(it.media_key)}')`:`openSeriesDetail('${esc(it.media_key)}')`}">${posterHtml(it,it.kind==='tv'?'SERIÁL':'FILM',it.progress)}<strong>${esc(it.title)}</strong></div>`).join('')||'<div style="color:var(--muted);">Seznam je prázdný.</div>'}</div>`;
    }

    function castHtml(item) {
      const cast=item.cast||[]; if(!cast.length) return '';
      return `<div class="vm-sec-hd"><div class="vm-sec-title">Obsazení</div></div><div class="vm-cast-row">${cast.map(a=>`<div class="vm-cast-card">${a.photo?`<img class="vm-cast-ava" src="${esc(a.photo)}" loading="lazy">`:`<div class="vm-cast-ava" style="display:grid;place-items:center;font-weight:900;font-size:22px;">${esc((a.name||'A')[0])}</div>`}<strong style="font-size:12px;display:block;">${esc(a.name)}</strong><span style="font-size:10.5px;color:var(--muted);">${esc(a.role||'')}</span></div>`).join('')}</div>`;
    }
    function openTrailer(url, title) { openVmModal(`<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;"><strong>Trailer: ${esc(title)}</strong><button class="btn btn-sm" onclick="closeVmModal()">Zavřít</button></div><iframe src="${esc(url)}" style="width:100%;aspect-ratio:16/9;border:none;border-radius:12px;" allowfullscreen allow="autoplay"></iframe>`); }

    function openMovieDetail(mediaKey) {
      const m=(LIB.movies||[]).find(x=>x.media_key===mediaKey); if(!m) return;
      CUR_DETAIL={kind:'movie',key:mediaKey}; document.querySelectorAll('.vm-view').forEach(v=>v.classList.toggle('active',v.id==='view-detail')); CUR_TAB='detail'; setBackdrop(m.backdrop_url||m.poster_url);
      const pos=(m.progress&&m.progress.position_sec)||0, inWl=isInWatchlist(m.media_key), isW=m.progress&&m.progress.completed;
      document.getElementById('view-detail').innerHTML = `<button class="btn btn-sm vm-focusable" style="margin-bottom:14px;" onclick="openTab('movies')">← Zpět na filmy</button><div class="vm-detail-head"><div class="vm-poster">${m.poster_url?`<img src="${esc(m.poster_url)}">`:`<div class="vm-poster-fallback"><strong>${esc(m.title)}</strong></div>`}</div><div><div style="display:flex;gap:7px;flex-wrap:wrap;margin-bottom:10px;"><span class="pill ok">${m.age_rating}+</span>${m.year?`<span class="pill">${m.year}</span>`:''}${m.rating?`<span class="pill amber">★ ${m.rating}</span>`:''}${(m.genres||[]).map(g=>`<span class="pill">${esc(g)}</span>`).join('')}${(m.badges||[]).map(b=>`<span class="pill cyan">${esc(b)}</span>`).join('')}</div><h1 style="margin:0 0 8px;font-size:clamp(24px,3.2vw,40px);font-weight:900;">${esc(m.title)}</h1>${m.director?`<div style="font-size:12.5px;color:var(--amber);margin-bottom:10px;">Režie: <strong>${esc(m.director)}</strong></div>`:''}<p style="margin:0 0 18px;color:var(--muted);line-height:1.62;max-width:700px;">${esc(m.overview||'Připraveno ke spuštění.')}</p><div style="display:flex;gap:9px;flex-wrap:wrap;"><button class="btn btn-amber vm-focusable" onclick="startVideoPlayer('${esc(m.file_id)}',false)">${pos>10&&!isW?`▶ Pokračovat (${fmtSec(pos)})`:'▶ Přehrát film'}</button>${pos>10?`<button class="btn vm-focusable" onclick="startVideoPlayer('${esc(m.file_id)}',true)">Od začátku</button>`:''}${m.trailer_url?`<button class="btn vm-focusable" onclick="openTrailer('${esc(m.trailer_url)}','${esc(m.title)}')">Trailer</button>`:''}<button class="btn vm-focusable" onclick="toggleWatchlist('${esc(m.media_key)}')">${inWl?'✓ V seznamu':'+ Můj seznam'}</button><button class="btn vm-focusable" onclick="toggleWatched(['${esc(m.file_id)}'],${!isW})">${isW?'✓ Zhlédnuto':'Označit zhlédnuto'}</button></div></div></div>${castHtml(m)}`;
    }

    let CUR_SEASON_TAB = null;
    function openSeriesDetail(mediaKey, seasonKey) {
      const s=(LIB.series||[]).find(x=>x.media_key===mediaKey); if(!s) return;
      CUR_DETAIL={kind:'tv',key:mediaKey}; document.querySelectorAll('.vm-view').forEach(v=>v.classList.toggle('active',v.id==='view-detail')); CUR_TAB='detail'; setBackdrop(s.backdrop_url||s.poster_url);
      const sKeys=Object.keys(s.seasons).sort((a,b)=>Number(a)-Number(b));
      CUR_SEASON_TAB = seasonKey&&s.seasons[seasonKey]?seasonKey:sKeys[0];
      const eps=s.seasons[CUR_SEASON_TAB]||[], allEpIds=eps.map(e=>e.file_id);
      let nextEp=eps[0]; for(const sk of sKeys){ const un=s.seasons[sk].find(e=>!(e.progress&&e.progress.completed)); if(un){nextEp=un;break;} }
      const inWl=isInWatchlist(s.media_key);
      document.getElementById('view-detail').innerHTML = `<button class="btn btn-sm vm-focusable" style="margin-bottom:14px;" onclick="openTab('series')">← Zpět na seriály</button><div class="vm-detail-head"><div class="vm-poster">${s.poster_url?`<img src="${esc(s.poster_url)}">`:`<div class="vm-poster-fallback"><strong>${esc(s.title)}</strong></div>`}</div><div><div style="display:flex;gap:7px;flex-wrap:wrap;margin-bottom:10px;"><span class="pill ok">${s.age_rating}+</span><span class="pill amber">${s.seasons_count} řad • ${s.episodes_count} epizod</span>${s.rating?`<span class="pill">★ ${s.rating}</span>`:''}</div><h1 style="margin:0 0 8px;font-size:clamp(24px,3.2vw,40px);font-weight:900;">${esc(s.title)}</h1><p style="margin:0 0 18px;color:var(--muted);line-height:1.62;max-width:700px;">${esc(s.overview||'Seriál připravený ke sledování.')}</p><div style="display:flex;gap:9px;flex-wrap:wrap;">${nextEp?`<button class="btn btn-amber vm-focusable" onclick="startVideoPlayer('${esc(nextEp.file_id)}',false)">▶ Přehrát S${String(nextEp.season).padStart(2,'0')}E${String(nextEp.episode).padStart(2,'0')}</button>`:''}${s.trailer_url?`<button class="btn vm-focusable" onclick="openTrailer('${esc(s.trailer_url)}','${esc(s.title)}')">Trailer</button>`:''}<button class="btn vm-focusable" onclick="toggleWatchlist('${esc(s.media_key)}')">${inWl?'✓ V seznamu':'+ Můj seznam'}</button></div></div></div>${castHtml(s)}<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:14px;"><div style="display:flex;gap:7px;flex-wrap:wrap;">${sKeys.map(sk=>`<button class="btn btn-sm vm-focusable ${sk===CUR_SEASON_TAB?'btn-amber':''}" onclick="openSeriesDetail('${esc(s.media_key)}','${esc(sk)}')">Série ${esc(sk)} (${s.seasons[sk].length})</button>`).join('')}</div><button class="btn btn-sm vm-focusable" onclick="toggleWatched(${JSON.stringify(allEpIds)},true)">Označit sérii S${esc(CUR_SEASON_TAB)} za zhlédnutou</button></div><div>${eps.map(ep=>{const done=ep.progress&&ep.progress.completed, pos=(ep.progress&&ep.progress.position_sec)||0, dur=(ep.progress&&ep.progress.duration_sec)||0, pct=dur>10?Math.min(100,Math.round((pos/dur)*100)):0;return `<div class="vm-ep-row"><div class="mono" style="font-size:16px;font-weight:800;color:var(--amber);text-align:center;">E${String(ep.episode).padStart(2,'0')}</div><div style="min-width:0;cursor:pointer;" onclick="startVideoPlayer('${esc(ep.file_id)}',false)"><div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;"><strong>${esc(ep.title)}</strong>${(ep.badges||[]).map(b=>`<span class="pill">${esc(b)}</span>`).join('')}${(ep.subtitles||[]).length?`<span class="pill ok">Titulky</span>`:''}${done?`<span class="pill ok">✓</span>`:''}</div>${pct>0&&!done?`<div style="height:3px;width:160px;background:rgba(255,255,255,0.12);border-radius:99px;margin-top:6px;"><div style="height:100%;width:${pct}%;background:var(--amber);"></div></div>`:''}</div><div style="display:flex;gap:6px;"><button class="btn btn-sm btn-amber vm-focusable" onclick="startVideoPlayer('${esc(ep.file_id)}',false)">▶ Přehrát</button><button class="btn btn-sm vm-focusable" onclick="toggleWatched(['${esc(ep.file_id)}'],${!done})">${done?'Nezhlédnuto':'✓'}</button></div></div>`;}).join('')}</div>`;
    }

    async function toggleWatched(fileIds, watched) {
      await fetch('/api/media/watched',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({file_ids:fileIds,watched})});
      await loadAll();
      if(CUR_TAB==='detail'&&CUR_DETAIL){ if(CUR_DETAIL.kind==='movie') openMovieDetail(CUR_DETAIL.key); else if(CUR_DETAIL.kind==='tv') openSeriesDetail(CUR_DETAIL.key,CUR_SEASON_TAB); }
      toast(watched?'Označeno jako zhlédnuto':'Zrušeno');
    }

    const VP=document.getElementById('vm-video'), SPIN=document.getElementById('vm-spinner');
    let VP_CUR_ITEM=null, VP_EP_QUEUE=[], VP_EP_IDX=-1, VP_SUB_OFFSET=0.0, VP_CUR_SUB_ID='', VP_SAVE_TICK=0, VP_OSD_TIMER=null, VP_UPNEXT_TIMER=null, VP_UPNEXT_CANCELLED=false, VP_SLEEP_TIMER=null;

    function setSpin(on, txt) { SPIN.classList.toggle('show', Boolean(on)); if (txt) document.getElementById('vm-spin-txt').textContent = txt; }
    VP.addEventListener('loadstart', () => setSpin(true, 'Spouštím rychlý stream...'));
    VP.addEventListener('waiting', () => setSpin(true, 'Načítám další blok...'));
    VP.addEventListener('canplay', () => setSpin(false));
    VP.addEventListener('playing', () => setSpin(false));
    VP.addEventListener('error', () => setSpin(true, 'Chyba streamu — zkus obnovit stránku'));

    function findVideoEntry(fileId) {
      for (const m of (LIB.movies||[])) if (m.file_id===fileId) return {item:m, title:m.title, sub:String(m.year||'Film'), queue:[], idx:-1};
      for (const s of (LIB.series||[])) {
        const flat=[]; Object.keys(s.seasons).sort((a,b)=>Number(a)-Number(b)).forEach(sk=>flat.push(...s.seasons[sk]));
        const idx=flat.findIndex(e=>e.file_id===fileId);
        if (idx>=0) { const ep=flat[idx]; return {item:ep, title:`${s.title} • S${String(ep.season).padStart(2,'0')}E${String(ep.episode).padStart(2,'0')}`, sub:ep.title, queue:flat, idx}; }
      }
      return null;
    }

    function startVideoPlayer(fileId, fromStart) {
      const found=findVideoEntry(fileId); if(!found) return;
      if (!AUDIO_EL.paused) AUDIO_EL.pause();
      VP_CUR_ITEM=found.item; VP_EP_QUEUE=found.queue; VP_EP_IDX=found.idx;
      VP_SUB_OFFSET=0.0; VP_UPNEXT_CANCELLED=false; clearInterval(VP_UPNEXT_TIMER);
      document.getElementById('vm-upnext').style.display='none'; document.getElementById('vm-skip-intro').style.display='none';
      document.getElementById('vp-sub-off').textContent='0.0s'; document.getElementById('vp-title').textContent=found.title; document.getElementById('vp-sub').textContent=found.sub;
      document.getElementById('vp-next-btn').style.display=(VP_EP_QUEUE.length>0&&VP_EP_IDX>=0&&VP_EP_IDX+1<VP_EP_QUEUE.length)?'inline-flex':'none';

      const subs=found.item.subtitles||[], subSel=document.getElementById('vp-sub-sel');
      subSel.innerHTML='<option value="">Titulky: Vypnuto</option>'+subs.map(s=>`<option value="${esc(s.id)}">${esc(s.label)} (${esc(s.name)})</option>`).join('');
      Array.from(VP.querySelectorAll('track')).forEach(t=>t.remove());
      VP.src=found.item.stream_url;
      if (subs.length) { subSel.value=subs[0].id; vpSelectSub(subs[0].id); } else VP_CUR_SUB_ID='';

      VP.onloadedmetadata=()=>{
        const pos=(!fromStart&&found.item.progress&&found.item.progress.position_sec)||0;
        if(pos>5&&pos<(VP.duration-12)){ VP.currentTime=pos; toast('Pokračuji od '+fmtSec(pos)); }
      };
      VP.play().catch(()=>{});
      document.getElementById('vm-player').classList.add('open'); osdWake();
    }

    function vpSelectSub(subId) {
      VP_CUR_SUB_ID=subId; Array.from(VP.querySelectorAll('track')).forEach(t=>t.remove()); if(!subId) return;
      const tr=document.createElement('track'); tr.kind='subtitles'; tr.label='Titulky'; tr.srclang='cs';
      tr.src=`/api/media/subtitles/${encodeURIComponent(subId)}.vtt?offset=${VP_SUB_OFFSET.toFixed(1)}`; tr.default=true;
      VP.appendChild(tr); if(VP.textTracks&&VP.textTracks[0]) VP.textTracks[0].mode='showing';
    }
    function vpShiftSub(d) { VP_SUB_OFFSET=Math.round((VP_SUB_OFFSET+d)*10)/10; document.getElementById('vp-sub-off').textContent=(VP_SUB_OFFSET>0?'+':'')+VP_SUB_OFFSET.toFixed(1)+'s'; if(VP_CUR_SUB_ID) vpSelectSub(VP_CUR_SUB_ID); }
    function vpSubSize(px) { document.getElementById('vm-cue-style').textContent=`video::cue{background:rgba(5,7,12,0.8);color:#F8FAFC;font-family:Inter,sans-serif;font-size:${px}px;line-height:1.4;text-shadow:0 2px 6px rgba(0,0,0,0.95);}`; }
    function vpSetSleep(mins) { clearTimeout(VP_SLEEP_TIMER); const m=Number(mins||0); if(m>0){ VP_SLEEP_TIMER=setTimeout(()=>{vpClose();toast('Časovač vypnul přehrávání');},m*60000); toast(`Vypne se za ${m} min`); } }
    function vpSkipIntro() { if(VP_CUR_ITEM&&VP_CUR_ITEM.intro_end>0){ VP.currentTime=VP_CUR_ITEM.intro_end; document.getElementById('vm-skip-intro').style.display='none'; } }
    function vpToggle() { if(VP.paused) VP.play().catch(()=>{}); else VP.pause(); }
    function vpSkip(s) { VP.currentTime=Math.max(0,Math.min(VP.duration||0,VP.currentTime+s)); osdWake(); }
    function vpSeek(v) { if(VP.duration) VP.currentTime=(Number(v)/1000)*VP.duration; }
    function vpSetVol(v) { VP.volume=Number(v); VP.muted=(VP.volume===0); }
    function vpToggleMute() { VP.muted=!VP.muted; document.getElementById('vp-mute-btn').textContent=VP.muted?'Ztlumeno':'Zvuk'; }
    function vpSetSpeed(r) { VP.playbackRate=Number(r); }
    function vpPip() { if(document.pictureInPictureEnabled){ if(document.pictureInPictureElement) document.exitPictureInPicture(); else VP.requestPictureInPicture().catch(()=>{}); } }
    function vpFullscreen() { const p=document.getElementById('vm-player'); if(!document.fullscreenElement) p.requestFullscreen().catch(()=>{}); else document.exitFullscreen(); }
    function vpSaveProgress(force) {
      if(!VP_CUR_ITEM||!VP.duration) return;
      const now=Date.now(); if(!force&&now-VP_SAVE_TICK<7000) return; VP_SAVE_TICK=now;
      fetch('/api/media/progress',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({file_id:VP_CUR_ITEM.file_id,position:VP.currentTime,duration:VP.duration})}).catch(()=>{});
    }
    function vpClose() {
      vpSaveProgress(true); VP.pause(); VP.removeAttribute('src'); VP.load(); setSpin(false);
      clearInterval(VP_UPNEXT_TIMER); clearTimeout(VP_SLEEP_TIMER);
      document.getElementById('vm-upnext').style.display='none'; document.getElementById('vm-skip-intro').style.display='none';
      document.getElementById('vm-player').classList.remove('open'); if(document.fullscreenElement) document.exitFullscreen().catch(()=>{});
      loadAll();
    }
    function vpPlayNextEp() { if(VP_EP_IDX>=0&&VP_EP_IDX+1<VP_EP_QUEUE.length) startVideoPlayer(VP_EP_QUEUE[VP_EP_IDX+1].file_id,true); }
    function vpCancelNext() { VP_UPNEXT_CANCELLED=true; clearInterval(VP_UPNEXT_TIMER); document.getElementById('vm-upnext').style.display='none'; }

    VP.addEventListener('play',()=>{ document.getElementById('vp-big-btn').textContent='❚❚'; document.getElementById('vp-play-sm').textContent='Pauza'; osdWake(); });
    VP.addEventListener('pause',()=>{ document.getElementById('vp-big-btn').textContent='▶'; document.getElementById('vp-play-sm').textContent='Přehrát'; vpSaveProgress(true); osdWake(); });
    VP.addEventListener('timeupdate',()=>{
      document.getElementById('vp-t-cur').textContent=fmtSec(VP.currentTime); document.getElementById('vp-t-dur').textContent=fmtSec(VP.duration);
      if(VP.duration) document.getElementById('vp-seek').value=Math.round((VP.currentTime/VP.duration)*1000);
      vpSaveProgress(false);
      const skBtn=document.getElementById('vm-skip-intro');
      if(VP_CUR_ITEM&&VP_CUR_ITEM.intro_end>VP_CUR_ITEM.intro_start&&VP.currentTime>=VP_CUR_ITEM.intro_start&&VP.currentTime<VP_CUR_ITEM.intro_end) skBtn.style.display='block'; else skBtn.style.display='none';
      if(VP.duration>30&&!VP_UPNEXT_CANCELLED&&VP_EP_IDX>=0&&VP_EP_IDX+1<VP_EP_QUEUE.length){
        const rem=VP.duration-VP.currentTime, box=document.getElementById('vm-upnext');
        if(rem<=10&&rem>0&&box.style.display!=='block'){
          const nxt=VP_EP_QUEUE[VP_EP_IDX+1]; document.getElementById('upn-title').textContent=`S${String(nxt.season).padStart(2,'0')}E${String(nxt.episode).padStart(2,'0')} • ${nxt.title}`;
          let sec=Math.max(2,Math.round(rem)); document.getElementById('upn-sec').textContent=sec; box.style.display='block'; clearInterval(VP_UPNEXT_TIMER);
          VP_UPNEXT_TIMER=setInterval(()=>{sec--;document.getElementById('upn-sec').textContent=Math.max(0,sec);if(sec<=0){clearInterval(VP_UPNEXT_TIMER);vpPlayNextEp();}},1000);
        }
      }
    });
    VP.addEventListener('ended',()=>{ vpSaveProgress(true); if(!VP_UPNEXT_CANCELLED&&VP_EP_IDX>=0&&VP_EP_IDX+1<VP_EP_QUEUE.length) vpPlayNextEp(); });
    function osdWake() { const osd=document.getElementById('vm-osd'), wrap=document.getElementById('vm-player'); osd.classList.remove('hidden'); wrap.classList.remove('hide-cursor'); clearTimeout(VP_OSD_TIMER); if(!VP.paused) VP_OSD_TIMER=setTimeout(()=>{osd.classList.add('hidden');wrap.classList.add('hide-cursor');},2800); }

    let MUSIC_SUB='albums'; const AUDIO_EL=new Audio();
    let AP_QUEUE=[], AP_IDX=0, AP_SHUF=false, AP_REP=false, EQ_CTX=null, EQ_FILTERS=[], EQ_ANALYSER=null, EQ_GAINS=[0,0,0,0,0,0,0,0,0,0], LRC_LINES=[];
    const EQ_BANDS=[32,64,125,250,500,1000,2000,4000,8000,16000];
    const EQ_PRESETS={ flat:[0,0,0,0,0,0,0,0,0,0], warm:[3,2,1,0,0,0,1,2,2,1], bass:[6,5,4,2,0,0,0,1,1,0], vocal:[-2,-1,0,2,4,4,3,1,0,-1], club:[5,4,2,0,-1,1,3,4,4,3] };
    function initAudioGraph() {
      if(EQ_CTX||!window.AudioContext) return;
      try {
        EQ_CTX=new (window.AudioContext||window.webkitAudioContext)(); let prev=EQ_CTX.createMediaElementSource(AUDIO_EL);
        EQ_FILTERS=EQ_BANDS.map((freq,idx)=>{ const f=EQ_CTX.createBiquadFilter(); f.type=idx===0?'lowshelf':(idx===EQ_BANDS.length-1?'highshelf':'peaking'); f.frequency.value=freq; f.Q.value=1.4; f.gain.value=EQ_GAINS[idx]; prev.connect(f); prev=f; return f; });
        EQ_ANALYSER=EQ_CTX.createAnalyser(); EQ_ANALYSER.fftSize=128; prev.connect(EQ_ANALYSER); EQ_ANALYSER.connect(EQ_CTX.destination); drawVizLoop();
      } catch(e){}
    }
    function drawVizLoop() { const cv=document.getElementById('np-viz'); if(!cv||!EQ_ANALYSER) return; const ctx=cv.getContext('2d'), data=new Uint8Array(EQ_ANALYSER.frequencyBinCount); (function frame(){ requestAnimationFrame(frame); EQ_ANALYSER.getByteFrequencyData(data); ctx.clearRect(0,0,cv.width,cv.height); const bw=cv.width/data.length; for(let i=0;i<data.length;i++){ const h=(data[i]/255)*cv.height; ctx.fillStyle=i%2===0?'#38BDF8':'#E5A00D'; ctx.fillRect(i*bw,cv.height-h,bw-2,h); } })(); }
    function renderEqSliders() { const box=document.getElementById('np-eq-grid'); if(!box) return; box.innerHTML=EQ_BANDS.map((f,i)=>`<div class="vm-eq-col"><input type="range" min="-12" max="12" step="1" value="${EQ_GAINS[i]}" oninput="setEqBand(${i},this.value)"><span class="mono" style="font-size:10px;color:var(--muted);">${f>=1000?(f/1000)+'k':f}</span></div>`).join(''); }
    function setEqBand(i,v) { EQ_GAINS[i]=Number(v); if(EQ_FILTERS[i]) EQ_FILTERS[i].gain.value=EQ_GAINS[i]; }
    function eqPreset(n) { const p=EQ_PRESETS[n]; if(!p) return; EQ_GAINS=[...p]; EQ_FILTERS.forEach((f,i)=>{f.gain.value=EQ_GAINS[i];}); renderEqSliders(); toast('EQ: '+n); }

    function renderMusic(q) {
      setBackdrop('');
      const albums=(LIB.albums||[]).filter(a=>!q||a.title.toLowerCase().includes(q)||a.artist.toLowerCase().includes(q));
      const tracks=(LIB.tracks||[]).filter(t=>!q||t.title.toLowerCase().includes(q)||t.artist.toLowerCase().includes(q)||t.album.toLowerCase().includes(q));
      document.getElementById('view-music').innerHTML=`<div class="vm-sec-hd" style="margin-top:0;"><h2 style="margin:0;">Hi-Fi Hudba</h2><div style="display:flex;gap:7px;"><button class="btn btn-sm vm-focusable ${MUSIC_SUB==='albums'?'btn-cyan':''}" onclick="MUSIC_SUB='albums';renderMusic('${esc(q)}')">Alba (${albums.length})</button><button class="btn btn-sm vm-focusable ${MUSIC_SUB==='tracks'?'btn-cyan':''}" onclick="MUSIC_SUB='tracks';renderMusic('${esc(q)}')">Skladby (${tracks.length})</button></div></div>${MUSIC_SUB==='albums'?`<div class="vm-grid albums">${albums.map(a=>`<div class="vm-card vm-focusable" tabindex="0" onclick="openAlbumDetail('${esc(a.media_key)}')"><div class="vm-poster sq">${a.cover_url?`<img src="${esc(a.cover_url)}">`:`<div class="vm-poster-fallback"><strong>${esc(a.title)}</strong></div>`}<div class="vm-play-ov"><div class="vm-play-circle">▶</div></div><span class="vm-top-badge">${esc(a.codec)}</span></div><div><strong>${esc(a.title)}</strong><div style="font-size:11.5px;color:var(--muted);">${esc(a.artist)}</div></div></div>`).join('')||'<div style="color:var(--muted);">Žádná alba.</div>'}</div>`:`<div>${tracks.map((t,i)=>`<div class="vm-ep-row vm-focusable" tabindex="0" onclick="playTrackQueue(${i})"><div class="mono" style="color:var(--cyan);text-align:center;">${t.track_no||(i+1)}</div><div><strong>${esc(t.title)}</strong><div style="font-size:11.5px;color:var(--muted);">${esc(t.artist)} • ${esc(t.album)}</div></div><span class="pill cyan">${esc(t.codec)}</span></div>`).join('')||'<div style="color:var(--muted);">Žádné skladby.</div>'}</div>`}`;
    }
    function openAlbumDetail(k) {
      const a=(LIB.albums||[]).find(x=>x.media_key===k); if(!a) return;
      CUR_DETAIL={kind:'album',key:k}; document.querySelectorAll('.vm-view').forEach(v=>v.classList.toggle('active',v.id==='view-detail')); CUR_TAB='detail'; setBackdrop(a.cover_url); window._ALB_TRACKS=a.tracks;
      document.getElementById('view-detail').innerHTML=`<button class="btn btn-sm vm-focusable" style="margin-bottom:14px;" onclick="openTab('music')">← Zpět na hudbu</button><div class="vm-detail-head" style="grid-template-columns:210px 1fr;"><div class="vm-poster sq">${a.cover_url?`<img src="${esc(a.cover_url)}">`:`<div class="vm-poster-fallback"><strong>${esc(a.title)}</strong></div>`}</div><div><span class="pill cyan">${esc(a.codec)} HI-FI</span><h1 style="margin:10px 0 6px;">${esc(a.title)}</h1><div style="font-size:15px;color:var(--muted);margin-bottom:18px;">${esc(a.artist)} • ${a.tracks_count} skladeb</div><button class="btn btn-amber vm-focusable" onclick="playAlbumList(0)">▶ Přehrát celé album</button></div></div><div>${a.tracks.map((t,i)=>`<div class="vm-ep-row vm-focusable" tabindex="0" style="cursor:pointer;" onclick="playAlbumList(${i})"><div class="mono" style="color:var(--cyan);text-align:center;">${t.track_no||(i+1)}</div><div><strong>${esc(t.title)}</strong><div style="font-size:11.5px;color:var(--muted);">${esc(t.artist)}</div></div><span class="pill">${fmtBytes(t.size_bytes)}</span></div>`).join('')}</div>`;
    }
    function playAlbumList(i) { AP_QUEUE=window._ALB_TRACKS||[]; apPlayAt(i); }
    function playTrackQueue(i) { AP_QUEUE=LIB.tracks||[]; apPlayAt(i); }
    async function apPlayAt(idx) {
      const tr=AP_QUEUE[idx]; if(!tr) return;
      AP_IDX=idx; initAudioGraph(); if(EQ_CTX&&EQ_CTX.state==='suspended') EQ_CTX.resume();
      AUDIO_EL.src=tr.stream_url; AUDIO_EL.play().catch(()=>{});
      document.getElementById('vm-music-bar').classList.add('show'); document.getElementById('mb-title').textContent=tr.title; document.getElementById('mb-artist').textContent=`${tr.artist} • ${tr.album}`; document.getElementById('mb-play').textContent='❚❚'; document.getElementById('np-title').textContent=tr.title; document.getElementById('np-sub').textContent=`${tr.artist} • ${tr.album} (${tr.codec})`;
      const cImg=document.getElementById('mb-cover'), cFb=document.getElementById('mb-cover-fb'), nImg=document.getElementById('np-img'), nFb=document.getElementById('np-img-fb');
      if(tr.cover_url){ cImg.src=tr.cover_url; cImg.style.display='block'; cFb.style.display='none'; nImg.src=tr.cover_url; nImg.style.display='block'; nFb.style.display='none'; } else { cImg.style.display='none'; cFb.style.display='grid'; nImg.style.display='none'; nFb.style.display='grid'; }
      LRC_LINES=[]; const lyrBox=document.getElementById('np-lyrics');
      if(tr.lrc_url){ try { const ld=await (await fetch(tr.lrc_url)).json(); LRC_LINES=ld.lines||[]; lyrBox.innerHTML=LRC_LINES.length?LRC_LINES.map((l,i)=>`<div id="lrc-${i}">${esc(l.text||'♪')}</div>`).join(''):`<pre style="white-space:pre-wrap;margin:0;">${esc(ld.raw||'')}</pre>`; } catch(e){ lyrBox.textContent='Text nedostupný.'; } } else lyrBox.textContent='Nahraj .lrc do složky alba.';
    }
    function apToggle() { if(AUDIO_EL.paused){ AUDIO_EL.play().catch(()=>{}); document.getElementById('mb-play').textContent='❚❚'; } else { AUDIO_EL.pause(); document.getElementById('mb-play').textContent='▶'; } }
    function apPrev() { if(AP_QUEUE.length) apPlayAt((AP_IDX-1+AP_QUEUE.length)%AP_QUEUE.length); }
    function apNext() { if(!AP_QUEUE.length) return; apPlayAt(AP_SHUF?Math.floor(Math.random()*AP_QUEUE.length):(AP_IDX+1)%AP_QUEUE.length); }
    function apSeek(v) { if(AUDIO_EL.duration) AUDIO_EL.currentTime=(Number(v)/1000)*AUDIO_EL.duration; }
    function apToggleShuffle() { AP_SHUF=!AP_SHUF; document.getElementById('mb-shuf').classList.toggle('btn-cyan',AP_SHUF); }
    function apToggleRepeat() { AP_REP=!AP_REP; document.getElementById('mb-rep').classList.toggle('btn-cyan',AP_REP); }
    AUDIO_EL.addEventListener('timeupdate',()=>{ document.getElementById('mb-cur').textContent=fmtSec(AUDIO_EL.currentTime); document.getElementById('mb-dur').textContent=fmtSec(AUDIO_EL.duration); if(AUDIO_EL.duration) document.getElementById('mb-seek').value=Math.round((AUDIO_EL.currentTime/AUDIO_EL.duration)*1000); if(LRC_LINES.length){ let act=-1; for(let i=0;i<LRC_LINES.length;i++) if(AUDIO_EL.currentTime>=LRC_LINES[i].time) act=i; LRC_LINES.forEach((_,i)=>{const r=document.getElementById('lrc-'+i); if(r){r.style.color=i===act?'var(--amber)':'var(--muted)';r.style.fontWeight=i===act?'800':'400';}}); } });
    AUDIO_EL.addEventListener('ended',()=>{ if(AP_REP){AUDIO_EL.currentTime=0;AUDIO_EL.play().catch(()=>{});} else apNext(); });
    function openNowPlaying() { renderEqSliders(); document.getElementById('vm-np').classList.add('open'); }
    function closeNowPlaying() { document.getElementById('vm-np').classList.remove('open'); }

    function moveSpatialFocus(dir) {
      const cands=Array.from(document.querySelectorAll('.vm-focusable,.btn,.vm-nav-btn')).filter(el=>{const r=el.getBoundingClientRect();return r.width>0&&r.height>0&&el.offsetParent!==null;});
      if(!cands.length) return;
      const cur=document.activeElement; if(!cur||!cands.includes(cur)){ cands[0].focus(); cands[0].scrollIntoView({block:'nearest',inline:'nearest',behavior:'smooth'}); return; }
      const cr=cur.getBoundingClientRect(), cx=cr.left+cr.width/2, cy=cr.top+cr.height/2; let best=null, bestScore=Infinity;
      for(const el of cands){ if(el===cur) continue; const r=el.getBoundingClientRect(), dx=r.left+r.width/2-cx, dy=r.top+r.height/2-cy; if(dir==='right'&&dx<=12) continue; if(dir==='left'&&dx>=-12) continue; if(dir==='down'&&dy<=12) continue; if(dir==='up'&&dy>=-12) continue; const sc=((dir==='left'||dir==='right')?Math.abs(dx):Math.abs(dy))+((dir==='left'||dir==='right')?Math.abs(dy):Math.abs(dx))*2.4; if(sc<bestScore){bestScore=sc;best=el;} }
      if(best){ best.focus(); best.scrollIntoView({block:'nearest',inline:'nearest',behavior:'smooth'}); }
    }
    function handleBackAction() { if(document.getElementById('vm-modal-bg').classList.contains('open')) closeVmModal(); else if(document.getElementById('vm-np').classList.contains('open')) closeNowPlaying(); else if(document.getElementById('vm-player').classList.contains('open')) vpClose(); else if(CUR_TAB==='detail') openTab('home'); }

    document.addEventListener('keydown',(e)=>{
      if(document.activeElement&&document.activeElement.tagName==='INPUT'&&document.activeElement.type!=='range'){ if(e.key==='Escape') document.activeElement.blur(); return; }
      if(e.key==='MediaPlayPause'){ e.preventDefault(); if(document.getElementById('vm-player').classList.contains('open')) vpToggle(); else apToggle(); return; }
      if(e.key==='MediaTrackNext'){ e.preventDefault(); if(document.getElementById('vm-player').classList.contains('open')) vpPlayNextEp(); else apNext(); return; }
      if(e.key==='MediaTrackPrevious'){ e.preventDefault(); apPrev(); return; }
      if(document.getElementById('vm-player').classList.contains('open')){
        osdWake();
        if(e.code==='Space'){e.preventDefault();vpToggle();} else if(e.key==='ArrowLeft'){e.preventDefault();vpSkip(-10);} else if(e.key==='ArrowRight'){e.preventDefault();vpSkip(10);} else if(e.key.toLowerCase()==='s'){e.preventDefault();vpSkipIntro();} else if(e.key.toLowerCase()==='f'){e.preventDefault();vpFullscreen();} else if(e.key.toLowerCase()==='m'){e.preventDefault();vpToggleMute();} else if(e.key.toLowerCase()==='n'){e.preventDefault();vpPlayNextEp();} else if(e.key==='Escape'||e.key==='Backspace'){e.preventDefault();vpClose();}
        return;
      }
      if(e.key==='ArrowRight'){e.preventDefault();moveSpatialFocus('right');} else if(e.key==='ArrowLeft'){e.preventDefault();moveSpatialFocus('left');} else if(e.key==='ArrowDown'){e.preventDefault();moveSpatialFocus('down');} else if(e.key==='ArrowUp'){e.preventDefault();moveSpatialFocus('up');} else if(e.key==='Enter'&&document.activeElement&&document.activeElement.classList.contains('vm-card')){e.preventDefault();document.activeElement.click();} else if(e.key==='Escape'||e.key==='Backspace'){e.preventDefault();handleBackAction();} else if(e.key.toLowerCase()==='t'){toggleTvMode();}
    });

    let GP_LAST=0;
    setInterval(()=>{ const gps=navigator.getGamepads?navigator.getGamepads():[], gp=gps&&gps[0]; if(!gp||Date.now()-GP_LAST<210) return; const b=gp.buttons; if(b[12]?.pressed){GP_LAST=Date.now();moveSpatialFocus('up');} else if(b[13]?.pressed){GP_LAST=Date.now();moveSpatialFocus('down');} else if(b[14]?.pressed){GP_LAST=Date.now();moveSpatialFocus('left');} else if(b[15]?.pressed){GP_LAST=Date.now();moveSpatialFocus('right');} else if(b[0]?.pressed){GP_LAST=Date.now();if(document.activeElement)document.activeElement.click();} else if(b[1]?.pressed){GP_LAST=Date.now();handleBackAction();} },90);
    setInterval(async()=>{ if(!VP.paused&&document.getElementById('vm-player').classList.contains('open')){ try{ const d=await (await fetch('/api/family/usage/ping',{method:'POST'})).json(); if((d.limit_reached||d.bedtime_locked)&&HOME.active_profile&&!HOME.active_profile.can_manage_family){vpClose();loadAll();} }catch(e){} } },60000);

    function playFileById(fid) { startVideoPlayer(fid, false); }
    applyTvMode(); loadAll();
  </script>
</body>
</html>
