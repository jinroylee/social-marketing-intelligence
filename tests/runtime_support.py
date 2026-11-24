"""Shared S09 runtime fixtures: settings, controllable clocks and runtimes over real PostgreSQL.

Owners are the installed public ones; external I/O stays simulated (offline fixture
routes, monkeypatched HTTP). Nothing here provisions credentials or trust stores.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import threading

from psycopg.types.json import Jsonb

from smi_ingestion.evidence_sets import ActorContext
from smi_runtime import LocalRuntime, MaintenanceBounds, RuntimeSettings, TickBounds
from smi_tasks import AcquisitionTasks, OfflineTaskWorker, TaskAuthority
from test_tasks import HUMAN, setup_task, submit

RUNTIME = ActorContext('local', 'local-runtime', 'automation')
START = datetime(2026, 10, 28, 10, 0, tzinfo=timezone.utc)


def settings(*, components=('tasks',), max_tasks=3, max_polls=2, max_concurrency=2, max_seconds=30,
             max_backoff_seconds=600, maintenance=None, automation_id='local-runtime', restart_policy='on-failure'):
    if 'maintenance' in components and maintenance is None:
        maintenance = MaintenanceBounds(cadence_seconds=3600, max_items=10)
    return RuntimeSettings(automation_id, tuple(components), restart_policy, max_backoff_seconds,
                           TickBounds(max_tasks, max_polls, max_concurrency, max_seconds), maintenance)


def toml(**changes):
    """Return the contract's standard `[runtime]` document with explicit changes."""
    document = {'automation_id': 'local-runtime', 'components': ['schedule', 'tasks', 'polling', 'volume', 'maintenance'],
                'restart_policy': 'on-failure', 'max_backoff_seconds': 600,
                'tick': {'max_tasks': 3, 'max_polls': 2, 'max_concurrency': 2, 'max_seconds': 30},
                'maintenance': {'cadence_seconds': 3600, 'max_items': 10}}
    document.update(changes)
    return {key: value for key, value in document.items() if value is not None}


class Clock:
    """A trusted wall clock that tests move explicitly; thread-safe reads."""

    def __init__(self, at=START):
        self.at = at
        self._lock = threading.Lock()

    def __call__(self):
        with self._lock:
            return self.at

    def advance(self, seconds):
        with self._lock:
            self.at = self.at + timedelta(seconds=seconds)


class Monotonic:
    """A monotonic clock that only moves when a test or a hook moves it."""

    def __init__(self):
        self.value = 0.0

    def __call__(self):
        return self.value


def runtime_tasks(db, *, route=None, automation='local-runtime'):
    return AcquisitionTasks(db, route=route, authority=TaskAuthority(
        campaign_humans=frozenset({HUMAN.actor_id}), proposal_approvers=frozenset({HUMAN.actor_id}),
        schedule_automations=frozenset({automation}), runtime_automations=frozenset({automation})))


class Harness:
    """Campaign fixture tasks plus a runtime whose worker can be observed or slowed."""

    def __init__(self, stack, tmp_path):
        self.stack = stack
        self.db = stack[0]
        self.tasks, self.campaign, self.evidence, self.manifest = setup_task(stack, tmp_path)
        self.runtime_tasks = runtime_tasks(self.db, route=self.tasks.route)
        self.count = 0
        self.before_run = None
        self.calls = []
        self._lock = threading.Lock()

    def queue(self, n=1):
        ids = []
        for _ in range(n):
            self.count += 1
            ids.append(submit(self.tasks, self.campaign, request_id=f'task-{self.count}')['task_id'])
        return ids

    def worker(self):
        harness = self

        class Observed(OfflineTaskWorker):
            def run_one(self, task_id, actor):
                with harness._lock:
                    harness.calls.append(task_id)
                if harness.before_run:
                    harness.before_run(task_id)
                return super().run_one(task_id, actor)
        return Observed(self.db, self.evidence.root)

    def runtime(self, runtime_settings=None, *, clock=None, monotonic=None, interval_seconds=60, digest='digest-1', **owners):
        rt = LocalRuntime(self.db, 'local', runtime_settings or settings(), interval_seconds=interval_seconds,
                          configuration_digest=digest, tasks=self.runtime_tasks, worker_factory=self.worker,
                          clock=clock or Clock(), monotonic=monotonic, **owners)
        rt.migrate()
        return rt


def set_progress(db, task_id, *, status='waiting', progress=None, raw=None):
    """Store a task status and progress exactly as given (``raw`` is SQL JSON text)."""
    with db.connect() as connection:
        if raw is not None:
            connection.execute('UPDATE acquisition_tasks SET status=%s,progress=%s::jsonb WHERE id=%s', (status, raw, task_id))
        else:
            connection.execute('UPDATE acquisition_tasks SET status=%s,progress=%s WHERE id=%s',
                               (status, Jsonb(progress) if progress is not None else None, task_id))


def set_submitted(db, task_id, at):
    with db.connect() as connection:
        connection.execute('UPDATE acquisition_tasks SET submitted_at=%s WHERE id=%s', (at, task_id))


def nested(depth, leaf='1'):
    return '[' * depth + leaf + ']' * depth


class LiveHarness(Harness):
    """A live keyword route task: without live gates its worker waits on `live_discovery_disabled`."""

    def __init__(self, stack, tmp_path, *, live=None):
        from test_live_discovery import live_setup
        self.stack, self.db = stack, stack[0]
        self.tasks, self.evidence = live_setup(stack, tmp_path)
        self.runtime_tasks = AcquisitionTasks(self.db, route=self.tasks.route, live_discovery_enabled=True, authority=TaskAuthority(
            campaign_humans=frozenset({HUMAN.actor_id}), proposal_approvers=frozenset({HUMAN.actor_id}),
            runtime_automations=frozenset({'local-runtime'})))
        self.live = live
        self.count = 0
        self.before_run = None
        self.before_commit = None
        self.calls = []
        self._lock = threading.Lock()

    def queue(self, n=1):
        from test_keyword_discovery import approved_task
        ids = []
        for _ in range(n):
            self.count += 1
            ids.append(approved_task(self.tasks, request_id=f'live-{self.count}'))
        return ids

    def worker(self):
        harness = self
        from smi_tasks import LiveDiscoveryConfig

        class Observed(OfflineTaskWorker):
            def run_one(self, task_id, actor):
                with harness._lock:
                    harness.calls.append(task_id)
                if harness.before_run:
                    harness.before_run(task_id)
                return super().run_one(task_id, actor)
        return Observed(self.db, self.evidence.root, live_discovery=self.live or LiveDiscoveryConfig(),
                        before_commit=self.before_commit)


class Spy:
    """A component owner stub that records calls and returns or raises scripted values."""

    def __init__(self, **methods):
        self.calls = []
        self._methods = methods

    def __getattr__(self, name):
        if name.startswith('_') or name not in self._methods:
            raise AttributeError(name)

        def call(*args, **kwargs):
            self.calls.append(name)
            value = self._methods[name]
            if isinstance(value, BaseException):
                raise value
            return value(*args, **kwargs) if callable(value) else value
        return call
