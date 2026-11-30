import io
import os
import re
import json
import uuid
import html
import base64
import hashlib
import mimetypes
import urllib.request
import urllib.parse
from datetime import datetime, timezone
from typing import Dict, Any
from fastapi import APIRouter, Request, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse

from app.pc_bridge import PC_AGENTS

try:
    from pypdf import PdfReader
    PYPDF_AVAILABLE = True
except Exception:
    PdfReader = None
    PYPDF_AVAILABLE = False

MOBILE_PHOTOS_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link rel="manifest" href="/manifest.json">
  <title>__INSTANCE__ — VaultPhotos, AI Účtenky & Mesh</title>
  <style>
    :root { --bg:#070b12; --card:#111928; --elev:#172133; --border:rgba(255,255,255,0.1); --text:#f1f5f9; --muted:#94a3b8; --accent:#38bdf8; }
    * { box-sizing:border-box; }
    body { margin:0; font-family:Inter,system-ui,sans-serif; background:var(--bg); color:var(--text); padding:18px; }
    .wrap { max-width:1060px; margin:0 auto; }
    .panel { background:var(--card); border:1px solid var(--border); border-radius:16px; padding:20px; margin-bottom:16px; }
    .btn { display:inline-flex; align-items:center; justify-content:center; gap:6px; padding:9px 14px; border-radius:10px; border:1px solid var(--border); background:var(--elev); color:var(--text); font-size:13px; font-weight:600; cursor:pointer; text-decoration:none; }
    .btn-primary { background:linear-gradient(135deg,var(--accent),#6366f1); color:#fff; border:none; }
    .btn-danger { background:rgba(239,68,68,0.16); border-color:rgba(239,68,68,0.45); color:#fca5a5; }
    .btn-sm { padding:5px 10px; font-size:11.5px; }
    .inp, select { width:100%; padding:9px 11px; border-radius:9px; border:1px solid var(--border); background:var(--bg); color:var(--text); font-size:13px; }
    .tabs { display:flex; gap:8px; flex-wrap:wrap; margin-bottom:16px; }
    .tab { padding:8px 14px; border-radius:10px; border:1px solid var(--border); background:var(--elev); color:var(--muted); font-weight:600; cursor:pointer; }
    .tab.active { border-color:var(--accent); background:rgba(56,189,248,0.16); color:var(--text); }
    .pane { display:none; }
    .pane.active { display:block; }
    .grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(160px,1fr)); gap:10px; }
    .ph-card { background:var(--elev); border:1px solid var(--border); border-radius:12px; overflow:hidden; }
    .ph-card img { width:100%; height:140px; object-fit:cover; display:block; }
    .meter { height:8px; border-radius:99px; background:rgba(255,255,255,0.08); overflow:hidden; margin:10px 0; }
    .bar { height:100%; background:var(--accent); width:0%; transition:0.2s; }
    table { width:100%; border-collapse:collapse; font-size:13px; }
    th, td { padding:9px; border-bottom:1px solid var(--border); text-align:left; }
    th { color:var(--muted); font-size:11px; text-transform:uppercase; background:var(--elev); }
  </style>
</head>
<body>
  <div class="wrap">
    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:16px;">
      <div>
        <h1 style="margin:0; font-size:22px;">📸 VaultPhotos, AI Skener Účtenek & Mesh</h1>
        <div style="font-size:12.5px; color:var(--muted);">Záloha fotek z mobilu • AI evidence výdajů do /Ucetnictvi • Přenosy Cloud ↔ PC</div>
      </div>
      <div style="display:flex; gap:8px;">
        <a href="/my-pc" class="btn">Moje PC</a>
        <a href="/desktop" class="btn">OS Desktop</a>
        <a href="/" class="btn">OMV Panel</a>
      </div>
    </div>

    <div class="tabs">
      <button class="tab active" onclick="swTab('t-photos', this)">📸 Záloha fotek</button>
      <button class="tab" onclick="swTab('t-receipts', this); loadExpenses();">🧾 AI Skener účtenek</button>
      <button class="tab" onclick="swTab('t-mesh', this); loadMeshOptions();">🔄 Mesh přenos (Cloud ↔ PC)</button>
    </div>

    <!-- 1. FOTKY -->
    <div class="pane active" id="t-photos">
      <div class="panel">
        <h3 style="margin:0 0 10px;">Hromadná záloha fotek s SHA-256 deduplikací (/Fotky/RRRR/MM/)</h3>
        <label class="btn btn-primary" style="width:100%; padding:14px; font-size:15px;">
          Vybrat fotky / videa z mobilu nebo PC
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

    <!-- 2. AI SKENER ÚČTENEK -->
    <div class="pane" id="t-receipts">
      <div class="panel">
        <h3 style="margin:0 0 8px;">Vyfotit účtenku nebo nahrát PDF fakturu</h3>
        <p style="margin:0 0 12px; color:var(--muted); font-size:13px;">VaultAI automaticky vytáhne dodavatele, datum a částku, uloží doklad do <code>/Ucetnictvi/</code> a zapíše do výdajů.</p>
        <label class="btn btn-primary" style="width:100%; padding:13px;">
          Nahrát / Vyfotit účtenku nebo PDF fakturu
          <input type="file" accept="image/*,application/pdf" capture="environment" style="display:none;" onchange="scanReceipt(this.files[0])">
        </label>
        <div id="rec-status" style="margin-top:10px; font-size:13px; color:var(--accent);"></div>
      </div>
      <div class="panel">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
          <h3 style="margin:0;">Evidence výdajů</h3>
          <strong id="exp-total" style="color:var(--accent); font-size:16px;">0 Kč</strong>
        </div>
        <div id="exp-table"></div>
      </div>
    </div>

    <!-- 3. MESH PŘENOS CLOUD <-> PC -->
    <div class="pane" id="t-mesh">
      <div class="panel">
        <h3 style="margin:0 0 10px;">Odeslat soubor z Cloudu rovnou na připojené PC</h3>
        <div style="display:grid; gap:10px;">
          <div><label style="font-size:12px; color:var(--muted);">Soubor ve VaultGrid Cloudu</label><select id="m-file"></select></div>
          <div><label style="font-size:12px; color:var(--muted);">Cílové připojené PC</label><select id="m-pc"></select></div>
          <div><label style="font-size:12px; color:var(--muted);">Cílová složka na PC (např. C:\Users\Jmeno\Desktop)</label><input class="inp" id="m-dir" placeholder="C:\VaultGridSync"></div>
          <button class="btn btn-primary" onclick="sendCloudToPc()">Poslat z Cloudu do PC</button>
        </div>
      </div>
      <div class="panel">
        <h3 style="margin:0 0 10px;">Stáhnout soubor z PC rovnou do VaultGrid Cloudu</h3>
        <div style="display:grid; gap:10px;">
          <div><label style="font-size:12px; color:var(--muted);">Zdrojové PC</label><select id="m2-pc"></select></div>
          <div><label style="font-size:12px; color:var(--muted);">Přesná cesta k souboru na PC</label><input class="inp" id="m2-path" placeholder="D:\Filmy\video.mp4 nebo C:\dokument.pdf"></div>
          <div><label style="font-size:12px; color:var(--muted);">Cílová složka v Cloudu</label><input class="inp" id="m2-cloud" value="/PC_Backup"></div>
          <button class="btn btn-primary" onclick="pullPcToCloud()">Zálohovat z PC do Cloudu</button>
        </div>
      </div>
    </div>
  </div>

  <script>
    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    function swTab(id, btn) {
      document.querySelectorAll('.pane').forEach(p => p.classList.remove('active'));
      document.querySelectorAll('.tab').forEach(b => b.classList.remove('active'));
      document.getElementById(id).classList.add('active'); btn.classList.add('active');
    }
    async function sha256Hex(file) {
      const hash = await crypto.subtle.digest('SHA-256', await file.arrayBuffer());
      return Array.from(new Uint8Array(hash)).map(b => b.toString(16).padStart(2, '0')).join('');
    }
    async function uploadPhotos(files) {
      if (!files || !files.length) return;
      const box = document.getElementById('up-box'), st = document.getElementById('up-status'), bar = document.getElementById('up-bar');
      box.style.display = 'block';
      let uploaded = 0, skipped = 0;
      for (let i = 0; i < files.length; i++) {
        const f = files[i];
        st.textContent = `Kontroluji (${i+1}/${files.length}): ${f.name}`;
        const h = await sha256Hex(f);
        const chk = await (await fetch('/api/photos/check-hash', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ sha256: h }) })).json();
        if (chk.exists) skipped++;
        else {
          const fd = new FormData(); fd.append('file', f); fd.append('sha256', h);
          await fetch('/api/photos/upload', { method: 'POST', body: fd });
          uploaded++;
        }
        bar.style.width = Math.round(((i + 1) / files.length) * 100) + '%';
      }
      st.textContent = `Hotovo! Nahráno: ${uploaded}, duplicit přeskočeno: ${skipped}.`;
      loadGallery();
    }
    async function loadGallery() {
      const d = await (await fetch('/api/photos/list')).json();
      document.getElementById('ph-grid').innerHTML = (d.items || []).map(it => `<div class="ph-card"><a href="/api/files/raw/${encodeURIComponent(it.id)}" target="_blank"><img src="/api/files/raw/${encodeURIComponent(it.id)}"></a><div style="padding:7px; font-size:11.5px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(it.name)}</div></div>`).join('') || '<div style="color:var(--muted);">Zatím žádné fotky.</div>';
    }

    async function scanReceipt(file) {
      if (!file) return;
      const st = document.getElementById('rec-status');
      st.textContent = 'Analyzuji doklad pomocí VaultAI...';
      const fd = new FormData(); fd.append('file', file);
      const r = await fetch('/api/expenses/scan', { method: 'POST', body: fd });
      const d = await r.json();
      if (r.ok && d.ok) {
        st.textContent = `Uloženo: ${d.entry.vendor} • ${d.entry.amount} ${d.entry.currency} (${d.entry.date})`;
        loadExpenses();
      } else {
        st.textContent = 'Chyba zpracování dokladu.';
      }
    }
    async function loadExpenses() {
      const d = await (await fetch('/api/expenses/list')).json();
      const list = d.expenses || [];
      const sum = list.reduce((a, b) => a + Number(b.amount || 0), 0);
      document.getElementById('exp-total').textContent = sum.toFixed(2) + ' Kč';
      document.getElementById('exp-table').innerHTML = list.length ? `<table><thead><tr><th>Datum</th><th>Dodavatel</th><th>Částka</th><th>Doklad</th><th>Akce</th></tr></thead><tbody>${list.map(e => `<tr>
        <td class="mono">${esc(e.date)}</td><td><strong>${esc(e.vendor)}</strong></td><td class="mono">${Number(e.amount||0).toFixed(2)} ${esc(e.currency||'Kč')}</td>
        <td><a href="/api/files/raw/${encodeURIComponent(e.file_id)}" target="_blank" style="color:var(--accent);">Otevřít</a></td>
        <td><button class="btn btn-sm btn-danger" onclick="delExpense('${esc(e.id)}')">Smazat</button></td>
      </tr>`).join('')}</tbody></table>` : '<div style="color:var(--muted);">Zatím žádné naskenované doklady.</div>';
    }
    async function delExpense(id) { await fetch('/api/expenses/delete', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ id }) }); loadExpenses(); }

    async function loadMeshOptions() {
      const b = await (await fetch('/api/bootstrap')).json();
      const files = (b.files || []).filter(f => f.type === 'file' && !f.trashed);
      document.getElementById('m-file').innerHTML = files.map(f => `<option value="${esc(f.id)}">${esc(f.name)}</option>`).join('');
      const pc = await (await fetch('/api/pc/status')).json();
      const opts = (pc.agents || []).map(a => `<option value="${esc(a.agent_id)}">${esc(a.pc_name)} (${esc(a.agent_id)})</option>`).join('') || '<option value="">Žádné PC online</option>';
      document.getElementById('m-pc').innerHTML = opts;
      document.getElementById('m2-pc').innerHTML = opts;
    }
    async function sendCloudToPc() {
      const r = await fetch('/api/mesh/cloud-to-pc', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ file_id: document.getElementById('m-file').value, agent_id: document.getElementById('m-pc').value, dir_path: document.getElementById('m-dir').value }) });
      if (r.ok) alert('Soubor úspěšně odeslán z Cloudu do PC!');
      else alert('Chyba přenosu (zkontroluj cestu na PC a online stav agenta).');
    }
    async function pullPcToCloud() {
      const r = await fetch('/api/mesh/pc-to-cloud', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: document.getElementById('m2-pc').value, pc_path: document.getElementById('m2-path').value, cloud_folder: document.getElementById('m2-cloud').value }) });
      const d = await r.json();
      if (r.ok && d.ok) alert('Soubor zálohován z PC do Cloudu: ' + d.filename);
      else alert('Chyba: ' + (d.detail || 'Nepodařilo se stáhnout z PC'));
    }

    loadGallery();
  </script>
</body>
</html>
"""


def _extract_receipt_fields(raw: bytes, filename: str, mime: str) -> Dict[str, Any]:
    text = ""
    if filename.lower().endswith(".pdf") and PYPDF_AVAILABLE:
        try:
            reader = PdfReader(io.BytesIO(raw))
            text = "\n".join((p.extract_text() or "") for p in reader.pages[:5])
        except Exception:
            pass

    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    if gemini_key:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={urllib.parse.quote(gemini_key)}"
            parts = [{"text": f"Extrahuj z tohoto dokladu POUZE platný JSON s klíči vendor (string), amount (float bez měny), currency (string např. Kč/EUR), date (YYYY-MM-DD). Text: {text[:3000]}"}]
            if mime.startswith("image/"):
                parts.append({"inline_data": {"mime_type": mime, "data": base64.b64encode(raw).decode("ascii")}})
            req = urllib.request.Request(url, data=json.dumps({"contents": [{"parts": parts}]}).encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(req, timeout=15) as r:
                ans = json.loads(r.read().decode("utf-8"))["candidates"][0]["content"]["parts"][0]["text"]
                m = re.search(r"\{.*\}", ans, re.S)
                if m:
                    parsed = json.loads(m.group(0))
                    return {
                        "vendor": str(parsed.get("vendor") or filename),
                        "amount": float(parsed.get("amount") or 0),
                        "currency": str(parsed.get("currency") or "Kč"),
                        "date": str(parsed.get("date") or datetime.now(timezone.utc).strftime("%Y-%m-%d")),
                    }
        except Exception:
            pass

    # Lokální regex fallback
    amount = 0.0
    m_amt = re.findall(r"(\d[\d\s]{0,8}[.,]\d{2})\s*(?:Kč|CZK|EUR|€)?", text)
    if m_amt:
        try:
            vals = [float(x.replace(" ", "").replace(",", ".")) for x in m_amt]
            amount = max(vals)
        except Exception:
            pass
    return {
        "vendor": os.path.splitext(filename)[0][:40],
        "amount": amount,
        "currency": "Kč",
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    }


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
        return {"ok": True, "exists": any(not f.get("trashed") and f.get("sha256") == h for f in STATE.get("files", []))}

    @router.post("/api/photos/upload")
    async def photos_upload(request: Request, file: UploadFile = File(...), sha256: str = Form("")):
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
        imgs = [{"id": f["id"], "name": f["name"]} for f in reversed(STATE.get("files", [])) if f.get("type") == "file" and not f.get("trashed") and (f.get("mime", "").startswith("image/") or f["name"].lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".gif")))]
        return {"ok": True, "items": imgs[:60]}

    # --- AI SKENER ÚČTENEK ---
    @router.post("/api/expenses/scan")
    async def expenses_scan(request: Request, file: UploadFile = File(...)):
        u = require_user(request)
        raw = await file.read()
        sname = os.path.basename(file.filename or "uctenka.jpg")
        mime = file.content_type or mimetypes.guess_type(sname)[0] or "image/jpeg"
        parsed = _extract_receipt_fields(raw, sname, mime)

        dest_pid = _ensure_folder_path("/Ucetnictvi")
        fid = f"file_{uuid.uuid4().hex[:8]}"
        lp = os.path.join(blob_dir, f"{fid}_{sname}")
        with open(lp, "wb") as fp:
            fp.write(raw)
        hf_info = _upload_blob_with_raid1(lp, fid, sname, raid1=is_folder_raid1(dest_pid))
        STATE["files"].append({
            "id": fid, "name": sname, "type": "file", "mime": mime, "parent_id": dest_pid,
            "slug": sname.lower().rsplit(".", 1)[0], "locked": False, "encrypted": False, "trashed": False,
            "acl": "private", "allowed_users": [], "tags": ["ucetnictvi", "uctenka"],
            "share_token": uuid.uuid4().hex[:10], "size_bytes": len(raw),
            "hf_repo": hf_info["hf_repo"], "hf_path": hf_info["hf_path"],
            "local_path": lp, "versions": [], "created_at": now_iso(), "updated_at": now_iso(),
        })
        entry = {"id": f"exp_{uuid.uuid4().hex[:6]}", "file_id": fid, "filename": sname, **parsed}
        STATE.setdefault("expenses", []).insert(0, entry)
        add_audit(u["username"], "RECEIPT_SCAN", "INFO", f"Doklad: {parsed['vendor']} ({parsed['amount']} {parsed['currency']})")
        save_state(STATE, sync_hf=True)
        return {"ok": True, "entry": entry}

    @router.get("/api/expenses/list")
    def expenses_list(request: Request):
        require_user(request)
        return {"ok": True, "expenses": STATE.get("expenses", [])}

    @router.post("/api/expenses/delete")
    async def expenses_delete(request: Request):
        require_user(request)
        eid = (await request.json()).get("id")
        STATE["expenses"] = [e for e in STATE.get("expenses", []) if e["id"] != eid]
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    # --- MESH PŘENOSY: CLOUD <-> PC ---
    @router.post("/api/mesh/cloud-to-pc")
    async def mesh_cloud_to_pc(request: Request):
        u = require_user(request)
        body = await request.json()
        item = next((f for f in STATE["files"] if f["id"] == body.get("file_id") and f["type"] == "file"), None)
        agent = PC_AGENTS.get(body.get("agent_id", ""))
        if not item or not agent:
            raise HTTPException(status_code=404, detail="Soubor nebo PC není dostupné")
        if u.get("role") not in ("admin", "superadmin") and agent["owner"].lower() != u["username"].lower():
            raise HTTPException(status_code=403)
        b64 = base64.b64encode(_read_item_bytes(item)).decode("ascii")
        await agent["ws"].send_text(json.dumps({"req_id": uuid.uuid4().hex[:8], "cmd": "write", "dir_path": body.get("dir_path", ""), "name": item["name"], "b64": b64}))
        add_audit(u["username"], "MESH_C2P", "INFO", f"Cloud -> PC: {item['name']}")
        return {"ok": True}

    @router.post("/api/mesh/pc-to-cloud")
    async def mesh_pc_to_cloud(request: Request):
        import asyncio
        u = require_user(request)
        body = await request.json()
        aid = body.get("agent_id", "")
        pc_path = body.get("pc_path", "")
        cloud_folder = body.get("cloud_folder", "/PC_Backup")
        agent = PC_AGENTS.get(aid)
        if not agent:
            raise HTTPException(status_code=404, detail="PC je offline")
        if u.get("role") not in ("admin", "superadmin") and agent["owner"].lower() != u["username"].lower():
            raise HTTPException(status_code=403)

        chunks = []
        offset = 0
        total = None
        while total is None or offset < total:
            req_id = uuid.uuid4().hex[:10]
            fut = asyncio.get_running_loop().create_future()
            agent["pending"][req_id] = fut
            try:
                await agent["ws"].send_text(json.dumps({"req_id": req_id, "cmd": "read_chunk", "path": pc_path, "offset": offset, "length": 1048576}))
                res = await asyncio.wait_for(fut, timeout=30.0)
            finally:
                agent["pending"].pop(req_id, None)
            if not res.get("ok"):
                raise HTTPException(status_code=404, detail=res.get("error", "Nelze číst z PC"))
            total = int(res.get("total_size", 0))
            b = base64.b64decode(res.get("b64", ""))
            if not b:
                break
            chunks.append(b)
            offset += len(b)

        raw = b"".join(chunks)
        sname = os.path.basename(pc_path.replace("\\", "/")) or "pc_file.bin"
        dest_pid = _ensure_folder_path(cloud_folder)
        fid = f"file_{uuid.uuid4().hex[:8]}"
        lp = os.path.join(blob_dir, f"{fid}_{sname}")
        with open(lp, "wb") as fp:
            fp.write(raw)
        hf_info = _upload_blob_with_raid1(lp, fid, sname, raid1=is_folder_raid1(dest_pid))
        STATE["files"].append({
            "id": fid, "name": sname, "type": "file", "mime": mimetypes.guess_type(sname)[0] or "application/octet-stream",
            "parent_id": dest_pid, "slug": sname.lower().rsplit(".", 1)[0], "locked": False, "encrypted": False,
            "trashed": False, "acl": "private", "allowed_users": [], "tags": ["mesh", "pc_backup"],
            "share_token": uuid.uuid4().hex[:10], "size_bytes": len(raw),
            "hf_repo": hf_info["hf_repo"], "hf_path": hf_info["hf_path"],
            "local_path": lp, "versions": [], "created_at": now_iso(), "updated_at": now_iso(),
        })
        add_audit(u["username"], "MESH_P2C", "INFO", f"PC -> Cloud: {sname}")
        save_state(STATE, sync_hf=True)
        return {"ok": True, "filename": sname, "id": fid}

    app.include_router(router)
