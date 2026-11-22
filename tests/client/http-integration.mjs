import assert from 'node:assert/strict';
import {mkdtemp, writeFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {pathToFileURL} from 'node:url';
import path from 'node:path';
import {documentFromHtml} from './elements.mjs';

const origin = process.argv[2];
const directory = await mkdtemp(path.join(tmpdir(), 'smi-client-http-'));
try {
  for (const name of ['api', 'catalogs', 'i18n', 'freshness', 'shell', 'registry']) {
    const response = await fetch(`${origin}/static/client/${name}.mjs`);
    assert.equal(response.status, 200); assert.match(response.headers.get('content-type'), /text\/javascript/);
    assert.equal(response.headers.get('cache-control'), 'no-store');
    await writeFile(path.join(directory, `${name}.mjs`), await response.text());
  }
  const {createApi} = await import(pathToFileURL(path.join(directory, 'api.mjs')));
  const {startShell} = await import(pathToFileURL(path.join(directory, 'shell.mjs')));
  const {catalogs} = await import(pathToFileURL(path.join(directory, 'catalogs.mjs')));
  const response = await fetch(`${origin}/campaigns/new`), html = await response.text();
  assert.equal(response.status, 200); assert.match(response.headers.get('content-security-policy'), /connect-src 'self'/);
  assert.ok(html.includes('lang="en"') && html.includes('class="legacy-content" lang="en"'));
  const root = documentFromHtml(html), events = new EventTarget();
  const controls = root.elements.filter(element => element.name);
  const original = controls.find(element => element.name === 'original_input');
  assert.ok(original); original.value = '새로운 원문 <unchanged> 日本語';
  const market = controls.find(element => element.name === 'target_market'); assert.ok(market); market.value = 'JP';
  const requestId = controls.find(element => element.name === 'request_id'); assert.ok(requestId);
  const ids = controls.map(element => element.id), values = controls.map(element => element.value);
  let csrf = '';
  // Node does not supply the Origin header that a browser adds to a same-origin POST.
  const transport = (url, options) => fetch(url, {...options, headers: {...options.headers, Origin: origin}});
  const api = createApi({origin, fetch: transport, csrf: () => csrf});
  const bootstrap = await api.read('/bootstrap'); assert.equal(bootstrap.kind, 'read'); csrf = bootstrap.data.csrf_token;
  const command = api.command('/test-command', {target: 'client-http-scope', expectedHead: 0, payload: {scope_id: 'client-http-scope'}});
  const commandBefore = command.serialized, requestBefore = requestId.value;
  const shell = await startShell(root, {api, events, pathname: '/campaigns/new'}); assert.equal(shell.available, true);
  for (const language of ['ko', 'en', 'ko']) {
    root.querySelector(`[data-locale="${language}"]`).dispatchEvent(new Event('click'));
    assert.equal(root.documentElement.lang, language);
    assert.equal(root.querySelector('[data-destination="campaigns"]').textContent, catalogs[language]['nav.campaigns']);
    assert.equal(root.querySelector('[data-client-status]').textContent, '');
    assert.deepEqual(controls.map(element => element.id), ids); assert.deepEqual(controls.map(element => element.value), values);
    assert.equal(requestId.value, requestBefore); assert.equal(command.serialized, commandBefore);
    assert.ok(root.querySelector('[data-i18n-label="shell.language"]').attributes['aria-label']);
  }
  const saved = await api.request(command); assert.equal(saved.kind, 'command');
  assert.equal(saved.request_id, command.body.request_id); assert.equal(saved.data.actor_id, 'foundation-human');
  assert.equal(saved.receipt.scope_id, 'client-http-scope');
  const retry = await api.request(command); assert.equal(retry.request_id, saved.request_id);
  assert.equal(retry.data.scope_id, saved.data.scope_id); assert.notEqual(retry.correlation_id, saved.correlation_id);
  const next = api.command('/test-command', {target: 'another-scope', expectedHead: 0, payload: {scope_id: 'another-scope'}});
  assert.notEqual(next.body.request_id, command.body.request_id);
  shell.close();
  const initialKo = await startShell(root, {api, events, initialLocale: 'ko'});
  assert.equal(root.documentElement.lang, 'ko'); initialKo.close();
  console.log('HTTP-fed modules, locale/control identity and trusted command path passed.');
} finally { await rm(directory, {recursive: true, force: true}); }
