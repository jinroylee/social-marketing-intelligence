import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createFreshness} from '../../src/smi_review/static/client/freshness.mjs';
import {BASE, clock, deferred, flush, governed, envelope} from './fixtures.mjs';

function setup(read, options = {}) {
  const time = clock(), events = new EventTarget();
  let shown = null;
  const reasons = [], human = {draft: 'Original 원문', selectedId: 'saved-record'};
  const factory = createFreshness({clock: time, timers: time, events, ...options});
  const view = factory.open({key: 'record-a', read, show: data => { shown = data; }, withhold: outcome => { shown = null; reasons.push(outcome.reason); }});
  return {factory, view, time, events, human, reasons, get shown() { return shown; }};
}

test('deadline clears rendered values despite failed revalidation and preserves human context', async () => {
  let calls = 0;
  const s = setup(() => ++calls === 1 ? governed() : envelope({kind: 'error'}));
  await s.view.refresh();
  assert.equal(s.shown.caption, 'governed-text');
  await s.time.tick(29_999); assert.ok(s.shown);
  await s.time.tick(1); assert.equal(s.shown, null);
  assert.deepEqual(s.human, {draft: 'Original 원문', selectedId: 'saved-record'});
  assert.ok(s.reasons.includes('expired')); s.factory.close();
});
test('earlier actual expiry wins over poll interval', async () => {
  const s = setup(() => governed(BASE, BASE + 500));
  await s.view.refresh(); await s.time.tick(499); assert.ok(s.shown);
  await s.time.tick(1); assert.equal(s.shown, null); s.factory.close();
});
test('healthy slower reads coalesce instead of being aborted by the timer', async () => {
  const response = deferred(); let calls = 0, signal;
  const s = setup(input => { calls++; signal = input.signal; return response.promise; }, {intervalMs: 1000});
  const read = s.view.refresh(); await flush(); await s.time.tick(1500);
  assert.equal(calls, 1); assert.equal(signal.aborted, false);
  response.resolve(governed(BASE + 1500, BASE + 31_500)); await read;
  assert.ok(s.shown); s.factory.close();
});
test('delayed responses cannot acquire a fresh maximum-age allowance', async () => {
  const response = deferred(); let calls = 0;
  const s = setup(() => ++calls === 1 ? response.promise : envelope({kind: 'error'}), {intervalMs: 30_000});
  const read = s.view.refresh(); await flush(); await s.time.tick(25_000);
  response.resolve(governed(BASE + 25_000, BASE + 55_000)); await read;
  assert.ok(s.shown); await s.time.tick(5000); assert.equal(s.shown, null); s.factory.close();
});
test('old checked time cannot grant a lease even with a future deadline', async () => {
  const s = setup(() => governed(BASE - 60_000, BASE + 60_000));
  await s.view.refresh(); assert.equal(s.shown, null); s.factory.close();
});
test('backward wall changes never extend a monotonic deadline', async () => {
  const s = setup(() => governed()); await s.view.refresh(); s.time.rollback(60_000);
  await s.time.tick(30_000); assert.equal(s.shown, null); s.factory.close();
});
for (const change of [
  {frontier: null}, {frontier: []}, {frontier: {}}, {display_valid_until: null},
  {display_valid_until: 'bad'}, {checked_at: '2026-02-30T00:00:00Z'},
  {checked_at: new Date(BASE + 1000).toISOString()}, {content_state: 'unknown'},
]) test(`invalid governed metadata withholds: ${JSON.stringify(change)}`, async () => {
  const s = setup(() => ({...governed(), ...change})); await s.view.refresh();
  assert.equal(s.shown, null); assert.equal(s.view.state.available, false); s.factory.close();
});
test('a newer tombstone defeats an earlier completion, even across pending reads', async () => {
  const first = deferred(), second = deferred(); let calls = 0;
  const s = setup(() => ++calls === 1 ? first.promise : second.promise);
  const a = s.view.refresh(); await flush(); s.view.invalidate(); const b = s.view.refresh(); await flush();
  second.resolve(envelope({content_state: 'withheld'})); await b;
  first.resolve(governed()); await a;
  assert.equal(s.shown, null); assert.ok(s.reasons.includes('withheld')); s.factory.close();
});
test('invalidation clears immediately and older values cannot replace a new successful read', async () => {
  const pending = deferred(); let calls = 0;
  const s = setup(() => ++calls === 1 ? pending.promise : governed(BASE, BASE + 30_000, {caption: 'current'}));
  const old = s.view.refresh(); await flush(); s.view.invalidate(); assert.equal(s.shown, null);
  await s.view.refresh(); assert.equal(s.shown.caption, 'current'); pending.resolve(governed()); await old;
  assert.equal(s.shown.caption, 'current'); s.factory.close();
});
test('focus, navigation, explicit and timer triggers use the real read port', async () => {
  const triggers = [];
  const s = setup(input => { triggers.push(input.reason); return governed(); });
  await s.view.refresh(); s.events.dispatchEvent(new Event('focus')); await flush();
  s.events.dispatchEvent(new Event('smi:navigation')); await flush(); await s.time.tick(15_000);
  assert.deepEqual(triggers.slice(0, 4), ['explicit', 'focus', 'navigation', 'timer']); s.factory.close();
});
test('pending work is finite; key changes and close ignore completions and dispose timers', async () => {
  const pending = [];
  const s = setup(() => { const d = deferred(); pending.push(d); return d.promise; });
  const first = s.view.refresh(); await flush(); const second = s.view.setKey('record-b'); await flush();
  for (let i = 0; i < 20; i++) { s.view.invalidate(); s.view.refresh(); }
  assert.equal(pending.length, 2); assert.equal(s.view.state.pending, 2);
  s.factory.close(); assert.equal(s.time.timers, 0);
  pending.forEach(d => d.resolve(governed())); await Promise.all([first, second]);
  s.events.dispatchEvent(new Event('focus')); await flush(); assert.equal(pending.length, 2);
  assert.equal(s.shown, null); assert.throws(() => s.factory.open({key: 'x'}));
});
test('close before read scheduling dispatches nothing', async () => {
  let calls = 0; const s = setup(() => { calls++; return governed(); });
  const read = s.view.refresh(); s.factory.close(); await read; assert.equal(calls, 0);
});
test('source-free status remains usable through errors and backward clocks', async () => {
  let calls = 0;
  const s = setup(() => ++calls === 1 ? envelope({data: {status: 'safe'}}) : envelope({kind: 'error'}));
  await s.view.refresh(); s.time.rollback(60_000); await s.view.refresh(); await s.time.tick(60_000);
  assert.equal(s.shown.status, 'safe'); s.factory.close();
});
test('persisted page suspension clears copies and restoration resumes without disposing controls', async () => {
  let calls = 0;
  const s = setup(() => { calls++; return governed(); }); await s.view.refresh();
  s.factory.suspend(); assert.equal(s.shown, null); assert.equal(s.time.timers, 0);
  await s.time.tick(1000); assert.equal(calls, 1);
  s.events.dispatchEvent(new Event('pageshow')); await flush(); assert.equal(calls, 2);
  assert.ok(s.shown); s.factory.close();
});

test('locale changes do not renew a display allowance or lose safe selection/drafts', async () => {
  const {createI18n} = await import('../../src/smi_review/static/client/i18n.mjs');
  const i18n = createI18n(), time = clock();
  const form = {draft: 'Original 원문', recordId: 'record-a'};
  const display = {caption: '', status: ''};
  const manager = createFreshness({clock: time, timers: time, events: null, intervalMs: 30_000});
  const view = manager.open({key: form.recordId, read: () => governed(BASE, BASE + 1000),
    show: data => { display.caption = data.caption; },
    withhold: () => { display.caption = ''; display.status = i18n.t('status.withheld'); }});
  await view.refresh(); await time.tick(900); i18n.set('ko');
  await time.tick(100); assert.equal(display.caption, ''); assert.equal(display.status, i18n.t('status.withheld'));
  assert.deepEqual(form, {draft: 'Original 원문', recordId: 'record-a'}); manager.close();
});

// S18-R2-C1: `shorten(envelope)` lets the metadata of an applied page only shorten the lease ---------------------------------------

test('shorten: an earlier deadline of an applied page ends the lease then; a later one never makes it longer', async () => {
  // The poll runs at 60 s, so no read renews the lease in this test.
  const s = setup(() => governed(BASE, BASE + 30_000), {intervalMs: 60_000, maxAgeMs: 60_000});
  await s.view.refresh();
  s.view.shorten(governed(BASE, BASE + 60_000));
  await s.time.tick(29_999); assert.ok(s.shown, 'a later deadline does not shorten');
  await s.time.tick(1); assert.equal(s.shown, null, 'and does not extend: the lease ends at 30 s');
  assert.deepEqual(s.reasons.slice(1), ['expired']);
  s.factory.close();
  const early = setup(() => governed(BASE, BASE + 30_000), {intervalMs: 30_000});
  await early.view.refresh();
  early.view.shorten(governed(BASE, BASE + 5000));
  await early.time.tick(4999); assert.ok(early.shown);
  await early.time.tick(1); assert.equal(early.shown, null);
  assert.deepEqual(early.reasons.slice(1), ['expired']);
  assert.equal(early.view.state.pending, 0, 'the deadline starts no read');
  early.factory.close();
});

test('shorten: withheld clears with its metadata; invalid metadata and a past deadline clear at once', async () => {
  for (const [page, reason] of [[envelope({content_state: 'withheld', data: {}}), 'withheld'],
    [governed(BASE, BASE), 'invalid_metadata'], [envelope({content_state: 'governed', data: {}}), 'invalid_metadata'],
    [governed(BASE - 40_000, BASE - 10_000), 'expired']]) {
    const s = setup(() => governed(BASE, BASE + 30_000), {intervalMs: 30_000});
    await s.view.refresh();
    s.view.shorten(page);
    assert.equal(s.shown, null, reason);
    assert.deepEqual(s.reasons.slice(1), [reason], reason);
    s.factory.close();
  }
  // Near miss: with no lease (no read applied yet) a governed page changes nothing; a source-free view ignores it.
  const none = setup(() => governed());
  none.view.shorten(governed(BASE, BASE + 1000));
  assert.deepEqual(none.reasons, ['unavailable']);
  none.factory.close();
});

test('shorten during a pending read: the lease that read sets ends no later than the bounded deadline', async () => {
  const response = deferred();
  let calls = 0;
  const s = setup(() => (++calls === 1 ? governed(BASE, BASE + 30_000) : response.promise), {intervalMs: 30_000});
  await s.view.refresh();
  await s.time.tick(10_000);
  const read = s.view.refresh(); await flush();
  s.view.shorten(governed(BASE + 10_000, BASE + 13_000));
  await s.time.tick(1000);
  response.resolve(governed(BASE + 11_000, BASE + 41_000)); await read;
  assert.ok(s.shown);
  await s.time.tick(1999); assert.ok(s.shown, '1 ms before the bounded deadline');
  await s.time.tick(1); assert.equal(s.shown, null, 'the read that was pending did not remove the earlier deadline');
  s.factory.close();
  // Near miss: a read that starts after the bound covers it (the replay read that page again), so its lease is its own.
  const after = setup(() => governed(after.time.wall(), after.time.wall() + 30_000), {intervalMs: 60_000, maxAgeMs: 60_000});
  await after.view.refresh();
  after.view.shorten(governed(BASE, BASE + 5000));
  await after.time.tick(1000);
  await after.view.refresh();
  await after.time.tick(29_000); assert.ok(after.shown, 'the new lease ends at 31 s');
  await after.time.tick(1000); assert.equal(after.shown, null);
  after.factory.close();
});
