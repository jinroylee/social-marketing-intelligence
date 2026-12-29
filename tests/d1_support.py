"""Shared helpers of the D1 part A tests: an empty workspace, the shipped command and the page addresses of the source."""

from __future__ import annotations

import ast
import json
import re
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import psycopg
from psycopg import sql

from conftest import DSN
from smi_ingestion.cli import main
from smi_ingestion.db import Database
from smi_review import app as app_module
from smi_review import views
from smi_review.configuration import PilotConfig, compose

ROOT = Path(__file__).resolve().parents[1]
JSON_MANIFEST = ROOT / 'examples/synthetic/json-manifest.json'
KEYWORD_MANIFEST = ROOT / 'examples/synthetic/keyword-discovery-manifest.json'
DATASET = 'jp-kbeauty-tiktok-public-video-sample-2026-10-05'
UNKNOWN = '11111111-1111-4111-8111-111111111111'
REVIEW_TABLES = {'operational_review_packets', 'operational_review_records'}


@dataclass
class Workspace:
    """One schema and the ``smi-ingest`` command on it."""

    db: Database
    evidence: Path
    capsys: Any

    def run(self, *args: object, config: Path | None = None) -> tuple[int, dict[str, Any], str]:
        """The exit code, the JSON output and the complete output text of one command."""
        prefix = ['--config', str(config)] if config else []
        code = main([*prefix, '--dsn', DSN, '--schema', self.db.schema or '', '--evidence-dir', str(self.evidence), *map(str, args)])
        captured = self.capsys.readouterr()
        return code, json.loads(captured.out), captured.out + captured.err

    def ok(self, *args: object, config: Path | None = None) -> dict[str, Any]:
        code, document, text = self.run(*args, config=config)
        assert code == 0, text
        return document

    def app(self):
        """The review application of a file with only this schema, as ``smi-review`` composes it."""
        return compose(PilotConfig.from_document({'version': 1, 'database': {'schema': self.db.schema}}), environ={}, dsn=DSN).app

    def rows(self, query: str, *parameters: object) -> list[dict[str, Any]]:
        with self.db.connect() as connection:
            return connection.execute(query, parameters).fetchall()


@contextmanager
def empty_workspace(evidence: Path, capsys) -> Iterator[Workspace]:
    schema = 'test_' + uuid.uuid4().hex
    with psycopg.connect(DSN) as connection:
        connection.execute(sql.SQL('CREATE SCHEMA {}').format(sql.Identifier(schema)))
    try:
        yield Workspace(Database(DSN, schema), evidence, capsys)
    finally:
        with psycopg.connect(DSN) as connection:
            connection.execute(sql.SQL('DROP SCHEMA {} CASCADE').format(sql.Identifier(schema)))


def campaign_workspace(workspace: Workspace) -> dict[str, str]:
    """The guide sections 2.2 and 4.1 to 4.3: setup, sample import, source publication, one campaign and one saved search."""
    assert workspace.ok('migrate') == {'status': 'migrated'}
    human = ('--actor', 'local-marketer')
    run_id = workspace.ok('import-snapshot', ROOT / 'examples/curated/jp-kbeauty-tiktok-2026-10-05/snapshot-manifest.json', *human)['run_id']
    workspace.ok('register-catalog', ROOT / 'examples/catalogs/beauty-v1.json', *human)
    knowledge = workspace.ok('prepare-knowledge', DATASET, 'beauty-caption-lexicon-v1', *human, '--request-id', 'knowledge')['run_id']
    publication = workspace.ok('publish-knowledge', run_id, '--request-id', 'publication', *human)['publication_id']
    result = workspace.ok('search-knowledge', '--text', 'APRILSKIN', '--platform', 'tiktok', '--request-id', 'search', *human)['result_id']
    campaign = workspace.ok('start-campaign', ROOT / 'examples/campaigns/hero-cushion-brief.json', *human, '--request-id', 'campaign')
    return {'run_id': run_id, 'knowledge_run_id': knowledge, 'publication_id': publication, 'result_id': result,
            'campaign_id': campaign['campaign_id'], 'brief_id': campaign['brief_id']}


def keyword_file(path: Path, *, mode: str | None = 'simulated', enabled: bool = True, manifest: Path = KEYWORD_MANIFEST, extra: str = '') -> Path:
    """Config S of the contract, or one of its variants. ``mode`` None writes no ``mode`` key."""
    path.write_text('version = 1\n[offline]\n' f'manifest = "{manifest}"\n' 'version = "offline-keyword-v1"\n[routes.brightdata_keyword]\n'
                    + (f'mode = "{mode}"\n' if mode else '') + f'enabled = {str(enabled).lower()}\n' + extra)
    return path


def tables(workspace: Workspace) -> set[str]:
    return {row['tablename'] for row in workspace.rows('SELECT tablename FROM pg_tables WHERE schemaname=current_schema()')}


def shape(workspace: Workspace, names: set[str]) -> dict[str, Any]:
    """The columns, constraints, indexes and complete rows of the tables ``names``."""
    chosen = sorted(names)
    columns = workspace.rows('SELECT table_name,column_name,data_type,is_nullable,column_default FROM information_schema.columns '
                             'WHERE table_schema=current_schema() AND table_name=ANY(%s) ORDER BY 1,ordinal_position', chosen)
    constraints = workspace.rows('SELECT r.relname,c.conname,pg_get_constraintdef(c.oid) AS definition FROM pg_constraint c JOIN pg_class r '
                                 'ON r.oid=c.conrelid WHERE c.connamespace=current_schema()::regnamespace AND r.relname=ANY(%s) ORDER BY 1,2', chosen)
    indexes = workspace.rows('SELECT indexname,indexdef FROM pg_indexes WHERE schemaname=current_schema() AND tablename=ANY(%s) ORDER BY 1', chosen)
    with workspace.db.connect() as connection:
        rows = {name: sorted(row['body'] for row in connection.execute(
            sql.SQL('SELECT to_jsonb(t)::text AS body FROM {} t').format(sql.Identifier(name))).fetchall()) for name in chosen}
    return {'columns': columns, 'constraints': constraints, 'indexes': indexes, 'rows': rows}


# The page addresses of ``ReviewApp._get`` --------------------------------------------------------------------------------


# One token of a path pattern: one path segment, the start of a group, a control sign, or a literal character.
TOKEN = re.compile(r'(?P<segment>\[\^/\]\+)|(?P<open>\((?:\?:|(?!\?)))|(?P<sign>[)|?])|\\(?P<escaped>[^\w\s])|(?P<plain>[\w/ -])')


def forms(pattern: str) -> list[str]:
    """Each address form of a path pattern; ``{}`` stands for one path segment. A construct that is not known fails."""
    tokens, position = [], 0
    while position < len(pattern):
        match = TOKEN.match(pattern, position)
        assert match, f'unknown address pattern: {pattern}'
        tokens.append((str(match.lastgroup), match[str(match.lastgroup)]))
        position = match.end()

    def branches(depth: int) -> list[str]:
        """Read the branches up to the end of the group, or to the end of the pattern at depth 0."""
        found: list[str] = []
        result = ['']
        while tokens:
            kind, value = tokens.pop(0)
            if (kind, value) == ('sign', '|'):
                found, result = found + result, ['']
                continue
            if (kind, value) == ('sign', ')') and depth:
                return found + result
            assert kind != 'sign', f'unknown address pattern: {pattern}'
            parts = branches(depth + 1) if kind == 'open' else ['{}'] if kind == 'segment' else [value]
            if tokens and tokens[0] == ('sign', '?'):
                tokens.pop(0)
                parts = ['', *parts]
            result = [head + part for head in result for part in parts]
        assert not depth, f'unknown address pattern: {pattern}'
        return found + result
    return branches(0)


def _text(node: ast.AST) -> str | None:
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def _function(source: Path, name: str) -> ast.FunctionDef:
    found = [node for node in ast.walk(ast.parse(source.read_text(encoding='utf-8'))) if isinstance(node, ast.FunctionDef) and node.name == name]
    assert len(found) == 1, name
    return found[0]


def _patterns(function: ast.FunctionDef, module, follow: Callable[[str], set[str]] | None) -> set[str]:
    """The path patterns that ``function`` compares with its ``path``. Each use of ``path`` must have a known form."""
    parents = {child: node for node in ast.walk(function) for child in ast.iter_child_nodes(node)}
    loops = {node.target.elts[0].id: node.iter.id for node in ast.walk(function)
             if isinstance(node, ast.For) and isinstance(node.target, ast.Tuple) and isinstance(node.target.elts[0], ast.Name) and isinstance(node.iter, ast.Name)}
    found: set[str] = set()
    uses = [node for node in ast.walk(function) if isinstance(node, ast.Name) and node.id == 'path' and isinstance(node.ctx, ast.Load)]
    assert uses, function.name
    for use in uses:
        parent = parents[use]
        text = ast.unparse(parent)
        if isinstance(parent, ast.Compare) and isinstance(parent.ops[0], ast.Eq) and (literal := _text(parent.comparators[0])) is not None:
            found.add(re.escape(literal))
        elif text in ('path in BUNDLED_ASSETS', 'asset_response(path)'):
            continue
        elif isinstance(parent, ast.Call) and isinstance(parent.func, ast.Attribute) and isinstance(parent.func.value, ast.Name):
            owner, method = parent.func.value.id, parent.func.attr
            if (owner, method) == ('re', 'fullmatch') and (literal := _text(parent.args[0])) is not None:
                found.add(literal)
            elif method == 'fullmatch' and owner in loops:
                found |= {row[0].pattern for row in getattr(module, loops[owner])}
            elif method == 'fullmatch':
                found.add(getattr(module, owner).pattern)
            elif owner == 'views' and method.endswith('_mount') and follow is not None:
                found |= follow(method)
            else:
                raise AssertionError(f'unknown use of the page path: {text}')
        else:
            raise AssertionError(f'unknown use of the page path: {text}')
    return found


def page_addresses(source: Path | None = None) -> set[str]:
    """Each GET address form that ``ReviewApp._get`` accepts, read from the source, without the bundled assets."""
    review = ROOT / 'src/smi_review'

    def mount(name: str) -> set[str]:
        return _patterns(_function(review / 'views.py', name), views, None)

    patterns = _patterns(_function(source or review / 'app.py', '_get'), app_module, mount)
    return {form for pattern in patterns for form in forms(pattern)}
