"""S13 recovery and reconnect (AC9) and waiting, partial and no-update tasks (AC10) over TR2 and TR3.

The worker runs in a separate process on real PostgreSQL with the simulated ``fixture-json``
route. The test reads TR3 over loopback HTTP while it runs and kills it at named points.
"""

from __future__ import annotations

import json
import select
import subprocess
import sys
import time
from datetime import datetime

import pytest

from task_events_support import (HUMAN, ONE_INPUT_PHASES, SimulatedWait, all_events, campaign_task, phases, run, served_tasks, sql,
                                 table_rows)

WORKER_PROCESS = '''
import json, sys, time
from pathlib import Path
from smi_ingestion.db import Database
from smi_ingestion.evidence_sets import ActorContext
from smi_tasks import OfflineTaskWorker
mode, point, pause = sys.argv[5], sys.argv[6], float(sys.argv[7])
def progress(view):
    if mode == 'progress' and view['progress']['phase'] == point:
        print(json.dumps({'phase': point}), flush=True)
        time.sleep(60)
    time.sleep(pause)
def commit(phase):
    if mode == 'commit' and phase == point:
        print(json.dumps({'phase': point}), flush=True)
        time.sleep(60)
OfflineTaskWorker(Database(sys.argv[1], sys.argv[2]), Path(sys.argv[3]), on_progress=progress, before_commit=commit).run_one(
    sys.argv[4], ActorContext('local', 'original-process', 'automation'))
'''


def worker(tasks, evidence, task_id, mode='none', point='', pause=0.0):
    return subprocess.Popen([sys.executable, '-c', WORKER_PROCESS, tasks.db.dsn, tasks.db.schema, str(evidence.root), task_id, mode, point,
                             str(pause)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def stop(process):
    if process.poll() is None:
        process.kill()
    process.wait(timeout=10)
    process.stdout.close()
    process.stderr.close()


def reached(process):
    assert select.select([process.stdout], [], [], 30)[0], process.stderr.read() if process.poll() is not None else 'worker did not reach the point'
    return json.loads(process.stdout.readline())


def poll(client, task_id, cursor):
    """Read TR3 pages from ``cursor`` until ``cursor`` equals ``head``; return (events, cursor)."""
    events = []
    while True:
        status, body = client.get(f'/tasks/{task_id}/events?after={cursor}')
        assert status == 200 and body['data']['reset'] is None, body
        events += body['data']['events']
        if body['data']['cursor'] == cursor or body['data']['cursor'] == body['data']['head']:
            return events, body['data']['cursor']
        cursor = body['data']['cursor']


def test_e35_polling_and_a_new_client_from_the_saved_cursor_read_each_event_once_in_order(stack, tmp_path):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path, inputs=5)
    process = worker(tasks, evidence, task_id, pause=0.15)
    seen, live, cursor = [], [], 0
    deadline = time.monotonic() + 60
    try:
        with served_tasks(tasks) as client:
            # Poll until the worker exits. An event counts as live when the worker is still alive after the read returns.
            while process.poll() is None and time.monotonic() < deadline:
                events, cursor = poll(client, task_id, cursor)
                seen += events
                if process.poll() is None:
                    live += events
                time.sleep(0.1)
        # Reconnect: a new server and client continue from the saved cursor.
        process.wait(timeout=60)
        with served_tasks(tasks) as client:
            events, cursor = poll(client, task_id, cursor)
            seen += events
    finally:
        stop(process)
    assert process.returncode == 0
    # S13-A01, AC9, E35: the poll reads worker events while the worker runs, not only after it exits.
    assert len(live) > 0
    assert {e['phase'] for e in live} & {'collecting', 'evidence_committed', 'canonical_committed'}, [e['phase'] for e in live]
    sequences = [e['sequence'] for e in seen]
    assert sequences == list(range(1, 17)) and cursor == 16
    assert [e['phase'] for e in seen] == (['accepted', 'collecting'] + ['evidence_committed', 'canonical_committed'] * 5
                                          + ['publication_prepared', 'interpretation_prepared', 'publication_committed', 'completed'])
    times = [datetime.fromisoformat(e['recorded_at']) for e in seen]
    assert all(times) and times == sorted(times)


def test_e36_a_kill_after_the_publication_commit_keeps_one_receipt_and_the_successor_completes(stack, tmp_path):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    process = worker(tasks, evidence, task_id, 'progress', 'publication_committed')
    try:
        reached(process)
    finally:
        stop(process)
    with served_tasks(tasks) as client:
        before = client.get(f'/tasks/{task_id}')[1]['data']
        assert before['state'] == 'recoverable' and before['publication_count'] == 1
        original_execution = all_events(tasks, task_id)[-1]['execution_id']
        completed = run(tasks, evidence, task_id)
        after = client.get(f'/tasks/{task_id}')[1]['data']
    assert after['state'] == 'completed_usable'
    assert after['publication_ids'] == before['publication_ids'] == completed['publication_ids']
    assert [a['attempt_id'] for a in after['attempts']] == [a['attempt_id'] for a in before['attempts']]
    assert after['attempts'][0]['run_id'] == before['attempts'][0]['run_id']
    events = all_events(tasks, task_id)
    assert [e['phase'] for e in events] == ONE_INPUT_PHASES[:-1] + ['resumed', 'completed']
    assert [e['sequence'] for e in events] == list(range(1, 10))
    resumed = events[-2]
    assert resumed['execution_id'] not in {None, original_execution}
    assert events[-1]['execution_id'] == resumed['execution_id']
    assert sql(tasks, 'SELECT count(*) AS n FROM acquisition_task_publications WHERE task_id=%s', (task_id,))[0]['n'] == 1


def test_e37_a_kill_before_the_publication_commit_writes_no_event_and_the_successor_publishes_once(stack, tmp_path):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    process = worker(tasks, evidence, task_id, 'commit', 'publication')
    try:
        reached(process)
    finally:
        stop(process)
    assert phases(tasks, task_id) == ONE_INPUT_PHASES[:6]
    assert tasks.status(task_id, HUMAN)['publication_ids'] == []
    completed = run(tasks, evidence, task_id)
    assert phases(tasks, task_id) == ONE_INPUT_PHASES[:6] + ['resumed', 'publication_committed', 'completed']
    assert completed['outcome'] == 'usable_update' and len(completed['publication_ids']) == 1
    assert sql(tasks, 'SELECT count(*) AS n FROM acquisition_task_publications WHERE task_id=%s', (task_id,))[0]['n'] == 1


def test_e39_partial_processing(stack, tmp_path):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path, inputs=2)
    (tmp_path / 'account-1.json').write_text('{"account": {"id": 17}}')
    run(tasks, evidence, task_id)
    with served_tasks(tasks) as client:
        status = client.get(f'/tasks/{task_id}')[1]['data']
        events = client.get(f'/tasks/{task_id}/events')[1]['data']['events']
    assert status['state'] == 'completed_partial'
    assert status['failure'] == {'phase': 'ingestion', 'code': 'normalization_failed'}
    assert status['historical_coverage']['quarantined_observations'] == 1 and status['historical_coverage']['remaining_inputs'] == 1
    assert [e['phase'] for e in events].count('publication_committed') == 1
    assert [(e['phase'], e['code']) for e in events if e['code']] == [('completed', 'normalization_failed')]


def test_e40_no_update(stack, tmp_path):
    tasks, campaign, evidence, first = campaign_task(stack, tmp_path)
    run(tasks, evidence, first)
    again = tasks.submit_campaign(campaign['campaign_id'], HUMAN, brief_id=campaign['brief_id'], purpose='again', request_id='again')['task_id']
    run(tasks, evidence, again)
    with served_tasks(tasks) as client:
        status = client.get(f'/tasks/{again}')[1]['data']
        events = client.get(f'/tasks/{again}/events')[1]['data']['events']
    assert status['state'] == 'completed_no_update' and status['publication_ids'] == []
    assert [e['phase'] for e in events] == ['accepted', 'collecting', 'evidence_committed', 'canonical_committed', 'publication_prepared',
                                           'completed']


def test_e42_meter_waiting_is_resumable_without_a_live_session_and_calls_no_provider(stack, tmp_path):
    from test_cost_admission import accounting, ceiling

    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    costs = accounting(tasks)
    costs.configure_route('fixture-json', 'fixture-oct', HUMAN, max_units='1')
    ceiling(costs, '0')
    wait = SimulatedWait('provider_pending')
    run(tasks, evidence, task_id, collector=wait)
    with served_tasks(tasks) as client:
        status = client.get(f'/tasks/{task_id}')[1]['data']
        events = client.get(f'/tasks/{task_id}/events')[1]['data']['events']
    assert status['state'] == 'waiting' and status['waiting'] == {'code': 'cost_allowance_exhausted', 'resumable': True, 'retry_not_before': None}
    assert [(e['phase'], e['code']) for e in events][-1] == ('waiting', 'cost_allowance_exhausted')
    assert (wait.starts, wait.resumes) == (0, 0)


def test_e43_an_unknown_external_response_stays_waiting_and_keeps_its_cost_commitment(stack, tmp_path):
    from smi_costs import UsageAccounting
    from test_cost_admission import accounting, ceiling

    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    costs = accounting(tasks)
    costs.configure_route('fixture-json', 'fixture-oct', HUMAN, max_units='1')
    ceiling(costs, '20')
    wait = SimulatedWait('provider_operation_ambiguous')
    run(tasks, evidence, task_id, collector=wait)

    def operations():
        listed = UsageAccounting(tasks.db).task_operations(task_id, HUMAN)['operations']
        return [(o['operation_id'], o['limits']['known_charge_bound'], o['limits']['billing_state']) for o in listed]

    before, rows = operations(), table_rows(tasks)
    assert before
    with served_tasks(tasks) as client:
        status = client.get(f'/tasks/{task_id}')[1]['data']
        assert client.get(f'/tasks/{task_id}/lineage?synthetic=true')[0] == 200
    assert status['waiting'] == {'code': 'provider_operation_ambiguous', 'resumable': False, 'retry_not_before': None}
    assert operations() == before and table_rows(tasks) == rows
    assert (wait.starts, wait.resumes) == (1, 0)


def test_e44_g1_tr2_coverage_shows_the_committed_publication(stack, tmp_path):
    """C10 (S13-G1, AC12): after G1 adoption TR2 `historical_coverage` is the owner value, with the committed members published."""
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)

    def interrupt(phase):
        if phase == 'completion':
            raise RuntimeError('fault before completion')

    with pytest.raises(RuntimeError):
        run(tasks, evidence, task_id, before_commit=interrupt)
    owner = tasks.read(task_id, HUMAN)['coverage']
    assert (owner['published_members'], owner['unpublished_members']) == (1, 0)
    with served_tasks(tasks) as client:
        recoverable = client.get(f'/tasks/{task_id}')[1]['data']
    assert recoverable['state'] == 'recoverable'
    coverage = recoverable['historical_coverage']
    assert (coverage['published_members'], coverage['unpublished_members']) == (owner['published_members'], owner['unpublished_members']) == (1, 0)
    run(tasks, evidence, task_id)
    with served_tasks(tasks) as client:
        completed = client.get(f'/tasks/{task_id}')[1]['data']
    assert completed['state'] == 'completed_usable'
    assert (completed['historical_coverage']['published_members'], completed['historical_coverage']['unpublished_members']) == (1, 0)
    assert recoverable['historical_coverage'] == completed['historical_coverage']
    assert recoverable['interpretation'] == completed['interpretation']


def test_c10_g1_tr2_interpretation_counts_the_committed_claims(stack, tmp_path):
    """C10: after G1 adoption TR2 `interpretation.published_claims` counts the claims of the committed publication."""
    from smi_tasks import OfflineTaskWorker
    from task_events_support import WORKER
    from test_automated_interpretation import CAPTION, Interrupted, pause_at
    from test_keyword_discovery import approved_task, discovery_setup, record

    tasks, evidence, _ = discovery_setup(stack, tmp_path, [record('post-1', caption=CAPTION)])
    task_id = approved_task(tasks)
    with pytest.raises(Interrupted):
        OfflineTaskWorker(tasks.db, evidence.root, on_progress=pause_at('publication_committed')).run_one(task_id, WORKER)
    claims = len(tasks.read_committed_publication(task_id, HUMAN)['interpretation_ids'])
    owner = tasks.read(task_id, HUMAN)['coverage']
    assert claims > 0 and (owner['published_members'], owner['unpublished_members']) == (1, 0)
    with served_tasks(tasks) as client:
        data = client.get(f'/tasks/{task_id}')[1]['data']
    assert data['state'] == 'recoverable'
    assert data['interpretation']['published_claims'] == claims
    assert (data['historical_coverage']['published_members'], data['historical_coverage']['unpublished_members']) == (1, 0)


def test_e44_g1_a_fault_before_completion_after_the_publication_commit_is_recoverable(stack, tmp_path):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)

    def interrupt(phase):
        if phase == 'completion':
            raise RuntimeError('fault before completion')

    with pytest.raises(RuntimeError):
        run(tasks, evidence, task_id, before_commit=interrupt)
    with served_tasks(tasks) as client:
        status = client.get(f'/tasks/{task_id}')[1]['data']
        events = client.get(f'/tasks/{task_id}/events')[1]['data']['events']
    assert status['state'] == 'recoverable' and len(status['publication_ids']) == 1
    assert [e['phase'] for e in events] == ONE_INPUT_PHASES[:-1]
    assert events[-1]['publication_id'] == status['publication_ids'][0]
    run(tasks, evidence, task_id)
    assert phases(tasks, task_id)[-3:] == ['publication_committed', 'resumed', 'completed']
