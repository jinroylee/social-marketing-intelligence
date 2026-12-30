/** Command and read state of the inbox screen N1. Pure: no DOM, no timer, no transport, no random value.
 *
 * `reduceInbox(state, event)` returns `{state, effects}`. It never changes the given state. The screen performs each effect in order:
 *   - `{kind: 'command', command, target, requestId, body}`: send one NC1, NC2 or NC3. One `requestId` always has the same body.
 *   - `{kind: 'read', read, seq}`: start one read of `items` (each open NR1 page, or NR2) or of `channel` (NR3) with this number.
 *
 * Events:
 *   - `readStarted`: the screen starts a read of its own; the read has the number `state.next_seq` after the event.
 *   - `itemsLoaded {seq, page, data}` (an NR1 body at the page index `page`, or the NR2 body at page 0) and `channelLoaded {seq, data}`.
 *   - `itemsWithheld {page, reason}` and `channelWithheld {reason}`: no value of the read may be shown. `readFailed {read}`: a read failed.
 *   - the controls `submit {command, target, requestId}` (`command` is `markRead`, `markUnread`, `activate`, `disable` or `reissue`;
 *     `target` is an event ID, a delivery ID or null), `resend`, `discardUncertain` and `dismissNotice`.
 *   - the results `accepted {status}`, `duplicate {status}`, `refused {reason, code}`, `conflict {reason, code}` and `uncertain`, each
 *     with `requestId`; `inboxEvent(answer)` makes them from an answer of `api.mjs`.
 *   - `localeChanged`, `focus` and `timer`.
 *
 * The facts are `items` `{pages}`, `channel`, `in_flight`, `uncertain`, `notice`, `receipt`, `last_items_read` (one
 * number for each page index) and `last_channel_read`. `floor` holds the lowest numbers of an items read and of a channel read that
 * can hold the result of each accepted command; it stays after `receipt` ends, because a read that started before the command stays old.
 * `items_gap` and `channel_gap` tell why `items` or `channel` is not set: `loading`, `failed`, `withheld` or `missing`.
 *
 * `offers(state)` is the one rule for the controls, and `controlRows(state)` names the rows `C1`-`C10` of the control table that apply. The reducer
 * ignores a control that `offers` does not give. `focusPlaces` gives the places for the focus after a rebuild.
 */
import {ERROR} from './registry.mjs';

/** The name of the conflict event; the spelling equals an API error code (`tools/registry_literal_exceptions.toml`). */
export const CONFLICT_EVENT = 'conflict';
export const COMMANDS = Object.freeze(['markRead', 'markUnread', 'activate', 'disable', 'reissue']);
export const GAPS = Object.freeze({LOADING: 'loading', FAILED: 'failed', WITHHELD: 'withheld', MISSING: 'missing'});
/** The channel states in which the current version is `active` (rows C6 and C9). */
const VERSION_ACTIVE = Object.freeze(['active', 'configuration_changed', 'blocked']);
const CAN_ACTIVATE = Object.freeze(['not_activated', 'disabled', 'configuration_changed']);
const RECEIPTS = Object.freeze({recorded: 'accepted', unchanged: 'accepted', duplicate: 'duplicate'});
const SAME = Object.freeze({});

const plain = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const put = (state, changes) => ({...state, ...changes});
const list = value => (Array.isArray(value) ? value.filter(plain) : []);

/** The state before the first read. */
export function initialInbox() {
  return {items: null, channel: null, in_flight: null, uncertain: null, notice: null, receipt: null, last_items_read: [], last_channel_read: 0,
    next_seq: 0, floor: {items: 0, channel: 0}, items_gap: GAPS.LOADING, channel_gap: GAPS.LOADING};
}

/** The items that the state holds, in the order of the pages. */
export function shownItems(state) {
  return state.items === null ? [] : state.items.pages.flatMap(data => (plain(data.item) ? [data.item] : list(data.items)));
}

/** The deliveries of `items` (NR2) and of `channel` (NR3). */
function deliveries(state) {
  return [...(state.items === null ? [] : state.items.pages.flatMap(data => list(data.deliveries))), ...list(state.channel?.attention_needed)];
}

/** The rows of the control table that apply. C1, C2 and C3 apply alone. */
export function controlRows(state) {
  if (state.in_flight !== null) return ['C1'];
  if (state.uncertain !== null) return ['C2'];
  if (state.items === null && state.channel === null) return ['C3'];
  const rows = state.items === null ? [] : ['C4'];
  if (state.channel === null) return rows;
  const {state: channel, reason, notification_operator: operator} = state.channel;
  if (operator !== true) return [...rows, 'C8'];
  if (channel === 'not_configured') return [...rows, 'C9'];
  const free = reason === null;
  if (CAN_ACTIVATE.includes(channel) && free) rows.push('C5');
  if (VERSION_ACTIVE.includes(channel)) rows.push('C6');
  if (channel === 'active') rows.push('C7');
  if (!free && (channel === 'blocked' || CAN_ACTIVATE.includes(channel))) rows.push('C10');
  return rows;
}

/** The offered controls: a flag for each control with no target, and the target IDs of the others. */
export function offers(state) {
  const rows = controlRows(state), on = row => rows.includes(row);
  const items = on('C4') ? shownItems(state) : [];
  const read = item => item.attention?.state === 'read';
  const last = state.items?.pages.at(-1);
  return Object.freeze({
    markRead: items.filter(item => !read(item)).map(item => item.event_id), markUnread: items.filter(read).map(item => item.event_id),
    activate: on('C5'), disable: on('C6'),
    reissue: on('C7') ? [...new Set(deliveries(state).filter(row => row.can_reissue === true).map(row => row.delivery_id))] : [],
    resend: on('C2'), discardUncertain: on('C2'), dismissNotice: state.notice !== null || state.receipt !== null,
    loadMore: typeof last?.next_cursor === 'string'});
}

/** Whether `offers` gives one command for one target (null for `activate` and `disable`). */
export function offered(state, command, target) {
  const given = COMMANDS.includes(command) ? offers(state)[command] : false;
  return Array.isArray(given) ? given.includes(target) : given && target === null;
}

function itemsLoaded(state, {seq, page, data}) {
  if (seq < Math.max(state.last_items_read[page] ?? 0, state.floor.items)) return SAME;  // An older read changes nothing.
  const open = state.items?.pages ?? [];
  if (page > open.length) return SAME;  // the page before it is gone
  // Another end of this page moves the start of each later page, so the later pages leave.
  const later = open[page] !== undefined && open[page].next_cursor === data.next_cursor ? open.slice(page + 1) : [];
  const numbers = [...state.last_items_read];
  numbers[page] = seq;
  return {state: put(state, {items: {pages: [...open.slice(0, page), data, ...later]}, last_items_read: numbers, items_gap: null})};
}

function channelLoaded(state, {seq, data}) {
  if (seq < Math.max(state.last_channel_read, state.floor.channel)) return SAME;  // An older read changes nothing.
  return {state: put(state, {channel: data, last_channel_read: seq, channel_gap: null})};
}

/** The pages before the withheld page stay. */
function itemsWithheld(state, {page = 0, reason = GAPS.WITHHELD}) {
  const pages = state.items?.pages.slice(0, page) ?? [];
  return {state: put(state, pages.length > 0 ? {items: {pages}} : {items: null, items_gap: reason})};
}

function readFailed(state, {read}) {  // A failed read ends no fact.
  if (read === 'items') return state.items === null ? {state: put(state, {items_gap: GAPS.FAILED})} : SAME;
  return state.channel === null ? {state: put(state, {channel_gap: GAPS.FAILED})} : SAME;
}

/** NC2 takes its two heads from the newest applied NR3 read. */
function payloadOf(state, command) {
  if (command === 'markRead' || command === 'markUnread') return {state: command === 'markRead' ? 'read' : 'unread'};
  if (command === 'reissue') return {};
  return {action: command, configuration_digest: state.channel.configuration_digest, expected_version: state.channel.version};
}

function send(state, sent) {
  return {state: put(state, {in_flight: sent, notice: null, receipt: null}),
    effects: [{kind: 'command', command: sent.command, target: sent.target, requestId: sent.request_id, body: sent.body}]};
}

function submit(state, {command, target = null, requestId}) {
  if (!offered(state, command, target)) return SAME;  // The reducer ignores a control that is not offered.
  return send(state, {command, target, request_id: requestId, body: {request_id: requestId, payload: payloadOf(state, command)}});
}

/** A result ends `in_flight` and, for the result of a resend, `uncertain`. */
const settled = (state, changes) => put(state, {in_flight: null, uncertain: null, ...changes});

/** One read of each kind follows; their numbers are the two next ones. */
function withReads(state) {
  const items = state.next_seq + 1, channel = state.next_seq + 2;
  return {state: put(state, {next_seq: channel}), floor: {items, channel}, effects: [{kind: 'read', read: 'items', seq: items}, {kind: 'read', read: 'channel', seq: channel}]};
}

function succeeded(state, {status}) {
  const {command, target} = state.in_flight, reads = withReads(state);
  return {state: settled(reads.state, {receipt: {command, target, status, floor: reads.floor}, floor: reads.floor}), effects: reads.effects};
}

const noticeOf = (state, {reason = null, code = null}) => ({command: state.in_flight.command, target: state.in_flight.target, reason, code});

const RESULTS = Object.freeze({
  accepted: succeeded,
  duplicate: succeeded,
  refused: (state, event) => ({state: settled(state, {notice: noticeOf(state, event)})}),
  [CONFLICT_EVENT]: (state, event) => {
    const reads = withReads(state);
    return {state: settled(reads.state, {notice: noticeOf(state, event)}), effects: reads.effects};
  },
  uncertain: state => ({state: put(state, {in_flight: null, uncertain: state.in_flight})}),
});

const EVENTS = Object.freeze({
  readStarted: state => ({state: put(state, {next_seq: state.next_seq + 1})}),
  itemsLoaded,
  itemsWithheld,
  channelLoaded,
  channelWithheld: (state, {reason = GAPS.WITHHELD}) => ({state: put(state, {channel: null, channel_gap: reason})}),
  readFailed,
  submit,
  resend: state => (offers(state).resend ? send(state, state.uncertain) : SAME),  // The same request ID and body.
  discardUncertain: state => (offers(state).discardUncertain ? {state: put(state, {uncertain: null})} : SAME),
  dismissNotice: state => (offers(state).dismissNotice ? {state: put(state, {notice: null, receipt: null})} : SAME),
});

function step(state, event) {
  if (Object.hasOwn(EVENTS, event.type)) return EVENTS[event.type](state, event);
  if (!Object.hasOwn(RESULTS, event.type)) return SAME;  // R6: localeChanged, focus, timer and each other event.
  if (state.in_flight === null || event.requestId !== state.in_flight.request_id) return SAME;  // Only the request in flight.
  return RESULTS[event.type](state, event);
}

/** Apply one event. An event that the state does not offer, or that does not apply, returns the same state object and no effect. */
export function reduceInbox(state, event) {
  const result = step(state, event);
  return result === SAME ? {state, effects: []} : {state: result.state, effects: result.effects ?? []};
}

/** The result event of one command answer of `api.mjs`, without `requestId`.
 *
 * A receipt gives `accepted` (`recorded`, `unchanged`) or `duplicate`. A 409 gives the conflict event. A 400, 403, 404, 413 or 415
 * and a 503 with a reason give `refused`. Each other answer does not prove that the command had no effect and gives `uncertain`. */
export function inboxEvent(answer) {
  if (answer?.kind === 'command') {
    const status = answer.data?.status;
    return typeof status === 'string' && Object.hasOwn(RECEIPTS, status) ? {type: RECEIPTS[status], status} : {type: 'uncertain'};
  }
  const error = plain(answer?.error) ? answer.error : {};
  const reason = typeof error.reason === 'string' ? error.reason : null, code = error.code ?? null;
  if (code === ERROR.CONFLICT) return {type: CONFLICT_EVENT, reason, code};
  const definite = [ERROR.INVALID_REQUEST, ERROR.CSRF_REQUIRED, ERROR.NOT_FOUND].includes(code) || ([ERROR.CONFIGURATION_REQUIRED, ERROR.UNAVAILABLE].includes(code) && reason !== null);
  return definite ? {type: 'refused', reason, code} : {type: 'uncertain'};
}

// Focus -----------------------------------------------------------------------------------------------------------

/** The control that replaces a control after its command. */
const OPPOSITE = Object.freeze({markRead: 'markUnread', markUnread: 'markRead', activate: 'disable', disable: 'activate'});
/** The next place after the action of a control that leaves with it. */
const AFTER = Object.freeze({resend: 'notice', discardUncertain: 'channelHeading', dismissNotice: 'screenHeading'});

/** The places for the focus after a rebuild, first match first. The argument is `{control, target}` of the control before it, and `sent`
 * is true when its command has a receipt. Each place is `{control, target}`, or `{place}` with `notice`, `channelHeading` or
 * `screenHeading`; the last one is always on the screen. A sent `reissue` goes to the notice, also while an older read still offers it. */
export function focusPlaces({control, target = null}, {sent = false} = {}) {
  const places = control === 'reissue' && sent ? [{place: 'notice'}] : [{control, target}];
  if (Object.hasOwn(OPPOSITE, control)) places.push({control: OPPOSITE[control], target});
  if (Object.hasOwn(AFTER, control)) places.push({place: AFTER[control]});
  return [...places, {place: 'notice'}, {place: 'channelHeading'}, {place: 'screenHeading'}];
}
