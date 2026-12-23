/** The M1 display schema (S20 AC10, AC16, rows E56 and E60): each code of each code leaf in EN and KO, the total cases, and each
 * recorded real body. */
import assert from 'node:assert/strict';
import test from 'node:test';

import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import {MONITORING_DISPLAY, countDisplay, monitoringDisplay, monitoringDisplayAt, monitoringDisplayAttributes} from '../../src/smi_review/static/client/monitoring-display.mjs';
import {health} from './discovery-values.mjs';
import {RECORDED} from './monitoring-values.mjs';

const LOCALES = [createI18n(undefined, 'en'), createI18n(undefined, 'ko')];
const [EN, KO] = LOCALES;
/** Codes that are also a word of an English text of M1. Each other code must not occur as a word in a text. */
const WORDS = new Set(['available', 'unavailable', 'unknown', 'partial', 'missing', 'complete', 'incomplete', 'human', 'automation', 'volume', 'polling', 'none',
  'running', 'stale', 'stopped', 'paused', 'active', 'waiting', 'blocked', 'healthy', 'busy', 'failing', 'disabled', 'configured', 'recorded', 'denied', 'activated',
  'provider', 'simulated', 'collected', 'uncertain', 'discarded', 'invalid', 'exact', 'listed', 'registered', 'succeeded', 'dispatched', 'unresolved', 'monitoring',
  'uninstalled', 'unrecorded']);

/** Each leaf of the schema as `[path, kind]`. */
function* leaves(kind, path) {
  if (kind.kind === 'record') for (const [name, field] of Object.entries(kind.fields)) yield* leaves(field, `${path}.${name}`);
  else if (kind.kind === 'list') yield* leaves(kind.item, `${path}[]`);
  else yield [path, kind];
}
const LEAVES = Object.entries(MONITORING_DISPLAY).flatMap(([root, kind]) => [...leaves(kind, root)]);
const word = (text, code) => new RegExp(`(?<![A-Za-z0-9_-])${code.replace(/[-/]/g, '\\$&')}(?![A-Za-z0-9_-])`).test(text);

test('E60: each code of each code leaf has a text in EN and KO and no code token in it', () => {
  const visited = [], bad = [];
  let codes = 0;
  for (const [path, kind] of LEAVES) {
    if (kind.kind !== 'code' && kind.kind !== 'prerequisite') continue;
    visited.push(path);
    for (const code of kind.maps.flatMap(map => Object.keys(map))) {
      codes++;
      const shown = monitoringDisplay(kind, code);
      assert.deepEqual(shown.codes, [code], path);
      for (const tr of LOCALES) {
        const text = shown.text(tr);
        if (!text || text === tr.t('monitoring.value.unknown') || text === tr.t('monitoring.value.unreadable') || (!WORDS.has(code) && word(text, code))) bad.push(`${path} ${code} ${text}`);
      }
    }
  }
  assert.deepEqual(bad, []);
  assert.equal(visited.length, LEAVES.filter(([, kind]) => Object.hasOwn(kind, 'maps')).length);
  assert.ok(visited.length > 60 && codes > 1000, `${visited.length} leaves, ${codes} codes`);
});

test('E60: null, the unreadable value, a wrong type and an unknown code each have a text at each leaf', () => {
  assert.equal(LEAVES.length > 300, true, String(LEAVES.length));
  for (const [path, kind] of LEAVES) {
    for (const tr of LOCALES) {
      const unreadable = tr.t('monitoring.value.unreadable'), at = value => monitoringDisplay(kind, value).text(tr);
      assert.equal(at({state: 'unreadable', code: 'monitoring_value_unreadable'}), unreadable, path);
      assert.equal(at([]), unreadable, path);
      assert.equal(at(kind.kind === 'data' ? true : {x: 1}), unreadable, path);
      assert.equal(at(null), kind.required ? unreadable : kind.none ? kind.none(tr) : tr.t('monitoring.value.none'), path);
      if (kind.kind === 'code') assert.equal(at('future_code'), tr.t('monitoring.value.unknown'), path);
    }
  }
});

test('E56: an unknown attempt reason, outcome and limitation show the unknown text; the code is only in data-value', () => {
  const attempt = monitoringDisplayAt(MONITORING_DISPLAY.topic.fields.attempts.item, {reason: 'future_code'}, ['reason']);
  assert.equal(attempt.text(EN), EN.t('monitoring.value.unknown'));
  assert.deepEqual(monitoringDisplayAttributes(attempt), {'data-value': 'future_code'});
  assert.equal(monitoringDisplay(MONITORING_DISPLAY.volume.fields.outcome, 'x').text(KO), KO.t('monitoring.value.unknown'));
  const limitation = monitoringDisplay(MONITORING_DISPLAY.volume.fields.limitations.item, '<script>');
  assert.equal(limitation.text(EN), EN.t('monitoring.value.unknown'));
  // The near miss: a known code has its own text.
  assert.notEqual(monitoringDisplay(MONITORING_DISPLAY.volume.fields.limitations.item, 'baseline_missing').text(EN), EN.t('monitoring.value.unknown'));
});

test('AC10: a count shows its bound, and an unknown bound is not a number', () => {
  const kind = MONITORING_DISPLAY.volume.fields.comparison.fields.detection_posts, text = (value, bound, tr = EN) => countDisplay(kind, value, bound).text(tr);
  assert.equal(text(10, 'lower_bound'), 'at least 10');
  assert.equal(text(10, 'exact'), '10');
  assert.equal(text(10, 'lower_bound', KO), KO.t('monitoring.value.atLeast', {value: '10'}));
  assert.equal(text(10, 'other'), EN.t('monitoring.value.unreadable'));
  assert.equal(text(10, undefined), EN.t('monitoring.value.unreadable'));
  assert.equal(text(null, 'lower_bound'), EN.t('monitoring.value.none'));
  assert.equal(text({state: 'unreadable'}, 'lower_bound'), EN.t('monitoring.value.unreadable'));
});

/** Each value of a wire document that the schema knows, and each wire key that it does not know. */
function* values(kind, value, path) {
  if (value === null || value === undefined) return;
  if (kind.kind === 'list') { for (const [index, item] of value.entries()) yield* values(kind.item, item, `${path}[${index}]`); return; }
  if (kind.kind === 'record') {
    for (const [name, item] of Object.entries(value)) {
      if (Object.hasOwn(kind.fields, name)) yield* values(kind.fields[name], item, `${path}.${name}`);
      else yield [`${path}.${name}`, null, item];
    }
    return;
  }
  yield [path, kind, value];
}

test('E92: each value of each recorded real body has its schema leaf, a text and no unknown or unreadable text', () => {
  const roots = {topicsEmptyHistory: 'topics', topicNew: 'topic', topicActive: 'topic', topics: 'topics', topic: 'topic', windows: 'windows', windowsPage: 'windows',
    captures: 'captures', window: 'window', windowOffline: 'window', windowPeriodic: 'window', capture: 'capture', historyVolume: 'assessments',
    historyControversy: 'assessments', volume: 'volume', volumeAlone: 'volume', controversy: 'controversy', volumeLost: 'volume', controversyLost: 'controversy',
    windowLost: 'window', captureLost: 'capture', snapshots: 'snapshots'};
  const bad = [], unknown = new Set();
  let checked = 0;
  for (const [name, root] of Object.entries(roots)) {
    for (const [path, kind, value] of values(MONITORING_DISPLAY[root], RECORDED[name].data, name)) {
      if (kind === null) { unknown.add(path.replace(/^[^.]+/, root).replace(/\[\d+\]/g, '[]')); continue; }
      checked++;
      for (const tr of LOCALES) {
        const text = monitoringDisplay(kind, value).text(tr);
        if ([tr.t('monitoring.value.unknown'), tr.t('monitoring.value.unreadable')].includes(text)) bad.push(`${path} ${JSON.stringify(value)}`);
      }
    }
  }
  assert.deepEqual(bad, []);
  assert.deepEqual([...unknown].sort(), []);
  assert.ok(checked > 1500, String(checked));
  // The near miss: a renamed wire key is unknown to the schema.
  assert.equal([...values(MONITORING_DISPLAY.capture, {native: '1'}, 'capture')][0][1], null);
});

test('AC11: the health and capability values that M1 shows have their leaves', () => {
  const instance = MONITORING_DISPLAY.health.fields.instances.item;
  for (const row of health().instances) for (const name of ['polling', 'volume']) for (const [key, value] of Object.entries(row.components[name])) {
    assert.ok(Object.hasOwn(instance.fields.components.fields[name].fields, key), key);
    assert.notEqual(monitoringDisplay(instance.fields.components.fields[name].fields[key], value).text(EN), EN.t('monitoring.value.unreadable'), key);
  }
  const row = RECORDED.capability.data;
  assert.equal(row.route_id, 'x-recent-search');
  for (const [name, value] of Object.entries(row.readiness)) {
    assert.ok(Object.hasOwn(MONITORING_DISPLAY.capability.fields.readiness.fields, name), name);
    assert.equal([EN.t('monitoring.value.unreadable'), EN.t('monitoring.value.unknown')].includes(monitoringDisplay(MONITORING_DISPLAY.capability.fields.readiness.fields[name], value).text(EN)), false, name);
  }
});
