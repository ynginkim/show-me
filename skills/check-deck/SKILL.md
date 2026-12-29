---
name: check-deck
description: "덱의 전 장과 상호작용 화면을 1920×1080으로 찍고, 오류·없는 파일·깨진 미디어·시간 예산·화면 밖 요소·잘린 글자를 검사해 시트와 보고서, 수정 전후 비교를 돌려주는 기술."
disable-model-invocation: true
---

# 덱 검사

Read ../resolve-show-me-tools/SKILL.md

Slidev를 선택했다면 Read `../resolve-show-me-tools/references/slidev.md`. 이 문서의 HTML 전용 파일 경로와 명령은 건너뛰고 해당 단계의 공통 기준만 적용한다.

입력은 덱 프로젝트(또는 `slides/` 폴더), 선택으로 기준 촬영본 폴더와 상호작용 목록이다. 결과는 `qa/deck/`의 촬영본, `sheet.png`, `sheet_interactions.png`, `report.md`·`report.json`, (기준이 있으면) `compare/`와, 에이전트가 직접 본 장과 발견이다. 판정 근거와 결함을 반환한다. 덱 파일을 수정하거나 납품본을 생성하지 않는다.

Read `../principle-judge-from-shots/SKILL.md`. **principle-judge-from-shots**를 적용한다.

## 원고 기준 기록

독립 원고를 기준으로 제작할 때 쓴다. `D`는 adapter의 scripts 경로다. `INTENT`는 발표자의 말과 기준, `SCRIPT`는 장표 제작 전의 전체 발화다. 한 문서라면 해당 구역을 각각 내보낸다. 원본과 이력은 프로젝트의 비공개 영역에 보존한다. `BASIS`는 이 판에 처음 쓸 JSON 경로다.

```bash
python3 "$D/talk_basis.py" record "$INTENT" "$SCRIPT" "$BASIS"
```

기록 시각과 두 입력의 SHA-256, 문단 순서를 남긴다. 원문을 저장하거나 덮어쓰지 않는다. 재개·수정 전후에는 같은 경로와 판본으로 다음을 실행한다.

```bash
python3 "$D/talk_basis.py" verify "$INTENT" "$SCRIPT" "$BASIS"
```

다르면 원래 판본과 승인된 변경 이력을 대조한다. 정당한 개정은 이전 판을 보존하고 새 경로에 기록한다. 오류를 없애려고 덱에서 원고를 다시 뽑거나 기준을 교체하지 않는다. 이 검사는 기록 당시와의 일치만 확인한다. 작성 순서는 이력과 함께 보고, 목적 달성은 `review-talk`의 관찰로 판단한다.

## 대본 검사

`check_notes.py`의 실제 경로는 `D` 아래다. HTML과 Slidev 모두 원본에서 노트 본문과 ID를 추출한다. 결과는 장별 ID·글자 수·공백을 정규화한 해시이며 대사 원문은 저장하지 않는다. 수정 전과 후의 결과를 서로 다른 파일로 보존한다.

```bash
python3 "$D/check_notes.py" "$ENTRY" --out "$BEFORE"
python3 "$D/check_notes.py" "$ENTRY" --baseline "$BEFORE" --out "$AFTER"
```

- ENTRY는 HTML 원본 또는 Slidev Markdown이다. Slidev는 루트 parser를 사용한다. 모든 장에 대사가 필요할 때만 `--require-all`을 붙인다.
- [숫자]로 시작하는 문단을 비교한다. 빈 번호를 채우지 않는다. 중복 번호·내용 없는 번호는 실패다. `--baseline`은 위치·순서·장 수를 유지하는 수정에 사용한다. changed_slides와 실제 요청을 대조한다. 순서를 바꾸는 작업은 새 위치와 기존 ID를 직접 대조한다.
- 전체 대본이 별도 파일에 있다면 대사만 있는 [숫자] 형식의 파일을 `--script`로 주어 본문·순서를 비교한다. 일부 발췌나 계획 표는 전체 대본으로 넣지 않는다. 일반 글자 수에는 표식과 지시문이 섞일 수 있으므로 발화 시간은 직접 보정한다.
- 독립 원고가 있으면 `python3 "$D/check_notes.py" "$ENTRY" --script "$SCRIPT" --out "$AFTER"`로 확인한다. 선택 부록까지 별도 발화가 있으면 선행 원고와 부록 원고를 대응표 순서로 조합해 비교한다. 전체를 구성할 수 없으면 비교 가능한 문단만 직접 대조하고 범위를 밝힌다. 결과의 장별 ID와 계획표, 장별 시간과 본문 예산 합도 따로 확인한다.

## HTML 실행

기존 촬영·보고서가 있으면 아래 명령에 `--out`으로 새 검사 경로를 지정한다. 기본 경로에서 다시 실행하면 이전 촬영본이 교체된다.

```bash
python3 $D/check_deck.py <프로젝트>                                   # 정적 검사 + 촬영 + 시트 + 보고서
python3 $D/check_deck.py <프로젝트> --baseline <기준 폴더>/shots        # + 수정 전후 비교
python3 $D/check_deck.py <프로젝트> --actions <actions.json>          # + 정해 둔 상호작용 촬영
python3 $D/check_deck.py <프로젝트> --frags                           # + 차례로 나타나는 장의 펼치기 전 상태(sNN_a.png)
python3 $D/check_deck.py <프로젝트> --no-shoot                        # 촬영 도구가 없을 때 정적 검사만
```

15장 덱의 촬영·검사는 이 저장소의 측정에서 약 1분이었다. 일부 장만 찍지 않고 전 장을 찍는다(`--only`는 원인을 좁힐 때만).

자동 상호작용은 전체 보기, 탭이 둘 이상인 장의 2번 탭, 플레이어가 있는 장의 2번 장(chapter)이다. 그 밖에 시연할 동작(특정 버튼, 확대 보기, 접힌 원문)은 actions 파일로 정한다.

```json
[{"name": "i06_lightbox", "slide": 6, "steps": [{"click": "#keypick button:nth-child(2)"}, {"wait": 700}]},
 {"name": "i09_chap3", "slide": 9, "steps": [{"press": "3"}, {"wait": 1200}, {"press": "p"}, {"wait": 300}]}]
```

촬영은 끝나지 않는 애니메이션을 0초에, 끝나는 애니메이션은 끝 상태로, 재생 중인 영상은 1초 지점에 멈춰 같은 덱이면 같은 그림이 나오게 한다(`--no-freeze`로 끈다).

## 캔버스 입력과 완성본 검사

요청받은 쪽만 확인한다. 같은 판본의 검사 근거가 충분하면 그 경로와 판정 범위를 반환한다.

- **입력 검사**는 지도 없는 덱을 대상으로 한다. 사용한 단일 HTML과 촬영본의 출처를 기록한다. 위 전 장 검사에 `--frags`를 더한다. `--only`와 `--no-shoot`는 내보내기용 촬영을 대체할 수 없다. 단계가 있는 장의 첫 화면과 `shoot.json`이 있는 `shots/` 경로, 원본 판본과 검사 결과를 반환한다. 정본 없이 검증된 단일 HTML만 있으면 다음 명령으로 새 촬영 폴더를 만들 수 있다. 이는 브라우저 검사이며 정본의 정적 검사와 구분한다.

```bash
node "$D/shoot.mjs" --deck "$PLAIN" --out "$Q/shots" --frags
```

- **완성본 검사**는 실제로 전달할 지도 포함 HTML을 오프라인에서 연다. Read `../build-deck/references/canvas.md`. 첫 화면과 지정한 전환 또는 수동 호출, 전체 ↔ 파트 ↔ 장, 단계 도중 복귀, 좌우 선택과 기존 장 넘김을 확인한다. 제목이 긴 파트와 가장 큰 파트를 읽고 원래 링크, 노트와 공개 범위를 대조한다. 동작 줄이기와 직접 주소 이동도 확인한다. 확인한 경로와 화면, 오류·미확인을 입력 검사 결과와 구분해 반환한다.

## 결과 읽기

1. **exit 1**: `report.md`의 "실패"를 고친다. 페이지·콘솔 오류는 `shots/shoot.json`의 `errors[].at`(어느 장·상호작용)과 메시지로 찾는다.
2. **경고**: 처리하거나 이유를 제작노트에 남긴다. `file://` 링크는 발표 컴퓨터에서만 열린다. 엔진 버전 차이는 사용자가 갱신을 요청할 때만 고친다.
3. **슬라이드 표**: 화면 밖 요소와 잘린 글자가 있는 장을 원본 크기로 연다.
4. **시트**: `sheet.png`, `sheet_interactions.png`를 Read로 연다. 글이 많은 장, 표, 작은 글자가 있는 장은 `shots/sNN.png`를 따로 연다. 볼 것: 1920×1080에서 20px 미만 글자, 한 장에 메시지 둘 이상, 겹침, 영상 첫 프레임이 검은 화면, 청중이 모를 말, 대비가 낮은 글자.
5. **비교**(`--baseline`): `compare/compare.md`에서 바뀐 장을 확인하고, 바뀌지 않아야 할 장이 바뀌었으면 `compare/diff_*.png`를 연다. 지연 로딩 썸네일과 재생 중 영상 프레임은 원본끼리도 흔들린다. 차이 그림이 그 영역 안에만 있으면 흔들림으로 적는다.

## 학술 덱

`<html data-style="academic">`인 덱은 보고서에 "학술 덱 검사" 표(장마다 역할, 글자 수, 밀도, 단계 수, 노트, 출처)와 취향 경고가 붙는다: 제품 UI 부품(card, chip, pill, badge, tag, icon class와 그림 문자), 출처 줄 없는 근거 장, 역할(`data-role`)이나 발표자 노트가 없는 장, 같은 밀도 네 장 연속, 성긴 장이나 빽빽한 장이 하나도 없음, 요소가 셋 이상인 도식(`svg.diagram`)에 `data-step`이 없음, 단계 번호가 1부터 이어지지 않음, 안쪽 단계가 바깥보다 빠르거나 같음, 모르는 `data-motion`(기본 낱말도 아니고 `scenes.js`의 `define`도 아님). 학술 덱은 단계마다 한 장씩 더 찍는다(`shots/sNN-stepK.png`, `sheet_steps.png`). 실패가 아니라 경고다. 처리하거나 이유를 남긴다. 시트에서는 위 "결과 읽기"의 항목에 더해 한 장에 생각 한 걸음인지, 카드 격자처럼 제품 화면 같은 장, 표지 밖의 색, 원문 그대로 남은 수식(`$$`), 읽히지 않는 출처 줄을 본다. `sheet_steps.png`에서는 단계마다 새 생각 하나만 더해지는지, 빨강이 지금 단계 하나만 따라가는지 본다. 기준은 `../build-deck/references/academic.md`다.

## 돌려주는 것

명령과 exit code, 실패·경고 목록, 열어 본 장 목록과 발견, 비교에서 바뀐 장과 판단, 사람 확인 항목(발표 화면 가독성, 리허설 시간, 소리, 말투). 자동 검사 통과와 사람 판정을 하나의 통과로 쓰지 않는다.
