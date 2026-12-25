/** S30 gate fix 1 (S30-GF4): the rows E128, E172 and E174 of the contract on the display schema and on the P1 screen. The bodies
 * are the recorded real responses of `learning-values.mjs`, changed only where a row names the change. */
import assert from 'node:assert/strict';
import {test} from 'node:test';

import {catalogs} from '../../src/smi_review/static/client/catalogs.mjs';
import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import {LEARNING_DISPLAY, learningDisplay} from '../../src/smi_review/static/client/learning-display.mjs';
import {setupLearning} from './learning-render.mjs';
import {RECORDED} from './learning-values.mjs';

const R = name => structuredClone(RECORDED[name]);
const CID = RECORDED.campaign.data.campaign_id;
const PID = RECORDED.packet.data.packet_id;
const MARKER = {state: 'unreadable', code: 'learning_value_unreadable'};
const LR1 = `/learning/campaigns/${CID}`, LR2 = `${LR1}/plans`, LR3 = `${LR1}/notes`, LR4 = `/learning/packets?campaign=${CID}`;
const routes = (extra = {}) => ({[LR1]: R('campaign'), [LR2]: R('plans'), [LR3]: R('notes'), [LR4]: R('packetsCampaign'),
  [`/learning/packets/${PID}`]: R('packet'), ...extra});
async function campaign(extra = {}) {
  const page = setupLearning({view: 'campaign', id: CID, routes: routes(extra)});
  await page.settle();
  return page;
}
const text = page => page.snapshot().text.join('\n');

test('E128: the error.reason leaf shows learning.reason.unknown for an unknown reason; the other code leaves keep learning.code.unknown', () => {
  for (const locale of ['en', 'ko']) {
    const tr = createI18n(undefined, locale);
    for (const shown of [learningDisplay(LEARNING_DISPLAY.error.fields.reason, 'future_reason'),
      learningDisplay(LEARNING_DISPLAY.error, {reason: 'future_reason'})]) {
      assert.ok(shown.text(tr).includes(catalogs[locale]['learning.reason.unknown']), `${locale}: ${shown.text(tr)}`);
      assert.ok(!shown.text(tr).includes('future_reason'));
      assert.ok(!shown.text(tr).includes(catalogs[locale]['learning.code.unknown']));
    }
    const known = learningDisplay(LEARNING_DISPLAY.error.fields.reason, 'measurement_plan_version_conflict');
    assert.equal(known.text(tr), catalogs[locale]['learning.reason.measurement_plan_version_conflict']);
    // A code leaf of another map keeps the general unknown text, also for the code `unknown` itself.
    for (const [kind, value] of [[LEARNING_DISPLAY.receipt.fields.status, 'future_status'], [LEARNING_DISPLAY.plan.fields.status, 'unknown'],
      [LEARNING_DISPLAY.packet.fields.recording_status, 'future']]) {
      assert.equal(learningDisplay(kind, value).text(tr), catalogs[locale]['learning.code.unknown'], `${locale} ${value}`);
    }
  }
});

test('E172: with the current brief document damaged the screen shows learning.plan.briefUnreadable and offers no plan form', async () => {
  const damaged = R('campaign');
  Object.assign(damaged.data.brief, {objective: MARKER, product_ids: MARKER});
  damaged.data.allowed_actions = ['add_note', 'export_packet'];
  for (const locale of ['en', 'ko']) {
    const page = setupLearning({view: 'campaign', id: CID, routes: routes({[LR1]: damaged}), locale});
    await page.settle();
    assert.ok(text(page).includes(catalogs[locale]['learning.plan.briefUnreadable']), locale);
    assert.ok(!text(page).includes(catalogs[locale]['learning.plan.needShortlist']), locale);
    assert.ok(!page.snapshot().controls.some(control => control.startsWith('plan.')), locale);
    page.screen.close();
  }
  // A readable brief without save_plan keeps the empty plan state P26 and no brief notice.
  const empty = R('campaign');
  empty.data.allowed_actions = ['add_note', 'export_packet'];
  const page = await campaign({[LR1]: empty});
  assert.ok(text(page).includes(catalogs.en['learning.plan.needShortlist']));
  assert.ok(!text(page).includes(catalogs.en['learning.plan.briefUnreadable']));
});

test('E174: a stored plan above the P1 bounds prefills the form, shows tooLong and tooMany with the counts, and offers no submit', async () => {
  const plans = R('plans');
  const long = 'あ'.repeat(5000), gaps = Array.from({length: 25}, (_, index) => `Gap ${index}`);
  Object.assign(plans.data.plans[0].document, {objective: long, gaps});
  const page = await campaign({[LR2]: plans});
  const shot = page.snapshot();
  assert.equal(shot.fields['plan.objective'], long, 'the form prefills the stored text in full');
  const tr = createI18n(undefined, 'en');
  assert.ok(shot.text.includes(tr.t('learning.form.tooLong', {count: 5000, limit: 2000})), 'tooLong with the count');
  assert.ok(shot.text.includes(tr.t('learning.form.tooMany', {count: 25, limit: 20})), 'tooMany with the count');
  assert.ok(!shot.controls.includes('plan.submit'));
  // A stored plan inside the bounds shows no field problem before an edit.
  const quiet = await campaign();
  assert.ok(!quiet.snapshot().text.some(item => item.startsWith('Too long') || item.startsWith('Too many') || item === tr.t('learning.form.required')));
});
