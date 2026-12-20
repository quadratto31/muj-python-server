import re
import time
import html
import json
import uuid
from typing import Dict, Any, Optional, List
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

# Jednoduchá ochrana proti botům (max registrací z jedné IP za hodinu)
_REG_RATE_LIMIT: Dict[str, List[float]] = {}

ONBOARDING_STEPS = [
    {"id": "account", "title": "Vytvořit VaultGrid účet", "desc": "Základní krok splněn při startu", "bonus_mb": 512, "action": "auto"},
    {"id": "first_file", "title": "Nahrát první soubor nebo vytvořit složku", "desc": "Otevři VFS a ulož cokoliv do cloudu", "bonus_mb": 1024, "action": "/"},
    {"id": "try_feature", "title": "Otevřít OS Desktop, Moje PC nebo AI", "desc": "Vyzkoušej sílu modulů VaultGrid OS", "bonus_mb": 1024, "action": "/desktop"},
    {"id": "invite_one", "title": "Pozvat 1 přítele nebo připojit vlastní PC", "desc": "Sdílej pozvánku nebo stáhni Windows .EXE", "bonus_mb": 2560, "action": "/growth"},
]

WELCOME_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>__BRAND__ — Zruš 6 předplatných. Vše v jednom za 0 Kč.</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap" rel="stylesheet">
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; font-family: 'Inter', sans-serif; background: #040711; color: #f8fafc; overflow-x: hidden; }
    .bg-glow { position: fixed; inset: 0; background: radial-gradient(circle at 20% 10%, rgba(56,189,248,0.16), transparent 45%), radial-gradient(circle at 80% 70%, rgba(168,85,247,0.14), transparent 45%); pointer-events: none; z-index: 0; }
    .wrap { position: relative; z-index: 1; max-width: 1160px; margin: 0 auto; padding: 24px 20px 80px; }
    .nav { display: flex; justify-content: space-between; align-items: center; padding: 10px 0 36px; flex-wrap: wrap; gap: 12px; }
    .logo { font-size: 20px; font-weight: 900; display: flex; align-items: center; gap: 10px; }
    .pill { padding: 5px 12px; border-radius: 99px; font-size: 11.5px; font-weight: 700; background: rgba(56,189,248,0.14); color: #38bdf8; border: 1px solid rgba(56,189,248,0.35); display: inline-block; }
    .pill-ok { background: rgba(16,185,129,0.15); color: #34d399; border-color: rgba(16,185,129,0.35); }
    .btn { display: inline-flex; align-items: center; justify-content: center; gap: 8px; padding: 11px 20px; border-radius: 12px; font-weight: 700; font-size: 14px; cursor: pointer; text-decoration: none; border: 1px solid rgba(255,255,255,0.14); background: rgba(255,255,255,0.06); color: #fff; transition: 0.16s; }
    .btn:hover { background: rgba(255,255,255,0.12); transform: translateY(-1px); }
    .btn-primary { background: linear-gradient(135deg, #38bdf8, #6366f1); border: none; color: #fff; box-shadow: 0 10px 30px rgba(56,189,248,0.3); }
    .hero { text-align: center; max-width: 820px; margin: 0 auto 56px; }
    .hero h1 { font-size: clamp(32px, 5.5vw, 56px); font-weight: 900; line-height: 1.08; margin: 16px 0; letter-spacing: -0.02em; }
    .grad { background: linear-gradient(135deg, #38bdf8, #a855f7, #34d399); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
    .hero p { font-size: 17px; color: #94a3b8; line-height: 1.6; margin-bottom: 28px; }
    .ref-banner { background: linear-gradient(90deg, rgba(16,185,129,0.16), rgba(56,189,248,0.16)); border: 1px solid rgba(16,185,129,0.4); padding: 14px 18px; border-radius: 14px; margin: 0 auto 28px; max-width: 680px; display: __REF_DISPLAY__; font-size: 14px; }
    .grid-2 { display: grid; grid-template-columns: 1.15fr 0.85fr; gap: 24px; align-items: start; margin-bottom: 60px; }
    @media (max-width: 900px) { .grid-2 { grid-template-columns: 1fr; } }
    .card { background: rgba(13,19,34,0.86); border: 1px solid rgba(255,255,255,0.1); border-radius: 22px; padding: 26px; backdrop-filter: blur(18px); box-shadow: 0 24px 60px rgba(0,0,0,0.45); }
    .calc-item { display: flex; justify-content: space-between; align-items: center; padding: 11px 14px; border-radius: 12px; border: 1px solid rgba(255,255,255,0.08); background: rgba(255,255,255,0.03); margin-bottom: 8px; cursor: pointer; transition: 0.14s; }
    .calc-item.on { border-color: rgba(56,189,248,0.5); background: rgba(56,189,248,0.1); }
    .calc-total { margin-top: 16px; padding: 18px; border-radius: 16px; background: linear-gradient(135deg, rgba(239,68,68,0.12), rgba(56,189,248,0.12)); border: 1px solid rgba(255,255,255,0.12); display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; }
    .input { width: 100%; padding: 12px 14px; border-radius: 12px; background: #050914; border: 1px solid rgba(255,255,255,0.14); color: #fff; font-size: 14px; margin-bottom: 12px; outline: none; font-family: inherit; }
    .input:focus { border-color: #38bdf8; }
    .feat-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 14px; margin-bottom: 50px; }
    .feat { padding: 20px; border-radius: 18px; background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08); }
    .feat h3 { margin: 8px 0 6px; font-size: 16px; }
    .feat p { margin: 0; font-size: 13px; color: #94a3b8; line-height: 1.5; }
    table { width: 100%; border-collapse: collapse; font-size: 13.5px; }
    th, td { padding: 12px 10px; border-bottom: 1px solid rgba(255,255,255,0.08); text-align: left; }
    th { color: #94a3b8; font-size: 12px; text-transform: uppercase; }
  </style>
</head>
<body>
  <div class="bg-glow"></div>
  <div class="wrap">
    <nav class="nav">
      <div class="logo">⚡ __BRAND__ <span class="pill">TITAN BETA 0 Kč</span></div>
      <div style="display:flex; gap:10px;">
        <a class="btn" href="/">Přihlásit se</a>
        <a class="btn btn-primary" href="#start">Spustit Zdarma</a>
      </div>
    </nav>

    <div class="ref-banner">
      🎁 <strong>Pozvánka aktivována!</strong> Pozval tě uživatel <strong>@__REF_USER__</strong> — po registraci okamžitě získáš <strong>+2 GB Cloud Bonus zdarma</strong> navíc a odemkneš další gigabajty.
    </div>

    <section class="hero">
      <span class="pill pill-ok">100% ZDARMA BĚHEM BETY • ŽÁDNÁ KARTA NENÍ POTŘEBA</span>
      <h1>Zruš 6 předplatných.<br>Měj <span class="grad">všechno v jednom OS</span> za 0 Kč.</h1>
      <p>Proměň svůj starý počítač nebo prohlížeč v soukromý Google Drive (disk V:\), TeamViewer bez limitů, vlastní Netflix s kinem, Shopify e-shop bez provizí, videohovory i AI učitele.</p>
      <div style="display:flex; gap:12px; justify-content:center; flex-wrap:wrap;">
        <a class="btn btn-primary" href="#start">🚀 Vytvořit účet za 10 sekund</a>
        <a class="btn" href="/api/agent/download-exe">💻 Stáhnout Windows 11 .EXE</a>
      </div>
    </section>

    <div class="grid-2" id="start">
      <!-- KALKULAČKA ÚSPOR -->
      <div class="card">
        <span class="pill">KALKULAČKA ÚSPOR</span>
        <h2 style="margin:10px 0 6px;">Kolik teď vyhazuješ za předplatná?</h2>
        <p style="font-size:13.5px; color:#94a3b8; margin-top:0;">Zaškrtni služby, které platíš ty nebo tvoje firma. Uvidíš, kolik ročně ušetříš přechodem na VaultGrid OS:</p>

        <div id="calc-list"></div>

        <div class="calc-total">
          <div>
            <div style="font-size:12px; color:#94a3b8;">Dnes platíš zbytečně</div>
            <div style="font-size:28px; font-weight:900; color:#f87171;" id="calc-year">0 Kč / rok</div>
          </div>
          <div style="text-align:right;">
            <div style="font-size:12px; color:#94a3b8;">Ve VaultGrid OS</div>
            <div style="font-size:28px; font-weight:900; color:#34d399;">0 Kč</div>
          </div>
        </div>
      </div>

      <!-- OKAMŽITÁ REGISTRACE ZDARMA -->
      <div class="card" style="border-color: rgba(56,189,248,0.45);">
        <span class="pill pill-ok">OKAMŽITÝ START</span>
        <h2 style="margin:10px 0 6px;">Vstup do VaultGrid OS</h2>
        <p style="font-size:13px; color:#94a3b8; margin-top:0;">Účet funguje ihned pro Web, Mobil (`/pocket`), Smart TV (`/tv`), VR i Windows disk `V:\`.</p>

        <form onsubmit="registerFree(event)">
          <input class="input" id="reg-user" placeholder="Uživatelské jméno (např. petr99)" required minlength="3" maxlength="32">
          <input class="input" id="reg-name" placeholder="Zobrazované jméno (např. Petr Novák)">
          <input class="input" id="reg-email" type="email" placeholder="E-mail (pro obnovu a bonusy)" required>
          <input class="input" id="reg-pass" type="password" placeholder="Heslo (min. 6 znaků)" required minlength="6">
          <input type="hidden" id="reg-ref" value="__REF_USER__">
          <div id="reg-err" style="color:#f87171; font-size:12.5px; margin-bottom:10px; display:none;"></div>
          <button class="btn btn-primary" type="submit" style="width:100%; padding:13px;" id="reg-btn">⚡ Vytvořit účet a spustit OS</button>
        </form>
        <div style="margin-top:14px; font-size:12px; color:#94a3b8; text-align:center;">
          Už máš účet? <a href="/" style="color:#38bdf8; font-weight:600; text-decoration:none;">Přihlásit se tady →</a>
        </div>
      </div>
    </div>

    <div class="feat-grid">
      <div class="feat"><div style="font-size:26px;">💾</div><h3>Disk V:\ & VaultGrid Core</h3><p>Připoj vlastní PC jako neomezený cloud za 0 Kč/GB. Streamuj 4K filmy bez stahování na SSD.</p></div>
      <div class="feat"><div style="font-size:26px;">🖥️</div><h3>Moje PC (TeamViewer Killer)</h3><p>Ovládej své PC v prohlížeči bez 5minutového limitu, probouzej ho na dálku (WoL) a hraj hry.</p></div>
      <div class="feat"><div style="font-size:26px;">🛒</div><h3>E-Shop s 0% provizí</h3><p>Přetáhni produkty do složky a jedním klikem prodávej bez měsíčních poplatků Shopify.</p></div>
      <div class="feat"><div style="font-size:26px;">🥽</div><h3>VR OS & Smart TV Kino</h3><p>Ovládej 3D plochu rukama před webkamerou nebo si udělej synchronní kino s přáteli.</p></div>
    </div>

    <div class="card">
      <h2 style="margin:0 0 14px;">VaultGrid OS vs. Velké korporace</h2>
      <div style="overflow-x:auto;">
        <table>
          <thead><tr><th>Funkce</th><th>Velké firmy (ročně)</th><th>VaultGrid OS</th></tr></thead>
          <tbody>
            <tr><td>Cloud Disk & Zálohy</td><td>Google One / Dropbox (~3 000 Kč)</td><td><strong style="color:#34d399;">0 Kč (Cloud + vlastní Core NAS)</strong></td></tr>
            <tr><td>Vzdálená plocha PC</td><td>TeamViewer (~8 400 Kč)</td><td><strong style="color:#34d399;">0 Kč bez časového limitu</strong></td></tr>
            <tr><td>Vlastní E-Shop</td><td>Shopify / Shoptet (~10 800 Kč)</td><td><strong style="color:#34d399;">0 Kč (0 % provize)</strong></td></tr>
            <tr><td>AI Učitel & Prezentace</td><td>ChatGPT Plus (~6 000 Kč)</td><td><strong style="color:#34d399;">0 Kč (Astra Kamera + Genie + GPU)</strong></td></tr>
            <tr><td>Videohovory & Kino</td><td>Zoom / Discord Nitro (~3 600 Kč)</td><td><strong style="color:#34d399;">0 Kč (Meet + Watch Party + VR)</strong></td></tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>

  <script>
    const SERVICES = [
      { id: 'gdrive', name: 'Google One / iCloud+ (2 TB)', price: 250, on: true },
      { id: 'tv', name: 'TeamViewer / AnyDesk licence', price: 700, on: true },
      { id: 'shop', name: 'Shopify / Shoptet E-Shop', price: 900, on: false },
      { id: 'ai', name: 'ChatGPT Plus / Copilot AI', price: 500, on: true },
      { id: 'nflx', name: 'Netflix / Streaming + Nitro', price: 350, on: true },
      { id: 'cf', name: 'Synology NAS hardware (rozpočteno)', price: 450, on: false }
    ];

    function renderCalc() {
      const box = document.getElementById('calc-list');
      let monthly = 0;
      box.innerHTML = SERVICES.map((s, i) => {
        if (s.on) monthly += s.price;
        return `<div class="calc-item ${s.on ? 'on' : ''}" onclick="toggleSvc(${i})">
          <span>${s.on ? '☑️' : '⬜'} <strong>${s.name}</strong></span>
          <span style="color:${s.on ? '#38bdf8' : '#64748b'}; font-weight:700;">${s.price} Kč / měs</span>
        </div>`;
      }).join('');
      document.getElementById('calc-year').textContent = (monthly * 12).toLocaleString('cs-CZ') + ' Kč / rok';
    }
    window.toggleSvc = function(i) { SERVICES[i].on = !SERVICES[i].on; renderCalc(); };
    renderCalc();

    async function registerFree(e) {
      e.preventDefault();
      const btn = document.getElementById('reg-btn');
      const err = document.getElementById('reg-err');
      err.style.display = 'none';
      btn.disabled = true;
      btn.textContent = 'Zakládám tvůj VaultGrid účet...';
      try {
        const res = await fetch('/api/growth/register', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({
            username: document.getElementById('reg-user').value.trim(),
            display_name: document.getElementById('reg-name').value.trim(),
            email: document.getElementById('reg-email').value.trim(),
            password: document.getElementById('reg-pass').value,
            ref: document.getElementById('reg-ref').value.trim()
          })
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || 'Registrace selhala');
        window.location.href = '/';
      } catch (ex) {
        err.textContent = ex.message;
        err.style.display = 'block';
        btn.disabled = false;
        btn.textContent = '⚡ Vytvořit účet a spustit OS';
      }
    }
  </script>
</body>
</html>
"""

GROWTH_PAGE_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Pozvánky & Bonusy — VaultGrid OS</title>
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; font-family: -apple-system, BlinkMacSystemFont, 'Inter', sans-serif; background: #050811; color: #f8fafc; padding: 26px 20px; }
    .wrap { max-width: 960px; margin: 0 auto; }
    .card { background: rgba(13,19,34,0.9); border: 1px solid rgba(255,255,255,0.1); border-radius: 18px; padding: 22px; margin-bottom: 18px; }
    .btn { display: inline-flex; align-items: center; gap: 8px; padding: 10px 16px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.14); background: rgba(255,255,255,0.06); color: #fff; font-weight: 600; font-size: 13.5px; cursor: pointer; text-decoration: none; }
    .btn-primary { background: linear-gradient(135deg, #38bdf8, #6366f1); border: none; }
    .pill { padding: 4px 10px; border-radius: 99px; font-size: 11.5px; font-weight: 700; background: rgba(56,189,248,0.15); color: #38bdf8; }
    .step { display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 14px; border-radius: 12px; border: 1px solid rgba(255,255,255,0.08); background: rgba(255,255,255,0.025); margin-bottom: 8px; flex-wrap: wrap; }
    .step.done { border-color: rgba(16,185,129,0.4); background: rgba(16,185,129,0.08); }
    .mono { font-family: monospace; }
    .input { width: 100%; padding: 11px 14px; border-radius: 10px; background: #040711; border: 1px solid rgba(255,255,255,0.16); color: #38bdf8; font-size: 14px; }
  </style>
</head>
<body>
  <div class="wrap">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:20px; flex-wrap:wrap; gap:10px;">
      <div>
        <h1 style="margin:0; font-size:26px;">🏆 Pozvánky, Bonusy & Titan Founder</h1>
        <div style="color:#94a3b8; font-size:13.5px; margin-top:4px;">Získej až +50 GB Cloud Pool zdarma navždy + doživotní odznak Titan Founder.</div>
      </div>
      <a class="btn" href="/">← Zpět do VaultGrid OS</a>
    </div>

    <div class="card" style="border-color:rgba(56,189,248,0.4);">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;">
        <div>
          <span class="pill" id="g-badge">⚡ NAČÍTÁNÍ...</span>
          <h2 style="margin:10px 0 4px;">Pozvi přátele = +5 GB pro oba!</h2>
          <p style="margin:0; color:#94a3b8; font-size:13.5px;">Za každého kamaráda, který si zdarma založí účet přes tvůj odkaz, dostaneš +5 GB navíc (až do +50 GB). Při 3 pozváních získáš status <strong>Titan Founder</strong>.</p>
        </div>
        <div style="text-align:right;">
          <div style="font-size:12px; color:#94a3b8;">Pozváno přátel</div>
          <div style="font-size:32px; font-weight:900; color:#38bdf8;" id="g-refs">0</div>
        </div>
      </div>
      <div style="display:flex; gap:10px; margin-top:16px; flex-wrap:wrap;">
        <input class="input mono" id="g-link" readonly style="flex:1; min-width:240px;">
        <button class="btn btn-primary" onclick="copyInvite()">📋 Zkopírovat odkaz</button>
        <a class="btn" id="g-wa" target="_blank">💬 Sdílet na WhatsApp</a>
      </div>
      <div id="g-msg" style="margin-top:8px; font-size:12.5px; color:#34d399; display:none;">Odkaz zkopírován do schránky!</div>
    </div>

    <div class="card">
      <h2 style="margin:0 0 12px;">🚀 30sekundový Onboarding — Odemkni +5 GB ihned</h2>
      <div id="g-steps"></div>
    </div>
  </div>

  <script>
    function esc(s) { return String(s||'').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    async function loadGrowth() {
      const r = await fetch('/api/growth/status');
      if (!r.ok) { location.href = '/'; return; }
      const d = await r.json();
      document.getElementById('g-badge').textContent = d.is_founder ? '🏆 TITAN FOUNDER' : '⚡ TITAN MEMBER';
      document.getElementById('g-refs').textContent = d.referrals_count + ' (+' + (d.bonus_gb || 0).toFixed(1) + ' GB)';
      document.getElementById('g-link').value = d.invite_url;
      document.getElementById('g-wa').href = 'https://wa.me/?text=' + encodeURIComponent('Zruš předplatná! Vyzkoušej VaultGrid OS zdarma (disk, TeamViewer, kino i AI v jednom) a získej +2 GB bonus přes můj odkaz: ' + d.invite_url);

      document.getElementById('g-steps').innerHTML = (d.steps || []).map(st => `
        <div class="step ${st.done ? 'done' : ''}">
          <div>
            <strong>${st.done ? '✅' : '⭕'} ${esc(st.title)}</strong>
            <div style="font-size:12.5px; color:#94a3b8;">${esc(st.desc)} (+${(st.bonus_mb/1024).toFixed(1)} GB)</div>
          </div>
          <div>
            ${st.done ? '<span class="pill" style="color:#34d399;">SPLNĚNO</span>' : `<button class="btn btn-primary" onclick="claimStep('${esc(st.id)}', '${esc(st.action)}')">Splnit & Odemknout</button>`}
          </div>
        </div>
      `).join('');
    }
    window.copyInvite = function() {
      const inp = document.getElementById('g-link');
      inp.select();
      navigator.clipboard.writeText(inp.value);
      const m = document.getElementById('g-msg');
      m.style.display = 'block';
      setTimeout(() => m.style.display = 'none', 2500);
    };
    window.claimStep = async function(id, action) {
      await fetch('/api/growth/complete-step', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ step_id: id })
      });
      await loadGrowth();
      if (action && action.startsWith('/') && action !== '/growth') {
        window.open(action, '_blank');
      }
    };
    loadGrowth();
  </script>
</body>
</html>
"""


def _get_client_ip(request: Request) -> str:
    xff = request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
    return xff or (request.client.host if request.client else "unknown")


def register_growth_viral(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    STATE_LOCK = ctx["STATE_LOCK"]
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    save_state = ctx["save_state"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]

    STATE.setdefault("growth_referrals", {})
    STATE.setdefault("growth_onboarding", {})

    def _compute_user_growth(username: str, origin: str) -> Dict[str, Any]:
        uname = username.lower()
        refs = [r for r in STATE.get("growth_referrals", {}).get(uname, [])]
        done_steps = set(STATE.get("growth_onboarding", {}).get(uname, ["account"]))

        # Automatická detekce nahraného souboru uživatele / vlastní složky
        if len(STATE.get("files", [])) > 5:
            done_steps.add("first_file")
        if len(refs) >= 1:
            done_steps.add("invite_one")

        steps_out = []
        bonus_mb = 0
        for s in ONBOARDING_STEPS:
            is_done = s["id"] in done_steps
            if is_done:
                bonus_mb += s["bonus_mb"]
            steps_out.append({**s, "done": is_done})

        ref_bonus_mb = min(51200, len(refs) * 5120)
        extra_mb = int(STATE.get("user_quotas_mb", {}).get(uname, 0))
        total_bonus_mb = max(extra_mb, bonus_mb + ref_bonus_mb)
        is_founder = len(refs) >= 3 or len(done_steps) >= len(ONBOARDING_STEPS)

        base_origin = (origin or ctx.get("PUBLIC_URL") or "https://vault-grid.onrender.com").rstrip("/")
        return {
            "username": username,
            "invite_url": f"{base_origin}/r/{username}",
            "referrals_count": len(refs),
            "referrals": refs,
            "bonus_mb": total_bonus_mb,
            "bonus_gb": round(total_bonus_mb / 1024, 2),
            "completed_count": sum(1 for x in steps_out if x["done"]),
            "total_steps": len(ONBOARDING_STEPS),
            "is_founder": is_founder,
            "steps": steps_out,
        }

    @router.get("/welcome", response_class=HTMLResponse)
    def welcome_page(request: Request, ref: str = ""):
        import main as _m
        ref_clean = re.sub(r"[^a-zA-Z0-9._-]", "", (ref or request.cookies.get("vg_ref") or "").strip())
        brand = getattr(_m, "DEFAULT_INSTANCE_NAME", "VaultGrid OS")
        page = (
            WELCOME_HTML
            .replace("__BRAND__", html.escape(STATE.get("config", {}).get("instance_name", brand)))
            .replace("__REF_USER__", html.escape(ref_clean))
            .replace("__REF_DISPLAY__", "block" if ref_clean else "none")
        )
        return HTMLResponse(page)

    @router.get("/r/{ref_code}")
    @router.get("/invite/{ref_code}")
    def referral_redirect(ref_code: str):
        clean_ref = re.sub(r"[^a-zA-Z0-9._-]", "", ref_code.strip())[:32]
        resp = RedirectResponse(url=f"/welcome?ref={clean_ref}", status_code=302)
        if clean_ref:
            resp.set_cookie("vg_ref", clean_ref, max_age=86400 * 14, samesite="lax")
        return resp

    @router.post("/api/growth/register")
    async def growth_register_api(request: Request):
        import main as _m
        ip = _get_client_ip(request)
        now = time.time()
        with STATE_LOCK:
            recent = [t for t in _REG_RATE_LIMIT.get(ip, []) if now - t < 3600]
            if len(recent) >= 6:
                raise HTTPException(status_code=429, detail="Příliš mnoho registrací z této IP. Zkus to za hodinu.")
            recent.append(now)
            _REG_RATE_LIMIT[ip] = recent

        body = await request.json()
        uname = str(body.get("username") or "").strip()
        dname = str(body.get("display_name") or uname).strip()
        email = str(body.get("email") or "").strip()
        pw = str(body.get("password") or "")
        ref = re.sub(r"[^a-zA-Z0-9._-]", "", str(body.get("ref") or request.cookies.get("vg_ref") or "").strip()).lower()

        if not re.match(r"^[a-zA-Z0-9._-]{3,32}$", uname):
            raise HTTPException(status_code=400, detail="Jméno smí obsahovat jen písmena, čísla, tečku a podtržítko (3–32 znaků).")
        if uname.lower() in ("admin", "root", "superadmin", "system", "administrator"):
            raise HTTPException(status_code=400, detail="Toto uživatelské jméno je rezervováno systémem.")
        if len(pw) < 6:
            raise HTTPException(status_code=400, detail="Heslo musí mít alespoň 6 znaků.")

        existing = _m.sb_list_users()
        if any(u["username"].lower() == uname.lower() or (email and u.get("email", "").lower() == email.lower()) for u in existing):
            raise HTTPException(status_code=409, detail="Uživatel nebo e-mail už v tomto uzlu existuje.")

        # Vždy striktně bezpečná role 'member'
        _m.sb_create_user(username=uname, display_name=dname, password=pw, role="member", email=email)

        with STATE_LOCK:
            STATE.setdefault("growth_onboarding", {})[uname.lower()] = ["account"]
            if ref and ref != uname.lower() and any(u["username"].lower() == ref for u in existing):
                STATE.setdefault("growth_referrals", {}).setdefault(ref, [])
                if uname.lower() not in STATE["growth_referrals"][ref]:
                    STATE["growth_referrals"][ref].append(uname.lower())
                    STATE.setdefault("user_quotas_mb", {})[ref] = int(STATE["user_quotas_mb"].get(ref, 0)) + 5120
                    STATE["user_quotas_mb"][uname.lower()] = int(STATE["user_quotas_mb"].get(uname.lower(), 0)) + 2048

        add_audit(uname, "GROWTH_SIGNUP", "INFO", f"Registrace přes /welcome (ref={ref or 'direct'})")
        save_state(STATE, sync_hf=True)

        resp = JSONResponse({"ok": True, "username": uname})
        resp.set_cookie("vg_session", _m.sign_session(uname, "member"), httponly=True, samesite="lax", max_age=86400 * 7)
        return resp

    @router.get("/growth", response_class=HTMLResponse)
    def growth_portal(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/welcome", status_code=302)
        return HTMLResponse(GROWTH_PAGE_HTML)

    @router.get("/api/growth/status")
    def growth_status_api(request: Request):
        u = require_user(request)
        origin = str(request.base_url).rstrip("/")
        return _compute_user_growth(u["username"], origin)

    @router.post("/api/growth/complete-step")
    async def growth_complete_step_api(request: Request):
        u = require_user(request)
        step_id = str((await request.json()).get("step_id") or "").strip()
        if not any(s["id"] == step_id for s in ONBOARDING_STEPS):
            raise HTTPException(status_code=400, detail="Neznámý krok onboardingu.")
        uname = u["username"].lower()
        with STATE_LOCK:
            steps = STATE.setdefault("growth_onboarding", {}).setdefault(uname, ["account"])
            if step_id not in steps:
                steps.append(step_id)
        save_state(STATE, sync_hf=True)
        return _compute_user_growth(u["username"], str(request.base_url).rstrip("/"))

    app.include_router(router)
