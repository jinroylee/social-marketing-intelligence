"""S09 acceptance A01, A03 and A04 through public reads (real PostgreSQL, simulated external I/O)."""

from datetime import datetime, timedelta, timezone
import threading
import time

from smi_runtime import LocalRuntime
from smi_tasks import AcquisitionTasks, OfflineTaskWorker, TaskAuthority
from smi_tasks.schedules import ScheduledDiscovery
from runtime_support import RUNTIME, Clock, Harness, set_progress, settings
from test_keyword_discovery import discovery_setup
from test_runtime_monitoring import Monitoring, _mkdir
from test_schedules import config as schedule_config
from test_tasks import HUMAN
from test_recent_monitoring import NOW, OPERATOR, READER

DUE = datetime(2026, 10, 4, 0, 0, tzinfo=timezone.utc)  # 09:00 Asia/Seoul


class Pilot:
    """A due keyword schedule (simulated route) and an active topic (simulated HTTP) for one runtime."""

    def __init__(self, stack, tmp_path, monkeypatch, *, schedule_clock=None):
        self.db = stack[0]
        tasks, self.evidence, _ = discovery_setup(stack, _mkdir(tmp_path / 'discovery'))
        self.schedule_clock = schedule_clock or Clock(DUE)
        self.tasks = AcquisitionTasks(self.db, route=tasks.route, authority=TaskAuthority(
            schedule_operators=frozenset({HUMAN.actor_id}), schedule_automations=frozenset({RUNTIME.actor_id}),
            runtime_automations=frozenset({RUNTIME.actor_id})))
        self.schedule = ScheduledDiscovery(self.tasks, clock=self.schedule_clock)
        self.schedule.migrate()
        self.schedule.configure(schedule_config(), HUMAN, expected_version=0)
        self.monitoring = Monitoring(stack, tmp_path, monkeypatch)
        self.runs = []

    def worker(self):
        pilot = self

        class Observed(OfflineTaskWorker):
            def run_one(self, task_id, actor):
                pilot.runs.append(task_id)
                return super().run_one(task_id, actor)
        return Observed(self.db, self.evidence.root)

    def runtime(self, runtime_settings=None, *, digest='digest-1', clock=None):
        rt = LocalRuntime(self.db, 'local', runtime_settings or settings(components=('schedule', 'tasks', 'polling', 'volume')),
                          interval_seconds=60, configuration_digest=digest, tasks=self.tasks, worker_factory=self.worker,
                          schedule=self.schedule, clock=clock or self.monitoring.clock, **self.monitoring.owners())
        rt.migrate()
        return rt


def test_r47_a01_only_the_runtime_completes_due_discovery_and_collects_a_window(stack, tmp_path, monkeypatch):
    pilot = Pilot(stack, tmp_path, monkeypatch)
    pilot.monitoring.reply(1)
    with pilot.runtime() as rt:
        for _ in range(3):
            rt.tick(RUNTIME)
            rt.wait()
        health = rt.health(READER)
    (occurrence,) = pilot.schedule.read(HUMAN)['occurrences']
    task = pilot.tasks.read(occurrence['task_id'], HUMAN)
    assert task['origin'] == 'schedule'
    assert (task['status'], task['outcome']) == ('completed', 'usable_update')
    assert task['execution']['owner'] == {'actor_id': 'local-runtime', 'kind': 'automation'}
    assert task['attempts'][0]['producer'] == {'actor_id': 'local-runtime', 'kind': 'automation'}
    assert pilot.runs == [occurrence['task_id']]
    (poll,) = pilot.monitoring.polling.read('cushion', READER)['occurrences']
    assert poll['state'] == 'collected' and poll['initiated_by'] == 'local-runtime'
    window = pilot.monitoring.recent.read_window(poll['window_id'], READER)
    assert len(window['observations']) == 1
    assert len(pilot.monitoring.sent) == 1
    (instance,) = health['instances']
    assert instance['state'] == 'running'
    assert {name: c['state'] for name, c in instance['components'].items()} == {
        'schedule': 'healthy', 'tasks': 'healthy', 'polling': 'healthy', 'volume': 'healthy', 'engagement': 'disabled',
        'notifications': 'disabled', 'maintenance': 'disabled'}


def test_r48_a03_a_slow_source_and_an_unknown_response_do_not_block_other_work(stack, tmp_path, monkeypatch):
    h = Harness(stack, tmp_path)
    slow, ambiguous, second = h.queue(3)
    set_progress(h.db, ambiguous, progress={'code': 'provider_operation_ambiguous', 'resumable': False})
    release = threading.Event()
    h.before_run = lambda task: release.wait(5) if task == slow else None
    monitoring = Monitoring(stack, tmp_path, monkeypatch)
    monitoring.reply(1)
    with h.runtime(settings(components=('tasks', 'polling'), max_concurrency=2, max_seconds=3), clock=monitoring.clock,
                   **monitoring.owners()) as rt:
        started = time.monotonic()
        result = rt.tick(RUNTIME)
        elapsed = time.monotonic() - started
        deadline = time.monotonic() + 30
        while h.tasks.read(second, HUMAN)['status'] != 'completed' and time.monotonic() < deadline:
            time.sleep(0.05)
        assert h.tasks.read(second, HUMAN)['status'] == 'completed'
        assert h.tasks.read(slow, HUMAN)['status'] != 'completed'
        with h.db.connect() as connection:
            assert connection.execute('SELECT last_tick_at FROM runtime_instances').fetchone()['last_tick_at'] is not None
        release.set()
        rt.wait()
        again = rt.tick(RUNTIME)
        rt.wait()
    assert elapsed < 3
    assert result['components']['polling']['attempted'] == 1
    assert result['components']['tasks']['attempted'] == 2
    assert ambiguous not in h.calls
    assert again['components']['tasks']['attempted'] == 0
    assert h.tasks.read(ambiguous, HUMAN)['status'] == 'waiting'
    assert h.tasks.read(slow, HUMAN)['status'] == 'completed'


def test_r49_a04_restart_pause_and_configuration_change_keep_original_scope_and_dispatch_nothing_new(stack, tmp_path, monkeypatch):
    pilot = Pilot(stack, tmp_path, monkeypatch)
    pilot.monitoring.reply(1)
    first_settings = settings(components=('schedule', 'polling'))
    with pilot.runtime(first_settings, digest='digest-1') as rt:
        rt.tick(RUNTIME)
    (occurrence,) = pilot.schedule.read(HUMAN)['occurrences']
    queued = pilot.tasks.read(occurrence['task_id'], HUMAN)
    assert queued['status'] == 'queued'
    # Pause: the topic is deactivated and the schedule is saved with zero keywords.
    pilot.monitoring.operator_poller.deactivate('cushion', OPERATOR)
    pilot.schedule.configure(schedule_config(keywords=[]), HUMAN, expected_version=1)
    pilot.schedule_clock.advance(86400)
    pilot.monitoring.clock.advance(3600)
    # A poll occurrence left dispatched by a lost process (another topic) must never be redispatched.
    pilot.monitoring.recent.configure('serum', {**__import__('test_recent_monitoring').SETTINGS, 'query': 'serum'}, OPERATOR,
                                      expected_version=0, request_id='topic-serum')
    end = (NOW + timedelta(hours=1)).isoformat()
    pilot.monitoring.operator_poller.activate('serum', OPERATOR, expected_topic_version=1, first_window_end=end, request_id='activate-serum')
    with pilot.db.connect() as connection:
        activation = connection.execute("SELECT * FROM monitoring_poll_activations WHERE topic_key='serum'").fetchone()
        connection.execute("INSERT INTO monitoring_poll_occurrences(id,activation_id,workspace_id,topic_key,window_end,topic_revision_id,state,"
                           "acquisition,initiated_by,actor_kind,recorded_at) VALUES (gen_random_uuid(),%s,'local','serum',%s,%s,'dispatched','{}',"
                           "'local-runtime','automation',now())", (activation['id'], end, activation['topic_revision_id']))
    sent = len(pilot.monitoring.sent)
    second_settings = settings(components=('schedule', 'tasks', 'polling'), max_tasks=1)
    with pilot.runtime(second_settings, digest='digest-2') as rt:
        for _ in range(2):
            rt.tick(RUNTIME)
            rt.wait()
    with pilot.db.connect() as connection:
        digests = [r['configuration_digest'] for r in connection.execute('SELECT configuration_digest FROM runtime_instances ORDER BY started_at').fetchall()]
    assert digests == ['digest-1', 'digest-2']
    completed = pilot.tasks.read(occurrence['task_id'], HUMAN)
    assert completed['status'] == 'completed'
    assert completed['scope'] == queued['scope']
    assert completed['scope']['schedule']['accounting_day'] == '2026-10-04'
    assert len(pilot.schedule.read(HUMAN)['occurrences']) == 1
    assert len(pilot.monitoring.polling.read('cushion', READER)['occurrences']) == 1
    (serum,) = pilot.monitoring.polling.read('serum', READER)['occurrences']
    assert (serum['state'], serum['reason']) == ('uncertain', 'live_x_response_unavailable')
    assert len(pilot.monitoring.sent) == sent


def test_r38_operator_run_x_due_keeps_its_worker_and_result(stack, tmp_path, monkeypatch):
    from smi_ingestion.evidence_sets import ActorContext
    from smi_monitoring.polling import RecentPolling
    from test_live_recent import enabled
    monitoring = Monitoring(stack, tmp_path, monkeypatch)
    monitoring.reply(1)
    existing = ActorContext('local', 'local-rule-preparation', 'automation')
    poller = RecentPolling(monitoring.recent, config=enabled(), workers=frozenset({existing.actor_id, RUNTIME.actor_id}))
    result = poller.run_due(existing)
    assert result['status'] == 'collected'
    assert poller.read('cushion', READER)['occurrences'][0]['initiated_by'] == 'local-rule-preparation'


def test_r15_a_day_without_any_runtime_is_not_replayed(stack, tmp_path, monkeypatch):
    pilot = Pilot(stack, tmp_path, monkeypatch, schedule_clock=Clock(DUE - timedelta(days=1)))
    calls = []
    original = pilot.schedule.tick

    def tick(actor):
        result = original(actor)
        calls.append(result)
        return result
    pilot.schedule.tick = tick
    with pilot.runtime(settings(components=('schedule',))) as rt:
        rt.tick(RUNTIME)
        pilot.schedule_clock.advance(2 * 86400)
        result = rt.tick(RUNTIME)
    days = sorted(o['accounting_day'] for o in pilot.schedule.read(HUMAN)['occurrences'])
    assert days == ['2026-10-03', '2026-10-05']
    assert calls[-1]['missed_days_not_replayed'] == 1
    assert result['components']['schedule']['attempted'] == 1
