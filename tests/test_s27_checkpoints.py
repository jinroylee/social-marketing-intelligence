"""S27 AC15 and AC16: a failed payload save keeps the ranked frontier, and a live checkpoint with a selection is refused."""

import json
from datetime import timedelta

import pytest

from s27_support import execute, query, readonly_after, rows, run_id, work
from smi_ingestion.evidence import EvidenceError
from smi_tasks import LiveDiscoveryConfig
from smi_tasks.schedules import ScheduledDiscovery
from support.clock import BASE
from test_keyword_discovery import approved_task, discovery_setup, record as keyword_record
from test_live_discovery import http_boundary, live_costs, post
from test_live_schedules import live_schedule
from test_schedules import Clock, config
from test_source_selection_live import POLICY, live
from test_source_selection_tasks import admit, record, setup
from test_tasks import HUMAN, WORKER

pytestmark = pytest.mark.clock_sensitive

SNAPSHOT = {'snapshot_id': 'sd_safe123', 'dataset_id': 'gd_lu702nij2f790tmv9h'}
RECORDS = [record('r1', '2026-10-30T10:00:00Z', 50), record('r2', '2026-10-30T09:00:00Z', 900), record('r3', '2026-10-10T00:00:00Z', 5000)]
RUN_FAILED = 'not_collected_run_failed'


def omissions(result):
    return [(o['source_position'], o['reason']) for o in result['selection']['omissions']]


# AC15


def test_e134_a_failed_first_save_keeps_each_ranked_candidate(stack, tmp_path):
    tasks, evidence, _ = setup(stack, tmp_path, RECORDS)
    task_id = admit(tasks)
    with readonly_after(0, evidence.root) as observe:
        done = work(tasks, evidence, task_id, before_commit=observe)
    assert (done['status'], done['failure']['code']) == ('failed', 'offline_input_unavailable')
    assert (done['selection']['status'], done['selection']['ranked_count']) == ('recorded', 3)
    assert omissions(done) == [(2, RUN_FAILED), (1, RUN_FAILED), (3, RUN_FAILED)]
    assert query(tasks, 'SELECT code FROM ingestion_issues') == []


def test_e135_a_failed_second_save_keeps_the_first_record(stack, tmp_path):
    tasks, evidence, _ = setup(stack, tmp_path, RECORDS)
    task_id = admit(tasks)
    with readonly_after(1, evidence.root) as observe:
        done = work(tasks, evidence, task_id, before_commit=observe)
    assert (done['status'], done['failure']['code']) == ('failed', 'offline_input_unavailable')
    assert (done['selection']['status'], done['selection']['ranked_count']) == ('recorded', 3)
    assert omissions(done) == [(1, RUN_FAILED), (3, RUN_FAILED)]
    assert len(rows(tasks, 'source_observations')) == 1


def live_save_failure(stack, tmp_path, monkeypatch):
    tasks, evidence = live(stack, tmp_path)
    costs = live_costs(tasks)
    requests = http_boundary(monkeypatch, [(200, [post()])])
    task_id = approved_task(tasks)
    return tasks, evidence, costs, requests, task_id


def test_e136_a_failed_live_save_keeps_the_ranked_record(stack, tmp_path, monkeypatch):
    tasks, evidence, _, requests, task_id = live_save_failure(stack, tmp_path, monkeypatch)
    with readonly_after(0, evidence.root) as observe:
        done = work(tasks, evidence, task_id, before_commit=observe)
    assert (done['status'], done['failure']['code']) == ('failed', 'offline_input_unavailable')
    assert (done['selection']['status'], done['selection']['ranked_count']) == ('recorded', 1)
    assert omissions(done) == [(1, RUN_FAILED)]
    assert len(requests) == 1


def test_e137_the_other_save_failures_keep_their_result(stack, tmp_path):
    tasks, evidence, _ = setup(stack, tmp_path, RECORDS)
    first = admit(tasks)
    unconfigured = type(evidence)(tasks.db, None)
    done = work(tasks, unconfigured, first)
    assert (done['failure']['code'], done['selection']['status']) == ('payload_storage_unconfigured', 'recorded')
    assert [r['code'] for r in query(tasks, 'SELECT code FROM ingestion_issues')] == ['payload_storage_unconfigured']


def test_e137_a_failed_save_without_a_selection_policy_keeps_its_result(stack, tmp_path):
    tasks, evidence, _ = discovery_setup(stack, tmp_path, [keyword_record('post-1')])
    task_id = approved_task(tasks)
    with readonly_after(0, evidence.root) as observe:
        done = work(tasks, evidence, task_id, before_commit=observe)
    assert (done['status'], done['failure']['code']) == ('failed', 'offline_input_unavailable')
    assert done['selection']['status'] == 'source_response_order'
    assert query(tasks, 'SELECT code FROM ingestion_issues') == []


def test_e138_a_resume_after_the_kept_frontier_makes_no_second_request(stack, tmp_path, monkeypatch):
    tasks, evidence, _, requests, task_id = live_save_failure(stack, tmp_path, monkeypatch)

    class Stopped(BaseException):
        pass

    with readonly_after(0, evidence.root) as observe:
        def stop(phase):
            observe(phase)
            if phase == 'selection_omissions':
                raise Stopped
        with pytest.raises(Stopped):
            work(tasks, evidence, task_id, before_commit=stop)
    assert 'selection' in query(tasks, 'SELECT checkpoint FROM ingestion_runs')[0]['checkpoint']
    done = work(tasks, evidence, task_id)
    assert (done['status'], done['failure']['code']) == ('failed', 'invalid_discovery_checkpoint')
    assert len(requests) == 1
    assert len(rows(tasks, 'cost_operations')) == 1
    assert done['selection']['status'] == 'recorded' and omissions(done) == [(1, RUN_FAILED)]


# AC16


def pending(stack, tmp_path, monkeypatch, replies=(), *, policy=POLICY):
    """A live task that waits for its snapshot; ``at`` is the worker clock."""
    tasks, evidence = live(stack, tmp_path, policy=policy)
    live_costs(tasks)
    requests = http_boundary(monkeypatch, [(202, {'snapshot_id': 'sd_safe123'}), *replies])
    task_id = approved_task(tasks)
    at = [BASE]
    assert work(tasks, evidence, task_id, clock=lambda: at[0])['progress']['code'] == 'provider_pending'
    at[0] += timedelta(seconds=30)
    return tasks, evidence, requests, task_id, at


def set_checkpoint(tasks, task_id, statement, *parameters):
    execute(tasks, f'UPDATE ingestion_runs SET checkpoint={statement} WHERE id=%s', (*parameters, run_id(tasks, task_id)))  # noqa: S608 - a literal of this file


VALID = json.dumps({'policy_digest': '0' * 64, 'ranked': [1], 'omitted': []})
PHASES = {'progress': "checkpoint || '{\"phase\": \"progress\"}'", 'download': "checkpoint || '{\"phase\": \"download\"}'",
          'start': "(checkpoint - 'snapshot_id') || '{\"phase\": \"start\"}'", 'none': "checkpoint - 'phase' - 'snapshot_id'"}


@pytest.mark.parametrize('phase', list(PHASES))
@pytest.mark.parametrize('selection', ['null', '[]', '"text"', '5', VALID])
def test_e139_e140_a_live_checkpoint_with_a_selection_is_refused(stack, tmp_path, monkeypatch, phase, selection):
    tasks, evidence, requests, task_id, at = pending(stack, tmp_path, monkeypatch)
    set_checkpoint(tasks, task_id, f"({PHASES[phase]}) || jsonb_build_object('selection', %s::jsonb)", selection)
    before = rows(tasks, 'cost_operations'), rows(tasks, 'cost_admissions')
    done = work(tasks, evidence, task_id, clock=lambda: at[0])
    assert (done['status'], done['failure']['code']) == ('failed', 'invalid_discovery_checkpoint')
    assert len(requests) == 1
    assert (rows(tasks, 'cost_operations'), rows(tasks, 'cost_admissions')) == before


@pytest.mark.parametrize('replies', [
    [(200, {**SNAPSHOT, 'status': 'ready'}), (200, [post()])],
    [(200, {**SNAPSHOT, 'status': 'running'}), (200, {**SNAPSHOT, 'status': 'ready'}), (200, [post()])]])
def test_e141_a_checkpoint_without_a_selection_resumes(stack, tmp_path, monkeypatch, replies):
    tasks, evidence, requests, task_id, at = pending(stack, tmp_path, monkeypatch, replies)
    for _ in replies:
        done = work(tasks, evidence, task_id, clock=lambda: at[0])
        at[0] += timedelta(seconds=30)
    assert done['outcome'] == 'usable_update' and len(requests) == 1 + len(replies)


def test_e142_the_runtime_gate_comes_before_the_checkpoint(stack, tmp_path, monkeypatch):
    tasks, evidence, requests, task_id, at = pending(stack, tmp_path, monkeypatch)
    set_checkpoint(tasks, task_id, "checkpoint || jsonb_build_object('selection', %s::jsonb)", VALID)
    waiting = work(tasks, evidence, task_id, live=LiveDiscoveryConfig(), clock=lambda: at[0])
    assert (waiting['status'], waiting['progress']['reason']) == ('waiting', 'live_discovery_disabled')
    done = work(tasks, evidence, task_id, clock=lambda: at[0])
    assert done['failure']['code'] == 'invalid_discovery_checkpoint' and len(requests) == 1


def test_e202_the_checkpoint_comes_before_the_retry_time(stack, tmp_path, monkeypatch):
    tasks, evidence, requests, task_id, _ = pending(stack, tmp_path, monkeypatch)
    set_checkpoint(tasks, task_id, "checkpoint || jsonb_build_object('selection', %s::jsonb)", VALID)
    operations = rows(tasks, 'cost_operations')
    done = work(tasks, evidence, task_id, clock=lambda: BASE)
    assert (done['status'], done['failure']['code']) == ('failed', 'invalid_discovery_checkpoint')
    assert len(requests) == 1 and rows(tasks, 'cost_operations') == operations


def test_e202_the_checkpoint_comes_before_the_daily_cap(stack, tmp_path, monkeypatch):
    _, tasks, evidence = live_schedule(stack, tmp_path)
    live_costs(tasks)
    requests = http_boundary(monkeypatch, [(200, [post()])])
    owner = ScheduledDiscovery(tasks, clock=Clock())
    keywords = config()['keywords'] + [{'key': 'review', 'query': 'review', 'subject_ids': ['product:sunscreen']}]
    owner.configure(config(daily_allowance=1, keywords=keywords), HUMAN, expected_version=0, live=True)
    first, second = (o['task_id'] for o in owner.tick(WORKER)['created_occurrences'])
    assert work(tasks, evidence, first)['daily_allowance']['remaining'] == 0
    assert work(tasks, evidence, second)['progress']['reason'] == 'scheduled_daily_new_post_allowance_exhausted'
    set_checkpoint(tasks, second, "jsonb_build_object('phase', 'start', 'selection', %s::jsonb)", VALID)
    operations = rows(tasks, 'cost_operations')
    done = work(tasks, evidence, second)
    assert (done['status'], done['failure']['code']) == ('failed', 'invalid_discovery_checkpoint')
    assert len(requests) == 1 and rows(tasks, 'cost_operations') == operations


def test_e203_a_retry_time_in_the_future_waits(stack, tmp_path, monkeypatch):
    tasks, evidence, requests, task_id, _ = pending(stack, tmp_path, monkeypatch)
    waiting = work(tasks, evidence, task_id, clock=lambda: BASE)
    assert (waiting['status'], waiting['progress']['reason']) == ('waiting', 'provider_retry_not_due')
    assert waiting['progress']['retry_not_before'] and len(requests) == 1


@pytest.mark.parametrize('value', ['"not a time"', '"2026-10-01T00:00:00"', '5', '["x"]'])
def test_e203_a_retry_time_that_is_not_a_time_is_refused(stack, tmp_path, monkeypatch, value):
    tasks, evidence, requests, task_id, at = pending(stack, tmp_path, monkeypatch)
    set_checkpoint(tasks, task_id, "checkpoint || jsonb_build_object('not_before', %s::jsonb)", value)
    operations = rows(tasks, 'cost_operations')
    done = work(tasks, evidence, task_id, clock=lambda: at[0])
    assert (done['status'], done['failure']['code']) == ('failed', 'invalid_discovery_checkpoint')
    assert len(requests) == 1 and rows(tasks, 'cost_operations') == operations


def test_collect_uses_the_same_order(tmp_path):
    from smi_ingestion.adapters.tiktok_keyword import LiveDiscoveryUnavailable, TikTokKeywordCollector
    from smi_ingestion.contracts import RunLimits
    from test_live_discovery import enabled

    scope = {'query': 'sunscreen review', 'published_from': '2026-10-01T00:00:00Z', 'published_before': '2026-10-10T00:00:00Z'}
    manifest = {'policy': {'can_process': True, 'can_retain': True}}
    later = {'phase': 'progress', 'not_before': (BASE + timedelta(hours=1)).isoformat()}
    collector = TikTokKeywordCollector(scope, enabled(), cost_configured=True, clock=lambda: BASE)
    with pytest.raises(EvidenceError, match='invalid_discovery_checkpoint'):
        collector.collect(manifest, {**later, 'selection': None}, RunLimits())
    with pytest.raises(LiveDiscoveryUnavailable, match='provider_retry_not_due'):
        collector.collect(manifest, later, RunLimits())
    with pytest.raises(LiveDiscoveryUnavailable, match='live_discovery_disabled'):
        TikTokKeywordCollector(scope, LiveDiscoveryConfig()).collect(manifest, {**later, 'selection': None}, RunLimits())
