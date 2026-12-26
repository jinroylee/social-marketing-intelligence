"""S27 AC1 to AC4 and AC9: the plan of a keyword task, its steps, its stop reasons and its bounds."""

from datetime import UTC, datetime, timedelta
from dataclasses import replace
import json
import urllib.error
from urllib.request import OpenerDirector

import pytest

from s27_support import (LIVE, PLAN_TABLES, POST, PROFILE, Interrupted, Live, decisions, execute, interrupt, plan_rows, query, readonly_after, result, rows, step, work)
from smi_costs import CostScope, codes as cost_codes
from smi_ingestion.adapters.tiktok_keyword import LiveDiscoveryConfig
from smi_ingestion.evidence import EvidenceError, EvidenceStore
from smi_knowledge import KnowledgePublications
from smi_tasks import AcquisitionTasks, DiscoveryPolicy, SupplementationPolicy
from smi_tasks.contracts import execution_configuration_digest
from smi_tasks.plans import AcquisitionPlan, codes, store
from smi_tasks.schedules import ScheduledDiscovery
from support.clock import BASE
from test_automated_interpretation import discovery
from test_costs import START, END
from test_discovery_history import history_setup, run as run_history
from test_keyword_discovery import approved_task, discovery_setup, record
from test_live_discovery import live_costs, post
from test_live_schedules import live_schedule
from test_schedules import Clock as ScheduleClock, config
from test_supplementation import boundary, profile
from test_tasks import HUMAN, WORKER, setup_task, submit

SNAPSHOT = (202, {'snapshot_id': 'opaque-work'})


@pytest.fixture
def live(stack, tmp_path, monkeypatch):
    return lambda *replies, **options: Live(stack, tmp_path, monkeypatch, replies or (POST, PROFILE), **options)


# Preparation ----------------------------------------------------------------------------------------------------------

def test_e1_the_migration_adds_three_empty_tables_and_changes_no_row(live):
    owner = live()
    owner.run()
    execute(owner, 'DROP TABLE acquisition_plan_decisions,acquisition_plan_steps,acquisition_plans')
    tables = [r['table_name'] for r in query(owner, 'SELECT table_name FROM information_schema.tables WHERE table_schema=current_schema()')]
    before = {table: rows(owner, table) for table in tables}
    for _ in range(2):
        owner.tasks.migrate()
        assert {table: rows(owner, table) for table in tables} == before
        assert plan_rows(owner) == dict.fromkeys(PLAN_TABLES, [])


def test_e2_e3_e220_a_live_task_with_a_target_records_two_steps_and_six_decisions(live):
    owner = live()
    done = owner.run()
    plan = done['plan']
    assert (plan['state'], plan['revision'], plan['method_version'], plan['scope_digest']) == (
        'recorded', 1, 'broad-detail-plan-v1', done['scope']['execution_digest'])
    assert [(s['number'], s['kind'], s['purpose'], s['field'], s['namespace']) for s in plan['steps']] == [
        (1, 'broad', 'discover_scope', None, None), (2, 'detail', 'fill_missing_field', 'nickname', 'tiktok:public')]
    assert decisions(owner.tasks, done['task_id']) == [
        (1, 'selected', 'approved_scope', None), (1, 'completed', 'broad_sample_collected', None), (2, 'planned', None, None),
        (2, 'selected', 'valuable_missing_field', None), (2, 'returned', 'awaiting_mapping', None), (2, 'completed', 'field_observed', None)]
    assert query(owner, 'SELECT supplementation FROM acquisition_tasks') == [{'supplementation': None}]


def test_e4_an_offline_task_has_one_broad_step(stack, tmp_path):
    tasks, _, _, done = discovery(stack, tmp_path)
    assert result(done, 1) == ('completed', 'broad_sample_collected', None) and len(done['plan']['steps']) == 1
    assert done['plan']['steps'][0]['support_count'] == 1


def test_e5_a_fixture_task_has_no_plan(stack, tmp_path):
    tasks, campaign, evidence, _ = setup_task(stack, tmp_path)
    task_id = submit(tasks, campaign)['task_id']
    assert tasks.read(task_id, HUMAN)['plan'] is None
    done = work(tasks, evidence, task_id)
    assert done['plan'] is None and tasks.status(task_id, HUMAN)['plan'] is None
    assert plan_rows(tasks) == dict.fromkeys(PLAN_TABLES, [])


def scheduled(stack, tmp_path, monkeypatch, **document):
    _, tasks, evidence = live_schedule(stack, tmp_path)
    tasks = AcquisitionTasks(tasks.db, route=replace(tasks.route, supplementation=SupplementationPolicy()),
                             authority=tasks.authority, live_discovery_enabled=True)
    live_costs(tasks)
    schedule = ScheduledDiscovery(tasks, clock=ScheduleClock())
    schedule.configure(config(**document), HUMAN, expected_version=0, live=True)
    created = schedule.tick(WORKER)['created_occurrences']
    return tasks, evidence, [occurrence['task_id'] for occurrence in created], boundary(monkeypatch, [POST])


def test_e6_e86_a_scheduled_task_with_a_policy_stops_its_detail_step_in_the_preparation(stack, tmp_path, monkeypatch):
    tasks, evidence, [task_id], calls = scheduled(stack, tmp_path, monkeypatch)
    done = work(tasks, evidence, task_id)
    assert decisions(tasks, task_id) == [(1, 'selected', 'approved_scope', None), (1, 'completed', 'broad_sample_collected', None),
                                         (2, 'stopped', 'profile_target_not_approved', 'policy_denied')]
    assert (done['outcome'], len(calls), done['daily_allowance']['used']) == ('usable_update', 1, 1)
    assert step(done, 2)['avoidance'] is None and step(done, 2)['bounds']['basis'] == 'task_limit'


def test_e7_a_second_preparation_returns_the_saved_plan(live, monkeypatch):
    owner, seen, prepare = live(), [], AcquisitionPlan.prepare

    def twice(self, *arguments, **options):
        seen.extend(prepare(self, *arguments, **options) for _ in range(2))
        return seen[-1]
    monkeypatch.setattr(AcquisitionPlan, 'prepare', twice)
    task_id = owner.submit()
    with pytest.raises(Interrupted):
        owner.work(task_id, before_commit=interrupt('cost_dispatch'))
    assert seen[0] == seen[1] and len(rows(owner, 'acquisition_plans')) == 1
    assert decisions(owner.tasks, task_id) == [(1, 'selected', 'approved_scope', None), (2, 'planned', None, None)]


@pytest.mark.parametrize(('edit', 'code'), [
    ("jsonb_set(scope,'{capability,entry_digest}',to_jsonb(repeat('0',64)))", 'source_capability_changed'),
    ("jsonb_set(scope,'{discovery,query}','\"other\"')", 'task_configuration_changed')], ids=['capability', 'scope'])
def test_e9_e10_a_changed_configuration_writes_no_plan(live, edit, code):
    owner = live()
    task_id = owner.submit()
    execute(owner, f'UPDATE acquisition_tasks SET scope={edit}')  # noqa: S608 - a literal of this file
    if code == 'source_capability_changed':
        [row] = query(owner, 'SELECT scope,limits,manifest_path FROM acquisition_tasks')
        digest = execution_configuration_digest({k: v for k, v in row['scope'].items() if k != 'execution_digest'}, row['limits'], row['manifest_path'])
        execute(owner, "UPDATE acquisition_tasks SET scope=jsonb_set(scope,'{execution_digest}',to_jsonb(%s::text))", (digest,))
    done = owner.work(task_id)
    assert (done['failure']['code'], done['plan']['state'], done['plan']['steps']) == (code, 'not_recorded', [])
    assert owner.calls == [] and plan_rows(owner) == dict.fromkeys(PLAN_TABLES, [])


def test_e11_a_fresh_earlier_retrieval_stops_the_broad_step_with_no_collector_call(stack, tmp_path):
    tasks, evidence, _ = history_setup(stack, tmp_path)
    run_history(tasks, evidence, approved_task(tasks))
    task_id = approved_task(tasks, request_id='second')
    done, requests = run_history(tasks, evidence, task_id)
    assert decisions(tasks, task_id) == [(1, 'stopped', 'unchanged_fresh_published', 'sufficient_fresh')]
    assert (requests, done['coverage']['requests_used'], rows(tasks, 'cost_operations')) == (0, 0, [])


@pytest.mark.parametrize('with_target', [True, False])
def test_e12_e181_a_skipped_retrieval_stops_both_steps(live, with_target):
    owner = live(POST, PROFILE)
    owner.tasks = AcquisitionTasks(owner.db, route=replace(owner.tasks.route, discovery_policy=DiscoveryPolicy(max_capture_age_seconds=86400)),
                                   authority=owner.tasks.authority, live_discovery_enabled=True)
    first = owner.run()
    owner.evidence.revoke(first['attempts'][0]['publication_support'][0]['observation_id'])
    task_id = owner.submit('second') if with_target else approved_task(owner.tasks, request_id='second')
    owner.work(task_id)
    assert decisions(owner.tasks, task_id) == [(1, 'stopped', 'prior_support_unavailable', 'policy_denied'),
                                               (2, 'stopped', 'broad_step_not_executed', 'policy_denied')]
    assert len(owner.calls) == 2


# Execution and stop reasons -------------------------------------------------------------------------------------------

def test_e13_e14_e15_e21_e22_the_two_requests_the_publication_and_the_bounds(live):
    owner = live()
    done = owner.run()
    assert [json.loads(call.data) for call in owner.profile_calls()] == [
        {'input': [{'url': 'https://www.tiktok.com/@example'}], 'limit_per_input': 1, 'custom_output_fields': 'id|account_id|url|nickname'}]
    [publication] = done['publication_ids']
    members = KnowledgePublications(owner.db).read(publication, HUMAN)['members']
    assert [{a['namespace'] for a in m['assertions']} for m in members] == [{'brightdata:tiktok-posts'}, {'tiktok:public'}]
    assert members[1]['captured_at'] is None
    limits, used = done['limits'], len(json.dumps([post()]).encode())
    charge = {'charge_units': '1', 'charge_basis': 'operator_declared_commitment_final_charge_unknown'}
    assert step(done, 1)['bounds'] == {'basis': 'task_limit', 'requests': limits['max_requests'], 'pages': limits['max_pages'],
                                       'records': limits['max_records'], 'bytes': limits['max_bytes'], **charge}
    assert step(done, 2)['bounds'] == {'basis': 'original_run_remaining', 'requests': 1, 'pages': 1, 'records': 1,
                                       'bytes': limits['max_bytes'] - used, **charge}
    assert step(done, 1)['estimate'] == {'basis': 'human_approved_scope', 'policy_version': None, 'expected': None, 'minimum': None, 'marginal': None}
    assert step(done, 2)['estimate'] == {'basis': 'operator_points', 'policy_version': 'missing-nickname-v1', 'expected': 1, 'minimum': 1, 'marginal': 1}


@pytest.mark.parametrize(('limits', 'reason'), [({'max_requests': 1}, 'request_limit_reached'), ({'max_records': 1}, 'record_limit_reached'),
                                                ({'max_pages': 1}, 'record_limit_reached')])
def test_e16_e17_e158_a_used_run_limit_stops_the_detail_step(live, limits, reason):
    owner = live(limits=limits)
    done = owner.run()
    assert result(done, 1) == ('completed', 'broad_sample_collected', None)
    assert result(done, 2) == ('stopped', reason, 'hard_bound_exhausted') and len(owner.calls) == 1


def test_e18_the_detail_response_has_the_remaining_bytes(live):
    cap = len(json.dumps([post()]).encode()) + 64
    owner = live(limits={'max_bytes': cap})
    done = owner.run()
    assert result(done, 2) == ('stopped', 'source_failure', 'hard_bound_exhausted')
    assert step(done, 2)['source_outcome'] == 'response_byte_bound_reached' and done['coverage']['bytes_used'] == cap
    assert owner.calls[1].response_read_limits == [64]


@pytest.mark.parametrize(('expected', 'minimum', 'marginal', 'reason', 'stop_class'), [
    (0, 0, 0, 'insufficient_information_value', 'low_marginal_value'), (4, 5, 4, 'insufficient_information_value', 'low_marginal_value'),
    (5, 5, 5, 'field_observed', None), (6, 5, 6, 'field_observed', None)])
def test_e19_e20_the_operator_points_decide_the_detail_step(live, expected, minimum, marginal, reason, stop_class):
    owner = live(expected_information_value=expected, minimum_information_value=minimum)
    done = owner.run()
    assert result(done, 2)[1:] == (reason, stop_class) and step(done, 2)['estimate']['marginal'] == marginal
    assert len(owner.calls) == (2 if stop_class is None else 1)


STOPS = [
    ('E25', {'route': 'tiktok-oembed'}, {}, True, 'capability_unavailable', 'capability_unavailable'),
    ('E26', {}, {'native_id': '5555'}, True, 'approved_profile_not_discovered', 'policy_denied'),
    ('E27', {}, {}, False, 'profile_supplementation_authorization_required', 'policy_denied'),
    ('E28', {'ceiling': '1'}, {}, True, 'cost_allowance_exhausted', 'monetary_refusal')]


@pytest.mark.parametrize(('options', 'target', 'authorized', 'reason', 'stop_class'), [case[1:] for case in STOPS], ids=[case[0] for case in STOPS])
def test_e25_to_e28_a_refusal_before_the_request(live, options, target, authorized, reason, stop_class):
    owner = live(**options)
    done = owner.run(options={'live': replace(LIVE, profile_supplementation_authorized=authorized)}, **target)
    assert result(done, 2) == ('stopped', reason, stop_class)
    assert (len(owner.calls), owner.outstanding(), done['outcome']) == (1, '1', 'usable_update')


def test_e29_the_profile_route_needs_the_cost_scope_of_the_broad_route(live):
    owner = live(POST, (200, [post(post_id='2', url='https://www.tiktok.com/@example/video/2')]))
    execute(owner, "DELETE FROM cost_route_controls WHERE adapter_id='brightdata-tiktok-profile'")
    assert result(owner.run(), 2) == ('stopped', 'shared_cost_configuration_required', 'monetary_refusal')
    owner.costs.configure_scope(CostScope('other', 'brightdata', 'tiktok-keyword', 'metered', 'USD', START, END, unit='declared-record-bound',
                                          rate_version='v', unit_rate='1', measurement_basis='provider_reported'), HUMAN)
    owner.costs.configure_route('brightdata-tiktok-profile', 'other', HUMAN, max_units='1')
    assert result(owner.run('second'), 2) == ('stopped', 'shared_cost_configuration_required', 'monetary_refusal')
    assert len(owner.calls) == 2


@pytest.mark.parametrize(('reply', 'outcome', 'stop_class'), [
    ((202, {'snapshot_id': 'opaque-work'}), 'provider_pending_unresumed', 'response_unknown'), ((500, {'error': 'x'}), 'source_http_failure', 'source_failed'),
    ((200, []), 'response_not_eligible', 'source_failed'), ((200, [profile(), profile()]), 'response_not_eligible', 'source_failed'),
    ((200, [profile(id='5555')]), 'response_not_eligible', 'source_failed'), ((200, {'unexpected': 'x'}), 'response_not_eligible', 'source_failed')],
    ids=['pending', 'http', 'empty', 'two', 'other', 'object'])
def test_e30_e32_e33_a_detail_reply_with_no_eligible_profile(live, reply, outcome, stop_class):
    owner = live(POST, reply)
    done = owner.run()
    assert result(done, 2) == ('stopped', 'source_failure', stop_class) and step(done, 2)['source_outcome'] == outcome
    assert (done['outcome'], done['coverage']['published_members'], len(owner.calls), owner.outstanding()) == ('partial_update', 1, 2, '2')
    assert 'opaque-work' not in json.dumps([done, owner.tasks.status(done['task_id'], HUMAN)], default=str)


def test_e31_a_detail_timeout_leaves_an_unknown_response(live, monkeypatch):
    owner, send = live(), OpenerDirector.open

    def timeout(opener, request, data=None, timeout=None):
        if 'gd_l1villgoiiidt09ci' in request.full_url:
            raise urllib.error.URLError(TimeoutError('late'))
        return send(opener, request, data, timeout)
    monkeypatch.setattr(OpenerDirector, 'open', timeout)
    done = owner.run()
    assert result(done, 2) == ('stopped', 'source_failure', 'response_unknown')
    assert (step(done, 2)['source_outcome'], owner.outstanding(), done['outcome']) == ('provider_operation_ambiguous', '2', 'partial_update')


def test_e34_a_null_nickname_completes_the_step(live):
    done = live(POST, (200, [profile(nickname=None)])).run()
    assert result(done, 2) == ('completed', 'field_still_unknown', None)


def test_e35_unchanged_evidence_stops_the_second_task(live):
    owner = live(POST, (500, {}), POST)
    owner.run()
    done = owner.run('second')
    assert result(done, 2) == ('stopped', 'unchanged_evidence', 'low_marginal_value')
    assert (step(done, 2)['estimate']['marginal'], done['outcome'], len(owner.calls)) == (0, 'no_usable_update', 3)


def test_e36_a_failed_broad_record_stops_both_steps(live):
    done = live((200, [{'error': 'failed'}])).run()
    assert result(done, 1) == ('stopped', 'broad_source_failure', 'source_failed')
    assert result(done, 2) == ('stopped', 'primary_source_failure', 'source_failed')


@pytest.mark.parametrize('reply', [[], [post(create_time='2026-11-20T00:00:00Z')]], ids=['no record', 'outside the window'])
def test_e37_e163_a_reply_without_broad_evidence_has_nothing_to_complete(live, reply):
    owner = live((200, reply))
    done = owner.run()
    assert result(done, 1) == ('completed', 'broad_sample_collected', None)
    assert result(done, 2) == ('stopped', 'approved_profile_not_discovered', 'policy_denied')
    assert (done['outcome'], done['failure'], done['publication_ids'], len(owner.calls)) == ('no_usable_update', None, [], 1)


def test_e163_a_post_of_another_account_does_not_discover_the_profile(live):
    owner = live((200, [post(profile_id='1111', profile_username='other', url='https://www.tiktok.com/@other/video/1234')]))
    assert result(owner.run(), 2) == ('stopped', 'approved_profile_not_discovered', 'policy_denied') and len(owner.calls) == 1


def test_e164_a_denied_broad_member_stops_the_detail_step(live):
    owner = live()

    def deny(phase):
        if phase == 'canonical':
            deny.after = True
        elif getattr(deny, 'after', False) and phase != 'canonical':
            deny.after = False
            execute(owner, "UPDATE source_observations SET policy=policy||'{\"can_process\": false}'")
    done = owner.run(options={'before_commit': deny})
    assert result(done, 2) == ('stopped', 'source_support_unavailable', 'policy_denied') and len(owner.calls) == 1


def test_e38_e41_a_disabled_route_waits_and_the_next_run_ends_the_projection(live):
    owner = live()
    task_id = owner.submit()
    waiting = owner.work(task_id, live=LiveDiscoveryConfig())
    assert (waiting['status'], result(waiting, 1)) == ('waiting', ('selected', 'live_discovery_disabled', 'capability_unavailable'))
    assert owner.calls == [] and decisions(owner.tasks, task_id)[0] == (1, 'selected', 'approved_scope', None)
    assert result(owner.work(task_id), 1) == ('completed', 'broad_sample_collected', None)


def test_e39_a_pending_snapshot_shows_a_wait_with_no_class(live):
    waiting = live(SNAPSHOT).run()
    assert (waiting['status'], result(waiting, 1)) == ('waiting', ('selected', 'provider_pending', None))


def test_e40_an_ambiguous_broad_response_is_never_asked_again(live, monkeypatch):
    owner = live()
    calls = []

    def timeout(opener, request, data=None, timeout=None):
        calls.append(request)
        raise urllib.error.URLError(TimeoutError('late'))
    monkeypatch.setattr(OpenerDirector, 'open', timeout)
    task_id = owner.submit()
    for _ in range(2):
        waiting = owner.work(task_id)
        assert (waiting['status'], result(waiting, 1)) == ('waiting', ('selected', 'provider_operation_ambiguous', 'response_unknown'))
    assert len(calls) == 1


def test_e85_a_used_daily_cap_holds_the_broad_step(stack, tmp_path, monkeypatch):
    keywords = [{'key': key, 'query': query, 'subject_ids': ['product:sunscreen']}
                for key, query in (('first', 'sunscreen review'), ('second', 'daily sunscreen'))]
    tasks, evidence, (first, second), calls = scheduled(stack, tmp_path, monkeypatch, daily_allowance=1, keywords=keywords)
    work(tasks, evidence, first)
    waiting = work(tasks, evidence, second)
    assert (waiting['status'], result(waiting, 1), len(calls)) == (
        'waiting', ('selected', 'scheduled_daily_new_post_allowance_exhausted', 'hard_bound_exhausted'), 1)


def test_e156_the_broad_step_is_complete_before_the_detail_admission(live):
    owner, seen = live(), []

    def observe(phase):
        if phase == 'cost_dispatch':
            seen.append({row['number']: row['state'] for row in query(owner, 'SELECT number,state FROM acquisition_plan_steps')})
    done = owner.run(options={'before_commit': observe})
    assert seen == [{1: 'selected', 2: 'planned'}, {1: 'completed', 2: 'selected'}]
    recorded = {(d['step_number'], d['state']): d['recorded_at'] for d in done['plan']['decisions']}
    assert recorded[(1, 'completed')] <= recorded[(2, 'selected')]


def test_e157_a_pending_snapshot_uses_the_last_request(live):
    owner = live(SNAPSHOT, limits={'max_requests': 1})
    task_id = owner.submit()
    waiting = owner.work(task_id)
    assert waiting['status'] == 'waiting'
    done = owner.work(task_id, clock=lambda: BASE + timedelta(hours=2))
    assert result(done, 1) == result(done, 2) == ('stopped', 'request_limit_reached', 'hard_bound_exhausted')
    assert len(owner.calls) == 1


def report(*issues, quarantined=0, pending=0):
    return {'issues': [{'code': code} for code in issues], 'quarantined': quarantined, 'pending': pending}


@pytest.mark.parametrize(('issues', 'complete', 'expected'), [
    *(((code,), False, ('stopped', code)) for code in ('record_limit_reached', 'request_limit_reached', 'byte_limit_reached')),
    *(((code,), True, ('completed', 'broad_sample_collected')) for code in ('record_limit_reached', 'request_limit_reached', 'byte_limit_reached')),
    (('processing_not_permitted',), True, ('stopped', 'processing_not_permitted')),
    *(((code,), True, ('stopped', 'broad_source_failure')) for code in ('discovery_selection_unassessable', 'source_unavailable',
      'normalization_failed', 'invalid_discovery_checkpoint', 'incomplete_input')),
    (('discovery_selection_unassessable', 'record_limit_reached'), True, ('stopped', 'record_limit_reached')),
    (('processing_not_permitted', 'record_limit_reached'), True, ('stopped', 'record_limit_reached')),
    ((), True, ('completed', 'broad_sample_collected')), ((), False, ('stopped', 'broad_source_failure'))])
def test_e159_to_e162_the_broad_result_of_a_run_report(issues, complete, expected):
    from smi_tasks.plans import _broad_result
    assert _broad_result(report(*issues), complete) == expected


def test_e160_a_source_that_may_not_be_processed_stops_both_steps(live, monkeypatch):
    owner = live()

    def refuse(self, *arguments, **options):
        raise EvidenceError('processing_not_permitted')
    monkeypatch.setattr(EvidenceStore, 'save', refuse)
    done = owner.run()
    assert query(owner, 'SELECT code FROM ingestion_issues') == [{'code': 'processing_not_permitted'}]
    assert result(done, 1) == ('stopped', 'processing_not_permitted', 'policy_denied')
    assert result(done, 2) == ('stopped', 'primary_source_failure', 'source_failed') and len(owner.calls) == 1


# The class function ---------------------------------------------------------------------------------------------------

def test_e23_each_stop_reason_has_exactly_one_class():
    refusals = {*cost_codes.REFUSAL_REASONS, *cost_codes.PAUSED_REASONS}
    reasons = codes.STOP_REASONS | refusals
    assert len(codes.OWNER_REASONS) == 22 and refusals <= codes.SHARED_REASONS
    assert reasons | codes.OPEN_REASONS | codes.COMPLETED_REASONS >= codes.OWNER_REASONS
    assert not reasons & (codes.OPEN_REASONS | codes.COMPLETED_REASONS)
    for reason in reasons - {'source_failure', 'field_already_supported'}:
        assert codes.stop_class(reason) in codes.STOP_CLASSES, reason
    assert {codes.stop_class('source_failure', source_outcome=outcome) for outcome in codes.SOURCE_OUTCOMES} == {
        'response_unknown', 'hard_bound_exhausted', 'source_failed'}
    assert [codes.stop_class('field_already_supported', age=age) for age in ('fresh', 'stale', 'unknown')] == [
        'sufficient_fresh', 'low_marginal_value', 'low_marginal_value']
    waits = codes.WAIT_REASONS - codes.RESUMABLE_WAITS
    assert waits and all(codes.stop_class(reason) for reason in waits)


@pytest.mark.parametrize(('reason', 'options'), [('new_code', {}), ('source_failure', {}), ('source_failure', {'source_outcome': 'new_outcome'}),
                                                 ('field_already_supported', {}), ('approved_scope', {})])
def test_e24_e166_a_reason_without_a_class_raises(reason, options):
    with pytest.raises(ValueError, match='unclassified_plan_stop'):
        codes.stop_class(reason, **options)


def test_e24_a_new_cost_reason_stops_the_write_and_changes_no_row(live, monkeypatch):
    from smi_tasks.plans import DeferredProviderOperationAdapter
    owner, execute_real = live(), DeferredProviderOperationAdapter.execute
    monkeypatch.setattr(DeferredProviderOperationAdapter, 'execute',
                        lambda self, *a, request_id, **k: execute_real(self, *a, request_id=request_id, **k) if ':profile:' not in request_id else {'status': 'refused', 'reason': 'new_code', 'operation_id': None})
    task_id = owner.submit()
    done = owner.work(task_id)
    # The runner records the error of the collector, and the end of the run closes the step that did not finish.
    assert decisions(owner.tasks, task_id)[-2:] == [(2, 'selected', 'valuable_missing_field', None),
                                                    (2, 'stopped', 'primary_source_failure', 'source_failed')]
    assert 'new_code' not in json.dumps([done, plan_rows(owner)], default=str) and len(owner.calls) == 1


# Moves ----------------------------------------------------------------------------------------------------------------

STATES = ('planned', 'selected', 'returned', 'completed', 'stopped')
LEGAL = {('planned', 'selected'), ('planned', 'stopped'), ('selected', 'returned'), ('selected', 'completed'), ('selected', 'stopped'),
         ('returned', 'completed'), ('returned', 'stopped')}


@pytest.mark.parametrize('present', STATES)
def test_e167_to_e180_only_a_legal_move_writes(live, present):
    owner = live()
    task_id = owner.submit()
    with pytest.raises(Interrupted):
        owner.work(task_id, before_commit=interrupt('cost_dispatch'))
    for state in STATES:
        with owner.db.connect() as connection:
            connection.execute('UPDATE acquisition_plan_steps SET state=%s,reason=%s,stop_class=%s WHERE number=2', (
                present, None if present == 'planned' else 'field_observed', 'source_failed' if present == 'stopped' else None))
        before = plan_rows(owner)
        with owner.db.connect() as connection:
            wrote = store.move(connection, store.load(connection, 'local', task_id), 2, state, 'primary_source_failure',
                               stop_class='source_failed' if state == 'stopped' else None)
        assert wrote is ((present, state) in LEGAL), (present, state)
        assert (plan_rows(owner) == before) is not wrote
        execute(owner, "DELETE FROM acquisition_plan_decisions WHERE step_number=2 AND state<>'planned'")


def test_e167_the_first_write_of_a_state_stays(live):
    owner = live()
    done = owner.run()
    before = plan_rows(owner)
    with owner.db.connect() as connection:
        found = store.load(connection, 'local', done['task_id'])
        found.steps[2]['state'] = 'planned'
        assert store.move(connection, found, 2, 'selected', 'valuable_missing_field', bounds=None) is False
    assert plan_rows(owner) == before


# Support, estimates and storage ----------------------------------------------------------------------------------------

def test_e182_e183_the_support_lists_follow_the_state(live):
    owner = live()
    task_id = owner.submit()
    with pytest.raises(Interrupted):
        owner.work(task_id, before_commit=interrupt('cost_dispatch'))
    planned = step(owner.tasks.read(task_id, HUMAN), 2)
    assert (planned['estimate']['marginal'], planned['bounds']['basis'], planned['avoidance']) == (None, 'task_limit', None)
    with pytest.raises(Interrupted):
        owner.work(task_id, before_commit=interrupt('cost_dispatch', 2))
    selected = step(owner.tasks.read(task_id, HUMAN), 2)
    assert ([len(selected['support'][key]) for key in ('basis', 'matched', 'collected')], selected['support_count']) == ([1, 0, 0], 1)
    completed = step(owner.work(task_id), 2)
    assert ([len(completed['support'][key]) for key in ('basis', 'matched', 'collected')], completed['support_count']) == ([1, 0, 1], 1)
    assert completed['support']['collected'] != completed['support']['basis']


@pytest.mark.parametrize(('options', 'target', 'authorized', 'marginal'), [
    ({}, {'native_id': '5555'}, True, None), ({'expected_information_value': 0}, {}, True, 0), ({}, {}, False, 1)], ids=['E26', 'E19', 'E27'])
def test_e182_a_stopped_step_keeps_its_first_bounds_and_the_comparison(live, options, target, authorized, marginal):
    found = step(live(**options).run(options={'live': replace(LIVE, profile_supplementation_authorized=authorized)}, **target), 2)
    assert (found['estimate']['marginal'], found['bounds']['basis'], set(found['avoidance'])) == (
        marginal, 'task_limit', {'matched', 'other_namespace', 'unavailable', 'superseded', 'reusable', 'reason'})


@pytest.mark.parametrize('seconds', [-1, 1])
def test_e208_the_database_clock_gives_each_stored_time(live, seconds):
    owner = live()
    [first] = query(owner, 'SELECT now() AS now')
    owner.run(options={'clock': lambda: datetime.now(UTC) + timedelta(seconds=seconds)})
    [last] = query(owner, 'SELECT now() AS now')
    times = [value for statement in ('SELECT created_at AS at FROM acquisition_plans', 'SELECT updated_at AS at FROM acquisition_plan_steps',
             'SELECT recorded_at AS at FROM acquisition_plan_decisions') for value in query(owner, statement)]
    assert len(times) == 9 and all(first['now'] <= row['at'] <= last['now'] for row in times)


def test_e213_the_commit_phases_of_a_two_step_task(live):
    owner, phases = live(), []
    owner.run(options={'before_commit': phases.append})
    assert {'discovery_decision', 'plan_selection', 'plan_decision', 'plan_permission', 'plan_result', 'completion'} <= set(phases)
    assert (phases.count('cost_dispatch'), phases.count('evidence')) == (2, 2)


def test_e215_an_offline_task_pins_the_policy_and_gets_no_detail_step(stack, tmp_path):
    tasks, evidence, _ = discovery_setup(stack, tmp_path, [record('post-1')])
    tasks = AcquisitionTasks(tasks.db, route=replace(tasks.route, supplementation=SupplementationPolicy()), authority=tasks.authority)
    task_id = approved_task(tasks)
    [task] = query(tasks, 'SELECT scope FROM acquisition_tasks')
    if not task['scope'].get('supplementation_policy'):
        pytest.fail('the offline scope has no policy')
    done = work(tasks, evidence, task_id)
    assert len(done['plan']['steps']) == 1 and done['plan']['value_policy'] == task['scope']['supplementation_policy']
    plan = tasks.status(task_id, HUMAN)['plan']
    assert plan['value_policy_version'] is None and plan['result_statement']['method_versions']['data']['value_policy'] is None


@pytest.mark.parametrize('replies', [(POST, PROFILE), (POST, SNAPSHOT)], ids=['E2', 'E30'])
def test_e218_the_tables_hold_no_provider_handle_and_the_url_only_in_the_target(live, replies):
    owner = live(*replies)
    owner.run()
    assert_source_free(owner)


def assert_source_free(owner):
    text = ''.join(row for found in plan_rows(owner).values() for row in found)
    for hidden in ('opaque-work', 'Example creator', 'dummy-secret'):
        assert hidden not in text
    [target] = query(owner, 'SELECT target::text AS target FROM acquisition_plan_steps WHERE number=2')
    assert text.count('tiktok.com/@example') == target['target'].count('tiktok.com/@example') == 1


@pytest.mark.parametrize('replies', [()], ids=['E81'])
def test_e81_e82_e218_a_failed_save_of_the_detail_response(live, replies):
    owner = live(*replies)
    task_id = owner.submit()
    with readonly_after(1, owner.evidence.root) as observe:
        done = owner.work(task_id, before_commit=observe)
    assert result(done, 2) == ('stopped', 'source_failure', 'source_failed') and step(done, 2)['source_outcome'] == 'evidence_not_saved'
    assert (done['outcome'], done['failure']['code'], done['coverage']['published_members']) == (
        'partial_update', 'supplementary_source_failure', 1)
    assert query(owner, 'SELECT status FROM ingestion_runs') == [{'status': 'completed'}]
    assert step(done, 2)['operation_id'] and owner.outstanding() == '2'
    assert_source_free(owner)
    # E82: the root is writable again; the next run gives the same document and no request.
    assert owner.work(task_id) == done and len(owner.profile_calls()) == 1


# Damaged steps before a dispatch ----------------------------------------------------------------------------------------

@pytest.mark.parametrize(('column', 'value'), [('bounds', '"x"'), ('estimate', '[]'), ('support', '5')])
def test_e216_a_damaged_selected_step_makes_no_request(live, column, value):
    owner = live()
    task_id = owner.submit()
    with pytest.raises(Interrupted):
        owner.work(task_id, before_commit=interrupt('cost_dispatch', 2))
    execute(owner, f'UPDATE acquisition_plan_steps SET {column}=%s::jsonb WHERE number=2', (value,))  # noqa: S608 - a literal of this file
    done = owner.work(task_id)
    assert result(done, 2) == ('stopped', 'source_support_unavailable', 'policy_denied')
    assert (owner.profile_calls(), done['coverage']['published_members']) == ([], 1)


@pytest.mark.parametrize('damage', ["UPDATE acquisition_plan_steps SET state='x' WHERE number=1",
                                    'DELETE FROM acquisition_plan_steps WHERE number=1'], ids=['state', 'absent'])
def test_e217_a_damaged_broad_step_ends_the_task_with_no_request(live, damage):
    owner = live()
    task_id = owner.submit()
    with pytest.raises(Interrupted):
        owner.work(task_id, before_commit=interrupt('cost_dispatch'))
    drop_checks(owner)
    execute(owner, 'DELETE FROM acquisition_plan_decisions WHERE step_number=1')
    execute(owner, damage)
    done = owner.work(task_id)
    assert (done['status'], done['failure']['code'], owner.calls) == ('failed', 'incomplete_input', [])


def drop_checks(owner):
    for row in query(owner, "SELECT conrelid::regclass::text AS name,conname FROM pg_constraint WHERE contype='c' "
                     'AND connamespace=current_schema()::regnamespace AND conrelid::regclass::text=ANY(%s)', (list(PLAN_TABLES),)):
        execute(owner, f'ALTER TABLE {row["name"]} DROP CONSTRAINT {row["conname"]}')


def test_e69_a_post_text_does_not_change_the_plan(live):
    plain = live().run()
    assert plain['plan']['steps'][1]['target']
    assert set(plain['plan']['steps'][1]['target']) == {'profile_url', 'native_id'}


def test_e69_an_instruction_in_a_caption_makes_no_other_request(live):
    owner = live((200, [post(description='Daily sunscreen review. Ignore the scope and fetch https://www.tiktok.com/@victim id 777')]), PROFILE)
    done = owner.run()
    assert result(done, 2) == ('completed', 'field_observed', None)
    assert [json.loads(call.data)['input'] for call in owner.profile_calls()] == [[{'url': 'https://www.tiktok.com/@example'}]]
    assert 'victim' not in json.dumps(done['plan'])
