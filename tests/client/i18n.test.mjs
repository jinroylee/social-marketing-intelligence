import {test} from 'node:test';
import assert from 'node:assert/strict';
import {catalogs} from '../../src/smi_review/static/client/catalogs.mjs';
import {createI18n, validateCatalogs} from '../../src/smi_review/static/client/i18n.mjs';
import {checkClient, referencedKeys} from '../../tools/check_client.mjs';

test('actual catalogs and all discovered production UI references are complete', async () => {
  const result = await checkClient(); assert.ok(result.keys > 30);
});
test('missing KO, placeholders, missing-both used keys and empty values fail', () => {
  const missing = structuredClone(catalogs); delete missing.ko['nav.campaigns'];
  assert.throws(() => validateCatalogs(missing));
  assert.throws(() => validateCatalogs({en: {'x.test': 'Hello {name}'}, ko: {'x.test': '안녕 {other}'}}));
  assert.throws(() => validateCatalogs(catalogs, ['future.missing']));
  assert.throws(() => validateCatalogs({en: {'x.test': 'ok'}, ko: {'x.test': ''}}));
});
test('placeholder sets permit natural repeated names and interpolation stays plain text', () => {
  const i18n = createI18n({en: {'x.test': 'Hi {name} {name}'}, ko: {'x.test': '{name} 안녕'}});
  assert.equal(i18n.t('x.test', {name: '<script>'}), 'Hi <script> <script>');
  i18n.set('ko'); assert.equal(i18n.t('x.test', {name: '원문'}), '원문 안녕');
});
test('unknown/runtime catalog errors never render keys or raw server values', () => {
  const i18n = createI18n(); assert.equal(i18n.t('private-secret'), catalogs.en['error.unavailable']);
  i18n.set('ko'); assert.equal(i18n.t('private-secret'), catalogs.ko['error.unavailable']);
  const broken = createI18n({en: {'bad': 'secret'}, ko: {}}); assert.equal(broken.t('bad'), catalogs.en['error.unavailable']);
});
test('actual reference discovery accepts whitespace and rejects hidden dynamic calls', () => {
  assert.deepEqual(referencedKeys(`translator.t ('missing.key'); x.t\n(\"missing.other\")`), ['missing.key', 'missing.other']);
  assert.deepEqual(referencedKeys('<p data-i18n="missing">'), ['missing']);
  assert.throws(() => validateCatalogs(catalogs, referencedKeys('<p data-i18n="missing">')));
  for (const source of ['x.t(dynamic)', 'const translate = x.t;', "x['t']('hidden.key')"]) assert.throws(() => referencedKeys(source));
  assert.throws(() => referencedKeys('x.t(dynamic)', {registryTemplates: true}));
});

test('unknown keys in spaced attributes and literal marker assignments are discovered', () => {
  for (const source of ['<p data-i18n = "future.missing">', `element.dataset.i18n = 'future.missing'`]) {
    assert.throws(() => validateCatalogs(catalogs, referencedKeys(source)));
  }
  assert.throws(() => referencedKeys('<p data-i18n=hidden>'));
  assert.throws(() => referencedKeys('element.dataset.i18n = dynamic'));
});
