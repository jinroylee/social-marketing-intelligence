/** Render one P1 view from real response bodies through the real screen module (S30 AC14, AC20 parity; `s30_support.render`).
 *
 * Input on stdin: `{view, id, locale, routes, actions}`. `routes` maps `"<path after /api/v1>"` (a GET) or `"POST <path>"` to an
 * envelope, or to a list of envelopes that answer in turn (the last one repeats). `actions` run in order after the first reads end:
 * `{edit: "<data-learning-control>", value}`, `{click: "<data-learning-control>"}`, `{locale: "en" | "ko"}`, `{tick: <ms>}`,
 * `{focus: true}`, `{pageshow: true}` (a new read while an older one is pending) and `{back: "<path>"}` (a `popstate`).
 *
 * Output on stdout: `text` (the own text of each element, in order), `links` (`[href, text]`), `controls` (the
 * `data-learning-control` values), `states`, `notes`, `values` (`data-value` of each element that has one), `fields` (the value of
 * each form control), `attributes` (`[name, value]` of every attribute of every element), `reads` (each GET path), `commands` (each POST `[path, body]`) and `focus` (the `data-learning-control` or the
 * `data-learning-status` mark of the focused element). The clock and the element tree are the stubs of `graph-dom.mjs`; the API client,
 * the freshness controller and the translator are real. */
import {createApi} from '../../src/smi_review/static/client/api.mjs';
import {createFreshness} from '../../src/smi_review/static/client/freshness.mjs';
import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import {mountLearning} from '../../src/smi_review/static/client/learning.mjs';
import {clockAt, createGraphDocument, event} from './graph-dom.mjs';

export const STATUS = Object.freeze({invalid_request: 400, not_found: 404, csrf_required: 403, unavailable: 503, conflict: 409,
  configuration_required: 503, payload_too_large: 413});

/** Mount the screen (`mount`, by default the real `mountLearning`) over the stub server `routes`; returns the screen, the root, the recorded calls and the helpers of the tests. */
export function setupLearning({view, id = null, locale = 'en', routes = {}, start = Date.parse('2026-12-24T18:00:00Z'), path = null,
  intervalMs = 15_000, mount = mountLearning, held = () => 0}) {
  const document = createGraphDocument(['data-learning']);
  const root = document.querySelector('[data-learning]');
  root.setAttribute('data-learning-view', view);
  if (id !== null) root.setAttribute(view === 'packet' ? 'data-packet-id' : 'data-campaign-id', id);
  const time = clockAt(start), events = new EventTarget(), translator = createI18n(undefined, locale);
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
    const target = new URL(url), route = target.pathname.slice('/api/v1'.length) + target.search;
    const post = init.method === 'POST';
    const body = post ? JSON.parse(init.body) : null;
    if (post) commands.push([route, body]); else reads.push(route);
    inFlight++;
    try {
      const found = answer(post ? `POST ${route}` : route);
      const value = typeof found === 'function' ? await found(body) : found;
      if (value === undefined || value === null) throw new TypeError('network');
      // A governed envelope keeps the length of its recorded lease, from the time of the fake clock.
      const lease = value.content_state === 'governed' ? {checked_at: new Date(time.wall()).toISOString(),
        display_valid_until: new Date(time.wall() + Date.parse(value.display_valid_until) - Date.parse(value.checked_at)).toISOString()} : {};
      const stamped = {...value, ...lease, ...(post && 'request_id' in value ? {request_id: body.request_id} : {})};
      return new Response(JSON.stringify(stamped), {status: value.kind === 'error' ? STATUS[value.error.code] ?? 500 : 200,
        headers: {'content-type': 'application/json'}});
    } finally { inFlight--; }
  };
  const location = {pathname: path ?? (view === 'index' ? '/learning' : view === 'packet' ? `/learning/packets/${id}` : `/campaigns/${id}/planning`),
    assign(href) { this.assigned = href; }};
  const window = new EventTarget();
  const history = {state: null, pushed: [], pushState(_, __, href) { this.pushed.push(href); location.pathname = href; }, replaceState() {}};
  const keys = [];
  const controller = createFreshness({clock: time, timers: time, events, intervalMs});
  // The real controller is frozen; this copy records the key of each view that the screen opens.
  const freshness = Object.freeze({...controller, open: options => { keys.push(options.key); return controller.open(options); }});
  const screen = mount({document, api: createApi({origin: 'http://127.0.0.1:1', fetch}), translator,
    freshness, history, location, window,
    newId: () => `00000000-0000-4000-8000-${String(++sequence).padStart(12, '0')}`});
  // A deferred answer of a test keeps a request in flight: `held` counts them, and the wait also ends after a bounded count of turns.
  const settle = async () => {
    for (let quiet = 0, turns = 0; quiet < 6 && turns < 300; turns++) { await new Promise(resolve => setImmediate(resolve)); quiet = inFlight === held() ? quiet + 1 : 0; }
  };
  const control = name => root.querySelectorAll('[data-learning-control]').find(node => node.getAttribute('data-learning-control') === name) ?? null;
  async function act(step) {
    if ('edit' in step) {
      const node = control(step.edit);
      if (node === null) throw new Error(`no control ${step.edit}`);
      node.focus();
      node.value = step.value;
      node.dispatchEvent(new Event(node.tagName === 'SELECT' ? 'change' : 'input'));
    } else if ('click' in step) {
      const node = control(step.click) ?? root.querySelectorAll('a').find(item => item.getAttribute('href') === step.click);
      if (!node) throw new Error(`no control ${step.click}`);
      node.focus();
      node.dispatchEvent(event('click', {button: 0}));
    } else if ('locale' in step) translator.set(step.locale);
    else if ('tick' in step) await time.tick(step.tick);
    else if ('focus' in step) events.dispatchEvent(new Event('focus'));
    else if ('pageshow' in step) events.dispatchEvent(new Event('pageshow'));
    else if ('back' in step) { location.pathname = step.back; window.dispatchEvent(new Event('popstate')); }
    await settle();
  }
  function snapshot() {
    const nodes = [...root.descendants()];
    const marked = name => nodes.filter(node => node.hasAttribute(name)).map(node => node.getAttribute(name));
    const active = document.activeElement;
    return {
      text: nodes.map(node => node.ownText).filter(Boolean),
      links: nodes.filter(node => node.tagName === 'A').map(node => [node.getAttribute('href'), node.textContent]),
      controls: marked('data-learning-control'),
      states: marked('data-learning-state'),
      notes: marked('data-learning-note'),
      values: marked('data-value').filter(Boolean),
      fields: Object.fromEntries(nodes.filter(node => ['TEXTAREA', 'INPUT', 'SELECT'].includes(node.tagName))
        .map(node => [node.getAttribute('data-learning-control'), node.value])),
      attributes: nodes.flatMap(node => Object.entries(node.attributes)),
      reads: [...reads],
      commands: commands.map(([route, body]) => [route, body]),
      focus: active?.getAttribute?.('data-learning-control') ?? (active?.hasAttribute?.('data-learning-status') ? 'status'
        : active?.getAttribute?.('data-learning-form-heading') ? `heading:${active.getAttribute('data-learning-form-heading')}` : null),
      pushed: [...history.pushed],
    };
  }
  return {document, root, screen, time, events, translator, reads, commands, keys, settle, act, control, snapshot, history, location, window};
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const chunks = [];
  for await (const chunk of process.stdin) chunks.push(chunk);
  const input = JSON.parse(Buffer.concat(chunks).toString('utf8'));
  const page = setupLearning({view: input.view, id: input.id, locale: input.locale ?? 'en', routes: input.routes});
  await page.settle();
  for (const step of input.actions ?? []) await page.act(step);
  process.stdout.write(JSON.stringify(page.snapshot()));
  page.screen.close();
}
