/** Command state of the scope form. Pure: no DOM, no timer, no transport, no random value.
 *
 * `reduceSpending(state, event)` returns `{state, effects}`. It never changes the given state. The screen performs each effect in order:
 *   - `{kind: 'command', requestId, body}`: send one SC1 command. One `requestId` always has the same body, so a resend sends it again.
 *   - `{kind: 'read', seq}`: start one SR1 read with this read number; then dispatch `loaded` or `readFailed` with the same number.
 *
 * Events: `readStarted` (the screen starts an SR1 read of its own; its number is `state.next_seq` after the event), `loaded {seq, read}`
 * (`read` comes from `spendingRead`), `readFailed {seq}`, the controls `select {definition}`, `clearSelection`, `acceptCurrent`,
 * `submit {requestId}`, `resend` and `discardUncertain`, the results `accepted`, `unchanged`, `duplicate`, `refused {reason, code}`,
 * `conflict {reason, currentDigest}` and `uncertain` (each with `requestId`), and `localeChanged`, `focus` and `timer`.
 *
 * The state keeps these facts in screen memory only:
 *   `stored`, `selected`, `in_flight`, `uncertain`, `conflict`, `receipt` and `last_read` (0 before the first read).
 * `refusal` holds the reason of the last `refused` result for the status text; `failed` is true when a read failed before `stored` is set.
 * A read that changes the digest of the selected definition starts `conflict` with the reason `CHANGED_READ` (null), or replaces a conflict of row
 * `C6` with it (the newer server fact offers `acceptCurrent`, and the draft `selected` stays).
 *
 * `offers(state)` is the one rule for the controls. The screen shows a control only when it is offered, and
 * the reducer ignores a control event that it does not offer. `controlRow(state)` names the row `C1`-`C10` of the control table that applies.
 */
import {ERROR} from './registry.mjs';

/** The name of the conflict event and of the fact `conflict`; the spelling equals an API error code (`tools/registry_literal_exceptions.toml`). */
export const CONFLICT_EVENT = 'conflict';
export const CONTROLS = Object.freeze(['select', 'clearSelection', 'acceptCurrent', 'submit', 'resend', 'discardUncertain']);
/** The SC1 reasons that start `conflict`. */
export const CONFLICT_REASONS = Object.freeze(['cost_definition_changed', 'cost_scope_conflict', 'cost_scope_request_conflict']);
/** The conflict reasons of row `C6`. A read with a changed digest replaces such a conflict. */
const C6_REASONS = Object.freeze(['cost_scope_conflict', 'cost_scope_request_conflict']);
/** The conflict reason of an applied read in which the digest of the selected definition differs from `selected`. */
export const CHANGED_READ = null;
/** The receipt status of each successful result event. */
export const RECEIPT_STATUS = Object.freeze({accepted: 'configured', unchanged: 'unchanged', duplicate: 'duplicate'});

const ROW_OFFERS = Object.freeze({C1: [], C2: ['resend', 'discardUncertain'], C3: [], C4: [], C5: ['select', 'clearSelection', 'acceptCurrent'],
  C6: ['select', 'clearSelection'], C7: ['select', 'clearSelection', 'submit'], C8: ['select', 'clearSelection'], C9: [], C10: ['select']});
const SAME = Object.freeze({});

/** What the reducer needs of one SR1 body: each definition with its digest, state and `can_configure`, and the operator flag.
 * A value that is not readable gives no digest and no `can_configure`. */
export function spendingRead(data) {
  const rows = data !== null && typeof data === 'object' && Array.isArray(data.definitions) ? data.definitions : [];
  return {definitions: rows.filter(row => row !== null && typeof row === 'object' && typeof row.definition === 'string').map(row => ({
    definition: row.definition, digest: typeof row.definition_digest === 'string' ? row.definition_digest : null,
    state: typeof row.state === 'string' ? row.state : null, can_configure: row.can_configure === true})),
  allowed: data?.spending_operator === true};
}

/** The state before the first read. */
export function initialSpending() {
  return {stored: null, last_read: 0, next_seq: 0, failed: false, selected: null, in_flight: null, uncertain: null, conflict: null, receipt: null,
    refusal: null};
}

/** The stored row of one definition, or undefined. */
export function storedDefinition(state, definition) {
  return state.stored?.definitions.find(row => row.definition === definition);
}

/** The row of the control table that applies to `state` (the first matching row). */
export function controlRow(state) {
  if (state.in_flight !== null) return 'C1';
  if (state.uncertain !== null) return 'C2';
  if (state.stored === null) return 'C3';
  if (!state.stored.allowed) return 'C4';
  if (state.conflict !== null) return state.conflict.reason === 'cost_definition_changed' || state.conflict.reason === CHANGED_READ ? 'C5' : 'C6';
  if (state.selected !== null) return storedDefinition(state, state.selected.definition)?.can_configure === true ? 'C7' : 'C8';
  if (!state.stored.definitions.some(row => row.can_configure)) return 'C9';
  return 'C10';
}

/** The controls that `state` offers, one flag for each name of `CONTROLS`. */
export function offers(state) {
  const on = ROW_OFFERS[controlRow(state)];
  return Object.freeze(Object.fromEntries(CONTROLS.map(name => [name, on.includes(name)])));
}

/** Whether the selected definition is gone from the newest applied read (`spending.form.definitionGone`). */
export function definitionGone(state) {
  return state.selected !== null && state.stored !== null && storedDefinition(state, state.selected.definition) === undefined;
}

const put = (state, changes) => ({...state, ...changes});

function loaded(state, {seq, read}) {
  if (!Number.isInteger(seq) || seq < state.last_read) return SAME;  // An older read changes nothing.
  const next = put(state, {stored: {definitions: read.definitions, allowed: read.allowed}, last_read: seq, failed: false});
  if (state.receipt !== null && seq >= state.receipt.read_floor) next.receipt = null;  // The read of the receipt, or a newer one, ends the receipt.
  const row = state.selected === null ? undefined : read.definitions.find(item => item.definition === state.selected.definition);
  const changed = row !== undefined && row.digest !== state.selected.definition_digest;
  if (changed && (state.conflict === null || C6_REASONS.includes(state.conflict.reason))) {
    next.conflict = {reason: CHANGED_READ, current_digest: row.digest};
  }
  return {state: next};
}

/** A result of the command in flight: it ends `in_flight` and, for the result of a resend, `uncertain`. */
function settled(state, changes) {
  return put(state, {in_flight: null, uncertain: null, ...changes});
}

function succeeded(state, event) {
  const seq = state.next_seq + 1;  // Exactly one SR1 read, and its number is the receipt floor.
  return {state: settled(state, {next_seq: seq, receipt: {status: RECEIPT_STATUS[event.type], read_floor: seq}, refusal: null}),
    effects: [{kind: 'read', seq}]};
}

const CONTROL_EVENTS = Object.freeze({
  select(state, {definition}) {
    const row = storedDefinition(state, definition);
    if (row === undefined || !row.can_configure) return SAME;
    return {state: put(state, {selected: {definition, definition_digest: row.digest}, conflict: null, refusal: null})};
  },
  clearSelection: state => ({state: put(state, {selected: null, conflict: null, refusal: null})}),
  acceptCurrent(state) {  // The digest of the newest applied read; nothing is sent.
    const row = storedDefinition(state, state.selected.definition);
    const selected = row === undefined ? state.selected : {...state.selected, definition_digest: row.digest};
    return {state: put(state, {selected, conflict: null, refusal: null})};
  },
  submit(state, {requestId}) {
    if (typeof requestId !== 'string' || requestId === '') return SAME;
    const {definition, definition_digest} = state.selected;
    const body = {request_id: requestId, payload: {definition, definition_digest}};
    return {state: put(state, {in_flight: {request_id: requestId, body}, refusal: null}), effects: [{kind: 'command', requestId, body}]};
  },
  resend(state) {  // The retained request ID and body, unchanged.
    const {request_id, body} = state.uncertain;
    return {state: put(state, {in_flight: {request_id, body}}), effects: [{kind: 'command', requestId: request_id, body}]};
  },
  discardUncertain: state => ({state: put(state, {uncertain: null})}),
});

const RESULT_EVENTS = Object.freeze({
  accepted: succeeded,
  unchanged: succeeded,
  duplicate: succeeded,
  refused: (state, {reason = null, code = null}) => ({state: settled(state, {refusal: {reason, code}})}),
  conflict: (state, {reason, currentDigest = null}) => ({state: settled(state, {conflict: {reason, current_digest: currentDigest}, refusal: null})}),
  uncertain: state => ({state: put(state, {in_flight: null, uncertain: state.in_flight})}),
});

function step(state, event) {
  switch (event.type) {
    case 'readStarted': return {state: put(state, {next_seq: state.next_seq + 1})};
    case 'loaded': return loaded(state, event);
    case 'readFailed': return state.stored === null && !state.failed ? {state: put(state, {failed: true})} : SAME;
    default: break;
  }
  if (Object.hasOwn(CONTROL_EVENTS, event.type)) return offers(state)[event.type] ? CONTROL_EVENTS[event.type](state, event) : SAME;
  if (Object.hasOwn(RESULT_EVENTS, event.type)) {
    if (state.in_flight === null || event.requestId !== state.in_flight.request_id) return SAME;  // Only the request in flight.
    return RESULT_EVENTS[event.type](state, event);
  }
  return SAME;  // R7: localeChanged, focus, timer and any other event.
}

/** Apply one event. An event that the state does not offer, or that does not apply, returns the same state object and no effect. */
export function reduceSpending(state, event) {
  const result = step(state, event);
  return result === SAME ? {state, effects: []} : {state: result.state, effects: result.effects ?? []};
}

/** The reducer event of one SC1 answer, without `requestId`.
 *
 * A receipt gives `accepted` (`configured`), `unchanged` or `duplicate`. An error with a reason of `CONFLICT_REASONS` gives the
 * conflict event with the `current_digest` of the error envelope `data`. Another error with a reason, or a router refusal with reason null (`csrf_required`,
 * `invalid_request`, `not_found`, `configuration_required`, the conflict code), gives `refused`. An error that does not prove that the
 * command had no effect (`unavailable`, which also stands for a network failure and a timeout, `response_too_large`, an unknown code)
 * gives `uncertain`. */
export function spendingEvent(response) {
  if (response?.kind === 'command') {
    const status = response.data?.status;
    const type = Object.keys(RECEIPT_STATUS).find(name => RECEIPT_STATUS[name] === status);
    return type === undefined ? {type: 'uncertain'} : {type};
  }
  const error = response?.error ?? {};
  const reason = typeof error.reason === 'string' ? error.reason : null;
  if (reason !== null && CONFLICT_REASONS.includes(reason)) {
    const current = response?.data?.current_digest;
    return {type: CONFLICT_EVENT, reason, currentDigest: typeof current === 'string' ? current : null};
  }
  if (reason !== null) return {type: 'refused', reason, code: error.code ?? null};
  const refusals = [ERROR.CSRF_REQUIRED, ERROR.INVALID_REQUEST, ERROR.NOT_FOUND, ERROR.CONFIGURATION_REQUIRED, ERROR.CONFLICT];
  return refusals.includes(error.code) ? {type: 'refused', reason: null, code: error.code} : {type: 'uncertain'};
}
