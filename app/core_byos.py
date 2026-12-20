import re
import html
import json
import uuid
import time
import secrets
import urllib.request
from typing import Dict, Any, Optional
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse

BYOS_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>VaultGrid Core 2.0 & BYOS — 1-Klik Párování & Vlastní Disky</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@400;600;700&display=swap" rel="stylesheet">
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; font-family: 'Inter', sans-serif; background: #050811; color: #f8fafc; padding: 26px 20px 80px; }
    .mono { font-family: 'JetBrains Mono', monospace; }
    .wrap { max-width: 1120px; margin: 0 auto; }
    .topbar { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; margin-bottom: 24px; }
    .card { background: rgba(13,19,34,0.9); border: 1px solid rgba(255,255,255,0.1); border-radius: 18px; padding: 22px; margin-bottom: 18px; backdrop-filter: blur(14px); }
    .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
    @media (max-width: 900px) { .grid-2 { grid-template-columns: 1fr; } }
    .btn { display: inline-flex; align-items: center; justify-content: center; gap: 8px; padding: 10px 16px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.14); background: rgba(255,255,255,0.06); color: #fff; font-weight: 600; font-size: 13.5px; cursor: pointer; text-decoration: none; font-family: inherit; transition: 0.15s; }
    .btn:hover { background: rgba(255,255,255,0.12); }
    .btn-primary { background: linear-gradient(135deg, #38bdf8, #6366f1); border: none; color: #fff; }
    .btn-danger { background: rgba(239,68,68,0.16); color: #fca5a5; border-color: rgba(239,68,68,0.35); }
    .btn-sm { padding: 6px 11px; font-size: 12px; border-radius: 8px; }
    .pill { display: inline-block; padding: 4px 10px; border-radius: 99px; font-size: 11px; font-weight: 700; background: rgba(56,189,248,0.15); color: #38bdf8; border: 1px solid rgba(56,189,248,0.35); }
    .pill-ok { background: rgba(16,185,129,0.15); color: #34d399; border-color: rgba(16,185,129,0.35); }
    .input, select { width: 100%; padding: 10px 13px; border-radius: 10px; background: #040711; border: 1px solid rgba(255,255,255,0.16); color: #f8fafc; font-size: 13.5px; margin-bottom: 10px; outline: none; font-family: inherit; }
    .input:focus, select:focus { border-color: #38bdf8; }
    .code-box { font-size: 40px; font-weight: 900; letter-spacing: 0.12em; color: #38bdf8; text-align: center; padding: 20px; border-radius: 16px; background: rgba(56,189,248,0.08); border: 1px dashed rgba(56,189,248,0.45); margin: 14px 0; }
    .row-item { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; padding: 13px 15px; border-radius: 12px; background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08); margin-bottom: 8px; }
    .row-item.active { border-color: rgba(16,185,129,0.45); background: rgba(16,185,129,0.08); }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="topbar">
      <div>
        <h1 style="margin:0; font-size:26px;">🔗 VaultGrid Core 2.0 & BYOS (Vlastní Úložiště)</h1>
        <div style="color:#94a3b8; font-size:13.5px; margin-top:4px;">Spáruj domácí PC jedním 6místným kódem nebo připoj vlastní cloudové úložiště (0 Kč / GB).</div>
      </div>
      <div style="display:flex; gap:8px;">
        <a class="btn" href="/my-pc">🖥️ Moje PC</a>
        <a class="btn btn-primary" href="/">← Zpět do Dashboardu</a>
      </div>
    </div>

    <div class="grid-2">
      <!-- 1-KLIK PÁROVÁNÍ PC -->
      <div class="card" style="border-color:rgba(56,189,248,0.4);">
        <span class="pill">1-KLIK PÁROVÁNÍ ZAŘÍZENÍ</span>
        <h2 style="margin:10px 0 6px;">Připojit PC, Notebook nebo Linux Core</h2>
        <p style="font-size:13px; color:#94a3b8; margin-top:0;">Vygeneruj 6místný kód a zadej ho v aplikaci <strong>VaultGrid-Agent.exe</strong> nebo v terminálu na svém serveru.</p>

        <div id="pair-area">
          <button class="btn btn-primary" style="width:100%; padding:13px;" onclick="genPairCode()">⚡ Vygenerovat 6místný párovací kód</button>
        </div>

        <div id="pair-result" style="display:none;">
          <div class="code-box mono" id="pair-code-val">000-000</div>
          <div style="font-size:12px; color:#94a3b8; text-align:center; margin-bottom:12px;" id="pair-exp">Platnost 15 minut • Jednorázový kód</div>
          <div style="font-size:12px; color:#94a3b8; margin-bottom:4px;">Rychlý příkaz pro Linux / Ubuntu / RPi / WSL:</div>
          <input class="input mono" id="pair-linux-cmd" readonly onclick="this.select(); navigator.clipboard.writeText(this.value);">
          <div style="display:flex; gap:8px;">
            <a class="btn btn-sm btn-primary" href="/api/agent/download-exe">Stáhnout Windows .EXE</a>
            <button class="btn btn-sm" onclick="genPairCode()">🔄 Nový kód</button>
          </div>
        </div>
      </div>

      <!-- BYOS PŘIDÁNÍ VLASTNÍHO ÚLOŽIŠTĚ -->
      <div class="card">
        <span class="pill pill-ok">BYOS • BRING YOUR OWN STORAGE</span>
        <h2 style="margin:10px 0 6px;">Přidat vlastní Storage Pool</h2>
        <p style="font-size:13px; color:#94a3b8; margin-top:0;">Zvyš si kapacitu na neomezeno připojením vlastního Hugging Face datasetu, S3 bucketu nebo lokálního disku.</p>

        <form onsubmit="addPool(event)">
          <select id="pool-type" onchange="togglePoolFields()">
            <option value="hf">🤗 Vlastní Hugging Face Dataset (300+ GB Zdarma)</option>
            <option value="s3">☁️ S3 / Cloudflare R2 / MinIO Bucket</option>
            <option value="local_core">💾 Lokální disk připojeného PC / NAS</option>
          </select>
          <input class="input" id="pool-label" placeholder="Název poolu (např. Můj 2TB Disk D:\)" required>
          <input class="input mono" id="pool-repo" placeholder="HF Repo ID (např. jmeno/muj-cloud-disk) nebo S3 URL" required>
          <input class="input mono" id="pool-token" type="password" placeholder="API Token / Access Key (volitelné pro veřejné / sdílené)">
          <input class="input" id="pool-quota" type="number" value="500" min="10" max="100000" placeholder="Kapacita (GB)">
          <button class="btn btn-primary" type="submit" style="width:100%;">➕ Připojit Storage Pool</button>
        </form>
      </div>
    </div>

    <!-- PŘIPOJENÉ POČÍTAČE & CORE UZLY -->
    <div class="card">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
        <h2 style="margin:0; font-size:18px;">🖥️ Spárovaná PC & Core Uzly</h2>
        <button class="btn btn-sm" onclick="loadByos()">🔄 Obnovit</button>
      </div>
      <div id="devices-list"><div style="color:#94a3b8; font-size:13px;">Načítání zařízení...</div></div>
    </div>

    <!-- AKTIVNÍ ÚLOŽNÉ POOLY -->
    <div class="card">
      <h2 style="margin:0 0 12px; font-size:18px;">💾 Aktivní Storage Pooly (Kam se ukládají soubory)</h2>
      <div id="pools-list"></div>
    </div>
  </div>

  <script>
    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }

    function togglePoolFields() {
      const t = document.getElementById('pool-type').value;
      const r = document.getElementById('pool-repo');
      if (t === 'hf') r.placeholder = 'HF Dataset Repo ID (např. uzivatel/muj-vault-disk)';
      else if (t === 's3') r.placeholder = 'S3 Endpoint + Bucket (např. https://s3.eu.r2.com/muj-bucket)';
      else r.placeholder = 'Cesta na disku PC (např. D:\\VaultGridData nebo /mnt/nas)';
    }

    async function genPairCode() {
      const res = await fetch('/api/core/pair/create', { method: 'POST' });
      const d = await res.json();
      if (!res.ok) { alert(d.detail || 'Chyba'); return; }
      document.getElementById('pair-result').style.display = 'block';
      document.getElementById('pair-code-val').textContent = d.pretty_code;
      document.getElementById('pair-linux-cmd').value = 'curl -sSL ' + location.origin + '/core/pair-install.sh?code=' + d.code + ' | bash';
    }

    async function loadByos() {
      const res = await fetch('/api/byos/overview');
      if (!res.ok) { location.href = '/'; return; }
      const d = await res.json();

      const devs = d.devices || [];
      document.getElementById('devices-list').innerHTML = devs.length ? devs.map(dv => `
        <div class="row-item ${dv.online ? 'active' : ''}">
          <div>
            <strong>${dv.online ? '🟢' : '⚪'} ${esc(dv.device_name)}</strong>
            <span class="pill">${esc(dv.os || 'PC')}</span>
            <div style="font-size:12px; color:#94a3b8; margin-top:4px;">
              Volné místo: <strong>${esc(dv.disk_free_gb)} GB</strong> • MAC: <span class="mono">${esc(dv.mac_address || 'nezadáno')}</span> • Poslední ping: ${esc(dv.last_seen_short || '')}
            </div>
          </div>
          <div style="display:flex; gap:6px;">
            <a class="btn btn-sm btn-primary" href="/my-pc">Ovládat PC</a>
            <button class="btn btn-sm btn-danger" onclick="removeDevice('${esc(dv.id)}')">Odpojit</button>
          </div>
        </div>
      `).join('') : '<div style="color:#94a3b8; font-size:13.5px;">Zatím nemáš spárované žádné PC. Klikni nahoře na <strong>Vygenerovat 6místný párovací kód</strong>!</div>';

      const pools = d.storage_pools || [];
      document.getElementById('pools-list').innerHTML = pools.map(p => `
        <div class="row-item ${p.is_active_write ? 'active' : ''}">
          <div>
            <strong>${p.is_active_write ? '✅ AKTIVNÍ ZÁPIS • ' : ''}${esc(p.label)}</strong>
            <span class="pill">${esc((p.provider || 'hf').toUpperCase())}</span>
            <div class="mono" style="font-size:12px; color:#94a3b8; margin-top:4px;">${esc(p.repo_id)} • Kapacita: ${esc(p.quota_gb)} GB</div>
          </div>
          <div style="display:flex; gap:6px;">
            ${p.is_active_write ? '' : `<button class="btn btn-sm btn-primary" onclick="setActivePool('${esc(p.id)}')">Zapisovat sem</button>`}
            ${p.id === 'pool_1' ? '' : `<button class="btn btn-sm btn-danger" onclick="deletePool('${esc(p.id)}')">Smazat</button>`}
          </div>
        </div>
      `).join('');
    }

    async function addPool(e) {
      e.preventDefault();
      const res = await fetch('/api/byos/pools', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          provider: document.getElementById('pool-type').value,
          label: document.getElementById('pool-label').value.trim(),
          repo_id: document.getElementById('pool-repo').value.trim(),
          token: document.getElementById('pool-token').value.trim(),
          quota_gb: Number(document.getElementById('pool-quota').value || 300)
        })
      });
      const d = await res.json();
      if (!res.ok) { alert(d.detail || 'Chyba při přidávání poolu'); return; }
      document.getElementById('pool-label').value = '';
      document.getElementById('pool-repo').value = '';
      document.getElementById('pool-token').value = '';
      loadByos();
    }

    async function setActivePool(id) {
      await fetch('/api/byos/pools/activate', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ pool_id: id })
      });
      loadByos();
    }

    async function deletePool(id) {
      if (!confirm('Opravdu odebrat tento storage pool?')) return;
      await fetch('/api/byos/pools/' + encodeURIComponent(id), { method: 'DELETE' });
      loadByos();
    }

    async function removeDevice(id) {
      if (!confirm('Odpojit toto zařízení a zrušit jeho token?')) return;
      await fetch('/api/core/devices/' + encodeURIComponent(id), { method: 'DELETE' });
      loadByos();
    }

    loadByos();
  </script>
</body>
</html>
"""

PAIR_INSTALL_SH = r"""#!/usr/bin/env bash
set -euo pipefail
echo "⚡ Párování VaultGrid Core 2.0..."
MASTER_URL="__MASTER_URL__"
CODE="__CODE__"
HOSTNAME_VAL=$(hostname)
DISK_GB=$(df -BG / | awk 'NR==2 {gsub("G","",$4); print $4}')
RESP=$(curl -sS -X POST "${MASTER_URL}/api/core/pair/claim" \
  -H "Content-Type: application/json" \
  -d "{\"code\":\"${CODE}\",\"device_name\":\"${HOSTNAME_VAL}\",\"os\":\"Linux Core\",\"disk_free_gb\":${DISK_GB:-100}}")
echo "Odpověď serveru: ${RESP}"
sudo mkdir -p /etc/vaultgrid /var/lib/vaultgrid/sync
echo "${RESP}" | sudo tee /etc/vaultgrid/core_pair.json > /dev/null
echo "✅ Zařízení spárováno! Konfigurace uložena v /etc/vaultgrid/core_pair.json"
"""


def register_core_byos(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    STATE_LOCK = ctx["STATE_LOCK"]
    PUBLIC_URL = ctx.get("PUBLIC_URL") or "https://vault-grid.onrender.com"
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    resolve_api_token = ctx["resolve_api_token"]
    save_state = ctx["save_state"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]

    STATE.setdefault("core_pairing_codes", {})
    STATE.setdefault("core_devices", [])
    STATE.setdefault("storage_pools", [])

    @router.get("/byos", response_class=HTMLResponse)
    @router.get("/pair", response_class=HTMLResponse)
    def byos_page(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(BYOS_HTML)

    @router.get("/api/byos/overview")
    def byos_overview(request: Request):
        u = require_user(request)
        now = time.time()
        devices_out = []
        for dv in STATE.get("core_devices", []):
            if u.get("role") not in ("superadmin", "admin") and dv.get("owner", "").lower() != u["username"].lower():
                continue
            last_ts = float(dv.get("last_ts", 0))
            devices_out.append({
                "id": dv["id"],
                "device_name": dv.get("device_name", "PC"),
                "os": dv.get("os", "Windows"),
                "disk_free_gb": dv.get("disk_free_gb", 0),
                "mac_address": dv.get("mac_address", ""),
                "online": (now - last_ts) < 180,
                "last_seen_short": dv.get("last_seen", "")[:19].replace("T", " "),
            })

        pools_out = []
        for p in STATE.get("storage_pools", []):
            safe_p = {k: v for k, v in p.items() if k != "token"}
            pools_out.append(safe_p)

        return {"ok": True, "devices": devices_out, "storage_pools": pools_out}

    @router.post("/api/core/pair/create")
    def create_pair_code(request: Request):
        u = require_user(request)
        raw_code = f"{secrets.randbelow(900000) + 100000}"
        pretty = f"{raw_code[:3]}-{raw_code[3:]}"
        with STATE_LOCK:
            codes = STATE.setdefault("core_pairing_codes", {})
            now = time.time()
            # Úklid expirovaných kódů
            for k in list(codes.keys()):
                if now - float(codes[k].get("created_ts", 0)) > 900:
                    del codes[k]
            codes[raw_code] = {
                "owner": u["username"],
                "created_ts": now,
                "created_at": now_iso(),
            }
        save_state(STATE, sync_hf=False)
        return {"ok": True, "code": raw_code, "pretty_code": pretty, "expires_in": 900}

    @router.get("/core/pair-install.sh", response_class=HTMLResponse)
    def pair_install_script(request: Request, code: str = ""):
        clean = re.sub(r"[^0-9]", "", code)
        base = str(request.base_url).rstrip("/") or PUBLIC_URL
        script = PAIR_INSTALL_SH.replace("__MASTER_URL__", base).replace("__CODE__", clean)
        return HTMLResponse(script, media_type="text/plain")

    @router.post("/api/core/pair/claim")
    async def claim_pair_code(request: Request):
        body = await request.json()
        code = re.sub(r"[^0-9]", "", str(body.get("code") or ""))
        if len(code) != 6:
            raise HTTPException(status_code=400, detail="Párovací kód musí mít 6 číslic.")

        with STATE_LOCK:
            codes = STATE.get("core_pairing_codes", {})
            entry = codes.get(code)
            if not entry or (time.time() - float(entry.get("created_ts", 0)) > 900):
                raise HTTPException(status_code=404, detail="Neplatný nebo expirovaný párovací kód.")
            owner = entry["owner"]
            del codes[code]

            token = f"vg_core_{secrets.token_hex(20)}"
            STATE.setdefault("api_tokens", []).append({
                "id": f"tok_{uuid.uuid4().hex[:8]}",
                "name": f"Core-{body.get('device_name', 'PC')}",
                "token": token,
                "owner": owner,
                "created_at": now_iso(),
            })

            dev_id = f"dev_{uuid.uuid4().hex[:8]}"
            dev_name = str(body.get("device_name") or "Moje PC").strip()[:64]
            disk_gb = int(body.get("disk_free_gb") or 250)
            dev_rec = {
                "id": dev_id,
                "owner": owner,
                "device_name": dev_name,
                "os": str(body.get("os") or "Windows 11")[:40],
                "disk_free_gb": disk_gb,
                "mac_address": str(body.get("mac_address") or "")[:32],
                "token_id": token[:16],
                "last_ts": time.time(),
                "last_seen": now_iso(),
            }
            STATE.setdefault("core_devices", []).append(dev_rec)

            # Přidání disku PC jako BYOS poolu (pokud uživatel chce)
            STATE.setdefault("storage_pools", []).append({
                "id": f"pool_core_{dev_id}",
                "provider": "local_core",
                "label": f"Core PC: {dev_name}",
                "repo_id": f"core://{dev_id}/sync",
                "quota_gb": max(50, disk_gb),
                "owner": owner,
                "is_active_write": False,
            })

            # Odemknutí kroku onboardingu 'invite_one'
            steps = STATE.setdefault("growth_onboarding", {}).setdefault(owner.lower(), ["account"])
            if "invite_one" not in steps:
                steps.append("invite_one")

        add_audit(owner, "CORE_PAIRED", "INFO", f"Spárováno zařízení '{dev_name}' ({disk_gb} GB)")
        save_state(STATE, sync_hf=True)
        return {"ok": True, "owner": owner, "device_id": dev_id, "api_token": token}

    @router.post("/api/core/heartbeat")
    async def core_device_heartbeat(request: Request):
        auth = request.headers.get("Authorization")
        owner = resolve_api_token(auth)
        if not owner:
            raise HTTPException(status_code=401, detail="Neplatný Core Bearer token")
        body = await request.json()
        dev_id = str(body.get("device_id") or "")
        with STATE_LOCK:
            for dv in STATE.get("core_devices", []):
                if dv["id"] == dev_id and dv.get("owner", "").lower() == owner.lower():
                    dv["last_ts"] = time.time()
                    dv["last_seen"] = now_iso()
                    if "disk_free_gb" in body:
                        dv["disk_free_gb"] = int(body["disk_free_gb"])
                    if body.get("mac_address"):
                        dv["mac_address"] = str(body["mac_address"])[:32]
                    break
        return {"ok": True, "server_time": now_iso()}

    @router.delete("/api/core/devices/{device_id}")
    def delete_core_device(device_id: str, request: Request):
        u = require_user(request)
        with STATE_LOCK:
            before = len(STATE.get("core_devices", []))
            STATE["core_devices"] = [
                d for d in STATE.get("core_devices", [])
                if not (d["id"] == device_id and (u.get("role") in ("superadmin", "admin") or d.get("owner", "").lower() == u["username"].lower()))
            ]
            if len(STATE["core_devices"]) == before:
                raise HTTPException(status_code=404, detail="Zařízení nenalezeno")
            STATE["storage_pools"] = [p for p in STATE.get("storage_pools", []) if p["id"] != f"pool_core_{device_id}"]
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    @router.post("/api/byos/pools")
    async def add_byos_pool(request: Request):
        u = require_user(request)
        body = await request.json()
        provider = str(body.get("provider") or "hf").strip().lower()
        label = str(body.get("label") or "").strip()[:60]
        repo_id = str(body.get("repo_id") or "").strip()[:160]
        token = str(body.get("token") or "").strip()
        quota_gb = max(10, min(100000, int(body.get("quota_gb") or 300)))

        if not label or not repo_id:
            raise HTTPException(status_code=400, detail="Vyplň název i cílovou cestu / Repo ID.")

        if provider == "hf" and "/" in repo_id:
            try:
                req = urllib.request.Request(f"https://huggingface.co/api/datasets/{repo_id}", headers={"User-Agent": "VaultGrid-BYOS"})
                if token:
                    req.add_header("Authorization", f"Bearer {token}")
                urllib.request.urlopen(req, timeout=4)
            except Exception:
                pass

        pid = f"pool_{uuid.uuid4().hex[:8]}"
        with STATE_LOCK:
            STATE.setdefault("storage_pools", []).append({
                "id": pid,
                "provider": provider,
                "label": label,
                "repo_id": repo_id,
                "token": token,
                "quota_gb": quota_gb,
                "owner": u["username"],
                "is_active_write": False,
            })
        add_audit(u["username"], "BYOS_ADD_POOL", "INFO", f"Přidán pool '{label}' ({provider})")
        save_state(STATE, sync_hf=True)
        return {"ok": True, "id": pid}

    @router.post("/api/byos/pools/activate")
    async def activate_byos_pool(request: Request):
        u = require_user(request)
        pid = str((await request.json()).get("pool_id") or "")
        with STATE_LOCK:
            found = any(p["id"] == pid for p in STATE.get("storage_pools", []))
            if not found:
                raise HTTPException(status_code=404, detail="Pool nenalezen")
            for p in STATE.get("storage_pools", []):
                p["is_active_write"] = (p["id"] == pid)
        add_audit(u["username"], "BYOS_ACTIVE_POOL", "INFO", f"Aktivní zapisovací pool: {pid}")
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    @router.delete("/api/byos/pools/{pool_id}")
    def delete_byos_pool(pool_id: str, request: Request):
        require_user(request)
        if pool_id == "pool_1":
            raise HTTPException(status_code=400, detail="Primární systémový pool nelze smazat.")
        with STATE_LOCK:
            STATE["storage_pools"] = [p for p in STATE.get("storage_pools", []) if p["id"] != pool_id]
            if STATE["storage_pools"] and not any(p.get("is_active_write") for p in STATE["storage_pools"]):
                STATE["storage_pools"][0]["is_active_write"] = True
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    app.include_router(router)
