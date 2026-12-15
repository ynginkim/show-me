/* 학술 덱의 장면 스크립트. 엔진은 고치지 않고 여기서 더한다.
 *   ShowMe.scene('#id 또는 슬라이드 번호', { init(el, slide) {}, enter(el, slide) {}, leave(el, slide) {} })
 * 아래 두 동작(수식 그리기, 발표자 노트 펼치기)은 학술 덱 공통의 덱 내용이다. 엔진 후보로만 기록한다(principle-content-before-engine). */
(() => {
  // 수식: KaTeX가 있으면 $$…$$(블록)와 \(…\)(줄 안)를 그린다. 없으면 원문 그대로 남는다(촬영본에서 보인다).
  if (window.renderMathInElement) {
    renderMathInElement(document.body, {
      delimiters: [{ left: '$$', right: '$$', display: true }, { left: '\\(', right: '\\)', display: false }],
      ignoredClasses: ['notes'], throwOnError: false, strict: 'ignore',
    });
  }
  // 발표자 노트: N으로 지금 장의 aside.notes를 화면 아래에 펼치고 접는다.
  document.addEventListener('keydown', e => {
    if (e.key.toLowerCase() === 'n' && !e.metaKey && !e.ctrlKey && !e.altKey) document.documentElement.classList.toggle('show-notes');
  });

  // 덱만의 움직임(ShowMeBuilds.define): 원 둘레에 눈금 N개를 남기며 도는 표시. 4장의 "× 50"이 쓴다.
  //   <g data-motion="ticks" data-n="50" data-cx data-cy data-r data-len data-turn data-delay data-dur>
  // init이 눈금을 만들어 두므로 촬영·인쇄·뒤로 가기에서도 보이고, play는 눈금을 차례로 그리기만 한다.
  if (window.ShowMeBuilds) ShowMeBuilds.define('ticks', {
    init(g) {
      const d = k => +g.dataset[k], n = d('n'), turn = d('turn') || 360;
      for (let i = 0; i < n; i++) {
        const a = i * turn / Math.max(1, n - 1) * Math.PI / 180, x = Math.sin(a), y = -Math.cos(a);
        const t = document.createElementNS('http://www.w3.org/2000/svg', 'line');
        [[d('cx') + d('r') * x, d('cy') + d('r') * y], [d('cx') + (d('r') + d('len')) * x, d('cy') + (d('r') + d('len')) * y]]
          .forEach(([px, py], j) => { t.setAttribute('x' + (j + 1), px.toFixed(1)); t.setAttribute('y' + (j + 1), py.toFixed(1)); });
        t.setAttribute('class', 'ink'); g.appendChild(t);
      }
    },
    play(g, t) {
      const ls = [...g.children];
      ls.forEach((l, i) => t.animate(l, { opacity: [0, 1] }, { delay: t.delay + i * t.dur / Math.max(1, ls.length - 1), duration: 170 }));
    },
  });
})();
