#!/usr/bin/env python3
"""Create (or refresh) a show-me deck project.

usage: new_deck.py <project> [--title "제목"] [--kicker "20분 강의 · ..."] [--style show-me|academic] [--academic-layout sections|classic] [--no-math] [--no-fonts] [--update-engine]

Creates <project>/slides/{index.html, deck.css, scenes.js, engine/, fonts/, media/} and <project>/qa/deck/.
- --style academic: the starter is assets/template-academic/ (white page, sans-serif text, one red accent, argument roles, speaker notes)
  plus builds.js and builds.css (step-by-step builds: data-step, data-motion).
- KaTeX (MIT) is copied into slides/vendor/katex/ from the npm tarball
  unless --no-math or the download fails; then the KaTeX block is removed from the new index.html so no request fails.
- Never overwrites index.html, deck.css, scenes.js, builds.js, builds.css (the deck owns them after creation).
- engine/: copied from this skill's assets. If the deck already has an engine that differs, it is left alone and
  reported, unless --update-engine: then the old copy is kept in slides/engine/.prev-<version>-<time>/.
- fonts/: Pretendard (variable) and JetBrains Mono 500/700, SIL OFL. Copied from local font folders when present,
  otherwise downloaded (jsdelivr). Only fonts actually present are written to fonts/fonts.css, so a missing font
  never becomes a failed request. --no-fonts skips this (system fonts are used).
Prints a JSON summary."""
import html, argparse, datetime, filecmp, json, re, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / 'assets'
LOCAL_DIRS = [Path.home() / 'Library/Fonts', Path('/Library/Fonts'), Path.home() / '.local/share/fonts', Path('/usr/share/fonts')]
KATEX = '0.16.22'
KATEX_URL = f'https://registry.npmjs.org/katex/-/katex-{KATEX}.tgz'
FONTS = [  # (file name in fonts/, family, weight, local file names to look for, download url)
    ('PretendardVariable.woff2', 'Pretendard', '45 920', ['PretendardVariable.woff2', 'PretendardVariable.ttf'],
     'https://cdn.jsdelivr.net/npm/pretendard@1.3.9/dist/web/variable/woff2/PretendardVariable.woff2'),
    ('JetBrainsMono-500.ttf', 'JB', '400 600', ['JetBrainsMono-Medium.ttf', 'JetBrainsMono-500.ttf'],
     'https://cdn.jsdelivr.net/gh/JetBrains/JetBrainsMono@2.304/fonts/ttf/JetBrainsMono-Medium.ttf'),
    ('JetBrainsMono-700.ttf', 'JB', '700 800', ['JetBrainsMono-Bold.ttf', 'JetBrainsMono-700.ttf'],
     'https://cdn.jsdelivr.net/gh/JetBrains/JetBrainsMono@2.304/fonts/ttf/JetBrainsMono-Bold.ttf'),
]


def engine_version(p: Path):
    m = re.search(r'show-me engine (\S+)', p.read_text(errors='replace')[:300]) if p.exists() else None
    return m.group(1) if m else None


def is_font(p: Path):
    if not p.exists() or p.stat().st_size < 1000:
        return False
    head = p.read_bytes()[:4]
    return head in (b'wOF2', b'wOFF', b'\x00\x01\x00\x00', b'OTTO', b'true')


def find_local(names):
    for d in LOCAL_DIRS:
        if not d.exists():
            continue
        for n in names:
            for p in d.rglob(n):
                return p
    return None


def setup_fonts(fdir: Path, fonts=FONTS):
    fdir.mkdir(parents=True, exist_ok=True)
    faces, notes = [], []
    for fname, fam, wt, local_names, url in fonts:
        dst = fdir / fname
        if not is_font(dst):
            src = find_local(local_names)
            if src and src.suffix == dst.suffix:
                shutil.copy2(src, dst); notes.append(f'{fname}: 로컬 복사 ({src})')
            else:
                r = subprocess.run(['curl', '-sfL', '--max-time', '90', '-o', str(dst), url], capture_output=True)
                if r.returncode == 0 and is_font(dst):
                    notes.append(f'{fname}: 내려받음 ({url})')
                else:
                    dst.unlink(missing_ok=True); notes.append(f'{fname}: 확보 실패 — 시스템 글꼴로 대체된다. 직접 넣으려면 fonts/{fname}')
                    continue
        fmt = 'woff2-variations' if fname.endswith('.woff2') and fam == 'Pretendard' else ('woff2' if fname.endswith('.woff2') else ('opentype' if fname.endswith('.otf') else 'truetype'))
        faces.append(f'@font-face {{ font-family: "{fam}"; src: url("{fname}") format("{fmt}"); font-weight: {wt}; }}')
    (fdir / 'fonts.css').write_text('/* new_deck.py가 만든다. 실제로 있는 글꼴만 적는다(SIL OFL: Pretendard, JetBrains Mono). */\n' + '\n'.join(faces) + '\n')
    return len(faces), notes


KATEX_REQUIRED = ('katex.min.js', 'katex.min.css', 'auto-render.min.js')


def katex_complete(vdir: Path):
    """Installed only when the script, stylesheet, auto-render and at least one woff2 font are all present."""
    fonts = vdir / 'fonts'
    return all((vdir / f).is_file() and (vdir / f).stat().st_size > 0 for f in KATEX_REQUIRED)         and fonts.is_dir() and any(fonts.glob('*.woff2'))


def setup_katex(vdir: Path):
    """Copy KaTeX's minified script, auto-render, stylesheet and woff2 fonts from the npm tarball.
    Returns a note, or None on any failure (curl missing, network error, broken or partial archive).
    On failure the vendor/katex folder is removed, so a partial copy is never left behind or mistaken for an install."""
    import tarfile, tempfile
    if katex_complete(vdir):
        return 'vendor/katex: 이미 있다'
    ok = False
    try:
        with tempfile.TemporaryDirectory() as td:
            tgz = Path(td) / 'katex.tgz'
            r = subprocess.run(['curl', '-sfL', '--max-time', '90', '-o', str(tgz), KATEX_URL], capture_output=True)
            if r.returncode == 0 and tgz.exists():
                with tarfile.open(tgz) as tf:
                    want = {'package/dist/katex.min.js': 'katex.min.js', 'package/dist/katex.min.css': 'katex.min.css',
                            'package/dist/contrib/auto-render.min.js': 'auto-render.min.js', 'package/LICENSE': 'LICENSE'}
                    (vdir / 'fonts').mkdir(parents=True, exist_ok=True)
                    for m in tf.getmembers():
                        if not m.isfile():
                            continue
                        if m.name in want:
                            dst = vdir / want[m.name]
                        elif m.name.startswith('package/dist/fonts/') and m.name.endswith('.woff2'):
                            dst = vdir / 'fonts' / Path(m.name).name
                        else:
                            continue
                        dst.write_bytes(tf.extractfile(m).read())
                ok = katex_complete(vdir)
    except (OSError, tarfile.TarError, EOFError) as e:  # OSError covers a missing curl (FileNotFoundError)
        print(f'경고: KaTeX를 받지 못했다 ({type(e).__name__}: {e})', file=sys.stderr)
    if not ok:
        shutil.rmtree(vdir, ignore_errors=True)
        if vdir.parent.exists() and not any(vdir.parent.iterdir()):
            vdir.parent.rmdir()
        return None
    return f'vendor/katex: KaTeX {KATEX} (MIT) 내려받음 ({KATEX_URL})'


def strip_block(txt: str, name: str):
    return re.sub(r'[ \t]*<!-- ' + name + r':start -->.*?<!-- ' + name + r':end -->\n?', '', txt, flags=re.S)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project')
    ap.add_argument('--title', default='제목')
    ap.add_argument('--kicker', default='강의 자료')
    ap.add_argument('--style', choices=('show-me', 'academic'), default='show-me', help='starter template: show-me (default) or academic')
    ap.add_argument('--academic-layout', choices=('sections', 'classic'), help='academic only: sections (default), classic on explicit request')
    ap.add_argument('--no-math', action='store_true', help='academic: do not copy KaTeX; the math block is removed from the new index.html')
    ap.add_argument('--no-fonts', action='store_true')
    ap.add_argument('--live', action='store_true', help='include live classroom assets in a new HTML deck')
    ap.add_argument('--update-engine', action='store_true')
    a = ap.parse_args()
    if a.academic_layout and a.style != 'academic':
        ap.error('--academic-layout requires --style academic')
    proj = Path(a.project).resolve()
    sl = proj / 'slides'
    for d in (sl / 'engine', sl / 'media', proj / 'qa' / 'deck'):
        d.mkdir(parents=True, exist_ok=True)
    made, kept = [], []
    academic = a.style == 'academic'
    tpl = ASSETS / ('template-academic' if academic else 'template')
    if a.live:
        for name in ('live.css', 'live.js'):
            if (sl / name).exists():
                kept.append(name)
            else:
                shutil.copy2(ASSETS.parent / 'live' / 'public' / name, sl / name)
                made.append(name)
    math = None
    if academic and not a.no_math and not (sl / 'index.html').exists():
        math = setup_katex(sl / 'vendor' / 'katex')
    for name in ('index.html', 'deck.css', 'scenes.js') + (('builds.js', 'builds.css') if academic else ()):
        dst = sl / name
        if dst.exists():
            kept.append(name); continue
        classic = a.academic_layout == 'classic' and name == 'index.html'
        txt = (tpl / ('classic.html' if classic else name)).read_text()
        if academic and name == 'index.html':
            title_json = json.dumps(a.title, ensure_ascii=False).replace('<', r'\u003c')
            txt = txt.replace('"{{TITLE}}"', title_json)
            txt = txt.replace('{{TITLE}}', html.escape(a.title)).replace('{{KICKER}}', html.escape(a.kicker))
        else:
            txt = txt.replace('{{TITLE}}', a.title).replace('{{KICKER}}', a.kicker)
        if name == 'index.html' and academic and not math:
            txt = strip_block(txt, 'katex')
        if a.live and name == 'index.html':
            css = '<link rel="stylesheet" href="deck.css">'
            js = '<script src="engine/show-me.js"></script>'
            txt = txt.replace(css, css + '\n<link rel="stylesheet" href="live.css">')
            txt = txt.replace(js, '<script src="live.js"></script>\n' + js)
        dst.write_text(txt); made.append(name)
    # engine copy
    src_e, dst_e = ASSETS / 'engine', sl / 'engine'
    installed = engine_version(src_e / 'show-me.js')
    deck_v = engine_version(dst_e / 'show-me.js')
    same = all((dst_e / f.name).exists() and filecmp.cmp(f, dst_e / f.name, shallow=False) for f in src_e.iterdir())
    engine = {'installed': installed, 'deck_before': deck_v, 'action': 'same' if same else None}
    if not same:
        if deck_v is None or a.update_engine:
            if deck_v is not None:
                bk = dst_e / f'.prev-{deck_v}-{datetime.datetime.now():%Y%m%d-%H%M%S}'
                bk.mkdir()
                for f in dst_e.glob('show-me.*'):
                    shutil.copy2(f, bk / f.name)
                engine['backup'] = str(bk)
            for f in src_e.iterdir():
                shutil.copy2(f, dst_e / f.name)
            engine['action'] = 'copied' if deck_v is None else 'updated'
        else:
            engine['action'] = 'differs-kept'
            engine['note'] = '덱의 엔진이 설치본과 다르다. 그대로 두었다. 갱신하려면 --update-engine(수정 전 촬영본을 먼저 남긴다)'
    fonts = {'skipped': True}
    if not a.no_fonts:
        n, notes = setup_fonts(sl / 'fonts', FONTS)
        fonts = {'faces': n, 'notes': notes}
    elif not (sl / 'fonts' / 'fonts.css').exists():
        (sl / 'fonts').mkdir(exist_ok=True)
        (sl / 'fonts' / 'fonts.css').write_text('/* --no-fonts: 시스템 글꼴을 쓴다 */\n')
    out = {'project': str(proj), 'slides': str(sl), 'style': a.style, 'made': made, 'kept': kept, 'engine': engine, 'fonts': fonts}
    if academic:
        out['math'] = math or ('--no-math: 수식 블록을 뺐다' if a.no_math else ('기존 덱: 건드리지 않았다' if 'index.html' in kept else 'KaTeX 확보 실패: 수식 블록을 뺐다. 다시 받으려면 slides/vendor/katex/를 채우고 index.html에 블록을 되돌린다'))
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
