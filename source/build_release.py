#!/usr/bin/env python3
"""Build Java 26.4 Marathi packs from editable Unicode source.

python3 source/build_release.py source-data/en_us-26.4.json
Requires Python 3; the optional readable companion also needs macOS and clang.
"""
import argparse
import collections
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
SOURCE = PROJECT / 'source' / 'releases' / 'java-26.4'
DEST = PROJECT / 'releases' / 'java-26.4'
FORMAT = re.compile(r'%(?:(\d+)\$)?([-#+ 0,(<]*)(\d+)?(?:\.(\d+))?([A-Za-z%])')
MARATHI = re.compile(r'[\u0900-\u097f\u200c\u200d]+')
WINDOW_TITLES = {'title.singleplayer', 'title.multiplayer.lan', 'title.multiplayer.online',
                 'title.multiplayer.other', 'title.multiplayer.realms'}

def load(path):
    def pairs(items):
        out = {}
        for k, v in items:
            if k in out:
                raise ValueError(f'Duplicate JSON key: {k}')
            out[k] = v
        return out
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=pairs)

def dumps(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2) + '\n'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def tokens(text):
    seq, found = 0, []
    for match in FORMAT.finditer(text):
        pos, flags, width, precision, kind = match.groups()
        if kind in ('%', 'n'):
            found.append((0, flags, width, precision, kind))
        else:
            if not pos:
                seq += 1
            found.append((int(pos) if pos else seq, flags, width, precision, kind))
    return sorted(found, key=str)

def validate(english, marathi):
    problems = []
    if english.keys() != marathi.keys():
        problems.append(f'Key mismatch: missing {sorted(english.keys()-marathi.keys())}; extra {sorted(marathi.keys()-english.keys())}')
    for key in english.keys() & marathi.keys():
        e, m = english[key], marathi[key]
        if not isinstance(m, str):
            problems.append(f'{key}: value must be text')
            continue
        if e.strip() and not m.strip():
            problems.append(f'{key}: empty translation')
        if tokens(e) != tokens(m):
            problems.append(f'{key}: placeholder mismatch')
        if e.count('%%') != m.count('%%'):
            problems.append(f'{key}: escaped percent mismatch')
        if e.count('\n') != m.count('\n'):
            problems.append(f'{key}: newline mismatch')
        if collections.Counter(re.findall(r'§[0-9a-fk-or]', e)) != collections.Counter(re.findall(r'§[0-9a-fk-or]', m)):
            problems.append(f'{key}: formatting-code mismatch')
        if '\ufffd' in m or any(0xD800 <= ord(c) <= 0xDFFF for c in m):
            problems.append(f'{key}: invalid Unicode')
        if any(0xF0000 <= ord(c) <= 0xFFFFD for c in m):
            problems.append(f'{key}: display glyphs must not enter editable source')
    if problems:
        raise ValueError('\n'.join(problems))

def pack(path, marathi, readable=False, assets=None):
    meta = {
        'pack': {'description': 'Marathi Readable | Aansh Bali | Java 26.4' if readable else 'मराठी | Translated by Aansh Bali | Java 26.4',
                 'min_format': 104, 'max_format': 104},
        'language': {'mr_in': {'name': 'मराठी', 'region': 'भारत', 'bidirectional': False}},
    }
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('pack.mcmeta', dumps(meta))
        z.writestr('assets/minecraft/lang/mr_in.json', dumps(marathi))
        if readable:
            providers = []
            for atlas in assets['atlases']:
                providers.append({'type':'bitmap', 'file':'marathi:font/'+atlas['file'],
                                  'height':atlas['height'], 'ascent':atlas['ascent'], 'chars':atlas['chars']})
                z.write(DEST / 'font-cache' / atlas['file'], 'assets/marathi/textures/font/' + atlas['file'])
            providers += [
                {'type':'reference','id':'minecraft:include/space'},
                {'type':'reference','id':'minecraft:include/default','filter':{'uniform':False}},
                {'type':'reference','id':'minecraft:include/unifont'},
            ]
            z.writestr('assets/minecraft/font/default.json', dumps({'providers':providers}))
            z.write(SOURCE / 'font' / 'OFL.txt', 'OFL.txt')
            z.writestr('FONT-NOTICE.txt', 'BALI Marathi Bitmap Companion\nGenerated from Noto Sans Devanagari, distributed under the SIL Open Font License 1.1. See OFL.txt.\nThis display pack encodes static words as private glyphs. Use the separate Unicode source for editing, searching, narration, and any approved upstream submission.\n')
        with_credits = SOURCE / 'PACK-README.txt'
        z.write(with_credits, 'README.txt')
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        assert load_json_bytes(z.read('assets/minecraft/lang/mr_in.json')) == marathi

def load_json_bytes(data):
    return json.loads(data)

def main():
    global DEST
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('english', type=Path)
    parser.add_argument('--no-readable', action='store_true')
    parser.add_argument('--output', type=Path, help='output folder; editable source remains in source/')
    args = parser.parse_args()
    if args.output:
        DEST = args.output.resolve()
    config = load(SOURCE / 'release.json')
    if sha(args.english) != config['english_sha256']:
        raise ValueError('English source is not the verified Java 26.4 file. Review a version change before rebuilding.')
    english = load(args.english)
    marathi = load(SOURCE / 'mr_in.json')
    validate(english, marathi)
    ordered = {k: marathi[k] for k in english}
    DEST.mkdir(parents=True, exist_ok=True)
    (DEST / 'mr_in.json').write_text(dumps(ordered), encoding='utf-8')
    pack(DEST / 'Marathi-Java-26.4.zip', ordered)
    readable_count = 0
    if not args.no_readable:
        cache = DEST / 'font-cache'
        cache.mkdir(exist_ok=True)
        words = sorted({w for s in ordered.values() for w in MARATHI.findall(s)})
        wordfile = cache / 'words.json'
        wordfile.write_text(dumps(words), encoding='utf-8')
        with tempfile.TemporaryDirectory(prefix='marathi-font-') as temp:
            exe = Path(temp) / 'render-marathi'
            subprocess.run(['clang','-w',str(SOURCE/'font/render-marathi.m'),'-framework','Foundation',
                            '-framework','CoreText','-framework','ImageIO','-framework','CoreGraphics','-o',str(exe)], check=True)
            subprocess.run([str(exe), str(SOURCE/'font/NotoSansDevanagari.ttf'), str(wordfile), str(cache)], check=True)
        assets = load(cache / 'mapping.json')
        mapping = assets['map']
        inverse = {v:k for k,v in mapping.items()}
        if len(inverse) != len(mapping):
            raise ValueError('Duplicate display glyph')
        # Narration-only keys and operating-system window titles retain Unicode.
        display = {k: (s if k.startswith(('narration.', 'narrator.')) or '.narration' in k or k in WINDOW_TITLES
                       else MARATHI.sub(lambda m: mapping[m[0]], s)) for k,s in ordered.items()}
        for k, s in display.items():
            if ''.join(inverse.get(c,c) for c in s) != ordered[k]:
                raise ValueError(f'Display round-trip failed: {k}')
            if tokens(s) != tokens(ordered[k]):
                raise ValueError(f'Display placeholder mismatch: {k}')
        covered = {c for a in assets['atlases'] for row in a['chars'] for c in row if c != '\0'}
        if covered != set(inverse):
            raise ValueError('Glyph coverage mismatch')
        pack(DEST / 'Marathi-Java-26.4-Readable.zip', display, readable=True, assets=assets)
        readable_count = len(mapping)
    approved = load(PROJECT/'draft-1/mr_in.json')
    report = {
        'version':'26.4', 'date':'2026-12-09', 'entries':len(ordered), 'missing':0, 'extra':0,
        'technical_checks':'passed', 'placeholder_errors':0, 'newline_errors':0,
        'source_empty_entries':[k for k,v in english.items() if not v.strip()],
        'english_sha256':sha(args.english), 'translation_sha256':sha(SOURCE/'mr_in.json'),
        'reviewed_initial_draft_entries':len(approved),
        'reviewed_initial_entries_carried_verbatim':sum(ordered.get(k)==v for k,v in approved.items()),
        'display_words':readable_count,
        'review_note':'Translation and Marathi review credited to Aansh Bali and his mother. The initial reviewed reference has 3,995 entries; all 3,992 surviving entries are unchanged in Java 26.4.',
        'runtime_test':load(SOURCE/'runtime-test.json'),
        'official_submission':'not sent; no Mojang/Crowdin acceptance claimed',
    }
    (DEST/'validation.json').write_text(dumps(report),encoding='utf-8')
    print(dumps(report))

if __name__ == '__main__':
    main()
