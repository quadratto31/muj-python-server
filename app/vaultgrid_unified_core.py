import os
import sys
import json
import html
import sqlite3
import traceback
from typing import Dict, Any
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse


_IMPORT_ERROR_TRACE = ""
try:
    from app.os_v6_styles import OS_V6_CSS
    from app.os_v6_apps_core import APPS_CORE_HTML, APPS_CORE_JS
    from app.os_v6_apps_media import APPS_MEDIA_HTML, APPS_MEDIA_JS
    from app.os_v6_shell import HORIZON_SHELL_HTML
except Exception:
    _IMPORT_ERROR_TRACE = traceback.format_exc()
    OS_V6_CSS = ""
    APPS_CORE_HTML = ""
    APPS_CORE_JS = ""
    APPS_MEDIA_HTML = ""
    APPS_MEDIA_JS = ""
    HORIZON_SHELL_HTML = ""


LANDING_MARKETING_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>__INSTANCE__ — Soukromý Cloud, 4K Rodinné Kino & Vzdálené PC</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@500;600&display=swap" rel="stylesheet">
  <style>
    :root {
      --bg:#05070C; --card:#0D121E; --border:rgba(255,255,255,0.09);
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

    .nav { position:sticky; top:0; z-index:80; background:rgba(5,7,12,0.82); backdrop-filter:blur(22px); border-bottom:1px solid var(--border); }
    .nav-in { max-width:1220px; margin:0 auto; padding:14px 22px; display:flex; align-items:center; justify-content:space-between; gap:16px; }
    .brand { display:flex; align-items:center; gap:10px; font-weight:900; font-size:17px; letter-spacing:-0.02em; text-decoration:none; color:#fff; }
    .brand-logo { width:36px; height:36px; border-radius:10px; background:linear-gradient(135deg, var(--cyan), var(--indigo)); display:grid; place-items:center; box-shadow:0 8px 22px rgba(56,189,248,0.28); }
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

    .hero { padding:64px 0 42px; text-align:center; }
    .hero h1 { margin:18px auto 14px; max-width:880px; font-size:clamp(34px, 5.2vw, 62px); font-weight:900; letter-spacing:-0.035em; line-height:1.05; }
    .hero h1 span { background:linear-gradient(135deg, #F8FAFC 15%, var(--cyan) 60%, var(--amber) 100%); -webkit-background-clip:text; -webkit-text-fill-color:transparent; }
    .hero p { margin:0 auto 28px; max-width:670px; font-size:17px; color:var(--muted); line-height:1.6; }
    .hero-cta { display:flex; justify-content:center; gap:12px; flex-wrap:wrap; margin-bottom:44px; }

    .showcase { border-radius:26px; background:rgba(13,18,30,0.9); border:1px solid var(--border-hi); box-shadow:0 36px 90px rgba(0,0,0,0.78); overflow:hidden; text-align:left; margin-bottom:72px; }
    .sc-bar { display:flex; justify-content:space-between; align-items:center; padding:12px 18px; background:rgba(255,255,255,0.03); border-bottom:1px solid var(--border); flex-wrap:wrap; gap:10px; }
    .sc-tabs { display:flex; gap:6px; flex-wrap:wrap; }
    .sc-tab { padding:7px 13px; border-radius:9px; border:1px solid transparent; background:transparent; color:var(--muted); font-size:12.5px; font-weight:700; cursor:pointer; }
    .sc-tab.active { background:rgba(56,189,248,0.15); border-color:rgba(56,189,248,0.4); color:var(--cyan); }
    .sc-body { padding:28px; display:grid; grid-template-columns:1.1fr 1fr; gap:26px; align-items:center; }
    @media (max-width:860px) { .sc-body { grid-template-columns:1fr; } }
    .sc-mock { border-radius:18px; background:#070A12; border:1px solid var(--border); padding:18px; min-height:240px; }

    .sec-hd { text-align:center; margin-bottom:34px; }
    .sec-hd h2 { margin:8px 0 10px; font-size:clamp(26px,3.6vw,40px); font-weight:900; letter-spacing:-0.025em; }
    .sec-hd p { margin:0 auto; max-width:620px; color:var(--muted); font-size:15px; line-height:1.6; }

    .bento { display:grid; grid-template-columns:repeat(3, 1fr); gap:16px; margin-bottom:76px; }
    @media (max-width:960px) { .bento { grid-template-columns:1fr 1fr; } }
    @media (max-width:640px) { .bento { grid-template-columns:1fr; } }
    .b-card { padding:24px; border-radius:22px; background:var(--card); border:1px solid var(--border); transition:transform 0.22s var(--spring), border-color 0.2s; }
    .b-card:hover { transform:translateY(-4px); border-color:var(--border-hi); }
    .b-ico { width:44px; height:44px; border-radius:12px; display:grid; place-items:center; margin-bottom:14px; }
    .b-card h3 { margin:0 0 8px; font-size:17px; font-weight:800; }
    .b-card p { margin:0; font-size:13.5px; color:var(--muted); line-height:1.58; }

    .calc-box { border-radius:24px; padding:30px; background:linear-gradient(135deg, rgba(16,24,42,0.95), rgba(10,14,24,0.98)); border:1px solid var(--border-hi); margin-bottom:76px; display:grid; grid-template-columns:1.2fr 1fr; gap:26px; align-items:center; }
    @media (max-width:860px) { .calc-box { grid-template-columns:1fr; } }
    .calc-chk { display:flex; justify-content:space-between; align-items:center; padding:10px 14px; border-radius:12px; background:rgba(255,255,255,0.04); border:1px solid var(--border); margin-bottom:8px; cursor:pointer; font-size:13.5px; }

    .pricing { display:grid; grid-template-columns:repeat(4, 1fr); gap:15px; margin-bottom:76px; }
    @media (max-width:1020px) { .pricing { grid-template-columns:1fr 1fr; } }
    @media (max-width:600px) { .pricing { grid-template-columns:1fr; } }
    .p-card { padding:24px; border-radius:22px; background:var(--card); border:1px solid var(--border); display:flex; flex-direction:column; justify-content:space-between; gap:18px; }
    .p-card.pop { border-color:var(--amber); background:linear-gradient(180deg, rgba(229,160,13,0.09), var(--card) 55%); }
    .p-price { font-size:28px; font-weight:900; margin:6px 0; }
    .p-ul { list-style:none; padding:0; margin:0; font-size:13px; color:var(--muted); display:flex; flex-direction:column; gap:8px; }

    .faq { max-width:820px; margin:0 auto 76px; display:flex; flex-direction:column; gap:10px; }
    .faq-item { border-radius:16px; background:var(--card); border:1px solid var(--border); overflow:hidden; }
    .faq-q { width:100%; padding:16px 20px; background:none; border:none; color:#fff; font-weight:700; font-size:14.5px; text-align:left; cursor:pointer; display:flex; justify-content:space-between; align-items:center; }
    .faq-a { padding:0 20px 16px; color:var(--muted); font-size:13.5px; line-height:1.6; display:none; }
    .faq-item.open .faq-a { display:block; }

    .m-bg { position:fixed; inset:0; z-index:200; background:rgba(2,4,10,0.84); backdrop-filter:blur(14px); display:none; place-items:center; padding:16px; overflow-y:auto; }
    .m-bg.open { display:grid; }
    .m-box { width:min(440px,95vw); padding:28px; border-radius:24px; background:var(--card); border:1px solid var(--border-hi); box-shadow:0 30px 80px rgba(0,0,0,0.8); }
    .inp { width:100%; padding:11px 13px; border-radius:11px; background:#04060b; border:1px solid var(--border-hi); color:#fff; font-size:13.5px; margin-bottom:10px; outline:none; }
    .inp:focus { border-color:var(--cyan); }
    .err { display:none; padding:9px 12px; border-radius:10px; background:rgba(239,68,68,0.15); border:1px solid rgba(239,68,68,0.35); color:#FCA5A5; font-size:12.5px; margin-bottom:11px; text-align:center; }
    .pw-meter { height:5px; border-radius:99px; background:rgba(255,255,255,0.08); margin:-4px 0 10px; overflow:hidden; }
    .pw-bar { height:100%; width:0%; transition:width 0.2s, background 0.2s; }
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
          <p>Připoj jiné VaultGrid účty nebo vytvoř dětské profily. Nastav povinné PIN zámky při spuštění, věkové limity (0+–18+) a večerní zámek.</p>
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

    <section id="licence">
      <div class="sec-hd">
        <span class="pill">RODINNÉ & FIREMNÍ LICENCE</span>
        <h2>Vyber si licenci pro svou rodinu nebo server</h2>
        <p>Jednoduché licencování s jasným počtem profilů, rodičovskou kontrolou a bez poplatků za jednotlivé funkce.</p>
      </div>
      <div class="pricing">
        <div class="p-card">
          <div>
            <span class="pill">START</span><h3>Rodina Start</h3><div class="p-price">0 Kč</div>
            <ul class="p-ul"><li>✓ Až 4 rodinné profily</li><li>✓ PIN zámky & Dětský režim</li><li>✓ VaultMedia Kino & Hi-Fi</li><li>✓ 50 GB úložiště v ceně</li></ul>
          </div>
          <button class="btn" onclick="openAuth('register')">Začít zdarma</button>
        </div>
        <div class="p-card pop">
          <div>
            <span class="pill" style="color:var(--amber); border-color:rgba(229,160,13,0.4); background:rgba(229,160,13,0.14);">NEJOBLÍBENĚJŠÍ</span>
            <h3>Rodina Plus</h3><div class="p-price">199 Kč <span style="font-size:13px;color:var(--muted);">/měs</span></div>
            <ul class="p-ul"><li>✓ Až 8 rodinných profilů</li><li>✓ Večerka, denní limity & Media Studio</li><li>✓ 500 GB + 4MB Delta Sync</li><li>✓ TV dálkový ovladač & P2P PC</li></ul>
          </div>
          <button class="btn btn-amber" onclick="openAuth('register')">Zvolit Rodina Plus</button>
        </div>
        <div class="p-card">
          <div>
            <span class="pill">PRO 4K</span><h3>Rodina Pro 4K</h3><div class="p-price">399 Kč <span style="font-size:13px;color:var(--muted);">/měs</span></div>
            <ul class="p-ul"><li>✓ Až 15 profilů</li><li>✓ 2 TB úložiště + WORM zálohy</li><li>✓ Neomezené HTTPS Edge Tunely</li><li>✓ Prioritní TMDB & VaultDrop</li></ul>
          </div>
          <button class="btn btn-pri" onclick="openAuth('register')">Zvolit Pro 4K</button>
        </div>
        <div class="p-card">
          <div>
            <span class="pill">SERVER</span><h3>Titan Self-Hosted</h3><div class="p-price">Vlastní HW</div>
            <ul class="p-ul"><li>✓ Až 100 profilů na tvém stroji</li><li>✓ Neomezené disky (10 TB+)</li><li>✓ Docker + Caddy Auto-HTTPS</li><li>✓ Plná flotila uzlů</li></ul>
          </div>
          <button class="btn" onclick="openAuth('login')">Správa serveru</button>
        </div>
      </div>
    </section>

    <section id="faq">
      <div class="sec-hd"><h2>Časté otázky</h2></div>
      <div class="faq">
        <div class="faq-item open">
          <button class="faq-q" onclick="this.parentElement.classList.toggle('open')">Jak funguje ochrana dětí při otevření serveru? <span>+</span></button>
          <div class="faq-a">Po každém otevření prohlížeče vyžaduje systém výběr profilu (/profiles). Rodičovský profil je chráněn PINem nebo heslem, takže dítě se do něj nedostane a může vstoupit pouze do svého dětského profilu.</div>
        </div>
        <div class="faq-item">
          <button class="faq-q" onclick="this.parentElement.classList.toggle('open')">Mohu do rodiny přidat i jiný existující VaultGrid účet? <span>+</span></button>
          <div class="faq-a">Ano! V sekci Rodina (/family) můžeš připojit existující účet podle jména/e-mailu, založit členovi rovnou nový účet nebo vygenerovat pozvánkový kód (FAM-XXXXXX), který zadá v Nastavení účtu (/account).</div>
        </div>
      </div>
    </section>
  </main>

  <footer style="border-top:1px solid var(--border); padding:26px 22px; text-align:center; color:var(--dim); font-size:12.5px;">
    __INSTANCE__ • Soukromá cloudová a mediální platforma VaultGrid • Uzel <span class="mono">__NODE_ID__</span>
  </footer>

  <!-- LOGIN / ROZŠÍŘENÁ REGISTRACE MODÁL -->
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
          Nemáš ještě účet? <a href="#" style="color:var(--cyan); font-weight:700;" onclick="openAuth('register');return false;">Vytvořit účet</a>
        </div>
      </form>

      <form id="f-reg" style="display:none;" onsubmit="doRegister(event)">
        <input class="inp" id="r-name" placeholder="Celé jméno nebo název rodiny" required>
        <input class="inp" id="r-u" placeholder="Uživatelské jméno (bez mezer)" required>
        <input class="inp" id="r-email" type="email" placeholder="E-mail" required>
        <input class="inp" id="r-p" type="password" placeholder="Heslo (min. 6 znaků)" minlength="6" oninput="updatePwMeter(this.value)" required>
        <div class="pw-meter"><div class="pw-bar" id="pw-bar"></div></div>
        <input class="inp" id="r-p2" type="password" placeholder="Potvrzení hesla" minlength="6" required>
        <input class="inp mono" id="r-pin" type="password" inputmode="numeric" maxlength="8" placeholder="PIN zámek profilu Rodiče (doporučeno, např. 1234)">
        <input class="inp mono" id="r-invite" placeholder="Pozvánkový kód rodiny FAM-... (nepovinné)">
        <button class="btn btn-amber" style="width:100%;" id="r-btn" type="submit">Vytvořit účet a nastavit profil</button>
        <div style="text-align:center; margin-top:14px; font-size:12.5px; color:var(--muted);">
          Už máš účet? <a href="#" style="color:var(--cyan); font-weight:700;" onclick="openAuth('login');return false;">Přihlásit se</a>
        </div>
      </form>
    </div>
  </div>

  <script>
    const PREVIEWS = [
      { badge:'VAULTMEDIA 4K & TV', title:'Domácí kino nové generace s podporou TV ovladače', desc:'Automaticky rozpozná filmy i řady seriálů, stáhne české popisy a plakáty z TMDB, připojí titulky a nabídne vlastní 4K přehrávač.', points:['Navigace šipkami TV ovladače (10-Foot UI)','Automatické série S01E01 + odpočet dalšího dílu','Synchronizace titulků a časovač vypnutí'], mock:'<div style="display:flex;justify-content:space-between;margin-bottom:12px;"><strong style="color:#E5A00D;">VaultMedia • TV Režim</strong><span class="mono" style="font-size:11px;color:#22C55E;">4K HDR • CZ TIT</span></div><div style="display:grid;grid-template-columns:repeat(3,1fr);gap:10px;"><div style="aspect-ratio:2/3;border-radius:10px;background:linear-gradient(150deg,#1d2b45,#0b101b);border:2px solid #E5A00D;padding:10px;display:flex;align-items:flex-end;"><strong>Duna 2</strong></div><div style="aspect-ratio:2/3;border-radius:10px;background:linear-gradient(150deg,#2d1d3b,#0b101b);border:1px solid rgba(255,255,255,0.1);padding:10px;display:flex;align-items:flex-end;"><strong>Série S02</strong></div><div style="aspect-ratio:2/3;border-radius:10px;background:linear-gradient(150deg,#16322b,#0b101b);border:1px solid rgba(255,255,255,0.1);padding:10px;display:flex;align-items:flex-end;"><strong>Hi-Fi FLAC</strong></div></div>' },
      { badge:'RODINA & DĚTSKÁ KONTROLA', title:'Oddělené profily s PINy, věkovými limity a večerkou', desc:'Při každém otevření vyžaduje výběr profilu. Přidej do rodiny jiné VaultGrid účty, nahraj profilovky a chraň děti večerkou.', points:['Povinný výběr profilu & PIN zámek rodiče','Připojení více VaultGrid účtů do 1 rodiny','Věkové filtry 0+ až 18+ a denní časové limity'], mock:'<div style="display:flex;gap:12px;justify-content:center;padding:24px 0;"><div style="text-align:center;"><div style="width:62px;height:62px;border-radius:16px;background:linear-gradient(135deg,#38BDF8,#2563EB);display:grid;place-items:center;font-weight:900;font-size:22px;margin:0 auto 8px;">R</div><strong>Rodič</strong><div style="font-size:11px;color:#E5A00D;">PIN • Admin</div></div><div style="text-align:center;"><div style="width:62px;height:62px;border-radius:16px;background:linear-gradient(135deg,#22C55E,#059669);display:grid;place-items:center;font-weight:900;font-size:22px;margin:0 auto 8px;">E</div><strong>Ema (6+)</strong><div style="font-size:11px;color:#22C55E;">Dětský režim</div></div><div style="text-align:center;"><div style="width:62px;height:62px;border-radius:16px;background:linear-gradient(135deg,#A855F7,#6366F1);display:grid;place-items:center;font-weight:900;font-size:22px;margin:0 auto 8px;">T</div><strong>Teen (12+)</strong><div style="font-size:11px;color:#94A3B8;">Limit 120m</div></div></div>' },
      { badge:'VAULTDRIVE VFS 5.0', title:'Dual-Pane soubory, ZIP export a 4MB Delta Engine', desc:'Nahrávej 50GB videa po 4MB blocích bez pádu prohlížeče, sdílej soubory s heslem a expirací nebo připoj disk V:\\.', points:['Přesouvání mezi dvěma panely na 1 klik','Veřejný VaultDrop upload portál pro známé','WORM ochrana proti ransomwaru'], mock:'<div class="mono" style="font-size:12px;line-height:1.8;color:#94A3B8;"><div style="color:#38BDF8;">/Filmy & Seriály (4MB Delta)</div><div>├── Duna.2024.4K.mkv ............ <span style="color:#22C55E;">18.4 GB</span></div><div>├── Pohádky/ .................... <span style="color:#22C55E;">ZIP Ready</span></div><div>└── Faktury.vgenc ............... <span style="color:#E5A00D;">AES-256</span></div></div>' },
      { badge:'VAULTREMOTE P2P', title:'Vzdálená plocha 60 FPS přímo v prohlížeči', desc:'Spojení proudí napřímo (P2P WebRTC) mezi počítačem a telefonem nebo notebookem. Probudíš vypnuté PC přes Wake-on-LAN.', points:['Přímé P2P spojení s minimální latencí','Privacy Curtain — zhasne monitor doma','Edge HTTPS tunely pro domácí služby'], mock:'<div class="mono" style="font-size:12px;padding:12px;background:#03050A;border-radius:12px;border:1px solid rgba(56,189,248,0.3);"><div style="color:#22C55E;">● P2P WebRTC CONNECTED</div><div style="margin-top:8px;">FPS: 60 • RTT: 11 ms • Token: 14.2 Mbps</div><div style="color:#94A3B8;margin-top:6px;">Wake-on-LAN: READY | Tunnel: /t/home-nas</div></div>' }
    ];

    function showPreview(i, btn) {
      document.querySelectorAll('.sc-tab').forEach(b => b.classList.remove('active'));
      if (btn) btn.classList.add('active');
      const p = PREVIEWS[i];
      document.getElementById('sc-body').innerHTML = `
        <div><span class="pill" style="margin-bottom:10px;">${p.badge}</span><h3 style="margin:0 0 10px;font-size:23px;font-weight:900;">${p.title}</h3><p style="margin:0 0 14px;color:var(--muted);line-height:1.6;">${p.desc}</p><ul style="margin:0;padding-left:18px;color:#cbd5e1;font-size:13.5px;line-height:1.8;">${p.points.map(x=>`<li>${x}</li>`).join('')}</ul></div>
        <div class="sc-mock">${p.mock}</div>`;
    }
    showPreview(0);

    function recalc() {
      let sum = 0; document.querySelectorAll('.c-item:checked').forEach(c => sum += Number(c.value || 0));
      document.getElementById('calc-yr').textContent = (sum * 12).toLocaleString('cs-CZ') + ' Kč';
    }
    recalc();

    function updatePwMeter(v) {
      const bar = document.getElementById('pw-bar');
      let sc = 0;
      if (v.length >= 6) sc += 30;
      if (v.length >= 10) sc += 25;
      if (/[A-Z]/.test(v) && /[0-9]/.test(v)) sc += 25;
      if (/[^a-zA-Z0-9]/.test(v)) sc += 20;
      bar.style.width = sc + '%';
      bar.style.background = sc < 45 ? '#EF4444' : (sc < 75 ? '#F59E0B' : '#22C55E');
    }

    function openAuth(mode) {
      document.getElementById('auth-err').style.display = 'none';
      document.getElementById('f-login').style.display = mode === 'login' ? 'block' : 'none';
      document.getElementById('f-reg').style.display = mode === 'register' ? 'block' : 'none';
      document.getElementById('auth-title').textContent = mode === 'login' ? 'Přihlášení k VaultGrid' : 'Vytvořit účet';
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
      const p1 = document.getElementById('r-p').value, p2 = document.getElementById('r-p2').value;
      if (p1 !== p2) { err.textContent = 'Hesla se neshodují!'; err.style.display = 'block'; return; }
      err.style.display = 'none'; btn.disabled = true; btn.textContent = 'Zakládám účet...';
      try {
        const r = await fetch('/api/auth/register', {
          method:'POST', headers:{'Content-Type':'application/json'},
          body:JSON.stringify({
            display_name: document.getElementById('r-name').value,
            username: document.getElementById('r-u').value,
            email: document.getElementById('r-email').value,
            password: p1,
            pin: document.getElementById('r-pin').value.trim(),
            invite_code: document.getElementById('r-invite').value.trim()
          })
        });
        const d = await r.json().catch(()=>({}));
        if (r.ok) location.href = '/profiles';
        else { err.textContent = d.detail || 'Registrace se nezdařila'; err.style.display = 'block'; btn.disabled = false; btn.textContent = 'Vytvořit účet a nastavit profil'; }
      } catch (ex) { err.textContent = 'Chyba spojení'; err.style.display = 'block'; btn.disabled = false; btn.textContent = 'Vytvořit účet a nastavit profil'; }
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


def _get_main_mod():
    m = sys.modules.get("main") or sys.modules.get("__main__")
    if m is None:
        import main as m
    return m


def register_vaultgrid_unified_core(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    current_user = ctx["current_user"]
    require_user = ctx["require_user"]

    def _safe_bootstrap(user, request=None):
        _m = _get_main_mod()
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
                "created_at": t.get("created_at", ctx["now_iso"]()),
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

        hf_pool = getattr(_m, "HF_STORAGE_POOL", ["local"])
        sb_list = getattr(_m, "sb_list_users", lambda: [])

        return {
            "config": STATE.get("config", {}),
            "user": safe_user,
            "active_profile": active_profile,
            "prefs": user_prefs,
            "v6_favorites": STATE.get("v6_favorites", {}).get(uname, []),
            "supabase_connected": bool(ctx.get("supabase")),
            "hf_connected": bool(ctx.get("hf_api")),
            "hf_repo": hf_pool[0] if hf_pool else "local",
            "storage_used_bytes": sum(int(f.get("size_bytes", 0)) for f in STATE.get("files", []) if f.get("type") == "file" and not f.get("trashed")),
            "plans": ctx.get("PLANS", {}),
            "files": [f for f in STATE.get("files", []) if can_access(user, f)],
            "storage_pools": [{k: v for k, v in p.items() if k != "token"} for p in STATE.get("storage_pools", [])],
            "users": [{k: v for k, v in usr.items() if k != "password_hash"} for usr in sb_list()],
            "audit_logs": STATE.get("audit_logs", [])[:40],
            "fleet_nodes": STATE.get("fleet_nodes", {}),
            "api_tokens": tokens,
        }

    _m = _get_main_mod()
    _m.build_bootstrap = _safe_bootstrap

    @router.post("/api/auth/register")
    async def api_public_register(request: Request):
        _m = _get_main_mod()
        body = await request.json()
        uname = str(body.get("username") or "").strip().lower()
        disp = str(body.get("display_name") or uname).strip()[:60]
        email = str(body.get("email") or "").strip()
        pw = str(body.get("password") or "")
        pin = str(body.get("pin") or "").strip()
        invite_code = str(body.get("invite_code") or "").strip().upper()

        if len(uname) < 3 or not uname.replace("_", "").replace("-", "").isalnum():
            raise HTTPException(status_code=400, detail="Uživatelské jméno musí mít min. 3 znaky (písmena/čísla).")
        if len(pw) < 6:
            raise HTTPException(status_code=400, detail="Heslo musí mít alespoň 6 znaků.")
        if any(u["username"].lower() == uname for u in _m.sb_list_users()):
            raise HTTPException(status_code=409, detail="Toto uživatelské jméno je již obsazené.")

        created = _m.sb_create_user(uname, disp, pw, role="member", email=email)
        try:
            from app.family_core import _hash_pin
            nid = ctx.get("NODE_ID", "master")
            data_dir = os.getenv("DATA_DIR", "/data")
            if not os.path.isdir(data_dir) or not os.access(data_dir, os.W_OK):
                data_dir = "/tmp"
            db_path = os.path.join(data_dir, f"vaultgrid_ultra_{nid}.db")
            if invite_code:
                with sqlite3.connect(db_path, timeout=10) as conn:
                    conn.row_factory = sqlite3.Row
                    inv = conn.execute("SELECT * FROM family_invites WHERE code=?", (invite_code,)).fetchone()
                    if inv:
                        import uuid as _u
                        pid = f"prof_{_u.uuid4().hex[:8]}"
                        role = inv["role"]
                        conn.execute(
                            """INSERT INTO family_profiles (id, owner_username, name, role, avatar_c1, avatar_c2, linked_username, pin_hash, max_rating, kids_mode, can_upload_media, can_access_vfs, can_access_pc, can_manage_family, created_at)
                               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                            (pid, inv["family_owner"], disp, role, "#38BDF8", "#6366F1", uname, _hash_pin(pid, pin) if pin else "", inv["max_rating"], 1 if role == "kid" else 0, 1 if role == "parent" else 0, 1 if role != "kid" else 0, 0, 1 if role == "parent" else 0, ctx["now_iso"]()),
                        )
                        conn.execute("INSERT OR REPLACE INTO family_links (member_username, family_owner, profile_id, joined_at) VALUES (?,?,?,?)", (uname, inv["family_owner"], pid, ctx["now_iso"]()))
                        conn.execute("DELETE FROM family_invites WHERE code=?", (invite_code,))
                        conn.commit()
            elif hasattr(app.state, "get_user_family_owner"):
                fam_owner = app.state.get_user_family_owner(created)
                if pin:
                    with sqlite3.connect(db_path, timeout=10) as conn:
                        conn.row_factory = sqlite3.Row
                        row = conn.execute("SELECT id FROM family_profiles WHERE owner_username=? ORDER BY created_at ASC LIMIT 1", (fam_owner,)).fetchone()
                        if row:
                            conn.execute("UPDATE family_profiles SET pin_hash=? WHERE id=?", (_hash_pin(row["id"], pin), row["id"]))
                            conn.commit()
        except Exception:
            pass

        ctx["add_audit"](uname, "REGISTER", "INFO", "Nová registrace účtu")
        resp = JSONResponse({"ok": True, "username": uname})
        resp.set_cookie("vg_session", _m.sign_session(created["username"], created["role"]), httponly=True, samesite="lax", max_age=86400 * 7)
        resp.delete_cookie("vg_profile")
        return resp

    def _render_marketing_page() -> HTMLResponse:
        _m = _get_main_mod()
        def_name = getattr(_m, "DEFAULT_INSTANCE_NAME", "VaultGrid Cloud")
        nid = ctx.get("NODE_ID", "master")
        page = (
            LANDING_MARKETING_HTML
            .replace("__INSTANCE__", html.escape(STATE.get("config", {}).get("instance_name", def_name)))
            .replace("__NODE_ID__", html.escape(nid))
        )
        return HTMLResponse(page)

    app.router.routes[:] = [
        r for r in app.router.routes
        if not (getattr(r, "path", None) in ("/", "/welcome", "/api/bootstrap") and "GET" in (getattr(r, "methods", set()) or set()))
    ]

    @app.get("/api/bootstrap")
    def unified_bootstrap(request: Request):
        u = require_user(request)
        _m = _get_main_mod()
        sync_fn = getattr(_m, "sync_with_fleet_master", None)
        if sync_fn:
            try:
                sync_fn()
            except Exception:
                pass
        return _safe_bootstrap(u, request)

    @app.get("/welcome", response_class=HTMLResponse)
    def vaultgrid_welcome():
        return _render_marketing_page()

    @app.get("/", response_class=HTMLResponse)
    def vaultgrid_suite_index(request: Request):
        try:
            if not ctx.get("IS_MASTER_NODE", True) and not STATE.get("config", {}).get("setup_completed", False):
                return RedirectResponse(url="/setup", status_code=302)

            user = current_user(request)
            if not user:
                return _render_marketing_page()

            if _IMPORT_ERROR_TRACE:
                return HTMLResponse(
                    f"<pre style='color:#ef4444;background:#05070C;padding:30px;font-family:monospace;font-size:13px;'>"
                    f"<h1>Chyba importu os_v6_* modulů</h1>{html.escape(_IMPORT_ERROR_TRACE)}</pre>",
                    status_code=500,
                )

            boot = _safe_bootstrap(user, request)
            prof = boot.get("active_profile")
            # PŘÍSNÝ ZÁMEK: Pokud není vybrán aktivní profil s PINem/heslem, vždy přesměruj na /profiles!
            if hasattr(app.state, "get_active_profile") and prof is None:
                return RedirectResponse(url="/profiles?next=/", status_code=302)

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

            _m = _get_main_mod()
            def_name = getattr(_m, "DEFAULT_INSTANCE_NAME", "VaultGrid Cloud")
            nid = ctx.get("NODE_ID", "master")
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
