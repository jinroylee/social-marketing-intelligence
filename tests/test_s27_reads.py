"""S27 AC6 and AC11: the step comparison and the plan reads, with damaged stored values and withdrawn support."""

from __future__ import annotations

from datetime import timedelta
import json
import re
import threading
from types import SimpleNamespace
import unicodedata
import uuid

import pytest

from decisions_support import snapshot
from s27_support import (PLAN_TABLES, POST, PROFILE, Interrupted, Live, execute, interrupt, plan_rows, query, readonly_after, result, rows,
                         step, work)
from smi_costs import codes as cost_codes
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_tasks import TaskLineage
from smi_tasks.plans import AcquisitionPlan, codes
from support.clock import BASE
from task_events_support import served_tasks
from test_tasks import HUMAN, WORKER, setup_task, submit

UNREADABLE = {'state': 'unreadable', 'code': 'task_value_unreadable'}
STEP = {'number', 'kind', 'route', 'purpose', 'field', 'namespace', 'state', 'decision', 'reason', 'stop_class', 'source_outcome',
        'field_support', 'earlier_unknown', 'estimate', 'bounds', 'avoidance', 'support_count', 'available_count', 'decided_at'}


@pytest.fixture
def live(stack, tmp_path, monkeypatch):
    return lambda *replies, **options: Live(stack, tmp_path, monkeypatch, replies or (POST, PROFILE), **options)


def plans(owner):
    return AcquisitionPlan(owner.db)


def plan_of(owner, task_id):
    """The owner read and TR2 over HTTP of one plan; each answers for each stored value."""
    task = owner.tasks if hasattr(owner, 'tasks') else owner
    with served_tasks(task) as client:
        status, body = client.get(f'/tasks/{task_id}')
    assert status == 200
    return task.read(task_id, HUMAN)['plan'], body['data']['plan']


# AC6: the step comparison ---------------------------------------------------------------------------------------------

BROAD = {'kind': 'broad', 'route': 'brightdata-tiktok-keyword', 'query': 'sunscreen review', 'subject_ids': ['product:sunscreen'],
         'published_from': '2026-10-01T00:00:00+00:00', 'published_before': '2026-10-10T00:00:00+00:00', 'field': None, 'target': None}
DETAIL = {'kind': 'detail', 'route': 'brightdata-tiktok-profile', 'query': None, 'subject_ids': None, 'published_from': None,
          'published_before': None, 'field': 'nickname', 'target': {'profile_url': 'https://www.tiktok.com/@example', 'native_id': '9876'}}


def steps_of(owner, task_id, broad=None, detail=None):
    """The exact two steps of a task with the changes of a case."""
    limits = owner.tasks.read(task_id, HUMAN)['limits']
    return [{**BROAD, 'limits': limits, **(broad or {})}, {**DETAIL, 'limits': limits, **(detail or {})}]


def reasons(checked):
    return [found['reasons'] for found in checked['steps']]


OTHER = {'profile_url': 'https://www.tiktok.com/@example', 'native_id': '5555'}
NFC = 'Café'
CHANGES = [
    ('E58 exact', {}, {}, [[], []]),
    ('E59 subject', {'subject_ids': ['product:other']}, {}, [['step_subject_not_approved'], []]),
    ('E59 query', {'query': 'sunscreen'}, {}, [['step_query_not_approved'], []]),
    ('E59 window', {'published_from': '2026-10-02T00:00:00Z'}, {}, [['step_window_not_approved'], []]),
    ('E60 route', {}, {'route': 'tiktok-web'}, [[], ['step_route_not_approved']]),
    ('E60 field', {}, {'field': 'follower_count'}, [[], ['step_field_not_approved']]),
    ('E61 identity', {}, {'target': OTHER}, [[], ['step_identity_not_approved']]),
    ('E63 three', {'route': 'tiktok-web', 'subject_ids': ['x'], 'limits': 1}, {},
     [['step_limit_exceeded', 'step_route_not_approved', 'step_subject_not_approved'], []]),
    ('E65 null', {'query': 'sunscreen\x00review'}, {}, [['step_query_not_approved'], []]),
    ('E65 surrogate', {'query': 'sunscreen \ud800'}, {}, [['step_query_not_approved'], []]),
    ('E204 repeated subject', {'subject_ids': ['product:sunscreen'] * 2}, {}, [['step_subject_not_approved'], []]),
    ('E204 same instant', {'published_from': '2026-10-01T00:00:00Z', 'published_before': '2026-10-10T09:00:00+09:00'}, {}, [[], []])]


@pytest.mark.parametrize(('broad', 'detail', 'expected'), [case[1:] for case in CHANGES], ids=[case[0] for case in CHANGES])
def test_e58_to_e65_e204_a_proposed_step_is_compared_with_the_approved_scope(live, broad, detail, expected):
    owner = live()
    task_id = owner.submit()
    limits = owner.tasks.read(task_id, HUMAN)['limits']
    if 'limits' in broad:
        broad = {**broad, 'limits': {**limits, 'max_bytes': limits['max_bytes'] + broad['limits']}}
    before = snapshot(owner.db)
    checked = plans(owner).check_steps(task_id, steps_of(owner, task_id, broad, detail), WORKER)
    assert checked == {'status': 'successor_required' if any(expected) else 'authorized',
                       'steps': [{'number': n, 'reasons': found} for n, found in enumerate(expected, 1)]}
    assert snapshot(owner.db) == before and owner.calls == []


def test_e61_e205_a_null_target_is_equal_only_to_a_null_target(live):
    owner = live()
    with_target = owner.submit()
    from test_keyword_discovery import approved_task, proposal
    without = approved_task(owner.tasks, proposal(), request_id='no-target')
    check = plans(owner).check_steps
    assert reasons(check(without, steps_of(owner, without), WORKER))[1] == ['step_identity_not_approved']
    assert reasons(check(without, steps_of(owner, without, detail={'target': None}), WORKER)) == [[], []]
    assert reasons(check(with_target, steps_of(owner, with_target, detail={'target': None}), WORKER))[1] == ['step_identity_not_approved']


def test_e61_a_scope_with_no_detail_step_approves_no_detail_step(stack, tmp_path):
    from test_keyword_discovery import approved_task, discovery_setup
    tasks, _, _ = discovery_setup(stack, tmp_path)
    task_id = approved_task(tasks)
    owner = SimpleNamespace(tasks=tasks, db=tasks.db)
    checked = plans(owner).check_steps(task_id, steps_of(owner, task_id, {'route': 'offline-keyword-json'}, {'target': None}), WORKER)
    assert reasons(checked) == [[], ['step_field_not_approved', 'step_route_not_approved']]


@pytest.mark.parametrize('kind', [0, 1])
@pytest.mark.parametrize('key', ['max_requests', 'max_pages', 'max_records', 'max_bytes'])
@pytest.mark.parametrize(('delta', 'expected'), [(-1, []), (0, []), (1, ['step_limit_exceeded'])])
def test_e62_e205_a_limit_above_the_task_limit_is_not_approved(live, kind, key, delta, expected):
    owner = live(limits={'max_requests': 10, 'max_pages': 4, 'max_records': 10, 'max_bytes': 10_000})
    task_id = owner.submit()
    steps = steps_of(owner, task_id)
    steps[kind]['limits'] = {**steps[kind]['limits'], key: steps[kind]['limits'][key] + delta}
    assert reasons(plans(owner).check_steps(task_id, steps, WORKER))[kind] == expected


def test_e204_the_order_of_the_subjects_and_the_form_of_a_query_are_exact(live):
    owner = live()
    task_id = owner.submit(scope={'subject_ids': ('product:a', 'product:b'), 'search_queries': (NFC,)})
    [scope] = [row['scope']['discovery'] for row in query(owner, 'SELECT scope FROM acquisition_tasks')]
    exact = {'query': scope['query'], 'subject_ids': scope['subject_ids']}
    check = plans(owner).check_steps
    assert reasons(check(task_id, steps_of(owner, task_id, exact), WORKER))[0] == []
    assert reasons(check(task_id, steps_of(owner, task_id, {**exact, 'subject_ids': exact['subject_ids'][::-1]}), WORKER))[0] == ['step_subject_not_approved']
    decomposed = unicodedata.normalize('NFD', scope['query'])
    assert decomposed != scope['query']
    assert reasons(check(task_id, steps_of(owner, task_id, {**exact, 'query': decomposed}), WORKER))[0] == ['step_query_not_approved']


def test_e64_a_wrong_shape_is_refused_and_writes_nothing(live):
    owner = live()
    task_id = owner.submit()
    broad, detail = steps_of(owner, task_id)
    wrong = [[], [broad, detail, broad], [broad, broad], [detail, detail], [{**broad, 'approved': True}], [{**broad, 'kind': 'expand'}],
             [{**broad, 'published_from': 'yesterday'}], [{**broad, 'published_from': '2026-10-01T00:00:00'}],
             [{**broad, 'limits': {**broad['limits'], 'max_requests': True}}], [{**broad, 'limits': {'max_requests': 1}}], [{**broad, 'field': 'nickname'}],
             [{**broad, 'subject_ids': 'product:sunscreen'}], [{**broad, 'kind': []}], [{**detail, 'query': 'x'}], [{**detail, 'target': {'native_id': '1'}}],
             [{key: value for key, value in broad.items() if key != 'target'}], 'steps', None, {}, [None], (broad, detail)]
    before = snapshot(owner.db)
    for steps in wrong:
        with pytest.raises(EvidenceError, match='^invalid_acquisition_plan_steps$'):
            plans(owner).check_steps(task_id, steps, WORKER)
    assert snapshot(owner.db) == before


def test_e66_a_task_without_a_plan_is_not_available(live, stack, tmp_path):
    owner = live()
    task_id = owner.submit()
    steps = steps_of(owner, task_id)
    fixture, campaign, _, _ = setup_task(stack, tmp_path)
    other = AcquisitionPlan(owner.db, 'elsewhere')
    for plan, unknown, actor in ((plans(owner), str(uuid.uuid4()), WORKER), (plans(owner), 'x', WORKER), (plans(owner), None, WORKER),
                                 (plans(owner), submit(fixture, campaign)['task_id'], WORKER),
                                 (other, task_id, ActorContext('elsewhere', 'worker', 'automation'))):
        with pytest.raises(EvidenceError, match='^acquisition_plan_not_available$'):
            plan.check_steps(unknown, steps, actor)


@pytest.mark.parametrize('length', [64, 65, 100])
@pytest.mark.parametrize('key', ['published_from', 'published_before'])
def test_ac6_a_time_that_admission_accepts_is_compared_as_an_instant(live, key, length):
    """S27-R1-C1: admission takes a time of at most 100 characters, in a proposed step and in the saved scope."""
    start, zone = BROAD[key].removesuffix('+00:00') + '.', '+00:00'
    value = start + '0' * (length - len(start) - len(zone)) + zone
    assert len(value) == length
    owner = live()
    check = plans(owner).check_steps
    usual, saved = owner.submit(), owner.submit('long', scope={key: value})
    [scope] = [row['scope'] for row in query(owner, 'SELECT scope FROM acquisition_tasks WHERE id=%s', (saved,))]
    assert scope['discovery'][key] == value
    assert reasons(check(usual, steps_of(owner, usual, {key: value}), WORKER)) == [[], []]
    assert reasons(check(saved, steps_of(owner, saved), WORKER)) == [[], []]
    other = {key: value.replace('T00:00:00.0', 'T00:00:00.1')}
    assert reasons(check(saved, steps_of(owner, saved, other), WORKER)) == [['step_window_not_approved'], []]


@pytest.mark.parametrize('damage', [
    "'\"text\"'", "'[]'", "jsonb_set(scope,'{discovery,query}','[]')", "jsonb_set(scope,'{supplementation_policy}','{}')",
    # S27-R1-C2: a value that the admission validators of the owners refuse.
    "jsonb_set(scope,'{discovery,query}','\"\"')", "jsonb_set(scope,'{discovery,subject_ids}','[]')",
    "jsonb_set(scope,'{discovery,subject_ids}','[\"product:sunscreen\",\"product:sunscreen\"]')",
    "jsonb_set(scope,'{discovery,published_before}','\"2026-09-30T00:00:00+00:00\"')", "jsonb_set(scope,'{discovery,extra}','1')",
    "jsonb_set(scope,'{supplementation_policy,route}','\"\"')", "scope #- '{supplementation_policy,expected_information_value}'",
    "jsonb_set(scope,'{supplementation_policy,field}','\"bio\"')", "jsonb_set(scope,'{supplementation_policy,extra}','1')",
    "jsonb_set(scope,'{supplementation_policy}','5')", "jsonb_set(scope,'{profile_supplement,native_id}','\"bad\"')",
    "scope #- '{profile_supplement,profile_url}'", "jsonb_set(scope,'{profile_supplement}','[]')",
    "jsonb_set(scope,'{capability}','5')", "jsonb_set(scope,'{capability}','null')", "jsonb_set(scope,'{selection_policy}','5')",
    "jsonb_set(scope,'{selection_policy}','{}')", "jsonb_set(scope,'{discovery_policy}','{\"max_capture_age_seconds\": 0}')",
    "jsonb_set(scope,'{route_version}','\"\"')", "scope - 'route_version'"])
def test_e206_a_scope_that_is_not_readable_is_not_available(live, damage):
    owner = live()
    task_id = owner.submit()
    steps = steps_of(owner, task_id)
    execute(owner, f'UPDATE acquisition_tasks SET scope={damage}')  # noqa: S608 - a literal of this test
    with pytest.raises(EvidenceError, match='^acquisition_plan_not_available$'):
        plans(owner).check_steps(task_id, steps, WORKER)


@pytest.mark.parametrize(('key', 'value'), [('max_requests', 101), ('max_pages', 101), ('max_records', 101), ('max_bytes', 10_485_761), ('max_requests', 0)])
def test_e206_a_stored_limit_that_admission_refuses_is_not_available(live, key, value):
    owner = live()
    task_id = owner.submit()
    steps = steps_of(owner, task_id)
    execute(owner, 'UPDATE acquisition_tasks SET limits=limits||%s::jsonb', (json.dumps({key: value}),))
    with pytest.raises(EvidenceError, match='^acquisition_plan_not_available$'):
        plans(owner).check_steps(task_id, steps, WORKER)


def test_ac6_a_scope_from_before_the_pins_is_readable(live):
    """An absent capability, policy or target is not damage: an old task has no such member."""
    owner = live()
    task_id = owner.submit()
    steps = steps_of(owner, task_id)
    execute(owner, "UPDATE acquisition_tasks SET scope=scope-'capability'")
    assert reasons(plans(owner).check_steps(task_id, steps, WORKER)) == [[], []]
    execute(owner, "UPDATE acquisition_tasks SET scope=scope-'supplementation_policy'-'profile_supplement'")
    assert reasons(plans(owner).check_steps(task_id, steps[:1], WORKER)) == [[]]


def test_e207_each_actor_of_the_workspace_can_compare(live):
    owner = live()
    task_id = owner.submit()
    steps = steps_of(owner, task_id)
    assert plans(owner).check_steps(task_id, steps, HUMAN) == plans(owner).check_steps(task_id, steps, WORKER)
    for actor in (ActorContext('elsewhere', 'person', 'human'), ActorContext('local', 'agent', 'agent')):
        with pytest.raises(EvidenceError, match='^workspace_access_denied$'):
            plans(owner).check_steps(task_id, steps, actor)


# AC11: reads ----------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize('policy', [None, 'process', 'display'])
@pytest.mark.parametrize('state', ['recorded', 'not_started', 'legacy', 'not_recorded'])
def test_e95_a_read_changes_no_row(live, state, policy):
    owner = live()
    task_id = owner.submit()
    steps = steps_of(owner, task_id)
    if state != 'not_started':
        owner.work(task_id)
    if state in ('legacy', 'not_recorded'):
        for table in reversed(PLAN_TABLES):
            execute(owner, f'DELETE FROM {table}')  # noqa: S608 - the closed table list
    if state == 'legacy':
        execute(owner, """UPDATE acquisition_tasks SET supplementation='{"state": "completed", "reason": "field_observed"}'""")
    if policy:
        execute(owner, "UPDATE source_observations SET policy=policy||%s::jsonb", (json.dumps({'can_' + policy: False}),))
    before = snapshot(owner.db)
    assert owner.tasks.read(task_id, HUMAN)['plan']['state'] == state == owner.tasks.status(task_id, HUMAN)['plan']['state']
    plans(owner).check_steps(task_id, steps, HUMAN)
    assert snapshot(owner.db) == before


def test_e96_e105_e106_the_status_plan_of_a_completed_task_has_exactly_the_contract_members(live):
    owner = live()
    task_id = owner.run()['task_id']
    _, plan = plan_of(owner, task_id)
    assert set(plan) == {'state', 'method_version', 'revision', 'value_policy_version', 'steps', 'result_statement'}
    assert [set(s) for s in plan['steps']] == [STEP, STEP]
    detail = plan['steps'][1]
    assert set(detail['estimate']) == {'basis', 'policy_version', 'expected', 'minimum', 'marginal'}
    assert set(detail['bounds']) == {'basis', 'requests', 'pages', 'records', 'bytes', 'charge_units', 'charge_basis'}
    assert set(detail['avoidance']) == {'matched', 'other_namespace', 'unavailable', 'superseded', 'reusable', 'reason'}
    assert [s['namespace'] for s in plan['steps']] == [None, 'tiktok:public']
    statement = plan['result_statement']
    assert {name: item['code'] for name, item in statement.items()} == {
        'decision': 'plan_completed', 'population': 'approved_query_sample', 'market_coverage': 'unknown', 'source_coverage': 'bounded_sample',
        'time_window': 'publication_window', 'method_versions': 'registered', 'evidence': 'support_counts', 'uncertainty': 'estimate_not_measurement',
        'freshness': 'not_compared', 'limits': 'hard_limits'}
    assert all(set(item) == {'code', 'data'} for item in statement.values())
    assert statement['decision']['data'] == {'steps': [{'number': n, 'state': 'completed', 'stop_class': None} for n in (1, 2)]}
    assert statement['population']['data'] == {'route': 'brightdata-tiktok-keyword', 'subject_count': 1}
    assert statement['source_coverage']['data'] == {'requests_used': 2, 'returned_records': 2, 'published_members': 2}
    assert statement['method_versions']['data'] == {'plan': 'broad-detail-plan-v1', 'capability_registry': 'source-capabilities-v1',
                                                    'selection_policy': None, 'value_policy': 'missing-nickname-v1'}
    assert statement['evidence']['data'] == {'support_count': 2, 'available_count': 2}
    assert statement['market_coverage']['data'] == statement['uncertainty']['data'] == statement['freshness']['data'] == {}
    assert set(statement['limits']['data']) == {'max_requests', 'max_pages', 'max_records', 'max_bytes'}
    assert set(statement['time_window']['data']) == {'published_from', 'published_before'}


@pytest.mark.parametrize('replies', [(POST, PROFILE), (POST, (500, {}))], ids=['E2', 'E30'])
def test_e105_the_status_holds_no_identity_of_the_source(live, replies):
    owner = live(*replies)
    done = owner.run()
    text = json.dumps(plan_of(owner, done['task_id'])[1])
    support = step(done, 2)['support']
    hidden = {'tiktok.com', '9876', PROFILE[1][0]['nickname'], step(done, 2)['operation_id'],
              *(reference['observation_id'] for entries in support.values() for reference in entries)}
    assert len(hidden) >= 5 and not [value for value in hidden if value in text]
    assert 'snapshot_id' not in text and 'operation_id' not in text


def test_e107_a_statement_belongs_to_a_finished_recorded_plan(live):
    owner = live(ceiling=1)
    task_id = owner.submit()
    with pytest.raises(Interrupted):
        owner.work(task_id, before_commit=interrupt('plan_selection'))
    assert owner.tasks.status(task_id, HUMAN)['plan']['result_statement'] is None
    owner.work(task_id)
    statement = owner.tasks.status(task_id, HUMAN)['plan']['result_statement']
    assert statement['decision']['code'] == 'plan_stopped' and 'monetary_refusal' in [s['stop_class'] for s in statement['decision']['data']['steps']]


def test_e104_the_two_reads_of_a_recoverable_task_agree(live):
    owner = live()
    task_id = owner.submit()
    with pytest.raises(Interrupted):
        owner.work(task_id, before_commit=interrupt('plan_result'))
    read, status = plan_of(owner, task_id)
    keys = ('number', 'state', 'decision', 'reason', 'stop_class', 'decided_at', 'support_count', 'available_count')
    assert [[s[key] for key in keys] for s in read['steps']] == [[s[key] for key in keys] for s in status['steps']]
    assert (read['state'], read['method_version'], read['revision']) == (status['state'], status['method_version'], status['revision'])


def test_e103_e199_withdrawn_support_changes_the_count_and_not_the_result(live):
    owner = live()
    done = owner.run()
    owner.evidence.revoke(step(done, 2)['support']['collected'][0]['observation_id'])
    before = plan_rows(owner)
    first = [plan_of(owner, done['task_id']), snapshot(owner.db)]
    assert plan_rows(owner) == before
    second = [plan_of(owner, done['task_id']), snapshot(owner.db)]
    assert first == second
    for plan in first[0]:
        found = plan['steps'][1]
        assert (found['state'], found['reason'], found['support_count'], found['available_count']) == ('completed', 'field_observed', 1, 0)
    assert PROFILE[1][0]['nickname'] not in json.dumps([first[0], owner.tasks.status(done['task_id'], HUMAN)], default=str)


# Damaged stored values ------------------------------------------------------------------------------------------------

DEEP = '[' * 10_000 + ']' * 10_000
DAMAGE = ['"text"', '[]', '{}', '9' * 5000, '1e400', DEEP]


@pytest.mark.parametrize('value', DAMAGE, ids=lambda value: value[:8])
@pytest.mark.parametrize('member', ['estimate', 'bounds', 'avoidance', 'support'])
def test_e97_a_damaged_member_is_unreadable_and_the_others_stay(live, member, value):
    owner = live()
    done = owner.run()
    execute(owner, f'UPDATE acquisition_plan_steps SET {member}=%s::jsonb WHERE number=2', (value,))  # noqa: S608 - a literal of this test
    execute(owner, f"UPDATE acquisition_plan_decisions SET {member}=%s::jsonb WHERE step_number=2 AND state='completed'", (value,))  # noqa: S608
    read, status = plan_of(owner, done['task_id'])
    counts = {'support_count': UNREADABLE, 'available_count': UNREADABLE} if member == 'support' else {member: UNREADABLE}
    assert read['steps'][1] == {**step(done, 2), member: UNREADABLE, **counts}
    assert status['steps'][1] == {key: read['steps'][1][key] for key in STEP}
    assert read['steps'][0] == step(done, 1)
    changed = [{**d, member: UNREADABLE} if (d['step_number'], d['state']) == (2, 'completed') else d for d in done['plan']['decisions']]
    assert read['decisions'] == changed


@pytest.mark.parametrize('member', ['state', 'reason', 'stop_class', 'kind', 'source_outcome'])
def test_e98_an_unknown_code_is_unreadable_and_not_shown(live, member):
    owner = live()
    done = owner.run()
    for row in query(owner, "SELECT conname,conrelid::regclass::text AS name FROM pg_constraint WHERE contype='c' "
                     "AND conrelid IN ('acquisition_plan_steps'::regclass,'acquisition_plan_decisions'::regclass)"):
        execute(owner, f'ALTER TABLE {row["name"]} DROP CONSTRAINT "{row["conname"]}"')
    execute(owner, f"UPDATE acquisition_plan_steps SET {member}='zz_unknown' WHERE number=2")  # noqa: S608 - a literal of this test
    read, status = plan_of(owner, done['task_id'])
    for plan in (read, status):
        assert plan['steps'][1][member] == UNREADABLE and plan['steps'][0]['state'] == 'completed'
        assert 'zz_unknown' not in json.dumps(plan)


ZONES = ['UTC', 'America/New_York', 'Asia/Seoul']


@pytest.mark.parametrize('zone', ZONES)
@pytest.mark.parametrize('value', ['infinity', '10000-01-01T00:00:00Z', '0001-01-01 00:00:00+00 BC', '9999-12-31T23:59:59-05:00'])
def test_e99_a_time_that_python_cannot_hold_is_unreadable(live, value, zone, monkeypatch):
    owner = live()
    done = owner.run()
    execute(owner, 'UPDATE acquisition_plans SET created_at=%s', (value,))
    execute(owner, 'UPDATE acquisition_plan_steps SET updated_at=%s WHERE number=1', (value,))
    execute(owner, "UPDATE acquisition_plan_decisions SET recorded_at=%s WHERE step_number=1 AND state='completed'", (value,))
    monkeypatch.setenv('PGTZ', zone)
    assert query(owner, 'SHOW timezone')[0]['TimeZone'] == zone
    read, status = plan_of(owner, done['task_id'])
    assert (read['created_at'], read['steps'][0]['decided_at'], status['steps'][0]['decided_at']) == (UNREADABLE,) * 3
    assert read['steps'][1] == step(done, 2) and read['steps'][0]['state'] == 'completed'
    [damaged] = [d for d in read['decisions'] if d['recorded_at'] == UNREADABLE]
    assert (damaged['step_number'], damaged['state']) == (1, 'completed')


VERSIONS = {'value_policy': ('version', 'value_policy'), 'capability': ('registry_version', 'capability_registry'),
            'selection_policy': ('version', 'selection_policy')}


@pytest.mark.parametrize('text', ['\x01' * 200_000, 'v' * 201, 'v' * 200, ''], ids=['200000 controls', '201', '200', 'empty'])
@pytest.mark.parametrize('column', VERSIONS)
def test_ac11_a_version_text_outside_its_bound_hides_only_that_version(live, column, text):
    """S27-R1-C4: a version has 1 to 200 characters. The steps and the other items of the statement stay."""
    owner = live()
    done = owner.run()
    [before] = [plan_of(owner, done['task_id'])[1]]
    key, item = VERSIONS[column]
    execute(owner, f"UPDATE acquisition_plans SET {column}=coalesce({column},'{{}}'::jsonb)||%s::jsonb", (json.dumps({key: text}),))  # noqa: S608 - a literal of this test
    shown = text if len(text) == 200 else UNREADABLE
    versions = {**before['result_statement']['method_versions']['data'], item: shown}
    status = plan_of(owner, done['task_id'])[1]
    assert status == {**before, 'value_policy_version': versions['value_policy'], 'result_statement': {
        **before['result_statement'], 'method_versions': {'code': 'registered', 'data': versions}}}


def test_ac11_a_version_text_of_a_legacy_document_has_the_same_bound(live):
    owner = live()
    done = owner.run()
    for table in reversed(PLAN_TABLES):
        execute(owner, f'DELETE FROM {table}')  # noqa: S608 - the closed table list
    document = {'state': 'completed', 'reason': 'field_observed', 'policy': {'version': '\x01' * 200_000, 'route': 'brightdata-tiktok-profile'}}
    execute(owner, 'UPDATE acquisition_tasks SET supplementation=%s::jsonb', (json.dumps(document),))
    status = plan_of(owner, done['task_id'])[1]
    assert (status['state'], status['value_policy_version']) == ('legacy', UNREADABLE)
    assert (status['steps'][0]['state'], status['steps'][0]['route']) == ('completed', 'brightdata-tiktok-profile')


@pytest.mark.parametrize(('expected', 'shown'), [(31_536_000, 31_536_000), (31_536_001, UNREADABLE), (-1, UNREADABLE)])
def test_e102_the_points_have_a_bound(live, expected, shown):
    owner = live()
    done = owner.run()
    execute(owner, "UPDATE acquisition_plan_steps SET estimate=jsonb_set(estimate,'{expected}',%s::jsonb) WHERE number=2", (str(expected),))
    found = plan_of(owner, done['task_id'])[1]['steps'][1]['estimate']
    assert found == (UNREADABLE if shown == UNREADABLE else {**step(done, 2)['estimate'], 'expected': shown})


def reference(number=1, observation=None, **changes):
    return {'observation_id': observation or str(uuid.UUID(int=number)), 'derivation_id': str(uuid.UUID(int=number)), 'assertion_ids': [], 'metric_ids': [],
            **changes}


@pytest.mark.parametrize('case', ['101 entries', '20000 entries', 'repeated observation', 'other workspace', 'assertion ID', 'unknown assertion',
                                  'unknown metric', 'assertion of another derivation', 'one unknown of two', 'repeated assertion', 'no ID'])
def test_e197_a_damaged_support_list_hides_the_two_counts(live, case):
    owner = live()
    done = owner.run()
    [own], [broad] = (step(done, number)['support']['collected'] for number in (2, 1))
    unknown = str(uuid.UUID(int=123))
    support = {'101 entries': [reference(n) for n in range(101)], '20000 entries': [reference(n) for n in range(20_000)],
               'repeated observation': [own, own], 'other workspace': [reference()], 'assertion ID': [{**own, 'assertion_ids': ['x']}],
               # S27-R1-C3: a reference is its four members, so each ID must belong to the named derivation.
               'unknown assertion': [{**own, 'assertion_ids': [unknown]}], 'unknown metric': [{**own, 'metric_ids': [unknown]}],
               'assertion of another derivation': [{**own, 'assertion_ids': broad['assertion_ids'][:1]}],
               'one unknown of two': [{**own, 'assertion_ids': [*own['assertion_ids'], unknown]}],
               'repeated assertion': [{**own, 'assertion_ids': own['assertion_ids'][:1] * 2}],
               'no ID': [{**own, 'assertion_ids': [], 'metric_ids': []}]}[case]
    damaged = json.dumps({'basis': [], 'matched': [], 'collected': support})
    execute(owner, 'UPDATE acquisition_plan_steps SET support=%s::jsonb WHERE number=2', (damaged,))
    execute(owner, "UPDATE acquisition_plan_decisions SET support=%s::jsonb WHERE step_number=2 AND state='completed'", (damaged,))
    read, status = plan_of(owner, done['task_id'])
    found = read['steps'][1]
    assert (found['support'], found['support_count'], found['available_count']) == (UNREADABLE,) * 3
    assert (status['steps'][1]['support_count'], status['steps'][1]['available_count']) == (UNREADABLE,) * 2
    assert (found['state'], found['reason'], found['estimate']) == tuple(step(done, 2)[key] for key in ('state', 'reason', 'estimate'))
    assert read['steps'][0] == step(done, 1)
    assert [d['support'] == UNREADABLE for d in read['decisions']] == [(d['step_number'], d['state']) == (2, 'completed') for d in read['decisions']]
    # The legacy document has the same rule.
    for table in reversed(PLAN_TABLES):
        execute(owner, f'DELETE FROM {table}')  # noqa: S608 - the closed table list
    execute(owner, 'UPDATE acquisition_tasks SET supplementation=%s::jsonb', (json.dumps({'state': 'completed', 'reason': 'field_observed', 'support': support}),))
    [legacy] = plan_of(owner, done['task_id'])[1]['steps']
    assert (legacy['state'], legacy['support_count'], legacy['available_count']) == ('completed', UNREADABLE, UNREADABLE)


@pytest.mark.parametrize('damaged', ['step', 'decision'])
def test_e197_a_good_reference_does_not_hide_a_damaged_one_of_the_same_pair(live, damaged):
    """S27-R1-C3: one read checks each reference with its own IDs, also when the observation and the derivation are equal."""
    owner = live()
    done = owner.run()
    [own] = step(done, 2)['support']['collected']
    bad = json.dumps({'basis': [], 'matched': [], 'collected': [{**own, 'assertion_ids': [str(uuid.UUID(int=123))]}]})
    good = json.dumps({'basis': [], 'matched': [], 'collected': [own]})
    execute(owner, 'UPDATE acquisition_plan_steps SET support=%s::jsonb WHERE number=2', (bad if damaged == 'step' else good,))
    execute(owner, "UPDATE acquisition_plan_decisions SET support=%s::jsonb WHERE step_number=2 AND state='completed'", (bad if damaged == 'decision' else good,))
    read, status = plan_of(owner, done['task_id'])
    [decision] = [d for d in read['decisions'] if (d['step_number'], d['state']) == (2, 'completed')]
    assert (read['steps'][1]['support'] == UNREADABLE, decision['support'] == UNREADABLE) == (damaged == 'step', damaged == 'decision')
    assert status['steps'][1]['available_count'] == (UNREADABLE if damaged == 'step' else 1)


@pytest.mark.parametrize('member', ['basis', 'matched', 'collected'])
def test_e197_each_list_of_a_support_value_is_checked(live, member):
    owner = live()
    done = owner.run()
    support = step(done, 2)['support']
    [own] = support['collected']
    execute(owner, 'UPDATE acquisition_plan_steps SET support=%s::jsonb WHERE number=2',
            (json.dumps({**support, member: [{**own, 'metric_ids': [str(uuid.UUID(int=123))]}]}),))
    found = plan_of(owner, done['task_id'])[0]['steps'][1]
    assert (found['support'], found['support_count'], found['available_count'], found['state']) == (UNREADABLE,) * 3 + ('completed',)


def test_e196_one_read_is_one_snapshot(live):
    """A worker finishes the task after the first statement of the read; the state still agrees with the last decision row."""
    owner = live()
    task_id = owner.submit()
    with pytest.raises(Interrupted):
        owner.work(task_id, before_commit=interrupt('plan_result'))

    class Between:
        """A connection or cursor that lets the worker finish after the first statement."""

        def __init__(self, target, state):
            self.target, self.state = target, state

        def __getattr__(self, name):
            return getattr(self.target, name)

        def __enter__(self):
            self.target.__enter__()
            return self

        def __exit__(self, *error):
            return self.target.__exit__(*error)

        def cursor(self, *args, **kwargs):
            return Between(self.target.cursor(*args, **kwargs), self.state)

        def execute(self, *args, **kwargs):
            answer = self.target.execute(*args, **kwargs)
            if self.state['pending']:
                self.state['pending'] = False
                owner.work(task_id)
            return answer
    with owner.db.connect() as connection:
        state = {'pending': True}
        plan = plans(owner).read(task_id, HUMAN, connection=Between(connection, state))
    assert state['pending'] is False
    for found in plan['steps']:
        last = [d for d in plan['decisions'] if d['step_number'] == found['number']][-1]
        assert (found['state'], found['reason']) == (last['state'], last['reason'])
    assert owner.tasks.read(task_id, HUMAN)['plan']['steps'][1]['state'] == 'completed'


def test_e196_a_concurrent_worker_never_gives_a_mixed_read(live):
    owner = live()
    task_id, stop, found = owner.submit(), threading.Event(), []

    def reader():
        while not stop.is_set():
            found.append(owner.tasks.read(task_id, HUMAN)['plan'])
    thread = threading.Thread(target=reader)
    thread.start()
    try:
        owner.work(task_id)
    finally:
        stop.set()
        thread.join()
    recorded = [plan for plan in found if plan['state'] == 'recorded']
    assert recorded
    for plan in recorded:
        for current in plan['steps']:
            last = [d for d in plan['decisions'] if d['step_number'] == current['number']]
            assert not last and current['state'] == 'planned' or current['state'] == last[-1]['state']


@pytest.mark.parametrize(('progress', 'reason'), [({'code': 'new_wait'}, 'unclassified_wait'), ({'reason': []}, 'unclassified_wait'),
                                                  ({'code': 'provider_retry_not_due'}, 'provider_retry_not_due')], ids=['new', 'damaged', 'not due'])
def test_e200_a_wait_that_is_not_known_has_no_class(live, progress, reason):
    owner = live((202, {'snapshot_id': 'sd_safe123'}))
    task_id = owner.submit()
    assert result(owner.work(task_id), 1) == ('selected', 'provider_pending', None)
    before = rows(owner, 'acquisition_plan_steps')
    execute(owner, 'UPDATE acquisition_tasks SET progress=%s::jsonb', (json.dumps({'phase': 'waiting', **progress}),))
    for plan in plan_of(owner, task_id):
        assert (plan['steps'][0]['state'], plan['steps'][0]['reason'], plan['steps'][0]['stop_class']) == ('selected', reason, None)
    assert rows(owner, 'acquisition_plan_steps') == before


def test_e220_the_retired_column_stays_null_in_each_state(live):
    owner = live((202, {'snapshot_id': 'sd_safe123'}), (200, {'snapshot_id': 'sd_safe123', 'dataset_id': 'gd_lu702nij2f790tmv9h', 'status': 'ready'}),
                 POST, PROFILE)
    seen, at = {}, [BASE]

    def column(state):
        [row] = query(owner, 'SELECT status,supplementation IS NULL AS empty FROM acquisition_tasks')
        assert row['empty']
        seen.setdefault(row['status'], state)
    task_id = owner.submit()
    column('submitted')
    for _ in range(3):
        owner.work(task_id, clock=lambda: at[0], before_commit=column)
        column('run')
        at[0] += timedelta(seconds=20)
    assert {'queued', 'collecting', 'waiting', 'publishing', 'completed'} <= set(seen)


def test_e86_a_detail_step_uses_no_daily_post(stack, tmp_path, monkeypatch):
    from test_s27_plans import scheduled
    tasks, evidence, [task_id], _ = scheduled(stack, tmp_path, monkeypatch)
    admissions = "SELECT table_name FROM information_schema.tables WHERE table_schema=current_schema() AND table_name LIKE 'keyword_schedule%%'"
    tables = [row['table_name'] for row in query(tasks, admissions)]
    owner = Live(stack, tmp_path, monkeypatch)
    before = {table: rows(owner, table) for table in tables}
    assert result(owner.run(), 2) == ('completed', 'field_observed', None)
    assert {table: rows(owner, table) for table in tables} == before
    from test_supplementation import boundary
    boundary(monkeypatch, [(200, [{**POST[1][0], 'post_id': '777', 'url': 'https://www.tiktok.com/@example/video/777'}])])
    done = work(tasks, evidence, task_id)
    assert done['daily_allowance']['used'] == 1 and result(done, 2) == ('stopped', 'profile_target_not_approved', 'policy_denied')


# E201: the refusal of a saved position in each reader -----------------------------------------------------------------

def test_e201_the_refused_checkpoint_shows_its_code_in_each_reader(stack, tmp_path, monkeypatch):
    from runtime_support import RUNTIME, LiveHarness
    from smi_tasks import AcquisitionTasks, TaskAuthority
    from s27_support import LIVE
    from test_s27_checkpoints import live_save_failure
    from test_task_parity import node_json, screen

    tasks, evidence, _, requests, task_id = live_save_failure(stack, tmp_path, monkeypatch)
    with readonly_after(0, evidence.root) as observe, pytest.raises(Interrupted):
        work(tasks, evidence, task_id, before_commit=lambda phase: (observe(phase), interrupt('selection_omissions')(phase)))
    harness = LiveHarness.__new__(LiveHarness)
    harness.__dict__.update(db=tasks.db, evidence=evidence, live=LIVE, before_run=None, before_commit=None, calls=[], _lock=threading.Lock(),
                            runtime_tasks=AcquisitionTasks(tasks.db, route=tasks.route, live_discovery_enabled=True,
                                                           authority=TaskAuthority(runtime_automations=frozenset({RUNTIME.actor_id}))))
    with harness.runtime() as runtime:
        runtime.tick(RUNTIME)
        runtime.wait()
        item = runtime.tick(RUNTIME)['components']['tasks']
    code = 'invalid_discovery_checkpoint'
    assert harness.calls == [task_id] and item['reason'] == code
    assert len(requests) == 1
    assert tasks.read(task_id, HUMAN)['failure']['code'] == tasks.status(task_id, HUMAN)['failure']['code'] == code
    assert code in json.dumps(TaskLineage(tasks.db).read(task_id, HUMAN, include_synthetic=True), default=str)
    with served_tasks(tasks) as client:
        assert client.get(f'/tasks/{task_id}/events')[1]['data']['events'][-1]['code'] == code
        report = screen(client.url, f'/tasks/{task_id}')
    texts = node_json(f"[c.catalogs.en['task.code.{code}'],c.catalogs.ko['task.code.{code}']]")
    assert len(set(texts)) == 2 and [node['own'] for node in report['elements'] if 'data-failure-code' in node['attrs']] == [texts[0]]


# E108, E113: the client values ----------------------------------------------------------------------------------------

def shape(value):
    """The keys, the JSON types and the list shapes of a value."""
    if isinstance(value, dict):
        return {key: shape(item) for key, item in sorted(value.items())}
    return [shape(item) for item in value] if isinstance(value, list) else type(value).__name__


def client_values():
    from test_task_parity import NODE, ROOT
    import subprocess
    code = "import('./tests/client/task-plan-values.mjs').then(v => console.log(JSON.stringify({PLAN: v.PLAN, SETS: v.SETS})))"
    done = subprocess.run([NODE, '--input-type=module', '-e', code], capture_output=True, text=True, timeout=60, cwd=ROOT)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_e113_the_client_stub_has_the_shape_of_a_real_response(live):
    owner = live()
    assert shape(client_values()['PLAN']) == shape(plan_of(owner, owner.run()['task_id'])[1])


def test_e108_the_client_value_sets_are_the_owner_sets():
    sets = {name: set(values) for name, values in client_values()['SETS'].items()}
    assert sets == {
        'state': set(codes.PLAN_STATES), 'steps.kind': set(codes.STEP_KINDS), 'steps.purpose': set(codes.STEP_PURPOSES.values()),
        'steps.field': {'nickname', 'profile_metrics', 'post_history'},
        'steps.route': {'offline-keyword-json', 'brightdata-tiktok-keyword', 'brightdata-tiktok-profile', 'brightdata-tiktok-detail'},
        'steps.field_support.state': set(codes.FIELD_SUPPORT_STATES), 'steps.field_support.fields.name': set(codes.SUPPORT_NAMES),
        'steps.field_support.unresolved.reason': set(codes.UNRESOLVED_REASONS), 'steps.field_support.unsupported': set(codes.UNSUPPORTED_NAMES),
        'steps.namespace': {codes.NAMESPACE}, 'steps.state': set(codes.STEP_STATES), 'steps.decision': set(codes.DECISIONS),
        'steps.stop_class': set(codes.STOP_CLASSES), 'steps.source_outcome': set(codes.SOURCE_OUTCOMES), 'steps.reason': codes.PLAN_REASONS | {codes.UNCLASSIFIED_WAIT},
        'steps.estimate.basis': set(codes.ESTIMATE_BASES.values()), 'steps.bounds.basis': set(codes.BOUND_BASES),
        'steps.bounds.charge_basis': {codes.CHARGE_BASIS}, 'steps.avoidance.reason': set(codes.AVOIDANCE_REASONS),
        'result_statement.code': {code for values in codes.STATEMENT_CODES.values() for code in values}}
    assert sets['steps.reason'] >= cost_codes.PAUSED_REASONS and re.fullmatch('[a-z-]+v1', codes.PLAN_METHOD_VERSION)


