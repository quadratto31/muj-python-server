import os
import json
import html
import time
import urllib.request
import urllib.parse
import urllib.error
from typing import Dict, Any
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse

STATUS_START_TS = time.time()

STATUS_PAGE_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>__INSTANCE__ — Live System Status</title>
  <style>
    :root { --bg:#070b12; --card:#111928; --elev:#172133; --border:rgba(255,255,255,0.1); --text:#f1f5f9; --muted:#94a3b8; --accent:#38bdf8; }
    * { box-sizing:border-box; }
    body { margin:0; font-family:Inter,system-ui,sans-serif; background:var(--bg); color:var(--text); padding:28px 18px; }
    .wrap { max-width:960px; margin:0 auto; }
    .banner { padding:22px 24px; border-radius:16px; background:rgba(16,185,129,0.12); border:1px solid rgba(16,185,129,0.4); display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; margin-bottom:22px; }
    .node-card { background:var(--card); border:1px solid var(--border); border-radius:14px; padding:18px; margin-bottom:12px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; }
    .pill { padding:4px 10px; border-radius:99px; font-size:11.5px; font-weight:700; }
    .pill-ok { background:rgba(16,185,129,0.16); color:#34d399; border:1px solid rgba(16,185,129,0.4); }
    .pill-warn { background:rgba(245,158,11,0.16); color:#fbbf24; border:1px solid rgba(245,158,11,0.4); }
    .pill-err { background:rgba(239,68,68,0.16); color:#fca5a5; border:1px solid rgba(239,68,68,0.4); }
    .mono { font-family:ui-monospace,SFMono-Regular,Consolas,monospace; }
    .btn { padding:8px 14px; border-radius:9px; border:1px solid var(--border); background:var(--elev); color:var(--text); text-decoration:none; font-size:13px; font-weight:600; }
  </style>
</head>
<body>
  <div class="wrap">
    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:18px;">
      <div>
        <h1 style="margin:0; font-size:24px;">⚡ __INSTANCE__ — Status Flotily</h1>
        <div style="font-size:13px; color:var(--muted);">Živá dostupnost cloudových serverů a služeb VaultGrid OS</div>
      </div>
      <a href="/" class="btn">Přihlásit se</a>
    </div>

    <div class="banner" id="top-banner">
      <div>
        <strong style="font-size:17px; color:#34d399;" id="banner-txt">Všechny hlavní systémy jsou v provozu</strong>
        <div style="font-size:12.5px; color:var(--muted); margin-top:3px;" id="banner-sub">Aktualizováno právě teď</div>
      </div>
      <span class="pill pill-ok mono" id="uptime-lbl">ONLINE</span>
    </div>

    <div id="nodes-list"></div>
  </div>

  <script>
    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    async function refreshStatus() {
      const d = await (await fetch('/api/public/status')).json();
      document.getElementById('uptime-lbl').textContent = `UZLY: ${d.online_count} / ${d.total_count}`;
      document.getElementById('banner-sub').textContent = `Verze jádra: ${d.version} • Obnovuje se každých 30s`;
      const list = d.nodes || [];
      document.getElementById('nodes-list').innerHTML = list.map(n => {
        const st = String(n.status || 'online').toLowerCase();
        const cls = st === 'online' ? 'pill-ok' : (st === 'suspended' ? 'pill-err' : 'pill-warn');
        return `<div class="node-card">
          <div>
            <strong style="font-size:15px;">${esc(n.instance_name)}</strong>
            <div class="mono" style="font-size:11.5px; color:var(--muted); margin-top:3px;">NODE: ${esc(n.node_id)} • Tarif: ${esc(String(n.plan||'free').toUpperCase())} • OTA: ${esc(n.ota_version||'-')}</div>
          </div>
          <div style="display:flex; align-items:center; gap:10px;">
            <span class="mono" style="font-size:12px; color:var(--muted);">Poslední odezva: ${esc((n.last_seen||'').slice(0,19).replace('T',' '))}</span>
            <span class="pill ${cls}">${esc(st.toUpperCase())}</span>
          </div>
        </div>`;
      }).join('');
    }
    refreshStatus();
    setInterval(refreshStatus, 30000);
  </script>
</body>
</html>
"""


def register_status_portal(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    IS_MASTER_NODE = ctx["IS_MASTER_NODE"]
    APP_VERSION = ctx["APP_VERSION"]

    @router.get("/status", response_class=HTMLResponse)
    def public_status_page():
        inst = STATE["config"].get("instance_name", "VaultGrid Cloud")
        return HTMLResponse(STATUS_PAGE_HTML.replace("__INSTANCE__", html.escape(inst)))

    @router.get("/api/public/status")
    def public_status_api():
        nodes = []
        raw_nodes = STATE.get("fleet_nodes") or {}
        if not raw_nodes:
            nodes.append({
                "node_id": STATE["config"].get("node_id", "node"),
                "instance_name": STATE["config"].get("instance_name", "VaultGrid"),
                "plan": STATE["config"].get("plan", "free"),
                "status": "online" if STATE["config"].get("setup_completed") else "setup_pending",
                "ota_version": STATE["config"].get("ota_version", ""),
                "last_seen": "",
            })
        else:
            for n in raw_nodes.values():
                nodes.append({
                    "node_id": n.get("node_id", ""),
                    "instance_name": n.get("instance_name", ""),
                    "plan": n.get("plan", "free"),
                    "status": n.get("status", "online"),
                    "ota_version": n.get("ota_version", ""),
                    "last_seen": n.get("last_seen", ""),
                })
        online_cnt = sum(1 for n in nodes if str(n.get("status", "")).lower() == "online")
        return {
            "ok": True,
            "version": APP_VERSION,
            "uptime_sec": round(time.time() - STATUS_START_TS, 1),
            "online_count": online_cnt,
            "total_count": len(nodes),
            "nodes": nodes,
        }

    @router.post("/api/billing/customer-portal")
    async def stripe_customer_portal(request: Request):
        if not IS_MASTER_NODE:
            raise HTTPException(status_code=403, detail="Pouze na Master serveru")
        stripe_key = os.getenv("STRIPE_SECRET_KEY", "").strip()
        if not stripe_key:
            raise HTTPException(status_code=400, detail="STRIPE_SECRET_KEY není nastaveno v Render ENV")
        body = await request.json()
        email = (body.get("customer_email") or "").strip()
        return_url = (body.get("return_url") or str(request.base_url).rstrip("/") + "/").strip()
        if not email:
            raise HTTPException(status_code=400, detail="Zadejte e-mail zákazníka")

        try:
            q_url = f"https://api.stripe.com/v1/customers?email={urllib.parse.quote(email)}&limit=1"
            req = urllib.request.Request(q_url, headers={"Authorization": f"Bearer {stripe_key}"})
            with urllib.request.urlopen(req, timeout=10) as r:
                custs = json.loads(r.read().decode("utf-8")).get("data", [])
            if not custs:
                raise HTTPException(status_code=404, detail="Zákazník s tímto e-mailem nebyl ve Stripe nalezen")
            cid = custs[0]["id"]

            form_data = urllib.parse.urlencode({"customer": cid, "return_url": return_url}).encode("utf-8")
            preq = urllib.request.Request(
                "https://api.stripe.com/v1/billing_portal/sessions",
                data=form_data,
                headers={"Authorization": f"Bearer {stripe_key}", "Content-Type": "application/x-www-form-urlencoded"},
                method="POST",
            )
            with urllib.request.urlopen(preq, timeout=10) as pr:
                sess = json.loads(pr.read().decode("utf-8"))
                return {"ok": True, "portal_url": sess.get("url")}
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    app.include_router(router)
