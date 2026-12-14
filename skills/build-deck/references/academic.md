# 학술 강의 덱(academic)

`new_deck.py --style academic`으로 만든 덱(`<html data-style="academic">`)의 레이아웃, 수식, 도식, 발표자 노트 규칙이다. 엔진·키·플레이어는 기본 덱과 같고(`components.md`), 달라지는 것은 계획 방식과 시작 테마다. 계획은 `../plan-talk/references/argument-template.md`를 따른다.

## 기본 덱과 다른 점

| 항목 | 기본(show-me) | 학술(academic) |
| --- | --- | --- |
| 계획 | 구간과 장마다 보여 줄 실물 | 논증 흐름. 장마다 역할(질문·명제·직관·예시·반례·근거·해석·새 질문·맥락·회수)과 생각 한 걸음 |
| 바탕과 색 | 흰 장과 검은 장, 녹색·주황 강조 | 흰 바탕, 검은 세리프 글, 얇은 회색 선. 색은 표지에만(`--cover`) |
| 보여 줄 것 | 녹화·캡처·링크 | 원문 그림·표·인용, 수식, 얇은 선 도식 |
| 노트 | `talk.md` | 장마다 `aside.notes` 한 문단과 `talk.md`의 같은 문단 |
| 검사 | 자동 검사, 시트 | 위에 더해 학술 덱 취향 경고(아래 "검사") |

학술 덱에서 "실물"은 원문이다(**principle-show-the-real-thing**). 논문의 그림, 원 자료의 표, 인용문 캡처를 먼저 고르고, 원문에 없는 관계(비례, 순서, 갈림)만 도식으로 그린다.

## 레이아웃

1920×1080 기준이다. 이름은 저장소 소유자의 2026년 학술 강의 덱(Slidev)에서 쓰던 class 이름을 옮겼다.

| class | 쓰는 장 | 마크업 |
| --- | --- | --- |
| `.cover` | 표지. 색을 쓰는 유일한 장 | `section.slide.cover[data-sky="#17324d"][data-tone=dark][data-notop]` 안에 `.cover-text` > `.kicker`, `h1`, `.byline` |
| `.center` > `.question` | 질문 한 문장(성긴 장) | `<div class="center"><p class="question">…?</p></div>` |
| `.center` > `.statement` | 명제·회수 한 문장 | 아래에 `<p class="muted">` 한 줄까지 |
| `.center` > `.big` | 숫자 하나, 단어 하나 | |
| `h2.t` | 왼쪽 위 작은 제목 | 설명·근거 장의 첫 줄 |
| `.prose` | 왼쪽 정렬 설명과 수식(빽빽한 장) | 문단 2~3개, `.math` 블록. 넓게는 `.prose.wide`, 오른쪽에 도식을 둘 때는 `.prose.narrow` + `figure.side` |
| `.evidence` | 근거: 원문 그림 + 짧은 주장 | `<figure><img …></figure>` + `.evidence-copy` > `.claim`, `.muted`. 같은 장에 `.source` |
| `.source` | 화면 아래 출처 한 줄 | 근거 장에는 반드시. 저자, 제목, 연도, 쪽 또는 라이선스 |
| `.split` | 두 입장·두 모형을 나란히 | `<div class="split"><div><h3>…</h3><p>…</p></div><div>…</div></div>`. 칸 사이는 얇은 세로선 |
| `.timeline` | 연대 3~5개 | `<ol class="timeline"><li><span class="y">연도</span><p>일</p></li></ol>` |
| `.rule-code` | 규칙·정의·코드 한 덩어리 | 왼쪽 굵은 선 하나와 고정폭 글 |
| `.muted`, `.kicker` | 보조 글, 위 작은 글 | |
| `.var` | 수식 속 변수를 테두리 상자로 | `<span class="var">p</span> × <span class="var">q</span>` |
| `.yes`, `.no` | 판정 한 단어(✓, ✕) | `.no`만 `--mark` 색 |
| `.mark` | 한 장에 한 단어까지 강조 | 쓰지 않아도 된다 |

한 장의 요소를 차례로 보일 때는 엔진의 `data-frag`를 쓴다(한 생각을 쌓아 가는 장. 예: 식의 왼쪽, 다음 → 에 오른쪽).

## 수식

KaTeX(MIT)를 `slides/vendor/katex/`에 둔다. `new_deck.py --style academic`이 npm 묶음에서 복사하고, 시작 scenes.js가 `renderMathInElement`로 그린다. 블록은 `<div class="math">$$ … $$</div>`, 줄 안은 `\( … \)`. 수식 안의 한국어는 `\text{…}`로 감싼다. KaTeX를 받지 못했거나 `--no-math`면 index.html에서 KaTeX 블록이 빠지고 수식은 원문으로 남는다(촬영본에서 보인다).

## 도식

도식은 `svg.diagram` 안에 그린다. 선은 회색 2px(`--figure`), 강조할 선만 `class="ink"`(검정), 점은 `class="dot"`. 글은 `<text>`(세리프), 작은 설명은 `<text class="s">`. 채운 도형, 그림자, 그라데이션, 색은 쓰지 않는다. 비율을 과장했으면 그림 안에 "과장해 그림"이라고 적는다.

## 색과 글꼴

- 글은 Noto Serif KR(SIL OFL, `new_deck.py`가 복사하거나 내려받음, 약 15 MB). 작은 라벨·출처·노트는 Pretendard.
- 색은 표지(`--cover`)에만. 엔진 강조 토큰(`--accent`)도 검정으로 덮어 재생 막대와 전체 보기가 색을 내지 않게 한다.
- 영상 강의처럼 산세리프로 가려면 deck.css의 `--serif`를 `var(--sans)`로 바꾼다. 표지 밖에 색 하나를 허용할지는 덱마다 정하고 `제작노트.md`에 적는다.

## 발표자 노트

장마다 `<aside class="notes">[n] …</aside>`를 장의 마지막에 둔다. `[n]`은 장 번호이고, 문단은 그 장에서 실제로 말할 문장이다(요약 아님). 같은 문단을 `talk.md`의 "발표자 노트"에도 둔다. 화면에는 숨어 있고 N을 누르면 아래에 펼쳐진다(시작 scenes.js). 촬영에는 나오지 않는다. 장 번호가 바뀌면 `[n]`도 고친다.

## 쓰지 않는 것

제품 화면처럼 보이게 하는 부품은 학술 덱에 쓰지 않는다: 카드 격자, 알약 라벨(`.chip`), 배지, 장식 아이콘, 그림 문자, 둥근 그림자 상자, 여러 강조색, 항목이 많은 글머리표. 내용상 필요한 기호(자물쇠, 사람 윤곽처럼 도식의 일부)는 얇은 선 SVG로 그린다.

## 밀도 리듬

한 문장만 있는 성긴 장(질문·명제·회수)과 근거·수식이 빽빽한 장을 번갈아 둔다. 같은 밀도가 네 장 넘게 이어지면 청중이 쉬거나 따라잡을 자리가 없다. 빽빽한 장도 생각은 한 걸음이다.

## 검사

`check_deck.py`는 학술 덱에 다음을 경고한다(실패가 아니다): 제품 UI class(card, chip, pill, badge, tag, icon, emoji)와 그림 문자, 출처 줄 없는 근거 장, `data-role`이나 노트가 없는 장, 같은 밀도 네 장 연속, 성긴 장이나 빽빽한 장이 하나도 없음. 보고서의 "학술 덱 검사" 표에 장마다 역할, 글자 수, 밀도가 있다. 판정은 촬영본으로 한다(**principle-judge-from-shots**).

## 취향 문서

사용자의 학술 발표 취향은 `academic-taste.md`에 원문 그대로 있다. 규칙이 아니라 참고해서 판단하는 기준이다. 이 문서의 레이아웃과 경고가 취향과 부딪히면, 주제의 논리와 발표 흐름에 더 맞는 쪽을 고르고 `제작노트.md`에 이유를 남긴다.

## 참고한 것

- 저장소 소유자의 2026년 학술 강의 덱(Slidev markdown): 레이아웃 이름과 `[n]` 발표자 노트 형식. 강의 내용은 옮기지 않았다.
- 강의형 영상의 흰 바탕 설명 그래픽(AI Frontier Korea EP.126, 17:00~18:30 장면을 보고 적음. 화면은 저장소에 넣지 않았다): 왼쪽 위 작은 굵은 제목, 넓은 여백, 검은 선 그림과 빨강 한 가지 강조, 변수를 테두리 상자에 넣은 식(`.var`), ✓·✕ 판정과 얇은 세로 구분선, 한 장에 요소를 차례로 더하기. 영상의 글꼴은 산세리프다(위 "색과 글꼴"의 변형).
