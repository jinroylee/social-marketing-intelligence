/** The display schema of the views M2 (S22 AC13): each field of IR1 to IR4 and of the two receipts IC1 and IC2, and the error reason.
 *
 * `investigationDisplay(kind, value)` and `investigationDisplayAt(kind, value, path)` are the one total render function over the shared
 * engine `createDisplay` of `catalogs.mjs`. Null gives `monitoring.value.none` (or the text of its kind, for example `unknownTime` for a
 * source time), the unreadable value and a wrong JSON type give `monitoring.value.unreadable`, and a code outside its map gives
 * `monitoring.value.unknown`. The result is `{text, codes}`: the screen shows `text(tr)` and puts the codes in `data-value`, so an
 * unknown code shows only in `data-value`.
 *
 * Each code map is `catalogMap(prefix)` (its codes are the catalog keys of the namespace), except the gap map: `investigation.gap.none`
 * is the text of an empty gap list, not a code. `INVESTIGATION_MAPS.reason` holds the 17 codes of `M2_REASONS`
 * (`smi_review.investigation_reads.M2_REASONS`): the promotion reasons in `promotion.reason.*` and the others in
 * `investigation.reason.*`, so each code has one text. Change the server list and the two namespaces together.
 *
 * A member unknown (`smi_knowledge.queries.store._unknowns` and the source-free `context_support_unavailable`) uses the `missing` kind:
 * a fixed code, a source field that the source declares as not supplied, or `<field>:<state>`. The source field names are the shared
 * open vocabulary `CONVERSATION_SOURCE_FIELD_TEXT`; another field name shows the "another source field" text.
 */
import {CONVERSATION_SOURCE_FIELD_TEXT, DISPLAY_KINDS, catalogMap, createDisplay, isUnreadable} from './catalogs.mjs';
import {MONITORING_FIELD_TEXT, MONITORING_MAPS} from './monitoring-display.mjs';

const {DATA, COUNT, FLAG, TIME, code, record, list} = DISPLAY_KINDS;

/** The closed reason list of the M2 adapter, in the order of the contract (AC8). */
export const M2_REASONS = Object.freeze(['monitoring_alert_not_found', 'monitoring_semantic_alert_not_found', 'alert_investigation_not_found',
  'monitoring_window_not_found', 'monitoring_promotion_not_found', 'alert_investigation_request_conflict', 'alert_context_support_unavailable',
  'alert_investigation_limit', 'retrieval_support_changed', 'synthetic_evidence_excluded', 'promotion_request_conflict', 'monitoring_promotion_limit',
  'monitoring_state_unreadable', 'invalid_monitoring_request', 'invalid_monitoring_cursor', 'invalid_promotion_selection',
  'monitoring_operator_required']);

const names = ['explanationState', 'finding', 'basis', 'uncertainty', 'unknown', 'memberUnknown', 'availability', 'supportStatus', 'freshnessState',
  'freshnessReason', 'assertionState', 'subjectKind', 'supportKind', 'claimState', 'claimReason', 'predicate', 'claimBasis', 'reviewStatus', 'purpose',
  'method', 'receiptStatus'];
/** The code maps of M2 by name. */
export const INVESTIGATION_MAPS = Object.freeze({
  ...Object.fromEntries(names.map(name => [name, catalogMap(`investigation.${name}.`)])),
  gap: Object.freeze({existing_kb_context_missing: tr => tr.t('investigation.gap.existing_kb_context_missing')}),
  status: catalogMap('promotion.status.'),
  itemState: catalogMap('promotion.itemState.'),
  reason: Object.freeze({...catalogMap('promotion.reason.'), ...catalogMap('investigation.reason.')}),
});
// Import-time check: the reason map holds exactly the codes of M2_REASONS, and no code is in both namespaces.
if (Object.keys(INVESTIGATION_MAPS.reason).sort().join() !== [...M2_REASONS].sort().join()
    || Object.keys(catalogMap('promotion.reason.')).length + Object.keys(catalogMap('investigation.reason.')).length !== M2_REASONS.length) {
  throw new Error('incomplete_investigation_reasons');
}

const optional = name => code(INVESTIGATION_MAPS[name]);
const required = name => Object.freeze({...optional(name), required: true});
const monitoring = name => Object.freeze({...code(MONITORING_MAPS[name]), required: true});
const withNone = (kind, none) => Object.freeze({...kind, none});
/** A source time: null is unknown, not "none" (P63). */
const SOURCE_TIME = withNone(TIME, tr => tr.t('monitoring.value.unknownTime'));
const IDS = list(DATA);
/** A stored assertion or claim value: text, a boolean, a number or a native account reference (`investigation_reads._value`). */
const VALUE = Object.freeze({kind: 'value', object: record({platform: DATA, namespace: DATA, kind: DATA, native_id: DATA})});
/** A source field name: a known name, `metric:<known name>`, or the "another source field" text. */
const SOURCE_FIELD = Object.freeze({kind: 'field', fields: CONVERSATION_SOURCE_FIELD_TEXT, metricPrefix: 'metric:',
  metric: (tr, field) => tr.t('investigation.missing.metric', {field}), otherField: tr => tr.t('investigation.missing.otherField')});
/** A member unknown: see the `missing` kind of `createDisplay`. A declared name outside the vocabulary shows the "another source field"
 * text (`declaredOther`), because `_unknowns` copies each name that a source declares. */
const MEMBER_UNKNOWN = Object.freeze({kind: 'missing', declaredOther: true, codes: Object.freeze([INVESTIGATION_MAPS.memberUnknown]), fields: CONVERSATION_SOURCE_FIELD_TEXT,
  states: INVESTIGATION_MAPS.assertionState, metricPrefix: 'metric:', otherField: tr => tr.t('investigation.missing.otherField'),
  declared: (tr, field) => tr.t('investigation.missing.declared', {field}), metric: (tr, field) => tr.t('investigation.missing.metric', {field}),
  qualified: (tr, field, state) => tr.t('investigation.missing.field', {field, state})});

/** The alert summary (contract "Alert summary"). */
const ALERT = record({method: required('method'), alert_id: DATA, notification_id: DATA, assessment_id: DATA, outcome: monitoring('outcome'),
  current_support: monitoring('currentSupport'), usable: FLAG, recorded_at: TIME, topic_key: DATA, query: DATA, detection_window_id: DATA,
  baseline_window_id: DATA});
const MEMBER = record({observation_id: DATA, publication_id: DATA, derivation_id: DATA, availability: required('availability'),
  support_status: required('supportStatus'), freshness: record({state: required('freshnessState'), reason: optional('freshnessReason')}),
  unknowns: list(MEMBER_UNKNOWN), unknown_count: COUNT, source_reference: DATA, provider: DATA, synthetic: FLAG, captured_at: SOURCE_TIME,
  source_as_of: SOURCE_TIME, ingested_at: TIME, mapper_key: DATA, policy_version: DATA, derived_at: TIME});
const COVERAGE = record({publications_scanned: COUNT, publication_limit: COUNT, publication_limit_reached: FLAG, metadata_inspections: COUNT,
  candidate_inspections: COUNT, matched_members: COUNT, materialized_members: COUNT, unavailable_members: COUNT, process_denied_members: COUNT,
  superseded_members: COUNT, duplicate_members: COUNT, nonmatching_members: COUNT, index_limited_members: COUNT, member_limit: COUNT,
  result_limit_reached: FLAG, diagnostics: list(required('unknown'))});
const KNOWLEDGE = record({result_id: DATA, queried_at: TIME, producer_id: DATA, producer_kind: monitoring('actorKind'), method_version: DATA,
  purpose: required('purpose'), scope: record({text: DATA, limit: COUNT}), coverage: COVERAGE,
  current_coverage: record({available_members: COUNT, unavailable_members: COUNT, superseded_members: COUNT}), unknowns: list(required('unknown')),
  members: list(MEMBER), member_count: COUNT,
  support: list(record({observation_id: DATA, kind: required('supportKind'), id: DATA})), support_count: COUNT, support_truncated: FLAG,
  assertions: list(record({observation_id: DATA, assertion_id: DATA, subject_kind: required('subjectKind'), native_id: DATA, field: SOURCE_FIELD,
    state: required('assertionState'), value: VALUE, truncated: FLAG})), assertion_count: COUNT, assertions_truncated: FLAG,
  metrics: list(record({observation_id: DATA, metric_id: DATA, definition: DATA, value: DATA, measured_at: SOURCE_TIME})), metric_count: COUNT,
  metrics_truncated: FLAG,
  claims: list(record({observation_id: DATA, claim_id: DATA, run_id: DATA, method_version: DATA, catalog_id: DATA, state: required('claimState'),
    reason: optional('claimReason'), predicate: optional('predicate'), value: VALUE, span_text: DATA, review_status: optional('reviewStatus'),
    basis: optional('claimBasis'), truncated: FLAG})), claim_count: COUNT, claims_truncated: FLAG});

/** The schema of every M2 value: IR1 `alertPage`, IR2 `investigation`, IR3 `promotions`, IR4 `promotion`, the receipts IC1 `investigated`
 * and IC2 `promoted`, and the `error`. */
export const INVESTIGATION_DISPLAY = Object.freeze({
  alertPage: record({alert: ALERT, investigations: list(record({investigation_id: DATA, recorded_at: TIME, recorded_by: DATA,
    actor_kind: monitoring('actorKind'), method_version: DATA, include_synthetic: FLAG, explanation_state: required('explanationState')})),
  investigation_count: COUNT, next_cursor: DATA}),
  investigation: record({investigation_id: DATA, include_synthetic: FLAG, method_version: DATA, recorded_by: DATA, actor_kind: monitoring('actorKind'),
    recorded_at: TIME, alert: ALERT, recent_dependencies: list(record({window_id: DATA, observation_ids: IDS, observation_count: COUNT})),
    explanation_state: required('explanationState'),
    explanation: record({basis: required('basis'), finding: required('finding'), selected_context_members: COUNT, alert_outcome: monitoring('outcome')}),
    gaps: withNone(list(required('gap')), tr => tr.t('investigation.gap.none')), uncertainty: required('uncertainty'), knowledge: KNOWLEDGE}),
  promotions: record({window_id: DATA, monitoring_operator: FLAG, promotions: list(record({promotion_id: DATA, recorded_at: TIME, recorded_by: DATA,
    status: required('status'), item_count: COUNT})), promotion_count: COUNT, next_cursor: DATA}),
  promotion: record({promotion_id: DATA, window_id: DATA, status: required('status'), recorded_by: DATA, recorded_at: TIME,
    items: list(record({monitoring_observation_id: DATA, state: required('itemState'), run_id: DATA, observation_id: DATA, publication_id: DATA})),
    item_count: COUNT}),
  investigated: record({status: required('receiptStatus'), method: required('method'), alert_id: DATA, investigation_id: DATA, include_synthetic: FLAG}),
  promoted: record({status: required('receiptStatus'), window_id: DATA, promotion_id: DATA, outcome: required('status')}),
  error: record({reason: Object.freeze({...optional('reason'), none: tr => tr.t('monitoring.error.generic')})}),
});

/** The wire fields that hold structure or page bookkeeping: no element labels them. */
export const UNLABELLED_FIELDS = Object.freeze(['alert', 'investigations', 'next_cursor', 'recent_dependencies', 'observation_ids', 'explanation',
  'knowledge', 'scope', 'coverage', 'current_coverage', 'members', 'freshness', 'support', 'assertions', 'metrics', 'claims', 'promotions', 'items',
  'platform', 'namespace', 'kind']);

const FIELD_KEYS = catalogMap('investigation.field.');
const camel = name => name.replace(/_([a-z0-9])/g, (_, letter) => letter.toUpperCase());
/** The label of each field by its wire name: `investigation.field.<camelCase>`, else the M1 label of the same wire name. */
export const INVESTIGATION_FIELD_TEXT = (() => {
  const labels = {}, used = new Set(), skipped = new Set(UNLABELLED_FIELDS);
  const walk = kind => {
    if (kind.kind === 'list') walk(kind.item);
    if (kind.kind === 'value') walk(kind.object);
    if (kind.kind !== 'record') return;
    for (const [name, field] of Object.entries(kind.fields)) {
      if (Object.hasOwn(FIELD_KEYS, camel(name))) { labels[name] = FIELD_KEYS[camel(name)]; used.add(camel(name)); }
      else if (Object.hasOwn(MONITORING_FIELD_TEXT, name)) labels[name] = MONITORING_FIELD_TEXT[name];
      else if (!skipped.has(name)) throw new Error(`unlabelled_investigation_field ${name}`);
      walk(field);
    }
  };
  Object.values(INVESTIGATION_DISPLAY).forEach(walk);
  const unused = Object.keys(FIELD_KEYS).filter(key => !used.has(key));
  if (unused.length) throw new Error(`unused_investigation_field ${unused.join(' ')}`);
  return Object.freeze(labels);
})();

const VIEW = createDisplay({fields: INVESTIGATION_FIELD_TEXT, none: tr => tr.t('monitoring.value.none'), unreadable: tr => tr.t('monitoring.value.unreadable'),
  unknown: tr => tr.t('monitoring.value.unknown'), yes: tr => tr.t('monitoring.value.yes'), no: tr => tr.t('monitoring.value.no'), unknownEntry: false,
  name: 'investigation', time: (tr, shown) => tr.t('monitoring.value.time', shown)});

/** Show one M2 value of the schema kind `kind` (an entry of INVESTIGATION_DISPLAY or a kind below it). Total: every value gives `{text, codes}`.
 * An empty list of a kind with a `none` text (the gaps) shows that text. */
export function investigationDisplay(kind, value) {
  if (kind.kind === 'list' && kind.none && Array.isArray(value) && value.length === 0) return VIEW.display(kind, null);
  return VIEW.display(kind, value);
}

/** The schema kind and the value at `path` below `kind` and `value`, shown as `investigationDisplay` shows it; an unreadable parent gives
 * the unreadable value. */
export function investigationDisplayAt(kind, value, path) {
  for (const key of path) {
    if (kind.kind !== 'record' || !Object.hasOwn(kind.fields, key)) throw new Error('invalid_investigation_display_path');
    kind = kind.fields[key];
    value = isUnreadable(value) ? value : value !== null && typeof value === 'object' && !Array.isArray(value) ? value[key] : undefined;
  }
  return investigationDisplay(kind, value);
}

/** The attributes of an element that shows `shown`: `data-value` holds its codes. */
export function investigationDisplayAttributes(shown) { return {'data-value': shown.codes.join(' ')}; }
