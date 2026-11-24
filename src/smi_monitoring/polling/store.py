"""Durable topic authority and one-use periodic source attempts."""

from contextlib import contextmanager
from datetime import timedelta
from pathlib import Path
import uuid

import psycopg
from psycopg.types.json import Jsonb


from smi_costs import UsageAccounting, DeferredProviderOperationAdapter, DeferredProviderResult
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_monitoring.contracts import require
from smi_monitoring.recent.route import fingerprint, instant

from .route import LiveXConfig, XRecentRoute, ROUTE, BOUNDS, XCollectionError
from smi_monitoring.polling import codes as polling_codes
from smi_monitoring.recent import codes as recent_codes

CONFIGURATION = {'route': ROUTE, 'version': 'x-recent-search-v1', 'bounds': BOUNDS, 'query_mode': 'literal-phrase'}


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

    def activate(self, key, actor, *, expected_topic_version, first_window_end, request_id):
        """Record one exact operator activation; process enablement grants no topic authority."""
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
            prepared = self.recent.prepare_collection_in_transaction(connection, key, first_window_end, actor, for_activation=True)
            previous = connection.execute('SELECT * FROM monitoring_poll_activations WHERE workspace_id=%s AND request_id=%s', (self.workspace_id, request_id)).fetchone()
            if previous:
                require(previous['request_digest'] == hashed, polling_codes.MONITORING_POLL_ACTIVATION_CONFLICT)
                return {'activation_id': str(previous['id']), 'status': polling_codes.DUPLICATE}
            require(prepared['version'] == expected_topic_version, recent_codes.MONITORING_TOPIC_VERSION_CONFLICT)
            require(prepared['permitted'], recent_codes.RECENT_X_COLLECTION_NOT_PERMITTED)
            self.route.validate(prepared, self._now(), activation=True)
            active = connection.execute('SELECT 1 FROM monitoring_poll_activations WHERE workspace_id=%s AND topic_key=%s AND enabled', (self.workspace_id, key)).fetchone()
            require(not active, polling_codes.MONITORING_POLL_ALREADY_ACTIVE)
            count = connection.execute('SELECT count(*) AS n FROM monitoring_poll_activations WHERE workspace_id=%s AND topic_key=%s', (self.workspace_id, key)).fetchone()['n']
            require(count < 100, polling_codes.MONITORING_POLL_ACTIVATION_LIMIT)
            identity = uuid.uuid4()
            connection.execute('INSERT INTO monitoring_poll_activations(id,workspace_id,topic_key,topic_revision_id,topic_version,configuration,request_id,request_digest,next_window_end,activated_by,activated_at,enabled) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,true)',
                (identity, self.workspace_id, key, prepared['revision_id'], expected_topic_version, Jsonb(CONFIGURATION), request_id, hashed, end, actor.actor_id, self._now()))
        return {'activation_id': str(identity), 'status': polling_codes.ACTIVATED}

    def deactivate(self, key, actor):
        """Stop future dispatch; an already admitted call keeps its accounting identity."""
        self.recent.require_operator(actor)
        # Acquire recent policy/authority lock first, matching dispatch lock order.
        with self.db.connect() as connection:
            configuration = self.recent.read_topic(key, actor)
            self.recent.read_source_policy_in_transaction(connection, configuration['revisions'][-1]['document']['source_policy_id'], actor)
            connection.execute('UPDATE monitoring_poll_activations SET enabled=false WHERE workspace_id=%s AND topic_key=%s AND enabled', (self.workspace_id, key))
        return {'topic_key': key, 'status': polling_codes.DEACTIVATED}

    def read(self, key, actor):
        """Reopen bounded source-free activation/attempt lineage without runtime credentials."""
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            if connection.execute("SELECT to_regclass('monitoring_poll_activations') AS table_name").fetchone()['table_name'] is None:
                return {'topic_key': key, 'activations': [], 'occurrences': []}
            activations = connection.execute('SELECT * FROM monitoring_poll_activations WHERE workspace_id=%s AND topic_key=%s ORDER BY activated_at DESC,id LIMIT 100', (self.workspace_id, key)).fetchall()
            occurrences = connection.execute('SELECT * FROM monitoring_poll_occurrences WHERE workspace_id=%s AND topic_key=%s ORDER BY window_end DESC LIMIT 100', (self.workspace_id, key)).fetchall()
        def document(row):
            return {k: v.isoformat() if hasattr(v, 'isoformat') else str(v) if isinstance(v, uuid.UUID) else v for k, v in row.items() if k != 'request_digest'}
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
            candidates = connection.execute('SELECT * FROM monitoring_poll_activations WHERE workspace_id=%s AND enabled AND next_window_end<=%s ORDER BY checked_at NULLS FIRST,next_window_end,topic_key LIMIT 50', (self.workspace_id, self._now() - timedelta(seconds=30))).fetchall()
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
        key, end = activation['topic_key'], activation['next_window_end'].isoformat()
        with ownership.transaction():
            connection = ownership
            connection.execute('UPDATE monitoring_poll_activations SET checked_at=clock_timestamp() WHERE id=%s', (activation['id'],))
            previous = connection.execute('SELECT * FROM monitoring_poll_occurrences WHERE workspace_id=%s AND topic_key=%s AND window_end=%s', (self.workspace_id, key, end)).fetchone()
        if previous:
            previous = {k: str(v) if isinstance(v, uuid.UUID) else v for k, v in previous.items()}
        if previous and previous['state'] in {'dispatched', polling_codes.UNCERTAIN, polling_codes.COLLECTED, polling_codes.DISCARDED}:
            if previous['state'] == 'dispatched':
                return self._finish(previous['id'], polling_codes.UNCERTAIN, polling_codes.LIVE_X_RESPONSE_UNAVAILABLE, previous['operation_id'], ownership=ownership)
            return self._result(previous)
        if activation['configuration'] != CONFIGURATION:
            return {'status': polling_codes.WAITING, 'reason': polling_codes.MONITORING_POLL_REACTIVATION_REQUIRED, 'topic_key': key}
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
