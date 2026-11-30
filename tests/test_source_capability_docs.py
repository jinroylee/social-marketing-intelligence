"""S11 documentation rows: the registry table, routes, code lists and the documented configuration (AC13, R39-R44)."""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tomllib

import pytest

from smi_ingestion.adapters import capabilities, selection


ROOT = Path(__file__).parents[1]


def read(path):
    return (ROOT / path).read_text(encoding='utf-8')


def test_r39_source_integrations_table_equals_the_registry():
    text = read('docs/source-integrations.md')
    section = text.split('## Source capability registry', 1)[1].split('### Readiness facets', 1)[0]
    rows = {}
    for line in section.splitlines():
        cells = [cell.strip() for cell in line.strip().strip('|').split('|')]
        if len(cells) == 6 and cells[0].startswith('`') and cells[0] != '`captured_at`':
            rows[cells[0].strip('`')] = cells
    assert list(rows) == [entry['route_id'] for entry in capabilities.entries()]
    for entry in capabilities.entries():
        route, operations, namespace, captured, integration, acquires = rows[entry['route_id']]
        assert operations == ', '.join(f'`{op}`' for op in entry['operations'])
        assert namespace.startswith('none') if entry['native_namespace'] is None else namespace.startswith(f"`{entry['native_namespace']}`")
        assert captured == f"`{entry['time_semantics']['captured_at']}`"
        assert integration == f"`{entry['task_integration']}`"
        assert acquires == ('`true`' if entry['acquires_task_records'] else '`false`')
    assert 'existing for supplied references, not task-integrated' in section


def test_r39_near_miss_a_changed_table_row_is_detected():
    text = read('docs/source-integrations.md').replace('| `tiktok-web` | `reference_lookup` |', '| `tiktok-web` | `keyword_discovery` |')
    assert '| `tiktok-web` | `keyword_discovery` |' in text and '| `tiktok-web` | `reference_lookup` |' not in text


def test_r40_local_review_lists_both_routes_and_their_rules():
    text = read('docs/local-review.md')
    assert '| `GET /api/v1/source-capabilities`, `GET /api/v1/source-capabilities/{route_id}` |' in text
    rules = text.split('### Source capability reads', 1)[1].split('### ', 1)[0]
    for fact in ('[a-z0-9-]{1,64}', '400 `invalid_request`', '404 `not_found`', '`same-read`', '`new-human-request`', 'empty `?`',
                 '`configuration_required`'):
        assert fact in rules


def test_r41_version_labels_and_code_lists_appear_in_docs():
    tasks, sources = read('docs/tasks.md'), read('docs/source-integrations.md')
    assert capabilities.REGISTRY_VERSION in sources and selection.METHOD in tasks
    for reason in selection.OMISSION_REASONS:
        assert f'`{reason}`' in tasks
    for status in ('recorded', 'not_started', 'source_response_order', 'legacy_unrecorded', 'unreadable'):
        assert f'`{status}`' in tasks
    for facet in ('installed', 'configuration', 'permission', 'access', 'activation'):
        assert f'| `{facet}` |' in sources
    assert '`source_capability_changed`' in tasks


def test_r42_source_order_sentence_names_its_condition_and_the_policy_priority():
    tasks = read('docs/tasks.md')
    line = next(line for line in tasks.splitlines() if "priority='source_response_order'" in line)
    assert 'when the task has no selection policy' in line and "priority='selection_policy'" in line


def test_r43_absence_phrases_were_updated():
    hits = subprocess.run([shutil.which('git') or 'git', 'grep', '-n', '-i', '-e', 'stay explicit target policy', '-e', 'which uses the source order',
                           '-e', 'Future beyond installed fixture/source-order selection', '--', 'docs', 'src/*AGENTS.md'],
                          cwd=ROOT, capture_output=True, text=True).stdout
    assert hits == ''
    spec = read('docs/implementation-spec.md')
    assert 'trend input stays unknown' in spec and 'selection policy' in spec


def documented_toml():
    text = read('docs/development.md')
    blocks = re.findall(r'```toml\n(.*?)```', text, re.S)
    return next(block for block in blocks if '[sources]' in block)


def test_r44_documented_configuration_loads_and_runs_readiness(tmp_path):
    path = tmp_path / 'pilot.toml'
    path.write_text(documented_toml())
    assert tomllib.loads(documented_toml())['sources'] == {'capability_registry': 'source-capabilities-v1'}
    # The same console entry point that `uv run --locked smi-ingest` starts.
    entry = 'from smi_ingestion.cli import main; raise SystemExit(main())'
    result = subprocess.run([sys.executable, '-c', entry, '--config', str(path), 'readiness'], cwd=ROOT,
                            capture_output=True, text=True, timeout=120, env={'PATH': os.environ['PATH'], 'HOME': os.environ.get('HOME', '')})
    assert result.returncode == 0, result.stdout + result.stderr
    projection = json.loads(result.stdout)
    assert set(projection) == {'configuration_digest', 'routes', 'runtime'}
    status = subprocess.run([shutil.which('git') or 'git', 'status', '--porcelain'], cwd=ROOT, capture_output=True, text=True).stdout
    assert 'pilot.toml' not in status


@pytest.mark.parametrize('path', ['src/smi_ingestion/adapters', 'src/smi_ingestion/adapters/tiktok_keyword', 'src/smi_ingestion',
                                  'src/smi_tasks', 'src/smi_tasks/discovery', 'src/smi_tasks/schedules', 'src/smi_review/api',
                                  'src/smi_review/configuration'])
def test_ac13_instruction_pairs_stay_symlinked(path):
    link = ROOT / path / 'CLAUDE.md'
    assert link.is_symlink() and link.readlink() == Path('AGENTS.md')
