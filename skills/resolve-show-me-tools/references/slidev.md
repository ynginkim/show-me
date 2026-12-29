# Slidev 작업 절차

`pt-mode`가 Slidev를 선택했을 때만 쓴다. 작업공간의 기존 명령과 루트 잠금 파일을 먼저 확인한다. 여기서는 Slidev 52.19.1과 dev, build, export 스크립트를 가진 npm 프로젝트를 예로 든다. 명령은 작업공간 루트에서 실행한다. `D`는 `resolve-show-me-tools`의 scripts 절대 경로다.

## 작업 시작

기존 프로젝트는 사용자 지정 경로와 현재 강의 안내를 우선한다. `slides.md`, 그 안의 src가 가리키는 원본, `style.css`, `public/`를 확인한다. 수정 전에는 원본과 기존 출력을 보존하고 새 검수 경로에 노트 기록과 전 장 촬영을 남긴다. 기획·분석만 요청하면 원본 생성과 렌더는 생략한다.

새 강의에는 `plan-talk`를 적용한다. 목차 기준이면 새 강의와 내용 재구성 모두 Read `../outline-talk/SKILL.md`. 검토할 때는 Read `../review-talk/SKILL.md`. ‘목차와 화면 대조’에 따라 선택한 개요와 촬영본을 비교한다. 새 프로젝트 폴더에 `talk.md`, `slides.md`와 `public/`를 두고 필요할 때만 `style.css`를 추가한다. CLI·테마·Playwright를 강의마다 설치하지 않는다. 도구가 없으면 현재 실행할 수 없는 단계와 필요한 환경을 보고한다. Slidev 작업에서 HTML 템플릿 생성, 엔진 갱신, `check_deck.py` 호출을 하지 않는다.

## 제작과 수정

- 미디어가 있으면 Read `../prepare-media/SKILL.md`. `prepare-media`의 원본 보존·공개 기준으로 선별한다. Lightplay가 있으면 Read `../link-lightplay/SKILL.md`. `link-lightplay`로 장면을 읽고 `import_lightplay.py --dry-run`으로 납품본을 확인한다. HTML용 가져오기·변환이 필요하면 비공개 작업 경로에서 처리하고 실제 사용할 파일만 `public/`로 복사한다. 출처·해시·현장 전용 목록은 프로젝트 내부 기록으로 남기고 공개 자산과 분리한다.
- Read `../build-deck/SKILL.md`. `build-deck`의 메시지와 시각 기준을 적용한다. Markdown 장 구분은 `---`, 노트는 해당 장 끝의 HTML 주석에 지정된 발화 또는 개조식 설명을 넣는다. 기존 수식·컴포넌트·클릭 단계·비활성 장을 유지한다. 녹취 교정에서는 문단 ID를 재번호화하지 않는다. 시연과 논증의 구성은 청중에 맞추고 HTML 엔진 전용 속성은 옮기지 않는다.
- Read `../check-deck/SKILL.md`. `check-deck`의 변경 범위·시트 열람·현장 확인 기준을 적용한다. 아래 예시에서 P는 강의 폴더로 교체한다. 검수마다 고유 디렉터리를 만들고 내보내기는 절대 경로를 쓴다. PNG 내보내기는 지정한 폴더를 비울 수 있다.

```bash
P="YYYY-MM-DD-short-slug"
test -f "$P/slides.md" || exit 1
mkdir -p "$P/qa/deck"
Q=$(mktemp -d "$PWD/$P/qa/deck/run.XXXXXXXX") || exit 1
npm run build -- "$P/slides.md" --out "$Q/dist" --router-mode hash
npm run export -- "$P/slides.md" --format png --output "$Q/shots"
python3 "$D/check_notes.py" "$P/slides.md" --shots "$Q/shots" --out "$Q/notes.json"
```

수정 전후에 각각 실행한다. 노트 수정은 수정 후 검사에 `--baseline`과 앞선 notes.json 경로를 추가한다. 같은 장을 비교할 때는 `compare_shots.py`로 전후 shots 폴더를 비교한다. 순서가 바뀌면 `--map`으로 대응을 지정한다. 자료에 클릭 단계가 있으면 별도 새 경로에 `--with-clicks`로 더 찍는다. 클릭을 포함한 PNG 폴더는 위 번호 검사에 쓰지 않는다. 같은 문서는 한 번만 읽는다.

## 마무리

1. 파서와 촬영본의 장 수 및 노트 기록을 검토한다. 원본에서 제외한 장과 src 조립 결과를 구분한다. 전 장 PNG를 열고 겹침·잘림·출처를 확인한다. `talk.md`가 있으면 구간 예산 합에 표지·마무리·질문 등 구간 밖 시간을 더해 목표 시간과 대조한다. 검사한 범위를 적는다.
2. 빌드 결과를 루프백 HTTP에서 열어 콘솔 오류와 미디어, 클릭, 링크를 확인한다. 발표자 화면이 필요하면 Presenter와 청중 화면을 모두 확인한다. 노트를 감춘 발표 화면과 노트를 제거한 배포본을 구분한다.
3. PDF 요청 시 `exports/` 아래 사용하지 않은 절대 경로를 OUTPUT으로 정한 후 `npm run export -- "$P/slides.md" --format pdf --output "$OUTPUT"`로 출력한다. 페이지 수·영상 대체 화면·비공개 노트 노출을 확인한다. 공유용 웹은 별도 빌드에서 `--without-notes`와 공개 가능 자산만 사용한다. 편집형 PPTX가 필요할 때는 이미지 배경으로 저장되는 Slidev 출력을 대신 전달하지 않는다.
4. `제작노트.md`에 정본, 형식, 출력, 바뀐 장, 시간 근거, 재현 명령, 미검증 항목을 남긴다. 현장 확인은 실제 발표자에게 맡긴다.
