# show-me 공유 계약

이 문서는 HTML 경로의 파일 계약이다. Slidev 정본과 출력은 [Slidev 절차](slidev.md)를 따른다. 공통 계획의 장문 문단 ID는 장 번호와 독립적이다.

여러 leaf가 함께 쓰는 파일과 필드의 정본이다. 출처는 2026-11-25 강의 덱 v2(15장)와 이 저장소의 회귀 검증이다. 한 사례에서만 나온 항목은 "두 번째 사례 확인 전(잠정)"으로 표시한다.

## 덱 프로젝트 파일

| 파일 | 만드는 쪽 | 쓰는 쪽 |
| --- | --- | --- |
| `talk.md` | plan-talk. 목차 기준일 때 [구간별 내용과 자료 역할](../../outline-talk/SKILL.md)을 포함 | build-deck(장 목록·예산), review-talk(목적 대조), check-deck(보고), revise-deck |
| 독립 원고를 쓰는 경우 [의도·원고·대응표](../../plan-talk/references/manuscript.md), [판본 기록](../../check-deck/SKILL.md) | 메인이 제작 전 보존 | plan-talk, build-deck, check-deck. 검토자는 [관점별 입력](../../review-talk/SKILL.md)만 받는다 |
| `canvas.json`(선택) | 사용자 지정본을 읽거나 export-canvas가 [계획을 설정으로 옮김](../../build-deck/references/canvas.md) | export-canvas, check-deck |
| 지도 없는 단일 HTML과 같은 판본의 `shots/` | 기존 검증본 또는 bundle_deck.py와 check-deck | [export-canvas](../../export-canvas/SKILL.md) |
| 지도 포함 HTML(선택) | export-canvas가 새 경로에 생성 | check-deck의 완성본 검사, 발표자 |
| `sources/`(선택) | 사용자 | prepare-media(읽기만) |
| `slides/index.html` | new_deck(템플릿) → build-deck | 브라우저, check-deck. 덱의 정본. 빌드 산출물이 아니다 |
| `slides/deck.css`, `slides/scenes.js` | new_deck(시작본) → build-deck | 브라우저 |
| `slides/engine/show-me.{js,css}` | new_deck(복사) | 브라우저. 덱에서 고치지 않는다 |
| `slides/fonts/` | new_deck | deck.css |
| `slides/media/*`, `slides/media/media.json` | prepare-media, link-lightplay | index.html, check-deck |
| `qa/deck/shots/`, `sheet.png`, `sheet_interactions.png`, `report.md`, `report.json`, `compare/` | check_deck.py | 판정, revise-deck 기준 |
| `제작노트.md` | create-deck·develop-argument 6단계, revise-deck 5단계 | 다음 수정 |

기본 발표본은 `slides/` 폴더다. 단일 파일을 요청한 경우에는 해당 HTML을 전달한다. 지도 포함본도 그 자체로 열리며 편집 정본과 구분한다. 모든 경로는 `slides/` 기준 상대 경로로 쓴다(`file://`로 열기 때문). 다른 컴퓨터에서 열 `file://` 절대 링크는 check-deck이 경고한다.

## 설정 JSON

엔진보다 앞에 둔다. 엔진과 `check_deck.py`가 같은 블록을 읽는다.

```html
<script type="application/json" id="showme-config">
{"title": "…", "length": 1200,
 "sections": {"c": {"name": "01 회사", "short": "회사", "color": "var(--accent)", "budget": 240}},
 "clock": true, "tone": "dark", "stage": [1920, 1080]}
</script>
```

| 필드 | 뜻 | 기본 |
| --- | --- | --- |
| `length` | 강의 길이(초). 구간 예산 합과 슬라이드 예상 합을 대조한다 | 없으면 경고 |
| `sections.<키>` | `name`(상단·타이머 표시), `short`(구간 밖 장에서 타이머가 쓰는 짧은 이름), `color`, `budget`(초) | 없으면 타이머가 시간만 잰다 |
| `clock` | 상단 24시간 시계. 없으면 `data-h`가 있는 장이 하나라도 있을 때 켠다 | 자동 |
| `tone` | `data-tone`이 없는 장의 글자 톤 | `dark` |
| `stage` | 무대 크기. 1920×1080 외는 두 번째 사례 확인 전(잠정) | `[1920, 1080]` |

## 슬라이드 속성

`<section class="slide" …>` 하나가 한 장이다.

| 속성 | 뜻 |
| --- | --- |
| `data-sky` | 무대 배경. 색 또는 그라데이션. `--sky` 변수로도 쓰인다 |
| `data-sky-solid` | `data-sky`가 그라데이션일 때의 단색. 탭·버튼의 반전 글자색과 전체 보기 카드가 쓴다(0.2.0). 없으면 `data-sky` |
| `data-notop` | 이 장에서 상단 바를 숨긴다(0.2.0) |
| `data-clock` | `off`면 이 장에서 시계만 숨긴다(0.2.0) |
| `data-tone` | `dark` 또는 `light`. 글자·선·카드 색 토큰이 바뀐다 |
| `data-h` | 시계 바늘 시각(0~24). 하루의 시간대로 이야기를 이어 갈 때 쓴다. 두 번째 사례 확인 전(잠정) |
| `data-label` | 상단 왼쪽 라벨 |
| `data-sec` | 구간 키(설정 JSON의 `sections`). 없으면 구간 밖(표지·마무리) |
| `data-title` | 전체 보기(G)와 검사 보고의 제목 |
| `data-plan` | 이 장의 예상 시간(초). 구간 예산 대조에 쓴다 |
| `data-shot-wait` | 촬영 전 대기(ms). 들어올 때 움직이는 장면이 끝나는 시간 |
| `data-role` | 학술 덱에서 장의 역할(표지·질문·명제·직관·예시·반례·근거·해석·새 질문·맥락·회수). 엔진은 읽지 않고 `check_deck.py`가 읽는다 |

| `data-step`, `data-at` | 학술 덱(`builds.js`)의 단계 번호. 요소 속성이다. `data-motion` 등 나머지 낱말은 `../build-deck/references/academic.md` |
| `data-steps`, `data-now` | `builds.js`가 장에 적는 단계 수와 지금 단계(읽기 전용). 촬영 도구가 `data-steps`를 읽는다 |

학술 덱은 `<html data-style="academic">`으로 표시한다. 장의 마지막 `<aside class="notes">`는 발표자 노트이고, 덱 CSS가 숨기며 `check_deck.py`의 글자 수에서 빠진다. KaTeX 같은 덱 전용 외부 자산은 `slides/vendor/`에 둔다.

## media.json

`slides/media/media.json`의 `files[]`. `prep_media.py`와 `import_lightplay.py`가 쓰고, 손으로 고치지 않는다.

| 필드 | 뜻 |
| --- | --- |
| `file` | `slides/` 기준 경로 |
| `kind` | `video`, `image`, `thumb`, `poster`, `subtitles` |
| `source`, `source_sha256` | 원본 경로(프로젝트 안이면 상대 경로)와 해시. 원본이 바뀌었는지 판단한다 |
| `share` | `ok` 또는 `onsite-only`(현장에서 보여 줄 수 있지만 공개·예제 재사용 금지) |
| `from`, `lightplay_project` | Lightplay에서 가져온 파일일 때 |
| `cmd` | 만든 명령. 다시 만들 때 그대로 쓴다 |

## 검사 결과

`check_deck.py`의 exit 1은 자동 검사 실패(페이지·콘솔 오류, 없는 파일, 깨진 미디어, 예산 합이 강의 길이 초과, 설정·`data-chap` 형식 오류)다. exit 0은 덱이 좋다는 뜻이 아니다. `report.md`의 경고, 슬라이드 표(화면 밖 요소, 잘린 글자), "눈으로 볼 것", "사람 확인"을 읽는다. 촬영본 비교는 원본끼리도 흔들리는 영역(지연 로딩 썸네일 디코딩, 재생 중 영상 프레임)이 있으므로 차이 그림을 열어 판단한다.
