"""Check that the code spans of checked documents name items that exist in the repository.

The check reads the Git listing, the checked documents and the resolution corpus. It opens no
network or database connection, starts no process other than ``git ls-files``, imports and runs no
repository module and writes no file. ``run(root)`` returns the output lines and the exit code;
``main()`` prints them for the repository that contains this file. ``docs/development.md``
describes the rules.
"""

from __future__ import annotations

import argparse
import ast
import bisect
from collections import defaultdict
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tomllib
from urllib.parse import unquote

MAX_DOCUMENT = 8 * 1024 * 1024
MAX_CORPUS_FILE = 8 * 1024 * 1024
MAX_ALLOWLIST = 1024 * 1024
MAX_REASON = 500
ALLOWLIST = 'tools/docs_freshness_allowlist.toml'
KINDS = ('path', 'command', 'option', 'module', 'symbol', 'parameter', 'name', 'table')
CATEGORIES = ('runtime_path', 'history', 'external_name', 'example', 'planned')
ENTRY_KEYS = frozenset({'document', 'kind', 'item', 'category', 'reason'})
FIXED_NAMES = frozenset({'None', 'True', 'False', 'null', 'true', 'false', 'undefined', 'NaN'})
SHELL_LANGUAGES = frozenset({'bash', 'sh', 'shell', 'zsh', 'console'})
PATH_EXTENSIONS = ('.py', '.mjs', '.js', '.json', '.toml', '.sql', '.md', '.yml', '.yaml', '.txt', '.html',
                   '.css', '.cfg', '.lock', '.sh')
GIT_LOCATION_VARIABLES = ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_COMMON_DIR', 'GIT_OBJECT_DIRECTORY',
                          'GIT_NAMESPACE')
HTTP_METHODS = ('GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'HEAD', 'OPTIONS')
ZERO_ARITY_ACTIONS = frozenset({'store_true', 'store_false', 'store_const', 'append_const', 'count', 'help',
                                'version'})
NOT_GIT = 'Docs freshness needs a Git work tree.'
PASSED = 'Documentation freshness passed.'

LINE_END = re.compile(r'\r\n|\r|\n')
CONTINUATION_PREFIX = re.compile(r'^[ \t]*(?:>[ \t]*)*')
FENCE = re.compile(r'(`{3,}|~{3,})(.*)')
HEADING = re.compile(r'#{1,6}(?:[ \t]|$)')
LIST_ITEM = re.compile(r'(?:[-+*]|\d{1,9}[.)])(?:[ \t]|$)')
HEX_ONLY = re.compile(r'[0-9A-Fa-f]{7,}')
ASSIGNMENT_WORD = re.compile(r'[A-Za-z_][A-Za-z0-9_]*=')
IDENT = r'[A-Za-z_][A-Za-z0-9_]*'
IDENT_RE = re.compile(IDENT)
NAME_SPAN = re.compile(rf'({IDENT})(?:\(\))?')
KEY_VALUE_SPAN = re.compile(rf'({IDENT})(?:=|: ?)(["\']?)({IDENT})\2')
DOTTED_CALL = re.compile(rf'({IDENT}(?:\.{IDENT})+)(\(.*\))?', re.S)
SLASH_SYMBOL = re.compile(rf'({IDENT}(?:\.{IDENT})+)((?:/{IDENT})+)(\(.*\))?', re.S)
SYMBOL_SPAN = re.compile(rf'({IDENT}(?:\.{IDENT})+)((?:/{IDENT})*)(\(.*\))?', re.S)
CALL_SPAN = re.compile(rf'({IDENT})(\(.+\))', re.S)
LOWER_SNAKE = re.compile(r'[a-z][a-z0-9_]*')
PLACEHOLDER_WORD = re.compile(r'[A-Z][A-Z0-9_]*|<[^<>]*>|\{[^{}]*\}|\.\.\.')
PLACEHOLDER_SEGMENT = re.compile(r'<[^<>/]*>|\{[^{}/]*\}')
PATH_PATTERN_PART = re.compile(r'<[^<>/]*>|\{[^{}/]*\}|\*')
TOKEN = re.compile(r'\w+')
OPTION_TOKEN = re.compile(r'(?<![\w-])(--[\w-]+)')
CREATE_TABLE = re.compile(r'CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?(\w+)\s*\(', re.I)
ADD_COLUMN = re.compile(r'ALTER\s+TABLE\s+(?:IF\s+EXISTS\s+)?(?:ONLY\s+)?(\w+)\s+((?:[^;]|\n)*?);', re.I)
COLUMN_IN_ALTER = re.compile(r'ADD\s+COLUMN\s+(?:IF\s+NOT\s+EXISTS\s+)?(\w+)', re.I)
TABLE_CONSTRAINT_WORDS = frozenset({'constraint', 'primary', 'unique', 'check', 'foreign', 'exclude', 'like'})
LINK_TARGET = re.compile(r'\]\(([^)]+)\)')
URL_SCHEME = re.compile(r'[a-zA-Z][\w+.-]*:')
SHELL_OPERATORS = ('<<<', '<<-', '&>>', '&&', '||', '>>', '<<', '>&', '<&', '&>', '>|', '<>', '|', '&', ';', '<', '>')
COMMAND_SEPARATORS = frozenset({'|', '||', '&&', ';', '&'})
HERE_DOCUMENTS = frozenset({'<<', '<<-'})
ER_ENTITY = re.compile(r'^\s*([A-Za-z_][\w-]*)\s*\{')
ER_RELATION = re.compile(r'^\s*([A-Za-z_][\w-]*)\s+[|}{o.\-]+\s+([A-Za-z_][\w-]*)\s*:')


class Refusal(Exception):
    """A condition that gives exactly one output line and exit 1."""


def encode(text: str) -> str:
    """Return the JSON string encoding of text with every nonprintable character as ``\\uXXXX``."""
    out = []
    for char in json.dumps(text, ensure_ascii=False):
        if char.isprintable():
            out.append(char)
            continue
        code = ord(char)
        if code > 0xFFFF:
            code -= 0x10000
            out.append(f'\\u{0xD800 + (code >> 10):04x}\\u{0xDC00 + (code & 0x3FF):04x}')
        else:
            out.append(f'\\u{code:04x}')
    return ''.join(out)


def display_path(path: str) -> str:
    """Return a document path as written, or its JSON encoding when it has a nonprintable character."""
    return path if all(char.isprintable() for char in path) else encode(path)


def _path_key(path: str) -> bytes:
    return path.encode('utf-8', 'surrogateescape')


# Repository listing -------------------------------------------------------------------------------

def _git_paths(root: Path, *options: str) -> list[str]:
    environment = {key: value for key, value in os.environ.items() if key not in GIT_LOCATION_VARIABLES}
    try:
        result = subprocess.run(['git', 'ls-files', '-z', *options], cwd=root, env=environment,
                                capture_output=True, check=False)
    except OSError:
        raise Refusal(NOT_GIT) from None
    if result.returncode:
        raise Refusal(NOT_GIT)
    return [path.decode('utf-8', 'surrogateescape') for path in result.stdout.split(b'\0') if path]


@dataclass
class Listing:
    """The Git index paths, the existing untracked nonignored paths and their directory prefixes."""

    tracked: list[str]
    others: list[str]
    files: frozenset[str] = field(init=False)
    directories: frozenset[str] = field(init=False)
    basenames: frozenset[str] = field(init=False)

    def __post_init__(self):
        self.files = frozenset(self.tracked) | frozenset(self.others)
        directories = {''}
        for path in self.files:
            parts = path.split('/')
            for end in range(1, len(parts)):
                directories.add('/'.join(parts[:end]))
        self.directories = frozenset(directories)
        self.basenames = frozenset(path.rsplit('/', 1)[-1] for path in self.files)
        self._sorted_files = sorted(self.files)
        self._sorted_directories = sorted(self.directories)

    def candidates(self, directory: bool) -> list[str]:
        """Return the listed directories, or the listed files and directories."""
        return self._sorted_directories if directory else self._sorted_files + self._sorted_directories


def read_listing(root: Path) -> Listing:
    """Read the listing of ``root``; refuse when it is not a Git work tree root."""
    if not os.path.lexists(root / '.git'):
        raise Refusal(NOT_GIT)
    return Listing(_git_paths(root, '--cached'), _git_paths(root, '--others', '--exclude-standard'))


def _read_regular(path: Path, limit: int) -> tuple[str, bytes | None]:
    """Return ('ok', data), ('absent'|'special'|'large'|'unreadable', None) without following symlinks."""
    try:
        info = os.lstat(path)
    except OSError:
        return 'absent', None
    if not stat.S_ISREG(info.st_mode):
        return 'special', None
    if info.st_size > limit:
        return 'large', None
    try:
        with open(path, 'rb') as handle:
            data = handle.read(limit + 1)
    except OSError:
        return 'unreadable', None
    if len(data) > limit:
        return 'large', None
    return 'ok', data


def checked_documents(listing: Listing) -> list[str]:
    """Return the tracked checked documents in byte order."""
    documents = []
    for path in listing.tracked:
        if not path.endswith('.md') or path.startswith('assets/'):
            continue
        name = path.rsplit('/', 1)[-1]
        if (path.startswith(('docs/', 'harness/docs/')) or path in ('README.md', 'GLOSSARY.md') or name == 'AGENTS.md'
                or (path.startswith('examples/') and name == 'README.md')):
            documents.append(path)
    return sorted(set(documents), key=_path_key)


# Allowlist ------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Entry:
    document: str
    kind: str
    item: str


def read_allowlist(root: Path) -> list[Entry]:
    """Return the validated allowlist entries; raise Refusal with the single invalid line."""
    path = root / ALLOWLIST
    if not os.path.lexists(path):
        return []

    def invalid(detail: str):
        return Refusal(f'Invalid docs freshness allowlist: {detail}')

    state, data = _read_regular(path, MAX_ALLOWLIST)
    if state == 'large':
        raise invalid('larger than 1 MiB')
    if state != 'ok' or data is None:
        raise invalid('not a readable regular file')
    if data.startswith(b'\xef\xbb\xbf'):
        raise invalid('byte order mark')
    try:
        text = data.decode('utf-8')
    except UnicodeDecodeError:
        raise invalid('not UTF-8') from None
    try:
        document = tomllib.loads(text)
    except (tomllib.TOMLDecodeError, ValueError, RecursionError, MemoryError):
        raise invalid('not valid TOML') from None
    unknown = set(document) - {'allow'}
    if unknown:
        raise invalid(f'unknown top-level key {encode(sorted(unknown)[0])}')
    tables = document.get('allow', [])
    if not isinstance(tables, list):
        raise invalid('allow is not an array of tables')
    entries, seen = [], set()
    for number, table in enumerate(tables, 1):
        if not isinstance(table, dict):
            raise invalid(f'entry {number} is not a table')
        extra, missing = set(table) - ENTRY_KEYS, ENTRY_KEYS - set(table)
        if extra:
            raise invalid(f'entry {number} has unknown key {encode(sorted(extra)[0])}')
        if missing:
            raise invalid(f'entry {number} has no key {sorted(missing)[0]}')
        for key in sorted(ENTRY_KEYS):
            if not isinstance(table[key], str):
                raise invalid(f'entry {number} key {key} is not a string')
        if table['kind'] not in KINDS:
            raise invalid(f'entry {number} has unknown kind {encode(table["kind"])}')
        if table['category'] not in CATEGORIES:
            raise invalid(f'entry {number} has unknown category {encode(table["category"])}')
        reason = table['reason']
        if not 1 <= len(reason) <= MAX_REASON or not reason.strip() or not any(char.isalnum() for char in reason):
            raise invalid(f'entry {number} has an invalid reason')
        entry = Entry(table['document'], table['kind'], table['item'])
        if entry in seen:
            raise invalid(f'entry {number} repeats document, kind and item')
        seen.add(entry)
        entries.append(entry)
    return entries


# Resolution corpus ----------------------------------------------------------------------------------

def _in_corpus(path: str, include_tests: bool) -> bool:
    # The allowlist is not corpus: its items would otherwise resolve their own entries.
    if path.endswith('.md') or path == ALLOWLIST:
        return False
    if (path.startswith(('src/', 'tools/', 'harness/tools/', 'examples/', '.github/workflows/'))
            or path in ('pyproject.toml', 'compose.yaml')):
        return True
    if path.startswith(('tests/', 'harness/tests/')):
        return include_tests or (path.endswith('.py') and not path.rsplit('/', 1)[-1].startswith('test_'))
    return False


@dataclass
class ClassInfo:
    name: str
    members: set[str]
    bases: list[str]
    init: tuple[frozenset[str], bool] | None
    dataclass: bool
    fields: set[str]


@dataclass
class ParserInfo:
    """Static argparse facts of one Python file."""

    has_add_argument: bool = False
    options: dict[str, bool] = field(default_factory=dict)  # option -> takes a value
    short_options: dict[str, bool] = field(default_factory=dict)
    subcommands: set[str] = field(default_factory=set)  # literal add_parser names
    choices: set[str] = field(default_factory=set)  # first positional choices of top-level parsers without subparsers
    imports: set[str] = field(default_factory=set)  # absolute module names


def _literal_strings(node) -> list[str] | None:
    if not isinstance(node, (ast.Tuple, ast.List)):
        return None
    values = [e.value for e in node.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)]
    return values if len(values) == len(node.elts) else None


def _action(call: ast.Call):
    for keyword in call.keywords:
        if keyword.arg == 'action':
            value = keyword.value
            if isinstance(value, ast.Constant) and isinstance(value.value, str):
                return value.value
            if isinstance(value, ast.Attribute) and value.attr == 'BooleanOptionalAction':
                return 'boolean'
            if isinstance(value, ast.Name) and value.id == 'BooleanOptionalAction':
                return 'boolean'
            return 'other'
    return None


def _made_by_add_parser(node) -> bool:
    """Return whether an expression is an ``add_parser`` call, directly or through a named expression."""
    if isinstance(node, ast.NamedExpr):
        node = node.value
    return isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == 'add_parser'


def _module_name(path: str) -> str | None:
    if not path.endswith('.py'):
        return None
    if path.startswith('src/'):
        parts = path[4:-3].split('/')
    elif path.startswith(('tools/', 'harness/tools/')):
        parts = path[:-3].split('/')
    else:
        return None
    if parts[-1] == '__init__':
        parts = parts[:-1]
    if not parts or not all(IDENT_RE.fullmatch(part) for part in parts):
        return None
    return '.'.join(parts)


class _FileVisitor(ast.NodeVisitor):
    """Collect definitions, module bindings and argparse facts of one parsed file.

    A parser is identified by its scope (the nearest enclosing function, or the module) and its spelling
    (constraint 46). Its first positional choices and its ``add_subparsers`` call belong to it alone.
    """

    def __init__(self, module: str | None, package: bool, path: str):
        self.module, self.package, self.path = module, package, path
        self.classes: list[ClassInfo] = []
        self.functions: list[tuple[str, frozenset[str], bool]] = []
        self.parser = ParserInfo()
        self.loops: list[tuple[str, list[str]]] = []
        self.scopes: list[ast.AST | None] = [None]  # None is the module scope
        self.receivers_with_subparsers: set[tuple[ast.AST | None, str]] = set()
        self.sub_parsers: set[tuple[ast.AST | None, str]] = set()  # parsers made by add_parser
        self.first_positional: dict[tuple[ast.AST | None, str], list[str] | None] = {}

    def _parser_key(self, receiver) -> tuple[ast.AST | None, str]:
        return self.scopes[-1], ast.unparse(receiver)

    # definitions
    def visit_ClassDef(self, node: ast.ClassDef):
        members, fields = set(), set()
        init = None
        for statement in node.body:
            if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                members.add(statement.name)
                if statement.name == '__init__' and isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    init = _parameters(statement.args)
            elif isinstance(statement, ast.Assign):
                for target in statement.targets:
                    members.update(_target_names(target))
            elif isinstance(statement, (ast.AnnAssign, ast.AugAssign)):
                members.update(_target_names(statement.target))
                if isinstance(statement, ast.AnnAssign) and isinstance(statement.target, ast.Name):
                    fields.add(statement.target.id)
        for child in ast.walk(node):
            if isinstance(child, ast.Attribute) and isinstance(child.ctx, ast.Store) \
                    and isinstance(child.value, ast.Name) and child.value.id == 'self':
                members.add(child.attr)
        bases = []
        for base in node.bases:
            if isinstance(base, ast.Name):
                bases.append(base.id)
            elif isinstance(base, ast.Attribute):
                bases.append(base.attr)
        dataclass = any(_decorator_name(decorator) == 'dataclass' for decorator in node.decorator_list)
        self.classes.append(ClassInfo(node.name, members, bases, init, dataclass, fields))
        self.generic_visit(node)

    def visit_FunctionDef(self, node):
        params, kwargs = _parameters(node.args)
        self.functions.append((node.name, params, kwargs))
        self.scopes.append(node)
        self.generic_visit(node)
        self.scopes.pop()

    visit_AsyncFunctionDef = visit_FunctionDef

    # imports
    def visit_Import(self, node: ast.Import):
        for alias in node.names:
            parts = alias.name.split('.')
            for end in range(1, len(parts) + 1):
                self.parser.imports.add('.'.join(parts[:end]))

    def visit_ImportFrom(self, node: ast.ImportFrom):
        if node.level:
            if self.module is None:
                return
            base = self.module.split('.') if self.package else self.module.split('.')[:-1]
            if node.level > 1:
                base = base[:len(base) - (node.level - 1)] if len(base) >= node.level - 1 else []
            parts = base + (node.module.split('.') if node.module else [])
        else:
            parts = node.module.split('.') if node.module else []
        if not parts:
            return
        for end in range(1, len(parts) + 1):
            self.parser.imports.add('.'.join(parts[:end]))
        for alias in node.names:
            if alias.name != '*':
                self.parser.imports.add('.'.join(parts + [alias.name]))

    # argparse
    def visit_Assign(self, node: ast.Assign):
        if _made_by_add_parser(node.value):
            self.sub_parsers.update(self._parser_key(target) for target in node.targets)
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign):
        if node.value is not None and _made_by_add_parser(node.value):
            self.sub_parsers.add(self._parser_key(node.target))
        self.generic_visit(node)

    def visit_NamedExpr(self, node: ast.NamedExpr):
        if _made_by_add_parser(node.value):
            self.sub_parsers.add(self._parser_key(node.target))
        self.generic_visit(node)

    def visit_For(self, node: ast.For):
        bindings = _loop_bindings(node.target, node.iter)
        self.loops.extend(bindings)
        self.generic_visit(node)
        del self.loops[len(self.loops) - len(bindings):]

    def _loop_values(self, node) -> list[str] | None:
        if isinstance(node, ast.Name):
            for name, strings in reversed(self.loops):
                if name == node.id:
                    return strings
        return None

    def _built_options(self, node) -> list[str]:
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add) and isinstance(node.left, ast.Constant) \
                and node.left.value == '--':
            values = self._loop_values(node.right)
            return ['--' + value for value in values] if values else []
        if isinstance(node, ast.JoinedStr) and len(node.values) == 2 and isinstance(node.values[0], ast.Constant) \
                and node.values[0].value == '--' and isinstance(node.values[1], ast.FormattedValue):
            values = self._loop_values(node.values[1].value)
            return ['--' + value for value in values] if values else []
        return []

    def visit_Call(self, node: ast.Call):
        function = node.func
        if isinstance(function, ast.Attribute):
            receiver = self._parser_key(function.value)
            if function.attr == 'add_argument':
                if _made_by_add_parser(function.value):
                    self.sub_parsers.add(receiver)
                self._add_argument(node, receiver)
            elif function.attr == 'add_parser':
                if node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                    self.parser.subcommands.add(node.args[0].value)
                elif node.args:
                    self.parser.subcommands.update(self._loop_values(node.args[0]) or [])
            elif function.attr == 'add_subparsers':
                self.receivers_with_subparsers.add(receiver)
        self.generic_visit(node)

    def _add_argument(self, node: ast.Call, receiver: tuple[ast.AST | None, str]):
        self.parser.has_add_argument = True
        action = _action(node)
        zero = action in ZERO_ARITY_ACTIONS or action == 'boolean'
        names = []
        for argument in node.args:
            if isinstance(argument, ast.Constant) and isinstance(argument.value, str):
                names.append(argument.value)
            else:
                names.extend(self._built_options(argument))
        positional = names and not names[0].startswith('-')
        if positional and receiver not in self.first_positional:
            choices = None
            for keyword in node.keywords:
                if keyword.arg == 'choices':
                    choices = _literal_strings(keyword.value)
            self.first_positional[receiver] = choices
        for name in names:
            if name.startswith('--') and len(name) > 2:
                options = [name] + (['--no-' + name[2:]] if action == 'boolean' else [])
                for option in options:
                    self.parser.options[option] = self.parser.options.get(option, False) or not zero
            elif name.startswith('-') and len(name) > 1:
                self.parser.short_options[name] = self.parser.short_options.get(name, False) or not zero

    def finish(self):
        """Add the first positional choices of each top-level parser that has no subparsers.

        A parser made by ``add_parser`` gives its choices only after the command path to it, so its choices
        never join the words accepted at the start of the command.
        """
        for receiver, choices in self.first_positional.items():
            if choices and receiver not in self.receivers_with_subparsers and receiver not in self.sub_parsers:
                self.parser.choices.update(choices)


def _loop_bindings(target, iterable) -> list[tuple[str, list[str]]]:
    """Return (loop variable, strings) for a for statement over a literal tuple or list of strings.

    A tuple target over a literal sequence of equally long literal sequences binds each variable to the
    strings at its position.
    """
    strings = _literal_strings(iterable)
    if isinstance(target, ast.Name):
        return [(target.id, strings)] if strings is not None else []
    if not isinstance(target, (ast.Tuple, ast.List)) or not isinstance(iterable, (ast.Tuple, ast.List)):
        return []
    rows = []
    for element in iterable.elts:
        if not isinstance(element, (ast.Tuple, ast.List)) or len(element.elts) != len(target.elts):
            return []
        rows.append(element.elts)
    bindings = []
    for position, variable in enumerate(target.elts):
        values = [row[position] for row in rows]
        texts = [v.value for v in values if isinstance(v, ast.Constant) and isinstance(v.value, str)]
        if isinstance(variable, ast.Name) and len(texts) == len(values):
            bindings.append((variable.id, texts))
    return bindings


def _decorator_name(node) -> str | None:
    if isinstance(node, ast.Call):
        node = node.func
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return None


def _parameters(arguments: ast.arguments) -> tuple[frozenset[str], bool]:
    names = [a.arg for a in (*arguments.posonlyargs, *arguments.args, *arguments.kwonlyargs)]
    return frozenset(names), arguments.kwarg is not None


def _target_names(target) -> set[str]:
    if isinstance(target, ast.Name):
        return {target.id}
    if isinstance(target, (ast.Tuple, ast.List)):
        names = set()
        for element in target.elts:
            names.update(_target_names(element))
        return names
    if isinstance(target, ast.Starred):
        return _target_names(target.value)
    return set()


def _is_schema_file(path: str) -> bool:
    """Return whether a corpus path is a schema file: its basename is exactly ``schema.sql``."""
    return path == 'schema.sql' or path.endswith('/schema.sql')


def _module_statements(tree: ast.Module):
    """Yield the module-level statements: the module body and the bodies of its if, try, with and for blocks.

    Function and class bodies are not module level and are not entered.
    """
    pending = list(tree.body)
    while pending:
        statement = pending.pop()
        yield statement
        if isinstance(statement, (ast.For, ast.AsyncFor, ast.If)):
            pending.extend(statement.body + statement.orelse)
        elif isinstance(statement, (ast.Try, ast.TryStar)):
            pending.extend(statement.body + statement.orelse + statement.finalbody)
            for handler in statement.handlers:
                pending.extend(handler.body)
        elif isinstance(statement, (ast.With, ast.AsyncWith)):
            pending.extend(statement.body)


def _module_bindings(tree: ast.Module) -> set[str]:
    names: set[str] = set()
    for statement in _module_statements(tree):
        if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(statement.name)
        elif isinstance(statement, ast.Assign):
            for target in statement.targets:
                names.update(_target_names(target))
        elif isinstance(statement, (ast.AnnAssign, ast.AugAssign, ast.For, ast.AsyncFor)):
            names.update(_target_names(statement.target))
        elif isinstance(statement, ast.Import):
            for alias in statement.names:
                names.add(alias.asname or alias.name.split('.')[0])
        elif isinstance(statement, ast.ImportFrom):
            for alias in statement.names:
                if alias.name != '*':
                    names.add(alias.asname or alias.name)
    return names


def _module_functions(tree: ast.Module) -> set[str]:
    """Return the names of the module-level ``def`` and ``async def`` statements, as a console-script target needs."""
    return {statement.name for statement in _module_statements(tree)
            if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef))}


class Corpus:
    """Lazy facts of the resolution corpus of one repository."""

    def __init__(self, root: Path, listing: Listing):
        self.root, self.listing = root, listing
        self._texts: dict[str, str | None] = {}
        self._tokens: dict[bool, frozenset[str]] = {}
        self._option_tokens: dict[bool, frozenset[str]] = {}
        self._parsed = None
        self._entry_parsers: dict[str, ParserInfo | None] = {}

    def text(self, path: str) -> str | None:
        if path not in self._texts:
            state, data = _read_regular(self.root / path, MAX_CORPUS_FILE)
            text = None
            if state == 'ok' and data is not None:
                try:
                    text = data.decode('utf-8')
                except UnicodeDecodeError:
                    text = None
            self._texts[path] = text
        return self._texts[path]

    def paths(self, include_tests: bool) -> list[str]:
        return sorted(path for path in self.listing.files if _in_corpus(path, include_tests))

    def tokens(self, include_tests: bool) -> frozenset[str]:
        if include_tests not in self._tokens:
            tokens: set[str] = set()
            for path in self.paths(include_tests):
                text = self.text(path)
                if text is not None:
                    tokens.update(TOKEN.findall(text))
            self._tokens[include_tests] = frozenset(tokens)
        return self._tokens[include_tests]

    def option_tokens(self, include_tests: bool) -> frozenset[str]:
        """Return the whole option tokens of the source text of one corpus context, as ``tokens`` does."""
        if include_tests not in self._option_tokens:
            found: set[str] = set()
            for path in self.paths(include_tests):
                text = self.text(path)
                if text is not None:
                    found.update(OPTION_TOKEN.findall(text))
            self._option_tokens[include_tests] = frozenset(found)
        return self._option_tokens[include_tests]

    # Python facts
    def _parse(self):
        if self._parsed is not None:
            return self._parsed
        classes: dict[str, list[ClassInfo]] = defaultdict(list)
        functions: dict[str, list[tuple[frozenset[str], bool]]] = defaultdict(list)
        bindings: dict[str, set[str]] = {}
        module_functions: dict[str, set[str]] = {}
        parsers: dict[str, ParserInfo] = {}
        module_files: dict[str, str] = {}
        for path in self.paths(False):
            module = _module_name(path)
            if module is None:
                continue
            if path.startswith(('src/', 'tools/', 'harness/tools/')):
                module_files.setdefault(module, path)
            visited = self._visit(path, module)
            if visited is None:
                continue
            tree, visitor = visited
            for info in visitor.classes:
                classes[info.name].append(info)
            for name, params, kwargs in visitor.functions:
                functions[name].append((params, kwargs))
            bindings[module] = _module_bindings(tree)
            module_functions[module] = _module_functions(tree)
            parsers[path] = visitor.parser
        self._parsed = (classes, functions, bindings, parsers, module_files, module_functions)
        return self._parsed

    def _visit(self, path: str, module: str | None) -> tuple[ast.Module, _FileVisitor] | None:
        """Parse and visit one file under the corpus read rules; None when it cannot be read or parsed."""
        text = self.text(path)
        if text is None:
            return None
        try:
            tree = ast.parse(text)
        except (SyntaxError, ValueError, RecursionError, MemoryError):
            return None
        visitor = _FileVisitor(module, path.endswith('/__init__.py'), path)
        try:
            visitor.visit(tree)
        except RecursionError:
            return None
        visitor.finish()
        return tree, visitor

    def _entry_parser(self, path: str) -> ParserInfo | None:
        """Return the argparse facts of a listed program entry file, whatever its directory or file name.

        A file without a module name is parsed only here, for its own facts: it adds no classes, functions or
        module bindings to the corpus.
        """
        if path in self.parsers:
            return self.parsers[path]
        if path not in self._entry_parsers:
            visited = self._visit(path, None)
            self._entry_parsers[path] = visited[1].parser if visited else None
        return self._entry_parsers[path]

    @property
    def classes(self) -> dict[str, list[ClassInfo]]:
        return self._parse()[0]

    @property
    def functions(self):
        return self._parse()[1]

    @property
    def bindings(self) -> dict[str, set[str]]:
        return self._parse()[2]

    @property
    def parsers(self) -> dict[str, ParserInfo]:
        return self._parse()[3]

    @property
    def module_functions(self) -> dict[str, set[str]]:
        """Module name -> names of its module-level ``def`` and ``async def`` statements."""
        return self._parse()[5]

    def module_path(self, dotted: str) -> str | None:
        """Return the listed file of a module or package of ``src/``, ``tools/`` or ``harness/tools/``."""
        parts = dotted.split('.')
        prefix = '' if parts[0] in ('tools', 'harness') else 'src/'
        stem = prefix + '/'.join(parts)
        for candidate in (stem + '.py', stem + '/__init__.py'):
            if candidate in self.listing.files:
                return candidate
        return None

    @property
    def top_packages(self) -> frozenset[str]:
        if not hasattr(self, '_top_packages'):
            names = {'tools', 'harness'}
            for path in self.listing.files:
                parts = path.split('/')
                if len(parts) >= 2 and parts[0] == 'src' and IDENT_RE.fullmatch(parts[1].removesuffix('.py')):
                    if len(parts) == 2 and parts[1].endswith('.py'):
                        names.add(parts[1][:-3])
                    elif len(parts) == 3 and parts[2] == '__init__.py':
                        names.add(parts[1])
            self._top_packages = frozenset(names)
        return self._top_packages

    @property
    def tables(self) -> dict[str, set[str]]:
        if not hasattr(self, '_tables'):
            tables: dict[str, set[str]] = {}
            for path in self.paths(False):
                if not _is_schema_file(path):
                    continue
                text = self.text(path)
                if text is None:
                    continue
                for match in CREATE_TABLE.finditer(text):
                    tables.setdefault(match.group(1), set()).update(_create_columns(text, match.end()))
                for match in ADD_COLUMN.finditer(text):
                    columns = COLUMN_IN_ALTER.findall(match.group(2))
                    if columns:
                        tables.setdefault(match.group(1), set()).update(columns)
            self._tables = tables
        return self._tables

    @property
    def created_tables(self) -> frozenset[str]:
        if not hasattr(self, '_created'):
            names: set[str] = set()
            for path in self.paths(False):
                if _is_schema_file(path) and (text := self.text(path)) is not None:
                    names.update(match.group(1) for match in CREATE_TABLE.finditer(text))
            self._created = frozenset(names)
        return self._created

    # Class and callable rules
    def class_has_members(self, name: str, members: list[str]) -> bool:
        return any(all(member in self._members(info) for member in members)
                   for info in self.classes.get(name, []))

    def _base_infos(self, info: ClassInfo) -> list[ClassInfo]:
        """Return the repository classes of the bases of ``info``, in base order then definition order."""
        return [base_info for base in info.bases for base_info in self.classes.get(base, [])]

    def _members(self, info: ClassInfo) -> set[str]:
        """Return the union of the members of ``info`` and of every reachable repository base class."""
        members: set[str] = set()
        pending, seen = [info], set()
        while pending:
            current = pending.pop()
            if id(current) in seen:
                continue
            seen.add(id(current))
            members |= current.members
            pending.extend(self._base_infos(current))
        return members

    def _class_parameters(self, info: ClassInfo) -> tuple[frozenset[str], bool] | None:
        """Return (keyword parameters, accepts any keyword) of a class call; None when they are not known.

        The walk is iterative so that a deep base chain cannot exhaust the interpreter stack. A class with an
        ``__init__`` gives its parameters. A dataclass gives the union of its fields and of each dataclass base
        that it reaches through dataclass bases (an ``__init__`` there gives its parameters and ends that
        branch). Any other class gives the result of the first class, in depth-first base order, that has an
        ``__init__`` or is a dataclass. Each class is visited once, so cycles end.
        """
        if info.init is not None:
            return info.init
        if info.dataclass:
            return self._dataclass_parameters(info), False
        pending, seen = [info], set()
        while pending:
            current = pending.pop()
            if id(current) in seen:
                continue
            seen.add(id(current))
            if current.init is not None:
                return current.init
            if current.dataclass:
                return self._dataclass_parameters(current), False
            pending.extend(reversed(self._base_infos(current)))
        return None

    def _dataclass_parameters(self, info: ClassInfo) -> frozenset[str]:
        fields: set[str] = set()
        pending, seen = [info], set()
        while pending:
            current = pending.pop()
            if id(current) in seen:
                continue
            seen.add(id(current))
            if current is not info and current.init is not None:
                fields |= current.init[0]
                continue
            fields |= current.fields
            pending.extend(base_info for base_info in self._base_infos(current) if base_info.dataclass)
        return frozenset(fields)

    def keyword_failures(self, callable_name: str, argument_text: str) -> list[str] | None:
        """Return the keywords that no definition named ``callable_name`` accepts; None when not checked."""
        try:
            call = ast.parse('_(' + argument_text + ')', mode='eval').body
        except (SyntaxError, ValueError, RecursionError, MemoryError):
            return None
        if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name) or call.func.id != '_':
            return None
        keywords = [keyword.arg for keyword in call.keywords if keyword.arg]
        if not keywords:
            return []
        parameter_sets = []
        for params, kwargs in self.functions.get(callable_name, []):
            if kwargs:
                return None
            parameter_sets.append(params)
        for info in self.classes.get(callable_name, []):
            result = self._class_parameters(info)
            if result is None or result[1]:
                return None
            parameter_sets.append(result[0])
        if not parameter_sets:
            return None
        return [keyword for keyword in dict.fromkeys(keywords)
                if not any(keyword in params for params in parameter_sets)]

    # Programs
    def parser_facts(self, entry_paths: list[str]) -> ParserInfo:
        """Return the union of argparse facts over entry files and the repository files they import."""
        combined = ParserInfo()
        module_files = self._parse()[4]
        pending, seen = list(entry_paths), set()
        while pending:
            path = pending.pop()
            if path in seen:
                continue
            seen.add(path)
            info = self._entry_parser(path) if path in entry_paths else self.parsers.get(path)
            if info is None:
                continue
            combined.has_add_argument |= info.has_add_argument
            for option, value in info.options.items():
                combined.options[option] = combined.options.get(option, False) or value
            for option, value in info.short_options.items():
                combined.short_options[option] = combined.short_options.get(option, False) or value
            combined.subcommands |= info.subcommands
            combined.choices |= info.choices
            directory = path.rsplit('/', 1)[0]
            for module in info.imports:
                target = module_files.get(module)
                if target is None and '.' not in module:
                    sibling = f'{directory}/{module}.py'
                    target = sibling if sibling in self.parsers else None
                if target is not None:
                    pending.append(target)
        return combined

    @property
    def all_options(self) -> frozenset[str]:
        if not hasattr(self, '_all_options'):
            options: set[str] = set()
            for info in self.parsers.values():
                options.update(info.options)
            options.add('--help')
            self._all_options = frozenset(options)
        return self._all_options

    def console_script(self, name: str) -> str | None:
        """Return the entry file of a declared console script whose target function is defined.

        The target resolves only by a module-level ``def`` or ``async def`` of its name (constraint 45); an
        assignment, an import, a re-export, an alias or a class of that name does not resolve it.
        """
        text = self.text('pyproject.toml')
        if text is None:
            return None
        try:
            document = tomllib.loads(text)
        except (tomllib.TOMLDecodeError, ValueError, RecursionError):
            return None
        project = document.get('project', {})
        scripts = project.get('scripts', {}) if isinstance(project, dict) else None
        target = scripts.get(name) if isinstance(scripts, dict) else None
        if not isinstance(target, str) or ':' not in target:
            return None
        module, function = target.split(':', 1)
        path = self.module_path(module.strip())
        if path is None or function.strip() not in self.module_functions.get(module.strip(), set()):
            return None
        return path


def _create_columns(text: str, start: int) -> set[str]:
    depth = 1
    item: list[str] = []
    items: list[str] = []
    index = start
    while index < len(text) and depth:
        char = text[index]
        if char == '(':
            depth += 1
        elif char == ')':
            depth -= 1
            if depth == 0:
                break
        if char == ',' and depth == 1:
            items.append(''.join(item))
            item = []
        else:
            item.append(char)
        index += 1
    items.append(''.join(item))
    columns = set()
    for entry in items:
        words = entry.split()
        if words and words[0].lower() not in TABLE_CONSTRAINT_WORDS:
            columns.add(words[0].strip('"'))
    return columns


# Markdown reading -----------------------------------------------------------------------------------

@dataclass
class Span:
    """An inline code span: the line of its opening backticks, its text and the line of its closing backticks."""

    line: int
    text: str
    end_line: int


@dataclass
class Fence:
    language: str
    lines: list[tuple[int, str]]


def _strip_quote(line: str) -> str:
    return CONTINUATION_PREFIX.sub('', line, count=1)


def parse_markdown(text: str) -> tuple[list[Span], list[Fence]]:
    """Return the inline code spans and the fenced blocks of a document (AC2 a and b)."""
    if text.startswith('﻿'):
        text = text[1:]
    lines = LINE_END.split(text)
    spans: list[Span] = []
    fences: list[Fence] = []
    block: list[tuple[int, str]] = []
    fence = None  # (char, length, Fence)

    def flush():
        if block:
            spans.extend(_block_spans(block))
            block.clear()

    for number, line in enumerate(lines, 1):
        stripped = _strip_quote(line)
        if fence is not None:
            char, length, current = fence
            closing = stripped.rstrip()
            if closing and set(closing) == {char} and len(closing) >= length:
                fences.append(current)
                fence = None
            else:
                current.lines.append((number, line))
            continue
        match = FENCE.match(stripped)
        if match:
            flush()
            info = match.group(2).strip().split()
            fence = (match.group(1)[0], len(match.group(1)), Fence(info[0].lower() if info else '', []))
            continue
        if not stripped.strip():
            flush()
            continue
        if HEADING.match(stripped):
            flush()
            block.append((number, line))
            flush()
            continue
        if LIST_ITEM.match(stripped) or stripped.startswith('|'):
            flush()
        block.append((number, line))
    flush()
    if fence is not None:
        fences.append(fence[2])
    return spans, fences


def _block_spans(block: list[tuple[int, str]]) -> list[Span]:
    parts: list[str] = []
    starts: list[int] = []
    numbers: list[int] = []
    offset = 0
    for index, (number, line) in enumerate(block):
        piece = line if index == 0 else CONTINUATION_PREFIX.sub('', line, count=1)
        starts.append(offset)
        numbers.append(number)
        parts.append(piece)
        offset += len(piece) + 1
    text = '\n'.join(parts)
    runs = [(match.start(), match.end()) for match in re.finditer('`+', text)]
    by_length: dict[int, list[int]] = defaultdict(list)
    for index, (start, end) in enumerate(runs):
        by_length[end - start].append(index)
    spans = []
    index = 0
    while index < len(runs):
        start, end = runs[index]
        backslashes = 0
        while start - backslashes - 1 >= 0 and text[start - backslashes - 1] == '\\':
            backslashes += 1
        opening = start + (backslashes % 2)
        length = end - opening
        if length == 0:
            index += 1
            continue
        candidates = by_length.get(length, [])
        position = bisect.bisect_right(candidates, index)
        if position == len(candidates):
            index += 1
            continue
        closing = candidates[position]
        content = text[end:runs[closing][0]].replace('\n', ' ')
        if len(content) >= 2 and content[0] == ' ' and content[-1] == ' ' and content.strip(' '):
            content = content[1:-1]
        first = numbers[bisect.bisect_right(starts, opening) - 1]
        spans.append(Span(first, content, numbers[bisect.bisect_right(starts, runs[closing][0]) - 1]))
        index = closing + 1
    return spans


@dataclass
class Word:
    raw: str
    value: str


def shell_tokens(line: str):
    """Split one line by POSIX shell quoting; return None when it cannot be split."""
    tokens: list[tuple[str, object]] = []
    index, size = 0, len(line)
    while index < size:
        char = line[index]
        if char in ' \t':
            index += 1
            continue
        if char in '|&;<>':
            for operator in SHELL_OPERATORS:
                if line.startswith(operator, index):
                    tokens.append(('op', operator))
                    index += len(operator)
                    break
            continue
        if char == '#':
            break
        start, value = index, []
        while index < size and line[index] not in ' \t|&;<>':
            char = line[index]
            if char == "'":
                close = line.find("'", index + 1)
                if close < 0:
                    return None
                value.append(line[index + 1:close])
                index = close + 1
            elif char == '"':
                index += 1
                while True:
                    if index >= size:
                        return None
                    char = line[index]
                    if char == '"':
                        index += 1
                        break
                    if char == '\\' and index + 1 < size and line[index + 1] in '\\"$`':
                        value.append(line[index + 1])
                        index += 2
                        continue
                    value.append(char)
                    index += 1
            elif char == '\\':
                if index + 1 < size:
                    value.append(line[index + 1])
                index += 2
            else:
                value.append(char)
                index += 1
        raw = line[start:index]
        if raw.isdigit() and index < size and line[index] in '<>':
            continue  # a file-descriptor number belongs to the redirection that follows
        tokens.append(('word', Word(raw, ''.join(value))))
    return tokens


def simple_commands(tokens) -> tuple[list[list[Word]], list[tuple[str, bool]]]:
    """Return the simple commands without redirections and NAME=value prefixes, and here-document delimiters."""
    commands: list[list[Word]] = []
    delimiters: list[tuple[str, bool]] = []
    current: list[Word] = []
    skip = None
    for kind, token in tokens:
        if skip is not None:
            if kind == 'word':
                if skip in HERE_DOCUMENTS:
                    delimiters.append((token.value, skip == '<<-'))
                skip = None
                continue
            skip = None
        if kind == 'op':
            if token in COMMAND_SEPARATORS:
                commands.append(current)
                current = []
            else:
                skip = token
            continue
        current.append(token)
    commands.append(current)
    result = []
    for words in commands:
        while words and ASSIGNMENT_WORD.match(words[0].raw):
            words = words[1:]
        if words:
            result.append(words)
    return result, delimiters


def shell_commands(fence: Fence) -> list[tuple[int, list[Word]]]:
    """Return (line, words) for each simple command of a shell fence (AC2 b)."""
    commands: list[tuple[int, list[Word]]] = []
    lines = [(number, _strip_quote_markers(line)) for number, line in fence.lines]
    index = 0
    while index < len(lines):
        number, line = lines[index]
        index += 1
        while line.endswith('\\'):
            line = line[:-1]
            if index < len(lines):
                line += ' ' + lines[index][1]
                index += 1
            else:
                break
        stripped = line.lstrip()
        if not stripped or stripped.startswith('#'):
            continue
        if fence.language == 'console':
            if not stripped.startswith('$ '):
                continue
        if stripped.startswith('$ '):
            stripped = stripped[2:]
        tokens = shell_tokens(stripped)
        if tokens is None:
            continue
        found, delimiters = simple_commands(tokens)
        commands.extend((number, words) for words in found)
        for delimiter, tabs in delimiters:
            while index < len(lines):
                body = lines[index][1]
                index += 1
                if (body.lstrip('\t') if tabs else body) == delimiter:
                    break
    return commands


def _strip_quote_markers(line: str) -> str:
    return re.sub(r'^(?:[ \t]*>[ \t]?)+', '', line, count=1)


# Classification and resolution ----------------------------------------------------------------------

@dataclass(frozen=True)
class Failure:
    document: str
    line: int
    kind: str
    item: str

    def render(self) -> str:
        return f'Missing {self.kind} in {display_path(self.document)}:{self.line}: {encode(self.item)}'


def _program_form(values: list[str], index: int):
    word = values[index]
    if word in ('smi-ingest', 'smi-review'):
        return ('script', word), 1
    if word in ('python', 'python3') and index + 1 < len(values):
        if values[index + 1].endswith('.py'):
            return ('python', values[index + 1]), 2
        if values[index + 1] == '-m' and index + 2 < len(values):
            return ('module', values[index + 2]), 3
    if word == 'node' and index + 1 < len(values) and values[index + 1].endswith('.mjs'):
        return ('node', values[index + 1]), 2
    return None


def command_start(values: list[str]):
    """Return (program index, form, consumed) when the words are in the Command class."""
    if not values:
        return None
    form = _program_form(values, 0)
    if form:
        return 0, *form
    if values[:2] == ['uv', 'run']:
        for index in range(2, len(values)):
            form = _program_form(values, index)
            if form:
                return index, *form
    return None


class Resolver:
    """Resolve examined items of one repository; results are cached by text and context."""

    def __init__(self, root: Path, listing: Listing):
        self.listing = listing
        self.corpus = Corpus(root, listing)
        self._patterns: dict[tuple[str, bool], bool] = {}

    # paths
    def resolve_path(self, text: str, directory: str, document_relative_only: bool = False) -> bool | None:
        """Return True/False, or None when the path is not examined (first segment is a placeholder)."""
        segments = text.split('/')
        if PLACEHOLDER_SEGMENT.fullmatch(segments[0]):
            return None
        need_directory = text.endswith('/') and text != ''
        bases = [directory] if document_relative_only else ['', directory]
        pattern = PATH_PATTERN_PART.search(text) is not None
        for base in dict.fromkeys(bases):
            normal = _normalize((base + '/' + text) if base else text)
            if normal is None:
                continue
            if self._exists(normal, need_directory, pattern):
                return True
        if not document_relative_only and '/' not in text:
            if text.startswith('.') and not pattern:
                return any(name == text or name.endswith(text) for name in self.listing.basenames)
            if pattern:
                regex = _segment_regex(text)
                return any(regex.fullmatch(name) for name in self.listing.basenames)
            return text in self.listing.basenames
        return False

    def _exists(self, normal: str, need_directory: bool, pattern: bool) -> bool:
        if not pattern:
            return normal in self.listing.directories if need_directory else (
                normal in self.listing.files or normal in self.listing.directories)
        key = (normal, need_directory)
        if key not in self._patterns:
            regex = _path_regex(normal)
            self._patterns[key] = any(regex.fullmatch(candidate)
                                      for candidate in self.listing.candidates(need_directory))
        return self._patterns[key]

    # names
    def name(self, text: str, include_tests: bool) -> bool:
        return text in FIXED_NAMES or text in self.corpus.tokens(include_tests)

    # modules
    def module(self, dotted: str) -> bool:
        if self.corpus.module_path(dotted):
            return True
        head, _, last = dotted.rpartition('.')
        return bool(head) and self.corpus.module_path(head) is not None and \
            last in self.corpus.bindings.get(head, set())

    # commands
    def command(self, words: list[Word], item: str, document: str, line: int, directory: str,
                include_tests: bool) -> list[Failure]:
        values = [word.value for word in words]
        start = command_start(values)
        if start is None:
            return []
        index, (kind, target), consumed = start
        entries = self._program_entries(kind, target, directory)
        if entries is None:
            return [Failure(document, line, 'command', item)]
        facts = self.corpus.parser_facts(entries) if entries else ParserInfo()
        subcommands = facts.subcommands | facts.choices
        failures, rest = [], values[index + consumed:]
        subcommand_seen, position = False, 0
        while position < len(rest):
            word = rest[position].lstrip('[').rstrip(']')
            position += 1
            if word == '--':
                break
            if word.startswith('--') and len(word) > 2:
                option = word.split('=', 1)[0]
                if facts.has_add_argument:
                    known = option in facts.options or option == '--help'
                else:
                    known = self.option(option, include_tests)
                if not known:
                    failures.append(Failure(document, line, 'option', option))
                elif '=' not in word and facts.options.get(option, False):
                    position += 1
                continue
            if word.startswith('-') and len(word) > 1:
                if '=' not in word and facts.short_options.get(word, False):
                    position += 1
                continue
            if not subcommand_seen and subcommands:
                subcommand_seen = True
                if not PLACEHOLDER_WORD.fullmatch(word) and word not in subcommands:
                    failures.append(Failure(document, line, 'command', item))
        return failures

    def _program_entries(self, kind: str, target: str, directory: str) -> list[str] | None:
        if kind == 'script':
            path = self.corpus.console_script(target)
            return [path] if path else None
        if kind == 'module':
            if not re.fullmatch(rf'{IDENT}(?:\.{IDENT})*', target):
                return None
            path = self.corpus.module_path(target)
            if path is None:
                return None
            main = path.removesuffix('__init__.py') + '__main__.py' if path.endswith('__init__.py') else None
            return [path] + ([main] if main and main in self.listing.files else [])
        normal = _normalize(target)
        for candidate in (normal, _normalize(directory + '/' + target) if directory else None):
            if candidate and candidate in self.listing.files:
                return [candidate] if kind == 'python' else []
        return None

    def option(self, option: str, include_tests: bool) -> bool:
        return option in self.corpus.all_options or option in self.corpus.option_tokens(include_tests)

    # spans
    def span(self, raw: str, document: str, line: int, include_tests: bool) -> list[Failure]:
        text = raw.strip()
        if not text or HEX_ONLY.fullmatch(text):
            return []
        directory = document.rsplit('/', 1)[0] if '/' in document else ''
        tokens = shell_tokens(text)
        words = [token for kind, token in tokens if kind == 'word'] if tokens is not None else \
            [Word(part, part) for part in text.split()]
        if tokens is not None and any(kind == 'op' for kind, _ in tokens):
            words = [Word(part, part) for part in text.split()]
        removed = 0
        while removed < len(words) - 1 and ASSIGNMENT_WORD.match(words[removed].raw):
            removed += 1
        if removed:
            words = words[removed:]
            text = ' '.join(word.raw for word in words)
        if command_start([word.value for word in words]) is not None:
            return self.command(words, text, document, line, directory, include_tests)
        if text.startswith('/') or any(text.startswith(method + ' ') for method in HTTP_METHODS):
            return []
        if text.startswith('--'):
            failures = []
            for part in re.split(r'[\s/]+', text):
                if part.startswith('--') and len(part) > 2:
                    option = part.split('=', 1)[0]
                    if not self.option(option, include_tests):
                        failures.append(Failure(document, line, 'option', option))
            return failures
        slash = SLASH_SYMBOL.fullmatch(text)
        if slash and not self.resolve_path(text, directory):
            return self.symbol(slash, text, document, line, include_tests)
        path_text = _path_candidate(text)
        if path_text is not None:
            resolved = self.resolve_path(path_text, directory)
            return [] if resolved is None or resolved else [Failure(document, line, 'path', text)]
        dotted = DOTTED_CALL.fullmatch(text)
        if dotted and dotted.group(1).split('.')[0] in self.corpus.top_packages:
            return self.module_span(dotted, text, document, line)
        symbol = SYMBOL_SPAN.fullmatch(text)
        if symbol:
            return self.symbol(symbol, text, document, line, include_tests)
        call = CALL_SPAN.fullmatch(text)
        if call:
            if not self.name(call.group(1), include_tests):
                return [Failure(document, line, 'symbol', text)]
            return self._keywords(call.group(1), call.group(1), call.group(2), document, line)
        name = NAME_SPAN.fullmatch(text)
        if name:
            return [] if self.name(name.group(1), include_tests) else [Failure(document, line, 'name', name.group(1))]
        pair = KEY_VALUE_SPAN.fullmatch(text)
        if pair:
            return [Failure(document, line, 'name', part) for part in dict.fromkeys((pair.group(1), pair.group(3)))
                    if not self.name(part, include_tests)]
        return []

    def module_span(self, match, text: str, document: str, line: int) -> list[Failure]:
        dotted, arguments = match.group(1), match.group(2)
        if not self.module(dotted):
            return [Failure(document, line, 'module', text)]
        if arguments:
            return self._keywords(dotted, dotted.rsplit('.', 1)[-1], arguments, document, line)
        return []

    def symbol(self, match, text: str, document: str, line: int, include_tests: bool) -> list[Failure]:
        dotted, alternatives, arguments = match.group(1), match.group(2), match.group(3)
        parts = dotted.split('.')
        first, members = parts[0], [parts[1]] + [part for part in alternatives.split('/') if part]
        if first in self.corpus.classes:
            if not self.corpus.class_has_members(first, members):
                return [Failure(document, line, 'symbol', text)]
            for later in parts[2:]:
                if not self.name(later, include_tests):
                    return [Failure(document, line, 'symbol', text)]
        elif first in self.corpus.tables and LOWER_SNAKE.fullmatch(parts[1]):
            if parts[1] not in self.corpus.tables[first]:
                return [Failure(document, line, 'table', text)]
        else:
            every = parts + [part for part in alternatives.split('/') if part]
            if not all(self.name(part, include_tests) for part in every):
                return [Failure(document, line, 'symbol', text)]
        if arguments:
            callable_name = members[-1] if len(parts) == 2 else parts[-1]
            return self._keywords(dotted + alternatives, callable_name, arguments, document, line)
        return []

    def _keywords(self, written: str, callable_name: str, arguments: str, document: str, line: int):
        missing = self.corpus.keyword_failures(callable_name, arguments[1:-1])
        return [Failure(document, line, 'parameter', f'{written}({keyword}=)') for keyword in missing or []]


def _path_candidate(text: str) -> str | None:
    if any(char.isspace() for char in text) or '://' in text or text.startswith('~'):
        return None
    candidate = text.split('#', 1)[0] if '#' in text else text
    candidate = re.sub(r':\d+$', '', candidate)
    if not candidate:
        return None
    if '/' in candidate or candidate.endswith(PATH_EXTENSIONS):
        return candidate
    return None


def _normalize(path: str) -> str | None:
    """Normalize ``.`` and ``..`` lexically; None when the path leaves the root."""
    parts: list[str] = []
    for segment in path.split('/'):
        if segment in ('', '.'):
            continue
        if segment == '..':
            if not parts:
                return None
            parts.pop()
        else:
            parts.append(segment)
    return '/'.join(parts)


def _segment_regex(segment: str) -> re.Pattern:
    pieces, position = [], 0
    for match in PATH_PATTERN_PART.finditer(segment):
        pieces.append(re.escape(segment[position:match.start()]))
        pieces.append('[^/]*' if match.group() == '*' else '[^/]+')
        position = match.end()
    pieces.append(re.escape(segment[position:]))
    return re.compile(''.join(pieces), re.S)


def _path_regex(path: str) -> re.Pattern:
    segments = path.split('/') if path else []
    pieces = []
    for index, segment in enumerate(segments):
        last = index == len(segments) - 1
        if segment == '**':
            pieces.append('.*' if last else '(?:[^/]+/)*')
            continue
        pieces.append(_segment_regex(segment).pattern + ('' if last else '/'))
    return re.compile(''.join(pieces), re.S)


# Document checks ------------------------------------------------------------------------------------

def link_targets(text: str) -> list[tuple[int, str]]:
    """Return (line, target) for the inline link targets of an AGENTS.md (AC2 d)."""
    if text.startswith('﻿'):
        text = text[1:]
    line_starts = [0] + [match.end() for match in LINE_END.finditer(text)]
    found = []
    for match in LINK_TARGET.finditer(text):
        target = match.group(1).strip()
        if target.startswith('<') and '>' in target:
            target = target[1:target.index('>')]
        else:
            target = target.split()[0] if target.split() else ''
        if not target or URL_SCHEME.match(target):
            continue
        target = target.split('#', 1)[0]
        target = unquote(re.sub(r':\d+$', '', target))
        if not target:
            continue
        found.append((bisect.bisect_right(line_starts, match.start()) - 1 + 1, target))
    return found


def er_entities(fences: list[Fence]) -> list[tuple[int, str]]:
    """Return (line, entity) for each entity name in the erDiagram fences."""
    found = []
    for fence in fences:
        if not any(line.strip() == 'erDiagram' for _, line in fence.lines):
            continue
        depth = 0
        for number, line in fence.lines:
            if depth == 0:
                relation = ER_RELATION.match(line)
                if relation:
                    found.extend([(number, relation.group(1)), (number, relation.group(2))])
                    continue
                entity = ER_ENTITY.match(line)
                if entity:
                    found.append((number, entity.group(1)))
            depth = max(0, depth + line.count('{') - line.count('}'))
    return found


def check_document(resolver: Resolver, document: str, text: str) -> list[Failure]:
    """Return the failures of one checked document."""
    include_tests = document.startswith('tests/')
    directory = document.rsplit('/', 1)[0] if '/' in document else ''
    spans, fences = parse_markdown(text)
    failures: list[Failure] = []
    cache: dict[str, list[tuple[str, str]]] = {}
    for span in spans:
        key = span.text
        if key not in cache:
            cache[key] = [(failure.kind, failure.item)
                          for failure in resolver.span(span.text, document, 0, include_tests)]
        failures.extend(Failure(document, span.line, kind, item) for kind, item in cache[key])
    for fence in fences:
        if fence.language in SHELL_LANGUAGES:
            for line, words in shell_commands(fence):
                item = ' '.join(word.raw for word in words)
                failures.extend(resolver.command(words, item, document, line, directory, include_tests))
    if document == 'docs/data-model.md':
        for line, entity in er_entities(fences):
            if LOWER_SNAKE.fullmatch(entity) and entity not in resolver.corpus.created_tables:
                failures.append(Failure(document, line, 'table', entity))
    name = document.rsplit('/', 1)[-1]
    if name == 'AGENTS.md' and document.startswith(('src/', 'tools/', 'tests/', 'harness/')):
        for line, target in link_targets(text):
            resolved = resolver.resolve_path(target, directory, document_relative_only=True)
            if resolved is False:
                failures.append(Failure(document, line, 'path', target))
    return failures


def run(root: Path) -> tuple[list[str], int]:
    """Return the freshness output lines and exit code for the repository at ``root``."""
    try:
        listing = read_listing(root)
        allowlist = read_allowlist(root)
    except Refusal as refusal:
        return [str(refusal)], 1
    resolver = Resolver(root, listing)
    refused: list[str] = []
    failures: set[Failure] = set()
    for document in checked_documents(listing):
        state, data = _read_regular(root / document, MAX_DOCUMENT)
        if state in ('absent', 'special'):
            continue
        if state == 'large':
            refused.append(f'Document too large for freshness check: {display_path(document)}')
            continue
        try:
            text = data.decode('utf-8') if state == 'ok' and data is not None else None
        except UnicodeDecodeError:
            text = None
        if text is None:
            refused.append(f'Unreadable document for freshness check: {display_path(document)}')
            continue
        failures.update(check_document(resolver, document, text))
    allowed = set(allowlist)
    used = set()
    remaining = []
    for failure in failures:
        key = Entry(failure.document, failure.kind, failure.item)
        if key in allowed:
            used.add(key)
        else:
            remaining.append(failure)
    remaining.sort(key=lambda f: (_path_key(f.document), f.line, f.kind, f.item))
    unused = sorted((entry for entry in allowlist if entry not in used),
                    key=lambda e: (_path_key(e.document), e.kind, e.item))
    lines = refused + [failure.render() for failure in remaining] + [
        f'Unused docs freshness allowlist entry: {display_path(entry.document)} {entry.kind} {encode(entry.item)}'
        for entry in unused]
    return lines, 1 if lines else 0


def main(argv=None) -> int:
    """Check the repository that contains this file; print failure lines or the passed line."""
    parser = argparse.ArgumentParser(description='Check documentation freshness.', allow_abbrev=False)
    parser.parse_args(argv)
    reconfigure = getattr(sys.stdout, 'reconfigure', None)  # a replaced stream can have no such method
    if reconfigure is not None:
        try:
            reconfigure(errors='backslashreplace')
        except ValueError:
            pass
    lines, code = run(Path(__file__).resolve().parents[1])
    print('\n'.join(lines) if lines else PASSED)
    return code


if __name__ == '__main__':
    raise SystemExit(main())
