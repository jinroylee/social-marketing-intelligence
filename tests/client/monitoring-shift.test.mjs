/** The semantic shift views of M1 and M2 (S24 AC13, AC14, AC15, AC18): the real client modules over the stub server of
 * `monitoring-harness.mjs`. The MR1, MR2, MR7, MR8 and MC8 stubs are the recorded real answers of `monitoring-values.mjs` (T11); the
 * MR8, MR10 and IR1 stubs of the alert of E1, of the second case of E11 and of E59 are those of `monitoring-shift-values.mjs` (E98).
 * A test changes only a copy. The element stub is not a browser: these tests prove the requests, the element contract, the texts
 * and the listeners. */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';

import {catalogs} from '../../src/smi_review/static/client/catalogs.mjs';
import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import {readAddress, readMonitoringSelection} from '../../src/smi_review/static/client/monitoring.mjs';
import {MONITORING_DISPLAY, MONITORING_MAPS, STATEMENT_MAPS, monitoringDisplay} from '../../src/smi_review/static/client/monitoring-display.mjs';
import {HISTORY_DEFINITION, HISTORY_MAPS} from '../../src/smi_review/static/client/monitoring-history-display.mjs';
import {INVESTIGATION_MAPS} from '../../src/smi_review/static/client/investigation-display.mjs';
import {NEXT_ACTION, RETRY} from '../../src/smi_review/static/client/registry.mjs';
import {HISTORY} from './monitoring-history-values.mjs';
import {LOST, copy, failure, recorded, setup} from './monitoring-harness.mjs';
import {SHIFT} from './monitoring-shift-values.mjs';
import {RECORDED} from './monitoring-values.mjs';

const EN = createI18n(undefined, 'en'), KO = createI18n(undefined, 'ko');
const TOPIC = '/monitoring/topics/cushion';
const LIVE_PAGE = 'coded-negative-share-shift-live-page-v1';
const E1 = SHIFT.assessment.data, ID = E1.assessment_id, ALERT = E1.alert_id;
const DETAIL = `/monitoring/semantic-shift-assessments/${ID}`, MR8 = `/monitoring/assessments/semantic_shift/${ID}`;
const ALERT_VIEW = `/monitoring/semantic-shift-alerts/${ALERT}`, IR1 = `/monitoring/alerts/semantic_shift/${ALERT}/investigations`;
const OTHER = SHIFT.incomparable.data.assessment_id, OTHER_MR8 = `/monitoring/assessments/semantic_shift/${OTHER}`;
const PAIR = RECORDED.semanticShift.data.assessment_id, SNAPSHOT = RECORDED.semanticShiftSnapshot.data.assessment_id;
const MC8 = '/monitoring/assessments/semantic_shift', LIST = '/monitoring/semantic-shift-assessments';
const DETECTION = RECORDED.semanticShift.data.windows.detection.window_id, BASELINE = RECORDED.semanticShift.data.windows.baseline.window_id;
const READY = RECORDED.topicsShift.data.methods.semantic_shift;
const HISTORY_READ = `${TOPIC}/history?metric=coded_negative_share&limit=12`;
const LANGUAGES = ['ko', 'ja', 'en', 'other', 'undetermined'];
const withheld = envelope => ({...copy(envelope), content_state: 'withheld', display_valid_until: null, frontier: null, data: {}, allowed_actions: []});

const routes = () => ({'/monitoring/topics': recorded('topicsShift'), [TOPIC]: recorded('topicShift'), [MR8]: copy(SHIFT.assessment),
  [OTHER_MR8]: copy(SHIFT.incomparable), [`/monitoring/assessments/semantic_shift/${PAIR}`]: recorded('semanticShift'),
  [`/monitoring/assessments/semantic_shift/${SNAPSHOT}`]: recorded('semanticShiftSnapshot'), [IR1]: copy(SHIFT.investigations),
  '/monitoring/assessments?method=semantic_shift': recorded('historySemanticShift'),
  '/monitoring/assessments?method=semantic_shift&topic=cushion': recorded('historySemanticShift', data => { data.topic_key = 'cushion'; })});
const mounted = async (options = {}) => { const m = setup({...options, server: {...routes(), ...options.server}}); await m.settle(); return m; };
const answer = name => () => recorded(name);
const inside = (m, panel, selector) => (m.panel(panel) === null ? [] : m.within(m.panel(panel), selector).filter(m.shown));
const value = (m, selector) => m.text(`${selector}`);
const choose = (m, detection, baseline = null) => {
  m.type('[name="shift_detection_window_id"]', detection);
  if (baseline !== null) m.type('[name="shift_baseline_window_id"]', baseline);
};
async function chooseMetric(m, metric) {
  const node = m.one('[data-history-metric]');
  node.focus();
  node.value = metric;
  node.dispatchEvent(new Event('change'));
  await m.settle();
}
const tick = async (m, ms) => { await m.time.tick(ms); await m.settle(); };

test('E153, E97 (client), AC13: the shift addresses give their views; a malformed ID or an unknown alert kind shows not found and sends no request', async () => {
  assert.deepEqual(readAddress('/monitoring/semantic-assessments'), {view: 'assessments', method: 'controversy'});
  assert.deepEqual(readAddress(LIST), {view: 'assessments', method: 'semantic_shift'});
  assert.deepEqual(readAddress(DETAIL), {view: 'assessment', method: 'semantic_shift', id: ID});
  assert.deepEqual(readAddress(ALERT_VIEW), {view: 'alert', method: 'semantic_shift', id: ALERT});
  assert.deepEqual(readAddress(`/monitoring/semantic-shift-assessmentsx/${ID}`), {view: 'topic', topic: null});
  assert.deepEqual(readAddress(`/monitoring/semantic-shift-alertsx/${ALERT}`), {view: 'topic', topic: null});
  assert.deepEqual(readMonitoringSelection(`?assessment=semantic_shift:${ID}`), {kind: 'assessment', method: 'semantic_shift', id: ID});
  assert.equal(readMonitoringSelection(`?assessment=semantic-shift:${ID}`), null);
  for (const path of [`${LIST}/x`, `${LIST}/${ID.toUpperCase()}`, '/monitoring/semantic-shift-alerts/x', `/monitoring/semantic-shift-alerts/${ALERT}/extra`,
    `/monitoring/semantic-shift-alertsx/${ALERT}`, `/monitoring/semantic-shift-assessmentsx/${ID}`]) {
    const m = await mounted({path});
    assert.equal(m.text('[data-monitoring-state="missing"]'), EN.t('monitoring.notFound'), path);
    assert.deepEqual(m.calls, [], path);
  }
  // A well-formed ID that the server does not know is the not-found answer of MR8.
  const unknown = '00000000-0000-4000-8000-000000000000', m = await mounted({path: `${LIST}/${unknown}`});
  assert.ok(m.calls.includes(`GET /monitoring/assessments/semantic_shift/${unknown}`));
  assert.equal(m.text('[data-monitoring-panel="assessment"] [data-monitoring-state="missing"]'), EN.t('monitoring.notFound'));
});

test('E98: the stubs of MR1, MR2, MR7, MR8, MR10, IR1 and MC8 are recorded real answers, with their keys, list shapes and types', () => {
  const keys = item => Object.keys(item).sort();
  assert.deepEqual(keys(READY), ['definition', 'model_ready', 'version']);
  assert.deepEqual(keys(READY.definition), ['maximum_language_difference_points', 'maximum_unresolved_percent', 'minimum_change_points', 'minimum_resolved_posts']);
  assert.deepEqual(RECORDED.topic.data.methods.semantic_shift, {version: LIVE_PAGE, definition: null, model_ready: false});
  assert.equal(RECORDED.topicShift.allowed_actions.at(-1), 'assess_semantic_shift');
  assert.equal(RECORDED.topic.allowed_actions.includes('assess_semantic_shift'), false);
  assert.deepEqual(keys(RECORDED.assessedSemanticShift.receipt), ['activation_id', 'alert_id', 'assessment_id', 'outcome', 'status', 'topic_key', 'version', 'window_id']);
  assert.equal(RECORDED.historySemanticShift.data.method, 'semantic_shift');
  assert.equal(RECORDED.historySemanticShift.data.assessments.length, 2);
  assert.deepEqual(keys(E1), ['actor_kind', 'alert_id', 'assessment_id', 'coding', 'comparison', 'configuration', 'current_support', 'finished_at', 'generated_by',
    'input_digest', 'input_observation_ids', 'judgment_count', 'judgments', 'judgments_truncated', 'limitations', 'method', 'method_document', 'notification_id',
    'operation_id', 'outcome', 'reason', 'recorded_at', 'recorded_by', 'result_statement', 'status', 'support_purged', 'usable', 'usage', 'validation', 'windows']);
  assert.equal(E1.method, 'semantic_shift');
  assert.equal(E1.judgments.length, 20);
  for (const item of E1.judgments) assert.deepEqual(keys(item), ['code', 'end', 'excerpt', 'language', 'native_id', 'observation_id', 'start', 'window']);
  assert.deepEqual(keys(E1.coding.detection), ['ambiguous', 'coded', 'languages', 'negative', 'negative_share', 'neutral', 'positive', 'resolved', 'unresolved']);
  assert.deepEqual(keys(E1.coding.detection.languages), ['en', 'ja', 'ko', 'other', 'undetermined']);
  assert.deepEqual(keys(E1.validation.checks), ['baseline', 'bounds', 'coverage', 'membership', 'spans']);
  assert.deepEqual(keys(E1.comparison), ['baseline_window_id', 'change_points', 'direction', 'state']);
  assert.equal(SHIFT.history.data.metric.metric_key, 'coded_negative_share');
  assert.equal(SHIFT.investigations.data.alert.method, 'semantic_shift');
  assert.deepEqual(keys(SHIFT.investigations.data), ['alert', 'investigation_count', 'investigations', 'next_cursor']);
  assert.deepEqual([SHIFT.lost.data.judgments, SHIFT.lost.data.coding], [[], {baseline: null, detection: null}]);
  // The harness gives a copy of the recorded envelope, so a stub is the recorded answer.
  for (const [route, envelope] of [['/monitoring/topics', RECORDED.topicsShift], [TOPIC, RECORDED.topicShift], [MR8, SHIFT.assessment], [IR1, SHIFT.investigations],
    ['/monitoring/assessments?method=semantic_shift', RECORDED.historySemanticShift]]) assert.deepEqual(routes()[route], envelope, route);
  assert.deepEqual(answer('assessedSemanticShift')(), RECORDED.assessedSemanticShift);
});

test('E109 outcome 1, AC13: the topic view offers the shift form only when the method is ready and MR2 offers assess_semantic_shift', async () => {
  // With no definition the topic view shows the shift panel with only the configuration text and no form control (S24-D5); with a
  // definition and no ready model it shows the configuration text and no button.
  const controls = m => inside(m, 'semantic-shift', 'input, select, button');
  const notes = m => inside(m, 'semantic-shift', '[data-monitoring-note]').map(node => [node.getAttribute('data-monitoring-note'), node.textContent]);
  const unconfigured = await mounted({server: {'/monitoring/topics': recorded('topics'), [TOPIC]: recorded('topic')}});
  assert.equal(unconfigured.text('[data-monitoring-panel="semantic-shift"] h2'), EN.t('monitoring.shift.title'));
  assert.deepEqual(notes(unconfigured), [['configuration', EN.t('monitoring.shift.configurationRequired')]]);
  assert.deepEqual(controls(unconfigured), []);
  assert.deepEqual(inside(unconfigured, 'semantic-shift', '[data-monitoring-section]'), []);
  assert.equal(unconfigured.one('[data-action="assessSemanticShift"]'), null);
  // A reader who is not the operator sees the same configuration text, not the operator note: the panel has no form.
  const reader = await mounted({server: {'/monitoring/topics': recorded('topics', (data, envelope) => { data.monitoring_operator = false; envelope.allowed_actions = []; }),
    [TOPIC]: recorded('topic', (_, envelope) => { envelope.allowed_actions = []; })}});
  assert.deepEqual(notes(reader), [['configuration', EN.t('monitoring.shift.configurationRequired')]]);
  assert.deepEqual(controls(reader), []);
  const unconfiguredKo = await mounted({locale: 'ko', server: {'/monitoring/topics': recorded('topics'), [TOPIC]: recorded('topic')}});
  assert.deepEqual(notes(unconfiguredKo), [['configuration', KO.t('monitoring.shift.configurationRequired')]]);
  // The topic view reads no shift history: the topic reads stay those of S20 and S21.
  assert.equal(unconfigured.calls.some(call => call.includes('method=semantic_shift')), false);
  const notReady = await mounted({server: {[TOPIC]: recorded('topicShift', data => { data.methods.semantic_shift.model_ready = false; })}});
  assert.equal(notReady.text('[data-monitoring-panel="semantic-shift"] [data-monitoring-note="configuration"]'), EN.t('monitoring.shift.configurationRequired'));
  assert.equal(notReady.one('[data-action="assessSemanticShift"]'), null);
  assert.deepEqual(controls(notReady), []);
  const ready = await mounted();
  assert.equal(ready.text('[data-monitoring-panel="semantic-shift"] h2'), EN.t('monitoring.shift.title'));
  assert.equal(ready.text('[data-monitoring-panel="semantic-shift"] [data-monitoring-note="cost"]'), EN.t('monitoring.shift.costNote'));
  const definition = inside(ready, 'semantic-shift', '[data-monitoring-section="definition"] [data-monitoring-field]');
  assert.deepEqual(definition.map(node => node.getAttribute('data-monitoring-field')), ['minimum_resolved_posts', 'maximum_unresolved_percent', 'minimum_change_points',
    'maximum_language_difference_points']);
  assert.ok(definition[1].textContent.startsWith(EN.t('monitoring.shift.definition.maximum_unresolved_percent')));
  assert.equal(ready.text('[data-monitoring-panel="semantic-shift"] [data-monitoring-value="maximum_unresolved_percent"]'), '50');
  choose(ready, DETECTION);
  assert.equal(ready.one('[data-action="assessSemanticShift"]').disabled, false);
  const unoffered = await mounted({server: {[TOPIC]: recorded('topicShift', (data, envelope) => { envelope.allowed_actions.pop(); })}});
  assert.equal(unoffered.text('[data-monitoring-panel="semantic-shift"] [data-monitoring-note="unavailable"]'), EN.t('monitoring.shift.unavailable'));
  assert.equal(unoffered.one('[data-action="assessSemanticShift"]'), null);
  const ko = await mounted({locale: 'ko'});
  assert.equal(ko.text('[data-monitoring-panel="semantic-shift"] h2'), KO.t('monitoring.shift.title'));
  assert.equal(ko.text('[data-monitoring-panel="semantic-shift"] [data-monitoring-note="cost"]'), KO.t('monitoring.shift.costNote'));
});

test('E109 outcome 2: a pair sends MC8 with both windows and opens the detail view with both denominators and the change', async () => {
  const m = await mounted({command: answer('assessedSemanticShift')});
  choose(m, DETECTION, BASELINE);
  await m.click('[data-action="assessSemanticShift"]');
  assert.equal(m.commands.length, 1);
  assert.equal(m.commands[0].path, MC8);
  assert.deepEqual(m.commands[0].body.payload, {detection_window_id: DETECTION, baseline_window_id: BASELINE});
  assert.deepEqual(Object.keys(m.commands[0].body), ['request_id', 'payload']);
  const outcome = monitoringDisplay(MONITORING_DISPLAY.semantic_shift.fields.outcome, 'possible_semantic_shift').text(EN);
  assert.equal(m.live().textContent, EN.t('monitoring.result.assessed', {outcome}));
  await m.click('[data-monitoring-panel="semantic-shift"] [data-monitoring-link="open-assessment"]');
  assert.equal(m.place.pathname, `${LIST}/${PAIR}`);
  assert.equal(m.text('[data-monitoring-title="assessment"]'), EN.t('monitoring.shift.assessmentTitle'));
  const comparison = name => m.text(`[data-monitoring-section="comparison"] [data-monitoring-value="${name}"]`);
  assert.deepEqual(['baseline_share', 'detection_share', 'baseline_resolved', 'detection_resolved', 'change_points'].map(comparison), ['0', '100', '3', '2', '100']);
  assert.equal(comparison('direction'), EN.t('monitoring.shiftDirection.increase'));
  assert.equal(m.one('[data-monitoring-note="snapshot"]'), null);
});

test('E109 outcome 3: a snapshot sends a null baseline, and its detail view says that no change was assessed', async () => {
  const m = await mounted({command: answer('assessedShiftSnapshot')});
  choose(m, DETECTION);
  await m.click('[data-action="assessSemanticShift"]');
  assert.deepEqual(m.commands[0].body.payload, {detection_window_id: DETECTION, baseline_window_id: null});
  await m.click('[data-monitoring-panel="semantic-shift"] [data-monitoring-link="open-assessment"]');
  assert.equal(m.place.pathname, `${LIST}/${SNAPSHOT}`);
  assert.equal(m.text('[data-monitoring-note="snapshot"]'), EN.t('monitoring.shift.snapshotNote'));
  assert.equal(m.text('[data-monitoring-field="outcome"] [data-monitoring-value="outcome"]'), EN.t('monitoring.outcome.snapshot_only'));
  assert.equal(m.one('[data-monitoring-section="sample-baseline"]'), null);
  assert.ok(m.one('[data-monitoring-section="sample-detection"]'));
  assert.equal(m.text('[data-monitoring-section="comparison"] [data-monitoring-value="state"]'), EN.t('monitoring.shiftState.not_assessed'));
  assert.equal(m.text('[data-shift-check="baseline"] [data-monitoring-value="baseline"]'), EN.t('monitoring.checkState.not_run'));
  assert.equal(m.text('[data-monitoring-section="window-baseline"] [data-monitoring-note="baseline-missing"]'), EN.t('monitoring.volume.baselineMissing'));
});

test('E109 outcome 4, E62 (detail): a withdrawn unresolved post removes every code and the change from the open detail view with no page load', async () => {
  const m = await mounted({path: DETAIL}), panel = m.panel('assessment');
  assert.equal(m.all('[data-judgment]').length, 20);
  m.one('[data-monitoring-link="history"]').focus();
  m.server.routes[MR8] = copy(SHIFT.lost);
  await m.revalidate();
  assert.equal(m.panel('assessment'), panel);
  assert.equal(m.place.pathname, DETAIL);
  assert.equal(m.all('[data-judgment]').length, 0);
  assert.equal(m.one('[data-monitoring-value="change_points"]'), null);
  for (const side of ['baseline', 'detection']) assert.equal(m.one(`[data-monitoring-section="sample-${side}"]`), null, side);
  assert.equal(m.text('[data-monitoring-note="no-claim"]'), EN.t('monitoring.shift.withheld'));
  assert.equal(m.text('[data-monitoring-section="comparison"] [data-monitoring-value="state"]'), EN.t('monitoring.shiftState.withheld'));
  assert.equal(m.text('[data-monitoring-field="outcome"] [data-monitoring-value="outcome"]'), EN.t('monitoring.outcome.possible_semantic_shift'));
  assert.ok(m.text('[data-monitoring-section="limitations"]').includes(EN.t('monitoring.limitation.semantic_input_support_unavailable')));
  assert.equal(m.one('[data-statement-item="evidence"] [data-statement-code]').getAttribute('data-value'), 'counts_unavailable');
  const excerpts = E1.judgments.filter(judgment => judgment.excerpt !== null);
  assert.equal(excerpts.length, 14);
  for (const item of excerpts) assert.equal(m.root.textContent.includes(item.excerpt), item.excerpt === null, item.observation_id);
  // The focus stays on its link; a later read of the same answer gives back no code.
  assert.equal(m.document.activeElement?.getAttribute('data-monitoring-link'), 'history');
  await m.revalidate();
  assert.equal(m.all('[data-judgment]').length, 0);
});

test('E62 (alert view and chart): after E59 the alert view and the chart show the withheld state with no page load', async () => {
  const m = await mounted({path: ALERT_VIEW});
  assert.equal(m.within(m.panel('investigation-evidence'), '[data-judgment]').length, 20);
  m.server.routes[MR8] = copy(SHIFT.lost);
  m.server.routes[IR1] = copy(SHIFT.lostInvestigations);
  await m.revalidate();
  assert.equal(m.place.pathname, ALERT_VIEW);
  assert.equal(m.within(m.panel('investigation-evidence'), '[data-judgment]').length, 0);
  assert.equal(m.within(m.panel('investigation-evidence'), '[data-monitoring-note="no-claim"]')[0].textContent, EN.t('monitoring.shift.withheld'));
  const support = m.within(m.panel('investigation-alert'), '[data-monitoring-field="current_support"] [data-monitoring-value]')[0];
  assert.equal(support.getAttribute('data-value'), 'unavailable');
  const chart = await mounted({server: {[HISTORY_READ]: copy(SHIFT.history)}});
  await chooseMetric(chart, 'coded_negative_share');
  // The detection window of E1 is the newest window of the first page; after E59 the window of E11 is newer.
  const row = `window:${SHIFT.history.data.latest_window_id}`;
  const shown = () => chart.all('[data-history-row]').find(node => node.getAttribute('data-history-row') === row).querySelector('[data-history-field="value"]').textContent;
  assert.equal(shown(), EN.t('monitoring.historyValue.percent', {value: '62.5'}));
  chart.server.routes[HISTORY_READ] = copy(SHIFT.lostHistory);
  await chart.revalidate();
  assert.equal(shown(), EN.t('monitoring.historyPointReason.support_unavailable'));
});

test('E62 (focus): a focus event of the window sends a new MR8 read, and the open detail view shows the withheld state with no page load', async () => {
  const m = await mounted({path: DETAIL});
  assert.equal(m.all('[data-judgment]').length, 20);
  const before = m.calls.filter(call => call === `GET ${MR8}`).length;
  assert.equal(before, 1);
  m.server.routes[MR8] = copy(SHIFT.lost);
  m.events.dispatchEvent(new Event('focus'));
  await m.settle();
  assert.equal(m.calls.filter(call => call === `GET ${MR8}`).length, 2);
  assert.equal(m.place.pathname, DETAIL);
  assert.equal(m.all('[data-judgment]').length, 0);
  assert.equal(m.one('[data-monitoring-value="change_points"]'), null);
  assert.equal(m.text('[data-monitoring-note="no-claim"]'), EN.t('monitoring.shift.withheld'));
  assert.equal(m.text('[data-monitoring-section="comparison"] [data-monitoring-value="state"]'), EN.t('monitoring.shiftState.withheld'));
});

test('E62 (old response, detail): an MR8 answer made before E59 that arrives after the withdrawn answer restores no code', async () => {
  // The stub server makes each answer when the request arrives, so the held answer is the answer of E1 from before the withdrawal.
  // The freshness layer sends one read of a key at a time, so the newer read comes from the same view opened again.
  const m = await mounted({path: DETAIL});
  assert.equal(m.all('[data-judgment]').length, 20);
  const late = m.hold(MR8);
  await m.time.tick(15_000);
  assert.equal(m.calls.filter(call => call === `GET ${MR8}`).length, 2);
  m.server.routes[MR8] = copy(SHIFT.lost);
  m.place.history.pushState(null, '', LIST);
  m.events.dispatchEvent(new Event('popstate'));
  await m.settle();
  m.place.history.pushState(null, '', DETAIL);
  m.events.dispatchEvent(new Event('popstate'));
  await m.settle();
  assert.equal(m.calls.filter(call => call === `GET ${MR8}`).length, 3);
  const withdrawn = () => {
    assert.equal(m.place.pathname, DETAIL);
    assert.equal(m.all('[data-judgment]').length, 0);
    assert.equal(m.one('[data-monitoring-value="change_points"]'), null);
    for (const side of ['baseline', 'detection']) assert.equal(m.one(`[data-monitoring-section="sample-${side}"]`), null, side);
    assert.equal(m.text('[data-monitoring-note="no-claim"]'), EN.t('monitoring.shift.withheld'));
    assert.equal(m.text('[data-monitoring-section="comparison"] [data-monitoring-value="state"]'), EN.t('monitoring.shiftState.withheld'));
  };
  withdrawn();
  const shown = m.root.textContent;
  late.resolve();
  await m.settle();
  withdrawn();
  assert.equal(m.root.textContent, shown);
  const excerpts = E1.judgments.filter(item => item.excerpt !== null);
  assert.equal(excerpts.length, 14);
  for (const item of excerpts) assert.equal(m.root.textContent.includes(item.excerpt), false, item.observation_id);
});

test('E62 (old response, alert view and chart): an answer made before E59 that arrives late restores no code and no value', async () => {
  const m = await mounted({path: ALERT_VIEW});
  assert.equal(m.within(m.panel('investigation-evidence'), '[data-judgment]').length, 20);
  const late = m.hold(MR8);
  await m.time.tick(15_000);
  m.server.routes[MR8] = copy(SHIFT.lost);
  m.server.routes[IR1] = copy(SHIFT.lostInvestigations);
  m.place.history.pushState(null, '', LIST);
  m.events.dispatchEvent(new Event('popstate'));
  await m.settle();
  m.place.history.pushState(null, '', ALERT_VIEW);
  m.events.dispatchEvent(new Event('popstate'));
  await m.settle();
  assert.equal(m.calls.filter(call => call === `GET ${MR8}`).length, 3);
  const evidence = () => m.within(m.panel('investigation-evidence'), '[data-judgment]').length;
  assert.equal(evidence(), 0);
  const shown = m.root.textContent;
  late.resolve();
  await m.settle();
  assert.equal(m.place.pathname, ALERT_VIEW);
  assert.equal(evidence(), 0);
  assert.equal(m.root.textContent, shown);
  const chart = await mounted({server: {[HISTORY_READ]: copy(SHIFT.history)}});
  await chooseMetric(chart, 'coded_negative_share');
  const row = `window:${SHIFT.history.data.latest_window_id}`;
  const value = () => chart.all('[data-history-row]').find(node => node.getAttribute('data-history-row') === row).querySelector('[data-history-field="value"]').textContent;
  assert.equal(value(), EN.t('monitoring.historyValue.percent', {value: '62.5'}));
  const old = chart.hold(HISTORY_READ);
  await chart.time.tick(15_000);
  chart.server.routes[HISTORY_READ] = copy(SHIFT.lostHistory);
  chart.place.history.pushState(null, '', '/monitoring/topics');
  chart.events.dispatchEvent(new Event('popstate'));
  await chart.settle();
  chart.place.history.pushState(null, '', TOPIC);
  chart.events.dispatchEvent(new Event('popstate'));
  await chart.settle();
  await chooseMetric(chart, 'coded_negative_share');
  assert.equal(chart.calls.filter(call => call === `GET ${HISTORY_READ}`).length, 3);
  assert.equal(value(), EN.t('monitoring.historyPointReason.support_unavailable'));
  old.resolve();
  await chart.settle();
  assert.equal(value(), EN.t('monitoring.historyPointReason.support_unavailable'));
});

test('E109 outcome 5, AC11: the alert view of a shift alert shows the evidence of MR8 and offers an investigation with existing knowledge only', async () => {
  const m = await mounted({path: ALERT_VIEW, command: () => failure('not_found', RETRY.NEW_HUMAN_REQUEST, NEXT_ACTION[RETRY.NEW_HUMAN_REQUEST], 'monitoring_semantic_alert_not_found')});
  assert.ok(m.calls.includes(`GET ${IR1}`));
  assert.ok(m.calls.includes(`GET ${MR8}`));
  assert.ok(m.document.title.startsWith(EN.t('monitoring.shift.alertTitle')), m.document.title);
  const evidence = m.panel('investigation-evidence');
  assert.equal(m.within(evidence, '[data-monitoring-note="provisional"]')[0].textContent, EN.t('monitoring.shift.provisionalNote'));
  assert.equal(m.within(evidence, '[data-monitoring-link="investigate"]').length, 0);
  assert.ok(m.text('[data-monitoring-panel="investigation-alert"]').includes(INVESTIGATION_MAPS.method.semantic_shift(EN)));
  const start = m.one('[data-key="investigate"]');
  assert.ok(start);
  m.press(start);
  await m.settle();
  assert.equal(m.commands.length, 1);
  assert.equal(m.commands[0].path, IR1);
  assert.equal(m.commands[0].body.payload.include_synthetic, false);
  // No other request of the view starts an acquisition, a model call or a task.
  assert.deepEqual(m.calls.filter(call => call.startsWith('POST')), [`POST ${IR1}`]);
});

test('AC13: the detail view shows its parts in the contract order, each judgment with its window, code, language, span and excerpt', async () => {
  const m = await mounted({path: DETAIL}), panel = m.panel('assessment');
  const nodes = [...panel.descendants()], at = selector => nodes.indexOf(m.within(panel, selector)[0]);
  const order = ['[data-monitoring-note="provisional"]', '[data-monitoring-field="outcome"]', '[data-monitoring-section="comparison"]',
    '[data-monitoring-section="sample-baseline"]', '[data-monitoring-section="sample-detection"]', '[data-monitoring-section="validation"]',
    '[data-monitoring-section="judgments"]', '[data-monitoring-section="window-baseline"]', '[data-monitoring-section="window-detection"]',
    '[data-monitoring-section="limitations"]', '[data-monitoring-section="method"]', '[data-monitoring-section="usage"]', '[data-monitoring-section="statement"]'];
  const places = order.map(at);
  assert.equal(places.every(place => place >= 0), true, JSON.stringify(places));
  assert.deepEqual(places, [...places].sort((a, b) => a - b));
  const comparison = name => m.text(`[data-monitoring-section="comparison"] [data-monitoring-value="${name}"]`);
  assert.deepEqual(['baseline_share', 'detection_share', 'baseline_resolved', 'detection_resolved', 'change_points'].map(comparison), ['25', '62.5', '8', '8', '37.5']);
  for (const [side, counts] of [['baseline', ['2', '3', '3', '1', '1', '8', '10', '25']], ['detection', ['5', '2', '1', '1', '1', '8', '10', '62.5']]]) {
    const section = `[data-monitoring-section="sample-${side}"]`;
    assert.deepEqual(['negative', 'positive', 'neutral', 'ambiguous', 'unresolved', 'resolved', 'coded', 'negative_share'].map(name =>
      m.text(`${section} [data-monitoring-value="${name}"]`)), counts, side);
  }
  const checks = m.all('[data-shift-check]');
  assert.deepEqual(checks.map(node => node.getAttribute('data-shift-check')), ['bounds', 'membership', 'coverage', 'spans', 'baseline']);
  assert.equal(m.text('[data-monitoring-section="validation"] [data-monitoring-note="validation"]'), EN.t('monitoring.shift.validationNote'));
  const judgments = m.all('[data-judgment]');
  assert.equal(judgments.length, 20);
  E1.judgments.forEach((item, index) => {
    const node = judgments[index], get = name => m.within(node, `[data-monitoring-value="${name}"]`)[0]?.textContent;
    assert.equal(node.getAttribute('data-judgment'), item.observation_id);
    assert.equal(get('window'), EN.t(`monitoring.windowRole.${item.window}`));
    assert.equal(get('code'), EN.t(`monitoring.attitudeCode.${item.code}`));
    assert.equal(get('language'), EN.t(`monitoring.postLanguage.${item.language}`));
    if (item.excerpt === null) {
      assert.equal(m.within(node, '[data-monitoring-note="no-span"]')[0].textContent, EN.t('monitoring.shift.noSpan'));
      assert.equal(m.within(node, '[data-judgment-excerpt]').length, 0);
    } else {
      assert.equal(m.within(node, '[data-judgment-excerpt]')[0].textContent, item.excerpt);
      assert.equal(m.within(node, '[data-judgment-span]')[0].textContent, EN.t('monitoring.shift.span', {start: String(item.start), end: String(item.end)}));
    }
  });
  // `ambiguous` and `unresolved` posts are listed with their codes.
  assert.equal(judgments.filter(node => ['ambiguous', 'unresolved'].includes(m.within(node, '[data-monitoring-value="code"]')[0].getAttribute('data-value'))).length, 4);
  assert.equal(m.one('[data-monitoring-link="investigate"]').getAttribute('href'), ALERT_VIEW);
  assert.equal(m.one('[data-monitoring-section="usage"] [data-monitoring-link="cost"]').getAttribute('href'), `/costs/${E1.operation_id}`);
  const definition = m.all('[data-monitoring-section="method"] [data-monitoring-group="definition"] [data-monitoring-field]');
  assert.equal(definition.length, 4);
  assert.ok(definition[1].textContent.startsWith(EN.t('monitoring.shift.definition.maximum_unresolved_percent')));
  assert.equal(m.text('[data-statement-item="population"] [data-statement-code]'), EN.t('monitoring.statement.population.distinct_x_posts_coded'));
  assert.equal(m.all('[data-statement-item="evidence"] [data-monitoring-field]').length, 6);
  assert.equal(m.text('[data-statement-item="uncertainty"] [data-statement-code]'), EN.t('monitoring.statement.uncertainty.provisional_coding_not_public_opinion'));
  assert.ok(m.document.title.startsWith(EN.t('monitoring.shift.assessmentTitle')), m.document.title);
});

test('E117: each language count and each judgment language of the detail views of E1 and E11 carries the language note, in EN and KO', async () => {
  for (const [path, data] of [[DETAIL, E1], [`${LIST}/${OTHER}`, SHIFT.incomparable.data]]) {
    for (const [locale, tr] of [['en', EN], ['ko', KO]]) {
      const m = await mounted({path, locale});
      for (const side of ['baseline', 'detection']) {
        const rows = m.all(`[data-monitoring-section="sample-${side}"] [data-shift-language]`);
        assert.deepEqual(rows.map(node => node.getAttribute('data-shift-language')), LANGUAGES, `${path} ${side}`);
        rows.forEach((node, index) => {
          assert.equal(m.within(node, '[data-monitoring-value]')[0].textContent, String(data.coding[side].languages[LANGUAGES[index]]));
          assert.equal(m.within(node, '[data-monitoring-note="language"]')[0].textContent, tr.t('monitoring.shift.languageNote'));
        });
      }
      const judgments = m.all('[data-judgment]');
      assert.equal(judgments.length, 20);
      assert.equal(data.judgments.length, 20);
      for (const node of judgments) assert.equal(m.within(node, '[data-monitoring-note="language"]')[0].textContent, tr.t('monitoring.shift.languageNote'));
      assert.equal(m.all('[data-monitoring-note="language"]').length, 30, `${path} ${locale}`);
    }
  }
  const other = await mounted({path: `${LIST}/${OTHER}`});
  assert.ok(other.text('[data-monitoring-section="limitations"]').includes(EN.t('monitoring.limitation.language_mix_incomparable')));
  assert.equal(other.text('[data-monitoring-section="comparison"] [data-monitoring-value="state"]'), EN.t('monitoring.shiftState.not_assessable'));
});

test('E96 (detail view): each of the seven lease rows of MR8 and MR1 gives the installed M1 outcome', async () => {
  const comparison = m => m.one('[data-monitoring-section="comparison"]');
  const configured = m => m.one('[data-monitoring-section="configured"]');
  // MR8 loaded: the values show inside the lease of their read.
  const loaded = await mounted({path: DETAIL});
  assert.ok(comparison(loaded));
  // MR8 withheld: the whole assessment leaves and the withheld text shows with retry.
  const held = await mounted({path: DETAIL});
  held.server.routes[MR8] = withheld(SHIFT.assessment);
  await held.revalidate();
  assert.equal(comparison(held), null);
  assert.equal(held.text('[data-monitoring-panel="assessment"] [data-monitoring-state="withheld"]'), EN.t('monitoring.view.withheld'));
  assert.ok(held.one('[data-monitoring-panel="assessment"] [data-action="retry"]'));
  // MR8 lease ended: a failed revalidation keeps the values until the deadline, then the expired text shows.
  const ended = await mounted({path: DETAIL});
  ended.server.routes[MR8] = failure();
  await ended.revalidate();
  assert.ok(comparison(ended));
  await tick(ended, 15_001);
  assert.equal(comparison(ended), null);
  assert.equal(ended.text('[data-monitoring-panel="assessment"] [data-monitoring-state="expired"]'), EN.t('monitoring.view.expired'));
  // MR8 failed: the first read fails; the unavailable text with retry shows, and retry reads again.
  const failed = await mounted({path: DETAIL, server: {[MR8]: failure()}});
  assert.equal(failed.text('[data-monitoring-panel="assessment"] [data-monitoring-state="unavailable"]'), EN.t('monitoring.view.unavailable'));
  failed.server.routes[MR8] = copy(SHIFT.assessment);
  await failed.click('[data-monitoring-panel="assessment"] [data-action="retry"]');
  assert.ok(comparison(failed));
  // MR8 not found: the not-found text and no retry.
  const missing = await mounted({path: DETAIL, server: {[MR8]: failure('not_found', RETRY.SAME_READ, NEXT_ACTION[RETRY.SAME_READ], 'monitoring_semantic_assessment_not_found')}});
  assert.equal(missing.text('[data-monitoring-panel="assessment"] [data-monitoring-state="missing"]'), EN.t('monitoring.notFound'));
  assert.equal(missing.one('[data-monitoring-panel="assessment"] [data-action="retry"]'), null);
  // MR1 loaded: the source-free configuration shows beside the assessment.
  assert.ok(configured(loaded));
  assert.equal(loaded.text('[data-monitoring-section="configured"] [data-monitoring-value="model_ready"]'), EN.t('monitoring.value.yes'));
  assert.equal(loaded.all('[data-monitoring-section="configured"] [data-monitoring-group="definition"] [data-monitoring-field]').length, 4);
  // MR1 failed: only the configuration section shows the unavailable text; the assessment stays.
  const noTopics = await mounted({path: DETAIL, server: {'/monitoring/topics': failure()}});
  assert.ok(comparison(noTopics));
  assert.equal(noTopics.text('[data-monitoring-section="configured"] [data-monitoring-state="unavailable"]'), EN.t('monitoring.view.unavailable'));
});

test('E96 (alert view): each of the eight lease rows of MR8 and IR1 gives the installed M2 outcome', async () => {
  const evidence = m => m.within(m.panel('investigation-evidence'), '[data-monitoring-section="comparison"]').length;
  const summary = m => m.within(m.panel('investigation-alert'), '[data-monitoring-field="current_support"]').length;
  const state = (m, panel) => m.within(m.panel(panel), '[data-monitoring-state]')[0]?.getAttribute('data-monitoring-state') ?? null;
  for (const [route, envelope, panel, shown] of [[MR8, SHIFT.assessment, 'investigation-evidence', evidence], [IR1, SHIFT.investigations, 'investigation-alert', summary]]) {
    // Loaded.
    const loaded = await mounted({path: ALERT_VIEW});
    assert.equal(shown(loaded), 1, `${route} loaded`);
    // Withheld.
    const held = await mounted({path: ALERT_VIEW});
    held.server.routes[route] = withheld(envelope);
    await held.revalidate();
    assert.equal(shown(held), 0, `${route} withheld`);
    assert.equal(state(held, panel), 'withheld', `${route} withheld`);
    // Lease ended: a failed revalidation keeps the values until the deadline, then the expired text shows.
    const ended = await mounted({path: ALERT_VIEW});
    ended.server.routes[route] = failure();
    await ended.revalidate();
    assert.equal(shown(ended), 1, `${route} before the deadline`);
    await tick(ended, 15_001);
    assert.equal(shown(ended), 0, `${route} lease ended`);
    assert.equal(state(ended, panel), 'expired', `${route} lease ended`);
    // Failed.
    const failed = await mounted({path: ALERT_VIEW, server: {[route]: failure()}});
    assert.equal(shown(failed), 0, `${route} failed`);
    assert.equal(state(failed, panel), 'unavailable', `${route} failed`);
  }
});

test('E94 (client part): two tabs with equal window choices send equal payloads; different choices send different payloads', async () => {
  const sent = async (detection, baseline) => {
    const m = await mounted({command: answer('assessedSemanticShift')});
    choose(m, detection, baseline);
    await m.click('[data-action="assessSemanticShift"]');
    return m.commands.map(item => item.body.payload);
  };
  const [first, second, other] = [await sent(DETECTION, BASELINE), await sent(DETECTION, BASELINE), await sent(DETECTION, '')];
  assert.deepEqual(first, second);
  assert.deepEqual(other, [{detection_window_id: DETECTION, baseline_window_id: null}]);
  assert.notDeepEqual(first, other);
});

test('AC14: a lost MC8 response offers the resend, which sends the same request ID and body; the owner answers duplicate', async () => {
  let lost = true;
  const m = await mounted({command: () => (lost ? LOST : recorded('assessedSemanticShift', (data, envelope) => {
    data.status = 'duplicate';
    envelope.receipt = {...envelope.receipt, status: 'duplicate'};
  }))});
  choose(m, DETECTION, BASELINE);
  await m.click('[data-action="assessSemanticShift"]');
  assert.equal(m.text('[data-monitoring-panel="semantic-shift"] [data-command-state="uncertain"]'), EN.t('monitoring.command.uncertain'));
  lost = false;
  await m.click('[data-monitoring-panel="semantic-shift"] [data-action="resend"]');
  assert.equal(m.commands.length, 2);
  assert.deepEqual(m.commands[1].body, m.commands[0].body);
  const outcome = monitoringDisplay(MONITORING_DISPLAY.semantic_shift.fields.outcome, 'possible_semantic_shift').text(EN);
  assert.equal(m.text('[data-monitoring-panel="semantic-shift"] [data-monitoring-result="duplicate"]'), EN.t('monitoring.result.assessedBefore', {outcome}));
  assert.ok(m.one('[data-monitoring-panel="semantic-shift"] [data-monitoring-link="open-assessment"]'));
});

test('AC14 focus rows: the shift form code adds no key listener; its controls are native and have no key handler', async () => {
  const types = [], m = await mounted();
  const panel = m.panel('semantic-shift');
  const controls = m.within(panel, 'input').concat(m.within(panel, 'select'), m.within(panel, 'button'));
  assert.deepEqual(controls.map(node => node.tagName), ['INPUT', 'SELECT', 'SELECT', 'BUTTON']);
  for (const node of [panel, ...panel.descendants()]) for (const type of node.listeners.keys()) types.push(`${node.tagName} ${type}`);
  assert.equal(types.some(item => / key(down|up|press)$/.test(item)), false, types.join());
  assert.deepEqual([...new Set(types)].sort(), ['BUTTON click', 'INPUT input', 'SELECT change']);
  // The source: the one keydown listener of M1 is the installed Escape rule of the activation confirmation.
  const source = readFileSync(new URL('../../src/smi_review/static/client/monitoring.mjs', import.meta.url), 'utf8');
  assert.equal(source.match(/addEventListener\('keydown'/g).length, 1);
  const shifted = source.split('\n').filter(line => /shift/i.test(line));
  assert.ok(shifted.length > 20);
  assert.deepEqual(shifted.filter(line => /key(down|up|press)|focus\(/.test(line)), []);
});

test('AC13: the list view shows the MR7 rows with status and reason, each with its link; the topics view links the list', async () => {
  const m = await mounted({path: LIST});
  assert.ok(m.calls.includes('GET /monitoring/assessments?method=semantic_shift'));
  assert.equal(m.text('[data-view-heading]'), EN.t('monitoring.shift.listTitle'));
  assert.ok(m.document.title.startsWith(EN.t('monitoring.shift.listTitle')), m.document.title);
  const rows = m.all('[data-assessment-row]');
  assert.equal(rows.length, 2);
  assert.equal(m.one(`[data-assessment-row="${PAIR}"] [data-monitoring-link="assessment"]`).getAttribute('href'), `${LIST}/${PAIR}`);
  assert.equal(m.text(`[data-assessment-row="${PAIR}"] [data-monitoring-value="status"]`), EN.t('monitoring.status.succeeded'));
  assert.ok(m.one(`[data-assessment-row="${PAIR}"] [data-monitoring-field="reason"]`));
  assert.equal(m.text(`[data-assessment-row="${PAIR}"] [data-monitoring-value="method_version"]`), EN.t(`monitoring.methodVersion.${LIVE_PAGE}`));
  await m.click(`[data-assessment-row="${PAIR}"] [data-action="select-assessment"]`);
  assert.equal(decodeURIComponent(m.place.search), `?assessment=semantic_shift:${PAIR}`);
  assert.equal(m.inspector.querySelectorAll('[data-monitoring-section="sample-detection"]').length, 1);
  const topics = await mounted({path: '/monitoring/topics'});
  assert.equal(topics.one('[data-monitoring-link="history-semantic-shift"]').getAttribute('href'), LIST);
});

test('AC12, AC13: the history chart offers coded_negative_share with the value, the numerator, the denominator and the unit', async () => {
  const page = copy(SHIFT.history), m = await mounted({server: {[HISTORY_READ]: page}});
  await chooseMetric(m, 'coded_negative_share');
  assert.ok(m.calls.includes(`GET ${HISTORY_READ}`));
  const summary = '[data-history-summary]';
  assert.equal(m.text(`${summary} [data-history-fact="value"] [data-history-field="value"]`), EN.t('monitoring.historyValue.percent', {value: '62.5'}));
  assert.equal(m.text(`${summary} [data-history-fact="numerator"] [data-history-field="numerator"]`), '5');
  assert.equal(m.text(`${summary} [data-history-fact="denominator"] [data-history-field="denominator"]`), '8');
  assert.equal(m.text(`${summary} [data-history-field="definition"]`), EN.t('monitoring.historyDefinition.coded_negative_share'));
  assert.equal(m.text(`${summary} [data-history-field="version"]`), EN.t(`monitoring.historyVersion.${LIVE_PAGE}`));
  assert.equal(EN.t('monitoring.historyDefinition.coded_negative_share').includes('No method is installed'), false);
  assert.equal(HISTORY_DEFINITION.coded_negative_share(KO), KO.t('monitoring.historyDefinition.coded_negative_share'));
  assert.ok(Object.hasOwn(HISTORY_MAPS.version, LIVE_PAGE));
  await m.click(`${summary} [data-history-action="assessment"]`);
  assert.equal(decodeURIComponent(m.place.search), `?assessment=semantic_shift:${ID}`);
  assert.equal(m.inspector.querySelectorAll('[data-monitoring-section="sample-detection"]').length, 1);
  // The recorded S21 page keeps its metric list: the metric of a configured owner is one more choice.
  assert.ok(HISTORY.page.data.metrics.some(item => item.metric_key === 'coded_negative_share'));
});

test('E89: each code of each shift owner set has an EN and a KO text, and each client map equals its owner set', () => {
  const sets = {attitudeCode: ['ambiguous', 'negative', 'neutral', 'positive', 'unresolved'], postLanguage: ['en', 'ja', 'ko', 'other', 'undetermined'],
    validationCheck: ['baseline', 'bounds', 'coverage', 'membership', 'spans'], checkState: ['failed', 'not_run', 'passed'],
    shiftState: ['assessed', 'not_assessable', 'not_assessed', 'withheld'], shiftDirection: ['decrease', 'increase', 'none'], windowRole: ['baseline', 'detection'],
    definitionVersion: ['post-attitude-codes-v1', 'post-attitude-prompt-v1', 'shift-output-validator-v1']};
  for (const [name, codes] of Object.entries(sets)) assert.deepEqual(Object.keys(MONITORING_MAPS[name]).sort(), codes, name);
  const keys = ['monitoring.methodName.coded_negative_share_shift', 'monitoring.methodVersion.coded-negative-share-shift-v1', `monitoring.methodVersion.${LIVE_PAGE}`,
    'monitoring.schemaVersion.post-attitude-coding-v1', 'monitoring.reason.semantic_shift_definition_unconfigured', `monitoring.historyVersion.${LIVE_PAGE}`,
    'monitoring.historyDefinition.coded_negative_share', 'monitoring.shift.assess', 'investigation.method.semantic_shift',
    ...['possible_semantic_shift', 'no_shift_signal', 'snapshot_only'].flatMap(code => [`monitoring.outcome.${code}`, `monitoring.statement.decision.${code}`]),
    'monitoring.statement.population.distinct_x_posts_coded', 'monitoring.statement.evidence.coded_counts',
    'monitoring.statement.uncertainty.provisional_coding_not_public_opinion',
    ...['coded_sample_below_minimum', 'coding_unresolved_limit_exceeded', 'language_mix_incomparable', 'coding_output_bounds_invalid', 'coding_member_unknown',
      'coding_member_missing', 'coding_post_conflict', 'coding_span_invalid'].map(code => `monitoring.limitation.${code}`),
    ...['minimum_resolved_posts', 'maximum_unresolved_percent', 'minimum_change_points', 'maximum_language_difference_points'].map(name => `monitoring.shift.definition.${name}`),
    ...Object.entries(sets).flatMap(([name, codes]) => codes.map(code => `monitoring.${name}.${code}`))];
  assert.equal(keys.length, 60);
  for (const key of keys) {
    for (const locale of ['en', 'ko']) assert.ok(typeof catalogs[locale][key] === 'string' && catalogs[locale][key].length, `${locale} ${key}`);
    assert.notEqual(catalogs.ko[key], catalogs.en[key], key);
    const code = key.split('.').at(-1);
    if (code.includes('_') || code.includes('-')) assert.ok(!catalogs.en[key].includes(code) && !catalogs.ko[key].includes(code), `${key} shows its code`);
    assert.equal(/controvers/i.test(catalogs.en[key]) || catalogs.ko[key].includes('논란'), false, key);
  }
  for (const [item, code] of [['population', 'distinct_x_posts_coded'], ['evidence', 'coded_counts'], ['uncertainty', 'provisional_coding_not_public_opinion'],
    ['decision', 'snapshot_only']]) assert.ok(Object.hasOwn(STATEMENT_MAPS[item], code), code);
});

test('AC13, AC15: the fixed texts, the view texts and the shared semantic texts follow the text rules', () => {
  const fixed = {
    'monitoring.shift.provisionalNote': ['The codes and the languages are provisional model output. A human did not verify them. They are not public opinion.',
      '코드와 언어는 모델의 잠정 출력입니다. 사람이 검증하지 않았습니다. 여론이 아닙니다.'],
    'monitoring.shift.languageNote': ['Provisional language label from the model. It is not verified.', '모델이 붙인 잠정 언어 표시입니다. 검증되지 않았습니다.'],
    'monitoring.shift.snapshotNote': ['No baseline was used. This is a snapshot, and no change was assessed.',
      '기준 창을 사용하지 않았습니다. 이 결과는 스냅샷이며 변화는 평가하지 않았습니다.'],
    'monitoring.shift.costNote': ['This action starts one paid model call in your name. With no baseline you get a snapshot only, and it costs one call.',
      '이 작업은 사용자 이름으로 유료 모델 호출을 한 번 시작합니다. 기준 창이 없으면 스냅샷만 제공되며 호출 한 번의 비용이 듭니다.'],
    'monitoring.shift.validationNote': ['A passed check says that the output is complete and that its quotes are exact. It does not say that a code is true or useful.',
      '통과한 검사는 출력이 완전하고 인용이 정확하다는 뜻입니다. 코드가 참이거나 유용하다는 뜻은 아닙니다.'],
    'monitoring.shift.definition.maximum_unresolved_percent': ['Largest percent of ambiguous and unresolved posts', '모호한 게시물과 미해결 게시물의 최대 비율(%)'],
  };
  for (const [key, [en, ko]] of Object.entries(fixed)) assert.deepEqual([catalogs.en[key], catalogs.ko[key]], [en, ko], key);
  const shift = Object.keys(catalogs.en).filter(key => key.startsWith('monitoring.shift.'));
  assert.ok(shift.length > 30, String(shift.length));
  for (const key of shift) {
    const en = catalogs.en[key], ko = catalogs.ko[key];
    assert.notEqual(ko, en, key);
    assert.equal(/controvers/i.test(en) || ko.includes('논란'), false, key);
    // "Public opinion" and "여론" occur only in a sentence that says that the result is not public opinion.
    for (const sentence of en.split(/(?<=\.)\s+/).filter(item => /public opinion/i.test(item))) assert.match(sentence, /not public opinion/i, key);
    for (const sentence of ko.split(/(?<=\.)\s+/).filter(item => item.includes('여론'))) assert.match(sentence, /여론이 아닙니다/, key);
  }
  for (const key of ['monitoring.reason.monitoring_semantic_assessment_not_found', 'monitoring.reason.semantic_request_conflict',
    'monitoring.reason.monitoring_semantic_assessment_limit', 'monitoring.reason.monitoring_semantic_request_limit', 'investigation.reason.monitoring_semantic_alert_not_found']) {
    assert.equal(/controvers/i.test(catalogs.en[key]) || catalogs.ko[key].includes('논란'), false, key);
    assert.match(catalogs.en[key], /semantic/i, key);
    assert.ok(catalogs.ko[key].includes('의미'), key);
  }
  // The controversy views keep their texts and their no-baseline note.
  assert.equal(catalogs.en['monitoring.controversy.noBaseline'], 'No baseline was used, and no change over time was assessed.');
});

test('AC13: every named text shows on its view, in EN and KO', async () => {
  for (const [locale, tr] of [['en', EN], ['ko', KO]]) {
    const detail = await mounted({path: DETAIL, locale}), seen = detail.visible();
    for (const key of ['monitoring.shift.provisionalNote', 'monitoring.shift.languageNote', 'monitoring.shift.validationNote', 'monitoring.shift.assessmentTitle',
      'monitoring.shift.comparison', 'monitoring.shift.baselineSample', 'monitoring.shift.detectionSample', 'monitoring.shift.languageMix',
      'monitoring.shift.validation', 'monitoring.shift.judgments', 'monitoring.shift.usage', 'monitoring.shift.costLink', 'monitoring.shift.model',
      'monitoring.shift.inputs', 'monitoring.shift.configured', 'monitoring.shift.configuredNote', 'monitoring.shift.noSpan',
      'monitoring.shift.baselineShare', 'monitoring.shift.detectionShare', 'monitoring.shift.baselineResolved', 'monitoring.shift.detectionResolved',
      'monitoring.shift.definition.minimum_resolved_posts', 'monitoring.shift.definition.maximum_unresolved_percent', 'monitoring.shift.definition.minimum_change_points',
      'monitoring.shift.definition.maximum_language_difference_points', 'monitoring.shift.note']) assert.ok(seen.includes(tr.t(key)), `${locale} ${key}`);
    const snapshot = await mounted({path: `${LIST}/${SNAPSHOT}`, locale});
    assert.ok(snapshot.visible().includes(tr.t('monitoring.shift.snapshotNote')), locale);
    const lost = await mounted({path: DETAIL, locale, server: {[MR8]: copy(SHIFT.lost)}});
    assert.ok(lost.visible().includes(tr.t('monitoring.shift.withheld')), locale);
    const topic = await mounted({locale});
    for (const key of ['monitoring.shift.title', 'monitoring.shift.costNote', 'monitoring.shift.assess', 'monitoring.shift.detection', 'monitoring.shift.detectionId',
      'monitoring.shift.baseline', 'monitoring.shift.definition.maximum_unresolved_percent', 'monitoring.shift.definitionTitle']) {
      assert.ok(topic.visible().includes(tr.t(key)) || topic.root.textContent.includes(tr.t(key)), `${locale} ${key}`);
    }
    const list = await mounted({path: LIST, locale});
    assert.ok(list.visible().includes(tr.t('monitoring.shift.listTitle')), locale);
    const topics = await mounted({path: '/monitoring/topics', locale});
    assert.ok(topics.visible().includes(tr.t('monitoring.shift.listTitle')), locale);
  }
});

test('Gate lesson 5: each other monitoring.shift text shows on its view, in EN and KO', async () => {
  for (const [locale, tr] of [['en', EN], ['ko', KO]]) {
    const detail = await mounted({path: DETAIL, locale}), text = detail.root.textContent;
    for (const key of ['monitoring.shift.judgmentWindow', 'monitoring.shift.modelReady']) assert.ok(text.includes(tr.t(key)), `${locale} ${key}`);
    const captures = detail.all('[data-monitoring-link="judgment-capture"]');
    assert.equal(captures.length, 20);
    assert.equal(captures[0].textContent, tr.t('monitoring.shift.sourceCapture', {id: E1.judgments[0].native_id}));
    assert.equal(detail.one('[data-monitoring-note="truncated"]'), null);
    const cut = await mounted({path: DETAIL, locale, server: {[MR8]: copy({...SHIFT.assessment, data: {...copy(E1), judgments: E1.judgments.slice(0, 3),
      judgment_count: 20, judgments_truncated: true}})}});
    assert.equal(cut.all('[data-judgment]').length, 3);
    assert.equal(cut.text('[data-monitoring-note="truncated"]'), tr.t('monitoring.shift.judgmentsTruncated', {shown: 3, total: '20'}));
    const none = await mounted({path: DETAIL, locale, server: {[MR8]: copy({...SHIFT.assessment, data: {...copy(E1), limitations: []}})}});
    assert.ok(none.text('[data-monitoring-section="limitations"]').includes(tr.t('monitoring.shift.noLimitation')), locale);
    const topic = await mounted({locale, command: answer('assessedSemanticShift')});
    choose(topic, DETECTION, BASELINE);
    await topic.click('[data-action="assessSemanticShift"]');
    assert.equal(topic.text('[data-monitoring-panel="semantic-shift"] [data-monitoring-link="open-assessment"]'), tr.t('monitoring.shift.openAssessment'));
  }
});

test('E111: each stored reason of CONTROVERSY_REASONS shows its text in the detail and list views; a cost code outside the set shows the fallback', async () => {
  const reasons = ['awaiting_final_measurement', 'collection_incomplete', 'collection_saturated', 'cost_accounting_period_inactive',
    'cost_admission_conflict', 'cost_allowance_exhausted', 'cost_ceiling_scope_mismatch', 'cost_control_missing', 'cost_coverage_unavailable',
    'cost_currency_mismatch', 'cost_measurement_basis_mismatch', 'cost_measurement_conflict', 'cost_measurement_outside_period',
    'cost_meter_failure_already_recovered', 'cost_meter_failure_unreconciled', 'cost_meter_recovery_conflict', 'cost_operation_already_executed',
    'cost_operation_conflict', 'cost_operation_in_flight_or_uncertain', 'cost_operation_not_found', 'cost_rate_version_mismatch',
    'cost_reconciliation_conflict', 'cost_reconciliation_target_not_outstanding', 'cost_route_conflict', 'cost_scope_conflict',
    'cost_scope_not_found', 'cost_scope_not_metered', 'cost_scope_paused', 'cost_task_attempt_required', 'cost_task_attribution_not_found',
    'cost_task_resolver_unconfigured', 'forecast_scope_has_meter', 'invalid_cost_assumptions', 'invalid_cost_classification',
    'invalid_cost_currency', 'invalid_cost_decimal', 'invalid_cost_evidence_id', 'invalid_cost_final_outcome', 'invalid_cost_measurement_basis',
    'invalid_cost_measurement_id', 'invalid_cost_method', 'invalid_cost_pause', 'invalid_cost_period', 'invalid_cost_provenance',
    'invalid_cost_provider', 'invalid_cost_rate_version', 'invalid_cost_reason', 'invalid_cost_reconciliation_id',
    'invalid_cost_reconciliation_targets', 'invalid_cost_reconciliation_time', 'invalid_cost_recovery_id', 'invalid_cost_recovery_targets',
    'invalid_cost_recovery_time', 'invalid_cost_request_id', 'invalid_cost_scope_id', 'invalid_cost_service', 'invalid_cost_time',
    'invalid_cost_uncertainty', 'invalid_cost_unit', 'invalid_dispatch_guard_reason', 'model_bounds_invalid', 'model_configuration_invalid',
    'model_credential_unavailable', 'model_execution_mode_invalid', 'model_input_capture_limit_exceeded', 'model_live_disabled',
    'model_measurement_policy_unavailable', 'model_output_invalid_or_unsupported', 'model_rate_classification_unavailable', 'model_rates_invalid',
    'model_request_bound_exceeded', 'model_response_bound_exceeded', 'model_response_incomplete', 'model_route_unavailable',
    'model_transport_classification_mismatch', 'model_transport_outcome_unknown', 'model_usage_invalid', 'model_verified_bounds_unavailable',
    'no_recent_text', 'provider_report_required', 'provider_service_bound_or_meter_violated', 'semantic_context_bound_exceeded',
    'semantic_input_support_changed', 'semantic_support_changed_before_dispatch', 'source_support_unavailable', 'synthetic_service_bound_violated',
    'unsupported_cost_route_contract'];
  assert.equal(reasons.length, 87);
  assert.deepEqual(Object.keys(MONITORING_MAPS.storedReason).filter(code => reasons.includes(code)).sort(), reasons);
  for (const reason of reasons) {
    const m = await mounted({path: DETAIL, server: {[MR8]: copy({...SHIFT.assessment, data: {...copy(E1), reason}})}});
    assert.equal(m.text('[data-monitoring-field="reason"] [data-monitoring-value="reason"]'), EN.t(`monitoring.storedReason.${reason}`), reason);
    assert.notEqual(KO.t(`monitoring.storedReason.${reason}`), EN.t(`monitoring.storedReason.${reason}`), reason);
  }
  const list = await mounted({path: LIST, server: {'/monitoring/assessments?method=semantic_shift': (() => {
    const value = recorded('historySemanticShift');
    value.data.assessments = value.data.assessments.map(row => ({...row, reason: 'cost_scope_paused'}));
    return value;
  })()}});
  const cells = list.all('[data-assessment-row] [data-monitoring-field="reason"] [data-monitoring-value="reason"]');
  assert.equal(cells.length, 2);
  for (const cell of cells) assert.equal(cell.textContent, EN.t('monitoring.storedReason.cost_scope_paused'));
  for (const [locale, tr] of [['en', EN], ['ko', KO]]) {
    const m = await mounted({path: DETAIL, locale, server: {[MR8]: copy({...SHIFT.assessment, data: {...copy(E1), reason: 'cost_code_outside_the_set'}})}});
    assert.equal(m.text('[data-monitoring-field="reason"] [data-monitoring-value="reason"]'), tr.t('monitoring.value.unknown'), locale);
    assert.equal(m.visible().includes('cost_code_outside_the_set'), false, locale);
  }
});

test('E90: an unknown limitation, judgment code and status show the installed fallback and no raw code, number or JSON', async () => {
  for (const [locale, tr] of [['en', EN], ['ko', KO]]) {
    const m = await mounted({path: DETAIL, locale, server: {[MR8]: copy({...SHIFT.assessment, data: {...copy(E1), status: 'zzz_status',
      limitations: [...E1.limitations, 'zzz_limitation'], judgments: E1.judgments.map((item, index) => (index === 0 ? {...item, code: 'zzz_code'} : item))}})}});
    const unknown = tr.t('monitoring.value.unknown');
    assert.equal(m.text('[data-monitoring-field="status"] [data-monitoring-value="status"]'), unknown);
    assert.equal(m.all('[data-monitoring-limitations] li').at(-1).textContent, unknown);
    assert.equal(m.within(m.all('[data-judgment]')[0], '[data-monitoring-value="code"]')[0].textContent, unknown);
    assert.equal(m.visible().includes('zzz_'), false, locale);
    assert.equal(m.visible().includes('{'), false, locale);
  }
});
