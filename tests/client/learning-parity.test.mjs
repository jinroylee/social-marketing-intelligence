/** S30 AC20, rows E126 and E197: one parity test for each item P01–P74 of the parity map of the retired planning page.
 *
 * The base side is the committed record of `tests/fixtures/s30` (`make_legacy.py` wrote it from real owner rows through the base
 * branches of `ReviewApp`): each `item` first finds the base text in a recorded page or in the recorded base error texts. The P1
 * side is the real client module over the one recording of real P1 bodies (`learning-values.mjs`, AC22). The server half of
 * P47, P63, P71 and P73 is in `tests/test_s30_parity.py` (`SERVER_ITEMS`). The last test requires each item one time or more.
 */
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import test from 'node:test';

import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import {LEARNING_MAPS} from '../../src/smi_review/static/client/learning-display.mjs';
import {PLAN_TEXT_FIELDS} from '../../src/smi_review/static/client/learning-form.mjs';
import {setupLearning} from './learning-render.mjs';
import {RECORDED} from './learning-values.mjs';

const EN = createI18n(undefined, 'en'), KO = createI18n(undefined, 'ko');
const FIXTURES = new URL('../fixtures/s30/', import.meta.url);
const ERRORS = JSON.parse(readFileSync(new URL('legacy-errors.json', FIXTURES), 'utf8'));
const STATUSES = JSON.parse(readFileSync(new URL('legacy-statuses.json', FIXTURES), 'utf8'));
/** Items whose server half `tests/test_s30_parity.py` proves; P73 has only a server half. */
export const SERVER_ITEMS = Object.freeze(['P47', 'P63', 'P71', 'P73']);
const ALL = Array.from({length: 74}, (_, index) => `P${String(index + 1).padStart(2, '0')}`);
const covered = new Set();
const entities = {'&quot;': '"', '&#x27;': "'", '&lt;': '<', '&gt;': '>', '&amp;': '&'};
const unescape = value => value.replace(/&(?:quot|#x27|lt|gt|amp);/g, match => entities[match]);

/** One base page: `html` and its visible `text` (tags removed, entities decoded, white space joined). */
function legacy(state) {
  const html = readFileSync(new URL(`legacy-${state}.html`, FIXTURES), 'utf8');
  return {html, text: unescape(html.replace(/<[^>]+>/g, ' ')).replace(/\s+/g, ' ')};
}
/** One parity item: each `old` text (or pattern) is in the base page, then `check` proves the P1 place. */
async function item(ids, page, old, check) {
  for (const text of [old].flat()) {
    const found = text instanceof RegExp ? text.test(page.html) || text.test(page.text) : page.html.includes(text) || page.text.includes(text);
    assert.ok(found, `${ids}: the base page has ${text}`);
  }
  await check();
  for (const id of ids.split(' ')) covered.add(id);
}
/** A base error text of the record, as one page. */
const errorPage = code => ({html: ERRORS[code], text: ERRORS[code]});

const copy = value => structuredClone(value);
const R = name => copy(RECORDED[name]);
const CID = RECORDED.campaign.data.campaign_id, SID = RECORDED.campaign.data.shortlists[0].shortlist_id;
const BRIEF = RECORDED.campaign.data.brief;
const LR1 = `/learning/campaigns/${CID}`, LR2 = `${LR1}/plans`, LR3 = `${LR1}/notes`, LR4 = `/learning/packets?campaign=${CID}`;
const POST_PLAN = `POST ${LR2}`, POST_NOTE = `POST ${LR3}`;
const SECOND = 'a1b2c3d4-0000-4000-8000-000000000002';

/** LR1 variants of the base states, made from the recorded body with its keys, list shapes and types. */
function campaignWith(change) {
  const envelope = R('campaign');
  change(envelope.data);
  return envelope;
}
const noShortlist = () => campaignWith(data => Object.assign(data, {shortlists: [], shortlist_count: 0, allowed_actions: []}));
const olderBrief = () => campaignWith(data => {
  Object.assign(data.brief, {brief_id: SECOND, version: 2, objective: 'A revised objective'});
  data.allowed_actions = ['add_note', 'export_packet'];
});
const twoShortlists = () => campaignWith(data => {
  data.shortlists.push({...data.shortlists[0], shortlist_id: SECOND, version: 2, status: 'draft', actor_kind: 'human', export_offered: false});
  data.shortlist_count = 2;
});
const plansWith = change => {
  const envelope = R('plans');
  change(envelope.data.plans);
  return envelope;
};

async function open(extra = {}, options = {}) {
  const page = setupLearning({view: 'campaign', id: CID, routes: {[LR1]: R('campaign'), [LR2]: R('plans'), [LR3]: R('notes'),
    [LR4]: R('packetsCampaign'), [POST_PLAN]: R('planProposed'), [POST_NOTE]: R('noteRecorded'), ...extra}, ...options});
  await page.settle();
  return page;
}
const empty = (extra = {}, options = {}) => open({[LR2]: R('plansEmpty'), [LR3]: R('notesEmpty'), ...extra}, options);
const q = (page, selector) => page.root.querySelector(selector);
const qa = (page, selector) => page.root.querySelectorAll(selector);
const field = (page, name) => page.snapshot().fields[name];
const controls = page => page.snapshot().controls;
const visible = page => page.snapshot().text;
const status = page => q(page, '[data-learning-status]').textContent;
const label = (page, name) => q(page, `[data-learning-field="${name}"]`).children[0].textContent;
const control = (page, name) => qa(page, '[data-learning-control]').find(node => node.getAttribute('data-learning-control') === name);
const lastCommand = page => page.commands.at(-1);
const headings = (page, tag) => qa(page, tag).map(node => node.textContent);
const option = (version, status, tr = EN) => tr.t('learning.plan.shortlistOption', {version, status: tr.t(`learning.shortlistStatus.${status}`)});
const PLAN_LABELS = {objective: 'Sales objective / planning purpose', outcome_definition: 'Proposed outcome definition',
  intended_source: 'Intended outcome source', source_owner: 'Source owner', listing: 'Listing / SKU context', currency: 'Currency',
  period: 'Measurement period', baseline: 'Baseline', matching_approach: 'Account-to-campaign and order matching',
  attribution_assumptions: 'Attribution assumptions / window'};

test('the record: each fixture has its manifest hash, and the eight base states have their recorded status', () => {
  const listed = readFileSync(new URL('MANIFEST.sha256', FIXTURES), 'utf8').trim().split('\n').map(line => line.split('  '));
  assert.equal(listed.length, 10);
  for (const [hash, name] of listed) assert.equal(createHash('sha256').update(readFileSync(new URL(name, FIXTURES))).digest('hex'), hash, name);
  assert.deepEqual(STATUSES, {history: 200, 'malformed-campaign': 404, 'no-shortlist': 200, 'older-brief': 200, 'one-shortlist': 200,
    'refused-note': 422, 'refused-plan': 409, 'unknown-campaign': 404});
});

test('P01-P04, P47-P48: the header, the title and the notice; the P1 view is translated', async () => {
  const base = legacy('one-shortlist'), page = await open();
  await item('P01', base, /href="\/\?campaign=[0-9a-f-]{36}">← Campaign and shortlist history/, () => {
    assert.equal(EN.t('learning.back'), '← Campaign and shortlist history');
    assert.deepEqual(page.snapshot().links[0], [`/?campaign=${CID}`, EN.t('learning.back')]);
  });
  await item('P02', base, '<p class="eyebrow">Measurement and learning</p>', () => {
    assert.equal(q(page, '[class="eyebrow"]').textContent, 'Measurement and learning');
  });
  await item('P03', base, '<h1>Record intent, prerequisites and feedback.</h1>', () => {
    assert.deepEqual(headings(page, 'h1'), [EN.t('learning.title')]);
    assert.equal(EN.t('learning.title'), 'Record intent, prerequisites and feedback.');
  });
  const strong = 'Proposed measurement only';
  const body = 'No outcome access is verified. Views and engagement do not produce revenue, conversion or lift.';
  await item('P04', base, [strong, body], async () => {
    const missing = setupLearning({view: 'campaign', id: 'not-a-uuid', routes: {}});
    await missing.settle();
    for (const shown of [page, await open({[LR1]: noShortlist()}), missing]) {
      const notice = q(shown, '[data-learning-notice]');
      assert.deepEqual([notice.children[0].textContent, notice.children[1].textContent], [strong, body]);
    }
    assert.deepEqual([EN.t('learning.notice.proposedOnly'), EN.t('learning.notice.proposedOnlyBody')], [strong, body]);
  });
  await item('P47', base, '<title>Measurement and learning · Social Marketing Intelligence</title>', () => {
    assert.equal(EN.t('learning.eyebrow'), 'Measurement and learning');
  });
  await item('P48', base, ['data-i18n="shell.legacyNote"', '<div class="legacy-content" lang="en">'], async () => {
    const korean = await open({}, {locale: 'ko'});
    assert.deepEqual(headings(korean, 'h1'), [KO.t('learning.title')]);
    assert.notEqual(KO.t('learning.title'), EN.t('learning.title'));
    assert.equal(q(korean, '[data-learning-field="plan.objective"]').children[0].textContent, KO.t('learning.plan.field.objective'));
  });
});

test('P05-P08, P52, P55-P57, P65, P72: the plan form, its hidden values as LC1 keys and the refused plan', async () => {
  const base = legacy('one-shortlist'), refused = legacy('refused-plan');
  await item('P05', refused, 'Another plan revision was saved.', async () => {
    assert.ok(refused.html.indexOf('class="notice error"') < refused.html.indexOf('<form'));
    const page = await open({[POST_PLAN]: R('planVersionConflict')});
    await page.act({edit: 'plan.objective', value: 'Edited objective'});
    await page.act({click: 'plan.submit'});
    assert.equal(status(page), LEARNING_MAPS.reason.measurement_plan_version_conflict(EN));
  });
  const page = await open();
  await item('P06', base, '<h2>Propose a measurement plan</h2>', () => {
    assert.equal(q(page, '[data-learning-form-heading="plan"]').textContent, 'Propose a measurement plan');
  });
  await item('P07 P55 P72', base, ['name="request_id"', 'name="expected_version" value="0"', 'name="brief_id"', 'name="shortlist_id"'], async () => {
    await page.act({edit: 'plan.objective', value: 'Edited objective'});
    await page.act({click: 'plan.submit'});
    const [route, body] = lastCommand(page);
    assert.equal(route, LR2);
    assert.match(body.request_id, /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/);
    assert.ok(Number.isSafeInteger(body.expected_head));
    assert.equal(body.expected_head, RECORDED.campaign.data.plan_head);
    assert.deepEqual([body.payload.brief_id, body.payload.shortlist_id], [BRIEF.brief_id, SID]);
    assert.equal(RECORDED.planInvalid.error.reason, 'invalid_learning_payload');
  });
  await item('P56', errorPage('invalid_form'), 'The submitted form is invalid. Check the fields below or reopen the page.', async () => {
    const sent = await open();
    await sent.act({edit: 'plan.objective', value: 'Edited objective'});
    await sent.act({click: 'plan.submit'});
    await sent.act({edit: 'note.text', value: 'Human note'});
    await sent.act({click: 'note.submit'});
    const [plan, note] = sent.commands.map(([, body]) => body);
    assert.deepEqual(Object.keys(plan).sort(), ['expected_head', 'payload', 'request_id']);
    assert.deepEqual(Object.keys(plan.payload).sort(), ['brief_id', 'plan', 'shortlist_id']);
    assert.deepEqual(Object.keys(plan.payload.plan).sort(), [...PLAN_TEXT_FIELDS, 'gaps', 'product_ids'].sort());
    assert.deepEqual(Object.keys(note.payload).sort(), ['shortlist_id', 'support_ids', 'text']);
    assert.deepEqual([RECORDED.routerRefused.error.code, RECORDED.planInvalid.error.reason], ['invalid_request', 'invalid_learning_payload']);
  });
  await item('P08', legacy('history'), /<option value="[0-9a-f-]{36}" selected>Revision 2 · draft<\/option>/, async () => {
    const two = await empty({[LR1]: twoShortlists()});
    const select = control(two, 'plan.shortlist');
    assert.deepEqual(select.children.map(node => node.textContent), [option(1, 'generated'), option(2, 'draft')]);
    assert.equal(select.value, SECOND);
    assert.equal(option(1, 'generated'), `Revision 1 · ${EN.t('learning.shortlistStatus.generated')}`);
  });
  await item('P52 P57 P65', refused, ['Typed objective', ' aprilskin-hero-cushion ,  typed-product ', ERRORS.measurement_plan_version_conflict], async () => {
    const ids = html => html.match(/action="[^"]+\/plans">.*?name="request_id" value="([^"]+)"/)[1];
    assert.equal(ids(refused.html), ids(base.html));
    const typed = await open({[POST_PLAN]: R('planVersionConflict')});
    await typed.act({edit: 'plan.objective', value: 'Typed objective'});
    await typed.act({edit: 'plan.products', value: ' aprilskin-hero-cushion ,  typed-product '});
    await typed.act({click: 'plan.submit'});
    const first = lastCommand(typed)[1].request_id;
    assert.equal(EN.t('learning.reason.measurement_plan_version_conflict'), ERRORS.measurement_plan_version_conflict);
    assert.equal(status(typed), ERRORS.measurement_plan_version_conflict);
    assert.deepEqual([field(typed, 'plan.objective'), field(typed, 'plan.products')], ['Typed objective', ' aprilskin-hero-cushion ,  typed-product ']);
    await typed.act({click: 'plan.submit'});
    assert.notEqual(lastCommand(typed)[1].request_id, first);
  });
});

test('P09-P25, P54, P66, P67, P74: the plan fields, their rule, defaults, gaps and the submit', async () => {
  const base = legacy('one-shortlist'), page = await empty();
  for (const [index, name] of PLAN_TEXT_FIELDS.entries()) {
    const id = `P${String(9 + index).padStart(2, '0')}`;
    await item(id, base, `<label>${PLAN_LABELS[name]}<textarea rows="2" name="${name}"`, () => {
      assert.equal(label(page, `plan.${name}`), PLAN_LABELS[name]);
      assert.equal(EN.t(`learning.plan.field.${name}`), PLAN_LABELS[name]);
      assert.equal(control(page, `plan.${name}`).getAttribute('rows'), '2');
    });
  }
  await item('P19 P66 P67', base, ['name="objective" required', 'name="outcome_definition" required', 'name="gaps" rows="3" required'], async () => {
    assert.equal(errorPage('measurement_plan_requires_gaps').text, 'Record known missing measurement prerequisites; outcome access has not been verified.');
    assert.equal(ERRORS['invalid_measurement_plan.objective'], 'Check the required field: objective');
    for (const name of ['objective', 'outcome_definition', 'gaps']) assert.ok(control(page, `plan.${name}`).hasAttribute('required'), name);
    const blank = await empty();
    await blank.act({edit: 'plan.outcome_definition', value: 'Orders'});
    assert.ok(controls(blank).includes('plan.submit'));
    await blank.act({edit: 'plan.objective', value: ' \u3000 '});
    assert.ok(!controls(blank).includes('plan.submit'));
    assert.equal(q(blank, '[data-learning-problem="plan.objective"]').textContent, EN.t('learning.form.required'));
    await blank.act({edit: 'plan.objective', value: 'Objective'});
    await blank.act({edit: 'plan.gaps', value: '\n  \n'});
    assert.ok(!controls(blank).includes('plan.submit'));
    for (const code of ['measurement_plan_requires_gaps', 'invalid_measurement_plan']) {
      assert.notEqual(LEARNING_MAPS.reason[code](EN), `learning.reason.${code}`, code);
    }
  });
  await item('P20', base, 'placeholder="Unknown / not yet agreed"', () => {
    assert.equal(EN.t('learning.plan.unknownPlaceholder'), 'Unknown / not yet agreed');
    for (const name of PLAN_TEXT_FIELDS.slice(2)) assert.equal(control(page, `plan.${name}`).getAttribute('placeholder'), 'Unknown / not yet agreed', name);
  });
  await item('P21 P22 P23', base, [`>${BRIEF.objective}</textarea>`, `name="product_ids" value="${BRIEF.product_ids.join(', ')}"`,
    'Outcome data access is unverified.\nNo commercial baseline supplied.'], async () => {
    assert.equal(field(page, 'plan.objective'), BRIEF.objective);
    for (const name of PLAN_TEXT_FIELDS.slice(1)) assert.equal(field(page, `plan.${name}`), '', name);
    assert.equal(field(page, 'plan.products'), BRIEF.product_ids.join(', '));
    assert.equal(field(page, 'plan.gaps'), 'Outcome data access is unverified.\nNo commercial baseline supplied.');
    const korean = await empty({}, {locale: 'ko'});
    assert.equal(field(korean, 'plan.gaps'), [KO.t('learning.plan.defaultGap.access'), KO.t('learning.plan.defaultGap.baseline')].join('\n'));
    const latest = RECORDED.plans.data.plans[0].document, full = await open();
    assert.deepEqual([field(full, 'plan.objective'), field(full, 'plan.outcome_definition'), field(full, 'plan.products'), field(full, 'plan.gaps')],
      [latest.objective, latest.outcome_definition, latest.product_ids.join(', '), latest.gaps.join('\n')]);
    const older = await open({[LR1]: olderBrief()});
    assert.equal(q(older, '[data-learning-form="plan"]'), null);
    await full.act({edit: 'plan.products', value: ' aprilskin-hero-cushion ,, '});
    await full.act({click: 'plan.submit'});
    assert.deepEqual(lastCommand(full)[1].payload.plan.product_ids, ['aprilskin-hero-cushion']);
  });
  await item('P24 P25', base, ['These are human proposals. Missing sources, identifiers, unmatched orders and overlapping touches remain gaps.',
    '<button type="submit">Save proposed plan revision</button>'], async () => {
    assert.ok(visible(page).includes('These are human proposals. Missing sources, identifiers, unmatched orders and overlapping touches remain gaps.'));
    await page.act({edit: 'plan.outcome_definition', value: 'Orders'});
    assert.equal(control(page, 'plan.submit').textContent, 'Save proposed plan revision');
  });
  await item('P54', legacy('history'), 'Baseline Unknown', async () => {
    const sent = await open();
    await sent.act({edit: 'plan.currency', value: '  JPY \u3000'});
    await sent.act({edit: 'plan.baseline', value: '   '});
    await sent.act({click: 'plan.submit'});
    const plan = lastCommand(sent)[1].payload.plan;
    assert.deepEqual([plan.currency, plan.baseline], ['JPY', null]);
    await sent.act({edit: 'note.text', value: '  spaced note  '});
    await sent.act({click: 'note.submit'});
    assert.equal(lastCommand(sent)[1].payload.text, '  spaced note  ');
  });
  await item('P74', legacy('history'), 'Known gaps', async () => {
    const history = legacy('history').html, articles = history.slice(history.indexOf('Plan revision history'));
    assert.ok(!articles.slice(0, articles.indexOf('Decision note history')).includes('Product references'));
    const plan = (await open({[LR2]: plansWith(items => { items[0].document.product_ids = ['aprilskin-hero-cushion']; })}))
      .root.querySelectorAll('[data-learning-plan]')[0];
    const facts = Object.fromEntries(plan.querySelectorAll('[data-learning-fact]').map(node => [node.children[0].textContent, node.children[1].textContent]));
    assert.equal(facts[EN.t('learning.plan.field.product_ids')], 'aprilskin-hero-cushion');
  });
});

test('P26-P32, P64: the empty plan state and the note form', async () => {
  const none = legacy('no-shortlist'), base = legacy('history');
  await item('P26', none, ['Select a relevant shortlist first',
    'A proposed plan pins the current brief and one of its saved shortlist revisions. An empty/deferred shortlist is valid.'], async () => {
    for (const page of [await open({[LR1]: noShortlist()}), await open({[LR1]: olderBrief()})]) {
      const panel = q(page, '[data-learning-panel="needShortlist"]');
      assert.deepEqual(panel.children.map(node => node.textContent), [EN.t('learning.plan.needShortlist'), EN.t('learning.plan.needShortlistBody')]);
      assert.equal(EN.t('learning.plan.needShortlist'), 'Select a relevant shortlist first');
    }
    assert.ok(legacy('older-brief').text.includes('Select a relevant shortlist first'));
  });
  await item('P27', base, '/notes"><h2>Add a human decision note</h2>', async () => {
    assert.ok(!none.html.includes('Add a human decision note'));
    assert.equal(q(await open({[LR1]: noShortlist()}), '[data-learning-form="note"]'), null);
    assert.notEqual(q(await open(), '[data-learning-form="note"]'), null);
  });
  const page = await open({[LR1]: twoShortlists()});
  await item('P28', base, '<h2>Add a human decision note</h2>', () => {
    assert.equal(q(page, '[data-learning-form-heading="note"]').textContent, 'Add a human decision note');
  });
  await item('P29 P64', base, /notes">.*<option value="[0-9a-f-]{36}">Revision 1 · generated<\/option><option value="[0-9a-f-]{36}" selected>Revision 2 · draft/s, async () => {
    const select = control(page, 'note.shortlist');
    assert.deepEqual([select.children.length, select.value], [2, SECOND]);
    const older = control(await open({[LR1]: olderBrief()}), 'note.shortlist');
    assert.deepEqual(older.children.map(node => node.textContent), [option(1, 'generated')]);
    const many = await open({[LR1]: campaignWith(data => Object.assign(data, {shortlists_truncated: true, shortlist_count: 75}))});
    assert.equal(q(many, '[data-learning-note="moreShortlists"]').textContent, EN.t('learning.form.moreShortlists', {count: 75}));
  });
  await item('P30 P31 P32', base, ['<textarea name="text" required rows="3">', 'Feedback, assumptions or learning',
    'Human input, not an independently verified outcome. The shortlist support governs copied note text.', '<button type="submit">Record decision note</button>'], async () => {
    const text = control(page, 'note.text');
    assert.deepEqual([text.getAttribute('rows'), text.hasAttribute('required'), label(page, 'note.text')], ['3', true, 'Feedback, assumptions or learning']);
    assert.ok(!controls(page).includes('note.submit'));
    assert.ok(visible(page).includes('Human input, not an independently verified outcome. The shortlist support governs copied note text.'));
    await page.act({edit: 'note.text', value: 'Human note'});
    assert.equal(control(page, 'note.submit').textContent, 'Record decision note');
  });
});

test('P33-P46, P59: the plan and note histories', async () => {
  const base = legacy('history'), none = legacy('no-shortlist'), page = await open();
  const plans = RECORDED.plans.data.plans, notes = RECORDED.notes.data.notes;
  assert.equal(plans.length, 2);
  assert.equal(notes.length, 2);
  await item('P33 P34', base, ['<h2>Plan revision history</h2>', /<h3>Plan 2 · proposed<\/h3>.*<h3>Plan 1 · proposed<\/h3>/s], () => {
    assert.ok(headings(page, 'h2').includes('Plan revision history'));
    assert.deepEqual(qa(page, '[data-learning-plan]').map(node => node.children[0].textContent), ['Plan 2 · proposed', 'Plan 1 · proposed']);
  });
  await item('P35 P43 P59', base, /<small>local-marketer · \d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d+\+00:00<\/small>/, () => {
    const lines = qa(page, '[data-learning-attribution]');
    assert.equal(lines.length, plans.length + notes.length);
    for (const [line, recorded] of lines.map((node, index) => [node, [...plans, ...notes][index]])) {
      assert.equal(line.children[0].textContent, 'local-marketer');
      const time = line.querySelector('time');
      assert.equal(time.getAttribute('datetime'), recorded.recorded_at);
      assert.notEqual(time.textContent, recorded.recorded_at);
    }
  });
  await item('P36', base, 'Outcome access: not verified · No measured results', () => {
    const lines = qa(page, '[data-learning-outcomes]');
    assert.equal(lines.length, plans.length);
    for (const line of lines) assert.equal(line.textContent, 'Outcome access: not verified · No measured results');
  });
  await item('P37', base, /<dt>Intended outcome source<\/dt><dd>Unknown<\/dd>/, async () => {
    const odd = await open({[LR2]: plansWith(items => Object.assign(items[0].document, {baseline: '', period: {state: 'unreadable', code: 'learning_value_unreadable'}}))});
    const values = Object.fromEntries(qa(odd, '[data-learning-plan]')[0].querySelectorAll('[data-learning-fact]').map(node => [node.children[0].textContent, node.children[1].textContent]));
    assert.deepEqual([values['Intended outcome source'], values.Baseline, values['Measurement period']],
      [EN.t('learning.value.unknown'), EN.t('learning.value.unknown'), EN.t('learning.value.unreadable')]);
    assert.equal(EN.t('learning.value.unknown'), 'Unknown');
    assert.equal(values['Sales objective / planning purpose'], plans[0].document.objective);
  });
  await item('P38', base, '<h3>Known gaps</h3><ul><li>Outcome data access is unverified.</li>', () => {
    const first = qa(page, '[data-learning-plan]')[0];
    assert.equal(first.querySelector('h4').textContent, 'Known gaps');
    assert.deepEqual(first.querySelector('[data-learning-gaps]').children.map(node => node.textContent), plans[0].document.gaps);
  });
  await item('P39 P45', base, /href="\/\?view=shortlist&amp;campaign=[0-9a-f-]{36}&amp;shortlist=[0-9a-f-]{36}">Pinned shortlist<\/a> · Brief: [0-9a-f-]{36}/, () => {
    const pinned = page.snapshot().links.filter(([, text]) => text === 'Pinned shortlist');
    assert.equal(pinned.length, plans.length + notes.length);
    for (const [href] of pinned) assert.equal(href, `/?view=shortlist&campaign=${CID}&shortlist=${SID}`);
    assert.ok(visible(page).includes(EN.t('learning.plan.brief', {brief: plans[0].brief_id})));
    assert.equal(EN.t('learning.plan.brief', {brief: 'x'}), 'Brief: x');
  });
  const blank = await empty();
  await item('P40 P46', none, ['No plan recorded yet.', 'No decision notes recorded yet.'], () => {
    assert.ok(visible(blank).includes('No plan recorded yet.') && visible(blank).includes('No decision notes recorded yet.'));
  });
  await item('P41 P42', base, ['<h2>Decision note history</h2>', /<h3>Note 2 · human supplied<\/h3>.*<h3>Note 1 · human supplied<\/h3>/s], () => {
    assert.ok(headings(page, 'h2').includes('Decision note history'));
    assert.deepEqual(qa(page, '[data-learning-note-item]').map(node => node.children[0].textContent), ['Note 2 · human supplied', 'Note 1 · human supplied']);
  });
  await item('P44', base, ['<p>not verified sales lift</p>', '<p>Note text unavailable; source support requires review.</p>'], async () => {
    assert.ok(visible(page).includes('not verified sales lift') && visible(page).includes('Aster는 좋음'));
    const withdrawn = await open({[LR3]: R('notesWithdrawn')});
    assert.deepEqual(qa(withdrawn, '[data-learning-note-withheld]').map(node => node.textContent), [EN.t('learning.note.unavailable'), EN.t('learning.note.unavailable')]);
    assert.ok(!visible(withdrawn).includes('Aster는 좋음'));
    const review = R('notes');
    review.data.notes[0] = {...review.data.notes[0], support_state: 'review_required', text: null};
    const required = await open({[LR3]: review});
    assert.equal(q(required, '[data-learning-note-withheld]').textContent, EN.t('learning.note.reviewRequired'));
  });
});

test('P49-P51, P53, P58, P60-P62, P68-P70: the protections, the answers and the recovery steps', async () => {
  const base = legacy('one-shortlist');
  await item('P49', base, 'name="csrf"', async () => {
    const page = await open();
    assert.equal(qa(page, 'input').filter(node => node.getAttribute('name') === 'csrf').length, 0);
    assert.equal(RECORDED.csrfRequired.error.code, 'csrf_required');
  });
  for (const [id, form, route, edit] of [['P50', 'plan', LR2, null], ['P51', 'note', LR3, 'Human note']]) {
    await item(id, base, new RegExp(`method="post" action="/campaigns/[0-9a-f-]{36}/${form === 'plan' ? 'plans' : 'notes'}"`), async () => {
      const page = await open();
      await page.act(edit ? {edit: 'note.text', value: edit} : {edit: 'plan.objective', value: 'Edited objective'});
      const before = page.reads.filter(read => read === LR1).length;
      await page.act({click: `${form}.submit`});
      assert.equal(lastCommand(page)[0], route);
      assert.deepEqual(page.history.pushed, []);
      assert.ok(page.reads.filter(read => read === LR1).length > before);
      assert.equal(status(page), EN.t(`learning.receipt.${form === 'plan' ? 'proposed' : 'recorded'}`));
    });
  }
  await item('P53', legacy('history'), 'Revision 2 · draft', async () => {
    const korean = await open({[LR1]: twoShortlists()}, {locale: 'ko'});
    const labels = control(korean, 'plan.shortlist').children.map(node => node.textContent);
    assert.deepEqual(labels, [option(1, 'generated', KO), option(2, 'draft', KO)]);
    assert.ok(labels.every(text => !/generated|draft/.test(text)));
  });
  const note = async (answer, text = 'Typed note text') => {
    const page = await open({[POST_NOTE]: answer});
    await page.act({edit: 'note.text', value: text});
    await page.act({click: 'note.submit'});
    return page;
  };
  await item('P58', errorPage('decision_note_version_conflict'), 'Another decision note was recorded.', async () => {
    const page = await note(R('noteVersionConflict'));
    assert.equal(EN.t('learning.reason.decision_note_version_conflict'), ERRORS.decision_note_version_conflict);
    assert.equal(status(page), ERRORS.decision_note_version_conflict);
    assert.equal(field(page, 'note.text'), 'Typed note text');
  });
  const refusedNote = legacy('refused-note');
  await item('P60 P69', refusedNote, [ERRORS.decision_note_support_unavailable, '<textarea name="text" required rows="3"></textarea>'], async () => {
    assert.ok(!refusedNote.html.includes('SOURCE_DEPENDENT_TYPED_TEXT'));
    for (const [answer, reason] of [[R('supportUnavailable'), 'decision_note_support_unavailable'], [R('referenceMismatch'), 'planning_reference_mismatch'],
      [R('shortlistNotFound'), 'shortlist_not_found']]) {
      const page = await note(answer);
      assert.equal(field(page, 'note.text'), '', reason);
      assert.equal(status(page), LEARNING_MAPS.reason[reason](EN), reason);
      assert.ok(!JSON.stringify(page.snapshot().text).includes('Typed note text'), reason);
    }
    assert.equal(EN.t('learning.reason.decision_note_support_unavailable'), ERRORS.decision_note_support_unavailable);
  });
  await item('P61', errorPage('planning_reference_mismatch'), 'Choose a shortlist from this campaign and, for plans, the current brief.', () => {
    assert.equal(EN.t('learning.reason.planning_reference_mismatch'), ERRORS.planning_reference_mismatch);
  });
  await item('P62', errorPage('brief_version_conflict'), 'The brief changed while this page was open.', () => {
    assert.equal(EN.t('learning.reason.brief_version_conflict'), ERRORS.brief_version_conflict);
  });
  await item('P68', legacy('unknown-campaign'), 'This record or reference was not found.', () => {
    assert.equal(ERRORS.shortlist_not_found, 'This record or reference was not found.');
    const missing = Object.keys(LEARNING_MAPS.reason).filter(code => code.endsWith('_not_found'));
    assert.ok(missing.length >= 3);
    for (const code of missing) assert.equal(LEARNING_MAPS.reason[code](EN), EN.t(`learning.reason.${code}`), code);
  });
  await item('P70', errorPage('database_unavailable'), 'The local database is unavailable or needs setup.', async () => {
    const reads = await open({[LR1]: R('unavailable')});
    assert.equal(q(reads, '[data-learning-state]').textContent, EN.t('learning.readFailed'));
    const command = await open({[POST_PLAN]: R('unavailable')});
    await command.act({edit: 'plan.objective', value: 'Edited objective'});
    await command.act({click: 'plan.submit'});
    assert.equal(status(command), EN.t('learning.uncertain'));
    assert.ok(controls(command).includes('plan.resend'));
  });
});

test('P63: an unknown or malformed campaign shows learning.notFound; a malformed one sends no read', async () => {
  await item('P63', legacy('unknown-campaign'), ['<strong>Action needs attention</strong>', 'campaign_not_found'], async () => {
    assert.ok(legacy('malformed-campaign').html.includes('record_not_found'));
    const malformed = setupLearning({view: 'campaign', id: 'not-a-campaign', routes: {}});
    await malformed.settle();
    assert.deepEqual(malformed.reads, []);
    assert.equal(q(malformed, '[data-learning-state]').textContent, EN.t('learning.notFound'));
    const unknown = await open({[LR1]: R('campaignNotFound')});
    assert.equal(q(unknown, '[data-learning-state]').textContent, EN.t('learning.notFound'));
  });
});

test('E126, E197: each item of the parity map has its test; the drop decisions P63, P64 and P65 assert their rows', () => {
  const missing = ALL.filter(id => !covered.has(id) && !SERVER_ITEMS.includes(id));
  assert.deepEqual(missing, []);
  for (const id of ['P63', 'P64', 'P65']) assert.ok(covered.has(id), id);
});
