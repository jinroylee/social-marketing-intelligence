"""The bounded history read: one page of interval rows with one metric, under one recent moment.

This owner holds no SQL and stores nothing. It calls `RecentMonitoring`, `RecentPolling`,
`QuantitativeAlerts`, `SemanticAlerts` and the registered series, and it composes their
answers. The sample rule is `live_page_sample` of the recent owner.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from psycopg import Rollback
from psycopg.pq import TransactionStatus

from smi_ingestion.evidence import EvidenceError
from smi_ingestion.stored_json import DAMAGED
from smi_monitoring.alerts import QuantitativeAlerts
from smi_monitoring.alerts import codes as volume_codes
from smi_monitoring.contracts import require
from smi_monitoring.polling import RecentPolling
from smi_monitoring.polling.store import INDEXING_DELAY
from smi_monitoring.recent import RecentMonitoring, live_page_sample
from smi_monitoring.recent.documents import window_readable
from smi_monitoring.recent.route import instant
from smi_monitoring.recent.rules import policy_readable
from smi_monitoring.recent.snapshot import PURPOSES, RecentSnapshot
from smi_monitoring.recent.store import settings_readable
from smi_monitoring.semantic import SemanticAlerts
from smi_monitoring.semantic.method import METHOD_VERSIONS

from . import codes
from .intervals import Interval, overlaps, timeline

POSTS_VERSION = 'window-distinct-posts-v1'
CONTROVERSY_VERSION = 'controversy-input-posts-v1'
# The metrics of later specs: each has a unit and no installed method until a series registers its key.
DECLARED = {'matched_age_likes': 'likes', 'coded_negative_share': 'percent'}
MAX_LIMIT = 50
DEFAULT_LIMIT = 12
MAX_SUPPORT_IDS = 200
MAX_COUNT = 2**53 - 1
MAX_TEXT = 80
_POINT_KEYS = frozenset({'value', 'unit', 'bound', 'numerator', 'denominator', 'support_ids', 'measurement_age_seconds', 'reason', 'assessment_id', 'comparison'})
_COMPARISON_KEYS = frozenset({'state', 'outcome', 'assessment_id', 'baseline_window_id'})
_METHOD_KEY = re.compile(r'[a-z][a-z0-9_]{0,79}')
_VERSION = re.compile(r'[a-z0-9][a-z0-9.-]{0,79}')
_CURSOR = re.compile(r'(-?[0-9]{1,20})\.(-?[0-9]{1,20})\.([0-9a-f]{64})')
# The status and the reason of a readable window by its class; each other class is `collected`.
_CLASS_STATES: dict[str, tuple[str, str | None]] = {'incomplete': (codes.PARTIAL, codes.PARTIAL_COLLECTION), 'missing': (codes.MISSING, codes.COLLECTION_MISSING)}
_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)

ReadPoints = Callable[[RecentSnapshot, dict, tuple[str, ...]], dict[str, dict]]


@dataclass(frozen=True)
class _Series:
    """One metric. `read_points` is None for a declared metric with no installed method."""

    unit: str
    version: str | None = None
    read_points: ReadPoints | None = None
    # The points of this series also have `method_version`, the stored version of each assessment.
    stored_version: bool = False


@dataclass(frozen=True)
class _Sample:
    """What the documents of one window say at the moment: the status, the bound of a count and the members in order."""

    document: dict
    status: str
    reason: str | None
    bound: str
    members: dict[str, Any]


def parse_cursor(cursor: Any) -> tuple[str, str, str]:
    """Return `(position, read time, digest)` of a cursor, or raise `invalid_monitoring_cursor` for another form."""
    parsed = _CURSOR.fullmatch(cursor) if isinstance(cursor, str) else None
    if parsed is None:
        raise EvidenceError(codes.INVALID_MONITORING_CURSOR)
    return parsed[1], parsed[2], parsed[3]


def _comparison(state: str = codes.NOT_ASSESSED, *, outcome: str | None = None, assessment_id: str | None = None, baseline: str | None = None) -> dict[str, Any]:
    return {'state': state, 'outcome': outcome, 'assessment_id': assessment_id, 'baseline_window_id': baseline}


def _null_point(unit: str, reason: str | None, *, assessment_id: str | None = None, comparison: dict | None = None) -> dict[str, Any]:
    return {'value': None, 'unit': unit, 'bound': None, 'numerator': None, 'denominator': None, 'support_ids': [], 'measurement_age_seconds': None,
            'reason': reason, 'assessment_id': assessment_id, 'comparison': comparison or _comparison()}


def _count_point(value: int, denominator: int, support_ids: list[str], bound: str, *, assessment_id: str | None = None, comparison: dict | None = None) -> dict[str, Any]:
    return {**_null_point('posts', None, assessment_id=assessment_id, comparison=comparison), 'value': value, 'bound': bound, 'numerator': value,
            'denominator': denominator, 'support_ids': support_ids}


def _finite(value: Any) -> bool:
    """Whether `value` is a number of 0 or more that a 64-bit float can hold."""
    try:
        return type(value) in (int, float) and value >= 0 and math.isfinite(float(value))
    except OverflowError:
        return False


def _identity(value: Any) -> bool:
    try:
        return isinstance(value, str) and str(uuid.UUID(value)) == value
    except ValueError:
        return False


def _count(value: Any) -> bool:
    return type(value) is int and 0 <= value <= MAX_COUNT


def _text(value: Any) -> bool:
    """Whether `value` is a short string that the reply can encode."""
    return isinstance(value, str) and len(value) <= MAX_TEXT and value.encode(errors='replace').decode() == value


def _valid_comparison(comparison: Any) -> bool:
    return (isinstance(comparison, dict) and set(comparison) == _COMPARISON_KEYS
            and isinstance(comparison['state'], str) and comparison['state'] in codes.COMPARISON_STATES
            and (comparison['outcome'] is None or _text(comparison['outcome']))
            and all(comparison[name] is None or _identity(comparison[name]) for name in ('assessment_id', 'baseline_window_id')))


def valid_point(point: Any, unit: str) -> bool:
    """Whether one registered point obeys each rule of the registration contract (`docs/monitoring.md`)."""
    if not isinstance(point, dict) or set(point) != _POINT_KEYS or point['unit'] != unit or not _valid_comparison(point['comparison']):
        return False
    if not (point['assessment_id'] is None or _identity(point['assessment_id'])):
        return False
    support, value, numerator, denominator = point['support_ids'], point['value'], point['numerator'], point['denominator']
    if not isinstance(support, list) or len(support) > MAX_SUPPORT_IDS or not all(map(_identity, support)):
        return False
    if value is None:
        return (isinstance(point['reason'], str) and point['reason'] in codes.POINT_REASONS and support == []
                and all(point[name] is None for name in ('bound', 'numerator', 'denominator', 'measurement_age_seconds')))
    if not _finite(value) or unit == 'posts' and type(value) is not int:
        return False
    if point['reason'] is not None or not isinstance(point['bound'], str) or point['bound'] not in codes.BOUNDS or not _count(denominator):
        return False
    if not (unit == 'likes' if numerator is None else _count(numerator) and numerator <= denominator):
        return False
    return point['measurement_age_seconds'] is None or _finite(point['measurement_age_seconds'])


def _micros(value: datetime) -> str:
    return str((value - _EPOCH) // timedelta(microseconds=1))


def _iso(value: datetime | None) -> str | None:
    return None if value is None else value.isoformat()


class MonitoringHistory:
    """Read the interval history of one topic. The caller supplies the four owners; this class builds none of them."""

    def __init__(self, recent: RecentMonitoring, polling: RecentPolling, volume: QuantitativeAlerts, controversy: SemanticAlerts):
        self.recent, self.polling, self.volume, self.controversy = recent, polling, volume, controversy
        self._series: dict[str, _Series] = {'posts': _Series('posts', POSTS_VERSION, self._posts),
                                            **{key: _Series(unit) for key, unit in DECLARED.items()},
                                            'controversy_inputs': _Series('posts', CONTROVERSY_VERSION, self._controversy_inputs, stored_version=True)}

    # Metrics.

    def register(self, method_key: str, version: str, read_points: ReadPoints, *, unit: str) -> None:
        """Add one series; a bad argument or a key with an installed method raises `ValueError` and changes nothing.

        `read_points(moment, topic, window_ids)` gets the window IDs of one page and returns
        `{window_id: point}` under the lock and the clock of the moment. It must do no
        external I/O. A point has no `method_version`: this owner adds `version`. See `valid_point`.
        """
        if not isinstance(method_key, str) or not _METHOD_KEY.fullmatch(method_key):
            raise ValueError('invalid method key')
        if not isinstance(version, str) or not _VERSION.fullmatch(version):
            raise ValueError('invalid method version')
        if not isinstance(unit, str) or unit not in codes.UNITS or unit != DECLARED.get(method_key, unit):
            raise ValueError('invalid unit')
        if not callable(read_points):
            raise ValueError('invalid read_points')
        if method_key in self._series and self._series[method_key].read_points is not None:
            raise ValueError('registered method key')
        self._series[method_key] = _Series(unit, version, read_points)

    def metrics(self) -> list[dict[str, Any]]:
        """Return each metric with its version, unit, state and reason, in the order of the selector."""
        return [{'metric_key': key, 'version': series.version, 'unit': series.unit,
                 'state': codes.AVAILABLE if series.read_points else codes.UNAVAILABLE,
                 'reason': None if series.read_points else codes.METHOD_NOT_INSTALLED} for key, series in self._series.items()]

    # The read.

    def read(self, topic_key: str, actor, *, metric_key: str = 'posts', from_time: datetime | str | None = None, to_time: datetime | str | None = None,
             cursor: str | None = None, limit: int = DEFAULT_LIMIT) -> tuple[dict[str, Any], dict[str, Any]]:
        """Return `(data, validity)` of one page, newest interval first, at one moment of the recent owner.

        `validity` is that of the moment after every point is read. An unknown topic raises
        `monitoring_topic_not_found`; a cursor of another scope or of changed evidence raises
        `invalid_monitoring_cursor`. The read writes nothing except the reconciliation and the
        purge of the owners that it calls.
        """
        series = self._series.get(metric_key)
        if series is None:
            raise EvidenceError(codes.INVALID_MONITORING_METRIC)
        bounds = [value if value is None else instant(value.isoformat() if isinstance(value, datetime) else value) for value in (from_time, to_time)]
        given = None if cursor is None else parse_cursor(cursor)
        with self.recent.moment(actor) as moment:
            topic = moment.topic(topic_key)
            scope = self.scope(topic, metric_key, *bounds)
            if given is not None:
                require(given[2] == self._digest(moment, topic, scope, given[0], given[1]), codes.INVALID_MONITORING_CURSOR)
            rows = timeline(moment.window_spans(topic), **self.polling.schedule(moment, topic), now=moment.now, indexing_delay=INDEXING_DELAY)
            latest = next((row for row in rows if row.window is not None), None)
            rows = [row for row in rows if overlaps(row, *bounds) and (given is None or int(_micros(row.end)) < int(given[0]))]
            page, more = rows[:limit], len(rows) > limit
            intervals = self._intervals(moment, topic, page, series)
            following = self.cursor(moment, topic, scope, _micros(page[-1].end)) if more else None
            metrics = self.metrics()
            data = {'topic_key': topic['topic_key'], 'metric': next(item for item in metrics if item['metric_key'] == metric_key), 'metrics': metrics,
                    'limit': limit, 'from_time': _iso(bounds[0]), 'to_time': _iso(bounds[1]),
                    'latest_window_id': latest.window['window_id'] if latest and latest.window else None, 'latest_window_end': _iso(latest.end if latest else None),
                    'loaded_from': _iso(min((row.start for row in page if row.start is not None), default=None)),
                    'loaded_to': _iso(max((row.end for row in page), default=None)), 'intervals': intervals, 'next_cursor': following}
            return data, moment.validity()

    def scope(self, topic: dict, metric_key: str, from_time: datetime | None, to_time: datetime | None) -> list:
        """Return what a cursor belongs to: the topic, the metric with its version and the range."""
        return [str(topic['id']), metric_key, self._series[metric_key].version, _iso(from_time), _iso(to_time)]

    def cursor(self, moment: RecentSnapshot, topic: dict, scope: list, position: str) -> str:
        """Return the cursor for the rows that end before `position`, in microseconds from the epoch."""
        read_time = _micros(moment.now)
        return f'{position}.{read_time}.{self._digest(moment, topic, scope, position, read_time)}'

    @staticmethod
    def _digest(moment: RecentSnapshot, topic: dict, scope: list, position: str, read_time: str) -> str:
        text = json.dumps([position, read_time, *scope, moment.history_frontier(topic, position, read_time)], separators=(',', ':'))
        return hashlib.sha256(text.encode()).hexdigest()

    def _intervals(self, moment: RecentSnapshot, topic: dict, page: list[Interval], series: _Series) -> list[dict[str, Any]]:
        windows = [row.window for row in page if row.window is not None]
        samples = {window['window_id']: self._sample(moment, window['window_id']) for window in windows}
        lineage = self.polling.window_lineage(moment, topic, [{'id': window['window_id'], 'configuration': None, 'window_end': None} for window in windows])
        activations = {window['window_id']: line['activation_id'] for window, line in zip(windows, lineage, strict=True)}
        points = self._points(moment, topic, samples, series)
        result = []
        for row in page:
            item: dict[str, Any] = {'interval_key': row.key, 'interval_start': _iso(row.start), 'interval_end': _iso(row.end), 'interval_count': row.count,
                    'status': row.status, 'reason': row.reason, 'window_id': None, 'topic_version': row.topic_version, 'activation_id': row.activation_id,
                    'sample_kind': None, 'collection_saturated': None, 'metrics_retrieved_at': None, 'joins_previous': row.joins_previous, 'point': None}
            if row.window is not None:
                window_id, flag = row.window['window_id'], row.window['synthetic']
                sample = samples[window_id]
                item |= {'status': sample.status, 'reason': sample.reason, 'window_id': window_id, 'activation_id': activations[window_id],
                         'sample_kind': DAMAGED if type(flag) is not bool else codes.SYNTHETIC_SAMPLE if flag else codes.LIVE_PAGE_SAMPLE,
                         **{name: sample.document[name] for name in ('collection_saturated', 'metrics_retrieved_at')}, 'point': points.get(window_id)}
            result.append(item)
        return result

    @staticmethod
    def _sample(moment: RecentSnapshot, window_id: str) -> _Sample:
        """Classify one window from the rules of the recent owner. Lost support comes before a document that cannot be read."""
        document = moment.window(window_id)
        configuration, members = document['configuration'], document['observations']
        named = configuration.get('source_policy_id') if isinstance(configuration, dict) else None
        contexts = {member['policy_context_id'] for member in members} | ({named} if isinstance(named, str) else set())
        policies = {context: moment.policy(context) for context in contexts}
        damaged = {context for context, row in policies.items() if row is not None and not policy_readable(row['document'], row['context_id'])}
        # A purged capture has its own state. With a damaged policy, a body can be withheld and still be stored.
        lost = (any(not moment.allows(context, purpose) for context in contexts - damaged for purpose in PURPOSES)
                or any(member['body'] is None and (member['state'] != 'permission_denied' or member['policy_context_id'] not in damaged) for member in members))
        collection = document['coverage'].get('collection_status') if isinstance(document['coverage'], dict) else None
        sample = live_page_sample(document)
        if sample == 'not_live':
            sample = {'complete': 'complete_sample', 'partial': 'incomplete', 'missing': 'missing'}.get(collection if isinstance(collection, str) else '', '')
        readable = not damaged and window_readable(document) and settings_readable(configuration) and sample != ''
        if lost or not readable:
            state: tuple[str, str | None] = (codes.UNAVAILABLE, codes.SUPPORT_UNAVAILABLE if lost else codes.WINDOW_UNREADABLE)
        else:
            state = _CLASS_STATES.get(sample, (codes.COLLECTED, None))
        return _Sample(document, *state, codes.EXACT if sample == 'complete_sample' else codes.LOWER_BOUND,
                       {member['observation_id']: member['native_id'] for member in members})

    # Points.

    def _points(self, moment: RecentSnapshot, topic: dict, samples: dict[str, _Sample], series: _Series) -> dict[str, dict]:
        """Return the checked point of each window of the page; no key for a metric with no installed method."""
        if series.read_points is None:
            return {}
        given = self._called(moment, topic, tuple(samples), series.read_points, series) if samples else {}
        result: dict[str, dict] = {}
        for window_id, sample in samples.items():
            method_version: str | None = None if series.stored_version else series.version
            if given is None:
                point = _null_point(series.unit, codes.POINT_UNREADABLE)
            elif window_id not in given:
                point = _null_point(series.unit, codes.NOT_ASSESSED)
            else:
                checked, method_version = given[window_id]
                point = _null_point(series.unit, codes.POINT_UNREADABLE) if checked is None else checked
            if sample.status in (codes.UNAVAILABLE, codes.MISSING):
                comparison = point['comparison']
                if comparison['outcome'] is not None or comparison['state'] in (codes.AVAILABLE, codes.COMPARISON_NOT_ASSESSABLE):
                    comparison = _comparison(codes.WITHHELD, assessment_id=comparison['assessment_id'])
                point = _null_point(series.unit, sample.reason, assessment_id=point['assessment_id'], comparison=comparison)
            result[window_id] = {**point, 'support_ids': [identity for identity in point['support_ids'] if identity in sample.members], 'method_version': method_version}
        return result

    @staticmethod
    def _called(moment: RecentSnapshot, topic: dict, window_ids: tuple[str, ...], read_points: ReadPoints,
                series: _Series) -> dict[str, tuple[dict | None, str | None]] | None:
        """Call one series in a savepoint and check each point. Return `(point, method version)` of each window of the result.

        A point is None when `valid_point` refuses it; the other points stay. None in place of the
        result marks an error or a result of a bad shape. In each of these cases the savepoint
        rolls back, so nothing that the series wrote stays. A lost connection is not a failure of
        the series: the error goes on to the caller.
        """
        try:
            with moment.connection.transaction() as savepoint:
                given = read_points(moment, topic, window_ids)
                if not isinstance(given, dict) or not all(isinstance(key, str) and key in window_ids for key in given):
                    raise TypeError('a series returns points for the given window IDs')
                result: dict[str, tuple[dict | None, str | None]] = {}
                for window_id, point in given.items():
                    version = series.version
                    if series.stored_version:
                        point = dict(point)
                        version = point.pop('method_version')
                    result[window_id] = (point if valid_point(point, series.unit) else None, version)
                if any(point is None for point, _ in result.values()):
                    raise Rollback(savepoint)
        except Exception:
            if moment.connection.info.transaction_status == TransactionStatus.UNKNOWN:
                raise
            return None
        return result

    def _posts(self, moment: RecentSnapshot, topic: dict, window_ids: tuple[str, ...]) -> dict[str, dict]:
        """The distinct native posts of each window, with the state of its newest volume comparison."""
        assessments, points = self.volume.newest_for_windows(moment, window_ids), {}
        for window_id in window_ids:
            sample = self._sample(moment, window_id)
            points[window_id] = _count_point(len(set(sample.members.values())), len(sample.members), list(sample.members), sample.bound,
                                             comparison=self._volume_comparison(assessments.get(window_id)))
        return points

    @staticmethod
    def _volume_comparison(row: dict | None) -> dict[str, Any]:
        if row is None:
            return _comparison()
        outcome, baseline = row['outcome'], row['windows']['baseline']
        if row['current_support'] == 'unavailable' or outcome not in volume_codes.VOLUME_OUTCOMES:
            return _comparison(codes.WITHHELD, assessment_id=row['assessment_id'])
        state = codes.COMPARISON_NOT_ASSESSABLE if outcome == volume_codes.NOT_ASSESSABLE else codes.AVAILABLE
        return _comparison(state, outcome=outcome, assessment_id=row['assessment_id'], baseline=baseline and baseline['window_id'])

    def _controversy_inputs(self, moment: RecentSnapshot, topic: dict, window_ids: tuple[str, ...]) -> dict[str, dict]:
        """The distinct native posts that the model read in the newest usable assessment of each window. It is an input and not a finding."""
        points = {}
        for window_id, row in self.controversy.newest_for_windows(moment, window_ids).items():
            stored = row['method'].get('version') if isinstance(row['method'], dict) else None
            judgments = row['judgments']
            if row['usable'] and judgments is not DAMAGED and DAMAGED not in judgments:
                sample = self._sample(moment, window_id)
                read = [identity for identity in row['input_observation_ids'] if identity in sample.members]
                point = _count_point(len({sample.members[identity] for identity in read}), len(set(sample.members.values())), read, sample.bound,
                                     assessment_id=row['assessment_id'])
            else:
                registered = isinstance(stored, str) and stored in METHOD_VERSIONS
                point = _null_point('posts', codes.ASSESSMENT_NOT_USABLE if registered else codes.METHOD_VERSION_UNSUPPORTED, assessment_id=row['assessment_id'])
            points[window_id] = {**point, 'method_version': stored if _text(stored) else None}
        return points
