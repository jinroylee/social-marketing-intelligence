"""S13 progress events: the writes in each owner transaction (AC1) and the owner event read (AC2)."""

from __future__ import annotations

import threading
from datetime import datetime

import psycopg
import pytest

from smi_ingestion.contracts import RunLimits
from smi_ingestion.evidence import EvidenceError
from smi_tasks import progress
from task_events_support import (HUMAN, ONE_INPUT_PHASES, ONE_INPUT_STATUSES, WORKER, SimulatedWait, all_events, campaign_task,
                                 phases, run, sql)

EVENT_KEYS = {'sequence', 'phase', 'status', 'outcome', 'attempt_id', 'attempt_number', 'execution_id', 'code', 'publication_id', 'recorded_at'}


def instant(text):
    return datetime.fromisoformat(text)


def add_events(tasks, task_id, count, *, prefix='filler'):
    """Append ``count`` events through the owner write (retention included), one transaction each 500 events."""
    for start in range(0, count, 500):
        with tasks.db.connect() as connection:
            for index in range(start, min(count, start + 500)):
                progress.record(connection, task_id, 'waiting', f'{prefix}:{index}')


def test_e09_one_input_run_writes_one_event_for_each_committed_entry(stack, tmp_path):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    queued = tasks.events(task_id, HUMAN)
    assert (queued['cursor'], queued['head'], queued['removed_through'], queued['reset']) == (1, 1, 0, None)
    [accepted] = queued['events']
    assert set(accepted) == EVENT_KEYS
    assert (accepted['phase'], accepted['status'], accepted['attempt_id'], accepted['execution_id'], accepted['code']) == (
        'accepted', 'queued', None, None, None)
    assert instant(accepted['recorded_at']) == instant(tasks.read(task_id, HUMAN)['submitted_at'])
    completed = run(tasks, evidence, task_id)
    events = all_events(tasks, task_id)
    attempt = completed['attempts'][0]
    assert [e['phase'] for e in events] == ONE_INPUT_PHASES
    assert [e['sequence'] for e in events] == list(range(1, 9))
    assert [e['status'] for e in events] == ONE_INPUT_STATUSES
    assert [e['outcome'] for e in events] == [None] * 7 + ['usable_update']
    assert [e['attempt_id'] for e in events] == [None] + [attempt['attempt_id']] * 7
    assert [e['attempt_number'] for e in events] == [None] + [1] * 7
    assert [e['code'] for e in events] == [None] * 8
    assert [e['publication_id'] for e in events] == [None] * 6 + completed['publication_ids'] + [None]
    executions = {e['execution_id'] for e in events[1:]}
    assert len(executions) == 1 and None not in executions
    times = [instant(e['recorded_at']) for e in events]
    assert times == sorted(times)
    # The order oracle: the stored phases equal the events of the attempt other than accepted, resumed and the publication commit.
    assert attempt['phases'] == [e['phase'] for e in events if e['phase'] not in {'accepted', 'resumed', 'publication_committed'}]


def test_e59_three_observations_follow_the_stored_phase_list_and_a_near_miss_control_fails(stack, tmp_path):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path, inputs=3)
    completed = run(tasks, evidence, task_id)
    events = all_events(tasks, task_id)
    stored = completed['attempts'][0]['phases']
    recorded = [e['phase'] for e in events if e['phase'] not in {'accepted', 'resumed', 'publication_committed'}]
    assert stored and recorded == stored
    assert recorded.count('evidence_committed') == 3 and recorded.count('canonical_committed') == 3
    assert [e['phase'] for e in events].count('accepted') == 1
    assert [e['phase'] for e in events].count('publication_committed') == 1
    near_miss = list(recorded)
    near_miss.remove('evidence_committed')
    assert near_miss != stored


def test_e09_discovery_skip_and_the_approved_assistant_origin(stack, tmp_path):
    from test_discovery_history import history_setup, run as history_run
    from test_keyword_discovery import approved_task

    tasks, evidence, _ = history_setup(stack, tmp_path)
    first, _ = history_run(tasks, evidence, approved_task(tasks))
    skipped, calls = history_run(tasks, evidence, approved_task(tasks, request_id='repeat'))
    assert calls == 0 and skipped['outcome'] == 'no_usable_update'
    events = all_events(tasks, skipped['task_id'])
    assert [(e['phase'], e['code']) for e in events] == [('accepted', None), ('collecting', None), ('completed', None)]
    assert skipped['attempts'][0]['phases'] == ['collecting', 'completed']
    # The approved assistant origin (submit_approved) writes accepted at sequence 1 with the submission time.
    for task_id in (first['task_id'], skipped['task_id']):
        accepted = all_events(tasks, task_id)[0]
        assert (accepted['sequence'], accepted['phase']) == (1, 'accepted')
        assert instant(accepted['recorded_at']) == instant(tasks.read(task_id, HUMAN)['submitted_at'])
    assert tasks.read(first['task_id'], HUMAN)['origin'] == 'assistant'


def test_e09_refusal_before_dispatch_writes_accepted_then_completed_with_its_code(stack, tmp_path, monkeypatch):
    from smi_ingestion.adapters import capabilities

    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    monkeypatch.setitem(capabilities.BASELINE_DIGESTS, 'fixture-json', '0' * 64)
    failed = run(tasks, evidence, task_id)
    assert failed['failure'] == {'phase': 'collection', 'code': 'source_capability_changed'}
    events = all_events(tasks, task_id)
    assert [(e['phase'], e['status'], e['outcome'], e['code'], e['attempt_id']) for e in events] == [
        ('accepted', 'queued', None, None, None), ('completed', 'failed', 'failure', 'source_capability_changed', None)]
    assert events[1]['execution_id'] is not None


def test_e09_schedule_and_campaign_discovery_admissions_write_accepted(stack, tmp_path):
    from test_keyword_discovery import record
    from test_schedule_allowance import allowance_setup

    owner, tasks, evidence, _ = allowance_setup(stack, tmp_path, [record('one')])
    occurrence = owner.tick(WORKER)['created_occurrences'][0]
    [accepted] = tasks.events(occurrence['task_id'], HUMAN)['events']
    assert (accepted['sequence'], accepted['phase'], accepted['status']) == (1, 'accepted', 'queued')
    assert instant(accepted['recorded_at']) == instant(tasks.read(occurrence['task_id'], HUMAN)['submitted_at'])
    assert tasks.read(occurrence['task_id'], HUMAN)['origin'] == 'schedule'


def test_e09_campaign_discovery_admission_writes_accepted(stack, tmp_path):
    from test_campaign_coverage import journey, recommend

    app, campaign, _ = journey(stack, tmp_path)
    recommend(app, campaign)
    [task] = app.tasks.list(HUMAN)
    [accepted] = app.tasks.events(task['task_id'], HUMAN)['events']
    assert (accepted['sequence'], accepted['phase']) == (1, 'accepted')
    assert instant(accepted['recorded_at']) == instant(task['submitted_at'])


def test_e09_an_admission_that_rolls_back_leaves_no_event(stack, tmp_path, monkeypatch):
    from smi_campaigns import CampaignStore

    tasks, campaign, evidence, _ = campaign_task(stack, tmp_path)

    def stale(*args, **kwargs):
        raise EvidenceError('campaign_brief_stale')

    monkeypatch.setattr(CampaignStore, 'require_current_brief', stale)
    with pytest.raises(EvidenceError):
        tasks.submit_campaign(campaign['campaign_id'], HUMAN, brief_id=campaign['brief_id'], purpose='x', request_id='rolled-back')
    assert sql(tasks, 'SELECT count(*) AS n FROM task_progress_events')[0]['n'] == 1


@pytest.mark.parametrize('point', ['attempt', 'checkpoint', 'publication'])
@pytest.mark.parametrize('fault', [psycopg.OperationalError, OSError, RuntimeError])
def test_e31_a_failed_transaction_leaves_no_event_and_the_successor_continues_the_sequence(stack, tmp_path, point, fault):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    fired = []

    def interrupt(phase):
        if phase == point and not fired:
            fired.append(phase)
            raise fault('controlled fault')

    with pytest.raises(fault):
        run(tasks, evidence, task_id, before_commit=interrupt)
    before = phases(tasks, task_id)
    assert before == {'attempt': ['accepted'], 'checkpoint': ['accepted', 'collecting'],
                      'publication': ONE_INPUT_PHASES[:6]}[point]
    completed = run(tasks, evidence, task_id)
    assert completed['outcome'] == 'usable_update'
    events = all_events(tasks, task_id)
    assert [e['sequence'] for e in events] == list(range(1, len(events) + 1))
    assert [e['phase'] for e in events][:len(before)] == before
    after = [e['phase'] for e in events][len(before):]
    assert after == {'attempt': ONE_INPUT_PHASES[1:],
                     # The checkpoint after the first run commit rolled back: that evidence entry is never written (S13-G6).
                     'checkpoint': ['resumed', 'canonical_committed', 'publication_prepared', 'interpretation_prepared',
                                    'publication_committed', 'completed'],
                     'publication': ['resumed', 'publication_committed', 'completed']}[point]
    assert [e['phase'] for e in events].count('publication_committed') == 1


def test_e68_resumed_and_publication_events_carry_the_status_of_their_transaction(stack, tmp_path):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)

    def interrupt(phase):
        if phase == 'completion':
            raise RuntimeError('after publication')

    with pytest.raises(RuntimeError):
        run(tasks, evidence, task_id, before_commit=interrupt)
    run(tasks, evidence, task_id)
    by_phase = {e['phase']: e for e in all_events(tasks, task_id)}
    assert by_phase['resumed']['status'] == 'publishing'
    assert by_phase['publication_committed']['status'] == 'publishing'
    assert by_phase['completed']['status'] == 'completed'


def test_e69_only_waiting_and_completed_events_carry_a_code(stack, tmp_path):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path, inputs=2)
    (tmp_path / 'account-1.json').write_text('{"account": {"id": 17}}')
    completed = run(tasks, evidence, task_id)
    assert completed['outcome'] == 'partial_update'
    events = all_events(tasks, task_id)
    coded = [(e['phase'], e['code']) for e in events if e['code'] is not None]
    assert coded == [('completed', completed['failure']['code'])]
    assert completed['failure']['code'] == 'normalization_failed'
    assert {e['phase'] for e in events} >= {'publication_prepared', 'interpretation_prepared', 'publication_committed'}


def test_e70_repeated_waits_are_separate_events_and_a_replayed_commit_writes_nothing(stack, tmp_path):
    from test_cost_admission import accounting, ceiling

    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    costs = accounting(tasks)
    costs.configure_route('fixture-json', 'fixture-oct', HUMAN, max_units='1')
    ceiling(costs, '0')
    assert run(tasks, evidence, task_id)['status'] == 'waiting'
    assert run(tasks, evidence, task_id)['status'] == 'waiting'
    events = all_events(tasks, task_id)
    assert [(e['phase'], e['code']) for e in events] == [
        ('accepted', None), ('collecting', None), ('waiting', 'cost_allowance_exhausted'), ('resumed', None),
        ('waiting', 'cost_allowance_exhausted')]
    keys = sql(tasks, "SELECT effect FROM task_progress_events WHERE task_id=%s AND phase='waiting' ORDER BY sequence", (task_id,))
    assert len({row['effect'] for row in keys}) == 2
    # A replay of a commit with an existing effect identity adds no row and raises nothing.
    effect = sql(tasks, "SELECT effect FROM task_progress_events WHERE task_id=%s AND sequence=3", (task_id,))[0]['effect']
    with tasks.db.connect() as connection:
        progress.record(connection, task_id, 'waiting', effect, code='cost_allowance_exhausted')
    assert len(all_events(tasks, task_id)) == 5


def test_r4_c8_e70_a_replayed_observation_commit_adds_no_evidence_event(stack, tmp_path):
    """R4-C8 (E70, S13-G5): a fault after the checkpoint that wrote evidence_committed for the first observation and before
    its canonical commit; the successor replays that observation and writes one evidence and one canonical event for it."""
    from smi_ingestion.evidence_sets import ActorContext

    class Interrupted(Exception):
        pass

    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    commits = []

    def fault(phase):
        commits.append(phase)
        if phase == 'canonical':
            raise Interrupted(phase)

    with pytest.raises(Interrupted):
        run(tasks, evidence, task_id, before_commit=fault)
    assert commits[-3:] == ['evidence', 'checkpoint', 'canonical'], commits
    assert [e['phase'] for e in all_events(tasks, task_id)] == ['accepted', 'collecting', 'evidence_committed']
    observations = sql(tasks, "SELECT effect FROM task_progress_events WHERE task_id=%s AND phase='evidence_committed'", (task_id,))
    assert len(observations) == 1
    observation_id = observations[0]['effect'].rsplit(':', 1)[1]
    completed = run(tasks, evidence, task_id, actor=ActorContext('local', 'successor', 'automation'))
    assert completed['outcome'] == 'usable_update'
    events = all_events(tasks, task_id)
    assert [e['sequence'] for e in events] == list(range(1, len(events) + 1))
    effects = sql(tasks, 'SELECT phase, effect FROM task_progress_events WHERE task_id=%s AND effect LIKE %s ORDER BY sequence',
                  (task_id, f'%:{observation_id}'))
    assert [row['phase'] for row in effects] == ['evidence_committed', 'canonical_committed']
    assert [e['phase'] for e in events].count('evidence_committed') == 1


def test_e32_migration_writes_one_snapshot_per_legacy_task_and_a_second_migration_writes_none(stack, tmp_path):
    from test_tasks import setup_task

    tasks, campaign, evidence, _ = setup_task(stack, tmp_path)
    tasks.submit_campaign(campaign['campaign_id'], HUMAN, brief_id=campaign['brief_id'], purpose='legacy queued', request_id='q')
    waiting_id = tasks.submit_campaign(campaign['campaign_id'], HUMAN, brief_id=campaign['brief_id'], purpose='legacy wait', request_id='w')['task_id']
    run(tasks, evidence, waiting_id, collector=SimulatedWait('provider_pending'))
    done_id = tasks.submit_campaign(campaign['campaign_id'], HUMAN, brief_id=campaign['brief_id'], purpose='legacy done', request_id='d')['task_id']
    run(tasks, evidence, done_id)
    with tasks.db.connect() as connection:
        connection.execute('DROP TABLE task_progress_events')
    tasks.migrate()
    tasks.migrate()
    rows = sql(tasks, 'SELECT t.status,t.outcome,e.sequence,e.phase,e.status AS event_status,e.outcome AS event_outcome,e.recorded_at,e.code '
                      'FROM acquisition_tasks t JOIN task_progress_events e ON e.task_id=t.id ORDER BY t.status')
    assert [(r['status'], r['sequence'], r['phase'], r['event_status'], r['event_outcome'], r['recorded_at'], r['code']) for r in rows] == [
        ('completed', 1, 'snapshot', 'completed', 'usable_update', None, None),
        ('queued', 1, 'snapshot', 'queued', None, None, None),
        ('waiting', 1, 'snapshot', 'waiting', None, None, None)]
    resumed = run(tasks, evidence, waiting_id, collector=SimulatedWait('provider_pending'))
    assert phases(tasks, waiting_id)[:2] == ['snapshot', 'resumed']
    assert all_events(tasks, waiting_id)[1]['sequence'] == 2
    assert resumed['status'] in {'waiting', 'completed'}
    new_id = tasks.submit_campaign(campaign['campaign_id'], HUMAN, brief_id=campaign['brief_id'], purpose='new', request_id='n')['task_id']
    assert phases(tasks, new_id) == ['accepted']


def test_e32_legacy_schema_upgrade_backfills_snapshots(stack, tmp_path):
    from test_tasks import setup_task

    tasks, campaign, evidence, _ = setup_task(stack, tmp_path, legacy_schema=True)
    # An unmigrated database still admits; the migration then backfills the snapshot.
    tasks.submit_campaign(campaign['campaign_id'], HUMAN, brief_id=campaign['brief_id'], purpose='legacy', request_id='legacy')
    with tasks.db.connect() as connection:
        before = connection.execute('SELECT count(*) AS n FROM acquisition_tasks').fetchone()['n']
    assert before > 0
    tasks.migrate()
    assert sql(tasks, "SELECT count(*) AS n FROM task_progress_events WHERE phase='snapshot' AND sequence=1")[0]['n'] == before


def test_e06_e07_e08_retention_keeps_the_newest_1000_events_and_reads_reset_from_the_oldest(stack, tmp_path):
    # OfflineRoute caps max_records at 100, so one run commits at most 205 events: collecting, 100 evidence and
    # 100 canonical commits, two preparations, publication and completion. 1,044 owner-written waits come first,
    # so the worker commits are the newest events and their transactions apply the retention.
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path, inputs=100, limits=RunLimits(100, 100, 100, 10_485_760))
    add_events(tasks, task_id, 1044)
    completed = run(tasks, evidence, task_id)
    assert completed['outcome'] == 'usable_update'
    assert phases(tasks, task_id)[-205:] == (['collecting'] + ['evidence_committed', 'canonical_committed'] * 100
                                             + ['publication_prepared', 'interpretation_prepared', 'publication_committed', 'completed'])
    first = tasks.events(task_id, HUMAN, after_sequence=0, limit=100)
    assert first['head'] == 1250
    assert (first['reset'], first['removed_through']) == ({'oldest_sequence': 251}, 250)
    assert [e['sequence'] for e in first['events']] == list(range(251, 351)) and first['cursor'] == 350
    second = tasks.events(task_id, HUMAN, after_sequence=350, limit=100)
    assert [e['sequence'] for e in second['events']] == list(range(351, 451))
    assert (second['reset'], second['removed_through'], second['cursor']) == (None, 250, 450)
    at_head = tasks.events(task_id, HUMAN, after_sequence=1250)
    assert (at_head['events'], at_head['cursor'], at_head['reset']) == ([], 1250, None)
    beyond = tasks.events(task_id, HUMAN, after_sequence=1251, limit=1)
    assert (beyond['reset'], [e['sequence'] for e in beyond['events']]) == ({'oldest_sequence': 251}, [251])
    edge = tasks.events(task_id, HUMAN, after_sequence=250, limit=1)
    assert (edge['reset'], [e['sequence'] for e in edge['events']], edge['removed_through']) == (None, [251], 250)
    below = tasks.events(task_id, HUMAN, after_sequence=249, limit=1)
    assert (below['reset'], below['removed_through']) == ({'oldest_sequence': 251}, 250)
    assert sql(tasks, 'SELECT count(*) AS n FROM task_progress_events WHERE task_id=%s', (task_id,))[0]['n'] == 1000


@pytest.mark.parametrize(('extra', 'removed', 'oldest'), [(998, 0, 1), (999, 0, 1), (1000, 1, 2)])
def test_e60_retention_boundary_at_999_1000_and_1001_events(stack, tmp_path, extra, removed, oldest):
    tasks, _, _, task_id = campaign_task(stack, tmp_path)
    add_events(tasks, task_id, extra)
    page = tasks.events(task_id, HUMAN, limit=1)
    assert page['head'] == extra + 1
    assert page['removed_through'] == removed
    assert [e['sequence'] for e in page['events']] == [oldest]
    assert sql(tasks, 'SELECT min(sequence) AS low, count(*) AS n FROM task_progress_events WHERE task_id=%s', (task_id,))[0] == {
        'low': oldest, 'n': min(extra + 1, 1000)}


def test_e22_one_million_tampered_events_read_bounded_and_the_next_commit_trims_them(stack, tmp_path):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    sql(tasks, "INSERT INTO task_progress_events(task_id,sequence,effect,phase,status) "
               "SELECT %s,n,'tamper:'||n,'waiting','queued' FROM generate_series(2,1000001) AS n", (task_id,))
    page = tasks.events(task_id, HUMAN)
    assert page['reset'] == {'oldest_sequence': 999_002} and len(page['events']) == 50
    assert page['removed_through'] == 999_001
    run(tasks, evidence, task_id)
    assert sql(tasks, 'SELECT count(*) AS n FROM task_progress_events WHERE task_id=%s', (task_id,))[0]['n'] == 1000


@pytest.mark.parametrize('after', [True, 1.0, '1', -1, 2**31, None])
def test_e15_owner_refuses_a_bad_cursor_before_sql(stack, tmp_path, after, monkeypatch):
    tasks, _, _, task_id = campaign_task(stack, tmp_path)
    monkeypatch.setattr(tasks.db, 'connect', lambda: pytest.fail('SQL before validation'))
    with pytest.raises(EvidenceError, match='invalid_task_event_cursor'):
        tasks.events(task_id, HUMAN, after_sequence=after)


@pytest.mark.parametrize('limit', [True, 0, 101, 1.0, '50'])
def test_e15_owner_refuses_a_bad_limit_before_sql(stack, tmp_path, limit, monkeypatch):
    tasks, _, _, task_id = campaign_task(stack, tmp_path)
    monkeypatch.setattr(tasks.db, 'connect', lambda: pytest.fail('SQL before validation'))
    with pytest.raises(EvidenceError, match='invalid_task_event_limit'):
        tasks.events(task_id, HUMAN, limit=limit)


@pytest.mark.parametrize('task_id', ['not-a-uuid', '{00000000-0000-0000-0000-000000000000}', '00000000000000000000000000000000'])
def test_ac2_a_task_id_that_is_not_canonical_is_not_found(stack, tmp_path, task_id):
    tasks, _, _, real = campaign_task(stack, tmp_path)
    with pytest.raises(EvidenceError, match='acquisition_task_not_found'):
        tasks.events(task_id, HUMAN)
    with pytest.raises(EvidenceError, match='acquisition_task_not_found'):
        tasks.events(real.upper(), HUMAN)


def test_ac2_another_workspace_cannot_read_the_events(stack, tmp_path):
    from smi_ingestion.evidence_sets import ActorContext
    from smi_tasks import AcquisitionTasks

    tasks, _, _, task_id = campaign_task(stack, tmp_path)
    other = AcquisitionTasks(tasks.db, 'other')
    with pytest.raises(EvidenceError, match='acquisition_task_not_found'):
        other.events(task_id, ActorContext('other', 'reader', 'human'))


def test_ac2_the_read_writes_no_row(stack, tmp_path):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    run(tasks, evidence, task_id)
    before = sql(tasks, 'SELECT * FROM task_progress_events ORDER BY task_id,sequence')
    for after in (0, 3, 8, 9):
        tasks.events(task_id, HUMAN, after_sequence=after, limit=2)
    assert sql(tasks, 'SELECT * FROM task_progress_events ORDER BY task_id,sequence') == before


def test_e63_head_oldest_and_events_come_from_one_snapshot(stack, tmp_path):
    tasks, _, _, task_id = campaign_task(stack, tmp_path)
    add_events(tasks, task_id, 999)
    stop, failures, reads = threading.Event(), [], [0]

    def writer():
        index = 0
        while not stop.is_set():
            with tasks.db.connect() as connection:
                progress.record(connection, task_id, 'waiting', f'race:{index}')
            index += 1

    thread = threading.Thread(target=writer)
    thread.start()
    try:
        for _ in range(300):
            page = tasks.events(task_id, HUMAN, after_sequence=0, limit=5)
            reads[0] += 1
            if page['reset'] is None and page['events'] and page['events'][0]['sequence'] > 1:
                failures.append(page)
            if page['reset'] is not None and page['events'][0]['sequence'] != page['reset']['oldest_sequence']:
                failures.append(page)
    finally:
        stop.set()
        thread.join()
    assert reads[0] == 300 and failures == []
