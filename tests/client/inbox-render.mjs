/** Mount the real inbox screen N1 over a stub server (S29 AC16, AC17, AC19, AC20 parity; `s29_support.render`).
 *
 * `setupInbox({view, id, locale, routes})` mounts `mountInbox` and the real workspace (for the inspector) on the element tree of
 * `graph-dom.mjs`. `routes` maps `"<path after /api/v1>"` (a GET) or `"POST <path>"` to an envelope, to a function that gives one, or to
 * a list that answers in turn (the last one repeats); null is a network failure. The API client, the freshness controller, the
 * translator, the reducer and the workspace are real; the clock is the stub of `graph-dom.mjs`.
 *
 * As a script it reads `{view, id, locale, routes, actions}` on stdin. An action is `{click: "<control>", target}`, `{locale}` or
 * `{tick: <ms>}`. It writes `text` (the own text of each element of the screen, in order), `links` (`[href, text]`), `controls`,
 * `values`, `attributes`, `title`, `inspector` (`text`, `links`, `kind`) and `reads`. */
import {createApi} from '../../src/smi_review/static/client/api.mjs';
import {createFreshness} from '../../src/smi_review/static/client/freshness.mjs';
import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import {mountInbox} from '../../src/smi_review/static/client/inbox.mjs';
import {mountWorkspace} from '../../src/smi_review/static/client/workspace.mjs';
import {clockAt, createGraphDocument, event} from './graph-dom.mjs';

const STATUS = Object.freeze({invalid_request: 400, not_found: 404, csrf_required: 403, unavailable: 503, conflict: 409, configuration_required: 503,
  payload_too_large: 413});

/** Each catalog key that a screen of this process asked for; `inbox-screen.test.mjs` compares it with the keys of the module. */
export const askedKeys = new Set();

export function setupInbox({view = 'list', id = null, locale = 'en', routes = {}, start = Date.parse('2026-12-28T06:00:00Z'), intervalMs = 15_000, held = () => 0,
  mount = mountInbox}) {
  const document = createGraphDocument(['data-inbox', 'data-evidence-inspector', 'data-inspector-empty']);
  const root = document.querySelector('[data-inbox]'), aside = document.querySelector('[data-evidence-inspector]');
  root.setAttribute('data-inbox-view', view);
  if (id !== null) root.setAttribute('data-event-id', id);
  const time = clockAt(start), events = new EventTarget(), catalog = createI18n(undefined, locale);
  const translator = Object.create(catalog, {t: {value: (key, ...rest) => { askedKeys.add(key); return catalog.t(key, ...rest); }}});
  const reads = [], commands = [], served = new Map();
  let inFlight = 0, sequence = 0;
  const answer = key => {
    const value = routes[key];
    if (!Array.isArray(value)) return value;
    const index = served.get(key) ?? 0;
    served.set(key, index + 1);
    return value[Math.min(index, value.length - 1)];
  };
  const fetch = async (url, init = {}) => {
    const target = new URL(url), route = target.pathname.slice('/api/v1'.length) + target.search, post = init.method === 'POST';
    const body = post ? JSON.parse(init.body) : null;
    if (post) commands.push([route, init.body]); else reads.push(route);
    inFlight++;
    try {
      const found = answer(post ? `POST ${route}` : route), value = typeof found === 'function' ? await found(body) : found;
      if (value === undefined || value === null) throw new TypeError('network');
      // A governed envelope keeps the length of its recorded lease, from the time of the fake clock.
      const lease = value.content_state === 'governed' ? {checked_at: new Date(time.wall()).toISOString(),
        display_valid_until: new Date(time.wall() + Date.parse(value.display_valid_until) - Date.parse(value.checked_at)).toISOString()} : {};
      return new Response(JSON.stringify({...value, ...lease, ...(post && 'request_id' in value ? {request_id: body.request_id} : {})}),
        {status: value.kind === 'error' ? STATUS[value.error.code] ?? 500 : 200, headers: {'content-type': 'application/json'}});
    } finally { inFlight--; }
  };
  const controller = createFreshness({clock: time, timers: time, events, intervalMs}), keys = [];
  const freshness = Object.freeze({...controller, open: options => { keys.push(options.key); return controller.open(options); }});
  const api = createApi({origin: 'http://127.0.0.1:1', fetch});
  const location = {pathname: view === 'list' ? '/inbox' : `/inbox/${id}`, search: '', href: 'http://127.0.0.1:1/inbox'};  // as `entry.mjs` gives it
  const history = {state: null, pushState() {}, replaceState() {}};
  const workspace = mountWorkspace({document, api, translator, freshness, location, history, events});
  workspace.route();
  const screen = mount({document, api, translator, freshness, inspector: workspace, newId: () => `00000000-0000-4000-8000-${String(++sequence).padStart(12, '0')}`});
  const settle = async () => {
    for (let quiet = 0, turns = 0; quiet < 6 && turns < 300; turns++) { await new Promise(resolve => setImmediate(resolve)); quiet = inFlight === held() ? quiet + 1 : 0; }
  };
  /** The first control with this name (and target) on the screen, else in the inspector. */
  const control = (name, target = null) => [...root.querySelectorAll('[data-inbox-control]'), ...aside.querySelectorAll('[data-inbox-control]')]
    .find(node => node.getAttribute('data-inbox-control') === name && (target === null || node.getAttribute('data-inbox-target') === target)) ?? null;
  async function click(name, target = null) {
    const node = control(name, target);
    if (node === null) throw new Error(`no control ${name}`);
    node.dispatchEvent(event('click', {button: 0}));
    await settle();
  }
  async function act(step) {
    if ('click' in step) { await click(step.click, step.target ?? null); return; }
    if ('locale' in step) translator.set(step.locale);
    else if ('tick' in step) await time.tick(step.tick);
    await settle();
  }
  const texts = node => [node, ...node.descendants()].map(item => item.ownText).filter(Boolean);
  const links = node => node.querySelectorAll('a').map(item => [item.getAttribute('href'), item.textContent]);
  const focus = () => { const active = document.activeElement; return active === null || !active.isConnected ? null : active; };
  /** The focus as `control:target`, `item:<id>`, `status`, `channel`, `title` or null. */
  function focused() {
    const active = focus();
    if (active === null) return null;
    if (active.hasAttribute('data-inbox-control')) return `${active.getAttribute('data-inbox-control')}:${active.getAttribute('data-inbox-target') ?? ''}`;
    if (active.hasAttribute('data-inbox-item')) return `item:${active.getAttribute('data-inbox-item')}`;
    return active.hasAttribute('data-inbox-status') ? 'status' : active.hasAttribute('data-inbox-channel-title') ? 'channel'
      : active.hasAttribute('data-inbox-title') ? 'title' : active.hasAttribute('data-inbox-state') ? 'state' : null;
  }
  const snapshot = () => ({
    title: root.querySelector('[data-inbox-title]').textContent, status: root.querySelector('[data-inbox-status]').textContent,
    text: texts(root), links: links(root), controls: root.querySelectorAll('[data-inbox-control]').map(node => node.getAttribute('data-inbox-control')),
    values: root.querySelectorAll('[data-value]').map(node => node.getAttribute('data-value')).filter(Boolean),
    items: root.querySelectorAll('[data-inbox-item]').map(node => ({id: node.getAttribute('data-inbox-item'), text: texts(node), links: links(node)})),
    inspector: {kind: aside.getAttribute('data-inspector-kind'), text: texts(aside), links: links(aside)}, reads: [...reads]});
  return {document, root, aside, screen, workspace, time, events, translator, reads, commands, keys, settle, act, click, control, focused, snapshot, texts, links};
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const chunks = [];
  for await (const chunk of process.stdin) chunks.push(chunk);
  const input = JSON.parse(Buffer.concat(chunks).toString('utf8'));
  const page = setupInbox(input);
  await page.settle();
  for (const step of input.actions ?? []) await page.act(step);
  process.stdout.write(JSON.stringify(page.snapshot()));
  page.screen.close();
}
