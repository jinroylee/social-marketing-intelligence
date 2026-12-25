/** The display schema of the P1 screen (S30 AC15): each leaf of LR1-LR5, of the LC1-LC3 receipts, of the P1 error and of a
 * campaign row of the workspace campaign list.
 *
 * `learningDisplay(kind, value)` and `learningDisplayAt(kind, value, path)` are the one total render function over the shared engine
 * `createDisplay` of `catalogs.mjs`. Null gives `learning.value.none` (or the null text of the leaf), the unreadable value and a wrong
 * JSON type give `learning.value.unreadable`, and a code outside its map gives `learning.code.unknown` (a reason gives
 * `learning.reason.unknown`, E128). The result is `{text, codes}`;
 * the screen shows `text(tr)` as a text node and puts the codes in `data-value`.
 *
 * Each code map is `catalogMap('learning.<name>.')`: its codes are the catalog keys of the namespace, and
 * `tests/test_s30_client_display.py` compares each map with its owner set. `LEARNING_MAPS.reason` equals
 * `smi_review.learning_reads.P1_REASONS` in the same order; `learning.reason.unknown` is the text of a reason that the screen does
 * not know and is not in the map.
 */
import {DISPLAY_KINDS, catalogMap, createDisplay} from './catalogs.mjs';

const {COUNT, FLAG, TIME, code, record, list} = DISPLAY_KINDS;
export const LEAF_KINDS = Object.freeze(['code', 'id', 'time', 'count', 'flag', 'text', 'record', 'list']);
const NAMES = ['reason', 'supportState', 'label', 'quality', 'recordingStatus', 'resultKind', 'translatorKind', 'shortlistStatus',
  'actorKind', 'sourceMode', 'action', 'sourceField', 'originalLanguage', 'planStatus', 'outcomeAccess', 'basis', 'submission', 'receipt'];
const withoutUnknown = (name, map) => (name === 'reason' ? Object.fromEntries(Object.entries(map).filter(([key]) => key !== 'unknown')) : map);
/** The code maps of P1 by namespace name. */
export const LEARNING_MAPS = Object.freeze(Object.fromEntries(NAMES.map(name => [name, Object.freeze(withoutUnknown(name, catalogMap(`learning.${name}.`)))])));
/** The field labels: one `learning.field.<key>` text for each record key of the schema. */
export const LEARNING_FIELDS = catalogMap('learning.field.');

const VALUE_TEXT = Object.freeze({
  none: tr => tr.t('learning.value.none'),
  unreadable: tr => tr.t('learning.value.unreadable'),
  unknown: tr => tr.t('learning.code.unknown'),
  unknownValue: tr => tr.t('learning.value.unknown'),
  yes: tr => tr.t('learning.value.yes'),
  no: tr => tr.t('learning.value.no'),
  notRecorded: tr => tr.t('learning.value.notRecorded'),
  noCampaign: tr => tr.t('learning.value.noCampaign'),
  noOutcomes: tr => tr.t('learning.value.noOutcomes'),
  noReview: tr => tr.t('learning.value.noReview'),
  lastPage: tr => tr.t('learning.value.lastPage'),
});
const text = key => VALUE_TEXT[key];
const leaf = (kind, name, none) => Object.freeze({...kind, leaf: name, ...(none ? {none: text(none)} : {})});
/** Stored text or an ID: only a string shows; a number is a wrong type (C6). `DATA` of `catalogs.mjs` also shows a number. */
const STRING = Object.freeze({kind: 'template', prefix: '', maps: Object.freeze([])});
const ID = leaf(STRING, 'id'), TEXT = leaf(STRING, 'text'), WHEN = leaf(TIME, 'time'), N = leaf(COUNT, 'count'), YES_NO = leaf(FLAG, 'flag');
/** A user-supplied plan value: null shows `learning.value.unknown` (P37); `planFact` also shows `""` so. */
const FACT = leaf(STRING, 'text', 'unknownValue');
const codes = name => leaf(code(LEARNING_MAPS[name]), 'code');
/** The reason leaf (E128): a code outside `LEARNING_MAPS.reason` takes the `unknown` entry of its second map. No other map has an
 * `unknown` entry, so each other code leaf keeps `learning.code.unknown`. */
const REASON_UNKNOWN = Object.freeze({unknown: tr => tr.t('learning.reason.unknown')});
const REASON = leaf(code(LEARNING_MAPS.reason, REASON_UNKNOWN), 'code');
const required = name => Object.freeze({...codes(name), required: true});
const rec = fields => Object.freeze({...record(fields), leaf: 'record'});
const many = item => Object.freeze({...list(item), leaf: 'list'});
const none = (kind, key) => Object.freeze({...kind, none: text(key)});

const PLAN_TEXT_FIELDS = ['objective', 'outcome_definition', 'intended_source', 'source_owner', 'listing', 'currency', 'period', 'baseline',
  'matching_approach', 'attribution_assumptions'];
const DOCUMENT = rec({...Object.fromEntries(PLAN_TEXT_FIELDS.map(name => [name, FACT])), product_ids: many(TEXT), gaps: many(TEXT)});
const TRANSLATOR = rec({kind: required('translatorKind'), actor_id: ID, model_version: none(TEXT, 'notRecorded'),
  method_version: none(TEXT, 'notRecorded')});
const SHORTLIST = rec({shortlist_id: ID, version: N, status: required('shortlistStatus'), brief_id: ID, actor_kind: required('actorKind'),
  method_version: none(TEXT, 'notRecorded'), source_mode: required('sourceMode'), selected_count: N, export_offered: YES_NO, packet_count: N});

/** The schema roots (AC15). */
export const LEARNING_DISPLAY = Object.freeze({
  campaign: rec({campaign_id: ID, brief: rec({brief_id: ID, version: N, objective: TEXT, product_ids: many(TEXT)}), shortlists: many(SHORTLIST),
    shortlist_count: N, shortlists_truncated: YES_NO, plan_head: N, note_head: N, allowed_actions: many(codes('action'))}),
  plan: rec({plan_id: ID, version: N, brief_id: ID, shortlist_id: ID, status: required('planStatus'), outcome_access: required('outcomeAccess'),
    outcomes: none(TEXT, 'noOutcomes'), document: DOCUMENT, recorded_by: TEXT, recorded_at: WHEN}),
  note: rec({note_id: ID, version: N, shortlist_id: ID, basis: required('basis'), support_state: required('supportState'), text: TEXT,
    support_ids: many(ID), recorded_by: TEXT, recorded_at: WHEN}),
  packetSummary: rec({packet_id: ID, result_kind: required('resultKind'), result_id: ID, campaign_id: none(ID, 'noCampaign'),
    exported_by: TEXT, exported_at: WHEN, membership_count: N, record_count: N}),
  packet: rec({
    packet_id: ID, rubric: TEXT, result_kind: required('resultKind'), result_id: ID, exported_by: TEXT, exported_at: WHEN, available: YES_NO,
    recording_status: required('recordingStatus'), membership: many(ID), membership_count: N, membership_truncated: YES_NO,
    denominators: rec({selected: N, submitted: N, countable: N, unavailable: N}),
    quality: rec(Object.fromEntries(['technical', 'translation_assisted', 'japanese_original', 'marketer_usefulness'].map(key => [key, required('quality')]))),
    label_counts: rec({supported: N, unsupported: N, ambiguous: N, not_assessable: N}),
    records: many(rec({record_id: ID, version: N, reviewer: TEXT, reviewed_at: WHEN, method_version: TEXT, reviewed_item_count: N,
      translators: many(TRANSLATOR), recorded_at: WHEN, purged: YES_NO})),
    record_count: N, records_truncated: YES_NO,
    review_items: many(rec({item_id: ID, label: required('label'), translation: TEXT, translator: TRANSLATOR, ambiguity: TEXT,
      material_error: YES_NO, error: TEXT, correction: TEXT})),
    review_item_count: N, review_items_truncated: YES_NO,
    sources: many(rec({observation_id: ID, available: YES_NO, texts: many(rec({support_id: ID, field: required('sourceField'),
      original_text: TEXT, original_language: required('originalLanguage'), source_published_at: none(WHEN, 'notRecorded')}))})),
    source_count: N, sources_truncated: YES_NO, submission: required('submission'), truncated_fields: many(TEXT)}),
  receipt: rec({status: required('receipt'), plan_id: ID, note_id: ID, packet_id: ID, version: N}),
  error: rec({reason: REASON}),
  campaignRow: rec({campaign_id: ID, created_at: WHEN, owner_id: TEXT, brief_version: N, shortlist_version: N, objective: TEXT, brand_id: TEXT,
    target_market: TEXT}),
});

const VIEW = createDisplay({fields: LEARNING_FIELDS, none: text('none'), unreadable: text('unreadable'), unknown: text('unknown'),
  yes: text('yes'), no: text('no'), unknownEntry: true, name: 'learning'});

/** Show one P1 value of the schema kind `kind`. Total: each value gives `{text, codes}`, and no branch shows a raw code, a field name
 * or JSON text. */
export function learningDisplay(kind, value) { return VIEW.display(kind, value); }

/** The schema kind and the value at `path` below `kind` and `value`; an unreadable parent gives the unreadable value. */
export function learningDisplayAt(kind, value, path) { return VIEW.displayAt(kind, value, path); }

/** One of the ten plan facts (P37): null and `""` show `learning.value.unknown`, the marker shows `learning.value.unreadable`. */
export function planFact(value) { return VIEW.display(FACT, value === '' ? null : value); }

/** The text of a P1 reason: its `LEARNING_MAPS.reason` text, else `learning.reason.unknown` (E128). */
export function reasonText(reason) {
  return typeof reason === 'string' && Object.hasOwn(LEARNING_MAPS.reason, reason) ? LEARNING_MAPS.reason[reason] : REASON_UNKNOWN.unknown;
}

// Import-time check: each record key below the roots has a `learning.field.*` label, and each leaf has a kind of LEAF_KINDS.
function checkedRoot(kind) {
  if (!LEAF_KINDS.includes(kind.leaf)) throw new Error('invalid_learning_leaf_kind');
  if (kind.kind === 'list') checkedRoot(kind.item);
  if (kind.kind !== 'record') return;
  for (const [key, field] of Object.entries(kind.fields)) {
    if (!Object.hasOwn(LEARNING_FIELDS, key)) throw new Error('unlabelled_learning_field');
    checkedRoot(field);
  }
}
for (const root of Object.values(LEARNING_DISPLAY)) checkedRoot(root);
