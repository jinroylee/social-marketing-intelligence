/** S26 gate fix 2 (S26-GF5): the client text of each `COST_CODES` value is in the namespace `spending.code.*` (AC15, E56, E126, E97),
 * and `spending-display.mjs` exports the guard reason map `GUARD_REASONS` (AC15 G17, E60, E127). */
import assert from 'node:assert/strict';
import {test} from 'node:test';

import {catalogs} from '../../src/smi_review/static/client/catalogs.mjs';
import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import * as display from '../../src/smi_review/static/client/spending-display.mjs';
import {RECORDED} from './spending-values.mjs';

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

test('S26 post-review fix: the commercial charge of a synthetic operation shows No; null and the unreadable marker keep their texts', () => {
  const actuals = display.SPENDING_DISPLAY.operation.fields.actuals.fields;
  const marker = {state: 'unreadable', code: 'spending_value_unreadable'};
  assert.equal(RECORDED.operationSettled.data.actuals.commercial_charge, false);
  assert.equal(RECORDED.operationProvider.data.actuals.commercial_charge, null);
  for (const [locale, no, notVerified, unreadable] of [['en', 'No', 'Not verified', 'The stored value cannot be read'],
    ['ko', '아니요', '확인되지 않음', '저장된 값을 읽을 수 없습니다']]) {
    const shown = value => display.spendingDisplay(actuals.commercial_charge, value).text(createI18n(undefined, locale));
    assert.deepEqual([RECORDED.operationSettled.data.actuals.commercial_charge, null, marker].map(shown), [no, notVerified, unreadable], locale);
  }
});

test('S26 post-review fix: each boolean of each recorded S1 read has a yes or no leaf', () => {
  const wrong = [];
  let booleans = 0;
  const walk = (kind, value, path) => {
    if (Array.isArray(value)) value.forEach(item => walk(kind.item, item, `${path}[]`));
    else if (value !== null && typeof value === 'object' && value.state !== 'unreadable') {
      for (const [key, item] of Object.entries(value)) walk(kind.fields[key], item, `${path}.${key}`);
    } else if (typeof value === 'boolean') {
      booleans += 1;
      if (kind.leaf !== 'flag') wrong.push(path);
    }
  };
  for (const [name, root] of Object.entries({overview: 'overview', overviewViewer: 'overview', operationsFirst: 'operations', operationSettled: 'operation',
    operationReconciled: 'operation', operationDeclared: 'operation', operationProvider: 'operation', operationForecast: 'operation',
    operationRefused: 'operation', task: 'task'})) walk(display.SPENDING_DISPLAY[root], RECORDED[name].data, name);
  assert.ok(booleans > 0);
  assert.deepEqual(wrong, []);
});
