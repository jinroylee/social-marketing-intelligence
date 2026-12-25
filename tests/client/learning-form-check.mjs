/** Bounded check of the S30 learning form reducer (contract AC17): each order of the events up to a depth, against a model world.
 *
 * `checkLearning(module, {depth, limit, most, firstOnly})` explores breadth first and returns
 * `{states, transitions, depth, exhausted, seconds, violations, paths, seen, rules}`. `violations` maps a broken rule to the number of
 * transitions that broke it, `paths` maps it to a shortest list of events, `seen` lists the alphabet labels that occurred, and `rules`
 * lists the oracle rules that a transition or a check exercised (each rule R1-R12 and each `learningEvent` row `LE:<row>`).
 *
 * World: one campaign with the brief `b1` and the shortlists `s1` (with one packet) and `s2` (no packet), both offered for export.
 * LR1 shows the two newest shortlists. `briefRevised` makes the brief `b2` and a new shortlist `s3` of `b2` that is not offered for
 * export, so `s1` leaves LR1. `supportWithdrawn` withdraws the support of `s1`. The second tab (`otherTabSaves`) saves a plan or a
 * note at the owner head, with a text equal to or different from the text of this tab. The tab under test is the reducer, with the
 * forms `plan`, `note`, `export:s1` and `export:s2`. The owner applies each command by the LC1-LC3 check order, or the command is lost
 * before the owner, or its answer is lost (both give `uncertain`). A command can also get a 400 (`refused(400)`) or a 404
 * (`refused(definite)`), and a note command a 409 `planning_reference_mismatch` (`conflict(version)`). A late answer
 * (`lateAnswer`) names a request that is not in flight. An LR1 read shows the owner at its delivery; a read below the newest
 * applied read arrives late with the owner at its start (`lr1(older)`). A focus or timer read starts and arrives at once
 * (`lr1(newer)`). `localeChanged` switches the locale of the shown default gaps (KO and EN).
 *
 * The oracle (`oracle`) computes each fact F1-F8 and each effect from the events and the rule text of AC16. It never reads the
 * reducer state. After each transition the facts and the effects must be equal; an event that the oracle does not change must give
 * the same state object and no effect (E111). In each reached state `offers` must equal the AC18 table for each form, each control
 * that is not offered must change nothing, `localeChanged`, `withhold`, `navigate` and `back` must change nothing (R8, R9, S30-G43),
 * a form with a fact must offer a control or have its command in the network (no stuck form), and a command in flight must have its
 * request in the network. `learningEvent` must give the AC16 table event for each world answer and for each row of `LEARNING_ROWS`.
 */
import {createHash} from 'node:crypto';
import {pathToFileURL} from 'node:url';
import {NETWORK_ERROR, errorEnvelope, receiptEnvelope} from './learning-form-fixtures.mjs';

export const ALPHABET = Object.freeze(['lr1(newer)', 'lr1(older)', 'lr1Failed', 'edit(plan)', 'edit(note)', 'discard(plan)', 'discard(note)',
  'discard(export)', 'submit(plan)', 'submit(note)', 'submit(export)', 'confirmExport', 'resend(plan)', 'resend(note)', 'resend(export)',
  'receipt', 'duplicate', 'refused(400)', 'refused(definite)', 'conflict(version)', 'conflict(support)', 'uncertain', 'lateAnswer',
  'otherTabSaves', 'briefRevised', 'supportWithdrawn', 'withhold', 'localeChanged', 'navigate', 'back']);

/** The event budget of the deep profile (depth 12): a sequence holds each of these events at most this number of times. An event with 0
 * occurs in the default profile only. The deep profile follows the long orders of two forms: two plan sends with an edit since the
 * send (R7), a resend with its duplicate (R2), two receipts with a late LR1 read (R5) and a brief change (R11). */
export const DEEP = Object.freeze({'lr1(newer)': 2, 'lr1(older)': 1, lr1Failed: 0, 'edit(plan)': 2, 'edit(note)': 1, 'discard(plan)': 1,
  'discard(note)': 0, 'discard(export)': 0, 'submit(plan)': 2, 'submit(note)': 1, 'submit(export)': 1, confirmExport: 0, 'resend(plan)': 1,
  'resend(note)': 0, 'resend(export)': 0, receipt: 2, duplicate: 1, 'refused(400)': 1, 'refused(definite)': 0, 'conflict(version)': 1,
  'conflict(support)': 0, uncertain: 1, lateAnswer: 0, otherTabSaves: 1, briefRevised: 1, supportWithdrawn: 0, withhold: 0, localeChanged: 0,
  navigate: 0, back: 0});

const FORMS = ['plan', 'note', 'export:s1', 'export:s2', 'export:s3'];
const CONTROL_NAMES = ['edit', 'submit', 'resend', 'discard', 'confirmExport'];
const PASSIVE = {localeChanged: 'R8', withhold: 'R9', navigate: 'S30-G43', back: 'S30-G43'};
const DEFAULT_GAPS = {ko: ['접근 경로를 확인한다', '기준 기간을 정한다'], en: ['Confirm the access path', 'Set the baseline period']};
const OPTIONAL = ['intended_source', 'source_owner', 'listing', 'currency', 'period', 'baseline', 'matching_approach', 'attribution_assumptions'];
const PLAN_BASE = Object.freeze({objective: '', outcome_definition: 'Refill orders per week',
  ...Object.fromEntries(OPTIONAL.map(key => [key, ''])), products: '', gaps: null, shortlist_id: 's1'});
const NOTE_BASE = Object.freeze({shortlist_id: 's1', text: ''});
/** The edits of each form: `[field, value]`. The gap edit leaves the objective blank, so that draft offers no submit. */
const EDITS = {plan: [['objective', 'Grow refill sales'], ['gaps', 'Check the shop listing']], note: [['text', 'Refill buyers asked for a case']]};
const SHORTLIST_BRIEF = {s1: 'b1', s2: 'b1', s3: 'b2'};
const E3_REASONS = ['decision_note_support_unavailable', 'planning_reference_mismatch', 'shortlist_not_found'];

// The model owner.

const shown = world => (world.revised ? ['s3', 's2'] : ['s2', 's1']);

/** The LR1 `data` of the owner. */
function ownerRead(world) {
  const rows = shown(world).map(id => ({shortlist_id: id, version: id === 's3' ? 3 : id === 's2' ? 2 : 1,
    status: id === 's3' ? 'draft' : 'generated', brief_id: SHORTLIST_BRIEF[id], actor_kind: 'human', method_version: 'current-kb-v1',
    source_mode: 'current_knowledge', selected_count: id === 's3' ? 0 : 3, export_offered: id !== 's3', packet_count: world.packets[id] ?? 0}));
  return {campaign_id: 'c1', brief: {brief_id: world.brief, version: world.revised ? 2 : 1, objective: 'Grow refill sales', product_ids: []},
    shortlists: rows, shortlist_count: world.revised ? 3 : 2, shortlists_truncated: false, plan_head: world.plan_head,
    note_head: world.note_head, allowed_actions: ['save_plan', 'add_note', 'export_packet']};
}

const conflict = (reason, label) => ({label, row: '409', envelope: errorEnvelope({code: 'conflict', reason})});
const receipt = (body, label) => ({label, row: 'receipt', envelope: receiptEnvelope(body)});

/** One command at the owner, by the LC1-LC3 check order. Returns `[world, answer]`. */
function ownerApply(world, form, body) {
  const done = world.done[body.request_id];
  if (done !== undefined) return [world, receipt({...done, status: 'duplicate'}, 'duplicate')];
  const save = (changes, saved) => [{...world, ...changes, done: {...world.done, [body.request_id]: saved}}, receipt(saved, 'receipt')];
  if (form === 'plan') {
    const {brief_id, shortlist_id} = body.payload;
    if (SHORTLIST_BRIEF[shortlist_id] !== brief_id) return [world, conflict('planning_reference_mismatch', 'conflict(version)')];
    if (body.expected_head !== world.plan_head) return [world, conflict('measurement_plan_version_conflict', 'conflict(version)')];
    if (brief_id !== world.brief) return [world, conflict('brief_version_conflict', 'conflict(version)')];
    const version = world.plan_head + 1;
    return save({plan_head: version}, {status: 'proposed', plan_id: `p${version}`, version});
  }
  if (form === 'note') {
    if (body.expected_head !== world.note_head) return [world, conflict('decision_note_version_conflict', 'conflict(version)')];
    if (world.withdrawn && body.payload.shortlist_id === 's1') return [world, conflict('decision_note_support_unavailable', 'conflict(support)')];
    const version = world.note_head + 1;
    return save({note_head: version}, {status: 'recorded', note_id: `n${version}`, version});
  }
  const id = body.payload.result_id;
  if (world.withdrawn && id === 's1') return [world, conflict('review_support_unavailable', 'conflict(support)')];
  const count = world.packets[id] + 1;
  return save({packets: {...world.packets, [id]: count}}, {status: 'exported', packet_id: `k${id}${count}`});
}

const REFUSED_400 = {label: 'refused(400)', row: '400', envelope: errorEnvelope({code: 'invalid_request', reason: 'invalid_learning_payload'})};
const REFUSED_404 = {label: 'refused(definite)', row: 'definite', envelope: errorEnvelope({code: 'not_found', reason: 'shortlist_not_found'})};
/** LC2 also refuses a note whose shortlist belongs to another campaign; the world has one campaign, so this answer comes with no cause. */
const NOTE_MISMATCH = conflict('planning_reference_mismatch', 'conflict(version)');
const LOST = {label: 'uncertain', row: 'uncertain', envelope: NETWORK_ERROR};

/** One envelope for each row of the AC16 `learningEvent` table and each answer of E192: `[row, envelope]`. */
export const LEARNING_ROWS = Object.freeze([
  ['receipt', receiptEnvelope({status: 'proposed', plan_id: 'p1', version: 1})],
  ['receipt', receiptEnvelope({status: 'recorded', note_id: 'n1', version: 1})],
  ['receipt', receiptEnvelope({status: 'exported', packet_id: 'k1'})],
  ['receipt', receiptEnvelope({status: 'duplicate', plan_id: 'p1', version: 1})],
  ...['planning_request_conflict', 'learning_request_conflict', 'review_request_conflict', 'measurement_plan_version_conflict',
    'decision_note_version_conflict', 'brief_version_conflict', 'planning_reference_mismatch', 'decision_note_support_unavailable',
    'review_support_unavailable', 'review_requires_current_kb_recommendation', 'review_result_support_unavailable_or_empty',
    'learning_state_unreadable', 'operational_review_packet_limit'].map(reason => ['409', errorEnvelope({code: 'conflict', reason})]),
  ...['measurement_product_scope_invalid', 'measurement_plan_requires_gaps', 'invalid_measurement_plan', 'invalid_decision_note',
    'invalid_decision_note_support', 'invalid_learning_payload', 'invalid_learning_cursor', null]
    .map(reason => ['400', errorEnvelope({code: 'invalid_request', reason})]),
  ['definite', errorEnvelope({code: 'csrf_required'})],
  ['definite', errorEnvelope({code: 'invalid_request'})],  // 413 and 415 of the router: code invalid_request, reason null
  ...['campaign_not_found', 'shortlist_not_found', 'campaign_brief_not_found', 'synthetic_evidence_excluded']
    .map(reason => ['definite', errorEnvelope({code: 'not_found', reason, retry_kind: 'same-read', next_action: 'retry-read'})]),
  ['definite', errorEnvelope({code: 'configuration_required', reason: 'human_action_required', retry_kind: 'configuration-required', next_action: 'configure'})],
  ['uncertain', NETWORK_ERROR],
  ['uncertain', errorEnvelope({code: 'unavailable', retry_kind: 'unknown-external-response', next_action: 'inspect'})],
  ['uncertain', errorEnvelope({code: 'response_too_large', retry_kind: 'unknown-external-response', next_action: 'inspect'})],
  ['uncertain', errorEnvelope({code: 'configuration_required', reason: null, retry_kind: 'configuration-required', next_action: 'configure'})],
  ['uncertain', receiptEnvelope({status: 'saved'})],
]);

/** The event of one answer by the AC16 table, from the row that the world knows (the HTTP status class), not from `learningEvent`. */
function tableEvent(row, envelope) {
  if (row === 'receipt') return {type: 'receipt', status: envelope.receipt.status, receipt: envelope.receipt};
  if (row === '409') return {type: 'conflict', reason: envelope.error.reason, code: envelope.error.code};
  if (row === '400' || row === 'definite') return {type: 'refused', reason: envelope.error.reason ?? null, code: envelope.error.code};
  return {type: 'uncertain'};
}

// The oracle: the facts F1-F8 by the text of AC16.

const PLAIN0 = Object.freeze({F1: null, chosen: null, F2: null, F3: null, F4: null, F5: false, F6: null, F7: null});
const EXPORT0 = Object.freeze({F2: null, F3: null, F4: null, F8: false});
const FACTS0 = Object.freeze({numbers: 0, last: 0, ctx: null, plan: PLAIN0, note: PLAIN0, exports: {}});

/** The context of one LR1 read, from the world. */
function contextOf(world) {
  return {brief_id: world.brief, shortlists: shown(world).map(id => ({shortlist_id: id, brief_id: SHORTLIST_BRIEF[id], export_offered: id !== 's3',
    packet_count: world.packets[id] ?? 0})), plan_head: world.plan_head, note_head: world.note_head,
  allowed_actions: ['save_plan', 'add_note', 'export_packet']};
}

const kindOf = form => (form === 'plan' || form === 'note' ? form : 'export');
const factsOf = (o, form) => (kindOf(form) === 'export' ? o.exports[form] ?? EXPORT0 : o[form]);
const exportRowOf = (ctx, form) => ctx.shortlists.find(row => `export:${row.shortlist_id}` === form && row.export_offered);

/** The AC18 valid-draft rule for the values of this world (the unit tests E157, E158, E174 and E175 cover each bound). */
function validDraft(o, kind) {
  const f = o[kind];
  if (f.F1 === null || f.F7 === null || typeof f.F1.shortlist_id !== 'string') return false;
  if (kind === 'note') return f.F1.text.trim() !== '';
  return f.F1.objective !== '' && f.F1.outcome_definition !== '' && f.F1.gaps !== '';
}

/** The AC18 control table of one form, from the facts only. */
function tableOffers(o, form) {
  if (o.ctx === null) return [];
  const kind = kindOf(form), f = factsOf(o, form);
  if (kind === 'export') {
    if (f.F2 !== null) return [];
    if (f.F3 !== null) return ['resend', 'discard'];
    const row = exportRowOf(o.ctx, form);
    if (row === undefined) return [];
    const confirm = row.packet_count > 0;
    return [...(!confirm || f.F8 ? ['submit'] : []), ...(confirm && !f.F8 ? ['confirmExport'] : []), ...(f.F8 ? ['discard'] : [])];
  }
  if (f.F2 !== null) return ['edit'];
  if (f.F3 !== null) return ['edit', 'resend', 'discard'];
  if (f.F1 === null && !o.ctx.allowed_actions.includes(kind === 'plan' ? 'save_plan' : 'add_note')) return [];
  return ['edit', ...(validDraft(o, kind) ? ['submit'] : []), ...(f.F1 !== null ? ['discard'] : [])];
}

/** The body of a new command by the LC1-LC3 key sets: trimmed plan texts, null for a blank optional field, the shown default gaps. */
function bodyOf(o, form, requestId, defaultGaps) {
  const kind = kindOf(form), f = factsOf(o, form);
  if (kind === 'export') return {request_id: requestId, payload: {result_kind: 'recommendation', result_id: form.slice(7)}};
  if (kind === 'note') return {request_id: requestId, expected_head: f.F7, payload: {shortlist_id: f.F1.shortlist_id, text: f.F1.text, support_ids: []}};
  const d = f.F1;
  const plan = {objective: d.objective, outcome_definition: d.outcome_definition, product_ids: [], gaps: d.gaps === null ? defaultGaps : [d.gaps],
    ...Object.fromEntries(OPTIONAL.map(key => [key, d[key] === '' ? null : d[key]]))};
  return {request_id: requestId, expected_head: f.F7, payload: {brief_id: d.brief_id, shortlist_id: d.shortlist_id, plan}};
}

function setForm(o, form, value) {
  if (kindOf(form) !== 'export') return {...o, [form]: value};
  const exports = {...o.exports};
  if (value.F2 === null && value.F3 === null && value.F4 === null && !value.F8) delete exports[form];
  else exports[form] = value;
  return {...o, exports};
}

/** One transition of the facts. Returns `{facts, effects, rule}`; `rule` names the AC16 rule that the event exercises. */
function oracle(o, event) {
  const same = rule => ({facts: o, effects: [], rule});
  const {type, form} = event;
  if (type === 'readStarted') return {facts: {...o, numbers: o.numbers + 1}, effects: [], rule: 'read number'};
  if (type === 'readFailed') return same('lr1Failed');
  if (type in PASSIVE) return same(PASSIVE[type]);
  if (type === 'loaded') {
    if (event.seq <= o.last || event.seq > o.numbers) return same('older read');
    const floor = Math.max(o.plan.F6?.read ?? 0, o.note.F6?.read ?? 0);
    if (event.seq < floor) return same('R5');
    const ctx = contextOf(event.world);
    let facts = {...o, last: event.seq, ctx};
    for (const kind of ['plan', 'note']) {
      const f = o[kind], current = kind === 'plan' ? ctx.plan_head : ctx.note_head;
      facts = {...facts, [kind]: {...f, F4: null, F6: null, F7: f.F1 === null ? current : f.F7}};  // e12, e17, F7
    }
    let rule = o.plan.F1 !== null && o.plan.F1.brief_id !== ctx.brief_id ? 'R11' : 'F7';
    for (const [key, f] of Object.entries(o.exports)) {
      if (f.F2 === null && f.F3 === null && exportRowOf(ctx, key) === undefined) { facts = setForm(facts, key, EXPORT0); rule = 'R11'; continue; }
      facts = setForm(facts, key, {...f, F4: null});  // e12
    }
    return {facts, effects: [], rule};
  }
  const f = factsOf(o, form), kind = kindOf(form);
  const offered = tableOffers(o, form);
  if (CONTROL_NAMES.includes(type)) {
    if (!offered.includes(type)) return same(type === 'submit' ? (f.F2 !== null ? 'R1' : f.F3 !== null ? 'R2' : kind === 'export' ? 'R12' : 'AC18') : 'AC18');
    if (type === 'edit') {
      const base = event.base;
      const start = kind === 'note' ? {shortlist_id: f.chosen ?? base.shortlist_id, text: base.text}
        : {brief_id: o.ctx.brief_id, shortlist_id: base.shortlist_id, objective: base.objective, outcome_definition: base.outcome_definition,
          ...Object.fromEntries(OPTIONAL.map(key => [key, base[key]])), products: base.products, gaps: base.gaps};
      const F1 = {...(f.F1 ?? start), [event.field]: event.value};
      return {facts: setForm(o, form, {...f, F1, chosen: null, F4: null, F5: f.F5 || f.F2 !== null || f.F3 !== null}), effects: [], rule: 'F1'};  // e10
    }
    if (type === 'submit') {
      const body = bodyOf(o, form, event.requestId, event.defaultGaps);
      const next = kind === 'export' ? {...f, F2: {request_id: event.requestId, body}, F4: null, F8: false}  // e11, e18
        : {...f, F2: {request_id: event.requestId, body}, F4: null, F5: false};  // e11, e15
      return {facts: setForm(o, form, next), effects: [{kind: 'command', form, requestId: event.requestId, body}],
        rule: kind === 'export' && exportRowOf(o.ctx, form).packet_count > 0 ? 'R12' : kind === 'plan' && f.F1.gaps === null ? 'S30-G33' : 'R2'};
    }
    if (type === 'resend') {
      return {facts: setForm(o, form, {...f, F2: {...f.F3}}), effects: [{kind: 'command', form, requestId: f.F3.request_id, body: f.F3.body}], rule: 'R2'};
    }
    if (type === 'discard') return {facts: setForm(o, form, kind === 'export' ? EXPORT0 : {...f, F1: null, chosen: null, F3: null, F4: null, F5: false}), effects: [], rule: 'discard'};
    return {facts: setForm(o, form, {...f, F8: true}), effects: [], rule: 'R12'};
  }
  // An answer: it applies only to the request in flight of its own form (R6).
  if (f.F2 === null || f.F2.request_id !== event.requestId) return same('R6');
  if (type === 'receipt') {
    const seq = o.numbers + 1;
    const list = kind === 'export' ? {kind: 'read', read: 'LR4', campaign: 'c1'} : {kind: 'read', read: kind === 'plan' ? 'LR2' : 'LR3'};
    const effects = [{kind: 'read', read: 'LR1', seq}, list];
    if (kind === 'export') return {facts: setForm({...o, numbers: seq}, form, {...f, F2: null, F3: null, F8: false}), effects, rule: 'R4'};  // e4, e8, e20
    const F6 = {head: Number.isSafeInteger(event.receipt.version) ? event.receipt.version : null, read: seq};
    const next = f.F5 ? {...f, F2: null, F3: null, F5: false, F6} : {...f, F1: null, chosen: null, F2: null, F3: null, F6};  // R7, e14 / e1
    return {facts: setForm({...o, numbers: seq}, form, next), effects, rule: f.F5 ? 'R7' : 'R4'};
  }
  if (type === 'refused' || type === 'conflict') {
    const next = {...f, F2: null, F3: null, F4: {reason: event.reason ?? null, code: event.code ?? null}};  // R3, e5, e6, e8
    if (kind === 'note' && E3_REASONS.includes(event.reason) && f.F1 !== null) return {facts: setForm(o, form, {...next, F1: null, chosen: f.F1.shortlist_id}), effects: [], rule: 'e3'};
    return {facts: setForm(o, form, next), effects: [], rule: event.reason === 'measurement_plan_version_conflict' || event.reason === 'decision_note_version_conflict' ? 'R10' : 'R3'};
  }
  return {facts: setForm(o, form, {...f, F2: null, F3: f.F2}), effects: [], rule: 'F3'};  // e7
}

/** The reducer state seen as the facts, for the comparison. */
function asFacts(st) {
  const plain = f => ({F1: f.draft, chosen: f.chosen_shortlist, F2: f.in_flight, F3: f.uncertain, F4: f.refusal, F5: f.edited_since_send,
    F6: f.receipt_floor, F7: f.base_head});
  const exports = {};
  for (const key of Object.keys(st.forms).sort()) {
    if (key === 'plan' || key === 'note') continue;
    const f = st.forms[key];
    exports[key] = {F2: f.in_flight, F3: f.uncertain, F4: f.refusal, F8: f.confirmed};
  }
  return {numbers: st.next_seq, last: st.last_read, ctx: st.context, plan: plain(st.forms.plan), note: plain(st.forms.note), exports};
}

/** JSON text with sorted object keys: two values are the same when their texts are equal. */
function canon(value) {
  return JSON.stringify(value, (key, item) => (item !== null && typeof item === 'object' && !Array.isArray(item)
    ? Object.fromEntries(Object.keys(item).sort().map(name => [name, item[name]])) : item));
}

/** Each fact names the rules and the end events that own it. A difference is reported as a break of these. */
const FACT_RULES = {numbers: 'R4 (read numbers)', last: 'R5 (applied read)', ctx: 'R5, R11 (applied read)',
  F1: 'R3, R7, R11, e1-e3 (F1)', chosen: 'e3 (shortlist choice)', F2: 'R1, R2, e4-e7 (F2)', F3: 'R2, e8, e9 (F3)', F4: 'R3, e10-e13 (F4)',
  F5: 'R7, e14-e16 (F5)', F6: 'R4, R5, e17 (F6)', F7: 'R10, F7 (base head)', F8: 'R12, e18-e20 (F8)', exports: 'R6, R11 (export forms)'};

function difference(got, want) {
  for (const key of ['numbers', 'last', 'ctx']) if (canon(got[key]) !== canon(want[key])) return `${FACT_RULES[key]} (${key})`;
  for (const form of ['plan', 'note']) {
    for (const key of Object.keys(PLAIN0)) if (canon(got[form][key]) !== canon(want[form][key])) return `${FACT_RULES[key]} of ${form}`;
  }
  const keys = [...new Set([...Object.keys(got.exports), ...Object.keys(want.exports)])].sort();
  for (const form of keys) {
    const a = got.exports[form] ?? null, b = want.exports[form] ?? null;
    if (a === null || b === null) return `${FACT_RULES.exports} of ${form}`;
    for (const key of Object.keys(EXPORT0)) if (canon(a[key]) !== canon(b[key])) return `${FACT_RULES[key]} of ${form}`;
  }
  return null;
}

export function checkLearning(module, {depth = 8, limit = 2_000_000, most = {}, firstOnly = false} = {}) {
  const {reduceLearning, initialLearning, offers, learningEvent} = module;
  const started = process.hrtime.bigint();
  const violations = {}, paths = {}, seen = new Set(), rules = new Set();
  let transitions = 0;

  /** Dispatch one event to the reducer and the oracle; `name` is its alphabet label. A break is written to `w.broken`. */
  function dispatch(w, event, name, expectedEvent = event) {
    seen.add(name);
    const before = w.st, known = w.facts;
    const {state, effects} = reduceLearning(before, event);
    const expected = oracle(w.facts, expectedEvent);
    rules.add(expected.rule);
    w.st = Object.freeze(state);
    w.facts = expected.facts;
    if (w.broken !== null) return;
    const fact = difference(asFacts(state), expected.facts);
    if (fact !== null) { w.broken = `${expected.rule}: ${fact} differs after ${name}`; return; }
    if (canon(effects) !== canon(expected.effects)) { w.broken = `${expected.rule}: the effects differ after ${name}`; return; }
    if (expected.facts === known && (state !== before || effects.length > 0)) { w.broken = `${expected.rule}: ${name} changed the state`; return; }
    for (const effect of effects) {
      if (effect.kind === 'command') w.net = [...w.net, {kind: 'command', form: effect.form, requestId: effect.requestId, body: effect.body}];
      if (effect.kind === 'read' && effect.read === 'LR1') w.net = [...w.net, {kind: 'read', seq: effect.seq, from: w.world}];
    }
  }

  /** Deliver one owner answer of a command: `learningEvent` must give the table event of its row (a positive oracle per row). */
  function answer(w, item, reply, name) {
    rules.add(`LE:${reply.row}`);
    const want = tableEvent(reply.row, reply.envelope), got = learningEvent(reply.envelope);
    if (w.broken === null && canon(got) !== canon(want)) w.broken = `learningEvent: row ${reply.row} gives ${got.type}`;
    w.past = {form: item.form, requestId: item.requestId};
    dispatch(w, {...got, form: item.form, requestId: item.requestId}, name, {...want, form: item.form, requestId: item.requestId});
  }

  /** The checks of one reached state. */
  function inspect(w) {
    for (const form of FORMS) {
      const want = tableOffers(w.facts, form), got = offers(w.st, form);
      for (const name of CONTROL_NAMES) {
        if (got[name] !== want.includes(name)) return `AC18: ${name} of ${form} is ${got[name] ? '' : 'not '}offered`;
        if (got[name]) continue;
        const probe = reduceLearning(w.st, {type: name, form, field: 'objective', value: 'probe', base: PLAN_BASE, requestId: 'probe',
          defaultGaps: DEFAULT_GAPS.en});
        if (name === 'submit') rules.add(factsOf(w.facts, form).F2 !== null ? 'R1' : 'AC18');
        if (probe.state !== w.st || probe.effects.length > 0) return `E111: ${name} of ${form} is not offered and changed the state`;
      }
      const f = factsOf(w.facts, form);
      const held = f.F1 != null || f.chosen != null || f.F3 !== null || f.F4 !== null || f.F8 === true;
      // Exemption (R11): an export form whose shortlist left LR1 shows no control; the next applied read removes its F4 and F8.
      if (held && f.F2 === null && want.length === 0 && !(kindOf(form) === 'export' && exportRowOf(w.facts.ctx, form) === undefined)) {
        return `no stuck form: ${form} holds a fact and offers no control`;
      }
      if (f.F2 !== null && !w.net.some(item => item.kind === 'command' && item.requestId === f.F2.request_id)) return `R1: ${form} has no request in flight`;
    }
    for (const [type, rule] of Object.entries(PASSIVE)) {
      const result = reduceLearning(w.st, {type});
      if (result.state !== w.st || result.effects.length > 0) return `${rule}: ${type} changed the state`;
    }
    return null;
  }

  function moves(w) {
    const out = [];
    const add = (name, make) => out.push([name, make]);
    const o = w.facts;
    for (const form of FORMS) {
      const kind = kindOf(form), offered = tableOffers(o, form);
      const label = name => (name === 'confirmExport' ? name : `${name}(${kind})`);
      if (offered.includes('edit')) {
        for (const [field, value] of EDITS[kind]) {
          add(label('edit'), next => dispatch(next, {type: 'edit', form, field, value, base: kind === 'plan' ? PLAN_BASE : NOTE_BASE}, label('edit')));
        }
      }
      if (offered.includes('submit')) {
        add(label('submit'), next => {
          next.ids += 1;
          dispatch(next, {type: 'submit', form, requestId: `r${next.ids}`, defaultGaps: DEFAULT_GAPS[next.world.locale]}, label('submit'));
        });
      }
      for (const name of ['resend', 'discard', 'confirmExport']) {
        if (offered.includes(name)) add(label(name), next => dispatch(next, {type: name, form}, label(name)));
      }
    }
    add('lr1(newer)', next => {
      dispatch(next, {type: 'readStarted'}, 'lr1(newer)');
      dispatch(next, {type: 'loaded', seq: next.facts.numbers, data: ownerRead(next.world)}, 'lr1(newer)',
        {type: 'loaded', seq: next.facts.numbers, world: next.world});
    });
    const late = w.past ?? {form: 'plan', requestId: 'r0'};
    if (factsOf(o, late.form).F2?.request_id !== late.requestId) {
      add('lateAnswer', next => dispatch(next, {type: 'receipt', form: late.form, requestId: late.requestId, status: 'proposed',
        receipt: {status: 'proposed', plan_id: 'p9', version: 9}}, 'lateAnswer'));
    }
    add('otherTabSaves', next => { seen.add('otherTabSaves'); next.world = {...next.world, plan_head: next.world.plan_head + 1}; rules.add('R10'); });
    add('otherTabSaves', next => { seen.add('otherTabSaves'); next.world = {...next.world, note_head: next.world.note_head + 1}; rules.add('R10'); });
    if (!w.world.revised) add('briefRevised', next => { seen.add('briefRevised'); next.world = {...next.world, brief: 'b2', revised: true}; });
    if (!w.world.withdrawn) add('supportWithdrawn', next => { seen.add('supportWithdrawn'); next.world = {...next.world, withdrawn: true}; });
    add('localeChanged', next => {
      next.world = {...next.world, locale: next.world.locale === 'ko' ? 'en' : 'ko'};
      dispatch(next, {type: 'localeChanged'}, 'localeChanged');
    });
    for (const type of ['withhold', 'navigate', 'back']) add(type, next => dispatch(next, {type}, type));
    w.net.forEach((item, index) => {
      const take = next => { next.net = next.net.filter((_, i) => i !== index); };
      if (item.kind === 'read') {
        const older = item.seq < o.last;
        const name = older ? 'lr1(older)' : 'lr1(newer)';
        add(name, next => {
          take(next);
          const world = older ? item.from : next.world;
          dispatch(next, {type: 'loaded', seq: item.seq, data: ownerRead(world)}, name, {type: 'loaded', seq: item.seq, world});
        });
        add('lr1Failed', next => { take(next); dispatch(next, {type: 'readFailed', seq: item.seq}, 'lr1Failed'); });
        return;
      }
      const [world, reply] = ownerApply(w.world, item.form, item.body);
      add(reply.label, next => { take(next); next.world = world; answer(next, item, reply, reply.label); });
      if (item.form === 'note') add(NOTE_MISMATCH.label, next => { take(next); answer(next, item, NOTE_MISMATCH, NOTE_MISMATCH.label); });
      for (const refusal of [REFUSED_400, REFUSED_404]) add(refusal.label, next => { take(next); answer(next, item, refusal, refusal.label); });
      add('uncertain', next => { take(next); answer(next, item, LOST, 'uncertain'); });
      if (world !== w.world) add('uncertain', next => { take(next); next.world = world; answer(next, item, LOST, 'uncertain'); });
    });
    return out;
  }

  /** The start: the first LR1 read is in flight. */
  function start() {
    const world = {brief: 'b1', revised: false, packets: {s1: 1, s2: 0}, plan_head: 0, note_head: 0, withdrawn: false, done: {}, locale: 'ko'};
    const w = {st: Object.freeze(initialLearning('c1')), facts: FACTS0, world, net: [], past: null, ids: 0, broken: null, trail: null, used: {}};
    dispatch(w, {type: 'readStarted'}, 'lr1(newer)');
    w.net = [{kind: 'read', seq: w.facts.numbers, from: world}];
    return w;
  }

  /** The key of a world: request IDs and read numbers by their order only, as a SHA-256 digest. */
  function keyOf(w) {
    const numbers = new Set(), ids = new Map();
    const text = JSON.stringify([w.st, w.facts, w.world, w.net, w.past, Object.entries(w.used).sort()], (key, value) => {
      if (['last_read', 'next_seq', 'read', 'seq', 'numbers', 'last'].includes(key) && typeof value === 'number') { numbers.add(value); return `#${value}`; }
      return value;
    });
    const order = [...numbers].sort((a, b) => a - b);
    const canonical = text.replace(/"#(\d+)"/g, (_, n) => (n === '0' ? '0' : String(order.indexOf(Number(n)))))
      .replace(/\br\d+\b/g, id => { if (!ids.has(id)) ids.set(id, ids.size); return `r${ids.get(id)}`; });
    return createHash('sha256').update(canonical).digest('base64');  // a short key keeps the deep profile in memory
  }

  const visited = new Set();
  let states = 0;
  const report = (text, w, name) => {
    violations[text] = (violations[text] ?? 0) + 1;
    if (text in paths) return;
    const path = [name];
    for (let at = w?.trail ?? null; at !== null; at = at.from) path.unshift(at.name);
    paths[text] = path;
  };
  const enter = w => {
    const key = keyOf(w);
    if (visited.has(key)) return false;
    visited.add(key);
    states += 1;
    return true;
  };
  const done = (level, exhausted) => ({states, transitions, depth: level, exhausted, seconds: Number(process.hrtime.bigint() - started) / 1e9,
    violations, paths, seen: [...seen].sort(), rules: [...rules].sort()});

  // The AC16 table: one positive oracle for each row, before the exploration.
  for (const [row, envelope] of LEARNING_ROWS) {
    rules.add(`LE:${row}`);
    const got = learningEvent(envelope), want = tableEvent(row, envelope);
    if (canon(got) !== canon(want)) { report(`learningEvent: row ${row} gives ${got.type} for ${canon(envelope.error ?? envelope.receipt)}`, null, 'table'); if (firstOnly) return done(0, false); }
  }

  let frontier = [start()];
  for (const w of frontier) {
    enter(w);
    const text = w.broken ?? inspect(w);
    if (text) { report(text, null, 'start'); if (firstOnly) return done(0, false); }
  }
  for (let level = 1; level <= depth; level += 1) {
    const following = [];
    for (let index = 0; index < frontier.length; index += 1) {
      const w = frontier[index];
      frontier[index] = null;
      for (const [name, make] of moves(w)) {
        if (name in most && (w.used[name] ?? 0) >= most[name]) continue;
        const next = {...w, used: name in most ? {...w.used, [name]: (w.used[name] ?? 0) + 1} : w.used, broken: null, trail: {name, from: w.trail}};
        make(next);
        transitions += 1;
        const text = next.broken ?? (enter(next) ? inspect(next) : undefined);
        if (text === undefined) continue;
        if (text) {
          report(text, w, name);
          if (firstOnly) return done(level, false);
          continue;
        }
        if (level < depth) following.push(next);
        if (states > limit) return done(level, false);
      }
    }
    frontier = following;
  }
  return done(depth, true);
}

if (process.argv[1] !== undefined && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const deep = process.argv.includes('--deep'), at = process.argv.indexOf('--depth');
  const module = await import(new URL('../../src/smi_review/static/client/learning-form.mjs', import.meta.url));
  const depth = at > 0 ? Number(process.argv[at + 1]) : deep ? 12 : 8;
  const {violations, paths, seen, ...values} = checkLearning(module, {depth, limit: deep ? 20_000_000 : 2_000_000, most: deep ? DEEP : {}});
  console.log(JSON.stringify(values));
  for (const text of Object.keys(violations)) console.log(`${violations[text]} x ${text}\n    ${paths[text].join(' > ')}`);
  const missing = ALPHABET.filter(name => !seen.includes(name));
  if (missing.length > 0) console.log('not seen: ' + missing.join(', '));
  process.exitCode = Object.keys(violations).length > 0 ? 1 : 0;
}
