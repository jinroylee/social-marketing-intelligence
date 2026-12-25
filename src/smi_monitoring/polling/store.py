"""Durable topic authority and one-use periodic source attempts."""

from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
import uuid

import psycopg
from psycopg import sql
from psycopg.types.json import Jsonb


from smi_costs import UsageAccounting, DeferredProviderOperationAdapter, DeferredProviderResult
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_ingestion.stored_json import DAMAGED, bounded, marked_cursor
from smi_monitoring.contracts import require
from smi_monitoring.recent.documents import iso
from smi_monitoring.recent.route import fingerprint, instant
from smi_monitoring.recent.rules import StateUnreadable, TopicVersionConflict, capacity_refusals

from .route import LiveXConfig, XRecentRoute, ROUTE, BOUNDS, XCollectionError
from smi_monitoring.polling import codes as polling_codes
from smi_monitoring.recent import codes as recent_codes

_ATTEMPTS = ('SELECT o.id,o.activation_id,o.window_end,a.topic_version,o.state,o.reason,o.operation_id,o.window_id,o.acquisition,o.recorded_at '
             'FROM monitoring_poll_occurrences o JOIN monitoring_poll_activations a ON a.id=o.activation_id '
             'WHERE o.workspace_id=%s AND o.topic_key=%s ')
CONFIGURATION = {'route': ROUTE, 'version': 'x-recent-search-v1', 'bounds': BOUNDS, 'query_mode': 'literal-phrase'}
MAX_ACTIVATIONS = 100
MAX_OCCURRENCES = 1000
# X makes a post available in recent search some seconds after its publication, so `run_due` starts after this delay.
INDEXING_DELAY = timedelta(seconds=30)
NEW_RECORDS = 10
# An attempt in one of these states ends the interval: `run_due` never sends a request for it again.
ATTEMPTED = ('dispatched', polling_codes.UNCERTAIN, polling_codes.DISCARDED, polling_codes.COLLECTED)


class IntervalAttempted(Exception):
    """The first window end of a new activation already has a final or dispatched attempt; nothing was written."""


class ActivationNotFound(Exception):
    """The topic holds no activation with this ID; nothing was written."""


class RecentPolling:
    """Run at most one due topic/window per invocation with no paid-call reissue.

    The trusted caller supplies allowed worker identities and runtime gates. Invoke
    periodically from an operator-controlled process; no daemon or environment key
    confers activation. Source response bodies live only in recent evidence.
    """

    def __init__(self, recent, *, config=None, workers=frozenset(), monotonic=None, transaction_observer=None):
        self.recent, self.db, self.workspace_id = recent, recent.db, recent.workspace_id
        self.config, self.workers = config or LiveXConfig(), workers
        self.route = XRecentRoute(self.config, **({'monotonic': monotonic} if monotonic else {}))
        self.transaction_observer = transaction_observer
        self.costs = UsageAccounting(self.db, self.workspace_id)

    def migrate(self):
        """Install recent/cost prerequisites and additive source-free polling records."""
        self.recent.migrate()
        self.costs.migrate()
        with self.db.connect() as connection:
            connection.execute(Path(__file__).with_name('schema.sql').read_text())

    def _now(self):
        return instant(self.recent.clock().isoformat())

    def activate(self, key, actor, *, expected_topic_version, first_window_end, request_id, require_runnable=False):
        """Record one exact operator activation; process enablement grants no topic authority.

        `require_runnable=True` also refuses an activation whose first window `run_due` could
        not collect: the run-time checks apply at the first instant at which that window is
        due, and an attempted interval raises `IntervalAttempted`. An enabled activation that
        cannot be read raises `StateUnreadable`.
        """
        self.recent.require_operator(actor)
        require(type(expected_topic_version) is int and expected_topic_version > 0, recent_codes.INVALID_RECENT_X_VERSION)
        require(isinstance(request_id, str) and 1 <= len(request_id) <= 200, recent_codes.INVALID_RECENT_X_REQUEST)
        end = instant(first_window_end)
        hashed = fingerprint({'key': key, 'version': expected_topic_version, 'end': end.isoformat(), 'actor': actor.actor_id})
        with self.db.connect() as connection:
            previous = connection.execute('SELECT * FROM monitoring_poll_activations WHERE workspace_id=%s AND request_id=%s', (self.workspace_id, request_id)).fetchone()
            if previous:
                require(previous['request_digest'] == hashed, polling_codes.MONITORING_POLL_ACTIVATION_CONFLICT)
                return {'activation_id': str(previous['id']), 'status': polling_codes.DUPLICATE}
            if require_runnable and not self.activation_readable(connection, key):
                raise StateUnreadable
            prepared = self.recent.prepare_collection_in_transaction(connection, key, first_window_end, actor, for_activation=True,
                                                                        max_new_records=NEW_RECORDS if require_runnable else 0)
            previous = connection.execute('SELECT * FROM monitoring_poll_activations WHERE workspace_id=%s AND request_id=%s', (self.workspace_id, request_id)).fetchone()
            if previous:
                require(previous['request_digest'] == hashed, polling_codes.MONITORING_POLL_ACTIVATION_CONFLICT)
                return {'activation_id': str(previous['id']), 'status': polling_codes.DUPLICATE}
            refusal = next(self._activation_refusals(connection, key, prepared, self._now(), expected_topic_version, runnable=require_runnable), None)
            if refusal is not None:
                raise refusal
            identity = uuid.uuid4()
            connection.execute('INSERT INTO monitoring_poll_activations(id,workspace_id,topic_key,topic_revision_id,topic_version,configuration,request_id,request_digest,next_window_end,activated_by,activated_at,enabled) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,true)',
                (identity, self.workspace_id, key, prepared['revision_id'], expected_topic_version, Jsonb(CONFIGURATION), request_id, hashed, end, actor.actor_id, self._now()))
        return {'activation_id': str(identity), 'status': polling_codes.ACTIVATED}

    def _activation_refusals(self, connection, key, prepared, now, expected_version, *, runnable):
        """Yield each error that refuses an activation of `prepared`, after the capacity rules, in the owner order."""
        end = instant(prepared['window_end'])
        if prepared['version'] != expected_version:
            yield TopicVersionConflict(recent_codes.MONITORING_TOPIC_VERSION_CONFLICT, expected_version, prepared['version'])
        if not prepared['permitted']:
            yield EvidenceError(recent_codes.RECENT_X_COLLECTION_NOT_PERMITTED)
        for code in self.route.refusals(prepared, _due(now, end) if runnable else now, activation=not runnable):
            yield EvidenceError(code)
        if self._enabled(connection, key):
            yield EvidenceError(polling_codes.MONITORING_POLL_ALREADY_ACTIVE)
        if runnable:
            attempt = self._attempt_state(connection, key, end)
            if attempt in ATTEMPTED:
                yield IntervalAttempted()
            if self._occurrence_refused(connection, key, prepared, attempt):
                yield EvidenceError(polling_codes.MONITORING_POLL_OCCURRENCE_LIMIT)
        if self._count(connection, 'monitoring_poll_activations', key) >= MAX_ACTIVATIONS:
            yield EvidenceError(polling_codes.MONITORING_POLL_ACTIVATION_LIMIT)

    def _run_refusals(self, moment, topic, prepared, attempt):
        """Yield each code that refuses the collection of a current activation when its window end is due."""
        end = instant(prepared['window_end'])
        due = _due(moment.now, end)
        if not prepared['existing_window_id']:
            yield from _capacity(moment, topic, prepared['settings'], end, due, latest=due)
        yield from self.route.refusals(prepared, due)
        if self._occurrence_refused(moment.connection, topic['topic_key'], prepared, attempt):
            yield polling_codes.MONITORING_POLL_OCCURRENCE_LIMIT

    def _occurrence_refused(self, connection, key, prepared, attempt):
        return (not prepared['existing_window_id'] and attempt is None
                and self._count(connection, 'monitoring_poll_occurrences', key) >= MAX_OCCURRENCES)

    def _count(self, connection, table, key):
        return connection.execute(sql.SQL('SELECT count(*) AS n FROM {} WHERE workspace_id=%s AND topic_key=%s').format(sql.Identifier(table)), (self.workspace_id, key)).fetchone()['n']

    def _enabled(self, connection, key):
        return marked_cursor(connection).execute('SELECT * FROM monitoring_poll_activations WHERE workspace_id=%s AND topic_key=%s AND enabled', (self.workspace_id, key)).fetchone()

    def activation_readable(self, connection, key):
        """Report whether the topic has no enabled activation, or one whose stored configuration can be read."""
        activation = self._enabled(connection, key) if self._installed(connection) else None
        return activation is None or isinstance(activation['configuration'], dict) and bounded(activation['configuration'])

    def _attempt_state(self, connection, key, end):
        row = connection.execute('SELECT state FROM monitoring_poll_occurrences WHERE workspace_id=%s AND topic_key=%s AND window_end=%s', (self.workspace_id, key, end)).fetchone()
        return row and row['state']

    def deactivate(self, key, actor, *, activation_id=None):
        """Stop future dispatch; an already admitted call keeps its accounting identity.

        The stop writes its time to `disabled_at`; a repeated stop changes nothing.

        With `activation_id` only that activation stops, and an activation that is already
        stopped is a `duplicate`. This form reads no settings and no policy, so it works when
        their documents are damaged; an ID that the topic does not hold raises `ActivationNotFound`.
        """
        self.recent.require_operator(actor)
        if activation_id is not None:
            with self.db.connect() as connection:
                self.recent.snapshot(connection, reconcile=False)
                row = connection.execute('SELECT enabled FROM monitoring_poll_activations WHERE id=%s AND workspace_id=%s AND topic_key=%s FOR UPDATE',
                                         (activation_id, self.workspace_id, key)).fetchone()
                if row is None:
                    raise ActivationNotFound
                connection.execute('UPDATE monitoring_poll_activations SET enabled=false,disabled_at=%s WHERE id=%s AND enabled', (self._now(), activation_id))
            return {'topic_key': key, 'status': polling_codes.DEACTIVATED if row['enabled'] else polling_codes.DUPLICATE}
        # Acquire recent policy/authority lock first, matching dispatch lock order.
        with self.db.connect() as connection:
            configuration = self.recent.read_topic(key, actor)
            self.recent.read_source_policy_in_transaction(connection, configuration['revisions'][-1]['document']['source_policy_id'], actor)
            connection.execute('UPDATE monitoring_poll_activations SET enabled=false,disabled_at=%s WHERE workspace_id=%s AND topic_key=%s AND enabled', (self._now(), self.workspace_id, key))
        return {'topic_key': key, 'status': polling_codes.DEACTIVATED}

    def _installed(self, connection):
        """Report whether the polling schema exists; without it a topic read shows no activation and no attempt, as `read` does."""
        return connection.execute("SELECT to_regclass('monitoring_poll_activations') AS table_name").fetchone()['table_name'] is not None

    def topic_state(self, moment, topic):
        """Return `{polling_state, stalled_reason}` of one topic at the moment of a recent snapshot."""
        state, reason = self._state(moment, topic)
        return {'polling_state': state, 'stalled_reason': reason}

    def _state(self, moment, topic):
        key, connection = topic['topic_key'], moment.connection
        if not self._installed(connection):
            return 'not_activated', None
        activation = self._enabled(connection, key)
        if activation is None:
            return ('paused' if self._count(connection, 'monitoring_poll_activations', key) else 'not_activated'), None
        settings, end = moment.settings(topic), activation['next_window_end']
        if activation['topic_version'] != topic['version'] or activation['configuration'] != CONFIGURATION or settings is None or end is DAMAGED:
            return 'reactivation_required', None
        attempt = self._attempt_state(connection, key, end)
        if attempt in ATTEMPTED:
            return 'interval_blocked', None
        reason = next(self._run_refusals(moment, topic, _prepared(moment, topic, settings, end), attempt), None)
        return ('stalled' if reason else 'active'), reason

    def topic_view(self, moment, topic):
        """Return the polling part of one topic: state, activations, attempts, the next boundary and its blockers.

        `attempts` holds the newest 100. `blocking_attempt` is the attempt that gives the state
        `interval_blocked`, also when it is older than these, and `None` in each other state.
        The blockers are `None` when the current settings or the enabled activation cannot be read.
        """
        key, connection = topic['topic_key'], moment.connection
        if not self._installed(connection):
            return {**self.topic_state(moment, topic), 'activations': [], 'activation_count': 0, 'attempts': [], 'attempt_count': 0,
                    'blocking_attempt': None, 'suggested_first_window_end': None, 'activation_blockers': None}
        cursor = marked_cursor(connection)
        activations = cursor.execute('SELECT id,topic_version,request_id,next_window_end,activated_by,activated_at,enabled,checked_at FROM monitoring_poll_activations '
                                     'WHERE workspace_id=%s AND topic_key=%s ORDER BY activated_at DESC,id LIMIT 100', (self.workspace_id, key)).fetchall()
        attempts = cursor.execute(_ATTEMPTS + 'ORDER BY o.window_end DESC LIMIT 100', (self.workspace_id, key)).fetchall()
        state, blocking = self.topic_state(moment, topic), None
        if state['polling_state'] == 'interval_blocked':
            end = self._enabled(connection, key)['next_window_end']
            blocking = cursor.execute(_ATTEMPTS + 'AND o.window_end=%s', (self.workspace_id, key, end)).fetchone()
        settings = moment.settings(topic)
        boundary = None if settings is None else self._next_boundary(moment, key, settings['cadence_minutes'])
        return {**state,
                'activations': [{'activation_id': str(row['id']), **{name: row[name] for name in ('topic_version', 'request_id', 'activated_by', 'enabled')},
                                 **{name: iso(row[name]) for name in ('next_window_end', 'activated_at', 'checked_at')}} for row in activations],
                'activation_count': self._count(connection, 'monitoring_poll_activations', key),
                'attempts': [_attempt(row) for row in attempts],
                'attempt_count': self._count(connection, 'monitoring_poll_occurrences', key),
                'blocking_attempt': blocking and _attempt(blocking),
                'suggested_first_window_end': iso(boundary),
                'activation_blockers': None if settings is None or not self.activation_readable(connection, key) else self._blockers(moment, topic, settings, boundary)}

    def _next_boundary(self, moment, key, cadence):
        """Return the first cadence boundary after the read that has no attempt of the topic."""
        step = cadence * 60
        rows = moment.connection.execute("SELECT extract(epoch FROM window_end)::bigint AS at FROM monitoring_poll_occurrences "
                                         "WHERE workspace_id=%s AND topic_key=%s AND window_end>%s AND isfinite(window_end)", (self.workspace_id, key, moment.now)).fetchall()
        attempted, boundary = {row['at'] for row in rows}, (int(moment.now.timestamp()) // step + 1) * step
        while boundary in attempted:
            boundary += step
        return datetime.fromtimestamp(boundary, UTC)

    def _blockers(self, moment, topic, settings, end):
        """Return each code that `activate(require_runnable=True)` gives now for the current version and `end`."""
        prepared = _prepared(moment, topic, settings, end)
        capacity = [] if prepared['existing_window_id'] else _capacity(moment, topic, settings, end, moment.now,
                                                                       latest=moment.now + timedelta(minutes=settings['cadence_minutes']))
        return [*capacity, *(str(error) for error in self._activation_refusals(moment.connection, topic['topic_key'], prepared, moment.now,
                                                                              topic['version'], runnable=True))]

    def window_lineage(self, moment, topic, windows):
        """Return `{activation_id, baseline_state, baseline_window_id}` for each window row of a recent page.

        The baseline is the collected window of the same activation that ends exactly one
        cadence earlier, by the settings that the window itself pins.
        """
        key, lineage = topic['topic_key'], []
        if not self._installed(moment.connection):
            return [{'activation_id': None, 'baseline_state': 'not_periodic', 'baseline_window_id': None} for _ in windows]
        for window in windows:
            own = moment.connection.execute("SELECT activation_id FROM monitoring_poll_occurrences WHERE workspace_id=%s AND topic_key=%s "
                                            "AND state='collected' AND window_id=%s", (self.workspace_id, key, window['id'])).fetchone()
            configuration, end, baseline = window['configuration'], window['window_end'], None
            cadence = configuration.get('cadence_minutes') if isinstance(configuration, dict) else None
            if own and end is not DAMAGED and type(cadence) is int and 1 <= cadence <= 1440:
                baseline = moment.connection.execute("SELECT window_id FROM monitoring_poll_occurrences WHERE workspace_id=%s AND topic_key=%s AND state='collected' "
                                                     "AND window_id IS NOT NULL AND activation_id=%s AND window_end=%s::timestamptz-make_interval(mins=>%s)",
                                                     (self.workspace_id, key, own['activation_id'], end, cadence)).fetchone()
            lineage.append({'activation_id': str(own['activation_id']) if own else None,
                            'baseline_state': 'not_periodic' if not own else 'available' if baseline else 'unavailable',
                            'baseline_window_id': str(baseline['window_id']) if baseline else None})
        return lineage

    def schedule(self, moment, topic):
        """Return `{activations, attempts}` of one topic for a history read: times, states and pinned lengths, source-free.

        The activations are in the order of `activated_at` and then of the ID, with the
        enabled one last. `disabled_at` is the time of the stop when it can be used: it is
        `None` for an enabled activation, an unrecorded stop, a time that is not finite and a
        time before `activated_at`. `cadence_minutes` and `window_minutes` are the stored
        values of the pinned revision, each read alone, and each can be `DAMAGED`.
        """
        if not self._installed(moment.connection):
            return {'activations': [], 'attempts': []}
        cursor, lengths = marked_cursor(moment.connection), "r.document->'cadence_minutes' AS cadence_minutes,r.document->'window_minutes' AS window_minutes "
        activations = cursor.execute('SELECT a.id::text AS activation_id,r.version AS topic_version,a.enabled,a.activated_at,a.next_window_end,'
                                     'CASE WHEN NOT a.enabled AND isfinite(a.disabled_at) AND a.disabled_at>=a.activated_at THEN a.disabled_at END AS disabled_at,' + lengths +
                                     'FROM monitoring_poll_activations a JOIN monitoring_topic_revisions r ON r.id=a.topic_revision_id '
                                     'WHERE a.workspace_id=%s AND a.topic_key=%s ORDER BY a.enabled,a.activated_at,a.id', (self.workspace_id, topic['topic_key'])).fetchall()
        attempts = cursor.execute('SELECT o.id::text AS occurrence_id,o.activation_id::text AS activation_id,r.version AS topic_version,o.window_end,o.state,' + lengths +
                                  'FROM monitoring_poll_occurrences o JOIN monitoring_topic_revisions r ON r.id=o.topic_revision_id '
                                  'WHERE o.workspace_id=%s AND o.topic_key=%s ORDER BY o.window_end', (self.workspace_id, topic['topic_key'])).fetchall()
        return {'activations': activations, 'attempts': attempts}

    def read(self, key, actor):
        """Reopen bounded source-free activation/attempt lineage without runtime credentials."""
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            if connection.execute("SELECT to_regclass('monitoring_poll_activations') AS table_name").fetchone()['table_name'] is None:
                return {'topic_key': key, 'activations': [], 'occurrences': []}
            activations = connection.execute('SELECT * FROM monitoring_poll_activations WHERE workspace_id=%s AND topic_key=%s ORDER BY activated_at DESC,id LIMIT 100', (self.workspace_id, key)).fetchall()
            occurrences = connection.execute('SELECT * FROM monitoring_poll_occurrences WHERE workspace_id=%s AND topic_key=%s ORDER BY window_end DESC LIMIT 100', (self.workspace_id, key)).fetchall()
        def document(row):
            return {k: v.isoformat() if hasattr(v, 'isoformat') else str(v) if isinstance(v, uuid.UUID) else v for k, v in row.items() if k not in ('request_digest', 'disabled_at')}
        return {'topic_key': key, 'activations': [document(a) for a in activations], 'occurrences': [document(o) for o in occurrences]}

    def collected_windows(self, actor, *, after=None, limit=1000):
        """Return one keyset page of collected identities, oldest first, for runtime handlers.

        The result is ``{'windows': [...], 'next': [window_end, window_id] | None}`` in
        ``(window_end, window_id)`` order, strictly after ``after``. Each item has
        ``topic_key``, ``activation_id``, ``topic_revision_id``, ``window_end``,
        ``window_id`` and the same-activation collected predecessor with the greatest
        earlier end (``previous_window_end``/``previous_window_id``, or ``None``).
        Following ``next`` until ``None`` visits every collected window, however many
        exist. Reading writes nothing and needs no credential.
        """
        actor.require_workspace(self.workspace_id)
        require(type(limit) is int and 1 <= limit <= 5000, recent_codes.INVALID_RECENT_X_CAPACITY)
        position = None
        if after is not None:
            try:
                end, window_id = after
                position = (instant(end), str(uuid.UUID(window_id)))
            except (TypeError, ValueError, AttributeError, EvidenceError):
                require(False, recent_codes.INVALID_RECENT_X_WINDOW)
        with self.db.connect() as connection:
            if connection.execute("SELECT to_regclass('monitoring_poll_occurrences') AS table_name").fetchone()['table_name'] is None:
                return {'windows': [], 'next': None}
            rows = connection.execute(
                "SELECT o.topic_key,o.activation_id,o.topic_revision_id,o.window_end,o.window_id,p.window_end AS previous_window_end,"
                "p.window_id AS previous_window_id FROM monitoring_poll_occurrences o LEFT JOIN LATERAL ("
                "SELECT q.window_end,q.window_id FROM monitoring_poll_occurrences q WHERE q.workspace_id=o.workspace_id "
                "AND q.activation_id=o.activation_id AND q.state='collected' AND q.window_id IS NOT NULL AND q.window_end<o.window_end "
                "ORDER BY q.window_end DESC LIMIT 1) p ON true "
                "WHERE o.workspace_id=%s AND o.state='collected' AND o.window_id IS NOT NULL "
                "AND (%s::timestamptz IS NULL OR (o.window_end,o.window_id) > (%s::timestamptz,%s::uuid)) "
                "ORDER BY o.window_end,o.window_id LIMIT %s",
                (self.workspace_id, position and position[0], position and position[0], position and position[1], limit)).fetchall()
        items = [{'topic_key': r['topic_key'], 'activation_id': str(r['activation_id']), 'topic_revision_id': str(r['topic_revision_id']),
                  'window_end': r['window_end'].isoformat(), 'window_id': str(r['window_id']),
                  'previous_window_end': r['previous_window_end'].isoformat() if r['previous_window_end'] else None,
                  'previous_window_id': str(r['previous_window_id']) if r['previous_window_id'] else None} for r in rows]
        last = items[-1] if len(items) == limit else None
        return {'windows': items, 'next': [last['window_end'], last['window_id']] if last else None}

    def next_due(self, actor):
        """Return the earliest instant at which an enabled activation becomes due, or None."""
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            if connection.execute("SELECT to_regclass('monitoring_poll_activations') AS table_name").fetchone()['table_name'] is None:
                return None
            row = connection.execute('SELECT min(next_window_end) AS due FROM monitoring_poll_activations WHERE workspace_id=%s AND enabled',
                                     (self.workspace_id,)).fetchone()
        return (row['due'] + timedelta(seconds=30)).isoformat() if row['due'] else None

    def run_due(self, actor):
        """Attempt one due interval; concurrent workers return busy and losses never reissue.

        A session advisory lock grants one dispatcher per topic and is released on
        disconnect. The committed dispatched state fences restarts after I/O loss.
        Admission and recent save use short transactions; HTTP has none open.
        """
        actor.require_workspace(self.workspace_id)
        require(actor.kind == 'automation' and actor.actor_id in self.workers, polling_codes.MONITORING_POLL_WORKER_REQUIRED)
        with self.db.connect() as connection:
            candidates = marked_cursor(connection).execute('SELECT * FROM monitoring_poll_activations WHERE workspace_id=%s AND enabled AND next_window_end<=%s ORDER BY checked_at NULLS FIRST,next_window_end,topic_key LIMIT 50', (self.workspace_id, self._now() - timedelta(seconds=30))).fetchall()
        if not candidates:
            return {'status': polling_codes.NOT_DUE}
        with self.db.connect() as ownership:
            # Session locks, unlike transaction locks, outlive the admission commit.
            ownership.commit()
            ownership.autocommit = True
            for activation in candidates:
                lock = 'recent-poll:' + self.workspace_id + ':' + activation['topic_key']
                granted = ownership.execute('SELECT pg_try_advisory_lock(hashtext(%s)) AS granted', (lock,)).fetchone()['granted']
                if granted:
                    try:
                        try:
                            return self._run(activation, actor, ownership)
                        except psycopg.Error:
                            return {'status': polling_codes.OWNERSHIP_LOST, 'reason': polling_codes.MONITORING_POLL_SESSION_LOST}
                    finally:
                        if not ownership.closed:
                            try:
                                ownership.execute('SELECT pg_advisory_unlock(hashtext(%s))', (lock,))
                            except psycopg.Error:
                                pass
        return {'status': polling_codes.BUSY}

    def _run(self, activation, actor, ownership):
        key, end = activation['topic_key'], iso(activation['next_window_end'])
        reactivate = {'status': polling_codes.WAITING, 'reason': polling_codes.MONITORING_POLL_REACTIVATION_REQUIRED, 'topic_key': key}
        with ownership.transaction():
            connection = ownership
            connection.execute('UPDATE monitoring_poll_activations SET checked_at=clock_timestamp() WHERE id=%s', (activation['id'],))
            if end is DAMAGED:
                return reactivate
            previous = marked_cursor(connection).execute('SELECT * FROM monitoring_poll_occurrences WHERE workspace_id=%s AND topic_key=%s AND window_end=%s', (self.workspace_id, key, end)).fetchone()
            readable = self.recent.settings_readable_in_transaction(connection, key)
        if previous:
            previous = {k: str(v) if isinstance(v, uuid.UUID) else v for k, v in previous.items()}
        if previous and previous['state'] in {'dispatched', polling_codes.UNCERTAIN, polling_codes.COLLECTED, polling_codes.DISCARDED}:
            if previous['state'] == 'dispatched':
                return self._finish(previous['id'], polling_codes.UNCERTAIN, polling_codes.LIVE_X_RESPONSE_UNAVAILABLE, previous['operation_id'], ownership=ownership)
            return self._result(previous)
        if activation['configuration'] != CONFIGURATION or not readable:
            return reactivate
        reason = self.config.unavailable_reason()
        if reason:
            return {'status': polling_codes.WAITING, 'reason': reason, 'topic_key': key}
        control = self.costs.route_control(ROUTE, actor)
        if not control:
            return {'status': polling_codes.WAITING, 'reason': polling_codes.LIVE_X_COST_CONFIGURATION_REQUIRED, 'topic_key': key}
        try:
            with ownership.transaction():
                connection = ownership
                prepared = self.recent.prepare_collection_in_transaction(connection, key, end, actor, max_new_records=10)
                self.route.validate(prepared, self._now())
                require(prepared['revision_id'] == str(activation['topic_revision_id']), polling_codes.MONITORING_POLL_REACTIVATION_REQUIRED)
                require(prepared['permitted'], recent_codes.RECENT_X_COLLECTION_NOT_PERMITTED)
                current = connection.execute('SELECT * FROM monitoring_poll_activations WHERE id=%s FOR UPDATE', (activation['id'],)).fetchone()
                require(current['enabled'] and current['next_window_end'].isoformat() == end, polling_codes.MONITORING_POLL_AUTHORITY_CHANGED)
                if prepared['existing_window_id']:
                    connection.execute('UPDATE monitoring_poll_activations SET next_window_end=%s WHERE id=%s', (instant(end) + timedelta(minutes=prepared['settings']['cadence_minutes']), activation['id']))
                    return {'status': polling_codes.DUPLICATE, 'window_id': prepared['existing_window_id']}
                count = connection.execute('SELECT count(*) AS n FROM monitoring_poll_occurrences WHERE workspace_id=%s AND topic_key=%s', (self.workspace_id, key)).fetchone()['n']
                require(previous or count < 1000, polling_codes.MONITORING_POLL_OCCURRENCE_LIMIT)
                identity = uuid.UUID(previous['id']) if previous else uuid.uuid4()
                occurrence = connection.execute("INSERT INTO monitoring_poll_occurrences(id,activation_id,workspace_id,topic_key,window_end,topic_revision_id,state,acquisition,initiated_by,actor_kind,recorded_at) VALUES (%s,%s,%s,%s,%s,%s,'prepared','{}',%s,%s,%s) ON CONFLICT (workspace_id,topic_key,window_end) DO UPDATE SET id=monitoring_poll_occurrences.id RETURNING *",
                    (identity, activation['id'], self.workspace_id, key, end, prepared['revision_id'], actor.actor_id, actor.kind, self._now())).fetchone()
                identity = occurrence['id']
                previous = occurrence
        except StateUnreadable:
            return reactivate
        except EvidenceError as error:
            return {'status': polling_codes.WAITING, 'reason': str(error), 'topic_key': key}
        if self.transaction_observer:
            self.transaction_observer('prepared', ownership)
        operation_actor = ActorContext(self.workspace_id, previous['initiated_by'], previous['actor_kind']) if previous else actor
        operation = self.costs.begin_operation(control['scope_id'], operation_actor, request_id='recent-x:' + str(identity), method='x-recent-search-http-v1')
        oid = operation['operation_id']

        @contextmanager
        def transaction(stage):
            with ownership.transaction():
                if self.transaction_observer:
                    self.transaction_observer(stage, ownership)
                yield ownership

        def guard(connection):
            try:
                current = self.recent.prepare_collection_in_transaction(connection, key, end, actor, max_new_records=10)
                reason = (polling_codes.MONITORING_POLL_REACTIVATION_REQUIRED if current['revision_id'] != prepared['revision_id']
                          else recent_codes.RECENT_X_COLLECTION_NOT_PERMITTED if not current['permitted'] else None)
                activation_now = connection.execute('SELECT * FROM monitoring_poll_activations WHERE id=%s FOR UPDATE', (activation['id'],)).fetchone()
                if not activation_now['enabled']:
                    reason = polling_codes.MONITORING_POLL_AUTHORITY_CHANGED
                self.route.validate(current, self._now())
            except StateUnreadable:
                reason = polling_codes.MONITORING_POLL_REACTIVATION_REQUIRED
            except EvidenceError as error:
                reason = str(error)
            if reason is None:
                now = self._now()
                connection.execute('INSERT INTO monitoring_source_cooldowns(route,next_allowed_at) VALUES (%s,%s) ON CONFLICT DO NOTHING', (ROUTE, now))
                quota = connection.execute('SELECT next_allowed_at FROM monitoring_source_cooldowns WHERE route=%s FOR UPDATE', (ROUTE,)).fetchone()
                if now < quota['next_allowed_at']:
                    reason = polling_codes.LIVE_X_SOURCE_COOLDOWN
                else:
                    connection.execute('UPDATE monitoring_source_cooldowns SET next_allowed_at=%s WHERE route=%s', (now + timedelta(seconds=2), ROUTE))
            connection.execute('UPDATE monitoring_poll_occurrences SET state=%s,reason=%s,operation_id=%s,dispatched_by=%s,acquisition=%s WHERE id=%s',
                (polling_codes.WAITING if reason else 'dispatched', reason, oid, actor.actor_id, Jsonb({'route': ROUTE, 'bounds': dict(BOUNDS), 'requests': None, 'bytes_read': None}), identity))
            return reason

        def collect(bound):
            records, acquisition = self.route.collect(prepared, str(identity), self._now())
            acquisition['retrieved_at'] = self._now().isoformat()
            return DeferredProviderResult((records, acquisition))

        adapter = DeferredProviderOperationAdapter(self.costs, control['scope_id'], max_units=control['max_units'])
        try:
            result = adapter.execute(actor, request_id='recent-x:' + str(identity), method='x-recent-search-http-v1', call=collect, operation_actor=operation_actor, dispatch_guard=guard, transaction=transaction)
        except XCollectionError as error:
            return self._finish(identity, polling_codes.UNCERTAIN, str(error), oid, receipt=error.receipt, ownership=ownership)
        if result['status'] != 'executed':
            return self._finish(identity, polling_codes.WAITING if result['status'] == 'refused' else polling_codes.UNCERTAIN, result['reason'], oid, ownership=ownership)
        records, acquisition = result['value']
        try:
            with ownership.transaction():
                connection = ownership
                self.recent.prepare_collection_in_transaction(connection, key, end, actor, max_new_records=10)
                self._apply_cooldown(connection, acquisition)
                active = connection.execute('SELECT enabled FROM monitoring_poll_activations WHERE id=%s FOR UPDATE', (activation['id'],)).fetchone()
                require(active['enabled'], polling_codes.MONITORING_POLL_AUTHORITY_CHANGED)
                require(self._now() - instant(acquisition['retrieved_at']) <= timedelta(seconds=20), polling_codes.LIVE_X_SAVE_DEADLINE)
                saved = self.recent.save_collection_in_transaction(connection, key, end, actor, revision_id=prepared['revision_id'], records=records, acquisition={**acquisition, 'operation_id': oid})
                connection.execute("UPDATE monitoring_poll_occurrences SET state='collected',reason=NULL,operation_id=%s,window_id=%s,acquisition=%s WHERE id=%s", (oid, saved['window_id'], Jsonb(acquisition), identity))
                connection.execute('UPDATE monitoring_poll_activations SET next_window_end=%s WHERE id=%s', (instant(end) + timedelta(minutes=prepared['settings']['cadence_minutes']), activation['id']))
        except StateUnreadable:
            return self._finish(identity, polling_codes.DISCARDED, polling_codes.MONITORING_POLL_REACTIVATION_REQUIRED, oid, receipt=acquisition, ownership=ownership)
        except EvidenceError as error:
            return self._finish(identity, polling_codes.DISCARDED, str(error), oid, receipt=acquisition, ownership=ownership)
        return {'status': polling_codes.COLLECTED, 'window_id': saved['window_id'], 'operation_id': oid, 'occurrence_id': str(identity)}

    def _finish(self, identity, state, reason, oid, *, receipt=None, ownership):
        with ownership.transaction():
            connection = ownership
            self._apply_cooldown(connection, receipt or {})
            connection.execute('UPDATE monitoring_poll_occurrences SET state=%s,reason=%s,operation_id=%s,acquisition=COALESCE(%s,acquisition) WHERE id=%s', (state, reason, oid, Jsonb(receipt) if receipt is not None else None, identity))
        return {'status': state, 'reason': reason, 'operation_id': oid, 'occurrence_id': str(identity)}

    def _apply_cooldown(self, connection, receipt):
        delay = receipt.get('cooldown_seconds', 0)
        if delay:
            connection.execute('UPDATE monitoring_source_cooldowns SET next_allowed_at=GREATEST(next_allowed_at,%s) WHERE route=%s', (self._now() + timedelta(seconds=delay), ROUTE))

    def _result(self, row):
        return {'status': row['state'], 'reason': row['reason'], 'operation_id': row['operation_id'], 'window_id': row['window_id'], 'occurrence_id': row['id']}


def _due(now, end):
    """Return the first instant, not before `now`, at which `run_due` can collect the window that ends at `end`."""
    try:
        return max(now, end + INDEXING_DELAY)
    except OverflowError:
        return end


def _capacity(moment, topic, settings, end, now, *, latest):
    return capacity_refusals(settings, end, now, latest=latest, new_records=NEW_RECORDS,
                             windows=lambda: moment.window_count(topic), observations=moment.observation_count)


def _prepared(moment, topic, settings, end):
    """Return the part of `prepare_collection_in_transaction` that the refusal rules read, without its refusals."""
    try:
        start = end - timedelta(minutes=settings['window_minutes'])
    except OverflowError:
        start = end
    return {'version': topic['version'], 'settings': settings, 'window_start': start.isoformat(), 'window_end': end.isoformat(),
            'permitted': moment.permitted(settings), 'existing_window_id': moment.window_at(topic, end)}


def _attempt(row):
    receipt = row['acquisition']
    return {'occurrence_id': str(row['id']), 'activation_id': str(row['activation_id']), 'window_end': iso(row['window_end']),
            'topic_version': row['topic_version'], 'state': row['state'], 'reason': row['reason'],
            'operation_id': str(row['operation_id']) if row['operation_id'] else None, 'window_id': str(row['window_id']) if row['window_id'] else None,
            **{name: receipt.get(name) if isinstance(receipt, dict) else DAMAGED for name in ('requests', 'bytes_read', 'response_status', 'cooldown_seconds')},
            'recorded_at': iso(row['recorded_at'])}
