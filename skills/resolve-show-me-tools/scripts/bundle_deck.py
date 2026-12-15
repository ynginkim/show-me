#!/usr/bin/env python3
"""Bundle a show-me deck into one self-contained HTML file that opens offline (mail it, put it on a USB stick).

usage: bundle_deck.py <project | slides/ | index.html> -o <out.html> [--font <Pretendard file>] [--no-subset]
                      [--katex-fonts core|all] [--max-mb 60]

Inlines every local stylesheet, script, image, poster, video and audio as <style>, <script> and data: URLs.
- Fonts: each @font-face in a local stylesheet keeps one source (woff2 first). Text fonts are subset to the
  characters the deck can show (index.html, scripts, plus ASCII and common punctuation) with fontTools
  (pyftsubset; woff2 needs brotli). Without fontTools/brotli, or with --no-subset, the whole font is embedded.
- If no stylesheet declares Pretendard but the deck uses it (for example new_deck.py --no-fonts), Pretendard is
  taken from --font, a local font folder or the jsdelivr copy new_deck.py uses, and subset; otherwise the
  bundle falls back to system fonts with a warning.
- KaTeX fonts are never subset (math glyphs come from the rendered formula, not the source text). --katex-fonts core
  (default) keeps the common faces (Main, Math italic, AMS, Size1–4); all keeps every face.
- data-zoom that points at the image's own src becomes data-zoom="#self" (resolved at the end of the body).
Prints the size and anything it could not inline; exit 1 if a local reference is left or the file is over --max-mb.
"""
import argparse, base64, mimetypes, re, shutil, subprocess, sys, tempfile
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, unquote

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from new_deck import FONTS, find_local, is_font  # noqa: E402

KATEX_CORE = {'KaTeX_Main-Regular', 'KaTeX_Main-Bold', 'KaTeX_Main-Italic', 'KaTeX_Math-Italic', 'KaTeX_AMS-Regular',
              'KaTeX_Size1-Regular', 'KaTeX_Size2-Regular', 'KaTeX_Size3-Regular', 'KaTeX_Size4-Regular'}
EXTRA = '…·—–“”‘’«»×÷±°θπ→←↑↓✓✕•№%‰'
MIME = {'.woff2': 'font/woff2', '.woff': 'font/woff', '.ttf': 'font/ttf', '.otf': 'font/otf', '.svg': 'image/svg+xml',
        '.webp': 'image/webp', '.mp4': 'video/mp4', '.webm': 'video/webm', '.mp3': 'audio/mpeg', '.m4a': 'audio/mp4', '.json': 'application/json'}
CSS_URL = re.compile(r"""/\*.*?\*/|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\burl\(\s*(?P<url>"[^"]*"|'[^']*'|[^)"'\s]+)\s*\)""", re.I | re.S)
CSS_ASSET = re.compile(r'(?P<face>@font-face\s*\{[^}]*\})|' + CSS_URL.pattern, CSS_URL.flags)
ATTR = re.compile(r"""\s([^\s=/>]+)\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+)""")
MEDIA = {'src', 'poster', 'data-src', 'data-zoom', 'data-audio', 'href'}


class DeckHTML(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.source, self.cursor = source, 0
        self.lines = [0] + [m.end() for m in re.finditer('\n', source)]
        self.parts, self.tags, self.ends = [], [], {}
        self.feed(source)
        self.close()
        self.parts.append(source[self.cursor:])

    def slot(self, text):
        line, col = self.getpos()
        start = self.lines[line - 1] + col
        self.parts.extend((self.source[self.cursor:start], text))
        self.cursor = start + len(text)
        return len(self.parts) - 1

    def handle_starttag(self, tag, attrs):
        self.tags.append((self.slot(self.get_starttag_text()), tag, dict(attrs)))

    def handle_data(self, data):
        if self.cdata_elem == 'style':
            self.tags.append((self.slot(data), 'css', {}))

    def handle_endtag(self, tag):
        if tag in ('head', 'body'):
            self.ends[tag] = self.slot('')


def data_url(p: Path, ref=''):
    mime = MIME.get(p.suffix.lower()) or mimetypes.guess_type(p.name)[0] or 'application/octet-stream'
    fragment = '#' + quote(ref.partition('#')[2], safe='%') if '#' in ref else ''
    return f'data:{mime};base64,' + base64.b64encode(p.read_bytes()).decode() + fragment


def can_subset():
    try:
        import fontTools.subset  # noqa: F401
        import brotli  # noqa: F401
        return True
    except ImportError:
        return False


def subset(font: Path, chars: str, td: Path):
    tf, out = td / 'chars.txt', td / (font.stem + '.sub.woff2')
    tf.write_text(chars)
    r = subprocess.run([sys.executable, '-m', 'fontTools.subset', str(font), f'--text-file={tf}', '--flavor=woff2',
                        f'--output-file={out}', '--layout-features=*', '--no-hinting'], capture_output=True, text=True)
    return out if r.returncode == 0 and out.exists() else None


def main():
    ap = argparse.ArgumentParser(description='show-me 덱을 인터넷 없이 열리는 HTML 한 파일로 묶는다(CSS·JS·그림·영상·글꼴 포함, 본문 글꼴은 쓰는 글자만).')
    ap.add_argument('deck', help='프로젝트, slides/ 폴더 또는 index.html')
    ap.add_argument('-o', '--out', required=True, help='만들 HTML 파일')
    ap.add_argument('--font', help='덱에 Pretendard 파일이 없을 때 넣을 글꼴(woff2/ttf/otf). 없으면 로컬 글꼴 폴더, 그다음 jsdelivr')
    ap.add_argument('--no-subset', action='store_true', help='본문 글꼴을 줄이지 않고 통째로 넣는다')
    ap.add_argument('--katex-fonts', choices=('core', 'all'), default='core', help='KaTeX 글꼴: core(자주 쓰는 9개, 기본) 또는 all')
    ap.add_argument('--max-mb', type=float, default=60, help='이보다 크면 exit 1(기본 60)')
    a = ap.parse_args()
    t = Path(a.deck).resolve()
    index = t if t.suffix == '.html' else (t / 'index.html' if (t / 'index.html').exists() else t / 'slides' / 'index.html')
    if not index.exists():
        sys.exit(f'index.html을 찾지 못했다: {t}')
    root, html, notes = index.parent, index.read_text(), []
    do_sub = not a.no_subset and can_subset()
    if not a.no_subset and not do_sub:
        notes.append('fontTools 또는 brotli가 없어 글꼴을 통째로 넣었다(pip install fonttools brotli).')

    left = set()

    def local(base: Path, *refs: str):
        missing = []
        for ref in refs:
            ref = ref.strip()
            if not ref or re.match(r'^(?:#|//|[a-z][\w+.-]*:)', ref, re.I):
                continue
            path = base / unquote(re.split(r'[?#]', ref, maxsplit=1)[0])
            if path.is_file():
                return path
            missing.append(ref)
        left.update(missing)
        return None

    page = DeckHTML(html)
    scripts = {attrs['src']: local(root, attrs['src']) for _, tag, attrs in page.tags if tag == 'script' and attrs.get('src')}
    chars = set(html) | {chr(c) for c in range(32, 127)} | set(EXTRA)
    for p in scripts.values():
        if p and 'katex' not in p.name:
            chars |= set(p.read_text(errors='replace'))
    chars = ''.join(sorted(c for c in chars if ord(c) >= 32))
    td = Path(tempfile.mkdtemp(prefix='bundle-'))
    families = set()

    def font_src(fp: Path, family: str):
        if do_sub and not family.startswith('KaTeX'):
            s = subset(fp, chars, td)
            if s:
                return data_url(s), 'woff2'
            notes.append(f'{fp.name}: 부분 집합 실패, 통째로 넣었다')
        return data_url(fp), {'.woff2': 'woff2', '.woff': 'woff', '.otf': 'opentype'}.get(fp.suffix.lower(), 'truetype')

    def inline_css(css: str, base: Path):
        def face(rule):
            fam = (re.search(r'font-family:\s*([^;]+);', rule) or [None, ''])[1].strip().strip('"\'')
            if fam.startswith('KaTeX') and a.katex_fonts == 'core':
                names = re.findall(r'url\(["\']?[^)"\']*?(KaTeX_[A-Za-z0-9-]+)\.', rule)
                if names and names[0] not in KATEX_CORE:
                    return ''
            urls = [u['url'].strip('"\'') for u in CSS_URL.finditer(rule) if u['url']]
            urls.sort(key=lambda u: not u.endswith('.woff2'))
            fp = local(base, *urls)
            families.add(fam)
            if not fp:
                return rule
            url, fmt = font_src(fp, fam)
            return re.sub(r'src\s*:[^;}]+', f'src: url({url}) format("{fmt}")', rule, count=1, flags=re.I)

        def asset(m):
            if m['face']:
                return face(m['face'])
            if not m['url']:
                return m[0]
            ref = m['url'].strip('"\'')
            p = local(base, ref)
            return f'url({data_url(p, ref)})' if p else m[0]

        return CSS_ASSET.sub(asset, css)

    self_zoom = False

    def inline_tag(raw, tag, attrs):
        if tag == 'css':
            return inline_css(raw, root)
        if tag == 'link' and 'stylesheet' in (attrs.get('rel') or '').lower().split():
            p = local(root, attrs.get('href') or '')
            return '<style>\n' + inline_css(p.read_text(errors='replace'), p.parent) + '\n</style>' if p else raw
        if tag == 'script':
            p = scripts.get(attrs.get('src'))
            return '<script>\n' + p.read_text(errors='replace').replace('</script', '<\\/script') + '\n' if p else raw

        def attr(m):
            nonlocal self_zoom
            name = m[1].lower()
            ref = attrs.get(name)
            if not ref:
                return m[0]
            if name == 'style':
                css = inline_css(ref, root)
                return f' style="{escape(css)}"' if css != ref else m[0]
            if name not in MEDIA:
                return m[0]
            p = local(root, ref)
            if tag == 'img' and name == 'data-zoom' and (ref == '#self' or (p and ref == attrs.get('src'))):
                self_zoom = True
                return ' data-zoom="#self"'
            return f' {name}="{data_url(p, ref)}"' if p else m[0]

        return ATTR.sub(attr, raw)

    for i, tag, attrs in page.tags:
        page.parts[i] = inline_tag(page.parts[i], tag, attrs)

    # Pretendard for decks that use it without shipping it
    if 'Pretendard' not in families and any('Pretendard' in part for part in page.parts) and 'head' in page.ends:
        fp = Path(a.font) if a.font else find_local(FONTS[0][3])
        if not fp:
            fp = td / FONTS[0][0]
            subprocess.run(['curl', '-sfL', '--max-time', '90', '-o', str(fp), FONTS[0][4]], capture_output=True)
        if fp and is_font(fp):
            url, fmt = font_src(fp, 'Pretendard')
            page.parts[page.ends['head']] = f'<style>@font-face {{ font-family: "Pretendard"; src: url({url}) format("{fmt}"); font-weight: 45 920; }}</style>\n'
            notes.append(f'Pretendard: {fp.name}에서 넣었다')
        else:
            notes.append('Pretendard를 찾지 못해 시스템 글꼴로 보인다(--font로 지정)')

    if self_zoom:
        fix = "<script>document.querySelectorAll('img[data-zoom=\"#self\"]').forEach(i => { i.dataset.zoom = i.currentSrc || i.src; });</script>\n"
        page.parts.insert(page.ends.get('body', len(page.parts)), fix)
    html = ''.join(page.parts)
    out = Path(a.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html)
    shutil.rmtree(td, ignore_errors=True)
    mb = out.stat().st_size / 1e6
    print(f'{out} · {mb:.2f} MB')
    for n in notes:
        print('- ' + n)
    if left:
        print('남은 로컬 참조(열리지 않는다): ' + ', '.join(sorted(left)))
    if mb > a.max_mb:
        print(f'파일이 {a.max_mb:g} MB를 넘는다. 영상은 줄이거나(prep_media.py) 링크로 둔다.')
    sys.exit(1 if left or mb > a.max_mb else 0)


if __name__ == '__main__':
    main()
