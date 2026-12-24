/** Render one S1 view from real response bodies through the real screen module (S26 AC20 parity, `tests/test_s26_parity.py`).
 *
 * Input on stdin: `{view, id, locale, routes: {"<path after /api/v1>": <envelope>}}`. Output on stdout: the title, the text of
 * each element, the `data-spending-note` names, the `data-spending-field` keys, the value rows `[key, text]` and the links
 * `[href, text]` of the page. The clock and the element tree are the test stubs of `graph-dom.mjs`; the API client and the
 * freshness controller are real. */
import {createApi} from '../../src/smi_review/static/client/api.mjs';
import {createFreshness} from '../../src/smi_review/static/client/freshness.mjs';
import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import {mountSpending} from '../../src/smi_review/static/client/spending.mjs';
import {clockAt, createGraphDocument} from './graph-dom.mjs';

const STATUS = {invalid_request: 400, not_found: 404, csrf_required: 403, unavailable: 503, conflict: 409, configuration_required: 503};
const chunks = [];
for await (const chunk of process.stdin) chunks.push(chunk);
const input = JSON.parse(Buffer.concat(chunks).toString('utf8'));
const document = createGraphDocument(['data-spending']);
const root = document.querySelector('[data-spending]');
root.setAttribute('data-spending-view', input.view);
if (input.id !== null) root.setAttribute(input.view === 'task' ? 'data-task-id' : 'data-operation-id', input.id);
const first = Object.values(input.routes)[0];
const time = clockAt(first ? Date.parse(first.checked_at) : Date.now());
const reads = [];
let inFlight = 0;
const fetch = async url => {
  const route = new URL(url).pathname.slice('/api/v1'.length) + new URL(url).search;
  reads.push(route);
  inFlight++;
  try {
    const value = input.routes[route];
    if (value === undefined) throw new TypeError('network');
    return new Response(JSON.stringify(value), {status: value.kind === 'error' ? STATUS[value.error.code] : 200, headers: {'content-type': 'application/json'}});
  } finally { inFlight--; }
};
mountSpending({document, api: createApi({origin: 'http://127.0.0.1:1', fetch}), translator: createI18n(undefined, input.locale ?? 'en'),
  freshness: createFreshness({clock: time, timers: time, events: new EventTarget()}),
  history: {state: null, pushState() {}, replaceState() {}}, newId: () => '00000000-0000-4000-8000-000000000001'});
for (let quiet = 0; quiet < 6;) { await new Promise(resolve => setImmediate(resolve)); quiet = inFlight === 0 ? quiet + 1 : 0; }
const nodes = [...root.descendants()];
const attribute = name => nodes.filter(node => node.hasAttribute?.(name)).map(node => node.getAttribute(name));
process.stdout.write(JSON.stringify({
  title: root.querySelector('[data-spending-title]')?.textContent ?? null,
  text: nodes.map(node => node.ownText).filter(Boolean),
  notes: attribute('data-spending-note'),
  fields: attribute('data-spending-field'),
  rows: nodes.filter(node => node.tagName === 'DIV' && node.hasAttribute('data-spending-field')).map(node => [node.getAttribute('data-spending-field'), node.children.at(-1)?.textContent ?? null]),
  links: nodes.filter(node => node.tagName?.toLowerCase() === 'a').map(node => [node.getAttribute('href'), node.textContent]),
  reads,
}));
