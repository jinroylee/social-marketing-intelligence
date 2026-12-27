/** The M1 screen (S20 AC10-AC14, AC16): the real client modules over the stub server of `monitoring-harness.mjs`, which answers with
 * recorded real bodies. The element stub is not a browser: these tests prove the requests, the element contract and the focus calls. */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';

import {catalogs} from '../../src/smi_review/static/client/catalogs.mjs';
import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import {readAddress, readMonitoringSelection} from '../../src/smi_review/static/client/monitoring.mjs';
import {health} from './discovery-values.mjs';
import {event} from './graph-dom.mjs';
import {HISTORY} from './monitoring-history-values.mjs';
import {IDS, LOST, copy, failure, readOf, recorded, setup} from './monitoring-harness.mjs';

const EN = createI18n(undefined, 'en'), KO = createI18n(undefined, 'ko');
const TOPIC = '/monitoring/topics/cushion';
const WINDOW = `/monitoring/windows/${IDS.window}`;
const mounted = async options => { const m = setup(options); await m.settle(); return m; };
const count = (m, call) => m.calls.filter(item => item === call).length;
const result = (name, change) => () => recorded(name, change);
const conflict = (current, expected = 1) => recorded('versionConflict', (_, envelope) => Object.assign(envelope.error, {current_head: current, expected_head: expected}));
/** Identity, not `assert.equal`: a failure would print the whole element tree. */
const focused = (m, node, message = 'focus') => assert.ok(node !== null && m.document.activeElement === node,
  `${message}: ${m.document.activeElement?.tagName} ${JSON.stringify(m.document.activeElement?.attributes)}`);
const heading = m => m.one('[data-polling-heading]');
const revised = (version, changes = {}, name = 'topic') => recorded(name, data => {
  data.version = version;
  data.current = {...data.current, version, settings: {...data.current.settings, ...changes}, request_id: `other-${version}`};
  data.revisions = [copy(data.current), ...data.revisions];
});

test('AC11: each address gives its view; a malformed key or ID gives null', () => {
  const id = IDS.volume;
  assert.deepEqual(readAddress('/monitoring/topics'), {view: 'topics'});
  assert.deepEqual(readAddress('/monitoring/topics/cushion'), {view: 'topic', topic: 'cushion'});
  assert.deepEqual(readAddress(`/monitoring/observations/${id}`), {view: 'capture', id});
  assert.deepEqual(readAddress('/monitoring/assessments'), {view: 'assessments', method: 'volume'});
  assert.deepEqual(readAddress('/monitoring/semantic-assessments'), {view: 'assessments', method: 'controversy'});
  assert.deepEqual(readAddress(`/monitoring/semantic-assessments/${id}`), {view: 'assessment', method: 'controversy', id});
  for (const bad of ['A', 'a%2Fb', 'a'.repeat(81), '%E0%A4%A']) assert.deepEqual(readAddress(`/monitoring/topics/${bad}`), {view: 'topic', topic: null}, bad);
  assert.deepEqual(readAddress(`/monitoring/topics/${'a'.repeat(80)}`), {view: 'topic', topic: 'a'.repeat(80)});
});

test('E155: a malformed address shows the not-found text and sends no request', async () => {
  for (const path of ['/monitoring/topics/A', '/monitoring/topics/a%2Fb', `/monitoring/topics/${'a'.repeat(81)}`, '/monitoring/observations/NOT-A-UUID',
    '/monitoring/assessments/x', '/monitoring/semantic-assessments/x']) {
    const m = await mounted({path});
    assert.equal(m.text('[data-monitoring-state="missing"]'), EN.t('monitoring.notFound'), path);
    assert.deepEqual(m.calls, [], path);
  }
  const unknown = await mounted({path: '/monitoring/topics/unknown'});
  assert.equal(unknown.text('[data-monitoring-state="missing"]'), EN.t('monitoring.notFound'));
  assert.equal(count(unknown, 'GET /monitoring/topics/unknown'), 1);
});

test('AC11, AC13: the topic view opens exactly one read for each of its keys', async () => {
  const m = await mounted();
  assert.deepEqual([...m.calls].sort(), ['GET /monitoring/assessments?method=controversy&topic=cushion', 'GET /monitoring/assessments?method=volume&topic=cushion',
    'GET /monitoring/topics', 'GET /monitoring/topics/cushion', 'GET /monitoring/topics/cushion/captures',
    'GET /monitoring/topics/cushion/history?metric=posts&limit=12', 'GET /monitoring/topics/cushion/windows', 'GET /runtime/health', 'GET /source-capabilities/x-recent-search']);
  const panels = m.all('[data-monitoring-panel]').map(node => node.getAttribute('data-monitoring-panel')).filter(name => !name.startsWith('status-') && !/-(denied|facts|policies)$/.test(name));
  assert.deepEqual(panels, ['header', 'message', 'settings', 'polling', 'polling-state', 'attempts', 'stream', 'last-collection', 'collect', 'volume', 'controversy', 'semantic-shift', 'windows',
    'captures', 'history-volume', 'history-controversy', 'policy', 'health', 'capability', 'revisions']);
  assert.equal(m.visible().includes(EN.t('monitoring.value.unreadable')), false);
  assert.equal(m.visible().includes(EN.t('monitoring.view.loading')), false);
});

for (const key of ['constructor', '__proto__']) {
  test(`S20-R2-C1: the topic view mounts and loads for the key ${key}`, async () => {
    const path = `/monitoring/topics/${key}`;
    const m = await mounted({path, server: {[path]: recorded('topic', data => { data.topic_key = key; }),
      [`${path}/windows`]: recorded('windows', data => { data.topic_key = key; }), [`${path}/captures`]: recorded('captures', data => { data.topic_key = key; }),
      [`/monitoring/assessments?method=volume&topic=${key}`]: recorded('historyVolume', data => { data.topic_key = key; }),
      [`/monitoring/assessments?method=controversy&topic=${key}`]: recorded('historyControversy', data => { data.topic_key = key; })}});
    assert.equal(count(m, `GET ${path}`), 1);
    assert.equal(m.all('[data-monitoring-state]').length, 0);
    const query = m.one('[data-monitoring-panel="settings"] [name="query"]'), save = () => m.one('[data-monitoring-panel="settings"] [data-action="save"]');
    assert.deepEqual([query.value, query.disabled], ['cushion', false]);
    assert.equal(save().getAttribute('aria-disabled'), 'true');
    m.type('[data-monitoring-panel="settings"] [name="query"]', 'changed');
    assert.equal(save().getAttribute('aria-disabled'), null);
    await m.click('[data-monitoring-panel="settings"] [data-action="save"]');
    assert.deepEqual(m.commands.map(({path: route, body}) => [route, body.expected_head, body.payload.query]), [[`${path}/revisions`, recorded('topic').data.version, 'changed']]);
    assert.notEqual(m.text('[data-monitoring-panel="settings"] [data-monitoring-result]'), null);
  });
}

test('AC10, AC16: each view shows no failure text in EN and KO, and each text of an element comes from the catalog of its language', async () => {
  for (const [path, locale] of ['/monitoring/topics', `${TOPIC}?window=${IDS.window}`, `${TOPIC}?assessment=controversy:${IDS.controversy}`, `/monitoring/assessments/${IDS.volume}`,
    `/monitoring/observations/${IDS.capture}`, '/monitoring/semantic-assessments', '/monitoring/assessments'].flatMap(item => [[item, 'en'], [item, 'ko']])) {
    const m = await mounted({path, locale}), tr = locale === 'en' ? EN : KO, text = `${m.visible()}\n${m.inspector.textContent}`;
    for (const key of ['monitoring.value.unreadable', 'monitoring.value.unknown', 'monitoring.view.loading', 'monitoring.view.unavailable', 'monitoring.notFound']) {
      assert.equal(text.split('\n').includes(tr.t(key)), false, `${path} ${locale} ${key}`);
    }
    assert.equal(m.all('[data-monitoring-state]').length, 0, path);
    assert.ok(m.document.title.endsWith(' · Social Marketing Intelligence') && m.document.title.length > 32, m.document.title);
    if (locale === 'ko') for (const label of ['Polling state', 'Window end', 'Save topic revision', 'Assess volume']) assert.equal(text.includes(label), false, `${path} ${label}`);
  }
});

test('AC10: a saturated window, a synthetic window and a lower-bound comparison are named in every place', async () => {
  const m = await mounted({path: `${TOPIC}?window=${IDS.window}`});
  const notes = [...m.inspector.descendants()].filter(node => node.hasAttribute('data-monitoring-note')).map(node => node.getAttribute('data-monitoring-note'));
  assert.ok(notes.includes('saturated') && notes.includes('live') && !notes.includes('synthetic'));
  const row = m.one(`[data-window-row="${IDS.offline}"]`);
  assert.equal(row.querySelectorAll('[data-monitoring-note="synthetic"]').length, 1);
  assert.equal(row.querySelectorAll('[data-monitoring-note="live"]').length, 0);
  assert.equal(m.one(`[data-window-row="${IDS.window}"]`).querySelectorAll('[data-monitoring-note="saturated"]').length, 1);
  assert.equal(m.all('[data-window-row]').length, 5);
  const alert = await mounted({path: `/monitoring/assessments/${IDS.volume}`});
  const shown = name => alert.one(`[data-monitoring-section="comparison"] [data-monitoring-value="${name}"]`).textContent;
  assert.deepEqual(['baseline_posts', 'detection_posts', 'increase_posts', 'ratio'].map(shown), ['2', 'at least 10', 'at least 8', 'at least 5']);
  assert.equal(alert.all('[data-statement-item]').length, 10);
});

test('AC10: an assessment with no baseline shows no comparison, and lost support withholds the counts and the excerpts', async () => {
  const alone = await mounted({path: `/monitoring/assessments/${IDS.alone}`});
  assert.equal(alone.all('[data-monitoring-section="comparison"]').length, 0);
  assert.equal(alone.all('[data-monitoring-note="no-claim"]').length, 1);
  assert.equal(alone.all('[data-monitoring-note="baseline-missing"]').length, 1);
  const found = await mounted({path: `/monitoring/semantic-assessments/${IDS.controversy}`});
  const judgments = found.all('[data-judgment]').length;
  assert.equal(judgments, 10);
  const lost = await mounted({path: `/monitoring/semantic-assessments/${IDS.controversy}`,
    server: {[`/monitoring/assessments/controversy/${IDS.controversy}`]: recorded('controversyLost')}});
  assert.equal(lost.all('[data-judgment-excerpt]').length, 0);
  assert.equal(lost.all('[data-monitoring-note="finding-unavailable"]').length, 1);
  assert.equal(lost.text('[data-monitoring-value="current_support"]'), EN.t('monitoring.currentSupport.unavailable'));
});

test('AC10: a withdrawn capture shows its state and no text or metric', async () => {
  const m = await mounted({path: `/monitoring/observations/${IDS.capture}`, server: {[`/monitoring/captures/${IDS.capture}`]: recorded('captureLost')}});
  assert.equal(m.text('[data-capture-state]'), EN.t('monitoring.captureState.source_withdrawn'));
  assert.equal(m.all('[data-capture-text]').length, 0);
  assert.equal(m.all('[data-monitoring-value="like_count"]').length, 0);
});

test('AC11: a control shows only with its action; without the operator role no form control is enabled', async () => {
  const m = await mounted({server: {'/monitoring/topics': recorded('topics', (data, envelope) => { data.monitoring_operator = false; envelope.allowed_actions = []; }),
    [TOPIC]: recorded('topic', (_, envelope) => { envelope.allowed_actions = []; })}});
  assert.equal(m.all('[data-monitoring-note="operator"]').length, 4);
  // The two selectors of the interval history read only (S21): each other field is disabled, and these two change no form and send no command.
  const history = ['history_metric', 'history_size'];
  assert.deepEqual([...m.all('input'), ...m.all('select')].filter(node => !node.disabled).map(node => node.getAttribute('name')), history);
  const form = JSON.stringify(m.screen.state.topics.cushion);
  m.type('[data-history-metric]', 'controversy_inputs');
  m.type('[data-history-size]', '24');
  await m.settle();
  assert.equal(count(m, 'GET /monitoring/topics/cushion/history?metric=controversy_inputs&limit=24'), 1);
  assert.deepEqual([m.commands, JSON.stringify(m.screen.state.topics.cushion)], [[], form]);
  for (const action of ['save', 'collect', 'assessVolume', 'assessControversy', 'openActivation', 'pause']) {
    const node = m.one(`[data-action="${action}"]`);
    assert.ok(node === null || node.disabled, action);
  }
  const owner = await mounted();
  assert.equal(owner.all('[data-monitoring-note="operator"]').length, 0);
  assert.equal(owner.one('[name="query"]').disabled, false);
});

test('AC11, S20-G11, S20-G14: no policy and no controversy configuration replace the form with their text', async () => {
  const none = await mounted({path: '/monitoring/topics', server: {'/monitoring/topics': recorded('topics', data => { data.policies = []; data.policy_count = 0; })}});
  assert.equal(none.text('[data-monitoring-note="no-policy"]'), EN.t('monitoring.form.noPolicy'));
  assert.equal(none.all('[data-monitoring-form="settings"]').length, 0);
  for (const change of [data => { data.methods.controversy.threshold = null; }, data => { data.methods.controversy.model_ready = false; }]) {
    const m = await mounted({server: {[TOPIC]: recorded('topic', (data, envelope) => { change(data); envelope.allowed_actions = envelope.allowed_actions.filter(item => item !== 'assess_controversy'); })}});
    assert.equal(m.text('[data-monitoring-panel="controversy"] [data-monitoring-note="configuration"]'), EN.t('monitoring.controversy.configurationRequired'));
    assert.equal(m.all('[data-monitoring-form="controversy"]').length, 0);
    assert.equal(m.all('[data-monitoring-form="volume"]').length, 1);
  }
});

test('AC11: the polling states show their steps, the stalled reason and the attempt', async () => {
  const blocked = await mounted({server: {[TOPIC]: recorded('topicActive')}});
  assert.equal(blocked.text('[data-monitoring-note="steps"]'), EN.t('monitoring.polling.blockedSteps'));
  const panel = blocked.panel('polling-state');
  assert.equal(panel.querySelector('[data-monitoring-value="state"]').textContent, EN.t('monitoring.attemptState.uncertain'));
  assert.match(panel.querySelector('[data-monitoring-link="cost"]').getAttribute('href'), /^\/costs\/[0-9a-f-]{36}$/);
  const again = await mounted({server: {[TOPIC]: recorded('topicActive', data => { data.polling_state = 'reactivation_required'; })}});
  assert.equal(again.text('[data-monitoring-note="steps"]'), EN.t('monitoring.polling.reactivationSteps'));
  const codes = ['invalid_recent_x_window', 'recent_x_window_limit', 'recent_x_observation_limit', 'live_x_literal_query_required', 'live_x_recent_time_limit',
    'live_x_request_byte_limit', 'monitoring_poll_occurrence_limit'];
  for (const code of codes) {
    const m = await mounted({server: {[TOPIC]: recorded('topicActive', data => { data.polling_state = 'stalled'; data.stalled_reason = code; })}});
    assert.equal(m.text('[data-stalled-reason]'), catalogs.en[`monitoring.stalled.${code}`]);
  }
});

test('AC11: a detection window pre-selects its available baseline; the marketer can remove it', async () => {
  const m = await mounted({command: result('assessedVolume')}), rows = recorded('windows').data.windows;
  const periodic = rows.find(row => row.baseline_state === 'available');
  m.type('[name="detection_choice"]', periodic.window_id);
  assert.equal(m.one('[name="detection_window_id"]').value, periodic.window_id);
  assert.equal(m.one('[name="baseline_window_id"]').value, periodic.baseline_window_id);
  m.type('[name="detection_choice"]', IDS.window);
  assert.equal(m.one('[name="baseline_window_id"]').value, '');
  assert.equal(m.one(`[data-window-row="${rows.find(row => row.baseline_state === 'unavailable').window_id}"]`).querySelectorAll('[data-monitoring-note="baseline-unavailable"]').length, 1);
  m.type('[name="detection_choice"]', periodic.window_id);
  m.type('[name="baseline_window_id"]', '');
  await m.click('[data-action="assessVolume"]');
  assert.deepEqual(m.commands.map(({path, body}) => [path, body.payload, Object.hasOwn(body, 'expected_head')]),
    [['/monitoring/assessments/volume', {detection_window_id: periodic.window_id, baseline_window_id: null}, false]]);
  assert.equal(m.live().children.length, 1);
  assert.equal(m.live().textContent, EN.t('monitoring.result.assessed', {outcome: EN.t('monitoring.outcome.significant_change')}));
  assert.equal(m.one('[data-monitoring-link="open-assessment"]').getAttribute('href'), `/monitoring/assessments/${recorded('assessedVolume').data.assessment_id}`);
});

test('AC14: a save sends the six settings and the stored version, shows one result and reads the topic one time', async () => {
  const m = await mounted({command: result('configured', data => { data.topic_key = 'cushion'; data.version = 2; })});
  const before = count(m, `GET ${TOPIC}`);
  m.type('[name="query"]', 'cushion pact');
  m.server.routes[TOPIC] = revised(2, {query: 'cushion pact'});
  await m.click('[data-action="save"]');
  assert.equal(m.commands.length, 1);
  assert.deepEqual(m.commands[0], {path: `${TOPIC}/revisions`, body: {request_id: m.commands[0].body.request_id, expected_head: 1, payload: {query: 'cushion pact',
    cadence_minutes: 60, window_minutes: 120, max_records: 10, retention_hours: 24, source_policy_id: 'offline-x'}}});
  assert.match(m.commands[0].body.request_id, /^[0-9a-f-]{36}$/);
  assert.equal(count(m, `GET ${TOPIC}`), before + 1);
  assert.equal(m.text('[data-monitoring-result="accepted"]'), EN.t('monitoring.result.configured', {version: 2}));
  assert.equal(m.live().textContent, EN.t('monitoring.result.configured', {version: 2}));
  assert.equal(m.one('[name="query"]').value, 'cushion pact');
});

test('E84: one timer shows what a second writer changed, with one read for each key and no page load', async () => {
  const m = await mounted({path: `${TOPIC}?window=${IDS.window}`}), before = m.calls.length, open = new Set(m.calls);
  m.server.routes[TOPIC] = recorded('topicActive', data => { data.version = 2; data.current.version = 2; data.polling_state = 'paused'; });
  m.server.routes[WINDOW] = recorded('windowLost');
  m.server.routes[`${TOPIC}/windows`] = recorded('windows', data => { data.windows = data.windows.slice(0, 2); data.window_count = 6; });
  m.server.routes['/monitoring/assessments?method=volume&topic=cushion'] = recorded('historyVolume', data => { data.assessments = data.assessments.slice(0, 1); data.assessment_count = 1; });
  await m.revalidate();
  const second = m.calls.slice(before);
  assert.equal(second.length, open.size);
  assert.deepEqual(new Set(second), open);
  assert.equal(m.text('[data-monitoring-panel="last-collection"] [data-monitoring-value="version"]'), '2');
  assert.equal(m.all('[data-window-row]').length, 2);
  assert.equal(m.text('[data-window-count]'), EN.t('monitoring.windows.count', {count: 6}));
  assert.equal(m.all('[data-monitoring-panel="history-volume"] [data-assessment-row]').length, 1);
  assert.equal(m.inspector.querySelectorAll('[data-capture-text]').length, 9);
  m.events.dispatchEvent(new Event('focus'));
  await m.settle();
  assert.equal(m.calls.length, before + 2 * open.size);
});

test('E85: a governed view ends at the deadline of its own response; an error keeps it until then; a withheld envelope clears it', async () => {
  const views = [[TOPIC, `${TOPIC}/captures`, '[data-capture-text]', m => m.root], [`/monitoring/observations/${IDS.capture}`, `/monitoring/captures/${IDS.capture}`, '[data-capture-text]', m => m.root],
    [`/monitoring/assessments/${IDS.volume}`, `/monitoring/assessments/volume/${IDS.volume}`, '[data-monitoring-section="comparison"]', m => m.root],
    [`/monitoring/topics?window=${IDS.window}`, WINDOW, '[data-capture-text]', m => m.inspector]];
  for (const [path, route, selector, where] of views) {
    const m = await mounted({path}), shown = () => where(m).querySelectorAll(selector).length;
    assert.ok(shown() > 0, path);
    const good = m.server.routes[route];
    m.server.routes[route] = failure();
    await m.revalidate();
    assert.ok(shown() > 0, `${path}: an error keeps the view inside its lease`);
    await m.time.tick(15_001);
    await m.settle();
    assert.equal(shown(), 0, `${path}: the lease ended`);
    m.server.routes[route] = good;
    await m.revalidate();
    assert.ok(shown() > 0, `${path}: a new read shows it again`);
    m.server.routes[route] = {...copy(good), content_state: 'withheld', display_valid_until: null, frontier: null, data: {}};
    await m.revalidate();
    assert.equal(shown(), 0, `${path}: withheld`);
  }
});

test('E86: a late answer of a closed or replaced key changes nothing', async () => {
  const next = `${WINDOW}?cursor=${encodeURIComponent('cursor-2')}`, routes = {[WINDOW]: recorded('window', data => { data.next_cursor = 'cursor-2'; }),
    [next]: recorded('window', data => { data.members = data.members.slice(0, 1); data.next_cursor = null; })};
  const m = await mounted({path: `${TOPIC}?window=${IDS.window}`, server: routes}), members = () => m.inspector.querySelectorAll('[data-capture-id]').length;
  assert.equal(members(), 10);
  let late = m.hold(WINDOW);
  await m.time.tick(15_000);
  m.press(m.inspector.querySelector('[data-action="next-members"]'));
  await m.settle();
  assert.equal(members(), 1);
  late.resolve();
  await m.settle();
  assert.equal(members(), 1);
  m.press(m.inspector.querySelector('[data-action="first-members"]'));
  await m.settle();
  assert.equal(members(), 10);
  late = m.hold(WINDOW);
  await m.time.tick(15_000);
  m.press(m.one(`[data-window-row="${IDS.offline}"] [data-action="select-window"]`));
  await m.settle();
  const shown = m.inspector.textContent;
  assert.ok(shown.includes(IDS.offline) && !shown.includes(IDS.window));
  late.resolve();
  await m.settle();
  assert.equal(m.inspector.textContent, shown);
  late = m.hold(`/monitoring/windows/${IDS.offline}`);
  await m.time.tick(15_000);
  await m.back();
  const text = m.inspector.textContent;
  late.resolve();
  await m.settle();
  assert.equal(m.inspector.textContent, text);
  assert.equal(text.includes(IDS.offline), false);
});

test('E88: an unknown save of topic A stays unknown while topic B is saved, and is not sent again without the resend', async () => {
  const serum = '/monitoring/topics/serum';
  const other = recorded('topic', data => { data.topic_key = 'serum'; data.current.settings.query = 'serum'; data.revisions[0].settings.query = 'serum'; });
  const m = await mounted({command: path => (path.includes('cushion') ? LOST : recorded('configured')), server: {[serum]: other}});
  m.type('[name="query"]', 'lost text');
  await m.click('[data-action="save"]');
  assert.equal(m.text('[data-command-state="uncertain"]'), EN.t('monitoring.command.uncertain'));
  assert.equal(m.live().textContent, EN.t('monitoring.result.uncertain'));
  await m.click('[data-monitoring-link="topics"]');
  await m.click('[data-topic-key="serum"] [data-monitoring-link="topic"]');
  assert.equal(m.place.pathname, serum);
  assert.equal(m.all('[data-command-state="uncertain"]').length, 0);
  m.type('[name="query"]', 'serum two');
  await m.click('[data-action="save"]');
  assert.equal(m.commands.length, 2);
  await m.back();
  await m.back();
  assert.equal(m.place.pathname, TOPIC);
  assert.equal(m.one('[name="query"]').value, 'lost text');
  assert.equal(m.all('[data-command-state="uncertain"]').length, 1);
  assert.equal(m.commands.length, 2);
  m.server.command = result('configured', data => { data.topic_key = 'cushion'; data.version = 2; });
  await m.click('[data-action="resend"]');
  assert.equal(m.commands.length, 3);
  assert.deepEqual(m.commands[2].body, m.commands[0].body);
});

test('E89, E154: a newer version closes the confirmation, says so, sends nothing and moves the focus', async () => {
  const m = await mounted();
  await m.click('[data-action="openActivation"]');
  assert.equal(m.all('[data-activation-confirmation]').length, 1);
  m.one('[data-action="confirmActivation"]').focus();
  m.server.routes[TOPIC] = revised(2);
  await m.revalidate();
  assert.equal(m.all('[data-activation-confirmation]').length, 0);
  assert.equal(m.text('[data-monitoring-panel="polling"] [data-monitoring-notice]'), EN.t('monitoring.activation.versionChanged'));
  assert.equal(m.commands.length, 0);
  focused(m, m.one('[data-action="openActivation"]'));
  // The read also removed the opening control: the focus goes to the heading.
  await m.click('[data-action="openActivation"]');
  m.server.routes[TOPIC] = {...revised(3), allowed_actions: ['configure_topic']};
  await m.revalidate();
  assert.equal(m.all('[data-activation-confirmation]').length, 0);
  focused(m, heading(m));
});

test('E90: the second of two tabs gets the conflict, keeps its text and saves version 3 with keep mine', async () => {
  const m = await mounted({command: () => conflict(2)});
  m.type('[name="query"]', 'second tab');
  await m.click('[data-action="save"]');
  assert.equal(m.commands[0].body.expected_head, 1);
  assert.equal(m.one('[name="query"]').value, 'second tab');
  assert.equal(m.text('[data-monitoring-result="conflict"]'), EN.t('monitoring.result.refused', {reason: EN.t('monitoring.reason.monitoring_topic_version_conflict')}));
  assert.ok(m.one('[data-action="keepMine"]') && m.one('[data-action="loadCurrent"]'));
  m.server.routes[TOPIC] = revised(2, {query: 'first tab'});
  m.server.command = result('configured', data => { data.topic_key = 'cushion'; data.version = 3; });
  await m.click('[data-action="keepMine"]');
  assert.equal(m.commands.length, 2);
  assert.deepEqual([m.commands[1].body.expected_head, m.commands[1].body.payload.query], [2, 'second tab']);
  assert.notEqual(m.commands[1].body.request_id, m.commands[0].body.request_id);
});

test('E107, E108: a revocation removes every governed value, and no language switch, page or late answer brings one back', async () => {
  const words = ['cushion sample', 'cushion offline', 'cushion post', 'at least 10'];
  const cases = [[`${TOPIC}?window=${IDS.window}`, {[WINDOW]: 'windowLost', [`${TOPIC}/captures`]: null}], [`/monitoring/assessments/${IDS.volume}`, {[`/monitoring/assessments/volume/${IDS.volume}`]: 'volumeLost'}],
    [`/monitoring/semantic-assessments/${IDS.controversy}`, {[`/monitoring/assessments/controversy/${IDS.controversy}`]: 'controversyLost'}]];
  const strip = envelope => { for (const list of [envelope.data.members, envelope.data.captures]) for (const item of list ?? []) { item.state = 'permission_denied'; item.body = null; } return envelope; };
  for (const [path, changes] of cases) {
    const m = await mounted({path}), text = () => m.document.elements().map(node => `${node.ownText} ${Object.values(node.attributes).join(' ')} ${node.value}`).join('\n').replaceAll('Topic cushion', '');
    const governed = [...m.root.descendants(), ...m.inspector.descendants()].filter(node => ['data-capture-text', 'data-judgment-excerpt'].some(name => node.hasAttribute(name))).map(node => node.textContent).filter(value => value !== EN.t('monitoring.value.none'));
    assert.ok(governed.length > 0 || text().includes('at least 10'), path);
    const late = path.startsWith(TOPIC) ? m.hold(WINDOW) : null;
    if (late) await m.time.tick(15_000);
    for (const [route, name] of Object.entries(changes)) m.server.routes[route] = strip(name ? recorded(name) : recorded('captures'));
    if (path.startsWith(TOPIC)) m.server.routes[`${TOPIC}/history?metric=posts&limit=12`] = copy(HISTORY.revoked);
    await m.revalidate();
    const clean = when => { const now = text(); for (const value of [...governed, ...words.slice(3)]) assert.equal(now.includes(value), false, `${path} ${when}: ${value}`); };
    clean('after the timer');
    m.translator.set('ko');
    clean('after the language switch');
    m.translator.set('en');
    late?.resolve();
    await m.settle();
    clean('after the late answer');
    m.events.dispatchEvent(new Event('pageshow'));
    await m.settle();
    clean('after pageshow');
    assert.ok(text().includes(path.includes('window=') ? IDS.window : path.split('/').at(-1)), 'the ID stays');
  }
});

test('E109: Escape closes the open confirmation from each focus and returns to the opening control; without one it does nothing', async () => {
  const places = [['[data-action="confirmActivation"]'], ['[data-action="cancelActivation"]'], ['[data-action="openActivation"]'], ['[name="query"]'],
    [`[data-window-row="${IDS.window}"] [data-action="select-window"]`], ['h3', 'inspector']];
  for (const [selector, where] of places) {
    const m = await mounted({path: `${TOPIC}?window=${IDS.window}`}), node = () => (where ? m.inspector.querySelector(selector) : m.one(selector));
    await m.click('[data-action="openActivation"]');
    focused(m, m.one('[data-activation-confirmation] h3'));
    node().focus();
    m.key('Escape', {isComposing: true});
    assert.equal(m.all('[data-activation-confirmation]').length, 1, 'an IME composition keeps it');
    m.key('Escape');
    assert.equal(m.all('[data-activation-confirmation]').length, 0, selector);
    focused(m, m.one('[data-action="openActivation"]'), selector);
    const query = m.one('[name="query"]'), html = m.visible();
    query.focus();
    m.key('Escape');
    focused(m, query);
    assert.equal(m.visible(), html);
    assert.equal(m.commands.length, 0);
  }
});

test('E110: Enter in a field or a select starts no command and loads no page', async () => {
  const fields = {'/monitoring/topics': ['topic_key', 'query', 'cadence_minutes', 'window_minutes', 'max_records', 'retention_hours'],
    [TOPIC]: ['window_end', 'baseline_window_id', 'detection_window_id', 'window_id'], '/monitoring/assessments': ['topic_filter']};
  for (const [path, names] of Object.entries(fields)) {
    const m = await mounted({path}), calls = m.calls.length;
    assert.equal(m.document.elements().filter(node => node.tagName === 'FORM').length, 0);
    for (const name of names) {
      const node = m.one(`[name="${name}"]`);
      assert.ok(node, name);
      node.focus();
      node.dispatchEvent(event('keydown', {key: 'Enter'}));
      m.key('Enter');
    }
    await m.settle();
    assert.deepEqual([m.commands.length, m.calls.length, m.place.pathname], [0, calls, path]);
  }
  // Each button is a plain button, so a browser submits nothing.
  const m = await mounted();
  for (const node of m.document.elements().filter(item => item.tagName === 'BUTTON')) assert.equal(node.getAttribute('type'), 'button');
});

test('E111: markup in stored text stays text', async () => {
  const bad = '<img src=x onerror=1>';
  const m = await mounted({path: `${TOPIC}?window=${IDS.window}`, server: {
    [TOPIC]: recorded('topic', data => { data.current.settings.query = bad; data.current.settings.source_policy_id = bad; data.current.recorded_by = bad; data.revisions[0] = copy(data.current); data.policy.context_id = bad; }),
    [WINDOW]: recorded('window', data => { data.members[0].body.text = bad; data.collected_by = bad; }),
    '/monitoring/topics': recorded('topics', data => { data.policies[0].context_id = bad; })}});
  assert.equal(m.document.elements().filter(node => ['IMG', 'SCRIPT', 'IFRAME', 'STYLE'].includes(node.tagName)).length, 0);
  assert.equal(m.inspector.querySelector('[data-capture-text]').textContent, bad);
  assert.equal(m.one('[name="query"]').value, bad);
  assert.equal(m.text('[data-monitoring-panel="revisions"] [data-monitoring-value="recorded_by"]'), bad);
  for (const name of ['monitoring', 'monitoring-form', 'monitoring-display']) {
    const source = readFileSync(new URL(`../../src/smi_review/static/client/${name}.mjs`, import.meta.url), 'utf8');
    assert.equal(/innerHTML|outerHTML|insertAdjacentHTML|document\.write|localStorage|sessionStorage|setInterval|setTimeout/.test(source), false, name);
  }
});

test('E112: each selection pushes one entry, the inspector follows the URL, and Back and Forward push nothing', async () => {
  const m = await mounted(), entries = m.place.history.entries, title = () => m.inspector.querySelector('[data-monitoring-title]')?.getAttribute('data-monitoring-title') ?? null;
  await m.click(`[data-window-row="${IDS.offline}"] [data-action="select-window"]`);
  assert.deepEqual([entries.length, title(), m.place.search], [2, 'window', `?window=${IDS.offline}`]);
  await m.click('[data-monitoring-panel="history-volume"] [data-action="select-assessment"]');
  assert.deepEqual([entries.length, title()], [3, 'assessment']);
  const assessment = m.place.search;
  assert.match(assessment, /^\?assessment=volume%3A[0-9a-f-]{36}$/);
  await m.click('[data-monitoring-panel="history-volume"] [data-action="select-window"]');
  assert.deepEqual([entries.length, title()], [4, 'window']);
  await m.back();
  assert.deepEqual([entries.length, title(), m.place.search], [3, 'assessment', assessment]);
  await m.back();
  assert.deepEqual([entries.length, title(), m.place.search], [2, 'window', `?window=${IDS.offline}`]);
  await m.back();
  assert.deepEqual([entries.length, title(), m.place.search], [1, null, '']);
  // Forward: the browser changes the address and sends popstate.
  m.place.history.pushState(null, '', `${TOPIC}?window=${IDS.offline}`);
  m.events.dispatchEvent(new Event('popstate'));
  await m.settle();
  assert.deepEqual([entries.length, title()], [2, 'window']);
});

test('E113: an invalid or repeated key selects nothing and sends no request; assessment and the workspace keys come first', async () => {
  for (const query of ['?window=abc', `?window=${IDS.window}&window=${IDS.window}`, `?assessment=other:${IDS.volume}`, `?assessment=volume:${IDS.volume}:x`,
    `?assessment=volume:abc&window=${IDS.window}`]) {
    assert.equal(readMonitoringSelection(query), null, query);
    const m = await mounted({path: TOPIC + query});
    assert.equal(m.calls.length, 9, query);
    assert.equal(m.inspector.children.length, 0, query);
  }
  assert.deepEqual(readMonitoringSelection(`?assessment=volume:${IDS.volume}&window=${IDS.window}`), {kind: 'assessment', method: 'volume', id: IDS.volume});
  const task = '11111111-1111-4111-8111-111111111111', m = await mounted({path: `${TOPIC}?lineage=${task}&window=${IDS.window}`});
  assert.equal(count(m, `GET ${WINDOW}`), 0);
  assert.equal(m.calls.filter(call => call.startsWith(`GET /tasks/${task}/lineage`)).length, 1);
});

test('E114: the two inspector links open in the shell and have the new text', async () => {
  const link = async (path, name) => { const m = await mounted({path}); const node = m.inspector.querySelector(`[data-monitoring-link="${name}"]`); return node && [node.getAttribute('href'), node.textContent]; };
  assert.deepEqual(await link(`${TOPIC}?window=${IDS.window}`, 'promote'), [`/monitoring/windows/${IDS.window}`, EN.t('monitoring.window.promoteLink')]);
  assert.deepEqual(await link(`${TOPIC}?assessment=volume:${IDS.volume}`, 'investigate'),
    [`/monitoring/alerts/${recorded('volume').data.alert_id}`, EN.t('monitoring.alert.investigateLink')]);
  assert.deepEqual(await link(`${TOPIC}?assessment=controversy:${IDS.controversy}`, 'investigate'),
    [`/monitoring/semantic-alerts/${recorded('controversy').data.alert_id}`, EN.t('monitoring.alert.investigateLink')]);
  assert.equal(await link(`${TOPIC}?assessment=volume:${IDS.alone}`, 'investigate'), null);
  assert.equal(EN.t('monitoring.window.promoteLink'), 'Select captures for promotion');
  assert.equal(EN.t('monitoring.alert.investigateLink'), 'Investigate with existing knowledge');
  // A Ctrl-click keeps the browser default; a plain click adds one history entry, loads no page and puts the focus on the view heading.
  for (const [path, name, address, view] of [[`${TOPIC}?window=${IDS.window}`, 'promote', `/monitoring/windows/${IDS.window}`, 'promotion-window'],
    [`${TOPIC}?assessment=volume:${IDS.volume}`, 'investigate', `/monitoring/alerts/${recorded('volume').data.alert_id}`, 'investigation-alert']]) {
    const m = await mounted({path}), entries = m.place.history.entries, node = m.inspector.querySelector(`[data-monitoring-link="${name}"]`);
    const modified = event('click', {button: 0, ctrlKey: true}), plain = event('click', {button: 0});
    node.dispatchEvent(modified);
    await m.settle();
    assert.deepEqual([entries.length, modified.defaultPrevented, m.place.pathname], [1, false, '/monitoring/topics/cushion']);
    node.dispatchEvent(plain);
    await m.settle();
    assert.deepEqual([entries.length, plain.defaultPrevented, m.place.pathname, m.place.search], [2, true, address, '']);
    assert.ok(m.one(`[data-monitoring-panel="${view}"]`), 'the view shows in the same document: no page load');
    focused(m, m.one('[data-view-heading]'), 'the view heading');
  }
});

test('E130: a pause of an activation that another tab replaced names the paused version one time; the next read shows the new one', async () => {
  const active = version => recorded('topicActive', data => { data.polling_state = 'active'; data.activations[0].topic_version = version;
    if (version === 2) data.activations = [{...copy(data.activations[0]), activation_id: '22222222-2222-4222-8222-222222222222'}, {...data.activations[0], topic_version: 1, enabled: false}]; });
  const m = await mounted({server: {[TOPIC]: active(1)}, command: result('pausedAgain')});
  m.server.routes[TOPIC] = active(2);
  await m.click('[data-action="pause"]');
  const text = EN.t('monitoring.pause.alreadyPaused', {version: '1', time: '2026-10-28 10:01:00 (UTC)'});
  assert.equal(m.live().textContent, text);
  assert.equal(m.live().children.length, 1);
  assert.equal(m.text('[data-monitoring-result="duplicate"]'), text);
  assert.equal(m.text('[data-monitoring-value="polling_state"]'), EN.t('monitoring.pollingState.active'));
  assert.equal(m.text('[data-activation-id="22222222-2222-4222-8222-222222222222"] [data-monitoring-value="topic_version"]'), '2');
  focused(m, heading(m));
});

test('E144, E145: an existing key keeps the draft and offers to open the topic; the key is read-only while its save is open', async () => {
  const m = await mounted({path: '/monitoring/topics', command: () => conflict(3, 0)});
  m.type('[name="topic_key"]', 'cushion');
  m.type('[name="query"]', 'my draft');
  const held = m.hold('/monitoring/topics/cushion/revisions');
  await m.click('[data-action="save"]');
  assert.equal(m.one('[name="topic_key"]').hasAttribute('readonly') || m.one('[name="topic_key"]').disabled, true);
  held.resolve();
  await m.settle();
  assert.equal(m.commands.length, 1);
  assert.equal(m.commands[0].body.expected_head, null);
  assert.equal(m.one('[name="topic_key"]').hasAttribute('readonly'), false);
  assert.deepEqual(m.all('[data-monitoring-panel="status-save"] button').map(node => node.getAttribute('data-action')), ['openExisting']);
  m.server.routes[TOPIC] = revised(3, {query: 'version three'});
  assert.equal(count(m, `GET ${TOPIC}`), 0);
  await m.click('[data-action="openExisting"]');
  assert.equal(count(m, `GET ${TOPIC}`), 2);         // the recovery read and the navigation revalidation read (S20-GF2)
  assert.equal(m.commands.length, 1);
  assert.equal(m.place.pathname, TOPIC);
  assert.equal(m.place.history.entries.length, 2);
  assert.equal(m.one('[name="query"]').value, 'version three');
  await m.back();
  assert.equal(m.place.pathname, '/monitoring/topics');
  assert.deepEqual([m.one('[name="topic_key"]').value, m.one('[name="query"]').value], ['cushion', 'my draft']);
  assert.equal(m.commands.length, 1);
});

test('S20-GF2: the opened topic shows the settings of the newer of the two reads, and no command is sent', async () => {
  const m = await mounted({path: '/monitoring/topics', command: () => conflict(3, 0)});
  m.type('[name="topic_key"]', 'cushion');
  m.type('[name="query"]', 'my draft');
  await m.click('[data-action="save"]');
  const answers = [revised(3, {query: 'version three'}), revised(4, {query: 'version four'})];
  m.server.routes[TOPIC] = () => answers.shift();
  await m.click('[data-action="openExisting"]');
  assert.equal(answers.length, 0);
  assert.deepEqual([count(m, `GET ${TOPIC}`), m.commands.length, m.place.pathname, m.one('[name="query"]').value], [2, 1, TOPIC, 'version four']);
});

test('AC14: a new topic opens its topic view with one history entry', async () => {
  const m = await mounted({path: '/monitoring/topics', server: {'/monitoring/topics/lip-tint': recorded('topicNew', data => { data.topic_key = 'lip-tint'; })},
    command: result('configured', data => { data.topic_key = 'lip-tint'; })});
  m.type('[name="topic_key"]', 'lip-tint');
  m.type('[name="query"]', 'lip tint');
  await m.click('[data-action="save"]');
  assert.equal(m.commands[0].path, '/monitoring/topics/lip-tint/revisions');
  assert.equal(m.place.pathname, '/monitoring/topics/lip-tint');
  assert.equal(m.place.history.entries.length, 2);
  await m.back();
  assert.equal(m.one('[name="topic_key"]').value, '');
});

test('R13: an accepted or duplicate new-topic save makes exactly one MR2 read of the new key', async () => {
  const LIP = '/monitoring/topics/lip-tint', stored = query => recorded('topicNew', data => {
    data.topic_key = 'lip-tint';
    data.current = {...data.current, settings: {...data.current.settings, query}};
    data.revisions = [copy(data.current)];
  });
  for (const status of ['configured', 'duplicate']) {
    const m = await mounted({path: '/monitoring/topics', server: {[LIP]: stored('lip tint')},
      command: result('configured', data => Object.assign(data, {topic_key: 'lip-tint', status, version: 1}))});
    m.type('[name="topic_key"]', 'lip-tint');
    m.type('[name="query"]', 'lip tint');
    const before = m.calls.length;
    await m.click('[data-action="save"]');
    assert.equal(count(m, `GET ${LIP}`), 1, status);
    assert.deepEqual(m.calls.slice(before).sort(), [`GET /monitoring/assessments?method=controversy&topic=lip-tint`, `GET /monitoring/assessments?method=volume&topic=lip-tint`,
      `GET ${LIP}`, `GET ${LIP}/captures`, `GET ${LIP}/history?metric=posts&limit=12`, `GET ${LIP}/windows`, 'GET /runtime/health', 'GET /source-capabilities/x-recent-search', `POST ${LIP}/revisions`], status);
    assert.equal(m.place.pathname, LIP);
    assert.equal(m.place.history.entries.length, 2);
    // The read of the receipt gave the settings, and the next revalidation is a new read.
    assert.deepEqual([m.one('[name="query"]').value, m.screen.state.topics['lip-tint'].known], ['lip tint', null]);
    m.server.routes[LIP] = stored('lip tint two');
    await m.revalidate();
    assert.equal(count(m, `GET ${LIP}`), 2, status);
    assert.equal(m.one('[name="query"]').value, 'lip tint two');
    // A save of the saved topic: one read of the receipt.
    m.type('[name="query"]', 'lip tint three');
    await m.click('[data-action="save"]');
    assert.equal(m.commands.length, 2);
    assert.equal(count(m, `GET ${LIP}`), 3, status);
  }
});

test('R13: the one read of a new key is lost: the topic view shows the failure, and Retry reads again', async () => {
  const LIP = '/monitoring/topics/lip-tint', m = await mounted({path: '/monitoring/topics', server: {[LIP]: failure()},
    command: result('configured', data => { data.topic_key = 'lip-tint'; })});
  m.type('[name="topic_key"]', 'lip-tint');
  m.type('[name="query"]', 'lip tint');
  await m.click('[data-action="save"]');
  assert.equal(count(m, `GET ${LIP}`), 1);
  assert.equal(m.text('[data-monitoring-state="unavailable"]'), EN.t('monitoring.view.unavailable'));
  m.server.routes[LIP] = recorded('topicNew', data => { data.topic_key = 'lip-tint'; });
  await m.click('[data-action="retry"]');
  assert.equal(count(m, `GET ${LIP}`), 2);
  assert.notEqual(m.panel('polling-state').children.length, 0);
});

test('E20: interval_blocked shows the state and the cost link of a blocking attempt older than the newest 100', async () => {
  const blocking = recorded('topicActive').data.attempts[0], cost = `/costs/${blocking.operation_id}`;
  assert.equal(blocking.operation_id.slice(0, 8), 'f6a2be5d');
  const later = Array.from({length: 100}, (_, index) => ({...copy(blocking), occurrence_id: `00000000-0000-4000-9000-${String(index).padStart(12, '0')}`,
    operation_id: null, state: 'discarded', window_end: new Date(Date.parse('2026-10-29T00:00:00Z') + (100 - index) * 3_600_000).toISOString().replace('.000Z', '+00:00')}));
  const cases = {newest: {}, older: {attempts: later, attempt_count: 105, attempts_truncated: true}};
  for (const [name, change] of Object.entries(cases)) {
    const m = await mounted({server: {[TOPIC]: recorded('topicActive', data => Object.assign(data, {blocking_attempt: blocking}, change))}});
    const panel = m.panel('polling-state'), states = m.within(panel, '[data-monitoring-value="state"]'), links = m.within(panel, `[href="${cost}"]`);
    assert.deepEqual([states.length, links.length], [1, 1], name);
    assert.equal(states[0].getAttribute('data-value'), 'uncertain', name);
    assert.equal(links[0].textContent, EN.t('monitoring.attempt.costLink'), name);
  }
  const clear = await mounted({server: {[TOPIC]: recorded('topicActive', data => Object.assign(data, {polling_state: 'active', blocking_attempt: null}))}});
  assert.equal(clear.within(clear.panel('polling-state'), '[data-monitoring-value="state"]').length, 0);
});

test('AC16: the KO topic view shows no English capability label', async () => {
  const label = recorded('capability').data.label, route = '/source-capabilities/x-recent-search';
  assert.equal(label, 'Official X recent search for monitoring topics');
  for (const [locale, tr] of [['ko', KO], ['en', EN]]) {
    const m = await mounted({locale});
    assert.ok(!m.visible().includes(label), locale);
    const shown = m.within(m.panel('capability'), '[data-monitoring-value="label"]');
    assert.deepEqual(shown.map(node => node.textContent), [tr.t('monitoring.route.x-recent-search')], locale);
    assert.equal(shown[0].getAttribute('data-value'), 'x-recent-search');
    for (const id of ['future-route', 'constructor', null]) {
      const other = await mounted({locale, server: {[route]: recorded('capability', data => { data.route_id = id; })}});
      assert.deepEqual(other.within(other.panel('capability'), '[data-monitoring-value="label"]').map(node => node.textContent),
        [tr.t('monitoring.value.unreadable')], `${locale} ${id}`);
    }
  }
});

test('E146: the confirmation shows the version and the first interval as text and sends exactly them', async () => {
  const m = await mounted({command: result('activated')});
  await m.click('[data-action="openActivation"]');
  const box = m.one('[data-activation-confirmation]');
  assert.equal(box.querySelector('[data-monitoring-value="confirm_version"]').textContent, '1');
  assert.equal(box.querySelector('[data-monitoring-value="confirm_first_end"]').textContent, '2026-10-28 14:00:00 (UTC)');
  for (const tag of ['input', 'select', 'textarea']) assert.equal(box.querySelectorAll(tag).length, 0);
  await m.click('[data-action="confirmActivation"]');
  assert.deepEqual(m.commands.map(({path, body}) => [path, body.expected_head, body.payload]),
    [[`${TOPIC}/activation`, 1, {first_window_end: recorded('topic').data.suggested_first_window_end, confirmed: true}]]);
  focused(m, heading(m));
});

test('E154: after each activation or pause result the focus is on the polling heading, and Escape goes there without the opening control', async () => {
  const active = recorded('topicActive', data => { data.polling_state = 'active'; });
  for (const answer of ['activated', 'refused']) {
    const m = await mounted({command: result(answer)});
    await m.click('[data-action="openActivation"]');
    await m.click('[data-action="confirmActivation"]');
    focused(m, heading(m), answer);
    assert.equal(m.live().children.length, 1);
  }
  for (const answer of ['paused', 'pausedAgain', 'refused']) {
    const m = await mounted({server: {[TOPIC]: active}, command: result(answer)});
    await m.click('[data-action="pause"]');
    focused(m, heading(m), answer);
    assert.equal(m.live().children.length, 1);
  }
  const m = await mounted();
  await m.click('[data-action="openActivation"]');
  m.one('[data-action="openActivation"]').setAttribute('hidden', '');
  m.key('Escape');
  assert.equal(m.all('[data-activation-confirmation]').length, 0);
  assert.ok([heading(m), m.one('[data-action="openActivation"]')].includes(m.document.activeElement));
});

test('E148: a history has no form; its filter pushes one entry, starts one read and links the topic', async () => {
  for (const [path, method] of [['/monitoring/assessments', 'volume'], ['/monitoring/semantic-assessments', 'controversy']]) {
    const m = await mounted({path}), calls = m.calls.length;
    assert.equal(m.all('[data-monitoring-form]').length, 0);
    assert.equal(m.one('[data-monitoring-link="topic-forms"]').getAttribute('href'), '/monitoring/topics');
    assert.deepEqual(m.all('[name="topic_filter"] option').map(node => node.getAttribute('value')), ['', 'cushion', 'serum']);
    m.type('[name="topic_filter"]', 'cushion');
    await m.settle();
    assert.deepEqual(m.calls.slice(calls), [`GET /monitoring/assessments?method=${method}&topic=cushion`]);
    assert.deepEqual([m.place.search, m.place.history.entries.length], ['?topic=cushion', 2]);
    assert.equal(m.one('[data-monitoring-link="topic-forms"]').getAttribute('href'), TOPIC);
    await m.back();
    assert.deepEqual([m.place.search, m.one('[name="topic_filter"]').value, m.place.history.entries.length], ['', '', 1]);
    assert.equal(m.one('[data-monitoring-link="topic-forms"]').getAttribute('href'), '/monitoring/topics');
  }
});

test('AC13: a page control replaces the page with one read, and the first page returns', async () => {
  const page = recorded('windowsPage'), next = `${TOPIC}/windows?cursor=${encodeURIComponent(page.data.next_cursor)}`;
  assert.equal(page.data.windows.length, 2);
  const m = await mounted({server: {[`${TOPIC}/windows`]: page, [next]: recorded('windows', data => { data.windows = data.windows.slice(2); data.next_cursor = null; })}});
  const calls = m.calls.length;
  await m.click('[data-action="next-windows"]');
  assert.deepEqual(m.calls.slice(calls), [`GET ${next}`]);
  assert.deepEqual([m.all('[data-window-row]').length, m.all('[data-action="next-windows"]').length], [3, 0]);
  await m.revalidate();
  assert.equal(count(m, `GET ${TOPIC}/windows`), 1);
  await m.click('[data-action="first-windows"]');
  assert.equal(m.all('[data-window-row]').length, 2);
});

test('AC13: a collection result starts one topic read, and the result opens its window', async () => {
  const m = await mounted({command: result('collected', data => { data.status = 'accepted'; })});
  const before = count(m, `GET ${TOPIC}`);
  m.type('[name="window_end"]', '2026-10-28T09:00:00+00:00');
  await m.click('[data-action="collect"]');
  assert.deepEqual(m.commands[0].body.payload, {window_end: '2026-10-28T09:00:00+00:00'});
  assert.equal(count(m, `GET ${TOPIC}`), before + 1);
  assert.equal(m.live().textContent, EN.t('monitoring.result.collected'));
  await m.click('[data-action="open-window"]');
  assert.equal(m.place.search, `?window=${recorded('collected').data.window_id}`);
});

test('AC11: the runtime health is current only inside its bound, then it shows as last recorded', async () => {
  const m = await mounted(), stale = () => m.all('[data-health-not-current]').length;
  assert.equal(stale(), 0);
  assert.deepEqual(m.all('[data-health-component]').map(node => node.getAttribute('data-health-component')), ['polling', 'volume']);
  m.server.routes['/runtime/health'] = failure();
  await m.revalidate();
  assert.equal(stale(), 1);
  assert.ok(m.all('[data-health-last-recorded]').length > 0);
  m.server.routes['/runtime/health'] = readOf(health({state: 'stopped'}));
  await m.revalidate();
  assert.equal(stale(), 0);
  assert.ok(m.all('[data-health-last-recorded]').length > 0, 'a stopped instance is last recorded');
});

test('AC14: a page unload asks only while a form differs from the stored settings', async () => {
  const m = await mounted(), leave = () => { const value = event('beforeunload'); m.events.dispatchEvent(value); return value.defaultPrevented; };
  assert.equal(leave(), false);
  m.type('[name="query"]', 'other');
  assert.equal(leave(), true);
  m.type('[name="query"]', 'cushion');
  assert.equal(leave(), false);
});

test('AC16: a language switch keeps the edit, the focus and the open confirmation, reads nothing and clears the live region', async () => {
  const m = await mounted({command: result('collected')});
  m.type('[name="window_end"]', '2026-10-28T09:00:00Z');
  await m.click('[data-action="collect"]');
  m.type('[name="query"]', 'edit');
  await m.click('[data-action="openActivation"]');
  const query = m.one('[name="query"]'), calls = m.calls.length;
  query.focus();
  m.translator.set('ko');
  await m.settle();
  focused(m, query);
  assert.ok(m.one('[name="query"]') === query);
  assert.deepEqual([query.value, m.calls.length, m.all('[data-activation-confirmation]').length, m.live().children.length], ['edit', calls, 1, 0]);
  assert.equal(m.text('[data-action="save"]'), KO.t('monitoring.form.save'));
  assert.equal(m.text('[data-monitoring-result]'), KO.t('monitoring.result.collectedBefore'));
  assert.equal(m.root.getAttribute('lang'), 'ko');
});

test('AC14: a wrong number stops the save, names its field and moves no text', async () => {
  const m = await mounted();
  m.type('[name="cadence_minutes"]', '1.5');
  await m.click('[data-action="save"]');
  assert.equal(m.commands.length, 0);
  assert.equal(m.one('[name="cadence_minutes"]').getAttribute('aria-invalid'), 'true');
  assert.equal(m.text('[data-field-error="cadence_minutes"]'), EN.t('monitoring.form.error.cadence_minutes'));
  assert.equal(m.text('[data-monitoring-panel="settings"] [data-monitoring-notice]'), EN.t('monitoring.form.fieldErrors'));
  assert.equal(m.one('[name="cadence_minutes"]').value, '1.5');
  assert.equal(m.all('[data-field-error]').length, 1);
});

test('sign-off: a stored unknown reason with markup makes no element and shows no raw text', async () => {
  const bad = '<script>live_x_unavailable</script>';
  const m = await mounted({server: {[TOPIC]: recorded('topicActive', data => { data.attempts[0].reason = bad; })}});
  const reasons = m.all('[data-attempt-id] [data-monitoring-value="reason"]');
  assert.equal(reasons.length, recorded('topicActive').data.attempts.length);
  assert.deepEqual([reasons[0].textContent, reasons[0].getAttribute('data-value')], ['Unrecognized value', bad]);
  assert.equal(m.document.elements().filter(node => node.tagName === 'SCRIPT').length, 0);
  assert.equal(m.visible().includes('<script>'), false);
});

test('sign-off: the controversy list names its results provisional, and lost support shows no position', async () => {
  const list = await mounted({path: '/monitoring/semantic-assessments'});
  assert.ok(list.visible().toLowerCase().includes('provisional'));
  const path = `/monitoring/semantic-assessments/${IDS.controversy}`, positions = m => m.all('[data-judgment] [data-monitoring-value="position"]').length;
  assert.equal(positions(await mounted({path})), 10);
  const lost = await mounted({path, server: {[`/monitoring/assessments/controversy/${IDS.controversy}`]: recorded('controversyLost')}});
  assert.equal(positions(lost), 0);
  for (const name of ['quality_concern', 'quality_counterposition']) assert.equal(lost.text(`[data-monitoring-value="${name}"]`), 'None', name);
  assert.equal(lost.document.elements().some(node => node.getAttribute('data-value') === 'quality_concern'), false);
});

test('sign-off: a refused assessment keeps the window IDs, shows its reason, and the next command has a new request ID', async () => {
  const forms = [['assessVolume', {detection_window_id: IDS.periodic, baseline_window_id: IDS.window}, 'detection_request_conflict'],
    ['assessControversy', {window_id: IDS.window}, 'semantic_request_conflict']];
  for (const [action, values, used] of forms) for (const [code, reason] of [['invalid_request', 'invalid_monitoring_request'], ['conflict', used]]) {
    const m = await mounted({command: () => recorded('versionConflict', (_, envelope) => {
      Object.assign(envelope.error, {code, reason});
      delete envelope.error.expected_head;
      delete envelope.error.current_head;
    })});
    for (const [name, value] of Object.entries(values)) m.type(`[name="${name}"]`, value);
    for (let sent = 1; sent <= 2; sent += 1) {
      await m.click(`[data-action="${action}"]`);
      assert.equal(m.commands.length, sent, `${action} ${reason}`);
      assert.equal(m.text('[data-monitoring-result]'), EN.t('monitoring.result.refused', {reason: EN.t(`monitoring.reason.${reason}`)}), `${action} ${reason}`);
      for (const [name, value] of Object.entries(values)) assert.equal(m.one(`[name="${name}"]`).value, value, name);
      if (code === 'conflict') await m.click('[data-action="reload"]');
    }
    assert.deepEqual(m.commands.map(command => command.body.payload), [values, values]);
    assert.notEqual(m.commands[0].body.request_id, m.commands[1].body.request_id);
  }
});
