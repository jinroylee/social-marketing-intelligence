"""Durable topic revisions, logical collection windows and governed recent copies."""

from contextlib import contextmanager
import re
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from psycopg.types.json import Jsonb

from smi_ingestion.evidence_sets import ActorContext
from smi_ingestion.dependencies import SourceDependencies
from smi_ingestion.evidence import EvidenceError, policy_from_json
from smi_ingestion.stored_json import bounded, marked_cursor
from smi_monitoring.contracts import require

from .route import METRICS, OfflineXRoute, capture_fingerprint, capture_identity, fingerprint, instant, validate_records
from .documents import LIVE_PAGE_LIMITS, OFFLINE_LIMITS
from .rules import (MAX_OBSERVATIONS, MAX_POLICIES, MAX_TOPIC_REVISIONS, MAX_TOPICS, StateUnreadable, TopicVersionConflict,
                    capacity_refusals, policy_allows, policy_readable)
from .snapshot import RecentSnapshot
from smi_monitoring.recent import codes as recent_codes


MAX_WITHDRAWALS = 20000
# The prefix of the request IDs that the M1 screen sends: one request ID, one topic revision in the workspace.
WORKSPACE_REQUEST = 'm1:configure:'


def settings_refusal(settings):
    """Return the code of the first setting rule that `settings` breaks, in the order of `configure`, else None."""
    if not isinstance(settings, dict) or set(settings) != {'query', 'cadence_minutes', 'window_minutes', 'max_records', 'retention_hours', 'source_policy_id'}:
        return recent_codes.INVALID_MONITORING_TOPIC
    if not isinstance(settings['query'], str) or not 1 <= len(settings['query'].strip()) <= 200 or '\x00' in settings['query']:
        return recent_codes.INVALID_MONITORING_TOPIC_QUERY
    for field, low, high, code in (('cadence_minutes', 1, 1440, recent_codes.INVALID_MONITORING_TOPIC_CADENCE_MINUTES),
                                   ('window_minutes', 1, 10080, recent_codes.INVALID_MONITORING_TOPIC_WINDOW_MINUTES),
                                   ('max_records', 1, 100, recent_codes.INVALID_MONITORING_TOPIC_MAX_RECORDS),
                                   ('retention_hours', 1, 720, recent_codes.INVALID_MONITORING_TOPIC_RETENTION_HOURS)):
        if type(settings[field]) is not int or not low <= settings[field] <= high:
            return code
    return None if isinstance(settings['source_policy_id'], str) else recent_codes.INVALID_RECENT_X_POLICY


def settings_readable(document):
    """Return whether a stored settings document is one that `configure` accepts."""
    return bounded(document) and settings_refusal(document) is None


class RecentMonitoring:
    """Own recent evidence and current-policy composition for dependent local reads."""

    def __init__(self, db, workspace_id='local', *, route: OfflineXRoute | None = None,
                 operators: frozenset[str] = frozenset(), clock=None):
        self.db, self.workspace_id, self.route = db, workspace_id, route
        self.operators = operators
        self.clock = clock or (lambda: datetime.now(timezone.utc))

    def migrate(self):
        """Install independently of knowledge/snapshot schemas; preserve existing tables."""
        with self.db.connect() as connection:
            connection.execute(Path(__file__).with_name('schema.sql').read_text())

    def _now(self):
        return instant(self.clock().isoformat())

    def require_operator(self, actor):
        """Require the trusted human operator for bounded monitoring mutations."""
        actor.require_workspace(self.workspace_id)
        require(actor.kind == 'human' and actor.actor_id in self.operators, recent_codes.MONITORING_OPERATOR_REQUIRED)

    def _lock(self, connection):
        connection.execute('SELECT pg_advisory_xact_lock(hashtext(%s))', ('recent-x:' + self.workspace_id,))

    def set_policy(self, document, actor: ActorContext, *, expected_version: int):
        """Set current source permission explicitly; retained copies reconcile synchronously."""
        self.require_operator(actor)
        require(type(expected_version) is int and expected_version >= 0, recent_codes.INVALID_RECENT_X_VERSION)
        require(isinstance(document, dict) and set(document) == {'context_id', 'can_process', 'can_display', 'can_retain', 'expires_at', 'revoked'}, recent_codes.INVALID_RECENT_X_POLICY)
        require(isinstance(document['context_id'], str) and re.fullmatch(r'[A-Za-z0-9_.:-]{1,100}', document['context_id']) is not None, recent_codes.INVALID_RECENT_X_POLICY)
        require(all(type(document[k]) is bool for k in ('can_process', 'can_display', 'can_retain', 'revoked')), recent_codes.INVALID_RECENT_X_POLICY)
        policy = dict(document)
        if policy['expires_at'] is not None:
            policy['expires_at'] = instant(policy['expires_at']).isoformat()
        with self.db.connect() as connection:
            self._lock(connection)
            self._reconcile(connection)
            row = connection.execute('SELECT * FROM monitoring_source_policies WHERE workspace_id=%s AND context_id=%s', (self.workspace_id, policy['context_id'])).fetchone()
            version = row['version'] if row else 0
            if row is None:
                count = connection.execute('SELECT count(*) AS n FROM monitoring_source_policies WHERE workspace_id=%s', (self.workspace_id,)).fetchone()['n']
                require(count < MAX_POLICIES, recent_codes.RECENT_X_POLICY_LIMIT)
            require(version == expected_version, recent_codes.RECENT_X_POLICY_VERSION_CONFLICT)
            connection.execute('INSERT INTO monitoring_source_policies(workspace_id,context_id,version,document,recorded_by,recorded_at) VALUES (%s,%s,%s,%s,%s,%s) '
                               'ON CONFLICT (workspace_id,context_id) DO UPDATE SET version=EXCLUDED.version,document=EXCLUDED.document,recorded_by=EXCLUDED.recorded_by,recorded_at=EXCLUDED.recorded_at',
                               (self.workspace_id, policy['context_id'], version + 1, Jsonb(policy), actor.actor_id, self._now()))
            SourceDependencies().update_policy(connection, 'recent-x:' + self.workspace_id, policy_from_json(policy), now=self._now())
            self._reconcile(connection)
        return {'context_id': policy['context_id'], 'version': version + 1}

    def withdraw(self, native_id, actor):
        """Permanently withdraw a native X post, including future fixture captures."""
        self.require_operator(actor)
        require(isinstance(native_id, str) and re.fullmatch(r'[0-9]{1,24}', native_id), recent_codes.INVALID_RECENT_X_NATIVE_ID)
        with self.db.connect() as connection:
            self._lock(connection)
            known = connection.execute('SELECT 1 FROM monitoring_x_withdrawals WHERE workspace_id=%s AND native_id=%s', (self.workspace_id, native_id)).fetchone()
            count = connection.execute('SELECT count(*) AS n FROM monitoring_x_withdrawals WHERE workspace_id=%s', (self.workspace_id,)).fetchone()['n']
            require(known or count < MAX_WITHDRAWALS, recent_codes.RECENT_X_WITHDRAWAL_LIMIT)
            connection.execute('INSERT INTO monitoring_x_withdrawals(workspace_id,native_id,withdrawn_by,withdrawn_at) VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING', (self.workspace_id, native_id, actor.actor_id, self._now()))
            connection.execute("UPDATE recent_x_observations SET body=NULL,purged_reason='source_withdrawn' WHERE workspace_id=%s AND native_id=%s", (self.workspace_id, native_id))
            SourceDependencies().withdraw(connection, 'recent-x:' + self.workspace_id, native_id)
        return {'native_id': native_id, 'status': 'withdrawn'}

    def _topic(self, connection, key):
        row = connection.execute('SELECT * FROM monitoring_topics WHERE workspace_id=%s AND topic_key=%s', (self.workspace_id, key)).fetchone()
        require(row is not None, recent_codes.MONITORING_TOPIC_NOT_FOUND)
        return row

    def configure(self, key, settings, actor: ActorContext, *, expected_version: int, request_id: str):
        """Save one operator topic revision; stable topic/end identity outlives edits."""
        self.require_operator(actor)
        require(isinstance(key, str) and re.fullmatch(r'[a-z0-9_-]{1,80}', key) is not None, recent_codes.INVALID_MONITORING_TOPIC_KEY)
        require(type(expected_version) is int and expected_version >= 0, recent_codes.INVALID_RECENT_X_VERSION)
        require(isinstance(request_id, str) and 1 <= len(request_id) <= 200, recent_codes.INVALID_RECENT_X_REQUEST)
        refusal = settings_refusal(settings)
        if refusal is not None:
            raise EvidenceError(refusal)
        # An M1 request ID names one command of the workspace, so its digest holds the topic key; other stored digests keep their form.
        workspace_request = request_id.startswith(WORKSPACE_REQUEST)
        hashed = fingerprint({'settings': settings, 'expected_version': expected_version, **({'topic_key': key} if workspace_request else {})})
        with self.db.connect() as connection:
            self._lock(connection)
            row = connection.execute('SELECT * FROM monitoring_topics WHERE workspace_id=%s AND topic_key=%s', (self.workspace_id, key)).fetchone()
            previous = None
            if workspace_request:
                previous = connection.execute('SELECT r.version,r.request_digest,r.recorded_by FROM monitoring_topic_revisions r JOIN monitoring_topics t ON t.id=r.topic_id '
                                              'WHERE t.workspace_id=%s AND r.request_id=%s', (self.workspace_id, request_id)).fetchone()
            elif row:
                previous = connection.execute('SELECT version,request_digest,recorded_by FROM monitoring_topic_revisions WHERE topic_id=%s AND request_id=%s', (row['id'], request_id)).fetchone()
            if previous:
                require(previous['request_digest'] == hashed and previous['recorded_by'] == actor.actor_id, recent_codes.MONITORING_TOPIC_REQUEST_CONFLICT)
                return {'topic_key': key, 'version': previous['version'], 'status': 'duplicate'}
            version = row['version'] if row else 0
            if version != expected_version:
                raise TopicVersionConflict(recent_codes.MONITORING_TOPIC_VERSION_CONFLICT, expected_version, version)
            require(version < MAX_TOPIC_REVISIONS, recent_codes.MONITORING_TOPIC_REVISION_LIMIT)
            require(connection.execute('SELECT 1 FROM monitoring_source_policies WHERE workspace_id=%s AND context_id=%s', (self.workspace_id, settings['source_policy_id'])).fetchone(), recent_codes.MONITORING_SOURCE_POLICY_NOT_FOUND)
            if row is None:
                count = connection.execute('SELECT count(*) AS n FROM monitoring_topics WHERE workspace_id=%s', (self.workspace_id,)).fetchone()['n']
                require(count < MAX_TOPICS, recent_codes.MONITORING_TOPIC_LIMIT)
                topic_id = uuid.uuid4()
                connection.execute('INSERT INTO monitoring_topics(id,workspace_id,topic_key,version) VALUES (%s,%s,%s,1)', (topic_id, self.workspace_id, key))
            else:
                topic_id = row['id']
                connection.execute('UPDATE monitoring_topics SET version=%s WHERE id=%s', (version + 1, topic_id))
            connection.execute('INSERT INTO monitoring_topic_revisions(id,topic_id,version,document,request_id,request_digest,recorded_by,recorded_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)',
                               (uuid.uuid4(), topic_id, version + 1, Jsonb(settings), request_id, hashed, actor.actor_id, self._now()))
        return {'topic_key': key, 'version': version + 1, 'status': 'configured'}

    def _policy(self, connection, context):
        row = marked_cursor(connection).execute('SELECT * FROM monitoring_source_policies WHERE workspace_id=%s AND context_id=%s', (self.workspace_id, context)).fetchone()
        require(row is not None, recent_codes.MONITORING_SOURCE_POLICY_NOT_FOUND)
        return row

    def read_source_policy_in_transaction(self, connection, context_id, actor):
        """Return current original source policy while retaining the workspace lock."""
        actor.require_workspace(self.workspace_id)
        self._lock(connection)
        document = self._policy(connection, context_id)['document']
        if not bounded(document) or not isinstance(document, dict):
            raise StateUnreadable
        return dict(document)

    def _allowed(self, policy, purpose, now=None):
        return policy_allows(policy['document'], policy['context_id'], purpose, now or self._now())

    def _reconcile(self, connection, now=None):
        """Purge expired, withdrawn and denied copies; a policy document that cannot be read purges nothing."""
        SourceDependencies().reconcile(connection, owner_id='recent-x:' + self.workspace_id, now=now or self._now())
        connection.execute("UPDATE recent_x_observations SET body=NULL,purged_reason='retention_expired' WHERE workspace_id=%s AND body IS NOT NULL AND retain_until<=%s", (self.workspace_id, now or self._now()))
        policies = marked_cursor(connection).execute('SELECT context_id,document FROM monitoring_source_policies WHERE workspace_id=%s', (self.workspace_id,)).fetchall()
        for policy in policies:
            if policy_readable(policy['document'], policy['context_id']) and not self._allowed(policy, 'retain', now):
                connection.execute("UPDATE recent_x_observations SET body=NULL,purged_reason='source_retention_unavailable' WHERE workspace_id=%s AND policy_context_id=%s AND body IS NOT NULL", (self.workspace_id, policy['context_id']))

    def snapshot(self, connection, *, reconcile=True):
        """Open one locked read moment in the caller's transaction; see `RecentSnapshot`.

        This is the public port of the workspace lock for the polling, alert and
        semantic owners. `reconcile=False` is for a read that shows no source value.
        """
        return RecentSnapshot(self, connection, reconcile=reconcile)

    def list_topics(self, actor):
        """List at most fifty configured topic keys, independent of scheduled keywords."""
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            rows = connection.execute('SELECT topic_key,version FROM monitoring_topics WHERE workspace_id=%s ORDER BY topic_key', (self.workspace_id,)).fetchall()
        return rows

    def read_topic(self, key, actor):
        """Reopen configuration history and the latest one hundred source-free windows."""
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            self._lock(connection)
            self._reconcile(connection)
            row = self._topic(connection, key)
            revisions = connection.execute('SELECT * FROM monitoring_topic_revisions WHERE topic_id=%s ORDER BY version', (row['id'],)).fetchall()
            windows = connection.execute('SELECT id,window_start,window_end FROM monitoring_windows WHERE topic_id=%s ORDER BY window_end DESC LIMIT 100', (row['id'],)).fetchall()
            policy = self._policy(connection, revisions[-1]['document']['source_policy_id'])['document']
        return {'topic_key': key, 'version': row['version'], 'revisions': [{**r, 'id': str(r['id']), 'topic_id': str(r['topic_id']), 'recorded_at': r['recorded_at'].isoformat()} for r in revisions],
                'source_policy': policy, 'windows': [{**w, 'id': str(w['id']), 'window_start': w['window_start'].isoformat(), 'window_end': w['window_end'].isoformat()} for w in windows]}

    def prepare_collection_in_transaction(self, connection, key, window_end, actor, *, for_activation=False, max_new_records=0):
        """Pin one explicit logical window while retaining current policy through commit.

        Trusted collectors authorize their dispatcher separately. No network I/O may
        occur in this transaction; call again immediately before dispatch and save.
        """
        actor.require_workspace(self.workspace_id)
        require(type(max_new_records) is int and 0 <= max_new_records <= 100, recent_codes.INVALID_RECENT_X_CAPACITY)
        end = instant(window_end)
        self._lock(connection)
        self._reconcile(connection)
        topic = self._topic(connection, key)
        prior = connection.execute('SELECT id FROM monitoring_windows WHERE topic_id=%s AND window_end=%s', (topic['id'], end)).fetchone()
        revision = self.current_revision(connection, topic)
        if revision is None:
            raise StateUnreadable
        settings = revision['document']
        policy = self._policy(connection, settings['source_policy_id'])
        allowed = self._allowed(policy, 'process') and self._allowed(policy, 'retain')
        now = self._now()
        if not prior:
            latest = now + (timedelta(minutes=settings['cadence_minutes']) if for_activation else timedelta(0))
            refusal = next(capacity_refusals(settings, end, now, latest=latest, new_records=max_new_records,
                                             windows=lambda: self.window_count(connection, topic['id']),
                                             observations=lambda: self.observation_count(connection)), None)
            if refusal is not None:
                raise EvidenceError(refusal)
        return {'topic_id': str(topic['id']), 'revision_id': str(revision['id']), 'version': topic['version'], 'settings': settings,
                'window_start': (end - timedelta(minutes=settings['window_minutes'])).isoformat(), 'window_end': end.isoformat(),
                'permitted': allowed, 'policy_version': policy['version'], 'existing_window_id': str(prior['id']) if prior else None}

    def current_revision(self, connection, topic):
        """Return the revision row of the current topic version, or None when its settings cannot be read.

        Settings that name no stored policy cannot be read. The call takes no lock.
        """
        cursor = marked_cursor(connection)
        row = cursor.execute('SELECT * FROM monitoring_topic_revisions WHERE topic_id=%s AND version=%s', (topic['id'], topic['version'])).fetchone()
        if row is None or not settings_readable(row['document']):
            return None
        stored = cursor.execute('SELECT 1 FROM monitoring_source_policies WHERE workspace_id=%s AND context_id=%s', (self.workspace_id, row['document']['source_policy_id'])).fetchone()
        return row if stored else None

    def settings_readable_in_transaction(self, connection, key):
        """Return whether the current settings of the topic can be read; the call takes no lock."""
        return self.current_revision(connection, self._topic(connection, key)) is not None

    @contextmanager
    def moment(self, actor, *, reconcile=True):
        """Open one transaction with one locked `RecentSnapshot`; the other monitoring owners read from the same moment."""
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            yield self.snapshot(connection, reconcile=reconcile)

    def window_count(self, connection, topic_id):
        """Count every window of one topic."""
        return connection.execute('SELECT count(*) AS n FROM monitoring_windows WHERE topic_id=%s', (topic_id,)).fetchone()['n']

    def observation_count(self, connection):
        """Count every retained capture record of the workspace, tombstones included."""
        return connection.execute('SELECT count(*) AS n FROM recent_x_observations WHERE workspace_id=%s', (self.workspace_id,)).fetchone()['n']

    def poll(self, key, window_end, actor, *, expected_version=None, readable=None):
        """Collect one bounded local fixture; retries reopen the original logical window.

        An existing window for the topic and end reopens before any document read and
        before `expected_version`, so it reopens after an edit and outside the end rules.
        With `expected_version` another current topic version raises `TopicVersionConflict`
        and a settings document that cannot be read raises `StateUnreadable`; both write nothing.
        `readable(connection, key)` is the same check for state that another owner keeps
        about the topic; it runs in this transaction, and a false result raises `StateUnreadable`.
        """
        self.require_operator(actor)
        end = instant(window_end)
        with self.db.connect() as connection:
            self._lock(connection)
            self._reconcile(connection)
            existing = connection.execute('SELECT id FROM monitoring_windows WHERE topic_id=%s AND window_end=%s', (self._topic(connection, key)['id'], end)).fetchone()
            if existing:
                return {'status': 'duplicate', 'window_id': str(existing['id'])}
            if readable is not None and not readable(connection, key):
                raise StateUnreadable
            prepared = self.prepare_collection_in_transaction(connection, key, window_end, actor)
            if expected_version is not None and prepared['version'] != expected_version:
                raise TopicVersionConflict(recent_codes.MONITORING_TOPIC_VERSION_CONFLICT, expected_version, prepared['version'])
            require(self.route is not None, recent_codes.RECENT_X_ROUTE_UNAVAILABLE)
            require(prepared['permitted'], recent_codes.RECENT_X_COLLECTION_NOT_PERMITTED)
            records, acquisition = self.route.collect()
            acquisition.update(sampling={'method': 'literal-query-capture-order-v1', 'record_schema': 'offline-x-record-v1',
                                         'file_record_limit': 200, 'file_byte_limit': 262144})
            return self.save_collection_in_transaction(connection, key, window_end, actor, revision_id=prepared['revision_id'], records=records, acquisition=acquisition)

    def save_collection_in_transaction(self, connection, key, window_end, actor, *, revision_id, records, acquisition):
        """Save a trusted bounded response under original revision and current permissions.

        The caller owns commit/rollback and uses the prepare port before external
        dispatch. Acquisition metadata is trusted server input, never HTTP form data.
        No external I/O occurs here; a stale revision or policy denies all new copies.
        """
        prepared = self.prepare_collection_in_transaction(connection, key, window_end, actor)
        if prepared['existing_window_id']:
            return {'status': 'duplicate', 'window_id': prepared['existing_window_id']}
        require(prepared['revision_id'] == revision_id, recent_codes.MONITORING_TOPIC_VERSION_CONFLICT)
        require(prepared['permitted'], recent_codes.RECENT_X_COLLECTION_NOT_PERMITTED)
        records = validate_records(records)
        end, start, now = instant(prepared['window_end']), instant(prepared['window_start']), self._now()
        settings = prepared['settings']
        topic, revision = {'id': prepared['topic_id']}, {'id': revision_id}
        acquisition = {**acquisition, 'policy_context_id': settings['source_policy_id'], 'policy_version': prepared['policy_version'], 'max_records': settings['max_records']}
        for record in records:
            capture = instant(record['captured_at']) if record['captured_at'] else None
            publication = instant(record['published_at']) if record['published_at'] else None
            measurement = instant(record['metric_measured_at']) if record['metric_measured_at'] else None
            require(capture is None or capture <= now and (publication is None or publication <= capture), recent_codes.INVALID_RECENT_X_SOURCE_TIME)
            require(measurement is None or measurement <= now and (capture is None or measurement <= capture), recent_codes.INVALID_RECENT_X_SOURCE_TIME)
        selected, unassessable, withdrawn = [], 0, 0
        withdrawn_ids = {r['native_id'] for r in connection.execute('SELECT native_id FROM monitoring_x_withdrawals WHERE workspace_id=%s', (self.workspace_id,)).fetchall()}
        for record in records:
            if record['native_id'] in withdrawn_ids:
                withdrawn += 1
            elif record['published_at'] is None or record['text'] is None:
                unassessable += 1
            elif start <= instant(record['published_at']) < end and settings['query'].strip().casefold() in record['text'].casefold():
                selected.append(record)
        unique = {}
        for record in selected:
            source_key = capture_identity(record, acquisition.get('response_id'))
            prior_record = unique.get(source_key)
            require(prior_record is None or capture_fingerprint(prior_record) == capture_fingerprint(record), recent_codes.RECENT_X_CAPTURE_CONFLICT)
            unique.setdefault(source_key, record)
        duplicates = len(selected) - len(unique)
        selected = sorted(unique.values(), key=lambda r: (r['native_id'], capture_identity(r, acquisition.get('response_id'))))
        truncated = len(selected) > settings['max_records']
        selected = selected[:settings['max_records']]
        incomplete = withdrawn > 0 or unassessable > 0 or truncated or any(r['captured_at'] is None for r in selected)
        status = acquisition['declared_coverage']
        if status == 'complete' and incomplete:
            status = 'partial'
        coverage = {'collection_status': status, 'market_coverage': 'unknown', 'scanned_records': len(records), 'unassessable_records': unassessable,
                    'duplicate_records': duplicates, 'withdrawn_records': withdrawn, 'record_limit_reached': truncated, 'selected_records': len(selected), 'query': settings['query'],
                    'field_coverage': 'not_assessable' if not selected else 'partial' if any(r['captured_at'] is None or r['metric_measured_at'] is None or set(r['metrics']) != set(METRICS) for r in selected) else 'complete',
                    'publication_from': start.isoformat(), 'publication_before': end.isoformat(), 'baseline': None,
                    'limits': OFFLINE_LIMITS if acquisition['synthetic'] else LIVE_PAGE_LIMITS}
        window_id = uuid.uuid4()
        connection.execute('INSERT INTO monitoring_windows(id,topic_id,revision_id,window_start,window_end,coverage,acquisition,collected_by,imported_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                           (window_id, topic['id'], revision['id'], start, end, Jsonb(coverage), Jsonb(acquisition), actor.actor_id, now))
        for record in selected:
            original = connection.execute('SELECT * FROM recent_x_observations WHERE workspace_id=%s AND capture_key=%s', (self.workspace_id, capture_identity(record, acquisition.get('response_id')))).fetchone()
            hashed = capture_fingerprint(record)
            retain_until = min(now, instant(record['captured_at'])) + timedelta(hours=settings['retention_hours']) if record['captured_at'] else now + timedelta(hours=settings['retention_hours'])
            if original:
                require(original['capture_digest'] == hashed and original['policy_context_id'] == settings['source_policy_id'], recent_codes.RECENT_X_CAPTURE_CONFLICT)
                observation_id = original['id']
                connection.execute('UPDATE recent_x_observations SET retain_until=LEAST(retain_until,%s) WHERE id=%s', (retain_until, observation_id))
                SourceDependencies().shorten(connection, 'recent-x:' + self.workspace_id, str(observation_id), retain_until, now=now)
            else:
                require(self.observation_count(connection) < MAX_OBSERVATIONS, recent_codes.RECENT_X_OBSERVATION_LIMIT)
                observation_id = uuid.uuid4()
                body = {'text': record['text'], 'metrics': record['metrics']}
                connection.execute('INSERT INTO recent_x_observations(id,workspace_id,capture_id,native_id,source_reference,capture_key,capture_digest,acquisition,missing_fields,policy_context_id,captured_at,published_at,metric_measured_at,imported_at,retain_until,body) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                                   (observation_id, self.workspace_id, record['capture_id'], record['native_id'], 'https://x.com/i/status/' + record['native_id'], capture_identity(record, acquisition.get('response_id')), hashed, Jsonb(acquisition), Jsonb([k for k in ('captured_at', 'published_at', 'metric_measured_at') if record[k] is None] + [k for k in METRICS if k not in record['metrics']]), settings['source_policy_id'], record['captured_at'], record['published_at'], record['metric_measured_at'], now, retain_until, Jsonb(body)))
            connection.execute('INSERT INTO monitoring_window_members(window_id,observation_id) VALUES (%s,%s) ON CONFLICT DO NOTHING', (window_id, observation_id))
        self._reconcile(connection)
        return {'status': 'collected', 'window_id': str(window_id)}

    def read_observation(self, observation_id, actor, *, purpose='display'):
        """Reopen a single retained capture under current process/display/retention policy."""
        actor.require_workspace(self.workspace_id)
        require(purpose in {'display', 'process'}, recent_codes.INVALID_EVIDENCE_PURPOSE)
        with self.db.connect() as connection:
            return self.snapshot(connection).capture(observation_id, purpose, as_text=True)

    def read_window(self, window_id, actor, *, purpose='display'):
        """Read original membership under current policy, never replacement evidence."""
        with self.db.connect() as connection:
            return self.read_window_in_transaction(connection, window_id, actor, purpose=purpose)

    def read_window_in_transaction(self, connection, window_id, actor, *, purpose='display'):
        """Hold current policy stable through a caller's local PostgreSQL commit.

        The result also projects the stored live receipt as `collection_saturated`,
        `metrics_retrieved_at` and `retrieval_bound_seconds` (`None` = unrecorded,
        always `None` for offline windows); see `sample.receipt_projection`. A stored
        value that Python cannot hold is its text, for example the digits of a very
        long integer.

        The caller supplies a connection from this database and owns commit/rollback.
        The workspace lock and reconciliation remain owned here. Perform no external
        I/O while holding this transaction; use this for atomic dependent local saves.
        """
        actor.require_workspace(self.workspace_id)
        require(purpose in {'display', 'process'}, recent_codes.INVALID_EVIDENCE_PURPOSE)
        return self.snapshot(connection).window(window_id, purpose, as_text=True)

    def timeline(self, key, actor, *, limit=50, offset=0, purpose='display'):
        """Return bounded distinct source captures; repeated membership is not new freshness."""
        actor.require_workspace(self.workspace_id)
        require(type(limit) is int and 1 <= limit <= 100 and type(offset) is int and 0 <= offset <= MAX_OBSERVATIONS, recent_codes.INVALID_RECENT_X_PAGE)
        require(purpose in {'display', 'process'}, recent_codes.INVALID_EVIDENCE_PURPOSE)
        with self.db.connect() as connection:
            moment = self.snapshot(connection)
            rows = moment.captures(moment.topic(key), offset=offset, limit=limit + 1, purpose=purpose, as_text=True)
        return {'topic_key': key, 'observations': rows[:limit], 'has_more': len(rows) > limit, 'limit': limit, 'offset': offset}
