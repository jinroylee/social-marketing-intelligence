/** Bounded check of the N1 reducer (S29 AC18): each order of the events up to a depth, against a model world.
 *
 * `checkInbox(module, {depth, limit, most, firstOnly})` explores breadth first and returns
 * `{states, transitions, depth, exhausted, seconds, rules, controls, violations, paths, seen}`. `rules` lists the rules R1-R10 of AC17
 * whose positive oracle ran. `controls` maps each reached control row to the controls that it offered. `violations` maps a broken rule
 * to the number of transitions that broke it, `paths` maps it to a shortest list of events, and `seen` lists the alphabet labels.
 *
 * World: the owner has the items `a` and `b`, one uncertain delivery `d` of `a`, and the preference versions. The review process runs with
 * the configuration digest 1, and a restart (`otherTabChanges`) moves it to 2. A second tab (`otherTabChanges`) changes the attention of
 * `a` and writes the next version. The runtime accepts a delivery that waits (`runtimeFinishes`). A command can be applied or lost
 * before the owner, and its answer can arrive or be lost (both give `uncertain`). A late answer (`lateResult`) names a request ID that is
 * not in flight. A read shows the owner at its delivery (`…Loaded(newer)`); a read with a number below the newest applied read or below
 * the floor is delivered with the owner at its start (`…Loaded(older)`). The first read of each kind is in flight at the start, so it
 * can arrive after each other event. The start worlds are `STARTS`.
 *
 * The oracle computes each fact F1-F8 and each effect from the events and the rule text of AC17. It never reads the reducer state. After
 * each transition the facts and the effects must be equal, and in each new state the offers must equal the table C1-C10, a control
 * that is not offered must change nothing (R2), `localeChanged`, `readFailed`, `focus` and `timer` must keep F3-F6 (R6), and the state
 * must offer a control or have a row with a named text (R10).
 */
import {hash} from 'node:crypto';
import {pathToFileURL} from 'node:url';

export const ALPHABET = Object.freeze(['itemsLoaded(newer)', 'itemsLoaded(older)', 'itemsWithheld', 'channelLoaded(newer)', 'channelLoaded(older)',
  'channelWithheld', 'readFailed', 'markRead(a)', 'markUnread(a)', 'markRead(b)', 'activate', 'disable', 'reissue', 'resend', 'discardUncertain',
  'dismissNotice', 'accepted', 'duplicate', 'refused', 'conflict', 'uncertain', 'lateResult', 'otherTabChanges', 'runtimeFinishes', 'localeChanged']);
/** The controls of each row of the AC17 table; a row with no control has a named text. */
const ROW = Object.freeze({C1: [], C2: ['resend', 'discardUncertain'], C3: [], C4: ['markRead', 'markUnread'], C5: ['activate'], C6: ['disable'],
  C7: ['reissue'], C8: [], C9: [], C10: []});
const COMMANDS = ['markRead', 'markUnread', 'activate', 'disable', 'reissue'];
const RESULTS = ['accepted', 'duplicate', 'refused', 'conflict', 'uncertain'];

/** The event budget of the deep profile (depth 10): a sequence holds each of these events at most this number of times. The default
 * profile has no budget, so it holds each event of the alphabet; the deep profile follows two commands and their late reads. */
export const DEEP = Object.freeze({'itemsLoaded(newer)': 1, 'itemsLoaded(older)': 1, itemsWithheld: 0, 'channelLoaded(newer)': 2, 'channelLoaded(older)': 1,
  channelWithheld: 1, readFailed: 0, 'markRead(a)': 1, 'markUnread(a)': 0, 'markRead(b)': 0, activate: 1, disable: 1, reissue: 1, resend: 1, discardUncertain: 1,
  dismissNotice: 1, refused: 0, uncertain: 1, lateResult: 1, otherTabChanges: 1, runtimeFinishes: 1});

// The model owner.

const WORLD = Object.freeze({read: {a: false, b: false}, digest: 1, version: null, again: null, configured: true, operator: true, blocked: false, done: {}});
/** The start worlds: together they reach each row C1-C10. */
export const STARTS = Object.freeze({
  notActivated: WORLD, active: {...WORLD, version: {number: 1, active: true, digest: 1}}, changed: {...WORLD, digest: 2, version: {number: 1, active: true, digest: 1}},
  blocked: {...WORLD, version: {number: 1, active: true, digest: 1}, blocked: true}, reader: {...WORLD, version: {number: 1, active: true, digest: 1}, operator: false},
  notConfigured: {...WORLD, configured: false}});

function channelState(world) {
  const {version} = world;
  if (!world.configured) return 'not_configured';
  if (version === null) return 'not_activated';
  if (!version.active) return 'disabled';
  if (version.digest !== world.digest) return 'configuration_changed';
  return world.blocked ? 'blocked' : 'active';
}
const canReissue = world => world.operator && world.again === null && channelState(world) === 'active';

const itemsBody = world => ({items: ['a', 'b'].map(id => ({event_id: id, attention: {state: world.read[id] ? 'read' : 'unread'}})), next_cursor: null});
const channelBody = world => ({state: channelState(world), reason: world.configured && world.blocked ? 'channel_route_disabled' : null,
  configuration_digest: world.configured ? `digest-${world.digest}` : null, version: world.version?.number ?? 0, notification_operator: world.operator,
  attention_needed: world.again === null ? [{delivery_id: 'd', state: 'uncertain', can_reissue: canReissue(world)}] : []});

/** One command at the owner: the saved request, then the current state, then the write. */
function ownerApply(world, {command, target, body}) {
  const id = body.request_id;
  if (world.done[id] !== undefined) return [world, {type: 'duplicate', status: 'duplicate'}];
  const recorded = changes => [{...world, ...changes, done: {...world.done, [id]: true}}, {type: 'accepted', status: 'recorded'}];
  const conflict = reason => [world, {type: 'conflict', reason, code: 'conflict'}];
  if (command === 'markRead' || command === 'markUnread') return recorded({read: {...world.read, [target]: body.payload.state === 'read'}});
  if (command === 'reissue') return canReissue(world) ? recorded({again: 'waiting'}) : conflict('delivery_not_reissuable');
  if (body.payload.expected_version !== (world.version?.number ?? 0)) return conflict('channel_version_changed');
  const number = (world.version?.number ?? 0) + 1;
  if (command === 'disable') return recorded({version: {...world.version, number, active: false}});
  if (body.payload.configuration_digest !== `digest-${world.digest}`) return conflict('channel_configuration_changed');
  return recorded({version: {number, active: true, digest: world.digest}});
}

// The oracle: the facts by the text of AC17.

const FACTS0 = Object.freeze({F1: null, F2: null, F3: null, F4: null, F5: null, F6: null, F7: 0, F8: 0, numbers: 0, floor: {items: 0, channel: 0},
  gaps: ['loading', 'loading']});

/** The rows of the AC17 control table, from the facts only. */
function tableRows(o) {
  if (o.F3 !== null) return ['C1'];
  if (o.F4 !== null) return ['C2'];
  if (o.F1 === null && o.F2 === null) return ['C3'];
  const rows = [];
  if (o.F1 !== null) rows.push('C4');
  if (o.F2 === null) return rows;
  const {state, reason, notification_operator: operator} = o.F2;
  if (!operator) return [...rows, 'C8'];
  if (state === 'not_configured') return [...rows, 'C9'];
  if (['not_activated', 'disabled', 'configuration_changed'].includes(state) && reason === null) rows.push('C5');
  if (['active', 'blocked', 'configuration_changed'].includes(state)) rows.push('C6');
  if (state === 'active') rows.push('C7');
  if (state !== 'active' && reason !== null) rows.push('C10');
  return rows;
}
/** The targets that the table offers for one control; a control with no target has the target null. */
function tableTargets(o, control) {
  const rows = tableRows(o);
  if (control === 'dismissNotice') return o.F5 !== null || o.F6 !== null ? [null] : [];
  const row = Object.keys(ROW).find(name => ROW[name].includes(control));
  if (!rows.includes(row)) return [];
  if (row === 'C4') return o.F1.items.filter(item => (item.attention.state === 'read') === (control === 'markUnread')).map(item => item.event_id);
  if (row === 'C7') return o.F2.attention_needed.filter(item => item.can_reissue).map(item => item.delivery_id);
  return [null];
}

/** One transition of the facts: `{facts, effects, rules}`; `rules` names the AC17 rules that the event exercises. */
function oracle(o, event) {
  const f = {...o}, effects = [], none = rules => ({facts: o, effects: [], rules});
  const result = () => { f.F3 = null; f.F4 = null; };  // e5-e9; e10 for the result of a resend
  const reads = () => {  // R5
    f.numbers = o.numbers + 2;
    effects.push({kind: 'read', read: 'items', seq: o.numbers + 1}, {kind: 'read', read: 'channel', seq: o.numbers + 2});
  };
  const command = sent => {
    f.F3 = sent; f.F5 = null; f.F6 = null;  // e12, e14
    effects.push({kind: 'command', command: sent.command, target: sent.target, requestId: sent.request_id, body: sent.body});
  };
  const pending = o.F3 !== null || o.F4 !== null;
  if (RESULTS.includes(event.type) && event.requestId !== o.F3?.request_id) return none(['R7']);
  switch (event.type) {
    case 'readStarted': f.numbers = o.numbers + 1; break;
    case 'itemsLoaded':
      if (event.seq < o.F7 || event.seq < o.floor.items) return none(['R1']);
      f.F1 = event.data; f.F7 = event.seq; f.gaps = [null, o.gaps[1]]; break;  // e1
    case 'channelLoaded':
      if (event.seq < o.F8 || event.seq < o.floor.channel) return none(['R1']);
      f.F2 = event.data; f.F8 = event.seq; f.gaps = [o.gaps[0], null]; break;  // e3
    case 'itemsWithheld': f.F1 = null; f.gaps = ['withheld', o.gaps[1]]; return {facts: f, effects, rules: pending ? ['R8'] : []};  // e2
    case 'channelWithheld': f.F2 = null; f.gaps = [o.gaps[0], 'withheld']; return {facts: f, effects, rules: pending ? ['R8'] : []};  // e4
    case 'readFailed':
      f.gaps = event.read === 'items' ? [o.F1 === null ? 'failed' : null, o.gaps[1]] : [o.gaps[0], o.F2 === null ? 'failed' : null];
      return {facts: f, effects, rules: ['R6']};
    case 'submit': {
      if (!tableTargets(o, event.command).includes(event.target)) return none(['R2']);
      const channel = event.command === 'activate' || event.command === 'disable';
      const payload = event.command === 'reissue' ? {} : !channel ? {state: event.command === 'markRead' ? 'read' : 'unread'}
        : {action: event.command, configuration_digest: o.F2.configuration_digest, expected_version: o.F2.version};
      command({command: event.command, target: event.target, request_id: event.requestId, body: {request_id: event.requestId, payload}});
      return {facts: f, effects, rules: channel ? ['R4', 'R9'] : ['R4']};
    }
    case 'resend':
      if (o.F3 !== null || o.F4 === null) return none(['R2']);
      command(o.F4);
      return {facts: f, effects, rules: ['R3']};
    case 'discardUncertain':
      if (o.F3 !== null || o.F4 === null) return none(['R2']);
      f.F4 = null; break;  // e11
    case 'dismissNotice':
      if (o.F5 === null && o.F6 === null) return none([]);
      f.F5 = null; f.F6 = null; break;  // e13, e15
    case 'accepted': case 'duplicate':
      result(); reads();
      f.floor = {items: o.numbers + 1, channel: o.numbers + 2};
      f.F6 = {command: o.F3.command, target: o.F3.target, status: event.status, floor: f.floor};
      return {facts: f, effects, rules: ['R5']};
    case 'refused': case 'conflict':
      result();
      if (event.type === 'conflict') reads();
      f.F5 = {command: o.F3.command, target: o.F3.target, reason: event.reason, code: event.code};
      return {facts: f, effects, rules: ['R4', 'R5']};
    case 'uncertain': f.F3 = null; f.F4 = o.F3; return {facts: f, effects, rules: ['R5']};
    default: return none(['R6']);
  }
  return {facts: f, effects, rules: []};
}

/** The reducer state seen as the facts, for the comparison. */
const asFacts = st => ({F1: st.items === null ? null : st.items.pages[0], F2: st.channel, F3: st.in_flight, F4: st.uncertain, F5: st.notice, F6: st.receipt,
  F7: st.last_items_read[0] ?? 0, F8: st.last_channel_read, numbers: st.next_seq, floor: st.floor, gaps: [st.items_gap, st.channel_gap]});
const same = (a, b) => a === b || JSON.stringify(a) === JSON.stringify(b);
/** The rules and the end events that own each fact. */
const OWNERS = {F1: 'F1 (R1, R8, e1, e2)', F2: 'F2 (R1, R8, e3, e4)', F3: 'F3 (R2, R3, R7, e5-e9)', F4: 'F4 (R3, e10, e11)', F5: 'F5 (R4, e12, e13)', F6: 'F6 (e14, e15)',
  F7: 'F7 (R1)', F8: 'F8 (R1)', numbers: 'read numbers (R5)', floor: 'floor (R1)', gaps: 'the reason of an absent fact (C3)'};

export function checkInbox(module, {depth = 7, limit = 2_000_000, most = {}, firstOnly = false} = {}) {
  const {reduceInbox, initialInbox, offers, controlRows} = module;
  const started = process.hrtime.bigint();
  const violations = {}, paths = {}, seen = new Set(), rules = new Set(), controls = {};
  let transitions = 0;

  /** Dispatch one event to the reducer and to the oracle. A break is written to `w.broken`. */
  function dispatch(w, event, name) {
    seen.add(name);
    const before = w.st, known = w.facts;
    const {state, effects} = reduceInbox(before, event);
    const expected = oracle(known, event);
    for (const rule of expected.rules) rules.add(rule);
    w.st = state;
    w.facts = expected.facts;
    if (w.broken !== null) return;
    const got = asFacts(state), fact = Object.keys(OWNERS).find(key => !same(got[key], expected.facts[key]));
    if (fact !== undefined) { w.broken = `${OWNERS[fact]} differs after ${name}`; return; }
    if (!same(effects, expected.effects)) { w.broken = `${expected.rules}: the effects differ after ${name}`; return; }
    if (expected.facts === known && state !== before) { w.broken = `${expected.rules}: ${name} changed the state`; return; }
    for (const effect of effects) {
      w.net = [...w.net, effect.kind === 'read' ? {...effect, from: w.world} : effect];
      if (effect.kind === 'command' && w.sent.at(-1) !== effect.requestId) w.sent = [...w.sent.slice(-1), effect.requestId];
    }
  }

  /** The checks of one reached state. */
  function inspect(w) {
    const rows = tableRows(w.facts), got = offers(w.st);
    if (!same([...controlRows(w.st)].sort(), [...rows].sort())) return `the control table: ${controlRows(w.st)} instead of ${rows}`;
    for (const row of rows) controls[row] ??= [];
    for (const name of [...COMMANDS, 'resend', 'discardUncertain', 'dismissNotice']) {
      const targets = tableTargets(w.facts, name), given = Array.isArray(got[name]) ? got[name] : got[name] ? [null] : [];
      if (!same(given, targets)) return `the control table: ${name} is offered for [${given}] and not for [${targets}] in ${rows}`;
      const row = rows.find(value => ROW[value].includes(name));
      if (targets.length > 0 && row !== undefined && !controls[row].includes(name)) controls[row].push(name);
      for (const target of ['a', 'b', 'd', null]) {
        if (targets.includes(target) || (!COMMANDS.includes(name) && target !== null)) continue;
        const event = COMMANDS.includes(name) ? {type: 'submit', command: name, target, requestId: 'probe'} : {type: name};
        const result = reduceInbox(w.st, event);
        if (result.state !== w.st || result.effects.length > 0) return `R2: ${name} is not offered in ${rows} and changed the state`;
      }
    }
    if (w.facts.F3 !== null || w.facts.F4 !== null) rules.add('R2');
    seen.add('localeChanged');
    for (const event of [{type: 'localeChanged'}, {type: 'focus'}, {type: 'timer'}]) {
      const result = reduceInbox(w.st, event);
      if (result.state !== w.st || result.effects.length > 0) return `R6: ${event.type} changed the state`;
    }
    const text = rows.some(row => ROW[row].length === 0 || ['C5', 'C6', 'C7'].includes(row));
    if (!text && !Object.values(got).some(value => (Array.isArray(value) ? value.length > 0 : value))) return `R10: ${rows} offers no control and no text`;
    rules.add('R10');
    if ((w.st.in_flight !== null) !== w.net.some(item => item.kind === 'command' && item.requestId === w.st.in_flight?.request_id)) {
      return 'R10: the command in flight has no request, so C1 does not end';
    }
    return null;
  }

  function moves(w) {
    const out = [], add = (name, make) => out.push([name, make]);
    for (const command of COMMANDS) {
      for (const target of tableTargets(w.facts, command)) {
        const name = command.startsWith('mark') ? `${command}(${target})` : command;
        if (name === 'markUnread(b)') continue;  // the alphabet of AC18 holds one attention control of `b`
        add(name, next => { next.ids += 1; dispatch(next, {type: 'submit', command, target, requestId: `r${next.ids}`}, name); });
      }
    }
    for (const name of ['resend', 'discardUncertain', 'dismissNotice']) if (tableTargets(w.facts, name).length > 0) add(name, next => dispatch(next, {type: name}, name));
    // A focus or timer read: it starts and arrives at once.
    for (const [read, body] of [['items', itemsBody], ['channel', channelBody]]) {
      add(`${read}Loaded(newer)`, next => {
        dispatch(next, {type: 'readStarted'}, `${read}Loaded(newer)`);
        dispatch(next, {type: `${read}Loaded`, seq: next.st.next_seq, page: 0, data: body(next.world)}, `${read}Loaded(newer)`);
      });
    }
    if (w.facts.F1 !== null) add('itemsWithheld', next => dispatch(next, {type: 'itemsWithheld'}, 'itemsWithheld'));
    if (w.facts.F2 !== null) add('channelWithheld', next => dispatch(next, {type: 'channelWithheld'}, 'channelWithheld'));
    const late = w.sent.findLast(id => id !== w.facts.F3?.request_id);  // of the two newest requests
    if (late !== undefined) add('lateResult', next => dispatch(next, {type: 'accepted', status: 'recorded', requestId: late}, 'lateResult'));
    const change = make => add('otherTabChanges', next => { seen.add('otherTabChanges'); next.world = {...next.world, ...make(next.world)}; });
    if (w.world.configured && w.world.operator) {
      change(world => ({read: {...world.read, a: !world.read.a}, version: {number: (world.version?.number ?? 0) + 1, active: world.version?.active !== true, digest: world.digest}}));
    } else change(world => ({read: {...world.read, a: !world.read.a}}));
    if (w.world.digest === 1 && w.world.configured) change(() => ({digest: 2}));
    if (w.world.again === 'waiting') add('runtimeFinishes', next => { seen.add('runtimeFinishes'); next.world = {...next.world, again: 'accepted'}; });
    w.net.forEach((item, index) => {
      const take = next => { next.net = next.net.filter((_, i) => i !== index); };
      if (item.kind === 'read') {
        const items = item.read === 'items', body = items ? itemsBody : channelBody;
        const older = item.seq < (items ? Math.max(w.facts.F7, w.facts.floor.items) : Math.max(w.facts.F8, w.facts.floor.channel));
        const name = `${item.read}Loaded(${older ? 'older' : 'newer'})`;
        add(name, next => { take(next); dispatch(next, {type: `${item.read}Loaded`, seq: item.seq, page: 0, data: body(older ? item.from : next.world)}, name); });
        add('readFailed', next => { take(next); dispatch(next, {type: 'readFailed', read: item.read}, 'readFailed'); });
        return;
      }
      const [world, reply] = ownerApply(w.world, item);
      add(reply.type, next => { take(next); next.world = world; dispatch(next, {...reply, requestId: item.requestId}, reply.type); });
      add('refused', next => { take(next); dispatch(next, {type: 'refused', reason: null, code: 'csrf_required', requestId: item.requestId}, 'refused'); });
      add('uncertain', next => { take(next); dispatch(next, {type: 'uncertain', requestId: item.requestId}, 'uncertain'); });
      if (world !== w.world) add('uncertain', next => { take(next); next.world = world; dispatch(next, {type: 'uncertain', requestId: item.requestId}, 'uncertain'); });
    });
    return out;
  }

  /** The start: the first read of each kind is in flight. */
  function start(world) {
    const w = {st: initialInbox(), facts: FACTS0, world, net: [], sent: [], ids: 0, broken: null, trail: null, used: {}};
    for (const read of ['items', 'channel']) {
      dispatch(w, {type: 'readStarted'}, `${read}Loaded(newer)`);
      w.net = [...w.net, {kind: 'read', read, seq: w.st.next_seq, from: world}];
    }
    return w;
  }

  /** The digest of a world: request IDs and read numbers by their order only. The facts equal the state, so the state stands for both. */
  function keyOf(w) {
    const numbers = new Set([0]), ids = new Map();
    const mark = value => { numbers.add(value); return `#${value}`; };
    const {st} = w;
    const text = JSON.stringify([st.items, st.channel, st.in_flight, st.uncertain, st.notice, st.receipt && {...st.receipt, floor: null}, st.items_gap, st.channel_gap,
      mark(st.last_items_read[0] ?? 0), mark(st.last_channel_read), mark(st.next_seq), mark(st.floor.items), mark(st.floor.channel), w.world,
      w.net.map(item => (item.kind === 'read' ? [item.read, mark(item.seq), item.from] : item)), w.sent, Object.entries(w.used).sort()]);
    const order = [...numbers].sort((a, b) => a - b);
    return hash('sha1', text.replace(/"#(\d+)"/g, (_, n) => String(order.indexOf(Number(n))))
      .replace(/\br\d+\b/g, id => { if (!ids.has(id)) ids.set(id, ids.size); return `r${ids.get(id)}`; }), 'base64');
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
    rules: [...rules].sort((a, b) => Number(a.slice(1)) - Number(b.slice(1))), controls, violations, paths, seen: [...seen].sort()});

  let frontier = Object.values(STARTS).map(start);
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
  const module = await import(new URL('../../src/smi_review/static/client/inbox-form.mjs', import.meta.url));
  const depth = at > 0 ? Number(process.argv[at + 1]) : deep ? 10 : 7;
  const {violations, paths, seen, ...values} = checkInbox(module, {depth, limit: deep ? 20_000_000 : 2_000_000, most: deep ? DEEP : {}});
  console.log(JSON.stringify(values));
  for (const text of Object.keys(violations)) console.log(`${violations[text]} x ${text}\n    ${paths[text].join(' > ')}`);
  const missing = ALPHABET.filter(name => !seen.includes(name) && !(deep && DEEP[name] === 0));
  if (missing.length > 0) console.log('not seen: ' + missing.join(', '));
  process.exitCode = Object.keys(violations).length > 0 ? 1 : 0;
}
