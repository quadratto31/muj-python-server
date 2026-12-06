import os
import uuid
import html
import mimetypes
from typing import Dict, Any
from fastapi import APIRouter, Request, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse

POCKET_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0">
  <link rel="manifest" href="/manifest.json">
  <title>__INSTANCE__ — VaultGrid Pocket</title>
  <style>
    :root { --bg:#050912; --card:#101829; --elev:#172238; --border:rgba(255,255,255,0.1); --text:#f8fafc; --muted:#94a3b8; --accent:__ACCENT__; }
    * { box-sizing:border-box; }
    body { margin:0; font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display",Inter,sans-serif; background:radial-gradient(circle at 50% -10%, rgba(56,189,248,0.22), transparent 50%), var(--bg); color:var(--text); padding-bottom:84px; }
    .wrap { max-width:760px; margin:0 auto; padding:18px 16px; }
    .header { display:flex; justify-content:space-between; align-items:center; margin-bottom:18px; }
    .card { background:var(--card); border:1px solid var(--border); border-radius:18px; padding:18px; margin-bottom:14px; }
    .tile-grid { display:grid; grid-template-columns:repeat(2, 1fr); gap:11px; margin-bottom:16px; }
    @media (min-width:600px) { .tile-grid { grid-template-columns:repeat(3, 1fr); } }
    .tile { background:var(--elev); border:1px solid var(--border); border-radius:16px; padding:16px 14px; text-decoration:none; color:var(--text); display:flex; flex-direction:column; gap:6px; cursor:pointer; transition:0.15s; }
    .tile:hover { border-color:var(--accent); transform:translateY(-2px); }
    .tile-ic { font-size:24px; }
    .tile-sub { font-size:11.5px; color:var(--muted); }
    .btn { display:inline-flex; align-items:center; justify-content:center; gap:6px; padding:11px 16px; border-radius:12px; border:1px solid var(--border); background:var(--elev); color:var(--text); font-size:13.5px; font-weight:600; cursor:pointer; text-decoration:none; }
    .btn-primary { background:linear-gradient(135deg, var(--accent), #6366f1); color:#fff; border:none; }
    .inp { width:100%; padding:11px 13px; border-radius:12px; border:1px solid var(--border); background:var(--bg); color:var(--text); font-size:14px; outline:none; }
    .tab-view { display:none; }
    .tab-view.active { display:block; }
    .bottom-nav { position:fixed; bottom:0; left:0; right:0; height:68px; background:rgba(10,15,28,0.92); backdrop-filter:blur(22px); border-top:1px solid var(--border); display:flex; justify-content:space-around; align-items:center; z-index:100; }
    .b-item { display:flex; flex-direction:column; align-items:center; gap:3px; color:var(--muted); font-size:11px; font-weight:600; cursor:pointer; padding:6px 14px; border-radius:12px; }
    .b-item.active { color:var(--accent); background:rgba(56,189,248,0.12); }
    .guide-step { padding:14px; border-radius:13px; background:var(--elev); border:1px solid var(--border); margin-bottom:10px; }
    .guide-step h4 { margin:0 0 5px; color:var(--accent); font-size:14px; }
    .guide-step p { margin:0; font-size:13px; color:var(--muted); line-height:1.55; }
    code { background:rgba(0,0,0,0.4); padding:2px 6px; border-radius:6px; font-family:ui-monospace,Consolas,monospace; color:#e2e8f0; font-size:12px; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="header">
      <div>
        <div style="font-size:11px; text-transform:uppercase; letter-spacing:0.08em; color:var(--accent); font-weight:700;">VaultGrid Pocket</div>
        <h1 style="margin:2px 0 0; font-size:21px;">__INSTANCE__</h1>
      </div>
      <div style="display:flex; gap:8px;">
        <a href="/desktop" class="btn" style="padding:7px 12px; font-size:12px;">OS Desktop</a>
        <a href="/" class="btn" style="padding:7px 12px; font-size:12px;">OMV Panel</a>
      </div>
    </div>

    <!-- POCKET DOMŮ -->
    <div class="tab-view active" id="pv-home">
      <div class="card" style="background:linear-gradient(135deg, rgba(56,189,248,0.16), rgba(99,102,241,0.16)); border-color:rgba(56,189,248,0.35);">
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
          <div>
            <strong style="font-size:15.5px;">Rychlé nahrání do cloudu</strong>
            <div style="font-size:12px; color:var(--muted);">Soubory z telefonu se uloží do <code>/PocketUploads</code></div>
          </div>
          <label class="btn btn-primary" style="cursor:pointer;">
            + Nahrát soubor
            <input type="file" multiple style="display:none;" onchange="pocketUpload(this.files)">
          </label>
        </div>
        <div id="pk-up-status" style="margin-top:8px; font-size:12.5px; color:var(--accent);"></div>
      </div>

      <div class="tile-grid">
        <a class="tile" href="/my-pc"><span class="tile-ic">🖥️</span><strong>Moje PC</strong><span class="tile-sub">Ovládání & disky PC</span></a>
        <a class="tile" href="/photos"><span class="tile-ic">📸</span><strong>VaultPhotos</strong><span class="tile-sub">Záloha fotek z mobilu</span></a>
        <a class="tile" href="/tunnels"><span class="tile-ic">🌐</span><strong>Tunely & VPN</strong><span class="tile-sub">Edge weby & RDP</span></a>
        <a class="tile" href="/desktop"><span class="tile-ic">✨</span><strong>OS Desktop</strong><span class="tile-sub">Plocha s okny</span></a>
        <div class="tile" onclick="swPocket('guides')"><span class="tile-ic">📖</span><strong>Návody</strong><span class="tile-sub">Jak vše nastavit</span></div>
        <a class="tile" href="/api/agent/download-exe"><span class="tile-ic">💻</span><strong>Stáhnout .EXE</strong><span class="tile-sub">Windows 11 Agent</span></a>
      </div>

      <div class="card">
        <h3 style="margin:0 0 10px; font-size:15px;">Rychlá poznámka do VaultDocs</h3>
        <input class="inp" id="pk-note-title" placeholder="Nadpis poznámky..." style="margin-bottom:8px;">
        <textarea class="inp" id="pk-note-body" rows="3" placeholder="Zapište si myšlenku nebo odkaz..."></textarea>
        <button class="btn btn-primary" style="width:100%; margin-top:10px;" onclick="savePocketNote()">Uložit poznámku</button>
      </div>
    </div>

    <!-- POCKET SOUBORY -->
    <div class="tab-view" id="pv-files">
      <div class="card">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
          <strong style="font-size:16px;">Soubory v cloudu</strong>
          <button class="btn" style="padding:6px 11px; font-size:12px;" onclick="loadPocketFiles()">Obnovit</button>
        </div>
        <input class="inp" id="pk-search" oninput="renderPocketFiles()" placeholder="Hledat soubor..." style="margin-bottom:12px;">
        <div id="pk-files-list"></div>
      </div>
    </div>

    <!-- POCKET AI -->
    <div class="tab-view" id="pv-ai">
      <div class="card">
        <h3 style="margin:0 0 8px;">🤖 VaultAI do kapsy</h3>
        <p style="margin:0 0 12px; font-size:12.5px; color:var(--muted);">Zeptejte se na cokoliv ze svých nahraných dokumentů a PDF.</p>
        <input class="inp" id="pk-ai-q" placeholder="Např.: Najdi dokument o zálohách..." style="margin-bottom:10px;">
        <button class="btn btn-primary" style="width:100%;" onclick="askPocketAi()">Odeslat dotaz</button>
        <div id="pk-ai-ans" style="display:none; margin-top:14px; padding:12px; border-radius:12px; background:var(--bg); border:1px solid var(--border); white-space:pre-wrap; font-size:13px; line-height:1.55;"></div>
      </div>
    </div>

    <!-- CENTRUM NÁVODŮ -->
    <div class="tab-view" id="pv-guides">
      <div class="card">
        <h2 style="margin:0 0 6px; font-size:19px;">📖 Návody & Jak nastavit VaultGrid OS</h2>
        <p style="margin:0 0 14px; font-size:13px; color:var(--muted);">Kompletní přehled funkcí a rychlého spuštění krok za krokem.</p>

        <div class="guide-step">
          <h4>1. Jak připojit svůj počítač s Windows 11 (60 sekund)</h4>
          <p>Otevřete v hlavním menu <strong>REST API & Tokeny</strong> a vygenerujte svůj Bearer token. Poté stáhněte a nainstalujte <strong>VaultGrid-Setup.exe</strong> (tlačítko <code>Stáhnout .EXE</code>). Do aplikace vložte URL <code>__ORIGIN__</code> a svůj token a klikněte <strong>Uložit & Připojit</strong> + <strong>Instalovat do Win</strong>.</p>
        </div>

        <div class="guide-step">
          <h4>2. Virtuální disk V:\ (7 TB v Průzkumníku s 0 MB na SSD)</h4>
          <p>V aplikaci <code>VaultGrid Agent</code> klikněte na <strong>⚡ Virtuální disk V:\ (0 MB)</strong>. V <em>Tento počítač</em> se objeví disk <code>V:</code>. Všechny cloudové soubory vidíte okamžitě, ale na disku nezabírají místo — stáhnou se do cache až při otevření.</p>
        </div>

        <div class="guide-step">
          <h4>3. Vzdálené ovládání PC z mobilu (/my-pc)</h4>
          <p>Jakmile agent na PC běží, otevřete na mobilu záložku <strong>Moje PC</strong>. Můžete procházet disky <code>C:\</code> a <code>D:\</code>, streamovat filmy přímo z PC, sledovat živou obrazovku, ovládat PowerShell nebo PC zamknout.</p>
        </div>

        <div class="guide-step">
          <h4>4. Edge Tunely (/t/...) — Vlastní Cloudflare Tunnel</h4>
          <p>Běží vám na domácím PC web, hra nebo AI na <code>localhost:3000</code>? V agentovi na záložce <strong>Edge Tunely</strong> přidejte slug <code>muj-web</code> a cíl <code>http://127.0.0.1:3000</code>. Okamžitě bude dostupný na <code>__ORIGIN__/t/muj-web/</code> bez nastavování routeru!</p>
        </div>

        <div class="guide-step">
          <h4>5. Zero-Trust VPN (Vzdálená plocha RDP z kavárny)</h4>
          <p>Na notebooku otevřete v agentovi záložku <strong>Zero-Trust VPN</strong>, zadejte lokální port <code>13389</code>, cílové PC <code>uzivatel:Nazev-PC</code> a port <code>3389</code>. Pak ve Windows otevřete <em>Připojení ke vzdálené ploše</em> na adresu <code>127.0.0.1:13389</code>.</p>
        </div>

        <div class="guide-step">
          <h4>6. Bezpečnost (2FA, VaultCrypt AES-256 & WORM Shield)</h4>
          <p>V sekci <strong>Uživatelé & 2FA</strong> si zapněte ověření přes Google/Microsoft Authenticator. Pro citlivé složky zapněte 4místný PIN trezor nebo WORM Shield v zálohách (chrání zálohy 14 dní proti smazání ransomwarem).</p>
        </div>
      </div>
    </div>
  </div>

  <nav class="bottom-nav">
    <div class="b-item active" id="bn-home" onclick="swPocket('home')"><span>🏠</span><span>Domů</span></div>
    <div class="b-item" id="bn-files" onclick="swPocket('files'); loadPocketFiles();"><span>📁</span><span>Soubory</span></div>
    <div class="b-item" id="bn-ai" onclick="swPocket('ai')"><span>🤖</span><span>VaultAI</span></div>
    <div class="b-item" id="bn-guides" onclick="swPocket('guides')"><span>📖</span><span>Návody</span></div>
  </nav>

  <script>
    let PK_FILES = [];
    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    function swPocket(tab) {
      document.querySelectorAll('.tab-view').forEach(v => v.classList.remove('active'));
      document.querySelectorAll('.b-item').forEach(b => b.classList.remove('active'));
      document.getElementById('pv-' + tab).classList.add('active');
      const bi = document.getElementById('bn-' + tab);
      if (bi) bi.classList.add('active');
    }
    async function pocketUpload(files) {
      if (!files || !files.length) return;
      const st = document.getElementById('pk-up-status');
      for (let i = 0; i < files.length; i++) {
        st.textContent = `Nahrávám (${i+1}/${files.length}): ${files[i].name}...`;
        const fd = new FormData(); fd.append('file', files[i]);
        await fetch('/api/pocket/upload', { method: 'POST', body: fd });
      }
      st.textContent = `Hotovo! Nahráno ${files.length} souborů do /PocketUploads.`;
    }
    async function savePocketNote() {
      const t = document.getElementById('pk-note-title').value.trim() || 'Poznámka z Pocketu';
      const b = document.getElementById('pk-note-body').value;
      await fetch('/api/docs/save', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ title: t, content: b }) });
      document.getElementById('pk-note-title').value = '';
      document.getElementById('pk-note-body').value = '';
      alert('Poznámka uložena do VaultDocs!');
    }
    async function loadPocketFiles() {
      const d = await (await fetch('/api/bootstrap')).json();
      PK_FILES = (d.files || []).filter(f => !f.trashed && f.type === 'file');
      renderPocketFiles();
    }
    function renderPocketFiles() {
      const q = (document.getElementById('pk-search').value || '').toLowerCase();
      const list = PK_FILES.filter(f => f.name.toLowerCase().includes(q));
      document.getElementById('pk-files-list').innerHTML = list.map(f => `
        <div style="display:flex; justify-content:space-between; align-items:center; padding:10px 0; border-bottom:1px solid var(--border); gap:10px;">
          <div style="min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;"><strong>📄 ${esc(f.name)}</strong></div>
          <a class="btn" style="padding:5px 11px; font-size:12px;" href="/api/files/raw/${encodeURIComponent(f.id)}" target="_blank">Otevřít</a>
        </div>
      `).join('') || '<div style="color:var(--muted);">Žádné soubory.</div>';
    }
    async function askPocketAi() {
      const q = document.getElementById('pk-ai-q').value.trim(); if (!q) return;
      const box = document.getElementById('pk-ai-ans');
      box.style.display = 'block'; box.textContent = 'Přemýšlím...';
      const d = await (await fetch('/api/ai/query', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ prompt: q }) })).json();
      box.textContent = `[${d.provider}]\n\n${d.answer}`;
    }
    if (window.location.pathname === '/guides') swPocket('guides');
  </script>
</body>
</html>
"""


def register_pocket(app, ctx: Dict[str, Any]) -> None:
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
    is_folder_raid1 = ctx["is_folder_raid1"]
    index_item_for_ai = ctx["index_item_for_ai"]
    blob_dir = f"/tmp/vaultgrid_blobs_{NODE_ID}"
    os.makedirs(blob_dir, exist_ok=True)

    @router.get("/pocket", response_class=HTMLResponse)
    @router.get("/guides", response_class=HTMLResponse)
    def pocket_page(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        c = STATE["config"]
        origin = str(request.base_url).rstrip("/")
        page = (
            POCKET_HTML
            .replace("__INSTANCE__", html.escape(c.get("instance_name", "VaultGrid")))
            .replace("__ACCENT__", html.escape(c.get("accent_color") or "#38bdf8"))
            .replace("__ORIGIN__", html.escape(origin))
        )
        return HTMLResponse(page)

    @router.post("/api/pocket/upload")
    async def pocket_upload(request: Request, file: UploadFile = File(...)):
        u = require_user(request)
        raw = await file.read()
        sname = os.path.basename(file.filename or "pocket_file.bin")
        dest_pid = _ensure_folder_path("/PocketUploads")
        fid = f"file_{uuid.uuid4().hex[:8]}"
        lp = os.path.join(blob_dir, f"{fid}_{sname}")
        with open(lp, "wb") as fp:
            fp.write(raw)
        hf_info = _upload_blob_with_raid1(lp, fid, sname, raid1=is_folder_raid1(dest_pid))
        item = {
            "id": fid, "name": sname, "type": "file",
            "mime": file.content_type or mimetypes.guess_type(sname)[0] or "application/octet-stream",
            "parent_id": dest_pid, "slug": sname.lower().rsplit(".", 1)[0], "locked": False, "encrypted": False,
            "trashed": False, "acl": "private", "allowed_users": [], "tags": ["pocket"],
            "share_token": uuid.uuid4().hex[:10], "size_bytes": len(raw),
            "hf_repo": hf_info["hf_repo"], "hf_path": hf_info["hf_path"],
            "local_path": lp, "versions": [], "created_at": now_iso(), "updated_at": now_iso(),
        }
        STATE["files"].append(item)
        index_item_for_ai(item, raw)
        add_audit(u["username"], "POCKET_UPLOAD", "INFO", f"Pocket upload: {sname}")
        save_state(STATE, sync_hf=True)
        return {"ok": True, "id": fid}

    app.include_router(router)
