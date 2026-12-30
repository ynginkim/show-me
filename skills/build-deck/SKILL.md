---
name: build-deck
description: "talk.md와 준비된 미디어로 덱의 index.html 슬라이드·설정 JSON, deck.css 테마, scenes.js 장면을 쓰는 기술. 엔진 API와 부품 목록을 소유한다. 새 덱 작성과 장 수정에 쓴다."
disable-model-invocation: true
---

# 덱 만들기

Read ../resolve-show-me-tools/SKILL.md

목차 기준이면 `talk.md` 또는 합의한 목차에서 해당 구간이 맡은 설명과 꼭 남길 관계를 먼저 읽는다. 가장 중요한 대목과 앞뒤 장을 실제 화면 문구로 시험한다. 제목과 본문에서 주장·근거·필수 조건을 찾아낼 수 있는지 확인한 뒤 나머지에 적용한다. 장표만 배포하는 판에서는 노트 없이 확인한다. 원고가 없는 경우에는 설명 요점을 노트로 남긴다.

독립 원고가 있으면 `talk.md`의 문단·장·단계 대응을 읽고 지정한 시안 또는 장만 만든다. 먼저 보이는 내용과 해당 문단의 발견을 대조한다. Read `../principle-weight-by-purpose/SKILL.md`. **principle-weight-by-purpose**에 따라 표현을 고르고 어긋나는 부분과 근거를 돌려준다. 원고·의도는 읽기 전용이다. 노트는 문단 ID와 발화 그대로 옮긴다. 화면을 나눠 만들 때도 원고는 분담하지 않는다.

Slidev를 선택했다면 Read `../resolve-show-me-tools/references/slidev.md`. 이 문서의 HTML 전용 파일 경로와 명령은 건너뛰고 해당 단계의 공통 기준만 적용한다.

입력은 `talk.md`, `slides/media/`와 `media.json`, 새 덱 템플릿이나 기존 `slides/`다. 결과는 고친 `slides/index.html`, `deck.css`, `scenes.js`와 엔진 후보 메모다. `slides/engine/`은 고치지 않는다. 직접 불러도 같다.

Read `references/components.md`. 엔진이 해석하는 속성, 부품, `ShowMe` API가 거기 있다. 학술 덱(`<html data-style="academic">`)이면 Read `references/academic.md`도 읽고, 그 문서의 레이아웃·수식·도식·노트 규칙이 아래 3·4·6·7단계의 시작 테마 부품보다 먼저다.

Read `../principle-content-before-engine/SKILL.md`, Read `../principle-audience-words/SKILL.md`. **principle-content-before-engine**, **principle-audience-words**를 적용한다.

캔버스가 계획된 HTML도 먼저 원래 순서로 재생되는 덱을 완성한다. `data-sec`와 `data-title`을 장 목록과 대조한다. 본문에 지도 진입 버튼을 넣을 때만 Read `references/canvas.md`. 일반 HTML에서도 작동하는 기존 링크를 보존한다.

## 실시간 강의

청중 휴대폰 참여가 필요한 HTML이면 Read `../resolve-show-me-tools/live/README.md`. 새 덱 생성 시 `--live`를 붙인다. 기존 덱은 사본과 키 충돌을 확인하고 두 자원만 연결한다. 계획에 문항, 공개할 문구, 응답 시간과 마감 후 설명을 적는다. 각 장의 공개용 본문과 설문 JSON을 작성하고 리허설로 마감 순서를 확인한다. 발표자 주소와 생성 키를 덱에 넣지 않는다.

## 절차

1. **설정 JSON.** `talk.md`의 강의 길이와 구간 예산을 `#showme-config`의 `length`, `sections`로 옮긴다(초 단위). 구간 색은 deck.css의 토큰을 `var(--…)`로 가리킨다.
2. **장.** `talk.md`의 장 목록 순서대로 `<section class="slide">`를 쓴다. 장마다 `data-sec`, `data-title`, `data-plan`(예상 초)을 넣는다. 배경 `data-sky`와 톤 `data-tone`은 장의 성격(실물이 밝은 문서면 light, 영상·도식이면 dark 등)으로 정하고, 시간대로 이야기를 잇는 강의면 `data-h`로 시계를 움직인다.
3. **배치.** 실물이 있는 장은 왼쪽 글(`.rail`) + 오른쪽 실물(`.stage`)을 기본으로 한다. 실물 부품은 components.md에서 고른다: 녹화는 `.player`(세로) 또는 `.player[data-shape=wide]`, 긴 캡처는 `.scroller`, 여러 실물은 `.tabs`, 확대는 `data-zoom`, 이야기 이동은 `data-goto`, 처음부터 틀 영상은 `data-autoplay`.
4. **글.** 제목은 한 문장, 3줄 이하. 본문 글자는 20px 이상(1920×1080 기준), 장마다 메시지 하나. 내부 이름 대신 청중의 말(**principle-audience-words**). 원문을 보여 줘야 하면 `<details>`로 접는다. 출처·날짜는 `.kicker`나 `.src`에 짧게.
5. **장면.** 도식과 애니메이션은 scenes.js에 `ShowMe.scene(대상, { init, enter, leave })`로 쓴다. 들어올 때 움직이는 장면이 있으면 그 장에 `data-shot-wait`(끝나는 ms + 여유)를 넣는다. 엔진에 없는 동작이 필요하면 scenes.js에 쓰고, 다른 덱에서도 쓸 것 같으면 `제작노트.md`의 "엔진 후보"에 한 줄 남긴다(**principle-content-before-engine**).
6. **테마.** 색·글꼴·레이아웃 부품은 deck.css에서 고친다. 엔진 토큰(`--accent`, `--accent-ink`, `--accent-soft`, `--clock-hand`, `--night`, `--sans`, `--mono`)을 덮어써 엔진 부품의 색을 맞춘다.
7. **표지.** 표지에는 강의 제목, 구간과 예산, 키 안내(`.keys`)를 둔다. 발표자가 키를 잊었을 때 표지에서 확인한다.

## 나눠 만들기

장이 많으면 구간마다 하위 agent에 나눠 맡길 수 있다. 먼저 전체 편집자가 구간별 목적, 비교 기준 또는 원문의 전개, 포함·제외할 내용과 예상 시간을 정해 함께 넘긴다. 담당자는 주장과 자료가 어긋나거나 구간 예산을 넘으면 그 차이를 돌려준다. 합친 뒤 앞뒤 연결과 중복, 실제 비중은 전체 편집자가 다시 확인한다. 설정 JSON, deck.css 토큰, 장 번호를 공유하고, 각 agent는 자기 구간의 `<section>`과 scenes.js 블록만 쓴다. index.html과 scenes.js의 합치기는 현재 세션이 맡는다.

## 돌려주는 것

바뀐 파일, 장 수와 구간별 `data-plan` 합, scenes.js에 쓴 장면 목록, 엔진 후보, 확인하지 못한 시각(장 시작점 등).
