# Kompletní sada prostorových aplikací pro VaultGrid Horizon Pro VR OS

VR_APPS_JS = r"""
// ============================================================================
// 5. KOMPLETNÍ APLIKAČNÍ BALÍK (YOUTUBE, WEB, PC, AI KAMERA, SOUBORY, KINO...)
// ============================================================================
let browserHist = {}; // winId -> { stack: [], idx: -1 }
let filesFolderId = null, filesQuery = '', previewImgUrl = '', previewImgName = '';
let activePcId = null, pcScreenSrc = '', pcLoopBusy = false;
let calcExpr = '0', musicIdx = 0;
let vrAppsInstalled = [];
window._lastAiText = window._lastAiText || 'Zapněte Mixed Reality kameru a klikněte na "👁️ Co vidím?" nebo se zeptejte hlasem / klávesnicí!';

function renderWindowContent(winId) {
  const w = WIN_OBJS[winId]; if (!w) return;
  const body = document.getElementById('wbody-' + winId); if (!body) return;
  const app = w.cfg.app;

  if (app === 'home') {
    const onlPcs = PC_LIST.filter(p => p.online).length;
    body.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
        <div>
          <h2 style="margin:0; font-size:20px;">Vítejte, ${esc((CUR_USER||{}).display_name || 'Administrátore')}</h2>
          <div style="font-size:12px; color:#94a3b8;">Uzel: ${esc((BOOT.config||{}).node_id || 'master')} • Soubory: ${(BOOT.files||[]).filter(f=>!f.trashed).length} • Online PC: ${onlPcs}</div>
        </div>
        <span class="g-pill">HORIZON PRO</span>
      </div>
      <div class="g-grid3" style="margin-bottom:14px;">
        <div class="g-card vg-interactive" onclick="spawnOrFocusApp('browser','YouTube & Web')"><strong>🌐 YouTube & Web</strong><div style="font-size:11.5px;color:#94a3b8;">Reálné HD video & weby</div></div>
        <div class="g-card vg-interactive" onclick="spawnOrFocusApp('mypc','Moje PC')"><strong>🖥️ Moje PC</strong><div style="font-size:11.5px;color:#94a3b8;">TeamViewer & WoL</div></div>
        <div class="g-card vg-interactive" onclick="askAiWithCamera()"><strong>👁️ AI Kamera</strong><div style="font-size:11.5px;color:#94a3b8;">AI vidí váš pokoj</div></div>
        <div class="g-card vg-interactive" onclick="spawnOrFocusApp('files','Soubory')"><strong>📁 Soubory VFS</strong><div style="font-size:11.5px;color:#94a3b8;">Dokumenty, fotky, videa</div></div>
        <div class="g-card vg-interactive" onclick="spawnOrFocusApp('cinema','VaultFlix Kino')"><strong>🍿 IMAX Kino</strong><div style="font-size:11.5px;color:#94a3b8;">120" zakřivené plátno</div></div>
        <div class="g-card vg-interactive" onclick="togglePassthroughAsync()"><strong>📷 Passthrough</strong><div style="font-size:11.5px;color:#94a3b8;">Smíšená realita</div></div>
      </div>
      <div style="display:flex; gap:8px; flex-wrap:wrap; margin-bottom:10px;">
        <button class="g-btn pri vg-interactive" onclick="applyPreset('triad')">Rozložení: Kokpit (3 okna)</button>
        <button class="g-btn vg-interactive" onclick="applyPreset('work')">Rozložení: Pracovní Stůl</button>
        <button class="g-btn vg-interactive" onclick="applyPreset('imax')">Rozložení: 120" Kino</button>
        <button class="g-btn vg-interactive" onclick="openOobeWizard()">✨ Průvodce nastavením</button>
      </div>
      <div style="font-size:12px; color:#94a3b8;">💡 Tip: Chytnete-li spodní bílou lištu okna, můžete ho volně přesunout kamkoliv do 360° prostoru.</div>`;
  } else if (app === 'browser') {
    body.innerHTML = `
      <div style="display:flex; gap:6px; margin-bottom:8px;">
        <button class="g-btn sm vg-interactive" onclick="browserHistNav('${winId}', -1)">◀</button>
        <button class="g-btn sm vg-interactive" onclick="browserHistNav('${winId}', 1)">▶</button>
        <input class="g-inp" id="yt-q-${winId}" placeholder="Hledat na YouTube NEBO https:// adresa..." onkeydown="if(event.key==='Enter') runBrowserGo('${winId}')">
        <button class="g-btn sm vg-interactive" onclick="open3DKeyboard(document.getElementById('yt-q-${winId}').value, v=>{ document.getElementById('yt-q-${winId}').value=v; runBrowserGo('${winId}'); })">⌨️</button>
        <button class="g-btn sm pri vg-interactive" onclick="runBrowserGo('${winId}')">Jít</button>
      </div>
      <div style="display:flex; gap:6px; flex-wrap:wrap; margin-bottom:10px;">
        <button class="g-btn sm vg-interactive" onclick="searchYt('${winId}','4K HDR relaxing earth space')">🎬 YouTube 4K</button>
        <button class="g-btn sm vg-interactive" onclick="searchYt('${winId}','lofi beats study')">🎵 Lo-Fi</button>
        <button class="g-btn sm vg-interactive" onclick="searchYt('${winId}','české novinky technologie')">🇨🇿 Tech CZ</button>
        <button class="g-btn sm vg-interactive" onclick="openWebInWin('${winId}','https://cs.wikipedia.org/wiki/Hlavní_strana')">📖 Wikipedia</button>
        <button class="g-btn sm vg-interactive" onclick="openWebInWin('${winId}','https://ct24.ceskatelevize.cz')">📰 ČT24</button>
      </div>
      <div id="br-stage-${winId}" style="height:345px; overflow-y:auto; border-radius:14px; background:rgba(0,0,0,0.45); border:1px solid rgba(255,255,255,0.12);">
        <div style="padding:20px; color:#94a3b8;">Klikněte na záložku výše nebo zadejte dotaz pro YouTube / webovou URL.</div>
      </div>`;
  } else if (app === 'mypc') {
    if (!activePcId && PC_LIST.length) { const o = PC_LIST.find(x => x.online); if (o) activePcId = o.agent_id; }
    body.innerHTML = activePcId ? `
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:6px; margin-bottom:8px;">
        <strong style="font-size:13px;">💻 ${esc(activePcId)}</strong>
        <div style="display:flex; gap:5px; flex-wrap:wrap;">
          <button class="g-btn sm vg-interactive" onclick="pcInput('${activePcId}','key_combo',{combo:'win'})">🪟 Win</button>
          <button class="g-btn sm vg-interactive" onclick="pcInput('${activePcId}','key_combo',{combo:'alt+tab'})">Alt+Tab</button>
          <button class="g-btn sm vg-interactive" onclick="pcInput('${activePcId}','key_combo',{combo:'enter'})">Enter</button>
          <button class="g-btn sm vg-interactive" onclick="open3DKeyboard('', txt=>pcInput('${activePcId}','key_text',{text:txt}))">⌨️ Psát na PC</button>
          <button class="g-btn sm pri vg-interactive" onclick="nudgeWin('${winId}',-0.6,0.45)">🎬 120" IMAX</button>
          <button class="g-btn sm err vg-interactive" onclick="activePcId=null; renderWindowContent('${winId}')">Odpojit</button>
        </div>
      </div>
      <img id="pc-img-${winId}" src="${pcScreenSrc}" style="width:100%; height:365px; object-fit:contain; background:#000; border-radius:12px; cursor:crosshair;" onclick="pcScreenClick(event,'${activePcId}')" oncontextmenu="event.preventDefault(); pcScreenClick(event,'${activePcId}','right')">
    ` : `
      <h3 style="margin-top:0;">Připojené Windows Počítače</h3>
      ${PC_LIST.map(p => `<div class="g-card vg-interactive" style="margin-bottom:8px; display:flex; justify-content:space-between; align-items:center;">
        <div><strong>${p.online ? '🟢' : '🔴'} ${esc(p.pc_name)}</strong><div style="font-size:11.5px;color:#94a3b8;">MAC: ${esc(p.mac||'-')} • IP: ${esc(p.local_ip||'-')}</div></div>
        ${p.online ? `<button class="g-btn sm pri vg-interactive" onclick="activePcId='${esc(p.agent_id)}'; renderWindowContent('${winId}')">Ovládat PC</button>` : `<button class="g-btn sm ok vg-interactive" onclick="wakePc('${esc(p.agent_id)}')">⚡ Zapnout WoL</button>`}
      </div>`).join('') || '<p style="color:#94a3b8;">Žádné PC není připojené. Spusťte na Windows VaultGrid-Setup.exe.</p>'}`;
  } else if (app === 'files') {
    if (previewImgUrl) {
      body.innerHTML = `
        <div style="display:flex; justify-content:space-between; margin-bottom:8px;">
          <strong>🖼️ ${esc(previewImgName)}</strong>
          <button class="g-btn sm err vg-interactive" onclick="previewImgUrl=''; renderWindowContent('${winId}')">⬅️ Zpět ke souborům</button>
        </div>
        <img src="${previewImgUrl}" style="width:100%; height:380px; object-fit:contain; border-radius:12px; background:#000;">`;
    } else {
      const items = (BOOT.files || []).filter(f => !f.trashed && (f.parent_id || null) === filesFolderId && (!filesQuery || f.name.toLowerCase().includes(filesQuery.toLowerCase())));
      body.innerHTML = `
        <div style="display:flex; gap:6px; margin-bottom:10px; align-items:center;">
          <button class="g-btn sm vg-interactive" onclick="filesGoUp('${winId}')">⬆️ Zpět</button>
          <input class="g-inp" id="fl-q-${winId}" value="${esc(filesQuery)}" placeholder="Hledat soubory..." oninput="filesQuery=this.value; renderWindowContent('${winId}')">
          <button class="g-btn sm vg-interactive" onclick="open3DKeyboard(filesQuery, v=>{ filesQuery=v; renderWindowContent('${winId}'); })">⌨️</button>
        </div>
        <div class="g-grid2">${items.slice(0, 24).map(f => {
          const isDir = f.type === 'folder', isVid = /\.(mp4|webm|mov|mkv)$/i.test(f.name), isImg = /\.(png|jpg|jpeg|webp|gif)$/i.test(f.name), isAud = /\.(mp3|wav|flac|ogg|m4a)$/i.test(f.name);
          const ic = isDir ? '📁 ' : (isVid ? '🎬 ' : (isImg ? '🖼️ ' : (isAud ? '🎵 ' : '📄 ')));
          return `<div class="g-card vg-interactive" onclick="openVrFile('${winId}','${esc(f.id)}')">
            <div style="font-weight:600; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${ic}${esc(f.name)}</div>
            <div style="font-size:11px; color:#94a3b8; margin-top:3px;">${isDir ? 'Složka' : fmtBytes(f.size_bytes)}</div>
          </div>`;
        }).join('') || '<p style="color:#94a3b8;">Složka je prázdná.</p>'}</div>`;
    }
  } else if (app === 'cinema') {
    const vids = (BOOT.files || []).filter(f => !f.trashed && /\.(mp4|webm|mov|mkv)$/i.test(f.name));
    body.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
        <strong>🍿 VaultFlix IMAX Kino</strong>
        <button class="g-btn sm pri vg-interactive" onclick="nudgeWin('${winId}', -0.5, 0.5)">Zvětšit na 120" IMAX</button>
      </div>
      <div id="cin-stage-${winId}" style="margin-bottom:10px;"></div>
      <div class="g-grid2">${vids.map(v => `
        <div class="g-card vg-interactive" onclick="playCinemaInWin('${winId}','/api/files/raw/${esc(v.id)}','${esc(v.name)}')">
          <strong>🎬 ${esc(v.name)}</strong><div style="font-size:11px;color:#94a3b8;">${fmtBytes(v.size_bytes)}</div>
        </div>`).join('') || '<p style="color:#94a3b8;">Nahrajte .mp4/.webm video do VFS nebo použijte YouTube v Prohlížeči.</p>'}</div>`;
  } else if (app === 'ai') {
    body.innerHTML = `
      <div style="display:flex; gap:8px; flex-wrap:wrap; margin-bottom:10px;">
        <button class="g-btn ok vg-interactive" onclick="askAiWithCamera()">👁️ Co vidím přes kameru?</button>
        <button class="g-btn pri vg-interactive" onclick="startVrVoice()">🎤 Mluvit česky</button>
        <button class="g-btn vg-interactive" onclick="if(window.speechSynthesis) window.speechSynthesis.cancel()">⏹️ Ztišit</button>
      </div>
      <div style="display:flex; gap:8px; margin-bottom:10px;">
        <input class="g-inp" id="ai-in-${winId}" placeholder="Zeptejte se VaultAI..." onkeydown="if(event.key==='Enter') askAiWithCamera(this.value)">
        <button class="g-btn sm vg-interactive" onclick="open3DKeyboard('', v=>askAiWithCamera(v))">⌨️</button>
        <button class="g-btn pri vg-interactive" onclick="askAiWithCamera(document.getElementById('ai-in-${winId}').value)">Odeslat</button>
      </div>
      <div id="vr-ai-out" style="padding:14px; border-radius:14px; background:rgba(0,0,0,0.45); border:1px solid rgba(56,189,248,0.3); white-space:pre-wrap; line-height:1.6; min-height:230px;">${esc(window._lastAiText)}</div>`;
  } else if (app === 'notes') {
    body.innerHTML = `
      <div style="display:flex; gap:8px; margin-bottom:10px;">
        <input class="g-inp" id="nt-in-${winId}" placeholder="Nová poznámka do VaultDocs..." onkeydown="if(event.key==='Enter') saveVrNote('${winId}', this.value)">
        <button class="g-btn sm vg-interactive" onclick="open3DKeyboard('', v=>saveVrNote('${winId}', v))">⌨️</button>
        <button class="g-btn pri vg-interactive" onclick="saveVrNote('${winId}', document.getElementById('nt-in-${winId}').value)">Uložit</button>
      </div>
      <div style="display:grid; gap:8px;">${(BOOT.docs_notes||[]).slice(0,8).map(d => `
        <div class="g-card"><strong style="color:#38bdf8;">${esc(d.title)}</strong><div style="font-size:12px;color:#cbd5e1;margin-top:4px;white-space:pre-wrap;">${esc((d.content||'').slice(0,200))}</div></div>
      `).join('')}</div>`;
  } else if (app === 'music') {
    const tracks = (BOOT.files || []).filter(f => !f.trashed && /\.(mp3|wav|flac|ogg|m4a)$/i.test(f.name));
    body.innerHTML = `
      <div style="display:flex; gap:8px; align-items:center; margin-bottom:12px;">
        <button class="g-btn pri vg-interactive" onclick="if(audioEl.src){audioEl.paused?audioEl.play():audioEl.pause();}else if(${tracks.length}){audioEl.src='/api/files/raw/${tracks[0]?esc(tracks[0].id):''}';audioEl.play();} renderWindowContent('${winId}')">${audioEl.paused?'▶️ Přehrát':'⏸️ Pauza'}</button>
        <button class="g-btn vg-interactive" onclick="if(${tracks.length}){musicIdx=(musicIdx+1)%${Math.max(1,tracks.length)}; audioEl.src='/api/files/raw/'+encodeURIComponent('${tracks.map(t=>t.id).join(',')}'.split(',')[musicIdx]); audioEl.play();}">⏭️ Další</button>
        <input type="range" min="0" max="100" value="${Math.round(audioEl.volume*100)}" style="width:140px;" oninput="audioEl.volume=this.value/100">
      </div>
      ${tracks.map((t, i) => `<div class="g-card vg-interactive" style="margin-bottom:6px;" onclick="musicIdx=${i}; audioEl.src='/api/files/raw/${esc(t.id)}'; audioEl.play(); renderWindowContent('${winId}')">🎵 ${esc(t.name)}</div>`).join('') || '<p style="color:#94a3b8;">Žádné hudební soubory v cloudu.</p>'}`;
  } else if (app === 'calc') {
    const keys = [['7','8','9','/'], ['4','5','6','*'], ['1','2','3','-'], ['C','0','=','+']];
    body.innerHTML = `
      <div class="mono" id="calc-disp-${winId}" style="padding:16px;border-radius:14px;background:rgba(0,0,0,0.55);border:1px solid #38bdf8;font-size:32px;text-align:right;margin-bottom:12px;color:#38bdf8;">${esc(calcExpr)}</div>
      <div class="g-grid4">${keys.flat().map(k => `<button class="g-btn ${k==='='?'ok':(k==='C'?'err':'')} vg-interactive" style="height:64px;font-size:20px;" onclick="calcPress('${winId}','${k}')">${k}</button>`).join('')}</div>`;
  } else if (app === 'apps') {
    const catalog = [
      {id:'pihole', name:'🛡️ Pi-hole AdBlock', desc:'Blokování reklam v domácí síti'},
      {id:'qbittorrent', name:'⚡ qBittorrent Cloud', desc:'Stahování filmů do cloudu'},
      {id:'homeassistant', name:'🏠 Home Assistant', desc:'Ovládání chytré domácnosti'},
      {id:'minecraft', name:'⛏️ Minecraft Server', desc:'Vlastní herní server'},
      {id:'ollama', name:'🧠 Ollama GPU AI', desc:'Lokální Llama 3 / DeepSeek'}
    ];
    body.innerHTML = `<div style="display:grid;gap:8px;">${catalog.map(a => {
      const on = vrAppsInstalled.includes(a.id);
      return `<div class="g-card vg-interactive" style="display:flex;justify-content:space-between;align-items:center;" onclick="toggleVrApp('${winId}','${a.id}')">
        <div><strong>${a.name}</strong><div style="font-size:12px;color:#94a3b8;">${a.desc}</div></div>
        <span class="g-btn sm ${on?'ok':'pri'}">${on?'✅ Spuštěno':'Spustit'}</span>
      </div>`;
    }).join('')}</div>`;
  } else if (app === 'settings') {
    body.innerHTML = `
      <div class="g-grid2" style="margin-bottom:10px;">
        <div><label style="font-size:12px;color:#94a3b8;">Prostředí / Realita</label>
          <select class="g-sel" onchange="updateVrSetting('env', this.value, false)">
            <option value="alpine" ${VR.env==='alpine'?'selected':''}>🏔️ Alpské Jezero (Vision Pro)</option>
            <option value="passthrough" ${VR.env==='passthrough'?'selected':''}>📷 Mixed Reality (Kamera)</option>
            <option value="space" ${VR.env==='space'?'selected':''}>🛸 Vesmírná Stanice</option>
            <option value="cyber" ${VR.env==='cyber'?'selected':''}>🌃 Cyberpunk Město</option>
            <option value="cinema" ${VR.env==='cinema'?'selected':''}>🎥 Tmavý IMAX Sál</option>
            <option value="oled" ${VR.env==='oled'?'selected':''}>⚫ Černé OLED (Max FPS)</option>
          </select>
        </div>
        <div><label style="font-size:12px;color:#94a3b8;">Kamera pro ruce</label>
          <select class="g-sel" onchange="updateVrSetting('hand_cam', this.value, false); startCameraStream(this.value);">
            <option value="environment" ${VR.hand_cam==='environment'?'selected':''}>Zadní kamera (do VR brýlí)</option>
            <option value="user" ${VR.hand_cam==='user'?'selected':''}>Přední kamera (notebook/stůl)</option>
          </select>
        </div>
      </div>
      <label style="font-size:12.5px;">Rozteč očí (IPD): <strong id="lbl-ipd">${Math.round((VR.ipd||0.064)*1000)} mm</strong></label>
      <input type="range" min="54" max="76" value="${Math.round((VR.ipd||0.064)*1000)}" style="width:100%;margin-bottom:8px;" oninput="document.getElementById('lbl-ipd').textContent=this.value+' mm'; updateVrSetting('ipd', this.value/1000, false)">
      <label style="font-size:12.5px;">Zorné pole (FOV): <strong id="lbl-fov">${VR.fov||78}°</strong></label>
      <input type="range" min="60" max="110" value="${VR.fov||78}" style="width:100%;margin-bottom:8px;" oninput="document.getElementById('lbl-fov').textContent=this.value+'°'; updateVrSetting('fov', Number(this.value), false)">
      <label style="font-size:12.5px;">Kvalita & Akcelerace: <strong id="lbl-pr">${VR.pixel_ratio||1.5}x</strong></label>
      <input type="range" min="75" max="200" step="25" value="${Math.round((VR.pixel_ratio||1.5)*100)}" style="width:100%;margin-bottom:12px;" oninput="document.getElementById('lbl-pr').textContent=(this.value/100)+'x'; updateVrSetting('pixel_ratio', this.value/100, false)">
      <div style="display:flex; gap:8px; flex-wrap:wrap;">
        <button class="g-btn ${VR.hand_tracking?'ok':''} vg-interactive" onclick="toggleHandTracking(); renderWindowContent('${winId}')">🖐️ Ruce: ${VR.hand_tracking?'ZAP':'VYP'}</button>
        <button class="g-btn ${VR.dwell?'ok':''} vg-interactive" onclick="updateVrSetting('dwell', !VR.dwell, true)">👁️ Dwell-Click: ${VR.dwell?'ZAP':'VYP'}</button>
        <button class="g-btn ${VGSound.enabled?'ok':''} vg-interactive" onclick="VGSound.enabled=!VGSound.enabled; renderWindowContent('${winId}')">🔊 Zvuky: ${VGSound.enabled?'ZAP':'VYP'}</button>
        <button class="g-btn pri vg-interactive" onclick="toggleStereo()">👓 VR Split-Screen</button>
        <button class="g-btn vg-interactive" onclick="applyPreset('triad')">🔄 Reset oken</button>
      </div>`;
  }
  if (stereoMode) syncStereoMirrors();
}

// --- POMOCNÉ FUNKCE PRO APLIKACE ---
function runBrowserGo(winId) {
  const val = document.getElementById('yt-q-' + winId).value.trim();
  if (!val) return;
  if (val.startsWith('http://') || val.startsWith('https://')) openWebInWin(winId, val);
  else searchYt(winId, val);
}
async function searchYt(winId, q) {
  const st = document.getElementById('br-stage-' + winId); if (!st) return;
  st.innerHTML = '<div style="padding:20px;color:#38bdf8;">Hledám na YouTube...</div>';
  const d = await (await fetch('/api/vr/yt-search?q=' + encodeURIComponent(q))).json();
  st.innerHTML = `<div class="g-grid2" style="padding:10px;">${(d.videos||[]).map(v => `
    <div class="g-card vg-interactive" onclick="playYtInWin('${winId}','${esc(v.embed_url)}')">
      <img src="${esc(v.thumb)}" style="width:100%;height:110px;object-fit:cover;border-radius:10px;margin-bottom:6px;">
      <div style="font-weight:700;font-size:12.5px;line-height:1.3;">${esc(v.title)}</div>
      <div style="font-size:11px;color:#94a3b8;margin-top:3px;">${esc(v.channel)} ${esc(v.duration)}</div>
    </div>`).join('') || '<div style="padding:20px;">Nic nenalezeno.</div>'}</div>`;
}
function playYtInWin(winId, embedUrl) {
  VGSound.click();
  document.getElementById('br-stage-' + winId).innerHTML = `<iframe src="${embedUrl}" style="width:100%;height:100%;border:none;border-radius:12px;" allow="autoplay; encrypted-media; fullscreen" allowfullscreen></iframe>`;
}
function openWebInWin(winId, url) {
  VGSound.click();
  const h = browserHist[winId] || (browserHist[winId] = { stack: [], idx: -1 });
  if (h.stack[h.idx] !== url) { h.stack = h.stack.slice(0, h.idx + 1); h.stack.push(url); h.idx = h.stack.length - 1; }
  const inp = document.getElementById('yt-q-' + winId); if (inp) inp.value = url;
  const st = document.getElementById('br-stage-' + winId);
  if (st) st.innerHTML = `<iframe src="/api/vr/web-frame?url=${encodeURIComponent(url)}" style="width:100%;height:100%;border:none;border-radius:12px;"></iframe>`;
}
function browserHistNav(winId, dir) {
  const h = browserHist[winId]; if (!h) return;
  const ni = h.idx + dir;
  if (ni >= 0 && ni < h.stack.length) { h.idx = ni; openWebInWin(winId, h.stack[ni]); }
}
window.addEventListener('message', (e) => {
  if (e.data && e.data.type === 'vg_vr_nav' && e.data.url) {
    const bw = Object.values(WIN_OBJS).find(w => w.cfg.app === 'browser' && !w.cfg.minimized);
    if (bw) openWebInWin(bw.cfg.id, e.data.url);
  }
});

function playCinemaInWin(winId, url, name) {
  const st = document.getElementById('cin-stage-' + winId);
  if (st) st.innerHTML = `<video src="${url}" controls autoplay style="width:100%;max-height:280px;border-radius:12px;background:#000;"></video>`;
}
function filesGoUp(winId) {
  const cur = (BOOT.files || []).find(x => x.id === filesFolderId);
  filesFolderId = cur ? (cur.parent_id || null) : null;
  renderWindowContent(winId);
}
function openVrFile(winId, fid) {
  const f = (BOOT.files || []).find(x => x.id === fid); if (!f) return;
  if (f.type === 'folder') { filesFolderId = f.id; renderWindowContent(winId); }
  else if (/\.(png|jpg|jpeg|webp|gif)$/i.test(f.name)) { previewImgUrl = '/api/files/raw/' + encodeURIComponent(fid); previewImgName = f.name; renderWindowContent(winId); }
  else if (/\.(mp4|webm|mov|mkv)$/i.test(f.name)) { spawnOrFocusApp('cinema', 'VaultFlix Kino'); setTimeout(() => { const cw = Object.values(WIN_OBJS).find(x=>x.cfg.app==='cinema'); if (cw) playCinemaInWin(cw.cfg.id, '/api/files/raw/' + encodeURIComponent(fid), f.name); }, 100); }
  else if (/\.(mp3|wav|flac|ogg|m4a)$/i.test(f.name)) { playVrAudio('/api/files/raw/' + encodeURIComponent(fid)); vrToast('Přehrávám: ' + f.name); }
  else window.open('/api/files/raw/' + encodeURIComponent(fid), '_blank');
}
function calcPress(winId, k) {
  VGSound.click();
  if (k === 'C') calcExpr = '0';
  else if (k === '=') { try { calcExpr = String(Function('"use strict";return (' + calcExpr + ')')()); } catch { calcExpr = 'Chyba'; } }
  else calcExpr = (calcExpr === '0' || calcExpr === 'Chyba') ? k : calcExpr + k;
  const d = document.getElementById('calc-disp-' + winId); if (d) d.textContent = calcExpr;
}
async function saveVrNote(winId, txt) {
  if (!txt || !txt.trim()) return;
  await fetch('/api/docs/save', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ title: 'VR Poznámka', content: txt.trim() }) });
  vrToast('Poznámka uložena'); await loadSystemData(); renderWindowContent(winId);
}
async function toggleVrApp(winId, aid) {
  const r = await (await fetch('/api/apps/toggle', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ app_id: aid }) })).json();
  vrAppsInstalled = r.installed || []; vrToast(r.message || 'Hotovo'); renderWindowContent(winId);
}
"""
