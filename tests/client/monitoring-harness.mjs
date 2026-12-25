/** The M1 screen over a stub server (S20). The bodies are the recorded real responses of `monitoring-values.mjs`; a test replaces a
 * route or changes a copy of a body. The clock is fake, the freshness controller, the API client and the shared inspector are real. */
import assert from 'node:assert/strict';

import {createApi} from '../../src/smi_review/static/client/api.mjs';
import {createFreshness} from '../../src/smi_review/static/client/freshness.mjs';
import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import {mountMonitoring} from '../../src/smi_review/static/client/monitoring.mjs';
import {mountWorkspace} from '../../src/smi_review/static/client/workspace.mjs';
import {health} from './discovery-values.mjs';
import {location} from './dom.mjs';
import {deferred} from './fixtures.mjs';
import {clockAt, createGraphDocument, event} from './graph-dom.mjs';
import {HISTORY} from './monitoring-history-values.mjs';
import {RECORDED} from './monitoring-values.mjs';

export const ORIGIN = 'http://127.0.0.1:1';
export const START = Date.parse('2026-10-28T13:01:00Z');
export const LOST = Symbol('lost');
export const copy = value => structuredClone(value);
/** A deep copy of one recorded envelope with `change(data, envelope)` applied. */
export function recorded(name, change = () => {}) {
  assert.ok(Object.hasOwn(RECORDED, name), name);
  const value = copy(RECORDED[name]);
  change(value.data, value);
  return value;
}
export const IDS = Object.freeze({
  window: RECORDED.window.data.window_id, offline: RECORDED.windowOffline.data.window_id, periodic: RECORDED.windowPeriodic.data.window_id,
  volume: RECORDED.volume.data.assessment_id, alone: RECORDED.volumeAlone.data.assessment_id,
  controversy: RECORDED.controversy.data.assessment_id, capture: RECORDED.capture.data.observation_id,
});
const STATUS = {not_found: 404, conflict: 409, invalid_request: 400, unavailable: 503, configuration_required: 503};
export const readOf = (data, allowed = []) => ({...copy(RECORDED.topics), data, allowed_actions: allowed});
export const failure = (code = 'unavailable', retry = 'same-read', next = 'retry-read', reason = null) => ({...copy(RECORDED.notFound),
  error: {code, phase: 'read', retry_kind: retry, next_action: next, reason}});

/** The recorded answers by route; the values may change during a test. A value is an envelope or a function that gives one. */
function routes() {
  return {
    '/monitoring/topics': recorded('topics'), '/monitoring/snapshots': recorded('snapshots'), '/monitoring/topics/cushion': recorded('topic'),
    '/monitoring/topics/cushion/history?metric=posts&limit=12': copy(HISTORY.page),
    '/monitoring/topics/cushion/windows': recorded('windows'), '/monitoring/topics/cushion/captures': recorded('captures'),
    '/monitoring/assessments?method=volume&topic=cushion': recorded('historyVolume'), '/monitoring/assessments?method=volume': recorded('historyVolume'),
    '/monitoring/assessments?method=controversy&topic=cushion': recorded('historyControversy'), '/monitoring/assessments?method=controversy': recorded('historyControversy'),
    [`/monitoring/windows/${IDS.window}`]: recorded('window'), [`/monitoring/windows/${IDS.offline}`]: recorded('windowOffline'),
    [`/monitoring/windows/${IDS.periodic}`]: recorded('windowPeriodic'), [`/monitoring/captures/${IDS.capture}`]: recorded('capture'),
    [`/monitoring/assessments/volume/${IDS.volume}`]: recorded('volume'), [`/monitoring/assessments/volume/${IDS.alone}`]: recorded('volumeAlone'),
    [`/monitoring/assessments/controversy/${IDS.controversy}`]: recorded('controversy'),
    '/runtime/health': readOf(health()), '/source-capabilities/x-recent-search': recorded('capability'),
  };
}

/** Mount the workspace inspector and M1 at `path`. `command(path, body)` gives the answer envelope of a POST, or LOST. `reads` replaces the
 * recorded monitoring answers (the parity tests have their own). */
export function setup({path = '/monitoring/topics/cushion', locale = 'en', server: changes = {}, reads = null, command = () => recorded('configured')} = {}) {
  const document = createGraphDocument(['data-monitoring', 'data-workspace-detail', 'data-evidence-inspector', 'data-inspector-empty']);
  const root = document.querySelector('[data-monitoring]'), inspector = document.querySelector('[data-evidence-inspector]');
  root.setAttribute('data-runtime-interval-seconds', '60');
  root.setAttribute('data-revalidation-interval-seconds', '15');
  document.addEventListener = () => {};
  document.removeEventListener = () => {};
  document.visibilityState = 'visible';
  const time = clockAt(START), events = new EventTarget(), place = location(`${ORIGIN}${path}`), translator = createI18n(undefined, locale);
  const base = routes(), kept = Object.entries(base).filter(([route]) => !route.startsWith('/monitoring/'));
  const server = {routes: {...(reads === null ? base : {...Object.fromEntries(kept), ...reads}), ...changes}, command, hold: {}};
  const calls = [], commands = [];
  let inFlight = 0, sequence = 0;
  const stamp = value => {
    const now = time.wall(), governed = value.display_valid_until !== null;
    return {...value, checked_at: new Date(now).toISOString(), display_valid_until: governed ? new Date(now + 30_000).toISOString() : null};
  };
  const respond = value => new Response(JSON.stringify(stamp(value)),
    {status: value.kind === 'error' ? STATUS[value.error.code] : 200, headers: {'content-type': 'application/json'}});
  const fetch = async (url, init = {}) => {
    const target = new URL(url), route = target.pathname.slice('/api/v1'.length) + target.search;
    calls.push(`${init.method ?? 'GET'} ${route}`);
    const body = init.method === 'POST' ? JSON.parse(init.body) : null;
    if (body !== null) commands.push({path: route, body});
    const answer = body !== null ? server.command(route, body) : null;
    const read = server.routes[route];
    const value = body !== null ? answer : typeof read === 'function' ? read() : read ?? failure('not_found');
    const held = server.hold[route];
    if (held) { delete server.hold[route]; await held.promise; }
    inFlight++;
    try {
      if (value === LOST) throw new TypeError('network');
      return respond(body !== null ? {...value, request_id: body.request_id} : value);
    } finally { inFlight--; }
  };
  const api = createApi({origin: ORIGIN, fetch}), freshness = createFreshness({clock: time, timers: time, events}), screens = [];
  const history = {get state() { return place.history.state; },
    pushState(...values) { place.history.pushState(...values); for (const screen of screens) screen.route(); },
    replaceState(...values) { place.history.replaceState(...values); }};
  const newId = () => `00000000-0000-4000-8000-${String(++sequence).padStart(12, '0')}`;
  const options = {document, api, translator, freshness, location: place, history, events, clock: time};
  const workspace = mountWorkspace(options), screen = mountMonitoring({...options, inspector: workspace, newId});
  screens.push(workspace, screen);
  const within = (start, selector) => selector.split(' ').reduce((nodes, simple) => nodes.flatMap(node => node.querySelectorAll(simple)), [start]);
  const shown = node => { for (let at = node; at; at = at.parentNode) if (at.hasAttribute?.('hidden')) return false; return true; };
  const all = selector => within(root, selector).filter(shown), one = selector => all(selector)[0] ?? null;
  const settle = async () => {
    for (let quiet = 0; quiet < 6;) { await new Promise(resolve => setImmediate(resolve)); quiet = inFlight === 0 ? quiet + 1 : 0; }
  };
  const press = node => { assert.ok(node, 'the control is not in the page'); assert.equal(node.disabled, false); node.focus(); node.dispatchEvent(event('click', {button: 0})); };
  const click = async selector => { press(one(selector)); await settle(); };
  const type = (selector, value) => { const node = one(selector); assert.ok(node, selector); node.value = value;
    node.dispatchEvent(new Event(node.tagName === 'SELECT' ? 'change' : 'input')); };
  const panel = name => one(`[data-monitoring-panel="${name}"]`);
  const text = selector => one(selector)?.textContent ?? null;
  const key = (name, fields = {}) => events.dispatchEvent(event('keydown', {key: name, ...fields}));
  return {document, root, inspector, server, calls, commands, time, events, place, translator, screen, workspace, freshness, all, one, within, shown, settle, press, click,
    type, panel, text, key,
    live: () => root.querySelector('[data-monitoring-live]'),
    async revalidate() { await time.tick(15_000); await settle(); },
    async back() { place.history.back(events); for (const item of [workspace]) item.route?.(); await settle(); },
    hold(route) { server.hold[route] = deferred(); return server.hold[route]; },
    visible: () => [...root.descendants()].filter(node => shown(node) && node.ownText !== '').map(node => node.ownText).join('\n')};
}
