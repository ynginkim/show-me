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

// 단원 구성은 새 학술 덱에서만 사용한다. 순서는 설정의 문자열 키 순서다.
(() => {
  if (document.documentElement.dataset.layout !== 'sections') return;
  const units = Object.entries(JSON.parse(document.getElementById('showme-config').textContent).sections);
  const slides = document.querySelectorAll('section.slide');
  const number = n => String(n).padStart(2, '0');
  slides.forEach((slide, i) => {
    if (slide.matches('.cover') || slide.querySelector(':scope > .page-number')) return;
    const page = document.createElement('small');
    page.className = 'page-number';
    page.textContent = (i + 1) + ' / ' + slides.length;
    slide.append(page);
    const current = units.findIndex(([id]) => id === slide.dataset.sec);
    if (slide.matches('.agenda, .entry')) {
      const list = document.createElement('ol');
      units.forEach(([, unit], j) => {
        const row = document.createElement('li');
        const label = document.createElement(slide.matches('.entry') && j === current ? 'h1' : 'span');
        if (label.tagName === 'H1') row.setAttribute('aria-current', 'step');
        label.textContent = unit.name;
        row.append(label);
        list.append(row);
      });
      if (slide.matches('.agenda')) slide.querySelector('h2').after(list);
      else slide.prepend(list);
    } else if (current >= 0) {
      const header = document.createElement('header');
      const label = document.createElement('strong');
      header.textContent = number(current + 1) + ' / ' + number(units.length);
      label.textContent = units[current][1].name;
      header.append(label);
      slide.prepend(header);
    }
  });
  document.fonts.ready.then(() => {
    for (const title of document.querySelectorAll("section.slide > h2.t")) {
      title.parentElement.style.setProperty("--body-top", (title.offsetTop + title.offsetHeight + 45) + "px");
    }
    for (const list of document.querySelectorAll('.agenda > ol, .entry > ol')) {
      const agenda = list.parentElement.matches('.agenda');
      const limit = agenda ? 770 : 900;
      const row = Math.min(agenda ? 144 : 110, Math.floor(limit / units.length));
      list.style.setProperty('--row', row + 'px');
      for (let size = agenda ? 48 : 40; size >= 28; size -= 2) {
        list.style.fontSize = size + 'px';
        if (list.offsetHeight <= limit + 4) break;
      }
      if (list.offsetHeight > limit + 4) console.error('목차가 넘칩니다. 단원명을 줄이거나 상위 단원으로 묶으세요.');
    }
  });
})();
