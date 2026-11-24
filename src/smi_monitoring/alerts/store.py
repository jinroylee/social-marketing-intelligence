"""Source-free alert lineage; current windows supply every displayed source value."""

import uuid
from contextlib import nullcontext
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from psycopg.types.json import Jsonb

from smi_monitoring.contracts import require
from smi_monitoring.recent import RecentMonitoring, live_page_sample
from smi_monitoring.recent.route import fingerprint, instant

V1 = 'distinct-post-volume-v1'
LIVE_PAGE = 'distinct-post-volume-live-page-v1'
METHOD_VERSIONS = (V1, LIVE_PAGE)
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
            require(type(value) is int and 1 <= value <= 100, 'invalid_volume_threshold')
        require(self.minimum_ratio >= 2, 'invalid_volume_threshold')


def method_document(version, threshold):
    """Return the exact pinned method document; v1 stays byte-identical to the installed one."""
    return {'name': 'distinct_native_post_volume', 'version': version,
            'metric': 'Distinct native X posts published within the scoped window; repeated captures count once.',
            'configuration': asdict(threshold), 'significance': 'configured_threshold_signal',
            'uncertainty': _UNCERTAINTY[version]}


def _comparability(baseline, detection):
    limitations = []
    if baseline is None:
        limitations.append('baseline_missing')
    else:
        if {o['native_id'] for o in baseline['observations']} & {o['native_id'] for o in detection['observations']}:
            limitations.append('native_publication_incomparable')
        if baseline['topic_key'] != detection['topic_key']:
            limitations.append('topic_incomparable')
        bs, be = instant(baseline['window_start']), instant(baseline['window_end'])
        ds, de = instant(detection['window_start']), instant(detection['window_end'])
        if be - bs != de - ds or be > ds:
            limitations.append('windows_incomparable')
        for field in ('query', 'cadence_minutes', 'max_records', 'source_policy_id'):
            if baseline['configuration'][field] != detection['configuration'][field]:
                limitations.append(field + '_incomparable')
        for field in ('route', 'version', 'synthetic', 'sampling', 'max_records'):
            if field not in baseline['acquisition'] or field not in detection['acquisition']:
                limitations.append(field + '_unrecorded')
            elif baseline['acquisition'][field] != detection['acquisition'][field]:
                limitations.append(field + '_incomparable')
    return limitations


def _supported(window):
    return window['support_permitted'] and all(o['body'] is not None for o in window['observations'])


def _evaluate(baseline, detection, configuration):
    """Installed v1: only complete samples are assessable."""
    limitations = _comparability(baseline, detection)
    for window in (baseline, detection):
        if window is None:
            continue
        if window['coverage']['collection_status'] != 'complete':
            limitations.append('collection_incomplete')
        if not window['support_permitted'] or any(o['body'] is None for o in window['observations']):
            limitations.append('source_support_unavailable')
    if limitations:
        return 'not_assessable', sorted(set(limitations)), None
    before = len({o['native_id'] for o in baseline['observations']})
    after = len({o['native_id'] for o in detection['observations']})
    if before < configuration['minimum_baseline_posts']:
        return 'not_assessable', ['baseline_below_minimum'], None
    comparison = {'baseline_posts': before, 'detection_posts': after,
                  'increase_posts': after - before, 'ratio': after / before}
    significant = (after - before >= configuration['minimum_increase_posts']
                   and after >= before * configuration['minimum_ratio'])
    return 'significant_change' if significant else 'no_change', [], comparison


def _evaluate_live_page(baseline, detection, configuration):
    """Live-page version: the shared sample rule replaces v1's complete-only check.

    Offline windows keep the v1 rule. A live window counts only as a complete or
    saturated sample. `collection_saturated` is listed exactly when an assessed
    window's class is `saturated_sample`. A saturated baseline count is only a lower
    bound, so it is rejected before the minimum check. A saturated detection count
    is a lower bound: only a crossing is a supported claim.
    """
    limitations = _comparability(baseline, detection)
    saturated = set()
    for name, window in (('baseline', baseline), ('detection', detection)):
        if window is None:
            continue
        sample = live_page_sample(window)
        if sample == 'saturated_sample':
            saturated.add(name)
        elif sample == 'incomplete' or (sample == 'not_live' and window['coverage']['collection_status'] != 'complete'):
            limitations.append('collection_incomplete')
        if not _supported(window):
            limitations.append('source_support_unavailable')
    marks = ['collection_saturated'] if saturated else []
    if limitations or 'baseline' in saturated:
        return 'not_assessable', sorted(set(limitations + marks)), None
    before = len({o['native_id'] for o in baseline['observations']})
    after = len({o['native_id'] for o in detection['observations']})
    if before < configuration['minimum_baseline_posts']:
        return 'not_assessable', sorted({'baseline_below_minimum', *marks}), None
    comparison = {'baseline_posts': before, 'detection_posts': after, 'increase_posts': after - before,
                  'ratio': after / before, 'detection_count_bound': 'lower_bound' if saturated else 'exact'}
    significant = (after - before >= configuration['minimum_increase_posts']
                   and after >= before * configuration['minimum_ratio'])
    if significant:
        return 'significant_change', marks, comparison
    if saturated:
        return 'not_assessable', marks, None
    return 'no_change', [], comparison


_EVALUATORS = {V1: _evaluate, LIVE_PAGE: _evaluate_live_page}


def _stored_version(method):
    version = method.get('version') if isinstance(method, dict) else None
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
        `unsupported_volume_method_version` before any database use. Product
        composition omits it while W02 is open.
        """
        if method_version is _OMITTED:
            method_version = V1
        require(type(method_version) is str and method_version in METHOD_VERSIONS, 'unsupported_volume_method_version')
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

    def _windows(self, connection, row, actor, purpose):
        return {name: self.recent.read_window_in_transaction(connection, row[name + '_window_id'], actor, purpose=purpose)
                if row[name + '_window_id'] else None for name in ('baseline', 'detection')}

    def detect(self, detection_window_id, baseline_window_id, actor, *, request_id):
        """Save a configured comparison; identical requests and pairs reopen history.

        Missing baseline is a durable limitation. Changed inputs/configuration or
        actor under the same request conflict. New requests for a saved pair retain
        its first decision, including any original limitation.
        """
        if actor.kind == 'automation' and actor.actor_id in self.automations:
            actor.require_workspace(self.workspace_id)
        else:
            self.recent.require_operator(actor)
        require(self.threshold is not None, 'volume_threshold_unconfigured')
        require(isinstance(request_id, str) and 1 <= len(request_id) <= 200, 'invalid_detection_request')
        try:
            detection_window_id = str(uuid.UUID(detection_window_id))
            baseline_window_id = str(uuid.UUID(baseline_window_id)) if baseline_window_id is not None else None
        except (ValueError, TypeError, AttributeError):
            require(False, 'invalid_monitoring_window_id')
        method = method_document(self.method_version, self.threshold)
        pair = fingerprint({'detection': detection_window_id, 'baseline': baseline_window_id, 'method': method})
        request_digest = fingerprint({'pair': pair, 'actor': actor.actor_id, 'kind': actor.kind})
        with self.db.connect() as connection:
            # The public window read acquires the recent owner's workspace policy lock.
            windows = self._windows(connection, {'detection_window_id': detection_window_id,
                'baseline_window_id': baseline_window_id}, actor, 'process')
            previous = connection.execute('SELECT * FROM monitoring_detection_requests WHERE workspace_id=%s AND request_id=%s', (self.workspace_id, request_id)).fetchone()
            if previous:
                require(previous['request_digest'] == request_digest, 'detection_request_conflict')
                return self._read(connection, previous['assessment_id'], actor)
            row = connection.execute('SELECT id FROM monitoring_volume_assessments WHERE workspace_id=%s AND pair_digest=%s', (self.workspace_id, pair)).fetchone()
            if row:
                assessment_id = row['id']
            else:
                count = connection.execute('SELECT count(*) AS n FROM monitoring_volume_assessments WHERE workspace_id=%s', (self.workspace_id,)).fetchone()['n']
                require(count < 5000, 'monitoring_assessment_limit')
                assessment_id = uuid.uuid4()
                outcome, limitations, _ = _EVALUATORS[self.method_version](windows['baseline'], windows['detection'], method['configuration'])
                now = instant(self.clock().isoformat())
                connection.execute('INSERT INTO monitoring_volume_assessments(id,workspace_id,detection_window_id,baseline_window_id,pair_digest,method,outcome,limitations,recorded_by,actor_kind,recorded_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                    (assessment_id, self.workspace_id, detection_window_id, baseline_window_id, pair, Jsonb(method), outcome, Jsonb(limitations), actor.actor_id, actor.kind, now))
                if outcome == 'significant_change':
                    connection.execute('INSERT INTO monitoring_alerts(id,assessment_id,notification_id,created_at) VALUES (%s,%s,%s,%s)', (uuid.uuid4(), assessment_id, uuid.uuid4(), now))
            count = connection.execute('SELECT count(*) AS n FROM monitoring_detection_requests WHERE workspace_id=%s', (self.workspace_id,)).fetchone()['n']
            require(count < 20000, 'monitoring_detection_request_limit')
            connection.execute('INSERT INTO monitoring_detection_requests(workspace_id,request_id,request_digest,assessment_id) VALUES (%s,%s,%s,%s)', (self.workspace_id, request_id, request_digest, assessment_id))
            return self._read(connection, assessment_id, actor)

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

    def _read(self, connection, assessment_id, actor):
        row = connection.execute('SELECT a.*,l.id AS alert_id,l.notification_id FROM monitoring_volume_assessments a LEFT JOIN monitoring_alerts l ON l.assessment_id=a.id WHERE a.id=%s AND a.workspace_id=%s', (assessment_id, self.workspace_id)).fetchone()
        require(row is not None, 'monitoring_assessment_not_found')
        windows = self._windows(connection, row, actor, 'display')
        processing = self._windows(connection, row, actor, 'process')
        version = _stored_version(row['method'])
        if version is None:
            # An unregistered stored version is reported, never re-evaluated or rewritten.
            limitations, process_limits, comparison = ['method_version_unsupported'], [], None
            unavailable = True
        else:
            evaluate = _EVALUATORS[version]
            _, limitations, comparison = evaluate(windows['baseline'], windows['detection'], row['method']['configuration'])
            _, process_limits, _ = evaluate(processing['baseline'], processing['detection'], row['method']['configuration'])
            unavailable = 'source_support_unavailable' in limitations or 'source_support_unavailable' in process_limits
        if unavailable or row['outcome'] == 'not_assessable':
            comparison = None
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
                'limitations': sorted(set(row['limitations'] + limitations + process_limits)), 'comparison': comparison,
                'method': row['method'], 'windows': windows, 'recorded_by': row['recorded_by'],
                'actor_kind': row['actor_kind'], 'recorded_at': row['recorded_at'].isoformat()}

    def read_assessment(self, assessment_id, actor):
        """Reopen exact original assessment and current permitted window evidence."""
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            return self._read(connection, assessment_id, actor)

    def read_alert(self, alert_id, actor, *, connection=None):
        """Reopen exact support; caller transactions retain policy locks through commit."""
        actor.require_workspace(self.workspace_id)
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            row = connection.execute('SELECT a.id FROM monitoring_volume_assessments a JOIN monitoring_alerts l ON l.assessment_id=a.id WHERE l.id=%s AND a.workspace_id=%s', (alert_id, self.workspace_id)).fetchone()
            require(row is not None, 'monitoring_alert_not_found')
            return self._read(connection, row['id'], actor)

    def history(self, actor):
        """List latest 100 assessments including explicit non-alert limitations."""
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            rows = connection.execute('SELECT id FROM monitoring_volume_assessments WHERE workspace_id=%s ORDER BY recorded_at DESC,id DESC LIMIT 100', (self.workspace_id,)).fetchall()
            return [self._read(connection, r['id'], actor) for r in rows]

    def notifications(self, actor):
        """Read latest 100 local notifications; an uninstalled optional owner is empty."""
        actor.require_workspace(self.workspace_id)
        with self.db.connect() as connection:
            if connection.execute("SELECT to_regclass('monitoring_alerts') AS relation").fetchone()['relation'] is None:
                return []
            rows = connection.execute('SELECT a.id FROM monitoring_volume_assessments a JOIN monitoring_alerts l ON l.assessment_id=a.id WHERE a.workspace_id=%s ORDER BY l.created_at DESC,l.id DESC LIMIT 100', (self.workspace_id,)).fetchall()
            result = []
            for row in rows:
                assessment = self._read(connection, row['id'], actor)
                message = _message(assessment)
                result.append({'notification_id': assessment['notification_id'], 'alert_id': assessment['alert_id'],
                    'created_at': assessment['recorded_at'], 'href': '/monitoring/alerts/' + assessment['alert_id'],
                    'message': message, 'current_support': assessment['current_support']})
            return result
