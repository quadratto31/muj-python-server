import json
import uuid
import html
import base64
import asyncio
from typing import Dict, Any
from fastapi import APIRouter, Request, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse

from app.pc_bridge import PC_AGENTS

B2B_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>__INSTANCE__ — Domácí GPU AI & B2B Klientské Portály</title>
  <style>
    :root { --bg:#050811; --card:#101829; --elev:#172238; --border:rgba(255,255,255,0.1); --text:#f8fafc; --muted:#94a3b8; --accent:#38bdf8; }
    * { box-sizing:border-box; }
    body { margin:0; font-family:Inter,system-ui,sans-serif; background:var(--bg); color:var(--text); padding:20px; }
    .wrap { max-width:1100px; margin:0 auto; }
    .panel { background:var(--card); border:1px solid var(--border); border-radius:16px; padding:20px; margin-bottom:16px; }
    .btn { display:inline-flex; align-items:center; gap:6px; padding:9px 14px; border-radius:10px; border:1px solid var(--border); background:var(--elev); color:var(--text); font-weight:600; cursor:pointer; text-decoration:none; font-size:13px; }
    .btn-primary { background:linear-gradient(135deg,var(--accent),#6366f1); color:#fff; border:none; }
    .inp, select, textarea { width:100%; padding:10px 12px; border-radius:10px; border:1px solid var(--border); background:var(--bg); color:var(--text); font-size:13.5px; }
  </style>
</head>
<body>
  <div class="wrap">
    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:16px;">
      <div>
        <h1 style="margin:0; font-size:22px;">🧠 Domácí GPU AI Bridge & B2B Klientské Portály</h1>
        <div style="font-size:12.5px; color:var(--muted);">Soukromá Ollama AI z vašeho PC zdarma + externí projektové místnosti pro firmy</div>
      </div>
      <div style="display:flex; gap:8px;">
        <a href="/watch" class="btn">🍿 Watch Party</a>
        <a href="/desktop" class="btn">OS Desktop</a>
        <a href="/" class="btn">OMV Panel</a>
      </div>
    </div>

    <div class="panel">
      <h3 style="margin:0 0 8px;">1. Domácí GPU AI Bridge (Ollama na 127.0.0.1:11434)</h3>
      <p style="margin:0 0 12px; color:var(--muted); font-size:13px;">Pokud vám na domácím PC s VaultGrid-Agent.exe běží Ollama, můžete ji používat z mobilu zdarma bez cizích API klíčů.</p>
      <div style="display:flex; gap:8px; flex-wrap:wrap; margin-bottom:10px;">
        <select id="gpu-pc" style="width:240px;"></select>
        <input class="inp" id="gpu-model" value="llama3.2" style="width:160px;">
        <input class="inp" id="gpu-prompt" placeholder="Zeptejte se své domácí grafické karty..." style="flex:1;">
        <button class="btn btn-primary" onclick="askHomeGpu()">Odeslat na PC GPU</button>
      </div>
      <div id="gpu-ans" style="display:none; padding:14px; border-radius:10px; background:var(--bg); border:1px solid var(--border); white-space:pre-wrap;"></div>
    </div>

    <div class="panel">
      <h3 style="margin:0 0 8px;">2. B2B Klientský Portál (Schvalování zakázek pro externí klienty)</h3>
      <div style="display:flex; gap:8px; flex-wrap:wrap; margin-bottom:12px;">
        <input class="inp" id="b2b-name" placeholder="Název zakázky / klienta (např. Web pro Firma s.r.o.)" style="flex:1;">
        <select id="b2b-fld" style="width:240px;"></select>
        <button class="btn btn-primary" onclick="createPortal()">Vytvořit klientský portál</button>
      </div>
      <div id="b2b-list"></div>
    </div>
  </div>

  <script>
    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    async function loadInit() {
      const pc = await (await fetch('/api/pc/status')).json();
      document.getElementById('gpu-pc').innerHTML = (pc.agents || []).filter(a => a.online).map(a => `<option value="${esc(a.agent_id)}">${esc(a.pc_name)}</option>`).join('') || '<option value="">Žádné PC online</option>';
      const b = await (await fetch('/api/bootstrap')).json();
      const dirs = (b.files || []).filter(f => f.type === 'folder' && !f.trashed);
      document.getElementById('b2b-fld').innerHTML = '<option value="">/ (Kořen)</option>' + dirs.map(d => `<option value="${esc(d.id)}">${esc(d.name)}</option>`).join('');
      const ps = await (await fetch('/api/portal/list')).json();
      document.getElementById('b2b-list').innerHTML = (ps.portals || []).map(p => `<div style="padding:10px 0; border-bottom:1px solid var(--border); display:flex; justify-content:space-between; align-items:center;">
        <div><strong>${esc(p.title)}</strong> <span style="font-size:12px; color:var(--muted);">(${esc(p.status||'Čeká na schválení')})</span></div>
        <a class="btn btn-primary" href="/portal/${esc(p.token)}" target="_blank">Otevřít portál</a>
      </div>`).join('') || '<div style="color:var(--muted);">Zatím žádné B2B portály.</div>';
    }
    async function askHomeGpu() {
      const box = document.getElementById('gpu-ans'); box.style.display = 'block'; box.textContent = 'Generuji na vašem domácím PC...';
      const r = await fetch('/api/ai/local-gpu', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ agent_id: document.getElementById('gpu-pc').value, model: document.getElementById('gpu-model').value, prompt: document.getElementById('gpu-prompt').value }) });
      const d = await r.json();
      box.textContent = r.ok ? d.answer : ('Chyba: ' + (d.detail || 'Ollama na PC neodpovídá'));
    }
    async function createPortal() {
      await fetch('/api/portal/create', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ title: document.getElementById('b2b-name').value, folder_id: document.getElementById('b2b-fld').value || null }) });
      loadInit();
    }
    loadInit();
  </script>
</body>
</html>
"""


def register_gpu_ai_bridge(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    save_state = ctx["save_state"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]

    @router.get("/gpu-ai", response_class=HTMLResponse)
    @router.get("/portals", response_class=HTMLResponse)
    def gpu_ai_page(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(B2B_HTML.replace("__INSTANCE__", html.escape(STATE["config"].get("instance_name", "VaultGrid"))))

    @router.post("/api/ai/local-gpu")
    async def local_gpu_ollama(request: Request):
        u = require_user(request)
        body = await request.json()
        aid = body.get("agent_id", "")
        agent = PC_AGENTS.get(aid)
        if not agent:
            raise HTTPException(status_code=404, detail="PC agent není online")
        if u.get("role") not in ("admin", "superadmin") and agent["owner"].lower() != u["username"].lower():
            raise HTTPException(status_code=403)

        req_id = uuid.uuid4().hex[:10]
        fut = asyncio.get_running_loop().create_future()
        agent["pending"][req_id] = fut
        ollama_body = json.dumps({"model": body.get("model") or "llama3.2", "prompt": body.get("prompt") or "", "stream": False}).encode("utf-8")
        try:
            await agent["ws"].send_text(json.dumps({
                "req_id": req_id, "cmd": "http_proxy", "target": "http://127.0.0.1:11434",
                "method": "POST", "path": "/api/generate", "query": "",
                "headers": {"Content-Type": "application/json"},
                "body_b64": base64.b64encode(ollama_body).decode("ascii"),
            }))
            res = await asyncio.wait_for(fut, timeout=45.0)
        finally:
            agent["pending"].pop(req_id, None)

        if not res.get("ok"):
            raise HTTPException(status_code=502, detail=res.get("error", "Ollama na PC neběží"))
        data = json.loads(base64.b64decode(res.get("body_b64", "")).decode("utf-8"))
        return {"ok": True, "answer": data.get("response", "")}

    @router.get("/api/portal/list")
    def portal_list(request: Request):
        require_user(request)
        return {"ok": True, "portals": STATE.get("b2b_portals", [])}

    @router.post("/api/portal/create")
    async def portal_create(request: Request):
        u = require_user(request)
        body = await request.json()
        tok = uuid.uuid4().hex[:10]
        STATE.setdefault("b2b_portals", []).insert(0, {
            "id": f"prt_{uuid.uuid4().hex[:6]}", "token": tok,
            "title": (body.get("title") or "Klientský projekt").strip(),
            "folder_id": body.get("folder_id"), "status": "Čeká na schválení",
            "comments": [], "created_by": u["username"], "created_at": now_iso(),
        })
        save_state(STATE, sync_hf=True)
        return {"ok": True, "token": tok}

    @router.get("/portal/{token}", response_class=HTMLResponse)
    def portal_public_view(token: str):
        p = next((x for x in STATE.get("b2b_portals", []) if x["token"] == token), None)
        if not p:
            return HTMLResponse("Portál nenalezen.", status_code=404)
        files = [f for f in STATE.get("files", []) if not f.get("trashed") and f["type"] == "file" and (p["folder_id"] is None or f.get("parent_id") == p["folder_id"])]
        rows = "".join(f"<div style='padding:10px;border-bottom:1px solid #1e293b;display:flex;justify-content:space-between;'><span>📄 {html.escape(f['name'])}</span><a href='/api/files/raw/{f['id']}' target='_blank' style='color:#38bdf8;'>Otevřít</a></div>" for f in files)
        return HTMLResponse(f"""<html><body style='background:#050811;color:#f8fafc;font-family:Inter,sans-serif;padding:30px;'><div style='max-width:740px;margin:0 auto;background:#101829;padding:28px;border-radius:16px;border:1px solid rgba(255,255,255,0.1);'>
        <h2>🏢 {html.escape(p['title'])}</h2><p style='color:#94a3b8;'>Stav projektu: <strong>{html.escape(p['status'])}</strong></p>
        <div style='margin:16px 0;background:#070b12;border-radius:10px;'>{rows or '<div style="padding:14px;color:#94a3b8;">Žádné soubory.</div>'}</div>
        <button onclick="fetch('/api/portal/{token}/approve',{{method:'POST'}}).then(()=>location.reload())" style='padding:11px 18px;background:#10b981;border:none;border-radius:10px;font-weight:700;cursor:pointer;'>✅ Schválit podklady</button>
        </div></body></html>""")

    @router.post("/api/portal/{token}/approve")
    def portal_approve(token: str):
        p = next((x for x in STATE.get("b2b_portals", []) if x["token"] == token), None)
        if not p:
            raise HTTPException(status_code=404)
        p["status"] = "Schváleno klientem ✅"
        add_audit("client", "PORTAL_APPROVED", "INFO", f"Klient schválil projekt '{p['title']}'")
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    app.include_router(router)
