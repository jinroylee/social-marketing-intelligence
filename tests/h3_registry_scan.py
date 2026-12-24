"""Read-only scanner for the H3 code registries (AC10-AC13 test support).

The scanner reads Python source with ``ast`` and client modules with the
tools-locked Acorn parser, which ``tests/h3_js_scan.mjs`` runs in ``node``. It
never imports scanned files and never writes. Every check returns ``Finding``
values that name the repository-relative file and line.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
import importlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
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
             'src/smi_review/spending_reads.py', 'src/smi_tasks/worker.py', 'src/smi_tasks/store.py',
             'src/smi_campaigns/responses/__init__.py', 'src/smi_tasks/supplementation/__init__.py',
             'src/smi_assistant/store.py', 'src/smi_campaigns/store.py', 'src/smi_monitoring/semantic/store.py'),
    'recent': ('src/smi_review/configuration/operator.py',),
    'polling': ('src/smi_review/configuration/operator.py', 'src/smi_review/monitoring_reads.py'),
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
    for line, key, value in client_error_slots((root / CLIENT / 'api.mjs').read_text(), f'{CLIENT}/api.mjs'):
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


JS_SCRIPT = Path(__file__).with_name('h3_js_scan.mjs')
JS_TOOLS = ROOT / 'tools'
JS_INSTALL = 'npm ci --prefix tools --ignore-scripts'
SLOT_KEYS = ('code', 'retry_kind', 'next_action')
NOT_INIT = frozenset({'computed', 'shorthand', 'method', 'accessor'})


class JavaScriptReadError(RuntimeError):
    """Client JavaScript could not be read: a file Acorn rejects, a missing ``node`` or a missing Acorn package."""


@dataclass(frozen=True)
class JsFacts:
    """The syntax facts of one client module, as ``tests/h3_js_scan.mjs`` prints them.

    ``strings`` holds ``(start, line, value)`` for each string literal and each template without a substitution.
    ``properties`` holds ``(start, line, key_kind, key, flags, value)`` for each object property; ``value`` indexes
    ``nodes`` (``-1`` in an object pattern). ``nodes`` is the flat expression tree of the property values.
    """

    strings: tuple
    properties: tuple
    nodes: tuple


def js_facts(sources: dict[str, str]) -> dict[str, JsFacts]:
    """Parse each named source with the locked Acorn parser in one ``node`` run and return its facts by name.

    The sources are ECMAScript 2022 module text. Raises ``JavaScriptReadError`` that names the file Acorn rejects,
    the missing ``node`` program, or the install command when the locked Acorn package is missing; it never
    returns facts for a source that was not parsed.
    """
    node = shutil.which('node')
    if node is None:
        raise JavaScriptReadError(f'node is not on PATH: the client registry scan runs {JS_SCRIPT.name} with node')
    names = list(sources)
    request = json.dumps({'files': [{'name': name, 'source': sources[name]} for name in names]})
    result = subprocess.run([node, str(JS_SCRIPT), str(JS_TOOLS)], input=request, capture_output=True,
                            text=True, encoding='utf-8', check=False)
    try:
        reply = json.loads(result.stdout)
    except ValueError:
        reply = None
    if result.returncode or not isinstance(reply, dict):
        raise JavaScriptReadError(f'{JS_SCRIPT.name} failed with exit {result.returncode}: {result.stderr.strip()[-2000:]}')
    error = reply.get('error')
    if error is not None:
        if error['kind'] == 'acorn':
            raise JavaScriptReadError(f"{error['message']}; install it with {JS_INSTALL}")
        raise JavaScriptReadError(f"{error['name']}: Acorn rejects the ECMAScript 2022 module text: {error['message']}")
    return {name: JsFacts(tuple(map(tuple, facts['strings'])), tuple(map(tuple, facts['properties'])),
                          tuple(facts['nodes']))
            for name, facts in zip(names, reply['files'], strict=True)}


def _literals(facts: JsFacts, values: frozenset[str]):
    """Yield (line, value) for each string, plain template or unquoted object key in ``values``, in source order."""
    found = [(start, line, value) for start, line, value in facts.strings if value in values]
    found += [(start, line, key) for start, line, kind, key, flags, _ in facts.properties
              if kind == 'identifier' and key in values and not NOT_INIT.intersection(flags)]
    for _, line, value in sorted(found):
        yield line, value


def js_literals(source: str, values: frozenset[str], name: str = '<source>'):
    """Yield (line, value) for each quoted string, plain template or unquoted object key in ``values``.

    Acorn decodes the escapes. A template with a substitution is not a literal; a string inside its substitution
    is. ``name`` names the source in a ``JavaScriptReadError``.
    """
    yield from _literals(js_facts({name: source})[name], values)


def client_literals(root: Path = ROOT, exceptions=None) -> list[Finding]:
    """AC12 for the client: no API code literal outside ``registry.mjs`` and the exception file."""
    exceptions = load_exceptions(root) if exceptions is None else exceptions
    exempt = _exempt(exceptions)
    values = codes('api', root)
    facts = js_facts({path: (root / path).read_text() for path in client_files(root)})
    findings = []
    for path, file_facts in facts.items():
        for line, value in _literals(file_facts, values):
            if (path, value) not in exempt:
                findings.append(Finding(path, line, f'client literal {value!r} of the API registry'))
    return findings


def _concatenation_line(nodes, index: int) -> int | None:
    """Return the line of the first string operand of the ``+`` chain ``nodes[index]``, or ``None``.

    An operand is a string operand when it is a string or a template, or when it is itself a ``+`` with a string
    operand. Parentheses that only group are not in the tree. The walk uses an explicit stack, left to right.
    """
    pending = [index]
    while pending:
        node = nodes[pending.pop()]
        if node[0] in ('string', 'template'):
            return node[1]
        if node[0] == 'binary' and node[2] == '+':
            pending += [node[4], node[3]]
    return None


def _client_leaves(nodes, index: int):
    """Yield (line, value) for the leaves of the client slot value ``nodes[index]``.

    The grammar is the closed grammar of ``leaves``: a leaf is the whole value, a ``?:`` branch (not its
    condition) or an operand of ``||``, ``&&`` or ``??``, recursively; parentheses that only group are not in the
    tree. A string or a template without a substitution gives its value; a template with a substitution, or a
    ``+`` with a string operand (see ``_concatenation_line``), gives ``None``. Every other expression gives
    nothing: a call, a member access, a subscript, an array or object literal, an arrow function, an assignment, a
    unary or update expression, and a binary expression other than ``+``, that is a comparison, a shift, a
    bitwise operator or an outer subtraction (``+`` and ``-`` group to the left, so ``'a' + x - y`` is a ``-``).
    The walk uses an explicit stack.
    """
    pending = [index]
    while pending:
        at = pending.pop()
        node = nodes[at]
        kind, line = node[0], node[1]
        if kind == 'conditional':
            pending += [node[4], node[3]]
        elif kind == 'logical':
            pending += [node[4], node[3]]
        elif kind == 'string':
            yield line, node[2]
        elif kind == 'template':
            yield line, node[3] if node[2] == 0 else None
        elif kind == 'binary' and node[2] == '+':
            built = _concatenation_line(nodes, at)
            if built is not None:
                yield built, None


def _error_slots(facts: JsFacts):
    for _, _, kind, key, flags, value in facts.properties:
        if kind in ('identifier', 'string') and key in SLOT_KEYS and value >= 0 and not NOT_INIT.intersection(flags):
            for line, leaf in _client_leaves(facts.nodes, value):
                yield line, key, leaf


def client_error_slots(source: str, name: str = '<source>'):
    """Yield (line, key, value) for the leaves of ``code``/``retry_kind``/``next_action`` object entries.

    The key of an object-literal property is an identifier or a string with exactly that value; a computed key,
    a shorthand, a method and an accessor are not slots. ``_client_leaves`` reads the leaves of the value.
    ``name`` names the source in a ``JavaScriptReadError``.
    """
    yield from _error_slots(js_facts({name: source})[name])


def unused_exceptions(root: Path = ROOT, exceptions=None) -> list[dict[str, str]]:
    """Return exception entries whose literal does not occur in their file."""
    exceptions = load_exceptions(root) if exceptions is None else exceptions
    all_codes = frozenset().union(*(codes(owner, root) for owner in OWNERS))
    readable = [entry for entry in exceptions if (root / entry['file']).is_file() and entry['literal'] in all_codes]
    scripts = js_facts({entry['file']: (root / entry['file']).read_text() for entry in readable
                        if not entry['file'].endswith('.py')})
    unused = []
    for entry in exceptions:
        if entry not in readable:
            unused.append(entry)
            continue
        path = root / entry['file']
        if path.suffix == '.py':
            found = any(isinstance(n, ast.Constant) and n.value == entry['literal'] for n in ast.walk(ast.parse(path.read_text())))
        else:
            found = any(value == entry['literal'] for _, value in _literals(scripts[entry['file']], frozenset({entry['literal']})))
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
