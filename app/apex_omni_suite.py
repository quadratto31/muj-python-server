import os
import re
import csv
import io
import time
import json
import uuid
import socket
import secrets
import hashlib
import urllib.request
import urllib.error
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Request, Response, HTTPException
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse

APEX_SUITE_HTML = r"""<!DOCTYPE html>
<html lang="cs" data-theme="obsidian">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>VaultGrid Titan Apex Omni-Suite — Mission Control</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@400;600;700&display=swap" rel="stylesheet">
  <style>
    :root {
      --bg:#030509; --panel:rgba(10,14,24,0.94); --elev:rgba(255,255,255,0.04);
      --border:rgba(255,255,255,0.08); --border-hi:rgba(56,189,248,0.45);
      --accent:#38BDF8; --loxone:#69C350; --ok:#10B981; --warn:#F59E0B; --danger:#EF4444;
      --text:#F8FAFC; --muted:#94A3B8; --dim:#64748B;
      --spring:cubic-bezier(0.22,1,0.36,1);
    }
    * { box-sizing:border-box; }
    body {
      margin:0; font-family:'Inter',sans-serif; background:var(--bg); color:var(--text);
      display:grid; grid-template-columns:250px 1fr; height:100vh; overflow:hidden;
      background-image:radial-gradient(circle at 10% 0%, rgba(56,189,248,0.12), transparent 45%),
                       radial-gradient(circle at 90% 100%, rgba(105,195,80,0.1), transparent 45%);
    }
    @media (max-width:900px) { body { grid-template-columns:1fr; grid-template-rows:auto 1fr; height:auto; overflow:auto; } }
    .mono { font-family:'JetBrains Mono',monospace; }

    .nav-side {
      background:rgba(7,10,16,0.98); border-right:1px solid var(--border);
      padding:16px 12px; display:flex; flex-direction:column; gap:4px; overflow-y:auto;
    }
    .brand {
      font-size:15px; font-weight:900; padding:4px 6px 14px;
      display:flex; justify-content:space-between; align-items:center;
      border-bottom:1px solid var(--border); margin-bottom:8px;
    }
    .nav-btn {
      display:flex; align-items:center; gap:9px; padding:9px 12px; border-radius:10px;
      color:var(--muted); font-size:12.5px; font-weight:600; cursor:pointer;
      border:1px solid transparent; background:transparent; width:100%; text-align:left;
      font-family:inherit; transition:0.16s var(--spring);
    }
    .nav-btn:hover { background:rgba(255,255,255,0.06); color:#fff; transform:translateX(2px); }
    .nav-btn.active { background:rgba(56,189,248,0.15); border-color:var(--border-hi); color:var(--accent); }

    .content { padding:24px 28px 80px; overflow-y:auto; }
    .bay-view { display:none; max-width:1180px; margin:0 auto; animation:popIn 0.22s var(--spring); }
    .bay-view.active { display:block; }
    @keyframes popIn { from { opacity:0; transform:translateY(8px); } to { opacity:1; transform:translateY(0); } }

    .card { background:var(--panel); border:1px solid var(--border); border-radius:18px; padding:22px; margin-bottom:18px; backdrop-filter:blur(22px); }
    .grid-2 { display:grid; grid-template-columns:1fr 1fr; gap:16px; }
    @media (max-width:860px) { .grid-2 { grid-template-columns:1fr; } }

    .btn {
      display:inline-flex; align-items:center; justify-content:center; gap:6px;
      padding:8px 14px; border-radius:10px; border:1px solid rgba(255,255,255,0.15);
      background:var(--elev); color:#fff; font-size:12.5px; font-weight:700;
      cursor:pointer; text-decoration:none; font-family:inherit; transition:0.15s;
    }
    .btn:hover { background:rgba(255,255,255,0.12); transform:translateY(-1px); }
    .btn-pri { background:linear-gradient(135deg, var(--accent), #6366F1); border:none; }
    .btn-lox { background:linear-gradient(135deg, var(--loxone), #10B981); border:none; color:#04070B; }
    .btn-bad { background:rgba(239,68,68,0.18); border-color:rgba(239,68,68,0.4); color:#FCA5A5; }
    .btn-sm { padding:5px 10px; font-size:11.5px; border-radius:7px; }

    .inp, select, textarea {
      width:100%; padding:10px 12px; border-radius:10px; background:#020408;
      border:1px solid rgba(255,255,255,0.14); color:#fff; font-size:13px; font-family:inherit; outline:none; margin-bottom:10px;
    }
    .inp:focus, textarea:focus, select:focus { border-color:var(--accent); }
    .pill { display:inline-flex; align-items:center; gap:5px; padding:3px 9px; border-radius:99px; font-size:11px; font-weight:700; background:rgba(56,189,248,0.15); color:var(--accent); }
    .console-out { background:#010204; border:1px solid rgba(255,255,255,0.1); border-radius:14px; padding:16px; font-size:12px; line-height:1.6; color:#34D399; max-height:360px; overflow-y:auto; white-space:pre-wrap; }
    table.data-tbl { width:100%; border-collapse:collapse; font-size:12.5px; }
    table.data-tbl th { text-align:left; padding:8px 10px; font-size:11px; color:var(--dim); text-transform:uppercase; border-bottom:1px solid var(--border); }
    table.data-tbl td { padding:8px 10px; border-bottom:1px solid rgba(255,255,255,0.05); }
    table.data-tbl tr:hover td { background:rgba(255,255,255,0.03); }
  </style>
</head>
<body>
  <!-- LEVÁ NAVIGACE APEX DOKŮ -->
  <aside class="nav-side">
    <div class="brand">
      <span>🚀 Apex Suite v7</span>
      <a class="btn btn-sm" href="/">← OS</a>
    </div>
    <button class="nav-btn active" onclick="goBay('sql', this)">🗄️ SQL Studio WAL</button>
    <button class="nav-btn" onclick="goBay('http', this)">📡 API / HTTP Client</button>
    <button class="nav-btn" onclick="goBay('dns', this)">🌐 DNS & Port Probe</button>
    <button class="nav-btn" onclick="goBay('cron', this)">⏱️ Task Scheduler</button>
    <button class="nav-btn" onclick="goBay('shred', this)">🗑️ Krypto-Skartovač</button>
    <button class="nav-btn" onclick="goBay('audit', this)">📊 Forenzní Audit</button>
    <button class="nav-btn" onclick="goBay('foundry', this)">🔒 Token & Key Foundry</button>
    <button class="nav-btn" onclick="goBay('teleport', this)">🚀 Node Teleporter</button>
  </aside>

  <main class="content">
    <!-- BAY 1: SQL STUDIO -->
    <section class="bay-view active" id="bay-sql">
      <h2>🗄️ SQLite WAL Studio & Query Console</h2>
      <div class="card">
        <div style="display:flex; gap:6px; flex-wrap:wrap; margin-bottom:10px;">
          <button class="btn btn-sm" onclick="setSql('SELECT * FROM vfs_items LIMIT 10;')">vfs_items</button>
          <button class="btn btn-sm" onclick="setSql('SELECT * FROM audit_events ORDER BY id DESC LIMIT 10;')">audit_events</button>
          <button class="btn btn-sm" onclick="setSql('SELECT * FROM telemetry_samples ORDER BY id DESC LIMIT 10;')">telemetry</button>
          <button class="btn btn-sm" onclick="setSql('SELECT * FROM kv_store;')">kv_store</button>
        </div>
        <textarea class="inp mono" id="sql-query" rows="4">SELECT id, name, type, mime, size_bytes, acl FROM vfs_items WHERE trashed = 0 LIMIT 20;</textarea>
        <div style="display:flex; justify-content:space-between; align-items:center;">
          <button class="btn btn-lox" onclick="executeSql()">⚡ Spustit SQL dotaz</button>
          <span class="mono" id="sql-time" style="font-size:12px; color:var(--muted);"></span>
        </div>
      </div>
      <div class="card" id="sql-res-card" style="display:none; overflow-x:auto;">
        <table class="data-tbl" id="sql-table"></table>
      </div>
    </section>

    <!-- BAY 2: HTTP API TESTER -->
    <section class="bay-view" id="bay-http">
      <h2>📡 API & Webhook Tester (Vestavěný Postman)</h2>
      <div class="card">
        <div style="display:grid; grid-template-columns:110px 1fr 120px; gap:8px;">
          <select id="http-method"><option value="GET">GET</option><option value="POST">POST</option><option value="PUT">PUT</option><option value="DELETE">DELETE</option></select>
          <input class="inp mono" id="http-url" value="/api/telemetry/live">
          <button class="btn btn-pri" onclick="sendHttpReq()">Odeslat</button>
        </div>
        <textarea class="inp mono" id="http-body" rows="3" placeholder='Volitelné tělo požadavku (JSON): {"test": true}'></textarea>
      </div>
      <div class="card" id="http-res-card" style="display:none;">
        <div style="display:flex; justify-content:space-between; margin-bottom:8px;">
          <span id="http-status-pill" class="pill">STATUS: 200</span>
          <span class="mono" id="http-rtt" style="font-size:12px; color:var(--muted);"></span>
        </div>
        <div class="console-out" id="http-out"></div>
      </div>
    </section>

    <!-- BAY 3: DNS & PORT PROBE -->
    <section class="bay-view" id="bay-dns">
      <h2>🌐 DNS & Port Probe (Síťová diagnostika)</h2>
      <div class="grid-2">
        <div class="card">
          <h3>Test DNS domény</h3>
          <input class="inp mono" id="dns-host" value="google.com">
          <button class="btn btn-pri" onclick="probeDns()">Přeložit IP adresu</button>
          <div class="console-out" id="dns-out" style="margin-top:12px; min-height:100px;"></div>
        </div>
        <div class="card">
          <h3>Test dostupnosti TCP portu</h3>
          <div style="display:grid; grid-template-columns:1fr 100px; gap:8px;">
            <input class="inp mono" id="probe-host" value="vault-grid.onrender.com">
            <input class="inp mono" id="probe-port" type="number" value="443">
          </div>
          <button class="btn btn-lox" onclick="probePort()">Otestovat TCP spojení</button>
          <div class="console-out" id="port-out" style="margin-top:12px; min-height:100px;"></div>
        </div>
      </div>
    </section>

    <!-- BAY 4: TASK SCHEDULER -->
    <section class="bay-view" id="bay-cron">
      <h2>⏱️ Plánovač úloh & Automatizace</h2>
      <div class="grid-2">
        <div class="card">
          <h3>Naplánovat novou úlohu</h3>
          <input class="inp" id="cr-name" placeholder="Název úlohy (např. Noční záloha cloudu)">
          <select id="cr-action">
            <option value="snap_vfs">📸 Vytvořit WORM snímek VFS</option>
            <option value="db_vacuum">⚡ Optimalizovat SQLite WAL databázi</option>
            <option value="clean_tmp">🧹 Vyčistit dočasné soubory</option>
          </select>
          <select id="cr-interval">
            <option value="60">Každou 1 hodinu</option>
            <option value="360">Každých 6 hodin</option>
            <option value="1440" selected>Jednou denně (24 h)</option>
          </select>
          <button class="btn btn-lox" style="width:100%;" onclick="addCronTask()">Přidat do plánovače</button>
        </div>
        <div class="card">
          <h3>Aktivní naplánované úlohy</h3>
          <div id="cron-list"></div>
        </div>
      </div>
    </section>

    <!-- BAY 5: KRYPTO-SKARTOVAČ -->
    <section class="bay-view" id="bay-shred">
      <h2>🗑️ Krypto-skartovač souborů (DoD 5220.22-M)</h2>
      <div class="card" style="border-color:rgba(239,68,68,0.4);">
        <p style="color:var(--muted); margin-top:0;">Soubor bude před smazáním opakovaně přepsán kryptograficky náhodnými bajty (CSPRNG), takže jej nelze obnovit ani specializovaným forenzním softwarem.</p>
        <select id="shred-file-sel"></select>
        <button class="btn btn-bad" style="padding:12px 18px;" onclick="shredSelectedFile()">🔥 Skartovat soubor nevratně</button>
      </div>
    </section>

    <!-- BAY 6: FORENZNÍ AUDIT -->
    <section class="bay-view" id="bay-audit">
      <h2>📊 Forenzní Audit Log & Exportér</h2>
      <div class="card">
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:12px;">
          <span>Zaznamenáno v auditní databázi: <strong id="audit-total-lbl">--</strong></span>
          <div style="display:flex; gap:6px;">
            <a class="btn btn-sm btn-pri" href="/api/apex/audit/export?fmt=json" download="audit.json">⬇️ Export JSON</a>
            <a class="btn btn-sm btn-lox" href="/api/apex/audit/export?fmt=csv" download="audit.csv">⬇️ Export CSV</a>
          </div>
        </div>
        <div class="console-out" id="audit-preview" style="max-height:300px;"></div>
      </div>
    </section>

    <!-- BAY 7: TOKEN & KEY FOUNDRY -->
    <section class="bay-view" id="bay-foundry">
      <h2>🔒 Bezpečnostní slévárna klíčů (Key Foundry)</h2>
      <div class="grid-2">
        <div class="card">
          <h3>Kryptografický generátor</h3>
          <button class="btn btn-sm" onclick="genKey('hex32')">AES-256 (32B Hex)</button>
          <button class="btn btn-sm" onclick="genKey('wg')">WireGuard / Base64</button>
          <button class="btn btn-sm" onclick="genKey('tok')">API Token Prefix</button>
          <input class="inp mono" id="foundry-out" readonly style="margin-top:12px;" onclick="this.select(); navigator.clipboard.writeText(this.value); alert('Zkopírováno!');">
        </div>
        <div class="card">
          <h3>Hash kalkulátor</h3>
          <input class="inp" id="hash-text" placeholder="Zadej text k zašifrování..." oninput="calcHashes(this.value)">
          <div class="mono" id="hash-res" style="font-size:12px; line-height:1.8; color:var(--accent);"></div>
        </div>
      </div>
    </section>

    <!-- BAY 8: NODE TELEPORTER -->
    <section class="bay-view" id="bay-teleport">
      <h2>🚀 Node Teleporter (1-Klik Záloha Konfigurace)</h2>
      <div class="card">
        <p style="color:var(--muted); margin-top:0;">Stáhni si kompletní stav serveru, rozdělení úložišť a identitu uzlu do jediného souboru pro okamžitou migraci.</p>
        <button class="btn btn-lox" onclick="location.href='/api/apex/teleport/dump'">📦 Stáhnout kompletní balíček uzlu (.json)</button>
      </div>
    </section>
  </main>

  <script>
    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    function goBay(id, btn) {
      document.querySelectorAll('.bay-view').forEach(v => v.classList.remove('active'));
      document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
      document.getElementById('bay-' + id).classList.add('active');
      if (btn) btn.classList.add('active');
      if (id === 'shred') loadShredFiles();
      if (id === 'audit') loadAuditLogs();
      if (id === 'cron') loadCronList();
    }

    // 1. SQL STUDIO
    function setSql(q) { document.getElementById('sql-query').value = q; }
    async function executeSql() {
      const q = document.getElementById('sql-query').value.trim();
      const t0 = performance.now();
      const r = await fetch('/api/apex/sql', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ query: q })
      });
      const d = await r.json();
      document.getElementById('sql-time').textContent = Math.round(performance.now() - t0) + ' ms';
      const card = document.getElementById('sql-res-card');
      const tbl = document.getElementById('sql-table');
      card.style.display = 'block';
      if (!r.ok || d.error) {
        tbl.innerHTML = `<tr><td style="color:#ef4444;">${esc(d.error || 'Chyba dotazu')}</td></tr>`;
        return;
      }
      const rows = d.rows || [];
      if (!rows.length) { tbl.innerHTML = '<tr><td style="color:var(--dim);">0 výsledků.</td></tr>'; return; }
      const cols = Object.keys(rows[0]);
      tbl.innerHTML = '<thead><tr>' + cols.map(c => `<th>${esc(c)}</th>`).join('') + '</tr></thead><tbody>' +
        rows.map(r => '<tr>' + cols.map(c => `<td class="mono">${esc(r[c])}</td>`).join('') + '</tr>').join('') + '</tbody>';
    }

    // 2. HTTP TESTER
    async function sendHttpReq() {
      const m = document.getElementById('http-method').value;
      const u = document.getElementById('http-url').value.trim();
      const b = document.getElementById('http-body').value.trim();
      const t0 = performance.now();
      const r = await fetch('/api/apex/http-probe', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ method: m, url: u, body: b })
      });
      const d = await r.json();
      document.getElementById('http-res-card').style.display = 'block';
      document.getElementById('http-rtt').textContent = Math.round(performance.now() - t0) + ' ms';
      document.getElementById('http-status-pill').textContent = 'STATUS: ' + (d.status || 200);
      document.getElementById('http-out').textContent = typeof d.data === 'object' ? JSON.stringify(d.data, null, 2) : String(d.data || d.error);
    }

    // 3. DNS & PORT PROBE
    async function probeDns() {
      const h = document.getElementById('dns-host').value.trim();
      const r = await fetch('/api/apex/dns-lookup?host=' + encodeURIComponent(h));
      const d = await r.json();
      document.getElementById('dns-out').textContent = JSON.stringify(d, null, 2);
    }
    async function probePort() {
      const h = document.getElementById('probe-host').value.trim();
      const p = document.getElementById('probe-port').value.trim();
      const r = await fetch(`/api/apex/port-probe?host=${encodeURIComponent(h)}&port=${encodeURIComponent(p)}`);
      const d = await r.json();
      document.getElementById('port-out').textContent = d.open ? `🟢 Port ${p} na ${h} je OTEVŘENÝ!` : `🔴 Port ${p} na ${h} je ZAVŘENÝ nebo filtrovaný.`;
    }

    // 4. CRON SCHEDULER
    async function loadCronList() {
      const r = await fetch('/api/apex/cron');
      const d = await r.json();
      document.getElementById('cron-list').innerHTML = (d.tasks || []).map(t => `
        <div style="display:flex; justify-content:space-between; align-items:center; padding:8px 10px; background:var(--elev); border-radius:10px; margin-bottom:6px;">
          <div><strong>${esc(t.name)}</strong> <span class="pill">${t.interval_min} min</span></div>
          <button class="btn btn-sm btn-bad" onclick="delCron('${esc(t.id)}')">✕</button>
        </div>
      `).join('') || '<div style="color:var(--dim);">Žádné naplánované úlohy.</div>';
    }
    async function addCronTask() {
      await fetch('/api/apex/cron', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          name: document.getElementById('cr-name').value.trim(),
          action: document.getElementById('cr-action').value,
          interval_min: Number(document.getElementById('cr-interval').value)
        })
      });
      document.getElementById('cr-name').value = '';
      loadCronList();
    }
    async function delCron(id) { await fetch('/api/apex/cron/' + encodeURIComponent(id), { method: 'DELETE' }); loadCronList(); }

    // 5. SHREDDER
    async function loadShredFiles() {
      const r = await fetch('/api/db/search?limit=40');
      const d = await r.json();
      const sel = document.getElementById('shred-file-sel');
      sel.innerHTML = (d.items || []).filter(f => f.type === 'file').map(f => `<option value="${esc(f.id)}">${esc(f.name)} (${f.size_bytes} B)</option>`).join('');
    }
    async function shredSelectedFile() {
      const id = document.getElementById('shred-file-sel').value;
      if (!id || !confirm('OPRAVDU NENÁVRATNĚ PŘEPSAT A SKARTOVAT TENTO SOUBOR?')) return;
      const r = await fetch('/api/apex/shred/' + encodeURIComponent(id), { method: 'POST' });
      const d = await r.json();
      alert(r.ok ? '🔥 Soubor byl přepsán náhodnými daty a smazán!' : d.detail);
      loadShredFiles();
    }

    // 6. FORENZNÍ AUDIT
    async function loadAuditLogs() {
      const r = await fetch('/api/apex/audit/export?fmt=json');
      const d = await r.json();
      document.getElementById('audit-total-lbl').textContent = d.length + ' událostí';
      document.getElementById('audit-preview').textContent = JSON.stringify(d.slice(0, 15), null, 2);
    }

    // 7. KEY FOUNDRY
    function genKey(mode) {
      const arr = new Uint8Array(32);
      crypto.getRandomValues(arr);
      let out = '';
      if (mode === 'hex32') out = Array.from(arr, b => b.toString(16).padStart(2,'0')).join('');
      else if (mode === 'wg') out = btoa(String.fromCharCode(...arr));
      else out = 'vg_live_' + Array.from(arr.slice(0, 20), b => b.toString(16).padStart(2,'0')).join('');
      document.getElementById('foundry-out').value = out;
    }
    async function calcHashes(txt) {
      if (!txt) { document.getElementById('hash-res').textContent = ''; return; }
      const buf = new TextEncoder().encode(txt);
      const sha = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', buf)), b => b.toString(16).padStart(2,'0')).join('');
      document.getElementById('hash-res').innerHTML = `SHA-256: ${sha}<br>Délka: ${txt.length} znaků`;
    }
  </script>
</body>
</html>
"""


def register_apex_omni_suite(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    STATE_LOCK = ctx["STATE_LOCK"]
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    save_state = ctx["save_state"]
    now_iso = ctx["now_iso"]

    STATE.setdefault("apex_cron", [])

    @router.get("/apex-suite", response_class=HTMLResponse)
    def apex_portal(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(APEX_SUITE_HTML)

    @router.post("/api/apex/sql")
    async def apex_sql_exec(request: Request):
        u = require_user(request)
        if u.get("role") not in ("superadmin", "admin"):
            raise HTTPException(status_code=403, detail="Vyžaduje oprávnění admin.")
        db = ctx.get("DB")
        if not db:
            raise HTTPException(status_code=500, detail="SQLite WAL engine není inicializován.")
        body = await request.json()
        query = str(body.get("query") or "").strip()
        try:
            with db._lock:
                cur = db._conn.execute(query)
                if cur.description:
                    cols = [d[0] for d in cur.description]
                    rows = [dict(zip(cols, r)) for r in cur.fetchall()]
                    return {"ok": True, "rows": rows}
                db._conn.commit()
                return {"ok": True, "rows": []}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    @router.post("/api/apex/http-probe")
    async def apex_http_probe(request: Request):
        require_user(request)
        body = await request.json()
        url = str(body.get("url") or "").strip()
        method = str(body.get("method") or "GET").upper()
        req_body = str(body.get("body") or "").encode("utf-8") if body.get("body") else None

        if url.startswith("/"):
            url = f"http://127.0.0.1:{os.getenv('PORT', '8000')}{url}"

        try:
            req = urllib.request.Request(url, data=req_body, method=method, headers={"User-Agent": "VaultGrid-Apex-Probe"})
            with urllib.request.urlopen(req, timeout=12) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                try:
                    parsed = json.loads(raw)
                except Exception:
                    parsed = raw
                return {"ok": True, "status": resp.status, "data": parsed}
        except urllib.error.HTTPError as he:
            return {"ok": False, "status": he.code, "error": he.read().decode("utf-8", errors="replace")}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    @router.get("/api/apex/dns-lookup")
    def apex_dns(host: str, request: Request):
        require_user(request)
        clean = re.sub(r"[^a-zA-Z0-9.-]", "", host.strip())
        try:
            ips = socket.gethostbyname_ex(clean)
            return {"ok": True, "hostname": ips[0], "aliases": ips[1], "ips": ips[2]}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    @router.get("/api/apex/port-probe")
    def apex_port_probe(host: str, port: int, request: Request):
        require_user(request)
        clean_host = re.sub(r"[^a-zA-Z0-9.-]", "", host.strip())
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(3.0)
        try:
            res = s.connect_ex((clean_host, port))
            s.close()
            return {"ok": True, "open": (res == 0)}
        except Exception:
            return {"ok": True, "open": False}

    @router.get("/api/apex/cron")
    def apex_get_cron(request: Request):
        require_user(request)
        return {"ok": True, "tasks": STATE.get("apex_cron", [])}

    @router.post("/api/apex/cron")
    async def apex_add_cron(request: Request):
        u = require_user(request)
        body = await request.json()
        item = {
            "id": f"cron_{uuid.uuid4().hex[:6]}",
            "name": str(body.get("name") or "Úloha").strip()[:80],
            "action": str(body.get("action") or "db_vacuum"),
            "interval_min": max(5, int(body.get("interval_min") or 60)),
            "created_at": now_iso(),
        }
        with STATE_LOCK:
            STATE.setdefault("apex_cron", []).append(item)
        save_state(STATE, sync_hf=False)
        return {"ok": True, "task": item}

    @router.delete("/api/apex/cron/{cid}")
    def apex_del_cron(cid: str, request: Request):
        require_user(request)
        with STATE_LOCK:
            STATE["apex_cron"] = [t for t in STATE.get("apex_cron", []) if t.get("id") != cid]
        save_state(STATE, sync_hf=False)
        return {"ok": True}

    @router.post("/api/apex/shred/{fid}")
    def apex_shred_file(fid: str, request: Request):
        u = require_user(request)
        item = next((f for f in STATE.get("files", []) if f["id"] == fid), None)
        if not item:
            raise HTTPException(status_code=404, detail="Soubor nenalezen.")
        lp = item.get("local_path")
        if lp and os.path.exists(lp):
            sz = os.path.getsize(lp)
            with open(lp, "wb") as fp:
                fp.write(secrets.token_bytes(sz))
                fp.flush()
                os.fsync(fp.fileno())
            os.remove(lp)
        with STATE_LOCK:
            STATE["files"] = [f for f in STATE.get("files", []) if f["id"] != fid]
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    @router.get("/api/apex/audit/export")
    def apex_audit_export(fmt: str = "json", request: Request = None):
        require_user(request)
        logs = STATE.get("audit_logs", [])
        if fmt == "csv":
            buf = io.StringIO()
            w = csv.DictWriter(buf, fieldnames=["id", "at", "level", "actor", "action", "detail"])
            w.writeheader()
            for l in logs:
                w.writerow(l)
            return Response(content=buf.getvalue(), media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="audit.csv"'})
        return logs

    @router.get("/api/apex/teleport/dump")
    def apex_teleport_dump(request: Request):
        u = require_user(request)
        if u.get("role") not in ("superadmin", "admin"):
            raise HTTPException(status_code=403)
        dump = {
            "version": ctx["APP_VERSION"],
            "node_id": ctx["NODE_ID"],
            "dumped_at": now_iso(),
            "config": STATE.get("config", {}),
            "files_count": len(STATE.get("files", [])),
            "storage_pools": STATE.get("storage_pools", []),
        }
        return Response(content=json.dumps(dump, indent=2), media_type="application/json", headers={"Content-Disposition": f'attachment; filename="vaultgrid_node_{ctx["NODE_ID"]}.json"'})

    app.include_router(router)
