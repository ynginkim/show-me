#!/usr/bin/env python3
"""Record or check the pre-production intent and speech, without reading a deck."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from check_notes import LABEL, paragraphs


def fingerprints(intent, script):
    aim, speech = intent.read_bytes(), script.read_bytes()
    if not aim.decode('utf-8').strip():
        raise ValueError('의도 기록이 비어 있습니다.')
    text = speech.decode('utf-8').lstrip()
    blocks = paragraphs(text)
    ids = [n for n, _ in blocks]
    if not LABEL.match(text) or not ids or len(ids) != len(set(ids)) or any(not body for _, body in blocks):
        raise ValueError('원고의 줄 첫머리 문단 ID와 발화를 확인하세요. 누락·중복·빈 문단은 허용하지 않습니다.')
    return {'intent_sha256': sha256(aim).hexdigest(), 'script_sha256': sha256(speech).hexdigest(),
            'paragraph_ids': ids}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['record', 'verify'])
    parser.add_argument('intent', type=Path)
    parser.add_argument('script', type=Path)
    parser.add_argument('record', type=Path)
    args = parser.parse_args()
    try:
        current = fingerprints(args.intent, args.script)
        if args.action == 'record':
            with args.record.open('x', encoding='utf-8') as out:
                print(json.dumps({'recorded_at': datetime.now(timezone.utc).isoformat(), **current},
                                 indent=2), file=out)
        else:
            saved = json.loads(args.record.read_text(encoding='utf-8'))
            if not isinstance(saved, dict) or not current.keys() <= saved.keys():
                raise ValueError('의도와 원고의 기준 기록을 확인하세요.')
            changed = [key for key in current if current[key] != saved[key]]
            if changed:
                print('기준과 달라진 항목 ' + ', '.join(changed), file=sys.stderr)
                return 1
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f'{args.action} ok ({len(current["paragraph_ids"])} paragraphs)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
