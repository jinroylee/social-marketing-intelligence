/** S30 AC16 R4 and R5 on the screen (findings C1 and C2): the bounded check of the reads and receipts, and one mutation for each. */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {test} from 'node:test';
import {EVENTS, checkScreen} from './learning-screen-check.mjs';

const MODULE = new URL('../../src/smi_review/static/client/learning.mjs', import.meta.url);
// A mutant loads from a `data:` URL, so each relative import names its module by the file URL.
const SOURCE = readFileSync(MODULE, 'utf8').replace(/from '\.\/([a-z-]+\.mjs)'/g, (_, name) => `from '${new URL(name, MODULE).href}'`);

test('E102, E124, E195: each order of reads and receipts to depth 4 shows the applied read and reads the list again', async () => {
  const report = await checkScreen();
  console.log(`screen profile: ${report.runs} runs, ${report.seconds.toFixed(1)} s`);
  assert.deepEqual(report.violations, {});
  assert.deepEqual(report.seen, [...EVENTS].sort());
  assert.ok(report.runs > 1_000, String(report.runs));
});

/** `[ID, rule, old text, new text]`: SM1 and SM2 show an LR1 read that the reducer refused (C1), SM3 drops the list read after an older pending read (C2). */
const MUTATIONS = [
  ['SM1', 'R5', 'if (applied(campaign, seq)) Object.assign(main', 'Object.assign(main'],
  ['SM2', 'R5', 'if (applied(campaign, main.seq)) Object.assign(main', 'Object.assign(main'],
  ['SM3', 'R4', "if (handle.state.generation === generation) older.then(() => handle.refresh('explicit'));", ''],
];

test('AC17: each screen mutation fails the check', async () => {
  for (const [id, rule, from, to] of MUTATIONS) {
    assert.equal(SOURCE.split(from).length, 2, `${id}: the text to change occurs one time`);
    const {mountLearning} = await import('data:text/javascript;base64,' + Buffer.from(SOURCE.replace(from, to)).toString('base64'));
    const report = await checkScreen({mount: mountLearning, firstOnly: true});
    assert.deepEqual(Object.keys(report.violations), [rule], `${id}: ${JSON.stringify(report.paths)}`);
    if (process.env.S30_SHOW_MUTATIONS) console.log(id, rule, report.paths);
  }
});
