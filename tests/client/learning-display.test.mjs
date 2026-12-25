/** S30 AC15: the P1 display schema over the real catalogs (E127, E128, E129). The wire leaves come from the one recording. */
import assert from 'node:assert/strict';
import {test} from 'node:test';

import {catalogs} from '../../src/smi_review/static/client/catalogs.mjs';
import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import {LEARNING_DISPLAY, LEARNING_MAPS, learningDisplay, planFact, reasonText} from '../../src/smi_review/static/client/learning-display.mjs';
import {RECORDED} from './learning-values.mjs';

const MARKER = {state: 'unreadable', code: 'learning_value_unreadable'};
const LOCALES = ['en', 'ko'];
const learningTexts = locale => new Set(Object.entries(catalogs[locale]).filter(([key]) => key.startsWith('learning.')).map(([, value]) => value));
/** Codes that are also ordinary words of a catalog text of their own map: "Note recorded." (`recorded`), "Plan saved as proposed."
 * (`proposed`), "Packet exported." (`exported`) and "Post text" (the source field `text`). */
const ORDINARY = new Set(['recorded', 'text', 'proposed', 'exported']);

test('E127: each code of each map has its EN and KO catalog text, never the code itself and never a code token', () => {
  for (const locale of LOCALES) {
    const tr = createI18n(undefined, locale);
    for (const [name, map] of Object.entries(LEARNING_MAPS)) {
      assert.ok(Object.keys(map).length > 0, name);
      for (const [code, text] of Object.entries(map)) {
        const shown = text(tr);
        assert.ok(typeof shown === 'string' && shown.length > 0 && !shown.startsWith('learning.'), `${locale} ${name}.${code}`);
        assert.notEqual(shown, code, `${locale} ${name}.${code}`);
        if (code.includes('_') || !ORDINARY.has(code)) assert.ok(!new RegExp(`(^|[^\\w])${code}([^\\w]|$)`).test(shown), `${locale} ${name}.${code}: ${shown}`);
      }
    }
  }
});

test('E128: an unknown reason, label and quality show the unknown texts and never the raw code', () => {
  for (const locale of LOCALES) {
    const tr = createI18n(undefined, locale);
    assert.equal(reasonText('future_reason')(tr), catalogs[locale]['learning.reason.unknown']);
    const label = learningDisplay(LEARNING_DISPLAY.packet.fields.review_items.item.fields.label, 'excellent');
    const quality = learningDisplay(LEARNING_DISPLAY.packet.fields.quality.fields.technical, 'passed');
    for (const shown of [label, quality]) {
      assert.equal(shown.text(tr), catalogs[locale]['learning.code.unknown']);
      assert.ok(!shown.text(tr).includes('excellent') && !shown.text(tr).includes('passed'));
    }
  }
});

/** Each leaf path below a schema kind: `a.b` for a record field, `a[]` for a list item. */
function schemaLeaves(kind, path, out) {
  if (kind.kind === 'record') for (const [key, field] of Object.entries(kind.fields)) schemaLeaves(field, path ? `${path}.${key}` : key, out);
  else if (kind.kind === 'list') schemaLeaves(kind.item, `${path}[]`, out);
  else out.set(path, kind);
  return out;
}
/** Each leaf path of a wire value; an empty list gives `a[]?`, which stands for each schema path below `a[]`. */
function wireLeaves(value, path, out) {
  if (Array.isArray(value)) {
    if (!value.length) out.add(`${path}[]?`);
    for (const item of value) wireLeaves(item, `${path}[]`, out);
  } else if (value !== null && typeof value === 'object' && value.state !== 'unreadable') {
    for (const [key, item] of Object.entries(value)) wireLeaves(item, path ? `${path}.${key}` : key, out);
  } else out.add(path);
  return out;
}
const WIRE = {
  campaign: [RECORDED.campaign.data, RECORDED.campaignAfter.data],
  plan: RECORDED.plans.data.plans,
  note: [...RECORDED.notes.data.notes, ...RECORDED.notesWithdrawn.data.notes],
  packetSummary: RECORDED.packets.data.packets,
  packet: [RECORDED.packet.data, RECORDED.packetPending.data],
  receipt: [RECORDED.planProposed.data, RECORDED.noteRecorded.data, RECORDED.packetExported.data],
  error: [RECORDED.planVersionConflict.error],
  campaignRow: RECORDED.campaignsList.data.campaigns,
};

test('E129: the schema leaves equal the wire leaves of the recording, and each leaf shows null, the marker and a wrong type as catalog text', () => {
  // E135: each walk below covers the exact recorded lists, never an empty one.
  assert.deepEqual(Object.fromEntries(Object.entries(WIRE).map(([root, values]) => [root, values.length])),
    {campaign: 2, plan: 2, note: 4, packetSummary: 1, packet: 2, receipt: 3, error: 1, campaignRow: 1});
  assert.deepEqual(WIRE.packet.map(value => value.sources.map(source => source.texts.length)), [[3, 2], [3, 2]]);
  for (const [root, values] of Object.entries(WIRE)) {
    const schema = schemaLeaves(LEARNING_DISPLAY[root], '', new Map());
    const wire = new Set();
    for (const value of values) wireLeaves(root === 'error' ? {reason: value.reason} : value, '', wire);
    const covered = path => wire.has(path) || [...wire].some(item => item.endsWith('[]?') && path.startsWith(item.slice(0, -1)));
    // A null list or record on the wire (the `review_items` of a pending packet) stands for each schema leaf below it.
    const below = path => [...schema.keys()].some(item => item.startsWith(`${path}[]`) || item.startsWith(`${path}.`));
    const known = path => (path.endsWith('[]?') ? below(path.slice(0, -3)) : schema.has(path) || below(path));
    for (const path of wire) assert.ok(known(path), `${root}: wire leaf ${path} has no schema leaf`);
    // Leaves that the recording does not reach with a value: a receipt holds the ID of its own command only.
    for (const path of schema.keys()) assert.ok(covered(path) || root === 'receipt', `${root}: schema leaf ${path} is not on the wire`);
    for (const locale of LOCALES) {
      const tr = createI18n(undefined, locale), texts = learningTexts(locale);
      for (const [path, kind] of schema) {
        const wrong = ['id', 'text', 'code', 'time'].includes(kind.leaf) ? {} : 'text';
        for (const value of [null, MARKER, wrong]) {
          const shown = learningDisplay(kind, value).text(tr);
          assert.ok(texts.has(shown), `${locale} ${root}.${path} ${JSON.stringify(value)}: ${shown}`);
        }
      }
    }
  }
});

test('E129: each text and ID leaf shows a number, a flag and an object as the unreadable text, and a string of digits as it is', () => {
  const leaves = Object.entries(LEARNING_DISPLAY).flatMap(([root, kind]) => [...schemaLeaves(kind, '', new Map())]
    .filter(([, leaf]) => leaf.leaf === 'id' || leaf.leaf === 'text').map(([path, leaf]) => [`${root}.${path}`, leaf]));
  assert.equal(leaves.length, 64);
  for (const locale of LOCALES) {
    const tr = createI18n(undefined, locale);
    for (const [path, kind] of leaves) {
      for (const value of [999, true, {}]) {
        assert.equal(learningDisplay(kind, value).text(tr), catalogs[locale]['learning.value.unreadable'], `${locale} ${path} ${JSON.stringify(value)}`);
      }
      assert.equal(learningDisplay(kind, '999').text(tr), '999', `${locale} ${path}`);
    }
    assert.equal(planFact(999).text(tr), catalogs[locale]['learning.value.unreadable']);
  }
});

test('P37: a plan fact shows null and the empty text as learning.value.unknown and the marker as learning.value.unreadable', () => {
  const tr = createI18n(undefined, 'en');
  assert.equal(planFact(null).text(tr), 'Unknown');
  assert.equal(planFact('').text(tr), 'Unknown');
  assert.equal(planFact(MARKER).text(tr), 'This stored value cannot be read.');
  assert.equal(planFact('Shopify export').text(tr), 'Shopify export');
});
