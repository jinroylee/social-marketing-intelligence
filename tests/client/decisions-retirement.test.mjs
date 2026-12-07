/** S12 AC15 client parity after the legacy campaign pages are retired: the campaign history keeps the links
 * to the task form, the planning page and the frozen-dataset form, and the curation dialog starts from the
 * saved selections and order of its source revision (the legacy `/comparisons/{id}?shortlist_id=` form). */
import test from 'node:test';
import assert from 'node:assert/strict';
import {createApi} from '../../src/smi_review/static/client/api.mjs';
import {createFreshness} from '../../src/smi_review/static/client/freshness.mjs';
import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import {catalogs} from '../../src/smi_review/static/client/catalogs.mjs';
import {mountDecisions} from '../../src/smi_review/static/client/decisions.mjs';
import {createCuration} from '../../src/smi_review/static/client/decision-results.mjs';
import {BASE, clock} from './fixtures.mjs';
import {createDocument, location} from './dom.mjs';

const ORIGIN = 'http://127.0.0.1:1';
const C = '11111111-1111-4111-8111-111111111111', B = '22222222-2222-4222-8222-222222222222';
const X = '33333333-3333-4333-8333-333333333333', S = '44444444-4444-4444-8444-444444444444';
const S2 = '44444444-4444-4444-8444-444444444445', I1 = '55555555-5555-4555-8555-555555555555';
const I2 = '55555555-5555-4555-8555-555555555556', I3 = '55555555-5555-4555-8555-555555555557';
const A1 = '66666666-6666-4666-8666-666666666661', A2 = '66666666-6666-4666-8666-666666666662';
const A3 = '66666666-6666-4666-8666-666666666663';
const settle = async () => { for (let i = 0; i < 12; i++) await new Promise(resolve => setImmediate(resolve)); };
const base = {api_version: 1, correlation_id: '12345678-1234-1234-1234-123456789abc', checked_at: new Date(BASE).toISOString()};
const read = (data, actions = []) => ({...base, kind: 'read', data, allowed_actions: actions, content_state: 'source_free', frontier: null, display_valid_until: null});
const governed = (data, actions = []) => ({...base, kind: 'read', data, allowed_actions: actions, content_state: 'governed',
  frontier: {evidence: 'opaque-z'}, display_valid_until: new Date(BASE + 30_000).toISOString()});
const receipt = value => body => ({...base, kind: 'command', request_id: body.request_id, data: {}, receipt: value, content_state: 'source_free',
  frontier: null, display_valid_until: null, allowed_actions: []});

function setup(search, routes, locale = 'en') {
  const document = createDocument(['data-workspace-index', 'data-workspace-detail', 'data-decisions']);
  const time = clock(), events = new EventTarget(), place = location(`${ORIGIN}/${search}`), calls = [];
  let sequence = 0;
  const fetch = async (url, init) => {
    const target = new URL(url);
    const path = target.pathname.slice('/api/v1'.length) + target.search;
    const body = init.body === undefined ? null : JSON.parse(init.body);
    calls.push({method: init.method, path, body});
    let next = routes[`${init.method} ${path}`];
    assert.ok(next, `${init.method} ${path}`);
    if (typeof next === 'function') next = next(body);
    return new Response(JSON.stringify(next), {status: 200, headers: {'content-type': 'application/json'}});
  };
  const api = createApi({origin: ORIGIN, fetch, csrf: () => 'csrf-token', uuid: () => `00000000-0000-4000-8000-${String(++sequence).padStart(12, '0')}`});
  const translator = createI18n(undefined, locale);
  const freshness = createFreshness({clock: time, timers: time, events});
  const decisions = mountDecisions({document, api, translator, freshness, location: place, history: place.history, events});
  const root = document.querySelector('[data-decisions]');
  const one = selector => selector.match(/\[[^\]]*\]|[^\s[]+/g).reduce((node, part) => node?.querySelector(part) ?? null, root);
  return {root, calls, decisions, translator, one, posts: () => calls.filter(call => call.method === 'POST')};
}

const history = {[`GET /campaigns/${C}/briefs`]: read({briefs: [], next_cursor: null}), [`GET /campaigns/${C}/shortlists`]: read({shortlists: [], next_cursor: null})};

test('ac15 campaign history links to the task form, the planning page and the frozen-dataset form in EN and KO', async () => {
  for (const locale of ['en', 'ko']) {
    const s = setup(`?campaign=${C}`, history, locale);
    await settle();
    const links = s.one('[data-campaign-pages]').querySelectorAll('a');
    assert.deepEqual(links.map(link => [link.getAttribute('data-page'), link.getAttribute('href'), link.textContent]), [
      ['task-form', `/campaigns/${C}/tasks/new`, catalogs[locale]['decisions.taskForm']],
      ['planning', `/campaigns/${C}/planning`, catalogs[locale]['decisions.planning']],
      ['dataset-comparison', `/campaigns/${C}/dataset-comparison`, catalogs[locale]['decisions.datasetComparison']]]);
    assert.equal(catalogs.en['decisions.taskForm'], 'Submit offline acquisition');
    for (const link of links) assert.ok(!['/campaigns/' + C, `/campaigns/${C}/edit`].includes(link.getAttribute('href')));
    s.decisions.close();
  }
  const other = setup('?view=new-brief', {}, 'en');
  await settle();
  assert.equal(other.one('[data-campaign-pages]'), null, 'only the campaign history has the campaign page links');
  other.decisions.close();
});

const candidate = (id, position, supportIds, unknownJudgment = 'c-fee') => ({candidate_id: id, position, origin: 'retrieved', support_state: 'available',
  assessment: 'eligible_with_explicit_gaps', account_key: {platform: 'instagram', namespace: 'public', kind: 'account', native_id: `acct-${position}`},
  judgments: [{criterion_id: 'c-brand', state: 'satisfied', review_status: 'provisional', support_ids: supportIds},
    {criterion_id: unknownJudgment, state: 'unknown', review_status: 'not_assessable', support_ids: []}],
  unknowns: ['fees', 'audience_geography'], observation_ids: [], source_dates: []});
const comparison = {comparison_id: X, campaign_id: C, brief_id: B, brief_version: 1, source_mode: 'current_knowledge',
  method_version: 'current-kb-caption-comparison-v1', prepared_by: 'local-rule-preparation', actor_kind: 'automation', prepared_at: '2026-11-02T00:00:00+00:00',
  criteria_interpretation_id: null, criteria: [{criterion_id: 'c-brand', label: 'Brand mention'}, {criterion_id: 'c-fee', label: 'Fee'}],
  coverage: {candidate_count: 3}, next_cursor: null,
  candidates: [candidate(A1, 0, [I1]), candidate(A2, 1, [I2, I3]), candidate(A3, 2, [I3])], result_statement: {limits: []}};
// The source revision saved A2 before A1; A2 cites I2 only. Its saved gaps are not the full unknown list.
const source = {shortlist_id: S, campaign_id: C, comparison_id: X, version: 1, status: 'generated', reason: null,
  selected: [{candidate_id: A2, position: 0, reason: 'Generated rationale text', support_ids: [I2], acknowledged_unknowns: []},
    {candidate_id: A1, position: 1, reason: 'Second generated rationale', support_ids: [I1], acknowledged_unknowns: []}]};
const routes = {[`GET /comparisons/${X}`]: governed(comparison, ['recommend', 'inspect_candidate']), [`GET /shortlists/${S}?limit=23`]: governed(source, ['curate']),
  [`GET /campaigns/${C}/briefs?limit=1`]: read({briefs: [{brief_id: B, version: 1}], next_cursor: null}),
  [`GET /campaigns/${C}/shortlists?limit=1`]: read({shortlists: [{shortlist_id: S, version: 1}], next_cursor: null}),
  [`POST /shortlists/${S}/curations`]: receipt({status: 'confirmed', shortlist_id: S2, version: 2})};

test('ac15 curation dialog starts from the saved selections and order of the source revision; reasons start empty', async () => {
  const s = setup(`?view=comparison&campaign=${C}&comparison=${X}&shortlist=${S}`, routes);
  await settle();
  const rows = s.one('[data-curation-list]').querySelectorAll('[data-curated]');
  assert.deepEqual(rows.map(row => [row.getAttribute('data-curated'), row.getAttribute('data-position')]), [[A2, '0'], [A1, '1']]);
  assert.equal(s.one(`[data-select="${A2}"]`).checked, true);
  assert.equal(s.one(`[data-select="${A1}"]`).checked, true);
  assert.equal(s.one(`[data-select="${A3}"]`).checked, false, 'a candidate that the source did not select stays unselected');
  for (const row of rows) assert.equal(row.querySelector('[data-input="reason"]').value, '');
  assert.ok(!s.root.querySelector('[data-curation]').textContent.includes('Generated rationale text'), 'no saved reason is copied');
  assert.equal(s.one(`[data-curated="${A2}"] [data-cite="${I2}"]`).checked, true);
  assert.equal(s.one(`[data-curated="${A2}"] [data-cite="${I3}"]`).checked, false);
  assert.equal(s.one(`[data-curated="${A2}"] [data-acknowledged]`).textContent, 'fees, audience_geography, criterion:c-fee');
  s.one(`[data-curated="${A2}"] [data-input="reason"]`).value = 'Fits B1';
  s.one(`[data-curated="${A2}"] [data-input="reason"]`).dispatchEvent(new Event('input'));
  s.one('[data-confirm]').checked = true;
  s.one('[data-confirm]').dispatchEvent(new Event('change'));
  s.one('[data-submit="curation"]').dispatchEvent(new Event('click'));
  await settle();
  assert.deepEqual(s.posts()[0].body.payload, {confirmed: true, selections: [
    {candidate_id: A2, reason: 'Fits B1', support_ids: [I2], acknowledged_unknowns: ['fees', 'audience_geography', 'criterion:c-fee']},
    {candidate_id: A1, reason: null, support_ids: [I1], acknowledged_unknowns: ['fees', 'audience_geography', 'criterion:c-fee']}]});
  assert.equal(s.posts()[0].body.expected_head, 1);
  assert.equal(s.calls.filter(call => call.path === `/comparisons/${X}`).length, 1, 'the prefill sends no second comparison read');
  s.decisions.close();
});

test('ac15 curation prefill: seed keeps a later choice and drops withdrawn support', () => {
  const curation = createCuration();
  curation.select(candidate(A3, 2, [I3]));
  curation.seed(source.selected);
  assert.deepEqual(curation.items.map(item => item.candidate_id), [A2, A1, A3]);
  curation.seed(source.selected);
  assert.equal(curation.items.length, 3, 'a second seed adds nothing');
  assert.equal(curation.attach(candidate(A2, 1, [I3])), true);
  assert.deepEqual(curation.items[0].support_ids, [], 'a saved support ID that the candidate no longer has is dropped');
  assert.equal(curation.attach(candidate('66666666-6666-4666-8666-666666666669', 9, [])), false);
});

test('ac15 an ID that starts with a digit is shown as a code; text that is not a code is not shown', async () => {
  const digit = '9e1a4250-e8f6-41cc-b654-05f5b9ff6a5c';
  const s = setup(`?view=comparison&campaign=${C}&comparison=${X}`, {[`GET /comparisons/${X}`]: governed({...comparison,
    comparison_id: X, prepared_by: 'Not A Code <b>', candidates: [candidate(digit, 0, [I1])]}, [])});
  await settle();
  assert.equal(s.one(`[data-candidate-id="${digit}"]`).querySelector('code').textContent, digit);
  assert.ok(!s.root.textContent.includes('Not A Code'));
  s.decisions.close();
});
