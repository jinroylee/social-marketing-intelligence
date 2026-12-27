/** S22 AC12, E87 and E90: the model checker of the command and selection reducer, its default profile and its 55 mutations. */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {test} from 'node:test';
import {ALPHABET, MUTATIONS, ORDERS, PROFILES, SHIFT_MUTATIONS, checkInvestigation} from './investigation-form-check.mjs';
import * as form from '../../src/smi_review/static/client/investigation-form.mjs';

// A mutant loads from a `data:` URL, so its one relative import names the registry module by its file URL.
const REGISTRY = new URL('../../src/smi_review/static/client/registry.mjs', import.meta.url).href;
const SOURCE = readFileSync(new URL('../../src/smi_review/static/client/investigation-form.mjs', import.meta.url), 'utf8')
  .replace("from './registry.mjs'", `from '${REGISTRY}'`);
const ORACLES = ['R1', 'R2', 'R3', 'R4', 'R5', 'R6', 'R7', 'R8', 'R9', 'R10', 'R11', 'R12', 'offers', 'no-stuck', 'never-returns', 'stays'];

test('E90, E87: the default profile is exhausted to depth 8 within 3,000,000 transitions with no broken rule', () => {
  const report = checkInvestigation(form);
  assert.deepEqual(report.violations, {});
  assert.equal(report.exhausted, true);
  assert.ok(report.depth >= 8, String(report.depth));
  assert.ok(report.transitions <= 3_000_000, String(report.transitions));
  assert.ok(report.states > 100_000, String(report.states));
  assert.equal(typeof report.seconds, 'number');
  assert.deepEqual(ALPHABET.filter(name => !report.seen.includes(name)), []);
  assert.deepEqual(ORACLES.filter(name => !report.rules.includes(name)), []);
  for (const [row, {states}] of Object.entries(report.table)) assert.ok(states > 0, `${row} is not reached`);
  console.log(JSON.stringify({states: report.states, transitions: report.transitions, depth: report.depth, exhausted: report.exhausted,
    seconds: report.seconds}));
  for (const [row, {controls, states}] of Object.entries(report.table)) console.log(`${row}: ${controls.join(', ') || 'none'} (${states} target states)`);
});

test('E90: the checker exports 55 named mutations, 12 rules, 34 fact ends and 9 offer rows, and each text occurs one time', () => {
  const count = kind => MUTATIONS.filter(mutation => mutation.kind === kind).length;
  assert.deepEqual([MUTATIONS.length, count('rule'), count('end'), count('row')], [55, 12, 34, 9]);
  assert.equal(new Set(MUTATIONS.map(mutation => mutation.name)).size, 55);
  assert.deepEqual(MUTATIONS.filter(mutation => mutation.kind === 'rule').map(mutation => mutation.name),
    ['R1', 'R2', 'R3', 'R4', 'R5', 'R6', 'R7', 'R8', 'R9', 'R10', 'R11', 'R12']);
  const ends = {F1: 2, F2: 5, F3: 3, F4: 4, F5: 2, F6: 6, F7: 4, F8: 4, F9: 4};
  for (const [fact, n] of Object.entries(ends)) {
    assert.equal(MUTATIONS.filter(mutation => mutation.kind === 'end' && mutation.name.startsWith(`${fact}:`)).length, n, fact);
  }
  assert.deepEqual(MUTATIONS.filter(mutation => mutation.kind === 'row').map(mutation => mutation.name), Array.from({length: 9}, (_, i) => `row ${i + 1}`));
  for (const {name, from} of MUTATIONS) assert.equal(SOURCE.split(from).length - 1, 1, name);
});

for (const mutation of MUTATIONS) {
  test(`E90: the mutation ${mutation.kind} "${mutation.name}" breaks the checker`, async () => {
    const mutant = await import(`data:text/javascript;base64,${Buffer.from(SOURCE.replace(mutation.from, mutation.to)).toString('base64')}`);
    const report = checkInvestigation(mutant, {firstOnly: true});
    assert.ok(Object.keys(report.violations).length >= 1, mutation.name);
  });
}

test('AC12: each fixed order runs to its end on the reducer', () => {
  assert.deepEqual(Object.keys(ORDERS).sort(), ['limit', 'removedClear', 'removedCommand', 'removedSelect', 'stale']);
  assert.deepEqual(checkInvestigation(form, {depth: 0}).violations, {});
});

test('S24 AC14, E95: the profile semantic_shift is exhausted to depth 8 within 3,000,000 transitions with no broken rule', () => {
  assert.deepEqual(PROFILES.semantic_shift.map(target => target.split(':').slice(0, -1).join(':')), ['window', 'window', 'alert:volume',
    'alert:semantic_shift']);
  const report = checkInvestigation(form, {targets: PROFILES.semantic_shift});
  assert.deepEqual(report.violations, {});
  assert.equal(report.exhausted, true);
  assert.ok(report.depth >= 8, String(report.depth));
  assert.ok(report.transitions <= 3_000_000, String(report.transitions));
  assert.ok(report.states > 100_000, String(report.states));
  assert.deepEqual(ALPHABET.filter(name => !report.seen.includes(name)), []);
  assert.deepEqual(ORACLES.filter(name => !report.rules.includes(name)), []);
  for (const [row, {states}] of Object.entries(report.table)) assert.ok(states > 0, `${row} is not reached`);
  console.log(JSON.stringify({profile: 'semantic_shift', states: report.states, transitions: report.transitions, depth: report.depth,
    exhausted: report.exhausted, seconds: report.seconds}));
});

test('S24 AC14, E95: the mutation S-M6 (the method removed from the key grammar) breaks the profile semantic_shift', async () => {
  assert.deepEqual(SHIFT_MUTATIONS.map(mutation => mutation.name), ['S-M6']);
  for (const mutation of SHIFT_MUTATIONS) {
    assert.equal(SOURCE.split(mutation.from).length - 1, 1, mutation.name);
    const mutant = await import(`data:text/javascript;base64,${Buffer.from(SOURCE.replace(mutation.from, mutation.to)).toString('base64')}`);
    const report = checkInvestigation(mutant, {firstOnly: true, targets: PROFILES.semantic_shift});
    assert.ok(Object.keys(report.violations).length >= 1, mutation.name);
  }
});
