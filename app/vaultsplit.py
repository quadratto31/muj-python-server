import re
import html
import json
import uuid
from datetime import datetime, date, timezone
from typing import Dict, Any, List
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse

VAULTSPLIT_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>VaultSplit & Hlídač Záruk — Účty s partou, QR Platby & Smlouvy</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
  <script src="https://cdnjs.cloudflare.com/ajax/libs/qrcodejs/1.0.0/qrcode.min.js"></script>
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; font-family: 'Inter', sans-serif; background: #050811; color: #f8fafc; padding: 22px 18px 80px; }
    .mono { font-family: 'JetBrains Mono', monospace; }
    .wrap { max-width: 1160px; margin: 0 auto; }
    .top { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; margin-bottom: 18px; }
    .tabs { display: flex; gap: 8px; margin-bottom: 18px; flex-wrap: wrap; }
    .tab { padding: 9px 16px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.12); background: rgba(255,255,255,0.04); color: #94a3b8; font-weight: 700; cursor: pointer; font-size: 13.5px; }
    .tab.active { background: rgba(56,189,248,0.16); color: #38bdf8; border-color: rgba(56,189,248,0.4); }
    .pane { display: none; }
    .pane.active { display: block; }
    .card { background: rgba(13,19,34,0.92); border: 1px solid rgba(255,255,255,0.1); border-radius: 18px; padding: 20px; margin-bottom: 16px; }
    .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
    @media (max-width: 900px) { .grid-2 { grid-template-columns: 1fr; } }
    .btn { display: inline-flex; align-items: center; justify-content: center; gap: 6px; padding: 9px 15px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.14); background: rgba(255,255,255,0.06); color: #fff; font-weight: 600; font-size: 13px; cursor: pointer; text-decoration: none; font-family: inherit; }
    .btn-primary { background: linear-gradient(135deg, #38bdf8, #6366f1); border: none; color: #fff; }
    .btn-danger { background: rgba(239,68,68,0.16); border-color: rgba(239,68,68,0.4); color: #fca5a5; }
    .btn-sm { padding: 6px 10px; font-size: 12px; border-radius: 8px; }
    .pill { display: inline-block; padding: 3px 9px; border-radius: 99px; font-size: 11px; font-weight: 700; background: rgba(56,189,248,0.15); color: #38bdf8; }
    .pill-ok { background: rgba(16,185,129,0.16); color: #34d399; }
    .pill-warn { background: rgba(245,158,11,0.18); color: #fbbf24; }
    .pill-bad { background: rgba(239,68,68,0.18); color: #fca5a5; }
    .input, select { width: 100%; padding: 10px 12px; border-radius: 10px; background: #040711; border: 1px solid rgba(255,255,255,0.15); color: #fff; font-size: 13.5px; margin-bottom: 10px; outline: none; font-family: inherit; }
    .row-item { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; padding: 12px 14px; border-radius: 12px; background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08); margin-bottom: 8px; }
    .qr-wrap { background: #fff; padding: 10px; border-radius: 10px; display: inline-block; margin-top: 8px; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="top">
      <div>
        <h1 style="margin:0; font-size:25px;">💸 VaultSplit & Hlídač Záruk</h1>
        <div style="color:#94a3b8; font-size:13px; margin-top:4px;">Rozpočítání účtů s přáteli + bankovní QR Platby + sledování záruk a předplatných</div>
      </div>
      <a class="btn btn-primary btn-sm" href="/">← Zpět do OS</a>
    </div>

    <div class="tabs">
      <button class="tab active" onclick="switchPane('pane-split', this)">💸 VaultSplit (Rozpočítat partu + QR)</button>
      <button class="tab" onclick="switchPane('pane-warr', this)">🧾 Hlídač Záruk & Předplatných</button>
    </div>

    <!-- 1. VAULTSPLIT -->
    <div class="pane active" id="pane-split">
      <div class="grid-2">
        <div class="card">
          <h2 style="margin:0 0 10px; font-size:18px;">➕ Nová skupina / Akce</h2>
          <form onsubmit="createGroup(event)">
            <input class="input" id="g-title" placeholder="Název akce (např. Chata Krkonoše 2026)" required>
            <input class="input" id="g-members" placeholder="Jména oddělená čárkou (např. Petr, Jana, Marek)" required>
            <button class="btn btn-primary" type="submit" style="width:100%;">Vytvořit skupinu</button>
          </form>

          <hr style="border:none; border-top:1px solid rgba(255,255,255,0.08); margin:16px 0;">
          <h3 style="margin:0 0 8px; font-size:15px;">Vybrat skupinu</h3>
          <select id="g-select" onchange="renderActiveGroup()"></select>
          <div id="g-share-box" style="display:none; font-size:12px; color:#94a3b8;">
            Sdílený odkaz pro partu (bez loginu): <a id="g-share-link" href="#" target="_blank" style="color:#38bdf8;" class="mono"></a>
          </div>
        </div>

        <div class="card" style="border-color:rgba(56,189,248,0.35);">
          <h2 style="margin:0 0 10px; font-size:18px;">🧾 Přidat účtenku / Výdaj</h2>
          <form onsubmit="addExpense(event)">
            <label style="font-size:12px; color:#94a3b8;">Kdo platil:</label>
            <select id="ex-payer" required></select>
            <input class="input" id="ex-title" placeholder="Za co (např. Nákup Tesco, Ubytování)" required>
            <input class="input" id="ex-amount" type="number" min="1" step="0.01" placeholder="Částka (Kč)" required>
            <button class="btn btn-primary" type="submit" style="width:100%;">Přidat výdaj do skupiny</button>
          </form>

          <hr style="border:none; border-top:1px solid rgba(255,255,255,0.08); margin:16px 0;">
          <h3 style="margin:0 0 8px; font-size:15px;">🏦 Účet člena (pro generování QR platby)</h3>
          <form onsubmit="saveMemberAccount(event)" style="display:flex; gap:8px; flex-wrap:wrap;">
            <select id="acc-member" style="flex:1; min-width:120px; margin:0;"></select>
            <input class="input mono" id="acc-iban" placeholder="123456789/0800 nebo IBAN" style="flex:1.4; min-width:160px; margin:0;" required>
            <button class="btn btn-sm btn-primary" type="submit">Uložit účet</button>
          </form>
        </div>
      </div>

      <div class="grid-2">
        <div class="card">
          <h2 style="margin:0 0 12px; font-size:18px;">🤝 Kdo komu kolik pošle (Minimální vyrovnání)</h2>
          <div id="settlements-box"></div>
        </div>
        <div class="card">
          <h2 style="margin:0 0 12px; font-size:18px;">📜 Seznam výdajů ve skupině</h2>
          <div id="expenses-box"></div>
        </div>
      </div>
    </div>

    <!-- 2. HLÍDAČ ZÁRUK & PŘEDPLATNÝCH -->
    <div class="pane" id="pane-warr">
      <div class="grid-2">
        <div class="card" style="border-color:rgba(16,185,129,0.35);">
          <h2 style="margin:0 0 10px; font-size:18px;">➕ Přidat záruku, smlouvu nebo předplatné</h2>
          <form onsubmit="addWarranty(event)">
            <select id="w-type">
              <option value="warranty">🛡️ Záruka na zboží (24 měsíců apod.)</option>
              <option value="sub">💳 Měsíční / Roční předplatné</option>
              <option value="contract">📄 Smlouva / Pojistka / STK</option>
            </select>
            <input class="input" id="w-name" placeholder="Název (např. Notebook Lenovo Alza, Pojistka auta)" required>
            <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px;">
              <div>
                <label style="font-size:11.5px; color:#94a3b8;">Datum nákupu / začátku</label>
                <input class="input" id="w-date" type="date" required>
              </div>
              <div>
                <label style="font-size:11.5px; color:#94a3b8;">Platnost / Záruka (měsíce)</label>
                <input class="input" id="w-months" type="number" value="24" min="1" max="240" required>
              </div>
            </div>
            <input class="input" id="w-price" type="number" min="0" value="0" placeholder="Cena (Kč)">
            <label style="font-size:11.5px; color:#94a3b8;">Připojit účtenku / smlouvu ze VFS (volitelné):</label>
            <select id="w-file"><option value="">-- Bez přílohy --</option></select>
            <button class="btn btn-primary" type="submit" style="width:100%;">💾 Uložit do hlídače</button>
          </form>
        </div>

        <div class="card">
          <h2 style="margin:0 0 12px; font-size:18px;">⏰ Aktivní záruky, smlouvy & předplatná</h2>
          <div id="w-summary" style="margin-bottom:12px; font-size:13.5px; color:#38bdf8;"></div>
          <div id="warr-list"></div>
        </div>
      </div>
    </div>
  </div>

  <script>
    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    let DATA = { groups: [], warranties: [], vfs_files: [] };

    function switchPane(id, btn) {
      document.querySelectorAll('.pane').forEach(p => p.classList.remove('active'));
      document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
      document.getElementById(id).classList.add('active');
      btn.classList.add('active');
    }

    async function loadAll() {
      const r = await fetch('/api/split/overview');
      if (!r.ok) { location.href = '/'; return; }
      DATA = await r.json();

      const gsel = document.getElementById('g-select');
      const prev = gsel.value;
      gsel.innerHTML = (DATA.groups || []).map(g => `<option value="${esc(g.id)}">${esc(g.title)} (${g.members.length} lidí)</option>`).join('');
      if (prev && DATA.groups.some(g => g.id === prev)) gsel.value = prev;
      renderActiveGroup();

      const fsel = document.getElementById('w-file');
      fsel.innerHTML = '<option value="">-- Bez přílohy --</option>' + (DATA.vfs_files || []).map(f => `<option value="${esc(f.id)}">${esc(f.name)}</option>`).join('');
      renderWarranties();
    }

    function renderActiveGroup() {
      const gid = document.getElementById('g-select').value;
      const g = (DATA.groups || []).find(x => x.id === gid);
      const sbox = document.getElementById('g-share-box');
      if (!g) {
        sbox.style.display = 'none';
        document.getElementById('settlements-box').innerHTML = '<div style="color:#94a3b8;font-size:13px;">Vytvoř nahoře první skupinu.</div>';
        document.getElementById('expenses-box').innerHTML = '';
        return;
      }
      sbox.style.display = 'block';
      const pubUrl = location.origin + '/split/g/' + g.share_code;
      const lnk = document.getElementById('g-share-link');
      lnk.href = pubUrl; lnk.textContent = pubUrl;

      const opts = g.members.map(m => `<option value="${esc(m)}">${esc(m)}</option>`).join('');
      document.getElementById('ex-payer').innerHTML = opts;
      document.getElementById('acc-member').innerHTML = opts;

      const exps = g.expenses || [];
      document.getElementById('expenses-box').innerHTML = exps.length ? exps.map(ex => `
        <div class="row-item">
          <div>
            <strong>${esc(ex.title)}</strong>
            <div style="font-size:12px; color:#94a3b8;">Platil: <strong>${esc(ex.payer)}</strong> • ${esc(ex.at.slice(0,10))}</div>
          </div>
          <div style="display:flex; align-items:center; gap:8px;">
            <strong style="color:#38bdf8;">${Number(ex.amount).toLocaleString('cs-CZ')} Kč</strong>
            <button class="btn btn-sm btn-danger" onclick="delExpense('${esc(g.id)}','${esc(ex.id)}')">✕</button>
          </div>
        </div>
      `).join('') : '<div style="color:#94a3b8;font-size:13px;">Zatím žádné výdaje. Přidej první účtenku!</div>';

      const setts = g.settlements || [];
      const sb = document.getElementById('settlements-box');
      if (!setts.length) {
        sb.innerHTML = '<div style="color:#34d399;font-size:13.5px;">✅ Vše vyrovnáno! Nikdo nikomu nic nedluží.</div>';
      } else {
        sb.innerHTML = setts.map((s, idx) => `
          <div class="row-item" style="flex-direction:column; align-items:flex-start;">
            <div style="width:100%; display:flex; justify-content:space-between; align-items:center;">
              <span><strong>${esc(s.from)}</strong> → <strong>${esc(s.to)}</strong></span>
              <strong style="font-size:17px; color:#34d399;">${Number(s.amount).toLocaleString('cs-CZ')} Kč</strong>
            </div>
            ${s.spayd ? `<div style="font-size:11.5px; color:#94a3b8;">IBAN: <span class="mono">${esc(s.iban)}</span></div><div class="qr-wrap"><div id="qr-${idx}"></div></div>` : `<div style="font-size:11.5px; color:#fbbf24;">Tip: Zadej vpravo číslo účtu pro <strong>${esc(s.to)}</strong> a zobrazí se QR kód.</div>`}
          </div>
        `).join('');
        if (window.QRCode) {
          setts.forEach((s, idx) => {
            if (s.spayd) new QRCode(document.getElementById('qr-' + idx), { text: s.spayd, width: 130, height: 130 });
          });
        }
      }
    }

    async function createGroup(e) {
      e.preventDefault();
      await fetch('/api/split/groups', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ title: document.getElementById('g-title').value.trim(), members: document.getElementById('g-members').value.trim() })
      });
      document.getElementById('g-title').value = '';
      document.getElementById('g-members').value = '';
      loadAll();
    }

    async function addExpense(e) {
      e.preventDefault();
      const gid = document.getElementById('g-select').value;
      if (!gid) { alert('Nejprve vytvoř skupinu!'); return; }
      await fetch('/api/split/groups/' + encodeURIComponent(gid) + '/expense', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          payer: document.getElementById('ex-payer').value,
          title: document.getElementById('ex-title').value.trim(),
          amount: Number(document.getElementById('ex-amount').value)
        })
      });
      document.getElementById('ex-title').value = '';
      document.getElementById('ex-amount').value = '';
      loadAll();
    }

    async function delExpense(gid, exid) {
      await fetch('/api/split/groups/' + encodeURIComponent(gid) + '/expense/' + encodeURIComponent(exid), { method: 'DELETE' });
      loadAll();
    }

    async function saveMemberAccount(e) {
      e.preventDefault();
      const gid = document.getElementById('g-select').value;
      if (!gid) return;
      const r = await fetch('/api/split/groups/' + encodeURIComponent(gid) + '/account', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ member: document.getElementById('acc-member').value, account: document.getElementById('acc-iban').value.trim() })
      });
      const d = await r.json();
      if (!r.ok) { alert(d.detail || 'Neplatný účet'); return; }
      document.getElementById('acc-iban').value = '';
      loadAll();
    }

    async function addWarranty(e) {
      e.preventDefault();
      await fetch('/api/split/warranties', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          kind: document.getElementById('w-type').value,
          name: document.getElementById('w-name').value.trim(),
          start_date: document.getElementById('w-date').value,
          months: Number(document.getElementById('w-months').value || 24),
          price: Number(document.getElementById('w-price').value || 0),
          file_id: document.getElementById('w-file').value
        })
      });
      document.getElementById('w-name').value = '';
      loadAll();
    }

    function renderWarranties() {
      const list = DATA.warranties || [];
      const subsSum = list.filter(w => w.kind === 'sub').reduce((a, b) => a + Number(b.price || 0), 0);
      document.getElementById('w-summary').textContent = `Sledováno položek: ${list.length} • Pravidelná předplatná: ${subsSum.toLocaleString('cs-CZ')} Kč`;
      document.getElementById('warr-list').innerHTML = list.length ? list.map(w => {
        const cls = w.days_left <= 0 ? 'pill-bad' : (w.days_left <= 30 ? 'pill-warn' : 'pill-ok');
        const txt = w.days_left <= 0 ? 'VYPRŠELO' : `Zbývá ${w.days_left} dní`;
        return `<div class="row-item">
          <div>
            <span class="pill ${cls}">${txt}</span> <strong>${esc(w.name)}</strong>
            <div style="font-size:12px; color:#94a3b8; margin-top:4px;">Konec: ${esc(w.end_date)} • Cena: ${w.price} Kč ${w.file_id ? `• <a href="/api/files/raw/${esc(w.file_id)}" target="_blank" style="color:#38bdf8;">Účtenka ↗</a>` : ''}</div>
          </div>
          <button class="btn btn-sm btn-danger" onclick="delWarranty('${esc(w.id)}')">✕</button>
        </div>`;
      }).join('') : '<div style="color:#94a3b8;font-size:13px;">Zatím žádné záruky ani smlouvy.</div>';
    }

    async function delWarranty(id) {
      await fetch('/api/split/warranties/' + encodeURIComponent(id), { method: 'DELETE' });
      loadAll();
    }

    document.getElementById('w-date').valueAsDate = new Date();
    loadAll();
  </script>
</body>
</html>
"""

PUBLIC_SPLIT_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>__TITLE__ — Vyrovnání účtů (VaultSplit)</title>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/qrcodejs/1.0.0/qrcode.min.js"></script>
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; font-family: -apple-system, BlinkMacSystemFont, 'Inter', sans-serif; background: #040711; color: #f8fafc; padding: 26px 18px 80px; }
    .wrap { max-width: 780px; margin: 0 auto; }
    .card { background: rgba(13,19,34,0.92); border: 1px solid rgba(255,255,255,0.1); border-radius: 18px; padding: 22px; margin-bottom: 16px; }
    .row { padding: 12px; border-radius: 12px; background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08); margin-bottom: 10px; }
    .qr { background: #fff; padding: 10px; border-radius: 10px; display: inline-block; margin-top: 8px; }
  </style>
</head>
<body>
  <div class="wrap">
    <h1 style="margin:0 0 6px;">💸 __TITLE__</h1>
    <p style="color:#94a3b8; margin-top:0;">Přehled společných výdajů a QR kódy pro okamžité vyrovnání</p>
    <div class="card">
      <h2 style="margin:0 0 12px;">🤝 Kdo komu platí</h2>
      <div id="pub-setts"></div>
    </div>
    <div class="card">
      <h2 style="margin:0 0 12px;">🧾 Účtenky</h2>
      <div id="pub-exps"></div>
    </div>
    <div style="text-align:center; color:#94a3b8; font-size:13px; margin-top:24px;">
      Spočítáno zdarma přes <strong>VaultGrid Split</strong> — <a href="/welcome" style="color:#38bdf8; text-decoration:none; font-weight:700;">Vytvoř si vlastní účet zdarma →</a>
    </div>
  </div>
  <script>
    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    const DATA = __GROUP_JSON__;
    const sb = document.getElementById('pub-setts');
    sb.innerHTML = DATA.settlements.length ? DATA.settlements.map((s, i) => `
      <div class="row">
        <div style="display:flex; justify-content:space-between; align-items:center;">
          <span><strong>${esc(s.from)}</strong> → <strong>${esc(s.to)}</strong></span>
          <strong style="color:#34d399; font-size:18px;">${Number(s.amount).toLocaleString('cs-CZ')} Kč</strong>
        </div>
        ${s.spayd ? `<div style="font-size:12px; color:#94a3b8; margin-top:4px;">IBAN: ${esc(s.iban)}</div><div class="qr"><div id="pqr-${i}"></div></div>` : ''}
      </div>`).join('') : '<div style="color:#34d399;">✅ Vše vyrovnáno!</div>';
    if (window.QRCode) DATA.settlements.forEach((s, i) => { if (s.spayd) new QRCode(document.getElementById('pqr-' + i), { text: s.spayd, width: 150, height: 150 }); });

    document.getElementById('pub-exps').innerHTML = DATA.expenses.map(ex => `
      <div class="row" style="display:flex; justify-content:space-between;">
        <span><strong>${esc(ex.title)}</strong> (platil ${esc(ex.payer)})</span>
        <strong>${Number(ex.amount).toLocaleString('cs-CZ')} Kč</strong>
      </div>`).join('') || '<div style="color:#94a3b8;">Žádné výdaje.</div>';
  </script>
</body>
</html>
"""


def _cz_to_iban(raw_acc: str) -> str:
    clean = re.sub(r"\s+", "", raw_acc.strip()).upper()
    if re.match(r"^[A-Z]{2}[0-9]{2}[A-Z0-9]{10,30}$", clean):
        return clean
    m = re.match(r"^(?:([0-9]{1,6})-)?([0-9]{2,10})/([0-9]{4})$", clean)
    if not m:
        raise ValueError("Zadej platný český účet (např. 123456789/0800) nebo IBAN.")
    bban = f"{m.group(3).zfill(4)}{(m.group(1) or '').zfill(6)}{m.group(2).zfill(10)}"
    check = 98 - (int(bban + "123500") % 97)
    return f"CZ{check:02d}{bban}"


def _build_spayd(iban: str, amount: float, msg: str) -> str:
    safe_msg = re.sub(r"[^a-zA-Z0-9 ._-]", "", msg)[:40]
    return f"SPD*1.0*ACC:{iban}*AM:{amount:.2f}*CC:CZK*MSG:{safe_msg}"


def _compute_settlements(members: List[str], expenses: List[Dict[str, Any]], accounts: Dict[str, str], title: str) -> List[Dict[str, Any]]:
    if not members or not expenses:
        return []
    balances = {m: 0.0 for m in members}
    n = len(members)
    for ex in expenses:
        amt = float(ex.get("amount") or 0)
        payer = ex.get("payer")
        if payer not in balances:
            balances[payer] = 0.0
        balances[payer] += amt
        share = amt / n
        for m in members:
            balances[m] -= share

    debtors = sorted([[m, -b] for m, b in balances.items() if b < -0.5], key=lambda x: x[1], reverse=True)
    creditors = sorted([[m, b] for m, b in balances.items() if b > 0.5], key=lambda x: x[1], reverse=True)

    out = []
    i = j = 0
    while i < len(debtors) and j < len(creditors):
        d_name, d_amt = debtors[i]
        c_name, c_amt = creditors[j]
        pay = round(min(d_amt, c_amt), 2)
        if pay >= 1.0:
            iban = accounts.get(c_name, "")
            spayd = _build_spayd(iban, pay, f"VaultSplit {title}") if iban else ""
            out.append({"from": d_name, "to": c_name, "amount": pay, "iban": iban, "spayd": spayd})
        debtors[i][1] -= pay
        creditors[j][1] -= pay
        if debtors[i][1] < 0.5:
            i += 1
        if creditors[j][1] < 0.5:
            j += 1
    return out


def _add_months_str(start_str: str, months: int) -> tuple[str, int]:
    try:
        dt = date.fromisoformat(start_str[:10])
    except Exception:
        dt = date.today()
    y = dt.year + (dt.month - 1 + months) // 12
    m = (dt.month - 1 + months) % 12 + 1
    d = min(dt.day, [31, 29 if y % 4 == 0 and (y % 100 != 0 or y % 400 == 0) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1])
    end_dt = date(y, m, d)
    return end_dt.isoformat(), (end_dt - date.today()).days


def register_vaultsplit(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    STATE_LOCK = ctx["STATE_LOCK"]
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    save_state = ctx["save_state"]
    now_iso = ctx["now_iso"]

    STATE.setdefault("split_groups", [])
    STATE.setdefault("warranties", [])

    def _enrich_group(g: Dict[str, Any]) -> Dict[str, Any]:
        return {
            **g,
            "settlements": _compute_settlements(g.get("members", []), g.get("expenses", []), g.get("accounts", {}), g.get("title", "")),
        }

    @router.get("/split", response_class=HTMLResponse)
    def split_page(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(VAULTSPLIT_HTML)

    @router.get("/split/g/{share_code}", response_class=HTMLResponse)
    def split_public_group(share_code: str):
        clean = re.sub(r"[^a-zA-Z0-9]", "", share_code)
        g = next((x for x in STATE.get("split_groups", []) if x.get("share_code") == clean), None)
        if not g:
            return HTMLResponse("<h2 style='font-family:sans-serif;padding:40px;'>Skupina nenalezena.</h2>", status_code=404)
        enriched = _enrich_group(g)
        page = (
            PUBLIC_SPLIT_HTML
            .replace("__TITLE__", html.escape(g["title"]))
            .replace("__GROUP_JSON__", json.dumps({"expenses": g.get("expenses", []), "settlements": enriched["settlements"]}, ensure_ascii=False))
        )
        return HTMLResponse(page)

    @router.get("/api/split/overview")
    def split_overview(request: Request):
        u = require_user(request)
        uname = u["username"].lower()
        groups = [_enrich_group(g) for g in STATE.get("split_groups", []) if g.get("owner", "").lower() == uname]
        warrs = []
        for w in STATE.get("warranties", []):
            if w.get("owner", "").lower() == uname:
                end_d, days_left = _add_months_str(w.get("start_date", ""), int(w.get("months") or 24))
                warrs.append({**w, "end_date": end_d, "days_left": days_left})
        warrs.sort(key=lambda x: x["days_left"])
        vfs_files = [
            {"id": f["id"], "name": f["name"]}
            for f in STATE.get("files", [])
            if f.get("type") == "file" and not f.get("trashed")
        ]
        return {"ok": True, "groups": groups, "warranties": warrs, "vfs_files": vfs_files}

    @router.post("/api/split/groups")
    async def split_create_group(request: Request):
        u = require_user(request)
        body = await request.json()
        title = str(body.get("title") or "").strip()[:80]
        members = [m.strip()[:30] for m in str(body.get("members") or "").split(",") if m.strip()]
        if not title or len(members) < 2:
            raise HTTPException(status_code=400, detail="Zadej název a alespoň 2 členy oddělené čárkou.")
        g = {
            "id": f"grp_{uuid.uuid4().hex[:8]}",
            "share_code": uuid.uuid4().hex[:8],
            "owner": u["username"],
            "title": title,
            "members": members,
            "accounts": {},
            "expenses": [],
            "created_at": now_iso(),
        }
        with STATE_LOCK:
            STATE.setdefault("split_groups", []).insert(0, g)
        save_state(STATE, sync_hf=True)
        return {"ok": True, "id": g["id"]}

    @router.post("/api/split/groups/{gid}/expense")
    async def split_add_expense(gid: str, request: Request):
        u = require_user(request)
        body = await request.json()
        with STATE_LOCK:
            g = next((x for x in STATE.get("split_groups", []) if x["id"] == gid and x.get("owner", "").lower() == u["username"].lower()), None)
            if not g:
                raise HTTPException(status_code=404)
            g.setdefault("expenses", []).insert(0, {
                "id": f"ex_{uuid.uuid4().hex[:8]}",
                "payer": str(body.get("payer") or g["members"][0]),
                "title": str(body.get("title") or "Výdaj").strip()[:80],
                "amount": max(0.1, float(body.get("amount") or 0)),
                "at": now_iso(),
            })
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    @router.delete("/api/split/groups/{gid}/expense/{exid}")
    def split_del_expense(gid: str, exid: str, request: Request):
        u = require_user(request)
        with STATE_LOCK:
            g = next((x for x in STATE.get("split_groups", []) if x["id"] == gid and x.get("owner", "").lower() == u["username"].lower()), None)
            if g:
                g["expenses"] = [e for e in g.get("expenses", []) if e["id"] != exid]
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    @router.post("/api/split/groups/{gid}/account")
    async def split_set_account(gid: str, request: Request):
        u = require_user(request)
        body = await request.json()
        try:
            iban = _cz_to_iban(str(body.get("account") or ""))
        except ValueError as ve:
            raise HTTPException(status_code=400, detail=str(ve))
        with STATE_LOCK:
            g = next((x for x in STATE.get("split_groups", []) if x["id"] == gid and x.get("owner", "").lower() == u["username"].lower()), None)
            if not g:
                raise HTTPException(status_code=404)
            g.setdefault("accounts", {})[str(body.get("member") or "")] = iban
        save_state(STATE, sync_hf=True)
        return {"ok": True, "iban": iban}

    @router.post("/api/split/warranties")
    async def split_add_warranty(request: Request):
        u = require_user(request)
        body = await request.json()
        item = {
            "id": f"wr_{uuid.uuid4().hex[:8]}",
            "owner": u["username"],
            "kind": str(body.get("kind") or "warranty"),
            "name": str(body.get("name") or "Položka").strip()[:80],
            "start_date": str(body.get("start_date") or now_iso()[:10])[:10],
            "months": max(1, int(body.get("months") or 24)),
            "price": max(0, float(body.get("price") or 0)),
            "file_id": str(body.get("file_id") or ""),
            "created_at": now_iso(),
        }
        with STATE_LOCK:
            STATE.setdefault("warranties", []).insert(0, item)
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    @router.delete("/api/split/warranties/{wid}")
    def split_del_warranty(wid: str, request: Request):
        u = require_user(request)
        with STATE_LOCK:
            STATE["warranties"] = [w for w in STATE.get("warranties", []) if not (w["id"] == wid and w.get("owner", "").lower() == u["username"].lower())]
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    app.include_router(router)
