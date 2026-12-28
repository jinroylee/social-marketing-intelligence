"""Source-free engagement assessment history (S23); current windows supply every displayed source value."""

from __future__ import annotations

import json
import uuid
from contextlib import nullcontext
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from psycopg import sql
from psycopg.types.json import Jsonb

from smi_ingestion.evidence import EvidenceError
from smi_ingestion.stored_json import DAMAGED, as_text, marked_cursor
from smi_monitoring.alert_events import alert_item, alert_refs, alert_source, sample
from smi_monitoring.alerts import codes as volume_codes
from smi_monitoring.contracts import require
from smi_monitoring.recent import RecentMonitoring
from smi_monitoring.recent.documents import iso
from smi_monitoring.recent.route import fingerprint, instant
from smi_monitoring.recent.rules import StateUnreadable

from . import codes
from .method import (LIVE_PAGE, METHOD_NAME, METHOD_VERSIONS, PRODUCT_METHOD_VERSION, SIGNIFICANCE, UNCERTAINTY, V1, EngagementDefinition,
                     engagement_damaged, evaluate, method_document, number, stored_definition, stored_version, window_result)

__all__ = ['LIVE_PAGE', 'MAX_ASSESSMENTS', 'MAX_REQUESTS', 'METHOD_VERSIONS', 'PRODUCT_METHOD_VERSION', 'V1', 'EngagementAlerts']

MAX_ASSESSMENTS = 5000
MAX_REQUESTS = 20000
MAX_NOTIFICATIONS = 100
TABLES = ('monitoring_engagement_assessments', 'monitoring_engagement_requests', 'monitoring_engagement_alerts')
_OMITTED = object()
# The four fixed notification sentences of AC7 (G32); `{b}` and `{d}` are the medians in the number form.
SUPPORT_LOST = 'Retained X engagement alert. Current support unavailable; no current engagement claim.'
V1_SENTENCE = 'Synthetic sample matched-age engagement threshold crossed: median likes {b} → {d}. Market coverage is unknown.'
SYNTHETIC_SENTENCE = 'Synthetic sample engagement threshold crossed: median likes {b} → {d}. Market coverage is unknown.'
LIVE_SENTENCE = ('X recent-search sample young-age engagement threshold crossed: median likes {b} → {d} '
                 '(age is an upper bound from the receipt time). Market coverage is unknown.')
# The history point states of a comparison (S21 `COMPARISON_STATES`).
_AVAILABLE, _NOT_ASSESSABLE, _WITHHELD, _NOT_ASSESSED = 'available', 'not_assessable', 'withheld', 'not_assessed'
_WINDOW_UNREADABLE, _NOT_USABLE = 'window_unreadable', 'assessment_not_usable'


def _uuid(value: Any) -> str | None:
    try:
        return str(uuid.UUID(value))
    except (ValueError, TypeError, AttributeError):
        return None


def _limitations(stored: Any, computed: list[str]) -> Any:
    readable = isinstance(stored, list) and all(isinstance(code, str) for code in stored)
    return sorted({*stored, *computed}) if readable else DAMAGED


# The fixed fields of the pinned method document (AC4). Another stored value withholds the comparison, as an unreadable definition does (AC6).
_FIXED_METHOD_FIELDS = {'name': METHOD_NAME, 'significance': SIGNIFICANCE, 'uncertainty': UNCERTAINTY}


def _fixed_fields_readable(method: Any) -> bool:
    return isinstance(method, dict) and all(method.get(key) == value for key, value in _FIXED_METHOD_FIELDS.items())


def _supported(window: dict) -> bool:
    """Return whether the window has display, process and retain permission and each member has a body (AC6, G19)."""
    return all(window['current_permissions'].values()) and all(capture['body'] is not None for capture in window['observations'])


def message(assessment: dict) -> str:
    """Return the fixed English notification sentence of one assessment document (AC7, G32)."""
    comparison = assessment['comparison']
    if not comparison:
        return SUPPORT_LOST
    values = {'b': json.dumps(comparison['baseline']['value']), 'd': json.dumps(comparison['detection']['value'])}
    if stored_version(assessment['method']) == V1:
        return V1_SENTENCE.format(**values)
    if assessment['windows']['detection']['acquisition'].get('synthetic') is True:
        return SYNTHETIC_SENTENCE.format(**values)
    return LIVE_SENTENCE.format(**values)


def history_comparison(assessment: dict | None) -> dict[str, Any]:
    """Return the history point comparison `{state, outcome, assessment_id, baseline_window_id}` of an assessment document or None."""
    if assessment is None:
        return {'state': _NOT_ASSESSED, 'outcome': None, 'assessment_id': None, 'baseline_window_id': None}
    outcome, baseline = assessment['outcome'], assessment['windows']['baseline']
    if assessment['current_support'] == 'unavailable':
        return {'state': _WITHHELD, 'outcome': None, 'assessment_id': assessment['assessment_id'], 'baseline_window_id': None}
    state = _NOT_ASSESSABLE if outcome == codes.NOT_ASSESSABLE else _AVAILABLE
    return {'state': state, 'outcome': outcome, 'assessment_id': assessment['assessment_id'], 'baseline_window_id': baseline and baseline['window_id']}


def _event_facts(assessment: dict) -> dict[str, Any] | None:
    """The values that `message` states, as keys (S29); None when it states no value."""
    comparison = assessment['comparison']
    if not comparison:
        return None
    synthetic = stored_version(assessment['method']) == V1 or assessment['windows']['detection']['acquisition'].get('synthetic') is True
    return {'sample': sample(synthetic), 'age_basis': comparison['age_basis'], 'baseline_median': comparison['baseline']['value'],
            'detection_median': comparison['detection']['value']}


_EVENTS = alert_source('monitoring_engagement_alerts', 'monitoring_engagement_assessments')


class EngagementAlerts:
    """Assess the matched-age native engagement of a pair of windows and retain one alert and notification atomically.

    Every source read goes through `RecentMonitoring`; its workspace lock stays held through the
    commit of the assessment, the request and the alert. The tables store no metric value, text,
    author or native ID; each read computes the comparison again from the current windows.
    """

    def __init__(self, recent: RecentMonitoring, *, definition: EngagementDefinition | None = None, clock=None, method_version: Any = _OMITTED,
                 automations: frozenset[str] = frozenset()):
        """`definition` None leaves the owner unconfigured. `method_version` is `V1` (when omitted) or `LIVE_PAGE`; any
        other value, `None` included, raises `unsupported_engagement_method_version` before any database use.
        `clock` gives `recorded_at` (default the UTC wall clock). `automations` names the automation actor IDs that may
        call `assess` beside the monitoring operator (G23); only trusted composition passes them.
        """
        if method_version is _OMITTED:
            method_version = V1
        require(type(method_version) is str and method_version in METHOD_VERSIONS, codes.UNSUPPORTED_ENGAGEMENT_METHOD_VERSION)
        require(definition is None or isinstance(definition, EngagementDefinition), codes.INVALID_ENGAGEMENT_DEFINITION)
        self.method_version: str = method_version
        self.definition = definition
        self.recent, self.db, self.workspace_id = recent, recent.db, recent.workspace_id
        self.clock = clock or (lambda: datetime.now(UTC))
        self.automations = frozenset(automations)

    def migrate(self) -> None:
        """Add the three engagement tables after the recent schema; existing tables stay."""
        self.recent.migrate()
        with self.db.connect() as connection:
            connection.execute(Path(__file__).with_name('schema.sql').read_text())

    # Table guards (G26): a database migrated before S23 has no engagement table, and a read runs no DDL.

    @staticmethod
    def _installed(connection) -> bool:
        rows = connection.execute('SELECT to_regclass(t) IS NOT NULL AS present FROM unnest(%s::text[]) t', (list(TABLES),)).fetchall()
        return all(row['present'] for row in rows)

    def _count(self, connection, table: str) -> int:
        return connection.execute(sql.SQL('SELECT count(*) AS n FROM {} WHERE workspace_id=%s').format(sql.Identifier(table)), (self.workspace_id,)).fetchone()['n']

    def _assessment_available(self, connection) -> bool:
        return self._count(connection, 'monitoring_engagement_assessments') < MAX_ASSESSMENTS

    def _request_available(self, connection) -> bool:
        return self._count(connection, 'monitoring_engagement_requests') < MAX_REQUESTS

    def accepts_assessment(self, moment) -> bool:
        """Return whether `assess` can save a new assessment now: a definition, the tables and both row limits."""
        connection = moment.connection
        return (self.definition is not None and self._installed(connection) and self._assessment_available(connection)
                and self._request_available(connection))

    # The command.

    def assess(self, detection_window_id, baseline_window_id, actor, *, request_id):
        """Save the engagement assessment of a pair and return its `assessment` document; see `assess_with_disposition`."""
        return self.assess_with_disposition(detection_window_id, baseline_window_id, actor, request_id=request_id)['assessment']

    def assess_with_disposition(self, detection_window_id, baseline_window_id, actor, *, request_id) -> dict[str, Any]:
        """Return `{'status': 'assessed' | 'duplicate', 'assessment': <the assessment document>}` (AC2).

        The checks run in this order: the actor (`monitoring_operator_required`), the definition
        (`engagement_definition_unconfigured`), the request ID (`invalid_detection_request`) and the
        window IDs (`invalid_monitoring_window_id`), the workspace lock, the read of both windows with
        purpose `process` (`monitoring_window_not_found`), the saved request (`detection_request_conflict`
        or `duplicate`), the saved pair (`duplicate`), engagement damage (`StateUnreadable`, no row),
        `monitoring_assessment_limit`, the evaluation and the insert, `monitoring_detection_request_limit`,
        then the request row. The assessment, its alert and its request commit together.
        """
        if actor.kind == 'automation' and actor.actor_id in self.automations:
            actor.require_workspace(self.workspace_id)
        else:
            self.recent.require_operator(actor)
        definition = self.definition
        if definition is None:
            raise EvidenceError(codes.ENGAGEMENT_DEFINITION_UNCONFIGURED)
        require(isinstance(request_id, str) and 1 <= len(request_id) <= 200, volume_codes.INVALID_DETECTION_REQUEST)
        detection = _uuid(detection_window_id)
        baseline = None if baseline_window_id is None else _uuid(baseline_window_id)
        require(detection is not None and (baseline_window_id is None or baseline is not None), volume_codes.INVALID_MONITORING_WINDOW_ID)
        method = method_document(self.method_version, definition)
        pair = fingerprint({'detection': detection, 'baseline': baseline, 'method': method})
        request_digest = fingerprint({'pair': pair, 'actor': actor.actor_id, 'kind': actor.kind})
        with self.db.connect() as connection:
            # The snapshot takes the workspace lock of the recent owner until this commit (G29).
            moment = self.recent.snapshot(connection)
            windows = {'detection': moment.window(detection, 'process'), 'baseline': baseline and moment.window(baseline, 'process')}
            previous = connection.execute('SELECT request_digest,assessment_id FROM monitoring_engagement_requests WHERE workspace_id=%s AND request_id=%s',
                                          (self.workspace_id, request_id)).fetchone()
            if previous:
                require(previous['request_digest'] == request_digest, volume_codes.DETECTION_REQUEST_CONFLICT)
                return {'status': 'duplicate', 'assessment': self._read(moment, previous['assessment_id'])}
            row = connection.execute('SELECT id FROM monitoring_engagement_assessments WHERE workspace_id=%s AND pair_digest=%s', (self.workspace_id, pair)).fetchone()
            if row:
                assessment_id = row['id']
            else:
                if any(window is not None and engagement_damaged(window, moment.policy) for window in windows.values()):
                    raise StateUnreadable
                require(self._assessment_available(connection), volume_codes.MONITORING_ASSESSMENT_LIMIT)
                result = evaluate(windows['baseline'], windows['detection'], definition, self.method_version)
                assessment_id = uuid.uuid4()
                now = instant(self.clock().isoformat())
                connection.execute('INSERT INTO monitoring_engagement_assessments(id,workspace_id,detection_window_id,baseline_window_id,pair_digest,method,'
                                   'input_digest,outcome,limitations,recorded_by,actor_kind,recorded_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                                   (assessment_id, self.workspace_id, detection, baseline, pair, Jsonb(method), result.input_digest, result.outcome,
                                    Jsonb(result.limitations), actor.actor_id, actor.kind, now))
                if result.outcome == codes.SIGNIFICANT_CHANGE:
                    connection.execute('INSERT INTO monitoring_engagement_alerts(id,assessment_id,notification_id,created_at) VALUES (%s,%s,%s,%s)',
                                       (uuid.uuid4(), assessment_id, uuid.uuid4(), now))
            require(self._request_available(connection), volume_codes.MONITORING_DETECTION_REQUEST_LIMIT)
            connection.execute('INSERT INTO monitoring_engagement_requests(workspace_id,request_id,request_digest,assessment_id) VALUES (%s,%s,%s,%s)',
                               (self.workspace_id, request_id, request_digest, assessment_id))
            return {'status': 'duplicate' if row else 'assessed', 'assessment': self._read(moment, assessment_id)}

    def requested(self, request_ids, actor) -> frozenset[str]:
        """Return the subset of exact request IDs that already have an assessment; empty with no engagement table."""
        actor.require_workspace(self.workspace_id)
        ids = sorted({r for r in request_ids if isinstance(r, str)})
        if not ids:
            return frozenset()
        with self.db.connect() as connection:
            if not self._installed(connection):
                return frozenset()
            rows = connection.execute('SELECT request_id FROM monitoring_engagement_requests WHERE workspace_id=%s AND request_id=ANY(%s)',
                                      (self.workspace_id, ids)).fetchall()
        return frozenset(r['request_id'] for r in rows)

    # Reads.

    def _windows(self, moment, row: dict, purpose: str) -> dict[str, dict | None]:
        return {name: moment.window(str(row[name + '_window_id']), purpose) if row[name + '_window_id'] else None for name in ('baseline', 'detection')}

    def _read(self, moment, assessment_id) -> dict[str, Any]:
        """Return the assessment document of AC4 and AC6 with the current support; a damaged stored value is `DAMAGED`."""
        identity = _uuid(str(assessment_id))
        require(identity is not None and self._installed(moment.connection), volume_codes.MONITORING_ASSESSMENT_NOT_FOUND)
        row = marked_cursor(moment.connection).execute(
            'SELECT a.*,l.id AS alert_id,l.notification_id FROM monitoring_engagement_assessments a LEFT JOIN monitoring_engagement_alerts l '
            'ON l.assessment_id=a.id WHERE a.id=%s AND a.workspace_id=%s', (identity, self.workspace_id)).fetchone()
        require(row is not None, volume_codes.MONITORING_ASSESSMENT_NOT_FOUND)
        windows, processing = self._windows(moment, row, 'display'), self._windows(moment, row, 'process')
        both = [window for window in (*windows.values(), *processing.values()) if window is not None]
        version = stored_version(row['method'])
        definition = stored_definition(row['method']) if version else None
        unavailable = not all(_supported(window) for window in both)
        comparison, computed = None, []
        if version is None:
            # An unregistered stored version is reported, never evaluated again or rewritten.
            computed, unavailable = [codes.METHOD_VERSION_UNSUPPORTED], True
        elif unavailable:
            # Lost support shows only this code; the input digest is not compared (G20).
            computed = [codes.SOURCE_SUPPORT_UNAVAILABLE]
        elif (definition is not None and _fixed_fields_readable(row['method']) and processing['detection'] is not None
              and not any(engagement_damaged(window, moment.policy) for window in both)):
            result = evaluate(processing['baseline'], processing['detection'], definition, version)
            computed, comparison = result.limitations, result.comparison
            if result.input_digest != row['input_digest']:
                computed, comparison = [*computed, codes.ASSESSMENT_INPUT_CHANGED], None
        limitations = _limitations(row['limitations'], computed)
        if limitations is DAMAGED or row['outcome'] == codes.NOT_ASSESSABLE:
            comparison = None
        return {'assessment_id': str(row['id']), 'alert_id': str(row['alert_id']) if row['alert_id'] else None,
                'notification_id': str(row['notification_id']) if row['notification_id'] else None,
                'outcome': row['outcome'], 'current_support': 'unavailable' if unavailable else 'available',
                'limitations': limitations, 'comparison': comparison, 'method': row['method'],
                'windows': self._overlay(windows, processing), 'recorded_by': row['recorded_by'], 'actor_kind': row['actor_kind'],
                'recorded_at': iso(row['recorded_at'])}

    @staticmethod
    def _overlay(windows: dict, processing: dict) -> dict:
        """Return the display windows with the alert permission overlay of the volume owner: a body needs both purposes."""
        result: dict[str, dict | None] = {}
        for name, window in windows.items():
            if window is None:
                result[name] = None
                continue
            permitted = all(window['current_permissions'].values())
            processed = {capture['observation_id']: capture for capture in processing[name]['observations']}
            captures = []
            for capture in window['observations']:
                other = processed[capture['observation_id']]
                if not permitted or other['body'] is None:
                    state = capture['state'] if capture['body'] is None else other['state'] if other['body'] is None else 'permission_denied'
                    capture = {**capture, 'body': None, 'state': state}
                captures.append(capture)
            result[name] = {**window, 'support_permitted': permitted, 'observations': captures}
        return result

    def assessment(self, moment, assessment_id) -> dict[str, Any]:
        """Return one assessment document inside a caller-owned recent snapshot; raise `monitoring_assessment_not_found`.

        With no engagement table the read is the same refusal (G26).
        """
        return self._read(moment, assessment_id)

    def _newest(self, moment, window_ids) -> dict[str, str]:
        """Return `{window_id: assessment ID}` of the newest assessment of each detection window under the configured definition (G21)."""
        ids = [identity for identity in (_uuid(value) for value in window_ids) if identity is not None]
        if self.definition is None or not ids or not self._installed(moment.connection):
            return {}
        rows = marked_cursor(moment.connection).execute(
            "SELECT id::text AS id,detection_window_id::text AS window_id,method FROM monitoring_engagement_assessments WHERE workspace_id=%s "
            "AND detection_window_id=ANY(%s::uuid[]) AND method->'definition'=%s ORDER BY detection_window_id,recorded_at DESC,id DESC",
            (self.workspace_id, ids, Jsonb(method_document(self.method_version, self.definition)['definition']))).fetchall()
        newest: dict[str, str] = {}
        for row in rows:
            # JSONB equality takes 3600.0 for 3600 and true for no integer; the dataclass check is exact.
            if row['window_id'] not in newest and stored_definition(row['method']) == self.definition:
                newest[row['window_id']] = row['id']
        return newest

    def newest_for_windows(self, moment, window_ids) -> dict[str, dict]:
        """Return `{window_id: assessment document}` of the newest assessment of each detection window (AC10, G21).

        Newest is the latest `recorded_at`, then the greatest ID, among the assessments whose pinned
        `method.definition` equals the configured definition. A window with no such assessment has no
        key; an unconfigured owner and a database with no engagement table give `{}`.
        """
        return {window_id: self._read(moment, identity) for window_id, identity in self._newest(moment, window_ids).items()}

    def points(self, moment, topic: dict, window_ids) -> dict[str, dict]:
        """Return the `matched_age_likes` history point of each window (AC10); the history owner calls it as `read_points`.

        A window with engagement damage gives value null with `window_unreadable`. A window with a
        window-level limitation of AC3 gives value null with `assessment_not_usable`. Each other window
        gives the median of its sample, `bound` `exact` and the median measurement age. Each point names
        the newest assessment of `newest_for_windows`, else `assessment_id` null and `not_assessed`.
        An unconfigured owner gives `{}`.
        """
        if self.definition is None:
            return {}
        assessments = self.newest_for_windows(moment, window_ids)
        points = {}
        for window_id in window_ids:
            newest = assessments.get(window_id)
            reference = {'assessment_id': newest and newest['assessment_id'], 'comparison': history_comparison(newest)}
            window = moment.window(window_id, 'process')
            empty: dict[str, Any] = {'value': None, 'unit': 'likes', 'bound': None, 'numerator': None, 'denominator': None, 'support_ids': [],
                     'measurement_age_seconds': None, **reference}
            if engagement_damaged(window, moment.policy):
                points[window_id] = {**empty, 'reason': _WINDOW_UNREADABLE}
                continue
            result = window_result(window, self.definition, self.method_version)
            if result.limitations:
                points[window_id] = {**empty, 'reason': _NOT_USABLE}
                continue
            sample = result.sample
            points[window_id] = {**empty, 'value': number(sample.statistic()), 'bound': 'exact', 'denominator': len(sample.members),
                                 'support_ids': sample.support_ids(), 'measurement_age_seconds': sample.median_age_seconds(), 'reason': None}
        return points

    def page(self, moment, *, topic=None, before=None, limit=25) -> tuple[list[dict], int]:
        """Return one page of the history, newest first, and the count of the rows that the filter keeps; `([], 0)` with no table.

        `topic` keeps the assessments whose detection window belongs to that topic ID. `before` is
        `(position, assessment_id)` of the last row of the page before; each row carries its own as `position`.
        """
        if not self._installed(moment.connection):
            return [], 0
        values = {'workspace': self.workspace_id, 'topic': topic, 'position': before and before[0], 'id': before and before[1], 'limit': limit}
        cursor = marked_cursor(moment.connection)
        rows = cursor.execute('SELECT a.id,trunc(extract(epoch FROM a.recorded_at)*1000000)::text AS position FROM monitoring_engagement_assessments a '
                              'JOIN monitoring_windows w ON w.id=a.detection_window_id WHERE a.workspace_id=%(workspace)s AND (%(topic)s::uuid IS NULL OR w.topic_id=%(topic)s::uuid) '
                              'AND (%(position)s::text IS NULL OR (trunc(extract(epoch FROM a.recorded_at)*1000000),a.id)<(%(position)s::numeric,%(id)s::uuid)) '
                              'ORDER BY a.recorded_at DESC,a.id DESC LIMIT %(limit)s', values).fetchall()
        count = cursor.execute('SELECT count(*) AS n FROM monitoring_engagement_assessments a JOIN monitoring_windows w ON w.id=a.detection_window_id '
                               'WHERE a.workspace_id=%(workspace)s AND (%(topic)s::uuid IS NULL OR w.topic_id=%(topic)s::uuid)', values).fetchone()['n']
        return [{**self._read(moment, row['id']), 'position': row['position']} for row in rows], count

    def alert_assessment(self, connection, alert_id) -> str | None:
        """Return the assessment ID of a retained engagement alert of this workspace as text, or None; read no window."""
        identity = _uuid(alert_id)
        if identity is None or not self._installed(connection):
            return None
        row = connection.execute('SELECT a.id::text AS id FROM monitoring_engagement_assessments a JOIN monitoring_engagement_alerts l ON l.assessment_id=a.id '
                                 'WHERE l.id=%s AND a.workspace_id=%s', (identity, self.workspace_id)).fetchone()
        return row and row['id']

    def read_alert(self, alert_id, actor, *, connection=None) -> dict[str, Any]:
        """Return the assessment document of one retained alert, or raise `monitoring_alert_not_found`.

        A caller-owned transaction keeps the recent workspace lock through its commit.
        """
        actor.require_workspace(self.workspace_id)
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            assessment_id = self.alert_assessment(connection, alert_id)
            require(assessment_id is not None, volume_codes.MONITORING_ALERT_NOT_FOUND)
            return self._read(self.recent.snapshot(connection), assessment_id)

    def notifications(self, actor) -> list[dict[str, Any]]:
        """Return the newest 100 local engagement notifications; an empty list with no engagement table (AC7)."""
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            if not self._installed(connection):
                return []
            # A stored time that Python cannot hold is unreadable text in its own entry (C3.7).
            rows = marked_cursor(connection).execute('SELECT a.id,l.created_at FROM monitoring_engagement_assessments a '
                                                     'JOIN monitoring_engagement_alerts l ON l.assessment_id=a.id '
                                                     'WHERE a.workspace_id=%s ORDER BY l.created_at DESC,l.id DESC LIMIT %s',
                                                     (self.workspace_id, MAX_NOTIFICATIONS)).fetchall()
            moment, result = self.recent.snapshot(connection), []
            for row in rows:
                assessment = self._read(moment, row['id'])
                result.append({'notification_id': assessment['notification_id'], 'alert_id': assessment['alert_id'], 'created_at': as_text(iso(row['created_at'])),
                               'href': '/monitoring/engagement-assessments/' + assessment['assessment_id'], 'message': message(assessment),
                               'current_support': assessment['current_support'], 'kind': 'engagement'})
            return result

    def event_refs(self, actor, *, before=None, limit):
        """Return `{refs, next_before}`: one page of source-free alert references, newest first; no table gives no reference (S29)."""
        return alert_refs(self, _EVENTS, actor, before=before, limit=limit)

    def event_item(self, event_id, actor):
        """Return the inbox item of one notification ID with the facts of its message, or None for an unknown ID (S29)."""
        return alert_item(self, _EVENTS, actor, event_id, kind='engagement', href='/monitoring/engagement-assessments/', subject='assessment_id', read=self._read, facts=_event_facts)
