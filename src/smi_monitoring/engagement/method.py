"""The pure core of the matched-age native engagement method (S23): definition, sample, statistic and decision.

Each function reads plain window documents of `RecentSnapshot.window` and does no I/O. The store
checks engagement damage (`engagement_damaged`) first; the other functions trust a window that is
not damaged and give it to `recorded_window` before they read it.

Ages are integer microseconds from timezone-aware instants. The offset of a stored time and the
time zone of the database session do not change an age (G12, G31). A native post is the exact
`native_id` string: `0000123` and `123` are two posts (G15).
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass, fields
from datetime import UTC, datetime, timedelta
from typing import Any

from smi_ingestion.adapters import capabilities
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.stored_json import bounded
from smi_monitoring.alerts import store as volume_store
from smi_monitoring.contracts import require
from smi_monitoring.recent import live_page_sample
from smi_monitoring.recent.documents import recorded_window, window_damaged
from smi_monitoring.recent.route import instant

from . import codes

V1 = 'matched-age-engagement-v1'
LIVE_PAGE = 'matched-age-engagement-live-page-v1'
METHOD_VERSIONS = (V1, LIVE_PAGE)
# The version that the product compositions pass (W02, accepted 2026-12-02); an omitted argument gives V1.
PRODUCT_METHOD_VERSION = LIVE_PAGE
METHOD_NAME = 'matched_age_native_engagement'
SIGNIFICANCE = 'configured_threshold_signal'
UNCERTAINTY = 'sample_not_population'
MEASURED = 'measured'
RECEIPT_UPPER_BOUND = 'receipt_upper_bound'
MATCHED_AGE = 'matched_age'
YOUNG_AGE = 'young_age'
# The S11 capability metric that the configured `like_count` needs on a registered route (Q7).
LIKE_CAPABILITY = 'x_public_like_count'
_MICROSECOND = timedelta(microseconds=1)
_SECOND = 10**6
_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


def _integer(low: int, high: int) -> Callable[[Any], bool]:
    return lambda value: type(value) is int and low <= value <= high


# The rule of each field in definition order. `age_tolerance_seconds` also needs a value at most `reference_age_seconds`.
FIELD_RULES: dict[str, Callable[[Any], bool]] = {
    'platform': lambda value: value == 'x' and type(value) is str,
    'metric': lambda value: value == 'like_count' and type(value) is str,
    'unit': lambda value: value == 'likes' and type(value) is str,
    'statistic': lambda value: value == 'median' and type(value) is str,
    'reference_age_seconds': _integer(60, 604_800),
    'age_tolerance_seconds': _integer(0, 604_800),
    'indexing_delay_seconds': _integer(0, 3_600),
    'minimum_sample_posts': _integer(1, 100),
    'minimum_increase': _integer(1, 10**15),
    'minimum_ratio': _integer(2, 100),
    'missing_value_policy': lambda value: type(value) is str and value in ('exclude', 'withhold'),
}


def invalid_field(values: Mapping[str, Any]) -> str | None:
    """Return the first field of `FIELD_RULES` order that is missing from `values` or breaks its rule, else None.

    This is the one value rule of the definition; the configuration parser and the dataclass both call it.
    Keys of `values` outside the fields are not checked here.
    """
    for name, rule in FIELD_RULES.items():
        if name not in values or not rule(values[name]):
            return name
        if name == 'age_tolerance_seconds' and values[name] > values['reference_age_seconds']:
            return name
    return None


@dataclass(frozen=True)
class EngagementDefinition:
    """The configured engagement method: one metric, one age band, a minimum sample and the decision thresholds.

    Each field has no default. A value outside its set, a bool in place of an integer included,
    raises the `EvidenceError` `invalid_engagement_definition`.
    """

    platform: str
    metric: str
    unit: str
    statistic: str
    reference_age_seconds: int
    age_tolerance_seconds: int
    indexing_delay_seconds: int
    minimum_sample_posts: int
    minimum_increase: int
    minimum_ratio: int
    missing_value_policy: str

    def __post_init__(self) -> None:
        require(invalid_field(asdict(self)) is None, codes.INVALID_ENGAGEMENT_DEFINITION)


DEFINITION_FIELDS = tuple(field.name for field in fields(EngagementDefinition))


def method_document(version: str, definition: EngagementDefinition) -> dict[str, Any]:
    """Return the pinned method document of AC4."""
    return {'name': METHOD_NAME, 'version': version, 'definition': asdict(definition), 'significance': SIGNIFICANCE, 'uncertainty': UNCERTAINTY}


def stored_version(method: Any) -> str | None:
    """Return the version of a stored method document when it is a registered version, else None."""
    version = method.get('version') if isinstance(method, dict) and bounded(method) else None
    return version if isinstance(version, str) and version in METHOD_VERSIONS else None


def stored_definition(method: Any) -> EngagementDefinition | None:
    """Return the definition of a stored method document, or None when it cannot be read or the dataclass refuses it (G35)."""
    definition = method.get('definition') if isinstance(method, dict) and bounded(method) else None
    if not isinstance(definition, dict) or set(definition) != set(DEFINITION_FIELDS):
        return None
    try:
        return EngagementDefinition(**definition)
    except EvidenceError:
        return None


def number(twice: int, divisor: int = 2) -> int | float:
    """Return `twice / divisor` in the number form of G11: a JSON integer when the value is whole, else a float."""
    return twice // divisor if twice % divisor == 0 else twice / divisor


def engagement_damaged(window: dict, policy: Callable[[Any], dict | None]) -> bool:
    """Return whether a window has engagement damage (G4 to G7): the one damage rule of the engagement owner.

    `window` is a `RecentSnapshot.window` document from a marked cursor and `policy` is
    `RecentSnapshot.policy`. The window is damaged when `window_damaged` of the recent owner (S22) is
    true, when the topic `cadence_minutes` is not an integer from 1 to 1,440, or when `acquisition`
    holds `route` with a value that is not a string or `synthetic` with a value that is not a boolean.
    """
    if window_damaged(window, policy):
        return True
    cadence = window['configuration'].get('cadence_minutes')
    acquisition = window['acquisition']
    if not (type(cadence) is int and 1 <= cadence <= 1440):
        return True
    return ('route' in acquisition and not isinstance(acquisition['route'], str)
            or 'synthetic' in acquisition and type(acquisition['synthetic']) is not bool)


@dataclass(frozen=True)
class Member:
    """One counted native post: the observation UUID of its chosen capture, the metric value and the age in microseconds."""

    observation_id: str
    value: int
    age: int


@dataclass(frozen=True)
class Sample:
    """The sample of one window (G14). `members` is sorted by observation UUID; `unknown_time` marks a member with no measurement age."""

    members: tuple[Member, ...]
    missing: int
    out_of_band: int
    unknown_time: bool
    basis: str

    def statistic(self) -> int:
        """Return two times the median of the values (an integer); the sample must not be empty."""
        values = sorted(member.value for member in self.members)
        middle = len(values) // 2
        return 2 * values[middle] if len(values) % 2 else values[middle - 1] + values[middle]

    def median_age_seconds(self) -> int | float:
        """Return the median age of the members in seconds, in the number form."""
        ages = sorted(member.age for member in self.members)
        middle = len(ages) // 2
        twice = 2 * ages[middle] if len(ages) % 2 else ages[middle - 1] + ages[middle]
        return number(twice, 2 * _SECOND)

    def support_ids(self) -> list[str]:
        return [member.observation_id for member in self.members]

    def digest_part(self) -> dict[str, Any]:
        """Return the part of one window in the input digest; it holds no text, time or native ID (G31)."""
        return {'members': [[member.observation_id, member.value, member.age] for member in self.members],
                'missing': self.missing, 'out_of_band': self.out_of_band}


def _receipt_basis(window: dict, version: str) -> bool:
    return version == LIVE_PAGE and live_page_sample(window) != 'not_live'


def _time(value: Any) -> datetime | None:
    return None if value is None else instant(value)


def window_sample(window: dict, definition: EngagementDefinition, version: str) -> Sample:
    """Return the sample of one recorded window that is not damaged (definitions of the contract, G2, G8, G12 to G15).

    The measurement time of a capture is `metric_measured_at`, or the window `metrics_retrieved_at`
    under LIVE_PAGE for a live window. A post counts once, with its chosen capture: the in-band
    capture with a body and the newest measurement time, then the smallest `capture_id`, then the
    smallest observation UUID. Only the key `like_count` in `body.metrics` decides a value; the
    stored `missing_fields` is not read.
    """
    receipt = _receipt_basis(window, version)
    retrieved = _time(window['metrics_retrieved_at']) if receipt else None
    reference, tolerance = definition.reference_age_seconds * _SECOND, definition.age_tolerance_seconds * _SECOND
    # The in-band captures with a body of each post: (newest measurement first, capture_id, observation UUID, age, capture).
    posts: dict[str, list[tuple[int, str, str, int, dict]]] = {}
    known: set[str] = set()
    unknown = False
    for capture in window['observations']:
        published = _time(capture['published_at'])
        measured = retrieved if receipt else _time(capture['metric_measured_at'])
        if published is None or measured is None:
            unknown = True
            continue
        age = (measured - published) // _MICROSECOND
        known.add(capture['native_id'])
        if abs(age - reference) <= tolerance and capture['body'] is not None:
            order = -((measured - _EPOCH) // _MICROSECOND)
            posts.setdefault(capture['native_id'], []).append((order, capture['capture_id'], capture['observation_id'], age, capture))
    members, missing = [], 0
    for candidates in posts.values():
        *_, age, chosen = min(candidates, key=lambda item: item[:3])
        metrics = chosen['body']['metrics']
        if definition.metric in metrics:
            members.append(Member(chosen['observation_id'], metrics[definition.metric], age))
        else:
            missing += 1
    return Sample(tuple(sorted(members, key=lambda member: member.observation_id)), missing, len(known - set(posts)), unknown,
                  RECEIPT_UPPER_BOUND if receipt else MEASURED)


def window_limitations(window: dict, sample: Sample, definition: EngagementDefinition, version: str) -> set[str]:
    """Return the window-level limitations of AC3 of one recorded window that is not damaged."""
    limitations = set()
    if not window['support_permitted'] or any(capture['body'] is None for capture in window['observations']):
        limitations.add(codes.SOURCE_SUPPORT_UNAVAILABLE)
    sample_class = live_page_sample(window) if version == LIVE_PAGE else 'not_live'
    status = window['coverage'].get('collection_status')
    if sample_class == 'incomplete' or sample_class == 'not_live' and status != 'complete':
        limitations.add(codes.COLLECTION_INCOMPLETE)
    if sample_class == 'saturated_sample':
        limitations.add(codes.COLLECTION_SATURATED)
    if sample.unknown_time:
        limitations.add(codes.MEASUREMENT_TIME_UNKNOWN)
    route = window['acquisition'].get('route')
    try:
        if LIKE_CAPABILITY not in capabilities.entry(route).metrics:
            limitations.add(codes.METRIC_CAPABILITY_ABSENT)
    except EvidenceError:
        pass  # `unknown_source_route`: a route outside the S11 registry gives no limitation.
    if definition.age_tolerance_seconds > window['configuration']['cadence_minutes'] * 60 + definition.indexing_delay_seconds:
        limitations.add(codes.AGE_TOLERANCE_EXCEEDS_CADENCE)
    # A known missing value applies whatever other limitation the window has (Q6).
    if definition.missing_value_policy == 'withhold' and sample.missing:
        limitations.add(codes.METRIC_VALUE_MISSING)
    # The sample size needs every member with a body and an age; a lost body or an unknown time already withholds the window.
    if not limitations & {codes.SOURCE_SUPPORT_UNAVAILABLE, codes.MEASUREMENT_TIME_UNKNOWN} and len(sample.members) < definition.minimum_sample_posts:
        limitations.add(codes.ENGAGEMENT_SAMPLE_BELOW_MINIMUM)
    return limitations


@dataclass(frozen=True)
class WindowResult:
    """The sample of one window and its window-level limitations."""

    sample: Sample
    limitations: frozenset[str]


def window_result(window: dict, definition: EngagementDefinition, version: str) -> WindowResult:
    """Return the sample and the window-level limitations of one window that is not damaged."""
    recorded = recorded_window(window)
    sample = window_sample(recorded, definition, version)
    return WindowResult(sample, frozenset(window_limitations(recorded, sample, definition, version)))


@dataclass(frozen=True)
class Evaluation:
    """The result of one pair: the outcome, the sorted limitations, the comparison or None, and the input digest."""

    outcome: str
    limitations: list[str]
    comparison: dict[str, Any] | None
    input_digest: str


def _side(sample: Sample) -> dict[str, Any]:
    return {'value': number(sample.statistic()), 'sample': len(sample.members), 'missing': sample.missing, 'out_of_band': sample.out_of_band,
            'support_ids': sample.support_ids(), 'median_age_seconds': sample.median_age_seconds()}


def evaluate(baseline: dict | None, detection: dict, definition: EngagementDefinition, version: str) -> Evaluation:
    """Return the evaluation of a pair of windows that are not damaged (AC3, AC4).

    The pair limitations come from the shared comparability rule of the volume owner; the window
    limitations come from `window_limitations` of each window. With no limitation, the decision is
    `significant_change` when T >= B + 2 x `minimum_increase` and T >= `minimum_ratio` x B, with
    B and T two times the baseline and detection medians; else `no_change`.
    """
    recorded = {'baseline': baseline and recorded_window(baseline), 'detection': recorded_window(detection)}
    limitations = set(volume_store.comparability(recorded['baseline'], recorded['detection']))
    results: dict[str, WindowResult | None] = {name: None if window is None else window_result(window, definition, version) for name, window in recorded.items()}
    for result in results.values():
        if result is not None:
            limitations |= result.limitations
    parts = {name: result and result.sample.digest_part() for name, result in results.items()}
    digest = hashlib.sha256(json.dumps(parts, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    if limitations:
        return Evaluation(codes.NOT_ASSESSABLE, sorted(limitations), None, digest)
    before, after = results['baseline'], results['detection']
    if before is None or after is None:  # A null baseline is the limitation `baseline_missing`, so this is not reached.
        raise ValueError('a pair without limitations has two windows')
    b, t = before.sample.statistic(), after.sample.statistic()
    significant = t >= b + 2 * definition.minimum_increase and t >= definition.minimum_ratio * b
    basis = RECEIPT_UPPER_BOUND if RECEIPT_UPPER_BOUND in (before.sample.basis, after.sample.basis) else MEASURED
    comparison = {'statistic': definition.statistic, 'metric': definition.metric, 'unit': definition.unit, 'age_basis': basis,
                  'label': YOUNG_AGE if basis == RECEIPT_UPPER_BOUND else MATCHED_AGE,
                  'baseline': _side(before.sample), 'detection': _side(after.sample),
                  'increase': number(t - b), 'ratio': number(t, b) if b else None}
    return Evaluation(codes.SIGNIFICANT_CHANGE if significant else codes.NO_CHANGE, [], comparison, digest)
