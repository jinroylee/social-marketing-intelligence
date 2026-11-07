import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createApi, parseEnvelope, instant, RETRY_KINDS, MAX_BYTES} from '../../src/smi_review/static/client/api.mjs';
import {createI18n, errorText, retryText} from '../../src/smi_review/static/client/i18n.mjs';
import {envelope, governed} from './fixtures.mjs';

const ORIGIN = 'http://127.0.0.1:8765', ID = '12345678-1234-1234-1234-123456789abc';
const json = value => new Response(JSON.stringify(value), {headers: {'Content-Type': 'application/json'}});
const fault = kind => envelope({kind: 'error', error: {code: 'future_code', phase: 'request', retry_kind: kind,
  next_action: 'inspect'}});

test('read/governed/withheld envelopes and all retry kinds parse without displaying server text', () => {
  assert.equal(parseEnvelope(envelope()).kind, 'read'); assert.equal(parseEnvelope(governed()).content_state, 'governed');
  assert.equal(parseEnvelope(envelope({content_state: 'withheld'})).content_state, 'withheld');
  const translator = createI18n();
  const labels = new Set();
  for (const kind of RETRY_KINDS) {
    const value = parseEnvelope(fault(kind)); labels.add(retryText(value.error, translator));
    assert.equal(errorText(value.error, translator), translator.t('error.unavailable'));
  }
  assert.equal(labels.size, 6); assert.equal(instant('2026-02-30T00:00:00Z'), false);
});
for (const change of [
  {api_version: 2}, {kind: 'unknown'}, {content_state: 'source_free', frontier: {x: 1}}, {content_state: 'governed'},
  {checked_at: 'yesterday'}, {correlation_id: 'secret-handle'}, {data: []}, {message: 'server-secret'},
  {allowed_actions: ['secret <script>']}, {request_id: ID}, {receipt: {}},
]) test(`malformed envelope rejected: ${JSON.stringify(change)}`, () => assert.throws(() => parseEnvelope(envelope(change))));
test('new commands get independent IDs, exact retries retain frozen target/head/payload/ID', async () => {
  const sent = []; let counter = 1;
  const api = createApi({origin: ORIGIN, csrf: () => 'csrf-value', uuid: () => `12345678-1234-1234-1234-${String(counter++).padStart(12, '0')}`,
    fetch: async (url, options) => { sent.push([url, options]); return json(envelope({kind: 'command', request_id: JSON.parse(options.body).request_id})); }});
  const input = {target: 'record', expectedHead: 2, payload: {note: 'Original'}};
  const command = api.command('/save', input); input.payload.note = 'changed';
  assert.equal(command.body.payload.note, 'Original'); assert.ok(Object.isFrozen(command.body.payload));
  await api.request(command); await api.request(command);
  assert.equal(sent[0][1].body, sent[1][1].body); assert.equal(sent[0][1].headers['X-CSRF-Token'], 'csrf-value');
  assert.equal(sent[0][1].redirect, 'error'); assert.equal(sent[0][1].mode, 'same-origin');
  const successor = api.command('/save', input); assert.notEqual(successor.body.request_id, command.body.request_id);
  assert.equal((await api.request({...command})).kind, 'error'); assert.equal(sent.length, 2);
});
test('pre-dispatch command error can omit an unvalidated request ID', async () => {
  const api = createApi({origin: ORIGIN, uuid: () => ID, fetch: async () => new Response(JSON.stringify(fault('new-human-request')), {status: 403, headers: {'Content-Type': 'application/json'}})});
  const result = await api.request(api.command('/save', {target: 'x', expectedHead: 0, payload: {}}));
  assert.equal(result.error.code, 'future_code');
});
test('foreign destinations and redirects fail without raw text or an automatic retry', async () => {
  let calls = 0;
  const api = createApi({origin: ORIGIN, fetch: async () => { calls++; const response = json(envelope()); Object.defineProperty(response, 'redirected', {value: true}); return response; }});
  assert.equal((await api.read('https://foreign.invalid/api/v1/bootstrap')).error.code, 'unavailable'); assert.equal(calls, 0);
  assert.equal((await api.read('/bootstrap')).error.code, 'unavailable'); assert.equal(calls, 1);
});
for (const body of ['<html>provider-secret</html>', '{bad secret', '{"api_version":1,"api_version":2}', '{"x":1e9999}']) {
  test('untrusted body becomes a fixed error', async () => {
    const api = createApi({origin: ORIGIN, fetch: async () => new Response(body, {headers: {'Content-Type': 'application/json'}})});
    const result = await api.read('/bootstrap'); assert.equal(result.error.code, 'unavailable'); assert.ok(!JSON.stringify(result).includes('secret'));
  });
}
test('bounded response consumption cancels an oversized stream', async () => {
  let canceled = false;
  const stream = new ReadableStream({start(controller) { controller.enqueue(new Uint8Array(MAX_BYTES + 1)); }, cancel() { canceled = true; }});
  const api = createApi({origin: ORIGIN, fetch: async () => new Response(stream, {headers: {'Content-Type': 'application/json'}})});
  assert.equal((await api.read('/bootstrap')).error.code, 'unavailable'); assert.equal(canceled, true);
});
test('timeout/lost command never reissues the operation', async () => {
  let calls = 0;
  const api = createApi({origin: ORIGIN, timeoutMs: 5, uuid: () => ID,
    fetch: (url, options) => { calls++; return new Promise((resolve, reject) => options.signal.addEventListener('abort', () => reject(new Error('provider-secret')))); }});
  const result = await api.request(api.command('/save', {target: 'x', expectedHead: 0, payload: {}}));
  assert.equal(result.error.retry_kind, 'unknown-external-response'); assert.equal(calls, 1);
});
