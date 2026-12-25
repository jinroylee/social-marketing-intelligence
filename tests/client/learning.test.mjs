/** S30 AC1, AC14, AC16, AC18, AC19: the P1 screen over a stub server. The bodies are the recorded real responses of
 * `learning-values.mjs`; the clock is fake, the freshness controller, the translator and the API client are real. */
import assert from 'node:assert/strict';
import {test} from 'node:test';

import {pageKey, pathView, readAddress} from '../../src/smi_review/static/client/learning.mjs';
import {setupLearning} from './learning-render.mjs';
import {RECORDED} from './learning-values.mjs';

const copy = value => structuredClone(value);
const R = name => copy(RECORDED[name]);
const CID = RECORDED.campaign.data.campaign_id;
const SID = RECORDED.campaign.data.shortlists[0].shortlist_id;
const PID = RECORDED.packet.data.packet_id;
const MARKER = {state: 'unreadable', code: 'learning_value_unreadable'};
const LR1 = `/learning/campaigns/${CID}`, LR2 = `${LR1}/plans`, LR3 = `${LR1}/notes`, LR4 = `/learning/packets?campaign=${CID}`, LR5 = `/learning/packets/${PID}`;
const POST_PLAN = `POST ${LR2}`, POST_NOTE = `POST ${LR3}`, POST_PACKET = 'POST /learning/packets';

function routes(extra = {}) {
  return {[LR1]: R('campaign'), [LR2]: R('plans'), [LR3]: R('notes'), [LR4]: R('packetsCampaign'), [LR5]: R('packet'),
    [POST_PLAN]: R('planProposed'), [POST_NOTE]: R('noteRecorded'), [POST_PACKET]: R('packetExported'), ...extra};
}
async function campaign(extra = {}, options = {}) {
  const page = setupLearning({view: 'campaign', id: CID, routes: routes(extra), ...options});
  await page.settle();
  return page;
}
const text = page => page.snapshot().text.join('\n');
const count = (page, path) => page.reads.filter(read => read === path).length;
/** A deferred answer: `route()` gives the promise; `resolve(value)` answers it. */
function later() {
  let resolve;
  const promise = new Promise(done => { resolve = done; });
  return {route: () => promise, resolve};
}

test('AC1, E03, E04: a malformed ID shows learning.notFound with no read; an unknown campaign or packet shows it after a 404', async () => {
  for (const [view, id] of [['campaign', 'not-a-uuid'], ['campaign', CID.toUpperCase()], ['packet', `{${PID}}`], ['packet', null], ['other', CID]]) {
    const page = setupLearning({view, id, routes: routes()});
    await page.settle();
    assert.deepEqual(page.reads, [], `${view} ${id}`);
    assert.match(text(page), /This campaign or packet was not found\./);
    page.screen.close();
  }
  const unknown = await campaign({[LR1]: R('campaignNotFound')});
  assert.match(text(unknown), /This campaign or packet was not found\./);
  const packet = setupLearning({view: 'packet', id: PID, routes: {[LR5]: R('packetNotFound')}});
  await packet.settle();
  assert.match(text(packet), /This campaign or packet was not found\./);
  assert.deepEqual(readAddress('campaign', 'x'), {view: null, id: null});
  assert.deepEqual(pathView(`/campaigns/${CID}/planning`), {view: 'campaign', id: CID});
  assert.deepEqual(pathView('/learning'), {view: 'index', id: null});
  assert.equal(pathView('/costs'), null);
});

test('AC14, AC19: the campaign view shows the context, both forms, both histories, the packets and one key for each open read', async () => {
  const page = await campaign({[LR1]: R('campaignAfter')});
  const shot = page.snapshot();
  assert.deepEqual(page.keys, [`learning-campaign:${CID}`, `learning-plans:${CID}:`, `learning-notes:${CID}:`, `learning-packets:${JSON.stringify([CID, null])}`]);
  assert.deepEqual(page.reads.sort(), [LR1, LR2, LR3, LR4].sort());
  const all = shot.text.join('\n');
  for (const expected of ['Record intent, prerequisites and feedback.', 'Proposed measurement only', 'Propose a measurement plan',
    'Add a human decision note', 'Plan revision history', 'Decision note history', 'Review packets of this campaign', 'Exported packets: 1']) {
    assert.ok(all.includes(expected), expected);
  }
  assert.equal(shot.text.filter(item => item === 'Outcome access: not verified · No measured results').length, 2);
  assert.equal(shot.text.filter(item => / · proposed$/.test(item)).length, 2);
  assert.equal(shot.text.filter(item => / · human supplied$/.test(item)).length, 2);
  assert.ok(shot.links.some(([href, label]) => href === `/?campaign=${CID}` && label === '← Campaign and shortlist history'));
  assert.ok(shot.links.some(([href, label]) => href === `/?view=shortlist&campaign=${CID}&shortlist=${SID}` && label === 'Pinned shortlist'));
  assert.ok(shot.links.some(([href]) => href === `/learning/packets/${PID}`));
  assert.ok(shot.controls.includes(`export:${SID}.confirmExport`) && !shot.controls.includes(`export:${SID}.submit`), 'R12: a shortlist with a packet asks first');
  assert.ok(all.includes('Aster는 좋음'));
});

test('E97, E124: a plan receipt ends the draft and sends exactly one LR1 and one LR2 read, by URL', async () => {
  const page = await campaign();
  const before = [count(page, LR1), count(page, LR2), count(page, LR3), count(page, LR4)];
  await page.act({edit: 'plan.objective', value: 'A new objective'});
  await page.act({click: 'plan.submit'});
  assert.deepEqual([count(page, LR1), count(page, LR2), count(page, LR3), count(page, LR4)], [before[0] + 1, before[1] + 1, before[2], before[3]]);
  const [path, body] = page.commands[0];
  assert.equal(path, LR2);
  assert.equal(body.expected_head, 0);
  assert.equal(body.payload.plan.objective, 'A new objective');
  const shot = page.snapshot();
  assert.ok(shot.text.includes('Plan saved as proposed.'));
  assert.notEqual(shot.fields['plan.objective'], 'A new objective', 'e1: the draft ends');
  assert.equal(shot.focus, 'heading:plan', 'AC18: the submit control left, so the focus is on the form heading');
});

test('E113, E99: a lost plan answer offers only resend and discard; the resend sends the same bytes and gets duplicate; no checkSaved', async () => {
  const page = await campaign({[POST_PLAN]: [null, R('planDuplicate')]});
  await page.act({edit: 'plan.objective', value: 'Lost objective'});
  await page.act({click: 'plan.submit'});
  let shot = page.snapshot();
  assert.ok(shot.text.includes('The result of this request is not known. Send the same request again, or discard it.'));
  assert.ok(shot.controls.includes('plan.resend') && shot.controls.includes('plan.discard') && !shot.controls.includes('plan.submit'));
  assert.ok(!shot.controls.some(name => /check/i.test(name)), 'S30-G38: no checkSaved control');
  await page.act({click: 'plan.resend'});
  assert.equal(page.commands.length, 2);
  assert.deepEqual(page.commands[1], page.commands[0], 'R2: the same request ID and body');
  shot = page.snapshot();
  assert.ok(shot.text.includes('This request was already saved.'));
  assert.ok(!shot.controls.includes('plan.resend'));
});

test('E100: a version conflict keeps the draft and the reason text; the next submit has a new request ID', async () => {
  const page = await campaign({[POST_PLAN]: [R('planVersionConflict'), R('planProposed')]});
  await page.act({edit: 'plan.objective', value: 'Kept objective'});
  await page.act({click: 'plan.submit'});
  const shot = page.snapshot();
  assert.equal(shot.fields['plan.objective'], 'Kept objective');
  assert.ok(shot.text.includes('Another plan revision was saved. Your edits remain below; reopen the current history before saving again.'));
  await page.act({click: 'plan.submit'});
  assert.notEqual(page.commands[1][1].request_id, page.commands[0][1].request_id);
  assert.equal(page.commands[1][1].payload.plan.objective, 'Kept objective');
});

test('E101, P69: a note refused for its support, reference or shortlist loses its text in the state and the DOM and keeps the shortlist', async () => {
  const mismatch = R('supportUnavailable');
  mismatch.error.reason = 'planning_reference_mismatch';
  for (const answer of [R('supportUnavailable'), mismatch, R('shortlistNotFound')]) {
    const page = await campaign({[POST_NOTE]: answer});
    await page.act({edit: 'note.text', value: 'SECRET_NOTE_TEXT'});
    await page.act({click: 'note.submit'});
    const shot = page.snapshot();
    assert.equal(shot.fields['note.text'], '', answer.error.reason);
    assert.equal(shot.fields['note.shortlist'], SID);
    assert.ok(!JSON.stringify(shot.text).includes('SECRET_NOTE_TEXT') && !JSON.stringify(shot.fields).includes('SECRET_NOTE_TEXT'));
    page.screen.close();
  }
});

test('E106, R8: a locale change keeps the drafts, the uncertain command and the focus in the note text', async () => {
  const page = await campaign({[POST_PLAN]: null});
  await page.act({edit: 'plan.objective', value: 'Plan draft'});
  await page.act({click: 'plan.submit'});
  await page.act({edit: 'note.text', value: '메모 초안'});
  await page.act({locale: 'ko'});
  const shot = page.snapshot();
  assert.equal(shot.fields['plan.objective'], 'Plan draft');
  assert.equal(shot.fields['note.text'], '메모 초안');
  assert.ok(shot.controls.includes('plan.resend'));
  assert.equal(shot.focus, 'note.text');
  assert.ok(shot.text.includes('측정 계획 제안'));
  await page.act({click: 'plan.resend'});
  assert.deepEqual(page.commands[1], page.commands[0]);
});

test('E107, E118, R9: after a support withdrawal the next focus removes the note texts, keeps the attribution and the note draft', async () => {
  const page = await campaign({[LR3]: [R('notes'), R('notesWithdrawn')]});
  await page.act({edit: 'note.text', value: 'Draft kept'});
  const notesBefore = count(page, LR3);
  await page.act({focus: true});
  assert.equal(count(page, LR3), notesBefore + 1);
  const shot = page.snapshot();
  assert.ok(!shot.text.includes('Aster는 좋음') && !shot.text.includes('not verified sales lift'));
  assert.equal(shot.text.filter(item => item === 'Note text unavailable; source support is not available.').length, 2);
  assert.ok(shot.text.includes('local-marketer'), 'the safe attribution stays');
  assert.equal(shot.fields['note.text'], 'Draft kept');
  assert.deepEqual(page.history.pushed, []);
  assert.equal(page.location.assigned, undefined, 'no page load');
  const withheld = await campaign({[LR3]: [R('notes'), R('notesWithheld')]});
  await withheld.act({edit: 'note.text', value: 'Draft kept'});
  await withheld.act({focus: true});
  const after = withheld.snapshot();
  assert.ok(after.states.includes('withheld') && !after.text.includes('Aster는 좋음') && !after.text.includes('local-marketer · '));
  assert.equal(after.fields['note.text'], 'Draft kept');
});

test('E119, AC19: each timer tick reads each open key one time and nothing else', async () => {
  const page = await campaign({}, {intervalMs: 5_000});
  const before = [...page.reads];
  await page.act({tick: 5_000});
  const added = page.reads.slice(before.length).sort();
  assert.deepEqual(added, [LR1, LR2, LR3, LR4].sort());
  await page.act({focus: true});
  assert.deepEqual(page.reads.slice(before.length + 4).sort(), [LR1, LR2, LR3, LR4].sort());
});

test('E120, E121: the packet view removes original texts and review items after a withdrawal; an older answer never replaces a newer one', async () => {
  const page = setupLearning({view: 'packet', id: PID, routes: {[LR5]: [R('packet'), R('packetWithdrawn')]}});
  await page.settle();
  assert.ok(text(page).includes('쿠션 리필만 샀어요'));
  assert.ok(text(page).includes('This screen does not record reviews. A reviewer records a review with `tools/operational_quality.py record`.'));
  await page.act({focus: true});
  const shot = page.snapshot();
  // The recording withdraws the first observation only: its texts leave, the texts of the second observation stay.
  assert.ok(!shot.text.includes('쿠션 리필만 샀어요') && !shot.text.includes('Aster cushion review'));
  assert.ok(shot.text.includes('ケースだけ買い替えた'));
  assert.ok(!shot.text.includes('Synthetic translation, not verified truth.'), 'the review items leave');
  assert.ok(shot.text.includes('operator'), 'the record reviewer stays');

  const old = later();
  let calls = 0;
  const raced = setupLearning({view: 'packet', id: PID, routes: {[LR5]: () => (++calls === 1 ? old.route() : R('packetWithdrawn'))}});
  await raced.settle();
  await raced.act({pageshow: true});
  old.resolve(R('packet'));
  await raced.settle();
  assert.equal(calls, 2);
  assert.ok(!text(raced).includes('쿠션 리필만 샀어요'), 'the older answer does not apply');
});

test('E122: a withheld packet view does not clear the note history of the campaign', async () => {
  const page = await campaign({[LR5]: R('packetWithheld')});
  await page.act({click: `/learning/packets/${PID}`});
  assert.ok(page.snapshot().states.includes('withheld'));
  await page.act({back: `/campaigns/${CID}/planning`});
  assert.ok(text(page).includes('Aster는 좋음'));
});

test('E123: when the lease of note page 1 ends before page 2, the whole history is withheld', async () => {
  const first = R('notes'), second = R('notes');
  first.data.next_cursor = '1';
  first.display_valid_until = new Date(Date.parse(first.checked_at) + 8_000).toISOString();
  second.data.notes = [{...second.data.notes[0], note_id: '99999999-2222-4333-8444-555555555555', version: 1, text: 'SECOND_PAGE_NOTE'}];
  const page = await campaign({[LR3]: first, [`${LR3}?cursor=1`]: second}, {intervalMs: 15_000});
  await page.act({click: 'more-notes'});
  assert.ok(text(page).includes('SECOND_PAGE_NOTE'));
  await page.act({tick: 9_000});
  const shot = page.snapshot();
  assert.ok(shot.states.includes('withheld'));
  assert.ok(!shot.text.includes('SECOND_PAGE_NOTE') && !shot.text.includes('Aster는 좋음'));
});

test('E152: an R4 receipt read that answers after a newer LR1 read changes nothing', async () => {
  const delayed = later();
  const newer = R('campaign');
  newer.data.shortlists[0].version = 7;
  newer.data.plan_head = 1;
  let calls = 0;
  const page = await campaign({[LR1]: () => { calls += 1; return calls === 1 ? R('campaign') : calls === 2 ? delayed.route() : newer; }});
  await page.act({edit: 'plan.objective', value: 'Receipt race'});
  await page.act({click: 'plan.submit'});
  await page.act({focus: true});
  assert.ok(page.snapshot().links.some(([, label]) => label === 'Revision 7 · Generated'));
  delayed.resolve(R('campaign'));
  await page.settle();
  assert.ok(page.snapshot().links.some(([, label]) => label === 'Revision 7 · Generated'), 'the older R4 read does not replace the newer read');
  assert.ok(!page.snapshot().links.some(([, label]) => label === 'Revision 1 · Generated'));
});

test('E102, R5: an LR1 read below the receipt floor changes nothing on the screen', async () => {
  const start = async () => {
    const pending = [];
    let calls = 0;
    const page = await campaign({[LR1]: () => { calls += 1; if (calls === 1) return R('campaign'); const next = later(); pending.push(next); return next.route(); }});
    return {page, pending};
  };
  const other = () => {
    const body = R('campaign');
    body.data.brief = {...body.data.brief, brief_id: '77777777-2222-4333-8444-555555555555', objective: 'BRIEF TWO'};
    body.data.shortlists = [{...body.data.shortlists[0], shortlist_id: '33333333-2222-4333-8444-555555555555', version: 77}, ...body.data.shortlists];
    return body;
  };
  const revision = (page, version) => page.snapshot().links.some(([, label]) => label.startsWith(`Revision ${version} `));
  const save = async (page, form) => {
    await page.act(form === 'plan' ? {edit: 'plan.objective', value: 'Sent objective'} : {edit: 'note.text', value: 'Sent note'});
    await page.act({click: `${form}.submit`});
  };

  const {page, pending} = await start();
  const first = page.snapshot().fields['plan.objective'];
  await page.act({focus: true});  // read 2
  await save(page, 'plan');  // the receipt starts read 3
  assert.equal(pending.length, 2);
  pending[0].resolve(other());
  await page.settle();
  assert.ok(!revision(page, 77) && revision(page, 1), 'read 2 is below the floor');
  assert.equal(page.snapshot().fields['plan.objective'], first);
  pending[1].resolve(other());
  await page.settle();
  assert.ok(revision(page, 77), 'read 3 applies');
  assert.equal(page.snapshot().fields['plan.objective'], 'BRIEF TWO');

  const two = await start();
  await save(two.page, 'plan');  // read 2
  await save(two.page, 'note');  // read 3
  two.pending[0].resolve(other());
  await two.page.settle();
  assert.ok(!revision(two.page, 77), 'the read of the plan receipt is below the floor of the note receipt');
  two.pending[1].resolve(other());
  await two.page.settle();
  assert.ok(revision(two.page, 77));

  const lost = await start();
  await lost.page.act({focus: true});  // read 2
  await save(lost.page, 'plan');  // read 3
  lost.pending[1].resolve(R('unavailable'));
  lost.pending[0].resolve(other());
  await lost.page.settle();
  assert.ok(!revision(lost.page, 77) && revision(lost.page, 1), 'the values of read 1 stay');
  await lost.page.act({focus: true});  // read 4
  lost.pending[2].resolve(other());
  await lost.page.settle();
  assert.ok(revision(lost.page, 77));
});

test('E124, E195, R4: a receipt reads the first page again while an older read of that page is pending', async () => {
  const after = {
    plan: () => { const body = R('plans'); body.data.plans.unshift({...body.data.plans[0], version: 26, plan_id: '00000000-0000-4000-8000-000000000026'}); return body; },
    note: () => { const body = R('notes'); body.data.notes.unshift({...body.data.notes[0], version: 26, text: 'The saved note', note_id: '00000000-0000-4000-8000-000000000026'}); return body; },
    export: () => { const body = R('packetsCampaign'); body.data.packets.unshift({...body.data.packets[0], packet_id: '00000000-0000-4000-8000-000000000026'}); return body; },
  };
  const FORM = {
    plan: {list: LR2, before: 'plans', post: POST_PLAN, first: 'planProposed', duplicate: 'planDuplicate', edit: {edit: 'plan.objective', value: 'Sent objective'},
      submit: 'plan.submit', saved: shot => shot.text.some(item => /^Plan 26 /.test(item))},
    note: {list: LR3, before: 'notes', post: POST_NOTE, first: 'noteRecorded', duplicate: 'noteDuplicate', edit: {edit: 'note.text', value: 'The saved note'},
      submit: 'note.submit', saved: shot => shot.text.includes('The saved note')},
    export: {list: LR4, before: 'packetsCampaign', post: POST_PACKET, first: 'packetExported', duplicate: 'packetDuplicate', edit: null,
      submit: `export:${SID}.submit`, saved: shot => shot.links.some(([href]) => href === '/learning/packets/00000000-0000-4000-8000-000000000026')},
  };
  for (const [name, form] of Object.entries(FORM)) {
    for (const receipt of ['first', 'duplicate']) {
      for (const cause of ['focus', 'timer', 'none']) {
        const label = `${name} ${receipt} ${cause}`;
        const older = later();
        let calls = 0, saved = false;
        const page = await campaign({
          [form.list]: () => { calls += 1; return calls === 2 && cause !== 'none' ? older.route() : saved ? after[name]() : R(form.before); },
          [form.post]: () => { saved = true; return R(form[receipt]); },
        }, {intervalMs: 5_000});
        if (cause === 'focus') await page.act({focus: true});
        if (cause === 'timer') await page.act({tick: 5_000});
        if (form.edit) await page.act(form.edit);
        const before = {list: count(page, form.list), context: count(page, LR1)};
        await page.act({click: form.submit});
        assert.equal(count(page, LR1), before.context + 1, `${label}: one LR1 read`);
        older.resolve(R(form.before));
        await page.settle();
        assert.equal(count(page, form.list), before.list + 1, `${label}: one more read of the first page`);
        assert.ok(form.saved(page.snapshot()), `${label}: the saved item shows with no more focus or tick`);
        page.screen.close();
      }
    }
  }
  // The view closed before the older read ended: no request goes to the list that left the screen.
  const older = later();
  let calls = 0;
  const page = await campaign({[LR2]: () => { calls += 1; return calls === 2 ? older.route() : R('plans'); }});
  await page.act({focus: true});
  await page.act(FORM.plan.edit);
  await page.act({click: 'plan.submit'});
  await page.act({back: `/learning/packets/${PID}`});
  older.resolve(R('plans'));
  await page.settle();
  assert.equal(count(page, LR2), 2);
});

test('E103, AC23: the conflict recovery of the user guide sends the current head', async () => {
  const FORM = {plan: {post: POST_PLAN, conflict: 'planVersionConflict', saved: 'planProposed', field: 'plan.objective', head: 'plan_head'},
    note: {post: POST_NOTE, conflict: 'noteVersionConflict', saved: 'noteRecorded', field: 'note.text', head: 'note_head'}};
  for (const [name, form] of Object.entries(FORM)) {
    for (const discard of [true, false]) {
      const later_ = R('campaign');
      later_.data[form.head] = 1;
      const page = await campaign({[LR1]: [R('campaign'), later_], [form.post]: [R(form.conflict), R(form.saved)]});
      await page.act({edit: form.field, value: 'Kept text'});
      await page.act({click: `${name}.submit`});
      assert.equal(page.commands[0][1].expected_head, 0);
      if (discard) await page.act({click: `${name}.discard`});
      await page.act({focus: true});
      if (discard) await page.act({edit: form.field, value: 'Kept text'});
      await page.act({click: `${name}.submit`});
      assert.equal(page.commands[1][1].expected_head, discard ? 1 : 0, `${name}: ${discard ? 'after' : 'without'} a discard`);
    }
  }
});

test('E187, S30-G33: untouched default gaps follow the locale and are stored as shown; an edited gap stays', async () => {
  const korean = await campaign({[LR2]: R('plansEmpty')}, {locale: 'ko'});
  await korean.act({edit: 'plan.outcome_definition', value: '주문 수'});
  await korean.act({click: 'plan.submit'});
  assert.deepEqual(korean.commands[0][1].payload.plan.gaps, ['성과 데이터 접근은 확인되지 않았습니다.', '상업적 기준선이 제공되지 않았습니다.']);
  const page = await campaign({[LR2]: R('plansEmpty')}, {locale: 'ko'});
  await page.act({locale: 'en'});
  assert.equal(page.snapshot().fields['plan.gaps'], 'Outcome data access is unverified.\nNo commercial baseline supplied.');
  await page.act({edit: 'plan.gaps', value: 'Edited gap'});
  await page.act({locale: 'ko'});
  assert.equal(page.snapshot().fields['plan.gaps'], 'Edited gap');
});

test('E191: the index shows 20 campaigns and "more" for 5, a damaged field as its catalog text, one read for each open key', async () => {
  const row = RECORDED.campaignsList.data.campaigns[0];
  const rows = Array.from({length: 25}, (_, index) => ({...row, campaign_id: `00000000-0000-4000-8000-${String(index + 1).padStart(12, '0')}`,
    objective: index === 3 ? MARKER : `Objective ${index + 1}`}));
  const first = R('campaignsList'), second = R('campaignsList');
  first.data.campaigns = rows.slice(0, 20);
  first.data.next_cursor = 'page-2';
  second.data.campaigns = rows.slice(20);
  const page = setupLearning({view: 'index', routes: {'/campaigns?limit=20': first, '/campaigns?limit=20&cursor=page-2': second,
    '/learning/packets': R('packets')}});
  await page.settle();
  assert.deepEqual(page.keys, ['learning-campaigns:', `learning-packets:${JSON.stringify([null, null])}`]);
  const campaignLinks = () => page.snapshot().links.filter(([href]) => /^\/campaigns\/[^/]+\/planning$/.test(href));
  assert.equal(campaignLinks().length, 20);
  assert.deepEqual(campaignLinks()[3], ['/campaigns/00000000-0000-4000-8000-000000000004/planning', 'This stored value cannot be read.'],
    'the damaged objective shows its catalog text; the link stays');
  assert.ok(page.snapshot().controls.includes('more-campaigns'));
  await page.act({click: 'more-campaigns'});
  assert.ok(page.keys.includes('learning-campaigns:page-2'));
  assert.ok(!page.snapshot().controls.includes('more-campaigns'));
  const before = page.reads.length;
  await page.act({focus: true});
  assert.deepEqual(page.reads.slice(before).sort(), ['/campaigns?limit=20', '/campaigns?limit=20&cursor=page-2', '/learning/packets'].sort());
});

test('E193, R11: a newer brief and a removed shortlist keep the plan draft and show both notes; an export form in flight stays', async () => {
  const moved = R('campaign');
  moved.data.brief.brief_id = '77777777-2222-4333-8444-555555555555';
  moved.data.shortlists = [];
  const page = await campaign({[LR1]: [R('campaign'), moved]});
  await page.act({edit: 'plan.objective', value: 'Draft on b1'});
  await page.act({focus: true});
  const shot = page.snapshot();
  assert.ok(shot.notes.includes('briefChanged') && shot.notes.includes('shortlistGone'));
  assert.equal(shot.fields['plan.objective'], 'Draft on b1');

  const pending = later();
  const flight = await campaign({[LR1]: [R('campaign'), moved], [POST_PACKET]: pending.route});
  await flight.act({click: `export:${SID}.submit`});
  await flight.act({focus: true});
  assert.ok(flight.root.querySelector(`[data-learning-form-heading="export:${SID}"]`), 'with F2 the export form stays');
  pending.resolve(R('packetExported'));
  await flight.settle();
  const gone = await campaign({[LR1]: [R('campaign'), moved]});
  await gone.act({focus: true});
  assert.equal(gone.root.querySelector(`[data-learning-form-heading="export:${SID}"]`), null, 'without F2 the export form leaves');
});

test('E194, R4: a receipt drops the later plan pages; "more" loads them again in order and no version is lost', async () => {
  const template = RECORDED.plans.data.plans[0];
  const page_ = (top, bottom, next) => {
    const value = R('plans');
    value.data.plans = [];
    for (let version = top; version >= bottom; version -= 1) value.data.plans.push({...template, version, plan_id: `00000000-0000-4000-8000-${String(version).padStart(12, '0')}`});
    value.data.next_cursor = next;
    return value;
  };
  const page = await campaign({[LR2]: [page_(25, 16, '16'), page_(26, 17, '17')], [`${LR2}?cursor=16`]: page_(15, 6, '6'),
    [`${LR2}?cursor=17`]: page_(16, 7, '7'), [`${LR2}?cursor=7`]: page_(6, 1, null)});
  const versions = () => page.snapshot().text.filter(item => / · proposed$/.test(item)).map(item => Number(item.match(/Plan (\d+)/)[1]));
  await page.act({click: 'more-plans'});
  assert.deepEqual(versions(), Array.from({length: 20}, (_, index) => 25 - index));
  await page.act({edit: 'plan.objective', value: 'Version 26'});
  await page.act({click: 'plan.submit'});
  assert.deepEqual(versions(), Array.from({length: 10}, (_, index) => 26 - index));
  await page.act({click: 'more-plans'});
  await page.act({click: 'more-plans'});
  assert.deepEqual(versions(), Array.from({length: 26}, (_, index) => 26 - index));
});

test('E195: an export receipt ends the confirmation, reads LR1 and LR4 one time each, and offers no edit or discard', async () => {
  const page = await campaign({[LR1]: R('campaignAfter')});
  await page.act({click: `export:${SID}.confirmExport`});
  assert.ok(page.snapshot().controls.includes(`export:${SID}.discard`));
  const before = [count(page, LR1), count(page, LR4)];
  await page.act({click: `export:${SID}.submit`});
  assert.deepEqual(page.commands[0][1].payload, {result_kind: 'recommendation', result_id: SID});
  assert.deepEqual([count(page, LR1), count(page, LR4)], [before[0] + 1, before[1] + 1]);
  const shot = page.snapshot();
  assert.ok(!shot.controls.includes(`export:${SID}.discard`) && !shot.controls.includes(`export:${SID}.edit`));
  assert.ok(shot.text.includes('Packet exported. No review is recorded.'));
});

test('E196, S30-G43: the drafts and F3 stay across the packet view and Back and are gone after a page load', async () => {
  const page = await campaign({[POST_PLAN]: null});
  await page.act({edit: 'plan.objective', value: 'Across views'});
  await page.act({click: 'plan.submit'});
  await page.act({click: `/learning/packets/${PID}`});
  assert.deepEqual(page.history.pushed, [`/learning/packets/${PID}`]);
  assert.ok(text(page).includes('Review packet'));
  await page.act({back: `/campaigns/${CID}/planning`});
  const shot = page.snapshot();
  assert.equal(shot.fields['plan.objective'], 'Across views');
  assert.ok(shot.controls.includes('plan.resend'));
  const reloaded = await campaign();
  assert.notEqual(reloaded.snapshot().fields['plan.objective'], 'Across views');
  assert.ok(!reloaded.snapshot().controls.includes('plan.resend'));
});

test('E117, AC18: after a rebuild the focus stays on the same control, else on the form heading, else on the status', async () => {
  const notesPage = R('notes'), plansPage = R('plans');
  notesPage.data.next_cursor = '1';
  plansPage.data.next_cursor = '1';
  const places = ['plan.shortlist', 'plan.objective', 'plan.outcome_definition', 'plan.intended_source', 'plan.source_owner', 'plan.listing',
    'plan.currency', 'plan.period', 'plan.baseline', 'plan.matching_approach', 'plan.attribution_assumptions', 'plan.products', 'plan.gaps',
    'note.shortlist', 'note.text', `export:${SID}.confirmExport`, 'more-plans', 'more-notes', 'more-packets'];
  const packets = R('packetsCampaign');
  packets.data.next_cursor = '1';
  const page = await campaign({[LR1]: R('campaignAfter'), [LR2]: plansPage, [LR3]: notesPage, [LR4]: packets});
  for (const place of places) {
    page.control(place).focus();
    await page.act({locale: page.translator.locale === 'en' ? 'ko' : 'en'});
    assert.equal(page.snapshot().focus, place, place);
  }
  const uncertain = await campaign({[POST_PLAN]: null, [LR1]: [R('campaign'), R('campaign')]});
  await uncertain.act({edit: 'plan.objective', value: 'x'});
  await uncertain.act({click: 'plan.submit'});
  for (const place of ['plan.resend', 'plan.discard']) {
    uncertain.control(place).focus();
    await uncertain.act({locale: 'ko'});
    assert.equal(uncertain.snapshot().focus, place, place);
  }
  await uncertain.act({click: 'plan.discard'});
  assert.equal(uncertain.snapshot().focus, 'heading:plan', 'a control that left gives the focus to its form heading');
  const noNote = R('campaign');
  noNote.data.allowed_actions = ['save_plan'];
  const leaving = await campaign({[LR1]: [R('campaign'), noNote]});
  leaving.control('note.text').focus();
  await leaving.act({focus: true});
  assert.equal(leaving.snapshot().focus, 'status', 'a form that left gives the focus to [data-learning-status]');
  const index = setupLearning({view: 'index', routes: {'/campaigns?limit=20': {...R('campaignsList'), data: {...R('campaignsList').data, next_cursor: 'n'}},
    '/learning/packets': R('packets')}});
  await index.settle();
  index.control('more-campaigns').focus();
  await index.act({locale: 'ko'});
  assert.equal(index.snapshot().focus, 'more-campaigns');
});

test('E139, AC14: no view shows a number outside versions, counts, times and user values, and no control contacts, publishes or buys', async () => {
  const pages = [await campaign({[LR1]: R('campaignAfter')}), setupLearning({view: 'packet', id: PID, routes: routes()}),
    setupLearning({view: 'index', routes: {'/campaigns?limit=20': R('campaignsList'), '/learning/packets': R('packets')}})];
  const allowed = new Set();
  const collect = value => {
    if (typeof value === 'number') allowed.add(String(value));
    else if (typeof value === 'string') for (const run of value.match(/\d+/g) ?? []) allowed.add(run);
    else if (value && typeof value === 'object') Object.values(value).forEach(collect);
  };
  collect(RECORDED);
  const words = /revenue|conversion|lift|매출|전환|상승/i;
  const userValues = new Set();
  const users = value => { if (typeof value === 'string') userValues.add(value); else if (value && typeof value === 'object') Object.values(value).forEach(users); };
  for (const name of ['plans', 'notes', 'packet', 'campaign', 'campaignsList']) users(RECORDED[name].data);
  for (const locale of ['en', 'ko']) {
    for (const page of pages) {
      await page.settle();
      await page.act({locale});
      for (const node of page.root.descendants()) {
        if (!node.ownText || node.tagName === 'TIME' || userValues.has(node.ownText)) continue;
        const inNotice = (() => { for (let at = node; at; at = at.parentNode) if (at.hasAttribute?.('data-learning-notice')) return true; return false; })();
        const own = node.ownText.replace(/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/g, '');
        for (const run of own.match(/\d+/g) ?? []) assert.ok(allowed.has(run), `${locale}: ${node.ownText}`);
        if (!inNotice) assert.ok(!words.test(own), `${locale}: ${node.ownText}`);
        if (['BUTTON', 'A'].includes(node.tagName)) assert.ok(!/contact|publish|buy|activate|연락|게시|구매|활성/i.test(own), node.ownText);
      }
    }
  }
});

test('AC19: the key of a list page', () => {
  assert.equal(pageKey('plans', CID, null), `learning-plans:${CID}:`);
  assert.equal(pageKey('notes', CID, '4'), `learning-notes:${CID}:4`);
  assert.equal(pageKey('packets', null, null), 'learning-packets:[null,null]');
  assert.equal(pageKey('campaigns', null, 'x'), 'learning-campaigns:x');
});
