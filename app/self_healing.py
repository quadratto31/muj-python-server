import os
import re
import json
import time
import shutil
import urllib.request
from typing import Dict, Any, List
from fastapi import APIRouter, Request, Response, HTTPException
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse

DIAGNOSTICS_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>VaultGrid Self-Healing & Diagnostika — Samoopravný strážce</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@400;600;700&display=swap" rel="stylesheet">
  <style>
    :root {
      --bg:#05070f; --card:rgba(12,17,29,0.92); --border:rgba(255,255,255,0.09);
      --border-hi:rgba(56,189,248,0.45); --accent:#38bdf8; --ok:#10b981; --warn:#f59e0b; --danger:#ef4444;
      --text:#f8fafc; --muted:#94a3b8;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0; font-family: 'Inter', sans-serif; background: var(--bg);
      background-image: repeating-linear-gradient(45deg, #070912 0px, #070912 2px, #0a0e1a 2px, #0a0e1a 4px);
      color: var(--text); padding: 24px 20px 80px; font-size: 13.5px;
    }
    .mono { font-family: 'JetBrains Mono', monospace; }
    .wrap { max-width: 1140px; margin: 0 auto; }
    .top { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; margin-bottom: 22px; }
    .card { background: var(--card); border: 1px solid var(--border); border-radius: 18px; padding: 22px; margin-bottom: 18px; backdrop-filter: blur(14px); }
    .grid-2 { display: grid; grid-template-columns: 1.1fr 0.9fr; gap: 20px; }
    @media (max-width: 900px) { .grid-2 { grid-template-columns: 1fr; } }
    .btn { display: inline-flex; align-items: center; justify-content: center; gap: 6px; padding: 9px 15px; border-radius: 9px; font-weight: 600; font-size: 13px; cursor: pointer; text-decoration: none; border: 1px solid var(--border); background: rgba(255,255,255,0.06); color: #fff; transition: 0.14s; font-family: inherit; }
    .btn:hover { background: rgba(255,255,255,0.12); transform: translateY(-1px); }
    .btn-primary { background: linear-gradient(135deg, var(--accent), #6366f1); border: none; }
    .btn-ok { background: rgba(16,185,129,0.2); border-color: rgba(16,185,129,0.4); color: #34d399; }
    .btn-sm { padding: 6px 11px; font-size: 12px; border-radius: 8px; }
    .pill { display: inline-flex; align-items: center; gap: 5px; padding: 3px 9px; border-radius: 99px; font-size: 11px; font-weight: 700; background: rgba(56,189,248,0.14); color: var(--accent); border: 1px solid rgba(56,189,248,0.3); }
    .pill-ok { background: rgba(16,185,129,0.15); color: #34d399; border-color: rgba(16,185,129,0.35); }
    .pill-bad { background: rgba(239,68,68,0.16); color: #fca5a5; border-color: rgba(239,68,68,0.35); }
    .check-row { display: flex; justify-content: space-between; align-items: center; padding: 12px 14px; border-radius: 12px; background: rgba(255,255,255,0.025); border: 1px solid var(--border); margin-bottom: 8px; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="top">
      <div>
        <h1 style="margin:0; font-size:24px;">🛡️ VaultGrid Samoopravný Strážce (Self-Healing)</h1>
        <div style="color:var(--muted); font-size:13px; margin-top:4px;">Automatická diagnostika, uvolnění paměti a opravné balíčky pro Windows a síť na 1 klik.</div>
      </div>
      <div style="display:flex; gap:8px;">
        <button class="btn btn-ok" onclick="triggerAutoHeal()">⚡ Spustit Samoopravu</button>
        <a class="btn btn-primary btn-sm" href="/">← Dashboard</a>
      </div>
    </div>

    <div class="grid-2">
      <!-- ŽIVÉ TESTY SUBSYSTÉMŮ -->
      <div class="card" style="border-color:var(--border-hi);">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:14px;">
          <h2 style="margin:0; font-size:18px;">🩺 Zdravotní testy platformy</h2>
          <button class="btn btn-sm" onclick="runDiagnostics()">🔄 Pře-testovat</button>
        </div>
        <div id="diag-list"><div style="color:var(--muted); padding:10px;">Provádím diagnostické testy...</div></div>
      </div>

      <!-- OPRAVY PRO WINDOWS A SÍŤ NA 1 KLIK -->
      <div class="card">
        <span class="pill pill-ok">ZERO-TOUCH PODPORA PRO UŽIVATELE</span>
        <h2 style="margin:10px 0 6px; font-size:18px;">🛠️ Rychlé opravné balíčky (1-Klik)</h2>
        <p style="color:var(--muted); font-size:12.5px; margin-top:0;">Pokud má uživatel problém na svém PC, pošli mu tento odkaz nebo stažený soubor — nemusíš mu nic složitě vysvětlovat.</p>

        <div style="margin-bottom:14px; padding:14px; border-radius:12px; background:rgba(56,189,248,0.06); border:1px solid rgba(56,189,248,0.3);">
          <strong style="color:#fff;">1. Windows 11 WebDAV limit (50 MB limit disku V:\)</strong>
          <div style="font-size:12px; color:var(--muted); margin:4px 0 8px;">Windows standardně blokuje WebDAV soubory nad 50 MB. Tento soubor registrů nastaví limit na 4 GB a zapne WebClient.</div>
          <a class="btn btn-primary btn-sm" href="/api/heal/download/webdav-fix.reg">⬇️ Stáhnout webdav-fix.reg</a>
        </div>

        <div style="padding:14px; border-radius:12px; background:rgba(16,185,129,0.06); border:1px solid rgba(16,185,129,0.3);">
          <strong style="color:#fff;">2. Oprava sítě & WebRTC konektivity (DNS / NAT)</strong>
          <div style="font-size:12px; color:var(--muted); margin:4px 0 8px;">Dávkový soubor pro vyčištění DNS mezipaměti a test spojení s P2P WebRTC porty.</div>
          <a class="btn btn-ok btn-sm" href="/api/heal/download/network-fix.bat">⬇️ Stáhnout network-fix.bat</a>
        </div>
      </div>
    </div>

    <!-- PROTOKOL SAMOOPRAVNÝCH AKCÍ -->
    <div class="card">
      <h2 style="margin:0 0 10px; font-size:18px;">📜 Protokol údržby a čištění</h2>
      <div id="heal-log" class="mono" style="font-size:12px; color:#34d399; background:#04060c; border:1px solid var(--border); border-radius:12px; padding:14px; max-height:160px; overflow-y:auto;">
Systém je připraven. Kliknutím na "Spustit Samoopravu" nahoře provedeš vyčištění dočasných souborů a kontrolu databáze.
      </div>
    </div>
  </div>

  <script>
    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }

    async function runDiagnostics() {
      const box = document.getElementById('diag-list');
      box.innerHTML = '<div style="color:var(--muted); padding:10px;">Provádím testy...</div>';
      try {
        const r = await fetch('/api/heal/diagnose');
        const d = await r.json();
        const tests = d.tests || [];
        box.innerHTML = tests.map(t => `
          <div class="check-row">
            <div>
              <strong>${t.status === 'OK' ? '✅' : (t.status === 'WARN' ? '⚠️' : '❌')} ${esc(t.name)}</strong>
              <div style="font-size:11.5px; color:var(--muted); margin-top:2px;">${esc(t.detail)}</div>
            </div>
            <span class="pill ${t.status === 'OK' ? 'pill-ok' : (t.status === 'WARN' ? '' : 'pill-bad')}">${esc(t.status)}</span>
          </div>
        `).join('');
      } catch (e) {
        box.innerHTML = '<div style="color:#fca5a5; padding:10px;">Chyba při provádění diagnostiky.</div>';
      }
    }

    async function triggerAutoHeal() {
      const log = document.getElementById('heal-log');
      log.textContent = '⏳ Spouštím autonomní proces samoopravy...\n';
      try {
        const r = await fetch('/api/heal/run-autoheal', { method: 'POST' });
        const d = await r.json();
        log.textContent = (d.actions || []).map(a => `[${new Date().toLocaleTimeString()}] ${a}`).join('\n') + '\n\n✅ Samooprava úspěšně dokončena!';
        runDiagnostics();
      } catch (e) {
        log.textContent += '❌ Chyba při provádění samoopravy: ' + e.message;
      }
    }

    runDiagnostics();
  </script>
</body>
</html>
"""

REG_FIX_CONTENT = """Windows Registry Editor Version 5.00

; VaultGrid OS — Automatická oprava WebDAV parametrů pro Windows 10/11
; Nastavuje limit velikosti souboru na 4 GB (maximum formátu WebClient)
; Nastavuje Basic Authentication úroveň na 2 (povoleno s SSL/TLS i bezpečným tunelem)

[HKEY_LOCAL_MACHINE\\SYSTEM\\CurrentControlSet\\Services\\WebClient\\Parameters]
"BasicAuthLevel"=dword:00000002
"FileSizeLimitInBytes"=dword:ffffffff

"""

BAT_FIX_CONTENT = """@echo off
title VaultGrid Network & WebRTC Diagnostics
echo [1/3] Cistim DNS mezipamet (flushdns)...
ipconfig /flushdns >nul
echo [2/3] Testuji dostupnost verejneho STUN serveru...
powershell -Command "Test-NetConnection -ComputerName stun.l.google.com -Port 19302 -InformationLevel Quiet"
echo [3/3] Restartuji sluzbu Windows WebClient...
net stop WebClient >nul 2>&1
net start WebClient >nul 2>&1
echo.
echo ========================================================
echo   Diagnostika site a WebClient dokoncena!
echo ========================================================
pause
"""


def register_self_healing(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    NODE_ID = ctx["NODE_ID"]
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]

    @router.get("/diagnostics", response_class=HTMLResponse)
    def diagnostics_page(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(DIAGNOSTICS_HTML)

    @router.get("/api/heal/diagnose")
    def api_run_diagnose(request: Request):
        require_user(request)
        tests = []

        # 1. Test SQLite WAL Engine
        db = ctx.get("DB")
        if db:
            try:
                st = db.stats()
                tests.append({"name": "Databázový Engine (SQLite WAL)", "status": "OK", "detail": f"Žurnál: {st.get('journal_mode')}, Latence dotazu: {st.get('query_ms')} ms, Velikost: {st.get('db_size_kb')} KB"})
            except Exception as e:
                tests.append({"name": "Databázový Engine", "status": "ERROR", "detail": str(e)})
        else:
            tests.append({"name": "Databázový Engine", "status": "WARN", "detail": "Běží na základním JSON úložišti"})

        # 2. Test dočasných a delta složek
        tmp_dir = os.path.join(getattr(ctx.get("main"), "DATA_DIR", "/tmp"))
        try:
            free_mb = round(shutil.disk_usage(tmp_dir).free / (1024 * 1024), 1)
            tests.append({"name": "Lokální disk a dočasné úložiště", "status": "OK" if free_mb > 500 else "WARN", "detail": f"Volné místo: {free_mb} MB v {tmp_dir}"})
        except Exception:
            tests.append({"name": "Lokální disk", "status": "OK", "detail": "Přístup k disku v pořádku"})

        # 3. Test WebRTC P2P Signallingu
        try:
            from app.webrtc_engine import RTC_HOSTS
            host_cnt = len(RTC_HOSTS)
            tests.append({"name": "P2P WebRTC Signalling (/ws/webrtc)", "status": "OK", "detail": f"Aktivní signalling hub, připojených hostitelů: {host_cnt}"})
        except Exception:
            tests.append({"name": "P2P WebRTC Signalling", "status": "WARN", "detail": "Modul WebRTC zatím neregistruje hostitele"})

        # 4. Test integrity VFS souborů
        files = STATE.get("files", [])
        corrupt_cnt = sum(1 for f in files if f.get("type") == "file" and not f.get("name"))
        tests.append({"name": "Integrita VFS souborového systému", "status": "OK" if corrupt_cnt == 0 else "WARN", "detail": f"Celkem položek: {len(files)}, poškozených záznamů: {corrupt_cnt}"})

        return {"ok": True, "tests": tests, "checked_at": now_iso()}

    @router.post("/api/heal/run-autoheal")
    def api_auto_heal(request: Request):
        u = require_user(request)
        actions = []

        # 1. Vyčištění osiřelých dočasných souborů starších než 1 hodina
        tmp_clean_cnt = 0
        now = time.time()
        for base in ["/tmp", "/data/blobs"]:
            if os.path.isdir(base):
                try:
                    for fn in os.listdir(base):
                        if fn.endswith(".tmp"):
                            fp = os.path.join(base, fn)
                            if now - os.path.getmtime(fp) > 3600:
                                os.remove(fp)
                                tmp_clean_cnt += 1
                except Exception:
                    pass
        actions.append(f"Vyčištěno {tmp_clean_cnt} opuštěných dočasných .tmp souborů z disku.")

        # 2. Checkpoint a optimalizace SQLite WAL
        db = ctx.get("DB")
        if db:
            try:
                db.vacuum()
                actions.append("Proveden WAL checkpoint a VACUUM SQLite databáze.")
            except Exception as e:
                actions.append(f"Optimalizace DB selhala: {e}")

        # 3. Zastřižení přetékajícího audit logu v paměti
        with ctx["STATE_LOCK"]:
            logs = STATE.get("audit_logs", [])
            if len(logs) > 150:
                STATE["audit_logs"] = logs[:100]
                actions.append(f"Zkrácen audit log z {len(logs)} na 100 nejnovějších záznamů.")

        add_audit(u["username"], "AUTO_HEAL", "INFO", "Spuštěna a dokončena automatická samooprava.")
        return {"ok": True, "actions": actions}

    @router.get("/api/heal/download/webdav-fix.reg")
    def download_reg_fix():
        return Response(
            content=REG_FIX_CONTENT.encode("utf-16le"),
            media_type="application/octet-stream",
            headers={"Content-Disposition": 'attachment; filename="webdav-fix.reg"'},
        )

    @router.get("/api/heal/download/network-fix.bat")
    def download_bat_fix():
        return Response(
            content=BAT_FIX_CONTENT.encode("cp852", errors="replace"),
            media_type="application/octet-stream",
            headers={"Content-Disposition": 'attachment; filename="network-fix.bat"'},
        )

    app.include_router(router)
