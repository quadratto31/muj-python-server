import re
import html
import json
import uuid
import time
import mimetypes
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, Response, RedirectResponse

SHOP_ADMIN_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>VaultCommerce 2.0 — E-Shop Studio (0 % Provize & QR Platby)</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; font-family: 'Inter', sans-serif; background: #050811; color: #f8fafc; padding: 24px 20px 80px; }
    .mono { font-family: 'JetBrains Mono', monospace; }
    .wrap { max-width: 1180px; margin: 0 auto; }
    .top { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; margin-bottom: 22px; }
    .card { background: rgba(13,19,34,0.9); border: 1px solid rgba(255,255,255,0.1); border-radius: 18px; padding: 22px; margin-bottom: 18px; }
    .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
    @media (max-width: 900px) { .grid-2 { grid-template-columns: 1fr; } }
    .btn { display: inline-flex; align-items: center; justify-content: center; gap: 6px; padding: 9px 15px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.14); background: rgba(255,255,255,0.06); color: #fff; font-weight: 600; font-size: 13px; cursor: pointer; text-decoration: none; font-family: inherit; }
    .btn:hover { background: rgba(255,255,255,0.12); }
    .btn-primary { background: linear-gradient(135deg, #38bdf8, #6366f1); border: none; }
    .btn-ok { background: rgba(16,185,129,0.2); border-color: rgba(16,185,129,0.45); color: #34d399; }
    .btn-danger { background: rgba(239,68,68,0.16); border-color: rgba(239,68,68,0.4); color: #fca5a5; }
    .btn-sm { padding: 6px 10px; font-size: 12px; border-radius: 8px; }
    .pill { display: inline-block; padding: 3px 9px; border-radius: 99px; font-size: 11px; font-weight: 700; background: rgba(56,189,248,0.15); color: #38bdf8; }
    .pill-ok { background: rgba(16,185,129,0.15); color: #34d399; }
    .input, select, textarea { width: 100%; padding: 10px 12px; border-radius: 10px; background: #040711; border: 1px solid rgba(255,255,255,0.15); color: #fff; font-size: 13.5px; margin-bottom: 10px; outline: none; font-family: inherit; }
    .input:focus, select:focus, textarea:focus { border-color: #38bdf8; }
    .row-item { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; padding: 12px 14px; border-radius: 12px; background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08); margin-bottom: 8px; }
    table { width: 100%; border-collapse: collapse; font-size: 13px; }
    th, td { padding: 10px 8px; border-bottom: 1px solid rgba(255,255,255,0.08); text-align: left; }
    th { color: #94a3b8; font-size: 11.5px; text-transform: uppercase; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="top">
      <div>
        <h1 style="margin:0; font-size:25px;">🏪 VaultCommerce 2.0 — E-Shop Engine (0 % Provize)</h1>
        <div style="color:#94a3b8; font-size:13.5px; margin-top:4px;">Prodávej digitální produkty ze svého VFS přes bankovní QR Platbu (SPAYD) zdarma.</div>
      </div>
      <div style="display:flex; gap:8px;">
        <a class="btn" href="/commerce">Původní Store</a>
        <a class="btn btn-primary" href="/">← Zpět do OS</a>
      </div>
    </div>

    <div class="grid-2">
      <!-- NASTAVENÍ OBCHODU -->
      <div class="card" style="border-color:rgba(56,189,248,0.4);">
        <span class="pill">1. NASTAVENÍ OBCHODU & BANKY</span>
        <h2 style="margin:10px 0 8px; font-size:18px;">Tvůj veřejný E-Shop</h2>
        <form onsubmit="saveShop(event)">
          <label style="font-size:12px; color:#94a3b8;">Název obchodu</label>
          <input class="input" id="s-title" placeholder="Např. Petrův Digitální Obchod" required>
          <label style="font-size:12px; color:#94a3b8;">URL adresa (slug, bez mezer)</label>
          <input class="input mono" id="s-slug" placeholder="napr. moje-kurzy" required>
          <label style="font-size:12px; color:#94a3b8;">Číslo účtu (CZ účet např. 123456789/0800 nebo IBAN)</label>
          <input class="input mono" id="s-acc" placeholder="123456789/0800 nebo CZ650800..." required>
          <label style="font-size:12px; color:#94a3b8;">Měna & Popis obchodu</label>
          <div style="display:grid; grid-template-columns:120px 1fr; gap:8px;">
            <select id="s-cur"><option value="CZK">CZK (Kč)</option><option value="EUR">EUR (€)</option></select>
            <input class="input" id="s-desc" placeholder="Krátký popis pro zákazníky">
          </div>
          <button class="btn btn-primary" type="submit" style="width:100%;">💾 Uložit & Publikovat Obchod</button>
        </form>
        <div id="shop-url-box" style="margin-top:12px; display:none; padding:12px; border-radius:12px; background:rgba(16,185,129,0.1); border:1px solid rgba(16,185,129,0.35);">
          <div style="font-size:12px; color:#34d399; font-weight:700;">✅ Tvůj E-Shop je živě online:</div>
          <a id="shop-public-link" href="#" target="_blank" class="mono" style="color:#fff; font-size:13.5px; word-break:break-all;"></a>
        </div>
      </div>

      <!-- PŘIDÁNÍ PRODUKTU ZE VFS -->
      <div class="card">
        <span class="pill pill-ok">2. PŘIDAT PRODUKT ZE VFS</span>
        <h2 style="margin:10px 0 8px; font-size:18px;">Nová položka k prodeji</h2>
        <form onsubmit="addProduct(event)">
          <label style="font-size:12px; color:#94a3b8;">Soubor ze VFS (co zákazník po zaplacení stáhne)</label>
          <select id="p-file" required></select>
          <label style="font-size:12px; color:#94a3b8;">Název produktu</label>
          <input class="input" id="p-name" placeholder="Např. Kompletní PDF E-book + Šablony" required>
          <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px;">
            <div>
              <label style="font-size:12px; color:#94a3b8;">Cena (0 = Zdarma ke stažení)</label>
              <input class="input" id="p-price" type="number" min="0" value="290" required>
            </div>
            <div>
              <label style="font-size:12px; color:#94a3b8;">Kategorie / Štítek</label>
              <input class="input" id="p-cat" value="Digitální produkt">
            </div>
          </div>
          <textarea class="input" id="p-desc" rows="2" placeholder="Popis toho, co zákazník získá..."></textarea>
          <button class="btn btn-primary" type="submit" style="width:100%;">➕ Přidat produkt do E-Shopu</button>
        </form>
      </div>
    </div>

    <!-- SEZNAM PRODUKTŮ -->
    <div class="card">
      <h2 style="margin:0 0 12px; font-size:18px;">📦 Produkty v mém E-Shopu</h2>
      <div id="products-list"></div>
    </div>

    <!-- OBJEDNÁVKY & QR POTVRZOVÁNÍ -->
    <div class="card">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
        <h2 style="margin:0; font-size:18px;">🧾 Přijaté objednávky (Potvrzení platby & Doručení)</h2>
        <button class="btn btn-sm" onclick="loadShopAdmin()">🔄 Obnovit</button>
      </div>
      <div style="overflow-x:auto;" id="orders-wrap"></div>
    </div>
  </div>

  <script>
    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    let activeSlug = '';

    async function loadShopAdmin() {
      const r = await fetch('/api/shop/admin/overview');
      if (!r.ok) { location.href = '/'; return; }
      const d = await r.json();

      const sel = document.getElementById('p-file');
      sel.innerHTML = (d.vfs_files || []).map(f => `<option value="${esc(f.id)}">${esc(f.name)} (${(f.size_bytes/1024).toFixed(1)} KB)</option>`).join('');

      if (d.shop) {
        activeSlug = d.shop.slug;
        document.getElementById('s-title').value = d.shop.title || '';
        document.getElementById('s-slug').value = d.shop.slug || '';
        document.getElementById('s-acc').value = d.shop.account_input || d.shop.iban || '';
        document.getElementById('s-cur').value = d.shop.currency || 'CZK';
        document.getElementById('s-desc').value = d.shop.description || '';
        const box = document.getElementById('shop-url-box');
        const lnk = document.getElementById('shop-public-link');
        const pubUrl = location.origin + '/s/' + d.shop.slug;
        box.style.display = 'block';
        lnk.href = pubUrl;
        lnk.textContent = pubUrl + '  (IBAN: ' + d.shop.iban + ')';
      }

      const prods = d.products || [];
      document.getElementById('products-list').innerHTML = prods.length ? prods.map(p => `
        <div class="row-item">
          <div>
            <strong>${esc(p.name)}</strong> <span class="pill">${esc(p.category || 'Produkt')}</span>
            <div style="font-size:12px; color:#94a3b8; margin-top:3px;">Soubor: ${esc(p.file_name)} • Cena: <strong style="color:#38bdf8;">${p.price} ${esc(d.shop?.currency || 'CZK')}</strong></div>
          </div>
          <button class="btn btn-sm btn-danger" onclick="delProduct('${esc(p.id)}')">Smazat</button>
        </div>
      `).join('') : '<div style="color:#94a3b8; font-size:13px;">Zatím žádné produkty. Přidej první vpravo nahoře!</div>';

      const ords = d.orders || [];
      document.getElementById('orders-wrap').innerHTML = ords.length ? `
        <table>
          <thead><tr><th>VS</th><th>Zákazník</th><th>Položky</th><th>Částka</th><th>Stav</th><th>Akce</th></tr></thead>
          <tbody>${ords.map(o => `
            <tr>
              <td class="mono">${esc(o.vs)}</td>
              <td><strong>${esc(o.customer_name)}</strong><div style="font-size:11.5px; color:#94a3b8;">${esc(o.customer_email)}</div></td>
              <td>${(o.items||[]).map(i => esc(i.name)).join(', ')}</td>
              <td><strong>${o.total} ${esc(o.currency)}</strong></td>
              <td>${o.status === 'paid' ? '<span class="pill pill-ok">ZAPLACENO</span>' : '<span class="pill">ČEKÁ NA PLATBU</span>'}</td>
              <td style="display:flex; gap:6px;">
                ${o.status === 'paid'
                  ? `<a class="btn btn-sm" target="_blank" href="/shop/invoice/${esc(o.dl_token)}">Faktura</a>`
                  : `<button class="btn btn-sm btn-ok" onclick="markPaid('${esc(o.id)}')">✅ Potvrdit platbu</button>`}
              </td>
            </tr>
          `).join('')}</tbody>
        </table>` : '<div style="color:#94a3b8; font-size:13px;">Zatím žádné objednávky.</div>';
    }

    async function saveShop(e) {
      e.preventDefault();
      const r = await fetch('/api/shop/admin/save', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          title: document.getElementById('s-title').value.trim(),
          slug: document.getElementById('s-slug').value.trim(),
          account: document.getElementById('s-acc').value.trim(),
          currency: document.getElementById('s-cur').value,
          description: document.getElementById('s-desc').value.trim()
        })
      });
      const d = await r.json();
      if (!r.ok) { alert(d.detail || 'Chyba uložení'); return; }
      loadShopAdmin();
    }

    async function addProduct(e) {
      e.preventDefault();
      if (!activeSlug) { alert('Nejprve ulož nastavení svého E-Shopu vlevo!'); return; }
      const r = await fetch('/api/shop/admin/products', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          slug: activeSlug,
          file_id: document.getElementById('p-file').value,
          name: document.getElementById('p-name').value.trim(),
          price: Number(document.getElementById('p-price').value || 0),
          category: document.getElementById('p-cat').value.trim(),
          description: document.getElementById('p-desc').value.trim()
        })
      });
      const d = await r.json();
      if (!r.ok) { alert(d.detail || 'Chyba přidání'); return; }
      document.getElementById('p-name').value = '';
      document.getElementById('p-desc').value = '';
      loadShopAdmin();
    }

    async function delProduct(id) {
      await fetch('/api/shop/admin/products/' + encodeURIComponent(id), { method: 'DELETE' });
      loadShopAdmin();
    }

    async function markPaid(orderId) {
      await fetch('/api/shop/admin/orders/' + encodeURIComponent(orderId) + '/paid', { method: 'POST' });
      loadShopAdmin();
    }

    loadShopAdmin();
  </script>
</body>
</html>
"""

PUBLIC_STOREFRONT_HTML = r"""<!DOCTYPE html>
<html lang="cs">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>__TITLE__ — VaultGrid Commerce</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap" rel="stylesheet">
  <script src="https://cdnjs.cloudflare.com/ajax/libs/qrcodejs/1.0.0/qrcode.min.js"></script>
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; font-family: 'Inter', sans-serif; background: #040711; color: #f8fafc; min-height: 100vh; display: flex; flex-direction: column; }
    .wrap { max-width: 1100px; width: 100%; margin: 0 auto; padding: 32px 20px 60px; flex: 1; }
    .hero { text-align: center; padding: 20px 0 36px; }
    .hero h1 { font-size: clamp(28px, 4.5vw, 44px); margin: 10px 0; font-weight: 900; background: linear-gradient(135deg, #38bdf8, #a855f7); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
    .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(270px, 1fr)); gap: 16px; margin-bottom: 36px; }
    .card { background: rgba(13,19,34,0.9); border: 1px solid rgba(255,255,255,0.1); border-radius: 18px; padding: 22px; display: flex; flex-direction: column; justify-content: space-between; gap: 12px; }
    .pill { display: inline-block; padding: 4px 10px; border-radius: 99px; font-size: 11px; font-weight: 700; background: rgba(56,189,248,0.15); color: #38bdf8; }
    .btn { display: inline-flex; align-items: center; justify-content: center; gap: 6px; padding: 11px 18px; border-radius: 11px; border: 1px solid rgba(255,255,255,0.14); background: rgba(255,255,255,0.06); color: #fff; font-weight: 700; font-size: 13.5px; cursor: pointer; text-decoration: none; font-family: inherit; }
    .btn-primary { background: linear-gradient(135deg, #38bdf8, #6366f1); border: none; }
    .input { width: 100%; padding: 11px 13px; border-radius: 10px; background: #040711; border: 1px solid rgba(255,255,255,0.16); color: #fff; font-size: 14px; margin-bottom: 10px; outline: none; font-family: inherit; }
    .qr-box { background: #fff; padding: 14px; border-radius: 14px; display: inline-block; margin: 12px auto; }
    .viral-footer { border-top: 1px solid rgba(255,255,255,0.08); padding: 18px 20px; text-align: center; font-size: 13px; color: #94a3b8; background: rgba(10,16,30,0.8); }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="hero">
      <span class="pill">VAULTGRID COMMERCE • OKAMŽITÉ DORUČENÍ</span>
      <h1 id="st-title">__TITLE__</h1>
      <p style="color:#94a3b8; font-size:16px;" id="st-desc">__DESC__</p>
    </div>

    <div class="grid" id="st-products"></div>

    <!-- KOŠÍK & OBJEDNÁVKA -->
    <div class="card" id="checkout-card" style="display:none; border-color:rgba(56,189,248,0.45); max-width:620px; margin:0 auto;">
      <h2 style="margin:0;">🛒 Dokončení objednávky</h2>
      <div id="cart-items" style="font-size:14px; color:#cbd5e1;"></div>
      <div style="font-size:20px; font-weight:900; color:#38bdf8;">Celkem: <span id="cart-total">0</span> <span id="cart-cur">CZK</span></div>
      <form onsubmit="submitOrder(event)">
        <input class="input" id="c-name" placeholder="Tvoje jméno / Firma" required>
        <input class="input" id="c-email" type="email" placeholder="E-mail (pro fakturu a stažení)" required>
        <button class="btn btn-primary" type="submit" style="width:100%;">⚡ Objednat & Zobrazit QR Platbu</button>
      </form>
    </div>

    <!-- QR PLATBA / DORUČENÍ -->
    <div class="card" id="payment-card" style="display:none; text-align:center; border-color:rgba(16,185,129,0.5); max-width:560px; margin:20px auto;">
      <div id="pay-content"></div>
    </div>
  </div>

  <footer class="viral-footer">
    Postaveno zdarma na <strong>VaultGrid Commerce (0 % provize)</strong> —
    <a href="/welcome" style="color:#38bdf8; font-weight:700; text-decoration:none;">Vytvoř si vlastní E-Shop za 30 s →</a>
  </footer>

  <script>
    function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
    const SLUG = __SLUG_JSON__;
    let SHOP = null, PRODUCTS = [], CART = [];

    async function loadStore() {
      const r = await fetch('/api/shop/public/' + encodeURIComponent(SLUG));
      if (!r.ok) { document.getElementById('st-products').innerHTML = '<div class="card">Obchod nenalezen.</div>'; return; }
      const d = await r.json();
      SHOP = d.shop;
      PRODUCTS = d.products || [];
      document.getElementById('st-products').innerHTML = PRODUCTS.length ? PRODUCTS.map((p, idx) => `
        <div class="card">
          <div>
            <span class="pill">${esc(p.category || 'Produkt')}</span>
            <h3 style="margin:10px 0 6px;">${esc(p.name)}</h3>
            <p style="font-size:13.5px; color:#94a3b8; margin:0;">${esc(p.description || '')}</p>
          </div>
          <div>
            <div style="font-size:24px; font-weight:900; color:#38bdf8; margin-bottom:10px;">${p.price === 0 ? 'ZDARMA' : p.price + ' ' + esc(SHOP.currency)}</div>
            <button class="btn btn-primary" style="width:100%;" onclick="addToCart(${idx})">🛒 Koupit / Stáhnout</button>
          </div>
        </div>
      `).join('') : '<div class="card">V tomto obchodě zatím nejsou produkty.</div>';
    }

    function addToCart(idx) {
      const p = PRODUCTS[idx];
      if (!p) return;
      if (!CART.some(x => x.id === p.id)) CART.push(p);
      renderCart();
      document.getElementById('checkout-card').scrollIntoView({ behavior: 'smooth' });
    }

    function renderCart() {
      const box = document.getElementById('checkout-card');
      if (!CART.length) { box.style.display = 'none'; return; }
      box.style.display = 'flex';
      const total = CART.reduce((a, b) => a + Number(b.price || 0), 0);
      document.getElementById('cart-items').innerHTML = CART.map((x, i) => `
        <div style="display:flex; justify-content:space-between; padding:6px 0; border-bottom:1px solid rgba(255,255,255,0.08);">
          <span>${esc(x.name)}</span>
          <span><strong>${x.price} ${esc(SHOP.currency)}</strong> <button onclick="CART.splice(${i},1);renderCart()" style="background:none;border:none;color:#f87171;cursor:pointer;">✕</button></span>
        </div>`).join('');
      document.getElementById('cart-total').textContent = total;
      document.getElementById('cart-cur').textContent = SHOP.currency;
    }

    async function submitOrder(e) {
      e.preventDefault();
      const r = await fetch('/api/shop/order', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          slug: SLUG,
          product_ids: CART.map(x => x.id),
          customer_name: document.getElementById('c-name').value.trim(),
          customer_email: document.getElementById('c-email').value.trim()
        })
      });
      const d = await r.json();
      if (!r.ok) { alert(d.detail || 'Chyba objednávky'); return; }
      document.getElementById('checkout-card').style.display = 'none';
      const pc = document.getElementById('payment-card');
      const body = document.getElementById('pay-content');
      pc.style.display = 'block';

      if (d.status === 'paid') {
        showPaidBox(d);
      } else {
        body.innerHTML = `
          <span class="pill">QR PLATBA BANKOVNÍ APPKOU (0 % POPLATEK)</span>
          <h2 style="margin:10px 0 4px;">Zaplať ${d.total} ${esc(d.currency)}</h2>
          <p style="color:#94a3b8; font-size:13.5px;">Naskenuj QR kód v mobilní bance. Po potvrzení prodejcem se ti na této stránce odemkne stažení i faktura.</p>
          <div class="qr-box"><div id="qrcode"></div></div>
          <div style="font-size:12.5px; color:#cbd5e1; background:rgba(255,255,255,0.04); padding:12px; border-radius:10px; text-align:left;">
            IBAN: <strong>${esc(d.iban)}</strong><br>
            Variabilní symbol: <strong>${esc(d.vs)}</strong><br>
            Částka: <strong>${d.total} ${esc(d.currency)}</strong>
          </div>
          <div style="margin-top:12px; font-size:12px; color:#38bdf8;">Čekám na potvrzení platby... (Stránka se sama aktualizuje)</div>`;
        if (window.QRCode) new QRCode(document.getElementById('qrcode'), { text: d.spayd, width: 210, height: 210 });
        pollOrder(d.dl_token);
      }
      pc.scrollIntoView({ behavior: 'smooth' });
    }

    function showPaidBox(d) {
      document.getElementById('pay-content').innerHTML = `
        <span class="pill" style="background:rgba(16,185,129,0.2);color:#34d399;">✅ ZAPLACENO & PŘIPRAVENO</span>
        <h2 style="margin:12px 0 6px;">Děkujeme za objednávku!</h2>
        <p style="color:#94a3b8; font-size:14px;">Tvé zakoupené soubory jsou připraveny ke stažení:</p>
        <div style="display:flex; flex-direction:column; gap:8px; margin:14px 0;">
          ${(d.downloads || []).map(dl => `<a class="btn btn-primary" href="${esc(dl.url)}">⬇️ Stáhnout: ${esc(dl.name)}</a>`).join('')}
        </div>
        <a class="btn" target="_blank" href="/shop/invoice/${esc(d.dl_token)}">🧾 Zobrazit / Vytisknout Fakturu</a>`;
    }

    function pollOrder(tok) {
      const iv = setInterval(async () => {
        try {
          const r = await fetch('/api/shop/order-status/' + encodeURIComponent(tok));
          const d = await r.json();
          if (d.status === 'paid') {
            clearInterval(iv);
            showPaidBox(d);
          }
        } catch (e) {}
      }, 4000);
    }

    loadStore();
  </script>
</body>
</html>
"""


def _cz_account_to_iban(raw_acc: str) -> str:
    clean = re.sub(r"\s+", "", raw_acc.strip()).upper()
    if re.match(r"^[A-Z]{2}[0-9]{2}[A-Z0-9]{10,30}$", clean):
        return clean
    m = re.match(r"^(?:([0-9]{1,6})-)?([0-9]{2,10})/([0-9]{4})$", clean)
    if not m:
        raise ValueError("Zadej platný český účet (např. 123456789/0800) nebo IBAN (CZ... / SK...).")
    prefix = (m.group(1) or "").zfill(6)
    acc = m.group(2).zfill(10)
    bank = m.group(3).zfill(4)
    bban = f"{bank}{prefix}{acc}"
    numeric = int(bban + "123500")
    check = 98 - (numeric % 97)
    return f"CZ{check:02d}{bban}"


def _build_spayd(iban: str, amount: float, currency: str, vs: str, msg: str) -> str:
    safe_msg = re.sub(r"[^a-zA-Z0-9 ._-]", "", msg)[:40]
    parts = [
        "SPD*1.0",
        f"ACC:{iban}",
        f"AM:{amount:.2f}",
        f"CC:{currency}",
        f"X-VS:{vs}",
    ]
    if safe_msg:
        parts.append(f"MSG:{safe_msg}")
    return "*".join(parts)


def register_commerce_qr(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    STATE_LOCK = ctx["STATE_LOCK"]
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    save_state = ctx["save_state"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]
    _read_item_bytes = ctx["_read_item_bytes"]

    STATE.setdefault("qr_shops", {})
    STATE.setdefault("qr_products", [])
    STATE.setdefault("qr_orders", [])

    @router.get("/shop", response_class=HTMLResponse)
    def shop_admin_page(request: Request):
        if not current_user(request):
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(SHOP_ADMIN_HTML)

    @router.get("/s/{slug}", response_class=HTMLResponse)
    def public_storefront(slug: str):
        clean_slug = re.sub(r"[^a-z0-9-]", "", slug.lower())
        shop = STATE.get("qr_shops", {}).get(clean_slug)
        if not shop:
            return HTMLResponse("<h2 style='font-family:sans-serif;padding:40px;'>Obchod nenalezen.</h2>", status_code=404)
        page = (
            PUBLIC_STOREFRONT_HTML
            .replace("__TITLE__", html.escape(shop.get("title", "VaultGrid Shop")))
            .replace("__DESC__", html.escape(shop.get("description", "")))
            .replace("__SLUG_JSON__", json.dumps(clean_slug))
        )
        return HTMLResponse(page)

    @router.get("/api/shop/admin/overview")
    def shop_admin_overview(request: Request):
        u = require_user(request)
        uname = u["username"].lower()
        my_shop = next((s for s in STATE.get("qr_shops", {}).values() if s.get("owner", "").lower() == uname), None)
        my_products = [p for p in STATE.get("qr_products", []) if my_shop and p.get("slug") == my_shop["slug"]]
        my_orders = [o for o in STATE.get("qr_orders", []) if my_shop and o.get("slug") == my_shop["slug"]]
        vfs_files = [
            {"id": f["id"], "name": f["name"], "size_bytes": int(f.get("size_bytes", 0))}
            for f in STATE.get("files", [])
            if f.get("type") == "file" and not f.get("trashed")
        ]
        return {"ok": True, "shop": my_shop, "products": my_products, "orders": my_orders, "vfs_files": vfs_files}

    @router.post("/api/shop/admin/save")
    async def shop_admin_save(request: Request):
        u = require_user(request)
        body = await request.json()
        title = str(body.get("title") or "").strip()[:80]
        slug = re.sub(r"[^a-z0-9-]", "", str(body.get("slug") or "").strip().lower())[:40]
        acc_raw = str(body.get("account") or "").strip()
        currency = "EUR" if str(body.get("currency")).upper() == "EUR" else "CZK"
        desc = str(body.get("description") or "").strip()[:240]

        if not title or len(slug) < 3:
            raise HTTPException(status_code=400, detail="Název a slug (min. 3 znaky) jsou povinné.")
        try:
            iban = _cz_account_to_iban(acc_raw)
        except ValueError as ve:
            raise HTTPException(status_code=400, detail=str(ve))

        with STATE_LOCK:
            shops = STATE.setdefault("qr_shops", {})
            existing = shops.get(slug)
            if existing and existing.get("owner", "").lower() != u["username"].lower() and u.get("role") not in ("admin", "superadmin"):
                raise HTTPException(status_code=409, detail="Tato URL adresa obchodu už je obsazená.")
            shops[slug] = {
                "slug": slug, "owner": u["username"], "title": title,
                "account_input": acc_raw, "iban": iban, "currency": currency,
                "description": desc, "updated_at": now_iso(),
            }
        add_audit(u["username"], "SHOP_SAVE", "INFO", f"Uložen E-Shop /s/{slug}")
        save_state(STATE, sync_hf=True)
        return {"ok": True, "slug": slug, "iban": iban}

    @router.post("/api/shop/admin/products")
    async def shop_add_product(request: Request):
        u = require_user(request)
        body = await request.json()
        slug = re.sub(r"[^a-z0-9-]", "", str(body.get("slug") or "").lower())
        shop = STATE.get("qr_shops", {}).get(slug)
        if not shop or (shop.get("owner", "").lower() != u["username"].lower() and u.get("role") not in ("admin", "superadmin")):
            raise HTTPException(status_code=403, detail="Obchod nenalezen nebo nemáš oprávnění.")

        fid = str(body.get("file_id") or "")
        vfs_file = next((f for f in STATE.get("files", []) if f["id"] == fid and f.get("type") == "file" and not f.get("trashed")), None)
        if not vfs_file:
            raise HTTPException(status_code=404, detail="Soubor ze VFS nenalezen.")

        prod = {
            "id": f"prd_{uuid.uuid4().hex[:8]}",
            "slug": slug,
            "owner": u["username"],
            "file_id": fid,
            "file_name": vfs_file["name"],
            "name": str(body.get("name") or vfs_file["name"]).strip()[:80],
            "price": max(0, int(body.get("price") or 0)),
            "category": str(body.get("category") or "Produkt").strip()[:40],
            "description": str(body.get("description") or "").strip()[:300],
            "created_at": now_iso(),
        }
        with STATE_LOCK:
            STATE.setdefault("qr_products", []).append(prod)
        save_state(STATE, sync_hf=True)
        return {"ok": True, "product": prod}

    @router.delete("/api/shop/admin/products/{prod_id}")
    def shop_del_product(prod_id: str, request: Request):
        u = require_user(request)
        with STATE_LOCK:
            STATE["qr_products"] = [
                p for p in STATE.get("qr_products", [])
                if not (p["id"] == prod_id and (p.get("owner", "").lower() == u["username"].lower() or u.get("role") in ("admin", "superadmin")))
            ]
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    @router.get("/api/shop/public/{slug}")
    def shop_public_data(slug: str):
        clean = re.sub(r"[^a-z0-9-]", "", slug.lower())
        shop = STATE.get("qr_shops", {}).get(clean)
        if not shop:
            raise HTTPException(status_code=404, detail="Obchod neexistuje")
        prods = [
            {k: v for k, v in p.items() if k != "file_id"}
            for p in STATE.get("qr_products", []) if p.get("slug") == clean
        ]
        return {
            "ok": True,
            "shop": {"slug": clean, "title": shop["title"], "description": shop.get("description", ""), "currency": shop["currency"]},
            "products": prods,
        }

    @router.post("/api/shop/order")
    async def shop_create_order(request: Request):
        body = await request.json()
        slug = re.sub(r"[^a-z0-9-]", "", str(body.get("slug") or "").lower())
        shop = STATE.get("qr_shops", {}).get(slug)
        if not shop:
            raise HTTPException(status_code=404, detail="Obchod nenalezen")

        pids = body.get("product_ids") or []
        items = [p for p in STATE.get("qr_products", []) if p.get("slug") == slug and p["id"] in pids]
        if not items:
            raise HTTPException(status_code=400, detail="Košík je prázdný.")

        cname = str(body.get("customer_name") or "").strip()[:80]
        cemail = str(body.get("customer_email") or "").strip()[:120]
        if not cname or "@" not in cemail:
            raise HTTPException(status_code=400, detail="Vyplň platné jméno a e-mail.")

        total = sum(int(i.get("price", 0)) for i in items)
        vs = f"{time.strftime('%y%m')}{int(time.time()) % 100000:05d}"
        dl_token = uuid.uuid4().hex
        status = "paid" if total == 0 else "pending"
        spayd = _build_spayd(shop["iban"], float(total), shop["currency"], vs, f"{shop['title']} {vs}") if total > 0 else ""

        order = {
            "id": f"ord_{uuid.uuid4().hex[:8]}",
            "slug": slug,
            "vs": vs,
            "dl_token": dl_token,
            "customer_name": cname,
            "customer_email": cemail,
            "items": [{"id": i["id"], "name": i["name"], "price": i["price"], "file_id": i["file_id"], "file_name": i["file_name"]} for i in items],
            "total": total,
            "currency": shop["currency"],
            "iban": shop["iban"],
            "spayd": spayd,
            "status": status,
            "created_at": now_iso(),
        }
        with STATE_LOCK:
            STATE.setdefault("qr_orders", []).insert(0, order)
        add_audit(cname, "SHOP_ORDER", "INFO", f"Objednávka {vs} v /s/{slug} ({total} {shop['currency']})")
        save_state(STATE, sync_hf=True)

        downloads = [{"name": it["file_name"], "url": f"/shop/dl/{dl_token}/{it['file_id']}"} for it in order["items"]] if status == "paid" else []
        return {"ok": True, "status": status, "vs": vs, "total": total, "currency": shop["currency"], "iban": shop["iban"], "spayd": spayd, "dl_token": dl_token, "downloads": downloads}

    @router.post("/api/shop/admin/orders/{order_id}/paid")
    def shop_mark_order_paid(order_id: str, request: Request):
        u = require_user(request)
        with STATE_LOCK:
            order = next((o for o in STATE.get("qr_orders", []) if o["id"] == order_id), None)
            if not order:
                raise HTTPException(status_code=404, detail="Objednávka nenalezena")
            shop = STATE.get("qr_shops", {}).get(order["slug"])
            if not shop or (shop.get("owner", "").lower() != u["username"].lower() and u.get("role") not in ("admin", "superadmin")):
                raise HTTPException(status_code=403)
            order["status"] = "paid"
            order["paid_at"] = now_iso()
        add_audit(u["username"], "SHOP_PAID", "INFO", f"Potvrzena platba objednávky {order['vs']}")
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    @router.get("/api/shop/order-status/{dl_token}")
    def shop_order_status(dl_token: str):
        order = next((o for o in STATE.get("qr_orders", []) if o.get("dl_token") == dl_token), None)
        if not order:
            raise HTTPException(status_code=404)
        downloads = [{"name": it["file_name"], "url": f"/shop/dl/{dl_token}/{it['file_id']}"} for it in order["items"]] if order["status"] == "paid" else []
        return {"ok": True, "status": order["status"], "dl_token": dl_token, "downloads": downloads}

    @router.get("/shop/dl/{dl_token}/{file_id}")
    def shop_download_file(dl_token: str, file_id: str):
        order = next((o for o in STATE.get("qr_orders", []) if o.get("dl_token") == dl_token and o.get("status") == "paid"), None)
        if not order or not any(it["file_id"] == file_id for it in order.get("items", [])):
            raise HTTPException(status_code=403, detail="Objednávka není zaplacena nebo soubor k ní nepatří.")
        item = next((f for f in STATE.get("files", []) if f["id"] == file_id and f.get("type") == "file"), None)
        if not item:
            raise HTTPException(status_code=404, detail="Soubor nenalezen")
        raw = _read_item_bytes(item)
        mime = item.get("mime") or mimetypes.guess_type(item["name"])[0] or "application/octet-stream"
        return Response(
            content=raw,
            media_type=mime,
            headers={"Content-Disposition": f'attachment; filename="{item["name"]}"'},
        )

    @router.get("/shop/invoice/{dl_token}", response_class=HTMLResponse)
    def shop_invoice(dl_token: str):
        order = next((o for o in STATE.get("qr_orders", []) if o.get("dl_token") == dl_token), None)
        if not order:
            raise HTTPException(status_code=404)
        shop = STATE.get("qr_shops", {}).get(order["slug"], {})
        rows = "".join(
            f"<tr><td>{html.escape(it['name'])}</td><td style='text-align:right;'>{it['price']} {html.escape(order['currency'])}</td></tr>"
            for it in order.get("items", [])
        )
        return HTMLResponse(f"""<!DOCTYPE html>
<html lang="cs"><head><meta charset="UTF-8"><title>Doklad {html.escape(order['vs'])}</title>
<style>body{{font-family:Inter,sans-serif;max-width:720px;margin:40px auto;padding:24px;color:#0f172a;}}
table{{width:100%;border-collapse:collapse;margin:20px 0;}}th,td{{padding:10px;border-bottom:1px solid #cbd5e1;text-align:left;}}</style></head>
<body>
  <div style="display:flex;justify-content:space-between;align-items:center;">
    <div><h1 style="margin:0;">Potvrzení objednávky / Faktura</h1><div>Variabilní symbol: <strong>{html.escape(order['vs'])}</strong></div></div>
    <button onclick="window.print()" style="padding:8px 14px;cursor:pointer;">🖨️ Tisk / Uložit PDF</button>
  </div><hr>
  <p><strong>Dodavatel:</strong> {html.escape(shop.get('title', 'VaultGrid Merchant'))} (Účet: {html.escape(order.get('iban', ''))})<br>
  <strong>Odběratel:</strong> {html.escape(order['customer_name'])} ({html.escape(order['customer_email'])})<br>
  <strong>Datum:</strong> {html.escape(order['created_at'][:10])} • <strong>Stav:</strong> {'ZAPLACENO' if order['status']=='paid' else 'NEZAPLACENO'}</p>
  <table><thead><tr><th>Položka</th><th style="text-align:right;">Cena</th></tr></thead><tbody>{rows}</tbody></table>
  <h2 style="text-align:right;">Celkem: {order['total']} {html.escape(order['currency'])}</h2>
</body></html>""")

    app.include_router(router)
