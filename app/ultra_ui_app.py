import os
import re
import uuid
import mimetypes
from typing import Dict, Any, List
from fastapi import APIRouter, Request, HTTPException

ULTRA_CORE_VIEWS_HTML = r"""
<!-- ==================== 0. COMMAND CENTER ==================== -->
<section class="vg-view active" id="v-dashboard">
  <div class="vg-kpi-grid">
    <div class="vg-kpi">
      <div class="vg-kpi-lbl"><span>CPU Zatížení</span><span class="mono" id="kpi-cpu-badge">LIVE</span></div>
      <div class="vg-kpi-val" id="kpi-cpu">0%</div>
      <div class="vg-meter"><div class="vg-meter-bar" id="bar-cpu" style="width:2%;"></div></div>
      <div class="vg-kpi-sub" id="kpi-uptime">Uptime: --</div>
    </div>
    <div class="vg-kpi">
      <div class="vg-kpi-lbl"><span>Paměť RAM</span><span class="mono" id="kpi-ram-sub">0 / 0 MB</span></div>
      <div class="vg-kpi-val" id="kpi-ram">0%</div>
      <div class="vg-meter"><div class="vg-meter-bar" id="bar-ram" style="width:2%;"></div></div>
      <div class="vg-kpi-sub" id="kpi-db-ms">SQLite WAL: -- ms</div>
    </div>
    <div class="vg-kpi">
      <div class="vg-kpi-lbl"><span>VFS Úložiště</span><span class="mono" id="kpi-plan-lbl">CORE</span></div>
      <div class="vg-kpi-val" id="kpi-storage">0 MB</div>
      <div class="vg-meter"><div class="vg-meter-bar" id="bar-storage" style="width:3%;"></div></div>
      <div class="vg-kpi-sub" id="kpi-files-cnt">0 položek • 0 uživatelů</div>
    </div>
    <div class="vg-kpi">
      <div class="vg-kpi-lbl"><span>P2P Uzly & Síť</span><span class="mono" id="kpi-net-rate">0 KB/s</span></div>
      <div class="vg-kpi-val" id="kpi-peers">0</div>
      <div class="vg-kpi-sub" id="kpi-peers-sub">0 WebRTC • 0 WS Agentů</div>
    </div>
  </div>

  <!-- ŽIVÉ SVG GRAFY + RYCHLÉ AKCE -->
  <div class="vg-grid-2">
    <div class="vg-card">
      <div class="vg-card-hd">
        <h3 class="vg-card-title">Živá telemetrie serveru (CPU & RAM)</h3>
        <span class="vg-pill ok" id="sse-pill">● SSE STREAM</span>
      </div>
      <svg class="vg-svg-chart" id="tele-svg" viewBox="0 0 600 130" preserveAspectRatio="none">
        <defs>
          <linearGradient id="gradCpu" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.35"/>
            <stop offset="100%" stop-color="#38bdf8" stop-opacity="0.0"/>
          </linearGradient>
        </defs>
        <line x1="0" y1="32" x2="600" y2="32" stroke="rgba(255,255,255,0.06)" stroke-dasharray="4 4"/>
        <line x1="0" y1="65" x2="600" y2="65" stroke="rgba(255,255,255,0.06)" stroke-dasharray="4 4"/>
        <line x1="0" y1="98" x2="600" y2="98" stroke="rgba(255,255,255,0.06)" stroke-dasharray="4 4"/>
        <path id="svg-cpu-area" fill="url(#gradCpu)" d=""/>
        <polyline id="svg-cpu-line" fill="none" stroke="#38bdf8" stroke-width="2.2" points=""/>
        <polyline id="svg-ram-line" fill="none" stroke="#a855f7" stroke-width="2" stroke-dasharray="5 3" points=""/>
      </svg>
      <div style="display:flex; justify-content:space-between; font-size:11.5px; color:var(--text-muted); margin-top:8px;">
        <span><span style="color:#38bdf8;">━━</span> CPU % &nbsp;&nbsp; <span style="color:#a855f7;">╌╌</span> RAM %</span>
        <span class="mono" id="kpi-disk-free">Disk volný: -- GB</span>
      </div>
    </div>

    <div class="vg-card">
      <div class="vg-card-hd">
        <h3 class="vg-card-title">Jádrové moduly platformy</h3>
        <span class="vg-pill accent mono" id="dash-node-lbl">master</span>
      </div>
      <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px;">
        <a class="vg-btn" href="/rtc-pc" style="justify-content:flex-start;">⚡ P2P WebRTC (60 FPS)</a>
        <a class="vg-btn" href="/delta" style="justify-content:flex-start;">📦 4MB Delta Sync</a>
        <a class="vg-btn" href="/my-pc" style="justify-content:flex-start;">🖥️ Moje PC & WoL</a>
        <a class="vg-btn" href="/byos" style="justify-content:flex-start;">🔗 Core & BYOS Pooly</a>
        <a class="vg-btn" href="/tunnels" style="justify-content:flex-start;">🌐 Edge HTTPS Tunely</a>
        <a class="vg-btn" href="/timemachine" style="justify-content:flex-start;">⏳ WORM Time Machine</a>
        <a class="vg-btn" href="/apps" style="justify-content:flex-start;">🐳 Docker Store</a>
        <a class="vg-btn" href="/security" style="justify-content:flex-start;">🛡️ Security Shield A+</a>
      </div>
    </div>
  </div>

  <!-- SLUŽBY & AUDIT LOG -->
  <div class="vg-grid-equal">
    <div class="vg-card">
      <div class="vg-card-hd"><h3 class="vg-card-title">Stav systémových subsystémů</h3></div>
      <table class="vg-table">
        <thead><tr><th>Subsystém</th><th>Rozhraní</th><th>Stav</th></tr></thead>
        <tbody>
          <tr><td><strong>SQLite WAL Index</strong></td><td class="mono" id="svc-db-path">WAL</td><td><span class="vg-pill ok">AKTIVNÍ</span></td></tr>
          <tr><td><strong>WebRTC P2P Signalling</strong></td><td class="mono">/ws/webrtc</td><td><span class="vg-pill ok">READY</span></td></tr>
          <tr><td><strong>Delta Chunked Engine</strong></td><td class="mono">/api/delta/*</td><td><span class="vg-pill ok">4MB SHA-256</span></td></tr>
          <tr><td><strong>Supabase Auth & DB</strong></td><td class="mono">users / vfs_items</td><td><span class="vg-pill ok" id="svc-sb-pill">ONLINE</span></td></tr>
          <tr><td><strong>Hugging Face Storage</strong></td><td class="mono" id="svc-hf-lbl">dataset</td><td><span class="vg-pill ok" id="svc-hf-pill">READY</span></td></tr>
        </tbody>
      </table>
    </div>
    <div class="vg-card">
      <div class="vg-card-hd">
        <h3 class="vg-card-title">Poslední události & Audit</h3>
        <button class="vg-btn vg-btn-sm" onclick="refreshBootstrap()">🔄 Obnovit</button>
      </div>
      <div id="dash-audit-list" style="max-height:240px; overflow-y:auto;"></div>
    </div>
  </div>
</section>

<!-- ==================== 1. VFS EXPLORER 4.0 ==================== -->
<section class="vg-view" id="v-files">
  <div class="vg-card-hd" style="margin-bottom:14px;">
    <div>
      <h2 style="margin:0; font-size:20px;">Cloud Drive (VFS Explorer 4.0)</h2>
      <div class="mono" id="vfs-breadcrumb" style="font-size:12px; color:var(--accent); margin-top:3px;">/</div>
    </div>
    <div style="display:flex; gap:7px; flex-wrap:wrap; align-items:center;">
      <input class="vg-inp" id="vfs-search" placeholder="🔍 Hledat soubory (<2ms SQL)..." style="width:200px;" oninput="onVfsSearch(this.value)">
      <button class="vg-btn vg-btn-sm" id="btn-vfs-up" onclick="vfsGoUp()" style="display:none;">⬆️ Nahoru</button>
      <button class="vg-btn vg-btn-sm" id="btn-view-toggle" onclick="toggleVfsMode()">Pohled: Mřížka</button>
      <button class="vg-btn vg-btn-sm" onclick="openMkdirModal()">+ Složka</button>
      <button class="vg-btn vg-btn-sm" onclick="openNewFileModal()">+ Soubor</button>
      <label class="vg-btn vg-btn-sm vg-btn-primary" style="cursor:pointer;">
        ⬆️ Nahrát
        <input type="file" multiple style="display:none;" onchange="handleUploadFiles(this.files)">
      </label>
    </div>
  </div>

  <!-- HROMADNÉ AKCE -->
  <div id="vfs-batch-bar" style="display:none; padding:10px 14px; border-radius:11px; background:var(--accent-soft); border:1px solid var(--accent-glow); margin-bottom:12px; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
    <span><strong id="vfs-batch-cnt">0</strong> vybraných položek</span>
    <div style="display:flex; gap:6px;">
      <button class="vg-btn vg-btn-sm" onclick="batchAcl('public')">Public</button>
      <button class="vg-btn vg-btn-sm" onclick="batchAcl('private')">Private</button>
      <button class="vg-btn vg-btn-sm vg-btn-danger" onclick="batchTrash()">Do koše</button>
      <button class="vg-btn vg-btn-sm" onclick="clearVfsSelection()">Zrušit</button>
    </div>
  </div>

  <!-- DROPZONE + UPLOAD PROGRESS -->
  <div class="vfs-dropzone" id="vfs-dropzone">
    Přetáhni sem soubory — menší do 20 MB se nahrají okamžitě, větší automaticky přes <strong>4 MB SHA-256 Delta Engine</strong>.
    <div id="vfs-up-prog" style="display:none; margin-top:10px;">
      <div style="display:flex; justify-content:space-between; font-size:12px;">
        <span id="vfs-up-lbl">Nahrávám...</span>
        <span class="mono" id="vfs-up-pct">0%</span>
      </div>
      <div class="vg-meter"><div class="vg-meter-bar" id="vfs-up-bar"></div></div>
    </div>
  </div>

  <!-- 3-SLOUPCOVÝ EXPLORER -->
  <div class="vfs-layout">
    <aside class="vg-card vfs-tree-pane" style="padding:12px;">
      <div style="font-size:11px; font-weight:700; text-transform:uppercase; color:var(--text-dim); margin-bottom:8px;">Složky</div>
      <div id="vfs-tree"></div>
    </aside>

    <div id="vfs-list-area"></div>

    <aside class="vg-card vfs-insp-pane" id="vfs-inspector" style="padding:16px;">
      <div style="color:var(--text-dim); font-size:12.5px;">Vyber soubor pro náhled, detaily a sdílení.</div>
    </aside>
  </div>
</section>

<!-- ==================== 2. KOŠ ==================== -->
<section class="vg-view" id="v-trash">
  <div class="vg-card-hd">
    <h2 style="margin:0; font-size:20px;">Koš obnovení</h2>
    <button class="vg-btn vg-btn-danger" onclick="emptyTrashNow()">🗑️ Vysypat celý koš</button>
  </div>
  <div class="vfs-grid" id="trash-list-grid"></div>
</section>
"""

ULTRA_CORE_JS = r"""
let VFS_CUR_DIR = null;
let VFS_VIEW_MODE = localStorage.getItem('vg_vfs_mode') || 'grid';
let VFS_SELECTED = new Set();
let VFS_ACTIVE_ITEM = null;
let VFS_SEARCH_QUERY = '';
let SSE_SOURCE = null;

function fmtBytes(n) {
  let v = Number(n || 0), u = ['B', 'KB', 'MB', 'GB', 'TB'], i = 0;
  while (v >= 1024 && i < u.length - 1) { v /= 1024; i++; }
  return (i < 2 ? v.toFixed(1) : v.toFixed(2)) + ' ' + u[i];
}

function fmtUptime(sec) {
  sec = Math.floor(sec || 0);
  const d = Math.floor(sec / 86400);
  const h = Math.floor((sec % 86400) / 3600);
  const m = Math.floor((sec % 3600) / 60);
  return (d ? d + 'd ' : '') + h + 'h ' + m + 'm';
}

function fileIcon(it) {
  if (it.type === 'folder') return it.locked ? '🔐' : '📁';
  const n = (it.name || '').toLowerCase();
  if (/\.(mp4|mov|mkv|webm|avi)$/.test(n)) return '🎬';
  if (/\.(mp3|wav|flac|ogg)$/.test(n)) return '🎵';
  if (/\.(png|jpg|jpeg|gif|webp|svg)$/.test(n)) return '🖼️';
  if (/\.(html|css|js|py|json|md)$/.test(n)) return '💻';
  if (/\.(pdf)$/.test(n)) return '📕';
  if (/\.(zip|rar|7z|iso)$/.test(n)) return '📦';
  return '📄';
}

// ==================== TELEMETRY SSE & SVG GRAFY ====================
function renderSparkline(history) {
  if (!history || history.length < 2) return;
  const w = 600, h = 130;
  const step = w / Math.max(1, history.length - 1);
  const cpuPts = history.map((pt, i) => `${(i * step).toFixed(1)},${(h - (Math.min(100, pt.cpu_pct || 0) / 100) * (h - 10) - 5).toFixed(1)}`);
  const ramPts = history.map((pt, i) => `${(i * step).toFixed(1)},${(h - (Math.min(100, pt.ram_pct || 0) / 100) * (h - 10) - 5).toFixed(1)}`);
  const cpuLine = document.getElementById('svg-cpu-line');
  const cpuArea = document.getElementById('svg-cpu-area');
  const ramLine = document.getElementById('svg-ram-line');
  if (cpuLine) cpuLine.setAttribute('points', cpuPts.join(' '));
  if (ramLine) ramLine.setAttribute('points', ramPts.join(' '));
  if (cpuArea) cpuArea.setAttribute('d', `M 0,${h} L ${cpuPts.join(' L ')} L ${w},${h} Z`);
}

function applyTelemetry(payload) {
  const c = payload.current || {};
  const db = payload.db || {};
  const setText = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = v; };
  const setW = (id, pct) => { const el = document.getElementById(id); if (el) el.style.width = Math.max(2, Math.min(100, pct)) + '%'; };

  setText('kpi-cpu', (c.cpu_pct ?? 0) + '%');
  setW('bar-cpu', c.cpu_pct || 0);
  setText('kpi-uptime', 'Uptime: ' + fmtUptime(c.uptime_sec));

  setText('kpi-ram', (c.ram_pct ?? 0) + '%');
  setW('bar-ram', c.ram_pct || 0);
  setText('kpi-ram-sub', `${c.ram_used_mb || 0} / ${c.ram_total_mb || 0} MB`);
  setText('kpi-db-ms', `SQLite WAL: ${db.query_ms ?? '-'} ms`);
  if (db.journal_mode) setText('svc-db-path', `${db.journal_mode.toUpperCase()} (${db.db_size_kb || 0} KB)`);

  setText('kpi-peers', c.active_peers || 0);
  setText('kpi-peers-sub', `${c.rtc_hosts || 0} WebRTC • ${c.ws_agents || 0} WS Agentů`);
  setText('kpi-net-rate', `↓${c.net_rx_kb || 0} ↑${c.net_tx_kb || 0} KB/s`);
  setText('kpi-disk-free', `Disk volný: ${c.disk_free_gb || 0} / ${c.disk_total_gb || 0} GB`);

  renderSparkline(payload.history || []);
}

function startTelemetryStream() {
  if (SSE_SOURCE) return;
  fetch('/api/telemetry/live').then(r => r.ok ? r.json() : null).then(d => { if (d) applyTelemetry(d); }).catch(() => {});
  if (window.EventSource) {
    SSE_SOURCE = new EventSource('/api/telemetry/stream');
    SSE_SOURCE.onmessage = (ev) => {
      try { applyTelemetry(JSON.parse(ev.data)); } catch (e) {}
    };
    SSE_SOURCE.onerror = () => {
      const p = document.getElementById('sse-pill');
      if (p) { p.textContent = '○ RECONNECTING'; p.className = 'vg-pill warn'; }
    };
    SSE_SOURCE.onopen = () => {
      const p = document.getElementById('sse-pill');
      if (p) { p.textContent = '● SSE STREAM'; p.className = 'vg-pill ok'; }
    };
  }
}

// ==================== DASHBOARD & AUDIT ====================
function renderDashboardCore() {
  const c = BOOT.config || {};
  const files = (BOOT.files || []).filter(f => !f.trashed);
  const usedBytes = BOOT.storage_used_bytes || 0;
  const qMb = c.quota_mb || 2048;
  const usedMb = usedBytes / (1024 * 1024);

  document.getElementById('kpi-storage').textContent = fmtBytes(usedBytes);
  document.getElementById('bar-storage').style.width = Math.min(100, Math.max(3, (usedMb / qMb) * 100)) + '%';
  document.getElementById('kpi-plan-lbl').textContent = String(c.plan || 'core').toUpperCase();
  document.getElementById('kpi-files-cnt').textContent = `${files.length} položek • ${(BOOT.users || []).length} uživatelů`;
  document.getElementById('dash-node-lbl').textContent = c.node_id || 'master';

  document.getElementById('svc-sb-pill').textContent = BOOT.supabase_connected ? 'ONLINE' : 'LOCAL';
  document.getElementById('svc-hf-lbl').textContent = BOOT.hf_repo || 'local';
  document.getElementById('svc-hf-pill').textContent = BOOT.hf_connected ? 'SYNCED' : 'LOCAL';

  document.getElementById('sb-quota').textContent = `${usedMb.toFixed(1)} / ${qMb} MB`;
  document.getElementById('sb-meter').style.width = Math.min(100, Math.max(3, (usedMb / qMb) * 100)) + '%';

  const logs = BOOT.audit_logs || [];
  document.getElementById('dash-audit-list').innerHTML = logs.slice(0, 20).map(l => {
    const cls = l.level === 'ALERT' ? 'bad' : (l.level === 'WARN' ? 'warn' : 'ok');
    return `<div style="display:flex; justify-content:space-between; gap:8px; padding:7px 0; border-bottom:1px solid var(--border); font-size:12px;">
      <div><span class="vg-pill ${cls}">${esc(l.level)}</span> <strong style="margin-left:4px;">${esc(l.actor)}</strong>: ${esc(l.detail)}</div>
      <span class="mono" style="color:var(--text-dim); font-size:11px; flex-shrink:0;">${esc((l.at || '').slice(11, 19))}</span>
    </div>`;
  }).join('') || '<div style="color:var(--text-dim);">Žádné události.</div>';
}

// ==================== VFS EXPLORER 4.0 ====================
function getVfsChain(folderId) {
  const files = BOOT.files || [];
  const chain = [];
  let ptr = folderId ? files.find(f => f.id === folderId) : null;
  while (ptr) {
    chain.unshift(ptr);
    ptr = ptr.parent_id ? files.find(f => f.id === ptr.parent_id) : null;
  }
  return chain;
}

function renderVfsTree() {
  const folders = (BOOT.files || []).filter(f => f.type === 'folder' && !f.trashed);
  const el = document.getElementById('vfs-tree');
  if (!el) return;
  let html = `<div class="vfs-tree-item ${VFS_CUR_DIR === null ? 'active' : ''}" onclick="openVfsDir(null)">🏠 Kořen (/)</div>`;
  html += folders.map(f => `<div class="vfs-tree-item ${VFS_CUR_DIR === f.id ? 'active' : ''}" onclick="openVfsDir('${esc(f.id)}')">📁 ${esc(f.name)}</div>`).join('');
  el.innerHTML = html;
}

function openVfsDir(fid) {
  VFS_CUR_DIR = fid;
  VFS_SEARCH_QUERY = '';
  const srch = document.getElementById('vfs-search');
  if (srch) srch.value = '';
  clearVfsSelection();
  renderVfs();
}

function vfsGoUp() {
  if (!VFS_CUR_DIR) return;
  const cur = (BOOT.files || []).find(f => f.id === VFS_CUR_DIR);
  openVfsDir(cur ? (cur.parent_id || null) : null);
}

function toggleVfsMode() {
  VFS_VIEW_MODE = VFS_VIEW_MODE === 'grid' ? 'table' : 'grid';
  localStorage.setItem('vg_vfs_mode', VFS_VIEW_MODE);
  renderVfs();
}

function onVfsSearch(q) {
  VFS_SEARCH_QUERY = (q || '').trim().toLowerCase();
  renderVfs();
}

function renderVfs() {
  renderVfsTree();
  const files = (BOOT.files || []).filter(f => !f.trashed);
  const chain = getVfsChain(VFS_CUR_DIR);
  document.getElementById('vfs-breadcrumb').textContent = '/' + chain.map(c => c.name).join('/');
  document.getElementById('btn-vfs-up').style.display = VFS_CUR_DIR ? 'inline-flex' : 'none';
  document.getElementById('btn-view-toggle').textContent = VFS_VIEW_MODE === 'grid' ? 'Pohled: Mřížka' : 'Pohled: Tabulka';

  let list = VFS_SEARCH_QUERY
    ? files.filter(f => f.name.toLowerCase().includes(VFS_SEARCH_QUERY))
    : files.filter(f => (f.parent_id || null) === VFS_CUR_DIR);

  list.sort((a, b) => {
    if (a.type !== b.type) return a.type === 'folder' ? -1 : 1;
    return a.name.localeCompare(b.name, 'cs');
  });

  const box = document.getElementById('vfs-list-area');
  if (!list.length) {
    box.innerHTML = '<div class="vg-card" style="text-align:center; color:var(--text-dim); padding:34px;">Tato složka je prázdná.</div>';
    return;
  }

  if (VFS_VIEW_MODE === 'grid') {
    box.innerHTML = `<div class="vfs-grid">${list.map(it => {
      const sel = VFS_SELECTED.has(it.id);
      return `<div class="vfs-item-card ${sel ? 'selected' : ''}"
                   onclick="onItemClick(event, '${esc(it.id)}')"
                   ondblclick="onItemDblClick('${esc(it.id)}')"
                   oncontextmenu="openVfsCtx(event, '${esc(it.id)}')">
        <div style="display:flex; justify-content:space-between; align-items:flex-start;">
          <span style="font-size:28px;">${fileIcon(it)}</span>
          <input type="checkbox" ${sel ? 'checked' : ''} onclick="event.stopPropagation(); toggleSelectItem('${esc(it.id)}')">
        </div>
        <strong style="font-size:13px; word-break:break-word;">${esc(it.name)}</strong>
        <div style="display:flex; justify-content:space-between; font-size:11px; color:var(--text-dim);">
          <span>${it.type === 'folder' ? 'Složka' : fmtBytes(it.size_bytes)}</span>
          <span>${it.acl === 'public' ? '🌐' : '🔒'}</span>
        </div>
      </div>`;
    }).join('')}</div>`;
  } else {
    box.innerHTML = `<div class="vg-card" style="padding:0; overflow-x:auto;"><table class="vg-table">
      <thead><tr><th style="width:32px;"></th><th>Název</th><th>Velikost</th><th>Přístup</th><th>Akce</th></tr></thead>
      <tbody>${list.map(it => {
        const sel = VFS_SELECTED.has(it.id);
        return `<tr onclick="onItemClick(event, '${esc(it.id)}')" ondblclick="onItemDblClick('${esc(it.id)}')" oncontextmenu="openVfsCtx(event, '${esc(it.id)}')">
          <td><input type="checkbox" ${sel ? 'checked' : ''} onclick="event.stopPropagation(); toggleSelectItem('${esc(it.id)}')"></td>
          <td><strong>${fileIcon(it)} ${esc(it.name)}</strong></td>
          <td class="mono">${it.type === 'folder' ? '-' : fmtBytes(it.size_bytes)}</td>
          <td><span class="vg-pill ${it.acl === 'public' ? 'ok' : ''}">${esc(it.acl || 'private')}</span></td>
          <td><button class="vg-btn vg-btn-sm" onclick="event.stopPropagation(); openVfsCtx(event, '${esc(it.id)}')">⋯</button></td>
        </tr>`;
      }).join('')}</tbody>
    </table></div>`;
  }
}

function toggleSelectItem(id) {
  if (VFS_SELECTED.has(id)) VFS_SELECTED.delete(id); else VFS_SELECTED.add(id);
  const bar = document.getElementById('vfs-batch-bar');
  document.getElementById('vfs-batch-cnt').textContent = VFS_SELECTED.size;
  bar.style.display = VFS_SELECTED.size > 0 ? 'flex' : 'none';
  renderVfs();
}

function clearVfsSelection() {
  VFS_SELECTED.clear();
  document.getElementById('vfs-batch-bar').style.display = 'none';
  renderVfs();
}

function onItemClick(ev, id) {
  const it = (BOOT.files || []).find(f => f.id === id);
  if (!it) return;
  VFS_ACTIVE_ITEM = it;
  renderInspector(it);
}

function onItemDblClick(id) {
  const it = (BOOT.files || []).find(f => f.id === id);
  if (!it) return;
  if (it.type === 'folder') openVfsDir(it.id);
  else if (/\.(html|htm|css|js|json|py|md|txt)$/i.test(it.name) && typeof openStudioTab === 'function') {
    goView('studio');
    openStudioTab(it.id);
  } else {
    window.open(getDownloadUrl(it), '_blank');
  }
}

function getDownloadUrl(it) {
  if (it.is_delta) return `/api/delta/stream/${encodeURIComponent(it.id)}`;
  const tok = it.share_token ? `?token=${encodeURIComponent(it.share_token)}` : '';
  return `/api/files/raw/${encodeURIComponent(it.id)}${tok}`;
}

function renderInspector(it) {
  const el = document.getElementById('vfs-inspector');
  if (!el) return;
  if (it.type === 'folder') {
    el.innerHTML = `<div style="font-size:32px; margin-bottom:6px;">${fileIcon(it)}</div>
      <h3 style="margin:0 0 6px; word-break:break-word;">${esc(it.name)}</h3>
      <div style="font-size:12px; color:var(--text-muted); margin-bottom:14px;">Složka • Přístup: <strong>${esc(it.acl)}</strong></div>
      <button class="vg-btn vg-btn-primary" style="width:100%; margin-bottom:8px;" onclick="openVfsDir('${esc(it.id)}')">Otevřít složku</button>
      <button class="vg-btn vg-btn-danger" style="width:100%;" onclick="trashSingle('${esc(it.id)}')">Přesunout do koše</button>`;
    return;
  }

  const dlUrl = getDownloadUrl(it);
  const fullShare = location.origin + dlUrl;
  let preview = '';
  if (/\.(mp4|webm|mov|mkv)$/i.test(it.name)) preview = `<video src="${dlUrl}" controls style="width:100%; border-radius:9px; margin-bottom:10px; max-height:190px; background:#000;"></video>`;
  else if (/\.(mp3|wav|ogg)$/i.test(it.name)) preview = `<audio src="${dlUrl}" controls style="width:100%; margin-bottom:10px;"></audio>`;
  else if (/\.(png|jpg|jpeg|gif|webp|svg)$/i.test(it.name)) preview = `<img src="${dlUrl}" style="width:100%; border-radius:9px; margin-bottom:10px; max-height:190px; object-fit:contain; background:#000;">`;

  el.innerHTML = `${preview}
    <h3 style="margin:0 0 4px; font-size:14.5px; word-break:break-word;">${fileIcon(it)} ${esc(it.name)}</h3>
    <div class="mono" style="font-size:11.5px; color:var(--text-muted); margin-bottom:12px;">${fmtBytes(it.size_bytes)} • ${it.is_delta ? 'Delta 4MB' : 'Standard'} • ${esc(it.acl)}</div>
    <div style="display:flex; flex-direction:column; gap:7px;">
      <a class="vg-btn vg-btn-primary" href="${dlUrl}" target="_blank">⬇️ Otevřít / Stáhnout</a>
      <button class="vg-btn" onclick="navigator.clipboard.writeText('${esc(fullShare)}'); toast('Odkaz zkopírován!');">🔗 Kopírovat sdílecí odkaz</button>
      <button class="vg-btn" onclick="toggleFileAcl('${esc(it.id)}', '${it.acl === 'public' ? 'private' : 'public'}')">${it.acl === 'public' ? '🔒 Nastavit Private' : '🌐 Publikovat Public'}</button>
      <button class="vg-btn" onclick="promptRename('${esc(it.id)}', '${esc(it.name)}')">✏️ Přejmenovat</button>
      <button class="vg-btn vg-btn-danger" onclick="trashSingle('${esc(it.id)}')">🗑️ Do koše</button>
    </div>`;
}

function openVfsCtx(ev, id) {
  ev.preventDefault();
  ev.stopPropagation();
  const it = (BOOT.files || []).find(f => f.id === id);
  if (!it) return;
  const menu = document.getElementById('vg-ctx');
  menu.innerHTML = `
    <button class="vg-ctx-btn" onclick="onItemDblClick('${esc(id)}')">📂 Otevřít</button>
    ${it.type === 'file' ? `<button class="vg-ctx-btn" onclick="navigator.clipboard.writeText(location.origin + getDownloadUrl(BOOT.files.find(x=>x.id==='${esc(id)}'))); toast('Odkaz zkopírován!');">🔗 Kopírovat odkaz</button>` : ''}
    <button class="vg-ctx-btn" onclick="promptRename('${esc(id)}', '${esc(it.name)}')">✏️ Přejmenovat</button>
    <button class="vg-ctx-btn danger" onclick="trashSingle('${esc(id)}')">🗑️ Přesunout do koše</button>`;
  menu.style.left = Math.min(window.innerWidth - 205, ev.clientX) + 'px';
  menu.style.top = Math.min(window.innerHeight - 160, ev.clientY) + 'px';
  menu.style.display = 'block';
}

function openMkdirModal() {
  openModal(`<h3 style="margin:0 0 12px;">Nová složka</h3>
    <input class="vg-inp" id="m-fld-name" placeholder="Název složky" style="margin-bottom:12px;">
    <button class="vg-btn vg-btn-primary" style="width:100%;" onclick="submitMkdir()">Vytvořit složku</button>`);
  setTimeout(() => document.getElementById('m-fld-name')?.focus(), 50);
}

async function submitMkdir() {
  const name = document.getElementById('m-fld-name').value.trim();
  if (!name) return;
  await fetch('/api/ultra/files/mkdir', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({ name, parent_id: VFS_CUR_DIR })
  });
  closeModal();
  toast('Složka vytvořena.');
  await refreshBootstrap();
}

function openNewFileModal() {
  openModal(`<h3 style="margin:0 0 12px;">Nový textový / web soubor</h3>
    <input class="vg-inp" id="m-file-name" placeholder="index.html nebo poznamka.md" style="margin-bottom:12px;">
    <button class="vg-btn vg-btn-primary" style="width:100%;" onclick="submitNewFile()">Vytvořit soubor</button>`);
  setTimeout(() => document.getElementById('m-file-name')?.focus(), 50);
}

async function submitNewFile() {
  const name = document.getElementById('m-file-name').value.trim();
  if (!name) return;
  await fetch('/api/ultra/files/create', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({ name, parent_id: VFS_CUR_DIR, content: '' })
  });
  closeModal();
  toast('Soubor vytvořen.');
  await refreshBootstrap();
}

async function promptRename(id, oldName) {
  const nn = prompt('Nový název:', oldName);
  if (!nn || nn.trim() === oldName) return;
  await fetch('/api/ultra/files/rename', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({ id, name: nn.trim() })
  });
  toast('Přejmenováno.');
  await refreshBootstrap();
}

async function toggleFileAcl(id, acl) {
  await fetch('/api/ultra/files/acl', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({ ids: [id], acl })
  });
  toast('Oprávnění změněno na ' + acl);
  await refreshBootstrap();
}

async function trashSingle(id) {
  await fetch('/api/ultra/files/trash', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({ ids: [id], trashed: true })
  });
  toast('Přesunuto do koše.');
  await refreshBootstrap();
}

async function batchAcl(acl) {
  await fetch('/api/ultra/files/acl', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({ ids: Array.from(VFS_SELECTED), acl })
  });
  clearVfsSelection();
  toast('Oprávnění aktualizováno.');
  await refreshBootstrap();
}

async function batchTrash() {
  await fetch('/api/ultra/files/trash', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({ ids: Array.from(VFS_SELECTED), trashed: true })
  });
  clearVfsSelection();
  toast('Přesunuto do koše.');
  await refreshBootstrap();
}

// CHYTRÝ UPLOAD: <= 20 MB STANDARD, > 20 MB AUTOMATICKY 4MB DELTA CHUNKED!
async function handleUploadFiles(fileList) {
  if (!fileList || !fileList.length) return;
  const pBox = document.getElementById('vfs-up-prog');
  const pLbl = document.getElementById('vfs-up-lbl');
  const pPct = document.getElementById('vfs-up-pct');
  const pBar = document.getElementById('vfs-up-bar');
  pBox.style.display = 'block';

  for (const file of Array.from(fileList)) {
    if (file.size > 20 * 1024 * 1024) {
      await uploadViaDelta(file, pLbl, pPct, pBar);
    } else {
      pLbl.textContent = `Nahrávám ${file.name}...`;
      pPct.textContent = '50%';
      pBar.style.width = '50%';
      const fd = new FormData();
      fd.append('file', file);
      if (VFS_CUR_DIR) fd.append('parent_id', VFS_CUR_DIR);
      const r = await fetch('/api/files/upload', { method: 'POST', body: fd });
      if (!r.ok) toast('Chyba uploadu: ' + file.name, true);
      pPct.textContent = '100%';
      pBar.style.width = '100%';
    }
  }
  setTimeout(() => { pBox.style.display = 'none'; }, 1200);
  toast('Nahrávání dokončeno!');
  await refreshBootstrap();
}

async function uploadViaDelta(file, pLbl, pPct, pBar) {
  const CSIZE = 4 * 1024 * 1024;
  const total = Math.max(1, Math.ceil(file.size / CSIZE));
  pLbl.textContent = `Delta SHA-256: ${file.name}...`;
  const hashes = [];
  for (let i = 0; i < total; i++) {
    const sl = file.slice(i * CSIZE, Math.min(file.size, (i + 1) * CSIZE));
    const dg = await crypto.subtle.digest('SHA-256', await sl.arrayBuffer());
    hashes.push(Array.from(new Uint8Array(dg)).map(b => b.toString(16).padStart(2, '0')).join(''));
  }
  const plan = await (await fetch('/api/delta/plan', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ hashes }) })).json();
  const miss = new Set(plan.missing || []);
  const doneNow = new Set();
  for (let i = 0; i < total; i++) {
    const h = hashes[i];
    if (miss.has(h) && !doneNow.has(h)) {
      pLbl.textContent = `Delta blok ${i + 1}/${total}: ${file.name}`;
      await fetch('/api/delta/chunk/' + h, { method: 'PUT', headers: {'Content-Type': 'application/octet-stream'}, body: file.slice(i * CSIZE, Math.min(file.size, (i + 1) * CSIZE)) });
      doneNow.add(h);
    }
    const pct = Math.round(((i + 1) / total) * 100) + '%';
    pPct.textContent = pct; pBar.style.width = pct;
  }
  await fetch('/api/delta/commit', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({ name: file.name, mime: file.type || 'application/octet-stream', size_bytes: file.size, chunk_size: CSIZE, chunks: hashes, parent_id: VFS_CUR_DIR })
  });
}

// ==================== KOŠ ====================
function renderTrash() {
  const trashed = (BOOT.files || []).filter(f => f.trashed);
  const badge = document.getElementById('sb-trash-cnt');
  if (badge) badge.textContent = trashed.length;
  const g = document.getElementById('trash-list-grid');
  if (!g) return;
  g.innerHTML = trashed.length ? trashed.map(t => `
    <div class="vfs-item-card">
      <div style="font-size:26px;">${fileIcon(t)}</div>
      <strong style="font-size:13px; word-break:break-word;">${esc(t.name)}</strong>
      <div style="font-size:11px; color:var(--text-dim);">${fmtBytes(t.size_bytes)}</div>
      <div style="display:flex; gap:6px;">
        <button class="vg-btn vg-btn-sm vg-btn-ok" onclick="restoreItem('${esc(t.id)}')">Obnovit</button>
        <button class="vg-btn vg-btn-sm vg-btn-danger" onclick="hardDelete('${esc(t.id)}')">Smazat</button>
      </div>
    </div>
  `).join('') : '<div class="vg-card" style="grid-column:1/-1; color:var(--text-dim);">Koš je prázdný.</div>';
}

async function restoreItem(id) {
  await fetch('/api/ultra/files/trash', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ ids: [id], trashed: false }) });
  toast('Obnoveno.');
  await refreshBootstrap();
}
async function hardDelete(id) {
  await fetch('/api/ultra/files/delete', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ id }) });
  toast('Trvale smazáno.');
  await refreshBootstrap();
}
async function emptyTrashNow() {
  if (!confirm('Trvale smazat všechny položky v koši?')) return;
  await fetch('/api/ultra/files/empty-trash', { method: 'POST' });
  toast('Koš vysypán.');
  await refreshBootstrap();
}

const dz = document.getElementById('vfs-dropzone');
if (dz) {
  dz.addEventListener('dragover', e => { e.preventDefault(); dz.classList.add('over'); });
  dz.addEventListener('dragleave', () => dz.classList.remove('over'));
  dz.addEventListener('drop', e => { e.preventDefault(); dz.classList.remove('over'); handleUploadFiles(e.dataTransfer.files); });
}
"""


def register_ultra_ui_app(app, ctx: Dict[str, Any]) -> None:
    router = APIRouter()
    STATE = ctx["STATE"]
    STATE_LOCK = ctx["STATE_LOCK"]
    require_user = ctx["require_user"]
    save_state = ctx["save_state"]
    add_audit = ctx["add_audit"]
    now_iso = ctx["now_iso"]

    def _sync_db_file(item: Dict[str, Any]) -> None:
        db = ctx.get("DB")
        if db is not None:
            try:
                db.upsert_file(item)
            except Exception:
                pass

    @router.post("/api/ultra/files/mkdir")
    async def ultra_mkdir(request: Request):
        u = require_user(request)
        body = await request.json()
        name = str(body.get("name") or "Nová složka").strip()[:120]
        item = {
            "id": f"fld_{uuid.uuid4().hex[:8]}", "name": name, "type": "folder",
            "parent_id": body.get("parent_id"), "locked": False, "encrypted": False,
            "trashed": False, "acl": "team", "allowed_users": [], "tags": [],
            "share_token": "", "size_bytes": 0, "versions": [],
            "created_at": now_iso(), "updated_at": now_iso(),
        }
        with STATE_LOCK:
            STATE["files"].append(item)
        _sync_db_file(item)
        add_audit(u["username"], "MKDIR", "INFO", f"Vytvořena složka '{name}'")
        save_state(STATE, sync_hf=True)
        return {"ok": True, "id": item["id"]}

    @router.post("/api/ultra/files/create")
    async def ultra_create_file(request: Request):
        u = require_user(request)
        body = await request.json()
        name = os.path.basename(str(body.get("name") or "soubor.txt").strip())[:120]
        content = str(body.get("content") or "")
        fid = f"file_{uuid.uuid4().hex[:8]}"
        slug = re.sub(r"[^a-z0-9-]+", "-", name.lower().rsplit(".", 1)[0]).strip("-") or fid
        item = {
            "id": fid, "name": name, "type": "file",
            "mime": mimetypes.guess_type(name)[0] or "text/plain",
            "parent_id": body.get("parent_id"), "slug": slug,
            "locked": False, "encrypted": False, "trashed": False,
            "acl": "public" if name.endswith(".html") else "private",
            "allowed_users": [], "tags": [], "share_token": uuid.uuid4().hex[:10],
            "size_bytes": len(content.encode("utf-8")), "inline_content": content,
            "versions": [], "created_at": now_iso(), "updated_at": now_iso(),
        }
        with STATE_LOCK:
            STATE["files"].append(item)
        _sync_db_file(item)
        add_audit(u["username"], "CREATE_FILE", "INFO", f"Vytvořen soubor '{name}'")
        save_state(STATE, sync_hf=True)
        return {"ok": True, "id": fid}

    @router.post("/api/ultra/files/save-text")
    async def ultra_save_text(request: Request):
        u = require_user(request)
        body = await request.json()
        fid = str(body.get("id") or "")
        content = str(body.get("content") or "")
        with STATE_LOCK:
            item = next((f for f in STATE["files"] if f["id"] == fid and f["type"] == "file"), None)
            if not item:
                raise HTTPException(status_code=404, detail="Soubor nenalezen")
            item["inline_content"] = content
            item["size_bytes"] = len(content.encode("utf-8"))
            item["updated_at"] = now_iso()
        _sync_db_file(item)
        add_audit(u["username"], "EDIT_FILE", "INFO", f"Uložen soubor '{item['name']}'")
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    @router.post("/api/ultra/files/rename")
    async def ultra_rename(request: Request):
        u = require_user(request)
        body = await request.json()
        fid = str(body.get("id") or "")
        new_name = os.path.basename(str(body.get("name") or "").strip())[:120]
        if not new_name:
            raise HTTPException(status_code=400)
        with STATE_LOCK:
            item = next((f for f in STATE["files"] if f["id"] == fid), None)
            if not item:
                raise HTTPException(status_code=404)
            item["name"] = new_name
            item["updated_at"] = now_iso()
        _sync_db_file(item)
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    @router.post("/api/ultra/files/acl")
    async def ultra_acl(request: Request):
        require_user(request)
        body = await request.json()
        ids = set(body.get("ids") or [])
        acl = "public" if body.get("acl") == "public" else "private"
        with STATE_LOCK:
            for f in STATE["files"]:
                if f["id"] in ids:
                    f["acl"] = acl
                    f["updated_at"] = now_iso()
                    _sync_db_file(f)
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    @router.post("/api/ultra/files/trash")
    async def ultra_trash(request: Request):
        require_user(request)
        body = await request.json()
        ids = set(body.get("ids") or [])
        flag = bool(body.get("trashed", True))
        with STATE_LOCK:
            for f in STATE["files"]:
                if f["id"] in ids or f.get("parent_id") in ids:
                    f["trashed"] = flag
                    f["updated_at"] = now_iso()
                    _sync_db_file(f)
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    @router.post("/api/ultra/files/delete")
    async def ultra_delete(request: Request):
        u = require_user(request)
        fid = str((await request.json()).get("id") or "")
        with STATE_LOCK:
            STATE["files"] = [f for f in STATE["files"] if f["id"] != fid and f.get("parent_id") != fid]
        db = ctx.get("DB")
        if db is not None:
            try:
                with db._lock, db._conn:
                    db._conn.execute("DELETE FROM vfs_items WHERE id = ? OR parent_id = ?", (fid, fid))
            except Exception:
                pass
        add_audit(u["username"], "DELETE_FILE", "WARN", f"Smazána položka {fid}")
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    @router.post("/api/ultra/files/empty-trash")
    def ultra_empty_trash(request: Request):
        u = require_user(request)
        with STATE_LOCK:
            removed = [f["id"] for f in STATE["files"] if f.get("trashed")]
            STATE["files"] = [f for f in STATE["files"] if not f.get("trashed")]
        db = ctx.get("DB")
        if db is not None and removed:
            try:
                with db._lock, db._conn:
                    db._conn.execute("DELETE FROM vfs_items WHERE trashed = 1")
            except Exception:
                pass
        add_audit(u["username"], "EMPTY_TRASH", "WARN", f"Vysypáno {len(removed)} položek")
        save_state(STATE, sync_hf=True)
        return {"ok": True}

    app.include_router(router)
