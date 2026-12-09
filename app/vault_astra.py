import os
import re
import json
import uuid
import html
import base64
import urllib.request
import urllib.parse
from typing import Dict, Any, List
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse

ASTRA_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0">
  <link rel="manifest" href="/manifest.json">
  <title>__INSTANCE__ — VaultAstra AI Učitel & Kamera</title>
  <style>
    :root { --bg:#040711; --card:#0e1628; --elev:#16223b; --border:rgba(255,255,255,0.12); --text:#f8fafc; --muted:#94a3b8; --accent:#38bdf8; }
    * { box-sizing:border-box; }
    body { margin:0; font-family:Inter,-apple-system,system-ui,sans-serif; background:radial-gradient(circle at 50% -10%, rgba(56,189,248,0.22), transparent 50%), var(--bg); color:var(--text); padding:18px; }
    .wrap { max-width:1040px; margin:0 auto; }
    .top { display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:16px; }
    .panel { background:var(--card); border:1px solid var(--border); border-radius:18px; padding:20px; margin-bottom:16px; }
    .tabs { display:flex; gap:8px; flex-wrap:wrap; margin-bottom:16px; }
    .tab { padding:9px 15px; border-radius:11px; background:var(--elev); border:1px solid var(--border); color:var(--muted); font-weight:600; cursor:pointer; }
    .tab.active { background:rgba(56,189,248,0.18); border-color:var(--accent); color:#fff; }
    .pane { display:none; }
    .pane.active { display:block; }
    .btn { display:inline-flex; align-items:center; justify-content:center; gap:6px; padding:10px 16px; border-radius:11px; border:1px solid var(--border); background:var(--elev); color:var(--text); font-weight:600; cursor:pointer; text-decoration:none; font-size:13.5px; }
    .btn-primary { background:linear-gradient(135deg,var(--accent),#6366f1); color:#fff; border:none; }
    .btn-ok { background:rgba(16,185,129,0.2); border-color:rgba(16,185,129,0.45); color:#34d399; }
    .inp, select, textarea { width:100%; padding:11px 13px; border-radius:11px; border:1px solid var(--border); background:var(--bg); color:var(--text); font-size:14px; outline:none; }
    .grid-2 { display:grid; grid-template-columns:1fr 1fr; gap:16px; }
    @media (max-width:850px) { .grid-2 { grid-template-columns:1fr; } }
    .cam-box { background:#000; border-radius:14px; overflow:hidden; border:1px solid var(--border); position:relative; min-height:260px; display:grid; place-items:center; }
    video, #snap-preview { width:100%; max-height:360px; object-fit:contain; display:none; }
    .answer-box { background:var(--bg); border:1px solid rgba(56,189,248,0.35); border-radius:14px; padding:16px; line-height:1.65; white-space:pre-wrap; min-height:180px; }
    .fc-grid { display:grid; grid-template-columns:repeat(auto-fill, minmax(260px, 1fr)); gap:14px; margin-top:14px; }
    .fc-card { background:var(--elev); border:1px solid var(--border); border-radius:14px; padding:18px; min-height:150px; cursor:pointer; display:flex; flex-direction:column; justify-content:space-between; transition:0.16s; }
    .fc-card:hover { border-color:var(--accent); transform:translateY(-2px); }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="top">
      <div>
        <h1 style="margin:0; font-size:23px;">🧠 VaultAstra — Živý AI Učitel, Kamera & Paměť</h1>
        <div style="font-size:12.5px; color:var(--muted);">Ukažte na úkol, učebnici, ledničku nebo poruchu — Astra poradí krok za krokem a mluví česky</div>
      </div>
      <div style="display:flex; gap:8px;">
        <a href="/genie" class="btn">🎨 Prezentace</a>
        <a href="/pocket" class="btn">📱 Pocket</a>
        <a href="/" class="btn">OMV Panel</a>
      </div>
    </div>

    <div class="tabs">
      <button class="tab active" onclick="swTab('a-cam', this)">📷 Kamera & Foto Učitel</button>
      <button class="tab" onclick="swTab('a-cards', this)">🃏 Kartičky & Zkoušení</button>
    </div>

    <!-- 1. KAMERA & HLASOVÝ UČITEL -->
    <div class="pane active" id="a-cam">
      <div class="grid-2">
        <div class="panel">
          <div style="display:flex; gap:8px; flex-wrap:wrap; margin-bottom:12px;">
            <button class="btn btn-primary" onclick="startCamera()">📷 Zapnout kameru</button>
            <button class="btn btn-ok" onclick="captureFrame()">📸 Vyfotit scénu</button>
            <label class="btn" style="cursor:pointer;">
              📁 Nahrát fotku <input type="file" accept="image/*" style="display:none;" onchange="loadImageFile(this.files[0])">
            </label>
          </div>

          <div class="cam-box">
            <video id="cam-vid" autoplay playsinline></video>
            <img id="snap-preview" src="">
            <span id="cam-hint" style="color:var(--muted); padding:20px; text-align:center;">Zapněte kameru telefonu/notebooku nebo nahrajte fotku sešitu či učebnice.</span>
          </div>
          <canvas id="cam-canvas" style="display:none;"></canvas>

          <div style="margin-top:12px;">
            <select id="astra-mode" style="margin-bottom:8px;">
              <option value="tutor">🎓 Režim Učitel: Vysvětli krok za krokem (nedař sešit rovnou jen opsat)</option>
              <option value="solve">✅ Režim Kontrola: Zkontroluj můj výpočet / úkol a oprav chyby</option>
              <option value="memory">🔍 Režim VaultMemory: Co je na fotce? (recept z ledničky, oprava, překlad)</option>
            </select>
            <div style="display:flex; gap:8px;">
              <input class="inp" id="astra-q" placeholder="Zeptejte se (nebo stiskněte Mluvit)..." onkeydown="if(event.key==='Enter') askAstra()">
              <button class="btn" onclick="startVoice()" title="Hlasový dotaz">🎤</button>
            </div>
            <button class="btn btn-primary" style="width:100%; margin-top:10px;" onclick="askAstra()">✨ Analyzovat & Vysvětlit</button>
          </div>
        </div>

        <div class="panel">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
            <strong>Odpověď VaultAstra</strong>
            <div style="display:flex; gap:6px;">
              <button class="btn" style="padding:5px 10px; font-size:12px;" onclick="speakAnswer()">🔊 Přečíst</button>
              <button class="btn" style="padding:5px 10px; font-size:12px;" onclick="stopSpeak()">⏹️</button>
              <button class="btn" style="padding:5px 10px; font-size:12px;" onclick="saveToDocs()">💾 Uložit výpisky</button>
            </div>
          </div>
          <div class="answer-box" id="astra-ans">Zde se objeví podrobné vysvětlení od vašeho osobního AI učitele.</div>
        </div>
      </div>
    </div>

    <!-- 2. KARTIČKY & ZKOUŠENÍ -->
    <div class="pane" id="a-cards">
      <div class="panel">
        <h3 style="margin:0 0 8px;">Generátor studijních kartiček & příprava na test</h3>
        <p style="margin:0 0 12px; color:var(--muted); font-size:13px;">Zadejte téma z jakéhokoliv předmětu (matematika, dějepis, biologie, angličtina) — kliknutím na kartičku ji otočíte.</p>
        <div style="display:flex; gap:8px; flex-wrap:wrap;">
          <input class="inp" id="fc-topic" placeholder="Např.: Kvadratické rovnice nebo Karel IV." style="flex:1;">
          <button class="btn btn-primary" onclick="genFlashcards()">Vygenerovat 6 kartiček</button>
        </div>
        <div class="fc-grid" id="fc-grid"></div>
      </div>
    </div>
  </div>

  <script>
    let camStream = null;
    let currentImageB64 = '';
    let lastAnswerText = '';

    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    function swTab(id, btn) {
      document.querySelectorAll('.pane').forEach(p => p.classList.remove('active'));
      document.querySelectorAll('.tab').forEach(b => b.classList.remove('active'));
      document.getElementById(id).classList.add('active'); btn.classList.add('active');
    }

    async function startCamera() {
      try {
        camStream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } });
        const v = document.getElementById('cam-vid');
        v.srcObject = camStream;
        v.style.display = 'block';
        document.getElementById('snap-preview').style.display = 'none';
        document.getElementById('cam-hint').style.display = 'none';
      } catch (err) {
        alert('Kamera není dostupná (zkontrolujte oprávnění prohlížeče nebo nahrajte fotku).');
      }
    }

    function captureFrame() {
      const v = document.getElementById('cam-vid');
      if (!v.srcObject) { alert('Nejprve zapněte kameru!'); return; }
      const c = document.getElementById('cam-canvas');
      c.width = v.videoWidth || 1280;
      c.height = v.videoHeight || 720;
      c.getContext('2d').drawImage(v, 0, 0, c.width, c.height);
      const dataUrl = c.toDataURL('image/jpeg', 0.82);
      currentImageB64 = dataUrl.split(',')[1];
      const img = document.getElementById('snap-preview');
      img.src = dataUrl; img.style.display = 'block';
      v.style.display = 'none';
    }

    function loadImageFile(file) {
      if (!file) return;
      const r = new FileReader();
      r.onload = () => {
        currentImageB64 = r.result.split(',')[1];
        const img = document.getElementById('snap-preview');
        img.src = r.result; img.style.display = 'block';
        document.getElementById('cam-vid').style.display = 'none';
        document.getElementById('cam-hint').style.display = 'none';
      };
      r.readAsDataURL(file);
    }

    function startVoice() {
      const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SR) { alert('Váš prohlížeč nepodporuje diktování hlasem.'); return; }
      const rec = new SR();
      rec.lang = 'cs-CZ';
      rec.onresult = (e) => {
        document.getElementById('astra-q').value = e.results[0][0].transcript;
        askAstra();
      };
      rec.start();
    }

    async function askAstra() {
      const box = document.getElementById('astra-ans');
      box.textContent = 'VaultAstra přemýšlí a čte obrázek...';
      const r = await fetch('/api/astra/analyze', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({
          image_b64: currentImageB64,
          mode: document.getElementById('astra-mode').value,
          prompt: document.getElementById('astra-q').value
        })
      });
      const d = await r.json();
      lastAnswerText = d.answer || 'Nepodařilo se získat odpověď.';
      box.textContent = `[${d.provider}]\n\n${lastAnswerText}`;
      speakAnswer();
    }

    function speakAnswer() {
      if (!lastAnswerText || !window.speechSynthesis) return;
      window.speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(lastAnswerText.replace(/[*#`]/g, ''));
      u.lang = 'cs-CZ';
      window.speechSynthesis.speak(u);
    }
    function stopSpeak() { if (window.speechSynthesis) window.speechSynthesis.cancel(); }

    async function saveToDocs() {
      if (!lastAnswerText) return;
      await fetch('/api/docs/save', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ title: 'Výpisky VaultAstra: ' + (document.getElementById('astra-q').value || 'Úloha').slice(0, 40), content: lastAnswerText })
      });
      alert('Výpisky byly uloženy do VaultDocs!');
    }

    async function genFlashcards() {
      const topic = document.getElementById('fc-topic').value.trim();
      if (!topic) return;
      const g = document.getElementById('fc-grid');
      g.innerHTML = '<div style="color:var(--muted);">Generuji kartičky...</div>';
      const d = await (await fetch('/api/astra/flashcards', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ topic })
      })).json();
      g.innerHTML = (d.cards || []).map((c, idx) => `
        <div class="fc-card" onclick="this.dataset.flip = this.dataset.flip==='1'?'0':'1'; this.querySelector('.fc-q').style.display=this.dataset.flip==='1'?'none':'block'; this.querySelector('.fc-a').style.display=this.dataset.flip==='1'?'block':'none';">
          <div style="font-size:11px; color:var(--accent); font-weight:700;">KARTIČKA #${idx+1} (Klikni pro otočení)</div>
          <div class="fc-q" style="font-size:15px; font-weight:700; margin:14px 0;">${esc(c.q)}</div>
          <div class="fc-a" style="display:none; font-size:13.5px; color:#34d399; margin:10px 0;">${esc(c.a)}</div>
        </div>
      `).join('');
    }
  </script>
</body>
</html>
"""


def _call_multimodal_llm(prompt: str, image_b64: str = "") -> tuple[str, str]:
    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    openai_key = os.getenv("OPENAI_API_KEY", "").strip()
    groq_key = os.getenv("GROQ_API_KEY", "").strip()

    if gemini_key:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={urllib.parse.quote(gemini_key)}"
            parts = [{"text": prompt}]
            if image_b64:
                parts.append({"inline_data": {"mime_type": "image/jpeg", "data": image_b64}})
            req = urllib.request.Request(url, data=json.dumps({"contents": [{"parts": parts}]}).encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(req, timeout=25) as r:
                txt = json.loads(r.read().decode("utf-8"))["candidates"][0]["content"]["parts"][0]["text"]
                return txt, "Gemini 2.0 Vision"
        except Exception:
            pass

    if openai_key:
        try:
            content: Any = [{"type": "text", "text": prompt}]
            if image_b64:
                content.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}})
            req = urllib.request.Request(
                "https://api.openai.com/v1/chat/completions",
                data=json.dumps({"model": "gpt-4o-mini", "messages": [{"role": "user", "content": content}]}).encode("utf-8"),
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {openai_key}"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=25) as r:
                txt = json.loads(r.read().decode("utf-8"))["choices"][0]["message"]["content"]
                return txt, "OpenAI GPT-4o Vision"
        except Exception:
            pass

    if groq_key and not image_b64:
        try:
            req = urllib.request.Request(
                "https://api.groq.com/openai/v1/chat/completions",
                data=json.dumps({"model": "llama-3.3-70b-versatile", "messages": [{"role": "user", "content": prompt}]}).encode("utf-8"),
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {groq_key}"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=20) as r:
                txt = json.loads(r.read().decode("utf-8"))["choices"][0]["message"]["content"]
                return txt, "Groq Llama 3.3"
        except Exception:
            pass

    return (
        "Pro vizuální analýzu fotek přes kameru přidejte do Render Environment Variables zdarma klíč GEMINI_API_KEY (z aistudio.google.com) nebo OPENAI_API_KEY.\n\nVáš dotaz: " + prompt,
        "VaultAstra Offline Hint",
    )


def register_vault_astra(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]

    @router.get("/astra", response_class=HTMLResponse)
    def astra_page(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(ASTRA_HTML.replace("__INSTANCE__", html.escape(STATE["config"].get("instance_name", "VaultGrid"))))

    @router.post("/api/astra/analyze")
    async def astra_analyze(request: Request):
        require_user(request)
        body = await request.json()
        mode = body.get("mode", "tutor")
        q = (body.get("prompt") or "Vysvětli mi, co vidíš na obrázku a pomoz mi to vyřešit.").strip()
        img_b64 = body.get("image_b64", "")

        sys_inst = {
            "tutor": "Jsi trpělivý český soukromý učitel (VaultAstra). Vysvětli problém na obrázku nebo v dotazu přehledně krok za krokem tak, aby ho student opravdu pochopil.",
            "solve": "Jsi přísný ale férový učitel. Zkontroluj postup uživatele na fotce, upozorni na případné chyby ve znaménkách či gramatice a ukaž správný výsledek.",
            "memory": "Jsi VaultMemory praktický asistent. Popiš co vidíš na fotce a dej konkrétní praktické rady (recept ze surovin, postup opravy, překlad).",
        }.get(mode, "Odpověz česky a prakticky.")

        ans, provider = _call_multimodal_llm(f"{sys_inst}\n\nDotaz: {q}", img_b64)
        return {"ok": True, "answer": ans, "provider": provider}

    @router.post("/api/astra/flashcards")
    async def astra_flashcards(request: Request):
        require_user(request)
        topic = str((await request.json()).get("topic") or "Všeobecný přehled").strip()
        prompt = f"Vytvoř 6 studijních kartiček v češtině na téma '{topic}'. Vrať POUZE čisté JSON pole objektů s klíči q (otázka) a a (stručná a jasná odpověď)."
        ans, _ = _call_multimodal_llm(prompt)
        m = re.search(r"\[.*\]", ans, re.S)
        if m:
            try:
                cards = json.loads(m.group(0))
                if isinstance(cards, list) and cards:
                    return {"ok": True, "cards": cards}
            except Exception:
                pass
        # Záložní kartičky pokud není nastaven AI klíč
        return {"ok": True, "cards": [
            {"q": f"Co je hlavním principem tématu: {topic}?", "a": "Pro automatické generování kartiček na míru přidejte do Render ENV klíč GEMINI_API_KEY (zdarma)."},
            {"q": "Jak si nejlépe zapamatovat novou látku?", "a": "Aktivním vybavováním pomocí otočných kartiček a vysvětlením vlastním jazykem."},
        ]}

    app.include_router(router)
