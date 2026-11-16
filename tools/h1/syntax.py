"""Position-free executable structure plus separately associated suppression comments."""

import ast
import copy
from collections import Counter, defaultdict, deque
from dataclasses import dataclass
import io
import json
from pathlib import Path
import re
import subprocess
import tokenize

from .common import Invalid, encoded


@dataclass
class Syntax:
    units: list
    bindings: list
    tests: list
    assertions: list
    raises: list
    parameters: list
    suppressions: list
    broad: list


def _dump(node):
    return ast.dump(node, include_attributes=False)


def python_source(raw, path):
    try:
        encoding, _ = tokenize.detect_encoding(io.BytesIO(raw).readline)
        text = raw.decode(encoding).replace('\r\n', '\n').replace('\r', '\n')
        tree = ast.parse(text)
        tokens = list(tokenize.generate_tokens(io.StringIO(text).readline))
    except (SyntaxError, UnicodeError, ValueError, LookupError, tokenize.TokenError, RecursionError, MemoryError):
        raise Invalid(path=path) from None
    aliases = {'Exception': 'builtins.Exception', 'BaseException': 'builtins.BaseException'}
    def name(node):
        if isinstance(node, ast.Name):
            return aliases.get(node.id, node.id)
        if isinstance(node, ast.Attribute):
            return name(node.value) + '.' + node.attr
        return ''
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for item in node.names:
                aliases[item.asname or item.name.split('.')[0]] = item.name if item.asname else item.name.split('.')[0]
        elif isinstance(node, ast.ImportFrom):
            for item in node.names:
                if item.name == '*' and node.module == 'pytest':
                    aliases.update({key: 'pytest.' + key for key in ('skip','xfail','importorskip','mark','param','raises')})
                    continue
                aliases[item.asname or item.name] = (node.module or '') + '.' + item.name
    for _ in range(3):
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                target = name(node.value)
                if target:
                    for item in node.targets:
                        if isinstance(item, ast.Name):
                            aliases[item.id] = target
    unittest_classes = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and any(name(base) == 'unittest.TestCase' or name(base) in unittest_classes for base in node.bases):
            unittest_classes.add(node.name)
    broad_aliases = set()
    def broad_type(node):
        return (name(node) in {'builtins.Exception', 'builtins.BaseException'}
            or isinstance(node, ast.Name) and node.id in broad_aliases
            or isinstance(node, ast.Tuple) and any(broad_type(item) for item in node.elts))
    for _ in range(3):
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and broad_type(node.value):
                broad_aliases.update(item.id for item in node.targets if isinstance(item, ast.Name))
    regions = {}
    scoped_tests = []
    def region(node, scope=()):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            scope = (*scope, node.name)
            if not isinstance(node, ast.ClassDef) and node.name.startswith('test'):
                scoped_tests.append(('.'.join(scope), node.lineno))
        regions[id(node)] = scope
        for child in ast.iter_child_nodes(node):
            region(child, scope)
    region(tree)
    bindings = []
    seen = Counter()
    imported_targets = {}
    api_names = set()
    def is_api(target):
        return target.split('.')[0] in {'pytest', 'unittest'}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            api_names.update(a.asname or a.name.split('.')[0] for a in node.names if is_api(a.name))
        elif isinstance(node, ast.ImportFrom) and is_api(node.module or ''):
            api_names.update(a.asname or a.name for a in node.names)
        elif isinstance(node, ast.Assign) and is_api(name(node.value)):
            api_names.update(target.id for target in node.targets if isinstance(target, ast.Name))
    def qualify(value, scope):
        return '.'.join((*scope, value))
    def bind(value, line, scope, import_target=None):
        qualified = qualify(value, scope)
        if value in api_names and seen[qualified] and (import_target is None or imported_targets.get(qualified) != import_target):
            bindings.append(('!api:' + qualified, line))
        bindings.append((qualified, line))
        seen[qualified] += 1
        imported_targets[qualified] = import_target
    def write(target, line, scope):
        value = name(target.value) if isinstance(target, ast.Subscript) else name(target)
        if not value:
            return
        if value.split('.')[0] not in seen:
            value = qualify(value, scope)
        bindings.append(('!write:' + value, line))
        if is_api(name(target)):
            bindings.append(('!api:' + name(target), line))
    def executed(node, scope=()):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            bind(node.name, node.lineno, scope)
            if isinstance(node, ast.ClassDef):
                for child in node.body:
                    executed(child, (*scope, node.name))
            for decorator in node.decorator_list:
                executed(decorator, scope)
            return
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for item in node.names:
                target = (item.name if item.asname else item.name.split('.')[0]) if isinstance(node, ast.Import) else '.' * node.level + (node.module or '') + '.' + item.name
                bind(item.asname or item.name.split('.')[0], node.lineno, scope, target)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            bind(node.id, node.lineno, scope)
            if node.id == '__test__' and scope:
                bindings.append(('!write:' + qualify(node.id, scope), node.lineno))
            elif node.id == '__test__':
                bindings.append(('!collection:<module>', node.lineno))
        elif isinstance(node, (ast.Attribute, ast.Subscript)) and isinstance(node.ctx, (ast.Store, ast.Del)):
            write(node, node.lineno, scope)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Del):
            write(node, node.lineno, scope)
        elif isinstance(node, ast.Call) and name(node.func) in {'os._exit','sys.exit','exit','quit','builtins.exit','builtins.quit'}:
            bindings.append(('!terminate:' + name(node.func), node.lineno))
        for child in ast.iter_child_nodes(node):
            executed(child, scope)
    executed(tree)
    tests, assertions, raises, parameters, suppressions, broad = scoped_tests, [], [], [], [], []
    for node in ast.walk(tree):
        line = getattr(node, 'lineno', 1)
        if isinstance(node, ast.Assert):
            assertions.append((_dump(node), line))
        if isinstance(node, ast.Call):
            target = name(node.func)
            if target.endswith('.skipTest') and any(part in unittest_classes for part in regions[id(node)]):
                suppressions.append(('unittest.TestCase.skipTest', line))
            if target.endswith(('.raises', '.assertRaises', '.assertRaisesRegex')):
                raises.append((_dump(node), line))
            elif target.rsplit('.', 1)[-1].startswith('assert'):
                assertions.append((_dump(node), line))
            if target.endswith('.parametrize'):
                parameters.append((_dump(node), line))
        if isinstance(node, (ast.Name, ast.Attribute)):
            target = name(node)
            if (target.startswith(('pytest.', 'unittest.')) and target.rsplit('.', 1)[-1] in {
                    'skip', 'skipif', 'xfail', 'importorskip', 'skipIf', 'skipUnless', 'SkipTest', 'expectedFailure'}):
                suppressions.append((target, line))
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Attribute) and name(target).startswith(('pytest.', 'unittest.', 'builtins.')):
                    bindings.append(('!api:' + name(target), line))
        if isinstance(node, ast.ExceptHandler):
            if node.type is None or broad_type(node.type):
                broad.append((_dump(node.type) if node.type is not None else 'bare', line))
    statements = [n for n in ast.walk(tree) if isinstance(n, ast.stmt)]
    for token in tokens:
        if token.type != tokenize.COMMENT or not re.search(r'\b(?:pragma\s*:\s*no\s*cover|type\s*:\s*ignore)\b', token.string):
            continue
        line = token.start[0]
        candidates = [n for n in statements if n.lineno <= line <= n.end_lineno]
        associated = min(candidates, key=lambda n: n.end_lineno - n.lineno) if candidates else next(
            (n for n in sorted(statements, key=lambda n: n.lineno) if n.lineno > line), None)
        identity = '<module>'
        if associated is not None:
            same = sorted((n for n in statements if regions[id(n)] == regions[id(associated)] and _dump(n) == _dump(associated)), key=lambda n:n.lineno)
            identity = repr(regions[id(associated)]) + ':' + _dump(associated) + ':' + str(same.index(associated))
        suppressions.append((token.string + ':' + identity, line))
    units = []
    def collect(body, scope=()):
        for node in body:
            if isinstance(node, ast.ClassDef):
                shell = copy.copy(node)
                shell.body = []
                units.append((repr(scope) + _dump(shell), node.lineno))
                collect(node.body, (*scope, node.name))
                units.append((repr((*scope, node.name)) + '<end>', node.end_lineno))
            else:
                units.append((repr(scope) + _dump(node), node.lineno))
    collect(tree.body)
    return Syntax(units, bindings, tests, assertions, raises, parameters, suppressions, broad)


def javascript_source(raw, path):
    try:
        raw.decode('utf-8')
        result = subprocess.run(['node', str(Path(__file__).with_name('parser.mjs')), Path(path).suffix],
            input=raw, capture_output=True, check=False)
        value = json.loads(result.stdout)
        if result.returncode or 'error' in value:
            raise Invalid(path=path)
        return Syntax(**value)
    except (OSError, ValueError, UnicodeError, RecursionError, MemoryError):
        raise Invalid(path=path) from None


def syntax(raw, path):
    try:
        return python_source(raw, path) if path.endswith('.py') else javascript_source(raw, path)
    except (RecursionError, MemoryError):
        raise Invalid(path=path) from None


def differences(old, new):
    """Return every removed/changed old structure and newly introduced suppression."""
    issues = []
    for field, rule in (('assertions', 'ASSERTION_CHANGE'), ('raises', 'EXCEPTION_GUARD_CHANGE'), ('parameters', 'PARAMETER_CHANGE')):
        remaining = Counter(v for v, _ in getattr(new, field))
        for value, line in getattr(old, field):
            if remaining[value]:
                remaining[value] -= 1
            else:
                issues.append((line, rule))
    for field, rule in (('suppressions', 'SUPPRESSION_ADDED'), ('broad', 'BROAD_EXCEPT_ADDED')):
        previous = Counter(v for v, _ in getattr(old, field))
        for value, line in getattr(new, field):
            if previous[value]:
                previous[value] -= 1
            else:
                issues.append((line, rule))
    # Existing executable units must remain an ordered subsequence. Only added
    # independent definitions/bindings can be accepted without semantic guesses.
    positions = defaultdict(deque)
    for index, (value, _) in enumerate(new.units):
        positions[value].append(index)
    cursor = -1
    for value, line in old.units:
        available = positions[value]
        while available and available[0] <= cursor:
            available.popleft()
        if available:
            cursor = available.popleft()
        elif not value.endswith('<end>'):
            issues.append((line, 'TEST_CHANGE'))
    old_bindings = Counter(v for v, _ in old.bindings)
    new_bindings = Counter(v for v, _ in new.bindings)
    for value, line in new.bindings:
        if value in old_bindings and new_bindings[value] > old_bindings[value]:
            issues.append((line, 'TEST_CHANGE'))
    old_tests = Counter(v for v, _ in old.tests)
    new_tests = Counter(v for v, _ in new.tests)
    for value, line in new.tests:
        if new_tests[value] > max(1, old_tests[value]):
            issues.append((line, 'TEST_CHANGE'))
    # A newly added assignment to an existing name can disable imported assertion
    # APIs even while all original tests remain byte-for-byte present.
    for value, line in new.bindings:
        if (value.startswith('!api:') and new_bindings[value] > old_bindings[value]) or (value in old_bindings and new_bindings[value] > old_bindings[value]):
            issues.append((line, 'TEST_CHANGE'))
        if new_bindings[value] <= old_bindings[value]:
            continue
        target = value.removeprefix('!write:')
        owners = set(old_bindings) | set(new_tests)
        if value == '!collection:<module>' and old.tests:
            issues.append((line, 'TEST_CHANGE'))
        if value.startswith('!terminate:') or value.startswith('!write:') and any('.'.join(target.split('.')[:i]) in owners for i in range(1,len(target.split('.'))+1)):
            issues.append((line, 'TEST_CHANGE'))
    return issues


EMPTY = Syntax([], [], [], [], [], [], [], [])


def canonical_json(value):
    return encoded(value).decode()
