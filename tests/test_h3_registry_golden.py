"""H3 AC14 golden test: every covered registry and named subset equals its baseline value.

The values below are literals copied from the baseline (fb3552c) emission scan and
the contract appendix. Test files keep their literals (AC12).
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

# Baseline values at fb3552c, stated as literals (AC14 golden test).

API_ERROR_CODES = frozenset({
    'configuration_required', 'conflict', 'csrf_required', 'invalid_request', 'not_found',
    'response_too_large', 'unavailable',
})

API_RETRY_KINDS = frozenset({
    'configuration-required', 'exact-local-resume', 'new-human-request', 'operator-reconciliation',
    'same-read', 'unknown-external-response',
})

API_NEXT_ACTION = {'same-read': 'retry-read', 'exact-local-resume': 'resume-local', 'new-human-request': 'new-request',
                   'operator-reconciliation': 'reconcile', 'configuration-required': 'configure', 'unknown-external-response': 'inspect'}

WAIT_CODES = frozenset({
    'provider_operation_ambiguous', 'provider_pending',
})

COST_CODES = frozenset({
    'awaiting_final_measurement', 'cost_accounting_period_inactive', 'cost_admission_conflict',
    'cost_allowance_exhausted', 'cost_ceiling_scope_mismatch', 'cost_control_missing',
    'cost_coverage_unavailable', 'cost_currency_mismatch', 'cost_measurement_basis_mismatch',
    'cost_measurement_conflict', 'cost_measurement_outside_period', 'cost_meter_failure_already_recovered',
    'cost_meter_failure_unreconciled', 'cost_meter_recovery_conflict', 'cost_operation_already_executed',
    'cost_operation_conflict', 'cost_operation_in_flight_or_uncertain', 'cost_operation_not_found',
    'cost_rate_version_mismatch', 'cost_reconciliation_conflict',
    'cost_reconciliation_target_not_outstanding', 'cost_route_conflict', 'cost_scope_conflict',
    'cost_scope_not_found', 'cost_scope_not_metered', 'cost_scope_paused', 'cost_task_attempt_required',
    'cost_task_attribution_not_found', 'cost_task_resolver_unconfigured', 'forecast_scope_has_meter',
    'invalid_cost_assumptions', 'invalid_cost_classification', 'invalid_cost_currency',
    'invalid_cost_decimal', 'invalid_cost_evidence_id', 'invalid_cost_final_outcome',
    'invalid_cost_measurement_basis', 'invalid_cost_measurement_id', 'invalid_cost_method',
    'invalid_cost_pause', 'invalid_cost_period', 'invalid_cost_provenance', 'invalid_cost_provider',
    'invalid_cost_rate_version', 'invalid_cost_reason', 'invalid_cost_reconciliation_id',
    'invalid_cost_reconciliation_targets', 'invalid_cost_reconciliation_time', 'invalid_cost_recovery_id',
    'invalid_cost_recovery_targets', 'invalid_cost_recovery_time', 'invalid_cost_request_id',
    'invalid_cost_scope_id', 'invalid_cost_service', 'invalid_cost_time', 'invalid_cost_uncertainty',
    'invalid_cost_unit', 'invalid_dispatch_guard_reason', 'provider_report_required',
    'provider_service_bound_or_meter_violated', 'synthetic_service_bound_violated',
    'unsupported_cost_route_contract',
})

COST_REFUSAL_REASONS = frozenset({
    'cost_accounting_period_inactive', 'cost_allowance_exhausted', 'cost_control_missing',
    'cost_coverage_unavailable', 'cost_scope_paused',
})

COST_PAUSED_REASONS = frozenset({
    'cost_operation_already_executed', 'cost_operation_in_flight_or_uncertain',
})

COST_METER_FAILURE_REASONS = frozenset({
    'provider_service_bound_or_meter_violated', 'synthetic_service_bound_violated',
})

COST_TEXT_FIELDS = {
    'assumptions': 'invalid_cost_assumptions',
    'evidence_id': 'invalid_cost_evidence_id',
    'measurement_id': 'invalid_cost_measurement_id',
    'method': 'invalid_cost_method',
    'provenance': 'invalid_cost_provenance',
    'provider': 'invalid_cost_provider',
    'rate_version': 'invalid_cost_rate_version',
    'reason': 'invalid_cost_reason',
    'reconciliation_id': 'invalid_cost_reconciliation_id',
    'recovery_id': 'invalid_cost_recovery_id',
    'request_id': 'invalid_cost_request_id',
    'scope_id': 'invalid_cost_scope_id',
    'service': 'invalid_cost_service',
    'unit': 'invalid_cost_unit',
}

RECENT_X_CODES = frozenset({
    'invalid_evidence_purpose', 'invalid_monitoring_topic', 'invalid_monitoring_topic_cadence_minutes',
    'invalid_monitoring_topic_key', 'invalid_monitoring_topic_max_records',
    'invalid_monitoring_topic_query', 'invalid_monitoring_topic_retention_hours',
    'invalid_monitoring_topic_window_minutes', 'invalid_recent_x_capacity', 'invalid_recent_x_capture_id',
    'invalid_recent_x_coverage', 'invalid_recent_x_fixture', 'invalid_recent_x_metrics',
    'invalid_recent_x_native_id', 'invalid_recent_x_page', 'invalid_recent_x_policy',
    'invalid_recent_x_record', 'invalid_recent_x_request', 'invalid_recent_x_source_time',
    'invalid_recent_x_text', 'invalid_recent_x_time', 'invalid_recent_x_version', 'invalid_recent_x_window',
    'monitoring_operator_required', 'monitoring_source_policy_not_found', 'monitoring_topic_limit',
    'monitoring_topic_not_found', 'monitoring_topic_request_conflict', 'monitoring_topic_revision_limit',
    'monitoring_topic_version_conflict', 'monitoring_window_not_found', 'recent_x_capture_conflict',
    'recent_x_collection_not_permitted', 'recent_x_file_limit', 'recent_x_file_record_limit',
    'recent_x_fixture_unavailable', 'recent_x_observation_limit', 'recent_x_observation_not_found',
    'recent_x_policy_limit', 'recent_x_policy_version_conflict', 'recent_x_route_unavailable',
    'recent_x_timezone_required', 'recent_x_window_limit', 'recent_x_withdrawal_limit',
})

POLLING_CODES = frozenset({
    'invalid_live_x_credential', 'invalid_live_x_gate', 'live_x_cost_configuration_required',
    'live_x_credentials_required', 'live_x_disabled', 'live_x_elapsed_limit', 'live_x_indexing_delay',
    'live_x_invalid_body', 'live_x_invalid_identity', 'live_x_invalid_json', 'live_x_invalid_metrics',
    'live_x_invalid_pagination', 'live_x_literal_query_required', 'live_x_operation_authorization_required',
    'live_x_partial_error', 'live_x_pending_or_http_uncertain', 'live_x_recent_time_limit',
    'live_x_request_byte_limit', 'live_x_response_byte_limit', 'live_x_response_record_limit',
    'live_x_response_unavailable', 'live_x_save_deadline', 'live_x_source_cooldown',
    'live_x_source_use_authorization_required', 'live_x_transport_uncertain', 'live_x_unavailable',
    'monitoring_poll_activation_conflict', 'monitoring_poll_activation_limit',
    'monitoring_poll_already_active', 'monitoring_poll_authority_changed',
    'monitoring_poll_occurrence_limit', 'monitoring_poll_reactivation_required',
    'monitoring_poll_session_lost', 'monitoring_poll_worker_required',
})

POLLING_STATUSES = frozenset({
    'activated', 'busy', 'collected', 'deactivated', 'discarded', 'duplicate', 'not_due', 'ownership_lost',
    'uncertain', 'waiting',
})

OPERATOR_REASONS = frozenset({
    'cost_accounting_period_inactive', 'cost_admission_conflict', 'cost_allowance_exhausted',
    'cost_ceiling_scope_mismatch', 'cost_control_missing', 'cost_coverage_unavailable',
    'cost_measurement_basis_mismatch', 'cost_operation_already_executed',
    'cost_operation_in_flight_or_uncertain', 'cost_route_conflict', 'cost_scope_conflict',
    'cost_scope_not_found', 'cost_scope_not_metered', 'cost_scope_paused', 'invalid_cost_decimal',
    'invalid_cost_pause', 'invalid_cost_time', 'invalid_live_x_credential', 'invalid_recent_x_capture_id',
    'invalid_recent_x_metrics', 'invalid_recent_x_native_id', 'invalid_recent_x_record',
    'invalid_recent_x_request', 'invalid_recent_x_text', 'invalid_recent_x_time',
    'invalid_recent_x_version', 'invalid_recent_x_window', 'live_x_cost_configuration_required',
    'live_x_credentials_required', 'live_x_disabled', 'live_x_elapsed_limit', 'live_x_indexing_delay',
    'live_x_invalid_body', 'live_x_invalid_identity', 'live_x_invalid_json', 'live_x_invalid_metrics',
    'live_x_invalid_pagination', 'live_x_literal_query_required', 'live_x_operation_authorization_required',
    'live_x_partial_error', 'live_x_pending_or_http_uncertain', 'live_x_recent_time_limit',
    'live_x_request_byte_limit', 'live_x_response_byte_limit', 'live_x_response_record_limit',
    'live_x_response_unavailable', 'live_x_save_deadline', 'live_x_source_cooldown',
    'live_x_source_use_authorization_required', 'live_x_transport_uncertain', 'live_x_unavailable',
    'monitoring_operator_required', 'monitoring_poll_activation_conflict',
    'monitoring_poll_activation_limit', 'monitoring_poll_already_active',
    'monitoring_poll_authority_changed', 'monitoring_poll_occurrence_limit',
    'monitoring_poll_reactivation_required', 'monitoring_poll_session_lost',
    'monitoring_poll_worker_required', 'monitoring_source_policy_not_found', 'monitoring_topic_not_found',
    'monitoring_topic_version_conflict', 'recent_x_capture_conflict', 'recent_x_collection_not_permitted',
    'recent_x_observation_limit', 'recent_x_timezone_required', 'recent_x_window_limit',
    'unsupported_cost_route_contract',
})

OPERATOR_STATUSES = frozenset({
    'activated', 'busy', 'collected', 'deactivated', 'discarded', 'duplicate', 'not_due', 'ownership_lost',
    'uncertain', 'waiting',
})


def _modules():
    from smi_costs import codes as cost
    from smi_ingestion import codes as wait
    from smi_monitoring.polling import codes as polling
    from smi_monitoring.recent import codes as recent
    from smi_review.api import codes as api
    return api, wait, cost, recent, polling


def _sets():
    api, wait, cost, recent, polling = _modules()
    return {
        'api.ERROR_CODES': (api.ERROR_CODES, API_ERROR_CODES),
        'api.RETRY_KINDS': (api.RETRY_KINDS, API_RETRY_KINDS),
        'api.NEXT_ACTIONS': (api.NEXT_ACTIONS, frozenset(API_NEXT_ACTION.values())),
        'wait.WAIT_CODES': (wait.WAIT_CODES, WAIT_CODES),
        'cost.COST_CODES': (cost.COST_CODES, COST_CODES),
        'cost.REFUSAL_REASONS': (cost.REFUSAL_REASONS, COST_REFUSAL_REASONS),
        'cost.PAUSED_REASONS': (cost.PAUSED_REASONS, COST_PAUSED_REASONS),
        'cost.METER_FAILURE_REASONS': (cost.METER_FAILURE_REASONS, COST_METER_FAILURE_REASONS),
        'recent.RECENT_X_CODES': (recent.RECENT_X_CODES, RECENT_X_CODES),
        'polling.POLLING_CODES': (polling.POLLING_CODES, POLLING_CODES),
        'polling.POLLING_STATUSES': (polling.POLLING_STATUSES, POLLING_STATUSES),
    }


@pytest.mark.parametrize('name', sorted(_sets()))
def test_each_registry_set_equals_its_baseline_literals(name):
    actual, expected = _sets()[name]
    assert type(actual) is frozenset
    assert actual == expected


def test_api_next_action_mapping_and_client_orders_equal_baseline():
    api = _modules()[0]
    assert type(api.NEXT_ACTION) is dict and api.NEXT_ACTION == API_NEXT_ACTION
    assert api.ERROR_CODE_ORDER == ('invalid_request', 'not_found', 'csrf_required', 'unavailable', 'conflict',
                                    'configuration_required', 'response_too_large')
    assert api.RETRY_KIND_ORDER == ('same-read', 'exact-local-resume', 'new-human-request', 'operator-reconciliation',
                                    'configuration-required', 'unknown-external-response')


def test_cost_text_field_mapping_equals_the_baseline_field_codes():
    cost = _modules()[2]
    assert cost.INVALID_COST_FIELDS == COST_TEXT_FIELDS
    assert set(cost.INVALID_COST_FIELDS.values()) <= cost.COST_CODES


def test_named_subsets_are_subsets_and_recent_polling_registries_are_disjoint():
    _, _, cost, recent, polling = _modules()
    for subset in (cost.REFUSAL_REASONS, cost.PAUSED_REASONS, cost.METER_FAILURE_REASONS):
        assert subset <= cost.COST_CODES
    assert not recent.RECENT_X_CODES & polling.POLLING_CODES
    assert not polling.POLLING_STATUSES & polling.POLLING_CODES


def test_operator_reasons_and_statuses_equal_the_baseline_sets():
    from smi_review.configuration import operator
    assert operator.REASONS == OPERATOR_REASONS and len(operator.REASONS) == 69
    assert operator.STATUSES == OPERATOR_STATUSES and len(operator.STATUSES) == 10


@pytest.mark.parametrize('name', sorted(_sets()))
def test_every_member_is_exactly_str_and_serializes_unchanged(name):
    for code in _sets()[name][0]:
        assert type(code) is str
        assert json.dumps(code) == '"' + code + '"'
        assert repr(code) == "'" + code + "'"


REGISTRY_FILES = ('src/smi_review/api/codes.py', 'src/smi_ingestion/codes.py', 'src/smi_costs/codes.py',
                  'src/smi_monitoring/recent/codes.py', 'src/smi_monitoring/polling/codes.py')


@pytest.mark.parametrize('path', REGISTRY_FILES)
def test_registry_module_defines_each_code_once_and_builds_sets_from_constants(path):
    tree = ast.parse((ROOT / path).read_text())
    values, sets = {}, []
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            assert path == 'src/smi_ingestion/codes.py' and isinstance(node, ast.ImportFrom) and node.module == 'typing'
            continue
        if isinstance(node, ast.Expr):
            continue
        assert isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
        name, value = node.targets[0].id, node.value
        if isinstance(value, ast.Constant) and isinstance(value.value, str):
            assert value.value not in values.values(), f'{value.value} is defined twice'
            values[name] = value.value
        else:
            sets.append((name, value))
    for name, value in sets:
        if name == 'WaitCode':
            continue
        strings = [n for n in ast.walk(value) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
        if name == 'INVALID_COST_FIELDS':
            assert all(isinstance(v, ast.Name) for v in value.values)
            continue
        assert not strings, f'{name} repeats a code literal'
