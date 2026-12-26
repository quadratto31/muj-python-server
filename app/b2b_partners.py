import re
import html
import json
import uuid
import secrets
from typing import Dict, Any, List
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse

PARTNER_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>VaultGrid Partners & White-Label — B2B Program pro Servisy a Firmy</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; font-family: 'Inter', sans-serif; background: #050811; color: #f8fafc; padding: 22px 18px 80px; }
    .mono { font-family: 'JetBrains Mono', monospace; }
    .wrap { max-width: 1140px; margin: 0 auto; }
    .top { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; margin-bottom: 18px; }
    .card { background: rgba(13,19,34,0.92); border: 1px solid rgba(255,255,255,0.1); border-radius: 18px; padding: 22px; margin-bottom: 18px; backdrop-filter: blur(14px); }
    .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
    @media (max-width: 900px) { .grid-2 { grid-template-columns: 1fr; } }
    .btn { display: inline-flex; align-items: center; justify-content: center; gap: 6px; padding: 9px 15px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.14); background: rgba(255,255,255,0.06); color: #fff; font-weight: 600; font-size: 13px; cursor: pointer; text-decoration: none; font-family: inherit; }
    .btn:hover { background: rgba(255,255,255,0.12); }
    .btn-primary { background: linear-gradient(135deg, #38bdf8, #6366f1); border: none; color: #fff; }
    .pill { display: inline-block; padding: 3px 9px; border-radius: 99px; font-size: 11px; font-weight: 700; background: rgba(56,189,248,0.15); color: #38bdf8; }
    .pill-ok { background: rgba(16,185,129,0.16); color: #34d399; }
    .input, select { width: 100%; padding: 10px 12px; border-radius: 10px; background: #040711; border: 1px solid rgba(255,255,255,0.15); color: #fff; font-size: 13.5px; margin-bottom: 10px; outline: none; font-family: inherit; }
    .input:focus, select:focus { border-color: #38bdf8; }
    .kpi-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 12px; margin-bottom: 18px; }
    .kpi { padding: 16px; border-radius: 14px; background: rgba(255,255,255,0.025); border: 1px solid rgba(255,255,255,0.09); }
    .kpi-val { font-size: 26px; font-weight: 800; color: #fff; margin-top: 4px; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="top">
      <div>
        <h1 style="margin:0; font-size:25px;">🤝 VaultGrid Partners & White-Label B2B</h1>
        <div style="color:#94a3b8; font-size:13px; margin-top:4px;">Provizní program pro PC servisy, vlastní firemní branding (White-Label) a správa klientů</div>
      </div>
      <div style="display:flex; gap:8px;">
        <a class="btn btn-primary btn-sm" href="/">← Zpět do OS</a>
      </div>
    </div>

    <div class="kpi-row">
      <div class="kpi"><span style="color:#94a3b8; font-size:11.5px;">Tvůj partnerský kód</span><div class="kpi-val mono" style="font-size:20px; color:#38bdf8;" id="kp-code">--</div></div>
      <div class="kpi"><span style="color:#94a3b8; font-size:11.5px;">Přivedených klientů / uzlů</span><div class="kpi-val mono" id="kp-clients">0</div></div>
      <div class="kpi"><span style="color:#94a3b8; font-size:11.5px;">Ohadovaná provize (B2B)</span><div class="kpi-val mono" style="color:#34d399;" id="kp-comms">0 Kč</div></div>
      <div class="kpi"><span style="color:#94a3b8; font-size:11.5px;">White-Label stav</span><div class="kpi-val mono" style="font-size:16px; color:#a855f7;">AKTIVNÍ</div></div>
    </div>

    <div class="grid-2">
      <!-- PARTNERSKÝ PROGRAM & ODYAZ -->
      <div class="card" style="border-color:rgba(56,189,248,0.4);">
        <span class="pill">B2B PARTNERSKÝ PROGRAM</span>
        <h2 style="margin:10px 0 6px; font-size:18px;">Tvůj registrační odkaz pro zákazníky</h2>
        <p style="font-size:13px; color:#94a3b8; margin-top:0;">Doporuč svým zákazníkům přeměnu starého PC na cloud nebo jim založ E-shop přes tento odkaz — systém je automaticky spáruje s tvým partnerským účtem.</p>

        <label style="font-size:12px; color:#94a3b8;">Tvůj unikátní partnerský odkaz:</label>
        <input class="input mono" id="partner-link" readonly onclick="this.select(); navigator.clipboard.writeText(this.value); alert('Odkaz zkopírován!');">

        <div style="margin-top:14px; padding:14px; border-radius:12px; background:rgba(56,189,248,0.05); border:1px solid rgba(56,189,248,0.25);">
          <strong style="color:#fff; font-size:13px;">💡 Proč se zapojit jako PC servis?</strong>
          <ul style="margin:6px 0 0; padding-left:18px; color:#94a3b8; font-size:12.5px; line-height:1.5;">
            <li>Získáš novou lukrativní službu pro své zákazníky (*Instalace domácího cloudu*).</li>
            <li>Zákazníci ušetří za předplatné Googlu a budou se vracet k tobě.</li>
            <li>Pravidelné provize a přednostní technická B2B podpora.</li>
          </ul>
        </div>
      </div>

      <!-- WHITE-LABEL BRANDING -->
      <div class="card">
        <span class="pill" style="background:rgba(168,85,247,0.15); color:#a855f7;">WHITE-LABEL BRANDING</span>
        <h2 style="margin:10px 0 6px; font-size:18px;">Vlastní logo a barvy pro firmy</h2>
        <p style="font-size:13px; color:#94a3b8; margin-top:0;">Chceš ukázat klientům vlastní cloud pod značkou tvé firmy? Nastav si vlastní logo a barvu rozhraní.</p>

        <form onsubmit="saveWhiteLabel(event)">
          <label style="font-size:12px; color:#94a3b8;">Název firemní instance:</label>
          <input class="input" id="wl-name" placeholder="Např. MojeFirma Cloud" required>
          <label style="font-size:12px; color:#94a3b8;">URL adresa tvého firemního loga (PNG/SVG):</label>
          <input class="input" id="wl-logo" placeholder="https://mojefirma.cz/logo.png">
          <label style="font-size:12px; color:#94a3b8;">Primární barva (Accent hex):</label>
          <input class="input mono" id="wl-color" value="#38bdf8" required>
          <button class="btn btn-primary" type="submit" style="width:100%;">💾 Uložit White-Label nastavení</button>
        </form>
      </div>
    </div>
  </div>

  <script>
    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }

    async function loadPartner() {
      const r = await fetch('/api/partners/overview');
      if (!r.ok) { location.href = '/'; return; }
      const d = await r.json();

      document.getElementById('kp-code').textContent = d.code;
      document.getElementById('kp-clients').textContent = d.clients_count;
      document.getElementById('kp-comms').textContent = (d.clients_count * 500) + ' Kč';
      document.getElementById('partner-link').value = d.partner_url;

      if (d.whitelabel) {
        document.getElementById('wl-name').value = d.whitelabel.instance_name || '';
        document.getElementById('wl-logo').value = d.whitelabel.logo_url || '';
        document.getElementById('wl-color').value = d.whitelabel.accent_color || '#38bdf8';
      }
    }

    async function saveWhiteLabel(e) {
      e.preventDefault();
      const r = await fetch('/api/partners/whitelabel', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          instance_name: document.getElementById('wl-name').value.trim(),
          logo_url: document.getElementById('wl-logo').value.trim(),
          accent_color: document.getElementById('wl-color').value.trim()
        })
      });
      if (r.ok) {
        alert('White-Label nastavení uloženo a aplikováno na uzel!');
        location.reload();
      }
    }

    loadPartner();
  </script>
</body>
</html>
"""


def register_b2b_partners(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    STATE_LOCK = ctx["STATE_LOCK"]
    PUBLIC_URL = ctx.get("PUBLIC_URL") or "https://vault-grid.onrender.com"
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    save_state = ctx["save_state"]
    add_audit = ctx["add_audit"]

    STATE.setdefault("partners", {})

    @router.get("/partners", response_class=HTMLResponse)
    def partners_page(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(PARTNER_HTML)

    @router.get("/api/partners/overview")
    def partners_overview(request: Request):
        u = require_user(request)
        uname = u["username"].lower()
        with STATE_LOCK:
            parts = STATE.setdefault("partners", {})
            if uname not in parts:
                parts[uname] = {
                    "code": f"PTN-{secrets.token_hex(3).upper()}",
                    "whitelabel": {
                        "instance_name": STATE.get("config", {}).get("instance_name", "VaultGrid Cloud"),
                        "logo_url": STATE.get("config", {}).get("brand_logo_url", ""),
                        "accent_color": STATE.get("config", {}).get("accent_color", "#38bdf8"),
                    },
                }
            p = parts[uname]
        
        # Spočítá klienty, kteří přišli přes tento partnerský kód
        code = p["code"]
        clients = [n for n in STATE.get("fleet_nodes", {}).values() if n.get("partner_code") == code]

        return {
            "ok": True,
            "code": code,
            "partner_url": f"{PUBLIC_URL}/welcome?ref={code}",
            "clients_count": len(clients),
            "whitelabel": p["whitelabel"],
        }

    @router.post("/api/partners/whitelabel")
    async def partners_save_whitelabel(request: Request):
        u = require_user(request)
        body = await request.json()
        iname = str(body.get("instance_name") or "").strip()[:60]
        logo = str(body.get("logo_url") or "").strip()[:300]
        accent = str(body.get("accent_color") or "#38bdf8").strip()[:10]

        uname = u["username"].lower()
        with STATE_LOCK:
            p = STATE.setdefault("partners", {}).setdefault(uname, {"code": f"PTN-{secrets.token_hex(3).upper()}"})
            p["whitelabel"] = {"instance_name": iname, "logo_url": logo, "accent_color": accent}
            if iname:
                STATE.setdefault("config", {})["instance_name"] = iname
            if logo:
                STATE["config"]["brand_logo_url"] = logo
            if accent:
                STATE["config"]["accent_color"] = accent
        add_audit(u["username"], "PARTNER_WHITELABEL", "INFO", f"Aktualizován White-Label branding: {iname}")
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    app.include_router(router)
