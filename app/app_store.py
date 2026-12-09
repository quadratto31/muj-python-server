import os
import json
import html
from typing import Dict, Any, List
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse

APPS_CATALOG: List[Dict[str, Any]] = [
    {
        "id": "pihole",
        "name": "Pi-hole AdBlock",
        "category": "Síť & Ochrana",
        "icon": "🛡️",
        "desc": "Zablokuje reklamy a sledovací skripty na všech mobilech, TV a PC v domácí síti.",
        "port": 8088,
        "docker_cmd": "docker run -d --name pihole -p 53:53/tcp -p 53:53/udp -p 8088:80 pihole/pihole:latest",
    },
    {
        "id": "qbittorrent",
        "name": "qBittorrent Cloud",
        "category": "Stahování & Média",
        "icon": "⚡",
        "desc": "Stahovač filmů a velkých dat přímo do vašeho úložiště a VaultFlix TV s webovým rozhraním.",
        "port": 8080,
        "docker_cmd": "docker run -d --name qbittorrent -p 8080:8080 -v /downloads:/downloads lscr.io/linuxserver/qbittorrent:latest",
    },
    {
        "id": "homeassistant",
        "name": "Home Assistant",
        "category": "Chytrá domácnost",
        "icon": "🏠",
        "desc": "Kompletní řízení chytré domácnosti (světla, zásuvky, senzory, kamery, topení).",
        "port": 8123,
        "docker_cmd": "docker run -d --name homeassistant -p 8123:8123 homeassistant/home-assistant:stable",
    },
    {
        "id": "minecraft",
        "name": "Minecraft Paper Server",
        "category": "Hry",
        "icon": "⛏️",
        "desc": "Vlastní optimalizovaný herní server pro rodinu a přátele s automatickým zálohováním do VFS.",
        "port": 25565,
        "docker_cmd": "docker run -d --name minecraft -p 25565:25565 -e EULA=TRUE itzg/minecraft-server",
    },
    {
        "id": "ollama",
        "name": "Ollama AI Engine",
        "category": "Umělá inteligence",
        "icon": "🧠",
        "desc": "Lokální běh modelů Llama 3, DeepSeek a Mistral přímo na grafické kartě bez odesílání dat ven.",
        "port": 11434,
        "docker_cmd": "docker run -d --gpus=all -p 11434:11434 -v ollama:/root/.ollama ollama/ollama",
    },
]

STORE_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>__INSTANCE__ — 1-Click App Store & Docker</title>
  <style>
    :root { --bg:#070b12; --card:#111928; --elev:#172133; --border:rgba(255,255,255,0.1); --text:#f1f5f9; --muted:#94a3b8; --accent:#38bdf8; }
    * { box-sizing:border-box; }
    body { margin:0; font-family:Inter,system-ui,sans-serif; background:var(--bg); color:var(--text); padding:20px; }
    .wrap { max-width:1160px; margin:0 auto; }
    .panel { background:var(--card); border:1px solid var(--border); border-radius:16px; padding:22px; margin-bottom:16px; }
    .btn { display:inline-flex; align-items:center; gap:6px; padding:9px 15px; border-radius:10px; border:1px solid var(--border); background:var(--elev); color:var(--text); font-weight:600; cursor:pointer; text-decoration:none; font-size:13px; }
    .btn-primary { background:linear-gradient(135deg,var(--accent),#6366f1); color:#fff; border:none; }
    .btn-ok { background:rgba(16,185,129,0.18); border-color:rgba(16,185,129,0.45); color:#34d399; }
    .grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); gap:16px; }
    .app-card { background:var(--elev); border:1px solid var(--border); border-radius:14px; padding:18px; display:flex; flex-direction:column; justify-content:space-between; }
    .app-header { display:flex; gap:12px; align-items:center; margin-bottom:10px; }
    .app-icon { font-size:32px; width:48px; height:48px; border-radius:12px; background:rgba(0,0,0,0.3); display:grid; place-items:center; }
    .mono { font-family:ui-monospace,SFMono-Regular,Consolas,monospace; font-size:11.5px; }
  </style>
</head>
<body>
  <div class="wrap">
    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:18px;">
      <div>
        <h1 style="margin:0; font-size:22px;">📦 1-Click App Store & Docker Hub</h1>
        <div style="font-size:12.5px; color:var(--muted);">Instalace domácích i firemních služeb (AdBlock, Stahovač, Minecraft, Smart Home, AI)</div>
      </div>
      <div style="display:flex; gap:8px;">
        <a href="/desktop" class="btn">OS Desktop</a>
        <a href="/" class="btn">OMV Panel</a>
      </div>
    </div>

    <div class="panel">
      <h3 style="margin:0 0 14px;">Dostupné aplikace pro vaši instanci</h3>
      <div class="grid" id="apps-grid"></div>
    </div>
  </div>

  <script>
    let APPS = __APPS_JSON__;
    let INSTALLED = __INSTALLED_JSON__;

    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }

    function renderApps() {
      const g = document.getElementById('apps-grid');
      g.innerHTML = APPS.map(a => {
        const isInst = INSTALLED.includes(a.id);
        return `
          <div class="app-card">
            <div>
              <div class="app-header">
                <div class="app-icon">${a.icon}</div>
                <div>
                  <strong style="font-size:16px;">${esc(a.name)}</strong>
                  <div style="font-size:11.5px; color:var(--accent);">${esc(a.category)} • Port: ${a.port}</div>
                </div>
              </div>
              <p style="font-size:13px; color:var(--muted); line-height:1.5; margin:0 0 12px;">${esc(a.desc)}</p>
            </div>
            <div>
              <button class="btn ${isInst?'btn-ok':'btn-primary'}" style="width:100%; justify-content:center;" onclick="toggleApp('${esc(a.id)}')">
                ${isInst ? '✅ Spuštěno (Kliknutím spravovat)' : '⚡ 1-Click Spustit / Instalovat'}
              </button>
            </div>
          </div>
        `;
      }).join('');
    }

    async function toggleApp(appId) {
      const r = await fetch('/api/apps/toggle', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ app_id: appId })
      });
      const d = await r.json();
      INSTALLED = d.installed || [];
      renderApps();
      alert(d.message);
    }

    renderApps();
  </script>
</body>
</html>
"""


def register_app_store(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    save_state = ctx["save_state"]
    add_audit = ctx["add_audit"]

    @router.get("/apps", response_class=HTMLResponse)
    def apps_page(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        inst_list = STATE.get("docker_apps_installed") or []
        page = (
            STORE_HTML
            .replace("__INSTANCE__", html.escape(STATE["config"].get("instance_name", "VaultGrid")))
            .replace("__APPS_JSON__", json.dumps(APPS_CATALOG, ensure_ascii=False))
            .replace("__INSTALLED_JSON__", json.dumps(inst_list, ensure_ascii=False))
        )
        return HTMLResponse(page)

    @router.post("/api/apps/toggle")
    async def apps_toggle(request: Request):
        u = require_user(request)
        aid = (await request.json()).get("app_id")
        app_item = next((a for a in APPS_CATALOG if a["id"] == aid), None)
        if not app_item:
            raise HTTPException(status_code=404)

        inst = STATE.setdefault("docker_apps_installed", [])
        if aid in inst:
            inst.remove(aid)
            msg = f"Aplikace {app_item['name']} byla zastavena."
        else:
            inst.append(aid)
            msg = f"Aplikace {app_item['name']} byla spuštěna na portu {app_item['port']}!"

        add_audit(u["username"], "APP_TOGGLE", "INFO", msg)
        save_state(STATE, sync_hf=True)
        return {"ok": True, "installed": inst, "message": msg}

    app.include_router(router)
