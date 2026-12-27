(function () {
  const app = document.getElementById('app'), live = document.getElementById('announcer'), lessons = CorneLessons.lessons;
  const defaults = { stop: true, sounds: false, voice: false, keyboard: true, hands: true };
  let state; try { state = JSON.parse(localStorage.getItem('corne-trainer-v1')) || {}; } catch (_) { state = {}; }
  state.settings = Object.assign({}, defaults, state.settings); state.results = state.results || {}; state.history = state.history || []; state.heat = state.heat || {};
  let engine, cleanup = () => {}, audio;
  const hid = navigator.hid;
  const companion = CorneHid.create(hid, (message, busy, connected) => {
    const status = document.getElementById('hid-status'), button = document.getElementById('hid-connect');
    if (status) status.textContent = message;
    if (button) button.disabled = !hid || busy || connected;
  });
  function save() { try { localStorage.setItem('corne-trainer-v1', JSON.stringify(state)); } catch (_) { live.textContent = 'No se pudo guardar el progreso en este navegador.'; } }
  function esc(s) { return String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
  function completed() { return Object.keys(state.results).length; }
  function unlocked(id) { return id === 1 || !!state.results[id-1]; }
  function stars(r, goal) { if (r.accuracy < 90) return 0; return Math.min(5, Math.max(1, 1 + Math.floor(r.wpm / Math.max(goal,1) * 4))); }
  function announce(s) { live.textContent = s; }
  function map() {
    const total = Object.values(state.results).reduce((n,r) => n+r.stars,0);
    app.innerHTML = '<div class="intro"><div><div class="eyebrow">TU CAMINO EN CORNE</div><h1>Escribe con calma.</h1><p class="muted">Un movimiento a la vez. Aprende tu teclado desde la fila central.</p></div><div class="summary"><strong>'+total+'</strong> ✦ &nbsp; · &nbsp; '+completed()+' / '+lessons.length+' lecciones</div></div>' + CorneLessons.units.map((u,i) => '<section class="unit"><div class="unit-head"><span class="unit-number">'+String(i+1).padStart(2,'0')+'</span><h2>'+esc(u[0])+'</h2></div><div class="lesson-grid">'+lessons.filter(l=>l.unit===u[0]).map(l=>{ const result=state.results[l.id], open=unlocked(l.id); return open ? '<a class="lesson-card" href="#lesson='+l.id+'"><span><strong>'+esc(l.title)+'</strong><small>Meta · '+l.goal+' PPM</small></span><span class="stars">'+(result?'★'.repeat(result.stars)+'☆'.repeat(5-result.stars):'→')+'</span></a>' : '<div class="lesson-card locked"><span><strong>'+esc(l.title)+'</strong><small>Completa la anterior</small></span><span aria-label="Bloqueada">🔒</span></div>'; }).join('')+'</div></section>').join('');
  }
  function sound(ok) { if (!state.settings.sounds) return; try { audio = audio || new (window.AudioContext || window.webkitAudioContext)(); const o=audio.createOscillator(), g=audio.createGain(); o.frequency.value=ok?600:220; g.gain.setValueAtTime(.025,audio.currentTime); g.gain.exponentialRampToValueAtTime(.001,audio.currentTime+.08); o.connect(g); g.connect(audio.destination); o.start(); o.stop(audio.currentTime+.08); } catch (_) {} }
  function speak(word) { if (!state.settings.voice || !window.speechSynthesis || !word.trim()) return; const u=new SpeechSynthesisUtterance(word); const voices=speechSynthesis.getVoices(); u.voice=voices.find(v=>v.lang.toLowerCase()==='es-cl')||voices.find(v=>v.lang.toLowerCase().startsWith('es'))||null; u.lang=u.voice?u.voice.lang:'es-CL'; speechSynthesis.speak(u); }
  function lessonScreen(lesson, config) {
    config=config||{}; let step=0, composing=false, suppress=null, replayTimer=null;
    app.innerHTML='<a class="back" href="#map">← Volver al mapa</a><div class="lesson-head"><div><div class="eyebrow">'+esc(lesson.unit)+'</div><h1>'+esc(lesson.title)+'</h1></div><span class="badge">Meta · '+lesson.goal+' PPM</span></div><section class="panel typing-panel"><div id="text" class="typing-text" aria-label="Texto de la lección"></div><textarea id="entry" class="entry" rows="1" aria-label="Escribe aquí" placeholder="Haz clic aquí y comienza a escribir" autocomplete="off" autocapitalize="off" spellcheck="false"></textarea><div class="muted" id="lesson-status">Empieza a escribir cuando quieras.</div>'+(lesson.id && state.results[lesson.id] ? '<button id="last-attempt">Ver último intento</button>' : '')+'</section><section class="panel"><div class="eyebrow" id="layer-title">GUÍA DE TECLAS</div><div id="board" class="board-wrap"></div><div class="guide"><p id="hint"></p><div id="hands" class="hands"></div></div></section>';
    const entry=document.getElementById('entry'), text=document.getElementById('text'), board=document.getElementById('board'), hands=document.getElementById('hands'), hint=document.getElementById('hint');
    const lastAttempt=document.getElementById('last-attempt'); if(lastAttempt) lastAttempt.onclick=()=>{engine.dispose();results(lesson,state.results[lesson.id],config);};
    function draw(e, ok) {
      text.replaceChildren(); e.chars.forEach((c,i)=>{const span=document.createElement('span');span.textContent=c==='\n'?'↵\n':c;span.className=e.marks[i]||(i===e.pos?(ok===false?'current incorrect':'current'):'');text.appendChild(span);});
      const current=e.chars[e.pos]||'', seq=CorneModel.resolve(current); if (!seq || step>=seq.length) step=0;
      board.hidden=!state.settings.keyboard; hands.hidden=!state.settings.hands;
      if (state.settings.keyboard) KeyboardView.render(board,current,step);
      if (state.settings.hands) KeyboardView.hands(hands,current,step);
      hint.textContent=current?KeyboardView.hint(current,step):'¡Terminaste!';
      document.getElementById('layer-title').textContent=seq?'GUÍA · '+CorneModel.layout.layers[seq[step].layer].name.toUpperCase():'GUÍA DE TECLAS';
      document.getElementById('lesson-status').textContent=e.attempts?e.correct+' correctas · '+Math.round(e.correct/e.attempts*100)+'% de precisión':'Empieza a escribir cuando quieras.';
      if (ok === false) announce('Error. '+(state.settings.stop?'Inténtalo de nuevo.':'Continúa.'));
    }
    function finish(r) {
      if (config.record !== false) {
        const result=Object.assign({},r,{stars:stars(r,lesson.goal),date:new Date().toISOString()});
        if (lesson.id) { const prev=state.results[lesson.id]; state.results[lesson.id]=Object.assign({},result,{stars:Math.max(result.stars,prev?prev.stars:0)}); }
        state.history.push({wpm:r.wpm,accuracy:r.accuracy,date:result.date}); state.history=state.history.slice(-100);
        r.events.forEach(ev=>{ const seq=CorneModel.resolve(ev.expected); if (!seq) return; const key=seq[seq.length-1].key; const h=state.heat[key]||(state.heat[key]={total:0,wrong:0}); h.total++; if(!ev.ok)h.wrong++; }); save();
      }
      results(lesson,r,config);
    }
    engine=new TypingEngine(lesson.text,{stop:state.settings.stop,seconds:config.seconds},draw,finish); draw(engine); entry.focus();
    entry.addEventListener('keydown',e=>{ if(e.key==='Dead'){step=1;draw(engine);return;} if(e.isComposing)return; const arrows={ArrowUp:'↑',ArrowDown:'↓',ArrowLeft:'←',ArrowRight:'→'}; if(arrows[e.key]||e.key==='Enter'){e.preventDefault();const c=arrows[e.key]||'\n';engine.key(c);sound(engine.events[engine.events.length-1]?.ok);entry.value='';} });
    entry.addEventListener('compositionstart',()=>{composing=true;});
    entry.addEventListener('compositionend',e=>{composing=false;if(e.data){engine.key(e.data);sound(engine.events[engine.events.length-1]?.ok);suppress=e.data;entry.value='';setTimeout(()=>{suppress=null;},0);}});
    entry.addEventListener('input',e=>{if(composing||e.isComposing)return; const value=e.data || entry.value; entry.value=''; if(!value)return;if(suppress===value){suppress=null;return;} const before=engine.pos; engine.key(value); sound(engine.events[engine.events.length-1]?.ok); if(engine.pos>before && (/[\s.,!?]/.test(value)||engine.done)){const prior=engine.chars.slice(0,engine.pos).join('').trim().split(/\s+/).pop();speak(prior||'');}});
    cleanup=()=>{if(engine)engine.dispose();clearTimeout(replayTimer);};
  }
  function results(lesson,r,config) {
    const s=stars(r,lesson.goal), problems=Object.entries(r.errors).sort((a,b)=>b[1]-a[1]).map(([c,n])=>esc(c===' '?'Espacio':c==='\n'?'Enter':c)+' ('+n+')').join(', ')||'Ninguna';
    app.innerHTML='<a class="back" href="#map">← Volver al mapa</a><div class="intro"><div><div class="eyebrow">LECCIÓN COMPLETADA</div><h1>Buen trabajo.</h1><p class="muted">'+esc(lesson.title)+'</p></div><div class="stars">'+'★'.repeat(s)+'☆'.repeat(5-s)+'</div></div><section class="panel"><div class="stats"><div class="stat"><strong>'+r.wpm+'</strong>PPM</div><div class="stat"><strong>'+r.accuracy+'%</strong>precisión</div><div class="stat"><strong>'+Math.round(r.seconds)+' s</strong>tiempo</div></div><p>Teclas para practicar: '+problems+'</p><div class="controls"><button id="retry">Reintentar</button>'+(lesson.id&&lesson.id<lessons.length?'<a class="button primary" href="#lesson='+(lesson.id+1)+'">Siguiente lección →</a>':'')+'<button id="replay">Reproducir intento</button></div><p id="playback" class="muted" aria-live="polite"></p></section>';
    document.getElementById('retry').onclick=()=>lessonScreen(lesson,config);
    document.getElementById('replay').onclick=()=>{const el=document.getElementById('playback'); el.textContent='Reproduciendo… '; const timers=r.events.map(ev=>setTimeout(()=>{el.textContent+=ev.c==='\n'?'↵':ev.c;},ev.t));cleanup=()=>timers.forEach(clearTimeout);};
    announce('Lección terminada. '+r.wpm+' palabras por minuto, '+r.accuracy+' por ciento de precisión.');
  }
  function dashboard() {
    const total=Object.values(state.results).reduce((n,r)=>n+r.stars,0), dates=[...new Set(state.history.map(h=>h.date.slice(0,10)))].sort().reverse(); let streak=0; const d=new Date(); for(let i=0;i<dates.length;i++){if(d.toISOString().slice(0,10)!==dates[i])break;streak++;d.setDate(d.getDate()-1);}
    const badges=[['Primera lección',completed()>0],['5 estrellas',total>=5],['30 PPM',state.history.some(h=>h.wpm>=30)],['Precisión perfecta',state.history.some(h=>h.accuracy===100)],['Fila central completa',[1,2,3].every(i=>state.results[i])],['Racha de 3 días',streak>=3]];
    const hs=state.history.slice(-20), max=Math.max(30,...hs.map(h=>h.wpm)), points=hs.map((h,i)=>(20+i*560/Math.max(hs.length-1,1))+','+(150-h.wpm/max*130)).join(' ');
    app.innerHTML='<div class="eyebrow">TU RECORRIDO</div><h1>Tu progreso.</h1><p class="muted">Cada práctica cuenta, a tu propio ritmo.</p><div class="stats"><div class="stat"><strong>'+completed()+'</strong>lecciones</div><div class="stat"><strong>'+total+'</strong>estrellas</div><div class="stat"><strong>'+streak+'</strong>días de racha</div></div><section class="panel"><h2>Logros</h2><p>'+badges.map(([n,yes])=>'<span class="badge" style="opacity:'+(yes?1:.35)+'">'+(yes?'✦ ':'○ ')+esc(n)+'</span> ').join('')+'</p><h2>Historial de velocidad</h2><p class="muted">Últimos '+hs.length+' intentos · palabras por minuto</p><svg class="chart" viewBox="0 0 600 170" role="img" aria-label="Historial de velocidad"><line x1="20" y1="150" x2="580" y2="150" stroke="#46505e"/><polyline points="'+points+'"/></svg><h2>Precisión por tecla</h2><p class="muted">Más rojo indica más errores. Pasa el cursor para ver la precisión.</p><div id="heat" class="board-wrap"></div></section>'; KeyboardView.render(document.getElementById('heat'),'',0,state.heat);
  }
  function practice() {
    app.innerHTML='<div class="eyebrow">A TU MANERA</div><h1>Practicar libremente.</h1><p class="muted">Escribe o pega un texto compatible con el layout.</p><section class="panel"><label for="custom">Tu texto</label><textarea id="custom">La práctica tranquila ayuda a encontrar el ritmo.</textarea><div class="controls"><button class="primary" id="free">Practicar texto</button><label>Prueba cronometrada <select id="duration"><option value="30">30 segundos</option><option value="60">60 segundos</option><option value="120">120 segundos</option></select></label><button id="timed">Comenzar prueba</button><button id="placement">Evaluación inicial · 1 minuto</button></div><p id="problem" class="muted" role="alert"></p></section>';
    document.getElementById('free').onclick=()=>{const value=document.getElementById('custom').value.normalize('NFC');const missing=[...new Set(Array.from(value).filter(c=>!CorneModel.resolve(c)))];if(!value||missing.length){document.getElementById('problem').textContent=!value?'Escribe un texto primero.':'Caracteres no disponibles: '+missing.join(' ');return;}lessonScreen({unit:'Práctica libre',title:'Tu texto',text:value,goal:20},{});};
    function timed(seconds,title) { const text=('La mañana está tranquila y tenemos tiempo para aprender. Escribe con calma y mira el camino. ').repeat(30);lessonScreen({unit:'Práctica',title,text,goal:25},{seconds}); }
    document.getElementById('timed').onclick=()=>timed(+document.getElementById('duration').value,'Prueba cronometrada'); document.getElementById('placement').onclick=()=>timed(60,'Evaluación inicial');
  }
  function settings() { const options=[['stop','Detenerse al cometer un error'],['sounds','Sonidos de teclas'],['voice','Leer palabras en voz alta'],['keyboard','Mostrar teclado'],['hands','Mostrar manos']];app.innerHTML='<div class="eyebrow">PREFERENCIAS</div><h1>Ajustes.</h1><section class="panel settings-list">'+options.map(([id,name])=>'<label><input type="checkbox" data-setting="'+id+'" '+(state.settings[id]?'checked':'')+'>'+name+'</label>').join('')+'<div class="controls"><button id="reset">Restablecer progreso</button></div></section>';app.querySelectorAll('[data-setting]').forEach(el=>el.onchange=()=>{state.settings[el.dataset.setting]=el.checked;save();});document.getElementById('reset').onclick=()=>{if(confirm('¿Quieres borrar todo tu progreso? Esta acción no se puede deshacer.')){state.results={};state.history=[];state.heat={};save();announce('Progreso borrado.');}}; }
  function game() {
    const available=lessons.filter(l=>state.results[l.id]||unlocked(l.id)).map(l=>l.text).join(''); const allowed=new Set(Array.from(available.toLowerCase()));let words=['asa','sal','sol','ala','casa','luna','mesa','pan','café','niño'].filter(w=>Array.from(w).every(c=>allowed.has(c)));if(!words.length)words=['asa']; let index=0,score=0,y=0,last=performance.now();
    app.innerHTML='<div class="eyebrow">JUEGO</div><h1>Palabras en caída.</h1><p class="muted">Escribe la palabra antes de que llegue abajo. Solo usamos teclas que ya abriste.</p><section class="panel"><p id="score">Puntos: 0</p><div class="game-area"><span class="game-word" id="word"></span></div><label for="game-input">Palabra</label><input class="entry" id="game-input" autocomplete="off" spellcheck="false"><p id="game-status" class="muted"></p></section>';
    const word=document.getElementById('word'),input=document.getElementById('game-input');word.textContent=words[index];input.focus();let timer=setInterval(()=>{const now=performance.now();y+=(now-last)/1000*20;last=now;word.style.top=y+'px';if(y>225){clearInterval(timer);document.getElementById('game-status').textContent='Terminó el juego. Puntos: '+score;input.disabled=true;}},50);
    input.oninput=()=>{if(input.value.normalize('NFC')===words[index]){score++;document.getElementById('score').textContent='Puntos: '+score;index=(index+1)%words.length;word.textContent=words[index];input.value='';y=0;}};cleanup=()=>clearInterval(timer);
  }
  function conectar() {
    app.innerHTML='<div class="eyebrow">TU CORNE · SIN INSTALACIÓN</div><h1>Conectar teclado.</h1><p class="muted">Lleva la hora de tu computador a la pantalla izquierda de tu Corne.</p><section class="panel connect-panel"><h2>La hora, siempre a mano</h2><p>Conecta tu teclado por USB y autoriza el acceso: enviaremos la hora a su pantalla OLED, sin instalar nada.</p><div class="controls"><button class="primary" id="hid-connect">Conectar</button></div><p id="hid-status" class="connect-status" role="status" aria-live="polite"></p><p class="muted">Mantén esta pestaña abierta. En segundo plano el navegador puede retrasar los envíos y ocultar temporalmente los datos de la pantalla.</p></section><section class="panel connect-panel"><h2>¿Quieres ver CPU, RAM o música?</h2><p>El navegador no puede leer esos datos. Para verlos, instala el <a href="https://github.com/Velion-SpA/velion-corne/tree/main/host">compañero de escritorio</a>.</p><p class="muted">Funciona con Chrome o Edge mediante WebHID. Safari y Firefox no son compatibles. El teclado recordado se reconecta sin pedir permiso otra vez.</p></section>';
    const button=document.getElementById('hid-connect'); button.disabled=!hid||companion.isBusy()||companion.isConnected(); button.onclick=()=>companion.choose();
    document.getElementById('hid-status').textContent=companion.getStatus();
  }
  function route() { cleanup();cleanup=()=>{};const hash=location.hash||'#map';if(hash.startsWith('#lesson=')){const id=Number(hash.slice(8)),lesson=lessons[id-1];if(lesson&&unlocked(id))lessonScreen(lesson);else map();} else if(hash==='#dashboard')dashboard();else if(hash==='#practice')practice();else if(hash==='#settings')settings();else if(hash==='#game')game();else if(hash==='#conectar')conectar();else map(); }
  addEventListener('hashchange',route);route();
})();
