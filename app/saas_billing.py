import os
import hmac
import json
import html
import uuid
import time
import hashlib
import urllib.request
import urllib.parse
import urllib.error
from typing import Dict, Any, List
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse

PLAN_PRICES_CZK = {
    "free": 0,
    "pro": 199,
    "business": 599,
    "nxt_school": 990,
    "enterprise": 2490,
}

VAULTSTORE_CATALOG: List[Dict[str, Any]] = [
    {
        "id": "vault_invoices",
        "name": "Fakturace & PDF Generátor",
        "category": "Byznys",
        "desc": "Vystavování profesionálních faktur s automatickým uložením do VFS.",
        "version": "1.2.0",
    },
    {
        "id": "vault_analytics",
        "name": "VaultSites Analytics",
        "category": "Web",
        "desc": "Sledování návštěvnosti vašich živých webů na /p/{slug}/.",
        "version": "1.0.4",
    },
    {
        "id": "vault_bot",
        "name": "Discord / Telegram Notifier",
        "category": "Automatizace",
        "desc": "Okamžité zprávy o uploadu, přihlášení a zálohách přes webhook.",
        "version": "1.1.0",
    },
    {
        "id": "vault_photos_ai",
        "name": "VaultPhotos AI Třídění",
        "category": "Média",
        "desc": "Automatické tagování nahraných fotografií podle názvů a data.",
        "version": "1.0.2",
    },
    {
        "id": "vault_git_bridge",
        "name": "Git Webhook Bridge",
        "category": "Vývoj",
        "desc": "Automatická synchronizace statických webů z GitHubu do VaultSites.",
        "version": "1.0.0",
    },
]


def _send_welcome_email(to_email: str, instance_name: str, base_url: str, plan: str, add_audit) -> str:
    resend_key = os.getenv("RESEND_API_KEY", "").strip()
    mail_from = os.getenv("MAIL_FROM", "VaultGrid OS <onboarding@resend.dev>").strip()
    if not to_email:
        return "E-mail nevyplněn"
    setup_link = f"{base_url.rstrip('/')}/setup"
    subject = f"Váš cloud {instance_name} je připraven! (VaultGrid OS)"
    html_body = (
        f"<h2>Vítejte ve VaultGrid OS!</h2>"
        f"<p>Váš izolovaný cloudový server <strong>{html.escape(instance_name)}</strong> (tarif <strong>{html.escape(plan.upper())}</strong>) byl úspěšně založen.</p>"
        f"<p>Počkejte prosím cca 1–2 minuty na první start serveru a poté dokončete 6krokového průvodce nastavením:</p>"
        f"<p><a href='{html.escape(setup_link)}' style='padding:12px 20px;background:#38bdf8;color:#070b12;text-decoration:none;border-radius:8px;font-weight:bold;'>Spustit průvodce nastavením (/setup)</a></p>"
        f"<p>Adresa serveru: {html.escape(base_url)}</p>"
    )
    if not resend_key:
        add_audit("billing", "EMAIL_PREVIEW", "INFO", f"Simulovaný uvítací e-mail pro {to_email} -> {setup_link}")
        return f"Simulováno (přidej RESEND_API_KEY pro ostré odeslání na {to_email})"

    try:
        payload = {"from": mail_from, "to": [to_email], "subject": subject, "html": html_body}
        req = urllib.request.Request(
            "https://api.resend.com/emails",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Authorization": f"Bearer {resend_key}", "Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            resp.read()
        add_audit("billing", "EMAIL_SENT", "INFO", f"Uvítací e-mail odeslán na {to_email}")
        return f"Odesláno na {to_email}"
    except Exception as exc:
        add_audit("billing", "EMAIL_ERROR", "WARN", str(exc))
        return f"Chyba odeslání e-mailu: {exc}"


def _verify_stripe_sig(payload_bytes: bytes, sig_header: str, secret: str) -> bool:
    if not secret:
        return True
    try:
        parts = dict(item.split("=", 1) for item in sig_header.split(",") if "=" in item)
        ts = parts.get("t", "")
        v1 = parts.get("v1", "")
        signed = f"{ts}.".encode("utf-8") + payload_bytes
        expected = hmac.new(secret.encode("utf-8"), signed, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected.encode("utf-8"), v1.encode("utf-8"))
    except Exception:
        return False


def register_saas_billing(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    PLANS = ctx["PLANS"]
    IS_MASTER_NODE = ctx["IS_MASTER_NODE"]
    save_state = ctx["save_state"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]
    require_user = ctx["require_user"]
    _provision_node_core = ctx["_provision_node_core"]
    _ensure_folder_path = ctx["_ensure_folder_path"]
    supabase = ctx["supabase"]

    @router.post("/api/billing/create-checkout")
    async def create_checkout(request: Request):
        if not IS_MASTER_NODE:
            raise HTTPException(status_code=403, detail="Billing běží pouze na Master serveru")
        body = await request.json()
        node_id = (body.get("node_id") or f"node-{uuid.uuid4().hex[:5]}").strip().lower()
        instance_name = (body.get("instance_name") or f"VaultGrid ({node_id})").strip()
        plan = body.get("plan", "pro") if body.get("plan") in PLANS else "pro"
        email = (body.get("customer_email") or "").strip()
        success_url = (body.get("success_url") or str(request.base_url).rstrip("/") + "/?checkout=ok").strip()
        cancel_url = (body.get("cancel_url") or str(request.base_url).rstrip("/") + "/?checkout=cancel").strip()

        price_czk = PLAN_PRICES_CZK.get(plan, 199)
        stripe_key = os.getenv("STRIPE_SECRET_KEY", "").strip()

        # Free tarif nebo testovací Demo režim (bez Stripe klíče) založí server okamžitě
        if price_czk == 0 or not stripe_key:
            prov = _provision_node_core(node_id, instance_name, "", plan)
            mail_status = _send_welcome_email(email, instance_name, prov["base_url"], plan, add_audit)
            return {
                "ok": True,
                "mode": "free" if price_czk == 0 else "demo_sandbox",
                "node_id": prov["node_id"],
                "base_url": prov["base_url"],
                "setup_url": f"{prov['base_url']}/setup",
                "render_status": prov["render_status"],
                "email_status": mail_status,
                "checkout_url": f"{prov['base_url']}/setup",
            }

        # Ostrý / Testovací Stripe Checkout přes HTTPS API (bez nutnosti knihovny stripe)
        form_data = urllib.parse.urlencode({
            "mode": "subscription",
            "success_url": success_url + f"&node_id={urllib.parse.quote(node_id)}",
            "cancel_url": cancel_url,
            "customer_email": email,
            "line_items[0][price_data][currency]": "czk",
            "line_items[0][price_data][unit_amount]": str(price_czk * 100),
            "line_items[0][price_data][recurring][interval]": "month",
            "line_items[0][price_data][product_data][name]": f"VaultGrid OS — {PLANS[plan]['name']}",
            "line_items[0][quantity]": "1",
            "metadata[node_id]": node_id,
            "metadata[instance_name]": instance_name,
            "metadata[plan]": plan,
            "metadata[customer_email]": email,
        }).encode("utf-8")

        try:
            req = urllib.request.Request(
                "https://api.stripe.com/v1/checkout/sessions",
                data=form_data,
                headers={"Authorization": f"Bearer {stripe_key}", "Content-Type": "application/x-www-form-urlencoded"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                sess = json.loads(resp.read().decode("utf-8"))
                return {"ok": True, "mode": "stripe", "checkout_url": sess.get("url"), "session_id": sess.get("id")}
        except urllib.error.HTTPError as he:
            raise HTTPException(status_code=400, detail=f"Stripe chyba: {he.read().decode('utf-8', errors='replace')}")
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc))

    @router.post("/api/billing/stripe-webhook")
    async def stripe_webhook(request: Request):
        raw = await request.body()
        sig = request.headers.get("Stripe-Signature", "")
        wh_secret = os.getenv("STRIPE_WEBHOOK_SECRET", "").strip()
        if not _verify_stripe_sig(raw, sig, wh_secret):
            raise HTTPException(status_code=400, detail="Neplatný Stripe podpis")

        event = json.loads(raw.decode("utf-8"))
        etype = event.get("type", "")
        obj = event.get("data", {}).get("object", {})
        meta = obj.get("metadata") or {}

        if etype == "checkout.session.completed":
            nid = meta.get("node_id")
            if nid:
                inst = meta.get("instance_name") or f"VaultGrid ({nid})"
                plan = meta.get("plan") or "pro"
                email = meta.get("customer_email") or (obj.get("customer_details") or {}).get("email", "")
                prov = _provision_node_core(nid, inst, "", plan)
                _send_welcome_email(email, inst, prov["base_url"], plan, add_audit)
                add_audit("stripe", "SUBSCRIPTION_CREATED", "INFO", f"Platba OK -> uzel {nid} ({plan})")

        elif etype in ("customer.subscription.deleted", "invoice.payment_failed"):
            nid = meta.get("node_id")
            if nid and nid in STATE.get("fleet_nodes", {}):
                STATE["fleet_nodes"][nid]["status"] = "suspended"
                if supabase:
                    try:
                        supabase.table("fleet_nodes").update({"status": "suspended"}).eq("node_id", nid).execute()
                    except Exception:
                        pass
                add_audit("stripe", "NODE_SUSPENDED", "WARN", f"Pozastaven uzel {nid} ({etype})")
                save_state(STATE, sync_hf=True)

        return {"received": True}

    # --- VAULTSTORE APP STORE ---
    @router.get("/api/store/catalog")
    def store_catalog(request: Request):
        require_user(request)
        installed = set(STATE.get("store_installed", []))
        return {
            "ok": True,
            "catalog": [{**app_item, "installed": app_item["id"] in installed} for app_item in VAULTSTORE_CATALOG],
        }

    @router.post("/api/store/toggle")
    async def store_toggle(request: Request):
        u = require_user(request)
        app_id = str((await request.json()).get("app_id") or "")
        inst = STATE.setdefault("store_installed", [])
        if app_id in inst:
            inst.remove(app_id)
            state_txt = "odinstalován"
        else:
            inst.append(app_id)
            state_txt = "nainstalován"
        add_audit(u["username"], "VAULTSTORE", "INFO", f"Plugin {app_id} {state_txt}")
        save_state(STATE, sync_hf=True)
        return {"ok": True, "installed": app_id in inst}

    @router.post("/api/store/invoice-gen")
    async def store_invoice_gen(request: Request):
        u = require_user(request)
        body = await request.json()
        inv_no = (body.get("number") or f"FV-{int(time.time()) % 100000}").strip()
        client = (body.get("client") or "Zákazník s.r.o.").strip()
        amount = float(body.get("amount") or 1990)
        desc = (body.get("desc") or "Cloudové služby VaultGrid OS").strip()
        inv_html = f"""<!DOCTYPE html>
<html lang="cs"><head><meta charset="UTF-8"><title>Faktura {html.escape(inv_no)}</title>
<style>body{{font-family:system-ui,sans-serif;max-width:760px;margin:40px auto;padding:30px;border:1px solid #cbd5e1;border-radius:12px;color:#0f172a;}}
.top{{display:flex;justify-content:space-between;border-bottom:2px solid #0f172a;padding-bottom:14px;margin-bottom:20px;}}
table{{width:100%;border-collapse:collapse;margin:20px 0;}}th,td{{padding:10px;border-bottom:1px solid #e2e8f0;text-align:left;}}</style></head>
<body><div class="top"><div><h1 style="margin:0;">FAKTURA {html.escape(inv_no)}</h1><div>Dodavatel: {html.escape(STATE['config'].get('instance_name','VaultGrid'))}</div></div>
<div style="text-align:right;"><div>Datum: {now_iso()[:10]}</div><div>Odběratel: <strong>{html.escape(client)}</strong></div></div></div>
<table><thead><tr><th>Položka</th><th>Cena</th></tr></thead><tbody><tr><td>{html.escape(desc)}</td><td><strong>{amount:.2f} Kč</strong></td></tr></tbody></table>
<h2 style="text-align:right;">Celkem k úhradě: {amount:.2f} Kč</h2></body></html>"""

        fid = f"file_{uuid.uuid4().hex[:8]}"
        fname = f"Faktura_{inv_no}.html"
        pid = _ensure_folder_path("/Faktury")
        STATE["files"].append({
            "id": fid, "name": fname, "type": "file", "mime": "text/html", "parent_id": pid,
            "slug": fname.lower().rsplit(".", 1)[0], "locked": False, "encrypted": False, "trashed": False,
            "acl": "private", "allowed_users": [], "tags": ["faktura"], "share_token": uuid.uuid4().hex[:10],
            "size_bytes": len(inv_html.encode("utf-8")), "versions": [], "inline_content": inv_html,
            "created_at": now_iso(), "updated_at": now_iso(),
        })
        add_audit(u["username"], "INVOICE_CREATED", "INFO", f"Vystavena faktura {fname}")
        save_state(STATE, sync_hf=True)
        return {"ok": True, "file_id": fid, "filename": fname, "url": f"/api/files/raw/{fid}"}

    app.include_router(router)
