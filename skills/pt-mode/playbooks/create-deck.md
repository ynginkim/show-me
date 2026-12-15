### 새 강의 자료 만들기

형제 skill 경로는 mode 폴더 기준이다. 원자료(녹화·캡처·링크)에서 출발하든 Lightplay 영상 프로젝트에서 출발하든 이 흐름을 쓴다. 영상 자료가 있으면 2·3단계에서 활용한다. 학술 강의는 논증과 근거, 실제 발화를 계획한다.

1. 발표 형식과 원본 위치를 정하고 도구를 점검한다.
2. 청중과 시간 예산, 장마다 보여 줄 실물을 계획한다.
3. 보여 줄 실물을 모으고 브라우저용으로 바꾼다.
4. 덱 본문과 장면을 쓴다.
5. 전 장을 찍어 검사하고 고친다.
6. 결과물과 사람 확인 요청을 전달한다.

**1.** Read `../resolve-show-me-tools/SKILL.md`. 작업 폴더와 출력 조건으로 형식을 정하고 도구를 확인한다. HTML이면 `preflight.py`를 사용한다. Slidev이면 Read `../resolve-show-me-tools/references/slidev.md`. 자료 위치에 Lightplay의 `project.json`, `timeline.json`, `out/`이 함께 있으면 경로를 기록한다. 처음에는 기획에 필요한 폴더만 준비한다.

**2.** Read `../plan-talk/SKILL.md`. `talk.md`를 쓴다. Lightplay 프로젝트가 있으면 먼저 Read `../link-lightplay/SKILL.md`의 "영상이 이미 말한 것"을 따라 영상의 장면과 메시지를 읽고, 덱은 영상이 말하지 않은 것을 맡게 한다. **principle-show-the-real-thing**으로 장마다 실물과 도식을 고르고, **principle-audience-words**로 제목과 라벨의 말을 고른다. 학술 덱은 plan-talk의 "학술 강의일 때"에 따라 논증 흐름, 장마다 역할·밀도, 발표자 노트를 쓴다. 구간 예산 합이 강의 길이를 넘으면 장을 줄인다. 글자를 줄이거나 말을 빨리 해서 맞추지 않는다. 의도는 mode의 브리프에서 확인했으므로 `talk.md`의 구성·장 목록은 승인을 기다리지 않고 3단계로 간다. 사용자가 계획을 먼저 보자고 명시했을 때만 `talk.md` 요약을 보이고 기다린다.

기획만 요청했다면 요청한 범위에서 끝낸다. Slidev는 이어지는 3~6단계에서 `../resolve-show-me-tools/references/slidev.md`의 제작·검사·전달 절차를 따른다. 다음 세부 명령은 HTML에만 쓴다.

**3.** 계획에 맞게 `new_deck.py`로 새 덱을 만든다. 학술 덱에는 `--style academic`을 붙인다. Read `../prepare-media/SKILL.md`. `talk.md`의 실물 목록대로 원자료를 `slides/media/`로 바꾼다. Lightplay 영상은 `link-lightplay`의 가져오기로 받는다. 공개 범위가 걸린 자료는 `--onsite`로 기록한다. 긴 영상 변환은 백그라운드로 돌리고 4단계를 시작한다.

**4.** Read `../build-deck/SKILL.md`. `talk.md`의 장 목록과 구간 예산을 index.html의 슬라이드와 설정 JSON으로 옮기고, 장면 애니메이션은 scenes.js에 쓴다. 학술 덱은 `../build-deck/references/academic.md` 레이아웃만 쓰고 장마다 `data-role`과 `aside.notes`를 넣는다. 도식은 `talk.md`의 "단계와 움직임" 표대로 `data-step`·`data-motion`으로 한 걸음씩 쌓는다. 낱말에 없는 움직임은 `scenes.js`의 `ShowMeBuilds.define`으로 쓴다. 엔진에 없는 동작은 **principle-content-before-engine**에 따라 scenes.js에 쓰고 제작노트의 "엔진 후보"에 한 줄 남긴다.

**5.** Read `../check-deck/SKILL.md`. 필요한 대본·노트를 확인하고 `check_deck.py`를 돌리고 실패를 고친 뒤 다시 돌린다. 실패 0이 되면 **principle-judge-from-shots**에 따라 `sheet.png`·`sheet_interactions.png`와 글이 많은 장을 원본 크기로 열어 본다. 화면 밖 요소, 잘린 글자, 한 장에 메시지 둘 이상, 맨 뒷줄에서 못 읽을 글자 크기를 고친다. 학술 덱은 보고서의 "학술 덱 검사" 경고를 처리하거나 이유를 제작노트에 남기고, 시트에서 제품 화면 같은 장과 표지 밖의 색을 찾는다. 같은 문제가 두 번 고쳐도 남으면 원인을 내용·엔진·미디어 중 어디에 둘지부터 다시 정한다. 실패 0, 경고 처리, 시트 열람이 끝나면 멈춘다.

**6.** 프로젝트에 `제작노트.md`를 쓴다: 결과물 경로, 엔진 버전, 장 수와 구간 예산, 다시 만드는 명령(`new_deck.py`, `prep_media.py`, `import_lightplay.py`, `check_deck.py`), 현장 전용 자료 목록, 적용한 principle과 바뀐 결정, 엔진 후보, 사람 확인 항목. 보고는 결과물부터 쓰고 자동 검사·에이전트가 본 것·사람이 판정할 것을 나눈다. mode에 적힌 현장 확인 항목을 요청한다. 촬영본처럼 다시 만들 수 있는 파일의 정리는 작업 폴더 정책을 따르고, 사용자 확인 없이 지우지 않는다.
