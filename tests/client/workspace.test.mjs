import test from 'node:test';
import assert from 'node:assert/strict';
import {createFreshness} from '../../src/smi_review/static/client/freshness.mjs';
import {createI18n, validateCatalogs} from '../../src/smi_review/static/client/i18n.mjs';
import {catalogs} from '../../src/smi_review/static/client/catalogs.mjs';
import {startShell} from '../../src/smi_review/static/client/shell.mjs';
import {AVAILABILITY_TEXT, BODY_TEXT, CODE_TEXT, REASON_TEXT, VIEW_STATE_TEXT, codeText, governedState, mountWorkspace, readSelection,
  withheldState} from '../../src/smi_review/static/client/workspace.mjs';
import {BASE, clock, envelope, flush, governed} from './fixtures.mjs';
import {createDocument, inventory, location} from './dom.mjs';

const A = '11111111-1111-4111-8111-111111111111', B = '22222222-2222-4222-8222-222222222222';
const C1 = '33333333-3333-4333-8333-333333333333', C2 = '44444444-4444-4444-8444-444444444444';
const M1 = '55555555-5555-4555-8555-555555555555', M2 = '66666666-6666-4666-8666-666666666666';
const error = (code, retry = 'same-read') => envelope({kind: 'error', data: {}, error: {code, phase: 'request', retry_kind: retry, next_action: 'retry-read'}});
const campaign = (id, objective = 'Hero cushion campaign') => ({campaign_id: id, created_at: '2026-11-01T00:00:00+00:00', owner_id: 'local-marketer',
  brief_version: 2, shortlist_version: 1, objective, brand_id: 'aprilskin', target_market: 'JP'});
const index = (campaigns, inputs = {dataset_count: 1, catalog_count: 1}, next = null) =>
  envelope({data: {campaigns, next_cursor: next, inputs}, allowed_actions: ['create_campaign']});
const detail = (changes = {}) => envelope({allowed_actions: ['revise_brief', 'open_planning', 'inspect_comparison'], data: {
  campaign_id: A, owner_id: 'local-marketer', created_at: '2026-11-01T00:00:00+00:00', brief_version: 1, shortlist_version: 0,
  briefs: [{id: B, version: 1, document: {objective: 'Objective text', criteria: [{id: 'product-fit', label: 'Product label'}]},
    executable_profile: null, recorded_by: 'local-marketer', recorded_at: '2026-11-01T00:00:00+00:00'}],
  comparisons: [{id: B, brief_id: B, prepared_at: '2026-11-01T00:00:00+00:00', prepared_by: 'w', source_mode: 'current_knowledge',
    candidates: [{candidate_id: C1, position: 0}, {candidate_id: C2, position: 1}]}], shortlists: [], ...changes}});
const member = (id, availability = 'available', reason = null) => ({observation_id: id, assertion_ids: [id], interpretation_ids: [], availability, reason});
const item = (id, value, changes = {}) => ({observation_id: id, assertion_id: id, field: 'caption', state: 'observed', value, locator: '$.caption',
  source_reference: 'https://example.test/p', provider: 'tiktok', published_at: null, captured_at: '2026-10-01T00:00:00+00:00',
  source_as_of: null, ingested_at: '2026-10-02T00:00:00+00:00', derived_at: '2026-10-02T00:00:00+00:00', ...changes});
const evidence = (changes = {}) => ({selection: {kind: 'comparison_candidate', candidate_id: C1, comparison_id: B, campaign_id: A,
  account_key: {platform: 'tiktok', namespace: 'web', kind: 'account', native_id: 'acct'}, origin: 'retrieved'},
  availability: 'available', members: [member(M1), member(M2)], observed: [item(M1, 'M1 caption 新作'), item(M2, 'M2 caption')],
  derived: {interpretations: [], judgments: [{criterion_id: 'product-fit', label: 'Product label', state: 'satisfied', required: true}],
    unknowns: ['contracts'], criteria_profile: null}, body_state: 'shown',
  human: {brief_id: B, version: 1, criteria: [{criterion_id: 'product-fit', label: 'Human label', kind: 'product_mention', value: 'x', operator: 'include'}]},
  conflicts: [], total_members: 2, returned_members: 2, truncated: false, ...changes});

function setup({search = '', responses = {}, locale = 'en'} = {}) {
  const document = createDocument(), time = clock(), events = new EventTarget(), place = location(`http://127.0.0.1:1/${search}`);
  const translator = createI18n(undefined, locale), reads = [];
  const queues = Object.fromEntries(Object.entries(responses).map(([path, value]) => [path, Array.isArray(value) ? [...value] : [value]]));
  const api = {read: async path => {
    reads.push(path);
    const queue = queues[path.split('?')[0] === '/campaigns' && !path.includes('cursor') ? '/campaigns' : path] ?? queues[path];
    if (!queue) return error('not_found');
    const next = queue.length > 1 ? queue.shift() : queue[0];
    return typeof next === 'function' ? next() : next;
  }};
  const freshness = createFreshness({clock: time, timers: time, events});
  const workspace = mountWorkspace({document, api, translator, freshness, location: place, history: place.history, events});
  const text = selector => document.querySelector(selector)?.textContent ?? '';
  return {document, time, events, place, translator, reads, workspace, freshness, text,
    inspector: () => document.querySelector('[data-evidence-inspector]')};
}

test('every finite map entry has EN and KO text and unknown codes fall back', () => {
  for (const locale of ['en', 'ko']) {
    const translator = createI18n(undefined, locale);
    for (const map of [VIEW_STATE_TEXT, BODY_TEXT, REASON_TEXT, CODE_TEXT, AVAILABILITY_TEXT]) {
      for (const [code, fn] of Object.entries(map)) {
        assert.notEqual(fn(translator), catalogs[locale]['error.unavailable'], code);
      }
    }
    assert.equal(codeText(REASON_TEXT, 'future_code')(translator), catalogs[locale]['inspector.state.unavailable']);
  }
  assert.deepEqual(Object.keys(VIEW_STATE_TEXT).sort(), ['empty', 'loading', 'partial', 'restricted', 'review_required', 'stale', 'unavailable']);
  assert.deepEqual(Object.keys(REASON_TEXT).sort(), ['source_policy_denied', 'source_policy_unreadable', 'superseded_review_required']);
  assert.deepEqual(Object.keys(BODY_TEXT).sort(), ['purged', 'unreadable', 'withheld_member_unavailable', 'withheld_review_required', 'withheld_truncated']);
});

test('selection query: canonical UUIDs, invalid values and absence', () => {
  assert.deepEqual(readSelection(`?campaign=${A}&candidate=${C1}`), {campaign: A, candidate: C1});
  assert.deepEqual(readSelection('?campaign=not-a-uuid&candidate=ABC'), {campaign: 'invalid', candidate: 'invalid'});
  assert.deepEqual(readSelection('?locale=ko'), {campaign: null, candidate: null});
  assert.equal(withheldState({reason: 'withheld', metadata: {reason: 'restricted'}}), 'restricted');
  assert.equal(withheldState({reason: 'withheld', metadata: {reason: 'other'}}), 'unavailable');
  for (const reason of ['invalidated', 'navigation', 'closed', 'invalid_metadata']) assert.equal(withheldState({reason}), 'unavailable');
  assert.equal(withheldState({reason: 'unavailable'}), 'loading');
  assert.equal(withheldState({reason: 'unavailable', error: null}), 'unavailable');
  assert.equal(withheldState({reason: 'expired'}), 'stale');
});

test('index parity: heads, links, guidance, empty, no more, unreadable and literal markup', async () => {
  const markup = '"><script>1</script>';
  const s = setup({responses: {'/campaigns': index([campaign(A, markup), {campaign_id: B, unreadable: 'campaign_brief_unreadable'}],
    {dataset_count: 0, catalog_count: 1}, 'cursor-1'), '/campaigns?cursor=cursor-1': index([], {dataset_count: 0, catalog_count: 1})}});
  await flush();
  const list = s.document.querySelector('[data-campaign-list]');
  for (const value of [markup, 'aprilskin', 'JP', 'Brief 2 · 1 saved shortlist revisions', 'Created by local-marketer · 2026-11-01T00:00:00+00:00']) {
    assert.ok(list.textContent.includes(value), value);
  }
  assert.equal(s.document.querySelector('[data-campaign-id="' + A + '"]').querySelector('a').getAttribute('href'), `/?campaign=${A}`);
  assert.ok(s.text('[data-campaign-id="' + B + '"]').includes(catalogs.en['campaigns.unreadable']));
  assert.ok(s.text('[data-inputs-required]').includes('Load your evidence first'));
  const {tags, attributes} = inventory(s.document);
  assert.ok(!tags.has('SCRIPT') && !tags.has('IMG') && !attributes.has('onerror'));
  s.document.querySelector('[data-next-page]').dispatchEvent(new Event('click'));
  await flush();
  assert.equal(s.text('[data-index-state]'), catalogs.en['campaigns.noMore']);
  for (const inputs of [{dataset_count: 1, catalog_count: 0}, {dataset_count: 0, catalog_count: 0}, {dataset_count: 1, catalog_count: 1}]) {
    const other = setup({responses: {'/campaigns': index([], inputs)}});
    await flush();
    assert.equal(Boolean(other.document.querySelector('[data-inputs-required]')), inputs.dataset_count === 0 || inputs.catalog_count === 0);
    assert.equal(other.text('[data-index-state]'), catalogs.en['campaigns.empty']);
  }
});

test('detail: actions, candidates entry point, URL push, Back and not-found states', async () => {
  const s = setup({search: `?campaign=${A}`, responses: {'/campaigns': index([campaign(A)]), [`/campaigns/${A}`]: detail(),
    [`/evidence/candidates/${C1}`]: governed(BASE, BASE + 30_000, evidence())}});
  await flush();
  const links = s.document.querySelector('[data-workspace-detail]').querySelectorAll('a').map(a => a.getAttribute('href'));
  assert.ok(links.includes(`/?view=edit-brief&campaign=${A}`) && links.includes(`/campaigns/${A}/planning`));
  const candidate = s.document.querySelector(`[data-candidate-id="${C1}"]`);
  assert.equal(candidate.getAttribute('href'), `/?campaign=${A}&candidate=${C1}`);
  candidate.dispatchEvent(new Event('click'));
  await flush();
  assert.equal(s.place.href, `http://127.0.0.1:1/?campaign=${A}&candidate=${C1}`);
  assert.ok(s.reads.includes(`/evidence/candidates/${C1}`));
  assert.ok(s.text('[data-evidence-inspector]').includes('M1 caption 新作'));
  s.place.history.back(s.events);
  await flush();
  assert.equal(s.text('[data-evidence-inspector]'), '');
  assert.equal(s.document.querySelector('[data-inspector-empty]').hasAttribute('hidden'), false);
  const invalid = setup({search: '?campaign=not-a-uuid&candidate=nope'});
  await flush();
  assert.equal(invalid.text('[data-detail-state]'), catalogs.en['campaigns.notFound']);
  assert.equal(invalid.text('[data-state-text]'), catalogs.en['inspector.notFound']);
  assert.ok(!invalid.reads.some(path => path.startsWith('/campaigns/') || path.startsWith('/evidence')));
  const missing = setup({search: `?campaign=${B}&candidate=${C2}`});
  await flush();
  assert.equal(missing.text('[data-detail-state]'), catalogs.en['campaigns.notFound']);
  assert.equal(missing.text('[data-state-text]'), catalogs.en['inspector.notFound']);
  const only = setup({search: `?candidate=${C1}`, responses: {[`/evidence/candidates/${C1}`]: governed(BASE, BASE + 30_000, evidence())}});
  await flush();
  assert.ok(only.text('[data-evidence-inspector]').includes('M1 caption') && only.text('[data-workspace-detail]') === '');
});

test('inspector loading, governed bases, separate dates and literal source text', async () => {
  let release;
  const pending = new Promise(resolve => { release = resolve; });
  const markup = evidence({observed: [item(M1, '<img src=x onerror=alert(1)>', {locator: '" autofocus onfocus="x', published_at: '2026-09-30'}),
    item(M2, 'long', {truncated_fields: ['source_reference', 'value']})]});
  const s = setup({search: `?candidate=${C1}`, responses: {[`/evidence/candidates/${C1}`]: () => pending}});
  assert.equal(s.inspector().getAttribute('data-view-state'), 'loading');
  assert.equal(s.text('[data-state-text]'), catalogs.en['inspector.state.loading']);
  release(governed(BASE, BASE + 30_000, markup));
  await flush();
  const panel = s.inspector();
  assert.equal(panel.getAttribute('data-view-state'), 'available');
  assert.ok(panel.textContent.includes('<img src=x onerror=alert(1)>') && panel.textContent.includes('" autofocus onfocus="x'));
  const {tags, attributes} = inventory(s.document);
  assert.ok(!tags.has('IMG') && !attributes.has('onerror') && !attributes.has('autofocus') && !attributes.has('onfocus'));
  const anchors = panel.querySelectorAll('a');
  assert.equal(anchors.length, 1);
  assert.equal(anchors[0].getAttribute('rel'), 'noopener noreferrer');
  const first = panel.querySelector(`[data-assertion-id="${M1}"]`).textContent;
  assert.ok(first.includes('Published2026-09-30') && first.includes('Source as ofUnknown') && first.includes('Captured2026-10-01'));
  assert.ok(panel.querySelector(`[data-assertion-id="${M2}"]`).textContent.includes(catalogs.en['campaigns.shortened']));
  assert.ok(s.text('[data-human]').includes('Human label') && s.text('[data-derived]').includes('Product label'));
});

test('revocation on the next revalidation removes the member values; old responses restore nothing', async () => {
  const partial = evidence({availability: 'partial', members: [member(M1, 'unavailable', 'source_policy_denied'), member(M2)],
    observed: [item(M2, 'M2 caption')], derived: {interpretations: [], judgments: null, unknowns: null, criteria_profile: null},
    body_state: 'withheld_member_unavailable'});
  const s = setup({search: `?candidate=${C1}`, responses: {[`/evidence/candidates/${C1}`]: [governed(BASE, BASE + 30_000, evidence()),
    governed(BASE + 15_000, BASE + 45_000, partial)]}});
  await flush();
  assert.ok(s.inspector().textContent.includes('M1 caption 新作') && s.inspector().textContent.includes('Product label'));
  await s.time.tick(15_000);
  const panel = s.inspector();
  assert.ok(!panel.textContent.includes('M1 caption') && !panel.textContent.includes('Product label'));
  assert.ok(panel.textContent.includes('M2 caption'));
  assert.equal(panel.getAttribute('data-view-state'), 'partial');
  assert.ok(panel.textContent.includes(catalogs.en['inspector.reason.source_policy_denied']));
  assert.equal(s.text('[data-body-state]'), catalogs.en['inspector.body.withheld_member_unavailable']);
});

test('withheld, synthetic, invalid metadata, stale, errors with a valid lease and unknown codes', async () => {
  const restricted = envelope({content_state: 'withheld', data: {selection: {kind: 'comparison_candidate', candidate_id: C1}, reason: 'restricted',
    availability: 'unavailable', members: [member(M1, 'unavailable', 'source_policy_denied'), member(M2, 'unavailable', 'future_code')]}});
  const s = setup({search: `?candidate=${C1}`, responses: {[`/evidence/candidates/${C1}`]: restricted}});
  await flush();
  assert.equal(s.inspector().getAttribute('data-view-state'), 'restricted');
  assert.ok(s.text('[data-members]').includes(M1) && s.text('[data-members]').includes(catalogs.en['inspector.state.unavailable']));
  const synthetic = setup({search: `?candidate=${C1}`, responses: {[`/evidence/candidates/${C1}`]: envelope({content_state: 'withheld',
    data: {selection: {kind: 'comparison_candidate', candidate_id: C1}, reason: 'restricted', exclusion: 'synthetic_evidence_excluded'}})}});
  await flush();
  assert.equal(synthetic.text('[data-exclusion]'), catalogs.en['inspector.code.synthetic_evidence_excluded']);
  const invalid = setup({search: `?candidate=${C1}`, responses: {[`/evidence/candidates/${C1}`]: envelope({content_state: 'withheld',
    data: {selection: {kind: 'comparison_candidate', candidate_id: C1}, reason: 'unavailable'}})}});
  await flush();
  assert.equal(invalid.inspector().getAttribute('data-view-state'), 'unavailable');
  assert.notEqual(invalid.text('[data-state-text]'), s.text('[data-state-text]'));
  const lease = setup({search: `?candidate=${C1}`, responses: {[`/evidence/candidates/${C1}`]: [governed(BASE, BASE + 30_000, evidence()),
    error('unavailable')]}});
  await flush();
  await lease.time.tick(15_000);
  assert.ok(lease.inspector().textContent.includes('M1 caption'));
  await lease.time.tick(15_000);
  assert.equal(lease.inspector().getAttribute('data-view-state'), 'stale');
  assert.ok(!lease.inspector().textContent.includes('M1 caption'));
  const unknown = setup({search: `?candidate=${C1}`, responses: {[`/evidence/candidates/${C1}`]: governed(BASE, BASE + 30_000,
    evidence({body_state: 'future_state', members: [member(M1, 'available', 'future_code')]}))}});
  await flush();
  assert.equal(unknown.text('[data-body-state]'), catalogs.en['inspector.state.unavailable']);
  assert.ok(unknown.text('[data-members]').includes(M1));
});

test('empty, truncated, review-required states and navigation/invalidation text', async () => {
  const empty = setup({search: `?candidate=${C1}`, responses: {[`/evidence/candidates/${C1}`]: envelope({data: evidence({members: [],
    observed: [], availability: null, total_members: 0, returned_members: 0})})}});
  await flush();
  assert.equal(empty.inspector().getAttribute('data-view-state'), 'empty');
  const truncated = setup({search: `?candidate=${C1}`, responses: {[`/evidence/candidates/${C1}`]: governed(BASE, BASE + 30_000,
    evidence({truncated: true, total_members: 101, returned_members: 100, body_state: 'withheld_truncated',
      derived: {interpretations: [], judgments: null, unknowns: null, criteria_profile: null}}))}});
  await flush();
  assert.ok(truncated.document.querySelector('[data-truncated]'));
  assert.equal(truncated.text('[data-body-state]'), catalogs.en['inspector.body.withheld_truncated']);
  assert.equal(truncated.inspector().getAttribute('data-view-state'), 'available');
  const review = setup({search: `?candidate=${C1}`, responses: {[`/evidence/candidates/${C1}`]: governed(BASE, BASE + 30_000,
    evidence({availability: 'review_required', members: [member(M1, 'review_required', 'superseded_review_required')]}))}});
  await flush();
  assert.equal(review.inspector().getAttribute('data-view-state'), 'review_required');
  let release;
  const s = setup({search: `?candidate=${C1}`, responses: {[`/evidence/candidates/${C1}`]: governed(BASE, BASE + 30_000, evidence()),
    [`/evidence/candidates/${C2}`]: () => new Promise(resolve => { release = resolve; })}});
  await flush();
  s.place.history.pushState(null, '', `/?candidate=${C2}`);
  s.workspace.route();
  assert.equal(s.inspector().getAttribute('data-view-state'), 'unavailable');
  assert.ok(!s.inspector().textContent.includes('M1 caption'));
  await flush();
  release(governed(BASE, BASE + 30_000, evidence({observed: [item(M2, 'C2 value')]})));
  await flush();
  assert.ok(s.inspector().textContent.includes('C2 value'));
  s.freshness.suspend();
  assert.equal(s.inspector().getAttribute('data-view-state'), 'unavailable');
  assert.ok(!s.inspector().textContent.includes('C2 value'));
});

test('locale switch relabels screens, keeps values and starts no read', async () => {
  const s = setup({search: `?campaign=${A}&candidate=${C1}`, responses: {'/campaigns': index([campaign(A, '브랜드 Aster는 新作 😀')]),
    [`/campaigns/${A}`]: detail(), [`/evidence/candidates/${C1}`]: governed(BASE, BASE + 30_000, evidence({availability: 'partial'}))}});
  await flush();
  const reads = s.reads.length, before = s.text('[data-campaign-list]');
  s.translator.set('ko');
  assert.equal(s.reads.length, reads);
  assert.equal(s.text('[data-state-text]'), catalogs.ko['inspector.state.partial']);
  assert.ok(s.text('[data-campaign-list]').includes('브랜드 Aster는 新作 😀'));
  assert.notEqual(s.text('[data-campaign-list]'), before);
  assert.equal(s.document.querySelector('[data-workspace-index]').getAttribute('lang'), 'ko');
  assert.ok(s.inspector().textContent.includes('M1 caption 新作'));
  assert.equal(s.place.href, `http://127.0.0.1:1/?campaign=${A}&candidate=${C1}`);
});

function shellRoot(locale = 'en') {
  const document = createDocument(['data-client-status', 'data-locale-status']);
  for (const value of ['en', 'ko']) {
    const button = document.createElement('button'); button.setAttribute('data-locale', value); document.body.append(button);
  }
  document.documentElement.lang = locale;
  return document;
}
const bootstrap = (preference = {locale: null, version: null}, locale = 'en') => envelope({data: {locale, locale_preference: preference, locales: ['en', 'ko'],
  csrf_token: 'token', workspace_id: 'local', actor_id: 'local-marketer', capabilities: [], navigation: [],
  presentation: {display_max_age_seconds: 30, revalidation_interval_seconds: 15}}});

test('shell saves the locale with the head, one save in flight, and shows unsaved on failure', async () => {
  const root = shellRoot(), sent = [], results = [];
  const api = {read: async path => { sent.push(path); return bootstrap({locale: 'ko', version: 3}, 'ko'); },
    command: (path, values) => ({path, values}),
    request: async command => { sent.push(command); return results.shift() ?? error('conflict'); }};
  const place = location('http://127.0.0.1:1/?locale=en');
  results.push(envelope({kind: 'command', request_id: '12345678-1234-1234-1234-123456789abd', receipt: {status: 'saved', locale: 'en', version: 4}}));
  const shell = await startShell(root, {api, events: new EventTarget(), location: place, history: place.history});
  assert.equal(sent[0], '/bootstrap');
  assert.equal(root.documentElement.lang, 'ko');
  const [en, ko] = root.querySelectorAll('[data-locale]');
  en.dispatchEvent(new Event('click'));
  ko.dispatchEvent(new Event('click'));
  assert.equal(root.documentElement.lang, 'ko');
  assert.equal(place.href, 'http://127.0.0.1:1/?locale=ko');
  assert.equal(place.history.entries.length, 1);
  await flush(); await flush();
  const commands = sent.filter(entry => typeof entry === 'object');
  assert.deepEqual(commands.map(c => [c.path, c.values.expectedHead, c.values.payload.locale]),
    [['/preferences/locale', 3, 'en'], ['/preferences/locale', 4, 'ko']]);
  assert.equal(root.querySelector('[data-locale-status]').textContent, catalogs.ko['locale.unsaved']);
  shell.close();
  const withUrl = await startShell(shellRoot(), {api, initialLocale: 'en', events: new EventTarget()});
  assert.equal(sent.at(-1), '/bootstrap?locale=en');
  withUrl.close();
});

test('an expiry 20 ms after the checked time clears at that instant; a database failure shows unsaved', async () => {
  const s = setup({search: `?candidate=${C1}`, responses: {[`/evidence/candidates/${C1}`]: governed(BASE, BASE + 20, evidence())}});
  await flush();
  assert.ok(s.inspector().textContent.includes('M1 caption'));
  await s.time.tick(20);
  assert.equal(s.inspector().getAttribute('data-view-state'), 'stale');
  assert.ok(!s.inspector().textContent.includes('M1 caption'));
  const root = shellRoot();
  const api = {read: async () => bootstrap(), command: (path, values) => ({path, values}), request: async () => error('unavailable', 'unknown-external-response')};
  const shell = await startShell(root, {api, events: new EventTarget()});
  root.querySelectorAll('[data-locale]')[1].dispatchEvent(new Event('click'));
  assert.equal(root.documentElement.lang, 'ko');
  await flush();
  assert.equal(root.querySelector('[data-locale-status]').textContent, catalogs.ko['locale.unsaved']);
  shell.close();
});

test('a KO key removed from the new namespaces fails catalog validation', () => {
  for (const key of ['inspector.state.loading', 'campaigns.noMore', 'locale.unsaved', 'inspector.reason.source_policy_unreadable']) {
    const ko = {...catalogs.ko}; delete ko[key];
    assert.throws(() => validateCatalogs({en: catalogs.en, ko}), /incomplete_catalog/);
  }
});

test('an older revalidation that completes after a newer partial response restores nothing', async () => {
  let releaseOld;
  const partial = evidence({availability: 'partial', members: [member(M1, 'unavailable', 'source_policy_denied'), member(M2)],
    observed: [item(M2, 'M2 caption')], body_state: 'withheld_member_unavailable'});
  const reads = [governed(BASE, BASE + 30_000, evidence()), () => new Promise(resolve => { releaseOld = resolve; }),
    governed(BASE, BASE + 30_000, partial)];
  const s = setup({search: `?candidate=${C1}`, responses: {[`/evidence/candidates/${C1}`]: reads}});
  await flush();
  const view = s.workspace.view;
  view.refresh('explicit');
  await flush();
  view.invalidate();
  await view.refresh('explicit');
  await flush();
  assert.ok(!s.inspector().textContent.includes('M1 caption'));
  releaseOld(governed(BASE, BASE + 30_000, evidence()));
  await flush();
  assert.ok(!s.inspector().textContent.includes('M1 caption') && s.inspector().textContent.includes('M2 caption'));
});

test('unknown availability shows the unavailable state', async () => {
  for (const availability of ['future_code', 'unavailable', null, undefined]) {
    const data = {total_members: 2};
    if (availability !== undefined) data.availability = availability;
    assert.equal(governedState(data), 'unavailable', String(availability));
  }
  for (const availability of ['available', 'partial', 'review_required']) assert.equal(governedState({total_members: 2, availability}), availability);
  assert.equal(governedState({total_members: 0, availability: 'future_code'}), 'empty');
  const s = setup({search: `?candidate=${C1}`, responses: {[`/evidence/candidates/${C1}`]: governed(BASE, BASE + 30_000, evidence({availability: 'future_code'}))}});
  await flush();
  const panel = s.inspector();
  assert.equal(panel.getAttribute('data-view-state'), 'unavailable');
  assert.equal(s.text('[data-state-text]'), catalogs.en['inspector.state.unavailable']);
  assert.ok(panel.querySelector(`[data-observation-id="${M1}"]`) && panel.querySelector(`[data-observation-id="${M2}"]`));
  assert.ok(!panel.textContent.includes('M1 caption') && !panel.textContent.includes('Product label'));
});

test('detail links to the campaign page that holds the comparison and recommendation actions', async () => {
  const s = setup({search: `?campaign=${A}`, responses: {'/campaigns': index([campaign(A)]), [`/campaigns/${A}`]: detail()}});
  await flush();
  const anchors = s.document.querySelector('[data-workspace-detail]').querySelectorAll('a');
  const link = anchors.find(a => a.getAttribute('href') === `/?view=interpretation&campaign=${A}&brief=${B}`);
  assert.ok(link, 'detail has a link to the decision screen of the current brief');
  assert.equal(link.textContent, catalogs.en['campaigns.openPage']);
  const links = anchors.map(a => a.getAttribute('href'));
  assert.ok(!links.includes(`/campaigns/${A}`) && !links.includes(`/campaigns/${A}/edit`), 'no retired campaign page');
});

test('inspector: a caption has the translation-pending note beside the original source link', async () => {
  const s = setup({search: `?candidate=${C1}`, responses: {[`/evidence/candidates/${C1}`]: governed(BASE, BASE + 30_000,
    evidence({observed: [item(M1, 'M1 caption 新作'), item(M2, '120', {field: 'like_count'})]}))}});
  await flush();
  const caption = s.inspector().querySelector(`[data-assertion-id="${M1}"]`);
  assert.equal(caption.querySelector('[data-translation-pending]').textContent, catalogs.en['inspector.translationPending']);
  assert.equal(caption.querySelector('a').textContent, catalogs.en['inspector.link']);
  assert.equal(caption.querySelector('a').getAttribute('href'), 'https://example.test/p');
  assert.equal(s.inspector().querySelector(`[data-assertion-id="${M2}"]`).querySelector('[data-translation-pending]'), null);
});
