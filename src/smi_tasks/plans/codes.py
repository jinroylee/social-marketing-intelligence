"""The closed code sets of acquisition plans and the one rule that gives a stop class.

A step stores the code of the owner that made it. The sets of other owners come from their
registries; this module names only the plan codes and the codes that have no registry.
"""

from __future__ import annotations

from smi_costs import codes as cost_codes
from smi_ingestion import codes as wait_codes
from smi_ingestion.adapters import capabilities
from smi_ingestion.adapters.bright_data import UNRESOLVED_REASONS as UNRESOLVED_REASONS

from .. import runnable
from ..supplementation import policy as detail_policy

PLAN_METHOD_VERSION = 'broad-detail-plan-v1'
LEGACY_METHOD_VERSION = 'missing-nickname-v1'

BROAD, DETAIL = 'broad', 'detail'
STEP_KINDS = (BROAD, DETAIL)
STEP_PURPOSES = {BROAD: 'discover_scope', DETAIL: 'fill_missing_field'}
FIELD = detail_policy.NICKNAME
PROFILE_ROUTE = 'brightdata-tiktok-profile'
DETAIL_ROUTE = 'brightdata-tiktok-detail'
DETAIL_FIELDS = (FIELD, detail_policy.PROFILE_METRICS, detail_policy.POST_HISTORY)
DETAIL_ROUTES = (PROFILE_ROUTE, DETAIL_ROUTE)
NAMESPACE = 'tiktok:public'
RECORDED, NO_ROWS_RETURNED, LEGACY_UNRECORDED = 'recorded', 'no_rows_returned', 'legacy_unrecorded'
FIELD_SUPPORT_STATES = (RECORDED, NO_ROWS_RETURNED, LEGACY_UNRECORDED)
# Each requested name of each policy version, and the fields that no detail route supplies.
SUPPORT_NAMES = tuple(dict.fromkeys((FIELD, *(name for fields in detail_policy.DETAIL_NAMES.values() for names in fields.values() for name in names))))
UNSUPPORTED_NAMES = tuple(sorted({name for route in DETAIL_ROUTES for name in capabilities.entry(route).unavailable_fields}))

STEP_STATES = ('planned', 'selected', 'returned', 'completed', 'stopped')
TERMINAL_STATES = frozenset({'completed', 'stopped'})
MOVES = {'planned': frozenset({'selected', 'stopped'}), 'selected': frozenset({'returned', 'completed', 'stopped'}),
         'returned': TERMINAL_STATES, 'completed': frozenset(), 'stopped': frozenset()}
PLAN_STATES = ('recorded', 'not_started', 'legacy', 'not_recorded', 'unreadable')
DECISIONS = ('retrieve', 'stop')
FIELD_STATES = ('observed', 'not_returned', 'unavailable')
STOP_CLASSES = ('sufficient_fresh', 'low_marginal_value', 'capability_unavailable', 'policy_denied', 'hard_bound_exhausted',
                'monetary_refusal', 'response_unknown', 'source_failed')

ESTIMATE_BASES = {BROAD: 'human_approved_scope', DETAIL: 'operator_points'}
TASK_LIMIT, REMAINING = 'task_limit', 'original_run_remaining'
BOUND_BASES = (TASK_LIMIT, REMAINING)
CHARGE_BASIS = 'operator_declared_commitment_final_charge_unknown'

RUN_LIMIT_CODES = frozenset({'record_limit_reached', 'request_limit_reached', 'byte_limit_reached'})
PROCESSING_NOT_PERMITTED = 'processing_not_permitted'
UNCLASSIFIED_WAIT = 'unclassified_wait'
INVALID_STEPS = 'invalid_acquisition_plan_steps'
PLAN_NOT_AVAILABLE = 'acquisition_plan_not_available'

# The 18 reasons of the nickname fill and the four reasons that a plan adds.
OWNER_REASONS = frozenset({
    'approved_profile_not_discovered', 'awaiting_mapping', 'capability_unavailable', 'field_already_supported', 'field_observed',
    'field_still_unknown', 'insufficient_information_value', 'knowledge_scan_limit', 'knowledge_support_unavailable',
    'primary_source_failure', 'prior_support_scan_limit', 'profile_supplementation_authorization_required',
    'profile_target_not_approved', 'shared_cost_configuration_required', 'source_failure', 'source_support_unavailable',
    'unchanged_evidence', 'valuable_missing_field',
    'approved_scope', 'broad_sample_collected', 'broad_step_not_executed', 'broad_source_failure'})
# The discovery history reasons of a skipped retrieval.
SKIP_REASONS = frozenset({'unchanged_fresh_published', 'prior_support_unavailable'})
OPEN_REASONS = frozenset({'approved_scope', 'valuable_missing_field', 'awaiting_mapping'})
COMPLETED_REASONS = frozenset({'broad_sample_collected', 'field_observed', 'field_still_unknown'})

SOURCE_OUTCOMES = {'provider_operation_ambiguous': 'response_unknown', 'provider_pending_unresumed': 'response_unknown',
                   'response_byte_bound_reached': 'hard_bound_exhausted', 'source_http_failure': 'source_failed',
                   'evidence_not_saved': 'source_failed', 'response_not_eligible': 'source_failed'}
_AGE_CLASSES = {'fresh': 'sufficient_fresh', 'stale': 'low_marginal_value', 'unknown': 'low_marginal_value'}
_CLASSES = {
    **dict.fromkeys(('unchanged_fresh_published',), 'sufficient_fresh'),
    **dict.fromkeys(('unchanged_evidence', 'insufficient_information_value'), 'low_marginal_value'),
    **dict.fromkeys(('capability_unavailable', runnable.LIVE_DISCOVERY_DISABLED, runnable.LIVE_DISCOVERY_CREDENTIALS_REQUIRED),
                    'capability_unavailable'),
    **dict.fromkeys(('profile_target_not_approved', 'approved_profile_not_discovered', 'source_support_unavailable',
                     'knowledge_support_unavailable', 'prior_support_unavailable', 'broad_step_not_executed', PROCESSING_NOT_PERMITTED,
                     runnable.LIVE_OPERATION_AUTHORIZATION_REQUIRED, runnable.LIVE_SOURCE_USE_AUTHORIZATION_REQUIRED,
                     'profile_supplementation_authorization_required', runnable.SOURCE_POLICY_DISALLOWS_DISCOVERY), 'policy_denied'),
    **dict.fromkeys((*RUN_LIMIT_CODES, 'knowledge_scan_limit', 'prior_support_scan_limit',
                     runnable.SCHEDULED_DAILY_NEW_POST_ALLOWANCE_EXHAUSTED, 'live_discovery_request_too_large'), 'hard_bound_exhausted'),
    **dict.fromkeys(('shared_cost_configuration_required', runnable.LIVE_DISCOVERY_COST_CONFIGURATION_REQUIRED,
                     *cost_codes.REFUSAL_REASONS), 'monetary_refusal'),
    **dict.fromkeys((wait_codes.PROVIDER_OPERATION_AMBIGUOUS, *cost_codes.PAUSED_REASONS), 'response_unknown'),
    **dict.fromkeys(('primary_source_failure', 'broad_source_failure'), 'source_failed'),
}
STOP_REASONS = frozenset(_CLASSES) | {'field_already_supported', 'source_failure'}
# Waits that the next execution resumes: the read shows the code and no class.
RESUMABLE_WAITS = frozenset({wait_codes.PROVIDER_PENDING, runnable.PROVIDER_RETRY_NOT_DUE})
WAIT_REASONS = runnable.RETRYABLE_WAIT_CODES | cost_codes.PAUSED_REASONS | {
    wait_codes.PROVIDER_OPERATION_AMBIGUOUS, 'live_discovery_request_too_large'}
SHARED_REASONS = (STOP_REASONS | WAIT_REASONS) - OWNER_REASONS
PLAN_REASONS = OWNER_REASONS | SHARED_REASONS

# In the order of the rule: the first reason that applies is the result of the comparison.
AVOIDANCE_REASONS = ('support_withdrawn', 'fresh_support', 'capture_stale', 'capture_unknown', 'support_superseded',
                     'namespace_differs', 'no_support')
AGE_REASONS = {'fresh': 'fresh_support', 'stale': 'capture_stale', 'unknown': 'capture_unknown'}
STEP_REFUSALS = frozenset({'step_route_not_approved', 'step_query_not_approved', 'step_subject_not_approved', 'step_window_not_approved',
                           'step_field_not_approved', 'step_identity_not_approved', 'step_limit_exceeded'})
STATEMENT_CODES = {
    'decision': ('plan_completed', 'plan_stopped'), 'population': ('approved_query_sample',), 'market_coverage': ('unknown',),
    'source_coverage': ('bounded_sample',), 'time_window': ('publication_window',), 'method_versions': ('registered',),
    'evidence': ('support_counts',), 'uncertainty': ('estimate_not_measurement',),
    'freshness': ('fresh_support', 'capture_stale', 'capture_unknown', 'not_compared'), 'limits': ('hard_limits',)}


def stop_class(reason: str, *, age: str | None = None, source_outcome: str | None = None, broad_reason: str | None = None,
               strict: bool = True) -> str | None:
    """The one stop class of a stop reason.

    ``age`` is the capture age state of ``field_already_supported``, ``source_outcome`` the outcome of
    ``source_failure`` and ``broad_reason`` the discovery reason before ``broad_step_not_executed``.
    A writer uses ``strict``: a reason with no entry or a missing qualifier raises ``ValueError``. A reader does not:
    ``source_failure`` with a null or unknown outcome is ``source_failed``, a match with no age state is
    ``low_marginal_value`` and each other reason with no entry gives ``None``.
    """
    if reason == 'source_failure':
        found = SOURCE_OUTCOMES.get(source_outcome or '')
        fallback = 'source_failed'
    elif reason == 'field_already_supported':
        found = _AGE_CLASSES.get(age or '')
        fallback = 'low_marginal_value'
    elif reason == 'broad_step_not_executed' and broad_reason == 'unchanged_fresh_published':
        return 'sufficient_fresh'
    else:
        found, fallback = _CLASSES.get(reason), None
    if found is None and strict:
        raise ValueError('unclassified_plan_stop')
    return found or fallback
