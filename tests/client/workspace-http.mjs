/** Launched by tests/test_workspace_http.py: real bundled modules, real loopback reads, revocation on revalidation. */
import assert from 'node:assert/strict';
import {mkdtemp, writeFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {pathToFileURL} from 'node:url';
import {createInterface} from 'node:readline';
import path from 'node:path';
import {createDocument, location} from './dom.mjs';

const [origin, campaignId, candidateId, revokedObservation] = process.argv.slice(2);
const directory = await mkdtemp(path.join(tmpdir(), 'smi-workspace-http-'));
const lines = createInterface({input: process.stdin})[Symbol.asyncIterator]();
const settle = async () => { for (let i = 0; i < 50; i++) await new Promise(resolve => setTimeout(resolve, 20)); };
try {
  for (const name of ['api', 'catalogs', 'i18n', 'freshness', 'shell', 'registry', 'workspace']) {
    const response = await fetch(`${origin}/static/client/${name}.mjs`);
    assert.equal(response.status, 200); assert.equal(response.headers.get('cache-control'), 'no-store');
    await writeFile(path.join(directory, `${name}.mjs`), await response.text());
  }
  const {createApi} = await import(pathToFileURL(path.join(directory, 'api.mjs')));
  const {startShell} = await import(pathToFileURL(path.join(directory, 'shell.mjs')));
  const {mountWorkspace} = await import(pathToFileURL(path.join(directory, 'workspace.mjs')));
  const page = await fetch(`${origin}/`);
  const html = await page.text();
  assert.equal(page.status, 200);
  for (const marker of ['data-workspace-index', 'data-workspace-detail', 'data-evidence-inspector', 'data-locale-status']) assert.ok(html.includes(marker), marker);
  assert.ok(!html.includes('Loaded evidence'));
  const root = createDocument(['data-client-status', 'data-locale-status', 'data-workspace-index', 'data-workspace-detail', 'data-evidence-inspector', 'data-inspector-empty']);
  let csrf = null;
  const transport = (url, options) => fetch(url, {...options, headers: {...options.headers, Origin: origin}});
  const api = createApi({origin, fetch: transport, csrf: () => csrf});
  const place = location(`${origin}/?campaign=${campaignId}&candidate=${candidateId}`), events = new EventTarget();
  const shell = await startShell(root, {api, events, location: place, history: place.history, pathname: '/'});
  assert.equal(shell.available, true);
  const workspace = mountWorkspace({document: root, api, translator: shell.locale, freshness: shell.freshness, location: place, history: place.history, events});
  await settle();
  assert.ok(root.querySelector('[data-campaign-list]').textContent.length > 0);
  assert.ok(root.querySelector(`[data-candidate-id="${candidateId}"]`));
  const inspector = root.querySelector('[data-evidence-inspector]');
  assert.ok(['available', 'review_required'].includes(inspector.getAttribute('data-view-state')), inspector.getAttribute('data-view-state'));
  const revoked = inspector.querySelectorAll(`[data-observed-observation="${revokedObservation}"]`);
  assert.ok(revoked.length > 0);
  const values = revoked.map(node => node.querySelector('[data-field]').textContent).filter(Boolean);
  console.log('READY');
  assert.equal((await lines.next()).value, 'REVOKED');
  await workspace.view.refresh('explicit');
  await settle();
  assert.equal(inspector.querySelectorAll(`[data-observed-observation="${revokedObservation}"]`).length, 0);
  for (const value of values) assert.ok(!inspector.textContent.includes(value), value);
  assert.ok(['partial', 'restricted'].includes(inspector.getAttribute('data-view-state')), inspector.getAttribute('data-view-state'));
  workspace.close(); shell.close();
  console.log('Workspace modules, real reads and revocation on revalidation passed.');
} finally { await rm(directory, {recursive: true, force: true}); process.stdin.destroy(); }
