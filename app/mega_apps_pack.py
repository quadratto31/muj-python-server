import time
import uuid
import html
from typing import Dict, Any
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse

MEGA_APPS_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>VaultGrid Mega Apps Suite — 16 Nástrojů v 1</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
  <script src="https://cdnjs.cloudflare.com/ajax/libs/qrcodejs/1.0.0/qrcode.min.js"></script>
  <style>
    :root {
      --bg:#05070B; --panel:rgba(12,17,28,0.9); --elev:rgba(255,255,255,0.045);
      --border:rgba(255,255,255,0.09); --border-top:rgba(255,255,255,0.17);
      --accent:#38BDF8; --loxone:#69C350; --ok:#10B981; --danger:#EF4444;
      --text:#F8FAFC; --muted:#94A3B8; --dim:#64748B;
      --spring:cubic-bezier(0.22,1,0.36,1);
    }
    * { box-sizing:border-box; }
    body {
      margin:0; font-family:'Inter',sans-serif; background:var(--bg); color:var(--text);
      height:100vh; display:grid; grid-template-columns:260px 1fr; overflow:hidden;
      background-image:radial-gradient(circle at 15% 0%, rgba(56,189,248,0.12), transparent 45%),
                       radial-gradient(circle at 85% 100%, rgba(105,195,80,0.1), transparent 45%);
    }
    @media (max-width:860px) { body { grid-template-columns:1fr; grid-template-rows:auto 1fr; height:auto; overflow:auto; } }
    .mono { font-family:'JetBrains Mono',monospace; }

    .side {
      background:rgba(8,11,18,0.96); border-right:1px solid var(--border);
      padding:14px 10px; display:flex; flex-direction:column; overflow-y:auto;
    }
    .brand { font-size:15px; font-weight:900; padding:4px 8px 12px; display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid var(--border); margin-bottom:10px; }
    .nav-btn {
      display:flex; align-items:center; gap:9px; padding:8px 11px; border-radius:10px;
      color:var(--muted); font-size:12.5px; font-weight:600; cursor:pointer;
      border:1px solid transparent; background:transparent; width:100%; text-align:left;
      font-family:inherit; margin-bottom:2px; transition:0.16s var(--spring);
    }
    .nav-btn:hover { background:rgba(255,255,255,0.07); color:#fff; transform:translateX(2px); }
    .nav-btn.active { background:rgba(56,189,248,0.15); border-color:rgba(56,189,248,0.38); color:var(--accent); }

    .main { overflow-y:auto; padding:22px 24px 70px; }
    .app-pane { display:none; max-width:1080px; margin:0 auto; animation:popIn 0.24s var(--spring); }
    .app-pane.active { display:block; }
    @keyframes popIn { from { opacity:0; transform:translateY(8px); } to { opacity:1; transform:translateY(0); } }

    .card { background:var(--panel); border:1px solid var(--border); border-top-color:var(--border-top); border-radius:18px; padding:20px; margin-bottom:16px; backdrop-filter:blur(20px); }
    .grid-2 { display:grid; grid-template-columns:1fr 1fr; gap:14px; }
    .grid-3 { display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:12px; }
    @media (max-width:860px) { .grid-2 { grid-template-columns:1fr; } }

    .btn {
      display:inline-flex; align-items:center; justify-content:center; gap:6px;
      padding:8px 13px; border-radius:9px; border:1px solid var(--border-top);
      background:var(--elev); color:#fff; font-size:12.5px; font-weight:700;
      cursor:pointer; text-decoration:none; font-family:inherit; transition:0.15s;
    }
    .btn:hover { background:rgba(255,255,255,0.12); transform:translateY(-1px); }
    .btn-pri { background:linear-gradient(135deg, var(--accent), #6366F1); border:none; }
    .btn-lox { background:linear-gradient(135deg, var(--loxone), #10B981); border:none; color:#04070B; font-weight:800; }
    .btn-bad { background:rgba(239,68,68,0.18); border-color:rgba(239,68,68,0.4); color:#FCA5A5; }
    .btn-sm { padding:5px 10px; font-size:11.5px; border-radius:7px; }

    .inp, select, textarea {
      width:100%; padding:9px 11px; border-radius:9px; background:#030509;
      border:1px solid var(--border-top); color:#fff; font-size:13px; font-family:inherit; outline:none; margin-bottom:8px;
    }
    .inp:focus, textarea:focus { border-color:var(--accent); }
    .pill { display:inline-block; padding:3px 9px; border-radius:99px; font-size:11px; font-weight:700; background:rgba(56,189,248,0.15); color:var(--accent); }

    .calc-grid { display:grid; grid-template-columns:repeat(4,1fr); gap:7px; }
    .calc-btn { padding:14px; font-size:16px; font-weight:800; border-radius:11px; border:1px solid var(--border); background:var(--elev); color:#fff; cursor:pointer; }
    .calc-btn:hover { background:rgba(255,255,255,0.12); }
    .calc-btn.op { background:rgba(56,189,248,0.18); color:var(--accent); }
    .calc-btn.eq { background:linear-gradient(135deg, var(--loxone), #10B981); color:#04070B; }

    table.sheet { width:100%; border-collapse:collapse; }
    table.sheet th, table.sheet td { border:1px solid var(--border); padding:0; }
    table.sheet th { background:rgba(255,255,255,0.05); padding:6px; font-size:11px; color:var(--muted); }
    table.sheet input { width:100%; border:none; background:transparent; color:#fff; padding:7px; font-size:12.5px; outline:none; margin:0; }
    table.sheet input:focus { background:rgba(56,189,248,0.12); }

    .wb-canvas { width:100%; height:420px; background:#0F172A; border:1px solid var(--border-top); border-radius:14px; cursor:crosshair; touch-action:none; }
    .big-num { font-size:clamp(34px,5vw,56px); font-weight:900; letter-spacing:-0.02em; }
  </style>
</head>
<body>
  <aside class="side">
    <div class="brand">
      <span>🧩 Mega Apps (16)</span>
      <a class="btn btn-sm" href="/">OS</a>
    </div>
    <input class="inp" id="side-filter" placeholder="🔍 Hledat appku..." oninput="filterMegaNav(this.value)" style="margin-bottom:8px;">
    <div id="mega-nav">
      <button class="nav-btn active" data-app="calc" onclick="goMega('calc', this)">🧮 Kalkulačka & DPH</button>
      <button class="nav-btn" data-app="pomo" onclick="goMega('pomo', this)">⏱️ Pomodoro & Stopky</button>
      <button class="nav-btn" data-app="clock" onclick="goMega('clock', this)">🌍 Světový Čas</button>
      <button class="nav-btn" data-app="color" onclick="goMega('color', this)">🎨 Color & Gradient</button>
      <button class="nav-btn" data-app="qr" onclick="goMega('qr', this)">📱 QR & SPAYD Platba</button>
      <button class="nav-btn" data-app="conv" onclick="goMega('conv', this)">📏 Převodník Jednotek</button>
      <button class="nav-btn" data-app="sheet" onclick="goMega('sheet', this)">📊 Mini-Excel Tabulky</button>
      <button class="nav-btn" data-app="text" onclick="goMega('text', this)">✍️ Text & Regex Tester</button>
      <button class="nav-btn" data-app="gen" onclick="goMega('gen', this)">🎲 UUID, Hesla & Kolo</button>
      <button class="nav-btn" data-app="net" onclick="goMega('net', this)">💻 Síť & Ping Diag</button>
      <button class="nav-btn" data-app="voice" onclick="goMega('voice', this)">🎙️ Hlasový Záznamník</button>
      <button class="nav-btn" data-app="draw" onclick="goMega('draw', this)">🖊️ Kreslicí Whiteboard</button>
      <button class="nav-btn" data-app="img" onclick="goMega('img', this)">🖼️ Image Kompresor</button>
      <button class="nav-btn" data-app="inv" onclick="goMega('inv', this)">🧾 Generátor Faktur</button>
      <button class="nav-btn" data-app="type" onclick="goMega('type', this)">⌨️ Test psaní (WPM)</button>
      <button class="nav-btn" data-app="budget" onclick="goMega('budget', this)">📈 Osobní Rozpočet</button>
    </div>
  </aside>

  <main class="main">
    <!-- 1. KALKULAČKA & DPH -->
    <section class="app-pane active" id="mp-calc">
      <h2>🧮 Vědecká & DPH Kalkulačka</h2>
      <div class="grid-2">
        <div class="card">
          <input class="inp mono" id="c-disp" value="0" style="font-size:28px; text-align:right; font-weight:800; padding:14px;" readonly>
          <div class="calc-grid">
            <button class="calc-btn op" onclick="cClear()">C</button>
            <button class="calc-btn op" onclick="cPush('(')">(</button>
            <button class="calc-btn op" onclick="cPush(')')">)</button>
            <button class="calc-btn op" onclick="cPush('/')">÷</button>
            <button class="calc-btn" onclick="cPush('7')">7</button>
            <button class="calc-btn" onclick="cPush('8')">8</button>
            <button class="calc-btn" onclick="cPush('9')">9</button>
            <button class="calc-btn op" onclick="cPush('*')">×</button>
            <button class="calc-btn" onclick="cPush('4')">4</button>
            <button class="calc-btn" onclick="cPush('5')">5</button>
            <button class="calc-btn" onclick="cPush('6')">6</button>
            <button class="calc-btn op" onclick="cPush('-')">−</button>
            <button class="calc-btn" onclick="cPush('1')">1</button>
            <button class="calc-btn" onclick="cPush('2')">2</button>
            <button class="calc-btn" onclick="cPush('3')">3</button>
            <button class="calc-btn op" onclick="cPush('+')">+</button>
            <button class="calc-btn" onclick="cPush('0')">0</button>
            <button class="calc-btn" onclick="cPush('.')">.</button>
            <button class="calc-btn op" onclick="cBack()">⌫</button>
            <button class="calc-btn eq" onclick="cEval()">=</button>
          </div>
        </div>
        <div class="card">
          <h3 style="margin-top:0;">💰 DPH & Složený úrok</h3>
          <label style="font-size:12px; color:var(--muted);">Částka (Kč)</label>
          <input class="inp mono" id="dph-val" type="number" value="1000" oninput="calcDph()">
          <select id="dph-rate" onchange="calcDph()">
            <option value="21">DPH 21 % (Základní)</option>
            <option value="12">DPH 12 % (Snížená)</option>
            <option value="0">0 % (Neplátce)</option>
          </select>
          <div id="dph-out" class="mono" style="font-size:13px; color:var(--loxone); line-height:1.9;"></div>
        </div>
      </div>
    </section>

    <!-- 2. POMODORO & STOPKY -->
    <section class="app-pane" id="mp-pomo">
      <h2>⏱️ Pomodoro Focus, Časovač & Stopky</h2>
      <div class="grid-2">
        <div class="card" style="text-align:center;">
          <span class="pill">POMODORO FOKUS</span>
          <div class="big-num mono" id="pomo-disp" style="margin:14px 0; color:var(--loxone);">25:00</div>
          <div style="display:flex; gap:8px; justify-content:center; flex-wrap:wrap;">
            <button class="btn btn-lox" onclick="pomoToggle()" id="pomo-btn">▶️ Start</button>
            <button class="btn" onclick="pomoSet(25)">25m Práce</button>
            <button class="btn" onclick="pomoSet(5)">5m Pauza</button>
            <button class="btn" onclick="pomoSet(15)">15m Pauza</button>
          </div>
          <div style="margin-top:12px; font-size:12.5px; color:var(--muted);">Dokončených cyklů dnes: <strong id="pomo-cnt">0</strong></div>
        </div>
        <div class="card" style="text-align:center;">
          <span class="pill">STOPKY</span>
          <div class="big-num mono" id="sw-disp" style="margin:14px 0; color:var(--accent);">00:00.0</div>
          <div style="display:flex; gap:8px; justify-content:center;">
            <button class="btn btn-pri" onclick="swToggle()" id="sw-btn">▶️ Start</button>
            <button class="btn" onclick="swLap()">🏁 Kolo</button>
            <button class="btn btn-bad" onclick="swReset()">Reset</button>
          </div>
          <div id="sw-laps" class="mono" style="margin-top:12px; font-size:12px; color:var(--muted); max-height:140px; overflow-y:auto;"></div>
        </div>
      </div>
    </section>

    <!-- 3. SVĚTOVÝ ČAS -->
    <section class="app-pane" id="mp-clock">
      <h2>🌍 Světový Čas (Živě)</h2>
      <div class="grid-3" id="clock-grid"></div>
    </section>

    <!-- 4. COLOR & GRADIENT STUDIO -->
    <section class="app-pane" id="mp-color">
      <h2>🎨 Color & CSS Gradient Studio</h2>
      <div class="card">
        <div id="grad-prev" style="height:170px; border-radius:16px; margin-bottom:14px; border:1px solid var(--border-top);"></div>
        <div class="grid-3">
          <div><label>Barva 1</label><input type="color" id="col1" value="#38bdf8" oninput="drawGrad()" style="width:100%;height:42px;border:none;background:none;"></div>
          <div><label>Barva 2</label><input type="color" id="col2" value="#69c350" oninput="drawGrad()" style="width:100%;height:42px;border:none;background:none;"></div>
          <div><label>Úhel (°)</label><input type="range" id="col-ang" min="0" max="360" value="135" oninput="drawGrad()" style="width:100%;margin-top:14px;"></div>
        </div>
        <input class="inp mono" id="grad-css" readonly onclick="this.select(); navigator.clipboard.writeText(this.value);">
      </div>
    </section>

    <!-- 5. QR & SPAYD -->
    <section class="app-pane" id="mp-qr">
      <h2>📱 QR Kód & Česká Bankovní SPAYD Platba</h2>
      <div class="grid-2">
        <div class="card">
          <select id="qr-mode" onchange="drawMegaQr()">
            <option value="spayd">🏦 Česká QR Platba (SPAYD)</option>
            <option value="text">🔗 Text / URL / Wi-Fi</option>
          </select>
          <div id="qr-spayd-fields">
            <input class="inp mono" id="mqr-acc" value="123456789/0800" placeholder="Účet (123456789/0800 nebo IBAN)" oninput="drawMegaQr()">
            <input class="inp mono" id="mqr-amt" type="number" value="250" placeholder="Částka (Kč)" oninput="drawMegaQr()">
            <input class="inp" id="mqr-msg" value="VaultGrid Platba" placeholder="Zpráva pro příjemce" oninput="drawMegaQr()">
          </div>
          <div id="qr-text-fields" style="display:none;">
            <textarea class="inp" id="mqr-txt" rows="3" placeholder="https://..." oninput="drawMegaQr()"></textarea>
          </div>
        </div>
        <div class="card" style="text-align:center;">
          <div style="background:#fff; padding:14px; border-radius:14px; display:inline-block;" id="mqr-box"></div>
          <div class="mono" id="mqr-str" style="font-size:11px; color:var(--muted); margin-top:10px; word-break:break-all;"></div>
        </div>
      </div>
    </section>

    <!-- 6. PŘEVODNÍK JEDNOTEK -->
    <section class="app-pane" id="mp-conv">
      <h2>📏 Univerzální Převodník Jednotek</h2>
      <div class="card">
        <div class="grid-3">
          <select id="cv-cat" onchange="initConv()">
            <option value="len">Délka (m / km / cm / míle)</option>
            <option value="wt">Hmotnost (kg / g / t / lb)</option>
            <option value="temp">Teplota (°C / °F / K)</option>
            <option value="data">Data (MB / GB / TB / KB)</option>
          </select>
          <input class="inp mono" id="cv-val" type="number" value="1" oninput="runConv()">
          <select id="cv-from" onchange="runConv()"></select>
        </div>
        <div id="cv-out" class="grid-3" style="margin-top:10px;"></div>
      </div>
    </section>

    <!-- 7. MINI-EXCEL TABULKY -->
    <section class="app-pane" id="mp-sheet">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
        <h2>📊 Mini-Excel Tabulkový Procesor</h2>
        <div style="display:flex; gap:7px;">
          <button class="btn btn-lox" onclick="calcSheet()">∑ Spočítat SUM / AVG</button>
          <button class="btn" onclick="exportSheetCsv()">⬇️ Export CSV</button>
          <button class="btn btn-bad" onclick="clearSheet()">Vyčistit</button>
        </div>
      </div>
      <div class="card" style="overflow-x:auto;">
        <table class="sheet" id="sheet-tbl"></table>
        <div class="mono" id="sheet-stats" style="margin-top:10px; font-size:12.5px; color:var(--loxone);"></div>
      </div>
    </section>

    <!-- 8. TEXT & REGEX TESTER -->
    <section class="app-pane" id="mp-text">
      <h2>✍️ Text Analyzer & Live Regex Tester</h2>
      <div class="grid-2">
        <div class="card">
          <textarea class="inp" id="tx-in" rows="7" placeholder="Vlož sem libovolný text..." oninput="analyzeText()"></textarea>
          <div style="display:flex; gap:6px; flex-wrap:wrap; margin-bottom:10px;">
            <button class="btn btn-sm" onclick="txCase('up')">VELKÁ</button>
            <button class="btn btn-sm" onclick="txCase('low')">malá</button>
            <button class="btn btn-sm" onclick="txCase('trim')">Oříznout mezery</button>
            <button class="btn btn-sm" onclick="txCase('dedup')">Unikátní řádky</button>
          </div>
          <div class="mono" id="tx-stats" style="font-size:12.5px; color:var(--accent);"></div>
        </div>
        <div class="card">
          <label>Regex vzor (bez lomítek)</label>
          <input class="inp mono" id="rx-pat" value="[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}" oninput="analyzeText()">
          <label>Nalezené shody:</label>
          <div id="rx-out" class="mono" style="background:#030509; padding:12px; border-radius:10px; min-height:140px; max-height:220px; overflow-y:auto; font-size:12px; color:var(--loxone);"></div>
        </div>
      </div>
    </section>
MEGA_APPS_HTML += r"""
    <!-- 9. UUID, HESLA & ROZHODOVAČ -->
    <section class="app-pane" id="mp-gen">
      <h2>🎲 Generátor UUID, Hesel & Rozhodovač</h2>
      <div class="grid-3">
        <div class="card">
          <h3>🔑 Silné heslo</h3>
          <input class="inp mono" id="gn-pw" readonly>
          <input type="range" id="gn-len" min="8" max="64" value="22" oninput="genMegaPw()">
          <button class="btn btn-lox" style="width:100%;" onclick="genMegaPw()">Generovat</button>
        </div>
        <div class="card">
          <h3>🆔 UUID v4</h3>
          <input class="inp mono" id="gn-uuid" readonly>
          <button class="btn btn-pri" style="width:100%;" onclick="genUuid()">Nové UUID</button>
        </div>
        <div class="card">
          <h3>🎯 Kolo výběru</h3>
          <input class="inp" id="gn-opts" value="Pizza, Sushi, Burger, Salát">
          <div class="big-num" id="gn-res" style="font-size:24px; color:var(--loxone); margin:6px 0;">?</div>
          <button class="btn btn-lox" style="width:100%;" onclick="spinChoice()">Roztočit</button>
        </div>
      </div>
    </section>

    <!-- 10. SÍŤ & PING DIAGNOSTIKA -->
    <section class="app-pane" id="mp-net">
      <h2>💻 Síťová & Systémová Diagnostika</h2>
      <div class="grid-2">
        <div class="card">
          <h3 style="margin-top:0;">Ping test na VaultGrid Server</h3>
          <div class="big-num mono" id="ping-val" style="color:var(--loxone);">-- ms</div>
          <button class="btn btn-pri" onclick="runPing()">⚡ Otestovat odezvu serveru</button>
        </div>
        <div class="card">
          <h3 style="margin-top:0;">Informace o zařízení & IP</h3>
          <div id="net-info" class="mono" style="font-size:12px; color:var(--muted); line-height:1.8;">Načítám...</div>
        </div>
      </div>
    </section>

    <!-- 11. HLASOVÝ ZÁZNAMNÍK -->
    <section class="app-pane" id="mp-voice">
      <h2>🎙️ Hlasový Záznamník (Voice Memo)</h2>
      <div class="card" style="text-align:center;">
        <div id="vc-state" style="font-size:14px; color:var(--muted); margin-bottom:12px;">Připraven k nahrávání (běží lokálně v prohlížeči)</div>
        <div style="display:flex; gap:10px; justify-content:center; margin-bottom:14px;">
          <button class="btn btn-lox" id="vc-start" onclick="vcStart()">⏺️ Začít nahrávat</button>
          <button class="btn btn-bad" id="vc-stop" onclick="vcStop()" disabled>⏹️ Zastavit</button>
        </div>
        <audio id="vc-audio" controls style="width:100%; max-width:500px; display:none; margin:0 auto 10px;"></audio>
        <a id="vc-dl" class="btn btn-pri" style="display:none;" download="vaultgrid-memo.webm">⬇️ Stáhnout nahrávku (.webm)</a>
      </div>
    </section>

    <!-- 12. KRESLICÍ WHITEBOARD -->
    <section class="app-pane" id="mp-draw">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:10px;">
        <h2 style="margin:0;">🖊️ Kreslicí Whiteboard</h2>
        <div style="display:flex; gap:8px; align-items:center; flex-wrap:wrap;">
          <input type="color" id="wb-col" value="#38bdf8" style="width:36px; height:32px; border:none; background:none;">
          <input type="range" id="wb-sz" min="1" max="24" value="4" style="width:90px;">
          <button class="btn btn-sm" onclick="wbEraser()">Guma</button>
          <button class="btn btn-sm btn-bad" onclick="wbClear()">Smazat</button>
          <button class="btn btn-sm btn-lox" onclick="wbSave()">⬇️ Uložit PNG</button>
        </div>
      </div>
      <canvas class="wb-canvas" id="wb-canvas" width="1000" height="420"></canvas>
    </section>

    <!-- 13. IMAGE KOMPRESOR & RESIZER -->
    <section class="app-pane" id="mp-img">
      <h2>🖼️ Image Kompresor & Resizer (100% lokálně)</h2>
      <div class="card">
        <div class="grid-3">
          <input type="file" id="im-file" accept="image/*" class="inp">
          <select id="im-fmt"><option value="image/webp">WebP (Nejmenší)</option><option value="image/jpeg">JPEG</option><option value="image/png">PNG</option></select>
          <input class="inp" id="im-w" type="number" value="1280" placeholder="Max šířka (px)">
        </div>
        <label style="font-size:12px; color:var(--muted);">Kvalita komprese: <strong id="im-qlbl">80%</strong></label>
        <input type="range" id="im-q" min="20" max="100" value="80" oninput="document.getElementById('im-qlbl').textContent=this.value+'%'" style="width:100%; margin:6px 0 12px;">
        <button class="btn btn-lox" onclick="compressImage()">⚡ Zkomprimovat & Připravit ke stažení</button>
        <div id="im-out" style="margin-top:14px;"></div>
      </div>
    </section>

    <!-- 14. GENERÁTOR FAKTUR DO PDF -->
    <section class="app-pane" id="mp-inv">
      <h2>🧾 Generátor Faktur (PDF + QR Platba)</h2>
      <div class="grid-2">
        <div class="card">
          <input class="inp" id="iv-sup" placeholder="Dodavatel (Jméno / Firma, IČO)" value="Tomáš Novák, IČO: 12345678">
          <input class="inp" id="iv-cli" placeholder="Odběratel (Jméno / Firma)" value="Klient s.r.o.">
          <input class="inp mono" id="iv-acc" placeholder="Účet (123456789/0800)" value="123456789/0800">
          <input class="inp" id="iv-num" placeholder="Číslo faktury / VS" value="2026001">
          <input class="inp" id="iv-item" placeholder="Položka" value="IT Konzultace a nastavení cloudu">
          <input class="inp mono" id="iv-price" type="number" value="2500" placeholder="Cena (Kč)">
          <button class="btn btn-lox" style="width:100%;" onclick="renderInvoice()">🧾 Vygenerovat & Vytisknout PDF</button>
        </div>
        <div class="card" id="iv-prev" style="background:#fff; color:#0f172a; min-height:280px;">
          <div style="color:#64748b;">Klikni na Vygenerovat fakturu vlevo.</div>
        </div>
      </div>
    </section>

    <!-- 15. TEST RYCHLOSTI PSANÍ (WPM) -->
    <section class="app-pane" id="mp-type">
      <h2>⌨️ Test rychlosti psaní (WPM)</h2>
      <div class="card">
        <div id="ty-target" style="font-size:17px; color:var(--muted); margin-bottom:12px; line-height:1.6;"></div>
        <textarea class="inp" id="ty-in" rows="3" placeholder="Začni opisovat text výše (časovač se spustí automaticky)..." oninput="onTypeInput()"></textarea>
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
          <div class="mono" id="ty-stats" style="font-size:15px; color:var(--loxone);">0 WPM • Přesnost: 100%</div>
          <button class="btn btn-sm" onclick="resetTyping()">🔄 Nový text</button>
        </div>
      </div>
    </section>

    <!-- 16. OSOBNÍ ROZPOČET -->
    <section class="app-pane" id="mp-budget">
      <h2>📈 Osobní Rozpočet & Cashflow</h2>
      <div class="grid-2">
        <div class="card">
          <select id="bg-type"><option value="in">🟢 Příjem</option><option value="out">🔴 Výdaj</option></select>
          <input class="inp" id="bg-lbl" placeholder="Popis (např. Výplata, Nájem, Nákup)">
          <input class="inp mono" id="bg-amt" type="number" placeholder="Částka (Kč)">
          <button class="btn btn-lox" style="width:100%;" onclick="addBudgetItem()">➕ Přidat záznam</button>
        </div>
        <div class="card">
          <div style="display:flex; justify-content:space-between; font-size:15px; margin-bottom:12px;">
            <span>Příjmy: <strong style="color:var(--loxone);" id="bg-in-sum">0 Kč</strong></span>
            <span>Výdaje: <strong style="color:#f87171;" id="bg-out-sum">0 Kč</strong></span>
            <span>Zůstatek: <strong style="color:var(--accent);" id="bg-bal">0 Kč</strong></span>
          </div>
          <div style="height:12px; border-radius:99px; background:rgba(239,68,68,0.45); overflow:hidden; margin-bottom:12px;">
            <div id="bg-bar" style="height:100%; background:var(--loxone); width:50%;"></div>
          </div>
          <div id="bg-list" style="max-height:220px; overflow-y:auto;"></div>
        </div>
      </div>
    </section>
  </main>

  <script>
    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    function goMega(id, btn) {
      document.querySelectorAll('.app-pane').forEach(p => p.classList.remove('active'));
      document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
      document.getElementById('mp-' + id).classList.add('active');
      if (btn) btn.classList.add('active');
      if (id === 'qr') drawMegaQr();
      if (id === 'net') loadNetInfo();
    }
    function filterMegaNav(q) {
      q = (q || '').toLowerCase();
      document.querySelectorAll('#mega-nav .nav-btn').forEach(b => {
        b.style.display = (!q || b.textContent.toLowerCase().includes(q)) ? 'flex' : 'none';
      });
    }

    // 1. KALKULAČKA & DPH
    let cExpr = '0';
    function cUpd() { document.getElementById('c-disp').value = cExpr; }
    function cClear() { cExpr = '0'; cUpd(); }
    function cPush(ch) { cExpr = cExpr === '0' ? ch : cExpr + ch; cUpd(); }
    function cBack() { cExpr = cExpr.length > 1 ? cExpr.slice(0, -1) : '0'; cUpd(); }
    function cEval() {
      try {
        if (!/^[0-9+\-*/().\s]+$/.test(cExpr)) throw new Error();
        cExpr = String(Function('"use strict";return (' + cExpr + ')')());
      } catch (e) { cExpr = 'Chyba'; }
      cUpd();
    }
    function calcDph() {
      const v = Number(document.getElementById('dph-val').value || 0);
      const r = Number(document.getElementById('dph-rate').value || 21);
      const withDph = v * (1 + r / 100);
      const withoutDph = v / (1 + r / 100);
      document.getElementById('dph-out').innerHTML =
        `Základ ${v.toFixed(2)} Kč + ${r}% DPH = <strong>${withDph.toFixed(2)} Kč</strong><br>` +
        `Pokud je ${v.toFixed(2)} Kč s DPH → základ je <strong>${withoutDph.toFixed(2)} Kč</strong><br>` +
        `Výše daně: ${(withDph - v).toFixed(2)} Kč`;
    }
    calcDph();

    // 2. POMODORO & STOPKY
    let pomoSec = 1500, pomoInt = null, pomoCnt = Number(localStorage.getItem('vg_pomo') || 0);
    document.getElementById('pomo-cnt').textContent = pomoCnt;
    function pomoDraw() { document.getElementById('pomo-disp').textContent = `${String(Math.floor(pomoSec/60)).padStart(2,'0')}:${String(pomoSec%60).padStart(2,'0')}`; }
    function pomoSet(m) { clearInterval(pomoInt); pomoInt = null; pomoSec = m * 60; pomoDraw(); document.getElementById('pomo-btn').textContent = '▶️ Start'; }
    function pomoToggle() {
      if (pomoInt) { clearInterval(pomoInt); pomoInt = null; document.getElementById('pomo-btn').textContent = '▶️ Start'; return; }
      document.getElementById('pomo-btn').textContent = '⏸️ Pauza';
      pomoInt = setInterval(() => {
        if (pomoSec > 0) { pomoSec--; pomoDraw(); }
        else {
          clearInterval(pomoInt); pomoInt = null; pomoCnt++;
          localStorage.setItem('vg_pomo', pomoCnt);
          document.getElementById('pomo-cnt').textContent = pomoCnt;
          alert('⏰ Pomodoro dokončeno!');
        }
      }, 1000);
    }
    let swMs = 0, swInt = null;
    function swDraw() { const s = swMs / 1000; document.getElementById('sw-disp').textContent = `${String(Math.floor(s/60)).padStart(2,'0')}:${String(Math.floor(s%60)).padStart(2,'0')}.${Math.floor((swMs%1000)/100)}`; }
    function swToggle() {
      if (swInt) { clearInterval(swInt); swInt = null; document.getElementById('sw-btn').textContent = '▶️ Start'; return; }
      const t0 = Date.now() - swMs;
      document.getElementById('sw-btn').textContent = '⏸️ Pauza';
      swInt = setInterval(() => { swMs = Date.now() - t0; swDraw(); }, 100);
    }
    function swLap() { document.getElementById('sw-laps').innerHTML = `<div>🏁 ${document.getElementById('sw-disp').textContent}</div>` + document.getElementById('sw-laps').innerHTML; }
    function swReset() { clearInterval(swInt); swInt = null; swMs = 0; swDraw(); document.getElementById('sw-laps').innerHTML = ''; document.getElementById('sw-btn').textContent = '▶️ Start'; }

    // 3. SVĚTOVÝ ČAS
    const ZONES = [['🇨🇿 Praha','Europe/Prague'],['🇬🇧 Londýn','Europe/London'],['🇺🇸 New York','America/New_York'],['🇺🇸 Los Angeles','America/Los_Angeles'],['🇯🇵 Tokio','Asia/Tokyo'],['🇦🇺 Sydney','Australia/Sydney']];
    function drawClocks() {
      const n = new Date();
      document.getElementById('clock-grid').innerHTML = ZONES.map(([lbl, tz]) => `
        <div class="card" style="text-align:center;">
          <div style="font-size:13px; color:var(--muted);">${lbl}</div>
          <div class="mono" style="font-size:28px; font-weight:900; margin:6px 0; color:var(--accent);">${n.toLocaleTimeString('cs-CZ',{timeZone:tz})}</div>
          <div style="font-size:11.5px; color:var(--dim);">${n.toLocaleDateString('cs-CZ',{timeZone:tz})}</div>
        </div>`).join('');
    }
    drawClocks(); setInterval(drawClocks, 1000);

    // 4. COLOR STUDIO
    function drawGrad() {
      const c1 = document.getElementById('col1').value, c2 = document.getElementById('col2').value, a = document.getElementById('col-ang').value;
      const css = `linear-gradient(${a}deg, ${c1}, ${c2})`;
      document.getElementById('grad-prev').style.background = css;
      document.getElementById('grad-css').value = `background: ${css};`;
    }
    drawGrad();

    // 5. QR & SPAYD
    function czIban(raw) {
      const cl = (raw || '').replace(/\s+/g,'').toUpperCase();
      if (/^[A-Z]{2}[0-9]{2}/.test(cl)) return cl;
      const m = cl.match(/^(?:([0-9]{1,6})-)?([0-9]{2,10})\/([0-9]{4})$/);
      if (!m) return 'CZ6508000000000123456789';
      const bban = m[3].padStart(4,'0') + (m[1]||'').padStart(6,'0') + m[2].padStart(10,'0');
      const chk = 98 - (BigInt(bban + '123500') % 97n);
      return 'CZ' + String(chk).padStart(2,'0') + bban;
    }
    function drawMegaQr() {
      const mode = document.getElementById('qr-mode').value;
      document.getElementById('qr-spayd-fields').style.display = mode === 'spayd' ? 'block' : 'none';
      document.getElementById('qr-text-fields').style.display = mode === 'text' ? 'block' : 'none';
      let txt = '';
      if (mode === 'spayd') {
        const iban = czIban(document.getElementById('mqr-acc').value);
        const amt = Number(document.getElementById('mqr-amt').value || 0).toFixed(2);
        const msg = (document.getElementById('mqr-msg').value || '').replace(/[^a-zA-Z0-9 ._-]/g,'').slice(0,40);
        txt = `SPD*1.0*ACC:${iban}*AM:${amt}*CC:CZK*MSG:${msg}`;
      } else {
        txt = document.getElementById('mqr-txt').value || 'https://vault-grid.onrender.com';
      }
      const box = document.getElementById('mqr-box'); box.innerHTML = '';
      if (window.QRCode) new QRCode(box, { text: txt, width: 180, height: 180 });
      document.getElementById('mqr-str').textContent = txt;
    }

    // 6. PŘEVODNÍK JEDNOTEK
    const UNITS = {
      len: { m:1, km:1000, cm:0.01, mm:0.001, mi:1609.344 },
      wt: { kg:1, g:0.001, t:1000, lb:0.453592 },
      data: { MB:1, KB:1/1024, GB:1024, TB:1048576 },
      temp: { C:1, F:1, K:1 }
    };
    function initConv() {
      const c = document.getElementById('cv-cat').value;
      document.getElementById('cv-from').innerHTML = Object.keys(UNITS[c]).map(u => `<option value="${u}">${u}</option>`).join('');
      runConv();
    }
    function runConv() {
      const c = document.getElementById('cv-cat').value, v = Number(document.getElementById('cv-val').value || 0), f = document.getElementById('cv-from').value;
      let html = '';
      if (c === 'temp') {
        const cel = f === 'C' ? v : (f === 'F' ? (v - 32) * 5/9 : v - 273.15);
        html = [['°C', cel], ['°F', cel * 9/5 + 32], ['K', cel + 273.15]].map(([u, x]) => `<div class="card"><div style="font-size:12px;color:var(--muted);">${u}</div><strong class="mono" style="font-size:20px;">${x.toFixed(2)}</strong></div>`).join('');
      } else {
        const base = v * UNITS[c][f];
        html = Object.entries(UNITS[c]).map(([u, k]) => `<div class="card"><div style="font-size:12px;color:var(--muted);">${u}</div><strong class="mono" style="font-size:20px;">${(base/k).toFixed(4).replace(/\.?0+$/,'')}</strong></div>`).join('');
      }
      document.getElementById('cv-out').innerHTML = html;
    }
    initConv();

    // 7. MINI-EXCEL
    function initSheet() {
      const t = document.getElementById('sheet-tbl');
      let h = '<tr><th>#</th><th>A</th><th>B</th><th>C</th><th>D</th><th>E</th></tr>';
      for (let r = 1; r <= 8; r++) {
        h += `<tr><th>${r}</th>` + ['A','B','C','D','E'].map(c => `<td><input id="sh-${c}${r}" value="${esc(localStorage.getItem('vg_sh_'+c+r)||'')}" oninput="localStorage.setItem('vg_sh_${c}${r}', this.value)"></td>`).join('') + '</tr>';
      }
      t.innerHTML = h;
    }
    function calcSheet() {
      const nums = [];
      document.querySelectorAll('#sheet-tbl input').forEach(i => { const n = parseFloat(i.value.replace(',','.')); if (!isNaN(n)) nums.push(n); });
      const sum = nums.reduce((a,b) => a + b, 0), avg = nums.length ? sum / nums.length : 0;
      document.getElementById('sheet-stats').textContent = `Počet čísel: ${nums.length}  |  SUM: ${sum.toFixed(2)}  |  AVG: ${avg.toFixed(2)}`;
    }
    function clearSheet() { document.querySelectorAll('#sheet-tbl input').forEach(i => { i.value = ''; localStorage.removeItem('vg_' + i.id.replace('-','_')); }); document.getElementById('sheet-stats').textContent = ''; }
    function exportSheetCsv() {
      const rows = [];
      for (let r = 1; r <= 8; r++) rows.push(['A','B','C','D','E'].map(c => '"' + (document.getElementById('sh-'+c+r).value||'').replace(/"/g,'""') + '"').join(','));
      const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([rows.join('\n')], {type:'text/csv'})); a.download = 'vaultgrid-sheet.csv'; a.click();
    }
    initSheet();

    // 8. TEXT & REGEX
    function analyzeText() {
      const txt = document.getElementById('tx-in').value;
      const words = txt.trim() ? txt.trim().split(/\s+/).length : 0;
      document.getElementById('tx-stats').textContent = `Znaky: ${txt.length} | Slova: ${words} | Řádky: ${txt ? txt.split('\n').length : 0}`;
      try {
        const re = new RegExp(document.getElementById('rx-pat').value, 'g');
        const m = txt.match(re) || [];
        document.getElementById('rx-out').textContent = m.length ? m.join('\n') : '(žádné shody)';
      } catch (e) { document.getElementById('rx-out').textContent = 'Neplatný Regex'; }
    }
    function txCase(op) {
      const el = document.getElementById('tx-in');
      if (op === 'up') el.value = el.value.toUpperCase();
      else if (op === 'low') el.value = el.value.toLowerCase();
      else if (op === 'trim') el.value = el.value.split('\n').map(x => x.trim()).join('\n');
      else if (op === 'dedup') el.value = [...new Set(el.value.split('\n'))].join('\n');
      analyzeText();
    }
"""MEGA_APPS_HTML += r"""
    // 9. UUID, HESLA & ROZHODOVAČ
    function genMegaPw() {
      const len = Number(document.getElementById('gn-len').value || 22);
      const ch = 'abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789!@#$%&*-_';
      const arr = crypto.getRandomValues(new Uint32Array(len));
      document.getElementById('gn-pw').value = Array.from(arr, x => ch[x % ch.length]).join('');
    }
    function genUuid() {
      document.getElementById('gn-uuid').value = crypto.randomUUID ? crypto.randomUUID() : ([1e7]+-1e3+-4e3+-8e3+-1e11).replace(/[018]/g, c => (c ^ crypto.getRandomValues(new Uint8Array(1))[0] & 15 >> c / 4).toString(16));
    }
    function spinChoice() {
      const opts = document.getElementById('gn-opts').value.split(',').map(x => x.trim()).filter(Boolean);
      if (!opts.length) return;
      document.getElementById('gn-res').textContent = opts[Math.floor(Math.random() * opts.length)];
    }
    genMegaPw(); genUuid();

    // 10. SÍŤ & PING DIAGNOSTIKA
    async function runPing() {
      const t0 = performance.now();
      await fetch('/api/mega/ping');
      document.getElementById('ping-val').textContent = Math.round(performance.now() - t0) + ' ms';
    }
    async function loadNetInfo() {
      runPing();
      const d = await (await fetch('/api/mega/net-info')).json();
      document.getElementById('net-info').innerHTML =
        `Veřejná IP: <strong style="color:#fff;">${esc(d.ip)}</strong><br>` +
        `Prohlížeč: ${esc(navigator.platform)} (${window.innerWidth}×${window.innerHeight})<br>` +
        `WebGPU podpora: <strong>${navigator.gpu ? 'ANO' : 'NE'}</strong><br>` +
        `Jádra CPU (logická): <strong>${navigator.hardwareConcurrency || '-'}</strong>`;
    }

    // 11. HLASOVÝ ZÁZNAMNÍK
    let vcRec = null, vcChunks = [];
    async function vcStart() {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        vcChunks = [];
        vcRec = new MediaRecorder(stream);
        vcRec.ondataavailable = e => { if (e.data.size) vcChunks.push(e.data); };
        vcRec.onstop = () => {
          const blob = new Blob(vcChunks, { type: 'audio/webm' });
          const url = URL.createObjectURL(blob);
          const aud = document.getElementById('vc-audio'), dl = document.getElementById('vc-dl');
          aud.src = url; aud.style.display = 'block';
          dl.href = url; dl.style.display = 'inline-flex';
          stream.getTracks().forEach(t => t.stop());
        };
        vcRec.start();
        document.getElementById('vc-state').textContent = '🔴 Nahrávám zvuk z mikrofonu...';
        document.getElementById('vc-start').disabled = true;
        document.getElementById('vc-stop').disabled = false;
      } catch (e) { alert('Nelze získat přístup k mikrofonu: ' + e.message); }
    }
    function vcStop() {
      if (vcRec && vcRec.state !== 'inactive') vcRec.stop();
      document.getElementById('vc-state').textContent = '✅ Nahrávka připravena k poslechu i stažení.';
      document.getElementById('vc-start').disabled = false;
      document.getElementById('vc-stop').disabled = true;
    }

    // 12. KRESLICÍ WHITEBOARD
    const wb = document.getElementById('wb-canvas'), wctx = wb.getContext('2d');
    let wbDrawing = false, wbErasing = false;
    function wbPos(ev) {
      const r = wb.getBoundingClientRect();
      return { x: (ev.clientX - r.left) * (wb.width / r.width), y: (ev.clientY - r.top) * (wb.height / r.height) };
    }
    wb.addEventListener('pointerdown', e => {
      wbDrawing = true; const p = wbPos(e);
      wctx.beginPath(); wctx.moveTo(p.x, p.y);
    });
    wb.addEventListener('pointermove', e => {
      if (!wbDrawing) return;
      const p = wbPos(e);
      wctx.strokeStyle = wbErasing ? '#0F172A' : document.getElementById('wb-col').value;
      wctx.lineWidth = Number(document.getElementById('wb-sz').value || 4) * (wbErasing ? 3 : 1);
      wctx.lineCap = 'round';
      wctx.lineTo(p.x, p.y);
      wctx.stroke();
    });
    window.addEventListener('pointerup', () => { wbDrawing = false; });
    function wbEraser() { wbErasing = !wbErasing; }
    function wbClear() { wctx.fillStyle = '#0F172A'; wctx.fillRect(0, 0, wb.width, wb.height); }
    function wbSave() { const a = document.createElement('a'); a.href = wb.toDataURL('image/png'); a.download = 'whiteboard.png'; a.click(); }
    wbClear();

    // 13. IMAGE KOMPRESOR
    function compressImage() {
      const f = document.getElementById('im-file').files[0];
      if (!f) { alert('Vyber nejprve obrázek!'); return; }
      const fmt = document.getElementById('im-fmt').value;
      const maxW = Number(document.getElementById('im-w').value || 1280);
      const qual = Number(document.getElementById('im-q').value || 80) / 100;
      const img = new Image();
      img.onload = () => {
        const scale = img.width > maxW ? (maxW / img.width) : 1;
        const cv = document.createElement('canvas');
        cv.width = Math.round(img.width * scale);
        cv.height = Math.round(img.height * scale);
        cv.getContext('2d').drawImage(img, 0, 0, cv.width, cv.height);
        cv.toBlob(blob => {
          const url = URL.createObjectURL(blob);
          const saved = Math.max(0, Math.round((1 - blob.size / f.size) * 100));
          const ext = fmt.split('/')[1];
          document.getElementById('im-out').innerHTML = `
            <div style="margin-bottom:10px; color:var(--loxone);">✅ Původně: ${(f.size/1024).toFixed(1)} KB → Nově: <strong>${(blob.size/1024).toFixed(1)} KB</strong> (Úspora ${saved}%)</div>
            <a class="btn btn-pri" href="${url}" download="compressed.${ext}">⬇️ Stáhnout obrázek (.${ext})</a>`;
        }, fmt, qual);
      };
      img.src = URL.createObjectURL(f);
    }

    // 14. GENERÁTOR FAKTUR DO PDF + QR
    function renderInvoice() {
      const sup = esc(document.getElementById('iv-sup').value);
      const cli = esc(document.getElementById('iv-cli').value);
      const acc = document.getElementById('iv-acc').value.trim();
      const num = esc(document.getElementById('iv-num').value);
      const itm = esc(document.getElementById('iv-item').value);
      const prc = Number(document.getElementById('iv-price').value || 0);
      const iban = czIban(acc);
      const spayd = `SPD*1.0*ACC:${iban}*AM:${prc.toFixed(2)}*CC:CZK*X-VS:${num.replace(/[^0-9]/g,'')}*MSG:Faktura ${num}`;

      document.getElementById('iv-prev').innerHTML = `
        <div style="display:flex; justify-content:space-between; align-items:flex-start;">
          <div><h2 style="margin:0;">FAKTURA č. ${num}</h2><div style="font-size:12px;color:#475569;">Datum vystavení: ${new Date().toLocaleDateString('cs-CZ')}</div></div>
          <button onclick="window.print()" style="padding:6px 12px;cursor:pointer;">🖨️ Tisk / PDF</button>
        </div><hr>
        <div style="display:grid; grid-template-columns:1fr 1fr; gap:12px; font-size:13px; margin:12px 0;">
          <div><strong>Dodavatel:</strong><br>${sup}<br>Účet: ${esc(acc)}<br>IBAN: ${iban}</div>
          <div><strong>Odběratel:</strong><br>${cli}</div>
        </div>
        <div style="padding:10px; background:#f1f5f9; border-radius:8px; display:flex; justify-content:space-between; font-size:14px; margin:14px 0;">
          <span>${itm}</span><strong>${prc.toLocaleString('cs-CZ')} Kč</strong>
        </div>
        <div style="display:flex; justify-content:space-between; align-items:center;">
          <div id="iv-qr"></div>
          <div style="text-align:right;"><div style="font-size:12px;color:#475569;">Celkem k úhradě</div><h2 style="margin:0;color:#0284c7;">${prc.toLocaleString('cs-CZ')} Kč</h2></div>
        </div>`;
      if (window.QRCode) new QRCode(document.getElementById('iv-qr'), { text: spayd, width: 110, height: 110 });
    }

    // 15. TEST RYCHLOSTI PSANÍ (WPM)
    const TY_TEXTS = [
      'VaultGrid je nezavislý cloudovy operacni system s nulovymi naklady na provoz.',
      'Rychla hneda liska skace pres lineho psa a zaroven sifruje data pomoci AES.',
      'Programovani vlastnich nastroju setri tisice korun rocne za zbytecna predplatna.'
    ];
    let tyTarget = '', tyStart = 0;
    function resetTyping() {
      tyTarget = TY_TEXTS[Math.floor(Math.random() * TY_TEXTS.length)];
      tyStart = 0;
      document.getElementById('ty-target').textContent = tyTarget;
      document.getElementById('ty-in').value = '';
      document.getElementById('ty-stats').textContent = '0 WPM • Přesnost: 100%';
    }
    function onTypeInput() {
      const val = document.getElementById('ty-in').value;
      if (!tyStart && val.length > 0) tyStart = Date.now();
      let ok = 0;
      for (let i = 0; i < val.length; i++) { if (val[i] === tyTarget[i]) ok++; }
      const acc = val.length ? Math.round((ok / val.length) * 100) : 100;
      const mins = Math.max(0.01, (Date.now() - (tyStart || Date.now())) / 60000);
      const wpm = Math.round((val.length / 5) / mins);
      document.getElementById('ty-stats').textContent = `${wpm} WPM • Přesnost: ${acc}% ${val === tyTarget ? '🏆 HOTOVO!' : ''}`;
    }
    resetTyping();

    // 16. OSOBNÍ ROZPOČET
    let BUDGET = JSON.parse(localStorage.getItem('vg_budget') || '[]');
    function renderBudget() {
      let ins = 0, outs = 0;
      BUDGET.forEach(b => { if (b.t === 'in') ins += b.a; else outs += b.a; });
      document.getElementById('bg-in-sum').textContent = ins.toLocaleString('cs-CZ') + ' Kč';
      document.getElementById('bg-out-sum').textContent = outs.toLocaleString('cs-CZ') + ' Kč';
      document.getElementById('bg-bal').textContent = (ins - outs).toLocaleString('cs-CZ') + ' Kč';
      const tot = ins + outs;
      document.getElementById('bg-bar').style.width = (tot ? Math.round((ins / tot) * 100) : 50) + '%';
      document.getElementById('bg-list').innerHTML = BUDGET.map((b, i) => `
        <div style="display:flex; justify-content:space-between; padding:7px 0; border-bottom:1px solid var(--border); font-size:13px;">
          <span>${b.t==='in'?'🟢':'🔴'} ${esc(b.l)}</span>
          <span><strong>${b.a.toLocaleString('cs-CZ')} Kč</strong> <button onclick="delBudget(${i})" style="background:none;border:none;color:#f87171;cursor:pointer;">✕</button></span>
        </div>`).join('');
    }
    function addBudgetItem() {
      const l = document.getElementById('bg-lbl').value.trim(), a = Number(document.getElementById('bg-amt').value || 0), t = document.getElementById('bg-type').value;
      if (!l || a <= 0) return;
      BUDGET.unshift({ l, a, t });
      localStorage.setItem('vg_budget', JSON.stringify(BUDGET));
      document.getElementById('bg-lbl').value = ''; document.getElementById('bg-amt').value = '';
      renderBudget();
    }
    function delBudget(i) { BUDGET.splice(i, 1); localStorage.setItem('vg_budget', JSON.stringify(BUDGET)); renderBudget(); }
    renderBudget();

    const startParam = new URLSearchParams(location.search).get('app');
    if (startParam && document.getElementById('mp-' + startParam)) {
      const btn = document.querySelector(`[data-app="${startParam}"]`);
      goMega(startParam, btn);
    }
  </script>
</body>
</html>
"""


def register_mega_apps_pack(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    current_user = ctx["current_user"]

    @router.get("/mega-apps", response_class=HTMLResponse)
    def mega_apps_page(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(MEGA_APPS_HTML)

    @router.get("/api/mega/ping")
    def mega_ping():
        return {"ok": True, "ts": time.time()}

    @router.get("/api/mega/net-info")
    def mega_net_info(request: Request):
        xff = request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
        ip = xff or (request.client.host if request.client else "unknown")
        return {"ok": True, "ip": ip}

    app.include_router(router)
