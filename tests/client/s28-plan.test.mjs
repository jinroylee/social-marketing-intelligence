/** T1, the A1 proposal card, the discovery page and the source field texts for the detail kinds of S28 (AC12 to AC14). The plans are
 * recorded TR2 values: `tests/test_s28_reads.py` compares `tests/fixtures/s28/plans.json` with real responses. */
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createApi} from '../../src/smi_review/static/client/api.mjs';
import {createFreshness} from '../../src/smi_review/static/client/freshness.mjs';
import {applyLocale, createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import {catalogs, CONVERSATION_SOURCE_FIELD_TEXT, DISCOVERY_SUPPLEMENTATION_FIELD_TEXT, DISCOVERY_SUPPLEMENTATION_ROUTE_TEXT, RESEARCH_DISPLAY,
  researchDisplay, TASK_FIELD_TEXT} from '../../src/smi_review/static/client/catalogs.mjs';
import {GRAPH_SOURCE_FIELD_TEXT} from '../../src/smi_review/static/client/graph-display.mjs';
import {mountTasks} from '../../src/smi_review/static/client/tasks.mjs';
import {BASE, clock} from './fixtures.mjs';
import {createDocument, location} from './dom.mjs';

const PLANS = JSON.parse(readFileSync(new URL('../fixtures/s28/plans.json', import.meta.url), 'utf8'));
const ORIGIN = 'http://127.0.0.1:1', T = '11111111-1111-4111-8111-111111111111', AT = '2026-11-01T00:00:00+00:00', LOCALES = ['en', 'ko'];
const KINDS = ['nickname', 'profile_metrics', 'post_history'], ROUTES = ['brightdata-tiktok-profile', 'brightdata-tiktok-detail'];
const task = plan => ({task_id: T, workspace_id: 'local', origin: 'assistant', campaign_id: null, state: 'completed', status: 'completed', outcome: 'usable_update',
  submitted_at: AT, finished_at: AT, initiator: {actor_id: 'person', kind: 'human'}, proposal_approval: null, scope_version: 1,
  scope: {route: 'brightdata-tiktok-keyword'}, limits: {max_requests: 10}, attempt_limit: 3, execution: {state: 'idle', owner: null}, failure: null,
  waiting: null, historical_coverage: {}, attempts: [], attempt_count: 0, attempts_truncated: false, publication_ids: [], publication_count: 0,
  publications_truncated: false, completion: null, head: 1, progress: {phase: 'completed'},
  interpretation: {status: 'completed', catalog_count: 1, processed: 0, missing_caption: 1, zero_matches: 0, not_retained: 0, published_claims: 0},
  discovery_history: null, daily_allowance: null, plan});

/** Mount T1; each TR2 read takes the next plan and the last plan stays. */
async function mount(plans, locale = 'en') {
  const document = createDocument(['data-tasks']), time = clock(), events = new EventTarget(), place = location(`${ORIGIN}/tasks/${T}`);
  const translator = createI18n(undefined, locale), calls = [], queue = [...plans];
  let inFlight = 0;
  const fetch = async url => {
    inFlight++;
    const path = new URL(url).pathname;
    calls.push(path);
    const data = path.endsWith('/events') ? {events: [], cursor: 1, head: 1, removed_through: 0, reset: null} : task(queue.length > 1 ? queue.shift() : queue[0]);
    inFlight--;
    return new Response(JSON.stringify({api_version: 1, correlation_id: '12345678-1234-1234-1234-123456789abc', allowed_actions: [],
      checked_at: new Date(BASE).toISOString(), kind: 'read', data, content_state: 'source_free', frontier: null, display_valid_until: null}),
    {status: 200, headers: {'content-type': 'application/json'}});
  };
  const api = createApi({origin: ORIGIN, fetch}), freshness = createFreshness({clock: time, timers: time, events});
  const screen = mountTasks({document, api, translator, freshness, location: place, history: place.history, events});
  const settle = async () => { for (let quiet = 0; quiet < 6; quiet = inFlight ? 0 : quiet + 1) await new Promise(resolve => setImmediate(resolve)); };
  await settle();
  const section = () => document.querySelector('[data-tasks]').querySelector('[data-task-plan]');
  const step = number => section().querySelector(`[data-plan-step="${number}"]`);
  return {document, translator, calls, settle, screen, section, step,
    lines: name => step(2).querySelectorAll(`[data-plan-field="${name}"]`).map(node => node.textContent)};
}
const change = (name, changes) => ({...PLANS[name], steps: [PLANS[name].steps[0], {...PLANS[name].steps[1], ...changes}]});
const words = text => text.split(/[^A-Za-z0-9_:.-]+/).filter(Boolean);
/** Each code of a plan that is not also an ordinary word: it has a mark that no catalog text has. */
const codes = value => typeof value === 'string' ? (/[_:]|-tiktok-|\.v1$/.test(value) && !/^\d{4}-/.test(value) ? [value] : [])
  : value && typeof value === 'object' ? Object.values(value).flatMap(codes) : [];

test('E120, E140: T1 shows each member of each recorded plan with a catalog text and no code', async () => {
  for (const locale of LOCALES) {
    for (const [name, plan] of Object.entries(PLANS)) {
      const s = await mount([plan], locale), text = s.section().textContent, where = `${locale} ${name}`;
      // Method and policy versions are data and show as they are.
      const data = new Set([plan.method_version, plan.value_policy_version, ...Object.values(plan.result_statement.method_versions.data).filter(Boolean)]);
      const shown = s.section().querySelectorAll('p').flatMap(node => words(node.textContent));
      assert.deepEqual(codes(plan).filter(code => !data.has(code) && shown.includes(code)), [], where);
      assert.ok(!/undefined|\[object|[{}]/.test(text), where);
      for (const key of ['unknown', 'unreadable']) assert.ok(!text.includes(catalogs[locale][`task.value.${key}`]), `${where} ${key}`);
      assert.ok(s.section().querySelectorAll('p').every(node => node.textContent.trim() && !/:\s*$/.test(node.textContent)), where);
      assert.equal(s.section().querySelectorAll('[data-plan-statement]').length, 10, where);
      const names = s.step(2).querySelectorAll('[data-plan-field]').map(node => node.getAttribute('data-plan-field').split('.')[0]);
      assert.deepEqual([...new Set(names)], ['kind', 'route', 'field', 'namespace', 'purpose', 'state', 'decision', 'reason', 'stop_class', 'source_outcome',
        'field_support', 'earlier_unknown', 'estimate', 'bounds', 'avoidance', 'support_count', 'available_count', 'decided_at'], where);
    }
  }
});

test('E120, E185, E200: the lines of the field support in both languages', async () => {
  let s = await mount([PLANS.E3]);
  assert.deepEqual(s.lines('field'), ['Field: Posts that the source returned (not a complete history; posts can be outside the publication window)']);
  assert.deepEqual(s.lines('route'), ['Route: Bright Data TikTok read of profile counts or posts']);
  assert.equal(s.lines('field_support.fields').length, 8);
  assert.equal(s.lines('field_support.fields')[3], 'Requested fields: Name: Play count; Observed: 10; Not returned: 0; Unavailable items: 0');
  s = await mount([PLANS.E42], 'ko');
  assert.ok(s.lines('field_support.fields')[6].includes('공유 수') && s.lines('field_support.fields')[6].includes('반환되지 않음: 1'));
  s = await mount([PLANS.E200]);
  assert.deepEqual(s.lines('field_support.unresolved'), ['Rows that were not mapped: Reason: The author is a different account; Count: 9']);
  assert.deepEqual(s.lines('field_support.returned'), ['Returned rows: 10']);
  for (const [locale, text] of [['en', 'The source returned no posts. This does not show that the account has no posts.'],
    ['ko', '출처가 게시물을 반환하지 않았습니다. 계정에 게시물이 없다는 뜻은 아닙니다.']]) {
    s = await mount([PLANS.E185], locale);
    assert.ok(s.lines('field_support.state')[0].endsWith(text));
  }
  s = await mount([PLANS.E90]);
  assert.deepEqual(s.lines('field_support'), ['Field support: None']);
});

test('E192: T1 shows the count of earlier tasks with an unknown result', async () => {
  assert.deepEqual((await mount([PLANS.E192])).lines('earlier_unknown'), ['Earlier tasks with no known result for this target and field: 1']);
  assert.deepEqual((await mount([PLANS.E2], 'ko')).lines('earlier_unknown'), ['이 대상과 필드의 결과를 알 수 없는 이전 작업: 0']);
});

test('E122: an unknown name shows the installed unknown text and no code', async () => {
  const support = {...PLANS.E2.steps[1].field_support, fields: [{name: 'new_name', observed: 1, not_returned: 0, unavailable: 0}],
    unresolved: [{reason: 'new_reason', count: 1}], unsupported: ['new_name']};
  for (const locale of LOCALES) {
    const s = await mount([change('E2', {field: 'new_kind', route: 'new-route', field_support: support})], locale);
    const text = s.step(2).textContent, unknown = catalogs[locale]['task.value.unknown'];
    for (const name of ['field', 'route', 'field_support.fields', 'field_support.unresolved', 'field_support.unsupported']) {
      assert.ok(s.lines(name)[0].includes(unknown), `${locale} ${name}`);
    }
    assert.ok(!/new_name|new_reason|new_kind|new-route/.test(text));
  }
});

test('E123, E124: the proposal card and the discovery page show each kind and route with its text', () => {
  const policy = {version: 'supplementary-detail-v1', max_capture_age_seconds: 1, expected_information_value: 1, minimum_information_value: 1};
  for (const locale of LOCALES) {
    const translator = createI18n(undefined, locale), c = catalogs[locale], kind = RESEARCH_DISPLAY.proposal.fields.supplementation_policy;
    for (const field of KINDS) {
      for (const route of ROUTES) {
        const text = researchDisplay(kind, {...policy, field, route}).text(translator);
        assert.ok(text.includes(c[`discovery.supplementationField.${field}`]) && text.includes(c[`discovery.supplementationRoute.${route}`]));
        assert.ok(!words(text).includes(field) && !words(text).includes(route));
      }
    }
    const unknown = researchDisplay(kind, {...policy, field: 'new_kind', route: 'new-route'}).text(translator);
    assert.ok(!/new_kind|new-route/.test(unknown));
    for (const [map, values] of [[DISCOVERY_SUPPLEMENTATION_FIELD_TEXT, KINDS], [DISCOVERY_SUPPLEMENTATION_ROUTE_TEXT, ROUTES]]) {
      assert.deepEqual(Object.keys(map), values);
    }
  }
});

test('E121: the EN and KO texts of the new keys exist and are different', () => {
  const keys = Object.keys(catalogs.en).filter(key => /^task\.plan(FieldSupport|SupportName|UnsupportedName|Unresolved)\./.test(key)
    || /^(task\.planField|discovery\.supplementationField)\.(profile_metrics|post_history)$|Route\.brightdata-tiktok-detail$/.test(key));
  assert.equal(keys.length, 3 + 13 + 6 + 8 + 4 + 2);
  for (const key of keys) assert.ok(catalogs.ko[key] && catalogs.ko[key] !== catalogs.en[key], key);
});

test('E126: a revalidation replaces the lines of the step, and a language change makes no request', async () => {
  const selected = change('E2', {state: 'selected', reason: 'valuable_missing_field', field_support: null});
  const s = await mount([{...selected, result_statement: null}, PLANS.E2]);
  assert.deepEqual(s.lines('field_support'), ['Field support: None']);
  await s.screen.screen.view.refresh('explicit');
  await s.settle();
  assert.deepEqual(s.lines('field_support'), []);
  assert.deepEqual(s.lines('state'), [`State: ${catalogs.en['task.planStepState.completed']}`]);
  assert.equal(s.lines('field_support.fields').length, 4);
  const before = s.calls.length;
  s.translator.set('ko');
  applyLocale(s.document, s.translator);
  assert.equal(s.calls.length, before);
  assert.ok(s.lines('field_support.fields')[0].includes('팔로워 수'));
});

test('E127, E188: the conversation and the graph have a text for each field of the detail route', () => {
  const unavailable = ['account_equivalence_unestablished', 'biography', 'caption', 'comparison_grade_post_history', 'nickname'];
  const metrics = ['followers', 'following', 'likes', 'videos_count', 'play_count', 'digg_count', 'comment_count', 'share_count', 'collect_count'];
  for (const map of [CONVERSATION_SOURCE_FIELD_TEXT, GRAPH_SOURCE_FIELD_TEXT]) {
    for (const [locale, followers] of [['en', 'Follower count'], ['ko', '팔로워 수']]) {
      const translator = createI18n(undefined, locale);
      for (const name of [...unavailable, ...metrics, 'author_account', 'post_url', 'published_at']) assert.ok(map[name]?.(translator), name);
      assert.equal(map.followers(translator), followers);
    }
  }
});

test('E203: only the installed texts of T1 hold the word caption', async () => {
  const installed = ['Processed caption/catalog pairs', 'Missing caption/catalog pairs', 'Pairs with no caption', 'A caption for interpretation is not valid.'];
  for (const name of ['E2', 'E3']) {
    for (const locale of LOCALES) {
      const s = await mount([PLANS[name]], locale);
      const found = s.document.elements().map(node => node.ownText).filter(text => /\bcaption\b/.test(text));
      assert.deepEqual(found.filter(text => !installed.some(known => text.includes(known))), [], `${name} ${locale}`);
      const line = s.lines('field_support.unsupported')[0];
      assert.ok(line.includes(catalogs[locale]['task.planUnsupportedName.caption']) && !/caption/i.test(line));
    }
  }
  assert.ok(TASK_FIELD_TEXT.unsupported);
});
