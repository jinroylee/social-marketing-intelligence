/** S21 AC10, AC11, AC13, AC16: the interval history reducer against its model, one mutation for each rule, the chart rows, the geometry and
 * the display schema. The expected numbers are literals of the contract. */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';

import {catalogs} from '../../src/smi_review/static/client/catalogs.mjs';
import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import * as display from '../../src/smi_review/static/client/monitoring-history-display.mjs';
import * as history from '../../src/smi_review/static/client/monitoring-history.mjs';
import {ALPHABET, checkHistory, UNKNOWN} from './monitoring-history-check.mjs';
import {HISTORY} from './monitoring-history-values.mjs';

const {chartLayout, chartRows, initialHistory, offers, readKey, reduceHistory} = history;
const {HISTORY_DISPLAY, HISTORY_MAPS, historyDisplay, numberText} = display;
const CLIENT = new URL('../../src/smi_review/static/client/', import.meta.url);
const SOURCE = readFileSync(new URL('monitoring-history.mjs', CLIENT), 'utf8');
const EN = createI18n(undefined, 'en'), KO = createI18n(undefined, 'ko');
const copy = value => structuredClone(value);
const clock = row => new Date(row.end).toISOString().slice(11, 16);
const DAY = '2026-10-28';

/** The one run of the checker at its default profile that the tests share. */
let finished = null;
const defaultRun = () => (finished ??= checkHistory(history));

test('AC16, E87: each order of the events to the default depth keeps each rule', t => {
  const report = defaultRun(), {states, transitions, depth, seconds, controls} = report;
  t.diagnostic(`interval history checker: ${JSON.stringify({states, transitions, depth, seconds, controls})}`);
  assert.deepEqual(report.violations, {});
  assert.deepEqual(ALPHABET.filter(name => !report.seen.includes(name)), []);
  assert.deepEqual([report.depth, report.exhausted], [9, true]);
  assert.ok(report.states > 100_000, String(report.states));
  for (const name of ['metric', 'size', 'table', 'older', 'newest', 'retry', 'rows', 'points']) assert.ok(report.controls[name] > 100, name);
});

test('AC16, S21-R1-C2: the run writes the controls offered for each class of state', t => {
  const report = defaultRun(), rows = report.controlTable, open = ['metric', 'size', 'table'];
  assert.ok(Array.isArray(rows) && rows.length > 0);
  for (const {state, controls, states} of rows) t.diagnostic(`${state}: ${controls.join(', ') || 'none'}: ${states} states`);
  assert.equal(new Set(rows.map(({state, controls}) => JSON.stringify([state, controls]))).size, rows.length, 'one line for each distinct set');
  assert.equal(rows.reduce((sum, item) => sum + item.states, 0), report.states);
  assert.deepEqual([...new Set(rows.map(item => item.state))].sort(), ['closed', 'failure', 'loading', 'page']);
  for (const {state, controls, states} of rows) {
    const has = name => controls.includes(name);
    assert.ok(Number.isInteger(states) && states > 0);
    // AC13: a closed panel offers nothing, retry needs the failure state, and Older and a selection need a shown page.
    if (state === 'closed') assert.deepEqual(controls, []); else assert.ok(open.every(has), state);
    assert.equal(has('retry'), state === 'failure');
    if (state !== 'page') assert.ok(!has('older') && !has('rows') && !has('points'), state);
    if (has('points')) assert.ok(has('rows'));
  }
  assert.ok(rows.some(item => item.state === 'page' && item.controls.includes('older') && !item.controls.includes('newest')));
  for (const [name, count] of Object.entries(report.controls)) {
    assert.equal(rows.filter(item => item.controls.includes(name)).reduce((sum, item) => sum + item.states, 0), count, name);
  }
});

const TURN = 'return turn(state, {metric, cursor: null, notice: false});', SIZE = 'return turn(state, {size, cursor: null, notice: false});';
const OLDER = 'turn(state, {cursor: state.page.next_cursor, notice: false})', NEWEST = 'turn(state, {cursor: null, notice: false}) : step(state); },\n  retry';
const REFUSED = "return step(changed(state, {page: null, focus: null, failure: UNAVAILABLE}), {kind: 'end', key: readKey(state)});";
const ENDED = 'return step(changed(state, {page: null, focus: null, failure: reason}));';
const OPENED = "const next = {...initialHistory(), topic, selection};";
const ANSWER = 'failure: null, focus: focusRow(shown, state.focus)}));';
/** `[rule, the fact that the checker names, old text, new text]`: one mutation for each start and each end of HF1 to HF8, FR1 to FR4, the
 * rule for another read key and each control. */
const MUTATIONS = [
  ['HF1 topic opened or left', 'HF1', OPENED, 'const next = {...initialHistory(), topic, selection, metric: state.metric};'],
  ['HF1 metric chosen', 'HF1', TURN, 'return turn(state, {cursor: null, notice: false});'],
  ['HF2 topic opened or left', 'HF2', OPENED, 'const next = {...initialHistory(), topic, selection, size: state.size};'],
  ['HF2 size chosen', 'HF2', SIZE, 'return turn(state, {cursor: null, notice: false});'],
  ['HF3 older', 'HF3', OLDER, 'turn(state, {cursor: null, notice: false})'],
  ['HF3 newest', 'HF3', NEWEST, 'turn(state, {notice: false}) : step(state); },\n  retry'],
  ['HF3 metric chosen', 'HF3', TURN, 'return turn(state, {metric, notice: false});'],
  ['HF3 size chosen', 'HF3', SIZE, 'return turn(state, {size, notice: false});'],
  ['HF3 topic left', 'HF3', OPENED, 'const next = {...initialHistory(), topic, selection, cursor: state.cursor};'],
  ['HF4 answer', 'HF4', '{page: shown, failure: null, focus: focusRow', '{failure: null, focus: focusRow'],
  ['HF4 another read key', 'HF4', 'changed(next, {page: null, failure: null, focus: null})', 'changed(next, {failure: null, focus: null})'],
  ['HF4 lease ended', 'HF4', ENDED, 'return step(changed(state, {focus: null, failure: reason}));'],
  ['HF4 lease ended unavailable', 'HF4', 'ended(state, {reason}) {', 'ended(state, {reason}) { if (reason === UNAVAILABLE) return step(state);'],
  ['HF4 refused', 'HF4', REFUSED, "return step(changed(state, {focus: null, failure: UNAVAILABLE}), {kind: 'end', key: readKey(state)});"],
  ['HF4 topic left', 'HF4', OPENED, 'const next = {...initialHistory(), topic, selection, page: state.page};'],
  ['HF5 address with and without a window', 'HF5', 'return step(changed(state, {selection}));', 'return step(state);'],
  ['HF5 another view', 'HF5', 'const selection = topic === null ? null : window;', 'const selection = window ?? state.selection;'],
  ['HF6 latest row', 'HF6', 'rows.find(item => item.window === page.latest_window_id) ?? rows[0]', 'rows.at(-1)'],
  ['HF6 newest row', 'HF6', 'page.latest_window_id) ?? rows[0])', 'page.latest_window_id))'],
  ['HF6 the row stays', 'HF6', 'if (rows.some(item => item.row === before)) return before;', ''],
  ['HF6 the row leaves the page', 'HF6', 'if (rows.some(item => item.row === before)) return before;', 'if (before !== null) return before;'],
  ['HF6 move', 'HF6', 'older: Math.min(at + 1, last), newer: Math.max(at - 1, 0)', 'older: Math.max(at - 1, 0), newer: Math.min(at + 1, last)'],
  ['HF6 Home and End', 'HF6', 'oldest: last, newest: 0', 'oldest: 0, newest: last'],
  ['HF6 focus', 'HF6', 'offers(state).points.includes(row) ? changed(state, {focus: row}) : state', 'state'],
  ['HF6 select', 'HF6', "step(changed(state, {focus: item.drawn ? row : state.focus}), {kind: 'select'", "step(state, {kind: 'select'"],
  ['HF6 select of a row with no point', 'HF6', 'item.drawn ? row : state.focus', 'row'],
  ['HF6 focus of a row with no point', 'not offered: focus', 'offers(state).points.includes(row)', 'offers(state).rows.includes(row)'],
  ['HF6 page with a row with no point', 'HF6', 'selectable(page).filter(item => item.drawn)', 'selectable(page)'],
  ['HF6 page entry ended', 'HF6', ENDED, 'return step(changed(state, {page: null, failure: reason}));'],
  ['HF7 restart notice', 'HF7', 'turn(state, {cursor: null, notice: true})', 'turn(state, {cursor: null})'],
  ['HF7 metric chosen', 'HF7', TURN, 'return turn(state, {metric, cursor: null});'],
  ['HF7 size chosen', 'HF7', SIZE, 'return turn(state, {size, cursor: null});'],
  ['HF7 older', 'HF7', OLDER, 'turn(state, {cursor: state.page.next_cursor})'],
  ['HF7 newest', 'HF7', NEWEST, 'turn(state, {cursor: null, notice: state.cursor !== null}) : step(state); },\n  retry'],
  ['HF7 topic left', 'HF7', OPENED, 'const next = {...initialHistory(), topic, selection, notice: state.notice};'],
  ['HF8 opened', 'HF8', '{table: open === true}', '{table: false}'],
  ['HF8 closed', 'HF8', '{table: open === true}', '{table: true}'],
  ['HF8 topic left', 'HF8', OPENED, 'const next = {...initialHistory(), topic, selection, table: state.table};'],
  ['FR1', 'HF1', 'if (state.cursor !== null) return turn(state, {cursor: null, notice: true});', 'if (state.cursor !== null) return turn(state, {metric: POSTS, cursor: null, notice: true});'],
  ['FR2', 'HF1', 'if (state.metric !== POSTS) return turn(state, {metric: POSTS});', ''],
  ['FR3', 'FR failure', REFUSED, "return step(changed(state, {page: null, focus: null}), {kind: 'end', key: readKey(state)});"],
  ['FR3 the lease ends', 'effects', REFUSED, 'return step(changed(state, {page: null, focus: null, failure: UNAVAILABLE}));'],
  ['FR4 with a lease', 'FR failure', 'step(state.page === null ? changed(state, {failure: state.failure ?? UNAVAILABLE}) : state)', 'step(changed(state, {failure: UNAVAILABLE}))'],
  ['FR4 with no lease', 'FR failure', 'step(state.page === null ? changed(state, {failure: state.failure ?? UNAVAILABLE}) : state)', 'step(state)'],
  ['a failure ends with an answer', 'FR failure', ANSWER, 'focus: focusRow(shown, state.focus)}));'],
  ['an answer of another read key', '', '(state.topic === null || event.key !== readKey(state))', '(state.topic === null)'],
  ['offers metric', 'offers metric', 'return {metric: open,', 'return {metric: true,'],
  ['offers size', 'offers size', 'size: open, table', 'size: true, table'],
  ['offers table', 'offers table', 'table: open, older', 'table: true, older'],
  ['offers older', 'offers older', "older: typeof state.page?.next_cursor === 'string'", 'older: state.page !== null'],
  ['offers newest', 'offers newest', 'newest: open && state.cursor !== null', 'newest: open'],
  ['offers retry', 'offers retry', 'retry: open && state.failure !== null', 'retry: open && state.page === null'],
  ['offers points', 'offers points', 'filter(item => item.drawn).map(item => item.row)};', 'map(item => item.row)};'],
  ['offers rows', 'offers rows', 'rows: selectable(state.page).map(item => item.row)', 'rows: items(state.page?.intervals).map(item => item.interval_key)'],
];
/** Import the reducer with one text changed. The module comes from memory, so its relative imports get absolute addresses. */
const mutated = (from, to) => import('data:text/javascript;base64,' + Buffer.from(SOURCE.replace(from, () => to).replace(/from '\.\/([^']+)'/g, (_, name) => `from '${new URL(name, CLIENT).href}'`)).toString('base64'));

test('AC16, E87: the checker finds each mutation and names its rule', async () => {
  assert.ok(MUTATIONS.length >= 45);
  assert.equal(new Set(MUTATIONS.map(([rule]) => rule)).size, MUTATIONS.length);
  for (const [rule, named, from, to] of MUTATIONS) {
    assert.equal(SOURCE.split(from).length, 2, `${rule}: the text to change occurs one time`);
    const {violations, paths} = checkHistory(await mutated(from, to), {firstOnly: true});
    const [text] = Object.keys(violations);
    assert.ok(text?.startsWith(named), `${rule}: ${text} ${JSON.stringify(paths)}`);
  }
});

/** `[rule, new text]`: two reducers that break the rule for an unknown event type. */
const UNKNOWN_GUARD = 'if (!Object.hasOwn(EVENTS, event.type)) return step(state);';
const UNKNOWN_MUTATIONS = [['no guard', ''], ['a new state object', 'if (!Object.hasOwn(EVENTS, event.type)) return step({...state});']];

test('AC16, S21-GF3: the checker finds a reducer that does not ignore an unknown event type', async () => {
  assert.equal(SOURCE.split(UNKNOWN_GUARD).length, 2, 'the text to change occurs one time');
  for (const [rule, to] of UNKNOWN_MUTATIONS) {
    const [text] = Object.keys(checkHistory(await mutated(UNKNOWN_GUARD, to), {firstOnly: true}).violations);
    assert.ok(text?.startsWith('unknown event: '), `${rule}: ${text}`);
  }
});

// Named journeys of the reducer ------------------------------------------------------------------------------------------------

/** One panel state with its effects: `run(event)` applies an event, and `answer(data)` gives the current read key an answer. */
function session(topic = 'cushion', window = null) {
  const s = {state: initialHistory(), effects: []};
  s.run = event => { const step = reduceHistory(s.state, event); s.state = step.state; s.effects = step.effects; return s; };
  s.answer = data => s.run({type: 'answer', key: readKey(s.state), page: data});
  return s.run({type: 'address', topic, window});
}
const page = name => copy(HISTORY[name].data);

test('E77, E78: another metric clears the cursor and reads its newest page; only the answer of the current key shows', () => {
  const s = session().answer(page('six1'));
  s.run({type: 'older'});
  assert.equal(s.state.cursor, HISTORY.six1.data.next_cursor);
  s.answer(page('six2'));
  const old = readKey(s.state);
  s.run({type: 'metric', metric: 'controversy_inputs'});
  assert.deepEqual([s.state.cursor, s.state.page, s.effects], [null, null, [{kind: 'read', key: 'monitoring-history:cushion:controversy_inputs:12:'}]]);
  const waiting = s.state;
  for (const type of ['answer', 'refused', 'failed', 'ended']) assert.equal(s.run({type, key: old, page: page('six2'), reason: 'expired'}).state, waiting, type);
  assert.equal(s.answer(page('inputs')).state.page.metric.metric_key, 'controversy_inputs');
  assert.equal(s.run({type: 'answer', key: old, page: page('six2')}).state.page.metric.metric_key, 'controversy_inputs');
});

test('AC13, S21-GF3: an unknown event type gives the same state object and no effect in each kind of state', () => {
  const failed = session(), closed = {state: initialHistory()};
  failed.run({type: 'failed', key: readKey(failed.state)});
  const states = [closed, session(), session().answer(page('six1')), failed].map(item => item.state);
  assert.deepEqual(states.map(state => [state.topic !== null, state.page !== null, state.failure !== null]), [[false, false, false], [true, false, false], [true, true, false], [true, false, true]]);
  assert.equal(UNKNOWN.length, 6);
  for (const state of states) {
    for (const type of [...UNKNOWN, undefined, null, 7]) {
      const result = reduceHistory(state, {type, key: readKey(state), reason: 'expired', page: page('six1')});
      assert.equal(result.state, state, String(type));
      assert.deepEqual(result.effects, [], String(type));
    }
  }
});

test('AC13, S21-GF2: each reason of `ended` sets the failure state with a retry; `failed` with a page shown changes nothing', () => {
  for (const reason of ['withheld', 'expired', 'invalid_metadata', 'unavailable']) {
    const s = session().answer(page('six1')), shown = s.state;
    assert.equal(s.run({type: 'failed', key: readKey(shown)}).state, shown, reason);
    assert.equal(offers(shown).retry, false, reason);
    s.run({type: 'ended', key: readKey(shown), reason});
    assert.deepEqual([s.state.page, s.state.failure, offers(s.state).retry, s.effects], [null, reason, true, []]);
  }
});

test('E79, E80: a refused page restarts at the newest page with the notice; a refused metric goes to posts, and a second refusal does not loop', () => {
  const s = session().answer(page('six1')).run({type: 'older'}).answer(page('six2'));
  s.run({type: 'refused', key: readKey(s.state)});
  assert.deepEqual([s.state.cursor, s.state.page, s.state.notice, s.effects.length], [null, null, true, 1]);
  assert.equal(s.answer(page('six1')).state.notice, true);
  assert.equal(s.run({type: 'size', size: 6}).state.notice, false);
  const m = session().run({type: 'metric', metric: 'stub_metric'});
  m.run({type: 'refused', key: readKey(m.state)});
  assert.deepEqual([m.state.metric, m.state.failure, m.effects.map(item => item.kind)], ['posts', null, ['read']]);
  m.run({type: 'refused', key: readKey(m.state)});
  assert.deepEqual([m.state.metric, m.state.failure !== null, m.effects.map(item => item.kind), offers(m.state).retry], ['posts', true, ['end'], true]);
});

test('E85, E86: a new topic starts with the initial facts; a late answer and a control that is not offered change nothing', () => {
  const s = session().run({type: 'metric', metric: 'controversy_inputs'}).run({type: 'size', size: 24}).run({type: 'table', open: true}), old = readKey(s.state);
  s.run({type: 'address', topic: 'serum', window: null});
  assert.deepEqual(s.state, {...initialHistory(), topic: 'serum'});
  const fresh = s.state;
  for (const event of [{type: 'answer', key: old, page: page('page')}, {type: 'older'}, {type: 'newest'}, {type: 'retry'}, {type: 'move', to: 'older'}, {type: 'size', size: 7},
    {type: 'select', row: 'window:x'}, {type: 'metric', metric: ''}]) {
    assert.equal(s.run(event).state, fresh, event.type);
    assert.deepEqual(s.effects, [], event.type);
  }
  s.run({type: 'address', topic: null, window: null});
  assert.deepEqual([s.state, readKey(s.state), s.effects], [initialHistory(), null, [{kind: 'close'}]]);
});

// Rows -------------------------------------------------------------------------------------------------------------------------

const h1 = (name = 'page', selection = null) => chartRows(page(name), selection);
const zero = `0 posts, zero eligible observations in this bounded sample`;

test('E02, E19: the rows of H1 have the value texts of the contract and a reason in place of each missing number', () => {
  const rows = h1();
  assert.deepEqual(rows.map(clock), ['13:00', '12:00', '11:00', '10:00', '09:00', '08:00', '07:00', '06:00']);
  assert.deepEqual(rows.map(row => row.texts.value.text(EN)), [EN.t('monitoring.historyReason.due_not_attempted'), 'at least 2 posts', EN.t('monitoring.historyReason.no_active_schedule'),
    EN.t('monitoring.historyReason.due_not_attempted'), EN.t('monitoring.historyReason.attempt_uncertain'), 'at least 10 posts', zero, '3 posts']);
  assert.deepEqual(rows.map(row => row.marker), ['missing', 'lower', 'unscheduled', 'missing', 'missing', 'lower', 'zero', 'value']);
  const empty = rows.filter(row => row.number === null);
  assert.equal(empty.length, 4);
  for (const row of empty) assert.doesNotMatch(row.texts.value.text(EN), /[0-9]/);
  assert.deepEqual(rows.map(row => row.latest), [false, true, false, false, false, false, false, false]);
});

test('E18: a metric with no method gives its reason in each row, and no tick, line or number', () => {
  const rows = h1('notInstalled'), layout = chartLayout(rows);
  assert.equal(rows.length, 8);
  for (const row of rows) assert.equal(row.texts.value.text(EN), EN.t('monitoring.historyMetricReason.method_not_installed'));
  assert.deepEqual([layout.values, layout.lines, rows.filter(row => row.number !== null)], [[], [], []]);
});

test('E66, AC11: a damaged or an unknown value has its text and is never a number', () => {
  const unreadable = EN.t('monitoring.value.unreadable'), cases = [
    [row => { row.point.value = '7'; }, unreadable], [row => { row.point.value = -1; }, unreadable], [row => { row.point.value = true; }, unreadable], [row => { row.point = []; }, unreadable],
    [row => { row.point = {state: 'unreadable', code: 'monitoring_value_unreadable'}; }, unreadable], [row => { row.point.bound = 'about'; }, 'Unrecognized value'], [row => { row.point.bound = null; }, unreadable],
    [row => { row.point.value = null; row.point.reason = null; }, unreadable], [row => { row.point.value = null; row.point.reason = 'future'; }, 'Unrecognized value'],
    [row => { row.point = null; row.reason = 7; }, unreadable]];
  for (const [change, text] of cases) {
    const data = page('page');
    change(data.intervals[7]);
    const row = chartRows(data)[7];
    assert.deepEqual([row.number, row.texts.value.text(EN)], [null, text], String(change));
    assert.equal(chartLayout(chartRows(data)).points.find(point => point.row.key === row.key).y, 208);
  }
  const data = page('page');
  Object.assign(data.intervals[7], {status: 'future_status', reason: 7, interval_start: 5});
  const row = chartRows(data)[7];
  assert.deepEqual([row.texts.status.text(EN), row.texts.reason.text(EN), row.texts.start.text(EN), row.start], ['Unrecognized value', unreadable, unreadable, null]);
  for (const bad of [null, {}, {intervals: 7}, {intervals: {state: 'unreadable'}}]) assert.deepEqual(chartRows(bad), []);
  assert.equal(chartRows({intervals: [null, 5, []]}).length, 3);
});

test('E66, S21-R1-C5: an unknown status alone draws no number', () => {
  const unreadable = EN.t('monitoring.value.unreadable'), known = chartRows(page('page'))[1];
  assert.deepEqual([known.number, known.marker, known.texts.numerator.text(EN), known.texts.denominator.text(EN), known.texts.support.text(EN)], [2, 'lower', '2', '2', '2 captures support this value']);
  for (const [status, text] of [['future_status', 'Unrecognized value'], ['constructor', 'Unrecognized value'], [7, unreadable], [{}, unreadable], [null, unreadable], [undefined, unreadable], [[], unreadable]]) {
    const data = page('page'), name = JSON.stringify(status) ?? 'no status';
    data.intervals[1].status = status;
    data.intervals[1].point.measurement_age_seconds = 600;
    const rows = chartRows(data), row = rows[1], {texts} = row;
    assert.deepEqual([row.number, row.marker, texts.status.text(EN)], [null, 'none', text], name);
    for (const field of ['value', 'numerator', 'denominator', 'support', 'age']) assert.equal(texts[field].text(EN), unreadable, `${name} ${field}`);
    const layout = chartLayout(rows);
    assert.equal(layout.points.find(point => point.row.key === row.key).y, 208, name);
    assert.deepEqual(rows.filter((_, index) => index !== 1).map(item => item.number), [null, null, null, null, 10, 0, 3], name);
    // A null point keeps its reason, and a row with no point keeps the reason of the row.
    Object.assign(data.intervals[1].point, {value: null, bound: null, numerator: null, denominator: null, support_ids: [], measurement_age_seconds: null, reason: 'not_assessed'});
    assert.equal(chartRows(data)[1].texts.value.text(EN), EN.t('monitoring.historyPointReason.not_assessed'), name);
    data.intervals[0].status = status;
    assert.equal(chartRows(data)[0].texts.value.text(EN), EN.t('monitoring.historyReason.due_not_attempted'), name);
  }
});

test('E101, E113: latest and selected are facts of the window ID and not of the order', () => {
  const data = page('page'), [selected] = data.intervals.filter(row => row.interval_end.includes('T06:00'));
  data.intervals.reverse();
  const rows = chartRows(data, selected.window_id);
  assert.deepEqual(rows.filter(row => row.latest).map(clock), ['12:00']);
  assert.deepEqual(rows.filter(row => row.selected).map(clock), ['06:00']);
  const both = chartRows(page('revoked'), HISTORY.revoked.data.latest_window_id).filter(row => row.latest && row.selected);
  assert.deepEqual(both.map(row => [clock(row), row.marker]), [['12:00', 'none']]);
});

// Geometry ---------------------------------------------------------------------------------------------------------------------

/** One hand-made row with the keys of the owner `MonitoringHistory._intervals` and a point of `_count_point`. */
const row = (start, end, value, {bound = 'exact', joins = true, status = 'collected', number = 1} = {}) => ({interval_key: `window:${end}`, interval_start: start, interval_end: end, interval_count: 1, status, reason: null,
  window_id: `00000000-0000-4000-8000-${String(number).padStart(12, '0')}`, joins_previous: joins, point: {...copy(HISTORY.page.data.intervals[7].point), value, bound}});
const at = time => `${DAY}T${time}:00+00:00`;
const layoutOf = (...rows) => chartLayout(chartRows({metric: HISTORY.page.data.metric, intervals: rows}));

test('E03, E04, E05: the lines, the points, the ticks and the labels of H1', () => {
  const layout = chartLayout(h1());
  assert.deepEqual(layout.points.map(point => [clock(point.row), point.x, point.y]), [['06:00', 137, 139.2], ['07:00', 218, 192], ['08:00', 299, 16], ['09:00', 380, 208], ['10:00', 461, 208],
    ['11:00', 542, 208], ['12:00', 623, 156.8], ['13:00', 704, 208]]);
  assert.deepEqual(layout.lines, [{x1: 218, y1: 192, x2: 299, y2: 16}, {x1: 137, y1: 139.2, x2: 218, y2: 192}]);
  assert.deepEqual(layout.values.map(item => item.value), [0, 2, 4, 6, 8, 10]);
  assert.deepEqual(layout.times.map(item => [item.time, item.date]), [['06:00', DAY], ['09:00', null], ['12:00', null]]);
  const selected = chartLayout(h1('page', HISTORY.page.data.intervals[7].window_id));
  assert.deepEqual(selected.band, {x: 56, width: 81});
});

test('E08: the first page of three rows has no line and no point of an older row', () => {
  const layout = chartLayout(h1('three1'));
  assert.deepEqual([layout.points.map(point => clock(point.row)), layout.lines], [['11:00', '12:00', '13:00'], []]);
});

test('E113: a line needs a value at both ends and `joins_previous` of the newer row', () => {
  const pair = (newer, older) => layoutOf(row(at('07:00'), at('08:00'), 2, newer), row(at('06:00'), at('07:00'), 1, older)).lines.length;
  assert.deepEqual([pair({}, {}), pair({joins: false}, {}), pair({}, {joins: false})], [1, 0, 1]);
  const rows = [row(at('07:00'), at('08:00'), 2), row(at('06:00'), at('07:00'), 1)];
  rows[1].point = {...rows[1].point, value: null, bound: null, reason: 'not_assessed'};
  assert.equal(layoutOf(...rows).lines.length, 0);
});

test('E41, E129, E130: one row fills the range; a row with no start has no point, and no start at all gives no chart', () => {
  const [point] = layoutOf(row(at('05:00'), at('06:00'), 3)).points;
  assert.deepEqual([point.x, point.y], [704, 16]);
  assert.equal(layoutOf(row(null, at('06:00'), 3), row(at('04:00'), at('05:00'), 1)).points.length, 1);
  assert.equal(layoutOf(row(null, at('06:00'), 3)), null);
  assert.equal(chartLayout([]), null);
});

test('E99, E157: the ticks of the value axis', () => {
  const ticks = value => layoutOf(row(at('05:00'), at('06:00'), value)).values.map(item => item.value);
  assert.deepEqual([0, 1, 7, 101, 25.5].map(ticks), [[0, 1], [0, 1], [0, 2, 4, 6, 8], [0, 50, 100, 150], [0, 10, 20, 30]]);
  assert.deepEqual([1e-7, 1234567.891].map(ticks), [[0, 1], [0, 500000, 1000000, 1500000]]);
  const huge = layoutOf(row(at('05:00'), at('06:00'), 1.7e308));
  assert.deepEqual(huge.values.map(item => numberText(item.value)), ['0', '5E307', '1E308', '1.5E308']);
  assert.deepEqual([huge.points[0].y, huge.values.every(item => Number.isFinite(item.y))], [16, true]);
  assert.equal(chartRows({intervals: [row(at('05:00'), at('06:00'), 1e-7)]})[0].marker, 'value');
});

test('E100, E160: at most six time labels, each a multiple of its step in UTC, else the start and the end', () => {
  const labels = (from, to) => layoutOf(row(from, to, 1)).times.map(item => [item.date, item.time]), zone = process.env.TZ;
  try {
    for (const name of ['UTC', 'Asia/Seoul', 'America/New_York']) {
      process.env.TZ = name;
      assert.deepEqual(labels(at('05:00'), at('06:00')), [[DAY, '05:00'], [null, '06:00']]);
      assert.deepEqual(labels('2026-10-28T00:00:00+00:00', '2026-10-29T16:00:00+00:00'), [[DAY, '00:00'], [null, '12:00'], ['2026-10-29', '00:00'], [null, '12:00']]);
      assert.deepEqual(labels(at('05:05'), at('05:15')), [[DAY, '05:05'], [null, '05:15']]);
      assert.deepEqual(labels('0001-01-01T00:00:00+00:00', '2026-01-01T00:00:00+00:00'), [['0001-01-01', '00:00'], ['2026-01-01', '00:00']]);
      const long = labels('2025-01-01T00:00:00+00:00', '2026-02-05T00:00:00+00:00');
      assert.ok(long.length >= 2 && long.length <= 6);
      for (const [date, time] of long) assert.deepEqual([time, Date.parse(date) % (90 * 86400000)], ['00:00', 0], date);
    }
  } finally { if (zone === undefined) delete process.env.TZ; else process.env.TZ = zone; }
});

// Display ----------------------------------------------------------------------------------------------------------------------

test('E158, E159: the number and age texts are equal in EN and KO', () => {
  assert.deepEqual([0, 1e-7, 0.0005, 0.001, 25.5, 1234567.891, 999999999999999, 10 ** 15, 1.7e308].map(numberText),
    ['0', '1E-7', '5E-4', '0.001', '25.5', '1,234,567.891', '999,999,999,999,999', '1E15', '1.7E308']);
  const kind = HISTORY_DISPLAY.fields.intervals.item.fields.point.fields.measurement_age_seconds, ages = [0, 0.5, 59, 90, 3600, 86400, 10 ** 15];
  assert.deepEqual(ages.map(age => historyDisplay(kind, age).text(EN)), ['at most 0 seconds', 'at most 1 second', 'at most 59 seconds', 'at most 2 minutes', 'at most 1 hour', 'at most 1 day',
    'at most 11,574,074,075 days']);
  assert.deepEqual(ages.map(age => historyDisplay(kind, age).text(KO)), ['최대 0초', '최대 1초', '최대 59초', '최대 2분', '최대 1시간', '최대 1일', '최대 11,574,074,075일']);
});

test('E65, E112: each code of each map has an EN and a KO text, and no text holds a code', () => {
  assert.equal(Object.keys(HISTORY_MAPS).length, 13);
  for (const [name, map] of Object.entries(HISTORY_MAPS)) {
    assert.ok(Object.keys(map).length > 0, name);
    for (const code of Object.keys(map)) {
      const texts = [map[code](EN), map[code](KO)];
      assert.ok(texts.every(text => text !== '' && !text.startsWith('monitoring.')), code);
      assert.notEqual(texts[0], texts[1], code);
      if (code.includes('_')) for (const text of texts) assert.equal(text.includes(code), false, code);
    }
  }
});

/** Each leaf of a kind with its path. */
function leaves(kind, path = '') {
  if (kind.kind === 'record') return Object.entries(kind.fields).flatMap(([name, field]) => leaves(field, `${path}.${name}`));
  return kind.kind === 'list' ? leaves(kind.item, `${path}[]`) : [[path, kind]];
}

test('E68: each leaf of the real answers has one kind in the schema, and each kind is total', () => {
  const known = new Map(leaves(HISTORY_DISPLAY)), seen = new Set(), pages = Object.values(HISTORY).filter(item => item.data.intervals);
  assert.ok(pages.length >= 10);
  const walk = (value, path) => {
    if (Array.isArray(value)) { value.forEach(item => walk(item, `${path}[]`)); return; }
    if (value !== null && typeof value === 'object') { for (const [name, item] of Object.entries(value)) walk(item, `${path}.${name}`); return; }
    if (value === null && !known.has(path)) return;
    assert.ok(known.has(path), path);
    seen.add(path);
    const text = historyDisplay(known.get(path), value).text(EN);
    assert.ok(text !== EN.t('monitoring.value.unreadable') && text !== EN.t('monitoring.value.unknown'), `${path}: ${JSON.stringify(value)} ${text}`);
  };
  for (const item of pages) walk(item.data, '');
  assert.deepEqual([...known.keys()].filter(path => !seen.has(path)), []);
  for (const [path, kind] of known) for (const value of [undefined, null, 'x', '', 5, -1, 1.5, NaN, true, [], {}, {state: 'unreadable', code: 'c'}, 'constructor', '__proto__']) {
    for (const tr of [EN, KO]) assert.ok(historyDisplay(kind, value).text(tr).length > 0 || value === '', path);
  }
  const {interval_count: count, activation_id: activation} = HISTORY_DISPLAY.fields.intervals.item.fields;
  for (const kind of [count, activation]) assert.equal(historyDisplay(kind, null).text(EN), EN.t('monitoring.value.none'));
});

test('AC11: an unknown metric key and an unknown version show the unknown text with the code', () => {
  const {metric_key: key, version} = HISTORY_DISPLAY.fields.metric.fields;
  assert.equal(historyDisplay(key, 'stub_metric').text(EN), 'Unrecognized value: stub_metric');
  assert.equal(historyDisplay(version, 'stub-v1').text(KO), '인식되지 않는 값: stub-v1');
});

test('E102: the modules and the styles of the panel use four colours, no markup, no inline style and no network host', () => {
  const css = readFileSync(new URL('../review.css', CLIENT), 'utf8').split('\n').filter(line => line.includes('[data-history-') || line.includes('S21'));
  assert.ok(css.length > 10);
  for (const colour of css.join('\n').match(/#[0-9a-fA-F]{3,8}\b/g)) assert.ok(['#E6002A', '#F4ABAF', '#3E3A39', '#FFFFFF'].includes(colour), colour);
  assert.doesNotMatch(css.join('\n').replace(/\/\*.*?\*\//g, ''), /rgb|hsl|url\(|animation|transition|\bred\b|\bblack\b|\bwhite\b/);
  for (const name of ['monitoring-history.mjs', 'monitoring-history-view.mjs', 'monitoring-history-display.mjs']) {
    const source = readFileSync(new URL(name, CLIENT), 'utf8').replace("'http://www.w3.org/2000/svg'", '');
    assert.doesNotMatch(source, /https?:|innerHTML|\.style\b|'style'|'script'|'iframe'|#[0-9a-fA-F]{6}|fetch\(|localStorage|sessionStorage|setTimeout|setInterval/, name);
  }
  const keys = Object.keys(catalogs.en).filter(key => key.startsWith('monitoring.history'));
  assert.ok(keys.length > 100);
  for (const key of keys) assert.ok(Object.hasOwn(catalogs.ko, key), key);
});
