/** S30 AC16-AC18: the learning form reducer against its model, one mutation for each rule and each fact end, and one test for each
 * edge-case row of the form (E97-E117, E152, E153, E157, E158, E174, E175, E181, E187, E192-E196). The depth 12 run is the command
 * `node tests/client/learning-form-check.mjs --deep`; this file checks its budget. */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {test} from 'node:test';
import {ALPHABET, DEEP, checkLearning} from './learning-form-check.mjs';
import * as form from '../../src/smi_review/static/client/learning-form.mjs';
// The bodies: `learning-form-fixtures.mjs` adapts the one recording of real responses (`learning-values.mjs`, AC22).
import {BRIEF_1, BRIEF_2, CAMPAIGN, MARKER, NETWORK_ERROR, RECEIPTS, S1, S2, S3, errorEnvelope, lr1Data, receiptEnvelope, shortlistRow}
  from './learning-form-fixtures.mjs';

// A mutant loads from a `data:` URL, so its one relative import names the registry module by its file URL.
const REGISTRY = new URL('../../src/smi_review/static/client/registry.mjs', import.meta.url).href;
const SOURCE = readFileSync(new URL('../../src/smi_review/static/client/learning-form.mjs', import.meta.url), 'utf8')
  .replace("from './registry.mjs'", `from '${REGISTRY}'`);
const {reduceLearning, initialLearning, offers, learningEvent, BLANK_CODE_POINTS, CONFLICT_EVENT, UNTOUCHED_GAPS, planBase, planProblems,
  noteProblems, productItems, gapItems, trimBlank, briefChanged, shortlistGone, exportForms, formState, focusTarget, CONTROLS} = form;

const ALL_KEYS = ['states', 'transitions', 'depth', 'exhausted', 'seconds', 'violations', 'paths', 'seen', 'rules'];
const RULES = ['R1', 'R2', 'R3', 'R4', 'R5', 'R6', 'R7', 'R8', 'R9', 'R10', 'R11', 'R12'];
const ROWS = ['LE:receipt', 'LE:409', 'LE:400', 'LE:definite', 'LE:uncertain'];

test('AC17, E115, E153: the default profile explores each order of events to depth 8 with no broken rule', () => {
  const report = checkLearning(form);
  console.log(`default profile: ${report.states} states, ${report.transitions} transitions, exhausted ${report.exhausted}, ${report.seconds.toFixed(1)} s`);
  assert.deepEqual(Object.keys(report), ALL_KEYS);
  assert.deepEqual(report.violations, {});
  assert.equal(ALPHABET.length, 30);
  assert.deepEqual(ALPHABET.filter(name => !report.seen.includes(name)), []);
  assert.deepEqual([...RULES, ...ROWS].filter(rule => !report.rules.includes(rule)), []);
  assert.equal(report.depth, 8);
  assert.equal(report.exhausted, true);
  assert.ok(report.states > 1_000 && report.states <= 2_000_000, String(report.states));
});

test('AC17, E116: the deep profile (depth 12, `--deep` of the checker command) has a budget for each event of the alphabet', () => {
  assert.deepEqual(Object.keys(DEEP).sort(), [...ALPHABET].sort());
  for (const [event, most] of Object.entries(DEEP)) assert.ok(Number.isSafeInteger(most) && most >= 0, event);
  const command = readFileSync(new URL('./learning-form-check.mjs', import.meta.url), 'utf8');
  assert.match(command, /const depth = at > 0 \? Number\(process\.argv\[at \+ 1\]\) : deep \? 12 : 8;/);
  assert.match(command, /most: deep \? DEEP : \{\}/);
});

const keepInFlight = handler => `(state, form, f, event) => { const r = ${handler}(state, form, f, event); `
  + 'return {state: {...r.state, forms: withForm(r.state, form, {...formState(r.state, form), in_flight: f.in_flight})}}; },';

/** `[ID, rule or fact end, old text, new text]`: M01-M12 break R1-R12, M13-M32 break the fact ends e1-e20. */
const MUTATIONS = [
  ['M01', 'R1', "if (f.in_flight !== null) return ['edit'];  // R1", "if (f.in_flight !== null) return ['edit', 'submit'];  // R1"],
  ['M02', 'R2', "effects: [{kind: 'command', form, requestId: request_id, body}]",
    "effects: [{kind: 'command', form, requestId: request_id, body: {...body, request_id: 'again'}}]"],
  ['M03', 'R3', 'refusal: {reason, code}};  // R3', 'refusal: {reason, code}, draft: null};  // R3'],
  ['M04', 'R4', "return [{kind: 'read', read: 'LR1', seq}, list];", "return [{kind: 'read', read: 'LR1', seq}];"],
  ['M05', 'R5', 'if (seq < Math.max(...floors)) return SAME;  // R5', ''],
  ['M06', 'R6', 'return {state: {...state, next_seq: seq, forms: withForm(state, form, next)}',
    "return {state: {...state, next_seq: seq, forms: withForm({...state, forms: withForm(state, 'note', {...state.forms.note, refusal: null})}, form, next)}"],
  ['M07', 'R7', 'if (f.edited_since_send) next.edited_since_send = false;', 'next.draft = null; if (f.edited_since_send) next.edited_since_send = false;'],
  ['M08', 'R8', 'if (PASSIVE.includes(type)) return SAME;',
    "if (type === 'localeChanged') return {state: {...state, forms: withForm(state, 'plan', {...state.forms.plan, draft: null})}}; if (PASSIVE.includes(type)) return SAME;"],
  ['M09', 'R9', 'if (PASSIVE.includes(type)) return SAME;',
    "if (type === 'withhold') return {state: {...state, forms: withForm(state, 'note', {...state.forms.note, draft: null})}}; if (PASSIVE.includes(type)) return SAME;"],
  ['M10', 'R10', 'f.draft === null ? current : f.base_head', 'current'],
  ['M11', 'R11', 'if (f.in_flight === null && f.uncertain === null && exportRow(context, form) === undefined) continue;',
    'if (exportRow(context, form) === undefined) continue;'],
  ['M12', 'R12', 'const confirm = row.packet_count !== 0;', 'const confirm = false;'],
  ['M13', 'e1', 'else { next.draft = null; next.chosen_shortlist = null; }', 'else { next.chosen_shortlist = null; }'],
  ['M14', 'e2', ': {...f, draft: null, chosen_shortlist: null, uncertain: null,', ': {...f, chosen_shortlist: null, uncertain: null,'],
  ['M15', 'e3', 'next.draft = null;  // e3', ''],
  ['M16', 'e4', 'let next = {...f, in_flight: null, uncertain: null};', 'let next = {...f, uncertain: null};'],
  ['M17', 'e5', 'refused: refusal,', `refused: ${keepInFlight('refusal')}`],
  ['M18', 'e6', '[CONFLICT_EVENT]: refusal,', `[CONFLICT_EVENT]: ${keepInFlight('refusal')}`],
  ['M19', 'e7', '{...f, in_flight: null, uncertain: f.in_flight}', '{...f, uncertain: f.in_flight}'],
  ['M20', 'e8', 'let next = {...f, in_flight: null, uncertain: null};', 'let next = {...f, in_flight: null};'],
  ['M21', 'e9', 'chosen_shortlist: null, uncertain: null, refusal: null, edited_since_send: false}',
    'chosen_shortlist: null, refusal: null, edited_since_send: false}'],
  ['M22', 'e10', 'chosen_shortlist: null, refusal: null, edited_since_send: edited', 'chosen_shortlist: null, edited_since_send: edited'],
  ['M23', 'e11', 'const changes = {in_flight: {request_id: requestId, body}, refusal: null};', 'const changes = {in_flight: {request_id: requestId, body}};'],
  ['M24', 'e12', 'forms[form] = {...f, refusal: null, receipt_floor: null,', 'forms[form] = {...f, receipt_floor: null,'],
  ['M25', 'e13', 'uncertain: null, refusal: null, edited_since_send: false}', 'uncertain: null, edited_since_send: false}'],
  ['M26', 'e14', 'if (f.edited_since_send) next.edited_since_send = false;', 'if (f.edited_since_send) next.edited_since_send = true;'],
  ['M27', 'e15', '{...f, ...changes, edited_since_send: false}', '{...f, ...changes}'],
  ['M28', 'e16', 'uncertain: null, refusal: null, edited_since_send: false}', 'uncertain: null, refusal: null}'],
  ['M29', 'e17', 'receipt_floor: null, base_head: f.draft', 'base_head: f.draft'],
  ['M30', 'e18', '{...f, ...changes, confirmed: false}', '{...f, ...changes}'],
  ['M31', 'e19', "const next = formKind(form) === 'export' ? EXPORT_FORM", "const next = formKind(form) === 'export' ? {...EXPORT_FORM, confirmed: f.confirmed}"],
  // e18 ends F8 at each submit, and AC18 offers no confirmExport while F2 or F3 holds, so F8 never holds when a receipt arrives.
  // A dropped e20 changes nothing that a user can see; this mutation breaks the e20 line by setting F8 at the receipt.
  ['M32', 'e20', 'next = {...next, confirmed: false};  // e20', 'next = {...next, confirmed: true};  // e20'],
];

test('AC17, E115: each of the 32 mutations fails the checker', async () => {
  assert.deepEqual(MUTATIONS.map(([id]) => id), Array.from({length: 32}, (_, i) => `M${String(i + 1).padStart(2, '0')}`));
  assert.deepEqual(MUTATIONS.map(([, rule]) => rule), [...RULES, ...Array.from({length: 20}, (_, i) => `e${i + 1}`)]);
  for (const [id, rule, from, to] of MUTATIONS) {
    assert.equal(SOURCE.split(from).length, 2, `${id} ${rule}: the text to change occurs one time`);
    const mutated = await import('data:text/javascript;base64,' + Buffer.from(SOURCE.replace(from, to)).toString('base64'));
    const report = checkLearning(mutated, {firstOnly: true});
    assert.equal(Object.keys(report.violations).length, 1, `${id} ${rule}: the checker found no broken rule`);
    if (process.env.S30_SHOW_MUTATIONS) console.log(id, rule, report.paths);
  }
});

test('AC17: the checker fails when one e3 reason is not a clearing reason', async () => {
  const list = /const NOTE_CLEARING_REASONS = Object\.freeze\(\[([^\]]+)\]\)/.exec(SOURCE)[1];
  const reasons = [...list.matchAll(/'([a-z_]+)'/g)].map(match => match[1]);
  assert.deepEqual(reasons.sort(), ['decision_note_support_unavailable', 'planning_reference_mismatch', 'shortlist_not_found']);
  for (const reason of reasons) {
    const kept = reasons.filter(item => item !== reason).map(item => `'${item}'`).join(', ');
    const mutated = await import('data:text/javascript;base64,' + Buffer.from(SOURCE.replace(list, kept)).toString('base64'));
    const report = checkLearning(mutated, {firstOnly: true});
    assert.equal(Object.keys(report.violations).length, 1, `${reason}: the checker found no broken rule`);
  }
});

// Named rows. `tab` keeps the state and the effects of one tab; a read uses the LR1 data shape of the fixtures.

const KO = ['접근 경로를 확인한다', '기준 기간을 정한다'];
const EN = ['Confirm the access path', 'Set the baseline period'];
const PLAN_BASE = {...planBase(null), outcome_definition: 'Refill orders per week', shortlist_id: S2};

function tab(campaign = CAMPAIGN) {
  const t = {state: initialLearning(campaign), effects: [], ids: 0};
  t.send = (type, more = {}) => {
    const {state, effects} = reduceLearning(t.state, {type, ...more});
    t.state = state;
    t.effects = effects;
    return effects;
  };
  t.load = (data = lr1Data(), seq) => {
    if (seq === undefined) t.send('readStarted');
    return t.send('loaded', {seq: seq ?? t.state.next_seq, data});
  };
  t.edit = (formName, field, value, base = formName === 'plan' ? PLAN_BASE : {shortlist_id: S2, text: ''}) => t.send('edit', {form: formName, field, value, base});
  t.submit = (formName, defaultGaps = EN) => { t.ids += 1; return t.send('submit', {form: formName, requestId: `req-${t.ids}`, defaultGaps}); };
  t.answer = (formName, envelope, requestId = formState(t.state, formName).in_flight?.request_id) => t.send(learningEvent(envelope).type,
    {...learningEvent(envelope), form: formName, requestId});
  t.on = formName => Object.entries(offers(t.state, formName)).filter(([, on]) => on).map(([name]) => name);
  t.plan = () => t.state.forms.plan;
  t.note = () => t.state.forms.note;
  return t;
}

const versionConflict = reason => errorEnvelope({code: 'conflict', reason});

test('E97: edit, submit and receipt proposed end F1 and F2 and start one LR1 read and one LR2 first-page read', () => {
  const t = tab();
  t.load();
  t.edit('plan', 'objective', 'Grow refill sales');
  assert.deepEqual(t.on('plan'), ['edit', 'submit', 'discard']);
  const [command] = t.submit('plan');
  assert.equal(command.kind, 'command');
  assert.deepEqual(t.answer('plan', receiptEnvelope(RECEIPTS.proposed)), [{kind: 'read', read: 'LR1', seq: 2}, {kind: 'read', read: 'LR2'}]);
  assert.equal(t.plan().draft, null);
  assert.equal(t.plan().in_flight, null);
  assert.deepEqual(t.plan().receipt_floor, {head: 1, read: 2});
});

test('E98: an edit before the receipt keeps the draft (R7) and ends F5 (e14); an edit after the receipt starts a new draft', () => {
  const before = tab();
  before.load();
  before.edit('note', 'text', 'First text');
  before.submit('note');
  before.edit('note', 'text', 'Second text');
  assert.equal(before.note().edited_since_send, true);
  before.answer('note', receiptEnvelope(RECEIPTS.recorded));
  assert.equal(before.note().draft.text, 'Second text');
  assert.equal(before.note().edited_since_send, false);
  const after = tab();
  after.load();
  after.edit('note', 'text', 'First text');
  after.submit('note');
  after.answer('note', receiptEnvelope(RECEIPTS.recorded));
  assert.equal(after.note().draft, null);
  after.edit('note', 'text', 'Next text');
  assert.deepEqual(after.note().draft, {shortlist_id: S2, text: 'Next text'});
  assert.equal(after.note().edited_since_send, false);
});

test('E99: a lost response keeps F3; submit is not offered; resend sends the same request ID and body (R2)', () => {
  const t = tab();
  t.load();
  t.edit('plan', 'objective', 'Grow refill sales');
  const [first] = t.submit('plan');
  t.answer('plan', NETWORK_ERROR);
  assert.deepEqual(t.plan().uncertain, {request_id: first.requestId, body: first.body});
  assert.deepEqual(t.on('plan'), ['edit', 'resend', 'discard']);
  const before = t.state;
  assert.deepEqual(t.submit('plan'), []);
  assert.equal(t.state, before);
  assert.deepEqual(t.send('resend', {form: 'plan'}), [first]);
});

test('E100: a version conflict keeps the draft; the next submit has a new request ID (R3)', () => {
  const t = tab();
  t.load();
  t.edit('plan', 'objective', 'Grow refill sales');
  const [first] = t.submit('plan');
  t.answer('plan', versionConflict('measurement_plan_version_conflict'));
  assert.equal(t.plan().draft.objective, 'Grow refill sales');
  assert.equal(t.plan().in_flight, null);
  assert.deepEqual(t.plan().refusal, {reason: 'measurement_plan_version_conflict', code: 'conflict'});
  const [second] = t.submit('plan');
  assert.notEqual(second.requestId, first.requestId);
  assert.deepEqual(second.body.payload, first.body.payload);
});

test('E101: a note support, reference or shortlist refusal removes the note text and keeps the shortlist choice (e3)', () => {
  const answers = [versionConflict('decision_note_support_unavailable'), versionConflict('planning_reference_mismatch'),
    errorEnvelope({code: 'not_found', reason: 'shortlist_not_found', retry_kind: 'same-read', next_action: 'retry-read'})];
  for (const envelope of answers) {
    const t = tab();
    t.load();
    t.edit('note', 'shortlist_id', S1);
    t.edit('note', 'text', 'Refill buyers asked for a case');
    t.submit('note');
    t.answer('note', envelope);
    assert.equal(t.note().draft, null, envelope.error.reason);
    assert.equal(t.note().chosen_shortlist, S1);
    assert.ok(!JSON.stringify(t.state).includes('Refill buyers'));
    t.edit('note', 'text', 'Again');
    assert.deepEqual(t.note().draft, {shortlist_id: S1, text: 'Again'});
  }
});

test('E102: an LR1 read sent before the receipt and answered after it keeps base_head and F6 (R5)', () => {
  const t = tab();
  t.load();
  t.send('readStarted');
  const early = t.state.next_seq;
  t.edit('plan', 'objective', 'Grow refill sales');
  t.submit('plan');
  const [read] = t.answer('plan', receiptEnvelope(RECEIPTS.proposed));
  const before = t.state;
  t.send('loaded', {seq: early, data: lr1Data({plan_head: 1})});
  assert.equal(t.state, before);
  assert.equal(t.plan().base_head, 0);
  assert.deepEqual(t.plan().receipt_floor, {head: 1, read: read.seq});
  t.send('loaded', {seq: read.seq, data: lr1Data({plan_head: 1})});
  assert.equal(t.plan().receipt_floor, null);
  assert.equal(t.plan().base_head, 1);
});

test('E103: an open plan draft keeps expected_head 0 after LR1 head 1 (F7)', () => {
  const t = tab();
  t.load();
  t.edit('plan', 'objective', 'Grow refill sales');
  t.load(lr1Data({plan_head: 1}));
  assert.equal(t.plan().base_head, 0);
  assert.equal(t.submit('plan')[0].body.expected_head, 0);
});

test('E104: with no draft, LR1 head 1 gives base_head 1', () => {
  const t = tab();
  t.load();
  t.load(lr1Data({plan_head: 1, note_head: 3}));
  assert.equal(t.plan().base_head, 1);
  assert.equal(t.note().base_head, 3);
});

test('E105: a plan answer while a note command is in flight changes no note fact (R6)', () => {
  const t = tab();
  t.load();
  t.edit('note', 'text', 'Note text');
  t.submit('note');
  t.edit('plan', 'objective', 'Grow refill sales');
  t.submit('plan');
  const note = t.note();
  t.answer('plan', versionConflict('measurement_plan_version_conflict'));
  assert.equal(t.note(), note);
  t.answer('note', receiptEnvelope(RECEIPTS.proposed), 'req-2');  // the request ID of the plan command
  assert.equal(t.note(), note);
});

test('E106: a locale switch keeps each draft, F3 and request ID (R8)', () => {
  const t = tab();
  t.load();
  t.edit('plan', 'objective', 'Grow refill sales');
  t.edit('note', 'text', 'Note text');
  t.submit('note');
  t.answer('note', NETWORK_ERROR);
  const before = t.state;
  assert.deepEqual(t.send('localeChanged'), []);
  assert.equal(t.state, before);
});

test('E107: an LR3 withhold keeps the note draft and every fact (R9)', () => {
  const t = tab();
  t.load();
  t.edit('note', 'text', 'Note text');
  const before = t.state;
  assert.deepEqual(t.send('withhold'), []);
  assert.equal(t.state, before);
});

for (const [row, texts] of [['E108', ['Same text', 'Same text']], ['E109', ['Text of tab A', 'Text of tab B']]]) {
  test(`${row}: two tabs at head 0 with ${row === 'E108' ? 'equal' : 'different'} texts get one receipt and one version conflict (R10)`, () => {
    const a = tab(), b = tab();
    for (const [t, text] of [[a, texts[0]], [b, texts[1]]]) {
      t.load();
      t.edit('note', 'text', text);
      assert.equal(t.submit('note')[0].body.expected_head, 0);
    }
    a.answer('note', receiptEnvelope(RECEIPTS.recorded));
    b.answer('note', versionConflict('decision_note_version_conflict'));
    assert.equal(a.note().draft, null);
    assert.equal(b.note().draft.text, texts[1]);
    assert.equal(b.note().refusal.reason, 'decision_note_version_conflict');
  });
}

test('E110: discard is not offered while F2 holds and changes nothing', () => {
  const t = tab();
  t.load();
  t.edit('plan', 'objective', 'Grow refill sales');
  t.submit('plan');
  assert.equal(offers(t.state, 'plan').discard, false);
  const before = t.state;
  assert.deepEqual(t.send('discard', {form: 'plan'}), []);
  assert.equal(t.state, before);
});

test('E111: each control that offers does not give changes nothing (the checker probes each reached state)', () => {
  const t = tab();
  t.load();
  for (const formName of ['plan', 'note', `export:${S1}`, `export:${S2}`, `export:${S3}`, 'export:', 'other']) {
    for (const name of CONTROLS) {
      if (offers(t.state, formName)[name]) continue;
      const before = t.state;
      assert.deepEqual(t.send(name, {form: formName, field: 'objective', value: 'x', base: PLAN_BASE, requestId: 'probe', defaultGaps: EN}), []);
      assert.equal(t.state, before, `${formName} ${name}`);
    }
  }
});

test('E112: export S1 uncertain and export S2 submit: S2 sends and S1 keeps F3 (R6)', () => {
  const t = tab();
  t.load();
  t.send('confirmExport', {form: `export:${S1}`});
  t.submit(`export:${S1}`);
  t.answer(`export:${S1}`, NETWORK_ERROR);
  const s1 = formState(t.state, `export:${S1}`);
  const [command] = t.submit(`export:${S2}`);
  assert.deepEqual(command.body, {request_id: command.requestId, payload: {result_kind: 'recommendation', result_id: S2}});
  assert.equal(formState(t.state, `export:${S1}`), s1);
  assert.notEqual(s1.uncertain, null);
});

test('E113: a resend after a lost response gets duplicate with the first plan_id, ends F3 (e8), starts the R4 reads; no checkSaved', () => {
  const t = tab();
  t.load();
  t.edit('plan', 'objective', 'Grow refill sales');
  const [first] = t.submit('plan');
  t.answer('plan', NETWORK_ERROR);
  assert.deepEqual(t.send('resend', {form: 'plan'}), [first]);
  const effects = t.answer('plan', receiptEnvelope(RECEIPTS.planDuplicate));
  assert.equal(t.plan().uncertain, null);
  assert.deepEqual(effects, [{kind: 'read', read: 'LR1', seq: 2}, {kind: 'read', read: 'LR2'}]);
  assert.equal(learningEvent(receiptEnvelope(RECEIPTS.planDuplicate)).receipt.plan_id, RECEIPTS.proposed.plan_id);
  assert.ok(!CONTROLS.includes('checkSaved'));
});

test('E114: a duplicate receipt with a lower head sets F6 from its new R4 read; base_head follows R5', () => {
  const t = tab();
  t.load();
  t.edit('plan', 'objective', 'Grow refill sales');
  t.submit('plan');
  const [first] = t.answer('plan', receiptEnvelope({...RECEIPTS.proposed, version: 2}));
  t.edit('plan', 'objective', 'Grow refill sales again');
  t.submit('plan');
  const [second] = t.answer('plan', receiptEnvelope(RECEIPTS.planDuplicate));
  assert.deepEqual(t.plan().receipt_floor, {head: 1, read: second.seq});
  const before = t.state;
  t.send('loaded', {seq: first.seq, data: lr1Data({plan_head: 2})});
  assert.equal(t.state, before);
  t.send('loaded', {seq: second.seq, data: lr1Data({plan_head: 2})});
  assert.equal(t.plan().base_head, 2);
});

test('E117: after a rebuild the focus goes to the same control, else to its form heading, else to the status', () => {
  const places = [...form.PLAN_TEXT_FIELDS, 'products', 'gaps'].map(field => [`plan.${field}`, 'plan']);
  places.push(['plan.shortlist_id', 'plan'], ['note.shortlist_id', 'note'], ['note.text', 'note'], [`export:${S1}.submit`, `export:${S1}`],
    [`export:${S2}.submit`, `export:${S2}`], [`export:${S1}.confirmExport`, `export:${S1}`], ['plan.resend', 'plan'], ['note.discard', 'note'],
    ['more.plans', null], ['more.notes', null], ['more.packets', null], ['more.campaigns', null]);
  assert.equal(places.length, 24);
  for (const [control, formName] of places) {
    assert.deepEqual(focusTarget({control, form: formName}, {controls: [control], forms: ['plan', 'note']}), {kind: 'control', control});
    const gone = focusTarget({control, form: formName}, {controls: [], forms: formName === null ? [] : [formName]});
    assert.deepEqual(gone, formName === null ? {kind: 'status'} : {kind: 'heading', form: formName});
    assert.deepEqual(focusTarget({control, form: formName}, {controls: [], forms: []}), {kind: 'status'});
  }
});

test('E152: an R4 receipt read answered after a newer LR1 read applied changes nothing', () => {
  const t = tab();
  t.load();
  t.edit('plan', 'objective', 'Grow refill sales');
  t.submit('plan');
  const [read] = t.answer('plan', receiptEnvelope(RECEIPTS.proposed));
  t.load(lr1Data({plan_head: 1}));
  const before = t.state;
  t.send('loaded', {seq: read.seq, data: lr1Data({plan_head: 0})});
  assert.equal(t.state, before);
});

const OPTIONAL = form.PLAN_TEXT_FIELDS.slice(2);

test('E157: a blank optional field is sent as null; the valid-draft rule accepts null and blank optional texts', () => {
  for (const blank of ['', '   ', '\u3000', '\u0085']) {
    const t = tab();
    t.load();
    t.edit('plan', 'objective', 'Grow refill sales', Object.fromEntries(Object.entries(PLAN_BASE).map(([key, value]) => [key, OPTIONAL.includes(key) ? blank : value])));
    assert.ok(offers(t.state, 'plan').submit);
    const [command] = t.submit('plan');
    for (const key of OPTIONAL) assert.equal(command.body.payload.plan[key], null, `${key} ${JSON.stringify(blank)}`);
  }
  assert.equal(BLANK_CODE_POINTS.length, 29);
  const python = [...Array.from({length: 5}, (_, i) => 9 + i), 0x1c, 0x1d, 0x1e, 0x1f, 0x20, 0x85, 0xa0, 0x1680,
    ...Array.from({length: 11}, (_, i) => 0x2000 + i), 0x2028, 0x2029, 0x202f, 0x205f, 0x3000];
  assert.deepEqual([...BLANK_CODE_POINTS], python);
  assert.equal(trimBlank(String.fromCodePoint(...BLANK_CODE_POINTS) + 'a' + String.fromCodePoint(...BLANK_CODE_POINTS)), 'a');
  assert.equal(trimBlank('\u200ba\u200b'), '\u200ba\u200b');  // U+200B is not white space in Python
});

test('E158: the client offers submit exactly when the server accepts the sent value (code points, trim of plan texts)', () => {
  const draft = values => ({...PLAN_BASE, objective: 'Grow', brief_id: BRIEF_1, ...values});
  const objective = 'a'.repeat(2000) + '  ';
  assert.deepEqual(Object.keys(planProblems(draft({objective}))), []);
  const t = tab();
  t.load();
  t.edit('plan', 'objective', objective);
  assert.equal([...t.submit('plan')[0].body.payload.plan.objective].length, 2000);
  assert.deepEqual(planProblems(draft({objective: 'a'.repeat(2001)})).objective, {kind: 'tooLong', count: 2001, limit: 2000});
  assert.deepEqual(Object.keys(planProblems(draft({baseline: '🙂'.repeat(2000)}))), []);
  assert.deepEqual(planProblems(draft({baseline: '🙂'.repeat(2001)})).baseline, {kind: 'tooLong', count: 2001, limit: 2000});
  const note = '   ' + 'b'.repeat(3997);
  assert.deepEqual(Object.keys(noteProblems({shortlist_id: S1, text: note})), []);
  assert.deepEqual(noteProblems({shortlist_id: S1, text: note + 'b'}).text, {kind: 'tooLong', count: 4001, limit: 4000});
  const n = tab();
  n.load();
  n.edit('note', 'text', note);
  assert.equal(n.submit('note')[0].body.payload.text, note);
  assert.deepEqual(Object.keys(noteProblems({shortlist_id: S1, text: '🙂'.repeat(4000)})), []);
  assert.deepEqual(noteProblems({shortlist_id: S1, text: '\u3000\u0085'}).text, {kind: 'blank'});
});

test('E174: a stored plan above the bounds prefills in full, shows tooLong with the count and offers no submit', () => {
  const item = {shortlist_id: S2, document: {objective: 'o'.repeat(5000), outcome_definition: 'Outcome', product_ids: [], intended_source: null,
    gaps: Array.from({length: 25}, (_, i) => `Gap ${i}`), ...Object.fromEntries(OPTIONAL.slice(1).map(key => [key, null]))}};
  const base = planBase(item);
  assert.equal(base.objective.length, 5000);
  assert.equal(base.gaps.split('\n').length, 25);
  const problems = planProblems({...base, brief_id: BRIEF_1});
  assert.deepEqual(problems.objective, {kind: 'tooLong', count: 5000, limit: 2000});
  assert.deepEqual(problems.gaps, {kind: 'tooLong', count: 25, limit: 20});
  const t = tab();
  t.load();
  t.edit('plan', 'outcome_definition', 'Outcome 2', base);
  assert.equal(t.plan().draft.objective.length, 5000);
  assert.equal(offers(t.state, 'plan').submit, false);
  assert.deepEqual(noteProblems({shortlist_id: S1, text: 'n'.repeat(10000)}).text, {kind: 'tooLong', count: 10000, limit: 4000});
});

test('E175: products join with ", " and gaps with "\\n"; save splits, trims and drops blank items; duplicates offer no submit', () => {
  const base = planBase({shortlist_id: S2, document: {objective: 'Grow', outcome_definition: 'Outcome', product_ids: ['a,b'],
    gaps: ['line1\nline2', '   leading'], ...Object.fromEntries(OPTIONAL.map(key => [key, null]))}});
  assert.equal(base.products, 'a,b');
  assert.equal(base.gaps, 'line1\nline2\n   leading');
  assert.deepEqual(productItems('a,b'), ['a', 'b']);
  assert.deepEqual(productItems(' x , ,y\u3000'), ['x', 'y']);
  assert.deepEqual(gapItems('line1\r\nline2\n\n   leading'), ['line1', 'line2', 'leading']);
  const t = tab();
  t.load();
  t.edit('plan', 'gaps', 'line1\r\nline2\n   leading', base);
  assert.deepEqual(t.submit('plan')[0].body.payload.plan.gaps, ['line1', 'line2', 'leading']);
  assert.deepEqual(planProblems({...base, gaps: 'same\n  same  '}).gaps, {kind: 'duplicate'});
  assert.deepEqual(planProblems({...base, products: 'p1, p1'}).products, {kind: 'duplicate'});
  const d = tab();
  d.load();
  d.edit('plan', 'gaps', 'same\n  same  ', base);
  assert.equal(offers(d.state, 'plan').submit, false);
});

test('E181: an export of a shortlist with a packet needs confirmExport; each tab confirms and sends its own LC3', () => {
  const t = tab();
  t.load();
  assert.deepEqual(t.on(`export:${S1}`), ['confirmExport']);
  assert.deepEqual(t.submit(`export:${S1}`), []);
  t.send('confirmExport', {form: `export:${S1}`});
  assert.deepEqual(t.on(`export:${S1}`), ['submit', 'discard']);
  const [command] = t.submit(`export:${S1}`);
  assert.deepEqual(command.body.payload, {result_kind: 'recommendation', result_id: S1});
  const other = tab();
  other.load();
  other.send('confirmExport', {form: `export:${S1}`});
  assert.equal(other.submit(`export:${S1}`).length, 1);
  assert.deepEqual(tab().on(`export:${S2}`), []);
  const s2 = tab();
  s2.load();
  assert.deepEqual(s2.on(`export:${S2}`), ['submit']);
});

test('E187: an untouched default gap is stored in the shown locale; it follows a locale change until the gap edit', () => {
  const ko = tab();
  ko.load();
  ko.edit('plan', 'objective', 'Grow refill sales', planBase(null));
  ko.edit('plan', 'outcome_definition', 'Outcome');
  ko.edit('plan', 'shortlist_id', S2);
  assert.equal(ko.plan().draft.gaps, UNTOUCHED_GAPS);
  assert.deepEqual(ko.submit('plan', KO)[0].body.payload.plan.gaps, KO);
  const en = tab();
  en.load();
  en.edit('plan', 'objective', 'Grow refill sales');
  const before = en.state;
  en.send('localeChanged');
  assert.equal(en.state, before);
  assert.deepEqual(en.submit('plan', EN)[0].body.payload.plan.gaps, EN);
  const edited = tab();
  edited.load();
  edited.edit('plan', 'objective', 'Grow refill sales');
  edited.edit('plan', 'gaps', `${KO[0]}\nMy own gap`);
  edited.send('localeChanged');
  assert.deepEqual(edited.submit('plan', EN)[0].body.payload.plan.gaps, [KO[0], 'My own gap']);
  const missing = tab();
  missing.load();
  missing.edit('plan', 'objective', 'Grow refill sales');
  assert.deepEqual(missing.send('submit', {form: 'plan', requestId: 'req-x'}), []);
});

test('E192: learningEvent gives refused for definite refusals, conflict for 409 and uncertain for a possible effect', () => {
  const answers = [errorEnvelope({code: 'csrf_required'}), errorEnvelope({code: 'invalid_request'}), errorEnvelope({code: 'invalid_request'}),
    errorEnvelope({code: 'invalid_request', reason: null}), errorEnvelope({code: 'not_found', reason: 'shortlist_not_found'}),
    errorEnvelope({code: 'configuration_required', reason: 'human_action_required'}), errorEnvelope({code: 'unavailable'}),
    errorEnvelope({code: 'conflict', reason: 'learning_state_unreadable'}), NETWORK_ERROR];
  assert.deepEqual(answers.map(answer => learningEvent(answer).type),
    ['refused', 'refused', 'refused', 'refused', 'refused', 'refused', 'uncertain', CONFLICT_EVENT, 'uncertain']);
  for (const status of ['proposed', 'recorded', 'exported', 'duplicate']) assert.equal(learningEvent(receiptEnvelope({status})).type, 'receipt');
  assert.equal(learningEvent(receiptEnvelope({status: 'saved'})).type, 'uncertain');
  assert.equal(learningEvent(null).type, 'uncertain');
  assert.equal(learningEvent(errorEnvelope({code: 'response_too_large'})).type, 'uncertain');
  assert.deepEqual(learningEvent(errorEnvelope({code: 'conflict', reason: 'brief_version_conflict'})),
    {type: CONFLICT_EVENT, reason: 'brief_version_conflict', code: 'conflict'});
});

test('E193: a new brief and a gone shortlist keep the plan draft; an export form leaves without F2 and stays with F2 (R11)', () => {
  const t = tab();
  t.load(lr1Data({shortlists: [shortlistRow({shortlist_id: S2, version: 2}), shortlistRow({shortlist_id: S1, packet_count: 1})]}));
  t.edit('plan', 'shortlist_id', S1);
  t.edit('plan', 'objective', 'Grow refill sales');
  t.send('confirmExport', {form: `export:${S1}`});
  t.submit(`export:${S2}`);
  t.load(lr1Data({brief_id: BRIEF_2, shortlists: [shortlistRow({shortlist_id: S3, brief_id: BRIEF_2, version: 3})]}));
  assert.equal(t.plan().draft.brief_id, BRIEF_1);
  assert.equal(t.plan().draft.shortlist_id, S1);
  assert.equal(briefChanged(t.state), true);
  assert.equal(shortlistGone(t.state, 'plan'), true);
  assert.equal(t.submit('plan')[0].body.payload.brief_id, BRIEF_1);
  assert.equal(Object.hasOwn(t.state.forms, `export:${S1}`), false);
  assert.notEqual(formState(t.state, `export:${S2}`).in_flight, null);
  assert.deepEqual(exportForms(t.state), [`export:${S3}`, `export:${S2}`]);
  t.answer(`export:${S2}`, receiptEnvelope(RECEIPTS.exported));
  assert.equal(Object.hasOwn(t.state.forms, `export:${S2}`), false);
});

test('E194: an LC1 receipt reads the LR2 first page again, with no cursor (R4, S30-G41)', () => {
  const t = tab();
  t.load(lr1Data({plan_head: 25}));
  t.edit('plan', 'objective', 'Grow refill sales');
  t.submit('plan');
  const effects = t.answer('plan', receiptEnvelope({...RECEIPTS.proposed, version: 26}));
  assert.deepEqual(effects.filter(effect => effect.read !== 'LR1'), [{kind: 'read', read: 'LR2'}]);
  assert.equal(effects.filter(effect => effect.read === 'LR1').length, 1);
});

test('E195: an export receipt ends F2 and F8 (e20) and starts one LR1 and one LR4 read; edit and discard are not offered', () => {
  const t = tab();
  t.load();
  t.send('confirmExport', {form: `export:${S1}`});
  t.submit(`export:${S1}`);
  assert.equal(formState(t.state, `export:${S1}`).confirmed, false);
  const effects = t.answer(`export:${S1}`, receiptEnvelope(RECEIPTS.exported));
  assert.deepEqual(effects, [{kind: 'read', read: 'LR1', seq: 2}, {kind: 'read', read: 'LR4', campaign: CAMPAIGN}]);
  assert.deepEqual(formState(t.state, `export:${S1}`), {in_flight: null, uncertain: null, refusal: null, confirmed: false});
  assert.equal(offers(t.state, `export:${S1}`).edit, false);
  assert.equal(offers(t.state, `export:${S1}`).discard, false);
  const before = t.state;
  t.send('edit', {form: `export:${S1}`, field: 'text', value: 'x'});
  t.send('discard', {form: `export:${S1}`});
  assert.equal(t.state, before);
});

test('E196: one state per campaign keeps the draft and F3 across views and Back; a page load starts again', () => {
  const screen = new Map([[CAMPAIGN, initialLearning(CAMPAIGN)]]);
  const t = tab();
  t.load();
  t.edit('plan', 'objective', 'Grow refill sales');
  t.edit('note', 'text', 'Note text');
  t.submit('note');
  t.answer('note', NETWORK_ERROR);
  screen.set(CAMPAIGN, t.state);
  const other = tab('99999999-9999-4999-8999-999999999999');
  screen.set(other.state.campaign_id, other.state);
  for (const type of ['navigate', 'back']) assert.equal(reduceLearning(screen.get(CAMPAIGN), {type}).state, t.state);
  assert.equal(screen.get(CAMPAIGN).forms.plan.draft.objective, 'Grow refill sales');
  assert.notEqual(screen.get(CAMPAIGN).forms.note.uncertain, null);
  assert.equal(screen.get(other.state.campaign_id).forms.plan.draft, null);
  const reloaded = initialLearning(CAMPAIGN);
  assert.equal(reloaded.forms.plan.draft, null);
  assert.equal(reloaded.forms.note.uncertain, null);
});

test('IMPLEM-015: export forms keyed by shortlist IDs that name Object.prototype members stay own entries', () => {
  const t = tab();
  t.load(lr1Data({shortlists: ['__proto__', 'constructor', 'toString'].map(id => shortlistRow({shortlist_id: id}))}));
  assert.equal(Object.getPrototypeOf(t.state.forms), null);
  for (const id of ['__proto__', 'constructor', 'toString']) {
    const [command] = t.submit(`export:${id}`);
    assert.equal(command.body.payload.result_id, id);
    assert.ok(Object.hasOwn(t.state.forms, `export:${id}`));
    t.answer(`export:${id}`, NETWORK_ERROR);
    assert.notEqual(formState(t.state, `export:${id}`).uncertain, null);
  }
  assert.deepEqual(formState(t.state, 'export:valueOf'), {in_flight: null, uncertain: null, refusal: null, confirmed: false});
  assert.deepEqual(offers(t.state, 'export:hasOwnProperty'), Object.fromEntries(CONTROLS.map(name => [name, false])));
});

test('AC16: learningRead takes no head, offer or count from an unreadable value', () => {
  const t = tab();
  t.load({...lr1Data(), plan_head: MARKER, shortlists: [{...shortlistRow({shortlist_id: S2}), packet_count: MARKER},
    {...shortlistRow({shortlist_id: S1}), export_offered: MARKER}]});
  assert.equal(t.plan().base_head, null);
  t.edit('plan', 'objective', 'Grow refill sales');
  assert.equal(offers(t.state, 'plan').submit, false);
  assert.deepEqual(t.on(`export:${S2}`), ['confirmExport']);
  assert.deepEqual(t.on(`export:${S1}`), []);
});
