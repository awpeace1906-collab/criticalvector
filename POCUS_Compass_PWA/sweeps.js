// eFAST sweep viewer. Frames and labels come from tools/sweeps/build.py (content/sweeps.json, content/sweeps/*.jpg).
(function(){
  const COLORS = {in:'#5fd6cb', out:'#f4b942', hot:'#ff8f8a'};
  let dataPromise = null;
  const load = () => dataPromise || (dataPromise = fetch('content/sweeps.json').then(r => r.json()).catch(e => { dataPromise = null; throw e; }));
  const sheets = {};
  const sheet = name => sheets[name] || (sheets[name] = new Promise((ok, no) => {
    const i = new Image(); i.onload = () => ok(i); i.onerror = () => { delete sheets[name]; no(new Error(name)); }; i.src = 'content/sweeps/' + name;
  }));

  function button(text, cls, fn){ return el('button', {type:'button', class:cls, onclick:fn}, text); }

  function wrapText(ctx, text, max){
    const lines = ['']; 
    text.split(' ').forEach(w => {
      const t = lines[lines.length-1] ? lines[lines.length-1] + ' ' + w : w;
      if(ctx.measureText(t).width > max && lines[lines.length-1]) lines.push(w); else lines[lines.length-1] = t;
    });
    return lines;
  }

  function drawLabels(ctx, clip, state, frame, W, H){
    const size = Math.max(11, Math.min(15, W/38)), lh = size*1.2;
    ctx.font = `700 ${size}px system-ui, sans-serif`; ctx.lineJoin = 'round'; ctx.textBaseline = 'middle';
    const text = (s, x, y, color) => { ctx.lineWidth = 4; ctx.strokeStyle = 'rgba(0,0,0,.85)'; ctx.strokeText(s, x, y); ctx.fillStyle = color; ctx.fillText(s, x, y); };
    const now = state.labels.filter(l => frame >= l.f && frame < l.f + l.p.length).map(l => ({...l, x:l.p[frame-l.f][0]*W, y:l.p[frame-l.f][1]*H, left:l.p.reduce((a,p) => a+p[0], 0)/l.p.length < .5}));
    const placed = [];
    [true, false].forEach(left => {
      let y = H*.035 + lh/2;
      now.filter(l => l.k !== 'in' && l.left === left).sort((a,b) => left ? b.x - a.x : a.x - b.x).forEach(l => {
        const lines = wrapText(ctx, l.t, W*.31), x = left ? 6 : W-6, wide = Math.max(...lines.map(s => ctx.measureText(s).width));
        const from = [left ? x+wide+4 : x-wide-4, y+(lines.length-1)*lh/2], c = COLORS[l.k];
        [[4,'rgba(0,0,0,.75)'],[1.6,c]].forEach(([w,s]) => { ctx.lineWidth = w; ctx.strokeStyle = s; ctx.beginPath(); ctx.moveTo(...from); ctx.lineTo(l.x, l.y); ctx.stroke(); });
        ctx.beginPath(); ctx.arc(l.x, l.y, 3.2, 0, 7); ctx.fillStyle = c; ctx.fill(); ctx.lineWidth = 1; ctx.strokeStyle = '#000'; ctx.stroke();
        ctx.textAlign = left ? 'left' : 'right'; lines.forEach((s,i) => text(s, x, y+i*lh, c));
        placed.push({x0:left?0:W-wide-6, x1:left?wide+6:W, y0:y-lh/2, y1:y+lh*lines.length-lh/2});
        y += lines.length*lh + size*.55;
      });
    });
    ctx.textAlign = 'center';
    now.filter(l => l.k === 'in').forEach(l => {
      const half = ctx.measureText(l.t).width/2, x = Math.max(half+3, Math.min(W-half-3, l.x));
      if(!placed.some(p => x+half > p.x0 && x-half < p.x1 && l.y > p.y0-lh/2 && l.y < p.y1+lh/2)) text(l.t, x, l.y, COLORS.in);
    });
  }

  function viewer(host, data){
    const ids = Object.keys(data), S = {id:ids[0], state:0, frame:0, playing:false, dir:1, labels:labelsDefault(), seen:{}};
    const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
    let img = null, timer = null, token = 0;
    const tabs = el('div', {class:'sw-tabs', role:'group', 'aria-label':'eFAST window'});
    const how = el('p', {class:'sw-how'}), canvas = el('canvas', {class:'sw-canvas', role:'img'}), ctx = canvas.getContext('2d');
    const range = el('input', {type:'range', min:'0', class:'sw-range'}), ends = el('div', {class:'sw-ends'});
    const play = button('Play', 'sw-btn sw-play', () => S.playing ? stop() : start());
    const states = el('div', {class:'sw-seg', role:'group', 'aria-label':'Finding'});
    const lab = button('', 'sw-btn', () => { S.labels = !S.labels; ui(); draw(); });
    const stops = el('div', {class:'sw-stops', role:'group', 'aria-label':'Checkpoints'}), note = el('div', {class:'sw-note'}), seen = el('div', {class:'sw-seen'});
    const clip = () => data[S.id], state = () => clip().states[S.state];
    const nearest = () => clip().stops.reduce((b,s,i,a) => Math.abs(s.frame-S.frame) < Math.abs(a[b].frame-S.frame) ? i : b, 0);

    function draw(){
      const c = clip(), box = canvas.clientWidth || 480, W = box, H = box*c.h/c.w, r = Math.min(window.devicePixelRatio || 1, 2);
      if(canvas.width !== Math.round(W*r)){ canvas.width = Math.round(W*r); canvas.height = Math.round(H*r); }
      ctx.setTransform(r,0,0,r,0,0); ctx.fillStyle = '#000'; ctx.fillRect(0,0,W,H);
      if(img) ctx.drawImage(img, (S.frame % c.cols)*c.w, Math.floor(S.frame/c.cols)*c.h, c.w, c.h, 0, 0, W, H);
      if(img && S.labels) drawLabels(ctx, c, state(), S.frame, W, H);
      ctx.font = '600 10px system-ui, sans-serif'; ctx.textAlign = 'right'; ctx.textBaseline = 'alphabetic'; ctx.fillStyle = 'rgba(170,190,215,.85)';
      ctx.fillText('Simulated, not a patient scan', W-6, H-6);
    }
    function step(){     // the parts that change with the frame
      const c = clip(), n = nearest(), s = c.stops[n];
      range.value = S.frame; range.setAttribute('aria-valuetext', s.name);
      if(Math.abs(s.frame-S.frame) <= 1) (S.seen[S.id+S.state] = S.seen[S.id+S.state] || new Set()).add(n);
      [...stops.children].forEach((b,i) => { b.setAttribute('aria-pressed', i === n); b.classList.toggle('done', !!(S.seen[S.id+S.state] && S.seen[S.id+S.state].has(i))); });
      const key = S.id+S.state+n; if(note.dataset.key !== key){ note.dataset.key = key; note.replaceChildren(el('strong', {}, s.name), el('p', {}, s.text[state().id])); canvas.setAttribute('aria-label', `${c.title}, ${state().name}. ${s.name}: ${s.text[state().id]}`); }
      const k = S.seen[S.id+S.state] ? S.seen[S.id+S.state].size : 0;
      seen.textContent = c.stops.length > 1 ? (k === c.stops.length ? 'All checkpoints seen in this window' : `Checkpoints seen: ${k} of ${c.stops.length}`) : '';
      draw();
    }
    function ui(){
      const c = clip();
      [...tabs.children].forEach((b,i) => b.setAttribute('aria-pressed', ids[i] === S.id));
      states.replaceChildren(...c.states.map((s,i) => { const b = button(s.name, 'sw-btn', () => { S.state = i; ui(); show(); }); b.setAttribute('aria-pressed', i === S.state); return b; }));
      lab.textContent = S.labels ? 'Hide labels' : 'Show labels'; play.textContent = S.playing ? 'Pause' : 'Play';
    }
    function setup(){
      const c = clip(); how.replaceChildren(el('strong', {}, c.title + '. '), c.how); range.max = c.frames-1; range.setAttribute('aria-label', c.loop ? 'Breath' : 'Probe position along the sweep');
      ends.replaceChildren(el('span', {}, c.ends[0]), el('span', {}, c.ends[1])); ends.hidden = range.hidden = !!c.loop;
      stops.replaceChildren(...(c.stops.length > 1 ? c.stops.map((s,i) => button(`${i+1}. ${s.name}`, 'sw-btn', () => { stop(); S.frame = s.frame; step(); })) : []));
    }
    async function show(){
      const t = ++token; img = null;
      try { const i = await sheet(state().sheet); if(t !== token) return; img = i; step(); }
      catch(e){ if(t === token){ note.dataset.key = ''; note.replaceChildren(el('p', {}, "This sweep didn't load. Check your connection and choose the window again.")); } }
    }
    function tick(){
      const c = clip(); if(!host.isConnected) return stop();
      if(!img) return;
      if(c.loop) S.frame = (S.frame+1) % c.frames;
      else { if(S.frame+S.dir > c.frames-1 || S.frame+S.dir < 0) S.dir *= -1; S.frame += S.dir; }
      step();
    }
    function start(){ S.playing = true; clearInterval(timer); timer = setInterval(tick, clip().loop ? 90 : 130); ui(); }
    function stop(){ S.playing = false; clearInterval(timer); ui(); }
    function pick(id){ stop(); S.id = id; S.state = 0; S.frame = 0; S.dir = 1; setup(); ui(); show(); if(clip().loop && !reduce) start(); }

    tabs.append(...ids.map(id => button(data[id].tab, 'sw-btn', () => pick(id))));
    range.addEventListener('input', () => { stop(); S.frame = +range.value; step(); });
    host.append(tabs, how, states, canvas, el('div', {class:'sw-bar'}, play, el('div', {class:'sw-scrub'}, range, ends), lab), note, stops, seen);
    new ResizeObserver(draw).observe(canvas);
    setup(); ui(); show();
  }

  window.addSweeps = body => body.querySelectorAll('.sweeps').forEach(host => {
    host.replaceChildren();
    load().then(d => viewer(host, d)).catch(() => host.append(el('p', {}, "The sweeps didn't load. Check your connection and reopen this section.")));
  });
})();
