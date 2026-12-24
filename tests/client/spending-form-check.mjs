/** Bounded check of the S26 scope form reducer (contract AC17): each order of the events up to a depth, against a model world.
 *
 * `checkSpending(module, {depth, limit, most, firstOnly})` explores breadth first and returns
 * `{states, transitions, depth, exhausted, seconds, violations, paths, seen, rules}`. `violations` maps a broken rule to the number of
 * transitions that broke it, `paths` maps it to a shortest list of events, `seen` lists the alphabet labels that occurred, and `rules`
 * lists the oracle rules that a transition exercised (`S26-GF1` included).
 *
 * World: the trusted file holds the definitions `alpha` and `beta`; `fileChanged` moves it to the next version (1 to 2, then 2 to 3), and
 * each move changes the digest of `alpha`. The second move lets a read change the digest after a `cost_scope_conflict` (S26-GF1). The owner stores a scope for each configured definition with the digest it was configured from. A second tab
 * (`otherTabConfigures`) configures a definition from the file as it read it, at version 1. The tab under test is the reducer. A command can be applied or lost before the owner,
 * and its answer can arrive or be lost (both give `uncertain`). A late answer (`lateResult`) names a request ID that is not in flight.
 * A read shows the owner at its delivery (`loaded(newer)`), and a read with a number below the newest applied read is delivered with the
 * owner at its start (`loaded(older)`). `focus` and `timer` are a read that starts and arrives at once (`loaded(newer)`).
 * One start world has the spending operator, the other does not.
 *
 * The oracle (`Oracle`) computes each fact F1-F7 and each effect from the events and the rule text of AC16. It never reads the reducer
 * state. After each transition the facts, the effects and the control row must be equal, each control that is not offered must change
 * nothing, `localeChanged`, `focus` and `timer` must change nothing (R7), a state must offer a control except in rows C1, C3, C4 and C9
 * (R9), and a command in flight must have its request in the network (R9: C1 ends with the result of the request).
 */
import {pathToFileURL} from 'node:url';

export const ALPHABET = Object.freeze(['loaded(newer)', 'loaded(older)', 'readFailed', 'select(alpha)', 'select(beta)', 'clearSelection',
  'acceptCurrent', 'submit', 'resend', 'discardUncertain', 'accepted', 'unchanged', 'duplicate', 'refused', 'conflict(cost_definition_changed)',
  'conflict(cost_scope_conflict)', 'uncertain', 'lateResult', 'fileChanged', 'otherTabConfigures', 'localeChanged']);
const CONTROLS = ['select', 'clearSelection', 'acceptCurrent', 'submit', 'resend', 'discardUncertain'];
const DEFINITIONS = ['alpha', 'beta'];

/** The event budget of the deep profile (depth 12): a sequence holds each of these events at most this number of times. */
export const DEEP = Object.freeze({'loaded(newer)': 3, readFailed: 1, refused: 1, uncertain: 2, lateResult: 1, fileChanged: 2, otherTabConfigures: 1,
  'loaded(older)': 1, submit: 2, resend: 1, discardUncertain: 1, clearSelection: 1, acceptCurrent: 1, 'select(alpha)': 2, 'select(beta)': 1});

// The model owner.

const fileDigest = (file, definition) => `${definition}-v${definition === 'alpha' ? file : 1}`;

function ownerRead(world) {
  const definitions = DEFINITIONS.map(definition => {
    const digest = fileDigest(world.file, definition), stored = world.scopes[definition];
    const state = stored === undefined ? 'not_configured' : stored === digest ? 'configured' : 'differs';
    return {definition, digest, state, can_configure: world.operator && state === 'not_configured'};
  });
  return {definitions, allowed: world.operator};
}

/** SC1 at the owner: the claim of the request ID, then the digest of the file, then the stored scope. */
function ownerApply(world, {request_id, payload}) {
  const done = world.done[request_id];
  if (done !== undefined) return [world, {type: 'duplicate'}];
  const current = fileDigest(world.file, payload.definition), stored = world.scopes[payload.definition];
  if (payload.definition_digest !== current) return [world, {type: 'conflict', reason: 'cost_definition_changed', currentDigest: current}];
  if (stored !== undefined && stored !== current) return [world, {type: 'conflict', reason: 'cost_scope_conflict', currentDigest: null}];
  const done2 = {...world.done, [request_id]: true};
  if (stored === current) return [{...world, done: done2}, {type: 'unchanged'}];
  return [{...world, done: done2, scopes: {...world.scopes, [payload.definition]: current}}, {type: 'accepted'}];
}

// The oracle: the facts F1-F7 by the text of AC16.

const FACTS0 = Object.freeze({F1: null, F2: null, F3: null, F4: null, F5: null, F6: null, F7: 0, numbers: 0, refusal: null, failed: false});

/** The AC16 control table, from the facts only. */
function tableRow(o) {
  if (o.F3 !== null) return 'C1';
  if (o.F4 !== null) return 'C2';
  if (o.F1 === null) return 'C3';
  if (o.F1.allowed === false) return 'C4';
  if (o.F5 !== null) return o.F5.reason === 'cost_definition_changed' || o.F5.reason === null ? 'C5' : 'C6';
  const row = name => o.F1.definitions.find(item => item.definition === name);
  if (o.F2 !== null) return row(o.F2.definition)?.can_configure ? 'C7' : 'C8';
  if (o.F1.definitions.every(item => !item.can_configure)) return 'C9';
  return 'C10';
}
const ROW = {C1: [], C2: ['resend', 'discardUncertain'], C3: [], C4: [], C5: ['select', 'clearSelection', 'acceptCurrent'], C6: ['select', 'clearSelection'],
  C7: ['select', 'clearSelection', 'submit'], C8: ['select', 'clearSelection'], C9: [], C10: ['select']};

/** One transition of the facts. `apply(o, event)` returns `{facts, effects, rule}`; `rule` names the AC16 rule that the event exercises. */
function oracle(o, event) {
  const offered = ROW[tableRow(o)];
  const f = {...o}, effects = [];
  const digestOf = name => o.F1?.definitions.find(item => item.definition === name)?.digest;
  const end = () => { f.F3 = null; if (o.F4 !== null) f.F4 = null; };  // e4-e9; e10 for the result of a resend
  const mine = () => o.F3 !== null && event.requestId === o.F3.request_id;
  switch (event.type) {
    case 'readStarted': f.numbers = o.numbers + 1; return {facts: f, effects, rule: 'F7'};
    case 'loaded': {
      if (event.seq < o.F7) return {facts: o, effects, rule: 'R1'};
      f.F1 = event.read; f.F7 = event.seq; f.failed = false;  // R2: F1 is replaced, F2 stays.
      if (o.F6 !== null && event.seq >= o.F6.read_floor) f.F6 = null;  // e15
      const row = o.F2 === null ? undefined : event.read.definitions.find(item => item.definition === o.F2.definition);
      const changed = row !== undefined && row.digest !== o.F2.definition_digest;
      if (changed && o.F5 === null) f.F5 = {reason: null, current_digest: row.digest};
      // S26-GF1: a read in which the stored digest of the selected definition changed replaces an F5 of row C6 (reason
      // `cost_scope_conflict` or `cost_scope_request_conflict`) with the "digest changed" notice; the row becomes C5 and F2 stays.
      if (changed && ['cost_scope_conflict', 'cost_scope_request_conflict'].includes(o.F5?.reason)) {
        f.F5 = {reason: null, current_digest: row.digest};
        return {facts: f, effects, rule: 'S26-GF1'};
      }
      return {facts: f, effects, rule: 'R2'};
    }
    case 'readFailed': if (o.F1 === null) f.failed = true; return {facts: f, effects, rule: 'R7'};
    case 'localeChanged': case 'focus': case 'timer': return {facts: o, effects, rule: 'R7'};
    case 'select': {
      const row = o.F1?.definitions.find(item => item.definition === event.definition);
      if (!offered.includes('select') || !row?.can_configure) return {facts: o, effects, rule: 'AC16 offers'};
      f.F2 = {definition: event.definition, definition_digest: row.digest}; f.F5 = null; f.refusal = null;  // e1, e12
      return {facts: f, effects, rule: 'F2'};
    }
    case 'clearSelection':
      if (!offered.includes('clearSelection')) return {facts: o, effects, rule: 'AC16 offers'};
      f.F2 = null; f.F5 = null; f.refusal = null;  // e2, e13
      return {facts: f, effects, rule: 'F2'};
    case 'acceptCurrent': {
      if (!offered.includes('acceptCurrent')) return {facts: o, effects, rule: 'AC16 offers'};
      const digest = digestOf(o.F2.definition);
      f.F2 = digest === undefined ? o.F2 : {...o.F2, definition_digest: digest}; f.F5 = null; f.refusal = null;  // R10, e3, e14
      return {facts: f, effects, rule: 'R10'};
    }
    case 'submit': {
      if (!offered.includes('submit')) return {facts: o, effects, rule: 'R3'};
      const body = {request_id: event.requestId, payload: {definition: o.F2.definition, definition_digest: o.F2.definition_digest}};
      f.F3 = {request_id: event.requestId, body}; f.refusal = null;
      effects.push({kind: 'command', requestId: event.requestId, body});
      return {facts: f, effects, rule: 'R5'};
    }
    case 'resend':
      if (!offered.includes('resend')) return {facts: o, effects, rule: 'R3'};
      f.F3 = {...o.F4};
      effects.push({kind: 'command', requestId: o.F4.request_id, body: o.F4.body});
      return {facts: f, effects, rule: 'R4'};
    case 'discardUncertain':
      if (!offered.includes('discardUncertain')) return {facts: o, effects, rule: 'R3'};
      f.F4 = null;  // e11
      return {facts: f, effects, rule: 'F4'};
    case 'accepted': case 'unchanged': case 'duplicate': {
      if (!mine()) return {facts: o, effects, rule: 'R8'};
      end();
      f.numbers = o.numbers + 1;
      f.F6 = {status: {accepted: 'configured', unchanged: 'unchanged', duplicate: 'duplicate'}[event.type], read_floor: f.numbers};
      f.refusal = null;
      effects.push({kind: 'read', seq: f.numbers});
      return {facts: f, effects, rule: 'R6'};
    }
    case 'refused':
      if (!mine()) return {facts: o, effects, rule: 'R8'};
      end(); f.refusal = {reason: event.reason ?? null, code: event.code ?? null};
      return {facts: f, effects, rule: 'R5'};
    case 'conflict':
      if (!mine()) return {facts: o, effects, rule: 'R8'};
      end(); f.F5 = {reason: event.reason, current_digest: event.currentDigest ?? null}; f.refusal = null;
      return {facts: f, effects, rule: 'R5'};
    case 'uncertain':
      if (!mine()) return {facts: o, effects, rule: 'R8'};
      f.F3 = null; f.F4 = {...o.F3};
      return {facts: f, effects, rule: 'F4'};
    default: return {facts: o, effects, rule: 'R7'};
  }
}

/** The reducer state seen as the facts, for the comparison. */
const asFacts = st => ({F1: st.stored, F2: st.selected, F3: st.in_flight, F4: st.uncertain, F5: st.conflict, F6: st.receipt, F7: st.last_read,
  numbers: st.next_seq, refusal: st.refusal, failed: st.failed});
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);

/** The fact that differs first, as the rule that it breaks: each fact names the end events and rules that own it. */
const FACT_RULES = {F1: 'R1, R2 (F1)', F2: 'R2, R5, R10, e1-e3 (F2)', F3: 'R3, R4, e4-e9 (F3)', F4: 'R4, e10, e11 (F4)', F5: 'R5, e12-e14, e16 (F5)',
  F6: 'R6, e15 (F6)', F7: 'R1 (F7)', numbers: 'R6 (read numbers)', refusal: 'R5 (reason text)', failed: 'C3 (read failure)'};

export function checkSpending(module, {depth = 8, limit = 2_000_000, most = {}, firstOnly = false} = {}) {
  const {reduceSpending, initialSpending, offers, controlRow} = module;
  const started = process.hrtime.bigint();
  const violations = {}, paths = {}, seen = new Set(), rules = new Set();
  let transitions = 0;

  /** Dispatch one event to the reducer and to the oracle; `name` is its alphabet label. Breaks are written to `w.broken`. */
  function dispatch(w, event, name) {
    seen.add(name);
    const before = w.st, known = w.facts;
    const {state, effects} = reduceSpending(before, event);
    const expected = oracle(w.facts, event);
    rules.add(expected.rule);
    w.st = Object.freeze(state);
    w.facts = expected.facts;
    if (w.broken !== null) return;
    const got = asFacts(state);
    const fact = Object.keys(FACT_RULES).find(key => !same(got[key], expected.facts[key]));
    if (fact !== undefined) { w.broken = `${expected.rule}: ${FACT_RULES[fact]} differs after ${name}`; return; }
    if (!same(effects, expected.effects)) { w.broken = `${expected.rule}: the effects differ after ${name}`; return; }
    if (expected.facts === known && (state !== before || effects.length > 0)) { w.broken = `${expected.rule}: ${name} changed the state`; return; }
    for (const effect of effects) {
      if (effect.kind === 'command') w.net = [...w.net, {kind: 'command', requestId: effect.requestId, body: effect.body}];
      if (effect.kind === 'read') w.net = [...w.net, {kind: 'read', seq: effect.seq, from: w.world}];
    }
    if (effects.some(item => item.kind === 'command')) w.sent = [...w.sent, effects[0].requestId];
  }

  /** The checks of one reached state: the control row and offers, the controls that are not offered, R7 and R9. */
  function inspect(w) {
    const row = tableRow(w.facts), got = offers(w.st);
    if (controlRow(w.st) !== row) return `AC16 table: row ${controlRow(w.st)} instead of ${row}`;
    for (const name of CONTROLS) {
      if (got[name] !== ROW[row].includes(name)) return `${row === 'C1' || row === 'C2' ? 'R3' : 'AC16 table'}: ${name} is ${got[name] ? '' : 'not '}offered in ${row}`;
      if (got[name]) continue;
      for (const definition of DEFINITIONS) {
        const result = reduceSpending(w.st, {type: name, definition, requestId: 'probe'});
        if (result.state !== w.st || result.effects.length > 0) return `R3: ${name} is not offered in ${row} and changed the state`;
      }
    }
    for (const type of ['localeChanged', 'focus', 'timer']) {
      const result = reduceSpending(w.st, {type});
      if (result.state !== w.st || result.effects.length > 0) return `R7: ${type} changed the state`;
    }
    seen.add('localeChanged');
    if (!['C1', 'C3', 'C4', 'C9'].includes(row) && !Object.values(got).includes(true)) return `R9: row ${row} offers no control`;
    if ((w.st.in_flight !== null) !== w.net.some(item => item.kind === 'command' && item.requestId === w.st.in_flight?.request_id)) {
      return 'R9: the command in flight has no request';
    }
    return null;
  }

  function moves(w) {
    const out = [];
    const add = (name, make) => out.push([name, make]);
    const offer = offers(w.st);
    for (const definition of DEFINITIONS) {
      if (offer.select) add(`select(${definition})`, next => dispatch(next, {type: 'select', definition}, `select(${definition})`));
    }
    for (const name of ['clearSelection', 'acceptCurrent', 'resend', 'discardUncertain']) {
      if (offer[name]) add(name, next => dispatch(next, {type: name}, name));
    }
    if (offer.submit) add('submit', next => { next.ids += 1; dispatch(next, {type: 'submit', requestId: `r${next.ids}`}, 'submit'); });
    // A focus or timer read: it starts and arrives at once.
    add('loaded(newer)', next => {
      dispatch(next, {type: 'readStarted'}, 'loaded(newer)');
      dispatch(next, {type: 'loaded', seq: next.st.next_seq, read: ownerRead(next.world)}, 'loaded(newer)');
    });
    const late = [...w.sent].reverse().find(id => id !== w.st.in_flight?.request_id) ?? 'r0';
    add('lateResult', next => dispatch(next, {type: 'accepted', requestId: late}, 'lateResult'));
    if (w.world.file < 3) add('fileChanged', next => { seen.add('fileChanged'); next.world = {...next.world, file: next.world.file + 1}; });
    for (const definition of DEFINITIONS) {
      if (w.world.scopes[definition] !== undefined) continue;
      add('otherTabConfigures', next => {
        seen.add('otherTabConfigures');
        next.world = {...next.world, scopes: {...next.world.scopes, [definition]: fileDigest(1, definition)}};
      });
    }
    w.net.forEach((item, index) => {
      const take = next => { next.net = next.net.filter((_, i) => i !== index); };
      if (item.kind === 'read') {
        const older = item.seq < w.st.last_read;
        const name = older ? 'loaded(older)' : 'loaded(newer)';
        add(name, next => { take(next); dispatch(next, {type: 'loaded', seq: item.seq, read: ownerRead(older ? item.from : next.world)}, name); });
        add('readFailed', next => { take(next); dispatch(next, {type: 'readFailed', seq: item.seq}, 'readFailed'); });
        return;
      }
      const [world, reply] = ownerApply(w.world, item.body);
      const label = reply.type === 'conflict' ? `conflict(${reply.reason})` : reply.type;
      add(label, next => { take(next); next.world = world; dispatch(next, {...reply, requestId: item.requestId}, label); });
      add('refused', next => { take(next); dispatch(next, {type: 'refused', reason: 'cost_definition_not_found', code: 'not_found', requestId: item.requestId}, 'refused'); });
      add('uncertain', next => { take(next); dispatch(next, {type: 'uncertain', requestId: item.requestId}, 'uncertain'); });
      if (world !== w.world) add('uncertain', next => { take(next); next.world = world; dispatch(next, {type: 'uncertain', requestId: item.requestId}, 'uncertain'); });
    });
    return out;
  }

  /** The start: the first SR1 read is in flight. */
  function start(operator) {
    const world = {file: 1, scopes: {}, done: {}, operator};
    const w = {st: Object.freeze(initialSpending()), facts: FACTS0, world, net: [], sent: [], ids: 0, broken: null, trail: null, used: {}};
    dispatch(w, {type: 'readStarted'}, 'loaded(newer)');
    w.net = [{kind: 'read', seq: w.st.next_seq, from: world}];
    return w;
  }

  /** The key of a world: request IDs and read numbers by their order only. */
  function keyOf(w) {
    const numbers = new Set(), ids = new Map();
    const text = JSON.stringify([w.st, w.facts, w.world, w.net, w.sent.slice(-1), Object.entries(w.used).sort()], (key, value) => {
      if (['last_read', 'next_seq', 'read_floor', 'seq', 'F7', 'numbers'].includes(key) && typeof value === 'number') { numbers.add(value); return `#${value}`; }
      return value;
    });
    const order = [...numbers].sort((a, b) => a - b);
    return text.replace(/"#(\d+)"/g, (_, n) => (n === '0' ? '0' : String(order.indexOf(Number(n)))))
      .replace(/\br\d+\b/g, id => { if (!ids.has(id)) ids.set(id, ids.size); return `r${ids.get(id)}`; });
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

  let frontier = [start(true), start(false)];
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
  const module = await import(new URL('../../src/smi_review/static/client/spending-form.mjs', import.meta.url));
  const depth = at > 0 ? Number(process.argv[at + 1]) : deep ? 12 : 8;
  const {violations, paths, seen, ...values} = checkSpending(module, {depth, limit: deep ? 20_000_000 : 2_000_000, most: deep ? DEEP : {}});
  console.log(JSON.stringify(values));
  for (const text of Object.keys(violations)) console.log(`${violations[text]} x ${text}\n    ${paths[text].join(' > ')}`);
  const missing = ALPHABET.filter(name => !seen.includes(name));
  if (missing.length > 0) console.log('not seen: ' + missing.join(', '));
  process.exitCode = Object.keys(violations).length > 0 ? 1 : 0;
}
