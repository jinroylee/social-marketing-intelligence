import {test} from 'node:test';
import assert from 'node:assert/strict';
import {parseEnvelope, RETRY_KINDS} from '../../src/smi_review/static/client/api.mjs';
import {createI18n, errorText, retryText, ERROR_KEYS} from '../../src/smi_review/static/client/i18n.mjs';
import {ERROR, ERROR_CODES, RETRY, NEXT_ACTION, NEXT_ACTIONS} from '../../src/smi_review/static/client/registry.mjs';
import {envelope} from './fixtures.mjs';

// H3 rows R62-R65 and R142: the client consumers of the API registries.
const fault = (error) => envelope({kind: 'error', error: {phase: 'read', ...error}});

test('registry module values are frozen and match the consumer maps', () => {
  assert.ok(Object.isFrozen(ERROR_CODES) && Object.isFrozen(NEXT_ACTION) && Object.isFrozen(ERROR) && Object.isFrozen(RETRY));
  assert.deepEqual([...RETRY_KINDS], [...Object.values(RETRY)]);
  assert.deepEqual(Object.keys(ERROR_KEYS).sort(), [...ERROR_CODES].sort());
  assert.deepEqual(Object.keys(NEXT_ACTION), [...RETRY_KINDS]);
  assert.equal(new Set(Object.values(NEXT_ACTION)).size, NEXT_ACTIONS.length);
});

test('each registered error code keeps its translation (R62)', () => {
  const translator = createI18n();
  for (const code of ERROR_CODES) {
    assert.equal(errorText({code}, translator), translator.t(ERROR_KEYS[code]));
    const parsed = parseEnvelope(fault({code, retry_kind: RETRY.SAME_READ, next_action: NEXT_ACTION[RETRY.SAME_READ]}));
    assert.equal(parsed.error.code, code);
  }
});

test('an unknown error code or retry kind shows the error.unavailable text (R63, R142)', () => {
  const translator = createI18n();
  const fallback = translator.t('error.unavailable');
  for (const code of ['future_code', 'constructor', 'toString', '__proto__', 'hasOwnProperty']) {
    assert.equal(errorText({code}, translator), fallback);
    assert.equal(retryText({retry_kind: code}, translator), fallback);
  }
  assert.equal(errorText(undefined, translator), fallback);
});

test('each retry kind and next action is accepted; unknown values are rejected (R64, R65, R142)', () => {
  for (const [kind, action] of Object.entries(NEXT_ACTION)) {
    assert.equal(parseEnvelope(fault({code: ERROR.CONFLICT, retry_kind: kind, next_action: action})).error.retry_kind, kind);
  }
  for (const change of [{retry_kind: 'future'}, {retry_kind: 'constructor'}, {next_action: 'future'}, {next_action: 'constructor'}]) {
    assert.throws(() => parseEnvelope(fault({code: ERROR.CONFLICT, retry_kind: RETRY.SAME_READ, next_action: 'retry-read', ...change})));
  }
});
