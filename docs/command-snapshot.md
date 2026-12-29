# 명령 스냅샷

skill 문서가 그대로 실행하라고 적은 명령과, 2026-11-26 이 저장소에서 관찰한 각 스크립트의 `--help` 출력이다(macOS, Python 3.15, Node 22). `skillset.json`의 `command_snapshots`가 문서와 이 파일의 문자열 일치를 검사한다. 명령의 의미·실행 가능성은 `scripts/test_tools.py`와 회귀 기록이 확인한다.

## 문서에 적은 명령

```bash
python3 $D/preflight.py
python3 $D/new_deck.py <프로젝트> --title "제목" --kicker "20분 강의 · …" [--no-fonts]
python3 $D/new_deck.py <프로젝트> --update-engine
python3 $D/new_deck.py <프로젝트> --style academic --title "제목" --kicker "학술 강의 · …" [--no-math] [--no-fonts]
python3 $D/import_lightplay.py <Lightplay 프로젝트> <덱 프로젝트> --dry-run
python3 $D/check_deck.py <프로젝트> --baseline <기준 폴더>/shots
python3 $D/check_deck.py <프로젝트> --no-shoot
python3 $D/prep_media.py list <프로젝트>/slides/media
python3 $D/bundle_deck.py <프로젝트> -o <프로젝트>/dist-single/deck.html
```

## 캔버스 목차

2026-12-16에 확인한 `canvas_map.py`의 사용자 설정 명령과 도움말이다.

```bash
python3 "$D/canvas_map.py" "$PLAIN" --shots "$SHOTS" --config "$CONFIG" -o "$Q/map.html"
```

```text
usage: canvas_map.py [-h] --shots SHOTS [--config CONFIG] -o OUT html
```

## preflight.py

```text
usage: preflight.py [-h] [--install]

show-me 환경 점검. JSON(caps, can, todo)을 출력한다. 아무것도 설치하지 않는다(--install 제외).

options:
  -h, --help  show this help message and exit
  --install   이 폴더에서 npm install(playwright-core, 네트워크 약 14 MB, 브라우저 내려받기 없음)
```

## new_deck.py

```text
usage: new_deck.py [-h] [--title TITLE] [--kicker KICKER]
                   [--style {show-me,academic}] [--no-math] [--no-fonts]
                   [--update-engine]
                   project

positional arguments:
  project

options:
  -h, --help            show this help message and exit
  --title TITLE
  --kicker KICKER
  --style {show-me,academic}
                        starter template: show-me (default) or academic
  --no-math             academic: do not copy KaTeX; the math block is removed
                        from the new index.html
  --no-fonts
  --update-engine
```

## import_lightplay.py

```text
usage: import_lightplay.py [-h] [--name NAME] [--use {share,master}]
                           [--slug SLUG] [--onsite] [--dry-run]
                           lightplay deck

positional arguments:
  lightplay
  deck

options:
  -h, --help            show this help message and exit
  --name NAME
  --use {share,master}
  --slug SLUG
  --onsite
  --dry-run
```

## check_deck.py

```text
usage: check_deck.py [-h] [--out OUT] [--pw PW] [--baseline BASELINE]
                     [--actions ACTIONS] [--only ONLY] [--no-shoot]
                     [--no-auto] [--frags]
                     target

positional arguments:
  target

options:
  -h, --help           show this help message and exit
  --out OUT
  --pw PW
  --baseline BASELINE
  --actions ACTIONS
  --only ONLY
  --no-shoot
  --no-auto
  --frags              also shoot each slide before its data-frag elements
                       appear (sNN_a.png)
```

## compare_shots.py

```text
usage: compare_shots.py [-h] --out OUT [--tol TOL] [--map [MAP ...]]
                        before after

positional arguments:
  before
  after

options:
  -h, --help       show this help message and exit
  --out OUT
  --tol TOL
  --map [MAP ...]  before.png=after.png pairs when names differ
```

## prep_media.py

```text
usage: prep_media.py [-h] {video,image,thumbs,poster,list} ...

positional arguments:
  {video,image,thumbs,poster,list}

options:
  -h, --help            show this help message and exit
```

## shoot.mjs

```text
usage: node shoot.mjs --deck <slides/index.html> --out <dir> [--pw <dir>] [--actions <json>]
       [--no-auto] [--no-freeze] [--wait 1300] [--wait-for 10:4600,...] [--only 3,5] [--frags] [--steps]
```

## bundle_deck.py

```text
usage: bundle_deck.py [-h] -o OUT [--font FONT] [--no-subset]
                      [--katex-fonts {core,all}] [--max-mb MAX_MB]
                      deck

show-me 덱을 인터넷 없이 열리는 HTML 한 파일로 묶는다(CSS·JS·그림·영상·글꼴 포함, 본문 글꼴은 쓰는 글자만).

positional arguments:
  deck                  프로젝트, slides/ 폴더 또는 index.html

options:
  -h, --help            show this help message and exit
  -o, --out OUT         만들 HTML 파일
  --font FONT           덱에 Pretendard 파일이 없을 때 넣을 글꼴(woff2/ttf/otf). 없으면 로컬 글꼴
                        폴더, 그다음 jsdelivr
  --no-subset           본문 글꼴을 줄이지 않고 통째로 넣는다
  --katex-fonts {core,all}
                        KaTeX 글꼴: core(자주 쓰는 9개, 기본) 또는 all
  --max-mb MAX_MB       이보다 크면 exit 1(기본 60)
```
