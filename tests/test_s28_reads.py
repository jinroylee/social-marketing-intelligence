"""S28 AC9 to AC11, AC13 and AC14: storage, migration, plan reads, the readers of the published evidence and the cost close."""

from datetime import timedelta
import json
from pathlib import Path
import re

import psycopg
import pytest

from s27_legacy import restore
from s27_support import PLAN_TABLES, Interrupted, execute, interrupt, plan_rows, query, result, rows, step, work
from s28_support import METRICS, PM, POST_METRICS, POSTS, ROUTE, UNSUPPORTED, VERSION, Detail, broad, metrics_row, ph
from smi_costs import UsageAccounting
from smi_ingestion.contracts import RunLimits
from smi_knowledge import KnowledgePublications, KnowledgeQueries, KnowledgeStore, QueryScope
from smi_knowledge.graph import GraphScope, KnowledgeGraph
from smi_tasks.plans import AcquisitionPlan
from support.clock import BASE
from task_events_support import served_tasks
from test_knowledge import CATALOG
from test_s27_avoidance import newer_tasks
from test_supplementation import boundary, profile
from test_tasks import HUMAN

UNREADABLE = {'state': 'unreadable', 'code': 'task_value_unreadable'}
LEGACY = {'state': 'legacy_unrecorded', **dict.fromkeys(('requested', 'returned', 'records', 'fields', 'unresolved', 'unsupported'))}
ELEVEN = {'max_requests': 10, 'max_pages': 10, 'max_records': 11}
PENDING = (202, {'snapshot_id': 'sd_hidden1'})
RECORDED = Path(__file__).parent / 'fixtures/s28/plans.json'


@pytest.fixture
def detail(stack, tmp_path, monkeypatch):
    return lambda *replies, **options: Detail(stack, tmp_path, monkeypatch, *replies, **options)


def status_of(tasks, task_id):
    """The TR2 body over HTTP and its bytes; it answers 200 for each stored value."""
    with served_tasks(tasks) as client:
        status, body = client.get(f'/tasks/{task_id}')
    assert status == 200
    return body['data']


def plans_of(owner, task_id):
    return owner.tasks.read(task_id, HUMAN)['plan'], status_of(owner.tasks, task_id)['plan']


def posts(owner_factory, *changes, **options):
    return owner_factory(broad(), ph(max(len(changes), options.pop('count', 10)), *changes), kind='post_history', limits=ELEVEN, **options)


# --- AC10: the migration ---

def test_e100_the_migration_adds_one_empty_column_two_times(detail):
    owner = detail(broad(), PM, broad(1235), broad(1236))
    owner.run('completed')
    owner.run('stopped')
    task_id = owner.submit('selected')
    with pytest.raises(Interrupted):
        owner.work(task_id, before_commit=interrupt('plan_selection'))
    execute(owner, 'ALTER TABLE acquisition_plan_steps DROP COLUMN field_support')
    before = plan_rows(owner)
    assert {json.loads(row)['state'] for row in before['acquisition_plan_steps']} >= {'completed', 'stopped', 'planned'}
    for _ in range(2):
        AcquisitionPlan(owner.db).migrate()
        after = plan_rows(owner)
        assert {table: after[table] for table in PLAN_TABLES if table != 'acquisition_plan_steps'} == {
            table: before[table] for table in PLAN_TABLES if table != 'acquisition_plan_steps'}
        found = [json.loads(row) for row in after['acquisition_plan_steps']]
        assert [row.pop('field_support') for row in found] == [None] * len(found)
        assert sorted(json.dumps(row, sort_keys=True) for row in found) == sorted(
            json.dumps(json.loads(row), sort_keys=True) for row in before['acquisition_plan_steps'])
    column, = query(owner, "SELECT data_type,is_nullable FROM information_schema.columns WHERE table_schema=current_schema() "
                           "AND table_name='acquisition_plan_steps' AND column_name='field_support'")
    assert (column['data_type'], column['is_nullable']) == ('jsonb', 'YES')


@pytest.mark.parametrize(('state', 'field_state', 'expected'), [
    ('completed', 'observed', LEGACY), ('completed', None, LEGACY), ('stopped', 'observed', LEGACY), ('stopped', None, None),
    ('planned', None, None), ('selected', None, None), ('returned', 'not_returned', LEGACY)])
def test_e101_a_step_from_before_s28_reads_as_legacy(detail, state, field_state, expected):
    owner = detail(broad(), PM)
    done = owner.run()
    execute(owner, "UPDATE acquisition_plan_steps SET field_support=NULL,state=%s,field_state=%s,stop_class=%s WHERE number=2",
            (state, field_state, 'source_failed' if state == 'stopped' else None))
    for plan in plans_of(owner, done['task_id']):
        assert plan['steps'][1]['field_support'] == expected and plan['steps'][0]['field_support'] is None


@pytest.mark.parametrize(('name', 'expected'), [('terminal', LEGACY), ('terminal-stale', None), ('returned-applied', LEGACY), ('returned-pending', LEGACY)])
def test_e101_e103_an_imported_document_reads_as_legacy(stack, tmp_path, monkeypatch, verification_clock, name, expected):
    tasks, evidence, task_id, _ = restore(name, stack, tmp_path, verification_clock)
    calls = boundary(monkeypatch, [])
    if name.startswith('returned'):
        assert result(work(tasks, evidence, task_id), 2) == ('completed', 'field_observed', None)
    found = status_of(tasks, task_id)['plan']['steps'][-1]
    assert (found['field_support'], found['earlier_unknown'], calls) == (expected, None, [])


@pytest.mark.parametrize(('phase', 'number', 'state'), [('plan_selection', 1, 'planned'), ('plan_permission', 1, 'selected'), ('evidence', 2, 'returned')])
def test_e102_a_step_of_s28_is_never_legacy(detail, phase, number, state):
    owner = detail(broad(), PM)
    task_id = owner.submit()
    with pytest.raises(Interrupted):
        owner.work(task_id, before_commit=interrupt(phase, number))
    stored = query(owner, 'SELECT state FROM acquisition_plan_steps WHERE number=2')[0]['state']
    assert stored == state
    for plan in plans_of(owner, task_id):
        support = plan['steps'][1]['field_support']
        assert (support is None) == (state != 'returned') and (support or {}).get('state') != 'legacy_unrecorded'


@pytest.mark.parametrize('case', ['E2', 'E3', 'E44', 'E90'])
def test_e104_the_plan_tables_hold_no_source_value(detail, case):
    if case in ('E2', 'E90'):
        owner = detail(broad(), PM if case == 'E2' else PENDING)
    else:
        owner = posts(detail, *({'profile_id': '5555'},) * (1 if case == 'E44' else 0), count=4)
    owner.run()
    stored = ''.join(row for values in plan_rows(owner).values() for row in values)
    # A hexadecimal ID can hold these digits by chance, so a number counts only when it stands alone.
    assert re.findall(r'(?<![0-9A-Za-z-])(?:8001|5555)(?![0-9A-Za-z-])', stored) == []
    assert not [text for text in ('2026-09-01', '/video/', '"followers": 100', 'sd_', 'dummy-secret') if text in stored]


BASE_CHECK = """ALTER TABLE cost_route_controls DROP CONSTRAINT IF EXISTS cost_route_controls_max_units_check;
ALTER TABLE cost_route_controls ADD CONSTRAINT cost_route_controls_max_units_check
    CHECK ((adapter_id = 'x-recent-search' AND max_units = 10) OR (adapter_id <> 'x-recent-search' AND max_units = 1));"""


def test_e194_a_build_before_s28_refuses_a_detail_binding_and_changes_nothing(detail):
    owner = detail()
    check = "SELECT pg_get_constraintdef(oid) AS text FROM pg_constraint WHERE conname='cost_route_controls_max_units_check' AND connamespace=current_schema()::regnamespace"
    before = rows(owner, 'cost_route_controls'), query(owner, check)
    with pytest.raises(psycopg.errors.CheckViolation):
        execute(owner, BASE_CHECK)
    assert (rows(owner, 'cost_route_controls'), query(owner, check)) == before
    UsageAccounting(owner.db).migrate()
    assert (rows(owner, 'cost_route_controls'), query(owner, check)) == before


# --- AC9: the close of the operation ---

@pytest.mark.parametrize(('units', 'actual', 'outstanding', 'failures'), [('4', '4', '1', 0), ('11', '11', '1', 1)])
def test_e86_only_the_final_reconciliation_closes_the_commitment(detail, units, actual, outstanding, failures):
    owner = posts(detail, count=4)
    task_id = owner.run()['task_id']
    before = owner.costs.allowance('live-oct', HUMAN)
    assert (before['outstanding_amount'], before['actual_amount']) == ('11', '0')
    operation, = [item for item in owner.costs.list(HUMAN, task_id=task_id) if ':detail:' in item['request_id']]
    now = BASE.isoformat()
    receipt = owner.costs.reconcile_usage(operation['operation_id'], HUMAN, reconciliation_id='final-bill', measurement_id='bill', units=units,
        rate_version='operator-test-only', measured_at=now, reconciled_at=now, provenance='operator-test-final', evidence_id='simulated-final-report',
        outcome='succeeded', settle_admission=True, measurement_basis='provider_reported')
    after = owner.costs.allowance('live-oct', HUMAN)
    assert (after['outstanding_amount'], after['actual_amount'], receipt['status']) == (outstanding, actual, 'recorded')
    found, = query(owner, "SELECT count(*) AS n FROM cost_entries WHERE kind='meter_failure'")
    assert found['n'] == failures


# --- AC11: the reads ---

def stored_support(owner):
    return query(owner, 'SELECT field_support FROM acquisition_plan_steps WHERE number=2')[0]['field_support']


DAMAGED = ['[]', '"x"', '5', '{}', 'extra', 'no returned', 'observed true', 'observed -1', 'observed "1"', 'observed 1e400', 'observed ' + '9' * 4301,
           '101 items', 'deep', 'sum of a name', 'sum of the reasons', 'unknown reason', 'unknown name', 'missing name', 'other order', 'repeated name',
           'repeated reason', 'zero reason', 'unknown unsupported', 'unsupported object', 'requested 2', 'requested 0', 'more returned',
           'no unsupported', 'unsupported of the other route', 'first unsupported missing', 'other order of unsupported']


@pytest.mark.parametrize('case', DAMAGED, ids=[case[:24] for case in DAMAGED])
def test_e110_e111_a_damaged_value_hides_only_this_member(detail, case):
    owner = detail(broad(), PM)
    task_id = owner.run()['task_id']
    good, value = plans_of(owner, task_id), stored_support(owner)
    fields = value['fields']
    raw = None
    if case[0] in '["5{':
        raw = case
    elif case.startswith('observed '):
        raw = json.dumps(value).replace('"observed": 1', '"observed": ' + case.split(' ', 1)[1], 1)
    elif case == 'deep':
        raw = '[' * 5000 + ']' * 5000
    else:
        changes = {
            'extra': {'extra': 1}, '101 items': {'fields': [dict(fields[0], name=f'n{n}') for n in range(101)]},
            'sum of a name': {'fields': [dict(fields[0], observed=0), *fields[1:]]}, 'sum of the reasons': {'unresolved': [{'reason': 'missing_stable_id', 'count': 1}]},
            'unknown reason': {'requested': 1, 'records': 0, 'fields': [dict(item, observed=0) for item in fields], 'unresolved': [{'reason': 'new_reason', 'count': 1}]},
            'unknown name': {'fields': [dict(fields[0], name='brightdata.new.v1'), *fields[1:]]}, 'missing name': {'fields': fields[1:]},
            'other order': {'fields': fields[::-1]}, 'repeated name': {'fields': [fields[0], *fields[:3]]},
            'repeated reason': {'records': 1, 'unresolved': [{'reason': 'missing_stable_id', 'count': 0}] * 2},
            'zero reason': {'unresolved': [{'reason': 'missing_stable_id', 'count': 0}]}, 'unknown unsupported': {'unsupported': ['new_name']},
            'unsupported object': {'unsupported': [{'name': 'nickname'}]}, 'requested 2': {'requested': 2}, 'requested 0': {'requested': 0},
            'more returned': {'returned': 2}, 'no unsupported': {'unsupported': []}, 'unsupported of the other route': {'unsupported': ['profile_metrics']},
            'first unsupported missing': {'unsupported': UNSUPPORTED[1:]}, 'other order of unsupported': {'unsupported': UNSUPPORTED[::-1]}}
        raw = json.dumps({key: item for key, item in value.items() if key != 'returned'} if case == 'no returned' else {**value, **changes[case]})
    execute(owner, 'UPDATE acquisition_plan_steps SET field_support=%s::jsonb WHERE number=2', (raw,))
    for before, after in zip(good, plans_of(owner, task_id), strict=True):
        assert after['steps'][1]['field_support'] == UNREADABLE
        assert {key: item for key, item in after['steps'][1].items() if key != 'field_support'} == {
            key: item for key, item in before['steps'][1].items() if key != 'field_support'}


def damaged(owner, task_id, **changes):
    """Change the stored field support of step 2; return the step of the owner read and of TR2."""
    value = stored_support(owner)
    execute(owner, 'UPDATE acquisition_plan_steps SET field_support=%s::jsonb WHERE number=2', (json.dumps({**value, **changes}),))
    found = [plan['steps'][1] for plan in plans_of(owner, task_id)]
    execute(owner, 'UPDATE acquisition_plan_steps SET field_support=%s::jsonb WHERE number=2', (json.dumps(value),))
    return found


@pytest.mark.parametrize('changes', [{'requested': 2}, {'requested': 9}, {'unsupported': []}, {'unsupported': ['profile_metrics']},
                                     {'unsupported': UNSUPPORTED[1:]}])
def test_d7_field_support_that_does_not_agree_with_its_step_is_not_readable(detail, changes):
    owner = detail(broad(), ph(2), kind='post_history', limits=ELEVEN)
    task_id = owner.run()['task_id']
    good = [plan['steps'][1] for plan in plans_of(owner, task_id)]
    assert [(found['bounds']['records'], found['field_support']['state'], found['field_support']['requested']) for found in good] == [(10, 'recorded', 10)] * 2
    assert damaged(owner, task_id, **changes) == [{**found, 'field_support': UNREADABLE} for found in good]


def test_d7_a_nickname_step_has_the_unsupported_names_of_its_route(detail):
    owner = detail(broad(), (200, [profile()]), kind='nickname', version='missing-nickname-v1', route='brightdata-tiktok-profile')
    task_id = owner.run()['task_id']
    good = [plan['steps'][1] for plan in plans_of(owner, task_id)]
    assert [found['field_support']['unsupported'] for found in good] == [['account_equivalence_unestablished', 'biography', 'profile_metrics']] * 2
    for names in (['caption'], [], UNSUPPORTED):
        assert damaged(owner, task_id, unsupported=names) == [{**found, 'field_support': UNREADABLE} for found in good]


@pytest.mark.parametrize(('statement', 'state'), [
    ('UPDATE acquisition_plan_steps SET bounds=NULL WHERE number=2', 'recorded'), ("UPDATE acquisition_plan_steps SET bounds='[]' WHERE number=2", 'recorded'),
    ("UPDATE acquisition_plan_steps SET route='' WHERE number=2", 'recorded'), ("UPDATE acquisition_plan_steps SET route='tiktok-web' WHERE number=2", 'unreadable'),
    ("UPDATE acquisition_plan_steps SET route='no-route' WHERE number=2", 'unreadable')],
    ids=['null bounds', 'damaged bounds', 'damaged route', 'route of another kind', 'unknown route'])
def test_d7_another_damaged_member_hides_only_the_check_that_needs_it(detail, statement, state):
    owner = detail(broad(), ph(2), kind='post_history', limits=ELEVEN)
    task_id = owner.run()['task_id']
    execute(owner, statement)
    assert [plan['steps'][1]['field_support']['state'] for plan in plans_of(owner, task_id)] == [state] * 2


def test_e111_the_names_follow_the_version_of_the_step(detail):
    owner = detail(broad(), PM)
    task_id = owner.run()['task_id']
    for version, state in (('supplementary-detail-v9', 'unreadable'), ('missing-nickname-v1', 'unreadable'), (VERSION, 'recorded')):
        execute(owner, "UPDATE acquisition_plan_steps SET estimate=jsonb_set(estimate,'{policy_version}',%s::jsonb) WHERE number=2", (json.dumps(version),))
        assert plans_of(owner, task_id)[1]['steps'][1]['field_support']['state'] == state
    # An estimate that is not readable hides itself only: each installed version of the names can then agree.
    execute(owner, "UPDATE acquisition_plan_steps SET estimate='[]' WHERE number=2")
    found = plans_of(owner, task_id)[1]['steps'][1]
    assert (found['estimate'], found['field_support']['state']) == (UNREADABLE, 'recorded')


def test_e112_a_read_changes_no_row_and_makes_no_request(detail):
    owner = detail(broad(), PM)
    task_id = owner.run()['task_id']
    tables = [row['name'] for row in query(owner, 'SELECT table_name AS name FROM information_schema.tables WHERE table_schema=current_schema()')]
    before = {table: rows(owner, table) for table in tables}
    assert plans_of(owner, task_id) == plans_of(owner, task_id)
    assert {table: rows(owner, table) for table in tables} == before and len(owner.calls) == 2


def test_e114_e115_the_step_has_two_new_keys_and_the_body_is_bounded(detail):
    owner = posts(detail)
    task_id = owner.run()['task_id']
    data = status_of(owner.tasks, task_id)
    for found in data['plan']['steps']:
        assert list(found) == ['number', 'kind', 'route', 'purpose', 'field', 'namespace', 'state', 'decision', 'reason', 'stop_class', 'source_outcome',
                               'field_support', 'earlier_unknown', 'estimate', 'bounds', 'avoidance', 'support_count', 'available_count', 'decided_at']
    assert len(data['plan']['steps'][1]['field_support']['fields']) == 8 and len(json.dumps(data)) < 1_048_576
    owned = list(owner.tasks.read(task_id, HUMAN)['plan']['steps'][1])
    assert owned[owned.index('source_outcome'):][1:3] == ['field_support', 'earlier_unknown']


def test_e192_earlier_unknown_counts_only_earlier_tasks_of_the_target_and_field(detail):
    owner = detail(broad(), PENDING, broad(1235), PENDING, broad(1236), PENDING, broad(1237, profile_id='5555'), (200, [metrics_row(id='5555')]),
                   broad(1238), (200, [profile()]))
    done = [owner.run(name) for name in ('one', 'two', 'three')]
    other = owner.run('other', native_id='5555')
    owner.configure('nickname')
    done += [other, owner.run('nickname')]
    counts = [status_of(owner.tasks, task['task_id'])['plan']['steps'][1]['earlier_unknown'] for task in done]
    assert counts == [0, 1, 2, 0, None]
    assert [status_of(owner.tasks, task['task_id'])['plan']['steps'][0]['earlier_unknown'] for task in done] == [None] * 5


def test_e192_only_the_100_newest_earlier_tasks_count(detail, monkeypatch):
    owner = detail(broad(), PENDING, broad(1235), PENDING, broad(1236), PM)
    owner.run('one')
    owner.run('two')
    done = owner.run('three')
    assert step(done, 2)['earlier_unknown'] == 2
    monkeypatch.setattr('smi_tasks.plans.EARLIER_TASKS', 1)
    assert step(owner.tasks.read(done['task_id'], HUMAN), 2)['earlier_unknown'] == 1


def unknown_of(owner, task_id):
    """``earlier_unknown`` of the detail step; the owner read and TR2 agree."""
    own, shown = (plan['steps'][1]['earlier_unknown'] for plan in plans_of(owner, task_id))
    assert own == shown
    return own


def submitted(owner, task_id, moment):
    execute(owner, 'UPDATE acquisition_tasks SET submitted_at=%s WHERE id=%s', (moment, task_id))


def test_d6_the_unknown_task_counts_at_position_100_and_not_at_position_101(detail):
    owner = detail(broad(), PENDING, broad(1235), PM)
    first = owner.run('one')['task_id']
    newer_tasks(owner, 99)
    task_id = owner.run('last')['task_id']
    assert unknown_of(owner, task_id) == 1
    # One more task between the unknown task and this one moves the unknown task to position 101.
    between = owner.submit('between')
    [found] = query(owner, 'SELECT submitted_at FROM acquisition_tasks WHERE id=%s', (first,))
    submitted(owner, between, found['submitted_at'] + timedelta(microseconds=1))
    assert unknown_of(owner, task_id) == 0


def test_d6_another_kind_and_another_native_id_do_not_count(detail):
    owner = detail(broad(), PENDING, broad(1235), PENDING, broad(1236, profile_id='5555'), PENDING, broad(1237), PM)
    owner.run('same')
    owner.configure('post_history')
    owner.run('kind')
    owner.configure('profile_metrics')
    owner.run('account', native_id='5555')
    assert [found['stop_class'] for found in query(owner, 'SELECT stop_class FROM acquisition_plan_steps WHERE number=2')] == ['response_unknown'] * 3
    assert unknown_of(owner, owner.run('last')['task_id']) == 1


def test_d6_the_task_id_orders_two_tasks_of_one_time(detail):
    owner = detail(broad(), PENDING, broad(1235), PENDING)
    tasks = sorted(owner.run(name)['task_id'] for name in ('one', 'two'))
    for task_id in tasks:
        submitted(owner, task_id, BASE)
    assert [unknown_of(owner, task_id) for task_id in tasks] == [0, 1]


def test_d6_the_time_of_the_submission_decides_and_not_the_time_of_the_result(detail):
    owner = detail(broad(), PENDING, broad(1235), PENDING)
    first, second = owner.submit('one'), owner.submit('two')
    owner.work(second)
    assert unknown_of(owner, second) == 0
    assert result(owner.work(first), 2)[2] == 'response_unknown'
    assert [unknown_of(owner, task_id) for task_id in (first, second)] == [0, 1]


# --- AC14 and AC11: the recorded values of the client ---

def scenario(factory, name):
    """Run the last task of one row and return its TR2 plan with a fixed decision time."""
    if name in ('E2', 'E70'):
        owner = factory(broad(), PM, broad(1235))
        done = owner.run('one')
        done = owner.run('two') if name == 'E70' else done
    elif name == 'E90':
        owner = factory(broad(), PENDING)
        done = owner.run()
    elif name == 'E185':
        owner = factory(broad(), (200, []), kind='post_history')
        done = owner.run()
    elif name == 'E101':
        owner = factory(broad(), PM)
        done = owner.run()
        execute(owner, 'UPDATE acquisition_plan_steps SET field_support=NULL WHERE number=2')
    elif name == 'E192':
        owner = factory(broad(), PENDING, broad(1235), PM)
        owner.run('one')
        done = owner.run('two')
    else:
        changes = {'E3': (), 'E42': ({'share_count': ...}, {'share_count': 'x'}, {}), 'E200': ({'profile_id': '5555'},) * 9}[name]
        owner = posts(factory, *changes, count=3 if name == 'E42' else 10)
        done = owner.run()
    plan = status_of(owner.tasks, done['task_id'])['plan']
    for found in plan['steps']:
        assert re.fullmatch(r'\d{4}-\d\d-\d\dT.*\+00:00', found['decided_at'])
        found['decided_at'] = '2026-11-01T00:00:03+00:00'
    return plan


SCENARIOS = ['E2', 'E3', 'E42', 'E70', 'E90', 'E101', 'E185', 'E192', 'E200']


@pytest.mark.parametrize('name', SCENARIOS)
def test_e113_the_recorded_plans_of_the_client_are_real_responses(detail, name):
    assert scenario(detail, name) == json.loads(RECORDED.read_text())[name]


@pytest.mark.parametrize(('name', 'decision', 'second', 'counts', 'freshness', 'records'), [
    ('E2', 'plan_completed', ('completed', None), (2, 2, 2), 'not_compared', 10), ('E3', 'plan_completed', ('completed', None), (2, 2, 2), 'not_compared', 11),
    ('E70', 'plan_stopped', ('stopped', 'low_marginal_value'), (1, 1, 1), 'capture_unknown', 10),
    ('E90', 'plan_stopped', ('stopped', 'response_unknown'), (2, 1, 1), 'not_compared', 10)])
def test_e140_e141_the_statement_has_the_literal_values(name, decision, second, counts, freshness, records):
    plan = json.loads(RECORDED.read_text())[name]
    found = plan['result_statement']
    assert found['decision'] == {'code': decision, 'data': {'steps': [{'number': 1, 'state': 'completed', 'stop_class': None},
                                                                      {'number': 2, 'state': second[0], 'stop_class': second[1]}]}}
    assert found['population'] == {'code': 'approved_query_sample', 'data': {'route': 'brightdata-tiktok-keyword', 'subject_count': 1}}
    assert found['market_coverage'] == {'code': 'unknown', 'data': {}}
    assert found['source_coverage']['data'] == dict(zip(('requests_used', 'returned_records', 'published_members'), counts, strict=True))
    assert found['time_window'] == {'code': 'publication_window', 'data': {'published_from': '2026-10-01T00:00:00Z',
                                                                         'published_before': '2026-10-10T00:00:00Z'}}
    assert found['method_versions']['data'] == {'plan': 'broad-detail-plan-v1', 'capability_registry': 'source-capabilities-v1',
                                                'selection_policy': None, 'value_policy': VERSION}
    assert found['evidence'] == {'code': 'support_counts', 'data': {'support_count': 2, 'available_count': 2}}
    assert (found['uncertainty']['code'], found['freshness']['code'], found['limits']['code']) == ('estimate_not_measurement', freshness, 'hard_limits')
    limits = found['limits']['data']
    assert [limits[key] for key in ('max_requests', 'max_pages', 'max_records')] == [10, 10, records] and limits['max_bytes'] > 0
    assert not re.search('price|rate"|amount', json.dumps(plan))


@pytest.mark.parametrize(('body', 'max_records', 'decision', 'second', 'returned'), [
    ([], 10, 'plan_completed', {'number': 2, 'state': 'completed', 'stop_class': None}, 1),
    (ph(11)[1], 11, 'plan_stopped', {'number': 2, 'state': 'stopped', 'stop_class': 'source_failed'}, 2)], ids=['E185', 'E47'])
def test_d10_the_ten_items_of_an_empty_and_of_a_refused_response(detail, body, max_records, decision, second, returned):
    owner = detail(broad(), (200, body), kind='post_history', limits={**ELEVEN, 'max_records': max_records})
    task_id = owner.run()['task_id']
    assert status_of(owner.tasks, task_id)['plan']['result_statement'] == {
        'decision': {'code': decision, 'data': {'steps': [{'number': 1, 'state': 'completed', 'stop_class': None}, second]}},
        'population': {'code': 'approved_query_sample', 'data': {'route': 'brightdata-tiktok-keyword', 'subject_count': 1}},
        'market_coverage': {'code': 'unknown', 'data': {}},
        'source_coverage': {'code': 'bounded_sample', 'data': {'requests_used': 2, 'returned_records': returned, 'published_members': 1}},
        'time_window': {'code': 'publication_window', 'data': {'published_from': '2026-10-01T00:00:00Z', 'published_before': '2026-10-10T00:00:00Z'}},
        'method_versions': {'code': 'registered', 'data': {'plan': 'broad-detail-plan-v1', 'capability_registry': 'source-capabilities-v1',
                                                           'selection_policy': None, 'value_policy': 'supplementary-detail-v1'}},
        'evidence': {'code': 'support_counts', 'data': {'support_count': 2, 'available_count': 2}},
        'uncertainty': {'code': 'estimate_not_measurement', 'data': {}},
        'freshness': {'code': 'not_compared', 'data': {}},
        'limits': {'code': 'hard_limits', 'data': {'max_requests': 10, 'max_pages': 10, 'max_records': max_records,
                                                   'max_bytes': RunLimits(**ELEVEN).max_bytes}}}


# --- AC13: publication before use ---

def search(owner, text, request_id):
    return KnowledgeQueries(owner.db).search(QueryScope(text=text), HUMAN, request_id=request_id)['members']


def test_e130_the_search_finds_the_evidence_only_after_the_publication(detail):
    owner = posts(detail)
    task_id = owner.submit()
    with pytest.raises(Interrupted):
        owner.work(task_id, before_commit=interrupt('publication'))
    assert search(owner, '9876', 'before') == []
    done = owner.work(task_id)
    found = search(owner, '9876', 'after')
    assert {m['namespace'] for member in found for m in member['metrics']} == {'tiktok:public', 'brightdata:tiktok-posts'}
    assert done['outcome'] == 'usable_update' and len(owner.calls) == 2


def test_e131_no_result_joins_the_metrics_of_the_two_routes(detail):
    owner = posts(detail)
    owner.run()
    by_route = {}
    for member in search(owner, '9876', 'both'):
        for found in member['metrics']:
            by_route.setdefault(found['namespace'], set()).add(found['definition'])
    assert by_route['tiktok:public'] == set(POST_METRICS) and not by_route['tiktok:public'] & by_route['brightdata:tiktok-posts']


def test_e132_a_withdrawn_member_shows_no_value(detail):
    owner = detail(broad(), PM)
    done = owner.run()
    extra = KnowledgePublications(owner.db).read(done['publication_ids'][0], HUMAN)['members'][1]
    owner.evidence.revoke(extra['observation_id'])
    found = status_of(owner.tasks, done['task_id'])['plan']['steps'][1]
    assert (found['available_count'], found['support_count'], found['reason'], found['field_support']['records']) == (0, 1, 'field_observed', 1)
    member = KnowledgePublications(owner.db).read(done['publication_ids'][0], HUMAN)['members'][1]
    assert member['availability'] != 'available' and not member.get('metrics')
    assert not [m for item in search(owner, '9876', 'withdrawn') for m in item['metrics'] if m['definition'] in METRICS]


def test_e133_the_graph_joins_each_post_to_the_public_account(detail):
    owner = posts(detail)
    owner.run()
    graph = KnowledgeGraph(owner.db)
    graph.migrate()
    found = graph.search(GraphScope(text='9876', kinds=('account',)), HUMAN, request_id='graph')
    account, = [item for item in found['entities'] if item['identity']['namespace'] == 'tiktok:public']
    shown = graph.read(found['search_id'], HUMAN, entity_id=account['entity_id'])
    assert len(shown['neighbors']) == 10 and {(n['identity']['namespace'], n['identity']['kind']) for n in shown['neighbors']} == {('tiktok:public', 'content')}
    assert {edge['predicate'] for edge in shown['relationships']} == {'author_account'}


@pytest.mark.parametrize('case', ['E2', 'E3'])
def test_e134_the_detail_members_give_no_claim(detail, case):
    owner = detail(broad(), PM) if case == 'E2' else posts(detail)
    KnowledgeStore(owner.db).register_catalog(CATALOG, HUMAN)
    done = owner.run()
    found = done['coverage']['interpretation']
    assert (found['status'], found['interpretation_ids'], done['outcome'], done['failure']) == ('prepared', [], 'usable_update', None)
    # The broad post has a caption. The detail member has none, so it gives no claim.
    assert (found['coverage']['members'], found['coverage']['missing_caption'], found['coverage']['interpretations']) == (2, 1, 0)


def test_e60_e61_the_counts_have_the_names_in_order(detail):
    plans = json.loads(RECORDED.read_text())
    assert [item['name'] for item in plans['E2']['steps'][1]['field_support']['fields']] == list(METRICS)
    assert [item['name'] for item in plans['E3']['steps'][1]['field_support']['fields']] == list(POSTS)
    assert plans['E3']['steps'][1]['field_support']['unsupported'] == UNSUPPORTED and plans['E3']['steps'][1]['route'] == ROUTE
