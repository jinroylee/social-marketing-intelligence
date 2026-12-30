"""Durable no-reissue claims with exact full-input policy and metered Responses I/O."""

import uuid
from contextlib import nullcontext
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path

from psycopg import sql
from psycopg.types.json import Jsonb

from smi_campaigns.responses import ResponsesRoute, ResponsesTransport, execute_request
from smi_costs import UsageAccounting
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_ingestion.stored_json import DAMAGED, as_text, bounded, marked_cursor
from smi_monitoring.alert_events import SUPPLIED, alert_item, alert_refs, alert_source
from smi_monitoring.contracts import require
from smi_monitoring.recent import RecentMonitoring
from smi_monitoring.recent.documents import iso, recorded_window, window_readable
from smi_monitoring.recent.route import fingerprint, instant
from smi_monitoring.recent.rules import StateUnreadable

from . import codes
from .method import (ControversyThreshold, LIMITS, LIVE_PAGE_VERSION, METHOD_VERSION, METHOD_VERSIONS, context, eligible, method_document,
                     read_judgment, request_document, saturation, significant, validate)
from smi_costs import codes as cost_codes

# The version that the product composition passes. It accepts an X page, for which the receipt time is the upper bound of the
# measurement time of the metrics. An omitted argument gives version 1.
PRODUCT_METHOD_VERSION = LIVE_PAGE_VERSION
MAX_ASSESSMENTS = 5000
MAX_REQUESTS = 20000
_OMITTED = object()
SATURATED_MESSAGE_SUFFIX = ' Counts are lower bounds; more provider results were not collected.'


def _event_facts(assessment: dict) -> dict | None:
    """The value that the notification message states: a supplied sample; None when the finding is not usable now."""
    judgments = assessment['judgments']
    return {'sample': SUPPLIED} if assessment['usable'] and judgments is not DAMAGED and DAMAGED not in judgments else None


_EVENTS = alert_source('monitoring_semantic_alerts', 'monitoring_semantic_assessments')


class SemanticAlerts:
    """Assess one exact window for possible quality controversy, without research authority.

    Trusted configuration selects thresholds and the installed shared model route.
    A committed claim owns at most one call; every retry reopens its first outcome.
    Source-free lineage outlives permanently purged source-dependent judgments.
    """

    def __init__(self, recent: RecentMonitoring, *, threshold: ControversyThreshold | None = None,
                 model_route: ResponsesRoute | None = None, model_transport: ResponsesTransport | None = None,
                 model_credential: str | None = None, clock: Callable[[], datetime] | None = None, method_version=_OMITTED):
        """`method_version` selects `bounded-quality-controversy-v1` (default when omitted)
        or `bounded-quality-controversy-live-page-v1`; any other value, including
        `None`, raises `unsupported_controversy_method_version` before any database
        use. The product composition passes `PRODUCT_METHOD_VERSION`.
        """
        if method_version is _OMITTED:
            method_version = METHOD_VERSION
        require(type(method_version) is str and method_version in METHOD_VERSIONS, codes.UNSUPPORTED_CONTROVERSY_METHOD_VERSION)
        self.method_version = method_version
        self.recent, self.db, self.workspace_id = recent, recent.db, recent.workspace_id
        self.threshold = threshold
        self.model_route, self.model_transport, self.model_credential = model_route, model_transport, model_credential
        self.clock = clock or (lambda: datetime.now(timezone.utc))

    def migrate(self) -> None:
        """Install local semantic claims/alerts after recent evidence and shared costs."""
        self.recent.migrate()
        UsageAccounting(self.db, self.workspace_id).migrate()
        with self.db.connect() as connection:
            connection.execute(Path(__file__).with_name('schema.sql').read_text())

    def _window(self, connection, window_id):
        # The snapshot checks all three permissions and keeps the recent owner's
        # workspace policy lock through the caller's local commit, including admission.
        return self.recent.snapshot(connection).window(window_id)

    def _current(self, connection, window_id, digest):
        window = recorded_window(self._window(connection, window_id))
        return _supported(window) and fingerprint(context(window)) == digest

    def _model_refusal(self):
        return model_refusal(self.model_route, self.model_transport, self.model_credential)

    @property
    def model_ready(self) -> bool:
        """Whether a route, a credential and a matching enabled transport are composed; the check makes no call."""
        return self._model_refusal() is None

    def _count(self, connection, table):
        return connection.execute(sql.SQL('SELECT count(*) AS n FROM {} WHERE workspace_id=%s').format(sql.Identifier(table)), (self.workspace_id,)).fetchone()['n']

    def _assessment_available(self, connection):
        return self._count(connection, 'monitoring_semantic_assessments') < MAX_ASSESSMENTS

    def _request_available(self, connection):
        return self._count(connection, 'monitoring_semantic_requests') < MAX_REQUESTS

    def accepts_assessment(self, moment) -> bool:
        """Return whether `detect_with_disposition` can save a new claim now: threshold, ready model and both row limits."""
        return (self.threshold is not None and self.model_ready and self._assessment_available(moment.connection)
                and self._request_available(moment.connection))

    def detect(self, window_id: str, actor: ActorContext, *, request_id: str) -> dict:
        """Claim one configured assessment, admit one call and finalize against all inputs.

        Complete windows contain at most 20 retained captures. Missing baseline is
        explicit: this method assesses possible mixed positions, never semantic shift.
        Invalid output may consume usage but cannot create an alert or grant authority.
        No PostgreSQL transaction spans the model I/O. A new claim for a window whose
        stored documents cannot be read raises `StateUnreadable` and writes nothing.
        """
        return self._detect(window_id, actor, request_id, require_ready=False)['assessment']

    def detect_with_disposition(self, window_id: str, actor: ActorContext, *, request_id: str) -> dict:
        """Return `{'status': 'assessed' | 'duplicate', 'assessment': <the detect result>}`.

        A model that is not ready refuses a new assessment before the claim, so nothing is
        written and the same request can run after the model is configured. `detect` saves a
        `blocked` claim in that case.
        """
        return self._detect(window_id, actor, request_id, require_ready=True)

    def _detect(self, window_id, actor, request_id, *, require_ready):
        self.recent.require_operator(actor)
        require(self.threshold is not None, codes.CONTROVERSY_THRESHOLD_UNCONFIGURED)
        require(isinstance(request_id, str) and 1 <= len(request_id) <= 200 and '\x00' not in request_id, codes.INVALID_SEMANTIC_REQUEST)
        try:
            window_id = str(uuid.UUID(window_id))
        except (TypeError, ValueError, AttributeError):
            raise EvidenceError(codes.INVALID_MONITORING_WINDOW_ID) from None
        method = method_document(self.threshold, self.method_version)
        config = self.model_route.configuration() if self.model_route is not None else {}
        key = fingerprint({'window': window_id, 'method': method, 'configuration': config})
        request_digest = fingerprint({'assessment': key, 'actor': actor.actor_id, 'kind': actor.kind})
        with self.db.connect() as connection:
            moment = self.recent.snapshot(connection)
            window = recorded_window(moment.window(window_id))
            prior = connection.execute('SELECT * FROM monitoring_semantic_requests WHERE workspace_id=%s AND request_id=%s', (self.workspace_id, request_id)).fetchone()
            if prior:
                require(prior['request_digest'] == request_digest, codes.SEMANTIC_REQUEST_CONFLICT)
                return {'status': 'duplicate', 'assessment': self._text(moment, prior['assessment_id'])}
            row = connection.execute('SELECT id FROM monitoring_semantic_assessments WHERE workspace_id=%s AND assessment_digest=%s', (self.workspace_id, key)).fetchone()
            fresh = row is None
            assessment_id = uuid.uuid4() if fresh else row['id']
            if fresh:
                refusal = self._model_refusal() if require_ready else None
                if refusal is not None:
                    raise EvidenceError(refusal)
                require(self._assessment_available(connection), codes.MONITORING_SEMANTIC_ASSESSMENT_LIMIT)
                if not window_readable(window):
                    raise StateUnreadable
                inputs = context(window)
                connection.execute('INSERT INTO monitoring_semantic_assessments(id,workspace_id,window_id,assessment_digest,method,configuration,input_observation_ids,input_digest,status,outcome,limitations,recorded_by,actor_kind,recorded_at) '
                    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,'in_progress','not_assessable',%s,%s,%s,%s)",
                    (assessment_id, self.workspace_id, window_id, key, Jsonb(method), Jsonb(config),
                     [o['observation_id'] for o in inputs['observations']], fingerprint(inputs),
                     Jsonb(eligible(window, self.method_version) + saturation(window, self.method_version)), actor.actor_id, actor.kind, instant(self.clock().isoformat())))
            require(self._request_available(connection), codes.MONITORING_SEMANTIC_REQUEST_LIMIT)
            connection.execute('INSERT INTO monitoring_semantic_requests(workspace_id,request_id,request_digest,assessment_id) VALUES (%s,%s,%s,%s)',
                (self.workspace_id, request_id, request_digest, assessment_id))
            if not fresh:
                return {'status': 'duplicate', 'assessment': self._text(moment, assessment_id)}
        limitations = eligible(window, self.method_version)
        saturated = bool(saturation(window, self.method_version))
        outcome = {'status': codes.NOT_ASSESSABLE, 'reason': limitations[0] if limitations else None}
        if not limitations:
            try:
                refusal = self._model_refusal()
                if refusal not in (codes.MODEL_ROUTE_UNAVAILABLE, codes.MODEL_CREDENTIAL_UNAVAILABLE):
                    config = self.model_route.document()
                if refusal is not None:
                    raise EvidenceError(refusal)
                request = request_document(self.model_route, inputs)
                require(len(request['input'][0]['content'][0]['text'].encode('utf-8')) <= 131072, codes.SEMANTIC_CONTEXT_BOUND_EXCEEDED)
                with self.db.connect() as connection:
                    connection.execute('UPDATE monitoring_semantic_assessments SET configuration=%s WHERE id=%s', (Jsonb(config), assessment_id))
                def attach(operation_id):
                    with self.db.connect() as connection:
                        connection.execute('UPDATE monitoring_semantic_assessments SET operation_id=%s WHERE id=%s', (operation_id, assessment_id))
                outcome = execute_request(self.model_route, self.model_transport, self.model_credential,
                    UsageAccounting(self.db, self.workspace_id), actor, operation_request='semantic:' + str(assessment_id),
                    method_version=self.method_version, request=request, validate=lambda response: validate(response, inputs), attach_operation=attach,
                    dispatch_guard=lambda connection: None if self._current(connection, window_id, fingerprint(inputs)) else codes.SEMANTIC_SUPPORT_CHANGED_BEFORE_DISPATCH)
            except EvidenceError as error:
                outcome = {'status': refusal_status(str(error)), 'reason': str(error)}
            except Exception:
                outcome = {'status': codes.TRANSPORT_UNCERTAIN, 'reason': codes.MODEL_TRANSPORT_OUTCOME_UNKNOWN}
        with self.db.connect() as connection:
            current = self._current(connection, window_id, fingerprint(inputs))
            row = connection.execute('SELECT support_purged FROM monitoring_semantic_assessments WHERE id=%s FOR UPDATE', (assessment_id,)).fetchone()
            if outcome['status'] == codes.SUCCEEDED and (not current or row['support_purged']):
                outcome = {**outcome, 'status': codes.STALE, 'reason': codes.SEMANTIC_INPUT_SUPPORT_CHANGED, 'judgments': []}
            judgments = outcome.get('judgments', [])
            finding = (codes.POSSIBLE_CONTROVERSY if significant(judgments, inputs, method['configuration']) else codes.NO_SIGNAL) if outcome['status'] == codes.SUCCEEDED else codes.NOT_ASSESSABLE
            if finding == codes.NO_SIGNAL and saturated:
                # Lower-bound counts cannot establish the absence of a signal.
                finding, outcome = codes.NOT_ASSESSABLE, {**outcome, 'reason': codes.COLLECTION_SATURATED}
            connection.execute('UPDATE monitoring_semantic_assessments SET status=%s,outcome=%s,reason=%s,configuration=%s,usage=%s,judgments=%s,support_purged=%s,finished_at=%s WHERE id=%s',
                (outcome['status'], finding, outcome.get('reason'), Jsonb(config), Jsonb(outcome.get('usage')), Jsonb(judgments),
                 row['support_purged'] or not current, instant(self.clock().isoformat()), assessment_id))
            if finding == codes.POSSIBLE_CONTROVERSY:
                connection.execute('INSERT INTO monitoring_semantic_alerts(id,assessment_id,notification_id,created_at) VALUES (%s,%s,%s,%s)',
                    (uuid.uuid4(), assessment_id, uuid.uuid4(), instant(self.clock().isoformat())))
        return {'status': 'assessed', 'assessment': self.read_assessment(str(assessment_id), actor)}

    def _text(self, moment, assessment_id):
        """Return the document of `_read` for the older reads and the English pages: text in place of each damaged value.

        A finding with a judgment that cannot be read is not usable there.
        """
        document = self._read(moment, assessment_id, text_window=True)
        if document['judgments'] is DAMAGED or DAMAGED in document['judgments']:
            document.update(usable=False, judgments=[])
        limitations = document['limitations']
        return as_text({**document, 'limitations': [limitations] if limitations is DAMAGED else limitations})

    def _read(self, moment, assessment_id, *, text_window=False):
        query = ('SELECT a.*,l.id AS alert_id,l.notification_id FROM monitoring_semantic_assessments a LEFT JOIN monitoring_semantic_alerts l ON l.assessment_id=a.id '
                 'WHERE a.id=%s AND a.workspace_id=%s FOR UPDATE OF a')
        row = marked_cursor(moment.connection).execute(query, (assessment_id, self.workspace_id)).fetchone()
        require(row is not None, codes.MONITORING_SEMANTIC_ASSESSMENT_NOT_FOUND)
        window = moment.window(str(row['window_id']))
        # A document that cannot be read supports no finding now, but it is no proof of a lost
        # source: only a loss that the owner can read purges the judgments.
        recorded = recorded_window(window)
        policy_readable = moment.window_facts(str(row['window_id']))['policy_readable']
        inputs = context(recorded) if policy_readable and window_readable(recorded) else None
        current = inputs is not None and _supported(recorded) and fingerprint(inputs) == row['input_digest']
        purged = row['support_purged'] or (policy_readable and window_readable(window) and not current)
        if purged:
            moment.connection.execute("UPDATE monitoring_semantic_assessments SET judgments='[]',support_purged=TRUE WHERE id=%s", (row['id'],))
        method = row['method']
        supported_version = isinstance(method, dict) and bounded(method) and method.get('version') in METHOD_VERSIONS
        usable = row['status'] == codes.SUCCEEDED and current and not purged and supported_version
        judgments = []
        if usable:
            posts = {o['observation_id']: o for o in inputs['observations']}
            judgments = [read_judgment(j, posts) for j in row['judgments']] if isinstance(row['judgments'], list) and bounded(row['judgments']) else DAMAGED
        if text_window:
            window = moment.window(str(row['window_id']), as_text=True)
        # A display grant cannot reveal source values when processing is denied.
        if not all(window['current_permissions'].values()):
            window = {**window, 'observations': [{**o, 'body': None} for o in window['observations']]}
        return {'assessment_id': str(row['id']), 'alert_id': str(row['alert_id']) if row['alert_id'] else None,
            'notification_id': str(row['notification_id']) if row['notification_id'] else None,
            'status': row['status'], 'outcome': row['outcome'], 'reason': row['reason'], 'usable': usable,
            'current_support': 'available' if current else 'unavailable', 'support_purged': purged,
            'judgments': judgments, 'input_observation_ids': [str(i) for i in row['input_observation_ids']],
            'input_digest': row['input_digest'], 'method': row['method'], 'configuration': row['configuration'],
            'comparison': {'baseline_window_id': None, 'change_status': 'not_assessed'},
            'limitations': _limitations(row['limitations'], [*LIMITS, *([] if current and not purged else [codes.SEMANTIC_INPUT_SUPPORT_UNAVAILABLE]),
                                                             *([] if supported_version else [codes.METHOD_VERSION_UNSUPPORTED])]),
            'window': window, 'recorded_by': row['recorded_by'], 'actor_kind': row['actor_kind'],
            'generated_by': {'actor_id': 'monitoring-quality-model', 'kind': 'automation'},
            'operation_id': str(row['operation_id']) if row['operation_id'] else None, 'usage': row['usage'],
            'recorded_at': iso(row['recorded_at']), 'finished_at': iso(row['finished_at'])}

    def read_assessment(self, assessment_id: str, actor: ActorContext) -> dict:
        """Reopen exact historical inputs; any lost input permanently purges judgments."""
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            return self._text(self.recent.snapshot(connection), assessment_id)

    def assessment(self, moment, assessment_id: str) -> dict:
        """Return the `read_assessment` document at the moment of a recent snapshot; `moment.validity()` then covers it."""
        return self._read(moment, assessment_id)

    def newest_for_windows(self, moment, window_ids) -> dict[str, dict]:
        """Return `{window_id: assessment document}` with the newest usable record of each window, else the newest finished one.

        Newest is the latest `recorded_at`, then the greatest ID. Usable is a true `usable`
        with judgments that can be read. A record in progress does not count. A window with no
        finished record, and each window when this optional owner is not installed, has no key.
        """
        if moment.connection.execute("SELECT to_regclass('monitoring_semantic_assessments') AS relation").fetchone()['relation'] is None:
            return {}
        rows = moment.connection.execute('SELECT id,window_id::text AS window_id,status=%s AND NOT support_purged AS candidate FROM monitoring_semantic_assessments '
                                         'WHERE workspace_id=%s AND window_id=ANY(%s::uuid[]) AND status<>%s ORDER BY recorded_at DESC,id DESC',
                                         (codes.SUCCEEDED, self.workspace_id, list(window_ids), codes.IN_PROGRESS)).fetchall()
        newest: dict[str, dict] = {}
        usable = set()
        for row in rows:
            window_id = row['window_id']
            # Only a succeeded record with its judgments can be usable; another one is read only when it is the newest.
            if window_id in usable or window_id in newest and not row['candidate']:
                continue
            document = self._read(moment, row['id'])
            if document['usable'] and document['judgments'] is not DAMAGED and DAMAGED not in document['judgments']:
                newest[window_id] = document
                usable.add(window_id)
            else:
                newest.setdefault(window_id, document)
        return newest

    def page(self, moment, *, topic=None, before=None, limit: int = 25) -> tuple[list[dict], int]:
        """Return one page of the full history, newest first, and the count of the rows that the filter keeps.

        `topic` keeps the assessments whose window belongs to that topic ID. `before` is
        `(position, assessment_id)` of the last row of the page before; each row carries
        its own as `position`.
        """
        values = {'workspace': self.workspace_id, 'topic': topic, 'position': before and before[0], 'id': before and before[1], 'limit': limit}
        cursor = marked_cursor(moment.connection)
        rows = cursor.execute('SELECT a.id,trunc(extract(epoch FROM a.recorded_at)*1000000)::text AS position FROM monitoring_semantic_assessments a '
                              'JOIN monitoring_windows w ON w.id=a.window_id WHERE a.workspace_id=%(workspace)s AND (%(topic)s::uuid IS NULL OR w.topic_id=%(topic)s::uuid) '
                              'AND (%(position)s::text IS NULL OR (trunc(extract(epoch FROM a.recorded_at)*1000000),a.id)<(%(position)s::numeric,%(id)s::uuid)) '
                              'ORDER BY a.recorded_at DESC,a.id DESC LIMIT %(limit)s', values).fetchall()
        count = cursor.execute('SELECT count(*) AS n FROM monitoring_semantic_assessments a JOIN monitoring_windows w ON w.id=a.window_id '
                               'WHERE a.workspace_id=%(workspace)s AND (%(topic)s::uuid IS NULL OR w.topic_id=%(topic)s::uuid)', values).fetchone()['n']
        return [{**self._read(moment, row['id']), 'position': row['position']} for row in rows], count

    def alert_assessment(self, connection, alert_id: str) -> str | None:
        """Return the assessment ID of a retained alert of this workspace as text, or None; read no window, capture or policy."""
        row = connection.execute('SELECT a.id::text AS id FROM monitoring_semantic_assessments a JOIN monitoring_semantic_alerts l ON l.assessment_id=a.id '
                                 'WHERE l.id=%s AND a.workspace_id=%s', (alert_id, self.workspace_id)).fetchone()
        return row and row['id']

    def read_alert(self, alert_id: str, actor: ActorContext, *, connection=None) -> dict:
        """Reopen all actual inputs; caller transactions retain policy locks through commit."""
        actor.require_workspace(self.workspace_id)
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            row = connection.execute('SELECT a.id FROM monitoring_semantic_assessments a JOIN monitoring_semantic_alerts l ON l.assessment_id=a.id WHERE l.id=%s AND a.workspace_id=%s', (alert_id, self.workspace_id)).fetchone()
            require(row is not None, codes.MONITORING_SEMANTIC_ALERT_NOT_FOUND)
            return self._text(self.recent.snapshot(connection), row['id'])

    def history(self, actor: ActorContext) -> list[dict]:
        """List latest 100 exact claims including no-call, invalid and uncertain outcomes."""
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            rows = connection.execute('SELECT id FROM monitoring_semantic_assessments WHERE workspace_id=%s ORDER BY recorded_at DESC,id DESC LIMIT 100', (self.workspace_id,)).fetchall()
            moment = self.recent.snapshot(connection)
            return [self._text(moment, row['id']) for row in rows]

    def notifications(self, actor: ActorContext) -> list[dict]:
        """Compose latest 100 local semantic notifications without copied source wording."""
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            if connection.execute("SELECT to_regclass('monitoring_semantic_alerts') AS relation").fetchone()['relation'] is None:
                return []
            rows = connection.execute('SELECT a.id FROM monitoring_semantic_assessments a JOIN monitoring_semantic_alerts l ON l.assessment_id=a.id WHERE a.workspace_id=%s ORDER BY l.created_at DESC,l.id DESC LIMIT 100', (self.workspace_id,)).fetchall()
            result, moment = [], self.recent.snapshot(connection)
            for row in rows:
                assessment = self._text(moment, row['id'])
                result.append({'notification_id': assessment['notification_id'], 'alert_id': assessment['alert_id'],
                    'kind': 'semantic', 'created_at': assessment['recorded_at'], 'href': '/monitoring/semantic-alerts/' + assessment['alert_id'],
                    'message': ('Provisional automated possible quality-controversy signal in the supplied X sample. No verified controversy or change-over-time claim.'
                        + (SATURATED_MESSAGE_SUFFIX if 'collection_saturated' in assessment['limitations'] else '')
                        if assessment['usable'] else 'Retained semantic X alert. Current derived finding unavailable; original input support was lost.'),
                    'current_support': assessment['current_support']})
            return result

    def event_refs(self, actor, *, before=None, limit):
        """Return `{refs, next_before}`: one page of source-free alert references, newest first; no table gives no reference."""
        return alert_refs(self, _EVENTS, actor, before=before, limit=limit)

    def event_item(self, event_id, actor):
        """Return the inbox item of one notification ID with the facts of its message, or None for an unknown ID."""
        return alert_item(self, _EVENTS, actor, event_id, kind='controversy', href='/monitoring/semantic-alerts/', read=self._read, facts=_event_facts)


def model_refusal(route: ResponsesRoute | None, transport: ResponsesTransport | None, credential: str | None) -> str | None:
    """Return the first reason why a composed model cannot run, or None when it is ready (the readiness rule of both semantic methods).

    The order: `model_route_unavailable` (no route or no transport), `model_credential_unavailable`
    (no credential text, or only white space), `model_transport_classification_mismatch` (the
    execution mode of the transport differs from that of the route), `model_live_disabled` (a
    provider route with a transport that is not enabled). The check makes no call.
    """
    if route is None or transport is None:
        return codes.MODEL_ROUTE_UNAVAILABLE
    if not isinstance(credential, str) or not credential.strip():
        return codes.MODEL_CREDENTIAL_UNAVAILABLE
    if getattr(transport, 'execution_mode', 'simulated') != route.execution_mode:
        return codes.MODEL_TRANSPORT_CLASSIFICATION_MISMATCH
    if route.execution_mode == 'provider' and getattr(transport, 'enabled', False) is not True:
        return codes.MODEL_LIVE_DISABLED
    return None


def refusal_status(code: str) -> str:
    """Return the stored status of a refusal of the metered call: `meter_failure` for a meter failure code of the cost owner, else `blocked`."""
    return codes.METER_FAILURE if code in cost_codes.METER_FAILURE_REASONS else codes.BLOCKED


def _supported(window):
    return window_readable(window) and all(window['current_permissions'].values()) and all(o['body'] is not None for o in window['observations'])


def _limitations(stored, added):
    readable = isinstance(stored, list) and all(isinstance(code, str) for code in stored)
    return sorted({*stored, *added}) if readable else DAMAGED
