/** S20 AC14 and AC15: the monitoring form reducer against its model, one mutation for each rule and fact, and the named journeys. */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {test} from 'node:test';
import {ALPHABET, LATE_ORDERS, checkMonitoring} from './monitoring-form-check.mjs';
import * as form from '../../src/smi_review/static/client/monitoring-form.mjs';

const SOURCE = readFileSync(new URL('../../src/smi_review/static/client/monitoring-form.mjs', import.meta.url), 'utf8');
const {NEW_TOPIC, reduceMonitoring, initialMonitoring, offers, fieldErrors, isDirty, newerVersion, settingValue, topicRead, newTopicRead} = form;

test('AC15, E87: the default profile explores each order of events to depth 8 with no broken rule', () => {
  const report = checkMonitoring(form);
  assert.deepEqual(report.violations, {});
  assert.deepEqual(ALPHABET.filter(name => !report.seen.includes(name)), []);
  assert.equal(report.depth, 8);
  assert.equal(report.exhausted, true);
  assert.ok(report.states > 100_000 && report.states <= 2_000_000, String(report.states));
});

/** `[rule or fact, old text, new text]`: each mutation breaks one rule R1-R14 or drops one end event of F2-F7. */
const MUTATIONS = [
  ['R1', 'return seq >= Math.max(form?.last_read ?? 0, form?.receipt_seq ?? 0);', 'return true;'],
  ['R2', 'if (untouched(form, topic) || sameSettings(form.edited, read.settings)) Object', 'if (form !== null) Object'],
  ['R3', "if (form.in_flight !== null || form.check.state === 'pending') return ['edit'];", "if (form.check.state === 'pending') return ['edit'];"],
  ['R4', 'key: command.topic_key, body: command.body});', "key: command.topic_key, body: {...command.body, request_id: command.request_id + '-again'}});"],
  ['R5', '    step.set(topic, {base_version: stored.version});\n    if (save', '    if (save'],
  ['R6', "send(step, topic, 'activate', requestId, {first_window_end: end, confirmed: true}, version);",
    "send(step, topic, 'activate', requestId, {first_window_end: step.get(topic).suggested, confirmed: true}, version);"],
  ['R7', 'return form.known === null ? !isDirty(form, topic) : sameSettings(form.edited, form.known);', 'return !isDirty(form, topic);'],
  ['R8', 'step.set(topic, {confirming: null, check: IDLE});\n  }};', 'step.set(topic, {confirming: null, check: IDLE, uncertain: null});\n  }};'],
  ['R9', '    step.set(topic, {base_version: version, known});', '    step.set(step.draft.open || topic, {base_version: version, known});'],
  ['R10', "{...IDLE, state: 'failed', purpose}", "{...IDLE, state: 'pending', purpose, seq}"],
  ['R11', "    result(step, topic, command.kind, 'uncertain');", "    result(step, topic, command.kind, 'uncertain');\n    CONTROL_EVENTS.resend(step, {topic});"],
  ['R12', "    step.set(topic, {in_flight: null});\n    result(step, topic, kind, 'refused'", "    step.set(topic, {in_flight: null, inputs: NO_INPUTS});\n    result(step, topic, kind, 'refused'"],
  ['R13', "    result(step, topic, kind, 'refused', {reason});", "    result(step, topic, kind, 'refused', {reason});\n    step.read(topic);"],
  ...['loadCurrent', 'keepMine', 'checkSaved', 'openExisting'].map(purpose => ['R1 ' + purpose, 'if (read === undefined || !fresh) return failed();',
    `if (read === undefined || !fresh && purpose !== '${purpose}') return failed();`]),
  ['R14', "form.conflict.reason === VERSION_CONFLICT ? 'openExisting' : 'save'", "'save'"],
  ['F2', '    takeStored(step, topic);\n    return step.set', '    return step.set'],
  ['F3', "    step.set(topic, {in_flight: null});\n    result(step, topic, kind, 'refused'", "    result(step, topic, kind, 'refused'"],
  ['F4', 'step.set(topic, {uncertain: null, check: IDLE}); }};', 'step.set(topic, {check: IDLE}); }};'],
  ['F5', "form.conflict.kind !== 'save' && read.version >= (form.conflict.current_version ?? 0)", "form.conflict.kind === 'none'"],
  ['F6', 'form.confirming.version !== read.version || !read.allowed', 'form.confirming.version === null && !read.allowed'],
  ['F7', 'step.set(topic, {confirming: null, check: IDLE});\n  }};', 'step.set(topic, {confirming: null});\n  }};'],
  // S23 AC12: one mutation for each new reducer site of `assessEngagement`.
  ['E-M1', "'assessVolume', 'assessEngagement', 'assessControversy']);\n/** AC14", "'assessVolume', 'assessControversy']);\n/** AC14"],
  ['E-M2', "assessEngagement: 'assess_engagement',", "assessEngagement: 'assess_volume',"],
  ['E-M3', "'assessEngagement', 'assessControversy'].filter(allowed);", "'assessEngagement', 'assessControversy'].filter(name => name === 'assessEngagement' || allowed(name));"],
  ['E-M4', '  assessEngagement: pair(\'engagement_detection_window_id\', \'engagement_baseline_window_id\'),',
    "  assessEngagement: inputs => (inputs.engagement_detection_window_id === '' ? null : {detection_window_id: inputs.engagement_detection_window_id}),"],
  ['E-M5', "'assessSemanticShift', 'assessVolume', 'assessEngagement', 'assessControversy']) {", "'assessSemanticShift', 'assessVolume', 'assessControversy']) {"],
  // S24 AC14: one mutation for each new reducer site of `assessSemanticShift`.
  ['S-M1', "'collect', 'assessSemanticShift', 'assessVolume', 'assessEngagement', 'assessControversy']);\n/** AC14",
    "'collect', 'assessVolume', 'assessEngagement', 'assessControversy']);\n/** AC14"],
  ['S-M2', "assessSemanticShift: 'assess_semantic_shift'", "assessSemanticShift: 'assess_controversy'"],
  ['S-M3', "['pause', 'collect', 'assessSemanticShift', 'assessVolume', 'assessEngagement', 'assessControversy'].filter(allowed);",
    "['pause', 'collect', 'assessSemanticShift', 'assessVolume', 'assessEngagement', 'assessControversy'].filter(name => name === 'assessSemanticShift' || allowed(name));"],
  ['S-M4', "  assessSemanticShift: pair('shift_detection_window_id', 'shift_baseline_window_id'),",
    "  assessSemanticShift: inputs => (inputs.shift_detection_window_id === '' ? null : {detection_window_id: inputs.shift_detection_window_id}),"],
  ['S-M5', "for (const kind of ['collect', 'assessSemanticShift',", "for (const kind of ['collect',"]];

test('AC15: each mutation of a rule or of an end event fails the checker', async () => {
  assert.deepEqual(MUTATIONS.map(([name]) => name), [...Array.from({length: 13}, (_, i) => 'R' + (i + 1)),
    'R1 loadCurrent', 'R1 keepMine', 'R1 checkSaved', 'R1 openExisting', 'R14', 'F2', 'F3', 'F4', 'F5', 'F6', 'F7', 'E-M1', 'E-M2', 'E-M3', 'E-M4', 'E-M5',
    'S-M1', 'S-M2', 'S-M3', 'S-M4', 'S-M5']);
  for (const [name, from, to] of MUTATIONS) {
    assert.equal(SOURCE.split(from).length, 2, `${name}: the text to change occurs one time`);
    const mutated = await import('data:text/javascript;base64,' + Buffer.from(SOURCE.replace(from, to)).toString('base64'));
    const report = checkMonitoring(mutated, {firstOnly: true});
    assert.equal(Object.keys(report.violations).length, 1, `${name}: the checker found no broken rule`);
    if (process.env.S20_SHOW_MUTATIONS) console.log(name, report.depth, report.paths);
  }
});

// Named journeys. `session` keeps the state and the effects of one tab; a read uses the MR2 data shape.

const SETTINGS = {query: 'cushion', cadence_minutes: 60, window_minutes: 120, max_records: 50, retention_hours: 24, source_policy_id: 'offline-x'};
const ACTIONS = ['configure_topic', 'activate_topic', 'collect_offline', 'assess_volume', 'assess_controversy'];
const ACTIVE = ['configure_topic', 'pause_topic', 'collect_offline', 'assess_volume', 'assess_controversy'];
const activation = (id, version, enabled, request = 'cli') => ({activation_id: id, topic_version: version, request_id: request, activated_at: '2026-10-28T10:01:00+00:00', enabled});

function mr2(version, settings = SETTINGS, {request = 'other', activations = [], allowed = ACTIONS, revisions = [], end = '2026-10-28T11:00:00+00:00'} = {}) {
  const current = {version, settings, request_id: request};
  return topicRead({version, current, revisions: [current, ...revisions], activations, suggested_first_window_end: end}, allowed);
}

function session() {
  const tab = {state: initialMonitoring(), effects: []};
  tab.send = (type, topic, more = {}) => {
    const {state, effects} = reduceMonitoring(tab.state, {type, topic, ...more});
    tab.state = state;
    tab.effects = effects;
    return effects;
  };
  tab.load = (topic, read, seq) => {
    if (seq === undefined) tab.send('readStarted', topic);
    return tab.send('loaded', topic, {seq: seq ?? tab.state.next_seq, read});
  };
  tab.edit = (topic, field, value) => tab.send('edit', topic, {field, value});
  tab.form = topic => tab.state.topics[topic];
  tab.on = topic => Object.entries(offers(tab.state, topic)).filter(([, offered]) => offered).map(([name]) => name);
  return tab;
}

const commands = effects => effects.filter(effect => effect.kind === 'command');
const reads = effects => effects.filter(effect => effect.kind === 'read');
const results = effects => effects.filter(effect => effect.kind === 'result').map(effect => effect.result);

/** Each name of `Object.prototype` that the topic key grammar admits: a plain object already "has" a value for these keys. */
const INHERITED = Object.getOwnPropertyNames(Object.prototype).filter(name => /^[a-z0-9_-]{1,80}$/.test(name)).sort();

test('S20-R2-C1: inherited topic keys have their own form state', () => {
  assert.deepEqual(INHERITED, ['__proto__', 'constructor']);
  for (const key of INHERITED) {
    const tab = session(), prototype = Object.getPrototypeOf(tab.state.topics);
    assert.equal(tab.form(key), undefined, key);
    assert.deepEqual(tab.on(key), [], key);
    tab.send('openTopic', key);
    assert.equal(tab.form(key), undefined, key);
    tab.send('loaded', key, {seq: 1, read: mr2(1)});
    assert.equal(Object.hasOwn(tab.state.topics, key), true, key);
    assert.equal(tab.form(key).stored.version, 1, key);
    assert.equal(offers(tab.state, key).edit, true, key);
    assert.equal(Object.getPrototypeOf(tab.state.topics), prototype, key);
    const loaded = tab.form(key);
    assert.equal(tab.form('cushion'), undefined, key);
    tab.load('cushion', mr2(4));
    assert.deepEqual([tab.form('cushion').stored.version, Object.keys(tab.state.topics).sort()], [4, [key, 'cushion'].sort()], key);
    assert.equal(tab.form(key), loaded, key);
  }
});

test('S20-R2-C1: a topic with an inherited key is created, saved, activated and paused as each other topic', () => {
  for (const key of [...INHERITED, 'cushion-control']) {
    const tab = session();
    tab.load(NEW_TOPIC, newTopicRead({defaults: SETTINGS}, ['configure_topic']));
    tab.send('openTopic', NEW_TOPIC);
    tab.edit(NEW_TOPIC, 'topic_key', key);
    assert.equal(commands(tab.send('save', NEW_TOPIC, {requestId: 'r1'}))[0].key, key);
    const [read] = reads(tab.send('accepted', NEW_TOPIC, {requestId: 'r1', receipt: {version: 1}}));
    assert.deepEqual([read.topic, tab.state.open, tab.form(key).base_version], [key, key, 1], key);
    tab.load(key, mr2(1, SETTINGS, {request: 'm1:configure:r1'}), read.seq);
    tab.edit(key, 'query', 'second');
    assert.ok(tab.on(key).includes('save'), key);
    assert.deepEqual(commands(tab.send('save', key, {requestId: 'r2'})).map(({key: path, body}) => [path, body.expected_head, body.payload.query]), [[key, 1, 'second']]);
    tab.send('uncertain', key, {requestId: 'r2'});
    const [check] = reads(tab.send('checkSaved', key));
    tab.load(key, mr2(2, {...SETTINGS, query: 'second'}, {request: 'm1:configure:r2'}), check.seq);
    assert.deepEqual(results(tab.effects).map(({status, version}) => [status, version]), [['proved', 2]], key);
    tab.send('openActivation', key);
    assert.deepEqual(tab.on(key), ['confirmActivation', 'cancelActivation'], key);
    assert.equal(commands(tab.send('confirmActivation', key, {requestId: 'r3'}))[0].body.expected_head, 2);
    const [after] = reads(tab.send('accepted', key, {requestId: 'r3', receipt: {version: 2}}));
    tab.load(key, mr2(2, {...SETTINGS, query: 'second'}, {allowed: ACTIVE, activations: [activation('A', 2, true)]}), after.seq);
    assert.deepEqual(commands(tab.send('pause', key, {requestId: 'r4'}))[0].body.payload, {activation_id: 'A'}, key);
    tab.send('leaveTopic', key);
    assert.deepEqual([tab.state.open, Object.keys(tab.state.topics).sort()], [null, [NEW_TOPIC, key].sort()], key);
  }
});

test('S20-GF4, R1: a read of a control that arrives after a newer read ends only its check, for each read purpose', () => {
  const stored = {...SETTINGS, query: 'stored'}, dirty = () => {
    const tab = session();
    tab.load('a', mr2(1));
    tab.send('openTopic', 'a');
    tab.edit('a', 'query', 'mine');
    return tab;
  };
  const save = (tab, answer, more = {}) => {
    tab.send('save', 'a', {requestId: 'r1'});
    tab.send(answer, 'a', {requestId: 'r1', ...more});
    return tab;
  };
  const conflicted = () => save(dirty(), 'conflict', {reason: form.VERSION_CONFLICT, currentVersion: 2});
  const fresh = () => {
    const tab = session();
    tab.load(NEW_TOPIC, newTopicRead({defaults: SETTINGS}, ['configure_topic']));
    tab.send('openTopic', NEW_TOPIC);
    tab.edit(NEW_TOPIC, 'topic_key', 'a');
    tab.send('save', NEW_TOPIC, {requestId: 'r1'});
    tab.send('conflict', NEW_TOPIC, {requestId: 'r1', reason: form.VERSION_CONFLICT, currentVersion: 2});
    return tab;
  };
  const cases = [['loadCurrent', dirty, 'a'], ['loadCurrent', conflicted, 'a'], ['keepMine', conflicted, 'a'], ['checkSaved', () => save(dirty(), 'uncertain'), 'a'],
    ['openExisting', fresh, NEW_TOPIC]];
  assert.deepEqual([...new Set(cases.map(([purpose]) => purpose))].sort(), Object.keys(LATE_ORDERS).sort());
  for (const [purpose, make, topic] of cases) {
    // The late answer is a stored version, also the one that proves the save, or a missing topic.
    for (const late of [mr2(2, stored), mr2(2, stored, {request: 'm1:configure:r1'}), null]) {
      const tab = make(), [read] = reads(tab.send(purpose, topic, {requestId: 'r2'}));
      assert.equal(read.topic, 'a');
      tab.load('a', mr2(3, {...SETTINGS, query: 'newest'}));
      const before = tab.state;
      assert.deepEqual(tab.load('a', late, read.seq), [], purpose);
      const failed = {...before.topics[topic], check: {...before.topics[topic].check, state: 'failed', seq: null, requestId: null, key: null}};
      assert.deepEqual(tab.state, {...before, topics: Object.assign(Object.create(null), before.topics, {[topic]: failed})}, purpose);
      // The control can start again, and its new read applies.
      const [again] = reads(tab.send(purpose, topic, {requestId: 'r3'}));
      assert.ok(again.seq > read.seq);
      tab.load('a', mr2(3, {...SETTINGS, query: 'newest'}), again.seq);
      assert.equal(tab.form(topic).check.state === 'failed', false, purpose);
    }
  }
});

test('S20-GF4: a control read that is older than the read of a receipt ends only its check', () => {
  const tab = session();
  tab.load('a', mr2(1));
  tab.edit('a', 'query', 'saved');
  tab.send('save', 'a', {requestId: 'r0'});
  tab.load(NEW_TOPIC, newTopicRead({defaults: SETTINGS}, ['configure_topic']));
  tab.send('openTopic', NEW_TOPIC);
  tab.edit(NEW_TOPIC, 'topic_key', 'a');
  tab.send('save', NEW_TOPIC, {requestId: 'r1'});
  tab.send('conflict', NEW_TOPIC, {requestId: 'r1', reason: form.VERSION_CONFLICT, currentVersion: 1});
  const [read] = reads(tab.send('openExisting', NEW_TOPIC));
  tab.send('accepted', 'a', {requestId: 'r0', receipt: {version: 2}});
  const saved = tab.form('a');
  assert.deepEqual(tab.load('a', mr2(1), read.seq), []);
  assert.deepEqual([tab.form('a'), tab.state.open, tab.form(NEW_TOPIC).check.state, tab.on(NEW_TOPIC)], [saved, NEW_TOPIC, 'failed', ['edit', 'openExisting']]);
});

test('E88: a lost save of topic A stays unknown while topic B is saved, and nothing of A is sent again', () => {
  const tab = session();
  tab.load('a', mr2(1));
  tab.load('b', mr2(1));
  tab.send('openTopic', 'a');
  tab.edit('a', 'query', 'first');
  const sent = commands(tab.send('save', 'a', {requestId: 'r1'}));
  tab.send('uncertain', 'a', {requestId: 'r1'});
  tab.send('leaveTopic', 'a');
  tab.send('openTopic', 'b');
  tab.edit('b', 'query', 'second');
  tab.send('save', 'b', {requestId: 'r2'});
  const saved = tab.send('accepted', 'b', {requestId: 'r2', receipt: {version: 2}});
  assert.deepEqual([commands(saved).length, reads(saved).map(effect => effect.topic)], [0, ['b']]);
  tab.send('openTopic', 'a');
  assert.equal(tab.form('a').edited.query, 'first');
  assert.deepEqual(tab.on('a'), ['edit', 'resend', 'checkSaved']);
  assert.deepEqual(commands(tab.send('resend', 'a')), sent);
});

test('E89, E146: a newer version closes the confirmation, and a confirmation sends exactly the two shown values', () => {
  const tab = session();
  tab.load('a', mr2(1));
  tab.send('openActivation', 'a');
  assert.deepEqual(tab.form('a').confirming, {version: 1, first_window_end: '2026-10-28T11:00:00+00:00'});
  assert.deepEqual(tab.on('a'), ['confirmActivation', 'cancelActivation']);
  assert.deepEqual(tab.load('a', mr2(2)).map(effect => effect.kind), ['confirmationClosed']);
  assert.equal(tab.form('a').notice, 'monitoring.activation.versionChanged');
  assert.deepEqual(tab.send('confirmActivation', 'a', {requestId: 'r1'}), []);
  tab.send('openActivation', 'a');
  tab.load('a', mr2(2, SETTINGS, {end: '2026-10-28T12:00:00+00:00'}));
  const [command] = commands(tab.send('confirmActivation', 'a', {requestId: 'r2'}));
  assert.deepEqual(command.body, {request_id: 'r2', expected_head: 2, payload: {first_window_end: '2026-10-28T11:00:00+00:00', confirmed: true}});
});

test('E90: keep mine saves the edits over the version of a second tab', () => {
  const tab = session();
  tab.load('a', mr2(1));
  tab.edit('a', 'query', 'mine');
  tab.send('save', 'a', {requestId: 'r1'});
  tab.send('conflict', 'a', {requestId: 'r1', reason: form.VERSION_CONFLICT, currentVersion: 2});
  assert.deepEqual([tab.form('a').edited.query, tab.form('a').conflict.current_version, tab.on('a')], ['mine', 2, ['edit', 'loadCurrent', 'keepMine']]);
  const [read] = reads(tab.send('keepMine', 'a', {requestId: 'r2'}));
  const [command] = commands(tab.load('a', mr2(2, {...SETTINGS, query: 'theirs'}), read.seq));
  assert.deepEqual(command.body, {request_id: 'r2', expected_head: 2, payload: {...SETTINGS, query: 'mine'}});
  tab.send('accepted', 'a', {requestId: 'r2', receipt: {version: 3}});
  assert.equal(tab.form('a').base_version, 3);
});

test('R5: keep mine without the save action keeps the conflict and the edits', () => {
  const tab = session();
  tab.load('a', mr2(1));
  tab.edit('a', 'query', 'mine');
  tab.send('save', 'a', {requestId: 'r1'});
  tab.send('conflict', 'a', {requestId: 'r1', reason: form.VERSION_CONFLICT, currentVersion: 100});
  const [read] = reads(tab.send('keepMine', 'a', {requestId: 'r2'}));
  assert.deepEqual(commands(tab.load('a', mr2(100, SETTINGS, {allowed: ACTIVE.slice(1)}), read.seq)), []);
  assert.deepEqual([tab.form('a').conflict.keep, tab.form('a').edited.query, tab.on('a')], [true, 'mine', ['edit', 'loadCurrent', 'keepMine']]);
});

test('E130: the result of a pause names the activation of the tab, and the next read shows the new one', () => {
  const tab = session();
  tab.load('a', mr2(2, SETTINGS, {allowed: ACTIVE, activations: [activation('A', 2, true)]}));
  const [command] = commands(tab.send('pause', 'a', {requestId: 'r1'}));
  assert.deepEqual(command.body, {request_id: 'r1', payload: {activation_id: 'A'}});
  tab.load('a', mr2(3, SETTINGS, {allowed: ACTIVE, activations: [activation('B', 3, true), activation('A', 2, false)]}));
  const effects = tab.send('duplicate', 'a', {requestId: 'r1', receipt: {version: null}});
  assert.deepEqual(results(effects), [{kind: 'pause', status: 'duplicate', reason: null, version: null, activation: {id: 'A', version: 2, at: '2026-10-28T10:01:00+00:00'}}]);
  assert.equal(reads(effects).length, 1);
  assert.equal(tab.form('a').activation.id, 'B');
});

test('E141: only the request ID of the save proves it, not equal settings', () => {
  for (const [request, proved] of [['m1:configure:r1', true], ['m1:configure:other', false]]) {
    const tab = session();
    tab.load('a', mr2(1));
    tab.edit('a', 'query', 'mine');
    tab.send('save', 'a', {requestId: 'r1'});
    tab.send('uncertain', 'a', {requestId: 'r1'});
    const [read] = reads(tab.send('checkSaved', 'a'));
    const effects = tab.load('a', mr2(2, {...SETTINGS, query: 'mine'}, {request}), read.seq);
    assert.deepEqual(results(effects).map(result => [result.status, result.version]), proved ? [['proved', 2]] : []);
    assert.equal(tab.form('a').uncertain === null, proved);
    assert.equal(offers(tab.state, 'a').discardUncertain, !proved);
    assert.deepEqual(reads(effects), []);
  }
});

test('S20-G18: a read proves an activation by its request and a pause by its disabled activation', () => {
  const run = (open, kind, before, after) => {
    const tab = session();
    tab.load('a', before);
    for (const type of open) tab.send(type, 'a', {requestId: 'r1'});
    assert.equal(tab.form('a').in_flight.kind, kind);
    tab.send('uncertain', 'a', {requestId: 'r1'});
    const [read] = reads(tab.send('checkSaved', 'a'));
    tab.load('a', after, read.seq);
    return tab.form('a').uncertain;
  };
  const activated = mr2(1, SETTINGS, {allowed: ACTIVE, activations: [activation('A', 1, true, 'm1:activation:r1')]});
  assert.equal(run(['openActivation', 'confirmActivation'], 'activate', mr2(1), activated), null);
  assert.equal(run(['openActivation', 'confirmActivation'], 'activate', mr2(1), mr2(1)).checked, true);
  assert.equal(run(['pause'], 'pause', activated, mr2(1, SETTINGS, {activations: [activation('A', 1, false)]})), null);
  assert.equal(run(['pause'], 'pause', activated, activated).checked, true);
});

test('E142: a lost collection offers the resend and the discard, and no check', () => {
  const tab = session();
  tab.load('a', mr2(1));
  assert.deepEqual(tab.send('collect', 'a', {requestId: 'r0'}), []);
  assert.equal(tab.form('a').notice, 'monitoring.form.inputRequired');
  tab.edit('a', 'window_end', '2026-10-28T10:00:00Z');
  const sent = commands(tab.send('collect', 'a', {requestId: 'r1'}));
  assert.deepEqual(sent[0].body, {request_id: 'r1', expected_head: 1, payload: {window_end: '2026-10-28T10:00:00Z'}});
  tab.send('uncertain', 'a', {requestId: 'r1'});
  assert.deepEqual(tab.on('a'), ['edit', 'resend', 'discardUncertain']);
  assert.deepEqual(commands(tab.send('resend', 'a')), sent);
  tab.send('duplicate', 'a', {requestId: 'r1', receipt: {version: null}});
  assert.equal(tab.form('a').inputs.window_end, '2026-10-28T10:00:00Z');
});

test('E143: each accepted or duplicate result starts one read, a refusal starts none, and the next save uses the new version', () => {
  const tab = session();
  tab.load('a', mr2(1));
  tab.edit('a', 'query', 'one');
  tab.send('save', 'a', {requestId: 'r1'});
  const effects = tab.send('accepted', 'a', {requestId: 'r1', receipt: {version: 2}});
  assert.equal(reads(effects).length, 1);
  tab.edit('a', 'query', 'cushion');                       // equal to the stored settings of version 1
  tab.load('a', mr2(2, {...SETTINGS, query: 'one'}), reads(effects)[0].seq);
  assert.equal(tab.form('a').edited.query, 'cushion');
  const [command] = commands(tab.send('save', 'a', {requestId: 'r2'}));
  assert.deepEqual([command.body.expected_head, command.body.payload.query], [2, 'cushion']);
  for (const [type, count] of [['refused', 0], ['accepted', 1], ['duplicate', 1]]) {
    for (const kind of ['collect', 'assessVolume', 'assessControversy', 'pause']) {
      const other = session();
      other.load('a', mr2(1, SETTINGS, {allowed: ACTIVE, activations: [activation('A', 1, true)]}));
      for (const [field, value] of [['window_end', 'e'], ['detection_window_id', 'd'], ['window_id', 'w']]) other.edit('a', field, value);
      assert.equal(commands(other.send(kind, 'a', {requestId: 'r'})).length, 1);
      assert.equal(reads(other.send(type, 'a', {requestId: 'r', receipt: {version: null}, reason: 'x'})).length, count, `${kind} ${type}`);
    }
  }
});

test('E144, E145: an existing key offers only its topic, and the draft of the new topic stays', () => {
  const tab = session();
  tab.load(NEW_TOPIC, newTopicRead({defaults: SETTINGS}, ['configure_topic']));
  tab.send('openTopic', NEW_TOPIC);
  assert.deepEqual(tab.on(NEW_TOPIC), ['edit']);
  tab.edit(NEW_TOPIC, 'topic_key', 'cushion');
  tab.edit(NEW_TOPIC, 'query', 'draft');
  const [command] = commands(tab.send('save', NEW_TOPIC, {requestId: 'r1'}));
  assert.deepEqual([command.key, command.body.expected_head], ['cushion', null]);
  tab.edit(NEW_TOPIC, 'topic_key', 'b');
  assert.equal(tab.form(NEW_TOPIC).topic_key, 'cushion');
  tab.send('conflict', NEW_TOPIC, {requestId: 'r1', reason: form.VERSION_CONFLICT, currentVersion: 3});
  assert.deepEqual(tab.on(NEW_TOPIC), ['edit', 'openExisting']);
  const [read] = reads(tab.send('openExisting', NEW_TOPIC));
  assert.equal(read.topic, 'cushion');
  const effects = tab.load('cushion', mr2(3, {...SETTINGS, query: 'stored'}), read.seq);
  assert.deepEqual(effects, [{kind: 'open', topic: 'cushion'}]);
  assert.deepEqual([tab.form('cushion').edited.query, tab.form('cushion').base_version], ['stored', 3]);
  assert.deepEqual([tab.form(NEW_TOPIC).topic_key, tab.form(NEW_TOPIC).edited.query, tab.on(NEW_TOPIC)], ['cushion', 'draft', ['edit', 'save']]);
});

test('a new topic gives a later edit to its key and starts again', () => {
  const tab = session();
  tab.load(NEW_TOPIC, newTopicRead({defaults: SETTINGS}, ['configure_topic']));
  tab.send('openTopic', NEW_TOPIC);
  tab.edit(NEW_TOPIC, 'topic_key', 'serum');
  tab.send('save', NEW_TOPIC, {requestId: 'r1'});
  tab.edit(NEW_TOPIC, 'query', 'later');
  const effects = tab.send('accepted', NEW_TOPIC, {requestId: 'r1', receipt: {version: 1}});
  assert.deepEqual(effects.map(effect => [effect.kind, effect.topic]), [['open', 'serum'], ['result', 'serum'], ['read', 'serum']]);
  assert.deepEqual([tab.form(NEW_TOPIC).topic_key, tab.form(NEW_TOPIC).edited.query], ['', 'cushion']);
  tab.load('serum', mr2(1), reads(effects)[0].seq);
  assert.deepEqual([tab.form('serum').edited.query, isDirty(tab.form('serum'), 'serum'), newerVersion(tab.form('serum'), 'serum')], ['later', true, false]);
});

test('an integer setting takes only plain digits in its range, and an error stops the save and keeps the text', () => {
  assert.deepEqual(['60', '1', '1440'].map(text => settingValue('cadence_minutes', text)), [60, 1, 1440]);
  for (const text of ['', '0', '1441', '+5', '05', '5.0', ' 5', '５', '1e2']) assert.equal(settingValue('cadence_minutes', text), text);
  const tab = session();
  tab.load('a', mr2(1));
  tab.edit('a', 'max_records', '101');
  assert.deepEqual([fieldErrors(tab.form('a'), 'a'), tab.send('save', 'a', {requestId: 'r1'}), tab.form('a').edited.max_records], [['max_records'], [], '101']);
  assert.equal(tab.form('a').notice, 'monitoring.form.fieldErrors');
});

test('settings that cannot be read give empty fields and a save that repairs them', () => {
  const tab = session();
  const unreadable = {state: 'unreadable', code: 'monitoring_value_unreadable'};
  tab.load('a', mr2(1, unreadable, {allowed: ['configure_topic']}));
  assert.deepEqual([isDirty(tab.form('a'), 'a'), tab.form('a').edited.query], [false, '']);
  for (const [field, value] of Object.entries(SETTINGS)) tab.edit('a', field, String(value));
  const [command] = commands(tab.send('save', 'a', {requestId: 'r1'}));
  assert.deepEqual(command.body.payload, SETTINGS);
});
