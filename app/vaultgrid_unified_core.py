```python
import json
import html
import traceback
from typing import Dict, Any
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

from app.os_v6_styles import OS_V6_CSS
from app.os_v6_apps_core import APPS_CORE_HTML, APPS_CORE_JS
from app.os_v6_apps_media import APPS_MEDIA_HTML, APPS_MEDIA_JS
from app.os_v6_shell import HORIZON_SHELL_HTML


LANDING_MARKETING_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>__INSTANCE__ — Soukromý Cloud, 4K Rodinné Kino & Vzdálené PC</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@500;600&display=swap" rel="stylesheet">
  <style>
    :root {
      --bg:#05070C; --card:#0D121E; --card-2:#12192A; --border:rgba(255,255,255,0.09);
      --border-hi:rgba(255,255,255,0.18); --text:#F8FAFC; --muted:#94A3B8; --dim:#64748B;
      --cyan:#38BDF8; --indigo:#6366F1; --amber:#E5A00D; --ok:#22C55E;
      --spring:cubic-bezier(0.22,1,0.36,1);
    }
    * { box-sizing:border-box; }
    html { scroll-behavior:smooth; }
    body {
      margin:0; font-family:'Inter',system-ui,sans-serif; background:var(--bg); color:var(--text);
      -webkit-font-smoothing:antialiased; overflow-x:hidden;
    }
    .mono { font-family:'JetBrains Mono',monospace; font-variant-numeric:tabular-nums; }
    .ambient {
      position:fixed; inset:0; z-index:0; pointer-events:none;
      background:
        radial-gradient(60vw 45vw at 15% 5%, rgba(56,189,248,0.14), transparent 62%),
        radial-gradient(50vw 42vw at 85% 15%, rgba(229,160,13,0.11), transparent 60%),
        radial-gradient(55vw 45vw at 50% 90%, rgba(99,102,241,0.12), transparent 64%);
    }
    .grid-bg {
      position:fixed; inset:0; z-index:0; pointer-events:none; opacity:0.12;
      background-image: linear-gradient(var(--border) 1px, transparent 1px), linear-gradient(90deg, var(--border) 1px, transparent 1px);
      background-size:48px 48px;
      mask-image:radial-gradient(circle at 50% 25%, black 30%, transparent 85%);
    }
    .wrap { position:relative; z-index:1; max-width:1220px; margin:0 auto; padding:0 22px; }

    /* NAVBAR */
    .nav {
      position:sticky; top:0; z-index:80;
      background:rgba(5,7,12,0.8); backdrop-filter:blur(22px);
      border-bottom:1px solid var(--border);
    }
    .nav-in {
      max-width:1220px; margin:0 auto; padding:14px 22px;
      display:flex; align-items:center; justify-content:space-between; gap:16px;
    }
    .brand { display:flex; align-items:center; gap:10px; font-weight:900; font-size:17px; letter-spacing:-0.02em; text-decoration:none; color:#fff; }
    .brand-logo {
      width:36px; height:36px; border-radius:10px;
      background:linear-gradient(135deg, var(--cyan), var(--indigo));
      display:grid; place-items:center; box-shadow:0 8px 22px rgba(56,189,248,0.28);
    }
    .nav-links { display:flex; gap:22px; align-items:center; }
    .nav-links a { color:var(--muted); text-decoration:none; font-size:13.5px; font-weight:600; transition:0.16s; }
    .nav-links a:hover { color:#fff; }
    @media (max-width:860px) { .nav-links { display:none; } }

    .btn {
      display:inline-flex; align-items:center; justify-content:center; gap:8px;
      padding:10px 18px; border-radius:11px; border:1px solid var(--border-hi);
      background:rgba(255,255,255,0.06); color:#fff; font-weight:700; font-size:13.5px;
      cursor:pointer; text-decoration:none; transition:0.2s var(--spring);
    }
    .btn:hover { background:rgba(255,255,255,0.12); transform:translateY(-1px); }
    .btn-pri { background:linear-gradient(135deg,var(--cyan),var(--indigo)); border:none; box-shadow:0 10px 28px rgba(56,189,248,0.28); }
    .btn-amber { background:linear-gradient(135deg,var(--amber),#F97316); color:#090B10; border:none; font-weight:800; box-shadow:0 10px 28px rgba(229,160,13,0.25); }
    .pill {
      display:inline-flex; align-items:center; gap:7px; padding:5px 12px; border-radius:99px;
      background:rgba(56,189,248,0.12); border:1px solid rgba(56,189,248,0.34);
      color:var(--cyan); font-size:11.5px; font-weight:800; letter-spacing:0.04em;
    }

    /* HERO */
    .hero { padding:64px 0 42px; text-align:center; }
    .hero h1 {
      margin:18px auto 14px; max-width:880px;
      font-size:clamp(34px, 5.2vw, 62px); font-weight:900; letter-spacing:-0.035em; line-height:1.05;
    }
    .hero h1 span {
      background:linear-gradient(135deg, #F8FAFC 15%, var(--cyan) 60%, var(--amber) 100%);
      -webkit-background-clip:text; -webkit-text-fill-color:transparent;
    }
    .hero p { margin:0 auto 28px; max-width:670px; font-size:17px; color:var(--muted); line-height:1.6; }
    .hero-cta { display:flex; justify-content:center; gap:12px; flex-wrap:wrap; margin-bottom:44px; }

    /* INTERACTIVE PRODUCT SHOWCASE */
    .showcase {
      border-radius:26px; background:rgba(13,18,30,0.9); border:1px solid var(--border-hi);
      box-shadow:0 36px 90px rgba(0,0,0,0.78); overflow:hidden; text-align:left; margin-bottom:72px;
    }
    .sc-bar {
      display:flex; justify-content:space-between; align-items:center; padding:12px 18px;
      background:rgba(255,255,255,0.03); border-bottom:1px solid var(--border); flex-wrap:wrap; gap:10px;
    }
    .sc-tabs { display:flex; gap:6px; flex-wrap:wrap; }
    .sc-tab {
      padding:7px 13px; border-radius:9px; border:1px solid transparent; background:transparent;
      color:var(--muted); font-size:12.5px; font-weight:700; cursor:pointer;
    }
    .sc-tab.active { background:rgba(56,189,248,0.15); border-color:rgba(56,189,248,0.4); color:var(--cyan); }
    .sc-body { padding:28px; display:grid; grid-template-columns:1.1fr 1fr; gap:26px; align-items:center; }
    @media (max-width:860px) { .sc-body { grid-template-columns:1fr; } }
    .sc-mock {
      border-radius:18px; background:#070A12; border:1px solid var(--border); padding:18px; min-height:240px;
    }

    /* BENTO GRID */
    .sec-hd { text-align:center; margin-bottom:34px; }
    .sec-hd h2 { margin:8px 0 10px; font-size:clamp(26px,3.6vw,40px); font-weight:900; letter-spacing:-0.025em; }
    .sec-hd p { margin:0 auto; max-width:620px; color:var(--muted); font-size:15px; line-height:1.6; }

    .bento { display:grid; grid-template-columns:repeat(3, 1fr); gap:16px; margin-bottom:76px; }
    @media (max-width:960px) { .bento { grid-template-columns:1fr 1fr; } }
    @media (max-width:640px) { .bento { grid-template-columns:1fr; } }
    .b-card {
      padding:24px; border-radius:22px; background:var(--card); border:1px solid var(--border);
      transition:transform 0.22s var(--spring), border-color 0.2s;
    }
    .b-card:hover { transform:translateY(-4px); border-color:var(--border-hi); }
    .b-ico {
      width:44px; height:44px; border-radius:12px; display:grid; place-items:center; margin-bottom:14px;
    }
    .b-card h3 { margin:0 0 8px; font-size:17px; font-weight:800; }
    .b-card p { margin:0; font-size:13.5px; color:var(--muted); line-height:1.58; }

    /* CALCULATOR */
    .calc-box {
      border-radius:24px; padding:30px; background:linear-gradient(135deg, rgba(16,24,42,0.95), rgba(10,14,24,0.98));
      border:1px solid var(--border-hi); margin-bottom:76px;
      display:grid; grid-template-columns:1.2fr 1fr; gap:26px; align-items:center;
    }
    @media (max-width:860px) { .calc-box { grid-template-columns:1fr; } }
    .calc-chk {
      display:flex; justify-content:space-between; align-items:center; padding:10px 14px;
      border-radius:12px; background:rgba(255,255,255,0.04); border:1px solid var(--border);
      margin-bottom:8px; cursor:pointer; font-size:13.5px;
    }

    /* PRICING / FAMILY LICENSES */
    .pricing { display:grid; grid-template-columns:repeat(4, 1fr); gap:15px; margin-bottom:76px; }
    @media (max-width:1020px) { .pricing { grid-template-columns:1fr 1fr; } }
    @media (max-width:600px) { .pricing { grid-template-columns:1fr; } }
    .p-card {
      padding:24px; border-radius:22px; background:var(--card); border:1px solid var(--border);
      display:flex; flex-direction:column; justify-content:space-between; gap:18px;
    }
    .p-card.pop { border-color:var(--amber); background:linear-gradient(180deg, rgba(229,160,13,0.09), var(--card) 55%); }
    .p-price { font-size:28px; font-weight:900; margin:6px 0; }
    .p-ul { list-style:none; padding:0; margin:0; font-size:13px; color:var(--muted); display:flex; flex-direction:column; gap:8px; }

    /* FAQ */
    .faq { max-width:820px; margin:0 auto 76px; display:flex; flex-direction:column; gap:10px; }
    .faq-item { border-radius:16px; background:var(--card); border:1px solid var(--border); overflow:hidden; }
    .faq-q { width:100%; padding:16px 20px; background:none; border:none; color:#fff; font-weight:700; font-size:14.5px; text-align:left; cursor:pointer; display:flex; justify-content:space-between; align-items:center; }
    .faq-a { padding:0 20px 16px; color:var(--muted); font-size:13.5px; line-height:1.6; display:none; }
    .faq-item.open .faq-a { display:block; }

    /* AUTH MODAL */
    .m-bg { position:fixed; inset:0; z-index:200; background:rgba(2,4,10,0.84); backdrop-filter:blur(14px); display:none; place-items:center; padding:16px; }
    .m-bg.open { display:grid; }
    .m-box { width:min(410px,94vw); padding:30px; border-radius:24px; background:var(--card); border:1px solid var(--border-hi); box-shadow:0 30px 80px rgba(0,0,0,0.8); }
    .inp { width:100%; padding:12px 14px; border-radius:11px; background:#04060b; border:1px solid var(--border-hi); color:#fff; font-size:13.5px; margin-bottom:11px; outline:none; }
    .inp:focus { border-color:var(--cyan); }
    .err { display:none; padding:9px 12px; border-radius:10px; background:rgba(239,68,68,0.15); border:1px solid rgba(239,68,68,0.35); color:#FCA5A5; font-size:12.5px; margin-bottom:11px; text-align:center; }
  </style>
</head>
<body>
  <div class="ambient"></div>
  <div class="grid-bg"></div>

  <header class="nav">
    <div class="nav-in">
      <a class="brand" href="/">
        <div class="brand-logo">
          <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="#fff" stroke-width="2.4"><path d="M12 2L3 7v10l9 5 9-5V7l-9-5z"/><path d="M3 7l9 5 9-5"/><path d="M12 22V12"/></svg>
        </div>
        <span>__INSTANCE__</span>
      </a>
      <nav class="nav-links">
        <a href="#funkce">Funkce</a>
        <a href="#rodina">Rodina & Děti</a>
        <a href="#kalkulacka">Úspora</a>
        <a href="#licence">Licence</a>
        <a href="#faq">FAQ</a>
      </nav>
      <div style="display:flex; gap:9px;">
        <button class="btn" onclick="openAuth('login')">Přihlásit se</button>
        <button class="btn btn-pri" onclick="openAuth('register')">Vytvořit účet</button>
      </div>
    </div>
  </header>

  <main class="wrap">
    <!-- HERO -->
    <section class="hero">
      <span class="pill">SOUKROMÝ CLOUD • 4K RODINNÉ KINO • P2P VZDÁLENÉ PC</span>
      <h1>Jeden vlastní systém pro <span>celou rodinu i tvoji práci</span>.</h1>
      <p>
        Zálohuj rodinné fotky, sleduj 4K filmy a seriály s titulky na TV ovladači, chraň děti PINem a večerkou, a ovládej své PC na dálku s nulovou latencí — na vlastním serveru bez cizích očí.
      </p>
      <div class="hero-cta">
        <button class="btn btn-amber" style="padding:13px 26px; font-size:15px;" onclick="openAuth('register')">Spustit VaultGrid zdarma</button>
        <button class="btn" style="padding:13px 24px; font-size:15px;" onclick="openAuth('login')">Přihlásit se k uzlu (__NODE_ID__)</button>
      </div>

      <!-- INTERAKTIVNÍ NÁHLED PRODUKTŮ -->
      <div class="showcase">
        <div class="sc-bar">
          <div class="sc-tabs">
            <button class="sc-tab active" onclick="showPreview(0, this)">VaultMedia 4K & TV</button>
            <button class="sc-tab" onclick="showPreview(1, this)">Rodina, PIN & Děti</button>
            <button class="sc-tab" onclick="showPreview(2, this)">VaultDrive 4MB Delta</button>
            <button class="sc-tab" onclick="showPreview(3, this)">WebRTC P2P Desktop</button>
          </div>
          <span class="mono" style="font-size:11.5px; color:var(--ok);">● NODE __NODE_ID__ ONLINE</span>
        </div>
        <div class="sc-body" id="sc-body"></div>
      </div>
    </section>

    <!-- BENTO FUNKCE -->
    <section id="funkce">
      <div class="sec-hd">
        <span class="pill">KOMPLETNÍ EKOSYSTÉM</span>
        <h2>Nahradí pět drahých předplatných jedním systémem</h2>
        <p>Všechny služby sdílí jednotné soubory, zabezpečení a rodinné účty — bez přepisování dat mezi cizími cloudy.</p>
      </div>

      <div class="bento">
        <div class="b-card">
          <div class="b-ico" style="background:rgba(229,160,13,0.16); color:var(--amber);">
            <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2.2"><polygon points="6 3 20 12 6 21 6 3"/></svg>
          </div>
          <h3>VaultMedia 4K Kino & Hi-Fi</h3>
          <p>Automatické třídění filmů a řad seriálů, TMDB plakáty, vícejazyčné titulky s posunem času, 10pásmový ekvalizér a plné ovládání TV dálkovým ovladačem.</p>
        </div>
        <div class="b-card" id="rodina">
          <div class="b-ico" style="background:rgba(34,197,94,0.16); color:var(--ok);">
            <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/></svg>
          </div>
          <h3>Rodinné účty, PIN & Večerka</h3>
          <p>Vytvoř profily pro rodiče i děti. Nastav PIN zámky, věkové limity (0+ až 18+), večerní zámek i denní limit sledování. Nahrávání do kina má jen rodič v Media Studiu.</p>
        </div>
        <div class="b-card">
          <div class="b-ico" style="background:rgba(56,189,248,0.16); color:var(--cyan);">
            <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2.2"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/></svg>
          </div>
          <h3>VaultDrive VFS & 4MB Delta</h3>
          <p>Dual-Pane správce souborů, streamovaný ZIP export složek, virtuální disk V:\ ve Windows a chytré sdílecí odkazy s heslem a expirací.</p>
        </div>
        <div class="b-card">
          <div class="b-ico" style="background:rgba(99,102,241,0.16); color:#818CF8;">
            <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2.2"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
          </div>
          <h3>WebRTC P2P Vzdálené PC</h3>
          <p>Ovládej své domácí nebo pracovní Windows 11 v 60 FPS přímo z prohlížeče, probuď ho přes Wake-on-LAN a přetáhni soubory rovnou na plochu.</p>
        </div>
        <div class="b-card">
          <div class="b-ico" style="background:rgba(239,68,68,0.16); color:#F87171;">
            <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
          </div>
          <h3>Zero-Knowledge & Canary Shield</h3>
          <p>Šifrování hesel i souborů přímo v prohlížeči (AES-256-GCM) a neměnné WORM časové snímky s ochranou proti ransomwaru.</p>
        </div>
        <div class="b-card">
          <div class="b-ico" style="background:rgba(168,85,247,0.16); color:#C084FC;">
            <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10"/></svg>
          </div>
          <h3>VaultDrop & Edge Tunely</h3>
          <p>Přijímej velké soubory od klientů přes vlastní upload portál a vystavuj domácí služby na zabezpečenou HTTPS URL bez veřejné IP.</p>
        </div>
      </div>
    </section>

    <!-- KALKULAČKA ÚSPOR -->
    <section id="kalkulacka">
      <div class="calc-box">
        <div>
          <span class="pill" style="margin-bottom:10px;">SPOČÍTEJ SI ÚSPORU</span>
          <h2 style="margin:0 0 10px; font-size:28px; font-weight:900;">Kolik dnes platíš cizím cloudům?</h2>
          <p style="margin:0 0 18px; color:var(--muted); font-size:14px;">Zaškrtni služby, které doma nebo ve firmě platíš, a podívej se na roční úsporu s vlastním VaultGridem.</p>
          <label class="calc-chk"><span>Cloudové úložiště (Google One / Dropbox 2 TB)</span><input type="checkbox" class="c-item" value="250" checked onchange="recalc()"><strong>250 Kč/měs</strong></label>
          <label class="calc-chk"><span>Rodinné streamování videa 4K</span><input type="checkbox" class="c-item" value="319" checked onchange="recalc()"><strong>319 Kč/měs</strong></label>
          <label class="calc-chk"><span>Vzdálená plocha PC (TeamViewer / AnyDesk)</span><input type="checkbox" class="c-item" value="490" checked onchange="recalc()"><strong>490 Kč/měs</strong></label>
          <label class="calc-chk"><span>Správce hesel pro rodinu + Tunelování</span><input type="checkbox" class="c-item" value="180" checked onchange="recalc()"><strong>180 Kč/měs</strong></label>
        </div>
        <div style="padding:26px; border-radius:20px; background:rgba(5,7,12,0.85); border:1px solid var(--border); text-align:center;">
          <div style="font-size:12px; color:var(--muted); text-transform:uppercase; font-weight:800;">Současné roční výdaje</div>
          <div class="mono" id="calc-yr" style="font-size:40px; font-weight:900; color:var(--amber); margin:8px 0;">14 868 Kč</div>
          <div style="font-size:13px; color:var(--ok); font-weight:700; margin-bottom:18px;">S VaultGridem Rodina Start: úspora až 100 %</div>
          <button class="btn btn-amber" style="width:100%;" onclick="openAuth('register')">Přejít na vlastní cloud</button>
        </div>
      </div>
    </section>

    <!-- LICENCE A TARIFY -->
    <section id="licence">
      <div class="sec-hd">
        <span class="pill">RODINNÉ & FIREMNÍ LICENCE</span>
        <h2>Vyber si licenci pro svou rodinu nebo server</h2>
        <p>Jednoduché licencování s jasným počtem profilů, rodičovskou kontrolou a bez poplatků za jednotlivé funkce.</p>
      </div>
      <div class="pricing">
        <div class="p-card">
          <div>
            <span class="pill">START</span>
            <h3>Rodina Start</h3>
            <div class="p-price">0 Kč</div>
            <ul class="p-ul">
              <li>✓ Až 4 rodinné profily</li>
              <li>✓ PIN zámky & Dětský režim</li>
              <li>✓ VaultMedia Kino & Hi-Fi</li>
              <li>✓ 50 GB úložiště v ceně</li>
            </ul>
          </div>
          <button class="btn" onclick="openAuth('register')">Začít zdarma</button>
        </div>
        <div class="p-card pop">
          <div>
            <span class="pill" style="color:var(--amber); border-color:rgba(229,160,13,0.4); background:rgba(229,160,13,0.14);">NEJOBLÍBENĚJŠÍ</span>
            <h3>Rodina Plus</h3>
            <div class="p-price">199 Kč <span style="font-size:13px;color:var(--muted);">/měs</span></div>
            <ul class="p-ul">
              <li>✓ Až 8 rodinných profilů</li>
              <li>✓ Večerka, denní limity & Media Studio</li>
              <li>✓ 500 GB + 4MB Delta Sync</li>
              <li>✓ TV dálkový ovladač & P2P PC</li>
            </ul>
          </div>
          <button class="btn btn-amber" onclick="openAuth('register')">Zvolit Rodina Plus</button>
        </div>
        <div class="p-card">
          <div>
            <span class="pill">PRO 4K</span>
            <h3>Rodina Pro 4K</h3>
            <div class="p-price">399 Kč <span style="font-size:13px;color:var(--muted);">/měs</span></div>
            <ul class="p-ul">
              <li>✓ Až 15 profilů</li>
              <li>✓ 2 TB úložiště + WORM zálohy</li>
              <li>✓ Neomezené HTTPS Edge Tunely</li>
              <li>✓ Prioritní TMDB & VaultDrop</li>
            </ul>
          </div>
          <button class="btn btn-pri" onclick="openAuth('register')">Zvolit Pro 4K</button>
        </div>
        <div class="p-card">
          <div>
            <span class="pill">SERVER</span>
            <h3>Titan Self-Hosted</h3>
            <div class="p-price">Vlastní HW</div>
            <ul class="p-ul">
              <li>✓ Až 100 profilů na tvém stroji</li>
              <li>✓ Neomezené disky (10 TB+)</li>
              <li>✓ Docker + Caddy Auto-HTTPS</li>
              <li>✓ Plná flotila uzlů</li>
            </ul>
          </div>
          <button class="btn" onclick="openAuth('login')">Správa serveru</button>
        </div>
      </div>
    </section>

    <!-- FAQ -->
    <section id="faq">
      <div class="sec-hd">
        <h2>Časté otázky</h2>
      </div>
      <div class="faq">
        <div class="faq-item open">
          <button class="faq-q" onclick="this.parentElement.classList.toggle('open')">Jak funguje oddělení rodičů a dětí? <span>+</span></button>
          <div class="faq-a">Hlavní rodič vytvoří profily v sekci Rodina (/family). Každý rodičovský profil má svůj PIN, takže dítě se do něj nemůže přepnout. Dětský profil vidí jen filmy a pohádky do nastaveného věkového limitu (např. 6+), nevidí administraci ani nahrávání a po nastavené večerce se automaticky uzamkne.</div>
        </div>
        <div class="faq-item">
          <button class="faq-q" onclick="this.parentElement.classList.toggle('open')">Kdo může nahrávat filmy a spravovat Media Server? <span>+</span></button>
          <div class="faq-a">Nahrávání, úprava plakátů, nastavení věkových limitů a správa titulků jsou oddělené na samostatné stránce Media Studio (/media/studio). Přístup tam má výhradně hlavní rodič nebo člen, kterému rodič povolí oprávnění nahrávat média.</div>
        </div>
        <div class="faq-item">
          <button class="faq-q" onclick="this.parentElement.classList.toggle('open')">Funguje VaultMedia na televizi s dálkovým ovladačem? <span>+</span></button>
          <div class="faq-a">Ano! Rozhraní profilů i samotný VaultMedia Server podporují plnou navigaci šipkami na ovladači (D-Pad), tlačítko OK/Enter, Zpět i hardwarová multimediální tlačítka a vlastní 10-Foot TV režim se zvětšeným obrazem.</div>
        </div>
      </div>
    </section>
  </main>

  <footer style="border-top:1px solid var(--border); padding:26px 22px; text-align:center; color:var(--dim); font-size:12.5px;">
    __INSTANCE__ • Soukromá cloudová a mediální platforma VaultGrid • Uzel <span class="mono">__NODE_ID__</span>
  </footer>

  <!-- LOGIN / REGISTRACE MODÁL -->
  <div class="m-bg" id="auth-bg" onclick="if(event.target===this)closeAuth()">
    <div class="m-box">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:16px;">
        <h2 style="margin:0; font-size:20px; font-weight:900;" id="auth-title">Přihlášení</h2>
        <button class="btn" style="padding:5px 10px;" onclick="closeAuth()">✕</button>
      </div>
      <div class="err" id="auth-err">Chyba</div>

      <form id="f-login" onsubmit="doLogin(event)">
        <input class="inp" id="l-u" placeholder="Uživatelské jméno nebo e-mail" autocomplete="username" required>
        <input class="inp" id="l-p" type="password" placeholder="Heslo" autocomplete="current-password" required>
        <button class="btn btn-pri" style="width:100%;" id="l-btn" type="submit">Vstoupit do VaultGrid</button>
        <div style="text-align:center; margin-top:14px; font-size:12.5px; color:var(--muted);">
          Nemáš ještě účet? <a href="#" style="color:var(--cyan); font-weight:700;" onclick="openAuth('register');return false;">Vytvořit rodinný účet</a>
        </div>
      </form>

      <form id="f-reg" style="display:none;" onsubmit="doRegister(event)">
        <input class="inp" id="r-name" placeholder="Jméno (např. Rodina Novákových)" required>
        <input class="inp" id="r-u" placeholder="Uživatelské jméno (bez mezer)" required>
        <input class="inp" id="r-email" type="email" placeholder="E-mail" required>
        <input class="inp" id="r-p" type="password" placeholder="Heslo (min. 6 znaků)" minlength="6" required>
        <button class="btn btn-amber" style="width:100%;" id="r-btn" type="submit">Vytvořit účet a spustit</button>
        <div style="text-align:center; margin-top:14px; font-size:12.5px; color:var(--muted);">
          Už máš účet? <a href="#" style="color:var(--cyan); font-weight:700;" onclick="openAuth('login');return false;">Přihlásit se</a>
        </div>
      </form>
    </div>
  </div>

  <script>
    const PREVIEWS = [
      {
        badge:'VAULTMEDIA 4K & TV', title:'Domácí kino nové generace s podporou TV ovladače',
        desc:'Automaticky rozpozná filmy i řady seriálů, stáhne české popisy a plakáty z TMDB, připojí titulky a nabídne vlastní 4K přehrávač s přeskakováním intra i Hi-Fi ekvalizérem.',
        points:['Navigace šipkami TV ovladače (10-Foot UI)','Automatické série S01E01 + odpočet dalšího dílu','Synchronizace titulků a časovač vypnutí'],
        mock:'<div style="display:flex;justify-content:space-between;margin-bottom:12px;"><strong style="color:#E5A00D;">VaultMedia • TV Režim</strong><span class="mono" style="font-size:11px;color:#22C55E;">4K HDR • CZ TIT</span></div><div style="display:grid;grid-template-columns:repeat(3,1fr);gap:10px;"><div style="aspect-ratio:2/3;border-radius:10px;background:linear-gradient(150deg,#1d2b45,#0b101b);border:2px solid #E5A00D;padding:10px;display:flex;align-items:flex-end;"><strong>Duna 2</strong></div><div style="aspect-ratio:2/3;border-radius:10px;background:linear-gradient(150deg,#2d1d3b,#0b101b);border:1px solid rgba(255,255,255,0.1);padding:10px;display:flex;align-items:flex-end;"><strong>Série S02</strong></div><div style="aspect-ratio:2/3;border-radius:10px;background:linear-gradient(150deg,#16322b,#0b101b);border:1px solid rgba(255,255,255,0.1);padding:10px;display:flex;align-items:flex-end;"><strong>Hi-Fi FLAC</strong></div></div>'
      },
      {
        badge:'RODINA & DĚTSKÁ KONTROLA', title:'Oddělené profily s PINy, věkovými limity a večerkou',
        desc:'Hlavní rodič spravuje celou rodinu z jednoho místa. Děti mají bezpečný režim pouze pro pohádky, zatímco rodiče nahrávají média přes vyhrazené Media Studio.',
        points:['PIN zámek před vstupem do rodičovského účtu','Věkové filtry 0+ / 6+ / 12+ / 15+ / 18+','Automatický zámek podle večerky (např. 21:00–07:00)'],
        mock:'<div style="display:flex;gap:12px;justify-content:center;padding:24px 0;"><div style="text-align:center;"><div style="width:62px;height:62px;border-radius:16px;background:linear-gradient(135deg,#38BDF8,#2563EB);display:grid;place-items:center;font-weight:900;font-size:22px;margin:0 auto 8px;">R</div><strong>Rodič</strong><div style="font-size:11px;color:#E5A00D;">PIN • Admin</div></div><div style="text-align:center;"><div style="width:62px;height:62px;border-radius:16px;background:linear-gradient(135deg,#22C55E,#059669);display:grid;place-items:center;font-weight:900;font-size:22px;margin:0 auto 8px;">E</div><strong>Ema (6+)</strong><div style="font-size:11px;color:#22C55E;">Dětský režim</div></div><div style="text-align:center;"><div style="width:62px;height:62px;border-radius:16px;background:linear-gradient(135deg,#A855F7,#6366F1);display:grid;place-items:center;font-weight:900;font-size:22px;margin:0 auto 8px;">T</div><strong>Teen (12+)</strong><div style="font-size:11px;color:#94A3B8;">Limit 120m</div></div></div>'
      },
      {
        badge:'VAULTDRIVE VFS 5.0', title:'Dual-Pane soubory, ZIP export a 4MB Delta Engine',
        desc:'Nahrávej 50GB videa po 4MB blocích bez pádu prohlížeče, sdílej soubory s heslem a expirací nebo připoj virtuální disk V:\\ přímo do Windows 11.',
        points:['Přesouvání mezi dvěma panely na 1 klik','Veřejný VaultDrop upload portál pro známé','WORM ochrana proti ransomwaru'],
        mock:'<div class="mono" style="font-size:12px;line-height:1.8;color:#94A3B8;"><div style="color:#38BDF8;">/Filmy & Seriály (4MB Delta)</div><div>├── Duna.2024.4K.mkv ............ <span style="color:#22C55E;">18.4 GB</span></div><div>├── Pohádky/ .................... <span style="color:#22C55E;">ZIP Ready</span></div><div>└── Faktury.vgenc ............... <span style="color:#E5A00D;">AES-256</span></div></div>'
      },
      {
        badge:'VAULTREMOTE P2P', title:'Vzdálená plocha 60 FPS přímo v prohlížeči',
        desc:'Spojení proudí napřímo (P2P WebRTC) mezi počítačem a telefonem nebo notebookem. Probudíš vypnuté PC přes Wake-on-LAN a přetáhneš na něj soubory.',
        points:['Přímé P2P spojení s minimální latencí','Privacy Curtain — zhasne monitor doma','Edge HTTPS tunely pro domácí služby'],
        mock:'<div class="mono" style="font-size:12px;padding:12px;background:#03050A;border-radius:12px;border:1px solid rgba(56,189,248,0.3);"><div style="color:#22C55E;">● P2P WebRTC CONNECTED</div><div style="margin-top:8px;">FPS: 60 • RTT: 11 ms • Token: 14.2 Mbps</div><div style="color:#94A3B8;margin-top:6px;">Wake-on-LAN: READY | Tunnel: /t/home-nas</div></div>'
      }
    ];

    function showPreview(i, btn) {
      document.querySelectorAll('.sc-tab').forEach(b => b.classList.remove('active'));
      if (btn) btn.classList.add('active');
      const p = PREVIEWS[i];
      document.getElementById('sc-body').innerHTML = `
        <div>
          <span class="pill" style="margin-bottom:10px;">${p.badge}</span>
          <h3 style="margin:0 0 10px;font-size:23px;font-weight:900;">${p.title}</h3>
          <p style="margin:0 0 14px;color:var(--muted);line-height:1.6;">${p.desc}</p>
          <ul style="margin:0;padding-left:18px;color:#cbd5e1;font-size:13.5px;line-height:1.8;">${p.points.map(x=>`<li>${x}</li>`).join('')}</ul>
        </div>
        <div class="sc-mock">${p.mock}</div>
      `;
    }
    showPreview(0);

    function recalc() {
      let sum = 0;
      document.querySelectorAll('.c-item:checked').forEach(c => sum += Number(c.value || 0));
      document.getElementById('calc-yr').textContent = (sum * 12).toLocaleString('cs-CZ') + ' Kč';
    }
    recalc();

    function openAuth(mode) {
      document.getElementById('auth-err').style.display = 'none';
      document.getElementById('f-login').style.display = mode === 'login' ? 'block' : 'none';
      document.getElementById('f-reg').style.display = mode === 'register' ? 'block' : 'none';
      document.getElementById('auth-title').textContent = mode === 'login' ? 'Přihlášení k VaultGrid' : 'Vytvořit rodinný účet';
      document.getElementById('auth-bg').classList.add('open');
    }
    function closeAuth() { document.getElementById('auth-bg').classList.remove('open'); }

    async function doLogin(e) {
      e.preventDefault();
      const err = document.getElementById('auth-err'), btn = document.getElementById('l-btn');
      err.style.display = 'none'; btn.disabled = true; btn.textContent = 'Přihlašuji...';
      try {
        const r = await fetch('/api/auth/login', {
          method:'POST', headers:{'Content-Type':'application/json'},
          body:JSON.stringify({ username:document.getElementById('l-u').value, password:document.getElementById('l-p').value })
        });
        if (r.ok) location.href = '/profiles';
        else { err.textContent = 'Neplatné jméno nebo heslo'; err.style.display = 'block'; btn.disabled = false; btn.textContent = 'Vstoupit do VaultGrid'; }
      } catch (ex) { err.textContent = 'Chyba spojení'; err.style.display = 'block'; btn.disabled = false; btn.textContent = 'Vstoupit do VaultGrid'; }
    }

    async function doRegister(e) {
      e.preventDefault();
      const err = document.getElementById('auth-err'), btn = document.getElementById('r-btn');
      err.style.display = 'none'; btn.disabled = true; btn.textContent = 'Zakládám účet...';
      try {
        const r = await fetch('/api/auth/register', {
          method:'POST', headers:{'Content-Type':'application/json'},
          body:JSON.stringify({
            display_name: document.getElementById('r-name').value,
            username: document.getElementById('r-u').value,
            email: document.getElementById('r-email').value,
            password: document.getElementById('r-p').value
          })
        });
        const d = await r.json().catch(()=>({}));
        if (r.ok) location.href = '/profiles';
        else { err.textContent = d.detail || 'Registrace se nezdařila'; err.style.display = 'block'; btn.disabled = false; btn.textContent = 'Vytvořit účet a spustit'; }
      } catch (ex) { err.textContent = 'Chyba spojení'; err.style.display = 'block'; btn.disabled = false; btn.textContent = 'Vytvořit účet a spustit'; }
    }
  </script>
</body>
</html>
"""


BEDTIME_LOCK_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Časový zámek — VaultGrid Rodina</title>
  <style>
    body { margin:0; min-height:100vh; display:grid; place-items:center; background:#05070C; color:#F8FAFC; font-family:Inter,system-ui,sans-serif; padding:24px; }
    .card { width:min(450px,94vw); padding:32px; border-radius:24px; background:#0D121E; border:1px solid rgba(255,255,255,0.12); text-align:center; }
    .btn { display:inline-block; padding:12px 20px; border-radius:11px; background:linear-gradient(135deg,#38BDF8,#6366F1); color:#fff; font-weight:800; text-decoration:none; margin-top:16px; }
  </style>
</head>
<body>
  <div class="card">
    <div style="font-size:11px; font-weight:800; color:#F59E0B; letter-spacing:0.08em;">RODIČOVSKÁ KONTROLA</div>
    <h2 style="margin:10px 0 8px;">__TITLE__</h2>
    <p style="color:#94A3B8; font-size:14px; line-height:1.6;">__REASON__</p>
    <a class="btn" href="/profiles">Přepnout na profil Rodiče (PIN)</a>
  </div>
</body>
</html>
"""


def register_vaultgrid_unified_core(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    current_user = ctx["current_user"]

    import main as _m

    def _safe_bootstrap(user, request=None):
        can_access = getattr(_m, "can_access_item", lambda usr, it: True)
        uname = str(user.get("username") or "").lower()
        tokens = []
        for t in STATE.get("api_tokens", []):
            if not isinstance(t, dict):
                continue
            tok = str(t.get("token") or "")
            masked = (tok[:10] + "..." + tok[-4:]) if len(tok) > 14 else "****"
            tokens.append({
                "id": t.get("id", "tok_x"),
                "label": t.get("label") or t.get("name") or "Token",
                "masked": masked,
                "created_at": t.get("created_at", _m.now_iso()),
            })
        user_prefs = STATE.get("v6_prefs", {}).get(uname, {})
        safe_user = {k: v for k, v in user.items() if k not in ("password_hash", "totp_secret")}
        if user_prefs.get("theme"):
            safe_user["theme"] = user_prefs["theme"]

        active_profile = None
        if request is not None and hasattr(app.state, "get_active_profile"):
            try:
                active_profile = app.state.get_active_profile(request, user)
            except Exception:
                active_profile = None

        return {
            "config": STATE.get("config", {}),
            "user": safe_user,
            "active_profile": active_profile,
            "prefs": user_prefs,
            "v6_favorites": STATE.get("v6_favorites", {}).get(uname, []),
            "supabase_connected": bool(_m.supabase),
            "hf_connected": bool(_m.hf_api),
            "hf_repo": _m.HF_STORAGE_POOL[0] if _m.HF_STORAGE_POOL else "local",
            "storage_used_bytes": sum(int(f.get("size_bytes", 0)) for f in STATE.get("files", []) if f.get("type") == "file" and not f.get("trashed")),
            "plans": _m.PLANS,
            "files": [f for f in STATE.get("files", []) if can_access(user, f)],
            "storage_pools": [{k: v for k, v in p.items() if k != "token"} for p in STATE.get("storage_pools", [])],
            "users": [{k: v for k, v in usr.items() if k != "password_hash"} for usr in _m.sb_list_users()],
            "audit_logs": STATE.get("audit_logs", [])[:40],
            "fleet_nodes": STATE.get("fleet_nodes", {}),
            "api_tokens": tokens,
        }

    _m.build_bootstrap = _safe_bootstrap

    @router.post("/api/auth/register")
    async def api_public_register(request: Request):
        body = await request.json()
        uname = str(body.get("username") or "").strip().lower()
        disp = str(body.get("display_name") or uname).strip()[:60]
        email = str(body.get("email") or "").strip()
        pw = str(body.get("password") or "")
        if len(uname) < 3 or not uname.replace("_", "").replace("-", "").isalnum():
            raise HTTPException(status_code=400, detail="Uživatelské jméno musí mít min. 3 znaky (písmena/čísla).")
        if len(pw) < 6:
            raise HTTPException(status_code=400, detail="Heslo musí mít alespoň 6 znaků.")
        if any(u["username"].lower() == uname for u in _m.sb_list_users()):
            raise HTTPException(status_code=409, detail="Toto uživatelské jméno je již obsazené.")

        created = _m.sb_create_user(uname, disp, pw, role="member", email=email)
        _m.add_audit(uname, "REGISTER", "INFO", "Nová registrace rodinného účtu")
        resp = JSONResponse({"ok": True, "username": uname})
        resp.set_cookie("vg_session", _m.sign_session(created["username"], created["role"]), httponly=True, samesite="lax", max_age=86400 * 7)
        return resp

    def _render_marketing_page() -> HTMLResponse:
        def_name = getattr(_m, "DEFAULT_INSTANCE_NAME", "VaultGrid Cloud")
        nid = getattr(_m, "NODE_ID", "master")
        page = (
            LANDING_MARKETING_HTML
            .replace("__INSTANCE__", html.escape(STATE.get("config", {}).get("instance_name", def_name)))
            .replace("__NODE_ID__", html.escape(nid))
        )
        return HTMLResponse(page)

    app.router.routes[:] = [
        r for r in app.router.routes
        if not (getattr(r, "path", None) in ("/", "/welcome") and "GET" in (getattr(r, "methods", set()) or set()))
    ]

    @app.get("/welcome", response_class=HTMLResponse)
    def vaultgrid_welcome():
        return _render_marketing_page()

    @app.get("/", response_class=HTMLResponse)
    def vaultgrid_suite_index(request: Request):
        try:
            is_master = getattr(_m, "IS_MASTER_NODE", True)
            if not is_master and not STATE.get("config", {}).get("setup_completed", False):
                return RedirectResponse(url="/setup", status_code=302)

            user = current_user(request)
            if not user:
                return _render_marketing_page()

            boot = _safe_bootstrap(user, request)
            prof = boot.get("active_profile")
            if prof and not prof.get("can_manage_family"):
                if prof.get("bedtime_locked"):
                    return HTMLResponse(
                        BEDTIME_LOCK_HTML
                        .replace("__TITLE__", f"Večerka pro profil {html.escape(prof['name'])}")
                        .replace("__REASON__", html.escape(prof.get("bedtime_reason") or "Přístup je podle nastavení rodičů dočasně uzamčen."))
                    )
                if prof.get("limit_reached"):
                    return HTMLResponse(
                        BEDTIME_LOCK_HTML
                        .replace("__TITLE__", f"Denní limit vyčerpán ({html.escape(prof['name'])})")
                        .replace("__REASON__", "Dnešní povolený čas vypršel. Odemknout jej může rodič.")
                    )

            def_name = getattr(_m, "DEFAULT_INSTANCE_NAME", "VaultGrid Cloud")
            nid = getattr(_m, "NODE_ID", "master")
            safe_json = getattr(_m, "safe_json_for_html", lambda x: json.dumps(x, default=str))
            active_theme = boot["user"].get("theme") or STATE.get("config", {}).get("theme", "obsidian")

            page = (
                HORIZON_SHELL_HTML
                .replace("__THEME__", html.escape(active_theme))
                .replace("__INSTANCE__", html.escape(STATE.get("config", {}).get("instance_name", def_name)))
                .replace("__NODE_ID__", html.escape(nid))
                .replace("__OS_V6_CSS__", OS_V6_CSS)
                .replace("__APPS_CORE_HTML__", APPS_CORE_HTML)
                .replace("__APPS_MEDIA_HTML__", APPS_MEDIA_HTML)
                .replace("__APPS_CORE_JS__", APPS_CORE_JS)
                .replace("__APPS_MEDIA_JS__", APPS_MEDIA_JS)
                .replace("__BOOTSTRAP_JSON__", safe_json(boot))
            )
            return HTMLResponse(page)
        except Exception:
            trace = traceback.format_exc()
            return HTMLResponse(
                f"<pre style='color:#ef4444;background:#05070C;padding:30px;font-family:monospace;font-size:13px;'><h1>500 VaultGrid Core</h1>{html.escape(trace)}</pre>",
                status_code=500,
            )

    app.include_router(router)
```

---

### 2. Kompletní aktualizovaný soubor `app/os_v6_shell.py` (přidán Profil v Topbaru, Rodina/Licence/Media Studio a hlídání oprávnění)

```python
from typing import Dict, Any

HORIZON_SHELL_HTML = r"""<!DOCTYPE html>
<html lang="cs" data-theme="__THEME__">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link rel="manifest" href="/manifest.json">
  <title>__INSTANCE__ — VaultGrid Suite</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
  <style>
    __OS_V6_CSS__
  </style>
</head>
<body onclick="closeAllPopups(event)">
  <div class="hx-ambient"></div>
  <div class="hx-grid-bg"></div>

  <div class="hx-os">
    <!-- LEVÝ STUDIO DOCK (S KONTROLOU RODINNÝCH OPRÁVNĚNÍ) -->
    <aside class="hx-dock">
      <div class="hx-dock-grp">
        <div class="hx-logo" onclick="openApp('hub')" title="__INSTANCE__">
          <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2L3 7v10l9 5 9-5V7l-9-5z"/><path d="M3 7l9 5 9-5"/><path d="M12 22V12"/></svg>
        </div>
        <button class="hx-dock-btn active" id="dk-hub" data-tip="VaultHub Přehled & Statistiky" onclick="openApp('hub')"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><rect x="3" y="3" width="7" height="9" rx="2"/><rect x="14" y="3" width="7" height="5" rx="2"/><rect x="14" y="12" width="7" height="9" rx="2"/><rect x="3" y="16" width="7" height="5" rx="2"/></svg></button>
        <button class="hx-dock-btn" id="dk-allapps" data-tip="VaultGrid Suite (Služby)" onclick="openApp('allapps')"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><circle cx="6" cy="6" r="2.2"/><circle cx="12" cy="6" r="2.2"/><circle cx="18" cy="6" r="2.2"/><circle cx="6" cy="12" r="2.2"/><circle cx="12" cy="12" r="2.2"/><circle cx="18" cy="12" r="2.2"/><circle cx="6" cy="18" r="2.2"/><circle cx="12" cy="18" r="2.2"/><circle cx="18" cy="18" r="2.2"/></svg></button>
        <button class="hx-dock-btn" id="dk-vfs" data-tip="VaultDrive VFS 5.0" onclick="openApp('vfs')"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></svg></button>
        <button class="hx-dock-btn" id="dk-notes" data-tip="VaultNotes Wiki" onclick="openApp('notes')"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="8" y1="13" x2="16" y2="13"/><line x1="8" y1="17" x2="13" y2="17"/></svg></button>
        <button class="hx-dock-btn" id="dk-kanban" data-tip="VaultBoard Úkoly" onclick="openApp('kanban')"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><rect x="3" y="4" width="18" height="16" rx="2"/><line x1="9" y1="4" x2="9" y2="20"/><line x1="15" y1="4" x2="15" y2="20"/></svg></button>
        <button class="hx-dock-btn" id="dk-calendar" data-tip="VaultCal Plánovač" onclick="openApp('calendar')"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg></button>
        <div class="hx-dock-sep"></div>
        <button class="hx-dock-btn" id="dk-media" data-tip="VaultMedia Kino & TV (/media)" style="color:#FBBF24;" onclick="location.href='/media'"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><polygon points="6 3 20 12 6 21 6 3"/></svg></button>
        <button class="hx-dock-btn" id="dk-music" data-tip="VaultBeats Audio" onclick="openApp('music')"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/></svg></button>
        <button class="hx-dock-btn" id="dk-cinema" data-tip="VaultFlix Přehrávač" onclick="openApp('cinema')"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><rect x="2" y="4" width="20" height="16" rx="2"/><polygon points="10 9 16 12 10 15 10 9"/></svg></button>
        <button class="hx-dock-btn" id="dk-gallery" data-tip="VaultPhotos Galerie" onclick="openApp('gallery')"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/></svg></button>
        <div class="hx-dock-sep"></div>
        <button class="hx-dock-btn" id="dk-studio" data-tip="VaultStudio Kód & Web" onclick="openApp('studio')"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg></button>
        <button class="hx-dock-btn" id="dk-toolkit" data-tip="VaultOps Network Lab" onclick="openApp('toolkit')"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/></svg></button>
        <button class="hx-dock-btn" id="dk-terminal" data-tip="VaultShell Terminál" onclick="openApp('terminal')"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/></svg></button>
        <button class="hx-dock-btn" id="dk-admin" data-tip="VaultAuth & Automatizace" onclick="openApp('admin')"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg></button>
      </div>

      <div class="hx-dock-grp hx-dock-bottom">
        <div class="hx-dock-sep"></div>
        <button class="hx-dock-btn" id="dk-family" data-tip="Rodina, Děti & Licence" onclick="location.href='/family'"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg></button>
        <button class="hx-dock-btn" id="dk-rtc" data-tip="VaultRemote WebRTC" onclick="openFrameApp('/rtc-pc', 'VaultRemote P2P Desktop')"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg></button>
        <button class="hx-dock-btn" data-tip="Systémové centrum" onclick="toggleDrawer()"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/><line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/><line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/><line x1="1" y1="14" x2="7" y2="14"/><line x1="9" y1="8" x2="15" y2="8"/><line x1="17" y1="16" x2="23" y2="16"/></svg></button>
      </div>
    </aside>

    <!-- HLAVNÍ PLOCHA -->
    <div class="hx-main">
      <header class="hx-topbar">
        <div class="hx-top-left">
          <button class="hx-btn hx-btn-sm" onclick="openOmnibar()">
            <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
            <span style="color:var(--muted);">Hledat služby, soubory...</span>
            <span class="hx-kbd">Ctrl+K</span>
          </button>
          <button class="hx-btn hx-btn-sm hx-btn-pri" onclick="openApp('allapps')">
            <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2.3"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/></svg>
            Suite
          </button>
          <span class="vg-brand-pill mono" id="tb-node"><span class="vg-dot-live"></span>__NODE_ID__</span>
        </div>

        <!-- LIVE TELEMETRY & STATUS PILL -->
        <div class="hx-island" id="hx-island" onclick="toggleDrawer()" title="Otevřít systémové centrum">
          <span class="hx-eq" id="island-eq" style="display:none;"><i></i><i></i><i></i></span>
          <span class="vg-dot-live" id="island-dot"></span>
          <span id="island-txt">ONLINE • __NODE_ID__</span>
          <span class="vg-island-stats mono">
            <span>CPU <b id="tb-cpu">0%</b></span>
            <span>RAM <b id="tb-ram">0%</b></span>
          </span>
        </div>

        <div class="hx-top-right">
          <a class="hx-btn hx-btn-sm" id="tb-profile-btn" href="/profiles" title="Přepnout rodinný profil">Profil</a>
          <a class="hx-btn hx-btn-sm" href="/media" style="border-color:rgba(229,160,13,0.45); color:#FBBF24;">VaultMedia</a>
          <a class="hx-btn hx-btn-sm" id="tb-media-studio" href="/media/studio" style="display:none;">Media Studio</a>
          <button class="hx-btn hx-btn-sm" id="tb-rtc-btn" onclick="openFrameApp('/rtc-pc', 'VaultRemote P2P Desktop')">Remote P2P</button>
          <button class="hx-btn hx-btn-sm hx-btn-lox" onclick="toggleDrawer()">Centrum</button>
        </div>
      </header>

      <main class="hx-stage" id="hx-stage">
        __APPS_CORE_HTML__
        __APPS_MEDIA_HTML__

        <section class="hx-view" id="v-allapps">
          <div class="vg-suite-banner">
            <div style="max-width:620px; position:relative; z-index:2;">
              <span class="hx-pill ac" style="margin-bottom:8px;">VAULTGRID SUITE • SOVEREIGN PLATFORM</span>
              <h2 style="margin:0; font-size:24px; font-weight:900; letter-spacing:-0.025em;">Kompletní ekosystém vlastních služeb</h2>
              <div style="font-size:13px; color:var(--muted); margin-top:6px; line-height:1.5;">
                Integrované nástroje pro rodinu, 4K kino & TV, data, vzdálenou správu a bezpečnost pod vlastní kontrolou.
              </div>
            </div>
            <div class="vg-suite-kpis" style="position:relative; z-index:2;">
              <div class="vg-stat-chip"><strong id="suite-total">53</strong><span>Dostupných služeb</span></div>
              <div class="vg-stat-chip"><strong id="suite-pinned">0</strong><span>Připnutých</span></div>
              <div class="vg-stat-chip"><strong class="mono" id="suite-node">__NODE_ID__</strong><span>Aktivní uzel</span></div>
            </div>
          </div>

          <div id="suite-highlights"></div>

          <div class="vg-filter-bar">
            <div class="vg-cat-pills" id="suite-cats"></div>
            <div style="display:flex; gap:8px; align-items:center; flex-wrap:wrap;">
              <input class="hx-inp" id="allapps-q" placeholder="Hledat službu, funkci nebo protokol..." style="width:250px;" oninput="renderAllApps(this.value)">
              <button class="hx-btn hx-btn-sm" id="suite-view-btn" onclick="toggleSuiteCompact()">Kompaktní</button>
            </div>
          </div>

          <div id="allapps-container"></div>
        </section>

        <div class="hx-frame-wrap" id="hx-frame-wrap">
          <div class="hx-frame-bar">
            <div style="display:flex; align-items:center; gap:8px;">
              <span class="vg-dot-live"></span>
              <strong id="hx-frame-title">Služba</strong>
            </div>
            <div style="display:flex; gap:6px;">
              <a class="hx-btn hx-btn-sm" id="hx-frame-ext" href="#" target="_blank">Otevřít v okně ↗</a>
              <button class="hx-btn hx-btn-sm hx-btn-bad" onclick="closeFrameApp()">Zavřít</button>
            </div>
          </div>
          <iframe class="hx-frame" id="hx-frame" src="about:blank"></iframe>
        </div>
      </main>

      <footer class="hx-miniplayer" id="hx-miniplayer">
        <div style="display:flex; align-items:center; gap:10px; min-width:0;">
          <span class="hx-eq"><i></i><i></i><i></i></span>
          <strong id="mp-title" style="font-size:12.5px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; max-width:260px;">VaultBeats Audio</strong>
        </div>
        <div style="display:flex; gap:6px;">
          <button class="hx-btn hx-btn-sm" onclick="vbPrev()">Předchozí</button>
          <button class="hx-btn hx-btn-sm hx-btn-lox" onclick="vbToggle()">Play / Pauza</button>
          <button class="hx-btn hx-btn-sm" onclick="vbNext()">Další</button>
          <button class="hx-btn hx-btn-sm" onclick="openApp('music')">Otevřít</button>
        </div>
      </footer>
    </div>
  </div>

  <!-- CONTROL CENTER DRAWER -->
  <div class="hx-drawer-bg" id="hx-drawer-bg" onclick="toggleDrawer()"></div>
  <aside class="hx-drawer" id="hx-drawer">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:16px;">
      <div>
        <strong style="font-size:16px; display:block;">Systémové centrum</strong>
        <span style="font-size:11px; color:var(--muted);" id="cc-prof-lbl">Profil: Rodič</span>
      </div>
      <button class="hx-btn hx-btn-sm" onclick="toggleDrawer()">✕</button>
    </div>

    <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px; margin-bottom:14px;">
      <div style="padding:10px 12px; border-radius:12px; background:var(--bg-elev); border:1px solid var(--border);">
        <div style="font-size:10.5px; color:var(--muted);">CPU Zátěž</div>
        <strong class="mono" style="font-size:16px; color:var(--accent);" id="cc-cpu">0%</strong>
      </div>
      <div style="padding:10px 12px; border-radius:12px; background:var(--bg-elev); border:1px solid var(--border);">
        <div style="font-size:10.5px; color:var(--muted);">RAM Paměť</div>
        <strong class="mono" style="font-size:16px; color:var(--ok);" id="cc-ram">0%</strong>
      </div>
      <div style="padding:10px 12px; border-radius:12px; background:var(--bg-elev); border:1px solid var(--border); grid-column:span 2; display:flex; justify-content:space-between; align-items:center;">
        <div><div style="font-size:10.5px; color:var(--muted);">Síťový provoz</div><strong class="mono" style="font-size:12px;" id="cc-net">↓0 ↑0 KB/s</strong></div>
        <span class="hx-pill ok mono" id="cc-uptime">0m</span>
      </div>
    </div>

    <div style="font-size:11px; font-weight:800; color:var(--dim); text-transform:uppercase; margin-bottom:8px;">Barevný režim</div>
    <div style="display:grid; grid-template-columns:1fr 1fr; gap:7px; margin-bottom:14px;">
      <button class="hx-btn hx-btn-sm" onclick="setTheme('obsidian')">Obsidian</button>
      <button class="hx-btn hx-btn-sm" onclick="setTheme('cinema')">Cinema</button>
      <button class="hx-btn hx-btn-sm" onclick="setTheme('cobalt')">Cobalt</button>
      <button class="hx-btn hx-btn-sm" onclick="setTheme('light')">Světlý</button>
    </div>

    <div style="font-size:11px; font-weight:800; color:var(--dim); text-transform:uppercase; margin-bottom:8px;">Předvolby rozhraní</div>
    <div class="hx-switch-row" onclick="togglePref('sound_fx')"><span>Zvuková odezva UI</span><div class="hx-sw" id="sw-sfx"></div></div>
    <div class="hx-switch-row" onclick="togglePref('reduce_motion')"><span>Úsporný režim animací</span><div class="hx-sw" id="sw-motion"></div></div>

    <div style="padding:12px; border-radius:14px; background:var(--bg-elev); border:1px solid var(--border); margin:12px 0;">
      <div style="display:flex; justify-content:space-between; font-size:11.5px; color:var(--muted);"><span>VFS Úložiště</span><strong id="sb-quota" class="mono">0 MB</strong></div>
      <div class="hx-meter"><div class="hx-meter-bar" id="sb-meter" style="width:4%;"></div></div>
      <div style="display:flex; justify-content:space-between; font-size:11px; color:var(--dim);"><span>Koš: <strong id="sb-trash-cnt">0</strong></span><span>Účet: <strong id="cc-user">admin</strong></span></div>
    </div>

    <div style="font-size:11px; font-weight:800; color:var(--dim); text-transform:uppercase; margin-bottom:6px;">Rychlý poznámkový blok</div>
    <textarea class="hx-txt" id="cc-scratch" rows="3" placeholder="Rychlá poznámka (uloží se lokálně)..." oninput="saveScratch(this.value)" style="margin-bottom:12px; font-size:12px;"></textarea>

    <div style="font-size:11px; font-weight:800; color:var(--dim); text-transform:uppercase; margin-bottom:8px;">Rodina, Média & Správa</div>
    <div style="display:grid; grid-template-columns:1fr 1fr; gap:6px; margin-bottom:14px;">
      <button class="hx-btn hx-btn-sm" onclick="location.href='/profiles'">Přepnout profil</button>
      <button class="hx-btn hx-btn-sm" onclick="location.href='/media'">VaultMedia</button>
      <button class="hx-btn hx-btn-sm" id="cc-fam-btn" onclick="location.href='/family'">Rodina & Licence</button>
      <button class="hx-btn hx-btn-sm" id="cc-ms-btn" onclick="location.href='/media/studio'">Media Studio</button>
    </div>

    <div style="font-size:11px; font-weight:800; color:var(--dim); text-transform:uppercase; margin-bottom:6px;">Poslední události</div>
    <div id="cc-audit" style="font-size:11.5px; color:var(--muted); max-height:130px; overflow-y:auto; margin-bottom:14px;"></div>

    <button class="hx-btn hx-btn-bad" style="width:100%;" onclick="logout()">Odhlásit se</button>
  </aside>

  <!-- MODAL, OMNIBAR, TOASTS -->
  <div class="hx-modal-bg" id="hx-modal-bg" onclick="if(event.target===this) closeModal()">
    <div class="hx-modal" id="hx-modal"></div>
  </div>
  <div class="hx-omni-bg" id="hx-omni-bg" onclick="if(event.target===this) closeOmnibar()">
    <div class="hx-omni-box">
      <input class="hx-omni-inp" id="hx-omni-inp" placeholder="Hledat službu, VFS soubor nebo akci..." oninput="onOmni(this.value)" onkeydown="omniKey(event)">
      <div class="hx-omni-list" id="hx-omni-list"></div>
    </div>
  </div>
  <div class="hx-toasts" id="hx-toasts"></div>

  <script>
    let BOOT = __BOOTSTRAP_JSON__;
    let ACTIVE_APP = 'hub';
    let PREFS = { sound_fx: false, reduce_motion: false };
    let SUITE_CAT = 'ALL';
    let SUITE_COMPACT = false;

    window.hxSpot = window.hxSpot || function(e, el) {
      if (!el) return;
      const r = el.getBoundingClientRect();
      el.style.setProperty('--mx', (e.clientX - r.left) + 'px');
      el.style.setProperty('--my', (e.clientY - r.top) + 'px');
    };

    const VG_ICONS = {
      hub: '<rect x="3" y="3" width="7" height="9" rx="2"/><rect x="14" y="3" width="7" height="5" rx="2"/><rect x="14" y="12" width="7" height="9" rx="2"/><rect x="3" y="16" width="7" height="5" rx="2"/>',
      drive: '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
      notes: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="8" y1="13" x2="16" y2="13"/><line x1="8" y1="17" x2="13" y2="17"/>',
      board: '<rect x="3" y="4" width="18" height="16" rx="2"/><line x1="9" y1="4" x2="9" y2="20"/><line x1="15" y1="4" x2="15" y2="20"/>',
      cal: '<rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/>',
      code: '<polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/>',
      tools: '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/>',
      delta: '<polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/>',
      swarm: '<circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><line x1="8.59" y1="13.51" x2="15.42" y2="17.49"/><line x1="15.41" y1="6.51" x2="8.59" y2="10.49"/>',
      clock: '<circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15.5 14"/>',
      photo: '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/>',
      phone: '<rect x="5" y="2" width="14" height="20" rx="2"/><line x1="12" y1="18" x2="12.01" y2="18"/>',
      bolt: '<polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>',
      pc: '<rect x="2" y="3" width="20" height="14" rx="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/>',
      game: '<rect x="2" y="6" width="20" height="12" rx="4"/><line x1="6" y1="12" x2="10" y2="12"/><line x1="8" y1="10" x2="8" y2="14"/><circle cx="15.5" cy="11" r="1"/><circle cx="17.5" cy="13" r="1"/>',
      link: '<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>',
      sos: '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="4"/><line x1="4.93" y1="4.93" x2="9.17" y2="9.17"/><line x1="14.83" y1="14.83" x2="19.07" y2="19.07"/><line x1="14.83" y1="9.17" x2="19.07" y2="4.93"/><line x1="4.93" y1="19.07" x2="9.17" y2="14.83"/>',
      globe: '<circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>',
      box: '<path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><polyline points="3.27 6.96 12 12.01 20.73 6.96"/><line x1="12" y1="22.08" x2="12" y2="12"/>',
      cpu: '<rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><line x1="9" y1="1" x2="9" y2="4"/><line x1="15" y1="1" x2="15" y2="4"/><line x1="9" y1="20" x2="9" y2="23"/><line x1="15" y1="20" x2="15" y2="23"/>',
      ai: '<path d="M12 3l1.9 4.6L18.5 9.5l-4.6 1.9L12 16l-1.9-4.6L5.5 9.5l4.6-1.9L12 3z"/><path d="M5 17l1 2 2 1-2 1-1 2-1-2-2-1 2-1 1-2z"/>',
      eye: '<path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/>',
      music: '<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>',
      film: '<rect x="2" y="4" width="20" height="16" rx="2"/><polygon points="10 9 16 12 10 15 10 9"/>',
      tv: '<rect x="2" y="7" width="20" height="13" rx="2"/><polyline points="17 2 12 7 7 2"/>',
      vr: '<path d="M2 10a4 4 0 0 1 4-4h12a4 4 0 0 1 4 4v4a4 4 0 0 1-4 4h-2.5a2 2 0 0 1-1.7-1l-.9-1.5a1 1 0 0 0-1.8 0L10.2 17a2 2 0 0 1-1.7 1H6a4 4 0 0 1-4-4v-4z"/>',
      video: '<polygon points="23 7 16 12 23 17 23 7"/><rect x="1" y="5" width="15" height="14" rx="2"/>',
      shop: '<path d="M6 2L3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4z"/><line x1="3" y1="6" x2="21" y2="6"/><path d="M16 10a4 4 0 0 1-8 0"/>',
      wallet: '<rect x="2" y="5" width="20" height="14" rx="2"/><line x1="2" y1="10" x2="22" y2="10"/>',
      card: '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="10" r="2"/><path d="M15 8h3"/><path d="M15 12h3"/><path d="M6 16c1-2 5-2 6 0"/>',
      brief: '<rect x="2" y="7" width="20" height="14" rx="2"/><path d="M16 7V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v2"/>',
      gift: '<polyline points="20 12 20 22 4 22 4 12"/><rect x="2" y="7" width="20" height="5"/><line x1="12" y1="22" x2="12" y2="7"/>',
      lock: '<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
      shield: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
      server: '<rect x="2" y="2" width="20" height="8" rx="2"/><rect x="2" y="14" width="20" height="8" rx="2"/><line x1="6" y1="6" x2="6.01" y2="6"/><line x1="6" y1="18" x2="6.01" y2="18"/>',
      heal: '<polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>',
      term: '<polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/>',
      users: '<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/>',
      book: '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>',
      down: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/>'
    };

    function vgSvg(name, size) {
      const p = VG_ICONS[name] || VG_ICONS.hub;
      return `<svg viewBox="0 0 24 24" width="${size||20}" height="${size||20}" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">${p}</svg>`;
    }

    const ALL_PRODUCTS = [
      // RODINA & KINO (HLAVNÍ PILÍŘE)
      { id:'media', cat:'Rodina, Kino & Hi-Fi', ico:'film', c1:'#E5A00D', c2:'#F97316', brand:'VAULTMEDIA', badge:'TV & KINO', t:'VaultMedia Server', d:'Kino, seriály s řadami, titulky, TV ovladač & Hi-Fi', pitch:'Samostatné kino s automatickým tříděním řad, dětským zámkem, podporou TV ovladače a 10pásmovým EQ.', type:'page', target:'/media', flagship:true },
      { id:'mediastudio', cat:'Rodina, Kino & Hi-Fi', ico:'film', c1:'#F97316', c2:'#EA580C', brand:'MEDIA STUDIO', badge:'RODIČ / ADMIN', t:'VaultMedia Studio', d:'Nahrávání 4K filmů, správa titulků a věkových limitů', pitch:'Vyhrazená administrace médií jen pro rodiče: dávkový upload, Skip Intro, věkové omezení 0+–18+.', type:'page', target:'/media/studio', perm:'upload' },
      { id:'profiles', cat:'Rodina, Kino & Hi-Fi', ico:'users', c1:'#38BDF8', c2:'#2563EB', brand:'PROFILY PIN', badge:'PŘEPNOUT', t:'Výběr profilu (PIN)', d:'Přepnutí mezi profilem rodiče, člena a dítěte', pitch:'Rychlá změna aktivního profilu chráněná rodičovským PINem.', type:'page', target:'/profiles' },
      { id:'family', cat:'Rodina, Kino & Hi-Fi', ico:'shield', c1:'#22C55E', c2:'#16A34A', brand:'RODINA & LICENCE', badge:'RODIČ', t:'Rodina, Děti & Licence', d:'Správa členů, PINů, večerky, oprávnění a licence', pitch:'Centrální nastavení rodinných účtů, denních limitů, večerky a licenčního tarifu.', type:'page', target:'/family', perm:'family' },

      // CLOUD, DATA & PRODUKTIVITA
      { id:'hub', cat:'Cloud, Data & Produktivita', ico:'hub', c1:'#38BDF8', c2:'#2563EB', brand:'VAULTHUB', badge:'CENTRUM', t:'VaultHub Command', d:'Živý kokpit serveru, telemetrie a rychlé přístupy', pitch:'Jednotný přehled výkonu, kapacity a běžících služeb v reálném čase.', type:'app', target:'hub', flagship:true },
      { id:'vfs', cat:'Cloud, Data & Produktivita', ico:'drive', c1:'#0EA5E9', c2:'#0284C7', brand:'VAULTDRIVE', badge:'DUAL-PANE', t:'VaultDrive VFS 5.0', d:'Souborový manažer, ZIP, chytré sdílení & 4MB Delta', pitch:'Soukromý cloudový disk bez limitů velikosti s okamžitým náhledem dokumentů a verzováním.', type:'app', target:'vfs', flagship:true, perm:'vfs' },
      { id:'notes', cat:'Cloud, Data & Produktivita', ico:'notes', c1:'#6366F1', c2:'#4338CA', brand:'VAULTNOTES', badge:'MARKDOWN', t:'VaultNotes Wiki', d:'Rychlá znalostní báze a Markdown poznámky', pitch:'Čisté poznámky a týmová wiki uložená přímo na tvém serveru.', type:'app', target:'notes' },
      { id:'kanban', cat:'Cloud, Data & Produktivita', ico:'board', c1:'#8B5CF6', c2:'#6D28D9', brand:'VAULTBOARD', badge:'AGILE', t:'VaultBoard Úkoly', d:'Sloupcová nástěnka projektů s Drag & Drop', pitch:'Přehledné plánování úkolů a projektových priorit.', type:'app', target:'kanban' },
      { id:'cal', cat:'Cloud, Data & Produktivita', ico:'cal', c1:'#06B6D4', c2:'#0E7490', brand:'VAULTCAL', badge:'PLÁNOVAČ', t:'VaultCal Kalendář', d:'Soukromý měsíční plánovač a rodinné termíny', pitch:'Termíny a události pod vlastní kontrolou.', type:'app', target:'calendar' },
      { id:'studio', cat:'Cloud, Data & Produktivita', ico:'code', c1:'#10B981', c2:'#047857', brand:'VAULTSTUDIO', badge:'LIVE IDE', t:'VaultStudio Kód & Web', d:'Editor kódu a živé publikování HTML', pitch:'Upravuj HTML/CSS/JS nebo Python přímo ze serveru.', type:'app', target:'studio', perm:'admin' },
      { id:'toolkit', cat:'Cloud, Data & Produktivita', ico:'tools', c1:'#14B8A6', c2:'#0F766E', brand:'VAULTOPS', badge:'NETLAB', t:'VaultOps Network Lab', d:'SSL/HTTP/DNS Probe, Webhook Catcher, JWT & Drop', pitch:'Serverová diagnostika domén, živý zachytávač webhooků a tvorba VaultDrop portálů.', type:'app', target:'toolkit', perm:'admin' },
      { id:'delta', cat:'Cloud, Data & Produktivita', ico:'delta', c1:'#3B82F6', c2:'#1D4ED8', brand:'VAULTDELTA', badge:'4MB BLOKY', t:'VaultDelta Sync Engine', d:'Deduplikované přenosy 50GB+ souborů', pitch:'Přenášej jen změněné 4MB bloky se stálou spotřebou RAM.', type:'frame', target:'/delta', perm:'vfs' },
      { id:'swarm', cat:'Cloud, Data & Produktivita', ico:'swarm', c1:'#22D3EE', c2:'#0284C7', brand:'VAULTSWARM', badge:'P2P MESH', t:'VaultSwarm P2P Cloud', d:'Šifrované rozložení záloh mezi důvěryhodné uzly', pitch:'Rozděl šifrované fragmenty dat mezi počítače přátel.', type:'frame', target:'/swarm', perm:'admin' },
      { id:'tm', cat:'Cloud, Data & Produktivita', ico:'clock', c1:'#F59E0B', c2:'#B45309', brand:'VAULTWORM', badge:'IMMUTABLE', t:'VaultTime Machine', d:'WORM snímky, Diff změn a Ransomware Canary Shield', pitch:'Neměnné časové snímky složek chráněné před smazáním.', type:'frame', target:'/timemachine', perm:'admin' },
      { id:'photos', cat:'Cloud, Data & Produktivita', ico:'photo', c1:'#EC4899', c2:'#BE185D', brand:'VAULTMESH', badge:'DEDUP', t:'VaultMesh Fotky', d:'Automatická záloha fotek s SHA-256 deduplikací', pitch:'Soukromá rodinná galerie z mobilu bez duplicitních souborů.', type:'frame', target:'/photos', perm:'vfs' },
      { id:'pocket', cat:'Cloud, Data & Produktivita', ico:'phone', c1:'#0EA5E9', c2:'#2563EB', brand:'VAULTPOCKET', badge:'MOBILE PWA', t:'VaultGrid Pocket', d:'Rychlá mobilní verze optimalizovaná pro palec', pitch:'Okamžitý přístup k souborům, fotkám i schránce z telefonu.', type:'frame', target:'/pocket' },

      // PC, REMOTE & SÍŤ
      { id:'rtc', cat:'PC, Remote & Síť', ico:'bolt', c1:'#22C55E', c2:'#15803D', brand:'VAULTREMOTE', badge:'60 FPS P2P', t:'VaultRemote WebRTC', d:'Přímé P2P ovládání plochy + Smart Wake-on-LAN', pitch:'Nulová zátěž serveru: obraz, vstupy i soubory proudí přímo P2P.', type:'frame', target:'/rtc-pc', flagship:true, perm:'pc' },
      { id:'mypc', cat:'PC, Remote & Síť', ico:'pc', c1:'#10B981', c2:'#059669', brand:'VAULTBRIDGE', badge:'FULL ADMIN', t:'Moje PC 4.0 Bridge', d:'Disky C:\\ D:\\, Wake-on-LAN a vzdálený PowerShell', pitch:'Kompletní správa domácích i firemních Windows stanic.', type:'frame', target:'/my-pc', perm:'pc' },
      { id:'gaming', cat:'PC, Remote & Síť', ico:'game', c1:'#8B5CF6', c2:'#4F46E5', brand:'VAULTPLAY', badge:'LOW LATENCY', t:'VaultPlay Cloud Gaming', d:'Streamování PC her na mobil s dotykovým HUDem', pitch:'Zahraj si vlastní PC hry na telefonu nebo tabletu.', type:'frame', target:'/gaming', perm:'pc' },
      { id:'cont', cat:'PC, Remote & Síť', ico:'link', c1:'#38BDF8', c2:'#0369A1', brand:'VAULTBEAM', badge:'CLIPBOARD', t:'Universal Continuity', d:'Obousměrná schránka Mobil ↔ PC a otevírání', pitch:'Zkopíruj text na telefonu a vlož ho na počítači.', type:'frame', target:'/continuity', perm:'pc' },
      { id:'sos', cat:'PC, Remote & Síť', ico:'sos', c1:'#EF4444', c2:'#B91C1C', brand:'VAULTSOS', badge:'1-KLIK POMOC', t:'VaultSOS Vzdálená pomoc', d:'Okamžitá podpora rodině či klientům přes odkaz', pitch:'Vygeneruj jednorázový kód a pomoz na dálku bez složité instalace.', type:'frame', target:'/sos', perm:'pc' },
      { id:'byos', cat:'PC, Remote & Síť', ico:'link', c1:'#06B6D4', c2:'#0284C7', brand:'VAULTLINK', badge:'6-MÍSTNÝ KÓD', t:'VaultLink BYOS', d:'Párování vlastních počítačů a disků během vteřiny', pitch:'Připoj další stroj zadáním párovacího kódu.', type:'frame', target:'/byos', perm:'admin' },
      { id:'tunnels', cat:'PC, Remote & Síť', ico:'globe', c1:'#6366F1', c2:'#3730A3', brand:'VAULTTUNNEL', badge:'ZERO-TRUST', t:'Edge HTTPS Tunely', d:'Reverzní proxy s Auth bránou a Traffic Inspectorem', pitch:'Zpřístupni domácí služby bezpečně bez veřejné IP.', type:'frame', target:'/tunnels', perm:'admin' },
      { id:'apps', cat:'PC, Remote & Síť', ico:'box', c1:'#0EA5E9', c2:'#1D4ED8', brand:'VAULTAPPS', badge:'DOCKER HUB', t:'VaultApps Docker Store', d:'1-klik nasazení kontejnerů na server', pitch:'Instaluj a spravuj self-hosted služby na vlastním hardwaru.', type:'frame', target:'/apps', perm:'admin' },
      { id:'hw', cat:'PC, Remote & Síť', ico:'cpu', c1:'#F59E0B', c2:'#D97706', brand:'VAULTIO', badge:'HARDWARE', t:'VaultIO Hardware Hub', d:'Napojení fyzických senzorů, serva a panic tlačítka', pitch:'Propoj cloudové události se skutečným hardwarem.', type:'frame', target:'/hardware', perm:'admin' },

      // AI & MÉDIA V PROHLÍŽEČI
      { id:'ai', cat:'AI & Komunikace', ico:'ai', c1:'#A855F7', c2:'#6366F1', brand:'VAULTAI', badge:'MULTI-LLM', t:'VaultAI Studio', d:'Chat s Groq, Gemini nebo tvým lokálním GPU (Ollama)', pitch:'Vlastní AI asistent s indexací tvých dokumentů.', type:'frame', target:'/ai', flagship:true },
      { id:'astra', cat:'AI & Komunikace', ico:'eye', c1:'#8B5CF6', c2:'#7C3AED', brand:'VAULTASTRA', badge:'VISION AI', t:'VaultAstra Kamera AI', d:'Vizuální AI učitel s kamerou a studijními kartičkami', pitch:'Ukaž kameře úlohu ze školy a získej vysvětlení.', type:'frame', target:'/astra' },
      { id:'genie', cat:'AI & Komunikace', ico:'notes', c1:'#EC4899', c2:'#9333EA', brand:'VAULTGENIE', badge:'GENERATOR', t:'VaultGenie Prezentace', d:'Tvorba přehledných prezentací z tématu', pitch:'Převod osnovy na prezentaci připravenou k promítání.', type:'frame', target:'/genie' },
      { id:'music', cat:'AI & Komunikace', ico:'music', c1:'#10B981', c2:'#059669', brand:'VAULTBEATS', badge:'HI-FI AUDIO', t:'VaultBeats (v OS)', d:'Vestavěný přehrávač hudby v OS se spektrem', pitch:'Streamuj vlastní MP3/FLAC přímo v OS.', type:'app', target:'music' },
      { id:'cinema', cat:'AI & Komunikace', ico:'film', c1:'#F43F5E', c2:'#BE123C', brand:'VAULTFLIX', badge:'HTTP 206', t:'VaultFlix (v OS)', d:'Rychlý vestavěný přehrávač videí ze VFS', pitch:'Rychlé spuštění videa bez opuštění OS.', type:'app', target:'cinema' },
      { id:'watch', cat:'AI & Komunikace', ico:'film', c1:'#FB7185', c2:'#E11D48', brand:'VAULTWATCH', badge:'SYNC ROOM', t:'Watch Party', d:'Společné sledování videa s rodinou či přáteli', pitch:'Sledujte stejný film na vteřinu přesně odkudkoliv.', type:'frame', target:'/watch' },
      { id:'gallery', cat:'AI & Komunikace', ico:'photo', c1:'#38BDF8', c2:'#0284C7', brand:'VAULTGALLERY', badge:'LIGHTBOX', t:'VaultPhotos Galerie', d:'Rychlé prohlížení fotek z celého VFS', pitch:'Čistá mřížka všech obrázků s celoobrazovkovým náhledem.', type:'app', target:'gallery' },
      { id:'meet', cat:'AI & Komunikace', ico:'video', c1:'#14B8A6', c2:'#0D9488', brand:'VAULTMEET', badge:'WEBRTC P2P', t:'VaultMeet Videohovory', d:'Neomezené soukromé videohovory bez registrace hostů', pitch:'Volej si soukromě bez časových limitů.', type:'frame', target:'/meet' },

      // BYZNYS, BEZPEČNOST & SYSTÉM
      { id:'pass', cat:'Bezpečnost & Systém', ico:'lock', c1:'#10B981', c2:'#047857', brand:'VAULTPASS', badge:'ZERO-KNOWLEDGE', t:'VaultPass Trezor Hesel', d:'Klientské šifrování AES-256-GCM + nouzové dědictví', pitch:'Hesla šifrovaná přímo v prohlížeči.', type:'frame', target:'/pass', flagship:true, perm:'vfs' },
      { id:'shop', cat:'Bezpečnost & Systém', ico:'shop', c1:'#10B981', c2:'#047857', brand:'VAULTCOMMERCE', badge:'0% PROVIZE', t:'VaultCommerce QR Shop', d:'Prodej souborů ze VFS přes SPAYD QR', pitch:'Prodávej soubory s nulovou provizí a PDF fakturou.', type:'frame', target:'/shop', perm:'admin' },
      { id:'split', cat:'Bezpečnost & Systém', ico:'wallet', c1:'#F59E0B', c2:'#D97706', brand:'VAULTSPLIT', badge:'SPAYD QR', t:'VaultSplit & Záruky', d:'Rozpočítání výdajů a hlídač záruk', pitch:'Vyrovnání útraty přes QR kód a archivace účtenek.', type:'frame', target:'/split' },
      { id:'sec', cat:'Bezpečnost & Systém', ico:'shield', c1:'#EF4444', c2:'#DC2626', brand:'VAULTSHIELD', badge:'WAF A+', t:'Security Shield & WAF', d:'Ochrana hlaviček A+, IP bany a SSRF kontrola', pitch:'Aktivní obrana uzlu proti útokům.', type:'frame', target:'/security', perm:'admin' },
      { id:'factory', cat:'Bezpečnost & Systém', ico:'server', c1:'#6366F1', c2:'#4338CA', brand:'VAULTFACTORY', badge:'PROVISIONING', t:'Server Factory & Flotila', d:'Vytvoření a registrace nového serverového uzlu', pitch:'Generuj nové izolované uzly flotily.', type:'frame', target:'/factory', perm:'admin' },
      { id:'heal', cat:'Bezpečnost & Systém', ico:'heal', c1:'#22C55E', c2:'#16A34A', brand:'VAULTHEAL', badge:'AUTO-OPRAVY', t:'Self-Healing Diagnostika', d:'Kontrola SQLite WAL a oprava WebDAV .reg', pitch:'Automatická údržba a kontrola integrity.', type:'frame', target:'/diagnostics', perm:'admin' },
      { id:'term', cat:'Bezpečnost & Systém', ico:'term', c1:'#14B8A6', c2:'#0F766E', brand:'VAULTSHELL', badge:'CLI', t:'Diagnostic Shell', d:'Příkazová řádka systému', pitch:'Rychlá konzolová diagnostika stavu databáze.', type:'app', target:'terminal', perm:'admin' },
      { id:'admin', cat:'Bezpečnost & Systém', ico:'users', c1:'#F59E0B', c2:'#D97706', brand:'VAULTAUTH', badge:'RBAC & RULES', t:'Uživatelé, Drop & Pravidla', d:'Správa rolí, API tokenů a automatizací', pitch:'Plná kontrola nad oprávněními a automatizacemi.', type:'app', target:'admin', perm:'admin' },
      { id:'welcome', cat:'Bezpečnost & Systém', ico:'globe', c1:'#0EA5E9', c2:'#0284C7', brand:'VAULTWEB', badge:'MARKETING', t:'Veřejný Portál (/welcome)', d:'Produktová prezentace a kalkulačka úspor', pitch:'Ukázkový marketingový portál systému VaultGrid.', type:'ext', target:'/welcome' },
      { id:'exe', cat:'Bezpečnost & Systém', ico:'down', c1:'#0EA5E9', c2:'#2563EB', brand:'WINDOWS AGENT', badge:'DISK V:\\', t:'Windows 11 Setup (.EXE)', d:'Virtuální disk V:\\, WebRTC Host a Wake-on-LAN', pitch:'Nativní klient pro Windows.', type:'ext', target:'/api/agent/download-exe', perm:'vfs' },
      { id:'apk', cat:'Bezpečnost & Systém', ico:'down', c1:'#10B981', c2:'#059669', brand:'ANDROID & TV', badge:'.APK KLIENT', t:'Mobilní & TV Aplikace', d:'Záloha fotek a rychlý přístup z TV', pitch:'Nativní instalační balíček pro Android a TV.', type:'ext', target:'/api/agent/download-apk' }
    ];

    function hasPerm(perm) {
      if (!perm) return true;
      const p = BOOT.active_profile;
      if (!p) return true;
      if (perm === 'family' || perm === 'admin') return Boolean(p.can_manage_family);
      if (perm === 'upload') return Boolean(p.can_upload_media || p.can_manage_family);
      if (perm === 'pc') return Boolean(p.can_access_pc || p.can_manage_family);
      if (perm === 'vfs') return Boolean(p.can_access_vfs || p.can_manage_family);
      return true;
    }

    function applyProfilePermissions() {
      const p = BOOT.active_profile;
      const pBtn = document.getElementById('tb-profile-btn');
      const ccLbl = document.getElementById('cc-prof-lbl');
      if (p && pBtn) {
        pBtn.innerHTML = `<span style="width:8px;height:8px;border-radius:50%;background:${esc(p.avatar_c1||'#38BDF8')};display:inline-block;"></span> ${esc(p.name)}`;
      }
      if (p && ccLbl) ccLbl.textContent = `Profil: ${p.name} (${p.role}, ${p.max_rating}+)`;

      const show = (id, cond) => { const el = document.getElementById(id); if (el) el.style.display = cond ? '' : 'none'; };
      show('dk-vfs', hasPerm('vfs'));
      show('dk-studio', hasPerm('admin'));
      show('dk-toolkit', hasPerm('admin'));
      show('dk-terminal', hasPerm('admin'));
      show('dk-admin', hasPerm('admin'));
      show('dk-family', hasPerm('family'));
      show('dk-rtc', hasPerm('pc'));
      show('tb-rtc-btn', hasPerm('pc'));
      show('cc-fam-btn', hasPerm('family'));
      show('cc-ms-btn', hasPerm('upload'));
      const msTop = document.getElementById('tb-media-studio');
      if (msTop) msTop.style.display = hasPerm('upload') ? 'inline-flex' : 'none';
    }

    function getPinnedIds() {
      try { return JSON.parse(localStorage.getItem('vg_suite_pins') || '["media","vfs","rtc","family"]'); }
      catch (e) { return ['media', 'vfs', 'rtc', 'family']; }
    }
    function togglePin(id, ev) {
      if (ev) ev.stopPropagation();
      const pins = getPinnedIds();
      const idx = pins.indexOf(id);
      if (idx >= 0) pins.splice(idx, 1);
      else pins.unshift(id);
      localStorage.setItem('vg_suite_pins', JSON.stringify(pins));
      renderAllApps(document.getElementById('allapps-q')?.value || '');
      toast(idx >= 0 ? 'Odebráno z připnutých' : 'Připnuto na začátek');
    }

    function getRecentIds() {
      try { return JSON.parse(localStorage.getItem('vg_suite_recent') || '[]'); }
      catch (e) { return []; }
    }
    function pushRecentId(id) {
      if (!id) return;
      let rec = getRecentIds().filter(x => x !== id);
      rec.unshift(id);
      localStorage.setItem('vg_suite_recent', JSON.stringify(rec.slice(0, 6)));
    }

    function setSuiteCat(cat) {
      SUITE_CAT = cat;
      renderAllApps(document.getElementById('allapps-q')?.value || '');
    }

    function toggleSuiteCompact() {
      SUITE_COMPACT = !SUITE_COMPACT;
      const btn = document.getElementById('suite-view-btn');
      if (btn) btn.textContent = SUITE_COMPACT ? 'Detailní karty' : 'Kompaktní';
      renderAllApps(document.getElementById('allapps-q')?.value || '');
    }

    function openServiceDetail(id, ev) {
      if (ev) ev.stopPropagation();
      const p = ALL_PRODUCTS.find(x => x.id === id);
      if (!p) return;
      const idx = ALL_PRODUCTS.indexOf(p);
      openModal(`
        <div style="display:flex; align-items:center; gap:15px; margin-bottom:16px;">
          <div class="vg-app-logo lg" style="--brand-color:${p.c1}; --brand-color-2:${p.c2}; --brand-glow:${p.c1}40;">${vgSvg(p.ico, 28)}</div>
          <div>
            <div class="vg-app-brand" style="--brand-color:${p.c1};">${esc(p.brand)} • ${esc(p.badge)}</div>
            <h3 style="margin:0; font-size:21px; font-weight:900;">${esc(p.t)}</h3>
            <div style="font-size:12px; color:var(--muted); margin-top:2px;">${esc(p.cat)}</div>
          </div>
        </div>
        <div style="padding:14px 16px; border-radius:14px; background:var(--bg-elev); border:1px solid var(--border); margin-bottom:16px;">
          <div style="font-size:13.5px; font-weight:600; margin-bottom:6px;">${esc(p.d)}</div>
          <div style="font-size:12.5px; color:var(--muted); line-height:1.55;">${esc(p.pitch)}</div>
        </div>
        <div style="display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap;">
          <span class="hx-pill">${p.type==='app' ? 'Nativní modul OS' : (p.type==='page' ? 'Samostatná aplikace' : (p.type==='frame' ? 'Integrovaná služba' : 'Externí balíček'))}</span>
          <div style="display:flex; gap:8px;">
            <button class="hx-btn" onclick="closeModal()">Zavřít</button>
            <button class="hx-btn hx-btn-pri" onclick="closeModal(); launchProduct(ALL_PRODUCTS[${idx}])">Spustit službu →</button>
          </div>
        </div>
      `);
    }

    function launchProduct(p) {
      if (!p) return;
      if (p.id) pushRecentId(p.id);
      if (p.type === 'app') openApp(p.target);
      else if (p.type === 'page') window.location.href = p.target;
      else if (p.type === 'frame') openFrameApp(p.target, p.t);
      else window.open(p.target, '_blank');
    }

    function renderAllApps(q) {
      q = (q || '').trim().toLowerCase();
      const visibleProducts = ALL_PRODUCTS.filter(p => hasPerm(p.perm));
      const pins = getPinnedIds();
      const recents = getRecentIds().map(id => visibleProducts.find(p => p.id === id)).filter(Boolean);

      const totEl = document.getElementById('suite-total');
      const pinEl = document.getElementById('suite-pinned');
      const nodeEl = document.getElementById('suite-node');
      if (totEl) totEl.textContent = visibleProducts.length;
      if (pinEl) pinEl.textContent = pins.length;
      if (nodeEl) nodeEl.textContent = (BOOT.config && BOOT.config.node_id) || 'master';

      const allCats = ['ALL', ...new Set(visibleProducts.map(p => p.cat))];
      const catBox = document.getElementById('suite-cats');
      if (catBox) {
        catBox.innerHTML = allCats.map(c => {
          const cnt = c === 'ALL' ? visibleProducts.length : visibleProducts.filter(p => p.cat === c).length;
          return `<button class="vg-cat-pill ${SUITE_CAT===c?'active':''}" onclick="setSuiteCat('${esc(c)}')">${c==='ALL'?'Všechny ('+cnt+')':esc(c)+' ('+cnt+')'}</button>`;
        }).join('');
      }

      const hiBox = document.getElementById('suite-highlights');
      if (hiBox) {
        if (!q && SUITE_CAT === 'ALL') {
          const flagshipList = visibleProducts.filter(p => pins.includes(p.id)).slice(0, 4);
          const listToUse = flagshipList.length ? flagshipList : visibleProducts.filter(p => p.flagship).slice(0, 4);
          const recentStrip = recents.length ? `
            <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap; margin-bottom:16px;">
              <span style="font-size:11.5px; font-weight:800; color:var(--dim); text-transform:uppercase;">Naposledy spuštěné:</span>
              ${recents.map(p => {
                const idx = ALL_PRODUCTS.indexOf(p);
                return `<button class="hx-btn hx-btn-sm" onclick="launchProduct(ALL_PRODUCTS[${idx}])" style="border-color:${p.c1}44;">
                  <span style="color:${p.c1}; display:inline-flex;">${vgSvg(p.ico, 14)}</span> ${esc(p.t)}
                </button>`;
              }).join('')}
            </div>` : '';
          hiBox.innerHTML = `
            <div class="lx-hd" style="margin-top:0;"><div class="lx-title">Připnuté & Klíčové služby</div><span class="hx-pill ac">Rychlý start</span></div>
            <div class="vg-flagship-grid">
              ${listToUse.map(p => {
                const idx = ALL_PRODUCTS.indexOf(p);
                return `<div class="vg-flagship-card" style="--brand-color:${p.c1};" onclick="launchProduct(ALL_PRODUCTS[${idx}])">
                  <div class="vg-app-logo" style="--brand-color:${p.c1}; --brand-color-2:${p.c2}; --brand-glow:${p.c1}44;">${vgSvg(p.ico, 22)}</div>
                  <div style="min-width:0;">
                    <div class="vg-app-brand" style="--brand-color:${p.c1};">${esc(p.brand)}</div>
                    <strong style="font-size:14px; display:block; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(p.t)}</strong>
                    <div style="font-size:11.5px; color:var(--muted); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(p.d)}</div>
                  </div>
                </div>`;
              }).join('')}
            </div>
            ${recentStrip}
          `;
        } else {
          hiBox.innerHTML = '';
        }
      }

      const filtered = visibleProducts.filter(p => {
        if (SUITE_CAT !== 'ALL' && p.cat !== SUITE_CAT) return false;
        if (!q) return true;
        return p.t.toLowerCase().includes(q) || p.d.toLowerCase().includes(q) || p.brand.toLowerCase().includes(q) || p.pitch.toLowerCase().includes(q) || p.cat.toLowerCase().includes(q);
      });

      const cats = [...new Set(filtered.map(p => p.cat))];
      const box = document.getElementById('allapps-container');
      if (!box) return;
      box.innerHTML = cats.map(c => {
        const items = filtered.filter(p => p.cat === c);
        return `<div class="lx-hd" style="margin-top:14px;"><div class="lx-title">${esc(c)} <span class="hx-pill ac">${items.length}</span></div></div>
          <div class="vg-app-grid ${SUITE_COMPACT?'compact':''}">
            ${items.map(p => {
              const idx = ALL_PRODUCTS.indexOf(p);
              const isPin = pins.includes(p.id);
              return `<div class="vg-app-card" style="--brand-color:${p.c1}; --brand-color-2:${p.c2}; --brand-glow:${p.c1}2b;" onmousemove="hxSpot(event, this)" onclick="launchProduct(ALL_PRODUCTS[${idx}])">
                <div>
                  <div class="vg-app-top">
                    <div class="vg-app-logo">${vgSvg(p.ico, 22)}</div>
                    <div class="vg-app-actions">
                      <span class="vg-badge-pro brand">${esc(p.badge)}</span>
                      <button class="vg-icon-btn ${isPin?'pinned':''}" title="Připnout" onclick="togglePin('${p.id}', event)">★</button>
                      <button class="vg-icon-btn" title="Detail služby" onclick="openServiceDetail('${p.id}', event)">i</button>
                    </div>
                  </div>
                  <div style="margin-top:12px;">
                    <div class="vg-app-brand">${esc(p.brand)}</div>
                    <div class="vg-app-title">${esc(p.t)}</div>
                    <div class="vg-app-pitch">${esc(SUITE_COMPACT ? p.d : p.pitch)}</div>
                  </div>
                </div>
                <div class="vg-app-foot">
                  <span>${p.type==='app' ? 'Nativní jádro' : (p.type==='page' ? 'Samostatná stránka' : (p.type==='frame' ? 'Integrované okno' : 'Balíček / Portál'))}</span>
                  <strong style="color:${p.c1};">Spustit →</strong>
                </div>
              </div>`;
            }).join('')}
          </div>`;
      }).join('') || '<div class="hx-card" style="color:var(--dim);">Žádná služba neodpovídá hledání.</div>';
    }

    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    function fmtBytes(n) {
      let v = Number(n || 0), u = ['B','KB','MB','GB','TB'], i = 0;
      while (v >= 1024 && i < u.length - 1) { v /= 1024; i++; }
      return (i < 2 ? v.toFixed(1) : v.toFixed(2)) + ' ' + u[i];
    }

    function playSfx() {
      if (!PREFS.sound_fx || !window.AudioContext) return;
      try {
        const ac = new AudioContext(), o = ac.createOscillator(), g = ac.createGain();
        o.type = 'sine'; o.frequency.value = 600; g.gain.value = 0.02;
        o.connect(g); g.connect(ac.destination); o.start(); o.stop(ac.currentTime + 0.03);
      } catch (e) {}
    }

    function toast(msg, err) {
      const box = document.getElementById('hx-toasts'), d = document.createElement('div');
      d.className = 'hx-toast';
      d.style.borderColor = err ? 'var(--danger)' : 'var(--ok)';
      d.textContent = (err ? 'Chyba: ' : '') + msg;
      box.appendChild(d);
      setTimeout(() => d.remove(), 3000);
    }

    function openModal(htmlStr, wide) {
      const m = document.getElementById('hx-modal');
      m.className = 'hx-modal' + (wide ? ' wide' : '');
      m.innerHTML = htmlStr;
      document.getElementById('hx-modal-bg').style.display = 'flex';
    }
    function closeModal() {
      document.getElementById('hx-modal-bg').style.display = 'none';
      document.getElementById('hx-modal').innerHTML = '';
    }

    function closeAllPopups(e) {
      if (e && e.target && e.target.closest && (e.target.closest('.hx-modal') || e.target.closest('.hx-drawer') || e.target.closest('.hx-omni-box') || e.target.closest('.hx-dock') || e.target.closest('.hx-topbar'))) return;
      const ctx = document.getElementById('vg-ctx');
      if (ctx) ctx.style.display = 'none';
    }

    function updateIsland(text, eqOn) {
      const txt = document.getElementById('island-txt');
      const eq = document.getElementById('island-eq');
      const isl = document.getElementById('hx-island');
      if (txt) txt.textContent = text;
      if (eq) eq.style.display = eqOn ? 'inline-flex' : 'none';
      if (isl) isl.classList.toggle('active', Boolean(eqOn));
    }

    function toggleDrawer() {
      document.getElementById('hx-drawer').classList.toggle('open');
      document.getElementById('hx-drawer-bg').classList.toggle('open');
      renderCcAudit();
    }

    function saveScratch(val) {
      localStorage.setItem('vg_cc_scratch', val || '');
    }

    function setTheme(t) {
      document.documentElement.setAttribute('data-theme', t);
      localStorage.setItem('vg_hx_theme', t);
      fetch('/api/v6/prefs', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ theme: t }) }).catch(() => {});
      playSfx(); toast('Motiv nastaven: ' + t);
    }

    function togglePref(k) {
      PREFS[k] = !PREFS[k];
      localStorage.setItem('vg_hx_' + k, PREFS[k] ? '1' : '0');
      applyPrefs();
      fetch('/api/v6/prefs', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ [k]: PREFS[k] }) }).catch(() => {});
    }

    function applyPrefs() {
      document.body.classList.toggle('reduce-motion', PREFS.reduce_motion);
      const sfx = document.getElementById('sw-sfx');
      const mot = document.getElementById('sw-motion');
      if (sfx) sfx.classList.toggle('on', PREFS.sound_fx);
      if (mot) mot.classList.toggle('on', PREFS.reduce_motion);
    }

    function openApp(id) {
      playSfx();
      ACTIVE_APP = id;
      closeFrameApp(true);
      document.getElementById('hx-stage').classList.remove('frame-mode');
      document.querySelectorAll('.hx-view').forEach(v => v.classList.toggle('active', v.id === 'v-' + id));
      document.querySelectorAll('.hx-dock-btn').forEach(b => b.classList.toggle('active', b.id === 'dk-' + id));

      try {
        if (id === 'hub' && typeof renderHub === 'function') renderHub();
        else if (id === 'allapps') renderAllApps(document.getElementById('allapps-q')?.value || '');
        else if (id === 'vfs' && typeof renderVfs === 'function') renderVfs();
        else if (id === 'notes' && typeof loadNotes === 'function') loadNotes();
        else if (id === 'kanban' && typeof loadKanban === 'function') loadKanban();
        else if (id === 'calendar' && typeof loadCalendar === 'function') loadCalendar();
        else if ((id === 'music' || id === 'cinema' || id === 'gallery') && typeof loadMedia === 'function') loadMedia();
        else if (id === 'studio' && typeof renderStSel === 'function') renderStSel();
        else if (id === 'admin' && typeof renderAdmin === 'function') renderAdmin();
      } catch (err) {
        console.warn('App open hook:', err);
      }
    }

    function openFrameApp(url, title) {
      playSfx();
      ACTIVE_APP = 'frame';
      document.querySelectorAll('.hx-view').forEach(v => v.classList.remove('active'));
      document.getElementById('hx-stage').classList.add('frame-mode');
      document.getElementById('hx-frame-wrap').classList.add('active');
      document.getElementById('hx-frame-title').textContent = title || url;
      document.getElementById('hx-frame-ext').href = url;
      document.getElementById('hx-frame').src = url;
    }

    function closeFrameApp(silent) {
      const fw = document.getElementById('hx-frame-wrap');
      if (fw) fw.classList.remove('active');
      const fr = document.getElementById('hx-frame');
      if (fr) fr.src = 'about:blank';
      document.getElementById('hx-stage').classList.remove('frame-mode');
      if (!silent) openApp('hub');
    }

    async function refreshBootstrap() {
      try {
        const r = await fetch('/api/bootstrap');
        if (r.ok) {
          const prevProf = BOOT.active_profile;
          BOOT = await r.json();
          if (!BOOT.active_profile && prevProf) BOOT.active_profile = prevProf;
          if (typeof renderHub === 'function') renderHub();
          if (ACTIVE_APP === 'allapps') renderAllApps(document.getElementById('allapps-q')?.value || '');
          else if (ACTIVE_APP === 'vfs' && typeof renderVfs === 'function') renderVfs();
          else if (ACTIVE_APP === 'admin' && typeof renderAdmin === 'function') renderAdmin();
        }
      } catch (e) {}
    }

    function renderCcAudit() {
      const el = document.getElementById('cc-audit');
      if (!el) return;
      el.innerHTML = (BOOT.audit_logs || []).slice(0, 12).map(l =>
        `<div style="padding:5px 0; border-bottom:1px solid var(--border);"><strong>${esc(l.actor)}</strong>: ${esc(l.detail)}</div>`
      ).join('') || 'Žádné události.';
    }

    async function logout() { await fetch('/api/auth/logout', { method: 'POST' }); location.reload(); }

    function startTelemetry() {
      const apply = (p) => {
        const c = p.current || {}, db = p.db || {};
        const setT = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };
        const cpu = (c.cpu_pct ?? 0) + '%';
        const ram = (c.ram_pct ?? 0) + '%';
        const net = `↓${c.net_rx_kb||0} ↑${c.net_tx_kb||0} KB/s`;
        const upMin = Math.floor((c.uptime_sec||0)/60) + 'm';

        setT('h-cpu', cpu);
        setT('h-ram', ram);
        setT('h-ram-sub', `${c.ram_used_mb||0}/${c.ram_total_mb||0} MB`);
        setT('h-peers', c.active_peers || 0);
        setT('h-net', net);
        setT('h-dbms', (db.query_ms ?? '-') + ' ms');
        setT('h-uptime', 'Uptime: ' + upMin);

        setT('tb-cpu', cpu);
        setT('tb-ram', ram);
        setT('cc-cpu', cpu);
        setT('cc-ram', ram);
        setT('cc-net', net);
        setT('cc-uptime', upMin);

        if (typeof setSvgGauge === 'function') {
          setSvgGauge('g-cpu', c.cpu_pct || 0);
          setSvgGauge('g-ram', c.ram_pct || 0);
        }
      };
      fetch('/api/telemetry/live').then(r => r.ok ? r.json() : null).then(d => { if (d) apply(d); }).catch(() => {});
      if (window.EventSource) {
        const es = new EventSource('/api/telemetry/stream');
        es.onmessage = (ev) => { try { apply(JSON.parse(ev.data)); } catch (e) {} };
      }
    }

    let OMNI = [], OMNI_I = 0;
    function openOmnibar() {
      document.getElementById('hx-omni-bg').style.display = 'flex';
      const inp = document.getElementById('hx-omni-inp');
      inp.value = ''; onOmni(''); inp.focus();
    }
    function closeOmnibar() { document.getElementById('hx-omni-bg').style.display = 'none'; }

    function onOmni(q) {
      q = (q || '').trim().toLowerCase();
      OMNI = ALL_PRODUCTS.filter(p => hasPerm(p.perm) && (!q || p.t.toLowerCase().includes(q) || p.d.toLowerCase().includes(q) || p.brand.toLowerCase().includes(q) || p.cat.toLowerCase().includes(q)))
        .map(p => ({ svg: vgSvg(p.ico, 16), c: p.c1, t: p.t, d: `${p.brand} • ${p.d}`, fn: () => launchProduct(p) }));

      if (hasPerm('vfs')) {
        (BOOT.files || []).filter(f => !f.trashed && (!q || f.name.toLowerCase().includes(q))).slice(0, 6).forEach(f => {
          OMNI.push({ svg: vgSvg('drive', 16), c: '#38BDF8', t: f.name, d: 'Soubor VFS', fn: () => { if (typeof openQuickLook === 'function') openQuickLook(f.id); else openApp('vfs'); } });
        });
      }

      const sysCmds = [
        { k:'motiv obsidian tmavy', svg: vgSvg('hub',16), c:'#6366F1', t:'Motiv: Obsidian (Tmavý)', d:'Přepnout barevné téma', fn: () => setTheme('obsidian') },
        { k:'motiv svetly light', svg: vgSvg('hub',16), c:'#0EA5E9', t:'Motiv: Světlý režim', d:'Přepnout barevné téma', fn: () => setTheme('light') },
        { k:'centrum panel nastaveni', svg: vgSvg('heal',16), c:'#10B981', t:'Otevřít Systémové centrum', d:'Telemetrie, rychlé poznámky & motivy', fn: () => toggleDrawer() }
      ];
      sysCmds.forEach(s => { if (!q || s.k.includes(q) || s.t.toLowerCase().includes(q)) OMNI.push(s); });

      OMNI = OMNI.slice(0, 22);
      OMNI_I = 0;
      document.getElementById('hx-omni-list').innerHTML = OMNI.map((it, i) =>
        `<div class="hx-omni-row ${i===0?'sel':''}" onclick="runOmni(${i})">
          <div style="display:flex; align-items:center; gap:10px; min-width:0;">
            <span style="width:28px; height:28px; border-radius:8px; display:grid; place-items:center; background:${it.c}22; color:${it.c}; flex-shrink:0;">${it.svg}</span>
            <div style="min-width:0;"><strong style="display:block;">${esc(it.t)}</strong><div style="font-size:11px; color:var(--muted); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(it.d||'')}</div></div>
          </div>
          <span class="hx-kbd">Enter</span>
        </div>`
      ).join('') || '<div style="padding:14px; color:var(--dim); text-align:center;">Nic nenalezeno</div>';
    }

    function omniKey(e) {
      if (e.key === 'ArrowDown') { e.preventDefault(); OMNI_I = (OMNI_I + 1) % Math.max(1, OMNI.length); renderOmniSel(); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); OMNI_I = (OMNI_I - 1 + OMNI.length) % Math.max(1, OMNI.length); renderOmniSel(); }
      else if (e.key === 'Enter' && OMNI[OMNI_I]) { e.preventDefault(); runOmni(OMNI_I); }
    }
    function renderOmniSel() { document.querySelectorAll('.hx-omni-row').forEach((r, i) => r.classList.toggle('sel', i === OMNI_I)); }
    function runOmni(i) { const it = OMNI[i]; closeOmnibar(); if (it) it.fn(); }

    document.addEventListener('keydown', (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); openOmnibar(); return; }
      if (e.key === 'Escape') { closeOmnibar(); closeModal(); return; }
      if (e.code === 'Space' && ACTIVE_APP === 'vfs' && window.VFS_SEL_ID && !['INPUT','TEXTAREA'].includes(document.activeElement?.tagName)) {
        e.preventDefault(); if (typeof openQuickLook === 'function') openQuickLook(window.VFS_SEL_ID);
      }
    });

    __APPS_CORE_JS__
    __APPS_MEDIA_JS__

    const th = localStorage.getItem('vg_hx_theme') || (BOOT.user && BOOT.user.theme) || 'obsidian';
    document.documentElement.setAttribute('data-theme', th);
    PREFS.sound_fx = localStorage.getItem('vg_hx_sound_fx') === '1';
    PREFS.reduce_motion = localStorage.getItem('vg_hx_reduce_motion') === '1';
    applyPrefs();
    applyProfilePermissions();
    const scratchEl = document.getElementById('cc-scratch');
    if (scratchEl) scratchEl.value = localStorage.getItem('vg_cc_scratch') || '';
    const cu = document.getElementById('cc-user');
    if (cu) cu.textContent = (BOOT.user && BOOT.user.username) || 'admin';
    openApp('hub');
    startTelemetry();
    setInterval(() => {
      if (!window.VB_AUDIO || window.VB_AUDIO.paused) {
        updateIsland('ONLINE • ' + new Date().toLocaleTimeString('cs-CZ', {hour:'2-digit', minute:'2-digit'}) + ' • ' + (BOOT.config?.node_id || 'master'), false);
      }
    }, 5000);
  </script>
</body>
</html>
"""


def register_os_v6_shell(app, ctx: Dict[str, Any]) -> None:
    return None
```
