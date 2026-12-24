/** S26-GF1 (AC16 e16, rows C5 and C6, E162): an applied read in which the stored digest of the selected definition changed replaces an F5
 * of row C6 with the "digest changed" notice and row C5, and the draft stays. The checker has a positive oracle for the rule and M26 fails it. */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {test} from 'node:test';
import {checkSpending} from './spending-form-check.mjs';
import * as form from '../../src/smi_review/static/client/spending-form.mjs';

const REGISTRY = new URL('../../src/smi_review/static/client/registry.mjs', import.meta.url).href;
const SOURCE = readFileSync(new URL('../../src/smi_review/static/client/spending-form.mjs', import.meta.url), 'utf8')
  .replace("from './registry.mjs'", `from '${REGISTRY}'`);
const {reduceSpending, initialSpending, offers, controlRow, spendingRead, CHANGED_READ} = form;

const DIGEST_A = 'a'.repeat(64), DIGEST_A2 = 'c'.repeat(64), DIGEST_B = 'b'.repeat(64);
/** One SR1 body in the shape of the real read: `alpha` with `digestA`, `beta` configured. */
const sr1 = (digestA, stateA = 'not_configured') => ({spending_operator: true, definitions: [
  {definition: 'alpha', definition_digest: digestA, state: stateA, can_configure: stateA === 'not_configured'},
  {definition: 'beta', definition_digest: DIGEST_B, state: 'configured', can_configure: false}]});

/** Apply events in order; each step must keep the given state when it returns no change. */
function run(events) {
  let state = initialSpending();
  for (const event of events) state = reduceSpending(state, event).state;
  return state;
}

/** The tab selects `alpha`, sends, and gets the 409 of `reason`; then the server read shows `digest` for `alpha`. */
function conflictThenRead(reason, digest) {
  const before = run([
    {type: 'readStarted'}, {type: 'loaded', seq: 1, read: spendingRead(sr1(DIGEST_A))},
    {type: 'select', definition: 'alpha'}, {type: 'submit', requestId: 'r1'},
    {type: 'conflict', reason, currentDigest: null, requestId: 'r1'}]);
  const after = run([
    {type: 'readStarted'}, {type: 'loaded', seq: 1, read: spendingRead(sr1(DIGEST_A))},
    {type: 'select', definition: 'alpha'}, {type: 'submit', requestId: 'r1'},
    {type: 'conflict', reason, currentDigest: null, requestId: 'r1'},
    {type: 'readStarted'}, {type: 'loaded', seq: 2, read: spendingRead(sr1(digest, 'differs'))}]);
  return {before, after};
}

for (const reason of ['cost_scope_conflict', 'cost_scope_request_conflict']) {
  test(`E162, S26-GF1: a read with a changed digest after the 409 ${reason} gives row C5 with acceptCurrent, and the draft stays`, () => {
    const {before, after} = conflictThenRead(reason, DIGEST_A2);
    assert.equal(controlRow(before), 'C6');
    assert.deepEqual(before.conflict, {reason, current_digest: null});
    assert.equal(controlRow(after), 'C5');
    assert.deepEqual(after.conflict, {reason: CHANGED_READ, current_digest: DIGEST_A2});
    assert.deepEqual(after.selected, {definition: 'alpha', definition_digest: DIGEST_A}, 'the draft stays');
    assert.deepEqual(offers(after), {select: true, clearSelection: true, acceptCurrent: true, submit: false, resend: false, discardUncertain: false});
    const accepted = reduceSpending(after, {type: 'acceptCurrent'});
    assert.deepEqual(accepted.effects, [], 'acceptCurrent sends nothing (R10)');
    assert.deepEqual(accepted.state.selected, {definition: 'alpha', definition_digest: DIGEST_A2});
    assert.equal(accepted.state.conflict, null);
  });

  test(`E162 control, S26-GF1: a read with the same digest after the 409 ${reason} keeps F5 and row C6`, () => {
    const {after} = conflictThenRead(reason, DIGEST_A);
    assert.equal(controlRow(after), 'C6');
    assert.deepEqual(after.conflict, {reason, current_digest: null});
    assert.equal(offers(after).acceptCurrent, false);
  });
}

test('E162 control, S26-GF1: an F5 of cost_definition_changed (row C5) stays as it is after a read with another digest', () => {
  const state = run([
    {type: 'readStarted'}, {type: 'loaded', seq: 1, read: spendingRead(sr1(DIGEST_A))},
    {type: 'select', definition: 'alpha'}, {type: 'submit', requestId: 'r1'},
    {type: 'conflict', reason: 'cost_definition_changed', currentDigest: DIGEST_A2, requestId: 'r1'},
    {type: 'readStarted'}, {type: 'loaded', seq: 2, read: spendingRead(sr1('d'.repeat(64)))}]);
  assert.equal(controlRow(state), 'C5');
  assert.deepEqual(state.conflict, {reason: 'cost_definition_changed', current_digest: DIGEST_A2});
});

test('AC17, S26-GF1: the default profile reaches the rule through the positive oracle and finds no broken rule', () => {
  const report = checkSpending(form);
  assert.deepEqual(report.violations, {});
  assert.ok(report.rules.includes('S26-GF1'), 'a transition exercised the S26-GF1 rule');
  assert.equal(report.exhausted, true);
});

test('AC17, S26-GF1: the mutation M26 (F5 of row C6 stays after a changed digest) fails the checker', async () => {
  const from = 'const changed = row !== undefined && row.digest !== state.selected.definition_digest;\n'
    + "  if (changed && (state.conflict === null || C6_REASONS.includes(state.conflict.reason))) {";
  const to = 'const changed = row !== undefined && row.digest !== state.selected.definition_digest;\n'
    + '  if (changed && state.conflict === null) {';
  assert.equal(SOURCE.split(from).length, 2, 'M26: the text to change occurs one time');
  const mutated = await import('data:text/javascript;base64,' + Buffer.from(SOURCE.replace(from, to)).toString('base64'));
  const report = checkSpending(mutated, {firstOnly: true});
  assert.deepEqual(Object.keys(report.violations), ['S26-GF1: R5, e12-e14, e16 (F5) differs after loaded(newer)']);
});
