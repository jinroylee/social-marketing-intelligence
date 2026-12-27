/** S22 P24: a capture with no missing field shows "None reported" (`monitoring.capture.noneMissing`).
 *
 * The capture panel of M1 and of the M2 window view reads `missing_fields` through `monitoringDisplayAt`. The old window page showed
 * "None reported" for an empty list; the leaf has this none text, so the path read must give it as `monitoringDisplay` does.
 */
import assert from 'node:assert/strict';
import test from 'node:test';

import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import {MONITORING_DISPLAY, monitoringDisplay, monitoringDisplayAt} from '../../src/smi_review/static/client/monitoring-display.mjs';

const EN = createI18n(undefined, 'en'), KO = createI18n(undefined, 'ko');
const CAPTURE = MONITORING_DISPLAY.capture;

test('P24: an empty missing field list shows the none text through the path read', () => {
  for (const tr of [EN, KO]) {
    const shown = monitoringDisplayAt(CAPTURE, {missing_fields: []}, ['missing_fields']);
    assert.equal(shown.text(tr), tr.t('monitoring.capture.noneMissing'));
    assert.equal(shown.text(tr), monitoringDisplay(CAPTURE.fields.missing_fields, []).text(tr));
  }
});

test('P24: a missing field list, an unreadable value and a missing parent keep their texts', () => {
  const listed = monitoringDisplayAt(CAPTURE, {missing_fields: ['captured_at']}, ['missing_fields']);
  assert.deepEqual([listed.text(EN), listed.codes], [EN.t('monitoring.missingField.captured_at'), ['captured_at']]);
  const unreadable = {state: 'unreadable', code: 'monitoring_value_unreadable'};
  assert.equal(monitoringDisplayAt(CAPTURE, unreadable, ['missing_fields']).text(EN), EN.t('monitoring.value.unreadable'));
  assert.equal(monitoringDisplayAt(CAPTURE, {missing_fields: unreadable}, ['missing_fields']).text(EN), EN.t('monitoring.value.unreadable'));
  assert.equal(monitoringDisplayAt(CAPTURE, null, ['missing_fields']).text(EN), monitoringDisplay(CAPTURE.fields.missing_fields, undefined).text(EN));
  assert.throws(() => monitoringDisplayAt(CAPTURE, {}, ['no_such_field']), /invalid_monitoring_display_path/);
});
