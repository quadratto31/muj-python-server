import uuid
import json
import asyncio
import base64
import time
import hashlib
from typing import Dict, Any, Optional, List
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Request, Response, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse


TUNNELS: Dict[str, Dict[str, Any]] = {}
TUNNEL_TRAFFIC: List[Dict[str, Any]] = []
TUNNEL_BLOCKED_IPS: set = set()


def register_edge_tunnel(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    STATE_LOCK = ctx["STATE_LOCK"]
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    resolve_api_token = ctx["resolve_api_token"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]
    PUBLIC_URL = ctx["PUBLIC_URL"]

    STATE.setdefault("tunnel_policies", {})
    STATE.setdefault("rdp_sessions", [])

    @router.websocket("/ws/tunnel/register")
    async def tunnel_agent_ws(websocket: WebSocket):
        token = websocket.query_params.get("token", "")
        slug = (websocket.query_params.get("slug") or f"srv-{uuid.uuid4().hex[:5]}").strip().lower()
        target = websocket.query_params.get("target", "http://127.0.0.1:8080")
        owner = resolve_api_token(f"Bearer {token}")
        if not owner:
            await websocket.close(code=4401)
            return

        await websocket.accept()
        TUNNELS[slug] = {
            "slug": slug,
            "owner": owner,
            "target": target,
            "ws": websocket,
            "pending": {},
            "connected_at": now_iso(),
            "requests": 0,
        }
        add_audit(owner, "EDGE_TUNNEL_UP", "INFO", f"Tunel /t/{slug} -> {target}")

        try:
            while True:
                msg = await websocket.receive_json()
                req_id = msg.get("req_id")
                fut = TUNNELS.get(slug, {}).get("pending", {}).pop(req_id, None)
                if fut and not fut.done():
                    fut.set_result(msg)
        except WebSocketDisconnect:
            pass
        except Exception:
            pass
        finally:
            if slug in TUNNELS and TUNNELS[slug]["ws"] is websocket:
                TUNNELS.pop(slug, None)
            add_audit(owner, "EDGE_TUNNEL_DOWN", "INFO", f"Tunel /t/{slug} odpojen")

    @router.api_route("/t/{slug}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
    @router.api_route("/t/{slug}/{rest_path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
    async def proxy_tunnel(slug: str, request: Request, rest_path: str = ""):
        client_ip = request.client.host if request.client else "unknown"
        if client_ip in TUNNEL_BLOCKED_IPS:
            raise HTTPException(status_code=403, detail="IP adresa byla zablokována správcem tunelu")

        tun = TUNNELS.get(slug.lower())
        if not tun:
            return HTMLResponse(f"<h2>Tunel '/t/{slug}' není online</h2><p>Spusť agenta na cílovém PC.</p>", status_code=502)

        pol = STATE.get("tunnel_policies", {}).get(slug.lower(), {})
        if pol.get("require_auth"):
            if not current_user(request):
                return RedirectResponse(url="/", status_code=302)
        if pol.get("pin_hash"):
            pin_val = request.headers.get("X-Tunnel-Pin") or request.query_params.get("pin", "")
            if hashlib.sha256(pin_val.encode("utf-8")).hexdigest() != pol["pin_hash"]:
                raise HTTPException(status_code=401, detail="Tunel vyžaduje PIN (?pin=... nebo hlavička X-Tunnel-Pin)")

        t0 = time.perf_counter()
        req_id = uuid.uuid4().hex[:10]
        body_bytes = await request.body()
        loop = asyncio.get_running_loop()
        fut = loop.create_future()
        tun["pending"][req_id] = fut
        tun["requests"] += 1

        payload = {
            "type": "http_req",
            "req_id": req_id,
            "method": request.method,
            "path": "/" + rest_path + (f"?{request.url.query}" if request.url.query else ""),
            "headers": {k: v for k, v in request.headers.items() if k.lower() not in ("host", "connection")},
            "body_b64": base64.b64encode(body_bytes).decode("ascii"),
        }
        try:
            await tun["ws"].send_json(payload)
            res = await asyncio.wait_for(fut, timeout=12.0)
        except Exception:
            tun["pending"].pop(req_id, None)
            TUNNEL_TRAFFIC.insert(0, {
                "slug": slug, "method": request.method, "path": "/" + rest_path,
                "status": 504, "ms": round((time.perf_counter() - t0) * 1000, 1),
                "ip": client_ip, "at": now_iso(),
            })
            del TUNNEL_TRAFFIC[60:]
            raise HTTPException(status_code=504, detail="Tunnel timeout")

        status_code = int(res.get("status", 200))
        TUNNEL_TRAFFIC.insert(0, {
            "slug": slug, "method": request.method, "path": "/" + rest_path,
            "status": status_code, "ms": round((time.perf_counter() - t0) * 1000, 1),
            "ip": client_ip, "at": now_iso(),
        })
        del TUNNEL_TRAFFIC[60:]

        raw_resp = base64.b64decode(res.get("body_b64", ""))
        headers = {k: v for k, v in (res.get("headers") or {}).items() if k.lower() not in ("content-length", "transfer-encoding")}
        return Response(content=raw_resp, status_code=status_code, headers=headers)

    @router.get("/api/tunnels")
    def list_tunnels(request: Request):
        require_user(request)
        policies = STATE.get("tunnel_policies", {})
        return {
            "ok": True,
            "tunnels": [
                {
                    "slug": s,
                    "owner": t["owner"],
                    "target": t["target"],
                    "url": f"{PUBLIC_URL}/t/{s}/" if PUBLIC_URL else f"/t/{s}/",
                    "requests": t["requests"],
                    "connected_at": t["connected_at"],
                    "require_auth": bool(policies.get(s, {}).get("require_auth", False)),
                    "has_pin": bool(policies.get(s, {}).get("pin_hash", "")),
                }
                for s, t in TUNNELS.items()
            ],
            "rdp_sessions": STATE.get("rdp_sessions", [])[:20],
            "blocked_ips": sorted(TUNNEL_BLOCKED_IPS),
        }

    @router.post("/api/tunnels/policy")
    async def set_tunnel_policy(request: Request):
        u = require_user(request)
        body = await request.json()
        slug = str(body.get("slug") or "").strip().lower()
        if not slug:
            raise HTTPException(status_code=400, detail="Chybí slug")
        with STATE_LOCK:
            pol = STATE.setdefault("tunnel_policies", {}).setdefault(slug, {})
            if "require_auth" in body:
                pol["require_auth"] = bool(body["require_auth"])
            if "pin" in body:
                pin = str(body["pin"] or "").strip()
                pol["pin_hash"] = hashlib.sha256(pin.encode("utf-8")).hexdigest() if pin else ""
        add_audit(u["username"], "TUNNEL_POLICY", "INFO", f"Upravena Zero-Trust brána pro /t/{slug}")
        return {"ok": True}

    @router.get("/api/tunnels/traffic")
    def tunnel_traffic_feed(request: Request):
        require_user(request)
        return {"ok": True, "traffic": TUNNEL_TRAFFIC[:50], "blocked_ips": sorted(TUNNEL_BLOCKED_IPS)}

    @router.post("/api/tunnels/block-ip")
    async def tunnel_block_ip(request: Request):
        u = require_user(request)
        body = await request.json()
        ip = str(body.get("ip") or "").strip()
        if not ip:
            raise HTTPException(status_code=400)
        if body.get("unblock"):
            TUNNEL_BLOCKED_IPS.discard(ip)
        else:
            TUNNEL_BLOCKED_IPS.add(ip)
            add_audit(u["username"], "TUNNEL_BLOCK_IP", "WARN", f"Zablokována IP {ip} na Edge Tunelu")
        return {"ok": True, "blocked_ips": sorted(TUNNEL_BLOCKED_IPS)}

    @router.get("/api/tunnels/ping/{slug}")
    async def tunnel_ping(slug: str, request: Request):
        require_user(request)
        tun = TUNNELS.get(slug.lower())
        if not tun:
            raise HTTPException(status_code=404, detail="Tunel offline")
        t0 = time.perf_counter()
        req_id = uuid.uuid4().hex[:8]
        fut = asyncio.get_running_loop().create_future()
        tun["pending"][req_id] = fut
        try:
            await tun["ws"].send_json({"type": "http_req", "req_id": req_id, "method": "HEAD", "path": "/", "headers": {}, "body_b64": ""})
            await asyncio.wait_for(fut, timeout=5.0)
            return {"ok": True, "ms": round((time.perf_counter() - t0) * 1000, 1)}
        except Exception as exc:
            tun["pending"].pop(req_id, None)
            return {"ok": False, "error": str(exc)}

    @router.post("/api/tunnels/rdp-session")
    async def create_rdp_session(request: Request):
        u = require_user(request)
        body = await request.json()
        pc_name = (body.get("pc_name") or "Muj-PC").strip()
        sid = uuid.uuid4().hex[:10]
        rec = {
            "id": sid,
            "pc_name": pc_name,
            "owner": u["username"],
            "mesh_port": 3389,
            "relay_ws": f"/ws/tunnel/register?slug=rdp-{sid}",
            "created_at": now_iso(),
        }
        with STATE_LOCK:
            STATE.setdefault("rdp_sessions", []).insert(0, rec)
        add_audit(u["username"], "ZERO_TRUST_RDP", "INFO", f"RDP Mesh session pro {pc_name}")
        return {"ok": True, "session": rec}

    @router.get("/tunnels", response_class=HTMLResponse)
    def tunnels_ui(request: Request):
        require_user(request)
        return HTMLResponse(TUNNELS_HTML)

    app.include_router(router)


TUNNELS_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>VaultTunnel — Zero-Trust Reverse Proxy & Traffic Inspector</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@500;600;700;800&family=JetBrains+Mono:wght@500;600&display=swap" rel="stylesheet">
  <style>
    :root { --bg:#05070C; --card:rgba(13,18,30,0.92); --border:rgba(255,255,255,0.09); --text:#f8fafc; --muted:#94a3b8; --accent:#38bdf8; --ok:#22c55e; --bad:#ef4444; }
    * { box-sizing:border-box; }
    body { margin:0; font-family:Inter,system-ui,sans-serif; background:var(--bg); color:var(--text); padding:24px; }
    .mono { font-family:'JetBrains Mono', monospace; font-variant-numeric:tabular-nums; }
    .wrap { max-width:1180px; margin:0 auto; }
    .card { background:var(--card); border:1px solid var(--border); border-radius:18px; padding:20px; margin-bottom:16px; }
    .btn { padding:8px 13px; border-radius:9px; border:1px solid var(--border); background:rgba(255,255,255,0.06); color:#fff; font-weight:700; font-size:12px; cursor:pointer; text-decoration:none; display:inline-flex; align-items:center; gap:5px; }
    .btn-pri { background:linear-gradient(135deg,#38bdf8,#6366f1); border:none; }
    .btn-ok { background:linear-gradient(135deg,#22c55e,#10b981); color:#031108; border:none; }
    .btn-bad { background:rgba(239,68,68,0.16); color:#fca5a5; border-color:rgba(239,68,68,0.35); }
    .inp { padding:9px 12px; border-radius:9px; background:#03050a; border:1px solid var(--border); color:#fff; font-size:13px; }
    table { width:100%; border-collapse:collapse; font-size:12.5px; }
    th { text-align:left; padding:8px; color:var(--muted); font-size:11px; text-transform:uppercase; border-bottom:1px solid var(--border); }
    td { padding:9px 8px; border-bottom:1px solid var(--border); }
    .pill { padding:3px 9px; border-radius:99px; font-size:10.5px; font-weight:700; background:rgba(34,197,94,0.15); color:var(--ok); }
    .pill.warn { background:rgba(245,158,11,0.15); color:#fbbf24; }
  </style>
</head>
<body>
  <div class="wrap">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:18px; flex-wrap:wrap; gap:10px;">
      <div>
        <h2 style="margin:0; font-size:22px;">VaultTunnel Zero-Trust Proxy</h2>
        <div style="font-size:12.5px; color:var(--muted);">Vystavení lokálních služeb na HTTPS s Auth bránou a živou inspekcí provozu</div>
      </div>
      <div style="display:flex; gap:8px;">
        <button class="btn" onclick="load()">Obnovit vše</button>
        <a class="btn btn-pri" href="/">← Zpět do OS</a>
      </div>
    </div>

    <div class="card">
      <h3 style="margin:0 0 12px;">Aktivní HTTPS Tunely</h3>
      <div id="t-list">Načítám...</div>
    </div>

    <div class="card">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px; flex-wrap:wrap; gap:8px;">
        <h3 style="margin:0;">Live Traffic Inspector</h3>
        <div id="blocked-ips" style="font-size:12px; color:var(--muted);"></div>
      </div>
      <div style="overflow-x:auto; max-height:320px;">
        <table><thead><tr><th>Čas</th><th>Tunel</th><th>Metoda & Cesta</th><th>Status</th><th>Odezva</th><th>IP klienta</th><th>Akce</th></tr></thead>
        <tbody id="tr-body"></tbody></table>
      </div>
    </div>

    <div class="card">
      <h3 style="margin:0 0 10px;">Zero-Trust RDP Mesh</h3>
      <div style="display:flex; gap:8px; flex-wrap:wrap;">
        <input class="inp" id="rdp-pc" value="Muj-Domaci-PC" placeholder="Název PC">
        <button class="btn btn-ok" onclick="mkRdp()">Vygenerovat RDP Mesh relaci</button>
      </div>
      <div id="rdp-out" style="margin-top:12px;"></div>
    </div>
  </div>

  <script>
    function esc(s) { return String(s||'').replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }

    async function load() {
      const [td, trd] = await Promise.all([
        (await fetch('/api/tunnels')).json(),
        (await fetch('/api/tunnels/traffic')).json()
      ]);

      document.getElementById('t-list').innerHTML = (td.tunnels || []).length
        ? td.tunnels.map(t => `<div style="padding:12px; border:1px solid var(--border); border-radius:12px; margin-bottom:8px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
            <div>
              <strong>/t/${esc(t.slug)}/</strong> → <span class="mono" style="color:var(--accent);">${esc(t.target)}</span>
              <span class="pill" style="margin-left:6px;">${t.requests} req</span>
              ${t.require_auth ? '<span class="pill warn" style="margin-left:4px;">AUTH LOCKED</span>' : ''}
            </div>
            <div style="display:flex; gap:6px; flex-wrap:wrap;">
              <button class="btn" onclick="toggleAuth('${esc(t.slug)}', ${!t.require_auth})">${t.require_auth ? 'Odemknout Auth' : 'Zamknout pod Auth'}</button>
              <button class="btn" onclick="pingTun('${esc(t.slug)}')">Ping</button>
              <a class="btn btn-pri" href="${esc(t.url)}" target="_blank">Otevřít ↗</a>
            </div>
          </div>`).join('')
        : '<div style="color:var(--muted);">Žádný tunel není připojen. Spusť desktopového agenta na PC.</div>';

      document.getElementById('tr-body').innerHTML = (trd.traffic || []).map(x => `<tr>
        <td class="mono">${esc((x.at||'').slice(11,19))}</td>
        <td class="mono">/t/${esc(x.slug)}</td>
        <td class="mono"><strong>${esc(x.method)}</strong> ${esc(x.path)}</td>
        <td><span class="pill ${x.status>=400?'warn':''}">${x.status}</span></td>
        <td class="mono">${x.ms} ms</td>
        <td class="mono">${esc(x.ip)}</td>
        <td><button class="btn btn-bad" style="padding:4px 8px;font-size:11px;" onclick="blockIp('${esc(x.ip)}', false)">Blokovat IP</button></td>
      </tr>`).join('') || '<tr><td colspan="7" style="color:var(--muted);">Zatím žádný provoz přes tunely.</td></tr>';

      const bips = trd.blocked_ips || [];
      document.getElementById('blocked-ips').innerHTML = bips.length
        ? 'Blokováno: ' + bips.map(ip => `<button class="btn" style="padding:3px 7px;font-size:11px;margin-left:4px;" onclick="blockIp('${esc(ip)}', true)">${esc(ip)} ✕</button>`).join('')
        : 'Žádné blokované IP';
    }

    async function toggleAuth(slug, flag) {
      await fetch('/api/tunnels/policy', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({ slug, require_auth: flag }) });
      load();
    }
    async function pingTun(slug) {
      const d = await (await fetch('/api/tunnels/ping/' + encodeURIComponent(slug))).json();
      alert(d.ok ? 'Odezva tunelu: ' + d.ms + ' ms' : 'Chyba: ' + d.error);
    }
    async function blockIp(ip, unblock) {
      await fetch('/api/tunnels/block-ip', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({ ip, unblock }) });
      load();
    }
    async function mkRdp() {
      const r = await fetch('/api/tunnels/rdp-session', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({pc_name:document.getElementById('rdp-pc').value}) });
      const d = await r.json();
      document.getElementById('rdp-out').innerHTML = `<div class="mono" style="padding:10px;background:#03050a;border-radius:10px;border:1px solid var(--border);">ID: ${esc(d.session.id)} | Relay: ${esc(d.session.relay_ws)}</div>`;
    }
    load();
    setInterval(load, 4000);
  </script>
</body>
</html>
"""
