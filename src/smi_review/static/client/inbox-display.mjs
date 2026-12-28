/** The display schema of the inbox screen N1 (S29 AC16): each leaf of NR1, NR2 and NR3, of the three receipts and of an error reason.
 *
 * `inboxDisplay(kind, value)` is the one total render function over the shared engine `createDisplay` of `catalogs.mjs`. Null gives
 * `inbox.value.none` or the null text of the leaf. The unreadable value and a wrong JSON type give `inbox.value.unreadable`. A code
 * outside its map gives `inbox.code.unknown` with the stored code as escaped text. The result is `{text, codes}`; the screen shows
 * `text(tr)` as a text node and puts the codes in `data-value`.
 *
 * Each code map is `catalogMap('inbox.<name>.')`: its codes are the catalog keys of the namespace, and
 * `tests/test_s29_client_display.py` compares each map with its owner set. A delivery, an attempt and the email part of an item take
 * their reason from the one map `deliveryReason`.
 */
import {DISPLAY_KINDS, catalogMap, createDisplay} from './catalogs.mjs';

const {DATA, COUNT, FLAG, TIME, code, record, list} = DISPLAY_KINDS;
export const LEAF_KINDS = Object.freeze(['code', 'id', 'time', 'count', 'number', 'flag', 'text', 'record', 'list']);
const NAMES = ['ownerKind', 'ownerState', 'outcome', 'attention', 'disposition', 'deliveryKind', 'deliveryState', 'attemptState', 'deliveryReason',
  'channelState', 'channelReason', 'mode', 'language', 'receipt', 'refusal', 'campaignReason', 'support', 'sample', 'countBound', 'ageBasis',
  'direction', 'marketCoverage', 'sourceCoverage', 'uncertainty', 'freshness', 'evidence', 'failurePhase', 'failureCode'];
/** The code maps of N1 by namespace name. */
export const INBOX_MAPS = Object.freeze(Object.fromEntries(NAMES.map(name => [name, catalogMap(`inbox.${name}.`)])));
/** The five numbers of the channel panel. */
export const COUNT_NAMES = Object.freeze(['unread', 'waiting', 'sending', 'failed', 'uncertain']);
/** The labels of the panel. The number `sending` has the text of the delivery state, from the one key of that state (AC16, E211). */
const CHANNEL_TEXT = Object.freeze({...catalogMap('inbox.channel.'), sending: INBOX_MAPS.deliveryState.sending});
/** The field labels: one text for each record key of the schema. The key of an owner state in NR1 is an owner kind. */
export const INBOX_FIELDS = Object.freeze({...catalogMap('inbox.field.'), ...INBOX_MAPS.ownerKind, ...Object.fromEntries(COUNT_NAMES.map(name => [name, CHANNEL_TEXT[name]]))});

const none = tr => tr.t('inbox.value.none'), unreadable = tr => tr.t('inbox.value.unreadable'), notKnown = tr => tr.t('inbox.value.unknown');
const leaf = (kind, name, extra = {}) => Object.freeze({...kind, leaf: name, ...extra});
/** Stored text or an ID: only a string shows; a number is a wrong type. */
const STRING = Object.freeze({kind: 'template', prefix: '', maps: Object.freeze([])});
const ID = leaf(STRING, 'id'), TEXT = leaf(STRING, 'text'), WHEN = leaf(TIME, 'time'), N = leaf(COUNT, 'count'), YES_NO = leaf(FLAG, 'flag');
const NUMBER = leaf(DATA, 'number');
/** A stored count that the task did not record is unknown, not zero. */
const HISTORY_COUNT = leaf(COUNT, 'count', {none: notKnown});
const codes = (name, extra) => leaf(code(INBOX_MAPS[name]), 'code', extra);
/** A code that the owner always writes: a missing one is unreadable. */
const required = name => codes(name, {required: true});
const rec = fields => leaf(record(fields), 'record');
const many = item => leaf(list(item), 'list');

const FACTS = rec({sample: required('sample'), baseline_posts: N, detection_posts: N, count_bound: codes('countBound'), age_basis: codes('ageBasis'),
  baseline_median: NUMBER, detection_median: NUMBER, direction: codes('direction'), baseline_share: NUMBER, detection_share: NUMBER,
  baseline_negative: N, baseline_valid: N, detection_negative: N, detection_valid: N});
const PUBLICATION = rec({publication_id: ID, href: TEXT, available_members: N, unavailable_members: N});
const ITEM = rec({
  event_id: ID, owner_kind: required('ownerKind'), created_at: WHEN, outcome: required('outcome'), subject_id: ID, href: TEXT,
  history: rec({...Object.fromEntries(['requested_inputs', 'collected_observations', 'ingested_observations', 'quarantined_observations',
    'published_members', 'remaining_inputs'].map(key => [key, HISTORY_COUNT])), failure: rec({phase: codes('failurePhase'), code: required('failureCode')})}),
  availability: rec({available_members: N, unavailable_members: N, publications: many(PUBLICATION), publication_count: N, publications_truncated: YES_NO,
    current_support: codes('support'), facts: FACTS}),
  campaign: rec({campaign_id: ID, shortlist_id: ID, offer_open: YES_NO, reason: codes('campaignReason')}),
  attention: rec({state: required('attention'), changed_at: WHEN}),
  email: rec({disposition: required('disposition'), state: codes('deliveryState'), reason: codes('deliveryReason'), delivery_id: ID, attempt_count: N,
    next_attempt_at: WHEN, finished_at: WHEN, simulated: YES_NO}),
});
const ATTEMPT = rec({number: N, state: required('attemptState'), code: codes('deliveryReason'), reply_code: N, simulated: YES_NO, prepared_at: WHEN,
  dispatched_at: WHEN, finished_at: WHEN});
const DELIVERY = rec({delivery_id: ID, kind: required('deliveryKind'), number: N, state: required('deliveryState'), reason: codes('deliveryReason'),
  message_id: TEXT, template_version: TEXT, preference_version: N, requested_by: TEXT, attempt_count: N, next_attempt_at: WHEN, created_at: WHEN,
  finished_at: WHEN, attempts: many(ATTEMPT), attempts_truncated: YES_NO, attempts_purged: YES_NO, can_reissue: YES_NO});
const STATEMENT = rec({decision: required('outcome'), population: N, market_coverage: required('marketCoverage'), source_coverage: required('sourceCoverage'),
  time_window: WHEN, method_versions: rec({owner_kind: required('ownerKind'), template_version: TEXT}), evidence: codes('evidence'),
  uncertainty: required('uncertainty'), freshness: required('freshness'),
  limits: rec({market_coverage_unknown: YES_NO, email_accepted_is_not_received: YES_NO, evidence_in_email: YES_NO})});

/** The schema roots. */
export const INBOX_DISPLAY = Object.freeze({
  page: rec({items: many(ITEM), next_cursor: TEXT,
    owners: rec(Object.fromEntries(Object.keys(INBOX_MAPS.ownerKind).map(kind => [kind, rec({state: required('ownerState')})])))}),
  item: ITEM,
  event: rec({item: ITEM, deliveries: many(DELIVERY), delivery_count: N, deliveries_truncated: YES_NO, result_statement: STATEMENT}),
  channel: rec({state: required('channelState'), reason: codes('channelReason'), mode: codes('mode'), sender: TEXT, recipient: TEXT, link_base: TEXT,
    language: codes('language'), configuration_digest: TEXT, version: N, frontier_at: WHEN, recorded_by: TEXT, recorded_at: WHEN,
    notification_operator: YES_NO, sender_configured: YES_NO, counts: rec(Object.fromEntries(COUNT_NAMES.map(name => [name, N]))),
    attention_needed: many(rec({delivery_id: ID, event_id: ID, state: required('deliveryState'), reason: codes('deliveryReason'), finished_at: WHEN,
      can_reissue: YES_NO})), attention_needed_truncated: YES_NO}),
  receipt: rec({status: required('receipt'), event_id: ID, attention: rec({state: required('attention'), changed_at: WHEN}), version: N,
    state: codes('channelState'), frontier_at: WHEN, delivery_id: ID, original_id: ID, number: N, message_id: TEXT}),
  error: rec({reason: codes('refusal')}),
});

const VIEW = createDisplay({fields: INBOX_FIELDS, none, unreadable, unknown: tr => tr.t('inbox.code.unnamed'), yes: tr => tr.t('inbox.value.yes'),
  no: tr => tr.t('inbox.value.no'), unknownEntry: false, name: 'inbox'});
const WRONG = Object.freeze({text: unreadable, codes: Object.freeze([])});

/** Show one N1 value of the schema kind `kind`. Total: each value gives `{text, codes}`; no value throws or shows JSON text. */
export function inboxDisplay(kind, value) {
  if (kind.leaf === 'number' && typeof value === 'string') return WRONG;
  if (kind.leaf === 'code' && typeof value === 'string' && !kind.maps.some(map => Object.hasOwn(map, value))) {
    return {text: tr => tr.t('inbox.code.unknown', {code: value}), codes: [value]};
  }
  return VIEW.display(kind, value);
}

// Import-time check: each record key of the schema has a label, and each leaf has a kind of LEAF_KINDS.
function checked(kind) {
  if (!LEAF_KINDS.includes(kind.leaf)) throw new Error('invalid_inbox_leaf_kind');
  if (kind.kind === 'list') checked(kind.item);
  if (kind.kind !== 'record') return;
  for (const [key, field] of Object.entries(kind.fields)) {
    if (!Object.hasOwn(INBOX_FIELDS, key)) throw new Error('unlabelled_inbox_field');
    checked(field);
  }
}
for (const root of Object.values(INBOX_DISPLAY)) checked(root);
