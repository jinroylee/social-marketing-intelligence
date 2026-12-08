import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile, readdir} from 'node:fs/promises';
import {createApi} from '../../src/smi_review/static/client/api.mjs';
import {createFreshness} from '../../src/smi_review/static/client/freshness.mjs';
import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import {catalogs} from '../../src/smi_review/static/client/catalogs.mjs';
import {mountDecisions, readDecisionQuery} from '../../src/smi_review/static/client/decisions.mjs';
import {briefDocument, briefHints, emptyBrief} from '../../src/smi_review/static/client/decision-briefs.mjs';
import {createCuration, fullUnknowns, readAllSelected, savedAcknowledged} from '../../src/smi_review/static/client/decision-results.mjs';
import {BASE, clock} from './fixtures.mjs';
import {createDocument, inventory, location} from './dom.mjs';

const ORIGIN = 'http://127.0.0.1:1';
const C = '11111111-1111-4111-8111-111111111111', B = '22222222-2222-4222-8222-222222222222';
const B2 = '22222222-2222-4222-8222-222222222223', X = '33333333-3333-4333-8333-333333333333';
const S = '44444444-4444-4444-8444-444444444444', S2 = '44444444-4444-4444-8444-444444444445';
const I1 = '55555555-5555-4555-8555-555555555555', I2 = '55555555-5555-4555-8555-555555555556';
const A1 = '66666666-6666-4666-8666-666666666661', A2 = '66666666-6666-4666-8666-666666666662';
const E = '77777777-7777-4777-8777-777777777777', T = '88888888-8888-4888-8888-888888888888';
const O1 = '99999999-9999-4999-8999-999999999991';
const CORRELATION = '12345678-1234-1234-1234-123456789abc';
const settle = async () => { for (let i = 0; i < 12; i++) await new Promise(resolve => setImmediate(resolve)); };

const base = {api_version: 1, correlation_id: CORRELATION, allowed_actions: [], checked_at: new Date(BASE).toISOString()};
const read = (data, actions = []) => ({...base, kind: 'read', data, allowed_actions: actions, content_state: 'source_free', frontier: null, display_valid_until: null});
const governed = (data, actions = []) => ({...base, kind: 'read', data, allowed_actions: actions, content_state: 'governed',
  frontier: {evidence: 'opaque-z'}, display_valid_until: new Date(BASE + 30_000).toISOString()});
const readError = (code, reason = null, retry = 'same-read') => ({...base, kind: 'error', data: {}, content_state: 'source_free', frontier: null,
  display_valid_until: null, error: {code, phase: 'read', retry_kind: retry, next_action: 'retry-read', reason}});
/** A command response: the receipt, or `[status, error]` for a refusal. */
const receipt = value => body => ({...base, kind: 'command', request_id: body.request_id, data: {}, receipt: value, content_state: 'source_free',
  frontier: null, display_valid_until: null});
const refusal = (status, error) => body => [status, {...base, kind: 'error', request_id: body.request_id, data: {}, content_state: 'source_free',
  frontier: null, display_valid_until: null, error: {phase: 'command', next_action: 'new-request', retry_kind: 'new-human-request', ...error}}];

/** The R10 and R11 routes of `limit=1` that `readHeads` reads (S12-R3-C4). */
const heads = (brief = 1, shortlist = 0, briefId = B) => ({
  [`GET /campaigns/${C}/briefs?limit=1`]: read({briefs: [{brief_id: briefId, version: brief, status: 'current', objective: 'o', target_market: 'KR',
    recorded_by: 'local-marketer', actor_kind: 'human', recorded_at: '2026-11-01T00:00:00+00:00'}], next_cursor: brief > 1 ? String(brief) : null}),
  [`GET /campaigns/${C}/shortlists?limit=1`]: read({shortlists: shortlist ? [{shortlist_id: S, version: shortlist, status: 'generated'}] : [],
    next_cursor: shortlist > 1 ? String(shortlist) : null})});
const W1 = Object.freeze({catalog_id: 'beauty-v1', brand_id: 'B1', product_ids: ['P1'], objective: 'Find creators for P1', target_market: 'KR',
  platforms: ['instagram'], criteria: [
    {id: 'c-brand', label: 'Brand mention', kind: 'brand_mention', value: 'B1', required: true, operator: 'include', unknown_handling: 'acknowledge'},
    {id: 'c-product', label: 'Product mention', kind: 'product_mention', value: 'P1', required: false, operator: 'include', unknown_handling: 'acknowledge'},
    {id: 'c-fee', label: 'Fee', kind: 'fee', value: null, required: false, operator: 'include', unknown_handling: 'acknowledge'}],
  known_accounts: [], context: {audience_detail: null, budget: null, campaign_dates: null, currency: null},
  publication_from: null, publication_to: null, original_input: 'Original marketer input'});
const brief = (changes = {}, actions = ['revise_brief', 'interpret_criteria', 'prepare_comparison', 'recommend']) => read({brief_id: B, version: 1,
  current_brief_version: 1, document: W1, executable_profile: {brief_id: B, brief_version: 1, criteria_profile_version: 'structured-caption-criteria-v1',
    comparison_method_version: 'current-kb-caption-comparison-v1', ranking_profile: {version: 'unranked-caption-comparison-v1'},
    coverage_profile: {version: 'supported-campaign-coverage-v1'}, criteria: W1.criteria},
  recorded_by: 'local-marketer', recorded_at: '2026-11-01T00:00:00+00:00',
  interpretations: [{interpretation_id: I1, status: 'succeeded', reason: null}, {interpretation_id: I2, status: 'blocked', reason: 'model_route_unavailable'}],
  interpretation_count: 2, interpretations_truncated: false, ...changes}, actions);

function setup({search = '', routes = {}, locale = 'en'} = {}) {
  const document = createDocument(['data-workspace-index', 'data-workspace-detail', 'data-decisions']);
  const time = clock(), events = new EventTarget(), place = location(`${ORIGIN}/${search}`);
  const translator = createI18n(undefined, locale), calls = [];
  let sequence = 0;
  const uuid = () => `00000000-0000-4000-8000-${String(++sequence).padStart(12, '0')}`;
  const queues = Object.fromEntries(Object.entries(routes).map(([key, value]) => [key, Array.isArray(value) ? [...value] : [value]]));
  const fetch = async (url, init) => {
    const target = new URL(url);
    const path = target.pathname.slice('/api/v1'.length) + target.search;
    const body = init.body === undefined ? null : JSON.parse(init.body);
    calls.push({method: init.method, path, body, serialized: init.body ?? null, headers: init.headers});
    const queue = queues[`${init.method} ${path}`];
    if (!queue) return respond(404, init.method === 'GET' ? readError('not_found') : refusal(404, {code: 'not_found', retry_kind: 'same-read'})(body)[1]);
    let next = queue.length > 1 ? queue.shift() : queue[0];
    if (next === 'network') throw new TypeError('network');
    if (typeof next === 'function') next = next(body);
    const [status, value] = Array.isArray(next) ? next : [next.kind === 'error' ? 400 : 200, next];
    return respond(status, value);
  };
  const respond = (status, value) => new Response(JSON.stringify(value), {status, headers: {'content-type': 'application/json'}});
  const api = createApi({origin: ORIGIN, fetch, csrf: () => 'csrf-token', uuid});
  const freshness = createFreshness({clock: time, timers: time, events});
  const decisions = mountDecisions({document, api, translator, freshness, location: place, history: place.history, events});
  const root = document.querySelector('[data-decisions]');
  // dom.mjs matches one simple selector; a space-separated selector is read as a chain of descendants.
  const one = selector => selector.match(/\[[^\]]*\]|[^\s[]+/g).reduce((node, part) => node?.querySelector(part) ?? null, root);
  const click = selector => { const node = one(selector); assert.ok(node, selector); node.dispatchEvent(new Event('click')); };
  const type = (node, value) => { node.value = value; node.dispatchEvent(new Event('input')); };
  const check = (node, value = true) => { node.checked = value; node.dispatchEvent(new Event('change')); };
  const posts = () => calls.filter(call => call.method === 'POST');
  return {document, root, time, events, place, translator, calls, posts, decisions, freshness, one, click, type, check};
}

test('ac13 query keys: canonical UUIDs and known views only; a bad value shows not found and sends no request', async () => {
  assert.deepEqual(readDecisionQuery(`?view=shortlist&campaign=${C}&shortlist=${S}&locale=ko&candidate=${A1}`),
    {view: 'shortlist', campaign: C, brief: null, interpretation: null, comparison: null, shortlist: S, offer: null});
  assert.equal(readDecisionQuery('?view=other').view, 'invalid');
  assert.equal(readDecisionQuery('?shortlist=AAAAAAAA-AAAA-4AAA-8AAA-AAAAAAAAAAAA').shortlist, 'invalid');
  for (const search of ['?view=shortlist&shortlist=not-a-uuid', `?view=comparison&comparison=${X}x`, '?view=offer&offer=1',
    `?view=interpretation&campaign=${C}&brief=abc`, '?view=edit-brief&campaign=nope', '?view=unknown-view']) {
    const s = setup({search});
    await settle();
    assert.equal(s.calls.length, 0, search);
    assert.equal(s.one('[data-view-state="not-found"]').textContent, catalogs.en['decisions.state.notFound'], search);
  }
  const control = setup({search: `?view=shortlist&shortlist=${S}`, routes: {[`GET /shortlists/${S}`]: readError('not_found', 'shortlist_not_found')}});
  await settle();
  assert.deepEqual(control.calls.map(call => call.path), [`/shortlists/${S}`]);
});

test('ac13 new brief: one R1 command with the exact brief document, then the interpretation view in one history entry', async () => {
  const s = setup({search: '?view=new-brief', routes: {'GET /brief-options': read(OPTIONS),
    'POST /campaigns': receipt({status: 'created', campaign_id: C, brief_id: B, brief_version: 1}), [`GET /briefs/${B}`]: brief(), ...heads()}});
  await settle();
  const input = name => s.one(`[data-input="${name}"]`);
  input('catalog_id').value = 'beauty-v1';
  input('catalog_id').dispatchEvent(new Event('change'));
  s.type(input('brand_id'), 'B1');
  s.type(input('product_ids'), 'P1, P2');
  s.type(input('objective'), '  Objective with spaces 😀  ');
  s.type(input('target_market'), 'KR');
  s.type(input('platforms'), 'instagram');
  s.type(input('criterion_id'), 'c-brand');
  s.type(input('criterion_label'), 'Brand mention');
  s.type(input('criterion_value'), 'B1');
  s.click('[data-add-account]');
  s.type(input('account_platform'), 'instagram');
  s.type(input('account_namespace'), 'public');
  s.type(input('account_native_id'), 'acct-1');
  s.type(input('budget'), '5000000');
  s.type(input('original_input'), '브랜드 B1 캠페인');
  assert.equal(s.posts().length, 0);
  s.click('[data-submit]');
  await settle();
  assert.equal(s.posts().length, 1);
  const [call] = s.posts();
  assert.equal(call.path, '/campaigns');
  assert.equal(call.headers['X-CSRF-Token'], 'csrf-token');
  assert.deepEqual(Object.keys(call.body).sort(), ['expected_head', 'payload', 'request_id', 'target']);
  assert.deepEqual([call.body.target, call.body.expected_head], [null, null]);
  assert.deepEqual(call.body.payload, {brief: {catalog_id: 'beauty-v1', brand_id: 'B1', product_ids: ['P1', 'P2'], objective: '  Objective with spaces 😀  ',
    target_market: 'KR', platforms: ['instagram'], criteria: [{id: 'c-brand', label: 'Brand mention', kind: 'custom', value: 'B1', required: true,
      operator: 'include', unknown_handling: 'acknowledge'}], known_accounts: [{platform: 'instagram', namespace: 'public', kind: 'account', native_id: 'acct-1'}],
    context: {campaign_dates: null, budget: '5000000', currency: null, audience_detail: null}, publication_from: null, publication_to: null,
    original_input: '브랜드 B1 캠페인'}});
  assert.equal(s.place.href, `${ORIGIN}/?view=interpretation&campaign=${C}&brief=${B}`);
  assert.equal(s.place.history.entries.length, 2);
  assert.equal(s.root.getAttribute('data-view'), 'interpretation');
});

test('ac13 brief bounds (AC8) are hints only: the form shows them and still sends the value uncut', async () => {
  const draft = emptyBrief();
  assert.deepEqual(briefHints(draft), []);
  draft.objective = '😀'.repeat(2000);
  assert.deepEqual(briefHints(draft), []);
  draft.objective = '😀'.repeat(2001);
  assert.deepEqual(briefHints(draft), [{field: 'objective', limit: 2000}]);
  const cases = [
    [d => { d.criteria = Array.from({length: 51}, (_, i) => ({...d.criteria[0], id: `c-${i}`})); }, 'criteria', 50],
    [d => { d.platforms = Array.from({length: 11}, (_, i) => `p${i}`).join(', '); }, 'platforms', 10],
    [d => { d.criteria[0].label = 'a'.repeat(501); }, 'criterion_label', 500],
    [d => { d.criteria[0].id = 'a'.repeat(101); }, 'criterion_id', 100],
    [d => { d.known_accounts = [{platform: 'x', namespace: 'y', native_id: 'a'.repeat(101)}]; }, 'native_id', 100],
    [d => { d.original_input = '가'.repeat(20_001); }, 'original_input', 20_000],
  ];
  for (const [change, field, limit] of cases) {
    const over = emptyBrief();
    change(over);
    assert.deepEqual(briefHints(over), [{field, limit}], field);
  }
  const within = emptyBrief();
  within.original_input = '가'.repeat(20_000);
  within.criteria[0].label = 'a'.repeat(500);
  assert.deepEqual(briefHints(within), []);
  assert.equal(briefDocument(within).original_input.length, 20_000);

  const s = setup({search: '?view=new-brief', routes: {'GET /brief-options': read(OPTIONS),
    'POST /campaigns': refusal(400, {code: 'invalid_request', reason: 'invalid_brief.objective'})}});
  await settle();
  s.type(s.one('[data-input="objective"]'), '😀'.repeat(2001));
  assert.equal(s.one('[data-hint="objective"]').textContent, `${catalogs.en['decisions.field.objective']}: at most 2000. The server checks this limit.`);
  s.click('[data-submit]');
  await settle();
  assert.equal([...s.posts()[0].body.payload.brief.objective].length, 2001);
  assert.equal(s.one('[data-reason="invalid_brief.objective"]').textContent, catalogs.en['decisions.reason.invalid_brief.objective']);
  assert.equal(s.one('[data-input="objective"]').value, '😀'.repeat(2001));
});

test('e60 KO draft with CJK and emoji survives the EN switch and a stale-head 409 with request ID and selection kept', async () => {
  const search = `?locale=ko&view=edit-brief&campaign=${C}`;
  const s = setup({search, locale: 'ko', routes: {...heads(2, 0), [`GET /briefs/${B}`]: brief({version: 2, current_brief_version: 2}),
    [`POST /campaigns/${C}/briefs`]: refusal(409, {code: 'conflict', reason: 'brief_version_conflict', expected_head: 2, current_head: 3})}});
  await settle();
  const objective = s.one('[data-input="objective"]');
  assert.equal(objective.value, W1.objective, 'the form opens with the current brief');
  assert.equal(objective.parentNode.querySelector('span').textContent, catalogs.ko['decisions.field.objective']);
  const draft = 'ブランド名 😀 가나다';
  s.type(objective, draft);
  s.type(s.one('[data-input="original_input"]'), draft);
  s.translator.set('en');
  assert.equal(objective.value, draft);
  assert.equal(s.one('[data-input="original_input"]').value, draft);
  assert.equal(objective.parentNode.querySelector('span').textContent, catalogs.en['decisions.field.objective']);
  assert.equal(s.root.getAttribute('lang'), 'en');
  s.click('[data-submit]');
  await settle();
  const [first] = s.posts();
  assert.equal(first.path, `/campaigns/${C}/briefs`);
  assert.equal(first.body.expected_head, 2);
  assert.equal(first.body.payload.brief.objective, draft);
  assert.equal(s.one('[data-input="objective"]').value, draft);
  assert.equal(s.one('[data-input="original_input"]').value, draft);
  assert.equal(s.one('[data-request-id]').textContent, first.body.request_id);
  assert.equal(s.one('[data-current-head]').getAttribute('data-current-head'), '3');
  assert.equal(s.one('[data-current-head]').textContent, 'This form used version 2. The current version is 3. Your inputs are kept.');
  assert.equal(s.one('[data-reason="brief_version_conflict"]').textContent, catalogs.en['decisions.reason.brief_version_conflict']);
  assert.equal(s.place.href, `${ORIGIN}/${search}`);
  assert.equal(s.place.history.entries.length, 1);
  s.translator.set('ko');
  assert.equal(s.one('[data-request-id]').textContent, first.body.request_id);
  assert.equal(s.one('[data-input="objective"]').value, draft);
  assert.equal(s.one('[data-reason="brief_version_conflict"]').textContent, catalogs.ko['decisions.reason.brief_version_conflict']);
  s.click('[data-submit]');
  await settle();
  assert.notEqual(s.posts()[1].body.request_id, first.body.request_id, 'a new deliberate submit makes a new request');
});

test('ac13 a failure after a possible effect keeps the handle; only the person sends it again', async () => {
  const s = setup({search: '?view=new-brief', routes: {'GET /brief-options': read(OPTIONS),
    'POST /campaigns': ['network', receipt({status: 'created', campaign_id: C, brief_id: B, brief_version: 1})], [`GET /briefs/${B}`]: brief(), ...heads()}});
  await settle();
  s.type(s.one('[data-input="objective"]'), 'Objective');
  s.click('[data-submit]');
  await settle();
  assert.equal(s.posts().length, 1, 'no automatic retry');
  assert.equal(s.one('[data-uncertain]').textContent, catalogs.en['decisions.uncertain']);
  assert.equal(s.one('[data-command-status]').getAttribute('data-command-state'), 'uncertain');
  s.click('[data-retry-same]');
  await settle();
  const [first, second] = s.posts();
  assert.equal(second.serialized, first.serialized, 'the same handle is sent again');
  assert.equal(s.place.href, `${ORIGIN}/?view=interpretation&campaign=${C}&brief=${B}`);

  const refused = setup({search: '?view=new-brief', routes: {'GET /brief-options': read(OPTIONS),
    'POST /campaigns': refusal(400, {code: 'invalid_request', reason: 'invalid_brief.catalog_id'})}});
  await settle();
  refused.click('[data-submit]');
  await settle();
  assert.equal(refused.one('[data-retry-same]'), null);
  assert.equal(refused.one('[data-command-status]').getAttribute('data-command-state'), 'refused');
});

test('ac13 interpretation view: explicit "use this interpretation", no preselected method, exact R4 and R5 bodies', async () => {
  const s = setup({search: `?view=interpretation&campaign=${C}&brief=${B}`, routes: {[`GET /briefs/${B}`]: brief(), ...heads(1, 0),
    [`GET /interpretations/${I1}`]: read({interpretation_id: I1, brief_id: B, status: 'succeeded', reason: null, selectable: true,
      producer: {actor_id: 'campaign-criteria-model', kind: 'automation'}, executable_profile: {criteria: [...W1.criteria,
        {id: 'c-topic', label: 'Topic T1', kind: 'topic_mention', value: 'T1', required: false}]}}, ['select_interpretation']),
    [`GET /interpretations/${I2}`]: read({interpretation_id: I2, brief_id: B, status: 'blocked', reason: 'model_route_unavailable', selectable: false,
      executable_profile: null}),
    [`POST /campaigns/${C}/recommendations`]: receipt({status: 'blocked', assessment_id: X, shortlist_id: null, version: null,
      reason: 'model_route_unavailable', disposition: null}),
    [`POST /campaigns/${C}/comparisons`]: receipt({status: 'prepared', comparison_id: X})}});
  await settle();
  assert.equal(s.one('[data-field="original_input"]').textContent, 'Original marketer input');
  assert.equal(s.one('[data-chosen]').getAttribute('data-chosen'), 'human');
  assert.equal(s.root.querySelectorAll('[data-method]').filter(node => node.checked).length, 0, 'no method is preselected');
  s.click('[data-submit="recommend"]');
  await settle();
  assert.equal(s.posts().length, 0);
  assert.equal(s.one('[data-method-hint]').textContent, catalogs.en['decisions.methodRequired']);

  s.click(`[data-interpretation-id="${I2}"] a`);
  await settle();
  assert.equal(s.place.href, `${ORIGIN}/?view=interpretation&campaign=${C}&brief=${B}&interpretation=${I2}`);
  assert.equal(s.one('[data-use-interpretation]'), null, 'a blocked interpretation cannot be used');
  assert.equal(s.one('[data-not-selectable]').textContent, catalogs.en['decisions.notSelectable']);
  s.click(`[data-interpretation-id="${I1}"] a`);
  await settle();
  assert.equal(s.place.history.entries.length, 3, 'one entry per selection');
  assert.deepEqual(s.one('[data-generated-criteria]').querySelectorAll('[data-criterion-id]').map(node => node.getAttribute('data-criterion-id')), ['c-topic']);
  assert.equal(s.one('[data-chosen]').getAttribute('data-chosen'), 'human', 'opening an interpretation does not choose it');
  s.click('[data-use-interpretation]');
  assert.equal(s.one('[data-chosen]').getAttribute('data-chosen'), I1);
  s.check(s.one('[data-method="ranked"]'));
  s.click('[data-submit="recommend"]');
  await settle();
  const [recommend] = s.posts();
  assert.equal(recommend.path, `/campaigns/${C}/recommendations`);
  assert.deepEqual({target: recommend.body.target, expected_head: recommend.body.expected_head, payload: recommend.body.payload},
    {target: B, expected_head: {brief_version: 1, shortlist_version: 0}, payload: {method: 'ranked', interpretation_id: I1}});
  assert.equal(s.one('[data-receipt-status]').textContent, catalogs.en['decisions.status.blocked']);
  assert.equal(s.place.href, `${ORIGIN}/?view=interpretation&campaign=${C}&brief=${B}&interpretation=${I1}`, 'no shortlist, no navigation');

  s.click('[data-use-human]');
  s.click('[data-submit="prepare_comparison"]');
  await settle();
  const compare = s.posts()[1];
  assert.deepEqual({target: compare.body.target, expected_head: compare.body.expected_head, payload: compare.body.payload},
    {target: B, expected_head: 1, payload: {interpretation_id: null}});
  assert.equal(s.place.href, `${ORIGIN}/?view=comparison&campaign=${C}&comparison=${X}`);
});

test('ac13 campaign history: R10 and R11 newest first with cursor paging and links to the screens', async () => {
  const s = setup({search: `?campaign=${C}`, routes: {
    [`GET /campaigns/${C}/briefs`]: read({briefs: [{brief_id: B2, version: 3, objective: 'Third', target_market: 'KR', recorded_by: 'm', actor_kind: 'human', recorded_at: 'r3'},
      {brief_id: B, version: 2, objective: 'Second', target_market: 'KR', recorded_by: 'm', actor_kind: 'human', recorded_at: 'r2'}], next_cursor: '2'}),
    [`GET /campaigns/${C}/briefs?cursor=2`]: read({briefs: [{brief_id: I1, version: 1, objective: 'First', target_market: 'KR', recorded_by: 'm', actor_kind: 'human', recorded_at: 'r1'}], next_cursor: null}),
    [`GET /campaigns/${C}/shortlists`]: read({shortlists: [{shortlist_id: S2, version: 2, status: 'confirmed', method_label: 'human_curated', recorded_by: 'm',
      actor_kind: 'human', recorded_at: 'r', selection_summary: {selected_count: 0, empty_reason: null}, source_shortlist_id: S},
    {shortlist_id: S, version: 1, status: 'generated', method_label: 'automated_deterministic_unranked', recorded_by: 'w', actor_kind: 'automation',
      recorded_at: 'r', selection_summary: {selected_count: 3, empty_reason: null}, source_shortlist_id: null}], next_cursor: null})}});
  await settle();
  const versions = () => s.one('[data-brief-history]').querySelectorAll('strong').map(node => node.textContent);
  assert.deepEqual(versions(), ['Brief version 3', 'Brief version 2']);
  s.click('[data-brief-history] [data-more]');
  await settle();
  assert.deepEqual(versions(), ['Brief version 3', 'Brief version 2', 'Brief version 1']);
  assert.ok(s.calls.some(call => call.path === `/campaigns/${C}/briefs?cursor=2`));
  const labels = s.one('[data-shortlist-history]').querySelectorAll('[data-method-label]').map(node => node.textContent);
  assert.deepEqual(labels, [catalogs.en['decisions.methodLabel.human_curated'], catalogs.en['decisions.methodLabel.automated_deterministic_unranked']]);
  s.click(`[data-shortlist-id="${S}"] a`);
  assert.equal(s.place.href, `${ORIGIN}/?view=shortlist&campaign=${C}&shortlist=${S}`);
  assert.equal(s.one('[data-edit-brief]'), null, 'the campaign screen closed');
  s.place.history.back(s.events);
  await settle();
  assert.ok(s.one('[data-edit-brief]'));
  assert.equal(s.one('[data-edit-brief]').getAttribute('href'), `/?view=edit-brief&campaign=${C}`);
});

const item = (changes = {}) => ({candidate_id: A1, account_key: {platform: 'instagram', namespace: 'public', kind: 'account', native_id: 'acct-a1'},
  account_id: 'acc-1', reason: 'Mentions B1 in captions', reason_basis: 'automated', reason_state: 'available', position: 0,
  gaps: ['fees', 'audience_geography'], rationale: [{criterion_id: 'c-brand', state: 'satisfied', review_status: 'provisional', acknowledged: false}],
  support_ids: [O1], acknowledged_unknowns: [], evidence: [{id: O1, span: {text: 'B1 caption text'}}], review_required: false, ...changes});
const shortlist = (changes = {}) => ({shortlist_id: S, campaign_id: C, brief_id: B, comparison_id: X, version: 1, status: 'generated', source_shortlist_id: null,
  recorded_by: 'local-rule-preparation', actor_kind: 'automation', recorded_at: '2026-11-02T00:00:00+00:00', method_version: 'current-kb-deterministic-shortlist-v1',
  ordering: 'comparison_order_unranked', method_label: 'automated_deterministic_unranked', producer: {actor_id: 'local-rule-preparation', kind: 'automation'},
  selection_summary: {selected_count: 2, empty_reason: null}, executable_profile: {brief_version: 1},
  criteria: W1.criteria.map(({id, ...rest}) => ({criterion_id: id, ...rest, importance: 'requirement'})),
  coverage_assessment: {profile: {minimum_candidates: 3, minimum_relevant_candidates: 3, minimum_fresh_candidates: 3}, support_state: 'available',
    result: {sufficient: false, reasons: ['insufficient_quantity'], eligible_candidates: 2, relevant_candidates: 2, fresh_candidates: 1,
      stale_candidates: 0, unknown_capture_candidates: 1}},
  ranking_assessment: null, current_shortlist_version: 1, successor_shortlist_ids: [S2],
  disposition: {status: 'submitted', reason: null, task_id: T}, result_statement: {limits: ['bounded_current_knowledge', 'unranked_order']},
  selected: [item(), item({candidate_id: A2, position: 1, account_key: {platform: 'instagram', namespace: 'public', kind: 'account', native_id: 'acct-a2'},
    reason: 'Second reason', support_ids: [], evidence: []})], ...changes});
const withdrawn = item({reason: null, reason_state: 'unavailable', gaps: null, rationale: null, evidence: null, support_manifest: null, review_required: true});

test('e59 shortlist view: after a support withdrawal the next successful revalidation removes reason, rationale, gaps and evidence', async () => {
  const s = setup({search: `?view=shortlist&campaign=${C}&shortlist=${S}`, routes: {[`GET /shortlists/${S}`]: [
    governed(shortlist(), ['curate', 'open_comparison']), governed(shortlist({selected: [withdrawn, shortlist().selected[1]]}), ['open_comparison'])]}});
  await settle();
  const a1 = () => s.one(`[data-selected-id="${A1}"]`);
  assert.equal(s.one('[data-governed]').getAttribute('data-view-state'), 'available');
  assert.equal(a1().querySelector('[data-field="reason"]').textContent, 'Mentions B1 in captions');
  assert.equal(a1().querySelector('[data-field="gaps"]').textContent, 'fees, audience_geography');
  assert.ok(a1().querySelector('[data-field="rationale"]'));
  assert.equal(a1().querySelector('[data-field="evidence"]').textContent, 'B1 caption text');
  s.events.dispatchEvent(new Event('focus'));
  await settle();
  assert.ok(a1(), 'the item ID stays');
  assert.equal(a1().getAttribute('data-position'), '0', 'the position stays');
  for (const field of ['reason', 'rationale', 'gaps', 'evidence']) assert.equal(a1().querySelector(`[data-field="${field}"]`), null, field);
  for (const value of ['Mentions B1 in captions', 'B1 caption text', 'audience_geography']) assert.ok(!a1().textContent.includes(value), value);
  assert.ok(a1().querySelector('[data-review-required]'));
  assert.equal(s.one(`[data-selected-id="${A2}"] [data-field="reason"]`).textContent, 'Second reason', 'the other item is unchanged');
  assert.equal(s.calls.filter(call => call.path === `/shortlists/${S}`).length, 2);
});

test('ac13 shortlist view: governed values only while the lease is valid; expiry clears them and an error restores nothing', async () => {
  const s = setup({search: `?view=shortlist&campaign=${C}&shortlist=${S}`, routes: {[`GET /shortlists/${S}`]: [
    governed(shortlist()), readError('unavailable')]}});
  assert.equal(s.one('[data-governed]').getAttribute('data-view-state'), 'loading');
  await settle();
  assert.ok(s.one(`[data-selected-id="${A1}"]`));
  assert.equal(s.decisions.screen !== null, true);
  await s.time.tick(30_000);
  await settle();
  assert.equal(s.one(`[data-selected-id="${A1}"]`), null);
  assert.ok(!s.one('[data-governed]').textContent.includes('Mentions B1 in captions'));
  assert.ok(['stale', 'unavailable'].includes(s.one('[data-governed]').getAttribute('data-view-state')));
  s.decisions.close();
  await s.time.tick(60_000);
});

test('ac13 shortlist view: method, producer, constraints, coverage, each disposition and the successor links', async () => {
  const s = setup({search: `?view=shortlist&campaign=${C}&shortlist=${S}`, routes: {[`GET /shortlists/${S}`]: governed(shortlist(), ['curate', 'open_comparison'])}});
  await settle();
  assert.equal(s.one('[data-method-label]').textContent, catalogs.en['decisions.methodLabel.automated_deterministic_unranked']);
  assert.equal(s.one('[data-ordering]').textContent, 'comparison_order_unranked');
  assert.equal(s.one('[data-producer]').textContent, 'local-rule-preparation');
  assert.equal(s.one('[data-brief-version]').textContent, 'Brief version 1');
  assert.deepEqual(s.one('[data-constraints] [data-human-criteria]').querySelectorAll('[data-criterion-id]').map(n => n.getAttribute('data-criterion-id')),
    ['c-brand', 'c-product', 'c-fee']);
  assert.equal(s.one('[data-coverage-count="quantity"]').textContent, 'Supported candidates: 2 of 3 needed');
  assert.equal(s.one('[data-coverage-reason]').textContent, catalogs.en['decisions.coverage.insufficient_quantity']);
  assert.equal(s.one('[data-task]').getAttribute('href'), `/tasks/${T}`);
  assert.equal(s.one(`[data-successor-link="${S2}"]`).getAttribute('href'), `/?view=shortlist&campaign=${C}&shortlist=${S2}`);
  assert.equal(s.one('[data-curate]').getAttribute('href'), `/?view=comparison&campaign=${C}&comparison=${X}&shortlist=${S}`);
  assert.deepEqual(s.one('[data-limits]').querySelectorAll('code').map(node => node.textContent), ['bounded_current_knowledge', 'unranked_order']);

  for (const [disposition, actions] of [[{status: 'not_needed', reason: null, task_id: null}, []],
    [{status: 'refused', reason: 'campaign_task_authority_required', task_id: null}, []],
    [{status: 'not_applicable', reason: null, task_id: null}, []]]) {
    const other = setup({search: `?view=shortlist&shortlist=${S}`, routes: {[`GET /shortlists/${S}`]: governed(shortlist({disposition}), actions)}});
    await settle();
    assert.equal(other.one('[data-disposition-status]').textContent, catalogs.en[`decisions.disposition.${disposition.status}`]);
    assert.equal(other.one('[data-retry-admission]'), null, disposition.status);
    if (disposition.reason) assert.equal(other.one('[data-disposition-reason]').textContent, disposition.reason);
    other.decisions.close();
  }
});

test('ac13 not_recorded disposition: the retry action sends one R7 command and reads the shortlist again', async () => {
  const s = setup({search: `?view=shortlist&campaign=${C}&shortlist=${S}`, routes: {
    [`GET /shortlists/${S}`]: [governed(shortlist({disposition: {status: 'not_recorded', reason: null, task_id: null}}), ['retry_discovery_admission']),
      governed(shortlist({disposition: {status: 'submitted', reason: null, task_id: T}}))],
    [`POST /shortlists/${S}/discovery-admission`]: receipt({disposition: {status: 'submitted', reason: null, task_id: T}})}});
  await settle();
  assert.equal(s.one('[data-disposition-status]').textContent, catalogs.en['decisions.disposition.not_recorded']);
  s.click('[data-retry-admission]');
  await settle();
  const [call] = s.posts();
  assert.equal(call.path, `/shortlists/${S}/discovery-admission`);
  assert.deepEqual({target: call.body.target, expected_head: call.body.expected_head, payload: call.body.payload}, {target: null, expected_head: null, payload: {}});
  assert.equal(s.one('[data-disposition-status]').textContent, catalogs.en['decisions.disposition.submitted']);
  assert.equal(s.one('[data-retry-admission]'), null);
  s.decisions.close();
});

const candidate = (id, position, changes = {}) => ({candidate_id: id, position, origin: 'retrieved', support_state: 'available',
  assessment: 'eligible_with_explicit_gaps', account_id: `acc-${position}`, account_key: {platform: 'instagram', namespace: 'public', kind: 'account', native_id: `acct-${position}`},
  judgments: [{criterion_id: 'c-brand', state: 'satisfied', review_status: 'provisional', support_ids: [I1, O1]},
    {criterion_id: 'c-product', state: 'unknown', review_status: 'provisional', support_ids: []},
    {criterion_id: 'c-fee', state: 'unknown', review_status: 'not_assessable', support_ids: []}],
  unknowns: ['fees', 'audience_geography'], observation_ids: [O1], source_dates: [{captured_at: '2026-10-01T00:00:00+00:00'}], ...changes});
const comparison = (candidates, next = null) => ({comparison_id: X, campaign_id: C, brief_id: B, brief_version: 1, source_mode: 'current_knowledge',
  method_version: 'current-kb-caption-comparison-v1', prepared_by: 'local-rule-preparation', actor_kind: 'automation', prepared_at: '2026-11-02T00:00:00+00:00',
  criteria_interpretation_id: null, criteria_profile_version: 'structured-caption-criteria-v1',
  criteria: W1.criteria.map(({id, ...rest}) => ({criterion_id: id, ...rest, importance: rest.required ? 'requirement' : 'preference'})),
  coverage: {candidate_count: 2, candidate_limit: 100, candidate_limit_reached: false}, next_cursor: next, candidates,
  result_statement: {limits: ['bounded_current_knowledge']}});

test('ac13 full unknown list: R13 unknowns plus criterion:<id> for each unknown judgment, in criteria order', () => {
  const value = candidate(A1, 0);
  assert.deepEqual(fullUnknowns(value), ['fees', 'audience_geography', 'criterion:c-product', 'criterion:c-fee']);
  assert.deepEqual(fullUnknowns({...value, judgments: value.judgments.map(j => ({...j, state: 'satisfied'}))}), ['fees', 'audience_geography']);
  assert.deepEqual(fullUnknowns({candidate_id: A2, support_state: 'unavailable', judgments: null, unknowns: null}), []);
  const curation = createCuration();
  assert.deepEqual(curation.payload(true), {selections: [], confirmed: true});
  curation.select(value);
  curation.select(candidate(A2, 1));
  curation.move(A2, -1);
  curation.cite(A1, O1, true);
  curation.cite(A1, I1, true);
  curation.setReason(A1, '');
  assert.deepEqual(curation.payload(true).selections.map(s => [s.candidate_id, s.reason, s.support_ids]), [[A2, null, []], [A1, null, [I1, O1]]]);
});

test('ac13 comparison view: criteria at the top, judgments by criterion ID, paging and the curation dialog with confirmation', async () => {
  const s = setup({search: `?view=comparison&campaign=${C}&comparison=${X}&shortlist=${S}`, routes: {
    [`GET /comparisons/${X}`]: governed(comparison([candidate(A1, 0)], '0'), ['recommend', 'inspect_candidate']),
    [`GET /comparisons/${X}?cursor=0`]: governed(comparison([candidate(A2, 1, {support_state: 'unavailable', judgments: null, unknowns: null,
      observation_ids: null, source_dates: null})]), ['recommend', 'inspect_candidate']),
    ...heads(1, 1),
    [`POST /shortlists/${S}/curations`]: receipt({status: 'confirmed', shortlist_id: S2, version: 2})}});
  await settle();
  assert.deepEqual(s.one('[data-criteria-top]').querySelectorAll('[data-criterion-id]').map(n => n.getAttribute('data-criterion-id')), ['c-brand', 'c-product', 'c-fee']);
  const judgments = s.one(`[data-candidate-id="${A1}"] [data-judgments]`).querySelectorAll('[data-judgment]');
  assert.deepEqual(judgments.map(n => [n.getAttribute('data-judgment'), n.getAttribute('data-state')]),
    [['c-brand', 'satisfied'], ['c-product', 'unknown'], ['c-fee', 'unknown']]);
  assert.equal(judgments[0].querySelector('[data-field="criterion"]').textContent, 'Brand mention');
  assert.equal(s.one(`[data-inspect="${A1}"]`).getAttribute('href'), `/?view=comparison&campaign=${C}&comparison=${X}&shortlist=${S}&candidate=${A1}`);
  assert.equal(s.one('[data-empty-selection]').textContent, catalogs.en['decisions.emptySelection']);
  s.check(s.one(`[data-select="${A1}"]`));
  s.type(s.one(`[data-curated="${A1}"] [data-input="reason"]`), '선택 이유 😀');
  s.check(s.one(`[data-curated="${A1}"] [data-cite="${I1}"]`));
  s.click('[data-next]');
  await settle();
  assert.ok(s.calls.some(call => call.path === `/comparisons/${X}?cursor=0`));
  assert.equal(s.one(`[data-candidate-id="${A1}"]`), null);
  assert.equal(s.one(`[data-candidate-id="${A2}"] [data-judgments]`), null);
  assert.equal(s.one(`[data-curated="${A1}"] [data-input="reason"]`).value, '선택 이유 😀', 'the draft stays across pages');
  s.check(s.one(`[data-select="${A2}"]`));
  s.click(`[data-curated="${A2}"] [data-move-up]`);
  assert.deepEqual(s.one('[data-curation-list]').querySelectorAll('[data-curated]').map(n => n.getAttribute('data-curated')), [A2, A1]);
  s.click('[data-submit="curation"]');
  await settle();
  assert.equal(s.posts().length, 0, 'no save without the explicit confirmation');
  assert.equal(s.one('[data-confirm-hint]').textContent, catalogs.en['decisions.confirmRequired']);
  s.check(s.one('[data-confirm]'));
  s.click('[data-submit="curation"]');
  await settle();
  const [call] = s.posts();
  assert.equal(call.path, `/shortlists/${S}/curations`);
  assert.deepEqual({target: call.body.target, expected_head: call.body.expected_head, payload: call.body.payload}, {target: null, expected_head: 1, payload: {
    selections: [{candidate_id: A2, reason: null, support_ids: [], acknowledged_unknowns: []},
      {candidate_id: A1, reason: '선택 이유 😀', support_ids: [I1], acknowledged_unknowns: ['fees', 'audience_geography', 'criterion:c-product', 'criterion:c-fee']}],
    confirmed: true}});
  assert.equal(s.place.href, `${ORIGIN}/?view=shortlist&campaign=${C}&shortlist=${S2}`);
  s.decisions.close();
});

test('ac13 curation: a confirmed empty selection is sent; a 409 keeps the selection and shows the heads', async () => {
  const s = setup({search: `?view=comparison&campaign=${C}&comparison=${X}&shortlist=${S}`, routes: {
    [`GET /comparisons/${X}`]: governed(comparison([candidate(A1, 0)])), ...heads(1, 1),
    [`POST /shortlists/${S}/curations`]: [refusal(409, {code: 'conflict', reason: 'shortlist_version_conflict', expected_head: 1, current_head: 2}),
      receipt({status: 'confirmed', shortlist_id: S2, version: 2})]}});
  await settle();
  s.check(s.one('[data-confirm]'));
  s.check(s.one(`[data-select="${A1}"]`));
  s.click('[data-submit="curation"]');
  await settle();
  assert.equal(s.one('[data-current-head]').getAttribute('data-current-head'), '2');
  assert.ok(s.one(`[data-curated="${A1}"]`), 'the selection stays');
  assert.equal(s.place.history.entries.length, 1);
  s.click(`[data-curated="${A1}"] [data-remove]`);
  assert.equal(s.one(`[data-select="${A1}"]`).checked, false);
  s.click('[data-submit="curation"]');
  await settle();
  assert.deepEqual(s.posts()[1].body.payload, {selections: [], confirmed: true});
  s.decisions.close();
});

const offer = (changes = {}) => read({event_id: E, task_id: T, outcome: 'usable_update', source_shortlist_id: S, method: 'deterministic',
  campaign: {campaign_id: C, brief_version: 2, shortlist_version: 1, brief_id: B2,
    interpretations: [{interpretation_id: I1, recorded_at: '2026-11-03T00:00:00+00:00'}, {interpretation_id: I2, recorded_at: '2026-11-04T00:00:00+00:00'}]},
  successor_shortlist_id: null, actions: [], ...changes}, ['accept_regeneration']);

test('ac13 offer view: accept sends R8 with the brief, both heads and the explicitly chosen interpretation', async () => {
  const s = setup({search: `?view=offer&offer=${E}`, routes: {
    [`GET /regeneration-offers/${E}`]: [offer(), read({...offer().data, successor_shortlist_id: S2, actions: [{request_id: 'r1',
      initiator: {actor_id: 'local-marketer', kind: 'human'}, producer: {actor_id: 'w', kind: 'automation'}, recorded_at: 't', outcome: {status: 'generated'}}]})],
    [`POST /regeneration-offers/${E}/accept`]: receipt({status: 'generated', regeneration_request_id: X, successor_shortlist_id: S2, reason: null})}});
  await settle();
  assert.equal(s.one('[data-outcome]').textContent, catalogs.en['decisions.outcome.usable_update']);
  assert.equal(s.one('[data-saved-method]').textContent, catalogs.en['decisions.method.deterministic']);
  assert.equal(s.one('[data-chosen]').getAttribute('data-chosen'), 'human');
  s.click(`[data-use-interpretation="${I2}"]`);
  s.click('[data-submit="accept"]');
  await settle();
  const [call] = s.posts();
  assert.equal(call.path, `/regeneration-offers/${E}/accept`);
  assert.deepEqual({target: call.body.target, expected_head: call.body.expected_head, payload: call.body.payload},
    {target: B2, expected_head: {brief_version: 2, shortlist_version: 1}, payload: {interpretation_id: I2}});
  assert.equal(s.one(`[data-receipt] [data-successor-link="${S2}"]`).getAttribute('href'), `/?view=shortlist&campaign=${C}&shortlist=${S2}`);
  assert.equal(s.one('[data-accept]').hasAttribute('hidden'), true, 'the second read has no accept action');

  const closed = setup({search: `?view=offer&offer=${E}`, routes: {[`GET /regeneration-offers/${E}`]: read({...offer().data, successor_shortlist_id: S2})}});
  await settle();
  assert.equal(closed.one('[data-accept]').hasAttribute('hidden'), true);
  closed.click('[data-submit="accept"]');
  await settle();
  assert.equal(closed.posts().length, 0);
});

test('ac13 screens build text nodes only and keep no value in browser storage', async () => {
  const s = setup({search: `?view=shortlist&campaign=${C}&shortlist=${S}`, routes: {[`GET /shortlists/${S}`]: governed(shortlist({
    selected: [item({reason: '<img src=x onerror=alert(1)>'})]}))}});
  await settle();
  assert.equal(s.one('[data-field="reason"]').textContent, '<img src=x onerror=alert(1)>');
  assert.ok(!inventory(s.document).tags.has('IMG'));
  const directory = new URL('../../src/smi_review/static/client/', import.meta.url);
  const names = (await readdir(directory)).filter(name => /^decision/.test(name));
  assert.ok(names.length >= 5);
  for (const name of [...names, 'entry.mjs']) {
    const source = await readFile(new URL(name, directory), 'utf8');
    assert.ok(!/\b(?:localStorage|sessionStorage|indexedDB)\s*[.[(]|innerHTML|insertAdjacentHTML|outerHTML/.test(source), name);
  }
  s.decisions.close();
});

test('ac13 every module that entry.mjs loads is in the served bundled asset list of http.py', async () => {
  const directory = new URL('../../src/smi_review/static/client/', import.meta.url);
  const python = await readFile(new URL('../../src/smi_review/http.py', import.meta.url), 'utf8');
  const block = python.slice(python.indexOf('BUNDLED_ASSETS'), python.indexOf('def asset_response'));
  const served = new Set([...block.matchAll(/'([a-z0-9-]+\.mjs)'/g)].map(match => match[1]));
  assert.ok(served.has('entry.mjs') && served.has('decisions.mjs'));
  const seen = new Set(), queue = ['entry.mjs'];
  while (queue.length) {
    const name = queue.pop();
    if (seen.has(name)) continue;
    seen.add(name);
    const source = await readFile(new URL(name, directory), 'utf8');
    for (const [, imported] of source.matchAll(/from '\.\/([^']+)'/g)) queue.push(imported);
  }
  assert.ok(seen.size >= 12, [...seen].join());
  for (const name of seen) assert.ok(served.has(name), name);
});

test('s12-r1-c8 shortlist view: labels come from the criteria at the top; next and previous load the selected pages', async () => {
  const first = shortlist({selected: [item()], selected_count: 2, next_cursor: '0'});
  const second = shortlist({selected: [item({candidate_id: A2, position: 1, reason: 'Second reason',
    rationale: [{criterion_id: 'c-fee', state: 'unknown', review_status: 'provisional', acknowledged: false}]})], selected_count: 2, next_cursor: null});
  const s = setup({search: `?view=shortlist&campaign=${C}&shortlist=${S}`, routes: {
    [`GET /shortlists/${S}`]: governed(first, ['open_comparison']), [`GET /shortlists/${S}?cursor=0`]: governed(second, ['open_comparison'])}});
  await settle();
  const judgment = s.one(`[data-selected-id="${A1}"] [data-judgment="c-brand"]`);
  assert.equal(judgment.textContent, 'Brand mention · satisfied');
  assert.equal(judgment.getAttribute('data-state'), 'satisfied');
  assert.equal(s.one('[data-previous]'), null);
  s.click('[data-next]');
  await settle();
  assert.equal(s.calls.at(-1).path, `/shortlists/${S}?cursor=0`);
  assert.equal(s.one(`[data-selected-id="${A1}"]`), null);
  assert.equal(s.one(`[data-selected-id="${A2}"] [data-judgment="c-fee"]`).textContent, 'Fee · unknown');
  assert.equal(s.one('[data-next]'), null);
  s.click('[data-previous]');
  await settle();
  assert.equal(s.calls.at(-1).path, `/shortlists/${S}`);
  assert.ok(s.one(`[data-selected-id="${A1}"]`));
  s.decisions.close();
});

test('s12-r1-c8 the saved acknowledgements join the other codes and each acknowledged judgment, in criteria order', () => {
  assert.deepEqual(savedAcknowledged({acknowledged_unknowns: ['fees'], rationale: [
    {criterion_id: 'c-brand', state: 'satisfied', acknowledged: false}, {criterion_id: 'c-fee', state: 'unknown', acknowledged: true},
    {criterion_id: 'c-product', state: 'unknown', acknowledged: true}]}), ['fees', 'criterion:c-fee', 'criterion:c-product']);
  assert.deepEqual(savedAcknowledged({acknowledged_unknowns: ['fees'], rationale: null}), ['fees']);
  assert.deepEqual(savedAcknowledged({acknowledged_unknowns: {state: 'unreadable', code: 'shortlist_unreadable'}, rationale: null}), []);
});

test('s12-r1-c8 readAllSelected reads every page of 23 in rank order and stops on the first failure', async () => {
  const pages = {[`/shortlists/${S}?limit=23`]: {kind: 'read', data: {selected: [{candidate_id: A1}], next_cursor: '22'}},
    [`/shortlists/${S}?limit=23&cursor=22`]: {kind: 'read', data: {selected: [{candidate_id: A2}], next_cursor: null}}};
  const paths = [];
  const api = {read: async path => { paths.push(path); return pages[path]; }};
  assert.deepEqual(await readAllSelected(api, S), {kind: 'read', selected: [{candidate_id: A1}, {candidate_id: A2}]});
  assert.deepEqual(paths, [`/shortlists/${S}?limit=23`, `/shortlists/${S}?limit=23&cursor=22`]);
  const failure = {kind: 'error', error: {code: 'unavailable'}};
  pages[`/shortlists/${S}?limit=23&cursor=22`] = failure;
  assert.equal(await readAllSelected(api, S), failure);
});

test('s12-r2-c2 readAllSelected follows pages that stop before 1 MiB with fewer than 23 items', async () => {
  const ids = Array.from({length: 13}, (_, index) => `66666666-6666-4666-8666-6666666667${String(index).padStart(2, '0')}`);
  const pages = {[`/shortlists/${S}?limit=23`]: {kind: 'read', data: {selected: ids.slice(0, 5).map(id => ({candidate_id: id})), next_cursor: '4'}},
    [`/shortlists/${S}?limit=23&cursor=4`]: {kind: 'read', data: {selected: ids.slice(5, 10).map(id => ({candidate_id: id})), next_cursor: '9'}},
    [`/shortlists/${S}?limit=23&cursor=9`]: {kind: 'read', data: {selected: ids.slice(10).map(id => ({candidate_id: id})), next_cursor: null}}};
  const paths = [];
  const api = {read: async path => { paths.push(path); return pages[path]; }};
  const result = await readAllSelected(api, S);
  assert.deepEqual(result.selected.map(item => item.candidate_id), ids);
  assert.deepEqual(paths, [`/shortlists/${S}?limit=23`, `/shortlists/${S}?limit=23&cursor=4`, `/shortlists/${S}?limit=23&cursor=9`]);
});

test('s12-r1-c4 every malformed decision ID shows not found without a request, whichever screen the view selects', async () => {
  for (const search of ['?campaign=oops', '?view=new-brief&campaign=oops', `?campaign=${C}&brief=oops`,
    `?view=shortlist&campaign=${C}&shortlist=${S}&brief=oops`, `?view=comparison&comparison=${X}&offer=oops`,
    `?view=offer&offer=${E}&shortlist=oops`, `?view=interpretation&campaign=${C}&brief=${B}&comparison=oops`,
    `?view=edit-brief&campaign=${C}&offer=oops`]) {
    const s = setup({search});
    await settle();
    assert.equal(s.calls.length, 0, search);
    assert.equal(s.one('[data-view-state="not-found"]').textContent, catalogs.en['decisions.state.notFound'], search);
  }
});

test('s12-r3-c4 readHeads uses the S12 history reads, not the S10 campaign read', async () => {
  const tooLarge = [500, readError('response_too_large', null, 'none')];
  const latest = read({briefs: [{brief_id: B, version: 2, status: 'current', objective: 'Second', target_market: 'KR', recorded_by: 'm',
    actor_kind: 'human', recorded_at: 'r2'}], next_cursor: '2'});
  const routes = {[`GET /campaigns/${C}`]: tooLarge, [`GET /campaigns/${C}/briefs?limit=1`]: latest,
    [`GET /campaigns/${C}/shortlists?limit=1`]: read({shortlists: [], next_cursor: null}),
    [`GET /briefs/${B}`]: brief({version: 2, current_brief_version: 2}),
    [`POST /campaigns/${C}/recommendations`]: receipt({status: 'blocked', assessment_id: X, shortlist_id: null, version: null,
      reason: 'model_route_unavailable', disposition: null})};
  const edit = setup({search: `?view=edit-brief&campaign=${C}`, routes});
  await settle();
  assert.equal(edit.one('[data-input="objective"]').value, W1.objective, 'the edit-brief form builds');
  assert.ok(!edit.calls.some(call => call.path === `/campaigns/${C}`), 'no S10 campaign read');

  const s = setup({search: `?view=interpretation&campaign=${C}&brief=${B}`, routes});
  await settle();
  s.check(s.one('[data-method="deterministic"]'));
  s.click('[data-submit="recommend"]');
  await settle();
  const [recommend] = s.posts();
  assert.deepEqual(recommend.body.expected_head, {brief_version: 2, shortlist_version: 0});
  assert.ok(!s.calls.some(call => call.path === `/campaigns/${C}`), 'no S10 campaign read');
});

// --- S12-parity: fields and actions of the retired legacy pages (rows E91-E97) ---------------------------------------

const OPTIONS = {default_catalog_id: 'k-second', catalogs: [{catalog_id: 'beauty-v1'}, {catalog_id: 'k-second'}], catalog_count: 2, catalogs_truncated: false};

test('s12-p1 new brief: the default catalog is filled, the other catalogs are offered and the choice is sent (R18)', async () => {
  const s = setup({search: '?view=new-brief', routes: {'GET /brief-options': read(OPTIONS),
    'POST /campaigns': receipt({status: 'created', campaign_id: C, brief_id: B, brief_version: 1}), [`GET /briefs/${B}`]: brief(), ...heads()}});
  await settle();
  assert.equal(s.calls[0].path, '/brief-options');
  const select = s.one('[data-input="catalog_id"]');
  assert.equal(select.tagName, 'SELECT');
  assert.equal(select.value, 'k-second', 'the configured default fills the form');
  assert.deepEqual(select.querySelectorAll('option').map(node => node.getAttribute('value')), ['beauty-v1', 'k-second']);
  select.value = 'beauty-v1';
  select.dispatchEvent(new Event('change'));
  s.click('[data-submit]');
  await settle();
  assert.equal(s.posts()[0].body.payload.brief.catalog_id, 'beauty-v1');
});

test('s12-p1 new brief without a catalog shows the setup guidance and no form', async () => {
  const s = setup({search: '?view=new-brief', routes: {'GET /brief-options': read({default_catalog_id: null, catalogs: [], catalog_count: 0,
    catalogs_truncated: false})}});
  await settle();
  assert.equal(s.one('[data-setup] h3').textContent, catalogs.en['campaigns.inputsRequired']);
  assert.ok(s.one('[data-setup] pre').textContent.includes('uv run smi-ingest register-catalog'));
  assert.equal(s.one('[data-brief-form]'), null);
});

test('s12-p1 new brief keeps a typed catalog when the options read is refused', async () => {
  const s = setup({search: '?view=new-brief', routes: {'GET /brief-options': readError('unavailable', null)}});
  await settle();
  assert.ok(s.one('[data-error]'));
  assert.equal(s.one('[data-input="catalog_id"]').tagName, 'INPUT');
});

// S12-P4: the catalog choices of the retired brief form.
const choices = (catalog, brands, products, extra = {}) => ({default_catalog_id: 'beauty-v1', catalogs: [{catalog_id: 'beauty-v1'}, {catalog_id: 'k-second'}],
  catalog_count: 2, catalogs_truncated: false, catalog_id: catalog, brands, brand_count: brands.length, brands_truncated: false,
  products, product_count: products.length, products_truncated: false,
  topics: [{topic_id: 'cushion-foundation', name: 'Cushion foundation mention'}], topic_count: 1, topics_truncated: false,
  markers: [{marker: 'kana'}, {marker: 'pr_marker'}, {marker: 'qoo10_reference'}], marker_count: 3, markers_truncated: false, ...extra});
const BEAUTY = choices('beauty-v1', [{brand_id: 'aprilskin', name: 'APRILSKIN'}, {brand_id: 'tirtir', name: 'TIRTIR'}], [
  {product_id: 'aprilskin-hero-cushion', name: 'Hero Cushion', brand_id: 'aprilskin', specificity: 'family'},
  {product_id: 'aprilskin-magic-snow-cushion', name: 'Magic Snow Cushion', brand_id: 'aprilskin', specificity: 'family'},
  {product_id: 'tirtir-mask-fit-red-cushion', name: 'Mask Fit Red Cushion', brand_id: 'tirtir', specificity: 'variant'}]);
const SECOND = choices('k-second', [{brand_id: 'b1-orbelle', name: 'Orbelle'}], [
  {product_id: 'p1-lumen-serum', name: 'Lumen Serum', brand_id: 'b1-orbelle', specificity: 'family'}]);
const productsChecked = s => s.root.querySelectorAll('[data-product-choice]').filter(node => node.checked).map(node => node.getAttribute('data-product-choice'));

test('s12-parity new brief offers the catalog brands and products and starts with the old starting document (R18)', async () => {
  const s = setup({search: '?view=new-brief', routes: {'GET /brief-options': read(BEAUTY),
    'POST /campaigns': receipt({status: 'created', campaign_id: C, brief_id: B, brief_version: 1}), [`GET /briefs/${B}`]: brief(), ...heads()}});
  await settle();
  const input = name => s.one(`[data-input="${name}"]`);
  const brand = s.one('[data-brand-choice]');
  assert.equal(brand.tagName, 'SELECT');
  assert.deepEqual(brand.querySelectorAll('option').map(node => [node.getAttribute('value'), node.textContent]),
    [['', catalogs.en['decisions.option.typed']], ['aprilskin', 'APRILSKIN'], ['tirtir', 'TIRTIR']]);
  assert.equal(brand.value, 'aprilskin', 'the first brand starts the form');
  assert.equal(input('brand_id').value, 'aprilskin');
  const product = id => s.one(`[data-product-choice="${id}"]`);
  assert.equal(product('aprilskin-hero-cushion').parentNode.textContent, 'Hero Cushion · ' + catalogs.en['decisions.specificity.family']);
  assert.equal(product('tirtir-mask-fit-red-cushion').parentNode.textContent, 'Mask Fit Red Cushion · ' + catalogs.en['decisions.specificity.variant']);
  assert.equal(product('tirtir-mask-fit-red-cushion').parentNode.getAttribute('data-brand'), 'tirtir');
  assert.deepEqual(productsChecked(s), ['aprilskin-hero-cushion'], 'the first product of the first brand starts the form');
  assert.equal(input('product_ids').value, 'aprilskin-hero-cushion');
  assert.deepEqual(['criterion_id', 'criterion_label', 'criterion_kind', 'criterion_value'].map(name => input(name).value),
    ['relevance', catalogs.en['decisions.start.product'], 'product_mention', 'aprilskin-hero-cushion']);
  assert.equal(input('criterion_required').checked, true);
  assert.equal(input('platforms').value, 'tiktok');
  const values = s.one('[data-catalog-values]');
  assert.equal(values.tagName, 'DATALIST');
  assert.equal(input('criterion_value').getAttribute('list'), values.getAttribute('id'));
  assert.deepEqual(values.querySelectorAll('option').map(node => [node.getAttribute('value'), node.textContent]), [
    ['aprilskin', 'APRILSKIN'], ['tirtir', 'TIRTIR'], ['aprilskin-hero-cushion', 'Hero Cushion'], ['aprilskin-magic-snow-cushion', 'Magic Snow Cushion'],
    ['tirtir-mask-fit-red-cushion', 'Mask Fit Red Cushion'], ['cushion-foundation', 'Cushion foundation mention'],
    ['kana', catalogs.en['decisions.marker.kana']], ['pr_marker', catalogs.en['decisions.marker.pr_marker']],
    ['qoo10_reference', catalogs.en['decisions.marker.qoo10_reference']]]);
  assert.equal(s.one('[data-truncated]'), null, 'no list is truncated');
  brand.value = 'tirtir';
  brand.dispatchEvent(new Event('change'));
  assert.equal(input('brand_id').value, 'tirtir');
  s.check(product('aprilskin-hero-cushion'), false);
  s.check(product('tirtir-mask-fit-red-cushion'));
  assert.equal(input('product_ids').value, 'tirtir-mask-fit-red-cushion');
  s.type(input('objective'), 'Objective');
  s.type(input('target_market'), 'JP');
  s.click('[data-submit]');
  await settle();
  const sent = s.posts()[0].body.payload.brief;
  assert.deepEqual([sent.catalog_id, sent.brand_id, sent.product_ids, sent.platforms], ['beauty-v1', 'tirtir', ['tirtir-mask-fit-red-cushion'], ['tiktok']]);
  assert.deepEqual(sent.criteria, [{id: 'relevance', label: catalogs.en['decisions.start.product'], kind: 'product_mention',
    value: 'aprilskin-hero-cushion', required: true, operator: 'include', unknown_handling: 'acknowledge'}]);
});

test('s12-parity new brief keeps typed entry beside the catalog choices', async () => {
  const s = setup({search: '?view=new-brief', routes: {'GET /brief-options': read(BEAUTY),
    'POST /campaigns': receipt({status: 'created', campaign_id: C, brief_id: B, brief_version: 1}), [`GET /briefs/${B}`]: brief(), ...heads()}});
  await settle();
  const input = name => s.one(`[data-input="${name}"]`);
  s.type(input('brand_id'), 'brand-not-listed');
  assert.equal(s.one('[data-brand-choice]').value, '', 'a typed ID that is not in the list shows the typed option');
  s.type(input('product_ids'), 'product-not-listed, aprilskin-magic-snow-cushion');
  assert.deepEqual(productsChecked(s), ['aprilskin-magic-snow-cushion']);
  s.type(input('criterion_value'), 'value-not-listed');
  s.click('[data-submit]');
  await settle();
  const sent = s.posts()[0].body.payload.brief;
  assert.deepEqual([sent.brand_id, sent.product_ids, sent.criteria[0].value],
    ['brand-not-listed', ['product-not-listed', 'aprilskin-magic-snow-cushion'], 'value-not-listed']);
});

test('s12-parity new brief says when a catalog list is truncated, and a catalog change reads the choices of that catalog', async () => {
  const wide = {...BEAUTY, brand_count: 51, brands_truncated: true, product_count: 70, products_truncated: true};
  const s = setup({search: '?view=new-brief', locale: 'ko', routes: {'GET /brief-options': read(wide), 'GET /brief-options?catalog_id=k-second': read(SECOND)}});
  await settle();
  assert.equal(s.one('[data-truncated="brands"]').textContent, catalogs.ko['decisions.truncated.brands'].replace('{shown}', '2').replace('{count}', '51'));
  assert.equal(s.one('[data-truncated="products"]').textContent, catalogs.ko['decisions.truncated.products'].replace('{shown}', '3').replace('{count}', '70'));
  assert.equal(s.one('[data-truncated="topics"]'), null);
  s.translator.set('en');
  assert.equal(s.one('[data-truncated="brands"]').textContent, 'Shows the first 2 of 51 brands. Type the ID of another brand.');
  const catalog = s.one('[data-input="catalog_id"]');
  catalog.value = 'k-second';
  catalog.dispatchEvent(new Event('change'));
  await settle();
  assert.equal(s.calls.at(-1).path, '/brief-options?catalog_id=k-second');
  assert.deepEqual(s.one('[data-brand-choice]').querySelectorAll('option').map(node => node.getAttribute('value')), ['', 'b1-orbelle']);
  assert.equal(s.one('[data-input="brand_id"]').value, 'b1-orbelle', 'an unchanged starting document follows the catalog');
  assert.deepEqual(productsChecked(s), ['p1-lumen-serum']);
  assert.equal(s.one('[data-input="criterion_value"]').value, 'p1-lumen-serum');
  assert.equal(s.one('[data-truncated]'), null);
  assert.equal(s.one('[data-input="catalog_id"]').value, 'k-second');
});

test('s12-parity a catalog change keeps a changed draft, and a brand-only catalog starts with a brand criterion', async () => {
  const brandOnly = choices('k-second', [{brand_id: 'b1-orbelle', name: 'Orbelle'}], []);
  const s = setup({search: '?view=new-brief', routes: {'GET /brief-options': read(BEAUTY), 'GET /brief-options?catalog_id=k-second': read(brandOnly)}});
  await settle();
  s.type(s.one('[data-input="brand_id"]'), 'my-brand');
  const catalog = s.one('[data-input="catalog_id"]');
  catalog.value = 'k-second';
  catalog.dispatchEvent(new Event('change'));
  await settle();
  assert.equal(s.one('[data-input="brand_id"]').value, 'my-brand', 'a changed draft stays');
  assert.equal(s.one('[data-input="product_ids"]').value, 'aprilskin-hero-cushion');
  assert.equal(s.one('[data-input="catalog_id"]').value, 'k-second');
  const unlisted = setup({search: '?view=new-brief', routes: {'GET /brief-options': read({...BEAUTY, catalog_id: null, brands: [], products: [],
    default_catalog_id: 'k-second'}), 'GET /brief-options?catalog_id=beauty-v1': read(BEAUTY)}});
  await settle();
  assert.equal(unlisted.one('[data-brand-choice]'), null, 'no choices without a listed catalog');
  unlisted.type(unlisted.one('[data-input="brand_id"]'), 'typed-brand');
  const select = unlisted.one('[data-input="catalog_id"]');
  select.value = 'beauty-v1';
  select.dispatchEvent(new Event('change'));
  await settle();
  assert.equal(unlisted.one('[data-input="brand_id"]').value, 'typed-brand', 'a typed draft stays when the first read gave no choices');
  assert.equal(unlisted.one('[data-brand-choice]').value, '');
  const fresh = setup({search: '?view=new-brief', routes: {'GET /brief-options': read({...brandOnly, default_catalog_id: 'k-second'})}});
  await settle();
  assert.deepEqual(['brand_id', 'product_ids', 'criterion_kind', 'criterion_label', 'criterion_value'].map(name => fresh.one(`[data-input="${name}"]`).value),
    ['b1-orbelle', '', 'brand_mention', catalogs.en['decisions.start.brand'], 'b1-orbelle']);
});

test('s12-parity the revise form offers the choices of the brief catalog and keeps the saved document', async () => {
  const saved = choices('beauty-v1', [{brand_id: 'B1', name: 'Brand One'}, {brand_id: 'B2', name: 'Brand Two'}],
    [{product_id: 'P1', name: 'Product One', brand_id: 'B1', specificity: 'family'}, {product_id: 'P2', name: 'Product Two', brand_id: 'B1', specificity: 'variant'}]);
  const s = setup({search: `?view=edit-brief&campaign=${C}`, routes: {...heads(1, 0), [`GET /briefs/${B}`]: brief(),
    'GET /brief-options?catalog_id=beauty-v1': read(saved)}});
  await settle();
  assert.ok(s.calls.some(call => call.path === '/brief-options?catalog_id=beauty-v1'));
  assert.equal(s.one('[data-brand-choice]').value, 'B1');
  assert.deepEqual(productsChecked(s), ['P1']);
  assert.deepEqual(['brand_id', 'product_ids', 'criterion_id'].map(name => s.one(`[data-input="${name}"]`).value), ['B1', 'P1', 'c-brand'],
    'the saved document stays; no starting document');
  assert.equal(s.one('[data-input="catalog_id"]').tagName, 'INPUT', 'the revise form keeps the saved catalog as text');
});

test('s12-p2 s12-p3 campaign screen: comparisons newest first with links and paging, and the ranking assessments (R19)', async () => {
  const comparison = (id, at) => ({comparison_id: id, brief_id: B, source_mode: 'current_knowledge', method_version: 'm-v1',
    prepared_by: 'local-preparation-worker', actor_kind: 'automation', prepared_at: at});
  const rankings = {ranking_assessments: [
    {assessment_id: A1, comparison_id: X, shortlist_id: S, status: 'succeeded', reason: null, operation_id: O1, recorded_at: 'r2', finished_at: 'f2',
      configuration: {method_version: 'ranking-method-v1', schema_version: 'ranking-schema-v1', ranking_profile: {version: 'ranking-profile-v1'},
        model: 'synthetic-responses-model-v1', model_version: 'synthetic-model-revision-v1', execution_mode: 'simulated'}},
    {assessment_id: A2, comparison_id: E, shortlist_id: null, status: 'blocked', reason: 'model_route_unavailable', operation_id: null,
      configuration: null, recorded_at: 'r1', finished_at: 'f1'}], ranking_assessment_count: 25, ranking_assessments_truncated: true};
  const s = setup({search: `?campaign=${C}`, routes: {
    [`GET /campaigns/${C}/briefs`]: read({briefs: [], next_cursor: null}), [`GET /campaigns/${C}/shortlists`]: read({shortlists: [], next_cursor: null}),
    [`GET /campaigns/${C}/comparisons`]: read({comparisons: [comparison(X, 'p2')], next_cursor: X, ...rankings}),
    [`GET /campaigns/${C}/comparisons?cursor=${X}`]: read({comparisons: [comparison(E, 'p1')], next_cursor: null, ...rankings})}});
  await settle();
  const ids = () => s.root.querySelectorAll('[data-comparison-id]').map(node => node.getAttribute('data-comparison-id'));
  assert.deepEqual(ids(), [X]);
  assert.equal(s.one(`[data-comparison-id="${X}"] a`).getAttribute('href'), `/?view=comparison&campaign=${C}&comparison=${X}`);
  assert.equal(s.one(`[data-comparison-id="${X}"] [data-source-mode]`).textContent, catalogs.en['campaigns.modeCurrent']);
  s.click('[data-comparison-history] [data-more]');
  await settle();
  assert.deepEqual(ids(), [X, E]);
  assert.deepEqual(s.root.querySelectorAll('[data-assessment-id]').map(node => node.getAttribute('data-assessment-id')), [A1, A2],
    'the newest assessments are shown one time');
  const first = s.one(`[data-assessment-id="${A1}"]`);
  assert.equal(first.querySelector('[data-status]').textContent, catalogs.en['decisions.status.succeeded']);
  assert.equal(first.querySelector('[data-cost]').getAttribute('href'), `/costs/${O1}`);
  assert.equal(first.querySelector('[data-saved-result]').getAttribute('href'), `/?view=shortlist&campaign=${C}&shortlist=${S}`);
  assert.deepEqual(first.querySelector('[data-configuration]').querySelectorAll('code').map(node => node.textContent),
    ['ranking-method-v1', 'synthetic-responses-model-v1', 'synthetic-model-revision-v1', 'simulated']);
  const second = s.one(`[data-assessment-id="${A2}"]`);
  assert.equal(second.querySelector('[data-reason-code]').textContent, 'model_route_unavailable');
  assert.equal(second.querySelector('[data-cost]'), null);
  assert.equal(second.querySelector('[data-saved-result]'), null);
  assert.equal(s.one('[data-ranking-truncated]').textContent, s.translator.t('decisions.rankingTruncated', {shown: 2, count: 25}));
});

test('s12-gate8 campaign screen: a ranking configuration that the reply budget made unreadable shows the unreadable text (R19)', async () => {
  const item = (id, configuration) => ({assessment_id: id, comparison_id: X, shortlist_id: null, status: 'blocked', reason: 'model_route_unavailable',
    operation_id: null, configuration, recorded_at: 'r1', finished_at: 'f1'});
  const s = setup({search: `?campaign=${C}`, routes: {
    [`GET /campaigns/${C}/briefs`]: read({briefs: [], next_cursor: null}), [`GET /campaigns/${C}/shortlists`]: read({shortlists: [], next_cursor: null}),
    [`GET /campaigns/${C}/comparisons`]: read({comparisons: [], next_cursor: null,
      ranking_assessments: [item(A1, {state: 'unreadable', code: 'comparison_unreadable'}), item(A2, null)],
      ranking_assessment_count: 2, ranking_assessments_truncated: false})}});
  await settle();
  assert.deepEqual(s.root.querySelectorAll('[data-assessment-id]').map(node => node.getAttribute('data-assessment-id')), [A1, A2]);
  assert.equal(s.one(`[data-assessment-id="${A1}"] [data-unreadable]`).textContent, catalogs.en['decisions.unreadable.comparison_unreadable']);
  assert.equal(s.one(`[data-assessment-id="${A2}"] [data-unreadable]`), null);
  assert.equal(s.root.querySelectorAll('[data-ranking-truncated]').length, 0);
});

test('s12-parity interpretation screen: the route state (R9) and the model configuration, cost link and usage (R12)', async () => {
  const s = setup({search: `?view=interpretation&campaign=${C}&brief=${B}&interpretation=${I1}`, routes: {
    [`GET /briefs/${B}`]: brief({interpretation_route: {status: 'configured', execution_mode: 'simulated', reason: null}}), ...heads(1, 0),
    [`GET /interpretations/${I1}`]: read({interpretation_id: I1, brief_id: B, status: 'succeeded', reason: null, selectable: false,
      producer: {actor_id: 'campaign-criteria-model', kind: 'automation'}, generated_criteria: [], operation_id: O1,
      configuration: {model: 'synthetic-responses-model-v1', model_version: 'synthetic-model-revision-v1', method_version: 'campaign-criteria-responses-v1',
        schema_version: 'campaign-generated-criteria-v1', execution: 'simulated_only'}, usage: {input_tokens: 120, output_tokens: 30}})}});
  await settle();
  assert.equal(s.one('[data-interpretation-route]').getAttribute('data-interpretation-route'), 'simulated');
  assert.equal(s.one('[data-interpretation-route]').textContent, catalogs.en['decisions.route.simulated']);
  assert.deepEqual(s.one('[data-interpretation] [data-configuration]').querySelectorAll('code').map(node => node.textContent),
    ['synthetic-responses-model-v1', 'synthetic-model-revision-v1', 'campaign-criteria-responses-v1', 'campaign-generated-criteria-v1', 'simulated_only']);
  assert.equal(s.one('[data-interpretation] [data-cost]').getAttribute('href'), `/costs/${O1}`);
  assert.equal(s.one('[data-interpretation] [data-usage]').textContent, s.translator.t('decisions.usage', {input: 120, output: 30}));

  for (const [route, state] of [[{status: 'unavailable', execution_mode: null, reason: 'model_route_unavailable'}, 'unavailable'],
    [{status: 'configured', execution_mode: 'provider', reason: null}, 'provider']]) {
    const other = setup({search: `?view=interpretation&campaign=${C}&brief=${B}`, routes: {[`GET /briefs/${B}`]: brief({interpretation_route: route}), ...heads(1, 0)}});
    await settle();
    assert.equal(other.one('[data-interpretation-route]').getAttribute('data-interpretation-route'), state);
    assert.equal(other.one('[data-interpretation-route]').textContent, catalogs.en[`decisions.route.${state}`]);
    if (route.reason) assert.equal(other.one('[data-route-reason]').textContent, route.reason);
    other.decisions.close();
  }
});

test('s12-parity shortlist view: the discovery task state, outcome and reason (R14)', async () => {
  const disposition = {status: 'submitted', reason: null, task_id: T,
    task: {execution_state: 'waiting', outcome: null, reason: 'cost_allowance_exhausted'}};
  const s = setup({search: `?view=shortlist&campaign=${C}&shortlist=${S}`, routes: {[`GET /shortlists/${S}`]: governed(shortlist({disposition}), [])}});
  await settle();
  assert.equal(s.one('[data-task]').getAttribute('href'), `/tasks/${T}`);
  assert.equal(s.one('[data-task-state]').textContent, catalogs.en['decisions.execution.waiting']);
  assert.equal(s.one('[data-task-outcome]').textContent, catalogs.en['decisions.execution.pending']);
  assert.equal(s.one('[data-task-reason]').textContent, 'cost_allowance_exhausted');
  const done = setup({search: `?view=shortlist&campaign=${C}&shortlist=${S}`, routes: {[`GET /shortlists/${S}`]: governed(shortlist({disposition:
    {...disposition, task: {execution_state: 'completed', outcome: 'partial_update', reason: null}}}), [])}});
  await settle();
  assert.equal(done.one('[data-task-outcome]').textContent, catalogs.en['decisions.outcome.partial_update']);
  assert.equal(done.one('[data-task-reason]'), null);
});

test('s12-parity offer view: a 409 keeps the request ID; reload reads the current context and the next accept is a new request', async () => {
  const current = read({...offer().data, campaign: {...offer().data.campaign, brief_version: 3}}, ['accept_regeneration']);
  const s = setup({search: `?view=offer&offer=${E}`, routes: {[`GET /regeneration-offers/${E}`]: [offer(), current],
    [`POST /regeneration-offers/${E}/accept`]: [refusal(409, {code: 'conflict', reason: 'brief_version_conflict', expected_head: 2, current_head: 3}),
      receipt({status: 'generated', regeneration_request_id: X, successor_shortlist_id: S2, reason: null})]}});
  await settle();
  s.click('[data-submit="accept"]');
  await settle();
  const first = s.posts()[0];
  assert.equal(s.one('[data-accept] [data-request-id]').textContent, first.body.request_id, 'the refused request ID stays on the screen');
  assert.equal(s.one('[data-reload]').textContent, catalogs.en['decisions.reload']);
  s.click('[data-reload]');
  await settle();
  s.click('[data-submit="accept"]');
  await settle();
  const second = s.posts()[1];
  assert.notEqual(second.body.request_id, first.body.request_id, 'the request after the reload is a new request');
  assert.deepEqual(second.body.expected_head, {brief_version: 3, shortlist_version: 1});
});
