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
                'daily_allowance', 'plan')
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


# TASK_DISPLAY declares each wire key whose value T1 or the inspector shows as text. These are the other keys of each read:
# a key that the screen uses only as an attribute, a link, a page cursor or a condition, or does not use. A key that a screen
# starts to show as text needs a schema leaf and leaves this list.
NOT_SHOWN = {
    # A list row shows the task link, state, status, outcome, origin and submitted time.
    'list': {'.campaign_id', '.finished_at'},
    # The heading shows the task ID of the route; campaign_id and completion give links; the flags select a note; head is the cursor.
    'task': {'.task_id', '.campaign_id', '.attempts_truncated', '.publications_truncated', '.completion', '.head'},
    # A timeline row shows phase, time, code and publication; sequence is its attribute.
    'event': {'events[].sequence', 'events[].status', 'events[].outcome', 'events[].attempt_id', 'events[].execution_id'},
    # The attempt line shows number and attempt ID; the support list shows observation IDs only (TaskLineage.current gives only
    # usable support); costs_href is the costs link; the flags select a note.
    'lineage': {'.task_id', '.attempts[].run_id', '.attempts[].started_at', '.attempts[].finished_at', '.attempts_truncated',
                '.publications_truncated', '.support[].derivation_id', '.support[].run_id', '.support[].state', '.support_visible',
                '.support_truncated', '.costs_href'},
}


def _undeclared(value, kind, path=''):
    """R3-C1: the key paths of the wire value ``value`` that the TASK_DISPLAY kind ``kind`` (its JSON form, ``_schema``) does not declare."""
    if isinstance(value, dict) and 'fields' in kind:
        return [found for key, item in value.items()
                for found in ([f'{path}.{key}'] if key not in kind['fields'] else _undeclared(item, kind['fields'][key], f'{path}.{key}'))]
    if isinstance(value, list) and 'item' in kind:
        return [found for item in value for found in _undeclared(item, kind['item'], f'{path}[]')]
    if isinstance(value, dict) and 'actor' in kind:
        return [f'{path}.{key}' for key in value if key not in ('actor_id', 'kind')]
    return []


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
        # R3-C1: TASK_DISPLAY declares each key of the real TR1 row.
        assert set(_undeclared(item, _schema('list'))) <= NOT_SHOWN['list']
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
        events = client.get(f'/tasks/{task_id}/events')[1]['data']['events']
        report = screen(client.url, f'/tasks/{task_id}')
    # R3-C1: TASK_DISPLAY declares each key path of the real TR2 read and TR3 events.
    assert set(_undeclared(status, _schema('task'))) <= NOT_SHOWN['task']
    assert events and set(_undeclared(events, {'item': _schema('event')}, 'events')) <= NOT_SHOWN['event']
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
        # The plan of TR2 is the source-free projection of the owner plan: the same state, method and steps.
        'plan': (_plan_core(status['plan']), _plan_core(read['plan'])),
    }
    assert set(expected) == set(DETAIL_FACTS)
    for fact, (new, old) in expected.items():
        assert new == old, fact
    assert status['scope'].get('reference_count') == (len(read['scope']['references']) if 'references' in read['scope'] else None)
    assert 'references' not in status['scope']
    # T1 renders each fact: the state, a [data-fact] element per TR2 fact, the publication links and the panels.
    assert own(report, 'data-task-state', status['state']) and sorted(n['attrs']['data-fact'] for n in having(report, 'data-fact')) == sorted(T1_FACTS)
    assert [n['attrs']['data-publication-link'] for n in having(report, 'data-publication-link')] == status['publication_ids']
    # R3-C1: the coverage statements show their catalog text, keep their codes in `data-value` and never show as raw codes or JSON.
    statements = {key: read['coverage'][key] for key in COVERAGE_STATEMENTS if key in read['coverage']}
    en, prefixes = node_json('c.catalogs.en'), {'scope': 'task.coverageScope.', 'market_coverage': 'task.marketCoverage.'}
    assert set(statements) == set(prefixes)
    coverage = having(report, 'data-fact', 'coverage')[0]
    for key, code in statements.items():
        assert en[prefixes[key] + code] in coverage['own'] and code in coverage['attrs']['data-value'].split(' '), key
    assert statements['scope'] not in report['text'] and '{"' not in report['text']
    assert bool(having(report, 'data-task-discovery')) == (status['discovery_history'] is not None)
    assert bool(having(report, 'data-task-allowance')) == (status['daily_allowance'] is not None)
    assert len(having(report, 'data-i18n')) >= 8 * (status['interpretation'] is not None)
    if kind == 'assistant':
        assert status['proposal_approval']['proposal_id'] and having(report, 'data-link', 'proposal')
    if kind == 'discovery':
        assert status['discovery_history']['decision'] == 'skip' and having(report, 'data-link', 'prior-task')
    if kind == 'schedule':
        assert status['daily_allowance']['used'] == 1 and 'Used: 1' in report['text']


def _plan_core(value):
    if value is None:
        return None
    keys = ('number', 'kind', 'route', 'state', 'reason', 'stop_class', 'support_count', 'available_count')
    return value['state'], value['method_version'], value['revision'], [{key: step[key] for key in keys} for step in value['steps']]


def _allowance_core(value):
    return None if value is None else {key: value[key] for key in ('accounting_day', 'limit', 'used', 'remaining', 'enforcement')}


@pytest.mark.parametrize('kind', KINDS)
def test_e53_e82_parity_of_the_retired_lineage_page(stack, tmp_path, kind):
    tasks, task_id = built(kind, stack, tmp_path)
    trace = TaskLineage(tasks.db).read(task_id, HUMAN, include_synthetic=True)
    with served_tasks(tasks) as client:
        status = client.get(f'/tasks/{task_id}')[1]['data']
        read = client.get(f'/tasks/{task_id}/lineage?synthetic=true')[1]
        # A task with no support item is source-free; a withheld read has no stages.
        assert read['content_state'] in ('governed', 'source_free'), read['data']
        lineage = read['data']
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
    # R3-C1: TASK_DISPLAY declares each key path of the real TR4 read, and the inspector shows no JSON text.
    assert set(_undeclared(lineage, _schema('lineage'))) <= NOT_SHOWN['lineage']
    assert '{"' not in report['text']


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


def test_c7_the_plan_maps_equal_the_owner_values():
    """C7 and C5.1: the client maps have one entry for each state, decision, reason and class of the plan owner, with EN and KO text."""
    from smi_tasks.plans import codes

    maps = node_json('{state: Object.keys(c.TASK_PLAN_STEP_STATE_TEXT), decision: Object.keys(c.TASK_PLAN_DECISION_TEXT),'
                     'reason: Object.keys(c.TASK_PLAN_REASON_TEXT), shared: Object.keys(c.TASK_CODE_TEXT), stop: Object.keys(c.TASK_PLAN_STOP_CLASS_TEXT),'
                     'plan: Object.keys(c.TASK_PLAN_STATE_TEXT), en: Object.keys(c.catalogs.en), ko: Object.keys(c.catalogs.ko)}')
    assert set(codes.STEP_STATES) == {'planned', 'selected', 'stopped', 'returned', 'completed'} and set(codes.DECISIONS) == {'retrieve', 'stop'}
    reasons = codes.OWNER_REASONS
    assert len(reasons) == 22 and {'field_observed', 'field_still_unknown', 'source_failure', 'primary_source_failure'} <= reasons
    assert (set(maps['state']), set(maps['decision']), set(maps['stop']), set(maps['plan'])) == (
        set(codes.STEP_STATES), set(codes.DECISIONS), set(codes.STOP_CLASSES), set(codes.PLAN_STATES))
    # Each owner reason has its own text; each shared reason has one in this map or in the shared code map.
    assert reasons <= set(maps['reason']) <= codes.PLAN_REASONS <= set(maps['reason']) | set(maps['shared'])
    assert not set(maps['reason']) & set(maps['shared'])
    for prefix, name in (('task.planStepState.', 'state'), ('task.planDecision.', 'decision'), ('task.planReason.', 'reason'),
                         ('task.planStopClass.', 'stop'), ('task.planState.', 'plan')):
        assert {prefix + value for value in maps[name]} <= set(maps['en']) & set(maps['ko'])


def test_c12_the_value_maps_equal_the_owner_lists():
    """C12 (AC11) and C5.1: the client status, outcome, origin, execution and stage maps have one key for each owner value, with EN and KO text."""
    from smi_tasks import progress
    from smi_tasks import status as task_status

    maps = node_json('{status: Object.keys(c.TASK_STATUS_TEXT), outcome: Object.keys(c.TASK_OUTCOME_TEXT), origin: Object.keys(c.TASK_ORIGIN_TEXT),'
                     'execution: Object.keys(c.TASK_EXECUTION_TEXT), stage: Object.keys(c.TASK_STAGE_TEXT),'
                     'en: Object.keys(c.catalogs.en), ko: Object.keys(c.catalogs.ko)}')
    # The execution states of the `read` execution metadata (`smi_tasks/store.py`) and the stage values of `TaskLineage._stages`,
    # read with `ast` (R4-C10).
    writers = _writer_sets(ROOT)
    execution, stages = writers['execution'], writers['stage']
    assert len(execution) == 5 and len(stages) == 10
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


# The JSON form of TASK_DISPLAY: a code leaf gives its sorted map keys, a record its fields, a list its item.
_SCHEMA = ("(function shape(k) { const keys = maps => [...new Set(maps.flatMap(m => Object.keys(m)))].sort();"
           " return k.kind === 'code' ? {code: keys(k.maps)} : k.kind === 'actor' ? {actor: keys(k.code.maps)} : k.kind === 'counts' ? {counts: keys([k.map])}"
           " : k.kind === 'record' ? {fields: Object.fromEntries(Object.entries(k.fields).map(([n, f]) => [n, shape(f)]))}"
           " : k.kind === 'list' ? {item: shape(k.item)} : {leaf: k.kind}; })(c.TASK_DISPLAY.ROOT)")


def _schema(root):
    return node_json(_SCHEMA.replace('ROOT', root))


def test_r3_c1_the_display_schema_equals_the_wire_and_the_owner_sets():
    """R3-C1 (AC11, E23, E24, C5.1): each record of TASK_DISPLAY has the keys of its wire projection, and each code leaf has one map
    entry for each value of its owner set. The expected sets are the owner constants, the owner literals or literals of the writers."""
    from smi_tasks import progress
    from smi_tasks import status as task_status
    from smi_tasks.lineage import current
    from smi_tasks.plans import codes as plan_codes
    from smi_tasks.schedules.allowance import ScheduledPostAllowance

    task, lineage, row, event = _schema('task'), _schema('lineage'), _schema('list'), _schema('event')
    fields = lambda kind: set(kind['fields'])  # noqa: E731
    scope = task['fields']['scope']
    # The records have the keys of the closed TR2 and TR4 projections.
    assert fields(scope) == set(task_status.SCOPE_KEYS) | {'discovery', 'schedule', 'reference_count'}
    assert fields(scope['fields']['discovery']) == set(task_status.DISCOVERY_KEYS)
    assert fields(scope['fields']['schedule']) == set(task_status.SCHEDULE_KEYS) == fields(lineage['fields']['authority']['fields']['schedule'])
    assert fields(task['fields']['limits']) == set(task_status.LIMIT_KEYS) == set(current.LIMIT_KEYS) == fields(lineage['fields']['limits'])
    assert fields(task['fields']['historical_coverage']) == set(COVERAGE_KEYS) | set(COVERAGE_STATEMENTS)
    assert fields(task['fields']['discovery_history']) == set(task_status.HISTORY_KEYS)
    assert fields(task['fields']['daily_allowance']) == set(task_status.ALLOWANCE_KEYS) | {'counts', 'occurrence_counts'}
    assert fields(task['fields']['interpretation']) == {'status', 'catalog_count', 'published_claims', *task_status.INTERPRETATION_COUNTS}
    plan = task['fields']['plan']
    step = plan['fields']['steps']['item']
    assert fields(plan) == {'state', 'method_version', 'revision', 'value_policy_version', 'steps', 'result_statement'}
    assert fields(step) == set(task_status.PLAN_STEP_KEYS) == {
        'number', 'kind', 'route', 'purpose', 'field', 'namespace', 'state', 'decision', 'reason', 'stop_class', 'source_outcome',
        'field_support', 'earlier_unknown', 'estimate', 'bounds', 'avoidance', 'support_count', 'available_count', 'decided_at'}
    assert fields(plan['fields']['result_statement']) == set(plan_codes.STATEMENT_CODES)
    attempt = lineage['fields']['attempts']['item']
    assert fields(attempt['fields']['run']) == set(current.RUN_KEYS) | {'sources'}
    assert fields(lineage['fields']['authority']) == {'origin', 'initiator', 'scope_version', 'approval', *current.AUTHORITY_SCOPE_KEYS}
    # Each code leaf has one map entry for each owner value.
    codes = set(progress.EVENT_CODES) | {'unknown'}
    writers = _writer_sets(ROOT)
    discovery = writers['reason']
    # The codes of other owners that a step stores: 32 codes with the 18 reasons of the nickname fill were installed before S27.
    installed = {'live_discovery_disabled', 'live_discovery_credentials_required', 'live_operation_authorization_required',
                 'live_source_use_authorization_required', 'record_limit_reached', 'request_limit_reached', 'byte_limit_reached',
                 'cost_operation_already_executed', 'cost_operation_in_flight_or_uncertain', 'cost_accounting_period_inactive',
                 'cost_control_missing', 'cost_scope_paused', 'cost_coverage_unavailable', 'cost_allowance_exhausted'}
    expected = [
        (row, ('state',), set(progress.STATES)), (row, ('status',), set(task_status.STATUSES)), (row, ('outcome',), set(task_status.OUTCOMES)),
        (row, ('origin',), set(task_status.ORIGINS)),
        (task, ('scope', 'route'), set(task_status.TASK_ROUTES)), (task, ('scope', 'intent'), set(task_status.INTENTS)),
        (task, ('progress', 'phase'), set(task_status.PROGRESS_PHASES) | {'unknown'}),
        (task, ('historical_coverage', 'scope'), set(COVERAGE_STATEMENTS['scope'])),
        (task, ('historical_coverage', 'market_coverage'), set(COVERAGE_STATEMENTS['market_coverage'])),
        (task, ('failure', 'phase'), set(progress.FAILURE_PHASES)), (task, ('failure', 'code'), codes), (task, ('waiting', 'code'), codes),
        (task, ('interpretation', 'status'), set(task_status.INTERPRETATION_STATUSES)),
        # The CHECK of discovery_history.decision and the decision and reason literals of DiscoveryHistory.decide (R4-C10).
        (task, ('discovery_history', 'decision'), writers['decision']), (task, ('discovery_history', 'reason'), discovery),
        (task, ('discovery_history', 'outcome'), set(task_status.OUTCOMES)),
        (task, ('daily_allowance', 'enforcement'), writers['enforcement']),
        (plan, ('state',), set(plan_codes.PLAN_STATES)), (step, ('state',), set(plan_codes.STEP_STATES)),
        (step, ('decision',), set(plan_codes.DECISIONS)), (step, ('stop_class',), set(plan_codes.STOP_CLASSES)),
        (step, ('kind',), set(plan_codes.STEP_KINDS)), (step, ('purpose',), set(plan_codes.STEP_PURPOSES.values())),
        (step, ('field',), set(plan_codes.DETAIL_FIELDS)), (step, ('namespace',), {plan_codes.NAMESPACE}),
        (step, ('route',), set(task_status.TASK_ROUTES) - {'fixture-json'} | set(plan_codes.DETAIL_ROUTES)), (step, ('source_outcome',), set(plan_codes.SOURCE_OUTCOMES)),
        (step, ('field_support', 'state'), set(plan_codes.FIELD_SUPPORT_STATES)),
        (step['fields']['field_support']['fields']['fields']['item'], ('name',), set(plan_codes.SUPPORT_NAMES)),
        (step['fields']['field_support']['fields']['unresolved']['item'], ('reason',), set(plan_codes.UNRESOLVED_REASONS)),
        ({'fields': step['fields']['field_support']['fields']['unsupported']}, ('item',), set(plan_codes.UNSUPPORTED_NAMES)),
        (step, ('estimate', 'basis'), set(plan_codes.ESTIMATE_BASES.values())), (step, ('bounds', 'basis'), set(plan_codes.BOUND_BASES)),
        (step, ('bounds', 'charge_basis'), {plan_codes.CHARGE_BASIS}), (step, ('avoidance', 'reason'), set(plan_codes.AVOIDANCE_REASONS)),
        *((plan['fields']['result_statement'], (item, 'code'), set().union(*plan_codes.STATEMENT_CODES.values())) for item in plan_codes.STATEMENT_CODES),
        (event, ('phase',), set(progress.PHASES) | {'unknown'}), (event, ('code',), codes),
        (lineage, ('authority', 'origin'), set(task_status.ORIGINS)), (lineage, ('authority', 'route'), set(task_status.TASK_ROUTES)),
        # `evidence.finish` callers, the SQL writers and the column default write the run statuses (ingestion_runs.status is free text).
        (attempt, ('run', 'status'), writers['run_status']),
        (attempt, ('run', 'waiting', 'code'), codes),
        (lineage['fields']['publications']['item'], ('availability',), {'available', 'unavailable', 'synthetic_evidence_excluded'}),
    ]
    assert len(discovery) == 11 and 'unchanged_fresh_published' in discovery
    assert all(values for _, _, values in expected)
    for kind, path, values in expected:
        for key in path:
            kind = kind['fields'][key]
        assert set(kind['code']) == values, path
    reasons = set(step['fields']['reason']['code'])
    assert len(plan_codes.OWNER_REASONS) == 22 and len(installed) == 14 and installed <= plan_codes.SHARED_REASONS
    assert reasons >= plan_codes.PLAN_REASONS, plan_codes.PLAN_REASONS - reasons
    for name in ('counts', 'occurrence_counts'):
        assert set(task['fields']['daily_allowance']['fields'][name]['counts']) == set(ScheduledPostAllowance.dispositions)
    # The observation statuses of source_observations: the insert default and the `mark` and `SET status=` writers (R4-C10).
    assert set(attempt['fields']['run']['fields']['counts']['counts']) == writers['observation_status']
    # The actor kinds of progress.known_actor.
    actors = [task['fields']['initiator'], task['fields']['execution']['fields']['owner'], task['fields']['proposal_approval']['fields']['approver'],
              lineage['fields']['authority']['fields']['initiator'], attempt['fields']['producer'], attempt['fields']['resumed_by']['item']]
    assert len(actors) == 6
    assert all(set(actor['actor']) == {'human', 'automation'} for actor in actors)
    assert [progress.known_actor({'actor_id': 'a', 'kind': kind}) is not None for kind in ('human', 'automation', 'service')] == [True, True, False]


def _value_leaves(node):
    """The string literals that ``node`` can evaluate to: a literal, the branches of ``x if c else y``, the operands of
    ``or``/``and`` and the values of a dict literal. A comparison, a call or a subscript key gives nothing."""
    import ast

    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return {node.value}
    if isinstance(node, ast.IfExp):
        return _value_leaves(node.body) | _value_leaves(node.orelse)
    if isinstance(node, ast.BoolOp):
        return set().union(*(_value_leaves(value) for value in node.values))
    if isinstance(node, ast.Dict):
        return set().union(set(), *(_value_leaves(value) for value in node.values))
    return set()


def _writer_sets(root):
    """R4-C10: the owner value sets that the writers in ``root/src`` produce, read with ``ast`` and the schema SQL.

    - ``run_status``: the default of ``ingestion_runs.status``, the literal statuses of each ``evidence.finish`` call (a name
      argument reads the literals that its function assigns to that name) and each ``UPDATE ingestion_runs ... SET status='x'``.
    - ``observation_status``: the default of ``source_observations.status``, each ``evidence.mark`` literal and each
      ``UPDATE source_observations ... SET status='x'``.
    - ``enforcement``: the values of the ``'enforcement'`` dict key in ``smi_tasks/schedules/allowance.py``.
    - ``decision``: the values that ``DiscoveryHistory.decide`` assigns to ``decision`` and the CHECK of ``discovery_history``.
    - ``reason``: the values that ``decide`` assigns to ``reason``.
    - ``stage``: the values of ``TaskLineage._stages``; ``execution``: the ``execution.state`` values of ``smi_tasks/store.py``.
    """
    import ast
    import re

    src = root / 'src'
    found = {name: set() for name in ('run_status', 'observation_status', 'enforcement', 'decision', 'reason', 'stage', 'execution')}
    writers = {'finish': 'run_status', 'mark': 'observation_status'}
    tables = {'ingestion_runs': 'run_status', 'source_observations': 'observation_status'}
    for path in sorted(src.rglob('*.py')):
        tree = ast.parse(path.read_text(), filename=str(path))
        relative = path.relative_to(src).as_posix()
        for function in (node for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))):
            assigned = {}
            for statement in ast.walk(function):
                if isinstance(statement, ast.Assign):
                    for target in statement.targets:
                        names = [target] if isinstance(target, ast.Name) else target.elts if isinstance(target, ast.Tuple) else []
                        values = [statement.value] if isinstance(target, ast.Name) else (
                            statement.value.elts if isinstance(statement.value, ast.Tuple) else [])
                        for name, value in zip(names, values, strict=False):
                            if isinstance(name, ast.Name):
                                assigned.setdefault(name.id, set()).update(_value_leaves(value))
            for call in (node for node in ast.walk(function) if isinstance(node, ast.Call)):
                func = call.func
                receiver = getattr(func, 'value', None)
                receiver = getattr(receiver, 'attr', getattr(receiver, 'id', None))
                if isinstance(func, ast.Attribute) and func.attr in writers and receiver == 'evidence' and len(call.args) >= 2:
                    argument = call.args[1]
                    values = assigned.get(argument.id, set()) if isinstance(argument, ast.Name) else _value_leaves(argument)
                    found[writers[func.attr]] |= values
            if relative == 'smi_tasks/discovery/history.py' and function.name == 'decide':
                found['decision'] |= assigned.get('decision', set())
                found['reason'] |= assigned.get('reason', set())
            if relative == 'smi_tasks/lineage/__init__.py' and function.name == '_stages':
                found['stage'] |= set().union(*assigned.values()) | set().union(
                    set(), *(_value_leaves(node.value) for node in ast.walk(function) if isinstance(node, ast.Return) and node.value))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                for table, name in tables.items():
                    found[name] |= set(re.findall(rf"UPDATE\s+{table}\b[^;]*?\bSET\s+status\s*=\s*'([a-z_]+)'", node.value, re.S))
            if isinstance(node, ast.Dict):
                for key, value in zip(node.keys, node.values, strict=True):
                    if not isinstance(key, ast.Constant):
                        continue
                    if relative == 'smi_tasks/schedules/allowance.py' and key.value == 'enforcement':
                        found['enforcement'] |= _value_leaves(value)
                    if relative == 'smi_tasks/store.py' and key.value == 'execution' and isinstance(value, ast.Dict):
                        found['execution'] |= set().union(set(), *(_value_leaves(v) for k, v in zip(value.keys, value.values, strict=True)
                                                                   if isinstance(k, ast.Constant) and k.value == 'state'))
    for path in sorted(src.rglob('*.sql')):
        sql = path.read_text()
        for table, name in tables.items():
            for body in re.findall(rf'CREATE TABLE IF NOT EXISTS {table} \((.*?)\n\);', sql, re.S):
                found[name] |= set(re.findall(r"\bstatus TEXT NOT NULL DEFAULT '([a-z_]+)'", body))
        for check in re.findall(r"CHECK \(decision IN \(([^)]*)\)\)", sql):
            found['decision'] |= set(re.findall(r"'([a-z_]+)'", check))
    return found


def test_r4_c10_the_code_maps_equal_the_writer_literals_read_by_ast(tmp_path):
    """R4-C10 (step-back test plan 3): each code map whose owner set has no Python constant equals the set that an ``ast`` read
    of the writers in ``src`` gives; a copy of ``src`` with one more writer literal gives a different set."""
    task, lineage = _schema('task'), _schema('lineage')
    attempt = lineage['fields']['attempts']['item']
    maps = node_json('{execution: Object.keys(c.TASK_EXECUTION_TEXT), stage: Object.keys(c.TASK_STAGE_TEXT)}')
    leaves = {
        'run_status': set(attempt['fields']['run']['fields']['status']['code']),
        'observation_status': set(attempt['fields']['run']['fields']['counts']['counts']),
        'enforcement': set(task['fields']['daily_allowance']['fields']['enforcement']['code']),
        'decision': set(task['fields']['discovery_history']['fields']['decision']['code']),
        'reason': set(task['fields']['discovery_history']['fields']['reason']['code']),
        'stage': set(maps['stage']), 'execution': set(maps['execution']),
    }
    writers = _writer_sets(ROOT)
    assert len(writers) == 7
    assert all(writers.values()), writers
    assert writers == leaves
    # Independent literals (IMPLEM-022): the sets of the S13-r3 reading, so a reader that finds nothing cannot pass.
    assert writers['run_status'] == {'running', 'completed', 'partial', 'waiting'}
    assert writers['observation_status'] == {'pending', 'applied', 'quarantined', 'skipped'}
    assert writers['enforcement'] == {'atomic_unique_new_posts'} and writers['decision'] == {'retrieve', 'skip'}
    assert len(writers['reason']) == 11 and 'unchanged_fresh_published' in writers['reason']
    # Mutations on a copy of src: one more writer literal changes the set that the read gives.
    copy = tmp_path / 'copy'
    shutil.copytree(ROOT / 'src', copy / 'src', ignore=shutil.ignore_patterns('__pycache__', '*.pyc', 'static'))
    mutations = [
        ('run_status', 'smi_tasks/worker.py', "self.evidence.finish(run_id, 'completed', connection=connection)",
         "self.evidence.finish(run_id, 'completed', connection=connection)\n                        evidence.finish(run_id, 'failed')"),
        ('enforcement', 'smi_tasks/schedules/allowance.py', "'enforcement': 'atomic_unique_new_posts',",
         "'enforcement': 'atomic_unique_new_posts' if counts else 'best_effort',"),
        ('observation_status', 'smi_ingestion/runner.py', 'self.evidence.mark(observation.id, "quarantined", connection=connection)',
         'self.evidence.mark(observation.id, "quarantined" if counts else "rejected", connection=connection)'),
    ]
    for name, path, old, new in mutations:
        target = copy / 'src' / path
        original = target.read_text()
        assert original.count(old) == 1, (path, old)
        target.write_text(original.replace(old, new))
        mutated = _writer_sets(copy)
        target.write_text(original)
        assert mutated[name] != leaves[name] and mutated[name] - leaves[name], (name, mutated[name])


def test_r3_c1_no_task_render_site_bypasses_the_display_function():
    """R3-C1 static guard: T1 and the task_lineage inspector show values only through `taskDisplay`; the old helpers are gone."""
    client = ROOT / 'src/smi_review/static/client'
    tasks = (client / 'tasks.mjs').read_text()
    workspace = (client / 'workspace.mjs').read_text()
    start = workspace.index('function renderLineage(')
    lineage = workspace[start:workspace.index('\n  function ', start + 1)]
    catalogs = (client / 'catalogs.mjs').read_text()
    assert 'taskDisplay' in tasks and 'taskDisplay' in lineage
    for name, source in (('tasks.mjs', tasks), ('renderLineage', lineage)):
        for pattern in ('taskValue', 'taskText(', 'taskCodeText', 'JSON.stringify'):
            assert pattern not in source, f'{name}: {pattern}'
    # `show` is the generic value text of the workspace inspector; the lineage render does not use it.
    assert 'show(' not in lineage
    for pattern in ('function taskValue', 'function taskText', 'function taskCodeText'):
        assert pattern not in catalogs, pattern


def test_e66_t1_over_the_real_tr2_shows_not_found_for_an_unknown_task(stack, tmp_path):
    import uuid

    tasks, _, _, _ = campaign_task(stack, tmp_path)
    with served_tasks(tasks) as client:
        for path in ('/tasks/not-a-uuid', f'/tasks/{uuid.uuid4()}'):
            report = screen(client.url, path)
            assert own(report, 'data-task-state-text', 'not-found') == ['This task was not found.']
            assert not having(report, 'data-task-event') and not having(report, 'data-task-facts')


def test_r3_c1_no_key_is_both_declared_and_not_shown():
    """R3-C1: a key of NOT_SHOWN is not a leaf of TASK_DISPLAY, so each wire key has one place."""
    for root, paths in NOT_SHOWN.items():
        schema = {'item': _schema(root)} if root == 'event' else _schema(root)
        for path in paths:
            kind = schema
            for part in path.replace('[]', '.[]').strip('.').split('.')[1 if root == 'event' else 0:]:
                if part == '[]':
                    kind = kind['item']
                elif 'fields' in kind and part in kind['fields']:
                    kind = kind['fields'][part]
                else:
                    break
            else:
                raise AssertionError(f'{root}: {path} is declared and in NOT_SHOWN')
