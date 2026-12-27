"""S27 AC7, AC8 and AC16: recovery after a stop at each commit, competing workers and lost sessions."""

from concurrent.futures import ThreadPoolExecutor
import json
import threading

import pytest

from s27_support import (LIVE, POST, PROFILE, Interrupted, Live, decisions, execute, interrupt, plan_rows, query, readonly_after, result, step, work)
from smi_costs import codes as cost_codes
from smi_ingestion.evidence import EvidenceError
from smi_tasks import OfflineTaskWorker, TaskExecutionLost
from dataclasses import replace
from test_s27_avoidance import broad, retain
from test_tasks import HUMAN, WORKER
from support.clock import BASE

COMPLETE = [(1, 'selected', 'approved_scope', None), (1, 'completed', 'broad_sample_collected', None), (2, 'planned', None, None),
            (2, 'selected', 'valuable_missing_field', None), (2, 'returned', 'awaiting_mapping', None), (2, 'completed', 'field_observed', None)]


@pytest.fixture
def live(stack, tmp_path, monkeypatch):
    return lambda *replies, **options: Live(stack, tmp_path, monkeypatch, replies or (POST, PROFILE), **options)


def stopped_at(owner, phase, number=1):
    """Run one task until the process stops at the commit; return its ID."""
    task_id = owner.submit()
    with pytest.raises(Interrupted):
        owner.work(task_id, before_commit=interrupt(phase, number))
    return task_id


PHASES = [('discovery_decision', 1), ('plan_selection', 1), ('plan_decision', 1), ('plan_permission', 1), ('plan_decision', 2), ('evidence', 1),
          ('canonical', 1), ('canonical', 2), ('plan_result', 1), ('publication', 1), ('completion', 1), ('cost_dispatch', 1), ('cost_dispatch', 2)]


@pytest.mark.parametrize(('phase', 'number'), PHASES, ids=[f'{phase}-{number}' for phase, number in PHASES])
def test_e70_to_e72_e77_e78_a_stop_at_a_commit_repeats_no_request_and_no_decision(live, phase, number):
    owner = live()
    task_id = stopped_at(owner, phase, number)
    if phase == 'discovery_decision':
        assert plan_rows(owner) == {'acquisition_plans': [], 'acquisition_plan_steps': [], 'acquisition_plan_decisions': []}
        assert query(owner, 'SELECT * FROM discovery_history') == []
    published = query(owner, 'SELECT id FROM knowledge_publications')
    done = owner.work(task_id)
    lost = {('evidence', 1): 'broad', ('plan_decision', 2): 'detail'}.get((phase, number))
    if lost == 'broad':
        # The broad response is lost after its dispatch: the task waits, and no second request is made.
        assert (done['status'], len(owner.calls), result(done, 1)[2]) == ('waiting', 1, 'response_unknown')
        return
    if lost == 'detail':
        assert result(done, 2) == ('stopped', 'cost_operation_in_flight_or_uncertain', 'response_unknown')
    else:
        assert decisions(owner.tasks, task_id) == COMPLETE
    assert len(query(owner, 'SELECT id FROM acquisition_plans')) == 1 and len(owner.calls) == 2
    assert not published or [str(row['id']) for row in published] == done['publication_ids']
    before = plan_rows(owner)
    assert owner.work(task_id) == done and plan_rows(owner) == before and len(owner.calls) == 2


def test_e73_withdrawn_support_stops_a_selected_step(live):
    owner = live()
    task_id = stopped_at(owner, 'cost_dispatch', 2)
    owner.evidence.revoke(step(owner.tasks.read(task_id, HUMAN), 2)['support']['basis'][0]['observation_id'])
    assert result(owner.work(task_id), 2) == ('stopped', 'source_support_unavailable', 'policy_denied') and owner.profile_calls() == []


def test_e74_a_removed_authorization_stops_a_selected_step(live):
    owner = live()
    task_id = stopped_at(owner, 'cost_dispatch', 2)
    done = owner.work(task_id, live=replace(LIVE, profile_supplementation_authorized=False))
    assert result(done, 2) == ('stopped', 'profile_supplementation_authorization_required', 'policy_denied') and owner.profile_calls() == []


def test_e75_new_support_stops_a_selected_step(live):
    owner = live()
    task_id = stopped_at(owner, 'cost_dispatch', 2)
    retain(owner, captured=BASE)
    done = owner.work(task_id, clock=lambda: BASE)
    assert result(done, 2) == ('stopped', 'field_already_supported', 'sufficient_fresh') and owner.profile_calls() == []
    assert (step(done, 2)['avoidance']['matched'], step(done, 2)['estimate']['marginal']) == (1, 0)


def test_e76_a_lost_detail_response_is_never_asked_again(live):
    owner = live()
    task_id = stopped_at(owner, 'evidence', 2)
    done = owner.work(task_id)
    found = result(done, 2)
    assert found[0] == 'stopped' and found[1] in cost_codes.PAUSED_REASONS | {'source_failure'} and found[2] in ('response_unknown', 'source_failed')
    assert found == ('stopped', 'cost_operation_in_flight_or_uncertain', 'response_unknown')
    assert (len(owner.profile_calls()), done['coverage']['published_members']) == (1, 1)


@pytest.mark.parametrize('phase', ['plan_selection', 'plan_decision', 'plan_result'])
def test_e80_a_lost_session_writes_nothing_and_a_second_worker_continues(live, phase):
    owner, executions = live(), []
    task_id = owner.submit()

    def lose(current):
        if current == phase:
            executions[0].disconnect()
    with pytest.raises(TaskExecutionLost):
        owner.work(task_id, before_commit=lose, on_execution=executions.append)
    done = owner.work(task_id)
    assert decisions(owner.tasks, task_id) == COMPLETE and done['outcome'] == 'usable_update' and len(owner.calls) == 2


def test_e8_two_workers_write_one_plan(live):
    owner = live()
    task_id, barrier = owner.submit(), threading.Barrier(2, timeout=20)

    def run(_):
        barrier.wait()
        try:
            return owner.work(task_id)['status']
        except EvidenceError as error:
            return error.code
    with ThreadPoolExecutor(2) as pool:
        found = list(pool.map(run, range(2)))
    assert 'completed' in found
    assert decisions(owner.tasks, task_id) == COMPLETE and len(owner.calls) == 2


def test_e143_the_detail_step_runs_with_a_saved_selection(stack, tmp_path, monkeypatch):
    from test_source_selection_live import supplemented
    from test_supplementation import boundary
    from s27_support import approved_task, proposal, target
    tasks, evidence = supplemented(stack, tmp_path)
    calls = boundary(monkeypatch, [POST, PROFILE])
    task_id = approved_task(tasks, proposal(profile_supplement=target()))
    with pytest.raises(Interrupted):
        work(tasks, evidence, task_id, before_commit=interrupt('cost_dispatch', 2))
    [run] = query(tasks, 'SELECT checkpoint FROM ingestion_runs')
    assert {'selection', 'supplementation_phase'} <= set(run['checkpoint'])
    assert result(work(tasks, evidence, task_id), 2) == ('completed', 'field_observed', None) and len(calls) == 2


def test_e184_a_revoked_profile_observation_keeps_the_result_of_the_step(live):
    owner = live()
    task_id = stopped_at(owner, 'plan_result')
    [profile] = query(owner, "SELECT id FROM source_observations WHERE adapter_id='brightdata-tiktok-profile'")
    owner.evidence.revoke(str(profile['id']))
    done = owner.work(task_id)
    assert result(done, 2) == ('completed', 'field_observed', None)
    assert (step(done, 2)['support_count'], step(done, 2)['available_count']) == (1, 0)
    assert (done['status'], done['failure']['code'], len(owner.profile_calls())) == ('failed', 'publication_support_unavailable', 1)


def test_e221_a_task_that_ends_by_an_error_closes_both_steps(live):
    owner = live()
    task_id = owner.submit()
    with readonly_after(0, owner.evidence.root):
        done = owner.work(task_id)
    assert (done['status'], done['failure']['code']) == ('failed', 'offline_input_unavailable')
    assert result(done, 1) == ('stopped', 'broad_source_failure', 'source_failed')
    assert result(done, 2) == ('stopped', 'primary_source_failure', 'source_failed')


def test_e221_an_offline_task_that_ends_by_an_error_closes_its_step(stack, tmp_path):
    from test_keyword_discovery import approved_task, discovery_setup
    tasks, evidence, _ = discovery_setup(stack, tmp_path)
    task_id = approved_task(tasks)
    with readonly_after(0, evidence.root):
        done = work(tasks, evidence, task_id)
    assert result(done, 1) == ('stopped', 'broad_source_failure', 'source_failed')


def test_e221_a_failure_after_the_run_does_not_change_the_closed_steps(live):
    owner = live()
    task_id = stopped_at(owner, 'publication')
    before = plan_rows(owner)
    assert decisions(owner.tasks, task_id) == COMPLETE
    observations = query(owner, 'SELECT id FROM source_observations')
    for row in observations:
        owner.evidence.revoke(str(row['id']))
    done = owner.work(task_id)
    assert done['status'] == 'failed' and plan_rows(owner) == before


def test_e223_a_stop_at_the_failed_save_never_repeats_the_request(live):
    owner = live()
    task_id = owner.submit()
    seen = interrupt('plan_save_failed')
    with readonly_after(1, owner.evidence.root) as observe, pytest.raises(Interrupted):
        owner.work(task_id, before_commit=lambda phase: (observe(phase), seen(phase)))
    done = owner.work(task_id)
    found = result(done, 2)
    assert found[0] == 'stopped' and found[1] in cost_codes.PAUSED_REASONS and found[2] == 'response_unknown'
    assert (len(owner.profile_calls()), done['coverage']['published_members']) == (1, 1)


def test_e198_a_damaged_plan_does_not_stop_the_cost_link_or_the_observer(live):
    owner, seen = live(), []
    task_id = stopped_at(owner, 'cost_dispatch', 2)
    [attempt] = query(owner, 'SELECT id FROM acquisition_attempts')
    expected = owner.tasks.resolve_cost_attribution(task_id, str(attempt['id']), WORKER)
    execute(owner, "UPDATE acquisition_plans SET capability='[]'")
    for table in ('acquisition_plan_steps', 'acquisition_plan_decisions'):
        execute(owner, f"UPDATE {table} SET estimate='\"x\"',support='[]'")  # noqa: S608 - a literal of this file
    assert owner.tasks.resolve_cost_attribution(task_id, str(attempt['id']), WORKER) == expected
    done = OfflineTaskWorker(owner.db, owner.evidence.root, live_discovery=LIVE, on_progress=seen.append).run_one(task_id, WORKER)
    assert seen and done['outcome'] == 'failure' or done['coverage']['published_members'] == 1
    assert owner.profile_calls() == [] and 'incomplete_input' in json.dumps([done, seen], default=str)


def test_e67_e68_a_new_subject_needs_a_new_approved_task(live):
    owner = live(broad(1), PROFILE, broad(2))
    first = owner.run()
    before = [row for rows in plan_rows(owner).values() for row in rows]
    scope = {'subject_ids': ('product:foundation',)}
    from s27_support import proposal, target
    saved = owner.tasks.save_proposal(proposal(profile_supplement=target(), **scope), WORKER, request_id='second')
    with pytest.raises(EvidenceError):
        owner.tasks.submit_approved(saved['proposal_id'], WORKER, approval_id=saved['proposal_id'],
                                    scope_digest=first['scope']['execution_digest'], request_id='second')
    assert len(query(owner, 'SELECT id FROM acquisition_tasks')) == 1 and len(owner.calls) == 2
    second = owner.run('second', scope=scope)
    after = [row for rows in plan_rows(owner).values() for row in rows]
    assert second['plan']['scope_digest'] != first['plan']['scope_digest'] and set(before) < set(after)


