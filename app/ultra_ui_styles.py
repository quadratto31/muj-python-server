from typing import Dict, Any

ULTRA_CSS = r"""
/* ============================================================================
   VAULTGRID OS v5.0 — LOXONE x NETFLIX ULTRA DESIGN SYSTEM
   Témata: obsidian (Loxone Dark) | cinema (Netflix Crimson) | light (Polar)
   ============================================================================ */
:root, [data-theme="obsidian"], [data-theme="dark"] {
  --bg-main: #05070B;
  --bg-pattern: radial-gradient(circle at 18% -5%, rgba(56, 189, 248, 0.11), transparent 45%),
                radial-gradient(circle at 88% 105%, rgba(16, 185, 129, 0.09), transparent 45%);
  --bg-sidebar: rgba(8, 11, 18, 0.96);
  --bg-topbar: rgba(7, 10, 17, 0.84);
  --bg-card: rgba(12, 17, 28, 0.86);
  --bg-tile: linear-gradient(165deg, rgba(20, 28, 46, 0.9), rgba(10, 14, 24, 0.95));
  --bg-elev: rgba(255, 255, 255, 0.045);
  --bg-elev-hover: rgba(255, 255, 255, 0.09);
  --bg-input: #04060B;
  --border: rgba(255, 255, 255, 0.085);
  --border-top: rgba(255, 255, 255, 0.16);
  --border-strong: rgba(255, 255, 255, 0.18);
  --text: #F8FAFC;
  --text-muted: #94A3B8;
  --text-dim: #64748B;
  --accent: #38BDF8;
  --accent-soft: rgba(56, 189, 248, 0.15);
  --accent-glow: rgba(56, 189, 248, 0.4);
  --loxone: #69C350;
  --ok: #10B981;
  --ok-soft: rgba(16, 185, 129, 0.16);
  --netflix: #E50914;
  --warn: #F59E0B;
  --warn-soft: rgba(245, 158, 11, 0.16);
  --danger: #EF4444;
  --danger-soft: rgba(239, 68, 68, 0.16);
  --shadow-lg: 0 28px 75px rgba(0, 0, 0, 0.72);
  --shadow-sm: 0 8px 26px rgba(0, 0, 0, 0.42);
  --spring: cubic-bezier(0.22, 1, 0.36, 1);
}

[data-theme="cinema"], [data-theme="carbon"] {
  --bg-main: #060608;
  --bg-pattern: radial-gradient(circle at 20% 0%, rgba(229, 9, 20, 0.12), transparent 45%),
                repeating-linear-gradient(45deg, #07080B 0px, #07080B 2px, #0A0C11 2px, #0A0C11 4px);
  --bg-sidebar: rgba(8, 9, 13, 0.97);
  --bg-topbar: rgba(9, 10, 14, 0.9);
  --bg-card: rgba(16, 18, 24, 0.92);
  --bg-tile: linear-gradient(165deg, rgba(24, 26, 35, 0.95), rgba(11, 12, 17, 0.98));
  --accent: #E50914;
  --accent-soft: rgba(229, 9, 20, 0.18);
  --accent-glow: rgba(229, 9, 20, 0.45);
}

[data-theme="light"] {
  --bg-main: #F1F5F9;
  --bg-pattern: radial-gradient(circle at 0% 0%, rgba(16, 185, 129, 0.08), transparent 45%);
  --bg-sidebar: #FFFFFF;
  --bg-topbar: rgba(255, 255, 255, 0.9);
  --bg-card: #FFFFFF;
  --bg-tile: linear-gradient(165deg, #FFFFFF, #F8FAFC);
  --bg-elev: #F1F5F9;
  --bg-elev-hover: #E2E8F0;
  --bg-input: #FFFFFF;
  --border: rgba(15, 23, 42, 0.09);
  --border-top: rgba(255, 255, 255, 0.9);
  --border-strong: rgba(15, 23, 42, 0.18);
  --text: #0F172A;
  --text-muted: #475569;
  --text-dim: #94A3B8;
  --accent: #0284C7;
  --accent-soft: rgba(2, 132, 199, 0.12);
  --accent-glow: rgba(2, 132, 199, 0.28);
  --ok: #059669;
  --ok-soft: rgba(5, 150, 105, 0.12);
  --shadow-lg: 0 22px 55px rgba(15, 23, 42, 0.14);
  --shadow-sm: 0 4px 14px rgba(15, 23, 42, 0.07);
}

* { box-sizing: border-box; }
html, body { height: 100%; }
body {
  margin: 0;
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  background-color: var(--bg-main);
  background-image: var(--bg-pattern);
  background-attachment: fixed;
  color: var(--text);
  -webkit-font-smoothing: antialiased;
  font-size: 13.5px;
  line-height: 1.5;
  overflow-x: hidden;
}
.mono { font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Consolas, monospace; }

::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: var(--border-strong); border-radius: 99px; }
::-webkit-scrollbar-thumb:hover { background: var(--text-dim); }

/* ============================================================================
   LAYOUT & SIDEBAR & TOPBAR
   ============================================================================ */
.vg-shell { display: grid; grid-template-columns: 256px 1fr; min-height: 100vh; }
@media (max-width: 960px) {
  .vg-shell { grid-template-columns: 1fr; }
  .vg-sidebar {
    position: fixed; left: -280px; top: 0; bottom: 0; width: 260px; z-index: 200;
    transition: transform 0.28s var(--spring);
  }
  .vg-sidebar.open { transform: translateX(280px); box-shadow: var(--shadow-lg); }
}

.vg-sidebar {
  background: var(--bg-sidebar);
  backdrop-filter: blur(26px);
  border-right: 1px solid var(--border);
  padding: 16px 12px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  position: sticky;
  top: 0;
  height: 100vh;
  overflow-y: auto;
}
.vg-brand-row {
  display: flex; align-items: center; justify-content: space-between;
  padding: 4px 6px 14px; border-bottom: 1px solid var(--border); margin-bottom: 14px;
}
.vg-brand-logo {
  width: 34px; height: 34px; border-radius: 10px;
  background: linear-gradient(135deg, var(--loxone), var(--accent));
  display: grid; place-items: center; font-weight: 900; font-size: 14px; color: #040711;
  box-shadow: 0 4px 18px var(--accent-glow);
}
.vg-nav-group { margin-bottom: 16px; }
.vg-nav-lbl {
  font-size: 10px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.1em;
  color: var(--text-dim); padding: 0 10px; margin-bottom: 6px;
}
.vg-nav-item {
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  padding: 8.5px 11px; border-radius: 10px; color: var(--text-muted);
  font-weight: 600; font-size: 13px; cursor: pointer; text-decoration: none;
  border: 1px solid transparent; transition: transform 0.2s var(--spring), background 0.16s, color 0.16s;
  margin-bottom: 2px;
}
.vg-nav-item:hover { background: var(--bg-elev-hover); color: var(--text); transform: translateX(2px); }
.vg-nav-item.active {
  background: var(--accent-soft); color: var(--accent);
  border-color: var(--accent-glow);
  box-shadow: inset 3px 0 0 var(--accent);
}
.vg-nav-left { display: flex; align-items: center; gap: 9px; }

.vg-main { display: flex; flex-direction: column; min-width: 0; }
.vg-topbar {
  height: 58px; padding: 0 24px; background: var(--bg-topbar);
  backdrop-filter: blur(24px) saturate(180%); border-bottom: 1px solid var(--border);
  display: flex; align-items: center; justify-content: space-between; gap: 12px;
  position: sticky; top: 0; z-index: 60;
}
.vg-omni-trigger {
  display: flex; align-items: center; gap: 10px; padding: 7px 14px;
  border-radius: 11px; background: var(--bg-elev); border: 1px solid var(--border);
  color: var(--text-muted); font-size: 13px; cursor: pointer; min-width: 260px;
  transition: border-color 0.2s, background 0.2s;
}
.vg-omni-trigger:hover { border-color: var(--accent); background: var(--bg-elev-hover); color: var(--text); }
@media (max-width: 640px) { .vg-omni-trigger { min-width: 140px; } }

.vg-kbd {
  padding: 2px 6px; border-radius: 5px; font-size: 10px; font-weight: 700;
  background: var(--bg-input); border: 1px solid var(--border-strong); color: var(--text-muted);
}

/* ============================================================================
   WORKSPACE & STAGGERED VIEW ANIMACE
   ============================================================================ */
.vg-workspace { padding: 22px 24px 60px; max-width: 1520px; width: 100%; margin: 0 auto; }
.vg-view { display: none; animation: vgSpringIn 0.34s var(--spring); }
.vg-view.active { display: block; }
@keyframes vgSpringIn {
  from { opacity: 0; transform: translateY(10px) scale(0.992); }
  to { opacity: 1; transform: translateY(0) scale(1); }
}

/* ============================================================================
   NETFLIX CINEMA HERO BANNER
   ============================================================================ */
.nf-hero {
  position: relative;
  border-radius: 22px;
  overflow: hidden;
  border: 1px solid var(--border);
  border-top-color: var(--border-top);
  min-height: 250px;
  padding: 32px 34px;
  margin-bottom: 24px;
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 20px;
  background: #070B14;
  box-shadow: var(--shadow-lg);
}
.nf-hero-bg {
  position: absolute; inset: 0; z-index: 0; pointer-events: none;
  background:
    radial-gradient(circle at 80% 25%, rgba(56, 189, 248, 0.28), transparent 45%),
    radial-gradient(circle at 20% 80%, rgba(105, 195, 80, 0.22), transparent 50%),
    radial-gradient(circle at 55% 50%, rgba(229, 9, 20, 0.14), transparent 55%);
  animation: nfPulseGlow 9s ease-in-out infinite alternate;
}
@keyframes nfPulseGlow {
  0% { transform: scale(1) translate(0, 0); opacity: 0.9; }
  100% { transform: scale(1.06) translate(-1%, 1%); opacity: 1; }
}
.nf-hero-grid {
  position: absolute; inset: 0; z-index: 0; pointer-events: none; opacity: 0.18;
  background-image: linear-gradient(rgba(255,255,255,0.06) 1px, transparent 1px),
                    linear-gradient(90deg, rgba(255,255,255,0.06) 1px, transparent 1px);
  background-size: 38px 38px;
  mask-image: linear-gradient(180deg, rgba(0,0,0,1) 20%, rgba(0,0,0,0) 100%);
}
.nf-hero-vignette {
  position: absolute; inset: 0; z-index: 1; pointer-events: none;
  background: linear-gradient(90deg, rgba(5,7,11,0.92) 0%, rgba(5,7,11,0.55) 55%, rgba(5,7,11,0.2) 100%),
              linear-gradient(180deg, transparent 35%, rgba(5,7,11,0.95) 100%);
}
.nf-hero-content { position: relative; z-index: 2; max-width: 660px; }
.nf-hero-title {
  margin: 10px 0 8px;
  font-size: clamp(26px, 3.6vw, 40px);
  font-weight: 900;
  letter-spacing: -0.03em;
  line-height: 1.08;
}
.nf-hero-actions { position: relative; z-index: 2; display: flex; gap: 10px; flex-wrap: wrap; align-items: center; }

/* ============================================================================
   LOXONE TACTILE SMART TILES & SPOTLIGHT + KRUHOVÉ SVG BUDÍKY
   ============================================================================ */
.lx-section-hd {
  display: flex; align-items: center; justify-content: space-between;
  margin: 8px 0 12px; padding: 0 2px;
}
.lx-section-title { font-size: 15px; font-weight: 800; letter-spacing: -0.01em; display: flex; align-items: center; gap: 8px; }

.lx-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(225px, 1fr));
  gap: 14px;
  margin-bottom: 26px;
}
.lx-tile {
  position: relative;
  overflow: hidden;
  background: var(--bg-tile);
  border: 1px solid var(--border);
  border-top-color: var(--border-top);
  border-radius: 18px;
  padding: 18px;
  backdrop-filter: blur(22px);
  box-shadow: var(--shadow-sm);
  transition: transform 0.25s var(--spring), border-color 0.2s, box-shadow 0.25s var(--spring);
  cursor: pointer;
}
.lx-tile::before {
  content: "";
  position: absolute;
  inset: 0;
  pointer-events: none;
  opacity: 0;
  transition: opacity 0.25s;
  background: radial-gradient(320px circle at var(--mx, 50%) var(--my, 50%), rgba(56, 189, 248, 0.16), transparent 65%);
}
.lx-tile:hover::before { opacity: 1; }
.lx-tile:hover {
  transform: translateY(-3px);
  border-color: var(--border-strong);
  box-shadow: 0 18px 40px rgba(0, 0, 0, 0.55);
}

.lx-tile-top { display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; }
.lx-led {
  width: 9px; height: 9px; border-radius: 50%;
  background: var(--loxone);
  box-shadow: 0 0 10px var(--loxone);
}
.lx-led.cyan { background: var(--accent); box-shadow: 0 0 10px var(--accent); }
.lx-led.warn { background: var(--warn); box-shadow: 0 0 10px var(--warn); }

.lx-gauge-row { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.lx-gauge-svg { width: 58px; height: 58px; transform: rotate(-90deg); flex-shrink: 0; }
.lx-gauge-track { fill: none; stroke: rgba(255,255,255,0.08); stroke-width: 6; }
.lx-gauge-fill {
  fill: none; stroke: var(--loxone); stroke-width: 6; stroke-linecap: round;
  transition: stroke-dashoffset 0.5s var(--spring), stroke 0.3s;
}
.lx-val-big { font-size: 26px; font-weight: 900; letter-spacing: -0.02em; line-height: 1.1; }
.lx-sub { font-size: 11.5px; color: var(--text-muted); margin-top: 3px; }

/* ============================================================================
   NETFLIX HORIZONTAL CAROUSEL ROWS (KARTY PRODUKTŮ & AKCÍ)
   ============================================================================ */
.nf-row-wrap { margin-bottom: 26px; }
.nf-row {
  display: grid;
  grid-auto-flow: column;
  grid-auto-columns: minmax(255px, 285px);
  gap: 14px;
  overflow-x: auto;
  padding: 6px 4px 16px;
  scroll-snap-type: x mandatory;
}
@media (max-width: 640px) { .nf-row { grid-auto-columns: 78%; } }

.nf-card {
  position: relative;
  scroll-snap-align: start;
  border-radius: 16px;
  overflow: hidden;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-top-color: var(--border-top);
  text-decoration: none;
  color: var(--text);
  display: flex;
  flex-direction: column;
  transition: transform 0.32s var(--spring), box-shadow 0.32s var(--spring), border-color 0.2s;
  will-change: transform;
}
.nf-card:hover {
  transform: scale(1.045) translateY(-4px);
  border-color: var(--accent-glow);
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.78), 0 0 26px var(--accent-soft);
  z-index: 10;
}
.nf-card-art {
  height: 116px;
  position: relative;
  padding: 14px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  overflow: hidden;
}
.nf-card-art.art-blue { background: radial-gradient(circle at 85% 20%, rgba(56,189,248,0.42), rgba(11,17,32,0.96) 72%); }
.nf-card-art.art-green { background: radial-gradient(circle at 85% 20%, rgba(16,185,129,0.42), rgba(11,17,32,0.96) 72%); }
.nf-card-art.art-red { background: radial-gradient(circle at 85% 20%, rgba(229,9,20,0.42), rgba(11,17,32,0.96) 72%); }
.nf-card-art.art-purple { background: radial-gradient(circle at 85% 20%, rgba(168,85,247,0.42), rgba(11,17,32,0.96) 72%); }
.nf-card-art.art-gold { background: radial-gradient(circle at 85% 20%, rgba(245,158,11,0.4), rgba(11,17,32,0.96) 72%); }

.nf-card-icon {
  font-size: 30px;
  filter: drop-shadow(0 6px 14px rgba(0,0,0,0.6));
  transition: transform 0.3s var(--spring);
}
.nf-card:hover .nf-card-icon { transform: scale(1.12); }

.nf-card-body { padding: 14px 16px 16px; flex: 1; display: flex; flex-direction: column; justify-content: space-between; gap: 10px; }
.nf-card-title { font-size: 15px; font-weight: 800; margin: 0 0 4px; }
.nf-card-desc { font-size: 12px; color: var(--text-muted); margin: 0; line-height: 1.45; }
.nf-card-cta {
  display: inline-flex; align-items: center; gap: 5px; font-size: 12px; font-weight: 700;
  color: var(--accent); opacity: 0.85; transition: opacity 0.2s, transform 0.2s;
}
.nf-card:hover .nf-card-cta { opacity: 1; transform: translateX(3px); }

/* ============================================================================
   STANDARDNÍ KOMPONENTY (CARDS, BUTTONS, INPUTS, TABLES, VFS, MODALS)
   ============================================================================ */
.vg-card {
  background: var(--bg-card); border: 1px solid var(--border); border-top-color: var(--border-top);
  border-radius: 18px; padding: 20px; backdrop-filter: blur(18px); box-shadow: var(--shadow-sm);
}
.vg-card-hd { display: flex; justify-content: space-between; align-items: center; gap: 10px; margin-bottom: 14px; flex-wrap: wrap; }
.vg-card-title { margin: 0; font-size: 15px; font-weight: 700; }

.vg-btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 6px;
  padding: 8px 14px; border-radius: 10px; border: 1px solid var(--border-strong);
  background: var(--bg-elev); color: var(--text); font-size: 12.5px; font-weight: 700;
  cursor: pointer; text-decoration: none; font-family: inherit;
  transition: transform 0.18s var(--spring), background 0.15s, filter 0.15s; white-space: nowrap;
}
.vg-btn:hover { background: var(--bg-elev-hover); transform: translateY(-1px); }
.vg-btn:active { transform: scale(0.98); }
.vg-btn-sm { padding: 5px 10px; font-size: 12px; border-radius: 8px; }
.vg-btn-primary {
  background: linear-gradient(135deg, var(--accent), #6366F1); color: #fff;
  border: none; box-shadow: 0 6px 20px var(--accent-glow);
}
.vg-btn-primary:hover { filter: brightness(1.1); }
.vg-btn-loxone {
  background: linear-gradient(135deg, var(--loxone), #10B981); color: #04070B;
  border: none; font-weight: 800; box-shadow: 0 6px 20px rgba(105, 195, 80, 0.35);
}
.vg-btn-ok { background: var(--ok-soft); border-color: rgba(16,185,129,0.35); color: var(--ok); }
.vg-btn-danger { background: var(--danger-soft); border-color: rgba(239,68,68,0.35); color: var(--danger); }

.vg-pill, .pill {
  display: inline-flex; align-items: center; gap: 5px; padding: 3px 9px;
  border-radius: 99px; font-size: 11px; font-weight: 700;
  background: var(--bg-elev); color: var(--text-muted); border: 1px solid var(--border);
}
.vg-pill.ok, .pill.ok { background: var(--ok-soft); color: var(--ok); border-color: rgba(16,185,129,0.32); }
.vg-pill.accent, .pill.accent { background: var(--accent-soft); color: var(--accent); border-color: var(--accent-glow); }
.vg-pill.warn, .pill.warn { background: var(--warn-soft); color: var(--warn); border-color: rgba(245,158,11,0.32); }
.vg-pill.bad, .pill.bad { background: var(--danger-soft); color: var(--danger); border-color: rgba(239,68,68,0.32); }

.vg-inp, .vg-sel, .vg-txt {
  width: 100%; padding: 9px 12px; border-radius: 10px; background: var(--bg-input);
  border: 1px solid var(--border-strong); color: var(--text); font-family: inherit;
  font-size: 13px; outline: none; transition: border-color 0.16s, box-shadow 0.16s;
}
.vg-inp:focus, .vg-sel:focus, .vg-txt:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }

.vg-kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; margin-bottom: 18px; }
.vg-kpi { background: var(--bg-card); border: 1px solid var(--border); border-radius: 16px; padding: 16px 18px; }
.vg-kpi-lbl { font-size: 11.5px; color: var(--text-muted); font-weight: 600; display: flex; justify-content: space-between; }
.vg-kpi-val { font-size: 26px; font-weight: 800; margin: 6px 0 3px; letter-spacing: -0.02em; }
.vg-kpi-sub { font-size: 11.5px; color: var(--text-dim); }
.vg-meter { width: 100%; height: 6px; border-radius: 99px; background: var(--bg-elev); overflow: hidden; margin: 8px 0; }
.vg-meter-bar { height: 100%; border-radius: 99px; background: linear-gradient(90deg, var(--loxone), var(--accent)); transition: width 0.4s var(--spring); }

.vg-grid-2 { display: grid; grid-template-columns: 1.35fr 1fr; gap: 16px; margin-bottom: 20px; }
.vg-grid-equal { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 20px; }
@media (max-width: 1000px) { .vg-grid-2, .vg-grid-equal { grid-template-columns: 1fr; } }
.vg-svg-chart { width: 100%; height: 135px; display: block; overflow: visible; }

table.vg-table { width: 100%; border-collapse: collapse; font-size: 13px; }
table.vg-table th {
  text-align: left; padding: 10px; color: var(--text-dim); font-size: 11px;
  font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; border-bottom: 1px solid var(--border);
}
table.vg-table td { padding: 10px; border-bottom: 1px solid var(--border); vertical-align: middle; }
table.vg-table tr:hover td { background: var(--bg-elev); }
table.vg-table tr:last-child td { border-bottom: none; }

/* VFS EXPLORER */
.vfs-layout { display: grid; grid-template-columns: 220px 1fr 295px; gap: 14px; align-items: start; }
@media (max-width: 1180px) { .vfs-layout { grid-template-columns: 1fr 280px; } .vfs-tree-pane { display: none; } }
@media (max-width: 820px) { .vfs-layout { grid-template-columns: 1fr; } .vfs-insp-pane { display: none; } }
.vfs-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(165px, 1fr)); gap: 12px; }
.vfs-item-card {
  background: var(--bg-tile); border: 1px solid var(--border); border-top-color: var(--border-top);
  border-radius: 14px; padding: 14px; cursor: pointer;
  transition: transform 0.2s var(--spring), border-color 0.16s, background 0.16s;
  display: flex; flex-direction: column; gap: 8px;
}
.vfs-item-card:hover { border-color: var(--accent); transform: translateY(-2px); }
.vfs-item-card.selected { border-color: var(--accent); background: var(--accent-soft); }
.vfs-dropzone {
  border: 2px dashed var(--border-strong); border-radius: 14px; padding: 16px;
  text-align: center; color: var(--text-muted); font-size: 12.5px; margin-bottom: 14px; transition: 0.16s;
}
.vfs-dropzone.over { border-color: var(--loxone); background: var(--ok-soft); color: var(--text); }
.vfs-tree-item {
  display: flex; align-items: center; gap: 7px; padding: 6px 9px; border-radius: 8px;
  cursor: pointer; font-size: 12.5px; color: var(--text-muted); margin-bottom: 2px;
}
.vfs-tree-item:hover, .vfs-tree-item.active { background: var(--accent-soft); color: var(--accent); }

/* CODE STUDIO & TERMINAL */
.studio-split { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; height: 64vh; }
@media (max-width: 900px) { .studio-split { grid-template-columns: 1fr; height: auto; } }
.studio-editor { height: 100%; min-height: 360px; font-family: 'JetBrains Mono', monospace; font-size: 12.5px; resize: none; line-height: 1.55; }
.studio-frame { width: 100%; height: 100%; min-height: 360px; border: 1px solid var(--border); border-radius: 12px; background: #fff; }
.vg-terminal {
  background: #020409; color: #34D399; border: 1px solid var(--border-strong);
  border-radius: 14px; padding: 16px; height: 410px; overflow-y: auto;
  font-family: 'JetBrains Mono', monospace; font-size: 12.5px; white-space: pre-wrap; line-height: 1.5;
}

/* MODALS, CTX, OMNIBAR, TOASTS */
.vg-modal-bg {
  position: fixed; inset: 0; background: rgba(2, 4, 10, 0.78); backdrop-filter: blur(10px);
  display: none; align-items: center; justify-content: center; z-index: 9999; padding: 16px;
}
.vg-modal {
  width: 100%; max-width: 490px; background: var(--bg-sidebar); border: 1px solid var(--border-strong);
  border-radius: 20px; padding: 24px; box-shadow: var(--shadow-lg); animation: vgSpringIn 0.22s var(--spring);
}
.vg-ctx {
  position: fixed; display: none; min-width: 195px; background: var(--bg-sidebar);
  border: 1px solid var(--border-strong); border-radius: 13px; padding: 6px;
  box-shadow: var(--shadow-lg); z-index: 9998;
}
.vg-ctx-btn {
  display: flex; align-items: center; gap: 8px; width: 100%; padding: 8px 11px;
  border: none; background: transparent; color: var(--text); font-size: 12.5px;
  font-weight: 600; border-radius: 8px; cursor: pointer; text-align: left; font-family: inherit;
}
.vg-ctx-btn:hover { background: var(--accent-soft); color: var(--accent); }
.vg-ctx-btn.danger:hover { background: var(--danger-soft); color: var(--danger); }

.vg-omni-bg {
  position: fixed; inset: 0; background: rgba(2, 4, 10, 0.8); backdrop-filter: blur(14px);
  display: none; align-items: flex-start; justify-content: center; padding-top: 11vh; z-index: 10000;
}
.vg-omni-box {
  width: 94%; max-width: 650px; background: var(--bg-sidebar); border: 1px solid var(--accent-glow);
  border-radius: 20px; box-shadow: var(--shadow-lg); overflow: hidden; animation: vgSpringIn 0.2s var(--spring);
}
.vg-omni-inp {
  width: 100%; padding: 17px 20px; border: none; border-bottom: 1px solid var(--border);
  background: transparent; color: var(--text); font-size: 15.5px; outline: none; font-family: inherit;
}
.vg-omni-list { max-height: 380px; overflow-y: auto; padding: 8px; }
.vg-omni-row {
  display: flex; align-items: center; justify-content: space-between; padding: 10px 13px;
  border-radius: 10px; cursor: pointer; transition: 0.12s;
}
.vg-omni-row:hover, .vg-omni-row.sel { background: var(--accent-soft); }

.vg-toast-stack { position: fixed; bottom: 22px; right: 22px; display: flex; flex-direction: column; gap: 8px; z-index: 10005; }
.vg-toast {
  padding: 11px 16px; border-radius: 12px; background: var(--bg-sidebar);
  border: 1px solid var(--border-strong); box-shadow: var(--shadow-lg);
  font-size: 13px; font-weight: 600; animation: vgSpringIn 0.22s var(--spring);
}
"""


def register_ultra_ui_styles(app, ctx: Dict[str, Any]) -> None:
    return None
