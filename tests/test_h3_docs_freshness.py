"""H3 documentation freshness: classification, resolution, allowlist, bounds and entry points (AC1-AC9, AC15-AC17)."""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
TOOL = ROOT / 'tools/docs_freshness.py'
CHECK_DOCS = ROOT / 'tools/check_docs.py'
GIT_VARIABLES = ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_COMMON_DIR', 'GIT_OBJECT_DIRECTORY',
                 'GIT_NAMESPACE')


def freshness():
    """Load tools/docs_freshness.py from its file, as tools/check_docs.py does."""
    name = 'smi_docs_freshness'
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, TOOL)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


def git_environment(**extra):
    environment = {key: value for key, value in os.environ.items() if key not in GIT_VARIABLES}
    environment.update(extra)
    return environment


def git(root: Path, *args: str) -> str:
    result = subprocess.run(['git', '-c', 'user.email=fixture@example.invalid', '-c', 'user.name=Fixture',
                             '-c', 'core.precomposeunicode=false', *args], cwd=root, env=git_environment(),
                            capture_output=True, check=True)
    return result.stdout.decode()


# A small corpus: one package, one schema, one script parser and a pyproject with two console scripts.
BASE_FILES = {
    'pyproject.toml': (
        '[project]\nname = "fixture"\n\n[project.scripts]\nsmi-ingest = "pkg.cli:main"\n'
        'smi-review = "pkg.server:main"\n'
    ),
    'src/pkg/__init__.py': 'from .core import Engine\n',
    'src/pkg/core.py': (
        'from dataclasses import dataclass\n\n\n'
        'def check_docs(root):\n    return []\n\n\n'
        'class Engine:\n    def __init__(self, store, limit=1):\n        self.store = store\n\n'
        '    def read_window(self, key):\n        return key\n\n    def read_topic(self, key):\n        return key\n\n\n'
        '@dataclass\nclass Threshold:\n    minimum_ratio: int\n\n\n'
        'def flexible(**options):\n    return options\n'
    ),
    'src/pkg/cli.py': (
        'import argparse\n\n\n'
        'def main(argv=None):\n'
        '    parser = argparse.ArgumentParser(prog="smi-ingest", allow_abbrev=False)\n'
        '    parser.add_argument("--config")\n'
        '    commands = parser.add_subparsers(dest="command")\n'
        '    commands.add_parser("migrate")\n'
        '    publish = commands.add_parser("publish-knowledge")\n'
        '    publish.add_argument("--paused", action="store_true")\n'
        '    return parser.parse_args(argv)\n'
    ),
    'src/pkg/server.py': (
        'import argparse\n\n\n'
        'def main(argv=None):\n'
        '    parser = argparse.ArgumentParser(prog="smi-review")\n'
        '    parser.add_argument("--port", type=int)\n'
        '    parser.add_argument("--schedule-operator", action=argparse.BooleanOptionalAction)\n'
        '    return parser.parse_args(argv)\n'
    ),
    'src/pkg/schema.sql': (
        'CREATE TABLE IF NOT EXISTS ingestion_runs (\n  id UUID PRIMARY KEY,\n  checkpoint JSONB,\n'
        '  waiting JSONB,\n  UNIQUE (id)\n);\n'
        'ALTER TABLE ingestion_runs ADD COLUMN IF NOT EXISTS resumed_at TIMESTAMPTZ;\n'
    ),
    'tools/check.py': (
        'import argparse\n\n\n'
        'def main(argv=None):\n'
        '    parser = argparse.ArgumentParser(allow_abbrev=False)\n'
        '    parser.add_argument("--static", action="store_true")\n'
        '    parser.add_argument("--base")\n'
        '    return ["--maxfail=0", "--continue-on-collection-errors"]\n'
    ),
}


class Tree:
    """A synthetic Git work tree whose documents the freshness check reads."""

    def __init__(self, path: Path, files: dict[str, str | bytes] | None = None, base: bool = True):
        self.path = path
        path.mkdir(parents=True)
        git(path, 'init', '-q')
        merged = dict(BASE_FILES) if base else {}
        merged.update(files or {})
        for name, data in merged.items():
            self.write(name, data)
        self.add()

    def write(self, name: str, data: str | bytes) -> Path:
        target = self.path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data.encode() if isinstance(data, str) else data)
        return target

    def add(self):
        git(self.path, 'add', '-A')

    def commit(self) -> str:
        self.add()
        git(self.path, 'commit', '-qm', 'fixture', '--allow-empty')
        return git(self.path, 'rev-parse', 'HEAD').strip()

    def run(self) -> tuple[list[str], int]:
        return freshness().run(self.path)

    def copy_tools(self):
        """Copy the real check scripts into this tree so that they check it as their own repository."""
        for source in (TOOL, CHECK_DOCS):
            target = self.path / 'tools' / source.name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)


def doc_lines(tmp_path: Path, text: str, files: dict | None = None, document: str = 'docs/x.md'):
    """Return the freshness lines for one synthetic document in the base corpus."""
    tree = Tree(tmp_path / 'repo', {**(files or {}), document: text})
    return tree.run()[0]


def missing(kind: str, item: str, line: int = 1, document: str = 'docs/x.md') -> str:
    return f'Missing {kind} in {document}:{line}: {freshness().encode(item)}'


_REAL = {}


def real_lines(text: str, document: str = 'docs/x.md') -> list[str]:
    """Return the failure lines of a document text checked against the real repository."""
    module = freshness()
    if 'resolver' not in _REAL:
        _REAL['resolver'] = module.Resolver(ROOT, module.read_listing(ROOT))
    failures = sorted(module.check_document(_REAL['resolver'], document, text),
                      key=lambda f: (f.line, f.kind, f.item))
    return [failure.render() for failure in failures]


import json
import stat
import time
import unicodedata

import pytest

F = freshness()


# --- AC2/AC3/AC4: text, classes and resolution (C1) -------------------------------------------------

def test_r1_cjk_attached_to_a_resolving_path(tmp_path):
    assert doc_lines(tmp_path, '`tools/check.py`는 계속\n`tools/check.py`の新作 新作`tools/check.py`\n') == []


def test_r2_cjk_attached_to_a_missing_path_gives_one_line(tmp_path):
    assert doc_lines(tmp_path, '`tools/gone.py`の新作 and 新作`tools/gone.py`\n') == [missing('path', 'tools/gone.py')]


@pytest.mark.parametrize('span', ['check_doc', 'check_docs_extra', 'heck_docs', 'Check_docs'])
def test_r3_prefix_and_extension_of_a_name_do_not_resolve(tmp_path, span):
    assert doc_lines(tmp_path, f'`{span}` and `check_docs`\n') == [missing('name', span)]


def test_r4_nfd_spelling_of_an_nfc_path(tmp_path):
    nfc, nfd = unicodedata.normalize('NFC', 'docs/café.md'), unicodedata.normalize('NFD', 'docs/café.md')
    lines = doc_lines(tmp_path, f'`{nfd}` and `{nfc}`\n', {nfc: '# Café\n'})
    assert lines == [missing('path', nfd)]


@pytest.mark.parametrize('span', ['cafe_mode', 'cafe'])
def test_r5_unaccented_name_does_not_match_an_accented_token(tmp_path, span):
    lines = doc_lines(tmp_path, f'`{span}`\n', {'src/pkg/modes.py': 'café_mode = 1\n'})
    assert lines == [missing('name', span)]


def test_r6_full_width_backticks_open_no_span(tmp_path):
    assert doc_lines(tmp_path, '｀tools/gone.py｀\n') == []


def test_r7_full_width_slash_is_a_path_that_does_not_resolve(tmp_path):
    assert doc_lines(tmp_path, '`tools／check.py`\n') == [missing('path', 'tools／check.py')]


@pytest.mark.parametrize('span', ['TOOLS/check.py', 'tools/CHECK.py', 'Tools/Check.py'])
def test_r8_case_variant_of_a_listed_path(tmp_path, span):
    assert doc_lines(tmp_path, f'`{span}`\n') == [missing('path', span)]


@pytest.mark.parametrize('span', ['İnspect', 'straße', '新', '新は', 'ﬁle'])
def test_r9_r10_non_ascii_names_are_not_examined(tmp_path, span):
    assert doc_lines(tmp_path, f'`{span}`\n') == []


@pytest.mark.parametrize('text', ['`` ``', '` `', '`...`', '`🙂`', '`   `', '`!!`', '``'])
def test_r11_empty_whitespace_punctuation_and_emoji_spans(tmp_path, text):
    assert doc_lines(tmp_path, text + '\n') == []


def test_r12_removed_name_fails_and_an_allowlist_entry_exempts_it(tmp_path):
    tree = Tree(tmp_path / 'repo', {'docs/x.md': '`old_helper` was removed.\n'})
    assert tree.run() == ([missing('name', 'old_helper')], 1)
    tree.write(F.ALLOWLIST, '[[allow]]\ndocument = "docs/x.md"\nkind = "name"\nitem = "old_helper"\n'
               'category = "history"\nreason = "Removed in the H0 rename."\n')
    assert tree.run() == ([], 0)


def test_r13_double_backtick_span_with_padding(tmp_path):
    assert doc_lines(tmp_path, '`` tools/gone.py ``\n') == [missing('path', 'tools/gone.py')]


def test_r14_escaped_backticks_open_no_span(tmp_path):
    assert doc_lines(tmp_path, '\\`tools/gone.py\\`\n') == []


def test_r15_span_continued_on_the_next_line_uses_the_opening_line(tmp_path):
    text = 'a\n\nRun `uv run --locked python\ntools/gone.py` now.\n'
    assert doc_lines(tmp_path, text) == [missing('command', 'uv run --locked python tools/gone.py', 3)]


def test_r16_spans_inside_html_comments_are_examined(tmp_path):
    assert doc_lines(tmp_path, '<!-- `tools/gone.py` -->\n') == [missing('path', 'tools/gone.py')]


@pytest.mark.parametrize('language', ['python', 'toml', 'json', 'text', ''])
def test_r17_spans_in_other_fences_are_not_examined(tmp_path, language):
    text = f'```{language}\n`tools/gone.py`\npython tools/gone.py\n```\n'
    assert doc_lines(tmp_path, text) == []


def test_r18_bash_fence_continuation_line(tmp_path):
    text = '```bash\n$ uv run --locked python tools/gone.py \\\n  --static\n```\n'
    assert doc_lines(tmp_path, text) == [missing('command', 'uv run --locked python tools/gone.py --static', 2)]


def test_r24_very_long_path_span(tmp_path):
    span = 'a/' * 2498 + 'a.py'
    assert doc_lines(tmp_path, f'`{span}`\n') == [missing('path', span)]


def test_r28_placeholder_segment_matches_one_segment(tmp_path):
    assert doc_lines(tmp_path, '`src/<package>/schema.sql` `src/{package}/core.py`\n') == []


def test_r29_runtime_placeholder_path_needs_an_allowlist_entry(tmp_path):
    tree = Tree(tmp_path / 'repo', {'docs/x.md': '`outputs/<role>/state.json`\n'})
    assert tree.run() == ([missing('path', 'outputs/<role>/state.json')], 1)
    tree.write(F.ALLOWLIST, '[[allow]]\ndocument = "docs/x.md"\nkind = "path"\nitem = "outputs/<role>/state.json"\n'
               'category = "runtime_path"\nreason = "Written by the role tool at run time."\n')
    assert tree.run() == ([], 0)


def test_r30_glob_needs_one_match(tmp_path):
    assert doc_lines(tmp_path, '`src/pkg/*.py` `tools/*.rs`\n') == [missing('path', 'tools/*.rs')]


def test_r31_bare_file_names_resolve_by_basename(tmp_path):
    assert doc_lines(tmp_path, '`schema.sql` `layout.json` `core.py`\n') == [missing('path', 'layout.json')]


@pytest.mark.parametrize('span,kind,item', [
    ('smi-review --offline', 'option', '--offline'),
    ('uv run --locked python tools/check.py --stat', 'option', '--stat'),
    ('smi-ingest publish-knowlege', 'command', 'smi-ingest publish-knowlege'),
    ('--no-such-flag', 'option', '--no-such-flag'),
    ('python -m smi_missing', 'command', 'python -m smi_missing'),
])
def test_r33_r34_r36_r37_r38_failing_command_and_option_forms(span, kind, item):
    assert real_lines(f'`{span}`\n') == [missing(kind, item)]


@pytest.mark.parametrize('span', [
    'uv run --locked python tools/check.py --static', 'smi-ingest --config PATH migrate',
    'smi-ingest publish-knowledge', '--maxfail=0', 'docker compose up -d --wait postgres',
    'smi-review --offline-manifest', 'python -m tools.h1.ci',
])
def test_r35_r36_r37_r38_resolving_command_and_option_forms(span):
    assert real_lines(f'`{span}`\n') == []


def test_r40_path_that_leaves_the_root(tmp_path):
    assert doc_lines(tmp_path, '`../../../../etc/passwd` `../tools/check.py`\n') == [
        missing('path', '../../../../etc/passwd')]


def test_r41_lexical_dot_dot_after_a_tracked_directory_symlink(tmp_path):
    tree = Tree(tmp_path / 'repo', {'docs/x.md': '`docs/alias/../tools/check.py`\n'})
    (tree.path / 'docs/alias').symlink_to('../tools')
    tree.add()
    assert tree.run()[0] == [missing('path', 'docs/alias/../tools/check.py')]


def test_r42_path_below_an_untracked_symlink(tmp_path):
    tree = Tree(tmp_path / 'repo', {'docs/x.md': '`docs/link/pkg`\n'})
    (tree.path / 'docs/link').symlink_to('../src')
    assert tree.run()[0] == [missing('path', 'docs/link/pkg')]


def test_r43_tracked_instruction_symlink_resolves(tmp_path):
    tree = Tree(tmp_path / 'repo', {'src/pkg/AGENTS.md': '# Package\n', 'docs/x.md': '`src/pkg/CLAUDE.md`\n'})
    (tree.path / 'src/pkg/CLAUDE.md').symlink_to('AGENTS.md')
    tree.add()
    assert tree.run()[0] == []


def test_r44_paths_relative_to_a_nested_agents_file(tmp_path):
    document = 'src/mon/alerts/AGENTS.md'
    tree = Tree(tmp_path / 'repo', {'src/mon/semantic/store.py': 'x = 1\n',
                                    document: 'Uses `../semantic/` and `../gone/`.\n'})
    assert tree.run()[0] == [missing('path', '../gone/', document=document)]


def test_r45_nested_agents_link_target(tmp_path):
    document = 'src/mon/alerts/AGENTS.md'
    tree = Tree(tmp_path / 'repo', {document: 'See [x](../../../docs/gone.md) and [y](../../pkg/core.py).\n'})
    assert tree.run()[0] == [missing('path', '../../../docs/gone.md', document=document)]


@pytest.mark.parametrize('span', ['src/pkg/../pkg/core.py', './src/pkg/core.py', 'src/./pkg/core.py'])
def test_lexical_normalization_variants_resolve(tmp_path, span):
    assert doc_lines(tmp_path, f'`{span}`\n') == []


def test_r92_slash_alternatives_after_a_dotted_name(tmp_path):
    text = ('`Engine.read_window/read_topic` `Engine.read_window/gone_member` `docs/x.md`\n')
    assert doc_lines(tmp_path, text) == [missing('symbol', 'Engine.read_window/gone_member')]


def test_r92_real_names():
    assert real_lines('`RecentMonitoring.read_window/read_topic` `RecentMonitoring.read_window/gone_member` '
                      '`docs/monitoring.md`\n') == [missing('symbol', 'RecentMonitoring.read_window/gone_member')]


def test_r93_fixed_words_and_imported_names(tmp_path):
    lines = doc_lines(tmp_path, '`null` `None` `true` `undefined` `NaN` `Jsonb` `Jsonc`\n',
                      {'src/pkg/db.py': 'from psycopg.types.json import Jsonb\n'})
    assert lines == [missing('name', 'Jsonc')]


@pytest.mark.parametrize('span,expected', [
    ('Engine(store, limit=...)', []),
    ('Engine(store, limt=...)', ['Engine(limt=)']),
    ('Threshold(minimum_ratio=2)', []),
    ('Threshold(maximum_ratio=2)', ['Threshold(maximum_ratio=)']),
    ('flexible(anything=1)', []),
    ('Engine(store, limit=', []),
    ('Engine(store, [limit=1)', []),
])
def test_r94_keyword_parameters(tmp_path, span, expected):
    assert doc_lines(tmp_path, f'`{span}`\n') == [missing('parameter', item) for item in expected]


def test_r94_real_names():
    text = ('`QuantitativeAlerts(recent, threshold=...)` `QuantitativeAlerts(recent, treshold=...)` '
            '`VolumeThreshold(minimum_ratio=2)` `QuantitativeAlerts(recent, threshold=`\n')
    assert real_lines(text) == [missing('parameter', 'QuantitativeAlerts(treshold=)')]


def test_r100_examples_readme_is_checked_and_the_proposal_is_not(tmp_path):
    readme = 'examples/curated/jp-kbeauty-tiktok-2026-10-05/README.md'
    tree = Tree(tmp_path / 'repo', {readme: '`tools/gone.py`\n', 'POPOSAL.md': '`tools/gone.py`\n',
                                    'FR.md': '`tools/gone.py`\n', 'implementation-roadmap/a.md': '`tools/gone.py`\n',
                                    '.scratch/AGENTS.md': '`tools/gone.py`\n', 'assets/a.md': '`tools/gone.py`\n',
                                    'README.md': '`tools/gone.py`\n'})
    assert tree.run()[0] == [missing('path', 'tools/gone.py', document='README.md'),
                             missing('path', 'tools/gone.py', document=readme)]


@pytest.mark.parametrize('span,expected', [
    ('b6c71381127b1bc2f4bc779d07902daa863c8c5d3e447e9bcd19d5575391874d', []),
    ('deadbeef', []), ('4bb5cd3', []), ('DEADBEEF00', []),
    ('abcdefg', [('name', 'abcdefg')]), ('abcdef', [('name', 'abcdef')]),
])
def test_r101_hexadecimal_only_spans(tmp_path, span, expected):
    assert doc_lines(tmp_path, f'`{span}`\n') == [missing(k, i) for k, i in expected]


def test_r102_bare_extension_spans_are_paths():
    assert real_lines('`layout.json` `selections.json` `check_docs.py` `KnowledgeAssistant.ask`\n') == [
        missing('path', 'layout.json'), missing('path', 'selections.json')]


def test_r103_table_columns_and_dotted_names(tmp_path):
    text = ('`ingestion_runs.checkpoint` `ingestion_runs.resumed_at` `ingestion_runs.gone_column` '
            '`ingestion_runs.NAME` `ingestion_runs.waiting.code`\n')
    assert doc_lines(tmp_path, text) == [missing('symbol', 'ingestion_runs.NAME'),
                                        missing('table', 'ingestion_runs.gone_column')]


def test_r103_real_names():
    text = '`ingestion_runs.checkpoint` `ingestion_runs.gone_column` `source_observations.coverage.discovery`\n'
    assert real_lines(text) == [missing('table', 'ingestion_runs.gone_column')]


def test_r104_dotted_names_resolve_by_their_parts(tmp_path):
    files = {'src/pkg/a.py': 'alpha = 1\n', 'src/pkg/b.py': 'beta = 2\n', 'src/pkg/c.py': 'gone_member = 3\n'}
    text = ('`alpha.beta` `alpha.beta(1, WINDOW_END)` `alpha.gamma_absent` `GoneClass.method` '
            '`Engine.gone_member`\n')
    assert doc_lines(tmp_path, text, files) == [missing('symbol', 'Engine.gone_member'),
                                               missing('symbol', 'GoneClass.method'),
                                               missing('symbol', 'alpha.gamma_absent')]


def test_r105_module_qualified_names(tmp_path):
    text = ('`pkg.Engine` `pkg.core.check_docs` `pkg.Engine(db, limit=2)` `pkg.Engine(db, no_such_parameter=1)` '
            '`pkg.GoneName` `pkg.gone.thing`\n')
    assert doc_lines(tmp_path, text) == [missing('module', 'pkg.GoneName'), missing('module', 'pkg.gone.thing'),
                                        missing('parameter', 'pkg.Engine(no_such_parameter=)')]


def test_r105_real_names():
    text = ('`smi_costs.UsageAccounting` `smi_assistant.KnowledgeAssistant(db, workspace_id="local")` '
            '`smi_assistant.KnowledgeAssistant(db, no_such_parameter=1)` `smi_assistant.GoneName`\n')
    assert real_lines(text) == [missing('module', 'smi_assistant.GoneName'),
                                missing('parameter', 'smi_assistant.KnowledgeAssistant(no_such_parameter=)')]


def test_r106_test_support_files_are_corpus_and_test_modules_are_not(tmp_path):
    files = {'tests/conftest.py': 'def verification_clock():\n    return "SMI_TEST_CLOCK_BASE"\n',
             'tests/support/clock.py': 'unbound_clock = 1\n', 'tests/test_only.py': 'only_in_test_module = 1\n',
             'tests/client/AGENTS.md': '`only_in_test_module`\n'}
    text = '`verification_clock` `SMI_TEST_CLOCK_BASE` `unbound_clock` `only_in_test_module`\n'
    assert doc_lines(tmp_path, text, files) == [missing('name', 'only_in_test_module')]


def test_r106_real_names():
    assert real_lines('`verification_clock` `SMI_TEST_CLOCK_BASE` `unbound_clock`\n', 'docs/development.md') == []


def test_r147_call_shaped_tokens(tmp_path):
    assert doc_lines(tmp_path, '`UNIQUE(task_id)` `UNIQUE(id)` `gone_function_xyz(1)`\n') == [
        missing('symbol', 'gone_function_xyz(1)')]


def test_r127_a_name_only_in_a_comment_resolves_and_markdown_does_not(tmp_path):
    files = {'src/x.py': '# def old_helper():\n', 'src/y.mjs': '// function other_helper() {}\n',
             'src/z.md': 'markdown_only_helper\n'}
    text = '`old_helper` `other_helper` `markdown_only_helper` `nowhere_helper`\n'
    assert doc_lines(tmp_path, text, files) == [missing('name', 'markdown_only_helper'),
                                               missing('name', 'nowhere_helper')]


def test_r128_unreadable_corpus_files_are_skipped(tmp_path):
    files = {'src/x.py': 'def broken(:\n    broken_name = 1\n', 'src/y.py': b'\xff only_in_bad_file = 1\n',
             'examples/big.json': b'{"huge_name": "' + b'a' * (9 * 1024 * 1024) + b'"}'}
    lines = doc_lines(tmp_path, '`broken_name` `only_in_bad_file` `huge_name`\n', files)
    assert lines == [missing('name', 'huge_name'), missing('name', 'only_in_bad_file')]


def test_r126_prose_without_a_code_span_is_not_examined(tmp_path):
    document = 'src/pkg/AGENTS.md'
    tree = Tree(tmp_path / 'repo', {document: 'Depends on smi_gone for admission.\n\nDepends on `smi_gone`.\n'})
    assert tree.run()[0] == [missing('name', 'smi_gone', 3, document)]


@pytest.mark.parametrize('span,items', [
    ('key=value_absent', ['value_absent']),
    ('check_docs: "absent_value"', ['absent_value']),
    ('absent_key=check_docs', ['absent_key']),
    ("check_docs='check_docs'", []),
    ('check_docs()', []),
    ('absent_call()', ['absent_call']),
])
def test_name_class_key_value_and_empty_call(tmp_path, span, items):
    assert doc_lines(tmp_path, f'`{span}`\n') == [missing('name', item) for item in items]


@pytest.mark.parametrize('span', ['/api/v1/tasks', 'GET /tasks/{id}', 'POST /campaigns', 'https://example.com/a.py',
                                  '~/gone.py', 'tools/check.py --static extra'])
def test_routes_urls_and_home_paths_are_not_examined(tmp_path, span):
    assert doc_lines(tmp_path, f'`{span}`\n') == []


def test_path_trailing_line_number_and_fragment(tmp_path):
    assert doc_lines(tmp_path, '`tools/check.py:12` `docs/x.md#part` `tools/gone.py:3`\n') == [
        missing('path', 'tools/gone.py:3')]


# --- AC2 b: shell fences --------------------------------------------------------------------------

def test_r107_assignment_lines_and_name_prefixes(tmp_path):
    text = ("```bash\nSAMPLE_INGESTION_RUN_ID='REPLACE_WITH_IMPORT_run_id'\n"
            'PYTEST_ADDOPTS="--junitxml=x" uv run --locked python tools/gone.py\nmkdir -p .scratch/evaluation\n```\n')
    assert doc_lines(tmp_path, text) == [missing('command', 'uv run --locked python tools/gone.py', 3)]


def test_r107_name_prefix_in_a_span(tmp_path):
    assert doc_lines(tmp_path, '`PYTEST_ADDOPTS=-q python tools/gone.py` `ABSENT_KEY=check_docs` `A=1`\n') == [
        missing('command', 'python tools/gone.py'), missing('name', 'ABSENT_KEY')]


def test_r108_pipes_lists_comments_and_redirections(tmp_path):
    text = ('```bash\nuv run --locked python tools/check.py --static | grep --color x\n'
            'true && python tools/gone.py\nsmi-ingest migrate # --no-such\n'
            'uv run --locked python tools/check.py --static > out.txt 2>&1\n'
            'python tools/check.py --static; python tools/gone3.py & python tools/check.py --base B || exit 1\n```\n')
    assert doc_lines(tmp_path, text) == [missing('command', 'python tools/gone.py', 3),
                                        missing('command', 'python tools/gone3.py', 6)]


def test_r109_here_document_body_and_console_output(tmp_path):
    text = ("```bash\nuv run --locked python - <<'PY'\npython tools/gone.py\nPY\npython tools/gone2.py\n```\n\n"
            '```console\n$ smi-ingest publish-knowlege\nsmi-ingest publish-knowlege\n```\n')
    assert doc_lines(tmp_path, text) == [missing('command', 'python tools/gone2.py', 5),
                                        missing('command', 'smi-ingest publish-knowlege', 9)]


def test_r109_tab_stripped_here_document(tmp_path):
    text = '```sh\ncat <<-EOF\n\tpython tools/gone.py\n\tEOF\npython tools/gone2.py\n```\n'
    assert doc_lines(tmp_path, text) == [missing('command', 'python tools/gone2.py', 5)]


def test_r110_unsplittable_line_and_trailing_backslash(tmp_path):
    text = '```bash\nsmi-ingest ingest "unterminated --max-requests 5\npython tools/gone.py \\\n```\n'
    assert doc_lines(tmp_path, text) == [missing('command', 'python tools/gone.py', 3)]


@pytest.mark.parametrize('language', ['sh', 'shell', 'zsh', 'BASH', 'Bash title="x"'])
def test_shell_fence_languages(tmp_path, language):
    text = f'```{language}\npython tools/gone.py\n```\n'
    assert doc_lines(tmp_path, text) == [missing('command', 'python tools/gone.py', 2)]


def test_shell_fence_non_command_lines_are_not_examined(tmp_path):
    text = '```bash\ngit status\n# python tools/gone.py\necho `tools/gone.py`\nexport X=1\n```\n'
    assert doc_lines(tmp_path, text) == []


def test_tilde_fence_and_longer_closing_fence(tmp_path):
    text = '~~~bash\npython tools/gone.py\n~~~~\n````text\n```\npython tools/gone2.py\n````\n'
    assert doc_lines(tmp_path, text) == [missing('command', 'python tools/gone.py', 2)]


# --- AC4 commands and options (C3.2) ----------------------------------------------------------------

@pytest.mark.parametrize('span,expected', [
    ('smi-ingest --config PATH COMMAND', []),
    ('smi-ingest --config PATH <command>', []),
    ('smi-ingest --config PATH {command}', []),
    ('smi-ingest --config PATH ...', []),
    ('smi-ingest --config PATH publish-knowlege', [('command', 'smi-ingest --config PATH publish-knowlege')]),
    ('smi-ingest --config pilot.toml migrate', []),
    ('smi-ingest --config=pilot.toml migrate', []),
    ('smi-ingest', []),
    ('smi-review --port 8765', []),
    ('smi-review --no-port', [('option', '--no-port')]),
    ('smi-review --no-schedule-operator', []),
    ('smi-ingest --help', []),
    ('smi-ingest --conf PATH migrate', [('option', '--conf')]),
])
def test_r111_r113_console_scripts(tmp_path, span, expected):
    assert doc_lines(tmp_path, f'`{span}`\n') == [missing(k, i) for k, i in expected]


@pytest.mark.parametrize('span,expected', [
    ('uv run --locked python tools/check.py [--base REV] [--static]', []),
    ('uv run --locked python tools/check.py [--stat]', [('option', '--stat')]),
    ('--maxfail=0 --continue-on-collection-errors', []),
    ('--maxfail=0 --no-such-flag', [('option', '--no-such-flag')]),
    ('--paused/--no-paused', [('option', '--no-paused')]),
    ('--static/--no-stati', [('option', '--no-stati')]),
])
def test_r112_usage_brackets_and_option_spans(tmp_path, span, expected):
    assert doc_lines(tmp_path, f'`{span}`\n') == [missing(k, i) for k, i in expected]


@pytest.mark.parametrize('span,expected', [
    ('smi-ingest set-cost-ceiling --scope-id S --amount 1 --currency USD --period-start T --period-end T --paused', []),
    ('smi-review --no-schedule-operator', []),
    ('smi-ingest --help', []),
    ('smi-review --no-port', [('option', '--no-port')]),
    ('smi-ingest set-cost-ceiling --period-begin T', [('option', '--period-begin')]),
    ('--paused/--no-paused', []),
    ('--paused/--no-pausd', [('option', '--no-pausd')]),
])
def test_r113_static_parser_forms_of_the_real_tree(span, expected):
    assert real_lines(f'`{span}`\n') == [missing(k, i) for k, i in expected]


@pytest.mark.parametrize('span,expected', [
    ('uv run --locked python tools/manage_role_worktrees.py create --layout L --role review --sha X', []),
    ('uv run --locked python tools/manage_role_worktrees.py creat --layout L --role review --sha X',
     [('command', 'uv run --locked python tools/manage_role_worktrees.py creat --layout L --role review --sha X')]),
    ('uv run --locked python tools/accept_role_worktrees.py --layout L --base B --sha X', []),
    ('uv run --locked python tools/accept_role_worktrees.py --layout L --base B --shaa X', [('option', '--shaa')]),
])
def test_r114_imported_parsers_and_positional_choices(span, expected):
    assert real_lines(f'`{span}`\n') == [missing(k, i) for k, i in expected]


@pytest.mark.parametrize('span', [
    'uv run --locked python tools/manage_role_worktrees.py run --layout L --role review --run-id R -- uv run --locked pytest --no-such',
    'smi-ingest --actor a migrate', 'smi-ingest migrate --dsn x',
])
def test_r115_words_after_double_dash_and_option_placement(span):
    assert real_lines(f'`{span}`\n') == []


def test_r116_external_module_needs_an_external_name_entry(tmp_path):
    tree = Tree(tmp_path / 'repo', {'docs/x.md': '`python -m pytest --tb=short` `python -m tools.check`\n',
                                    'tools/__init__.py': ''})
    assert tree.run()[0] == [missing('command', 'python -m pytest --tb=short')]
    tree.write(F.ALLOWLIST, '[[allow]]\ndocument = "docs/x.md"\nkind = "command"\nitem = "python -m pytest --tb=short"\n'
               'category = "external_name"\nreason = "pytest is a third-party module."\n')
    assert tree.run() == ([], 0)


@pytest.mark.parametrize('span,expected', [
    ('uv run --env-file .env smi-ingest migrate --config C', []),
    ('uv run --env-file .env smi-ingest migrate --conf C', [('option', '--conf')]),
    ('uv run --python 3.12 python tools/gone.py', [('command', 'uv run --python 3.12 python tools/gone.py')]),
    ('uv run --locked pytest -q', []),
    ('uv sync --locked', []),
    ('uv run --locked', []),
])
def test_r117_uv_run_prefix(tmp_path, span, expected):
    assert doc_lines(tmp_path, f'`{span}`\n') == [missing(k, i) for k, i in expected]


def test_r117_real_names():
    assert real_lines('`uv run --env-file .env smi-ingest ingest MANIFEST --max-requests 10` '
                      '`uv run --env-file .env smi-ingest ingest MANIFEST --max-request 10`\n') == [
        missing('option', '--max-request')]


def test_r118_keyword_against_several_definitions(tmp_path):
    files = {'src/pkg/one.py': 'class One:\n    def read(self, key, include_synthetic=False):\n        pass\n',
             'src/pkg/two.py': 'class Two:\n    def read(self, key):\n        pass\n'}
    text = '`read(key, include_synthetic=True)` `read(key, no_such_parameter=1)`\n'
    assert doc_lines(tmp_path, text, files) == [missing('parameter', 'read(no_such_parameter=)')]
    files['src/pkg/three.py'] = 'def read(key, **options):\n    pass\n'
    assert doc_lines(tmp_path / 'b', text, files) == []


def test_keyword_not_checked_for_unreadable_parameter_sets(tmp_path):
    files = {'src/pkg/plain.py': 'class Plain:\n    pass\n', 'src/pkg/derived.py': 'from .core import Engine\n\n\n'
             'class Derived(Engine):\n    pass\n'}
    text = '`Plain(anything=1)` `Derived(store, limit=2)` `Derived(store, limitt=2)` `nowhere(x=1)`\n'
    assert doc_lines(tmp_path, text, files) == [missing('parameter', 'Derived(limitt=)'),
                                               missing('symbol', 'nowhere(x=1)')]


def test_dataclass_fields_include_repository_bases(tmp_path):
    files = {'src/pkg/data.py': 'from dataclasses import dataclass\n\n\n@dataclass\nclass Base:\n    first: int\n\n\n'
             '@dataclass\nclass Child(Base):\n    second: int\n'}
    assert doc_lines(tmp_path, '`Child(first=1, second=2)` `Child(third=3)`\n', files) == [
        missing('parameter', 'Child(third=)')]


@pytest.mark.parametrize('span,expected', [
    ('leases/<role>.active.json', []), ('src/**/schema.sql', []), ('src/{pkg,gone}/schema.sql', []),
    ('tools/**/gone.rs', [('path', 'tools/**/gone.rs')]), ('<layout>/sources/review/x.json', []),
    ('{layout}/x.json', []), ('src/**', []), ('**/core.py', []),
])
def test_r119_placeholders_and_double_star(tmp_path, span, expected):
    lines = doc_lines(tmp_path, f'`{span}`\n', {'leases/review.active.json': '{}\n'})
    assert lines == [missing(k, i) for k, i in expected]


def test_r119_placeholder_without_a_matching_file(tmp_path):
    assert doc_lines(tmp_path, '`leases/<role>.active.json`\n') == [missing('path', 'leases/<role>.active.json')]


@pytest.mark.parametrize('span,expected', [
    ('./', []), ('docs/..', []), ('tools/', []), ('src/pkg/', []), ('tools/check.py/', [('path', 'tools/check.py/')]),
    ('.py', []), ('.sh', [('path', '.sh')]), ('src/gone/', [('path', 'src/gone/')]),
])
def test_r120_root_directories_and_suffix_spans(tmp_path, span, expected):
    assert doc_lines(tmp_path, f'`{span}`\n') == [missing(k, i) for k, i in expected]


# --- AC2 a: blocks and delimiters (C1 delimiters) ---------------------------------------------------

def test_r121_unmatched_backtick_stays_inside_its_block(tmp_path):
    text = 'stray ` tick\n\n`tools/gone.py` and `x_absent_name`\n'
    assert doc_lines(tmp_path, text) == [missing('name', 'x_absent_name', 3), missing('path', 'tools/gone.py', 3)]


@pytest.mark.parametrize('boundary', ['# Heading', '- item', '1. item', '| a | b |', '```text\n```'])
def test_block_boundaries_end_an_open_span(tmp_path, boundary):
    text = f'open ` tick\n{boundary}\nthen `tools/gone.py` `\n'
    assert doc_lines(tmp_path, text) == [missing('path', 'tools/gone.py', 2 + boundary.count('\n') + 1)]


def test_r122_fences_in_lists_quotes_and_info_strings(tmp_path):
    text = ('- step\n\n  ```bash\n  python tools/gone.py\n  ```\n\n> ```bash\n> python tools/gone.py\n> ```\n\n'
            '```Bash title="x"\npython tools/gone.py\n```\n\n    indented `tools/gone4.py`\n\n'
            '```python\n`tools/gone5.py`\n')
    assert doc_lines(tmp_path, text) == [missing('command', 'python tools/gone.py', 4),
                                        missing('command', 'python tools/gone.py', 8),
                                        missing('command', 'python tools/gone.py', 12),
                                        missing('path', 'tools/gone4.py', 15)]


def test_r123_span_continued_inside_a_block_quote(tmp_path):
    text = 'a\n\n> Run `uv run --locked python\n> tools/gone.py` now.\n'
    assert doc_lines(tmp_path, text) == [missing('command', 'uv run --locked python tools/gone.py', 3)]


def test_r124_line_ends_and_byte_order_mark(tmp_path):
    first = doc_lines(tmp_path / 'a', 'x\u2028y\x0cz\x85 `tools/gone.py`\n')
    second = doc_lines(tmp_path / 'b', 'one\r\ntwo\r\n`tools/gone.py`\r\n')
    third = doc_lines(tmp_path / 'c', '\ufeff```bash\npython tools/gone.py\n```\n')
    old_mac = doc_lines(tmp_path / 'd', 'one\rtwo\r`tools/gone.py`\r')
    assert first == [missing('path', 'tools/gone.py', 1)]
    assert second == [missing('path', 'tools/gone.py', 3)]
    assert third == [missing('command', 'python tools/gone.py', 2)]
    assert old_mac == [missing('path', 'tools/gone.py', 3)]


def test_r125_link_targets_in_nested_agents_files(tmp_path):
    document = 'src/pkg/AGENTS.md'
    text = ('[x](../gone.md "title")\n[x](<../gone.md>)\n[x](../gone.md#part)\n[x]: ../gone.md\n'
            '[x](https://example.com/a.md)\n[x](../pkg/core.py:3)\n[x](../pkg/c%6Fre.py)\n[x](#local)\n')
    tree = Tree(tmp_path / 'repo', {document: text})
    assert tree.run()[0] == [missing('path', '../gone.md', number, document) for number in (1, 2, 3)]


def test_root_agents_link_targets_are_not_examined(tmp_path):
    tree = Tree(tmp_path / 'repo', {'AGENTS.md': '[x](gone.md)\n', 'docs/AGENTS.md': '[x](gone.md)\n'})
    assert tree.run()[0] == []


def test_erd_entities_must_be_created_tables(tmp_path):
    text = ('```mermaid\nerDiagram\n  ingestion_runs ||--o{ gone_table : has\n  ingestion_runs {\n'
            '    uuid id PK\n  }\n  ProductModel {\n    text name\n  }\n```\n')
    assert doc_lines(tmp_path, text, document='docs/data-model.md') == [
        missing('table', 'gone_table', 3, 'docs/data-model.md')]


# --- AC6 allowlist (C2.1, C2.3, C2.5, C3.1, C3.3, C3.5, C3.6) -------------------------------------

def entry(document='docs/x.md', kind='name', item='pgvector', category='external_name', reason='A third-party extension.',
          **extra):
    values = {'document': document, 'kind': kind, 'item': item, 'category': category, 'reason': reason, **extra}
    body = ''.join(f'{key} = {json.dumps(value) if isinstance(value, str) else value}\n' for key, value in values.items())
    return '[[allow]]\n' + body


def allow_tree(tmp_path, allowlist, documents=None):
    tree = Tree(tmp_path / 'repo', documents or {'docs/x.md': '`pgvector`\n'})
    data = allowlist.encode() if isinstance(allowlist, str) else allowlist
    tree.write(F.ALLOWLIST, data)
    return tree


def invalid_result(tree):
    lines, code = tree.run()
    assert code == 1 and len(lines) == 1 and lines[0].startswith('Invalid docs freshness allowlist: '), lines
    return lines[0]


def test_r19_entry_covers_only_its_document(tmp_path):
    tree = allow_tree(tmp_path, entry(document='docs/a.md'), {'docs/a.md': '`pgvector`\n', 'docs/b.md': '`pgvector`\n'})
    assert tree.run() == ([missing('name', 'pgvector', document='docs/b.md')], 1)


def test_r20_entry_of_another_kind_is_unused(tmp_path):
    tree = allow_tree(tmp_path, entry(document='docs/a.md', kind='path'), {'docs/a.md': '`pgvector`\n'})
    assert tree.run() == ([missing('name', 'pgvector', document='docs/a.md'),
                           'Unused docs freshness allowlist entry: docs/a.md path "pgvector"'], 1)


def test_r21_adding_a_mention_never_removes_a_failure(tmp_path):
    base = '`tools/gone.py` `absent_one`\n'
    before = set(Tree(tmp_path / 'a', {'docs/x.md': base}).run()[0])
    for index, mention in enumerate(['`check_docs`', '`absent_two`', '`tools/check.py`', '`--gone-flag`', '```']):
        after = set(Tree(tmp_path / f'b{index}', {'docs/x.md': base + mention + '\n'}).run()[0])
        assert before <= after


def test_r22_adding_a_matching_entry_removes_exactly_that_failure(tmp_path):
    documents = {'docs/x.md': '`absent_one` `absent_two` `tools/gone.py`\n'}
    before = Tree(tmp_path / 'a', documents).run()[0]
    after = allow_tree(tmp_path / 'b', entry(item='absent_two', category='example'), documents).run()[0]
    assert after == [line for line in before if line != missing('name', 'absent_two')]


def test_r23_entry_whose_item_now_resolves_is_unused(tmp_path):
    tree = allow_tree(tmp_path, entry(item='check_docs', category='history'), {'docs/x.md': '`check_docs`\n'})
    assert tree.run() == (['Unused docs freshness allowlist entry: docs/x.md name "check_docs"'], 1)


def test_r26_missing_allowlist_gives_no_exemptions(tmp_path):
    assert Tree(tmp_path / 'repo', {'docs/x.md': '`pgvector`\n'}).run() == ([missing('name', 'pgvector')], 1)


def test_r32_deeply_nested_inline_tables(tmp_path):
    nested = 'a = ' + '{b = ' * 10000 + '1' + '}' * 10000 + '\n'
    invalid_result(allow_tree(tmp_path, nested))


@pytest.mark.parametrize('digits', [5000, 4301])
def test_r39_very_large_integer(tmp_path, digits):
    invalid_result(allow_tree(tmp_path, entry().replace('reason = "A third-party extension."', 'reason = 1' + '0' * digits)))


def test_r46_empty_allowlist_is_valid(tmp_path):
    assert allow_tree(tmp_path, '').run() == ([missing('name', 'pgvector')], 1)


@pytest.mark.parametrize('text', [
    '[[allow]]\ndocument = "docs/x.md"\nkind = "name"\nitem = "pgvector"\ncategory = "external_name"\n',
    entry(reason=''), entry(reason='   '), entry(reason='x' * 501), entry().replace('"A third-party extension."', '5'),
    entry(line=3), entry(kind='thing'), entry(kind='Name'), 'allow = 1\n', 'allow = [1]\n', 'other = 1\n',
    entry().replace('document = "docs/x.md"', 'document = 1'),
])
def test_r47_invalid_entries(tmp_path, text):
    invalid_result(allow_tree(tmp_path, text))


def test_r47_reason_of_exactly_500_characters_is_valid(tmp_path):
    assert allow_tree(tmp_path, entry(reason='x' * 500)).run() == ([], 0)


@pytest.mark.parametrize('text', [entry().replace('kind = "name"\n', 'kind = "name"\nkind = "path"\n'), entry() + entry()])
def test_r48_duplicate_key_and_identical_entries(tmp_path, text):
    invalid_result(allow_tree(tmp_path, text))


@pytest.mark.parametrize('data', [b'\xef\xbb\xbf' + entry().encode(), entry().encode() + b'# \xff\n'])
def test_r49_byte_order_mark_and_invalid_utf8(tmp_path, data):
    invalid_result(allow_tree(tmp_path, data))


def test_r51_allowlist_larger_than_one_mebibyte(tmp_path):
    invalid_result(allow_tree(tmp_path, entry() + '#' * (1024 * 1024) + '\n'))
    exact = entry()
    exact += '#' * (1024 * 1024 - len(exact) - 1) + '\n'
    assert allow_tree(tmp_path / 'b', exact).run() == ([], 0)


def test_r95_categories(tmp_path):
    no_category = entry().replace('category = "external_name"\n', '')
    invalid_result(allow_tree(tmp_path / 'a', no_category))
    invalid_result(allow_tree(tmp_path / 'b', entry(category='misc')))
    documents = {'docs/x.md': ''.join(f'`absent_{index}`\n' for index in range(5))}
    text = ''.join(entry(item=f'absent_{index}', category=category) for index, category in enumerate(F.CATEGORIES))
    assert allow_tree(tmp_path / 'c', text, documents).run() == ([], 0)


def test_r133_entry_exempts_every_line_and_reason_and_path_rules(tmp_path):
    tree = allow_tree(tmp_path / 'a', entry(), {'docs/x.md': 'a\n\n`pgvector`\n' + 'b\n' * 5 + '\n`pgvector`\n'})
    assert tree.run() == ([], 0)
    directory = Tree(tmp_path / 'b', {'docs/x.md': '`pgvector`\n'})
    (directory.path / F.ALLOWLIST).mkdir(parents=True)
    invalid_result(directory)
    unreadable = allow_tree(tmp_path / 'c', entry())
    (unreadable.path / F.ALLOWLIST).chmod(0)
    try:
        invalid_result(unreadable)
    finally:
        (unreadable.path / F.ALLOWLIST).chmod(stat.S_IRUSR | stat.S_IWUSR)
    for reason in ('​', ' ', '---'):
        invalid_result(allow_tree(tmp_path / f'r{ord(reason[0])}', entry(reason=reason)))
    assert allow_tree(tmp_path / 'x', entry(reason='x')).run() == ([], 0)


def test_invalid_allowlist_hides_freshness_failures(tmp_path):
    tree = allow_tree(tmp_path, entry(kind='thing'), {'docs/x.md': '`absent_name` `tools/gone.py`\n'})
    assert invalid_result(tree)


def test_r83_refusal_leaves_the_tree_byte_identical(tmp_path):
    tree = allow_tree(tmp_path, entry(kind='thing'))
    before = snapshot(tree.path)
    invalid_result(tree)
    assert snapshot(tree.path) == before


def snapshot(root):
    found = {}
    for path in sorted(root.rglob('*')):
        relative = path.relative_to(root).as_posix()
        if relative.startswith('.git/') and relative != '.git/index':
            continue
        info = os.lstat(path)
        found[relative] = (info.st_mode, os.readlink(path) if path.is_symlink() else
                           path.read_bytes() if path.is_file() else None)
    return found


# --- AC7 bounds and document reading ------------------------------------------------------------------

def test_r25_document_larger_than_eight_mebibytes(tmp_path):
    tree = Tree(tmp_path / 'repo', {'docs/x.md': b'a' * (8 * 1024 * 1024 + 1), 'docs/y.md': '`absent_name`\n'})
    assert tree.run() == (['Document too large for freshness check: docs/x.md',
                           missing('name', 'absent_name', document='docs/y.md')], 1)
    assert Tree(tmp_path / 'b', {'docs/x.md': b'a' * (8 * 1024 * 1024)}).run() == ([], 0)


def test_r50_document_that_is_not_utf8(tmp_path):
    assert Tree(tmp_path / 'repo', {'docs/x.md': b'`tools/gone.py` \xff\n'}).run() == (
        ['Unreadable document for freshness check: docs/x.md'], 1)


def test_r129_absent_special_and_directory_documents(tmp_path):
    tree = Tree(tmp_path / 'repo', {'docs/x.md': '`absent_x`\n', 'docs/z.md/inner.txt': 'x\n', 'docs/w.md': '`absent_w`\n'})
    (tree.path / 'docs/y.md').symlink_to('/dev/zero')
    tree.add()
    (tree.path / 'docs/x.md').unlink()
    assert tree.run() == ([missing('name', 'absent_w', document='docs/w.md')], 1)


def _cpu(function):
    best = None
    for _ in range(3):
        start = time.process_time()
        function()
        elapsed = time.process_time() - start
        best = elapsed if best is None else min(best, elapsed)
    return best


@pytest.mark.parametrize('unit', [
    'Text `check_docs` and `tools/check.py` with `absent_name` and `Engine.read_window`.\n',
    '` ' * 40 + '\n',
    'a ``` b `` c ` d\n',
    '```bash\npython tools/check.py --static | grep x && smi-ingest migrate\n```\n',
    '\\` \\\\` ' * 20 + '\n',
])
def test_r52_run_time_is_linear_in_document_size(tmp_path, unit):
    tree = Tree(tmp_path / 'repo', {'docs/seed.md': '`check_docs`\n'})
    resolver = F.Resolver(tree.path, F.read_listing(tree.path))
    small = unit * (1024 * 1024 // len(unit))
    large = small + small
    F.check_document(resolver, 'docs/x.md', unit)
    ratio = _cpu(lambda: F.check_document(resolver, 'docs/x.md', large)) / max(
        _cpu(lambda: F.check_document(resolver, 'docs/x.md', small)), 1e-6)
    assert ratio <= 3


# --- AC5 output, AC1 entry points ---------------------------------------------------------------------

def test_output_is_sorted_and_deduplicated(tmp_path):
    text = '`absent_b` `absent_a` `absent_a`\n' + 'x\n' * 8 + '`absent_c`\n`absent_c`\n'
    tree = Tree(tmp_path / 'repo', {'docs/x.md': text, 'docs/a.md': '`absent_z`\n', 'README.md': '`absent_r`\n'})
    assert tree.run()[0] == [missing('name', 'absent_r', document='README.md'),
                             missing('name', 'absent_z', document='docs/a.md'),
                             missing('name', 'absent_a'), missing('name', 'absent_b'),
                             missing('name', 'absent_c', 10), missing('name', 'absent_c', 11)]


def installed_tree(tmp_path, extra=None):
    files = {'README.md': '# Readme\n', 'GLOSSARY.md': '# Glossary\n', 'AGENTS.md': '# Agents\n',
             'docs/data-model.md': '```mermaid\nerDiagram\n ingestion_runs {\n int id PK\n }\n```\n'}
    files.update(extra or {})
    tree = Tree(tmp_path / 'repo', files)
    (tree.path / 'CLAUDE.md').symlink_to('AGENTS.md')
    tree.copy_tools()
    tree.add()
    return tree


def launch(tree, script='check_docs.py', *args, cwd=None, **environment):
    env = git_environment(**environment)
    return subprocess.run([sys.executable, str(tree.path / 'tools' / script), *args], cwd=cwd or tree.path,
                          env=env, capture_output=True, text=True, check=False)


INSTALLED = 'Documentation links, physical ERD coverage and instruction symlinks passed.'


def test_r132_both_checks_always_run_in_order(tmp_path):
    both = launch(installed_tree(tmp_path / 'a', {'README.md': '[x](docs/gone.md) `tools/gone.py`\n'}))
    assert (both.returncode, both.stdout) == (1, 'Broken link in README.md: docs/gone.md\n'
                                              + missing('path', 'tools/gone.py', document='README.md') + '\n')
    freshness_only = launch(installed_tree(tmp_path / 'b', {'docs/x.md': '`absent_name`\n'}))
    assert (freshness_only.returncode, freshness_only.stdout) == (1, INSTALLED + '\n' + missing('name', 'absent_name') + '\n')
    installed_only = launch(installed_tree(tmp_path / 'c', {'README.md': '[x](docs/gone.md)\n'}))
    assert (installed_only.returncode, installed_only.stdout) == (1, 'Broken link in README.md: docs/gone.md\n'
                                                                  + F.PASSED + '\n')
    passed = launch(installed_tree(tmp_path / 'd'))
    assert (passed.returncode, passed.stdout, passed.stderr) == (0, INSTALLED + '\n' + F.PASSED + '\n', '')
    tree = installed_tree(tmp_path / 'e')
    tree.write(F.ALLOWLIST, entry(kind='thing'))
    invalid = launch(tree)
    assert invalid.returncode == 1 and invalid.stdout.startswith(INSTALLED + '\nInvalid docs freshness allowlist: ')


def test_r132_line_numbers_sort_as_numbers(tmp_path):
    lines = Tree(tmp_path / 'repo', {'docs/x.md': 'x\n' * 8 + '`absent_b`\n`absent_a`\n'}).run()[0]
    assert lines == [missing('name', 'absent_b', 9), missing('name', 'absent_a', 10)]


def test_r134_check_docs_loads_from_its_file_location(tmp_path, capsys):
    tree = installed_tree(tmp_path, {'docs/x.md': '`absent_name`\n'})
    name = 'h3_check_docs_copy'
    spec = importlib.util.spec_from_file_location(name, tree.path / 'tools/check_docs.py')
    module = importlib.util.module_from_spec(spec)
    path_before = list(sys.path)
    sys.path[:] = [entry for entry in sys.path if Path(entry or '.').resolve() != (ROOT / 'tools').resolve()]
    try:
        spec.loader.exec_module(module)
        assert module.check_docs(tree.path) == []
        assert module.main() == 1
    finally:
        sys.path[:] = path_before
    assert capsys.readouterr().out == INSTALLED + '\n' + missing('name', 'absent_name') + '\n'


def test_r134_scripts_from_another_working_directory(tmp_path):
    tree = installed_tree(tmp_path / 'repo', {'docs/x.md': '`absent_name`\n'})
    other = tmp_path / 'elsewhere'
    other.mkdir()
    for script in ('check_docs.py', 'docs_freshness.py'):
        assert launch(tree, script, cwd=other).stdout == launch(tree, script).stdout
    assert launch(tree, 'docs_freshness.py').stdout == missing('name', 'absent_name') + '\n'


@pytest.mark.parametrize('arguments', [['--static'], ['x'], ['--he']])
def test_freshness_script_takes_no_arguments(tmp_path, arguments):
    result = launch(installed_tree(tmp_path), 'docs_freshness.py', *arguments)
    assert result.returncode == 2 and 'usage:' in result.stderr and result.stdout == ''


def test_r131_unencodable_output_and_nonprintable_names(tmp_path):
    tree = installed_tree(tmp_path, {'docs/a\nb.md': '`absent_name`\n',
                                     'docs/x.md': '`docs/café.md`\n`python tools/gone \u009f‮.py`\n'})
    result = launch(tree, 'docs_freshness.py', PYTHONIOENCODING='ascii')
    assert result.returncode == 1 and 'Traceback' not in result.stderr
    assert result.stdout.splitlines() == [
        'Missing name in "docs/a\\nb.md":1: "absent_name"',
        'Missing path in docs/x.md:1: "docs/caf\\xe9.md"',
        'Missing command in docs/x.md:2: "python tools/gone\\u2028\\u009f\\u202e.py"']


@pytest.mark.parametrize('text,expected', [
    ('a\x7fb', '"a\\u007fb"'), ('a\U0001F600b', '"a\U0001F600b"'), ('a\U000E0001b', '"a\\udb40\\udc01b"'),
    ('tab\tx', '"tab\\tx"'), ('a​b', '"a\\u200bb"'),
])
def test_item_encoding_escapes_nonprintable_characters(text, expected):
    assert F.encode(text) == expected


# --- AC9 read-only and work tree (C6.2, C7) -----------------------------------------------------------

def test_r82_clean_run_writes_nothing_and_connects_nowhere(tmp_path, monkeypatch):
    import socket
    tree = Tree(tmp_path / 'repo', {'docs/x.md': '`tools/check.py` `check_docs`\n', 'notes.txt': 'untracked\n'})
    before = snapshot(tree.path)
    launched = []
    real_run = subprocess.run

    def spy(command, *args, **kwargs):
        launched.append(list(command))
        return real_run(command, *args, **kwargs)

    def refuse(*args, **kwargs):
        raise AssertionError('network or database connection')

    monkeypatch.setattr(F.subprocess, 'run', spy)
    monkeypatch.setattr(socket.socket, 'connect', refuse)
    assert tree.run() == ([], 0)
    assert all(command[:2] == ['git', 'ls-files'] for command in launched) and launched
    assert snapshot(tree.path) == before


def test_r87_git_missing_from_path(tmp_path):
    tree = installed_tree(tmp_path, {'docs/x.md': '`check_docs`\n'})
    empty = tmp_path / 'empty-bin'
    empty.mkdir()
    result = launch(tree, 'docs_freshness.py', PATH=str(empty))
    assert (result.returncode, result.stdout) == (1, F.NOT_GIT + '\n')
    assert launch(tree, 'docs_freshness.py').stdout == F.PASSED + '\n'


def test_r130_work_tree_root_and_inherited_git_variables(tmp_path):
    outer = Tree(tmp_path / 'outer', {'docs/x.md': '`absent_outer`\n'})
    tree = installed_tree(tmp_path / 'inner', {'docs/x.md': '`absent_name`\n'})
    clean = launch(tree, 'docs_freshness.py')
    copied = outer.path / 'copy'
    shutil.copytree(tree.path, copied, symlinks=True, ignore=shutil.ignore_patterns('.git'))
    no_git = subprocess.run([sys.executable, str(copied / 'tools/docs_freshness.py')], capture_output=True, text=True,
                            env=git_environment(), check=False)
    assert (no_git.returncode, no_git.stdout) == (1, F.NOT_GIT + '\n')
    other = {'GIT_DIR': str(outer.path / '.git'), 'GIT_WORK_TREE': str(outer.path),
             'GIT_INDEX_FILE': str(outer.path / '.git/index')}
    assert launch(tree, 'docs_freshness.py', **other).stdout == clean.stdout
    assert launch(tree, 'docs_freshness.py', cwd=tmp_path).stdout == clean.stdout
    assert clean.stdout == missing('name', 'absent_name') + '\n'


def test_r85_foreign_virtual_environment(tmp_path):
    tree = installed_tree(tmp_path / 'repo', {'docs/x.md': '`absent_name`\n'})
    foreign = tmp_path / 'foreign'
    (foreign / 'bin').mkdir(parents=True)
    for name in ('python', 'python3', 'uv'):
        shim = foreign / 'bin' / name
        shim.write_text('#!/bin/sh\nexit 97\n')
        shim.chmod(0o755)
    result = launch(tree, 'check_docs.py', VIRTUAL_ENV=str(foreign), PATH=f'{foreign / "bin"}{os.pathsep}{os.environ["PATH"]}')
    assert (result.returncode, result.stdout) == (1, INSTALLED + '\n' + missing('name', 'absent_name') + '\n')


def test_r86_tool_exported_variables(tmp_path):
    tree = installed_tree(tmp_path, {'docs/x.md': '`absent_name`\n'})
    result = launch(tree, 'check_docs.py', SMI_CHECK_BASE='0' * 40, PYTEST_ADDOPTS='-p no:cacheprovider',
                    PYTHONPYCACHEPREFIX=str(tmp_path / 'pycache'))
    assert (result.returncode, result.stdout) == (1, INSTALLED + '\n' + missing('name', 'absent_name') + '\n')


def test_r88_success_writes_nothing_to_stderr(tmp_path):
    result = launch(installed_tree(tmp_path), 'docs_freshness.py')
    assert (result.returncode, result.stdout, result.stderr) == (0, F.PASSED + '\n', '')


def test_r91_sparse_projection_equals_full_checkout(tmp_path):
    tree = Tree(tmp_path / 'full', {'docs/x.md': '`.scratch/pilot-roadmap/orchestration-state.md` `absent_name`\n',
                                    '.scratch/pilot-roadmap/orchestration-state.md': '# State\n'})
    head = tree.commit()
    sparse = tmp_path / 'sparse'
    git(tmp_path, 'clone', '-q', '--no-checkout', str(tree.path), str(sparse))
    git(sparse, 'sparse-checkout', 'set', '--no-cone', '/docs/', '/src/', '/tools/', '/pyproject.toml')
    git(sparse, 'checkout', '-q', '--detach', head)
    assert not (sparse / '.scratch/pilot-roadmap/orchestration-state.md').exists()
    assert F.run(sparse) == tree.run() == ([missing('name', 'absent_name')], 1)


def test_r99_ci_style_detached_checkouts(tmp_path):
    origin = Tree(tmp_path / 'origin', {'docs/x.md': '`absent_name` `tools/check.py`\n'})
    base = origin.commit()
    git(origin.path, 'checkout', '-q', '-b', 'feature')
    origin.write('docs/y.md', '`tools/gone.py`\n')
    feature = origin.commit()
    writer = origin.run()
    push = tmp_path / 'push'
    git(tmp_path, 'clone', '-q', '--no-local', str(origin.path), str(push))
    git(push, 'checkout', '-q', '--detach', feature)
    assert F.run(push) == writer
    pull = tmp_path / 'pull'
    git(tmp_path, 'clone', '-q', '--no-local', str(origin.path), str(pull))
    git(pull, 'checkout', '-q', '--detach', base)
    git(pull, 'merge', '-q', '--no-ff', '--no-edit', feature)
    merge = git(pull, 'rev-parse', 'HEAD').strip()
    git(pull, 'checkout', '-q', '--detach', merge)
    writer_of_merge = tmp_path / 'writer-merge'
    git(pull, 'worktree', 'add', '-q', '--detach', str(writer_of_merge), merge)
    assert F.run(pull) == F.run(writer_of_merge) == writer


# --- AC1 stages (C6.1) -----------------------------------------------------------------------------------

def test_r84_shared_check_stages_are_unchanged_and_docs_failure_stops(monkeypatch):
    from types import SimpleNamespace
    import tools.check as checks
    from tools.h1.evidence import STAGES
    assert STAGES == ('guard', 'lint', 'types', 'imports', 'docs', 'client_catalog', 'node', 'database', 'python', 'coverage')
    seen = []

    def run(self, stage, command, cwd=None):
        seen.append((stage, command[-1]))
        return 1 if stage == 'docs' else 0

    monkeypatch.setattr(checks, 'inspect', lambda *args: SimpleNamespace(base='b', head='h', violations=[], exit_code=0))
    monkeypatch.setattr(checks.Runner, 'run', run)
    assert checks.main(['--static']) == 1
    assert seen == [('lint', 'tools'), ('types', 'b'), ('imports', checks.imports_command()[-1]), ('docs', str(ROOT / 'tools/check_docs.py'))]


def test_r80_installed_check_docs_result_is_unchanged(tmp_path):
    spec = importlib.util.spec_from_file_location('h3_installed_check_docs', CHECK_DOCS)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    tree = installed_tree(tmp_path, {'README.md': '[Missing](docs/missing.md)\n'})
    (tree.path / 'CLAUDE.md').unlink()
    assert module.check_docs(tree.path) == ['Broken link in README.md: docs/missing.md',
                                            'Expected relative CLAUDE.md -> AGENTS.md beside AGENTS.md']


# --- AC8 real tree, AC16 docs, AC17 protected paths ------------------------------------------------------

def test_r90_real_tree_passes_with_a_bounded_categorized_allowlist():
    result = subprocess.run([sys.executable, str(CHECK_DOCS)], cwd=ROOT, env=git_environment(), capture_output=True,
                            text=True, check=False)
    assert (result.returncode, result.stdout) == (0, INSTALLED + '\n' + F.PASSED + '\n'), result.stdout
    entries = __import__('tomllib').loads((ROOT / F.ALLOWLIST).read_text())['allow']
    assert 0 < len(entries) <= 100
    assert all(item['category'] in F.CATEGORIES for item in entries)


def test_r56_development_guide_describes_the_freshness_check():
    text = (ROOT / 'docs/development.md').read_text()
    step = next(line for line in text.splitlines() if line.startswith('3. '))
    assert all(word in step for word in ('links', 'ERD', 'symlinks', 'freshness'))
    assert '`uv run --locked python tools/docs_freshness.py`' in text
    assert all(category in text for category in F.CATEGORIES)
    for path in ('tools/docs_freshness.py', 'tools/docs_freshness_allowlist.toml',
                 'tools/registry_literal_exceptions.toml', 'tools/generate_client_registry.py'):
        assert f'`{path}`' in text


PROTECTED_BASELINE = ('tests/conftest.py', 'conftest.py', 'tools/check.py', 'tools/check_docs.py', 'tools/check_client.mjs',
                      'tools/check_test_integrity.py', 'tools/check_record.py', 'tools/check_approvals.json',
                      'tools/package.json', 'tools/package-lock.json', 'tools/h1/guard.py', '.github/workflows/checks.yml',
                      'AGENTS.md', 'src/x/CLAUDE.md', '.claude/settings.json', '.codex/config.toml', '.cursor/rules/a.mdc',
                      '.agents/skills/a/SKILL.md', '.gitignore', 'pytest.ini', 'setup.cfg', 'ruff.toml',
                      '.scratch/pilot-roadmap/holdout/a.py', '.scratch/pilot-roadmap/harness/review.md')
NEW_PROTECTED = ('tools/docs_freshness.py', 'tools/docs_freshness_allowlist.toml', 'tools/registry_literal_exceptions.toml',
                 'tools/generate_client_registry.py')
NOT_PROTECTED = ('src/smi_review/static/client/registry.mjs', 'tools/operational_quality.py', 'tools/docs_freshness.pyc',
                 'tools/docs/freshness.py', 'docs/development.md', 'src/smi_costs/registry.py', 'tests/test_x.py')


def test_r98_protected_path_list():
    from tools.h1.git_inputs import protected
    assert all(protected(path) for path in PROTECTED_BASELINE + NEW_PROTECTED)
    assert all(protected(path.upper()) for path in NEW_PROTECTED)
    assert not any(protected(path) for path in NOT_PROTECTED)


@pytest.mark.parametrize('path', NEW_PROTECTED + ('src/smi_review/static/client/registry.mjs',))
def test_r98_guard_reports_protected_change(tmp_path, path):
    if str(ROOT / 'tests') not in sys.path:
        sys.path.insert(0, str(ROOT / 'tests'))
    from h1_support import Repo
    from tools.h1.guard import inspect
    repo = Repo(tmp_path / 'repo', {'README.md': 'base\n', path: 'before\n'})
    repo.write(path, 'after\n')
    rules = [(violation.path, violation.rule) for violation in inspect(repo.path, repo.base).violations]
    assert rules == ([] if path.endswith('registry.mjs') else [(path, 'PROTECTED_CHANGE')])


R149_DOCUMENT = '`gone_helper_xyz` `--no-such-flag`\n'
R149_ENTRIES = (entry(kind='name', item='gone_helper_xyz', category='history', reason='Removed earlier.')
                + entry(kind='option', item='--no-such-flag', category='history', reason='Removed earlier.'))


def test_r149_allowlist_text_does_not_resolve_its_own_items(tmp_path):
    tree = allow_tree(tmp_path, R149_ENTRIES, {'docs/x.md': R149_DOCUMENT})
    assert tree.run() == ([], 0)


def test_r149_words_of_a_reason_resolve_nothing(tmp_path):
    allowlist = entry(kind='name', item='gone_helper_xyz', category='history',
                      reason='Replaced by other_absent_name earlier.')
    tree = allow_tree(tmp_path, allowlist, {'docs/x.md': R149_DOCUMENT + '`other_absent_name`\n'})
    lines, code = tree.run()
    assert sorted(lines) == sorted([missing('option', '--no-such-flag'), missing('name', 'other_absent_name', 2)])
    assert code == 1 and not [line for line in lines if line.startswith('Unused')]


def test_r149_allowlist_path_span_resolves_because_the_file_stays_listed(tmp_path):
    tree = allow_tree(tmp_path, R149_ENTRIES, {'docs/x.md': R149_DOCUMENT + '`tools/docs_freshness_allowlist.toml`\n'})
    assert F.ALLOWLIST in F.read_listing(tree.path).files
    assert tree.run() == ([], 0)


def test_r149_a_copy_of_the_allowlist_text_at_another_path_is_corpus_text(tmp_path):
    tree = allow_tree(tmp_path, R149_ENTRIES, {'docs/x.md': R149_DOCUMENT})
    tree.write('tools/copy.toml', R149_ENTRIES)
    lines, code = tree.run()
    assert sorted(lines) == sorted(['Unused docs freshness allowlist entry: docs/x.md name "gone_helper_xyz"',
                                    'Unused docs freshness allowlist entry: docs/x.md option "--no-such-flag"'])
    assert code == 1


def test_r149_development_guide_states_that_the_allowlist_is_not_source_text():
    """AC16 and constraint 44."""
    text = ' '.join((ROOT / 'docs/development.md').read_text().split())
    assert ('The allowlist file `tools/docs_freshness_allowlist.toml` is never part of the source text' in text
            and 'It stays in the repository listing' in text)


# --- H3 review round 1 corrections ---------------------------------------------------------------------

C1_ENTRY = ("import argparse\np = argparse.ArgumentParser()\ns = p.add_subparsers()\nb = s.add_parser('build')\n"
            "b.add_argument('--enabled', action='store_true')\n")


@pytest.mark.parametrize('entry_path', ['tools/build.py', 'examples/build.py', 'tests/support/build.py',
                                        'tools/build-tool.py', 'scripts/build.py', 'src/pkg/my-cli.py',
                                        'tests/test_cli.py'])
def test_c1_entry_parser_is_read_for_any_listed_script(tmp_path, entry_path):
    """AC4 Command, constraint 24: the listed entry file gives its parser facts wherever it is."""
    text = f'`python {entry_path} gone`\n\n`python {entry_path} --foreign`\n\n`python {entry_path} build --enabled`\n'
    tree = Tree(tmp_path / 'repo', {entry_path: C1_ENTRY, 'tools/other.py': (
        "import argparse\nargparse.ArgumentParser().add_argument('--foreign')\n"), 'docs/x.md': text})
    assert tree.run() == ([missing('command', f'python {entry_path} gone', 1), missing('option', '--foreign', 3)], 1)


@pytest.mark.parametrize('data', [b'def broken(:\n', b'\xff\xfe' + C1_ENTRY.encode()])
def test_c1_unreadable_entry_outside_the_modules_gives_no_facts(tmp_path, data):
    text = '`python examples/build.py gone`\n\n`python examples/build.py --enabled`\n'
    tree = Tree(tmp_path / 'repo', {'examples/build.py': data, 'tools/other.py': 'OPTION = "--enabled"\n',
                                    'docs/x.md': text})
    assert tree.run() == ([], 0)


def test_c1_imports_of_an_outside_entry_resolve_only_to_src_and_tools(tmp_path):
    entry_text = C1_ENTRY + 'import helper\nimport tools.more\n'
    text = '`python examples/build.py extra`\n\n`python examples/build.py more`\n'
    tree = Tree(tmp_path / 'repo', {
        'examples/build.py': entry_text,
        'examples/helper.py': "import argparse\nargparse.ArgumentParser().add_subparsers().add_parser('extra')\n",
        'tools/more.py': "import argparse\nargparse.ArgumentParser().add_subparsers().add_parser('more')\n",
        'docs/x.md': text})
    assert tree.run() == ([missing('command', 'python examples/build.py extra', 1)], 1)


@pytest.mark.parametrize('body,expected', [
    (['cat <<EOF', ' EOF', 'python tools/gone.py', 'EOF'], []),
    (['cat <<EOF', 'EOF ', 'python tools/gone.py', 'EOF'], []),
    (['cat <<EOF', '\tEOF', 'python tools/gone.py', 'EOF'], []),
    (['cat <<-EOF', ' EOF', 'python tools/gone.py', 'EOF'], []),
    (["cat <<' EOF '", 'body', ' EOF ', 'python tools/gone.py'], [missing('command', 'python tools/gone.py', 5)]),
], ids=['leading-space', 'trailing-space', 'leading-tab', 'dash-leading-space', 'quoted-spaces'])
def test_c2_here_document_ends_only_at_an_exact_delimiter_line(tmp_path, body, expected):
    """AC2(b), constraint 23: only the exact delimiter word ends the body; <<- removes leading tabs only."""
    assert doc_lines(tmp_path, '```sh\n' + '\n'.join(body) + '\n```\n') == expected


C4_DOCUMENT = ('```mermaid\nerDiagram\n  phantom_table {\n    text id\n  }\n```\n\n'
               '`phantom_table.id`\n\n`phantom_table.gone_col`\n')


@pytest.mark.parametrize('sql_path,expected', [
    ('src/pkg/old_schema.sql', [missing('table', 'phantom_table', 3, 'docs/data-model.md'),
                                missing('symbol', 'phantom_table.gone_col', 10, 'docs/data-model.md')]),
    ('src/pkg/legacy-schema.sql', [missing('table', 'phantom_table', 3, 'docs/data-model.md'),
                                   missing('symbol', 'phantom_table.gone_col', 10, 'docs/data-model.md')]),
    ('src/pkg/schema.sql', [missing('table', 'phantom_table.gone_col', 10, 'docs/data-model.md')]),
])
def test_c4_only_files_named_schema_sql_define_tables(tmp_path, sql_path, expected):
    """AC4 ERD entity and Symbol (ii): a schema file has the basename schema.sql exactly."""
    lines = doc_lines(tmp_path, C4_DOCUMENT, {sql_path: 'CREATE TABLE phantom_table (id TEXT);\n'},
                      document='docs/data-model.md')
    assert lines == expected


def c5_chain(depth: int) -> str:
    """An ordinary class chain C0..C<depth-1> and a dataclass chain D0..D<depth-1>, each class with one base."""
    lines = ['from dataclasses import dataclass', '', '', 'class C0:', '    present = 1', '',
             '    def __init__(self, accepted=1):', '        pass', '']
    lines += [f'class C{index}(C{index - 1}):\n    pass\n' for index in range(1, depth)]
    lines += ['@dataclass', 'class D0:', '    accepted: int = 1', '']
    lines += [f'@dataclass\nclass D{index}(D{index - 1}):\n    pass\n' for index in range(1, depth)]
    return '\n'.join(lines)


def test_c5_deep_inheritance_resolves_without_traceback(tmp_path):
    """AC4 Symbol (i), keyword rule and AC5: a 1,100-deep base chain resolves through Tree.run()."""
    text = ('`C1099.present`\n\n`C1099(accepted=1)`\n\n`D1099(accepted=1)`\n\n'
            '`C1099.absent_member`\n\n`C1099(rejected=1)`\n')
    tree = Tree(tmp_path / 'repo', {'src/pkg/chain.py': c5_chain(1100), 'docs/x.md': text})
    assert tree.run() == ([missing('symbol', 'C1099.absent_member', 7), missing('parameter', 'C1099(rejected=)', 9)],
                          1)


def _c5_reference(graph):
    """The recursive base walk before R1-C5, over (name, bases, members, init, dataclass, fields) definitions."""
    infos = [dict(zip(('name', 'bases', 'members', 'init', 'dataclass', 'fields'), item)) for item in graph]
    by_name = {}
    for info in infos:
        by_name.setdefault(info['name'], []).append(info)

    def members(info, seen):
        if id(info) in seen:
            return set()
        seen.add(id(info))
        found = set(info['members'])
        for base in info['bases']:
            for base_info in by_name.get(base, []):
                found |= members(base_info, seen)
        return found

    def parameters(info, seen):
        if id(info) in seen:
            return None
        seen.add(id(info))
        if info['init'] is not None:
            return info['init']
        if info['dataclass']:
            fields = set(info['fields'])
            for base in info['bases']:
                for base_info in by_name.get(base, []):
                    inherited = parameters(base_info, seen) if base_info['dataclass'] else None
                    if inherited:
                        fields |= inherited[0]
            return frozenset(fields), False
        for base in info['bases']:
            for base_info in by_name.get(base, []):
                inherited = parameters(base_info, seen)
                if inherited is not None:
                    return inherited
        return None

    return by_name, members, parameters


def _c5_random_graph(seed):
    import random
    chooser = random.Random(seed)
    names = [f'G{index}' for index in range(10)]
    graph = []
    for name in names:
        for _ in range(chooser.choice((1, 1, 2))):
            bases = chooser.sample(names, chooser.choice((0, 1, 1, 2, 3)))
            fields = frozenset(chooser.sample(['p0', 'p1', 'p2', 'p3'], chooser.randint(0, 2)))
            init = chooser.choice((None, None, (frozenset(chooser.sample(['p0', 'p1', 'p2', 'p3'], 2)), False),
                                   (frozenset(['p0']), True)))
            plain = frozenset(chooser.sample(['m0', 'm1', 'm2', 'm3'], chooser.randint(0, 2)))
            members = plain | fields | ({'__init__'} if init else set())
            graph.append((name, bases, members, init, chooser.random() < 0.5, fields))
    return graph


def _c5_source(definitions):
    lines = ['from dataclasses import dataclass', '']
    for name, bases, members, init, dataclass, fields in definitions:
        lines += ['@dataclass'] if dataclass else []
        lines.append(f'class {name}({", ".join(bases)}):' if bases else f'class {name}:')
        lines += [f'    {field}: int = 0' for field in sorted(fields)]
        lines += [f'    {member} = 0' for member in sorted(members - fields - {"__init__"})]
        if init:
            keywords = ', '.join(f'{parameter}=0' for parameter in sorted(init[0]))
            extra = ', **options' if init[1] else ''
            lines.append(f'    def __init__(self, {keywords}{extra}):\n        pass')
        lines += ['    pass', '']
    return '\n'.join(lines)


@pytest.mark.parametrize('seed', range(12))
def test_c5_iterative_base_walk_equals_the_recursive_walk(tmp_path, seed):
    """IMPLEM-002: members and keyword parameters keep the results of the recursive walk (cycles, diamonds)."""
    graph = _c5_random_graph(seed)
    by_name, members, parameters = _c5_reference(graph)
    files, copies = {}, {}
    for definition in graph:
        index = copies.setdefault(definition[0], 0)
        copies[definition[0]] += 1
        files.setdefault(f'src/pkg/g{index}.py', []).append(definition)
    spans, expected = [], []
    for name in sorted(by_name):
        for member in ('m0', 'm1', 'm2', 'm3'):
            spans.append(f'{name}.{member}')
            if not any(member in members(info, set()) for info in by_name[name]):
                expected.append(('symbol', spans[-1], len(spans)))
        results = [parameters(info, set()) for info in by_name[name]]
        checked = all(result is not None and not result[1] for result in results)
        for keyword in ('p0', 'p1', 'p2', 'p3'):
            spans.append(f'{name}({keyword}=1)')
            if checked and not any(keyword in result[0] for result in results):
                expected.append(('parameter', f'{name}({keyword}=)', len(spans)))
    document = ''.join(f'`{span}`\n\n' for span in spans)
    tree = Tree(tmp_path / 'repo', {**{path: _c5_source(items) for path, items in files.items()},
                                    'docs/x.md': document})
    lines = sorted(missing(kind, item, 2 * index - 1) for kind, item, index in expected)
    assert sorted(tree.run()[0]) == lines


def test_c5_doubling_the_base_chain_depth_keeps_time_bounded(tmp_path):
    """IMPLEM-004: the iterative walk is linear in the chain depth (counted class visits, not CPU time)."""
    def cost(depth, name):
        tree = Tree(tmp_path / name, {'src/pkg/chain.py': c5_chain(depth)})
        corpus = F.Corpus(tree.path, F.read_listing(tree.path))
        corpus.classes
        last, visits, base_infos = f'C{depth - 1}', [], corpus._base_infos
        corpus._base_infos = lambda info: visits.append(info) or base_infos(info)  # One call per visited class.
        corpus.class_has_members(last, ['present']), corpus.keyword_failures(f'D{depth - 1}', 'accepted=1')
        return len(visits)
    assert abs(cost(4000, 'large') - 2 * cost(2000, 'small')) <= 2


def test_c6_option_resolves_in_the_test_document_corpus(tmp_path):
    """Resolution corpus, AC4 Option: a document under tests/ reads option tokens of every file under tests/."""
    tree = Tree(tmp_path / 'repo', {
        'tests/test_flags.py': 'FLAG = "--test-only-flag"\ntest_only_name = 1\n',
        'tools/empty.py': 'VALUE = 1\n',
        'tests/AGENTS.md': '`test_only_name`\n\n`--test-only-flag`\n\n`python tools/empty.py --test-only-flag`\n',
        'docs/x.md': '`test_only_name`\n\n`--test-only-flag`\n'})
    assert tree.run() == ([missing('name', 'test_only_name', 1), missing('option', '--test-only-flag', 3)], 1)


# Rows of R150 and constraint 45; the old binding rule accepted every one of these texts except the last four.
C3_TARGETS = [
    ('def main():\n    pass\n', True),
    ('async def main():\n    pass\n', True),
    ('if True:\n    def main():\n        pass\n', True),
    ('try:\n    def main():\n        pass\nexcept ImportError:\n    pass\n', True),
    ('try:\n    pass\nexcept ImportError:\n    def main():\n        pass\nfinally:\n    pass\n', True),
    ('import contextlib\nwith contextlib.suppress(Exception):\n    def main():\n        pass\n', True),
    ('main = 5\n', False),
    ('main = [1, 2]\n', False),
    ('main: int = 5\n', False),
    ('import os as main\n', False),
    ('from os.path import join as main\n', False),
    ('main = print\n', False),
    ('class main:\n    pass\n', False),
    ('for main in (1, 2):\n    pass\n', False),
    ('', False),
    ('class Box:\n    def main(self):\n        pass\n', False),
    ('def outer():\n    def main():\n        pass\n', False),
    ('def other():\n    pass\n', False),
]


@pytest.mark.parametrize('text,resolves', C3_TARGETS, ids=[f'row{index}' for index in range(len(C3_TARGETS))])
def test_c3_console_script_target_must_be_a_defined_function(tmp_path, text, resolves):
    """R150, constraint 45: the target resolves only by a module-level def or async def of its name."""
    lines = doc_lines(tmp_path, '`smi-ingest`\n', {'src/pkg/cli.py': text})
    assert lines == ([] if resolves else [missing('command', 'smi-ingest')])


def test_c3_real_console_script_targets_resolve():
    """R150: the real targets smi_ingestion.cli:main and smi_review.server:main resolve."""
    assert real_lines('`smi-ingest`\n\n`smi-review`\n') == []


C7_CHOICES = "parser = argparse.ArgumentParser()\nparser.add_argument('op', choices=('choice-command',))\n"
C7_SPANS = '`python tools/main.py choice-command`\n\n`python tools/main.py wrong-command`\n'


@pytest.mark.parametrize('files', [
    {'tools/main.py': 'import argparse\nimport tools.other\n\n' + C7_CHOICES,
     'tools/other.py': ("import argparse\n\nparser = argparse.ArgumentParser()\nsub = parser.add_subparsers()\n"
                        "sub.add_parser('parser-command')\n")},
    {'tools/main.py': ('import argparse\n\n' + C7_CHOICES + "other = argparse.ArgumentParser()\n"
                       "sub = other.add_subparsers()\nsub.add_parser('parser-command')\n")},
], ids=['imported-subparser-program', 'one-file-two-parsers'])
def test_c7_choices_survive_an_imported_subparser_program(tmp_path, files):
    """R152, constraint 46: choices of a parser without subparsers stay subcommands beside add_parser names."""
    tree = Tree(tmp_path / 'repo', {**files, 'docs/x.md': C7_SPANS})
    assert tree.run() == ([missing('command', 'python tools/main.py wrong-command', 3)], 1)


C8_FIRST_CHOICES = ("import argparse\n\n\ndef first():\n    parser = argparse.ArgumentParser()\n"
                    "    parser.add_argument('op', choices=('choice-command',))\n\n\n"
                    "def second():\n    parser = argparse.ArgumentParser()\n    sub = parser.add_subparsers()\n"
                    "    sub.add_parser('parser-command')\n")
C8_SECOND_CHOICES = ("import argparse\n\n\ndef first():\n    parser = argparse.ArgumentParser()\n"
                     "    parser.add_argument('path')\n\n\n"
                     "def second():\n    parser = argparse.ArgumentParser()\n"
                     "    parser.add_argument('op', choices=('choice-command',))\n")


@pytest.mark.parametrize('text,spans,expected', [
    (C8_FIRST_CHOICES, '`python tools/main.py choice-command`\n', []),
    (C8_SECOND_CHOICES, '`python tools/main.py wrong-command`\n\n`python tools/main.py choice-command`\n',
     [missing('command', 'python tools/main.py wrong-command', 1)]),
    # The module scope and a function scope keep two parsers of one spelling apart.
    ("import argparse\n\nparser = argparse.ArgumentParser()\nsub = parser.add_subparsers()\n"
     "sub.add_parser('parser-command')\n\n\ndef main():\n    parser = argparse.ArgumentParser()\n"
     "    parser.add_argument('op', choices=('choice-command',))\n",
     '`python tools/main.py choice-command`\n\n`python tools/main.py parser-command`\n\n'
     '`python tools/main.py wrong-command`\n', [missing('command', 'python tools/main.py wrong-command', 5)]),
    # Inside one function, one spelling is one parser: its subparsers still drop its choices.
    ("import argparse\n\n\ndef main():\n    parser = argparse.ArgumentParser()\n"
     "    parser.add_argument('op', choices=('choice-command',))\n    sub = parser.add_subparsers()\n"
     "    sub.add_parser('parser-command')\n",
     '`python tools/main.py choice-command`\n\n`python tools/main.py parser-command`\n',
     [missing('command', 'python tools/main.py choice-command', 1)]),
], ids=['first-has-choices', 'second-has-choices', 'module-and-function', 'one-function'])
def test_c8_parsers_in_different_functions_are_separate(tmp_path, text, spans, expected):
    """R153, constraint 46: a parser is identified by its enclosing function or the module, plus its spelling."""
    tree = Tree(tmp_path / 'repo', {'tools/main.py': text, 'docs/x.md': spans})
    assert tree.run() == (expected, 1 if expected else 0)


C7_SUB_PARSER = ('import argparse\n\n\ndef main(argv=None):\n'
                 '    parser = argparse.ArgumentParser(prog="smi-ingest")\n'
                 '    commands = parser.add_subparsers(dest="command", required=True)\n'
                 '    commands.add_parser("migrate")\n'
                 '    {made}\n'
                 '    return parser.parse_args(argv)\n')


@pytest.mark.parametrize('made', [
    'inspect = commands.add_parser("inspect")\n    inspect.add_argument("kind", choices=["account", "content"])',
    'inspect: argparse.ArgumentParser = commands.add_parser("inspect")\n'
    '    inspect.add_argument("kind", choices=["account", "content"])',
    'commands.add_parser("inspect").add_argument("kind", choices=["account", "content"])',
    '(inspect := commands.add_parser("inspect")).add_argument("kind", choices=["account", "content"])',
    'for name in ("inspect",):\n        inspect = commands.add_parser(name)\n'
    '        inspect.add_argument("kind", choices=["account", "content"])',
], ids=['assignment', 'annotated-assignment', 'chained-call', 'named-expression', 'loop'])
def test_c7_sub_parser_choices_need_their_command_path(tmp_path, made):
    """R151, constraint 46: a parser made by add_parser gives its choices only after the command path to it."""
    text = '`smi-ingest inspect account`\n\n`smi-ingest account`\n'
    lines = doc_lines(tmp_path, text, {'src/pkg/cli.py': C7_SUB_PARSER.format(made=made)})
    assert lines == [missing('command', 'smi-ingest account', 3)]


def test_c7_real_sub_parser_choices_need_their_command_path():
    """R151 on the real smi-ingest parser."""
    text = '`smi-ingest inspect account`\n\n`smi-ingest inspect content`\n\n`smi-ingest account`\n\n`smi-ingest content`\n'
    assert real_lines(text) == [missing('command', 'smi-ingest account', 5), missing('command', 'smi-ingest content', 7)]


# --- H3 review round 2 corrections ---------------------------------------------------------------------

@pytest.mark.parametrize('text', [
    'project = 1\n', 'project = []\n', 'project = "bad"\n', 'project = true\n', 'project = 2024-01-01\n',
    '[project]\nscripts = 1\n', '[project]\nscripts = []\n', 'project = { scripts = "pkg.cli:main" }\n',
    '[[project]]\nname = "x"\n',
], ids=['int', 'array', 'string', 'boolean', 'date', 'control-scripts-int', 'scripts-array',
        'inline-scripts-string', 'array-of-tables'])
def test_h3r2_c2_non_table_project_is_an_undeclared_script(tmp_path, text):
    """AC5, AC4 Command: a project or scripts value that is not a table declares no console script."""
    assert doc_lines(tmp_path, '`smi-ingest`\n', {'pyproject.toml': text}) == [missing('command', 'smi-ingest')]
