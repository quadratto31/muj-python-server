import os
import re
import json
import uuid
import html
import urllib.request
import urllib.parse
from typing import Dict, Any, List
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse

GENIE_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>__INSTANCE__ — VaultGenie Studio Prezentací</title>
  <style>
    :root { --bg:#040711; --card:#0e1628; --elev:#16223b; --border:rgba(255,255,255,0.12); --text:#f8fafc; --muted:#94a3b8; --accent:#38bdf8; }
    * { box-sizing:border-box; }
    body { margin:0; font-family:Inter,system-ui,sans-serif; background:var(--bg); color:var(--text); padding:20px; }
    .wrap { max-width:1160px; margin:0 auto; }
    .panel { background:var(--card); border:1px solid var(--border); border-radius:18px; padding:20px; margin-bottom:16px; }
    .btn { display:inline-flex; align-items:center; gap:6px; padding:10px 16px; border-radius:11px; border:1px solid var(--border); background:var(--elev); color:var(--text); font-weight:600; cursor:pointer; text-decoration:none; font-size:13px; }
    .btn-primary { background:linear-gradient(135deg,var(--accent),#6366f1); color:#fff; border:none; }
    .inp, select { width:100%; padding:10px 12px; border-radius:10px; border:1px solid var(--border); background:var(--bg); color:var(--text); font-size:14px; }
    iframe { width:100%; height:520px; border:1px solid var(--border); border-radius:14px; background:#000; }
  </style>
</head>
<body>
  <div class="wrap">
    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:16px;">
      <div>
        <h1 style="margin:0; font-size:23px;">🎨 VaultGenie — Generátor prezentací na 1 kliknutí</h1>
        <div style="font-size:12.5px; color:var(--muted);">Zadejte téma do školy nebo do práce — vytvoří interaktivní prezentaci a rovnou ji uloží do cloudu</div>
      </div>
      <div style="display:flex; gap:8px;">
        <a href="/astra" class="btn">🧠 VaultAstra</a>
        <a href="/" class="btn">OMV Panel</a>
      </div>
    </div>

    <div class="panel">
      <div style="display:flex; gap:10px; flex-wrap:wrap;">
        <input class="inp" id="g-topic" placeholder="Téma prezentace (např. Umělá inteligence v roce 2026 nebo Sluneční soustava)" style="flex:1;">
        <select id="g-slides" style="width:140px;"><option value="5">5 slidů</option><option value="8" selected>8 slidů</option><option value="10">10 slidů</option></select>
        <select id="g-style" style="width:170px;"><option value="cyber">Cyber Dark</option><option value="clean">Čistá firemní</option><option value="warm">Kreativní teplá</option></select>
        <button class="btn btn-primary" id="g-btn" onclick="genPresentation()">✨ Vygenerovat prezentaci</button>
      </div>
    </div>

    <div class="panel" id="g-out" style="display:none;">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
        <strong id="g-fname">Prezentace</strong>
        <div style="display:flex; gap:8px;">
          <a class="btn btn-primary" id="g-full" href="#" target="_blank">📺 Promítat Fullscreen</a>
          <a class="btn" id="g-share" href="#" target="_blank">🔗 Veřejný odkaz</a>
        </div>
      </div>
      <iframe id="g-frame" src=""></iframe>
    </div>
  </div>

  <script>
    async function genPresentation() {
      const topic = document.getElementById('g-topic').value.trim();
      if (!topic) return;
      const btn = document.getElementById('g-btn');
      btn.disabled = true; btn.textContent = 'Tvořím prezentaci...';
      try {
        const d = await (await fetch('/api/genie/create-presentation', {
          method: 'POST', headers: {'Content-Type':'application/json'},
          body: JSON.stringify({ topic, slides: Number(document.getElementById('g-slides').value), style: document.getElementById('g-style').value })
        })).json();
        document.getElementById('g-out').style.display = 'block';
        document.getElementById('g-fname').textContent = d.filename;
        document.getElementById('g-frame').src = d.raw_url;
        document.getElementById('g-full').href = d.raw_url;
        document.getElementById('g-share').href = d.share_url;
      } finally {
        btn.disabled = false; btn.textContent = '✨ Vygenerovat prezentaci';
      }
    }
  </script>
</body>
</html>
"""


def _build_slides_json(topic: str, count: int) -> List[Dict[str, Any]]:
    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    groq_key = os.getenv("GROQ_API_KEY", "").strip()
    prompt = f"Vytvoř prezentaci v češtině na téma '{topic}' s přesně {count} slidy. Vrať POUZE čisté JSON pole objektů s klíči title (nadpis slidu) a bullets (pole 3-4 stručných bodů)."

    raw_ans = ""
    if gemini_key:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={urllib.parse.quote(gemini_key)}"
            req = urllib.request.Request(url, data=json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(req, timeout=20) as r:
                raw_ans = json.loads(r.read().decode("utf-8"))["candidates"][0]["content"]["parts"][0]["text"]
        except Exception:
            pass
    elif groq_key:
        try:
            req = urllib.request.Request("https://api.groq.com/openai/v1/chat/completions", data=json.dumps({"model": "llama-3.3-70b-versatile", "messages": [{"role": "user", "content": prompt}]}).encode("utf-8"), headers={"Content-Type": "application/json", "Authorization": f"Bearer {groq_key}"}, method="POST")
            with urllib.request.urlopen(req, timeout=20) as r:
                raw_ans = json.loads(r.read().decode("utf-8"))["choices"][0]["message"]["content"]
        except Exception:
            pass

    m = re.search(r"\[.*\]", raw_ans, re.S)
    if m:
        try:
            data = json.loads(m.group(0))
            if isinstance(data, list) and data:
                return data
        except Exception:
            pass

    return [
        {"title": topic, "bullets": ["Úvodní přehled tématu", "Klíčové souvislosti a fakta", "Cíle prezentace"]},
        {"title": "Hlavní myšlenky", "bullets": ["Analýza současného stavu", "Praktické příklady využití", "Přínosy a dopady"]},
        {"title": "Závěr & Diskuze", "bullets": ["Shrnutí nejdůležitějších bodů", "Doporučení pro další kroky", "Děkuji za pozornost (Přidejte GEMINI_API_KEY pro AI generování libovolných témat)"]},
    ]


def register_vault_genie(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    save_state = ctx["save_state"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    _ensure_folder_path = ctx["_ensure_folder_path"]

    @router.get("/genie", response_class=HTMLResponse)
    def genie_page(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(GENIE_HTML.replace("__INSTANCE__", html.escape(STATE["config"].get("instance_name", "VaultGrid"))))

    @router.post("/api/genie/create-presentation")
    async def genie_create(request: Request):
        u = require_user(request)
        body = await request.json()
        topic = str(body.get("topic") or "Prezentace").strip()
        slides_cnt = max(3, min(12, int(body.get("slides") or 8)))
        style = body.get("style", "cyber")
        slides = _build_slides_json(topic, slides_cnt)

        pal = {
            "cyber": ("#040711", "#0f172a", "#f8fafc", "#38bdf8"),
            "clean": ("#f8fafc", "#ffffff", "#0f172a", "#2563eb"),
            "warm": ("#1a1016", "#281722", "#fdf2f8", "#f59e0b"),
        }.get(style, ("#040711", "#0f172a", "#f8fafc", "#38bdf8"))

        slides_html = ""
        for i, s in enumerate(slides):
            pts = "".join(f"<li>{html.escape(str(b))}</li>" for b in (s.get("bullets") or []))
            slides_html += f'<div class="slide {"active" if i==0 else ""}"><h1>{html.escape(str(s.get("title","")))}</h1><ul>{pts}</ul></div>'

        deck_html = f"""<!DOCTYPE html>
<html lang="cs"><head><meta charset="UTF-8"><title>{html.escape(topic)}</title>
<style>
  body{{margin:0;height:100vh;display:grid;place-items:center;background:{pal[0]};color:{pal[2]};font-family:Inter,system-ui,sans-serif;overflow:hidden;}}
  .slide{{display:none;width:85vw;max-width:960px;min-height:65vh;background:{pal[1]};border:1px solid rgba(128,128,128,0.25);border-radius:24px;padding:56px;box-shadow:0 28px 70px rgba(0,0,0,0.45);}}
  .slide.active{{display:flex;flex-direction:column;justify-content:center;}}
  h1{{font-size:clamp(28px,4vw,46px);margin:0 0 24px;color:{pal[3]};}}
  ul{{font-size:clamp(18px,2vw,24px);line-height:1.8;padding-left:26px;}}
  .hud{{position:fixed;bottom:20px;display:flex;gap:12px;align-items:center;}}
  button{{padding:10px 18px;border-radius:10px;border:none;background:{pal[3]};color:#040711;font-weight:700;cursor:pointer;}}
</style></head><body>
{slides_html}
<div class="hud"><button onclick="go(-1)">← Předchozí</button><span id="cnt">1 / {len(slides)}</span><button onclick="go(1)">Další →</button><button onclick="window.print()">📄 PDF</button></div>
<script>
  let idx=0, els=document.querySelectorAll('.slide');
  function go(d){{ els[idx].classList.remove('active'); idx=Math.max(0,Math.min(els.length-1,idx+d)); els[idx].classList.add('active'); document.getElementById('cnt').textContent=(idx+1)+' / '+els.length; }}
  window.addEventListener('keydown', e=>{{ if(e.key==='ArrowRight'||e.key===' ') go(1); if(e.key==='ArrowLeft') go(-1); }});
</script></body></html>"""

        fid = f"file_{uuid.uuid4().hex[:8]}"
        safe_slug = "".join(c if c.isalnum() or c == "-" else "-" for c in topic.lower())[:30].strip("-") or "prezentace"
        fname = f"{safe_slug}.html"
        pid = _ensure_folder_path("/Prezentace")
        tok = uuid.uuid4().hex[:10]
        STATE["files"].append({
            "id": fid, "name": fname, "type": "file", "mime": "text/html", "parent_id": pid,
            "slug": safe_slug, "locked": False, "encrypted": False, "trashed": False, "acl": "public",
            "allowed_users": [], "tags": ["prezentace", "genie"], "share_token": tok,
            "size_bytes": len(deck_html.encode("utf-8")), "versions": [], "inline_content": deck_html,
            "created_at": now_iso(), "updated_at": now_iso(),
        })
        add_audit(u["username"], "GENIE_DECK", "INFO", f"Vygenerována prezentace {fname}")
        save_state(STATE, sync_hf=True)
        return {"ok": True, "filename": fname, "raw_url": f"/api/files/raw/{fid}", "share_url": f"/s/{tok}"}

    app.include_router(router)
