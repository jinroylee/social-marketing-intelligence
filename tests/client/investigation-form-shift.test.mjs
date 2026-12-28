/** S24 AC14, E95: the profile `semantic_shift` of the M2 model checker (targets W1, W2, A1 and A3) and its mutation S-M6. */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {test} from 'node:test';
import {ALPHABET, PROFILES, SHIFT_MUTATIONS, checkInvestigation} from './investigation-form-check.mjs';
import * as form from '../../src/smi_review/static/client/investigation-form.mjs';

// A mutant loads from a `data:` URL, so its one relative import names the registry module by its file URL.
const REGISTRY = new URL('../../src/smi_review/static/client/registry.mjs', import.meta.url).href;
const SOURCE = readFileSync(new URL('../../src/smi_review/static/client/investigation-form.mjs', import.meta.url), 'utf8')
  .replace("from './registry.mjs'", `from '${REGISTRY}'`);
const ORACLES = ['R1', 'R2', 'R3', 'R4', 'R5', 'R6', 'R7', 'R8', 'R9', 'R10', 'R11', 'R12', 'offers', 'no-stuck', 'never-returns', 'stays'];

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

// R12 of S22 as it was before S24. T13 adds `semantic_shift` to the ID grammar of the checker for each profile, so the checker no longer
// sees a semantic shift key in a world that has no semantic shift alert. This literal keeps the older rule for the default profile.
const S22_ID_TEXT = /^(?:(?:window:|alert:(?:volume|controversy):)?[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}|[a-z][a-z0-9_]{0,79})$/;

/** The keys and strings of a state that the S22 grammar refuses. */
function outsideS22(value) {
  if (typeof value === 'string') return S22_ID_TEXT.test(value) ? [] : [value];
  if (value === null || typeof value !== 'object') return [];
  return Object.keys(value).filter(key => !S22_ID_TEXT.test(key) && !/^\d+$/.test(key)).concat(Object.values(value).flatMap(outsideS22));
}

/** Run the checker and give each key and string outside the S22 grammar in all the states that the reducer returns. */
function strays(options) {
  const found = new Set(), checked = new WeakSet();
  const reduceInvestigation = (state, event) => {
    const result = form.reduceInvestigation(state, event);
    if (!checked.has(result.state)) {
      checked.add(result.state);
      for (const text of outsideS22(result.state)) found.add(text);
    }
    return result;
  };
  const report = checkInvestigation({...form, reduceInvestigation}, options);
  return {found: [...found], report};
}

test('S24 AC14, T13: no state of the default profile holds a semantic shift key', () => {
  const {found, report} = strays({targets: PROFILES.default});
  assert.deepEqual(found, []);
  assert.deepEqual(report.violations, {});
  assert.equal(report.exhausted, true);
  assert.ok(report.states > 100_000, String(report.states));
  // The control: the same scan sees the key of the alert `a3` in the profile that has it.
  assert.deepEqual(strays({targets: PROFILES.semantic_shift, depth: 2}).found, [PROFILES.semantic_shift[3]]);
});
