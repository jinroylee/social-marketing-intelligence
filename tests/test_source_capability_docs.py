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
        assert integration.split(':')[0] == f"`{entry['task_integration']}`"
        if entry['route_id'] in {'tiktok-oembed', 'tiktok-web'}:
            assert integration.endswith('existing for supplied references, not task-integrated')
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
    for status in ('recorded', 'not_started', 'source_response_order', 'not_applicable', 'legacy_unrecorded', 'unreadable'):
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


def test_gate_p2_source_integrations_lists_the_omission_reasons_and_selection_statuses():
    section = read('docs/source-integrations.md').split('## Source capability registry', 1)[1].split('### Readiness facets', 1)[0]
    for reason in selection.OMISSION_REASONS:
        assert f'`{reason}`' in section
    for status in ('recorded', 'not_started', 'source_response_order', 'not_applicable', 'legacy_unrecorded', 'unreadable'):
        assert f'`{status}`' in section


def test_hg8_docs_state_the_synthetic_opt_in_of_the_rank_inputs_read():
    for path in ('docs/tasks.md', 'docs/source-integrations.md'):
        text = read(path)
        assert 'include_synthetic=True' in text and 'Offline keyword results are synthetic' in text


def documented_curls():
    block = read('docs/local-review.md').split('### Source capability reads', 1)[1].split('```bash\n', 1)[1].split('```', 1)[0]
    lines = block.strip().splitlines()
    assert lines[0] == 'uv run --locked smi-review --config pilot.toml'
    return [line.split(' ', 2)[2] for line in lines[1:]]


def test_gate_p3_documented_curls_run_against_a_local_server(stack, tmp_path, monkeypatch):
    from urllib.parse import urlsplit
    from smi_costs import UsageAccounting
    from smi_review.configuration import PilotConfig, compose
    from test_review import request, running

    targets = documented_curls()
    assert [urlsplit(target).path for target in targets] == ['/api/v1/source-capabilities', '/api/v1/source-capabilities/tiktok-oembed']
    assert {urlsplit(target).netloc for target in targets} == {'127.0.0.1:8765'}
    db = stack[0]
    UsageAccounting(db).migrate()
    monkeypatch.setenv('PILOT_TEST_DATABASE', db.dsn)
    app = compose(PilotConfig.from_document({'version': 1, 'database': {'url_env': 'PILOT_TEST_DATABASE', 'schema': db.schema}},
                                            base=tmp_path)).app
    with running(app) as url:
        replies = [request(url, path=urlsplit(target).path) for target in targets]
    assert [status for status, _, _ in replies] == [200, 200]
    bodies = [json.loads(body) for _, _, body in replies]
    assert {'kind', 'content_state', 'allowed_actions', 'data'} <= set(bodies[0])
    assert set(bodies[0]['data']) == {'registry_version', 'configuration_digest', 'routes'}
    assert bodies[1]['data']['route_id'] == 'tiktok-oembed' and 'readiness' in bodies[1]['data']


def test_no_read_time_omission_derivation_text():
    for phrase in ('derives limit or failure omissions', 'derived from its ending'):
        found = subprocess.run(['git', 'grep', '-n', '-F', phrase, '--', 'src/'], cwd=ROOT, capture_output=True, text=True)
        assert found.stdout == '', found.stdout
    assert 'takes every omission reason from the run checkpoint' in read('src/smi_tasks/AGENTS.md')


SOURCE_ORDER = re.compile(r'source response order|response order of the source|order of the source response', re.IGNORECASE)


def sentences(text):
    return [s for s in re.split(r'(?<=[.!?])\s+', re.sub(r'<[^>]+>', ' ', text)) if SOURCE_ORDER.search(s)]


def test_source_order_sentences_name_the_selection_policy_condition():
    from smi_review import proposal_views
    views = read('src/smi_review/proposal_views.py')
    form = views.split('Bounded offline keyword discovery: one literal', 1)[1].split("</p>'", 1)[0]
    detail = views.split('Bounded offline keyword discovery · literal-caption-subject-time-v1.', 1)[1].split("</p>'", 1)[0]
    tasks = read('docs/tasks.md').split('Results follow the response order of the source', 1)[1].split('\n', 1)[0]
    guide = read('docs/user-guide.md').split('The results follow the order of the source response', 1)[1].split('\n', 1)[0]
    for text in (form, tasks, guide):
        assert 'selection policy' in text and 'without' in text, text
    assert 'selection policy' in detail
    proposal = {'proposal_id': 'p', 'workspace_id': 'local', 'proposer': {}, 'created_at': 't', 'limits': {}, 'scope_version': 'v',
                'scope_digest': 'd', 'approval': None, 'task': None,
                'scope': {'purpose': 'p', 'intent': 'expansion', 'route': 'offline-keyword-json', 'discovery': {'query': 'q'}}}
    unranked = proposal_views.detail(proposal, 'c')
    ranked = proposal_views.detail({**proposal, 'scope': {**proposal['scope'], 'selection_policy': {'version': 'v'}}}, 'c')
    assert any('source response order' in s for s in sentences(unranked))
    assert sentences(ranked) == [] and 'pinned selection policy' in ranked


def test_live_schedule_authority_list_names_the_pin_and_the_policy():
    section = read('docs/tasks.md').split('The authority contains these items:', 1)[1].split('The configuration digest also covers', 1)[0]
    assert 'capability' in section and 'selection policy' in section
    roadmap = [line for line in read('docs/roadmap.md').splitlines() if line.startswith('| Acquisition |')][0]
    assert 'installed' in roadmap and 'one bounded sample' in roadmap


def test_development_reference_table_lists_sources_and_offline_selection():
    rows = {line.split('|')[1].strip().strip('`'): line for line in read('docs/development.md').splitlines()
            if line.startswith('| `')}
    assert '`capability_registry`' in rows['sources'] and '`capability_registry_mismatch`' in rows['sources']
    assert '`unknown_key`' in rows['sources']
    assert '`selection`' in rows['offline']
    for key in selection.POLICY_KEYS:
        assert f'`{key}`' in rows['offline.selection']
    assert '`invalid_selection_policy`' in rows['offline.selection'] and '1–366' in rows['offline.selection']


def test_data_model_names_the_hg3_limit_for_discovery_history():
    section = read('docs/data-model.md').split('### Source capability and selection persistence', 1)[1].split('\n### ', 1)[0]
    assert 'S11-HG3' in section and 'discovery_history.retrieval_context' in section.split('tolerantly', 1)[1]
    assert '4,300 digits' in section
