#!/usr/bin/env python3
"""Audit an HTML or Slidev source without storing the speaker's text."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

sys.dont_write_bytecode = True
from check_deck import DeckParser

LABEL = re.compile(r'(?m)^[ \t]*\[(\d+)\][ \t]*')


def read_notes(entry):
    if entry.suffix == '.md':
        helper = Path(__file__).with_name('slidev_notes.mjs')
        proc = subprocess.run(['node', str(helper), str(entry)], capture_output=True, text=True)
        if proc.returncode:
            raise ValueError('Slidev 원본과 루트 @slidev/parser 설치를 확인하세요.\n' + proc.stderr)
        return json.loads(proc.stdout)
    if entry.suffix != '.html':
        raise ValueError('slides.md 또는 slides/index.html 파일을 지정하세요.')
    deck = DeckParser()
    deck.feed(entry.read_text(encoding='utf-8'))
    return deck.notes


def digest(text):
    return sha256(' '.join(text.split()).encode()).hexdigest()


def paragraphs(text):
    parts = LABEL.split(text)
    return [(int(n), body.strip()) for n, body in zip(parts[1::2], parts[2::2])]


def audit(notes, require_all=False, script=None, baseline=None, shots=None):
    errors, pages, ids = [], [], []
    if not notes:
        errors.append('활성 슬라이드가 없습니다.')
    for number, text in enumerate(notes, 1):
        blocks = paragraphs(text)
        ids.extend(n for n, _ in blocks)
        if any(not body for _, body in blocks):
            errors.append(f'{number}장에 본문 없는 문단 번호가 있습니다.')
        body = LABEL.sub('', text).strip()
        pages.append({'slide': number, 'ids': [n for n, _ in blocks], 'characters': len(body),
                      'sha256': digest(text)})
        if require_all and not body:
            errors.append(f'{number}장에 노트 본문이 없습니다.')
    duplicates = [n for n, count in Counter(ids).items() if count > 1]
    if duplicates:
        errors.append(f'중복 문단 ID {duplicates}')
    if script is not None:
        if not paragraphs(script) or not LABEL.match(script.lstrip()):
            errors.append('대본은 [번호]로 시작하는 전체 발화 원문이어야 합니다.')
        if [n for n, _ in paragraphs(script)] != ids or digest(script) != digest('\n'.join(notes)):
            errors.append('대본과 발표자 노트의 문단 ID, 순서 또는 본문이 다릅니다.')
    changed = []
    if baseline is not None:
        before = baseline['pages']
        if [p['ids'] for p in pages] != [p['ids'] for p in before]:
            errors.append('장 수 또는 문단 ID의 위치·순서가 바뀌었습니다.')
        changed = [p['slide'] for p, old in zip(pages, before) if p['sha256'] != old['sha256']]
    if shots is not None:
        files = [p for p in shots.glob('*.png') if p.stem.isdigit() and p.stat().st_size]
        if sorted(int(p.stem) for p in files) != list(range(1, len(pages) + 1)):
            errors.append('Slidev 기본 PNG의 장 번호가 활성 장 목록과 다릅니다.')
    return {'slides': len(pages), 'with_notes': sum(bool(p['characters']) for p in pages),
            'paragraph_ids': len(ids), 'pages': pages, 'changed_slides': changed, 'errors': errors}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('entry', type=Path)
    ap.add_argument('--require-all', action='store_true')
    ap.add_argument('--script', type=Path, help='numbered speaker text only, in delivery order')
    ap.add_argument('--baseline', type=Path, help='previous JSON for edits preserving slide/ID positions')
    ap.add_argument('--shots', type=Path, help='Slidev numbered PNG directory without clicks')
    ap.add_argument('--out', type=Path, help='new JSON file, defaults to stdout')
    a = ap.parse_args()
    try:
        report = audit(read_notes(a.entry), a.require_all,
                       a.script.read_text(encoding='utf-8') if a.script else None,
                       json.loads(a.baseline.read_text()) if a.baseline else None, a.shots)
        data = json.dumps(report, ensure_ascii=False, indent=2)
        if a.out:
            with a.out.open('x', encoding='utf-8') as f:
                print(data, file=f)
            print(json.dumps({k: v for k, v in report.items() if k != 'pages'}, ensure_ascii=False))
        else:
            print(data)
        return int(bool(report['errors']))
    except (OSError, ValueError, KeyError, TypeError) as e:
        ap.error(str(e))


if __name__ == '__main__':
    sys.exit(main())
