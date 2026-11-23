"""Read-only scanner for the H3 code registries (AC10-AC13 test support).

The scanner reads Python source with ``ast`` and client modules with a small
JavaScript lexer. It never imports scanned files and never writes. Every check
returns ``Finding`` values that name the repository-relative file and line.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
import importlib
import importlib.util
import os
from pathlib import Path
import re
import stat
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[1]
EXCEPTIONS_FILE = 'tools/registry_literal_exceptions.toml'
CLIENT = 'src/smi_review/static/client'
CLIENT_REGISTRY = f'{CLIENT}/registry.mjs'
FRESHNESS = ROOT / 'tools/docs_freshness.py'


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    text: str

    def __str__(self):
        return f'{self.path}:{self.line}: {self.text}'


# Owner module directory (with every directory below it) and registry module of each covered set.
OWNERS = {
    'api': 'src/smi_review/api',
    'wait': 'src/smi_ingestion',
    'cost': 'src/smi_costs',
    'recent': 'src/smi_monitoring/recent',
    'polling': 'src/smi_monitoring/polling',
}
MODULES = {
    'api': 'smi_review.api.codes',
    'wait': 'smi_ingestion.codes',
    'cost': 'smi_costs.codes',
    'recent': 'smi_monitoring.recent.codes',
    'polling': 'smi_monitoring.polling.codes',
}
# Documented-list marker name -> (owner key, set name in the registry module).
MARKERS = {
    'api-error-codes': ('api', 'ERROR_CODES'),
    'api-retry-kinds': ('api', 'RETRY_KINDS'),
    'api-next-actions': ('api', 'NEXT_ACTIONS'),
    'ingestion-wait-codes': ('wait', 'WAIT_CODES'),
    'cost-codes': ('cost', 'COST_CODES'),
    'cost-refusal-reasons': ('cost', 'REFUSAL_REASONS'),
    'cost-paused-reasons': ('cost', 'PAUSED_REASONS'),
    'cost-meter-failure-reasons': ('cost', 'METER_FAILURE_REASONS'),
    'recent-x-codes': ('recent', 'RECENT_X_CODES'),
    'polling-codes': ('polling', 'POLLING_CODES'),
    'polling-statuses': ('polling', 'POLLING_STATUSES'),
}
# AC12 scope outside the owners: consumer-table files of each covered set.
CONSUMERS = {
    'api': (),
    'wait': ('src/smi_tasks/worker.py', 'src/smi_tasks/store.py'),
    'cost': ('src/smi_review/configuration/operator.py', 'src/smi_monitoring/polling/store.py',
             'src/smi_review/cost_views.py', 'src/smi_tasks/worker.py', 'src/smi_tasks/store.py',
             'src/smi_campaigns/responses/__init__.py', 'src/smi_tasks/supplementation/__init__.py',
             'src/smi_assistant/store.py', 'src/smi_campaigns/store.py', 'src/smi_monitoring/semantic/store.py'),
    'recent': ('src/smi_review/configuration/operator.py',),
    'polling': ('src/smi_review/configuration/operator.py', 'src/smi_review/recent_views.py'),
}
# The polling owner emits the recent codes that both owners share.
EXTRA_EMITTERS = {'recent': ('polling',)}
ERROR_BASE = 'EvidenceError'
CODE_SLOTS = frozenset({'reason', 'code', 'failure_code', 'blocked_reason'})


def registry(owner: str, root: Path = ROOT) -> dict[str, object]:
    """Return the public sets of one registry module, read from ``root`` by source execution."""
    path = root / OWNERS[owner] / 'codes.py'
    namespace: dict[str, object] = {}
    exec(compile(path.read_text(), str(path), 'exec'), namespace)
    return {k: v for k, v in namespace.items() if not k.startswith('__')}


def codes(owner: str, root: Path = ROOT) -> frozenset[str]:
    """Return every code of one owner's registry (polling: reason codes and statuses)."""
    values = registry(owner, root)
    names = {'api': ('ERROR_CODES', 'RETRY_KINDS', 'NEXT_ACTIONS'), 'wait': ('WAIT_CODES',), 'cost': ('COST_CODES',),
             'recent': ('RECENT_X_CODES',), 'polling': ('POLLING_CODES', 'POLLING_STATUSES')}[owner]
    return frozenset().union(*(values[name] for name in names))


def live(owner: str):
    """Import the installed registry module."""
    return importlib.import_module(MODULES[owner])


def python_files(directory: str, root: Path = ROOT) -> list[str]:
    base = root / directory
    return sorted(p.relative_to(root).as_posix() for p in base.rglob('*.py') if '__pycache__' not in p.parts)


def _name(node) -> str | None:
    return node.id if isinstance(node, ast.Name) else node.attr if isinstance(node, ast.Attribute) else None


def leaves(node):
    """Yield (line, value) for each string leaf of a slot; built text gives value ``None``."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        yield node.lineno, node.value
    elif isinstance(node, ast.IfExp):
        yield from leaves(node.body)
        yield from leaves(node.orelse)
    elif isinstance(node, ast.BoolOp):
        for value in node.values:
            yield from leaves(value)
    elif isinstance(node, ast.JoinedStr):
        yield node.lineno, None
    elif isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mod)) and _concatenates_text(node):
        yield node.lineno, None


def _concatenates_text(node: ast.BinOp) -> bool:
    """Return whether an operand of the flattened ``+``/``%`` chain of ``node`` is a ``str`` constant or an f-string.

    The chain is the nested ``BinOp`` nodes with op ``Add`` or ``Mod``, through both children; a ``BinOp`` with
    another op is one operand. The walk uses an explicit stack.
    """
    pending = [node]
    while pending:
        item = pending.pop()
        if isinstance(item, ast.BinOp) and isinstance(item.op, (ast.Add, ast.Mod)):
            pending.extend((item.right, item.left))
        elif isinstance(item, ast.JoinedStr) or isinstance(item, ast.Constant) and isinstance(item.value, str):
            return True
    return False


def _positional(call: ast.Call, index: int, keyword: str):
    if len(call.args) > index and not any(isinstance(a, ast.Starred) for a in call.args[:index + 1]):
        yield call.args[index]
    for item in call.keywords:
        if item.arg == keyword:
            yield item.value


def _defaults(function: ast.FunctionDef, name: str):
    args = function.args
    positional = args.posonlyargs + args.args
    for arg, default in zip(positional[len(positional) - len(args.defaults):], args.defaults):
        if arg.arg == name:
            yield default
    for arg, default in zip(args.kwonlyargs, args.kw_defaults):
        if arg.arg == name and default is not None:
            yield default


def _ends(node, suffixes) -> bool:
    name = _name(node)
    return name is not None and name.endswith(suffixes)


def error_classes(root: Path = ROOT) -> frozenset[str]:
    """Return ``EvidenceError`` and the names of its direct and transitive subclasses under ``src/``.

    A base is matched by its name (``ast.Name`` id or ``ast.Attribute`` attr), as the slot table reads calls.
    """
    bases: dict[str, set[str]] = {}
    for path in python_files('src', root):
        for node in ast.walk(ast.parse((root / path).read_text(), path)):
            if isinstance(node, ast.ClassDef):
                bases.setdefault(node.name, set()).update(filter(None, map(_name, node.bases)))
    found = {ERROR_BASE}
    while True:
        added = {name for name, names in bases.items() if name not in found and names & found}
        if not added:
            return frozenset(found)
        found |= added


def code_slots(tree: ast.AST, *, statuses: bool = False, errors: frozenset[str] | None = None):
    """Yield slot expressions of the cost, recent and polling owners (AC13 slot table).

    ``errors`` names the classes whose first positional argument or ``code=`` keyword is a code slot; it
    defaults to ``error_classes()`` of the real tree.
    """
    errors = error_classes() if errors is None else errors
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name = _name(node.func)
            if name in errors:
                yield from _positional(node, 0, 'code')
            if name == 'require':
                yield from _positional(node, 1, 'code')
            for item in node.keywords:
                if item.arg in CODE_SLOTS and not (name in errors and item.arg == 'code') \
                        and not (name == 'require' and item.arg == 'code'):
                    yield item.value
                if statuses and item.arg == 'status':
                    yield ('status', item.value)
        elif isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values):
                if isinstance(key, ast.Constant) and key.value in CODE_SLOTS:
                    yield value
                if statuses and isinstance(key, ast.Constant) and key.value == 'status':
                    yield ('status', value)
        elif isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if node.value is not None and _ends(target, 'reason'):
                    yield node.value
                if isinstance(target, ast.Tuple) and isinstance(node.value, ast.Tuple) \
                        and len(target.elts) == len(node.value.elts):
                    for part, value in zip(target.elts, node.value.elts):
                        if _ends(part, 'reason'):
                            yield value
        elif isinstance(node, ast.For) and isinstance(node.iter, (ast.Tuple, ast.List)):
            target = node.target
            if _ends(target, ('reason', 'code')):
                yield from node.iter.elts
            elif isinstance(target, ast.Tuple):
                index = [i for i, part in enumerate(target.elts) if _ends(part, ('reason', 'code'))]
                for element in node.iter.elts:
                    if isinstance(element, ast.Tuple):
                        for i in index:
                            if i < len(element.elts):
                                yield element.elts[i]


def api_slots(tree: ast.AST):
    """Yield (registry set, expression) slots of the API owner."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name = _name(node.func)
            if name == 'ApiFault':
                for value in _positional(node, 0, 'code'):
                    yield 'ERROR_CODES', value
                for value in _positional(node, 2, 'retry_kind'):
                    yield 'RETRY_KINDS', value
            if name == 'reject':
                for value in _positional(node, 1, 'code'):
                    yield 'ERROR_CODES', value
        elif isinstance(node, ast.ClassDef) and node.name == 'ApiFault':
            for item in node.body:
                if isinstance(item, ast.FunctionDef) and item.name == '__init__':
                    for value in _defaults(item, 'code'):
                        yield 'ERROR_CODES', value
                    for value in _defaults(item, 'retry_kind'):
                        yield 'RETRY_KINDS', value
        elif isinstance(node, ast.FunctionDef) and node.name == 'reject':
            for value in _defaults(node, 'code'):
                yield 'ERROR_CODES', value


def wait_slots(tree: ast.AST):
    """Yield slots of the ingestion wait codes."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            for item in node.keywords:
                if item.arg == 'waiting':
                    yield item.value
            if _name(node.func) == 'wait':
                yield from _positional(node, 0, 'code')
        elif isinstance(node, ast.FunctionDef) and node.name == 'wait':
            yield from _defaults(node, 'code')


def text_fields(tree: ast.AST):
    """Yield (line, field literal) of each ``text(value, field)`` call with a literal field."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'text':
            for value in _positional(node, 1, 'field'):
                for line, field in leaves(value):
                    yield line, field


def load_exceptions(root: Path = ROOT, path: str = EXCEPTIONS_FILE) -> list[dict[str, str]]:
    """Read and validate the literal-exception file; raise ``ValueError`` with one detail."""
    file = root / path
    if not file.exists():
        return []
    if not file.is_file():
        raise ValueError('not a regular file')
    raw = file.read_bytes()
    if len(raw) > 1_048_576:
        raise ValueError('file is larger than 1 MiB')
    if raw.startswith(b'\xef\xbb\xbf'):
        raise ValueError('file has a BOM')
    try:
        data = tomllib.loads(raw.decode('utf-8'))
    except (UnicodeDecodeError, tomllib.TOMLDecodeError, RecursionError, ValueError) as error:
        raise ValueError(f'not valid TOML: {type(error).__name__}') from None
    if set(data) - {'exception'}:
        raise ValueError('unknown top-level key')
    entries = data.get('exception', [])
    if not isinstance(entries, list):
        raise ValueError('exception is not an array of tables')
    seen = set()
    for number, entry in enumerate(entries, 1):
        if not isinstance(entry, dict) or set(entry) != {'file', 'literal', 'reason'}:
            raise ValueError(f'entry {number} needs exactly file, literal and reason')
        if not all(isinstance(entry[key], str) for key in entry):
            raise ValueError(f'entry {number} has a value that is not a string')
        reason = entry['reason']
        if not 1 <= len(reason) <= 500 or not any(c.isalnum() for c in reason):
            raise ValueError(f'entry {number} has an invalid reason')
        key = (entry['file'], entry['literal'])
        if key in seen:
            raise ValueError(f'entry {number} is a duplicate')
        seen.add(key)
    return entries


def _exempt(exceptions) -> set[tuple[str, str]]:
    return {(entry['file'], entry['literal']) for entry in exceptions}


def clause_a(root: Path = ROOT, exceptions=None) -> list[Finding]:
    """AC13 clause (a): a recognized slot holds a code of its own registry; built text fails."""
    exceptions = load_exceptions(root) if exceptions is None else exceptions
    exempt = _exempt(exceptions)
    findings = []

    def check(path, line, value, allowed, label):
        if value is None:
            findings.append(Finding(path, line, f'{label} slot builds a code at run time'))
        elif value not in allowed and (path, value) not in exempt:
            findings.append(Finding(path, line, f'unregistered {label} code {value!r}'))

    api = registry('api', root)
    for path in python_files(OWNERS['api'], root):
        tree = ast.parse((root / path).read_text(), path)
        for name, expression in api_slots(tree):
            for line, value in leaves(expression):
                check(path, line, value, api[name], 'API')
    for line, key, value in client_error_slots((root / CLIENT / 'api.mjs').read_text()):
        allowed = {'code': api['ERROR_CODES'], 'retry_kind': api['RETRY_KINDS'], 'next_action': api['NEXT_ACTIONS']}[key]
        check(f'{CLIENT}/api.mjs', line, value, allowed, 'API')
    mapping = api['NEXT_ACTION']
    if set(mapping) != set(api['RETRY_KINDS']) or not set(mapping.values()) <= set(api['NEXT_ACTIONS']):
        findings.append(Finding(f"{OWNERS['api']}/codes.py", 1, 'NEXT_ACTION does not map every retry kind to a next action'))
    wait = codes('wait', root)
    for path in python_files(OWNERS['wait'], root):
        for expression in wait_slots(ast.parse((root / path).read_text(), path)):
            for line, value in leaves(expression):
                check(path, line, value, wait, 'wait')
    recent = registry('recent', root)['RECENT_X_CODES']
    cost = registry('cost', root)
    polling = registry('polling', root)
    allowed = {'cost': cost['COST_CODES'], 'recent': recent, 'polling': polling['POLLING_CODES'] | recent}
    errors = error_classes(root)
    for owner in ('cost', 'recent', 'polling'):
        for path in python_files(OWNERS[owner], root):
            tree = ast.parse((root / path).read_text(), path)
            for slot in code_slots(tree, statuses=owner == 'polling', errors=errors):
                if isinstance(slot, tuple):
                    for line, value in leaves(slot[1]):
                        check(path, line, value, polling['POLLING_STATUSES'], 'status')
                    continue
                for line, value in leaves(slot):
                    check(path, line, value, allowed[owner], owner)
            if owner == 'cost':
                for line, field in text_fields(tree):
                    if field is None:
                        findings.append(Finding(path, line, 'cost text field is built at run time'))
                    elif field not in cost['INVALID_COST_FIELDS']:
                        findings.append(Finding(path, line, f'cost text field {field!r} is not in INVALID_COST_FIELDS'))
    return sorted(set(findings), key=lambda f: (f.path, f.line, f.text))


def scope(root: Path = ROOT) -> dict[str, list[str]]:
    """AC12 scope: Python files per registry (owners, extra emitters and consumer-table files)."""
    result = {}
    for owner in OWNERS:
        files = set(python_files(OWNERS[owner], root))
        for extra in EXTRA_EMITTERS.get(owner, ()):
            files |= set(python_files(OWNERS[extra], root))
        files |= {path for path in CONSUMERS[owner] if (root / path).is_file()}
        result[owner] = sorted(files)
    return result


def python_literals(root: Path = ROOT, exceptions=None) -> list[Finding]:
    """AC12 for Python: no string literal equals a code of a set the file emits or consumes."""
    exceptions = load_exceptions(root) if exceptions is None else exceptions
    exempt = _exempt(exceptions)
    findings = []
    for owner, files in scope(root).items():
        values = codes(owner, root)
        registry_file = f'{OWNERS[owner]}/codes.py'
        for path in files:
            if path == registry_file:
                continue
            for node in ast.walk(ast.parse((root / path).read_text(), path)):
                if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value in values \
                        and (path, node.value) not in exempt:
                    findings.append(Finding(path, node.lineno, f'literal {node.value!r} of the {owner} registry'))
    return sorted(set(findings), key=lambda f: (f.path, f.line, f.text))


def client_files(root: Path = ROOT) -> list[str]:
    return sorted(p.relative_to(root).as_posix() for p in (root / CLIENT).glob('*.mjs')
                  if p.relative_to(root).as_posix() != CLIENT_REGISTRY)


JS_ESCAPE = re.compile(r'\\(u\{[0-9A-Fa-f]+\}|u[0-9A-Fa-f]{4}|x[0-9A-Fa-f]{2}|\r\n|[\s\S])')
JS_SINGLE_ESCAPES = {'n': '\n', 'r': '\r', 't': '\t', 'b': '\b', 'f': '\f', 'v': '\v', '0': '\0'}
JS_LINE_TERMINATORS = ('\r\n', '\n', '\r', '\u2028', '\u2029')


def _js_escape(match) -> str:
    escape = match.group(1)
    if escape in JS_LINE_TERMINATORS:
        return ''
    if escape.startswith('u{'):
        point = int(escape[2:-1], 16)
        return chr(point) if point <= 0x10FFFF else escape
    if len(escape) > 1:
        return chr(int(escape[1:], 16))
    return JS_SINGLE_ESCAPES.get(escape, escape)


def js_unescape(raw: str) -> str:
    """Decode the escapes of a JavaScript string or plain template body as JavaScript decodes them.

    ``\\xHH``, ``\\uHHHH`` and ``\\u{H...}`` give their code point; ``\\n \\r \\t \\b \\f \\v \\0`` give their
    control character; a backslash before a line terminator gives nothing; any other ``\\c`` gives ``c``.
    """
    return JS_ESCAPE.sub(_js_escape, raw)


JS_REGEX_PREFIXES = ('', '(', ',', '=', ':', '[', '!', '&', '|', '?', '{', '}', ';', 'return')


def _js_regex_end(source: str, j: int) -> int:
    """Return the index after the regex literal whose ``/`` is at ``source[j]``, flags included.

    The body honours ``\\`` escapes and ``[...]`` classes and stops at the line end, which it does not consume.
    """
    n, j, in_class = len(source), j + 1, False
    while j < n and source[j] != '\n':
        if source[j] == '\\':
            j += 1 if source[j + 1:j + 2] == '\n' else 2
            continue
        if source[j] == '[':
            in_class = True
        elif source[j] == ']':
            in_class = False
        elif source[j] == '/' and not in_class:
            j += 1
            while j < n and source[j].isalpha():
                j += 1
            return j
        j += 1
    return j


def _js_template(source: str, i: int, line: int) -> tuple[str, str | None, int, int]:
    """Read the template that opens at ``source[i]``; return ``(kind, value, end, line)``.

    A substitution ``${...}`` is a balanced region: ``{``/``}`` nest in it, and quoted strings, templates (with
    their own substitutions), comments and regex literals in it are skipped as whole units, with escapes
    honoured. A ``/`` starts a regex literal when the previous significant token of the substitution is in
    ``JS_REGEX_PREFIXES`` (``''`` right after ``${``), as in ``js_tokens``. The template ends at the first
    backtick of its own text, outside every substitution. ``end`` is the index after that backtick and ``line``
    the line there. The walk uses an explicit stack: ``'`'`` is template text, ``'$'`` a substitution and
    ``'{'`` a brace inside a substitution.
    """
    n, j, parts, substitution, stack = len(source), i + 1, [], False, ['`']
    previous = ''
    while j < n and stack:
        ch = source[j]
        if stack[-1] == '`':
            if ch == '\\':
                if len(stack) == 1:
                    parts.append(source[j:j + 2])
                else:
                    line += source[j + 1:j + 2] == '\n'
                j += 2
                continue
            if ch == '`':
                stack.pop()
                previous = 'string'
            elif source.startswith('${', j):
                substitution = True
                stack.append('$')
                previous = ''
                j += 2
                continue
            elif len(stack) == 1:
                parts.append(ch)
            line += ch == '\n'
            j += 1
            continue
        if source.startswith('//', j):
            end = source.find('\n', j)
            j = n if end < 0 else end
            continue
        if source.startswith('/*', j):
            end = source.find('*/', j + 2)
            end = n if end < 0 else end + 2
            line += source.count('\n', j, end)
            j = end
            continue
        if ch == '/' and previous in JS_REGEX_PREFIXES:
            end = _js_regex_end(source, j)
            line += source.count('\n', j, end)
            j, previous = end, 'regex'
            continue
        if ch.isalpha() or ch in '_$':
            end = j
            while end < n and (source[end].isalnum() or source[end] in '_$'):
                end += 1
            previous = 'return' if source[j:end] == 'return' else 'identifier'
            j = end
            continue
        if ch in '\'"':
            j += 1
            while j < n and source[j] != ch:
                step = 2 if source[j] == '\\' else 1
                line += source.count('\n', j, j + step)
                j += step
            previous = 'string'
        elif ch == '`':
            stack.append('`')
        elif ch == '{':
            stack.append('{')
            previous = '{'
        elif ch == '}':
            stack.pop()
            previous = '}'
        elif not ch.isspace():
            previous = ch
        line += ch == '\n'
        j += 1
    if substitution:
        return 'template-expression', None, j, line
    return 'string', js_unescape(''.join(parts)), j, line


def js_tokens(source: str):
    """Yield (kind, value, line) for strings, plain template strings and identifiers.

    The lexer ignores comments and regular-expression literals. A string or plain template value is decoded
    by ``js_unescape``. A template string with a substitution yields kind ``template-expression`` and no value;
    ``_js_template`` reads it to the backtick that closes it, past nested templates and strings in substitutions.
    """
    i, line, n = 0, 1, len(source)
    previous = ''
    while i < n:
        c = source[i]
        if c == '\n':
            line += 1
            i += 1
            continue
        if c.isspace():
            i += 1
            continue
        if source.startswith('//', i):
            i = source.find('\n', i)
            i = n if i < 0 else i
            continue
        if source.startswith('/*', i):
            end = source.find('*/', i + 2)
            end = n if end < 0 else end + 2
            line += source.count('\n', i, end)
            i = end
            continue
        if c == '`':
            kind, value, i, end_line = _js_template(source, i, line)
            yield kind, value, line
            line, previous = end_line, 'string'
            continue
        if c in '\'"':
            start_line, j, parts = line, i + 1, []
            while j < n and source[j] != c:
                if source[j] == '\\':
                    parts.append(source[j:j + 2])
                    j += 2
                    continue
                if source[j] == '\n':
                    line += 1
                parts.append(source[j])
                j += 1
            yield 'string', js_unescape(''.join(parts)), start_line
            i = j + 1
            previous = 'string'
            continue
        if c == '/' and previous in JS_REGEX_PREFIXES:
            j, in_class = i + 1, False
            while j < n and source[j] != '\n':
                if source[j] == '\\':
                    j += 2
                    continue
                if source[j] == '[':
                    in_class = True
                elif source[j] == ']':
                    in_class = False
                elif source[j] == '/' and not in_class:
                    break
                j += 1
            i = j + 1
            while i < n and source[i].isalpha():
                i += 1
            previous = 'regex'
            continue
        if c.isalpha() or c in '_$':
            j = i
            while j < n and (source[j].isalnum() or source[j] in '_$'):
                j += 1
            word = source[i:j]
            yield ('identifier', word, line)
            previous = 'return' if word == 'return' else 'identifier'
            i = j
            continue
        yield ('punct', c, line)
        previous = c
        i += 1


def js_literals(source: str, values: frozenset[str]):
    """Yield (line, value) for each quoted string, plain template or unquoted object key in ``values``."""
    tokens = list(js_tokens(source))
    for index, (kind, value, line) in enumerate(tokens):
        if kind == 'string' and value in values:
            yield line, value
        elif kind == 'identifier' and value in values:
            before = tokens[index - 1] if index else ('punct', '{', line)
            after = tokens[index + 1] if index + 1 < len(tokens) else ('punct', '', line)
            if after[:2] == ('punct', ':') and before[:2] in (('punct', '{'), ('punct', ',')):
                yield line, value


def client_literals(root: Path = ROOT, exceptions=None) -> list[Finding]:
    """AC12 for the client: no API code literal outside ``registry.mjs`` and the exception file."""
    exceptions = load_exceptions(root) if exceptions is None else exceptions
    exempt = _exempt(exceptions)
    values = codes('api', root)
    findings = []
    for path in client_files(root):
        for line, value in js_literals((root / path).read_text(), values):
            if (path, value) not in exempt:
                findings.append(Finding(path, line, f'client literal {value!r} of the API registry'))
    return findings


def _is(token, value: str) -> bool:
    return token[0] == 'punct' and token[1] == value


def _brackets(tokens) -> dict[int, int]:
    """Map the index of each opening bracket token to the index of its closing bracket."""
    match, openers = {}, []
    for index, token in enumerate(tokens):
        if token[0] == 'punct' and token[1] in '([{':
            openers.append(index)
        elif token[0] == 'punct' and token[1] in ')]}' and openers:
            match[openers.pop()] = index
    return match


LOGICAL_PAIRS = frozenset({('|', '|'), ('&', '&'), ('?', '?')})


def _ungroup(tokens, match, start: int, end: int) -> tuple[int, int]:
    """Return ``(start, end)`` without the parentheses that only group the whole range."""
    while end - start >= 2 and _is(tokens[start], '(') and match.get(start) == end - 1:
        start, end = start + 1, end - 1
    return start, end


@dataclass(frozen=True)
class _TopLevel:
    """The top-level operators of one token range of a client slot value."""

    question: int | None
    colon: int | None
    logical: tuple[int, ...]
    plus: tuple[int, ...]
    arrow: bool
    compare: bool
    numeric: bool


JS_PREFIX_WORDS = frozenset({
    'await', 'case', 'delete', 'do', 'else', 'in', 'instanceof', 'new', 'return', 'throw', 'typeof', 'void', 'yield'})


def _member_name(tokens, index: int) -> bool:
    """Return whether the identifier ``tokens[index]`` is a member name: it follows ``.`` (also ``?.``) or ``#``."""
    return index > 0 and tokens[index - 1][0] == 'punct' and tokens[index - 1][1] in '.#'


def _ends_operand(tokens, index: int) -> bool:
    """Return whether ``tokens[index]`` can be the last token of an operand, so that a ``-`` after it is binary."""
    kind, value, _ = tokens[index]
    if kind in ('string', 'template-expression'):
        return True
    if kind == 'identifier':
        return value not in JS_PREFIX_WORDS or _member_name(tokens, index)
    return value in ')]}' or value.isdigit()


def _top_level(tokens, match, start: int, end: int) -> _TopLevel:
    """Scan the top-level tokens of ``tokens[start:end]`` once; brackets are skipped through ``match``.

    It records the first ternary ``?`` and its ``:``, the ``||``/``&&``/``??`` positions, an arrow ``=>``, a
    comparison (``==``, ``===``, ``!=``, ``!==``, ``<``, ``>``, ``<=``, ``>=``, and ``in`` or ``instanceof`` that
    is not a member name) and a
    numeric outer operator before any ``?``. A numeric outer operator is a shift (``<<``, ``>>``, ``>>>``), a
    single ``|``, ``&`` or ``^``, or a binary ``-`` that is the last top-level additive operator. ``+`` and binary
    ``-`` are left-associative, so ``plus`` holds only the ``+`` positions after the last binary ``-``: the part
    before the first of them is one operand.
    """
    def punct(index, value):
        return start <= index < end and _is(tokens[index], value)

    question, colon, depth, logical, plus = None, None, 0, [], []
    arrow = compare = shift_or_bitwise = False
    minus = None
    index = start
    while index < end:
        token = tokens[index]
        if token[0] == 'punct' and token[1] in '([{' and index in match:
            index = match[index] + 1
            continue
        if _is(token, '?') and not punct(index - 1, '?') and not punct(index + 1, '?') \
                and not punct(index + 1, '.'):
            if question is None:
                question = index
            else:
                depth += 1
        elif _is(token, ':') and question is not None:
            if depth == 0:
                colon = index
                break
            depth -= 1
        elif question is None and index + 1 < end and token[0] == 'punct' == tokens[index + 1][0] \
                and (token[1], tokens[index + 1][1]) in LOGICAL_PAIRS:
            logical.append(index)
            index += 2
            continue
        elif question is None and _is(token, '=') and punct(index + 1, '>'):
            arrow = True
            break
        elif question is None and (_is(token, '=') or _is(token, '!')) and punct(index + 1, '='):
            compare = True
            index += 1
            while punct(index, '='):
                index += 1
            continue
        elif question is None and token[0] == 'punct' and token[1] in '<>':
            if punct(index + 1, token[1]):
                shift_or_bitwise = True
                while punct(index, token[1]):
                    index += 1
                continue
            compare = True
        elif question is None and token[0] == 'punct' and token[1] in '|&^':
            shift_or_bitwise = True
        elif question is None and token[0] == 'identifier' and token[1] in ('in', 'instanceof') \
                and not _member_name(tokens, index):
            compare = True
        elif question is None and _is(token, '-') and index > start and _ends_operand(tokens, index - 1):
            minus = index
        elif question is None and _is(token, '+') and index > start:
            plus.append(index)
        index += 1
    if minus is not None:
        plus = [position for position in plus if position > minus]
    numeric = shift_or_bitwise or (minus is not None and not plus)
    return _TopLevel(question, colon, tuple(logical), tuple(plus), arrow, compare, numeric)


def _operands(start: int, end: int, operators) -> list[tuple[int, int]]:
    """Return the ranges between the one-token ``operators`` of ``tokens[start:end]``, left to right."""
    bounds = [start - 1, *operators, end]
    return [(a + 1, b) for a, b in zip(bounds, bounds[1:])]


def _concatenation_line(tokens, match, start: int, end: int, plus) -> int | None:
    """Return the line of the first string operand of the ``+`` chain of ``tokens[start:end]``, or ``None``.

    An operand is a string operand when, after ``_ungroup``, it is one ``string`` or ``template-expression``
    token, or when it is itself a ``+`` chain (no ``?:``, logical operator, arrow, comparison or numeric outer
    operator at its top level) with a string operand. The walk uses an explicit stack, left to right.
    """
    pending = list(reversed(_operands(start, end, plus)))
    while pending:
        a, b = _ungroup(tokens, match, *pending.pop())
        if b - a == 1:
            if tokens[a][0] in ('string', 'template-expression'):
                return tokens[a][2]
            continue
        if b - a < 1:
            continue
        inner = _top_level(tokens, match, a, b)
        if inner.question is None and not (inner.logical or inner.arrow or inner.compare or inner.numeric) \
                and inner.plus:
            pending.extend(reversed(_operands(a, b, inner.plus)))
    return None


def _client_leaves(tokens, match, start: int, end: int):
    """Yield (line, value) for the leaves of the client slot value ``tokens[start:end]``.

    The grammar is the closed grammar of ``leaves``: a leaf is the whole value, a ``?:`` branch (not its
    condition) or an operand of ``||``, ``&&`` or ``??``, recursively, through parentheses that only group. A
    string leaf gives its value; a template with a substitution, or a concatenation with a string operand (also
    one inside parentheses that only group or inside a nested concatenation, see ``_concatenation_line``),
    gives ``None``. A call, a subscript, an array or object literal, a member access or a ternary condition gives
    nothing. Like Python ``Lambda`` and ``Compare``, an arrow function (a top-level ``=>`` before any ``?:``
    split) and a comparison (a top-level ``==``, ``===``, ``!=``, ``!==``, ``<``, ``>``, ``<=``, ``>=``, ``in``
    or ``instanceof`` in a range without ``?:`` or logical operators) give nothing. In such a range, a shift, a
    bitwise operator or an outer subtraction (see ``_top_level``) also gives nothing. The walk uses an explicit
    stack and one ``_top_level`` pass over each level.
    """
    pending_ranges = [(start, end)]
    while pending_ranges:
        start_bound, end_bound = _ungroup(tokens, match, *pending_ranges.pop())
        if start_bound >= end_bound:
            continue
        top = _top_level(tokens, match, start_bound, end_bound)
        if top.arrow:
            continue
        if top.question is not None:
            if top.colon is not None:
                pending_ranges.append((top.colon + 1, end_bound))
                pending_ranges.append((top.question + 1, top.colon))
            continue
        if top.logical:
            bounds = [start_bound - 2, *top.logical, end_bound]
            pending_ranges.extend(reversed([(a + 2, b) for a, b in zip(bounds, bounds[1:])]))
            continue
        if top.compare or top.numeric:
            continue
        if end_bound - start_bound == 1:
            kind, value, line = tokens[start_bound]
            if kind == 'string':
                yield line, value
            elif kind == 'template-expression':
                yield line, None
            continue
        if top.plus:
            line = _concatenation_line(tokens, match, start_bound, end_bound, top.plus)
            if line is not None:
                yield line, None


def client_error_slots(source: str):
    """Yield (line, key, value) for the leaves of ``code``/``retry_kind``/``next_action`` object entries.

    The key is an identifier or a quoted string with exactly that value; a computed key is not a slot. The
    value ends at the first top-level comma or at the closing bracket of the object; ``_client_leaves`` reads
    its leaves.
    """
    tokens = list(js_tokens(source))
    match = _brackets(tokens)
    for index, (kind, value, line) in enumerate(tokens):
        if kind not in ('identifier', 'string') or value not in ('code', 'retry_kind', 'next_action'):
            continue
        if index + 1 >= len(tokens) or tokens[index + 1][:2] != ('punct', ':') or tokens[index - 1][:2] not in (
                ('punct', '{'), ('punct', ',')):
            continue
        depth, j = 0, index + 2
        while j < len(tokens):
            token = tokens[j]
            if token[0] == 'punct' and token[1] in '([{':
                depth += 1
            elif token[0] == 'punct' and token[1] in ')]}':
                if depth == 0:
                    break
                depth -= 1
            elif token[0] == 'punct' and token[1] == ',' and depth == 0:
                break
            j += 1
        for leaf_line, leaf in _client_leaves(tokens, match, index + 2, j):
            yield leaf_line, value, leaf


def unused_exceptions(root: Path = ROOT, exceptions=None) -> list[dict[str, str]]:
    """Return exception entries whose literal does not occur in their file."""
    exceptions = load_exceptions(root) if exceptions is None else exceptions
    all_codes = frozenset().union(*(codes(owner, root) for owner in OWNERS))
    unused = []
    for entry in exceptions:
        path = root / entry['file']
        if not path.is_file() or entry['literal'] not in all_codes:
            unused.append(entry)
            continue
        if path.suffix == '.py':
            found = any(isinstance(n, ast.Constant) and n.value == entry['literal'] for n in ast.walk(ast.parse(path.read_text())))
        else:
            found = any(v == entry['literal'] for _, v in js_literals(path.read_text(), frozenset({entry['literal']})))
        if not found:
            unused.append(entry)
    return unused


MARKER = re.compile(r'<!--\s*(/?)registry(?::\s*([^\s>]*))?\s*-->')
FENCE = re.compile(r'^\s*(?:>\s*)*(`{3,}|~{3,})')


def documented_lists(path: Path, relative: str):
    """Return (regions, findings): regions are (name, line, [(span line, span text)]).

    Lines split as AC2 splits them (LF, CRLF or CR). A line covered by an inline code span that opened on an
    earlier line (the AC2(a) spans of the freshness check) is never a marker. A region's entries are exactly the
    AC2(a) spans whose opening line is after the opening marker and before the closing marker; each is reported
    at the line where it opens.
    """
    findings, regions = [], []
    fence = None
    current = None
    text = path.read_text(encoding='utf-8')
    spans, _ = freshness().parse_markdown(text)
    inside_spans = {number for span in spans for number in range(span.line + 1, span.end_line + 1)}
    for number, line in enumerate(freshness().LINE_END.split(text), 1):
        opening = FENCE.match(line)
        if fence is not None:
            if opening and opening.group(1)[0] == fence[0] and len(opening.group(1)) >= len(fence) \
                    and line.strip().lstrip('>').strip() == opening.group(1):
                fence = None
            continue
        if opening:
            fence = opening.group(1)
            continue
        stripped = line.strip()
        marker = MARKER.fullmatch(stripped) if number not in inside_spans else None
        if marker:
            closing, name = marker.group(1) == '/', marker.group(2)
            if closing:
                if current is None:
                    findings.append(Finding(relative, number, 'registry marker closes without an opening marker'))
                else:
                    name, start = current
                    entries = [(span.line, span.text.strip()) for span in spans if start < span.line < number]
                    regions.append((name, start, entries))
                    current = None
                continue
            if current is not None:
                findings.append(Finding(relative, number, 'registry marker is nested'))
                continue
            if name not in MARKERS:
                findings.append(Finding(relative, number, f'unknown registry marker {name!r}'))
                continue
            current = (name, number)
            continue
    if current is not None:
        findings.append(Finding(relative, current[1], 'registry marker is not closed'))
    return regions, findings


def freshness():
    """Load ``tools/docs_freshness.py`` from its file location, as ``tools/check_docs.py`` does."""
    name = 'smi_docs_freshness'
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, FRESHNESS)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


def checked_documents(root: Path = ROOT) -> list[str]:
    """Return the checked documents of the freshness check that are regular files of the working tree.

    The set comes from the Git listing of ``root`` through the freshness check's own definition, so the two
    checks read the same documents.
    """
    module = freshness()
    return [path for path in module.checked_documents(module.read_listing(root))
            if os.path.lexists(root / path) and stat.S_ISREG(os.lstat(root / path).st_mode)]


def documented(root: Path = ROOT, documents=None) -> tuple[list[tuple[str, str, int, frozenset[str]]], list[Finding]]:
    """AC13 clause (e): every marked list equals its registry set; each span is a member."""
    findings, found = [], []
    for relative in documents if documents is not None else checked_documents(root):
        regions, problems = documented_lists(root / relative, relative)
        findings.extend(problems)
        for name, line, spans in regions:
            owner, attribute = MARKERS[name]
            expected = frozenset(registry(owner, root)[attribute])
            listed = frozenset(text for _, text in spans)
            for span_line, text in spans:
                if text not in expected:
                    findings.append(Finding(relative, span_line, f'{text!r} is not a code of {name}'))
            if listed != expected:
                missing = sorted(expected - listed)
                if missing:
                    findings.append(Finding(relative, line, f'{name} list misses {missing}'))
            found.append((relative, name, line, listed))
    return found, findings
