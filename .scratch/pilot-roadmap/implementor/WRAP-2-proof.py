"""Prove that WRAP-2 changes only comments, docstrings and AGENTS.md files under src/.

usage: python -B WRAP-2-proof.py BASE [HEAD]     compare BASE with HEAD (default: the working tree)
       python -B WRAP-2-proof.py BASE --deliberate   put one code change into a copy of one file of each kind; each must fail

Python: the syntax tree without docstrings, and the tool comments (noqa, pragma, type, nosec) in order.
JavaScript: the token list without comments. SQL and CSS: the text without comments and without the white space around them.
AGENTS.md: the file may change; its links must resolve. Any other file, a new file or a deleted file fails.
"""

from __future__ import annotations

import ast
import io
import json
import re
import subprocess
import sys
import tokenize
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(subprocess.run(['git', 'rev-parse', '--show-toplevel'], cwd=HERE, capture_output=True, text=True, check=True).stdout.strip())
TOOL = re.compile(r'noqa|pragma|type:\s*ignore|nosec|ruff|mypy|pyright|fmt:')
# A string, a quoted name or a dollar body stays; a comment leaves. `--` and `/*` inside the first group are text.
SQL = re.compile(r"('(?:[^']|'')*'|\"[^\"]*\")|--[^\n]*|/\*.*?\*/", re.S)
CSS = re.compile(r"('(?:[^'\\\n]|\\.)*'|\"(?:[^\"\\\n]|\\.)*\")|/\*.*?\*/", re.S)


def git(*arguments: str) -> str:
    return subprocess.run(['git', *arguments], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def python_form(text: str) -> object:
    tree = ast.parse(text)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and ast.get_docstring(node, clean=False) is not None:
            node.body = [ast.Expr(ast.Constant('DOCSTRING')), *node.body[1:]]
    marks = [token.string for token in tokenize.generate_tokens(io.StringIO(text).readline) if token.type == tokenize.COMMENT and TOOL.search(token.string)]
    return ast.dump(tree), marks


def text_form(pattern: re.Pattern[str], text: str) -> list[str]:
    bare = pattern.sub(lambda match: match[1] or '', text)
    return [line.rstrip() for line in bare.splitlines() if line.strip()]


def forms(files: dict[str, str]) -> dict[str, object]:
    """The comparable form of each file, without comments."""
    scripts = {name: text for name, text in files.items() if name.endswith('.mjs')}
    found: dict[str, object] = {}
    if scripts:
        run = subprocess.run(['node', str(HERE / 'WRAP-2-proof.mjs'), str(ROOT / 'tools/node_modules/acorn/dist/acorn.mjs')],
                             input=json.dumps(scripts), capture_output=True, text=True, check=True)
        found.update(json.loads(run.stdout))
    for name, text in files.items():
        if name.endswith('.py'):
            found[name] = python_form(text)
        elif name.endswith('.sql'):
            found[name] = text_form(SQL, text)
        elif name.endswith('.css'):
            found[name] = text_form(CSS, text)
    return found


def broken_links(name: str, text: str) -> list[str]:
    bad = []
    for target in re.findall(r'\]\(([^)\s]+)\)', text):
        path, _, anchor = target.partition('#')
        if '://' in target:
            continue
        file = (ROOT / name).parent / path if path else ROOT / name
        if not file.exists():
            bad.append(target)
        elif anchor and file.suffix == '.md':
            heads = [re.sub(r'[^\w\- ]', '', head.lower()).strip().replace(' ', '-') for head in re.findall(r'^#+ (.+)$', file.read_text(), re.M)]
            if anchor not in heads:
                bad.append(target)
    return bad


def main() -> int:
    base = sys.argv[1]
    option = sys.argv[2] if len(sys.argv) > 2 else None
    deliberate = option == '--deliberate'
    head = None if deliberate else option
    status = git('diff', '--name-status', '--no-renames', base, *([head] if head else []), '--', 'src').splitlines()
    names = [line.split('\t')[1] for line in status]
    problems = [line for line in status if not line.startswith('M\t')]
    outside = [name for name in git('diff', '--name-only', base, *([head] if head else [])).splitlines()
               if not name.startswith(('src/', '.scratch/'))]
    problems += [f'outside src: {name}' for name in outside]
    now = {name: git('show', f'{head}:{name}') if head else (ROOT / name).read_text(encoding='utf-8') for name in names}
    before = {name: git('show', f'{base}:{name}') for name in names}
    if deliberate:
        now = dict(before)
        for suffix, old, new in (('.py', 'return ', 'return not '), ('.mjs', '===', '!=='), ('.sql', 'NOT NULL', 'NULL'), ('.css', '#3E3A39', '#3E3A38')):
            name = next(name for name in names if name.endswith(suffix) and old in ''.join(
                line for line in before[name].splitlines(True) if not line.lstrip().startswith(('#', '//', '*', '/*', '--', '"'))))
            lines = before[name].splitlines(True)
            index = next(i for i, line in enumerate(lines) if old in line and not line.lstrip().startswith(('#', '//', '*', '/*', '--', '"')))
            lines[index] = lines[index].replace(old, new, 1)
            now[name] = ''.join(lines)
            print(f'deliberate change: {name}:{index + 1}')
    left, right = forms(before), forms(now)
    different = [name for name in left if left[name] != right[name]]
    guides = [name for name in names if name.endswith('/AGENTS.md')]
    problems += [f'not covered: {name}' for name in names if name not in left and name not in guides]
    problems += [f'link: {name}: {target}' for name in guides for target in broken_links(name, now[name])]
    for suffix in ('.py', '.mjs', '.sql', '.css'):
        kind = [name for name in left if name.endswith(suffix)]
        print(f'{suffix[1:]}: {len(kind)} files, {sum(name not in different for name in kind)} equal')
    print(f'AGENTS.md: {len(guides)} files, links checked')
    for item in [*(f'NOT EQUAL: {name}' for name in different), *problems]:
        print(item)
    print(f'{len(names)} changed files, {len(different)} not equal, {len(problems)} other problems')
    return 1 if different or problems else 0


if __name__ == '__main__':
    sys.exit(main())
