import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {createApi} from '../../src/smi_review/static/client/api.mjs';
import {createFreshness} from '../../src/smi_review/static/client/freshness.mjs';
import {createI18n, applyLocale} from '../../src/smi_review/static/client/i18n.mjs';
import {catalogs, TASK_CODE_TEXT, TASK_DISPLAY, TASK_FACT_TEXT, TASK_OUTCOME_TEXT, TASK_PHASE_TEXT, TASK_STATE_TEXT, TASK_STATUS_TEXT}
  from '../../src/smi_review/static/client/catalogs.mjs';
import {mountTasks, readFilters, readTaskPath} from '../../src/smi_review/static/client/tasks.mjs';
import {mountWorkspace, readLineage} from '../../src/smi_review/static/client/workspace.mjs';
import {BASE, clock} from './fixtures.mjs';
import {createDocument, inventory, location} from './dom.mjs';

const ORIGIN = 'http://127.0.0.1:1';
const T = '11111111-1111-4111-8111-111111111111', P1 = '22222222-2222-4222-8222-222222222222';
const P2 = '22222222-2222-4222-8222-222222222223', E = '33333333-3333-4333-8333-333333333333';
const PR = '44444444-4444-4444-8444-444444444444', PT = '55555555-5555-4555-8555-555555555555';
const C = '66666666-6666-4666-8666-666666666666', O1 = '77777777-7777-4777-8777-777777777771';
const O2 = '77777777-7777-4777-8777-777777777772', R = '88888888-8888-4888-8888-888888888888';
const CORRELATION = '12345678-1234-1234-1234-123456789abc';
const SUBMITTED = '2026-11-01T00:00:00+00:00', ACCEPTED = '2026-11-01T00:00:05+00:00';

// The lists of the task owners (S13 contract); the client maps must equal them.
const PHASES = ['accepted', 'snapshot', 'collecting', 'resumed', 'evidence_committed', 'canonical_committed', 'waiting',
  'publication_prepared', 'interpretation_prepared', 'publication_committed', 'completed'];
const STATES = ['failed', 'completed_usable', 'completed_partial', 'completed_no_update', 'waiting', 'queued', 'recoverable', 'published',
  'retrieved_not_usable', 'running'];
const CODES = ['byte_limit_reached', 'discovery_selection_unassessable', 'invalid_discovery_checkpoint', 'evidence_unavailable', 'incomplete_input', 'ingested_support_not_found',
  'input_changed', 'interpretation_selection_limit', 'invalid_interpretation_caption', 'invalid_interpretation_support', 'invalid_interpretation_value',
  'knowledge_preparation_method_changed', 'knowledge_preparation_request_conflict', 'knowledge_support_changed', 'normalization_failed',
  'offline_input_unavailable', 'processing_not_permitted', 'provider_snapshot_canceled', 'provider_snapshot_failed', 'provider_snapshot_pending_limit',
  'publication_request_conflict', 'publication_support_unavailable', 'record_limit_reached', 'replay_unavailable', 'request_limit_reached',
  'source_capability_changed', 'source_unavailable', 'supplementary_source_failure', 'unsupported_task_route',
  'cost_accounting_period_inactive', 'cost_allowance_exhausted', 'cost_control_missing', 'cost_coverage_unavailable', 'cost_scope_paused',
  'live_discovery_cost_configuration_required', 'live_discovery_credentials_required', 'live_discovery_disabled',
  'live_operation_authorization_required', 'live_source_use_authorization_required', 'provider_pending', 'provider_retry_not_due',
  'scheduled_daily_new_post_allowance_exhausted', 'source_policy_disallows_discovery',
  'provider_operation_ambiguous', 'cost_operation_already_executed', 'cost_operation_in_flight_or_uncertain', 'unclassified_failure', 'unclassified_wait'];
const FACT_LABELS = {status: 'Status', outcome: 'Outcome', workspace: 'Workspace', origin: 'Origin', initiator: 'Initiator', submitted: 'Submitted', finished: 'Finished',
  scope_version: 'Scope version', scope: 'Immutable scope', limits: 'Limits', attempt_limit: 'Attempt limit', proposal_approval: 'Proposal approval',
  execution: 'Execution', execution_owner: 'Execution owner', progress: 'Progress', coverage: 'Coverage', failure: 'Failure', waiting: 'Waiting',
  attempts: 'Attempts'};

const base = {api_version: 1, correlation_id: CORRELATION, allowed_actions: [], checked_at: new Date(BASE).toISOString()};
const read = data => ({...base, kind: 'read', data, content_state: 'source_free', frontier: null, display_valid_until: null});
const governed = data => ({...base, kind: 'read', data, content_state: 'governed', frontier: {lineage: 'opaque-z'},
  display_valid_until: new Date(BASE + 30_000).toISOString()});
const withheld = metadata => ({...base, kind: 'read', data: metadata, content_state: 'withheld', frontier: null, display_valid_until: null});
const readError = code => ({...base, kind: 'error', data: {}, content_state: 'source_free', frontier: null, display_valid_until: null,
  error: {code, phase: 'read', retry_kind: 'same-read', next_action: 'retry-read', reason: null}});

const task = (changes = {}) => ({task_id: T, workspace_id: 'local', origin: 'campaign', campaign_id: C, state: 'recoverable', status: 'collecting',
  outcome: null, submitted_at: SUBMITTED, finished_at: null, initiator: {actor_id: 'local-marketer', kind: 'human'},
  proposal_approval: null, scope_version: 1,
  scope: {route: 'synthetic-fixture', purpose: '<script>x</script>', search_queries: ['cushion'], reference_count: 2},
  limits: {max_requests: 5, max_pages: 2, max_records: 100, max_bytes: 1000}, attempt_limit: 3,
  execution: {state: 'recoverable', owner: null}, failure: null, waiting: null, historical_coverage: {collected_observations: 2},
  attempts: [{attempt_id: 'a1', number: 1, run_id: R, recovery_count: 0, started_at: SUBMITTED, finished_at: null}], attempt_count: 1,
  attempts_truncated: false, publication_ids: [], publication_count: 0, publications_truncated: false, completion: null, head: 2,
  progress: {phase: 'collecting'}, interpretation: null, discovery_history: null, daily_allowance: null, plan: null, ...changes});
/** A recorded plan (S27) with its detail step only: `step` holds the members that a test reads. */
const planOf = step => ({state: 'recorded', method_version: 'broad-detail-plan-v1', revision: 1, value_policy_version: 'missing-nickname-v1',
  steps: [{number: 2, kind: 'detail', ...step}], result_statement: null});
const event = (sequence, phase, changes = {}) => ({sequence, phase, status: 'collecting', outcome: null, attempt_id: 'a1', attempt_number: 1,
  execution_id: null, code: null, publication_id: null, recorded_at: ACCEPTED, ...changes});
const page = (events, changes = {}) => {
  const last = events.at(-1)?.sequence ?? 0;
  return {events, cursor: last, head: last, removed_through: 0, reset: null, ...changes};
};
const lineage = (changes = {}) => ({task_id: T, authority: {origin: 'campaign', initiator: {actor_id: 'local-marketer', kind: 'human'}, scope_version: 1,
  approval: null}, limits: {max_requests: 5}, stages: {queue: 'accepted', source: 'completed', ingestion: 'completed', publication: 'published',
  completion: 'usable_update'},
  attempts: [{attempt_id: 'a1', number: 1, run_id: R, recovery_count: 1, started_at: SUBMITTED, finished_at: ACCEPTED,
    producer: {actor_id: 'worker-1', kind: 'automation'}, resumed_by: [{actor_id: 'worker-2', kind: 'automation'}, null], phases: ['collecting', 'resumed'],
    run: {run_id: R, status: 'completed', input_complete: true, requests_used: 2, bytes_used: 300, records_used: 4, issue_count: 1,
      counts: {quarantined: 1, canonical: 3}, waiting: null, sources: [{adapter: 'offline-file', provider: 'offline-synthetic', format_version: 'v1'}]}}],
  attempt_count: 1, attempts_truncated: false,
  publications: [{publication_id: P1, availability: 'available', available_members: 3, unavailable_members: 1}], publication_count: 1,
  publications_truncated: false, support: [{observation_id: O1, derivation_id: null, run_id: R, state: 'usable'},
    {observation_id: O2, derivation_id: null, run_id: R, state: 'usable'}], support_count: 2, support_truncated: false, support_restricted: 0,
  costs_href: `/tasks/${T}/costs`, include_synthetic: true, ...changes});

const settleWith = inFlight => async () => {
  for (let quiet = 0; quiet < 6;) {
    await new Promise(resolve => setImmediate(resolve));
    quiet = inFlight() === 0 ? quiet + 1 : 0;
  }
};

/** Mount T1 and the shared inspector on `/tasks...`; `routes` maps `path?query` to a response, a list (one per read) or a function. */
function setup({path = `/tasks/${T}`, routes = {}, locale = 'en'} = {}) {
  const document = createDocument(['data-tasks', 'data-workspace-detail', 'data-evidence-inspector', 'data-inspector-empty']);
  const time = clock(), events = new EventTarget(), place = location(`${ORIGIN}${path}`);
  const translator = createI18n(undefined, locale), calls = [];
  const queues = Object.fromEntries(Object.entries(routes).map(([key, value]) => [key, Array.isArray(value) ? [...value] : [value]]));
  let inFlight = 0;
  const fetch = async url => {
    inFlight++;
    try {
      const target = new URL(url);
      const pathAndQuery = target.pathname.slice('/api/v1'.length) + target.search;
      calls.push(pathAndQuery);
      const queue = queues[pathAndQuery];
      let next = !queue ? readError('not_found') : queue.length > 1 ? queue.shift() : queue[0];
      if (typeof next === 'function') next = next(pathAndQuery);
      const status = next.kind === 'error' ? (next.error.code === 'not_found' ? 404 : 400) : 200;
      return new Response(JSON.stringify(next), {status, headers: {'content-type': 'application/json'}});
    } finally { inFlight--; }
  };
  const api = createApi({origin: ORIGIN, fetch});
  const freshness = createFreshness({clock: time, timers: time, events});
  const screens = [];
  // As in entry.mjs: a push of one screen routes every screen.
  const history = {get state() { return place.history.state; },
    pushState(...values) { place.history.pushState(...values); for (const screen of screens) screen.route(); },
    replaceState(...values) { place.history.replaceState(...values); }};
  const options = {document, api, translator, freshness, location: place, history, events};
  const workspace = mountWorkspace(options), tasks = mountTasks(options);
  screens.push(workspace, tasks);
  const root = document.querySelector('[data-tasks]'), inspector = document.querySelector('[data-evidence-inspector]');
  const all = selector => root.querySelectorAll(selector);
  const one = selector => root.querySelector(selector);
  const text = selector => one(selector)?.textContent ?? null;
  const focus = () => events.dispatchEvent(new Event('focus'));
  return {document, root, inspector, time, events, place, translator, calls, workspace, tasks, freshness, all, one, text, focus,
    settle: settleWith(() => inFlight)};
}
const detailRoutes = (data = task(), events = [event(1, 'accepted'), event(2, 'collecting')], extra = {}) => ({
  [`/tasks/${T}`]: read(data), [`/tasks/${T}/events?after=0`]: read(page(events)), ...extra});

test('path and query parsing: canonical task IDs, list filters and the lineage selection', () => {
  assert.deepEqual(readTaskPath('/tasks'), {mode: 'list'});
  assert.deepEqual(readTaskPath('/tasks/'), {mode: 'list'});
  assert.deepEqual(readTaskPath(`/tasks/${T}`), {mode: 'task', task: T});
  for (const bad of [`/tasks/AAAAAAAA-AAAA-4AAA-8AAA-AAAAAAAAAAAA`, '/tasks/abc', `/tasks/${T}/extra`]) assert.deepEqual(readTaskPath(bad), {mode: 'task', task: 'invalid'});
  assert.equal(readTaskPath('/'), null);
  assert.deepEqual(readFilters(`?status=waiting&outcome=failure&origin=schedule&campaign_id=${C}`),
    {status: 'waiting', outcome: 'failure', origin: 'schedule', campaign_id: C});
  assert.deepEqual(readFilters('?status=bogus&campaign_id=x'), {status: 'invalid', outcome: null, origin: null, campaign_id: 'invalid'});
  assert.deepEqual(readLineage(`?lineage=${T}&synthetic=true`), {task: T, synthetic: true});
  assert.deepEqual(readLineage('?lineage=nope'), {task: 'invalid', synthetic: false});
});

test('E23 E24: every phase, state and code has EN and KO text; the maps equal the owner lists', () => {
  assert.deepEqual(Object.keys(TASK_PHASE_TEXT).sort(), [...PHASES, 'unknown'].sort());
  assert.deepEqual(Object.keys(TASK_STATE_TEXT).sort(), [...STATES].sort());
  assert.deepEqual(Object.keys(TASK_CODE_TEXT).sort(), [...CODES, 'unknown'].sort());
  assert.deepEqual(Object.keys(TASK_FACT_TEXT), Object.keys(FACT_LABELS));
  for (const locale of ['en', 'ko']) {
    const translator = createI18n(undefined, locale);
    for (const [prefix, map] of [['task.phase.', TASK_PHASE_TEXT], ['task.state.', TASK_STATE_TEXT], ['task.code.', TASK_CODE_TEXT], ['task.fact.', TASK_FACT_TEXT]]) {
      for (const [code, fn] of Object.entries(map)) {
        assert.ok(catalogs[locale][`${prefix}${code}`], `${locale} ${prefix}${code}`);
        assert.equal(fn(translator), catalogs[locale][`${prefix}${code}`]);
      }
    }
  }
  for (const [key, label] of Object.entries(FACT_LABELS)) assert.equal(catalogs.en[`task.fact.${key}`], label);
  assert.equal(catalogs.en['task.interpretation.prepared'], 'Caption interpretation prepared');
  assert.equal(catalogs.ko['task.interpretation.prepared'], '캡션 해석 준비 완료');
});

test('element text contract: state, facts, events, route note and stored text as text only', async () => {
  const data = task({execution: {state: 'recoverable', owner: {actor_id: 'worker-1', kind: 'service'}},
    limits: {state: 'unreadable', code: 'task_limits_unreadable'}, waiting: null});
  const s = setup({routes: detailRoutes(data, [event(1, 'accepted'), event(2, 'collecting', {recorded_at: null, code: 'provider_pending'}),
    event(3, 'publication_committed', {publication_id: P1})])});
  await s.settle();
  assert.equal(s.text('[data-task-state]'), 'Stopped. It can resume from saved progress');
  const facts = Object.fromEntries(s.one('[data-task-facts]').children.map(node => [node.getAttribute('data-fact'), node]));
  assert.deepEqual(Object.keys(facts), Object.keys(FACT_LABELS));
  for (const node of Object.values(facts)) assert.equal(node.children.length, 0, 'one text node per fact');
  assert.equal(facts.execution.textContent, `Execution: ${catalogs.en['task.execution.recoverable']}`);
  assert.equal(facts.origin.textContent, `Origin: ${catalogs.en['task.origin.campaign']}`);
  assert.equal(facts.status.textContent, `Status: ${catalogs.en['task.lifecycle.collecting']}`);
  assert.equal(facts.outcome.textContent, `Outcome: ${data.outcome ?? 'None'}`);
  assert.equal(facts.workspace.textContent, 'Workspace: local');
  // The owner kind `service` is outside the actor kinds of progress.known_actor: it shows the unknown text.
  assert.equal(facts.execution_owner.textContent, `Execution owner: worker-1 (${catalogs.en['task.value.unknown']})`);
  assert.equal(facts.progress.textContent, `Progress: ${catalogs.en['task.phase.collecting']}`);
  assert.equal(facts.attempt_limit.textContent, 'Attempt limit: 3');
  assert.equal(facts.failure.textContent, 'Failure: None');
  assert.equal(facts.finished.textContent, 'Finished: None');
  assert.equal(facts.limits.textContent, `Limits: ${catalogs.en['task.value.unreadable']}`);
  const en = catalogs.en;
  assert.equal(facts.initiator.textContent, `Initiator: local-marketer (${en['task.actorKind.human']})`);
  // R3-C1: a record shows its declared fields with catalog labels; the route outside TASK_ROUTES shows the unknown text.
  assert.equal(facts.scope.textContent, `Immutable scope: ${en['task.field.route']}: ${en['task.value.unknown']}; ${en['task.field.purpose']}: <script>x</script>; `
    + `${en['task.field.search_queries']}: (cushion); ${en['task.field.reference_count']}: 2`);
  assert.ok(!facts.scope.textContent.includes('{'));
  assert.ok(facts.scope.textContent.includes('<script>x</script>'));
  assert.ok(!inventory(s.document).tags.has('SCRIPT'));
  assert.ok(s.text('[data-route-note]').startsWith('Synthetic development inputs.'));
  assert.equal(s.text('[data-task-accepted]'), `Queue acceptance: ${ACCEPTED}`);
  assert.equal(s.one('[data-task-history-note]'), null);
  const rows = s.all('[data-task-event]');
  assert.deepEqual(rows.map(row => row.getAttribute('data-sequence')), ['1', '2', '3']);
  assert.equal(rows[0].querySelector('[data-phase]').textContent, 'Accepted in the queue');
  assert.equal(rows[0].querySelector('[data-time]').textContent, ACCEPTED);
  assert.equal(rows[0].querySelector('[data-code]'), null);
  assert.equal(rows[0].querySelector('[data-publication]'), null);
  assert.equal(rows[1].querySelector('[data-time]').textContent, catalogs.en['task.timeline.timeUnknown']);
  assert.equal(rows[1].querySelector('[data-code]').textContent, catalogs.en['task.code.provider_pending']);
  assert.equal(rows[2].querySelector('[data-publication]').textContent, P1);
  assert.equal(rows[2].querySelector('[data-publication]').getAttribute('href'), `/knowledge/publications/${P1}?include_synthetic=yes`);
  assert.deepEqual(s.calls, [`/tasks/${T}`, `/tasks/${T}/events?after=0`]);

  const live = setup({routes: detailRoutes(task({scope: {route: 'brightdata-tiktok-keyword'}}))});
  await live.settle();
  assert.ok(live.text('[data-route-note]').startsWith('Bright Data TikTok keyword discovery.'));
});

test('E25: an unknown phase or code shows the unknown text and does not throw', async () => {
  const s = setup({routes: detailRoutes(task({state: 'future_state'}), [event(1, 'accepted'), event(2, 'future_phase', {code: 'future_code'}),
    event(3, {state: 'unreadable', code: 'x'}, {code: {state: 'unreadable', code: 'y'}})])});
  await s.settle();
  const rows = s.all('[data-task-event]');
  assert.equal(rows.length, 3);
  assert.equal(rows[1].querySelector('[data-phase]').textContent, catalogs.en['task.phase.unknown']);
  assert.equal(rows[1].querySelector('[data-code]').textContent, catalogs.en['task.code.unknown']);
  // R3-C1: the unreadable value shows the unreadable text at every leaf; a state outside the owner set shows the unknown text.
  assert.equal(rows[2].querySelector('[data-phase]').textContent, catalogs.en['task.value.unreadable']);
  assert.equal(rows[2].querySelector('[data-code]').textContent, catalogs.en['task.value.unreadable']);
  assert.equal(s.text('[data-task-state]'), catalogs.en['task.value.unknown']);
});

test('E49: completion, offer, cost, publication and proposal links; no accept control', async () => {
  const links = s => Object.fromEntries(s.all('[data-link]').map(node => [node.getAttribute('data-link'), node.getAttribute('href')]));
  const accept = s => s.document.elements().filter(node => /accept/i.test(JSON.stringify(node.attributes)) && node.tagName === 'BUTTON');
  const offered = setup({routes: detailRoutes(task({state: 'completed_usable', outcome: 'usable_update', completion: {event_id: E, regeneration_offered: true},
    publication_ids: [P1, P2], publication_count: 2,
    proposal_approval: {approval_id: 'ap', request_id: 'rq', proposal_id: PR, scope_digest: 'd', approver: {actor_id: 'local-marketer', kind: 'human'},
      approved_at: SUBMITTED, task_id: T}}))});
  await offered.settle();
  assert.deepEqual(links(offered), {costs: `/tasks/${T}/costs`, completion: `/inbox/${E}`, offer: `/?view=offer&offer=${E}`, proposal: `/proposals/${PR}`});
  assert.deepEqual(offered.all('[data-publication-link]').map(node => node.getAttribute('href')),
    [`/knowledge/publications/${P1}?include_synthetic=yes`, `/knowledge/publications/${P2}?include_synthetic=yes`]);
  assert.equal(accept(offered).length, 0);
  const plain = setup({routes: detailRoutes(task({state: 'completed_usable', completion: {event_id: E, regeneration_offered: false}}))});
  await plain.settle();
  assert.deepEqual(links(plain), {costs: `/tasks/${T}/costs`, completion: `/inbox/${E}`});
  const failed = setup({routes: detailRoutes(task({state: 'failed', status: 'failed', outcome: 'failure', failure: {phase: 'collecting', code: 'source_unavailable'},
    completion: {event_id: E, regeneration_offered: false}}))});
  await failed.settle();
  assert.deepEqual(links(failed), {costs: `/tasks/${T}/costs`, completion: `/inbox/${E}`});
  assert.equal(failed.text('[data-failure-code]'), catalogs.en['task.code.source_unavailable']);
  assert.equal(accept(failed).length, 0);
});

test('E50: a reset drops the rows, shows the reset text and rebuilds from the returned events', async () => {
  const s = setup({routes: detailRoutes(task(), [event(1, 'accepted'), event(2, 'collecting'), event(3, 'resumed')], {
    [`/tasks/${T}/events?after=3`]: read({events: [event(7, 'snapshot'), event(8, 'waiting', {code: 'provider_pending'})], cursor: 8, head: 8,
      removed_through: 6, reset: {oldest_sequence: 7}})})});
  await s.settle();
  assert.deepEqual(s.all('[data-task-event]').map(row => row.getAttribute('data-sequence')), ['1', '2', '3']);
  assert.equal(s.one('[data-timeline-reset]'), null);
  s.focus();
  await s.settle();
  assert.deepEqual(s.all('[data-task-event]').map(row => row.getAttribute('data-sequence')), ['7', '8']);
  assert.equal(s.text('[data-timeline-reset]'), catalogs.en['task.timeline.reset']);
  assert.equal(s.calls.at(-1), `/tasks/${T}/events?after=3`);
});

test('E79: one revalidation follows each cursor to the head; the next starts from the head', async () => {
  const pages = {};
  for (let after = 0; after < 230; after += 50) {
    const events = Array.from({length: Math.min(50, 230 - after)}, (_, index) => event(after + index + 1, after + index === 0 ? 'accepted' : 'collecting'));
    pages[`/tasks/${T}/events?after=${after}`] = read({events, cursor: after + events.length, head: 230, removed_through: 0, reset: null});
  }
  pages[`/tasks/${T}/events?after=230`] = read({events: [], cursor: 230, head: 230, removed_through: 0, reset: null});
  const s = setup({routes: {[`/tasks/${T}`]: read(task({head: 230})), ...pages}});
  await s.settle();
  assert.deepEqual(s.calls.filter(call => call.includes('/events')), [0, 50, 100, 150, 200].map(after => `/tasks/${T}/events?after=${after}`));
  assert.equal(s.all('[data-task-event]').length, 230);
  const first = s.all('[data-task-event]')[0];
  s.focus();
  await s.settle();
  assert.equal(s.calls.at(-1), `/tasks/${T}/events?after=230`);
  assert.equal(s.all('[data-task-event]').length, 230);
  assert.equal(s.all('[data-task-event]')[0], first, 'rows keep their elements');
});

test('E80: acceptance from the submission time with the removed or not-recorded history note', async () => {
  const removed = setup({routes: detailRoutes(task(), [], {[`/tasks/${T}/events?after=0`]: read({events: [event(251, 'collecting')], cursor: 251, head: 251,
    removed_through: 250, reset: null})})});
  await removed.settle();
  const accepted = removed.text('[data-task-accepted]');
  assert.ok(accepted.includes(SUBMITTED));
  assert.ok(accepted.includes(catalogs.en['task.timeline.acceptanceFromSubmit']));
  assert.equal(removed.text('[data-task-history-note]'), catalogs.en['task.timeline.historyRemoved']);
  const snapshot = setup({routes: detailRoutes(task(), [event(1, 'snapshot')])});
  await snapshot.settle();
  assert.ok(snapshot.text('[data-task-accepted]').includes(catalogs.en['task.timeline.acceptanceFromSubmit']));
  assert.equal(snapshot.text('[data-task-history-note]'), catalogs.en['task.timeline.historyNotRecorded']);
});

test('not found: 404, 400 and a malformed ID show only the not-found text', async () => {
  for (const code of ['not_found', 'invalid_request']) {
    const s = setup({routes: {[`/tasks/${T}`]: readError(code)}});
    await s.settle();
    assert.equal(s.text('[data-task-state-text]'), catalogs.en['task.notFound'], code);
    assert.equal(s.one('[data-task-state]'), null);
    assert.equal(s.one('[data-task-facts]'), null);
    assert.equal(s.all('[data-task-event]').length, 0);
  }
  const malformed = setup({path: '/tasks/not-a-task'});
  await malformed.settle();
  assert.equal(malformed.text('[data-task-state-text]'), catalogs.en['task.notFound']);
  assert.deepEqual(malformed.calls, []);
});

test('interpretation, discovery history, daily allowance and acquisition plan panels', async () => {
  const s = setup({routes: detailRoutes(task({
    interpretation: {status: 'prepared', catalog_count: 2, processed: 4, missing_caption: 1, zero_matches: 0, not_retained: 0, published_claims: 3},
    discovery_history: {decision: 'skip', reason: 'unchanged_fresh_published', decided_at: SUBMITTED, prior_task_id: PT, prior_publication_id: P2,
      publication_id: null, processing_complete: true, outcome: 'no_usable_update'},
    daily_allowance: {accounting_day: '2026-11-01', accounting_timezone: 'Asia/Tokyo', limit: 10, used: 3, remaining: 7, enforcement: 'enforced',
      counts: {admitted_posts: 3, limit_excluded_posts: 1}, occurrence_counts: {admitted_posts: 2}},
    plan: planOf({state: 'stopped', decision: 'stop', reason: 'profile_target_not_approved', support_count: 0, available_count: 0})}))});
  await s.settle();
  const labels = s.all('[data-i18n]').filter(node => node.getAttribute('data-i18n').startsWith('task.interpretation.'));
  assert.equal(labels.length, 8);
  assert.equal(s.one('[data-i18n="task.interpretation.prepared"]').textContent, 'Caption interpretation prepared');
  assert.equal(s.one('[data-interpretation-count="processed"]').textContent, `${catalogs.en['task.interpretation.processed']}: 4`);
  const discovery = s.one('[data-task-discovery]');
  assert.equal(discovery.querySelector('h3').textContent, 'Discovery retrieval history');
  assert.ok(discovery.textContent.includes(catalogs.en['task.discoveryReason.unchanged_fresh_published']));
  assert.ok(!discovery.textContent.includes('unchanged_fresh_published'));
  assert.equal(discovery.querySelector('[data-discovery="reason"]').getAttribute('data-value'), 'unchanged_fresh_published');
  assert.equal(discovery.querySelector('[data-discovery="skip"]').textContent, 'No new publication was created by this avoidance decision.');
  assert.equal(discovery.querySelector('[data-link="prior-task"]').getAttribute('href'), `/tasks/${PT}`);
  assert.equal(discovery.querySelector('[data-link="prior-publication"]').getAttribute('href'), `/knowledge/publications/${P2}?include_synthetic=yes`);
  const allowance = s.one('[data-task-allowance]');
  assert.equal(allowance.querySelector('h3').textContent, 'Shared daily new-post allowance');
  const texts = allowance.querySelectorAll('p').map(node => node.textContent);
  // `admitted_posts` is outside ScheduledPostAllowance.dispositions: it shows the unknown text.
  for (const line of ['Used: 3', 'Remaining: 7', 'Day: 2026-11-01', 'Limit: 10', `${catalogs.en['task.disposition.limit_excluded_posts']}: 1`,
    `${catalogs.en['task.value.unknown']}: 2`]) {
    assert.ok(texts.includes(line), line);
  }
  assert.ok(texts.some(text => text.startsWith('Fewer records can be returned')));
  const plan = s.one('[data-task-plan]');
  assert.equal(s.one('[data-task-supplementation]'), null);
  assert.equal(plan.querySelector('h3').textContent, 'Acquisition plan');
  assert.equal(plan.getAttribute('data-plan-state'), 'recorded');
  const step = plan.querySelector('[data-plan-step="2"]');
  assert.equal(step.querySelector('[data-plan-field="state"]').textContent, 'State: Stopped');
  assert.equal(step.querySelector('[data-plan-field="decision"]').textContent, 'Decision: Do not retrieve');
  assert.equal(step.querySelector('[data-plan-field="reason"]').textContent, 'Reason: The profile target is not approved.');
  assert.equal(step.querySelector('[data-plan-field="support_count"]').textContent, 'Current support: 0');
  assert.equal(step.querySelector('[data-plan-field="available_count"]').textContent, 'Available: 0');
});

test('C7: the state, decision and reason of a plan step render through the catalog in EN and KO', async () => {
  const value = {state: 'completed', decision: 'retrieve', reason: 'field_observed', support_count: 1, available_count: 1};
  for (const locale of ['en', 'ko']) {
    const s = setup({locale, routes: detailRoutes(task({plan: planOf(value)}))});
    await s.settle();
    const step = s.one('[data-plan-step="2"]');
    const node = field => step.querySelector(`[data-plan-field="${field}"]`), text = field => node(field).textContent;
    const c = catalogs[locale];
    assert.equal(text('state'), `${c['task.field.state']}: ${c['task.planStepState.completed']}`, locale);
    assert.equal(text('decision'), `${c['task.field.decision']}: ${c['task.planDecision.retrieve']}`, locale);
    assert.equal(text('reason'), `${c['task.field.reason']}: ${c['task.planReason.field_observed']}`, locale);
    for (const field of ['state', 'decision', 'reason']) {
      assert.equal(node(field).getAttribute('data-value'), value[field], `${locale} ${field}`);
      assert.ok(!text(field).includes(c['task.fact.none']), `${locale} ${field}`);
      assert.ok(!/completed|retrieve|field_observed/.test(text(field)), `${locale} ${field} shows a raw code`);
    }
  }
});

test('E47: task lineage in the shared inspector; a left-out item goes on revalidation; withheld clears', async () => {
  const lineagePath = `/tasks/${T}/lineage?synthetic=true`;
  const s = setup({path: `/tasks/${T}?synthetic=true`, routes: detailRoutes(task(), undefined, {
    [lineagePath]: [governed(lineage()), governed(lineage({support: [{observation_id: O1, derivation_id: null, run_id: R, state: 'usable'}],
      support_count: 1})), withheld({selection: {kind: 'task_lineage', task_id: T}, reason: 'restricted'})]})});
  await s.settle();
  assert.equal(s.inspector.children.length, 0);
  s.one('[data-open-lineage]').dispatchEvent(new Event('click'));
  await s.settle();
  assert.equal(new URL(s.place.href).searchParams.get('lineage'), T);
  assert.equal(s.calls.at(-1), lineagePath);
  assert.equal(s.inspector.getAttribute('data-inspector-kind'), 'task_lineage');
  const lines = () => s.inspector.querySelectorAll('p').map(node => node.textContent);
  const en = catalogs.en;
  for (const line of [`Queue acceptance: ${en['task.stage.accepted']}`, `Source collection: ${en['task.stage.completed']}`,
    `Ingestion: ${en['task.stage.completed']}`, `Publication: ${en['task.stage.published']}`, `Historical completion: ${en['task.outcome.usable_update']}`, `Original producer: worker-1 (${en['task.actorKind.automation']})`, 'Recovery count: 1',
    `Resumed by: worker-2 (${en['task.actorKind.automation']}), ${catalogs.en['task.fact.none']}`,
    `Recorded phases: ${en['task.phase.collecting']}, ${en['task.phase.resumed']}`, `${en['task.observationStatus.quarantined']}: 1`,
    `Availability: ${en['task.availability.available']}`, 'Currently permitted members: 3', 'Unavailable members: 1',
    'Support count: 2', 'Support restricted: 0']) assert.ok(lines().includes(line), line);
  assert.ok(lines().some(line => line.includes('offline-synthetic')));
  assert.ok(lines().includes(`Original authority: ${en['task.field.origin']}: ${en['task.origin.campaign']}; `
    + `${en['task.field.initiator']}: local-marketer (${en['task.actorKind.human']}); ${en['task.field.scope_version']}: 1; ${en['task.field.approval']}: ${en['task.fact.none']}`));
  assert.ok(lines().includes(`Resource limits: ${en['task.field.max_requests']}: 5`));
  assert.ok(lines().some(line => line.startsWith(`Run ${R}: ${en['task.runStatus.completed']}. Input complete: ${en['task.value.yes']}.`)));
  assert.ok(!lines().some(line => /[{}]|"/.test(line)));
  assert.equal(s.inspector.querySelector('[data-costs-link]').getAttribute('href'), `/tasks/${T}/costs`);
  // AC11 [data-task-facts]: the TR4 facts carry their `data-fact` key.
  assert.deepEqual(s.inspector.querySelector('[data-task-facts]').querySelectorAll('[data-fact]').map(node => node.getAttribute('data-fact')), ['authority', 'resource_limits']);
  for (const key of ['producer', 'resumed_by', 'recorded_phases']) assert.ok(s.inspector.querySelector(`[data-fact="${key}"]`), key);
  assert.deepEqual(s.inspector.querySelectorAll('[data-support-observation]').map(node => node.textContent), [O1, O2]);
  await s.time.tick(15_000);
  await s.settle();
  assert.deepEqual(s.inspector.querySelectorAll('[data-support-observation]').map(node => node.textContent), [O1]);
  await s.time.tick(15_000);
  await s.settle();
  assert.equal(s.inspector.querySelectorAll('[data-support-observation]').length, 0);
  assert.equal(s.inspector.getAttribute('data-view-state'), 'restricted');
  assert.ok(!s.inspector.textContent.includes('worker-1'));
  // The task timeline stays: the governed lineage is in the inspector only.
  assert.equal(s.all('[data-task-event]').length, 2);
});

test('the inspector links only a publication with current available support, with the synthetic query of the read', async () => {
  const publications = [{publication_id: P1, availability: 'available', available_members: 1, unavailable_members: 0},
    {publication_id: P2, availability: 'unavailable', available_members: 0, unavailable_members: 1}];
  for (const [synthetic, query] of [[true, '?include_synthetic=yes'], [false, '']]) {
    const path = `/tasks/${T}/lineage?synthetic=${synthetic}`;
    const s = setup({path: `/tasks/${T}?lineage=${T}${synthetic ? '&synthetic=true' : ''}`,
      routes: detailRoutes(task(), undefined, {[path]: read(lineage({publications, publication_count: 2, include_synthetic: synthetic}))})});
    await s.settle();
    const entries = s.inspector.querySelectorAll('[data-lineage-publication]');
    assert.deepEqual(entries.map(node => node.getAttribute('data-lineage-publication')), [P1, P2]);
    assert.deepEqual(s.inspector.querySelectorAll('a').filter(node => node.getAttribute('href')?.startsWith('/knowledge/'))
      .map(node => node.getAttribute('href')), [`/knowledge/publications/${P1}${query}`]);
    assert.ok(entries[1].textContent.includes(P2));
  }
});

test('task lineage without `synthetic=true` reads synthetic=false; a malformed lineage ID shows not found', async () => {
  const s = setup({path: `/tasks/${T}?lineage=${T}`, routes: detailRoutes(task(), undefined, {[`/tasks/${T}/lineage?synthetic=false`]: read(lineage())})});
  await s.settle();
  assert.ok(s.calls.includes(`/tasks/${T}/lineage?synthetic=false`));
  assert.ok(s.inspector.textContent.includes(`Queue acceptance: ${catalogs.en['task.stage.accepted']}`));
  const bad = setup({path: `/tasks/${T}?lineage=nope`, routes: detailRoutes()});
  await bad.settle();
  assert.equal(bad.inspector.querySelector('[data-state-text]').getAttribute('data-state-text'), 'not-found');
  assert.ok(!bad.calls.some(call => call.includes('/lineage')));
});

test('list screen: filters in the URL query and next_cursor paging', async () => {
  const row = (id, state) => ({task_id: id, origin: 'campaign', campaign_id: C, state, status: 'completed', outcome: 'usable_update',
    submitted_at: SUBMITTED, finished_at: SUBMITTED});
  const s = setup({path: '/tasks?status=completed', routes: {
    '/tasks?status=completed': read({tasks: [row(T, 'completed_usable')], next_cursor: 'c1'}),
    '/tasks?status=completed&cursor=c1': read({tasks: [row(PT, 'completed_partial')], next_cursor: null}),
    [`/tasks?status=completed&origin=schedule&campaign_id=${C}`]: read({tasks: [], next_cursor: null})}});
  await s.settle();
  const rows = s.all('[data-task-row]');
  assert.equal(rows.length, 1);
  assert.equal(rows[0].getAttribute('data-task-id'), T);
  assert.equal(rows[0].querySelector('a').getAttribute('href'), `/tasks/${T}`);
  assert.equal(rows[0].querySelector('[data-field="state"]').textContent, catalogs.en['task.state.completed_usable']);
  for (const [field, value] of [['status', catalogs.en['task.lifecycle.completed']], ['outcome', catalogs.en['task.outcome.usable_update']],
    ['origin', catalogs.en['task.origin.campaign']], ['submitted', SUBMITTED]]) {
    assert.equal(rows[0].querySelector(`[data-field="${field}"]`).textContent, value);
  }
  assert.equal(s.one('[data-filter="status"]').value, 'completed');
  s.one('[data-next-page]').dispatchEvent(new Event('click'));
  await s.settle();
  assert.deepEqual(s.all('[data-task-row]').map(node => node.getAttribute('data-task-id')), [PT]);
  assert.equal(s.one('[data-next-page]'), null);
  const select = s.one('[data-filter="origin"]');
  select.value = 'schedule';
  s.one('[data-filter="campaign_id"]').value = C;
  s.one('[data-apply-filters]').dispatchEvent(new Event('click'));
  await s.settle();
  assert.equal(s.place.search, `?status=completed&origin=schedule&campaign_id=${C}`);
  assert.equal(s.text('[data-list-state]'), catalogs.en['task.list.empty']);
  assert.equal(s.one('[data-filter="origin"]'), select, 'controls keep their elements');
  const invalid = setup({path: '/tasks?status=bogus'});
  await invalid.settle();
  assert.equal(invalid.text('[data-list-state]'), catalogs.en['task.list.invalidFilter']);
  assert.deepEqual(invalid.calls, []);
});

// The owner value lists of AC3 and AC11 (status.STATUSES, OUTCOMES, ORIGINS; the execution states of docs/tasks.md).
const VALUES = {status: ['queued', 'collecting', 'ingesting', 'publishing', 'waiting', 'completed', 'failed'],
  outcome: ['usable_update', 'partial_update', 'no_usable_update', 'failure'], origin: ['campaign', 'assistant', 'schedule']};
const EXECUTION = ['queued', 'running', 'recoverable', 'waiting', 'completed'];
const STAGES = ['accepted', 'not_started', 'pending', 'partial', 'failed', 'waiting', 'completed', 'published', 'no_update', 'not_reached'];
const RAW = new Set([...Object.values(VALUES).flat(), ...EXECUTION, ...STAGES, ...PHASES]);

test('T1 renders status, outcome and origin through the catalog in KO', async () => {
  const ko = catalogs.ko;
  const row = {task_id: T, origin: 'campaign', campaign_id: C, state: 'completed_usable', status: 'completed', outcome: 'usable_update',
    submitted_at: SUBMITTED, finished_at: SUBMITTED};
  const s = setup({path: '/tasks', locale: 'ko', routes: {'/tasks': read({tasks: [row], next_cursor: null})}});
  await s.settle();
  for (const [name, values] of Object.entries(VALUES)) {
    const options = s.one(`[data-filter="${name}"]`).querySelectorAll('option');
    // The option value attributes and so the query values stay the raw codes (AC3).
    assert.deepEqual(options.map(option => option.getAttribute('value')), ['', ...values]);
    // The status keys use `task.lifecycle.*`: E62 keeps the name `task.status` free for the S14 agent tool.
    const prefix = name === 'status' ? 'lifecycle' : name;
    const expected = [ko['task.filter.any'], ...values.map(value => ko[`task.${prefix}.${value}`])];
    assert.ok(expected.every(text => typeof text === 'string' && text), `KO text for every ${name} value`);
    assert.deepEqual(options.map(option => option.textContent), expected);
  }
  const shown = s.one('[data-task-row]');
  for (const [field, key] of [['status', 'task.lifecycle.completed'], ['outcome', 'task.outcome.usable_update'], ['origin', 'task.origin.campaign']]) {
    assert.equal(typeof ko[key], 'string');
    assert.equal(shown.querySelector(`[data-field="${field}"]`).textContent, ko[key]);
  }
  const texts = s.document.elements().map(node => node.textContent);
  assert.ok(texts.length > 0);
  for (const text of texts) assert.ok(!RAW.has(text), `raw code shown: ${text}`);
});

test('C12: the T1 facts and the inspector stages render through the catalog in KO', async () => {
  const ko = catalogs.ko;
  const data = task({status: 'publishing', outcome: 'partial_update', origin: 'schedule', execution: {state: 'running', owner: null},
    progress: {phase: 'interpretation_prepared'}});
  const lineagePath = `/tasks/${T}/lineage?synthetic=true`;
  const s = setup({path: `/tasks/${T}?lineage=${T}&synthetic=true`, locale: 'ko', routes: detailRoutes(data, undefined, {[lineagePath]: governed(lineage({
    stages: {queue: 'accepted', source: 'completed', ingestion: 'partial', publication: 'no_update', completion: 'partial_update'}}))})});
  await s.settle();
  const expected = {status: 'task.lifecycle.publishing', outcome: 'task.outcome.partial_update', origin: 'task.origin.schedule',
    execution: 'task.execution.running', progress: 'task.phase.interpretation_prepared'};
  for (const [fact, key] of Object.entries(expected)) {
    assert.equal(typeof ko[key], 'string', key);
    assert.equal(s.text(`[data-fact="${fact}"]`), `${ko[`task.fact.${fact}`]}: ${ko[key]}`);
  }
  const stages = {queue: 'task.stage.accepted', source: 'task.stage.completed', ingestion: 'task.stage.partial', publication: 'task.stage.no_update',
    completion: 'task.outcome.partial_update'};
  for (const [stage, key] of Object.entries(stages)) {
    assert.equal(typeof ko[key], 'string', key);
    const line = s.inspector.querySelector(`[data-stage="${stage}"]`).textContent;
    assert.equal(line, ko[`task.lineage.${stage}`].replace('{value}', ko[key]));
  }
});

test('C12 class: the waiting fact, discovery outcome, recorded phases, run wait and authority origin render through the catalog in KO', async () => {
  // R3-C1 (validator instruction): the input and the expected values are those of the correction instruction.
  const ko = catalogs.ko;
  const data = task({status: 'waiting', waiting: {code: 'provider_pending', resumable: true, retry_not_before: null},
    discovery_history: {decision: 'skip', reason: 'unchanged_fresh_published', decided_at: SUBMITTED, processing_complete: true,
      outcome: 'no_usable_update', prior_task_id: null, prior_publication_id: null, publication_id: null}});
  const base = lineage();
  const attempt = {...base.attempts[0], phases: ['collecting', 'waiting', 'unknown'],
    run: {...base.attempts[0].run, waiting: {code: 'provider_pending', resumable: true}}};
  const lineagePath = `/tasks/${T}/lineage?synthetic=true`;
  const s = setup({path: `/tasks/${T}?lineage=${T}&synthetic=true`, locale: 'ko', routes: detailRoutes(data, undefined,
    {[lineagePath]: governed(lineage({authority: {...base.authority, origin: 'campaign'}, attempts: [attempt]}))})});
  await s.settle();
  const keys = ['task.code.provider_pending', 'task.outcome.no_usable_update', 'task.phase.collecting', 'task.phase.waiting', 'task.phase.unknown',
    'task.origin.campaign', 'task.lineage.phases'];
  for (const key of keys) assert.equal(typeof ko[key], 'string', key);
  const texts = {waiting: s.text('[data-fact="waiting"]'), outcome: s.text('[data-discovery="outcome"]'),
    phases: s.inspector.querySelector('[data-phases]')?.textContent, runWaiting: s.inspector.querySelector('[data-run-waiting]')?.textContent,
    authority: s.inspector.querySelector('[data-fact="authority"]')?.textContent};
  assert.ok(texts.waiting.includes(ko['task.code.provider_pending']), texts.waiting);
  assert.ok(texts.outcome.includes(ko['task.outcome.no_usable_update']), texts.outcome);
  assert.equal(texts.phases, ko['task.lineage.phases'].replace('{value}',
    [ko['task.phase.collecting'], ko['task.phase.waiting'], ko['task.phase.unknown']].join(', ')));
  assert.ok(texts.runWaiting.includes(ko['task.code.provider_pending']), texts.runWaiting);
  assert.ok(texts.authority.includes(ko['task.origin.campaign']), texts.authority);
  for (const [name, text] of Object.entries(texts)) {
    for (const raw of ['provider_pending', 'no_usable_update', 'collecting', '"origin":"campaign"']) assert.ok(!text.includes(raw), `${name}: ${text}`);
  }
});

/** The code leaves of a TASK_DISPLAY kind: `{path, codes, form}`; a list item is index 0, `form` says how the leaf holds its code. */
function codeLeaves(kind, path = []) {
  const codes = maps => [...new Set(maps.flatMap(map => Object.keys(map)))];
  switch (kind.kind) {
    case 'code': return [{path, codes: codes(kind.maps), maps: kind.maps, form: 'value'}];
    case 'actor': return [{path, codes: codes(kind.code.maps), maps: kind.code.maps, form: 'actor'}];
    case 'counts': return [{path, codes: codes([kind.map]), maps: [kind.map], form: 'counts'}];
    case 'record': return Object.entries(kind.fields).flatMap(([key, field]) => codeLeaves(field, [...path, key]));
    case 'list': return codeLeaves(kind.item, [...path, 0]);
    default: return [];
  }
}
/** A copy of `base` with the code `value` at the leaf: as the value, as an actor kind or as a count name. */
function withLeaf(base, leaf, value) {
  const copy = structuredClone(base), path = leaf.path;
  let node = copy;
  for (let index = 0; index < path.length - 1; index++) {
    const key = path[index];
    if (node[key] === null || typeof node[key] !== 'object') node[key] = typeof path[index + 1] === 'number' ? [] : {};
    node = node[key];
  }
  const last = path.at(-1);
  node[last] = leaf.form === 'actor' ? {actor_id: 'walk-actor', kind: value} : leaf.form === 'counts' ? {[value]: 7} : value;
  return copy;
}
const WALK_ROW = {task_id: T, origin: 'campaign', campaign_id: C, state: 'completed_usable', status: 'completed', outcome: 'usable_update',
  submitted_at: SUBMITTED, finished_at: SUBMITTED};
/** Mount the screen of one TASK_DISPLAY root with its stub value. */
function walkScreen(root, value, locale) {
  const lineagePath = `/tasks/${T}/lineage?synthetic=true`;
  if (root === 'list') return setup({path: '/tasks', locale, routes: {'/tasks': read({tasks: [value], next_cursor: null})}});
  if (root === 'task') return setup({locale, routes: detailRoutes(value)});
  if (root === 'event') return setup({locale, routes: detailRoutes(task(), [event(1, 'accepted'), value])});
  return setup({path: `/tasks/${T}?lineage=${T}&synthetic=true`, locale, routes: detailRoutes(task(), undefined, {[lineagePath]: governed(value)})});
}
/** The words of every text of `document`; the catalog text `shown` is left out, because a catalog text can hold the code as a word. */
const tokens = (document, shown = null) => new Set(document.elements()
  .flatMap(node => (shown ? node.ownText.replaceAll(shown, ' ') : node.ownText).split(/[^A-Za-z0-9_-]+/)).filter(Boolean));

test('every coded leaf of T1 and the inspector renders through the catalog in EN and KO (TASK_DISPLAY walk)', async t => {
  const bases = {list: WALK_ROW, task: task(), event: event(2, 'collecting'), lineage: lineage()};
  assert.deepEqual(Object.keys(TASK_DISPLAY).sort(), Object.keys(bases).sort());
  let leaves = 0, renders = 0;
  for (const [root, kind] of Object.entries(TASK_DISPLAY)) {
    const found = codeLeaves(kind);
    assert.ok(found.length > 0, root);
    for (const locale of ['en', 'ko']) {
      const baseline = walkScreen(root, bases[root], locale);
      await baseline.settle();
      const known = tokens(baseline.document);
      for (const leaf of found) {
        assert.ok(leaf.codes.length > 0, leaf.path.join('.'));
        for (const value of [...leaf.codes, 'zz_unknown_code']) {
          const s = walkScreen(root, withLeaf(bases[root], leaf, value), locale);
          await s.settle();
          renders++;
          const where = `${root}.${leaf.path.join('.')}=${value} (${locale})`;
          const map = leaf.maps.find(item => Object.hasOwn(item, value)) ?? leaf.maps.find(item => Object.hasOwn(item, 'unknown'));
          const expected = map ? map[Object.hasOwn(map, value) ? value : 'unknown'](s.translator) : s.translator.t('task.value.unknown');
          assert.ok(typeof expected === 'string' && expected, where);
          // The element that shows the leaf holds its code in `data-value` and shows the catalog text.
          const shown = s.document.elements().filter(node => (node.getAttribute('data-value') ?? '').split(' ').includes(value));
          assert.ok(shown.some(node => node.textContent.includes(expected)), `${where}: ${shown.map(node => node.textContent).join(' | ')}`);
          // No text of the screen shows the code itself.
          const added = [...tokens(s.document, expected)].filter(token => !known.has(token));
          assert.ok(!added.includes(value), `${where}: raw code shown`);
        }
        leaves++;
      }
    }
  }
  assert.ok(leaves > 0 && renders > 0);
  t.diagnostic(`TASK_DISPLAY walk: ${leaves / 2} code leaves, ${renders} renders in EN and KO`);
});

/** Every code of every map of TASK_DISPLAY, and the coded wire values of the NOT_SHOWN keys `events[].status` and `events[].outcome`. */
const CODE_UNION = new Set([...Object.values(TASK_DISPLAY).flatMap(kind => codeLeaves(kind).flatMap(leaf => leaf.codes)),
  ...Object.keys(TASK_STATUS_TEXT), ...Object.keys(TASK_OUTCOME_TEXT)]);
/** Codes that are also ordinary words of a catalog text (case-sensitive). Each reason names catalog texts that hold the word. */
const CODE_WORDS = new Map([
  ['resumed', 'EN task.phase.resumed "Work resumed"'],
  ['pending', 'EN task.interpretation.pending "Interpretation pending"'],
  ['prepared', 'EN task.interpretation.prepared "Caption interpretation prepared"'],
  ['partial', 'EN task.state.completed_partial "Completed with a partial update"'],
  ['ingestion', 'EN task.route.synthetic "... usable only after ingestion and publication ..."'],
  ['publication', 'EN task.route.synthetic "... usable only after ingestion and publication ..."'],
  ['collection', 'EN task.phase.collecting "Source collection started"'],
  ['unknown', 'EN task.route.live "... times may be unknown ..." and task.timeline.timeUnknown'],
  ['available', 'EN task.code.* "... is not available."'],
  ['failed', 'EN task.code.provider_snapshot_failed "The provider snapshot failed."'],
  ['failure', 'EN task.code.unclassified_failure "The failure has no known classification."'],
  ['interpretation', 'EN task.interpretation.title "Caption interpretation coverage"'],
  ['published', 'EN task.discoveryReason.prior_support_not_published "Prior support is not published"'],
  ['retrieve', 'EN task.discoveryDecision.skip "Do not retrieve"'],
  ['returned', 'EN task.allowance.note "Fewer records can be returned ..."'],
  ['snapshot', 'EN task.code.provider_snapshot_failed "The provider snapshot failed."'],
  ['recorded', 'EN task.state.published "... is not recorded yet"'],
  ['caption', 'EN task.interpretation.missingCaption "Missing caption/catalog pairs"'],
  ['registered', 'EN task.interpretation.noCatalogs "No registered catalogs"'],
]);
const words = text => text.split(/[^A-Za-z0-9_-]+/).filter(Boolean);
/** The code tokens of the own text of each element of `document` (attributes are not checked, no text is left out). */
const codeTokens = document => document.elements().flatMap(node => words(node.ownText).filter(token => CODE_UNION.has(token) && !CODE_WORDS.has(token))
  .map(token => `${token} in <${node.tagName}> "${node.ownText}"`));

test('R4-C9: no code token shows anywhere in T1 or the inspector, and no catalog text equals its code', async () => {
  assert.ok(CODE_UNION.size > 0 && CODE_UNION.has('collecting') && CODE_UNION.has('usable_update'));
  // Each exemption is still a word of some catalog text.
  const catalogWords = new Set(['en', 'ko'].flatMap(locale => Object.values(catalogs[locale]).flatMap(words)));
  assert.deepEqual([...CODE_WORDS.keys()].filter(word => !catalogWords.has(word) || !CODE_UNION.has(word)), []);
  const maps = [...new Set(Object.values(TASK_DISPLAY).flatMap(kind => codeLeaves(kind).flatMap(leaf => leaf.maps)))];
  assert.ok(maps.length > 0);
  const named = [];
  for (const locale of ['en', 'ko']) {
    const translator = createI18n(undefined, locale);
    for (const map of maps) {
      for (const [value, text] of Object.entries(map)) {
        const shown = text(translator);
        if (shown === value || (words(shown).includes(value) && !CODE_WORDS.has(value))) named.push(`${locale}: ${value} -> ${shown}`);
      }
    }
  }
  assert.deepEqual(named, []);
  const bases = {list: WALK_ROW, task: task(), event: event(2, 'collecting'), lineage: lineage()};
  let screens = 0;
  for (const [root, kind] of Object.entries(TASK_DISPLAY)) {
    const found = codeLeaves(kind);
    assert.ok(found.length > 0, root);
    for (const locale of ['en', 'ko']) {
      const baseline = walkScreen(root, bases[root], locale);
      await baseline.settle();
      assert.deepEqual(codeTokens(baseline.document), [], `${root} baseline (${locale})`);
      screens++;
      for (const leaf of found) {
        for (const value of [...leaf.codes, 'zz_unknown_code']) {
          const s = walkScreen(root, withLeaf(bases[root], leaf, value), locale);
          await s.settle();
          assert.deepEqual(codeTokens(s.document), [], `${root}.${leaf.path.join('.')}=${value} (${locale})`);
          screens++;
        }
      }
    }
  }
  assert.ok(screens > 0);
});

test('locale switch EN/KO/EN keeps element identity and relabels every task text', async () => {
  const s = setup({routes: detailRoutes(task({interpretation: {status: 'pending', catalog_count: 1, processed: 0, missing_caption: 0, zero_matches: 0,
    not_retained: 0, published_claims: 0}}))});
  await s.settle();
  const before = s.document.elements();
  const calls = s.calls.length;
  for (const locale of ['ko', 'en', 'ko']) {
    s.translator.set(locale);
    applyLocale(s.document, s.translator);
    assert.deepEqual(s.document.elements(), before);
    assert.equal(s.text('[data-task-state]'), catalogs[locale]['task.state.recoverable']);
    assert.equal(s.text('[data-fact="execution"]'), `${catalogs[locale]['task.fact.execution']}: ${catalogs[locale]['task.execution.recoverable']}`);
    assert.equal(s.text('[data-i18n="task.interpretation.pending"]'), catalogs[locale]['task.interpretation.pending']);
    assert.equal(s.all('[data-task-event]')[0].querySelector('[data-phase]').textContent, catalogs[locale]['task.phase.accepted']);
    assert.equal(s.root.getAttribute('lang'), locale);
  }
  assert.equal(s.calls.length, calls, 'a locale change starts no read');
});

test('close disposes the task view and the popstate listener', async () => {
  const s = setup({routes: detailRoutes()});
  await s.settle();
  s.tasks.close();
  s.workspace.close();
  const calls = s.calls.length;
  s.focus();
  await s.time.tick(60_000);
  await s.settle();
  assert.equal(s.calls.length, calls);
});

test('T1 and the inspector use no browser storage and no markup API', async () => {
  for (const name of ['tasks.mjs', 'workspace.mjs', 'entry.mjs']) {
    const source = await readFile(new URL(`../../src/smi_review/static/client/${name}`, import.meta.url), 'utf8');
    assert.ok(!/\b(?:localStorage|sessionStorage|indexedDB)\s*[.[(]|innerHTML|insertAdjacentHTML|outerHTML/.test(source), name);
  }
});
