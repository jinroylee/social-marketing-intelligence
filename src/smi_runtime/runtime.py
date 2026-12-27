"""Bounded local runtime: one process, one main loop and a bounded task thread pool.

``LocalRuntime`` composes public owners only: the schedule tick, task eligibility
and the worker's ``run_one``, recent polling, volume detection, engagement assessment and the existing
expire/reconcile/reconcile-knowledge operations, the latter for datasets and for task-built runs. Owners keep their locks and SQL;
the runtime records only source-free heartbeats, component states and maintenance
counts. Each tick runs the enabled components in a fixed order and starts nothing
new after its monotonic time budget.
"""

from collections.abc import Callable
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from datetime import datetime, timedelta, timezone
import threading
import time
import uuid
from zoneinfo import ZoneInfo

import psycopg

from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_monitoring.polling import codes as polling_codes
from smi_notifications import codes as notification_codes
from smi_tasks import runnable as eligibility

from . import codes
from .settings import RuntimeSettings, TickBounds
from .store import RuntimeStore, instance_lock_name, maintenance_lock_name

_COUNTS = ('attempted', 'busy', 'waiting', 'failed')

# The one boundary that decides whether a raised owner call counts a failure (AC5, AC7, AC10).
# COUNTS: the raise counts one failure, then propagates to `_turn` for the AC7 state.
# ITEM: the raise counts one failure and the component continues with its other items.
# NO_COUNT: the raise propagates and counts nothing (the contract has no count rule, or AC5 says 0).
COUNTS, ITEM, NO_COUNT = 'counts', 'item', 'no_count'
CALL_RULES = {
    'schedule.tick': NO_COUNT,               # AC5: schedule failed stays 0
    'tasks.runnable': NO_COUNT,              # no contract count rule
    'tasks.run_one': ITEM,                   # AC5 item
    'polling.run_due': COUNTS,               # AC5 (S09-R2-C1)
    'polling.next_due': NO_COUNT,            # no contract count rule
    'polling.collected_windows': NO_COUNT,   # no contract count rule (volume and engagement candidate read)
    'recent.read_topic': NO_COUNT,           # no contract count rule (volume and engagement candidate read)
    'alerts.requested': NO_COUNT,            # no contract count rule (volume candidate read)
    'alerts.detect': ITEM,                   # AC5 item, AC8
    'engagement.requested': NO_COUNT,        # S23 AC8: no contract count rule (engagement candidate read)
    'engagement.assess': ITEM,               # S23 AC8 item (G24)
    'store.last_maintenance': NO_COUNT,      # no contract count rule (record read)
    'maintenance.lock': NO_COUNT,            # no contract count rule (lock)
    'notifications.sync': ITEM,              # S29 AC12
    'notifications.run_due': COUNTS,         # S29 AC12: the one call that can block the component or set its backoff
    'notifications.purge': ITEM,             # S29 AC12
    'evidence.expire': COUNTS,               # AC5 maintenance stage (S09-R1-C4)
    'evidence.reconcile_orphans': COUNTS,    # AC5 maintenance stage
    'evidence_sets.list_sets': COUNTS,       # AC5 maintenance stage (inside the knowledge stage)
    'knowledge.reconcile': COUNTS,           # AC5 maintenance stage
    'knowledge.reconcile_support_runs': COUNTS,  # AC5 maintenance stage (S27)
    'store.record_maintenance': NO_COUNT,    # no contract count rule (record write)
}
_ITEM_FAILED = object()
VOLUME_PAGE = 1000
# S23 AC8: the engagement step pairs windows only for a stored cadence that is an integer 1 to 1,440 minutes.
CADENCE_LIMITS = (1, 1440)
_LOCAL_FAILURES = (psycopg.OperationalError, OSError)


def _utc(value: datetime) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None:
        raise EvidenceError(codes.INVALID_TICK_BOUNDS)
    return value.astimezone(timezone.utc)


def _iso(value):
    return value.astimezone(timezone.utc).isoformat() if value else None


def _cadence(document):
    """Return the stored cadence in minutes of a topic revision document, or None when it is not an integer 1 to 1,440."""
    value = document.get('cadence_minutes') if isinstance(document, dict) else None
    return value if type(value) is int and CADENCE_LIMITS[0] <= value <= CADENCE_LIMITS[1] else None


def _earliest(*values):
    present = [v for v in values if v is not None]
    return min(present) if present else None


class _Turn:
    """Counts and reasons of one component turn."""

    def __init__(self):
        self.attempted = self.busy = self.waiting = self.failed = 0
        self.waiting_reason = self.failed_reason = self.busy_reason = self.note = None
        self.next_due = None

    def wait(self, reason, count=1):
        self.waiting += count
        if self.waiting_reason is None and reason is not None:
            self.waiting_reason = reason

    def fail(self, reason):
        self.failed += 1
        if self.failed_reason is None:
            self.failed_reason = reason


class LocalRuntime:
    """Run enabled components for one workspace under its configured automation.

    ``worker_factory`` returns a fresh ``OfflineTaskWorker`` for each task execution.
    Components that are not configured receive ``None`` owners. ``clock`` is the
    trusted wall clock; ``monotonic`` measures each tick's time budget.
    """

    def __init__(self, db, workspace_id: str, settings: RuntimeSettings, *, interval_seconds: int, configuration_digest: str,
                 tasks, worker_factory: Callable[[], object] | None = None, schedule=None, polling=None, recent=None, alerts=None,
                 evidence=None, knowledge=None, evidence_sets=None, clock: Callable[[], datetime] | None = None,
                 monotonic: Callable[[], float] | None = None, engagement=None, notifications=None,
                 notification_limit: int = 25):
        if not isinstance(settings, RuntimeSettings) or type(interval_seconds) is not int or not 1 <= interval_seconds <= 3600:
            raise EvidenceError(codes.INVALID_TICK_BOUNDS)
        self.db, self.workspace_id, self.settings = db, workspace_id, settings
        self.interval_seconds, self.configuration_digest = interval_seconds, configuration_digest
        self.tasks, self.worker_factory, self.schedule, self.polling = tasks, worker_factory, schedule, polling
        self.recent, self.alerts, self.evidence, self.knowledge, self.evidence_sets = recent, alerts, evidence, knowledge, evidence_sets
        self.engagement = engagement
        # S29 AC12: one owner object with `sync`, `run_due` and `purge`, and the row limit of `sync` and `purge` in one turn.
        self.notifications, self.notification_limit = notifications, notification_limit
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.monotonic = monotonic or time.monotonic
        self.actor = ActorContext(workspace_id, settings.automation_id, 'automation')
        self.store = RuntimeStore(db, workspace_id)
        self.instance_id = None
        self._session = None
        self._pool = None
        self._guard = threading.Lock()
        self._inflight: dict[str, Future] = {}
        self._finished: list[tuple[str, object]] = []
        self._task_backoff: dict[str, tuple[str, int, datetime]] = {}
        self._component_backoff: dict[str, tuple[int, datetime]] = {}
        self._blocked: dict[str, str] = {}
        self._volume_failed: set[str] = set()
        self._engagement_failed: set[str] = set()
        self._collected: list[str] = []
        self._candidates: list[str] = []
        self._started = 0

    # Lifecycle.
    def migrate(self):
        """Install the runtime schema additively."""
        self.store.migrate()

    def start(self):
        """Record a new instance and hold its session lock until stop or process death."""
        if self.instance_id is not None:
            return self
        session = self.db.connect()
        try:
            session.commit()
            session.autocommit = True
            instance_id = str(uuid.uuid4())
            session.execute('SELECT pg_advisory_lock(hashtextextended(%s,0))', (instance_lock_name(self.workspace_id, instance_id),))
            pid = session.execute('SELECT pg_backend_pid() AS pid').fetchone()['pid']
            with self.db.connect() as connection:
                self.store.insert_instance(connection, instance_id=instance_id, automation_id=self.settings.automation_id,
                    digest=self.configuration_digest, components=self.settings.components, interval_seconds=self.interval_seconds,
                    backend_pid=pid, now=_utc(self.clock()))
        except BaseException:
            session.close()
            raise
        self._session, self.instance_id = session, instance_id
        self._pool = ThreadPoolExecutor(max_workers=self.settings.tick.max_concurrency, thread_name_prefix='smi-runtime-task')
        return self

    def wait(self, timeout: float | None = None) -> bool:
        """Wait for in-flight task executions, heartbeating at most every interval; True when none remain."""
        deadline = None if timeout is None else self.monotonic() + timeout
        while True:
            with self._guard:
                pending = list(self._inflight.values())
            if not pending:
                return True
            remaining = None if deadline is None else deadline - self.monotonic()
            if remaining is not None and remaining <= 0:
                return False
            step = self.interval_seconds if remaining is None else min(self.interval_seconds, remaining)
            wait(pending, timeout=step, return_when=FIRST_COMPLETED)
            self._heartbeat()

    def stop(self):
        """Finish in-flight tasks, record a clean stop and release the instance lock."""
        if self.instance_id is None:
            return
        try:
            self.wait()
            self._pool.shutdown(wait=True)
            with self.db.connect() as connection:
                self.store.stop(connection, self.instance_id, _utc(self.clock()))
        finally:
            try:
                self._session.close()
            finally:
                self._session = None
                self.instance_id = None

    def __enter__(self):
        return self.start()

    def __exit__(self, *exc):
        self.stop()
        return False

    def _heartbeat(self):
        if self.instance_id is None:
            return
        with self.db.connect() as connection:
            self.store.heartbeat(connection, self.instance_id, _utc(self.clock()))

    # Authority.
    def _require(self, actor):
        actor.require_workspace(self.workspace_id)
        if actor.kind != 'automation' or actor.actor_id != self.settings.automation_id:
            raise EvidenceError(codes.RUNTIME_ACTOR_REQUIRED)

    # Tick.
    def tick(self, actor: ActorContext, bounds: TickBounds | None = None) -> dict:
        """Run each enabled component once within ``bounds`` and record the result.

        Task executions start without blocking the later components; free pool slots
        are refilled after each later turn and, at the end, until the time budget.
        """
        self._require(actor)
        if self.instance_id is None:
            raise EvidenceError(codes.RUNTIME_INSTANCE_NOT_STARTED)
        bounds = bounds or self.settings.tick
        if not isinstance(bounds, TickBounds) or bounds.max_concurrency > self.settings.tick.max_concurrency:
            # The pool has the configured size; a larger bound for one tick is refused before any work.
            raise EvidenceError(codes.INVALID_TICK_BOUNDS)
        deadline = self.monotonic() + bounds.max_seconds
        now = _utc(self.clock())
        self._collected, self._candidates, self._started = [], [], 0
        turns = {}
        for name in codes.COMPONENTS:
            if name in self.settings.components:
                turns[name] = self._turn(name, bounds, deadline, now)
                if name != codes.TASKS and codes.TASKS in turns:
                    self._refill(turns[codes.TASKS], bounds, deadline, block=False)
        if codes.TASKS in turns:
            self._refill(turns[codes.TASKS], bounds, deadline, block=True)
            self._harvest(turns[codes.TASKS][1])
        components = {name: self._finish(name, *turn, now) for name, turn in turns.items()}
        interval_due = now + timedelta(seconds=self.interval_seconds)
        failed = sum(c['failed'] for c in components.values())
        next_due = _earliest(interval_due, *(c['_due'] for c in components.values()))
        stored = {name: {'state': c['state'], 'reason': c['reason'], 'next_due': c['_due']} for name, c in components.items()}
        with self.db.connect() as connection:
            self.store.record_tick(connection, self.instance_id, now=now, successful=failed == 0, next_due=next_due, components=stored)
        for c in components.values():
            c['next_due'] = _iso(c.pop('_due'))
        return {**{key: sum(c[key] for c in components.values()) for key in _COUNTS}, 'next_due': _iso(next_due), 'components': components}

    def _turn(self, name, bounds, deadline, now):
        """Return (forced state or None, turn, forced reason, forced due)."""
        if name in self._blocked:
            return codes.BLOCKED, _Turn(), self._blocked[name], None
        backoff = self._component_backoff.get(name)
        if backoff and backoff[1] > now:
            return codes.FAILING, _Turn(), codes.RUNTIME_COMPONENT_FAILED, backoff[1]
        turn = _Turn()
        try:
            getattr(self, '_' + name)(turn, bounds, deadline, now)
        except EvidenceError as error:
            self._blocked[name] = error.code
            return codes.BLOCKED, turn, error.code, None
        except _LOCAL_FAILURES:
            count = (backoff[0] if backoff else 0) + 1
            delay = min(self.interval_seconds * 2 ** (count - 1), self.settings.max_backoff_seconds)
            due = now + timedelta(seconds=delay)
            self._component_backoff[name] = (count, due)
            return codes.FAILING, turn, codes.RUNTIME_COMPONENT_FAILED, due
        self._component_backoff.pop(name, None)
        return None, turn, None, None

    def _finish(self, name, forced, turn, reason, due, now):
        # Every reported reason is a registered code, so the tick result and the stored health agree.
        if forced is not None:
            state, fallback = forced, codes.RUNTIME_COMPONENT_FAILED
        elif turn.busy and not turn.attempted:
            state, reason, fallback = codes.BUSY, turn.busy_reason, codes.RUNTIME_COMPONENT_FAILED
        elif turn.waiting and not turn.attempted:
            state, reason, fallback = codes.WAITING, turn.waiting_reason, codes.RUNTIME_WAIT_UNRECOGNIZED
        else:
            state, reason, fallback = codes.HEALTHY, turn.failed_reason if turn.failed else turn.note, codes.RUNTIME_ITEM_FAILED
        if reason is not None and reason not in codes.STORED_REASONS:
            reason = fallback
        if forced is None:
            due = turn.next_due if turn.next_due is not None else now + timedelta(seconds=self.interval_seconds)
        return {'state': state, 'attempted': turn.attempted, 'busy': turn.busy, 'waiting': turn.waiting,
                'failed': turn.failed, 'reason': reason, '_due': due}

    # The call boundary.
    def _call(self, turn, site, function, *args, **kwargs):
        """Call one owner operation of a component; ``CALL_RULES[site]`` alone decides the failure count.

        A site that is not declared raises ``KeyError`` before the call. An ``ITEM`` raise returns
        ``_ITEM_FAILED``; every other raise propagates unchanged after the count.
        """
        rule = CALL_RULES[site]
        try:
            return function(*args, **kwargs)
        except Exception as error:
            self._account(turn, site, error)
            if rule == ITEM:
                return _ITEM_FAILED
            raise

    def _account(self, turn, site, error):
        """Count a raised call of ``site`` on ``turn`` by its declared rule (also used for pool items)."""
        rule = CALL_RULES[site]
        if rule == ITEM:
            turn.fail(self._item_code(error))
        elif rule == COUNTS:
            turn.fail(error.code if isinstance(error, EvidenceError) else codes.RUNTIME_COMPONENT_FAILED)

    # Components.
    def _schedule(self, turn, bounds, deadline, now):
        result = self._call(turn, 'schedule.tick', self.schedule.tick, self.actor)
        turn.attempted = len(result['created_occurrences'])
        schedule = result['schedule']
        document, zone = schedule.get('document'), schedule.get('accounting_timezone')
        if document and zone:
            hour, minute = (int(part) for part in document['daily_at'].split(':'))
            local = now.astimezone(ZoneInfo(zone))
            due = local.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if due <= local:
                due += timedelta(days=1)
            turn.next_due = due.astimezone(timezone.utc)

    def _tasks(self, turn, bounds, deadline, now):
        self._harvest(turn)
        with self._guard:
            turn.busy += len(self._inflight)
        candidates, cursor = [], None
        # Follow every page: tasks held in backoff or in flight must not hide later eligible tasks.
        while len(candidates) < bounds.max_tasks and self.monotonic() < deadline:
            page = self._call(turn, 'tasks.runnable', self.tasks.runnable, self.actor, cursor, 100, now=now, diagnostics=True)
            for reason in (eligibility.RUNTIME_WAIT_UNREADABLE, eligibility.RUNTIME_WAIT_UNRECOGNIZED):
                if page['excluded'].get(reason) and turn.note is None:
                    turn.note = reason
            if page['next_not_before']:
                turn.next_due = _earliest(turn.next_due, datetime.fromisoformat(page['next_not_before']))
            with self._guard:
                for item in page['tasks']:
                    backoff = self._task_backoff.get(item['task_id'])
                    if item['task_id'] in self._inflight:
                        continue
                    if backoff and backoff[2] > now:
                        turn.next_due = _earliest(turn.next_due, backoff[2])
                        continue
                    candidates.append(item['task_id'])
            cursor = page['cursor']
            if cursor is None:
                break
        self._candidates = candidates[:bounds.max_tasks]
        self._refill((None, turn), bounds, deadline, block=False)

    def _refill(self, entry, bounds, deadline, *, block):
        """Start candidates into free slots, up to ``max_tasks`` for the tick and before the deadline."""
        turn = entry[1]
        while self._candidates and self._started < bounds.max_tasks and self.monotonic() < deadline:
            with self._guard:
                free = bounds.max_concurrency - len(self._inflight)
                pending = list(self._inflight.values())
            if free <= 0:
                if not block:
                    return
                wait(pending, timeout=max(0.0, min(1.0, deadline - self.monotonic())), return_when=FIRST_COMPLETED)
                self._harvest(turn)
                continue
            task_id = self._candidates.pop(0)
            with self._guard:
                self._inflight[task_id] = self._pool.submit(self._execute, task_id)
            self._started += 1
            turn.attempted += 1

    def _execute(self, task_id):
        """Run one item call. Any ``Exception`` fails only this item; the slot is always released."""
        try:
            outcome = self.worker_factory().run_one(task_id, self.actor)
        except Exception as error:  # an item failure; recorded, never re-raised into the loop
            outcome = error
        try:
            finished = _utc(self.clock())
        except Exception:
            finished = datetime.now(timezone.utc)
        with self._guard:
            self._inflight.pop(task_id, None)
            self._finished.append((task_id, outcome))
            if isinstance(outcome, dict) and outcome.get('status') == codes.TASK_STATUS_WAITING:
                code = self._waiting_code(outcome)
                previous = self._task_backoff.get(task_id)
                count = previous[1] + 1 if previous and previous[0] == code else 1
                delay = min(self.interval_seconds * 2 ** (count - 1), self.settings.max_backoff_seconds)
                self._task_backoff[task_id] = (code, count, finished + timedelta(seconds=delay))
            else:
                self._task_backoff.pop(task_id, None)
        return outcome

    @staticmethod
    def _item_code(error):
        """The owner code of an item ``EvidenceError``, otherwise the stable ``runtime_item_failed``."""
        return error.code if isinstance(error, EvidenceError) else codes.RUNTIME_ITEM_FAILED

    @staticmethod
    def _waiting_code(view):
        progress = view.get('progress') if isinstance(view.get('progress'), dict) else {}
        code = progress.get('code', progress.get('reason'))
        return code if isinstance(code, str) else None

    def _harvest(self, turn):
        with self._guard:
            finished, self._finished = self._finished, []
        for _, outcome in finished:
            if isinstance(outcome, BaseException):
                self._account(turn, 'tasks.run_one', outcome)
            elif outcome.get('outcome') == codes.TASK_OUTCOME_FAILURE:
                turn.fail((outcome.get('failure') or {}).get('code'))
            elif outcome.get('execution', {}).get('state') == codes.TASK_EXECUTION_RUNNING:
                turn.busy += 1
            elif outcome.get('status') == codes.TASK_STATUS_WAITING:
                turn.wait(self._waiting_code(outcome))

    def _polling(self, turn, bounds, deadline, now):
        calls = 0
        while calls < bounds.max_polls and self.monotonic() < deadline:
            result = self._call(turn, 'polling.run_due', self.polling.run_due, self.actor)
            calls += 1
            status = result['status']
            if status == polling_codes.NOT_DUE:
                break
            if status in (polling_codes.COLLECTED, polling_codes.DUPLICATE):
                turn.attempted += 1
                if status == polling_codes.COLLECTED:
                    self._collected.append(str(result['window_id']))
            elif status == polling_codes.BUSY:
                turn.busy += 1
                break
            elif status in (polling_codes.WAITING, polling_codes.UNCERTAIN, polling_codes.DISCARDED):
                turn.wait(result.get('reason'))
            else:
                turn.fail(result.get('reason'))
        due = self._call(turn, 'polling.next_due', self.polling.next_due, self.actor)
        turn.next_due = datetime.fromisoformat(due) if due else None

    def _volume(self, turn, bounds, deadline, now):
        """Follow every page of collected windows; detect each unassessed same-activation pair in order."""
        method, cadences, after = self.alerts.method_version, {}, None
        while True:
            page = self._call(turn, 'polling.collected_windows', self.polling.collected_windows, self.actor, after=after, limit=VOLUME_PAGE)
            for topic in sorted({w['topic_key'] for w in page['windows']} - {t for t, _ in cadences}):
                for revision in self._call(turn, 'recent.read_topic', self.recent.read_topic, topic, self.actor)['revisions']:
                    cadences[(topic, revision['id'])] = revision['document']['cadence_minutes']
            pairs = []
            for window in page['windows']:
                cadence = cadences.get((window['topic_key'], window['topic_revision_id']))
                expected = datetime.fromisoformat(window['window_end']) - timedelta(minutes=cadence) if cadence else None
                previous = datetime.fromisoformat(window['previous_window_end']) if window['previous_window_end'] else None
                if window['previous_window_id'] is None or expected is None or previous != expected:
                    if window['window_id'] in self._collected:
                        turn.wait(codes.VOLUME_BASELINE_UNAVAILABLE)
                    continue
                pairs.append((window['window_id'], window['previous_window_id'],
                              f"runtime-volume:{method}:{window['window_id']}:{window['previous_window_id']}"))
            done = self._call(turn, 'alerts.requested', self.alerts.requested, [request for _, _, request in pairs], self.actor)
            pending = [pair for pair in pairs if pair[2] not in done and pair[0] not in self._volume_failed]
            for index, (detection, baseline, request) in enumerate(pending):
                if self.monotonic() >= deadline:
                    turn.wait(None, len(pending) - index)
                    return
                if self._call(turn, 'alerts.detect', self.alerts.detect, detection, baseline, self.actor, request_id=request) is _ITEM_FAILED:
                    self._volume_failed.add(detection)  # not called again in this instance
                else:
                    turn.attempted += 1
            after = page['next']
            if after is None or self.monotonic() >= deadline:
                return

    def _engagement(self, turn, bounds, deadline, now):
        """Follow every page of collected windows; assess each unassessed same-activation pair in order (S23 AC8).

        The step walks the windows itself, so it does not need the ``volume`` component (G25). A pair is a window and
        its previous window when the previous end is the window end minus the cadence of the window revision. A
        cadence that is not an integer 1 to 1,440 gives no pair. A new collected window with no pair waits on
        ``engagement_baseline_unavailable``. A raised ``assess`` fails that window only (``ITEM``), and the window is
        not called again in this instance. After the deadline no ``assess`` starts: the step reads the remaining pages
        and counts each unassessed pair as waiting (S09 AC5), also when the deadline passes at a page boundary.
        """
        method, cadences, topics, after, late = self.engagement.method_version, {}, set(), None, False
        while True:
            page = self._call(turn, 'polling.collected_windows', self.polling.collected_windows, self.actor, after=after, limit=VOLUME_PAGE)
            for topic in sorted({w['topic_key'] for w in page['windows']} - topics):
                topics.add(topic)
                try:
                    revisions = self._call(turn, 'recent.read_topic', self.recent.read_topic, topic, self.actor)['revisions']
                except ValueError:
                    # A stored revision value that Python cannot decode (E120: an integer of more than 4,300 digits)
                    # has no readable cadence, so the topic gives no pair. Other raises fail the component as before.
                    revisions = []
                for revision in revisions:
                    cadences[(topic, revision['id'])] = _cadence(revision.get('document'))
            pairs = []
            for window in page['windows']:
                cadence = cadences.get((window['topic_key'], window['topic_revision_id']))
                expected = datetime.fromisoformat(window['window_end']) - timedelta(minutes=cadence) if cadence else None
                previous = datetime.fromisoformat(window['previous_window_end']) if window['previous_window_end'] else None
                if window['previous_window_id'] is None or expected is None or previous != expected:
                    if window['window_id'] in self._collected:
                        turn.wait(codes.ENGAGEMENT_BASELINE_UNAVAILABLE)
                    continue
                pairs.append((window['window_id'], window['previous_window_id'],
                              f"runtime-engagement:{method}:{window['window_id']}:{window['previous_window_id']}"))
            done = self._call(turn, 'engagement.requested', self.engagement.requested, [request for _, _, request in pairs], self.actor)
            pending = [pair for pair in pairs if pair[2] not in done and pair[0] not in self._engagement_failed]
            for index, (detection, baseline, request) in enumerate(pending):
                if late or self.monotonic() >= deadline:
                    late = True
                    turn.wait(None, len(pending) - index)
                    break
                if self._call(turn, 'engagement.assess', self.engagement.assess, detection, baseline, self.actor, request_id=request) is _ITEM_FAILED:
                    self._engagement_failed.add(detection)  # not called again in this instance
                else:
                    turn.attempted += 1
            after = page['next']
            if after is None:
                return
            late = late or self.monotonic() >= deadline

    def _notifications(self, turn, bounds, deadline, now):
        """Register new events, send due emails and delete old attempts, in this order (S29 AC12).

        A raise of ``sync`` or ``purge`` is one failed item. Only ``run_due`` can block the component or set its backoff, and
        ``purge`` runs also then. A channel that is not active gives ``waiting`` with its state or block reason.
        """
        limit = self.notification_limit
        registered = self._call(turn, 'notifications.sync', self.notifications.sync, self.actor, limit=limit)
        for owner in registered['owners'].values() if registered is not _ITEM_FAILED else ():
            if owner['reason'] is not None:
                turn.fail(owner['reason'])
        try:
            sent = self._call(turn, 'notifications.run_due', self.notifications.run_due, self.actor, deadline=deadline, now=self.monotonic)
        finally:
            self._call(turn, 'notifications.purge', self.notifications.purge, self.actor, limit=limit)
        turn.attempted, reason = sent['attempted'], sent['reason']
        turn.next_due = datetime.fromisoformat(sent['next_due']) if sent['next_due'] else None
        if reason == notification_codes.DELIVERY_BUSY:
            turn.busy, turn.busy_reason = 1, reason
        elif reason in (notification_codes.AUTHENTICATION_REFUSED, notification_codes.PROTOCOL_UNSUPPORTED):
            turn.note = reason
        elif reason is not None:
            turn.wait(reason)

    def _maintenance(self, turn, bounds, deadline, now):
        cadence = self.settings.maintenance.cadence_seconds
        last, cursor = self._call(turn, 'store.last_maintenance', self._maintenance_last)
        if last is not None and last + timedelta(seconds=cadence) > now:
            turn.next_due = last + timedelta(seconds=cadence)
            return
        lock, granted = self._call(turn, 'maintenance.lock', self._maintenance_lock)
        try:
            if not granted:
                turn.busy, turn.busy_reason = 1, codes.RUNTIME_MAINTENANCE_BUSY
                turn.next_due = now + timedelta(seconds=self.interval_seconds)
                return
            # Decide again under the lock: another instance may have finished a run after the fast-path read.
            last, cursor = self._call(turn, 'store.last_maintenance', self._maintenance_last)
            if last is not None and last + timedelta(seconds=cadence) > now:
                turn.next_due = last + timedelta(seconds=cadence)
                return
            self._maintain(turn, now, cursor)
            turn.next_due = now + timedelta(seconds=cadence)
        finally:
            lock.close()

    def _maintenance_last(self):
        with self.db.connect() as connection:
            return self.store.last_maintenance(connection)

    def _maintenance_lock(self):
        """Return the lock session and whether the workspace maintenance try-lock was granted."""
        lock = self.db.connect()
        try:
            lock.commit()
            lock.autocommit = True
            granted = lock.execute('SELECT pg_try_advisory_lock(hashtextextended(%s,0)) AS granted',
                                   (maintenance_lock_name(self.workspace_id),)).fetchone()['granted']
        except BaseException:
            lock.close()
            raise
        return lock, granted

    def _maintenance_record(self, **values):
        with self.db.connect() as connection:
            self.store.record_maintenance(connection, **values)

    def _maintain(self, turn, now, cursor):
        """Run the four stages, each with its own bound of ``max_items``.

        The stages are expiry, orphan files, dataset knowledge and task-built knowledge runs. Each stage call counts its
        own failure at the call boundary (``COUNTS``). ``remaining`` is true when a stage used its whole bound."""
        bound = self.settings.maintenance.max_items
        started = _utc(self.clock())
        counts = {'expired': 0, 'removed_orphan_files': 0, 'purged_interpretations': 0, 'datasets_reconciled': 0}
        succeeded, remaining = False, False
        try:
            counts['expired'] = self._call(turn, 'evidence.expire', self.evidence.expire, limit=bound, workspace_id=self.workspace_id)
            counts['removed_orphan_files'] = self._call(turn, 'evidence.reconcile_orphans', self.evidence.reconcile_orphans, limit=bound)
            sets = self._call(turn, 'evidence_sets.list_sets', self.evidence_sets.list_sets, self.actor, include_synthetic=True)
            datasets = sorted(item['dataset_id'] for item in sets)
            ordered = [d for d in datasets if cursor is None or d >= cursor] or datasets
            left, next_cursor = bound, None
            for dataset in ordered:
                purged = self._call(turn, 'knowledge.reconcile', self.knowledge.reconcile, dataset, self.actor, include_synthetic=True, limit=left)
                counts['purged_interpretations'] += purged
                counts['datasets_reconciled'] += 1
                left -= purged
                if left == 0:
                    # A spent bound on the last dataset returns the cursor to the first dataset;
                    # on any other dataset the next run continues at that dataset.
                    next_cursor = None if dataset == datasets[-1] else dataset
                    break
            cursor = next_cursor
            supported = self._call(turn, 'knowledge.reconcile_support_runs', self.knowledge.reconcile_support_runs, self.actor,
                                   include_synthetic=True, limit=bound)
            counts['purged_interpretations'] += supported
            remaining = bound in (counts['expired'], counts['removed_orphan_files'], bound - left, supported)
            succeeded = True
            turn.attempted = 1
        finally:
            self._call(turn, 'store.record_maintenance', self._maintenance_record, instance_id=self.instance_id, started_at=started,
                       finished_at=_utc(self.clock()), succeeded=succeeded, counts=counts, remaining=remaining, cursor=cursor)

    # Reads.
    def health(self, actor: ActorContext) -> dict:
        """Return source-free per-instance health; writes nothing."""
        actor.require_workspace(self.workspace_id)
        return self.store.health(_utc(self.clock()))

    # Loop.
    def run(self, stop: threading.Event, *, sleep: Callable[[float], None] | None = None):
        """Tick every interval until ``stop`` is set; then finish in-flight work."""
        while not stop.is_set():
            self.tick(self.actor)
            stop.wait(self.interval_seconds) if sleep is None else sleep(self.interval_seconds)
