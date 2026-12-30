"""Source-free alert lineage; current windows supply every displayed source value."""

import uuid
from contextlib import nullcontext
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from psycopg import sql
from psycopg.types.json import Jsonb

from smi_ingestion.evidence import EvidenceError
from smi_ingestion.stored_json import DAMAGED, as_text, bounded, marked_cursor
from smi_monitoring.alert_events import alert_item, alert_refs, alert_source, sample
from smi_monitoring.contracts import require
from smi_monitoring.recent import RecentMonitoring, live_page_sample
from smi_monitoring.recent.documents import iso, recorded_window, window_readable
from smi_monitoring.recent.route import fingerprint, instant
from smi_monitoring.recent.rules import StateUnreadable

from . import codes

V1 = 'distinct-post-volume-v1'
LIVE_PAGE = 'distinct-post-volume-live-page-v1'
METHOD_VERSIONS = (V1, LIVE_PAGE)
# The version that the product compositions pass. It accepts an X page, for which the receipt time is the upper bound of the
# measurement time of the metrics. An omitted argument gives V1.
PRODUCT_METHOD_VERSION = LIVE_PAGE
MAX_ASSESSMENTS = 5000
MAX_REQUESTS = 20000
_UNCERTAINTY = {V1: 'Synthetic fixture sample only; not independent statistical proof or complete market coverage.',
                LIVE_PAGE: 'Sample only: one recent-search page or a synthetic fixture; not independent statistical proof or complete market coverage.'}
_OMITTED = object()


@dataclass(frozen=True)
class VolumeThreshold:
    """Operator-selected sample signal thresholds, not a statistical significance test."""

    minimum_baseline_posts: int
    minimum_increase_posts: int
    minimum_ratio: int

    def __post_init__(self):
        for value in asdict(self).values():
            require(type(value) is int and 1 <= value <= 100, codes.INVALID_VOLUME_THRESHOLD)
        require(self.minimum_ratio >= 2, codes.INVALID_VOLUME_THRESHOLD)


def method_document(version, threshold):
    """Return the exact pinned method document; v1 stays byte-identical to the installed one."""
    return {'name': 'distinct_native_post_volume', 'version': version,
            'metric': 'Distinct native X posts published within the scoped window; repeated captures count once.',
            'configuration': asdict(threshold), 'significance': 'configured_threshold_signal',
            'uncertainty': _UNCERTAINTY[version]}


def comparability(baseline, detection):
    """Return the pair limitations of two window documents: the one comparability rule of the alert owners.

    The volume owner and the engagement owner call this function; neither copies it. `baseline`
    is None or a readable window document, and `detection` is a readable window document. The result
    lists `baseline_missing` for a null baseline. Otherwise it lists `native_publication_incomparable`
    when one exact `native_id` string is in both windows, `topic_incomparable`, `windows_incomparable`
    (unequal lengths, or the baseline ends after the detection starts), and the code of each compared
    setting and acquisition field that differs or is not recorded. The list is in rule order and is not
    sorted. The function does no I/O and raises nothing for a readable window.
    """
    limitations = []
    if baseline is None:
        limitations.append(codes.BASELINE_MISSING)
    else:
        if {o['native_id'] for o in baseline['observations']} & {o['native_id'] for o in detection['observations']}:
            limitations.append(codes.NATIVE_PUBLICATION_INCOMPARABLE)
        if baseline['topic_key'] != detection['topic_key']:
            limitations.append(codes.TOPIC_INCOMPARABLE)
        bs, be = instant(baseline['window_start']), instant(baseline['window_end'])
        ds, de = instant(detection['window_start']), instant(detection['window_end'])
        if be - bs != de - ds or be > ds:
            limitations.append(codes.WINDOWS_INCOMPARABLE)
        for field, code in codes.CONFIGURATION_INCOMPARABLE.items():
            if baseline['configuration'][field] != detection['configuration'][field]:
                limitations.append(code)
        for field, code in codes.ACQUISITION_INCOMPARABLE.items():
            if field not in baseline['acquisition'] or field not in detection['acquisition']:
                limitations.append(codes.ACQUISITION_UNRECORDED[field])
            elif baseline['acquisition'][field] != detection['acquisition'][field]:
                limitations.append(code)
    return limitations


def _supported(window):
    return window['support_permitted'] and all(o['body'] is not None for o in window['observations'])


def _evaluate(baseline, detection, configuration):
    """Installed v1: only complete samples are assessable."""
    limitations = comparability(baseline, detection)
    for window in (baseline, detection):
        if window is None:
            continue
        if window['coverage']['collection_status'] != 'complete':
            limitations.append(codes.COLLECTION_INCOMPLETE)
        if not window['support_permitted'] or any(o['body'] is None for o in window['observations']):
            limitations.append(codes.SOURCE_SUPPORT_UNAVAILABLE)
    if limitations:
        return codes.NOT_ASSESSABLE, sorted(set(limitations)), None
    before = len({o['native_id'] for o in baseline['observations']})
    after = len({o['native_id'] for o in detection['observations']})
    if before < configuration['minimum_baseline_posts']:
        return codes.NOT_ASSESSABLE, [codes.BASELINE_BELOW_MINIMUM], None
    comparison = {'baseline_posts': before, 'detection_posts': after,
                  'increase_posts': after - before, 'ratio': after / before}
    significant = (after - before >= configuration['minimum_increase_posts']
                   and after >= before * configuration['minimum_ratio'])
    return codes.SIGNIFICANT_CHANGE if significant else codes.NO_CHANGE, [], comparison


def _evaluate_live_page(baseline, detection, configuration):
    """Live-page version: the shared sample rule replaces v1's complete-only check.

    Offline windows keep the v1 rule. A live window counts only as a complete or
    saturated sample. `collection_saturated` is listed exactly when an assessed
    window's class is `saturated_sample`. A saturated baseline count is only a lower
    bound, so it is rejected before the minimum check. A saturated detection count
    is a lower bound: only a crossing is a supported claim.
    """
    limitations = comparability(baseline, detection)
    saturated = set()
    for name, window in (('baseline', baseline), ('detection', detection)):
        if window is None:
            continue
        sample = live_page_sample(window)
        if sample == 'saturated_sample':
            saturated.add(name)
        elif sample == 'incomplete' or (sample == 'not_live' and window['coverage']['collection_status'] != 'complete'):
            limitations.append(codes.COLLECTION_INCOMPLETE)
        if not _supported(window):
            limitations.append(codes.SOURCE_SUPPORT_UNAVAILABLE)
    marks = [codes.COLLECTION_SATURATED] if saturated else []
    if limitations or 'baseline' in saturated:
        return codes.NOT_ASSESSABLE, sorted(set(limitations + marks)), None
    before = len({o['native_id'] for o in baseline['observations']})
    after = len({o['native_id'] for o in detection['observations']})
    if before < configuration['minimum_baseline_posts']:
        return codes.NOT_ASSESSABLE, sorted({codes.BASELINE_BELOW_MINIMUM, *marks}), None
    comparison = {'baseline_posts': before, 'detection_posts': after, 'increase_posts': after - before,
                  'ratio': after / before, 'detection_count_bound': 'lower_bound' if saturated else 'exact'}
    significant = (after - before >= configuration['minimum_increase_posts']
                   and after >= before * configuration['minimum_ratio'])
    if significant:
        return codes.SIGNIFICANT_CHANGE, marks, comparison
    if saturated:
        return codes.NOT_ASSESSABLE, marks, None
    return codes.NO_CHANGE, [], comparison


_EVALUATORS = {V1: _evaluate, LIVE_PAGE: _evaluate_live_page}


def _configuration(method):
    """Return the threshold of a stored method document, or None when it cannot be read."""
    configuration = method.get('configuration')
    try:
        return asdict(VolumeThreshold(**configuration))
    except (TypeError, EvidenceError):
        return None


def _limitations(stored, computed):
    readable = isinstance(stored, list) and all(isinstance(code, str) for code in stored)
    return sorted({*stored, *computed}) if readable else DAMAGED


def _stored_version(method):
    version = method.get('version') if isinstance(method, dict) and bounded(method) else None
    return version if isinstance(version, str) and version in _EVALUATORS else None


def _message(assessment):
    """Fixed local notification text; sample-kind wording follows stored `synthetic`."""
    comparison = assessment['comparison']
    if not comparison:
        return 'Retained X volume alert. Current support unavailable; no current quantitative claim.'
    if assessment['method']['version'] == V1:
        return f'Synthetic sample volume threshold crossed: {comparison["baseline_posts"]} → {comparison["detection_posts"]} distinct X posts. Market coverage is unknown.'
    kind = 'Synthetic sample' if assessment['windows']['detection']['acquisition'].get('synthetic') is True else 'X recent-search sample'
    if comparison['detection_count_bound'] == 'lower_bound':
        return (f'{kind} volume threshold crossed: {comparison["baseline_posts"]} → at least {comparison["detection_posts"]} distinct X posts '
                '(lower bound; more provider results were not collected). Market coverage is unknown.')
    return f'{kind} volume threshold crossed: {comparison["baseline_posts"]} → {comparison["detection_posts"]} distinct X posts. Market coverage is unknown.'


def _event_facts(assessment):
    """The values that `_message` states, as keys; None when it states no value."""
    comparison = assessment['comparison']
    if not comparison:
        return None
    synthetic = assessment['method']['version'] == V1 or assessment['windows']['detection']['acquisition'].get('synthetic') is True
    return {'sample': sample(synthetic), 'baseline_posts': comparison['baseline_posts'], 'detection_posts': comparison['detection_posts'],
            'count_bound': comparison.get('detection_count_bound', 'exact')}


_EVENTS = alert_source('monitoring_alerts', 'monitoring_volume_assessments')


class QuantitativeAlerts:
    """Assess bounded frozen windows and atomically retain one alert/notification.

    All source reads go through RecentMonitoring; its policy lock remains held
    through local assessment/alert commit. No acquisition, model or campaign path
    is available here. Detection requires a threshold; saved reads need none.
    """

    def __init__(self, recent: RecentMonitoring, *, threshold: VolumeThreshold | None = None, clock=None, method_version=_OMITTED,
                 automations=frozenset()):
        """`method_version` selects `distinct-post-volume-v1` (default when omitted) or
        `distinct-post-volume-live-page-v1`; any other value, including `None`, raises
        `unsupported_volume_method_version` before any database use. The product
        compositions pass `PRODUCT_METHOD_VERSION`.
        """
        if method_version is _OMITTED:
            method_version = V1
        require(type(method_version) is str and method_version in METHOD_VERSIONS, codes.UNSUPPORTED_VOLUME_METHOD_VERSION)
        self.method_version = method_version
        self.recent, self.db, self.workspace_id = recent, recent.db, recent.workspace_id
        self.threshold = threshold
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        # Trusted composition may name continuous-runtime automations; forms cannot.
        self.automations = frozenset(automations)

    def migrate(self):
        """Add retained assessment/request/alert identities after the recent schema."""
        self.recent.migrate()
        with self.db.connect() as connection:
            connection.execute(Path(__file__).with_name('schema.sql').read_text())

    def _windows(self, moment, row, purpose, *, as_text=False):
        return {name: moment.window(row[name + '_window_id'], purpose, as_text=as_text) if row[name + '_window_id'] else None for name in ('baseline', 'detection')}

    def _count(self, connection, table):
        return connection.execute(sql.SQL('SELECT count(*) AS n FROM {} WHERE workspace_id=%s').format(sql.Identifier(table)), (self.workspace_id,)).fetchone()['n']

    def _assessment_available(self, connection):
        return self._count(connection, 'monitoring_volume_assessments') < MAX_ASSESSMENTS

    def _request_available(self, connection):
        return self._count(connection, 'monitoring_detection_requests') < MAX_REQUESTS

    def accepts_assessment(self, moment):
        """Return whether `detect` can save a new assessment now: a threshold is configured and both row limits allow it."""
        return self.threshold is not None and self._assessment_available(moment.connection) and self._request_available(moment.connection)

    def detect(self, detection_window_id, baseline_window_id, actor, *, request_id):
        """Save a configured comparison; identical requests and pairs reopen history.

        Missing baseline is a durable limitation. Changed inputs/configuration or
        actor under the same request conflict. New requests for a saved pair retain
        its first decision, including any original limitation. A new assessment of a
        window whose stored documents cannot be read raises `StateUnreadable` and writes nothing.
        """
        return self.detect_with_disposition(detection_window_id, baseline_window_id, actor, request_id=request_id)['assessment']

    def detect_with_disposition(self, detection_window_id, baseline_window_id, actor, *, request_id):
        """Return `{'status': 'assessed' | 'duplicate', 'assessment': <the detect result>}`; see `detect`."""
        if actor.kind == 'automation' and actor.actor_id in self.automations:
            actor.require_workspace(self.workspace_id)
        else:
            self.recent.require_operator(actor)
        require(self.threshold is not None, codes.VOLUME_THRESHOLD_UNCONFIGURED)
        require(isinstance(request_id, str) and 1 <= len(request_id) <= 200, codes.INVALID_DETECTION_REQUEST)
        try:
            detection_window_id = str(uuid.UUID(detection_window_id))
            baseline_window_id = str(uuid.UUID(baseline_window_id)) if baseline_window_id is not None else None
        except (ValueError, TypeError, AttributeError):
            require(False, codes.INVALID_MONITORING_WINDOW_ID)
        method = method_document(self.method_version, self.threshold)
        pair = fingerprint({'detection': detection_window_id, 'baseline': baseline_window_id, 'method': method})
        request_digest = fingerprint({'pair': pair, 'actor': actor.actor_id, 'kind': actor.kind})
        with self.db.connect() as connection:
            # The snapshot acquires the recent owner's workspace policy lock until this commit.
            moment = self.recent.snapshot(connection)
            windows = self._windows(moment, {'detection_window_id': detection_window_id, 'baseline_window_id': baseline_window_id}, 'process')
            previous = connection.execute('SELECT * FROM monitoring_detection_requests WHERE workspace_id=%s AND request_id=%s', (self.workspace_id, request_id)).fetchone()
            if previous:
                require(previous['request_digest'] == request_digest, codes.DETECTION_REQUEST_CONFLICT)
                return {'status': 'duplicate', 'assessment': self._text(moment, previous['assessment_id'])}
            row = connection.execute('SELECT id FROM monitoring_volume_assessments WHERE workspace_id=%s AND pair_digest=%s', (self.workspace_id, pair)).fetchone()
            if row:
                assessment_id = row['id']
            else:
                require(self._assessment_available(connection), codes.MONITORING_ASSESSMENT_LIMIT)
                recorded = {name: window and recorded_window(window) for name, window in windows.items()}
                if not all(window is None or window_readable(window) for window in recorded.values()):
                    raise StateUnreadable
                assessment_id = uuid.uuid4()
                outcome, limitations, _ = _EVALUATORS[self.method_version](recorded['baseline'], recorded['detection'], method['configuration'])
                now = instant(self.clock().isoformat())
                connection.execute('INSERT INTO monitoring_volume_assessments(id,workspace_id,detection_window_id,baseline_window_id,pair_digest,method,outcome,limitations,recorded_by,actor_kind,recorded_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                    (assessment_id, self.workspace_id, detection_window_id, baseline_window_id, pair, Jsonb(method), outcome, Jsonb(limitations), actor.actor_id, actor.kind, now))
                if outcome == codes.SIGNIFICANT_CHANGE:
                    connection.execute('INSERT INTO monitoring_alerts(id,assessment_id,notification_id,created_at) VALUES (%s,%s,%s,%s)', (uuid.uuid4(), assessment_id, uuid.uuid4(), now))
            require(self._request_available(connection), codes.MONITORING_DETECTION_REQUEST_LIMIT)
            connection.execute('INSERT INTO monitoring_detection_requests(workspace_id,request_id,request_digest,assessment_id) VALUES (%s,%s,%s,%s)', (self.workspace_id, request_id, request_digest, assessment_id))
            return {'status': 'duplicate' if row else 'assessed', 'assessment': self._text(moment, assessment_id)}

    def requested(self, request_ids, actor):
        """Return the subset of exact detection request IDs that already have an assessment."""
        actor.require_workspace(self.workspace_id)
        ids = sorted({r for r in request_ids if isinstance(r, str)})
        if not ids:
            return frozenset()
        with self.db.connect() as connection:
            if connection.execute("SELECT to_regclass('monitoring_detection_requests') AS table_name").fetchone()['table_name'] is None:
                return frozenset()
            rows = connection.execute('SELECT request_id FROM monitoring_detection_requests WHERE workspace_id=%s AND request_id=ANY(%s)',
                                      (self.workspace_id, ids)).fetchall()
        return frozenset(r['request_id'] for r in rows)

    def _text(self, moment, assessment_id):
        """Return the document of `_read` for the older reads and the English pages: text in place of each damaged value."""
        document = self._read(moment, assessment_id, text_windows=True)
        limitations = document['limitations']
        return as_text({**document, 'limitations': [limitations] if limitations is DAMAGED else limitations})

    def _read(self, moment, assessment_id, *, text_windows=False):
        row = marked_cursor(moment.connection).execute('SELECT a.*,l.id AS alert_id,l.notification_id FROM monitoring_volume_assessments a LEFT JOIN monitoring_alerts l ON l.assessment_id=a.id WHERE a.id=%s AND a.workspace_id=%s', (assessment_id, self.workspace_id)).fetchone()
        require(row is not None, codes.MONITORING_ASSESSMENT_NOT_FOUND)
        windows, processing = self._windows(moment, row, 'display'), self._windows(moment, row, 'process')
        version = _stored_version(row['method'])
        configuration = _configuration(row['method']) if version else None
        both = [window for window in (*windows.values(), *processing.values()) if window is not None]
        comparison = None
        if version is None:
            # An unregistered stored version is reported, never re-evaluated or rewritten.
            limitations, unavailable = [codes.METHOD_VERSION_UNSUPPORTED], True
        elif configuration is None or not all(window_readable(window) for window in both):
            # A damaged document supports no comparison, and it is not evidence for a new limitation.
            unavailable = not all(_supported(window) for window in both)
            limitations = [codes.SOURCE_SUPPORT_UNAVAILABLE] if unavailable else []
        else:
            evaluate = _EVALUATORS[version]
            _, limitations, comparison = evaluate(windows['baseline'], windows['detection'], configuration)
            limitations = limitations + evaluate(processing['baseline'], processing['detection'], configuration)[1]
            unavailable = codes.SOURCE_SUPPORT_UNAVAILABLE in limitations
        if unavailable or row['outcome'] == codes.NOT_ASSESSABLE:
            comparison = None
        if text_windows:
            windows = self._windows(moment, row, 'display', as_text=True)
        # Alert evidence requires both purposes. Independent recent display reads
        # retain their own narrower permission contract.
        for name, window in windows.items():
            if window is None:
                continue
            permitted = all(window['current_permissions'].values())
            process_records = {o['observation_id']: o for o in processing[name]['observations']}
            observations = []
            for observation in window['observations']:
                processed = process_records[observation['observation_id']]
                if not permitted or processed['body'] is None:
                    observation = {**observation, 'body': None,
                        'state': observation['state'] if observation['body'] is None else
                            processed['state'] if processed['body'] is None else 'permission_denied'}
                observations.append(observation)
            windows[name] = {**window, 'support_permitted': permitted, 'observations': observations}
        return {'assessment_id': str(row['id']), 'alert_id': str(row['alert_id']) if row['alert_id'] else None,
                'notification_id': str(row['notification_id']) if row['notification_id'] else None,
                'outcome': row['outcome'], 'current_support': 'unavailable' if unavailable else 'available',
                'limitations': _limitations(row['limitations'], limitations), 'comparison': comparison,
                'method': row['method'], 'windows': windows, 'recorded_by': row['recorded_by'],
                'actor_kind': row['actor_kind'], 'recorded_at': iso(row['recorded_at'])}

    def read_assessment(self, assessment_id, actor):
        """Reopen exact original assessment and current permitted window evidence."""
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            return self._text(self.recent.snapshot(connection), assessment_id)

    def assessment(self, moment, assessment_id):
        """Return the `read_assessment` document at the moment of a recent snapshot; `moment.validity()` then covers it."""
        return self._read(moment, assessment_id)

    def newest_for_windows(self, moment, window_ids):
        """Return `{window_id: assessment document}` with the newest record of each detection window.

        Newest is the latest `recorded_at`, then the greatest ID. A window with no record, and
        each window when this optional owner is not installed, has no key.
        """
        if moment.connection.execute("SELECT to_regclass('monitoring_volume_assessments') AS relation").fetchone()['relation'] is None:
            return {}
        rows = moment.connection.execute('SELECT DISTINCT ON (detection_window_id) id,detection_window_id::text AS window_id FROM monitoring_volume_assessments '
                                         'WHERE workspace_id=%s AND detection_window_id=ANY(%s::uuid[]) ORDER BY detection_window_id,recorded_at DESC,id DESC',
                                         (self.workspace_id, list(window_ids))).fetchall()
        return {row['window_id']: self._read(moment, row['id']) for row in rows}

    def page(self, moment, *, topic=None, before=None, limit=25):
        """Return one page of the full history, newest first, and the count of the rows that the filter keeps.

        `topic` keeps the assessments whose detection window belongs to that topic ID.
        `before` is `(position, assessment_id)` of the last row of the page before; each
        row carries its own as `position`.
        """
        values = {'workspace': self.workspace_id, 'topic': topic, 'position': before and before[0], 'id': before and before[1], 'limit': limit}
        cursor = marked_cursor(moment.connection)
        rows = cursor.execute('SELECT a.id,trunc(extract(epoch FROM a.recorded_at)*1000000)::text AS position FROM monitoring_volume_assessments a '
                              'JOIN monitoring_windows w ON w.id=a.detection_window_id WHERE a.workspace_id=%(workspace)s AND (%(topic)s::uuid IS NULL OR w.topic_id=%(topic)s::uuid) '
                              'AND (%(position)s::text IS NULL OR (trunc(extract(epoch FROM a.recorded_at)*1000000),a.id)<(%(position)s::numeric,%(id)s::uuid)) '
                              'ORDER BY a.recorded_at DESC,a.id DESC LIMIT %(limit)s', values).fetchall()
        count = cursor.execute('SELECT count(*) AS n FROM monitoring_volume_assessments a JOIN monitoring_windows w ON w.id=a.detection_window_id '
                               'WHERE a.workspace_id=%(workspace)s AND (%(topic)s::uuid IS NULL OR w.topic_id=%(topic)s::uuid)', values).fetchone()['n']
        return [{**self._read(moment, row['id']), 'position': row['position']} for row in rows], count

    def alert_assessment(self, connection, alert_id):
        """Return the assessment ID of a retained alert of this workspace as text, or None; read no window, capture or policy."""
        row = connection.execute('SELECT a.id::text AS id FROM monitoring_volume_assessments a JOIN monitoring_alerts l ON l.assessment_id=a.id '
                                 'WHERE l.id=%s AND a.workspace_id=%s', (alert_id, self.workspace_id)).fetchone()
        return row and row['id']

    def read_alert(self, alert_id, actor, *, connection=None):
        """Reopen exact support; caller transactions retain policy locks through commit."""
        actor.require_workspace(self.workspace_id)
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            row = connection.execute('SELECT a.id FROM monitoring_volume_assessments a JOIN monitoring_alerts l ON l.assessment_id=a.id WHERE l.id=%s AND a.workspace_id=%s', (alert_id, self.workspace_id)).fetchone()
            require(row is not None, codes.MONITORING_ALERT_NOT_FOUND)
            return self._text(self.recent.snapshot(connection), row['id'])

    def history(self, actor):
        """List latest 100 assessments including explicit non-alert limitations."""
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            rows = connection.execute('SELECT id FROM monitoring_volume_assessments WHERE workspace_id=%s ORDER BY recorded_at DESC,id DESC LIMIT 100', (self.workspace_id,)).fetchall()
            moment = self.recent.snapshot(connection)
            return [self._text(moment, r['id']) for r in rows]

    def notifications(self, actor):
        """Read latest 100 local notifications; an uninstalled optional owner is empty."""
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            if connection.execute("SELECT to_regclass('monitoring_alerts') AS relation").fetchone()['relation'] is None:
                return []
            rows = connection.execute('SELECT a.id FROM monitoring_volume_assessments a JOIN monitoring_alerts l ON l.assessment_id=a.id WHERE a.workspace_id=%s ORDER BY l.created_at DESC,l.id DESC LIMIT 100', (self.workspace_id,)).fetchall()
            result, moment = [], self.recent.snapshot(connection)
            for row in rows:
                assessment = self._text(moment, row['id'])
                message = _message(assessment)
                result.append({'notification_id': assessment['notification_id'], 'alert_id': assessment['alert_id'],
                    'created_at': assessment['recorded_at'], 'href': '/monitoring/alerts/' + assessment['alert_id'],
                    'message': message, 'current_support': assessment['current_support']})
            return result

    def event_refs(self, actor, *, before=None, limit):
        """Return `{refs, next_before}`: one page of source-free alert references, newest first; no table gives no reference."""
        return alert_refs(self, _EVENTS, actor, before=before, limit=limit)

    def event_item(self, event_id, actor):
        """Return the inbox item of one notification ID with the facts of its message, or None for an unknown ID."""
        return alert_item(self, _EVENTS, actor, event_id, kind='volume', href='/monitoring/alerts/', read=self._read, facts=_event_facts)
