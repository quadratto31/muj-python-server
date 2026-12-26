import re
import html
import json
import uuid
from typing import Dict, Any
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse

BIO_ADMIN_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>VaultBio — Tvůj Linktree & Rezervační Kalendář (0 Kč)</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; font-family: 'Inter', sans-serif; background: #050811; color: #f8fafc; padding: 22px 18px 80px; }
    .mono { font-family: 'JetBrains Mono', monospace; }
    .wrap { max-width: 1140px; margin: 0 auto; }
    .top { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; margin-bottom: 18px; }
    .card { background: rgba(13,19,34,0.92); border: 1px solid rgba(255,255,255,0.1); border-radius: 18px; padding: 20px; margin-bottom: 16px; }
    .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
    @media (max-width: 900px) { .grid-2 { grid-template-columns: 1fr; } }
    .btn { display: inline-flex; align-items: center; justify-content: center; gap: 6px; padding: 9px 15px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.14); background: rgba(255,255,255,0.06); color: #fff; font-weight: 600; font-size: 13px; cursor: pointer; text-decoration: none; font-family: inherit; }
    .btn-primary { background: linear-gradient(135deg, #38bdf8, #6366f1); border: none; color: #fff; }
    .btn-ok { background: rgba(16,185,129,0.2); border-color: rgba(16,185,129,0.45); color: #34d399; }
    .btn-danger { background: rgba(239,68,68,0.16); border-color: rgba(239,68,68,0.4); color: #fca5a5; }
    .btn-sm { padding: 6px 10px; font-size: 12px; border-radius: 8px; }
    .pill { display: inline-block; padding: 3px 9px; border-radius: 99px; font-size: 11px; font-weight: 700; background: rgba(56,189,248,0.15); color: #38bdf8; }
    .pill-ok { background: rgba(16,185,129,0.16); color: #34d399; }
    .input, select, textarea { width: 100%; padding: 10px 12px; border-radius: 10px; background: #040711; border: 1px solid rgba(255,255,255,0.15); color: #fff; font-size: 13.5px; margin-bottom: 10px; outline: none; font-family: inherit; }
    .row-item { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; padding: 11px 13px; border-radius: 12px; background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08); margin-bottom: 8px; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="top">
      <div>
        <h1 style="margin:0; font-size:25px;">🔗 VaultBio — Bio Stránka & Rezervace</h1>
        <div style="color:#94a3b8; font-size:13px; margin-top:4px;">Vlastní odkaz do bia na Instagram/TikTok + online objednávání termínů bez poplatků</div>
      </div>
      <a class="btn btn-primary btn-sm" href="/">← Dashboard</a>
    </div>

    <div class="grid-2">
      <!-- PROFIL & VZHLED -->
      <div class="card" style="border-color:rgba(56,189,248,0.4);">
        <span class="pill">1. TVŮJ VEŘEJNÝ PROFIL (/u/...)</span>
        <h2 style="margin:10px 0 8px; font-size:18px;">Nastavení Bio stránky</h2>
        <form onsubmit="saveBio(event)">
          <label style="font-size:12px; color:#94a3b8;">Adresa (slug, např. petr nebo moje-studio):</label>
          <input class="input mono" id="b-slug" placeholder="napr. tom" required>
          <label style="font-size:12px; color:#94a3b8;">Zobrazované jméno / Název:</label>
          <input class="input" id="b-name" placeholder="Tomáš Novák — PC Servis & Cloud" required>
          <label style="font-size:12px; color:#94a3b8;">Krátké bio:</label>
          <textarea class="input" id="b-bio" rows="2" placeholder="Pomáhám firmám i lidem s IT a cloudem zdarma..."></textarea>
          <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px;">
            <div>
              <label style="font-size:12px; color:#94a3b8;">Barevné téma:</label>
              <select id="b-theme">
                <option value="cyan">🔵 Carbon Blue</option>
                <option value="emerald">🟢 Emerald Green</option>
                <option value="purple">🟣 Neon Purple</option>
                <option value="gold">🟡 Sunset Gold</option>
              </select>
            </div>
            <div>
              <label style="font-size:12px; color:#94a3b8;">Název služby pro rezervaci:</label>
              <input class="input" id="b-svc" value="Konzultace / Objednávka termínu">
            </div>
          </div>
          <label style="display:flex; align-items:center; gap:8px; font-size:13px; margin-bottom:12px; cursor:pointer;">
            <input type="checkbox" id="b-book" checked style="width:auto;"> 📅 Zapnout rezervační kalendář přímo na stránce
          </label>
          <button class="btn btn-primary" type="submit" style="width:100%;">💾 Uložit & Publikovat Bio</button>
        </form>
        <div id="bio-live-box" style="display:none; margin-top:12px; padding:12px; border-radius:12px; background:rgba(16,185,129,0.1); border:1px solid rgba(16,185,129,0.35);">
          <strong style="color:#34d399; font-size:12.5px;">✅ Tvoje Bio stránka je živě online:</strong><br>
          <a id="bio-live-url" href="#" target="_blank" class="mono" style="color:#fff; font-size:13.5px;"></a>
        </div>
      </div>

      <!-- PŘIDÁNÍ ODKAZŮ -->
      <div class="card">
        <span class="pill pill-ok">2. ODKAZY & TLAČÍTKA</span>
        <h2 style="margin:10px 0 8px; font-size:18px;">Přidat odkaz na stránku</h2>
        <form onsubmit="addLink(event)">
          <input class="input" id="l-label" placeholder="Text tlačítka (např. 🛒 Můj E-Shop, 📸 Instagram)" required>
          <input class="input" id="l-url" placeholder="Cíl (https://... nebo /s/muj-shop)" required>
          <button class="btn btn-primary" type="submit" style="width:100%;">➕ Přidat tlačítko</button>
        </form>
        <hr style="border:none; border-top:1px solid rgba(255,255,255,0.08); margin:16px 0;">
        <h3 style="margin:0 0 10px; font-size:15px;">Aktivní odkazy</h3>
        <div id="links-list"></div>
      </div>
    </div>

    <!-- PŘIJATÉ REZERVACE -->
    <div class="card">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
        <h2 style="margin:0; font-size:18px;">📅 Přijaté rezervace & Poptávky od lidí</h2>
        <button class="btn btn-sm" onclick="loadBioAdmin()">🔄 Obnovit</button>
      </div>
      <div id="bookings-list"></div>
    </div>
  </div>

  <script>
    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    let activeSlug = '';

    async function loadBioAdmin() {
      const r = await fetch('/api/bio/admin/overview');
      if (!r.ok) { location.href = '/'; return; }
      const d = await r.json();
      if (d.profile) {
        activeSlug = d.profile.slug;
        document.getElementById('b-slug').value = d.profile.slug || '';
        document.getElementById('b-name').value = d.profile.name || '';
        document.getElementById('b-bio').value = d.profile.bio || '';
        document.getElementById('b-theme').value = d.profile.theme || 'cyan';
        document.getElementById('b-svc').value = d.profile.booking_title || 'Konzultace / Objednávka termínu';
        document.getElementById('b-book').checked = Boolean(d.profile.booking_enabled);

        const u = location.origin + '/u/' + d.profile.slug;
        document.getElementById('bio-live-box').style.display = 'block';
        const lnk = document.getElementById('bio-live-url');
        lnk.href = u; lnk.textContent = u;
      }

      const links = d.links || [];
      document.getElementById('links-list').innerHTML = links.length ? links.map(l => `
        <div class="row-item">
          <div><strong>${esc(l.label)}</strong><div style="font-size:11.5px; color:#94a3b8;">${esc(l.url)} • Kliknutí: <strong>${l.clicks || 0}</strong></div></div>
          <button class="btn btn-sm btn-danger" onclick="delLink('${esc(l.id)}')">✕</button>
        </div>
      `).join('') : '<div style="color:#94a3b8;font-size:13px;">Zatím žádné odkazy.</div>';

      const bks = d.bookings || [];
      document.getElementById('bookings-list').innerHTML = bks.length ? bks.map(b => `
        <div class="row-item">
          <div>
            <span class="pill ${b.status==='confirmed'?'pill-ok':''}">${b.status==='confirmed'?'POTVRZENO':'NOVÁ POPTÁVKA'}</span>
            <strong style="margin-left:6px;">${esc(b.date)} v ${esc(b.time)}</strong> — ${esc(b.customer_name)} (${esc(b.customer_contact)})
            ${b.note ? `<div style="font-size:12px; color:#94a3b8; margin-top:4px;">Poznámka: ${esc(b.note)}</div>` : ''}
          </div>
          <div style="display:flex; gap:6px;">
            ${b.status==='confirmed' ? '' : `<button class="btn btn-sm btn-ok" onclick="confirmBooking('${esc(b.id)}')">✅ Potvrdit</button>`}
            <button class="btn btn-sm btn-danger" onclick="delBooking('${esc(b.id)}')">Smazat</button>
          </div>
        </div>
      `).join('') : '<div style="color:#94a3b8;font-size:13px;">Zatím žádné rezervace.</div>';
    }

    async function saveBio(e) {
      e.preventDefault();
      const r = await fetch('/api/bio/admin/save', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          slug: document.getElementById('b-slug').value.trim(),
          name: document.getElementById('b-name').value.trim(),
          bio: document.getElementById('b-bio').value.trim(),
          theme: document.getElementById('b-theme').value,
          booking_title: document.getElementById('b-svc').value.trim(),
          booking_enabled: document.getElementById('b-book').checked
        })
      });
      const d = await r.json();
      if (!r.ok) { alert(d.detail || 'Chyba uložení'); return; }
      loadBioAdmin();
    }

    async function addLink(e) {
      e.preventDefault();
      if (!activeSlug) { alert('Nejprve ulož svůj profil vlevo!'); return; }
      const r = await fetch('/api/bio/admin/links', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          slug: activeSlug,
          label: document.getElementById('l-label').value.trim(),
          url: document.getElementById('l-url').value.trim()
        })
      });
      const d = await r.json();
      if (!r.ok) { alert(d.detail || 'Neplatný odkaz'); return; }
      document.getElementById('l-label').value = '';
      document.getElementById('l-url').value = '';
      loadBioAdmin();
    }

    async function delLink(id) {
      await fetch('/api/bio/admin/links/' + encodeURIComponent(id), { method: 'DELETE' });
      loadBioAdmin();
    }
    async function confirmBooking(id) {
      await fetch('/api/bio/admin/bookings/' + encodeURIComponent(id) + '/confirm', { method: 'POST' });
      loadBioAdmin();
    }
    async function delBooking(id) {
      await fetch('/api/bio/admin/bookings/' + encodeURIComponent(id), { method: 'DELETE' });
      loadBioAdmin();
    }

    loadBioAdmin();
  </script>
</body>
</html>
"""

PUBLIC_BIO_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>__NAME__ — VaultBio</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap" rel="stylesheet">
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; font-family: 'Inter', sans-serif; background: #040711; color: #f8fafc; min-height: 100vh; display: flex; flex-direction: column; align-items: center; padding: 36px 16px 40px; }
    .glow { position: fixed; inset: 0; background: radial-gradient(circle at 50% 0%, __GLOW__, transparent 55%); pointer-events: none; z-index: 0; }
    .wrap { position: relative; z-index: 1; max-width: 520px; width: 100%; flex: 1; }
    .avatar { width: 84px; height: 84px; border-radius: 50%; margin: 0 auto 14px; display: grid; place-items: center; font-size: 34px; font-weight: 900; background: linear-gradient(135deg, __ACCENT__, #6366f1); color: #fff; box-shadow: 0 12px 30px rgba(0,0,0,0.45); }
    .link-btn { display: block; width: 100%; padding: 15px 18px; border-radius: 14px; border: 1px solid rgba(255,255,255,0.12); background: rgba(17,25,40,0.86); color: #fff; font-weight: 700; font-size: 15px; text-decoration: none; text-align: center; margin-bottom: 11px; transition: 0.16s; backdrop-filter: blur(12px); }
    .link-btn:hover { border-color: __ACCENT__; transform: translateY(-2px); background: rgba(255,255,255,0.09); }
    .card { background: rgba(13,19,34,0.9); border: 1px solid rgba(255,255,255,0.12); border-radius: 18px; padding: 20px; margin-top: 22px; }
    .input { width: 100%; padding: 11px 13px; border-radius: 10px; background: #040711; border: 1px solid rgba(255,255,255,0.16); color: #fff; font-size: 14px; margin-bottom: 10px; outline: none; font-family: inherit; }
    .btn-sub { width: 100%; padding: 12px; border-radius: 11px; border: none; background: linear-gradient(135deg, __ACCENT__, #6366f1); color: #fff; font-weight: 800; font-size: 14.5px; cursor: pointer; }
    .footer { position: relative; z-index: 1; margin-top: 32px; font-size: 12.5px; color: #94a3b8; text-align: center; }
  </style>
</head>
<body>
  <div class="glow"></div>
  <div class="wrap">
    <div style="text-align:center; margin-bottom:24px;">
      <div class="avatar">__INITIAL__</div>
      <h1 style="margin:0 0 6px; font-size:24px;">__NAME__</h1>
      <p style="margin:0; color:#94a3b8; font-size:14.5px;">__BIO__</p>
    </div>

    <div id="links-box">__LINKS_HTML__</div>

    <div class="card" style="display:__BOOK_DISP__;">
      <h3 style="margin:0 0 10px;">📅 __BOOK_TITLE__</h3>
      <form onsubmit="bookSlot(event)" id="book-form">
        <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px;">
          <input class="input" id="bk-date" type="date" required>
          <input class="input" id="bk-time" type="time" value="14:00" required>
        </div>
        <input class="input" id="bk-name" placeholder="Tvoje jméno" required>
        <input class="input" id="bk-contact" placeholder="E-mail nebo telefon" required>
        <input class="input" id="bk-note" placeholder="Poznámka (volitelné)">
        <button class="btn-sub" type="submit">⚡ Rezervovat termín</button>
      </form>
      <div id="bk-ok" style="display:none; color:#34d399; font-weight:700; text-align:center; padding:12px;">✅ Rezervace odeslána! Brzy se ozvu.</div>
    </div>
  </div>

  <footer class="footer">
    Vytvořeno zdarma na <strong>VaultBio</strong> — <a href="/welcome" style="color:__ACCENT__; font-weight:700; text-decoration:none;">Chceš vlastní Bio & Rezervace za 0 Kč? →</a>
  </footer>

  <script>
    const SLUG = __SLUG_JSON__;
    const dInp = document.getElementById('bk-date');
    if (dInp) dInp.valueAsDate = new Date();

    function trackClick(lid) {
      fetch('/api/bio/public/' + encodeURIComponent(SLUG) + '/click/' + encodeURIComponent(lid), { method: 'POST', keepalive: true }).catch(() => {});
    }

    async function bookSlot(e) {
      e.preventDefault();
      const r = await fetch('/api/bio/public/' + encodeURIComponent(SLUG) + '/book', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          date: document.getElementById('bk-date').value,
          time: document.getElementById('bk-time').value,
          customer_name: document.getElementById('bk-name').value.trim(),
          customer_contact: document.getElementById('bk-contact').value.trim(),
          note: document.getElementById('bk-note').value.trim()
        })
      });
      if (r.ok) {
        document.getElementById('book-form').style.display = 'none';
        document.getElementById('bk-ok').style.display = 'block';
      }
    }
  </script>
</body>
</html>
"""

THEME_COLORS = {
    "cyan": ("#38bdf8", "rgba(56,189,248,0.22)"),
    "emerald": ("#10b981", "rgba(16,185,129,0.22)"),
    "purple": ("#a855f7", "rgba(168,85,247,0.22)"),
    "gold": ("#f59e0b", "rgba(245,158,11,0.22)"),
}


def register_vaultbio(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    STATE_LOCK = ctx["STATE_LOCK"]
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    save_state = ctx["save_state"]
    now_iso = ctx["now_iso"]

    STATE.setdefault("bio_profiles", {})
    STATE.setdefault("bio_links", [])
    STATE.setdefault("bio_bookings", [])

    @router.get("/bio-admin", response_class=HTMLResponse)
    def bio_admin_page(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(BIO_ADMIN_HTML)

    @router.get("/u/{slug}", response_class=HTMLResponse)
    def bio_public_page(slug: str):
        clean = re.sub(r"[^a-z0-9-]", "", slug.lower())
        prof = STATE.get("bio_profiles", {}).get(clean)
        if not prof:
            return HTMLResponse("<h2 style='font-family:sans-serif;text-align:center;padding:50px;'>Bio profil nenalezen.</h2>", status_code=404)
        accent, glow = THEME_COLORS.get(prof.get("theme", "cyan"), THEME_COLORS["cyan"])
        links = [l for l in STATE.get("bio_links", []) if l.get("slug") == clean]
        links_html = "".join(
            f'<a class="link-btn" href="{html.escape(l["url"])}" target="_blank" onclick="trackClick(\'{html.escape(l["id"])}\')">{html.escape(l["label"])}</a>'
            for l in links
        )
        init_char = html.escape((prof.get("name") or "V")[0].upper())
        page = (
            PUBLIC_BIO_HTML
            .replace("__NAME__", html.escape(prof.get("name", "VaultBio")))
            .replace("__BIO__", html.escape(prof.get("bio", "")))
            .replace("__INITIAL__", init_char)
            .replace("__ACCENT__", accent)
            .replace("__GLOW__", glow)
            .replace("__LINKS_HTML__", links_html)
            .replace("__BOOK_DISP__", "block" if prof.get("booking_enabled") else "none")
            .replace("__BOOK_TITLE__", html.escape(prof.get("booking_title", "Rezervace")))
            .replace("__SLUG_JSON__", json.dumps(clean))
        )
        return HTMLResponse(page)

    @router.get("/api/bio/admin/overview")
    def bio_admin_overview(request: Request):
        u = require_user(request)
        uname = u["username"].lower()
        prof = next((p for p in STATE.get("bio_profiles", {}).values() if p.get("owner", "").lower() == uname), None)
        links = [l for l in STATE.get("bio_links", []) if prof and l.get("slug") == prof["slug"]]
        bookings = [b for b in STATE.get("bio_bookings", []) if prof and b.get("slug") == prof["slug"]]
        return {"ok": True, "profile": prof, "links": links, "bookings": bookings}

    @router.post("/api/bio/admin/save")
    async def bio_admin_save(request: Request):
        u = require_user(request)
        body = await request.json()
        slug = re.sub(r"[^a-z0-9-]", "", str(body.get("slug") or "").lower())[:36]
        name = str(body.get("name") or "").strip()[:80]
        if len(slug) < 2 or not name:
            raise HTTPException(status_code=400, detail="Zadej platný slug (min. 2 znaky) a jméno.")
        with STATE_LOCK:
            profs = STATE.setdefault("bio_profiles", {})
            existing = profs.get(slug)
            if existing and existing.get("owner", "").lower() != u["username"].lower() and u.get("role") not in ("admin", "superadmin"):
                raise HTTPException(status_code=409, detail="Tento odkaz /u/... už používá někdo jiný.")
            profs[slug] = {
                "slug": slug,
                "owner": u["username"],
                "name": name,
                "bio": str(body.get("bio") or "").strip()[:240],
                "theme": str(body.get("theme") or "cyan"),
                "booking_title": str(body.get("booking_title") or "Rezervace").strip()[:80],
                "booking_enabled": bool(body.get("booking_enabled", True)),
                "updated_at": now_iso(),
            }
        save_state(STATE, sync_hf=True)
        return {"ok": True, "slug": slug}

    @router.post("/api/bio/admin/links")
    async def bio_add_link(request: Request):
        u = require_user(request)
        body = await request.json()
        slug = re.sub(r"[^a-z0-9-]", "", str(body.get("slug") or "").lower())
        prof = STATE.get("bio_profiles", {}).get(slug)
        if not prof or prof.get("owner", "").lower() != u["username"].lower():
            raise HTTPException(status_code=403)
        url = str(body.get("url") or "").strip()
        if not (url.startswith("http://") or url.startswith("https://") or url.startswith("/")):
            raise HTTPException(status_code=400, detail="URL musí začínat http://, https:// nebo /")
        with STATE_LOCK:
            STATE.setdefault("bio_links", []).append({
                "id": f"lnk_{uuid.uuid4().hex[:8]}",
                "slug": slug,
                "owner": u["username"],
                "label": str(body.get("label") or "Odkaz").strip()[:60],
                "url": url[:300],
                "clicks": 0,
            })
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    @router.delete("/api/bio/admin/links/{lid}")
    def bio_del_link(lid: str, request: Request):
        u = require_user(request)
        with STATE_LOCK:
            STATE["bio_links"] = [l for l in STATE.get("bio_links", []) if not (l["id"] == lid and l.get("owner", "").lower() == u["username"].lower())]
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    @router.post("/api/bio/public/{slug}/click/{lid}")
    def bio_track_click(slug: str, lid: str):
        for l in STATE.get("bio_links", []):
            if l["id"] == lid and l.get("slug") == slug:
                l["clicks"] = int(l.get("clicks", 0)) + 1
                break
        return {"ok": True}

    @router.post("/api/bio/public/{slug}/book")
    async def bio_book_slot(slug: str, request: Request):
        clean = re.sub(r"[^a-z0-9-]", "", slug.lower())
        prof = STATE.get("bio_profiles", {}).get(clean)
        if not prof or not prof.get("booking_enabled"):
            raise HTTPException(status_code=404)
        body = await request.json()
        with STATE_LOCK:
            STATE.setdefault("bio_bookings", []).insert(0, {
                "id": f"bk_{uuid.uuid4().hex[:8]}",
                "slug": clean,
                "date": str(body.get("date") or "")[:12],
                "time": str(body.get("time") or "")[:8],
                "customer_name": str(body.get("customer_name") or "").strip()[:80],
                "customer_contact": str(body.get("customer_contact") or "").strip()[:100],
                "note": str(body.get("note") or "").strip()[:240],
                "status": "new",
                "created_at": now_iso(),
            })
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    @router.post("/api/bio/admin/bookings/{bid}/confirm")
    def bio_confirm_booking(bid: str, request: Request):
        u = require_user(request)
        with STATE_LOCK:
            bk = next((b for b in STATE.get("bio_bookings", []) if b["id"] == bid), None)
            if bk:
                prof = STATE.get("bio_profiles", {}).get(bk["slug"])
                if prof and prof.get("owner", "").lower() == u["username"].lower():
                    bk["status"] = "confirmed"
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    @router.delete("/api/bio/admin/bookings/{bid}")
    def bio_del_booking(bid: str, request: Request):
        u = require_user(request)
        with STATE_LOCK:
            STATE["bio_bookings"] = [b for b in STATE.get("bio_bookings", []) if b["id"] != bid]
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    app.include_router(router)
