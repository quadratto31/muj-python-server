import re
import time
import html
import json
from typing import Dict, Any
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse

VAULTPASS_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>VaultPass — Zero-Knowledge Trezor Hesel & Rodinné Dědictví</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@400;600;700&display=swap" rel="stylesheet">
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; font-family: 'Inter', sans-serif; background: #050811; color: #f8fafc; padding: 22px 18px 80px; }
    .mono { font-family: 'JetBrains Mono', monospace; }
    .wrap { max-width: 1120px; margin: 0 auto; }
    .top { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; margin-bottom: 20px; }
    .card { background: rgba(13,19,34,0.92); border: 1px solid rgba(255,255,255,0.1); border-radius: 18px; padding: 22px; margin-bottom: 18px; }
    .grid-2 { display: grid; grid-template-columns: 1.2fr 0.8fr; gap: 18px; }
    @media (max-width: 900px) { .grid-2 { grid-template-columns: 1fr; } }
    .btn { display: inline-flex; align-items: center; justify-content: center; gap: 6px; padding: 9px 15px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.14); background: rgba(255,255,255,0.06); color: #fff; font-weight: 600; font-size: 13px; cursor: pointer; text-decoration: none; font-family: inherit; transition: 0.14s; }
    .btn:hover { background: rgba(255,255,255,0.12); }
    .btn-primary { background: linear-gradient(135deg, #38bdf8, #6366f1); border: none; color: #fff; }
    .btn-ok { background: rgba(16,185,129,0.2); border-color: rgba(16,185,129,0.45); color: #34d399; }
    .btn-danger { background: rgba(239,68,68,0.16); border-color: rgba(239,68,68,0.4); color: #fca5a5; }
    .btn-sm { padding: 6px 10px; font-size: 12px; border-radius: 8px; }
    .pill { display: inline-block; padding: 3px 9px; border-radius: 99px; font-size: 11px; font-weight: 700; background: rgba(56,189,248,0.15); color: #38bdf8; }
    .pill-ok { background: rgba(16,185,129,0.16); color: #34d399; }
    .input, select, textarea { width: 100%; padding: 10px 12px; border-radius: 10px; background: #040711; border: 1px solid rgba(255,255,255,0.16); color: #fff; font-size: 13.5px; margin-bottom: 10px; outline: none; font-family: inherit; }
    .input:focus, textarea:focus { border-color: #38bdf8; }
    .pass-row { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; padding: 13px 15px; border-radius: 12px; background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08); margin-bottom: 8px; }
    .pass-row:hover { border-color: rgba(56,189,248,0.4); }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="top">
      <div>
        <h1 style="margin:0; font-size:25px;">🔐 VaultPass — Zero-Knowledge Trezor Hesel</h1>
        <div style="color:#94a3b8; font-size:13px; margin-top:4px;">Šifrováno lokálně v prohlížeči (AES-256-GCM) • Generátor hesel • Nouzové dědictví</div>
      </div>
      <div style="display:flex; gap:8px;">
        <button class="btn btn-sm" id="btn-lock" style="display:none;" onclick="lockVault()">🔒 Zamknout trezor</button>
        <a class="btn btn-primary btn-sm" href="/">← Zpět do OS</a>
      </div>
    </div>

    <!-- ODEMČENÍ / ZALOŽENÍ TREZORU -->
    <div class="card" id="unlock-card" style="max-width:520px; margin:34px auto; border-color:rgba(56,189,248,0.45);">
      <span class="pill" id="vault-mode-pill">NAČÍTÁM TREZOR...</span>
      <h2 style="margin:10px 0 6px;" id="unlock-title">Odemknout osobní trezor</h2>
      <p style="font-size:13px; color:#94a3b8; margin-top:0;" id="unlock-desc">Zadej své hlavní heslo trezoru. Heslo se nikdy neodesílá na server — dešifrování probíhá pouze u tebe v prohlížeči.</p>

      <form onsubmit="unlockVault(event)">
        <input class="input" id="master-pw" type="password" placeholder="Hlavní heslo trezoru (min. 6 znaků)..." required minlength="6">
        <button class="btn btn-primary" type="submit" style="width:100%; padding:12px;" id="unlock-btn">🔓 Odemknout trezor</button>
      </form>
      <div id="unlock-err" style="color:#f87171; font-size:12.5px; margin-top:10px; display:none;"></div>

      <hr style="border:none; border-top:1px solid rgba(255,255,255,0.08); margin:18px 0;">
      <details>
        <summary style="cursor:pointer; font-size:13px; color:#38bdf8; font-weight:600;">🕊️ Otevřít zděděný trezor člena rodiny</summary>
        <div style="margin-top:12px;">
          <input class="input" id="inh-owner" placeholder="Uživatelské jméno majitele (např. petr)">
          <input class="input" id="inh-pw" type="password" placeholder="Nouzové / hlavní heslo trezoru">
          <button class="btn btn-ok" style="width:100%;" onclick="claimLegacyVault()">Požádat o nouzové odemčení</button>
          <div id="inh-msg" style="font-size:12.5px; color:#cbd5e1; margin-top:8px;"></div>
        </div>
      </details>
    </div>

    <!-- ODEMČENÝ TREZOR -->
    <div id="vault-workspace" style="display:none;">
      <div class="grid-2">
        <!-- SEZNAM HESEL -->
        <div>
          <div class="card">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:12px;">
              <h2 style="margin:0; font-size:18px;">🗝️ Uložená hesla a klíče (<span id="item-cnt">0</span>)</h2>
              <input class="input" id="search-inp" placeholder="🔍 Hledat web nebo účet..." style="width:220px; margin:0;" oninput="renderItems()">
            </div>
            <div id="items-list"></div>
          </div>
        </div>

        <!-- PŘIDÁNÍ + GENERÁTOR + DĚDICTVÍ -->
        <div>
          <div class="card" style="border-color:rgba(56,189,248,0.35);">
            <h3 style="margin:0 0 10px; font-size:16px;">➕ Přidat nový záznam</h3>
            <form onsubmit="addEntry(event)">
              <select id="e-cat">
                <option value="Web">🌐 Web & Přihlášení</option>
                <option value="Banka">💳 Banka & PIN</option>
                <option value="WiFi">📡 Wi-Fi & Server</option>
                <option value="Poznámka">📝 Tajná poznámka</option>
              </select>
              <input class="input" id="e-title" placeholder="Název (např. Gmail, KB Banka)" required>
              <input class="input" id="e-user" placeholder="Login / E-mail / Číslo karty">
              <div style="display:flex; gap:6px; margin-bottom:10px;">
                <input class="input mono" id="e-pass" placeholder="Heslo nebo PIN" style="margin:0; flex:1;" required>
                <button type="button" class="btn btn-sm" onclick="genPass()" title="Vygenerovat silné heslo">🎲</button>
              </div>
              <input class="input" id="e-url" placeholder="URL webu (volitelné)">
              <button class="btn btn-primary" type="submit" style="width:100%;">💾 Zašifrovat & Uložit</button>
            </form>
          </div>

          <div class="card">
            <span class="pill pill-ok">DEAD MAN'S SWITCH</span>
            <h3 style="margin:8px 0 6px; font-size:16px;">🕊️ Rodinné Dědictví (Nouzový přístup)</h3>
            <p style="font-size:12.5px; color:#94a3b8; margin-top:0;">Pokud se nepřihlásíš po zvolenou dobu, určený člen rodiny si bude moci tvůj zašifrovaný trezor vyzvednout (bude potřebovat nouzové/hlavní heslo).</p>
            <input class="input" id="leg-heir" placeholder="Uživatelské jméno dědice (např. jana)">
            <select id="leg-days">
              <option value="30">Po 30 dnech neaktivity</option>
              <option value="60" selected>Po 60 dnech neaktivity</option>
              <option value="90">Po 90 dnech neaktivity</option>
              <option value="180">Po 180 dnech neaktivity</option>
            </select>
            <button class="btn btn-ok" style="width:100%;" onclick="saveLegacySettings()">🛡️ Aktivovat / Resetovat časovač</button>
            <div id="leg-status" style="font-size:12px; color:#34d399; margin-top:8px;"></div>
          </div>

          <div class="card">
            <h3 style="margin:0 0 8px; font-size:15px;">📦 Záloha trezoru</h3>
            <button class="btn btn-sm" style="width:100%;" onclick="exportEncrypted()">⬇️ Stáhnout šifrovanou zálohu (.json)</button>
          </div>
        </div>
      </div>
    </div>
  </div>

  <script>
    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    const te = new TextEncoder(), td = new TextDecoder();
    let masterPass = '', serverCipherBlob = null, ITEMS = [];

    function b64e(buf) { return btoa(String.fromCharCode(...new Uint8Array(buf))); }
    function b64d(str) { return Uint8Array.from(atob(str), c => c.charCodeAt(0)); }

    async function deriveKey(password, saltBytes) {
      if (!window.crypto || !window.crypto.subtle) {
        throw new Error('Zero-Knowledge šifrování vyžaduje HTTPS nebo localhost.');
      }
      const km = await crypto.subtle.importKey('raw', te.encode(password), 'PBKDF2', false, ['deriveKey']);
      return crypto.subtle.deriveKey(
        { name: 'PBKDF2', salt: saltBytes, iterations: 150000, hash: 'SHA-256' },
        km, { name: 'AES-GCM', length: 256 }, false, ['encrypt', 'decrypt']
      );
    }

    async function encryptVault(itemsArr, password) {
      const salt = crypto.getRandomValues(new Uint8Array(16));
      const iv = crypto.getRandomValues(new Uint8Array(12));
      const key = await deriveKey(password, salt);
      const ct = await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, key, te.encode(JSON.stringify(itemsArr)));
      return { v: 1, salt: b64e(salt), iv: b64e(iv), ct: b64e(ct) };
    }

    async function decryptVault(blob, password) {
      const key = await deriveKey(password, b64d(blob.salt));
      const pt = await crypto.subtle.decrypt({ name: 'AES-GCM', iv: b64d(blob.iv) }, key, b64d(blob.ct));
      return JSON.parse(td.decode(pt));
    }

    async function initVaultPass() {
      const r = await fetch('/api/pass/load');
      if (!r.ok) { location.href = '/'; return; }
      const d = await r.json();
      serverCipherBlob = d.blob || null;
      const pill = document.getElementById('vault-mode-pill');
      if (serverCipherBlob) {
        pill.textContent = '🔒 TREZOR ŠIFROVÁN • ZERO-KNOWLEDGE';
        document.getElementById('unlock-title').textContent = 'Odemknout osobní trezor';
      } else {
        pill.textContent = '✨ PRVNÍ SPUŠTĚNÍ';
        document.getElementById('unlock-title').textContent = 'Vytvořit hlavní heslo trezoru';
        document.getElementById('unlock-btn').textContent = '🛡️ Založit šifrovaný trezor';
      }
      if (d.legacy) {
        document.getElementById('leg-heir').value = d.legacy.heir || '';
        document.getElementById('leg-days').value = String(d.legacy.days || 60);
        if (d.legacy.heir) {
          document.getElementById('leg-status').textContent = `Aktivní pro dědice @${d.legacy.heir} (${d.legacy.days} dní). Časovač resetován dnes.`;
        }
      }
    }

    async function unlockVault(e) {
      e.preventDefault();
      const pw = document.getElementById('master-pw').value;
      const err = document.getElementById('unlock-err');
      err.style.display = 'none';
      try {
        if (serverCipherBlob) {
          ITEMS = await decryptVault(serverCipherBlob, pw);
        } else {
          ITEMS = [];
          await persistVault(pw);
        }
        masterPass = pw;
        document.getElementById('unlock-card').style.display = 'none';
        document.getElementById('vault-workspace').style.display = 'block';
        document.getElementById('btn-lock').style.display = 'inline-flex';
        renderItems();
      } catch (ex) {
        err.textContent = 'Nesprávné hlavní heslo (nebo prohlížeč neběží přes HTTPS).';
        err.style.display = 'block';
      }
    }

    function lockVault() {
      masterPass = '';
      ITEMS = [];
      document.getElementById('master-pw').value = '';
      document.getElementById('vault-workspace').style.display = 'none';
      document.getElementById('unlock-card').style.display = 'block';
      document.getElementById('btn-lock').style.display = 'none';
    }

    async function persistVault(pwOverride) {
      const blob = await encryptVault(ITEMS, pwOverride || masterPass);
      serverCipherBlob = blob;
      const r = await fetch('/api/pass/save', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ blob })
      });
      if (!r.ok) alert('Chyba při ukládání zašifrovaného trezoru!');
    }

    function genPass() {
      const chars = 'abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789!@#$%&*-_';
      const arr = crypto.getRandomValues(new Uint32Array(18));
      let p = '';
      for (let i = 0; i < arr.length; i++) p += chars[arr[i] % chars.length];
      document.getElementById('e-pass').value = p;
    }

    async function addEntry(e) {
      e.preventDefault();
      ITEMS.unshift({
        id: 'vp_' + Date.now(),
        cat: document.getElementById('e-cat').value,
        title: document.getElementById('e-title').value.trim(),
        user: document.getElementById('e-user').value.trim(),
        pass: document.getElementById('e-pass').value,
        url: document.getElementById('e-url').value.trim()
      });
      await persistVault();
      ['e-title', 'e-user', 'e-pass', 'e-url'].forEach(id => document.getElementById(id).value = '');
      renderItems();
    }

    function renderItems() {
      const q = (document.getElementById('search-inp').value || '').toLowerCase();
      const filtered = ITEMS.filter(x => !q || x.title.toLowerCase().includes(q) || (x.user||'').toLowerCase().includes(q));
      document.getElementById('item-cnt').textContent = ITEMS.length;
      document.getElementById('items-list').innerHTML = filtered.length ? filtered.map(it => {
        const realIdx = ITEMS.indexOf(it);
        return `<div class="pass-row">
          <div>
            <span class="pill">${esc(it.cat)}</span> <strong style="margin-left:4px;">${esc(it.title)}</strong>
            <div style="font-size:12.5px; color:#94a3b8; margin-top:4px;">Účet: <span class="mono">${esc(it.user || '-')}</span> ${it.url ? '• ' + esc(it.url) : ''}</div>
          </div>
          <div style="display:flex; gap:6px; flex-wrap:wrap;">
            ${it.user ? `<button class="btn btn-sm" onclick="copyStr(${realIdx}, 'user')">👤 Login</button>` : ''}
            <button class="btn btn-sm btn-primary" onclick="copyStr(${realIdx}, 'pass')">🔑 Kopírovat heslo</button>
            <button class="btn btn-sm" onclick="revealPass(${realIdx}, this)">👁️</button>
            <button class="btn btn-sm btn-danger" onclick="delEntry(${realIdx})">✕</button>
          </div>
        </div>`;
      }).join('') : '<div style="color:#94a3b8; font-size:13px;">Zatím žádná uložená hesla. Přidej první vpravo!</div>';
    }

    function copyStr(idx, field) {
      navigator.clipboard.writeText(ITEMS[idx]?.[field] || '');
    }
    function revealPass(idx, btn) {
      const p = ITEMS[idx]?.pass || '';
      btn.textContent = btn.textContent === '👁️' ? p : '👁️';
    }
    async function delEntry(idx) {
      if (!confirm('Smazat toto heslo z trezoru?')) return;
      ITEMS.splice(idx, 1);
      await persistVault();
      renderItems();
    }

    async function saveLegacySettings() {
      const heir = document.getElementById('leg-heir').value.trim();
      const days = Number(document.getElementById('leg-days').value || 60);
      const r = await fetch('/api/pass/legacy/setup', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ heir, days })
      });
      const d = await r.json();
      document.getElementById('leg-status').textContent = d.message || 'Nastaveno!';
    }

    async function claimLegacyVault() {
      const owner = document.getElementById('inh-owner').value.trim();
      const pw = document.getElementById('inh-pw').value;
      const msg = document.getElementById('inh-msg');
      const r = await fetch('/api/pass/legacy/claim?owner=' + encodeURIComponent(owner));
      const d = await r.json();
      if (!r.ok) { msg.style.color = '#fca5a5'; msg.textContent = d.detail || 'Přístup zamítnut.'; return; }
      try {
        ITEMS = await decryptVault(d.blob, pw);
        masterPass = pw;
        serverCipherBlob = d.blob;
        document.getElementById('unlock-card').style.display = 'none';
        document.getElementById('vault-workspace').style.display = 'block';
        renderItems();
      } catch (e) {
        msg.style.color = '#fca5a5';
        msg.textContent = 'Trezor je uvolněn, ale heslo k dešifrování nesedí.';
      }
    }

    function exportEncrypted() {
      if (!serverCipherBlob) return;
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([JSON.stringify(serverCipherBlob, null, 2)], { type: 'application/json' }));
      a.download = 'vaultpass-backup.vgpass.json';
      a.click();
    }

    initVaultPass();
  </script>
</body>
</html>
"""


def register_vaultpass(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    STATE_LOCK = ctx["STATE_LOCK"]
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    save_state = ctx["save_state"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]

    STATE.setdefault("vaultpass_vaults", {})

    @router.get("/pass", response_class=HTMLResponse)
    def vaultpass_page(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(VAULTPASS_HTML)

    @router.get("/api/pass/load")
    def vaultpass_load(request: Request):
        u = require_user(request)
        uname = u["username"].lower()
        rec = STATE.get("vaultpass_vaults", {}).get(uname)
        if rec:
            with STATE_LOCK:
                rec["last_active_ts"] = time.time()
                rec["last_active_at"] = now_iso()
        return {
            "ok": True,
            "blob": rec.get("blob") if rec else None,
            "legacy": rec.get("legacy") if rec else None,
        }

    @router.post("/api/pass/save")
    async def vaultpass_save(request: Request):
        u = require_user(request)
        body = await request.json()
        blob = body.get("blob")
        if not isinstance(blob, dict) or not blob.get("ct"):
            raise HTTPException(status_code=400, detail="Neplatný zašifrovaný balíček.")
        uname = u["username"].lower()
        with STATE_LOCK:
            rec = STATE.setdefault("vaultpass_vaults", {}).setdefault(uname, {})
            rec["blob"] = blob
            rec["last_active_ts"] = time.time()
            rec["last_active_at"] = now_iso()
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    @router.post("/api/pass/legacy/setup")
    async def vaultpass_legacy_setup(request: Request):
        u = require_user(request)
        body = await request.json()
        heir = str(body.get("heir") or "").strip().lower()
        days = max(7, min(365, int(body.get("days") or 60)))
        uname = u["username"].lower()
        with STATE_LOCK:
            rec = STATE.setdefault("vaultpass_vaults", {}).setdefault(uname, {})
            rec["legacy"] = {"heir": heir, "days": days}
            rec["last_active_ts"] = time.time()
            rec["last_active_at"] = now_iso()
        add_audit(u["username"], "VAULTPASS_LEGACY", "INFO", f"Nouzové dědictví nastaveno pro '{heir}' ({days} dní)")
        save_state(STATE, sync_hf=True)
        msg = f"🛡️ Časovač resetován! Dědic @{heir} získá přístup po {days} dnech neaktivity." if heir else "Nouzové dědictví deaktivováno."
        return {"ok": True, "message": msg}

    @router.get("/api/pass/legacy/claim")
    def vaultpass_legacy_claim(request: Request, owner: str = ""):
        u = require_user(request)
        target_name = owner.strip().lower()
        rec = STATE.get("vaultpass_vaults", {}).get(target_name)
        if not rec or not rec.get("blob"):
            raise HTTPException(status_code=404, detail="Trezor pro tohoto uživatele neexistuje.")
        leg = rec.get("legacy") or {}
        if not leg.get("heir") or leg["heir"] != u["username"].lower():
            raise HTTPException(status_code=403, detail="Nejsi oprávněný dědic tohoto trezoru.")

        elapsed_days = (time.time() - float(rec.get("last_active_ts") or time.time())) / 86400.0
        required_days = float(leg.get("days") or 60)
        if elapsed_days < required_days:
            remain = round(required_days - elapsed_days, 1)
            raise HTTPException(status_code=403, detail=f"Majitel byl nedávno aktivní. Do uvolnění zbývá ještě {remain} dní.")

        add_audit(u["username"], "VAULTPASS_INHERITED", "WARN", f"Uvolněn zděděný trezor uživatele {target_name}")
        return {"ok": True, "blob": rec["blob"]}

    app.include_router(router)
