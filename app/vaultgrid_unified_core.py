import os
import re
import json
import uuid
import html
import time
import inspect
import traceback
import urllib.parse
from typing import Dict, Any
from fastapi import APIRouter, Request, Response, HTTPException
from fastapi.responses import HTMLResponse, PlainTextResponse

WORKSTATION_V3_HTML = r"""<!DOCTYPE html>
<html lang="cs" data-theme="__THEME__">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link rel="manifest" href="/manifest.json">
  <title>__BRAND_MAIN__ — VaultGrid OS Titan 3.0</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
  <style>
    :root {
      --bg: #050811; --card: rgba(13, 19, 34, 0.85); --border: rgba(255,255,255,0.1);
      --text: #f8fafc; --muted: #94a3b8; --accent: #38bdf8; --ok: #10b981; --danger: #ef4444;
    }
    * { box-sizing: border-box; }
    body { font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; background: #050811; color: #f8fafc; margin: 0; }
    .mono { font-family: 'JetBrains Mono', monospace; }
    .app-layout { display: grid; grid-template-columns: 260px 1fr; min-height: 100vh; }
    @media (max-width: 980px) { .app-layout { grid-template-columns: 1fr; } }

    .view { display: none; animation: vgFadeIn 0.18s ease-out; }
    .view.active { display: block; }
    @keyframes vgFadeIn { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: translateY(0); } }

    .sec-title { font-size: 11px; text-transform: uppercase; letter-spacing: 0.08em; color: #64748b; font-weight: 700; margin-bottom: 8px; }
    .pill { display: inline-flex; align-items: center; gap: 4px; padding: 3px 9px; border-radius: 99px; font-size: 11px; font-weight: 700; background: rgba(255,255,255,0.08); color: #cbd5e1; border: 1px solid rgba(255,255,255,0.1); }
    .pill-ok { background: rgba(16,185,129,0.15); color: #34d399; border-color: rgba(16,185,129,0.3); }
    .pill-accent { background: rgba(56,189,248,0.15); color: #38bdf8; border-color: rgba(56,189,248,0.35); }

    .btn { display: inline-flex; align-items: center; justify-content: center; gap: 6px; padding: 8px 14px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.12); background: rgba(255,255,255,0.06); color: #f8fafc; font-size: 13px; font-weight: 600; cursor: pointer; text-decoration: none; transition: 0.15s; font-family: inherit; }
    .btn:hover { background: rgba(255,255,255,0.12); border-color: rgba(255,255,255,0.22); }
    .btn-sm { padding: 6px 11px; font-size: 12px; border-radius: 8px; }
    .btn-primary { background: linear-gradient(135deg, #38bdf8, #0284c7); color: #040711; border: none; font-weight: 700; }
    .btn-primary:hover { filter: brightness(1.1); }
    .btn-danger { background: rgba(239,68,68,0.16); color: #fca5a5; border-color: rgba(239,68,68,0.35); }
    .btn-danger:hover { background: rgba(239,68,68,0.28); }

    .input, select, textarea { width: 100%; padding: 9px 12px; border-radius: 10px; background: rgba(5,8,17,0.85); border: 1px solid rgba(255,255,255,0.14); color: #f8fafc; font-family: inherit; font-size: 13px; outline: none; }
    .input:focus, select:focus, textarea:focus { border-color: #38bdf8; }

    .meter { width: 100%; height: 6px; border-radius: 99px; background: rgba(255,255,255,0.08); overflow: hidden; margin: 8px 0; }
    .meter-bar { height: 100%; border-radius: 99px; background: linear-gradient(90deg, #38bdf8, #818cf8); transition: width 0.3s ease; }

    .kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; margin-bottom: 18px; }
    .kpi-card { background: rgba(13, 19, 34, 0.85); border: 1px solid rgba(255,255,255,0.1); border-radius: 16px; padding: 18px; backdrop-filter: blur(12px); }
    .kpi-val { font-size: 26px; font-weight: 800; margin: 6px 0 4px; color: #f8fafc; }
    .dash-split { display: grid; grid-template-columns: 1.2fr 1fr; gap: 16px; }
    @media (max-width: 980px) { .dash-split { grid-template-columns: 1fr; } }

    table { width: 100%; border-collapse: collapse; font-size: 13px; }
    th { text-align: left; padding: 10px 8px; color: #94a3b8; font-weight: 600; font-size: 11.5px; text-transform: uppercase; border-bottom: 1px solid rgba(255,255,255,0.1); }
    td { padding: 10px 8px; border-bottom: 1px solid rgba(255,255,255,0.06); vertical-align: middle; }
    tr:last-child td { border-bottom: none; }

    .fm-split { display: grid; grid-template-columns: 1fr 290px; gap: 16px; margin-top: 14px; }
    @media (max-width: 1024px) { .fm-split { grid-template-columns: 1fr; } }
    .vfs-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(170px, 1fr)); gap: 12px; }
    .inspector-box { background: rgba(13, 19, 34, 0.85); border: 1px solid rgba(255,255,255,0.1); border-radius: 14px; padding: 16px; min-height: 220px; }
    .drop-area { border: 2px dashed rgba(56,189,248,0.3); border-radius: 14px; padding: 16px; text-align: center; color: #94a3b8; font-size: 13px; background: rgba(56,189,248,0.03); }
    .batch-bar { display: none; justify-content: space-between; align-items: center; padding: 10px 14px; border-radius: 12px; background: rgba(56,189,248,0.12); border: 1px solid rgba(56,189,248,0.35); margin-top: 12px; }
    .tab-bar { display: flex; gap: 6px; margin: 12px 0; flex-wrap: wrap; }
    .studio-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; height: 62vh; }
    .editor-box { height: 100%; font-family: 'JetBrains Mono', monospace; resize: none; }
    .preview-wrap, .preview-box { width: 100%; height: 100%; border: 1px solid rgba(255,255,255,0.1); border-radius: 12px; background: #fff; }
    .terminal-box { background: #02040a; border: 1px solid rgba(255,255,255,0.12); border-radius: 14px; padding: 16px; font-family: 'JetBrains Mono', monospace; font-size: 12.5px; color: #34d399; height: 420px; overflow-y: auto; white-space: pre-wrap; }
    .modal-bg { position: fixed; inset: 0; background: rgba(2,6,17,0.78); backdrop-filter: blur(8px); display: none; align-items: center; justify-content: center; z-index: 9999; }
    .modal-card { width: 92%; max-width: 480px; background: #0e1628; border: 1px solid rgba(255,255,255,0.14); border-radius: 18px; padding: 22px; box-shadow: 0 24px 60px rgba(0,0,0,0.65); }
    .ctx-menu { position: fixed; display: none; background: #0e1628; border: 1px solid rgba(255,255,255,0.14); border-radius: 12px; padding: 6px; min-width: 180px; z-index: 9998; box-shadow: 0 12px 30px rgba(0,0,0,0.6); }
    .toast-stack { position: fixed; bottom: 20px; right: 20px; display: flex; flex-direction: column; gap: 8px; z-index: 10001; }

    __CSS__

    .sidebar {
      background: linear-gradient(180deg, #0b1120 0%, #050811 100%);
      border-right: 1px solid rgba(255,255,255,0.08); padding: 18px 14px;
      display: flex; flex-direction: column; justify-content: space-between;
      position: sticky; top: 0; height: 100vh; overflow-y: auto;
    }
    .vg-hub-btn {
      display: flex; align-items: center; gap: 11px; padding: 11px 14px; border-radius: 12px;
      color: #94a3b8; font-size: 13.5px; font-weight: 600; cursor: pointer;
      margin-bottom: 5px; border: 1px solid transparent; transition: 0.15s;
    }
    .vg-hub-btn:hover { background: rgba(255,255,255,0.06); color: #fff; }
    .vg-hub-btn.active {
      background: linear-gradient(90deg, rgba(56,189,248,0.18), rgba(99,102,241,0.08));
      color: #fff; border-color: rgba(56,189,248,0.45); box-shadow: inset 3px 0 0 #38bdf8;
    }

    .topbar {
      background: rgba(10, 16, 32, 0.94); backdrop-filter: blur(22px);
      border-bottom: 1px solid rgba(255,255,255,0.08); padding: 10px 22px;
      display: flex; align-items: center; justify-content: space-between;
      gap: 12px; flex-wrap: wrap; position: sticky; top: 0; z-index: 50;
    }
    .vg-v3-omnibar-btn {
      display: flex; align-items: center; gap: 10px; padding: 8px 16px; border-radius: 12px;
      background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.14);
      color: #94a3b8; font-size: 13px; cursor: pointer; min-width: 280px; transition: 0.15s;
    }
    .vg-v3-omnibar-btn:hover { background: rgba(255,255,255,0.11); border-color: #38bdf8; color: #fff; }
    .vg-v3-kbd { padding: 2px 7px; border-radius: 6px; background: rgba(0,0,0,0.45); font-size: 11px; font-weight: 700; color: #cbd5e1; border: 1px solid rgba(255,255,255,0.14); }

    .vg-v3-nav { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }
    .vg-v3-nav-item {
      display: inline-flex; align-items: center; gap: 6px; padding: 7px 12px; border-radius: 10px;
      color: #94a3b8; text-decoration: none; font-size: 12.5px; font-weight: 600; cursor: pointer;
      border: 1px solid rgba(255,255,255,0.08); background: rgba(255,255,255,0.04); transition: 0.14s; white-space: nowrap;
    }
    .vg-v3-nav-item:hover { background: rgba(56,189,248,0.16); border-color: rgba(56,189,248,0.4); color: #fff; }

    .vg-subtabs {
      display: flex; gap: 6px; flex-wrap: wrap; align-items: center;
      padding: 8px; margin-bottom: 18px; border-radius: 14px;
      background: rgba(16, 24, 44, 0.76); border: 1px solid rgba(255,255,255,0.1);
    }
    .vg-subtab {
      padding: 7px 13px; border-radius: 9px; font-size: 12.5px; font-weight: 600;
      color: #94a3b8; cursor: pointer; text-decoration: none; border: 1px solid transparent;
      transition: 0.14s; display: inline-flex; align-items: center; gap: 6px;
    }
    .vg-subtab:hover { background: rgba(255,255,255,0.06); color: #fff; }
    .vg-subtab.active { background: rgba(56,189,248,0.16); color: #38bdf8; border-color: rgba(56,189,248,0.4); }

    .vg-prod-suite { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px; margin-bottom: 18px; }
    .vg-prod-card {
      padding: 18px; border-radius: 16px; border: 1px solid rgba(255,255,255,0.1);
      background: linear-gradient(145deg, rgba(17,25,40,0.95), rgba(10,15,28,0.95));
      display: flex; flex-direction: column; justify-content: space-between; gap: 10px;
    }
    .vg-prod-card.hi { border-color: rgba(56,189,248,0.45); background: linear-gradient(145deg, rgba(56,189,248,0.12), rgba(17,25,40,0.95)); }
    .vg-app-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(175px, 1fr)); gap: 10px; margin-bottom: 20px; }
    .vg-app-tile {
      padding: 13px; border-radius: 14px; border: 1px solid rgba(255,255,255,0.1); background: rgba(16, 24, 44, 0.76);
      cursor: pointer; text-decoration: none; color: #f8fafc; transition: 0.14s; display: flex; flex-direction: column; gap: 4px;
    }
    .vg-app-tile:hover { border-color: #38bdf8; transform: translateY(-2px); background: rgba(56,189,248,0.08); }

    #vg-omnibar-overlay {
      position: fixed; inset: 0; background: rgba(2, 6, 17, 0.78); backdrop-filter: blur(12px);
      display: none; align-items: flex-start; justify-content: center; padding-top: 10vh; z-index: 10000;
    }
    #vg-omnibar-box {
      width: 94%; max-width: 680px; background: #0e1628; border: 1px solid rgba(56,189,248,0.45);
      border-radius: 20px; box-shadow: 0 28px 70px rgba(0,0,0,0.75); overflow: hidden; display: flex; flex-direction: column;
    }
    .vg-omni-input {
      width: 100%; padding: 16px 20px; background: transparent; border: none; outline: none;
      color: #f8fafc; font-size: 16px; font-family: inherit; border-bottom: 1px solid rgba(255,255,255,0.1);
    }
    .vg-omni-results { max-height: 400px; overflow-y: auto; padding: 10px; }
    .vg-omni-item {
      display: flex; align-items: center; justify-content: space-between; padding: 10px 14px;
      border-radius: 10px; cursor: pointer; color: #e2e8f0; font-size: 13.5px; transition: 0.12s;
    }
    .vg-omni-item:hover, .vg-omni-item.sel { background: rgba(56,189,248,0.18); color: #fff; }
    .vg-omni-sub { font-size: 11.5px; color: #94a3b8; }
  </style>
</head>
<body onclick="closeCtxMenu()">
  <div style="display:none;" id="vg-legacy-compat">
    <img id="ui-brand-logo" alt="" style="display:none;">
    <div id="nav-fleet"></div>
    <div id="svc-cold"></div>
    <div id="svc-fleet"></div>
    <div id="svc-ai-prov"></div>
    <div id="ai-idx-cnt">0</div>
    <div id="dash-pools">0 GB</div>
    <div id="dash-raid-sub"></div>
    <div id="trash-badge">0</div>
    <div id="ui-user-pill">Admin</div>
    <input id="webdav-url-box" value="">
    <input id="set-inst" value="">
    <input id="set-logo" value="">
    __AUTO_LEGACY_IDS__
  </div>

  <div class="app-layout">
    <aside class="sidebar">
      <div>
        <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:16px; padding-bottom:12px; border-bottom:1px solid rgba(255,255,255,0.08);">
          <div>
            <div id="ui-brand" style="font-weight:800; font-size:16px;">__BRAND_MAIN__</div>
            <div id="ui-sub" style="font-size:11px; color:#94a3b8;">__BRAND_SUB__</div>
          </div>
          <span class="pill pill-accent mono" id="ui-node">__NODE_ID__</span>
        </div>

        <div id="vg-hub-nav">
          <div class="vg-hub-btn active" id="hub-btn-home" onclick="selectV3Hub('home')">
            <span style="font-size:17px;">🏠</span><span>Přehled & Produkty</span>
          </div>
          <div class="vg-hub-btn" id="hub-btn-files" onclick="selectV3Hub('files')">
            <span style="font-size:17px;">📁</span><span>VaultGrid Cloud</span>
          </div>
          <div class="vg-hub-btn" id="hub-btn-pc" onclick="selectV3Hub('pc')">
            <span style="font-size:17px;">🖥️</span><span>VaultGrid Core & PC</span>
          </div>
          <div class="vg-hub-btn" id="hub-btn-media" onclick="selectV3Hub('media')">
            <span style="font-size:17px;">🍿</span><span>Kino, Web & Byznys</span>
          </div>
          <div class="vg-hub-btn" id="hub-btn-sys" onclick="selectV3Hub('sys')">
            <span style="font-size:17px;">🛡️</span><span>Bezpečnost & Systém</span>
          </div>
        </div>

        <div class="sec-title" style="margin-top:20px;">Strom adresářů</div>
        <div id="folder-tree" style="max-height:140px; overflow-y:auto;"></div>
      </div>

      <div style="margin-top:14px;">
        <div style="padding:12px; border-radius:12px; background:rgba(255,255,255,0.035); border:1px solid rgba(255,255,255,0.1); margin-bottom:10px;">
          <div style="display:flex; justify-content:space-between; font-size:11.5px;">
            <span style="color:#94a3b8;">Kapacita</span>
            <strong id="ui-quota">0 MB</strong>
          </div>
          <div class="meter"><div class="meter-bar" id="ui-meter" style="width:4%;"></div></div>
          <div style="display:flex; justify-content:space-between; font-size:10.5px; color:#94a3b8;">
            <span>DB: <strong id="ui-sb-status" style="color:#10b981;">ONLINE</strong></span>
            <span>Tarif: <strong id="ui-plan">ENTERPRISE</strong></span>
          </div>
        </div>
        <button class="btn" style="width:100%;" onclick="logout()">Odhlásit se</button>
      </div>
    </aside>

    <div class="main-col">
      <header class="topbar">
        <div style="display:flex; align-items:center; gap:12px; flex-wrap:wrap;">
          <div class="vg-v3-omnibar-btn" onclick="openOmnibar()">
            <span>🔍 Omnibar — Hledat & Spustit...</span>
            <span class="vg-v3-kbd" style="margin-left:auto;">Ctrl+K</span>
          </div>
        </div>
        <div class="vg-v3-nav">
          <a class="vg-v3-nav-item" href="/timemachine">⏳ Time Machine</a>
          <a class="vg-v3-nav-item" href="/bio-admin">🔗 VaultBio</a>
          <a class="vg-v3-nav-item" href="/swarm">🌐 VaultSwarm</a>
          <a class="vg-v3-nav-item" href="/pass">🔐 VaultPass</a>
          <a class="vg-v3-nav-item" href="/split">💸 VaultSplit</a>
          <a class="vg-v3-nav-item" href="/continuity">⚡ Continuity</a>
          <a class="vg-v3-nav-item" href="/shop">🏪 E-Shop 2.0</a>
          <a class="vg-v3-nav-item" href="/api/agent/download-exe" style="background:#38bdf8; color:#040711; font-weight:700;">⬇️ .EXE</a>
        </div>
      </header>

      <main class="panel workspace" style="padding:22px;">
        <div id="vg-v3-subtabs" class="vg-subtabs"></div>

        <!-- 0. DASHBOARD S PRODUKTOVÝM LAUNCHPADEM -->
        <section class="view active" id="v-dashboard">
          <div id="vg-growth-strip" style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; padding:14px 18px; margin-bottom:16px; border-radius:16px; background:linear-gradient(90deg, rgba(56,189,248,0.12), rgba(168,85,247,0.12)); border:1px solid rgba(56,189,248,0.35);">
            <div style="display:flex; align-items:center; gap:12px; flex-wrap:wrap;">
              <span class="pill pill-ok" id="vg-g-badge">⚡ TITAN MEMBER</span>
              <div>
                <div style="font-size:13.5px; font-weight:700;" id="vg-g-title">Odemkni +5 GB Zdarma (Onboarding 1/4)</div>
                <div style="font-size:12px; color:#94a3b8;" id="vg-g-sub">Pozvi přátele a získej +5 GB za každého + odznak Titan Founder</div>
              </div>
            </div>
            <div style="display:flex; gap:8px;">
              <a class="btn btn-sm btn-primary" href="/growth">🎁 Pozvat & Odemknout +GB</a>
              <a class="btn btn-sm" href="/welcome" target="_blank">🌐 Veřejná prezentace</a>
            </div>
          </div>

          <div class="vg-prod-suite">
            <div class="vg-prod-card hi">
              <div>
                <span class="pill pill-ok">CLOUD & ANTI-RANSOMWARE</span>
                <h3 style="margin:8px 0 4px;">⏳ Time Machine & 🌐 Swarm</h3>
                <div style="font-size:12.5px; color:#94a3b8;">WORM časové snímky Windows složek i Cloudu a šifrovaný cloud přátel za 0 Kč.</div>
              </div>
              <div style="display:flex; gap:6px;">
                <a class="btn btn-sm btn-primary" href="/timemachine">⏳ Time Machine</a>
                <a class="btn btn-sm" href="/swarm">🌐 VaultSwarm</a>
              </div>
            </div>
            <div class="vg-prod-card">
              <div>
                <span class="pill pill-accent">BYZNYS & VIZITKY</span>
                <h3 style="margin:8px 0 4px;">🔗 VaultBio & 🏪 E-Shop 2.0</h3>
                <div style="font-size:12.5px; color:#94a3b8;">Osobní bio stránka s rezervací termínů a E-Shop ze VFS s 0% provizí a QR.</div>
              </div>
              <div style="display:flex; gap:6px; flex-wrap:wrap;">
                <a class="btn btn-sm btn-primary" href="/bio-admin">🔗 Nastavit VaultBio</a>
                <a class="btn btn-sm" href="/shop">🏪 E-Shop 2.0</a>
              </div>
            </div>
            <div class="vg-prod-card">
              <div>
                <span class="pill pill-ok">TREZOR & FINANCE</span>
                <h3 style="margin:8px 0 4px;">🔐 VaultPass & 💸 VaultSplit</h3>
                <div style="font-size:12.5px; color:#94a3b8;">AES-256 trezor hesel s dědictvím, rozpočítání účtů s partou + QR a hlídač záruk.</div>
              </div>
              <div style="display:flex; gap:6px;">
                <a class="btn btn-sm btn-primary" href="/pass">VaultPass</a>
                <a class="btn btn-sm" href="/split">💸 VaultSplit</a>
              </div>
            </div>
          </div>

          <div class="vg-app-grid">
            <a class="vg-app-tile" href="/timemachine"><strong>⏳ Time Machine</strong><span style="font-size:11.5px;color:#94a3b8;">WORM Zálohy PC</span></a>
            <a class="vg-app-tile" href="/bio-admin"><strong>🔗 VaultBio</strong><span style="font-size:11.5px;color:#94a3b8;">Linktree & Rezervace</span></a>
            <a class="vg-app-tile" href="/swarm"><strong>🌐 VaultSwarm</strong><span style="font-size:11.5px;color:#94a3b8;">Cloud Přátel 0 Kč</span></a>
            <a class="vg-app-tile" href="/split"><strong>💸 VaultSplit</strong><span style="font-size:11.5px;color:#94a3b8;">Účty s QR & Záruky</span></a>
            <a class="vg-app-tile" href="/pass"><strong>🔐 VaultPass</strong><span style="font-size:11.5px;color:#94a3b8;">Trezor hesel & Dědictví</span></a>
            <a class="vg-app-tile" href="/continuity"><strong>⚡ Continuity</strong><span style="font-size:11.5px;color:#94a3b8;">Mobil ↔ PC Schránka</span></a>
          </div>

          <div class="kpi-grid">
            <div class="kpi-card"><div style="font-size:11.5px; color:#94a3b8;">Využité úložiště</div><div class="kpi-val" id="dash-storage">0 MB</div><div style="font-size:11.5px; color:#38bdf8;" id="dash-quota-sub">Kvóta tarifu</div></div>
            <div class="kpi-card"><div style="font-size:11.5px; color:#94a3b8;">Uživatelé v Supabase</div><div class="kpi-val" id="dash-users">0</div><div style="font-size:11.5px; color:#10b981;" id="dash-sb-sub">Databáze připojena</div></div>
            <div class="kpi-card"><div style="font-size:11.5px; color:#94a3b8;">Položky ve VFS</div><div class="kpi-val" id="dash-files">0</div><div style="font-size:11.5px; color:#94a3b8;">Složky a soubory</div></div>
            <div class="kpi-card"><div style="font-size:11.5px; color:#94a3b8;">Uzel & Jádro OTA</div><div class="kpi-val mono" style="font-size:18px;" id="dash-node">master</div><div style="font-size:11.5px; color:#38bdf8;" id="dash-ota">v31.0.0-titan</div></div>
          </div>

          <div class="dash-split">
            <div class="kpi-card">
              <h3 style="margin:0 0 10px; font-size:15px;">Systémové služby (OMV Daemons)</h3>
              <table>
                <thead><tr><th>Služba</th><th>Endpoint</th><th>Stav</th></tr></thead>
                <tbody>
                  <tr><td><strong>Supabase Auth & DB</strong></td><td class="mono">users / vfs_items</td><td><span class="pill pill-ok" id="svc-sb">BĚŽÍ</span></td></tr>
                  <tr><td><strong>Hugging Face Storage</strong></td><td class="mono" id="svc-hf-repo">dataset</td><td><span class="pill pill-ok" id="svc-hf">PŘIPOJENO</span></td></tr>
                  <tr><td><strong>WebDAV Server (Win11)</strong></td><td class="mono">/webdav/</td><td><span class="pill pill-ok">AKTIVNÍ</span></td></tr>
                  <tr><td><strong>Live HTML Hosting</strong></td><td class="mono">/p/{slug}/</td><td><span class="pill pill-ok">AKTIVNÍ</span></td></tr>
                  <tr><td><strong>UniFi Fleet Control</strong></td><td class="mono">/api/fleet/heartbeat</td><td><span class="pill pill-accent">MASTER NOC</span></td></tr>
                </tbody>
              </table>
            </div>
            <div class="kpi-card">
              <h3 style="margin:0 0 10px; font-size:15px;">Poslední události & Audit Log</h3>
              <div id="dash-audit" style="max-height:260px; overflow-y:auto; font-size:12px; color:#94a3b8;"></div>
            </div>
          </div>
        </section>

        <!-- 1. VFS SPRÁVCE SOUBORŮ -->
        <section class="view" id="v-files">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
            <div>
              <h2 style="margin:0; font-size:20px;">Správce souborů (VaultGrid VFS)</h2>
              <div id="vfs-crumb" style="font-size:12px; color:#94a3b8; margin-top:3px;">/ (Kořenový adresář)</div>
            </div>
            <div style="display:flex; gap:7px; flex-wrap:wrap;">
              <button class="btn" id="btn-vfs-up" onclick="vfsGoUp()" style="display:none;">O úroveň výš</button>
              <button class="btn" onclick="toggleViewMode()" id="btn-view-mode">Pohled: Mřížka</button>
              <button class="btn" onclick="openNewFolderModal()">+ Nová složka</button>
              <button class="btn" onclick="openNewFileModal()">+ Nový soubor</button>
              <label class="btn btn-primary" style="cursor:pointer;">
                Nahrát soubory
                <input type="file" multiple style="display:none;" onchange="uploadFiles(this.files)">
              </label>
            </div>
          </div>
          <div class="batch-bar" id="batch-bar">
            <span style="font-size:12.5px;"><strong id="batch-count">0</strong> vybraných položek</span>
            <div style="display:flex; gap:7px; flex-wrap:wrap;">
              <button class="btn" onclick="batchSetAcl('public')">Public</button>
              <button class="btn" onclick="batchSetAcl('private')">Private</button>
              <button class="btn" onclick="openBatchMoveModal()">Přesunout</button>
              <button class="btn btn-danger" onclick="batchTrash()">Do koše</button>
              <button class="btn" onclick="clearSelection()">Zrušit</button>
            </div>
          </div>
          <div class="drop-area" id="drop-area" style="margin-top:12px;">Přetáhněte sem soubory nebo klikněte pravým tlačítkem pro kontextové menu</div>
          <div class="fm-split">
            <div id="vfs-container"></div>
            <div class="inspector-box" id="vfs-inspector"><div style="font-size:12px; color:#94a3b8;">Klikněte na soubor pro detaily.</div></div>
          </div>
        </section>

        <!-- 2. KOŠ -->
        <section class="view" id="v-trash">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:14px;">
            <h2>Koš obnovení</h2><button class="btn btn-danger" onclick="emptyTrash()">Vysypat koš</button>
          </div>
          <div class="vfs-grid" id="trash-grid"></div>
        </section>

        <!-- 3. STUDIO -->
        <section class="view" id="v-studio">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
            <h2>Code & Live Web Studio</h2>
            <div style="display:flex; gap:7px; align-items:center;">
              <select id="studio-sel" style="width:185px;" onchange="openStudioTab(this.value)"></select>
              <button class="btn btn-primary" onclick="saveStudio()">Uložit & Publikovat</button>
              <a class="btn" id="studio-url" href="#" target="_blank">Živý web</a>
            </div>
          </div>
          <div class="tab-bar" id="studio-tabs"></div>
          <div class="studio-grid">
            <textarea class="input editor-box" id="studio-code" oninput="onStudioEdit()"></textarea>
            <div class="preview-wrap"><iframe class="preview-box" id="studio-frame"></iframe></div>
          </div>
        </section>

        <!-- 4. ROOT KONZOLE -->
        <section class="view" id="v-terminal">
          <h2>Root Command Konzole</h2>
          <div class="terminal-box" id="cli-out">VaultGrid OS Titan Root Shell\nNapište 'help' pro seznam příkazů.\n\n</div>
          <div style="display:flex; gap:8px; margin-top:10px;">
            <input class="input mono" id="cli-in" placeholder="root@vaultgrid:~# ls" onkeydown="cliKey(event)">
            <button class="btn btn-primary" onclick="runCli()">Spustit</button>
          </div>
        </section>

        <!-- 5. UŽIVATELÉ -->
        <section class="view" id="v-users">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
            <h2>Správa uživatelů a rolí (Supabase)</h2>
            <button class="btn btn-primary" onclick="openAddUserModal()">+ Nový uživatel v Supabase</button>
          </div>
          <div style="overflow-x:auto;">
            <table><thead><tr><th>Uživatel</th><th>E-mail</th><th>Role</th><th>Zdroj</th><th>Změna role</th></tr></thead><tbody id="users-tbody"></tbody></table>
          </div>
        </section>

        <!-- 6. TARIFY -->
        <section class="view" id="v-plans">
          <h2 style="margin:0 0 14px;">Předplatné, kvóty a aktivní moduly (Beta 0 Kč)</h2>
          <div class="kpi-grid" id="plans-grid"></div>
        </section>

        <!-- 7. UNIFI FLEET CONTROL -->
        <section class="view" id="v-fleet">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
            <h2>UniFi Fleet Control — Centrální správa flotily</h2>
            <div style="display:flex; gap:8px;">
              <button class="btn" onclick="openOtaModal()">Vydat OTA aktualizaci</button>
              <button class="btn btn-primary" onclick="openProvisionModal()">+ Nasadit nový server</button>
            </div>
          </div>
          <div class="kpi-grid" id="fleet-grid" style="margin-top:14px;"></div>
        </section>

        <!-- 8. NASTAVENÍ -->
        <section class="view" id="v-settings">
          <h2>Nastavení účtu & OTA</h2>
          <div class="kpi-grid">
            <div class="kpi-card">
              <h3>Osobní předvolby</h3>
              <div style="margin-bottom:10px;"><label style="font-size:12px; color:#94a3b8;">Zobrazované jméno</label><input class="input" id="set-name"></div>
              <div style="margin-bottom:14px;"><label style="font-size:12px; color:#94a3b8;">4místný PIN trezoru</label><input class="input" id="set-pin" maxlength="4"></div>
              <button class="btn btn-primary" onclick="saveProfile()">Uložit nastavení</button>
            </div>
            <div class="kpi-card">
              <h3>OTA Jádro</h3>
              <p style="font-size:13px; color:#94a3b8;">Verze: <strong id="ota-ver-lbl" class="mono">31.0.0-titan</strong></p>
              <button class="btn btn-primary" onclick="syncOta()">Zkontrolovat OTA</button>
            </div>
          </div>
        </section>
      </main>
    </div>
  </div>

  <div class="modal-bg" id="modal-bg" onclick="if(event.target===this) closeModal()"><div class="panel modal-card" id="modal-body"></div></div>
  <div class="ctx-menu" id="ctx-menu"></div>
  <div class="toast-stack" id="toast-stack"></div>

  <div id="vg-omnibar-overlay" onclick="if(event.target===this) closeOmnibar()">
    <div id="vg-omnibar-box">
      <input class="vg-omni-input" id="vg-omni-input" placeholder="Hledat soubory, funkce, Time Machine, VaultBio..." oninput="onOmniInput(this.value)" onkeydown="onOmniKey(event)">
      <div class="vg-omni-results" id="vg-omni-results"></div>
    </div>
  </div>

  <script>
    __MAIN_JS__

    function _esc(s) { return String(s ?? '').replace(/[&<>"']/g, function(c) { return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]; }); }

    var HUBS = [
      {
        id: 'home', icon: '🏠', label: 'Přehled & Produkty',
        tabs: [
          { type: 'view', target: 'dashboard', label: '🚀 Launchpad & Přehled' },
          { type: 'link', href: '/timemachine', label: '⏳ Time Machine' },
          { type: 'link', href: '/bio-admin', label: '🔗 VaultBio & Rezervace' },
          { type: 'link', href: '/swarm', label: '🌐 VaultSwarm' },
          { type: 'link', href: '/split', label: '💸 VaultSplit' },
          { type: 'link', href: '/pass', label: '🔐 VaultPass' },
          { type: 'link', href: '/continuity', label: '⚡ Continuity' }
        ]
      },
      {
        id: 'files', icon: '📁', label: 'VaultGrid Cloud',
        tabs: [
          { type: 'view', target: 'files', label: 'Správce souborů (VFS)' },
          { type: 'link', href: '/timemachine', label: '⏳ Time Machine (WORM)' },
          { type: 'link', href: '/swarm', label: '🌐 VaultSwarm (P2P Roj)' },
          { type: 'link', href: '/byos', label: '💾 Vlastní Disky (BYOS)' },
          { type: 'view', target: 'trash', label: 'Koš' }
        ]
      },
      {
        id: 'pc', icon: '🖥️', label: 'VaultGrid Core & PC',
        tabs: [
          { type: 'link', href: '/timemachine', label: '⏳ Zálohy Windows PC' },
          { type: 'link', href: '/gaming', label: '🎮 Cloud Gaming' },
          { type: 'link', href: '/continuity', label: '⚡ Universal Continuity' },
          { type: 'link', href: '/sos', label: '🆘 SOS Vzdálená Pomoc' },
          { type: 'link', href: '/byos', label: '🔗 1-Klik Párování & Core' },
          { type: 'link', href: '/my-pc', label: '🖱️ Moje PC 4.0 (TeamViewer)' },
          { type: 'link', href: '/tunnels', label: '🌐 Edge Tunely & VPN' }
        ]
      },
      {
        id: 'media', icon: '🍿', label: 'Kino, Web & Byznys',
        tabs: [
          { type: 'link', href: '/bio-admin', label: '🔗 VaultBio & Rezervace' },
          { type: 'link', href: '/split', label: '💸 VaultSplit & Záruky' },
          { type: 'link', href: '/shop', label: '🏪 E-Shop 2.0 (QR 0%)' },
          { type: 'link', href: '/cinema', label: '🎬 Cinema PRO & 3D VR' },
          { type: 'view', target: 'studio', label: 'Code Studio & Weby' },
          { type: 'link', href: '/tv', label: '📺 Smart TV Režim' },
          { type: 'link', href: '/meet', label: '🎥 Meet' }
        ]
      },
      {
        id: 'sys', icon: '🛡️', label: 'Bezpečnost & Systém',
        tabs: [
          { type: 'link', href: '/timemachine', label: '⏳ Time Machine (Anti-Ransomware)' },
          { type: 'link', href: '/pass', label: '🔐 VaultPass (Trezor hesel)' },
          { type: 'link', href: '/security', label: '🛡️ Security Shield (A+)' },
          { type: 'view', target: 'fleet', label: '🌐 UniFi Fleet Control' },
          { type: 'view', target: 'users', label: 'Uživatelé & 2FA' },
          { type: 'view', target: 'terminal', label: 'Root Konzole' },
          { type: 'view', target: 'plans', label: 'Tarify' },
          { type: 'view', target: 'settings', label: 'Nastavení' }
        ]
      }
    ];

    function renderV3Subtabs(hubId, activeView) {
      var subBar = document.getElementById('vg-v3-subtabs');
      if (!subBar) return;
      var hub = HUBS.find(function(h) { return h.id === hubId; }) || HUBS[0];
      subBar.innerHTML = hub.tabs.map(function(t) {
        if (t.type === 'link') return '<a class="vg-subtab" href="' + t.href + '">' + t.label + ' ↗</a>';
        return '<div class="vg-subtab ' + (t.target === activeView ? 'active' : '') + '" onclick="goView(\'' + t.target + '\')">' + t.label + '</div>';
      }).join('');
    }

    window.selectV3Hub = function(hubId) {
      var hub = HUBS.find(function(h) { return h.id === hubId; }) || HUBS[0];
      var firstView = hub.tabs.find(function(t) { return t.type === 'view'; });
      if (firstView) window.goView(firstView.target);
      else renderV3Subtabs(hubId, '');
    };

    var origGoView = window.goView;
    window.goView = function(v) {
      if (typeof origGoView === 'function') origGoView(v);
      var ownerHub = HUBS.find(function(h) { return h.tabs.some(function(t) { return t.type === 'view' && t.target === v; }); }) || HUBS[0];
      document.querySelectorAll('.vg-hub-btn').forEach(function(b) { b.classList.toggle('active', b.id === 'hub-btn-' + ownerHub.id); });
      renderV3Subtabs(ownerHub.id, v);
    };

    window.openCoreInstallModal = function() {
      var cmd = 'curl -sSL ' + window.location.origin + '/core/install.sh | bash';
      openModal(
        '<h3 style="margin:0 0 8px;">Nasadit VaultGrid Core na vlastní PC / Server</h3>' +
        '<p style="font-size:13px; color:#94a3b8;">Spusťte tento příkaz na svém Linux/Ubuntu/WSL serveru:</p>' +
        '<input class="input mono" value="' + _esc(cmd) + '" readonly onclick="this.select(); navigator.clipboard.writeText(this.value); toast(\'Zkopírováno.\');" style="margin-bottom:12px;">' +
        '<div style="display:flex; gap:8px; flex-wrap:wrap;">' +
        '<a class="btn btn-primary" href="/byos">🔗 1-Klik Párování Kódem</a>' +
        '<a class="btn" href="/api/agent/download-exe">Windows .EXE</a>' +
        '</div>'
      );
    };

    window.openCoreLicenseModal = function() {
      openModal(
        '<h3 style="margin:0 0 8px;">Aktivovat licenci VaultGrid Core</h3>' +
        '<p style="font-size:13px; color:#94a3b8;">Během Bety použijte bezplatný klíč <code>VG-CORE-BETA-2027-FREE</code>:</p>' +
        '<input class="input mono" id="core-lic-inp" value="VG-CORE-BETA-2027-FREE" style="margin-bottom:12px;">' +
        '<button class="btn btn-primary" onclick="submitCoreLicense()">Aktivovat licenci</button>'
      );
    };

    window.submitCoreLicense = async function() {
      var r = await fetch('/api/core/activate-license', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ license_key: document.getElementById('core-lic-inp').value })
      });
      var d = await r.json();
      if (r.ok) { closeModal(); toast(d.message || 'Aktivováno!'); }
      else toast(d.detail || 'Chyba', true);
    };

    var overlay = document.getElementById('vg-omnibar-overlay');
    var input = document.getElementById('vg-omni-input');
    var results = document.getElementById('vg-omni-results');
    var omniItems = [], omniSelIdx = 0;

    window.openOmnibar = function() { overlay.style.display = 'flex'; input.value = ''; onOmniInput(''); input.focus(); };
    window.closeOmnibar = function() { overlay.style.display = 'none'; };

    document.addEventListener('keydown', function(e) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        if (overlay.style.display === 'flex') closeOmnibar(); else openOmnibar();
      } else if (e.key === 'Escape' && overlay.style.display === 'flex') { closeOmnibar(); }
    });

    window.onOmniInput = async function(q) {
      try {
        var r = await fetch('/api/unified/omni-search?q=' + encodeURIComponent((q || '').trim()));
        var d = await r.json();
        omniItems = d.items || [];
        omniSelIdx = 0; renderOmniResults();
      } catch (err) {}
    };

    function renderOmniResults() {
      if (!omniItems.length) { results.innerHTML = '<div style="padding:16px; text-align:center; color:#94a3b8;">Nic nenalezeno.</div>'; return; }
      results.innerHTML = omniItems.map(function(it, idx) {
        return '<div class="vg-omni-item ' + (idx===omniSelIdx?'sel':'') + '" onclick="runOmniAction(' + idx + ')">' +
          '<div><span style="font-weight:600;">' + (it.icon || '⚡') + ' ' + _esc(it.title) + '</span><div class="vg-omni-sub">' + _esc(it.desc || '') + '</div></div>' +
          '<span class="vg-v3-kbd">' + _esc(it.category || 'Akce') + '</span></div>';
      }).join('');
    }

    window.onOmniKey = function(e) {
      if (e.key === 'ArrowDown') { e.preventDefault(); omniSelIdx = (omniSelIdx + 1) % Math.max(1, omniItems.length); renderOmniResults(); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); omniSelIdx = (omniSelIdx - 1 + omniItems.length) % Math.max(1, omniItems.length); renderOmniResults(); }
      else if (e.key === 'Enter' && omniItems[omniSelIdx]) { e.preventDefault(); runOmniAction(omniSelIdx); }
    };

    window.runOmniAction = function(idx) {
      var it = omniItems[idx]; if (!it) return;
      closeOmnibar();
      if (it.action === 'url') window.location.href = it.url;
      else if (it.action === 'view') goView(it.view);
    };

    fetch('/api/growth/status').then(function(r) { return r.ok ? r.json() : null; }).then(function(g) {
      if (!g) return;
      var b = document.getElementById('vg-g-badge');
      var t = document.getElementById('vg-g-title');
      if (b) b.textContent = g.is_founder ? '🏆 TITAN FOUNDER' : '⚡ TITAN MEMBER';
      if (t) t.textContent = 'Onboarding ' + g.completed_count + '/' + g.total_steps + ' • Bonus +' + g.bonus_gb + ' GB • Pozváno: ' + g.referrals_count;
    }).catch(function(){});

    renderV3Subtabs('home', 'dashboard');
  </script>
</body>
</html>
"""

CORE_INSTALL_SH = r"""#!/usr/bin/env bash
set -euo pipefail
echo "⚡ Instalace VaultGrid Core Node..."
MASTER_URL="__MASTER_URL__"
NODE_ID="__NODE_ID__"
TOKEN="__TOKEN__"
sudo apt-get update -y && sudo apt-get install -y curl python3 python3-pip docker.io
sudo mkdir -p /etc/vaultgrid /var/lib/vaultgrid/sync
sudo tee /etc/vaultgrid/core.json > /dev/null <<EOF
{"server_url":"${MASTER_URL}","node_id":"${NODE_ID}","api_token":"${TOKEN}","sync_dir":"/var/lib/vaultgrid/sync"}
EOF
echo "✅ VaultGrid Core připraven pro uzel ${NODE_ID}."
"""


def register_vaultgrid_unified_core(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    PUBLIC_URL = ctx.get("PUBLIC_URL") or "https://vault-grid.onrender.com"
    require_user = ctx["require_user"]
    current_user = ctx["current_user"]
    save_state = ctx["save_state"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]

    app.router.routes[:] = [
        r for r in app.router.routes
        if not (getattr(r, "path", None) == "/" and "GET" in (getattr(r, "methods", set()) or set()))
    ]

    @app.get("/", response_class=HTMLResponse)
    def titan_v3_index(request: Request):
        import main as _m
        try:
            is_master = getattr(_m, "IS_MASTER_NODE", True)
            if not is_master and not STATE.get("config", {}).get("setup_completed", False):
                from fastapi.responses import RedirectResponse
                return RedirectResponse(url="/setup", status_code=302)

            user = current_user(request)
            def_name = getattr(_m, "DEFAULT_INSTANCE_NAME", "VaultGrid Cloud")
            def_tag = getattr(_m, "DEFAULT_EDITION_TAG", "APEX Titan OS")
            nid = getattr(_m, "NODE_ID", "master")

            css = ""
            if hasattr(_m, "_render_css"):
                try: css = _m._render_css()
                except Exception: pass
            if not css and hasattr(_m, "UNIFIED_CSS"):
                css = _m.UNIFIED_CSS
            if not css and hasattr(_m, "CLASSIC_OMV_GLASS_CSS"):
                css = _m.CLASSIC_OMV_GLASS_CSS

            if not user:
                logo_url = STATE.get("config", {}).get("brand_logo_url", "")
                logo_html = f'<img src="{html.escape(logo_url)}" style="width:36px;height:36px;border-radius:9px;object-fit:cover;">' if logo_url else ""
                login_tpl = getattr(_m, "LOGIN_HTML", "<h2>Přihlášení</h2>")
                rendered_login = (
                    login_tpl
                    .replace("__CSS__", css)
                    .replace("__THEME__", html.escape(STATE.get("config", {}).get("theme", "dark")))
                    .replace("__BRAND_MAIN__", html.escape(STATE.get("config", {}).get("instance_name", def_name)))
                    .replace("__BRAND_SUB__", html.escape(STATE.get("config", {}).get("edition_tag", def_tag)))
                    .replace("__BRAND_LOGO__", logo_html)
                    .replace("__NODE_ID__", html.escape(nid))
                )
                welcome_cta = '<div style="text-align:center;margin-top:16px;font-size:13px;color:#94a3b8;">Ještě nemáš účet? <a href="/welcome" style="color:#38bdf8;font-weight:700;text-decoration:none;">Vytvořit VaultGrid Zdarma (0 Kč) →</a></div>'
                if "</form>" in rendered_login:
                    rendered_login = rendered_login.replace("</form>", "</form>" + welcome_cta, 1)
                return HTMLResponse(rendered_login)

            boot = _m.build_bootstrap(user)
            raw_ws = getattr(_m, "WORKSTATION_HTML", "")
            js_start = raw_ws.find("<script>")
            js_end = raw_ws.rfind("</script>")
            main_js = raw_ws[js_start + 8:js_end] if (js_start != -1 and js_end != -1) else ""

            existing_ids = set(re.findall(r'id=["\']([a-zA-Z0-9_-]+)["\']', WORKSTATION_V3_HTML))
            needed_ids = set(re.findall(r'getElementById\(["\']([a-zA-Z0-9_-]+)["\']\)', main_js))
            missing_ids = sorted(i for i in needed_ids if i not in existing_ids)
            auto_legacy_html = "\n    ".join(f'<input id="{html.escape(mid)}" value="" style="display:none;">' for mid in missing_ids)

            safe_json_fn = getattr(_m, "safe_json_for_html", lambda x: json.dumps(x, default=str))

            page = (
                WORKSTATION_V3_HTML
                .replace("__CSS__", css)
                .replace("__AUTO_LEGACY_IDS__", auto_legacy_html)
                .replace("__THEME__", html.escape(user.get("theme") or STATE.get("config", {}).get("theme", "dark")))
                .replace("__BRAND_MAIN__", html.escape(STATE.get("config", {}).get("instance_name", def_name)))
                .replace("__BRAND_SUB__", html.escape(STATE.get("config", {}).get("edition_tag", def_tag)))
                .replace("__NODE_ID__", html.escape(nid))
                .replace("__MAIN_JS__", main_js)
                .replace("__BOOTSTRAP_JSON__", safe_json_fn(boot))
            )
            return HTMLResponse(page)
        except Exception:
            trace = traceback.format_exc()
            return HTMLResponse(
                f"<pre style='color:#ef4444;background:#060a12;padding:30px;font-size:14px;font-family:monospace;'><h1>500 Error v VaultGrid V3</h1>{html.escape(trace)}</pre>",
                status_code=500
            )

    @router.get("/api/unified/omni-search")
    def omni_search(request: Request, q: str = ""):
        require_user(request)
        query = (q or "").strip().lower()
        items = []
        default_actions = [
            {"title": "Time Machine (Anti-Ransomware WORM Zálohy)", "desc": "Časové snímky složek Windows PC i celého VFS Cloudu", "icon": "⏳", "category": "Bezpečnost", "action": "url", "url": "/timemachine"},
            {"title": "VaultBio & Rezervace (Linktree + Calendly)", "desc": "Osobní vizitka /u/... a kalendář termínů zdarma", "icon": "🔗", "category": "Byznys", "action": "url", "url": "/bio-admin"},
            {"title": "VaultSwarm (Decentralizovaný Cloud Přátel)", "desc": "Šifrované rozdělení souborů na disky přátel za 0 Kč", "icon": "🌐", "category": "Cloud", "action": "url", "url": "/swarm"},
            {"title": "Hardware Hub (Arduino Uno, Servo, RGB & Tlačítko)", "desc": "Ovládání Serva, RGB LEDky a tlačítka z webu i mobilu", "icon": "🤖", "category": "Hardware", "action": "url", "url": "/hardware"},
            {"title": "VaultSplit & Hlídač Záruk (QR vyrovnání)", "desc": "Rozpočítání účtů s přáteli + QR platby + hlídač záruk", "icon": "💸", "category": "Finance", "action": "url", "url": "/split"},
            {"title": "VaultPass (Zero-Knowledge Trezor hesel)", "desc": "Hesla, PINy, generátor a nouzové dědictví", "icon": "🔐", "category": "Bezpečnost", "action": "url", "url": "/pass"},
            {"title": "Cloud Gaming (Hraj PC hry z mobilu)", "desc": "Dotykový herní ovladač na displeji i fyzický Gamepad", "icon": "🎮", "category": "Gaming", "action": "url", "url": "/gaming"},
            {"title": "SOS Vzdálená Pomoc jedním odkazem", "desc": "Podpora pro rodiče a klienty bez registrace", "icon": "🆘", "category": "SOS", "action": "url", "url": "/sos"},
            {"title": "Universal Continuity (Mobil ↔ PC Schránka & AirDrop)", "desc": "Pošli schránku, odkaz, fotku nebo ovládání médií rovnou do PC", "icon": "⚡", "category": "Continuity", "action": "url", "url": "/continuity"},
            {"title": "Cinema PRO & 3D VR Sál (Watch Party)", "desc": "Přehrávač filmů, pokračování ze vteřiny a 3D plátno", "icon": "🎬", "category": "Média", "action": "url", "url": "/cinema"},
            {"title": "VaultCommerce 2.0 (E-Shop s QR platbou 0%)", "desc": "Prodej ze složky VFS bez poplatků a provizí", "icon": "🏪", "category": "Byznys", "action": "url", "url": "/shop"},
            {"title": "1-Klik Párování PC & Vlastní Disk (BYOS)", "desc": "Spáruj domácí PC 6místným kódem nebo přidej HF/S3 disk", "icon": "🔗", "category": "Core", "action": "url", "url": "/byos"},
            {"title": "Moje PC 4.0 (TeamViewer & Wake-on-LAN)", "desc": "Ovládání plochy, Gamepad mód a disky PC", "icon": "🖥️", "category": "PC", "action": "url", "url": "/my-pc"},
            {"title": "VaultGrid Meet (Videohovory)", "desc": "Neomezené WebRTC videohovory bez limitu", "icon": "🎥", "category": "Komunikace", "action": "url", "url": "/meet"},
            {"title": "OS Desktop s okny", "desc": "Prostorová pracovní plocha", "icon": "✨", "category": "OS", "action": "url", "url": "/desktop"},
            {"title": "VaultGrid VR OS", "desc": "3D Brýle & Mixed Reality", "icon": "🥽", "category": "VR", "action": "url", "url": "/vr"},
            {"title": "Pozvánky & Bonusy (+GB)", "desc": "Pozvi přátele a získej +50 GB zdarma", "icon": "🎁", "category": "Bonus", "action": "url", "url": "/growth"},
            {"title": "Security Shield (A+)", "desc": "WAF, Audit & Ochrana proti útokům", "icon": "🛡️", "category": "Bezpečnost", "action": "url", "url": "/security"},
            {"title": "Stáhnout Windows 11 .EXE", "desc": "Virtuální disk V:\\ a PC Agent", "icon": "💻", "category": "Stažení", "action": "url", "url": "/api/agent/download-exe"},
        ]
        for act in default_actions:
            if not query or query in act["title"].lower() or query in act["desc"].lower():
                items.append(act)
        for f in STATE.get("files", []):
            if f.get("trashed"):
                continue
            fname = f.get("name", "")
            if query and query in fname.lower():
                items.append({"title": fname, "desc": f"Soubor ({round(f.get('size_bytes',0)/1024,1)} KB)", "icon": "📄", "category": "VFS", "action": "url", "url": f"/api/files/raw/{f['id']}"})
            if len(items) >= 15:
                break
        return {"ok": True, "items": items[:15]}

    @router.get("/core/install.sh", response_class=PlainTextResponse)
    def core_install_script(token: str = ""):
        return PlainTextResponse(CORE_INSTALL_SH.replace("__MASTER_URL__", PUBLIC_URL).replace("__NODE_ID__", f"core-{uuid.uuid4().hex[:6]}").replace("__TOKEN__", token or "vg_core_token"))

    @router.post("/api/core/activate-license")
    async def activate_core_license(request: Request):
        u = require_user(request)
        key = str((await request.json()).get("license_key") or "").strip().upper()
        if not (key.startswith("VG-CORE-") and len(key) >= 16):
            raise HTTPException(status_code=400, detail="Neplatný licenční klíč")
        STATE["config"]["core_licensed"] = True
        STATE["config"]["core_license_key"] = key
        add_audit(u["username"], "CORE_LICENSE", "INFO", f"Aktivována licence: {key[:12]}...")
        save_state(STATE, sync_hf=True)
        return {"ok": True, "message": "Licence VaultGrid Core aktivována!"}

    app.include_router(router)
