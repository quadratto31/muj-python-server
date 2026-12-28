from typing import Dict, Any

OS_V6_CSS = r"""
/* ============================================================================
   VAULTGRID HORIZON v6.0 — LOXONE x NETFLIX x VISIONOS DESIGN SYSTEM
   Témata: obsidian | cinema | cobalt | light
   ============================================================================ */
:root, [data-theme="obsidian"], [data-theme="dark"] {
  --bg-0: #04060A;
  --bg-1: rgba(11, 15, 25, 0.86);
  --bg-2: rgba(18, 25, 42, 0.9);
  --bg-glass: rgba(12, 17, 29, 0.78);
  --bg-elev: rgba(255, 255, 255, 0.048);
  --bg-hover: rgba(255, 255, 255, 0.095);
  --bg-input: #030509;
  --border: rgba(255, 255, 255, 0.085);
  --border-top: rgba(255, 255, 255, 0.17);
  --border-hi: rgba(56, 189, 248, 0.48);
  --text: #F8FAFC;
  --muted: #94A3B8;
  --dim: #64748B;
  --accent: #38BDF8;
  --accent-2: #6366F1;
  --accent-soft: rgba(56, 189, 248, 0.15);
  --loxone: #69C350;
  --ok: #10B981;
  --ok-soft: rgba(16, 185, 129, 0.16);
  --warn: #F59E0B;
  --warn-soft: rgba(245, 158, 11, 0.16);
  --danger: #EF4444;
  --danger-soft: rgba(239, 68, 68, 0.16);
  --aurora-a: rgba(56, 189, 248, 0.18);
  --aurora-b: rgba(105, 195, 80, 0.15);
  --aurora-c: rgba(99, 102, 241, 0.14);
  --shadow-lg: 0 28px 80px rgba(0, 0, 0, 0.76);
  --shadow-sm: 0 8px 28px rgba(0, 0, 0, 0.45);
  --spring: cubic-bezier(0.22, 1, 0.36, 1);
}

[data-theme="cinema"] {
  --bg-0: #060608;
  --bg-1: rgba(16, 16, 22, 0.9);
  --bg-2: rgba(26, 24, 32, 0.94);
  --bg-glass: rgba(14, 14, 19, 0.84);
  --accent: #E50914;
  --accent-2: #F97316;
  --accent-soft: rgba(229, 9, 20, 0.18);
  --border-hi: rgba(229, 9, 20, 0.5);
  --aurora-a: rgba(229, 9, 20, 0.18);
  --aurora-b: rgba(249, 115, 22, 0.11);
  --aurora-c: rgba(56, 189, 248, 0.1);
}

[data-theme="cobalt"] {
  --bg-0: #040714;
  --bg-1: rgba(10, 18, 40, 0.86);
  --bg-2: rgba(17, 29, 62, 0.9);
  --accent: #818CF8;
  --accent-2: #22D3EE;
  --accent-soft: rgba(129, 140, 248, 0.18);
  --border-hi: rgba(129, 140, 248, 0.5);
  --aurora-a: rgba(129, 140, 248, 0.22);
  --aurora-b: rgba(34, 211, 238, 0.16);
  --aurora-c: rgba(168, 85, 247, 0.15);
}

[data-theme="light"] {
  --bg-0: #EDF2F7;
  --bg-1: rgba(255, 255, 255, 0.92);
  --bg-2: #FFFFFF;
  --bg-glass: rgba(255, 255, 255, 0.82);
  --bg-elev: rgba(15, 23, 42, 0.04);
  --bg-hover: rgba(15, 23, 42, 0.08);
  --bg-input: #FFFFFF;
  --border: rgba(15, 23, 42, 0.09);
  --border-top: rgba(255, 255, 255, 0.95);
  --border-hi: rgba(2, 132, 199, 0.45);
  --text: #0F172A;
  --muted: #475569;
  --dim: #94A3B8;
  --accent: #0284C7;
  --accent-2: #4F46E5;
  --accent-soft: rgba(2, 132, 199, 0.12);
  --aurora-a: rgba(2, 132, 199, 0.1);
  --aurora-b: rgba(16, 185, 129, 0.09);
  --aurora-c: rgba(99, 102, 241, 0.08);
  --shadow-lg: 0 22px 60px rgba(15, 23, 42, 0.14);
  --shadow-sm: 0 4px 16px rgba(15, 23, 42, 0.07);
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
}
.mono { font-family: 'JetBrains Mono', ui-monospace, Consolas, monospace; }

::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: var(--border-hi); border-radius: 99px; opacity: 0.5; }

/* AMBIENT LIVING BACKGROUND */
.hx-ambient {
  position: fixed; inset: 0; z-index: 0; pointer-events: none; overflow: hidden;
  background:
    radial-gradient(60vw 50vw at 12% 8%, var(--aurora-a), transparent 62%),
    radial-gradient(55vw 45vw at 88% 88%, var(--aurora-b), transparent 60%),
    radial-gradient(45vw 45vw at 55% 40%, var(--aurora-c), transparent 65%);
  animation: hxAurora 18s ease-in-out infinite alternate;
}
.reduce-motion .hx-ambient { animation: none; }
.reduce-motion * { transition-duration: 0.01ms !important; animation-duration: 0.01ms !important; }
@keyframes hxAurora {
  0% { transform: scale(1) translate3d(0, 0, 0); }
  100% { transform: scale(1.08) translate3d(-2%, 2%, 0); }
}

.hx-grid-bg {
  position: fixed; inset: 0; z-index: 0; pointer-events: none; opacity: 0.14;
  background-image: linear-gradient(var(--border) 1px, transparent 1px),
                    linear-gradient(90deg, var(--border) 1px, transparent 1px);
  background-size: 46px 46px;
}

/* OS SHELL: DOCK + TOPBAR + WORKSPACE */
.hx-os {
  position: relative; z-index: 1;
  display: grid; grid-template-columns: 74px 1fr;
  height: 100vh; width: 100vw; overflow: hidden;
}
@media (max-width: 820px) {
  .hx-os { grid-template-columns: 1fr; grid-template-rows: 1fr 66px; }
  .hx-dock {
    order: 2; flex-direction: row !important; width: 100% !important; height: 66px !important;
    border-right: none !important; border-top: 1px solid var(--border);
    padding: 6px 10px !important; overflow-x: auto; overflow-y: hidden !important;
    justify-content: flex-start !important; gap: 6px;
  }
  .hx-dock-sep, .hx-dock-bottom { display: none !important; }
}

/* MACOS / LOXONE DOCK */
.hx-dock {
  background: var(--bg-glass);
  backdrop-filter: blur(28px) saturate(180%);
  border-right: 1px solid var(--border);
  padding: 12px 8px;
  display: flex; flex-direction: column; align-items: center; justify-content: space-between;
  overflow-y: auto; overflow-x: hidden; z-index: 50;
}
.hx-dock-grp { display: flex; flex-direction: column; align-items: center; gap: 6px; width: 100%; }
@media (max-width: 820px) { .hx-dock-grp { flex-direction: row; width: auto; } }

.hx-logo {
  width: 44px; height: 44px; border-radius: 13px; margin-bottom: 6px;
  background: linear-gradient(135deg, var(--loxone), var(--accent));
  display: grid; place-items: center; font-weight: 900; font-size: 15px; color: #04070B;
  cursor: pointer; flex-shrink: 0; box-shadow: 0 6px 20px var(--accent-soft);
  transition: transform 0.25s var(--spring);
}
.hx-logo:hover { transform: scale(1.08); }

.hx-dock-btn {
  position: relative; width: 46px; height: 46px; border-radius: 13px;
  display: grid; place-items: center; font-size: 20px; cursor: pointer;
  background: transparent; border: 1px solid transparent; color: var(--text);
  flex-shrink: 0; transition: transform 0.24s var(--spring), background 0.16s, border-color 0.16s;
}
.hx-dock-btn:hover {
  transform: scale(1.16);
  background: var(--bg-hover);
  border-color: var(--border-top);
}
.hx-dock-btn.active {
  background: var(--accent-soft);
  border-color: var(--border-hi);
}
.hx-dock-btn.active::before {
  content: ""; position: absolute; left: -9px; width: 4px; height: 22px;
  border-radius: 99px; background: var(--accent); box-shadow: 0 0 12px var(--accent);
}
.hx-dock-btn::after {
  content: attr(data-tip); position: fixed; left: 82px;
  padding: 5px 10px; border-radius: 8px; background: var(--bg-2); border: 1px solid var(--border-top);
  font-size: 11.5px; font-weight: 700; color: var(--text); white-space: nowrap;
  pointer-events: none; opacity: 0; transform: translateX(-6px); transition: 0.14s; z-index: 500;
  box-shadow: var(--shadow-sm);
}
.hx-dock-btn:hover::after { opacity: 1; transform: translateX(0); }
@media (max-width: 820px) { .hx-dock-btn::after, .hx-dock-btn.active::before { display: none; } }
.hx-dock-sep { width: 30px; height: 1px; background: var(--border); margin: 4px 0; }

/* MAIN AREA & TOPBAR */
.hx-main { display: flex; flex-direction: column; min-width: 0; height: 100%; overflow: hidden; }
.hx-topbar {
  height: 58px; padding: 0 18px; flex-shrink: 0;
  background: var(--bg-glass); backdrop-filter: blur(26px) saturate(180%);
  border-bottom: 1px solid var(--border);
  display: flex; align-items: center; justify-content: space-between; gap: 12px; z-index: 40;
}
.hx-top-left, .hx-top-right { display: flex; align-items: center; gap: 8px; }

/* DYNAMIC ISLAND */
.hx-island {
  display: flex; align-items: center; gap: 10px; padding: 6px 15px;
  border-radius: 99px; background: #020306; border: 1px solid var(--border-top);
  color: #F8FAFC; font-size: 12px; font-weight: 600; min-width: 190px; max-width: 440px;
  cursor: pointer; justify-content: center; box-shadow: 0 8px 26px rgba(0,0,0,0.6);
  transition: all 0.3s var(--spring);
}
.hx-island:hover { border-color: var(--accent); transform: scale(1.03); }
.hx-island.active { border-color: var(--loxone); box-shadow: 0 0 24px rgba(105,195,80,0.28); }
.hx-eq { display: inline-flex; gap: 2px; align-items: flex-end; height: 12px; }
.hx-eq i { display: block; width: 3px; height: 4px; border-radius: 2px; background: var(--loxone); animation: hxEq 0.7s ease-in-out infinite alternate; }
.hx-eq i:nth-child(2) { animation-delay: 0.18s; }
.hx-eq i:nth-child(3) { animation-delay: 0.36s; }
@keyframes hxEq { from { height: 3px; } to { height: 12px; } }
@media (max-width: 680px) { .hx-island { display: none; } }

/* WORKSPACE & SPLIT VIEW */
.hx-stage {
  flex: 1; overflow-y: auto; overflow-x: hidden; padding: 20px 22px 60px;
  position: relative;
}
.hx-stage.frame-mode { padding: 0; overflow: hidden; }
.hx-view { display: none; animation: hxIn 0.28s var(--spring); max-width: 1560px; margin: 0 auto; }
.hx-view.active { display: block; }
@keyframes hxIn {
  from { opacity: 0; transform: translateY(10px) scale(0.992); }
  to { opacity: 1; transform: translateY(0) scale(1); }
}

.hx-frame-wrap { display: none; flex-direction: column; width: 100%; height: 100%; }
.hx-frame-wrap.active { display: flex; }
.hx-frame-bar {
  height: 40px; padding: 0 14px; background: var(--bg-1); border-bottom: 1px solid var(--border);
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

/* RIGHT CONTROL CENTER DRAWER */
.hx-drawer-bg { position: fixed; inset: 0; background: rgba(0,0,0,0.45); display: none; z-index: 250; backdrop-filter: blur(4px); }
.hx-drawer-bg.open { display: block; }
.hx-drawer {
  position: fixed; top: 10px; right: -380px; bottom: 10px; width: 350px; max-width: 92vw;
  background: var(--bg-2); backdrop-filter: blur(30px) saturate(180%);
  border: 1px solid var(--border-top); border-radius: 22px; padding: 20px;
  box-shadow: var(--shadow-lg); z-index: 260; overflow-y: auto;
  transition: transform 0.3s var(--spring);
}
.hx-drawer.open { transform: translateX(-390px); }
.hx-switch-row {
  display: flex; align-items: center; justify-content: space-between; padding: 11px 13px;
  border-radius: 13px; background: var(--bg-elev); border: 1px solid var(--border); margin-bottom: 8px; cursor: pointer;
}
.hx-sw { width: 38px; height: 22px; border-radius: 99px; background: rgba(255,255,255,0.14); position: relative; transition: 0.2s; }
.hx-sw::after { content: ""; position: absolute; width: 16px; height: 16px; border-radius: 50%; background: #fff; top: 3px; left: 3px; transition: transform 0.22s var(--spring); }
.hx-sw.on { background: var(--loxone); }
.hx-sw.on::after { transform: translateX(16px); }

/* NETFLIX HERO & CAROUSELS */
.nf-hero {
  position: relative; border-radius: 24px; overflow: hidden;
  border: 1px solid var(--border); border-top-color: var(--border-top);
  min-height: 235px; padding: 30px 32px; margin-bottom: 24px;
  display: flex; align-items: flex-end; justify-content: space-between; flex-wrap: wrap; gap: 18px;
  background: #060912; box-shadow: var(--shadow-lg);
}
.nf-hero-bg {
  position: absolute; inset: 0; pointer-events: none;
  background:
    radial-gradient(circle at 82% 20%, rgba(56,189,248,0.3), transparent 44%),
    radial-gradient(circle at 18% 82%, rgba(105,195,80,0.24), transparent 48%),
    radial-gradient(circle at 52% 48%, rgba(229,9,20,0.15), transparent 55%);
}
.nf-hero-vignette {
  position: absolute; inset: 0; pointer-events: none;
  background: linear-gradient(90deg, rgba(4,6,10,0.92) 0%, rgba(4,6,10,0.5) 60%, rgba(4,6,10,0.18) 100%),
              linear-gradient(180deg, transparent 35%, rgba(4,6,10,0.95) 100%);
}
.nf-hero-content, .nf-hero-actions { position: relative; z-index: 2; }
.nf-hero-title { margin: 10px 0 6px; font-size: clamp(26px, 3.5vw, 40px); font-weight: 900; letter-spacing: -0.03em; line-height: 1.06; }

.lx-hd { display: flex; align-items: center; justify-content: space-between; margin: 8px 0 11px; gap: 8px; }
.lx-title { font-size: 15px; font-weight: 800; display: flex; align-items: center; gap: 8px; }
.lx-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 13px; margin-bottom: 24px; }
.lx-tile {
  position: relative; overflow: hidden; border-radius: 18px; padding: 17px;
  background: var(--bg-1); border: 1px solid var(--border); border-top-color: var(--border-top);
  backdrop-filter: blur(20px); box-shadow: var(--shadow-sm); cursor: pointer;
  transition: transform 0.24s var(--spring), border-color 0.2s;
}
.lx-tile::before {
  content: ""; position: absolute; inset: 0; pointer-events: none; opacity: 0; transition: opacity 0.22s;
  background: radial-gradient(280px circle at var(--mx, 50%) var(--my, 50%), var(--accent-soft), transparent 68%);
}
.lx-tile:hover::before { opacity: 1; }
.lx-tile:hover { transform: translateY(-3px); border-color: var(--border-hi); }
.lx-led { width: 9px; height: 9px; border-radius: 50%; background: var(--loxone); box-shadow: 0 0 10px var(--loxone); }
.lx-led.cyan { background: var(--accent); box-shadow: 0 0 10px var(--accent); }
.lx-gauge-svg { width: 56px; height: 56px; transform: rotate(-90deg); flex-shrink: 0; }
.lx-gauge-track { fill: none; stroke: rgba(255,255,255,0.08); stroke-width: 6; }
.lx-gauge-fill { fill: none; stroke: var(--loxone); stroke-width: 6; stroke-linecap: round; transition: stroke-dashoffset 0.5s var(--spring); }

.nf-row {
  display: grid; grid-auto-flow: column; grid-auto-columns: minmax(240px, 270px);
  gap: 13px; overflow-x: auto; padding: 6px 2px 16px; scroll-snap-type: x mandatory; margin-bottom: 14px;
}
.nf-card {
  scroll-snap-align: start; border-radius: 16px; overflow: hidden; cursor: pointer;
  background: var(--bg-1); border: 1px solid var(--border); border-top-color: var(--border-top);
  display: flex; flex-direction: column; text-decoration: none; color: var(--text);
  transition: transform 0.3s var(--spring), box-shadow 0.3s var(--spring), border-color 0.2s;
}
.nf-card:hover { transform: scale(1.045) translateY(-4px); border-color: var(--border-hi); box-shadow: var(--shadow-lg); z-index: 5; }
.nf-art { height: 98px; padding: 13px; display: flex; flex-direction: column; justify-content: space-between; }
.nf-art.blue { background: radial-gradient(circle at 85% 20%, rgba(56,189,248,0.44), rgba(10,14,26,0.96) 72%); }
.nf-art.green { background: radial-gradient(circle at 85% 20%, rgba(105,195,80,0.42), rgba(10,14,26,0.96) 72%); }
.nf-art.red { background: radial-gradient(circle at 85% 20%, rgba(229,9,20,0.44), rgba(10,14,26,0.96) 72%); }
.nf-art.purple { background: radial-gradient(circle at 85% 20%, rgba(168,85,247,0.44), rgba(10,14,26,0.96) 72%); }
.nf-art.gold { background: radial-gradient(circle at 85% 20%, rgba(245,158,11,0.42), rgba(10,14,26,0.96) 72%); }
.nf-body { padding: 13px 15px 15px; flex: 1; display: flex; flex-direction: column; justify-content: space-between; gap: 6px; }

/* GENERAL UI */
.hx-card { background: var(--bg-1); border: 1px solid var(--border); border-top-color: var(--border-top); border-radius: 18px; padding: 18px 20px; backdrop-filter: blur(20px); box-shadow: var(--shadow-sm); }
.hx-card-hd { display: flex; justify-content: space-between; align-items: center; gap: 10px; margin-bottom: 12px; flex-wrap: wrap; }
.hx-btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 6px;
  padding: 7px 13px; border-radius: 9px; border: 1px solid var(--border-top);
  background: var(--bg-elev); color: var(--text); font-size: 12.5px; font-weight: 700;
  cursor: pointer; text-decoration: none; font-family: inherit; transition: 0.16s var(--spring); white-space: nowrap;
}
.hx-btn:hover { background: var(--bg-hover); transform: translateY(-1px); }
.hx-btn-sm { padding: 5px 9px; font-size: 11.5px; border-radius: 7px; }
.hx-btn-pri { background: linear-gradient(135deg, var(--accent), var(--accent-2)); color: #fff; border: none; }
.hx-btn-lox { background: linear-gradient(135deg, var(--loxone), #10B981); color: #04070B; border: none; font-weight: 800; }
.hx-btn-bad { background: var(--danger-soft); color: var(--danger); border-color: rgba(239,68,68,0.35); }
.hx-pill { display: inline-flex; align-items: center; gap: 4px; padding: 3px 9px; border-radius: 99px; font-size: 10.5px; font-weight: 700; background: var(--bg-elev); color: var(--muted); border: 1px solid var(--border); }
.hx-pill.ok { background: var(--ok-soft); color: var(--ok); border-color: rgba(16,185,129,0.3); }
.hx-pill.ac { background: var(--accent-soft); color: var(--accent); border-color: var(--border-hi); }
.hx-pill.bad { background: var(--danger-soft); color: var(--danger); }
.hx-pill.warn { background: var(--warn-soft); color: var(--warn); }
.hx-inp, .hx-sel, .hx-txt {
  width: 100%; padding: 9px 12px; border-radius: 10px; background: var(--bg-input);
  border: 1px solid var(--border-top); color: var(--text); font-family: inherit; font-size: 13px; outline: none;
}
.hx-inp:focus, .hx-txt:focus { border-color: var(--accent); }
.hx-kbd { padding: 2px 6px; border-radius: 5px; font-size: 10px; font-weight: 700; background: var(--bg-input); border: 1px solid var(--border-top); color: var(--muted); }
.hx-grid-2 { display: grid; grid-template-columns: 1.25fr 1fr; gap: 16px; }
.hx-grid-eq { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
@media (max-width: 980px) { .hx-grid-2, .hx-grid-eq { grid-template-columns: 1fr; } }
table.hx-tbl { width: 100%; border-collapse: collapse; font-size: 13px; }
table.hx-tbl th { text-align: left; padding: 9px 10px; font-size: 11px; color: var(--dim); text-transform: uppercase; border-bottom: 1px solid var(--border); }
table.hx-tbl td { padding: 9px 10px; border-bottom: 1px solid var(--border); }
.hx-meter { width: 100%; height: 6px; border-radius: 99px; background: var(--bg-elev); overflow: hidden; margin: 7px 0; }
.hx-meter-bar { height: 100%; background: linear-gradient(90deg, var(--loxone), var(--accent)); transition: width 0.3s; }

/* DUAL-PANE VFS 5.0 */
.vfs-shell { display: grid; grid-template-columns: 200px 1fr 270px; gap: 12px; align-items: start; }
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

/* VAULTKANBAN */
.kb-board { display: grid; grid-template-columns: repeat(4, minmax(230px, 1fr)); gap: 12px; overflow-x: auto; padding-bottom: 12px; }
.kb-col { background: var(--bg-1); border: 1px solid var(--border); border-radius: 16px; padding: 12px; min-height: 420px; display: flex; flex-direction: column; gap: 8px; }
.kb-col.drag-over { border-color: var(--loxone); background: var(--ok-soft); }
.kb-card { background: var(--bg-2); border: 1px solid var(--border-top); border-radius: 12px; padding: 11px 12px; cursor: grab; transition: transform 0.16s var(--spring); }
.kb-card:hover { transform: translateY(-2px); border-color: var(--accent); }

/* CALENDAR */
.cal-grid { display: grid; grid-template-columns: repeat(7, 1fr); gap: 6px; }
.cal-head { text-align: center; font-size: 11px; font-weight: 800; color: var(--dim); padding: 6px 0; text-transform: uppercase; }
.cal-cell { min-height: 76px; padding: 6px; border-radius: 11px; background: var(--bg-1); border: 1px solid var(--border); cursor: pointer; display: flex; flex-direction: column; gap: 3px; }
.cal-cell:hover { border-color: var(--accent); }
.cal-cell.today { border-color: var(--loxone); box-shadow: inset 0 0 0 1px var(--loxone); }
.cal-ev { font-size: 10px; padding: 2px 5px; border-radius: 5px; background: var(--accent-soft); color: var(--accent); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

/* GALLERY & LIGHTBOX & QUICKLOOK */
.gal-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(190px, 1fr)); gap: 10px; }
.gal-tile { aspect-ratio: 4/3; border-radius: 14px; overflow: hidden; background: #000; border: 1px solid var(--border); cursor: pointer; position: relative; }
.gal-tile img { width: 100%; height: 100%; object-fit: cover; transition: transform 0.35s var(--spring); }
.gal-tile:hover img { transform: scale(1.07); }

/* AUDIO PLAYER & DEV TOOLKIT */
.vb-viz { width: 100%; height: 120px; border-radius: 14px; background: #020408; border: 1px solid var(--border); display: block; }
.tk-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 14px; }

/* MODALS, OMNIBAR, QUICKLOOK, TOASTS */
.hx-modal-bg { position: fixed; inset: 0; background: rgba(2,4,10,0.8); backdrop-filter: blur(12px); display: none; align-items: center; justify-content: center; z-index: 400; padding: 16px; }
.hx-modal { width: 100%; max-width: 540px; max-height: 90vh; overflow-y: auto; background: var(--bg-2); border: 1px solid var(--border-top); border-radius: 22px; padding: 22px; box-shadow: var(--shadow-lg); animation: hxIn 0.2s var(--spring); }
.hx-modal.wide { max-width: 900px; }
.hx-omni-bg { position: fixed; inset: 0; background: rgba(2,4,10,0.82); backdrop-filter: blur(14px); display: none; align-items: flex-start; justify-content: center; padding-top: 10vh; z-index: 450; }
.hx-omni-box { width: 94%; max-width: 650px; background: var(--bg-2); border: 1px solid var(--border-hi); border-radius: 20px; box-shadow: var(--shadow-lg); overflow: hidden; animation: hxIn 0.18s var(--spring); }
.hx-omni-inp { width: 100%; padding: 17px 20px; border: none; border-bottom: 1px solid var(--border); background: transparent; color: var(--text); font-size: 16px; outline: none; font-family: inherit; }
.hx-omni-list { max-height: 390px; overflow-y: auto; padding: 8px; }
.hx-omni-row { display: flex; align-items: center; justify-content: space-between; padding: 10px 13px; border-radius: 10px; cursor: pointer; }
.hx-omni-row:hover, .hx-omni-row.sel { background: var(--accent-soft); }
.hx-toasts { position: fixed; bottom: 72px; right: 20px; display: flex; flex-direction: column; gap: 8px; z-index: 500; }
.hx-toast { padding: 11px 16px; border-radius: 12px; background: var(--bg-2); border: 1px solid var(--border-hi); box-shadow: var(--shadow-lg); font-size: 13px; font-weight: 600; animation: hxIn 0.2s var(--spring); }
.hx-term { background: #020408; color: #34D399; border: 1px solid var(--border-top); border-radius: 14px; padding: 16px; height: 420px; overflow-y: auto; font-family: 'JetBrains Mono', monospace; font-size: 12.5px; white-space: pre-wrap; }
"""


def register_os_v6_styles(app, ctx: Dict[str, Any]) -> None:
    return None
