/** S20 AC18, row E83: one parity test for each of the nine retired monitoring pages (items P01-P114 of the S20 contract).
 *
 * `tests/fixtures/s20/legacy-<page>-<state>.html` are the retired pages, and `m1.json` holds the real M1 answers over the same rows, so a
 * fact of the old page must be in the new screen with the same value (`.scratch/pilot-roadmap/implementor/s20_legacy_record.py` made both).
 * Each `item` first finds the old text in the fixture and then the M1 place in the real client. An item that the old page could not show
 * in its text (a redirect, a database failure) has only its M1 place. The last test requires each item of the map one time or more.
 */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';

import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import {health} from './discovery-values.mjs';
import {LOST, copy, failure, readOf, recorded, setup} from './monitoring-harness.mjs';

const EN = createI18n(undefined, 'en');
const BODIES = JSON.parse(readFileSync(new URL('../fixtures/s20/m1.json', import.meta.url), 'utf8'));
const covered = new Set();
const entities = {'&quot;': '"', '&#x27;': "'", '&lt;': '<', '&gt;': '>', '&amp;': '&'};
const unescape = value => value.replace(/&(?:quot|#x27|lt|gt|amp);/g, match => entities[match]);
/** The old page: `html`, its `text` without markup, its `title`, and the JSON of each `pre`. */
function legacy(state) {
  const html = readFileSync(new URL(`../fixtures/s20/legacy-${state}.html`, import.meta.url), 'utf8');
  return {html, text: unescape(html.slice(html.indexOf('<main')).replace(/<[^>]+>/g, '\u0001')).replace(/\u0001+/g, ' '), title: html.match(/<title>(.*?) · /)[1],
    documents: [...html.matchAll(/<pre>([\s\S]*?)<\/pre>/g)].map(match => JSON.parse(unescape(match[1])))};
}
/** Check one item: each `old` text is in the page, then `check` proves the M1 place. */
function item(ids, page, old, check) {
  for (const text of [old].flat()) assert.ok(text instanceof RegExp ? text.test(page.text) || text.test(page.html) : page.text.includes(text) || page.html.includes(text), `${ids}: the old page has ${text}`);
  check();
  for (const id of ids.split(' ')) covered.add(id);
}
const at = iso => `${iso.slice(0, 10)} ${iso.slice(11, 19)} (UTC)`;
const readsOf = state => copy(BODIES[state].reads);
async function open(state, path, options = {}) {
  const m = setup({path, reads: readsOf(state), command: () => copy(BODIES[state].command.answer), ...options});
  await m.settle();
  return m;
}
const shows = (m, key, params) => assert.ok(m.visible().split('\n').includes(EN.t(key, params)), `${key} is not on the screen`);
const inspects = (m, key, params) => assert.ok([...m.inspector.descendants()].some(node => node.ownText === EN.t(key, params)), `${key} is not in the inspector`);
/** The text of each shown value of `name` in the element list. */
const values = (nodes, name) => nodes.map(node => node.querySelector(`[data-monitoring-value="${name}"]`)?.textContent ?? null);
const labelled = (m, name, key) => assert.ok(m.all(`[data-monitoring-field="${name}"]`).some(node => node.children[0].textContent === EN.t(`monitoring.field.${key}`)), name);
const links = (m, name) => m.all(`[data-monitoring-link="${name}"]`).map(node => node.getAttribute('href'));
const matches = (page, pattern) => [...page.text.matchAll(pattern)].map(match => match.slice(1));
const SETTINGS = ['query', 'cadence_minutes', 'window_minutes', 'max_records', 'retention_hours', 'source_policy_id'];
const TOPIC = '/monitoring/topics/cushion';
const YES = {True: 'Yes', False: 'No'};
const code = (namespace, value) => EN.t(`monitoring.${namespace}.${value}`);

/** The capture fields P32-P40 and P112 of one old panel against one M1 capture element. */
function captureParity(ids, page, m, article) {
  const id = article.getAttribute('data-capture-id'), start = page.html.indexOf(`/monitoring/observations/${id}">Capture detail`), from = page.html.lastIndexOf('<section', start);
  const panel = page.html.slice(from, page.html.indexOf('</section>', from)), old = {html: panel, text: unescape(panel.replace(/<[^>]+>/g, ' '))};
  const value = name => article.querySelector(`[data-monitoring-value="${name}"]`)?.textContent ?? null;
  item(ids.title, old, /X post \d+/, () => assert.equal(article.querySelector('[data-capture-title]').textContent, old.text.match(/X post \d+/)[0]));
  item('P34', old, 'Source reference', () => {
    const link = article.querySelector('[data-monitoring-link="source"]');
    assert.deepEqual([link.getAttribute('href'), link.getAttribute('rel'), link.textContent], [panel.match(/href="(https:[^"]+)"/)[1], 'noreferrer', EN.t('monitoring.capture.sourceLink')]);
  });
  const lost = old.text.match(/Evidence unavailable: (\w+)/);
  if (lost) {
    item('P35', old, 'Evidence unavailable', () => {
      assert.equal(article.querySelector('[data-capture-state]').textContent, code('captureState', lost[1]));
      assert.equal(article.querySelector('[data-capture-text]'), null);
    });
  } else {
    item('P36', old, 'Source metrics', () => {
      assert.equal(article.querySelector('[data-capture-text]').textContent, unescape(panel.match(/<p class="lede">(.*?)<\/p>/s)[1]));
      const metrics = JSON.parse(old.text.match(/Source metrics: (\{.*?\})/)[1]);
      for (const name of ['like_count', 'repost_count', 'reply_count', 'view_count']) {
        assert.equal(value(name), Object.hasOwn(metrics, name) && metrics[name] !== null ? String(metrics[name]) : EN.t('monitoring.value.notReported'), name);
      }
    });
  }
  item('P37', old, 'captured_at', () => {
    const times = [...panel.matchAll(/<dt>(\w+)<\/dt><dd>(.*?)<\/dd>/g)];
    assert.equal(times.length, 5);
    for (const [, name, shown] of times) assert.equal(value(name), shown === 'Unknown' ? EN.t('monitoring.value.unknownTime') : at(shown), name);
  });
  item('P38', old, 'Missing fields: ', () => {
    const missing = old.text.match(/Missing fields: (.*?)\s{2}/)?.[1] ?? old.text.match(/Missing fields: ([^<]*?) Original/)[1];
    assert.equal(value('missing_fields'), missing.trim() === 'None reported' ? EN.t('monitoring.capture.noneMissing') : missing.trim().split(', ').map(name => code('missingField', name)).join(', '));
  });
  item('P39', old, 'Original capture: ', () => {
    const [, capture, policy] = old.text.match(/Original capture: (\S+) · policy: (\S+)/);
    assert.deepEqual([value('capture_id'), value('policy_context_id')], [capture, policy]);
  });
  item('P40 P112', old, ['Acquisition and metric meanings', '<details>'], () => {
    const details = article.querySelector('[data-monitoring-details="acquisition"]'), document = JSON.parse(unescape(panel.match(/<pre>([\s\S]*?)<\/pre>/)[1]));
    assert.deepEqual([details.tagName, details.hasAttribute('open'), details.children[0].tagName, details.children[0].textContent], ['DETAILS', false, 'SUMMARY', EN.t('monitoring.capture.acquisition')]);
    const shown = name => details.querySelector(`[data-monitoring-value="${name}"]`).textContent;
    assert.deepEqual([shown('requests'), shown('bytes_read'), shown('route')], [String(document.requests), String(document.bytes_read), code('route', document.route)]);
    const meanings = [...panel.matchAll(/<li>(\w+): /g)].map(match => match[1]);
    assert.equal(meanings.length, 4);
    for (const name of meanings) assert.ok(details.textContent.includes(EN.t(`monitoring.metric.${name}.meaning`)), name);
  });
}

test('T: the topics page', async () => {
  const two = legacy('topics-two'), m = await open('topics-two', '/monitoring/topics');
  item('P01', two, '<h1>Recent X monitoring topics</h1>', () => { shows(m, 'monitoring.topics.title'); assert.equal(EN.t('nav.monitoring'), 'Market monitoring'); });
  item('P02', two, 'independent of scheduled KB keywords and frozen snapshot investigations', () => shows(m, 'monitoring.topics.independentNote'));
  item('P03 P83', two, 'revision 1', () => {
    const rows = [...two.html.matchAll(/<a href="(\/monitoring\/topics\/[^"]+)">([^<]+)<\/a> · revision (\d+)/g)].map(match => match.slice(1));
    assert.equal(rows.length, 2);
    const shown = m.all('[data-topic-key]');
    assert.deepEqual(shown.map((node, index) => [links(m, 'topic')[index], node.getAttribute('data-topic-key'), values([node], 'version')[0]]), rows);
    labelled(m, 'version', 'version');
  });
  const empty = await open('topics-empty', '/monitoring/topics');
  item('P04', legacy('topics-empty'), 'Configure a topic', () => { assert.equal(/· revision/.test(legacy('topics-empty').text), false); shows(empty, 'monitoring.topics.empty'); });
  const reader = await open('topics-reader', '/monitoring/topics');
  item('P05 P84', two, 'Configure a topic', () => {
    shows(m, 'monitoring.form.newTopic');
    assert.equal(m.all('[data-monitoring-form]').length, 1);
    assert.equal(legacy('topics-reader').text.includes('Configure a topic'), false);
    shows(reader, 'monitoring.operatorRequired');
    assert.ok([...reader.all('input'), ...reader.all('select')].every(node => node.disabled));
  });
  item('P06 P87', two, ['Stable topic key', 'name="topic_key" value="" required'], () => {
    shows(m, 'monitoring.form.topicKey');
    assert.equal(m.all('[data-required]').length, 7);
    assert.ok(['topic_key', ...SETTINGS].every(name => m.one(`[name="${name}"]`).getAttribute('aria-required') === 'true'));
  });
  item('P07', two, 'Topic settings JSON', () => {
    const settings = JSON.parse(unescape(two.html.match(/<textarea[^>]*>([\s\S]*?)<\/textarea>/)[1]));
    assert.deepEqual(Object.keys(settings).sort(), [...SETTINGS].sort());
    for (const name of SETTINGS) { shows(m, `monitoring.form.${name}`); assert.equal(m.one(`[name="${name}"]`).value, String(settings[name]), name); }
  });
  item('P08', two, ['The source policy must already be configured by a trusted operator.', 'Cadence is an explicit UTC epoch boundary; collection is manually invoked.'], () => {
    shows(m, 'monitoring.form.policyNote');
    shows(m, 'monitoring.form.cadenceNote');
    assert.deepEqual(m.all('[name="source_policy_id"] option').map(node => node.getAttribute('value')), ['', 'offline-x']);
  });
  item('P09', two, 'Save topic revision', () => shows(m, 'monitoring.form.save'));
  item('P82', two, '', () => assert.equal(m.document.title, `${two.title} · Social Marketing Intelligence`));
  item('P85 P86 P92', two, ['name="csrf"', 'name="request_id"', 'name="expected_version" value="0"'], () => {});
  const saved = await open('topics-two', '/monitoring/topics', {command: () => recorded('configured', data => { data.topic_key = 'cushion'; data.version = 1; })});
  Object.assign(saved.server.routes, readsOf('topic-new'));
  saved.type('[name="topic_key"]', 'cushion');
  await saved.click('[data-action="save"]');
  assert.equal(saved.commands[0].body.expected_head, null);
  assert.match(saved.commands[0].body.request_id, /^[0-9a-f-]{36}$/);
  assert.equal(saved.place.pathname, TOPIC);
  const lost = await open('topics-two', '/monitoring/topics', {server: {'/monitoring/topics': failure('unavailable')}});
  item('P99', two, '', () => { shows(lost, 'monitoring.view.unavailable'); assert.ok(lost.one('[data-monitoring-panel="topic-list"] [data-action="retry"]')); });
});

test('D: the topic page', async () => {
  const active = legacy('topic-active'), m = await open('topic-active', TOPIC), fresh = legacy('topic-new'), start = await open('topic-new', TOPIC);
  const paused = legacy('topic-paused'), stopped = await open('topic-paused', TOPIC);
  item('P11', active, '← Topics', () => assert.deepEqual([links(m, 'topics'), m.text('[data-monitoring-link="topics"]')], [['/monitoring/topics'], EN.t('monitoring.topic.back')]));
  item('P12', active, '<h1>cushion</h1>', () => shows(m, 'monitoring.topic.title', {key: 'cushion'}));
  item('P13', paused, 'Topic revision 2. Current source policy:', () => {
    const policy = JSON.parse(paused.text.match(/Current source policy: (\{.*?\})/)[1]), node = stopped.panel('policy');
    assert.equal(stopped.text('[data-monitoring-panel="last-collection"] [data-monitoring-value="version"]'), '2');
    const shown = name => node.querySelector(`[data-monitoring-value="${name}"]`).textContent;
    for (const name of ['can_process', 'can_display', 'can_retain', 'revoked']) assert.equal(shown(name), policy[name] ? 'Yes' : 'No', name);
    assert.deepEqual([shown('context_id'), shown('expires_at')], [policy.context_id, EN.t('monitoring.value.noExpiry')]);
  });
  item('P14 P88', active, 'Revise settings', () => {
    shows(m, 'monitoring.form.revise');
    const settings = JSON.parse(unescape(active.html.match(/<textarea[^>]*>([\s\S]*?)<\/textarea>/)[1]));
    for (const name of SETTINGS) assert.equal(m.one(`[name="${name}"]`).value, String(settings[name]), name);
  });
  item('P06 P89', active, 'name="topic_key" value="cushion"', () => assert.equal(m.all('[name="topic_key"]').length, 0));
  item('P15', active, ['Window end (explicit UTC cadence boundary)', 'placeholder="2026-10-28T12:00:00+00:00"', 'Collect bounded offline window'], () => {
    shows(m, 'monitoring.collect.windowEnd');
    assert.equal(m.one('[name="window_end"]').getAttribute('placeholder'), '2026-10-28T12:00:00+00:00');
    shows(m, 'monitoring.collect.action');
    shows(m, 'monitoring.collect.manualNote');
  });
  item('P17', active, ['Assess volume / retained assessment history', 'Assess possible controversy / semantic history'], () => {
    assert.deepEqual([links(m, 'history-volume'), links(m, 'history-controversy')], [['/monitoring/assessments?topic=cushion'], ['/monitoring/semantic-assessments?topic=cushion']]);
    shows(m, 'monitoring.assessments.volumeLink');
    shows(m, 'monitoring.assessments.controversyLink');
  });
  item('P18', active, '<h2>Periodic X polling</h2>', () => shows(m, 'monitoring.polling.title'));
  item('P19', active, 'Explicit trusted operator activation and a separately authorized worker are required. Runtime defaults disable live calls. Final charges remain unknown until reconciled.',
    () => { for (const name of ['authorityNote', 'liveDisabledNote', 'chargesNote']) shows(m, `monitoring.polling.${name}`); });
  item('P20', active, 'enabled: True', () => {
    for (const [page, screen, count] of [[active, m, 1], [paused, stopped, 1]]) {
      const old = matches(page, /Topic revision (\d+) · enabled: (True|False) · next window: (\S+) · activated by (\S+)/g), rows = screen.all('[data-activation-id]');
      assert.equal(old.length, count);
      assert.deepEqual(rows.map((_, index) => ['topic_version', 'enabled', 'next_window_end', 'activated_by'].map(name => values(rows, name)[index])),
        old.map(([version, enabled, end, actor]) => [version, YES[enabled], at(end), actor]));
    }
  });
  item('P21 P100', fresh, 'No captures retained.', () => {
    assert.equal(/enabled: |No failure recorded/.test(fresh.text), false);
    assert.equal(start.text('[data-monitoring-section="activations"] [data-value="not_activated"]'), EN.t('monitoring.pollingState.not_activated'));
    for (const key of ['monitoring.attempt.empty', 'monitoring.windows.empty', 'monitoring.captures.empty']) shows(start, key);
  });
  const attempts = m.all('[data-attempt-id]');
  item('P22', active, ['uncertain', 'No failure recorded'], () => {
    const old = matches(active, /(\d{4}-\S+) · (\w+) · (No failure recorded|\w+)/g);
    assert.equal(old.length, 2);
    assert.deepEqual(attempts.map((_, index) => ['window_end', 'state', 'reason'].map(name => values(attempts, name)[index])),
      old.map(([end, state, reason]) => [at(end), code('attemptState', state), reason === 'No failure recorded' ? EN.t('monitoring.attempt.noFailure') : code('storedReason', reason)]));
  });
  item('P23', active, 'Original window', () => assert.deepEqual(attempts.flatMap(node => node.querySelectorAll('[data-action="select-window"]').map(button => button.getAttribute('data-window-id'))),
    [...active.html.matchAll(/\/monitoring\/windows\/([^"]+)">Original window/g)].map(match => match[1])));
  item('P24', active, 'Cost / unresolved commitment', () => assert.deepEqual(attempts.flatMap(node => node.querySelectorAll('[data-monitoring-link="cost"]').map(link => link.getAttribute('href'))),
    [...active.html.matchAll(/href="(\/costs\/[^"]+)">Cost \/ unresolved commitment/g)].map(match => match[1])));
  item('P25', active, 'Bounded attempt receipt', () => {
    const receipts = active.documents.filter(document => Object.hasOwn(document, 'cooldown_seconds') && Object.hasOwn(document, 'bounds')).slice(0, 2);
    for (const name of ['requests', 'bytes_read', 'response_status', 'cooldown_seconds']) assert.deepEqual(values(attempts, name), receipts.map(document => String(document[name])), name);
  });
  item('P26', active, ['Original collection windows', 'Empty or partial coverage does not establish market absence.'], () => { shows(m, 'monitoring.windows.title'); shows(m, 'monitoring.windows.absenceNote'); });
  item('P27', active, /→/, () => {
    const old = [...active.html.matchAll(/\/monitoring\/windows\/([^"]+)">(\S+) → (\S+)<\/a>/g)].map(([, id, from, to]) => [id, at(from), at(to)]), rows = m.all('[data-window-row]');
    assert.equal(old.length, 3);
    assert.deepEqual(rows.map((node, index) => [node.querySelector('[data-action="select-window"]').getAttribute('data-window-id'), values(rows, 'window_start')[index], values(rows, 'window_end')[index]]), old);
  });
  item('P28', active, ['Retained capture timeline', 'repeated windows do not refresh source or import times. This is not a trend or alert.'], () => { shows(m, 'monitoring.captures.title'); shows(m, 'monitoring.captures.note'); });
  item('P29', fresh, 'No captures retained.', () => shows(start, 'monitoring.captures.empty'));
  const captures = m.all('[data-monitoring-panel="captures"] [data-capture-id]');
  assert.deepEqual(captures.map(node => node.getAttribute('data-capture-id')).sort(), [...active.html.matchAll(/\/monitoring\/observations\/([^"]+)">Capture detail/g)].map(match => match[1]).sort());
  assert.equal(captures.length, 15);
  item('P33', active, 'Capture detail', () => assert.deepEqual(new Set(links(m, 'capture')), new Set(captures.map(node => `/monitoring/observations/${node.getAttribute('data-capture-id')}`))));
  for (const article of captures) captureParity({title: 'P32'}, active, m, article);
  const second = legacy('topic-second-page'), pages = await open('topic-second-page', TOPIC);
  for (let step = 0; step < 2; step += 1) await pages.click('[data-monitoring-panel="captures"] [data-action="next-captures"]');
  item('P30 P90', second, 'Capture detail', () => {
    // The old page holds 50 captures and an M1 page 25: the second old page is the third M1 page.
    assert.ok(pages.calls.includes(`GET ${TOPIC}/captures?cursor=50`));
    const shown = pages.all('[data-monitoring-panel="captures"] [data-capture-id]').map(node => node.getAttribute('data-capture-id'));
    assert.equal(shown.length, 17);
    assert.deepEqual(shown, [...second.html.matchAll(/\/monitoring\/observations\/([^"]+)">Capture detail/g)].map(match => match[1]));
    shows(pages, 'monitoring.page.first');
  });
  const old = await open('topic-second-page', `${TOPIC}?offset=50`);
  assert.equal(old.all('[data-monitoring-panel="captures"] [data-capture-id]').length, 25);
  shows(old, 'monitoring.page.next');
  item('P31', paused, 'Configuration history', () => {
    const revisions = paused.documents.find(document => Array.isArray(document)), rows = stopped.all('[data-revision]');
    assert.equal(revisions.length, 2);
    const shown = rows.map((node, index) => [node.getAttribute('data-revision'), values(rows, 'recorded_by')[index], values(rows, 'recorded_at')[index], values(rows, 'query')[index]]);
    assert.deepEqual(shown.sort(), revisions.map(row => [String(row.version), row.recorded_by, at(row.recorded_at), row.document.query]).sort());
  });
  item('P82', active, '', () => assert.equal(m.document.title, `${active.title} · Social Marketing Intelligence`));
  const missing = setup({path: '/monitoring/topics/unknown', reads: {}});
  await missing.settle();
  item('P91', active, '', () => shows(missing, 'monitoring.notFound'));
  item('P84 P87', active, ['name="window_end" value=""', 'required'], () => {
    assert.deepEqual(m.all('[data-monitoring-form]').map(node => node.getAttribute('data-monitoring-form')), ['settings', 'collect', 'volume', 'controversy']);
    for (const name of ['window_end', 'detection_window_id', 'window_id']) assert.equal(m.one(`[name="${name}"]`).getAttribute('aria-required'), 'true', name);
    assert.equal(m.one('[name="baseline_window_id"]').getAttribute('aria-required'), null);
  });
  const reads = readsOf('topic-active');
  reads['/monitoring/topics'].data.monitoring_operator = false;
  for (const read of Object.values(reads)) read.allowed_actions = [];
  const reader = await open('topic-active', TOPIC, {reads});
  item('P101', active, 'Original collection windows', () => { shows(reader, 'monitoring.operatorRequired'); assert.equal(reader.all('[data-window-row]').length, 3); assert.equal(reader.all('[data-attempt-id]').length, 2); });
  const collected = await open('topic-active', TOPIC, {command: () => recorded('collected')});
  collected.type('[name="window_end"]', '2026-10-28T09:00:00+00:00');
  await collected.click('[data-action="collect"]');
  item('P93', active, 'action="/monitoring/topics/cushion/poll"', () => {
    assert.equal(collected.commands[0].path, `${TOPIC}/collections`);
    assert.equal(collected.text('[data-action="open-window"]'), EN.t('monitoring.collect.openWindow'));
  });
  item('P86', paused, 'name="expected_version" value="2"', () => assert.equal(stopped.screen.state.topics.cushion.base_version, 2));
});

test('O: the capture page', async () => {
  for (const state of ['capture-available', 'capture-withdrawn', 'capture-denied']) {
    const [route] = Object.keys(BODIES[state].reads), id = route.split('/').at(-1), page = legacy(state), m = await open(state, `/monitoring/observations/${id}`);
    captureParity({title: 'P32'}, page, m, m.one('[data-capture-id]'));
    item('P33', page, 'Capture detail', () => assert.equal(m.place.pathname, page.html.match(/href="([^"]+)">Capture detail/)[1]));
    item('P82', page, '', () => assert.equal(m.document.title, `${page.title} · Social Marketing Intelligence`));
  }
  const missing = setup({path: '/monitoring/observations/11111111-1111-4111-8111-111111111111', reads: {}});
  await missing.settle();
  shows(missing, 'monitoring.notFound');
});

/** The history pages V and S: the lines and the empty text. */
async function historyParity(page, m, path, method) {
  const old = [...page.html.matchAll(/<a href="(\/monitoring\/(?:semantic-)?assessments\/[^"]+)">([^<]+)<\/a> · (?:status (\w+) · )?historical outcome (\w+) · current support (\w+)/g)].map(match => match.slice(1));
  const rows = m.all('[data-assessment-row]'), shown = rows.map((node, index) => [node.querySelector('[data-monitoring-link="assessment"]').getAttribute('href'), values(rows, 'recorded_at')[index],
    ...(method === 'controversy' ? [values(rows, 'status')[index]] : []), values(rows, 'outcome')[index], values(rows, 'current_support')[index]]);
  assert.deepEqual(shown.sort(), old.map(([href, time, status, outcome, support]) => [href, at(time), ...(status ? [code('status', status)] : []), code('outcome', outcome), code('currentSupport', support)]).sort());
  assert.equal(m.all('[data-monitoring-form]').length, 0);
  assert.deepEqual(links(m, 'topic-forms'), ['/monitoring/topics']);
  assert.equal(m.document.title, `${page.title} · Social Marketing Intelligence`);
  const empty = await open('volume-operator', path, {server: {[`/monitoring/assessments?method=${method}`]: recorded('historyVolume', data => { data.method = method; data.assessments = []; data.assessment_count = 0; })}});
  shows(empty, 'monitoring.assessments.empty');
  return old.length;
}

test('V: the volume history page and its form', async () => {
  const page = legacy('volume-operator'), m = await open('volume-operator', '/monitoring/assessments'), form = await open('volume-operator', TOPIC);
  item('P41', page, '<h1>Quantitative X assessments</h1>', () => shows(m, 'monitoring.assessments.volumeTitle'));
  item('P42', page, 'do not establish independent statistical proof or complete market coverage', () => { shows(m, 'monitoring.volume.note'); assert.equal(/synthetic|live/i.test(EN.t('monitoring.volume.note')), false); });
  const threshold = JSON.parse(page.text.match(/Configured thresholds: (\{.*?\})/)[1]), shown = form.panel('volume');
  item('P43 P103', page, 'Configured thresholds:', () => { for (const [name, value] of Object.entries(threshold)) assert.equal(shown.querySelector(`[data-monitoring-value="${name}"]`).textContent, String(value), name); });
  assert.equal(Object.keys(threshold).length, 3);
  item('P44', page, 'Detection window ID', () => { shows(form, 'monitoring.volume.detection'); shows(form, 'monitoring.volume.detectionId'); assert.equal(form.all('[name="detection_choice"] option').length, 1 + form.all('[data-window-row]').length); });
  item('P45', page, 'Baseline window ID (empty records missing baseline)', () => { shows(form, 'monitoring.volume.baseline'); shows(form, 'monitoring.volume.noBaseline'); });
  item('P46', page, '<button type="submit">Assess volume</button>', () => shows(form, 'monitoring.volume.assess'));
  const none = legacy('volume-unconfigured'), off = await open('volume-unconfigured', TOPIC);
  item('P47', none, 'Detection requires a trusted monitoring operator and explicit server threshold configuration.', () => { shows(off, 'monitoring.volume.thresholdRequired'); assert.equal(off.all('[data-monitoring-form="volume"]').length, 0); });
  const lines = await historyParity(page, m, '/monitoring/assessments', 'volume');
  item('P49 P50 P102', page, 'Latest 100 assessments', () => assert.equal(lines, 2));
  item('P84 P85 P87', page, ['name="request_id"', 'name="detection_window_id" value="" required'], () => assert.equal(form.one('[name="detection_window_id"]').getAttribute('aria-required'), 'true'));
  const refused = legacy('volume-refused'), again = await open('volume-refused', TOPIC), sent = BODIES['volume-refused'].command.payload;
  again.type('[name="detection_window_id"]', sent.detection_window_id);
  again.type('[name="baseline_window_id"]', sent.baseline_window_id);
  await again.click('[data-action="assessVolume"]');
  item('P48 P96', refused, ['monitoring_window_not_found', 'Action needs attention', `value="${sent.detection_window_id}"`, `value="${sent.baseline_window_id}"`], () => {
    assert.deepEqual(again.commands[0].body.payload, sent);
    shows(again, 'monitoring.result.refused', {reason: code('reason', 'monitoring_window_not_found')});
    assert.deepEqual([again.one('[name="detection_window_id"]').value, again.one('[name="baseline_window_id"]').value], [sent.detection_window_id, sent.baseline_window_id]);
    assert.equal(again.visible().includes('monitoring_window_not_found'), false);
    assert.equal(again.one('[data-monitoring-result="refused"]').getAttribute('data-value'), 'monitoring_window_not_found');
  });
  const done = await open('volume-operator', TOPIC, {command: () => recorded('assessedVolume')});
  done.type('[name="detection_window_id"]', sent.baseline_window_id);
  await done.click('[data-action="assessVolume"]');
  item('P94', page, 'action="/monitoring/assessments"', () => { shows(done, 'monitoring.volume.openAssessment'); assert.equal(done.commands[0].path, '/monitoring/assessments/volume'); });
});

test('S: the controversy history page and its form', async () => {
  const page = legacy('controversy-operator'), m = await open('controversy-operator', '/monitoring/semantic-assessments'), form = await open('controversy-operator', TOPIC);
  item('P62', page, '<h1>Semantic X assessments</h1>', () => shows(m, 'monitoring.assessments.controversyTitle'));
  item('P63', page, 'not independently verified controversy, sentiment, statistical significance or change over time', () => shows(m, 'monitoring.controversy.note'));
  item('P64 P103', page, 'Configured distinct-post thresholds:', () => {
    const threshold = JSON.parse(page.text.match(/distinct-post thresholds: (\{.*?\})/)[1]);
    assert.equal(Object.keys(threshold).length, 2);
    for (const [name, value] of Object.entries(threshold)) assert.equal(form.panel('controversy').querySelector(`[data-monitoring-value="${name}"]`).textContent, String(value), name);
  });
  item('P65', page, ['Exact recent window ID', 'Assess possible quality controversy'], () => { shows(form, 'monitoring.controversy.window'); shows(form, 'monitoring.controversy.assess'); });
  const none = legacy('controversy-unconfigured'), off = await open('controversy-unconfigured', TOPIC);
  item('P66', none, 'New assessments require a trusted monitoring operator, explicit controversy thresholds and model configuration. Saved assessments reopen without model access.', () => {
    shows(off, 'monitoring.controversy.configurationRequired');
    shows(off, 'monitoring.controversy.reopenNote');
  });
  const lines = await historyParity(page, m, '/monitoring/semantic-assessments', 'controversy');
  item('P68 P50 P102', page, 'Latest 100 assessments', () => assert.equal(lines, 3));
  const refused = legacy('controversy-refused'), again = await open('controversy-refused', TOPIC), sent = BODIES['controversy-refused'].command.payload;
  again.type('[name="window_id"]', sent.window_id);
  await again.click('[data-action="assessControversy"]');
  item('P67 P96', refused, ['monitoring_window_not_found', `value="${sent.window_id}"`], () => {
    assert.deepEqual(again.commands[0].body.payload, sent);
    shows(again, 'monitoring.result.refused', {reason: code('reason', 'monitoring_window_not_found')});
    assert.equal(again.one('[name="window_id"]').value, sent.window_id);
  });
  const done = await open('controversy-operator', TOPIC, {command: () => recorded('assessedControversy')});
  done.type('[name="window_id"]', sent.window_id);
  await done.click('[data-action="assessControversy"]');
  item('P95', page, 'action="/monitoring/semantic-assessments"', () => { shows(done, 'monitoring.controversy.openAssessment'); assert.equal(done.commands[0].path, '/monitoring/assessments/controversy'); });
});

/** The embedded windows of W and C (P104-P111): the summary in the assessment, the full window in the inspector. */
async function windowParity(page, m, names) {
  const ids = [...page.html.matchAll(/Window ID: ([0-9a-f-]{36})/g)].map(match => match[1]), documents = page.documents.filter(document => Object.hasOwn(document, 'topic_revision_id'));
  assert.equal(ids.length, names.length);
  for (const [index, name] of names.entries()) {
    const section = m.one(`[data-monitoring-section="window-${name}"]`), shown = key => section.querySelector(`[data-monitoring-value="${key}"]`).textContent, document = documents[index];
    item('P104 P106', page, ['← Topic', 'Assess volume'], () => assert.deepEqual([section.querySelector('[data-monitoring-link="window-topic"]').getAttribute('href'), section.querySelector('[data-monitoring-link="window-topic"]').textContent],
      [TOPIC, EN.t('monitoring.window.topicLink')]));
    item('P105', page, 'Recent X collection window', () => { assert.equal(shown('window_id'), ids[index]); assert.ok(section.textContent.includes(EN.t('monitoring.window.title'))); });
    item('P107', page, /→/, () => {
      const [from, to] = page.text.slice(page.text.indexOf(`Window ID: ${ids[index]}`)).match(/(\d{4}-\S+) → (\d{4}-\S+)/).slice(1);
      assert.deepEqual([shown('window_start'), shown('window_end')], [at(from), at(to)]);
    });
    item('P108', page, 'Market coverage: unknown', () => assert.equal(shown('market_coverage'), code('marketCoverage', 'unknown')));
    m.press(section.querySelector('[data-action="select-window"]'));
    await m.settle();
    const inspected = key => m.inspector.querySelector(`[data-monitoring-value="${key}"]`).textContent;
    item('P109', page, 'topic_revision_id', () => {
      inspects(m, 'monitoring.window.title');
      assert.deepEqual([inspected('window_id'), inspected('collected_by'), inspected('imported_at')], [ids[index], document.collected_by, at(document.imported_at)]);
      const coverage = m.inspector.querySelector('[data-monitoring-section="coverage"]'), acquisition = m.inspector.querySelector('[data-monitoring-section="acquisition"]');
      for (const key of ['scanned_records', 'selected_records', 'duplicate_records', 'withdrawn_records']) assert.equal(coverage.querySelector(`[data-monitoring-value="${key}"]`).textContent, String(document.coverage[key]), key);
      assert.equal(acquisition.querySelector('[data-monitoring-value="requests"]').textContent, String(document.acquisition.requests));
    });
    const members = m.inspector.querySelectorAll('[data-capture-id]');
    item('P110', page, 'Capture detail', () => assert.equal(members.length, document.coverage.selected_records));
    for (const article of members) captureParity({title: 'P110'}, page, m, article);
    await m.back();
  }
}

test('W: the volume assessment page', async () => {
  for (const [state, windows] of [['volume-assessment-crossing', ['baseline', 'detection']], ['volume-assessment-alone', ['detection']], ['volume-assessment-lost', ['baseline', 'detection']]]) {
    const [route] = Object.keys(BODIES[state].reads), page = legacy(state), m = await open(state, `/monitoring/assessments/${route.split('/').at(-1)}`), value = name => m.text(`[data-monitoring-value="${name}"]`);
    item('P51', page, ['← Assessment history', 'Inbox'], () => { assert.deepEqual([links(m, 'history'), links(m, 'inbox')], [['/monitoring/assessments'], ['/inbox']]); shows(m, 'monitoring.assessment.back'); });
    item('P52 P82', page, '<h1>Quantitative X assessment</h1>', () => { shows(m, 'monitoring.assessment.volumeTitle'); assert.equal(m.document.title, `${page.title} · Social Marketing Intelligence`); });
    item('P53', page, 'Historical outcome:', () => {
      const [outcome, support] = matches(page, /Historical outcome: (\w+) · current support: (\w+)/g)[0];
      assert.deepEqual([value('outcome'), value('current_support')], [code('outcome', outcome), code('currentSupport', support)]);
    });
    const sample = matches(page, /Scoped sample: (\d+) → (\d+) distinct X posts; increase (-?\d+); ratio ([\d.]+?)\.\s/g)[0];
    if (state === 'volume-assessment-crossing') {
      item('P54', page, 'Scoped sample:', () => {
        const node = m.one('[data-monitoring-section="comparison"]'), shown = name => node.querySelector(`[data-monitoring-value="${name}"]`).textContent;
        assert.deepEqual([shown('baseline_posts'), shown('detection_posts'), shown('increase_posts'), Number(shown('ratio'))], [...sample.slice(0, 3), Number(sample[3])]);
      });
      item('P56', page, 'None for this configured sample comparison', () => shows(m, 'monitoring.volume.noLimitation'));
      item('P59', page, ['Retained alert:', 'local notification'], () => {
        const [alert, notice] = [page.html.match(/href="(\/monitoring\/alerts\/[^"]+)"/)[1], page.text.match(/local notification (\S+)/)[1]];
        assert.deepEqual([links(m, 'investigate'), value('alert_id'), value('notification_id')], [[alert], alert.split('/').at(-1), notice]);
        shows(m, 'monitoring.alert.investigateLink');
      });
    } else {
      assert.equal(sample, undefined);
      item('P55', page, 'No current quantitative claim.', () => { shows(m, 'monitoring.volume.noClaim'); assert.equal(m.all('[data-monitoring-section="comparison"]').length, 0); });
      item('P56', page, 'Limitations: ', () => {
        const codes = page.text.match(/Limitations: ([\w, ]+?) \{/)[1].trim().split(', ');
        assert.deepEqual(m.all('[data-monitoring-limitations] li').map(node => node.textContent), codes.map(name => code('limitation', name)));
      });
    }
    item('P57', page, 'distinct_native_post_volume', () => {
      const document = page.documents.find(entry => Object.hasOwn(entry, 'significance')), node = m.one('[data-monitoring-section="method"]');
      const shown = name => node.querySelector(`[data-monitoring-value="${name}"]`).textContent;
      assert.deepEqual([shown('name'), shown('version'), shown('significance')], [code('methodName', document.name), code('methodVersion', document.version), code('significance', document.significance)]);
      for (const [name, number] of Object.entries(document.configuration)) assert.equal(shown(name), String(number), name);
    });
    item('P58', page, 'Recorded by', () => {
      const [actor, kind, time] = matches(page, /Recorded by (\S+) \((\w+)\) at (\S+)\. /g)[0];
      assert.deepEqual([value('recorded_by'), value('actor_kind')], [actor, code('actorKind', kind)]);
      assert.equal(m.root.querySelectorAll('[data-monitoring-value="recorded_at"]').filter(node => m.shown(node)).at(-1).textContent, at(time));
    });
    item('P60 P114', page, 'Detection window', () => { shows(m, 'monitoring.volume.detectionWindow'); shows(m, 'monitoring.volume.baselineWindow'); });
    if (state === 'volume-assessment-alone') item('P61', page, 'Baseline missing.', () => shows(m, 'monitoring.volume.baselineMissing'));
    await windowParity(page, m, windows);
  }
  const lost = legacy('volume-assessment-lost');
  item('P111', lost, 'Evidence unavailable: source_withdrawn', () => assert.equal(covered.has('P35'), true));
});

test('C: the controversy assessment page', async () => {
  for (const state of ['controversy-assessment-alert', 'controversy-assessment-quiet', 'controversy-assessment-lost', 'controversy-assessment-blocked']) {
    const [route] = Object.keys(BODIES[state].reads), page = legacy(state), m = await open(state, `/monitoring/semantic-assessments/${route.split('/').at(-1)}`), value = name => m.text(`[data-monitoring-value="${name}"]`);
    item('P51', page, ['← Semantic assessment history', 'Inbox'], () => assert.deepEqual([links(m, 'history'), links(m, 'inbox')], [['/monitoring/semantic-assessments'], ['/inbox']]));
    item('P69 P82', page, ['<h1>Semantic X assessment</h1>', 'Provisional automated interpretation.'], () => {
      shows(m, 'monitoring.assessment.controversyTitle');
      shows(m, 'monitoring.controversy.provisionalNote');
      assert.equal(m.document.title, `${page.title} · Social Marketing Intelligence`);
    });
    const [status, outcome, support, usable, reason] = matches(page, /Status: (\w+) · historical outcome: (\w+) · current support: (\w+) · usable finding: (\w+) · reason: (\w+)/g)[0];
    item('P70 P113', page, 'usable finding:', () => assert.deepEqual(['status', 'outcome', 'current_support', 'usable', 'reason'].map(value),
      [code('status', status), code('outcome', outcome), code('currentSupport', support), YES[usable], reason === 'None' ? EN.t('monitoring.value.none') : code('storedReason', reason)]));
    item('P71', page, '"change_status": "not_assessed"', () => { shows(m, 'monitoring.controversy.noBaseline'); assert.equal(value('change_status'), code('changeStatus', 'not_assessed')); });
    const judgments = m.all('[data-judgment]'), old = [...page.html.matchAll(/Provisional position: (\w+) · <a href="([^"]+)">Exact source capture (\d+)<\/a><\/p>(?:<blockquote>(.*?)<\/blockquote><p>Exact source span \[(\d+), (\d+)\))?/g)].map(match => match.slice(1));
    if (usable === 'True') {
      item('P72 P73', page, ['Provisional position:', state.endsWith('alert') ? 'source claim remains unverified.' : 'Exact source capture'], () => {
        assert.ok(old.length >= 2);
        assert.deepEqual(judgments.map(node => [node.querySelector('[data-monitoring-value="position"]').textContent, node.querySelector('[data-monitoring-link="judgment-capture"]').getAttribute('href'),
          node.querySelector('[data-judgment-excerpt]').textContent]), old.map(([position, href, , excerpt]) => [code('position', position), href, excerpt === undefined ? EN.t('monitoring.value.none') : unescape(excerpt)]));
        const [, , , , from, to] = old[0];
        assert.equal(judgments[0].querySelector('[data-judgment-span]').textContent, EN.t('monitoring.controversy.span', {start: from, end: to}));
      });
    } else item('P74', page, 'Derived finding unavailable.', () => { shows(m, 'monitoring.controversy.findingUnavailable'); assert.equal(m.all('[data-judgment-excerpt]').length, 0); });
    item('P75', page, 'Limitations: ', () => {
      const codes = page.text.match(/Limitations: ([\w, ]+?) Pinned/)[1].trim().split(', ');
      assert.ok(codes.length >= 8);
      assert.deepEqual(m.all('[data-monitoring-limitations] li').map(node => node.textContent), codes.map(name => code('limitation', name)));
    });
    item('P76', page, 'Pinned method and model', () => {
      const document = page.documents.find(entry => Object.hasOwn(entry, 'method')), text = m.one('[data-monitoring-section="model"]');
      const shown = name => text.querySelector(`[data-monitoring-value="${name}"]`).textContent;
      assert.deepEqual([shown('model'), shown('model_version'), shown('max_input_tokens')], [document.configuration.model, document.configuration.model_version, String(document.configuration.max_input_tokens)]);
      assert.equal(m.one('[data-monitoring-section="method"]').querySelector('[data-monitoring-value="version"]').textContent, code('methodVersion', document.method.version));
    });
    item('P58 P77', page, ['Requested by', '(automation)'], () => {
      const [actor, kind, , generated] = matches(page, /Requested by (\S+) \((\w+)\) at (\S+)\. Generated by (\S+) \(automation\)/g)[0];
      assert.deepEqual([value('recorded_by'), m.all('[data-monitoring-value="actor_kind"]').map(node => node.textContent), value('generated_by')], [actor, [code('actorKind', 'automation'), code('actorKind', kind)], generated]);
    });
    item('P78', page, ['Full prepared model-input capture IDs:', 'exact input digest:'], () => {
      const [ids, digest] = page.text.match(/capture IDs: (.*?); exact input digest: (\w+)/).slice(1);
      assert.deepEqual([m.all('[data-monitoring-inputs] li').map(node => node.textContent), value('input_digest')], [ids.split(', '), digest]);
    });
    if (state !== 'controversy-assessment-blocked') {
      item('P79', page, 'Attributable model cost', () => {
        assert.deepEqual(links(m, 'cost'), [page.html.match(/href="(\/costs\/[^"]+)"/)[1]]);
        const usage = page.documents.find(entry => Object.hasOwn(entry, 'input_tokens')), node = m.one('[data-monitoring-section="usage"]');
        for (const name of ['input_tokens', 'output_tokens', 'total_tokens']) assert.equal(node.querySelector(`[data-monitoring-value="${name}"]`).textContent, String(usage[name]), name);
      });
    } else assert.deepEqual(links(m, 'cost'), []);
    if (page.text.includes('Retained semantic alert')) {
      item('P80', page, 'local notification', () => assert.deepEqual([links(m, 'investigate'), value('notification_id')],
        [[page.html.match(/href="(\/monitoring\/semantic-alerts\/[^"]+)"/)[1]], page.text.match(/local notification (\S+)/)[1]]));
    }
    item('P81', page, 'Original collection window and current support', () => shows(m, 'monitoring.assessment.window'));
    await windowParity(page, m, ['window']);
  }
});

test('page 8: the topics page after a refused save', async () => {
  const page = legacy('topics-refused'), sent = BODIES['topics-refused'].command.payload, m = await open('topics-refused', '/monitoring/topics');
  m.type('[name="topic_key"]', 'toner');
  for (const name of SETTINGS) m.type(`[name="${name}"]`, String(sent[name]));
  await m.click('[data-action="save"]');
  item('P10 P85 P96', page, ['Action needs attention', 'invalid_monitoring_topic_query', 'value="toner"', 'value="kept-request"', 'Open campaign workspace'], () => {
    assert.deepEqual([m.commands[0].path, m.commands[0].body.payload], ['/monitoring/topics/toner/revisions', sent]);
    shows(m, 'monitoring.result.refused', {reason: code('reason', 'invalid_monitoring_topic_query')});
    assert.equal(m.one('[name="topic_key"]').value, 'toner');
    for (const name of SETTINGS) assert.equal(m.one(`[name="${name}"]`).value, String(sent[name]), name);
  });
  // P98: M1 sends exactly the six settings; the reason text of another body exists.
  item('P98', page, 'name="settings"', () => { assert.deepEqual(Object.keys(m.commands[0].body.payload).sort(), [...SETTINGS].sort()); assert.ok(code('reason', 'invalid_monitoring_request').length > 10); });
  // The request identity stays for an exact resend of a lost save (F4).
  const lost = await open('topics-refused', '/monitoring/topics', {command: () => LOST});
  lost.type('[name="topic_key"]', 'toner');
  await lost.click('[data-action="save"]');
  await lost.click('[data-action="resend"]');
  assert.equal(lost.commands.length, 2);
  assert.deepEqual(lost.commands[1].body, lost.commands[0].body);
});

test('page 9: the topic page after a refused save and a refused poll', async () => {
  const page = legacy('topic-refused-save'), sent = BODIES['topic-refused-save'].command.payload;
  // The page was open at version 1, as in the old form (`expected_version` 1).
  const first = readsOf('topic-active'), m = await open('topic-refused-save', TOPIC, {reads: first});
  Object.assign(m.server.routes, readsOf('topic-refused-save'));
  m.type('[name="query"]', sent.query);
  await m.click('[data-action="save"]');
  item('P10 P86 P97', page, ['monitoring_topic_version_conflict', 'cushion two', 'value="kept-request"', 'name="expected_version" value="1"'], () => {
    assert.deepEqual([m.commands[0].body.expected_head, m.commands[0].body.payload], [1, sent]);
    shows(m, 'monitoring.result.refused', {reason: code('reason', 'monitoring_topic_version_conflict')});
    assert.equal(m.one('[name="query"]').value, 'cushion two');
    shows(m, 'monitoring.command.loadCurrent');
    shows(m, 'monitoring.command.keepMine');
  });
  await m.click('[data-action="loadCurrent"]');
  assert.equal(m.one('[name="query"]').value, 'cushion');
  assert.equal(m.screen.state.topics.cushion.base_version, 2);
  const poll = legacy('topic-refused-poll'), again = await open('topic-refused-poll', TOPIC), end = BODIES['topic-refused-poll'].command.payload.window_end;
  again.type('[name="window_end"]', end);
  await again.click('[data-action="collect"]');
  item('P16', poll, ['invalid_recent_x_window', `value="${end}"`], () => {
    assert.deepEqual(again.commands[0].body.payload, {window_end: end});
    shows(again, 'monitoring.result.refused', {reason: code('reason', 'invalid_recent_x_window')});
    assert.equal(again.one('[name="window_end"]').value, end);
  });
});

test('E83: the nine tests cover each item P01-P114', () => {
  const all = Array.from({length: 114}, (_, index) => `P${String(index + 1).padStart(2, '0')}`);
  assert.deepEqual(all.filter(id => !covered.has(id)), []);
  assert.deepEqual([...covered].filter(id => !all.includes(id)), []);
});
