/** Command and selection reducer of the M2 views. Pure: no DOM, no timer, no transport, no random value.
 *
 * Exports and their call shapes:
 *   - `initialInvestigation()` gives the state before the first event.
 *   - `reduceInvestigation(state, event)` gives `{state, effects}`. It never changes the given state. An event that does not apply
 *     gives the same state object and no effect.
 *   - `offers(state, target)` gives one flag for each name of `CONTROLS`. `offerRow(state, target)` gives the number (1 to 9) of the
 *     row of the offer table that applies: the first row that matches the state of the target. `ROW_CONTROLS[row - 1]` lists the
 *     controls of a row. The screen enables a control only when `offers` gives it, and the reducer ignores each other control event.
 *   - `targetState(state, target)` gives the state of one target, or a blank state for a target that has no state.
 *   - `windowTarget(windowId)` and `alertTarget(method, alertId)` give the key of a target. `targetKind(target)` gives `window`,
 *     `alert` or null (a key that is not a target). A target ID is a canonical UUID; `method` is `volume`, `controversy` or `semantic_shift`.
 *   - `investigationEvent(response)` gives the answer event of one IC1 or IC2 response of `api.mjs`, without `target` and `requestId`.
 *   - `MAX_SELECTED` is 20, the largest selection.
 *
 * A target is one window or one method and alert ID. Each target has its own state, kept in screen memory only. The state of a target
 * holds the facts F2-F9; F1 is `state.open`:
 *   F1 `state.open === target`, F2 `selected` (IDs in selection order), F3 `synthetic`, F4 `in_flight` and F5 `uncertain` (each
 *   `{command, request_id, body}` or null), F6 `refusal` (`{reason, code}` or null), F7 `allowed`, F8 `shown` (the promotable IDs of
 *   the applied member page, or null), F9 `removed` (the IDs that an applied page removed). `reads` holds, for each read key, the
 *   number of the newest read that started while the target was open. The state holds IDs, codes, flags and numbers only.
 *
 * Events. Each event has `type`; each event other than `leave`, `close` and `localeChanged` has `target`.
 *   - Views: `open {target}` (the view of the target opens; F1 of the target that was open ends), `leave` (a view that is not a target
 *     view opens, for example the investigation view), `close` (the screen closes), `localeChanged`.
 *   - Reads: `readStarted {target, key}` (the screen starts one read; its number is `state.next_seq` after the event),
 *     `loaded {target, key, seq, data, allowed}` (`data` is the `data` of the read, `allowed` its `allowed_actions`),
 *     `withheld {target, key}` (the freshness view withholds the read), `expired {target, key}` (the lease of the read ends) and
 *     `pageOpened {target}` (another member page opens). `key` is `members` (MR5) or `promotions` (IR3) of a window, or
 *     `investigations` (IR1) of an alert.
 *   - Controls: `select {target, id}`, `unselect {target, id}`, `clear {target}`, `promote {target, requestId}`,
 *     `setSynthetic {target, value}`, `investigate {target, requestId}`, `resend {target}` and `discardUncertain {target}`.
 *   - Answers, each with `target` and `requestId`: `accepted {id}` and `duplicate {id}` (`id` is the `promotion_id` or the
 *     `investigation_id` of the receipt), `refused {reason, code}` and `uncertain`. Only an answer with the request ID of F4 applies.
 *
 * Effects, in order:
 *   - `{kind: 'command', target, command, requestId, body}`: send one command. `command` is `promote` (IC2) or `investigate` (IC1).
 *     `body` is `{request_id, payload}`. `resend` sends the same `requestId` and the same `body`.
 *   - `{kind: 'result', target, command, status, reason, id}`: give the result of one answer one time in the live region, with the
 *     target ID. `status` is `accepted`, `duplicate`, `refused` or `uncertain`.
 *   - `{kind: 'open', target, view, id, synthetic}`: open the `promotion` or the `investigation` view of the record `id` (one history
 *     entry; `synthetic` is the `include_synthetic` value of the investigation). Only an answer for the open target gives it (R7). The
 *     screen dispatches `leave` when that view opens.
 */
import {ERROR, RETRY} from './registry.mjs';

export const MAX_SELECTED = 20;
export const CONTROLS = Object.freeze(['select', 'unselect', 'clear', 'promote', 'setSynthetic', 'investigate', 'resend', 'discardUncertain']);
/** The controls of each row of the offer table, in the order of the table. */
export const ROW_CONTROLS = Object.freeze([
  [],  // row 1: F4
  ['resend', 'discardUncertain'],  // row 2: F5
  ['select'],  // row 3: window, F7 and F8, no selected ID
  ['select', 'unselect', 'clear', 'promote'],  // row 4: window, F7 and F8, 1 to 19 selected IDs
  ['unselect', 'clear', 'promote'],  // row 5: window, F7 and F8, 20 selected IDs
  ['unselect', 'clear'],  // row 6: window, F7 or F8 false, one or more selected IDs
  [],  // row 7: window, F7 or F8 false, no selected ID
  ['setSynthetic', 'investigate'],  // row 8: alert, F7
  [],  // row 9: alert, F7 false
].map(row => Object.freeze(row)));

const UUID = '[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}';
const WINDOW_KEY = new RegExp(`^window:${UUID}$`);
const ALERT_KEY = new RegExp(`^alert:(volume|controversy|semantic_shift):${UUID}$`);
/** The read keys of each target kind, and the action of `allowed_actions` that gives F7. */
const KEYS = Object.freeze({window: Object.freeze(['members', 'promotions']), alert: Object.freeze(['investigations'])});
const ACTION = Object.freeze({window: 'promote_captures', alert: 'investigate_alert'});
const VIEW = Object.freeze({promote: 'promotion', investigate: 'investigation'});
const NO_READS = Object.freeze({});
const BLANK = Object.freeze({selected: Object.freeze([]), synthetic: false, in_flight: null, uncertain: null, refusal: null, allowed: false,
  shown: null, removed: Object.freeze([]), reads: NO_READS});
const SAME = null;

export const windowTarget = windowId => `window:${windowId}`;
export const alertTarget = (method, alertId) => `alert:${method}:${alertId}`;

export function targetKind(target) {
  if (typeof target !== 'string') return null;
  return WINDOW_KEY.test(target) ? 'window' : ALERT_KEY.test(target) ? 'alert' : null;
}

/** The state before the first event. `targets` has no prototype, so a key can never name an inherited member. */
export function initialInvestigation() {
  return {open: null, next_seq: 0, targets: Object.create(null)};
}

export function targetState(state, target) {
  return Object.hasOwn(state.targets, target) ? state.targets[target] : BLANK;
}

/** The number of the offer table row that applies to the target: the first row that matches. */
export function offerRow(state, target) {
  const t = targetState(state, target);
  if (t.in_flight !== null) return 1;
  if (t.uncertain !== null) return 2;  // While F4 or F5 holds, no command starts
  if (targetKind(target) === 'window') {
    if (t.allowed && t.shown !== null) return t.selected.length === 0 ? 3 : t.selected.length < MAX_SELECTED ? 4 : 5;
    return t.selected.length === 0 ? 7 : 6;
  }
  return t.allowed ? 8 : 9;
}

export function offers(state, target) {
  const on = targetKind(target) === null ? [] : ROW_CONTROLS[offerRow(state, target) - 1];
  return Object.freeze(Object.fromEntries(CONTROLS.map(name => [name, on.includes(name)])));
}

const withTarget = (state, target, changes) => {
  const targets = Object.assign(Object.create(null), state.targets);
  targets[target] = {...targetState(state, target), ...changes};
  return {...state, targets};
};
const changed = (state, target, changes) => ({state: withTarget(state, target, changes)});

/** F1 ends for the open target. Its view facts end; F4 and F5 stay with their body. */
function closeOpen(state) {
  if (state.open === null) return SAME;
  const left = withTarget(state, state.open, {
    selected: [],  // F2 ends: F1 ends
    synthetic: false,  // F3 ends: F1 ends
    refusal: null,  // F6 ends: F1 ends
    allowed: false,  // F7 ends: F1 ends
    shown: null,  // F8 ends: F1 ends
    removed: [],  // F9 ends: F1 ends
    reads: NO_READS});  // R1: a read that started before belongs to no open target
  return {state: {...left, open: null}};
}

/** A member of an MR5 page is promotable when its state is `available` and its body is readable. */
const promotable = member => member.state === 'available' && member.body !== null && typeof member.body === 'object'
  && typeof member.body.text === 'string';

/** Apply one MR5 page: F8 starts, and each selected ID that the page shows as not promotable leaves F2 and goes to F9. */
function applyPage(t, data) {
  const members = (Array.isArray(data?.members) ? data.members : [])
    .filter(member => member !== null && typeof member === 'object' && typeof member.observation_id === 'string');
  const blocked = members.filter(member => !promotable(member)).map(member => member.observation_id);
  const kept = t.selected.filter(id => !blocked.includes(id));  // F2 ends: an applied page shows the ID as not promotable
  const removed = t.selected.filter(id => blocked.includes(id));
  return {shown: members.filter(promotable).map(member => member.observation_id), selected: kept,
    removed: removed.length === 0 ? t.removed : t.removed.concat(removed)};
}

/** One new command or a resend: F4 starts, and F6 and F9 end. */
function start(state, target, changes, command) {
  return {state: withTarget(state, target, {...changes, in_flight: command,
    refusal: null,  // F6 ends: a command starts
    removed: []}),  // F9 ends: a command starts
  effects: [{kind: 'command', target, command: command.command, requestId: command.request_id, body: command.body}]};
}

function send(state, target, command, requestId, payload) {
  if (typeof requestId !== 'string' || requestId === '') return SAME;
  return start(state, target, {}, {command, request_id: requestId, body: {request_id: requestId, payload}});
}

const CONTROL_EVENTS = Object.freeze({
  select(state, target, t, {id}) {
    if (!t.shown.includes(id) || t.selected.includes(id)) return SAME;
    return changed(state, target, {selected: t.selected.concat([id]),  // One time each, in selection order
      refusal: null,  // F6 ends: select
      removed: []});  // F9 ends: select
  },
  unselect(state, target, t, {id}) {
    if (!t.selected.includes(id)) return SAME;
    return changed(state, target, {selected: t.selected.filter(item => item !== id),  // F2 ends: unselect
      refusal: null});  // F6 ends: unselect
  },
  clear: (state, target) => changed(state, target, {
    selected: [],  // F2 ends: clear
    refusal: null,  // F6 ends: clear
    removed: []}),  // F9 ends: clear
  setSynthetic(state, target, t, {value}) {
    if (typeof value !== 'boolean') return SAME;
    return changed(state, target, {synthetic: value,  // F3 ends: setSynthetic false
      refusal: null});  // F6 ends: setSynthetic
  },
  promote: (state, target, t, {requestId}) => send(state, target, 'promote', requestId, {observation_ids: t.selected.slice()}),  // R3: the body is a copy, so a later selection does not change it
  investigate: (state, target, t, {requestId}) => send(state, target, 'investigate', requestId, {include_synthetic: t.synthetic}),
  resend: (state, target, t) => start(state, target, {uncertain: null}, t.uncertain),  // F5 ends: resend
  discardUncertain: (state, target) => changed(state, target, {uncertain: null}),  // R11: nothing is sent; F5 ends: discardUncertain
});

/** The result of one answer for the live region, and the changes of the target. */
function answered(state, target, changes, command, status, {reason = null, id = null} = {}) {
  return {state: withTarget(state, target, changes),
    effects: [{kind: 'result', target, command: command.command, status, reason, id}]};
}

/** An accepted or duplicate receipt. F2 ends for each ID of the body, F3 ends, and the record view opens for the open target only. */
function receipt(state, target, t, changes, status, id) {
  const command = t.in_flight;
  if (command.command === 'promote') {
    const sent = command.body.payload.observation_ids;
    changes.selected = t.selected.filter(item => !sent.includes(item));  // F2 ends: an accepted or duplicate answer to a body that holds the ID
  } else {
    changes.synthetic = false;  // F3 ends: an accepted or duplicate answer
  }
  const result = answered(state, target, changes, command, status, {id});
  if (state.open === target) {
    result.effects.push({kind: 'open', target, view: VIEW[command.command], id,
      synthetic: command.command === 'investigate' && command.body.payload.include_synthetic});
  }
  return result;
}

const ANSWERS = Object.freeze({
  accepted: (state, target, t, {id = null}) => receipt(state, target, t, {
    in_flight: null}, 'accepted', id),  // F4 ends: accepted
  duplicate: (state, target, t, {id = null}) => receipt(state, target, t, {
    in_flight: null}, 'duplicate', id),  // F4 ends: duplicate
  refused: (state, target, t, {reason = null, code = null}) => answered(state, target, {
    in_flight: null,  // F4 ends: refused
    refusal: {reason, code}}, t.in_flight, 'refused', {reason}),
  uncertain: (state, target, t) => answered(state, target, {
    in_flight: null,  // F4 ends: uncertain
    uncertain: t.in_flight}, t.in_flight, 'uncertain'),
});

/** The end of a lease or a withheld read. No F2 ID changes. */
const LEASE_ENDS = Object.freeze({
  withheld: key => (key === 'members'
    ? {shown: null}  // F8 ends: the page is withheld
    : {allowed: false}),  // F7 ends: the read is withheld
  expired: key => (key === 'members'
    ? {shown: null}  // F8 ends: its lease ends
    : {allowed: false}),  // F7 ends: its lease ends
});

const READ_EVENTS = Object.freeze({
  readStarted(state, target, kind, {key}) {
    const next = {...state, next_seq: state.next_seq + 1};
    if (state.open !== target || !KEYS[kind].includes(key)) return {state: next};
    return changed(next, target, {reads: {...targetState(state, target).reads, [key]: next.next_seq}});
  },
  loaded(state, target, kind, {key, seq, data, allowed}) {
    const t = targetState(state, target);
    if (state.open !== target || !KEYS[kind].includes(key) || seq !== t.reads[key]) return SAME;  // R1: only the newest read of the open target
    if (key === 'members') return changed(state, target, applyPage(t, data));
    return changed(state, target, {allowed: Array.isArray(allowed) && allowed.includes(ACTION[kind])});  // F7 starts; F7 ends: a newer answer
  },
  pageOpened(state, target, kind) {
    if (state.open !== target || kind !== 'window') return SAME;
    return changed(state, target, {shown: null});  // F8 ends: another page opens. R2: the selection stays
  },
});

function step(state, event) {
  const {type, target} = event;
  if (type === 'open') {
    if (targetKind(target) === null || state.open === target) return SAME;
    const left = closeOpen(state)?.state ?? state;  // F1 ends for the other target: another view opens
    return {state: {...left, open: target}};
  }
  if (type === 'leave') return closeOpen(state);  // F1 ends: another view opens
  if (type === 'close') return closeOpen(state);  // F1 ends: the screen closes
  if (type === 'localeChanged') return SAME;  // No text of the state depends on the locale.
  const kind = targetKind(target);
  if (kind === null) return SAME;
  if (Object.hasOwn(READ_EVENTS, type)) return READ_EVENTS[type](state, target, kind, event);
  if (Object.hasOwn(LEASE_ENDS, type)) {
    if (state.open !== target || !KEYS[kind].includes(event.key)) return SAME;
    return changed(state, target, LEASE_ENDS[type](event.key));
  }
  const t = targetState(state, target);
  if (Object.hasOwn(CONTROL_EVENTS, type)) return offers(state, target)[type] ? CONTROL_EVENTS[type](state, target, t, event) : SAME;
  if (Object.hasOwn(ANSWERS, type)) {
    if (t.in_flight === null || event.requestId !== t.in_flight.request_id) return SAME;  // Only the request in flight.
    return ANSWERS[type](state, target, t, event);
  }
  return SAME;
}

/** Apply one event. An event that does not apply gives the same state object and no effect. */
export function reduceInvestigation(state, event) {
  const result = event !== null && typeof event === 'object' ? step(state, event) : SAME;
  return result === SAME ? {state, effects: []} : {state: result.state, effects: result.effects ?? []};
}

const plain = value => value !== null && typeof value === 'object' && !Array.isArray(value);
/** The error codes that prove that the command had no effect. */
const DEFINITE = Object.freeze([ERROR.CONFLICT, ERROR.INVALID_REQUEST, ERROR.NOT_FOUND, ERROR.CSRF_REQUIRED, ERROR.CONFIGURATION_REQUIRED]);

/** The answer event of one IC1 or IC2 response, without `target` and `requestId`.
 *
 * A receipt with `status` `recorded` gives `accepted`, and `duplicate` gives `duplicate`; `id` is its `promotion_id` or
 * `investigation_id`. An error with the retry kind `unknown-external-response` (a database failure of a command) gives
 * `uncertain`. Another error with a code of `DEFINITE` gives `refused` with its reason and code. Each other response (a network
 * failure, `unavailable`, `response_too_large`, an unknown code or a receipt without its ID) gives `uncertain`. */
export function investigationEvent(response) {
  if (response?.kind === 'command') {
    const data = plain(response.data) ? response.data : {};
    const id = [data.promotion_id, data.investigation_id].find(value => typeof value === 'string') ?? null;
    if (id !== null && data.status === 'recorded') return {type: 'accepted', id};
    if (id !== null && data.status === 'duplicate') return {type: 'duplicate', id};
    return {type: 'uncertain'};
  }
  const error = plain(response?.error) ? response.error : {};
  if (error.retry_kind === RETRY.UNKNOWN_EXTERNAL_RESPONSE || !DEFINITE.includes(error.code)) return {type: 'uncertain'};
  return {type: 'refused', reason: typeof error.reason === 'string' ? error.reason : null, code: error.code};
}
