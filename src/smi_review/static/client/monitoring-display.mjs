/** The display schema of the monitoring workspace M1 (S20 AC10, AC16): each field of the MR1-MR9 data, the error reason, and the
 * runtime health and source capability values that M1 shows.
 *
 * `monitoringDisplay(kind, value)` and `monitoringDisplayAt(kind, value, path)` are the one total render function over the shared engine
 * `createDisplay` of `catalogs.mjs`. Null gives `monitoring.value.none` (or the text of its kind, for example `unknownTime`), the
 * unreadable value and a wrong JSON type give `monitoring.value.unreadable`, and a code outside its map gives `monitoring.value.unknown`.
 * The result is `{text, codes}`; the screen shows `text(tr)` and puts the codes in `data-value`.
 *
 * Each code map is `catalogMap(prefix)`: its codes are the catalog keys of the namespace. `MONITORING_MAPS` names them, and
 * `tests/test_s20_client_display.py` compares each map with its owner set. A field that the owner can write as null, or can leave
 * out of an older document, has the kind `optional`; each other coded field is `required`.
 */
import {DISPLAY_KINDS, catalogMap, createDisplay, isUnreadable} from './catalogs.mjs';

const {DATA, COUNT, FLAG, TIME, code, record, list} = DISPLAY_KINDS;
const names = ['reason', 'limitation', 'position', 'captureState', 'pollingState', 'stalled', 'blocker', 'text', 'attemptState', 'storedReason',
  'missingField', 'sampleKind', 'sampleClass', 'collectionStatus', 'marketCoverage', 'fieldCoverage', 'route', 'routeVersion', 'samplingMethod',
  'recordSchema', 'baselineState', 'outcome', 'status', 'currentSupport', 'changeStatus', 'actorKind', 'methodName', 'methodVersion', 'schemaVersion',
  'significance', 'executionMode', 'execution', 'measurementPolicy', 'countBound', 'instanceState', 'component', 'componentState', 'configuration',
  'permission', 'access', 'activationFacet', 'manifestCheck', 'prerequisite', 'operation', 'taskIntegration', 'ageBasis', 'engagementLabel', 'definitionValue',
  // S24 AC15: the code sets of the semantic shift method.
  'attitudeCode', 'postLanguage', 'validationCheck', 'checkState', 'shiftState', 'shiftDirection', 'windowRole', 'definitionVersion'];
/** The code maps of M1 by namespace name. */
export const MONITORING_MAPS = Object.freeze(Object.fromEntries(names.map(name => [name, catalogMap(`monitoring.${name}.`)])));
/** The ten statement items; each has its own codes (`monitoring.statement.<item>.<code>`). */
export const STATEMENT_ITEMS = Object.freeze(['decision', 'population', 'market_coverage', 'source_coverage', 'time_window', 'method_versions', 'evidence',
  'uncertainty', 'freshness', 'limits']);
export const STATEMENT_MAPS = Object.freeze(Object.fromEntries(STATEMENT_ITEMS.map(item => [item, catalogMap(`monitoring.statement.${item}.`)])));
/** The readiness states `ready` and `unconfigured` of the engagement method of MR1 and MR2 (S23 AC9). The server writes them as literals,
 * so the map is not part of `MONITORING_MAPS`; `tests/client/monitoring-engagement.test.mjs` compares it with the two states. */
export const METHOD_STATES = catalogMap('monitoring.methodState.');
/** The mark of a model outside the verified contract (M2 AC8). A stored row has it or no key, so the map is not part of `MONITORING_MAPS`. */
const MODEL_CONTRACTS = catalogMap('monitoring.modelContract.');
/** The labels of the four fields of a semantic shift definition (S24 AC13): the fixed texts of `monitoring.shift.definition.*`. */
export const SHIFT_DEFINITION_TEXT = catalogMap('monitoring.shift.definition.');
/** The metric names and the text of their meaning. */
export const METRIC_MEANING = Object.freeze({
  like_count: tr => tr.t('monitoring.metric.like_count.meaning'),
  repost_count: tr => tr.t('monitoring.metric.repost_count.meaning'),
  reply_count: tr => tr.t('monitoring.metric.reply_count.meaning'),
  view_count: tr => tr.t('monitoring.metric.view_count.meaning'),
});

const optional = (...maps) => code(...maps.map(name => MONITORING_MAPS[name]));
const required = (...maps) => Object.freeze({...optional(...maps), required: true});
const withNone = (kind, none) => Object.freeze({...kind, none});
/** The reason of a semantic assessment (MR7 and MR8): also the HTTP status of a refused model call, with its number (M2 AC11). */
const MODEL_REASON = Object.freeze({...optional('storedReason'), modelHttpStatus: (tr, status) => tr.t('monitoring.value.modelHttpStatus', {status})});
/** A source time: null is unknown, not "none" (P37). */
const SOURCE_TIME = withNone(TIME, tr => tr.t('monitoring.value.unknownTime'));
const NOT_RECORDED = tr => tr.t('monitoring.value.notRecorded');
/** The receipt projections of a window: null shows that the receipt did not record them (AC10). */
const RECEIPT = {collection_saturated: withNone(FLAG, NOT_RECORDED), metrics_retrieved_at: withNone(TIME, NOT_RECORDED),
  retrieval_bound_seconds: withNone(DATA, NOT_RECORDED)};
const IDS = list(DATA);
const LIMITATIONS = list(required('limitation'));

const SETTINGS = record({query: DATA, cadence_minutes: COUNT, window_minutes: COUNT, max_records: COUNT, retention_hours: COUNT, source_policy_id: DATA});
const POLICY = record({context_id: DATA, version: COUNT, can_process: FLAG, can_display: FLAG, can_retain: FLAG, revoked: FLAG,
  expires_at: withNone(TIME, tr => tr.t('monitoring.value.noExpiry'))});
const VOLUME_THRESHOLD = record({minimum_baseline_posts: COUNT, minimum_increase_posts: COUNT, minimum_ratio: COUNT});
const CONTROVERSY_THRESHOLD = record({minimum_concern_posts: COUNT, minimum_counterposition_posts: COUNT});
/** The eleven fields of an engagement definition (S23 AC1); a coded value shows the text of `monitoring.definitionValue.*` (G33). */
const DEFINITION = record({platform: required('definitionValue'), metric: required('definitionValue'), unit: required('definitionValue'),
  statistic: required('definitionValue'), reference_age_seconds: COUNT, age_tolerance_seconds: COUNT, indexing_delay_seconds: COUNT,
  minimum_sample_posts: COUNT, minimum_increase: COUNT, minimum_ratio: COUNT, missing_value_policy: required('definitionValue')});
/** The four integer fields of a semantic shift definition (S24 AC1); each label is a text of `SHIFT_DEFINITION_TEXT`. */
const SHIFT_DEFINITION = record(Object.fromEntries(Object.keys(SHIFT_DEFINITION_TEXT).map(name => [name, COUNT])));
const METHODS = record({volume: record({version: required('methodVersion'), threshold: VOLUME_THRESHOLD}),
  controversy: record({version: required('methodVersion'), threshold: CONTROVERSY_THRESHOLD, model_ready: FLAG}),
  engagement: record({version: required('methodVersion'), definition: DEFINITION, state: Object.freeze({...code(METHOD_STATES), required: true}),
    reason: optional('reason')}),
  semantic_shift: record({version: required('methodVersion'), definition: SHIFT_DEFINITION, model_ready: FLAG})});
const LAST_COLLECTION = record({window_id: DATA, window_end: TIME, imported_at: TIME, metrics_retrieved_at: RECEIPT.metrics_retrieved_at,
  collection_saturated: RECEIPT.collection_saturated, sample_kind: required('sampleKind')});
const REVISION = record({version: COUNT, settings: SETTINGS, request_id: DATA, recorded_by: DATA, recorded_at: TIME});
const ACTIVATION = record({activation_id: DATA, topic_version: COUNT, enabled: FLAG, next_window_end: TIME, activated_by: DATA, activated_at: TIME,
  checked_at: TIME, request_id: DATA});
const ATTEMPT = record({window_end: TIME, state: required('attemptState'),
  reason: withNone(optional('storedReason'), tr => tr.t('monitoring.attempt.noFailure')), topic_version: COUNT, recorded_at: TIME,
  requests: withNone(COUNT, NOT_RECORDED), bytes_read: withNone(COUNT, NOT_RECORDED), response_status: withNone(COUNT, NOT_RECORDED),
  cooldown_seconds: withNone(COUNT, NOT_RECORDED), occurrence_id: DATA, activation_id: DATA, operation_id: DATA, window_id: DATA});
const COVERAGE = record({collection_status: optional('collectionStatus'), market_coverage: required('marketCoverage'), field_coverage: optional('fieldCoverage'),
  limits: optional('text'), query: DATA, publication_from: TIME, publication_before: TIME, scanned_records: COUNT, selected_records: COUNT,
  unassessable_records: COUNT, duplicate_records: COUNT, withdrawn_records: COUNT, record_limit_reached: FLAG, baseline: DATA});
const ACQUISITION = record({route: optional('route'), version: optional('routeVersion'), synthetic: FLAG, declared_coverage: optional('collectionStatus'),
  sampling: record({method: optional('samplingMethod'), record_schema: optional('recordSchema'), file_record_limit: COUNT, file_byte_limit: COUNT, max_seconds: COUNT}),
  bounds: record({max_requests: COUNT, max_records: COUNT, max_response_bytes: COUNT, max_request_bytes: COUNT, minimum_interval_seconds: COUNT,
    max_elapsed_seconds: COUNT, socket_timeout_seconds: COUNT}),
  requests: COUNT, bytes_read: COUNT, request_bytes: COUNT, response_status: COUNT, cooldown_seconds: COUNT, elapsed_seconds: DATA, returned_records: COUNT,
  pagination_remaining: FLAG, retrieved_at: TIME, max_records: COUNT, policy_context_id: DATA, policy_version: COUNT, operation_id: DATA, response_id: DATA,
  response_sha256: DATA, fixture_sha256: DATA});
const METRICS = record(Object.fromEntries(Object.keys(METRIC_MEANING).map(name => [name, withNone(COUNT, tr => tr.t('monitoring.value.notReported'))])));
const CAPTURE = record({native_id: DATA, capture_id: DATA, observation_id: DATA, source_reference: DATA, state: required('captureState'),
  body: record({text: DATA, metrics: METRICS}), captured_at: SOURCE_TIME, published_at: SOURCE_TIME, metric_measured_at: SOURCE_TIME, imported_at: SOURCE_TIME,
  retain_until: SOURCE_TIME, missing_fields: withNone(list(required('missingField')), tr => tr.t('monitoring.capture.noneMissing')), policy_context_id: DATA,
  acquisition: ACQUISITION, metric_definitions: list(Object.freeze({kind: 'code', maps: Object.freeze([METRIC_MEANING]), required: true}))});
const WINDOW_ROW = {window_id: DATA, topic_version: COUNT, window_start: TIME, window_end: TIME, imported_at: TIME, collected_by: DATA,
  collection_status: required('collectionStatus'), sample_kind: required('sampleKind'), ...RECEIPT, activation_id: DATA,
  baseline_state: required('baselineState'), baseline_window_id: DATA};
const WINDOW = {window_id: DATA, topic_key: DATA, topic_version: COUNT, window_start: TIME, window_end: TIME, sample_kind: required('sampleKind'),
  sample_class: required('sampleClass'), ...RECEIPT, configuration: SETTINGS, coverage: COVERAGE, acquisition: ACQUISITION, collected_by: DATA, imported_at: TIME,
  current_permissions: record({process: FLAG, display: FLAG, retain: FLAG}), support_permitted: FLAG, member_count: COUNT};
const HISTORY_ROW = record({assessment_id: DATA, recorded_at: TIME, outcome: required('outcome'), status: optional('status'), reason: MODEL_REASON,
  current_support: required('currentSupport'), method_version: required('methodVersion'), limitations: LIMITATIONS, window_id: DATA, baseline_window_id: DATA,
  recorded_by: DATA, actor_kind: required('actorKind'), alert_id: DATA});
const COUNT_BOUND = required('countBound');
const COMPARED = {baseline_posts: COUNT, detection_posts: COUNT, increase_posts: COUNT, ratio: DATA};
const POSITIONS = {quality_concern: COUNT, quality_counterposition: COUNT, unresolved: COUNT};
const METHOD_DOCUMENT = {name: required('methodName'), version: required('methodVersion'), significance: required('significance'), uncertainty: required('text')};
const item = (name, fields = {}) => record({code: Object.freeze({kind: 'code', maps: Object.freeze([STATEMENT_MAPS[name]]), required: true}), data: record(fields)});
/** The ten statement items; `population` and `freshness` add the data fields of a method (S23 AC9a). */
const statement = (counts, {population = {}, freshness = {}} = {}) => record({decision: item('decision', {outcome: required('outcome')}),
  population: item('population', {topic_key: DATA, ...population}),
  market_coverage: item('market_coverage'),
  source_coverage: item('source_coverage', {sample_kind: required('sampleKind'), collection_status: required('collectionStatus'),
    baseline_sample_class: optional('sampleClass')}),
  time_window: item('time_window', {baseline_start: TIME, baseline_end: TIME, start: TIME, end: TIME}),
  method_versions: item('method_versions', {version: required('methodVersion')}), evidence: item('evidence', counts), uncertainty: item('uncertainty'),
  freshness: item('freshness', {...freshness, metrics_retrieved_at: RECEIPT.metrics_retrieved_at, retrieval_bound_seconds: RECEIPT.retrieval_bound_seconds,
    recorded_at: TIME}),
  limits: item('limits', {limitations: LIMITATIONS})});
const ASSESSMENT = {assessment_id: DATA, method: DATA, alert_id: DATA, notification_id: DATA, outcome: required('outcome'), current_support: required('currentSupport'),
  limitations: LIMITATIONS, recorded_by: DATA, actor_kind: required('actorKind'), recorded_at: TIME};
/** One sample of an engagement comparison (S23 AC4): a number that is not whole is a JSON float, so `value`, `increase`, `ratio` and
 * `median_age_seconds` show as data. */
const SIDE = record({value: DATA, sample: COUNT, missing: COUNT, out_of_band: COUNT, support_ids: IDS, median_age_seconds: DATA});
const ENGAGEMENT_COUNTS = Object.fromEntries(['baseline', 'detection'].flatMap(side => ['sample', 'missing', 'out_of_band'].map(name => [`${side}_${name}`, COUNT])));
/** The coding of one window of a semantic shift assessment (S24 AC7): a share that is not whole is a JSON float, so it shows as data. */
const CODING = record({...Object.fromEntries(['negative', 'positive', 'neutral', 'ambiguous', 'unresolved', 'resolved', 'coded'].map(name => [name, COUNT])),
  negative_share: DATA, languages: record({ko: COUNT, ja: COUNT, en: COUNT, other: COUNT, undetermined: COUNT})});
const SHIFT_COUNTS = Object.fromEntries(['baseline', 'detection'].flatMap(side => ['negative', 'resolved', 'coded'].map(name => [`${side}_${name}`, COUNT])));
/** The model configuration of a semantic assessment (S16 and S24): the installed controversy keys, and the two keys of M2 that a row has only
 * for an endpoint that is not the default one and for a model outside the verified contract. */
const MODEL_CONFIGURATION = record({model: DATA, model_version: DATA, model_contract_version: withNone(DATA, NOT_RECORDED), provider: DATA,
  execution_mode: optional('executionMode'), execution: optional('execution'), measurement_policy: optional('measurementPolicy'), scope_id: DATA, rate_version: DATA,
  input_weight: DATA, cached_weight: DATA, cache_write_weight: DATA, output_weight: DATA, max_input_tokens: COUNT, max_output_tokens: COUNT, max_request_bytes: COUNT,
  max_response_bytes: COUNT, timeout_seconds: COUNT, endpoint: DATA, model_contract: code(MODEL_CONTRACTS)});
const USAGE = record({input_tokens: COUNT, output_tokens: COUNT, total_tokens: COUNT, cached_tokens: COUNT, cache_write_tokens: COUNT, reasoning_tokens: COUNT});
const COMPONENT = record({enabled: FLAG, state: required('componentState'), last_attempt_at: TIME, last_success_at: TIME, reason: optional('storedReason'), next_due: TIME});

/** The schema of every M1 value: MR1 `topics`, MR2 `topic`, MR3 `windows`, MR4 `captures`, MR5 `window`, MR6 `capture`, MR7 `assessments`,
 * MR8 `volume`, `controversy`, `engagement` (S23) and `semantic_shift` (S24), MR9 `snapshots`, the runtime `health`, the source `capability` and the `error`. */
export const MONITORING_DISPLAY = Object.freeze({
  topics: record({topics: list(record({topic_key: DATA, version: COUNT, query: DATA, polling_state: required('pollingState'), last_collection: LAST_COLLECTION})),
    topic_count: COUNT, topics_truncated: FLAG, defaults: SETTINGS, policies: list(POLICY), policy_count: COUNT, policies_truncated: FLAG, methods: METHODS,
    monitoring_operator: FLAG, offline_route: FLAG, campaign_required: FLAG}),
  topic: record({topic_key: DATA, version: COUNT, current: REVISION, revisions: list(REVISION), revision_count: COUNT, revisions_truncated: FLAG, policy: POLICY,
    methods: METHODS, polling_state: required('pollingState'), stalled_reason: optional('stalled'), activations: list(ACTIVATION), activation_count: COUNT,
    activations_truncated: FLAG, attempts: list(ATTEMPT), attempt_count: COUNT, attempts_truncated: FLAG, blocking_attempt: ATTEMPT,
    last_collection: LAST_COLLECTION, suggested_first_window_end: TIME, activation_blockers: list(required('blocker')), window_count: COUNT}),
  windows: record({topic_key: DATA, windows: list(record(WINDOW_ROW)), window_count: COUNT, next_cursor: DATA}),
  captures: record({topic_key: DATA, captures: list(CAPTURE), next_cursor: DATA}),
  window: record({...WINDOW, members: list(CAPTURE), next_cursor: DATA}),
  capture: CAPTURE,
  assessments: record({method: DATA, topic_key: DATA, assessments: list(HISTORY_ROW), assessment_count: COUNT, next_cursor: DATA}),
  volume: record({...ASSESSMENT, method_document: record({...METHOD_DOCUMENT, metric: required('text'), configuration: VOLUME_THRESHOLD}),
    windows: record({detection: record(WINDOW), baseline: record(WINDOW)}), comparison: record({...COMPARED, count_bound: COUNT_BOUND}),
    result_statement: statement(COMPARED)}),
  controversy: record({...ASSESSMENT, status: required('status'), reason: MODEL_REASON, usable: FLAG, support_purged: FLAG,
    method_document: record({...METHOD_DOCUMENT, schema_version: required('schemaVersion'), configuration: CONTROVERSY_THRESHOLD, input_limit: COUNT, context_byte_limit: COUNT}),
    windows: record({window: record(WINDOW)}),
    judgments: list(record({observation_id: DATA, native_id: DATA, position: required('position'), start: COUNT, end: COUNT, excerpt: DATA})),
    judgment_count: COUNT, judgments_truncated: FLAG, position_counts: record({...POSITIONS, count_bound: COUNT_BOUND}), input_observation_ids: IDS, input_digest: DATA,
    configuration: MODEL_CONFIGURATION,
    comparison: record({baseline_window_id: DATA, change_status: required('changeStatus')}),
    generated_by: record({actor_id: DATA, kind: required('actorKind')}), operation_id: DATA,
    usage: USAGE, finished_at: TIME, result_statement: statement(POSITIONS)}),
  engagement: record({...ASSESSMENT, method_document: record({name: required('methodName'), version: required('methodVersion'), definition: DEFINITION,
    significance: required('significance'), uncertainty: Object.freeze({kind: 'code', maps: Object.freeze([STATEMENT_MAPS.uncertainty]), required: true})}),
    windows: record({detection: record(WINDOW), baseline: record(WINDOW)}),
    comparison: record({statistic: required('definitionValue'), metric: required('definitionValue'), unit: required('definitionValue'), age_basis: required('ageBasis'),
      label: required('engagementLabel'), baseline: SIDE, detection: SIDE, increase: DATA, ratio: DATA}),
    result_statement: statement(ENGAGEMENT_COUNTS, {population: {reference_age_seconds: COUNT, age_tolerance_seconds: COUNT}, freshness: {age_basis: required('ageBasis')}})}),
  // S24 AC10: MR8 of the semantic shift method; `unresolved_limit_counts` is a fixed English phrase of the owner, so no element shows it.
  semantic_shift: record({...ASSESSMENT, status: required('status'), reason: MODEL_REASON, usable: FLAG, support_purged: FLAG,
    method_document: record({name: required('methodName'), version: required('methodVersion'), vocabulary: required('definitionVersion'),
      schema_version: required('schemaVersion'), prompt_version: required('definitionVersion'), prompt_digest: DATA, validator_version: required('definitionVersion'),
      definition: SHIFT_DEFINITION, unresolved_limit_counts: DATA, significance: required('significance'),
      uncertainty: Object.freeze({kind: 'code', maps: Object.freeze([STATEMENT_MAPS.uncertainty]), required: true}), input_limit: COUNT, context_byte_limit: COUNT}),
    windows: record({detection: record(WINDOW), baseline: record(WINDOW)}),
    validation: record({checks: record(Object.fromEntries(Object.keys(MONITORING_MAPS.validationCheck).map(name => [name, required('checkState')]))),
      version: required('definitionVersion')}),
    judgments: list(record({observation_id: DATA, window: required('windowRole'), native_id: DATA, code: required('attitudeCode'), language: required('postLanguage'),
      start: COUNT, end: COUNT, excerpt: DATA})),
    judgment_count: COUNT, judgments_truncated: FLAG, coding: record({detection: CODING, baseline: CODING}),
    comparison: record({state: required('shiftState'), baseline_window_id: DATA, change_points: DATA, direction: optional('shiftDirection')}),
    configuration: MODEL_CONFIGURATION, input_observation_ids: record({baseline: IDS, detection: IDS}), input_digest: DATA,
    generated_by: record({actor_id: DATA, kind: required('actorKind')}), operation_id: DATA, usage: USAGE, finished_at: TIME,
    result_statement: statement(SHIFT_COUNTS)}),
  snapshots: record({investigations: list(record({investigation_id: DATA, question: DATA, market_context: DATA, scope_version: COUNT, insight_version: COUNT,
    owner_id: DATA, created_at: TIME, truncated_fields: IDS})), investigation_count: COUNT, investigations_truncated: FLAG}),
  health: record({instances: list(record({instance_id: DATA, state: required('instanceState'), heartbeat_at: TIME,
    components: record({polling: COMPONENT, volume: COMPONENT, engagement: COMPONENT})})), instance_count: COUNT, instances_truncated: FLAG, checked_at: TIME}),
  capability: record({route_id: DATA, label: required('route'), operations: list(required('operation')), task_integration: required('taskIntegration'),
    readiness: record({installed: FLAG, configuration: required('configuration'), permission: required('permission'), access: required('access'),
      activation: required('activationFacet'), manifest_check: required('manifestCheck'),
      missing_prerequisites: list(Object.freeze({kind: 'prerequisite', maps: Object.freeze([MONITORING_MAPS.prerequisite])}))})}),
  error: record({reason: Object.freeze({...optional('reason'), none: tr => tr.t('monitoring.error.generic')})}),
});

/** The wire fields that hold structure or page bookkeeping: no element labels them. */
export const UNLABELLED_FIELDS = Object.freeze(['topics', 'topic_count', 'topics_truncated', 'defaults', 'policies', 'policy_count', 'policies_truncated', 'methods',
  'volume', 'controversy', 'engagement', 'threshold', 'model_ready', 'monitoring_operator', 'offline_route', 'campaign_required', 'last_collection', 'current', 'revisions',
  'revision_count', 'revisions_truncated', 'policy', 'activations', 'activation_count', 'activations_truncated', 'attempts', 'attempt_count', 'attempts_truncated',
  'blocking_attempt', 'activation_blockers', 'stalled_reason', 'windows', 'next_cursor', 'captures', 'body', 'text', 'metrics', 'metric_definitions', 'missing_fields', 'source_reference',
  'members', 'assessments', 'assessment_count', 'method_document', 'detection', 'window', 'comparison', 'count_bound', 'result_statement', 'decision', 'population',
  'evidence', 'time_window', 'freshness', 'source_coverage', 'method_versions', 'code', 'data', 'judgments', 'judgment_count', 'judgments_truncated', 'position_counts',
  'excerpt', 'input_observation_ids', 'generated_by', 'usage', 'investigations', 'investigation_count', 'investigations_truncated', 'truncated_fields', 'market_context',
  'instances', 'components', 'polling', 'instance_count', 'instances_truncated', 'readiness', 'manifest_check', 'kind', 'occurrence_id', 'actor_id',
  // S24: the shift structure, and the names that show a text of their own map (attitude codes, languages, checks, definition fields).
  'semantic_shift', 'validation', 'checks', 'spans', 'membership', 'coding', 'languages', 'negative', 'positive', 'neutral', 'ambiguous', 'ko', 'ja', 'en', 'other',
  'undetermined', 'unresolved_limit_counts', ...Object.keys(SHIFT_DEFINITION_TEXT)]);

const FIELD_KEYS = catalogMap('monitoring.field.');
const camel = name => name.replace(/_([a-z0-9])/g, (_, letter) => letter.toUpperCase());
/** The label of each field by its wire name (`monitoring.field.<camelCase>`). */
export const MONITORING_FIELD_TEXT = (() => {
  const labels = {}, used = new Set(), skipped = new Set(UNLABELLED_FIELDS);
  const walk = kind => {
    if (kind.kind === 'list') walk(kind.item);
    if (kind.kind !== 'record') return;
    for (const [name, field] of Object.entries(kind.fields)) {
      if (Object.hasOwn(FIELD_KEYS, camel(name))) { labels[name] = FIELD_KEYS[camel(name)]; used.add(camel(name)); }
      else if (!skipped.has(name)) throw new Error(`unlabelled_monitoring_field ${name}`);
      walk(field);
    }
  };
  Object.values(MONITORING_DISPLAY).forEach(walk);
  const unused = Object.keys(FIELD_KEYS).filter(key => !used.has(key));
  if (unused.length) throw new Error(`unused_monitoring_field ${unused.join(' ')}`);
  return Object.freeze(labels);
})();

const VIEW = createDisplay({fields: MONITORING_FIELD_TEXT, none: tr => tr.t('monitoring.value.none'), unreadable: tr => tr.t('monitoring.value.unreadable'),
  unknown: tr => tr.t('monitoring.value.unknown'), yes: tr => tr.t('monitoring.value.yes'), no: tr => tr.t('monitoring.value.no'), unknownEntry: false,
  name: 'monitoring', time: (tr, shown) => tr.t('monitoring.value.time', shown)});

/** Show one M1 value of the schema kind `kind` (an entry of MONITORING_DISPLAY or a kind below it). Total: every value gives `{text, codes}`. */
export function monitoringDisplay(kind, value) {
  if (kind.kind === 'list' && kind.none && Array.isArray(value) && value.length === 0) return VIEW.display(kind, null);
  return VIEW.display(kind, value);
}

/** The schema kind and the value at `path` below `kind` and `value`; an unreadable parent gives the unreadable value. The leaf shows
 * through `monitoringDisplay`, so an empty list with a none text shows that text (S22 P24: "None reported" for no missing field). */
export function monitoringDisplayAt(kind, value, path) {
  for (const key of path) {
    kind = kind.kind === 'record' ? kind.fields[key] : undefined;
    if (!kind) throw new Error('invalid_monitoring_display_path');
    value = isUnreadable(value) ? value : value !== null && typeof value === 'object' && !Array.isArray(value) ? value[key] : undefined;
  }
  return monitoringDisplay(kind, value);
}

/** One counted value with its bound (AC10): `lower_bound` shows "at least N"; `exact` shows N; null shows none. */
export function countDisplay(kind, value, bound) {
  const shown = VIEW.display(kind, value);
  if (typeof value !== 'number' || bound === 'exact') return shown;
  if (bound !== 'lower_bound') return VIEW.display(kind, {state: 'unreadable'});
  return {...shown, text: tr => tr.t('monitoring.value.atLeast', {value: shown.text(tr)})};
}

/** The attributes of an element that shows `shown`: `data-value` holds its codes. */
export function monitoringDisplayAttributes(shown) { return {'data-value': shown.codes.join(' ')}; }
