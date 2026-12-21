import os
import re
import html
import json
import uuid
import secrets
import urllib.request
import urllib.error
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse

AI_WORKSPACE_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>VaultGrid AI Autopilot — Chytrý mozek nad tvým OS</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; font-family: 'Inter', sans-serif; background: #050811; color: #f8fafc; min-height: 100vh; display: flex; flex-direction: column; }
    .topbar { padding: 14px 22px; border-bottom: 1px solid rgba(255,255,255,0.08); background: rgba(10,16,32,0.95); display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; }
    .wrap { max-width: 1100px; width: 100%; margin: 0 auto; padding: 22px 20px; flex: 1; display: grid; grid-template-columns: 300px 1fr; gap: 18px; }
    @media (max-width: 880px) { .wrap { grid-template-columns: 1fr; } }
    .card { background: rgba(13,19,34,0.9); border: 1px solid rgba(255,255,255,0.1); border-radius: 18px; padding: 18px; display: flex; flex-direction: column; }
    .btn { display: inline-flex; align-items: center; justify-content: center; gap: 6px; padding: 9px 15px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.14); background: rgba(255,255,255,0.06); color: #fff; font-weight: 600; font-size: 13px; cursor: pointer; text-decoration: none; font-family: inherit; }
    .btn:hover { background: rgba(255,255,255,0.12); }
    .btn-primary { background: linear-gradient(135deg, #38bdf8, #6366f1); border: none; }
    .btn-sm { padding: 6px 10px; font-size: 12px; }
    .pill { display: inline-block; padding: 3px 9px; border-radius: 99px; font-size: 11px; font-weight: 700; background: rgba(56,189,248,0.15); color: #38bdf8; }
    .prompt-chip { padding: 9px 12px; border-radius: 10px; background: rgba(255,255,255,0.035); border: 1px solid rgba(255,255,255,0.08); font-size: 12.5px; color: #cbd5e1; cursor: pointer; margin-bottom: 8px; text-align: left; }
    .prompt-chip:hover { border-color: #38bdf8; background: rgba(56,189,248,0.08); color: #fff; }
    .chat-log { flex: 1; min-height: 380px; max-height: 62vh; overflow-y: auto; display: flex; flex-direction: column; gap: 12px; padding-right: 4px; margin-bottom: 14px; }
    .msg { padding: 13px 16px; border-radius: 14px; font-size: 13.5px; line-height: 1.55; max-width: 88%; white-space: pre-wrap; }
    .msg.user { align-self: flex-end; background: rgba(56,189,248,0.18); border: 1px solid rgba(56,189,248,0.35); }
    .msg.ai { align-self: flex-start; background: rgba(255,255,255,0.045); border: 1px solid rgba(255,255,255,0.1); }
    .input { width: 100%; padding: 12px 14px; border-radius: 12px; background: #040711; border: 1px solid rgba(255,255,255,0.16); color: #fff; font-size: 14px; outline: none; font-family: inherit; }
    .input:focus { border-color: #38bdf8; }
    select { width: 100%; padding: 9px 11px; border-radius: 10px; background: #040711; border: 1px solid rgba(255,255,255,0.14); color: #fff; font-size: 13px; margin-bottom: 12px; }
  </style>
</head>
<body>
  <header class="topbar">
    <div style="display:flex; align-items:center; gap:10px;">
      <strong style="font-size:17px;">🤖 VaultGrid AI Autopilot</strong>
      <span class="pill" id="ai-provider-pill">INITIALIZING...</span>
    </div>
    <div style="display:flex; gap:8px;">
      <a class="btn btn-sm" href="/astra">👁️ Astra Kamera</a>
      <a class="btn btn-sm" href="/genie">✨ Genie</a>
      <a class="btn btn-sm btn-primary" href="/">← Zpět do OS</a>
    </div>
  </header>

  <div class="wrap">
    <aside class="card">
      <h3 style="margin:0 0 10px; font-size:14.5px;">📄 Kontext ze VFS (volitelné)</h3>
      <select id="ctx-file">
        <option value="">Automaticky hledat ve všech souborech</option>
      </select>

      <h3 style="margin:6px 0 10px; font-size:14.5px;">⚡ Akce na 1 klik</h3>
      <button class="prompt-chip" onclick="usePrompt('Vytvoř prezentaci o umělé inteligenci a cloudu budoucnosti')">✨ Vytvoř prezentaci o AI</button>
      <button class="prompt-chip" onclick="usePrompt('Vytvoř moderní webovou stránku pro kavárnu a ulož ji do VFS')">🌐 Vygeneruj web do Studia</button>
      <button class="prompt-chip" onclick="usePrompt('Vytvoř poznámku: Projektový plán na tento týden')">📝 Ulož poznámku do VaultDocs</button>
      <button class="prompt-chip" onclick="usePrompt('Vytvoř složku Faktury 2026')">📁 Vytvoř složku ve VFS</button>
      <button class="prompt-chip" onclick="usePrompt('Shrň obsah mých souborů ve VFS')">🔍 Shrň moje soubory</button>

      <div style="margin-top:auto; padding-top:12px; border-top:1px solid rgba(255,255,255,0.08);">
        <div style="font-size:12px; font-weight:700; margin-bottom:6px;">🖤 Token pro Netlify VaultGrid AI</div>
        <button class="btn btn-sm" style="width:100%;" onclick="copyAiToken()">📋 Získat & Kopírovat Token</button>
        <div id="tok-msg" style="font-size:11px; color:#34d399; margin-top:4px; display:none;">Zkopírováno do schránky!</div>
      </div>
    </aside>

    <main class="card">
      <div class="chat-log" id="chat-log">
        <div class="msg ai">Ahoj! Jsem <strong>VaultGrid AI Autopilot</strong>. Umím hledat v tvých dokumentech, shrnovat soubory, ale hlavně <strong>rovnou konat</strong> — vytvářet weby, prezentace, poznámky i složky přímo ve tvém VFS.\n\nCo mám udělat?</div>
      </div>
      <form onsubmit="sendAi(event)" style="display:flex; gap:10px;">
        <input class="input" id="ai-prompt" placeholder="Napiš příkaz nebo dotaz (např. Vytvoř web pro moje portfolio)..." required>
        <button class="btn btn-primary" type="submit" id="send-btn">Spustit ⚡</button>
      </form>
    </main>
  </div>

  <script>
    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }

    async function initAi() {
      const r = await fetch('/api/ai/info');
      if (!r.ok) { location.href = '/'; return; }
      const d = await r.json();
      document.getElementById('ai-provider-pill').textContent = d.provider_label;
      const sel = document.getElementById('ctx-file');
      (d.files || []).forEach(f => {
        const opt = document.createElement('option');
        opt.value = f.id;
        opt.textContent = f.name;
        sel.appendChild(opt);
      });
      const urlQ = new URLSearchParams(location.search).get('q');
      if (urlQ) {
        document.getElementById('ai-prompt').value = urlQ;
        sendAi(new Event('submit'));
      }
    }

    async function copyAiToken() {
      const r = await fetch('/api/ai/token');
      const d = await r.json();
      if (d.token) {
        await navigator.clipboard.writeText(d.token);
        const m = document.getElementById('tok-msg');
        m.style.display = 'block';
        setTimeout(() => m.style.display = 'none', 2500);
      }
    }

    function usePrompt(txt) {
      document.getElementById('ai-prompt').value = txt;
      document.getElementById('ai-prompt').focus();
    }

    function appendMsg(role, text, actionLink) {
      const log = document.getElementById('chat-log');
      const div = document.createElement('div');
      div.className = 'msg ' + role;
      div.innerHTML = esc(text);
      if (actionLink && actionLink.url) {
        div.innerHTML += '<div style="margin-top:10px;"><a class="btn btn-sm btn-primary" target="_blank" href="' + esc(actionLink.url) + '">' + esc(actionLink.label || 'Otevřít výsledek ↗') + '</a></div>';
      }
      log.appendChild(div);
      log.scrollTop = log.scrollHeight;
    }

    async function sendAi(e) {
      e.preventDefault();
      const inp = document.getElementById('ai-prompt');
      const btn = document.getElementById('send-btn');
      const q = inp.value.trim();
      if (!q) return;
      appendMsg('user', q);
      inp.value = '';
      btn.disabled = true;
      btn.textContent = 'Pracuji...';
      try {
        const res = await fetch('/api/ai/autopilot', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({ prompt: q, file_id: document.getElementById('ctx-file').value || null })
        });
        const d = await res.json();
        if (!res.ok) throw new Error(d.detail || 'Chyba AI');
        appendMsg('ai', d.reply, d.action_link || null);
      } catch (err) {
        appendMsg('ai', 'Chyba: ' + err.message);
      } finally {
        btn.disabled = false;
        btn.textContent = 'Spustit ⚡';
      }
    }

    initAi();
  </script>
</body>
</html>
"""

PRESENTATION_TEMPLATE = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>__TITLE__ — VaultGrid Prezentace</title>
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; font-family: -apple-system, BlinkMacSystemFont, 'Inter', sans-serif; background: #040711; color: #f8fafc; height: 100vh; display: flex; flex-direction: column; overflow: hidden; }
    .stage { flex: 1; display: grid; place-items: center; padding: 30px; background: radial-gradient(circle at 20% 20%, rgba(56,189,248,0.16), transparent 45%), radial-gradient(circle at 80% 80%, rgba(168,85,247,0.14), transparent 45%); }
    .slide { display: none; max-width: 860px; width: 100%; background: rgba(13,19,34,0.9); border: 1px solid rgba(255,255,255,0.12); border-radius: 26px; padding: 48px; box-shadow: 0 30px 80px rgba(0,0,0,0.6); }
    .slide.active { display: block; animation: pop 0.25s ease-out; }
    @keyframes pop { from { opacity: 0; transform: scale(0.97); } to { opacity: 1; transform: scale(1); } }
    h1, h2 { margin-top: 0; background: linear-gradient(135deg, #38bdf8, #a855f7); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
    ul { font-size: 19px; line-height: 1.75; color: #cbd5e1; }
    .controls { padding: 14px 24px; border-top: 1px solid rgba(255,255,255,0.1); display: flex; justify-content: space-between; align-items: center; background: #080d1a; }
    button { padding: 9px 18px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.15); background: rgba(255,255,255,0.08); color: #fff; font-weight: 700; cursor: pointer; }
    button:hover { background: #38bdf8; color: #040711; }
  </style>
</head>
<body>
  <div class="stage" id="stage">__SLIDES_HTML__</div>
  <div class="controls">
    <button onclick="move(-1)">← Předchozí</button>
    <span id="counter">1 / 1</span>
    <button onclick="move(1)">Další →</button>
  </div>
  <script>
    let idx = 0;
    const slides = document.querySelectorAll('.slide');
    function show(i) {
      idx = (i + slides.length) % slides.length;
      slides.forEach((s, k) => s.classList.toggle('active', k === idx));
      document.getElementById('counter').textContent = (idx + 1) + ' / ' + slides.length;
    }
    function move(d) { show(idx + d); }
    document.addEventListener('keydown', e => { if (e.key === 'ArrowRight' || e.key === ' ') move(1); if (e.key === 'ArrowLeft') move(-1); });
    show(0);
  </script>
</body>
</html>
"""


def _post_json(url: str, payload: Dict[str, Any], headers: Dict[str, str], timeout: int = 22) -> Dict[str, Any]:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _detect_provider(STATE: Dict[str, Any]) -> str:
    if os.getenv("HF_AI_MODEL") and os.getenv("HF_TOKEN"):
        return f"Vlastní HF Model ({os.getenv('HF_AI_MODEL')})"
    if STATE.get("gpu_bridge_url") or os.getenv("OLLAMA_URL"):
        return "Ollama GPU Bridge"
    if os.getenv("GROQ_API_KEY"):
        return "Groq Llama 3.3 70B"
    if os.getenv("GEMINI_API_KEY"):
        return "Google Gemini 2.0 Flash"
    if os.getenv("OPENAI_API_KEY"):
        return "OpenAI GPT-4o Mini"
    return "Local Smart RAG Engine (0 Kč)"


def _call_llm(prompt: str, context_text: str, STATE: Dict[str, Any]) -> Optional[str]:
    sys_msg = (
        "Jsi VaultGrid AI Carbon — vlastní inteligentní asistent platformy VaultGrid OS. "
        "Odpovídej česky, stručně, věcně a prakticky. Pokud máš kontext ze souborů uživatele, vycházej z něj."
    )
    full_user = f"KONTEXT ZE SOUBORŮ UŽIVATELE:\n{context_text[:6000]}\n\nÚKOL UŽIVATELE:\n{prompt}" if context_text else prompt

    # 0. Vlastní natrénovaný Hugging Face model (HF_AI_MODEL)
    hf_model = os.getenv("HF_AI_MODEL", "").strip()
    hf_tok = os.getenv("HF_TOKEN", "").strip()
    if hf_model and hf_tok:
        try:
            res = _post_json(
                "https://router.huggingface.co/v1/chat/completions",
                {"model": hf_model, "messages": [{"role": "system", "content": sys_msg}, {"role": "user", "content": full_user}], "max_tokens": 900},
                {"Authorization": f"Bearer {hf_tok}"},
            )
            txt = res["choices"][0]["message"]["content"]
            if txt:
                return txt
        except Exception:
            pass

    # 1. Domácí Ollama GPU Bridge
    ollama_url = (STATE.get("gpu_bridge_url") or os.getenv("OLLAMA_URL") or "").strip().rstrip("/")
    if ollama_url:
        try:
            res = _post_json(
                f"{ollama_url}/api/chat",
                {"model": os.getenv("OLLAMA_MODEL", "vaultgrid-carbon"), "stream": False,
                 "messages": [{"role": "system", "content": sys_msg}, {"role": "user", "content": full_user}]},
                {},
            )
            txt = (res.get("message") or {}).get("content")
            if txt:
                return txt
        except Exception:
            pass

    # 2. Groq
    groq_key = os.getenv("GROQ_API_KEY", "").strip()
    if groq_key:
        try:
            res = _post_json(
                "https://api.groq.com/openai/v1/chat/completions",
                {"model": "llama-3.3-70b-versatile",
                 "messages": [{"role": "system", "content": sys_msg}, {"role": "user", "content": full_user}],
                 "temperature": 0.4},
                {"Authorization": f"Bearer {groq_key}"},
            )
            return res["choices"][0]["message"]["content"]
        except Exception:
            pass

    # 3. Google Gemini
    gem_key = os.getenv("GEMINI_API_KEY", "").strip()
    if gem_key:
        try:
            res = _post_json(
                f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={gem_key}",
                {"contents": [{"parts": [{"text": f"{sys_msg}\n\n{full_user}"}]}]},
                {},
            )
            return res["candidates"][0]["content"]["parts"][0]["text"]
        except Exception:
            pass

    # 4. OpenAI
    oai_key = os.getenv("OPENAI_API_KEY", "").strip()
    if oai_key:
        try:
            res = _post_json(
                "https://api.openai.com/v1/chat/completions",
                {"model": "gpt-4o-mini",
                 "messages": [{"role": "system", "content": sys_msg}, {"role": "user", "content": full_user}],
                 "temperature": 0.4},
                {"Authorization": f"Bearer {oai_key}"},
            )
            return res["choices"][0]["message"]["content"]
        except Exception:
            pass

    return None


def register_ai_autopilot(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    STATE_LOCK = ctx["STATE_LOCK"]
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    resolve_api_token = ctx["resolve_api_token"]
    save_state = ctx["save_state"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]
    _ensure_folder_path = ctx["_ensure_folder_path"]
    _read_item_bytes = ctx["_read_item_bytes"]
    index_item_for_ai = ctx["index_item_for_ai"]

    def _resolve_ai_user(request: Request) -> Dict[str, Any]:
        import main as _m
        u = current_user(request)
        if u:
            return u
        owner = resolve_api_token(request.headers.get("Authorization"))
        if owner:
            found = next((usr for usr in _m.sb_list_users() if usr["username"].lower() == owner.lower()), None)
            return found or {"username": owner, "role": "member"}
        raise HTTPException(status_code=401, detail="Nepřihlášený uživatel (chybí session nebo Bearer token).")

    def _create_vfs_file(name: str, content: str, mime: str, acl: str = "private", parent_id: Optional[str] = None) -> Dict[str, Any]:
        import main as _m
        fid = f"file_{uuid.uuid4().hex[:8]}"
        slug = re.sub(r"[^a-z0-9-]+", "-", name.lower().rsplit(".", 1)[0]).strip("-") or fid
        pool = getattr(_m, "HF_STORAGE_POOL", ["default"])[0]
        item = {
            "id": fid, "name": name, "type": "file", "mime": mime,
            "parent_id": parent_id, "slug": slug, "locked": False, "encrypted": False,
            "trashed": False, "acl": acl, "allowed_users": [], "tags": ["ai"],
            "share_token": uuid.uuid4().hex[:10],
            "size_bytes": len(content.encode("utf-8")),
            "hf_repo": pool, "hf_path": "", "views": 0, "versions": [],
            "inline_content": content, "created_at": now_iso(), "updated_at": now_iso(),
        }
        with STATE_LOCK:
            STATE.setdefault("files", []).append(item)
        index_item_for_ai(item)
        return item

    @router.get("/ai", response_class=HTMLResponse)
    def ai_workspace_page(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(AI_WORKSPACE_HTML)

    @router.get("/api/ai/token")
    def ai_get_or_create_token(request: Request):
        u = require_user(request)
        existing = next((t for t in STATE.get("api_tokens", []) if t.get("owner", "").lower() == u["username"].lower()), None)
        if existing:
            return {"ok": True, "token": existing["token"]}
        tok = f"vg_ai_{secrets.token_hex(20)}"
        with STATE_LOCK:
            STATE.setdefault("api_tokens", []).append({
                "id": f"tok_{uuid.uuid4().hex[:6]}",
                "owner": u["username"],
                "label": "VaultGrid-AI-Netlify",
                "token": tok,
                "created_at": now_iso(),
            })
        save_state(STATE, sync_hf=True)
        return {"ok": True, "token": tok}

    @router.get("/api/ai/info")
    def ai_info_api(request: Request):
        import main as _m
        u = _resolve_ai_user(request)
        can_access = getattr(_m, "can_access_item", lambda usr, it: True)
        files = [
            {"id": f["id"], "name": f["name"]}
            for f in STATE.get("files", [])
            if f.get("type") == "file" and not f.get("trashed") and not f.get("encrypted") and can_access(u, f)
        ]
        return {"ok": True, "provider_label": _detect_provider(STATE), "files": files[:60]}

    @router.post("/api/ai/autopilot")
    async def ai_autopilot_api(request: Request):
        import main as _m
        u = _resolve_ai_user(request)
        body = await request.json()
        prompt = str(body.get("prompt") or "").strip()
        target_file_id = body.get("file_id")
        if not prompt:
            raise HTTPException(status_code=400, detail="Zadej příkaz nebo otázku.")

        low = prompt.lower()
        can_access = getattr(_m, "can_access_item", lambda usr, it: True)

        if any(k in low for k in ("vytvoř složku", "vytvor slozku", "nová složka", "nova slozka", "mkdir ")):
            folder_name = re.sub(r"^(vytvoř|vytvor|nová|nova)\s+(složku|slozku|složka|slozka)\s*", "", prompt, flags=re.I).replace("mkdir ", "").strip(" \"'") or "AI_Složka"
            _ensure_folder_path(folder_name)
            add_audit(u["username"], "AI_MKDIR", "INFO", f"AI vytvořil složku '{folder_name}'")
            save_state(STATE, sync_hf=True)
            return {"ok": True, "reply": f"✅ Složka '{folder_name}' byla okamžitě vytvořena ve VFS.", "action_link": {"label": "Otevřít VFS", "url": "/"}}

        if any(k in low for k in ("vytvoř poznámku", "vytvor poznamku", "zapiš poznámku", "zapis poznamku", "nová poznámka")):
            note_topic = re.sub(r"^(vytvoř|vytvor|zapiš|zapis|nová)\s+(poznámku|poznamku|poznámka)\s*:?\s*", "", prompt, flags=re.I).strip() or "AI Poznámka"
            llm_body = _call_llm(f"Napiš přehlednou a praktickou poznámku v Markdownu na téma: {note_topic}", "", STATE)
            content = llm_body or f"# {note_topic}\n\n- Vytvořeno přes VaultGrid AI Carbon\n- Datum: {now_iso()[:10]}\n- Autor: {u['username']}\n"
            with STATE_LOCK:
                STATE.setdefault("docs_notes", []).insert(0, {
                    "id": f"doc_{uuid.uuid4().hex[:6]}", "title": note_topic[:60],
                    "content": content, "author": u["username"], "updated_at": now_iso(),
                })
            fname = f"poznamka_{uuid.uuid4().hex[:4]}.md"
            item = _create_vfs_file(fname, content, "text/markdown", acl="private")
            add_audit(u["username"], "AI_NOTE", "INFO", f"AI vytvořil poznámku '{fname}'")
            save_state(STATE, sync_hf=True)
            return {
                "ok": True,
                "reply": f"📝 Poznámka '{note_topic[:50]}' byla uložena do VaultDocs i jako soubor '{fname}' ve VFS.\n\n{content[:450]}",
                "action_link": {"label": f"Stáhnout {fname}", "url": f"/api/files/raw/{item['id']}"},
            }

        if any(k in low for k in ("prezentac", "slid")):
            topic = re.sub(r".*?(prezentaci|prezentace)\s+(o|na téma|na tema)?\s*", "", prompt, flags=re.I).strip() or "VaultGrid Carbon"
            llm_slides = _call_llm(
                f"Vytvoř obsah pro 4 přehledné slidy prezentace na téma '{topic}'. Vrať přesně 4 sekce oddělené '---', každá má nadpis na prvním řádku a 3 odrážky '- '.",
                "", STATE,
            )
            if llm_slides and "---" in llm_slides:
                raw_parts = [p.strip() for p in llm_slides.split("---") if p.strip()][:5]
            else:
                raw_parts = [
                    f"{topic}\n- Přehled klíčového tématu\n- Proč na tom záleží v roce 2026+\n- Připraveno přes VaultGrid AI",
                    "Hlavní výhody & Přínosy\n- Rychlost nasazení a nulové zbytečné náklady\n- Bezpečnost a plná kontrola nad daty\n- Automatizace rutinní práce",
                    "Praktické využití\n- Okamžitý start v cloudu i na vlastním PC\n- Propojení týmu v reálném čase\n- Škálování bez omezení",
                    "Závěr & Další kroky\n- Otevřít projekt ve VaultGrid OS\n- Sdílet výsledek s týmem\n- Děkujeme za pozornost!",
                ]
            slides_html = []
            for p in raw_parts:
                lines = [ln.strip() for ln in p.splitlines() if ln.strip()]
                h = html.escape(lines[0].lstrip("# ")) if lines else html.escape(topic)
                bullets = "".join(f"<li>{html.escape(b.lstrip('-*• '))}</li>" for b in lines[1:]) or f"<li>{html.escape(topic)}</li>"
                slides_html.append(f'<div class="slide"><h2>{h}</h2><ul>{bullets}</ul></div>')

            html_doc = PRESENTATION_TEMPLATE.replace("__TITLE__", html.escape(topic)).replace("__SLIDES_HTML__", "\n".join(slides_html))
            fname = f"prezentace_{uuid.uuid4().hex[:4]}.html"
            item = _create_vfs_file(fname, html_doc, "text/html", acl="public")
            add_audit(u["username"], "AI_SLIDES", "INFO", f"AI vytvořil prezentaci '{fname}'")
            save_state(STATE, sync_hf=True)
            return {
                "ok": True,
                "reply": f"✨ Prezentace na téma '{topic}' ({len(slides_html)} slidů) byla vygenerována a uložena do VFS jako '{fname}'!",
                "action_link": {"label": "Spustit Prezentaci ↗", "url": f"/api/files/raw/{item['id']}"},
            }

        if any(k in low for k in ("vytvoř web", "vytvor web", "vygeneruj web", "webovou stránku", "webovou stranku", "landing page")):
            topic = re.sub(r".*?(stránku|stranku|web|landing page)\s*(pro|o|na)?\s*", "", prompt, flags=re.I).strip() or "Moderní Projekt"
            llm_html = _call_llm(
                f"Vytvoř kompletní jediný moderní responzivní HTML5 soubor (včetně <style> v dark glass stylu) pro: {topic}. Vrať jen čistý HTML kód bez markdownových značek.",
                "", STATE,
            )
            if llm_html and "<html" in llm_html.lower():
                clean_html = re.sub(r"^```html\s*|\s*```$", "", llm_html.strip(), flags=re.I)
            else:
                safe_t = html.escape(topic)
                clean_html = f"""<!DOCTYPE html>
<html lang="cs"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{safe_t}</title>
<style>body{{margin:0;min-height:100vh;display:grid;place-items:center;background:#040711;color:#f8fafc;font-family:Inter,sans-serif;}}
.card{{max-width:680px;padding:48px;border-radius:26px;background:rgba(255,255,255,0.04);border:1px solid rgba(255,255,255,0.14);text-align:center;}}
h1{{font-size:38px;background:linear-gradient(135deg,#38bdf8,#a855f7);-webkit-background-clip:text;-webkit-text-fill-color:transparent;}}
.btn{{display:inline-block;margin-top:20px;padding:12px 24px;border-radius:12px;background:#38bdf8;color:#040711;font-weight:700;text-decoration:none;}}</style></head>
<body><div class="card"><h1>{safe_t}</h1><p style="color:#94a3b8;font-size:17px;">Vygenerováno během vteřiny přes VaultGrid AI Carbon.</p><a class="btn" href="#kontakt">Zjistit více</a></div></body></html>"""
            fname = f"web_{uuid.uuid4().hex[:4]}.html"
            item = _create_vfs_file(fname, clean_html, "text/html", acl="public")
            add_audit(u["username"], "AI_WEB", "INFO", f"AI vytvořil web '{fname}'")
            save_state(STATE, sync_hf=True)
            return {
                "ok": True,
                "reply": f"🌐 Moderní webová stránka pro '{topic}' byla uložena jako '{fname}' a publikována!",
                "action_link": {"label": "Otevřít živý web ↗", "url": f"/api/files/raw/{item['id']}"},
            }

        context_chunks: List[str] = []
        matched_files: List[Dict[str, Any]] = []
        accessible_files = [
            f for f in STATE.get("files", [])
            if f.get("type") == "file" and not f.get("trashed") and not f.get("encrypted") and can_access(u, f)
        ]

        if target_file_id:
            target = next((f for f in accessible_files if f["id"] == target_file_id), None)
            if target:
                matched_files.append(target)
                try:
                    raw = _read_item_bytes(target).decode("utf-8", errors="ignore")
                    context_chunks.append(f"=== {target['name']} ===\n{raw[:4000]}")
                except Exception:
                    pass
        else:
            words = [w for w in re.findall(r"[a-zA-Z0-9áčďéěíňóřšťúůýžÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ]{3,}", low)]
            ai_idx = STATE.get("ai_index", {})
            scored = []
            for f in accessible_files:
                snip = (ai_idx.get(f["id"]) or {}).get("snippet") or f.get("inline_content") or ""
                hay = (f["name"] + " " + snip).lower()
                score = sum(3 if w in f["name"].lower() else 1 for w in words if w in hay)
                if score > 0 or not words:
                    scored.append((score, f, snip))
            scored.sort(key=lambda x: x[0], reverse=True)
            for sc, f, snip in scored[:4]:
                matched_files.append(f)
                context_chunks.append(f"=== {f['name']} ===\n{snip[:1500]}")

        for note in STATE.get("docs_notes", [])[:3]:
            context_chunks.append(f"=== Poznámka: {note.get('title', '')} ===\n{note.get('content', '')[:800]}")

        context_str = "\n\n".join(context_chunks)
        ai_answer = _call_llm(prompt, context_str, STATE)
        if not ai_answer:
            file_list = ", ".join(f["name"] for f in matched_files) or "žádné textové soubory"
            preview = context_chunks[0][:600] if context_chunks else "Ve VFS zatím není žádný indexovaný text."
            ai_answer = (
                f"🔍 Lokální RAG analýza (bez externího API klíče):\n"
                f"Nalezené relevantní soubory: {file_list}\n\n"
                f"Ukázka obsahu:\n{preview}\n\n"
                f"Tip: Zkus příkaz jako 'Vytvoř prezentaci o ...', 'Vytvoř web pro ...' nebo 'Vytvoř poznámku ...'."
            )

        action_link = {"label": f"Otevřít {matched_files[0]['name']} ↗", "url": f"/api/files/raw/{matched_files[0]['id']}"} if matched_files else None
        return {"ok": True, "reply": ai_answer, "provider": _detect_provider(STATE), "action_link": action_link}

    app.include_router(router)
