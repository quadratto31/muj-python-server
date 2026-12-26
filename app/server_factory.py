import os
import re
import json
import uuid
import time
import secrets
import hashlib
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Request, Response, HTTPException
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse

FACTORY_PORTAL_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>VaultGrid Server Factory — Autonomní expedice cloudových uzlů</title>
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
    .wrap { max-width: 1240px; margin: 0 auto; }
    .top { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; margin-bottom: 22px; }
    .card { background: var(--card); border: 1px solid var(--border); border-radius: 18px; padding: 22px; margin-bottom: 18px; backdrop-filter: blur(14px); }
    .grid-2 { display: grid; grid-template-columns: 1.1fr 0.9fr; gap: 20px; }
    @media (max-width: 960px) { .grid-2 { grid-template-columns: 1fr; } }
    .btn { display: inline-flex; align-items: center; justify-content: center; gap: 6px; padding: 9px 15px; border-radius: 9px; font-weight: 600; font-size: 13px; cursor: pointer; text-decoration: none; border: 1px solid var(--border); background: rgba(255,255,255,0.06); color: #fff; transition: 0.14s; font-family: inherit; }
    .btn:hover { background: rgba(255,255,255,0.12); transform: translateY(-1px); }
    .btn-primary { background: linear-gradient(135deg, var(--accent), #6366f1); border: none; }
    .btn-ok { background: rgba(16,185,129,0.2); border-color: rgba(16,185,129,0.4); color: #34d399; }
    .btn-danger { background: rgba(239,68,68,0.16); border-color: rgba(239,68,68,0.4); color: #fca5a5; }
    .btn-sm { padding: 5px 10px; font-size: 12px; border-radius: 7px; }
    .pill { display: inline-flex; align-items: center; gap: 5px; padding: 3px 9px; border-radius: 99px; font-size: 11px; font-weight: 700; background: rgba(56,189,248,0.14); color: var(--accent); border: 1px solid rgba(56,189,248,0.3); }
    .pill-ok { background: rgba(16,185,129,0.15); color: #34d399; border-color: rgba(16,185,129,0.3); }
    .input, select { width: 100%; padding: 10px 12px; border-radius: 10px; background: #040711; border: 1px solid rgba(255,255,255,0.14); color: #fff; font-size: 13px; margin-bottom: 10px; outline: none; font-family: inherit; }
    .input:focus, select:focus { border-color: var(--accent); }
    .kpi-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px; margin-bottom: 20px; }
    .kpi { padding: 16px; border-radius: 14px; background: rgba(255,255,255,0.025); border: 1px solid var(--border); }
    .kpi-val { font-size: 26px; font-weight: 800; color: #fff; margin-top: 4px; }
    table { width: 100%; border-collapse: collapse; font-size: 13px; }
    th, td { padding: 11px 10px; border-bottom: 1px solid var(--border); text-align: left; }
    th { color: var(--muted); font-size: 11px; text-transform: uppercase; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="top">
      <div>
        <h1 style="margin:0; font-size:24px;">🏭 VaultGrid Server Factory & Fleet Control</h1>
        <div style="color:var(--muted); font-size:13px; margin-top:4px;">Autonomní zakládání, konfigurace a řízení klientských cloudových uzlů bez lidského zásahu.</div>
      </div>
      <div style="display:flex; gap:8px;">
        <button class="btn btn-sm" onclick="loadFleet()">🔄 Obnovit flotilu</button>
        <a class="btn btn-primary btn-sm" href="/">← Hlavní OS</a>
      </div>
    </div>

    <div class="kpi-row">
      <div class="kpi"><span style="color:var(--muted); font-size:11.5px;">Aktivních uzlů ve flotile</span><div class="kpi-val mono" id="kpi-nodes">0</div></div>
      <div class="kpi"><span style="color:var(--muted); font-size:11.5px;">Spravovaných uživatelů</span><div class="kpi-val mono" style="color:var(--accent);" id="kpi-users">0</div></div>
      <div class="kpi"><span style="color:var(--muted); font-size:11.5px;">Celková kapacita VFS</span><div class="kpi-val mono" style="color:var(--ok);" id="kpi-storage">0 MB</div></div>
      <div class="kpi"><span style="color:var(--muted); font-size:11.5px;">Režim dispečinku</span><div class="kpi-val mono" style="font-size:18px;">AUTONOMOUS</div></div>
    </div>

    <div class="grid-2">
      <!-- 1-KLIK ZALOŽENÍ NOVÉHO UZLU -->
      <div class="card" style="border-color:var(--border-hi);">
        <span class="pill">AUTOMATICKÁ EXPEDICE</span>
        <h2 style="margin:10px 0 8px; font-size:18px;">⚡ Vygenerovat nový cloudový uzel</h2>
        <form onsubmit="spawnNode(event)">
          <label style="font-size:12px; color:var(--muted);">Identifikátor uzlu (Node ID — bez mezer, malá písmena):</label>
          <input class="input mono" id="n-id" placeholder="napr. firma-alfa nebo skola-brno" required minlength="3" maxlength="32">

          <label style="font-size:12px; color:var(--muted);">Zobrazovaný název instance:</label>
          <input class="input" id="n-name" placeholder="Např. Alfa Corp Cloud & NAS" required>

          <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px;">
            <div>
              <label style="font-size:12px; color:var(--muted);">Admin uživatel:</label>
              <input class="input" id="n-admin" value="admin" required>
            </div>
            <div>
              <label style="font-size:12px; color:var(--muted);">Tarif / Profil:</label>
              <select id="n-plan">
                <option value="enterprise">Enterprise (Neomezeno)</option>
                <option value="pro">Pro Workstation (50 GB)</option>
                <option value="free">Starter Free (2 GB)</option>
              </select>
            </div>
          </div>

          <label style="font-size:12px; color:var(--muted);">Admin heslo pro novou instanci:</label>
          <input class="input" id="n-pass" type="password" placeholder="Minimálně 6 znaků" required minlength="6">

          <button class="btn btn-primary" type="submit" style="width:100%; padding:12px;" id="btn-spawn">🚀 Založit uzel & Vygenerovat instalační skripty</button>
        </form>

        <div id="spawn-res" style="display:none; margin-top:14px; padding:14px; border-radius:12px; background:rgba(16,185,129,0.1); border:1px solid rgba(16,185,129,0.35);">
          <strong style="color:#34d399; font-size:13px;">✅ Uzel byl úspěšně vygenerován!</strong>
          <div style="font-size:12px; color:#cbd5e1; margin-top:6px;" id="spawn-details"></div>
          <div style="margin-top:10px;">
            <div style="font-size:11.5px; color:var(--muted); margin-bottom:4px;">1-řádkový instalační příkaz pro vlastní server / VPS:</div>
            <input class="input mono" id="spawn-cmd" readonly onclick="this.select(); navigator.clipboard.writeText(this.value); alert('Příkaz zkopírován!');">
          </div>
        </div>
      </div>

      <!-- PŘEHLED REGISTROVANÝCH UZLŮ -->
      <div class="card">
        <h2 style="margin:0 0 12px; font-size:18px;">🌐 Aktivní uzel flotily</h2>
        <div style="overflow-x:auto;">
          <table>
            <thead><tr><th>Uzel</th><th>Název & URL</th><th>Stav</th><th>Akce</th></tr></thead>
            <tbody id="nodes-tbody"></tbody>
          </table>
        </div>
      </div>
    </div>
  </div>

  <script>
    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }

    async function loadFleet() {
      const r = await fetch('/api/factory/nodes');
      if (!r.ok) { location.href = '/'; return; }
      const d = await r.json();

      const nodes = d.nodes || [];
      document.getElementById('kpi-nodes').textContent = nodes.length;
      document.getElementById('kpi-users').textContent = nodes.reduce((a, b) => a + Number(b.users_count || 1), 0);
      document.getElementById('kpi-storage').textContent = nodes.reduce((a, b) => a + Number(b.storage_used_mb || 0), 0).toFixed(1) + ' MB';

      const tb = document.getElementById('nodes-tbody');
      tb.innerHTML = nodes.length ? nodes.map(n => `
        <tr>
          <td><strong class="mono">${esc(n.node_id)}</strong><div style="font-size:11px; color:var(--muted);">${esc(n.plan || 'free')}</div></td>
          <td>
            <strong>${esc(n.instance_name || n.node_id)}</strong>
            <div style="font-size:11px;"><a href="${esc(n.base_url || '/')}" target="_blank" style="color:var(--accent);">${esc(n.base_url || 'Lokální')} ↗</a></div>
          </td>
          <td><span class="pill pill-ok">${esc(n.status || 'online')}</span></td>
          <td style="display:flex; gap:5px; flex-wrap:wrap;">
            <button class="btn btn-sm" onclick="sendAction('${esc(n.node_id)}', 'sync')">Sync</button>
            ${n.node_id === 'master' ? '' : `<button class="btn btn-sm btn-danger" onclick="deleteNode('${esc(n.node_id)}')">Smazat</button>`}
          </td>
        </tr>
      `).join('') : '<tr><td colspan="4" style="color:var(--muted);">Žádné uzly.</td></tr>';
    }

    async function spawnNode(e) {
      e.preventDefault();
      const btn = document.getElementById('btn-spawn');
      btn.disabled = true; btn.textContent = '⏳ Zakládám instanci...';
      try {
        const r = await fetch('/api/factory/spawn', {
          method: 'POST', headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({
            node_id: document.getElementById('n-id').value.trim(),
            instance_name: document.getElementById('n-name').value.trim(),
            admin_user: document.getElementById('n-admin').value.trim(),
            admin_pass: document.getElementById('n-pass').value,
            plan: document.getElementById('n-plan').value
          })
        });
        const d = await r.json();
        if (!r.ok) throw new Error(d.detail || 'Chyba expedice');

        document.getElementById('spawn-res').style.display = 'block';
        document.getElementById('spawn-details').innerHTML = `
          Node ID: <strong class="mono">${esc(d.node_id)}</strong> | Správce: <strong>${esc(d.admin_user)}</strong><br>
          Přímý přístup: <a href="${esc(d.access_url)}" target="_blank" style="color:#fff; font-weight:700;">${esc(d.access_url)} ↗</a>
        `;
        document.getElementById('spawn-cmd').value = d.one_liner_cmd;
        loadFleet();
      } catch (err) {
        alert(err.message);
      } finally {
        btn.disabled = false; btn.textContent = '🚀 Založit uzel & Vygenerovat instalační skripty';
      }
    }

    async function sendAction(nodeId, action) {
      await fetch('/api/factory/nodes/' + encodeURIComponent(nodeId) + '/action', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ action })
      });
      alert('Příkaz odeslán.');
      loadFleet();
    }

    async function deleteNode(nodeId) {
      if (!confirm('Opravdu smazat uzel ' + nodeId + '?')) return;
      await fetch('/api/factory/nodes/' + encodeURIComponent(nodeId), { method: 'DELETE' });
      loadFleet();
    }

    loadFleet();
  </script>
</body>
</html>
"""

TAILORED_INSTALL_SH = r"""#!/usr/bin/env bash
set -euo pipefail

# ==============================================================================
# VaultGrid Tailored Node Auto-Provisioner
# Vygenerováno Server Factory pro uzel: __NODE_ID__
# ==============================================================================

NODE_ID="__NODE_ID__"
INSTANCE_NAME="__INSTANCE_NAME__"
FLEET_MASTER_URL="__FLEET_MASTER_URL__"
FLEET_SYNC_TOKEN="__FLEET_SYNC_TOKEN__"
ADMIN_USER="__ADMIN_USER__"
ADMIN_PASS="__ADMIN_PASS__"
INSTALL_DIR="/opt/vaultgrid"

echo "⚡ Instaluji VaultGrid uzel '${NODE_ID}'..."

if [ "${EUID}" -ne 0 ]; then
  echo "Spusťte prosím skript s právy root (sudo)."
  exit 1
fi

apt-get update -y && apt-get install -y --no-install-recommends ca-certificates curl git openssl

if ! command -v docker >/dev/null 2>&1; then
  echo "Instaluji Docker..."
  curl -fsSL https://get.docker.com | sh
fi

mkdir -p "${INSTALL_DIR}"
cd "${INSTALL_DIR}"

if [ ! -f "docker-compose.yml" ]; then
  git clone https://github.com/quadratto31/muj-python-server.git . || git pull
fi

cat > .env <<EOF
NODE_ID=${NODE_ID}
INSTANCE_NAME=${INSTANCE_NAME}
FLEET_MASTER_URL=${FLEET_MASTER_URL}
FLEET_SYNC_TOKEN=${FLEET_SYNC_TOKEN}
ADMIN_USER=${ADMIN_USER}
ADMIN_PASS=${ADMIN_PASS}
VG_DOMAIN=:80
PUBLIC_URL=http://$(hostname -I | awk '{print $1}')
POSTGRES_DB=vaultgrid
POSTGRES_USER=vaultgrid
POSTGRES_PASSWORD=$(openssl rand -hex 16)
EOF

docker compose up -d --build
echo "✅ Uzel '${NODE_ID}' je ONLINE a přihlášen k Fleet Masteru!"
"""


def register_server_factory(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    STATE_LOCK = ctx["STATE_LOCK"]
    NODE_ID = ctx["NODE_ID"]
    IS_MASTER = ctx["IS_MASTER_NODE"]
    PUBLIC_URL = ctx.get("PUBLIC_URL") or "https://vault-grid.onrender.com"
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    save_state = ctx["save_state"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]

    STATE.setdefault("fleet_nodes", {})
    STATE.setdefault("fleet_tokens", {})

    RESERVED_SLUGS = {"master", "admin", "root", "api", "static", "login", "setup", "factory"}

    @router.get("/factory", response_class=HTMLResponse)
    def factory_portal(request: Request):
        u = current_user(request)
        if not u:
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(FACTORY_PORTAL_HTML)

    @router.get("/api/factory/nodes")
    def factory_list_nodes(request: Request):
        require_user(request)
        nodes = list(STATE.get("fleet_nodes", {}).values())
        if not any(n.get("node_id") == "master" for n in nodes):
            nodes.insert(0, {
                "node_id": "master",
                "instance_name": STATE.get("config", {}).get("instance_name", "VaultGrid Master"),
                "status": "online",
                "base_url": PUBLIC_URL,
                "plan": "enterprise",
                "users_count": len(STATE.get("local_users", [])) + 1,
                "storage_used_mb": round(ctx.get("get_storage_used_bytes", lambda: 0)() / (1024 * 1024), 2),
            })
        return {"ok": True, "nodes": nodes}

    @router.post("/api/factory/spawn")
    async def factory_spawn_node(request: Request):
        import main as _m
        body = await request.json()
        raw_id = str(body.get("node_id") or "").strip().lower()
        node_slug = re.sub(r"[^a-z0-9-]", "", raw_id)[:32]
        instance_name = str(body.get("instance_name") or f"VaultGrid {node_slug}").strip()[:64]
        admin_user = str(body.get("admin_user") or "admin").strip()[:32]
        admin_pass = str(body.get("admin_pass") or "")
        plan = str(body.get("plan") or "free")

        if len(node_slug) < 3:
            raise HTTPException(status_code=400, detail="Node ID musí mít minimálně 3 znaky.")
        if node_slug in RESERVED_SLUGS:
            raise HTTPException(status_code=400, detail="Toto Node ID je rezervováno systémem.")
        if len(admin_pass) < 6:
            raise HTTPException(status_code=400, detail="Admin heslo musí mít alespoň 6 znaků.")

        with STATE_LOCK:
            if node_slug in STATE.get("fleet_nodes", {}):
                raise HTTPException(status_code=409, detail=f"Uzel '{node_slug}' již existuje.")

            node_sync_token = f"vg_sync_{secrets.token_hex(20)}"
            access_url = f"{PUBLIC_URL}/?node={node_slug}"

            # 1. Registrace nového uzlu ve flotile
            node_record = {
                "node_id": node_slug,
                "instance_name": instance_name,
                "edition": "Core Tenant",
                "base_url": access_url,
                "plan": plan,
                "status": "provisioned",
                "users_count": 1,
                "storage_used_mb": 0.0,
                "token": node_sync_token,
                "created_at": now_iso(),
                "last_seen": now_iso(),
            }
            STATE.setdefault("fleet_nodes", {})[node_slug] = node_record

            # 2. Vytvoření administrátorského účtu pro tento tenant v users tabulce
            hash_fn = getattr(_m, "hash_password", lambda p: hashlib.sha256(p.encode()).hexdigest())
            tenant_admin = {
                "id": f"u_{uuid.uuid4().hex[:8]}",
                "username": admin_user,
                "display_name": f"{admin_user} ({instance_name})",
                "email": f"{admin_user}@{node_slug}.vaultgrid",
                "password_hash": hash_fn(admin_pass),
                "role": "admin",
                "pin": "1234",
                "node_id": node_slug,
                "created_at": now_iso(),
            }
            STATE.setdefault("local_users", []).append(tenant_admin)

            # 3. Synchronizace do Supabase (pokud je připojena)
            sb = ctx.get("supabase")
            if sb:
                try:
                    sb.table("fleet_nodes").upsert(node_record, on_conflict="node_id").execute()
                    sb.table("users").upsert(tenant_admin, on_conflict="node_id,username").execute()
                except Exception:
                    pass

        add_audit("ServerFactory", "SPAWN_NODE", "INFO", f"Vytvořen uzel '{node_slug}' ({plan})")
        save_state(STATE, sync_hf=True)

        one_liner = f"curl -fsSL {PUBLIC_URL}/factory/install/{node_slug}.sh | sudo bash"
        return {
            "ok": True,
            "node_id": node_slug,
            "instance_name": instance_name,
            "admin_user": admin_user,
            "access_url": access_url,
            "token": node_sync_token,
            "one_liner_cmd": one_liner,
        }

    @router.get("/factory/install/{node_id}.sh", response_class=PlainTextResponse)
    def factory_tailored_script(node_id: str):
        clean_id = re.sub(r"[^a-z0-9-]", "", node_id.lower())
        node = STATE.get("fleet_nodes", {}).get(clean_id)
        if not node:
            raise HTTPException(status_code=404, detail="Uzel nenalezen.")

        token = node.get("token") or "vg_token"
        script = (
            TAILORED_INSTALL_SH
            .replace("__NODE_ID__", clean_id)
            .replace("__INSTANCE_NAME__", node.get("instance_name", clean_id))
            .replace("__FLEET_MASTER_URL__", PUBLIC_URL)
            .replace("__FLEET_SYNC_TOKEN__", token)
            .replace("__ADMIN_USER__", "admin")
            .replace("__ADMIN_PASS__", secrets.token_hex(6))
        )
        return PlainTextResponse(script)

    @router.post("/api/factory/nodes/{node_id}/action")
    async def factory_node_action(node_id: str, request: Request):
        require_user(request)
        clean_id = re.sub(r"[^a-z0-9-]", "", node_id.lower())
        with STATE_LOCK:
            node = STATE.get("fleet_nodes", {}).get(clean_id)
            if not node:
                raise HTTPException(status_code=404)
            node["last_action"] = str((await request.json()).get("action") or "sync")
            node["last_seen"] = now_iso()
        save_state(STATE, sync_hf=False)
        return {"ok": True}

    @router.delete("/api/factory/nodes/{node_id}")
    def factory_delete_node(node_id: str, request: Request):
        require_user(request)
        clean_id = re.sub(r"[^a-z0-9-]", "", node_id.lower())
        if clean_id == "master":
            raise HTTPException(status_code=400, detail="Master uzel nelze smazat.")
        with STATE_LOCK:
            STATE.get("fleet_nodes", {}).pop(clean_id, None)
            STATE["local_users"] = [u for u in STATE.get("local_users", []) if u.get("node_id") != clean_id]
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    app.include_router(router)
