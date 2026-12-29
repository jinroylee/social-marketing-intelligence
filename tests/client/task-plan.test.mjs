/** The section "Acquisition plan" of T1 (S27 AC12): each value, each state, damaged values, revalidation and language, and the parity rows P1 to P7. */
import test from 'node:test';
import assert from 'node:assert/strict';
import {createApi} from '../../src/smi_review/static/client/api.mjs';
import {createFreshness} from '../../src/smi_review/static/client/freshness.mjs';
import {createI18n, applyLocale} from '../../src/smi_review/static/client/i18n.mjs';
import {catalogs, TASK_DISPLAY} from '../../src/smi_review/static/client/catalogs.mjs';
import {mountTasks} from '../../src/smi_review/static/client/tasks.mjs';
import {BASE, clock} from './fixtures.mjs';
import {createDocument, location} from './dom.mjs';
import {BROAD, DETAIL, PLAN, SETS, UNREADABLE} from './task-plan-values.mjs';

const ORIGIN = 'http://127.0.0.1:1', T = '11111111-1111-4111-8111-111111111111', AT = '2026-11-01T00:00:00+00:00';
const LOCALES = ['en', 'ko'];
const read = data => ({api_version: 1, correlation_id: '12345678-1234-1234-1234-123456789abc', allowed_actions: [], checked_at: new Date(BASE).toISOString(),
  kind: 'read', data, content_state: 'source_free', frontier: null, display_valid_until: null});
const task = plan => ({task_id: T, workspace_id: 'local', origin: 'assistant', campaign_id: null, state: 'running', status: 'ingesting', outcome: null,
  submitted_at: AT, finished_at: null, initiator: {actor_id: 'person', kind: 'human'}, proposal_approval: null, scope_version: 1,
  scope: {route: 'brightdata-tiktok-keyword'}, limits: {max_requests: 5}, attempt_limit: 3, execution: {state: 'running', owner: null}, failure: null,
  waiting: null, historical_coverage: {}, attempts: [], attempt_count: 0, attempts_truncated: false, publication_ids: [], publication_count: 0,
  publications_truncated: false, completion: null, head: 1, progress: {phase: 'collecting'}, interpretation: null, discovery_history: null,
  daily_allowance: {accounting_day: '2026-11-01', used: 1}, plan});

/** Mount T1; each TR2 read takes the next plan of `plans` and the last plan stays. */
async function mount(plans, locale = 'en') {
  const document = createDocument(['data-tasks']), time = clock(), events = new EventTarget(), place = location(`${ORIGIN}/tasks/${T}`);
  const translator = createI18n(undefined, locale), calls = [], queue = [...plans];
  let inFlight = 0;
  const fetch = async url => {
    inFlight++;
    const path = new URL(url).pathname.slice('/api/v1'.length);
    calls.push(path);
    const body = path.endsWith('/events') ? {events: [], cursor: 1, head: 1, removed_through: 0, reset: null} : task(queue.length > 1 ? queue.shift() : queue[0]);
    inFlight--;
    return new Response(JSON.stringify(read(body)), {status: 200, headers: {'content-type': 'application/json'}});
  };
  const api = createApi({origin: ORIGIN, fetch}), freshness = createFreshness({clock: time, timers: time, events});
  mountTasks({document, api, translator, freshness, location: place, history: place.history, events});
  const settle = async () => {
    for (let quiet = 0; quiet < 6; quiet = inFlight ? 0 : quiet + 1) await new Promise(resolve => setImmediate(resolve));
  };
  await settle();
  const root = document.querySelector('[data-tasks]'), plan = () => root.querySelector('[data-task-plan]');
  const steps = () => plan().querySelectorAll('[data-plan-step]'), stepOf = number => plan().querySelector(`[data-plan-step="${number}"]`);
  return {document, root, translator, calls, time, events, settle, plan, steps, step: stepOf,
    member: name => plan().querySelector(`[data-plan-member="${name}"]`),
    field: (number, name) => stepOf(number).querySelector(`[data-plan-field="${name}"]`),
    item: name => plan().querySelector(`[data-plan-statement="${name}"]`)};
}
const one = (changes, plan = {}) => ({...PLAN, result_statement: null, ...plan, steps: [{...DETAIL, ...changes}]});
const line = (c, name, text) => `${c[`task.field.${name}`]}: ${text}`;
const words = text => text.split(/[^A-Za-z0-9_:-]+/).filter(Boolean);
/** The catalog text of `code` in one of the namespaces. */
const textOf = (c, code, ...prefixes) => prefixes.map(prefix => c[prefix + code]).find(Boolean);

// The place of each coded member: how a plan carries the code, the element that shows it, and its catalog namespaces.
const PLACES = {
  state: [code => ({...PLAN, result_statement: null, state: code}), s => s.member('state'), 'task.planState.'],
  'steps.kind': [kind => one({kind}), s => s.field(2, 'kind'), 'task.planKind.'],
  'steps.purpose': [purpose => one({purpose}), s => s.field(2, 'purpose'), 'task.planPurpose.'],
  'steps.field': [field => one({field}), s => s.field(2, 'field'), 'task.planField.'],
  'steps.route': [route => one({route}), s => s.field(2, 'route'), 'task.planRoute.'],
  'steps.namespace': [namespace => one({namespace}), s => s.field(2, 'namespace'), 'task.planNamespace.'],
  'steps.state': [state => one({state}), s => s.field(2, 'state'), 'task.planStepState.'],
  'steps.decision': [decision => one({decision}), s => s.field(2, 'decision'), 'task.planDecision.'],
  'steps.stop_class': [stop_class => one({stop_class}), s => s.field(2, 'stop_class'), 'task.planStopClass.'],
  'steps.source_outcome': [source_outcome => one({source_outcome}), s => s.field(2, 'source_outcome'), 'task.planSourceOutcome.'],
  'steps.field_support.state': [state => one({field_support: {...DETAIL.field_support, state}}), s => s.field(2, 'field_support.state'), 'task.planFieldSupport.'],
  'steps.field_support.fields.name': [name => one({field_support: {...DETAIL.field_support, fields: [{name}]}}), s => s.field(2, 'field_support.fields'),
    'task.planSupportName.'],
  'steps.field_support.unresolved.reason': [reason => one({field_support: {...DETAIL.field_support, unresolved: [{reason}]}}),
    s => s.field(2, 'field_support.unresolved'), 'task.planUnresolved.'],
  'steps.field_support.unsupported': [name => one({field_support: {...DETAIL.field_support, unsupported: [name]}}),
    s => s.field(2, 'field_support.unsupported'), 'task.planUnsupportedName.'],
  'steps.estimate.basis': [basis => one({estimate: {...DETAIL.estimate, basis}}), s => s.field(2, 'estimate.basis'), 'task.planEstimateBasis.'],
  'steps.bounds.basis': [basis => one({bounds: {...DETAIL.bounds, basis}}), s => s.field(2, 'bounds.basis'), 'task.planBoundsBasis.'],
  'steps.bounds.charge_basis': [charge_basis => one({bounds: {...DETAIL.bounds, charge_basis}}), s => s.field(2, 'bounds.charge_basis'), 'task.planChargeBasis.'],
  'steps.avoidance.reason': [reason => one({avoidance: {...DETAIL.avoidance, reason}}), s => s.field(2, 'avoidance.reason'), 'task.planAvoidance.'],
  'steps.reason': [reason => one({reason}), s => s.field(2, 'reason'), 'task.planReason.', 'task.code.'],
  'result_statement.code': [code => ({...PLAN, result_statement: {...PLAN.result_statement, uncertainty: {code, data: {}}}}), s => s.item('uncertainty'),
    'task.planStatement.'],
};

test('E108: each value of each owner set shows its EN and KO text and no code', async () => {
  assert.deepEqual(Object.keys(PLACES).sort(), Object.keys(SETS).sort());
  for (const locale of LOCALES) {
    const c = catalogs[locale];
    for (const [name, [make, find, ...prefixes]] of Object.entries(PLACES)) {
      for (const code of SETS[name]) {
        const s = await mount([make(code)], locale), node = find(s), where = `${locale} ${name} ${code}`;
        const text = textOf(c, code, ...prefixes);
        assert.ok(text, where);
        assert.ok(node.textContent.endsWith(text), `${where}: ${node.textContent}`);
        assert.equal(node.getAttribute('data-value'), code, where);
        if (/[_:-]/.test(code)) assert.ok(!words(node.textContent).includes(code), where);
      }
    }
  }
});

/** The code leaves of a schema kind, as paths; a list is transparent. */
const leaves = (kind, path = []) => kind.kind === 'code' ? [path.join('.')] : kind.kind === 'list' ? leaves(kind.item, path)
  : kind.kind === 'record' ? Object.entries(kind.fields).flatMap(([key, field]) => leaves(field, [...path, key])) : [];

test('E108: the visited leaves equal the coded leaves of the schema', () => {
  // The items of the statement share one code set; its data repeats the step state, the stop class and the route of the task.
  const shared = /^result_statement\.[a-z_]+\.code$/;
  const found = leaves(TASK_DISPLAY.task.fields.plan);
  assert.equal(found.filter(path => shared.test(path)).length, 10);
  const data = ['result_statement.decision.data.steps.state', 'result_statement.decision.data.steps.stop_class', 'result_statement.population.data.route'];
  assert.deepEqual([...new Set(found.map(path => shared.test(path) ? 'result_statement.code' : path))].sort(), [...Object.keys(SETS), ...data].sort());
});

test('E108: a statement shows its ten items in order, with the coded data in both languages', async () => {
  for (const locale of LOCALES) {
    const c = catalogs[locale], s = await mount([PLAN], locale);
    assert.deepEqual(s.plan().querySelectorAll('[data-plan-statement]').map(node => node.getAttribute('data-plan-statement')), ['decision', 'population',
      'market_coverage', 'source_coverage', 'time_window', 'method_versions', 'evidence', 'uncertainty', 'freshness', 'limits']);
    assert.ok(s.item('decision').textContent.includes(c['task.planStepState.completed']));
    assert.ok(s.item('population').textContent.includes(c['task.scopeRoute.brightdata-tiktok-keyword']));
    assert.equal(s.item('population').getAttribute('data-value'), 'approved_query_sample brightdata-tiktok-keyword');
    assert.ok(s.item('time_window').textContent.includes('2026-10-10T00:00:00+00:00'));
    assert.ok(s.item('limits').textContent.includes(line(c, 'max_bytes', '1000')));
    assert.equal(s.item('market_coverage').textContent, line(c, 'market_coverage', c['task.planStatement.unknown']));
  }
  for (const stop_class of SETS['steps.stop_class']) {
    const steps = [{number: 1, state: 'stopped', stop_class}];
    const s = await mount([{...PLAN, result_statement: {...PLAN.result_statement, decision: {code: 'plan_stopped', data: {steps}}}}], 'ko');
    assert.ok(s.item('decision').textContent.includes(catalogs.ko[`task.planStopClass.${stop_class}`]), stop_class);
  }
});

test('AC12: a step shows its members in the contract order, with the estimate, bounds and charge texts', async () => {
  const s = await mount([PLAN]), names = s.step(2).querySelectorAll('[data-plan-field]').map(node => node.getAttribute('data-plan-field'));
  assert.deepEqual(names, ['kind', 'route', 'field', 'namespace', 'purpose', 'state', 'decision', 'reason', 'stop_class', 'source_outcome',
    ...['state', 'requested', 'returned', 'records', 'fields', 'unresolved', 'unsupported'].map(key => `field_support.${key}`), 'earlier_unknown',
    ...['basis', 'policy_version', 'expected', 'minimum', 'marginal'].map(key => `estimate.${key}`),
    ...['basis', 'requests', 'pages', 'records', 'bytes', 'charge_units', 'charge_basis'].map(key => `bounds.${key}`),
    ...['matched', 'other_namespace', 'unavailable', 'superseded', 'reusable', 'reason'].map(key => `avoidance.${key}`),
    'support_count', 'available_count', 'decided_at']);
  assert.ok(s.field(2, 'estimate.basis').textContent.includes('Operator estimate'));
  assert.ok(s.field(2, 'bounds.charge_basis').textContent.includes('The final charge is unknown.'));
  assert.equal(s.field(2, 'avoidance.other_namespace').textContent, 'Items in another namespace: 1');
  assert.equal(s.field(1, 'avoidance').textContent, line(catalogs.en, 'avoidance', 'None'));
  assert.equal(s.member('method_version').textContent, 'Method version: broad-detail-plan-v1');
  assert.deepEqual(s.steps().map(node => node.getAttribute('data-plan-step')), ['1', '2']);
});

test('E109: an unknown code shows the unknown text and a damaged value the unreadable text', async () => {
  const c = catalogs.en;
  const unknown = await mount([one({state: 'x_new', reason: 'x_new', stop_class: 'x_new', route: 'x-new'})]);
  for (const name of ['state', 'reason', 'stop_class', 'route']) {
    assert.equal(unknown.field(2, name).textContent, line(c, name, c[name === 'reason' ? 'task.code.unknown' : 'task.value.unknown']), name);
    assert.equal(unknown.field(2, name).getAttribute('data-value'), name === 'route' ? 'x-new' : 'x_new');
  }
  for (const damaged of [UNREADABLE, [], 'text', 5, true]) {
    const s = await mount([damaged]);
    assert.equal(s.plan().getAttribute('data-plan-state'), 'unreadable', JSON.stringify(damaged));
    assert.equal(s.plan().querySelector('p').textContent, c['task.value.unreadable']);
    assert.equal(s.steps().length, 0);
  }
  const step = await mount([{...PLAN, steps: [UNREADABLE, DETAIL], result_statement: UNREADABLE}]);
  assert.equal(step.step(1).querySelector('p').textContent, c['task.value.unreadable']);
  assert.equal(step.field(2, 'state').textContent, line(c, 'state', c['task.planStepState.completed']));
  assert.equal(step.member('result_statement').textContent, c['task.value.unreadable']);
  const list = await mount([{...PLAN, steps: UNREADABLE}]);
  assert.equal(list.member('steps').textContent, c['task.value.unreadable']);
  for (const name of Object.keys(DETAIL).filter(key => key !== 'number')) {
    const s = await mount([one({[name]: UNREADABLE})]);
    assert.equal(s.field(2, name).textContent, line(c, name, c['task.value.unreadable']), name);
  }
});

test('E110: a revalidation shows the new state of a step in the open section', async () => {
  const running = {...PLAN, result_statement: null, steps: [BROAD, {...DETAIL, state: 'selected', reason: 'valuable_missing_field', decision: 'retrieve'}]};
  const s = await mount([running, running, PLAN]), tr2 = () => s.calls.filter(path => path === `/tasks/${T}`).length;
  assert.equal(s.field(2, 'state').getAttribute('data-value'), 'selected');
  assert.equal(tr2(), 1);
  s.events.dispatchEvent(new Event('focus'));
  await s.settle();
  assert.equal(tr2(), 2);
  assert.equal(s.item('decision'), null);
  s.events.dispatchEvent(new Event('focus'));
  await s.settle();
  assert.equal(tr2(), 3);
  assert.equal(s.field(2, 'state').getAttribute('data-value'), 'completed');
  assert.equal(s.item('decision').getAttribute('data-value').split(' ')[0], 'plan_completed');
});

test('E111: a language change relabels the section and starts no read', async () => {
  const s = await mount([PLAN]), calls = s.calls.length, elements = s.document.elements();
  const codes = () => s.plan().querySelectorAll('[data-value]').map(node => node.getAttribute('data-value'));
  const before = codes();
  for (const locale of ['ko', 'en', 'ko']) {
    s.translator.set(locale);
    applyLocale(s.document, s.translator);
    const c = catalogs[locale];
    assert.equal(s.plan().querySelector('h3').textContent, c['task.plan.title']);
    assert.equal(s.field(2, 'reason').textContent, line(c, 'reason', c['task.planReason.field_observed']));
    assert.ok(s.item('uncertainty').textContent.endsWith(c['task.planStatement.estimate_not_measurement']));
    assert.deepEqual(codes(), before);
    assert.deepEqual(s.document.elements(), elements);
  }
  assert.equal(s.calls.length, calls);
});

const EMPTY = {method_version: null, revision: null, value_policy_version: null, steps: [], result_statement: null};

test('E112 E214: each plan state shows its own text at the place after the daily allowance; a null plan shows no section', async () => {
  for (const locale of LOCALES) {
    const texts = new Set();
    for (const [state, plan] of [['recorded', PLAN], ['not_started', {...EMPTY, state: 'not_started'}], ['not_recorded', {...EMPTY, state: 'not_recorded'}],
      ['legacy', {...EMPTY, state: 'legacy', method_version: 'missing-nickname-v1', steps: [{...DETAIL, bounds: null, avoidance: null}]}]]) {
      const s = await mount([plan], locale);
      assert.equal(s.plan().getAttribute('data-plan-state'), state);
      assert.equal(s.member('state').textContent, catalogs[locale][`task.planState.${state}`]);
      texts.add(s.member('state').textContent);
      const siblings = s.plan().parentNode.children, at = siblings.indexOf(s.plan());
      assert.ok(siblings[at - 1].hasAttribute('data-task-allowance'), state);
      assert.equal(s.steps().length, plan.steps.length);
    }
    assert.equal(texts.size, 4);
    assert.equal((await mount([null], locale)).plan(), null);
  }
  assert.match(catalogs.en['task.planState.not_started'], /starts at the next run of the worker/);
});

test('E222: the two failure reasons say that the step did not finish and not that the source failed', () => {
  for (const code of ['broad_source_failure', 'primary_source_failure']) {
    assert.match(catalogs.en[`task.planReason.${code}`], /step did not finish/);
    assert.match(catalogs.ko[`task.planReason.${code}`], /단계가 끝나지 않았습니다/);
    assert.doesNotMatch(catalogs.en[`task.planReason.${code}`], /source|fail/i);
    assert.doesNotMatch(catalogs.ko[`task.planReason.${code}`], /소스|실패/);
  }
});

// Parity with the retired section "Selective supplementation": the literals are the texts of the base commit.
const REASONS = {
  approved_profile_not_discovered: 'The approved profile is not in the collected evidence.', awaiting_mapping: 'The returned profile waits for mapping.',
  capability_unavailable: 'The profile source capability is not available.', field_already_supported: 'The field already has support.',
  field_observed: 'The field value was observed.', field_still_unknown: 'The field value is still unknown.',
  insufficient_information_value: 'The expected information value is too low.', knowledge_scan_limit: 'The knowledge search reached its limit.',
  knowledge_support_unavailable: 'The knowledge support is not available.', prior_support_scan_limit: 'The search of earlier support reached its limit.',
  profile_supplementation_authorization_required: 'Profile supplementation needs runtime authorization.',
  profile_target_not_approved: 'The profile target is not approved.', shared_cost_configuration_required: 'A shared cost configuration is necessary.',
  source_failure: 'The profile source failed.', source_support_unavailable: 'The source support is not available.',
  unchanged_evidence: 'The primary evidence did not change.', valuable_missing_field: 'A valuable field is missing.'};

test('P1: the section has the title "Acquisition plan" in place of "Selective supplementation"', async () => {
  for (const [locale, title] of [['en', 'Acquisition plan'], ['ko', '수집 계획']]) {
    const s = await mount([PLAN], locale);
    assert.equal(s.plan().querySelector('h3').textContent, title);
    assert.equal(s.root.querySelector('[data-task-supplementation]'), null);
  }
});

test('P2: the detail step shows each base state with its text and code', async () => {
  for (const [locale, texts] of [['en', ['State: Selected', 'State: Stopped', 'State: Returned', 'State: Completed']],
    ['ko', ['상태: 선택됨', '상태: 중지됨', '상태: 반환됨', '상태: 완료됨']]]) {
    for (const [index, state] of ['selected', 'stopped', 'returned', 'completed'].entries()) {
      const node = (await mount([one({state})], locale)).field(2, 'state');
      assert.deepEqual([node.textContent, node.getAttribute('data-value')], [texts[index], state]);
    }
  }
});

test('P3: the detail step shows each base decision with the same text', async () => {
  for (const [locale, texts] of [['en', ['Decision: Retrieve', 'Decision: Do not retrieve']], ['ko', ['결정: 가져오기', '결정: 가져오지 않음']]]) {
    for (const [index, decision] of ['retrieve', 'stop'].entries()) {
      const node = (await mount([one({decision})], locale)).field(2, 'decision');
      assert.deepEqual([node.textContent, node.getAttribute('data-value')], [texts[index], decision]);
    }
  }
});

test('P4: each base reason keeps its text; a shared reason uses the shared text', async () => {
  for (const [reason, text] of Object.entries(REASONS)) {
    const node = (await mount([one({reason})])).field(2, 'reason');
    assert.deepEqual([node.textContent, node.getAttribute('data-value')], [`Reason: ${text}`, reason]);
  }
  const shared = (await mount([one({reason: 'cost_allowance_exhausted'})])).field(2, 'reason');
  assert.equal(shared.textContent, `Reason: ${catalogs.en['task.code.cost_allowance_exhausted']}`);
});

test('P5: each step shows its current support count and its available count', async () => {
  for (const [locale, support, available] of [['en', 'Current support: 3', 'Available: 2'], ['ko', '현재 근거: 3', '사용 가능: 2']]) {
    const counts = {support_count: 3, available_count: 2};
    const s = await mount([{...PLAN, steps: [{...BROAD, ...counts}, {...DETAIL, ...counts}]}], locale);
    for (const number of [1, 2]) assert.deepEqual([s.field(number, 'support_count').textContent, s.field(number, 'available_count').textContent], [support, available]);
  }
});

test('P6: a null plan shows no section', async () => {
  assert.equal((await mount([null])).plan(), null);
});

test('P7: an unreadable plan, step and member show the unreadable text', async () => {
  for (const [locale, text] of [['en', 'This value cannot be read.'], ['ko', '이 값을 읽을 수 없습니다.']]) {
    assert.equal((await mount([UNREADABLE], locale)).plan().querySelector('p').textContent, text);
    assert.equal((await mount([{...PLAN, steps: [UNREADABLE]}], locale)).step(1).querySelector('p').textContent, text);
    assert.ok((await mount([one({state: UNREADABLE})], locale)).field(2, 'state').textContent.endsWith(text));
  }
});

test('T8 sign-off: the codes "recorded" and "registered" show in no text of the plan section', async () => {
  // R4-C9 in tasks.test.mjs exempts these two words, because older texts of T1 use them. Only the plan section carries them as codes.
  const inside = node => [node, ...node.children.flatMap(inside)];
  const items = Object.keys(PLAN.result_statement);
  assert.equal(items.length, 10);
  for (const locale of LOCALES) {
    for (const name of items) {
      const s = await mount([{...PLAN, result_statement: {...PLAN.result_statement, [name]: {...PLAN.result_statement[name], code: 'registered'}}}], locale);
      assert.equal(s.plan().getAttribute('data-plan-state'), 'recorded');
      assert.equal(s.item(name).getAttribute('data-value').split(' ')[0], 'registered');
      const shown = inside(s.plan()).filter(node => words(node.ownText).some(word => ['recorded', 'registered'].includes(word)));
      assert.deepEqual(shown.map(node => node.ownText), [], `${locale} ${name}`);
    }
  }
});
