/** The S18 graph screen harness: the real api transport over a fake fetch, the real freshness controller with a fake clock, the
 * real shared inspector of `workspace.mjs` and the element contract of `graph-dom.mjs`. `graph.test.mjs` and `graph-parity.mjs` use
 * it. PR pages come from the model world of `graph-state-check.mjs` (the wire shape of real PR output) or from a page that the test
 * gives. */
import {createApi} from '../../src/smi_review/static/client/api.mjs';
import {catalogs} from '../../src/smi_review/static/client/catalogs.mjs';
import {createFreshness} from '../../src/smi_review/static/client/freshness.mjs';
import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import {NEXT_ACTION, RETRY} from '../../src/smi_review/static/client/registry.mjs';
import {mountWorkspace} from '../../src/smi_review/static/client/workspace.mjs';
import {mountGraph} from '../../src/smi_review/static/client/graph.mjs';
import {SEARCH, serve} from './graph-state-check.mjs';
import {clockAt, createGraphDocument, event} from './graph-dom.mjs';
import {location} from './dom.mjs';

export const ORIGIN = 'http://127.0.0.1:8765';
export const START = Date.parse('2026-10-01T00:00:05Z');
export const OTHER = '99999999-2222-4333-8444-555555555555';
export const CID = '12345678-1234-4234-8234-123456789abc';
export const en = createI18n(undefined, 'en');
export const T = key => catalogs.en[key];
export const hex = n => n.toString(16).padStart(64, '0');

export const sourceFree = (data, kind = 'read') => ({api_version: 1, kind, correlation_id: CID, data, allowed_actions: [],
  checked_at: '2026-10-01T00:00:00+00:00', content_state: 'source_free', frontier: null, display_valid_until: null});
export const errorEnvelope = (code, retry, reason = null, phase = 'read') => ({...sourceFree({}, 'error'),
  error: {code, phase, retry_kind: retry, next_action: NEXT_ACTION[retry === RETRY.SAME_READ ? 'RETRY_READ' : 'INSPECT'] ?? 'inspect', reason}});
export const HEADER = (changes = {}) => ({search_id: SEARCH, workspace_id: 'local', status: 'ok', created_at: '2026-10-01T00:00:00+00:00',
  producer: {actor_id: 'local-marketer', kind: 'human'}, method_version: 'graph-search-v1', traversal_method_version: 'graph-traversal-v1',
  selection_method_version: 'query-v1', query_result_id: '22222222-3333-4444-8555-666666666666', include_synthetic: false,
  scope: {text: 'aster', platforms: [], namespaces: [], kinds: [], captured_from: null, captured_to: null, member_limit: 100, entity_limit: 50,
    neighbor_limit: 20}, ...changes});

/** Mount the workspace inspector and the graph screen at `path`. `server.page(read)` answers a PR read (default: the model world),
 * `graph: false` mounts only the workspace, as the shell of another screen. `server.header` is the GR1 data, `server.command(body)` answers GC1 as [status, envelope]; `hold[route]` delays one response and `holdPage(read)` one PR read. */
export function setup({path = `/knowledge/graph?search=${SEARCH}`, server: changes = {}, locale = 'en', motion = false, graph = true} = {}) {
  const document = createGraphDocument();
  const time = clockAt(START), events = new EventTarget(), place = location(`${ORIGIN}${path}`);
  const translator = createI18n(undefined, locale);
  const world = {withdrawn: false};
  const server = {world, header: HEADER(), page: read => serve(world, read), hold: {}, headerStatus: 200,
    command: body => [200, {...sourceFree({status: 'saved', search_id: SEARCH}, 'command'), request_id: body.request_id}], ...changes};
  const calls = [], commands = [], reads = [];
  let uuidCount = 0;
  const respond = (status, value) => new Response(JSON.stringify(value), {status, headers: {'content-type': 'application/json'}});
  const fetch = async (url, init = {}) => {
    const target = new URL(url);
    const route = target.pathname.slice('/api/v1'.length);
    calls.push(`${init.method ?? 'GET'} ${route}${target.search}`);
    const held = server.hold[route + target.search] ?? server.hold[route];
    if (held) { delete server.hold[route + target.search]; delete server.hold[route]; const value = await held.promise; if (value === 'lost') throw new TypeError('network'); }
    if (init.method === 'POST') {
      const body = JSON.parse(init.body);
      commands.push(body);
      const answer = server.command(body);
      if (answer === 'lost') throw new TypeError('network');
      return respond(...answer);
    }
    const page = route.match(/^\/graph\/searches\/([^/]+)\/pages$/);
    if (page) {
      const params = new URLSearchParams(target.search);
      const query = {};
      for (const key of new Set(params.keys())) query[key] = ['root', 'cursor', 'generation', 'synthetic', 'direction', 'max_hops', 'node_limit',
        'relationship_limit', 'work_limit'].includes(key) ? params.get(key) : params.getAll(key);
      const read = {search: page[1], query};
      reads.push(read);
      // `holdPage(read)`: a promise that delays this one PR read (`'lost'` loses it), or null.
      const waiting = server.holdPage?.(read);
      if (waiting && await waiting === 'lost') throw new TypeError('network');
      const answer = server.page(read);
      if (answer === 'lost') throw new TypeError('network');
      // `{raw}`: the exact body text, for transport bounds that JSON.stringify cannot make (a number of 5,000 digits).
      if (typeof answer.raw === 'string') return new Response(answer.raw, {status: 200, headers: {'content-type': 'application/json'}});
      return respond(answer.kind === 'error' ? 503 : 200, {api_version: 1, correlation_id: CID, allowed_actions: [], ...answer});
    }
    if (/^\/graph\/searches\/[^/]+$/.test(route)) {
      if (server.headerStatus !== 200) return respond(server.headerStatus, server.headerError);
      return respond(200, sourceFree(server.header));
    }
    return respond(404, errorEnvelope('not_found', RETRY.NEW_HUMAN_REQUEST));
  };
  const api = createApi({origin: ORIGIN, fetch, csrf: () => 'csrf-token',
    uuid: () => `aaaaaaaa-bbbb-4ccc-8ddd-${String(++uuidCount).padStart(12, '0')}`});
  const freshness = createFreshness({clock: time, timers: time, events});
  // As `entry.mjs`: the graph shell mounts the workspace with no URL selection (C4); `graph: false` mounts a shell of another screen.
  const workspace = mountWorkspace({document, api, translator, freshness, location: place, history: place.history, events, urlSelection: !graph});
  const frames = [];
  const screen = !graph ? null : mountGraph({document, api, translator, freshness, history: place.history, location: place, events, inspector: workspace,
    motion: () => motion, frame: callback => { frames.push(callback); return frames.length; }, now: () => time.mono()});
  const q = selector => document.querySelector(selector);
  const all = selector => document.querySelectorAll(selector);
  return {document, time, events, place, translator, world, server, calls, commands, reads, screen, workspace, frames, q, all,
    settle: () => time.flush(),
    canvas: () => q('[data-graph-canvas]'),
    nodes: () => all('[data-graph-node]').map(node => node.getAttribute('data-graph-node')),
    edges: () => all('[data-graph-edge]').map(node => node.getAttribute('data-graph-edge')),
    rows: () => all('[data-graph-row]').map(node => node.getAttribute('data-graph-row')),
    node: id => all('[data-graph-node]').find(node => node.getAttribute('data-graph-node') === id),
    row: id => all('[data-graph-row]').find(node => node.getAttribute('data-graph-row') === id),
    control: (root, name) => root.querySelectorAll('[data-graph-control]').find(node => node.getAttribute('data-graph-control') === name),
    camera: name => all('[data-graph-camera-control]').find(node => node.getAttribute('data-graph-camera-control') === name),
    inspector: () => q('[data-evidence-inspector]'),
    live: () => q('[data-graph-live]').textContent,
    click: node => node.dispatchEvent(event('click')),
    key: (node, key, fields = {}) => node.dispatchEvent(event('keydown', {key, ...fields})),
    pageReads: () => calls.filter(call => call.includes('/pages')),
  };
}

export const field = (s, root, name) => s.q(root).querySelectorAll('input').find(node => node.getAttribute('name') === name)
  ?? s.q(root).querySelectorAll('select').find(node => node.getAttribute('name') === name);
export const submit = (s, root) => s.q(root).dispatchEvent(event('submit'));

