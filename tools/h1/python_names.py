"""Lexical ownership and bounded import/assignment names for Python syntax."""

import ast
from dataclasses import dataclass, field


STARS = {'pytest': ('skip','xfail','importorskip','mark','param','raises'),
    'unittest': ('skip','skipIf','skipUnless','expectedFailure','SkipTest','TestCase','IsolatedAsyncioTestCase'),
    '_pytest.outcomes': ('skip','Skipped','xfail'),
    'unittest.case': ('TestCase','skip','skipIf','skipUnless','expectedFailure','SkipTest')}
KNOWN_CASES = frozenset({'unittest.TestCase','unittest.case.TestCase','unittest.IsolatedAsyncioTestCase',
    'unittest.async_case.IsolatedAsyncioTestCase'})


@dataclass(eq=False)
class Scope:
    parent: 'Scope | None'
    kind: str
    path: tuple
    declared: set = field(default_factory=set)
    globals: set = field(default_factory=set)
    nonlocals: set = field(default_factory=set)

    def owner(self, value):
        if value in self.globals:
            scope = self
            while scope.parent:
                scope = scope.parent
            return scope
        if value in self.nonlocals:
            scope = self.parent
            while scope and (scope.kind != 'function' or value not in scope.declared):
                scope = scope.parent
            if scope:
                return scope
        if value in self.declared or self.parent is None:
            return self
        scope = self.parent
        if self.kind == 'function':
            while scope and scope.kind == 'class':
                scope = scope.parent
        return (scope or self.parent).owner(value)

    def key(self, value):
        return '.'.join((*self.path, value))


@dataclass(frozen=True)
class Reference:
    """An imported target, a lexical binding, or an unresolved expression."""

    kind: str
    target: str = ''
    owner: Scope | None = None


class Names:
    """Resolve only lexical slots, imports, simple aliases and literal members."""

    def __init__(self, tree):
        self.root = Scope(None, 'module', ())
        self.scopes, self.inner, self.aliases, self.imports = {}, {}, {}, []
        self._visit(tree, self.root)
        for scope, node, local, target in self.imports:
            self.aliases[(scope.owner(local), local)] = target
        for node in ast.walk(tree):
            if isinstance(node, (ast.Assign, ast.AnnAssign)):
                value = node.value
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                if isinstance(value, (ast.Name, ast.Attribute, ast.Subscript)):
                    for target in targets:
                        if isinstance(target, ast.Name):
                            slot = (self.owner(target), target.id)
                            if not isinstance(value, ast.Name) or slot != (self.owner(value), value.id):
                                self.aliases[slot] = value

    def owner(self, node, value=None):
        return self.scopes[id(node)].owner(value if value is not None else node.id)

    def key(self, node, value=None):
        value = value if value is not None else node.id
        return self.owner(node, value).key(value)

    def binding(self, node, seen=None):
        """Return the lexical owner behind a direct same-file object alias."""
        if isinstance(node, (ast.Attribute, ast.Subscript)):
            return self.binding(node.value, seen)
        if isinstance(node, ast.Call) and self.name(node.func) in {'vars','builtins.vars'} and node.args:
            return self.binding(node.args[0], seen)
        if isinstance(node, ast.Name):
            slot = (self.owner(node), node.id)
            seen = set() if seen is None else seen
            value = self.aliases.get(slot)
            if slot not in seen and isinstance(value, ast.AST):
                return self.binding(value, seen | {slot})
            return slot[0].key(node.id)
        return ''

    def reference(self, node, seen=None):
        """Resolve an imported target or lexical binding without evaluating source."""
        if isinstance(node, ast.Name):
            owner = self.owner(node)
            slot = (owner, node.id)
            seen = set() if seen is None else seen
            if slot not in seen:
                value = self.aliases.get(slot)
                if isinstance(value, str):
                    return Reference('import', value)
                if value is not None:
                    return self.reference(value, seen | {slot})
            if owner is self.root and node.id in {'Exception','BaseException'} and node.id not in owner.declared:
                return Reference('import', 'builtins.' + node.id)
            return Reference('binding', owner.key(node.id), owner)
        if isinstance(node, ast.Attribute):
            base = self.reference(node.value, seen)
            if base.kind != 'unknown':
                return Reference(base.kind, base.target + '.' + node.attr, base.owner)
        if isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, (str,int)):
            base = self.reference(node.value, seen)
            if base.kind != 'unknown':
                return Reference(base.kind, base.target + '.' + str(node.slice.value), base.owner)
        return Reference('unknown')

    def name(self, node):
        """Render a resolved target without granting an unresolved expression identity."""
        value = self.reference(node)
        prefix = '@local:' if value.kind == 'binding' and value.owner is not self.root else ''
        return prefix + value.target

    def api_name(self, node):
        """Identify listed test APIs separately from lexical ownership and display names."""
        value = self.reference(node)
        if value.kind == 'import' or value.kind == 'binding' and value.owner is self.root:
            target = value.target
            if target.split('.')[0] in {'pytest','unittest'} or target == '_pytest.outcomes' or target.startswith('_pytest.outcomes.'):
                return target
        return ''

    def expectation_name(self, node):
        """Retain structural expectation spelling without inferring its runtime owner."""
        value = self.name(node)
        if value:
            return value
        if isinstance(node, ast.Attribute):
            return self.expectation_name(node.value) + '.' + node.attr
        if isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Constant):
            return self.expectation_name(node.value) + '.' + str(node.slice.value)
        return ''

    @staticmethod
    def capture_name(node):
        """Return a pattern's binding name without evaluating its subject."""
        if isinstance(node, (ast.MatchAs, ast.MatchStar)):
            return node.name
        if isinstance(node, ast.MatchMapping):
            return node.rest
        return None

    def _directives(self, body, scope):
        def visit(node):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
                return
            if isinstance(node, ast.Global):
                scope.globals.update(node.names)
            if isinstance(node, ast.Nonlocal):
                scope.nonlocals.update(node.names)
            for child in ast.iter_child_nodes(node):
                visit(child)
        for node in body:
            visit(node)

    def _visit(self, node, scope):
        self.scopes[id(node)] = scope
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            if not isinstance(node, ast.Lambda):
                scope.declared.add(node.name)
            kind = 'class' if isinstance(node, ast.ClassDef) else 'function'
            label = node.name if not isinstance(node, ast.Lambda) else '<lambda>'
            inner = Scope(scope, kind, (*scope.path, label)); self.inner[id(node)] = inner
            for child in getattr(node,'type_params',[]):self._visit(child,scope)
            if isinstance(node, ast.ClassDef):
                for child in [*node.bases,*node.keywords,*node.decorator_list]:
                    self._visit(child, scope)
                self._directives(node.body, inner)
                for child in node.body:self._visit(child, inner)
            else:
                args = node.args
                for arg in [*args.posonlyargs,*args.args,*args.kwonlyargs,args.vararg,args.kwarg]:
                    if arg:
                        inner.declared.add(arg.arg); self.scopes[id(arg)] = inner
                        if arg.annotation:self._visit(arg.annotation, scope)
                for child in [*args.defaults,*[v for v in args.kw_defaults if v],*getattr(node,'decorator_list',[])]:
                    self._visit(child, scope)
                if getattr(node,'returns',None):self._visit(node.returns, scope)
                if isinstance(node, ast.Lambda):self._visit(node.body, inner)
                else:
                    self._directives(node.body, inner)
                    for child in node.body:self._visit(child, inner)
            return
        if isinstance(node, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            inner = Scope(scope, 'comprehension', (*scope.path,'<comprehension>'))
            for i, generator in enumerate(node.generators):
                self.scopes[id(generator)] = inner
                self._visit(generator.iter, scope if i == 0 else inner)
                self._visit(generator.target, inner)
                for condition in generator.ifs:self._visit(condition, inner)
            for child in ([node.key,node.value] if isinstance(node, ast.DictComp) else [node.elt]):self._visit(child, inner)
            return
        if isinstance(node, ast.NamedExpr):
            self._visit(node.value, scope)
            outer = scope
            while outer.kind == 'comprehension':outer = outer.parent
            self._visit(node.target, outer)
            return
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for item in node.names:
                if isinstance(node, ast.Import):
                    local = item.asname or item.name.split('.')[0]
                    target = item.name if item.asname else item.name.split('.')[0]
                    pairs = [(local,target)]
                elif item.name == '*' and node.module in STARS and node.level == 0:
                    pairs = [(key,node.module+'.'+key) for key in STARS[node.module]]
                else:pairs = [(item.asname or item.name,'.'*node.level+(node.module or '')+'.'+item.name)]
                for local,target in pairs:
                    scope.declared.add(local);self.imports.append((scope,node,local,target))
            return
        if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            scope.declared.add(node.id)
        if isinstance(node, ast.ExceptHandler) and node.name:
            scope.declared.add(node.name)
        capture = self.capture_name(node)
        if capture:
            scope.declared.add(capture)
        for child in ast.iter_child_nodes(node):self._visit(child, scope)
