/** M2 AC8 and AC11 in the client: the texts of the four model setting codes (E54), the two stored values of MR8 (E55) and the reason with
 * the HTTP status of the model endpoint (E70). */
import assert from 'node:assert/strict';
import test from 'node:test';

import {DISCOVERY_PREREQUISITE_TEXT, catalogs, conversationDisplay, CONVERSATION_DISPLAY} from '../../src/smi_review/static/client/catalogs.mjs';
import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import {MONITORING_DISPLAY, MONITORING_MAPS, monitoringDisplay, monitoringDisplayAt} from '../../src/smi_review/static/client/monitoring-display.mjs';
import {recorded, setup} from './monitoring-harness.mjs';

const LOCALES = [createI18n(undefined, 'en'), createI18n(undefined, 'ko')];
const [EN, KO] = LOCALES;
const CODES = ['missing_model_setting', 'secret_in_model_setting', 'invalid_model_name', 'invalid_model_endpoint'];
const N = 'https://gateway.example.com:8443/openai/v1';

test('E54: each of the four codes has one text of its own in EN and KO, in each prerequisite namespace', () => {
  for (const [locale, translator] of [['en', EN], ['ko', KO]]) {
    for (const [namespace, map] of [['discovery', DISCOVERY_PREREQUISITE_TEXT], ['monitoring', MONITORING_MAPS.prerequisite]]) {
      const texts = CODES.map(code => map[code](translator));
      assert.deepEqual(texts, CODES.map(code => catalogs[locale][`${namespace}.prerequisite.${code}`]));
      assert.equal(new Set(texts).size, 4);
      assert.ok(texts.every(text => text && !CODES.some(code => text.includes(code))));
    }
  }
  const kind = MONITORING_DISPLAY.capability.fields.readiness.fields.missing_prerequisites.item;
  for (const translator of LOCALES) {
    const shown = monitoringDisplay(kind, 'invalid_model_endpoint:LLM_ENDPOINT');
    assert.equal(shown.text(translator), `${MONITORING_MAPS.prerequisite.invalid_model_endpoint(translator)}: LLM_ENDPOINT`);
    assert.deepEqual(shown.codes, ['invalid_model_endpoint']);
  }
});

const CONFIGURATIONS = ['controversy', 'semantic_shift'].map(method => MONITORING_DISPLAY[method].fields.configuration);

test('E55: MR8 shows the endpoint and the mark with their labels, and another stored mark as unreadable', () => {
  for (const kind of CONFIGURATIONS) {
    const value = {model: 'gpt-5.5', endpoint: N, model_contract: 'operator_declared'};
    assert.equal(monitoringDisplay(kind, value).text(EN), `Model: gpt-5.5; Model endpoint: ${N}; Model contract: Declared by the operator`);
    assert.equal(monitoringDisplay(kind, value).text(KO), `모델: gpt-5.5; 모델 엔드포인트: ${N}; 모델 계약: 운영자가 선언함`);
    assert.deepEqual(monitoringDisplay(kind, value).codes, ['operator_declared']);
    for (const translator of LOCALES) {
      const shown = monitoringDisplayAt(kind, {model_contract: {state: 'unreadable', code: 'monitoring_value_unreadable'}}, ['model_contract']);
      assert.equal(shown.text(translator), translator.t('monitoring.value.unreadable'));
    }
  }
});

test('E56: a configuration without the two keys has no part for them', () => {
  for (const kind of CONFIGURATIONS) assert.equal(monitoringDisplay(kind, {model: 'x', model_version: 'y'}).text(EN), 'Model: x; Model version: y');
});

const REASONS = [['MR7', tr => tr.t('monitoring.value.unknown'), value => monitoringDisplayAt(MONITORING_DISPLAY.assessments.fields.assessments.item, {reason: value}, ['reason'])],
  ...['controversy', 'semantic_shift'].map(method => [`MR8 ${method}`, tr => tr.t('monitoring.value.unknown'),
    value => monitoringDisplayAt(MONITORING_DISPLAY[method], {reason: value}, ['reason'])]),
  ['conversation', tr => tr.t('conversation.value.unknown'), value => conversationDisplay(CONVERSATION_DISPLAY.sources.fields.answer.fields.reason, value)]];

test('E70: a reason with a status of three digits shows one text with the number; each other form is an unknown code', () => {
  for (const [name, unknown, show] of REASONS) {
    for (const [locale, translator] of [['en', EN], ['ko', KO]]) {
      const key = name === 'conversation' ? 'conversation.value.modelHttpStatus' : 'monitoring.value.modelHttpStatus';
      for (const status of ['302', '429', '599']) {
        const shown = show(`model_http_status_${status}`);
        assert.equal(shown.text(translator), catalogs[locale][key].replace('{status}', status), name);
        assert.ok(shown.text(translator).includes(status));
        assert.deepEqual(shown.codes, [`model_http_status_${status}`]);
      }
      for (const value of ['model_http_status_x', 'model_http_status_4290', 'model_http_status_', 'model_http_status_42', 'model_http_status_042', 'model_http_status_429 ',
        'model_http_status_429\n', 'model_http_status_٤٢٩', 'xmodel_http_status_429', 'model_http_status_-29', 'constructor']) {
        assert.equal(show(value).text(translator), unknown(translator), `${name} ${value}`);
      }
      // The control: an installed code keeps its text.
      assert.notEqual(show('model_transport_outcome_unknown').text(translator), unknown(translator));
    }
  }
});

test('E70: a reason leaf that holds no model reason does not know the form', () => {
  assert.equal(monitoringDisplayAt(MONITORING_DISPLAY.topic.fields.attempts.item, {reason: 'model_http_status_429'}, ['reason']).text(EN), EN.t('monitoring.value.unknown'));
});

const PAGES = [['controversy', 'semantic-assessments', 'controversy'], ['semantic_shift', 'semantic-shift-assessments', 'semanticShift']];
const page = async (locale, [method, address, name], change) => {
  const value = recorded(name, change), id = value.data.assessment_id;
  const m = setup({locale, path: `/monitoring/${address}/${id}`, server: {[`/monitoring/assessments/${method}/${id}`]: value, '/monitoring/topics': recorded('topicsShift')}});
  await m.settle();
  return m;
};
const field = (m, name) => m.all(`[data-monitoring-section="model"] [data-monitoring-field="${name}"]`).map(node => node.textContent);

test('E55: the page of each method shows two labels, the address and the text of the mark; an unreadable mark shows its text', async () => {
  for (const [locale, translator, texts] of [['en', EN, ['Model endpoint', 'Model contract', 'Declared by the operator']], ['ko', KO, ['모델 엔드포인트', '모델 계약', '운영자가 선언함']]]) {
    for (const item of PAGES) {
      const shown = await page(locale, item, data => { Object.assign(data.configuration, {endpoint: N, model_contract: 'operator_declared'}); });
      assert.deepEqual([field(shown, 'endpoint'), field(shown, 'model_contract')], [[`${texts[0]}: ${N}`], [`${texts[1]}: ${texts[2]}`]]);
      const lost = await page(locale, item, data => { data.configuration.model_contract = {state: 'unreadable', code: 'monitoring_value_unreadable'}; });
      assert.deepEqual([field(lost, 'endpoint'), field(lost, 'model_contract')], [[], [`${texts[1]}: ${translator.t('monitoring.value.unreadable')}`]]);
      const installed = await page(locale, item, () => {});
      assert.deepEqual([field(installed, 'endpoint'), field(installed, 'model_contract')], [[], []]);
      assert.equal(field(installed, 'model').length, 1);
    }
  }
});

test('E70: the page of each method shows the reason with the number', async () => {
  for (const [locale, translator] of [['en', EN], ['ko', KO]]) {
    for (const item of PAGES) {
      const m = await page(locale, item, data => { Object.assign(data, {status: 'transport_uncertain', reason: 'model_http_status_429'}); });
      const [node] = m.all('[data-monitoring-value="reason"]');
      assert.equal(node.textContent, translator.t('monitoring.value.modelHttpStatus', {status: '429'}));
      assert.equal(node.getAttribute('data-value'), 'model_http_status_429');
    }
  }
});
