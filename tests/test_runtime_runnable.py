"""S09 AC4: AcquisitionTasks.runnable eligibility, page and cursor rules (real PostgreSQL)."""

from datetime import timedelta

import pytest

from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_tasks import runnable as eligibility
from runtime_support import RUNTIME, START, Harness, nested, set_progress, set_submitted
from test_tasks import HUMAN


def _ids(result):
    return [(item['task_id'], item['disposition']) for item in result['tasks']]


def _hold(db, task_id):
    """Hold a task's execution session lock from another live session (as a running worker would)."""
    connection = db.connect()
    connection.commit()
    connection.autocommit = True
    connection.execute('SELECT pg_advisory_lock(hashtextextended(%s,0))', (f'acquisition-execution:local:{task_id}',))
    connection.execute("UPDATE acquisition_tasks SET status='collecting',execution_backend_pid=pg_backend_pid() WHERE id=%s", (task_id,))
    return connection


def test_r1_explicit_cursor_restricts_the_page_in_submission_order(stack, tmp_path):
    h = Harness(stack, tmp_path)
    ids = h.queue(5)
    first = h.runtime_tasks.runnable(RUNTIME, None, 2, now=START)
    assert _ids(first) == [(ids[0], 'start'), (ids[1], 'start')]
    second = h.runtime_tasks.runnable(RUNTIME, first['cursor'], 2, now=START)
    assert _ids(second) == [(ids[2], 'start'), (ids[3], 'start')]
    assert second['cursor'] is not None
    third = h.runtime_tasks.runnable(RUNTIME, second['cursor'], 2, now=START)
    assert _ids(third) == [(ids[4], 'start')]
    assert third['cursor'] is None
    assert set(first) == {'tasks', 'cursor', 'next_not_before'}


@pytest.mark.parametrize('limit', [0, 101, -1, '2', True, 2.0, None])
def test_r10_limit_outside_1_to_100_is_refused(stack, tmp_path, limit):
    h = Harness(stack, tmp_path)
    with pytest.raises(EvidenceError, match='invalid_runnable_limit'):
        h.runtime_tasks.runnable(RUNTIME, None, limit, now=START)


@pytest.mark.parametrize('cursor', ['', 'x', '2026-10-28T10:00:00+00:00|not-a-uuid', '2026-10-28T10:00:00|00000000-0000-0000-0000-000000000000', 5])
def test_r10_variant_malformed_cursor_is_refused(stack, tmp_path, cursor):
    h = Harness(stack, tmp_path)
    with pytest.raises(EvidenceError, match='invalid_runnable_cursor'):
        h.runtime_tasks.runnable(RUNTIME, cursor, 10, now=START)


@pytest.mark.parametrize('actor', [HUMAN, ActorContext('local', 'local-runtime', 'human'), ActorContext('local', 'local-other', 'automation')])
def test_runnable_requires_the_configured_runtime_automation(stack, tmp_path, actor):
    h = Harness(stack, tmp_path)
    h.queue(1)
    with pytest.raises(EvidenceError, match='runtime_actor_required'):
        h.runtime_tasks.runnable(actor, None, 10, now=START)


def test_r58_foreign_workspace_is_denied_before_authority_and_returns_nothing(stack, tmp_path):
    h = Harness(stack, tmp_path)
    h.queue(2)
    with pytest.raises(EvidenceError, match='workspace_access_denied'):
        h.runtime_tasks.runnable(ActorContext('B', 'local-runtime', 'automation'), None, 10, now=START)
    with pytest.raises(EvidenceError, match='workspace_access_denied'):
        h.runtime_tasks.runnable(ActorContext('B', 'someone', 'human'), None, 10, now=START)


def test_r14_future_not_before_is_reported_then_due(stack, tmp_path):
    h = Harness(stack, tmp_path)
    (task,) = h.queue(1)
    due = START + timedelta(seconds=300)
    set_progress(h.db, task, progress={'phase': 'waiting', 'code': 'provider_pending', 'resumable': True, 'retry_not_before': due.isoformat()})
    early = h.runtime_tasks.runnable(RUNTIME, None, 10, now=START)
    assert early['tasks'] == []
    assert early['next_not_before'] == due.isoformat()
    assert _ids(h.runtime_tasks.runnable(RUNTIME, None, 10, now=due)) == [(task, 'resume_wait')]
    late = h.runtime_tasks.runnable(RUNTIME, None, 10, now=due + timedelta(seconds=1))
    assert late['next_not_before'] is None


def test_waiting_without_not_before_and_with_a_retryable_reason_is_resume_wait(stack, tmp_path):
    h = Harness(stack, tmp_path)
    gate, cost = h.queue(2)
    set_progress(h.db, gate, progress={'phase': 'waiting', 'reason': 'live_discovery_disabled', 'resumable': True})
    set_progress(h.db, cost, progress={'phase': 'waiting', 'reason': 'cost_allowance_exhausted', 'resumable': True, 'operation_id': 'x'})
    assert _ids(h.runtime_tasks.runnable(RUNTIME, None, 10, now=START)) == [(gate, 'resume_wait'), (cost, 'resume_wait')]


TAMPERED_NOT_BEFORE = [
    '"9999-12-31T23:59:59-05:00"', '"0001-01-01T00:00:00+05:00"', '9' * 5000, '-' + '9' * 5000,
    '1' + '0' * 400, '-1' + '0' * 400, '1e400', 'true', '"2026-10-28T10:00:00"', '"yesterday"', '"' + 'x' * 100 + '"',
    nested(10000), '{"a": 1}', 'null',
]


@pytest.mark.parametrize('value', TAMPERED_NOT_BEFORE, ids=range(len(TAMPERED_NOT_BEFORE)))
def test_r24_tampered_retry_not_before_is_excluded_without_raising(stack, tmp_path, value):
    h = Harness(stack, tmp_path)
    tampered, control = h.queue(2)
    set_progress(h.db, tampered, raw='{"phase":"waiting","code":"provider_pending","resumable":true,"retry_not_before":' + value + '}')
    set_progress(h.db, control, progress={'phase': 'waiting', 'code': 'provider_pending', 'resumable': True,
                                          'retry_not_before': '2026-01-01T00:00:00+00:00'})
    result = h.runtime_tasks.runnable(RUNTIME, None, 10, now=START, diagnostics=True)
    assert _ids(result) == [(control, 'resume_wait')]
    assert result['next_not_before'] is None
    assert result['excluded'] == {'runtime_wait_unreadable': 1}


@pytest.mark.parametrize('digits', [4300, 4299])
def test_r24_control_integers_at_the_conversion_limit_are_excluded_as_unreadable(stack, tmp_path, digits):
    h = Harness(stack, tmp_path)
    (task,) = h.queue(1)
    for sign in ('', '-'):
        set_progress(h.db, task, raw='{"code":"provider_pending","resumable":true,"retry_not_before":' + sign + '9' * digits + '}')
        result = h.runtime_tasks.runnable(RUNTIME, None, 10, now=START, diagnostics=True)
        assert result['tasks'] == [] and result['excluded'] == {'runtime_wait_unreadable': 1}


@pytest.mark.parametrize('resumable', ['"true"', '1', 'null', None, 'false', '[true]'])
def test_r25_resumable_must_be_json_true(stack, tmp_path, resumable):
    h = Harness(stack, tmp_path)
    tampered, control = h.queue(2)
    body = '"code":"provider_pending"' + ('' if resumable is None else ',"resumable":' + resumable)
    set_progress(h.db, tampered, raw='{' + body + '}')
    set_progress(h.db, control, raw='{"code":"provider_pending","resumable":true}')
    assert _ids(h.runtime_tasks.runnable(RUNTIME, None, 10, now=START)) == [(control, 'resume_wait')]


@pytest.mark.parametrize('code', ['"provider_pending "', '"PROVIDER_PENDING"', '5', nested(5000, '"provider_pending"'),
                                  '"provider pending"', '"Provider_pending"', '""', '{"code": "provider_pending"}'])
def test_r26_near_miss_or_non_string_codes_are_unrecognized(stack, tmp_path, code):
    h = Harness(stack, tmp_path)
    (task,) = h.queue(1)
    set_progress(h.db, task, raw='{"resumable":true,"code":' + code + '}')
    result = h.runtime_tasks.runnable(RUNTIME, None, 10, now=START, diagnostics=True)
    assert result['tasks'] == []
    assert result['excluded'] == {'runtime_wait_unrecognized': 1}


def test_r27_ambiguous_operation_is_never_returned_even_when_marked_resumable(stack, tmp_path):
    h = Harness(stack, tmp_path)
    ambiguous, in_flight, pending = h.queue(3)
    set_progress(h.db, ambiguous, progress={'code': 'provider_operation_ambiguous', 'resumable': True})
    set_progress(h.db, in_flight, progress={'reason': 'cost_operation_in_flight_or_uncertain', 'resumable': True})
    set_progress(h.db, pending, progress={'code': 'provider_pending', 'resumable': True})
    result = h.runtime_tasks.runnable(RUNTIME, None, 10, now=START, diagnostics=True)
    assert _ids(result) == [(pending, 'resume_wait')]
    assert result['excluded'] == {}


def test_r28_large_backlog_returns_one_bounded_page_with_a_cursor(stack, tmp_path):
    h = Harness(stack, tmp_path)
    (template,) = h.queue(1)
    with h.db.connect() as connection:
        columns = [r['column_name'] for r in connection.execute(
            "SELECT column_name FROM information_schema.columns WHERE table_schema=current_schema() AND table_name='acquisition_tasks' ORDER BY ordinal_position").fetchall()]
        values = ['gen_random_uuid()' if c == 'id' else "request_id || '-' || n" if c == 'request_id' else
                  "submitted_at + n * interval '1 microsecond'" if c == 'submitted_at' else c for c in columns]
        connection.execute(f"INSERT INTO acquisition_tasks({','.join(columns)}) SELECT {','.join(values)} FROM acquisition_tasks, "
                           "generate_series(1, 9999) AS n WHERE id=%s", (template,))
    result = h.runtime_tasks.runnable(RUNTIME, None, 100, now=START)
    assert len(result['tasks']) == 100
    assert {item['disposition'] for item in result['tasks']} == {'start'}
    assert result['tasks'][0]['task_id'] == template
    assert result['cursor'] is not None
    following = h.runtime_tasks.runnable(RUNTIME, result['cursor'], 100, now=START)
    assert not {i['task_id'] for i in following['tasks']} & {i['task_id'] for i in result['tasks']}


def test_r52_terminal_tasks_are_never_returned(stack, tmp_path):
    h = Harness(stack, tmp_path)
    done, failed, open_ = h.queue(3)
    h.worker().run_one(done, RUNTIME)
    with h.db.connect() as connection:
        connection.execute("UPDATE acquisition_tasks SET status='failed',outcome='failure',failure_code='offline_input_unavailable' WHERE id=%s", (failed,))
    assert h.tasks.read(done, HUMAN)['outcome'] is not None
    assert _ids(h.runtime_tasks.runnable(RUNTIME, None, 10, now=START)) == [(open_, 'start')]


def test_r59_excluded_tasks_never_fill_the_page_and_stay_untouched(stack, tmp_path):
    h = Harness(stack, tmp_path)
    t1, t2, t3, t4 = h.queue(4)
    held = _hold(h.db, t1)
    try:
        set_progress(h.db, t2, progress={'code': 'provider_operation_ambiguous', 'resumable': False})
        tomorrow = START + timedelta(days=1)
        set_progress(h.db, t3, progress={'code': 'provider_pending', 'resumable': True, 'retry_not_before': tomorrow.isoformat()})
        with h.db.connect() as connection:
            before = {r['id']: (r['status'], r['progress']) for r in connection.execute(
                'SELECT id,status,progress FROM acquisition_tasks WHERE id = ANY(%s::uuid[])', ([t1, t2, t3],)).fetchall()}
        result = h.runtime_tasks.runnable(RUNTIME, None, 2, now=START)
        assert _ids(result) == [(t4, 'start')]
        assert result['next_not_before'] == tomorrow.isoformat()
        assert result['cursor'] is None
        rt = h.runtime(clock=lambda: START)
        with rt:
            for _ in range(3):
                rt.tick(RUNTIME)
                rt.wait()
        assert h.calls == [t4]
        assert h.tasks.read(t4, HUMAN)['outcome'] == 'usable_update'
        with h.db.connect() as connection:
            after = {r['id']: (r['status'], r['progress']) for r in connection.execute(
                'SELECT id,status,progress FROM acquisition_tasks WHERE id = ANY(%s::uuid[])', ([t1, t2, t3],)).fetchall()}
        assert after == before
    finally:
        held.close()


def test_r59_variant_recoverable_progress_without_a_live_session_is_resume(stack, tmp_path):
    h = Harness(stack, tmp_path)
    (task,) = h.queue(1)
    held = _hold(h.db, task)
    assert h.runtime_tasks.runnable(RUNTIME, None, 10, now=START)['tasks'] == []
    held.close()
    assert _ids(h.runtime_tasks.runnable(RUNTIME, None, 10, now=START)) == [(task, 'resume')]


def test_r60_equal_submission_times_are_ordered_by_id_and_returned_once(stack, tmp_path):
    h = Harness(stack, tmp_path)
    ids = h.queue(3)
    for task in ids:
        set_submitted(h.db, task, START)
    expected = sorted(ids)
    seen, cursor = [], None
    for _ in range(3):
        page = h.runtime_tasks.runnable(RUNTIME, cursor, 1, now=START)
        seen += [item['task_id'] for item in page['tasks']]
        cursor = page['cursor']
    assert seen == expected
    last = h.runtime_tasks.runnable(RUNTIME, cursor, 1, now=START)
    assert last == {'tasks': [], 'cursor': None, 'next_not_before': None}


@pytest.mark.parametrize('raw,reason', [
    ('[]', 'runtime_wait_unreadable'), ('null', 'runtime_wait_unreadable'), ('"waiting"', 'runtime_wait_unreadable'),
    ('{"resumable": true, "reason": ' + '9' * 5000 + '}', 'runtime_wait_unrecognized'),
    ('{"resumable": true, "code": "provider_pending", "reason": "live_discovery_disabled"}', 'runtime_wait_unrecognized'),
    ('{"resumable": true, "code": "provider_pending", "reason": 5}', 'runtime_wait_unrecognized'),
    ('{"resumable": true}', 'runtime_wait_unrecognized'),
])
def test_r67_malformed_progress_shape_is_excluded_and_the_queued_task_runs(stack, tmp_path, raw, reason):
    h = Harness(stack, tmp_path)
    tampered, queued = h.queue(2)
    set_progress(h.db, tampered, raw=raw)
    result = h.runtime_tasks.runnable(RUNTIME, None, 10, now=START, diagnostics=True)
    assert _ids(result) == [(queued, 'start')]
    assert result['excluded'] == {reason: 1}
    rt = h.runtime(clock=lambda: START)
    with rt:
        rt.tick(RUNTIME)
        rt.wait()
    assert h.calls == [queued]
    assert h.tasks.read(queued, HUMAN)['status'] == 'completed'


def test_runnable_reads_only_and_never_changes_recovery_counts(stack, tmp_path):
    h = Harness(stack, tmp_path)
    (task,) = h.queue(1)
    set_progress(h.db, task, progress={'reason': 'live_discovery_disabled', 'resumable': True})
    with h.db.connect() as connection:
        before = connection.execute('SELECT * FROM acquisition_tasks WHERE id=%s', (task,)).fetchone()
    for _ in range(5):
        h.runtime_tasks.runnable(RUNTIME, None, 10, now=START)
    with h.db.connect() as connection:
        assert connection.execute('SELECT * FROM acquisition_tasks WHERE id=%s', (task,)).fetchone() == before
        assert connection.execute('SELECT count(*) AS n FROM acquisition_attempts WHERE task_id=%s', (task,)).fetchone()['n'] == 0


def test_r35_retryable_set_is_built_from_owner_registries_and_keyword_adapter_output():
    from smi_costs import codes as cost_codes
    from smi_ingestion import codes as wait_codes
    from smi_ingestion.adapters.tiktok_keyword import LiveDiscoveryConfig
    assert wait_codes.PROVIDER_PENDING in eligibility.RETRYABLE_WAIT_CODES
    assert wait_codes.PROVIDER_OPERATION_AMBIGUOUS not in eligibility.RETRYABLE_WAIT_CODES
    assert cost_codes.REFUSAL_REASONS <= eligibility.RETRYABLE_WAIT_CODES
    assert not cost_codes.PAUSED_REASONS & eligibility.RETRYABLE_WAIT_CODES
    gates = {LiveDiscoveryConfig().unavailable_reason(), LiveDiscoveryConfig(True).unavailable_reason(),
             LiveDiscoveryConfig(True, True).unavailable_reason(), LiveDiscoveryConfig(True, True, True).unavailable_reason()}
    assert gates == {eligibility.LIVE_DISCOVERY_DISABLED, eligibility.LIVE_OPERATION_AUTHORIZATION_REQUIRED,
                     eligibility.LIVE_SOURCE_USE_AUTHORIZATION_REQUIRED, eligibility.LIVE_DISCOVERY_CREDENTIALS_REQUIRED}
    assert eligibility.RETRYABLE_WAIT_CODES == (frozenset({wait_codes.PROVIDER_PENDING}) | eligibility.KEYWORD_WAIT_CODES
                                                | cost_codes.REFUSAL_REASONS)
    source = (__import__('pathlib').Path(__file__).parents[1] / 'src/smi_ingestion/adapters/tiktok_keyword/__init__.py').read_text()
    worker = (__import__('pathlib').Path(__file__).parents[1] / 'src/smi_tasks/worker.py').read_text()
    for code in eligibility.KEYWORD_WAIT_CODES:
        assert f"'{code}'" in source or f"'{code}'" in worker, code
