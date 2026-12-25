/** The interval history of one topic (S21): the pure state model, the chart rows and the chart geometry. No DOM, clock or request.
 *
 * `reduceHistory(state, event)` gives `{state, effects}`; `offers(state)` is the one rule for the controls, and an event that is not
 * offered gives the same state object. The facts are HF1 to HF8 and the failures FR1 to FR4 of AC13:
 * `metric`, `size`, `cursor`, `page` (the page entry), `selection`, `focus` (a row key), `notice` and `table`; `failure` is the
 * reason of the failure state or null.
 *
 * Events of the address and the controls: `address {topic, window}`, `metric {metric}`, `size {size}`, `older`, `newest`, `retry`,
 * `table {open}`, `focus {row}`, `move {to}` (`older`, `newer`, `oldest` or `newest`) and `select {row}`.
 *
 * Events of a read key:
 * - `answer {key, page}`: the page shows, and a failure ends.
 * - `refused {key}`: a 400 answer (FR1 to FR3).
 * - `failed {key}`: another failed read (FR4). With no page it sets the failure state `unavailable`. With a page shown it changes nothing,
 *   because a page shows only while it has a lease.
 * - `ended {key, reason}`: the lease ended, and the page entry ends. The reasons `withheld`, `expired`, `invalid_metadata` and
 *   `unavailable` each set the failure state, and `offers` then gives `retry`. `unavailable` with no page keeps an earlier failure reason.
 *   The reason null sets no failure: another read follows.
 *
 * An event of another read key and an event of an unknown type change nothing: the same state object and no effect.
 *
 * Effects: `read {key}`, `end {key}` (drop the lease of a refused page), `close`, `select {window}` and `focus {row}`.
 */
import {UNAVAILABLE} from './freshness.mjs';
import {HISTORY_DISPLAY, HISTORY_MAPS, historyDisplay, instantOf, numberText, unitText, utcParts} from './monitoring-history-display.mjs';

export const SIZES = Object.freeze([6, 12, 24]);
const POSTS = 'posts', DEFAULT_SIZE = 12;
const UUID = /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/;
const plain = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const items = value => (Array.isArray(value) ? value : []);

export function initialHistory() {
  return {topic: null, metric: POSTS, size: DEFAULT_SIZE, cursor: null, page: null, failure: null, selection: null, focus: null, notice: false, table: false};
}

/** The freshness key of the one read that the state needs, or null with no topic. */
export function readKey(state) {
  return state.topic === null ? null : `monitoring-history:${state.topic}:${state.metric}:${state.size}:${state.cursor ?? ''}`;
}

/** Whether the chart has a marker for the row: a row with no readable start or end has none, and only the table shows it. */
const isDrawn = row => instantOf(row.interval_start) !== null && instantOf(row.interval_end) !== null;
/** The rows with a window, newest first: `{row, window, drawn}`. */
const selectable = page => items(page?.intervals).filter(row => plain(row) && UUID.test(row.window_id)).map(row => ({row: row.interval_key, window: row.window_id, drawn: isDrawn(row)}));

/** The enabled controls. `rows` holds the row keys that can be selected; `points` holds those with a marker, which can also have the focus. */
export function offers(state) {
  const open = state.topic !== null;
  return {metric: open, size: open, table: open, older: typeof state.page?.next_cursor === 'string', newest: open && state.cursor !== null,
    retry: open && state.failure !== null, rows: selectable(state.page).map(item => item.row), points: selectable(state.page).filter(item => item.drawn).map(item => item.row)};
}

const changed = (state, patch) => (Object.keys(patch).every(name => Object.is(state[name], patch[name])) ? state : {...state, ...patch});
const step = (state, ...effects) => ({state, effects});
/** Change the read: the page entry of the old key ends, and one read of the new key starts. */
function turn(state, patch) {
  const next = changed(state, patch);
  if (readKey(next) === readKey(state)) return step(next);
  const loading = changed(next, {page: null, failure: null, focus: null});
  return step(loading, {kind: 'read', key: readKey(loading)});
}
/** The focus row of a page: the row before when the page has a point for it, else the latest row with a point, else the newest one (HF6). */
function focusRow(page, before) {
  const rows = selectable(page).filter(item => item.drawn);
  if (rows.some(item => item.row === before)) return before;
  return (rows.find(item => item.window === page.latest_window_id) ?? rows[0])?.row ?? null;
}

const EVENTS = {
  address(state, {topic, window}) {
    const selection = topic === null ? null : window;
    if (topic === state.topic) return step(changed(state, {selection}));
    const next = {...initialHistory(), topic, selection};
    return step(next, topic === null ? {kind: 'close'} : {kind: 'read', key: readKey(next)});
  },
  metric(state, {metric}) {
    if (!offers(state).metric || typeof metric !== 'string' || metric === '') return step(state);
    return turn(state, {metric, cursor: null, notice: false});
  },
  size(state, {size}) {
    if (!offers(state).size || !SIZES.includes(size)) return step(state);
    return turn(state, {size, cursor: null, notice: false});
  },
  older(state) { return offers(state).older ? turn(state, {cursor: state.page.next_cursor, notice: false}) : step(state); },
  newest(state) { return offers(state).newest ? turn(state, {cursor: null, notice: false}) : step(state); },
  retry(state) { return offers(state).retry ? step(changed(state, {failure: null}), {kind: 'read', key: readKey(state)}) : step(state); },
  table(state, {open}) { return step(offers(state).table ? changed(state, {table: open === true}) : state); },
  focus(state, {row}) { return step(offers(state).points.includes(row) ? changed(state, {focus: row}) : state); },
  move(state, {to}) {
    const {points: rows} = offers(state), at = rows.indexOf(state.focus), last = rows.length - 1;
    if (at < 0) return step(state);
    const target = {older: Math.min(at + 1, last), newer: Math.max(at - 1, 0), oldest: last, newest: 0}[to];
    return target === undefined ? step(state) : step(changed(state, {focus: rows[target]}), {kind: 'focus', row: rows[target]});
  },
  select(state, {row}) {
    const item = selectable(state.page).find(value => value.row === row);
    return item === undefined ? step(state) : step(changed(state, {focus: item.drawn ? row : state.focus}), {kind: 'select', window: item.window});
  },
  answer(state, {page}) {
    const shown = state.page !== null && JSON.stringify(state.page) === JSON.stringify(page) ? state.page : page;
    return step(changed(state, {page: shown, failure: null, focus: focusRow(shown, state.focus)}));
  },
  refused(state) {
    if (state.cursor !== null) return turn(state, {cursor: null, notice: true});
    if (state.metric !== POSTS) return turn(state, {metric: POSTS});
    return step(changed(state, {page: null, focus: null, failure: UNAVAILABLE}), {kind: 'end', key: readKey(state)});
  },
  failed(state) { return step(state.page === null ? changed(state, {failure: state.failure ?? UNAVAILABLE}) : state); },
  ended(state, {reason}) {
    if (state.page === null && (reason === null || reason === UNAVAILABLE && state.failure !== null)) return step(state);
    return step(changed(state, {page: null, focus: null, failure: reason}));
  },
};
const ANSWERS = Object.freeze(['answer', 'refused', 'failed', 'ended']);

export function reduceHistory(state, event) {
  if (!Object.hasOwn(EVENTS, event.type)) return step(state);
  if (ANSWERS.includes(event.type) && (state.topic === null || event.key !== readKey(state))) return step(state);
  return EVENTS[event.type](state, event);
}

// Rows ---------------------------------------------------------------------------------------------------------------------

const ROW = HISTORY_DISPLAY.fields.intervals.item.fields, POINT = ROW.point.fields, METRIC = HISTORY_DISPLAY.fields.metric.fields;
const NONE = historyDisplay(ROW.window_id, null), BROKEN = historyDisplay(ROW.window_id, {});
const known = (name, value) => typeof value === 'string' && Object.hasOwn(HISTORY_MAPS[name], value);
const amount = value => typeof value === 'number' && Number.isFinite(value) && value >= 0;
const joined = (first, second, text) => ({codes: [...first.codes, ...second.codes], text: tr => text(tr, first.text(tr), second.text(tr))});

/** The value text and the drawn number of one row (AC11). A value that cannot be read, and a row with an unknown status, give no number. */
function valueOf(row, metric) {
  const point = row.point;
  if (point === null || point === undefined) {
    const [kind, reason] = metric?.reason ? [METRIC.reason, metric.reason] : [ROW.reason, row.reason];
    return {number: null, shown: reason === null || reason === undefined ? BROKEN : historyDisplay(kind, reason)};
  }
  if (!plain(point) || point.state !== undefined) return {number: null, shown: BROKEN};
  const {value, unit, bound, reason} = point;
  if (value === null || value === undefined) return {number: null, shown: reason === null || reason === undefined ? BROKEN : historyDisplay(POINT.reason, reason)};
  if (!amount(value) || !known('status', row.status)) return {number: null, shown: BROKEN};
  if (!known('bound', bound)) return {number: null, shown: bound === null || bound === undefined ? BROKEN : historyDisplay(POINT.bound, bound)};
  const shown = tr => unitText(tr, value, unit);
  if (bound === 'lower_bound') return {number: value, shown: {codes: [], text: tr => tr.t('monitoring.value.atLeast', {value: shown(tr)})}};
  return {number: value, shown: {codes: [], text: value === 0 && unit === POSTS ? tr => tr.t('monitoring.historyValue.zero', {value: shown(tr)}) : shown}};
}

/** The marker of one row: `value`, `zero`, `lower`, `none`, `missing` or `unscheduled`. */
function markerOf(row, number) {
  if (row.status === 'missing') return 'missing';
  if (row.status === 'not_scheduled') return 'unscheduled';
  if (number === null) return 'none';
  return row.point.bound === 'lower_bound' ? 'lower' : number === 0 ? 'zero' : 'value';
}

/**
 * The rows of one page in the order of the answer, newest first. The chart, the summary, the table and the accessible names read only
 * this result: `{key, window, start, end, number, marker, joins, latest, selected, support, assessment, texts}`. `start` and `end` are
 * milliseconds or null, `number` is null for a row with no value, and each text is `{text(tr), codes}`.
 */
export function chartRows(data, selection = null) {
  return items(data?.intervals).map((item, index) => {
    const row = plain(item) ? item : {}, point = plain(row.point) ? row.point : {}, comparison = plain(point.comparison) ? point.comparison : {};
    const window = UUID.test(row.window_id) ? row.window_id : null, {number, shown} = valueOf(row, data.metric);
    const status = historyDisplay(ROW.status, row.status), hasPoint = row.point !== null && row.point !== undefined;
    const optional = (kind, value) => (hasPoint ? historyDisplay(kind, value) : NONE);
    // E66: the numbers of the point have no meaning when the status is not known.
    const counted = known('status', row.status), quantity = (kind, value) => (counted || value === null || value === undefined ? optional(kind, value) : BROKEN);
    const state = optional(POINT.comparison.fields.state, comparison.state);
    const received = historyDisplay(ROW.metrics_retrieved_at, row.metrics_retrieved_at);
    return {
      key: typeof row.interval_key === 'string' ? row.interval_key : `row:${index}`, window, start: instantOf(row.interval_start), end: instantOf(row.interval_end), number,
      marker: markerOf(row, number), joins: row.joins_previous === true, latest: window !== null && window === data.latest_window_id,
      selected: window !== null && window === selection,
      assessment: UUID.test(comparison.assessment_id) ? comparison.assessment_id : UUID.test(point.assessment_id) ? point.assessment_id : null,
      texts: {
        start: historyDisplay(ROW.interval_start, row.interval_start), end: historyDisplay(ROW.interval_end, row.interval_end),
        count: historyDisplay(ROW.interval_count, row.interval_count), status, reason: historyDisplay(ROW.reason, row.reason), value: shown,
        source: row.reason === null || row.reason === undefined ? status
          : joined(status, historyDisplay(ROW.reason, row.reason), (tr, first, second) => tr.t('monitoring.historyValue.withReason', {status: first, reason: second})),
        numerator: quantity(POINT.numerator, point.numerator), denominator: quantity(POINT.denominator, point.denominator),
        sample: historyDisplay(ROW.sample_kind, row.sample_kind), saturated: window === null ? NONE : historyDisplay(ROW.collection_saturated, row.collection_saturated),
        receipt: window === null ? NONE : typeof row.metrics_retrieved_at === 'string' && instantOf(row.metrics_retrieved_at) !== null
          ? {codes: [], text: tr => tr.t('monitoring.historyValue.notLater', {time: received.text(tr)})} : received,
        age: point.measurement_age_seconds === null || point.measurement_age_seconds === undefined ? {codes: [], text: tr => tr.t('monitoring.historySummary.noAge')}
          : quantity(POINT.measurement_age_seconds, point.measurement_age_seconds),
        comparison: !hasPoint ? historyDisplay(POINT.comparison.fields.state, 'not_assessed') : comparison.outcome === null || comparison.outcome === undefined ? state
          : joined(state, historyDisplay(POINT.comparison.fields.outcome, comparison.outcome), (tr, first, second) => tr.t('monitoring.historyValue.outcome', {state: first, outcome: second})),
        bound: optional(POINT.bound, point.bound),
        method: point.method_version === null || point.method_version === undefined ? {codes: [], text: tr => tr.t('monitoring.historySummary.noVersion')}
          : historyDisplay(POINT.method_version, point.method_version),
        support: !hasPoint ? NONE : counted && Array.isArray(point.support_ids) ? {codes: [], text: tr => tr.t('monitoring.historySummary.support', {count: numberText(point.support_ids.length)})} : BROKEN,
      },
    };
  });
}

// Geometry -----------------------------------------------------------------------------------------------------------------

const HOUR = 3_600_000, DAY = 24 * HOUR, MAX_LABELS = 6;
const TIME_STEPS = [HOUR, 3 * HOUR, 6 * HOUR, 12 * HOUR, DAY, 7 * DAY, 30 * DAY, 90 * DAY, 365 * DAY, 3650 * DAY];
const PLOT = Object.freeze({left: 56, right: 704, top: 16, bottom: 192, lane: 208});
const round = value => Math.round(value * 10) / 10;

/** The ticks of the value axis and the top of its scale. */
function valueTicks(greatest) {
  if (greatest === 0) return {ticks: [0, 1], top: 1};
  for (let power = 0; ; power += 1) {
    for (const digit of [1, 2, 5]) {
      const size = Number(`${digit}e${power}`), count = Math.ceil(greatest / size);
      if (count >= MAX_LABELS) continue;
      const ticks = Array.from({length: count + 1}, (_, index) => index * size), finite = ticks.filter(Number.isFinite);
      return {ticks: finite, top: finite.length === ticks.length ? finite.at(-1) : greatest};
    }
  }
}

/** The instants of the time axis: multiples of one step from the UTC epoch, else the start and the end of the range. */
function timeTicks(from, to) {
  for (const size of TIME_STEPS) {
    const first = Math.ceil(from / size), count = Math.floor(to / size) - first + 1;
    if (count > MAX_LABELS) continue;
    if (count > 0) return Array.from({length: count}, (_, index) => (first + index) * size);
    break;
  }
  return [from, to];
}

/**
 * The geometry of one page in the view box `0 0 720 240`, or null when no row has a start. `points` are oldest first, so the newest is
 * drawn on top; a point with no value is in the status lane. A line joins two consecutive rows only when both have a value and the
 * newer one joins the older one.
 */
export function chartLayout(rows) {
  const drawn = rows.filter(row => row.start !== null && row.end !== null);
  if (!drawn.length) return null;
  const from = Math.min(...drawn.map(row => row.start)), to = Math.max(...drawn.map(row => row.end)), span = Math.max(to - from, 1);
  const x = time => round(PLOT.left + (time - from) / span * (PLOT.right - PLOT.left));
  const numbers = drawn.filter(row => row.number !== null).map(row => row.number);
  const {ticks, top} = numbers.length ? valueTicks(Math.max(...numbers)) : {ticks: [], top: 1};
  const y = value => round(PLOT.bottom - value / top * (PLOT.bottom - PLOT.top));
  const at = row => ({row, x: x(row.end), y: row.number === null ? PLOT.lane : y(row.number)});
  const lines = [];
  for (let index = 0; index + 1 < rows.length; index += 1) {
    const [newer, older] = [rows[index], rows[index + 1]];
    if (!newer.joins || newer.number === null || older.number === null || !drawn.includes(newer) || !drawn.includes(older)) continue;
    lines.push({x1: at(older).x, y1: at(older).y, x2: at(newer).x, y2: at(newer).y});
  }
  let date = null;
  const times = timeTicks(from, to).map(time => {
    const parts = utcParts(time), label = {x: x(time), time: parts.time.slice(0, 5), date: parts.date === date ? null : parts.date};
    date = parts.date;
    return label;
  });
  const selected = drawn.find(row => row.selected);
  return {from, to, points: drawn.map(at).reverse(), lines, values: ticks.map(value => ({value, y: y(value)})), times,
    band: selected === undefined ? null : {x: x(selected.start), width: round(x(selected.end) - x(selected.start))}};
}
