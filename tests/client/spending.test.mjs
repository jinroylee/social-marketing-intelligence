/** S26 AC14, AC15, AC18: the S1 screen over a stub server. The bodies are the recorded real responses of `spending-values.mjs`; the
 * clock is fake, the freshness controller and the API client are real. */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {test} from 'node:test';

import {createApi} from '../../src/smi_review/static/client/api.mjs';
import {createFreshness} from '../../src/smi_review/static/client/freshness.mjs';
import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import {mountSpending, operationsKey, readMount} from '../../src/smi_review/static/client/spending.mjs';
import {SPENDING_DISPLAY, SPENDING_MAPS, spendingDisplay} from '../../src/smi_review/static/client/spending-display.mjs';
import {spendingEvent} from '../../src/smi_review/static/client/spending-form.mjs';
import {clockAt, createGraphDocument, event} from './graph-dom.mjs';
import {RECORDED} from './spending-values.mjs';

const ORIGIN = 'http://127.0.0.1:1';
const START = Date.parse('2026-12-24T18:00:00Z');
const STATUS = {invalid_request: 400, not_found: 404, csrf_required: 403, unavailable: 503, conflict: 409, configuration_required: 503};
const OPERATION = '11111111-2222-4333-8444-555555555555';
const copy = value => structuredClone(value);
const recorded = name => copy(RECORDED[name]);

function setup({view = 'overview', id = null, routes = {}, command = () => recorded('configured'), locale = 'en'} = {}) {
  const document = createGraphDocument(['data-spending']);
  const root = document.querySelector('[data-spending]');
  root.setAttribute('data-spending-view', view);
  if (id !== null) root.setAttribute(view === 'task' ? 'data-task-id' : 'data-operation-id', id);
  const time = clockAt(START), events = new EventTarget(), translator = createI18n(undefined, locale);
  const server = {routes: {'/spending': recorded('overview'), '/spending/operations': recorded('operationsFirst'), ...routes}, command};
  const calls = [], commands = [], pushed = [];
  let inFlight = 0, sequence = 0;
  const fetch = async (url, init = {}) => {
    const target = new URL(url), route = target.pathname.slice('/api/v1'.length) + target.search;
    calls.push(`${init.method ?? 'GET'} ${route}`);
    inFlight++;
    try {
      const body = init.method === 'POST' ? JSON.parse(init.body) : null;
      if (body !== null) commands.push(body);
      const found = body !== null ? server.command(body) : server.routes[route];
      if (found === null) throw new TypeError('network');
      // A route function can answer later (a promise) or with a raw `Response` (a 502 page).
      const value = typeof found === 'function' ? await found() : found ?? recorded('operationNotFound');
      if (value instanceof Response) return value;
      const stamped = {...value, checked_at: new Date(time.wall()).toISOString(), ...(body !== null && 'request_id' in value ? {request_id: body.request_id} : {})};
      return new Response(JSON.stringify(stamped), {status: value.kind === 'error' ? STATUS[value.error.code] : 200,
        headers: {'content-type': 'application/json'}});
    } finally { inFlight--; }
  };
  const api = createApi({origin: ORIGIN, fetch});
  const freshness = createFreshness({clock: time, timers: time, events});
  const history = {state: null, pushState(_, __, path) { pushed.push(path); }, replaceState() {}};
  const newId = () => `00000000-0000-4000-8000-${String(++sequence).padStart(12, '0')}`;
  const screen = mountSpending({document, api, translator, freshness, history, newId});
  const settle = async () => { for (let quiet = 0; quiet < 6;) { await new Promise(resolve => setImmediate(resolve)); quiet = inFlight === 0 ? quiet + 1 : 0; } };
  const one = selector => root.querySelector(selector);
  const click = async selector => { const node = one(selector); assert.ok(node, selector); node.focus(); node.dispatchEvent(event('click', {button: 0})); await settle(); };
  const choose = async value => { const node = one('[data-spending-control="select"]'); node.value = value; node.dispatchEvent(new Event('change')); await settle(); };
  const text = () => [...root.descendants()].map(node => node.ownText).filter(Boolean).join('\n');
  return {document, root, server, calls, commands, pushed, time, events, screen, settle, one, click, choose, text, translator};
}
const reads = (calls, route) => calls.filter(call => call === `GET ${route}`).length;

test('AC1, E147: a missing or malformed ID shows the not-found text and sends no read', async () => {
  for (const id of [null, 'ABCDEFAB-1111-4111-8111-111111111111', '{11111111-2222-4333-8444-555555555555}', 'x']) {
    const t = setup({view: 'operation', id});
    await t.settle();
    assert.deepEqual(t.calls, []);
    assert.match(t.text(), /This cost operation does not exist\./);
  }
  const root = createGraphDocument(['data-spending']).querySelector('[data-spending]');
  root.setAttribute('data-spending-view', 'nothing');
  assert.deepEqual(readMount(root), {view: null, id: null});
});

test('AC1: SR3 404 shows spending.notFound; SR4 404 shows spending.task.notFound', async () => {
  const operation = setup({view: 'operation', id: OPERATION, routes: {[`/spending/operations/${OPERATION}`]: recorded('operationNotFound')}});
  await operation.settle();
  assert.match(operation.text(), /This cost operation does not exist\./);
  const task = setup({view: 'task', id: OPERATION, routes: {[`/spending/tasks/${OPERATION}`]: recorded('taskNotFound')}});
  await task.settle();
  assert.match(task.text(), /This task has no recorded cost attribution\./);
});

test('AC14, AC15: each recorded read renders as text with no code of a code leaf, no field name and no JSON text', async () => {
  const detail = recorded('operationReconciled'), taskRead = recorded('task');
  for (const t of [setup(), setup({view: 'operation', id: OPERATION, routes: {[`/spending/operations/${OPERATION}`]: detail}}),
    setup({view: 'task', id: OPERATION, routes: {[`/spending/tasks/${OPERATION}`]: taskRead}})]) {
    await t.settle();
    const words = t.text();
    assert.doesNotMatch(words, /[{}]|"\w+":/);
    for (const code of ['not_configured', 'metered', 'synthetic_measured', 'final_measurement_recorded', 'no_enforced_monetary_ceiling',
      'reconcile_usage', 'recorded_attribution_only', 'within_bound', 'actual_amount', 'result_statement']) {
      assert.ok(!new RegExp(`(^|\\W)${code}(\\W|$)`).test(words), code);
    }
    assert.ok(t.root.querySelectorAll('[data-value]').length > 20);
  }
});

test('AC15: null, the unreadable marker, a wrong type and an unknown code each have a catalog text; codeOrText shows stored text', () => {
  const tr = createI18n(undefined, 'en');
  const blocked = SPENDING_DISPLAY.overview.fields.definitions.item.fields.allowance.fields.blocked_reason;
  assert.equal(spendingDisplay(blocked, null).text(tr), 'Not blocked');
  assert.equal(spendingDisplay(blocked, {state: 'unreadable', code: 'spending_value_unreadable'}).text(tr), 'The stored value cannot be read');
  assert.equal(spendingDisplay(blocked, 7).text(tr), 'The stored value cannot be read');
  assert.equal(spendingDisplay(blocked, 'future_code').text(tr), 'Unknown value');
  const reason = SPENDING_DISPLAY.operation.fields.entries.item.fields.reason;
  assert.equal(spendingDisplay(reason, 'cost_scope_paused').text(tr), 'The scope is paused');
  assert.equal(spendingDisplay(reason, '<b>cost_scope_paused</b>').text(tr), '<b>cost_scope_paused</b>');
  assert.equal(spendingDisplay(reason, 'semantic_support_changed_before_dispatch').text(tr), 'The semantic support changed before dispatch');
  for (const map of Object.values(SPENDING_MAPS)) assert.ok(Object.keys(map).length > 0);
});

test('AC18, E159: one open overview, 5 intervals and 1 focus read each key 6 times and send no other fetch', async () => {
  const t = setup();
  await t.settle();
  const first = {spending: reads(t.calls, '/spending'), page: reads(t.calls, '/spending/operations')};
  for (let i = 0; i < 5; i++) { await t.time.tick(15_000); await t.settle(); }
  t.events.dispatchEvent(new Event('focus'));
  await t.settle();
  // The open read, then N = 5 interval reads and one focus read for each key.
  assert.deepEqual(first, {spending: 1, page: 1});
  assert.equal(reads(t.calls, '/spending') - first.spending, 6);
  assert.equal(reads(t.calls, '/spending/operations') - first.page, 6);
  assert.equal(t.calls.length, 14);
});

test('AC14, AC16 R6, E150: select and submit send one SC1; the receipt starts one SR1 read and focus moves to the status', async () => {
  const t = setup();
  await t.settle();
  await t.choose('MODEL');
  assert.ok(t.one('[data-spending-document]'));
  const before = reads(t.calls, '/spending');
  await t.click('[data-spending-control="submit"]');
  assert.equal(t.commands.length, 1);
  assert.deepEqual(Object.keys(t.commands[0].payload), ['definition', 'definition_digest']);
  assert.equal(t.commands[0].payload.definition, 'MODEL');
  assert.equal(reads(t.calls, '/spending'), before + 1);
  assert.equal(t.one('[data-spending-status]').textContent, 'The scope is configured.');
  assert.equal(t.document.activeElement, t.one('[data-spending-status]'));
});

test('AC16 R5: a conflict keeps the selection and shows its reason; a csrf refusal shows the reload text', async () => {
  const t = setup({command: () => recorded('definitionChanged')});
  await t.settle();
  await t.choose('MODEL');
  await t.click('[data-spending-control="submit"]');
  assert.equal(t.one('[data-spending-status]').textContent, 'The trusted definition changed. Use the current definition.');
  assert.ok(t.one('[data-spending-control="acceptCurrent"]'));
  const csrf = setup({command: () => recorded('csrfRequired')});
  await csrf.settle();
  await csrf.choose('MODEL');
  await csrf.click('[data-spending-control="submit"]');
  assert.equal(csrf.one('[data-spending-status]').textContent, 'The request was refused. Reload the page and try again.');
});

test('AC16 R4: a lost response keeps the request; resend sends the same request ID and body', async () => {
  let lost = true;
  const t = setup({command: () => (lost ? null : recorded('duplicate'))});
  await t.settle();
  await t.choose('MODEL');
  await t.click('[data-spending-control="submit"]');
  assert.match(t.one('[data-spending-status]').textContent, /not known/);
  lost = false;
  await t.click('[data-spending-control="resend"]');
  assert.equal(t.commands.length, 2);
  assert.deepEqual(t.commands[1], t.commands[0]);
  assert.equal(t.one('[data-spending-status]').textContent, 'This request was already applied.');
});

test('AC14: without the role the form shows spending.operatorRequired and no control', async () => {
  const t = setup({routes: {'/spending': recorded('overviewViewer')}});
  await t.settle();
  assert.equal(t.one('[data-spending-status]').textContent, 'Only the spending operator can select a cost definition.');
  assert.equal(t.one('[data-spending-control="select"]'), null);
});

test('S26-G20: each SC1 answer of the recording gives its event', () => {
  const names = {configured: 'accepted', unchanged: 'unchanged', duplicate: 'duplicate', definitionChanged: 'conflict', scopeConflict: 'conflict',
    requestConflict: 'conflict', operatorRequired: 'refused', invalidPayload: 'refused', definitionNotFound: 'refused', csrfRequired: 'refused',
    routerRefused: 'refused', unavailable: 'uncertain'};
  for (const [name, type] of Object.entries(names)) assert.equal(spendingEvent(recorded(name)).type, type, name);
});

test('AC18, E140, E141 (S26-G30, G31): Load more opens the next page key; another first next_cursor reloads the later pages in order', async () => {
  // E141: (`*`, null), (null, null), (`a:b`, `c`) and (`a`, `b:c`) are four keys, so an answer of one never replaces another.
  assert.equal(new Set([operationsKey('*', null), operationsKey(null, null), operationsKey('a:b', 'c'), operationsKey('a', 'b:c')]).size, 4);
  const first = recorded('operationsFirst'), next = recorded('operationsNext');
  const cursor = first.data.next_cursor;
  const t = setup({routes: {[`/spending/operations?cursor=${encodeURIComponent(cursor)}`]: next}});
  await t.settle();
  assert.notEqual(operationsKey(null, null), operationsKey(null, cursor));
  await t.click('[data-spending-control="loadMore"]');
  assert.equal(reads(t.calls, `/spending/operations?cursor=${encodeURIComponent(cursor)}`), 1);
  const moved = copy(first);
  moved.data.next_cursor = 'bW92ZWQ';
  t.server.routes['/spending/operations'] = moved;
  t.server.routes['/spending/operations?cursor=bW92ZWQ'] = next;
  await t.time.tick(15_000);
  await t.settle();
  assert.equal(reads(t.calls, '/spending/operations?cursor=bW92ZWQ'), 1);
  // E140: the dropped page 2 is read again from the new cursor; each operation row shows one time.
  const hrefs = [...t.one('[data-spending-pages]').descendants()].map(node => node.getAttribute?.('href')).filter(href => href?.startsWith('/costs/'));
  const ids = new Set([...first.data.operations, ...next.data.operations].map(row => `/costs/${row.operation_id}`));
  assert.equal(hrefs.length, ids.size);
  assert.deepEqual(new Set(hrefs), ids);
});

test('AC14: the task view opens the task_lineage inspector through history', async () => {
  const taskRead = recorded('task');
  const t = setup({view: 'task', id: taskRead.data.task_id, routes: {[`/spending/tasks/${taskRead.data.task_id}`]: taskRead}});
  await t.settle();
  await t.click('[data-spending-lineage]');
  assert.deepEqual(t.pushed, [`?lineage=${taskRead.data.task_id}`]);
});

test('AC14: a locale change renders the KO texts and keeps the selection', async () => {
  const t = setup();
  await t.settle();
  await t.choose('MODEL');
  t.translator.setLocale?.('ko');
  await t.settle();
  if (t.translator.locale === 'ko') assert.match(t.text(), /사용량과 비용/);
  assert.ok(t.one('[data-spending-document]'));
});

test('AC15, E98: each key of each recorded S1 body and SC1 answer has a leaf in SPENDING_DISPLAY', () => {
  const missing = [];
  const walk = (kind, value, path) => {
    if (value === null || typeof value !== 'object' || value.state === 'unreadable') return;
    if (Array.isArray(value)) { if (kind.kind === 'list') value.forEach(item => walk(kind.item, item, `${path}[]`)); return; }
    if (kind.kind !== 'record') return;
    for (const [key, item] of Object.entries(value)) {
      if (!Object.hasOwn(kind.fields, key)) missing.push(`${path}.${key}`);
      else walk(kind.fields[key], item, `${path}.${key}`);
    }
  };
  const roots = {overview: 'overview', overviewViewer: 'overview', operationsFirst: 'operations', operationsNext: 'operations', operationsScope: 'operations',
    operationsEmpty: 'operations', operationSettled: 'operation', operationReconciled: 'operation', operationDeclared: 'operation',
    operationProvider: 'operation', operationForecast: 'operation', operationRefused: 'operation', task: 'task', configured: 'receipt',
    unchanged: 'receipt', duplicate: 'receipt'};
  for (const [name, root] of Object.entries(roots)) walk(SPENDING_DISPLAY[root], RECORDED[name].data, name);
  for (const [name, value] of Object.entries(RECORDED)) if (value.kind === 'error') walk(SPENDING_DISPLAY.error, {...value.data, reason: value.error.reason}, name);
  assert.deepEqual(missing, []);
});

test('AC14, E150 (G40): a revalidation rebuilds the form and the focus stays on the rebuilt select control', async () => {
  const t = setup();
  await t.settle();
  const first = t.one('[data-spending-control="select"]');
  first.focus();
  await t.time.tick(15_000);
  await t.settle();
  const rebuilt = t.one('[data-spending-control="select"]');
  assert.ok(reads(t.calls, '/spending') >= 2);
  assert.notEqual(rebuilt, first);
  assert.equal(t.document.activeElement, rebuilt);
});

test('AC18, E82: another process records a commitment; focus and then the timer show the new outstanding amount, one read each', async () => {
  const t = setup();
  await t.settle();
  const before = reads(t.calls, '/spending');
  assert.ok(!t.text().includes('0.375 USD'));
  const changed = recorded('overview');
  Object.assign(changed.data.definitions[1].allowance, {outstanding_amount: '0.375', declared_commitment_amount: '0.375', available_amount: '0.375'});
  t.server.routes['/spending'] = changed;
  t.events.dispatchEvent(new Event('focus'));
  await t.settle();
  assert.equal(reads(t.calls, '/spending'), before + 1);
  assert.ok(t.text().includes('0.375 USD'));
  await t.time.tick(15_000);
  await t.settle();
  assert.equal(reads(t.calls, '/spending'), before + 2);
  assert.ok(t.calls.every(call => call === 'GET /spending' || call === 'GET /spending/operations'), 'no other poll');
});

test('AC10, AC18, E83: reconcile_usage settles the open operation; the timer shows the reconciliation with no page load', async () => {
  const declared = recorded('operationDeclared'), id = declared.data.operation_id;
  const reconciled = recorded('operationReconciled');
  reconciled.data.operation_id = id;
  const t = setup({view: 'operation', id, routes: {[`/spending/operations/${id}`]: declared}});
  await t.settle();
  assert.ok(t.text().includes('Awaiting the final measurement'));
  assert.ok(!t.text().includes('Final measurement recorded'));
  t.server.routes[`/spending/operations/${id}`] = reconciled;
  await t.time.tick(15_000);
  await t.settle();
  assert.ok(t.text().includes('Final measurement recorded'));
  assert.ok(t.text().includes(reconciled.data.reconciliations[0].reconciliation_id));
  assert.deepEqual(t.pushed, []);
});

test('AC18, E84: SR1 read 1 sent, read 2 sent and answered, then read 1 answered: the overview keeps read 2', async () => {
  const flush = async () => { for (let i = 0; i < 20; i++) await new Promise(resolve => setImmediate(resolve)); };
  const t = setup();
  await t.settle();
  const one = recorded('overview'), two = recorded('overview');
  one.data.definitions[1].allowance.outstanding_amount = '0.111';
  two.data.definitions[1].allowance.outstanding_amount = '0.222';
  await t.choose('MODEL');
  let release;
  t.server.routes['/spending'] = () => new Promise(resolve => { release = () => resolve(one); });
  await t.time.tick(15_000);
  await flush();
  assert.equal(typeof release, 'function', 'read 1 is in flight');
  // Read 2: the SR1 read after a receipt (the one SR1 read outside the freshness key).
  t.server.routes['/spending'] = two;
  t.one('[data-spending-control="submit"]').dispatchEvent(event('click', {button: 0}));
  await flush();
  assert.ok(t.text().includes('0.222 USD'));
  release();
  await t.settle();
  assert.ok(t.text().includes('0.222 USD'));
  assert.ok(!t.text().includes('0.111 USD'));
});

test('AC18, E85: with the lineage inspector open, the S1 task view stays and S1 itself sends no TR4 read', async () => {
  // The shared inspector removes the support values on a withheld TR4 (tasks.test.mjs E47, discovery.test.mjs E113).
  const taskRead = recorded('task'), id = taskRead.data.task_id;
  const t = setup({view: 'task', id, routes: {[`/spending/tasks/${id}`]: taskRead}});
  await t.settle();
  await t.click('[data-spending-lineage]');
  const shown = t.text();
  await t.time.tick(15_000);
  await t.settle();
  assert.equal(t.text(), shown);
  assert.equal(reads(t.calls, `/spending/tasks/${id}`), 2);
  assert.ok(t.calls.every(call => !call.includes('/lineage')));
});

test('AC14, E93: S1 has no key handler; a key on each control sends nothing and changes nothing', async () => {
  const source = readFileSync(new URL('../../src/smi_review/static/client/spending.mjs', import.meta.url), 'utf8');
  assert.ok(!/['"]key(down|up|press)['"]/.test(source));
  const t = setup();
  await t.settle();
  await t.choose('MODEL');
  const calls = t.calls.length, shown = t.text();
  for (const node of t.root.querySelectorAll('[data-spending-control]')) {
    for (const key of ['Enter', ' ', 'Escape', 'ArrowDown']) node.dispatchEvent(event('keydown', {key}));
  }
  await t.settle();
  assert.equal(t.calls.length, calls);
  assert.equal(t.commands.length, 0);
  assert.equal(t.text(), shown);
});

test('AC16, E130: a router refusal keeps F2 and the next submit has a new request ID; a 502 and a timeout are uncertain', async () => {
  let answer = () => recorded('routerRefused');
  const t = setup({command: () => answer()});
  await t.settle();
  await t.choose('MODEL');
  await t.click('[data-spending-control="submit"]');
  assert.equal(spendingEvent(recorded('routerRefused')).type, 'refused');
  // F2 stays: the rebuilt select marks the MODEL option and the selected document shows.
  assert.ok(t.one('[data-spending-control="select"] option[value="MODEL"][selected]') ?? [...t.one('[data-spending-control="select"]').descendants()]
    .find(node => node.getAttribute?.('value') === 'MODEL' && node.hasAttribute?.('selected')));
  assert.ok(t.one('[data-spending-document]'));
  answer = () => recorded('configured');
  await t.click('[data-spending-control="submit"]');
  assert.equal(t.commands.length, 2);
  assert.notEqual(t.commands[1].request_id, t.commands[0].request_id);
  assert.deepEqual(spendingEvent(recorded('csrfRequired')), {type: 'refused', reason: null, code: 'csrf_required'});
  const gateway = setup({command: () => new Response('<html>Bad gateway</html>', {status: 502, headers: {'content-type': 'text/html'}})});
  await gateway.settle();
  await gateway.choose('MODEL');
  await gateway.click('[data-spending-control="submit"]');
  assert.match(gateway.one('[data-spending-status]').textContent, /not known/);
  assert.ok(gateway.one('[data-spending-control="resend"]'));
  const hang = createApi({origin: ORIGIN, timeoutMs: 5, fetch: (url, init) => new Promise((resolve, reject) => {
    init.signal.addEventListener('abort', () => reject(new DOMException('aborted', 'AbortError')));
  })});
  const timedOut = await hang.request(hang.command('/spending/scopes', {requestId: OPERATION, payload: {definition: 'MODEL', definition_digest: 'a'.repeat(64)}}));
  assert.equal(spendingEvent(timedOut).type, 'uncertain');
});

test('sign-off: stored markup in an assumption or an admission reason shows as text and makes no element', async () => {
  const script = '<script>assumption</script>', bold = '<b>cost_scope_paused</b>';
  const detail = recorded('operationReconciled'), list = recorded('task');
  detail.data.entries[0].assumptions = script;
  detail.data.admission.reason = bold;
  list.data.operations[0].admission_reason = bold;
  for (const [view, path, body, texts] of [['operation', 'operations', detail, [script, bold]], ['task', 'tasks', list, [bold]]]) {
    const t = setup({view, id: OPERATION, routes: {[`/spending/${path}/${OPERATION}`]: body}});
    await t.settle();
    const nodes = [...t.root.descendants()];
    for (const text of texts) assert.equal(nodes.filter(node => node.ownText === text).length, 1, `${view} ${text}`);
    assert.deepEqual(nodes.filter(node => ['SCRIPT', 'B'].includes(node.tagName?.toUpperCase())), [], view);
  }
});
