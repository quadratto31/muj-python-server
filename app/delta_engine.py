import os
import re
import uuid
import hashlib
import mimetypes
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Request, Response, HTTPException, Header
from fastapi.responses import HTMLResponse, StreamingResponse, RedirectResponse

CHUNK_SIZE = 4 * 1024 * 1024  # 4 MB pevné bloky

def _resolve_chunk_dir(node_id: str) -> str:
    env_dir = os.getenv("DATA_DIR", "").strip()
    if env_dir:
        base = os.path.join(env_dir, "chunks", node_id)
    elif os.path.isdir("/data") and os.access("/data", os.W_OK):
        base = os.path.join("/data", "chunks", node_id)
    else:
        base = os.path.join("/tmp", f"vaultgrid_delta_{node_id}")
    os.makedirs(base, exist_ok=True)
    return base


def _chunk_path(chunk_dir: str, digest: str) -> str:
    if not re.match(r"^[0-9a-f]{64}$", digest):
        raise ValueError("Neplatný SHA-256 hash bloku.")
    sub = os.path.join(chunk_dir, digest[:2])
    os.makedirs(sub, exist_ok=True)
    return os.path.join(sub, f"{digest}.blk")


DELTA_UI_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>VaultGrid Delta Engine — Chunked & Deduplicated Storage</title>
  <style>
    :root { --bg:#05070b; --card:#0d111a; --border:rgba(255,255,255,0.1); --text:#f1f5f9; --muted:#94a3b8; --accent:#38bdf8; --ok:#10b981; }
    * { box-sizing:border-box; }
    body { margin:0; font-family:Inter,system-ui,sans-serif; background:var(--bg); color:var(--text); padding:24px 18px 80px; }
    .mono { font-family:ui-monospace,SFMono-Regular,Consolas,monospace; }
    .wrap { max-width:1060px; margin:0 auto; }
    .top { display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:20px; }
    .card { background:var(--card); border:1px solid var(--border); border-radius:14px; padding:20px; margin-bottom:16px; }
    .btn { display:inline-flex; align-items:center; gap:6px; padding:8px 14px; border-radius:8px; border:1px solid var(--border); background:rgba(255,255,255,0.06); color:#fff; font-size:13px; font-weight:600; cursor:pointer; text-decoration:none; }
    .btn-primary { background:var(--accent); color:#040711; border:none; }
    .btn-sm { padding:5px 10px; font-size:12px; }
    .drop { border:2px dashed rgba(56,189,248,0.4); border-radius:14px; padding:34px 20px; text-align:center; background:rgba(56,189,248,0.04); cursor:pointer; transition:0.15s; }
    .drop.over { border-color:var(--ok); background:rgba(16,185,129,0.08); }
    .meter { width:100%; height:8px; border-radius:99px; background:rgba(255,255,255,0.08); overflow:hidden; margin:12px 0; }
    .meter-bar { height:100%; width:0%; background:linear-gradient(90deg, #38bdf8, #10b981); transition:width 0.15s; }
    .stats { display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:12px; margin-top:12px; }
    .stat { padding:12px; border-radius:10px; background:rgba(255,255,255,0.03); border:1px solid var(--border); }
    .stat strong { font-size:20px; display:block; margin-top:3px; }
    table { width:100%; border-collapse:collapse; font-size:13px; }
    th, td { padding:10px 8px; border-bottom:1px solid var(--border); text-align:left; }
    th { color:var(--muted); font-size:11px; text-transform:uppercase; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="top">
      <div>
        <h1 style="margin:0; font-size:22px;">⚡ VaultGrid Block-Level Delta Engine</h1>
        <div style="color:var(--muted); font-size:12.5px;">4 MB SHA-256 deduplikované bloky • Resumable upload • Zero-RAM HTTP 206 streaming</div>
      </div>
      <div style="display:flex; gap:8px;">
        <a class="btn" href="/">← Dashboard</a>
      </div>
    </div>

    <div class="card">
      <label class="drop" id="drop-zone">
        <strong style="font-size:16px;">Přetáhni sem jakýkoliv velký soubor (GB+) nebo klikni</strong><br>
        <span style="color:var(--muted); font-size:13px;">Bloky se hashují lokálně (WebCrypto SHA-256). Už existující bloky se vůbec neposílají.</span>
        <input type="file" id="file-inp" style="display:none;" onchange="handleFile(this.files[0])">
      </label>

      <div id="prog-box" style="display:none; margin-top:16px;">
        <div style="display:flex; justify-content:space-between; font-size:13px;">
          <strong id="p-name">soubor.bin</strong>
          <span class="mono" id="p-status">Počítám hashe bloků...</span>
        </div>
        <div class="meter"><div class="meter-bar" id="p-bar"></div></div>
        <div class="stats mono">
          <div class="stat"><span style="font-size:11px;color:var(--muted);">Bloků celkem</span><strong id="st-total">0</strong></div>
          <div class="stat"><span style="font-size:11px;color:var(--muted);">Deduplikováno (přeskočeno)</span><strong id="st-dedup" style="color:var(--ok);">0</strong></div>
          <div class="stat"><span style="font-size:11px;color:var(--muted);">Nahráno reálně</span><strong id="st-sent" style="color:var(--accent);">0 MB</strong></div>
          <div class="stat"><span style="font-size:11px;color:var(--muted);">Rychlost</span><strong id="st-speed">-</strong></div>
        </div>
      </div>
    </div>

    <div class="card">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
        <h2 style="margin:0; font-size:16px;">Delta soubory ve VFS</h2>
        <button class="btn btn-sm" onclick="loadList()">Obnovit</button>
      </div>
      <div id="delta-stats" style="font-size:12.5px; color:var(--muted); margin-bottom:12px;"></div>
      <div style="overflow-x:auto;">
        <table>
          <thead><tr><th>Soubor</th><th>Velikost</th><th>Bloky</th><th>Akce</th></tr></thead>
          <tbody id="delta-tbody"></tbody>
        </table>
      </div>
    </div>
  </div>

  <script>
    const CHUNK_SIZE = 4 * 1024 * 1024;
    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    function fmtBytes(n) { let v=Number(n||0), u=['B','KB','MB','GB','TB'], i=0; while(v>=1024&&i<u.length-1){v/=1024;i++;} return (i<2?v.toFixed(1):v.toFixed(2))+' '+u[i]; }

    async function sha256Hex(buf) {
      const h = await crypto.subtle.digest('SHA-256', buf);
      return Array.from(new Uint8Array(h)).map(b => b.toString(16).padStart(2, '0')).join('');
    }

    const dz = document.getElementById('drop-zone');
    dz.addEventListener('dragover', e => { e.preventDefault(); dz.classList.add('over'); });
    dz.addEventListener('dragleave', () => dz.classList.remove('over'));
    dz.addEventListener('drop', e => { e.preventDefault(); dz.classList.remove('over'); if (e.dataTransfer.files[0]) handleFile(e.dataTransfer.files[0]); });

    async function handleFile(file) {
      if (!file) return;
      document.getElementById('prog-box').style.display = 'block';
      document.getElementById('p-name').textContent = file.name + ' (' + fmtBytes(file.size) + ')';
      document.getElementById('p-bar').style.width = '0%';
      document.getElementById('p-status').textContent = 'Počítám SHA-256 bloků...';

      const totalChunks = Math.max(1, Math.ceil(file.size / CHUNK_SIZE));
      document.getElementById('st-total').textContent = totalChunks;
      const hashes = [];
      for (let i = 0; i < totalChunks; i++) {
        const slice = file.slice(i * CHUNK_SIZE, Math.min(file.size, (i + 1) * CHUNK_SIZE));
        hashes.push(await sha256Hex(await slice.arrayBuffer()));
      }

      const planRes = await fetch('/api/delta/plan', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ hashes })
      });
      if (!planRes.ok) { alert('Chyba plánování delta uploadu'); return; }
      const plan = await planRes.json();
      const missingSet = new Set(plan.missing || []);
      const dedupCount = totalChunks - missingSet.size;
      document.getElementById('st-dedup').textContent = dedupCount + ' (' + Math.round((dedupCount/totalChunks)*100) + '%)';

      const t0 = performance.now();
      let sentBytes = 0;
      const uploadedNow = new Set();

      for (let i = 0; i < totalChunks; i++) {
        const h = hashes[i];
        if (missingSet.has(h) && !uploadedNow.has(h)) {
          const blob = file.slice(i * CHUNK_SIZE, Math.min(file.size, (i + 1) * CHUNK_SIZE));
          document.getElementById('p-status').textContent = `Odesílám blok ${i + 1}/${totalChunks}...`;
          const upRes = await fetch('/api/delta/chunk/' + h, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/octet-stream' },
            body: blob
          });
          if (!upRes.ok) {
            document.getElementById('p-status').textContent = 'Chyba u bloku ' + (i + 1) + ' — zkus znovu (hotové bloky se přeskočí!).';
            return;
          }
          uploadedNow.add(h);
          sentBytes += blob.size;
          const elapsed = Math.max(0.05, (performance.now() - t0) / 1000);
          document.getElementById('st-sent').textContent = fmtBytes(sentBytes);
          document.getElementById('st-speed').textContent = (sentBytes / (1024 * 1024) / elapsed).toFixed(1) + ' MB/s';
        }
        document.getElementById('p-bar').style.width = Math.round(((i + 1) / totalChunks) * 100) + '%';
      }

      document.getElementById('p-status').textContent = 'Dokončuji commit...';
      const comRes = await fetch('/api/delta/commit', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          name: file.name,
          mime: file.type || 'application/octet-stream',
          size_bytes: file.size,
          chunk_size: CHUNK_SIZE,
          chunks: hashes
        })
      });
      if (!comRes.ok) { alert('Commit selhal'); return; }
      document.getElementById('p-status').textContent = '✅ HOTOVO (Delta commit OK)';
      loadList();
    }

    async function loadList() {
      const r = await fetch('/api/delta/files');
      if (!r.ok) { location.href = '/'; return; }
      const d = await r.json();
      document.getElementById('delta-stats').textContent =
        `Unikátních bloků na disku: ${d.unique_chunks} • Fyzická velikost: ${fmtBytes(d.physical_bytes)} • Logická velikost souborů: ${fmtBytes(d.logical_bytes)} • Úspora deduplikací: ${d.dedup_pct}%`;
      document.getElementById('delta-tbody').innerHTML = (d.files || []).map(f => `
        <tr>
          <td><strong>${esc(f.name)}</strong></td>
          <td class="mono">${fmtBytes(f.size_bytes)}</td>
          <td class="mono">${f.chunks_count} bloků</td>
          <td><a class="btn btn-sm btn-primary" href="/api/delta/stream/${esc(f.id)}">Stream / Stáhnout</a></td>
        </tr>
      `).join('') || '<tr><td colspan="4" style="color:var(--muted);">Zatím žádné delta soubory.</td></tr>';
    }

    loadList();
  </script>
</body>
</html>
"""


def register_delta_engine(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    STATE_LOCK = ctx["STATE_LOCK"]
    NODE_ID = ctx["NODE_ID"]
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    resolve_api_token = ctx["resolve_api_token"]
    save_state = ctx["save_state"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]

    CHUNK_DIR = _resolve_chunk_dir(NODE_ID)

    def _auth_cookie_or_bearer(request: Request, authorization: Optional[str]) -> Dict[str, Any]:
        u = current_user(request)
        if u:
            return u
        owner = resolve_api_token(authorization)
        if owner:
            return {"username": owner, "role": "member"}
        raise HTTPException(status_code=401, detail="Nepřihlášený požadavek.")

    @router.get("/delta", response_class=HTMLResponse)
    def delta_ui_page(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(DELTA_UI_HTML)

    @router.post("/api/delta/plan")
    async def delta_plan(request: Request, authorization: Optional[str] = Header(default=None)):
        _auth_cookie_or_bearer(request, authorization)
        body = await request.json()
        hashes = body.get("hashes") or []
        if not isinstance(hashes, list) or len(hashes) > 25000:
            raise HTTPException(status_code=400, detail="Neplatný seznam hashů.")
        missing = []
        seen = set()
        for h in hashes:
            h_clean = str(h).strip().lower()
            if not re.match(r"^[0-9a-f]{64}$", h_clean):
                raise HTTPException(status_code=400, detail=f"Neplatný SHA-256 hash: {h_clean[:16]}")
            if h_clean in seen:
                continue
            seen.add(h_clean)
            if not os.path.exists(_chunk_path(CHUNK_DIR, h_clean)):
                missing.append(h_clean)
        return {"ok": True, "chunk_size": CHUNK_SIZE, "missing": missing, "existing_count": len(seen) - len(missing)}

    @router.put("/api/delta/chunk/{digest}")
    async def delta_put_chunk(digest: str, request: Request, authorization: Optional[str] = Header(default=None)):
        _auth_cookie_or_bearer(request, authorization)
        clean = digest.strip().lower()
        if not re.match(r"^[0-9a-f]{64}$", clean):
            raise HTTPException(status_code=400, detail="Neplatný SHA-256 digest.")

        dest = _chunk_path(CHUNK_DIR, clean)
        if os.path.exists(dest):
            return {"ok": True, "dedup": True, "digest": clean}

        tmp_path = f"{dest}.{uuid.uuid4().hex}.tmp"
        hasher = hashlib.sha256()
        written = 0
        max_len = CHUNK_SIZE + 1024

        try:
            with open(tmp_path, "wb") as fp:
                async for piece in request.stream():
                    written += len(piece)
                    if written > max_len:
                        raise HTTPException(status_code=413, detail="Blok překračuje max 4 MB.")
                    hasher.update(piece)
                    fp.write(piece)
            actual = hasher.hexdigest()
            if actual != clean:
                raise HTTPException(status_code=400, detail=f"Nesedí SHA-256 bloku (očekáváno {clean[:10]}, přijato {actual[:10]}).")
            os.replace(tmp_path, dest)
        except Exception:
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except Exception:
                    pass
            raise

        return {"ok": True, "digest": clean, "size_bytes": written}

    @router.post("/api/delta/commit")
    async def delta_commit(request: Request, authorization: Optional[str] = Header(default=None)):
        u = _auth_cookie_or_bearer(request, authorization)
        body = await request.json()
        name = os.path.basename(str(body.get("name") or "file.bin"))
        chunks = [str(h).strip().lower() for h in (body.get("chunks") or [])]
        if not chunks:
            raise HTTPException(status_code=400, detail="Chybí seznam bloků.")
        for h in chunks:
            if not os.path.exists(_chunk_path(CHUNK_DIR, h)):
                raise HTTPException(status_code=409, detail=f"Chybí blok {h[:10]} — opakuj upload.")

        total_size = int(body.get("size_bytes") or 0)
        csize = int(body.get("chunk_size") or CHUNK_SIZE)
        mime = str(body.get("mime") or mimetypes.guess_type(name)[0] or "application/octet-stream")
        fid = f"dlt_{uuid.uuid4().hex[:8]}"
        slug = re.sub(r"[^a-z0-9-]+", "-", name.lower().rsplit(".", 1)[0]).strip("-") or fid

        item = {
            "id": fid, "name": name, "type": "file", "mime": mime,
            "parent_id": body.get("parent_id"), "slug": slug,
            "locked": False, "encrypted": False, "trashed": False,
            "acl": "private", "allowed_users": [], "tags": ["delta"],
            "share_token": uuid.uuid4().hex[:10],
            "size_bytes": total_size,
            "is_delta": True, "delta_chunk_size": csize, "delta_chunks": chunks,
            "hf_repo": "", "hf_path": "", "versions": [],
            "created_at": now_iso(), "updated_at": now_iso(),
        }
        with STATE_LOCK:
            STATE.setdefault("files", []).append(item)
        add_audit(u["username"], "DELTA_COMMIT", "INFO", f"Uložen delta soubor '{name}' ({len(chunks)} bloků, {total_size} B)")
        save_state(STATE, sync_hf=True)
        return {"ok": True, "id": fid, "stream_url": f"/api/delta/stream/{fid}"}

    @router.get("/api/delta/files")
    def delta_list_files(request: Request, authorization: Optional[str] = Header(default=None)):
        _auth_cookie_or_bearer(request, authorization)
        dfiles = [f for f in STATE.get("files", []) if f.get("is_delta") and not f.get("trashed")]
        logical = sum(int(f.get("size_bytes", 0)) for f in dfiles)
        uniq_hashes = set()
        for f in dfiles:
            uniq_hashes.update(f.get("delta_chunks", []))
        physical = 0
        for h in uniq_hashes:
            p = _chunk_path(CHUNK_DIR, h)
            if os.path.exists(p):
                physical += os.path.getsize(p)
        dedup_pct = round(((logical - physical) / logical) * 100, 1) if logical > 0 and logical > physical else 0.0
        return {
            "ok": True,
            "unique_chunks": len(uniq_hashes),
            "physical_bytes": physical,
            "logical_bytes": logical,
            "dedup_pct": dedup_pct,
            "files": [
                {"id": f["id"], "name": f["name"], "size_bytes": f.get("size_bytes", 0), "chunks_count": len(f.get("delta_chunks", []))}
                for f in dfiles
            ],
        }

    @router.get("/api/delta/stream/{file_id}")
    def delta_stream(file_id: str, request: Request, authorization: Optional[str] = Header(default=None)):
        item = next((f for f in STATE.get("files", []) if f["id"] == file_id and f.get("is_delta")), None)
        if not item:
            raise HTTPException(status_code=404, detail="Delta soubor nenalezen.")
        total = int(item.get("size_bytes") or 0)
        csize = int(item.get("delta_chunk_size") or CHUNK_SIZE)
        chunks = item.get("delta_chunks") or []
        mime = item.get("mime") or "application/octet-stream"

        range_hdr = request.headers.get("Range")
        start, end = 0, max(0, total - 1)
        status_code = 200
        if range_hdr and range_hdr.startswith("bytes=") and total > 0:
            try:
                spec = range_hdr.replace("bytes=", "", 1).split(",")[0].strip()
                s_str, e_str = spec.split("-", 1)
                start = int(s_str) if s_str else 0
                end = int(e_str) if e_str else total - 1
                start = max(0, min(start, total - 1))
                end = max(start, min(end, total - 1))
                status_code = 206
            except Exception:
                pass

        content_len = (end - start + 1) if total > 0 else 0

        def byte_gen():
            remaining = content_len
            pos = start
            while remaining > 0:
                idx = pos // csize
                if idx >= len(chunks):
                    break
                offset_in_chunk = pos % csize
                to_read = min(remaining, csize - offset_in_chunk, 512 * 1024)
                cp = _chunk_path(CHUNK_DIR, chunks[idx])
                if not os.path.exists(cp):
                    break
                with open(cp, "rb") as fp:
                    fp.seek(offset_in_chunk)
                    data = fp.read(to_read)
                if not data:
                    break
                yield data
                pos += len(data)
                remaining -= len(data)

        headers = {
            "Accept-Ranges": "bytes",
            "Content-Length": str(content_len),
            "Content-Disposition": f'inline; filename="{item["name"]}"',
        }
        if status_code == 206:
            headers["Content-Range"] = f"bytes {start}-{end}/{total}"
        return StreamingResponse(byte_gen(), status_code=status_code, media_type=mime, headers=headers)

    app.include_router(router)
