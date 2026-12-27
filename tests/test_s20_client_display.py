"""S20 AC16: each code map of the monitoring client holds exactly the codes that its owner can write (rows E55, E57, E58, E60, E124).

One reader (`client_maps`) gives the client maps. A set with a Python constant is compared with that constant; a closed set that
the owner holds as literals is compared with literals here.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from smi_costs import codes as cost_codes
from smi_monitoring.alerts import codes as volume_codes
from smi_monitoring.alerts import store as volume_method
from smi_monitoring.engagement import codes as engagement_codes, method as engagement
from smi_monitoring.polling.codes import POLLING_CODES
from smi_monitoring.recent.codes import RECENT_X_CODES
from smi_monitoring.recent.sample import SAMPLE_CLASSES
from smi_monitoring.semantic import codes as controversy_codes
from smi_monitoring.semantic import method as controversy_method
from smi_monitoring.semantic.shift import codes as shift_codes
from smi_review.monitoring_reads import M1_REASONS, POLLING_STATES, TEXT_CODES
from smi_runtime.codes import COMPONENT_STATES, INSTANCE_STATES, STORED_REASONS

ROOT = Path(__file__).parents[1]
# A missing Node fails the test: tests/client/AGENTS.md forbids a skip of a missing prerequisite.
NODE = shutil.which('node') or 'node'

OWNER_SETS = {
    'reason': set(M1_REASONS),
    'limitation': set(volume_codes.VOLUME_LIMITATIONS | controversy_codes.CONTROVERSY_LIMITATIONS | engagement_codes.ENGAGEMENT_LIMITATIONS
                      | shift_codes.SHIFT_LIMITATIONS),
    'position': set(controversy_method.POSITIONS),
    'captureState': {'available', 'source_withdrawn', 'retention_expired', 'source_retention_unavailable', 'permission_denied'},
    'pollingState': set(POLLING_STATES),
    'stalled': {'invalid_recent_x_window', 'recent_x_window_limit', 'recent_x_observation_limit', 'live_x_literal_query_required',
                'live_x_recent_time_limit', 'live_x_request_byte_limit', 'monitoring_poll_occurrence_limit'},
    'blocker': {'monitoring_state_unreadable', 'recent_x_window_limit', 'recent_x_observation_limit', 'recent_x_collection_not_permitted',
                'live_x_literal_query_required', 'live_x_recent_time_limit', 'live_x_request_byte_limit', 'monitoring_poll_already_active',
                'monitoring_poll_occurrence_limit', 'monitoring_poll_activation_limit'},
    'text': set(TEXT_CODES),
    'attemptState': {'waiting', 'dispatched', 'collected', 'uncertain', 'discarded'},
    'storedReason': set(STORED_REASONS | controversy_codes.CONTROVERSY_REASONS),
    'missingField': {'captured_at', 'published_at', 'metric_measured_at', 'like_count', 'repost_count', 'reply_count', 'view_count'},
    'metric': {'like_count', 'repost_count', 'reply_count', 'view_count'},
    'sampleKind': {'synthetic_sample', 'live_page_sample'},
    'sampleClass': set(SAMPLE_CLASSES),
    'collectionStatus': {'complete', 'partial', 'missing'},
    'marketCoverage': {'unknown'},
    'fieldCoverage': {'complete', 'partial', 'not_assessable'},
    'route': {'offline-x-json', 'x-recent-search'},
    'routeVersion': {'offline-x-v1', 'x-recent-search-v1'},
    'samplingMethod': {'literal-query-capture-order-v1', 'literal-query-recent-page-v1'},
    'recordSchema': {'offline-x-record-v1', 'x-api-v2-recent-v1'},
    'baselineState': {'not_periodic', 'available', 'unavailable'},
    'outcome': set(volume_codes.VOLUME_OUTCOMES | controversy_codes.CONTROVERSY_OUTCOMES | shift_codes.SHIFT_OUTCOMES),
    'status': set(controversy_codes.CONTROVERSY_STATUSES),
    'currentSupport': {'available', 'unavailable'},
    'changeStatus': {'not_assessed'},
    'actorKind': {'human', 'automation'},
    'methodName': {'distinct_native_post_volume', 'possible_quality_controversy', 'matched_age_native_engagement', shift_codes.METHOD_NAME},
    'methodVersion': {*volume_method.METHOD_VERSIONS, *controversy_method.METHOD_VERSIONS, *engagement.METHOD_VERSIONS, *shift_codes.METHOD_VERSIONS},
    'schemaVersion': {'exact-post-quality-position-v1', shift_codes.SCHEMA_VERSION},
    'significance': {'configured_threshold_signal', 'configured_mixed_position_sample_signal'},
    'executionMode': {'provider', 'simulated'},
    'execution': {'provider_enabled', 'simulated_only'},
    'measurementPolicy': {'synthetic-transport-input-bound-v1', 'verified-model-context-v1'},
    'countBound': {'exact', 'lower_bound'},
    'instanceState': set(INSTANCE_STATES),
    'componentState': {*COMPONENT_STATES, 'unrecognized'},
    'component': {'polling', 'volume', 'engagement'},
    'ageBasis': {'measured', 'receipt_upper_bound'},
    'engagementLabel': {'matched_age', 'young_age'},
    'definitionValue': {'x', 'like_count', 'likes', 'median', 'exclude', 'withhold'},
    # S24 AC15: the owner sets of `smi_monitoring.semantic.shift.codes`.
    'attitudeCode': set(shift_codes.ATTITUDE_CODES),
    'postLanguage': set(shift_codes.POST_LANGUAGES),
    'validationCheck': set(shift_codes.VALIDATION_CHECKS),
    'checkState': set(shift_codes.CHECK_STATES),
    'shiftState': set(shift_codes.SHIFT_STATES),
    'shiftDirection': set(shift_codes.SHIFT_DIRECTIONS),
    'windowRole': set(shift_codes.WINDOW_ROLES),
    'definitionVersion': {shift_codes.VOCABULARY, shift_codes.PROMPT_VERSION, shift_codes.VALIDATOR_VERSION},
}
STATEMENT_CODES = {
    'decision': {'significant_change', 'no_change', 'not_assessable', 'possible_controversy', 'no_signal', 'support_unavailable', *shift_codes.SHIFT_OUTCOMES},
    'population': {'distinct_x_posts', 'distinct_x_posts_in_age_band', 'distinct_x_posts_coded'},
    'market_coverage': {'unknown'},
    'source_coverage': {'complete_sample', 'saturated_sample', 'incomplete', 'not_live'},
    'time_window': {'baseline_and_detection', 'detection_only', 'single_window'},
    'method_versions': {'registered', 'method_version_unsupported'},
    'evidence': {'counts_exact', 'counts_lower_bound', 'counts_unavailable', 'coded_counts'},
    'uncertainty': {'uncertainty_volume_fixture', 'uncertainty_volume_live_page', 'uncertainty_controversy', 'sample_not_population',
                    'provisional_coding_not_public_opinion'},
    'freshness': {'receipt_upper_bound', 'receipt_not_recorded', 'measured'},
    'limits': {'listed', 'none'},
}
# The capability facets have the codes of the S16 screen, which `tests/test_discovery_display.py` compares with the S11 owner.
FACETS = {'configuration', 'permission', 'access', 'activationFacet', 'manifestCheck', 'prerequisite', 'operation', 'taskIntegration'}


@pytest.fixture(scope='module')
def client_maps():
    process = subprocess.run([NODE, 'tests/client/monitoring-maps.mjs'], cwd=ROOT, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
    assert process.returncode == 0, process.stdout + process.stderr
    return json.loads(process.stdout)


def differences(maps, sets):
    """`{name: (codes only in the client, codes only in the owner)}` for each unequal map; a repeated client code is a difference."""
    return {name: (sorted(set(maps.get(name, ())) - codes), sorted(codes - set(maps.get(name, ()))))
            for name, codes in sets.items() if sorted(maps.get(name, ())) != sorted(codes)}


def test_e55_e57_e124_each_client_map_equals_its_owner_set(client_maps):
    assert len(M1_REASONS) == len(set(M1_REASONS)) == 55 and 'invalid_monitoring_head' in M1_REASONS
    assert differences(client_maps['maps'], OWNER_SETS) == {}
    assert differences(client_maps['statements'], STATEMENT_CODES) == {}
    assert set(client_maps['maps']) == set(OWNER_SETS) | FACETS
    assert {name: sorted(client_maps['maps'][name]) for name in FACETS} == {name: sorted(codes) for name, codes in client_maps['discovery'].items()}
    assert set(client_maps['discovery']) == FACETS
    assert set(client_maps['statements']) == set(STATEMENT_CODES) and len(STATEMENT_CODES) == 10


def test_e57_the_reader_sees_one_removed_code(client_maps):
    """The near miss: without one code, the same comparison names that code."""
    near = {**client_maps['maps'], 'reason': [code for code in client_maps['maps']['reason'] if code != 'invalid_monitoring_head']}
    assert differences(near, OWNER_SETS) == {'reason': ([], ['invalid_monitoring_head'])}
    extra = {**client_maps['maps'], 'outcome': [*client_maps['maps']['outcome'], 'future_code']}
    assert differences(extra, OWNER_SETS) == {'outcome': (['future_code'], [])}


def test_e58_each_reason_that_an_attempt_can_store_has_a_text(client_maps):
    stored = set(client_maps['maps']['storedReason'])
    assert stored >= RECENT_X_CODES and stored >= POLLING_CODES and stored >= cost_codes.COST_CODES
