/** Launched by tests/test_discovery_parity.py (AC13, rows E61-E63): the real D1 screen module over real recorded D1 answers.
 *
 * Argument: a JSON file `{reads, commands, steps, keys}`. `reads` maps an API path to a list of `[status, body]` answers of the
 * real server (the last one repeats); `commands` is the list of `[status, body]` answers for each POST in order (the body gets the
 * `request_id` of the sent command, as the server echoes it); `steps` are `{type: 'type' | 'click' | 'confirm', selector, value}`
 * actions after the first reads. For each locale the script mounts the screen, runs the steps and reports every element
 * (`tag`, `attributes`, `text`), the GET calls, the sent commands (path, body, CSRF header) and the catalog text of each of `keys`.
 * It prints `REPORT <json>`.
 */
import {readFile} from 'node:fs/promises';
import {createApi} from '../../src/smi_review/static/client/api.mjs';
import {catalogs} from '../../src/smi_review/static/client/catalogs.mjs';
import {mountDiscovery} from '../../src/smi_review/static/client/discovery.mjs';
import {createFreshness} from '../../src/smi_review/static/client/freshness.mjs';
import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import {createDocument} from './dom.mjs';
import {clock} from './fixtures.mjs';

const ORIGIN = 'http://127.0.0.1:1';
const {reads, commands, steps, keys} = JSON.parse(await readFile(process.argv[2], 'utf8'));

async function run(locale) {
  const document = createDocument(['data-discovery']);
  const root = document.querySelector('[data-discovery]');
  root.setAttribute('data-runtime-interval-seconds', '60');
  root.setAttribute('data-revalidation-interval-seconds', '15');
  const queues = Object.fromEntries(Object.entries(reads).map(([path, answers]) => [path, [...answers]]));
  const answers = [...commands], calls = [], sent = [];
  let inFlight = 0;
  const respond = ([status, body]) => new Response(JSON.stringify(body), {status, headers: {'content-type': 'application/json'}});
  const fetch = async (url, init = {}) => {
    inFlight++;
    try {
      const path = new URL(url).pathname.slice('/api/v1'.length);
      if (init.method === 'POST') {
        const body = JSON.parse(init.body);
        sent.push({path, body, csrf: init.headers?.['X-CSRF-Token'] ?? null});
        const [status, answer] = answers.shift();
        return respond([status, 'request_id' in answer ? {...answer, request_id: body.request_id} : answer]);
      }
      calls.push(path);
      const queue = queues[path];
      if (!queue) throw new Error(`no recorded answer for ${path}`);
      return respond(queue.length > 1 ? queue.shift() : queue[0]);
    } finally { inFlight--; }
  };
  const time = clock(), events = new EventTarget();
  const api = createApi({origin: ORIGIN, fetch, csrf: () => 'csrf-token'});
  const screen = mountDiscovery({document, api, translator: createI18n(undefined, locale),
    freshness: createFreshness({clock: time, timers: time, events}), history: {pushState() {}}, events, clock: time});
  const settle = async () => {
    for (let quiet = 0; quiet < 6;) {
      await new Promise(resolve => setImmediate(resolve));
      quiet = inFlight === 0 ? quiet + 1 : 0;
    }
  };
  const one = selector => {
    const node = root.querySelector(selector);
    if (!node) throw new Error(`missing ${selector}`);
    return node;
  };
  await settle();
  for (const step of steps) {
    if (step.type === 'type') { const node = one(step.selector); node.value = step.value; node.dispatchEvent(new Event('input')); }
    if (step.type === 'click') one(step.selector).dispatchEvent(new Event('click'));
    if (step.type === 'confirm') { const box = one('[data-field="confirm"]'); box.checked = true; box.dispatchEvent(new Event('change')); }
    await settle();
  }
  const elements = [...root.descendants()].map(node => ({tag: node.tagName.toLowerCase(), attributes: node.attributes, text: node.textContent,
    ...('value' in node ? {value: node.value} : {})}));
  screen.close();
  return {elements, calls, sent, catalog: Object.fromEntries(keys.map(key => [key, catalogs[locale][key] ?? null]))};
}

console.log(`REPORT ${JSON.stringify({en: await run('en'), ko: await run('ko')})}`);
