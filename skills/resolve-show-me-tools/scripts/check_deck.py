#!/usr/bin/env python3
"""Check a show-me deck: static references, time budget, media format, then screenshots, sheet and comparison.

usage: check_deck.py <project | slides dir | index.html> [--out <dir>] [--pw <playwright dir>] [--baseline <shots dir>]
                     [--actions <json>] [--only 3,5] [--no-shoot] [--no-auto]

Writes <project>/qa/deck/ (or --out): shots/*.png + shoot.json, sheet.png, sheet_interactions.png, sheet_steps.png (academic), compare/ (with
--baseline), report.md and report.json. Exit 1 when a mechanical check fails (page/console errors, missing local
files, broken media, budgets over the talk length, invalid config). Exit 0 does not mean the deck is good: the report
lists what only eyes on the shots and a rehearsal on the real screen can judge.

Section layouts require a cover, agenda, ordered unit entries with SVG, and titled body slides.
Academic decks (<html data-style="academic">) also get taste warnings, never failures: product-UI parts (card, chip,
pill, badge, icon classes, emoji), evidence slides without a source line, slides without a role (data-role) or
speaker notes (aside.notes), and monotone text density (the same density band four slides in a row, or no sparse or
no dense slide at all). Step builds (builds.js) get cheap static warnings too: a diagram (svg.diagram) with three or
more shapes but no data-step, step numbers that do not run 1, 2, 3 …, an inner data-step not later than its outer
one, and data-motion names that are neither built in nor defined in the deck's scenes.js. Academic decks are also
shot once per step (shots/sNN-stepK.png, sheet_steps.png)."""
import argparse, json, re, shutil, subprocess, sys, datetime
from html.parser import HTMLParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCHEMES = ('http:', 'https:', 'mailto:', 'tel:', 'obsidian:', 'javascript:', 'data:', '#')
VIDEO_EXT = ('.mp4', '.webm', '.mov', '.m4v')
PRODUCT_UI = {'card', 'cards', 'chip', 'chips', 'pill', 'pills', 'badge', 'badges', 'tag', 'tags', 'icon', 'icons', 'emoji'}
EMOJI = re.compile('[\U0001F300-\U0001FAFF\u2600-\u26FF]')
SPARSE, DENSE = 70, 180  # visible characters per slide (speaker notes excluded)


# builds.js의 기본 data-motion 낱말(템플릿 builds.js의 MOTIONS와 같아야 한다; test_tools.py가 맞춰 본다).
MOTIONS = ('draw', 'extend', 'sweep', 'fall', 'radiate', 'grow', 'pop', 'orbit', 'move')
VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr', 'param'}
SHAPES = {'line', 'path', 'circle', 'rect', 'polyline', 'polygon', 'ellipse', 'text'}


class DeckParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.slides, self.refs, self.config_text, self._in_cfg, self.players = [], [], None, False, []
        self.style, self.text, self._notes, self._skip = None, [], 0, 0
        self.notes = []
        self.sectioned = False
        self._open, self._depth = False, 0  # inside a <section class="slide">; nested <section> depth
        self._stack = []  # open elements inside the slide: (tag, step or None, in svg.diagram)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = (a.get('class') or '').split()
        if tag == 'html':
            self.style = a.get('data-style')
            self.draft = a.get('data-stage') == 'outline'
            self.sectioned = self.style == 'academic' and a.get('data-layout') == 'sections'
        if tag == 'section' and 'slide' in cls:
            self.slides.append({k[5:]: v for k, v in a.items() if k.startswith('data-')})
            self.notes.append('')
            self.text.append({'chars': 0, 'notes': False, 'source': False, 'evidence': 'evidence' in cls, 'ui': set(), 'emoji': 0,
                              'classes': cls, 'lists': 0, 'svg': [], 'headings': [], 'drawing': False,
                              'steps': [], 'nested': [], 'motions': set(), 'shapes': 0})
            self._open, self._depth, self._stack = True, 0, []
        elif tag == 'section' and self._open:
            self._depth += 1
        if tag in ('script', 'style'):
            self._skip += 1
        if self._open and self._notes and tag == 'aside':
            self._notes += 1
        elif self._open and tag == 'aside' and 'notes' in cls:
            self._notes = 1
            self.notes[-1] += '\n'
        if self._open and self._notes and tag in ('p', 'br', 'li', 'div'):
            self.notes[-1] += '\n'
        if self._open and not self._notes:
            t = self.text[-1]
            if tag == 'ol':
                t['lists'] += 1
            if tag == 'svg':
                t['svg'].append(a)
            if tag in ('h1', 'h2'):
                t['headings'].append(tag)
            if tag in SHAPES - {'text'} and any(node[0] == 'svg' for node in self._stack):
                t['drawing'] = True
            dia = (tag == 'svg' and 'diagram' in cls) or bool(self._stack and self._stack[-1][2])
            step = None
            for k in ('data-step', 'data-at'):
                v = (a.get(k) or '').strip()
                if v:
                    step = int(v) if v.isdigit() else -1
                    t['steps'].append(step)
            if step is not None and a.get('data-step'):
                outer = [x[1] for x in self._stack if x[1] is not None]
                if outer and step <= max(outer):
                    t['nested'].append((max(outer), step))
            if a.get('data-motion'):
                t['motions'].add(a['data-motion'].strip())
            if dia and tag in SHAPES:
                t['shapes'] += 1
            if tag not in VOID:
                self._stack.append((tag, step if a.get('data-step') else None, dia))
        if self._open and not self._notes:
            t = self.text[-1]
            t['source'] |= bool({'source', 'src'} & set(cls))
            t['evidence'] |= 'evidence' in cls
            t['ui'] |= PRODUCT_UI & set(cls)
        if tag == 'script' and a.get('id') == 'showme-config':
            self._in_cfg, self.config_text = True, ''
        if 'player' in cls:
            self.players.append({'slide': len(self.slides), 'src': a.get('data-src'), 'chap': a.get('data-chap')})
        for k in ('src', 'href', 'data-src', 'data-zoom', 'data-audio', 'poster'):
            if a.get(k):
                self.refs.append({'slide': len(self.slides), 'tag': tag, 'attr': k, 'url': a[k]})

    def handle_startendtag(self, tag, attrs):  # <line .../>: open and close at once
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if self._open and not self._notes and any(x[0] == tag for x in self._stack):
            while self._stack and self._stack.pop()[0] != tag:
                pass
        if tag == 'script':
            self._in_cfg = False
        if tag in ('script', 'style') and self._skip:
            self._skip -= 1
        if tag == 'aside' and self._notes:
            self._notes -= 1
        if tag == 'section' and self._open:
            if self._depth:
                self._depth -= 1
            else:
                self._open, self._notes = False, 0  # slide closed: later elements (footers etc.) belong to no slide

    def handle_data(self, data):
        if self._in_cfg:
            self.config_text += data
        elif self._open and self._notes and not self._skip:
            self.notes[-1] += data
            if re.sub(r'\[\d+\]', '', data).strip():
                self.text[-1]['notes'] = True
        elif self._open and not self._skip:
            self.text[-1]['chars'] += len(re.sub(r'\s+', '', data))
            self.text[-1]['emoji'] += len(EMOJI.findall(data))


def step_issues(t, known):
    """Step and motion problems on one slide: diagram without steps, gaps, nested steps that do nothing, unknown motions."""
    out, nums = [], sorted(set(t['steps']))
    if t['shapes'] >= 3 and not nums:
        out.append(f"도식 요소 {t['shapes']}개인데 단계 없음")
    if nums and (nums[0] != 1 or nums != list(range(1, len(nums) + 1))):
        out.append('단계 번호 빈틈·순서 ' + ','.join(map(str, nums)))
    if t['nested']:
        out.append('바깥보다 빠르거나 같은 안쪽 단계 ' + ','.join(f'{o}>{i}' for o, i in t['nested']))
    bad = sorted(t['motions'] - set(known))
    if bad:
        out.append('모르는 data-motion ' + ','.join(bad))
    return out


def custom_motions(index: Path):
    """data-motion names a deck adds in scenes.js with ShowMeBuilds.define('name', ...)."""
    sc = index.parent / 'scenes.js'
    return re.findall(r"define\(\s*['\"]([\w-]+)['\"]", sc.read_text(errors='replace')) if sc.exists() else []


def check_sections(P, secs, fails, warns):
    """Validate the authored structure before scenes.js generates navigation."""
    if not secs or any(not isinstance(v, dict) or not str(v.get('name') or '').strip() for v in secs.values()):
        fails.append('단원 설정과 이름이 필요하다')
    kinds = [next((k for k in ('cover', 'agenda', 'entry') if k in t['classes']), 'topic') for t in P.text]
    if kinds[:2] != ['cover', 'agenda'] or kinds.count('agenda') != 1 or kinds.count('cover') != 1:
        fails.append('표지 다음에 전체 목차 한 장이 필요하다')
    entries = []
    for n, (kind, slide, t) in enumerate(zip(kinds, P.slides, P.text), 1):
        sec = slide.get('sec')
        if 'notop' not in slide:
            fails.append(f'{n}장 위치 중복 방지용 data-notop 누락')
        if kind in ('agenda', 'entry') and t['lists']:
            fails.append(f'{n}장 목차는 자동 생성하므로 별도 목록을 두지 않는다')
        if kind == 'entry':
            entries.append(sec)
            if t['headings']:
                fails.append(f'{n}장 단원 제목은 목차에만 표시한다')
            if len(t['svg']) != 1 or not t['drawing'] or not (t['svg'][0].get('aria-label') or '').strip():
                message = f'{n}장 단원 진입장에 설명이 있는 핵심 SVG 한 개가 필요하다'
                (warns if P.draft else fails).append(message)
        elif kind == 'topic':
            if not entries or entries[-1] != sec or t['headings'] != ['h2']:
                fails.append(f'{n}장 단원 순서 또는 소제목 오류')
        elif kind == 'cover' and t['headings'] != ['h1']:
            fails.append(f'{n}장 표지 제목 오류')
        elif kind == 'agenda' and t['headings'] != ['h2']:
            fails.append(f'{n}장 목차 제목 오류')
    if entries != list(secs):
        fails.append('단원 설정 순서대로 진입장이 하나씩 필요하다')


def academic_checks(P, warns, known=MOTIONS):
    """Taste warnings for an academic deck. Returns per-slide rows for the report."""
    rows = []
    for i, (s, t) in enumerate(zip(P.slides, P.text)):
        role = s.get('role') or ''
        cover = role == '표지' or i == 0 or (P.sectioned and bool({'agenda', 'entry'} & set(t['classes'])))
        band = '-' if cover else ('성김' if t['chars'] <= SPARSE else ('빽빽' if t['chars'] >= DENSE else '중간'))
        issues = []
        if t['ui']:
            issues.append('제품 UI 부품 ' + ','.join(sorted(t['ui'])))
        if t['emoji']:
            issues.append(f"그림 문자 {t['emoji']}개")
        if (t['evidence'] or role == '근거') and not t['source']:
            issues.append('근거 장에 출처 줄 없음')
        if not role:
            issues.append('역할(data-role) 없음')
        if not t['notes']:
            issues.append('발표자 노트 없음')
        issues += step_issues(t, known)
        rows.append({'n': i + 1, 'role': role, 'chars': t['chars'], 'band': band, 'notes': t['notes'], 'source': t['source'],
                     'steps': len(set(t['steps'])), 'issues': issues})
    for key, label in (('제품 UI', '제품 UI 부품(카드·알약 라벨·아이콘·그림 문자)'), ('출처 줄', '출처 줄이 없는 근거 장'), ('역할', '역할(data-role)이 없는 장'), ('노트', '발표자 노트가 없는 장'),
                       ('단계 없음', '요소가 셋 이상인 도식인데 data-step이 없는 장(한 번에 하나씩 쌓는다)'), ('빈틈', 'data-step 번호가 1부터 이어지지 않는 장'),
                       ('안쪽 단계', '안쪽 data-step이 바깥 단계보다 빠르거나 같은 장(안쪽은 바깥이 나온 뒤에야 보인다)'), ('data-motion', '모르는 data-motion을 쓴 장(academic.md의 낱말 표 또는 scenes.js의 define)')):
        hit = [r['n'] for r in rows if any(key in x or (key == '제품 UI' and '그림 문자' in x) for x in r['issues'])]
        if hit:
            warns.append(f'학술 덱: {label} {hit}')
    bands = [r for r in rows if r['band'] != '-']
    run, longest = [], []
    for r in bands:
        run = run + [r] if run and run[-1]['band'] == r['band'] else [r]
        if len(run) > len(longest):
            longest = run
    if len(longest) >= 4:
        warns.append(f"학술 덱: 밀도가 단조롭다. {longest[0]['n']}~{longest[-1]['n']}장이 모두 '{longest[0]['band']}'(성긴 한 문장 장과 빽빽한 근거·수식 장을 번갈아 둔다)")
    if len(bands) >= 6:
        for b, what in (('성김', '한 문장만 두는 성긴 장'), ('빽빽', '근거·수식이 빽빽한 장')):
            if not any(r['band'] == b for r in bands):
                warns.append(f'학술 덱: {what}이 하나도 없다')
    return rows


def engine_version(p: Path):
    m = re.search(r'show-me engine (\S+)', p.read_text(errors='replace')[:300]) if p.exists() else None
    return m.group(1) if m else None


def probe(p: Path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,codec_name,height,pix_fmt', '-show_entries', 'format=duration',
                        '-of', 'json', str(p)], capture_output=True, text=True)
    if r.returncode:
        return None
    j = json.loads(r.stdout)
    v = next((s for s in j.get('streams', []) if s.get('codec_type') == 'video'), {})
    return {'codec': v.get('codec_name'), 'pix_fmt': v.get('pix_fmt'), 'height': v.get('height'), 'duration': float(j.get('format', {}).get('duration', 0) or 0)}


def korean_font(size):
    from PIL import ImageFont
    for p in ('/System/Library/Fonts/AppleSDGothicNeo.ttc', '/System/Library/Fonts/Supplemental/AppleGothic.ttf',
              '/usr/share/fonts/truetype/nanum/NanumGothic.ttf', '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'):
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size), True
            except OSError:
                pass
    return ImageFont.load_default(), False


def sheet(files, labels, out: Path, cols=4, w=480):
    from PIL import Image, ImageDraw
    if not files:
        return None
    h = w * 9 // 16
    font, ko = korean_font(20)
    rows = (len(files) + cols - 1) // cols
    S = Image.new('RGB', (cols * (w + 12) + 12, rows * (h + 44) + 12), (24, 26, 32))
    d = ImageDraw.Draw(S)
    for k, (f, lab) in enumerate(zip(files, labels)):
        im = Image.open(f).convert('RGB').resize((w, h))
        x, y = 12 + (k % cols) * (w + 12), 12 + (k // cols) * (h + 44)
        S.paste(im, (x, y))
        d.text((x, y + h + 8), lab if ko else lab.encode('ascii', 'replace').decode(), fill=(230, 232, 238), font=font)
    S.save(out)
    return str(out)


def broken_media(records):
    """Read shoot.mjs media failures for both deck checks and canvas export."""
    broken = []
    for slide in records:
        if slide.get('brokenImg'):
            broken.append((slide['n'], slide['brokenImg']))
        videos = [v['src'] for v in slide.get('vids', []) if v['err'] or v['ready'] == 0]
        if videos:
            broken.append((slide['n'], videos))
    return broken


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('target'); ap.add_argument('--out'); ap.add_argument('--pw'); ap.add_argument('--baseline'); ap.add_argument('--actions')
    ap.add_argument('--only'); ap.add_argument('--no-shoot', action='store_true'); ap.add_argument('--no-auto', action='store_true')
    ap.add_argument('--frags', action='store_true', help='also shoot each slide before its data-frag elements appear (sNN_a.png)')
    a = ap.parse_args()
    t = Path(a.target).resolve()
    index = t if t.suffix == '.html' else (t / 'index.html' if (t / 'index.html').exists() else t / 'slides' / 'index.html')
    if not index.exists():
        sys.exit(f'index.html을 찾지 못했다: {t}')
    sl = index.parent
    proj = sl.parent if sl.name == 'slides' else sl
    out = Path(a.out).resolve() if a.out else proj / 'qa' / 'deck'
    fails, warns = [], []

    # ── static ──
    P = DeckParser(); P.feed(index.read_text())
    if not P.slides:
        sys.exit('show-me 장이 0개입니다. Slidev는 slides.md 원본과 Slidev CLI로 검사하세요.')
    out.mkdir(parents=True, exist_ok=True)
    try:
        cfg = json.loads(P.config_text) if P.config_text is not None else {}
        if P.config_text is None:
            warns.append('설정 JSON(#showme-config)이 없다. 구간 예산·타이머 없이 동작한다')
    except json.JSONDecodeError as e:
        cfg = {}; fails.append(f'설정 JSON을 읽지 못했다: {e}')
    secs = cfg.get('sections', {}) or {}
    missing, machine_local = [], []
    css_refs = []
    for css in [sl / 'deck.css', sl / 'fonts' / 'fonts.css']:
        if css.exists():
            for u in re.findall(r'url\(\s*["\']?([^"\')]+)', css.read_text()):
                css_refs.append({'slide': 0, 'tag': css.name, 'attr': 'url()', 'url': u, 'base': css.parent})
    for r in P.refs + css_refs:
        u = r['url'].strip()
        if u.startswith(SCHEMES):
            continue
        if u.startswith('file://'):
            p = Path(re.sub(r'^file://', '', u).split('#')[0].split('?')[0])
            machine_local.append({'slide': r['slide'], 'url': u, 'exists': p.exists()}); continue
        p = (r.get('base') or sl) / u.split('#')[0].split('?')[0]
        if not p.exists():
            missing.append({'slide': r['slide'], 'where': f"{r['tag']}[{r['attr']}]", 'url': u})
    if missing:
        fails.append(f'없는 파일 참조 {len(missing)}개')
    if machine_local:
        warns.append(f'이 컴퓨터에서만 열리는 file:// 링크 {len(machine_local)}개(발표 컴퓨터에서 확인)')
    bad_chap = []
    for pl in P.players:
        try:
            ch = json.loads(pl['chap']) if pl['chap'] else []
            assert all(isinstance(c, list) and isinstance(c[0], (int, float)) for c in ch)
        except Exception:
            bad_chap.append(pl)
    if bad_chap:
        fails.append(f'플레이어 data-chap 형식 오류 {len(bad_chap)}개')
    if P.sectioned:
        check_sections(P, secs, fails, warns)
        if P.draft:
            warns.append('제목 기획안이다. 완성 검수 전에 data-stage="outline"을 제거한다')
    academic = academic_checks(P, warns, MOTIONS + tuple(custom_motions(index))) if P.style == 'academic' else None
    unknown_sec = [(i + 1, s.get('sec')) for i, s in enumerate(P.slides) if s.get('sec') and s.get('sec') not in secs]
    if unknown_sec:
        fails.append(f'설정에 없는 data-sec {unknown_sec}')

    # ── budget ──
    length = cfg.get('length')
    budget_rows, plan_total = [], 0
    for k, s in secs.items():
        plans = [int(float(x.get('plan'))) for x in P.slides if x.get('sec') == k and x.get('plan')]
        n = sum(1 for x in P.slides if x.get('sec') == k)
        budget_rows.append({'key': k, 'name': s.get('name'), 'budget': s.get('budget'), 'slides': n, 'planned': sum(plans), 'planned_slides': len(plans)})
        if s.get('budget') and sum(plans) > s['budget']:
            warns.append(f"구간 {s.get('name')}: 예상 합 {sum(plans)}초가 예산 {s['budget']}초를 넘는다")
    common = [int(float(x.get('plan'))) for x in P.slides if not x.get('sec') and x.get('plan')]
    plan_total = sum(int(float(x.get('plan'))) for x in P.slides if x.get('plan'))
    bsum = sum((s.get('budget') or 0) for s in secs.values())
    if length and bsum > length:
        fails.append(f'구간 예산 합 {bsum}초가 강의 길이 {length}초를 넘는다')
    if length and plan_total > length:
        warns.append(f'슬라이드 예상 합 {plan_total}초가 강의 길이 {length}초를 넘는다')
    if not length:
        warns.append('설정에 length(강의 길이, 초)가 없어 전체 예산을 대조하지 못했다')

    # ── engine & media ──
    deck_v, inst_v = engine_version(sl / 'engine' / 'show-me.js'), engine_version(HERE.parent / 'assets' / 'engine' / 'show-me.js')
    if deck_v is None:
        warns.append('덱에 show-me 엔진 사본(engine/show-me.js)이 없다')
    elif deck_v != inst_v:
        warns.append(f'덱 엔진 {deck_v}와 설치본 {inst_v}가 다르다(갱신은 사용자가 요청할 때만)')
    vids, total = [], 0
    media = sl / 'media'
    if media.exists():
        for p in media.rglob('*'):
            if p.is_file():
                total += p.stat().st_size
            if p.suffix.lower() in VIDEO_EXT and shutil.which('ffprobe'):
                info = probe(p) or {}
                ok = info.get('codec') == 'h264' and info.get('pix_fmt') in ('yuv420p', 'yuvj420p')
                vids.append({'file': str(p.relative_to(sl)), **info, 'ok': ok})
                if not ok:
                    warns.append(f'{p.name}: {info.get("codec")}/{info.get("pix_fmt")} — 브라우저 재생을 위해 prep_media.py video로 H.264 yuv420p로 바꾼다')
    manifest = json.loads((media / 'media.json').read_text()) if (media / 'media.json').exists() else {'files': []}
    onsite = [f['file'] for f in manifest['files'] if f.get('share') == 'onsite-only']

    # ── shoot ──
    shoot = None
    if not a.no_shoot:
        cmd = ['node', str(HERE / 'shoot.mjs'), '--deck', str(index), '--out', str(out / 'shots')]
        for k, v in (('--pw', a.pw), ('--actions', a.actions), ('--only', a.only)):
            if v:
                cmd += [k, v]
        if a.no_auto:
            cmd.append('--no-auto')
        if a.frags:
            cmd.append('--frags')
        if P.style == 'academic':
            cmd.append('--steps')  # 단계마다 한 장씩: shots/sNN-stepK.png, sheet_steps.png
        if (out / 'shots').exists():
            shutil.rmtree(out / 'shots')
        r = subprocess.run(cmd, capture_output=True, text=True)
        print(r.stdout.strip())
        if r.returncode:
            fails.append(f'촬영 실패(exit {r.returncode}): {r.stderr.strip()[-400:]}')
        else:
            shoot = json.loads((out / 'shots' / 'shoot.json').read_text())
            if shoot['errors']:
                fails.append(f"페이지·콘솔 오류 {len(shoot['errors'])}개")
            broken = broken_media(shoot['slides'])
            if broken:
                fails.append(f'깨진 이미지·영상 {broken}')
            if shoot['timer'] is not None and not (shoot['timer'] or {}).get('visible'):
                fails.append('T를 눌러도 타이머가 보이지 않았다')
            shots = sorted((out / 'shots').glob('s[0-9][0-9].png'))
            byn = {s['n']: s for s in shoot['slides']}
            sheet(shots, [f"{p.stem} · {byn.get(int(p.stem[1:]), {}).get('sec') or '-'} · {byn.get(int(p.stem[1:]), {}).get('title', '')[:22]}" for p in shots], out / 'sheet.png')
            stepped = [f for s in shoot['slides'] for f in s.get('steps') or []]
            if stepped:
                sheet([out / 'shots' / f for f in stepped], [f[:-4] for f in stepped], out / 'sheet_steps.png')
            inter = [out / 'shots' / x['shot'] for x in shoot['interactions']]
            sheet(inter, [x['name'] for x in shoot['interactions']], out / 'sheet_interactions.png')
    cmp = None
    if a.baseline and shoot:
        subprocess.run([sys.executable, str(HERE / 'compare_shots.py'), a.baseline, str(out / 'shots'), '--out', str(out / 'compare')], check=True)
        cmp = json.loads((out / 'compare' / 'compare.json').read_text())

    # ── report ──
    res = {'deck': str(index), 'checked': datetime.datetime.now().isoformat(timespec='seconds'), 'engine': {'deck': deck_v, 'installed': inst_v},
           'slides': len(P.slides), 'config': cfg, 'fails': fails, 'warnings': warns, 'missing': missing, 'machine_local': machine_local,
           'budget': budget_rows, 'common_planned': sum(common), 'planned_total': plan_total, 'videos': vids, 'media_mb': round(total / 1e6, 1),
           'onsite_only': onsite, 'style': P.style or 'show-me', 'academic': academic, 'shoot': shoot and {k: shoot[k] for k in ('count', 'timer', 'errors')}, 'compare': cmp and cmp['rows']}
    (out / 'report.json').write_text(json.dumps(res, ensure_ascii=False, indent=1))
    L = [f'# 덱 검사 보고\n', f'- 덱: `{index}`', f'- 검사: {res["checked"]} · 슬라이드 {len(P.slides)}장 · 엔진 덱 {deck_v} / 설치본 {inst_v} · 미디어 {res["media_mb"]} MB',
         f'- 판정: {"자동 검사 실패 " + str(len(fails)) + "건" if fails else "자동 검사 통과"} · 경고 {len(warns)}건\n', '## 자동 검사\n']
    L += [f'- 실패: {x}' for x in fails] + [f'- 경고: {x}' for x in warns] + ([] if fails or warns else ['- 실패·경고 없음'])
    if shoot:
        L += [f"- 촬영: 슬라이드 {len(shoot['slides'])}장, 상호작용 {len(shoot['interactions'])}장, 오류 {len(shoot['errors'])}개",
              f"- 타이머: {shoot['timer']['text'] if shoot['timer'] else '구간 슬라이드 없음'}"]
        L += [f"  - [{e['at']}] {e['kind']}: {e['text'][:160]}" for e in shoot['errors'][:20]]
    L += ['\n## 구간 예산\n', f'강의 길이: {length or "미정"}초 · 구간 예산 합 {bsum}초 · 슬라이드 예상 합 {plan_total}초(구간 밖 {sum(common)}초)\n',
          '| 구간 | 예산(초) | 슬라이드 | 예상 합(초) | 예상 적은 장 |', '| --- | ---: | ---: | ---: | ---: |']
    L += [f"| {b['name']} | {b['budget'] or '-'} | {b['slides']} | {b['planned']} | {b['planned_slides']} |" for b in budget_rows]
    if shoot:
        L += ['\n## 슬라이드\n', '| 장 | 구간 | 제목 | 예상(초) | 화면 밖 | 잘린 글자 |', '| ---: | --- | --- | ---: | ---: | ---: |']
        L += [f"| {s['n']} | {s['sec'] or '-'} | {s['title']} | {s['plan'] or '-'} | {s['outsideCount']} | {s['clippedCount']} |" for s in shoot['slides']]
        det = [(s['n'], x) for s in shoot['slides'] for x in s['outside'][:3]] + [(s['n'], x) for s in shoot['slides'] for x in s['clipped'][:3]]
        L += [f"- {n}장: {x['el']} {x.get('box', x.get('over'))}" for n, x in det[:30]]
    if academic is not None:
        L += ['\n## 학술 덱 검사(취향, 경고만)\n', f'밀도: 성김 ≤ {SPARSE}자, 빽빽 ≥ {DENSE}자(발표자 노트 제외). 판정은 촬영본으로 한다.\n',
              '| 장 | 역할 | 글자 | 밀도 | 단계 | 노트 | 출처 | 걸린 것 |', '| ---: | --- | ---: | --- | ---: | --- | --- | --- |']
        L += [f"| {r['n']} | {r['role'] or '-'} | {r['chars']} | {r['band']} | {r.get('steps') or '-'} | {'있음' if r['notes'] else '-'} | {'있음' if r['source'] else '-'} | {'; '.join(r['issues']) or '-'} |" for r in academic]
    if missing:
        L += ['\n## 없는 파일\n'] + [f"- {m['slide']}장 {m['where']}: `{m['url']}`" for m in missing]
    if machine_local:
        L += ['\n## 이 컴퓨터에서만 열리는 링크\n'] + [f"- {m['slide']}장 `{m['url']}` ({'있음' if m['exists'] else '없음'})" for m in machine_local]
    if cmp:
        ch = [r for r in cmp['rows'] if r.get('changed_px') or 'size_mismatch' in r]
        L += ['\n## 기준 촬영본과 비교\n', f"{len(cmp['rows'])}쌍 중 바뀐 것 {len(ch)}개. 자세한 표와 차이 그림: `compare/compare.md`"]
        L += [f"- {r['after']}: {r.get('changed_pct', '크기 다름')}% {r.get('bbox', '')}" for r in ch]
    if onsite:
        L += ['\n## 현장 전용 자료\n', '공개 게시·예제 재사용을 하지 않는다: ' + ', '.join(onsite)]
    L += ['\n## 눈으로 볼 것(에이전트)\n', '- `sheet.png`, `sheet_interactions.png`, 그리고 글이 많은 장은 `shots/sNN.png`를 원본 크기로 연다.',
          '- 볼 것: 맨 뒷줄에서 읽힐 글자 크기, 한 장에 한 메시지, 겹침·잘림, 영상 첫 프레임이 검은 화면이 아닌지, 청중의 말인지.',
          *(['- 단원형: 목차와 진입장 현재 행, 흑백 SVG의 의미, 제목 중복·잘림, 위치와 쪽수를 PDF와 대조한다.'] if P.sectioned else []),
          *(['- 학술 덱: 한 장에 생각 한 걸음인지, 카드 격자·알약 라벨·장식 아이콘처럼 제품 화면 같은 장이 없는지, 단원 위치와 의도한 강조 외에 색이 번지지 않았는지, 근거 장의 출처 줄이 읽히는지, 수식이 원문 그대로 남지 않고 그려졌는지.', '- 학술 덱 단계: `sheet_steps.png`에서 단계마다 새 생각 하나만 더해지는지, 빨강이 지금 단계 하나만 따라가는지, 지난 것은 회색·검정으로 물러났는지.'] if academic is not None else []),
          '\n## 사람 확인(미확인)\n', '- 발표할 화면(프로젝터·대형 모니터)에서의 가독성과 색', '- 리허설로 잰 구간별 시간(T 타이머)',
          '- 영상 소리와 음량', '- 내용과 말투가 청중에게 맞는지']
    (out / 'report.md').write_text('\n'.join(L) + '\n')
    print(f"report: {out / 'report.md'} · fails {len(fails)} · warnings {len(warns)}")
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
