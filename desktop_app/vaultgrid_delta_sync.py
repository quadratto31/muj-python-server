#!/usr/bin/env python3
"""
VaultGrid Block-Level Delta Sync CLI (Zero Dependencies)
- Streamuje 4 MB SHA-256 bloky (konstantní spotřeba RAM ~4 MB i pro 50GB soubory)
- Resumable upload (3 pokusy na blok + přeskočení již uložených bloků)
- Režimy: push (soubor/složka), watch (živá delta synchronizace), list

Použití:
    python vaultgrid_delta_sync.py push C:\\cesta\\soubor.iso
    python vaultgrid_delta_sync.py watch C:\\MojeData
    python vaultgrid_delta_sync.py list
"""
import os
import sys
import json
import time
import hashlib
import argparse
import mimetypes
import urllib.error
import urllib.request
from typing import Dict, Any, List

CHUNK_SIZE = 4 * 1024 * 1024
CONFIG_PATH = os.path.join(
    os.environ.get("LOCALAPPDATA", os.path.expanduser("~")),
    "VaultGrid",
    "config.json",
)


def load_cfg() -> Dict[str, Any]:
    default = {"server_url": "https://vault-grid.onrender.com", "api_token": ""}
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                default.update(json.load(f))
        except Exception:
            pass
    return default


def fmt_bytes(n: int) -> str:
    val = float(n)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if val < 1024.0 or unit == "TB":
            return f"{val:.1f} {unit}" if unit in ("B", "KB") else f"{val:.2f} {unit}"
        val /= 1024.0
    return f"{val:.2f} TB"


def http_json(url: str, token: str, method: str = "GET", payload: Dict[str, Any] | None = None) -> Dict[str, Any]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Authorization": f"Bearer {token}"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def upload_chunk_with_retry(server: str, token: str, digest: str, chunk_bytes: bytes, retries: int = 3) -> None:
    url = f"{server}/api/delta/chunk/{digest}"
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(
                url,
                data=chunk_bytes,
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/octet-stream"},
                method="PUT",
            )
            with urllib.request.urlopen(req, timeout=90) as resp:
                if resp.status in (200, 201):
                    return
        except Exception as exc:
            if attempt == retries:
                raise RuntimeError(f"Selhal upload bloku {digest[:10]}: {exc}")
            time.sleep(1.5 * attempt)


def hash_file_chunks(path: str) -> List[str]:
    hashes: List[str] = []
    with open(path, "rb") as fp:
        while True:
            buf = fp.read(CHUNK_SIZE)
            if not buf:
                break
            hashes.append(hashlib.sha256(buf).hexdigest())
    if not hashes:
        hashes.append(hashlib.sha256(b"").hexdigest())
    return hashes


def push_file(server: str, token: str, file_path: str) -> None:
    server = server.rstrip("/")
    size_bytes = os.path.getsize(file_path)
    name = os.path.basename(file_path)
    mime = mimetypes.guess_type(name)[0] or "application/octet-stream"

    print(f"[HASH] Počítám 4 MB bloky pro '{name}' ({fmt_bytes(size_bytes)})...")
    hashes = hash_file_chunks(file_path)
    plan = http_json(f"{server}/api/delta/plan", token, method="POST", payload={"hashes": hashes})
    missing = set(plan.get("missing") or [])
    dedup_cnt = len(set(hashes)) - len(missing)
    dedup_pct = round((dedup_cnt / max(1, len(set(hashes)))) * 100, 1)
    print(f"[PLAN] Celkem bloků: {len(hashes)} | Již na serveru: {dedup_cnt} ({dedup_pct}%) | K odeslání: {len(missing)}")

    t0 = time.perf_counter()
    sent_bytes = 0
    sent_hashes = set()

    if missing:
        with open(file_path, "rb") as fp:
            for idx, digest in enumerate(hashes):
                buf = fp.read(CHUNK_SIZE)
                if digest in missing and digest not in sent_hashes:
                    upload_chunk_with_retry(server, token, digest, buf)
                    sent_hashes.add(digest)
                    sent_bytes += len(buf)
                    elapsed = max(0.05, time.perf_counter() - t0)
                    speed = (sent_bytes / (1024 * 1024)) / elapsed
                    print(f"  [UP] Blok {len(sent_hashes)}/{len(missing)} ({digest[:10]}) | {speed:.1f} MB/s")

    res = http_json(
        f"{server}/api/delta/commit",
        token,
        method="POST",
        payload={
            "name": name,
            "mime": mime,
            "size_bytes": size_bytes,
            "chunk_size": CHUNK_SIZE,
            "chunks": hashes,
        },
    )
    print(f"[OK] Hotovo! Odesláno reálně: {fmt_bytes(sent_bytes)} | Stream URL: {server}{res.get('stream_url', '')}\n")


def cmd_push(server: str, token: str, target: str) -> None:
    if os.path.isfile(target):
        push_file(server, token, target)
    elif os.path.isdir(target):
        for root, _, files in os.walk(target):
            for fn in files:
                if fn.startswith("."):
                    continue
                push_file(server, token, os.path.join(root, fn))
    else:
        print(f"Chyba: Cesta '{target}' neexistuje.")
        sys.exit(1)


def cmd_watch(server: str, token: str, folder: str, interval: int) -> None:
    if not os.path.isdir(folder):
        print(f"Chyba: Složka '{folder}' neexistuje.")
        sys.exit(1)
    print(f"[WATCH] Sleduji změny v '{folder}' (interval {interval}s, Ctrl+C pro ukončení)...")
    state: Dict[str, tuple[int, float]] = {}
    while True:
        try:
            for root, _, files in os.walk(folder):
                for fn in files:
                    if fn.startswith(".") or fn.endswith(".tmp"):
                        continue
                    fp = os.path.join(root, fn)
                    try:
                        st = os.stat(fp)
                    except OSError:
                        continue
                    sig = (st.st_size, st.st_mtime)
                    if state.get(fp) != sig:
                        push_file(server, token, fp)
                        state[fp] = sig
        except KeyboardInterrupt:
            print("\n[WATCH] Ukončeno.")
            break
        except Exception as exc:
            print(f"[CHYBA] {exc}")
        time.sleep(interval)


def cmd_list(server: str, token: str) -> None:
    d = http_json(f"{server.rstrip('/')}/api/delta/files", token)
    print(f"Unikátní bloky: {d['unique_chunks']} | Fyzicky: {fmt_bytes(d['physical_bytes'])} | Logicky: {fmt_bytes(d['logical_bytes'])} | Úspora: {d['dedup_pct']}%")
    print("-" * 72)
    for f in d.get("files", []):
        print(f"  {f['name']:<40} {fmt_bytes(f['size_bytes']):>12}   ({f['chunks_count']} bloků)")


def main() -> None:
    cfg = load_cfg()
    p = argparse.ArgumentParser(description="VaultGrid Block-Level Delta Sync CLI")
    p.add_argument("--server", default=cfg["server_url"])
    p.add_argument("--token", default=cfg["api_token"])
    sub = p.add_subparsers(dest="cmd", required=True)

    sp_push = sub.add_parser("push", help="Nahraje soubor nebo složku přes 4 MB delta bloky")
    sp_push.add_argument("path")

    sp_watch = sub.add_parser("watch", help="Živě sleduje složku a posílá jen změněné bloky")
    sp_watch.add_argument("folder")
    sp_watch.add_argument("--interval", type=int, default=5)

    sub.add_parser("list", help="Vypíše delta soubory a úsporu deduplikací")

    args = p.parse_args()
    if not args.token:
        print("Chyba: Chybí Bearer token. Spáruj PC přes VaultGrid-Agent.exe nebo použij --token <token>.")
        sys.exit(1)

    if args.cmd == "push":
        cmd_push(args.server, args.token, args.path)
    elif args.cmd == "watch":
        cmd_watch(args.server, args.token, args.folder, args.interval)
    elif args.cmd == "list":
        cmd_list(args.server, args.token)


if __name__ == "__main__":
    main()
