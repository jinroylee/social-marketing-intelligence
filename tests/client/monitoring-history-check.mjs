/** Bounded check of the interval history reducer (S21 AC16): each order of the events up to a depth, against a model server.
 *
 * `checkHistory(module, {depth, limit, firstOnly})` explores breadth first and returns
 * `{states, transitions, depth, exhausted, seconds, violations, paths, seen, controls, controlTable}`. `violations` maps a broken rule to
 * the number of transitions that broke it, `paths` maps it to a shortest list of events, `seen` lists the events that occurred, and
 * `controls` counts the reached states that offer each control. `controlTable` has one item `{state, controls, states}` for each class of
 * state (`closed`, `loading`, `page` or `failure`) and each distinct set of offered controls, with the number of reached states that have it.
 *
 * Model: a server with the topics `a` and `b`, the metrics `posts` and `stub`, and three pages of each. A second writer adds a newer
 * window, so each page moves. A policy change makes each cursor before it invalid. A restart removes `stub`. A fault makes the server
 * refuse `posts` too. An answer can be lost. An answer can arrive after the screen left its read key.
 *
 * Oracle: `Oracle` holds HF1 to HF8 and computes them, the read key, the effects and the control table from the events and AC13 only. It
 * never reads the reducer state; `compare` compares the two after each event.
 *
 * Exempt: the end of HF4 at "screen closed" is a rule of the screen (AC9, AC14), and the end of HF5 at an `assessment` key is the
 * address rule of `readMonitoringSelection` (AC12). `monitoring-history.test.mjs` tests both through the screen.
 *
 * Run it: `node tests/client/monitoring-history-check.mjs [--depth N]`.
 */
import {createHash} from 'node:crypto';
import {pathToFileURL} from 'node:url';

const id = number => `00000000-0000-4000-8000-${String(number).padStart(12, '0')}`;
const TIMES = {interval_start: '2026-10-28T05:00:00+00:00', interval_end: '2026-10-28T06:00:00+00:00'};
const window = number => ({interval_key: `window:${number}`, window_id: id(number), ...TIMES});
/** A window whose stored start cannot be read (E131): the table can select it, and the chart has no point for it. */
const noStart = number => ({...window(number), interval_start: null});
const missed = number => ({interval_key: `missed:${number}`, window_id: null});
/** The pages of the server before and after the second writer. Page 1 holds the latest window, page 2 does not, page 3 has no window at first. */
const PAGES = [[[missed(90), window(9), window(8)], [noStart(7), missed(60), window(5)], [missed(20), missed(10)]],
  [[noStart(10), missed(90), window(9)], [window(8), noStart(7), missed(60)], [window(5), missed(20)]]];
const REASONS = ['expired', 'withheld', 'invalid_metadata', 'unavailable'];
/** Event types that AC13 does not name. The last three are names of `Object.prototype`. */
export const UNKNOWN = Object.freeze(['', 'unknown', 'Answer', 'constructor', 'toString', '__proto__']);
export const ALPHABET = ['openA', 'openB', 'leave', 'selectAddress', 'clearAddress', 'metric', 'size', 'older', 'newest', 'retry', 'tableOpen', 'tableClose', 'focus', 'moveOlder',
  'moveNewer', 'moveOldest', 'moveNewest', 'select', 'timer', 'writer', 'policy', 'restart', 'fault', 'answer', 'refused', 'lost', 'otherAnswer', 'otherRefused', 'otherLost',
  ...REASONS, 'invalidated', 'otherEnded'];

/** The answer of the model server to a read: a page, or null for a 400. */
function serve(server, read) {
  if (server.fault || read.metric === 'stub' && server.restarted) return null;
  const [number, epoch] = read.cursor === null ? [1, server.epoch] : read.cursor.slice(1).split('e').map(Number);
  if (epoch !== server.epoch) return null;
  return {metric: {metric_key: read.metric}, topic_key: read.topic, latest_window_id: id(server.written ? 10 : 9), intervals: PAGES[Number(server.written)][number - 1],
    next_cursor: number < 3 ? `c${number + 1}e${epoch}` : null};
}

const FRESH = {metric: 'posts', size: 12, cursor: null, page: null, failed: false, selection: null, focus: null, notice: false, table: false};
const keyOf = facts => (facts.topic === null ? null : ['monitoring-history', facts.topic, facts.metric, facts.size, facts.cursor ?? ''].join(':'));
const windowsOf = facts => (facts.page === null ? [] : facts.page.intervals.filter(row => row.window_id !== null));
const pointsOf = facts => windowsOf(facts).filter(row => row.interval_start !== null);
const ENDED = {page: null, focus: null};

/** The facts of AC13 after one event, and the effects that the event must have. */
function expected(before, event) {
  const facts = {...before}, effects = [], rows = pointsOf(before).map(row => row.interval_key), at = rows.indexOf(before.focus);
  const read = change => {
    const old = keyOf(facts);
    Object.assign(facts, change);
    if (keyOf(facts) === old) return;
    Object.assign(facts, ENDED, {failed: false});
    effects.push({kind: 'read', key: keyOf(facts)});
  };
  const move = to => { if (at >= 0) { facts.focus = rows[to]; effects.push({kind: 'focus', row: rows[to]}); } };
  const own = event.key === undefined || event.key === keyOf(before) && before.topic !== null;
  if (!own) return {facts, effects};
  switch (event.type) {
    case 'address':
      if (event.topic === before.topic) { if (before.topic !== null) facts.selection = event.window; break; }
      Object.assign(facts, FRESH, {topic: event.topic, selection: event.topic === null ? null : event.window});
      effects.push(event.topic === null ? {kind: 'close'} : {kind: 'read', key: keyOf(facts)});
      break;
    case 'metric': if (before.topic !== null) read({metric: event.metric, cursor: null, notice: false}); break;
    case 'size': if (before.topic !== null) read({size: event.size, cursor: null, notice: false}); break;
    case 'older': if (before.page !== null && before.page.next_cursor !== null) read({cursor: before.page.next_cursor, notice: false}); break;
    case 'newest': if (before.cursor !== null) read({cursor: null, notice: false}); break;
    case 'retry': if (before.failed) { facts.failed = false; effects.push({kind: 'read', key: keyOf(before)}); } break;
    case 'table': if (before.topic !== null) facts.table = event.open; break;
    case 'focus': if (rows.includes(event.row)) facts.focus = event.row; break;
    case 'move': move({older: Math.min(at + 1, rows.length - 1), newer: Math.max(at - 1, 0), oldest: rows.length - 1, newest: 0}[event.to]); break;
    case 'select':
      for (const row of windowsOf(before).filter(item => item.interval_key === event.row)) {
        if (rows.includes(event.row)) facts.focus = event.row;
        effects.push({kind: 'select', window: row.window_id});
      }
      break;
    case 'answer': {
      facts.page = event.page;
      facts.failed = false;
      const shown = pointsOf(facts), latest = shown.find(row => row.window_id === event.page.latest_window_id);
      if (!shown.some(row => row.interval_key === before.focus)) facts.focus = (latest ?? shown[0])?.interval_key ?? null;
      break;
    }
    case 'refused':
      if (before.cursor !== null) read({cursor: null, notice: true});
      else if (before.metric !== 'posts') read({metric: 'posts'});
      else { Object.assign(facts, ENDED, {failed: true}); effects.push({kind: 'end', key: keyOf(before)}); }
      break;
    case 'failed': if (before.page === null) facts.failed = true; break;
    case 'ended': {
      const nothing = event.reason === null && before.page === null;
      if (!nothing) Object.assign(facts, ENDED, {failed: event.reason !== null});
      break;
    }
    default: throw new Error(event.type);
  }
  return {facts, effects};
}

/** The control table of AC13 for the facts. */
const table = facts => ({metric: facts.topic !== null, size: facts.topic !== null, table: facts.topic !== null, older: facts.page !== null && facts.page.next_cursor !== null,
  newest: facts.topic !== null && facts.cursor !== null, retry: facts.failed, rows: windowsOf(facts).map(row => row.interval_key), points: pointsOf(facts).map(row => row.interval_key)});

/** The class of a state in the control table: no open topic, a shown page, the failure state, or a read with no answer yet. */
const classOf = facts => (facts.topic === null ? 'closed' : facts.page !== null ? 'page' : facts.failed ? 'failure' : 'loading');

export function checkHistory({reduceHistory, initialHistory, offers, readKey}, {depth = 9, limit = 400_000, firstOnly = false} = {}) {
  const started = process.hrtime.bigint(), violations = {}, paths = {}, seen = new Set(), controls = {}, sets = new Map();
  let transitions = 0, states = 0;

  /** The first fact of the reducer state that is not the fact of the oracle, or null. */
  function compare(state, facts) {
    const failed = state.failure !== null;
    for (const [rule, actual, wanted] of [['HF1 metric', state.metric, facts.metric], ['HF2 size', state.size, facts.size], ['HF3 cursor', state.cursor, facts.cursor],
      ['HF4 page entry', JSON.stringify(state.page), JSON.stringify(facts.page)], ['FR failure state', failed, facts.failed], ['HF5 selection', state.selection, facts.selection],
      ['HF6 focus row', state.focus, facts.focus], ['HF7 restart notice', state.notice, facts.notice], ['HF8 open table', state.table, facts.table],
      ['read key', readKey(state), keyOf(facts)]]) if (actual !== wanted) return rule;
    const offered = offers(state), wanted = table(facts);
    for (const name of Object.keys(wanted)) if (JSON.stringify(offered[name]) !== JSON.stringify(wanted[name])) return `offers ${name}`;
    return Object.keys(offered).length === Object.keys(wanted).length ? null : 'offers has another control';
  }
  function dispatch(w, name, event) {
    seen.add(name);
    const {facts, effects} = expected(w.facts, event), result = reduceHistory(w.state, event);
    const same = JSON.stringify(facts) === JSON.stringify(w.facts) && !effects.length;
    let broken = compare(result.state, facts);
    if (broken === null && JSON.stringify(result.effects) !== JSON.stringify(effects)) broken = 'effects';
    if (broken === null && same && result.state !== w.state) broken = 'a new state object for no change';
    if (broken !== null) w.broken = `${broken}: ${name}`;
    w.state = result.state;
    w.facts = facts;
    for (const effect of effects) {
      if (effect.kind === 'read') w.net = [...w.net.filter(item => item.old), ...w.net.filter(item => !item.old).map(item => ({...item, old: true}))].slice(-1).concat({...pick(facts), old: false});
      if (effect.kind === 'end' || effect.kind === 'close') w.net = w.net.map(item => ({...item, old: true})).slice(-1);
    }
  }
  const pick = ({topic, metric, size, cursor}) => ({topic, metric, size, cursor});

  function moves(w) {
    const out = [], {facts, server} = w, offered = table(facts), current = keyOf(facts);
    const act = (name, event) => out.push([name, next => dispatch(next, name, event)]);
    for (const [name, topic] of [['openA', 'a'], ['openB', 'b'], ['leave', null]]) if (facts.topic !== topic) act(name, {type: 'address', topic, window: topic === 'b' ? id(5) : null});
    if (facts.topic !== null) {
      const windows = [id(9), id(7)].filter(item => item !== facts.selection);
      for (const item of windows) act('selectAddress', {type: 'address', topic: facts.topic, window: item});
      if (facts.selection !== null) act('clearAddress', {type: 'address', topic: facts.topic, window: null});
      act('metric', {type: 'metric', metric: facts.metric === 'posts' ? 'stub' : 'posts'});
      act('size', {type: 'size', size: facts.size === 12 ? 6 : 12});
      act(facts.table ? 'tableClose' : 'tableOpen', {type: 'table', open: !facts.table});
      for (const name of ['older', 'newest', 'retry']) if (offered[name]) act(name, {type: name});
      for (const row of offered.rows) act('select', {type: 'select', row});
      if (offered.points.length) {
        act('focus', {type: 'focus', row: offered.points.at(-1)});
        for (const to of ['older', 'newer', 'oldest', 'newest']) act(`move${to[0].toUpperCase()}${to.slice(1)}`, {type: 'move', to});
      }
      // The timer of the freshness controller: one more read of the shown key.
      if (!w.net.some(item => !item.old)) out.push(['timer', next => { seen.add('timer'); next.net = [...next.net, {...pick(facts), old: false}]; }]);
      if (facts.page !== null) for (const reason of REASONS) act(reason, {type: 'ended', key: current, reason});
      act('invalidated', {type: 'ended', key: current, reason: null});
      act('otherEnded', {type: 'ended', key: `${current}x`, reason: 'expired'});
    }
    const change = (name, fields) => out.push([name, next => { seen.add(name); next.server = {...server, ...fields}; }]);
    if (!server.written) change('writer', {written: true});
    if (server.epoch < 1) change('policy', {epoch: server.epoch + 1});
    if (!server.restarted) change('restart', {restarted: true});
    if (!server.fault) change('fault', {fault: true});
    w.net.forEach((item, index) => {
      const key = keyOf(item), page = serve(server, item), other = key !== current;
      const deliver = (name, event) => out.push([name, next => { next.net = next.net.filter((_, at) => at !== index); dispatch(next, name, {...event, key}); }]);
      // A read that the controller stopped can still give its answer to the reducer; its key is then not the current key.
      if (item.old && !other) return;
      if (page === null) deliver(other ? 'otherRefused' : 'refused', {type: 'refused'}); else deliver(other ? 'otherAnswer' : 'answer', {type: 'answer', page});
      deliver(other ? 'otherLost' : 'lost', {type: 'failed'});
    });
    return out;
  }
  /** Whether the reducer keeps the state object and gives no effect; a reducer that throws does not. */
  const ignores = (state, event) => {
    try {
      const result = reduceHistory(state, event);
      return result.state === state && result.effects.length === 0;
    } catch { return false; }
  };
  /** E86: each control event that the table does not give changes nothing. S21-GF3: an unknown event type changes nothing. */
  function inspect(w) {
    const offered = table(w.facts);
    const events = [...['older', 'newest', 'retry'].filter(name => !offered[name]).map(type => ({type})), ...(offered.metric ? [] : [{type: 'metric', metric: 'stub'}, {type: 'size', size: 6}, {type: 'table', open: true}]),
      {type: 'size', size: 7}, {type: 'select', row: 'missed:90'}, {type: 'focus', row: 'missed:90'}, {type: 'select', row: 'window:99'}, {type: 'focus', row: 'window:7'}, {type: 'focus', row: 'window:10'},
      ...(offered.points.length ? [] : ['older', 'newer', 'oldest', 'newest'].map(to => ({type: 'move', to})))];
    for (const event of events) {
      const result = reduceHistory(w.state, event);
      if (result.state !== w.state || result.effects.length) return `not offered: ${event.type}`;
    }
    for (const type of UNKNOWN) if (!ignores(w.state, {type, key: keyOf(w.facts)})) return `unknown event: ${type}`;
    return null;
  }

  /** Count one reached state in the control table and in the total of each control that it offers. */
  function count(facts) {
    const names = Object.entries(table(facts)).filter(([, on]) => on === true || Array.isArray(on) && on.length > 0).map(([name]) => name);
    const key = JSON.stringify([classOf(facts), names]);
    sets.set(key, (sets.get(key) ?? 0) + 1);
    for (const name of names) controls[name] = (controls[name] ?? 0) + 1;
  }

  const visited = new Set();
  const enter = w => {
    const key = createHash('sha1').update(JSON.stringify([w.facts, w.state, w.server, w.net])).digest('latin1').slice(0, 12);
    if (visited.has(key)) return false;
    visited.add(key);
    states += 1;
    count(w.facts);
    return true;
  };
  const report = (text, w, name) => {
    violations[text] = (violations[text] ?? 0) + 1;
    if (text in paths) return;
    paths[text] = [name];
    for (let at = w.trail; at !== null; at = at.from) paths[text].unshift(at.name);
  };
  const done = (level, exhausted) => ({states, transitions, depth: level, exhausted, seconds: Number(process.hrtime.bigint() - started) / 1e9, violations, paths, seen: [...seen].sort(), controls,
    controlTable: [...sets].sort(([first], [second]) => (first < second ? -1 : 1)).map(([key, number]) => { const [state, names] = JSON.parse(key); return {state, controls: names, states: number}; })});
  let frontier = [{state: initialHistory(), facts: {topic: null, ...FRESH}, server: {written: false, epoch: 0, restarted: false, fault: false}, net: [], broken: null, trail: null}];
  frontier.forEach(enter);
  const [first] = frontier, wrong = compare(first.state, first.facts);
  if (wrong !== null) {
    report(`${wrong}: start`, first, 'start');
    if (firstOnly) return done(0, false);
  }
  for (let level = 1; level <= depth; level += 1) {
    const following = [];
    for (const w of frontier) {
      for (const [name, make] of moves(w)) {
        const next = {...w, broken: null, trail: {name, from: w.trail}};
        make(next);
        transitions += 1;
        const text = next.broken ?? (enter(next) ? inspect(next) : undefined);
        if (text) {
          report(text, w, name);
          if (firstOnly) return done(level, false);
        } else if (text === null) following.push(next);
        if (states > limit) return done(level, false);
      }
    }
    frontier = following;
  }
  return done(depth, true);
}

if (process.argv[1] !== undefined && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const at = process.argv.indexOf('--depth');
  const module = await import(new URL('../../src/smi_review/static/client/monitoring-history.mjs', import.meta.url));
  const {violations, paths, seen, controlTable, ...values} = checkHistory(module, at > 0 ? {depth: Number(process.argv[at + 1]), limit: 5_000_000} : {});
  console.log(JSON.stringify(values));
  for (const {state, controls, states} of controlTable) console.log(`${state}: ${controls.join(', ') || 'no control'}: ${states} states`);
  for (const text of Object.keys(violations)) console.log(`${violations[text]} x ${text}\n    ${paths[text].join(' > ')}`);
  const missing = ALPHABET.filter(name => !seen.includes(name));
  if (missing.length > 0) console.log(`not seen: ${missing.join(', ')}`);
  process.exitCode = Object.keys(violations).length > 0 ? 1 : 0;
}
