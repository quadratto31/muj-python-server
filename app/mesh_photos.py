import os
import json
import uuid
import html
import base64
import hashlib
import mimetypes
from datetime import datetime, timezone
from typing import Dict, Any, List
from fastapi import APIRouter, Request, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse

from app.pc_bridge import PC_AGENTS

MOBILE_PHOTOS_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link rel="manifest" href="/manifest.json">
  <title>__INSTANCE__ — VaultPhotos Mobilní Záloha</title>
  <style>
    :root { --bg:#070b12; --card:#111928; --elev:#172133; --border:rgba(255,255,255,0.1); --text:#f1f5f9; --muted:#94a3b8; --accent:#38bdf8; }
    * { box-sizing:border-box; }
    body { margin:0; font-family:Inter,system-ui,sans-serif; background:var(--bg); color:var(--text); padding:18px; }
    .wrap { max-width:980px; margin:0 auto; }
    .panel { background:var(--card); border:1px solid var(--border); border-radius:16px; padding:20px; margin-bottom:16px; }
    .btn { display:inline-flex; align-items:center; justify-content:center; gap:6px; padding:10px 15px; border-radius:10px; border:1px solid var(--border); background:var(--elev); color:var(--text); font-size:13px; font-weight:600; cursor:pointer; text-decoration:none; }
    .btn-primary { background:linear-gradient(135deg,var(--accent),#6366f1); color:#fff; border:none; }
    .grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(160px,1fr)); gap:10px; }
    .ph-card { background:var(--elev); border:1px solid var(--border); border-radius:12px; overflow:hidden; }
    .ph-card img { width:100%; height:140px; object-fit:cover; display:block; }
    .meter { height:8px; border-radius:99px; background:rgba(255,255,255,0.08); overflow:hidden; margin:10px 0; }
    .bar { height:100%; background:var(--accent); width:0%; transition:0.2s; }
  </style>
</head>
<body>
  <div class="wrap">
    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:16px;">
      <div>
        <h1 style="margin:0; font-size:22px;">📸 VaultPhotos — Mobilní záloha & Mesh</h1>
        <div style="font-size:12.5px; color:var(--muted);">Hromadný backup fotek s SHA-256 deduplikací (/Fotky/RRRR/MM/) + zrcadlení do domácího PC</div>
      </div>
      <div style="display:flex; gap:8px;">
        <a href="/my-pc" class="btn">Moje PC</a>
        <a href="/desktop" class="btn">OS Desktop</a>
        <a href="/" class="btn">OMV Panel</a>
      </div>
    </div>

    <div class="panel">
      <h3 style="margin:0 0 10px;">1. Zálohovat fotky a videa z telefonu / PC</h3>
      <div style="display:flex; gap:10px; flex-wrap:wrap; align-items:center; margin-bottom:12px;">
        <label style="display:inline-flex; align-items:center; gap:7px; font-size:13px; cursor:pointer;">
          <input type="checkbox" id="chk-pc-mirror" checked style="width:auto;">
          Zrcadlit nahrané fotky rovnou i na připojené domácí PC (do složky Sync)
        </label>
      </div>
      <label class="btn btn-primary" style="width:100%; padding:14px; font-size:15px;">
        Vybrat fotky / videa k záloze
        <input type="file" multiple accept="image/*,video/*" style="display:none;" onchange="uploadPhotos(this.files)">
      </label>
      <div id="up-box" style="display:none; margin-top:12px;">
        <div id="up-status" style="font-size:13px;">Připravuji...</div>
        <div class="meter"><div class="bar" id="up-bar"></div></div>
      </div>
    </div>

    <div class="panel">
      <h3 style="margin:0 0 12px;">Nedávno zálohované fotografie</h3>
      <div class="grid" id="ph-grid"></div>
    </div>
  </div>

  <script>
    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    async function sha256Hex(file) {
      const buf = await file.arrayBuffer();
      const hash = await crypto.subtle.digest('SHA-256', buf);
      return Array.from(new Uint8Array(hash)).map(b => b.toString(16).padStart(2, '0')).join('');
    }
    async function uploadPhotos(files) {
      if (!files || !files.length) return;
      const box = document.getElementById('up-box'), st = document.getElementById('up-status'), bar = document.getElementById('up-bar');
      box.style.display = 'block';
      const mirrorPc = document.getElementById('chk-pc-mirror').checked;
      let uploaded = 0, skipped = 0;

      for (let i = 0; i < files.length; i++) {
        const f = files[i];
        st.textContent = `Kontroluji duplicitu (${i+1}/${files.length}): ${f.name}`;
        const h = await sha256Hex(f);
        const chk = await (await fetch('/api/photos/check-hash', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ sha256: h }) })).json();
        if (chk.exists) {
          skipped++;
        } else {
          st.textContent = `Zálohuji (${i+1}/${files.length}): ${f.name}`;
          const fd = new FormData();
          fd.append('file', f);
          fd.append('sha256', h);
          fd.append('mirror_pc', mirrorPc ? '1' : '0');
          await fetch('/api/photos/upload', { method: 'POST', body: fd });
          uploaded++;
        }
        bar.style.width = Math.round(((i + 1) / files.length) * 100) + '%';
      }
      st.textContent = `Hotovo! Nahráno: ${uploaded}, přeskočeno duplicit: ${skipped}.`;
      loadGallery();
    }
    async function loadGallery() {
      const d = await (await fetch('/api/photos/list')).json();
      document.getElementById('ph-grid').innerHTML = (d.items || []).map(it => `
        <div class="ph-card">
          <a href="/api/files/raw/${encodeURIComponent(it.id)}" target="_blank"><img src="/api/files/raw/${encodeURIComponent(it.id)}"></a>
          <div style="padding:7px; font-size:11.5px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(it.name)}</div>
        </div>
      `).join('') || '<div style="color:var(--muted);">Zatím žádné zálohované fotky.</div>';
    }
    loadGallery();
  </script>
</body>
</html>
"""


def register_mesh_photos(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    NODE_ID = ctx["NODE_ID"]
    save_state = ctx["save_state"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    _ensure_folder_path = ctx["_ensure_folder_path"]
    _upload_blob_with_raid1 = ctx["_upload_blob_with_raid1"]
    _read_item_bytes = ctx["_read_item_bytes"]
    is_folder_raid1 = ctx["is_folder_raid1"]
    blob_dir = f"/tmp/vaultgrid_blobs_{NODE_ID}"
    os.makedirs(blob_dir, exist_ok=True)

    @router.get("/photos", response_class=HTMLResponse)
    def photos_page(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(MOBILE_PHOTOS_HTML.replace("__INSTANCE__", html.escape(STATE["config"].get("instance_name", "VaultGrid"))))

    @router.post("/api/photos/check-hash")
    async def photos_check_hash(request: Request):
        require_user(request)
        h = str((await request.json()).get("sha256") or "")
        exists = any(not f.get("trashed") and f.get("sha256") == h for f in STATE.get("files", []))
        return {"ok": True, "exists": exists}

    @router.post("/api/photos/upload")
    async def photos_upload(request: Request, file: UploadFile = File(...), sha256: str = Form(""), mirror_pc: str = Form("0")):
        u = require_user(request)
        raw = await file.read()
        digest = sha256 or hashlib.sha256(raw).hexdigest()
        ym = datetime.now(timezone.utc).strftime("%Y/%m")
        dest_pid = _ensure_folder_path(f"/Fotky/{ym}")

        fid = f"file_{uuid.uuid4().hex[:8]}"
        sname = os.path.basename(file.filename or "photo.jpg")
        lp = os.path.join(blob_dir, f"{fid}_{sname}")
        with open(lp, "wb") as fp:
            fp.write(raw)
        hf_info = _upload_blob_with_raid1(lp, fid, sname, raid1=is_folder_raid1(dest_pid))
        STATE["files"].append({
            "id": fid, "name": sname, "type": "file", "mime": file.content_type or mimetypes.guess_type(sname)[0] or "image/jpeg",
            "parent_id": dest_pid, "slug": sname.lower().rsplit(".", 1)[0], "locked": False, "encrypted": False,
            "trashed": False, "acl": "private", "allowed_users": [], "tags": ["fotky", "mobil"],
            "sha256": digest, "share_token": uuid.uuid4().hex[:10], "size_bytes": len(raw),
            "hf_repo": hf_info["hf_repo"], "hf_path": hf_info["hf_path"],
            "mirror_repo": hf_info["mirror_repo"], "mirror_path": hf_info["mirror_path"],
            "local_path": lp, "versions": [], "created_at": now_iso(), "updated_at": now_iso(),
        })
        add_audit(u["username"], "PHOTO_BACKUP", "INFO", f"Zálohována fotka /Fotky/{ym}/{sname}")
        save_state(STATE, sync_hf=True)
        return {"ok": True, "id": fid}

    @router.get("/api/photos/list")
    def photos_list(request: Request):
        require_user(request)
        imgs = [
            {"id": f["id"], "name": f["name"], "created_at": f.get("created_at", "")}
            for f in reversed(STATE.get("files", []))
            if f.get("type") == "file" and not f.get("trashed") and (f.get("mime", "").startswith("image/") or f["name"].lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".gif")))
        ]
        return {"ok": True, "items": imgs[:60]}

    # --- MESH PŘENOS: CLOUD VFS -> DOMÁCÍ PC ---
    @router.post("/api/mesh/cloud-to-pc")
    async def mesh_cloud_to_pc(request: Request):
        u = require_user(request)
        body = await request.json()
        fid = body.get("file_id", "")
        aid = body.get("agent_id", "")
        dir_path = body.get("dir_path", "")
        item = next((f for f in STATE["files"] if f["id"] == fid and f["type"] == "file"), None)
        agent = PC_AGENTS.get(aid)
        if not item or not agent:
            raise HTTPException(status_code=404, detail="Soubor nebo PC není dostupné")
        if u.get("role") not in ("admin", "superadmin") and agent["owner"].lower() != u["username"].lower():
            raise HTTPException(status_code=403)
        raw = _read_item_bytes(item)
        b64 = base64.b64encode(raw).decode("ascii")
        await agent["ws"].send_text(json.dumps({"req_id": uuid.uuid4().hex[:8], "cmd": "write", "dir_path": dir_path, "name": item["name"], "b64": b64}))
        add_audit(u["username"], "MESH_TRANSFER", "INFO", f"Cloud -> PC ({aid}): {item['name']}")
        return {"ok": True}

    app.include_router(router)
