import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {createApi} from '../../src/smi_review/static/client/api.mjs';
import {createFreshness} from '../../src/smi_review/static/client/freshness.mjs';
import {createI18n, applyLocale} from '../../src/smi_review/static/client/i18n.mjs';
import {catalogs, RESEARCH_ACTION_TEXT, RESEARCH_DISPLAY, RESEARCH_GAP_TEXT, RESEARCH_INTENT_TEXT, RESEARCH_KIND_TEXT, RESEARCH_REASON_TEXT,
  RESEARCH_ROUTE_DESCRIPTION_TEXT, RESEARCH_ROUTE_TEXT, RESEARCH_SPENDING_TEXT, RESEARCH_UNCERTAINTY_TEXT, TASK_STATUS_TEXT, researchDisplay,
  routeDescriptionKey} from '../../src/smi_review/static/client/catalogs.mjs';
import {approvalState, mountResearch, parseSubjects, readMount} from '../../src/smi_review/static/client/research.mjs';
import {mountWorkspace, readScope} from '../../src/smi_review/static/client/workspace.mjs';
import {BASE, clock, deferred} from './fixtures.mjs';
import {createDocument, location} from './dom.mjs';

const ORIGIN = 'http://127.0.0.1:1';
const P = '11111111-1111-4111-8111-111111111111', A = '22222222-2222-4222-8222-222222222222';
const J = '33333333-3333-4333-8333-333333333333', T = '44444444-4444-4444-8444-444444444444';
const AP = '55555555-5555-4555-8555-555555555555', E = '66666666-6666-4666-8666-666666666666';
const SU = '77777777-7777-4777-8777-777777777777', O = '88888888-8888-4888-8888-888888888888';
const PB = '99999999-9999-4999-8999-999999999999', P2 = '11111111-1111-4111-8111-111111111112';
const UPPER = 'AAAAAAAA-AAAA-4AAA-8AAA-AAAAAAAAAAAA';
const CORRELATION = '12345678-1234-1234-1234-123456789abc';
const CREATED = '2026-11-01T00:00:00+00:00', FROM = '2026-10-01T00:00:00Z', BEFORE = '2026-11-01T00:00:00Z';
const DIGEST = 'sha256-0f1e2d3c4b5a';
const STATUS = {not_found: 404, invalid_request: 400, conflict: 409, configuration_required: 503, unavailable: 503};

const base = () => ({api_version: 1, correlation_id: CORRELATION, allowed_actions: [], checked_at: new Date(BASE).toISOString()});
const read = data => ({...base(), kind: 'read', data, content_state: 'source_free', frontier: null, display_valid_until: null});
const governedAt = (wall, data) => ({...base(), kind: 'read', data, content_state: 'governed', frontier: {knowledge: 'opaque-k'},
  checked_at: new Date(wall).toISOString(), display_valid_until: new Date(wall + 30_000).toISOString()});
const withheld = metadata => ({...base(), kind: 'read', data: metadata, content_state: 'withheld', frontier: null, display_valid_until: null});
const readError = (code, reason = null, retry = 'same-read') => ({...base(), kind: 'error', data: {}, content_state: 'source_free', frontier: null,
  display_valid_until: null, error: {code, phase: 'read', retry_kind: retry, next_action: retry === 'same-read' ? 'retry-read' : 'new-request', reason}});
const NEXT = {'same-read': 'retry-read', 'exact-local-resume': 'resume-local', 'new-human-request': 'new-request', 'configuration-required': 'configure',
  'unknown-external-response': 'inspect'};
/** A command result for the request ID of the sent body: the receipt, or an error with `reason`. */
const receiptOf = receipt => (path, body) => ({...base(), kind: 'command', request_id: body.request_id, data: receipt, receipt,
  content_state: 'source_free', frontier: null, display_valid_until: null});
const commandError = (code, reason, retry) => (path, body) => ({...base(), kind: 'error', request_id: body.request_id, data: {},
  content_state: 'source_free', frontier: null, display_valid_until: null, error: {code, phase: 'command', retry_kind: retry, next_action: NEXT[retry], reason}});

const proposalItem = (changes = {}) => ({proposal_id: P, created_at: CREATED, purpose: 'Aster lipstick follow-up', intent: 'fill',
  route: 'offline-keyword-json', approved: true, task_id: T, ...changes});
const review = (changes = {}) => ({proposal_id: P, workspace_id: 'local', kind: 'journey', journey_id: J, answer_id: A, created_at: CREATED,
  proposer: {actor_id: 'local-marketer', kind: 'human'}, purpose: 'Aster lipstick follow-up', intent: 'fill', subject_ids: ['brand-aster'],
  search_query: 'aster velvet', search_queries: ['aster velvet'], published_from: FROM, published_before: BEFORE, route: 'offline-keyword-json',
  route_version: 'keyword-v1', scope_version: 1, scope_digest: DIGEST, limits: {max_requests: 2, max_pages: 1, max_records: 10, max_bytes: 1000},
  spending_basis: 'no_external_spend', uncertainty: ['market_coverage_unknown', 'route_cannot_supply_absent_field'],
  approval: {approval_id: AP, approver: {actor_id: 'local-marketer', kind: 'human'}, approved_at: CREATED}, task: {task_id: T, status: 'queued'},
  allowed_actions: ['approve'], references: ['ref-one', 'ref-two'], reference_count: 2, references_truncated: false,
  profile_supplement: {profile_url: 'https://www.tiktok.com/@aster', native_id: '123'},
  supplementation_policy: {version: 'v1', field: 'nickname', route: 'profile-route', max_capture_age_seconds: 60, expected_information_value: 5,
    minimum_information_value: 1},
  selection_policy: {version: 'v1', method: 'recency-engagement', recency_rule: 'bucketed', recency_bucket_days: 7, engagement_rule: 'views-desc',
    trend_baseline: 'median', unknown_disposition: 'exclude'},
  discovery_policy: {max_capture_age_seconds: 3600, processing_revision: 'rev-1'},
  capability: {registry_version: 'registry-1', route: 'offline-keyword-json', entry_digest: 'entry-1'}, ...changes});
const context = (changes = {}) => ({answer_id: A, gap: 'missing_published_information',
  journeys: [{journey_id: J, proposal_id: P, scope_digest: DIGEST, created_at: CREATED, approved: true, task_id: T}],
  journey_count: 1, journeys_truncated: false, ...changes});
const journey = (changes = {}) => ({journey_id: J, answer_id: A, gap: 'stale_published_information', include_synthetic: false, proposal_id: P,
  pending_scope: {purpose: 'Aster lipstick follow-up', intent: 'refresh', subject_ids: ['brand-aster'], search_queries: ['aster velvet'],
    published_from: FROM, published_before: BEFORE},
  task: {task_id: T, status: 'completed'},
  completion: {event_id: E, outcome: 'usable_update', published_count: 1, failure_code: 'source_unavailable', available_count: 1},
  later_question_href: '/knowledge/questions', answer_href: `/knowledge/answers/${A}`, ...changes});
const evidence = (changes = {}) => ({answer_id: A, status: 'succeeded', usable: true, limitation: 'bounded_support',
  limits: ['not_complete_market_coverage'], findings: [{support_id: SU, kind: 'assertion', value: 'Aster Velvet 12', observation_id: O,
    publication_id: PB, captured_at: CREATED, source_as_of: CREATED,
    freshness: {state: 'fresh', reason: 'capture_time_unknown', basis: 'source_capture', age_seconds: 10, max_age_seconds: 100}}],
  finding_count: 1, findings_truncated: false, missing_information: ['caption-missing'], ...changes});
const receipt = (changes = {}) => ({status: 'saved', proposal_id: P, scope_digest: DIGEST, approval_id: null, task_id: null, journey_id: J, ...changes});

const settleWith = inFlight => async () => {
  for (let quiet = 0; quiet < 6;) {
    await new Promise(resolve => setImmediate(resolve));
    quiet = inFlight() === 0 ? quiet + 1 : 0;
  }
};

/** Mount the A1 screen and the shared inspector. `routes` maps `path?query` (GET) or `POST path` to a response, a list (one per call)
 * or a function `(path, body)`; a function may return a promise (a held response). `mount` gives the mount attributes. */
function setup({view = 'proposal', id = P, synthetic = false, search = '', routes = {}, locale = 'en'} = {}) {
  const document = createDocument(['data-research', 'data-workspace-detail', 'data-evidence-inspector', 'data-inspector-empty']);
  const root = document.querySelector('[data-research]');
  root.setAttribute('data-research-view', view);
  const attribute = {proposal: 'data-proposal-id', 'enrichment-new': 'data-answer-id', journey: 'data-journey-id'}[view];
  if (attribute && id !== null) root.setAttribute(attribute, id);
  if (synthetic) root.setAttribute('data-include-synthetic', 'true');
  const page = {proposals: '/proposals', proposal: `/proposals/${id}`, 'enrichment-new': `/knowledge/answers/${id}/enrichment/new`,
    journey: `/assistant-enrichments/${id}`}[view] ?? '/proposals';
  const time = clock(), events = new EventTarget(), place = location(`${ORIGIN}${page}${search}`);
  const translator = createI18n(undefined, locale), calls = [];
  const queues = Object.fromEntries(Object.entries(routes).map(([key, value]) => [key, Array.isArray(value) ? [...value] : [value]]));
  let inFlight = 0;
  const fetch = async (url, init) => {
    inFlight++;
    try {
      const target = new URL(url);
      const path = target.pathname.slice('/api/v1'.length) + target.search;
      const body = init.method === 'POST' ? JSON.parse(init.body) : null;
      const key = init.method === 'POST' ? `POST ${path}` : path;
      calls.push({method: init.method, path, body});
      const queue = queues[key];
      let next = !queue ? readError('not_found') : queue.length > 1 ? queue.shift() : queue[0];
      if (typeof next === 'function') next = next(path, body);
      if (next instanceof Promise) { inFlight--; try { next = await next; } finally { inFlight++; } }
      const status = next.kind === 'error' ? STATUS[next.error.code] ?? 503 : 200;
      return new Response(JSON.stringify(next), {status, headers: {'content-type': 'application/json'}});
    } finally { inFlight--; }
  };
  const api = createApi({origin: ORIGIN, fetch, csrf: () => 'csrf-token'});
  const freshness = createFreshness({clock: time, timers: time, events});
  const screens = [];
  const history = {get state() { return place.history.state; },
    pushState(...values) { place.history.pushState(...values); for (const screen of screens) screen.route(); },
    replaceState(...values) { place.history.replaceState(...values); }};
  const options = {document, api, translator, freshness, location: place, history, events};
  const workspace = mountWorkspace(options), research = mountResearch(options);
  screens.push(workspace, research);
  const inspector = document.querySelector('[data-evidence-inspector]');
  const one = selector => root.querySelector(selector);
  const text = selector => one(selector)?.textContent ?? null;
  const click = node => node.dispatchEvent(new Event('click'));
  const focus = () => events.dispatchEvent(new Event('focus'));
  return {document, root, inspector, time, place, translator, calls, workspace, research, freshness, one, text, click, focus,
    all: selector => root.querySelectorAll(selector), gets: () => calls.filter(call => call.method === 'GET').map(call => call.path),
    posts: () => calls.filter(call => call.method === 'POST'), settle: settleWith(() => inFlight)};
}

const words = value => value.split(/[^A-Za-z0-9_-]+/).filter(Boolean);
/** The code leaves of a RESEARCH_DISPLAY kind: `{path, codes, maps, form}`; a list item is index 0. */
function codeLeaves(kind, path = []) {
  const codes = maps => [...new Set(maps.flatMap(map => Object.keys(map)))];
  switch (kind.kind) {
    case 'code': return [{path, codes: codes(kind.maps), maps: kind.maps, form: 'value'}];
    case 'actor': return [{path, codes: codes(kind.code.maps), maps: kind.code.maps, form: 'actor'}];
    case 'record': return Object.entries(kind.fields).flatMap(([key, field]) => codeLeaves(field, [...path, key]));
    case 'list': return codeLeaves(kind.item, [...path, 0]);
    default: return [];
  }
}
/** Every leaf path of a RESEARCH_DISPLAY kind. */
function allLeaves(kind, path = []) {
  if (kind.kind === 'record') return Object.entries(kind.fields).flatMap(([key, field]) => allLeaves(field, [...path, key]));
  if (kind.kind === 'list') return allLeaves(kind.item, [...path, 0]);
  return [{path, kind: kind.kind}];
}
/** A copy of `value` with `code` at the leaf: as the value, or as the kind of an actor. */
function withLeaf(value, leaf, code) {
  const copy = structuredClone(value);
  let node = copy;
  for (let index = 0; index < leaf.path.length - 1; index++) {
    const key = leaf.path[index];
    if (node[key] === null || typeof node[key] !== 'object') node[key] = typeof leaf.path[index + 1] === 'number' ? [] : {};
    node = node[key];
  }
  node[leaf.path.at(-1)] = leaf.form === 'actor' ? {actor_id: 'walk-actor', kind: code} : code;
  return copy;
}
const BASES = {list: proposalItem(), proposal: review(), enrichments: context(), journey: journey(), evidence: evidence(), receipt: receipt(),
  error: {reason: 'proposal_scope_conflict'}};
/** Mount the screen that shows the A1 root `root` with `value`, and settle it (a receipt is the answer of one AC1 save). */
async function screenFor(root, value, locale) {
  let s;
  if (root === 'list') s = setup({view: 'proposals', locale, routes: {'/proposals': read({proposals: [value], next_cursor: null})}});
  else if (root === 'proposal') s = setup({locale, routes: {[`/proposals/${P}`]: read(value)}});
  else if (root === 'enrichments') s = setup({view: 'enrichment-new', id: A, locale, routes: {[`/answers/${A}/enrichments?synthetic=false`]: read(value)}});
  else if (root === 'journey') s = setup({view: 'journey', id: J, locale, routes: {[`/assistant-enrichments/${J}`]: read(value)}});
  else if (root === 'evidence') {
    s = setup({search: `?scope=${P}`, locale, routes: {[`/proposals/${P}`]: read(review()), [`/proposals/${P}/evidence`]: () => governedAt(BASE, value)}});
  } else if (root === 'error') s = setup({locale, routes: {[`/proposals/${P}`]: readError('conflict', value.reason, 'new-human-request')}});
  else if (root === 'receipt') {
    s = setup({view: 'enrichment-new', id: A, locale, routes: {[`/answers/${A}/enrichments?synthetic=false`]: read(context()),
      [`POST /answers/${A}/enrichments`]: receiptOf(value)}});
    await s.settle();
    s.click(s.one('[data-save]'));
  } else throw new Error(root);
  await s.settle();
  return s;
}
/** The words of every own text of the document; the text `shown` is left out, because a catalog text can hold a code as a word. */
const tokens = (document, shown = null) => new Set(document.elements()
  .flatMap(node => words(shown ? node.ownText.replaceAll(shown, ' ') : node.ownText)));
const expectedText = (leaf, value, translator) => {
  const map = leaf.maps.find(item => Object.hasOwn(item, value));
  return map ? map[value](translator) : translator.t('research.value.unknown');
};
/** The roots that a screen fills from a wire value; `derived` is computed by the screen (see the approval state test). */
const WIRE_ROOTS = ['list', 'proposal', 'enrichments', 'journey', 'evidence', 'receipt', 'error'];

test('mount contract, approval state and subject parsing', () => {
  const node = (attributes) => ({getAttribute: name => attributes[name] ?? null});
  assert.deepEqual(readMount(node({'data-research-view': 'proposals'})), {view: 'proposals', id: null, synthetic: false});
  assert.deepEqual(readMount(node({'data-research-view': 'proposal', 'data-proposal-id': P})), {view: 'proposal', id: P, synthetic: false});
  assert.deepEqual(readMount(node({'data-research-view': 'enrichment-new', 'data-answer-id': A, 'data-include-synthetic': 'true'})),
    {view: 'enrichment-new', id: A, synthetic: true});
  assert.deepEqual(readMount(node({'data-research-view': 'journey', 'data-journey-id': UPPER})), {view: 'journey', id: 'invalid', synthetic: false});
  assert.deepEqual(readMount(node({'data-research-view': 'proposal'})), {view: 'proposal', id: 'invalid', synthetic: false});
  assert.equal(readMount(node({'data-research-view': 'other'})).view, 'invalid');
  assert.equal(approvalState(null, null), 'not_approved');
  assert.equal(approvalState(false, null), 'not_approved');
  assert.equal(approvalState({approval_id: AP}, null), 'approved');
  assert.equal(approvalState(true, null), 'approved');
  assert.equal(approvalState({approval_id: AP}, {task_id: T}), 'submitted');
  assert.equal(approvalState(true, T), 'submitted');
  assert.deepEqual(approvalState({state: 'unreadable', code: 'a1_value_unreadable'}, null), {state: 'unreadable'});
  assert.deepEqual(approvalState(7, null), {state: 'unreadable'});
  assert.deepEqual(parseSubjects(' brand-a \n\n brand-b\r\nbrand-c '), ['brand-a', 'brand-b', 'brand-c']);
  assert.equal(readScope(`?scope=${P}`), P);
  assert.equal(readScope('?scope=nope'), 'invalid');
  assert.equal(readScope(''), null);
});

/** Read a Python tuple of quoted strings `NAME = (...)` from source text. */
function pythonTuple(source, name) {
  const match = source.match(new RegExp(`^${name} = \\(([^)]*)\\)`, 'm'));
  assert.ok(match, name);
  return [...match[1].matchAll(/'([^']+)'/g)].map(item => item[1]);
}

test('E41 consumer part: each A1 reason, spending basis, uncertainty, allowed action and kind has a map entry and EN/KO text', async () => {
  const source = await readFile(new URL('../../src/smi_review/research_reads.py', import.meta.url), 'utf8');
  const reasons = ['NOT_FOUND_REASONS', 'CONFLICT_REASONS', 'RESUME_REASONS', 'INVALID_REASONS', 'CONFIGURATION_REASONS'].flatMap(name => pythonTuple(source, name));
  assert.match(source, /^A1_REASONS = \(\*NOT_FOUND_REASONS, \*CONFLICT_REASONS, \*RESUME_REASONS, \*INVALID_REASONS, \*CONFIGURATION_REASONS\)$/m);
  const routes = ['FIXTURE_ROUTE', 'KEYWORD_ROUTE', 'LIVE_ROUTE'].map(name => source.match(new RegExp(`^${name} = '([^']+)'`, 'm'))[1]);
  const lists = [[reasons, RESEARCH_REASON_TEXT, 'research.reason.'], [pythonTuple(source, 'SPENDING_BASES'), RESEARCH_SPENDING_TEXT, 'research.spending.'],
    [pythonTuple(source, 'UNCERTAINTY'), RESEARCH_UNCERTAINTY_TEXT, 'research.uncertainty.'],
    [pythonTuple(source, 'ALLOWED_ACTIONS'), RESEARCH_ACTION_TEXT, 'research.action.'], [pythonTuple(source, 'KINDS'), RESEARCH_KIND_TEXT, 'research.kind.'],
    [routes, RESEARCH_ROUTE_TEXT, 'research.route.'],
    [['refresh', 'fill', 'expansion'], RESEARCH_INTENT_TEXT, 'research.intent.'],
    [['missing_published_information', 'published_support_unavailable', 'stale_published_information', 'ambiguous_question_requires_explicit_scope'],
      RESEARCH_GAP_TEXT, 'research.gap.'],
    [['queued', 'collecting', 'ingesting', 'publishing', 'waiting', 'completed', 'failed'], TASK_STATUS_TEXT, 'task.lifecycle.']];
  assert.equal(reasons.length, 25);
  for (const [codes, map, prefix] of lists) {
    assert.deepEqual(Object.keys(map).sort(), [...codes].sort(), prefix);
    for (const locale of ['en', 'ko']) {
      const translator = createI18n(undefined, locale);
      for (const code of codes) {
        // The spending basis `unknown` shows the unknown-value text (S14 E42); every other code has its own key.
        const key = prefix === 'research.spending.' && code === 'unknown' ? 'research.value.unknown' : `${prefix}${code}`;
        assert.ok(catalogs[locale][key], `${locale} ${key}`);
        assert.equal(map[code](translator), catalogs[locale][key]);
        assert.notEqual(map[code](translator), code);
      }
    }
  }
  // The KO texts are Korean text, not copies of the EN texts.
  const keys = Object.keys(catalogs.en).filter(key => key.startsWith('research.'));
  assert.ok(keys.length > 200);
  for (const key of keys) {
    if (key === 'research.eyebrow' || key.startsWith('research.routeDescription.') || /^research\.(?:route|field)\./.test(key) && /ID|URL/.test(catalogs.en[key])) continue;
    assert.match(catalogs.ko[key], /[가-힣]/, key);
    assert.notEqual(catalogs.ko[key], catalogs.en[key], key);
  }
  assert.match(catalogs.ko['research.eyebrow'], /[가-힣]/);
});

test('S14-G1: the AR2 schema has a leaf for each scope review field; references and the profile supplement are data', () => {
  const fields = RESEARCH_DISPLAY.proposal.fields;
  for (const key of ['proposal_id', 'workspace_id', 'kind', 'journey_id', 'answer_id', 'created_at', 'proposer', 'purpose', 'intent', 'subject_ids',
    'search_query', 'search_queries', 'published_from', 'published_before', 'route', 'route_version', 'scope_version', 'scope_digest', 'limits',
    'spending_basis', 'uncertainty', 'approval', 'task', 'allowed_actions', 'references', 'reference_count', 'references_truncated',
    'profile_supplement', 'supplementation_policy', 'selection_policy', 'discovery_policy', 'capability']) assert.ok(Object.hasOwn(fields, key), key);
  assert.equal(fields.references.kind, 'list');
  assert.equal(fields.references.item.kind, 'data');
  assert.equal(fields.profile_supplement.fields.profile_url.kind, 'data');
  assert.equal(fields.profile_supplement.fields.native_id.kind, 'data');
  assert.deepEqual(Object.keys(fields.supplementation_policy.fields), ['version', 'field', 'route', 'max_capture_age_seconds',
    'expected_information_value', 'minimum_information_value']);
  assert.deepEqual(Object.keys(fields.selection_policy.fields), ['version', 'method', 'recency_rule', 'recency_bucket_days', 'engagement_rule',
    'trend_baseline', 'unknown_disposition']);
  assert.deepEqual(Object.keys(fields.discovery_policy.fields), ['max_capture_age_seconds', 'processing_revision']);
  assert.deepEqual(Object.keys(fields.capability.fields), ['registry_version', 'route', 'entry_digest']);
});

/** The code leaves that E45 names, as `root.path` (a list item is 0). The walk below visits each one. */
const E45_LEAVES = ['list.intent', 'list.route', 'proposal.kind', 'proposal.proposer', 'proposal.intent', 'proposal.route', 'proposal.spending_basis',
  'proposal.uncertainty.0', 'proposal.approval.approver', 'proposal.task.status', 'proposal.allowed_actions.0', 'proposal.capability.route',
  'proposal.supplementation_policy.field', 'proposal.supplementation_policy.route',
  'enrichments.gap', 'journey.gap', 'journey.pending_scope.intent', 'journey.task.status', 'journey.completion.outcome',
  'journey.completion.failure_code', 'evidence.status', 'evidence.limitation', 'evidence.limits.0', 'evidence.findings.0.kind',
  'evidence.findings.0.freshness.state', 'evidence.findings.0.freshness.reason', 'evidence.findings.0.freshness.basis', 'receipt.status',
  'error.reason', 'derived.approval_state'];

test('E45: every code of every A1 leaf renders through the catalog in EN and KO; visited leaves equal the RESEARCH_DISPLAY leaves', async t => {
  const schema = Object.entries(RESEARCH_DISPLAY).flatMap(([root, kind]) => codeLeaves(kind).map(leaf => ({...leaf, root, name: `${root}.${leaf.path.join('.')}`})));
  assert.deepEqual(schema.map(leaf => leaf.name).sort(), [...E45_LEAVES].sort());
  const visited = new Set();
  let renders = 0;
  for (const locale of ['en', 'ko']) {
    const baselines = {};
    for (const root of WIRE_ROOTS) baselines[root] = tokens((await screenFor(root, BASES[root], locale)).document);
    for (const leaf of schema.filter(item => item.root !== 'derived')) {
      for (const value of [...leaf.codes, 'zzz']) {
        const s = await screenFor(leaf.root, withLeaf(BASES[leaf.root], leaf, value), locale);
        renders++;
        const where = `${leaf.name}=${value} (${locale})`;
        const expected = expectedText(leaf, value, s.translator);
        assert.ok(expected && expected !== value, where);
        // The element that shows the leaf keeps the code in `data-value` and shows the catalog text.
        const shown = s.document.elements().filter(node => (node.getAttribute('data-value') ?? '').split(' ').includes(value));
        assert.ok(shown.some(node => node.textContent.includes(expected)), `${where}: ${shown.map(node => node.textContent).join(' | ')}`);
        const added = [...tokens(s.document, expected)].filter(token => !baselines[leaf.root].has(token));
        assert.ok(!added.includes(value), `${where}: raw code shown`);
      }
      visited.add(leaf.name);
    }
    // The derived approval state: the screen computes it from the approval and the task of the AR2 read.
    for (const [state, changes] of [['not_approved', {approval: null, task: null}], ['approved', {task: null}], ['submitted', {}]]) {
      const s = await screenFor('proposal', review(changes), locale);
      const line = s.one('[data-field="approval_state"]');
      assert.equal(line.getAttribute('data-value'), state);
      assert.ok(line.textContent.includes(catalogs[locale][`research.approval.${state}`]), `${state} ${locale}`);
      renders++;
    }
    visited.add('derived.approval_state');
  }
  assert.deepEqual([...visited].sort(), [...E45_LEAVES].sort());
  t.diagnostic(`RESEARCH_DISPLAY walk: ${visited.size} code leaves, ${renders} renders in EN and KO`);
});

/** Every code of every map of RESEARCH_DISPLAY. */
const CODE_UNION = new Set(Object.values(RESEARCH_DISPLAY).flatMap(kind => codeLeaves(kind).flatMap(leaf => leaf.codes)));
/** Codes that are also ordinary words of a catalog text (case-sensitive). Each reason names a catalog text that holds the word. */
const CODE_WORDS = new Map([
  ['unknown', 'EN inspector.state.empty "... Its criteria stay unknown." (shared inspector text)'],
  ['failed', 'EN task.code.provider_snapshot_failed "The provider snapshot failed." (a completion failure code)'],
  ['failure', 'EN task.code.unclassified_failure "The failure has no known classification." (a completion failure code)'],
  ['interpretation', 'EN task.code.interpretation_selection_limit "The interpretation selection limit was reached." (a completion failure code)'],
  ['saved', 'EN error.conflict "The saved version changed. ..." (shared error text)'],
  ['accepted', 'EN error.invalidRequest "The request could not be accepted. ..." (shared error text)'],
]);
/** The code tokens of the own text of each element; the route description is prose (S14 parity text) and is left out. */
const codeTokens = document => document.elements().filter(node => !node.hasAttribute('data-route-description'))
  .flatMap(node => words(node.ownText).filter(token => CODE_UNION.has(token) && !CODE_WORDS.has(token)).map(token => `${token} in "${node.ownText}"`));

test('E45: no code token shows in any element text, and no catalog text equals its code', async () => {
  assert.ok(CODE_UNION.has('approve') && CODE_UNION.has('proposal_scope_conflict') && CODE_UNION.has('fixture-json'));
  const catalogWords = new Set(['en', 'ko'].flatMap(locale => Object.values(catalogs[locale]).flatMap(words)));
  assert.deepEqual([...CODE_WORDS.keys()].filter(word => !catalogWords.has(word) || !CODE_UNION.has(word)), []);
  const maps = [...new Set(Object.values(RESEARCH_DISPLAY).flatMap(kind => codeLeaves(kind).flatMap(leaf => leaf.maps)))];
  const named = [];
  for (const locale of ['en', 'ko']) {
    const translator = createI18n(undefined, locale);
    for (const map of maps) {
      for (const [value, text] of Object.entries(map)) {
        const shown = text(translator);
        if (shown === value || words(shown).includes(value) && !CODE_WORDS.has(value)) named.push(`${locale}: ${value} -> ${shown}`);
      }
    }
  }
  assert.deepEqual(named, []);
  let screens = 0;
  for (const locale of ['en', 'ko']) {
    for (const root of WIRE_ROOTS) {
      assert.deepEqual(codeTokens((await screenFor(root, BASES[root], locale)).document), [], `${root} (${locale})`);
      screens++;
      for (const leaf of codeLeaves(RESEARCH_DISPLAY[root])) {
        for (const value of [...leaf.codes, 'zzz']) {
          const s = await screenFor(root, withLeaf(BASES[root], leaf, value), locale);
          assert.deepEqual(codeTokens(s.document), [], `${root}.${leaf.path.join('.')}=${value} (${locale})`);
          screens++;
        }
      }
    }
    // The other views and states: the list, the form, the action controls and each route description.
    for (const route of ['fixture-json', 'brightdata-tiktok-keyword', 'future-route']) {
      assert.deepEqual(codeTokens((await screenFor('proposal', review({route, allowed_actions: ['submit']}), locale)).document), [], route);
    }
  }
  assert.ok(screens > 0);
});

test('E46: null, the unreadable value, a number and an unknown code at each code leaf show the three value texts, never a raw value', async () => {
  for (const locale of ['en', 'ko']) {
    const translator = createI18n(undefined, locale);
    const none = translator.t('research.value.none'), unreadable = translator.t('research.value.unreadable'), unknown = translator.t('research.value.unknown');
    // The total function, at every code leaf of every root (the derived and error roots included).
    for (const [root, kind] of Object.entries(RESEARCH_DISPLAY)) {
      for (const leaf of codeLeaves(kind)) {
        // An actor leaf is the code of the actor kind; the leaf kind is the code kind of its maps.
        const leafKind = {kind: 'code', maps: leaf.maps};
        assert.equal(researchDisplay(leafKind, null).text(translator), none);
        assert.equal(researchDisplay(leafKind, undefined).text(translator), none);
        assert.equal(researchDisplay(leafKind, {state: 'unreadable'}).text(translator), unreadable);
        assert.equal(researchDisplay(leafKind, {state: 'unreadable', code: 'a1_value_unreadable'}).text(translator), unreadable);
        assert.equal(researchDisplay(leafKind, 4242).text(translator), unreadable, `${root}.${leaf.path.join('.')}`);
        assert.equal(researchDisplay(leafKind, 'zzz').text(translator), unknown);
        assert.deepEqual(researchDisplay(leafKind, 'zzz').codes, ['zzz']);
      }
    }
    // The screens: each wire root with each value at each code leaf.
    for (const root of WIRE_ROOTS.filter(name => name !== 'error')) {
      for (const leaf of codeLeaves(RESEARCH_DISPLAY[root])) {
        for (const [value, text] of [[null, none], [{state: 'unreadable', code: 'a1_value_unreadable'}, unreadable], [4242, unreadable], ['zzz', unknown]]) {
          const s = await screenFor(root, withLeaf(BASES[root], leaf, value), locale);
          const where = `${root}.${leaf.path.join('.')}=${JSON.stringify(value)} (${locale})`;
          // The line of the leaf (its `data-field` is a key of the path; a receipt has one status line) shows the value text.
          const keys = leaf.path.filter(key => typeof key === 'string');
          const lines = s.document.elements().filter(node => keys.includes(node.getAttribute('data-field')) || root === 'receipt' && node.hasAttribute('data-receipt'));
          assert.ok(lines.some(node => node.textContent.includes(text)), `${where}: ${lines.map(node => node.textContent).join(' | ')}`);
          const all = s.document.elements().map(node => node.ownText).join('\n');
          for (const raw of ['4242', 'zzz', 'a1_value_unreadable', '{', '"state"', 'null', 'undefined']) assert.ok(!all.includes(raw), `${where}: ${raw}`);
        }
      }
    }
  }
});

test('E62: the scope_review inspector clears on a known withhold, no stale response restores it, and only a governed read shows it again', async () => {
  const late = deferred();
  const responses = [];
  const s = setup({search: `?scope=${P}`, routes: {[`/proposals/${P}`]: read(review()),
    [`/proposals/${P}/evidence`]: () => responses.shift()?.() ?? withheld({selection: {kind: 'scope_review', proposal_id: P}, reason: 'restricted'})}});
  responses.push(() => governedAt(BASE, evidence()));
  await s.settle();
  assert.equal(s.inspector.getAttribute('data-view-state'), 'available');
  assert.equal(s.inspector.querySelectorAll('[data-support-id]').length, 1);
  assert.ok(s.inspector.textContent.includes('Aster Velvet 12'));
  // A revalidation starts and its response is held; the lease then expires, so the held response belongs to an old generation.
  responses.push(() => late.promise);
  s.focus();
  await s.settle();
  await s.time.tick(30_000);
  await s.settle();
  assert.equal(s.inspector.querySelectorAll('[data-support-id]').length, 0);
  assert.ok(!s.inspector.textContent.includes('Aster Velvet 12'));
  // The answer support policy is withdrawn: the next revalidation is withheld.
  s.focus();
  await s.settle();
  assert.equal(s.inspector.getAttribute('data-view-state'), 'restricted');
  assert.equal(s.inspector.querySelector('[data-state-text="restricted"]').textContent, catalogs.en['inspector.state.restricted']);
  assert.equal(s.inspector.querySelectorAll('[data-support-id]').length, 0);
  // The held response of the old generation arrives: it restores nothing.
  late.resolve(governedAt(BASE, evidence({findings: [{...evidence().findings[0], value: 'Stale late value'}]})));
  await s.settle();
  assert.equal(s.inspector.getAttribute('data-view-state'), 'restricted');
  assert.ok(!s.inspector.textContent.includes('Stale late value'));
  assert.equal(s.inspector.querySelectorAll('[data-support-id]').length, 0);
  // Only a later successful governed read shows the values again.
  responses.push(() => governedAt(s.time.wall(), evidence()));
  s.focus();
  await s.settle();
  assert.equal(s.inspector.getAttribute('data-view-state'), 'available');
  assert.ok(s.inspector.textContent.includes('Aster Velvet 12'));
  assert.ok(s.gets().every(path => path === `/proposals/${P}` || path === `/proposals/${P}/evidence`));
});

test('scope_review inspector: the evidence button opens it; a supplied proposal shows the not-applicable text', async () => {
  const s = setup({routes: {[`/proposals/${P}`]: read(review()), [`/proposals/${P}/evidence`]: () => governedAt(BASE, evidence())}});
  await s.settle();
  assert.equal(s.inspector.getAttribute('data-inspector-kind'), null);
  s.click(s.one('[data-open-evidence]'));
  await s.settle();
  assert.equal(new URL(s.place.href).searchParams.get('scope'), P);
  assert.equal(s.inspector.getAttribute('data-inspector-kind'), 'scope_review');
  assert.ok(s.inspector.textContent.includes('Aster Velvet 12'));
  const supplied = setup({search: `?scope=${P}`, routes: {[`/proposals/${P}`]: read(review({kind: 'supplied', journey_id: null, answer_id: null})),
    [`/proposals/${P}/evidence`]: read({state: 'not_applicable'})}});
  await supplied.settle();
  assert.equal(supplied.one('[data-open-evidence]'), null);
  assert.equal(supplied.inspector.querySelector('[data-evidence-state]').textContent, catalogs.en['research.evidence.notApplicable']);
});

test('AC2 then AC3: approval needs the explicit confirmation; each command has a fresh request ID; the controls follow allowed_actions', async () => {
  const before = review({approval: null, task: null, allowed_actions: ['approve']});
  const after = review({task: null, allowed_actions: ['submit']});
  const done = review({allowed_actions: []});
  const s = setup({routes: {[`/proposals/${P}`]: [read(before), read(after), read(done)],
    [`POST /proposals/${P}/approval`]: receiptOf(receipt({status: 'approved', approval_id: AP, journey_id: J})),
    [`POST /proposals/${P}/submission`]: receiptOf(receipt({status: 'accepted', approval_id: AP, task_id: T, journey_id: J}))}});
  await s.settle();
  assert.equal(s.one('[data-submit]'), null);
  const approve = s.one('[data-approve]'), box = s.one('[data-approve-confirm]');
  assert.equal(box.checked, false);
  assert.ok(approve.hasAttribute('disabled'));
  s.click(approve);
  await s.settle();
  assert.equal(s.posts().length, 0, 'no approval without the confirmation');
  box.checked = true;
  box.dispatchEvent(new Event('change'));
  assert.ok(!approve.hasAttribute('disabled'));
  s.click(approve);
  await s.settle();
  const [approval] = s.posts();
  assert.deepEqual(Object.keys(approval.body), ['request_id', 'payload']);
  assert.deepEqual(approval.body.payload, {scope_digest: DIGEST, confirmed: true});
  assert.match(approval.body.request_id, /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/);
  assert.equal(s.one('[data-command-status]').getAttribute('data-command-state'), 'done');
  assert.equal(s.text('[data-receipt]'), catalogs.en['research.receipt.approved']);
  // The read after the approval allows the submission only.
  assert.equal(s.one('[data-approve]'), null);
  s.click(s.one('[data-submit]'));
  await s.settle();
  const submission = s.posts()[1];
  assert.deepEqual(submission.body.payload, {scope_digest: DIGEST, approval_id: AP});
  assert.notEqual(submission.body.request_id, approval.body.request_id);
  assert.equal(s.text('[data-receipt]'), catalogs.en['research.receipt.accepted']);
  assert.equal(s.one('[data-command-status]').querySelector('[data-link="task"]').getAttribute('href'), `/tasks/${T}`);
  assert.equal(s.one('[data-submit]'), null);
  assert.equal(s.one('[data-research-actions]').children.length, 0);
});

test('a result that is not known keeps the request ID for the retry; a 409 shows the A1 reason and offers no retry', async () => {
  const s = setup({routes: {[`/proposals/${P}`]: read(review({task: null, allowed_actions: ['submit']})),
    [`POST /proposals/${P}/submission`]: [commandError('unavailable', null, 'unknown-external-response'),
      receiptOf(receipt({status: 'accepted', task_id: T, approval_id: AP}))]}});
  await s.settle();
  s.click(s.one('[data-submit]'));
  await s.settle();
  const status = s.one('[data-command-status]');
  assert.equal(status.getAttribute('data-command-state'), 'uncertain');
  assert.equal(status.querySelector('[data-uncertain]').textContent, catalogs.en['research.command.uncertain']);
  const first = s.posts()[0].body.request_id;
  assert.equal(status.querySelector('[data-request-id]').textContent, first);
  s.click(status.querySelector('[data-retry-same]'));
  await s.settle();
  assert.equal(s.posts().length, 2);
  assert.equal(s.posts()[1].body.request_id, first);
  assert.equal(s.posts()[1].body.payload.approval_id, AP);
  assert.equal(status.getAttribute('data-command-state'), 'done');

  const c = setup({routes: {[`/proposals/${P}`]: read(review({approval: null, task: null})),
    [`POST /proposals/${P}/approval`]: commandError('conflict', 'proposal_scope_conflict', 'new-human-request')}});
  await c.settle();
  const box = c.one('[data-approve-confirm]');
  box.checked = true;
  box.dispatchEvent(new Event('change'));
  c.click(c.one('[data-approve]'));
  await c.settle();
  const conflict = c.one('[data-command-status]');
  assert.equal(conflict.getAttribute('data-command-state'), 'conflict');
  assert.equal(conflict.querySelector('[data-research-reason]').textContent, catalogs.en['research.reason.proposal_scope_conflict']);
  assert.equal(conflict.querySelector('[data-research-reason]').getAttribute('data-value'), 'proposal_scope_conflict');
  assert.equal(conflict.querySelector('[data-retry-same]'), null);
});

test('AC1 form: the exact scope, the synthetic choice of the page, a kept draft and the exact-local-resume retry', async () => {
  const path = `/answers/${A}/enrichments`;
  const s = setup({view: 'enrichment-new', id: A, synthetic: true, routes: {[`${path}?synthetic=true`]: read(context({gap: 'stale_published_information'})),
    [`POST ${path}`]: [commandError('conflict', 'assistant_proposal_not_saved', 'exact-local-resume'), receiptOf(receipt())]}});
  await s.settle();
  assert.deepEqual(s.gets(), [`${path}?synthetic=true`]);
  assert.equal(s.text('[data-synthetic-note]'), catalogs.en['research.enrichment.synthetic']);
  const input = name => s.one(`[data-input="${name}"]`);
  assert.equal(input('intent').value, 'refresh', 'a stale gap proposes refresh first');
  input('subject_ids').value = 'brand-aster\n\n  brand-velvet ';
  input('search_query').value = '-aster  ';
  input('published_from').value = FROM;
  input('published_before').value = BEFORE;
  s.click(s.one('[data-save]'));
  await s.settle();
  const [first] = s.posts();
  assert.deepEqual(first.body.payload, {intent: 'refresh', subject_ids: ['brand-aster', 'brand-velvet'], search_query: '-aster  ',
    published_from: FROM, published_before: BEFORE, include_synthetic: true});
  const status = s.one('[data-command-status]');
  assert.equal(status.getAttribute('data-command-state'), 'uncertain');
  assert.equal(status.querySelector('[data-research-reason]').textContent, catalogs.en['research.reason.assistant_proposal_not_saved']);
  assert.equal(input('search_query').value, '-aster  ', 'the draft stays');
  s.click(status.querySelector('[data-retry-same]'));
  await s.settle();
  assert.equal(s.posts()[1].body.request_id, first.body.request_id);
  assert.equal(status.getAttribute('data-command-state'), 'done');
  assert.equal(status.querySelector('[data-link="journey"]').getAttribute('href'), `/assistant-enrichments/${J}`);
  assert.equal(status.querySelector('[data-link="proposal"]').getAttribute('href'), `/proposals/${P}`);
  assert.equal(s.gets().length, 2, 'a recorded save reads the follow-ups again');

  const plainPage = setup({view: 'enrichment-new', id: A, routes: {[`${path}?synthetic=false`]: read(context()), [`POST ${path}`]: receiptOf(receipt())}});
  await plainPage.settle();
  assert.equal(plainPage.one('[data-synthetic-note]'), null);
  assert.equal(plainPage.one('[data-input="intent"]').value, 'fill');
  plainPage.click(plainPage.one('[data-save]'));
  await plainPage.settle();
  assert.ok(!Object.hasOwn(plainPage.posts()[0].body.payload, 'include_synthetic'));
  assert.notEqual(plainPage.posts()[0].body.request_id, first.body.request_id);

  const noGap = setup({view: 'enrichment-new', id: A, routes: {[`${path}?synthetic=false`]: read(context({gap: null, journeys: [], journey_count: 0}))}});
  await noGap.settle();
  assert.equal(noGap.text('[data-no-gap]'), catalogs.en['research.enrichment.noGap']);
  assert.ok(noGap.one('[data-save]').hasAttribute('disabled'));
  noGap.click(noGap.one('[data-save]'));
  await noGap.settle();
  assert.equal(noGap.posts().length, 0);
});

test('AR1 list: rows link to the scope review and the task; next_cursor pages', async () => {
  const s = setup({view: 'proposals', routes: {'/proposals': read({proposals: [proposalItem()], next_cursor: P}),
    [`/proposals?cursor=${P}`]: read({proposals: [proposalItem({proposal_id: P2, approved: false, task_id: null})], next_cursor: null})}});
  await s.settle();
  assert.equal(s.one('[data-proposal-link]').getAttribute('href'), `/proposals/${P}`);
  assert.equal(s.one('[data-proposal-row]').querySelector('[data-link="task"]').getAttribute('href'), `/tasks/${T}`);
  assert.equal(s.one('[data-proposal-row]').querySelector('[data-field="approval_state"]').getAttribute('data-value'), 'submitted');
  s.click(s.one('[data-next-page]'));
  await s.settle();
  assert.deepEqual(s.gets(), ['/proposals', `/proposals?cursor=${P}`]);
  assert.equal(s.one('[data-proposal-row]').getAttribute('data-proposal-id'), P2);
  assert.equal(s.one('[data-next-page]'), null);
  const empty = setup({view: 'proposals', routes: {'/proposals': read({proposals: [], next_cursor: null})}});
  await empty.settle();
  assert.equal(empty.text('[data-research-state="empty"]'), catalogs.en['research.list.empty']);
});

test('AR4 follow-up: answer, later question, proposal, task and completion links; the pending scope note', async () => {
  const s = setup({view: 'journey', id: J, routes: {[`/assistant-enrichments/${J}`]: read(journey({include_synthetic: true}))}});
  await s.settle();
  const href = name => s.one(`[data-link="${name}"]`)?.getAttribute('href') ?? null;
  assert.equal(href('answer'), `/knowledge/answers/${A}?include_synthetic=yes`);
  assert.equal(href('later-question'), '/knowledge/questions');
  assert.equal(href('proposal'), `/proposals/${P}`);
  assert.equal(href('task'), `/tasks/${T}`);
  assert.equal(href('completion'), `/inbox/${E}`);
  assert.equal(s.text('[data-pending-scope]'), catalogs.en['research.journey.pending']);
  assert.equal(s.text('[data-answer-note]'), catalogs.en['research.journey.answerNote']);
  const other = setup({view: 'journey', id: J, routes: {[`/assistant-enrichments/${J}`]: read(journey({pending_scope: null, completion: null,
    answer_href: 'https://example.test/x'}))}});
  await other.settle();
  assert.equal(other.one('[data-pending-scope]'), null);
  assert.equal(other.one('[data-link="answer"]'), null, 'an unsafe href is not a link');
  assert.equal(other.text('[data-no-completion]'), catalogs.en['research.journey.noCompletion']);
});

test('the scope review shows the route description of its route and selection policy', async () => {
  assert.deepEqual(Object.keys(RESEARCH_ROUTE_DESCRIPTION_TEXT).sort(), ['fixture', 'keywordRanked', 'keywordUnranked', 'live', 'unknown']);
  for (const [changes, key] of [[{route: 'fixture-json'}, 'fixture'], [{selection_policy: null}, 'keywordUnranked'], [{}, 'keywordRanked'],
    [{route: 'brightdata-tiktok-keyword'}, 'live'], [{route: 'future-route'}, 'unknown'], [{route: {state: 'unreadable'}}, 'unknown']]) {
    assert.equal(routeDescriptionKey(review(changes)), key);
    for (const locale of ['en', 'ko']) {
      const s = await screenFor('proposal', review(changes), locale);
      const node = s.one('[data-route-description]');
      assert.equal(node.getAttribute('data-route-description'), key);
      assert.equal(node.textContent, catalogs[locale][`research.routeDescription.${key}`]);
    }
  }
  // E42: a stored route that is not installed shows the unknown-value text for the route and the spending basis.
  const s = await screenFor('proposal', review({route: 'future-route', spending_basis: 'unknown'}), 'en');
  assert.equal(s.text('[data-field="route"]'), `Route: ${catalogs.en['research.value.unknown']}`);
  assert.equal(s.text('[data-field="spending_basis"]'), `Spending basis: ${catalogs.en['research.value.unknown']}`);
  assert.ok(!catalogs.en['research.routeDescription.keywordRanked'].includes('source response order'));
  for (const [key, method] of [['keywordUnranked', 'literal-caption-subject-time-v1'], ['keywordRanked', 'literal-caption-subject-time-v1'],
    ['live', 'brightdata-keyword-caption-time-v1']]) {
    for (const locale of ['en', 'ko']) assert.ok(catalogs[locale][`research.routeDescription.${key}`].includes(method), `${locale} ${key}`);
  }
});

test('not found: a malformed ID or view sends no request; 404 and 400 show the not-found text and the reason', async () => {
  for (const [view, id] of [['proposal', 'abc'], ['journey', UPPER], ['enrichment-new', ''], ['other', P]]) {
    const s = setup({view, id});
    await s.settle();
    assert.equal(s.text('[data-research-state="not-found"]'), catalogs.en['research.notFound'], `${view} ${id}`);
    assert.deepEqual(s.gets(), []);
  }
  for (const code of ['not_found', 'invalid_request']) {
    const s = setup({routes: {[`/proposals/${P}`]: readError(code, code === 'not_found' ? 'enrichment_proposal_not_found' : null)}});
    await s.settle();
    assert.equal(s.text('[data-research-state="not-found"]'), catalogs.en['research.notFound']);
    assert.equal(s.one('[data-research-reason]')?.textContent ?? null,
      code === 'not_found' ? catalogs.en['research.reason.enrichment_proposal_not_found'] : null);
    assert.equal(s.one('[data-approve]'), null);
  }
});

test('locale switch EN/KO/EN keeps element identity and draft values and starts no read', async () => {
  const s = setup({view: 'enrichment-new', id: A, routes: {[`/answers/${A}/enrichments?synthetic=false`]: read(context())}});
  await s.settle();
  s.one('[data-input="search_query"]').value = 'Aster는';
  const before = s.document.elements();
  const reads = s.calls.length;
  for (const locale of ['ko', 'en', 'ko']) {
    s.translator.set(locale);
    applyLocale(s.document, s.translator);
    assert.deepEqual(s.document.elements(), before);
    assert.equal(s.text('[data-field="gap"]'), `${catalogs[locale]['research.field.gap']}: ${catalogs[locale]['research.gap.missing_published_information']}`);
    assert.equal(s.one('[data-save]').textContent, catalogs[locale]['research.enrichment.save']);
    assert.equal(s.root.getAttribute('lang'), locale);
  }
  assert.equal(s.one('[data-input="search_query"]').value, 'Aster는');
  assert.equal(s.calls.length, reads);
});

test('close disposes the views; the screen uses no browser storage, markup API or JSON text', async () => {
  const s = setup({routes: {[`/proposals/${P}`]: read(review())}});
  await s.settle();
  s.research.close();
  s.workspace.close();
  const calls = s.calls.length;
  s.focus();
  await s.time.tick(60_000);
  await s.settle();
  assert.equal(s.calls.length, calls);
  for (const name of ['research.mjs', 'workspace.mjs', 'entry.mjs']) {
    const source = await readFile(new URL(`../../src/smi_review/static/client/${name}`, import.meta.url), 'utf8');
    assert.ok(!/\b(?:localStorage|sessionStorage|indexedDB)\s*[.[(]|innerHTML|insertAdjacentHTML|outerHTML/.test(source), name);
  }
  const research = await readFile(new URL('../../src/smi_review/static/client/research.mjs', import.meta.url), 'utf8');
  assert.ok(!research.includes('JSON.stringify'));
  const entry = await readFile(new URL('../../src/smi_review/static/client/entry.mjs', import.meta.url), 'utf8');
  assert.match(entry, /\[data-research\]/);
});

// S14 review round 1 (C2): a value that an owner produces shows as text. AR2 `scope_version` is the stored string; a governed finding
// value is a string, a number, a boolean, the external account key or a caption interpretation value (smi_knowledge.extraction).
const ACCOUNT = {kind: 'account', platform: 'tiktok', namespace: 'public', native_id: 'a1-creator'};
const finding = value => evidence({findings: [{...evidence().findings[0], value}]});

test('scope version from the owner shows as text', async () => {
  for (const locale of ['en', 'ko']) {
    const s = await screenFor('proposal', review({scope_version: 'assistant-offline-v1'}), locale);
    assert.ok(s.text('[data-field="scope_version"]').includes('assistant-offline-v1'), locale);
    assert.ok(!s.root.textContent.includes(catalogs[locale]['research.value.unreadable']), locale);
  }
});

test('an account-key finding value shows its fields', async () => {
  for (const locale of ['en', 'ko']) {
    const s = await screenFor('evidence', finding(ACCOUNT), locale);
    const text = s.inspector.textContent;
    for (const part of ['a1-creator', 'tiktok', 'public', catalogs[locale]['research.field.native_id']]) assert.ok(text.includes(part), `${locale} ${part}`);
    assert.ok(!text.includes(catalogs[locale]['research.value.unreadable']) && !text.includes('{'), `${locale}: ${text}`);
  }
});

/** Each value shape of a caption interpretation (the `required` and `allowed` keys of `smi_knowledge.extraction.validate_support`). */
const INTERPRETATIONS = [
  {brand_id: 'brand-b1', interpretation: 'literal_catalog_alias', stance: 'not_assessed'},
  {product_id: 'product-p1', brand_id: 'brand-b1', specificity: 'family', interpretation: 'literal_catalog_alias', stance: 'not_assessed'},
  {product_id: 'product-p2', brand_id: 'brand-b1', specificity: 'variant', interpretation: 'literal_catalog_alias', stance: 'not_assessed',
    ambiguity: 'multiple_catalog_products'},
  {topic_id: 'topic-t1', interpretation: 'literal_catalog_alias', stance: 'not_assessed'},
  {script: 'kana', language: 'unknown'},
  {marker: 'pr_marker'},
  {marker: 'qoo10_reference'},
];
/** The interpretation codes that are not ordinary words of a catalog text. */
const VALUE_CODES = ['literal_catalog_alias', 'not_assessed', 'multiple_catalog_products', 'pr_marker', 'qoo10_reference'];

test('every finding value shape of the owners shows as labelled text in EN and KO, never as JSON or a code', async () => {
  for (const locale of ['en', 'ko']) {
    for (const value of [ACCOUNT, ...INTERPRETATIONS, 'Aster Velvet 12', 12, true]) {
      const s = await screenFor('evidence', finding(value), locale);
      const text = s.inspector.textContent, where = `${locale} ${JSON.stringify(value)}`;
      assert.ok(!text.includes(catalogs[locale]['research.value.unreadable']) && !text.includes('{'), `${where}: ${text}`);
      const shown = tokens(s.document);
      for (const code of VALUE_CODES) assert.ok(!shown.has(code), `${where}: ${code}`);
      for (const id of ['brand-b1', 'product-p1', 'topic-t1', 'a1-creator']) {
        if (Object.values(value ?? {}).includes(id)) assert.ok(text.includes(id), `${where}: ${id}`);
      }
    }
    // A value of another shape stays unreadable (E46): an unknown key, a nested object, a list and an unknown code.
    for (const value of [{other: 'x'}, {native_id: {deep: 'x'}}, ['a'], {marker: 'zzz'}]) {
      const s = await screenFor('evidence', finding(value), locale);
      const text = s.inspector.textContent;
      const expected = value?.marker === 'zzz' ? 'research.value.unknown' : 'research.value.unreadable';
      assert.ok(text.includes(catalogs[locale][expected]) && !text.includes('{'), `${locale} ${JSON.stringify(value)}: ${text}`);
    }
  }
});

// S14 review round 1 (C3): the open AR1 page revalidates through the shared freshness utility (AC14).
test('the proposal list revalidates through shared freshness', async () => {
  const page = (id, approved) => read({proposals: [proposalItem({proposal_id: id, approved, task_id: null})], next_cursor: id === P ? P : null});
  const s = setup({view: 'proposals', routes: {'/proposals': [page(P, false), page(P, true)], [`/proposals?cursor=${P}`]: [page(P2, false), page(P2, true)]}});
  await s.settle();
  const state = () => s.one('[data-proposal-row]').querySelector('[data-field="approval_state"]').getAttribute('data-value');
  assert.equal(state(), 'not_approved');
  s.focus();
  await s.time.tick(60_000);
  await s.settle();
  assert.ok(s.gets().filter(path => path === '/proposals').length >= 2, s.gets().join(' '));
  assert.equal(state(), 'approved');
  assert.equal(s.text('[data-field="approval_state"]'), `${catalogs.en['research.field.approval_state']}: ${catalogs.en['research.approval.approved']}`);
  // The next page registers its own key and path; the first page is no longer read.
  s.click(s.one('[data-next-page]'));
  await s.settle();
  assert.equal(s.one('[data-proposal-row]').getAttribute('data-proposal-id'), P2);
  const before = s.gets().length;
  s.focus();
  await s.time.tick(60_000);
  await s.settle();
  const later = s.gets().slice(before);
  assert.ok(later.length >= 1 && later.every(path => path === `/proposals?cursor=${P}`), later.join(' '));
  assert.equal(state(), 'approved');
  s.research.close();
  s.workspace.close();
  assert.equal(s.time.timers, 0);
  const calls = s.calls.length;
  s.focus();
  await s.time.tick(60_000);
  await s.settle();
  assert.equal(s.calls.length, calls);
});

// S14 review round 1 (C5, Answerer rule S14-R1-C5): the purpose that the journey owner saves from its gap template shows a localized
// label with the gap text of the screen language in every view; every other purpose shows unchanged.
const GAPS = Object.keys(RESEARCH_GAP_TEXT);
const ownerPurpose = gap => `Investigate assistant knowledge gap: ${gap}`;

test('owner gap purpose is localized in EN and KO', async () => {
  assert.equal(GAPS.length, 4);
  for (const locale of ['en', 'ko']) {
    for (const gap of GAPS) {
      const purpose = ownerPurpose(gap);
      const screens = {list: await screenFor('list', proposalItem({purpose}), locale), proposal: await screenFor('proposal', review({purpose}), locale),
        journey: await screenFor('journey', journey({proposal_id: null, gap: 'missing_published_information',
          pending_scope: {...journey().pending_scope, purpose}}), locale)};
      for (const [view, s] of Object.entries(screens)) {
        const text = s.root.textContent, where = `${locale} ${view} ${gap}`;
        assert.ok(!tokens(s.document).has(gap), `${where}: ${text}`);
        assert.ok(!text.includes('Investigate assistant knowledge gap'), `${where}: ${text}`);
        assert.ok(text.includes(RESEARCH_GAP_TEXT[gap](s.translator)), `${where}: ${text}`);
        const line = s.root.querySelector(view === 'journey' ? '[data-field="pending_scope"]' : '[data-field="purpose"]');
        assert.ok(line.getAttribute('data-value').split(' ').includes(gap), `${where}: ${line.getAttribute('data-value')}`);
      }
    }
    // Every other purpose shows exactly as stored: an unknown gap code, another case, other spaces and human text.
    for (const purpose of [ownerPurpose('zzz'), ownerPurpose('').trimEnd(), `investigate assistant knowledge gap: ${GAPS[0]}`, ` ${ownerPurpose(GAPS[0])}`,
      `${ownerPurpose(GAPS[0])} `, `${ownerPurpose(GAPS[0])}.`, 'Aster lipstick follow-up']) {
      const s = await screenFor('proposal', review({purpose}), locale);
      assert.equal(s.text('[data-field="purpose"]'), `${catalogs[locale]['research.field.purpose']}: ${purpose}`, `${locale} ${JSON.stringify(purpose)}`);
    }
  }
});

// S14 sign-off preparation 2: the escaping fact of the retired review page (base tests/test_tasks.py 530) on the A1 screen. A purpose
// that holds markup shows as its exact text, never escaped again, stripped or turned into elements.
test('a purpose that holds markup shows as text on the scope review, the list and the follow-up, never as elements', async () => {
  const MARKUP = '<script>Fill missing knowledge</script><b>bold</b>';
  const markupTags = s => s.document.elements().map(node => node.tagName).filter(tag => tag === 'SCRIPT' || tag === 'B');
  for (const locale of ['en', 'ko']) {
    const label = catalogs[locale]['research.field.purpose'];
    for (const [root, value] of [['proposal', review({purpose: MARKUP})], ['list', proposalItem({purpose: MARKUP})]]) {
      const s = await screenFor(root, value, locale);
      assert.equal(s.text('[data-field="purpose"]'), `${label}: ${MARKUP}`, `${locale} ${root}`);
      assert.deepEqual(markupTags(s), [], `${locale} ${root}`);
    }
    const s = await screenFor('journey', journey({pending_scope: {...journey().pending_scope, purpose: MARKUP}}), locale);
    assert.ok(s.text('[data-field="pending_scope"]').includes(`${label}: ${MARKUP}`), `${locale}: ${s.text('[data-field="pending_scope"]')}`);
    assert.deepEqual(markupTags(s), [], `${locale} journey`);
  }
});
