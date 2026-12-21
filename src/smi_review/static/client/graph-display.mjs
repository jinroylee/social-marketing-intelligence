/** The display schema of the graph screen (S18 AC12): every visible leaf of PR, GR1 and GC1 data with one schema kind.
 *
 * `graphDisplay(kind, value)` and `graphDisplayAt(kind, value, path)` are the one total render function over the shared engine
 * `createDisplay` of `catalogs.mjs`: null gives `graph.value.none`, the unreadable value and a value of a wrong JSON type give
 * `graph.code.unreadable`, and a code outside its map gives `graph.code.unknown`. A coded field that the owner always writes is
 * `required`: null or a missing value gives `graph.code.unreadable`, also for a missing key inside a record (S18-GF3, S18-R1-C8). The result is `{text, codes}`; the screen shows
 * `text(tr)` and puts the codes in `data-value` (`graphDisplayAttributes`). No branch shows a raw code or JSON text.
 *
 * Each `GRAPH_*_TEXT` map is a finite code-to-text map of one owner code set; an import-time check makes each map equal its catalog
 * namespace. `GRAPH_REASON_TEXT` equals `smi_review.graph_routes.GC1_REASONS`. `GRAPH_LABEL_TEXT` labels every record field.
 */
import {DISPLAY_KINDS, catalogs, createDisplay} from './catalogs.mjs';
import {UNAVAILABLE} from './freshness.mjs';

const {DATA, COUNT, FLAG, TIME, code: optionalCode, record, list, exact, entries} = DISPLAY_KINDS;
// A coded field that the owner writes in every shape of its record: null or a missing value is unreadable, also as a missing key of
// a record (S18-GF3, S18-R1-C8). The attribute reason (`field_assertions.reason` is nullable), the GC1 error reason (null for a body
// refusal) and `specificity` (only a product has it, smi_knowledge/catalog.py and extraction.py) use `optionalCode`.
const code = (...maps) => Object.freeze({...optionalCode(...maps), required: true});

export const GRAPH_STATUS_TEXT = Object.freeze({
  ok: tr => tr.t('graph.status.ok'),
  empty: tr => tr.t('graph.status.empty'),
  root_unavailable: tr => tr.t('graph.status.root_unavailable'),
  restart_required: tr => tr.t('graph.status.restart_required'),
  stored_state_unreadable: tr => tr.t('graph.status.stored_state_unreadable'),
});
export const GRAPH_HEADER_STATUS_TEXT = Object.freeze({
  ok: tr => tr.t('graph.headerStatus.ok'),
  stored_state_unreadable: tr => tr.t('graph.headerStatus.stored_state_unreadable'),
});
export const GRAPH_COMMAND_STATUS_TEXT = Object.freeze({
  saved: tr => tr.t('graph.commandStatus.saved'),
  duplicate: tr => tr.t('graph.commandStatus.duplicate'),
});
export const GRAPH_REASON_TEXT = Object.freeze({
  invalid_graph_scope: tr => tr.t('graph.reason.invalid_graph_scope'),
  invalid_graph_request: tr => tr.t('graph.reason.invalid_graph_request'),
  graph_request_conflict: tr => tr.t('graph.reason.graph_request_conflict'),
});
export const GRAPH_KIND_TEXT = Object.freeze({
  account: tr => tr.t('graph.kind.account'),
  content: tr => tr.t('graph.kind.content'),
  brand: tr => tr.t('graph.kind.brand'),
  product: tr => tr.t('graph.kind.product'),
});
export const GRAPH_LABEL_BASIS_TEXT = Object.freeze({
  observed: tr => tr.t('graph.labelBasis.observed'),
  human: tr => tr.t('graph.labelBasis.human'),
});
export const GRAPH_BASIS_TEXT = Object.freeze({
  observed: tr => tr.t('graph.basis.observed'),
  derived: tr => tr.t('graph.basis.derived'),
  human: tr => tr.t('graph.basis.human'),
});
export const GRAPH_PREDICATE_TEXT = Object.freeze({
  author_account: tr => tr.t('graph.predicate.author_account'),
  brand_mention: tr => tr.t('graph.predicate.brand_mention'),
  product_mention: tr => tr.t('graph.predicate.product_mention'),
  catalog_brand: tr => tr.t('graph.predicate.catalog_brand'),
});
export const GRAPH_DIRECTION_TEXT = Object.freeze({
  both: tr => tr.t('graph.direction.both'),
  outgoing: tr => tr.t('graph.direction.outgoing'),
  incoming: tr => tr.t('graph.direction.incoming'),
});
export const GRAPH_ATTRIBUTE_STATE_TEXT = Object.freeze({
  observed: tr => tr.t('graph.attributeState.observed'),
  not_returned: tr => tr.t('graph.attributeState.not_returned'),
  [UNAVAILABLE]: tr => tr.t('graph.attributeState.unavailable'),
  removed: tr => tr.t('graph.attributeState.removed'),
});
export const GRAPH_ATTRIBUTE_REASON_TEXT = Object.freeze({
  absent_from_snapshot: tr => tr.t('graph.attributeReason.absent_from_snapshot'),
  invalid_source_value: tr => tr.t('graph.attributeReason.invalid_source_value'),
  missing_stable_id: tr => tr.t('graph.attributeReason.missing_stable_id'),
});
export const GRAPH_MISSING_TEXT = Object.freeze({
  source_as_of_unknown: tr => tr.t('graph.missing.source_as_of_unknown'),
  caption_interpretations_not_published: tr => tr.t('graph.missing.caption_interpretations_not_published'),
});
export const GRAPH_UNCERTAINTY_TEXT = Object.freeze({
  not_complete_market_coverage: tr => tr.t('graph.uncertainty.not_complete_market_coverage'),
  ranking_within_inspected_window: tr => tr.t('graph.uncertainty.ranking_within_inspected_window'),
  derived_scope_limited_recall: tr => tr.t('graph.uncertainty.derived_scope_limited_recall'),
  indexing_limited_or_unsupported: tr => tr.t('graph.uncertainty.indexing_limited_or_unsupported'),
  no_matching_permitted_published_support: tr => tr.t('graph.uncertainty.no_matching_permitted_published_support'),
});
export const GRAPH_LIMITATION_TEXT = Object.freeze({
  work_limit_excludes_projection_build: tr => tr.t('graph.limitation.work_limit_excludes_projection_build'),
  bounded_published_support: tr => tr.t('graph.limitation.bounded_published_support'),
  not_complete_market_coverage: tr => tr.t('graph.limitation.not_complete_market_coverage'),
  adjacency_does_not_establish_identity_equivalence: tr => tr.t('graph.limitation.adjacency_does_not_establish_identity_equivalence'),
  mentions_do_not_establish_use_or_endorsement: tr => tr.t('graph.limitation.mentions_do_not_establish_use_or_endorsement'),
});
export const GRAPH_DECISION_TEXT = Object.freeze({
  none_exploration_view: tr => tr.t('graph.decision.none_exploration_view'),
});
export const GRAPH_MARKET_COVERAGE_TEXT = Object.freeze({
  not_complete_market_coverage: tr => tr.t('graph.marketCoverage.not_complete_market_coverage'),
});
export const GRAPH_SOURCE_SCOPE_TEXT = Object.freeze({
  bounded_committed_publication_window: tr => tr.t('graph.sourceScope.bounded_committed_publication_window'),
});
export const GRAPH_PRODUCER_TEXT = Object.freeze({
  human: tr => tr.t('graph.producer.human'),
  automation: tr => tr.t('graph.producer.automation'),
});
export const GRAPH_WITHHELD_TEXT = Object.freeze({
  withheld: tr => tr.t('graph.withheld.withheld'),
  expired: tr => tr.t('graph.withheld.expired'),
  invalid_metadata: tr => tr.t('graph.withheld.invalid_metadata'),
  [UNAVAILABLE]: tr => tr.t('graph.withheld.unavailable'),
  restricted: tr => tr.t('graph.withheld.restricted'),
});
export const GRAPH_PRECISION_TEXT = Object.freeze({
  exact: tr => tr.t('graph.precision.exact'),
  approximate: tr => tr.t('graph.precision.approximate'),
});
export const GRAPH_INTERPRETATION_STATE_TEXT = Object.freeze({
  supported: tr => tr.t('graph.interpretationState.supported'),
  [UNAVAILABLE]: tr => tr.t('graph.interpretationState.unavailable'),
  review_required: tr => tr.t('graph.interpretationState.review_required'),
});
export const GRAPH_REVIEW_STATUS_TEXT = Object.freeze({
  provisional: tr => tr.t('graph.reviewStatus.provisional'),
  pending_translation_assisted_review: tr => tr.t('graph.reviewStatus.pending_translation_assisted_review'),
});
export const GRAPH_INTERPRETATION_METHOD_TEXT = Object.freeze({
  literal_catalog_alias: tr => tr.t('graph.interpretationMethod.literal_catalog_alias'),
});
export const GRAPH_STANCE_TEXT = Object.freeze({
  not_assessed: tr => tr.t('graph.stance.not_assessed'),
});
export const GRAPH_SPECIFICITY_TEXT = Object.freeze({
  family: tr => tr.t('graph.specificity.family'),
  variant: tr => tr.t('graph.specificity.variant'),
});
export const GRAPH_SOURCE_FIELD_TEXT = Object.freeze({
  biography: tr => tr.t('graph.sourceField.biography'),
  profile_metrics: tr => tr.t('graph.sourceField.profile_metrics'),
  account_equivalence_unestablished: tr => tr.t('graph.sourceField.account_equivalence_unestablished'),
  post_id: tr => tr.t('graph.sourceField.post_id'),
  profile_id: tr => tr.t('graph.sourceField.profile_id'),
  description: tr => tr.t('graph.sourceField.description'),
  create_time: tr => tr.t('graph.sourceField.create_time'),
  profile_username: tr => tr.t('graph.sourceField.profile_username'),
  play_count: tr => tr.t('graph.sourceField.play_count'),
  digg_count: tr => tr.t('graph.sourceField.digg_count'),
  comment_count: tr => tr.t('graph.sourceField.comment_count'),
  collect_count: tr => tr.t('graph.sourceField.collect_count'),
  comparison_grade_post_history: tr => tr.t('graph.sourceField.comparison_grade_post_history'),
  profile: tr => tr.t('graph.sourceField.profile'),
  followers: tr => tr.t('graph.sourceField.followers'),
  recent_post_history: tr => tr.t('graph.sourceField.recent_post_history'),
  audience_geography: tr => tr.t('graph.sourceField.audience_geography'),
  fees: tr => tr.t('graph.sourceField.fees'),
  availability: tr => tr.t('graph.sourceField.availability'),
  media: tr => tr.t('graph.sourceField.media'),
  sales: tr => tr.t('graph.sourceField.sales'),
  author_account: tr => tr.t('graph.sourceField.author_account'),
  creator: tr => tr.t('graph.sourceField.creator'),
  product_association: tr => tr.t('graph.sourceField.product_association'),
  post_history: tr => tr.t('graph.sourceField.post_history'),
  follower_count: tr => tr.t('graph.sourceField.follower_count'),
  view_count: tr => tr.t('graph.sourceField.view_count'),
  engagement_counts: tr => tr.t('graph.sourceField.engagement_counts'),
  sales_outcomes: tr => tr.t('graph.sourceField.sales_outcomes'),
  handle: tr => tr.t('graph.sourceField.handle'),
  caption: tr => tr.t('graph.sourceField.caption'),
  published_at: tr => tr.t('graph.sourceField.published_at'),
  url: tr => tr.t('graph.sourceField.url'),
  post_url: tr => tr.t('graph.sourceField.post_url'),
  nickname: tr => tr.t('graph.sourceField.nickname'),
  views: tr => tr.t('graph.sourceField.views'),
  likes: tr => tr.t('graph.sourceField.likes'),
  comments: tr => tr.t('graph.sourceField.comments'),
  shares: tr => tr.t('graph.sourceField.shares'),
  display_name: tr => tr.t('graph.sourceField.display_name'),
  profile_url: tr => tr.t('graph.sourceField.profile_url'),
  following: tr => tr.t('graph.sourceField.following'),
  videos_count: tr => tr.t('graph.sourceField.videos_count'),
  share_count: tr => tr.t('graph.sourceField.share_count'),
  saves: tr => tr.t('graph.sourceField.saves'),
});
export const GRAPH_LABEL_TEXT = Object.freeze({
  search_id: tr => tr.t('graph.label.search_id'),
  workspace_id: tr => tr.t('graph.label.workspace_id'),
  status: tr => tr.t('graph.label.status'),
  root_id: tr => tr.t('graph.label.root_id'),
  method_version: tr => tr.t('graph.label.method_version'),
  selection_digest: tr => tr.t('graph.label.selection_digest'),
  support_digest: tr => tr.t('graph.label.support_digest'),
  seed_pages: tr => tr.t('graph.label.seed_pages'),
  seed_query_results: tr => tr.t('graph.label.seed_query_results'),
  seed_ordinal: tr => tr.t('graph.label.seed_ordinal'),
  seed_truncation: tr => tr.t('graph.label.seed_truncation'),
  omitted_matching_entities: tr => tr.t('graph.label.omitted_matching_entities'),
  truncated: tr => tr.t('graph.label.truncated'),
  repeated_entity_ids: tr => tr.t('graph.label.repeated_entity_ids'),
  branch_id: tr => tr.t('graph.label.branch_id'),
  memberships: tr => tr.t('graph.label.memberships'),
  entity_ids: tr => tr.t('graph.label.entity_ids'),
  relationship_ids: tr => tr.t('graph.label.relationship_ids'),
  traversal_coverage: tr => tr.t('graph.label.traversal_coverage'),
  depth_reached: tr => tr.t('graph.label.depth_reached'),
  inspected_relationships: tr => tr.t('graph.label.inspected_relationships'),
  hop_limit_reached: tr => tr.t('graph.label.hop_limit_reached'),
  node_limit_reached: tr => tr.t('graph.label.node_limit_reached'),
  relationship_limit_reached: tr => tr.t('graph.label.relationship_limit_reached'),
  work_limit_reached: tr => tr.t('graph.label.work_limit_reached'),
  unavailable_ids: tr => tr.t('graph.label.unavailable_ids'),
  list_truncation: tr => tr.t('graph.label.list_truncation'),
  count: tr => tr.t('graph.label.count'),
  omitted_oversize: tr => tr.t('graph.label.omitted_oversize'),
  unavailable_entity_ids: tr => tr.t('graph.label.unavailable_entity_ids'),
  unavailable_relationship_ids: tr => tr.t('graph.label.unavailable_relationship_ids'),
  nodes: tr => tr.t('graph.label.nodes'),
  relationships: tr => tr.t('graph.label.relationships'),
  traversal: tr => tr.t('graph.label.traversal'),
  max_hops: tr => tr.t('graph.label.max_hops'),
  node_limit: tr => tr.t('graph.label.node_limit'),
  relationship_limit: tr => tr.t('graph.label.relationship_limit'),
  work_limit: tr => tr.t('graph.label.work_limit'),
  direction: tr => tr.t('graph.label.direction'),
  kinds: tr => tr.t('graph.label.kinds'),
  platforms: tr => tr.t('graph.label.platforms'),
  namespaces: tr => tr.t('graph.label.namespaces'),
  predicates: tr => tr.t('graph.label.predicates'),
  bases: tr => tr.t('graph.label.bases'),
  observation_ids: tr => tr.t('graph.label.observation_ids'),
  traversal_digest: tr => tr.t('graph.label.traversal_digest'),
  current_coverage: tr => tr.t('graph.label.current_coverage'),
  permitted_members: tr => tr.t('graph.label.permitted_members'),
  unavailable_or_superseded_members: tr => tr.t('graph.label.unavailable_or_superseded_members'),
  unavailable_or_review_interpretations: tr => tr.t('graph.label.unavailable_or_review_interpretations'),
  result_statement: tr => tr.t('graph.label.result_statement'),
  decision: tr => tr.t('graph.label.decision'),
  observed_population: tr => tr.t('graph.label.observed_population'),
  seed_ordinals: tr => tr.t('graph.label.seed_ordinals'),
  pinned_members: tr => tr.t('graph.label.pinned_members'),
  market_coverage: tr => tr.t('graph.label.market_coverage'),
  source_coverage: tr => tr.t('graph.label.source_coverage'),
  scope: tr => tr.t('graph.label.scope'),
  scan_bound: tr => tr.t('graph.label.scan_bound'),
  publication_frontier: tr => tr.t('graph.label.publication_frontier'),
  time_window: tr => tr.t('graph.label.time_window'),
  captured_from: tr => tr.t('graph.label.captured_from'),
  captured_to: tr => tr.t('graph.label.captured_to'),
  versions: tr => tr.t('graph.label.versions'),
  traversal_method_version: tr => tr.t('graph.label.traversal_method_version'),
  selection_method_version: tr => tr.t('graph.label.selection_method_version'),
  query_method_version: tr => tr.t('graph.label.query_method_version'),
  evidence: tr => tr.t('graph.label.evidence'),
  uncertainty: tr => tr.t('graph.label.uncertainty'),
  freshness: tr => tr.t('graph.label.freshness'),
  checked_at: tr => tr.t('graph.label.checked_at'),
  policy_frontier: tr => tr.t('graph.label.policy_frontier'),
  cursor_expires_at: tr => tr.t('graph.label.cursor_expires_at'),
  limits: tr => tr.t('graph.label.limits'),
  expiries: tr => tr.t('graph.label.expiries'),
  cursor: tr => tr.t('graph.label.cursor'),
  generation: tr => tr.t('graph.label.generation'),
  bounds: tr => tr.t('graph.label.bounds'),
  limit: tr => tr.t('graph.label.limit'),
  actual: tr => tr.t('graph.label.actual'),
  reached: tr => tr.t('graph.label.reached'),
  scan: tr => tr.t('graph.label.scan'),
  members: tr => tr.t('graph.label.members'),
  projection_members: tr => tr.t('graph.label.projection_members'),
  work: tr => tr.t('graph.label.work'),
  bytes: tr => tr.t('graph.label.bytes'),
  limitations: tr => tr.t('graph.label.limitations'),
  entity_id: tr => tr.t('graph.label.entity_id'),
  identity: tr => tr.t('graph.label.identity'),
  platform: tr => tr.t('graph.label.platform'),
  namespace: tr => tr.t('graph.label.namespace'),
  kind: tr => tr.t('graph.label.kind'),
  native_id: tr => tr.t('graph.label.native_id'),
  reference_id: tr => tr.t('graph.label.reference_id'),
  label: tr => tr.t('graph.label.label'),
  label_assertion_id: tr => tr.t('graph.label.label_assertion_id'),
  basis: tr => tr.t('graph.label.basis'),
  attributes: tr => tr.t('graph.label.attributes'),
  assertion_id: tr => tr.t('graph.label.assertion_id'),
  subject_id: tr => tr.t('graph.label.subject_id'),
  field: tr => tr.t('graph.label.field'),
  state: tr => tr.t('graph.label.state'),
  value: tr => tr.t('graph.label.value'),
  locator: tr => tr.t('graph.label.locator'),
  reason: tr => tr.t('graph.label.reason'),
  metrics: tr => tr.t('graph.label.metrics'),
  metric_id: tr => tr.t('graph.label.metric_id'),
  definition: tr => tr.t('graph.label.definition'),
  native_name: tr => tr.t('graph.label.native_name'),
  raw_display: tr => tr.t('graph.label.raw_display'),
  precision: tr => tr.t('graph.label.precision'),
  unit: tr => tr.t('graph.label.unit'),
  measured_at: tr => tr.t('graph.label.measured_at'),
  unknowns: tr => tr.t('graph.label.unknowns'),
  support: tr => tr.t('graph.label.support'),
  publication_id: tr => tr.t('graph.label.publication_id'),
  observation_id: tr => tr.t('graph.label.observation_id'),
  derivation_id: tr => tr.t('graph.label.derivation_id'),
  source_reference: tr => tr.t('graph.label.source_reference'),
  captured_at: tr => tr.t('graph.label.captured_at'),
  source_as_of: tr => tr.t('graph.label.source_as_of'),
  ingested_at: tr => tr.t('graph.label.ingested_at'),
  source_published_at: tr => tr.t('graph.label.source_published_at'),
  source_subject_id: tr => tr.t('graph.label.source_subject_id'),
  synthetic: tr => tr.t('graph.label.synthetic'),
  method: tr => tr.t('graph.label.method'),
  derived_at: tr => tr.t('graph.label.derived_at'),
  mapper_key: tr => tr.t('graph.label.mapper_key'),
  policy_version: tr => tr.t('graph.label.policy_version'),
  publication_context: tr => tr.t('graph.label.publication_context'),
  publication_method: tr => tr.t('graph.label.publication_method'),
  publication_producer: tr => tr.t('graph.label.publication_producer'),
  publication_time: tr => tr.t('graph.label.publication_time'),
  actor_id: tr => tr.t('graph.label.actor_id'),
  aliases: tr => tr.t('graph.label.aliases'),
  catalogs: tr => tr.t('graph.label.catalogs'),
  catalog_id: tr => tr.t('graph.label.catalog_id'),
  digest: tr => tr.t('graph.label.digest'),
  recorded_by: tr => tr.t('graph.label.recorded_by'),
  recorded_at: tr => tr.t('graph.label.recorded_at'),
  reference: tr => tr.t('graph.label.reference'),
  id: tr => tr.t('graph.label.id'),
  name: tr => tr.t('graph.label.name'),
  brand_id: tr => tr.t('graph.label.brand_id'),
  specificity: tr => tr.t('graph.label.specificity'),
  coverage: tr => tr.t('graph.label.coverage'),
  unavailable_fields: tr => tr.t('graph.label.unavailable_fields'),
  relationship_id: tr => tr.t('graph.label.relationship_id'),
  source: tr => tr.t('graph.label.source'),
  target: tr => tr.t('graph.label.target'),
  predicate: tr => tr.t('graph.label.predicate'),
  interpretation: tr => tr.t('graph.label.interpretation'),
  run_id: tr => tr.t('graph.label.run_id'),
  source_assertion_id: tr => tr.t('graph.label.source_assertion_id'),
  published_at: tr => tr.t('graph.label.published_at'),
  review_status: tr => tr.t('graph.label.review_status'),
  span: tr => tr.t('graph.label.span'),
  start: tr => tr.t('graph.label.start'),
  end: tr => tr.t('graph.label.end'),
  text: tr => tr.t('graph.label.text'),
  product_id: tr => tr.t('graph.label.product_id'),
  stance: tr => tr.t('graph.label.stance'),
  catalog: tr => tr.t('graph.label.catalog'),
  created_at: tr => tr.t('graph.label.created_at'),
  producer: tr => tr.t('graph.label.producer'),
  query_result_id: tr => tr.t('graph.label.query_result_id'),
  include_synthetic: tr => tr.t('graph.label.include_synthetic'),
  member_limit: tr => tr.t('graph.label.member_limit'),
  entity_limit: tr => tr.t('graph.label.entity_limit'),
  neighbor_limit: tr => tr.t('graph.label.neighbor_limit'),
});

// The schema ---------------------------------------------------------------------------------------------------------------

const KIND = code(GRAPH_KIND_TEXT);
const IDS = list(DATA);
const BOUND = record({limit: COUNT, actual: COUNT, reached: FLAG});
const SOURCE_IDENTITY = record({platform: DATA, namespace: DATA, kind: KIND, native_id: DATA});
const CATALOG_IDENTITY = record({kind: KIND, reference_id: DATA});
/** A source entity identity or a catalog entity identity; any other shape is unreadable (AC12). */
const IDENTITY = exact(SOURCE_IDENTITY, CATALOG_IDENTITY);
const PRODUCER = record({actor_id: DATA, kind: code(GRAPH_PRODUCER_TEXT)});
const FIELD_NAME = Object.freeze({kind: 'field', fields: GRAPH_SOURCE_FIELD_TEXT, metricPrefix: 'metric:',
  metric: (tr, field) => tr.t('graph.missing.metric', {field}), otherField: tr => tr.t('graph.missing.otherField')});
/** An unknown: a fixed code, a field that the source declares as not supplied, or `<field>:<state>` (the S15 `missing` kind). */
const MISSING = Object.freeze({kind: 'missing', codes: Object.freeze([GRAPH_MISSING_TEXT]), fields: GRAPH_SOURCE_FIELD_TEXT,
  states: GRAPH_ATTRIBUTE_STATE_TEXT, metricPrefix: 'metric:', declared: (tr, field) => tr.t('graph.missing.declared', {field}),
  metric: (tr, field) => tr.t('graph.missing.metric', {field}), otherField: tr => tr.t('graph.missing.otherField'),
  qualified: (tr, field, state) => tr.t('graph.missing.field', {field, state})});
const SUPPORT = record({publication_id: DATA, observation_id: DATA, derivation_id: DATA, source_reference: DATA, captured_at: TIME,
  source_as_of: TIME, ingested_at: TIME, source_published_at: TIME, source_subject_id: DATA, synthetic: FLAG,
  method: record({derived_at: TIME, mapper_key: DATA, policy_version: DATA}),
  coverage: record({unavailable_fields: list(FIELD_NAME)}),
  publication_context: record({publication_method: DATA, publication_producer: PRODUCER, publication_time: TIME})});
const ATTRIBUTE = record({assertion_id: DATA, subject_id: DATA, field: FIELD_NAME, state: code(GRAPH_ATTRIBUTE_STATE_TEXT),
  value: Object.freeze({kind: 'value', object: SOURCE_IDENTITY}), locator: DATA, reason: optionalCode(GRAPH_ATTRIBUTE_REASON_TEXT),
  platform: DATA, namespace: DATA, kind: KIND, native_id: DATA});
const METRIC = record({metric_id: DATA, subject_id: DATA, definition: DATA, native_name: DATA, value: DATA, raw_display: DATA,
  precision: code(GRAPH_PRECISION_TEXT), unit: DATA, measured_at: TIME, locator: DATA, platform: DATA, namespace: DATA, kind: KIND,
  native_id: DATA});
const CATALOG_RECORD = record({catalog_id: DATA, digest: DATA, recorded_by: DATA, recorded_at: TIME});
const SPECIFICITY = optionalCode(GRAPH_SPECIFICITY_TEXT);
const ATTRIBUTION = record({...CATALOG_RECORD.fields, reference: record({id: DATA, name: DATA, brand_id: DATA, specificity: SPECIFICITY,
  aliases: IDS})});
const ENTITY = record({entity_id: DATA, identity: IDENTITY, label: DATA, label_assertion_id: DATA, basis: code(GRAPH_LABEL_BASIS_TEXT),
  attributes: list(ATTRIBUTE), metrics: list(METRIC), unknowns: list(MISSING), support: list(SUPPORT), aliases: IDS,
  catalogs: list(ATTRIBUTION)});
const BASIS = code(GRAPH_BASIS_TEXT);
const PREDICATE = code(GRAPH_PREDICATE_TEXT);
const INTERPRETATION = record({id: DATA, run_id: DATA, observation_id: DATA, subject_id: DATA, source_assertion_id: DATA, catalog_id: DATA,
  source_reference: DATA, basis: BASIS, state: code(GRAPH_INTERPRETATION_STATE_TEXT), review_status: code(GRAPH_REVIEW_STATUS_TEXT),
  predicate: PREDICATE, method_version: DATA, captured_at: TIME, published_at: TIME, recorded_at: TIME, recorded_by: DATA,
  span: record({start: COUNT, end: COUNT, text: DATA}),
  value: record({brand_id: DATA, product_id: DATA, interpretation: code(GRAPH_INTERPRETATION_METHOD_TEXT), specificity: SPECIFICITY,
    stance: code(GRAPH_STANCE_TEXT)})});
const RELATIONSHIP = record({relationship_id: DATA, source: DATA, target: DATA, predicate: PREDICATE, basis: BASIS, assertion_id: DATA,
  interpretation: INTERPRETATION, catalog: CATALOG_RECORD, support: SUPPORT});
const LIMITATION = code(GRAPH_LIMITATION_TEXT);
const TRUNCATION = record({count: COUNT, truncated: FLAG});
const SCOPE = record({text: DATA, platforms: IDS, namespaces: IDS, kinds: list(KIND), captured_from: DATA, captured_to: DATA,
  member_limit: COUNT, entity_limit: COUNT, neighbor_limit: COUNT});

/** The display schema of every S18 value: PR `page` data (and its `entity` and `relationship` items), GR1 `header`, GC1 `command`
 * and the GC1 `error` reason. A screen shows an S18 value only through `graphDisplay` with its entry here. */
export const GRAPH_DISPLAY = Object.freeze({
  page: record({search_id: DATA, workspace_id: DATA, status: code(GRAPH_STATUS_TEXT), root_id: DATA, method_version: DATA,
    selection_digest: DATA, support_digest: DATA, seed_pages: COUNT, seed_query_results: list(list(DATA)), seed_ordinal: COUNT,
    seed_truncation: record({omitted_matching_entities: COUNT, truncated: FLAG}), repeated_entity_ids: IDS, branch_id: DATA,
    memberships: entries(record({entity_ids: IDS, relationship_ids: IDS})),
    traversal_coverage: record({depth_reached: COUNT, inspected_relationships: COUNT, hop_limit_reached: FLAG, node_limit_reached: FLAG,
      relationship_limit_reached: FLAG, work_limit_reached: FLAG, truncated: FLAG}),
    unavailable_ids: record({entity_ids: IDS, relationship_ids: IDS}),
    list_truncation: record({seed_query_results: TRUNCATION, omitted_oversize: TRUNCATION, repeated_entity_ids: TRUNCATION,
      unavailable_entity_ids: TRUNCATION, unavailable_relationship_ids: TRUNCATION}),
    omitted_oversize: IDS, nodes: list(ENTITY), relationships: list(RELATIONSHIP),
    traversal: record({max_hops: COUNT, node_limit: COUNT, relationship_limit: COUNT, work_limit: COUNT, direction: code(GRAPH_DIRECTION_TEXT),
      kinds: list(KIND), platforms: IDS, namespaces: IDS, predicates: list(PREDICATE), bases: list(BASIS), observation_ids: IDS}),
    traversal_digest: DATA,
    current_coverage: record({permitted_members: COUNT, unavailable_or_superseded_members: COUNT, unavailable_or_review_interpretations: COUNT}),
    result_statement: record({decision: code(GRAPH_DECISION_TEXT),
      observed_population: record({seed_ordinals: COUNT, pinned_members: COUNT, permitted_members: COUNT}),
      market_coverage: code(GRAPH_MARKET_COVERAGE_TEXT),
      source_coverage: record({scope: code(GRAPH_SOURCE_SCOPE_TEXT), scan_bound: COUNT, publication_frontier: DATA}),
      time_window: record({captured_from: DATA, captured_to: DATA}),
      versions: record({method_version: DATA, traversal_method_version: DATA, selection_method_version: DATA, query_method_version: DATA}),
      evidence: record({nodes: COUNT, relationships: COUNT, omitted_oversize: COUNT, support_digest: DATA}),
      uncertainty: list(code(GRAPH_UNCERTAINTY_TEXT)), freshness: record({checked_at: TIME, policy_frontier: DATA, cursor_expires_at: TIME}), limits: list(LIMITATION)}),
    policy_frontier: DATA, checked_at: TIME, expiries: list(TIME), cursor: DATA, generation: COUNT,
    bounds: record({scan: BOUND, members: BOUND, projection_members: BOUND, nodes: BOUND, relationships: BOUND, work: BOUND, bytes: BOUND}),
    limitations: list(LIMITATION)}),
  entity: ENTITY,
  relationship: RELATIONSHIP,
  header: record({search_id: DATA, workspace_id: DATA, status: code(GRAPH_HEADER_STATUS_TEXT), created_at: TIME, producer: PRODUCER,
    method_version: DATA, traversal_method_version: DATA, selection_method_version: DATA, query_result_id: DATA, include_synthetic: FLAG,
    scope: SCOPE, checked_at: TIME}),
  command: record({status: code(GRAPH_COMMAND_STATUS_TEXT), search_id: DATA}),
  error: record({reason: optionalCode(GRAPH_REASON_TEXT)}),
  withheld: code(GRAPH_WITHHELD_TEXT),
});

const GRAPH_VIEW = createDisplay({fields: GRAPH_LABEL_TEXT, none: tr => tr.t('graph.value.none'), unreadable: tr => tr.t('graph.code.unreadable'),
  unknown: tr => tr.t('graph.code.unknown'), yes: tr => tr.t('graph.value.yes'), no: tr => tr.t('graph.value.no'), unknownEntry: false,
  name: 'graph'});

/** Show one S18 value of the schema kind `kind` (an entry of GRAPH_DISPLAY or a kind below it). Total: every value gives
 * `{text, codes}`, and `text(tr)` never is a raw code or JSON text. */
export function graphDisplay(kind, value) { return GRAPH_VIEW.display(kind, value); }

/** The schema kind and the value at `path` below `kind` and `value`; an unreadable parent gives the unreadable value. */
export function graphDisplayAt(kind, value, path) { return GRAPH_VIEW.displayAt(kind, value, path); }

/** The attributes of an element that shows `shown`: `data-value` holds its codes. */
export function graphDisplayAttributes(shown) { return {'data-value': shown.codes.join(' ')}; }

// Import-time checks: each code map equals its catalog namespace (the missing namespace also holds the four template keys), and
// every record field below the roots has a label.
const MAPS = [['graph.status.', GRAPH_STATUS_TEXT], ['graph.headerStatus.', GRAPH_HEADER_STATUS_TEXT],
  ['graph.commandStatus.', GRAPH_COMMAND_STATUS_TEXT], ['graph.reason.', GRAPH_REASON_TEXT], ['graph.kind.', GRAPH_KIND_TEXT],
  ['graph.labelBasis.', GRAPH_LABEL_BASIS_TEXT], ['graph.basis.', GRAPH_BASIS_TEXT], ['graph.predicate.', GRAPH_PREDICATE_TEXT],
  ['graph.direction.', GRAPH_DIRECTION_TEXT], ['graph.attributeState.', GRAPH_ATTRIBUTE_STATE_TEXT],
  ['graph.attributeReason.', GRAPH_ATTRIBUTE_REASON_TEXT], ['graph.missing.', GRAPH_MISSING_TEXT],
  ['graph.limitation.', GRAPH_LIMITATION_TEXT], ['graph.uncertainty.', GRAPH_UNCERTAINTY_TEXT], ['graph.decision.', GRAPH_DECISION_TEXT], ['graph.marketCoverage.', GRAPH_MARKET_COVERAGE_TEXT],
  ['graph.sourceScope.', GRAPH_SOURCE_SCOPE_TEXT], ['graph.producer.', GRAPH_PRODUCER_TEXT], ['graph.withheld.', GRAPH_WITHHELD_TEXT],
  ['graph.precision.', GRAPH_PRECISION_TEXT], ['graph.interpretationState.', GRAPH_INTERPRETATION_STATE_TEXT],
  ['graph.reviewStatus.', GRAPH_REVIEW_STATUS_TEXT], ['graph.interpretationMethod.', GRAPH_INTERPRETATION_METHOD_TEXT],
  ['graph.stance.', GRAPH_STANCE_TEXT], ['graph.specificity.', GRAPH_SPECIFICITY_TEXT], ['graph.sourceField.', GRAPH_SOURCE_FIELD_TEXT],
  ['graph.label.', GRAPH_LABEL_TEXT]];
const TEMPLATES = new Set(['graph.missing.declared', 'graph.missing.field', 'graph.missing.metric', 'graph.missing.otherField']);
export const GRAPH_CODE_MAPS = Object.freeze(Object.fromEntries(MAPS));
for (const [prefix, map] of MAPS) {
  const catalogKeys = Object.keys(catalogs.en).filter(key => key.startsWith(prefix) && !TEMPLATES.has(key)).sort();
  const keys = Object.entries(map).map(([value, text]) => {
    const key = text({t: item => item});
    if (key !== `${prefix}${value}`) throw new Error('invalid_graph_map');
    return key;
  });
  if (catalogKeys.join('\n') !== keys.sort().join('\n')) throw new Error('incomplete_graph_map');
}
(function labelled(kind, root) {
  if (kind.kind === 'list') labelled(kind.item, false);
  if (kind.kind === 'entries') labelled(kind.item, false);
  if (kind.kind === 'exact') kind.shapes.forEach(shape => labelled(shape, false));
  if (kind.kind === 'value' && kind.object) labelled(kind.object, false);
  if (kind.kind !== 'record') return;
  for (const [key, field] of Object.entries(kind.fields)) {
    if (!root && !Object.hasOwn(GRAPH_LABEL_TEXT, key)) throw new Error('unlabelled_graph_field');
    labelled(field, false);
  }
})(Object.freeze({kind: 'record', fields: Object.fromEntries(Object.entries(GRAPH_DISPLAY).map(([key, kind]) => [key, kind]))}), true);
