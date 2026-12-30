#!/usr/bin/env python3
"""Repository tests for the show-me runtime tools (not installed with the skills).

usage: python3 scripts/test_tools.py [--no-browser]

Works on copies in a temporary folder; the repository and any Lightplay project are not modified.
1. new_deck: creates files, never overwrites index.html/deck.css/scenes.js, keeps a different engine unless
   --update-engine, and then backs up the old engine.
2. check_deck static faults (no browser): missing media file, unknown data-sec, budgets over the talk length,
   invalid data-chap → exit 1 with the matching message. The clean sample passes.
3. check_deck browser faults (skipped with --no-browser or when preflight cannot shoot): a scenes.js exception
   is reported as a page error and fails the check.
5. academic style: new_deck --style academic (offline: --no-fonts --no-math) gives the academic starter without the
   KaTeX block; the starter and examples/academic-deck pass with no taste warnings; injected product-UI class, a
   missing source line, missing speaker notes and a monotone run of sparse slides are warned (exit stays 0).
7. academic builds: new_deck copies builds.js/builds.css; builds.js and check_deck agree on the data-motion
   vocabulary; check_deck warns on a diagram without steps, step gaps, an inner step not after its outer one and an
   unknown data-motion (a name defined in scenes.js is known); bundle_deck inlines everything into one file and
   exits 1 on a missing file; scripts/test_builds.mjs drives the step system in Chrome (browser only).
4. import_lightplay: a fake Lightplay project is imported (share copy, chapters from timeline.json, provenance
   in media.json) and stays byte-identical; a folder without the contract exits 2."""
import hashlib, json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / 'skills/resolve-show-me-tools/scripts'
SAMPLE = ROOT / 'examples/sample-deck'
PY = sys.executable
results = []


def run(*cmd, **kw):
    return subprocess.run([str(c) for c in cmd], capture_output=True, text=True, **kw)


def check(name, cond, detail=''):
    results.append((name, bool(cond), detail))
    print(('PASS ' if cond else 'FAIL ') + name + (f' — {detail}' if detail and not cond else ''))


def tree_hash(p: Path):
    return {str(f.relative_to(p)): hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(p.rglob('*')) if f.is_file()}


def copy_sample(tmp: Path, name: str):
    dst = tmp / name
    shutil.copytree(SAMPLE, dst, ignore=shutil.ignore_patterns('qa', 'sources'))
    return dst


def main():
    browser = '--no-browser' not in sys.argv
    if browser:
        pf = json.loads(run(PY, D / 'preflight.py').stdout)
        browser = pf['can']['shoot_and_check']
        if not browser:
            print('SKIP browser tests: ' + '; '.join(pf['todo']))
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        for style in ('show-me', 'academic'):
            live = tmp / ('live-' + style)
            cmd = (PY, D / 'new_deck.py', live, '--style', style, '--no-fonts', '--no-math', '--live')
            run(*cmd)
            sl = live / 'slides'
            src = (sl / 'index.html').read_text()
            check('live script precedes engine ' + style, src.index('live.js') < src.index('engine/show-me.js')
                  and 'live.css' in src and (sl / 'live.css').is_file())
            (sl / 'live.js').write_text('// customized')
            run(*cmd)
            check('keep live edits ' + style, (sl / 'live.js').read_text() == '// customized')
        # 1. new_deck
        p = tmp / 'deck1'
        r = json.loads(run(PY, D / 'new_deck.py', p, '--title', '테스트', '--no-fonts').stdout)
        check('new_deck creates files', r['made'] == ['index.html', 'deck.css', 'scenes.js'] and r['engine']['action'] == 'copied')
        (p / 'slides/index.html').write_text('<!-- edited -->')
        (p / 'slides/engine/show-me.js').write_text('/* show-me engine 0.0.9 */')
        r = json.loads(run(PY, D / 'new_deck.py', p, '--no-fonts').stdout)
        check('new_deck keeps edited index.html', (p / 'slides/index.html').read_text() == '<!-- edited -->' and 'index.html' in r['kept'])
        check('new_deck keeps a different engine by default', r['engine']['action'] == 'differs-kept' and 'show-me engine 0.0.9' in (p / 'slides/engine/show-me.js').read_text())
        r = json.loads(run(PY, D / 'new_deck.py', p, '--no-fonts', '--update-engine').stdout)
        bk = Path(r['engine'].get('backup', '/nonexistent'))
        check('new_deck --update-engine backs up the old engine', r['engine']['action'] == 'updated' and (bk / 'show-me.js').read_text() == '/* show-me engine 0.0.9 */')

        # 5. academic style
        p = tmp / 'deck_ac'
        r = json.loads(run(PY, D / 'new_deck.py', p, '--style', 'academic', '--title', '학술', '--no-fonts', '--no-math').stdout)
        idx = (p / 'slides/index.html').read_text()
        check('new_deck --style academic: academic starter, no KaTeX block with --no-math',
              r['style'] == 'academic' and 'data-style="academic"' in idx and 'katex' not in idx and 'math' in r)
        r = run(PY, D / 'check_deck.py', p, '--no-shoot')
        rep = json.loads((p / 'qa/deck/report.json').read_text())
        check('academic starter: no taste warnings', r.returncode == 0 and rep['style'] == 'academic' and rep['academic']
              and not any(w.startswith('학술 덱') for w in rep['warnings']), rep['warnings'])
        classic = tmp / 'classic'
        r = run(PY, D / 'new_deck.py', classic, '--style', 'academic', '--academic-layout', 'classic', '--no-fonts', '--no-math')
        check('explicit classic preserves original academic layout', r.returncode == 0
              and 'data-layout=' not in (classic / 'slides/index.html').read_text()
              and run(PY, D / 'check_deck.py', classic, '--no-shoot').returncode == 0)
        check('academic layout option requires academic style',
              run(PY, D / 'new_deck.py', classic, '--academic-layout', 'classic').returncode == 2)
        check('academic default uses section navigation', 'data-layout="sections"' in idx and idx.count('class="slide entry"') == 2)
        fixture = tmp / 'structure'
        shutil.copytree(p, fixture)
        svg = re.search(r'<svg.*?</svg>', idx, re.S)[0]
        for case, content, expected in [
            ('missing SVG', idx.replace(svg, ''), 1),
            ('duplicate SVG', idx.replace(svg, svg+svg), 1),
            ('duplicate title', idx.replace(svg, '<h1>제목</h1>'+svg), 1),
            ('wrong unit', idx.replace('data-sec="distance"', 'data-sec="speed"', 1), 1),
            ('outline', idx.replace(svg, '').replace('<html ', '<html data-stage="outline" '), 0),
        ]:
            (fixture / 'slides/index.html').write_text(content)
            r = run(PY, D / 'check_deck.py', fixture, '--no-shoot')
            report = json.loads((fixture / 'qa/deck/report.json').read_text())
            check('section layout: '+case, r.returncode == expected and (expected or any('SVG' in w for w in report['warnings'])), r.stderr)
        ac = tmp / 'ac_clean'
        shutil.copytree(ROOT / 'examples/academic-deck', ac, ignore=shutil.ignore_patterns('qa', 'sources'))
        r = run(PY, D / 'check_deck.py', ac, '--no-shoot')
        rep = json.loads((ac / 'qa/deck/report.json').read_text())
        check('academic example passes with no warnings', r.returncode == 0 and rep['warnings'] == [], rep['warnings'])
        f = ac / 'slides/index.html'
        t = f.read_text().replace('<p class="source">그림:', '<p class="caption">그림:').replace('<div class="split">', '<div class="split cards">')
        f.write_text(t.replace('<aside class="notes">[7]', '<div hidden>[7]').replace('[7] 답을 바로 주지 않습니다. 도시를 하나 더 고른다면 어디가 좋을지 물어봅니다.</aside>', '</div>'))
        r = run(PY, D / 'check_deck.py', ac, '--no-shoot')
        ws = ' '.join(json.loads((ac / 'qa/deck/report.json').read_text())['warnings'])
        check('academic taste warnings: product UI, missing source, missing notes', r.returncode == 0 and '제품 UI' in ws and '출처 줄' in ws and '노트' in ws, ws)
        mono = tmp / 'ac_mono' / 'slides'
        mono.mkdir(parents=True)
        sl = ''.join(f'<section class="slide" data-role="명제"><div class="center"><p class="statement">짧은 문장 {i}</p></div><aside class="notes">[{i}] 노트</aside></section>' for i in range(1, 8))
        (mono / 'index.html').write_text('<html data-style="academic"><body>' + sl + '<script type="application/json" id="showme-config">{"length": 600}</script></body></html>')
        r = run(PY, D / 'check_deck.py', mono, '--no-shoot')
        ws = ' '.join(json.loads((mono.parent / 'qa/deck/report.json').read_text())['warnings'])
        check('academic monotone density warned', r.returncode == 0 and '단조롭다' in ws and '빽빽한 장이 하나도 없다' in ws, ws)

        # 6. review fixes (PR #1): KaTeX install failures and elements outside slides
        nocurl = tmp / 'nocurl_bin'
        nocurl.mkdir()
        (nocurl / 'python3').symlink_to(sys.executable)
        env = dict(os.environ, PATH=str(nocurl))
        p = tmp / 'deck_nocurl'
        rr = run(PY, D / 'new_deck.py', p, '--style', 'academic', '--title', '학술', '--no-fonts', env=env)
        idx = (p / 'slides/index.html').read_text() if (p / 'slides/index.html').exists() else ''
        out = json.loads(rr.stdout) if rr.returncode == 0 and rr.stdout.strip() else {}
        check('academic deck is created without KaTeX when curl is missing',
              rr.returncode == 0 and idx and 'katex' not in idx and '실패' in str(out.get('math'))
              and not (p / 'slides/vendor/katex').exists(), rr.stderr[-300:])
        part = tmp / 'deck_partial'
        kv = part / 'slides/vendor/katex'
        (kv / 'fonts').mkdir(parents=True)
        for n in ('katex.min.js', 'katex.min.css'):
            (kv / n).write_text('/* partial */')
        (kv / 'fonts' / 'KaTeX_Main-Regular.woff2').write_bytes(b'wOF2')
        rr = run(PY, D / 'new_deck.py', part, '--style', 'academic', '--title', '학술', '--no-fonts', env=env)
        idx = (part / 'slides/index.html').read_text() if (part / 'slides/index.html').exists() else ''
        check('partial KaTeX (auto-render missing) is not treated as installed',
              rr.returncode == 0 and idx and 'katex' not in idx and not kv.exists(), rr.stderr[-300:])

        def academic_rows(name, footer):
            d = tmp / name / 'slides'
            d.mkdir(parents=True)
            slides = ('<section class="slide" data-role="질문"><div class="center"><p class="question">왜?</p></div><aside class="notes">[1] 노트</aside></section>'
                      '<section class="slide evidence" data-role="근거"><h2 class="t">근거</h2><div class="evidence"><figure></figure>'
                      '<div class="evidence-copy"><p class="claim">주장</p></div></div><aside class="notes">[2] 노트</aside></section>')
            (d / 'index.html').write_text('<html data-style="academic"><body>' + slides + footer
                                          + '<script type="application/json" id="showme-config">{"length": 600}</script></body></html>')
            run(PY, D / 'check_deck.py', d.parent, '--no-shoot')
            rep = json.loads((d.parent / 'qa/deck/report.json').read_text())
            return rep['academic'], [w for w in rep['warnings'] if w.startswith('학술 덱')]
        plain, plain_w = academic_rows('ac_footer_no', '')
        foot, foot_w = academic_rows('ac_footer_yes', '<footer><p class="source">출처: 페이지 푸터</p></footer>')
        check('footer after the last slide does not change char counts or the missing-source warning',
              [r['chars'] for r in plain] == [r['chars'] for r in foot] and [r['source'] for r in plain] == [r['source'] for r in foot]
              and any('출처 줄' in w for w in plain_w) and plain_w == foot_w, (plain, foot, plain_w, foot_w))
        nested, _ = academic_rows('ac_nested', '')
        d = tmp / 'ac_nested' / 'slides/index.html'
        d.write_text(d.read_text().replace('<div class="evidence">', '<section class="inner"><div class="evidence">')
                     .replace('<aside class="notes">[2]', '</section><aside class="notes">[2]'))
        run(PY, D / 'check_deck.py', d.parent.parent, '--no-shoot')
        rep = json.loads((tmp / 'ac_nested' / 'qa/deck/report.json').read_text())
        check('a nested <section> inside a slide does not close the slide early',
              rep['academic'][1]['chars'] == nested[1]['chars'] and rep['academic'][1]['notes'], (nested, rep['academic']))

        # 7. academic builds
        sl_ac, tpl = tmp / 'deck_ac' / 'slides', D.parent / 'assets/template-academic'
        check('new_deck --style academic copies builds.js and builds.css',
              all((sl_ac / n).read_bytes() == (tpl / n).read_bytes() for n in ('builds.js', 'builds.css'))
              and '<script src="builds.js"></script>' in (sl_ac / 'index.html').read_text())
        js_motions = re.search(r"const MOTIONS = \[([^\]]*)\]", (tpl / 'builds.js').read_text()).group(1)
        py_motions = re.search(r"^MOTIONS = \(([^)]*)\)", (D / 'check_deck.py').read_text(), re.M).group(1)
        check('builds.js and check_deck.py share the data-motion vocabulary',
              re.findall(r"'([a-z]+)'", js_motions) == re.findall(r"'([a-z]+)'", py_motions), (js_motions, py_motions))
        st = tmp / 'ac_steps' / 'slides'
        st.mkdir(parents=True)
        dia = lambda inner: f'<svg class="diagram" viewBox="0 0 100 100">{inner}</svg>'
        sl = [dia('<line x1="0" y1="0" x2="9" y2="9"/><circle cx="5" cy="5" r="2"/><text x="1" y="1">a</text>'),
              '<p data-step="1">a</p><p data-step="3">b</p>',
              dia('<g data-step="2"><line data-step="1" x1="0" y1="0" x2="9" y2="9"/></g>'),
              dia('<line data-step="1" data-motion="wobble" x1="0" y1="0" x2="9" y2="9"/><g data-step="2" data-motion="ticks"></g>'),
              dia('<line data-step="1" data-motion="fall" x1="0" y1="0" x2="9" y2="9"/><circle data-step="2" data-motion="move" data-to="#b" data-at="3" cx="1" cy="1" r="1"/><rect id="b" x="5" y="5" width="2" height="2"/>')
              + '<aside class="notes"><span data-note="1">a</span><span data-note="7">b</span></aside>']
        (st / 'index.html').write_text('<html data-style="academic"><body>' + ''.join(
            f'<section class="slide" data-role="직관"><h2 class="t">t</h2>{x}<aside class="notes">[{i}] n</aside></section>' for i, x in enumerate(sl, 1))
            + '<script type="application/json" id="showme-config">{"length": 600}</script></body></html>')
        (st / 'scenes.js').write_text("ShowMeBuilds.define('ticks', { play() {} });\n")
        run(PY, D / 'check_deck.py', st.parent, '--no-shoot')
        rep = json.loads((st.parent / 'qa/deck/report.json').read_text())
        iss = [' '.join(r['issues']) for r in rep['academic']]
        check('step warnings: diagram without steps, gap, inner step not after outer, unknown motion (defined one is known)',
              '단계 없음' in iss[0] and '빈틈' in iss[1] and '안쪽 단계 2>1' in iss[2] and 'wobble' in iss[3] and 'ticks' not in iss[3]
              and not any(k in iss[4] for k in ('단계', 'data-motion')) and rep['academic'][4]['steps'] == 3, iss)
        bd = tmp / 'ac_bundle'
        run(PY, D / 'new_deck.py', bd, '--style', 'academic', '--title', '묶기', '--no-fonts', '--no-math')
        shutil.copy2(SAMPLE / 'slides/media/document.jpg', bd / 'slides/media/doc.jpg')
        (bd / 'slides/fonts/fake.woff2').write_bytes(b'wOF2' + bytes(3000))
        (bd / 'slides/fonts/fonts.css').write_text('@font-face { font-family: "Pretendard"; src: url("fake.woff2") format("woff2"); }\n')
        f = bd / 'slides/index.html'
        (bd / 'slides/katex.js').write_text('')
        page = f.read_text().replace('</head>', '<script src="katex.js"></script></head>')
        f.write_text(page.replace('</h1>', '</h1><img id="doc" width="40" src="media/doc.jpg" data-zoom="media/doc.jpg" alt="">', 1))
        r = run(PY, D / 'bundle_deck.py', bd, '-o', tmp / 'one.html', '--no-subset')
        one = (tmp / 'one.html').read_text() if (tmp / 'one.html').exists() else ''
        check('bundle_deck inlines css, js, images and fonts into one file',
              r.returncode == 0 and 'rel="stylesheet"' not in one and '<script src=' not in one and 'src="media/' not in one
              and 'data-zoom="#self"' in one and 'data:font/woff2;base64' in one and 'ShowMeBuilds' in one and 'data:image/jpeg;base64' in one,
              r.stdout + r.stderr)
        f.write_text(f.read_text().replace('</h1>', '</h1><img src="media/missing.png" alt="">', 1))
        r = run(PY, D / 'bundle_deck.py', bd, '-o', tmp / 'two.html', '--no-subset')
        check('bundle_deck exits 1 when a local file is missing', r.returncode == 1 and 'media/missing.png' in r.stdout, r.stdout)
        payload = """const example = '<img src="media/doc.jpg">'; const css = 'url(ignored.png)';"""
        (bd / 'slides/demo.js').write_text(payload)
        (bd / 'slides/media/icon (1).svg').write_text('<svg/>')
        (bd / 'slides/fonts/demo.css').write_text("""
            @font-face { font-family: Test; src: url(fake.woff2), url(unused.ttf); }
            figure { background: url( '../media/doc.jpg' ); }
            /* url(ignored.png) */
            figure::after { content: "url(example.png)"; filter: url('../media/icon (1).svg#blur'); }
        """)
        f.write_text(f"""<link href='fonts/demo.css' rel='stylesheet'><script src='demo.js'></script>
            <style>main {{ background: url(media/doc.jpg); filter: url(#blur) }}</style>
            <img src='media/doc.jpg'><p style='background:url("media/doc.jpg")'></p>
            <a href='https://example.com'>link</a><img src="//example.com/img" data-zoom="//example.com/img"><img src='data:image/gif;base64,AA=='>
            <script>{payload}</script>""")
        r = run(PY, D / 'bundle_deck.py', bd, '-o', tmp / 'assets.html', '--no-subset')
        assets = (tmp / 'assets.html').read_text()
        check('bundle_deck inlines single-quoted assets, CSS files, style blocks and attributes',
              r.returncode == 0 and assets.count('data:image/jpeg;base64,') == 4 and 'data:font/woff2;base64,' in assets
              and re.search(r'data:image/svg\+xml;base64,[\w+/=]+#blur', assets),
              r.stdout + r.stderr)
        check('bundle_deck preserves scripts, external links, data URLs and fragments',
              assets.count(payload) == 2 and all(x in assets for x in ('https://example.com', 'data-zoom="//example.com/img"', 'data:image/gif;base64,AA==', 'url(#blur)')))
        (bd / 'slides/bad.css').write_text("p { background:url(missing.png) } @font-face { font-family: Test; src: url('bad.woff2') }")
        f.write_text("""<link rel="stylesheet" href="bad.css"><img src='gone.jpg'>
            <style>p { background:url("missing.svg") }</style><p style="background:url(bad.jpg)"></p>""")
        r = run(PY, D / 'bundle_deck.py', bd, '-o', tmp / 'broken.html', '--no-subset')
        check('bundle_deck fails and names every missing local image and font',
              r.returncode == 1 and all(x in r.stdout for x in ('gone.jpg', 'missing.png', 'bad.woff2', 'missing.svg', 'bad.jpg')),
              r.stdout + r.stderr)
        if browser:
            r = run('node', '-e', """
                const {chromium} = require(process.argv[1]);
                (async () => {
                  const browser = await chromium.launch({channel: 'chrome', headless: true});
                  try {
                    const page = await browser.newPage({offline: true});
                    await page.goto(process.argv[2]);
                    await page.locator('#doc').click({timeout: 3000});
                    const zoom = page.locator('#lb.on img');
                    await zoom.evaluate(img => img.decode(), null, {timeout: 3000});
                    if (await zoom.getAttribute('src') !== await page.locator('#doc').getAttribute('src'))
                      throw Error('zoomed image differs from the embedded image');
                  } finally { await browser.close(); }
                })();
            """, pf['caps']['playwright_core'], (tmp / 'one.html').as_uri())
            check('bundle_deck zoom opens offline with scripts in the head', r.returncode == 0, r.stderr[-500:])
            r = run('node', ROOT / 'scripts/test_sections.mjs', pf['caps']['playwright_core'], sl_ac / 'index.html')
            check('academic section navigation and PDF for 1, 2 and 7 units', r.returncode == 0, r.stderr[-900:])
            r = run('node', ROOT / 'scripts/test_builds.mjs')
            check('builds.js in Chrome: steps forward/back, re-entry, revealAll, move, custom motion, reduced motion',
                  r.returncode == 0 and 'all passed' in r.stdout, r.stdout[-1500:] + r.stderr[-500:])

            if pf['caps']['pillow']:
                r = run('node', ROOT / 'scripts/test_canvas.mjs', PY, pf['caps']['playwright_core'])
                check('canvas: offline thumbnails, routes, fragments, quick input, validation and source preservation',
                      r.returncode == 0 and 'canvas passed' in r.stdout, r.stdout[-800:] + r.stderr[-800:])
            else:
                print('SKIP canvas test: Pillow unavailable')

        # 2. static faults
        clean = copy_sample(tmp, 'clean')
        r = run(PY, D / 'check_deck.py', clean, '--no-shoot')
        check('clean sample passes static check', r.returncode == 0, r.stdout + r.stderr)
        faults = {
            'missing media': (lambda t: t.replace('media/document.jpg" alt=""', 'media/nope.jpg" alt=""'), '없는 파일 참조'),
            'unknown data-sec': (lambda t: t.replace('data-sec="b" data-title="이야기 카드', 'data-sec="z" data-title="이야기 카드'), '설정에 없는 data-sec'),
            'budget over length': (lambda t: t.replace('"length": 600', '"length": 300'), '강의 길이'),
            'invalid data-chap': (lambda t: t.replace('[[0,"STEP 1"', '[[oops,"STEP 1"'), 'data-chap'),
        }
        for name, (edit, msg) in faults.items():
            d = copy_sample(tmp, 'f_' + name.replace(' ', '_'))
            f = d / 'slides/index.html'; f.write_text(edit(f.read_text()))
            r = run(PY, D / 'check_deck.py', d, '--no-shoot')
            rep = json.loads((d / 'qa/deck/report.json').read_text())
            check(f'static fault detected: {name}', r.returncode == 1 and any(msg in x for x in rep['fails']), rep['fails'])

        # The same page may have several stable paragraph IDs. Gaps are intentional.
        f = tmp / 'notes.html'
        f.write_text('<section class="slide"><aside class="notes"><p>[3] 원문</p><p>[7] 예시</p></aside></section>')
        notes = D / 'check_notes.py'
        base = tmp / 'notes.json'
        script = tmp / 'script.txt'
        script.write_text('[3] 원문\n[7] 예시')
        r = run(PY, notes, f, '--require-all', '--script', script, '--out', base)
        check('numbered paragraphs can share a slide', r.returncode == 0 and json.loads(base.read_text())['pages'][0]['ids'] == [3, 7])
        f.write_text(f.read_text().replace('예시', '교정'))
        r = run(PY, notes, f, '--baseline', base)
        check('notes-only edit reported', r.returncode == 0 and json.loads(r.stdout)['changed_slides'] == [1])
        check('mismatched script rejected', run(PY, notes, f, '--script', script).returncode == 1)
        f.write_text(f.read_text().replace('[7]', '[3]'))
        check('duplicate IDs rejected', run(PY, notes, f).returncode == 1)
        f.write_text('<section class="slide"><aside class="notes">[3]</aside></section>')
        check('ID without speech rejected', run(PY, notes, f, '--require-all').returncode == 1)
        f.write_text('<section class="slide"><aside class="notes">[7] 예시</aside></section>')
        check('missing baseline ID rejected', run(PY, notes, f, '--baseline', base).returncode == 1)
        f.write_text('<div id="app"></div>')
        check('a built app is not a show-me slide', run(PY, D / 'check_deck.py', f, '--no-shoot').returncode == 1)
        check('zero slides are not a valid note audit', run(PY, notes, f).returncode == 1)

        # A correct number matters here. Preserve the independent inputs even if notes and
        # the working draft are changed together and therefore still match one another.
        intent, speech, record = tmp / 'intent.md', tmp / 'script.md', tmp / 'basis.json'
        intent.write_text('독자가 두 지점의 대기 시간 차이를 분 단위로 답할 수 있어야 한다.')
        speech.write_text('[11] 동문은 8분, 서문은 5분입니다.\n[20] 차이는 3분입니다.')
        basis = D / 'talk_basis.py'
        inputs = (intent, speech, record)
        check('no retrospective record on verify', run(PY, basis, 'verify', *inputs).returncode == 2
              and not record.exists())
        saved = run(PY, basis, 'record', *inputs)
        check('record independent inputs before production', saved.returncode == 0
              and json.loads(record.read_text())['paragraph_ids'] == [11, 20]
              and '동문' not in record.read_text(), saved.stderr)
        before = [p.read_bytes() for p in inputs]
        f.write_text('<section class="slide"><h2>차이 8분</h2><aside class="notes">'
                     + speech.read_text() + '</aside></section>')
        f.write_text(f.read_text().replace('차이 8분', '차이 3분'))
        check('visual correction preserves intent and speech', run(PY, basis, 'verify', *inputs).returncode == 0
              and run(PY, notes, f, '--script', speech).returncode == 0 and [p.read_bytes() for p in inputs] == before)
        f.write_text(f.read_text().replace('\n[20]', ' [20]'))
        check('merged paragraph boundary rejected even with identical words',
              run(PY, notes, f, '--script', speech).returncode == 1)
        f.write_text(f.read_text().replace(' [20]', '\n[20]').replace('3분', '4분'))
        speech.write_text(speech.read_text().replace('3분', '4분'))
        check('synchronized rewrite fails the prior speech check', run(PY, notes, f, '--script', speech).returncode == 0
              and run(PY, basis, 'verify', *inputs).returncode == 1)
        speech.write_bytes(before[1])
        intent.write_text('동문에서 기다리는 시간만 말할 수 있다.')
        check('intent drift detected and prior record never replaced', run(PY, basis, 'verify', *inputs).returncode == 1
              and run(PY, basis, 'record', *inputs).returncode == 2 and record.read_bytes() == before[2])
        speech.write_text('[11] 동문\n[11] 서문')
        check('duplicate paragraph IDs rejected before production',
              run(PY, basis, 'record', intent, speech, tmp / 'invalid.json').returncode == 2)

        # 3. browser fault
        if browser:
            d = copy_sample(tmp, 'f_scene_error')
            s = d / 'slides/scenes.js'; s.write_text(s.read_text() + '\nShowMe.scene("#bars", { init() { throw new Error("injected scene error"); } });\n')
            r = run(PY, D / 'check_deck.py', d, '--only', '1', '--no-auto')
            rep = json.loads((d / 'qa/deck/report.json').read_text())
            check('scene exception fails the check', r.returncode == 1 and any('injected scene error' in e['text'] for e in rep['shoot']['errors']), rep['fails'])

        # 4. Lightplay import
        lp = tmp / 'fake-video'
        for sub in ('out', 'qa'):
            (lp / sub).mkdir(parents=True)
        m = SAMPLE / 'slides/media'
        shutil.copy2(m / 'opening.mp4', lp / 'out/샘플_9s.mp4'); shutil.copy2(m / 'opening.mp4', lp / 'out/샘플_9s_공유용.mp4')
        shutil.copy2(m / 'opening_poster.jpg', lp / 'out/샘플_9s_포스터.jpg'); shutil.copy2(m / 'opening.mp4', lp / 'out/video.mp4')
        (lp / 'qa/qa_report.md').write_text('# QA\n')
        (lp / 'project.json').write_text(json.dumps({'width': 1280, 'height': 720, 'fps': 30, 'duration': 9.0}))
        (lp / 'timeline.json').write_text(json.dumps({'duration': 9.0, 'scenes': [{'id': 's01', 'start': 0, 'end': 4}, {'id': 's02', 'start': 4, 'end': 9}]}))
        before = tree_hash(lp)
        deck = tmp / 'deck2'
        run(PY, D / 'new_deck.py', deck, '--no-fonts')
        r = run(PY, D / 'import_lightplay.py', lp, deck)
        out = json.loads(r.stdout)
        mf = json.loads((deck / 'slides/media/media.json').read_text())
        check('import_lightplay copies the share video and chapters', r.returncode == 0 and out['video'].endswith('_공유용.mp4')
              and json.loads((deck / 'slides/media/opening.chapters.json').read_text()) == [[0, 's01', ''], [4, 's02', '']], out)
        check('import_lightplay records provenance', all(f.get('from') == 'lightplay' and len(f['source_sha256']) == 64 for f in mf['files']))
        check('Lightplay project unchanged', tree_hash(lp) == before)
        (tmp / 'empty').mkdir()
        r = run(PY, D / 'import_lightplay.py', tmp / 'empty', deck)
        check('non-Lightplay folder exits 2', r.returncode == 2)
    bad = [n for n, ok, _ in results if not ok]
    print(f'\n{len(results) - len(bad)}/{len(results)} passed' + (f' · failed: {bad}' if bad else ''))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
