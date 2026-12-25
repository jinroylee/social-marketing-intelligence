/** The interval history panel in the topic view (S21 AC9 to AC15): the real client modules over the stub server of `monitoring-harness.mjs`,
 * which answers with the recorded real MR10 bodies. The element stub is not a browser: these tests prove the requests, the element
 * contract, the text and the focus calls. */
import assert from 'node:assert/strict';
import test from 'node:test';

import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import {event} from './graph-dom.mjs';
import {IDS, LOST, copy, failure, recorded, setup} from './monitoring-harness.mjs';
import {HISTORY} from './monitoring-history-values.mjs';

const EN = createI18n(undefined, 'en'), KO = createI18n(undefined, 'ko');
const TOPIC = '/monitoring/topics/cushion', READ = `${TOPIC}/history`, POSTS = `${READ}?metric=posts&limit=12`;
const ROWS = HISTORY.page.data.intervals;
/** The recorded window ID and row key of the interval that ends at `clock`. */
const rowAt = clock => { const row = ROWS.find(item => item.interval_end.includes(`T${clock}`)); assert.ok(row, clock); return row; };
const id = clock => rowAt(clock).window_id, key = clock => rowAt(clock).interval_key;
const answer = (name, change = () => {}) => { const value = copy(HISTORY[name]); change(value.data, value); return value; };
const time = clock => `2026-10-28 ${clock}:00 (UTC)`;

async function mounted({query = '', server = {}, ...options} = {}) {
  const m = setup({path: TOPIC + query, server: {[`/monitoring/windows/${id('06:00')}`]: copy(HISTORY.window), [`/monitoring/windows/${id('12:00')}`]: copy(HISTORY.windowLatest), ...server}, ...options});
  await m.settle();
  const panel = m.root.querySelector('[data-monitoring-panel="stream"]'), all = selector => m.within(panel, selector).filter(m.shown), one = selector => all(selector)[0] ?? null;
  const heading = one('[data-history-heading]'), point = clock => one(`[data-history-point="${key(clock)}"]`);
  return {...m, panel, all, one, heading, point,
    text: selector => one(selector)?.textContent ?? null, item: name => one(`[data-history-item="${name}"]`)?.textContent ?? null,
    reads: () => m.calls.filter(call => call.startsWith(`GET ${READ}`)).map(call => call.slice(`GET ${READ}`.length)),
    values: () => all('[data-history-value]').length, state: () => one('[data-history-state]')?.getAttribute('data-history-state') ?? null,
    tabStops: () => all('[data-history-point]').filter(node => node.getAttribute('tabindex') === '0').map(node => node.getAttribute('data-history-point')),
    active: () => m.document.activeElement,
    /** Send one key event to `node`; the result says whether the default action was stopped. */
    send(node, name, fields = {}) { let stopped = false; const value = event('keydown', {key: name, ...fields}); value.preventDefault = () => { stopped = true; }; node.dispatchEvent(value); return stopped; },
    async press(node) { assert.ok(node, 'the control is not in the panel'); m.press(node); await m.settle(); },
    async choose(name, value) { const node = one(`[data-history-${name}]`); node.focus(); node.value = value; node.dispatchEvent(new Event('change')); await m.settle(); }};
}
const focused = (m, node, message = 'focus') => assert.ok(node !== null && m.active() === node, `${message}: ${m.active()?.tagName} ${JSON.stringify(m.active()?.attributes)}`);
const band = m => m.all('[data-history-band]').length;

test('AC10: the panel holds its parts in order after the attempts, with a named SVG group and one read', async () => {
  const m = await mounted();
  assert.deepEqual(m.reads(), ['?metric=posts&limit=12']);
  const order = ['[data-history-heading]', '[data-history-metric]', '[data-history-size]', '[data-history-status]', '[data-history-chart]', '[data-history-legend]', '[data-history-pages]',
    '[data-history-summary]', '[data-history-disclosure]'], elements = [...m.panel.descendants()];
  const places = order.map(selector => elements.findIndex(node => node.matches(selector)));
  assert.ok(places.every((place, index) => place >= 0 && (index === 0 || place > places[index - 1])), places.join());
  const svg = m.one('[data-history-chart]');
  assert.deepEqual([svg.getAttribute('role'), svg.getAttribute('viewBox'), svg.namespaceURI], ['group', '0 0 720 240', 'http://www.w3.org/2000/svg']);
  assert.equal(svg.getAttribute('aria-label'), `Distinct X posts, ${time('05:00')} to ${time('13:00')}`);
  assert.deepEqual(m.all('[data-history-tick="date"]').map(node => node.textContent), ['2026-10-28']);
  assert.deepEqual(m.all('[data-history-legend-item]').map(node => node.getAttribute('data-history-legend-item')), ['value', 'zero', 'lower', 'missing', 'unscheduled']);
  assert.equal(m.all('[data-history-line]').length, 2);
  assert.ok(m.text('[data-history-note="scope"]').includes('Market coverage is unknown'));
  assert.equal(m.text('[data-history-note="range"]'), `Loaded range: ${time('05:00')} to ${time('13:00')}`);
  for (const name of ['data-window-row', 'data-monitoring-state', 'data-monitoring-note', 'style']) assert.equal(elements.filter(node => node.hasAttribute(name)).length, 0, name);
  assert.equal(elements.filter(node => node.getAttribute('data-action') !== null || ['IMG', 'SCRIPT', 'IFRAME'].includes(node.tagName)).length, 0);
  const numbers = elements.flatMap(node => ['x', 'y', 'x1', 'y1', 'x2', 'y2', 'cx', 'cy', 'width'].map(name => node.getAttribute(name))).filter(value => value !== null);
  assert.ok(numbers.length > 50);
  for (const value of numbers) assert.match(value, /^-?\d+(\.\d)?$/);
});

test('E02, AC11: the table has the texts of each row, and its value is the value of the chart', async () => {
  const m = await mounted(), rows = m.all('[data-history-row]'), cell = (row, name) => row.querySelector(`[data-history-field="${name}"]`).textContent;
  assert.equal(rows.length, 8);
  assert.deepEqual(rows.map(row => cell(row, 'value')).filter(value => /[0-9]/.test(value)), ['at least 2 posts', 'at least 10 posts', '0 posts, zero eligible observations in this bounded sample', '3 posts']);
  assert.deepEqual(rows.map(row => cell(row, 'count')), ['1', '1', 'None', '1', '1', '1', '1', '1']);
  assert.deepEqual([cell(rows[1], 'start'), cell(rows[1], 'end'), cell(rows[1], 'marks'), cell(rows[7], 'numerator'), cell(rows[7], 'denominator')], [time('11:00'), time('12:00'), 'Latest', '3', '3']);
  assert.ok(cell(rows[7], 'receipt').startsWith('not later than 2026-10-28 06:00:'));
  assert.equal(cell(rows[0], 'receipt'), 'None');
  assert.equal(m.all('[data-history-action="select"]').length, 4);
  const names = m.all('[data-history-point]').map(node => node.getAttribute('aria-label'));
  assert.deepEqual(names, [`${time('06:00')}, Collected, 3 posts`, `${time('07:00')}, Collected, 0 posts, zero eligible observations in this bounded sample`,
    `${time('08:00')}, Collected, at least 10 posts`, `${time('12:00')}, Partly collected, at least 2 posts, Latest`]);
});

test('E06, E90: a selection sets the address and the inspector, keeps "Latest", and reads MR10 no second time', async () => {
  const m = await mounted();
  assert.equal(m.text('[data-history-summary] h3'), 'Latest interval');
  await m.press(m.point('06:00'));
  assert.equal(m.place.search, `?window=${id('06:00')}`);
  assert.equal(m.place.history.entries.length, 2);
  assert.equal(m.inspector.querySelectorAll('[data-monitoring-title="window"]').length, 1);
  assert.equal(m.text('[data-history-summary] h3'), 'Selected interval');
  assert.equal(m.text('[data-history-fact="value"]'), 'Value: 3 posts');
  assert.equal(m.item('evidence').includes('3 captures support this value'), true);
  assert.deepEqual([m.point('06:00').getAttribute('aria-pressed'), m.point('12:00').getAttribute('aria-label').endsWith('Latest'), band(m)], ['true', true, 1]);
  assert.deepEqual([m.one('[data-history-band]').getAttribute('x'), m.one('[data-history-band]').getAttribute('width')], ['56', '81']);
  assert.equal(m.reads().length, 1);
  focused(m, m.point('06:00'), 'the point keeps the focus');
  // The inspector loses its evidence; the panel keeps its own values.
  m.server.routes[`/monitoring/windows/${id('06:00')}`] = failure();
  await m.time.tick(31_000);
  await m.settle();
  assert.equal(m.inspector.textContent.includes('post 1'), false);
  assert.equal(m.text('[data-history-fact="value"]'), 'Value: 3 posts');
});

test('E08, E09, E97: pages of the server show one at a time; the last page hides Older and gives its focus to the heading', async () => {
  const m = await mounted({server: {[`${READ}?metric=posts&limit=6`]: answer('six1'), [`${READ}?metric=posts&limit=6&cursor=${HISTORY.six1.data.next_cursor}`]: answer('six2')}});
  await m.choose('size', '6');
  assert.equal(m.all('[data-history-row]').length, 6);
  assert.ok(m.text('[data-history-note="older"]'));
  await m.press(m.one('[data-history-action="older"]'));
  assert.deepEqual(m.reads().slice(1), ['?metric=posts&limit=6', `?metric=posts&limit=6&cursor=${HISTORY.six1.data.next_cursor}`]);
  assert.equal(m.all('[data-history-row]').length, 2);
  assert.equal(m.one('[data-history-action="older"]'), null);
  focused(m, m.heading);
  assert.equal(m.text('[data-history-note="not-loaded"]'), EN.t('monitoring.historySummary.latestNotLoaded'));
  assert.equal(m.one('[data-history-action="evidence"]').getAttribute('data-history-window-id'), id('12:00'));
  assert.equal(m.panel.textContent.includes('at least'), false);
  await m.press(m.one('[data-history-action="newest"]'));
  assert.equal(m.all('[data-history-row]').length, 6);
});

test('E15, E20: a withdrawn window shows its reason; a revoked display right removes each value at the next timer read', async () => {
  const m = await mounted({query: `?window=${id('06:00')}`, server: {[POSTS]: answer('withdrawn'), [`/monitoring/windows/${id('06:00')}`]: copy(HISTORY.windowWithdrawn)}});
  const lost = EN.t('monitoring.historyPointReason.support_unavailable');
  assert.equal(m.text('[data-history-fact="value"]'), `Value: ${lost}`);
  assert.ok(m.inspector.textContent.includes(EN.t('monitoring.captureState.source_withdrawn')));
  const live = await mounted();
  live.server.routes[POSTS] = answer('revoked');
  await live.revalidate();
  assert.equal(live.reads().length, 2);
  assert.equal(live.text('[data-history-fact="value"]'), `Value: ${lost}`);
  assert.deepEqual(live.all('[data-history-point]').map(node => node.getAttribute('aria-label').includes(lost)), [true, true, true, true]);
  assert.equal(live.panel.textContent.includes('at least'), false);
  assert.equal(live.all('[data-history-tick="value"]').length, 0);
});

test('E21, E166, FR4: a failed read keeps a page with a lease and shows no failure; with no lease it shows the failure state with a retry', async () => {
  const failures = [failure('csrf_required'), failure('not_found'), failure('conflict'), failure(), failure('configuration_required'), LOST];
  for (const value of failures) {
    const m = await mounted({server: {[POSTS]: () => value}});
    assert.deepEqual([m.state(), m.values(), m.all('[data-history-action="retry"]').length], ['unavailable', 0, 1]);
    const live = await mounted();
    live.server.routes[POSTS] = () => value;
    await live.revalidate();
    assert.deepEqual([live.state(), live.all('[data-history-row]').length], [null, 8]);
    await live.time.tick(16_000);
    await live.settle();
    assert.deepEqual([live.state() === null, live.values(), live.all('[data-history-action="retry"]').length], [false, 0, 1]);
    live.server.routes[POSTS] = answer('page');
    await live.press(live.one('[data-history-action="retry"]'));
    assert.deepEqual([live.state(), live.all('[data-history-row]').length], [null, 8]);
  }
});

const refuse = () => failure('invalid_request', 'new-human-request', 'new-request');

test('E79, E80, E165, FR1 to FR3: a refused read restarts one time, and posts with no cursor gives the failure state', async () => {
  const cursor = `${READ}?metric=posts&limit=6&cursor=${HISTORY.six1.data.next_cursor}`;
  const m = await mounted({server: {[`${READ}?metric=posts&limit=6`]: answer('six1'), [cursor]: answer('six2')}});
  await m.choose('size', '6');
  await m.press(m.one('[data-history-action="older"]'));
  m.server.routes[cursor] = refuse;
  const before = m.reads().length;
  await m.revalidate();
  assert.deepEqual(m.reads().slice(before), [`?metric=posts&limit=6&cursor=${HISTORY.six1.data.next_cursor}`, '?metric=posts&limit=6']);
  assert.equal(m.text('[data-history-notice]'), EN.t('monitoring.historyPanel.restarted'));
  assert.equal(m.all('[data-history-row]').length, 6);
  await m.choose('size', '12');
  assert.equal(m.all('[data-history-notice]').length, 0);
  // The metric is gone after a restart of the server; posts is refused too.
  const stub = {[`${READ}?metric=stub_metric&limit=12`]: refuse, [POSTS]: answer('stub', data => { data.metric = data.metrics[0]; })};
  const s = await mounted({server: stub});
  s.server.routes[POSTS] = refuse;
  await s.choose('metric', 'stub_metric');
  assert.deepEqual(s.reads(), ['?metric=posts&limit=12', '?metric=stub_metric&limit=12', '?metric=posts&limit=12']);
  assert.deepEqual([s.state(), s.values(), s.one('[data-history-metric]').value], ['unavailable', 0, 'posts']);
  const live = await mounted();
  live.server.routes[POSTS] = refuse;
  await live.revalidate();
  assert.deepEqual([live.reads().length, live.state(), live.values(), live.all('[data-history-action="retry"]').length], [2, 'unavailable', 0, 1]);
  assert.equal(live.screen.stream.lease.available, false);
});

test('E78, E85, E88: a late answer of another metric, of an old revalidation or of a topic that closed changes nothing', async () => {
  const inputs = `${READ}?metric=controversy_inputs&limit=12`, m = await mounted({server: {[inputs]: answer('inputs')}}), held = m.hold(inputs);
  await m.choose('metric', 'controversy_inputs');
  assert.deepEqual([m.state(), m.values()], ['loading', 0]);
  await m.choose('metric', 'posts');
  held.resolve();
  await m.settle();
  assert.equal(m.text('[data-history-fact="value"]'), 'Value: at least 2 posts');
  const old = m.hold(POSTS);
  await m.time.tick(15_000);
  m.place.history.pushState(null, '', '/monitoring/topics');
  m.events.dispatchEvent(new Event('popstate'));
  await m.settle();
  old.resolve();
  await m.settle();
  assert.deepEqual([m.screen.stream.state.topic, m.screen.stream.state.page, m.screen.stream.lease, m.panel.querySelectorAll('[data-history-value]').length], [null, null, null, 0]);
});

test('E89: each content state of the envelope has its panel state', async () => {
  const governed = answer('page'), withheld = answer('page', (data, value) => { value.content_state = 'withheld'; value.frontier = null; value.display_valid_until = null; value.data = {selection: {kind: 'monitoring_history', topic_key: 'cushion'}, reason: 'restricted'}; });
  const m = await mounted({server: {[POSTS]: governed}});
  assert.deepEqual([m.state(), m.all('[data-history-row]').length], [null, 8]);
  m.server.routes[POSTS] = withheld;
  await m.revalidate();
  assert.deepEqual([m.state(), m.values(), m.text('[data-history-state]')], ['withheld', 0, EN.t('monitoring.view.withheld')]);
  m.server.routes[POSTS] = answer('page', (_, value) => { value.frontier = {}; });
  await m.revalidate();
  assert.deepEqual([m.values(), m.all('[data-history-action="retry"]').length], [0, 1]);
});

test('AC10, S21-GF6: each data attribute in the panel starts with data-history, except data-value', async () => {
  const other = '11111111-1111-4111-8111-111111111111';
  const screens = {page: {}, selected: {query: `?window=${id('06:00')}`}, 'not loaded': {query: `?window=${other}`}, failure: {server: {[POSTS]: () => failure()}}};
  const seen = new Set();
  for (const [name, options] of Object.entries(screens)) {
    const m = await mounted(options), names = new Set([...m.panel.descendants()].flatMap(node => Object.keys(node.attributes)).filter(item => item.startsWith('data-')));
    assert.ok(names.size > 5, name);
    assert.deepEqual([...names].filter(item => !item.startsWith('data-history') && item !== 'data-value'), [], name);
    for (const item of names) seen.add(item);
  }
  for (const item of ['data-value', 'data-history-window-id', 'data-history-band', 'data-history-state', 'data-history-note', 'data-history-row']) assert.ok(seen.has(item), item);
});

/** The text and the attributes of `node` and of each node below it. */
const written = node => [node, ...node.descendants()].map(item => `${item.ownText} ${item.value} ${Object.values(item.attributes).join(' ')}`).join('\n');

test('E91: after the entry ends, no element, detached element, state or event holds a value or a support ID of it', async () => {
  const stubbed = answer('stub'), row = stubbed.data.intervals.find(item => item.point?.value === 987654321), [support] = row.point.support_ids;
  const secrets = ['987654321', '987,654,321', support], route = `${READ}?metric=stub_metric&limit=12`;
  for (const after of [answer('stubWithdrawn'), 'expired', refuse]) {
    // The inspector has its own entry, which can show the same capture under its own lease: here its window reads fail.
    const m = await mounted({server: {[`/monitoring/windows/${id('06:00')}`]: failure(), [`/monitoring/windows/${id('12:00')}`]: failure(), [POSTS]: answer('page', data => { data.metrics = stubbed.data.metrics; }), [route]: stubbed}});
    await m.choose('metric', 'stub_metric');
    // FR2 goes back to `posts`, whose own page can name the same capture: this page names none.
    m.server.routes[POSTS] = answer('revoked');
    const nodes = [...m.panel.descendants()];
    assert.ok(written(m.panel).includes('987,654,321 likes'));
    assert.ok(m.point('06:00') !== null);
    m.point('06:00').focus();
    if (after === 'expired') { m.server.routes[route] = failure(); await m.revalidate(); await m.time.tick(16_000); await m.settle(); } else { m.server.routes[route] = after; await m.revalidate(); }
    const sent = [], detached = nodes.filter(node => node.isConnected === false);
    assert.ok(detached.length > 50);
    m.document.body.addEventListener('focusin', item => sent.push(JSON.stringify(Object.entries(item))));
    m.translator.set('ko');
    for (const node of detached) for (const item of [event('click', {button: 0}), event('focus'), event('focusin'), event('keydown', {key: 'Enter'}), event('keydown', {key: 'ArrowLeft'})]) node.dispatchEvent(item);
    await m.settle();
    const places = {document: written(m.document.body), detached: detached.map(written).join('\n'), state: JSON.stringify(m.screen.stream.state), lease: JSON.stringify(m.screen.stream.lease), events: sent.join('\n'), address: m.place.href};
    for (const [name, text] of Object.entries(places)) for (const secret of secrets) assert.equal(text.includes(secret), false, `${name} ${secret}`);
  }
});

test('E81, E82, E163, E164: the address selects; Back and Forward move the selection only', async () => {
  const m = await mounted(), shown = () => m.all('[data-history-point]').filter(node => node.getAttribute('aria-pressed') === 'true').map(node => node.getAttribute('data-history-point'));
  await m.press(m.point('06:00'));
  await m.press(m.point('08:00'));
  assert.deepEqual([shown(), m.place.history.entries.length], [[key('08:00')], 3]);
  await m.back();
  assert.deepEqual([shown(), m.text('[data-history-fact="value"]')], [[key('06:00')], 'Value: 3 posts']);
  m.place.history.pushState(null, '', `${TOPIC}?window=${id('08:00')}`);
  m.events.dispatchEvent(new Event('popstate'));
  await m.settle();
  assert.deepEqual([shown(), m.reads().length, m.tabStops().length], [[key('08:00')], 1, 1]);
  const other = '11111111-1111-4111-8111-111111111111', far = await mounted({query: `?window=${other}`});
  assert.deepEqual([far.text('[data-history-note="not-loaded"]'), band(far), far.all('[data-history-summary] [data-history-value]').length, far.one('[data-history-action="evidence"]').getAttribute('data-history-window-id')],
    [EN.t('monitoring.historySummary.selectedNotLoaded'), 0, 0, other]);
  const bad = await mounted({query: '?window=abc'});
  assert.deepEqual([bad.text('[data-history-summary] h3'), band(bad)], ['Latest interval', 0]);
  const both = await mounted({query: `?window=${id('06:00')}&assessment=volume:${IDS.volume}`});
  assert.deepEqual([both.text('[data-history-summary] h3'), band(both), both.screen.stream.state.selection], ['Latest interval', 0, null]);
});

test('E163: the assessment control of the summary selects the assessment and ends the window selection', async () => {
  const saved = HISTORY.assessed.data.intervals.find(row => row.point?.comparison.assessment_id), assessment = saved.point.comparison.assessment_id;
  const m = await mounted({query: `?window=${id('08:00')}`, server: {[POSTS]: answer('assessed', data => { data.intervals.find(row => row.interval_key === saved.interval_key).window_id = id('08:00'); }),
    [`/monitoring/assessments/volume/${assessment}`]: recorded('volume')}});
  assert.ok(m.item('decision').startsWith('A comparison is saved: The configured change threshold is reached'));
  await m.press(m.one('[data-history-action="assessment"]'));
  assert.equal(m.place.search, `?assessment=${encodeURIComponent(`volume:${assessment}`)}`);
  assert.deepEqual([m.text('[data-history-summary] h3'), band(m)], ['Latest interval', 0]);
});

test('E92, E93, E94, E95, E167: the keys of a chart point', async () => {
  const m = await mounted(), at = clock => assert.ok(m.active() === m.point(clock) && m.tabStops().join() === key(clock), clock);
  assert.deepEqual(m.tabStops(), [key('12:00')]);
  m.point('12:00').focus();
  for (const [name, clock] of [['ArrowRight', '12:00'], ['ArrowLeft', '08:00'], ['ArrowLeft', '07:00'], ['Home', '06:00'], ['ArrowLeft', '06:00'], ['End', '12:00']]) {
    assert.equal(m.send(m.active(), name), true, name);
    at(clock);
  }
  assert.equal(m.send(m.active(), 'ArrowLeft', {shiftKey: true}), true);
  at('08:00');
  const ignored = [...['ctrlKey', 'metaKey', 'altKey'].map(name => ['ArrowLeft', {[name]: true}]), ['Enter', {isComposing: true}], ['Enter', {keyCode: 229}], ['Enter', {repeat: true}], [' ', {repeat: true}],
    ...['ArrowUp', 'ArrowDown', 'PageUp', 'PageDown', 'Tab', 'Escape', 'a', 'constructor'].map(name => [name, {}]), ['Tab', {shiftKey: true}]];
  for (const [name, fields] of ignored) {
    assert.equal(m.send(m.active(), name, fields), false, `${name} ${JSON.stringify(fields)}`);
    at('08:00');
    assert.equal(m.place.search, '');
  }
  assert.equal(m.send(m.active(), 'Enter'), true);
  await m.settle();
  assert.equal(m.send(m.active(), ' '), true);
  await m.settle();
  assert.deepEqual([m.place.search, m.place.history.entries.length, m.reads().length], [`?window=${id('08:00')}`, 2, 1]);
  at('08:00');
  const search = m.place.search;
  for (const node of [m.one('[data-history-chart]'), ...m.all('[data-history-interval]')]) for (const name of ['Enter', ' ', 'ArrowLeft']) assert.equal(m.send(node, name), false);
  assert.ok(m.all('[data-history-interval]').length === 4 && m.all('[data-history-interval]').every(node => node.getAttribute('role') === 'img' && !node.hasAttribute('tabindex')));
  assert.equal(m.place.search, search);
});

test('E96: a selector, a page button, the disclosure and a table button keep their own keys', async () => {
  const m = await mounted({server: {[`${READ}?metric=posts&limit=6`]: answer('six1')}});
  await m.choose('size', '6');
  const stops = m.tabStops(), nodes = ['[data-history-metric]', '[data-history-size]', '[data-history-action="older"]', 'summary', '[data-history-action="select"]'].map(m.one);
  for (const node of nodes) for (const name of ['ArrowLeft', 'Home', 'Enter', ' ']) assert.equal(m.send(node, name), false);
  assert.deepEqual([m.tabStops(), m.place.search], [stops, '']);
  await m.press(m.one('[data-history-action="select"]'));
  assert.equal(m.place.search, `?window=${id('12:00')}`);
});

test('E162: a click on the marker of a window selects it; a click on another marker, the band or a line does nothing', async () => {
  const m = await mounted();
  await m.press(m.point('07:00').querySelector('[data-history-marker]'));
  assert.deepEqual([m.place.search, m.tabStops()], [`?window=${id('07:00')}`, [key('07:00')]]);
  for (const node of [m.all('[data-history-interval]')[0].querySelector('[data-history-marker]'), m.one('[data-history-band]'), m.one('[data-history-line]'), m.one('[data-history-axis]')]) {
    node.dispatchEvent(event('click', {button: 0}));
    await m.settle();
  }
  assert.deepEqual([m.place.search, m.tabStops(), m.place.history.entries.length], [`?window=${id('07:00')}`, [key('07:00')], 2]);
});

test('E83, E98: a new page keeps the focus on the same item; a lost item gives it to the heading; a field outside keeps it', async () => {
  const later = answer('page', data => { data.intervals[7].point.numerator = 4; });
  for (const find of [m => m.point('08:00'), m => m.all('[data-history-action="select"]')[1], m => m.one('[data-history-metric]'), m => m.root.querySelector('[name="query"]')]) {
    const m = await mounted(), node = find(m);
    node.focus();
    m.server.routes[POSTS] = later;
    await m.revalidate();
    focused(m, find(m), 'the same item');
    assert.equal(m.active().isConnected, true);
  }
  const shorter = answer('page', data => { data.intervals = data.intervals.filter(row => row.interval_key !== key('08:00')); });
  for (const [start, expected] of [['08:00', m => m.heading], ['06:00', m => m.point('06:00')]]) {
    const m = await mounted();
    m.point(start).focus();
    m.server.routes[POSTS] = shorter;
    await m.revalidate();
    focused(m, expected(m), start);
    assert.deepEqual(m.tabStops(), [key(start === '08:00' ? '12:00' : '06:00')]);
  }
});

test('E84, AC11: the disclosure stays open, and a language change changes texts only', async () => {
  const m = await mounted({server: {[`${READ}?metric=controversy_inputs&limit=12`]: answer('inputs')}}), box = m.one('[data-history-disclosure]');
  box.open = true;
  box.dispatchEvent(new Event('toggle'));
  await m.press(m.point('08:00'));
  await m.revalidate();
  await m.choose('metric', 'controversy_inputs');
  m.point('08:00').focus();
  const calls = m.calls.length, state = JSON.stringify(m.screen.stream.state);
  m.translator.set('ko');
  await m.settle();
  assert.deepEqual([box.open, m.calls.length, JSON.stringify(m.screen.stream.state)], [true, calls, state]);
  focused(m, m.point('08:00'));
  assert.equal(m.heading.textContent, KO.t('monitoring.historyPanel.title'));
  assert.equal(m.text('[data-history-summary] h3'), KO.t('monitoring.historySummary.selected'));
  assert.ok(m.point('08:00').getAttribute('aria-label').includes(KO.t('monitoring.historyStatus.collected')));
});

test('E156, E168: in KO each text of the chart comes from the KO catalog, with the same numbers and UTC times', async () => {
  const windows = answer('page', data => { data.intervals = data.intervals.slice(6).map((row, index) => ({...row, interval_start: `2026-11-01T0${5 - index}:30:00+00:00`, interval_end: `2026-11-01T0${6 - index}:30:00+00:00`,
    metrics_retrieved_at: `2026-11-01T0${6 - index}:30:40+00:00`})); });
  const zone = process.env.TZ;
  try {
    for (const name of ['Asia/Seoul', 'America/New_York']) for (const locale of ['en', 'ko']) {
      process.env.TZ = name;
      const m = await mounted({locale, server: {[POSTS]: windows}}), text = written(m.panel);
      for (const value of ['2026-11-01 05:30:00 (UTC)', '2026-11-01 06:30:00 (UTC)', '2026-11-01 05:30:40 (UTC)']) assert.ok(text.includes(value), `${name} ${locale} ${value}`);
    }
  } finally { if (zone === undefined) delete process.env.TZ; else process.env.TZ = zone; }
  const m = await mounted({locale: 'ko'}), {catalogs} = await import('../../src/smi_review/static/client/catalogs.mjs');
  const english = Object.keys(catalogs.en).filter(item => item.startsWith('monitoring.history') && catalogs.en[item] !== catalogs.ko[item]).map(item => catalogs.en[item]).filter(value => !value.includes('{') && value.length > 5);
  const text = written(m.panel);
  assert.ok(english.length > 80);
  for (const value of english) assert.equal(text.includes(value), false, value);
  assert.deepEqual(m.all('[data-history-label]').map(node => node.textContent), ['게시물', '값 없음', 'UTC', '최신']);
  const none = await mounted({locale: 'ko', server: {[POSTS]: answer('page', data => { data.intervals = []; data.latest_window_id = null; data.loaded_from = null; data.loaded_to = null; })}});
  assert.deepEqual([none.text('[data-history-note="empty"]'), none.all('[data-history-chart]').length], [KO.t('monitoring.historyPanel.empty'), 0]);
});

test('E18, E120: the ten result items, and a metric with no method', async () => {
  const names = ['decision', 'population', 'market_coverage', 'source_coverage', 'time_window', 'method_versions', 'evidence', 'uncertainty', 'freshness', 'limits'];
  const stubbed = answer('stub'), m = await mounted({query: `?window=${id('06:00')}`, server: {[`${READ}?metric=stub_metric&limit=12`]: stubbed, [POSTS]: answer('page', data => { data.metrics = stubbed.data.metrics; }),
    [`${READ}?metric=coded_negative_share&limit=12`]: answer('notInstalled')}});
  const check = () => { assert.deepEqual(m.all('[data-history-item]').map(node => node.getAttribute('data-history-item')), names); for (const name of names) assert.ok(m.item(name).length > 2, name); };
  check();
  assert.deepEqual([m.item('decision'), m.item('market_coverage'), m.item('uncertainty')], ['No comparison was made', 'Unknown', 'Exact for this sample']);
  assert.ok(m.item('freshness').includes(EN.t('monitoring.historySummary.noAge')));
  await m.choose('metric', 'stub_metric');
  check();
  assert.ok(m.item('freshness').includes('at most 10 minutes'));
  assert.ok(m.item('method_versions').includes('stub_metric') && m.item('method_versions').includes('stub-v1'));
  assert.equal(m.text('[data-history-label="unit"]'), 'likes');
  await m.choose('metric', 'coded_negative_share');
  assert.equal(m.text('[data-history-note="metric"]'), EN.t('monitoring.historyMetricReason.method_not_installed'));
  assert.deepEqual([m.all('[data-history-tick="value"]').length, m.all('[data-history-row]').length], [0, 8]);
});

test('E66, S21-R1-C5: a row with an unknown status shows no number in the chart, the summary, the table and the accessible names', async () => {
  const m = await mounted({server: {[POSTS]: answer('page', data => { data.intervals[1].status = 'future_status'; })}});
  const point = m.point('12:00'), row = m.all('[data-history-row]')[1], cell = name => row.querySelector(`[data-history-field="${name}"]`).textContent, unreadable = EN.t('monitoring.value.unreadable');
  assert.equal(point.getAttribute('aria-label'), `${time('12:00')}, Unrecognized value, ${unreadable}, Latest`);
  assert.equal(point.querySelector('[data-history-marker]').getAttribute('data-history-marker'), 'none');
  assert.deepEqual(['status', 'value', 'numerator', 'denominator'].map(cell), ['Unrecognized value', unreadable, unreadable, unreadable]);
  assert.deepEqual(['value', 'numerator', 'denominator'].map(name => m.text(`[data-history-fact="${name}"] [data-history-field="${name}"]`)), [unreadable, unreadable, unreadable]);
  assert.ok(m.item('source_coverage').startsWith('Unrecognized value') && m.item('evidence').startsWith(unreadable));
  const texts = m.all('[data-history-value]').map(node => `${node.textContent} ${node.getAttribute('aria-label') ?? ''}`);
  assert.ok(texts.some(text => text.includes('at least 10 posts')) && texts.length > 50);
  assert.equal(texts.filter(text => text.trim() === '2').length, 1, 'only the tick 2 of the value axis');
  assert.equal(texts.some(text => /at least 2 |2 captures/.test(text)), false);
});

test('E101: a window that is latest and selected has both marks, also in the status lane', async () => {
  const m = await mounted({query: `?window=${id('12:00')}`, server: {[POSTS]: answer('revoked', data => { data.latest_window_id = id('12:00'); data.intervals[1].window_id = id('12:00'); })}});
  assert.deepEqual([m.all('[data-history-latest]').length, band(m), m.one('[data-history-latest]').getAttribute('cy')], [1, 1, '208']);
  assert.deepEqual(m.all('[data-history-label]').map(node => node.textContent).filter(text => ['Latest', 'Selected'].includes(text)).sort(), ['Latest', 'Selected']);
  assert.equal(m.all('[data-history-field="marks"]')[1].textContent, 'Latest, Selected');
});

test('E131, AC15: a window with no start has no marker: the keys pass over it, the chart keeps one tab stop, and the table selects it', async () => {
  for (const clock of ['12:00', '07:00', '06:00']) {
    const m = await mounted({server: {[POSTS]: answer('page', data => { data.intervals.find(row => row.interval_key === key(clock)).interval_start = null; })}});
    const drawn = ['06:00', '07:00', '08:00', '12:00'].filter(item => item !== clock);
    assert.equal(m.point(clock), null);
    assert.deepEqual(m.tabStops(), [key(drawn.at(-1))], clock);
    m.point(drawn.at(-1)).focus();
    m.send(m.active(), 'Home');
    focused(m, m.point(drawn[0]), clock);
    for (const next of drawn.slice(1)) { m.send(m.active(), 'ArrowRight'); focused(m, m.point(next), next); }
    await m.press(m.all('[data-history-action="select"]').find(node => node.getAttribute('aria-label')?.includes(clock) || node.textContent.includes(clock)));
    assert.deepEqual([m.place.search, m.tabStops()], [`?window=${id(clock)}`, [key(drawn.at(-1))]]);
  }
});

test('E121: an accepted collection starts no read of the history before the timer', async () => {
  const m = await mounted({command: () => recorded('collected')});
  m.type('[name="window_end"]', '2026-10-28T09:00:00Z');
  await m.click('[data-action="collect"]');
  assert.deepEqual([m.commands.length, m.reads().length], [1, 1]);
  await m.revalidate();
  assert.equal(m.reads().length, 2);
});

test('E161: 49 windows on one page: the newest is on top, the keys reach the oldest, and the table has 49 buttons', async () => {
  // Rows of `MonitoringHistory._intervals`: 48 windows one minute apart, one gap and one window 40 days older.
  const base = rowAt('06:00'), end = Date.parse('2026-10-28T12:00:00Z'), iso = value => new Date(value).toISOString().replace('.000Z', '+00:00');
  const windowRow = (number, to) => ({...copy(base), interval_key: `window:${number}`, window_id: `00000000-0000-4000-8000-${String(number).padStart(12, '0')}`, interval_start: iso(to - 60_000), interval_end: iso(to), joins_previous: false});
  const near = Array.from({length: 48}, (_, index) => windowRow(100 + index, end - index * 60_000)), old = windowRow(999, end - 40 * 86_400_000);
  const gap = {...copy(rowAt('11:00')), interval_key: 'gap:x', interval_start: old.interval_end, interval_end: near.at(-1).interval_start};
  const m = await mounted({server: {[POSTS]: answer('page', data => { data.intervals = [...near, gap, old]; data.latest_window_id = near[0].window_id; })}});
  const points = m.all('[data-history-point]');
  assert.deepEqual([points.length, points.at(-1).getAttribute('data-history-point'), m.all('[data-history-action="select"]').length], [49, 'window:100', 49]);
  points.at(-1).focus();
  for (let index = 0; index < 48; index += 1) m.send(m.active(), 'ArrowLeft');
  assert.equal(m.active().getAttribute('data-history-point'), 'window:999');
  await m.press(points.at(-1));
  assert.equal(m.place.search, `?window=${near[0].window_id}`);
});

test('AC9, AC14: a closed screen holds no page and starts no read', async () => {
  const m = await mounted(), reads = m.reads().length;
  m.screen.close();
  assert.deepEqual([m.screen.stream.state.page, m.screen.stream.lease, m.panel.querySelectorAll('[data-history-value]').length], [null, null, 0]);
  await m.revalidate();
  assert.equal(m.reads().length, reads);
});
