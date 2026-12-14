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
})();
