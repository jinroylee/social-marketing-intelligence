/** S22 AC13: the display schema of the M2 views, its code maps, the EN and KO texts and the S22 catalog keys. */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';

import {catalogs} from '../../src/smi_review/static/client/catalogs.mjs';
import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import {INVESTIGATION_DISPLAY as D, INVESTIGATION_MAPS, M2_REASONS, investigationDisplay, investigationDisplayAt}
  from '../../src/smi_review/static/client/investigation-display.mjs';
import {M2} from './investigation-harness.mjs';

const EN = createI18n(undefined, 'en'), KO = createI18n(undefined, 'ko');
const UNREADABLE = Object.freeze({state: 'unreadable', code: 'monitoring_value_unreadable'});
const text = (shown, tr = EN) => shown.text(tr);
const source = name => readFileSync(new URL(`../../src/${name}`, import.meta.url), 'utf8');

/** Each leaf of a schema kind with its path. */
function leaves(kind, path = []) {
  if (kind.kind === 'record') return Object.entries(kind.fields).flatMap(([name, field]) => leaves(field, [...path, name]));
  if (kind.kind === 'list') return [[path, kind], ...leaves(kind.item, [...path, '[]'])];
  return [[path, kind]];
}

test('E46: each leaf of IR1–IR4 and of the two receipts as null, wrong type, unreadable marker and unknown code gives one catalog text in EN and KO', () => {
  const fixed = new Set([EN.t('monitoring.value.none'), EN.t('monitoring.value.unreadable'), EN.t('monitoring.value.unknown'), EN.t('monitoring.value.unknownTime'),
    EN.t('monitoring.error.generic'), EN.t('investigation.gap.none')]);
  let checked = 0;
  for (const [root, kind] of Object.entries(D)) {
    for (const [path, leaf] of leaves(kind)) {
      for (const value of [null, {wrong: 'type'}, UNREADABLE, 'zz_unknown_code']) {
        const shown = investigationDisplay(leaf, value);
        for (const tr of [EN, KO]) assert.ok(typeof shown.text(tr) === 'string' && shown.text(tr) !== '', `${root}.${path.join('.')}`);
        const en = shown.text(EN);
        if (value === UNREADABLE || (value !== null && typeof value === 'object' && leaf.kind !== 'record' && leaf.kind !== 'value')) {
          assert.equal(en, EN.t('monitoring.value.unreadable'), `${root}.${path.join('.')} ${JSON.stringify(value)}`);
        }
        if (value === null) assert.ok(fixed.has(en), `${root}.${path.join('.')}: null gives ${en}`);
        if (value === 'zz_unknown_code' && leaf.kind === 'code') {
          assert.deepEqual([en, shown.codes], [EN.t('monitoring.value.unknown'), ['zz_unknown_code']], `${root}.${path.join('.')}`);
        }
        checked += 1;
      }
    }
  }
  assert.ok(checked > 600, `${checked} cases`);
  // Each recorded answer renders with no unknown text in EN and in KO.
  for (const [root, name] of [['alertPage', 'IR1'], ['investigation', 'IR2'], ['promotions', 'IR3'], ['promotion', 'IR4'], ['investigated', 'IC1'], ['promoted', 'IC2']]) {
    for (const tr of [EN, KO]) assert.ok(!investigationDisplay(D[root], M2[name].data).text(tr).includes(tr.t('monitoring.value.unknown')), `${name} ${tr.locale}`);
  }
});

test('E43: a reason, an item state, a finding and a freshness state that no map has show the unknown text; the code is only in data-value', () => {
  const cases = [[D.error, {reason: 'zz_reason'}, ['reason']], [D.promotion.fields.items.item, {state: 'zz_state'}, ['state']],
    [D.investigation.fields.explanation, {finding: 'zz_finding'}, ['finding']], [D.investigation.fields.knowledge.fields.members.item.fields.freshness, {state: 'zz_fresh'}, ['state']]];
  for (const [kind, value, path] of cases) {
    const shown = investigationDisplayAt(kind, value, path), code = Object.values(value)[0];
    for (const tr of [EN, KO]) {
      assert.equal(shown.text(tr), tr.t('monitoring.value.unknown'));
      assert.ok(!shown.text(tr).includes(code));
    }
    assert.deepEqual(shown.codes, [code]);
  }
});

test('E47: each member unknown of the installed mappers has an EN and a KO text; another field name shows the "another source field" text', () => {
  const kind = D.investigation.fields.knowledge.fields.members.item.fields.unknowns.item;
  const cases = {
    'handle:not_returned': tr => tr.t('investigation.missing.field', {field: tr.t('conversation.sourceField.handle'), state: tr.t('investigation.assertionState.not_returned')}),
    author_account: tr => tr.t('investigation.missing.declared', {field: tr.t('conversation.sourceField.author_account')}),
    audience_geography: tr => tr.t('investigation.missing.declared', {field: tr.t('conversation.sourceField.audience_geography')}),
    fee: tr => tr.t('investigation.missing.declared', {field: tr.t('investigation.missing.otherField')}),
    'published_at:unavailable': tr => tr.t('investigation.missing.field', {field: tr.t('conversation.sourceField.published_at'), state: tr.t('investigation.assertionState.unavailable')}),
    source_as_of_unknown: tr => tr.t('investigation.memberUnknown.source_as_of_unknown'),
    caption_interpretations_not_published: tr => tr.t('investigation.memberUnknown.caption_interpretations_not_published'),
    context_support_unavailable: tr => tr.t('investigation.memberUnknown.context_support_unavailable'),
  };
  for (const [code, expected] of Object.entries(cases)) {
    for (const tr of [EN, KO]) assert.equal(investigationDisplay(kind, code).text(tr), expected(tr), `${code} ${tr.locale}`);
    assert.deepEqual(investigationDisplay(kind, code).codes, [code]);
  }
  assert.equal(investigationDisplay(kind, 'caption:zz_state').text(EN), EN.t('monitoring.value.unknown'));
});

test('AC13: each code of each map has an EN and a KO text; the KO text is not the EN text, and no text holds its code', () => {
  const same = new Set(['investigation.missing.field']);
  for (const [name, map] of Object.entries(INVESTIGATION_MAPS)) {
    for (const [code, fn] of Object.entries(map)) {
      const en = fn(EN), ko = fn(KO);
      assert.ok(en && ko, `${name}.${code}`);
      assert.notEqual(ko, en, `${name}.${code} has no KO text`);
      if (code.includes('_')) assert.ok(!en.includes(code) && !ko.includes(code), `${name}.${code} shows its code`);
    }
  }
  for (const key of Object.keys(catalogs.en).filter(item => /^(investigation|promotion)\./.test(item))) {
    if (!same.has(key) && !['investigation.field.id'].includes(key)) assert.notEqual(catalogs.ko[key], catalogs.en[key], `${key} has no KO text`);
  }
});

test('AC13: the reason map holds exactly the 17 M2 reasons of the server, each with one text', () => {
  assert.equal(M2_REASONS.length, 17);
  assert.deepEqual(Object.keys(INVESTIGATION_MAPS.reason).sort(), [...M2_REASONS].sort());
  const server = ['smi_review/investigation_reads.py', 'smi_review/monitoring_reads.py', 'smi_monitoring/alerts/codes.py', 'smi_monitoring/semantic/codes.py',
    'smi_monitoring/recent/codes.py'].map(source).join('\n');
  for (const reason of M2_REASONS) assert.ok(server.includes(`'${reason}'`), `${reason} is not a server code`);
  const tuple = source('smi_review/investigation_reads.py').match(/^M2_REASONS = \(([^)]*)\)/m)[1];
  assert.deepEqual(tuple.split(',').map(item => item.trim()).filter(Boolean),
    ['*NOT_FOUND_REASONS', '*CONFLICT_REASONS', '*RECONCILIATION_REASONS', '*INVALID_REASONS', '*CONFIGURATION_REASONS']);
});

test('E149: the diagnostic insufficient_single_character_cjk and the gap existing_kb_context_missing have their EN and KO texts', () => {
  const data = {...structuredClone(M2.IR2.data), gaps: ['existing_kb_context_missing']};
  data.knowledge.coverage.diagnostics = ['insufficient_single_character_cjk'];
  for (const tr of [EN, KO]) {
    assert.equal(investigationDisplayAt(D.investigation, data, ['gaps']).text(tr), tr.t('investigation.gap.existing_kb_context_missing'));
    assert.equal(investigationDisplayAt(D.investigation.fields.knowledge.fields.coverage, data.knowledge.coverage, ['diagnostics']).text(tr),
      tr.t('investigation.unknown.insufficient_single_character_cjk'));
    assert.equal(investigationDisplayAt(D.investigation, {...data, gaps: []}, ['gaps']).text(tr), tr.t('investigation.gap.none'));
  }
  assert.equal(EN.t('investigation.unknown.insufficient_single_character_cjk'), 'One CJK character is not sufficient for a search');
});

// The keys that the contract and the parity map name (AC15), and the two changed inspector link texts (AC10).
const NAMED = ['investigation.claims.empty', 'investigation.claims.title', 'investigation.explanation.title', 'investigation.explanation.withheld',
  'investigation.form.gapNote', 'investigation.form.note', 'investigation.form.submit', 'investigation.form.synthetic', 'investigation.form.title', 'investigation.gap.none',
  'investigation.member.sourceUnavailable', 'investigation.member.superseded', 'investigation.member.unavailable', 'investigation.members.empty',
  'investigation.reason.alert_context_support_unavailable', 'investigation.reason.synthetic_evidence_excluded', 'investigation.syntheticEnabled',
  'investigation.title.controversyAlert', 'investigation.title.record', 'investigation.title.volumeAlert', 'investigation.uncertainty.literal_context_only',
  'promotion.form.empty', 'promotion.form.inherited', 'promotion.form.limit', 'promotion.form.noRequest', 'promotion.form.submit', 'promotion.form.title',
  'promotion.record.historyNote', 'promotion.record.publicationLink', 'promotion.record.syntheticNote', 'promotion.status.unavailable', 'promotion.title.record',
  'promotion.title.window'];

test('AC13: every key that the contract names exists, and the catalogs have no S22 key that no view uses', () => {
  for (const key of NAMED) assert.ok(Object.hasOwn(catalogs.en, key) && Object.hasOwn(catalogs.ko, key), key);
  assert.deepEqual([catalogs.en['monitoring.window.promoteLink'], catalogs.en['monitoring.alert.investigateLink']],
    ['Select captures for promotion', 'Investigate with existing knowledge']);
  assert.deepEqual([catalogs.ko['monitoring.window.promoteLink'], catalogs.ko['monitoring.alert.investigateLink']], ['승격할 캡처 선택', '기존 지식으로 조사']);
  const code = ['smi_review/static/client/investigation.mjs', 'smi_review/static/client/investigation-display.mjs', 'smi_review/static/client/monitoring.mjs'].map(source).join('\n');
  const display = source('smi_review/static/client/investigation-display.mjs');
  const mapped = [...display.matchAll(/catalogMap\(`?'?([a-zA-Z.${}]+)'?`?\)/g)].map(match => match[1]);
  const names = display.match(/const names = \[([^\]]*)\]/)[1].match(/'([a-zA-Z]+)'/g).map(item => item.slice(1, -1));
  const prefixes = [...mapped.filter(prefix => !prefix.includes('$')), ...names.map(name => `investigation.${name}.`)];
  const unused = Object.keys(catalogs.en).filter(key => /^(investigation|promotion)\./.test(key))
    .filter(key => !code.includes(`'${key}'`) && !prefixes.some(prefix => key.startsWith(prefix)));
  assert.deepEqual(unused, []);
  // Each map prefix holds only codes of its map: the gap map is the only map with a text that is not a code (`investigation.gap.none`).
  assert.ok(!prefixes.includes('investigation.gap.'));
  for (const [name, map] of Object.entries(INVESTIGATION_MAPS)) assert.ok(Object.keys(map).length > 0, name);
});
