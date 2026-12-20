/** S16 discovery screen D1 (AC3, AC8-AC12): the real client module over a stub server that serves the real-body stubs of
 * `discovery-values.mjs`, with the fake clock of `fixtures.mjs`, the real freshness controller and the shared inspector. */
import assert from 'node:assert/strict';
import test from 'node:test';

import {createApi} from '../../src/smi_review/static/client/api.mjs';
import {catalogs} from '../../src/smi_review/static/client/catalogs.mjs';
import {mountDiscovery, staleBoundMs} from '../../src/smi_review/static/client/discovery.mjs';
import {createFreshness} from '../../src/smi_review/static/client/freshness.mjs';
import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import * as scheduleForm from '../../src/smi_review/static/client/schedule-form.mjs';
import {NEXT_ACTION, RETRY} from '../../src/smi_review/static/client/registry.mjs';
import {mountWorkspace} from '../../src/smi_review/static/client/workspace.mjs';
import {capabilities, health, receipt, schedule, OCCURRENCE_TASK_ID} from './discovery-values.mjs';
import {createDocument, inventory, location} from './dom.mjs';
import {BASE, clock, deferred} from './fixtures.mjs';

const ORIGIN = 'http://127.0.0.1:1';
const CORRELATION = '12345678-1234-1234-1234-123456789abc';
const OPERATOR = ['configure_schedule', 'change_activation', 'tick_schedule'];
const EN = catalogs.en, KO = catalogs.ko;
const base = {api_version: 1, correlation_id: CORRELATION, checked_at: new Date(BASE).toISOString()};
const readEnvelope = (data, allowed = []) => ({...base, kind: 'read', data, allowed_actions: allowed, content_state: 'source_free', frontier: null,
  display_valid_until: null});
const errorEnvelope = (code, {phase = 'read', retry = RETRY.SAME_READ, reason = null, requestId, ...extra} = {}) => ({...base, kind: 'error', data: {},
  allowed_actions: [], content_state: 'source_free', frontier: null, display_valid_until: null, ...(requestId ? {request_id: requestId} : {}),
  error: {code, phase, retry_kind: retry, next_action: NEXT_ACTION[retry], reason, ...extra}});
const governed = data => ({...base, kind: 'read', data, allowed_actions: [], content_state: 'governed', frontier: {lineage: 'opaque-z'},
  display_valid_until: new Date(BASE + 30_000).toISOString()});
const withheld = data => ({...base, kind: 'read', data, allowed_actions: [], content_state: 'withheld', frontier: null, display_valid_until: null});
/** Command answers of the stub server. */
const ok = (body, data) => [200, {...base, kind: 'command', request_id: body.request_id, data, receipt: data, allowed_actions: [],
  content_state: 'source_free', frontier: null, display_valid_until: null}];
const refuse = (body, status, code, retry, reason, extra = {}) => [status, errorEnvelope(code, {phase: 'command', retry, reason,
  requestId: body.request_id, ...extra})];
const LOST = Symbol('lost');

/** Mount D1 and the shared inspector over a stub server. `server` fields may change during a test:
 * `schedule` (DR1 data), `allowed` (DR1 allowed actions), `health` (DR3 data, 'fail' or a deferred), `caps` (capability data or
 * 'unconfigured'), `versions` (DR2 data by version), `lineage` (TR4 envelopes), `command(path, body)` ([status, envelope] or LOST),
 * `hold` (path -> deferred: the next read of that path waits for it). */
function setup({server: changes = {}, locale = 'en', attributes = {}, path = '/schedules'} = {}) {
  const document = createDocument(['data-discovery', 'data-workspace-detail', 'data-evidence-inspector', 'data-inspector-empty']);
  const mountNode = document.querySelector('[data-discovery]');
  for (const [name, value] of Object.entries({'data-runtime-interval-seconds': '60', 'data-revalidation-interval-seconds': '15', ...attributes})) {
    mountNode.setAttribute(name, value);
  }
  const time = clock(), events = new EventTarget(), place = location(`${ORIGIN}${path}`);
  const translator = createI18n(undefined, locale);
  const server = {schedule: schedule(), allowed: [...OPERATOR], health: health(), caps: capabilities(), versions: {}, lineage: [],
    command: (_, body) => ok(body, receipt()), hold: {}, ...changes};
  const calls = [], commands = [];
  let inFlight = 0;
  const respond = (status, value) => new Response(JSON.stringify(value), {status, headers: {'content-type': 'application/json'}});
  const fetch = async (url, init = {}) => {
    const target = new URL(url);
    const route = target.pathname.slice('/api/v1'.length) + target.search;
    calls.push(`${init.method ?? 'GET'} ${route}`);
    // A held request does not count as in flight until it is released, so `settle` does not wait for it.
    const held = server.hold[route];
    if (held) { delete server.hold[route]; await held.promise; }
    inFlight++;
    try {
      if (init.method === 'POST') {
        const body = JSON.parse(init.body);
        commands.push({path: route, body});
        const answer = server.command(route, body);
        if (answer === LOST) throw new TypeError('network');
        return respond(...answer);
      }
      if (route === '/schedules') return respond(200, readEnvelope(server.schedule, server.allowed));
      if (route === '/runtime/health') {
        if (server.health === 'fail') return respond(503, errorEnvelope('unavailable'));
        if (server.health === 'network') throw new TypeError('network');
        return respond(200, readEnvelope(server.health));
      }
      if (route === '/source-capabilities') {
        if (server.caps === 'unconfigured') return respond(503, errorEnvelope('configuration_required', {retry: RETRY.CONFIGURATION_REQUIRED}));
        return respond(200, readEnvelope(server.caps));
      }
      const version = route.match(/^\/schedules\/configurations\/(\d+)$/);
      if (version) return server.versions[version[1]] ? respond(200, readEnvelope(server.versions[version[1]]))
        : respond(404, errorEnvelope('not_found', {reason: 'schedule_configuration_not_found'}));
      if (route.startsWith(`/tasks/${OCCURRENCE_TASK_ID}/lineage`)) {
        const next = server.lineage.length > 1 ? server.lineage.shift() : server.lineage[0];
        return respond(200, next);
      }
      return respond(404, errorEnvelope('not_found'));
    } finally { inFlight--; }
  };
  const api = createApi({origin: ORIGIN, fetch});
  const freshness = createFreshness({clock: time, timers: time, events});
  const screens = [];
  const history = {get state() { return place.history.state; },
    pushState(...values) { place.history.pushState(...values); for (const screen of screens) screen.route(); },
    replaceState(...values) { place.history.replaceState(...values); }};
  const options = {document, api, translator, freshness, location: place, history, events, clock: time};
  const workspace = mountWorkspace(options), discovery = mountDiscovery(options);
  screens.push(workspace, discovery);
  const root = mountNode, inspector = document.querySelector('[data-evidence-inspector]');
  // The DOM stub matches one simple selector; a space chains them (descendant) and a comma joins the matches in order.
  const all = selector => selector.split(',').flatMap(part => part.trim().split(/\s+/)
    .reduce((nodes, simple) => nodes.flatMap(node => node.querySelectorAll(simple)), [root]));
  const one = selector => all(selector)[0] ?? null;
  const settle = async () => {
    for (let quiet = 0; quiet < 6;) {
      await new Promise(resolve => setImmediate(resolve));
      quiet = inFlight === 0 ? quiet + 1 : 0;
    }
  };
  const click = selector => { const node = one(selector); assert.ok(node, selector); node.dispatchEvent(new Event('click')); };
  const type = (selector, value) => { const node = one(selector); assert.ok(node, selector); node.value = value; node.dispatchEvent(new Event('input')); };
  const confirm = () => { const box = one('[data-field="confirm"]'); box.checked = true; box.dispatchEvent(new Event('change')); };
  const text = selector => one(selector)?.textContent ?? null;
  const revalidate = async () => { await time.tick(15_000); await settle(); };
  return {document, root, inspector, server, calls, commands, time, events, place, translator, discovery, one, all, settle, click, type, confirm,
    text, revalidate};
}

/** Every element text of the screen. */
const texts = s => [s.root, ...s.root.descendants()].map(node => node.ownText).filter(Boolean);
const word = code => new RegExp(`(^|[^A-Za-z0-9_-])${code.replace(/[.*+?^${}()|[\]\\-]/g, '\\$&')}($|[^A-Za-z0-9_-])`);
const CATALOG_TEXTS = new Set(Object.values(EN));
const value = (s, path) => s.one(`[data-discovery-value="${path}"]`)?.textContent ?? null;

test('E72, P24-P26, P29: an unconfigured schedule shows the defaults, no allowance, no occurrence and no tick', async () => {
  const s = setup({server: {schedule: schedule({version: 0}), allowed: ['configure_schedule']}});
  await s.settle();
  assert.equal(s.text('[data-discovery-mode]'), EN['discovery.mode.none']);
  const note = s.text('[data-discovery-default-note]');
  assert.equal(note, EN['discovery.allowance.defaultNote'].replace('{allowance}', '50').replace('{limit}', '10'));
  assert.ok(s.one('[data-discovery-allowance-empty]'));
  assert.ok(s.one('[data-discovery-occurrences-empty]'));
  assert.ok(s.one('[data-discovery-tick-unconfigured]'));
  assert.equal(s.one('[data-action="tick"]'), null);
  assert.ok(s.one('[data-action="save"]'));
  assert.deepEqual(['timezone', 'daily_at', 'lookback_days', 'daily_allowance'].map(field => s.one(`[data-field="${field}"]`).value),
    ['UTC', '09:00', '7', '50']);
  assert.equal(s.one('[data-discovery-route-facet] [data-discovery-value="facet"]').textContent, EN['discovery.activationFacet.activated']);
  assert.ok(s.one('[data-discovery-switch="0"]').textContent.includes(EN['discovery.value.yes']));
  assert.equal(s.text('[data-discovery-field="mode"] [data-discovery-value="mode"]'), EN['discovery.mode.none']);
  // Second case: the schedule component is disabled; the switch shows the read.
  const off = health();
  off.instances[0].components.schedule.enabled = false;
  s.server.health = off;
  await s.revalidate();
  assert.ok(s.one('[data-discovery-switch="0"]').textContent.includes(EN['discovery.value.no']));
});

test('AC10, E81: without the operator role the screen says so and enables no form control or action', async () => {
  const s = setup({server: {schedule: schedule({schedule_operator: false}), allowed: []}});
  await s.settle();
  assert.equal(s.text('[data-discovery-operator-required]'), EN['discovery.operatorRequired']);
  for (const node of s.all('input, select, textarea')) {
    if (node.getAttribute('data-field') !== 'confirm') assert.ok(node.hasAttribute('disabled'), node.getAttribute('data-field') ?? node.tagName);
  }
  for (const action of ['save', 'activate', 'deactivate', 'tick', 'addKeyword', 'removeKeyword']) {
    const node = s.one(`[data-action="${action}"]`);
    assert.ok(node === null || node.hasAttribute('disabled'), action);
  }
});

test('AC10, E57, E73, E113: an occurrence links its task and opens the lineage inspector; revocation clears only the inspector', async () => {
  const keyword = schedule();
  keyword.current.document.keywords[0].query = '<script>x</script>';
  const lineage = {task_id: OCCURRENCE_TASK_ID, authority: {origin: 'schedule', initiator: {actor_id: 'runtime', kind: 'automation'}, scope_version: 1},
    limits: {max_requests: 10}, stages: {queue: 'accepted', source: 'completed', ingestion: 'completed', publication: 'published',
      completion: 'usable_update'}, attempts: [], attempt_count: 0, attempts_truncated: false,
    publications: [], publication_count: 0, publications_truncated: false,
    support: [{observation_id: '<img src=x onerror=alert(1)>', derivation_id: null, run_id: null, state: 'usable'}], support_count: 1,
    support_truncated: false, support_restricted: 0, costs_href: `/tasks/${OCCURRENCE_TASK_ID}/costs`, include_synthetic: false};
  const s = setup({server: {schedule: keyword,
    lineage: [governed(lineage), withheld({selection: {kind: 'task_lineage', task_id: OCCURRENCE_TASK_ID}, reason: 'restricted'})]}});
  await s.settle();
  assert.equal(s.one('[data-occurrence-task]').getAttribute('href'), `/tasks/${OCCURRENCE_TASK_ID}`);
  assert.equal(s.one('[data-occurrence-task]').textContent, EN['discovery.occurrence.openTask']);
  assert.equal(s.one('[data-keyword-part="query"]').value, '<script>x</script>');
  s.click('[data-occurrence-lineage]');
  await s.settle();
  assert.equal(new URL(s.place.href).searchParams.get('lineage'), OCCURRENCE_TASK_ID);
  assert.equal(new URL(s.place.href).pathname, '/schedules');
  assert.equal(s.inspector.getAttribute('data-inspector-kind'), 'task_lineage');
  assert.ok(s.inspector.textContent.includes('<img src=x onerror=alert(1)>'));
  const {tags} = inventory(s.document);
  assert.ok(!tags.has('IMG') && !tags.has('SCRIPT'));
  const lineageReads = () => s.calls.filter(call => call.includes('/lineage')).length;
  const before = lineageReads();
  await s.revalidate();
  assert.equal(lineageReads(), before + 1);
  assert.ok(!s.inspector.textContent.includes('<img'));
  assert.equal(s.inspector.getAttribute('data-view-state'), 'restricted');
  // The D1 panels stay.
  assert.ok(s.one('[data-occurrence]'));
  assert.equal(value(s, 'version'), '1');
});

test('E109: times show in the accounting zone with its name; a zone that Intl refuses shows UTC with the note', async () => {
  const s = setup();
  await s.settle();
  assert.equal(value(s, 'allowance.day_start'), '2026-10-04 00:00:00 (Asia/Seoul)');
  assert.equal(value(s, 'occurrence.recorded_at'), '2026-10-04 10:00:00 (Asia/Seoul)');
  assert.equal(value(s, 'configuration.recorded_at'), '2026-10-04 11:00:00 (Asia/Seoul)');
  assert.equal(value(s, 'instance.heartbeat_at'), '2026-10-28 19:00:00 (Asia/Seoul)');
  assert.equal(s.one('[data-discovery-zone-note]'), null);
  const factory = setup({server: {schedule: schedule({accounting_timezone: 'Factory'})}});
  await factory.settle();
  assert.equal(value(factory, 'allowance.day_start'), '2026-10-03 15:00:00 (UTC)');
  assert.equal(factory.text('[data-discovery-zone-note]'), EN['discovery.time.zoneUnsupported']);
});

test('E39: unknown codes show the fallback text and no code token in any element text', async () => {
  const data = schedule();
  data.occurrences[0].status = 'future_status';
  data.live_authority = {state: 'future', reason: null};
  const state = health();
  state.instances[0].state = 'paused';
  state.instances[0].components.tasks.state = [];
  const caps = capabilities();
  caps.routes[1].readiness.permission = 'future';
  const s = setup({server: {schedule: data, health: state, caps,
    command: (_, body) => ok(body, receipt({status: 'acknowledged', created_occurrence_ids: [], missed_days_not_replayed: 0,
      no_occurrence_reason: 'future_reason'}))}});
  await s.settle();
  s.click('[data-action="tick"]');
  await s.settle();
  // A fixed catalog text may hold a code as an ordinary word ("future" in `discovery.form.emptyPauses`); every other text may not.
  const all = texts(s).filter(item => !CATALOG_TEXTS.has(item));
  for (const code of ['future_status', 'future', 'paused', 'future_reason']) assert.ok(!all.some(item => word(code).test(item)), code);
  assert.equal(value(s, 'occurrence.status'), EN['discovery.value.unknown']);
  assert.equal(value(s, 'live_authority'), EN['discovery.value.unknown']);
  assert.equal(s.one('[data-capability-route="brightdata-tiktok-keyword"] [data-discovery-value="readiness.permission"]').textContent,
    EN['discovery.value.unknown']);
  assert.equal(value(s, 'instance.state'), EN['discovery.value.unknown']);
  assert.equal(s.text('[data-discovery-no-occurrence]'), EN['discovery.value.unknown']);
  assert.ok(s.one('[data-runtime-component="tasks"]').textContent.includes(EN['discovery.value.unreadable']));
  // A refused command with a reason outside D1_REASONS shows the generic text.
  s.server.command = (_, body) => refuse(body, 409, 'conflict', RETRY.NEW_HUMAN_REQUEST, 'schedule_future_code');
  s.click('[data-action="tick"]');
  await s.settle();
  assert.equal(s.text('[data-discovery-result="refused"]'), EN['discovery.error.generic']);
  assert.ok(!texts(s).some(item => word('schedule_future_code').test(item)));
});

test('AC3, E31, E69: each route facet is its own labelled value; a missing prerequisite code:name shows the text and the name', async () => {
  // Decision S16-gatefix 4b: only the combinations that the S11 composition reaches. An enabled route reads activation `activated`.
  const caps = capabilities();
  caps.routes[1].readiness = {installed: true, configuration: 'blocked', permission: 'denied', access: 'unknown', activation: 'activated',
    manifest_check: 'not_applicable', missing_prerequisites: ['missing_secret:SMI_X_TOKEN', 'missing_secret', 'cost_scope_missing']};
  const s = setup({server: {caps}});
  await s.settle();
  const route = s.one('[data-capability-route="brightdata-tiktok-keyword"]');
  const facets = node => Object.fromEntries(['installed', 'configuration', 'permission', 'access', 'activation']
    .map(name => [name, node.querySelectorAll(`[data-discovery-value="readiness.${name}"]`).map(value => value.textContent)]));
  assert.deepEqual(facets(route), {installed: [EN['discovery.value.yes']], configuration: [EN['discovery.configuration.blocked']],
    permission: [EN['discovery.permission.denied']], access: [EN['discovery.access.unknown']],
    activation: [EN['discovery.activationFacet.activated']]});
  assert.deepEqual(route.querySelectorAll('[data-prerequisite]').map(node => node.textContent), [
    `${EN['discovery.prerequisite.missing_secret']}: SMI_X_TOKEN`, EN['discovery.prerequisite.missing_secret'],
    EN['discovery.prerequisite.cost_scope_missing']]);
  assert.equal(s.one('[data-discovery-route-facet] [data-discovery-value="facet"]').textContent, EN['discovery.activationFacet.activated']);
  // A route that is not enabled reads configuration `disabled` and activation `not_activated`; the four facets stay separate values.
  const off = capabilities({activation: 'not_activated'});
  off.routes[1].readiness = {...off.routes[1].readiness, configuration: 'disabled'};
  const t = setup({server: {caps: off}});
  await t.settle();
  assert.deepEqual(facets(t.one('[data-capability-route="brightdata-tiktok-keyword"]')), {installed: [EN['discovery.value.yes']],
    configuration: [EN['discovery.configuration.disabled']], permission: [EN['discovery.permission.recorded']],
    access: [EN['discovery.access.unknown']], activation: [EN['discovery.activationFacet.not_activated']]});
  assert.equal(t.one('[data-discovery-route-facet] [data-discovery-value="facet"]').textContent, EN['discovery.activationFacet.not_activated']);
});

test('E101: without the pilot composition the facet slot says so; without the live route it says the route is absent', async () => {
  const s = setup({server: {schedule: schedule({live: true}), allowed: ['change_activation', 'tick_schedule'], caps: 'unconfigured'}});
  await s.settle();
  assert.equal(s.text('[data-discovery-capability-unconfigured]'), EN['discovery.capability.configurationRequired']);
  assert.equal(s.one('[data-discovery-route-facet] [data-discovery-value="facet"]').textContent, EN['discovery.activation.facetUnavailable']);
  assert.equal(s.text('[data-discovery-field="mode"] [data-discovery-value="mode"]'), EN['discovery.mode.live']);
  assert.ok(s.one('[data-discovery-switch="0"]').textContent.includes(EN['discovery.value.yes']));
  const absent = setup({server: {schedule: schedule({live: true}), caps: capabilities({keyword: false})}});
  await absent.settle();
  assert.equal(absent.one('[data-discovery-route-facet] [data-discovery-value="facet"]').textContent, EN['discovery.activation.facetRouteAbsent']);
});

test('E100, AC9: a stopped instance shows its values as last recorded with no next due; a running one is current', async () => {
  const two = health();
  const stopped = JSON.parse(JSON.stringify(two.instances[0]));
  stopped.state = 'stopped';
  stopped.instance_id = '4d77e99b-27d1-48bb-8d22-0178870f5c03';
  const running = two.instances[0];
  running.components.schedule.enabled = false;
  two.instances = [stopped, running];
  two.instance_count = 2;
  const s = setup({server: {health: two}});
  await s.settle();
  const [first, second] = s.all('[data-runtime-instance]');
  assert.equal(first.getAttribute('data-instance-current'), 'false');
  const recorded = EN['discovery.health.lastRecorded'].replace('{time}', '2026-10-28 19:00:00 (Asia/Seoul)');
  assert.ok(first.querySelectorAll('[data-discovery-last-recorded]').every(node => node.textContent === recorded));
  assert.equal(first.querySelectorAll('[data-discovery-last-recorded]').length, 6);
  assert.equal(first.querySelector('[data-discovery-value="instance.next_due"]'), null);
  assert.equal(first.querySelector('[data-discovery-value="component.next_due"]'), null);
  assert.equal(second.getAttribute('data-instance-current'), 'true');
  assert.equal(second.querySelectorAll('[data-discovery-last-recorded]').length, 0);
  assert.ok(second.querySelector('[data-discovery-value="instance.next_due"]'));
  // The activation panel: instance 1 enabled true with last recorded; instance 2 enabled false as current.
  assert.ok(s.one('[data-discovery-switch="0"]').textContent.includes(EN['discovery.value.yes']));
  assert.ok(s.one('[data-discovery-switch="0"] [data-discovery-last-recorded]'));
  assert.ok(s.one('[data-discovery-switch="1"]').textContent.includes(EN['discovery.value.no']));
  assert.equal(s.one('[data-discovery-switch="1"] [data-discovery-last-recorded]'), null);
});

test('E56, AC12: each revalidation reads each open key once and shows the new DR3 state; there is no other poll', async () => {
  const s = setup();
  await s.settle();
  const count = () => Object.fromEntries(['GET /schedules', 'GET /runtime/health', 'GET /source-capabilities']
    .map(key => [key, s.calls.filter(call => call === key).length]));
  assert.deepEqual(count(), {'GET /schedules': 1, 'GET /runtime/health': 1, 'GET /source-capabilities': 1});
  assert.equal(value(s, 'instance.state'), EN['discovery.instanceState.running']);
  s.server.health = health({state: 'stale'});
  await s.revalidate();
  assert.deepEqual(count(), {'GET /schedules': 2, 'GET /runtime/health': 2, 'GET /source-capabilities': 2});
  assert.equal(value(s, 'instance.state'), EN['discovery.instanceState.stale']);
  assert.ok(s.one('[data-discovery-last-recorded]'));
  s.server.health = health({state: 'stopped'});
  await s.revalidate();
  assert.equal(value(s, 'instance.state'), EN['discovery.instanceState.stopped']);
  assert.deepEqual(count(), {'GET /schedules': 3, 'GET /runtime/health': 3, 'GET /source-capabilities': 3});
  assert.equal(s.calls.length, 9);
});

test('E88: a failed DR3 read, or the stale bound with no answer, shows the panel as not current with every value last recorded', async () => {
  assert.equal(staleBoundMs(60, 15), 195_000);
  const s = setup();
  await s.settle();
  assert.equal(s.one('[data-discovery-health-not-current]'), null);
  assert.equal(s.one('[data-runtime-instance]').getAttribute('data-instance-current'), 'true');
  s.server.health = 'fail';
  await s.revalidate();
  const notCurrent = EN['discovery.health.notCurrent'].replace('{time}', '2026-10-28 19:00:05 (Asia/Seoul)');
  assert.equal(s.text('[data-discovery-health-not-current]'), notCurrent);
  assert.equal(s.one('[data-runtime-instance]').getAttribute('data-instance-current'), 'false');
  assert.equal(s.one('[data-discovery-value="instance.state"]').textContent, EN['discovery.instanceState.running']);
  assert.ok(s.one('[data-runtime-instance] [data-discovery-last-recorded]'));
  s.server.health = 'network';
  await s.revalidate();
  assert.equal(s.text('[data-discovery-health-not-current]'), notCurrent);
  // The bound with no failed read: a good read, then DR3 never answers while the other reads go on.
  s.server.health = health();
  await s.revalidate();
  assert.equal(s.one('[data-discovery-health-not-current]'), null);
  const never = deferred();
  for (let index = 0; index < 20; index++) {
    s.server.hold['/runtime/health'] = never;
    await s.revalidate();
  }
  assert.ok(s.text('[data-discovery-health-not-current]'));
  assert.equal(s.one('[data-runtime-instance]').getAttribute('data-instance-current'), 'false');
});

test('E55: another tab saves a new version; a clean form loads it, a dirty form keeps its edits and shows the newer version', async () => {
  const s = setup();
  await s.settle();
  const v3 = schedule({version: 3});
  v3.current.document.daily_at = '10:30';
  s.server.schedule = v3;
  await s.revalidate();
  assert.equal(value(s, 'version'), '3');
  assert.equal(s.one('[data-field="daily_at"]').value, '10:30');
  s.type('[data-field="lookback_days"]', '9');
  const v4 = schedule({version: 4});
  v4.current.document.daily_at = '11:00';
  s.server.schedule = v4;
  await s.revalidate();
  assert.equal(value(s, 'version'), '4');
  assert.equal(s.one('[data-field="lookback_days"]').value, '9');
  assert.equal(s.one('[data-field="daily_at"]').value, '10:30');
  assert.equal(s.text('[data-discovery-newer]'), EN['discovery.form.newerVersion'].replace('{version}', '4'));
});

test('E58: of two DR1 reads in flight, the newer stays shown when the older answers last', async () => {
  const s = setup();
  await s.settle();
  const held = deferred();
  s.server.hold['/schedules'] = held;
  s.server.schedule = schedule({version: 2});
  await s.time.tick(15_000);
  // The held read will answer version 2; the read after the tick receipt answers version 3 first.
  s.server.schedule = schedule({version: 3});
  s.server.command = (_, body) => ok(body, receipt({status: 'acknowledged', version: 3, created_occurrence_ids: [], missed_days_not_replayed: 0,
    no_occurrence_reason: 'already_created_today'}));
  s.click('[data-action="tick"]');
  await s.settle();
  assert.equal(value(s, 'version'), '3');
  s.server.schedule = schedule({version: 2});
  held.resolve();
  await s.settle();
  assert.equal(value(s, 'version'), '3');
  assert.equal(s.discovery.form.stored.version, 3);
});

test('E62, P08, P27, E76: a save conflict keeps the edits and offers load current and keep mine; keep mine saves at the read version', async () => {
  const s = setup();
  await s.settle();
  s.type('[data-field="daily_allowance"]', '60');
  s.server.command = (_, body) => refuse(body, 409, 'conflict', RETRY.NEW_HUMAN_REQUEST, 'schedule_configuration_conflict',
    {expected_head: 1, current_head: 4});
  s.click('[data-action="save"]');
  await s.settle();
  assert.equal(s.commands[0].body.expected_head, 1);
  assert.equal(s.text('[data-discovery-conflict="save"]'), EN['discovery.form.conflict'].replace('{version}', '4'));
  assert.equal(s.text('[data-discovery-conflict-reason]'), EN['discovery.reason.schedule_configuration_conflict']);
  assert.ok(s.one('[data-action="loadCurrent"]') && s.one('[data-action="keepMine"]'));
  assert.equal(s.one('[data-field="daily_allowance"]').value, '60');
  s.server.schedule = schedule({version: 4});
  s.server.command = (_, body) => ok(body, receipt({version: 5}));
  s.click('[data-action="keepMine"]');
  await s.settle();
  const second = s.commands[1].body;
  assert.equal(second.expected_head, 4);
  assert.equal(second.payload.daily_allowance, 60);
  assert.notEqual(second.request_id, s.commands[0].body.request_id);
  assert.equal(s.text('[data-discovery-result="saved"]'), EN['discovery.receipt.saved']);
});

test('E30, E92, E114: a request error with reason null shows the generic text and keeps the three edits', async () => {
  const s = setup();
  await s.settle();
  s.type('[data-field="daily_at"]', '07:15');
  s.type('[data-keyword-part="query"]', 'aster\u0000');
  s.type('[data-field="lookback_days"]', '12');
  s.server.command = (_, body) => refuse(body, 400, 'invalid_request', RETRY.NEW_HUMAN_REQUEST, null);
  s.click('[data-action="save"]');
  await s.settle();
  assert.equal(s.text('[data-discovery-result="refused"]'), EN['discovery.error.generic']);
  assert.deepEqual([s.one('[data-field="daily_at"]').value, s.one('[data-keyword-part="query"]').value, s.one('[data-field="lookback_days"]').value],
    ['07:15', 'aster\u0000', '12']);
  // E84: a fixed time zone refusal shows its reason text and keeps the edits.
  s.server.command = (_, body) => refuse(body, 409, 'conflict', RETRY.NEW_HUMAN_REQUEST, 'schedule_accounting_timezone_fixed');
  s.click('[data-action="save"]');
  await s.settle();
  assert.equal(s.text('[data-discovery-result="refused"]'), EN['discovery.reason.schedule_accounting_timezone_fixed']);
  assert.equal(s.one('[data-field="daily_at"]').value, '07:15');
});

test('E91, E108: a lost activation offers only the check and the exact resend; a lost tick resends the same request', async () => {
  const s = setup();
  await s.settle();
  assert.ok(s.one('[data-action="activate"]').hasAttribute('disabled'));
  s.click('[data-action="activate"]');
  await s.settle();
  assert.equal(s.commands.length, 0);
  s.confirm();
  s.server.command = () => LOST;
  s.click('[data-action="activate"]');
  await s.settle();
  assert.equal(s.commands.length, 1);
  assert.deepEqual(s.commands[0].body.payload, {mode: 'live', confirmed: true});
  assert.equal(s.commands[0].body.expected_head, 1);
  assert.ok(s.one('[data-discovery-uncertain="activate"]'));
  assert.ok(s.one('[data-action="checkSaved"]') && s.one('[data-action="resend"]'));
  for (const action of ['save', 'tick', 'activate']) assert.ok(s.one(`[data-action="${action}"]`)?.hasAttribute('disabled') ?? true, action);
  s.server.command = (_, body) => ok(body, receipt({status: 'activated', version: 2, mode: 'live'}));
  s.click('[data-action="resend"]');
  await s.settle();
  assert.equal(s.commands[1].body.request_id, s.commands[0].body.request_id);
  assert.equal(s.commands[1].path, s.commands[0].path);
  assert.deepEqual(s.commands[1].body, s.commands[0].body);
  assert.equal(s.text('[data-discovery-result="activated"]'), EN['discovery.receipt.activated']);
  // A lost tick: check fails, then the resend has the same ID.
  s.server.command = () => LOST;
  s.click('[data-action="tick"]');
  await s.settle();
  s.server.hold['/schedules'] = {promise: Promise.reject(new Error('network'))};
  s.server.hold['/schedules'].promise.catch(() => {});
  s.click('[data-action="checkSaved"]');
  await s.settle();
  assert.equal(s.text('[data-discovery-check-failed]'), EN['discovery.command.checkFailed']);
  s.server.command = (_, body) => ok(body, receipt({status: 'acknowledged', created_occurrence_ids: [], missed_days_not_replayed: 0,
    no_occurrence_reason: 'already_created_today'}));
  s.click('[data-action="resend"]');
  await s.settle();
  assert.equal(s.commands.at(-1).body.request_id, s.commands.at(-2).body.request_id);
});

test('E90: another tab activates live; the dirty form sends nothing and shows the live block; after deactivation keep mine saves', async () => {
  const s = setup({server: {schedule: schedule({version: 3})}});
  await s.settle();
  s.type('[data-field="lookback_days"]', '9');
  s.server.schedule = schedule({live: true, version: 4});
  s.server.allowed = ['change_activation', 'tick_schedule'];
  await s.revalidate();
  assert.equal(s.one('[data-action="save"]'), null);
  assert.equal(s.text('[data-discovery-live-blocks-save]'), EN['discovery.form.liveBlocksSave']);
  assert.equal(s.text('[data-discovery-newer]'), EN['discovery.form.newerVersion'].replace('{version}', '4'));
  assert.equal(s.one('[data-field="lookback_days"]').value, '9');
  assert.equal(s.commands.length, 0);
  s.server.schedule = schedule({version: 5});
  s.server.allowed = [...OPERATOR];
  await s.revalidate();
  assert.ok(s.one('[data-action="save"]'));
  s.server.command = (_, body) => (body.expected_head === 3
    ? refuse(body, 409, 'conflict', RETRY.NEW_HUMAN_REQUEST, 'schedule_configuration_conflict', {expected_head: 3, current_head: 5})
    : ok(body, receipt({version: 6})));
  s.click('[data-action="save"]');
  await s.settle();
  s.click('[data-action="keepMine"]');
  await s.settle();
  assert.deepEqual(s.commands.map(item => item.body.expected_head), [3, 5]);
  assert.equal(s.commands[1].body.payload.lookback_days, 9);
});

test('E110: the tick result shows the created count or the no-occurrence text in EN and KO', async () => {
  for (const [reason, created] of [['no_keywords', []], ['before_daily_at', []], ['already_created_today', []], [null, ['a', 'b']]]) {
    for (const locale of ['en', 'ko']) {
      const s = setup({locale, server: {command: (_, body) => ok(body, receipt({status: 'acknowledged', created_occurrence_ids: created,
        missed_days_not_replayed: 0, no_occurrence_reason: reason}))}});
      await s.settle();
      s.click('[data-action="tick"]');
      await s.settle();
      const catalog = locale === 'en' ? EN : KO;
      if (reason) assert.equal(s.text('[data-discovery-no-occurrence]'), catalog[`discovery.noOccurrence.${reason}`]);
      else {
        assert.equal(s.one('[data-discovery-no-occurrence]'), null);
        assert.equal(s.text('[data-discovery-tick-created]'), catalog['discovery.tick.created'].replace('{count}', '2'));
      }
      assert.equal(s.text('[data-discovery-result="acknowledged"]'), catalog['discovery.receipt.acknowledged']);
    }
  }
});

test('E111: an out-of-date live authority shows the reason and the recovery, and offers only deactivation', async () => {
  const s = setup({server: {schedule: schedule({live: true, live_authority: {state: 'out_of_date', reason: 'live_schedule_route_configuration_changed'}}),
    allowed: ['change_activation', 'tick_schedule']}});
  await s.settle();
  assert.equal(s.text('[data-discovery-out-of-date]'), EN['discovery.activation.outOfDate']);
  assert.equal(s.text('[data-discovery-out-of-date-reason]'), EN['discovery.occurrenceReason.live_schedule_route_configuration_changed']);
  assert.ok(s.root.textContent.includes(EN['discovery.activation.outOfDateRecovery']));
  assert.ok(s.one('[data-action="deactivate"]'));
  assert.equal(s.one('[data-action="activate"]'), null);
  assert.equal(s.one('[data-action="save"]'), null);
});

test('E78, E107: beforeunload prevents leaving only while the form differs from the stored document', async () => {
  const s = setup();
  await s.settle();
  const leave = () => { const event = new Event('beforeunload', {cancelable: true}); s.events.dispatchEvent(event); return event.defaultPrevented; };
  assert.equal(leave(), false);
  s.type('[data-field="lookback_days"]', '8');
  assert.equal(leave(), true);
  s.type('[data-field="lookback_days"]', '7');
  assert.equal(leave(), false);
  s.server.schedule = schedule({version: 2});
  await s.revalidate();
  assert.equal(s.one('[data-discovery-newer]'), null);
  assert.equal(s.discovery.form.base_version, 2);
});

test('E89: pageshow, navigation, popstate and withhold keep the edits, the unknown command and the conflict; no command is sent', async () => {
  const s = setup();
  await s.settle();
  s.type('[data-field="daily_at"]', '08:00');
  s.server.command = () => LOST;
  s.click('[data-action="tick"]');
  await s.settle();
  const sent = s.commands.length;
  for (const name of ['pageshow', 'smi:navigation', 'popstate']) s.events.dispatchEvent(new Event(name));
  s.click('[data-occurrence-lineage]');
  await s.settle();
  s.place.history.back(s.events);
  await s.settle();
  assert.equal(s.commands.length, sent);
  assert.equal(s.discovery.form.uncertain.kind, 'tick');
  assert.equal(s.one('[data-field="daily_at"]').value, '08:00');
  assert.ok(s.one('[data-discovery-uncertain="tick"]'));
});

test('E96: an integer field keeps the typed text, shows the integer text and blocks the save', async () => {
  const s = setup();
  await s.settle();
  for (const typed of ['1e1', '0x10', ' 5', '50.0', '+5', '٥', '9007199254740993', '', '07']) {
    s.type('[data-field="lookback_days"]', typed);
    assert.equal(s.one('[data-field="lookback_days"]').value, typed);
    assert.equal(s.text('[data-discovery-integer-error="lookback_days"]'), EN['discovery.form.integerRequired'], typed);
    s.click('[data-action="save"]');
    await s.settle();
    assert.equal(s.commands.length, 0, typed);
    assert.equal(s.text('[data-discovery-notice="discovery.form.fieldErrors"]'), EN['discovery.form.fieldErrors']);
  }
  s.type('[data-field="lookback_days"]', '9');
  assert.equal(s.one('[data-discovery-integer-error="lookback_days"]'), null);
});

test('E97: stored values round-trip; a subject with a line break shows its note; only the edited query changes', async () => {
  const data = schedule();
  data.current.document.keywords = [{key: 'k1', query: ' aster ', subject_ids: ['a\nb', ' a']},
    ...Array.from({length: 9}, (_, index) => ({key: `k${index + 2}`, query: `q${index}`, subject_ids: [`s${index}`]}))];
  const s = setup({server: {schedule: data}});
  await s.settle();
  assert.equal(s.discovery.form.stored.document.keywords.length, 10);
  assert.equal(s.one('[data-action="addKeyword"]'), null);
  assert.equal(s.text('[data-discovery-line-break="0"]'), EN['discovery.form.subjectLineBreak']);
  const leave = () => { const event = new Event('beforeunload', {cancelable: true}); s.events.dispatchEvent(event); return event.defaultPrevented; };
  assert.equal(leave(), false);
  s.type('[data-keyword-row="0"] [data-keyword-part="query"]', 'aster');
  s.click('[data-action="save"]');
  await s.settle();
  const sent = s.commands[0].body.payload;
  const expected = JSON.parse(JSON.stringify(data.current.document));
  expected.keywords[0].query = 'aster';
  assert.deepEqual(sent, {timezone: expected.timezone, daily_at: expected.daily_at, lookback_days: expected.lookback_days,
    daily_allowance: expected.daily_allowance, keywords: expected.keywords});
});

test('P23, AC10: the history lists the newest versions with the count; a version opens its DR2 detail', async () => {
  const data = schedule({live: true, configuration_count: 21, configurations_truncated: true});
  const s = setup({server: {schedule: data, allowed: ['change_activation', 'tick_schedule'],
    versions: {3: {version: 3, document: data.current.document, digest: 'd', operator_id: 'task-marketer', recorded_at: '2026-10-04T02:00:00+00:00',
      route_authority: data.current.route_authority, mode: 'live'}}}});
  await s.settle();
  assert.equal(s.text('[data-discovery-history-truncated]'),
    EN['discovery.history.truncated'].replace('{shown}', '1').replace('{count}', '21'));
  s.click('[data-configuration-version="3"]');
  await s.settle();
  assert.ok(s.calls.includes('GET /schedules/configurations/3'));
  assert.equal(value(s, 'detail.mode'), EN['discovery.mode.live']);
  assert.ok(value(s, 'detail.route_authority').includes(EN['task.scopeRoute.brightdata-tiktok-keyword']));
  assert.ok(value(s, 'detail.document').includes('sunscreen review'));
});

test('R8: a locale switch relabels every text without a read and keeps the form', async () => {
  const s = setup();
  await s.settle();
  s.type('[data-field="daily_at"]', '06:00');
  const reads = s.calls.length;
  s.translator.set('ko');
  await s.settle();
  assert.equal(s.calls.length, reads);
  assert.equal(s.root.getAttribute('lang'), 'ko');
  assert.equal(s.one('[data-discovery-panel="header"] h2').textContent, KO['discovery.title']);
  assert.equal(value(s, 'occurrence.status'), KO['discovery.occurrenceStatus.submitted']);
  assert.equal(s.one('[data-field="daily_at"]').value, '06:00');
  assert.equal(s.discovery.form.locale, 'ko');
  assert.ok(!texts(s).some(item => item === EN['discovery.title']));
});

test('AC8: the selection basis shows the policy and the unknown trend; a null basis shows its empty text', async () => {
  const s = setup();
  await s.settle();
  assert.equal(value(s, 'basis.trend'), EN['discovery.trend.unknown_no_supported_baseline']);
  assert.ok(value(s, 'basis.selection_policy').includes(EN['discovery.selection.bounded-recency-engagement-v1']));
  const empty = setup({server: {schedule: schedule({route_basis: null})}});
  await empty.settle();
  assert.equal(empty.text('[data-discovery-basis-empty]'), EN['discovery.basis.unconfigured']);
});

test('P10, P11: the allowance panel shows used, remaining, each disposition count and the fewer-records note', async () => {
  const s = setup();
  await s.settle();
  const allowance = schedule().allowance;
  const field = name => s.text(`[data-discovery-field="allowance.${name}"]`);
  assert.equal(field('used'), `${EN['discovery.field.used']}: ${allowance.used}`);
  assert.equal(field('remaining'), `${EN['discovery.field.remaining']}: ${allowance.remaining}`);
  assert.ok(field('counts').includes(`${EN['discovery.disposition.limit_excluded_posts']}: ${allowance.counts.limit_excluded_posts}`));
  for (const key of ['discovery.allowance.fewerRecords', 'discovery.allowance.independent']) {
    assert.ok(texts(s).includes(EN[key]), key);
  }
});

// S16-R4-C4: a control shows only in the states that R1-R9 allow; the screen takes each control from `offers` of the form state.

const UNREADABLE = {state: 'unreadable', code: 'schedule_value_unreadable'};
const recoveryShown = s => ['loadCurrent', 'keepMine', 'reload'].filter(action => s.one(`[data-action="${action}"]`) !== null);

for (const kind of ['activate', 'deactivate', 'tick']) {
  test(`E108b: after a save conflict, a lost command offers only the check and the resend (${kind})`, async () => {
    const s = setup();
    await s.settle();
    s.type('[data-field="daily_allowance"]', '55');
    s.server.command = (_, body) => refuse(body, 409, 'conflict', RETRY.NEW_HUMAN_REQUEST, 'schedule_configuration_conflict',
      {expected_head: 1, current_head: 2});
    s.click('[data-action="save"]');
    await s.settle();
    assert.deepEqual(recoveryShown(s), ['loadCurrent', 'keepMine']);
    const stale = s.one('[data-action="loadCurrent"]');
    if (kind === 'deactivate') {
      // Another tab activated: the normal DR1 revalidation shows the live mode.
      s.server.schedule = schedule({live: true});
      s.server.allowed = ['change_activation', 'tick_schedule'];
      await s.revalidate();
    }
    if (kind !== 'tick') s.confirm();
    s.server.command = () => LOST;
    s.click(`[data-action="${kind}"]`);
    await s.settle();
    assert.ok(s.one(`[data-discovery-uncertain="${kind}"]`));
    assert.ok(s.one('[data-action="checkSaved"]') && s.one('[data-action="resend"]'));
    assert.deepEqual(recoveryShown(s), []);
    assert.ok(s.one('[data-discovery-conflict="save"]'), 'the conflict text stays');
    // A load current that reaches the screen (a control rendered before the result became unknown) starts no DR1 read.
    const reads = s.calls.filter(call => call === 'GET /schedules').length;
    stale.dispatchEvent(new Event('click'));
    await s.settle();
    assert.equal(s.calls.filter(call => call === 'GET /schedules').length, reads);
    assert.equal(s.discovery.form.conflict?.kind, 'save');
    s.click('[data-action="checkSaved"]');
    await s.settle();
    assert.equal(s.discovery.form.uncertain, null);
    assert.deepEqual(recoveryShown(s), ['loadCurrent', 'keepMine']);
    assert.equal(s.one('[data-field="daily_allowance"]').value, '55');
  });
}

const SCREEN_CONTROLS = ['checkSaved', 'resend', 'save', 'activate', 'deactivate', 'tick', 'loadCurrent', 'keepMine', 'reload', 'addKeyword', 'removeKeyword'];
const conflictOn = async s => {
  s.type('[data-field="daily_allowance"]', '55');
  s.server.command = (_, body) => refuse(body, 409, 'conflict', RETRY.NEW_HUMAN_REQUEST, 'schedule_configuration_conflict',
    {expected_head: 1, current_head: 2});
  s.click('[data-action="save"]');
  await s.settle();
};
const SCREEN_ROWS = [
  ['version 0', {schedule: schedule({version: 0}), allowed: ['configure_schedule']}, async () => {}],
  ['no operator', {schedule: schedule({schedule_operator: false}), allowed: []}, async () => {}],
  ['unreadable mode', {schedule: {...schedule(), mode: UNREADABLE}, allowed: ['change_activation']}, async () => {}],
  ['live mode', {schedule: schedule({live: true}), allowed: ['change_activation', 'tick_schedule']}, async () => {}],
  ['an unreadable keyword list', {schedule: (data => ({...data, current: {...data.current, document: {...data.current.document, keywords: UNREADABLE}}}))(schedule())},
    async () => {}],
  ['a save in flight', {}, async s => { s.server.hold['/schedules/configuration'] = deferred(); s.click('[data-action="save"]'); await s.settle(); }],
  ['a lost save', {}, async s => { s.server.command = () => LOST; s.click('[data-action="save"]'); await s.settle(); }],
  ['a save conflict', {}, conflictOn],
  ['a save conflict with its read open', {}, async s => {
    await conflictOn(s);
    s.server.hold['/schedules'] = deferred();
    s.click('[data-action="loadCurrent"]');
    await s.settle();
  }],
  ['a save conflict and a tick in flight', {}, async s => {
    await conflictOn(s);
    s.server.hold['/schedules/tick'] = deferred();
    s.click('[data-action="tick"]');
    await s.settle();
  }],
  ['a save conflict and a lost tick', {}, async s => { await conflictOn(s); s.server.command = () => LOST; s.click('[data-action="tick"]'); await s.settle(); }],
  ['an activation conflict', {}, async s => {
    s.server.command = (_, body) => refuse(body, 409, 'conflict', RETRY.NEW_HUMAN_REQUEST, 'schedule_configuration_conflict', {current_head: 2});
    s.confirm();
    s.click('[data-action="activate"]');
    await s.settle();
  }],
];

for (const [name, server, act] of SCREEN_ROWS) {
  test(`S16-R4-C4: in the state "${name}", each control is enabled only when the form offers it, and each offer shows`, async () => {
    const s = setup({server});
    await s.settle();
    await act(s);
    if (s.one('[data-field="confirm"]')) s.confirm();
    const offer = scheduleForm.offers(s.discovery.form);
    const operator = s.server.schedule.schedule_operator !== false;
    const mode = s.server.schedule.mode;
    const enabled = action => { const node = s.one(`[data-action="${action}"]`); return node !== null && !node.hasAttribute('disabled'); };
    for (const action of SCREEN_CONTROLS) {
      if (enabled(action)) assert.ok(offer[action], `${name}: ${action} is enabled but not offered`);
    }
    const shown = {...offer, activate: offer.activate && mode === 'offline', deactivate: offer.deactivate && mode !== 'offline' && mode !== null};
    for (const action of SCREEN_CONTROLS) {
      if (shown[action] && operator) assert.ok(enabled(action), `${name}: ${action} is offered but not enabled`);
    }
  });
}

test('S16-Q10 lost checks: an offline or unconfigured schedule says live activation is disabled; the allowance panel shows the atomic enforcement', async () => {
  // Base tests/test_schedules.py and tests/test_schedule_allowance.py checked these texts on the retired page.
  for (const [data, allowed] of [[schedule(), OPERATOR], [schedule({version: 0}), ['configure_schedule']]]) {
    const s = setup({server: {schedule: data, allowed}});
    await s.settle();
    const shown = texts(s);
    assert.ok(shown.includes(EN['discovery.activation.offlineNote']), `version ${data.version}`);
    assert.ok(!shown.includes(EN['discovery.activation.liveNote']), `version ${data.version}`);
    assert.ok(shown.includes(EN['discovery.allowance.atomicNote']), `version ${data.version}`);
  }
  const s = setup();
  await s.settle();
  assert.equal(value(s, 'allowance.enforcement'), EN['discovery.enforcement.atomic_unique_new_posts']);
});
