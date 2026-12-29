from typing import Dict, Any

OS_V6_CSS = r"""
/* ============================================================================
   VAULTGRID OS — TITANIUM GLASS & STUDIO DESIGN SYSTEM (v6.2)
   Témata: obsidian | cinema | cobalt | light
   ============================================================================ */
:root, [data-theme="obsidian"], [data-theme="dark"] {
  --bg-0: #05070C;
  --bg-1: rgba(13, 18, 30, 0.88);
  --bg-2: rgba(19, 26, 43, 0.96);
  --bg-glass: rgba(10, 14, 24, 0.78);
  --bg-elev: rgba(255, 255, 255, 0.045);
  --bg-hover: rgba(255, 255, 255, 0.09);
  --bg-input: #03050A;
  --border: rgba(255, 255, 255, 0.08);
  --border-top: rgba(255, 255, 255, 0.16);
  --border-hi: rgba(56, 189, 248, 0.5);
  --text: #F8FAFC;
  --muted: #94A3B8;
  --dim: #64748B;
  --accent: #38BDF8;
  --accent-2: #6366F1;
  --accent-soft: rgba(56, 189, 248, 0.14);
  --loxone: #22C55E;
  --ok: #10B981;
  --ok-soft: rgba(16, 185, 129, 0.15);
  --warn: #F59E0B;
  --warn-soft: rgba(245, 158, 11, 0.15);
  --danger: #EF4444;
  --danger-soft: rgba(239, 68, 68, 0.15);
  --aurora-a: rgba(56, 189, 248, 0.16);
  --aurora-b: rgba(34, 197, 94, 0.12);
  --aurora-c: rgba(99, 102, 241, 0.14);
  --shadow-lg: 0 28px 80px rgba(0, 0, 0, 0.75);
  --shadow-sm: 0 8px 26px rgba(0, 0, 0, 0.42);
  --spring: cubic-bezier(0.22, 1, 0.36, 1);
}

[data-theme="cinema"] {
  --bg-0: #060609;
  --bg-1: rgba(17, 15, 22, 0.9);
  --bg-2: rgba(25, 21, 31, 0.97);
  --bg-glass: rgba(12, 11, 17, 0.84);
  --accent: #F43F5E;
  --accent-2: #F97316;
  --accent-soft: rgba(244, 63, 94, 0.16);
  --border-hi: rgba(244, 63, 94, 0.5);
  --aurora-a: rgba(244, 63, 94, 0.16);
  --aurora-b: rgba(249, 115, 22, 0.12);
  --aurora-c: rgba(56, 189, 248, 0.09);
}

[data-theme="cobalt"] {
  --bg-0: #040714;
  --bg-1: rgba(10, 18, 42, 0.88);
  --bg-2: rgba(16, 28, 62, 0.96);
  --accent: #818CF8;
  --accent-2: #22D3EE;
  --accent-soft: rgba(129, 140, 248, 0.16);
  --border-hi: rgba(129, 140, 248, 0.52);
  --aurora-a: rgba(129, 140, 248, 0.2);
  --aurora-b: rgba(34, 211, 238, 0.14);
  --aurora-c: rgba(168, 85, 247, 0.14);
}

[data-theme="light"] {
  --bg-0: #F1F5F9;
  --bg-1: rgba(255, 255, 255, 0.94);
  --bg-2: #FFFFFF;
  --bg-glass: rgba(255, 255, 255, 0.86);
  --bg-elev: rgba(15, 23, 42, 0.045);
  --bg-hover: rgba(15, 23, 42, 0.08);
  --bg-input: #FFFFFF;
  --border: rgba(15, 23, 42, 0.09);
  --border-top: rgba(15, 23, 42, 0.14);
  --border-hi: rgba(2, 132, 199, 0.48);
  --text: #0F172A;
  --muted: #475569;
  --dim: #64748B;
  --accent: #0284C7;
  --accent-2: #4F46E5;
  --accent-soft: rgba(2, 132, 199, 0.11);
  --loxone: #16A34A;
  --aurora-a: rgba(2, 132, 199, 0.09);
  --aurora-b: rgba(16, 185, 129, 0.08);
  --aurora-c: rgba(99, 102, 241, 0.07);
  --shadow-lg: 0 22px 60px rgba(15, 23, 42, 0.13);
  --shadow-sm: 0 4px 16px rgba(15, 23, 42, 0.06);
}

* { box-sizing: border-box; }
html, body { height: 100%; }
body {
  margin: 0;
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  background: var(--bg-0);
  color: var(--text);
  overflow: hidden;
  -webkit-font-smoothing: antialiased;
  font-size: 13.5px;
  font-feature-settings: "cv02", "cv03", "cv04", "cv11";
}
.mono { font-family: 'JetBrains Mono', ui-monospace, Consolas, monospace; font-variant-numeric: tabular-nums; }
.tnum { font-variant-numeric: tabular-nums; }

::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: rgba(148, 163, 184, 0.25); border-radius: 99px; }
::-webkit-scrollbar-thumb:hover { background: var(--accent); }

/* AMBIENT LIVING BACKGROUND */
.hx-ambient {
  position: fixed; inset: 0; z-index: 0; pointer-events: none; overflow: hidden;
  background:
    radial-gradient(58vw 46vw at 10% 6%, var(--aurora-a), transparent 62%),
    radial-gradient(52vw 44vw at 90% 90%, var(--aurora-b), transparent 60%),
    radial-gradient(42vw 42vw at 55% 42%, var(--aurora-c), transparent 65%);
  animation: hxAurora 20s ease-in-out infinite alternate;
}
.reduce-motion .hx-ambient { animation: none; }
.reduce-motion * { transition-duration: 0.01ms !important; animation-duration: 0.01ms !important; }
@keyframes hxAurora {
  0% { transform: scale(1) translate3d(0, 0, 0); }
  100% { transform: scale(1.06) translate3d(-1.5%, 1.5%, 0); }
}

.hx-grid-bg {
  position: fixed; inset: 0; z-index: 0; pointer-events: none; opacity: 0.11;
  background-image: linear-gradient(var(--border) 1px, transparent 1px),
                    linear-gradient(90deg, var(--border) 1px, transparent 1px);
  background-size: 44px 44px;
  mask-image: radial-gradient(circle at 50% 35%, black 35%, transparent 90%);
}

/* OS SHELL: DOCK + TOPBAR + WORKSPACE */
.hx-os {
  position: relative; z-index: 1;
  display: grid; grid-template-columns: 70px 1fr;
  height: 100vh; width: 100vw; overflow: hidden;
}
@media (max-width: 820px) {
  .hx-os { grid-template-columns: 1fr; grid-template-rows: 1fr 64px; }
  .hx-dock {
    order: 2; flex-direction: row !important; width: 100% !important; height: 64px !important;
    border-right: none !important; border-top: 1px solid var(--border);
    padding: 6px 10px !important; overflow-x: auto; overflow-y: hidden !important;
    justify-content: flex-start !important; gap: 6px;
  }
  .hx-dock-sep, .hx-dock-bottom { display: none !important; }
}

/* STUDIO DOCK */
.hx-dock {
  background: var(--bg-glass);
  backdrop-filter: blur(28px) saturate(180%);
  border-right: 1px solid var(--border);
  padding: 12px 8px;
  display: flex; flex-direction: column; align-items: center; justify-content: space-between;
  overflow-y: auto; overflow-x: hidden; z-index: 50;
}
.hx-dock-grp { display: flex; flex-direction: column; align-items: center; gap: 5px; width: 100%; }
@media (max-width: 820px) { .hx-dock-grp { flex-direction: row; width: auto; } }

.hx-logo {
  width: 42px; height: 42px; border-radius: 13px; margin-bottom: 6px;
  background: linear-gradient(135deg, var(--accent), var(--accent-2));
  display: grid; place-items: center; color: #fff;
  cursor: pointer; flex-shrink: 0;
  box-shadow: 0 8px 22px var(--accent-soft), inset 0 1px 1px rgba(255,255,255,0.45);
  transition: transform 0.25s var(--spring), box-shadow 0.25s;
}
.hx-logo:hover { transform: scale(1.08); box-shadow: 0 10px 28px var(--accent-soft); }

.hx-dock-btn {
  position: relative; width: 44px; height: 44px; border-radius: 12px;
  display: grid; place-items: center; cursor: pointer;
  background: transparent; border: 1px solid transparent; color: var(--muted);
  flex-shrink: 0; transition: transform 0.22s var(--spring), background 0.16s, border-color 0.16s, color 0.16s;
}
.hx-dock-btn svg { width: 20px; height: 20px; stroke-width: 1.9; }
.hx-dock-btn:hover {
  transform: translateY(-1px) scale(1.08);
  background: var(--bg-hover);
  border-color: var(--border-top);
  color: var(--text);
}
.hx-dock-btn.active {
  background: var(--accent-soft);
  border-color: var(--border-hi);
  color: var(--accent);
  box-shadow: inset 0 1px 0 rgba(255,255,255,0.14);
}
.hx-dock-btn.active::before {
  content: ""; position: absolute; left: -9px; width: 4px; height: 22px;
  border-radius: 99px; background: var(--accent); box-shadow: 0 0 12px var(--accent);
}
.hx-dock-btn::after {
  content: attr(data-tip); position: fixed; left: 78px;
  padding: 6px 11px; border-radius: 9px; background: var(--bg-2); border: 1px solid var(--border-top);
  font-size: 11.5px; font-weight: 700; color: var(--text); white-space: nowrap;
  pointer-events: none; opacity: 0; transform: translateX(-6px); transition: 0.14s; z-index: 500;
  box-shadow: var(--shadow-sm);
}
.hx-dock-btn:hover::after { opacity: 1; transform: translateX(0); }
@media (max-width: 820px) { .hx-dock-btn::after, .hx-dock-btn.active::before { display: none; } }
.hx-dock-sep { width: 28px; height: 1px; background: var(--border); margin: 4px 0; }

/* MAIN AREA & TOPBAR */
.hx-main { display: flex; flex-direction: column; min-width: 0; height: 100%; overflow: hidden; }
.hx-topbar {
  height: 58px; padding: 0 18px; flex-shrink: 0;
  background: var(--bg-glass); backdrop-filter: blur(26px) saturate(180%);
  border-bottom: 1px solid var(--border);
  display: flex; align-items: center; justify-content: space-between; gap: 12px; z-index: 40;
}
.hx-top-left, .hx-top-right { display: flex; align-items: center; gap: 8px; min-width: 0; }

.vg-brand-pill {
  display: inline-flex; align-items: center; gap: 7px; padding: 5px 11px;
  border-radius: 99px; background: var(--bg-elev); border: 1px solid var(--border);
  font-size: 12px; font-weight: 700; color: var(--text);
}
.vg-dot-live {
  width: 7px; height: 7px; border-radius: 50%; background: var(--ok);
  box-shadow: 0 0 10px var(--ok); flex-shrink: 0;
}

/* LIVE TELEMETRY STATUS PILL (TOPBAR CENTER) */
.hx-island {
  display: flex; align-items: center; gap: 12px; padding: 6px 15px;
  border-radius: 99px; background: var(--bg-1); border: 1px solid var(--border-top);
  color: var(--text); font-size: 12px; font-weight: 600; min-width: 210px; max-width: 500px;
  cursor: pointer; justify-content: center; box-shadow: var(--shadow-sm);
  transition: all 0.25s var(--spring);
}
.hx-island:hover { border-color: var(--accent); transform: translateY(-1px); }
.hx-island.active { border-color: var(--ok); box-shadow: 0 0 22px rgba(16, 185, 129, 0.22); }
.vg-island-stats {
  display: inline-flex; align-items: center; gap: 8px; padding-left: 10px;
  border-left: 1px solid var(--border); font-size: 11px; color: var(--muted);
}
.vg-island-stats b { color: var(--accent); font-weight: 700; }
.hx-eq { display: inline-flex; gap: 2px; align-items: flex-end; height: 12px; }
.hx-eq i { display: block; width: 3px; height: 4px; border-radius: 2px; background: var(--ok); animation: hxEq 0.7s ease-in-out infinite alternate; }
.hx-eq i:nth-child(2) { animation-delay: 0.18s; }
.hx-eq i:nth-child(3) { animation-delay: 0.36s; }
@keyframes hxEq { from { height: 3px; } to { height: 12px; } }
@media (max-width: 960px) { .vg-island-stats { display: none; } }
@media (max-width: 680px) { .hx-island { display: none; } }

/* WORKSPACE & SPLIT VIEW */
.hx-stage {
  flex: 1; overflow-y: auto; overflow-x: hidden; padding: 20px 24px 64px;
  position: relative;
}
.hx-stage.frame-mode { padding: 0; overflow: hidden; }
.hx-view { display: none; animation: hxIn 0.24s var(--spring); max-width: 1580px; margin: 0 auto; }
.hx-view.active { display: block; }
@keyframes hxIn {
  from { opacity: 0; transform: translateY(8px) scale(0.994); }
  to { opacity: 1; transform: translateY(0) scale(1); }
}

.hx-frame-wrap { display: none; flex-direction: column; width: 100%; height: 100%; }
.hx-frame-wrap.active { display: flex; }
.hx-frame-bar {
  height: 44px; padding: 0 16px; background: var(--bg-1); border-bottom: 1px solid var(--border);
  display: flex; align-items: center; justify-content: space-between; font-size: 12.5px; flex-shrink: 0;
}
.hx-frame { flex: 1; width: 100%; border: none; background: var(--bg-0); }

/* PERSISTENT MINI PLAYER BAR */
.hx-miniplayer {
  display: none; align-items: center; justify-content: space-between; gap: 14px;
  padding: 8px 18px; background: var(--bg-glass); backdrop-filter: blur(24px);
  border-top: 1px solid var(--border-top); flex-shrink: 0; z-index: 45;
}
.hx-miniplayer.show { display: flex; }

/* RIGHT CONTROL CENTER DRAWER (SAFE NON-BLOCKING LAYERING) */
.hx-drawer-bg {
  position: fixed; inset: 0; background: rgba(0,0,0,0.48); backdrop-filter: blur(5px);
  z-index: 250; opacity: 0; visibility: hidden; pointer-events: none;
  transition: opacity 0.22s ease, visibility 0.22s ease;
}
.hx-drawer-bg.open { opacity: 1; visibility: visible; pointer-events: auto; }
.hx-drawer {
  position: fixed; top: 10px; right: 10px; bottom: 10px; width: 370px; max-width: calc(100vw - 20px);
  background: var(--bg-2); backdrop-filter: blur(30px) saturate(180%);
  border: 1px solid var(--border-top); border-radius: 22px; padding: 20px;
  box-shadow: var(--shadow-lg); z-index: 260; overflow-y: auto;
  transform: translateX(calc(100% + 28px)); visibility: hidden; pointer-events: none;
  transition: transform 0.3s var(--spring), visibility 0.3s;
}
.hx-drawer.open { transform: translateX(0); visibility: visible; pointer-events: auto; }

.hx-switch-row {
  display: flex; align-items: center; justify-content: space-between; padding: 11px 13px;
  border-radius: 13px; background: var(--bg-elev); border: 1px solid var(--border); margin-bottom: 8px; cursor: pointer;
}
.hx-sw { width: 38px; height: 22px; border-radius: 99px; background: rgba(148,163,184,0.22); position: relative; transition: 0.2s; }
.hx-sw::after { content: ""; position: absolute; width: 16px; height: 16px; border-radius: 50%; background: #fff; top: 3px; left: 3px; transition: transform 0.22s var(--spring); }
.hx-sw.on { background: var(--ok); }
.hx-sw.on::after { transform: translateX(16px); }

/* HUB HERO, GAUGES & TILES */
.nf-hero {
  position: relative; border-radius: 24px; overflow: hidden;
  border: 1px solid var(--border); border-top-color: var(--border-top);
  min-height: 220px; padding: 28px 32px; margin-bottom: 22px;
  display: flex; align-items: flex-end; justify-content: space-between; flex-wrap: wrap; gap: 18px;
  background: var(--bg-1); box-shadow: var(--shadow-lg);
}
.nf-hero-bg {
  position: absolute; inset: 0; pointer-events: none;
  background:
    radial-gradient(circle at 84% 18%, var(--aurora-a), transparent 46%),
    radial-gradient(circle at 16% 84%, var(--aurora-b), transparent 50%),
    radial-gradient(circle at 52% 48%, var(--aurora-c), transparent 56%);
}
.nf-hero-vignette {
  position: absolute; inset: 0; pointer-events: none;
  background: linear-gradient(90deg, rgba(5,7,12,0.88) 0%, rgba(5,7,12,0.42) 60%, rgba(5,7,12,0.12) 100%),
              linear-gradient(180deg, transparent 35%, rgba(5,7,12,0.88) 100%);
}
[data-theme="light"] .nf-hero-vignette {
  background: linear-gradient(90deg, rgba(255,255,255,0.92) 0%, rgba(255,255,255,0.65) 60%, rgba(255,255,255,0.2) 100%);
}
.nf-hero-content, .nf-hero-actions { position: relative; z-index: 2; }
.nf-hero-title { margin: 10px 0 6px; font-size: clamp(24px, 3.3vw, 38px); font-weight: 900; letter-spacing: -0.03em; line-height: 1.08; }

.lx-hd { display: flex; align-items: center; justify-content: space-between; margin: 12px 0 12px; gap: 8px; flex-wrap: wrap; }
.lx-title { font-size: 15px; font-weight: 800; display: flex; align-items: center; gap: 8px; letter-spacing: -0.01em; }
.lx-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 13px; margin-bottom: 22px; }
.lx-tile {
  position: relative; overflow: hidden; border-radius: 18px; padding: 17px;
  background: var(--bg-1); border: 1px solid var(--border); border-top-color: var(--border-top);
  backdrop-filter: blur(20px); box-shadow: var(--shadow-sm); cursor: pointer;
  transition: transform 0.24s var(--spring), border-color 0.2s, box-shadow 0.24s;
}
.lx-tile::before {
  content: ""; position: absolute; inset: 0; pointer-events: none; opacity: 0; transition: opacity 0.22s;
  background: radial-gradient(280px circle at var(--mx, 50%) var(--my, 50%), var(--accent-soft), transparent 68%);
}
.lx-tile:hover::before { opacity: 1; }
.lx-tile:hover { transform: translateY(-3px); border-color: var(--border-hi); box-shadow: var(--shadow-lg); }
.lx-led { width: 9px; height: 9px; border-radius: 50%; background: var(--ok); box-shadow: 0 0 10px var(--ok); }
.lx-led.cyan { background: var(--accent); box-shadow: 0 0 10px var(--accent); }
.lx-gauge-svg { width: 56px; height: 56px; transform: rotate(-90deg); flex-shrink: 0; }
.lx-gauge-track { fill: none; stroke: rgba(148,163,184,0.14); stroke-width: 6; }
.lx-gauge-fill { fill: none; stroke: var(--ok); stroke-width: 6; stroke-linecap: round; transition: stroke-dashoffset 0.5s var(--spring); }

.nf-row {
  display: grid; grid-auto-flow: column; grid-auto-columns: minmax(245px, 275px);
  gap: 13px; overflow-x: auto; padding: 6px 2px 16px; scroll-snap-type: x mandatory; margin-bottom: 14px;
}
.nf-card {
  scroll-snap-align: start; border-radius: 17px; overflow: hidden; cursor: pointer;
  background: var(--bg-1); border: 1px solid var(--border); border-top-color: var(--border-top);
  display: flex; flex-direction: column; text-decoration: none; color: var(--text);
  transition: transform 0.28s var(--spring), box-shadow 0.28s var(--spring), border-color 0.2s;
}
.nf-card:hover { transform: translateY(-4px) scale(1.02); border-color: var(--border-hi); box-shadow: var(--shadow-lg); z-index: 5; }
.nf-art { height: 96px; padding: 13px; display: flex; flex-direction: column; justify-content: space-between; }
.nf-art.blue { background: radial-gradient(circle at 85% 20%, rgba(56,189,248,0.42), rgba(10,14,26,0.96) 74%); }
.nf-art.green { background: radial-gradient(circle at 85% 20%, rgba(34,197,94,0.38), rgba(10,14,26,0.96) 74%); }
.nf-art.red { background: radial-gradient(circle at 85% 20%, rgba(244,63,94,0.42), rgba(10,14,26,0.96) 74%); }
.nf-art.purple { background: radial-gradient(circle at 85% 20%, rgba(168,85,247,0.42), rgba(10,14,26,0.96) 74%); }
.nf-art.gold { background: radial-gradient(circle at 85% 20%, rgba(245,158,11,0.4), rgba(10,14,26,0.96) 74%); }
.nf-body { padding: 13px 15px 15px; flex: 1; display: flex; flex-direction: column; justify-content: space-between; gap: 6px; }

/* ============================================================================
   VAULTGRID SUITE — BRANDED ECOSYSTEM & SERVICE LOGO CARDS
   ============================================================================ */
.vg-suite-banner {
  position: relative; overflow: hidden; border-radius: 22px; padding: 24px 26px; margin-bottom: 18px;
  background: linear-gradient(135deg, rgba(16, 24, 42, 0.94), rgba(9, 13, 24, 0.96));
  border: 1px solid var(--border); border-top-color: var(--border-top); box-shadow: var(--shadow-sm);
  display: flex; align-items: center; justify-content: space-between; gap: 20px; flex-wrap: wrap;
}
[data-theme="light"] .vg-suite-banner {
  background: linear-gradient(135deg, #FFFFFF, #F1F5F9);
}
.vg-suite-banner::after {
  content: ""; position: absolute; right: -60px; top: -60px; width: 260px; height: 260px;
  background: radial-gradient(circle, var(--accent-soft), transparent 70%); pointer-events: none;
}
.vg-suite-kpis { display: flex; gap: 10px; flex-wrap: wrap; }
.vg-stat-chip {
  padding: 9px 14px; border-radius: 14px; background: var(--bg-elev);
  border: 1px solid var(--border); min-width: 110px;
}
.vg-stat-chip strong { display: block; font-size: 17px; font-weight: 800; color: var(--text); }
.vg-stat-chip span { font-size: 11px; color: var(--muted); }

.vg-filter-bar {
  display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
  margin-bottom: 16px;
}
.vg-cat-pills { display: flex; gap: 7px; flex-wrap: wrap; }
.vg-cat-pill {
  padding: 7px 13px; border-radius: 99px; font-size: 12px; font-weight: 700;
  background: var(--bg-1); border: 1px solid var(--border); color: var(--muted);
  cursor: pointer; transition: 0.16s var(--spring);
}
.vg-cat-pill:hover { color: var(--text); border-color: var(--border-top); }
.vg-cat-pill.active {
  background: var(--accent-soft); color: var(--accent); border-color: var(--border-hi);
}

.vg-app-grid {
  display: grid; grid-template-columns: repeat(auto-fill, minmax(270px, 1fr));
  gap: 14px; margin-bottom: 22px;
}
.vg-app-grid.compact {
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 10px;
}

.vg-app-card {
  position: relative; overflow: hidden; border-radius: 18px; padding: 17px;
  background: var(--bg-1); border: 1px solid var(--border); border-top-color: var(--border-top);
  backdrop-filter: blur(20px); box-shadow: var(--shadow-sm); cursor: pointer;
  display: flex; flex-direction: column; justify-content: space-between; gap: 12px;
  transition: transform 0.24s var(--spring), border-color 0.2s, box-shadow 0.24s;
}
.vg-app-card::before {
  content: ""; position: absolute; inset: 0; pointer-events: none; opacity: 0; transition: opacity 0.22s;
  background: radial-gradient(280px circle at var(--mx, 50%) var(--my, 50%), var(--brand-glow, var(--accent-soft)), transparent 70%);
}
.vg-app-card:hover::before { opacity: 1; }
.vg-app-card:hover {
  transform: translateY(-4px); border-color: var(--brand-color, var(--border-hi));
  box-shadow: var(--shadow-lg);
}

.vg-app-top { display: flex; align-items: flex-start; justify-content: space-between; gap: 10px; }
.vg-app-logo {
  width: 44px; height: 44px; border-radius: 13px; flex-shrink: 0;
  display: grid; place-items: center; color: #fff;
  background: linear-gradient(135deg, var(--brand-color, var(--accent)), var(--brand-color-2, var(--accent-2)));
  box-shadow: 0 8px 20px -4px var(--brand-glow, var(--accent-soft)), inset 0 1px 1px rgba(255,255,255,0.38);
}
.vg-app-logo svg { width: 22px; height: 22px; stroke-width: 2; }
.vg-app-logo.lg { width: 58px; height: 58px; border-radius: 16px; }
.vg-app-logo.lg svg { width: 28px; height: 28px; }

.vg-app-actions { display: flex; align-items: center; gap: 5px; }
.vg-icon-btn {
  width: 26px; height: 26px; border-radius: 8px; border: 1px solid var(--border);
  background: var(--bg-elev); color: var(--muted); display: grid; place-items: center;
  cursor: pointer; font-size: 12px; transition: 0.15s;
}
.vg-icon-btn:hover { background: var(--bg-hover); color: var(--text); border-color: var(--border-top); }
.vg-icon-btn.pinned { color: var(--warn); border-color: rgba(245,158,11,0.45); background: var(--warn-soft); }

.vg-app-brand { font-size: 10.5px; font-weight: 800; letter-spacing: 0.06em; text-transform: uppercase; color: var(--brand-color, var(--accent)); margin-bottom: 3px; }
.vg-app-title { font-size: 15px; font-weight: 800; color: var(--text); letter-spacing: -0.015em; line-height: 1.25; }
.vg-app-pitch { font-size: 12px; color: var(--muted); line-height: 1.45; margin-top: 5px; }

.vg-app-foot {
  display: flex; align-items: center; justify-content: space-between; gap: 8px;
  padding-top: 10px; border-top: 1px solid var(--border); font-size: 11px; color: var(--dim);
}
.vg-badge-pro {
  padding: 2px 8px; border-radius: 99px; font-size: 10px; font-weight: 800; letter-spacing: 0.03em;
  background: var(--bg-elev); border: 1px solid var(--border); color: var(--muted);
}
.vg-badge-pro.brand {
  color: var(--brand-color, var(--accent)); border-color: var(--brand-glow, var(--border-hi));
  background: var(--brand-glow, var(--accent-soft));
}

.vg-flagship-grid {
  display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
  gap: 12px; margin-bottom: 20px;
}
.vg-flagship-card {
  border-radius: 18px; padding: 16px; cursor: pointer; position: relative; overflow: hidden;
  background: linear-gradient(150deg, var(--bg-1), rgba(5,7,12,0.75));
  border: 1px solid var(--border); border-top-color: var(--border-top);
  display: flex; align-items: center; gap: 13px;
  transition: transform 0.22s var(--spring), border-color 0.2s;
}
[data-theme="light"] .vg-flagship-card { background: var(--bg-1); }
.vg-flagship-card:hover { transform: translateY(-3px); border-color: var(--brand-color, var(--accent)); }

/* GENERAL UI */
.hx-card { background: var(--bg-1); border: 1px solid var(--border); border-top-color: var(--border-top); border-radius: 18px; padding: 18px 20px; backdrop-filter: blur(20px); box-shadow: var(--shadow-sm); }
.hx-card-hd { display: flex; justify-content: space-between; align-items: center; gap: 10px; margin-bottom: 12px; flex-wrap: wrap; }
.hx-btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 6px;
  padding: 7px 13px; border-radius: 10px; border: 1px solid var(--border-top);
  background: var(--bg-elev); color: var(--text); font-size: 12.5px; font-weight: 700;
  cursor: pointer; text-decoration: none; font-family: inherit; transition: 0.16s var(--spring); white-space: nowrap;
}
.hx-btn:hover { background: var(--bg-hover); transform: translateY(-1px); }
.hx-btn-sm { padding: 5px 10px; font-size: 11.5px; border-radius: 8px; }
.hx-btn-pri { background: linear-gradient(135deg, var(--accent), var(--accent-2)); color: #fff; border: none; box-shadow: 0 6px 18px var(--accent-soft); }
.hx-btn-lox { background: linear-gradient(135deg, var(--loxone), #10B981); color: #031108; border: none; font-weight: 800; }
.hx-btn-bad { background: var(--danger-soft); color: var(--danger); border-color: rgba(239,68,68,0.35); }
.hx-pill { display: inline-flex; align-items: center; gap: 4px; padding: 3px 9px; border-radius: 99px; font-size: 10.5px; font-weight: 700; background: var(--bg-elev); color: var(--muted); border: 1px solid var(--border); }
.hx-pill.ok { background: var(--ok-soft); color: var(--ok); border-color: rgba(16,185,129,0.3); }
.hx-pill.ac { background: var(--accent-soft); color: var(--accent); border-color: var(--border-hi); }
.hx-pill.bad { background: var(--danger-soft); color: var(--danger); }
.hx-pill.warn { background: var(--warn-soft); color: var(--warn); }
.hx-inp, .hx-sel, .hx-txt {
  width: 100%; padding: 9px 12px; border-radius: 10px; background: var(--bg-input);
  border: 1px solid var(--border-top); color: var(--text); font-family: inherit; font-size: 13px; outline: none;
  transition: border-color 0.16s, box-shadow 0.16s;
}
.hx-inp:focus, .hx-txt:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
.hx-kbd { padding: 2px 6px; border-radius: 5px; font-size: 10px; font-weight: 700; background: var(--bg-input); border: 1px solid var(--border-top); color: var(--muted); }
.hx-grid-2 { display: grid; grid-template-columns: 1.25fr 1fr; gap: 16px; }
.hx-grid-eq { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
@media (max-width: 980px) { .hx-grid-2, .hx-grid-eq { grid-template-columns: 1fr; } }
table.hx-tbl { width: 100%; border-collapse: collapse; font-size: 13px; }
table.hx-tbl th { text-align: left; padding: 9px 10px; font-size: 11px; color: var(--dim); text-transform: uppercase; border-bottom: 1px solid var(--border); }
table.hx-tbl td { padding: 9px 10px; border-bottom: 1px solid var(--border); }
.hx-meter { width: 100%; height: 6px; border-radius: 99px; background: var(--bg-elev); overflow: hidden; margin: 7px 0; }
.hx-meter-bar { height: 100%; background: linear-gradient(90deg, var(--ok), var(--accent)); transition: width 0.3s; }

/* DUAL-PANE VFS 5.0 */
.vfs-shell { display: grid; grid-template-columns: 205px 1fr 275px; gap: 12px; align-items: start; }
.vfs-shell.dual { grid-template-columns: 1fr 1fr; }
@media (max-width: 1080px) { .vfs-shell { grid-template-columns: 1fr; } }
.vfs-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 10px; }
.vfs-card {
  background: var(--bg-1); border: 1px solid var(--border); border-top-color: var(--border-top);
  border-radius: 13px; padding: 12px; cursor: pointer; display: flex; flex-direction: column; gap: 6px;
  transition: transform 0.18s var(--spring), border-color 0.16s;
}
.vfs-card:hover, .vfs-card.sel { border-color: var(--accent); background: var(--accent-soft); transform: translateY(-2px); }

/* VAULTNOTES PRO */
.notes-shell { display: grid; grid-template-columns: 250px 1fr 1fr; gap: 12px; height: calc(100vh - 150px); min-height: 460px; }
@media (max-width: 1024px) { .notes-shell { grid-template-columns: 1fr; height: auto; } }
.note-item { padding: 10px 12px; border-radius: 10px; cursor: pointer; border: 1px solid transparent; margin-bottom: 4px; }
.note-item:hover, .note-item.active { background: var(--accent-soft); border-color: var(--border-hi); }
.md-preview { background: var(--bg-1); border: 1px solid var(--border); border-radius: 14px; padding: 18px; overflow-y: auto; line-height: 1.65; }
.md-preview h1, .md-preview h2, .md-preview h3 { margin-top: 0.6em; color: var(--accent); }
.md-preview code { background: var(--bg-elev); padding: 2px 6px; border-radius: 5px; font-family: 'JetBrains Mono', monospace; font-size: 12px; }

/* VAULTBOARD (KANBAN) */
.kb-board { display: grid; grid-template-columns: repeat(4, minmax(230px, 1fr)); gap: 12px; overflow-x: auto; padding-bottom: 12px; }
.kb-col { background: var(--bg-1); border: 1px solid var(--border); border-radius: 16px; padding: 12px; min-height: 420px; display: flex; flex-direction: column; gap: 8px; }
.kb-col.drag-over { border-color: var(--ok); background: var(--ok-soft); }
.kb-card { background: var(--bg-2); border: 1px solid var(--border-top); border-radius: 12px; padding: 11px 12px; cursor: grab; transition: transform 0.16s var(--spring); }
.kb-card:hover { transform: translateY(-2px); border-color: var(--accent); }

/* CALENDAR */
.cal-grid { display: grid; grid-template-columns: repeat(7, 1fr); gap: 6px; }
.cal-head { text-align: center; font-size: 11px; font-weight: 800; color: var(--dim); padding: 6px 0; text-transform: uppercase; }
.cal-cell { min-height: 76px; padding: 6px; border-radius: 11px; background: var(--bg-1); border: 1px solid var(--border); cursor: pointer; display: flex; flex-direction: column; gap: 3px; }
.cal-cell:hover { border-color: var(--accent); }
.cal-cell.today { border-color: var(--ok); box-shadow: inset 0 0 0 1px var(--ok); }
.cal-ev { font-size: 10px; padding: 2px 5px; border-radius: 5px; background: var(--accent-soft); color: var(--accent); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

/* GALLERY & LIGHTBOX & QUICKLOOK */
.gal-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(190px, 1fr)); gap: 10px; }
.gal-tile { aspect-ratio: 4/3; border-radius: 14px; overflow: hidden; background: #000; border: 1px solid var(--border); cursor: pointer; position: relative; }
.gal-tile img { width: 100%; height: 100%; object-fit: cover; transition: transform 0.35s var(--spring); }
.gal-tile:hover img { transform: scale(1.07); }

/* AUDIO PLAYER & DEV TOOLKIT */
.vb-viz { width: 100%; height: 120px; border-radius: 14px; background: #020408; border: 1px solid var(--border); display: block; }
.tk-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 14px; }

/* MODALS, OMNIBAR, QUICKLOOK, TOASTS (100% NON-BLOCKING WHEN CLOSED) */
.hx-modal-bg {
  position: fixed; inset: 0; background: rgba(2,4,10,0.8); backdrop-filter: blur(12px);
  display: none; pointer-events: none; align-items: center; justify-content: center; z-index: 400; padding: 16px;
}
.hx-modal-bg[style*="flex"] { pointer-events: auto; }
.hx-modal {
  width: 100%; max-width: 560px; max-height: 90vh; overflow-y: auto;
  background: var(--bg-2); border: 1px solid var(--border-top); border-radius: 22px; padding: 22px;
  box-shadow: var(--shadow-lg); animation: hxIn 0.2s var(--spring);
}
.hx-modal.wide { max-width: 900px; }

.hx-omni-bg {
  position: fixed; inset: 0; background: rgba(2,4,10,0.82); backdrop-filter: blur(14px);
  display: none; pointer-events: none; align-items: flex-start; justify-content: center; padding-top: 9vh; z-index: 450;
}
.hx-omni-bg[style*="flex"] { pointer-events: auto; }
.hx-omni-box {
  width: 94%; max-width: 680px; background: var(--bg-2); border: 1px solid var(--border-hi);
  border-radius: 20px; box-shadow: var(--shadow-lg); overflow: hidden; animation: hxIn 0.18s var(--spring);
}
.hx-omni-inp { width: 100%; padding: 16px 20px; border: none; border-bottom: 1px solid var(--border); background: transparent; color: var(--text); font-size: 15.5px; outline: none; font-family: inherit; }
.hx-omni-list { max-height: 410px; overflow-y: auto; padding: 8px; }
.hx-omni-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 9px 12px; border-radius: 11px; cursor: pointer; }
.hx-omni-row:hover, .hx-omni-row.sel { background: var(--accent-soft); }

.hx-toasts { position: fixed; bottom: 72px; right: 20px; display: flex; flex-direction: column; gap: 8px; z-index: 500; pointer-events: none; }
.hx-toast { pointer-events: auto; padding: 11px 16px; border-radius: 12px; background: var(--bg-2); border: 1px solid var(--border-hi); box-shadow: var(--shadow-lg); font-size: 13px; font-weight: 600; animation: hxIn 0.2s var(--spring); }
.hx-term { background: #020408; color: #34D399; border: 1px solid var(--border-top); border-radius: 14px; padding: 16px; height: 420px; overflow-y: auto; font-family: 'JetBrains Mono', monospace; font-size: 12.5px; white-space: pre-wrap; }
"""


def register_os_v6_styles(app, ctx: Dict[str, Any]) -> None:
    return None
