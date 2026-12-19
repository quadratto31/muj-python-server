import os
from typing import Dict, Any
from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse

DIAG_JS = r"""
<script id="vg-diag-probe">
window._vgLastErr = 'none';
window.addEventListener('error', function(ev) {
  window._vgLastErr = ev.message + ' (L' + ev.lineno + ')';
});
setTimeout(function() {
  var msg = [];
  msg.push('cssInjected=' + (document.getElementById('vg-unified-v3') ? 'YES' : 'NO'));
  msg.push('overlayInjected=' + (document.getElementById('vg-omnibar-overlay') ? 'YES' : 'NO'));
  msg.push('initFn=' + (typeof initVaultGridV3UI));
  msg.push('hubs=' + document.querySelectorAll('.vg-hub-btn').length);
  msg.push('oldNav=' + document.querySelectorAll('.nav-btn').length);
  msg.push('omniBtn=' + (document.querySelector('.vg-v3-omnibar-btn') ? 'YES' : 'NO'));
  msg.push('lastErr=' + window._vgLastErr);
  var bar = document.createElement('div');
  bar.style.cssText = 'position:fixed;bottom:10px;left:10px;z-index:99999;background:#111827;color:#38bdf8;border:1px solid #38bdf8;padding:8px 12px;border-radius:10px;font-family:monospace;font-size:12px;max-width:95vw;';
  bar.textContent = 'DIAG: ' + msg.join(' | ');
  document.body.appendChild(bar);
}, 1200);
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

        u_txt = ""
        if os.path.exists("app/vaultgrid_unified_core.py"):
            with open("app/vaultgrid_unified_core.py", "r", encoding="utf-8") as uf:
                u_txt = uf.read()

        return JSONResponse({
            "app_files": app_files,
            "middlewares_count": len(mws),
            "middlewares": mws,
            "main_py_lines": len(main_txt.splitlines()),
            "main_body_close_count": main_txt.count("</body>"),
            "has_nav_injector_file": os.path.exists("app/nav_injector.py"),
            "has_unified_core_file": os.path.exists("app/vaultgrid_unified_core.py"),
            "unified_has_init_fn": "initVaultGridV3UI" in u_txt,
            "unified_has_omnibar": "vg-omnibar-overlay" in u_txt,
            "unified_lines": len(u_txt.splitlines()),
        })

    app.include_router(router)
