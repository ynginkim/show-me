# 변경 기록

## Unreleased

- HTML 덱에 선택형 실시간 설문과 청중용 현재 장, 리허설, 종료 보고서를 추가했다. 새 덱은 `new_deck.py --live`로 시작한다.

- 기존 프로젝트의 `show-me-mode` 교체 절차를 README에 추가했다. CI에서 이전 설치본을 업데이트하고 양쪽 스킬 경로와 잠금 파일을 검사한다.

- `pt-mode`에서 장별 개요와 독립 원고의 경로를 나눴다. `outline-talk`는 전체와 구간의 목적, 저자의 논리와 사례의 역할을 따로 정한다. `review-talk`는 원고가 없어도 목차와 화면의 의미를 대조한다.

- 지도 내보내기를 `export-canvas`로 분리하고 세 제작 절차에 입력 검사와 완성본 검사를 연결했다. 설정만 고치면 같은 판본의 입력을 재사용한다. 전 장 검사 실패와 깨진 미디어, 발표 설정 불일치는 내보내기 전에 알린다.

- `pt-mode`에 관점부터 세우는 `develop-argument`를 추가했다. 전면 재기획과 부분 수정을 구별하고 독립 원고에서 출발한다. `review-talk`로 실제 전달과 최초 의도를 대조하고 `talk_basis.py`로 제작 전후의 기준 변경을 확인한다.
- 발화 문단이 한 줄로 합쳐져 ID가 사라진 경우도 `check_notes.py --script`에서 감지한다.

- HTML 덱에 선택형 캔버스 목차를 추가했다. 전 장 촬영본에서 축소판을 만들고 기존 덱에 파트와 전환 지점을 지정한 별도 HTML을 내보낸다.

- 강의·발표의 진입점을 `show-me-mode`에서 `pt-mode`로 변경했다. 기존 HTML 엔진과 덱은 유지한다.
- Slidev가 준비된 작업공간에서는 Markdown 정본과 루트 CLI로 발표를 만들고 수정할 수 있다. HTML 검사기는 장이 없는 입력을 거부한다.
- 대본 우선 기획, 고정 문단 ID와 리허설 기록, 두 형식의 노트 대조 도구를 추가했다.

- 학술 모드에 단계 쌓기와 움직임을 더했다(사용자: "시각적인 자료는 단순하게, 색깔도 제한적으로, 개념만 충실하게, 애니메이션으로 흐름을 읽기 쉽게").
  - 템플릿: `assets/template-academic/builds.js`·`builds.css`. `data-step="N"`으로 한 걸음씩 쌓고(→·Space·클릭 앞으로, ← 뒤로), `class="f"`는 지금 단계일 때만 빨강, `data-past="dim"`, 노트 `data-note`. 엔진은 0.2.0 그대로이고 장마다 보이지 않는 `data-frag` 대리 요소로 엔진의 차례 나타나기를 쓴다.
  - 움직임 낱말(`data-motion`, 기하 원형만): draw, extend, sweep, fall(빛 알갱이와 물결), radiate, grow, pop, orbit, move(`data-to`·`data-at`). 시간은 `data-delay`·`data-dur`·`data-ease`(out·io·lin·pop 토큰). 앞으로 한 단계일 때만 재생하고, 뒤로·다시 들어오기·revealAll(인쇄·촬영)·동작 줄이기에서는 최종 상태.
  - 덱만의 움직임: `scenes.js`의 `ShowMeBuilds.define(name, { init, play })`. 예제 덱의 눈금(`ticks`)이 이것을 쓴다.
  - `new_deck.py --style academic`이 두 파일을 복사한다.
  - `check_deck.py`: 요소가 셋 이상인 도식에 단계 없음, 단계 번호 빈틈, 바깥보다 빠르거나 같은 안쪽 단계, 모르는 `data-motion`을 경고하고, 학술 덱은 단계마다 찍는다(`shoot.mjs --steps`, `sheet_steps.png`).
  - `bundle_deck.py`: 덱을 인터넷 없이 열리는 HTML 한 파일로 묶는다(본문 글꼴은 쓰는 글자만).
  - 수식이 있는 단일 HTML에서도 이미지를 확대할 수 있다. 번들에 넣지 못한 로컬 이미지와 CSS 파일 참조, 글꼴은 경로와 함께 오류로 보고한다.
  - 이동 중에 이전 단계로 돌아가거나 장을 떠나면 남은 움직임을 취소한다. 마지막 단계 하나만 남았을 때도 전체 공개는 즉시 끝난다.
  - 문서: `academic.md`에 원칙(안무, 시간·easing 토큰, 빨강은 초점을 따라감, 최종 상태만으로 읽힘)과 낱말 표, plan-talk에 장마다 단계·움직임 표.
  - 예제 덱 3·4·6·8장을 단계와 움직임으로 다시 그렸다. 시험: `scripts/test_builds.mjs`(브라우저)와 `test_tools.py` 학술 시험.

- 지니의 PR #1 리뷰 두 가지를 고쳤다.
  - `new_deck.py`: `curl`이 없거나 내려받기에 실패해도 학술 덱을 수식 없이 만든다(`--no-math`와 같은 결과). 실패하면 일부만 남은 `slides/vendor/katex/`를 지운다. 설치 완료 판단은 `katex.min.js`·`katex.min.css`·`auto-render.min.js`와 woff2 글꼴이 모두 있을 때만 한다.
  - `check_deck.py`: 슬라이드가 닫히면 학술 덱 집계를 끝낸다. 마지막 장 뒤의 페이지 푸터 같은 슬라이드 밖 요소는 어느 장의 글자 수·출처 판정에도 들어가지 않는다.
  - `test_tools.py`에 시험 4건을 더했다.

- 학술 모드 기본 모양을 바꿨다(2026-12-14 사용자 결정: 산세리프 + 빨강 강조 하나).
  - 글꼴: Noto Serif KR 대신 Pretendard(기본 덱과 같음). `new_deck.py --style academic`은 세리프 글꼴(약 15 MB)을 더 받지 않는다.
  - 색: 남색 표지(`--cover: #17324d`)를 없애고 표지도 흰 바탕으로 했다. 강조색은 빨강 하나(`--mark: #d2222f`, 참고 영상 화면에서 잰 값)이고, 표지 제목 위 짧은 선, 한 단어, ✕ 판정, 도식의 한 요소에만 쓴다.
  - `academic-taste.md`의 세리프 선호는 원문 그대로 두고, `academic.md`에 이 결정이 그보다 앞선다고 적었다.

- 학술 강의 모드(`academic`)를 더했다. 소스 버전 0.2.0-dev.
  - 라우팅: `show-me-mode`의 "스타일" 표가 학술 강의·수업·세미나·논문 발표나 명시 요청이면 `academic`, 그 밖에는 기존 `show-me`를 고른다. 이미 만든 덱은 `<html data-style="academic">`으로 알아보고 스타일을 바꾸지 않는다. playbook은 그대로 두고 단계에 학술 분기를 적었다.
  - 계획: plan-talk에 "학술 강의일 때"와 `references/argument-template.md`. 목차 대신 질문 → 직관 → 예시 → 반례 → 새 질문 → 회수의 논증 흐름, 장마다 역할·생각 한 걸음·밀도, 장마다 `[n]` 발표자 노트.
  - 덱: `new_deck.py --style academic [--no-math]`와 `assets/template-academic/`(흰 바탕, 처음에는 Noto Serif KR·남색 표지, 위 변경으로 산세리프·빨강 강조 하나, 레이아웃 cover·center·question·statement·big·prose·evidence·source·split·timeline·rule-code·var, 얇은 회색 선 SVG 도식). KaTeX 0.16.22를 npm 묶음에서 `slides/vendor/katex/`로 받고, 못 받으면 수식 블록을 뺀다. 발표자 노트는 `aside.notes`이고 N으로 펼친다(덱 scenes.js. 엔진은 그대로 0.2.0).
  - 규칙: build-deck의 `references/academic.md`와 사용자 취향 문서 `references/academic-taste.md`(원문, 규칙 아님).
  - 검사: `check_deck.py`가 학술 덱에 취향 경고(실패 아님)와 "학술 덱 검사" 표를 더한다. 제품 UI class·그림 문자, 출처 줄 없는 근거 장, 역할·노트 없는 장, 같은 밀도 네 장 연속, 성긴 장이나 빽빽한 장이 없음.
  - 예시: `examples/academic-deck`(10장, 에라토스테네스의 측정, 퍼블릭 도메인 지도 1장)와 README 시트 `assets/academic-deck.jpg`. `test_tools.py`에 학술 시험 5건.

- README를 하네스 패밀리 형식(배너, 이름의 유래, 사용법, Lightplay와 함께, 출처, 기여와 버전)으로 다시 썼다. 배너는 Codex 내장 이미지 생성(`tools/art/`)으로 만들었다.
- 커뮤니티·릴리스 문서를 더했다: CONTRIBUTING, CODE_OF_CONDUCT, SECURITY, SUPPORT, RELEASING, THIRD_PARTY.
- 엔진 0.2.0. 두 번째 사례(2026-11-26 메이킹 강의 덱)가 실제로 쓴 기능을 올렸다.
  - 올린 기능: 차례로 나타나기(`data-frag`, 같은 값은 함께), 소리 버튼(`data-audio`), B 화면 끄기, Shift+T 타이머 0으로와 전체 경과, 그라데이션 하늘의 단색(`data-sky-solid`), 장별 상단 바·시계 숨기기(`data-notop`, `data-clock="off"`).
  - 촬영과 API: 촬영은 차례로 나타나는 요소를 모두 펼쳐 찍고, `check_deck.py --frags`는 펼치기 전 상태도 찍는다. API에 `ShowMe.revealAll`·`stopAudio`·`resetTimer`, `showme:frag` 이벤트를 더했다.
  - 색: `--ink2`·`--ink3`·`--line`을 `--ink-l`·`--ink-d`에서 만들고, `--letterbox`·`--overlay` 토큰을 더했다. 기본값은 0.1.0과 같고, 시작 테마는 무채색으로 둔다.
  - v2 회귀는 원본과 같다(흔들림 영역 제외). 샘플 덱은 보조 글자색만 최대 채널 차이 15로 바뀌었다.
  - 두 번째 사례(메이킹 강의 덱)를 맥락 없는 하위 에이전트가 이 엔진으로 옮겼다. 정지 화면 25장과 크게 보기가 원본과 픽셀 동일했다. 그 시험에서 찾은 `check_deck.py`의 `data-audio` 파일 검사 누락을 고쳤고, `[data-zoom]` 커서와 전체 보기 글자색 토큰, `--frags` 명령 문서를 더했다.
- 브리프에서 의도와 계획을 나눴다. 의도(청중, 전할 것, 강조할 것·뺄 것, 공개 범위)만 확인하고, 구성·장 목록은 승인받지 않고 정한다. 사용자가 계획을 먼저 보자고 할 때만 보이고 기다린다.

## 0.1.0-dev (2026-11-26)

- 처음 만듦. meta-harness `design-skillset` 흐름으로 설계했다.
- mode 1(`show-me-mode`), playbook 2(`create-deck`, `revise-deck`), skill 6, principle 4.
- 공통 엔진 0.1.0: 2026-11-25 강의 덱 v2의 스크립트에서 넘김·타이머·탭·스크롤·확대·플레이어·전체 보기·키보드를 떼어 내고, 그 강의의 장면은 덱 쪽 장면 훅으로 옮겼다. 엔진이 만드는 요소는 `sm-` 접두사. 가로 영상 플레이어와 진입 시 자동 재생을 더했다(잠정).
- 도구: `preflight.py`, `new_deck.py`, `prep_media.py`, `import_lightplay.py`, `check_deck.py`, `shoot.mjs`, `compare_shots.py`.
- 검증: v2 15장 회귀, 도구 테스트 14건, 구조 검사, 설치 smoke.
