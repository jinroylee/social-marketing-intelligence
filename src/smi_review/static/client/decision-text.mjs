/** Finite code-to-message maps of the campaign decision screens (S12 AC14).
 *
 * Each entry calls the translator with a literal key, so tools/check_client.mjs finds
 * every key in the source. A code outside a map shows the unavailable text.
 * The campaign reason map is in catalogs.mjs (`REASON_TEXT`).
 */
import {UNAVAILABLE} from './freshness.mjs';

const unavailableText = tr => tr.t('decisions.state.unavailable');

/** Return the text function of a code, or the unavailable text for a code outside the map. */
export function codeText(map, code) {
  return typeof code === 'string' && Object.hasOwn(map, code) ? map[code] : unavailableText;
}

export const VIEW_STATE_TEXT = Object.freeze({
  loading: tr => tr.t('decisions.state.loading'),
  stale: tr => tr.t('decisions.state.stale'),
  [UNAVAILABLE]: unavailableText,
  'not-found': tr => tr.t('decisions.state.notFound'),
  empty: tr => tr.t('decisions.state.empty'),
});
/** Receipt, shortlist, interpretation and ranking statuses share one vocabulary of words. */
export const STATUS_TEXT = Object.freeze({
  created: tr => tr.t('decisions.status.created'), revised: tr => tr.t('decisions.status.revised'),
  duplicate: tr => tr.t('decisions.status.duplicate'), prepared: tr => tr.t('decisions.status.prepared'),
  generated: tr => tr.t('decisions.status.generated'), confirmed: tr => tr.t('decisions.status.confirmed'),
  draft: tr => tr.t('decisions.status.draft'), in_progress: tr => tr.t('decisions.status.in_progress'),
  succeeded: tr => tr.t('decisions.status.succeeded'), blocked: tr => tr.t('decisions.status.blocked'),
  invalid: tr => tr.t('decisions.status.invalid'), refused: tr => tr.t('decisions.status.refused'),
  incomplete: tr => tr.t('decisions.status.incomplete'), meter_failure: tr => tr.t('decisions.status.meter_failure'),
  transport_uncertain: tr => tr.t('decisions.status.transport_uncertain'), stale: tr => tr.t('decisions.status.stale'),
});
export const DISPOSITION_TEXT = Object.freeze({
  not_needed: tr => tr.t('decisions.disposition.not_needed'), refused: tr => tr.t('decisions.disposition.refused'),
  submitted: tr => tr.t('decisions.disposition.submitted'), not_recorded: tr => tr.t('decisions.disposition.not_recorded'),
  not_applicable: tr => tr.t('decisions.disposition.not_applicable'),
});
export const METHOD_LABEL_TEXT = Object.freeze({
  automated_deterministic_unranked: tr => tr.t('decisions.methodLabel.automated_deterministic_unranked'),
  automated_model_ranked: tr => tr.t('decisions.methodLabel.automated_model_ranked'),
  human_curated: tr => tr.t('decisions.methodLabel.human_curated'),
  unrecorded: tr => tr.t('decisions.methodLabel.unrecorded'),
});
export const METHOD_TEXT = Object.freeze({
  deterministic: tr => tr.t('decisions.method.deterministic'),
  ranked: tr => tr.t('decisions.method.ranked'),
});
export const OUTCOME_TEXT = Object.freeze({
  usable_update: tr => tr.t('decisions.outcome.usable_update'), partial_update: tr => tr.t('decisions.outcome.partial_update'),
  no_usable_update: tr => tr.t('decisions.outcome.no_usable_update'), failure: tr => tr.t('decisions.outcome.failure'),
});
/** The source mode of a comparison (R19); the workspace catalog keys name the same two modes. */
export const SOURCE_MODE_TEXT = Object.freeze({
  current_knowledge: tr => tr.t('campaigns.modeCurrent'), frozen_dataset: tr => tr.t('campaigns.modeFrozen'),
});
/** The execution state of a discovery task (R14 `disposition.task`) and the outcome while none is recorded. */
export const EXECUTION_TEXT = Object.freeze({
  queued: tr => tr.t('decisions.execution.queued'), running: tr => tr.t('decisions.execution.running'),
  waiting: tr => tr.t('decisions.execution.waiting'), recoverable: tr => tr.t('decisions.execution.recoverable'),
  completed: tr => tr.t('decisions.execution.completed'), pending: tr => tr.t('decisions.execution.pending'),
});
/** The interpretation route state of R9: unavailable, or configured with its execution mode. */
export const ROUTE_TEXT = Object.freeze({
  [UNAVAILABLE]: tr => tr.t('decisions.route.unavailable'), simulated: tr => tr.t('decisions.route.simulated'),
  provider: tr => tr.t('decisions.route.provider'),
});
export const JUDGMENT_TEXT = Object.freeze({
  satisfied: tr => tr.t('decisions.judgment.satisfied'),
  not_satisfied_on_evidence: tr => tr.t('decisions.judgment.not_satisfied_on_evidence'),
  unknown: tr => tr.t('decisions.judgment.unknown'),
});
export const SUPPORT_TEXT = Object.freeze({
  available: tr => tr.t('decisions.support.available'),
  [UNAVAILABLE]: tr => tr.t('decisions.support.unavailable'),
  review_required: tr => tr.t('decisions.support.review_required'),
});
/** The `{state: "unreadable", code}` codes of S12 stored values (row E24). */
export const UNREADABLE_TEXT = Object.freeze({
  shortlist_unreadable: tr => tr.t('decisions.unreadable.shortlist_unreadable'),
  comparison_unreadable: tr => tr.t('decisions.unreadable.comparison_unreadable'),
  candidate_body_unreadable: tr => tr.t('decisions.unreadable.candidate_body_unreadable'),
  campaign_brief_unreadable: tr => tr.t('decisions.unreadable.campaign_brief_unreadable'),
  ranking_assessment_unreadable: tr => tr.t('decisions.unreadable.ranking_assessment_unreadable'),
  campaign_regeneration_unreadable: tr => tr.t('decisions.unreadable.campaign_regeneration_unreadable'),
});
export const EMPTY_REASON_TEXT = Object.freeze({
  required_criteria_not_met: tr => tr.t('decisions.empty.required_criteria_not_met'),
  no_supported_candidates_in_scope: tr => tr.t('decisions.empty.no_supported_candidates_in_scope'),
});
export const COVERAGE_REASON_TEXT = Object.freeze({
  insufficient_quantity: tr => tr.t('decisions.coverage.insufficient_quantity'),
  insufficient_relevance: tr => tr.t('decisions.coverage.insufficient_relevance'),
  insufficient_freshness: tr => tr.t('decisions.coverage.insufficient_freshness'),
});
/** Form fields of the brief bound hints (AC8); the hint names the field. */
export const FIELD_TEXT = Object.freeze({
  catalog_id: tr => tr.t('decisions.field.catalog_id'), brand_id: tr => tr.t('decisions.field.brand_id'),
  product_ids: tr => tr.t('decisions.field.product_ids'), objective: tr => tr.t('decisions.field.objective'),
  target_market: tr => tr.t('decisions.field.target_market'), platforms: tr => tr.t('decisions.field.platforms'),
  criteria: tr => tr.t('decisions.field.criteria'), criterion_id: tr => tr.t('decisions.field.criterion_id'),
  criterion_label: tr => tr.t('decisions.field.criterion_label'), criterion_value: tr => tr.t('decisions.field.criterion_value'),
  criterion_kind: tr => tr.t('decisions.field.criterion_kind'), required: tr => tr.t('decisions.field.required'),
  operator: tr => tr.t('decisions.field.operator'), unknown_handling: tr => tr.t('decisions.field.unknown_handling'),
  known_accounts: tr => tr.t('decisions.field.known_accounts'), platform: tr => tr.t('decisions.field.platform'),
  namespace: tr => tr.t('decisions.field.namespace'), native_id: tr => tr.t('decisions.field.native_id'),
  campaign_dates: tr => tr.t('decisions.field.campaign_dates'), budget: tr => tr.t('decisions.field.budget'),
  currency: tr => tr.t('decisions.field.currency'), audience_detail: tr => tr.t('decisions.field.audience_detail'),
  publication_from: tr => tr.t('decisions.field.publication_from'), publication_to: tr => tr.t('decisions.field.publication_to'),
  original_input: tr => tr.t('decisions.field.original_input'),
});
export const KIND_TEXT = Object.freeze({
  brand_mention: tr => tr.t('decisions.kind.brand_mention'), product_mention: tr => tr.t('decisions.kind.product_mention'),
  topic_mention: tr => tr.t('decisions.kind.topic_mention'), script_evidence: tr => tr.t('decisions.kind.script_evidence'),
  literal_marker: tr => tr.t('decisions.kind.literal_marker'), caption_language: tr => tr.t('decisions.kind.caption_language'),
  audience_geography: tr => tr.t('decisions.kind.audience_geography'), fee: tr => tr.t('decisions.kind.fee'),
  availability: tr => tr.t('decisions.kind.availability'), sales: tr => tr.t('decisions.kind.sales'),
  recent_history: tr => tr.t('decisions.kind.recent_history'), custom: tr => tr.t('decisions.kind.custom'),
});
export const OPTION_TEXT = Object.freeze({
  include: tr => tr.t('decisions.option.include'), exclude: tr => tr.t('decisions.option.exclude'),
  acknowledge: tr => tr.t('decisions.option.acknowledge'), defer: tr => tr.t('decisions.option.defer'),
});
/** R18 catalog choices (S12-P4): product specificity, the caption markers and the truncation note of each list. */
export const SPECIFICITY_TEXT = Object.freeze({
  family: tr => tr.t('decisions.specificity.family'), variant: tr => tr.t('decisions.specificity.variant'),
});
export const MARKER_TEXT = Object.freeze({
  kana: tr => tr.t('decisions.marker.kana'), pr_marker: tr => tr.t('decisions.marker.pr_marker'),
  qoo10_reference: tr => tr.t('decisions.marker.qoo10_reference'),
});
export const CHOICE_TRUNCATED_TEXT = Object.freeze({
  brands: (shown, count) => tr => tr.t('decisions.truncated.brands', {shown, count}),
  products: (shown, count) => tr => tr.t('decisions.truncated.products', {shown, count}),
  topics: (shown, count) => tr => tr.t('decisions.truncated.topics', {shown, count}),
  markers: (shown, count) => tr => tr.t('decisions.truncated.markers', {shown, count}),
});

/** Fixed screen labels. */
export const LABEL = Object.freeze({
  newBrief: tr => tr.t('decisions.newBrief'), editBrief: tr => tr.t('decisions.editBrief'),
  briefForm: tr => tr.t('decisions.briefForm'), addCriterion: tr => tr.t('decisions.addCriterion'),
  removeRow: tr => tr.t('decisions.removeRow'), addAccount: tr => tr.t('decisions.addAccount'),
  listHelp: tr => tr.t('decisions.listHelp'), context: tr => tr.t('decisions.context'), window: tr => tr.t('decisions.window'),
  submitBrief: tr => tr.t('decisions.submitBrief'), reload: tr => tr.t('decisions.reload'),
  campaign: tr => tr.t('decisions.campaign'), taskForm: tr => tr.t('decisions.taskForm'),
  planning: tr => tr.t('decisions.planning'), datasetComparison: tr => tr.t('decisions.datasetComparison'), briefHistory: tr => tr.t('decisions.briefHistory'),
  shortlistHistory: tr => tr.t('decisions.shortlistHistory'), more: tr => tr.t('decisions.more'),
  openBrief: tr => tr.t('decisions.openBrief'), openShortlist: tr => tr.t('decisions.openShortlist'),
  noShortlists: tr => tr.t('decisions.noShortlists'),
  brief: tr => tr.t('decisions.brief'), profile: tr => tr.t('decisions.profile'), legacyProfile: tr => tr.t('decisions.legacyProfile'),
  humanCriteria: tr => tr.t('decisions.humanCriteria'), generatedCriteria: tr => tr.t('decisions.generatedCriteria'),
  interpretations: tr => tr.t('decisions.interpretations'), allInterpretations: tr => tr.t('decisions.allInterpretations'),
  interpret: tr => tr.t('decisions.interpret'), interpretation: tr => tr.t('decisions.interpretation'),
  useInterpretation: tr => tr.t('decisions.useInterpretation'), useHuman: tr => tr.t('decisions.useHuman'),
  chosenHuman: tr => tr.t('decisions.chosenHuman'), notSelectable: tr => tr.t('decisions.notSelectable'),
  recommend: tr => tr.t('decisions.recommend'), chooseMethod: tr => tr.t('decisions.chooseMethod'),
  methodRequired: tr => tr.t('decisions.methodRequired'), prepareComparison: tr => tr.t('decisions.prepareComparison'),
  comparison: tr => tr.t('decisions.comparison'), criteria: tr => tr.t('decisions.criteria'),
  previous: tr => tr.t('decisions.previous'), next: tr => tr.t('decisions.next'),
  inspectEvidence: tr => tr.t('decisions.inspect'), unknowns: tr => tr.t('decisions.unknowns'), observations: tr => tr.t('decisions.observations'),
  limits: tr => tr.t('decisions.limits'), recommendFromBrief: tr => tr.t('decisions.recommendFromBrief'),
  curation: tr => tr.t('decisions.curation'), curationHelp: tr => tr.t('decisions.curationHelp'),
  select: tr => tr.t('decisions.select'), emptySelection: tr => tr.t('decisions.emptySelection'),
  moveUp: tr => tr.t('decisions.moveUp'), moveDown: tr => tr.t('decisions.moveDown'), reason: tr => tr.t('decisions.reason'),
  support: tr => tr.t('decisions.support'), noSupport: tr => tr.t('decisions.noSupport'),
  acknowledged: tr => tr.t('decisions.acknowledged'), confirm: tr => tr.t('decisions.confirm'),
  confirmRequired: tr => tr.t('decisions.confirmRequired'), saveCuration: tr => tr.t('decisions.saveCuration'),
  shortlist: tr => tr.t('decisions.shortlist'), producer: tr => tr.t('decisions.producer'), order: tr => tr.t('decisions.order'),
  gaps: tr => tr.t('decisions.gaps'), rationale: tr => tr.t('decisions.rationale'),
  evidence: tr => tr.t('decisions.evidence'), reviewRequired: tr => tr.t('decisions.reviewRequired'),
  coverage: tr => tr.t('decisions.coverage'), coverageUnavailable: tr => tr.t('decisions.coverageUnavailable'),
  sufficient: tr => tr.t('decisions.sufficient'), insufficient: tr => tr.t('decisions.insufficient'),
  ranking: tr => tr.t('decisions.ranking'), disposition: tr => tr.t('decisions.disposition'),
  task: tr => tr.t('decisions.task'), retryAdmission: tr => tr.t('decisions.retryAdmission'),
  source: tr => tr.t('decisions.source'), successors: tr => tr.t('decisions.successors'), curate: tr => tr.t('decisions.curate'),
  openComparison: tr => tr.t('decisions.openComparison'), offer: tr => tr.t('decisions.offer'),
  savedMethod: tr => tr.t('decisions.savedMethod'),
  actions: tr => tr.t('decisions.actions'), accept: tr => tr.t('decisions.accept'), successor: tr => tr.t('decisions.successor'),
  uncertain: tr => tr.t('decisions.uncertain'), retrySame: tr => tr.t('decisions.retrySame'),
  requestId: tr => tr.t('decisions.requestId'), saved: tr => tr.t('decisions.saved'),
  shortened: tr => tr.t('decisions.shortened'), required: tr => tr.t('decisions.required'),
  preference: tr => tr.t('decisions.preference'), unknownDate: tr => tr.t('decisions.unknownDate'),
  setupTitle: tr => tr.t('campaigns.inputsRequired'), setupHelp: tr => tr.t('campaigns.inputsHelp'),
  comparisonHistory: tr => tr.t('decisions.comparisonHistory'), rankingHistory: tr => tr.t('decisions.rankingHistory'),
  noComparisons: tr => tr.t('decisions.noComparisons'), noRankings: tr => tr.t('decisions.noRankings'),
  cost: tr => tr.t('decisions.cost'), savedResult: tr => tr.t('decisions.savedResult'),
  configuration: tr => tr.t('decisions.configuration'),
  typedChoice: tr => tr.t('decisions.option.typed'), brandChoice: tr => tr.t('decisions.field.brand_choice'),
  productChoices: tr => tr.t('decisions.productChoices'),
  startProduct: tr => tr.t('decisions.start.product'), startBrand: tr => tr.t('decisions.start.brand'),
});
