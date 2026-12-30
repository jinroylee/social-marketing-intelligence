/** Command state of the learning screen. Pure: no DOM, no timer, no transport, no random value.
 *
 * The screen keeps one state for each campaign ID, for example in a `Map`. It makes a state with
 * `initialLearning(campaignId)` and keeps it across the `campaign`, `packet` and `index` views and Back. A page load makes a new state.
 *
 * `reduceLearning(state, event)` returns `{state, effects}`. It never changes the given state. The screen performs each effect in order:
 *   - `{kind: 'command', form, requestId, body}`: send one command (LC1 for `plan`, LC2 for `note`, LC3 for `export:<shortlist_id>`).
 *     One `requestId` always has the same body, so a resend sends the same bytes again.
 *   - `{kind: 'read', read: 'LR1', seq}`: start one LR1 read with this read number. Then dispatch `loaded` or `readFailed` with `seq`.
 *   - `{kind: 'read', read: 'LR2'}`, `{kind: 'read', read: 'LR3'}`, `{kind: 'read', read: 'LR4', campaign}`: read the first page of
 *     that list again. The screen drops the loaded pages behind the first page; "more" loads them again in order.
 *
 * Events (each `form` is `plan`, `note` or `export:<shortlist_id>`):
 *   - reads: `readStarted` (the screen starts an LR1 read of its own; its number is `state.next_seq` after the event),
 *     `loaded {seq, data}` (`data` is the LR1 `data`), `readFailed {seq}`.
 *   - controls: `edit {form, field, value, base}`, `submit {form, requestId, defaultGaps}`, `resend {form}`, `discard {form}`,
 *     `confirmExport {form}`. The reducer applies a control only when `offers(state, form)` gives it.
 *   - answers (from `learningEvent`, with `form` and `requestId` added): `receipt {status, receipt}`, `refused {reason, code}`,
 *     `CONFLICT_EVENT {reason, code}`, `uncertain`. An answer applies only to the request that its form has in flight.
 *   - `localeChanged`, `withhold`, `navigate`, `back`: these change nothing here.
 *
 * `edit`: `field` names one field of `PLAN_FIELDS` or `NOTE_FIELDS` and `value` is the text that the field now shows. When the form
 * has no draft, the draft starts from `base`: the values that the form shows before the edit (see `planBase`). A plan draft also
 * takes the `brief_id` of the newest applied LR1 read when it starts.
 *
 * Default gaps: a plan draft keeps `gaps: UNTOUCHED_GAPS` (null) until the first `edit` of the gap field. While the gaps are
 * untouched, the screen shows `learning.plan.defaultGap.access` and `learning.plan.defaultGap.baseline` in the current locale, one on
 * each line, so a locale change changes the shown text and not the state. `submit` must then carry `defaultGaps`: the two texts that
 * the screen shows at that time. The body holds these texts, so the stored text is the text shown.
 *
 * The state holds the facts for each form in `forms` (an object with no prototype, keyed by form):
 *   `plan`, `note`: `draft`, `in_flight`, `uncertain`, `refusal`, `edited_since_send`, `receipt_floor`, `base_head`, and
 *   `chosen_shortlist` (the note shortlist choice that stays when a refusal of `NOTE_CLEARING_REASONS` removes the note text).
 *   `export:<shortlist_id>`: `in_flight`, `uncertain`, `refusal` and `confirmed`. An export form with no fact has no entry.
 * `context` is the newest applied LR1 read as `learningRead` gives it, `last_read` its read number (0 before the first read), and
 * `next_seq` the number of the newest read that started.
 */
import {ERROR} from './registry.mjs';

/** The name of the conflict event; the spelling equals an API error code (`tools/registry_literal_exceptions.toml`). */
export const CONFLICT_EVENT = 'conflict';

/** The 29 code points that make a text blank: those of Python `str.isspace`, as the server checks them. */
export const BLANK_CODE_POINTS = Object.freeze([0x09, 0x0a, 0x0b, 0x0c, 0x0d, 0x1c, 0x1d, 0x1e, 0x1f, 0x20, 0x85, 0xa0, 0x1680,
  0x2000, 0x2001, 0x2002, 0x2003, 0x2004, 0x2005, 0x2006, 0x2007, 0x2008, 0x2009, 0x200a, 0x2028, 0x2029, 0x202f, 0x205f, 0x3000]);
const BLANK = new Set(BLANK_CODE_POINTS);

export const CONTROLS = Object.freeze(['edit', 'submit', 'resend', 'discard', 'confirmExport']);
/** The text fields of a plan draft that map one to one to a plan field. The first two are required. */
export const PLAN_TEXT_FIELDS = Object.freeze(['objective', 'outcome_definition', 'intended_source', 'source_owner', 'listing', 'currency',
  'period', 'baseline', 'matching_approach', 'attribution_assumptions']);
const REQUIRED = Object.freeze(['objective', 'outcome_definition']);
/** The fields that `edit` can change. `products` holds the product IDs joined by ", "; `gaps` holds the gaps, one on each line. */
export const PLAN_FIELDS = Object.freeze([...PLAN_TEXT_FIELDS, 'products', 'gaps', 'shortlist_id']);
export const NOTE_FIELDS = Object.freeze(['shortlist_id', 'text']);
/** The value of `draft.gaps` until the first edit of the gap field. */
export const UNTOUCHED_GAPS = null;
/** A note answer with one of these reasons removes the note text from the state and keeps the shortlist choice. */
export const NOTE_CLEARING_REASONS = Object.freeze(['decision_note_support_unavailable', 'planning_reference_mismatch', 'shortlist_not_found']);
export const RECEIPT_STATUSES = Object.freeze(['proposed', 'recorded', 'exported', 'duplicate']);
/** The P1 field bounds, in code points and in list items. */
export const BOUNDS = Object.freeze({text: 2000, product: 200, products: 50, gap: 500, gaps: 20, note: 4000});
const PASSIVE = Object.freeze(['localeChanged', 'withhold', 'navigate', 'back', 'readFailed']);
const LIST_READ = Object.freeze({plan: 'LR2', note: 'LR3'});
const ACTION = Object.freeze({plan: 'save_plan', note: 'add_note'});
const EXPORT = 'export:';

const SAME = Object.freeze({});
const NONE = Object.freeze([]);
const PLAIN_FORM = Object.freeze({draft: null, chosen_shortlist: null, in_flight: null, uncertain: null, refusal: null,
  edited_since_send: false, receipt_floor: null, base_head: null});
const EXPORT_FORM = Object.freeze({in_flight: null, uncertain: null, refusal: null, confirmed: false});

const plain = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const table = entries => Object.assign(Object.create(null), entries);

// Text rules -------------------------------------------------------------------------------------------------------------

/** The count of code points of `value`, never UTF-16 units. */
export const codePoints = value => [...value].length;

/** `value` with each `BLANK_CODE_POINTS` code point removed at its start and its end. */
export function trimBlank(value) {
  const points = [...value];
  let start = 0, end = points.length;
  while (start < end && BLANK.has(points[start].codePointAt(0))) start += 1;
  while (end > start && BLANK.has(points[end - 1].codePointAt(0))) end -= 1;
  return points.slice(start, end).join('');
}

/** True when `value` is empty or holds only `BLANK_CODE_POINTS` code points. */
export const isBlank = value => trimBlank(value) === '';

const items = parts => parts.map(trimBlank).filter(item => item !== '');
/** The product IDs of the products text: split on ",", trim each item, drop blank items. */
export const productItems = text => items(text.split(','));
/** The gaps of the gaps text: "\r\n" becomes "\n", split on "\n", trim each item, drop blank items. */
export const gapItems = text => items(text.replace(/\r\n/g, '\n').split('\n'));

/** The form values of a plan form before the first edit. `item` is the newest LR2 plan item, or null when the campaign has no plan.
 * A text field that is null or not readable shows as ''. With no plan the gaps are `UNTOUCHED_GAPS`. */
export function planBase(item) {
  const document = plain(item?.document) ? item.document : null;
  const text = key => (typeof document?.[key] === 'string' ? document[key] : '');
  const list = (key, separator) => (Array.isArray(document?.[key]) && document[key].every(value => typeof value === 'string')
    ? document[key].join(separator) : '');
  return {...Object.fromEntries(PLAN_TEXT_FIELDS.map(key => [key, text(key)])), products: list('product_ids', ', '),
    gaps: document === null ? UNTOUCHED_GAPS : list('gaps', '\n'), shortlist_id: typeof item?.shortlist_id === 'string' ? item.shortlist_id : null};
}

const BLANK_PROBLEM = Object.freeze({kind: 'blank'});
const DUPLICATE = Object.freeze({kind: 'duplicate'});
const tooLong = (count, limit) => Object.freeze({kind: 'tooLong', count, limit});

function textProblem(value, limit, required) {
  const trimmed = trimBlank(value);
  if (trimmed === '') return required ? BLANK_PROBLEM : null;
  const count = codePoints(trimmed);
  return count > limit ? tooLong(count, limit) : null;
}

function listProblem(list, itemLimit, most, least) {
  if (list.length < least) return BLANK_PROBLEM;
  if (list.length > most) return tooLong(list.length, most);
  const long = list.find(item => codePoints(item) > itemLimit);
  if (long !== undefined) return tooLong(codePoints(long), itemLimit);
  return new Set(list).size === list.length ? null : DUPLICATE;
}

/** The gaps that a submit sends: the edited text, or the shown default texts while the gaps are untouched. Null when the default
 * texts are not two strings. */
function planGaps(draft, defaultGaps) {
  if (draft.gaps !== UNTOUCHED_GAPS) return gapItems(draft.gaps);
  return Array.isArray(defaultGaps) && defaultGaps.length === 2 && defaultGaps.every(text => typeof text === 'string') ? items(defaultGaps) : null;
}

/** The field problems of a plan draft by the P1 field bounds, after the trim that the body applies. Returns an object with no
 * prototype that maps a field to `{kind: 'blank'}`, `{kind: 'duplicate'}` or `{kind: 'tooLong', count, limit}` (a count of code
 * points, or of list items for `products` and `gaps`). With `defaultGaps` undefined, untouched gaps count as valid: the two catalog
 * texts are short and differ. */
export function planProblems(draft, defaultGaps) {
  const found = table({});
  for (const key of PLAN_TEXT_FIELDS) {
    const problem = textProblem(draft[key], BOUNDS.text, REQUIRED.includes(key));
    if (problem !== null) found[key] = problem;
  }
  const products = listProblem(productItems(draft.products), BOUNDS.product, BOUNDS.products, 0);
  if (products !== null) found.products = products;
  if (draft.gaps !== UNTOUCHED_GAPS || defaultGaps !== undefined) {
    const gaps = planGaps(draft, defaultGaps);
    const problem = gaps === null ? BLANK_PROBLEM : listProblem(gaps, BOUNDS.gap, BOUNDS.gaps, 1);
    if (problem !== null) found.gaps = problem;
  }
  if (typeof draft.shortlist_id !== 'string') found.shortlist_id = BLANK_PROBLEM;
  return found;
}

/** The field problems of a note draft: the text is sent as typed, so its count has no trim. */
export function noteProblems(draft) {
  const found = table({});
  if (isBlank(draft.text)) found.text = BLANK_PROBLEM;
  else if (codePoints(draft.text) > BOUNDS.note) found.text = tooLong(codePoints(draft.text), BOUNDS.note);
  if (typeof draft.shortlist_id !== 'string') found.shortlist_id = BLANK_PROBLEM;
  return found;
}

const optional = value => {
  const trimmed = trimBlank(value);
  return trimmed === '' ? null : trimmed;
};

/** The LC1 `plan` object: each text trimmed, a blank optional field as null. */
function planPayload(draft, gaps) {
  const plan = {objective: trimBlank(draft.objective), outcome_definition: trimBlank(draft.outcome_definition),
    product_ids: productItems(draft.products), gaps};
  for (const key of PLAN_TEXT_FIELDS.slice(2)) plan[key] = optional(draft[key]);
  return plan;
}

// The LR1 read -----------------------------------------------------------------------------------------------------------

const head = value => (Number.isSafeInteger(value) && value >= 0 ? value : null);

/** What the reducer needs of one LR1 `data`. A value that is not readable (the unreadable marker or another type) gives null; a
 * `packet_count` of null asks for the export confirmation, and an `export_offered` that is not `true` offers no export. */
export function learningRead(data) {
  const brief = plain(data?.brief) ? data.brief : null;
  const rows = Array.isArray(data?.shortlists) ? data.shortlists : [];
  return {
    brief_id: typeof brief?.brief_id === 'string' ? brief.brief_id : null,
    shortlists: rows.filter(row => plain(row) && typeof row.shortlist_id === 'string').map(row => ({shortlist_id: row.shortlist_id,
      brief_id: typeof row.brief_id === 'string' ? row.brief_id : null, export_offered: row.export_offered === true,
      packet_count: head(row.packet_count)})),
    plan_head: head(data?.plan_head),
    note_head: head(data?.note_head),
    allowed_actions: Array.isArray(data?.allowed_actions) ? data.allowed_actions.filter(action => typeof action === 'string') : [],
  };
}

// The state --------------------------------------------------------------------------------------------------------------

/** The state of one campaign before its first read. */
export function initialLearning(campaignId) {
  return {campaign_id: campaignId, next_seq: 0, last_read: 0, context: null, forms: table({plan: PLAIN_FORM, note: PLAIN_FORM})};
}

/** `plan`, `note`, `export`, or null for a name that is not a form. */
export function formKind(form) {
  if (form === 'plan' || form === 'note') return form;
  return typeof form === 'string' && form.startsWith(EXPORT) && form.length > EXPORT.length ? 'export' : null;
}

/** The facts of one form. An export form with no entry has no fact. */
export function formState(state, form) {
  if (Object.hasOwn(state.forms, form)) return state.forms[form];
  return formKind(form) === 'export' ? EXPORT_FORM : PLAIN_FORM;
}

const hasExportFact = f => f.in_flight !== null || f.uncertain !== null || f.refusal !== null || f.confirmed;

function withForm(state, form, value) {
  const forms = table(state.forms);
  if (formKind(form) === 'export' && !hasExportFact(value)) delete forms[form];
  else forms[form] = value;
  return forms;
}

/** The LR1 row of the shortlist of an export form, while that shortlist is in LR1 with `export_offered`. */
function exportRow(context, form) {
  const id = form.slice(EXPORT.length);
  return context.shortlists.find(row => row.shortlist_id === id && row.export_offered);
}

/** The export forms to show: one for each LR1 shortlist with `export_offered`, then each other export form with a command in flight or not known. */
export function exportForms(state) {
  const shown = (state.context?.shortlists ?? []).filter(row => row.export_offered).map(row => EXPORT + row.shortlist_id);
  return [...shown, ...Object.keys(state.forms).filter(form => formKind(form) === 'export' && !shown.includes(form))];
}

/** The plan draft names another brief than the newest applied LR1 read (`learning.plan.briefChanged`). */
export function briefChanged(state) {
  const draft = state.forms.plan.draft;
  return draft !== null && state.context !== null && draft.brief_id !== state.context.brief_id;
}

/** The selected shortlist of a plan or note form is not in the newest applied LR1 read (`learning.form.shortlistGone`). */
export function shortlistGone(state, form) {
  const f = formState(state, form);
  const id = f.draft?.shortlist_id ?? f.chosen_shortlist ?? null;
  return typeof id === 'string' && state.context !== null && !state.context.shortlists.some(row => row.shortlist_id === id);
}

function validDraft(state, kind, f) {
  if (f.draft === null || f.base_head === null) return false;
  if (kind === 'note') return Object.keys(noteProblems(f.draft)).length === 0;
  return typeof f.draft.brief_id === 'string' && Object.keys(planProblems(f.draft)).length === 0;
}

/** The control names that `form` offers. */
function offered(state, form) {
  const kind = formKind(form);
  if (kind === null || state.context === null) return NONE;
  const f = formState(state, form);
  if (kind === 'export') {
    if (f.in_flight !== null) return NONE;  // R1: one command at a time; an edit stays possible in a text form.
    if (f.uncertain !== null) return ['resend', 'discard'];  // An unknown result offers only its exact resend and its end.
    const row = exportRow(state.context, form);
    if (row === undefined) return NONE;
    const confirm = row.packet_count !== 0;  // A count that is not readable also asks for the confirmation.
    return [...(!confirm || f.confirmed ? ['submit'] : []), ...(confirm && !f.confirmed ? ['confirmExport'] : []), ...(f.confirmed ? ['discard'] : [])];
  }
  if (f.in_flight !== null) return ['edit'];  // R1: one command at a time; an edit stays possible in a text form.
  if (f.uncertain !== null) return ['edit', 'resend', 'discard'];  // An unknown result offers only its exact resend and its end.
  if (f.draft === null && !state.context.allowed_actions.includes(ACTION[kind])) return NONE;
  return ['edit', ...(validDraft(state, kind, f) ? ['submit'] : []), ...(f.draft !== null ? ['discard'] : [])];
}

/** The controls that `form` offers, one flag for each name of `CONTROLS`. The screen enables a control only when it is offered. */
export function offers(state, form) {
  const on = offered(state, form);
  return Object.freeze(Object.fromEntries(CONTROLS.map(name => [name, on.includes(name)])));
}

// The reducer ------------------------------------------------------------------------------------------------------------

const text = (value, fallback) => (typeof value === 'string' ? value : fallback);

/** The draft starts: it takes the values that the form shows (`base`) and, for a plan, the current brief. */
function startDraft(state, kind, f, base) {
  const source = plain(base) ? base : {};
  if (kind === 'note') return {shortlist_id: f.chosen_shortlist ?? text(source.shortlist_id, null), text: text(source.text, '')};
  return {brief_id: state.context.brief_id, shortlist_id: text(source.shortlist_id, null),
    ...Object.fromEntries(PLAN_TEXT_FIELDS.map(key => [key, text(source[key], '')])), products: text(source.products, ''),
    gaps: typeof source.gaps === 'string' ? source.gaps : UNTOUCHED_GAPS};
}

/** The body of one new command, or null when the plan gaps are untouched and `defaultGaps` is not valid. */
function commandBody(form, f, requestId, defaultGaps) {
  const kind = formKind(form);
  if (kind === 'export') return {request_id: requestId, payload: {result_kind: 'recommendation', result_id: form.slice(EXPORT.length)}};
  if (kind === 'note') {
    return {request_id: requestId, expected_head: f.base_head, payload: {shortlist_id: f.draft.shortlist_id, text: f.draft.text, support_ids: []}};
  }
  if (Object.keys(planProblems(f.draft, defaultGaps ?? null)).length > 0) return null;  // untouched gaps need the shown texts
  const plan = planPayload(f.draft, planGaps(f.draft, defaultGaps));
  return {request_id: requestId, expected_head: f.base_head, payload: {brief_id: f.draft.brief_id, shortlist_id: f.draft.shortlist_id, plan}};
}

const CONTROL_EVENTS = Object.freeze({
  edit(state, form, f, {field, value, base}) {
    const kind = formKind(form);
    if (!(kind === 'plan' ? PLAN_FIELDS : NOTE_FIELDS).includes(field) || typeof value !== 'string') return SAME;
    const draft = {...(f.draft ?? startDraft(state, kind, f, base)), [field]: value};
    const edited = f.edited_since_send || f.in_flight !== null || f.uncertain !== null;  // An edit while a command is open is not part of its body.
    return {state: {...state, forms: withForm(state, form, {...f, draft, chosen_shortlist: null, refusal: null, edited_since_send: edited})}};  // An edit ends the last refusal.
  },
  submit(state, form, f, {requestId, defaultGaps}) {
    if (typeof requestId !== 'string' || requestId === '') return SAME;
    const body = commandBody(form, f, requestId, defaultGaps);
    if (body === null) return SAME;
    const changes = {in_flight: {request_id: requestId, body}, refusal: null};  // A new request ID; a send ends the last refusal.
    const next = formKind(form) === 'export' ? {...f, ...changes, confirmed: false} : {...f, ...changes, edited_since_send: false};  // A send ends the confirmation and the edit mark.
    return {state: {...state, forms: withForm(state, form, next)}, effects: [{kind: 'command', form, requestId, body}]};
  },
  resend(state, form, f) {  // The unknown request ID and body, unchanged.
    const {request_id, body} = f.uncertain;
    return {state: {...state, forms: withForm(state, form, {...f, in_flight: {request_id, body}})}, effects: [{kind: 'command', form, requestId: request_id, body}]};
  },
  discard(state, form, f) {  // A discard ends each fact of the form.
    const next = formKind(form) === 'export' ? EXPORT_FORM
      : {...f, draft: null, chosen_shortlist: null, uncertain: null, refusal: null, edited_since_send: false};
    return {state: {...state, forms: withForm(state, form, next)}};
  },
  confirmExport(state, form, f) {
    return {state: {...state, forms: withForm(state, form, {...f, confirmed: true})}};
  },
});

/** Exactly one LR1 read and one read of the first page of the list of the form. */
function receiptReads(state, form, seq) {
  const kind = formKind(form);
  const list = kind === 'export' ? {kind: 'read', read: 'LR4', campaign: state.campaign_id} : {kind: 'read', read: LIST_READ[kind]};
  return [{kind: 'read', read: 'LR1', seq}, list];
}

function refusal(state, form, f, {reason = null, code = null}) {
  const next = {...f, in_flight: null, uncertain: null, refusal: {reason, code}};  // R3: a refusal ends the command; the draft stays.
  if (formKind(form) === 'note' && NOTE_CLEARING_REASONS.includes(reason) && f.draft !== null) {
    // The note text leaves the state.
    next.draft = null;  // e3
    next.chosen_shortlist = f.draft.shortlist_id;
  }
  return {state: {...state, forms: withForm(state, form, next)}};
}

const ANSWERS = Object.freeze({
  receipt(state, form, f, {receipt}) {
    const seq = state.next_seq + 1;
    let next = {...f, in_flight: null, uncertain: null};  // A receipt ends the command.
    if (formKind(form) === 'export') next = {...next, confirmed: false};  // e20: a receipt ends the confirmation.
    else {
      next.receipt_floor = {head: head(receipt?.version), read: seq};
      if (f.edited_since_send) next.edited_since_send = false;  // An edit after the send is not in the receipt: the draft stays.
      else { next.draft = null; next.chosen_shortlist = null; }  // The receipt holds the draft: it ends.
    }
    return {state: {...state, next_seq: seq, forms: withForm(state, form, next)}, effects: receiptReads(state, form, seq)};
  },
  refused: refusal,
  [CONFLICT_EVENT]: refusal,
  uncertain(state, form, f) {  // The request in flight becomes the unknown request.
    return {state: {...state, forms: withForm(state, form, {...f, in_flight: null, uncertain: f.in_flight})}};
  },
});

/** One applied LR1 read: each form loses its refusal and its receipt floor, and an export form with no row leaves. */
function applyRead(state, seq, data) {
  const context = learningRead(data);
  const forms = table({});
  for (const [form, f] of Object.entries(state.forms)) {
    const kind = formKind(form);
    if (kind === 'export') {
      if (f.in_flight === null && f.uncertain === null && exportRow(context, form) === undefined) continue;  // The form leaves.
      const next = {...f, refusal: null};
      if (hasExportFact(next)) forms[form] = next;
      continue;
    }
    const current = kind === 'plan' ? context.plan_head : context.note_head;
    forms[form] = {...f, refusal: null, receipt_floor: null, base_head: f.draft === null ? current : f.base_head};  // A form with a draft keeps the head that its draft started from.
  }
  return {state: {...state, last_read: seq, context, forms}};
}

const READ_EVENTS = Object.freeze({
  readStarted: state => ({state: {...state, next_seq: state.next_seq + 1}}),
  loaded(state, {seq, data}) {
    if (!Number.isSafeInteger(seq) || seq <= state.last_read || seq > state.next_seq) return SAME;  // an older read is not applied
    const floors = [state.forms.plan, state.forms.note].map(f => f.receipt_floor?.read ?? 0);
    // An older read changes nothing.
    if (seq < Math.max(...floors)) return SAME;  // R5
    return applyRead(state, seq, data);
  },
});

function step(state, event) {
  const type = event?.type;
  if (typeof type !== 'string') return SAME;
  if (Object.hasOwn(READ_EVENTS, type)) return READ_EVENTS[type](state, event);
  if (PASSIVE.includes(type)) return SAME;  // A locale change, a withhold and a view change keep each fact.
  const {form} = event;
  if (formKind(form) === null) return SAME;
  const f = formState(state, form);
  if (Object.hasOwn(CONTROL_EVENTS, type)) return offered(state, form).includes(type) ? CONTROL_EVENTS[type](state, form, f, event) : SAME;
  if (Object.hasOwn(ANSWERS, type)) {
    if (f.in_flight === null || event.requestId !== f.in_flight.request_id) return SAME;  // Only the request of this form
    return ANSWERS[type](state, form, f, event);
  }
  return SAME;
}

/** Apply one event. An event that the state does not offer, or that does not apply, returns the same state object and no effect. */
export function reduceLearning(state, event) {
  const result = step(state, event);
  return result === SAME ? {state, effects: []} : {state: result.state, effects: result.effects ?? []};
}

/** The reducer event of one command answer as `api.mjs` gives it, without `form` and `requestId`.
 *
 * A receipt with a status of `RECEIPT_STATUSES` gives `receipt`. Each 409 (code `conflict`) gives `CONFLICT_EVENT`. A 400, 403, 404,
 * 413 and 415 (codes `invalid_request`, `csrf_required`, `not_found`) and a 503 `configuration_required` with the reason
 * `human_action_required` give `refused`. Each other answer gives `uncertain`: `unavailable` (also a lost response, a network error
 * and a timeout in `api.mjs`), `response_too_large`, another 5xx, an unknown code and a receipt with an unknown status. */
export function learningEvent(answer) {
  if (answer?.kind === 'command') {
    const receipt = plain(answer.receipt) ? answer.receipt : answer.data;
    return plain(receipt) && RECEIPT_STATUSES.includes(receipt.status) ? {type: 'receipt', status: receipt.status, receipt} : {type: 'uncertain'};
  }
  const error = plain(answer?.error) ? answer.error : {};
  const reason = typeof error.reason === 'string' ? error.reason : null;
  const code = typeof error.code === 'string' ? error.code : null;
  if (code === ERROR.CONFLICT) return {type: CONFLICT_EVENT, reason, code};
  const definite = [ERROR.INVALID_REQUEST, ERROR.CSRF_REQUIRED, ERROR.NOT_FOUND].includes(code)
    || (code === ERROR.CONFIGURATION_REQUIRED && reason === 'human_action_required');
  return definite ? {type: 'refused', reason, code} : {type: 'uncertain'};
}

// Focus -----------------------------------------------------------------------------------------------------------

/** The place that gets the focus after a rebuild. `wanted` is `{control, form}` of the focused control before the rebuild
 * (`control` is its `data-learning-control` value). `present` is `{controls, forms}`: the control values and the forms of the new
 * DOM. Returns `{kind: 'control', control}`, `{kind: 'heading', form}` or `{kind: 'status'}` (`[data-learning-status]`). */
export function focusTarget(wanted, present) {
  if (present.controls.includes(wanted.control)) return {kind: 'control', control: wanted.control};
  if (wanted.form !== null && present.forms.includes(wanted.form)) return {kind: 'heading', form: wanted.form};
  return {kind: 'status'};
}
