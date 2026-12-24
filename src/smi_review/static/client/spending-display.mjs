/** The display schema of the S1 screen (S26 AC15): each leaf of SR1-SR4, of the SC1 receipt and of the SC1 error.
 *
 * `spendingDisplay(kind, value)` and `spendingDisplayAt(kind, value, path)` are the one total render function over the shared engine
 * `createDisplay` of `catalogs.mjs`. Null gives `spending.value.none` (or the null text of the leaf, for example "No ceiling"), the
 * unreadable value and a wrong JSON type give `spending.value.unreadable`, and a code outside its map gives `spending.value.unknown`.
 * The result is `{text, codes}`; the screen shows `text(tr)` as a text node and puts the codes in `data-value`.
 *
 * Each leaf has one of the kinds of `LEAF_KINDS` in its `leaf` key. A `codeOrText` leaf shows the text of a registered code and else
 * the stored text (S26-G16). Each code map is `catalogMap('spending.<name>.')`: its codes are the catalog keys of the namespace, and
 * `tests/test_s26_client_display.py` compares each map with its owner set.
 */
import {DISPLAY_KINDS, catalogMap, createDisplay} from './catalogs.mjs';

const {DATA, COUNT, FLAG, TIME, code, record, list} = DISPLAY_KINDS;
export const LEAF_KINDS = Object.freeze(['code', 'codeOrText', 'id', 'time', 'amount', 'count', 'flag', 'text', 'record', 'list']);
const NAMES = ['reason', 'classification', 'measurementBasis', 'entryKind', 'admissionState', 'coverageStatus', 'boundStatus', 'billingState',
  'meterHealth', 'enforcementBasis', 'definitionState', 'receipt', 'decision', 'trustedOperation', 'actorKind', 'outcome', 'reportBasis',
  'taskCoverage', 'coverageScope', 'code', 'guardReason'];
/** The code maps of S1 by namespace name. */
// `spending.reason.unknown` is the text of a reason that the screen does not know, not a code of S1_REASONS.
const withoutUnknown = (name, map) => (name === 'reason' ? Object.fromEntries(Object.entries(map).filter(([code]) => code !== 'unknown')) : map);
export const SPENDING_MAPS = Object.freeze(Object.fromEntries(NAMES.map(name => [name, Object.freeze(withoutUnknown(name, catalogMap(`spending.${name}.`)))])));
/** The guard reasons of AC15 (G17): the map `SPENDING_MAPS.guardReason`, the one list of the guard codes. */
export const GUARD_REASONS = SPENDING_MAPS.guardReason;
/** The field labels: one `spending.field.<key>` text for each record key of the schema. */
export const SPENDING_FIELDS = catalogMap('spending.field.');

/** The null, unreadable, unknown and flag texts of the schema. */
const VALUE_TEXT = Object.freeze({
  none: tr => tr.t('spending.value.none'),
  unreadable: tr => tr.t('spending.value.unreadable'),
  unknown: tr => tr.t('spending.value.unknown'),
  yes: tr => tr.t('spending.value.yes'),
  no: tr => tr.t('spending.value.no'),
  noCeiling: tr => tr.t('spending.allowance.noCeiling'),
  noAdmission: tr => tr.t('spending.admission.none'),
  notMeasured: tr => tr.t('spending.value.notMeasured'),
  notApplicable: tr => tr.t('spending.value.notApplicable'),
  notBlocked: tr => tr.t('spending.value.notBlocked'),
  notConfigured: tr => tr.t('spending.value.notConfigured'),
  notRecorded: tr => tr.t('spending.value.notRecorded'),
  notBounded: tr => tr.t('spending.value.notBounded'),
  allScopes: tr => tr.t('spending.value.allScopes'),
  noTask: tr => tr.t('spending.value.noTask'),
  noWait: tr => tr.t('spending.value.noWait'),
  notVerified: tr => tr.t('spending.value.notVerified'),
  lastPage: tr => tr.t('spending.value.lastPage'),
});
const text = key => VALUE_TEXT[key];
const leaf = (kind, name, none) => Object.freeze({...kind, leaf: name, ...(none ? {none: text(none)} : {})});
const ID = leaf(DATA, 'id'), TEXT = leaf(DATA, 'text'), AMOUNT = leaf(DATA, 'amount'), WHEN = leaf(TIME, 'time'), N = leaf(COUNT, 'count');
const YES_NO = leaf(FLAG, 'flag');
/** A money amount: the screen shows it with the currency of its record (`spending.value.money`); units and rates stay AMOUNT. */
const MONEY = Object.freeze({...AMOUNT, money: true});
/** A token count: the owner writes it as a decimal string. */
const TOKENS = leaf(DATA, 'count');
const codes = (...names) => leaf(code(...names.map(name => SPENDING_MAPS[name])), 'code');
const required = (...names) => Object.freeze({...codes(...names), required: true});
/** A registered code shows its text; any other string shows as stored text (S26-G16). */
const codeOrText = (...names) => Object.freeze({kind: 'template', prefix: '', maps: Object.freeze(names.map(name => SPENDING_MAPS[name])),
  label: (tr, shown) => shown, leaf: 'codeOrText'});
const rec = fields => Object.freeze({...record(fields), leaf: 'record'});
const many = item => Object.freeze({...list(item), leaf: 'list'});
const none = (kind, key) => Object.freeze({...kind, none: text(key)});

const ACTOR = rec({actor_id: ID, kind: required('actorKind')});
const IDS = many(ID);
const STATEMENT = rec({
  decision: required('decision'),
  observed_population: rec({scope_operation_count: N, operation_entry_count: N}),
  market_coverage: required('coverageScope'), source_coverage: required('coverageScope'),
  time_window: rec({period_start: WHEN, period_end: WHEN}),
  versions: rec({rate_version: TEXT, measurement_basis: codes('measurementBasis'), enforcement_basis: required('enforcementBasis')}),
  evidence: rec({scope_entry_count: N, scope_reconciliation_count: N, scope_meter_recovery_count: N, operation_entry_count: N,
    operation_reconciliation_count: N, operation_meter_recovery_count: N}),
  uncertainty: rec({unknown_cost: YES_NO, scope_unresolved_commitment_count: N, scope_unresolved_uncertainty_count: N,
    scope_unrecovered_meter_failure_count: N, operation_unknown_cost: YES_NO, operation_unresolved_commitment_count: N,
    operation_unresolved_uncertainty_count: N, operation_unresolved_meter_failure_count: N}),
  freshness: rec({checked_at: WHEN}),
  limits: rec({zero_overshoot_guaranteed: YES_NO, billing_lag_bound: none(TEXT, 'notBounded'), commercial_charge_verified: YES_NO})});
const ALLOWANCE = rec({
  scope_id: ID, currency: TEXT, period_start: WHEN, period_end: WHEN, classification: required('classification'),
  ceiling_amount: none(MONEY, 'noCeiling'), paused: YES_NO, operator_id: none(ID, 'notRecorded'), updated_at: none(WHEN, 'notRecorded'),
  actual_amount: MONEY, outstanding_amount: MONEY, declared_commitment_amount: MONEY, available_amount: none(MONEY, 'notApplicable'),
  over_ceiling_amount: none(MONEY, 'notApplicable'), enforced_monetary_control: YES_NO, blocked_reason: none(codes('code'), 'notBlocked'),
  rate_version: TEXT, measurement_basis: codes('measurementBasis'), enforcement_basis: required('enforcementBasis'), operation_count: N,
  entry_count: N, reconciliation_count: N, meter_recovery_count: N, unresolved_commitment_count: N, unresolved_uncertainty_count: N,
  unrecovered_meter_failure_count: N, unknown_cost: YES_NO, checked_at: WHEN, result_statement: STATEMENT});
const CONFIGURATION = rec({
  scope_id: ID, provider: TEXT, service: TEXT, classification: required('classification'), currency: TEXT, period_start: WHEN, period_end: WHEN,
  unit: TEXT, rate_version: TEXT, unit_rate: AMOUNT, measurement_basis: codes('measurementBasis'), synthetic: YES_NO, operator_id: ID,
  configured_at: WHEN});
const DEFINITION = rec({
  definition: TEXT, definition_digest: ID, scope_id: ID, provider: TEXT, service: TEXT, classification: required('classification'),
  measurement_basis: codes('measurementBasis'), currency: TEXT, period_start: WHEN, period_end: WHEN, unit: TEXT, rate_version: TEXT,
  unit_rate: AMOUNT, state: required('definitionState'), can_configure: YES_NO, allowance: none(ALLOWANCE, 'notConfigured')});
const SUMMARY = rec({
  operation_id: ID, scope_id: ID, provider: TEXT, service: TEXT, method: TEXT, actor_kind: required('actorKind'), task_id: none(ID, 'noTask'),
  attempt_id: ID, created_at: WHEN, currency: TEXT, actual_amount: none(MONEY, 'notMeasured'), forecast_amount: MONEY,
  commitment_amount: MONEY, coverage_status: required('coverageStatus'), unknown_cost: YES_NO,
  admission_state: none(codes('admissionState'), 'notRecorded'), admission_reason: codeOrText('code', 'guardReason'),
  bound_status: required('boundStatus'), billing_state: required('billingState'), meter_health: required('meterHealth'),
  known_charge_bound: none(MONEY, 'unknown'), enforcement_basis: required('enforcementBasis')});
const ENTRY = rec({
  measurement_id: ID, kind: required('entryKind'), units: AMOUNT, unit: TEXT, unit_rate: AMOUNT, rate_version: TEXT, amount: MONEY,
  currency: TEXT, measured_at: WHEN, provenance: TEXT, synthetic: YES_NO, measurement_basis: codes('measurementBasis'),
  report_basis: codes('reportBasis'), assumptions: TEXT, reason: codeOrText('code', 'guardReason'),
  token_usage: rec({input_tokens: TOKENS, output_tokens: TOKENS, total_tokens: TOKENS, cached_tokens: TOKENS, cache_write_tokens: TOKENS,
    reasoning_tokens: TOKENS}),
  recorder: ACTOR, recorded_at: WHEN});
const RECONCILIATION = rec({
  reconciliation_id: ID, measurement_id: ID, settle_admission: YES_NO, commitment_ids: IDS, uncertainty_ids: IDS, evidence_id: ID,
  outcome: required('outcome'), reconciled_at: WHEN, provenance: TEXT, measurement_basis: codes('measurementBasis'),
  commercial_invoice_verified: YES_NO, operator: ACTOR, recorded_at: WHEN});
const RECOVERY = rec({recovery_id: ID, failure_ids: IDS, recovered_at: WHEN, provenance: TEXT, evidence_id: ID,
  measurement_basis: codes('measurementBasis'), operator: ACTOR, recorded_at: WHEN});
const UNRESOLVED = names => rec(Object.fromEntries(['commitment_ids', 'uncertainty_ids', 'meter_failure_ids'].map(key => [key, names])));

/** The schema roots: `overview` (SR1), `operations` (SR2), `operation` (SR3), `task` (SR4), `receipt` and `error` (SC1). */
export const SPENDING_DISPLAY = Object.freeze({
  overview: rec({definitions: many(DEFINITION), definition_count: N, definitions_truncated: YES_NO,
    other_scopes: many(rec({scope_id: ID, configuration: CONFIGURATION, allowance: ALLOWANCE})), other_scope_count: N,
    other_scopes_truncated: YES_NO, spending_operator: YES_NO, trusted_operations: many(required('trustedOperation'))}),
  operations: rec({scope: none(ID, 'allScopes'), operations: many(SUMMARY), operation_count: N, next_cursor: none(ID, 'lastPage')}),
  operation: rec({
    operation_id: ID, workspace_id: ID, request_id: ID, scope: CONFIGURATION, actor: ACTOR, method: TEXT, task_id: none(ID, 'noTask'),
    attempt_id: ID, created_at: WHEN, entries: many(ENTRY), entry_count: N, entries_truncated: YES_NO, reconciliations: many(RECONCILIATION),
    reconciliation_count: N, reconciliations_truncated: YES_NO, meter_recoveries: many(RECOVERY), meter_recovery_count: N,
    meter_recoveries_truncated: YES_NO,
    admission: none(rec({max_units: AMOUNT, reserved_amount: MONEY, state: required('admissionState'),
      reason: codeOrText('code', 'guardReason')}), 'noAdmission'),
    actuals: rec({amount: none(MONEY, 'unknown'), synthetic: YES_NO, commercial_charge: none(AMOUNT, 'notVerified')}),
    forecasts: rec({amount: none(MONEY, 'unknown')}), commitments: rec({amount: none(MONEY, 'unknown')}),
    coverage: rec({status: required('coverageStatus'), unknown_cost: YES_NO}),
    limits: rec({known_unit_bound: none(AMOUNT, 'notBounded'), known_charge_bound: none(MONEY, 'unknown'), bound_status: required('boundStatus'),
      billing_lag_bound: none(TEXT, 'notBounded'), billing_state: required('billingState'), meter_health: required('meterHealth'),
      enforcement_basis: required('enforcementBasis'), zero_overshoot_guaranteed: YES_NO}),
    unresolved: UNRESOLVED(IDS), unresolved_counts: UNRESOLVED(N), unresolved_truncated: UNRESOLVED(YES_NO),
    enforced_monetary_control: YES_NO, allowance: ALLOWANCE, result_statement: STATEMENT,
    trusted_operations: many(required('trustedOperation')), task_wait: none(rec({task_id: ID}), 'noWait')}),
  task: rec({task_id: ID, operations: many(SUMMARY), operation_count: N, operations_truncated: YES_NO, truncated: YES_NO, limit: N,
    coverage: required('taskCoverage'), allowances: many(ALLOWANCE), allowance_count: N, allowances_truncated: YES_NO}),
  receipt: rec({status: required('receipt'), request_id: ID, definition: TEXT, scope_id: ID, definition_digest: ID, recorded_at: WHEN}),
  error: rec({reason: codes('reason'), current_digest: ID}),
});

const VIEW = createDisplay({fields: SPENDING_FIELDS, none: text('none'), unreadable: text('unreadable'), unknown: text('unknown'),
  yes: text('yes'), no: text('no'), name: 'spending'});

/** Show one S1 value of the schema kind `kind`. Total: each value gives `{text, codes}`, and no branch shows a raw code, a field name
 * or JSON text. */
export function spendingDisplay(kind, value) { return VIEW.display(kind, value); }

/** The schema kind and the value at `path` below `kind` and `value`; an unreadable parent gives the unreadable value. */
export function spendingDisplayAt(kind, value, path) { return VIEW.displayAt(kind, value, path); }

// Import-time check: each record key below the roots has a `spending.field.*` label, and each leaf has a kind of LEAF_KINDS.
function checkedRoot(kind) {
  if (!LEAF_KINDS.includes(kind.leaf)) throw new Error('invalid_spending_leaf_kind');
  if (kind.kind === 'list') checkedRoot(kind.item);
  if (kind.kind !== 'record') return;
  for (const [key, field] of Object.entries(kind.fields)) {
    if (!Object.hasOwn(SPENDING_FIELDS, key)) throw new Error('unlabelled_spending_field');
    checkedRoot(field);
  }
}
for (const root of Object.values(SPENDING_DISPLAY)) checkedRoot(root);
