import html
import json
from typing import Dict, Any, List
from fastapi import APIRouter, Request, Response, HTTPException
from fastapi.responses import HTMLResponse

SEO_LANDING_TEMPLATE = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>__META_TITLE__</title>
  <meta name="description" content="__META_DESC__">
  <link rel="canonical" href="__CANONICAL_URL__">
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@400;700&display=swap" rel="stylesheet">
  
  <!-- SCHEMA.ORG STRUKTUROVANÁ DATA PRO GOOGLE -->
  <script type="application/ld+json">
  {
    "@context": "https://schema.org",
    "@type": "SoftwareApplication",
    "name": "__PRODUCT_NAME__",
    "operatingSystem": "Windows, Linux, Android, Web",
    "applicationCategory": "BusinessApplication, UtilitiesApplication",
    "offers": {
      "@type": "Offer",
      "price": "0",
      "priceCurrency": "CZK"
    },
    "aggregateRating": {
      "@type": "AggregateRating",
      "ratingValue": "4.9",
      "ratingCount": "128"
    },
    "description": "__META_DESC__"
  }
  </script>

  <style>
    :root {
      --bg:#04060d; --card:rgba(12,17,29,0.92); --border:rgba(255,255,255,0.09);
      --accent:#38bdf8; --ok:#10b981; --purple:#a855f7; --text:#f8fafc; --muted:#94a3b8;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0; font-family: 'Inter', -apple-system, sans-serif;
      background: var(--bg); color: var(--text); line-height: 1.65; font-size: 14.5px;
    }
    .mono { font-family: 'JetBrains Mono', monospace; }
    .wrap { max-width: 960px; margin: 0 auto; padding: 24px 20px 90px; }
    .top { display: flex; justify-content: space-between; align-items: center; padding: 10px 0 30px; border-bottom: 1px solid var(--border); margin-bottom: 30px; }
    .pill { display: inline-flex; align-items: center; gap: 5px; padding: 4px 12px; border-radius: 99px; font-size: 12px; font-weight: 700; background: rgba(56,189,248,0.14); color: var(--accent); border: 1px solid rgba(56,189,248,0.35); }
    .btn { display: inline-flex; align-items: center; justify-content: center; gap: 8px; padding: 12px 24px; border-radius: 12px; font-weight: 700; font-size: 14.5px; cursor: pointer; text-decoration: none; border: 1px solid var(--border); background: rgba(255,255,255,0.06); color: #fff; transition: 0.15s; }
    .btn:hover { background: rgba(255,255,255,0.12); transform: translateY(-1px); }
    .btn-primary { background: linear-gradient(135deg, var(--accent), #6366f1); border: none; box-shadow: 0 10px 30px rgba(56,189,248,0.3); }
    .hero { text-align: center; margin: 20px 0 50px; }
    .hero h1 { font-size: clamp(32px, 5vw, 54px); font-weight: 900; line-height: 1.1; margin: 18px 0; letter-spacing: -0.025em; }
    .grad { background: linear-gradient(135deg, var(--accent), var(--purple), var(--ok)); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
    .card { background: var(--card); border: 1px solid var(--border); border-radius: 20px; padding: 26px; margin-bottom: 22px; }
    .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
    @media (max-width: 760px) { .grid-2 { grid-template-columns: 1fr; } }
    .faq-q { font-weight: 700; font-size: 16px; margin: 0 0 6px; color: #fff; }
    .related-links { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 10px; }
    .r-link { padding: 6px 12px; border-radius: 8px; background: rgba(255,255,255,0.04); border: 1px solid var(--border); color: var(--accent); font-size: 12.5px; text-decoration: none; }
    footer { border-top: 1px solid var(--border); padding: 30px 20px; text-align: center; color: var(--muted); font-size: 13px; }
  </style>
</head>
<body>
  <div class="wrap">
    <header class="top">
      <a href="/" style="font-weight:900; font-size:18px; text-decoration:none; color:#fff; display:flex; align-items:center; gap:8px;">
        <span>⚡ VaultGrid OS</span>
        <span class="pill" style="font-size:10px;">TITAN</span>
      </a>
      <a class="btn btn-primary" href="/welcome" style="padding:8px 16px; font-size:13px;">Spustit Zdarma</a>
    </header>

    <article>
      <div class="hero">
        <span class="pill">__BADGE_TEXT__</span>
        <h1>__HERO_H1__</h1>
        <p style="font-size:17px; color:var(--muted); max-width:720px; margin:0 auto 28px;">__HERO_P__</p>
        <div style="display:flex; gap:10px; justify-content:center; flex-wrap:wrap;">
          <a class="btn btn-primary" href="/welcome">🚀 Založit účet za 10 sekund (0 Kč)</a>
          <a class="btn" href="/#kalkulacka">Kalkulačka úspor</a>
        </div>
      </div>

      <div class="card">
        <h2 style="font-size:22px; margin:0 0 14px;">Proč přejít z drahých placených řešení?</h2>
        <div class="grid-2">
          <div>__BENEFIT_LEFT__</div>
          <div>__BENEFIT_RIGHT__</div>
        </div>
      </div>

      <div class="card" style="border-color:rgba(56,189,248,0.4);">
        <h2 style="font-size:22px; margin:0 0 10px;">Srovnání nákladů a licencí</h2>
        <p style="color:var(--muted); margin:0 0 16px;">Jak si stojí VaultGrid OS v porovnání s běžnými komerčními produkty:</p>
        <div style="padding:16px; border-radius:12px; background:rgba(0,0,0,0.4); border:1px solid var(--border);">
          __COMPARISON_HTML__
        </div>
      </div>

      <div class="card">
        <h2 style="font-size:22px; margin:0 0 16px;">Často kladené otázky (FAQ)</h2>
        <div style="display:flex; flex-direction:column; gap:16px;">
          __FAQS_HTML__
        </div>
      </div>

      <div class="card">
        <h3 style="margin:0 0 8px; font-size:16px;">Související témata a alternativy</h3>
        <div class="related-links">
          __RELATED_LINKS_HTML__
        </div>
      </div>
    </article>
  </div>

  <footer>
    VaultGrid OS Titan — Nezávislá open-core cloudová platforma • <a href="/welcome" style="color:var(--accent); text-decoration:none;">Vytvořit soukromý cloud za 0 Kč</a>
  </footer>
</body>
</html>
"""

# MATICE TÉMAT A PROGRAMATICKÝCH KLÍČOVÝCH SLOV
SEO_TOPICS = {
    "alternativa-teamviewer": {
        "title": "Nejlepší alternativa k TeamVieweru zdarma bez limitu | VaultGrid",
        "desc": "Hledáte alternativu k TeamVieweru bez 5minutového limitu komerčního použití? VaultGrid nabízí 60 FPS P2P WebRTC vzdálenou plochu, Wake-on-LAN a přenos souborů za 0 Kč.",
        "badge": "100% BEZ ČASOVÉHO OMEZENÍ • P2P WEBRTC",
        "h1": "Zapomeňte na odpojování.<br><span class=\"grad\">Alternativa k TeamVieweru</span> za 0 Kč.",
        "p": "Žádné hlášky o detekci komerčního použití po 5 minutách. Přímé spojení PC ↔ prohlížeč s latencí pod 20 ms a herním režimem.",
        "benefit_left": "<h4 style='color:#38bdf8;margin:0 0 6px;'>60 FPS & Herní latence</h4><p style='color:#94a3b8;font-size:13.5px;margin:0;'>Díky WebRTC H.264/VP8 streamu a oddělenému kanálu pro myš a klávesnici můžete na dálku nejen pracovat, ale i hrát PC hry z mobilu.</p>",
        "benefit_right": "<h4 style='color:#34d399;margin:0 0 6px;'>SOS Pomoc jedním odkazem</h4><p style='color:#94a3b8;font-size:13.5px;margin:0;'>Pošlete rodičům nebo klientovi jednorázový odkaz. Bez instalace a bez registrace jim okamžitě vidíte obrazovku a pomůžete.</p>",
        "comp": "<div style='display:flex;justify-content:space-between;'><span>TeamViewer Business:</span><strong style='color:#f87171;'>~8 400 Kč / rok</strong></div><div style='display:flex;justify-content:space-between;margin-top:6px;'><span>VaultGrid OS:</span><strong style='color:#34d399;'>0 Kč doživotně</strong></div>",
        "faqs": [
            ("Funguje to i přes firewall a domácí router?", "Ano, vestavěný signalling a STUN/TURN technologie automaticky navážou přímé spojení i přes běžné domácí firewally bez nutnosti veřejné IP adresy."),
            ("Je nutné na vzdálený počítač instalovat aplikaci?", "Pro plné ovládání myší stačí spustit lehký VaultGrid-Agent.exe bez instalace. Pro základní pomoc stačí pouhý webový prohlížeč.")
        ]
    },
    "alternativa-google-drive": {
        "title": "Soukromá alternativa ke Google Drive s diskem V:\\ | VaultGrid",
        "desc": "Zrušte drahé předplatné Google One a Dropboxu. VaultGrid připojí virtuální disk V:\\ přímo do Průzkumníku Windows s 0 MB na SSD a 4MB delta synchronizací.",
        "badge": "ON-DEMAND DISK V:\\ • 0 MB NA SSD",
        "h1": "Váš vlastní Google Drive.<br><span class=\"grad\">Přímo jako disk V:\\</span> bez poplatků.",
        "p": "Přehrávejte 30GB filmy a pracujte s projekty bez zabírání místa na vašem notebooku. Soubory se stahují až ve chvíli, kdy je otevřete.",
        "benefit_left": "<h4 style='color:#38bdf8;margin:0 0 6px;'>4 MB Block Delta Sync</h4><p style='color:#94a3b8;font-size:13.5px;margin:0;'>Změníte 1 řádek v 10GB archivu? VaultGrid nepřenáší celý soubor znovu, ale nahraje pouze změněný 4MB blok.</p>",
        "benefit_right": "<h4 style='color:#34d399;margin:0 0 6px;'>WORM Anti-Ransomware</h4><p style='color:#94a3b8;font-size:13.5px;margin:0;'>Neměnné časové snímky chrání vaše data. Virus ve Windows nedokáže soubory v cloudovém trezoru smazat ani zašifrovat.</p>",
        "comp": "<div style='display:flex;justify-content:space-between;'><span>Google One / Dropbox 2TB:</span><strong style='color:#f87171;'>~3 000 Kč / rok</strong></div><div style='display:flex;justify-content:space-between;margin-top:6px;'><span>VaultGrid Cloud:</span><strong style='color:#34d399;'>0 Kč (neomezeno s vlastním PC)</strong></div>",
        "faqs": [
            ("Jak funguje virtuální disk ve Windows?", "VaultGrid Agent se integruje přímo do systému. V Tento počítač vidíte disk V:\\ a procházíte soubory stejně jako na běžném disku."),
            ("Kde jsou data uložena?", "Data můžete mít v bezplatném hybridním úložišti nebo na vlastním připojeném disku doma (BYOS).")
        ]
    },
    "jak-udelat-nas-ze-stareho-pc": {
        "title": "Jak udělat domácí NAS cloud ze starého PC zdarma | VaultGrid Carbon",
        "desc": "Nevyhazujte starý notebook ani stolní PC. S VaultGrid Carbon proměníte jakýkoli 8 let starý počítač v tichý soukromý NAS cloud s přístupem odkudkoli na 1 příkaz.",
        "badge": "VAULTGRID CARBON • ZÁCHRANA HARDWARU",
        "h1": "Udělejte ze starého PC<br><span class=\"grad\">výkonný domácí NAS</span> za 0 Kč.",
        "p": "Zabudovaná náhrada za Synology DSM. Stačí spustit 1-řádkový instalační příkaz a máte soukromý cloud s automatickým HTTPS přístupem odkudkoli.",
        "benefit_left": "<h4 style='color:#38bdf8;margin:0 0 6px;'>Instalace na 1 příkaz</h4><p style='color:#94a3b8;font-size:13.5px;margin:0;'>curl skript sám připraví Docker, Caddy reverzní proxy s certifikáty Let's Encrypt i PostgreSQL databázi.</p>",
        "benefit_right": "<h4 style='color:#34d399;margin:0 0 6px;'>Nulová spotřeba cloudu</h4><p style='color:#94a3b8;font-size:13.5px;margin:0;'>Využijte terabajty na svých vlastních discích bez placení měsíčních poplatků zahraničním gigantům.</p>",
        "comp": "<div style='display:flex;justify-content:space-between;'><span>Nový NAS Synology (hardware + disky):</span><strong style='color:#f87171;'>~12 000 Kč</strong></div><div style='display:flex;justify-content:space-between;margin-top:6px;'><span>VaultGrid na vašem stávajícím PC:</span><strong style='color:#34d399;'>0 Kč</strong></div>",
        "faqs": [
            ("Jaký minimální hardware je potřeba?", "Stačí jakýkoli 64bitový procesor (Intel/AMD) a 1 GB RAM. Běží skvěle na starých kancelářských PC i Raspberry Pi 4/5."),
            ("Dostanu se k souborům i mimo domov?", "Ano, vestavěný Edge Tunel automaticky zajistí bezpečný přístup přes šifrované HTTPS odkudkoli bez veřejné IP.")
        ]
    },
    "eshop-bez-provize-qr-platba": {
        "title": "Jednoduchý E-Shop ze složky s 0 % provize a QR platbou | VaultCommerce",
        "desc": "Prodávejte e-booky, PDF kurzy, grafiku a software bez měsíčních paušálů Shopify či Shoptetu. Česká bankovní QR platba přímo na váš účet a okamžité doručení.",
        "badge": "0 % PROVIZE • ČESKÝ BANKOVNÍ QR KÓD",
        "h1": "Vlastní E-Shop ze složky.<br><span class=\"grad\">Peníze 100% přímo vám</span> za 0 Kč.",
        "p": "Nahrajte soubory do složky ve VFS a za 30 sekund prodáváte. Zákazník zaplatí přes mobilní bankovní aplikaci a okamžitě získá fakturu i soubor.",
        "benefit_left": "<h4 style='color:#38bdf8;margin:0 0 6px;'>Žádné platební brány</h4><p style='color:#94a3b8;font-size:13.5px;margin:0;'>Standardní česká QR Platba (SPAYD) pošle peníze rovnou na váš bankovní účet bez čekání a bez procentních srážek.</p>",
        "benefit_right": "<h4 style='color:#34d399;margin:0 0 6px;'>Automatická faktura & stažení</h4><p style='color:#94a3b8;font-size:13.5px;margin:0;'>Systém sám vygeneruje variabilní symbol, po potvrzení odemkne bezpečné stažení a vystaví PDF fakturu.</p>",
        "comp": "<div style='display:flex;justify-content:space-between;'><span>Shopify / Shoptet / Gumroad:</span><strong style='color:#f87171;'>1 000 Kč/m + až 10 % z prodeje</strong></div><div style='display:flex;justify-content:space-between;margin-top:6px;'><span>VaultCommerce 2.0:</span><strong style='color:#34d399;'>0 Kč paušál • 0 % provize</strong></div>",
        "faqs": [
            ("Musím mít živnostenský list?", "Formát prodeje se řídí platnou českou legislativou. Systém funguje pro podnikatele, freelancery i příležitostné tvůrce digitálního obsahu."),
            ("Jaké produkty lze prodávat?", "Jakékoli digitální soubory: PDF knihy, videokurzy, hudbu, grafické šablony, 3D modely i software.")
        ]
    },
    "cloudflare-tunnel-alternativa": {
        "title": "Nezávislá alternativa ke Cloudflare Tunnel a ngrok zdarma | VaultGrid",
        "desc": "Vystavte lokální web, aplikaci, Docker kontejner nebo Ollama AI na veřejnou HTTPS adresu bez veřejné IP adresy a bez závislosti na Cloudflare.",
        "badge": "REVERZNÍ HTTPS TUNELY • ZERO-TRUST",
        "h1": "Vystavte své služby světu.<br><span class=\"grad\">Bez veřejné IP a bez Cloudflare</span>.",
        "p": "End-to-end šifrované reverzní WebSocket tunely. Přístup k domácímu serveru přes čistou URL /t/{slug}/ s automatickou SSL ochranou.",
        "benefit_left": "<h4 style='color:#38bdf8;margin:0 0 6px;'>Žádné limity na typ provozu</h4><p style='color:#94a3b8;font-size:13.5px;margin:0;'>Na rozdíl od Cloudflare bezplatného tarifu nepodléháte zákazům streamování velkých videí nebo herních portů.</p>",
        "benefit_right": "<h4 style='color:#34d399;margin:0 0 6px;'>Zero-Trust RDP Mesh</h4><p style='color:#94a3b8;font-size:13.5px;margin:0;'>Tunelujte nejen HTTP weby, ale i libovolné TCP porty (RDP 3389, SSH 22, databáze) bezpečně napříč sítěmi.</p>",
        "comp": "<div style='display:flex;justify-content:space-between;'><span>Komerční tunely (ngrok / Pinggy):</span><strong style='color:#f87171;'>~400–1 200 Kč / měsíc</strong></div><div style='display:flex;justify-content:space-between;margin-top:6px;'><span>VaultGrid Edge Tunnels:</span><strong style='color:#34d399;'>0 Kč neomezeně</strong></div>",
        "faqs": [
            ("Je nutné otevírat porty na domácím routeru?", "Ne. Spojení navazuje váš počítač směrem ven přes zabezpečený odchozí kanál, takže projdete i přes přísný firewall."),
            ("Lze tunelovat i lokální AI modely?", "Ano, tunel je ideální pro vystavení lokální Ollamy běžící na vaší grafické kartě.")
        ]
    }
}


def register_programmatic_seo(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    PUBLIC_URL = ctx.get("PUBLIC_URL") or "https://vault-grid.onrender.com"

    @router.get("/alt/{slug}", response_class=HTMLResponse)
    def render_seo_landing(slug: str):
        clean_slug = slug.strip().lower()
        topic = SEO_TOPICS.get(clean_slug)
        if not topic:
            raise HTTPException(status_code=404, detail="Stránka nenalezena.")

        # Generování FAQ HTML
        faqs_html = "".join(
            f"<div style='border-bottom:1px solid rgba(255,255,255,0.06);padding-bottom:12px;'><div class='faq-q'>❓ {html.escape(q)}</div><div style='color:#94a3b8;font-size:13.5px;'>{html.escape(a)}</div></div>"
            for q, a in topic["faqs"]
        )

        # Generování odkazů na další témata
        related_html = "".join(
            f"<a class='r-link' href='/alt/{s}'>{SEO_TOPICS[s]['badge'].split('•')[0].strip()}</a>"
            for s in SEO_TOPICS.keys() if s != clean_slug
        )

        canonical = f"{PUBLIC_URL}/alt/{clean_slug}"
        page = (
            SEO_LANDING_TEMPLATE
            .replace("__META_TITLE__", html.escape(topic["title"]))
            .replace("__META_DESC__", html.escape(topic["desc"]))
            .replace("__CANONICAL_URL__", canonical)
            .replace("__PRODUCT_NAME__", "VaultGrid OS Titan")
            .replace("__BADGE_TEXT__", html.escape(topic["badge"]))
            .replace("__HERO_H1__", topic["h1"])
            .replace("__HERO_P__", html.escape(topic["p"]))
            .replace("__BENEFIT_LEFT__", topic["benefit_left"])
            .replace("__BENEFIT_RIGHT__", topic["benefit_right"])
            .replace("__COMPARISON_HTML__", topic["comp"])
            .replace("__FAQS_HTML__", faqs_html)
            .replace("__RELATED_LINKS_HTML__", related_html)
        )
        return HTMLResponse(page)

    @router.get("/sitemap-seo.xml", response_class=Response)
    def generate_seo_sitemap():
        urls = [f"<url><loc>{PUBLIC_URL}/</loc><priority>1.0</priority><changefreq>weekly</changefreq></url>"]
        urls.append(f"<url><loc>{PUBLIC_URL}/welcome</loc><priority>0.9</priority><changefreq>weekly</changefreq></url>")
        for s in SEO_TOPICS.keys():
            urls.append(f"<url><loc>{PUBLIC_URL}/alt/{s}</loc><priority>0.8</priority><changefreq>weekly</changefreq></url>")
        
        xml_content = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{"".join(urls)}
</urlset>"""
        return Response(content=xml_content, media_type="application/xml")

    @router.get("/api/seo/catalog")
    def list_seo_catalog():
        return {
            "ok": True,
            "total_pages": len(SEO_TOPICS),
            "sitemap_url": f"{PUBLIC_URL}/sitemap-seo.xml",
            "pages": [{"slug": s, "url": f"{PUBLIC_URL}/alt/{s}", "title": t["title"]} for s, t in SEO_TOPICS.items()]
        }

    app.include_router(router)
