/** Launched by the S13 Python tests: the real bundled task screen T1 and the shared inspector over real loopback reads.
 *
 * Arguments: origin, the page path with its search (for example `/tasks/<id>?synthetic=true`) and a JSON list of steps.
 * A step is `[op, selector, value]`: `input`, `select` and `check` set a control and send its event, `click`
 * sends a click (for example `[data-open-lineage]` opens the task lineage in the inspector), `focus` sends the
 * window focus event (one revalidation), `snapshot` prints `SNAPSHOT <json>` and `pause` prints READY and waits
 * for the stdin line GO.
 * A selector is a chain of simple selectors separated by spaces; `@n` at the end picks the n-th match.
 * The script prints `REPORT <json>`: the final URL, every element of the `[data-tasks]`, `[data-workspace-detail]`
 * and `[data-evidence-inspector]` regions (tag, attributes, own text) and `text`, the own texts of those
 * elements in document order with a newline between them.
 */
import assert from 'node:assert/strict';
import {mkdtemp, writeFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {pathToFileURL} from 'node:url';
import {createInterface} from 'node:readline';
import path from 'node:path';
import {createDocument, location} from './dom.mjs';

const MODULES = ['api', 'catalogs', 'i18n', 'freshness', 'registry', 'shell', 'workspace', 'tasks'];
const REGIONS = ['data-tasks', 'data-workspace-detail', 'data-evidence-inspector'];
const [origin, page, stepsJson = '[]'] = process.argv.slice(2);
const steps = JSON.parse(stepsJson);
const directory = await mkdtemp(path.join(tmpdir(), 'smi-tasks-http-'));
const lines = createInterface({input: process.stdin})[Symbol.asyncIterator]();
let inFlight = 0;
const settle = async () => {
  for (let quiet = 0; quiet < 10;) {
    await new Promise(resolve => setTimeout(resolve, 20));
    quiet = inFlight === 0 ? quiet + 1 : 0;
  }
};
try {
  for (const name of MODULES) {
    const response = await fetch(`${origin}/static/client/${name}.mjs`);
    assert.equal(response.status, 200, name); assert.equal(response.headers.get('cache-control'), 'no-store');
    await writeFile(path.join(directory, `${name}.mjs`), await response.text());
  }
  const load = name => import(pathToFileURL(path.join(directory, `${name}.mjs`)));
  const [{createApi}, {startShell}, {mountTasks}, {mountWorkspace}] = await Promise.all([load('api'), load('shell'), load('tasks'), load('workspace')]);
  const root = createDocument(['data-client-status', 'data-locale-status', ...REGIONS, 'data-inspector-empty']);
  let csrf = null;
  // Node does not add the Origin header that a browser adds to a same-origin request.
  const transport = async (url, options) => {
    inFlight++;
    try { return await fetch(url, {...options, headers: {...options.headers, Origin: origin}}); } finally { inFlight--; }
  };
  const api = createApi({origin, fetch: transport, csrf: () => csrf});
  const place = location(new URL(page, origin).href), events = new EventTarget();
  const bootstrap = await api.read('/bootstrap');
  assert.equal(bootstrap.kind, 'read');
  csrf = bootstrap.data.csrf_token;
  const shell = await startShell(root, {api, events, location: place, history: place.history, pathname: place.pathname});
  assert.equal(shell.available, true);
  // As in entry.mjs: a push of one screen routes every screen.
  const screens = [];
  const history = {get state() { return place.history.state; },
    pushState(...values) { place.history.pushState(...values); for (const screen of screens) screen.route(); },
    replaceState(...values) { place.history.replaceState(...values); }};
  const options = {document: root, api, translator: shell.locale, freshness: shell.freshness, location: place, history, events};
  screens.push(mountWorkspace(options), mountTasks(options));
  const find = selector => {
    const [chain, nth = '0'] = selector.split('@');
    const parts = chain.match(/\[[^\]]*\]|[^\s[]+/g);
    let nodes = [root.body];
    for (const part of parts) nodes = nodes.flatMap(node => node.querySelectorAll(part));
    const node = nodes[Number(nth)];
    assert.ok(node, `no element for ${selector}`);
    return node;
  };
  const describe = node => ({tag: node.tagName.toLowerCase(), attrs: node.attributes, own: node.ownText,
    ...('value' in node ? {value: node.value} : {}), ...('checked' in node ? {checked: node.checked} : {})});
  const report = () => {
    const regions = Object.fromEntries(REGIONS.map(name => [name, [...root.querySelector(`[${name}]`).descendants()]]));
    const elements = Object.values(regions).flat();
    return JSON.stringify({url: place.href, elements: elements.map(describe),
      regions: Object.fromEntries(Object.entries(regions).map(([name, nodes]) => [name, nodes.map(describe)])),
      text: elements.map(node => node.ownText).filter(text => text !== '').join('\n')});
  };
  await settle();
  for (const [op, selector, value] of steps) {
    if (op === 'snapshot') console.log('SNAPSHOT ' + report());
    else if (op === 'pause') {
      console.log('READY');
      assert.equal((await lines.next()).value, 'GO');
    } else if (op === 'focus') events.dispatchEvent(new Event('focus'));
    else {
      const node = find(selector);
      if (op === 'input') { node.value = value; node.dispatchEvent(new Event('input')); }
      else if (op === 'select') { node.value = value; node.dispatchEvent(new Event('change')); }
      else if (op === 'check') { node.checked = value ?? true; node.dispatchEvent(new Event('change')); }
      else if (op === 'click') node.dispatchEvent(new Event('click'));
      else throw new Error(`unknown step ${op}`);
    }
    await settle();
  }
  console.log('REPORT ' + report());
  for (const screen of screens) screen.close();
  shell.close?.();
} finally { await rm(directory, {recursive: true, force: true}); process.stdin.destroy(); }
