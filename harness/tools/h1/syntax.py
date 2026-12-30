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

from tools.repository import Invalid, encoded

from .python_names import KNOWN_CASES, Names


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
    resolver = Names(tree)
    name = resolver.name
    classes = {resolver.key(node,node.name): {name(base).removeprefix('@local:') for base in node.bases}
        for node in ast.walk(tree) if isinstance(node, ast.ClassDef)}
    unittest_classes = set()
    known_cases = KNOWN_CASES
    previous = None
    while previous != unittest_classes:
        previous = set(unittest_classes)
        unittest_classes.update(key for key,bases in classes.items() if bases & (known_cases | unittest_classes))
    # Same-file mixins contribute methods to these known unittest subclasses.
    pending = list(unittest_classes)
    while pending:
        for base in classes.get(pending.pop(), ()):
            if base in classes and base not in unittest_classes:
                unittest_classes.add(base); pending.append(base)
    broad_aliases = set()
    def broad_type(node):
        return (name(node) in {'builtins.Exception', 'builtins.BaseException'}
            or isinstance(node, ast.Name) and resolver.key(node) in broad_aliases
            or isinstance(node, ast.Tuple) and any(broad_type(item) for item in node.elts))
    for _ in range(3):
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and broad_type(node.value):
                broad_aliases.update(resolver.key(item) for item in node.targets if isinstance(item, ast.Name))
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
    api_first = {}
    def is_api(target):
        return target.split('.')[0] in {'pytest', 'unittest'} or target == '_pytest.outcomes' or target.startswith('_pytest.outcomes.')
    imports = defaultdict(list)
    for owner, node, local, target in resolver.imports:
        imports[id(node)].append((local,target))
        if is_api(target):
            key = owner.owner(local).key(local)
            api_names.add(key)
            at = (node.lineno,node.col_offset)
            api_first[key] = min(api_first.get(key,at),at)
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and resolver.api_name(node.value):
            for target in node.targets:
                if isinstance(target,ast.Name):
                    key = resolver.key(target); at = (target.lineno,target.col_offset)
                    api_names.add(key); api_first[key] = min(api_first.get(key,at),at)
    def qualify(value, scope):
        return '.'.join((*scope, value))
    def bind(value, line, scope, import_target=None):
        qualified = qualify(value, scope)
        if qualified in api_names and seen[qualified] and (import_target is None or imported_targets.get(qualified) != import_target):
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
        if resolver.api_name(target):
            bindings.append(('!api:' + name(target), line))
    def object_node(node):
        if isinstance(node, ast.Attribute) and node.attr == '__dict__':
            return object_node(node.value)
        if isinstance(node, ast.Call) and name(node.func) in {'vars','builtins.vars'} and len(node.args) == 1:
            return object_node(node.args[0])
        return node
    def mutation(owner, member, line):
        value = name(object_node(owner))
        if not value:
            return
        if resolver.api_name(object_node(owner)):
            bindings.append(('!api:' + value + '.' + str(member), line))
        else:
            root = resolver.binding(owner)
            if root:
                bindings.append(('!owner:' + root + '|' + value + '.' + str(member), line))
    def headers(node):
        values = [*getattr(node,'decorator_list',[]),*getattr(node,'type_params',[])]
        if isinstance(node, ast.ClassDef):
            values.extend([*node.bases,*node.keywords])
        else:
            args = node.args
            values.extend([*args.defaults,*[v for v in args.kw_defaults if v]])
            values.extend(arg.annotation for arg in [*args.posonlyargs,*args.args,*args.kwonlyargs,args.vararg,args.kwarg] if arg and arg.annotation)
            if getattr(node,'returns',None):values.append(node.returns)
        return values
    visited_lambdas = set()
    def executed(node, scope=()):
        if isinstance(node, ast.Lambda):
            visited_lambdas.add(id(node))
            for header in headers(node):executed(header,scope)
            return
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            bind(node.name, node.lineno, scope)
            for header in headers(node):executed(header,scope)
            if isinstance(node, ast.ClassDef):
                for child in node.body:executed(child,(*scope,node.name))
            return
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for local,target in imports[id(node)]:
                bind(local, node.lineno, resolver.owner(node,local).path, target)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            owner = resolver.owner(node)
            if owner.kind == 'comprehension':
                return
            bind(node.id, node.lineno, owner.path)
            if node.id == '__test__' and scope:
                bindings.append(('!write:' + qualify(node.id, scope), node.lineno))
            elif node.id == '__test__':
                bindings.append(('!collection:<module>', node.lineno))
        elif resolver.capture_name(node):
            value = resolver.capture_name(node)
            bind(value, node.lineno, resolver.owner(node,value).path)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Del):
            write(node, node.lineno, scope)
        elif isinstance(node, ast.Call) and name(node.func) in {'os._exit','sys.exit','exit','quit','builtins.exit','builtins.quit',
                *('os.'+suffix for suffix in ('execl','execle','execlp','execlpe','execv','execve','execvp','execvpe'))}:
            bindings.append(('!terminate:' + name(node.func), node.lineno))
        elif isinstance(node, ast.Raise) and name(node.exc.func if isinstance(node.exc,ast.Call) else node.exc) in {'SystemExit','builtins.SystemExit'}:
            bindings.append(('!terminate:raise:SystemExit',node.lineno))
        for child in ast.iter_child_nodes(node):
            executed(child, scope)
    executed(tree)
    for node in ast.walk(tree):
        if isinstance(node,ast.Lambda) and id(node) not in visited_lambdas:
            executed(node,resolver.scopes[id(node)].path)
        if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)) and resolver.scopes[id(node)].kind == 'function':
            if isinstance(node,ast.ClassDef):executed(node,resolver.scopes[id(node)].path)
            else:
                for header in headers(node):executed(header,resolver.scopes[id(node)].path)
    local_imports = {}
    for owner,node,local,target in resolver.imports:
        key = owner.owner(local).key(local)
        if key in api_names and key in local_imports and local_imports[key] != target:
            bindings.append(('!api:' + key,node.lineno))
        local_imports[key] = target
    tests, assertions, raises, parameters, suppressions, broad = scoped_tests, [], [], [], [], []
    for node in ast.walk(tree):
        line = getattr(node, 'lineno', 1)
        if isinstance(node, ast.Assert):
            assertions.append((_dump(node), line))
        if isinstance(node, ast.Call):
            target = name(node.func)
            if target.endswith('.skipTest') and any('.'.join(regions[id(node)][:i]) in unittest_classes for i in range(1,len(regions[id(node)])+1)):
                suppressions.append(('unittest.TestCase.skipTest', line))
            expectation = resolver.expectation_name(node.func)
            if expectation.endswith(('.raises', '.assertRaises', '.assertRaisesRegex')):
                raises.append((_dump(node), line))
            elif expectation.rsplit('.', 1)[-1].startswith('assert'):
                assertions.append((_dump(node), line))
            if target.endswith('.parametrize'):
                parameters.append((_dump(node), line))
        if isinstance(node, (ast.Name, ast.Attribute, ast.Subscript)):
            target = name(node)
            if (target.startswith(('pytest.', 'unittest.')) and target.rsplit('.', 1)[-1] in {
                    'skip', 'skipif', 'xfail', 'importorskip', 'skipIf', 'skipUnless', 'SkipTest', 'expectedFailure'}):
                suppressions.append((target, line))
            if target in {'_pytest.outcomes.skip','_pytest.outcomes.Skipped','_pytest.outcomes.xfail'}:
                suppressions.append((target, line))
        if isinstance(node, (ast.Attribute, ast.Subscript)) and isinstance(node.ctx, (ast.Store, ast.Del)):
            if isinstance(node, ast.Attribute):
                mutation(node.value, node.attr, line)
            elif isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, (str,int)):
                if name(node.value) == 'sys.modules' and isinstance(node.slice.value,str) and is_api(node.slice.value):
                    bindings.append(('!api:sys.modules.' + node.slice.value,line))
                else:mutation(node.value,node.slice.value,line)
        if isinstance(node, ast.Call):
            target = name(node.func)
            if target in {'setattr','delattr','builtins.setattr','builtins.delattr'} and len(node.args) >= 2 and isinstance(node.args[1],ast.Constant) and isinstance(node.args[1].value,(str,int)):
                mutation(node.args[0],node.args[1].value,line)
            if target == 'importlib.reload' and node.args and resolver.api_name(node.args[0]):
                bindings.append(('!api:reload:' + name(node.args[0]),line))
        capture = resolver.capture_name(node)
        if capture or isinstance(node, ast.Name) and isinstance(node.ctx,(ast.Store,ast.Del)):
            identifier = capture or node.id
            lexical = resolver.scopes[id(node)]
            destination = resolver.owner(node,identifier)
            if lexical.kind == 'function' and destination is not lexical:
                bindings.append((destination.key(identifier),line))
                if isinstance(getattr(node,'ctx',None),ast.Del):bindings.append(('!owner:'+destination.key(identifier)+'|delete',line))
                if identifier == '__test__' and destination.kind == 'module':bindings.append(('!collection:<module>',line))
            key = resolver.key(node,identifier)
            if key in api_first and (node.lineno,node.col_offset) > api_first[key]:
                bindings.append(('!api:' + key,line))
        if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):
            key = resolver.key(node,node.name)
            if key in api_first and (node.lineno,node.col_offset) > api_first[key]:
                bindings.append(('!api:' + key,line))
        if isinstance(node, ast.ExceptHandler):
            if node.type is None or broad_type(node.type):
                broad.append((_dump(node.type) if node.type is not None else 'bare', line))
    statements = [n for n in ast.walk(tree) if isinstance(n, ast.stmt)]
    for token in tokens:
        if token.type != tokenize.COMMENT or not re.search(r'(?<![A-Za-z0-9_])(?:pragma\s*:\s*no\s*cover|type\s*:\s*ignore)(?![A-Za-z0-9_])', token.string):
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
    baseline_owners = {v for v in old_bindings if not v.startswith('!')}
    baseline_owners.update(v.removeprefix('!owner:').split('|',1)[0] for v in old_bindings if v.startswith('!owner:'))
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
        if value.startswith('!owner:') and value.removeprefix('!owner:').split('|',1)[0] in baseline_owners | set(new_tests):
            issues.append((line,'TEST_CHANGE'))
        if value.startswith('!terminate:') or value.startswith('!write:') and any('.'.join(target.split('.')[:i]) in owners for i in range(1,len(target.split('.'))+1)):
            issues.append((line, 'TEST_CHANGE'))
    return issues


EMPTY = Syntax([], [], [], [], [], [], [], [])


def canonical_json(value):
    return encoded(value).decode()
