import os
import re
import time
import json
import uuid
import sqlite3
import urllib.parse
import urllib.request
import urllib.error
from typing import Dict, Any, List, Optional, Tuple
from fastapi import APIRouter, Request, HTTPException, UploadFile, File, Form
from fastapi.responses import HTMLResponse, Response, RedirectResponse, StreamingResponse


# ==============================================================================
# 1. CHYTRÝ PARSER NÁZVŮ FILMŮ, SERIÁLŮ A HUDBY
# ==============================================================================
VIDEO_EXTS = (".mp4", ".mkv", ".webm", ".mov", ".avi", ".m4v")
AUDIO_EXTS = (".mp3", ".flac", ".wav", ".ogg", ".m4a", ".aac", ".opus")
SUB_EXTS = (".srt", ".vtt")
IMG_EXTS = (".jpg", ".jpeg", ".png", ".webp")

STREAM_FIRST_BURST = 2 * 1024 * 1024  # 2 MB na otevřený Range (okamžitý start & moov seek)
STREAM_IO_CHUNK = 65536
_HF_CDN_CACHE: Dict[str, Dict[str, Any]] = {}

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
    is_kids_folder = any(k in folder_path.lower() for k in ("pohadk", "pohádk", "kids", "deti", "děti", "anim"))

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
            "kids_hint": is_kids_folder,
        }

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
                "kids_hint": is_kids_folder,
            }

    movie_title, year = _clean_title(stem)
    return {
        "kind": "movie",
        "media_key": f"movie:{_slugify(movie_title)}_{year or 'x'}",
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
# 2. ZERO-RAM HTTP 206 RANGE STREAMER (LOKÁLNÍ DISK + PŘÍMÉ HF CDN STREAMOVÁNÍ)
# ==============================================================================
class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_NO_REDIR_OPENER = urllib.request.build_opener(_NoRedirect)


def _parse_range(range_header: Optional[str], total: Optional[int]) -> Tuple[bool, int, Optional[int]]:
    if not range_header or not range_header.startswith("bytes="):
        return False, 0, (total - 1 if total is not None else None)
    spec = range_header.replace("bytes=", "", 1).split(",")[0].strip()
    s_str, e_str = spec.split("-", 1)
    if not s_str and e_str and total is not None:
        # suffix range bytes=-500
        suf = int(e_str)
        start = max(0, total - suf)
        return True, start, total - 1
    start = int(s_str) if s_str else 0
    if e_str:
        end = int(e_str)
        if total is not None:
            end = min(end, total - 1)
    else:
        # Otevřený range (např. bytes=0-): pošli ihned max 2 MB dávku pro bleskový start MP4/MKV
        if total is not None:
            end = min(total - 1, start + STREAM_FIRST_BURST - 1)
        else:
            end = start + STREAM_FIRST_BURST - 1
    return True, max(0, start), end


def _stream_local_file(path: str, mime: str, range_header: Optional[str]) -> StreamingResponse:
    total = os.path.getsize(path)
    if total == 0:
        return Response(content=b"", status_code=200, media_type=mime)

    is_range, start, end = _parse_range(range_header, total)
    if start >= total:
        raise HTTPException(status_code=416, detail="Range Not Satisfiable")
    end = total - 1 if end is None else max(start, min(end, total - 1))
    length = end - start + 1

    def _iter():
        with open(path, "rb") as fp:
            fp.seek(start)
            rem = length
            while rem > 0:
                chunk = fp.read(min(STREAM_IO_CHUNK, rem))
                if not chunk:
                    break
                rem -= len(chunk)
                yield chunk

    headers = {
        "Accept-Ranges": "bytes",
        "Content-Length": str(length),
        "Cache-Control": "private, max-age=3600",
    }
    if is_range:
        headers["Content-Range"] = f"bytes {start}-{end}/{total}"
        return StreamingResponse(_iter(), status_code=206, media_type=mime, headers=headers)
    return StreamingResponse(_iter(), status_code=200, media_type=mime, headers=headers)


def _resolve_hf_cdn(repo: str, hf_path: str, repo_type: str, token: str) -> Optional[Dict[str, Any]]:
    cache_key = f"{repo_type}:{repo}:{hf_path}"
    cached = _HF_CDN_CACHE.get(cache_key)
    if cached and cached["expires"] > time.time():
        return cached

    prefix = "datasets/" if repo_type == "dataset" else ("spaces/" if repo_type == "space" else "")
    url = f"https://huggingface.co/{prefix}{repo}/resolve/main/{urllib.parse.quote(hf_path, safe='/')}"
    req_headers = {"User-Agent": "VaultMedia/2.0", "Range": "bytes=0-0"}
    if token:
        req_headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=req_headers, method="GET")
    try:
        with _NO_REDIR_OPENER.open(req, timeout=8) as resp:
            cr = resp.headers.get("Content-Range", "")
            total = int(cr.split("/")[-1]) if "/" in cr else None
            entry = {"url": url, "send_auth": True, "total": total, "expires": time.time() + 240}
            _HF_CDN_CACHE[cache_key] = entry
            return entry
    except urllib.error.HTTPError as herr:
        if herr.code in (301, 302, 303, 307, 308):
            loc = herr.headers.get("Location")
            if loc:
                cdn_url = urllib.parse.urljoin(url, loc)
                same_host = urllib.parse.urlparse(cdn_url).netloc == urllib.parse.urlparse(url).netloc
                entry = {"url": cdn_url, "send_auth": same_host, "total": None, "expires": time.time() + 240}
                _HF_CDN_CACHE[cache_key] = entry
                return entry
    except Exception:
        pass
    return None


def _stream_hf_direct(item: Dict[str, Any], mime: str, range_header: Optional[str], repo_type: str, token: str) -> Optional[StreamingResponse]:
    for repo_try, path_try in ((item.get("hf_repo"), item.get("hf_path")), (item.get("mirror_repo"), item.get("mirror_path"))):
        if not (repo_try and path_try):
            continue
        cache_key = f"{repo_type}:{repo_try}:{path_try}"
        for attempt in range(2):
            info = _resolve_hf_cdn(repo_try, path_try, repo_type, token)
            if not info:
                break
            total_hint = info.get("total") or (int(item.get("size_bytes") or 0) or None)
            is_range, start, end = _parse_range(range_header, total_hint)
            if not is_range and total_hint and total_hint > STREAM_FIRST_BURST:
                pass
            req_headers = {"User-Agent": "VaultMedia/2.0"}
            if info["send_auth"] and token:
                req_headers["Authorization"] = f"Bearer {token}"
            if is_range and end is not None:
                req_headers["Range"] = f"bytes={start}-{end}"

            try:
                req = urllib.request.Request(info["url"], headers=req_headers, method="GET")
                resp = urllib.request.urlopen(req, timeout=15)
                status = getattr(resp, "status", 200)
                resp_headers = {"Accept-Ranges": "bytes", "Cache-Control": "private, max-age=3600"}
                if resp.headers.get("Content-Range"):
                    resp_headers["Content-Range"] = resp.headers["Content-Range"]
                    if "/" in resp_headers["Content-Range"]:
                        try:
                            info["total"] = int(resp_headers["Content-Range"].split("/")[-1])
                        except Exception:
                            pass
                if resp.headers.get("Content-Length"):
                    resp_headers["Content-Length"] = resp.headers["Content-Length"]

                def _iter_remote(r=resp):
                    try:
                        while True:
                            chunk = r.read(STREAM_IO_CHUNK)
                            if not chunk:
                                break
                            yield chunk
                    finally:
                        try:
                            r.close()
                        except Exception:
                            pass

                return StreamingResponse(_iter_remote(), status_code=status, media_type=mime, headers=resp_headers)
            except urllib.error.HTTPError as herr:
                if herr.code in (401, 403) and attempt == 0:
                    _HF_CDN_CACHE.pop(cache_key, None)
                    continue
                break
            except Exception:
                _HF_CDN_CACHE.pop(cache_key, None)
                break
    return None


# ==============================================================================
# 3. TITULKY (.SRT -> .VTT + KÓDOVÁNÍ CZ + ČASOVÝ POSUN)
# ==============================================================================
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
    return code, LANG_NAMES.get(code, code.upper())


# ==============================================================================
# 4. TMDB ROZŠÍŘENÉ METADATA
# ==============================================================================
def _tmdb_get(path: str, api_key: str, params: Optional[Dict[str, str]] = None) -> Optional[Dict[str, Any]]:
    if not api_key:
        return None
    q = {"api_key": api_key, **(params or {})}
    url = f"https://api.themoviedb.org/3{path}?{urllib.parse.urlencode(q)}"
    try:
        req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "VaultMedia/2.0"})
        with urllib.request.urlopen(req, timeout=5.0) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def _tmdb_enrich_item(tmdb_id: int, kind: str, api_key: str) -> Dict[str, Any]:
    ep = f"/tv/{tmdb_id}" if kind in ("tv", "episode") else f"/movie/{tmdb_id}"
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
    cast = [
        {"name": a.get("name", ""), "role": a.get("character", ""), "photo": f"https://image.tmdb.org/t/p/w185{a['profile_path']}" if a.get("profile_path") else ""}
        for a in (cred.get("cast") or [])[:8]
    ]
    trailer = ""
    for v in ((det.get("videos") or {}).get("results") or []):
        if v.get("site") == "YouTube" and v.get("type") in ("Trailer", "Teaser"):
            trailer = f"https://www.youtube.com/embed/{v['key']}?autoplay=1"
            break
    kids_safe = 1 if (det.get("adult") is False and any("anim" in g.lower() or "rodinn" in g.lower() or "family" in g.lower() for g in genres)) else 0
    return {
        "genres": genres, "director": director, "cast": cast, "trailer_url": trailer,
        "kids_safe": kids_safe, "age_rating": 6 if kids_safe else (18 if det.get("adult") else 12),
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
        results = (_tmdb_get(ep, api_key, params) or {}).get("results") or []
    out = []
    for r in results[:8]:
        is_tv = ep == "/search/tv"
        dt = r.get("first_air_date") if is_tv else r.get("release_date")
        out.append({
            "tmdb_id": r.get("id"), "kind": "tv" if is_tv else "movie",
            "title": r.get("name") if is_tv else r.get("title"),
            "original_title": r.get("original_name") if is_tv else r.get("original_title"),
            "year": int(dt[:4]) if dt and len(dt) >= 4 else None,
            "overview": r.get("overview") or "", "rating": round(float(r.get("vote_average") or 0), 1),
            "poster_url": f"https://image.tmdb.org/t/p/w500{r['poster_path']}" if r.get("poster_path") else "",
            "backdrop_url": f"https://image.tmdb.org/t/p/w1280{r['backdrop_path']}" if r.get("backdrop_path") else "",
        })
    return out


# ==============================================================================
# 5. REGISTRACE VAULTMEDIA SERVERU 2.0 + STUDIO PRO RODIČE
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

    import main as _m

    def _fast_stream_file_item(item: Dict[str, Any], range_header: Optional[str] = None):
        mime = item.get("mime", "application/octet-stream")
        if "inline_content" in item and item["inline_content"] is not None:
            raw = item["inline_content"].encode("utf-8")
            total = len(raw)
            is_range, start, end = _parse_range(range_header, total)
            if is_range:
                end = total - 1 if end is None else max(start, min(end, total - 1))
                chunk = raw[start : end + 1]
                return Response(content=chunk, status_code=206, media_type=mime, headers={"Content-Range": f"bytes {start}-{end}/{total}", "Accept-Ranges": "bytes", "Content-Length": str(len(chunk))})
            return Response(content=raw, status_code=200, media_type=mime, headers={"Accept-Ranges": "bytes", "Content-Length": str(total)})

        lp = item.get("local_path")
        if lp and os.path.exists(lp):
            return _stream_local_file(lp, mime, range_header)

        if item.get("hf_path") and item.get("hf_repo"):
            hf_tok = getattr(_m, "HF_TOKEN", os.getenv("HF_TOKEN", "")).strip()
            hf_type = getattr(_m, "HF_REPO_TYPE", "dataset").strip()
            direct = _stream_hf_direct(item, mime, range_header, hf_type, hf_tok)
            if direct is not None:
                return direct

            hf_dl = getattr(_m, "hf_hub_download", None)
            if hf_dl:
                for repo_try, path_try in ((item["hf_repo"], item["hf_path"]), (item.get("mirror_repo"), item.get("mirror_path"))):
                    if not (repo_try and path_try):
                        continue
                    try:
                        dl = hf_dl(repo_id=repo_try, filename=path_try, repo_type=hf_type, token=hf_tok)
                        if dl and os.path.exists(dl):
                            item["local_path"] = dl
                            return _stream_local_file(dl, mime, range_header)
                    except Exception:
                        continue
        raise HTTPException(status_code=404, detail="Obsah nenalezen")

    # Zrychlí streaming i pro VFS Quick-Look a /api/files/raw/ v celém OS
    _m._stream_file_item = _fast_stream_file_item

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
                age_rating INTEGER DEFAULT 0,
                kids_safe INTEGER DEFAULT 0,
                intro_start INTEGER DEFAULT 0,
                intro_end INTEGER DEFAULT 0,
                credits_start INTEGER DEFAULT 0,
                director TEXT DEFAULT '',
                cast_json TEXT DEFAULT '[]',
                trailer_url TEXT DEFAULT '',
                updated_at TEXT NOT NULL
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
                conn.execute(f"ALTER TABLE media_meta ADD COLUMN {col_name} {col_def}")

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

    def _active_profile(request: Request, user: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if hasattr(app.state, "get_active_profile"):
            return app.state.get_active_profile(request, user)
        return {
            "id": f"u_{user['username'].lower()}",
            "name": user.get("display_name") or user["username"],
            "role": "parent", "max_rating": 18, "kids_mode": False,
            "can_upload_media": True, "can_manage_family": True,
            "bedtime_locked": False, "limit_reached": False,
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
        return f"prof:{prof['id']}"

    def _tmdb_key() -> str:
        return getattr(_m, "TMDB_API_KEY", os.getenv("TMDB_API_KEY", "")).strip()

    def _load_meta_map(conn: sqlite3.Connection) -> Dict[str, Dict[str, Any]]:
        rows = conn.execute("SELECT * FROM media_meta").fetchall()
        out = {}
        for r in rows:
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
        fam_owner = prof.get("family_owner", "")
        can_access = getattr(_m, "can_access_item", lambda usr, it: True)
        all_files = [
            f for f in STATE.get("files", [])
            if f.get("type") == "file" and not f.get("trashed") and not f.get("encrypted")
            and (bool(fam_owner) or can_access(u, f))
        ]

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
                        subs.append({"id": sf["id"], "name": sf["name"], "lang": code, "label": lbl, "url": f"/api/media/subtitles/{sf['id']}.vtt"})

                prog = prog_map.get(f["id"]) or {}
                mkey = parsed["media_key"]
                meta = meta_map.get(mkey, {})
                age_rating = int(meta.get("age_rating") if meta.get("age_rating") is not None else (0 if parsed.get("kids_hint") else 12))
                kids_safe = bool(meta.get("kids_safe") or parsed.get("kids_hint"))

                if apply_parental_filter:
                    if age_rating > max_rating:
                        continue
                    if kids_only and not kids_safe and age_rating > 6:
                        continue

                if parsed["kind"] == "movie":
                    movies.append({
                        "file_id": f["id"], "media_key": mkey, "kind": "movie",
                        "filename": f["name"], "folder": fpath,
                        "title": meta.get("title") or parsed["title"],
                        "year": meta.get("year") or parsed.get("year"),
                        "overview": meta.get("overview") or "",
                        "poster_url": meta.get("poster_url") or "",
                        "backdrop_url": meta.get("backdrop_url") or "",
                        "rating": meta.get("rating") or 0,
                        "genres": meta.get("genres") or [],
                        "director": meta.get("director") or "",
                        "cast": meta.get("cast") or [],
                        "trailer_url": meta.get("trailer_url") or "",
                        "tmdb_id": meta.get("tmdb_id"),
                        "age_rating": age_rating, "kids_safe": kids_safe,
                        "intro_start": int(meta.get("intro_start") or 0),
                        "intro_end": int(meta.get("intro_end") or 0),
                        "credits_start": int(meta.get("credits_start") or 0),
                        "badges": parsed["badges"],
                        "size_bytes": int(f.get("size_bytes", 0)),
                        "stream_url": f"/api/media/stream/{f['id']}",
                        "subtitles": subs, "progress": prog,
                        "created_at": f.get("created_at") or "",
                    })
                else:
                    sh = series_map.setdefault(mkey, {
                        "media_key": mkey, "kind": "tv",
                        "title": meta.get("title") or parsed["show_title"],
                        "year": meta.get("year") or parsed.get("year"),
                        "overview": meta.get("overview") or "",
                        "poster_url": meta.get("poster_url") or "",
                        "backdrop_url": meta.get("backdrop_url") or "",
                        "rating": meta.get("rating") or 0,
                        "genres": meta.get("genres") or [],
                        "director": meta.get("director") or "",
                        "cast": meta.get("cast") or [],
                        "trailer_url": meta.get("trailer_url") or "",
                        "tmdb_id": meta.get("tmdb_id"),
                        "age_rating": age_rating, "kids_safe": kids_safe,
                        "intro_start": int(meta.get("intro_start") or 0),
                        "intro_end": int(meta.get("intro_end") or 0),
                        "seasons": {}, "episodes_count": 0, "watched_count": 0,
                        "created_at": f.get("created_at") or "",
                    })
                    ep_obj = {
                        "file_id": f["id"], "filename": f["name"],
                        "season": parsed["season"], "episode": parsed["episode"],
                        "title": parsed["title"], "badges": parsed["badges"],
                        "size_bytes": int(f.get("size_bytes", 0)),
                        "stream_url": f"/api/media/stream/{f['id']}",
                        "subtitles": subs, "progress": prog,
                        "intro_start": int(meta.get("intro_start") or 0),
                        "intro_end": int(meta.get("intro_end") or 0),
                        "created_at": f.get("created_at") or "",
                    }
                    sh["seasons"].setdefault(str(parsed["season"]), []).append(ep_obj)
                    sh["episodes_count"] += 1
                    if prog.get("completed"):
                        sh["watched_count"] += 1

            elif low.endswith(AUDIO_EXTS):
                parsed = parse_audio_metadata(f["name"], fpath)
                a_stem = low.rsplit(".", 1)[0]
                lrc_id = folder_lrc.get((pid, a_stem))
                imgs = folder_images.get(pid, [])
                cover_file = next((im for im in imgs if im["name"].lower().startswith(("cover", "folder", "front", "album"))), imgs[0]) if imgs else None
                akey = parsed["media_key"]
                meta = meta_map.get(akey, {})
                cover_url = meta.get("poster_url") or (f"/api/media/stream/{cover_file['id']}" if cover_file else "")

                tr_obj = {
                    "file_id": f["id"], "media_key": akey,
                    "title": parsed["title"], "artist": parsed["artist"], "album": parsed["album"],
                    "track_no": parsed["track_no"], "codec": parsed["codec"],
                    "size_bytes": int(f.get("size_bytes", 0)),
                    "stream_url": f"/api/media/stream/{f['id']}",
                    "cover_url": cover_url,
                    "lrc_url": f"/api/media/lyrics/{lrc_id}" if lrc_id else "",
                    "folder": fpath,
                }
                tracks_all.append(tr_obj)
                alb = albums_map.setdefault(akey, {
                    "media_key": akey, "kind": "album",
                    "title": meta.get("title") or parsed["album"],
                    "artist": parsed["artist"], "cover_url": cover_url,
                    "codec": parsed["codec"], "tracks": [],
                })
                if cover_url and not alb["cover_url"]:
                    alb["cover_url"] = cover_url
                alb["tracks"].append(tr_obj)

        series_list: List[Dict[str, Any]] = []
        for sh in series_map.values():
            sorted_seasons = {}
            for s_k in sorted(sh["seasons"].keys(), key=lambda x: int(x)):
                sorted_seasons[s_k] = sorted(sh["seasons"][s_k], key=lambda e: (e["episode"], e["filename"]))
            sh["seasons"] = sorted_seasons
            sh["seasons_count"] = len(sorted_seasons)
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

    # ==================== ULTRA-RYCHLÝ STREAMING & TITULKY ====================
    @router.get("/api/media/stream/{file_id}")
    def media_stream(file_id: str, request: Request):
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
            return RedirectResponse(url=f"/api/delta/stream/{file_id}", status_code=307)
        return _fast_stream_file_item(item, range_header=request.headers.get("Range"))

    @router.get("/api/media/subtitles/{file_id}.vtt")
    def media_subtitle_vtt(file_id: str, request: Request, offset: float = 0.0):
        require_user(request)
        item = next((f for f in STATE.get("files", []) if f["id"] == file_id and f.get("type") == "file"), None)
        if not item:
            raise HTTPException(status_code=404)
        return Response(content=convert_to_vtt(_read_item_bytes(item), offset_sec=offset), media_type="text/vtt; charset=utf-8")

    @router.post("/api/media/subtitles/upload")
    async def media_subtitle_upload(request: Request, video_file_id: str = Form(...), lang: str = Form("cs"), file: UploadFile = File(...)):
        u, _ = _require_media_admin(request)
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
            "id": fid, "name": sub_name, "type": "file",
            "mime": "text/vtt" if ext == "vtt" else "application/x-subrip",
            "parent_id": pid, "slug": _slugify(sub_name),
            "locked": False, "encrypted": False, "trashed": False,
            "acl": vid.get("acl", "private"), "allowed_users": list(vid.get("allowed_users", [])),
            "tags": ["subtitles"], "share_token": uuid.uuid4().hex[:10], "size_bytes": len(raw),
            "hf_repo": hf_info.get("hf_repo", ""), "hf_path": hf_info.get("hf_path", ""),
            "local_path": local_path, "versions": [], "created_at": now_iso(), "updated_at": now_iso(),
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
            watched_any = any((e.get("progress") or {}).get("completed") for e in all_eps)
            if in_prog:
                ep = in_prog[-1]
                continue_watching.append({
                    "kind": "episode", "media_key": sh["media_key"], "file_id": ep["file_id"],
                    "title": sh["title"], "subtitle": f"S{ep['season']:02d}E{ep['episode']:02d} • {ep['title']}",
                    "poster_url": sh.get("poster_url") or "", "backdrop_url": sh.get("backdrop_url") or "",
                    "progress": ep["progress"], "updated_at": ep["progress"].get("updated_at") or "",
                })
            elif watched_any:
                nxt = next((e for e in all_eps if not (e.get("progress") or {}).get("completed")), None)
                if nxt:
                    up_next.append({
                        "kind": "episode", "media_key": sh["media_key"], "file_id": nxt["file_id"],
                        "title": sh["title"], "subtitle": f"Další: S{nxt['season']:02d}E{nxt['episode']:02d} • {nxt['title']}",
                        "poster_url": sh.get("poster_url") or "", "backdrop_url": sh.get("backdrop_url") or "",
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
                "poster_url": m0.get("poster_url") or "", "backdrop_url": m0.get("backdrop_url") or "", "rating": m0.get("rating") or 0,
            }
        elif series:
            s0 = series[0]
            first_ep = next((eps[0] for eps in s0["seasons"].values() if eps), None)
            hero = {
                "kind": "tv", "media_key": s0["media_key"], "file_id": first_ep["file_id"] if first_ep else "",
                "title": s0["title"], "subtitle": s0.get("overview") or f"{s0['seasons_count']} řad • {s0['episodes_count']} epizod",
                "poster_url": s0.get("poster_url") or "", "backdrop_url": s0.get("backdrop_url") or "", "rating": s0.get("rating") or 0,
            }

        scope_key = _profile_scope_key(prof)
        with _get_conn() as conn:
            cols = [dict(r) for r in conn.execute("SELECT * FROM media_collections WHERE owner=? ORDER BY created_at DESC", (scope_key,)).fetchall()]
            for c in cols:
                c["items"] = json.loads(c.get("items_json") or "[]")

        return {
            "ok": True, "active_profile": prof, "hero": hero,
            "continue_watching": continue_watching[:12], "up_next": up_next[:12],
            "recent_movies": movies[:18], "recent_series": series[:18], "recent_albums": albums[:18],
            "collections": cols, "tmdb_configured": lib["tmdb_configured"],
            "stats": {"movies": len(movies), "series": len(series), "episodes": sum(s["episodes_count"] for s in series), "albums": len(albums), "tracks": len(lib["tracks"])},
        }

    @router.get("/api/media/library")
    def media_library(request: Request):
        u, prof = _require_profile(request)
        lib = _scan_library(u, prof, apply_parental_filter=True)
        scope_key = _profile_scope_key(prof)
        with _get_conn() as conn:
            cols = [dict(r) for r in conn.execute("SELECT * FROM media_collections WHERE owner=? ORDER BY created_at DESC", (scope_key,)).fetchall()]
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
                """INSERT INTO media_progress (username, file_id, position_sec, duration_sec, completed, updated_at)
                   VALUES (?,?,?,?,?,?)
                   ON CONFLICT(username, file_id) DO UPDATE SET
                     position_sec=excluded.position_sec, duration_sec=excluded.duration_sec,
                     completed=excluded.completed, updated_at=excluded.updated_at""",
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
        scope_key = _profile_scope_key(prof)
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
                    (scope_key, str(fid), 0, 0, watched, now_iso()),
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
                    items.remove(item_key); added = False
                else:
                    items.append(item_key); added = True
                conn.execute("UPDATE media_collections SET items_json=? WHERE id=?", (json.dumps(items), row["id"]))
            else:
                items = [item_key]; added = True
                conn.execute(
                    "INSERT INTO media_collections (id, owner, name, kind, items_json, created_at) VALUES (?,?,?,?,?,?)",
                    (f"col_{uuid.uuid4().hex[:8]}", scope_key, cname, kind, json.dumps(items), now_iso()),
                )
            conn.commit()
        return {"ok": True, "added": added, "items": items}

    # ==================== STUDIO ADMIN ENDPOINTY (POUZE RODIČ / ADMIN) ====================
    @router.get("/api/media/studio/overview")
    def media_studio_overview(request: Request):
        u, prof = _require_media_admin(request)
        lib = _scan_library(u, prof, apply_parental_filter=False)
        total_bytes = sum(m["size_bytes"] for m in lib["movies"]) + sum(
            ep["size_bytes"] for s in lib["series"] for eps in s["seasons"].values() for ep in eps
        ) + sum(t["size_bytes"] for t in lib["tracks"])
        return {"ok": True, "profile": prof, "total_bytes": total_bytes, **lib}

    @router.post("/api/media/tmdb-search")
    async def media_tmdb_search(request: Request):
        _require_media_admin(request)
        body = await request.json()
        key = _tmdb_key()
        if not key:
            return {"ok": True, "tmdb_configured": False, "results": []}
        q = str(body.get("query") or "").strip()
        kind = str(body.get("kind") or "movie")
        year = body.get("year")
        return {"ok": True, "tmdb_configured": True, "results": _tmdb_search(q, kind, key, int(year) if year else None)}

    @router.post("/api/media/meta")
    async def media_save_meta(request: Request):
        u, _ = _require_media_admin(request)
        body = await request.json()
        mkey = str(body.get("media_key") or "").strip()
        if not mkey:
            raise HTTPException(status_code=400, detail="Chybí media_key")

        extra: Dict[str, Any] = {}
        if body.get("tmdb_id") and _tmdb_key() and not body.get("cast"):
            extra = _tmdb_enrich_item(int(body["tmdb_id"]), str(body.get("kind") or "movie"), _tmdb_key())

        age_rating = int(body.get("age_rating") if body.get("age_rating") is not None else extra.get("age_rating", 0))
        kids_safe = 1 if (body.get("kids_safe") if "kids_safe" in body else extra.get("kids_safe", 0)) else 0
        genres = body.get("genres") or extra.get("genres") or []
        cast = body.get("cast") or extra.get("cast") or []

        with _get_conn() as conn:
            conn.execute(
                """INSERT INTO media_meta
                   (media_key, kind, title, original_title, year, overview, poster_url, backdrop_url, rating,
                    genres_json, tmdb_id, age_rating, kids_safe, intro_start, intro_end, credits_start,
                    director, cast_json, trailer_url, updated_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                   ON CONFLICT(media_key) DO UPDATE SET
                     title=excluded.title, original_title=excluded.original_title, year=excluded.year,
                     overview=excluded.overview, poster_url=excluded.poster_url, backdrop_url=excluded.backdrop_url,
                     rating=excluded.rating, genres_json=excluded.genres_json, tmdb_id=excluded.tmdb_id,
                     age_rating=excluded.age_rating, kids_safe=excluded.kids_safe,
                     intro_start=excluded.intro_start, intro_end=excluded.intro_end, credits_start=excluded.credits_start,
                     director=excluded.director, cast_json=excluded.cast_json, trailer_url=excluded.trailer_url,
                     updated_at=excluded.updated_at""",
                (
                    mkey, str(body.get("kind") or "movie"), str(body.get("title") or "Bez názvu")[:160],
                    str(body.get("original_title") or "")[:160], int(body["year"]) if body.get("year") else None,
                    str(body.get("overview") or "")[:2000], str(body.get("poster_url") or "")[:500],
                    str(body.get("backdrop_url") or "")[:500], float(body.get("rating") or 0),
                    json.dumps(genres, ensure_ascii=False), int(body["tmdb_id"]) if body.get("tmdb_id") else None,
                    age_rating, kids_safe,
                    int(body.get("intro_start") or 0), int(body.get("intro_end") or 0), int(body.get("credits_start") or 0),
                    str(body.get("director") or extra.get("director") or "")[:120],
                    json.dumps(cast, ensure_ascii=False), str(body.get("trailer_url") or extra.get("trailer_url") or "")[:300],
                    now_iso(),
                ),
            )
            conn.commit()
        add_audit(u["username"], "MEDIA_META_SAVE", "INFO", f"Upravena metadata {mkey} ({age_rating}+)")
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
                        """INSERT INTO media_meta
                           (media_key, kind, title, original_title, year, overview, poster_url, backdrop_url, rating,
                            genres_json, tmdb_id, age_rating, kids_safe, director, cast_json, trailer_url, updated_at)
                           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                           ON CONFLICT(media_key) DO UPDATE SET
                             title=excluded.title, year=excluded.year, overview=excluded.overview,
                             poster_url=excluded.poster_url, backdrop_url=excluded.backdrop_url,
                             rating=excluded.rating, genres_json=excluded.genres_json, tmdb_id=excluded.tmdb_id,
                             age_rating=excluded.age_rating, kids_safe=excluded.kids_safe,
                             director=excluded.director, cast_json=excluded.cast_json, trailer_url=excluded.trailer_url,
                             updated_at=excluded.updated_at""",
                        (
                            item["media_key"], item["kind"], top["title"] or item["title"],
                            top.get("original_title") or "", top.get("year") or item.get("year"),
                            top.get("overview") or "", top.get("poster_url") or "",
                            top.get("backdrop_url") or "", top.get("rating") or 0,
                            json.dumps(extra.get("genres") or [], ensure_ascii=False), top.get("tmdb_id"),
                            extra.get("age_rating", 12), extra.get("kids_safe", 0),
                            extra.get("director", ""), json.dumps(extra.get("cast") or [], ensure_ascii=False),
                            extra.get("trailer_url", ""), now_iso(),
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
        add_audit(u["username"], "MEDIA_DELETE", "WARN", f"Soubor {file_id} přesunut do koše z Media Studia")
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
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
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
        <p style="font-size:12.5px; color:var(--muted); margin:0 0 12px;">Soubory nad 20 MB běží po 4MB blocích. Pro pohádky vytvoř složku např. <span class="mono">Pohádky</span> a soubory dostanou automaticky označení Pro děti.</p>
        <select class="sel" id="up-folder"><option value="">Kořen (/)</option></select>
        <div style="display:flex; gap:6px; margin-bottom:10px;">
          <input class="inp" id="up-new-fld" placeholder="Nová složka (např. Pohádky)" style="margin:0;">
          <button class="btn" onclick="mkFld()">Vytvořit</button>
        </div>
        <div id="up-drop" onclick="document.getElementById('up-f').click()" style="border:2px dashed rgba(229,160,13,0.45); border-radius:16px; padding:32px 16px; text-align:center; cursor:pointer; background:rgba(229,160,13,0.04);">
          <strong>Klikni nebo sem přetáhni média (.mp4, .mkv, .flac, .srt)</strong>
          <input id="up-f" type="file" multiple style="display:none;" onchange="doUpload(this.files)">
        </div>
        <div id="up-prog" style="display:none; margin-top:12px;">
          <div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:4px;"><strong id="up-st">Nahrávám...</strong><span class="mono" id="up-pct">0%</span></div>
          <div style="height:7px;background:#03050a;border-radius:99px;overflow:hidden;"><div id="up-bar" style="height:100%;width:0%;background:var(--amber);"></div></div>
        </div>
      </div>

      <div class="card">
        <h3 style="margin:0 0 12px;">Přehled knihovny</h3>
        <div id="st-kpis" style="display:grid; grid-template-columns:repeat(2,1fr); gap:10px; margin-bottom:14px;"></div>
        <input class="inp" id="st-q" placeholder="Filtrovat filmy a seriály..." oninput="renderCatalog()">
        <div id="st-list" style="max-height:360px; overflow-y:auto;"></div>
      </div>
    </div>
  </div>

  <div class="modal-bg" id="ed-bg" onclick="if(event.target===this)this.classList.remove('open')">
    <div class="modal" id="ed-box"></div>
  </div>

  <script>
    let DATA = { movies:[], series:[], albums:[] };
    function esc(s) { return String(s||'').replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    function fmtB(n) { return (n/(1024*1024*1024)>=1 ? (n/(1024*1024*1024)).toFixed(2)+' GB' : (n/(1024*1024)).toFixed(1)+' MB'); }

    async function load() {
      const [ov, boot] = await Promise.all([(await fetch('/api/media/studio/overview')).json(), (await fetch('/api/bootstrap')).json()]);
      DATA = ov;
      const flds = (boot.files || []).filter(f => f.type === 'folder' && !f.trashed);
      document.getElementById('up-folder').innerHTML = '<option value="">Kořen (/)</option>' + flds.map(f=>`<option value="${esc(f.id)}">${esc(f.name)}</option>`).join('');
      document.getElementById('st-kpis').innerHTML = `
        <div style="padding:12px;border-radius:12px;background:rgba(255,255,255,0.03);border:1px solid var(--border);"><strong>${(ov.movies||[]).length} Filmů</strong><div style="font-size:11px;color:var(--muted);">Samostatné tituly</div></div>
        <div style="padding:12px;border-radius:12px;background:rgba(255,255,255,0.03);border:1px solid var(--border);"><strong>${(ov.series||[]).length} Seriálů</strong><div style="font-size:11px;color:var(--muted);">Celkem řad a epizod</div></div>
        <div style="padding:12px;border-radius:12px;background:rgba(255,255,255,0.03);border:1px solid var(--border);"><strong>${(ov.albums||[]).length} Alb Hi-Fi</strong><div style="font-size:11px;color:var(--muted);">${(ov.tracks||[]).length} skladeb</div></div>
        <div style="padding:12px;border-radius:12px;background:rgba(255,255,255,0.03);border:1px solid var(--border);"><strong class="mono">${fmtB(ov.total_bytes||0)}</strong><div style="font-size:11px;color:var(--muted);">Objem médií</div></div>
      `;
      renderCatalog();
    }

    function renderCatalog() {
      const q = (document.getElementById('st-q').value || '').trim().toLowerCase();
      const items = [...(DATA.movies||[]), ...(DATA.series||[])].filter(x => !q || x.title.toLowerCase().includes(q));
      document.getElementById('st-list').innerHTML = items.map(it => `
        <div style="display:flex; justify-content:space-between; align-items:center; padding:10px; border:1px solid var(--border); border-radius:12px; margin-bottom:7px; gap:10px;">
          <div style="min-width:0;">
            <strong style="display:block; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(it.title)}</strong>
            <div style="font-size:11px; color:var(--muted);">
              <span class="pill ${it.kids_safe?'ok':''}">${it.age_rating}+ ${it.kids_safe?'• PRO DĚTI':''}</span>
              ${it.kind==='tv' ? ` • ${it.episodes_count} epizod` : ` • ${fmtB(it.size_bytes)}`}
              ${it.intro_end ? ` • Intro ${it.intro_start}–${it.intro_end}s` : ''}
            </div>
          </div>
          <div style="display:flex; gap:5px; flex-shrink:0;">
            <button class="btn" style="padding:5px 10px;font-size:11.5px;" onclick="editItem('${esc(it.media_key)}')">Nastavení & Věk</button>
            ${it.file_id ? `<button class="btn btn-bad" style="padding:5px 10px;font-size:11.5px;" onclick="delFile('${esc(it.file_id)}')">Smazat</button>` : ''}
          </div>
        </div>
      `).join('') || '<div style="color:var(--muted);">Žádná videa v knihovně.</div>';
    }

    function editItem(mkey) {
      const it = [...(DATA.movies||[]), ...(DATA.series||[])].find(x => x.media_key === mkey);
      if (!it) return;
      document.getElementById('ed-box').innerHTML = `
        <h3 style="margin:0 0 12px;">Správa: ${esc(it.title)}</h3>
        ${DATA.tmdb_configured ? `<div style="display:flex;gap:6px;margin-bottom:8px;"><input class="inp" id="tm-q" value="${esc(it.title)}" style="margin:0;"><button class="btn btn-pri" onclick="findTmdb('${esc(mkey)}','${esc(it.kind)}')">TMDB</button></div><div id="tm-out" style="max-height:140px;overflow:auto;margin-bottom:8px;"></div>` : ''}
        <label style="font-size:11px;color:var(--muted);">Název</label><input class="inp" id="e-title" value="${esc(it.title)}">
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;">
          <div><label style="font-size:11px;color:var(--muted);">Věkový limit</label><select class="sel" id="e-age">${[0,6,12,15,18].map(v => `<option value="${v}" ${it.age_rating===v?'selected':''}>${v}+ let</option>`).join('')}</select></div>
          <div><label style="font-size:11px;color:var(--muted);">Rok</label><input class="inp" id="e-year" value="${it.year||''}"></div>
        </div>
        <label style="display:flex;align-items:center;gap:8px;margin-bottom:10px;cursor:pointer;"><input type="checkbox" id="e-kids" ${it.kids_safe?'checked':''}> Označit jako bezpečné pro děti (Kids Safe)</label>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;">
          <div><label style="font-size:11px;color:var(--muted);">Skip Intro OD (s)</label><input class="inp mono" id="e-is" type="number" value="${it.intro_start||0}"></div>
          <div><label style="font-size:11px;color:var(--muted);">Skip Intro DO (s)</label><input class="inp mono" id="e-ie" type="number" value="${it.intro_end||0}"></div>
        </div>
        <label style="font-size:11px;color:var(--muted);">Plakát URL</label><input class="inp" id="e-post" value="${esc(it.poster_url||'')}">
        <label style="font-size:11px;color:var(--muted);">Pozadí URL</label><input class="inp" id="e-back" value="${esc(it.backdrop_url||'')}">
        <label style="font-size:11px;color:var(--muted);">Popis</label><textarea class="txt" id="e-ov" rows="3">${esc(it.overview||'')}</textarea>
        <div style="display:flex;justify-content:flex-end;gap:8px;margin-top:8px;">
          <button class="btn" onclick="document.getElementById('ed-bg').classList.remove('open')">Zavřít</button>
          <button class="btn btn-amber" onclick="saveItem('${esc(mkey)}','${esc(it.kind)}')">Uložit nastavení</button>
        </div>
      `;
      document.getElementById('ed-bg').classList.add('open');
    }

    async function findTmdb(mkey, kind) {
      const d = await (await fetch('/api/media/tmdb-search', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({query:document.getElementById('tm-q').value, kind}) })).json();
      window._TRES = d.results || [];
      document.getElementById('tm-out').innerHTML = window._TRES.map((r,i)=>`<div style="display:flex;justify-content:space-between;padding:6px;border-bottom:1px solid var(--border);font-size:12px;"><span>${esc(r.title)} (${r.year||'-'})</span><button class="btn" style="padding:3px 8px;font-size:11px;" onclick="pickTmdb('${esc(mkey)}','${esc(kind)}',${i})">Vybrat</button></div>`).join('');
    }
    async function pickTmdb(mkey, kind, i) {
      const r = window._TRES[i];
      await fetch('/api/media/meta', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({media_key:mkey, kind, ...r}) });
      document.getElementById('ed-bg').classList.remove('open'); load();
    }
    async function saveItem(mkey, kind) {
      await fetch('/api/media/meta', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({
          media_key:mkey, kind, title:document.getElementById('e-title').value,
          year:document.getElementById('e-year').value || null,
          age_rating:Number(document.getElementById('e-age').value),
          kids_safe:document.getElementById('e-kids').checked,
          intro_start:Number(document.getElementById('e-is').value || 0),
          intro_end:Number(document.getElementById('e-ie').value || 0),
          poster_url:document.getElementById('e-post').value,
          backdrop_url:document.getElementById('e-back').value,
          overview:document.getElementById('e-ov').value
        })
      });
      document.getElementById('ed-bg').classList.remove('open'); load();
    }
    async function autoEnrich() {
      const r = await fetch('/api/media/auto-enrich', { method:'POST' });
      if (r.ok) { const d = await r.json(); alert('Doplněno z TMDB: ' + d.enriched); load(); }
      else alert('Nastav TMDB_API_KEY v proměnných serveru.');
    }
    async function delFile(fid) {
      if (!confirm('Přesunout soubor do koše?')) return;
      await fetch('/api/media/file/' + encodeURIComponent(fid), { method:'DELETE' }); load();
    }
    async function mkFld() {
      const name = document.getElementById('up-new-fld').value.trim(); if (!name) return;
      await fetch('/api/ultra/files/mkdir', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({name, parent_id:document.getElementById('up-folder').value||null}) });
      document.getElementById('up-new-fld').value = ''; load();
    }
    async function doUpload(files) {
      if (!files || !files.length) return;
      const pid = document.getElementById('up-folder').value || null;
      const box = document.getElementById('up-prog'), st = document.getElementById('up-st'), bar = document.getElementById('up-bar'), pct = document.getElementById('up-pct');
      box.style.display = 'block';
      for (const f of Array.from(files)) {
        st.textContent = 'Nahrávám: ' + f.name;
        if (f.size > 20 * 1024 * 1024) {
          const CS = 4 * 1024 * 1024, tot = Math.max(1, Math.ceil(f.size / CS)), hs = [];
          for (let i = 0; i < tot; i++) {
            const dg = await crypto.subtle.digest('SHA-256', await f.slice(i*CS, Math.min(f.size,(i+1)*CS)).arrayBuffer());
            hs.push(Array.from(new Uint8Array(dg)).map(b => b.toString(16).padStart(2,'0')).join(''));
          }
          const plan = await (await fetch('/api/delta/plan', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({hashes:hs}) })).json();
          const miss = new Set(plan.missing || []), sent = new Set();
          for (let i = 0; i < tot; i++) {
            if (miss.has(hs[i]) && !sent.has(hs[i])) { await fetch('/api/delta/chunk/' + hs[i], { method:'PUT', body:f.slice(i*CS, Math.min(f.size,(i+1)*CS)) }); sent.add(hs[i]); }
            const p = Math.round(((i+1)/tot)*100); bar.style.width = p+'%'; pct.textContent = p+'%';
          }
          await fetch('/api/delta/commit', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({name:f.name, mime:f.type, size_bytes:f.size, chunk_size:CS, chunks:hs, parent_id:pid}) });
        } else {
          const fd = new FormData(); fd.append('file', f); if (pid) fd.append('parent_id', pid);
          await fetch('/api/files/upload', { method:'POST', body:fd });
          bar.style.width = '100%'; pct.textContent = '100%';
        }
      }
      st.textContent = 'Hotovo!'; load();
    }
    const dz = document.getElementById('up-drop');
    dz.addEventListener('dragover', e => { e.preventDefault(); dz.style.borderColor = '#22C55E'; });
    dz.addEventListener('drop', e => { e.preventDefault(); doUpload(e.dataTransfer.files); });
    load();
  </script>
</body>
</html>
"""
