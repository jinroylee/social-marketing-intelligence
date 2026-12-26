/** The engagement views of M1 (S23 AC11, AC12, AC13, AC16): the real client modules over the stub server of `monitoring-harness.mjs`.
 * The MR1, MR7, MR8 and MC7 stubs are the recorded real responses of `monitoring-values.mjs` (E107); a test changes only a copy. The
 * MR10 page of `matched_age_likes` is the recorded S21 page with the metric and the points of a configured engagement owner. The element
 * stub is not a browser: these tests prove the requests, the element contract, the texts and the listeners. */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';

import {catalogs} from '../../src/smi_review/static/client/catalogs.mjs';
import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import {readAddress, readMonitoringSelection} from '../../src/smi_review/static/client/monitoring.mjs';
import {METHOD_STATES, MONITORING_DISPLAY, MONITORING_MAPS, STATEMENT_MAPS, monitoringDisplay} from '../../src/smi_review/static/client/monitoring-display.mjs';
import {HISTORY_DEFINITION, HISTORY_MAPS} from '../../src/smi_review/static/client/monitoring-history-display.mjs';
import {HISTORY} from './monitoring-history-values.mjs';
import {LOST, copy, failure, recorded, setup} from './monitoring-harness.mjs';
import {RECORDED} from './monitoring-values.mjs';

const EN = createI18n(undefined, 'en'), KO = createI18n(undefined, 'ko');
const TOPIC = '/monitoring/topics/cushion';
const ID = RECORDED.engagement.data.assessment_id;
const DETAIL = `/monitoring/engagement-assessments/${ID}`, MR8 = `/monitoring/assessments/engagement/${ID}`, MC7 = '/monitoring/assessments/engagement';
const {detection: DETECTION, baseline: BASELINE} = Object.fromEntries(Object.entries(RECORDED.engagement.data.windows).map(([name, row]) => [name, row.window_id]));
const READY = RECORDED.topicsEngagement.data.methods.engagement;
const LIVE_PAGE = 'matched-age-engagement-live-page-v1';
const HISTORY_READ = `${TOPIC}/history?metric=matched_age_likes&limit=12`;

/** MR2 of the recorded topic with the ready method of the recorded MR1, and the action `assess_engagement` when `offered`. */
const readyTopic = ({offered = true, state = READY} = {}) => recorded('topic', (data, envelope) => {
  data.methods.engagement = copy(state);
  if (offered) envelope.allowed_actions.splice(envelope.allowed_actions.indexOf('assess_volume') + 1, 0, 'assess_engagement');
});
const routes = () => ({'/monitoring/topics': recorded('topicsEngagement'), [TOPIC]: readyTopic(), [MR8]: recorded('engagement'),
  '/monitoring/assessments?method=engagement': recorded('historyEngagement'),
  '/monitoring/assessments?method=engagement&topic=cushion': recorded('historyEngagement', data => { data.topic_key = 'cushion'; })});
const mounted = async (options = {}) => { const m = setup({...options, server: {...routes(), ...options.server}}); await m.settle(); return m; };
const answer = name => () => recorded(name);
const inside = (m, panel, selector) => (m.panel(panel) === null ? [] : m.within(m.panel(panel), selector).filter(m.shown));
const field = (m, panel, name) => inside(m, panel, `[data-monitoring-value="${name}"]`).map(node => node.textContent);
const choose = (m, detection, baseline = null) => {
  m.type('[name="engagement_detection_window_id"]', detection);
  if (baseline !== null) m.type('[name="engagement_baseline_window_id"]', baseline);
};
/** The recorded MR10 page with the metric `matched_age_likes` of LIVE_PAGE and one point of a configured owner on each window. */
const likesPage = (change = () => {}) => {
  const value = copy(HISTORY.page), data = value.data, metric = {metric_key: 'matched_age_likes', version: LIVE_PAGE, unit: 'likes', state: 'available', reason: null};
  data.metric = metric;
  data.metrics = data.metrics.map(item => (item.metric_key === 'matched_age_likes' ? copy(metric) : item));
  for (const row of data.intervals.filter(item => item.point !== null)) {
    row.point = {value: 30, unit: 'likes', bound: 'exact', numerator: null, denominator: 3, support_ids: [...RECORDED.engagement.data.comparison.detection.support_ids],
      measurement_age_seconds: 5400, reason: null, assessment_id: ID,
      comparison: {state: 'available', outcome: 'significant_change', assessment_id: ID, baseline_window_id: BASELINE}, method_version: LIVE_PAGE};
  }
  change(data);
  return value;
};
const latest = page => page.data.intervals.find(row => row.window_id === page.data.latest_window_id);
async function chooseMetric(m, metric) {
  const node = m.one('[data-history-metric]');
  node.focus();
  node.value = metric;
  node.dispatchEvent(new Event('change'));
  await m.settle();
}

test('E95, AC11: the engagement addresses give their views; a malformed ID shows not found and sends no request', async () => {
  assert.deepEqual(readAddress('/monitoring/engagement-assessments'), {view: 'assessments', method: 'engagement'});
  assert.deepEqual(readAddress(DETAIL), {view: 'assessment', method: 'engagement', id: ID});
  assert.deepEqual(readMonitoringSelection(`?assessment=engagement:${ID}`), {kind: 'assessment', method: 'engagement', id: ID});
  for (const bad of ['not-a-uuid', ID.toUpperCase(), `${ID}0`, '%E0%A4%A']) {
    // A segment that does not decode gives no address segment at all, so it is the not-found topic view.
    if (bad !== '%E0%A4%A') assert.deepEqual(readAddress(`/monitoring/engagement-assessments/${bad}`), {view: 'assessment', method: 'engagement', id: null}, bad);
    const m = await mounted({path: `/monitoring/engagement-assessments/${bad}`});
    assert.equal(m.text('[data-monitoring-state="missing"]'), EN.t('monitoring.notFound'), bad);
    assert.deepEqual(m.calls, [], bad);
  }
  // A well-formed ID that the server does not know is the not-found answer of MR8.
  const unknown = '00000000-0000-4000-8000-000000000000', m = await mounted({path: `/monitoring/engagement-assessments/${unknown}`});
  assert.ok(m.calls.includes(`GET /monitoring/assessments/engagement/${unknown}`));
  assert.equal(m.text('[data-monitoring-state="missing"]'), EN.t('monitoring.notFound'));
});

test('E107: the stubs of MR1, MR7, MR8 and MC7 are the recorded real responses, with their keys, list shapes and types', () => {
  const keys = value => Object.keys(value).sort();
  assert.deepEqual(keys(READY), ['definition', 'reason', 'state', 'version']);
  assert.deepEqual(keys(READY.definition), ['age_tolerance_seconds', 'indexing_delay_seconds', 'metric', 'minimum_increase', 'minimum_ratio', 'minimum_sample_posts',
    'missing_value_policy', 'platform', 'reference_age_seconds', 'statistic', 'unit']);
  assert.equal(RECORDED.topic.data.methods.engagement.state, 'unconfigured');
  assert.equal(RECORDED.topic.data.methods.engagement.definition, null);
  assert.deepEqual(keys(RECORDED.assessedEngagement.receipt), ['activation_id', 'alert_id', 'assessment_id', 'outcome', 'status', 'topic_key', 'version', 'window_id']);
  assert.equal(RECORDED.historyEngagement.data.method, 'engagement');
  assert.equal(RECORDED.historyEngagement.data.assessments.length, 1);
  const body = RECORDED.engagement.data;
  assert.deepEqual(keys(body.comparison), ['age_basis', 'baseline', 'detection', 'increase', 'label', 'metric', 'ratio', 'statistic', 'unit']);
  for (const side of ['baseline', 'detection']) {
    assert.deepEqual(keys(body.comparison[side]), ['median_age_seconds', 'missing', 'out_of_band', 'sample', 'support_ids', 'value']);
    assert.equal(body.comparison[side].support_ids.length, body.comparison[side].sample);
  }
  assert.equal(RECORDED.engagementLost.data.comparison, null);
  // The harness gives a copy of the recorded envelope, so a stub is the recorded response.
  for (const [route, name] of [['/monitoring/topics', 'topicsEngagement'], [MR8, 'engagement'], ['/monitoring/assessments?method=engagement', 'historyEngagement']]) {
    assert.deepEqual(routes()[route], RECORDED[name], route);
  }
  assert.deepEqual(answer('assessedEngagement')(), RECORDED.assessedEngagement);
});

test('AC11, E158 outcome 1: the topic view offers the engagement form only when the method is ready and MR2 offers assess_engagement', async () => {
  const unconfigured = await mounted({server: {[TOPIC]: recorded('topic')}});
  assert.equal(unconfigured.panel('engagement'), null);
  assert.equal(unconfigured.one('[data-action="assessEngagement"]'), null);
  // The topic view reads no engagement history: the topic reads stay those of S20 and S21.
  assert.equal(unconfigured.calls.some(call => call.includes('method=engagement')), false);
  const ready = await mounted();
  assert.ok(ready.panel('engagement'));
  assert.equal(ready.text('[data-monitoring-panel="engagement"] h2'), EN.t('monitoring.engagement.title'));
  assert.ok(inside(ready, 'engagement', '[data-monitoring-section="definition"]').length);
  choose(ready, DETECTION);
  assert.equal(ready.one('[data-action="assessEngagement"]').disabled, false);
  const withheld = await mounted({server: {[TOPIC]: readyTopic({offered: false})}});
  assert.ok(withheld.panel('engagement'));
  assert.equal(withheld.text('[data-monitoring-panel="engagement"] [data-monitoring-note="unavailable"]'), EN.t('monitoring.engagement.unavailable'));
  assert.equal(withheld.one('[data-action="assessEngagement"]'), null);
  const offeredOnly = await mounted({server: {[TOPIC]: readyTopic({state: RECORDED.topic.data.methods.engagement})}});
  assert.equal(offeredOnly.panel('engagement'), null);
  const ko = await mounted({locale: 'ko'});
  assert.equal(ko.text('[data-monitoring-panel="engagement"] h2'), KO.t('monitoring.engagement.title'));
});

test('E158 outcome 2: a submitted pair sends MC7 with both windows and opens the detail view with both samples, the label and the limitations', async () => {
  const m = await mounted({command: answer('assessedEngagement')});
  choose(m, DETECTION, BASELINE);
  await m.click('[data-action="assessEngagement"]');
  assert.equal(m.commands.length, 1);
  assert.equal(m.commands[0].path, MC7);
  assert.deepEqual(m.commands[0].body.payload, {detection_window_id: DETECTION, baseline_window_id: BASELINE});
  assert.deepEqual(Object.keys(m.commands[0].body), ['request_id', 'payload']);
  const outcome = monitoringDisplay(MONITORING_DISPLAY.engagement.fields.outcome, 'significant_change').text(EN);
  assert.equal(m.live().textContent, EN.t('monitoring.result.assessed', {outcome}));
  await m.click('[data-monitoring-panel="engagement"] [data-monitoring-link="open-assessment"]');
  assert.equal(m.place.pathname, DETAIL);
  assert.equal(m.text('[data-monitoring-title="assessment"]'), EN.t('monitoring.assessment.engagementTitle'));
  for (const side of ['baseline', 'detection']) assert.ok(inside(m, 'assessment', `[data-monitoring-section="sample-${side}"]`).length, side);
  assert.deepEqual(field(m, 'assessment', 'label'), [EN.t('monitoring.engagementLabel.young_age')]);
  assert.equal(m.text('[data-monitoring-section="limitations"] [data-monitoring-note="no-limitation"]'), EN.t('monitoring.engagement.noLimitation'));
});

test('E104 (client part): two tabs with equal window choices send equal payloads; different choices send different payloads', async () => {
  const sent = async (detection, baseline) => {
    const m = await mounted({command: answer('assessedEngagement')});
    choose(m, detection, baseline);
    await m.click('[data-action="assessEngagement"]');
    return m.commands.map(item => item.body.payload);
  };
  const [first, second, other] = [await sent(DETECTION, BASELINE), await sent(DETECTION, BASELINE), await sent(DETECTION, '')];
  assert.deepEqual(first, second);
  assert.deepEqual(other, [{detection_window_id: DETECTION, baseline_window_id: null}]);
  assert.notDeepEqual(first, other);
});

test('AC11: the detail view shows the outcome, both windows with their evidence, both samples, the label, the limitations and the result statement', async () => {
  const m = await mounted({path: DETAIL});
  assert.deepEqual(new Set(m.calls), new Set([`GET ${MR8}`, 'GET /monitoring/topics']));
  const comparison = RECORDED.engagement.data.comparison;
  for (const side of ['baseline', 'detection']) {
    const section = `[data-monitoring-section="sample-${side}"]`, values = name => m.text(`${section} [data-monitoring-value="${name}"]`);
    for (const name of ['value', 'sample', 'missing', 'out_of_band', 'median_age_seconds']) assert.equal(values(name), String(comparison[side][name]), `${side} ${name}`);
    const links = m.all(`${section} [data-monitoring-link="support-capture"]`);
    assert.deepEqual(links.map(node => node.getAttribute('href')), comparison[side].support_ids.map(id => `/monitoring/observations/${id}`));
  }
  assert.equal(m.text('[data-monitoring-section="comparison"] [data-monitoring-value="increase"]'), '27');
  assert.equal(m.text('[data-monitoring-section="comparison"] [data-monitoring-value="ratio"]'), '10');
  assert.equal(m.text('[data-monitoring-section="comparison"] [data-monitoring-value="age_basis"]'), EN.t('monitoring.ageBasis.receipt_upper_bound'));
  assert.equal(m.text('[data-monitoring-note="young-age"]'), EN.t('monitoring.engagement.youngAgeNote'));
  assert.equal(field(m, 'assessment', 'outcome')[0], EN.t('monitoring.outcome.significant_change'));
  for (const name of ['baseline', 'detection']) {
    assert.ok(m.one(`[data-monitoring-section="window-${name}"] [data-action="select-window"]`), name);
    assert.ok(m.one(`[data-monitoring-section="window-${name}"] [data-monitoring-value="sample_kind"]`), name);
  }
  const items = m.all('[data-statement-item]');
  assert.equal(items.length, 10);
  const code = name => m.one(`[data-statement-item="${name}"] [data-statement-code]`).getAttribute('data-value');
  assert.equal(code('population'), 'distinct_x_posts_in_age_band');
  assert.equal(code('evidence'), 'counts_exact');
  assert.equal(code('uncertainty'), 'sample_not_population');
  assert.equal(code('freshness'), 'receipt_upper_bound');
  assert.equal(m.text('[data-statement-item="population"] [data-monitoring-value="reference_age_seconds"]'), '9000');
  assert.equal(m.all('[data-statement-item="evidence"] [data-monitoring-field]').length, 6);
  assert.equal(m.text('[data-statement-item="freshness"] [data-monitoring-value="age_basis"]'), EN.t('monitoring.ageBasis.receipt_upper_bound'));
  assert.ok(m.one('[data-monitoring-section="method"] [data-monitoring-group="definition"]'));
  // AC11, Q8: no investigation section and no link to an M2 alert view.
  assert.equal(m.one('[data-monitoring-link="investigate"]'), null);
  assert.equal(m.root.textContent.includes(EN.t('monitoring.alert.investigateLink')), false);
  // AC12: the source-free method configuration of MR1.
  assert.equal(m.text('[data-monitoring-section="configured"] [data-monitoring-value="state"]'), EN.t('monitoring.methodState.ready'));
  assert.equal(m.document.title.startsWith(EN.t('monitoring.title.engagementAssessment')), true);
});

test('AC11: the engagement list view shows the MR7 engagement rows, each with its link to the detail view', async () => {
  const m = await mounted({path: '/monitoring/engagement-assessments'});
  assert.ok(m.calls.includes('GET /monitoring/assessments?method=engagement'));
  assert.equal(m.text('[data-view-heading]'), EN.t('monitoring.assessments.engagementTitle'));
  assert.ok(m.document.title.startsWith(EN.t('monitoring.title.engagement')), m.document.title);
  const rows = m.all(`[data-assessment-row="${ID}"]`);
  assert.equal(rows.length, 1);
  assert.equal(m.one(`[data-assessment-row="${ID}"] [data-monitoring-link="assessment"]`).getAttribute('href'), DETAIL);
  assert.equal(m.text(`[data-assessment-row="${ID}"] [data-monitoring-value="method_version"]`), EN.t(`monitoring.methodVersion.${LIVE_PAGE}`));
  assert.equal(m.text(`[data-assessment-row="${ID}"] [data-monitoring-note="no-limitation"]`), EN.t('monitoring.engagement.noLimitation'));
  await m.click(`[data-assessment-row="${ID}"] [data-action="select-assessment"]`);
  assert.equal(decodeURIComponent(m.place.search), `?assessment=engagement:${ID}`);
  assert.equal(m.inspector.querySelectorAll('[data-monitoring-section="sample-detection"]').length, 1);
  const topics = await mounted({path: '/monitoring/topics'});
  assert.equal(topics.one('[data-monitoring-link="history-engagement"]').getAttribute('href'), '/monitoring/engagement-assessments');
});

test('E85, E84 (screen), E105, E158 outcome 3: a withdrawn capture changes the open detail view to the withheld comparison without a reload', async () => {
  const m = await mounted({path: DETAIL}), panel = m.panel('assessment');
  assert.ok(m.one('[data-monitoring-section="sample-detection"]'));
  m.server.routes[MR8] = recorded('engagementLost');
  await m.revalidate();
  assert.equal(m.panel('assessment'), panel);
  assert.equal(m.place.pathname, DETAIL);
  assert.equal(m.one('[data-monitoring-section="comparison"]'), null);
  assert.equal(m.text('[data-monitoring-note="no-claim"]'), EN.t('monitoring.engagement.withheld'));
  assert.equal(field(m, 'assessment', 'current_support')[0], EN.t('monitoring.currentSupport.unavailable'));
  assert.equal(field(m, 'assessment', 'outcome')[0], EN.t('monitoring.outcome.significant_change'));
  assert.ok(m.text('[data-monitoring-section="limitations"]').includes(EN.t('monitoring.limitation.source_support_unavailable')));
  assert.equal(m.one('[data-statement-item="evidence"] [data-statement-code]').getAttribute('data-value'), 'counts_unavailable');
  // The source-free placeholder holds no capture ID of the withdrawn sample.
  for (const id of RECORDED.engagement.data.comparison.detection.support_ids) assert.equal(m.root.textContent.includes(id), false, id);
});

test('E105: a policy withdrawal while assessEngagement is pending: the response ends the pending state, and the detail shows the withheld comparison', async () => {
  const m = await mounted({command: answer('assessedEngagement'), server: {[MR8]: recorded('engagementLost')}});
  choose(m, DETECTION);
  const held = m.hold(MC7);
  m.press(m.one('[data-action="assessEngagement"]'));
  await m.settle();
  assert.equal(m.text('[data-monitoring-panel="engagement"] [data-command-state="pending"]'), EN.t('monitoring.command.pending'));
  held.resolve();
  await m.settle();
  assert.equal(m.one('[data-monitoring-panel="engagement"] [data-command-state="pending"]'), null);
  await m.click('[data-monitoring-panel="engagement"] [data-monitoring-link="open-assessment"]');
  assert.equal(m.text('[data-monitoring-note="no-claim"]'), EN.t('monitoring.engagement.withheld'));
});

test('E101: a pending assessEngagement stays across a language change, and its text changes language', async () => {
  const m = await mounted({command: answer('assessedEngagement')});
  choose(m, DETECTION);
  const held = m.hold(MC7);
  m.press(m.one('[data-action="assessEngagement"]'));
  await m.settle();
  const pending = '[data-monitoring-panel="engagement"] [data-command-state="pending"]';
  assert.equal(m.text(pending), EN.t('monitoring.command.pending'));
  m.translator.set('ko');
  await m.settle();
  assert.equal(m.text(pending), KO.t('monitoring.command.pending'));
  assert.equal(m.text('[data-monitoring-panel="engagement"] h2'), KO.t('monitoring.engagement.title'));
  assert.equal(m.commands.length, 1);
  held.resolve();
  await m.settle();
  assert.equal(m.one(pending), null);
  assert.equal(m.commands.length, 1);
});

test('E102: a lost assessEngagement response offers the resend, which sends the same request ID and body; the receipt is duplicate or assessed', async () => {
  for (const status of ['assessed', 'duplicate']) {
    let lost = true;
    const m = await mounted({command: () => (lost ? LOST : recorded('assessedEngagement', (data, envelope) => {
      data.status = status;
      envelope.receipt = {...envelope.receipt, status};
    }))});
    choose(m, DETECTION, BASELINE);
    await m.click('[data-action="assessEngagement"]');
    assert.equal(m.text('[data-monitoring-panel="engagement"] [data-command-state="uncertain"]'), EN.t('monitoring.command.uncertain'), status);
    lost = false;
    await m.click('[data-monitoring-panel="engagement"] [data-action="resend"]');
    assert.equal(m.commands.length, 2);
    assert.deepEqual(m.commands[1].body, m.commands[0].body, status);
    assert.ok(m.one('[data-monitoring-panel="engagement"] [data-monitoring-link="open-assessment"]'), status);
  }
});

test('E103: a refusal of assessEngagement shows its reason until the marketer edits a window choice', async () => {
  for (const name of ['engagement_detection_window_id', 'engagement_baseline_window_id']) {
    const m = await mounted({command: answer('refused')});
    choose(m, DETECTION);
    await m.click('[data-action="assessEngagement"]');
    const shown = '[data-monitoring-panel="engagement"] [data-monitoring-result="refused"]';
    assert.ok(m.one(shown), name);
    assert.ok(m.text(shown).includes(EN.t('monitoring.reason.invalid_recent_x_window')), name);
    // R12: the inputs stay after the refusal.
    assert.equal(m.one('[name="engagement_detection_window_id"]').value, DETECTION);
    m.type(`[name="${name}"]`, name === 'engagement_baseline_window_id' ? BASELINE : `${DETECTION.slice(0, -1)}0`);
    await m.settle();
    assert.equal(m.one(shown), null, name);
  }
  // An edit of another form keeps the refusal of the engagement form.
  const m = await mounted({command: answer('refused')});
  choose(m, DETECTION);
  await m.click('[data-action="assessEngagement"]');
  m.type('[name="detection_window_id"]', DETECTION);
  await m.settle();
  assert.ok(m.one('[data-monitoring-panel="engagement"] [data-monitoring-result="refused"]'));
});

test('E156: the engagement form code adds no keydown listener; its controls are native and have no key handler (focus table of 0 rows)', async () => {
  const types = [], m = await mounted();
  const panel = m.panel('engagement');
  const controls = m.within(panel, 'input').concat(m.within(panel, 'select'), m.within(panel, 'button'));
  assert.ok(controls.length >= 4);
  for (const node of [panel, ...panel.descendants()]) for (const type of node.listeners.keys()) types.push(`${node.tagName} ${type}`);
  assert.equal(types.some(item => item.endsWith(' keydown') || item.endsWith(' keyup') || item.endsWith(' keypress')), false, types.join());
  assert.deepEqual([...new Set(types)].sort(), ['BUTTON click', 'INPUT input', 'SELECT change']);
  // The source: the one keydown listener of M1 is the installed Escape rule of the activation confirmation.
  const source = readFileSync(new URL('../../src/smi_review/static/client/monitoring.mjs', import.meta.url), 'utf8');
  assert.equal(source.match(/addEventListener\('keydown'/g).length, 1);
  const engaged = source.split('\n').filter(line => /engag/i.test(line));
  assert.ok(engaged.length > 20);
  assert.deepEqual(engaged.filter(line => /key(down|up|press)|focus\(/.test(line)), []);
});

test('E157: each of the six lease rows of the detail view gives the installed M1 outcome', async () => {
  const comparison = m => m.one('[data-monitoring-section="comparison"]');
  const configured = m => m.one('[data-monitoring-section="configured"]');
  // MR8 loaded: the values show inside the lease of their read.
  const loaded = await mounted({path: DETAIL});
  assert.ok(comparison(loaded));
  // MR8 withheld: the whole assessment leaves and the withheld text shows with retry.
  const withheld = await mounted({path: DETAIL});
  withheld.server.routes[MR8] = {...recorded('engagement'), content_state: 'withheld', display_valid_until: null, frontier: null, data: {}};
  await withheld.revalidate();
  assert.equal(comparison(withheld), null);
  assert.equal(withheld.text('[data-monitoring-panel="assessment"] [data-monitoring-state="withheld"]'), EN.t('monitoring.view.withheld'));
  assert.ok(withheld.one('[data-monitoring-panel="assessment"] [data-action="retry"]'));
  // MR8 lease ended: a failed revalidation keeps the values until the deadline, then the expired text shows.
  const ended = await mounted({path: DETAIL});
  ended.server.routes[MR8] = failure();
  await ended.revalidate();
  assert.ok(comparison(ended));
  await ended.time.tick(15_001);
  await ended.settle();
  assert.equal(comparison(ended), null);
  assert.equal(ended.text('[data-monitoring-panel="assessment"] [data-monitoring-state="expired"]'), EN.t('monitoring.view.expired'));
  // MR8 failed: the first read fails; the unavailable text with retry shows, and retry reads again.
  const failed = await mounted({path: DETAIL, server: {[MR8]: failure()}});
  assert.equal(failed.text('[data-monitoring-panel="assessment"] [data-monitoring-state="unavailable"]'), EN.t('monitoring.view.unavailable'));
  failed.server.routes[MR8] = recorded('engagement');
  await failed.click('[data-monitoring-panel="assessment"] [data-action="retry"]');
  assert.ok(comparison(failed));
  // MR1 loaded: the source-free configuration shows beside the assessment.
  assert.ok(configured(loaded));
  assert.equal(loaded.text('[data-monitoring-section="configured"] [data-monitoring-value="state"]'), EN.t('monitoring.methodState.ready'));
  // MR1 failed: only the configuration section shows the unavailable text; the assessment stays.
  const noTopics = await mounted({path: DETAIL, server: {'/monitoring/topics': failure()}});
  assert.ok(comparison(noTopics));
  assert.equal(noTopics.text('[data-monitoring-section="configured"] [data-monitoring-state="unavailable"]'), EN.t('monitoring.view.unavailable'));
});

test('E158 outcome 4, AC11: the history chart offers matched_age_likes with the value, the unit, the sample and the age; a young-age point says so', async () => {
  const page = likesPage(), m = await mounted({server: {[HISTORY_READ]: page}});
  await chooseMetric(m, 'matched_age_likes');
  assert.ok(m.calls.includes(`GET ${HISTORY_READ}`));
  const summary = '[data-history-summary]', row = latest(page);
  assert.equal(m.text(`${summary} [data-history-fact="value"] [data-history-field="value"]`), EN.t('monitoring.historyValue.likes', {value: '30'}));
  assert.equal(m.text(`${summary} [data-history-fact="denominator"] [data-history-field="denominator"]`), '3');
  assert.equal(m.one(`${summary} [data-history-field="sample"]`).getAttribute('data-value'), row.sample_kind);
  assert.ok(m.text(`${summary} [data-history-field="age"]`).startsWith(EN.t('monitoring.historyValue.atMost', {age: ''}).trim()));
  assert.equal(m.text(`${summary} [data-history-note="young-age"]`), EN.t('monitoring.historySummary.youngAge'));
  assert.equal(m.text(`${summary} [data-history-field="definition"]`), EN.t('monitoring.historyDefinition.matched_age_likes'));
  assert.equal(m.text(`${summary} [data-history-field="version"]`), EN.t(`monitoring.historyVersion.${LIVE_PAGE}`));
  await m.click(`${summary} [data-history-action="assessment"]`);
  assert.equal(decodeURIComponent(m.place.search), `?assessment=engagement:${ID}`);
  assert.equal(m.inspector.querySelectorAll('[data-monitoring-section="sample-detection"]').length, 1);
  // A point of a fixture sample has a measured age: it has no young-age note.
  const fixture = likesPage(data => { latest({data}).sample_kind = 'fixture_sample'; }), other = await mounted({server: {[HISTORY_READ]: fixture}});
  await chooseMetric(other, 'matched_age_likes');
  assert.equal(other.one(`${summary} [data-history-note="young-age"]`), null);
  const ko = await mounted({locale: 'ko', server: {[HISTORY_READ]: likesPage()}});
  await chooseMetric(ko, 'matched_age_likes');
  assert.equal(ko.text(`${summary} [data-history-note="young-age"]`), KO.t('monitoring.historySummary.youngAge'));
});

test('E98: a likes point with value null and no reason shows the unreadable text and no number in the chart, the summary and the table', async () => {
  const unreadable = EN.t('monitoring.value.unreadable');
  for (const [reason, expected] of [[null, unreadable], ['zzz_unknown', null]]) {
    const page = likesPage(data => Object.assign(latest({data}).point, {value: null, reason}));
    const m = await mounted({server: {[HISTORY_READ]: page}});
    await chooseMetric(m, 'matched_age_likes');
    const id = page.data.latest_window_id, key = `window:${id}`;
    const summaryValue = m.text('[data-history-summary] [data-history-fact="value"] [data-history-field="value"]');
    const tableRow = m.all('[data-history-row]').find(node => node.getAttribute('data-history-row') === key);
    const tableValue = tableRow.querySelector('[data-history-field="value"]').textContent;
    const shown = expected ?? EN.t('monitoring.value.unknown');
    assert.equal(summaryValue, shown, String(reason));
    assert.equal(tableValue, shown, String(reason));
    assert.equal(/[0-9]/.test(summaryValue), false);
    // The chart draws the window in the lane with no value, not as a number.
    const point = m.all('[data-history-point]').find(node => node.getAttribute('data-history-point') === key);
    assert.ok(point, 'the window has a chart point');
    assert.equal(point.querySelector('[data-history-marker]').getAttribute('data-history-marker'), 'none');
    assert.ok(point.getAttribute('aria-label').includes(shown), point.getAttribute('aria-label'));
  }
});

test('E96, E152, AC13: each new code has an EN and a KO text; each map equals its owner set; an unknown code shows the fallback', () => {
  const sets = {ageBasis: ['measured', 'receipt_upper_bound'], engagementLabel: ['matched_age', 'young_age'],
    definitionValue: ['exclude', 'like_count', 'likes', 'median', 'withhold', 'x']};
  for (const [name, codes] of Object.entries(sets)) assert.deepEqual(Object.keys(MONITORING_MAPS[name]).sort(), codes, name);
  // The two readiness states are literals of `monitoring_reads` (`'unconfigured' if definition is None else 'ready'`).
  const reads = readFileSync(new URL('../../src/smi_review/monitoring_reads.py', import.meta.url), 'utf8');
  assert.ok(reads.includes("'state': 'unconfigured' if definition is None else 'ready'"));
  assert.deepEqual(Object.keys(METHOD_STATES).sort(), ['ready', 'unconfigured']);
  const keys = ['monitoring.methodName.matched_age_native_engagement', 'monitoring.methodVersion.matched-age-engagement-v1', `monitoring.methodVersion.${LIVE_PAGE}`,
    'monitoring.statement.population.distinct_x_posts_in_age_band', 'monitoring.statement.uncertainty.sample_not_population', 'monitoring.statement.freshness.measured',
    'monitoring.statement.freshness.receipt_upper_bound', 'monitoring.reason.engagement_definition_unconfigured', 'monitoring.component.engagement',
    'discovery.component.engagement', 'monitoring.storedReason.engagement_definition_unconfigured', 'monitoring.storedReason.engagement_baseline_unavailable',
    'discovery.runtimeReason.engagement_definition_unconfigured', 'discovery.runtimeReason.engagement_baseline_unavailable', `monitoring.historyVersion.${LIVE_PAGE}`,
    'monitoring.historyDefinition.matched_age_likes', 'monitoring.engagement.assess', 'monitoring.historySummary.youngAge',
    ...['age_tolerance_exceeds_cadence', 'assessment_input_changed', 'engagement_sample_below_minimum', 'measurement_time_unknown', 'metric_capability_absent',
      'metric_value_missing'].map(code => `monitoring.limitation.${code}`),
    ...Object.entries(sets).flatMap(([name, codes]) => codes.map(code => `monitoring.${name}.${code}`)),
    ...['ready', 'unconfigured'].map(code => `monitoring.methodState.${code}`)];
  for (const key of keys) for (const locale of ['en', 'ko']) assert.ok(typeof catalogs[locale][key] === 'string' && catalogs[locale][key].length, `${locale} ${key}`);
  // E111: the history definition states the installed method.
  assert.equal(EN.t('monitoring.historyDefinition.matched_age_likes').includes('No method is installed'), false);
  assert.equal(HISTORY_DEFINITION.matched_age_likes(EN), EN.t('monitoring.historyDefinition.matched_age_likes'));
  assert.ok(Object.hasOwn(HISTORY_MAPS.version, LIVE_PAGE));
  // G33: each definition value of the stored definition D shows its text in EN and KO; an unknown value shows the fallback.
  const definition = MONITORING_DISPLAY.engagement.fields.method_document.fields.definition;
  for (const tr of [EN, KO]) {
    for (const name of ['platform', 'metric', 'unit', 'statistic', 'missing_value_policy']) {
      const shown = monitoringDisplay(definition.fields[name], READY.definition[name]);
      assert.equal(shown.text(tr), tr.t(`monitoring.definitionValue.${READY.definition[name]}`), name);
    }
    assert.equal(monitoringDisplay(definition.fields.missing_value_policy, 'withhold').text(tr), tr.t('monitoring.definitionValue.withhold'));
    assert.equal(monitoringDisplay(definition.fields.metric, 'view_count').text(tr), tr.t('monitoring.value.unknown'));
    assert.equal(monitoringDisplay(MONITORING_DISPLAY.topic.fields.methods.fields.engagement.fields.state, 'future').text(tr), tr.t('monitoring.value.unknown'));
  }
  // The statement maps hold the new codes.
  assert.ok(Object.hasOwn(STATEMENT_MAPS.population, 'distinct_x_posts_in_age_band'));
  assert.ok(Object.hasOwn(STATEMENT_MAPS.uncertainty, 'sample_not_population'));
  assert.ok(Object.hasOwn(STATEMENT_MAPS.freshness, 'measured'));
});

test('E97, E100: an unknown limitation code of MR8 shows the installed fallback and keeps its code; each owner code arrives with its text', async () => {
  const codes = ['source_support_unavailable', 'metric_value_missing', 'measurement_time_unknown', 'baseline_missing', 'collection_incomplete', 'zzz_unknown'];
  for (const [locale, tr] of [['en', EN], ['ko', KO]]) {
    const m = await mounted({locale, path: DETAIL, server: {[MR8]: recorded('engagement', data => { data.limitations = [...codes]; })}});
    const items = m.all('[data-monitoring-limitations] li');
    assert.deepEqual(items.map(node => node.getAttribute('data-value')), codes, locale);
    assert.deepEqual(items.map(node => node.textContent), codes.map(code => (code === 'zzz_unknown' ? tr.t('monitoring.value.unknown') : tr.t(`monitoring.limitation.${code}`))), locale);
  }
});

test('E86 (screen), AC11: a withdrawn or damaged value shows the source-free placeholder or the unreadable text, and the other values stay', async () => {
  const m = await mounted({path: DETAIL, server: {[MR8]: recorded('engagement', data => {
    data.comparison.detection.median_age_seconds = {state: 'unreadable', code: 'monitoring_value_unreadable'};
    data.method_document.definition = {state: 'unreadable', code: 'monitoring_value_unreadable'};
  })}});
  const unreadable = EN.t('monitoring.value.unreadable');
  assert.equal(m.text('[data-monitoring-section="sample-detection"] [data-monitoring-value="median_age_seconds"]'), unreadable);
  assert.equal(m.text('[data-monitoring-section="sample-detection"] [data-monitoring-value="value"]'), '30');
  assert.equal(m.text('[data-monitoring-section="method"] [data-monitoring-value="definition"]'), unreadable);
  const lost = await mounted({path: DETAIL, server: {[MR8]: recorded('engagement', data => { data.comparison = {state: 'unreadable', code: 'monitoring_value_unreadable'}; })}});
  assert.equal(lost.text('[data-monitoring-value="comparison"]'), unreadable);
  assert.equal(lost.one('[data-monitoring-section="sample-detection"]'), null);
});

test('AC11: the runtime health of M1 shows the engagement component when the instance has it', async () => {
  const {health} = await import('./discovery-values.mjs');
  const row = health();
  for (const instance of row.instances) instance.components.engagement = {...instance.components.volume, enabled: false, state: 'disabled', reason: null};
  const m = await mounted({server: {'/runtime/health': {...recorded('topics'), data: row, allowed_actions: []}}});
  assert.deepEqual(m.all('[data-health-component]').map(node => node.getAttribute('data-health-component')), ['polling', 'volume', 'engagement']);
  assert.equal(m.text('[data-health-component="engagement"] strong'), EN.t('monitoring.component.engagement'));
});
