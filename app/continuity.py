import os
import re
import json
import uuid
import html
import base64
import asyncio
from typing import Dict, Any
from fastapi import APIRouter, Request, HTTPException, UploadFile, File, Form
from fastapi.responses import HTMLResponse, RedirectResponse

CONTINUITY_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>VaultGrid Continuity — Mobil ↔ PC Schránka, AirDrop & Ovladač</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap" rel="stylesheet">
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; font-family: 'Inter', sans-serif; background: #050811; color: #f8fafc; padding: 20px 16px 80px; }
    .wrap { max-width: 1020px; margin: 0 auto; }
    .top { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; margin-bottom: 20px; }
    .card { background: rgba(13,19,34,0.92); border: 1px solid rgba(255,255,255,0.1); border-radius: 18px; padding: 20px; margin-bottom: 16px; }
    .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
    @media (max-width: 820px) { .grid-2 { grid-template-columns: 1fr; } }
    .btn { display: inline-flex; align-items: center; justify-content: center; gap: 6px; padding: 10px 15px; border-radius: 11px; border: 1px solid rgba(255,255,255,0.14); background: rgba(255,255,255,0.06); color: #fff; font-weight: 600; font-size: 13.5px; cursor: pointer; text-decoration: none; font-family: inherit; transition: 0.14s; }
    .btn:hover { background: rgba(255,255,255,0.12); }
    .btn-primary { background: linear-gradient(135deg, #38bdf8, #6366f1); border: none; color: #fff; }
    .btn-sm { padding: 7px 11px; font-size: 12px; border-radius: 8px; }
    .pill { display: inline-block; padding: 3px 9px; border-radius: 99px; font-size: 11px; font-weight: 700; background: rgba(56,189,248,0.15); color: #38bdf8; }
    .pill-ok { background: rgba(16,185,129,0.16); color: #34d399; }
    .input, select, textarea { width: 100%; padding: 11px 13px; border-radius: 11px; background: #040711; border: 1px solid rgba(255,255,255,0.15); color: #fff; font-size: 14px; margin-bottom: 10px; outline: none; font-family: inherit; }
    .input:focus, textarea:focus { border-color: #38bdf8; }
    .clip-row { display: flex; justify-content: space-between; align-items: center; gap: 10px; padding: 10px 12px; border-radius: 10px; background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08); margin-bottom: 8px; }
    .media-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(110px, 1fr)); gap: 8px; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="top">
      <div>
        <h1 style="margin:0; font-size:24px;">⚡ Universal Continuity</h1>
        <div style="color:#94a3b8; font-size:13px; margin-top:4px;">Mobil ↔ PC: Sdílená schránka, AirDrop na monitor i dálkový ovladač</div>
      </div>
      <div style="display:flex; gap:8px;">
        <a class="btn btn-sm" href="/my-pc">🖥️ Moje PC</a>
        <a class="btn btn-sm btn-primary" href="/">← Dashboard</a>
      </div>
    </div>

    <!-- VÝBĚR CÍLOVÉHO PC -->
    <div class="card" style="padding:14px 18px; border-color:rgba(56,189,248,0.35);">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
        <div>
          <strong style="font-size:14px;">🎯 Cílové PC:</strong>
          <span class="pill" id="pc-state">Hledám připojené PC...</span>
        </div>
        <div style="display:flex; gap:8px; align-items:center;">
          <select id="pc-select" style="width:auto; min-width:210px; margin:0;"></select>
          <button class="btn btn-sm" onclick="loadState()">🔄</button>
        </div>
      </div>
    </div>

    <div class="grid-2">
      <!-- 1. UNIVERZÁLNÍ SCHRÁNKA -->
      <div class="card">
        <span class="pill">UNIVERZÁLNÍ SCHRÁNKA (CTRL+C ↔ CTRL+V)</span>
        <h2 style="margin:10px 0 8px; font-size:18px;">📋 Sdílená schránka</h2>
        <textarea class="input" id="clip-text" rows="4" placeholder="Vlož sem text, heslo, kód nebo poznámku..."></textarea>
        <div style="display:flex; gap:8px; flex-wrap:wrap;">
          <button class="btn btn-primary" style="flex:1;" onclick="pushClipboard()">📤 Odeslat do schránky PC</button>
          <button class="btn" style="flex:1;" onclick="pullClipboard()">📥 Vytáhnout z PC sem</button>
        </div>
        <div id="clip-msg" style="font-size:12px; color:#34d399; margin-top:8px;"></div>
      </div>

      <!-- 2. WARPBEAM AIRDROP -->
      <div class="card">
        <span class="pill pill-ok">WARPBEAM AIRDROP</span>
        <h2 style="margin:10px 0 8px; font-size:18px;">🚀 Hodit na obrazovku PC</h2>
        <form onsubmit="beamUrl(event)" style="margin-bottom:14px;">
          <label style="font-size:12px; color:#94a3b8;">Otevřít odkaz rovnou v prohlížeči na PC:</label>
          <div style="display:flex; gap:8px;">
            <input class="input" id="beam-url" type="url" placeholder="https://..." style="margin:0; flex:1;" required>
            <button class="btn btn-primary" type="submit">Otevřít na PC</button>
          </div>
        </form>

        <label style="font-size:12px; color:#94a3b8; display:block; margin-bottom:6px;">Poslat fotku nebo soubor z mobilu rovnou na plochu PC:</label>
        <label class="btn" style="width:100%; border-style:dashed; border-color:rgba(56,189,248,0.45); padding:16px;">
          📸 Vybrat fotku / soubor a otevřít na PC
          <input type="file" style="display:none;" onchange="beamFile(this.files[0])">
        </label>
        <div id="beam-msg" style="font-size:12px; color:#34d399; margin-top:8px;"></div>
      </div>
    </div>

    <!-- 3. DÁLKOVÝ OVLADAČ MÉDIÍ A ZVUKU -->
    <div class="card">
      <span class="pill">KAPESNÍ OVLADAČ PRO WINDOWS</span>
      <h2 style="margin:10px 0 12px; font-size:18px;">🎛️ Ovládání médií a zvuku na PC</h2>
      <div class="media-grid">
        <button class="btn" onclick="sendMedia('prev')">⏮️ Předchozí</button>
        <button class="btn btn-primary" onclick="sendMedia('play_pause')">⏯️ Play / Pause</button>
        <button class="btn" onclick="sendMedia('next')">⏭️ Další</button>
        <button class="btn" onclick="sendMedia('vol_down')">🔉 Hlasitost −</button>
        <button class="btn" onclick="sendMedia('vol_up')">🔊 Hlasitost +</button>
        <button class="btn" onclick="sendMedia('mute')">🔇 Ztlumit</button>
      </div>
    </div>

    <!-- 4. HISTORIE SCHRÁNKY NAPŘÍČ ZAŘÍZENÍMI -->
    <div class="card">
      <h2 style="margin:0 0 12px; font-size:17px;">🕒 Historie sdílené schránky (Mobil ↔ Tablet ↔ PC)</h2>
      <div id="clips-history"></div>
    </div>
  </div>

  <script>
    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    let CLIPS = [];

    async function loadState() {
      const r = await fetch('/api/continuity/state');
      if (!r.ok) { location.href = '/'; return; }
      const d = await r.json();

      const sel = document.getElementById('pc-select');
      const st = document.getElementById('pc-state');
      const pcs = d.online_pcs || [];
      if (pcs.length) {
        st.textContent = '🟢 ONLINE (' + pcs.length + ')';
        st.className = 'pill pill-ok';
        sel.innerHTML = pcs.map(p => `<option value="${esc(p.agent_id)}">${esc(p.pc_name)}</option>`).join('');
      } else {
        st.textContent = '⚪ Žádné PC online (funguje Cloud schránka)';
        st.className = 'pill';
        sel.innerHTML = '<option value="">Žádné PC není online</option>';
      }

      CLIPS = d.clips || [];
      document.getElementById('clips-history').innerHTML = CLIPS.length ? CLIPS.map((c, idx) => `
        <div class="clip-row">
          <div style="overflow:hidden; text-overflow:ellipsis;">
            <div style="font-size:13.5px; white-space:pre-wrap; word-break:break-word;">${esc(c.text)}</div>
            <div style="font-size:11px; color:#94a3b8; margin-top:3px;">${esc(c.source)} • ${esc(c.at.slice(0,19).replace('T',' '))}</div>
          </div>
          <div style="display:flex; gap:6px; flex-shrink:0;">
            <button class="btn btn-sm" onclick="copyHist(${idx})">📋</button>
            <button class="btn btn-sm btn-primary" onclick="sendHistToPc(${idx})">Do PC</button>
          </div>
        </div>
      `).join('') : '<div style="color:#94a3b8; font-size:13px;">Zatím žádná historie schránky.</div>';
    }

    async function pushClipboard(overrideText) {
      const txt = overrideText !== undefined ? overrideText : document.getElementById('clip-text').value;
      if (!txt.trim()) return;
      const aid = document.getElementById('pc-select').value;
      const r = await fetch('/api/continuity/clipboard/push', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ agent_id: aid, text: txt })
      });
      const d = await r.json();
      document.getElementById('clip-msg').textContent = d.message || 'Odesláno!';
      loadState();
    }

    async function pullClipboard() {
      const aid = document.getElementById('pc-select').value;
      if (!aid) { alert('Nejprve musí být připojené alespoň jedno PC.'); return; }
      const r = await fetch('/api/continuity/clipboard/pull', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ agent_id: aid })
      });
      const d = await r.json();
      if (!r.ok) { alert(d.detail || 'Chyba čtení z PC'); return; }
      document.getElementById('clip-text').value = d.text || '';
      if (d.text) navigator.clipboard.writeText(d.text).catch(() => {});
      document.getElementById('clip-msg').textContent = '📥 Schránka z PC načtena (a zkopírována)!';
      loadState();
    }

    function copyHist(idx) {
      const t = CLIPS[idx]?.text || '';
      navigator.clipboard.writeText(t);
      document.getElementById('clip-text').value = t;
    }
    function sendHistToPc(idx) {
      const t = CLIPS[idx]?.text || '';
      pushClipboard(t);
    }

    async function beamUrl(e) {
      e.preventDefault();
      const aid = document.getElementById('pc-select').value;
      if (!aid) { alert('Připoj nejdřív PC!'); return; }
      const url = document.getElementById('beam-url').value.trim();
      const r = await fetch('/api/continuity/beam/url', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ agent_id: aid, url })
      });
      const d = await r.json();
      document.getElementById('beam-msg').textContent = r.ok ? '🚀 Odkaz se otevírá na obrazovce PC!' : (d.detail || 'Chyba');
      if (r.ok) document.getElementById('beam-url').value = '';
    }

    async function beamFile(file) {
      if (!file) return;
      const aid = document.getElementById('pc-select').value;
      if (!aid) { alert('Připoj nejdřív PC!'); return; }
      document.getElementById('beam-msg').textContent = '⏳ Odesílám na PC...';
      const fd = new FormData();
      fd.append('agent_id', aid);
      fd.append('file', file);
      const r = await fetch('/api/continuity/beam/file', { method: 'POST', body: fd });
      const d = await r.json();
      document.getElementById('beam-msg').textContent = r.ok ? ('🚀 "' + file.name + '" otevřeno na PC!') : (d.detail || 'Chyba');
    }

    async function sendMedia(key) {
      const aid = document.getElementById('pc-select').value;
      if (!aid) { alert('Připoj nejdřív PC!'); return; }
      await fetch('/api/continuity/media', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ agent_id: aid, key })
      });
    }

    loadState();
  </script>
</body>
</html>
"""


def register_continuity(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    STATE_LOCK = ctx["STATE_LOCK"]
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    save_state = ctx["save_state"]
    now_iso = ctx["now_iso"]

    STATE.setdefault("continuity_clips", [])

    async def _rpc_to_pc(u: Dict[str, Any], agent_id: str, payload: Dict[str, Any], timeout: float = 15.0) -> Dict[str, Any]:
        from app.pc_bridge import PC_AGENTS
        agent = PC_AGENTS.get(agent_id)
        if not agent:
            raise HTTPException(status_code=404, detail="PC není online")
        if u.get("role") not in ("admin", "superadmin") and agent["owner"].lower() != u["username"].lower():
            raise HTTPException(status_code=403, detail="Přístup k cizímu PC zakázán")
        req_id = uuid.uuid4().hex[:10]
        fut = asyncio.get_running_loop().create_future()
        agent["pending"][req_id] = fut
        try:
            await agent["ws"].send_text(json.dumps({"req_id": req_id, **payload}))
            return await asyncio.wait_for(fut, timeout=timeout)
        finally:
            agent["pending"].pop(req_id, None)

    @router.get("/continuity", response_class=HTMLResponse)
    def continuity_page(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(CONTINUITY_HTML)

    @router.get("/api/continuity/state")
    def continuity_state(request: Request):
        from app.pc_bridge import PC_AGENTS
        u = require_user(request)
        online_pcs = [
            {"agent_id": aid, "pc_name": a["pc_name"]}
            for aid, a in PC_AGENTS.items()
            if u.get("role") in ("admin", "superadmin") or a["owner"].lower() == u["username"].lower()
        ]
        user_clips = [
            c for c in STATE.get("continuity_clips", [])
            if c.get("owner", "").lower() == u["username"].lower()
        ][:15]
        return {"ok": True, "online_pcs": online_pcs, "clips": user_clips}

    @router.post("/api/continuity/clipboard/push")
    async def continuity_clip_push(request: Request):
        u = require_user(request)
        body = await request.json()
        txt = str(body.get("text") or "")[:10000]
        aid = str(body.get("agent_id") or "").strip()
        if not txt.strip():
            raise HTTPException(status_code=400, detail="Prázdný text.")

        with STATE_LOCK:
            STATE.setdefault("continuity_clips", []).insert(0, {
                "id": uuid.uuid4().hex[:8],
                "owner": u["username"],
                "text": txt,
                "source": "Mobil/Web -> Cloud",
                "at": now_iso(),
            })
            STATE["continuity_clips"] = STATE["continuity_clips"][:60]
        save_state(STATE, sync_hf=False)

        msg = "Uloženo do cloudové historie schránky."
        if aid:
            try:
                b64_txt = base64.b64encode(txt.encode("utf-8")).decode("ascii")
                await _rpc_to_pc(u, aid, {"cmd": "clipboard_set", "b64": b64_txt})
                msg = "✅ Odesláno přímo do Ctrl+V schránky tvého PC!"
            except Exception:
                msg = "Uloženo do cloudu (PC zrovna neodpovědělo)."
        return {"ok": True, "message": msg}

    @router.post("/api/continuity/clipboard/pull")
    async def continuity_clip_pull(request: Request):
        u = require_user(request)
        aid = str((await request.json()).get("agent_id") or "").strip()
        res = await _rpc_to_pc(u, aid, {"cmd": "clipboard_get"})
        if not res.get("ok"):
            raise HTTPException(status_code=500, detail=res.get("error", "Nelze přečíst schránku z PC"))
        txt = base64.b64decode(res.get("b64", "")).decode("utf-8", errors="ignore")
        if txt.strip():
            with STATE_LOCK:
                STATE.setdefault("continuity_clips", []).insert(0, {
                    "id": uuid.uuid4().hex[:8], "owner": u["username"],
                    "text": txt, "source": f"Z PC ({aid.split(':')[-1]})", "at": now_iso(),
                })
                STATE["continuity_clips"] = STATE["continuity_clips"][:60]
            save_state(STATE, sync_hf=False)
        return {"ok": True, "text": txt}

    @router.post("/api/continuity/beam/url")
    async def continuity_beam_url(request: Request):
        u = require_user(request)
        body = await request.json()
        aid = str(body.get("agent_id") or "")
        url = str(body.get("url") or "").strip()
        if not (url.startswith("http://") or url.startswith("https://")):
            raise HTTPException(status_code=400, detail="Povolena je pouze URL začínající http:// nebo https://")
        return await _rpc_to_pc(u, aid, {"cmd": "beam_open", "url": url})

    @router.post("/api/continuity/beam/file")
    async def continuity_beam_file(request: Request, agent_id: str = Form(...), file: UploadFile = File(...)):
        u = require_user(request)
        raw = await file.read()
        if len(raw) > 25 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="Max velikost pro okamžité otevření WarpBeam je 25 MB.")
        safe_name = re.sub(r"[^a-zA-Z0-9._-]", "_", os.path.basename(file.filename or "beam_file.bin"))
        b64 = base64.b64encode(raw).decode("ascii")
        return await _rpc_to_pc(u, agent_id, {"cmd": "beam_open", "name": safe_name, "b64": b64}, timeout=35.0)

    @router.post("/api/continuity/media")
    async def continuity_media_key(request: Request):
        u = require_user(request)
        body = await request.json()
        return await _rpc_to_pc(u, str(body.get("agent_id") or ""), {"cmd": "media_key", "key": str(body.get("key") or "")})

    app.include_router(router)
