"""Count and list the history names under src/ at BASE and in the working tree (or at HEAD).

usage: python -B WRAP-2-names.py BASE [HEAD] [--list]
A name counts one time for each line. `text` is a comment, a docstring or an AGENTS.md line; `code` is any other line.
Names that docs/ defines (routes, screens, the commands AC1-AC3), the import contracts I1-I12 of pyproject.toml and the constant V1 are not history names.
"""

from __future__ import annotations

import ast
import collections
import io
import json
import re
import subprocess
import sys
import tokenize
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
NAME = re.compile(r'\bS\d\d(?=_)|\bS\d\d(?:-(?:[A-Za-z]+\d+[a-z]?|gate\w*))*\b|\bAC(?!(?:1|2|3)\b)\d+[a-z]?\b|\b(?:E\d{2,3}|F\d{1,2}|G\d{1,2}|GF\d+\w?|HF\d+|PO\d|QO\d|FR\d|W0\d|U\d)\b'
                  r'|\bH\d-[A-Z]\w*|\b[Gg]ate-?fix\w*|\bgate lesson\b|\bP\d{2,3}\b|\b[Cc]ontract (?:row|AC|S\d)')
SQL = re.compile(r"'(?:[^']|'')*'|\"[^\"]*\"|--[^\n]*|/\*.*?\*/", re.S)
CSS = re.compile(r"'(?:[^'\\\n]|\\.)*'|\"(?:[^\"\\\n]|\\.)*\"|/\*.*?\*/", re.S)
NODE = """
import {readFileSync} from 'node:fs'; import {pathToFileURL} from 'node:url';
const acorn = await import(pathToFileURL(process.argv[1]).href), out = {};
for (const [name, text] of Object.entries(JSON.parse(readFileSync(0, 'utf8')))) {
  out[name] = [];
  acorn.parse(text, {ecmaVersion: 'latest', sourceType: 'module', onComment: (block, body, start, end) => out[name].push([start, end])});
}
process.stdout.write(JSON.stringify(out));
"""


def sources(ref: str | None) -> dict[str, str]:
    listing = ['git', 'ls-tree', '-r', '--name-only', ref, '--', 'src'] if ref else ['git', 'ls-files', 'src']
    names = subprocess.run(listing, cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
    names = [name for name in names if name.endswith(('.py', '.mjs', '.sql', '.css', '.html', '/AGENTS.md'))]
    if ref is None:
        return {name: (ROOT / name).read_text(encoding='utf-8') for name in names}
    return {name: subprocess.run(['git', 'show', f'{ref}:{name}'], cwd=ROOT, capture_output=True, text=True, check=True).stdout for name in names}


def python_spans(text: str) -> list[tuple[int, int]]:
    starts = [0]
    for line in text.splitlines(True):
        starts.append(starts[-1] + len(line))
    spans = [(starts[token.start[0] - 1] + token.start[1], starts[token.end[0] - 1] + token.end[1])
             for token in tokenize.generate_tokens(io.StringIO(text).readline) if token.type == tokenize.COMMENT]
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and ast.get_docstring(node, clean=False) is not None:
            spans.append((starts[node.body[0].lineno - 1], starts[node.body[0].end_lineno]))
    return spans


def survey(ref: str | None) -> dict[str, list[tuple[str, int, str]]]:
    texts = sources(ref)
    scripts = {name: text for name, text in texts.items() if name.endswith('.mjs')}
    run = subprocess.run(['node', '--input-type=module', '-e', NODE, str(ROOT / 'tools/node_modules/acorn/dist/acorn.mjs')],
                         input=json.dumps(scripts), capture_output=True, text=True, check=True)
    comments = json.loads(run.stdout)
    found: dict[str, list[tuple[str, int, str]]] = {'text': [], 'code': []}
    for name, text in texts.items():
        if name.endswith('/AGENTS.md'):
            spans = [(0, len(text))]
        elif name.endswith('.py'):
            spans = python_spans(text)
        elif name.endswith('.mjs'):
            spans = [tuple(span) for span in comments[name]]
        else:
            pattern = SQL if name.endswith('.sql') else CSS
            spans = [match.span() for match in pattern.finditer(text) if match[0][:2] in ('--', '/*')]
        seen = set()
        for match in NAME.finditer(text):
            kind = 'text' if any(start <= match.start() < end for start, end in spans) else 'code'
            line = text.count('\n', 0, match.start()) + 1
            if (kind, line) not in seen:
                seen.add((kind, line))
                found[kind].append((name, line, text.splitlines()[line - 1].strip()))
    return found


def main() -> None:
    arguments = [value for value in sys.argv[1:] if value != '--list']
    before, after = survey(arguments[0]), survey(arguments[1] if len(arguments) > 1 else None)
    for kind in ('text', 'code'):
        for suffix in ('.py', '.mjs', '.sql', '.css', '.html', '.md'):
            counts = [sum(name.endswith(suffix) for name, _, _ in found[kind]) for found in (before, after)]
            if any(counts):
                print(f'{kind} {suffix[1:]}: {counts[0]} -> {counts[1]}')
        print(f'{kind} total: {len(before[kind])} -> {len(after[kind])}')
    if '--list' in sys.argv:
        for kind in ('text', 'code'):
            print(f'\n== {kind}, in the later tree', dict(collections.Counter(name for name, _, _ in after[kind])))
            for name, line, content in after[kind]:
                print(f'{name}:{line}: {content[:170]}')


if __name__ == '__main__':
    main()
