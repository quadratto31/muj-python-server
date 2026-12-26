import os
import json
import time
import uuid
import sqlite3
import threading
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Request, HTTPException


def _resolve_db_path(node_id: str) -> str:
    env_dir = os.getenv("DATA_DIR", "").strip()
    if env_dir:
        base = env_dir
    elif os.path.isdir("/data") and os.access("/data", os.W_OK):
        base = "/data"
    else:
        base = "/tmp"
    os.makedirs(base, exist_ok=True)
    return os.path.join(base, f"vaultgrid_ultra_{node_id}.db")


class VaultGridDB:
    def __init__(self, db_path: str, node_id: str) -> None:
        self.db_path = db_path
        self.node_id = node_id
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(db_path, check_same_thread=False, timeout=15.0)
        self._conn.row_factory = sqlite3.Row
        self._init_pragmas_and_schema()

    def _init_pragmas_and_schema(self) -> None:
        with self._lock, self._conn:
            cur = self._conn.cursor()
            cur.execute("PRAGMA journal_mode = WAL;")
            cur.execute("PRAGMA synchronous = NORMAL;")
            cur.execute("PRAGMA temp_store = MEMORY;")
            cur.execute("PRAGMA cache_size = -16000;")
            cur.execute("PRAGMA foreign_keys = ON;")

            cur.execute("""
                CREATE TABLE IF NOT EXISTS vfs_items (
                    id TEXT PRIMARY KEY,
                    node_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    type TEXT NOT NULL,
                    mime TEXT DEFAULT 'application/octet-stream',
                    parent_id TEXT,
                    slug TEXT DEFAULT '',
                    acl TEXT DEFAULT 'private',
                    locked INTEGER DEFAULT 0,
                    encrypted INTEGER DEFAULT 0,
                    trashed INTEGER DEFAULT 0,
                    is_delta INTEGER DEFAULT 0,
                    size_bytes INTEGER DEFAULT 0,
                    share_token TEXT DEFAULT '',
                    tags_json TEXT DEFAULT '[]',
                    meta_json TEXT DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
            """)
            cur.execute("CREATE INDEX IF NOT EXISTS idx_vfs_node_parent ON vfs_items(node_id, parent_id, trashed);")
            cur.execute("CREATE INDEX IF NOT EXISTS idx_vfs_name ON vfs_items(name COLLATE NOCASE);")
            cur.execute("CREATE INDEX IF NOT EXISTS idx_vfs_slug ON vfs_items(slug);")

            cur.execute("""
                CREATE TABLE IF NOT EXISTS audit_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ext_id TEXT UNIQUE,
                    node_id TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    level TEXT NOT NULL,
                    action TEXT NOT NULL,
                    detail TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
            """)
            cur.execute("CREATE INDEX IF NOT EXISTS idx_audit_node_id ON audit_events(node_id, id DESC);")

            cur.execute("""
                CREATE TABLE IF NOT EXISTS telemetry_samples (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts REAL NOT NULL,
                    cpu_pct REAL DEFAULT 0,
                    ram_pct REAL DEFAULT 0,
                    disk_pct REAL DEFAULT 0,
                    net_rx_kb REAL DEFAULT 0,
                    net_tx_kb REAL DEFAULT 0,
                    active_peers INTEGER DEFAULT 0
                );
            """)
            cur.execute("CREATE INDEX IF NOT EXISTS idx_tele_ts ON telemetry_samples(ts DESC);")

            cur.execute("""
                CREATE TABLE IF NOT EXISTS kv_store (
                    key TEXT PRIMARY KEY,
                    value_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
            """)

    def upsert_file(self, item: Dict[str, Any]) -> None:
        core_keys = {
            "id", "name", "type", "mime", "parent_id", "slug", "acl",
            "locked", "encrypted", "trashed", "is_delta", "size_bytes",
            "share_token", "tags", "created_at", "updated_at",
        }
        meta = {k: v for k, v in item.items() if k not in core_keys}
        with self._lock, self._conn:
            self._conn.execute(
                """
                INSERT INTO vfs_items (
                    id, node_id, name, type, mime, parent_id, slug, acl,
                    locked, encrypted, trashed, is_delta, size_bytes, share_token,
                    tags_json, meta_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name=excluded.name, type=excluded.type, mime=excluded.mime,
                    parent_id=excluded.parent_id, slug=excluded.slug, acl=excluded.acl,
                    locked=excluded.locked, encrypted=excluded.encrypted,
                    trashed=excluded.trashed, is_delta=excluded.is_delta,
                    size_bytes=excluded.size_bytes, share_token=excluded.share_token,
                    tags_json=excluded.tags_json, meta_json=excluded.meta_json,
                    updated_at=excluded.updated_at;
                """,
                (
                    str(item["id"]), self.node_id, str(item["name"]), str(item["type"]),
                    str(item.get("mime") or "application/octet-stream"),
                    item.get("parent_id"), str(item.get("slug") or ""),
                    str(item.get("acl") or "private"),
                    1 if item.get("locked") else 0,
                    1 if item.get("encrypted") else 0,
                    1 if item.get("trashed") else 0,
                    1 if item.get("is_delta") else 0,
                    int(item.get("size_bytes") or 0),
                    str(item.get("share_token") or ""),
                    json.dumps(item.get("tags") or [], ensure_ascii=False),
                    json.dumps(meta, ensure_ascii=False, default=str),
                    str(item.get("created_at") or ""),
                    str(item.get("updated_at") or ""),
                ),
            )

    def sync_all_files(self, files: List[Dict[str, Any]]) -> int:
        count = 0
        for f in files:
            self.upsert_file(f)
            count += 1
        return count

    def search_files(
        self, query: str = "", parent_id: Optional[str] = None,
        trashed: bool = False, limit: int = 200,
    ) -> List[Dict[str, Any]]:
        t0 = time.perf_counter()
        sql = "SELECT * FROM vfs_items WHERE node_id = ? AND trashed = ?"
        params: List[Any] = [self.node_id, 1 if trashed else 0]
        if query:
            sql += " AND (name LIKE ? OR tags_json LIKE ?)"
            like = f"%{query}%"
            params.extend([like, like])
        elif parent_id is not None:
            if parent_id == "__ROOT__":
                sql += " AND parent_id IS NULL"
            else:
                sql += " AND parent_id = ?"
                params.append(parent_id)
        sql += " ORDER BY CASE WHEN type='folder' THEN 0 ELSE 1 END, name COLLATE NOCASE ASC LIMIT ?"
        params.append(max(1, min(1000, limit)))

        with self._lock:
            rows = self._conn.execute(sql, params).fetchall()
        out = []
        for r in rows:
            meta = {}
            try:
                meta = json.loads(r["meta_json"] or "{}")
            except Exception:
                pass
            out.append({
                "id": r["id"], "name": r["name"], "type": r["type"], "mime": r["mime"],
                "parent_id": r["parent_id"], "slug": r["slug"], "acl": r["acl"],
                "locked": bool(r["locked"]), "encrypted": bool(r["encrypted"]),
                "trashed": bool(r["trashed"]), "is_delta": bool(r["is_delta"]),
                "size_bytes": int(r["size_bytes"]), "share_token": r["share_token"],
                "tags": json.loads(r["tags_json"] or "[]"),
                "created_at": r["created_at"], "updated_at": r["updated_at"],
                **meta,
            })
        self._last_query_ms = round((time.perf_counter() - t0) * 1000, 3)
        return out

    def log_audit(self, ext_id: str, actor: str, level: str, action: str, detail: str, created_at: str) -> None:
        with self._lock, self._conn:
            self._conn.execute(
                """
                INSERT OR IGNORE INTO audit_events (ext_id, node_id, actor, level, action, detail, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?);
                """,
                (ext_id, self.node_id, actor, level, action, detail, created_at),
            )

    def push_telemetry(self, cpu: float, ram: float, disk: float, rx_kb: float, tx_kb: float, peers: int) -> None:
        now = time.time()
        with self._lock, self._conn:
            self._conn.execute(
                """
                INSERT INTO telemetry_samples (ts, cpu_pct, ram_pct, disk_pct, net_rx_kb, net_tx_kb, active_peers)
                VALUES (?, ?, ?, ?, ?, ?, ?);
                """,
                (now, cpu, ram, disk, rx_kb, tx_kb, peers),
            )
            # Drží jen posledních 720 vzorků (cca 1 hodina po 5s)
            self._conn.execute(
                "DELETE FROM telemetry_samples WHERE id NOT IN (SELECT id FROM telemetry_samples ORDER BY id DESC LIMIT 720);"
            )

    def get_telemetry(self, limit: int = 60) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT ts, cpu_pct, ram_pct, disk_pct, net_rx_kb, net_tx_kb, active_peers FROM telemetry_samples ORDER BY id DESC LIMIT ?",
                (max(1, min(360, limit)),),
            ).fetchall()
        return [dict(r) for r in reversed(rows)]

    def set_kv(self, key: str, value: Any, updated_at: str) -> None:
        with self._lock, self._conn:
            self._conn.execute(
                """
                INSERT INTO kv_store (key, value_json, updated_at) VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET value_json=excluded.value_json, updated_at=excluded.updated_at;
                """,
                (key, json.dumps(value, ensure_ascii=False, default=str), updated_at),
            )

    def get_kv(self, key: str, default: Any = None) -> Any:
        with self._lock:
            row = self._conn.execute("SELECT value_json FROM kv_store WHERE key = ?", (key,)).fetchone()
        if not row:
            return default
        try:
            return json.loads(row["value_json"])
        except Exception:
            return default

    def vacuum(self) -> None:
        with self._lock:
            self._conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
            self._conn.execute("VACUUM;")

    def stats(self) -> Dict[str, Any]:
        t0 = time.perf_counter()
        with self._lock:
            vfs_cnt = self._conn.execute("SELECT COUNT(*) FROM vfs_items WHERE node_id = ?", (self.node_id,)).fetchone()[0]
            aud_cnt = self._conn.execute("SELECT COUNT(*) FROM audit_events WHERE node_id = ?", (self.node_id,)).fetchone()[0]
            tel_cnt = self._conn.execute("SELECT COUNT(*) FROM telemetry_samples").fetchone()[0]
            jmode = self._conn.execute("PRAGMA journal_mode;").fetchone()[0]
        q_ms = round((time.perf_counter() - t0) * 1000, 3)
        db_bytes = os.path.getsize(self.db_path) if os.path.exists(self.db_path) else 0
        return {
            "engine": "SQLite WAL",
            "journal_mode": jmode,
            "db_path": self.db_path,
            "db_size_kb": round(db_bytes / 1024, 1),
            "vfs_rows": vfs_cnt,
            "audit_rows": aud_cnt,
            "telemetry_rows": tel_cnt,
            "query_ms": q_ms,
        }


def register_db_engine(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    NODE_ID = ctx["NODE_ID"]
    require_user = ctx["require_user"]

    db = VaultGridDB(_resolve_db_path(NODE_ID), NODE_ID)
    ctx["DB"] = db

    # Počáteční synchronizace existujících dat ze STATE do SQLite WAL
    try:
        db.sync_all_files(STATE.get("files", []))
        for log in STATE.get("audit_logs", []):
            db.log_audit(
                str(log.get("id") or uuid.uuid4().hex[:8]),
                str(log.get("actor") or "system"),
                str(log.get("level") or "INFO"),
                str(log.get("action") or "EVENT"),
                str(log.get("detail") or ""),
                str(log.get("at") or ""),
            )
    except Exception:
        pass

    @router.get("/api/db/stats")
    def api_db_stats(request: Request):
        require_user(request)
        return {"ok": True, **db.stats()}

    @router.get("/api/db/search")
    def api_db_search(request: Request, q: str = "", parent_id: str = "", trashed: int = 0):
        import main as _m
        u = require_user(request)
        can_access = getattr(_m, "can_access_item", lambda usr, it: True)
        # Nejprve zajistí čerstvost případných změn ze STATE
        db.sync_all_files(STATE.get("files", []))
        pid = None if not parent_id else parent_id
        rows = db.search_files(query=q.strip(), parent_id=pid, trashed=bool(trashed), limit=300)
        visible = [r for r in rows if can_access(u, r)]
        return {"ok": True, "count": len(visible), "items": visible}

    @router.post("/api/db/vacuum")
    def api_db_vacuum(request: Request):
        u = require_user(request)
        if u.get("role") not in ("superadmin", "admin"):
            raise HTTPException(status_code=403, detail="Vyžaduje roli admin/superadmin")
        db.vacuum()
        return {"ok": True, "stats": db.stats()}

    app.include_router(router)
