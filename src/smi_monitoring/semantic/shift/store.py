"""The owner of the provisional coded negative share shift (S24): claims, one metered call, finalization and governed reads.

`SemanticShift` follows the steps of the controversy owner `SemanticAlerts`: it commits a
source-free claim, admits at most one model call through the shared Responses and cost owners,
and finalizes under the workspace policy lock of the recent owner. Its tables hold no source
text, quote, native ID, count, share or change value; each read computes the summaries and the
comparison again from the stored judgments, the pinned definition and the governed windows.
No function here reads the system time: the clock is the public clock of the recent owner.
"""

from __future__ import annotations

import json
import re
import uuid
from collections.abc import Callable
from contextlib import nullcontext
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any, cast

from psycopg import sql
from psycopg.types.json import Jsonb

from smi_campaigns.responses import ResponsesRoute, ResponsesTransport, execute_request
from smi_costs import UsageAccounting
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_ingestion.stored_json import DAMAGED, as_text, bounded, marked_cursor
from smi_monitoring.alert_events import alert_item, alert_refs, alert_source, sample
from smi_monitoring.alerts import codes as volume_codes
from smi_monitoring.contracts import require
from smi_monitoring.recent import RecentMonitoring
from smi_monitoring.recent.documents import iso, recorded_window
from smi_monitoring.recent.route import fingerprint, instant
from smi_monitoring.recent.rules import StateUnreadable
from smi_monitoring.semantic import codes as semantic_codes
from smi_monitoring.semantic import store as semantic_store

from . import codes, validator
from .method import (SemanticShiftDefinition, context_fits, eligibility, evaluate, input_digest, member_ids, method_document, model_input,
                     output_document, request_document, shift_damaged, stored_definition, summary, window_inputs)

__all__ = ['MAX_ASSESSMENTS', 'MAX_REQUESTS', 'TABLES', 'SemanticShift', 'message']

MAX_ASSESSMENTS = 5000
MAX_REQUESTS = 20000
MAX_NOTIFICATIONS = 100
TABLES = ('monitoring_semantic_shift_assessments', 'monitoring_semantic_shift_requests', 'monitoring_semantic_shift_alerts')
GENERATED_BY = {'actor_id': 'monitoring-shift-model', 'kind': 'automation'}
OPERATION_PREFIX = 'semantic-shift:'
# The four fixed notification sentences of AC9, in the order in which they apply.
LOST_SENTENCE = 'Retained semantic shift X alert. Current derived finding unavailable; original input support was lost.'
UNREADABLE_SENTENCE = 'Retained semantic shift X alert. Current derived finding cannot be read.'
SYNTHETIC_SENTENCE = ('Synthetic sample: provisional coded negative share {word} from {b}% ({nb}/{rb} posts) to {d}% ({nd}/{rd} posts). '
                      'Not verified public opinion. Market coverage is unknown.')
SUPPLIED_SENTENCE = ('Supplied X sample: provisional coded negative share {word} from {b}% ({nb}/{rb} posts) to {d}% ({nd}/{rd} posts). '
                     'Not verified public opinion. Market coverage is unknown.')
_WORDS = {codes.INCREASE: 'increased', codes.DECREASE: 'decreased'}
_OMITTED = object()
_DIGEST = re.compile(r'[0-9a-f]{64}')
_STORED_KEYS = frozenset({'observation_id', 'code', 'language', 'start', 'end'})
# The support of the inputs of one assessment now (AC8): a readable loss purges; damage purges nothing.
_AVAILABLE, _LOST, _DAMAGED = 'available', 'lost', 'damaged'
# The point states of S21 (`smi_monitoring.history.codes`), as this owner gives them.
_POINT_STATES = {codes.NOT_ASSESSED: 'not_assessed', codes.ASSESSED: 'available', codes.NOT_ASSESSABLE: 'not_assessable', codes.WITHHELD: 'withheld'}


def _uuid(value: Any) -> str | None:
    try:
        return str(uuid.UUID(value))
    except (ValueError, TypeError, AttributeError):
        return None


def _ids(value: Any) -> list | None:
    """Return a stored UUID list as text, None for NULL; a NULL member stays None."""
    if not isinstance(value, list):
        return None
    return [None if item is None else str(item) for item in value]


def _supported(window: dict) -> bool:
    """Whether the window has display, process and retain permission now and each member has its retained body."""
    return all(window['current_permissions'].values()) and all(o['body'] is not None for o in window['observations'])


def _limitations(stored: Any, computed: list[str]) -> Any:
    readable = isinstance(stored, list) and bounded(stored) and all(isinstance(code, str) for code in stored)
    return sorted({*stored, *computed}) if readable else DAMAGED


def _document(value: Any, *, nullable: bool = False) -> Any:
    """Return a stored JSON object, None when `nullable` allows it, else `DAMAGED`."""
    if value is None and nullable:
        return None
    return value if isinstance(value, dict) and bounded(value) else DAMAGED


def _validation(value: Any) -> Any:
    """Return a stored validation `{version, checks}` with the five checks and their closed states, else `DAMAGED`."""
    if not (isinstance(value, dict) and bounded(value) and set(value) == {'version', 'checks'} and isinstance(value['version'], str)):
        return DAMAGED
    checks = value['checks']
    if not (isinstance(checks, dict) and set(checks) == set(codes.VALIDATION_CHECKS)
            and all(isinstance(state, str) and state in codes.CHECK_STATES for state in checks.values())):
        return DAMAGED
    return value


def _read_judgment(judgment: Any, members: dict[str, tuple[str, str, str]]) -> Any:
    """Return a stored judgment with `window`, `native_id` and `excerpt`, or `DAMAGED` when it does not fit its input or its closed sets."""
    if not isinstance(judgment, dict) or set(judgment) != _STORED_KEYS:
        return DAMAGED
    identity, code, language, start, end = (judgment[key] for key in ('observation_id', 'code', 'language', 'start', 'end'))
    member = members.get(identity) if isinstance(identity, str) else None
    if (member is None or not isinstance(code, str) or code not in codes.ATTITUDE_CODES
            or not isinstance(language, str) or language not in codes.POST_LANGUAGES):
        return DAMAGED
    role, native, text = member
    if code in codes.SPAN_CODES:
        if not (type(start) is int and type(end) is int and 0 <= start < end <= len(text) and end - start <= validator.MAX_SPAN):
            return DAMAGED
        excerpt = text[start:end]
    elif start is None and end is None:
        excerpt = None
    else:
        return DAMAGED
    return {**judgment, 'window': role, 'native_id': native, 'excerpt': excerpt}


def _coding(judgments: list[dict], inputs: dict[str, list[dict] | None]) -> dict[str, dict | None]:
    """Return the summary of each coded window: the judgments of its members over its inputs; None for no window."""
    result: dict[str, dict | None] = {}
    for role, members in inputs.items():
        if members is None:
            result[role] = None
            continue
        own = {o['observation_id'] for o in members}
        result[role] = summary([j for j in judgments if j['observation_id'] in own], members)
    return result


def message(assessment: dict) -> str:
    """Return the fixed English notification sentence of one assessment document (AC9): the first sentence that applies."""
    if assessment['support_purged']:
        return LOST_SENTENCE
    comparison = assessment['comparison']
    if not assessment['usable'] or comparison['state'] != codes.ASSESSED:
        return UNREADABLE_SENTENCE
    baseline, detection = assessment['coding'][codes.BASELINE], assessment['coding'][codes.DETECTION]
    values = {'word': _WORDS[comparison['direction']], 'b': json.dumps(baseline['negative_share']), 'nb': baseline[codes.NEGATIVE],
              'rb': baseline['resolved'], 'd': json.dumps(detection['negative_share']), 'nd': detection[codes.NEGATIVE], 'rd': detection['resolved']}
    synthetic = assessment['windows'][codes.DETECTION]['acquisition'].get('synthetic') is True
    if assessment['method']['version'] == codes.V1 or synthetic:
        return SYNTHETIC_SENTENCE.format(**values)
    return SUPPLIED_SENTENCE.format(**values)


def _point_comparison(assessment: dict) -> dict[str, Any]:
    """Return the history point comparison `{state, outcome, assessment_id, baseline_window_id}` of one assessment document (AC12)."""
    comparison = assessment['comparison']
    state = _POINT_STATES[comparison['state']]
    outcome = assessment['outcome'] if state in ('available', 'not_assessable') else None
    baseline = comparison['baseline_window_id'] if state != 'not_assessed' else None
    return {'state': state, 'outcome': outcome, 'assessment_id': assessment['assessment_id'], 'baseline_window_id': baseline}


def _null_point(reason: str, *, assessment_id: str | None = None, comparison: dict | None = None) -> dict[str, Any]:
    return {'value': None, 'unit': 'percent', 'bound': None, 'numerator': None, 'denominator': None, 'support_ids': [],
            'measurement_age_seconds': None, 'reason': reason, 'assessment_id': assessment_id,
            'comparison': comparison or {'state': 'not_assessed', 'outcome': None, 'assessment_id': None, 'baseline_window_id': None}}


def _event_facts(assessment: dict) -> dict[str, Any] | None:
    """The values that `message` states, as keys (S29); None when it states no value."""
    comparison = assessment['comparison']
    if assessment['support_purged'] or not assessment['usable'] or comparison['state'] != codes.ASSESSED:
        return None
    baseline, detection = assessment['coding'][codes.BASELINE], assessment['coding'][codes.DETECTION]
    synthetic = assessment['method']['version'] == codes.V1 or assessment['windows'][codes.DETECTION]['acquisition'].get('synthetic') is True
    return {'sample': sample(synthetic), 'direction': comparison['direction'],
            'baseline_share': baseline['negative_share'], 'detection_share': detection['negative_share'],
            'baseline_negative': baseline[codes.NEGATIVE], 'baseline_valid': baseline['resolved'],
            'detection_negative': detection[codes.NEGATIVE], 'detection_valid': detection['resolved']}


_EVENTS = alert_source('monitoring_semantic_shift_alerts', 'monitoring_semantic_shift_assessments')


class SemanticShift:
    """Assess a provisional semantic shift between a detection window and an optional comparable baseline window.

    Only the human monitoring operator starts an assessment; it makes at most one model call, which
    codes both windows together (or the detection window alone) with no window role. Each later
    request for the same pair, method and model configuration returns the saved assessment. A
    readable loss of one input permanently clears every stored judgment; damage clears nothing.
    """

    def __init__(self, recent: RecentMonitoring, *, definition: SemanticShiftDefinition | None = None, model_route: ResponsesRoute | None = None,
                 model_transport: ResponsesTransport | None = None, model_credential: str | None = None,
                 clock: Callable[[], datetime] | None = None, method_version: Any = _OMITTED):
        """`definition` None leaves the owner unconfigured. `method_version` is `V1` (when omitted) or `LIVE_PAGE`; any other
        value, `None` included, raises `unsupported_semantic_shift_method_version` before any database use. An omitted
        `clock` is the public clock of `recent`. No value comes from a request.
        """
        if method_version is _OMITTED:
            method_version = codes.V1
        require(type(method_version) is str and method_version in codes.METHOD_VERSIONS, codes.UNSUPPORTED_SEMANTIC_SHIFT_METHOD_VERSION)
        require(definition is None or isinstance(definition, SemanticShiftDefinition), codes.INVALID_SEMANTIC_SHIFT_DEFINITION)
        self.method_version: str = method_version
        self.definition = definition
        self.recent, self.db, self.workspace_id = recent, recent.db, recent.workspace_id
        self.model_route, self.model_transport, self.model_credential = model_route, model_transport, model_credential
        self.clock = clock if clock is not None else recent.clock

    def migrate(self) -> None:
        """Add the three shift tables after the recent and cost schemas; existing tables and rows stay, and a second call changes nothing."""
        self.recent.migrate()
        UsageAccounting(self.db, self.workspace_id).migrate()
        with self.db.connect() as connection:
            connection.execute(Path(__file__).with_name('schema.sql').read_text())

    # Configuration and limits.

    def _model_refusal(self) -> str | None:
        return semantic_store.model_refusal(self.model_route, self.model_transport, self.model_credential)

    @property
    def model_ready(self) -> bool:
        """Whether a route, a credential and a matching enabled transport are composed (the readiness rule of both semantic methods); no call."""
        return self._model_refusal() is None

    @staticmethod
    def _installed(connection) -> bool:
        # A database migrated before S24 has no shift table, and a read runs no DDL (AC3).
        rows = connection.execute('SELECT to_regclass(t) IS NOT NULL AS present FROM unnest(%s::text[]) t', (list(TABLES),)).fetchall()
        return all(row['present'] for row in rows)

    def _count(self, connection, table: str) -> int:
        return connection.execute(sql.SQL('SELECT count(*) AS n FROM {} WHERE workspace_id=%s').format(sql.Identifier(table)), (self.workspace_id,)).fetchone()['n']

    def _assessment_available(self, connection) -> bool:
        return self._count(connection, TABLES[0]) < MAX_ASSESSMENTS

    def _request_available(self, connection) -> bool:
        return self._count(connection, TABLES[1]) < MAX_REQUESTS

    def accepts_assessment(self, moment) -> bool:
        """Return whether `assess` can save a new assessment now: a definition, a ready model, the tables and both row limits."""
        connection = moment.connection
        return (self.definition is not None and self.model_ready and self._installed(connection)
                and self._assessment_available(connection) and self._request_available(connection))

    # The command.

    def assess(self, detection_window_id, baseline_window_id, actor: ActorContext, *, request_id) -> dict[str, Any]:
        """Assess a pair, or the detection window alone when `baseline_window_id` is None; return the `assessment` document."""
        return self.assess_with_disposition(detection_window_id, baseline_window_id, actor, request_id=request_id)['assessment']

    def assess_with_disposition(self, detection_window_id, baseline_window_id, actor: ActorContext, *, request_id) -> dict[str, Any]:
        """Return `{'status': 'assessed' | 'duplicate', 'assessment': <the assessment document>}` (AC3).

        The checks run in this order: the actor (`monitoring_operator_required`); the definition
        (`semantic_shift_definition_unconfigured`); the request ID (`invalid_semantic_request`) and the
        window IDs (`invalid_monitoring_window_id`); the workspace lock; the read of each window
        (`monitoring_window_not_found`); the saved request (`semantic_request_conflict` or `duplicate`);
        the saved assessment digest (`duplicate`); model readiness; `monitoring_semantic_assessment_limit`;
        a damaged window (`StateUnreadable`); the claim; `monitoring_semantic_request_limit`; the request.
        A refusal writes no row. The claim commits before the model call, and no transaction spans it.
        A database failure in the finalization raises, and the claim stays `in_progress`.
        """
        self.recent.require_operator(actor)
        definition = self.definition
        if definition is None:
            raise EvidenceError(codes.SEMANTIC_SHIFT_DEFINITION_UNCONFIGURED)
        require(isinstance(request_id, str) and 1 <= len(request_id) <= 200 and '\x00' not in request_id, semantic_codes.INVALID_SEMANTIC_REQUEST)
        detection = _uuid(detection_window_id)
        baseline = None if baseline_window_id is None else _uuid(baseline_window_id)
        require(detection is not None and (baseline_window_id is None or baseline is not None), semantic_codes.INVALID_MONITORING_WINDOW_ID)
        method = method_document(definition, self.method_version)
        configuration = asdict(self.model_route) if self.model_route is not None else {}
        key = fingerprint({'detection': detection, 'baseline': baseline, 'method': method, 'configuration': configuration})
        request_digest = fingerprint({'assessment': key, 'actor': actor.actor_id, 'kind': actor.kind})
        call = None
        with self.db.connect() as connection:
            # The snapshot takes the workspace policy lock of the recent owner until this commit.
            moment = self.recent.snapshot(connection)
            windows = {codes.DETECTION: moment.window(detection, 'process'), codes.BASELINE: baseline and moment.window(baseline, 'process')}
            prior = connection.execute('SELECT request_digest,assessment_id FROM monitoring_semantic_shift_requests WHERE workspace_id=%s AND request_id=%s',
                                       (self.workspace_id, request_id)).fetchone()
            if prior:
                require(prior['request_digest'] == request_digest, semantic_codes.SEMANTIC_REQUEST_CONFLICT)
                return {'status': 'duplicate', 'assessment': self._read(moment, prior['assessment_id'])}
            row = connection.execute('SELECT id FROM monitoring_semantic_shift_assessments WHERE workspace_id=%s AND assessment_digest=%s',
                                     (self.workspace_id, key)).fetchone()
            if row:
                assessment_id = row['id']
            else:
                refusal = self._model_refusal()
                if refusal is not None:
                    raise EvidenceError(refusal)
                require(self._assessment_available(connection), semantic_codes.MONITORING_SEMANTIC_ASSESSMENT_LIMIT)
                if any(window is not None and shift_damaged(window, moment.policy) for window in windows.values()):
                    raise StateUnreadable
                assessment_id = uuid.uuid4()
                call = self._claim(connection, assessment_id, windows, key, method, configuration, actor)
            require(self._request_available(connection), semantic_codes.MONITORING_SEMANTIC_REQUEST_LIMIT)
            connection.execute('INSERT INTO monitoring_semantic_shift_requests(workspace_id,request_id,request_digest,assessment_id) VALUES (%s,%s,%s,%s)',
                               (self.workspace_id, request_id, request_digest, assessment_id))
            if row:
                return {'status': 'duplicate', 'assessment': self._read(moment, assessment_id)}
        if call is not None:
            self._execute(assessment_id, actor, definition, call)
        with self.db.connect() as connection:
            return {'status': 'assessed', 'assessment': self._read(self.recent.snapshot(connection), assessment_id)}

    def _claim(self, connection, assessment_id, windows: dict, key: str, method: dict, configuration: dict, actor: ActorContext) -> dict | None:
        """Insert the claim of a new assessment; return what the call needs, or None when no call follows.

        With a limitation of AC4 (other than `baseline_missing` alone) the row is final at once:
        `not_assessable` with the sorted limitations. A model input above the context bound is final
        at once too: `blocked` with `semantic_context_bound_exceeded`. Else the row is `in_progress`.
        """
        recorded = {role: window and recorded_window(window) for role, window in windows.items()}
        detection, baseline = recorded[codes.DETECTION], recorded[codes.BASELINE]
        found = eligibility(detection, baseline, self.method_version)
        checks = dict.fromkeys(codes.OUTPUT_CHECKS, codes.NOT_RUN)
        checks['baseline'] = codes.NOT_RUN if baseline is None else codes.FAILED if found else codes.PASSED
        digest = input_digest(detection, baseline)
        ids = {role: window and member_ids(window) for role, window in recorded.items()}
        status, reason, document = codes.NOT_ASSESSABLE, None, None
        if not found or found == [volume_codes.BASELINE_MISSING]:
            document = model_input(detection, baseline)
            status, reason = (semantic_codes.IN_PROGRESS, None) if context_fits(document) else (semantic_codes.BLOCKED, semantic_codes.SEMANTIC_CONTEXT_BOUND_EXCEEDED)
        limitations = sorted({*codes.METHOD_LIMITATIONS, *found})
        now = instant(self.clock().isoformat())
        connection.execute(
            'INSERT INTO monitoring_semantic_shift_assessments(id,workspace_id,detection_window_id,baseline_window_id,assessment_digest,method,configuration,'
            'detection_input_ids,baseline_input_ids,input_digest,status,outcome,reason,limitations,validation,recorded_by,actor_kind,recorded_at,finished_at) '
            'VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',
            (assessment_id, self.workspace_id, detection['window_id'], baseline and baseline['window_id'], key, Jsonb(method), Jsonb(configuration),
             ids[codes.DETECTION], ids[codes.BASELINE], digest, status, codes.NOT_ASSESSABLE, reason, Jsonb(limitations),
             Jsonb({'version': validator.VERSION, 'checks': checks}), actor.actor_id, actor.kind, now,
             None if status == semantic_codes.IN_PROGRESS else now))
        if status != semantic_codes.IN_PROGRESS:
            return None
        inputs = {role: window_inputs(window) if window is not None else None for role, window in recorded.items()}
        return {'document': document, 'inputs': inputs, 'digest': digest, 'ids': ids, 'checks': checks, 'limitations': limitations,
                'windows': {role: window and window['window_id'] for role, window in recorded.items()}}

    def _execute(self, assessment_id, actor: ActorContext, definition: SemanticShiftDefinition, call: dict) -> None:
        """Admit and make the one model call of a claim, then finalize it under the workspace policy lock (AC5, AC6)."""
        observations = call['document']['observations']

        def attach(operation_id):
            with self.db.connect() as connection:
                connection.execute('UPDATE monitoring_semantic_shift_assessments SET operation_id=%s WHERE id=%s', (operation_id, assessment_id))

        def guard(connection):
            # The dispatch guard reads both windows again inside the admission transaction and keeps the policy lock through its commit.
            state = self._support(self.recent.snapshot(connection), call['windows'], call['digest'], call['ids'])
            return None if state == _AVAILABLE else semantic_codes.SEMANTIC_SUPPORT_CHANGED_BEFORE_DISPATCH

        try:
            refusal = self._model_refusal()
            if refusal is not None:
                raise EvidenceError(refusal)
            # A ready model has a route, a transport and a credential.
            route, transport, credential = cast(ResponsesRoute, self.model_route), cast(ResponsesTransport, self.model_transport), cast(str, self.model_credential)
            route.document()
            result = execute_request(route, transport, credential, UsageAccounting(self.db, self.workspace_id), actor,
                                     operation_request=OPERATION_PREFIX + str(assessment_id), method_version=self.method_version,
                                     request=request_document(route, call['document']), validate=lambda response: _validated(response, observations),
                                     attach_operation=attach, dispatch_guard=guard)
        except EvidenceError as error:
            result = {'status': semantic_store.refusal_status(str(error)), 'reason': str(error)}
        except Exception:
            result = {'status': semantic_codes.TRANSPORT_UNCERTAIN, 'reason': semantic_codes.MODEL_TRANSPORT_OUTCOME_UNKNOWN}
        self._finalize(assessment_id, definition, call, result)

    def _finalize(self, assessment_id, definition: SemanticShiftDefinition, call: dict, result: dict) -> None:
        with self.db.connect() as connection:
            # The snapshot takes the workspace policy lock of the recent owner; a policy change waits for this commit.
            moment = self.recent.snapshot(connection)
            state = self._support(moment, call['windows'], call['digest'], call['ids'])
            row = connection.execute('SELECT support_purged FROM monitoring_semantic_shift_assessments WHERE id=%s FOR UPDATE', (assessment_id,)).fetchone()
            purged = row['support_purged'] is True or state == _LOST
            status, reason = result['status'], result.get('reason')
            judgments = result.get('judgments', [])
            checks = {**call['checks'], **result.get('checks', {})}
            limitations = set(call['limitations']) | ({result['code']} if result.get('code') else set())
            if status == semantic_codes.SUCCEEDED and (state != _AVAILABLE or purged):
                status, reason, judgments = semantic_codes.STALE, semantic_codes.SEMANTIC_INPUT_SUPPORT_CHANGED, []
            outcome = codes.NOT_ASSESSABLE
            if status == semantic_codes.SUCCEEDED:
                coding = _coding(judgments, call['inputs'])
                found = evaluate(cast(dict, coding[codes.DETECTION]), coding[codes.BASELINE], definition)
                outcome = found['outcome']
                limitations |= set(found['limitations'])
            now = instant(self.clock().isoformat())
            connection.execute('UPDATE monitoring_semantic_shift_assessments SET status=%s,outcome=%s,reason=%s,limitations=%s,validation=%s,usage=%s,'
                               'judgments=%s,support_purged=%s,finished_at=%s WHERE id=%s',
                               (status, outcome, reason, Jsonb(sorted(limitations)), Jsonb({'version': validator.VERSION, 'checks': checks}),
                                Jsonb(result.get('usage')), Jsonb(judgments), purged, now, assessment_id))
            if outcome == codes.POSSIBLE_SEMANTIC_SHIFT:
                connection.execute('INSERT INTO monitoring_semantic_shift_alerts(id,assessment_id,notification_id,created_at) VALUES (%s,%s,%s,%s)',
                                   (uuid.uuid4(), assessment_id, uuid.uuid4(), now))

    def _support(self, moment, window_ids: dict[str, str | None], digest: Any, stored_ids: dict[str, list | None]) -> str:
        """Return the support of the inputs of one assessment at this moment: available, lost or damaged (AC8).

        A window that is not damaged and has an input that is withdrawn, expired or denied is a
        readable loss, also when the other window is damaged. Else a damaged window or an
        `input_digest` that is not 64 lower-case hex characters is damage. Else a digest of the
        inputs that differs from the stored one is a loss, and a stored input ID list that is not
        the member list of its window is damage.
        """
        windows = {role: moment.window(identity, 'process') if identity else None for role, identity in window_ids.items()}
        damaged = {role: window is not None and shift_damaged(window, moment.policy) for role, window in windows.items()}
        if any(window is not None and not damaged[role] and not _supported(window) for role, window in windows.items()):
            return _LOST
        if any(damaged.values()) or not (isinstance(digest, str) and _DIGEST.fullmatch(digest)):
            return _DAMAGED
        recorded = {role: window and recorded_window(window) for role, window in windows.items()}
        if input_digest(cast(dict, recorded[codes.DETECTION]), recorded[codes.BASELINE]) != digest:
            return _LOST
        if any(stored_ids[role] != (window and member_ids(window)) for role, window in recorded.items()):
            return _DAMAGED
        return _AVAILABLE

    # Reads.

    def _read(self, moment, assessment_id) -> dict[str, Any]:
        """Return the assessment document of AC7 and AC8 at one moment; each damaged stored value is `DAMAGED` in its own key."""
        identity = _uuid(str(assessment_id))
        require(identity is not None and self._installed(moment.connection), semantic_codes.MONITORING_SEMANTIC_ASSESSMENT_NOT_FOUND)
        row = marked_cursor(moment.connection).execute(
            'SELECT a.*,l.id AS alert_id,l.notification_id FROM monitoring_semantic_shift_assessments a '
            'LEFT JOIN monitoring_semantic_shift_alerts l ON l.assessment_id=a.id WHERE a.id=%s AND a.workspace_id=%s FOR UPDATE OF a',
            (identity, self.workspace_id)).fetchone()
        require(row is not None, semantic_codes.MONITORING_SEMANTIC_ASSESSMENT_NOT_FOUND)
        window_ids = {codes.DETECTION: str(row['detection_window_id']),
                      codes.BASELINE: str(row['baseline_window_id']) if row['baseline_window_id'] else None}
        stored_ids = {codes.DETECTION: _ids(row['detection_input_ids']), codes.BASELINE: _ids(row['baseline_input_ids'])}
        support = self._support(moment, window_ids, row['input_digest'], stored_ids)
        purged = row['support_purged'] is True or support == _LOST
        if purged:
            moment.connection.execute("UPDATE monitoring_semantic_shift_assessments SET judgments='[]',support_purged=TRUE "
                                      "WHERE id=%s AND (NOT support_purged OR judgments<>'[]'::jsonb)", (row['id'],))
        current = support == _AVAILABLE and not purged
        method = _document(row['method'])
        version = method.get('version') if method is not DAMAGED else None
        supported_version = isinstance(version, str) and version in codes.METHOD_VERSIONS
        definition = stored_definition(method) if supported_version else None
        method_readable = definition is not None and method == method_document(definition, cast(str, version))
        processing = {role: moment.window(identity, 'process') if identity else None for role, identity in window_ids.items()}
        judgments: Any = []
        inputs: dict[str, list[dict] | None] = {codes.DETECTION: None, codes.BASELINE: None}
        if current and row['status'] == semantic_codes.SUCCEEDED:
            recorded = {role: window and recorded_window(window) for role, window in processing.items()}
            inputs = {role: window_inputs(window) if window is not None else None for role, window in recorded.items()}
            judgments = self._judgments(row['judgments'], recorded, inputs)
        intact = judgments is not DAMAGED and DAMAGED not in judgments
        usable = row['status'] == semantic_codes.SUCCEEDED and current and method_readable and intact
        coding = _coding(judgments, inputs) if usable else {codes.BASELINE: None, codes.DETECTION: None}
        # Judgment damage of a pair gives `withheld` for each stored outcome (AC8, S24-G30); the outcome key keeps its stored value.
        comparison = self._comparison(row['outcome'] if intact else None, window_ids[codes.BASELINE], usable, coding, definition)
        computed = [*([] if not purged else [semantic_codes.SEMANTIC_INPUT_SUPPORT_UNAVAILABLE]),
                    *([] if supported_version or method is DAMAGED else [semantic_codes.METHOD_VERSION_UNSUPPORTED])]
        return {'assessment_id': str(row['id']), 'alert_id': str(row['alert_id']) if row['alert_id'] else None,
                'notification_id': str(row['notification_id']) if row['notification_id'] else None,
                'status': row['status'], 'outcome': row['outcome'], 'reason': row['reason'], 'usable': usable,
                'current_support': 'available' if current else 'unavailable', 'support_purged': purged,
                'limitations': _limitations(row['limitations'], computed), 'validation': _validation(row['validation']),
                'judgments': judgments, 'coding': coding, 'comparison': comparison, 'method': method,
                'configuration': _document(row['configuration']),
                'input_observation_ids': {codes.BASELINE: stored_ids[codes.BASELINE], codes.DETECTION: stored_ids[codes.DETECTION]},
                'input_digest': row['input_digest'],
                'windows': self._overlay({role: moment.window(identity, 'display') if identity else None for role, identity in window_ids.items()}, processing),
                'generated_by': dict(GENERATED_BY), 'operation_id': str(row['operation_id']) if row['operation_id'] else None,
                'usage': _document(row['usage'], nullable=True), 'recorded_by': row['recorded_by'], 'actor_kind': row['actor_kind'],
                'recorded_at': iso(row['recorded_at']), 'finished_at': iso(row['finished_at'])}

    @staticmethod
    def _judgments(stored: Any, recorded: dict, inputs: dict) -> Any:
        """Return the stored judgments with their governed excerpts, the marker in place of each item that does not fit, or the marker for the list."""
        if not isinstance(stored, list) or not bounded(stored):
            return DAMAGED
        members: dict[str, tuple[str, str, str]] = {}
        for role, window in recorded.items():
            if window is not None:
                members.update({o['observation_id']: (role, o['native_id'], o['body']['text']) for o in window['observations']})
        items = [_read_judgment(judgment, members) for judgment in stored]
        if DAMAGED in items:
            return items
        everything = [o for role in (codes.DETECTION, codes.BASELINE) for o in (inputs[role] or [])]
        # A missing input, an ID two times or a group with two codes or languages makes the whole list unreadable (S24-G30).
        if validator.check_members(stored, everything)['code'] is not None:
            return DAMAGED
        return items

    @staticmethod
    def _comparison(outcome: Any, baseline_id: str | None, usable: bool, coding: dict, definition: SemanticShiftDefinition | None) -> dict[str, Any]:
        """Return `comparison {state, baseline_window_id, change_points, direction}`, computed from the coding and the pinned definition (AC7)."""
        result = {'state': codes.WITHHELD, 'baseline_window_id': baseline_id, 'change_points': None, 'direction': None}
        if baseline_id is None:
            return {**result, 'state': codes.NOT_ASSESSED}
        if outcome == codes.NOT_ASSESSABLE:
            return {**result, 'state': codes.NOT_ASSESSABLE}
        if usable and definition is not None and outcome in (codes.POSSIBLE_SEMANTIC_SHIFT, codes.NO_SHIFT_SIGNAL):
            found = evaluate(coding[codes.DETECTION], coding[codes.BASELINE], definition)
            # A comparison that does not give the stored outcome again is not shown.
            if found['outcome'] == outcome:
                return {**result, 'state': codes.ASSESSED, 'change_points': found['change_points'], 'direction': found['direction']}
        return result

    @staticmethod
    def _overlay(windows: dict, processing: dict) -> dict:
        """Return the display windows with the alert permission overlay: a body needs both purposes and every permission."""
        result: dict[str, dict | None] = {}
        for role, window in windows.items():
            if window is None:
                result[role] = None
                continue
            permitted = all(window['current_permissions'].values())
            processed = {capture['observation_id']: capture for capture in processing[role]['observations']}
            captures = []
            for capture in window['observations']:
                other = processed[capture['observation_id']]
                if not permitted or other['body'] is None:
                    state = capture['state'] if capture['body'] is None else other['state'] if other['body'] is None else 'permission_denied'
                    capture = {**capture, 'body': None, 'state': state}
                captures.append(capture)
            result[role] = {**window, 'support_permitted': permitted, 'observations': captures}
        return result

    def assessment(self, moment, assessment_id) -> dict[str, Any]:
        """Return one assessment document inside a caller-owned recent snapshot, or raise `monitoring_semantic_assessment_not_found`.

        A read that finds a readable loss of an input stores `judgments` `[]` and `support_purged` true
        in the caller's transaction. With no shift table the read is the same refusal.
        """
        return self._read(moment, assessment_id)

    def _candidate(self, method: Any) -> bool:
        """Whether a finished assessment can give the history point of its detection window (AC12, S24-G27, G28, S24-D8).

        A method document, a version value or a pinned definition that cannot be read makes a candidate. A known
        version with a readable definition and a document that is not the pinned document of both makes a candidate
        too: a damaged method field withholds. Only an intact document is filtered by its version and definition.
        """
        if not isinstance(method, dict) or not bounded(method) or not isinstance(method.get('version'), str):
            return True
        version, definition = method['version'], stored_definition(method)
        if definition is None or (version in codes.METHOD_VERSIONS and method != method_document(definition, version)):
            return True
        return version == self.method_version and definition == self.definition

    def newest_for_windows(self, moment, window_ids) -> dict[str, dict]:
        """Return `{window_id: assessment document}` of the assessment that gives the history point of each detection window (AC12).

        The candidates are the assessments of the window as detection window with a status other
        than `in_progress` and either the version and the pinned definition of this owner, or a
        method document, a version value, a pinned definition or another method field that cannot
        be read (S24-D8). Newest first
        (`recorded_at`, then the greatest ID): the first usable candidate is the result, unless a
        newer candidate lost its support (purged after the read), which is then the result. With
        no usable candidate the newest candidate is the result. An unconfigured owner and a
        database with no shift table give `{}`.
        """
        ids = [identity for identity in (_uuid(value) for value in window_ids) if identity is not None]
        if self.definition is None or not ids or not self._installed(moment.connection):
            return {}
        rows = marked_cursor(moment.connection).execute(
            'SELECT id::text AS id,detection_window_id::text AS window_id,method FROM monitoring_semantic_shift_assessments WHERE workspace_id=%s '
            'AND detection_window_id=ANY(%s::uuid[]) AND status IS DISTINCT FROM %s ORDER BY detection_window_id,recorded_at DESC,id DESC',
            (self.workspace_id, ids, semantic_codes.IN_PROGRESS)).fetchall()
        result: dict[str, dict] = {}
        decided: set[str] = set()
        for row in rows:
            window_id = row['window_id']
            if window_id in decided or not self._candidate(row['method']):
                continue
            document = self._read(moment, row['id'])
            if document['usable'] or document['support_purged']:
                result[window_id] = document
                decided.add(window_id)
            else:
                result.setdefault(window_id, document)
        return result

    def points(self, moment, topic: dict, window_ids) -> dict[str, dict]:
        """Return the `coded_negative_share` history point of each window (AC12); the history owner calls it as `read_points`.

        A usable assessment whose detection window has no `coded_sample_below_minimum` and no
        `coding_unresolved_limit_exceeded` gives the detection `negative_share` (unit `percent`, bound
        `exact`, numerator the negative posts, denominator the resolved posts, support the detection
        input IDs). Each other point is null: `not_assessed` (no assessment), `support_unavailable`
        (purged support) or `assessment_not_usable`. An unconfigured owner gives `{}`.
        """
        if self.definition is None:
            return {}
        newest = self.newest_for_windows(moment, window_ids)
        return {window_id: self._point(newest.get(window_id)) for window_id in window_ids}

    @staticmethod
    def _point(assessment: dict | None) -> dict[str, Any]:
        if assessment is None:
            return _null_point('not_assessed')
        reference = {'assessment_id': assessment['assessment_id'], 'comparison': _point_comparison(assessment)}
        if assessment['support_purged']:
            return _null_point('support_unavailable', **reference)
        if not assessment['usable']:
            return _null_point('assessment_not_usable', **reference)
        detection = assessment['coding'][codes.DETECTION]
        # A usable assessment has a readable pinned definition.
        definition = cast(SemanticShiftDefinition, stored_definition(assessment['method']))
        if evaluate(detection, None, definition)['limitations']:
            return _null_point('assessment_not_usable', **reference)
        return {**_null_point('not_assessed', **reference), 'value': detection['negative_share'], 'bound': 'exact', 'numerator': detection[codes.NEGATIVE],
                'denominator': detection['resolved'], 'support_ids': list(assessment['input_observation_ids'][codes.DETECTION]), 'reason': None}

    def page(self, moment, *, topic=None, before=None, limit: int = 25) -> tuple[list[dict], int]:
        """Return one page of the history, newest first, and the count of the rows that the filter keeps; `([], 0)` with no table.

        `topic` keeps the assessments whose detection window belongs to that topic ID. `before` is
        `(position, assessment_id)` of the last row of the page before; each row carries its own as `position`.
        """
        if not self._installed(moment.connection):
            return [], 0
        values = {'workspace': self.workspace_id, 'topic': topic, 'position': before and before[0], 'id': before and before[1], 'limit': limit}
        cursor = marked_cursor(moment.connection)
        # The position is the recorded time in whole microseconds. A NULL time is `-Infinity`, so the row sorts last and stays
        # on a page; the selected value, the cursor compare and the order use this one key (AC8, the M1 `_POSITION` form).
        rows = cursor.execute('SELECT p.id,p.position::text AS position FROM (SELECT a.id,'
                              "COALESCE(trunc(extract(epoch FROM a.recorded_at)*1000000),'-Infinity'::numeric) AS position "
                              'FROM monitoring_semantic_shift_assessments a JOIN monitoring_windows w ON w.id=a.detection_window_id '
                              'WHERE a.workspace_id=%(workspace)s AND (%(topic)s::uuid IS NULL OR w.topic_id=%(topic)s::uuid)) p '
                              'WHERE (%(position)s::text IS NULL OR (p.position,p.id)<(%(position)s::numeric,%(id)s::uuid)) '
                              'ORDER BY p.position DESC,p.id DESC LIMIT %(limit)s', values).fetchall()
        count = cursor.execute('SELECT count(*) AS n FROM monitoring_semantic_shift_assessments a JOIN monitoring_windows w ON w.id=a.detection_window_id '
                               'WHERE a.workspace_id=%(workspace)s AND (%(topic)s::uuid IS NULL OR w.topic_id=%(topic)s::uuid)', values).fetchone()['n']
        return [{**self._read(moment, row['id']), 'position': row['position']} for row in rows], count

    def alert_assessment(self, connection, alert_id) -> str | None:
        """Return the assessment ID of a retained shift alert of this workspace as text, or None; read no window, capture or policy."""
        identity = _uuid(alert_id)
        if identity is None or not self._installed(connection):
            return None
        row = connection.execute('SELECT a.id::text AS id FROM monitoring_semantic_shift_assessments a JOIN monitoring_semantic_shift_alerts l '
                                 'ON l.assessment_id=a.id WHERE l.id=%s AND a.workspace_id=%s', (identity, self.workspace_id)).fetchone()
        return row and row['id']

    def read_alert(self, alert_id, actor: ActorContext, *, connection=None) -> dict[str, Any]:
        """Return the assessment document of one retained alert, or raise `monitoring_semantic_alert_not_found`.

        A caller-owned transaction keeps the recent workspace lock through its commit.
        """
        actor.require_workspace(self.workspace_id)
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            assessment_id = self.alert_assessment(connection, alert_id)
            require(assessment_id is not None, semantic_codes.MONITORING_SEMANTIC_ALERT_NOT_FOUND)
            return self._read(self.recent.snapshot(connection), assessment_id)

    def notifications(self, actor: ActorContext) -> list[dict[str, Any]]:
        """Return the newest 100 local shift notifications (AC9); an empty list with no shift table.

        Each entry is `{notification_id, alert_id, kind, created_at, href, message, direction, current_support}`;
        `direction` is null when the assessment is not usable now.
        """
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            if not self._installed(connection):
                return []
            # A stored time that Python cannot hold is unreadable text in its own entry.
            rows = marked_cursor(connection).execute('SELECT a.id,l.created_at FROM monitoring_semantic_shift_assessments a '
                                                     'JOIN monitoring_semantic_shift_alerts l ON l.assessment_id=a.id '
                                                     'WHERE a.workspace_id=%s ORDER BY l.created_at DESC,l.id DESC LIMIT %s',
                                                     (self.workspace_id, MAX_NOTIFICATIONS)).fetchall()
            moment, result = self.recent.snapshot(connection), []
            for row in rows:
                assessment = self._read(moment, row['id'])
                result.append({'notification_id': assessment['notification_id'], 'alert_id': assessment['alert_id'], 'kind': 'semantic_shift',
                               'created_at': as_text(iso(row['created_at'])), 'href': '/monitoring/semantic-shift-alerts/' + str(assessment['alert_id']),
                               'message': message(assessment), 'direction': assessment['comparison']['direction'] if assessment['usable'] else None,
                               'current_support': assessment['current_support']})
            return result

    def event_refs(self, actor, *, before=None, limit):
        """Return `{refs, next_before}`: one page of source-free alert references, newest first; no table gives no reference (S29)."""
        return alert_refs(self, _EVENTS, actor, before=before, limit=limit)

    def event_item(self, event_id, actor):
        """Return the inbox item of one notification ID with the facts of its message, or None for an unknown ID (S29)."""
        return alert_item(self, _EVENTS, actor, event_id, kind='semantic_shift', href='/monitoring/semantic-shift-alerts/', read=self._read, facts=_event_facts)


def _validated(response: dict, observations: list[dict]) -> dict[str, Any]:
    """Return the result of one response: `incomplete`, `invalid` with the validator code, or `succeeded` with the judgments (AC6).

    This one wrapper holds the decoding of the output text and the validator, which it calls only as
    the module attribute `validator.validate_coding`. It catches every `Exception` (`RecursionError`
    and `MemoryError` included): the result is then `invalid` with each output check `not_run`.
    """
    if response.get('status') != 'completed':
        return {'status': semantic_codes.INCOMPLETE, 'reason': semantic_codes.MODEL_RESPONSE_INCOMPLETE}
    try:
        checked = validator.validate_coding(output_document(response), observations)
        checks = {check: checked['checks'][check] for check in codes.OUTPUT_CHECKS}
        if checked['code'] is not None:
            return {'status': semantic_codes.INVALID, 'reason': semantic_codes.MODEL_OUTPUT_INVALID_OR_UNSUPPORTED, 'checks': checks, 'code': checked['code']}
        return {'status': semantic_codes.SUCCEEDED, 'reason': None, 'checks': checks, 'judgments': list(checked['judgments'])}
    except Exception:
        return {'status': semantic_codes.INVALID, 'reason': semantic_codes.MODEL_OUTPUT_INVALID_OR_UNSUPPORTED}
