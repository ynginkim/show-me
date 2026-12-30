# 한 번 접속해 끝까지 참여하는 강의

발표자는 로컬 HTML을 연다. 청중은 QR로 휴대폰용 현재 장을 열고 그 안에서 답한다. Worker 한 벌과 D1 한 개를 여러 강의가 공유한다. 새 강의마다 아래 생성 명령으로 독립된 방과 발표 권한을 만든다.

## 제작

새 덱은 `python3 "$D/new_deck.py" 프로젝트 --live`로 만든다. D는 resolve-show-me-tools의 scripts 폴더다. 기존 덱에서는 같은 명령이 빠진 live.js와 live.css를 복사하고 기존 index.html은 보존한다. deck.css 다음에 `<link rel="stylesheet" href="live.css">`, engine/show-me.js **앞**에 `<script src="live.js"></script>`를 넣는다. 기존 키 처리기와 충돌하면 사용자 정의 키부터 옮긴다. 설문 장과 단계 공개·캔버스 조작은 따로 둔다.

일반 장도 data-title과 data-phone에 공개할 제목과 본문을 쓴다. 휴대폰은 이를 작은 화면에 맞춰 표시한다. 동영상·도표·단계 애니메이션 자체는 전송하지 않으므로 필요한 설명을 본문에 담는다. 노트와 정답을 이 두 필드에 쓰지 않는다. 설문 장에는 결과 영역 하나와 JSON 하나를 둔다.

```html
<section class="slide" data-sec="a" data-tone="light" data-sky="#fff" data-plan="45"
 data-title="다섯 사람의 평균 대기 시간은?" data-phone="2분 · 3분 · 4분 · 5분 · 36분">
  <h2>다섯 사람의 평균 대기 시간은?</h2>
  <div data-results></div>
  <script type="application/json" data-poll>{"type":"quiz","options":["4분","5분","10분"],"answer":2}</script>
</section>
```

학술 강의는 `python3 "$D/new_deck.py" 프로젝트 --style academic --live`로 만든다. 단원형 본문은 기존 `data-notop`, `data-role`, `data-sec`, `aside.notes`를 유지한다. 질문 제목은 `h2.t`와 `data-title`에 똑같이 넣고 바로 아래에 결과 영역을 둔다. 응답할 때만 필요한 숫자는 section의 `data-open-title="다섯 사람이 2분, 3분, 4분, 5분, 36분을 기다렸다면 평균 대기 시간은?"`처럼 완전한 질문 한 문장으로 넣는다. 수집 중에는 발표자와 청중에게 이 문장이 보이고 마감하면 원래 질문으로 돌아간다. 별도 부제는 두지 않는다. 척도는 `["1 전혀 없음","2","3","4","5 매우 높음"]`처럼 양 끝값의 의미를 보기에 넣는다. 청중용 data-phone은 문항에서 마감 뒤 숨긴다. 수집 중 참여 인원은 발표자 우측 하단에서 확인한다. data-results는 section의 직접 자식으로 둔다. 학술 스타일은 발표자와 청중에 자동 적용되고 단원 위치와 쪽수를 위해 현재 단원명과 전체 장 수가 전송된다. 보기 1개가 한 줄에 들어가는지, Q로 QR을 보일 때 가리는 부분이 없는지 화면에서 확인한다.

일반 테마는 deck.css에서 제목과 [data-results] 위치·글자 크기를 잡고 오른쪽에 QR 여백을 둔다. 막대와 단어는 --accent를 따른다. JSON을 생성할 때 문자열의 꺾쇠 여는 문자를 `\u003c`로 이스케이프한다.

| type | 정의와 공개 |
|---|---|
| choice, reaction, scale | options에 서로 다른 보기 2~8개, 각 60자 이하. 1개를 선택한다 |
| quiz | 같은 보기와 0부터 세는 answer. 마감하면 정답과 분포가 나온다 |
| word | 보기 없이 최대 24자. 마감 후 같은 단어를 모아 빈도에 따라 크기를 바꾼다 |
| questions | 보기 없이 최대 150자. 질문을 즉시 공개하고 남의 질문마다 한 번 추천한다 |
| 사전·사후 | 사후 문항에 `"before":2`처럼 사전 장 번호를 쓴다. 보기가 같고 두 장 모두 마감됐을 때 마지막 회차의 인원 분포를 비교한다 |

## 로컬 시험

Node 22.20 이상에서 이 폴더를 별도 작업 폴더로 복사해 실행한다. 저장소 E2E는 원래 경로에서 실행한다. .dev.vars는 시험용으로 한 번만 만들고 공유·커밋하지 않는다.

```bash
npm ci
(umask 077; set -C; echo CREATE_KEY=$(openssl rand -hex 32) > .dev.vars)
npx wrangler d1 execute DB --local --file schema.sql
npx wrangler dev --local --port 8796
```

같은 폴더의 다른 터미널에서 실행한다. 마지막 줄은 저장소의 시연 덱으로만 실행한다. CHROME에는 로컬 Chromium 실행 파일 경로를 준다.

```bash
set -a
source .dev.vars
set +a
node create.mjs http://127.0.0.1:8796
CHROME=/path/to/chrome node test.mjs
```

루프백 QR은 같은 컴퓨터의 브라우저로만 시험한다. 생성 명령은 발표자용 JSON 파일을 사용자 전용 폴더 `~/.local/state/show-me-live/`에 저장하고 경로만 출력한다. 파일 내용은 열거나 공유하지 않는다. 청중에게는 QR만 보여 준다.

## 진행

- 기본 모드에서는 네트워크를 쓰지 않는다. H로 예시 수치 리허설을 시작한다. L로 해제한다. PDF는 연결 전 Chrome 인쇄에서 배경 그래픽을 켜고 저장한다.
- L을 누르고 발표자 연결 파일을 선택한 뒤 연결을 누른다. 파일 선택 창에서 숨은 폴더가 보이지 않으면 Ctrl+L로 경로를 입력한다. 첫 QR은 Q로 감추거나 다시 보인다. 한 강의에는 발표자 한 명만 연결한다.
- 문항 진입 시 수집한다. →, PageDown, Space 중 한 번으로 마감하고 다시 눌러 이동한다. ←로 돌아오면 같은 회차가 보인다. R 확인 뒤 새 회차를 연다. 건너뛰기는 마감이 아니며 현재 장만 응답 가능하다.
- 연결이 끊기면 자동 재시도한다. 발표자는 L로 연결을 해제하고 일반 진행하거나 같은 파일로 다시 연결한다. 해제는 서버 종료가 아니므로 마지막 문항은 계속 열릴 수 있다. 청중은 같은 브라우저로 새로고침한다. 전송 중 끊기면 응답 완료를 확인한 뒤 재시도한다.
- Shift+E 확인으로 종료한다. 발표자에게 방문한 문항의 회차별 집계·정답·단어·질문·추천을 담은 show-me-report.json을 자동 다운로드한다. 종료한 세션의 파일로 다시 연결하면 다시 받을 수 있다. 청중은 종료 안내만 본다.

## 별도 배포 절차

배포 권한이 있을 때만 깨끗한 복사본에서 실행한다. 새 Worker 이름과 새 D1 이름을 정한다. wrangler.jsonc를 wrangler.local.jsonc로 복사해 name과 database_name을 바꾸고 아래 첫 명령 결과의 새 database_id만 넣는다. 기존 서비스나 데이터베이스를 지정하지 않는다.

```bash
npx wrangler d1 create YOUR_NEW_DATABASE
npx wrangler d1 execute DB --remote --config wrangler.local.jsonc --file schema.sql
npx wrangler deploy --config wrangler.local.jsonc
npx wrangler secret put CREATE_KEY --config wrangler.local.jsonc
```

독립적인 고강도 생성 키를 secret 입력란에 넣는다. 세션을 만들 때만 안전한 터미널에서 같은 값을 CREATE_KEY 환경변수로 주입하고 `node create.mjs https://YOUR-NEW-WORKER`를 실행한다. 배포 대상 정적 파일은 public 폴더뿐이다. 발표자 HTML, 묶음 HTML과 원본에는 정답·노트가 포함되므로 청중용 호스트에 올리지 않는다.

## 경계

- 서버는 현재 장만 내려주고 일반 설문 결과·퀴즈 정답은 마감 후 공개한다. 발표자 명령은 세션별 비밀값과 상태 버전을 확인한다. 응답은 같은 버전에서만 D1에 넣고 중복 키를 거절한다. 연결 파일을 가진 사람은 발표 권한이 있다. 발표자 비밀값은 서버에서 SHA-256 검증값으로만 저장한다. 이 변경 전에 평문으로 만든 시험용 방은 새로 생성한다.
- 공개 QR을 가진 누구나 참여한다. 동일 브라우저의 로컬 저장소 식별자로 중복을 제한한다. 쿠키 삭제, 다른 기기, 임의의 새 식별자를 쓰는 사람까지 구분할 수 없다. 고부담 시험용 본인 인증은 제공하지 않는다.
- 자유 입력은 길이·제어 문자 검사 후 일반 텍스트로만 그린다. 내용 검열은 없다. 개인정보를 받지 말고 공개 질문의 즉시 노출을 고지한다. 응답과 식별자는 종료 후에도 D1에 남는다. 보관 기한과 접근자를 정하고 기한 후 해당 room의 votes와 같은 id의 rooms를 삭제한다.
- 휴대폰은 1.3초, 발표자는 1.5초 주기로 조회한다. 소규모 강의용이며 대규모 부하와 비용, 실제 행사장 네트워크, 모바일 기기별 동작은 별도로 검증한다. 배포 전 요청 제한과 접근 정책을 정한다.
