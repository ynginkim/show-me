#!/usr/bin/env python3
"""Add an optional, offline zoomable map to a bundled show-me HTML without rewriting its slides."""
import argparse
import base64
import io
import json
import sys
from itertools import groupby
from pathlib import Path

from bundle_deck import DeckHTML
from check_deck import DeckParser, broken_media

ASSETS = Path(__file__).resolve().parent.parent / 'assets' / 'canvas'


def settings(options, slides, sections):
    if not isinstance(options, dict) or options.keys() - {'groups', 'start', 'before', 'title', 'labels'}:
        raise ValueError('지도 설정은 groups, start, before, title, labels만 쓴다.')
    if options.get('start', 'slide') not in ('map', 'part', 'slide'):
        raise ValueError('start는 map, part, slide 중 하나다.')
    if not isinstance(options.get('title', ''), str):
        raise ValueError('title은 문자열이어야 한다.')
    pages = {str(i) for i in range(1, len(slides) + 1)}
    labels = options.get('labels', {})
    if not isinstance(labels, dict) or any(k not in pages or not isinstance(v, str) for k, v in labels.items()):
        raise ValueError('labels에는 실제 장 번호와 짧은 제목을 지정한다.')
    before = options.get('before', {})
    if not isinstance(before, dict) or any(n == '1' or n not in pages
                                          or view not in ('map', 'part') for n, view in before.items()):
        raise ValueError('before에는 두 번째 장부터 실제 장 번호와 map 또는 part를 지정한다.')
    if 'groups' not in options:
        groups = []
        for sec, run in groupby(slides, lambda s: s.get('data-sec') or ''):
            members = list(run)
            start = members[0]['n']
            fallback = (members[0].get('data-title') if len(members) == 1 else '') or '기타'
            meta = sections.get(sec, {})
            title = meta.get('short') or meta.get('name') or sec or fallback
            groups.append({'from': start, 'title': title})
        if not slides[0].get('data-sec'):
            if len(groups) == 1:
                groups[0]['title'] = '전체 발표'
            elif groups[1]['from'] == 2:
                # Keep an unsectioned cover with the opening part so part numbers stay aligned.
                groups.pop(0)
                groups[0]['from'] = 1
        options['groups'] = groups
    groups = options['groups']
    if not isinstance(groups, list) or not groups:
        raise ValueError('groups는 첫 장부터 시작하는 목록이어야 한다.')
    last = 0
    for g in groups:
        if (not isinstance(g, dict) or g.keys() - {'from', 'title', 'optional'}
                or type(g.get('from')) is not int or not last < g['from'] <= len(slides)
                or (not last and g['from'] != 1) or not isinstance(g.get('title'), str)
                or not g['title'].strip() or type(g.get('optional', False)) is not bool):
            raise ValueError('각 그룹은 from(1부터 오름차순), title, 선택 사항 optional(true/false)을 쓴다.')
        last = g['from']
    return options


def previews(shots, slides, report):
    from PIL import Image
    records = report['slides']
    if len(slides) != report['count'] or len(slides) != len(records) or report.get('errors'):
        raise ValueError('오류 없는 전 장 촬영본이 필요하다. 같은 덱의 shots 경로를 확인한다.')
    broken = broken_media(records)
    if broken:
        raise ValueError(f'촬영 중 이미지나 영상이 열리지 않은 장이 있다: {sorted({n for n, _ in broken})}')
    urls = []
    for s, rec in zip(slides, records):
        n = s['n']
        if (n, s.get('data-title', ''), s.get('data-sec', '')) != (rec['n'], rec['title'], rec['sec']):
            raise ValueError(f'{n}장과 촬영 기록이 다르다. 현재 덱을 다시 촬영한다.')
        # Keep future builds hidden when --frags supplied a first frame.
        shot = shots / f's{n:02}_a.png' if rec['frags'] else shots / f's{n:02}.png'
        if not shot.is_file():
            raise ValueError(f'{shot.name} 없음. --frags로 전 장을 촬영한다.')
        with Image.open(shot) as im:
            im.thumbnail((560, 315), Image.Resampling.LANCZOS)
            buffer = io.BytesIO()
            im.convert('RGB').save(buffer, format='JPEG', quality=80, optimize=True)
        urls.append('data:image/jpeg;base64,' + base64.b64encode(buffer.getvalue()).decode())
    return urls


def add_map(source, shots, options):
    page = DeckHTML(source)
    if 'head' not in page.ends or 'body' not in page.ends or 'window.ShowMe =' not in source:
        raise ValueError('bundle_deck.py로 만든 show-me 단일 HTML을 입력한다.')
    if any(a.get('id') == 'sm-canvas-data' for _, _, a in page.tags):
        raise ValueError('지도가 이미 있다. 지도를 넣기 전 파일에서 다시 만든다.')
    slides = [a for _, _, a in page.tags if 'slide' in (a.get('class') or '').split()]
    if not slides:
        raise ValueError('슬라이드가 없다.')
    for n, s in enumerate(slides, 1):
        s['n'] = n
    report = json.loads((shots / 'shoot.json').read_text(encoding='utf-8'))
    # A check_deck run can fail even when Chrome logged no errors.
    check = shots.parent / 'report.json'
    if shots.name == 'shots' and check.is_file():
        result = json.loads(check.read_text(encoding='utf-8'))
        if result.get('fails') or result.get('deck') != report.get('deck'):
            raise ValueError('전 장 검사에 실패했거나 촬영 기록과 대상이 다르다. report.json을 확인한다.')
    deck = DeckParser()
    deck.feed(source)
    deck.close()
    cfg = json.loads(deck.config_text) if deck.config_text is not None else {}
    if not isinstance(cfg, dict) or cfg != report['config']:
        raise ValueError('단일 HTML과 촬영본의 발표 설정이 다르다. 같은 판본의 파일을 사용한다.')
    config = settings(options, slides, cfg.get('sections', {}))
    images = previews(shots, slides, report)
    payload = json.dumps(dict(config=config, images=images), ensure_ascii=False).replace('<', r'\u003c')
    css = (ASSETS / 'canvas.css').read_text(encoding='utf-8')
    js = (ASSETS / 'canvas.js').read_text(encoding='utf-8')
    # Register the keyboard listener before the engine's window capture handler.
    page.parts[page.ends['head']] = f'<style>\n{css}</style>\n<script>\n{js}</script>\n'
    page.parts[page.ends['body']] = f'<script type="application/json" id="sm-canvas-data">{payload}</script>\n'
    return ''.join(page.parts), len(slides), len(config['groups'])


def main():
    ap = argparse.ArgumentParser(description='show-me 단일 HTML과 전 장 촬영본으로 줌 목차를 넣은 새 HTML을 만든다.')
    ap.add_argument('html', type=Path)
    ap.add_argument('--shots', required=True, type=Path, help='check_deck.py --frags로 만든 shots 폴더')
    ap.add_argument('--config', type=Path, help='파트와 지도 표시 시점을 정하는 JSON. 생략하면 data-sec별 수동 지도')
    ap.add_argument('-o', '--out', type=Path, required=True)
    args = ap.parse_args()
    if args.out.exists() or args.out.suffix.lower() != '.html':
        ap.error('새 .html 경로를 지정한다. 기존 파일은 덮어쓰지 않는다.')
    try:
        options = json.loads(args.config.read_text(encoding='utf-8')) if args.config else {}
        html, count, groups = add_map(args.html.read_text(encoding='utf-8'), args.shots, options)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open('x', encoding='utf-8') as f:
            f.write(html)
    except ImportError as e:
        sys.exit(f'Pillow가 있는 Python으로 실행한다. {e}')
    except (OSError, ValueError, KeyError, TypeError) as e:
        ap.error(str(e))
    print(f'{args.out} · {count}장 · {groups}개 그룹 · {args.out.stat().st_size / 1e6:.2f} MB')


if __name__ == '__main__':
    main()
