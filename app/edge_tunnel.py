import json
import uuid
import html
import base64
import asyncio
from typing import Dict, Any, Optional
from fastapi import APIRouter, Request, Response, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse

from app.pc_bridge import PC_AGENTS

TCP_PAIRS: Dict[str, Dict[str, Any]] = {}

TUNNELS_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>__INSTANCE__ — Edge Tunely & Zero-Trust VPN</title>
  <style>
    :root { --bg:#070b12; --card:#111928; --elev:#172133; --border:rgba(255,255,255,0.1); --text:#f1f5f9; --muted:#94a3b8; --accent:#38bdf8; }
    * { box-sizing:border-box; }
    body { margin:0; font-family:Inter,system-ui,sans-serif; background:var(--bg); color:var(--text); padding:20px; }
    .wrap { max-width:1100px; margin:0 auto; }
    .panel { background:var(--card); border:1px solid var(--border); border-radius:14px; padding:20px; margin-bottom:16px; }
    .btn { display:inline-flex; align-items:center; gap:6px; padding:8px 13px; border-radius:9px; border:1px solid var(--border); background:var(--elev); color:var(--text); font-size:12.5px; font-weight:600; cursor:pointer; text-decoration:none; }
    .btn-primary { background:var(--accent); color:#050a14; border:none; }
    .mono { font-family:ui-monospace,SFMono-Regular,Consolas,monospace; }
    .pill { padding:3px 9px; border-radius:99px; font-size:11px; font-weight:700; background:rgba(16,185,129,0.16); color:#34d399; }
    table { width:100%; border-collapse:collapse; font-size:13px; }
    th, td { padding:10px; border-bottom:1px solid var(--border); text-align:left; }
    th { color:var(--muted); font-size:11px; text-transform:uppercase; background:var(--elev); }
  </style>
</head>
<body>
  <div class="wrap">
    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:16px;">
      <div>
        <h1 style="margin:0; font-size:22px;">🌐 Edge HTTPS Tunely & Zero-Trust Mesh VPN</h1>
        <div style="font-size:12.5px; color:var(--muted);">Vlastní alternativa ke Cloudflare Tunnel & Tailscale bez veřejné IP adresy</div>
      </div>
      <div style="display:flex; gap:8px;">
        <a href="/my-pc" class="btn">Moje PC</a>
        <a href="/desktop" class="btn">OS Desktop</a>
        <a href="/" class="btn">OMV Panel</a>
        <button class="btn btn-primary" onclick="loadTunnels()">Obnovit</button>
      </div>
    </div>

    <div class="panel">
      <h3 style="margin:0 0 10px;">Aktivní HTTP/HTTPS Edge Tunely (lokální weby, Ollama AI, Docker z vašeho PC)</h3>
      <div id="tunnels-wrap"></div>
    </div>

    <div class="panel">
      <h3 style="margin:0 0 10px;">Jak používat Edge Tunely & Zero-Trust TCP/RDP Mesh</h3>
      <ul style="color:var(--muted); line-height:1.8; margin:0; padding-left:18px;">
        <li><strong>Edge HTTPS Tunnel:</strong> V <code>VaultGrid-Agent.exe</code> přidejte lokální službu (např. slug <code>muj-web</code> -> <code>http://127.0.0.1:3000</code>). Okamžitě poběží veřejně na <code>/t/muj-web/</code>!</li>
        <li><strong>Zero-Trust TCP / RDP Mesh (Tailscale režim):</strong> Na notebooku v kavárně v <code>VaultGrid-Agent.exe</code> zadejte cílové PC, vzdálenou adresu v domácí síti (např. <code>127.0.0.1:3389</code> pro Vzdálenou plochu nebo <code>192.168.1.1:80</code> pro router/NAS) a lokální port <code>13389</code> -> připojíte se bez otevírání portů na routeru!</li>
        <li><strong>Virtuální disk V:\:</strong> V agentovi klikněte na <em>Připojit Virtuální disk V:\</em> — uvidíte všechny cloudové soubory v Průzkumníku s 0 MB obsazeného SSD (stahují se až při otevření).</li>
      </ul>
    </div>
  </div>

  <script>
    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    async function loadTunnels() {
      const d = await (await fetch('/api/tunnels/list')).json();
      const rows = d.tunnels || [];
      document.getElementById('tunnels-wrap').innerHTML = rows.length ? `<table>
        <thead><tr><th>Slug</th><th>PC Agent</th><th>Lokální cíl na PC</th><th>Režim</th><th>Veřejná URL</th></tr></thead>
        <tbody>${rows.map(t => `<tr>
          <td><strong>${esc(t.slug)}</strong></td>
          <td class="mono">${esc(t.pc_name)}</td>
          <td class="mono">${esc(t.target)}</td>
          <td><span class="pill">${t.public ? 'VEŘEJNÝ' : 'SOUKROMÝ'}</span></td>
          <td><a class="btn btn-primary" style="padding:4px 10px; font-size:11.5px;" href="/t/${encodeURIComponent(t.slug)}/" target="_blank">/t/${esc(t.slug)}/</a></td>
        </tr>`).join('')}</tbody>
      </table>` : '<div style="color:var(--muted);">Žádný Edge Tunnel zatím není aktivní. Přidejte ho v VaultGrid-Agent.exe!</div>';
    }
    loadTunnels();
  </script>
</body>
</html>
"""


def register_edge_tunnel(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    resolve_api_token = ctx["resolve_api_token"]

    @router.get("/tunnels", response_class=HTMLResponse)
    def tunnels_page(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(TUNNELS_HTML.replace("__INSTANCE__", html.escape(STATE["config"].get("instance_name", "VaultGrid"))))

    @router.get("/api/tunnels/list")
    def list_tunnels(request: Request):
        u = require_user(request)
        out = []
        for aid, a in PC_AGENTS.items():
            if u.get("role") not in ("admin", "superadmin") and a["owner"].lower() != u["username"].lower():
                continue
            for t in (a.get("stats") or {}).get("tunnels", []):
                if t.get("slug") and t.get("target"):
                    out.append({
                        "agent_id": aid,
                        "pc_name": a["pc_name"],
                        "slug": t["slug"],
                        "target": t["target"],
                        "public": bool(t.get("public", True)),
                    })
        return {"ok": True, "tunnels": out}

    # --- 1. EDGE HTTPS REVERSE TUNNEL (/t/{slug}/...) ---
    @router.api_route("/t/{slug}", methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"])
    @router.api_route("/t/{slug}/{subpath:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"])
    async def edge_http_tunnel(slug: str, request: Request, subpath: str = ""):
        clean_slug = slug.strip().lower()
        matched_agent = None
        matched_tunnel = None
        for a in PC_AGENTS.values():
            for t in (a.get("stats") or {}).get("tunnels", []):
                if str(t.get("slug", "")).strip().lower() == clean_slug:
                    matched_agent = a
                    matched_tunnel = t
                    break
            if matched_agent:
                break

        if not matched_agent or not matched_tunnel:
            raise HTTPException(status_code=404, detail=f"Edge Tunnel '{slug}' není online")

        if not matched_tunnel.get("public", True):
            u = current_user(request)
            if not u or (u.get("role") not in ("admin", "superadmin") and matched_agent["owner"].lower() != u["username"].lower()):
                raise HTTPException(status_code=403, detail="Tento Edge Tunnel je soukromý (vyžaduje přihlášení)")

        body_bytes = await request.body()
        req_id = uuid.uuid4().hex[:10]
        fut = asyncio.get_running_loop().create_future()
        matched_agent["pending"][req_id] = fut

        fwd_headers = {
            k: v for k, v in request.headers.items()
            if k.lower() not in ("host", "content-length", "connection", "accept-encoding")
        }
        payload = {
            "req_id": req_id,
            "cmd": "http_proxy",
            "target": matched_tunnel["target"].rstrip("/"),
            "method": request.method,
            "path": "/" + subpath if subpath else "/",
            "query": str(request.url.query or ""),
            "headers": fwd_headers,
            "body_b64": base64.b64encode(body_bytes).decode("ascii") if body_bytes else "",
        }
        try:
            await matched_agent["ws"].send_text(json.dumps(payload))
            res = await asyncio.wait_for(fut, timeout=30.0)
        finally:
            matched_agent["pending"].pop(req_id, None)

        if not res.get("ok"):
            raise HTTPException(status_code=502, detail=res.get("error", "Chyba lokální služby na PC"))

        resp_body = base64.b64decode(res.get("body_b64", ""))
        resp_headers = {
            k: v for k, v in (res.get("headers") or {}).items()
            if k.lower() not in ("content-length", "transfer-encoding", "connection", "content-encoding")
        }
        return Response(content=resp_body, status_code=int(res.get("status", 200)), headers=resp_headers)

    # --- 2. ZERO-TRUST MESH TCP/RDP RELAY ---
    @router.websocket("/ws/tcp-relay")
    async def ws_tcp_relay(websocket: WebSocket):
        token = websocket.query_params.get("token", "")
        owner = resolve_api_token(f"Bearer {token}") if token else None
        target_agent_id = websocket.query_params.get("target_agent", "")
        host = websocket.query_params.get("host", "127.0.0.1")
        port = int(websocket.query_params.get("port", "3389"))

        agent = PC_AGENTS.get(target_agent_id)
        if not owner or not agent or agent["owner"].lower() != owner.lower():
            await websocket.close(code=4003)
            return

        await websocket.accept()
        conn_id = uuid.uuid4().hex[:10]
        ready_fut = asyncio.get_running_loop().create_future()
        TCP_PAIRS[conn_id] = {"client_ws": websocket, "target_ws": None, "ready": ready_fut}

        try:
            await agent["ws"].send_text(json.dumps({
                "req_id": uuid.uuid4().hex[:8],
                "cmd": "tcp_open",
                "conn_id": conn_id,
                "host": host,
                "port": port,
            }))
            target_ws: WebSocket = await asyncio.wait_for(ready_fut, timeout=15.0)

            async def pipe(src: WebSocket, dst: WebSocket):
                try:
                    while True:
                        data = await src.receive_bytes()
                        await dst.send_bytes(data)
                except Exception:
                    pass

            await asyncio.gather(pipe(websocket, target_ws), pipe(target_ws, websocket))
        except Exception:
            pass
        finally:
            pair = TCP_PAIRS.pop(conn_id, None)
            if pair:
                for w in (pair.get("client_ws"), pair.get("target_ws")):
                    if w:
                        try:
                            await w.close()
                        except Exception:
                            pass

    @router.websocket("/ws/tcp-target")
    async def ws_tcp_target(websocket: WebSocket):
        token = websocket.query_params.get("token", "")
        owner = resolve_api_token(f"Bearer {token}") if token else None
        conn_id = websocket.query_params.get("conn_id", "")
        pair = TCP_PAIRS.get(conn_id)
        if not owner or not pair:
            await websocket.close(code=4004)
            return
        await websocket.accept()
        pair["target_ws"] = websocket
        if not pair["ready"].done():
            pair["ready"].set_result(websocket)
        try:
            while conn_id in TCP_PAIRS:
                await asyncio.sleep(1.0)
        except WebSocketDisconnect:
            pass

    app.include_router(router)
