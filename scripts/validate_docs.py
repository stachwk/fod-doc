#!/usr/bin/env python
# -*- coding: utf-8 -*-
import argparse, re, sys, unicodedata
from pathlib import Path
from urllib.parse import unquote

def print_err(str):
    print(f"stderr: {str}", file=sys.stderr)

def markdown(text):
    # Pomin bloki kodu i sprawdz ich domkniecie.
    lines, fence = [], None
    for line in text.splitlines():
        m = re.match(r'^\s*(`{3,}|~{3,})(.*)$', line)
        if m:
            token = m[1]
            if fence is None: fence = token
            elif token[0] == fence[0] and len(token) >= len(fence) and not m[2].strip(): fence = None
        elif fence is None: lines.append(line)
    return '\n'.join(lines), fence

def anchors(text):
    # Kotwice naglowkow ATX, z obsluga Unicode i powtorzen.
    result, counts = set(), {}
    for heading in re.findall(r'^#{1,6}\s+(.+)$', text, re.M):
        base = ''.join(c for c in heading.rstrip('# ').lower().replace(' ', '-') if c in '_-' or unicodedata.category(c)[0] in 'LN')
        n = counts.get(base, 0)
        counts[base] = n + 1
        result.add(base if n == 0 else f'{base}-{n}')
    return result

def parameters(text):
    # Porownaj cztery pola techniczne obu wersji jezykowych.
    return re.findall(r'^### `([^`]+)`\n\n\*\*Fallback:\*\* `([^`]+)` · \*\*(?:Example|Przykład):\*\* `([^`]+)` · \*\*(?:Range / type|Zakres / typ):\*\* (.*?) · \*\*ENV:\*\* `([^`]+)`', text, re.M)

def validate(root):
    errors, docs = [], {}
    for path in sorted(root.rglob('*.md')):
        if '.git' in path.relative_to(root).parts: continue
        body, fence = markdown(path.read_text(encoding='utf-8'))
        docs[path.resolve()] = body
        if fence: errors.append(f'{path.name}: unclosed fence')
    # Sprawdz lokalne linki i obrazy HTML.
    for path, body in docs.items():
        links = re.findall(r'\]\(([^)\s]+)\)', body) + re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', body)
        for link in links:
            if re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*:', link): continue
            name, _, anchor = unquote(link).partition('#')
            target = (path.parent / name).resolve() if name else path
            if not target.is_relative_to(root) or not target.exists(): errors.append(f'{path.name}: missing target {link}')
            elif anchor and target in docs and anchor not in anchors(docs[target]): errors.append(f'{path.name}: missing anchor {link}')
    rows = []
    for name in ('parameters.md', 'parameters.pl.md'):
        body = docs.get(root / 'docs' / name, '')
        parsed = parameters(body)
        headings = re.findall(r'^### `([^`]+)`', body, re.M)
        if not parsed or len(parsed) != len(headings) or len({r[0] for r in parsed}) != len(parsed): errors.append(f'{name}: missing or duplicate parameter rows')
        rows.append(dict((r[0], r[1:]) for r in parsed))
    if rows[0] != rows[1]: errors.append('PL/EN parameter metadata differs')
    ini = (root / 'examples/fod_config.example.ini').read_text(encoding='utf-8')
    keys = set(re.findall(r'^[ \t]*(?:#[ \t]*)?([a-z][a-z0-9_]*)[ \t]*=', ini, re.M))
    if keys - rows[0].keys(): errors.append(f'Undocumented INI keys: {sorted(keys - rows[0].keys())}')
    for path in (root / 'docs').glob('*.md'):
        if path.name == 'configuration.md': continue
        other = path.with_name(path.name.replace('.pl.md', '.md') if path.name.endswith('.pl.md') else path.stem + '.pl.md')
        if not other.is_file(): errors.append(f'Missing translation: {path.name}')
    # Ochrona przed przypadkowym dodaniem aktywnych plikow konfiguracyjnych.
    for path in root.rglob('*'):
        if path.is_file() and '.git' not in path.relative_to(root).parts and path.name in ('.env', 'fod.ini'): errors.append(f'Unexpected live configuration: {path.relative_to(root)}')
    return errors, len(docs), len(rows[0])

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--verbose', type=int, choices=(0, 1), default=0)
    args = parser.parse_args()
    errors, docs, params = validate(args.root.resolve())
    for error in errors:
        if args.verbose == 1: print_err(error)
        else: print(error)
    print(f'docs={docs} parameters={params} errors={len(errors)}')
    return int(bool(errors))

if __name__ == '__main__': sys.exit(main())
