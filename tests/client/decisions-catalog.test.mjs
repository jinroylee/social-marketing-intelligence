import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {cp, mkdtemp, readFile, realpath, rm, writeFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {REASON_TEXT, catalogs, reasonText} from '../../src/smi_review/static/client/catalogs.mjs';
import {createI18n, validateCatalogs} from '../../src/smi_review/static/client/i18n.mjs';
import {parseEnvelope} from '../../src/smi_review/static/client/api.mjs';
import * as text from '../../src/smi_review/static/client/decision-text.mjs';
import {errorNodes, region} from '../../src/smi_review/static/client/decision-ui.mjs';
import {envelope} from './fixtures.mjs';
import {createDocument} from './dom.mjs';

const root = fileURLToPath(new URL('../../', import.meta.url));

// The closed reason list of contract AC3, written out here as the independent expectation.
const AC3_REASONS = [
  'brief_brand_not_found', 'campaign_not_found', 'campaign_brief_not_found', 'criteria_interpretation_not_found', 'comparison_not_found',
  'shortlist_not_found', 'ranking_assessment_not_found', 'campaign_discovery_completion_not_found', 'campaign_regeneration_not_found',
  'completion_event_not_found',
  'brief_version_conflict', 'shortlist_version_conflict', 'campaign_request_conflict', 'criteria_interpretation_request_conflict',
  'comparison_request_conflict', 'shortlist_request_conflict', 'ranking_request_conflict', 'campaign_regeneration_request_conflict',
  'campaign_regeneration_unavailable', 'comparison_support_changed',
  'ranking_in_progress_or_uncertain',
  'invalid_brief', 'invalid_brief.catalog_id', 'invalid_brief.brand_id', 'invalid_brief.objective', 'invalid_brief.target_market',
  'invalid_brief.product_ids', 'invalid_brief.platforms', 'invalid_brief.criteria', 'invalid_brief.criterion', 'invalid_brief.criterion_id',
  'invalid_brief.criterion_label', 'invalid_brief.criterion_value', 'invalid_brief.criterion_kind', 'invalid_brief.criterion_policy',
  'invalid_brief.known_accounts', 'invalid_brief.known_account', 'invalid_brief.known_account_platform',
  'invalid_brief.known_account_namespace', 'invalid_brief.known_account_kind', 'invalid_brief.known_account_native_id', 'invalid_brief.context', 'invalid_brief.original_input',
  'invalid_brief.window_order', 'invalid_brief_window', 'invalid_recommendation_method', 'invalid_selection', 'invalid_selection_order',
  'invalid_selection_support', 'invalid_selection_unknowns', 'invalid_expected_brief_version', 'invalid_shortlist_version',
  'invalid_campaign_request_id', 'invalid_regeneration_request_id', 'invalid_interpretation_cursor', 'invalid_comparison_cursor',
  'brief_window_requires_timezone', 'brief_product_scope_invalid', 'duplicate_brief_criterion', 'duplicate_known_account',
  'duplicate_selected_account', 'selection_not_in_comparison', 'selection_reason_or_support_unavailable',
  'selection_requires_relevance_support', 'selection_unknowns_not_acknowledged', 'selection_requirement_not_met',
  'selection_support_not_permitted', 'criteria_interpretation_not_executable', 'human_review_acknowledgement_required',
  'human_action_required', 'automation_action_required', 'campaign_task_authority_required',
];

const errorEnvelope = error => envelope({kind: 'error', data: {}, error: {phase: 'read', retry_kind: 'same-read', next_action: 'retry-read', ...error}});

test('e34 each AC3 reason has one client map entry with its own EN and KO text', () => {
  assert.ok(AC3_REASONS.length > 0);
  assert.deepEqual(Object.keys(REASON_TEXT).sort(), [...AC3_REASONS].sort());
  for (const locale of ['en', 'ko']) {
    const translator = createI18n(undefined, locale);
    const texts = new Set();
    for (const reason of AC3_REASONS) {
      const value = reasonText(reason)(translator);
      assert.equal(value, catalogs[locale][`decisions.reason.${reason}`], reason);
      assert.notEqual(value, catalogs[locale]['error.unavailable'], reason);
      texts.add(value);
    }
    assert.equal(texts.size, AC3_REASONS.length, 'each reason has distinct text');
  }
});

test('e35 an unknown or null reason shows the unavailable text', () => {
  for (const locale of ['en', 'ko']) {
    const translator = createI18n(undefined, locale);
    for (const reason of ['future_code', null, undefined, 42, 'toString', '__proto__']) {
      assert.equal(reasonText(reason)(translator), catalogs[locale]['error.unavailable'], String(reason));
    }
    assert.notEqual(reasonText('campaign_not_found')(translator), catalogs[locale]['error.unavailable']);
  }
  const document = createDocument(['data-out']);
  const part = region(document, document.querySelector('[data-out]'), createI18n(undefined, 'en'));
  part.add(...errorNodes(part, {code: 'unavailable', reason: null}));
  assert.equal(part.mount.textContent, catalogs.en['error.unavailable']);
  assert.equal(part.mount.querySelector('[data-reason]'), null);
  part.clear();
  part.add(...errorNodes(part, {code: 'conflict', reason: 'shortlist_version_conflict'}));
  assert.equal(part.mount.querySelector('[data-reason]').textContent, catalogs.en['decisions.reason.shortlist_version_conflict']);
  part.clear();
  part.add(...errorNodes(part, {code: 'unavailable', reason: 'future_code'}));
  assert.equal(part.mount.querySelector('[data-reason]').textContent, catalogs.en['error.unavailable']);
});

test('e34 the error parser accepts reason as a code or null and refuses other values', () => {
  for (const reason of ['invalid_brief.objective', 'campaign_not_found', null]) {
    assert.equal(parseEnvelope(errorEnvelope({code: 'invalid_request', reason})).error.reason, reason);
  }
  const conflict = parseEnvelope(errorEnvelope({code: 'conflict', reason: 'brief_version_conflict', expected_head: 2, current_head: 3}));
  assert.deepEqual([conflict.error.expected_head, conflict.error.current_head], [2, 3]);
  for (const reason of [5, '', 'Campaign', '<b>x</b>', 'a'.repeat(101), ['campaign_not_found'], {code: 'x'}]) {
    assert.throws(() => parseEnvelope(errorEnvelope({code: 'invalid_request', reason})), /invalid_response/, JSON.stringify(reason));
  }
  assert.throws(() => parseEnvelope(errorEnvelope({code: 'invalid_request', reason: null, detail: 'x'})), /invalid_response/);
  assert.throws(() => parseEnvelope(errorEnvelope({code: 'conflict', reason: null, current_head: 1.5})), /invalid_response/);
});

test('ac14 decisions keys: identical EN/KO keys and placeholders; one key per status, label, code and view state', () => {
  validateCatalogs(catalogs);
  const en = Object.keys(catalogs.en).filter(key => key.startsWith('decisions.')).sort();
  const ko = Object.keys(catalogs.ko).filter(key => key.startsWith('decisions.')).sort();
  assert.ok(en.length > 0);
  assert.deepEqual(en, ko);
  const required = [
    ...['automated_deterministic_unranked', 'automated_model_ranked', 'human_curated', 'unrecorded'].map(code => `decisions.methodLabel.${code}`),
    ...['not_needed', 'refused', 'submitted', 'not_recorded', 'not_applicable'].map(code => `decisions.disposition.${code}`),
    ...['in_progress', 'succeeded', 'blocked', 'invalid', 'refused', 'incomplete', 'meter_failure', 'transport_uncertain', 'stale']
      .map(code => `decisions.status.${code}`),
    ...['shortlist_unreadable', 'comparison_unreadable', 'candidate_body_unreadable', 'campaign_brief_unreadable',
      'ranking_assessment_unreadable', 'campaign_regeneration_unreadable'].map(code => `decisions.unreadable.${code}`),
    ...['loading', 'stale', 'unavailable', 'notFound', 'empty'].map(code => `decisions.state.${code}`),
    'decisions.uncertain',
  ];
  for (const key of required) assert.ok(en.includes(key), key);
  assert.equal(catalogs.en['decisions.conflictHeads'].includes('{current}'), true);
  assert.equal(catalogs.ko['decisions.conflictHeads'].includes('{current}'), true);
});

test('ac14 every finite decisions map entry has EN and KO text and unknown codes fall back', () => {
  const maps = Object.entries(text).filter(([name, value]) => /_TEXT$|^LABEL$/.test(name) && value && typeof value === 'object');
  assert.ok(maps.length >= 10);
  for (const locale of ['en', 'ko']) {
    const translator = createI18n(undefined, locale);
    for (const [name, map] of maps) {
      assert.ok(Object.keys(map).length > 0, name);
      for (const [code, fn] of Object.entries(map)) assert.notEqual(fn(translator), catalogs[locale]['error.unavailable'], `${name}.${code}`);
    }
    assert.equal(text.codeText(text.DISPOSITION_TEXT, 'future_status')(translator), catalogs[locale]['decisions.state.unavailable']);
    assert.equal(text.codeText(text.DISPOSITION_TEXT, 'submitted')(translator), catalogs[locale]['decisions.disposition.submitted']);
  }
  assert.deepEqual(Object.keys(text.METHOD_LABEL_TEXT).sort(), ['automated_deterministic_unranked', 'automated_model_ranked', 'human_curated', 'unrecorded']);
  assert.deepEqual(Object.keys(text.DISPOSITION_TEXT).sort(), ['not_applicable', 'not_needed', 'not_recorded', 'refused', 'submitted']);
  assert.deepEqual(Object.keys(text.UNREADABLE_TEXT).sort(), ['campaign_brief_unreadable', 'campaign_regeneration_unreadable',
    'candidate_body_unreadable', 'comparison_unreadable', 'ranking_assessment_unreadable', 'shortlist_unreadable']);
});

async function checkCopy(change) {
  // The real path: check_client.mjs runs its check only when argv[1] equals its own module path.
  const copy = await realpath(await mkdtemp(path.join(tmpdir(), 'smi-check-client-')));
  try {
    await cp(path.join(root, 'tools/check_client.mjs'), path.join(copy, 'tools/check_client.mjs'));
    await cp(path.join(root, 'src/smi_review'), path.join(copy, 'src/smi_review'), {recursive: true,
      filter: source => !source.includes('__pycache__')});
    await change(copy);
    const result = spawnSync(process.execPath, [path.join(copy, 'tools/check_client.mjs')], {encoding: 'utf8'});
    return {status: result.status, passed: result.stdout.includes('Client catalogs passed')};
  } finally { await rm(copy, {recursive: true, force: true}); }
}
const edit = (file, from, to) => async copy => {
  const name = path.join(copy, 'src/smi_review/static/client', file);
  const source = await readFile(name, 'utf8');
  assert.ok(source.includes(from), from);
  await writeFile(name, source.replace(from, to));
};

test('e36 check_client.mjs reads the reason map: removing one entry, or one KO decisions key, makes it fail', async () => {
  assert.deepEqual(await checkCopy(async () => {}), {status: 0, passed: true}, 'unchanged copy passes');
  assert.notEqual((await checkCopy(edit('catalogs.mjs', "  campaign_not_found: tr => tr.t('decisions.reason.campaign_not_found'),\n", ''))).status, 0);
  assert.notEqual((await checkCopy(edit('catalogs.mjs', "tr.t('decisions.reason.campaign_not_found')", "tr.t('decisions.reason.comparison_not_found')"))).status, 0);
  assert.notEqual((await checkCopy(edit('catalogs.mjs', "    'decisions.reason.campaign_not_found': '캠페인을 찾을 수 없습니다.',\n", ''))).status, 0);
  assert.notEqual((await checkCopy(edit('catalogs.mjs', "    'decisions.state.stale': '이 화면은 오래되었습니다. 다음 확인이 성공할 때까지 출처 값을 보여 주지 않습니다.',\n", ''))).status, 0);
});
