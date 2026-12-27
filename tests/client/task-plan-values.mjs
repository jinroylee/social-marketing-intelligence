/** TR2 `plan` values for the screen tests of the acquisition plan (S27). `tests/test_s27_reads.py` compares `PLAN` with a real
 * response of a completed two-step task (keys, types and list shapes) and `SETS` with `smi_tasks.plans.codes`. */
const step = (number, kind, changes) => ({number, kind, route: 'brightdata-tiktok-keyword', purpose: 'discover_scope', field: null, namespace: null,
  state: 'completed', decision: 'retrieve', reason: 'broad_sample_collected', stop_class: null, source_outcome: null,
  estimate: {basis: 'human_approved_scope', policy_version: null, expected: null, minimum: null, marginal: null},
  bounds: {basis: 'task_limit', requests: 5, pages: 2, records: 100, bytes: 1000, charge_units: '1',
    charge_basis: 'operator_declared_commitment_final_charge_unknown'},
  avoidance: null, support_count: 1, available_count: 1, decided_at: '2026-11-01T00:00:03+00:00', ...changes});
export const BROAD = step(1, 'broad', {});
export const DETAIL = step(2, 'detail', {route: 'brightdata-tiktok-profile', purpose: 'fill_missing_field', field: 'nickname', namespace: 'tiktok:public',
  reason: 'field_observed', estimate: {basis: 'operator_points', policy_version: 'missing-nickname-v1', expected: 5, minimum: 1, marginal: 5},
  bounds: {basis: 'original_run_remaining', requests: 1, pages: 1, records: 1, bytes: 900, charge_units: '1',
    charge_basis: 'operator_declared_commitment_final_charge_unknown'},
  avoidance: {matched: 0, other_namespace: 1, unavailable: 0, superseded: 0, reusable: false, reason: 'namespace_differs'}});
const item = (code, data = {}) => ({code, data});
export const PLAN = {state: 'recorded', method_version: 'broad-detail-plan-v1', revision: 6, value_policy_version: 'missing-nickname-v1',
  steps: [BROAD, DETAIL],
  result_statement: {
    decision: item('plan_completed', {steps: [{number: 1, state: 'completed', stop_class: null}, {number: 2, state: 'completed', stop_class: null}]}),
    population: item('approved_query_sample', {route: 'brightdata-tiktok-keyword', subject_count: 1}),
    market_coverage: item('unknown'),
    source_coverage: item('bounded_sample', {requests_used: 2, returned_records: 2, published_members: 2}),
    time_window: item('publication_window', {published_from: '2026-10-01T00:00:00+00:00', published_before: '2026-10-10T00:00:00+00:00'}),
    method_versions: item('registered', {plan: 'broad-detail-plan-v1', capability_registry: 'source-capabilities-v1', selection_policy: null,
      value_policy: 'missing-nickname-v1'}),
    evidence: item('support_counts', {support_count: 2, available_count: 2}),
    uncertainty: item('estimate_not_measurement'),
    freshness: item('not_compared'),
    limits: item('hard_limits', {max_requests: 5, max_pages: 2, max_records: 100, max_bytes: 1000})}};
export const UNREADABLE = {state: 'unreadable', code: 'task_value_unreadable'};
/** The owner value set of each coded leaf: the TR2 path below `plan` (`steps` is a member of each step) and the codes. */
export const SETS = {
  state: ['recorded', 'not_started', 'legacy', 'not_recorded', 'unreadable'],
  'steps.kind': ['broad', 'detail'], 'steps.purpose': ['discover_scope', 'fill_missing_field'], 'steps.field': ['nickname'],
  'steps.route': ['offline-keyword-json', 'brightdata-tiktok-keyword', 'brightdata-tiktok-profile'], 'steps.namespace': ['tiktok:public'],
  'steps.state': ['planned', 'selected', 'returned', 'completed', 'stopped'], 'steps.decision': ['retrieve', 'stop'],
  'steps.stop_class': ['sufficient_fresh', 'low_marginal_value', 'capability_unavailable', 'policy_denied', 'hard_bound_exhausted', 'monetary_refusal',
    'response_unknown', 'source_failed'],
  'steps.source_outcome': ['provider_operation_ambiguous', 'provider_pending_unresumed', 'response_byte_bound_reached', 'source_http_failure',
    'evidence_not_saved', 'response_not_eligible'],
  'steps.estimate.basis': ['human_approved_scope', 'operator_points'], 'steps.bounds.basis': ['task_limit', 'original_run_remaining'],
  'steps.bounds.charge_basis': ['operator_declared_commitment_final_charge_unknown'],
  'steps.avoidance.reason': ['support_withdrawn', 'fresh_support', 'capture_stale', 'capture_unknown', 'support_superseded', 'namespace_differs', 'no_support'],
  'steps.reason': ['approved_profile_not_discovered', 'approved_scope', 'awaiting_mapping', 'broad_sample_collected', 'broad_source_failure',
    'broad_step_not_executed', 'byte_limit_reached', 'capability_unavailable', 'cost_accounting_period_inactive', 'cost_allowance_exhausted',
    'cost_control_missing', 'cost_coverage_unavailable', 'cost_operation_already_executed', 'cost_operation_in_flight_or_uncertain', 'cost_scope_paused',
    'field_already_supported', 'field_observed', 'field_still_unknown', 'insufficient_information_value', 'knowledge_scan_limit',
    'knowledge_support_unavailable', 'live_discovery_cost_configuration_required', 'live_discovery_credentials_required', 'live_discovery_disabled',
    'live_discovery_request_too_large', 'live_operation_authorization_required', 'live_source_use_authorization_required', 'primary_source_failure',
    'prior_support_scan_limit', 'prior_support_unavailable', 'processing_not_permitted', 'profile_supplementation_authorization_required',
    'profile_target_not_approved', 'provider_operation_ambiguous', 'provider_pending', 'provider_retry_not_due', 'record_limit_reached',
    'request_limit_reached', 'scheduled_daily_new_post_allowance_exhausted', 'shared_cost_configuration_required', 'source_failure',
    'source_policy_disallows_discovery', 'source_support_unavailable', 'unchanged_evidence', 'unchanged_fresh_published', 'unclassified_wait',
    'valuable_missing_field'],
  'result_statement.code': ['plan_completed', 'plan_stopped', 'approved_query_sample', 'unknown', 'bounded_sample', 'publication_window', 'registered',
    'support_counts', 'estimate_not_measurement', 'fresh_support', 'capture_stale', 'capture_unknown', 'not_compared', 'hard_limits'],
};
