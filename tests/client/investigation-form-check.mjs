/** Bounded check of the S22 command and selection reducer (contract AC12): each order of the events up to a depth, against a model world.
 *
 * `checkInvestigation(module, {depth, limit, firstOnly})` explores breadth first and returns
 * `{states, transitions, depth, exhausted, seconds, violations, paths, seen, rules, table}`. `limit` is the largest number of
 * transitions; `firstOnly` stops at the first violation (the mutation tests use it). `violations` maps a broken rule to the number of transitions that broke it, `paths` maps it to a shortest list of
 * events, `seen` lists the alphabet labels that occurred, `rules` lists each oracle that a transition or a reached state exercised
 * (R1-R12, `offers`, `no-stuck`, `never-returns`, `stays`), and `table` gives the controls of each offer row with the number of
 * reached target states in that row.
 *
 * World: two windows (`w1` with the member pages [c1, c2] and [c3], `w2` with the one page [c3]), two alerts (`a1` volume and `a2`
 * controversy), three captures and two languages. The body of c2 is the unreadable marker, so c2 is never promotable (E152).
 * `withdrawCapture` withdraws c1. `policyWithdrawn` revokes the window policy and the alert support: each capture is then
 * `permission_denied`, IR3 and IR1 allow no action, a read of a window can be withheld, and a new IC1 gets 409
 * `alert_context_support_unavailable`. Member bodies come from the recorded MR5 answer of `monitoring-values.mjs`.
 * The module under test is the reducer; the checker is its screen. `open` starts the reads of the target (MR5 of the first page and IR3,
 * or IR1); `timerRead` starts one more read of a key (late reads); `pageOpened` opens the other member page. A read shows the owner at
 * its delivery (`loaded`), or at its start (`loadedOlder`); it can fail (`lostRead`), and the newest read of a window key can be
 * withheld after `policyWithdrawn`. `expired` ends the lease of a key. A command reaches the owner and gets its answer, or a definite
 * refusal (`refused`), or it is lost before the owner (`lostRequest`) or after it (`lostResponse`); both give `uncertain`. A late
 * answer (`late(accepted)`, `late(uncertain)`) names the request ID of the last answered command when no command with that ID is in
 * the network. An `open` effect opens a record view, so the screen dispatches `leave`. When F1 ends, the screen closes the freshness
 * views of the target, so its reads leave the network (the order `stale` keeps them). After `close` no event reaches the reducer.
 *
 * The oracle (`oracle`) computes the facts F1-F9 and each effect from the events and the text of AC11. It never reads the reducer
 * state. After each transition the facts and the effects must be equal, and the positive oracle of each rule must hold. In each reached
 * state `offers` must equal the AC11 offer table (first matching row) for each target, and each control that is not offered must change
 * nothing. `ORDERS` are fixed orders that run before the exploration with the same oracle: `limit` reaches row 5 with a page of 21
 * captures, which the exploration with three captures cannot reach; `stale` delivers reads of a view that closed and of an earlier
 * opening; `removedClear`, `removedSelect` and `removedCommand` end F9 in fewer steps than the exploration needs.
 *
 * S24 (AC14): the profile `semantic_shift` (`targets: PROFILES.semantic_shift`) runs the same world with the semantic shift alert `a3`
 * in place of `a2`. `SHIFT_MUTATIONS` holds S-M6, which removes the method from the key grammar; it fails that profile.
 *
 * `MUTATIONS` lists 55 mutations of the reducer source: one for each rule R1-R12, each of the 34 fact ends and each of the 9 offer
 * rows. Each is `{name, kind, from, to}` (`kind` is `rule`, `end` or `row`); `from` occurs one time in the source.
 */
import {createHash} from 'node:crypto';
import {pathToFileURL} from 'node:url';
import {ERROR} from '../../src/smi_review/static/client/registry.mjs';
import {RECORDED} from './monitoring-values.mjs';

const uuid = (group, n) => `00000000-0000-4000-${group}-${String(n).padStart(12, '0')}`;
const requestId = n => uuid('8000', n);
const recordOf = id => id.replace('-8000-', '-9000-');
export const C1 = uuid('a000', 1), C2 = uuid('a000', 2), C3 = uuid('a000', 3);
export const W1 = `window:${uuid('b000', 1)}`, W2 = `window:${uuid('b000', 2)}`;
export const A1 = `alert:volume:${uuid('c000', 1)}`, A2 = `alert:controversy:${uuid('c000', 2)}`;
/** S24 AC14: the semantic shift alert that takes the place of `a2` in the profile `semantic_shift`. */
export const A3 = `alert:semantic_shift:${uuid('c000', 3)}`;
/** The four targets of each profile, in the order windows then alerts. Each profile has the same world and the same values. */
export const PROFILES = Object.freeze({default: Object.freeze([W1, W2, A1, A2]), semantic_shift: Object.freeze([W1, W2, A1, A3])});
const LABEL = {[W1]: 'w1', [W2]: 'w2', [A1]: 'a1', [A2]: 'a2', [A3]: 'a3'};
const KIND = {[W1]: 'window', [W2]: 'window', [A1]: 'alert', [A2]: 'alert', [A3]: 'alert'};
const KEYS = {window: ['members', 'promotions'], alert: ['investigations']};
const ACTIONS = {window: 'promote_captures', alert: 'investigate_alert'};
const LAYOUT = Object.freeze({[W1]: [[C1, C2], [C3]], [W2]: [[C3]]});
const CONTROLS = ['select', 'unselect', 'clear', 'promote', 'setSynthetic', 'investigate', 'resend', 'discardUncertain'];
/** The AC11 offer table, in its order. */
const TABLE = [[], ['resend', 'discardUncertain'], ['select'], ['select', 'unselect', 'clear', 'promote'], ['unselect', 'clear', 'promote'],
  ['unselect', 'clear'], [], ['setSynthetic', 'investigate'], []];
const NEEDS_LEASE = ['select', 'promote', 'setSynthetic', 'investigate'];  // R10
const SUPPORT_LOST = 'alert_context_support_unavailable';
const UNREADABLE = 'monitoring_state_unreadable';

export const ALPHABET = Object.freeze(['open', 'leave', 'close', 'select', 'unselect', 'clear', 'promote', 'setSynthetic', 'investigate',
  'resend', 'discardUncertain', 'timerRead', 'pageOpened', 'expired', 'loaded', 'loadedOlder', 'withheld', 'lostRead', 'accepted',
  'duplicate', 'refused', 'lostRequest', 'lostResponse', 'late(accepted)', 'late(uncertain)', 'withdrawCapture', 'policyWithdrawn',
  'localeChanged']);
// The model owner ------------------------------------------------------------------------------------------------------------

const AVAILABLE = RECORDED.window.data.members.find(member => member.state === 'available');
const GONE = RECORDED.windowLost.data.members.find(member => member.state !== 'available');

/** Whether the owner shows the capture as promotable: available with a readable body. */
const promotableIn = (world, id) => !world.revoked && id !== C2 && !(id === C1 && world.withdrawn);

function member(world, id) {
  if (world.revoked) return {...GONE, observation_id: id, state: 'permission_denied'};
  if (id === C1 && world.withdrawn) return {...GONE, observation_id: id};
  if (id === C2) return {...AVAILABLE, observation_id: id, body: {state: 'unreadable', code: 'monitoring_value_unreadable'}};
  return {...AVAILABLE, observation_id: id};
}

/** The `data` and `allowed_actions` of one read at the owner state `world`. */
function ownerRead(world, layout, target, key, page) {
  if (key === 'members') {
    const ids = layout[target][page];
    return {data: {...RECORDED.window.data, window_id: target.slice(7), members: ids.map(id => member(world, id)), member_count: ids.length,
      next_cursor: null}, allowed: [], promotable: ids.filter(id => promotableIn(world, id)), page: ids};
  }
  const allowed = world.revoked ? [] : [ACTIONS[KIND[target]]];
  if (key === 'promotions') return {data: {window_id: target.slice(7), monitoring_operator: true, promotions: [], promotion_count: 0, next_cursor: null}, allowed};
  return {data: {alert: {method: target.split(':')[1], alert_id: target.split(':')[2], query: 'Aster는 cushion 新作', current_support: 'available'},
    investigations: [], investigation_count: 0, next_cursor: null}, allowed};
}

/** One command at the owner: the saved request first (an exact replay gives `duplicate`), then the alert support of IC1. */
function ownerApply(world, item) {
  const saved = world.saved[item.requestId];
  if (saved !== undefined) return [world, {type: 'duplicate', id: saved}];
  if (item.command === 'investigate' && world.revoked) return [world, {type: 'refused', reason: SUPPORT_LOST, code: ERROR.CONFLICT}];
  const id = recordOf(item.requestId);
  return [{...world, saved: {...world.saved, [item.requestId]: id}}, {type: 'accepted', id}];
}

// The oracle: the facts F1-F9 by the text of AC11 --------------------------------------------------------------------------------

const BLANK = Object.freeze({F2: [], F3: false, F4: null, F5: null, F6: null, F7: false, F8: null, F9: [], reads: {}});
const factsOf = (o, target) => o.targets[target] ?? BLANK;

/** The row of the AC11 offer table that applies: the first matching row. */
function tableRow(f, kind) {
  if (f.F4 !== null) return 1;
  if (f.F5 !== null) return 2;
  if (kind === 'window') {
    const n = f.F2.length;
    if (f.F7 && f.F8 !== null) return n === 0 ? 3 : n <= 19 ? 4 : 5;
    return n >= 1 ? 6 : 7;
  }
  return f.F7 ? 8 : 9;
}
const offeredBy = (o, target) => TABLE[tableRow(factsOf(o, target), KIND[target] ?? 'window') - 1];

/** F1 ends for the open target: F2, F3, F6, F7, F8 and F9 end ("F1 ends"); F4 and F5 stay with their body (R6). The reads that
 * started before belong to no open target (R1). */
function endF1(o) {
  if (o.open === null) return o;
  const f = factsOf(o, o.open);
  return {...o, open: null, targets: {...o.targets, [o.open]: {...f, F2: [], F3: false, F6: null, F7: false, F8: null, F9: [], reads: {}}}};
}

/** One transition of the facts: `{facts, effects, rule, removed}`. `hint` gives, for a member page, the IDs of the page and the
 * promotable IDs, from the model owner. `removed` lists the IDs that an applied page took out of F2. */
function oracle(o, event, hint) {
  const effects = [];
  const same = rule => ({facts: o, effects, rule, removed: []});
  const put = (target, changes) => ({...o, targets: {...o.targets, [target]: {...factsOf(o, target), ...changes}}});
  const {type, target} = event;
  if (type === 'open') {
    if (o.open === target) return same('F1');
    return {facts: {...endF1(o), open: target}, effects, rule: 'F1', removed: []};  // F1 starts; F1 of the other target ends
  }
  if (type === 'leave' || type === 'close') return {facts: endF1(o), effects, rule: 'R6', removed: []};
  if (type === 'localeChanged') return same('R9');
  const f = factsOf(o, target), kind = KIND[target];
  switch (type) {
    case 'readStarted': {
      const next = {...o, next: o.next + 1};
      if (o.open !== target || !KEYS[kind].includes(event.key)) return {facts: next, effects, rule: 'R1', removed: []};
      return {facts: {...next, targets: {...o.targets, [target]: {...f, reads: {...f.reads, [event.key]: next.next}}}}, effects, rule: 'R1', removed: []};
    }
    case 'loaded': {
      // R1: a read answer applies only when it belongs to the open target and has the highest read number of its key.
      if (o.open !== target || f.reads[event.key] !== event.seq) return same('R1');
      if (event.key !== 'members') return {facts: put(target, {F7: event.allowed.includes(ACTIONS[kind])}), effects, rule: 'F7', removed: []};
      // R2: an applied page that does not have a selected ID changes nothing for that ID. F2 ends for an ID that the page shows as not
      // promotable, and F9 starts for it.
      const removed = f.F2.filter(id => hint.page.includes(id) && !hint.promotable.includes(id));
      return {facts: put(target, {F8: hint.promotable, F2: f.F2.filter(id => !removed.includes(id)), F9: removed.length ? [...f.F9, ...removed] : f.F9}),
        effects, rule: 'R2', removed};
    }
    case 'withheld': case 'expired':
      // R10: a withheld or expired read changes no F2 ID; F8 or F7 ends.
      if (o.open !== target || !KEYS[kind].includes(event.key)) return same('R10');
      return {facts: put(target, event.key === 'members' ? {F8: null} : {F7: false}), effects, rule: 'R10', removed: []};
    case 'pageOpened':
      if (o.open !== target || kind !== 'window') return same('R2');
      return {facts: put(target, {F8: null}), effects, rule: 'R2', removed: []};  // F8 ends; R2: the selection stays
    default: break;
  }
  if (CONTROLS.includes(type)) {
    // The reducer ignores an event of a control that the table does not offer.
    if (!offeredBy(o, target).includes(type)) return same(f.F4 !== null || f.F5 !== null ? 'R4' : 'offers');
    const command = (name, payload) => {
      const sent = {command: name, request_id: event.requestId, body: {request_id: event.requestId, payload}};
      effects.push({kind: 'command', target, command: name, requestId: event.requestId, body: sent.body});
      return put(target, {F4: sent, F6: null, F9: []});  // F4 starts; F6 and F9 end: a command starts
    };
    switch (type) {
      case 'select':
        if (!f.F8.includes(event.id) || f.F2.includes(event.id)) return same('R2');
        return {facts: put(target, {F2: [...f.F2, event.id], F6: null, F9: []}), effects, rule: 'R2', removed: []};
      case 'unselect':
        if (!f.F2.includes(event.id)) return same('R2');
        return {facts: put(target, {F2: f.F2.filter(id => id !== event.id), F6: null}), effects, rule: 'R2', removed: []};
      case 'clear': return {facts: put(target, {F2: [], F6: null, F9: []}), effects, rule: 'R2', removed: []};
      case 'setSynthetic':
        if (typeof event.value !== 'boolean') return same('F3');
        return {facts: put(target, {F3: event.value, F6: null}), effects, rule: 'F3', removed: []};
      // R3: `promote` sends the selected IDs in selection order; `investigate` sends F3.
      case 'promote': return {facts: command('promote', {observation_ids: f.F2}), effects, rule: 'R3', removed: []};
      case 'investigate': return {facts: command('investigate', {include_synthetic: f.F3}), effects, rule: 'R3', removed: []};
      case 'resend': {  // R5: the same request ID and the same body; F5 ends and F4 starts again.
        effects.push({kind: 'command', target, command: f.F5.command, requestId: f.F5.request_id, body: f.F5.body});
        return {facts: put(target, {F4: f.F5, F5: null, F6: null, F9: []}), effects, rule: 'R5', removed: []};
      }
      case 'discardUncertain': return {facts: put(target, {F5: null}), effects, rule: 'R11', removed: []};  // R11: nothing is sent
      default: break;
    }
  }
  if (['accepted', 'duplicate', 'refused', 'uncertain'].includes(type)) {
    // R8: each answer gives one result; an answer with another request ID than F4 changes nothing.
    if (f.F4 === null || f.F4.request_id !== event.requestId) return same('R8');
    const sent = f.F4, rule = o.open === target ? 'R8' : 'R7';
    const result = (status, reason = null, id = null) => effects.push({kind: 'result', target, command: sent.command, status, reason, id});
    if (type === 'refused') {
      result('refused', event.reason ?? null);
      return {facts: put(target, {F4: null, F6: {reason: event.reason ?? null, code: event.code ?? null}}), effects, rule, removed: []};
    }
    if (type === 'uncertain') {
      result('uncertain');
      return {facts: put(target, {F4: null, F5: sent}), effects, rule, removed: []};
    }
    result(type, null, event.id);
    // F2 ends for each ID of the body; F3 ends. R7: only an answer for the open target opens the record view.
    const changes = sent.command === 'promote' ? {F2: f.F2.filter(id => !sent.body.payload.observation_ids.includes(id))} : {F3: false};
    if (o.open === target) {
      effects.push({kind: 'open', target, view: sent.command === 'promote' ? 'promotion' : 'investigation', id: event.id,
        synthetic: sent.command === 'investigate' && sent.body.payload.include_synthetic});
    }
    return {facts: put(target, {F4: null, ...changes}), effects, rule, removed: []};
  }
  return same('R9');
}

// The comparison ----------------------------------------------------------------------------------------------------------

/** A JSON text with the keys of each object in order, so that two values with the same content give the same text. */
function canon(value) {
  if (Array.isArray(value)) return `[${value.map(canon).join(',')}]`;
  if (value !== null && typeof value === 'object') return `{${Object.keys(value).sort().map(key => `${JSON.stringify(key)}:${canon(value[key])}`).join(',')}}`;
  return JSON.stringify(value ?? null);
}
const VIEW = {F2: t => t.selected, F3: t => t.synthetic, F4: t => t.in_flight, F5: t => t.uncertain, F6: t => t.refusal, F7: t => t.allowed,
  F8: t => t.shown, F9: t => t.removed, reads: t => t.reads};
const FACT_RULES = {F2: 'R2, F2 ends', F3: 'F3 ends', F4: 'R4, F4 ends', F5: 'R5, R6, F5 ends', F6: 'F6 ends', F7: 'R10, F7 ends',
  F8: 'R10, F8 ends', F9: 'F9 ends', reads: 'R1 (read numbers)'};
const BLANK_STATE = {selected: [], synthetic: false, in_flight: null, uncertain: null, refusal: null, allowed: false, shown: null, removed: [], reads: {}};

/** R12: each value of the state is an ID, a code, a flag or a number. */
const ID_TEXT = /^(?:(?:window:|alert:(?:volume|controversy|semantic_shift):)?[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}|[a-z][a-z0-9_]{0,79})$/;
function sourceFree(value) {
  if (value === null || typeof value === 'boolean' || Number.isSafeInteger(value)) return true;
  if (typeof value === 'string') return ID_TEXT.test(value);
  if (typeof value !== 'object') return false;
  return Object.keys(value).every(key => ID_TEXT.test(key) || /^\d+$/.test(key)) && Object.values(value).every(sourceFree);
}

const freeze = value => {
  if (value !== null && typeof value === 'object' && !Object.isFrozen(value)) { Object.freeze(value); for (const item of Object.values(value)) freeze(item); }
  return value;
};

// Fixed orders ------------------------------------------------------------------------------------------------------------

const MANY = Array.from({length: 21}, (_, i) => uuid('d000', i + 1));
const REMOVE = ['select:0', 'select:0', 'withdrawCapture', 'timerRead:0', 'loaded:0'];
/** `name:n` is the move `name` number `n` of a state, from 0. Each order runs from its start with its layout. */
export const ORDERS = Object.freeze({
  // E77: 20 selected IDs reach row 5; the 21st `select` is not offered and changes nothing. Then promote with all 20 IDs in order.
  limit: {start: W1, layout: {[W1]: [MANY], [W2]: [[C3]]}, steps: [...Array(20).fill('select:0'), 'unselect:19', 'select:0', 'promote', 'accepted']},
  // R1: the reads of a view that closed stay in the network. A read of a target that is not open, and a read that started before the
  // target opened again, change nothing.
  stale: {start: W1, layout: LAYOUT, stale: true, steps: ['timerRead:0', 'open', 'loaded:0', 'leave', 'loaded:0', 'open:1', 'loaded:0', 'loaded:0']},
  // F9 starts when an applied page removes a selected ID; `clear`, `select` and a command start end it.
  removedClear: {start: W1, layout: {[W1]: [[C1, C3]], [W2]: [[C3]]}, steps: [...REMOVE, 'clear']},
  removedSelect: {start: W1, layout: {[W1]: [[C1, C3]], [W2]: [[C3]]}, steps: ['select:0', ...REMOVE.slice(2), 'select:0']},
  removedCommand: {start: W1, layout: {[W1]: [[C1, C3]], [W2]: [[C3]]}, steps: [...REMOVE, 'promote', 'lostRequest', 'resend']},
});

// The mutations --------------------------------------------------------------------------------------------------------------

const rule = (name, from, to) => Object.freeze({name, kind: 'rule', from, to});
const end = (name, from, to) => Object.freeze({name, kind: 'end', from, to});
const row = (name, from, to) => Object.freeze({name, kind: 'row', from, to});
/** One mutation of the reducer source for each rule R1-R12, each of the 34 fact ends of AC11 and each of the 9 offer rows. */
export const MUTATIONS = Object.freeze([
  rule('R1', 'seq !== t.reads[key]) return SAME;  // R1', 'seq > t.reads[key]) return SAME;  // R1'),
  rule('R2', 'const kept = t.selected.filter(id => !blocked.includes(id));',
    'const kept = t.selected.filter(id => !blocked.includes(id) && members.some(member => member.observation_id === id));'),
  rule('R3', '{observation_ids: t.selected.slice()}),  // R3', '{observation_ids: t.selected.slice().reverse()}),  // R3'),
  rule('R4', 'if (t.uncertain !== null) return 2;', 'if (t.uncertain !== null && !t.allowed) return 2;'),
  rule('R5', '{uncertain: null}, t.uncertain),', "{uncertain: null}, {...t.uncertain, body: {...t.uncertain.body, request_id: 'again'}}),"),
  rule('R6', 'reads: NO_READS});  // R1', 'reads: NO_READS, uncertain: null});  // R1'),
  rule('R7', 'if (state.open === target) {', 'if (state.open === target || true) {'),
  rule('R8', 'if (t.in_flight === null || event.requestId !== t.in_flight.request_id) return SAME;', 'if (t.in_flight === null) return SAME;'),
  rule('R9', "if (type === 'localeChanged') return SAME;", "if (type === 'localeChanged') return closeOpen(state);"),
  rule('R10', '? {shown: null}  // F8 ends: the page is withheld', '? {shown: null, selected: []}  // F8 ends: the page is withheld'),
  rule('R11', 'changed(state, target, {uncertain: null}),', 'changed(state, target, {uncertain: null, selected: []}),'),
  rule('R12', 'return {shown: members.filter(promotable).map(member => member.observation_id), selected: kept,',
    'return {shown: members.filter(promotable).map(member => member.observation_id), text: members.map(member => member.body?.text ?? null), selected: kept,'),
  end('F1: another view opens', "if (type === 'leave') return closeOpen(state);", "if (type === 'leave') return SAME;"),
  end('F1: the screen closes', "if (type === 'close') return closeOpen(state);", "if (type === 'close') return SAME;"),
  end('F2: unselect', 'selected: t.selected.filter(item => item !== id),', 'selected: t.selected,'),
  end('F2: clear', '    selected: [],  // F2 ends: clear\n', ''),
  end('F2: an applied page shows the ID as not promotable', 'const kept = t.selected.filter(id => !blocked.includes(id));', 'const kept = t.selected;'),
  end('F2: an accepted or duplicate answer to a body that holds the ID', 'changes.selected = t.selected.filter(item => !sent.includes(item));',
    'changes.selected = t.selected;'),
  end('F2: F1 ends', '    selected: [],  // F2 ends: F1 ends\n', ''),
  end('F3: setSynthetic false', '{synthetic: value,', '{synthetic: t.synthetic || value,'),
  end('F3: an accepted or duplicate answer', 'changes.synthetic = false;', 'changes.synthetic = t.synthetic;'),
  end('F3: F1 ends', '    synthetic: false,  // F3 ends: F1 ends\n', ''),
  end('F4: accepted', "in_flight: null}, 'accepted', id),", "in_flight: t.in_flight}, 'accepted', id),"),
  end('F4: duplicate', "in_flight: null}, 'duplicate', id),", "in_flight: t.in_flight}, 'duplicate', id),"),
  end('F4: refused', 'in_flight: null,  // F4 ends: refused', 'in_flight: t.in_flight,  // F4 ends: refused'),
  end('F4: uncertain', 'in_flight: null,  // F4 ends: uncertain', 'in_flight: t.in_flight,  // F4 ends: uncertain'),
  end('F5: resend', 'start(state, target, {uncertain: null}, t.uncertain),', 'start(state, target, {}, t.uncertain),'),
  end('F5: discardUncertain', 'changed(state, target, {uncertain: null}),', 'changed(state, target, {}),'),
  end('F6: a command starts', '    refusal: null,  // F6 ends: a command starts\n', ''),
  end('F6: select', '      refusal: null,  // F6 ends: select\n', ''),
  end('F6: unselect', 'refusal: null});  // F6 ends: unselect', '});'),
  end('F6: clear', '    refusal: null,  // F6 ends: clear\n', ''),
  end('F6: setSynthetic', 'refusal: null});  // F6 ends: setSynthetic', '});'),
  end('F6: F1 ends', '    refusal: null,  // F6 ends: F1 ends\n', ''),
  end('F7: a newer applied answer that does not allow it', '{allowed: Array.isArray(allowed) && allowed.includes(ACTION[kind])}',
    '{allowed: t.allowed || Array.isArray(allowed) && allowed.includes(ACTION[kind])}'),
  end('F7: the read is withheld', ': {allowed: false}),  // F7 ends: the read is withheld', ': {}),'),
  end('F7: its lease ends', ': {allowed: false}),  // F7 ends: its lease ends', ': {}),'),
  end('F7: F1 ends', '    allowed: false,  // F7 ends: F1 ends\n', ''),
  end('F8: the page is withheld', '? {shown: null}  // F8 ends: the page is withheld', '? {}'),
  end('F8: its lease ends', '? {shown: null}  // F8 ends: its lease ends', '? {}'),
  end('F8: another page opens', 'return changed(state, target, {shown: null});  // F8 ends: another page opens. R2: the selection stays',
    'return SAME;'),
  end('F8: F1 ends', '    shown: null,  // F8 ends: F1 ends\n', ''),
  end('F9: a command starts', 'removed: []}),  // F9 ends: a command starts', '}),'),
  end('F9: select', 'removed: []});  // F9 ends: select', '});'),
  end('F9: clear', 'removed: []}),  // F9 ends: clear', '}),'),
  end('F9: F1 ends', '    removed: [],  // F9 ends: F1 ends\n', ''),
  row('row 1', '[],  // row 1: F4', "['discardUncertain'],  // row 1: F4"),
  row('row 2', "['resend', 'discardUncertain'],  // row 2", "['resend'],  // row 2"),
  row('row 3', "['select'],  // row 3", '[],  // row 3'),
  row('row 4', "['select', 'unselect', 'clear', 'promote'],  // row 4", "['select', 'unselect', 'clear'],  // row 4"),
  row('row 5', "['unselect', 'clear', 'promote'],  // row 5", "['select', 'unselect', 'clear', 'promote'],  // row 5"),
  row('row 6', "['unselect', 'clear'],  // row 6", "['unselect'],  // row 6"),
  row('row 7', '[],  // row 7', "['clear'],  // row 7"),
  row('row 8', "['setSynthetic', 'investigate'],  // row 8", "['investigate'],  // row 8"),
  row('row 9', '[],  // row 9', "['setSynthetic'],  // row 9"),
]);

/** S24 AC14: one mutation of the target key grammar; it fails the profile `semantic_shift`. */
export const SHIFT_MUTATIONS = Object.freeze([
  Object.freeze({name: 'S-M6', kind: 'method', from: '^alert:(volume|controversy|semantic_shift):', to: '^alert:(volume|controversy):'}),
]);

// The checker --------------------------------------------------------------------------------------------------------------

export function checkInvestigation(module, {depth = 8, limit = 3_000_000, firstOnly = false, targets = PROFILES.default} = {}) {
  const {reduceInvestigation, initialInvestigation, offers, offerRow} = module;
  const TARGETS = targets, [w1, w2, a1, a2] = targets;
  const SIBLING = {[w1]: w2, [w2]: w1, [a1]: a2, [a2]: a1};
  const started = process.hrtime.bigint();
  const violations = {}, paths = {}, seen = new Set(), rules = new Set(), table = {};
  let transitions = 0;

  /** Dispatch one event to the reducer and to the oracle, compare, check the rules of the event and perform the effects. */
  function dispatch(w, event, name, hint = null) {
    seen.add(name);
    const before = w.st, known = w.facts;
    const {state, effects} = reduceInvestigation(before, event);
    freeze(state);
    const expected = oracle(known, event, hint);
    rules.add(expected.rule);
    w.st = state;
    w.facts = expected.facts;
    const fail = text => { w.broken ??= text; };
    if (state.open !== expected.facts.open) fail(`${expected.rule}: F1 differs after ${name}`);
    if (state.next_seq !== expected.facts.next) fail(`R1: the read number differs after ${name}`);
    for (const target of new Set([...Object.keys(state.targets), ...Object.keys(expected.facts.targets)])) {
      const got = state.targets[target] ?? BLANK_STATE, want = factsOf(expected.facts, target);
      const fact = Object.keys(VIEW).find(key => canon(VIEW[key](got)) !== canon(want[key]));
      if (fact !== undefined) fail(`${target === event.target || !event.target ? expected.rule : 'R7'}: ${fact} (${FACT_RULES[fact]}) differs after ${name}`);
    }
    if (canon(effects) !== canon(expected.effects)) fail(`${expected.rule}: the effects differ after ${name}`);
    if (expected.facts === known && (state !== before || effects.length > 0)) fail(`${expected.rule}: ${name} changed the state`);
    checkRules(w, event, before, known, state, effects, expected, hint);
    for (const effect of effects) {
      if (effect.kind === 'command') w.net = [...w.net, {kind: 'command', target: effect.target, command: effect.command, requestId: effect.requestId, body: effect.body}];
    }
    if (effects.some(effect => effect.kind === 'open')) dispatch(w, {type: 'leave'}, 'leave');  // the record view opens
    // The screen closes the freshness views of a target when its view closes, so their reads end (`ORDERS.stale` keeps them).
    if (['leave', 'close', 'open'].includes(event.type) && !w.stale) w.net = w.net.filter(item => item.kind !== 'read' || item.target === w.facts.open);
  }

  /** The positive oracle of each rule that the event exercises, from the text of AC11. */
  function checkRules(w, event, before, known, state, effects, expected, hint) {
    const fail = text => { w.broken ??= text; };
    const {type, target} = event;
    const was = before.targets[target], now = state.targets[target];
    const commands = effects.filter(effect => effect.kind === 'command');
    if (type === 'loaded' && expected.facts === known) {
      rules.add('R1');
      if (state !== before) fail('R1: a read of another target or an older read of its key applied');
    }
    if (type === 'pageOpened' && expected.facts !== known) {
      rules.add('R2');
      if (canon(now?.selected) !== canon(was?.selected)) fail('R2: the selection changed when another member page opened');
    }
    if ((type === 'promote' || type === 'investigate') && commands.length > 0) {
      rules.add('R3');
      const payload = commands[0].body.payload;
      const wanted = type === 'promote' ? {observation_ids: factsOf(known, target).F2} : {include_synthetic: factsOf(known, target).F3};
      if (commands[0].requestId !== event.requestId || canon(payload) !== canon(wanted)) fail('R3: the command does not send its new request ID and body');
    }
    for (const command of commands) {
      const f = factsOf(known, command.target);
      // Exemption (R5): `resend` starts F4 again with the request of F5.
      if (type === 'resend') continue;
      rules.add('R4');
      if (f.F4 !== null || f.F5 !== null) fail('R4: a new command started while F4 or F5 holds');
    }
    if (type === 'resend' && commands.length > 0) {
      rules.add('R5');
      const f5 = factsOf(known, target).F5;
      if (commands[0].requestId !== f5.request_id || canon(commands[0].body) !== canon(f5.body)) fail('R5: resend changed the request ID or the body');
    }
    if (type === 'leave' || type === 'close' || type === 'open') {
      rules.add('R6');
      for (const key of TARGETS) {
        const a = before.targets[key], b = state.targets[key];
        if (canon([a?.in_flight ?? null, a?.uncertain ?? null]) !== canon([b?.in_flight ?? null, b?.uncertain ?? null])) fail('R6: F4 or F5 changed when F1 ended');
      }
    }
    if (['accepted', 'duplicate', 'refused', 'uncertain'].includes(type) && expected.facts !== known && before.open !== target) {
      rules.add('R7');
      if (effects.some(effect => effect.kind === 'open')) fail('R7: an answer of a target that is not open opened a view');
      if (Object.keys(state.targets).some(key => key !== target && state.targets[key] !== before.targets[key])) fail('R7: an answer changed another target');
      if (!effects.some(effect => effect.kind === 'result' && effect.target === target)) fail('R7: the result does not name its target');
    }
    if (['accepted', 'duplicate', 'refused', 'uncertain'].includes(type) && expected.facts === known) {
      rules.add('R8');
      if (state !== before || effects.length > 0) fail('R8: a second answer with the same request ID changed the state');
    }
    if ((type === 'withheld' || type === 'expired') && expected.facts !== known) {
      rules.add('R10');
      const offer = offers(state, target);
      if (canon(now?.selected) !== canon(was?.selected)) fail('R10: a withheld or expired read changed F2');
      if (NEEDS_LEASE.some(control => offer[control])) fail('R10: a control that needs F7 or F8 stays offered');
    }
    if (type === 'discardUncertain' && expected.facts !== known) {
      rules.add('R11');
      if (commands.length > 0 || canon(now?.selected) !== canon(was?.selected)) fail('R11: discardUncertain sent a command or removed an F2 ID');
    }
    // The never-returns oracle: an ID that F2 lost by an applied page returns only by `select`.
    rules.add('never-returns');
    const lost = {...w.lost};
    if (expected.removed.length > 0) lost[target] = [...new Set([...(lost[target] ?? []), ...expected.removed])].sort();
    if (type === 'select' && expected.facts !== known) lost[target] = (lost[target] ?? []).filter(id => id !== event.id);
    for (const key of Object.keys(lost)) {
      if (lost[key].length === 0) delete lost[key];
      else if ((state.targets[key]?.selected ?? []).some(id => lost[key].includes(id))) fail('never-returns: an ID that an applied page removed came back without select');
    }
    w.lost = lost;
    // The stays oracle: a selected ID that no applied page has had since its `select` stays in F2 until unselect, clear, an accepted
    // or duplicate answer to a body that holds the ID, or the end of F1.
    rules.add('stays');
    const untouched = {...w.untouched};
    if (type === 'select' && expected.facts !== known) untouched[target] = [...(untouched[target] ?? []), event.id].sort();
    if (type === 'loaded' && event.key === 'members' && expected.facts !== known) untouched[target] = (untouched[target] ?? []).filter(id => !hint.page.includes(id));
    for (const key of Object.keys(untouched)) {
      const kept = [];
      for (const id of untouched[key]) {
        if ((state.targets[key]?.selected ?? []).includes(id)) { kept.push(id); continue; }
        const sent = factsOf(known, key).F4?.body.payload.observation_ids ?? [];
        const ended = key === target && (type === 'unselect' && event.id === id || type === 'clear'
          || ['accepted', 'duplicate'].includes(type) && sent.includes(id))
          || known.open === key && (type === 'leave' || type === 'close' || type === 'open' && target !== key);
        if (!ended) fail('stays: a selected ID that no applied page has left F2');
      }
      if (kept.length === 0) delete untouched[key]; else untouched[key] = kept;
    }
    w.untouched = untouched;
  }

  /** The checks of one reached state. */
  function inspect(w) {
    if (!sourceFree(w.st)) return 'R12: the state holds a value that is not an ID, a code, a flag or a number';
    rules.add('R12');
    for (const target of TARGETS) {
      const f = factsOf(w.facts, target), row = tableRow(f, KIND[target]), got = offers(w.st, target);
      table[row] = (table[row] ?? 0) + 1;
      rules.add('offers');
      if (offerRow(w.st, target) !== row) return `offers: row ${offerRow(w.st, target)} instead of row ${row} for ${LABEL[target]}`;
      for (const control of CONTROLS) {
        if (got[control] !== TABLE[row - 1].includes(control)) return `${row <= 2 ? 'R4' : 'offers'}: ${control} is ${got[control] ? '' : 'not '}offered in row ${row}`;
        if (got[control]) continue;
        const extra = {select: {id: (f.F8 ?? []).find(id => !f.F2.includes(id)) ?? C1}, unselect: {id: f.F2[0] ?? C1},
          setSynthetic: {value: !f.F3}}[control] ?? {requestId: requestId(999)};
        const probe = reduceInvestigation(w.st, {type: control, target, ...extra});
        if (probe.state !== w.st || probe.effects.length > 0) return `${row <= 2 ? 'R4' : 'offers'}: ${control} is not offered in row ${row} and changed the state`;
      }
      const selected = w.st.targets[target]?.selected ?? [];
      rules.add('R2');
      if (selected.length > 20 || new Set(selected).size !== selected.length) return 'R2: the selection has more than 20 IDs or an ID two times';
      if (w.closed) continue;  // Exemption (R6): after `close` no event reaches the reducer, so F4 and F5 stay as R6 says.
      rules.add('no-stuck');
      if (f.F4 !== null && !w.net.some(item => item.kind === 'command' && item.requestId === f.F4.request_id)) return 'no-stuck: F4 has no request in the network';
      if (f.F5 !== null && !got.discardUncertain) return 'no-stuck: F5 offers no discardUncertain';
    }
    for (const locale of ['ko', 'en']) {
      const probe = reduceInvestigation(w.st, {type: 'localeChanged', locale});
      if (probe.state !== w.st || probe.effects.length > 0) return 'R9: a language change changed the state';
    }
    rules.add('R9');
    seen.add('localeChanged');
    return null;
  }

  function startRead(w, target, key, name = 'timerRead') {
    dispatch(w, {type: 'readStarted', target, key}, name);
    w.net = [...w.net, {kind: 'read', target, key, seq: w.facts.next, page: w.page[target] ?? 0, from: w.world}];
  }

  function openView(w, target, name = 'open') {
    dispatch(w, {type: 'open', target}, name);
    w.page = {...w.page, [target]: 0};
    for (const key of KEYS[KIND[target]]) startRead(w, target, key, name);
  }

  function deliverRead(w, item, world, name) {
    const answer = ownerRead(world, w.layout, item.target, item.key, item.page);
    dispatch(w, {type: 'loaded', target: item.target, key: item.key, seq: item.seq, data: answer.data, allowed: answer.allowed}, name, answer);
  }

  function answer(w, item, reply, name) {
    dispatch(w, {...reply, target: item.target, requestId: item.requestId}, name);
    w.last = {target: item.target, requestId: item.requestId, id: recordOf(item.requestId)};
  }

  function moves(w) {
    if (w.closed) return [];
    const out = [];
    const add = (name, make) => out.push([name, make]);
    const {open} = w.facts;
    if (open === null) {
      for (const target of TARGETS) add('open', next => openView(next, target));
    } else {
      const kind = KIND[open], f = factsOf(w.facts, open), offered = offeredBy(w.facts, open);
      add('open', next => openView(next, SIBLING[open]));
      add('leave', next => dispatch(next, {type: 'leave'}, 'leave'));
      add('close', next => { dispatch(next, {type: 'close'}, 'close'); next.closed = true; });
      const control = (name, extra = {}) => add(name, next => dispatch(next, {type: name, target: open, ...extra}, name));
      if (offered.includes('select')) for (const id of f.F8) if (!f.F2.includes(id)) control('select', {id});
      if (offered.includes('unselect')) for (const id of f.F2) control('unselect', {id});
      if (offered.includes('clear')) control('clear');
      if (offered.includes('setSynthetic')) control('setSynthetic', {value: !f.F3});
      for (const name of ['promote', 'investigate']) {
        if (offered.includes(name)) add(name, next => { next.ids += 1; dispatch(next, {type: name, target: open, requestId: requestId(next.ids)}, name); });
      }
      if (offered.includes('resend')) control('resend');
      if (offered.includes('discardUncertain')) control('discardUncertain');
      for (const key of KEYS[kind]) {
        const most = key === 'promotions' ? 1 : 2;  // late reads of MR5 and IR1; one IR3 read is enough for F7
        if (w.net.filter(item => item.kind === 'read' && item.target === open && item.key === key).length < most) add('timerRead', next => startRead(next, open, key));
      }
      if (kind === 'window' && w.layout[open].length > 1) {
        add('pageOpened', next => {
          dispatch(next, {type: 'pageOpened', target: open}, 'pageOpened');
          next.page = {...next.page, [open]: 1 - (next.page[open] ?? 0)};
          startRead(next, open, 'members', 'pageOpened');
        });
      }
      if (f.F8 !== null) add('expired', next => dispatch(next, {type: 'expired', target: open, key: 'members'}, 'expired'));
      if (f.F7) add('expired', next => dispatch(next, {type: 'expired', target: open, key: KEYS[kind].at(-1)}, 'expired'));
    }
    if (!w.world.withdrawn) add('withdrawCapture', next => { seen.add('withdrawCapture'); next.world = {...next.world, withdrawn: true}; });
    if (!w.world.revoked) add('policyWithdrawn', next => { seen.add('policyWithdrawn'); next.world = {...next.world, revoked: true}; });
    w.net.forEach((item, index) => {
      const take = next => { next.net = next.net.filter((_, i) => i !== index); };
      if (item.kind === 'read') {
        add('loaded', next => { take(next); deliverRead(next, item, next.world, 'loaded'); });
        if (item.from.withdrawn !== w.world.withdrawn || item.from.revoked !== w.world.revoked) {
          add('loadedOlder', next => { take(next); deliverRead(next, item, item.from, 'loadedOlder'); });
        }
        add('lostRead', next => { seen.add('lostRead'); take(next); });
        // Freshness withholds only the newest read of the open view.
        if (w.world.revoked && KIND[item.target] === 'window' && open === item.target && factsOf(w.facts, open).reads[item.key] === item.seq) {
          add('withheld', next => { take(next); dispatch(next, {type: 'withheld', target: item.target, key: item.key}, 'withheld'); });
        }
        return;
      }
      const [world, reply] = ownerApply(w.world, item);
      add(reply.type, next => { take(next); next.world = world; answer(next, item, reply, reply.type); });
      add('refused', next => { take(next); answer(next, item, {type: 'refused', reason: UNREADABLE, code: ERROR.CONFLICT}, 'refused'); });
      add('lostRequest', next => { take(next); answer(next, item, {type: 'uncertain'}, 'lostRequest'); });
      if (world !== w.world) add('lostResponse', next => { take(next); next.world = world; answer(next, item, {type: 'uncertain'}, 'lostResponse'); });
    });
    const {last} = w;
    if (last !== null && !w.net.some(item => item.kind === 'command' && item.requestId === last.requestId)) {
      add('late(accepted)', next => dispatch(next, {type: 'accepted', target: last.target, requestId: last.requestId, id: last.id}, 'late(accepted)'));
      add('late(uncertain)', next => dispatch(next, {type: 'uncertain', target: last.target, requestId: last.requestId}, 'late(uncertain)'));
    }
    return out;
  }

  /** A start: the view of `target` is open and its first reads applied. */
  function start(target, layout = LAYOUT, stale = false) {
    const w = {st: freeze(initialInvestigation()), facts: {open: null, next: 0, targets: {}}, world: {withdrawn: false, revoked: false, saved: {}},
      layout, stale, net: [], page: {}, ids: 0, last: null, lost: {}, untouched: {}, closed: false, broken: null, trail: null};
    openView(w, target, 'start');
    for (const item of w.net) deliverRead(w, item, w.world, 'start');
    w.net = [];
    return w;
  }

  /** The key of a world: request IDs, record IDs and read numbers by their order only. */
  function keyOf(w) {
    const numbers = new Set();
    const net = w.net.map(item => (item.kind === 'read' ? {target: item.target, key: item.key, seq: item.seq, page: item.page, from: [item.from.withdrawn, item.from.revoked]}
      : {target: item.target, requestId: item.requestId}));
    const text = JSON.stringify([w.st, w.world.withdrawn, w.world.revoked, Object.entries(w.world.saved).sort(), net, w.page[w.facts.open] ?? 0, w.last,
      w.lost, w.untouched, w.closed], (key, value) => {
      if (typeof value === 'number' && ['next_seq', 'members', 'promotions', 'investigations', 'seq'].includes(key)) { numbers.add(value); return `#${value}`; }
      return value;
    });
    const order = [...numbers].sort((a, b) => a - b);
    const ids = new Map();
    return text.replace(/"#(\d+)"/g, (_, n) => String(order.indexOf(Number(n))))
      .replace(/00000000-0000-4000-[89]000-(\d{12})/g, (_, n) => { if (!ids.has(n)) ids.set(n, ids.size); return `id${ids.get(n)}`; });
  }

  const visited = Array.from({length: 16}, () => new Set());
  let states = 0;
  const report = (text, w, name) => {
    violations[text] = (violations[text] ?? 0) + 1;
    if (text in paths) return;
    const path = [name];
    for (let at = w?.trail ?? null; at !== null; at = at.from) path.unshift(at.name);
    paths[text] = path;
  };
  const enter = w => {
    const key = createHash('sha1').update(keyOf(w)).digest('latin1').slice(0, 12);
    const shard = visited[key.charCodeAt(0) & 15];
    if (shard.has(key)) return false;
    shard.add(key);
    states += 1;
    return true;
  };
  const done = (level, exhausted) => ({states, transitions, depth: level, exhausted, seconds: Number(process.hrtime.bigint() - started) / 1e9,
    violations, paths, seen: [...seen].sort(), rules: [...rules].sort(),
    table: Object.fromEntries(TABLE.map((controls, index) => [`row ${index + 1}`, {controls, states: table[index + 1] ?? 0}]))});

  for (const [order, {start: target, layout, stale, steps}] of Object.entries(ORDERS)) {
    let w = start(target, layout, stale);
    for (const step of steps) {
      const [name, at = '0'] = step.split(':');
      const make = moves(w).filter(move => move[0] === name)[Number(at)]?.[1];
      const next = {...w, broken: make === undefined ? `order ${order}: ${step} is not possible` : null, trail: {name: step, from: w.trail}};
      make?.(next);
      transitions += 1;
      const text = next.broken ?? inspect(next);
      if (text) {
        report(text, w, step);
        if (firstOnly) return done(0, false);
        break;
      }
      w = next;
    }
  }
  let frontier = [start(W1), start(A1)];
  for (const w of frontier) {
    enter(w);
    const text = w.broken ?? inspect(w);
    if (text) { report(text, null, 'start'); if (firstOnly) return done(0, false); }
  }
  for (let level = 1; level <= depth; level += 1) {
    const following = [];
    for (let index = 0; index < frontier.length; index += 1) {
      const w = frontier[index];
      frontier[index] = null;  // A world is not needed after its moves: only its event names stay, for the report.
      for (const [name, make] of moves(w)) {
        const next = {...w, broken: null, trail: {name, from: w.trail}};
        make(next);
        transitions += 1;
        if (next.broken) {
          report(next.broken, w, name);
          if (firstOnly) return done(level, false);
          continue;
        }
        if (!enter(next)) continue;
        const text = inspect(next);
        if (text) {
          report(text, w, name);
          if (firstOnly) return done(level, false);
          continue;
        }
        if (level < depth) following.push(next);
        if (transitions > limit) return done(level, false);
      }
    }
    frontier = following;
  }
  return done(depth, true);
}

if (process.argv[1] !== undefined && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const at = process.argv.indexOf('--depth'), named = process.argv.indexOf('--profile');
  const module = await import(new URL('../../src/smi_review/static/client/investigation-form.mjs', import.meta.url));
  const depth = at > 0 ? Number(process.argv[at + 1]) : 8;
  const targets = PROFILES[named > 0 ? process.argv[named + 1] : 'default'];
  const {violations, paths, seen, table, ...values} = checkInvestigation(module, {depth, limit: depth > 8 ? 50_000_000 : 3_000_000, targets});
  console.log(JSON.stringify(values));
  for (const [row, {controls, states}] of Object.entries(table)) console.log(`${row}: ${controls.join(', ') || 'none'} (${states} target states)`);
  for (const text of Object.keys(violations)) console.log(`${violations[text]} x ${text}\n    ${paths[text].join(' > ')}`);
  const missing = ALPHABET.filter(name => !seen.includes(name));
  if (missing.length > 0) console.log('not seen: ' + missing.join(', '));
  process.exitCode = Object.keys(violations).length > 0 ? 1 : 0;
}
