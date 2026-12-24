/** S26 gate fix 2 (S26-GF5): the client text of each `COST_CODES` value is in the namespace `spending.code.*` (AC15, E56, E126, E97),
 * and `spending-display.mjs` exports the guard reason map `GUARD_REASONS` (AC15 G17, E60, E127). */
import assert from 'node:assert/strict';
import {test} from 'node:test';

import {catalogs} from '../../src/smi_review/static/client/catalogs.mjs';
import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import * as display from '../../src/smi_review/static/client/spending-display.mjs';

const keys = (locale, prefix) => Object.keys(catalogs[locale]).filter(key => key.startsWith(prefix)).sort();

test('S26-GF5: each COST_CODES text is a spending.code.* key in EN and KO; no spending.costCode.* key stays', () => {
  for (const locale of ['en', 'ko']) {
    assert.deepEqual(keys(locale, 'spending.costCode.'), [], locale);
  }
  const english = keys('en', 'spending.code.');
  assert.ok(english.length > 0);
  assert.deepEqual(keys('ko', 'spending.code.'), english);
  assert.deepEqual(Object.keys(display.SPENDING_MAPS.code).sort(), english.map(key => key.slice('spending.code.'.length)));
  assert.equal(display.SPENDING_MAPS.costCode, undefined);
});

test('E126: an entry reason that is a cost code shows its spending.code.* text; other text shows as stored', () => {
  const code = 'synthetic_service_bound_violated';
  for (const locale of ['en', 'ko']) {
    const tr = createI18n(catalogs, locale);
    const shown = display.spendingDisplayAt(display.SPENDING_DISPLAY.operation, {entries: [{kind: 'unknown', reason: code}]}, ['entries']).text(tr);
    assert.ok(catalogs[locale]['spending.code.' + code], locale);
    assert.ok(shown.includes(catalogs[locale]['spending.code.' + code]), `${locale}: ${shown}`);
    assert.ok(!shown.includes(code), shown);
  }
});

test('G17: GUARD_REASONS is exported and is the map SPENDING_MAPS.guardReason (one list)', () => {
  assert.ok(display.GUARD_REASONS, 'GUARD_REASONS is not exported');
  assert.equal(display.GUARD_REASONS, display.SPENDING_MAPS.guardReason);
  assert.deepEqual(Object.keys(display.GUARD_REASONS).sort(), keys('en', 'spending.guardReason.').map(key => key.slice('spending.guardReason.'.length)));
  assert.ok(Object.isFrozen(display.GUARD_REASONS));
});

test('E164 (S26-GF4): each trusted operation shows its catalog text in EN and KO; the text may name the CLI command and differs from the code', () => {
  const operations = Object.keys(display.SPENDING_MAPS.trustedOperation);
  assert.ok(operations.length > 0);
  for (const locale of ['en', 'ko']) {
    const tr = createI18n(catalogs, locale);
    for (const code of operations) {
      const shown = display.spendingDisplay(display.SPENDING_DISPLAY.overview.fields.trusted_operations, [code]).text(tr);
      assert.ok(shown.includes(catalogs[locale]['spending.trustedOperation.' + code]), `${locale} ${code}: ${shown}`);
      assert.notEqual(shown, code);
    }
  }
});
