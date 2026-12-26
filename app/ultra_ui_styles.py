from typing import Dict, Any

ULTRA_CSS = r"""
/* ============================================================================
   VAULTGRID OS v4.0 ULTRA DESIGN SYSTEM
   Témata: obsidian | carbon | light
   ============================================================================ */
:root, [data-theme="obsidian"], [data-theme="dark"] {
  --bg-main: #050811;
  --bg-pattern: radial-gradient(circle at 15% 0%, rgba(56, 189, 248, 0.09), transparent 42%),
                radial-gradient(circle at 85% 100%, rgba(99, 102, 241, 0.08), transparent 45%);
  --bg-sidebar: #080c17;
  --bg-topbar: rgba(9, 13, 24, 0.88);
  --bg-card: rgba(13, 18, 32, 0.86);
  --bg-elev: rgba(255, 255, 255, 0.045);
  --bg-elev-hover: rgba(255, 255, 255, 0.085);
  --bg-input: #04060d;
  --border: rgba(255, 255, 255, 0.09);
  --border-strong: rgba(255, 255, 255, 0.17);
  --text: #f8fafc;
  --text-muted: #94a3b8;
  --text-dim: #64748b;
  --accent: #38bdf8;
  --accent-soft: rgba(56, 189, 248, 0.15);
  --accent-glow: rgba(56, 189, 248, 0.35);
  --ok: #10b981;
  --ok-soft: rgba(16, 185, 129, 0.15);
  --warn: #f59e0b;
  --warn-soft: rgba(245, 158, 11, 0.16);
  --danger: #ef4444;
  --danger-soft: rgba(239, 68, 68, 0.16);
  --shadow-lg: 0 24px 60px rgba(0, 0, 0, 0.65);
  --shadow-sm: 0 4px 16px rgba(0, 0, 0, 0.35);
}

[data-theme="carbon"] {
  --bg-main: #060709;
  --bg-pattern: repeating-linear-gradient(45deg, #07090d 0px, #07090d 2px, #0b0d13 2px, #0b0d13 4px);
  --bg-sidebar: #090b0f;
  --bg-topbar: rgba(10, 12, 17, 0.92);
  --bg-card: rgba(15, 18, 25, 0.94);
  --bg-elev: rgba(255, 255, 255, 0.04);
  --bg-elev-hover: rgba(255, 255, 255, 0.09);
  --bg-input: #040507;
  --border: rgba(255, 255, 255, 0.085);
  --border-strong: rgba(255, 255, 255, 0.16);
  --accent: #22d3ee;
  --accent-soft: rgba(34, 211, 238, 0.15);
  --accent-glow: rgba(34, 211, 238, 0.35);
}

[data-theme="light"] {
  --bg-main: #f1f5f9;
  --bg-pattern: radial-gradient(circle at 0% 0%, rgba(14, 165, 233, 0.07), transparent 45%);
  --bg-sidebar: #ffffff;
  --bg-topbar: rgba(255, 255, 255, 0.9);
  --bg-card: #ffffff;
  --bg-elev: #f8fafc;
  --bg-elev-hover: #e2e8f0;
  --bg-input: #ffffff;
  --border: rgba(15, 23, 42, 0.09);
  --border-strong: rgba(15, 23, 42, 0.18);
  --text: #0f172a;
  --text-muted: #475569;
  --text-dim: #94a3b8;
  --accent: #0284c7;
  --accent-soft: rgba(2, 132, 199, 0.12);
  --accent-glow: rgba(2, 132, 199, 0.28);
  --ok: #059669;
  --ok-soft: rgba(5, 150, 105, 0.12);
  --warn: #d97706;
  --warn-soft: rgba(217, 119, 6, 0.12);
  --danger: #dc2626;
  --danger-soft: rgba(220, 38, 38, 0.12);
  --shadow-lg: 0 20px 50px rgba(15, 23, 42, 0.12);
  --shadow-sm: 0 2px 10px rgba(15, 23, 42, 0.06);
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
}
.mono { font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Consolas, monospace; }

::-webkit-scrollbar { width: 7px; height: 7px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: var(--border-strong); border-radius: 99px; }
::-webkit-scrollbar-thumb:hover { background: var(--text-dim); }

/* LAYOUT */
.vg-shell { display: grid; grid-template-columns: 260px 1fr; min-height: 100vh; }
@media (max-width: 960px) {
  .vg-shell { grid-template-columns: 1fr; }
  .vg-sidebar {
    position: fixed; left: -280px; top: 0; bottom: 0; width: 260px; z-index: 200;
    transition: transform 0.22s cubic-bezier(0.16, 1, 0.3, 1);
  }
  .vg-sidebar.open { transform: translateX(280px); box-shadow: var(--shadow-lg); }
}

/* SIDEBAR */
.vg-sidebar {
  background: var(--bg-sidebar);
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
  width: 32px; height: 32px; border-radius: 9px;
  background: linear-gradient(135deg, var(--accent), #6366f1);
  display: grid; place-items: center; font-weight: 900; font-size: 14px; color: #fff;
  box-shadow: 0 4px 14px var(--accent-glow);
}
.vg-nav-group { margin-bottom: 16px; }
.vg-nav-lbl {
  font-size: 10.5px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em;
  color: var(--text-dim); padding: 0 10px; margin-bottom: 6px;
}
.vg-nav-item {
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  padding: 9px 11px; border-radius: 10px; color: var(--text-muted);
  font-weight: 600; font-size: 13px; cursor: pointer; text-decoration: none;
  border: 1px solid transparent; transition: 0.14s; margin-bottom: 2px;
}
.vg-nav-item:hover { background: var(--bg-elev-hover); color: var(--text); }
.vg-nav-item.active {
  background: var(--accent-soft); color: var(--accent);
  border-color: var(--accent-glow);
}
.vg-nav-left { display: flex; align-items: center; gap: 9px; }

/* TOPBAR */
.vg-main { display: flex; flex-direction: column; min-width: 0; }
.vg-topbar {
  height: 58px; padding: 0 22px; background: var(--bg-topbar);
  backdrop-filter: blur(20px); border-bottom: 1px solid var(--border);
  display: flex; align-items: center; justify-content: space-between; gap: 12px;
  position: sticky; top: 0; z-index: 60;
}
.vg-omni-trigger {
  display: flex; align-items: center; gap: 10px; padding: 7px 13px;
  border-radius: 10px; background: var(--bg-elev); border: 1px solid var(--border);
  color: var(--text-muted); font-size: 13px; cursor: pointer; min-width: 260px; transition: 0.14s;
}
.vg-omni-trigger:hover { border-color: var(--accent); color: var(--text); }
@media (max-width: 640px) { .vg-omni-trigger { min-width: 150px; } }

.vg-kbd {
  padding: 2px 6px; border-radius: 5px; font-size: 10.5px; font-weight: 700;
  background: var(--bg-input); border: 1px solid var(--border-strong); color: var(--text-muted);
}

/* WORKSPACE & VIEWS */
.vg-workspace { padding: 22px; max-width: 1460px; width: 100%; margin: 0 auto; }
.vg-view { display: none; animation: vgViewIn 0.18s cubic-bezier(0.16, 1, 0.3, 1); }
.vg-view.active { display: block; }
@keyframes vgViewIn { from { opacity: 0; transform: translateY(5px); } to { opacity: 1; transform: translateY(0); } }

/* CARDS, BUTTONS, PILLS, INPUTS */
.vg-card {
  background: var(--bg-card); border: 1px solid var(--border); border-radius: 16px;
  padding: 18px 20px; backdrop-filter: blur(14px); box-shadow: var(--shadow-sm);
}
.vg-card-hd { display: flex; justify-content: space-between; align-items: center; gap: 10px; margin-bottom: 14px; flex-wrap: wrap; }
.vg-card-title { margin: 0; font-size: 15px; font-weight: 700; }

.vg-btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 6px;
  padding: 8px 13px; border-radius: 9px; border: 1px solid var(--border-strong);
  background: var(--bg-elev); color: var(--text); font-size: 12.5px; font-weight: 600;
  cursor: pointer; text-decoration: none; font-family: inherit; transition: 0.14s; white-space: nowrap;
}
.vg-btn:hover { background: var(--bg-elev-hover); transform: translateY(-1px); }
.vg-btn:active { transform: translateY(0); }
.vg-btn-sm { padding: 5px 10px; font-size: 12px; border-radius: 7px; }
.vg-btn-primary {
  background: linear-gradient(135deg, var(--accent), #6366f1); color: #fff;
  border: none; box-shadow: 0 4px 14px var(--accent-glow);
}
.vg-btn-primary:hover { filter: brightness(1.08); }
.vg-btn-ok { background: var(--ok-soft); border-color: rgba(16,185,129,0.35); color: var(--ok); }
.vg-btn-danger { background: var(--danger-soft); border-color: rgba(239,68,68,0.35); color: var(--danger); }

.vg-pill {
  display: inline-flex; align-items: center; gap: 5px; padding: 3px 9px;
  border-radius: 99px; font-size: 11px; font-weight: 700;
  background: var(--bg-elev); color: var(--text-muted); border: 1px solid var(--border);
}
.vg-pill.ok { background: var(--ok-soft); color: var(--ok); border-color: rgba(16,185,129,0.3); }
.vg-pill.accent { background: var(--accent-soft); color: var(--accent); border-color: var(--accent-glow); }
.vg-pill.warn { background: var(--warn-soft); color: var(--warn); border-color: rgba(245,158,11,0.3); }
.vg-pill.bad { background: var(--danger-soft); color: var(--danger); border-color: rgba(239,68,68,0.3); }

.vg-inp, .vg-sel, .vg-txt {
  width: 100%; padding: 9px 12px; border-radius: 9px; background: var(--bg-input);
  border: 1px solid var(--border-strong); color: var(--text); font-family: inherit;
  font-size: 13px; outline: none; transition: 0.14s;
}
.vg-inp:focus, .vg-sel:focus, .vg-txt:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }

/* METERS & KPI */
.vg-kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; margin-bottom: 18px; }
.vg-kpi { background: var(--bg-card); border: 1px solid var(--border); border-radius: 15px; padding: 16px 18px; }
.vg-kpi-lbl { font-size: 11.5px; color: var(--text-muted); font-weight: 600; display: flex; justify-content: space-between; }
.vg-kpi-val { font-size: 26px; font-weight: 800; margin: 6px 0 3px; letter-spacing: -0.02em; }
.vg-kpi-sub { font-size: 11.5px; color: var(--text-dim); }
.vg-meter { width: 100%; height: 6px; border-radius: 99px; background: var(--bg-elev); overflow: hidden; margin: 8px 0; }
.vg-meter-bar { height: 100%; border-radius: 99px; background: linear-gradient(90deg, var(--accent), #818cf8); transition: width 0.35s ease; }

/* CHARTS & GRIDS */
.vg-grid-2 { display: grid; grid-template-columns: 1.35fr 1fr; gap: 16px; margin-bottom: 18px; }
.vg-grid-equal { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 18px; }
@media (max-width: 1000px) { .vg-grid-2, .vg-grid-equal { grid-template-columns: 1fr; } }
.vg-svg-chart { width: 100%; height: 130px; display: block; overflow: visible; }

/* TABLES */
table.vg-table { width: 100%; border-collapse: collapse; font-size: 13px; }
table.vg-table th {
  text-align: left; padding: 10px; color: var(--text-dim); font-size: 11px;
  font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; border-bottom: 1px solid var(--border);
}
table.vg-table td { padding: 10px; border-bottom: 1px solid var(--border); vertical-align: middle; }
table.vg-table tr:hover td { background: var(--bg-elev); }
table.vg-table tr:last-child td { border-bottom: none; }

/* VFS EXPLORER 4.0 */
.vfs-layout { display: grid; grid-template-columns: 220px 1fr 290px; gap: 14px; align-items: start; }
@media (max-width: 1180px) { .vfs-layout { grid-template-columns: 1fr 280px; } .vfs-tree-pane { display: none; } }
@media (max-width: 820px) { .vfs-layout { grid-template-columns: 1fr; } .vfs-insp-pane { display: none; } }
.vfs-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(165px, 1fr)); gap: 11px; }
.vfs-item-card {
  background: var(--bg-elev); border: 1px solid var(--border); border-radius: 13px; padding: 13px;
  cursor: pointer; transition: 0.14s; display: flex; flex-direction: column; gap: 8px; position: relative;
}
.vfs-item-card:hover { border-color: var(--accent); transform: translateY(-2px); background: var(--bg-elev-hover); }
.vfs-item-card.selected { border-color: var(--accent); background: var(--accent-soft); }
.vfs-dropzone {
  border: 2px dashed var(--border-strong); border-radius: 13px; padding: 16px;
  text-align: center; color: var(--text-muted); font-size: 12.5px; margin-bottom: 14px; transition: 0.15s;
}
.vfs-dropzone.over { border-color: var(--accent); background: var(--accent-soft); color: var(--text); }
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
  background: #020409; color: #34d399; border: 1px solid var(--border-strong);
  border-radius: 14px; padding: 16px; height: 410px; overflow-y: auto;
  font-family: 'JetBrains Mono', monospace; font-size: 12.5px; white-space: pre-wrap; line-height: 1.5;
}

/* MODALS, CONTEXT MENU, OMNIBAR, TOASTS */
.vg-modal-bg {
  position: fixed; inset: 0; background: rgba(2, 5, 14, 0.76); backdrop-filter: blur(8px);
  display: none; align-items: center; justify-content: center; z-index: 9999; padding: 16px;
}
.vg-modal {
  width: 100%; max-width: 490px; background: var(--bg-sidebar); border: 1px solid var(--border-strong);
  border-radius: 18px; padding: 22px; box-shadow: var(--shadow-lg);
}
.vg-ctx {
  position: fixed; display: none; min-width: 190px; background: var(--bg-sidebar);
  border: 1px solid var(--border-strong); border-radius: 12px; padding: 6px;
  box-shadow: var(--shadow-lg); z-index: 9998;
}
.vg-ctx-btn {
  display: flex; align-items: center; gap: 8px; width: 100%; padding: 8px 11px;
  border: none; background: transparent; color: var(--text); font-size: 12.5px;
  font-weight: 500; border-radius: 7px; cursor: pointer; text-align: left; font-family: inherit;
}
.vg-ctx-btn:hover { background: var(--accent-soft); color: var(--accent); }
.vg-ctx-btn.danger:hover { background: var(--danger-soft); color: var(--danger); }

.vg-omni-bg {
  position: fixed; inset: 0; background: rgba(2, 5, 14, 0.78); backdrop-filter: blur(12px);
  display: none; align-items: flex-start; justify-content: center; padding-top: 11vh; z-index: 10000;
}
.vg-omni-box {
  width: 94%; max-width: 640px; background: var(--bg-sidebar); border: 1px solid var(--accent-glow);
  border-radius: 18px; box-shadow: var(--shadow-lg); overflow: hidden;
}
.vg-omni-inp {
  width: 100%; padding: 16px 20px; border: none; border-bottom: 1px solid var(--border);
  background: transparent; color: var(--text); font-size: 15.5px; outline: none; font-family: inherit;
}
.vg-omni-list { max-height: 380px; overflow-y: auto; padding: 8px; }
.vg-omni-row {
  display: flex; align-items: center; justify-content: space-between; padding: 10px 13px;
  border-radius: 10px; cursor: pointer; transition: 0.12s;
}
.vg-omni-row:hover, .vg-omni-row.sel { background: var(--accent-soft); }

.vg-toast-stack { position: fixed; bottom: 20px; right: 20px; display: flex; flex-direction: column; gap: 8px; z-index: 10005; }
.vg-toast {
  padding: 11px 16px; border-radius: 11px; background: var(--bg-sidebar);
  border: 1px solid var(--border-strong); box-shadow: var(--shadow-lg);
  font-size: 13px; font-weight: 600; animation: vgViewIn 0.15s ease-out;
}
"""


def register_ultra_ui_styles(app, ctx: Dict[str, Any]) -> None:
    return None
