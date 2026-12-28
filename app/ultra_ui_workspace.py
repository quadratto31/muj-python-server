import uuid
import secrets
from typing import Dict, Any
from fastapi import APIRouter, Request, HTTPException

ULTRA_WORKSPACE_VIEWS_HTML = r"""
<!-- ==================== 3. CODE STUDIO IDE ==================== -->
<section class="vg-view" id="v-studio">
  <div class="vg-card-hd" style="margin-bottom:14px;">
    <div>
      <h2 style="margin:0; font-size:20px;">Code & Live Web Studio</h2>
      <div style="font-size:12px; color:var(--text-muted);" id="st-active-lbl">Vyber soubor ze VFS nebo vytvoř nový</div>
    </div>
    <div style="display:flex; gap:8px; flex-wrap:wrap; align-items:center;">
      <select class="vg-sel" id="st-file-sel" style="width:220px;" onchange="loadStudioFile(this.value)"></select>
      <button class="vg-btn vg-btn-loxone" onclick="saveStudioFile()">💾 Uložit & Publikovat</button>
      <a class="vg-btn" id="st-raw-link" href="#" target="_blank" style="display:none;">🌐 Otevřít živě ↗</a>
    </div>
  </div>
  <div class="studio-split">
    <textarea class="vg-txt studio-editor" id="st-editor" placeholder="Zde upravuj HTML, CSS, JS, Python nebo Markdown..." oninput="updateStudioPreview()"></textarea>
    <iframe class="studio-frame" id="st-preview" sandbox="allow-scripts"></iframe>
  </div>
</section>

<!-- ==================== 4. ROOT DIAGNOSTIC TERMINAL ==================== -->
<section class="vg-view" id="v-terminal">
  <div class="vg-card-hd">
    <h2 style="margin:0; font-size:20px;">Diagnostická Konzole & Shell</h2>
    <button class="vg-btn vg-btn-sm" onclick="document.getElementById('term-out').textContent=''">Vyčistit</button>
  </div>
  <div class="vg-terminal" id="term-out">VaultGrid OS v5.0 Core Diagnostic Shell
Napiš 'help' pro přehled příkazů (ls, stats, db, delta, webrtc, users, audit).

</div>
  <div style="display:flex; gap:8px; margin-top:10px;">
    <input class="vg-inp mono" id="term-in" placeholder="vaultgrid@core:~# help" onkeydown="onTermKey(event)">
    <button class="vg-btn vg-btn-primary" onclick="runTermCmd()">Spustit</button>
  </div>
</section>

<!-- ==================== 5. UŽIVATELÉ & API TOKENY ==================== -->
<section class="vg-view" id="v-users">
  <div class="vg-grid-equal">
    <div class="vg-card">
      <div class="vg-card-hd">
        <h3 class="vg-card-title">Uživatelé & Role (RBAC)</h3>
        <button class="vg-btn vg-btn-sm vg-btn-primary" onclick="openAddUserModal()">+ Nový uživatel</button>
      </div>
      <div style="overflow-x:auto;">
        <table class="vg-table">
          <thead><tr><th>Uživatel</th><th>Role</th><th>Zdroj</th><th>Změnit</th></tr></thead>
          <tbody id="u-tbody"></tbody>
        </table>
      </div>
    </div>

    <div class="vg-card">
      <div class="vg-card-hd">
        <h3 class="vg-card-title">API Tokeny (WebRTC Host, Delta CLI, Agent)</h3>
        <button class="vg-btn vg-btn-sm vg-btn-loxone" onclick="createApiToken()">+ Vygenerovat token</button>
      </div>
      <div id="new-tok-banner" style="display:none; padding:12px; border-radius:10px; background:var(--ok-soft); border:1px solid rgba(16,185,129,0.35); margin-bottom:12px;">
        <div style="font-size:12px; font-weight:700; color:var(--ok);">Nový API Token (zkopíruj si ho hned!):</div>
        <input class="vg-inp mono" id="new-tok-val" readonly onclick="this.select(); navigator.clipboard.writeText(this.value); toast('Token zkopírován!');" style="margin-top:6px;">
      </div>
      <div id="tokens-list"></div>
    </div>
  </div>
</section>

<!-- ==================== 6. UNIFI FLEET CONTROL NOC ==================== -->
<section class="vg-view" id="v-fleet">
  <div class="vg-card-hd">
    <div>
      <h2 style="margin:0; font-size:20px;">UniFi Fleet Control NOC</h2>
      <div style="font-size:12.5px; color:var(--text-muted);">Centrální přehled všech připojených serverových uzlů</div>
    </div>
    <div style="display:flex; gap:8px;">
      <a class="vg-btn vg-btn-sm vg-btn-primary" href="/factory">🏭 Otevřít Server Factory</a>
      <button class="vg-btn vg-btn-sm" onclick="refreshBootstrap()">🔄 Obnovit uzly</button>
    </div>
  </div>
  <div class="lx-grid" id="fleet-nodes-grid"></div>
</section>

<!-- ==================== 7. NASTAVENÍ & TÉMATA ==================== -->
<section class="vg-view" id="v-settings">
  <h2 style="margin:0 0 16px; font-size:20px;">Nastavení systému & Vzhled</h2>
  <div class="vg-grid-equal">
    <div class="vg-card">
      <h3 class="vg-card-title" style="margin-bottom:12px;">Vzhled OS (Okamžité přepnutí)</h3>
      <div style="display:flex; gap:8px; flex-wrap:wrap; margin-bottom:16px;">
        <button class="vg-btn" onclick="applyTheme('obsidian')">🌌 Loxone Obsidian</button>
        <button class="vg-btn" onclick="applyTheme('cinema')">🍿 Netflix Cinema</button>
        <button class="vg-btn" onclick="applyTheme('light')">☀️ Polar Light</button>
      </div>
      <label style="font-size:12px; color:var(--text-muted);">Zobrazované jméno</label>
      <input class="vg-inp" id="cfg-disp-name" style="margin-top:4px; margin-bottom:10px;">
      <label style="font-size:12px; color:var(--text-muted);">Název instance (Admin)</label>
      <input class="vg-inp" id="cfg-inst-name" style="margin-top:4px; margin-bottom:14px;">
      <button class="vg-btn vg-btn-loxone" onclick="saveUltraProfile()">💾 Uložit předvolby</button>
    </div>

    <div class="vg-card">
      <h3 class="vg-card-title" style="margin-bottom:12px;">Optimalizace & Diagnostika SQLite WAL</h3>
      <p style="font-size:13px; color:var(--text-muted); margin-top:0;">Provést checkpoint WAL logu a vyčistit volné stránky v databázi.</p>
      <div style="display:flex; gap:8px; flex-wrap:wrap;">
        <button class="vg-btn vg-btn-primary" onclick="runDbVacuum()">⚡ Optimalizovat SQLite (VACUUM)</button>
        <a class="vg-btn" href="/diagnostics">🩺 Self-Healing Centrum</a>
      </div>
      <div id="db-diag-out" class="mono" style="margin-top:12px; font-size:12px; color:var(--text-muted);"></div>
    </div>
  </div>
</section>
"""

ULTRA_WORKSPACE_JS = r"""
let STUDIO_CUR_ID = null;
let TERM_HIST = [], TERM_HIST_IDX = -1;

function renderStudioSelect() {
  const sel = document.getElementById('st-file-sel');
  if (!sel) return;
  const editable = (BOOT.files || []).filter(f =>
    f.type === 'file' && !f.trashed && !f.is_delta && /\.(html|htm|css|js|json|py|md|txt|xml|yml|yaml|csv)$/i.test(f.name)
  );
  sel.innerHTML = '<option value="">-- Vyber soubor --</option>' + editable.map(f =>
    `<option value="${esc(f.id)}">${esc(f.name)}</option>`
  ).join('');
  if (STUDIO_CUR_ID) sel.value = STUDIO_CUR_ID;
}

async function openStudioTab(fileId) {
  STUDIO_CUR_ID = fileId;
  renderStudioSelect();
  await loadStudioFile(fileId);
}

async function loadStudioFile(fileId) {
  if (!fileId) return;
  STUDIO_CUR_ID = fileId;
  const item = (BOOT.files || []).find(f => f.id === fileId);
  const lbl = document.getElementById('st-active-lbl');
  const lnk = document.getElementById('st-raw-link');
  if (item) {
    lbl.textContent = `Edituji: ${item.name} (${item.acl})`;
    lnk.href = getDownloadUrl(item);
    lnk.style.display = 'inline-flex';
  }
  const r = await fetch('/api/ultra/studio/read/' + encodeURIComponent(fileId));
  if (!r.ok) { toast('Soubor nelze načíst do editoru.', true); return; }
  const d = await r.json();
  document.getElementById('st-editor').value = d.content || '';
  updateStudioPreview();
}

function updateStudioPreview() {
  const code = document.getElementById('st-editor').value;
  document.getElementById('st-preview').srcdoc = code;
}

async function saveStudioFile() {
  if (!STUDIO_CUR_ID) { toast('Nejprve vyber soubor!', true); return; }
  const content = document.getElementById('st-editor').value;
  const r = await fetch('/api/ultra/files/save-text', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({ id: STUDIO_CUR_ID, content })
  });
  if (r.ok) {
    toast('Soubor uložen a publikován!');
    await refreshBootstrap();
  } else {
    toast('Chyba při ukládání.', true);
  }
}

function onTermKey(e) {
  const inp = document.getElementById('term-in');
  if (e.key === 'Enter') { runTermCmd(); }
  else if (e.key === 'ArrowUp' && TERM_HIST.length) {
    e.preventDefault();
    TERM_HIST_IDX = TERM_HIST_IDX <= 0 ? TERM_HIST.length - 1 : TERM_HIST_IDX - 1;
    inp.value = TERM_HIST[TERM_HIST_IDX];
  } else if (e.key === 'ArrowDown' && TERM_HIST.length) {
    e.preventDefault();
    TERM_HIST_IDX = (TERM_HIST_IDX + 1) % TERM_HIST.length;
    inp.value = TERM_HIST[TERM_HIST_IDX];
  }
}

async function runTermCmd() {
  const inp = document.getElementById('term-in');
  const out = document.getElementById('term-out');
  const cmd = inp.value.trim();
  if (!cmd) return;
  inp.value = '';
  TERM_HIST.push(cmd);
  TERM_HIST_IDX = TERM_HIST.length;
  if (cmd === 'clear') { out.textContent = ''; return; }
  out.textContent += `vaultgrid@core:~# ${cmd}\n`;
  const r = await fetch('/api/ultra/terminal', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({ command: cmd })
  });
  const d = await r.json();
  out.textContent += (d.output || '') + '\n\n';
  out.scrollTop = out.scrollHeight;
}

function renderUsersAndTokens() {
  const tbody = document.getElementById('u-tbody');
  if (tbody) {
    tbody.innerHTML = (BOOT.users || []).map(u => `
      <tr>
        <td><strong>${esc(u.username)}</strong><div style="font-size:11px; color:var(--text-dim);">${esc(u.email)}</div></td>
        <td><span class="vg-pill accent">${esc(u.role)}</span></td>
        <td class="mono" style="font-size:11.5px;">${esc(u.source || 'local')}</td>
        <td>
          <select class="vg-sel" style="width:120px; padding:4px 8px;" onchange="changeUserRole('${esc(u.username)}', this.value)">
            <option value="member" ${u.role==='member'?'selected':''}>member</option>
            <option value="editor" ${u.role==='editor'?'selected':''}>editor</option>
            <option value="admin" ${u.role==='admin'?'selected':''}>admin</option>
            <option value="teacher" ${u.role==='teacher'?'selected':''}>teacher</option>
            <option value="student" ${u.role==='student'?'selected':''}>student</option>
          </select>
        </td>
      </tr>
    `).join('');
  }
  loadTokens();
}

async function loadTokens() {
  const r = await fetch('/api/ultra/tokens');
  if (!r.ok) return;
  const d = await r.json();
  const box = document.getElementById('tokens-list');
  if (!box) return;
  const list = d.tokens || [];
  box.innerHTML = list.length ? list.map(t => `
    <div style="display:flex; justify-content:space-between; align-items:center; padding:10px 12px; border-radius:10px; background:var(--bg-elev); border:1px solid var(--border); margin-bottom:8px;">
      <div>
        <strong>${esc(t.label)}</strong>
        <div class="mono" style="font-size:11.5px; color:var(--text-dim);">${esc(t.masked)} • ${esc((t.created_at||'').slice(0,10))}</div>
      </div>
      <button class="vg-btn vg-btn-sm vg-btn-danger" onclick="revokeToken('${esc(t.id)}')">Smazat</button>
    </div>
  `).join('') : '<div style="color:var(--text-dim); font-size:13px;">Zatím žádné API tokeny.</div>';
}

async function createApiToken() {
  const label = prompt('Název tokenu (např. Domaci-PC-WebRTC):', 'VaultGrid-CLI');
  if (!label) return;
  const r = await fetch('/api/ultra/tokens/create', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({ label })
  });
  const d = await r.json();
  if (r.ok && d.token) {
    document.getElementById('new-tok-banner').style.display = 'block';
    document.getElementById('new-tok-val').value = d.token;
    loadTokens();
  }
}

async function revokeToken(id) {
  await fetch('/api/ultra/tokens/' + encodeURIComponent(id), { method: 'DELETE' });
  toast('Token zrušen.');
  loadTokens();
}

function openAddUserModal() {
  openModal(`<h3 style="margin:0 0 12px;">Vytvořit nového uživatele</h3>
    <input class="vg-inp" id="nu-user" placeholder="Uživatelské jméno" style="margin-bottom:8px;">
    <input class="vg-inp" id="nu-email" placeholder="E-mail" style="margin-bottom:8px;">
    <input class="vg-inp" id="nu-pass" type="password" placeholder="Heslo (min. 6 znaků)" style="margin-bottom:8px;">
    <select class="vg-sel" id="nu-role" style="margin-bottom:14px;">
      <option value="member">member</option>
      <option value="editor">editor</option>
      <option value="admin">admin</option>
      <option value="teacher">teacher</option>
      <option value="student">student</option>
    </select>
    <button class="vg-btn vg-btn-loxone" style="width:100%;" onclick="submitNewUser()">Vytvořit uživatele</button>`);
}

async function submitNewUser() {
  const r = await fetch('/api/ultra/users/create', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
      username: document.getElementById('nu-user').value.trim(),
      email: document.getElementById('nu-email').value.trim(),
      password: document.getElementById('nu-pass').value,
      role: document.getElementById('nu-role').value
    })
  });
  const d = await r.json();
  if (!r.ok) { toast(d.detail || 'Chyba', true); return; }
  closeModal();
  toast('Uživatel vytvořen.');
  await refreshBootstrap();
}

async function changeUserRole(username, role) {
  const r = await fetch('/api/ultra/users/role', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({ username, role })
  });
  if (r.ok) { toast(`Role uživatele ${username} změněna na ${role}`); await refreshBootstrap(); }
  else toast('Nedostatečná oprávnění.', true);
}

function renderFleetNoc() {
  const box = document.getElementById('fleet-nodes-grid');
  if (!box) return;
  const nodes = Object.values(BOOT.fleet_nodes || {});
  box.innerHTML = nodes.length ? nodes.map(n => `
    <div class="lx-tile" onmousemove="tileSpotlight(event, this)">
      <div class="lx-tile-top">
        <strong class="mono" style="font-size:13px;">${esc(n.node_id)}</strong>
        <span class="lx-led ${n.status === 'online' ? '' : 'warn'}"></span>
      </div>
      <div style="font-size:17px; font-weight:800; margin-bottom:4px;">${esc(n.instance_name || 'VaultGrid')}</div>
      <div class="lx-sub">${n.users_count || 0} uživatelů • ${n.files_count || 0} souborů • ${n.storage_used_mb || 0} MB</div>
    </div>
  `).join('') : '<div class="vg-card" style="grid-column:1/-1;">Lokální uzel (' + esc(BOOT.config?.node_id || 'master') + ') — použij Server Factory pro přidání dalších uzlů.</div>';
}

function renderSettingsCore() {
  const u = BOOT.user || {};
  const c = BOOT.config || {};
  const dn = document.getElementById('cfg-disp-name');
  const ins = document.getElementById('cfg-inst-name');
  if (dn) dn.value = u.display_name || u.username || '';
  if (ins) ins.value = c.instance_name || '';
}

function applyTheme(t) {
  document.documentElement.setAttribute('data-theme', t);
  localStorage.setItem('vg_theme', t);
  toast('Téma přepnuto: ' + t);
}

async function saveUltraProfile() {
  const r = await fetch('/api/ultra/profile/save', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
      display_name: document.getElementById('cfg-disp-name').value.trim(),
      instance_name: document.getElementById('cfg-inst-name').value.trim(),
      theme: localStorage.getItem('vg_theme') || 'obsidian'
    })
  });
  if (r.ok) { toast('Nastavení uloženo.'); await refreshBootstrap(); }
}

async function runDbVacuum() {
  const r = await fetch('/api/db/vacuum', { method: 'POST' });
  const d = await r.json();
  if (r.ok) {
    document.getElementById('db-diag-out').textContent = JSON.stringify(d.stats, null, 2);
    toast('SQLite WAL optimalizována!');
  } else {
    toast(d.detail || 'Chyba', true);
  }
}
"""


def register_ultra_ui_workspace(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    STATE_LOCK = ctx["STATE_LOCK"]
    require_user = ctx["require_user"]
    save_state = ctx["save_state"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]
    _read_item_bytes = ctx["_read_item_bytes"]

    @router.get("/api/ultra/studio/read/{file_id}")
    def ultra_studio_read(file_id: str, request: Request):
        import main as _m
        u = require_user(request)
        item = next((f for f in STATE.get("files", []) if f["id"] == file_id and f.get("type") == "file"), None)
        if not item:
            raise HTTPException(status_code=404, detail="Soubor nenalezen")
        can_access = getattr(_m, "can_access_item", lambda usr, it: True)
        if not can_access(u, item):
            raise HTTPException(status_code=403)
        raw = _read_item_bytes(item)
        return {"ok": True, "id": file_id, "name": item["name"], "content": raw.decode("utf-8", errors="replace")}

    @router.post("/api/ultra/terminal")
    async def ultra_terminal(request: Request):
        import main as _m
        u = require_user(request)
        raw_cmd = str((await request.json()).get("command") or "").strip()
        parts = raw_cmd.split()
        cmd = parts[0].lower() if parts else ""

        if cmd == "help":
            out = (
                "Dostupné příkazy:\n"
                "  help    - tento přehled\n"
                "  whoami  - aktivní uživatel a role\n"
                "  ls      - výpis souborů ve VFS\n"
                "  stats   - systémová telemetrie CPU/RAM/Disk\n"
                "  db      - stav SQLite WAL databáze\n"
                "  delta   - statistiky 4MB deduplikace\n"
                "  webrtc  - online WebRTC & WS uzly\n"
                "  users   - seznam uživatelů uzlu\n"
                "  audit   - posledních 10 událostí\n"
                "  clear   - vyčistit obrazovku"
            )
        elif cmd == "whoami":
            out = f"{u['username']} (role={u.get('role')}, node={ctx['NODE_ID']})"
        elif cmd == "ls":
            files = [f for f in STATE.get("files", []) if not f.get("trashed")]
            out = "\n".join(f"{'DIR ' if f['type']=='folder' else 'FILE'}  {f.get('size_bytes',0):>10} B  {f['name']}" for f in files[:60]) or "(prázdné)"
        elif cmd == "stats":
            from app.telemetry_engine import _LATEST_SNAPSHOT
            s = _LATEST_SNAPSHOT
            out = f"CPU: {s.get('cpu_pct')}% | RAM: {s.get('ram_pct')}% ({s.get('ram_used_mb')}/{s.get('ram_total_mb')} MB) | Disk volný: {s.get('disk_free_gb')} GB | Síť: ↓{s.get('net_rx_kb')} ↑{s.get('net_tx_kb')} KB/s"
        elif cmd == "db":
            db = ctx.get("DB")
            out = str(db.stats()) if db else "DB Engine není aktivní"
        elif cmd == "delta":
            dfiles = [f for f in STATE.get("files", []) if f.get("is_delta") and not f.get("trashed")]
            out = f"Delta souborů: {len(dfiles)} | Celkem logicky: {sum(int(f.get('size_bytes',0)) for f in dfiles)} B"
        elif cmd == "webrtc":
            rtc_cnt = ws_cnt = 0
            try:
                from app.webrtc_engine import RTC_HOSTS
                rtc_cnt = len(RTC_HOSTS)
            except Exception:
                pass
            try:
                from app.pc_bridge import PC_AGENTS
                ws_cnt = len(PC_AGENTS)
            except Exception:
                pass
            out = f"Online P2P WebRTC hostů: {rtc_cnt} | Online WS Agentů: {ws_cnt}"
        elif cmd == "users":
            out = "\n".join(f"{usr['username']:<18} {usr['role']:<12} {usr.get('source','')}" for usr in _m.sb_list_users())
        elif cmd == "audit":
            out = "\n".join(f"[{l['level']}] {l['at'][:19]} {l['actor']}: {l['detail']}" for l in STATE.get("audit_logs", [])[:10])
        else:
            out = f"Neznámý příkaz '{cmd}'. Napiš 'help'."
        return {"ok": True, "output": out}

    @router.get("/api/ultra/tokens")
    def ultra_list_tokens(request: Request):
        u = require_user(request)
        mine = [
            {
                "id": t.get("id", "tok"),
                "label": t.get("label") or t.get("name") or "Token",
                "masked": str(t.get("token", ""))[:8] + "..." + str(t.get("token", ""))[-4:],
                "created_at": t.get("created_at", ""),
            }
            for t in STATE.get("api_tokens", [])
            if isinstance(t, dict) and (t.get("owner", "").lower() == u["username"].lower() or u.get("role") in ("superadmin", "admin"))
        ]
        return {"ok": True, "tokens": mine}

    @router.post("/api/ultra/tokens/create")
    async def ultra_create_token(request: Request):
        u = require_user(request)
        label = str((await request.json()).get("label") or "API Token").strip()[:50]
        tok = f"vg_tok_{secrets.token_hex(20)}"
        rec = {"id": f"tok_{uuid.uuid4().hex[:6]}", "owner": u["username"], "label": label, "token": tok, "created_at": now_iso()}
        with STATE_LOCK:
            STATE.setdefault("api_tokens", []).append(rec)
        add_audit(u["username"], "TOKEN_CREATE", "INFO", f"Vytvořen API token '{label}'")
        save_state(STATE, sync_hf=True)
        return {"ok": True, "token": tok}

    @router.delete("/api/ultra/tokens/{tid}")
    def ultra_del_token(tid: str, request: Request):
        u = require_user(request)
        with STATE_LOCK:
            STATE["api_tokens"] = [
                t for t in STATE.get("api_tokens", [])
                if not (t.get("id") == tid and (t.get("owner", "").lower() == u["username"].lower() or u.get("role") in ("superadmin", "admin")))
            ]
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    @router.post("/api/ultra/users/create")
    async def ultra_create_user(request: Request):
        import main as _m
        u = require_user(request)
        if u.get("role") not in ("superadmin", "admin"):
            raise HTTPException(status_code=403, detail="Pouze admin může zakládat uživatele.")
        body = await request.json()
        uname = str(body.get("username") or "").strip()
        pw = str(body.get("password") or "")
        role = str(body.get("role") or "member").strip().lower()
        if len(uname) < 3 or len(pw) < 6:
            raise HTTPException(status_code=400, detail="Jméno min. 3 znaky, heslo min. 6 znaků.")
        if role == "superadmin" and not ctx["IS_MASTER_NODE"]:
            role = "admin"
        _m.sb_create_user(uname, uname, pw, role=role, email=str(body.get("email") or ""))
        add_audit(u["username"], "USER_CREATE", "INFO", f"Vytvořen uživatel '{uname}' ({role})")
        return {"ok": True}

    @router.post("/api/ultra/users/role")
    async def ultra_change_role(request: Request):
        u = require_user(request)
        if u.get("role") not in ("superadmin", "admin"):
            raise HTTPException(status_code=403)
        body = await request.json()
        target = str(body.get("username") or "").strip().lower()
        role = str(body.get("role") or "member").strip().lower()
        if role not in ("admin", "editor", "member", "teacher", "student"):
            raise HTTPException(status_code=400)
        with STATE_LOCK:
            lu = next((x for x in STATE.get("local_users", []) if x["username"].lower() == target), None)
            if lu:
                lu["role"] = role
            else:
                STATE.setdefault("local_users", []).append({"username": target, "role": role, "node_id": ctx["NODE_ID"]})
        if ctx.get("supabase"):
            try:
                ctx["supabase"].table("users").update({"role": role}).eq("node_id", ctx["NODE_ID"]).eq("username", target).execute()
            except Exception:
                pass
        add_audit(u["username"], "USER_ROLE", "INFO", f"Změna role '{target}' -> {role}")
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    @router.post("/api/ultra/profile/save")
    async def ultra_save_profile(request: Request):
        u = require_user(request)
        body = await request.json()
        dname = str(body.get("display_name") or "").strip()[:60]
        iname = str(body.get("instance_name") or "").strip()[:60]
        theme = str(body.get("theme") or "obsidian").strip()
        if theme not in ("obsidian", "cinema", "light", "dark"):
            theme = "obsidian"
        with STATE_LOCK:
            if iname and u.get("role") in ("superadmin", "admin"):
                STATE["config"]["instance_name"] = iname
            STATE["config"]["theme"] = theme
            lu = next((x for x in STATE.get("local_users", []) if x["username"].lower() == u["username"].lower()), None)
            if lu and dname:
                lu["display_name"] = dname
                lu["theme"] = theme
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    app.include_router(router)
