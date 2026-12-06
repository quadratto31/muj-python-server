from typing import Dict, Any
from fastapi import Request, Response


def register_nav_injector(app, ctx: Dict[str, Any]) -> None:
    LINKS = [
        ("OS Desktop", "/desktop", "btn btn-sm btn-primary", ""),
        ("Pocket", "/pocket", "btn btn-sm", ""),
        ("Moje PC", "/my-pc", "btn btn-sm", ""),
        ("Fotky", "/photos", "btn btn-sm", ""),
        ("Tunely & VPN", "/tunnels", "btn btn-sm", ""),
        ("Návody", "/guides", "btn btn-sm", ""),
        ("Status", "/status", "btn btn-sm", ' target="_blank"'),
        ("Stáhnout .EXE", "/api/agent/download-exe", "btn btn-sm btn-primary", ""),
    ]

    @app.middleware("http")
    async def vg_inject_topbar_links(request: Request, call_next):
        response = await call_next(request)
        if request.url.path == "/" and "text/html" in (response.headers.get("content-type") or ""):
            body = b"".join([chunk async for chunk in response.body_iterator])
            txt = body.decode("utf-8", errors="ignore")
            anchor = '<button class="btn btn-sm" onclick="goView(\'vaultai\')">'
            if anchor in txt:
                inject = "".join(
                    f'<a class="{cls}" href="{href}"{extra}>{label}</a>'
                    for label, href, cls, extra in LINKS
                    if f'href="{href}"' not in txt
                )
                if inject:
                    txt = txt.replace(anchor, inject + anchor, 1)
            headers = {k: v for k, v in response.headers.items() if k.lower() != "content-length"}
            return Response(content=txt.encode("utf-8"), status_code=response.status_code, headers=headers, media_type="text/html")
        return response
