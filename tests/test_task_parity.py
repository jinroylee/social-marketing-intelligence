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


# The JSON form of TASK_DISPLAY: a code leaf gives its sorted map keys, a record its fields, a list its item.
_SCHEMA = ("(function shape(k) { const keys = maps => [...new Set(maps.flatMap(m => Object.keys(m)))].sort();"
           " return k.kind === 'code' ? {code: keys(k.maps)} : k.kind === 'actor' ? {actor: keys(k.code.maps)} : k.kind === 'counts' ? {counts: keys([k.map])}"
           " : k.kind === 'record' ? {fields: Object.fromEntries(Object.entries(k.fields).map(([n, f]) => [n, shape(f)]))}"
           " : k.kind === 'list' ? {item: shape(k.item)} : {leaf: k.kind}; })(c.TASK_DISPLAY.ROOT)")


def _schema(root):
    return node_json(_SCHEMA.replace('ROOT', root))


def _assigned_literals(path, function, name):
    """The string literals that ``function`` in ``path`` assigns to the variable ``name`` (also as one target of a tuple)."""
    import ast

    found = set()
    for node in ast.walk(ast.parse((ROOT / path).read_text())):
        if isinstance(node, ast.FunctionDef) and node.name == function:
            for statement in ast.walk(node):
                if not isinstance(statement, ast.Assign):
                    continue
                for target in statement.targets:
                    if isinstance(target, ast.Name) and target.id == name and isinstance(statement.value, ast.Constant):
                        found.add(statement.value.value)
                    if isinstance(target, ast.Tuple) and isinstance(statement.value, ast.Tuple):
                        found |= {value.value for item, value in zip(target.elts, statement.value.elts, strict=True)
                                  if isinstance(item, ast.Name) and item.id == name and isinstance(value, ast.Constant)}
    return found


def test_r3_c1_the_display_schema_equals_the_wire_and_the_owner_sets():
    """R3-C1 (AC11, E23, E24, C5.1): each record of TASK_DISPLAY has the keys of its wire projection, and each code leaf has one map
    entry for each value of its owner set. The expected sets are the owner constants, the owner literals or literals of the writers."""
    from smi_tasks import progress
    from smi_tasks import status as task_status
    from smi_tasks.lineage import current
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
    assert fields(task['fields']['supplementation']) == {'state', 'decision', 'reason', 'current_support_count', 'available_count'}
    attempt = lineage['fields']['attempts']['item']
    assert fields(attempt['fields']['run']) == set(current.RUN_KEYS) | {'sources'}
    assert fields(lineage['fields']['authority']) == {'origin', 'initiator', 'scope_version', 'approval', *current.AUTHORITY_SCOPE_KEYS}
    # Each code leaf has one map entry for each owner value.
    codes = set(progress.EVENT_CODES) | {'unknown'}
    discovery = _assigned_literals('src/smi_tasks/discovery/history.py', 'decide', 'reason')
    supplementation = (_owner_literals('reason') | {'live_discovery_disabled', 'live_discovery_credentials_required', 'live_operation_authorization_required',
                       'live_source_use_authorization_required', 'record_limit_reached', 'request_limit_reached', 'byte_limit_reached',
                       'cost_operation_already_executed', 'cost_operation_in_flight_or_uncertain', 'cost_accounting_period_inactive',
                       'cost_control_missing', 'cost_scope_paused', 'cost_coverage_unavailable', 'cost_allowance_exhausted'})
    expected = [
        (row, ('state',), set(progress.STATES)), (row, ('status',), set(task_status.STATUSES)), (row, ('outcome',), set(task_status.OUTCOMES)),
        (row, ('origin',), set(task_status.ORIGINS)),
        (task, ('scope', 'route'), set(task_status.TASK_ROUTES)), (task, ('scope', 'intent'), set(task_status.INTENTS)),
        (task, ('progress', 'phase'), set(task_status.PROGRESS_PHASES) | {'unknown'}),
        (task, ('historical_coverage', 'scope'), set(COVERAGE_STATEMENTS['scope'])),
        (task, ('historical_coverage', 'market_coverage'), set(COVERAGE_STATEMENTS['market_coverage'])),
        (task, ('failure', 'phase'), set(progress.FAILURE_PHASES)), (task, ('failure', 'code'), codes), (task, ('waiting', 'code'), codes),
        (task, ('interpretation', 'status'), set(task_status.INTERPRETATION_STATUSES)),
        # The CHECK of discovery_history.decision ('retrieve','skip') and the reason literals of DiscoveryHistory.decide.
        (task, ('discovery_history', 'decision'), {'retrieve', 'skip'}), (task, ('discovery_history', 'reason'), discovery),
        (task, ('discovery_history', 'outcome'), set(task_status.OUTCOMES)),
        (task, ('daily_allowance', 'enforcement'), {'atomic_unique_new_posts'}),
        (task, ('supplementation', 'state'), set(task_status.SUPPLEMENTATION_STATES)),
        (task, ('supplementation', 'decision'), set(task_status.SUPPLEMENTATION_DECISIONS)),
        (event, ('phase',), set(progress.PHASES) | {'unknown'}), (event, ('code',), codes),
        (lineage, ('authority', 'origin'), set(task_status.ORIGINS)), (lineage, ('authority', 'route'), set(task_status.TASK_ROUTES)),
        # `IngestedEvidence.finish` callers and the column default write these run statuses (ingestion_runs.status is free text).
        (attempt, ('run', 'status'), {'running', 'completed', 'partial', 'waiting'}),
        (attempt, ('run', 'waiting', 'code'), codes),
        (lineage['fields']['publications']['item'], ('availability',), {'available', 'unavailable', 'synthetic_evidence_excluded'}),
    ]
    assert len(discovery) == 11 and 'unchanged_fresh_published' in discovery
    assert "CHECK (decision IN ('retrieve','skip'))" in (ROOT / 'src/smi_tasks/discovery/schema.sql').read_text()
    assert "'enforcement': 'atomic_unique_new_posts'" in (ROOT / 'src/smi_tasks/schedules/allowance.py').read_text()
    assert all(values for _, _, values in expected)
    for kind, path, values in expected:
        for key in path:
            kind = kind['fields'][key]
        assert set(kind['code']) == values, path
    reasons = set(task['fields']['supplementation']['fields']['reason']['code'])
    assert len(supplementation) == 32 and supplementation <= reasons, supplementation - reasons
    for name in ('counts', 'occurrence_counts'):
        assert set(task['fields']['daily_allowance']['fields'][name]['counts']) == set(ScheduledPostAllowance.dispositions)
    # The observation statuses of source_observations: the insert default and the `mark` and `SET status=` writers.
    assert set(attempt['fields']['run']['fields']['counts']['counts']) == {'pending', 'applied', 'quarantined', 'skipped'}
    # The actor kinds of progress.known_actor.
    actors = [task['fields']['initiator'], task['fields']['execution']['fields']['owner'], task['fields']['proposal_approval']['fields']['approver'],
              lineage['fields']['authority']['fields']['initiator'], attempt['fields']['producer'], attempt['fields']['resumed_by']['item']]
    assert len(actors) == 6
    assert all(set(actor['actor']) == {'human', 'automation'} for actor in actors)
    assert [progress.known_actor({'actor_id': 'a', 'kind': kind}) is not None for kind in ('human', 'automation', 'service')] == [True, True, False]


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
