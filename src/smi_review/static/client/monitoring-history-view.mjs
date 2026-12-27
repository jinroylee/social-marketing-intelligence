/** The panel `stream` of the M1 topic view (S21): the selectors, the SVG chart, the summary and the table of one MR10 page.
 *
 * The state is the pure reducer of `monitoring-history.mjs`: this module gives it each event and performs its effects. One freshness view
 * holds the one read; the panel has no timer and no other read. Every text of a value comes from `chartRows`.
 *
 * The heading, the two selectors, the page buttons and the disclosure are built once. The other elements are built again when the page,
 * the selection, a notice or the language changes, and an element that leaves the page loses its text and its attributes, so it keeps no
 * governed value. A handler holds only a row key. A focus move changes only `tabindex`, so a pointer press keeps its element.
 */
import {ERROR} from './registry.mjs';
import {UNAVAILABLE} from './freshness.mjs';
import {HISTORY_DEFINITION, HISTORY_DISPLAY, HISTORY_ITEM, HISTORY_MAPS, HISTORY_MARKER, historyDisplay, numberText, timeText} from './monitoring-history-display.mjs';
import {SIZES, chartLayout, chartRows, initialHistory, offers, readKey, reduceHistory} from './monitoring-history.mjs';

const SVG = 'http://www.w3.org/2000/svg';
const DATA = HISTORY_DISPLAY.fields, METRIC = DATA.metric.fields;
const MOVES = Object.freeze({ArrowLeft: 'older', ArrowRight: 'newer', Home: 'oldest', End: 'newest'});
/** The assessment method that a saved assessment of a metric belongs to; another metric has no assessment control. */
const ASSESSED = Object.freeze({posts: 'volume', controversy_inputs: 'controversy', matched_age_likes: 'engagement', coded_negative_share: 'semantic_shift'});
/** S23 AC11: a `matched_age_likes` point of a live page sample has a measurement age that is an upper bound from the receipt time, so
 * the owner labels it `young_age`. The point has no label of its own: the sample kind of its row gives it. */
const youngAge = (key, row) => key === 'matched_age_likes' && row.number !== null && row.texts.sample.codes.includes('live_page_sample');
const STATE_TEXT = Object.freeze({
  loading: tr => tr.t('monitoring.view.loading'),
  withheld: tr => tr.t('monitoring.view.withheld'),
  expired: tr => tr.t('monitoring.view.expired'),
  invalid_metadata: tr => tr.t('monitoring.view.invalidMetadata'),
  [UNAVAILABLE]: tr => tr.t('monitoring.view.unavailable'),
});
const COLUMNS = Object.freeze([
  ['start', tr => tr.t('monitoring.historyField.start')], ['end', tr => tr.t('monitoring.historyField.end')],
  ['count', tr => tr.t('monitoring.historyField.interval_count')], ['status', tr => tr.t('monitoring.historyField.status')],
  ['reason', tr => tr.t('monitoring.historyField.reason')], ['value', tr => tr.t('monitoring.historyField.value')],
  ['numerator', tr => tr.t('monitoring.historyField.numerator')], ['denominator', tr => tr.t('monitoring.historyField.denominator')],
  ['sample', tr => tr.t('monitoring.historyField.sample_kind')], ['receipt', tr => tr.t('monitoring.historyField.receipt')],
  ['comparison', tr => tr.t('monitoring.historyField.comparison')]]);
const SUMMARY_FACTS = Object.freeze(['value', 'numerator', 'denominator']);
const LATEST = tr => tr.t('monitoring.historyChart.latest'), SELECTED = tr => tr.t('monitoring.historyChart.selected');

const oneDecimal = value => Math.round(value * 10) / 10;
/** A path through offsets from the centre `x`, `y`: each group of offsets is one stroke. */
const strokes = (x, y, ...groups) => groups.map(group => group.map(([dx, dy], index) => `${index ? 'L' : 'M'}${oneDecimal(x + dx)} ${oneDecimal(y + dy)}`).join('')).join('');
/** The shape of one marker: the tag and its attributes around the centre `x`, `y`. */
const SHAPES = Object.freeze({
  value: (x, y) => ['circle', {cx: x, cy: y, r: 5}],
  zero: (x, y) => ['rect', {x: x - 5, y: y - 5, width: 10, height: 10}],
  lower: (x, y) => ['path', {d: `${strokes(x, y, [[0, -6], [6, 5], [-6, 5]])}Z`}],
  none: (x, y) => ['path', {d: `${strokes(x, y, [[0, -6], [6, 0], [0, 6], [-6, 0]])}Z`}],
  missing: (x, y) => ['path', {d: strokes(x, y, [[-5, -5], [5, 5]], [[5, -5], [-5, 5]])}],
  unscheduled: (x, y) => ['path', {d: strokes(x, y, [[-7, 0], [7, 0]])}],
});

const inside = (node, root) => { for (let at = node; at; at = at.parentNode) if (at === root) return true; return false; };

export function mountHistoryPanel({document, api, translator, freshness, nav}) {
  let state = initialHistory(), view = null, closed = false, depth = 0, last = null, focusNext = null;
  let controls = new Map(), points = new Map();

  // Elements ---------------------------------------------------------------------------------------------------------------
  function create(tag, attributes = {}, children = [], namespace = null) {
    const node = namespace === null ? document.createElement(tag) : document.createElementNS(namespace, tag);
    for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, String(typeof value === 'number' ? oneDecimal(value) : value));
    if (typeof children === 'string') node.textContent = children; else node.append(...children);
    return node;
  }
  const labels = [];
  /** A text element that stays for the life of the panel; `relabel` writes its text again. */
  function fixed(tag, fn, attributes) {
    const node = create(tag, attributes, fn(translator));
    labels.push([node, fn]);
    return node;
  }
  /** A container whose content is built as a whole. `wipe` empties each element that it made. */
  function region(tag, attributes) {
    const node = create(tag, attributes);
    let made = [];
    const make = (name, values = {}, children = [], namespace = null) => {
      const child = create(name, values, children, namespace);
      made.push([child, Object.keys(values)]);
      return child;
    };
    return {node, make, svg: (name, values, children) => make(name, values, children, SVG),
      text: (name, fn, values) => make(name, values, fn(translator)),
      wipe() {
        for (const [child, names] of made) { for (const name of names) child.removeAttribute(name); child.replaceChildren(); }
        made = [];
        node.replaceChildren();
      }};
  }
  const hide = (node, hidden) => { if (hidden) node.setAttribute('hidden', ''); else node.removeAttribute('hidden'); };
  /** Show a value text with its codes. */
  const shown = (part, tag, value, attributes = {}) => part.text(tag, value.text, {...attributes, 'data-history-value': '', 'data-value': value.codes.join(' ')});
  function button(part, fn, key, onClick, attributes = {}) {
    const node = part === null ? fixed('button', fn, {type: 'button', ...attributes}) : part.text('button', fn, {type: 'button', ...attributes});
    node.addEventListener('click', onClick);
    if (part !== null) controls.set(key, node);
    return node;
  }

  const heading = fixed('h2', tr => tr.t('monitoring.historyPanel.title'), {tabindex: '-1', 'data-history-heading': ''});
  function selector(name, label, onChange) {
    const id = `monitoring-history-${name}`, input = create('select', {id, name: `history_${name}`, [`data-history-${name}`]: ''});
    input.addEventListener('change', () => onChange(input.value));
    return {input, node: create('div', {'data-history-control': name}, [create('label', {for: id}, [fixed('span', label)]), input])};
  }
  const metric = selector('metric', tr => tr.t('monitoring.historyPanel.metric'), value => dispatch({type: 'metric', metric: value}));
  const size = selector('size', tr => tr.t('monitoring.historyPanel.size'), value => dispatch({type: 'size', size: Number(value)}));
  const status = region('div', {'data-history-status': ''}), chart = region('div', {'data-history-figure': ''});
  const older = button(null, tr => tr.t('monitoring.historyPanel.older'), null, () => dispatch({type: 'older'}), {'data-history-action': 'older'});
  const newest = button(null, tr => tr.t('monitoring.historyPanel.newest'), null, () => dispatch({type: 'newest'}), {'data-history-action': 'newest'});
  const pages = create('div', {'data-history-pages': ''}, [newest, older]), summary = region('section', {'data-history-summary': ''});
  const table = region('div', {'data-history-table': ''});
  const disclosure = create('details', {'data-history-disclosure': ''}, [fixed('summary', tr => tr.t('monitoring.historyPanel.table')), table.node]);
  disclosure.addEventListener('toggle', () => dispatch({type: 'table', open: disclosure.open === true}));
  for (const control of [older, newest]) hide(control, true);
  const node = create('section', {'data-monitoring-panel': 'stream'}, [heading, metric.node, size.node, status.node, chart.node, pages, summary.node, disclosure]);
  const regions = [status, chart, summary, table];

  // Reads ------------------------------------------------------------------------------------------------------------------
  function path() {
    const {topic, metric: key, size: limit, cursor} = state;
    return `/monitoring/topics/${topic}/history?metric=${encodeURIComponent(key)}&limit=${limit}${cursor === null ? '' : `&cursor=${encodeURIComponent(cursor)}`}`;
  }
  const open = key => freshness.open({key,
    async read({key: asked, signal}) {
      const response = await api.read(path(), {signal});
      if (response?.kind === 'error' && !signal.aborted) dispatch({type: response.error?.code === ERROR.INVALID_REQUEST ? 'refused' : 'failed', key: asked});
      return response;
    },
    show(page) { dispatch({type: 'answer', key: readKey(state), page}); },
    withhold({key: ended, reason, error}) {
      if (reason === UNAVAILABLE && error === undefined) return;
      dispatch({type: 'ended', key: ended, reason: Object.hasOwn(STATE_TEXT, reason) ? reason : null});
    }});
  const EFFECTS = {
    read({key}) {
      if (view === null) { view = open(key); view.refresh('explicit'); } else if (view.state.key !== key) view.setKey(key); else view.refresh('explicit');
    },
    /** A refused page has no lease: the pending answer of its read then changes nothing. */
    end() { view?.invalidate(); },
    close() { const ended = view; view = null; ended?.close(); },
    select({window}) { nav.select('window', window); },
    focus({row}) { focusNext = `point:${row}`; },
  };
  function dispatch(event) {
    if (closed) return;
    const next = reduceHistory(state, event);
    if (next.state === state && !next.effects.length) return;
    state = next.state;
    depth += 1;
    for (const effect of next.effects) EFFECTS[effect.kind](effect);
    depth -= 1;
    render();
  }

  // Rendering --------------------------------------------------------------------------------------------------------------
  const listed = new Map();
  /** Replace the options of a selector when a value or a text changed. */
  function options(input, rows, value) {
    const text = JSON.stringify(rows);
    if (listed.get(input) !== text) {
      listed.set(input, text);
      input.replaceChildren(...rows.map(([item, label]) => create('option', {value: item}, label)));
    }
    if (input.value !== value) input.value = value;
  }
  function renderSelectors() {
    const offered = offers(state), metrics = state.page?.metrics;
    const known = Array.isArray(metrics) ? metrics.map(item => item?.metric_key).filter(key => typeof key === 'string') : Object.keys(HISTORY_MAPS.metric);
    const keys = [...new Set([...known, state.metric])];
    options(metric.input, keys.map(key => [key, historyDisplay(METRIC.metric_key, key).text(translator)]), state.metric);
    options(size.input, SIZES.map(count => [String(count), translator.t('monitoring.historyPanel.sizeOption', {count})]), String(state.size));
    metric.input.disabled = !offered.metric;
    size.input.disabled = !offered.size;
    // While a read is open, a page button that shows stays and keeps the focus; it is not offered, so its event does nothing.
    const loading = state.page === null && state.failure === null;
    for (const [control, on] of [[older, offered.older], [newest, offered.newest]]) {
      if (!loading || on) hide(control, !on);
      control.disabled = !on && document.activeElement !== control;
      if (on) control.removeAttribute('aria-disabled'); else control.setAttribute('aria-disabled', 'true');
    }
    if (disclosure.open !== state.table) disclosure.open = state.table;
  }

  function statusNodes(rows) {
    const {page} = state, note = (name, fn) => status.text('p', fn, {'data-history-note': name}), nodes = [];
    if (state.notice) nodes.push(status.text('p', tr => tr.t('monitoring.historyPanel.restarted'), {'data-history-notice': 'restarted'}));
    if (page === null) {
      const name = state.failure ?? 'loading';
      nodes.push(status.text('p', STATE_TEXT[name], {'data-history-state': name}));
      if (offers(state).retry) nodes.push(button(status, tr => tr.t('monitoring.view.retry'), 'retry', () => dispatch({type: 'retry'}), {'data-history-action': 'retry'}));
      return nodes;
    }
    nodes.push(note('scope', tr => tr.t('monitoring.historyPanel.scope')));
    if (rows.length) nodes.push(note('range', tr => tr.t('monitoring.historyPanel.range', {from: historyDisplay(DATA.loaded_from, page.loaded_from).text(tr), to: historyDisplay(DATA.loaded_to, page.loaded_to).text(tr)})));
    if (offers(state).older) nodes.push(note('older', tr => tr.t('monitoring.historyPanel.olderNotLoaded')));
    return nodes;
  }

  const marker = (part, name, x, y) => { const [tag, values] = SHAPES[name](x, y); return part.svg(tag, {'data-history-marker': name, ...values}); };
  function pointNode({row, x, y}) {
    const name = [row.texts.end, row.texts.status, row.texts.value].map(value => value.text(translator));
    if (row.latest) name.push(LATEST(translator));
    if (row.selected) name.push(SELECTED(translator));
    const attributes = {'aria-label': name.join(', '), 'data-history-value': '', 'data-value': [...row.texts.status.codes, ...row.texts.value.codes].join(' ')};
    if (row.window === null) return chart.svg('g', {role: 'img', 'data-history-interval': row.key, ...attributes}, [marker(chart, row.marker, x, y)]);
    const {key} = row, point = chart.svg('g', {role: 'button', tabindex: '-1', 'aria-pressed': row.selected, 'data-history-point': key, ...attributes}, [marker(chart, row.marker, x, y)]);
    point.addEventListener('click', () => dispatch({type: 'select', row: key}));
    point.addEventListener('focusin', () => dispatch({type: 'focus', row: key}));
    point.addEventListener('keydown', event => {
      if (event.ctrlKey || event.metaKey || event.altKey || event.isComposing || event.keyCode === 229) return;
      const press = event.key === 'Enter' || event.key === ' ';
      if (!press && !Object.hasOwn(MOVES, event.key) || press && event.repeat) return;
      event.preventDefault();
      dispatch(press ? {type: 'select', row: key} : {type: 'move', to: MOVES[event.key]});
    });
    controls.set(`point:${key}`, point);
    points.set(key, point);
    return point;
  }
  function chartNodes(rows) {
    const {page} = state, note = (name, fn, codes = '') => chart.text('p', fn, {'data-history-note': name, 'data-value': codes});
    if (!Array.isArray(page.intervals)) return [shown(chart, 'p', historyDisplay(DATA.intervals, {}))];
    const reason = page.metric?.reason, missing = reason === null || reason === undefined ? null : historyDisplay(METRIC.reason, reason);
    const nodes = missing === null ? [] : [note('metric', missing.text, missing.codes.join(' '))];
    if (!rows.length) return [...nodes, note('empty', tr => tr.t('monitoring.historyPanel.empty'))];
    const layout = chartLayout(rows);
    if (layout === null) return [...nodes, note('no-start', tr => tr.t('monitoring.historyPanel.noStart'))];
    if (missing === null && !layout.values.length) nodes.push(note('no-value', tr => tr.t('monitoring.historyPanel.noValue')));
    const {svg} = chart, label = (x, y, anchor, name, text) => svg('text', {x, y, 'text-anchor': anchor, 'data-history-label': name}, text);
    const title = translator.t('monitoring.historyChart.name', {metric: historyDisplay(METRIC.metric_key, page.metric?.metric_key).text(translator), from: timeText(translator, layout.from), to: timeText(translator, layout.to)});
    const parts = [svg('title', {}, title), svg('desc', {}, translator.t('monitoring.historyChart.description'))];
    if (layout.band !== null) {
      parts.push(svg('rect', {x: layout.band.x, y: 16, width: layout.band.width, height: 200, 'data-history-band': ''}),
        label(layout.band.x + layout.band.width / 2, 10, 'middle', 'selected', SELECTED(translator)));
    }
    for (const {value, y} of layout.values) {
      parts.push(svg('line', {x1: 56, y1: y, x2: 704, y2: y, 'data-history-grid': ''}),
        svg('text', {x: 50, y: y + 4, 'text-anchor': 'end', 'data-history-tick': 'value', 'data-history-value': ''}, numberText(value)));
    }
    if (layout.values.length) parts.push(label(4, 10, 'start', 'unit', historyDisplay(METRIC.unit, page.metric?.unit).text(translator)));
    parts.push(svg('line', {x1: 56, y1: 192, x2: 704, y2: 192, 'data-history-axis': ''}), label(4, 212, 'start', 'lane', translator.t('monitoring.historyChart.lane')), label(4, 226, 'start', 'zone', 'UTC'));
    for (const {x, time, date} of layout.times) {
      parts.push(svg('text', {x, y: 226, 'text-anchor': 'middle', 'data-history-tick': 'time'}, time));
      if (date !== null) parts.push(svg('text', {x, y: 238, 'text-anchor': 'middle', 'data-history-tick': 'date'}, date));
    }
    for (const line of layout.lines) parts.push(svg('line', {...line, 'data-history-line': ''}));
    const latest = layout.points.find(point => point.row.latest);
    if (latest !== undefined) {
      const {x, y} = latest;
      parts.push(svg('circle', {cx: x, cy: y, r: 10, 'data-history-latest': ''}), label(Math.min(x, 700), y < 32 ? y + 24 : y - 14, x > 660 ? 'end' : 'middle', 'latest', LATEST(translator)));
    }
    parts.push(...layout.points.map(pointNode));
    const kinds = Object.keys(SHAPES).filter(name => layout.points.some(point => point.row.marker === name));
    const legend = chart.make('ul', {'data-history-legend': ''}, kinds.map(name => chart.make('li', {'data-history-legend-item': name}, [
      svg('svg', {viewBox: '0 0 16 16', width: 16, height: 16, 'aria-hidden': 'true'}, [marker(chart, name, 8, 8)]), chart.text('span', HISTORY_MARKER[name])])));
    return [...nodes, svg('svg', {viewBox: '0 0 720 240', role: 'group', 'aria-label': title, 'data-history-chart': ''}, parts),
      chart.text('h3', tr => tr.t('monitoring.historyPanel.legend')), legend];
  }

  function summaryNodes(rows) {
    const {page, selection} = state, id = selection ?? page.latest_window_id;
    const nodes = [summary.text('h3', selection === null ? tr => tr.t('monitoring.historySummary.latest') : tr => tr.t('monitoring.historySummary.selected'))];
    if (typeof id !== 'string') return [...nodes, summary.text('p', tr => tr.t('monitoring.historySummary.noWindow'), {'data-history-note': 'no-window'})];
    const evidence = button(summary, tr => tr.t('monitoring.historySummary.evidence'), 'evidence', () => nav.select('window', id), {'data-history-action': 'evidence', 'data-history-window-id': id});
    const row = rows.find(item => item.window === id);
    if (row === undefined) {
      return [...nodes, summary.text('p', selection === null ? tr => tr.t('monitoring.historySummary.latestNotLoaded') : tr => tr.t('monitoring.historySummary.selectedNotLoaded'),
        {'data-history-note': 'not-loaded'}), evidence];
    }
    const {texts} = row, key = page.metric?.metric_key, definition = typeof key === 'string' && Object.hasOwn(HISTORY_DEFINITION, key) ? HISTORY_DEFINITION[key] : tr => tr.t('monitoring.historySummary.noDefinition');
    const value = (name, item) => shown(summary, 'span', item, {'data-history-field': name}), text = (name, fn) => summary.text('span', fn, {'data-history-field': name});
    const fact = (name, label, item) => summary.make('p', {'data-history-fact': name}, [summary.text('strong', label), summary.make('span', {}, ': '), value(name, item)]);
    nodes.push(...COLUMNS.filter(([name]) => SUMMARY_FACTS.includes(name)).map(([name, label]) => fact(name, label, texts[name])));
    const assessment = row.assessment !== null && Object.hasOwn(ASSESSED, String(key))
      ? [button(summary, tr => tr.t('monitoring.historySummary.assessment'), 'assessment', () => nav.select('assessment', `${ASSESSED[key]}:${row.assessment}`), {'data-history-action': 'assessment'})] : [];
    const contents = {
      decision: [value('comparison', texts.comparison), ...assessment],
      population: [text('population', tr => tr.t('monitoring.historySummary.population'))],
      market_coverage: [text('market_coverage', tr => tr.t('monitoring.historySummary.coverage'))],
      source_coverage: [value('source', texts.source), value('sample', texts.sample), fact('saturated', tr => tr.t('monitoring.historyField.collection_saturated'), texts.saturated)],
      time_window: [value('window', {codes: [], text: tr => tr.t('monitoring.historySummary.window', {start: texts.start.text(tr), end: texts.end.text(tr)})})],
      method_versions: [value('metric', historyDisplay(METRIC.metric_key, key)), value('version', historyDisplay(METRIC.version, page.metric?.version)), text('definition', definition), value('method', texts.method)],
      evidence: [value('support', texts.support), evidence],
      uncertainty: [value('bound', texts.bound)],
      freshness: [value('receipt', texts.receipt), value('age', texts.age),
        ...(youngAge(key, row) ? [summary.text('p', tr => tr.t('monitoring.historySummary.youngAge'), {'data-history-note': 'young-age'})] : [])],
      limits: [text('limits', tr => tr.t('monitoring.historySummary.limits'))],
    };
    nodes.push(summary.make('dl', {}, Object.entries(contents).flatMap(([name, children]) => [summary.text('dt', HISTORY_ITEM[name]), summary.make('dd', {'data-history-item': name}, children)])));
    return nodes;
  }

  function tableNodes(rows) {
    const head = [...COLUMNS.map(([, label]) => label), tr => tr.t('monitoring.historyField.marks'), tr => tr.t('monitoring.historyField.select')];
    const body = rows.map(row => {
      const cells = COLUMNS.map(([name]) => shown(table, 'td', row.texts[name], {'data-history-field': name}));
      const marks = [...(row.latest ? [LATEST] : []), ...(row.selected ? [SELECTED] : [])];
      cells.push(table.text('td', tr => (marks.length ? marks.map(mark => mark(tr)).join(', ') : tr.t('monitoring.value.none')), {'data-history-field': 'marks'}));
      const {key} = row;
      cells.push(table.make('td', {}, row.window === null ? [] : [button(table, tr => tr.t('monitoring.historyField.selectRow', {time: row.texts.end.text(tr)}), `row:${key}`,
        () => dispatch({type: 'select', row: key}), {'aria-pressed': row.selected, 'data-history-action': 'select'})]));
      return table.make('tr', {'data-history-row': key}, cells);
    });
    return [table.make('table', {}, [table.make('thead', {}, [table.make('tr', {}, head.map(label => table.text('th', label, {scope: 'col'})))]), table.make('tbody', {}, body)])];
  }

  function rebuild() {
    controls = new Map();
    points = new Map();
    for (const part of regions) part.wipe();
    const {page} = state, rows = page === null ? [] : chartRows(page, state.selection);
    status.node.append(...statusNodes(rows));
    if (page === null) return;
    chart.node.append(...chartNodes(rows));
    if (rows.length) {
      summary.node.append(...summaryNodes(rows));
      table.node.append(...tableNodes(rows));
    }
  }
  function render() {
    if (depth > 0) return;
    const active = document.activeElement, had = active !== null && active !== undefined && inside(active, node);
    let key = null;
    if (had) for (const [name, control] of controls) if (control === active) key = name;
    const next = [state.page, state.failure, state.notice, state.selection, state.topic, translator.locale];
    renderSelectors();
    if (last === null || next.some((item, index) => !Object.is(item, last[index]))) { last = next; rebuild(); }
    for (const [row, point] of points) point.setAttribute('tabindex', row === state.focus ? '0' : '-1');
    const move = focusNext;
    focusNext = null;
    // The focus stays on the same row or control, else it goes to the heading. A render never takes it from outside the panel.
    if (!had) return;
    const kept = key === null ? (inside(active, node) && !active.hasAttribute('hidden') ? active : heading) : controls.get(key) ?? heading;
    const target = move === null ? kept : controls.get(move) ?? kept;
    if (target !== active) target.focus();
  }
  render();

  return Object.freeze({
    node,
    /** Tell the panel the topic of the topic view (null for another view) and the selected window. */
    address(topic, window) { dispatch({type: 'address', topic, window}); },
    relabel() { for (const [item, fn] of labels) item.textContent = fn(translator); render(); },
    /** The reducer state and the state of the freshness view, for the tests. */
    get state() { return state; },
    get lease() { return view?.state ?? null; },
    close() { dispatch({type: 'address', topic: null, window: null}); closed = true; },
  });
}
