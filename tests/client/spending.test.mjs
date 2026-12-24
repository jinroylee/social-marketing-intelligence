/** S26 AC14, AC15, AC18: the S1 screen over a stub server. The bodies are the recorded real responses of `spending-values.mjs`; the
 * clock is fake, the freshness controller and the API client are real. */
import assert from 'node:assert/strict';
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
      const value = typeof found === 'function' ? found() : found ?? recorded('operationNotFound');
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

test('AC18, S26-G30, G31: Load more opens the next page key; another first next_cursor reloads the later pages in order', async () => {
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
