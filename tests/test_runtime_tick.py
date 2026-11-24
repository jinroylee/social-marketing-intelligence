"""S09 AC5–AC7: tick order, counts, budgets, fairness, component states and backoff."""

from datetime import timedelta
import threading
import time

import psycopg
import pytest

from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_runtime import TickBounds, codes
from runtime_support import RUNTIME, START, Clock, Harness, LiveHarness, Monotonic, Spy, set_progress, settings
from test_tasks import HUMAN

COUNT_KEYS = {'attempted', 'busy', 'waiting', 'failed', 'next_due', 'components'}
COMPONENT_KEYS = {'state', 'attempted', 'busy', 'waiting', 'failed', 'reason', 'next_due'}


def _polling(**overrides):
    return Spy(run_due=overrides.pop('run_due', {'status': 'not_due'}), next_due=overrides.pop('next_due', None),
               collected_windows=overrides.pop('collected_windows', {'windows': [], 'next': None}), **overrides)


def _schedule(created=0, **document):
    return Spy(tick=lambda actor: {'created_occurrences': [{}] * created, 'missed_days_not_replayed': 0,
                                   'schedule': {'document': document.get('document'), 'accounting_timezone': document.get('zone')}})


def test_tick_returns_exactly_the_contract_keys_and_sums(stack, tmp_path):
    h = Harness(stack, tmp_path)
    h.queue(2)
    with h.runtime() as rt:
        result = rt.tick(RUNTIME)
        rt.wait()
    assert set(result) == COUNT_KEYS
    assert set(result['components']) == {'tasks'}
    assert set(result['components']['tasks']) == COMPONENT_KEYS
    assert result['attempted'] == result['components']['tasks']['attempted'] == 2
    assert result['next_due'] == (START + timedelta(seconds=60)).isoformat()


def test_r2_only_configured_components_are_called(stack, tmp_path):
    h = Harness(stack, tmp_path)
    h.queue(1)
    schedule, polling = _schedule(), _polling()
    with h.runtime(settings(components=('tasks',)), schedule=schedule, polling=polling) as rt:
        result = rt.tick(RUNTIME)
        rt.wait()
    assert schedule.calls == [] and polling.calls == []
    assert set(result['components']) == {'tasks'}


def test_component_order_is_schedule_tasks_polling_volume(stack, tmp_path):
    h = Harness(stack, tmp_path)
    order = []
    schedule = Spy(tick=lambda actor: order.append('schedule') or {'created_occurrences': [], 'schedule': {}})
    polling = Spy(run_due=lambda actor: order.append('polling') or {'status': 'not_due'}, next_due=None,
                  collected_windows=lambda actor, **kwargs: order.append('volume') or {'windows': [], 'next': None})
    h.runtime_tasks.runnable = lambda *a, **k: order.append('tasks') or {'tasks': [], 'cursor': None, 'next_not_before': None, 'excluded': {}}
    alerts = Spy(requested=frozenset(), method_version='distinct-post-volume-v1')
    with h.runtime(settings(components=('volume', 'polling', 'tasks', 'schedule')), schedule=schedule, polling=polling,
                   alerts=alerts, recent=Spy()) as rt:
        rt.tick(RUNTIME)
    assert order == ['schedule', 'tasks', 'polling', 'volume']


def test_r3_max_tasks_caps_each_tick_in_submission_order(stack, tmp_path):
    h = Harness(stack, tmp_path)
    ids = h.queue(5)
    with h.runtime(settings(max_tasks=3, max_concurrency=3)) as rt:
        first = rt.tick(RUNTIME)
        rt.wait()
        assert first['components']['tasks']['attempted'] == 3
        assert sorted(h.calls) == sorted(ids[:3])
        second = rt.tick(RUNTIME)
        rt.wait()
    assert second['components']['tasks']['attempted'] == 2
    assert sorted(h.calls[3:]) == sorted(ids[3:])


def test_r4_concurrency_is_bounded_and_a_freed_slot_starts_the_next_task_in_the_same_tick(stack, tmp_path):
    h = Harness(stack, tmp_path)
    ids = h.queue(3)
    gates = {task: threading.Event() for task in ids}
    active, peak, lock = [0], [0], threading.Lock()

    def hold(task):
        with lock:
            active[0] += 1
            peak[0] = max(peak[0], active[0])
        gates[task].wait(10)
        with lock:
            active[0] -= 1
    h.before_run = hold
    with h.runtime(settings(max_tasks=3, max_concurrency=2, max_seconds=30)) as rt:
        holder = {}
        ticking = threading.Thread(target=lambda: holder.setdefault('result', rt.tick(RUNTIME)))
        ticking.start()
        deadline = time.monotonic() + 10
        while len(h.calls) < 2 and time.monotonic() < deadline:
            time.sleep(0.01)
        assert sorted(h.calls) == sorted(ids[:2])
        time.sleep(0.2)
        assert len(h.calls) == 2
        gates[ids[0]].set()
        ticking.join(10)
        assert holder['result']['components']['tasks']['attempted'] == 3
        for gate in gates.values():
            gate.set()
        rt.wait()
    assert peak[0] == 2
    assert h.calls[2] == ids[2]


def test_r6_metamorphic_adding_a_component_never_changes_the_other_counts(stack, tmp_path):
    h = Harness(stack, tmp_path)
    results = []
    for components in (('tasks',), ('tasks', 'volume')):
        h.queue(2)
        owners = {'polling': _polling(), 'alerts': Spy(requested=frozenset(), method_version='v'), 'recent': Spy()}
        with h.runtime(settings(components=components), **owners) as rt:
            results.append(rt.tick(RUNTIME)['components']['tasks'])
            rt.wait()
    assert results[0] == results[1]
    assert results[0]['attempted'] == 2


def test_r7_an_ambiguous_task_never_changes_the_other_task_counts(stack, tmp_path):
    h = Harness(stack, tmp_path)
    ambiguous, *others = h.queue(3)
    set_progress(h.db, ambiguous, progress={'code': 'provider_operation_ambiguous', 'resumable': False})
    with h.runtime() as rt:
        result = rt.tick(RUNTIME)
        rt.wait()
    assert result['components']['tasks']['attempted'] == 2
    assert ambiguous not in h.calls and sorted(h.calls) == sorted(others)


def test_r9_no_run_one_or_run_due_starts_after_the_time_budget(stack, tmp_path):
    h = Harness(stack, tmp_path)
    ids = h.queue(3)
    mono = Monotonic()
    release, started = threading.Event(), threading.Event()

    def slow(task):
        if task == ids[0]:
            mono.value += 2
            started.set()
            release.wait(10)
    h.before_run = slow
    polling = _polling(run_due={'status': 'collected', 'window_id': 'w'})
    with h.runtime(settings(components=('tasks', 'polling'), max_seconds=1, max_concurrency=1, max_polls=2), monotonic=mono,
                   polling=polling) as rt:
        original = rt._pool.submit

        def submit(fn, *args):
            future = original(fn, *args)
            started.wait(10)
            return future
        rt._pool.submit = submit
        first = rt.tick(RUNTIME)
        assert first['components']['tasks']['attempted'] == 1
        assert polling.calls.count('run_due') == 0
        second = rt.tick(RUNTIME)
        assert second['components']['tasks']['busy'] == 1
        assert polling.calls.count('run_due') == 2
        release.set()
        rt.wait()
    assert h.calls[0] == ids[0]


def test_r42_gate_waiting_task_is_resumed_under_capped_backoff_and_restart_resets_it(stack, tmp_path, monkeypatch):
    h = LiveHarness(stack, tmp_path)
    (task,) = h.queue(1)
    requests = []
    from urllib.request import OpenerDirector

    def no_http(*args, **kwargs):
        requests.append(args)
        raise AssertionError('no HTTP while the gate is closed')
    monkeypatch.setattr(OpenerDirector, 'open', no_http)
    assert h.worker().run_one(task, RUNTIME)['progress']['reason'] == 'live_discovery_disabled'
    h.calls.clear()
    clock = Clock()
    resumed = []
    with h.runtime(settings(max_backoff_seconds=600), clock=clock) as rt:
        for tick in range(10):
            before = len(h.calls)
            rt.tick(RUNTIME)
            rt.wait()
            if len(h.calls) > before:
                resumed.append(tick)
            clock.advance(60)
    assert resumed == [0, 1, 3, 7]
    view = h.tasks.read(task, HUMAN)
    assert view['progress']['reason'] == 'live_discovery_disabled'
    assert view['attempts'][0]['recovery_count'] == 4
    assert requests == []
    clock.at = START + timedelta(seconds=480)
    with h.runtime(settings(max_backoff_seconds=600), clock=clock) as restarted:
        restarted.tick(RUNTIME)
        restarted.wait()
    assert len(h.calls) == 5
    assert requests == []


def test_r42_variant_backoff_is_capped_at_max_backoff_seconds(stack, tmp_path):
    h = LiveHarness(stack, tmp_path)
    h.queue(1)
    clock = Clock()
    times = []
    with h.runtime(settings(max_backoff_seconds=120), clock=clock) as rt:
        for tick in range(12):
            before = len(h.calls)
            rt.tick(RUNTIME)
            rt.wait()
            if len(h.calls) > before:
                times.append(tick * 60)
            clock.advance(60)
    assert times == [0, 60, 180, 300, 420, 540, 660]


def test_r53_local_failures_set_failing_with_capped_exponential_component_backoff(stack, tmp_path):
    h = Harness(stack, tmp_path)
    h.queue(3)
    clock = Clock()
    polling = _polling(run_due=psycopg.OperationalError('database unavailable'))
    calls, states = [], []
    with h.runtime(settings(components=('tasks', 'polling'), max_tasks=1), clock=clock, polling=polling) as rt:
        for second in range(0, 480, 60):
            before = polling.calls.count('run_due')
            result = rt.tick(RUNTIME)
            rt.wait()
            if polling.calls.count('run_due') > before:
                calls.append(second)
            states.append((result['components']['polling']['state'], result['components']['tasks']['attempted']))
            clock.advance(60)
    assert calls == [0, 60, 180, 420]
    assert {state for state, _ in states} == {'failing'}
    assert [attempted for _, attempted in states][:3] == [1, 1, 1]
    assert result['components']['polling']['reason'] == 'runtime_component_failed'


def test_r53_variant_oserror_also_fails_locally_and_recovery_clears_backoff(stack, tmp_path):
    h = Harness(stack, tmp_path)
    clock = Clock()
    outcomes = iter([OSError('disk'), {'status': 'not_due'}])

    def run_due(actor):
        value = next(outcomes)
        if isinstance(value, BaseException):
            raise value
        return value
    polling = _polling(run_due=run_due)
    with h.runtime(settings(components=('polling',)), clock=clock, polling=polling) as rt:
        assert rt.tick(RUNTIME)['components']['polling']['state'] == 'failing'
        clock.advance(60)
        assert rt.tick(RUNTIME)['components']['polling']['state'] == 'healthy'


def test_r54_owner_refusal_blocks_the_component_for_this_instance(stack, tmp_path):
    h = Harness(stack, tmp_path)
    h.queue(2)
    polling = _polling(run_due=EvidenceError('monitoring_poll_worker_required'))
    clock = Clock()
    with h.runtime(settings(components=('tasks', 'polling'), max_tasks=1), clock=clock, polling=polling) as rt:
        first = rt.tick(RUNTIME)
        rt.wait()
        clock.advance(3600)
        second = rt.tick(RUNTIME)
        rt.wait()
        health = rt.health(RUNTIME)
    assert polling.calls.count('run_due') == 1
    for result in (first, second):
        assert result['components']['polling']['state'] == 'blocked'
        assert result['components']['polling']['reason'] == 'monitoring_poll_worker_required'
        assert result['components']['tasks']['attempted'] == 1
    component = health['instances'][0]['components']['polling']
    assert (component['state'], component['reason']) == ('blocked', 'monitoring_poll_worker_required')


def test_r56_tick_requires_the_runtime_automation_and_health_accepts_a_workspace_human(stack, tmp_path):
    h = Harness(stack, tmp_path)
    with h.runtime() as rt:
        for actor in (HUMAN, ActorContext('local', 'local-runtime', 'human'), ActorContext('local', 'other', 'automation')):
            with pytest.raises(EvidenceError, match='runtime_actor_required'):
                rt.tick(actor)
        assert rt.health(HUMAN)['instances'][0]['state'] == 'running'


def test_r58_tick_and_health_deny_a_foreign_workspace_before_any_work(stack, tmp_path):
    h = Harness(stack, tmp_path)
    h.queue(1)
    with h.runtime() as rt:
        for call in (rt.tick, rt.health):
            with pytest.raises(EvidenceError, match='workspace_access_denied'):
                call(ActorContext('B', 'local-runtime', 'automation'))
    assert h.calls == []


def test_tick_before_start_is_refused(stack, tmp_path):
    h = Harness(stack, tmp_path)
    rt = h.runtime()
    with pytest.raises(EvidenceError, match='runtime_instance_not_started'):
        rt.tick(RUNTIME)


@pytest.mark.parametrize('bounds', [dict(max_tasks=0), dict(max_tasks=101), dict(max_polls=51), dict(max_concurrency=9),
                                    dict(max_seconds=0), dict(max_seconds=3601), dict(max_tasks=True), dict(max_tasks=1.0)])
def test_r8_variant_tick_bounds_outside_their_ranges_are_refused(bounds):
    values = {'max_tasks': 1, 'max_polls': 1, 'max_concurrency': 1, 'max_seconds': 1, **bounds}
    with pytest.raises(EvidenceError, match='invalid_tick_bounds'):
        TickBounds(**values)


def test_r61_a_slow_poll_never_suppresses_task_submission(stack, tmp_path):
    h = Harness(stack, tmp_path)
    (task,) = h.queue(1)
    mono = Monotonic()

    def slow_poll(actor):
        mono.value += 5
        return {'status': 'waiting', 'reason': 'live_x_source_cooldown'}
    polling = _polling(run_due=slow_poll)
    heartbeats = []
    with h.runtime(settings(components=('tasks', 'polling'), max_seconds=1, max_polls=1), monotonic=mono, polling=polling) as rt:
        for _ in range(3):
            rt.tick(RUNTIME)
            rt.wait()
            with h.db.connect() as connection:
                heartbeats.append(connection.execute('SELECT last_tick_at FROM runtime_instances WHERE id=%s', (rt.instance_id,)).fetchone()['last_tick_at'])
    assert h.calls == [task]
    assert h.tasks.read(task, HUMAN)['status'] == 'completed'
    assert polling.calls.count('run_due') == 3
    assert all(heartbeats)


def test_r24_tick_reports_unreadable_waits_as_the_tasks_reason(stack, tmp_path):
    h = Harness(stack, tmp_path)
    (task,) = h.queue(1)
    set_progress(h.db, task, raw='{"code":"provider_pending","resumable":true,"retry_not_before":1e400}')
    with h.runtime() as rt:
        result = rt.tick(RUNTIME)
    assert result['components']['tasks']['reason'] == 'runtime_wait_unreadable'
    assert h.calls == []


def test_component_state_precedence_busy_and_waiting(stack, tmp_path):
    h = Harness(stack, tmp_path)
    busy = _polling(run_due={'status': 'busy'})
    with h.runtime(settings(components=('polling',)), polling=busy) as rt:
        component = rt.tick(RUNTIME)['components']['polling']
    assert (component['state'], component['busy'], component['reason']) == ('busy', 1, None)
    waiting = _polling(run_due={'status': 'waiting', 'reason': 'live_x_disabled'})
    with h.runtime(settings(components=('polling',), max_polls=1), polling=waiting) as rt:
        component = rt.tick(RUNTIME)['components']['polling']
    assert (component['state'], component['waiting'], component['reason']) == ('waiting', 1, 'live_x_disabled')


@pytest.mark.parametrize('status,key', [('collected', 'attempted'), ('duplicate', 'attempted'), ('busy', 'busy'),
                                        ('waiting', 'waiting'), ('uncertain', 'waiting'), ('discarded', 'waiting'),
                                        ('ownership_lost', 'failed')])
def test_polling_results_are_counted_by_status(stack, tmp_path, status, key):
    h = Harness(stack, tmp_path)
    results = iter([{'status': status, 'reason': 'live_x_disabled', 'window_id': 'w'}, {'status': 'not_due'}])
    polling = _polling(run_due=lambda actor: next(results))
    with h.runtime(settings(components=('polling',), max_polls=2), polling=polling) as rt:
        component = rt.tick(RUNTIME)['components']['polling']
    assert component[key] == 1
    assert sum(component[k] for k in ('attempted', 'busy', 'waiting', 'failed')) == 1


def test_schedule_counts_created_occurrences_and_reports_the_next_daily_instant(stack, tmp_path):
    h = Harness(stack, tmp_path)
    schedule = _schedule(created=2, document={'daily_at': '09:00'}, zone='Asia/Seoul')
    with h.runtime(settings(components=('schedule',)), schedule=schedule) as rt:
        component = rt.tick(RUNTIME)['components']['schedule']
    assert (component['state'], component['attempted'], component['busy'], component['waiting'], component['failed']) == ('healthy', 2, 0, 0, 0)
    # 10:00 UTC is 19:00 in Seoul; the next 09:00 Seoul is 00:00 UTC on the next day.
    assert component['next_due'] == '2026-10-29T00:00:00+00:00'


@pytest.mark.parametrize('error', [RuntimeError('simulated worker defect'), OSError('simulated local file error')], ids=['RuntimeError', 'OSError'])
def test_g1_ac5_a_run_one_exception_fails_only_that_item(stack, tmp_path, error):
    h = Harness(stack, tmp_path)
    broken, healthy = h.queue(2)

    def fail(task):
        if task == broken:
            raise error
    h.before_run = fail
    with h.runtime(settings(max_tasks=2, max_concurrency=1)) as rt:
        # With one slot, the tick waits for the failed item to free it, so this tick counts the failure.
        result = rt.tick(RUNTIME)
        rt.wait()
    tasks = result['components']['tasks']
    assert (tasks['state'], tasks['failed'], tasks['reason']) == ('healthy', 1, 'runtime_item_failed')
    assert h.tasks.read(healthy, HUMAN)['status'] == 'completed'
    assert result['components']['tasks']['state'] != 'failing'
    assert 'runtime_item_failed' in codes.RUNTIME_CODES


def test_ac6_an_explicit_lower_tick_concurrency_bound_is_honoured(stack, tmp_path):
    h = Harness(stack, tmp_path)
    ids = h.queue(2)
    gates = {task: threading.Event() for task in ids}
    active, peak, lock = [0], [0], threading.Lock()

    def hold(task):
        with lock:
            active[0] += 1
            peak[0] = max(peak[0], active[0])
        gates[task].wait(10)
        with lock:
            active[0] -= 1
    h.before_run = hold
    with h.runtime(settings(max_tasks=3, max_concurrency=2)) as rt:
        holder = {}
        ticking = threading.Thread(target=lambda: holder.setdefault('result', rt.tick(RUNTIME, TickBounds(3, 2, 1, 30))))
        ticking.start()
        deadline = time.monotonic() + 10
        while not h.calls and time.monotonic() < deadline:
            time.sleep(0.01)
        time.sleep(0.3)
        assert len(h.calls) == 1
        gates[h.calls[0]].set()
        deadline = time.monotonic() + 10
        while len(h.calls) < 2 and time.monotonic() < deadline:
            time.sleep(0.01)
        for gate in gates.values():
            gate.set()
        ticking.join(10)
        rt.wait()
    assert peak[0] == 1
    assert holder['result']['components']['tasks']['attempted'] == 2


@pytest.mark.parametrize('concurrency', [3, 8])
def test_ac6_a_tick_concurrency_bound_above_the_pool_is_refused_before_any_work(stack, tmp_path, concurrency):
    h = Harness(stack, tmp_path)
    h.queue(1)
    polling = _polling()
    with h.runtime(settings(components=('tasks', 'polling'), max_concurrency=2), polling=polling) as rt:
        with pytest.raises(EvidenceError, match='invalid_tick_bounds'):
            rt.tick(RUNTIME, TickBounds(3, 2, concurrency, 30))
        with h.db.connect() as connection:
            assert connection.execute('SELECT last_tick_at FROM runtime_instances').fetchone()['last_tick_at'] is None
    assert h.calls == [] and polling.calls == []


def test_r1_c3_class_tasks_behind_more_than_fifty_pages_of_backoff_are_still_started(stack, tmp_path):
    import uuid
    h = Harness(stack, tmp_path)
    ids = [str(uuid.UUID(int=n + 1)) for n in range(5101)]
    pages = [ids[i:i + 100] for i in range(0, len(ids), 100)]

    def runnable(actor, cursor, limit, **kwargs):
        index = int(cursor or 0)
        return {'tasks': [{'task_id': t, 'disposition': 'resume_wait'} for t in pages[index]],
                'cursor': str(index + 1) if index + 1 < len(pages) else None, 'next_not_before': None, 'excluded': {}}
    h.runtime_tasks.runnable = runnable
    h.before_run = lambda task: None
    with h.runtime(settings(max_tasks=1, max_concurrency=1)) as rt:
        later = START + timedelta(days=1)
        rt._task_backoff.update({task: ('live_discovery_disabled', 1, later) for task in ids[:5100]})
        rt.tick(RUNTIME)
        rt.wait()
    assert h.calls == [ids[5100]]
