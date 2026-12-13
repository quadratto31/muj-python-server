# Kompletní Liquid Glass Design System pro VaultGrid Horizon Pro VR OS

VR_PRO_CSS = r"""
  :root {
    --vg-accent: #38bdf8;
    --vg-accent-2: #6366f1;
    --vg-ok: #10b981;
    --vg-warn: #f59e0b;
    --vg-err: #ef4444;
    --vg-glass: rgba(14, 21, 38, 0.62);
    --vg-glass-hi: rgba(24, 36, 64, 0.78);
    --vg-rim: rgba(255, 255, 255, 0.24);
    --vg-text: #f8fafc;
    --vg-muted: #94a3b8;
  }
  * { box-sizing: border-box; }
  html, body {
    margin: 0; width: 100%; height: 100%; overflow: hidden;
    background: #02050c; color: var(--vg-text);
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, "SF Pro Display", sans-serif;
    -webkit-font-smoothing: antialiased;
  }
  body.is-dragging iframe { pointer-events: none !important; }
  body.is-dragging * { cursor: grabbing !important; }

  #gl-layer { position: fixed; inset: 0; z-index: 1; pointer-events: none; }
  #css-layer-l { position: fixed; top: 0; left: 0; width: 100vw; height: 100vh; z-index: 2; pointer-events: none; }
  #css-layer-r { position: fixed; top: 0; left: 50vw; width: 50vw; height: 100vh; z-index: 2; pointer-events: none; display: none; }
  #vr-divider {
    display: none; position: fixed; top: 0; bottom: 0; left: 50%; width: 2px;
    background: linear-gradient(180deg, transparent, rgba(56,189,248,0.7), transparent);
    z-index: 50; pointer-events: none;
  }

  /* HORNÍ KOMPAKTNÍ LIŠTA */
  #hud {
    position: fixed; top: 10px; left: 50%; transform: translateX(-50%); z-index: 250;
    display: flex; gap: 6px; flex-wrap: wrap; justify-content: center; align-items: center;
    background: rgba(10, 16, 30, 0.76); backdrop-filter: blur(26px) saturate(190%);
    -webkit-backdrop-filter: blur(26px) saturate(190%);
    border: 1px solid rgba(255,255,255,0.2); border-radius: 99px; padding: 6px 12px;
    box-shadow: 0 14px 36px rgba(0,0,0,0.55); transition: opacity 0.25s; max-width: 96vw;
  }
  .hbtn {
    padding: 6px 11px; border-radius: 99px; border: 1px solid rgba(255,255,255,0.14);
    background: rgba(255,255,255,0.08); color: #f8fafc; font-size: 11.5px; font-weight: 600;
    cursor: pointer; text-decoration: none; white-space: nowrap; transition: 0.14s;
  }
  .hbtn:hover { background: rgba(255,255,255,0.2); border-color: rgba(255,255,255,0.35); }
  .hbtn.on { background: var(--vg-accent); color: #040711; border-color: var(--vg-accent); }

  /* APPLE VISION PRO LIQUID GLASS 3D OKNA */
  .vg-win {
    width: 820px; height: 550px; pointer-events: auto;
    display: flex; flex-direction: column;
    background: var(--vg-glass);
    backdrop-filter: blur(36px) saturate(195%);
    -webkit-backdrop-filter: blur(36px) saturate(195%);
    border: 1.5px solid var(--vg-rim);
    border-radius: 28px;
    box-shadow: 0 32px 80px rgba(0,0,0,0.68), inset 0 1px 0 rgba(255,255,255,0.38);
    overflow: hidden; color: var(--vg-text);
    transition: box-shadow 0.2s ease, border-color 0.2s ease;
  }
  .vg-win.active-win {
    border-color: rgba(56, 189, 248, 0.72);
    box-shadow: 0 36px 90px rgba(0,0,0,0.75), 0 0 36px rgba(56,189,248,0.22), inset 0 1px 0 rgba(255,255,255,0.45);
  }
  .vg-win.dock-win {
    width: 1020px; height: 96px; border-radius: 99px;
    flex-direction: row; align-items: center; justify-content: space-around; padding: 0 18px;
  }
  .vg-win.oobe-win { width: 760px; height: 560px; }
  .vg-win.kb-win { width: 840px; height: 340px; border-radius: 24px; }

  .vg-whead {
    height: 48px; padding: 0 16px; display: flex; align-items: center; justify-content: space-between;
    background: rgba(255,255,255,0.06); border-bottom: 1px solid rgba(255,255,255,0.12);
    flex-shrink: 0; cursor: grab;
  }
  .vg-whead:active { cursor: grabbing; }
  .vg-wtitle { font-weight: 700; font-size: 14px; display: flex; align-items: center; gap: 8px; }
  .vg-wctrls { display: flex; gap: 5px; align-items: center; }
  .wbtn {
    padding: 5px 9px; border-radius: 9px; border: 1px solid rgba(255,255,255,0.16);
    background: rgba(255,255,255,0.09); color: #fff; font-size: 11.5px; font-weight: 600; cursor: pointer;
    transition: 0.12s;
  }
  .wbtn:hover, .wbtn.vg-hover { background: var(--vg-accent); color: #040711; border-color: var(--vg-accent); }
  .wbtn.on { background: var(--vg-ok); color: #040711; border-color: var(--vg-ok); }
  .wbtn.red:hover { background: var(--vg-err); color: #fff; border-color: var(--vg-err); }

  .vg-wbody { flex: 1; padding: 16px 18px; overflow-y: auto; font-size: 13.5px; position: relative; }
  .vg-wbody::-webkit-scrollbar { width: 6px; }
  .vg-wbody::-webkit-scrollbar-thumb { background: rgba(56,189,248,0.45); border-radius: 99px; }

  .vg-grab-bar {
    height: 24px; display: flex; align-items: center; justify-content: center; gap: 10px;
    cursor: grab; flex-shrink: 0; background: rgba(255,255,255,0.02);
  }
  .vg-grab-pill {
    width: 150px; height: 5px; border-radius: 99px; background: rgba(255,255,255,0.45);
    transition: width 0.15s, background 0.15s;
  }
  .vg-grab-bar:hover .vg-grab-pill { width: 210px; background: var(--vg-accent); }

  /* UI PRVKY UVNITŘ LIQUID GLASS OKEN */
  .g-btn {
    display: inline-flex; align-items: center; justify-content: center; gap: 6px;
    padding: 10px 15px; border-radius: 13px; border: 1px solid rgba(255,255,255,0.18);
    background: rgba(255,255,255,0.10); color: #fff; font-size: 13px; font-weight: 600;
    cursor: pointer; text-decoration: none; transition: 0.14s;
  }
  .g-btn:hover, .g-btn.vg-hover { background: rgba(56,189,248,0.3); border-color: var(--vg-accent); transform: scale(1.02); }
  .g-btn.pri { background: linear-gradient(135deg, var(--vg-accent), var(--vg-accent-2)); border: none; color: #fff; }
  .g-btn.ok { background: rgba(16,185,129,0.24); border-color: rgba(16,185,129,0.55); color: #6ee7b7; }
  .g-btn.err { background: rgba(239,68,68,0.22); border-color: rgba(239,68,68,0.5); color: #fca5a5; }
  .g-btn.sm { padding: 6px 11px; font-size: 12px; border-radius: 9px; }

  .g-inp, .g-sel {
    width: 100%; padding: 10px 13px; border-radius: 12px;
    border: 1px solid rgba(255,255,255,0.22); background: rgba(4, 7, 17, 0.58);
    color: #fff; font-size: 13.5px; outline: none;
  }
  .g-inp:focus { border-color: var(--vg-accent); }
  .g-grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
  .g-grid3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
  .g-grid4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; }

  .g-card {
    padding: 13px; border-radius: 16px; background: rgba(255,255,255,0.065);
    border: 1px solid rgba(255,255,255,0.14); cursor: pointer; transition: 0.14s;
  }
  .g-card:hover, .g-card.vg-hover { border-color: var(--vg-accent); background: rgba(56,189,248,0.18); transform: translateY(-2px); }

  .g-pill {
    display: inline-flex; align-items: center; gap: 5px; padding: 3px 9px; border-radius: 99px;
    font-size: 11px; font-weight: 700; background: rgba(56,189,248,0.16); color: var(--vg-accent);
    border: 1px solid rgba(56,189,248,0.35);
  }
  .mono { font-family: 'JetBrains Mono', ui-monospace, Consolas, monospace; }

  /* SPODNÍ SPATIAL DOCK */
  .dock-ic {
    width: 66px; height: 64px; border-radius: 18px; display: flex; flex-direction: column;
    align-items: center; justify-content: center; gap: 3px; cursor: pointer;
    background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.16);
    font-size: 22px; transition: 0.15s; color: #fff; position: relative;
  }
  .dock-ic span { font-size: 10px; font-weight: 600; }
  .dock-ic:hover, .dock-ic.vg-hover { transform: translateY(-6px) scale(1.1); background: rgba(56,189,248,0.3); border-color: var(--vg-accent); }
  .dock-dot { position: absolute; bottom: 3px; width: 6px; height: 6px; border-radius: 50%; background: var(--vg-accent); display: none; }
  .dock-ic.open .dock-dot { display: block; }

  /* 3D KLÁVESNICE */
  .kb-row { display: flex; gap: 6px; justify-content: center; margin-bottom: 6px; }
  .kb-key {
    min-width: 54px; height: 46px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.18);
    background: rgba(255,255,255,0.1); color: #fff; font-weight: 700; font-size: 15px; cursor: pointer;
  }
  .kb-key:hover, .kb-key.vg-hover { background: var(--vg-accent); color: #040711; }

  /* VIRTUÁLNÍ LASEROVÝ KURZOR & DWELL RING */
  #vr-pointer {
    position: fixed; width: 24px; height: 24px; border-radius: 50%;
    border: 3px solid var(--vg-accent); background: rgba(56,189,248,0.22);
    box-shadow: 0 0 18px rgba(56,189,248,0.85); pointer-events: none; z-index: 400;
    transform: translate(-50%, -50%); display: none; transition: transform 0.07s, border-color 0.1s;
  }
  #vr-pointer.pinch { border-color: #34d399; background: rgba(52,211,153,0.5); transform: translate(-50%, -50%) scale(0.75); }
  #vr-pointer.dwell { border-color: #f59e0b; box-shadow: 0 0 24px rgba(245,158,11,0.9); }

  #vr-toasts { position: fixed; top: 58px; right: 16px; z-index: 350; display: grid; gap: 8px; pointer-events: none; }
  .vr-toast {
    padding: 10px 15px; border-radius: 14px; background: rgba(10,16,30,0.88);
    backdrop-filter: blur(20px); border: 1px solid rgba(56,189,248,0.45); font-size: 12.5px;
    box-shadow: 0 12px 28px rgba(0,0,0,0.5);
  }
  #status-bar {
    position: fixed; bottom: 10px; left: 50%; transform: translateX(-50%); z-index: 250;
    padding: 5px 14px; border-radius: 99px; background: rgba(10, 16, 30, 0.85);
    border: 1px solid rgba(255,255,255,0.16); font-size: 11.5px; color: var(--vg-muted);
    white-space: nowrap; pointer-events: none;
  }
"""
