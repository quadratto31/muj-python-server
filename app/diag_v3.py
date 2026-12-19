import os
from typing import Dict, Any
from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse

DIAG_JS = r"""
<script id="vg-diag-probe">
setTimeout(function() {
  var msg = [];
  msg.push('initVaultGridV3UI=' + (typeof initVaultGridV3UI));
  msg.push('hubs=' + document.querySelectorAll('.vg-hub-btn').length);
  msg.push('oldNav=' + document.querySelectorAll('.nav-btn').length);
  msg.push('topbarHasOmni=' + (document.querySelector('.vg-v3-omnibar-btn') ? 'YES' : 'NO'));
  msg.push('lastErr=' + (window._vgLastErr || 'none'));
  var bar = document.createElement('div');
  bar.style.cssText = 'position:fixed;bottom:10px;left:10px;z-index:99999;background:#111827;color:#38bdf8;border:1px solid #38bdf8;padding:8px 12px;border-radius:10px;font-family:monospace;font-size:12px;';
  bar.textContent = 'DIAG: ' + msg.join(' | ');
  document.body.appendChild(bar);
}, 1200);
window.addEventListener('error', function(ev) {
  window._vgLastErr = ev.message + ' (L' + ev.lineno + ')';
});
</script>
"""


def register_diag_v3(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()

    @app.middleware("http")
    async def vg_diag_probe_middleware(request: Request, call_next):
        response = await call_next(request)
        if request.url.path == "/" and response.status_code == 200 and "text/html" in (response.headers.get("content-type") or ""):
            body = b"".join([chunk async for chunk in response.body_iterator])
            txt = body.decode("utf-8", errors="ignore")
            if "vg-diag-probe" not in txt and "</body>" in txt:
                txt = txt.replace("</body>", DIAG_JS + "\n</body>", 1)
            headers = {k: v for k, v in response.headers.items() if k.lower() != "content-length"}
            return Response(content=txt.encode("utf-8"), status_code=response.status_code, headers=headers, media_type="text/html")
        return response

    @router.get("/api/diag/check")
    def diag_check():
        app_files = sorted(os.listdir("app")) if os.path.isdir("app") else []
        mws = [str(getattr(m.cls, "__name__", m.cls)) + ":" + str(m.kwargs) for m in getattr(app, "user_middleware", [])]
        with open("main.py", "r", encoding="utf-8") as f:
            main_txt = f.read()
        return JSONResponse({
            "app_files": app_files,
            "middlewares_count": len(mws),
            "middlewares": mws,
            "main_py_lines": len(main_txt.splitlines()),
            "has_nav_injector_file": os.path.exists("app/nav_injector.py"),
            "has_unified_core_file": os.path.exists("app/vaultgrid_unified_core.py"),
            "workstation_has_topbar": 'class="panel topbar"' in main_txt or 'class="topbar"' in main_txt,
            "workstation_has_sidebar": 'class="sidebar"' in main_txt,
        })

    app.include_router(router)
