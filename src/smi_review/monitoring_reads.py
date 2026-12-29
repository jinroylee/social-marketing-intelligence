"""The S20 M1 reads MR1-MR9 and commands MC1-MC8 under ``/api/v1`` (S20 AC1-AC8, S23 AC9, S24 AC10).

Every route registers through ``decisions.reply`` (a read with its ``ReplyShape``, a command
behind the admission check). Parsers check a request in the order of the contract and return
only the first failure. Executors call only the public monitoring owners: ``RecentMonitoring``,
``RecentPolling``, ``QuantitativeAlerts``, ``SemanticAlerts``, ``EngagementAlerts``, ``SemanticShift``
and ``MonitoringStore``. One read uses one locked ``moment`` of the recent owner for all of them.
``METHODS`` holds each difference of the four assessment methods (volume, controversy, engagement
and semantic shift) as one table entry.

Owner codes map through ``m1_fault`` to a fixed error with a reason of ``M1_REASONS`` or null.
A stored value that the reader refuses is the M1 unreadable value in its own field. A stored
English sentence never leaves this module: ``text_code`` gives its code.
"""

from __future__ import annotations

import math
import re
import uuid
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass, field
from functools import cached_property
from typing import Any

import psycopg

from smi_campaigns.responses import OPERATOR_DECLARED
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_ingestion.stored_json import DAMAGED, bounded
from smi_monitoring import MonitoringStore
from smi_monitoring.alerts import QuantitativeAlerts, VolumeThreshold
from smi_monitoring.alerts import codes as volume_codes
from smi_monitoring.alerts import store as volume_method
from smi_monitoring.engagement import EngagementAlerts
from smi_monitoring.engagement import codes as engagement_codes
from smi_monitoring.engagement import method as engagement_method
from smi_monitoring.polling import RecentPolling
from smi_monitoring.polling import codes as polling_codes
from smi_monitoring.polling.store import ActivationNotFound, IntervalAttempted
from smi_monitoring.recent import RecentMonitoring, live_page_sample
from smi_monitoring.recent import codes as recent_codes
from smi_monitoring.recent.documents import LIVE_PAGE_LIMITS, OFFLINE_LIMITS, iso
from smi_monitoring.recent.route import METRICS, instant
from smi_monitoring.recent.rules import MAX_OBSERVATIONS, StateUnreadable, TopicVersionConflict, policy_readable
from smi_monitoring.recent.sample import receipt_projection
from smi_monitoring.semantic import ControversyThreshold, SemanticAlerts
from smi_monitoring.semantic import codes as controversy_codes
from smi_monitoring.semantic import method as controversy_method
from smi_monitoring.semantic.shift import SemanticShift, SemanticShiftDefinition
from smi_monitoring.semantic.shift import codes as shift_codes
from smi_monitoring.semantic.shift import method as shift_method

from .api import codes as api_codes
from .api.contracts import ApiFault, ApiRead, compose_governed
from .api.router import Route
from .decisions import reply
from .decisions.faults import head_conflict, invalid, unavailable
from .workspace import source_link

VALUE_UNREADABLE = 'monitoring_value_unreadable'
STATE_UNREADABLE = 'monitoring_state_unreadable'
FIXTURE_UNAVAILABLE = recent_codes.RECENT_X_FIXTURE_UNAVAILABLE

NOT_FOUND_REASONS = (recent_codes.MONITORING_TOPIC_NOT_FOUND, recent_codes.MONITORING_WINDOW_NOT_FOUND, recent_codes.RECENT_X_OBSERVATION_NOT_FOUND,
                     volume_codes.MONITORING_ASSESSMENT_NOT_FOUND, controversy_codes.MONITORING_SEMANTIC_ASSESSMENT_NOT_FOUND,
                     'monitoring_poll_activation_not_found')
CONFLICT_REASONS = (recent_codes.MONITORING_TOPIC_VERSION_CONFLICT, recent_codes.MONITORING_TOPIC_REQUEST_CONFLICT,
                    polling_codes.MONITORING_POLL_ACTIVATION_CONFLICT, polling_codes.MONITORING_POLL_ALREADY_ACTIVE,
                    'monitoring_poll_interval_attempted', volume_codes.DETECTION_REQUEST_CONFLICT, controversy_codes.SEMANTIC_REQUEST_CONFLICT,
                    recent_codes.RECENT_X_CAPTURE_CONFLICT, recent_codes.RECENT_X_COLLECTION_NOT_PERMITTED, recent_codes.MONITORING_TOPIC_LIMIT,
                    recent_codes.MONITORING_TOPIC_REVISION_LIMIT, polling_codes.MONITORING_POLL_ACTIVATION_LIMIT,
                    polling_codes.MONITORING_POLL_OCCURRENCE_LIMIT, recent_codes.RECENT_X_WINDOW_LIMIT, recent_codes.RECENT_X_OBSERVATION_LIMIT,
                    volume_codes.MONITORING_ASSESSMENT_LIMIT, volume_codes.MONITORING_DETECTION_REQUEST_LIMIT,
                    controversy_codes.MONITORING_SEMANTIC_ASSESSMENT_LIMIT, controversy_codes.MONITORING_SEMANTIC_REQUEST_LIMIT)
RECONCILIATION_REASONS = (STATE_UNREADABLE,)
INVALID_REASONS = ('invalid_monitoring_request', 'invalid_monitoring_head', recent_codes.INVALID_MONITORING_TOPIC_KEY,
                   recent_codes.INVALID_MONITORING_TOPIC, recent_codes.INVALID_MONITORING_TOPIC_QUERY,
                   recent_codes.INVALID_MONITORING_TOPIC_CADENCE_MINUTES, recent_codes.INVALID_MONITORING_TOPIC_WINDOW_MINUTES,
                   recent_codes.INVALID_MONITORING_TOPIC_MAX_RECORDS, recent_codes.INVALID_MONITORING_TOPIC_RETENTION_HOURS,
                   recent_codes.MONITORING_SOURCE_POLICY_NOT_FOUND, recent_codes.INVALID_RECENT_X_WINDOW,
                   recent_codes.INVALID_RECENT_X_TIME, recent_codes.RECENT_X_TIMEZONE_REQUIRED, 'monitoring_activation_confirmation_required',
                   polling_codes.LIVE_X_LITERAL_QUERY_REQUIRED, polling_codes.LIVE_X_RECENT_TIME_LIMIT, polling_codes.LIVE_X_REQUEST_BYTE_LIMIT,
                   volume_codes.INVALID_MONITORING_WINDOW_ID, 'invalid_monitoring_cursor')
CONFIGURATION_REASONS = (recent_codes.MONITORING_OPERATOR_REQUIRED, FIXTURE_UNAVAILABLE, volume_codes.VOLUME_THRESHOLD_UNCONFIGURED,
                         controversy_codes.CONTROVERSY_THRESHOLD_UNCONFIGURED, controversy_codes.MODEL_ROUTE_UNAVAILABLE,
                         controversy_codes.MODEL_CREDENTIAL_UNAVAILABLE, controversy_codes.MODEL_TRANSPORT_CLASSIFICATION_MISMATCH,
                         controversy_codes.MODEL_LIVE_DISABLED, engagement_codes.ENGAGEMENT_DEFINITION_UNCONFIGURED,
                         shift_codes.SEMANTIC_SHIFT_DEFINITION_UNCONFIGURED)
# The closed reason list of every M1 error, in contract order; the client map has one entry for each.
M1_REASONS = (*NOT_FOUND_REASONS, *CONFLICT_REASONS, *RECONCILIATION_REASONS, *INVALID_REASONS, *CONFIGURATION_REASONS)
RECEIPT_STATUSES = ('configured', polling_codes.ACTIVATED, 'paused', polling_codes.COLLECTED, 'assessed', polling_codes.DUPLICATE)
RECEIPT_KEYS = ('status', 'topic_key', 'version', 'activation_id', 'window_id', 'assessment_id', 'alert_id', 'outcome')
POLLING_STATES = ('not_activated', 'paused', 'reactivation_required', 'interval_blocked', 'stalled', 'active')

# The installed suggestions for a new topic; `ReviewApp(topic_defaults=...)` replaces some of them.
DEFAULT_SETTINGS = {'query': 'cushion', 'cadence_minutes': 60, 'window_minutes': 120, 'max_records': 50,
                    'retention_hours': 24, 'source_policy_id': 'offline-x'}
SETTING_TYPES = {name: type(value) for name, value in DEFAULT_SETTINGS.items()}
MAX_VERSION = 2_147_483_647
MAX_COUNT = 2_147_483_647
MAX_METRIC = 10**15
MEMBER_CURSOR = 100
INVESTIGATION_TEXT = 500

_TOPIC_KEY = re.compile(r'[a-z0-9_-]{1,80}')
_LIMIT = re.compile(r'[1-9][0-9]{0,2}')
_OFFSET = re.compile(r'0|[1-9][0-9]{0,4}')
_POSITION = r'-?[0-9]{1,20}|-?Infinity'
_WINDOW_CURSOR = re.compile(_POSITION)
_HISTORY_CURSOR = re.compile(rf'({_POSITION})\.([0-9a-f-]{{36}})')
_LONGEST_POSITION = '-' + '9' * 20
_FIXTURE_TIME = ('invalid_recent_x_time', 'recent_x_timezone_required')
# The codes that only the offline file read, or the check of its record times, raises.
_FIXTURE_CODES = frozenset({
    'recent_x_route_unavailable', 'recent_x_file_limit', 'invalid_recent_x_fixture', 'invalid_recent_x_coverage',
    'recent_x_file_record_limit', 'invalid_recent_x_record', 'invalid_recent_x_capture_id', 'invalid_recent_x_native_id',
    'invalid_recent_x_text', 'invalid_recent_x_metrics', 'invalid_recent_x_source_time'})


@dataclass
class Page:
    """One parsed page request. The executor sets ``positions``, the order key of each row, for the reply cursor."""

    limit: int
    key: str = ''
    method: str = ''
    topic: str | None = None
    before: Any = None
    offset: int = 0
    positions: list[str] = field(default_factory=list)


def _paged(page: str, longest: str) -> reply.ReplyShape:
    return reply.ReplyShape(VALUE_UNREADABLE, page, VALUE_UNREADABLE, lambda query, items, held: query.positions[held - 1], longest)


def _offset_paged(page: str, longest: int) -> reply.ReplyShape:
    return reply.ReplyShape(VALUE_UNREADABLE, page, VALUE_UNREADABLE, lambda query, items, held: str(query.offset + held), str(longest))


def _capped(name: str, identity: str, count: str) -> reply.CappedList:
    return reply.CappedList((name,), frozenset({identity}), count, name + '_truncated')


SHAPES = {
    'topics': reply.ReplyShape(VALUE_UNREADABLE, lists=(_capped('topics', 'topic_key', 'topic_count'), _capped('policies', 'context_id', 'policy_count'))),
    'topic': reply.ReplyShape(VALUE_UNREADABLE, lists=(_capped('revisions', 'version', 'revision_count'),
                                                     _capped('activations', 'activation_id', 'activation_count'),
                                                     _capped('attempts', 'occurrence_id', 'attempt_count'))),
    'windows': _paged('windows', _LONGEST_POSITION),
    'captures': _offset_paged('captures', MAX_OBSERVATIONS),
    'window': _offset_paged('members', MEMBER_CURSOR),
    'capture': reply.ReplyShape(VALUE_UNREADABLE),
    'assessments': _paged('assessments', _LONGEST_POSITION + '.' + str(uuid.UUID(int=0))),
    'assessment': reply.ReplyShape(VALUE_UNREADABLE, lists=(_capped('judgments', 'observation_id', 'judgment_count'),)),
    'snapshots': reply.ReplyShape(VALUE_UNREADABLE, lists=(_capped('investigations', 'investigation_id', 'investigation_count'),))}


# Stored values: each function returns the value, or the M1 unreadable value for a value that its owner does not write.

def unreadable() -> dict[str, str]:
    """The M1 unreadable value."""
    return reply.unreadable(VALUE_UNREADABLE)


def is_unreadable(value: Any) -> bool:
    """Whether ``value`` is the M1 unreadable value."""
    return value == unreadable()


def _checked(value: Any, valid: bool) -> Any:
    return value if valid else unreadable()


def text(value: Any) -> Any:
    """A stored string."""
    return _checked(value, isinstance(value, str))


def flag(value: Any) -> Any:
    """A stored boolean."""
    return _checked(value, type(value) is bool)


def count(value: Any, low: int = 0, high: int = MAX_COUNT) -> Any:
    """A stored integer inside its bound."""
    return _checked(value, type(value) is int and low <= value <= high)


def version(value: Any) -> Any:
    """A stored topic or policy version."""
    return count(value, 1, MAX_VERSION)


def seconds(value: Any) -> Any:
    """A stored finite duration."""
    return _checked(value, type(value) in (int, float) and 0 <= value <= MAX_COUNT and math.isfinite(value))


def time(value: Any) -> Any:
    """A stored time that the reader can convert to UTC."""
    if isinstance(value, str):
        try:
            instant(value)
            return value
        except EvidenceError:
            pass
    return unreadable()


def _or_null(read: Callable[[Any], Any]) -> Callable[[Any], Any]:
    return lambda value: None if value is None else read(value)


def _one_of(*values: str) -> Callable[[Any], Any]:
    return lambda value: _checked(value, isinstance(value, str) and value in values)


def fields(document: Any, kinds: Mapping[str, Callable[[Any], Any]], required: tuple[str, ...] = ()) -> Any:
    """The known fields of one stored document. A missing ``required`` field is unreadable; an unknown field does not show."""
    if not isinstance(document, dict):
        return unreadable()
    return {name: read(document[name]) if name in document else unreadable() for name, read in kinds.items() if name in document or name in required}


def codes(value: Any) -> Any:
    """A stored list of codes."""
    return _checked(value, isinstance(value, list) and all(isinstance(code, str) for code in value))


def _nested(kinds: Mapping[str, Callable[[Any], Any]]) -> Callable[[Any], Any]:
    return lambda value: fields(value, kinds)


SETTINGS = {'query': text, 'cadence_minutes': lambda v: count(v, 1, 1440), 'window_minutes': lambda v: count(v, 1, 10080),
            'max_records': lambda v: count(v, 1, 100), 'retention_hours': lambda v: count(v, 1, 720), 'source_policy_id': text}
POLICY = {'can_process': flag, 'can_display': flag, 'can_retain': flag, 'revoked': flag, 'expires_at': _or_null(time)}
COVERAGE = {'collection_status': text, 'market_coverage': text, 'scanned_records': count, 'unassessable_records': count,
            'duplicate_records': count, 'withdrawn_records': count, 'record_limit_reached': flag, 'selected_records': count,
            'query': text, 'field_coverage': text, 'publication_from': time, 'publication_before': time,
            'baseline': lambda v: _checked(v, v is None)}
_SAMPLING = {'method': _one_of('literal-query-capture-order-v1', 'literal-query-recent-page-v1'),
             'record_schema': _one_of('offline-x-record-v1', 'x-api-v2-recent-v1'),
             'file_record_limit': count, 'file_byte_limit': count, 'max_seconds': count}
_BOUNDS = dict.fromkeys(('max_requests', 'max_records', 'max_response_bytes', 'max_request_bytes', 'minimum_interval_seconds',
                         'max_elapsed_seconds', 'socket_timeout_seconds'), count)
ACQUISITION = {'route': _one_of('offline-x-json', 'x-recent-search'), 'version': _one_of('offline-x-v1', 'x-recent-search-v1'),
               'synthetic': flag, 'declared_coverage': text, 'fixture_sha256': text, 'response_id': text, 'response_sha256': text,
               'requests': count, 'bytes_read': count, 'request_bytes': count, 'response_status': count, 'cooldown_seconds': count,
               'elapsed_seconds': seconds, 'returned_records': count, 'pagination_remaining': flag, 'retrieved_at': time,
               'operation_id': text, 'policy_context_id': text, 'policy_version': version, 'max_records': count,
               'sampling': _nested(_SAMPLING), 'bounds': _nested(_BOUNDS)}
CONFIGURATION = {**dict.fromkeys(('model', 'model_version', 'scope_id', 'rate_version', 'input_weight', 'cached_weight', 'cache_write_weight',
                                  'output_weight', 'measurement_policy', 'execution_mode', 'provider', 'execution'), text),
                 **dict.fromkeys(('max_input_tokens', 'max_output_tokens', 'max_request_bytes', 'max_response_bytes', 'timeout_seconds'), count),
                 'model_contract_version': _or_null(text),
                 # M2 AC8: present only for an endpoint that is not the default one and for a model outside the verified contract.
                 'endpoint': text, 'model_contract': _one_of(OPERATOR_DECLARED)}
USAGE = dict.fromkeys(('input_tokens', 'output_tokens', 'total_tokens', 'cached_tokens', 'cache_write_tokens', 'reasoning_tokens'), count)
_MISSING_FIELDS = ('captured_at', 'published_at', 'metric_measured_at', *METRICS)
COMPARISON = ('baseline_posts', 'detection_posts', 'increase_posts', 'ratio')
POSITIONS = controversy_method.POSITIONS


# Stored sentences (S20-G24): (field, method version or route identity) -> (code, the sentence that the producer writes).

def _sentences() -> dict[tuple[str, Any], tuple[str, str]]:
    volume = {name: volume_method.method_document(name, VolumeThreshold(1, 1, 2)) for name in volume_method.METHOD_VERSIONS}
    controversy = {name: controversy_method.method_document(ControversyThreshold(1, 1), name) for name in controversy_method.METHOD_VERSIONS}
    return {('limits', ('offline-x-json', 'offline-x-v1')): ('limits_offline_fixture', OFFLINE_LIMITS),
            ('limits', ('x-recent-search', 'x-recent-search-v1')): ('limits_live_page', LIVE_PAGE_LIMITS),
            **{('metric', name): ('metric_distinct_posts', document['metric']) for name, document in volume.items()},
            **{('uncertainty', name): ('uncertainty_volume_fixture' if name == volume_method.V1 else 'uncertainty_volume_live_page',
                                       document['uncertainty']) for name, document in volume.items()},
            **{('uncertainty', name): ('uncertainty_controversy', document['uncertainty']) for name, document in controversy.items()}}


SENTENCES = _sentences()
TEXT_CODES = tuple(dict.fromkeys(code for code, _ in SENTENCES.values()))


def text_code(name: str, selector: Any, stored: Any) -> Any:
    """The code of one stored sentence, or the unreadable value when the registry holds no entry or another sentence."""
    try:
        entry = SENTENCES.get((name, selector))
    except TypeError:
        entry = None
    return entry[0] if entry is not None and stored == entry[1] else unreadable()


# Projections of owner documents.

def settings_data(document: Any) -> Any:
    """The six settings of one stored revision."""
    return fields(document, SETTINGS, tuple(SETTINGS))


def policy_data(row: dict | None) -> Any:
    """One stored source policy, or null for a context that has none. An unreadable document shows no usable flag."""
    if row is None:
        return None
    document = fields(row['document'], POLICY, tuple(POLICY))
    if is_unreadable(document) or not policy_readable(row['document'], row['context_id']) and not any(map(is_unreadable, document.values())):
        document = {name: unreadable() for name in POLICY}
    return {'context_id': text(row['context_id']), 'version': version(row['version']), **document}


def revision_data(row: dict | None) -> Any:
    """One topic revision, or the unreadable value when the current version has none."""
    if row is None:
        return unreadable()
    return {'version': version(row['version']), 'settings': settings_data(row['document']), 'request_id': text(row['request_id']),
            'recorded_by': text(row['recorded_by']), 'recorded_at': time(iso(row['recorded_at']))}


def attempt_data(row: dict) -> dict[str, Any]:
    """One polling attempt with the counts of its stored receipt."""
    return {**{name: row[name] for name in ('occurrence_id', 'activation_id', 'operation_id', 'window_id')},
            'window_end': time(row['window_end']), 'topic_version': version(row['topic_version']), 'state': text(row['state']),
            'reason': _or_null(text)(row['reason']), 'recorded_at': time(row['recorded_at']),
            **{name: _or_null(count)(row[name]) for name in ('requests', 'bytes_read', 'response_status', 'cooldown_seconds')}}


def sample_kind(acquisition: Any) -> Any:
    """``synthetic_sample`` or ``live_page_sample`` from the stored ``synthetic`` flag; another value is unreadable."""
    synthetic = acquisition.get('synthetic') if isinstance(acquisition, dict) else None
    return unreadable() if type(synthetic) is not bool else 'synthetic_sample' if synthetic else 'live_page_sample'


def _collection_status(coverage: Any) -> Any:
    return text(coverage.get('collection_status') if isinstance(coverage, dict) else None)


def acquisition_data(document: Any) -> Any:
    """The known fields of a stored acquisition; a document below the depth bound is unreadable as a whole."""
    return fields(document, ACQUISITION)


def coverage_data(coverage: Any, acquisition: Any) -> Any:
    """The known coverage fields, with a code in place of the stored limits sentence."""
    data = fields(coverage, COVERAGE)
    if isinstance(coverage, dict) and 'limits' in coverage:
        source = (acquisition.get('route'), acquisition.get('version')) if isinstance(acquisition, dict) else None
        data['limits'] = text_code('limits', source, coverage['limits'])
    return data


def window_data(window: dict, facts: dict) -> dict[str, Any]:
    """One owner window document without its members (the MR5 fields that MR8 also shows)."""
    acquisition = window['acquisition']
    return {'window_id': window['window_id'], 'topic_key': text(window['topic_key']), 'topic_version': version(facts['topic_version']),
            'configuration': settings_data(window['configuration']), 'window_start': time(window['window_start']),
            'window_end': time(window['window_end']), 'coverage': coverage_data(window['coverage'], acquisition),
            'acquisition': acquisition_data(acquisition), 'sample_kind': sample_kind(acquisition), 'collected_by': text(window['collected_by']),
            'imported_at': time(window['imported_at']), 'collection_saturated': window['collection_saturated'],
            'metrics_retrieved_at': window['metrics_retrieved_at'], 'retrieval_bound_seconds': window['retrieval_bound_seconds'],
            'sample_class': live_page_sample(window), 'current_permissions': window['current_permissions'],
            'support_permitted': window['support_permitted'], 'member_count': facts['member_count']}


def last_collection(row: dict | None) -> dict[str, Any] | None:
    """The newest import of a topic, or null."""
    if row is None:
        return None
    receipt = receipt_projection(row['acquisition'])
    return {'window_id': str(row['id']), 'window_end': time(iso(row['window_end'])), 'imported_at': time(iso(row['imported_at'])),
            'metrics_retrieved_at': receipt['metrics_retrieved_at'], 'collection_saturated': receipt['collection_saturated'],
            'sample_kind': sample_kind(row['acquisition'])}


def _body(body: Any) -> Any:
    if body is None:
        return None
    return fields(body, {'text': text, 'metrics': _nested(dict.fromkeys(METRICS, lambda v: count(v, 0, MAX_METRIC)))}, ('text', 'metrics'))


def capture_data(record: dict) -> dict[str, Any]:
    """One owner capture document; the four source times and the import time stay separate."""
    missing = record['missing_fields']
    return {'observation_id': record['observation_id'], 'native_id': text(record['native_id']), 'capture_id': text(record['capture_id']),
            'source_reference': source_link(record['source_reference']), 'state': text(record['state']), 'body': _body(record['body']),
            **{name: _or_null(time)(record[name]) for name in ('captured_at', 'published_at', 'metric_measured_at', 'imported_at', 'retain_until')},
            'missing_fields': _checked(missing, isinstance(missing, list) and all(isinstance(name, str) and name in _MISSING_FIELDS for name in missing)),
            'policy_context_id': text(record['policy_context_id']), 'acquisition': acquisition_data(record['acquisition']),
            'metric_definitions': list(METRICS)}


def _method(assessment: dict) -> dict:
    method = assessment['method']
    return method if isinstance(method, dict) and bounded(method) else {}


def _volume_document(stored: dict) -> dict[str, Any]:
    data = fields(stored, {'name': _one_of('distinct_native_post_volume'), 'version': _one_of(*volume_method.METHOD_VERSIONS),
                           'significance': _one_of('configured_threshold_signal'),
                           'configuration': _nested(dict.fromkeys(('minimum_baseline_posts', 'minimum_increase_posts', 'minimum_ratio'),
                                                                  lambda v: count(v, 1, 100)))},
                  ('name', 'version', 'significance', 'configuration'))
    data['metric'] = text_code('metric', stored.get('version'), stored.get('metric'))
    data['uncertainty'] = text_code('uncertainty', stored.get('version'), stored.get('uncertainty'))
    return data


def _controversy_document(stored: dict) -> dict[str, Any]:
    data = fields(stored, {'name': _one_of('possible_quality_controversy'), 'version': _one_of(*controversy_method.METHOD_VERSIONS),
                           'schema_version': _one_of(controversy_method.SCHEMA_VERSION),
                           'significance': _one_of('configured_mixed_position_sample_signal'),
                           'configuration': _nested(dict.fromkeys(('minimum_concern_posts', 'minimum_counterposition_posts'), lambda v: count(v, 1, 20))),
                           'input_limit': count, 'context_byte_limit': count},
                  ('name', 'version', 'schema_version', 'significance', 'configuration', 'input_limit', 'context_byte_limit'))
    data['uncertainty'] = text_code('uncertainty', stored.get('version'), stored.get('uncertainty'))
    return data


def _definition(value: Any) -> Any:
    """A stored engagement definition that ``EngagementDefinition`` accepts, as its eleven fields (G35)."""
    definition = engagement_method.stored_definition({'definition': value})
    return unreadable() if definition is None else asdict(definition)


ENGAGEMENT_DOCUMENT = {'name': _one_of(engagement_method.METHOD_NAME), 'version': _one_of(*engagement_method.METHOD_VERSIONS),
                       'definition': _definition, 'significance': _one_of(engagement_method.SIGNIFICANCE),
                       'uncertainty': _one_of(engagement_method.UNCERTAINTY)}


def _engagement_document(stored: dict) -> dict[str, Any]:
    # The engagement owner stores codes, not sentences, so each key has its own reader.
    return fields(stored, ENGAGEMENT_DOCUMENT, tuple(ENGAGEMENT_DOCUMENT))


def method_data(method: str, assessment: dict) -> Any:
    """The pinned method document with codes in place of the stored sentences."""
    stored = _method(assessment)
    return METHODS[method].document(stored) if stored else unreadable()


def comparison_data(comparison: dict | None) -> dict[str, Any] | None:
    """The four owner values and the count bound; the version 1 comparison has no stored bound and is exact."""
    return comparison and {**{name: comparison[name] for name in COMPARISON}, 'count_bound': comparison.get('detection_count_bound', 'exact')}


def _number(value: Any) -> bool:
    return type(value) is int or type(value) is float and math.isfinite(value)


def amount(value: Any) -> Any:
    """A computed engagement value (a median or a median age): a finite number from 0 to 10^15 (G11)."""
    return _checked(value, _number(value) and 0 <= value <= MAX_METRIC)


def engagement_ratio(value: Any) -> Any:
    """A computed engagement ratio: a finite number from 0 to 2×10^15, the maximum ratio of half-integer medians (S23-D11)."""
    return _checked(value, _number(value) and 0 <= value <= 2 * MAX_METRIC)


def difference(value: Any) -> Any:
    """A computed engagement increase: any finite number."""
    return _checked(value, _number(value))


def identities(value: Any) -> Any:
    """A list of observation UUID texts."""
    return _checked(value, isinstance(value, list) and all(_canonical(identity) for identity in value))


ENGAGEMENT_SIDE = {'value': amount, 'sample': count, 'missing': count, 'out_of_band': count, 'support_ids': identities,
                   'median_age_seconds': amount}


def _engagement_side(value: Any) -> Any:
    return fields(value, ENGAGEMENT_SIDE, tuple(ENGAGEMENT_SIDE))


ENGAGEMENT_COMPARISON = {
    'statistic': _one_of('median'), 'metric': _one_of('like_count'), 'unit': _one_of('likes'),
    'age_basis': _one_of(engagement_method.MEASURED, engagement_method.RECEIPT_UPPER_BOUND),
    'label': _one_of(engagement_method.MATCHED_AGE, engagement_method.YOUNG_AGE),
    'baseline': _engagement_side, 'detection': _engagement_side,
    'increase': difference, 'ratio': _or_null(engagement_ratio)}
SIDES = ('baseline', 'detection')
SAMPLE_COUNTS = ('sample', 'missing', 'out_of_band')


def engagement_comparison(comparison: dict | None) -> Any:
    """The comparison of an engagement assessment (S23 AC4), each value through its reader, or null."""
    return None if comparison is None else fields(comparison, ENGAGEMENT_COMPARISON, tuple(ENGAGEMENT_COMPARISON))


def _counted_positions(assessment: dict) -> dict[str, Any] | None:
    """The position counts of a usable finding; null when a judgment is unreadable, because the counts would not be true."""
    judgments = assessment['judgments']
    if not assessment['usable'] or judgments is DAMAGED or any(judgment is DAMAGED for judgment in judgments):
        return None
    saturated = live_page_sample(assessment['window']) == 'saturated_sample'
    return {**controversy_method.position_counts(judgments), 'count_bound': 'lower_bound' if saturated else 'exact'}


def judgment_data(judgment: Any) -> Any:
    """One provisional position with its exact excerpt."""
    if judgment is DAMAGED:
        return unreadable()
    return {name: judgment[name] for name in ('observation_id', 'native_id', 'position', 'start', 'end', 'excerpt')}


def _volume_fields(row: dict) -> dict[str, Any]:
    return {'comparison': comparison_data(row['comparison'])}


def _controversy_fields(row: dict) -> dict[str, Any]:
    judgments, usage, configuration = row['judgments'], row['usage'], row['configuration']
    return {'status': text(row['status']), 'reason': _or_null(text)(row['reason']), 'usable': row['usable'], 'support_purged': row['support_purged'],
            'judgments': unreadable() if judgments is DAMAGED else [judgment_data(judgment) for judgment in judgments],
            'judgment_count': 0 if judgments is DAMAGED else len(judgments), 'judgments_truncated': False,
            'position_counts': _counted_positions(row), 'input_observation_ids': row['input_observation_ids'],
            'input_digest': text(row['input_digest']), 'configuration': fields(configuration, CONFIGURATION), 'comparison': row['comparison'],
            'generated_by': row['generated_by'], 'operation_id': row['operation_id'], 'usage': _or_null(_nested(USAGE))(usage),
            'finished_at': _or_null(time)(row['finished_at'])}


def _engagement_fields(row: dict) -> dict[str, Any]:
    return {'comparison': engagement_comparison(row['comparison'])}


def _shift_definition(value: Any) -> Any:
    """A stored shift definition that ``SemanticShiftDefinition`` accepts, as its four fields."""
    definition = shift_method.stored_definition({'definition': value})
    return unreadable() if definition is None else asdict(definition)


def _pinned(expected: Any) -> Callable[[Any], Any]:
    return lambda value: _checked(value, type(value) is type(expected) and value == expected)


# Each pinned key of the S24 method document reads only the value that the owner writes (AC7); the
# version and the definition have their own readers.
_SHIFT_PINNED = shift_method.method_document(SemanticShiftDefinition(1, 0, 1, 0), shift_codes.V1)
SHIFT_DOCUMENT = {**{name: _pinned(value) for name, value in _SHIFT_PINNED.items()},
                  'version': _one_of(*shift_codes.METHOD_VERSIONS), 'definition': _shift_definition}


def _shift_document(stored: dict) -> dict[str, Any]:
    # The shift owner stores codes, not sentences, so each key has its own reader.
    return fields(stored, SHIFT_DOCUMENT, tuple(SHIFT_DOCUMENT))


SHIFT_JUDGMENT = ('observation_id', 'window', 'native_id', 'code', 'language', 'start', 'end', 'excerpt')


def shift_judgment(judgment: Any) -> Any:
    """One provisional code with its window, its language and its exact governed excerpt (S24 AC7)."""
    return unreadable() if judgment is DAMAGED else {name: judgment[name] for name in SHIFT_JUDGMENT}


def _shift_inputs(row: dict) -> dict[str, Any]:
    """The stored input IDs of each window: a list of UUID texts, null for a missing baseline, else the unreadable value."""
    stored, windows = row['input_observation_ids'], row['windows']
    return {role: None if stored[role] is None and windows[role] is None else identities(stored[role]) for role in shift_codes.WINDOW_ROLES}


def _shift_fields(row: dict) -> dict[str, Any]:
    """The MR8 keys of a semantic shift assessment (S24 AC10) from the owner document; ``coding`` and ``comparison`` are computed by the owner."""
    judgments, validation = row['judgments'], row['validation']
    return {'status': text(row['status']), 'reason': _or_null(text)(row['reason']), 'usable': row['usable'], 'support_purged': row['support_purged'],
            'validation': unreadable() if validation is DAMAGED else validation,
            'judgments': unreadable() if judgments is DAMAGED else [shift_judgment(judgment) for judgment in judgments],
            'judgment_count': 0 if judgments is DAMAGED else len(judgments), 'judgments_truncated': False,
            'coding': row['coding'], 'comparison': row['comparison'], 'configuration': fields(row['configuration'], CONFIGURATION),
            'input_observation_ids': _shift_inputs(row), 'input_digest': text(row['input_digest']), 'generated_by': row['generated_by'],
            'operation_id': row['operation_id'], 'usage': _or_null(_nested(USAGE))(row['usage']), 'finished_at': _or_null(time)(row['finished_at'])}


# Result statement items that differ by method; `data` is the MR8 body and `main` its detection window or its one window.

def item(code: str, **values: Any) -> dict[str, Any]:
    """One result statement item."""
    return {'code': code, 'data': values}


def _posts_population(data: dict, main: dict) -> dict[str, Any]:
    return item('distinct_x_posts', topic_key=main['topic_key'])


def _age_band_population(data: dict, main: dict) -> dict[str, Any]:
    """S23 AC9a: the age band of the pinned definition, or the unreadable value for each bound."""
    document = data['method_document']
    definition = unreadable() if is_unreadable(document) else document['definition']
    band = {name: unreadable() if is_unreadable(definition) else definition[name] for name in ('reference_age_seconds', 'age_tolerance_seconds')}
    return item('distinct_x_posts_in_age_band', topic_key=main['topic_key'], **band)


def _bounded_counts(counts: dict | None, names: tuple[str, ...]) -> dict[str, Any]:
    code = 'counts_unavailable' if counts is None else 'counts_lower_bound' if counts['count_bound'] == 'lower_bound' else 'counts_exact'
    return item(code, **{name: counts and counts[name] for name in names})


def _at(document: Any, name: str) -> Any:
    return unreadable() if is_unreadable(document) else document[name]


def _sample_counts(data: dict) -> dict[str, Any]:
    """S23 AC9a: the six sample counts of both windows, each null when the comparison is null."""
    comparison = data['comparison']
    values = {f'{side}_{name}': None if comparison is None else _at(comparison[side], name) for side in SIDES for name in SAMPLE_COUNTS}
    return item('counts_unavailable' if comparison is None else 'counts_exact', **values)


def _coded_population(data: dict, main: dict) -> dict[str, Any]:
    return item('distinct_x_posts_coded', topic_key=main['topic_key'])


CODED_COUNTS = ('negative', 'resolved', 'coded')


def _coded_counts(data: dict) -> dict[str, Any]:
    """S24 AC10: the negative, resolved and coded posts of both windows, or ``counts_unavailable`` with null values.

    A baseline that was not coded (a snapshot) gives null baseline counts beside the detection counts.
    """
    coding = data['coding']
    detection = None if is_unreadable(coding) else coding[shift_codes.DETECTION]
    values = {f'{role}_{name}': None if detection is None or coding[role] is None else coding[role][name]
              for role in shift_codes.WINDOW_ROLES for name in CODED_COUNTS}
    return item('counts_unavailable' if detection is None else 'coded_counts', **values)


def _receipt_freshness(data: dict, main: dict) -> dict[str, Any]:
    return item('receipt_not_recorded' if main['metrics_retrieved_at'] is None else 'receipt_upper_bound',
                metrics_retrieved_at=main['metrics_retrieved_at'], retrieval_bound_seconds=main['retrieval_bound_seconds'], recorded_at=data['recorded_at'])


def _age_basis_freshness(data: dict, main: dict) -> dict[str, Any]:
    """S23 AC9a: `receipt_upper_bound` for LIVE_PAGE and a `complete_sample` detection window, else `measured`."""
    document = data['method_document']
    live = (not is_unreadable(document) and document['version'] == engagement_method.LIVE_PAGE and main['sample_class'] == 'complete_sample')
    basis = engagement_method.RECEIPT_UPPER_BOUND if live else engagement_method.MEASURED
    return item(basis, age_basis=basis, metrics_retrieved_at=main['metrics_retrieved_at'], retrieval_bound_seconds=main['retrieval_bound_seconds'],
                recorded_at=data['recorded_at'])


@dataclass(frozen=True)
class Method:
    """One M1 assessment method (S23 AC9): each two-way method branch of S20 is one field here.

    A ``pair`` method compares a detection window with a baseline window or null; the other method
    judges one window. ``document`` projects a stored method document that is a bounded object,
    ``fields`` gives the method keys of MR8 from the owner document, and ``population``,
    ``evidence`` and ``freshness`` give those three items of the result statement. The rows of a
    ``claim`` method carry the status and the reason of their claim (MR7).
    """

    versions: tuple[str, ...]
    not_found: str
    pair: bool
    document: Callable[[dict], dict[str, Any]]
    fields: Callable[[dict], dict[str, Any]]
    population: Callable[[dict, dict], dict[str, Any]]
    evidence: Callable[[dict], dict[str, Any]]
    freshness: Callable[[dict, dict], dict[str, Any]]
    claim: bool = False


METHODS = {
    'volume': Method(volume_method.METHOD_VERSIONS, volume_codes.MONITORING_ASSESSMENT_NOT_FOUND, True, _volume_document, _volume_fields,
                     _posts_population, lambda data: _bounded_counts(data['comparison'], COMPARISON), _receipt_freshness),
    'controversy': Method(controversy_method.METHOD_VERSIONS, controversy_codes.MONITORING_SEMANTIC_ASSESSMENT_NOT_FOUND, False,
                          _controversy_document, _controversy_fields, _posts_population,
                          lambda data: _bounded_counts(data['position_counts'], POSITIONS), _receipt_freshness, claim=True),
    'engagement': Method(engagement_method.METHOD_VERSIONS, volume_codes.MONITORING_ASSESSMENT_NOT_FOUND, True, _engagement_document,
                         _engagement_fields, _age_band_population, _sample_counts, _age_basis_freshness),
    'semantic_shift': Method(shift_codes.METHOD_VERSIONS, controversy_codes.MONITORING_SEMANTIC_ASSESSMENT_NOT_FOUND, True, _shift_document,
                             _shift_fields, _coded_population, _coded_counts, _receipt_freshness, claim=True)}


def assessment_windows(method: str, row: dict) -> dict[str, dict | None]:
    """The windows of one owner document: ``detection`` and ``baseline`` of a pair method, else ``window``."""
    return row['windows'] if METHODS[method].pair else {'window': row['window']}


def result_statement(method: str, data: dict) -> dict[str, Any]:
    """The ten statement items of one MR8 body, each ``{code, data}``, built only from the other fields of that body."""
    spec = METHODS[method]
    windows, document = data['windows'], data['method_document']
    main, baseline = windows['detection' if spec.pair else 'window'], windows.get('baseline')
    stored_version = unreadable() if is_unreadable(document) else document['version']
    uncertainty: Any = unreadable() if is_unreadable(document) else document['uncertainty']
    return {
        'decision': item('support_unavailable' if data['current_support'] == 'unavailable' else data['outcome'], outcome=data['outcome']),
        'population': spec.population(data, main),
        'market_coverage': item('unknown'),
        'source_coverage': item(main['sample_class'], sample_kind=main['sample_kind'],
                                collection_status=unreadable() if is_unreadable(main['coverage']) else main['coverage'].get('collection_status', unreadable()),
                                baseline_sample_class=baseline and baseline['sample_class']),
        'time_window': item('single_window' if not spec.pair else 'baseline_and_detection' if baseline else 'detection_only',
                            baseline_start=baseline and baseline['window_start'], baseline_end=baseline and baseline['window_end'],
                            start=main['window_start'], end=main['window_end']),
        'method_versions': item('method_version_unsupported' if is_unreadable(stored_version) else 'registered', version=stored_version),
        'evidence': spec.evidence(data),
        'uncertainty': uncertainty if is_unreadable(uncertainty) else item(uncertainty),
        'freshness': spec.freshness(data, main),
        'limits': item('listed' if data['limitations'] else 'none', limitations=data['limitations'])}


# Faults.

def m1_fault(error: Exception) -> ApiFault:
    """Map one owner refusal: the listed codes first, then the ``not_found`` and ``invalid_`` forms, else 503 ``unavailable``."""
    if isinstance(error, TopicVersionConflict):
        return head_conflict(error.code, error.expected, error.current)
    coded = {StateUnreadable: STATE_UNREADABLE, IntervalAttempted: 'monitoring_poll_interval_attempted',
             ActivationNotFound: 'monitoring_poll_activation_not_found'}
    code: str = coded[type(error)] if type(error) in coded else getattr(error, 'code', '')
    if code in NOT_FOUND_REASONS:
        return not_found(code)
    if code in CONFLICT_REASONS:
        return ApiFault(api_codes.CONFLICT, 409, api_codes.RETRY_NEW_HUMAN_REQUEST, detail={'reason': code})
    if code in RECONCILIATION_REASONS:
        return ApiFault(api_codes.CONFLICT, 409, api_codes.RETRY_OPERATOR_RECONCILIATION, detail={'reason': code})
    if code in INVALID_REASONS:
        return invalid(code)
    if code in CONFIGURATION_REASONS:
        return ApiFault(api_codes.CONFIGURATION_REQUIRED, 503, api_codes.RETRY_CONFIGURATION_REQUIRED, detail={'reason': code})
    if code.endswith('not_found'):
        return not_found(None)
    if code.startswith('invalid_'):
        return invalid()
    return unavailable()


def not_found(reason: str | None) -> ApiFault:
    """404 ``not_found`` with the reason of the read."""
    return ApiFault(api_codes.NOT_FOUND, 404, api_codes.RETRY_SAME_READ, detail={'reason': reason})


OWNER_REFUSALS = (EvidenceError, StateUnreadable, IntervalAttempted, ActivationNotFound)


def command_call(operation: Callable[..., Any], *args: Any, **options: Any) -> Any:
    """Run one owner command. A failure that is not an owner refusal reaches the router (503, retry
    ``unknown-external-response``), because the command may have written."""
    try:
        return operation(*args, **options)
    except OWNER_REFUSALS as error:
        raise m1_fault(error) from None


# Parsers.

def _canonical(value: Any) -> bool:
    try:
        return isinstance(value, str) and str(uuid.UUID(value)) == value
    except ValueError:
        return False


def query_keys(document: dict, allowed: tuple[str, ...]) -> dict[str, str]:
    """Each query key is allowed and given at most one time."""
    if not set(document) <= set(allowed) or any(len(values) != 1 for values in document.values()):
        raise invalid()
    return {name: values[0] for name, values in document.items()}


def page_limit(query: dict[str, str], highest: int, default: int) -> int:
    """The page size of a request: a decimal number from 1 to ``highest``, or ``default`` with no key."""
    raw = query.get('limit', str(default))
    if not _LIMIT.fullmatch(raw) or int(raw) > highest:
        raise invalid()
    return int(raw)


def _limited(query: dict[str, str], highest: int) -> int:
    return page_limit(query, highest, 25)


def _offset(query: dict[str, str], highest: int) -> int:
    raw = query.get('cursor', '0')
    if not _OFFSET.fullmatch(raw) or int(raw) > highest:
        raise invalid('invalid_monitoring_cursor')
    return int(raw)


def topic_path(captures: dict) -> str:
    """The topic key of the path, or 404 ``monitoring_topic_not_found`` for another form."""
    if not _TOPIC_KEY.fullmatch(captures['topic_key']):
        raise not_found('monitoring_topic_not_found')
    return captures['topic_key']


def _record_path(captures: dict, name: str, reason: str) -> str:
    if not _canonical(captures[name]):
        raise not_found(reason)
    return captures[name]


def no_query(document: dict, captures: dict) -> None:
    """MR1 and MR9: no query key."""
    query_keys(document, ())


def topic_query(document: dict, captures: dict) -> str:
    """MR2: the topic key."""
    query_keys(document, ())
    return topic_path(captures)


def windows_query(document: dict, captures: dict) -> Page:
    """MR3: the topic key, ``limit`` 1-100 and the position of the last row of the page before."""
    query = query_keys(document, ('cursor', 'limit'))
    key, limit, before = topic_path(captures), _limited(query, 100), query.get('cursor')
    if before is not None and not _WINDOW_CURSOR.fullmatch(before):
        raise invalid('invalid_monitoring_cursor')
    return Page(limit, key=key, before=before)


def captures_query(document: dict, captures: dict) -> Page:
    """MR4: the topic key, ``limit`` 1-100 and a decimal cursor 0-20,000."""
    query = query_keys(document, ('cursor', 'limit'))
    key, limit = topic_path(captures), _limited(query, 100)
    return Page(limit, key=key, offset=_offset(query, MAX_OBSERVATIONS))


def window_query(document: dict, captures: dict) -> Page:
    """MR5: the window ID, ``limit`` 1-100 and a decimal cursor 0-100."""
    query = query_keys(document, ('cursor', 'limit'))
    key, limit = _record_path(captures, 'window_id', 'monitoring_window_not_found'), _limited(query, 100)
    return Page(limit, key=key, offset=_offset(query, MEMBER_CURSOR))


def capture_query(document: dict, captures: dict) -> str:
    """MR6: the observation ID."""
    query_keys(document, ())
    return _record_path(captures, 'observation_id', 'recent_x_observation_not_found')


def assessments_query(document: dict, captures: dict) -> Page:
    """MR7: the method, ``limit`` 1-50, the position and ID of the last row before, and an optional topic key."""
    query = query_keys(document, ('method', 'topic', 'cursor', 'limit'))
    if query.get('method') not in METHODS:
        raise not_found('monitoring_assessment_not_found')
    limit, before, topic = _limited(query, 50), None, query.get('topic')
    if 'cursor' in query:
        parsed = _HISTORY_CURSOR.fullmatch(query['cursor'])
        if parsed is None or not _canonical(parsed[2]):
            raise invalid('invalid_monitoring_cursor')
        before = (parsed[1], parsed[2])
    if topic is not None and not _TOPIC_KEY.fullmatch(topic):
        raise not_found('monitoring_topic_not_found')
    return Page(limit, method=query['method'], topic=topic, before=before)


def assessment_query(document: dict, captures: dict) -> tuple[str, str]:
    """MR8: the method and the assessment ID."""
    query_keys(document, ())
    method = captures['method']
    if method not in METHODS:
        raise not_found('monitoring_assessment_not_found')
    return method, _record_path(captures, 'assessment_id', METHODS[method].not_found)


def _command_topic(captures: dict) -> str:
    if not _TOPIC_KEY.fullmatch(captures['topic_key']):
        raise invalid('invalid_monitoring_topic_key')
    return captures['topic_key']


def _payload(document: dict, *, head: bool) -> dict:
    """The body shape, then ``expected_head``. The router has checked the envelope keys and ``request_id``."""
    if 'target' in document or not isinstance(document.get('payload'), dict) or not head and 'expected_head' in document:
        raise invalid('invalid_monitoring_request')
    return document['payload']


def _head(document: dict, *, create: bool = False) -> int:
    """The topic version. MC1 also takes null for a topic that does not exist, which is the owner version 0."""
    value = document.get('expected_head', False)
    if create and value is None:
        return 0
    if type(value) is not int or not 1 <= value <= MAX_VERSION:
        raise invalid('invalid_monitoring_head')
    return value


def _exact(payload: dict, types: Mapping[str, type | tuple[type, ...]], reason: str = 'invalid_monitoring_request') -> dict:
    """The payload has exactly the keys of ``types``, each with its JSON type (a boolean is not an integer)."""
    for name, kinds in types.items():
        if name not in payload or type(payload[name]) not in (kinds if isinstance(kinds, tuple) else (kinds,)):
            raise invalid(reason)
    if len(payload) != len(types):
        raise invalid(reason)
    return payload


def _window_ids(payload: dict, *names: str) -> dict:
    if not all(payload[name] is None or _canonical(payload[name]) for name in names):
        raise invalid('invalid_monitoring_window_id')
    return payload


def configure_command(document: dict, captures: dict) -> dict:
    """MC1: the topic key, the head (null creates) and exactly the six settings; the owner checks their ranges."""
    key, payload = _command_topic(captures), _payload(document, head=True)
    head = _head(document, create=True)
    return {'topic_key': key, 'expected_head': head, 'settings': _exact(payload, SETTING_TYPES, 'invalid_monitoring_topic'),
            'request_id': document['request_id']}


def activation_command(document: dict, captures: dict) -> dict:
    """MC2: the first window end and ``confirmed``, which must be true."""
    key, payload = _command_topic(captures), _payload(document, head=True)
    head = _head(document)
    _exact(payload, {'first_window_end': str, 'confirmed': bool})
    if payload['confirmed'] is not True:
        raise invalid('monitoring_activation_confirmation_required')
    return {'topic_key': key, 'expected_head': head, 'first_window_end': payload['first_window_end'], 'request_id': document['request_id']}


def pause_command(document: dict, captures: dict) -> dict:
    """MC3: the activation that the marketer saw."""
    key, payload = _command_topic(captures), _exact(_payload(document, head=False), {'activation_id': str})
    if not _canonical(payload['activation_id']):
        raise invalid('invalid_monitoring_request')
    return {'topic_key': key, 'activation_id': payload['activation_id']}


def collection_command(document: dict, captures: dict) -> dict:
    """MC4: the window end."""
    key, payload = _command_topic(captures), _payload(document, head=True)
    head = _head(document)
    return {'topic_key': key, 'expected_head': head, 'window_end': _exact(payload, {'window_end': str})['window_end']}


def pair_command(document: dict, captures: dict) -> dict:
    """MC5, MC7 and MC8: the detection window and the baseline window or null."""
    payload = _exact(_payload(document, head=False), {'detection_window_id': str, 'baseline_window_id': (str, type(None))})
    return {**_window_ids(payload, 'detection_window_id', 'baseline_window_id'), 'request_id': document['request_id']}


def controversy_command(document: dict, captures: dict) -> dict:
    """MC6: the window."""
    payload = _exact(_payload(document, head=False), {'window_id': str})
    return {**_window_ids(payload, 'window_id'), 'request_id': document['request_id']}


def receipt(status: str, **values: Any) -> ApiRead:
    """The M1 receipt: eight keys with IDs, a version and codes only."""
    data = {**dict.fromkeys(RECEIPT_KEYS), 'status': status, **values}
    return ApiRead(data, receipt=data)


class MonitoringReads:
    """The MR1-MR9 and MC1-MC8 executors for the actor that ``reviewer`` gives at request time."""

    def __init__(self, recent: RecentMonitoring, polling: RecentPolling, volume: QuantitativeAlerts, controversy: SemanticAlerts,
                 snapshots: MonitoringStore, reviewer: Callable[[], ActorContext], *, monitoring_operator: bool,
                 topic_defaults: dict | None = None, engagement: EngagementAlerts | None = None, semantic_shift: SemanticShift | None = None):
        """``engagement`` None makes the engagement method unconfigured (S23 AC9); ``semantic_shift`` None makes the
        semantic shift method unconfigured (S24 AC10)."""
        self.recent, self.polling, self.snapshots, self.reviewer = recent, polling, snapshots, reviewer
        self.volume, self.controversy, self._engagement, self._semantic_shift = volume, controversy, engagement, semantic_shift
        self.monitoring_operator = monitoring_operator
        self.defaults = {**DEFAULT_SETTINGS, **(topic_defaults or {})}

    @cached_property
    def engagement(self) -> EngagementAlerts:
        """The engagement owner. For None the read builds an unconfigured owner of the product version at first use, so
        the constructor needs no database."""
        if self._engagement is not None:
            return self._engagement
        return EngagementAlerts(self.recent, method_version=engagement_method.PRODUCT_METHOD_VERSION)

    @cached_property
    def semantic_shift(self) -> SemanticShift:
        """The semantic shift owner. For None the read builds an owner of the product version with no definition and no
        model at first use, so the constructor needs no database."""
        if self._semantic_shift is not None:
            return self._semantic_shift
        return SemanticShift(self.recent, method_version=shift_codes.PRODUCT_METHOD_VERSION)

    def _owner(self, method: str) -> QuantitativeAlerts | SemanticAlerts | EngagementAlerts | SemanticShift:
        owners: dict[str, QuantitativeAlerts | SemanticAlerts | EngagementAlerts | SemanticShift] = {
            'volume': self.volume, 'controversy': self.controversy, 'engagement': self.engagement, 'semantic_shift': self.semantic_shift}
        return owners[method]

    def _read(self, project: Callable[[Any], ApiRead], *, reconcile: bool = True) -> ApiRead:
        """Project one locked moment of the recent owner; a database failure is 503 with reason null."""
        try:
            with self.recent.moment(self.reviewer(), reconcile=reconcile) as moment:
                return project(moment)
        except OWNER_REFUSALS as error:
            raise m1_fault(error) from None
        except (psycopg.Error, OSError):
            raise unavailable() from None

    def _governed(self, moment, data: dict, **selection: str) -> ApiRead:
        validity = moment.validity()
        return compose_governed(data, {'recent_x': validity}, metadata={'selection': selection, 'reason': 'unavailable'},
                                request_time=validity['checked_at'])

    def _methods(self) -> dict[str, Any]:
        def configured(owner):
            return {'version': owner.method_version, 'threshold': asdict(owner.threshold) if owner.threshold is not None else None}
        definition = self.engagement.definition
        engagement = {'version': self.engagement.method_version, 'definition': None if definition is None else asdict(definition),
                      'state': 'unconfigured' if definition is None else 'ready',
                      'reason': engagement_codes.ENGAGEMENT_DEFINITION_UNCONFIGURED if definition is None else None}
        shift = self.semantic_shift
        semantic_shift = {'version': shift.method_version, 'definition': None if shift.definition is None else asdict(shift.definition),
                          'model_ready': shift.model_ready}
        return {'volume': configured(self.volume), 'controversy': {**configured(self.controversy), 'model_ready': self.controversy.model_ready},
                'engagement': engagement, 'semantic_shift': semantic_shift}

    # Reads.

    def topics(self, context, query) -> ApiRead:
        """MR1: the topics, the form defaults, the stored policies and the configured methods."""
        def project(moment):
            rows, topic_count = moment.topics()
            policies, policy_count = moment.policies()
            topics = []
            for row in rows:
                current = moment.current(row)
                document = current['document'] if current and isinstance(current['document'], dict) else {}
                topics.append({'topic_key': row['topic_key'], 'version': version(row['version']), 'query': text(document.get('query')),
                               'polling_state': self.polling.topic_state(moment, row)['polling_state'],
                               'last_collection': last_collection(moment.last_window(row))})
            data = {'topics': topics, 'topic_count': topic_count, 'topics_truncated': topic_count > len(topics), 'defaults': self.defaults,
                    'policies': [policy_data(row) for row in policies], 'policy_count': policy_count,
                    'policies_truncated': policy_count > len(policies), 'methods': self._methods(),
                    'monitoring_operator': self.monitoring_operator, 'offline_route': self.recent.route is not None, 'campaign_required': False}
            return ApiRead(data, allowed_actions=('configure_topic',) if self.monitoring_operator and moment.accepts_topic() else ())
        return self._read(project, reconcile=False)

    def topic(self, context, key: str) -> ApiRead:
        """MR2: one topic with its history, polling state, blockers and actions."""
        def project(moment):
            topic = moment.topic(key)
            revisions, revision_count = moment.revisions(topic)
            current = revision_data(moment.current(topic))
            settings = unreadable() if is_unreadable(current) else current['settings']
            context_id = unreadable() if is_unreadable(settings) else settings['source_policy_id']
            view = self.polling.topic_view(moment, topic)
            blockers = view['activation_blockers']
            activations = [{'activation_id': row['activation_id'], 'topic_version': version(row['topic_version']), 'request_id': text(row['request_id']),
                            'next_window_end': time(row['next_window_end']), 'activated_by': text(row['activated_by']),
                            'activated_at': time(row['activated_at']), 'enabled': flag(row['enabled']),
                            'checked_at': _or_null(time)(row['checked_at'])} for row in view['activations']]
            attempts = [attempt_data(row) for row in view['attempts']]
            data = {'topic_key': topic['topic_key'], 'version': version(topic['version']), 'current': current,
                    'revisions': [revision_data(row) for row in revisions], 'revision_count': revision_count,
                    'revisions_truncated': revision_count > len(revisions),
                    'policy': unreadable() if is_unreadable(context_id) else policy_data(moment.policy(context_id)), 'methods': self._methods(),
                    'polling_state': view['polling_state'], 'stalled_reason': view['stalled_reason'],
                    'activations': activations, 'activation_count': view['activation_count'],
                    'activations_truncated': view['activation_count'] > len(activations),
                    'attempts': attempts, 'attempt_count': view['attempt_count'], 'attempts_truncated': view['attempt_count'] > len(attempts),
                    'blocking_attempt': _or_null(attempt_data)(view['blocking_attempt']),
                    'last_collection': last_collection(moment.last_window(topic)),
                    'suggested_first_window_end': view['suggested_first_window_end'],
                    'activation_blockers': [STATE_UNREADABLE] if blockers is None else blockers, 'window_count': moment.window_count(topic)}
            return ApiRead(data, allowed_actions=self._topic_actions(moment, topic, data))
        return self._read(project, reconcile=False)

    def _topic_actions(self, moment, topic: dict, data: dict) -> tuple[str, ...]:
        """Each action asks the owner rule that its command asks."""
        if not self.monitoring_operator:
            return ()
        offered = {'configure_topic': moment.accepts_revision(topic), 'activate_topic': data['activation_blockers'] == [],
                   'pause_topic': data['polling_state'] not in ('not_activated', 'paused'),
                   'collect_offline': (self.recent.route is not None and moment.accepts_collection(topic, moment.settings(topic))
                                       and self.polling.activation_readable(moment.connection, topic['topic_key'])),
                   'assess_volume': self.volume.accepts_assessment(moment),
                   # `accepts_assessment` is false for an owner with no definition, so the offer needs the state `ready`.
                   'assess_engagement': self.engagement.accepts_assessment(moment),
                   'assess_controversy': self.controversy.accepts_assessment(moment),
                   # A definition, a ready model, the tables and both row limits (S24 AC10).
                   'assess_semantic_shift': self.semantic_shift.accepts_assessment(moment)}
        return tuple(name for name, offer in offered.items() if offer)

    def windows(self, context, query: Page) -> ApiRead:
        """MR3: one page of the windows of a topic, newest end first, with the lineage of the periodic windows."""
        def project(moment):
            topic = moment.topic(query.key)
            rows = moment.windows(topic, before=query.before, limit=query.limit + 1)
            more, rows = len(rows) > query.limit, rows[:query.limit]
            query.positions = [row['position'] for row in rows]
            items = []
            for row, lineage in zip(rows, self.polling.window_lineage(moment, topic, rows), strict=True):
                receipt_values = receipt_projection(row['acquisition'])
                items.append({'window_id': str(row['id']), 'topic_version': version(row['topic_version']),
                              **{name: time(iso(row[name])) for name in ('window_start', 'window_end', 'imported_at')},
                              'collected_by': text(row['collected_by']), 'collection_status': _collection_status(row['coverage']),
                              'sample_kind': sample_kind(row['acquisition']), **receipt_values, **lineage})
            return ApiRead({'topic_key': topic['topic_key'], 'windows': items, 'window_count': moment.window_count(topic),
                            'next_cursor': query.positions[-1] if more else None})
        return self._read(project, reconcile=False)

    def captures(self, context, query: Page) -> ApiRead:
        """MR4: one governed page of the distinct captures of a topic."""
        def project(moment):
            topic = moment.topic(query.key)
            records = moment.captures(topic, offset=query.offset, limit=query.limit)
            following = query.offset + len(records)
            data = {'topic_key': topic['topic_key'], 'captures': [capture_data(record) for record in records],
                    'next_cursor': str(following) if following < moment.capture_count(topic) else None}
            return self._governed(moment, data, kind='monitoring_captures', topic_key=topic['topic_key'])
        return self._read(project)

    def window(self, context, query: Page) -> ApiRead:
        """MR5: one governed window with one page of its members."""
        def project(moment):
            window = moment.window(query.key, offset=query.offset, limit=query.limit)
            facts = moment.window_facts(query.key)
            members = [capture_data(record) for record in window['observations']]
            following = query.offset + len(members)
            data = {**window_data(window, facts), 'members': members, 'next_cursor': str(following) if following < facts['member_count'] else None}
            return self._governed(moment, data, kind='monitoring_window', window_id=query.key)
        return self._read(project)

    def capture(self, context, observation_id: str) -> ApiRead:
        """MR6: one governed capture."""
        return self._read(lambda moment: self._governed(moment, capture_data(moment.capture(observation_id)),
                                                        kind='monitoring_capture', observation_id=observation_id))

    def assessments(self, context, query: Page) -> ApiRead:
        """MR7: one source-free page of the history of one method."""
        def project(moment):
            topic = moment.topic(query.topic) if query.topic is not None else None
            rows, total = self._owner(query.method).page(moment, topic=topic and topic['id'], before=query.before, limit=query.limit + 1)
            more, rows = len(rows) > query.limit, rows[:query.limit]
            query.positions = [row['position'] + '.' + row['assessment_id'] for row in rows]
            return ApiRead({'method': query.method, 'topic_key': query.topic, 'assessments': [self._history_row(query.method, row) for row in rows],
                            'assessment_count': total, 'next_cursor': query.positions[-1] if more else None})
        return self._read(project)

    def _history_row(self, method: str, row: dict) -> dict[str, Any]:
        spec = METHODS[method]
        windows = row['windows'] if spec.pair else {'detection': row['window'], 'baseline': None}
        return {'assessment_id': row['assessment_id'], 'alert_id': row['alert_id'], 'outcome': text(row['outcome']),
                'status': text(row['status']) if spec.claim else None, 'reason': _or_null(text)(row['reason']) if spec.claim else None,
                'current_support': row['current_support'], 'method_version': _one_of(*METHODS[method].versions)(_method(row).get('version')),
                'limitations': codes(row['limitations']), 'window_id': windows['detection']['window_id'],
                'baseline_window_id': windows['baseline'] and windows['baseline']['window_id'], 'recorded_by': text(row['recorded_by']),
                'actor_kind': text(row['actor_kind']), 'recorded_at': time(row['recorded_at'])}

    def assessment(self, context, query: tuple[str, str]) -> ApiRead:
        """MR8: one governed assessment with its windows and its result statement."""
        method, assessment_id = query

        def project(moment):
            row = self._owner(method).assessment(moment, assessment_id)
            windows = assessment_windows(method, row)
            data = {'assessment_id': row['assessment_id'], 'method': method, 'alert_id': row['alert_id'], 'notification_id': row['notification_id'],
                    'outcome': text(row['outcome']), 'current_support': row['current_support'], 'limitations': codes(row['limitations']),
                    'method_document': method_data(method, row),
                    'windows': {name: window and window_data(window, moment.window_facts(window['window_id'])) for name, window in windows.items()},
                    'recorded_by': text(row['recorded_by']), 'actor_kind': text(row['actor_kind']), 'recorded_at': time(row['recorded_at']),
                    **METHODS[method].fields(row)}
            data['result_statement'] = result_statement(method, data)
            return self._governed(moment, data, kind='monitoring_alert', method=method, assessment_id=assessment_id)
        return self._read(project)

    def investigations(self, context, query) -> ApiRead:
        """MR9: the newest fifty snapshot questions, each text cut at 500 code points."""
        try:
            rows, total = self.snapshots.newest_investigations(self.reviewer())
        except EvidenceError as error:
            raise m1_fault(error) from None
        except (psycopg.Error, OSError):
            raise unavailable() from None
        items = []
        for row in rows:
            texts = {name: text(row[name]) for name in ('question', 'market_context')}
            cut = [name for name, value in texts.items() if isinstance(value, str) and len(value) > INVESTIGATION_TEXT]
            items.append({'investigation_id': row['investigation_id'], **{name: value[:INVESTIGATION_TEXT] if name in cut else value for name, value in texts.items()},
                          'scope_version': version(row['scope_version']), 'insight_version': count(row['insight_version']), 'owner_id': text(row['owner_id']),
                          'created_at': time(row['created_at']), 'truncated_fields': cut})
        return ApiRead({'investigations': items, 'investigation_count': total, 'investigations_truncated': total > len(items)})

    # Commands.

    def configure(self, context, command: dict) -> ApiRead:
        """MC1: save one revision; it changes no activation."""
        found = command_call(self.recent.configure, command['topic_key'], command['settings'], self.reviewer(),
                             expected_version=command['expected_head'], request_id='m1:configure:' + command['request_id'])
        return receipt(found['status'], topic_key=command['topic_key'], version=found['version'])

    def activate(self, context, command: dict) -> ApiRead:
        """MC2: record one confirmed activation that the worker can run; it makes no request."""
        found = command_call(self.polling.activate, command['topic_key'], self.reviewer(), expected_topic_version=command['expected_head'],
                             first_window_end=command['first_window_end'], request_id='m1:activation:' + command['request_id'], require_runnable=True)
        return receipt(found['status'], topic_key=command['topic_key'], version=command['expected_head'], activation_id=found['activation_id'])

    def pause(self, context, command: dict) -> ApiRead:
        """MC3: disable the named activation; a later activation stays enabled."""
        found = command_call(self.polling.deactivate, command['topic_key'], self.reviewer(), activation_id=command['activation_id'])
        return receipt(polling_codes.DUPLICATE if found['status'] == polling_codes.DUPLICATE else 'paused', topic_key=command['topic_key'], activation_id=command['activation_id'])

    def collect(self, context, command: dict) -> ApiRead:
        """MC4: collect one offline window; every refusal of the local file is ``recent_x_fixture_unavailable``."""
        try:
            found = self.recent.poll(command['topic_key'], command['window_end'], self.reviewer(), expected_version=command['expected_head'],
                                     readable=self.polling.activation_readable)
        except OWNER_REFUSALS as error:
            code = getattr(error, 'code', None)
            if code in _FIXTURE_CODES or code in _FIXTURE_TIME and not is_unreadable(time(command['window_end'])):
                error = EvidenceError(FIXTURE_UNAVAILABLE)
            raise m1_fault(error) from None
        return receipt(found['status'], topic_key=command['topic_key'], window_id=found['window_id'])

    def assess_volume(self, context, command: dict) -> ApiRead:
        """MC5: compare two saved windows."""
        found = command_call(self.volume.detect_with_disposition, command['detection_window_id'], command['baseline_window_id'], self.reviewer(),
                             request_id='m1:volume:' + command['request_id'])
        return self._assessed(found, command['detection_window_id'])

    def assess_engagement(self, context, command: dict) -> ApiRead:
        """MC7: compare the matched-age native engagement of two saved windows (S23 AC9)."""
        found = command_call(self.engagement.assess_with_disposition, command['detection_window_id'], command['baseline_window_id'], self.reviewer(),
                             request_id='m1:engagement:' + command['request_id'])
        return self._assessed(found, command['detection_window_id'])

    def assess_controversy(self, context, command: dict) -> ApiRead:
        """MC6: claim one window and make at most one model call."""
        found = command_call(self.controversy.detect_with_disposition, command['window_id'], self.reviewer(),
                             request_id='m1:controversy:' + command['request_id'])
        return self._assessed(found, command['window_id'])

    def assess_semantic_shift(self, context, command: dict) -> ApiRead:
        """MC8: code the detection window and the baseline window or null with at most one model call (S24 AC10).

        A database failure in the finalization is not an owner refusal: it reaches the router as 503
        ``unavailable`` with no reason, and the claim stays ``in_progress``.
        """
        found = command_call(self.semantic_shift.assess_with_disposition, command['detection_window_id'], command['baseline_window_id'],
                             self.reviewer(), request_id='m1:semantic_shift:' + command['request_id'])
        return self._assessed(found, command['detection_window_id'])

    def _assessed(self, found: dict, window_id: str) -> ApiRead:
        saved = found['assessment']
        return receipt(found['status'], window_id=window_id, assessment_id=saved['assessment_id'], alert_id=saved['alert_id'], outcome=saved['outcome'])

    def routes(self) -> tuple[Route, ...]:
        topic = '/monitoring/topics/(?P<topic_key>[^/]+)'
        return (reply.read('/monitoring/topics', no_query, self.topics, SHAPES['topics']),
                reply.read(topic, topic_query, self.topic, SHAPES['topic']),
                reply.read(topic + '/windows', windows_query, self.windows, SHAPES['windows']),
                reply.read(topic + '/captures', captures_query, self.captures, SHAPES['captures']),
                reply.read('/monitoring/windows/(?P<window_id>[^/]+)', window_query, self.window, SHAPES['window']),
                reply.read('/monitoring/captures/(?P<observation_id>[^/]+)', capture_query, self.capture, SHAPES['capture']),
                reply.read('/monitoring/assessments', assessments_query, self.assessments, SHAPES['assessments']),
                reply.read('/monitoring/assessments/(?P<method>[^/]+)/(?P<assessment_id>[^/]+)', assessment_query, self.assessment, SHAPES['assessment']),
                reply.read('/monitoring/snapshots', no_query, self.investigations, SHAPES['snapshots']),
                reply.command(topic + '/revisions', configure_command, self.configure),
                reply.command(topic + '/activation', activation_command, self.activate),
                reply.command(topic + '/pause', pause_command, self.pause),
                reply.command(topic + '/collections', collection_command, self.collect),
                reply.command('/monitoring/assessments/volume', pair_command, self.assess_volume),
                reply.command('/monitoring/assessments/controversy', controversy_command, self.assess_controversy),
                reply.command('/monitoring/assessments/engagement', pair_command, self.assess_engagement),
                reply.command('/monitoring/assessments/semantic_shift', pair_command, self.assess_semantic_shift))
