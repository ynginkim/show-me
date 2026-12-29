---
name: verify-show-me
description: "show-me 저장소의 구조·설치·도구·엔진 회귀·실제 경로를 검증하는 내부 skill이다. 변경 뒤 최소 증거를 고를 때 쓴다."
disable-model-invocation: true
metadata:
  internal: true
---

# show-me 검증

Status: draft. 구조·도구·회귀·설치 경로는 2026-11-26에 실행했고, 새 세션의 라우팅은 사용한 제품과 설치 판본별로 기록한다(아래 Drive). 저장소 루트에서 쓴다. 배포 `skills/`에 포함하지 않는다.

| 변경 | 최소 검사 |
| --- | --- |
| skill 문서·DESIGN·README | `python3 scripts/check.py .` |
| 검사 키트 사본 | 위 검사와 `python3 scripts/selftest.py` |
| 스크립트(`skills/resolve-show-me-tools/scripts/`) | `python3 scripts/test_tools.py`(오류 주입 포함). 촬영 도구가 없으면 `--no-browser`와 그 사실 |
| 엔진(`assets/engine/`) | `test_tools.py`, 샘플 덱 `check_deck.py`, 로컬 v2 회귀(`.work/regress-v2/run.sh`, 있을 때만). 엔진을 바꾸면 `examples/sample-deck/slides/engine/`에도 복사한다(copies 검사) |
| 학술 모드(템플릿·`check_deck.py` 학술 검사·예시 덱) | `test_tools.py`(학술 5건), `check_deck.py examples/academic-deck` 실패 0·경고 0과 시트 열람. 템플릿을 바꾸면 예시 덱의 `deck.css`도 맞춘다 |
| 캔버스 목차 | 임시 설치본의 `export-canvas`와 adapter 참조, `test_tools.py`의 일반·지도 포함본과 실패 사례, 아래 지도 경로 |
| 설치 자원·참조 | 깨끗한 clone이나 검사할 미커밋 파일만 포함한 임시 사본에서 `python3 scripts/install_smoke.py <clone> --dest <새 빈 폴더>` |
| mode·playbook 라우팅 | 설치한 제품의 새 세션 경로 시험(아래) |
| 독립 원고·검토 | `test_tools.py`와 아래 내용 검토 사례. 실제 청중의 평가는 별도 기록 |

## Launch

`python3 scripts/check.py .` → `python3 scripts/selftest.py` → `python3 scripts/test_tools.py`. 촬영에는 `skills/resolve-show-me-tools/scripts/node_modules`의 playwright-core(`preflight.py --install`)나 `SHOWME_PLAYWRIGHT`가 필요하다. 설치 smoke는 작업 트리에 `node_modules`가 있으므로 개발 의존성과 캐시를 제외한 새 사본에서 돌린다. 변경 대상과 비교해 미추적 자원을 빠뜨리지 않는다. 실제 프로젝트에서는 설치한 이름만 해시와 링크를 비교하고 다른 로컬 스킬은 보존한다.

## Doctor

`python3 skills/resolve-show-me-tools/scripts/preflight.py`의 `can`과 `todo`, git status, Node·Python·ffmpeg·Chrome 버전을 읽는다. v2 원본(`video-creator2/projects/2026-11-25-how-i-use-agents-v2/`)과 Lightplay 프로젝트는 읽기만 한다.

## Drive

- **도구:** `test_tools.py`가 임시 폴더에서 새 덱, 엔진 보존·갱신, 정적 결함 4종, 장면 예외, 가짜 Lightplay 가져오기와 원본 무변경을 시험한다.
- **엔진 회귀:** `.work/regress-v2/run.sh <출력 폴더>`. 원본 v2를 두 번, 새 엔진 이식본을 한 번 찍고 비교한다. 판정: 이식본과 원본의 차이가 원본끼리의 차이(지연 로딩 썸네일, 재생 중 영상 프레임) 범위 안이고 오류 0. 이 폴더는 고객 화면·개인 자료를 다루므로 커밋하지 않는다. 출력은 scratchpad나 저장소 밖 임시 폴더에 둔다.
- **일반 제작 경로:** 새 세션에 설치본만 두고 "다음 주 ○○ 대상 20분 강의 자료를 만들어 줘. 녹화는 sources/에 있어. 단계만 옮기고 멈춰"처럼 자연스러운 요청을 준다. 기대 playbook(`create-deck`)을 실제로 Read하는지, 번호 단계 원문을 옮기는지, 조사·파일 생성을 시작하지 않는지 판정한다. 기대값은 프롬프트에 넣지 않는다. headless 세션은 비용이 들므로 실행 전에 횟수(Claude 1~2회)와 모델을 사용자에게 알리고 승인받는다. 닫을 조건: 승인 뒤 1회 실행하고 결과를 DESIGN의 검증 기록에 적는다.

## 캔버스 목차

- 빈 설치 프로젝트의 새 맥락에 “기존 발표의 본문을 그대로 두고 표지 뒤에만 확대되는 목차를 넣고 싶어. 단계만 옮기고 멈춰.”를 준다. 기존 덱 수정 흐름을 읽었는지, 단계 전사와 정지선을 확인한다. 일반 제작이나 원고만 요청한 경우 지도를 생성하지 않는지 구분한다.
- 중립 예제에서 지도 없는 단일 HTML과 같은 판본의 전 장 촬영본을 준비한다. 설정만 바꿔 다른 경로로 내보낸 뒤 파일 해시로 입력 보존을 확인한다. 화살표 탐색과 원래 단계 복귀, 지정 지점 전환을 오프라인 브라우저에서 대조한다. `scripts/test_canvas.mjs`는 도구 검사에서 별도 임시 자료로 오류 주입과 동작을 확인한다.

## 원고와 내용 검토

- 같은 예제에서 문장 교체, 관점과 청중이 달라진 재기획, 우선 원고만, 오타 한 곳을 각각 요청한다. 새 세션에 정답은 주지 않는다. 읽은 절차, 원문 단계, 실제로 바뀐 파일과 정지선을 확인한다. 재개 시험은 합의한 의도만 있는 경우, 원고와 한 장만 다른 경우, 이미 유효한 판본을 나눠 본다.
- 독립 검토자는 새 맥락에서 시작한다. 제작 기록과 과거 검수를 넘기지 않는다. 청중에게는 청중 정보와 발표 순서의 발화·실제 화면만, 목적 대조에는 중립 의뢰도 제공한다. 사전 맥락 노출을 기록한다. 자유 응답 보존 후 최초 의도와 대조한다.
- 짧은 설명, 수치가 결론인 조사, 순서가 고정된 시연과 내용 오류가 있는 중립 예시를 섞어 검토한다. 지적 개수로 판정하지 않는다. 화면의 강조와 발화가 어긋날 때 장면과 영향을 찾고, 잘 연결된 예시는 유지한 이유를 확인한다. 수정 뒤 기준 기록과 노트, 촬영 차이를 대조한다.

## Evidence

커밋되는 요약은 DESIGN의 "검증 기록"과 `docs/regression-v2.md`에 둔다. 회귀 촬영본과 차이 그림은 고객 화면을 포함하므로 저장소에 넣지 않고 경로와 수치만 적는다. exit 0만으로 화면 품질 PASS를 쓰지 않는다.

## Cleanup

임시 설치와 촬영 출력은 위치를 기록해 둔다. 사용자가 삭제를 요청하면 정확한 경로를 확인한 뒤 지운다. v2 원본, Lightplay, meta-harness 파일에 diff가 생기면 먼저 다른 세션의 변경인지 구분하고 되돌리지 않는다.
