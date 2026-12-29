/* show-me canvas · MIT. The camera moves over previews. Only ShowMe owns live slides. */
(() => {
  'use strict';
  let keys;
  window.addEventListener('keydown', e => keys?.(e), true);
  const deepLink = /^#\d+/.test(location.hash);
  // The engine and builds initialize on document. Wait for their initial #N navigation to bubble.
  window.addEventListener('DOMContentLoaded', init, {once: true});

  function init() {
    const deck = window.ShowMe;
    const {config, images} = JSON.parse(document.getElementById('sm-canvas-data').textContent);
    if (!deck || deck.slides.length !== images.length) return;
    const el = (parent, tag, cls, text) => {
      const node = document.createElement(tag);
      node.className = 'cm-' + cls;
      if (text != null) node.textContent = text;
      parent.append(node);
      return node;
    };
    const action = (parent, cls, text, fn) => {
      const b = el(parent, 'button', cls, text);
      b.type = 'button';
      b.onclick = fn;
      return b;
    };
    const place = (node, x, y, w, h) => {
      Object.assign(node.style, {left: x+'px', top: y+'px', width: w+'px', height: h+'px'});
      return {x, y, w, h};
    };
    const pad = n => String(n).padStart(2, '0');
    const root = el(document.body, 'div', 'canvas');
    root.id = 'sm-canvas';
    root.hidden = true;
    root.setAttribute('role', 'dialog');
    root.setAttribute('aria-modal', 'true');
    root.setAttribute('aria-label', '발표 지도');
    const top = el(root, 'div', 'bar');
    action(top, 'home', '전체 지도', () => show('map'));
    const title = el(top, 'div', 'title');
    const controls = el(top, 'div', 'controls');
    for (const [symbol, factor, name] of [['−', .8, '축소'], ['+', 1.25, '확대']]) {
      action(controls, 'zoom', symbol, () => zoom(factor)).setAttribute('aria-label', name);
    }
    action(controls, 'fit', '맞춤', () => show(view));
    action(top, 'close', '닫기  ×', () => land(deck.current()));
    const board = el(root, 'div', 'board');
    const world = el(board, 'div', 'world');
    const footer = el(root, 'div', 'bar');
    const info = el(footer, 'span', 'info');
    info.setAttribute('aria-live', 'polite');
    const hint = el(footer, 'span', 'hint');
    const enter = action(footer, 'enter', '', advance);
    const reduce = matchMedia('(prefers-reduced-motion: reduce)');
    const blocked = () => document.querySelector('#lb.on, #ov.on, #sm-blank.on');
    const target = n => deck.slides[n-1].dataset.title || n+'장';
    const W = 800, DX = 908;
    const tiles = [null];
    const groups = config.groups.map(({from, title, optional}, i) => {
      const end = (config.groups[i+1]?.from || images.length+1)-1;
      const region = el(world, 'div', 'region');
      if (optional) region.classList.add('cm-side');
      const header = el(region, 'div', 'head');
      const num = optional ? '선택' : pad(i+1);
      el(header, 'span', 'no', num);
      el(header, 'span', 'name', title);
      const range = from === end ? from+'장' : from+'–'+end+'장';
      el(header, 'span', 'range', range);
      const group = action(region, 'group', '', () => show('part', groups[i].cursor));
      group.setAttribute('aria-label', title+' · '+range);
      for (let n = from; n <= end; n++) {
        const tile = action(region, 'thumb', '', () => land(n));
        tile.setAttribute('aria-label', n+'장 · '+target(n));
        const img = el(tile, 'img', 'preview');
        img.alt = ''; img.draggable = false; img.src = images[n-1];
        const cap = el(tile, 'span', 'label');
        el(cap, 'b', 'number', pad(n));
        cap.append(config.labels?.[n] || target(n));
        // A zoom can move another tile under a stationary pointer. Keep the keyboard selection's title.
        tile.onpointermove = tile.onfocus = () => {
          const label = n+'장 · '+target(n);
          if (view==='part' && info.textContent!==label) info.textContent=label;
        };
        tile.onpointerleave = tile.onblur = () => { if (view==='part') describe(); };
        tiles.push({tile, cap, i});
      }
      const arrow = i && !optional && !config.groups[i-1].optional ? el(world,'div','arrow') : null;
      if (arrow) arrow.setAttribute('aria-hidden', 'true');
      return {region, group, arrow, title, num, from, end, range, cursor:from};
    });
    function groupOf(n) { return tiles[n].i; }

    // The map and the part use one coordinate system. Preserve the same positions during zoom.
    let bounds, cam, motion, view = 'slide', selected = deck.current(), previous = selected;
    let priorFocus, dragging, ignoreClick = false, wasInert;
    const viewport = document.getElementById('viewport') || document.getElementById('stage');
    function arrange(g, H) {
      const count = g.end - g.from + 1;
      let cols = 1, tw = 0;
      for (let c = 1; c <= count; c++) {
        const width = Math.min((W-68)/(c+(c-1)*.095), (H-125)/(Math.ceil(count/c)*.78-.02));
        if (width > tw) { cols = c; tw = width; }
      }
      const rows = Math.ceil(count/cols);
      const th = tw*9/16, dx = tw*1.095, dy = tw*.78;
      const x = (W - (cols-1)*dx - tw)/2, y = 103 + (H-125 - rows*dy)/2;
      for (let n = g.from; n <= g.end; n++) {
        const t = tiles[n], j = n-g.from;
        t.box = place(t.tile, x+(j%cols)*dx, y+Math.floor(j/cols)*dy, tw, th);
        t.cap.style.fontSize = Math.min(21,tw*.115)+'px';
      }
      g.grid = {x, y, w:W-x*2, h:dy*rows};
    }
    function layout() {
      const count = groups.length, ratio = board.clientWidth / Math.max(1,board.clientHeight);
      const H = ratio < .86 ? 1040 : 480, DY = H+86;
      let cols = 1, score = 0;
      for (let c=1;c<=count;c++) {
        const fit = Math.min(ratio/(c*DX-DX+W), 1/(Math.ceil(count/c)*DY-DY+H));
        if (fit>score) { cols=c; score=fit; }
      }
      groups.forEach((g,i) => {
        const row = Math.floor(i/cols);
        const x = (row%2 ? cols-1-i%cols : i%cols)*DX, y = row*DY;
        if (g.box?.h !== H) arrange(g, H);
        g.box = place(g.region,x,y,W,H);
        if (!g.arrow) return;
        const p = groups[i-1].box, side = Math.sign(x-p.x);
        g.arrow.textContent = side>0 ? '→' : side<0 ? '←' : '↓';
        if (side) place(g.arrow,Math.min(x,p.x)+W,y,DX-W,H);
        else place(g.arrow,x,p.y+H,W,DY-H);
      });
      bounds = {x:0, y:0, w:(cols-1)*DX+W, h:(Math.ceil(count/cols)-1)*DY+H};
    }
    function fit(box, limit) {
      const w=board.clientWidth, h=board.clientHeight;
      const z= Math.min(w/box.w,h/box.h)*limit;
      return {x:w/2-(box.x+box.w/2)*z, y:h/2-(box.y+box.h/2)*z, z};
    }
    function onSlide(n) {
      const {box, i}=tiles[n], area=groups[i].box, frame=board.getBoundingClientRect();
      const live=document.getElementById('stage').getBoundingClientRect();
      const z=Math.min(live.width/box.w,live.height/box.h);
      return {x:live.left-frame.left+live.width/2-(area.x+box.x+box.w/2)*z,
              y:live.top-frame.top+live.height/2-(area.y+box.y+box.h/2)*z,z};
    }
    function move(to, animate=true, done) {
      const from = getComputedStyle(world).transform;
      if (motion) { motion.onfinish=null; motion.cancel(); motion=null; }
      cam=to;
      const transform='translate('+to.x+'px,'+to.y+'px) scale('+to.z+')';
      world.style.transform=transform;
      if (animate && !reduce.matches && from!=='none') {
        motion=world.animate([{transform:from},{transform}],{duration:620,easing:'cubic-bezier(.45,0,.2,1)'});
        motion.onfinish=()=>{motion=null;done?.();};
      } else done?.();
    }
    function zoom(by, x=board.clientWidth/2, y=board.clientHeight/2) {
      if (view==='landing') return;
      const z=Math.max(fit(bounds,.55).z,Math.min(cam.z*by,board.clientWidth/tiles[selected].box.w));
      move({x:x-(x-cam.x)*z/cam.z, y:y-(y-cam.y)*z/cam.z, z},false);
    }
    function describe() {
      const g=groups[groupOf(selected)];
      title.textContent=view==='map' ? config.title || deck.config.title || document.title : g.num+'　'+g.title;
      info.textContent=view==='map' ? g.title+'　·　'+g.range : selected+'장 · '+target(selected);
      hint.textContent=view==='map' ? '← → 파트 선택　↓ 진입　Esc 닫기' : '← → 장 선택　↑ 전체 지도　↓ 진입';
      enter.textContent=view==='map' ? g.num+' 들어가기  ↓' : selected+'장 열기  ↓';
    }
    function show(mode, n=selected, animate=true, origin=deck.current()) {
      if (blocked() || view==='landing' || !tiles[n] || !['map','part'].includes(mode)) return;
      const opening=root.hidden;
      if (opening) {
        for (const g of groups) g.cursor=g.from;
        priorFocus=document.activeElement;
        wasInert=viewport.inert;
        viewport.inert=true;
        root.hidden=false;
        deck.stopAudio();
        deck.slides[deck.current()-1].querySelectorAll('video').forEach(v=>v.pause());
      }
      selected=n;
      groups[groupOf(n)].cursor=n;
      view=root.dataset.view=mode;
      describe();
      layout();
      const i=groupOf(n), g=groups[i];
      groups.forEach((p,j)=>{
        p.region.classList.toggle('cm-selected',i===j && mode==='map');
        p.group.disabled=mode!=='map';
        p.region.inert=mode==='part' && j!==i;
        for (let k=p.from;k<=p.end;k++) {
          tiles[k].tile.disabled=mode!=='part' || j!==i;
          tiles[k].tile.classList.toggle('cm-selected',n===k);
        }
      });
      if (opening && animate) move(onSlide(origin),false);
      const frame={...g.grid, x:g.grid.x+g.box.x, y:g.grid.y+g.box.y};
      move(fit(mode==='map'?bounds:frame,.92),animate);
      if (opening || !root.contains(document.activeElement) || document.activeElement.disabled) {
        root.tabIndex=-1;
        root.focus({preventScroll:true});
      }
    }
    function land(n, animate=true) {
      if (root.hidden || view==='landing' || !tiles[n]) return;
      view=root.dataset.view='landing';
      const finish=()=>{
        root.hidden=true;
        viewport.inert=wasInert;
        view='slide';
        delete root.dataset.view;
        const active=deck.slides[deck.current()-1];
        if (priorFocus?.isConnected && (active.contains(priorFocus) || !priorFocus.closest('.slide'))) {
          priorFocus.focus({preventScroll:true});
        }
      };
      if (n!==deck.current()) deck.go(n);
      move(onSlide(n),animate,finish);
    }
    function advance() { if (view==='map') show('part'); else land(selected); }
    function back() { if (view==='part') show('map'); else land(deck.current()); }
    function select(delta) {
      const i=groupOf(selected),g=groups[i];
      const n=view==='map' ? groups[i+delta]?.cursor : selected+delta;
      if (n == null || (view==='part' && (n<g.from || n>g.end))) return;
      show(view,n,false);
      root.focus({preventScroll:true});
    }
    keys = e => {
      if (e.altKey || e.ctrlKey || e.metaKey || blocked() || e.defaultPrevented ||
          e.target.closest?.('input, textarea, select, [contenteditable="true"]')) return;
      const key=e.key;
      const toggle=e.code==='KeyC' || key.toLowerCase()==='c';
      // A second key can arrive before the camera has finished entering the slide.
      if (view==='landing' && motion) {
        const finish=motion.onfinish;
        motion.onfinish=null;
        motion.finish();
        finish();
      }
      if (root.hidden && !toggle && key!=='ArrowUp') return;
      if (key==='Tab' && !root.hidden) {
        const focusable=[...root.querySelectorAll('button:not(:disabled)')].filter(b=>b.offsetWidth && !b.closest('[inert]'));
        const first=focusable[0], last=focusable.at(-1);
        if ((e.shiftKey && (e.target===first || e.target===root)) || (!e.shiftKey && e.target===last)) {
          e.preventDefault(); (e.shiftKey?last:first).focus({preventScroll:true});
        }
        return;
      }
      if (key==='F11' || key==='F5' || ['f','F','b','B','t','T'].includes(key)) return;
      if (key==='Enter' && root.contains(e.target) && e.target.tagName==='BUTTON') return;
      e.preventDefault(); e.stopImmediatePropagation();
      if (e.repeat && (toggle || key==='ArrowUp' || key==='ArrowDown')) return;
      if (toggle) {
        if (root.hidden) show(e.shiftKey?'part':'map',deck.current());
        else land(deck.current());
      } else if (key==='ArrowUp') {
        if (root.hidden) show('part',deck.current());
        else if (view==='part') show('map');
      } else if (['ArrowDown','PageDown',' ','Enter'].includes(key)) advance();
      else if (key==='PageUp' || key==='Escape') back();
      else if (key==='ArrowLeft' || key==='[') select(-1);
      else if (key==='ArrowRight' || key===']') select(1);
      else if (key==='Home') show('map',deck.current());
      else if (key==='+' || key==='=') zoom(1.25);
      else if (key==='-') zoom(.8);
      else if (key==='0') show(view);
    };
    board.addEventListener('wheel',e=>{
      e.preventDefault();
      const r=board.getBoundingClientRect();
      zoom(Math.exp(-Math.max(-160,Math.min(160,e.deltaY*(e.deltaMode?16:1)))*.0025),e.clientX-r.left,e.clientY-r.top);
    },{passive:false});
    board.onpointerdown=e=>{
      if (e.button!==0 || view==='landing' || !e.isPrimary) return;
      ignoreClick=false;
      dragging={x:e.clientX,y:e.clientY,id:e.pointerId,start:cam};
    };
    board.onpointermove=e=>{
      if (!dragging || dragging.id!==e.pointerId || view==='landing') return;
      const dx=e.clientX-dragging.x,dy=e.clientY-dragging.y;
      if (!ignoreClick && Math.hypot(dx,dy)<5) return;
      board.setPointerCapture(e.pointerId);
      board.classList.add('cm-drag');
      ignoreClick=true;
      const start=dragging.start;
      move({x:start.x+dx,y:start.y+dy,z:start.z},false);
    };
    const stop=()=>{ dragging=null;board.classList.remove('cm-drag'); };
    window.addEventListener('pointerup',stop);
    window.addEventListener('pointercancel',stop);
    board.addEventListener('click',e=>{
      if (ignoreClick && e.detail) {e.stopImmediatePropagation();e.preventDefault();}
      ignoreClick=false;
    },true);
    window.addEventListener('resize',()=>{
      if (view==='map' || view==='part') show(view,selected,false);
    });
    document.addEventListener('showme:change',e=>{
      const n=e.detail.slide;
      const checkpoint=n===previous+1 && config.before?.[n];
      previous=n;
      if (view==='slide' && checkpoint) show(checkpoint,n,true,checkpoint==='map'?n-1:n);
    });
    document.addEventListener('click',e=>{
      const trigger=e.target.closest('[data-canvas]');
      if (trigger) { e.preventDefault(); e.stopPropagation(); show(trigger.dataset.canvas,deck.current()); }
    },true);
    window.ShowMeCanvas={open:(mode='map',n=deck.current())=>show(mode,n), close:()=>land(deck.current()),
      get view(){return view;}, get selected(){return view==='slide'?deck.current():selected;}};
    if (!deepLink && config.start && config.start!=='slide') show(config.start,deck.current(),false);
  }
})();
