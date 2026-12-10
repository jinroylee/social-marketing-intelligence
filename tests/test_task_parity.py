"""S13 AC12 parity (E53, E82): each fact of the retired task pages is in TR1, TR2 or TR4 and T1 renders it.

One test for each retired page: the task list ``GET /tasks``, the task page ``GET /tasks/{id}`` and
the lineage page ``GET /tasks/{id}/lineage``. Each runs on four task kinds (an F13 campaign task,
an approved assistant task, a discovery task with a retrieval skip and a schedule task). The legacy
pages rendered the owner values of ``AcquisitionTasks.list``, ``AcquisitionTasks.read`` and
``TaskLineage.read``; the fact lists are literals from the retired pages (``task_views.index``,
``task_views.detail`` and ``lineage_views.detail``). Each value of the new read equals that owner
value or its closed projection, and the real bundled T1 client renders it over loopback HTTP.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from smi_tasks import TaskLineage
from smi_tasks.lineage import COVERAGE_KEYS
from smi_tasks.status import COVERAGE_STATEMENTS, SCOPE_KEYS
from task_events_support import HUMAN, WORKER, campaign_task, run, served_tasks

ROOT = Path(__file__).parents[1]
# A missing Node fails the test: tests/client/AGENTS.md forbids a skip of a missing prerequisite.
NODE = shutil.which('node') or 'node'
SCRIPT = ROOT / 'tests/client/tasks-http.mjs'
# The facts of each retired page (literals of the legacy views).
LIST_FACTS = ('task_id', 'status', 'outcome', 'origin', 'submitted_at')
DETAIL_FACTS = ('status', 'outcome', 'workspace', 'origin', 'proposal_approval', 'initiator', 'submitted', 'scope_version', 'scope', 'limits',
                'attempt_limit', 'execution', 'progress', 'coverage', 'failure', 'attempts', 'publication_links', 'discovery_history',
                'daily_allowance', 'supplementation')
LINEAGE_FACTS = ('stages', 'authority', 'submitted', 'finished', 'execution', 'progress', 'failure', 'coverage', 'resource_limits',
                 'attempts', 'publications', 'cost_links')
# The [data-fact] keys of T1 (TR2) and of the inspector (TR4).
T1_FACTS = ('status', 'outcome', 'workspace', 'origin', 'initiator', 'submitted', 'finished', 'scope_version', 'scope', 'limits', 'attempt_limit',
            'proposal_approval', 'execution', 'execution_owner', 'progress', 'coverage', 'failure', 'waiting', 'attempts')
KINDS = ('campaign', 'assistant', 'discovery', 'schedule')


def built(kind, stack, tmp_path):
    """One completed task of ``kind`` through the real producers; returns (tasks, task_id)."""
    if kind == 'campaign':
        tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
        run(tasks, evidence, task_id)
        return tasks, task_id
    if kind == 'assistant':
        from smi_tasks import EnrichmentProposal

        tasks, _, evidence, _ = campaign_task(stack, tmp_path)
        saved = tasks.save_proposal(EnrichmentProposal('Fill new gaps', 'fill', ('account:new',)), WORKER, request_id='proposal')
        view = tasks.read_proposal(saved['proposal_id'], HUMAN)
        approval = tasks.approve_proposal(saved['proposal_id'], HUMAN, scope_digest=view['scope_digest'], request_id='approval')
        task_id = tasks.submit_approved(saved['proposal_id'], WORKER, approval_id=approval['approval_id'], scope_digest=view['scope_digest'],
                                        request_id='assistant')['task_id']
        run(tasks, evidence, task_id)
        return tasks, task_id
    if kind == 'discovery':
        from test_discovery_history import history_setup, run as history_run
        from test_keyword_discovery import approved_task

        tasks, evidence, _ = history_setup(stack, tmp_path)
        history_run(tasks, evidence, approved_task(tasks))
        skipped, _ = history_run(tasks, evidence, approved_task(tasks, request_id='repeat'))
        return tasks, skipped['task_id']
    from test_keyword_discovery import record
    from test_schedule_allowance import allowance_setup

    owner, tasks, evidence, _ = allowance_setup(stack, tmp_path, [record('one')])
    task_id = owner.tick(WORKER)['created_occurrences'][0]['task_id']
    run(tasks, evidence, task_id)
    return tasks, task_id


def screen(url, page, steps=()):
    process = subprocess.run([NODE, str(SCRIPT), url, page, json.dumps(list(steps))], capture_output=True, text=True, timeout=120,
                             stdin=subprocess.DEVNULL)
    assert process.returncode == 0, process.stdout + process.stderr
    return json.loads(process.stdout.strip().splitlines()[-1].removeprefix('REPORT '))


def node_json(expression):
    """Evaluate ``expression`` over the client module ``c`` (catalogs.mjs) in Node and return its JSON value."""
    code = f"import('./src/smi_review/static/client/catalogs.mjs').then(c => console.log(JSON.stringify({expression})))"
    process = subprocess.run([NODE, '--input-type=module', '-e', code], capture_output=True, text=True, timeout=60, cwd=ROOT)
    assert process.returncode == 0, process.stderr
    return json.loads(process.stdout)


def having(report, attribute, value=None):
    return [n for n in report['elements'] if attribute in n['attrs'] and (value is None or n['attrs'][attribute] == value)]


def own(report, attribute, value=None):
    return [n['own'] for n in having(report, attribute, value)]


@pytest.mark.parametrize('kind', KINDS)
def test_e53_parity_of_the_retired_task_list(stack, tmp_path, kind):
    tasks, task_id = built(kind, stack, tmp_path)
    legacy = {item['task_id']: item for item in tasks.list(HUMAN)}[task_id]
    read = tasks.read(task_id, HUMAN)
    expected = {'task_id': task_id, 'status': legacy['status'], 'outcome': legacy['outcome'], 'origin': read['origin'],
                'submitted_at': read['submitted_at']}
    assert set(expected) == set(LIST_FACTS)
    with served_tasks(tasks) as client:
        item = {i['task_id']: i for i in client.get('/tasks')[1]['data']['tasks']}[task_id]
        assert {key: item[key] for key in LIST_FACTS} == expected
        report = screen(client.url, '/tasks')
    # The elements of this task's row: from its row element to the next row (document order).
    rows = [index for index, node in enumerate(report['elements']) if 'data-task-row' in node['attrs']]
    [start] = [index for index in rows if report['elements'][index]['attrs']['data-task-id'] == task_id]
    end = min([index for index in rows if index > start], default=len(report['elements']))
    row = {'elements': report['elements'][start:end]}
    assert task_id in own(row, 'data-task-link')
    en = node_json('c.catalogs.en')
    for field, key, prefix in (('status', 'status', 'lifecycle'), ('outcome', 'outcome', 'outcome'), ('origin', 'origin', 'origin'),
                               ('submitted', 'submitted_at', None)):
        # A coded value renders as the EN catalog text of its value (C12); a null value as the EN text of `task.fact.none`.
        text = expected[key] if prefix is None else en[f'task.{prefix}.{expected[key]}'] if expected[key] is not None else 'None'
        assert own(row, 'data-field', field) == [text]


@pytest.mark.parametrize('kind', KINDS)
def test_e53_e82_parity_of_the_retired_task_page(stack, tmp_path, kind):
    tasks, task_id = built(kind, stack, tmp_path)
    read = tasks.read(task_id, HUMAN)
    with served_tasks(tasks) as client:
        status = client.get(f'/tasks/{task_id}')[1]['data']
        report = screen(client.url, f'/tasks/{task_id}')
    scope = {key: read['scope'][key] for key in SCOPE_KEYS if key in read['scope']}
    expected = {
        'status': (status['status'], read['status']), 'outcome': (status['outcome'], read['outcome']),
        'workspace': (status['workspace_id'], 'local'), 'origin': (status['origin'], read['origin']),
        'proposal_approval': (status['proposal_approval'], read['proposal_approval']), 'initiator': (status['initiator'], read['initiator']),
        'submitted': (status['submitted_at'], read['submitted_at']), 'scope_version': (status['scope_version'], read['scope_version']),
        'scope': ({k: v for k, v in status['scope'].items() if k in scope}, scope),
        'limits': (status['limits'], read['limits']), 'attempt_limit': (status['attempt_limit'], read['attempt_limit']),
        'execution': (status['execution']['state'], read['execution']['state']), 'progress': (status['progress']['phase'], read['progress']['phase']),
        'coverage': (status['historical_coverage'], {k: read['coverage'][k] for k in (*COVERAGE_KEYS, *COVERAGE_STATEMENTS) if k in read['coverage']}),
        'failure': (status['failure'], read['failure']),
        'attempts': ([(a['attempt_id'], a['number'], a['run_id'], a['recovery_count']) for a in status['attempts']],
                     [(a['attempt_id'], a['number'], a['run_id'], a['recovery_count']) for a in reversed(read['attempts'])]),
        'publication_links': (status['publication_ids'], read['publication_ids']),
        'discovery_history': (status['discovery_history'], {k: read['discovery_history'][k] for k in status['discovery_history']}
                              if read['discovery_history'] else None),
        'daily_allowance': (_allowance_core(status['daily_allowance']), _allowance_core(read['daily_allowance'])),
        'supplementation': (status['supplementation'] is None, read['supplementation'] is None),
    }
    assert set(expected) == set(DETAIL_FACTS)
    for fact, (new, old) in expected.items():
        assert new == old, fact
    assert status['scope'].get('reference_count') == (len(read['scope']['references']) if 'references' in read['scope'] else None)
    assert 'references' not in status['scope']
    # T1 renders each fact: the state, a [data-fact] element per TR2 fact, the publication links and the panels.
    assert own(report, 'data-task-state', status['state']) and sorted(n['attrs']['data-fact'] for n in having(report, 'data-fact')) == sorted(T1_FACTS)
    assert [n['attrs']['data-publication-link'] for n in having(report, 'data-publication-link')] == status['publication_ids']
    statements = [read['coverage'][key] for key in COVERAGE_STATEMENTS if key in read['coverage']]
    assert statements and all(text in report['text'] for text in statements)
    assert bool(having(report, 'data-task-discovery')) == (status['discovery_history'] is not None)
    assert bool(having(report, 'data-task-allowance')) == (status['daily_allowance'] is not None)
    assert len(having(report, 'data-i18n')) >= 8 * (status['interpretation'] is not None)
    if kind == 'assistant':
        assert status['proposal_approval']['proposal_id'] and having(report, 'data-link', 'proposal')
    if kind == 'discovery':
        assert status['discovery_history']['decision'] == 'skip' and having(report, 'data-link', 'prior-task')
    if kind == 'schedule':
        assert status['daily_allowance']['used'] == 1 and 'Used: 1' in report['text']


def _allowance_core(value):
    return None if value is None else {key: value[key] for key in ('accounting_day', 'limit', 'used', 'remaining', 'enforcement')}


@pytest.mark.parametrize('kind', KINDS)
def test_e53_e82_parity_of_the_retired_lineage_page(stack, tmp_path, kind):
    tasks, task_id = built(kind, stack, tmp_path)
    trace = TaskLineage(tasks.db).read(task_id, HUMAN, include_synthetic=True)
    with served_tasks(tasks) as client:
        status = client.get(f'/tasks/{task_id}')[1]['data']
        lineage = client.get(f'/tasks/{task_id}/lineage?synthetic=true')[1]['data']
        report = screen(client.url, f'/tasks/{task_id}?synthetic=true', [['click', '[data-open-lineage]']])
    attempts = sorted(trace['attempts'], key=lambda a: (a['started_at'], a['attempt_id']), reverse=True)
    expected = {
        'stages': (lineage['stages'], trace['stages']), 'authority': (lineage['authority'], trace['authority']),
        'submitted': (status['submitted_at'], trace['submitted_at']), 'finished': (status['finished_at'], trace['finished_at']),
        'execution': (status['execution']['state'], trace['execution']['state']), 'progress': (status['progress']['phase'], trace['progress']['phase']),
        'failure': (status['failure'], trace['failure']),
        'coverage': ({k: v for k, v in status['historical_coverage'].items() if k in trace['historical_coverage']},
                     {k: v for k, v in trace['historical_coverage'].items() if k in COVERAGE_KEYS}),
        'resource_limits': (lineage['limits'], trace['limits']),
        'attempts': ([(a['attempt_id'], a['producer'], a['recovery_count'], a['resumed_by'], a['phases']) for a in lineage['attempts']],
                     [(a['attempt_id'], a['producer'], a['recovery_count'], a['resumed_by'], a['phases']) for a in attempts]),
        'publications': ([(p['publication_id'], p['availability'], p['available_members'], p['unavailable_members']) for p in lineage['publications']],
                         [(p['publication_id'], p['availability'], p['current_support']['available_members'],
                           p['current_support']['unavailable_members']) for p in trace['publications']]),
        'cost_links': (lineage['costs_href'], f'/tasks/{task_id}/costs'),
    }
    assert set(expected) == set(LINEAGE_FACTS)
    for fact, (new, old) in expected.items():
        assert new == old, fact
    # The inspector renders the stages, the TR4 facts and the cost link.
    assert f'lineage={task_id}' in report['url']
    assert [n['attrs']['data-stage'] for n in having(report, 'data-stage')] == ['queue', 'source', 'ingestion', 'publication', 'completion']
    for key in ('authority', 'resource_limits', 'producer', 'resumed_by', 'recorded_phases'):
        assert having(report, 'data-fact', key), key
    assert [n['attrs']['href'] for n in having(report, 'data-costs-link')] == [f'/tasks/{task_id}/costs']
    assert f'Queue acceptance: {node_json("c.catalogs.en")["task.stage." + trace["stages"]["queue"]]}' in report['text']
    assert f'Recovery count: {attempts[0]["recovery_count"]}' in report['text']
    # R3-C1 (validator pin, EN): the recorded phases render through the phase catalog, never as raw codes.
    en = node_json('c.catalogs.en')
    assert attempts and 'collecting' in attempts[0]['phases']
    assert 'Recorded phases: collecting,' not in report['text'] and en['task.phase.collecting'] in report['text']


def test_e24_the_client_maps_equal_the_owner_lists():
    """E24 and C5.1: the client phase, state and code maps have one key for each owner value, and EN and KO text."""
    from smi_tasks import progress

    code = ("import('./src/smi_review/static/client/catalogs.mjs').then(c => console.log(JSON.stringify({"
            "phase: Object.keys(c.TASK_PHASE_TEXT), state: Object.keys(c.TASK_STATE_TEXT), code: Object.keys(c.TASK_CODE_TEXT),"
            "en: Object.keys(c.catalogs.en).filter(k => k.startsWith('task.')), ko: Object.keys(c.catalogs.ko).filter(k => k.startsWith('task.'))})))")
    process = subprocess.run([NODE, '--input-type=module', '-e', code], capture_output=True, text=True, timeout=60, cwd=ROOT)
    assert process.returncode == 0, process.stderr
    maps = json.loads(process.stdout)
    assert set(maps['phase']) == set(progress.PHASES) | {'unknown'}
    assert set(maps['state']) == set(progress.STATES)
    assert set(maps['code']) == set(progress.EVENT_CODES) | {'unknown'}
    assert maps['en'] and sorted(maps['en']) == sorted(maps['ko'])
    assert {f'task.phase.{p}' for p in progress.PHASES} <= set(maps['en'])
    assert {f'task.state.{s}' for s in progress.STATES} <= set(maps['en'])


def _owner_literals(key):
    """The string literals that the supplementation owner writes under ``key`` (and, for ``reason``, the codes it passes to ``_stop``)."""
    import ast

    tree = ast.parse((ROOT / 'src/smi_tasks/supplementation/__init__.py').read_text())
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Dict):
            found |= {v.value for k, v in zip(node.keys, node.values, strict=True)
                      if isinstance(k, ast.Constant) and k.value == key and isinstance(v, ast.Constant) and isinstance(v.value, str)}
            found |= {c.value for k, v in zip(node.keys, node.values, strict=True) if isinstance(k, ast.Constant) and k.value == key and isinstance(v, ast.IfExp)
                      for c in (v.body, v.orelse) if isinstance(c, ast.Constant)}
        if key == 'reason' and isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == '_stop' and node.args:
            first = node.args[0]
            # `_stop(limit or 'primary_source_failure')`: the literal of an `or` is the last operand.
            options = [first.values[-1]] if isinstance(first, ast.BoolOp) else [first]
            found |= {c.value for c in options if isinstance(c, ast.Constant) and isinstance(c.value, str)}
    return found


def test_c7_the_supplementation_maps_equal_the_owner_values():
    """C7 and C5.1: the TR2 closed sets and the client maps have one entry for each state, decision and static reason of the owner."""
    from smi_tasks import status as task_status

    states, decisions, reasons = _owner_literals('state'), _owner_literals('decision'), _owner_literals('reason')
    assert states == {'selected', 'stopped', 'returned', 'completed'}
    assert decisions == {'retrieve', 'stop'}
    assert len(reasons) == 18 and {'field_observed', 'field_still_unknown', 'source_failure', 'primary_source_failure'} <= reasons
    assert set(task_status.SUPPLEMENTATION_STATES) == states and set(task_status.SUPPLEMENTATION_DECISIONS) == decisions
    code = ("import('./src/smi_review/static/client/catalogs.mjs').then(c => console.log(JSON.stringify({"
            "state: Object.keys(c.TASK_SUPPLEMENTATION_STATE_TEXT), decision: Object.keys(c.TASK_SUPPLEMENTATION_DECISION_TEXT),"
            "reason: Object.keys(c.TASK_SUPPLEMENTATION_REASON_TEXT), en: Object.keys(c.catalogs.en), ko: Object.keys(c.catalogs.ko)})))")
    process = subprocess.run([NODE, '--input-type=module', '-e', code], capture_output=True, text=True, timeout=60, cwd=ROOT)
    assert process.returncode == 0, process.stderr
    maps = json.loads(process.stdout)
    assert (set(maps['state']), set(maps['decision']), set(maps['reason'])) == (states, decisions, reasons)
    for prefix, values in (('task.supplementationState.', states), ('task.supplementationDecision.', decisions),
                           ('task.supplementationReason.', reasons)):
        assert {prefix + value for value in values} <= set(maps['en']) & set(maps['ko'])


def test_c12_the_value_maps_equal_the_owner_lists():
    """C12 (AC11) and C5.1: the client status, outcome, origin, execution and stage maps have one key for each owner value, with EN and KO text."""
    from smi_tasks import progress
    from smi_tasks import status as task_status

    maps = node_json('{status: Object.keys(c.TASK_STATUS_TEXT), outcome: Object.keys(c.TASK_OUTCOME_TEXT), origin: Object.keys(c.TASK_ORIGIN_TEXT),'
                     'execution: Object.keys(c.TASK_EXECUTION_TEXT), stage: Object.keys(c.TASK_STAGE_TEXT),'
                     'en: Object.keys(c.catalogs.en), ko: Object.keys(c.catalogs.ko)}')
    # The execution states of docs/tasks.md (`read` execution metadata) and the stage values of `TaskLineage._stages`.
    execution = {'queued', 'running', 'recoverable', 'waiting', 'completed'}
    stages = {'accepted', 'not_started', 'pending', 'partial', 'failed', 'waiting', 'completed', 'published', 'no_update', 'not_reached'}
    expected = {'status': set(task_status.STATUSES), 'outcome': set(task_status.OUTCOMES), 'origin': set(task_status.ORIGINS),
                'execution': execution, 'stage': stages}
    # The status keys use `task.lifecycle.*`: E62 keeps the name `task.status` free for the S14 agent tool.
    prefixes = {'status': 'lifecycle', 'outcome': 'outcome', 'origin': 'origin', 'execution': 'execution', 'stage': 'stage'}
    assert set(prefixes) == set(expected)
    assert all(expected.values())
    both = set(maps['en']) & set(maps['ko'])
    for name, values in expected.items():
        assert set(maps[name]) == values, name
        assert {f'task.{prefixes[name]}.{value}' for value in values} <= both, name
    assert {f'task.phase.{phase}' for phase in progress.PHASES} <= both
    assert 'task.value.unknown' in both


def test_e66_t1_over_the_real_tr2_shows_not_found_for_an_unknown_task(stack, tmp_path):
    import uuid

    tasks, _, _, _ = campaign_task(stack, tmp_path)
    with served_tasks(tasks) as client:
        for path in ('/tasks/not-a-uuid', f'/tasks/{uuid.uuid4()}'):
            report = screen(client.url, path)
            assert own(report, 'data-task-state-text', 'not-found') == ['This task was not found.']
            assert not having(report, 'data-task-event') and not having(report, 'data-task-facts')
