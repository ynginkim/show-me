/* 학술 덱의 단계 쌓기(show-me academic builds 1). new_deck.py --style academic이 복사했고, 이제 이 덱이 소유한다.
 * 엔진(engine/show-me.js) 다음, scenes.js 앞에 둔다. 엔진은 고치지 않는다. 원칙과 낱말 표: build-deck의 references/academic.md.
 *
 * 핵심은 단계다. data-step="N"(1부터 빈틈없이, 같은 숫자는 함께) → / Space / 클릭이 다음 단계, ←가 이전 단계.
 * 움직임은 앞으로 한 단계 갈 때만 재생한다. 뒤로 가기, 장에 들어오기, revealAll(인쇄·촬영), prefers-reduced-motion은 바로 최종 상태.
 * class="f"는 지금 단계일 때만 빨강, data-past="dim"은 지난 단계를 옅게, .notes 안 data-note="N"은 그 단계 노트 줄.
 * data-motion은 기하 원형만 둔다(없으면 모양대로: 선은 그려지고, 글은 떠오르고, 점선은 끝에서 자라고, 점은 커진다):
 *   draw extend sweep  선이 경로 방향대로 그려진다(길이·리듬만 다르다; data-dir="reverse")
 *   fall               선이 그려지며 앞머리에 빛 알갱이가 흐르고 끝에서 물결이 인다
 *   radiate            묶음 안 선들이 data-stagger 간격으로 퍼진다
 *   grow  pop          한 점(data-origin)에서 커진다 / 살짝 넘쳤다 자리 잡는다
 *   orbit              복사본이 data-cx,data-cy를 중심으로 data-turn도 돌고 사라진다
 *   move               data-at="M"단계에서 data-to="#id" 자리로 미끄러져 간다
 * 시간: data-delay, data-dur(ms), data-ease="out|io|lin". 묶음 안은 문서 순서로 60 ms씩 엇갈리고 글은 선 다음에 나온다.
 * 덱만의 움직임: scenes.js에서 ShowMeBuilds.define('이름', { init(el) {}, play(el, t) {} }).
 *   init은 최종 상태를 DOM에 만든다(촬영·인쇄·뒤로 가기에서 보이는 모습). play는 t.animate(대상, 키프레임, 옵션)로 들어오는 움직임만 더한다.
 *   t = { delay, dur, easing, animate, fx(tag, attrs) } — 앞으로 한 단계일 때만 불리고, 뒤로 가면 취소된다.
 * 엔진 연결: 장마다 단계 수만큼 보이지 않는 i.step-proxy[data-frag]를 장 끝에 넣어 엔진의 차례 나타나기를 그대로 쓴다. */
(() => {
  'use strict';
  if (!window.ShowMe) { console.error('[builds] ShowMe 엔진이 먼저 와야 한다'); return; }
  const MOTIONS = ['draw', 'extend', 'sweep', 'fall', 'radiate', 'grow', 'pop', 'orbit', 'move'];
  const DUR = { draw: 550, extend: 1000, sweep: 450, fall: 900, radiate: 550, grow: 600, pop: 300, orbit: 1000, move: 900, label: 380, reveal: 500, fade: 300 };
  const EASE = { out: 'cubic-bezier(.22,.8,.3,1)', io: 'cubic-bezier(.45,0,.2,1)', lin: 'linear', pop: 'cubic-bezier(.3,1.3,.5,1)' };
  const DEF_EASE = { sweep: 'io', fall: 'io', move: 'io', orbit: 'lin', pop: 'pop' };
  const PATHY = ['draw', 'extend', 'sweep', 'fall', 'radiate'];
  const SHAPES = 'line, path, polyline, polygon, circle, rect, ellipse', NS = 'http://www.w3.org/2000/svg';
  const custom = {};
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  const stepsOf = s => [...s.querySelectorAll('[data-step], [data-at]')].filter(e => !e.closest('.notes'));
  const num = (el, k, d) => (el.dataset[k] != null && el.dataset[k] !== '' ? +el.dataset[k] : d);
  const isSvg = el => el instanceof SVGElement && el.tagName !== 'svg';
  const own = (p, el) => { const g = p === el ? null : p.parentElement.closest('[data-motion]'); return g && (g === el || el.contains(g)) ? g : null; };

  // 준비: 덱 움직임의 init, 그릴 선 표시(pathLength=1), 단계 대리 요소
  function prepare(s) {
    Object.entries(custom).forEach(([k, m]) => m.init && s.querySelectorAll('[data-motion="' + k + '"]').forEach(e => m.init(e)));
    const els = stepsOf(s);
    if (!els.length) return;
    s.querySelectorAll('[data-motion]').forEach(e => { if (!MOTIONS.includes(e.dataset.motion) && !custom[e.dataset.motion]) console.warn('[builds] 모르는 data-motion: ' + e.dataset.motion); });
    els.filter(isSvg).forEach(e => (e.matches(SHAPES) ? [e] : [...e.querySelectorAll(SHAPES)]).forEach(sh => {
      const f = getComputedStyle(sh).fill, m = sh.dataset.motion;
      if (!sh.classList.contains('dot') && !sh.hasAttribute('stroke-dasharray') && (sh.tagName === 'line' || f === 'none' || f === 'transparent') && (!m || PATHY.includes(m))) { sh.setAttribute('pathLength', '1'); sh.classList.add('draw'); }
    }));
    const nums = [...new Set(els.flatMap(e => [e.dataset.step, e.dataset.at]).filter(v => v != null && v !== '').map(Number))].sort((a, b) => a - b);
    s.dataset.steps = nums.length;
    nums.forEach(n => { const p = document.createElement('i'); p.className = 'step-proxy'; p.dataset.frag = 's' + n; p.dataset.n = n; s.appendChild(p); });
    ShowMe.scene(s, { leave: () => sync(s) });
  }

  const track = (el, a) => { (el._anims = el._anims || []).push(a); return a; };
  const stop = el => { (el._anims || []).forEach(a => a.cancel()); el._anims = []; (el._fx || []).forEach(n => n.remove()); el._fx = []; };
  const fx = (el, tag, attrs) => { const n = document.createElementNS(NS, tag); Object.entries(attrs).forEach(([k, v]) => n.setAttribute(k, v)); n.classList.add('fx'); el.ownerSVGElement.appendChild(n); (el._fx = el._fx || []).push(n); return n; };
  const gone = (a, n) => a.finished.then(() => n.remove(), () => {});
  const kindOf = (p, g) => {
    const m = p.dataset.motion || (g && g.dataset.motion);
    if (custom[m] || ['orbit', 'pop', 'grow'].includes(m)) return m;
    if (p.tagName === 'text') return 'label';
    if (p.classList.contains('draw')) return PATHY.includes(m) ? m : 'draw';
    if (p.tagName === 'line' && p.hasAttribute('stroke-dasharray')) return 'reveal';
    return p.classList.contains('dot') ? 'pop' : 'fade';
  };

  // 앞으로 한 단계: 단계 요소 안 도형들의 들어오는 움직임
  function play(el) {
    if (!isSvg(el)) {
      const m = el.dataset.motion, o = { duration: num(el, 'dur', DUR[m] || 300), delay: num(el, 'delay', 0), fill: 'backwards' };
      if (custom[m]) custom[m].play(el, api(el, o.delay, o.duration, EASE.out));
      else if (m === 'pop') track(el, el.animate({ opacity: [0, 1], transform: ['scale(.4)', 'none'] }, { ...o, easing: EASE.pop }));
      else if (m === 'grow') { el.style.transformOrigin = el.dataset.origin || 'left center'; track(el, el.animate({ transform: ['scale(0)', 'none'] }, { ...o, easing: EASE.out })); }
      return;
    }
    const parts = el.matches(SHAPES + ', text') ? [el] : [...el.querySelectorAll(SHAPES + ', text, [data-motion]')].filter(p => !p.classList.contains('fx') && !(p.tagName === 'g' && !custom[p.dataset.motion]) && !(own(p, el) && custom[own(p, el).dataset.motion]));
    const count = new Map();
    let end = 0;
    const jobs = parts.map(p => {
      const g = own(p, el), host = g || el, kind = kindOf(p, g), k = count.get(host) || 0;
      const off = host !== p ? num(host, 'delay', 0) : 0, gap = num(host, 'stagger', host.dataset.motion === 'radiate' ? 50 : 60);
      const dur = num(p, 'dur', g && g.dataset.dur ? +g.dataset.dur : DUR[kind] || 600);
      const delay = p.dataset.delay != null ? off + +p.dataset.delay : kind === 'label' ? null : off + k * gap;
      if (kind !== 'label') count.set(host, k + 1);
      if (delay != null && !['label', 'pop', 'fade'].includes(kind)) end = Math.max(end, delay + dur);
      return { p, kind, dur, delay };
    });
    jobs.forEach(({ p, kind, dur, delay }) => {
      const d = delay != null ? delay : Math.round(end * 0.7), easing = EASE[p.dataset.ease] || EASE[DEF_EASE[kind] || 'out'];
      const o = { duration: dur, delay: d, fill: 'backwards', easing }, A = kf => track(el, p.animate(kf, o));
      const center = (box, at) => { p.style.transformBox = box; p.style.transformOrigin = at; };
      if (custom[kind]) custom[kind].play(p, api(el, d, dur, easing));
      else if (PATHY.includes(kind)) {
        const rev = (p.dataset.dir || el.dataset.dir) === 'reverse';
        A({ strokeDashoffset: [rev ? -1 : 1, 0] });
        if (kind === 'fall') { // 빛 알갱이가 선을 따라 흐르고, 끝에서 물결
          const L = p.getTotalLength(), at = t => p.getPointAtLength((rev ? 1 - t : t) * L), a = at(0), z = at(1), col = getComputedStyle(p).stroke;
          const head = fx(el, 'circle', { cx: a.x, cy: a.y, r: 5, fill: col, stroke: 'none' }), rip = fx(el, 'circle', { cx: z.x, cy: z.y, r: 5, fill: 'none', stroke: col, 'stroke-width': 2 });
          gone(track(el, head.animate(Array.from({ length: 17 }, (_, i) => { const q = at(i / 16); return { transform: 'translate(' + (q.x - a.x) + 'px,' + (q.y - a.y) + 'px)', opacity: i % 16 ? 1 : 0 }; }), { ...o, fill: 'both' })), head);
          rip.style.transformBox = 'fill-box'; rip.style.transformOrigin = 'center';
          gone(track(el, rip.animate([{ transform: 'scale(.5)', opacity: .8 }, { transform: 'scale(5)', opacity: 0 }], { duration: 520, delay: d + dur, easing: EASE.out, fill: 'both' })), rip);
        }
      } else if (kind === 'reveal') {
        const dx = p.getAttribute('x2') - p.getAttribute('x1'), dy = p.getAttribute('y2') - p.getAttribute('y1');
        A({ clipPath: [Math.abs(dy) >= Math.abs(dx) ? (dy > 0 ? 'inset(0 0 100% 0)' : 'inset(100% 0 0 0)') : (dx > 0 ? 'inset(0 100% 0 0)' : 'inset(0 0 0 100%)'), 'inset(0 0 0 0)'] });
      } else if (kind === 'label') A({ opacity: [0, 1], transform: ['translateY(8px)', 'none'] });
      else if (kind === 'pop') { center('fill-box', 'center'); track(el, p.animate({ opacity: [0, 1], transform: ['scale(.2)', 'scale(1)'] }, { ...o, easing: EASE[p.dataset.ease] || EASE.pop })); }
      else if (kind === 'grow') {
        const og = p.dataset.origin ? p.dataset.origin.split(/[ ,]+/).map(v => v + 'px').join(' ') : p.tagName === 'line' ? p.getAttribute('x1') + 'px ' + p.getAttribute('y1') + 'px' : null;
        center(og ? 'view-box' : 'fill-box', og || 'center'); A({ transform: ['scale(0)', 'scale(1)'] });
      } else if (kind === 'orbit') {
        const t = num(p, 'turn', 360); center('view-box', num(p, 'cx', 0) + 'px ' + num(p, 'cy', 0) + 'px');
        track(el, p.animate([{ transform: 'rotate(0deg)', opacity: 1 }, { transform: 'rotate(' + t * 0.96 + 'deg)', opacity: 1, offset: 0.9 }, { transform: 'rotate(' + t + 'deg)', opacity: 0 }], { ...o, fill: 'both' }));
      } else A({ opacity: [0, 1] });
    });
  }
  const api = (el, delay, dur, easing) => ({ delay, dur, easing, animate: (n, kf, o) => track(el, n.animate(kf, { duration: dur, delay, easing, fill: 'backwards', ...o })), fx: (tag, attrs) => fx(el, tag, attrs) });

  // move: data-at단계에서 data-to 자리로. 최종 위치는 상태로 두고, 그 단계에 앞으로 올 때만 미끄러진다.
  function place(el, now, animate) {
    const at = num(el, 'at', 0), to = at && el.closest('.slide').querySelector(el.dataset.to || null);
    el.style.transform = '';
    if (!at || now < at || !to) return;
    const a = isSvg(el) ? el.getBBox() : el.getBoundingClientRect(), b = isSvg(to) ? to.getBBox() : to.getBoundingClientRect(), k = isSvg(el) ? 1 : ShowMe.scale || 1;
    if (!a.width && !a.height) return;
    const end = 'translate(' + (b.x + b.width / 2 - a.x - a.width / 2) / k + 'px,' + (b.y + b.height / 2 - a.y - a.height / 2) / k + 'px)';
    if (isSvg(el)) { el.style.transformBox = 'view-box'; el.style.transformOrigin = '0 0'; }
    el.style.transform = end;
    if (animate) track(el, el.animate([{ transform: 'none' }, { transform: end }], { duration: num(el, 'dur', DUR.move), delay: num(el, 'delay', 0), easing: EASE[el.dataset.ease] || EASE.io, fill: 'backwards' }));
  }

  // 대리 요소의 sm-shown → .on(보임) .now(지금 단계)
  function sync(s, mode = 'instant') {
    if (!s || !s.dataset.steps) return;
    const now = Math.max(0, ...[...s.querySelectorAll('.step-proxy.sm-shown')].map(p => +p.dataset.n));
    const go = mode === 'step' && now === (s._now || 0) + 1 && !reduce.matches;
    s.classList.toggle('builds-instant', !go);
    s.dataset.now = s._now = now;
    stepsOf(s).forEach(e => {
      const n = num(e, 'step', 0), was = e.classList.contains('on');
      if (!go) stop(e);
      e.classList.toggle('on', n <= now); e.classList.toggle('now', n === now || num(e, 'at', -1) === now);
      if (go && !was && n === now) play(e);
      if (e.dataset.motion === 'move') place(e, now, go && num(e, 'at', -1) === now);
    });
    s.querySelectorAll('.notes [data-note]').forEach(e => e.classList.toggle('now', +e.dataset.note === now));
  }

  const active = () => document.querySelector('.slide.active');
  let fragmentMode = 'step';
  const revealAll = ShowMe.revealAll;
  ShowMe.revealAll = () => {
    const previous = fragmentMode;
    fragmentMode = 'instant';
    try { return revealAll(); } finally { fragmentMode = previous; }
  };

  function start() {
    ShowMe.slides.forEach(prepare);
    document.addEventListener('showme:frag', () => sync(active(), fragmentMode));
    document.addEventListener('showme:change', e => sync(e.detail.el));
    ShowMe.slides.forEach(s => sync(s));
  }
  // scenes.js의 define이 먼저 오도록, 문서 해석이 끝난 뒤 준비한다.
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else queueMicrotask(start);

  document.addEventListener('click', e => {
    if (e.button !== 0 || !e.target.closest('#stage') || String(getSelection())) return;
    if (!e.target.closest('a, button, input, [data-zoom], [data-goto], [data-audio], .player, .tabs, .scroller, .notes')) ShowMe.next();
  });

  window.ShowMeBuilds = { version: 1, MOTIONS, DUR, EASE, define: (name, m) => { custom[name] = m; }, sync: s => sync(s || active()) };
})();
