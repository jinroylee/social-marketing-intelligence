/** Bounded check of the monitoring form reducer (S20 AC15): each order of the events up to a depth, against a model owner.
 *
 * `checkMonitoring(module, {depth, limit, firstOnly})` explores breadth first and returns
 * `{states, transitions, depth, exhausted, seconds, violations, paths, seen}`. `violations` maps a broken rule to the number of
 * transitions that broke it, `paths` maps it to a shortest list of events, `seen` lists the events that occurred.
 *
 * Model: the topics `a` and `b` exist on the owner, `c` does not. Tab 1 is the reducer with its requests. A second writer adds a
 * revision, an activation and a pause of `a`, and creates `c`. The owner has at most `LIMIT` revisions for each topic. A request can be
 * applied or lost before the owner, and its answer can arrive or be lost. A read shows the owner at its delivery, or the older
 * owner state at its start. One read of the freshness view is open for each topic; the reads of the reducer are separate.
 *
 * `LATE_ORDERS` holds one order of events for each read purpose in which the read of the control arrives after a newer read (R1). The
 * checker runs them before the exploration, with the same oracle; the order of `openExisting` is longer than the default depth.
 *
 * The oracle (`ORACLE`) computes each fact F1-F8 and each effect from the events and the text of AC14. It never reads the reducer state.
 * After each transition the facts, the effects and the control table must be equal, and each control that is not offered must change
 * nothing. Two worlds are one state when they differ only in the names of request IDs and activations and in the size of the read
 * numbers (their order counts).
 *
 * The default profile has no other bound than its depth. `DEEP` gives the largest number of some events in one sequence, so that the
 * deep profile can explore every order of the remaining events to depth 12.
 *
 * S23: `assessEngagement` is a command of topic `a` as `assessVolume` is, with its own selected detection window. Only topic `a` has the
 * action `assess_engagement`, so the control table of topic `b` shows that the reducer offers the control only with its action. Each
 * command effect must name a kind of `KINDS`.
 *
 * S24: `assessSemanticShift` is one more command of topic `a`, with its own selected detection window and no baseline. Only topic `a`
 * has the action `assess_semantic_shift`, so the control table of topic `b` shows that the reducer offers the control only with its
 * action. The oracle takes each rule from the AC14 text of S20, as for the other assessment kinds.
 *
 * The integer field `cadence_minutes` carries every edit: 60 is stored at the start, 30 is an edit, 45 comes from the second writer,
 * and the text `0` is a field error.
 */
import {createHash} from 'node:crypto';
import {pathToFileURL} from 'node:url';

const NEW = '';
const LIMIT = 3;
const BASE = {query: 'q', cadence_minutes: 60, window_minutes: 120, max_records: 50, retention_hours: 24, source_policy_id: 'p'};
const settings = cadence => ({...BASE, cadence_minutes: cadence});
const SAVED = new Map([60, 30, 45, '0'].map(cadence => [cadence, Object.freeze(settings(cadence))]));
const VERSION_CONFLICT = 'monitoring_topic_version_conflict';
const REQUESTING = {save: 'save', confirmActivation: 'activate', pause: 'pause', collect: 'collect', assessVolume: 'assessVolume', assessEngagement: 'assessEngagement',
  assessControversy: 'assessControversy', assessSemanticShift: 'assessSemanticShift'};
const PROVABLE = ['save', 'activate', 'pause'];
const ALL_CONTROLS = ['edit', 'save', 'loadCurrent', 'keepMine', 'reload', 'openExisting', 'openActivation', 'confirmActivation', 'cancelActivation',
  'pause', 'collect', 'assessVolume', 'assessEngagement', 'assessControversy', 'assessSemanticShift', 'resend', 'checkSaved', 'discardUncertain'];
export const ALPHABET = Object.freeze(['editDifferent', 'editEqual', 'editInvalid', 'editInput', 'editKey', ...ALL_CONTROLS.filter(name => name !== 'edit'),
  'accepted', 'duplicate', 'refused', 'conflict', 'lostRequest', 'lostResponse', 'loaded', 'loadedOlder', 'loadedMissing', 'readFailed', 'timerRead',
  'openTopic', 'leaveTopic', 'localeChanged', 'writerRevision', 'writerActivation', 'writerPause', 'writerCreate',
  'lateLoadCurrent', 'lateKeepMine', 'lateCheckSaved', 'lateOpenExisting']);

/** `name:n` is the event `name` number `n` of a state, from 0. The last event of each order delivers the read of the control. */
export const LATE_ORDERS = Object.freeze({
  loadCurrent: ['editDifferent', 'loadCurrent', 'timerRead', 'writerRevision', 'loaded:1', 'loadedOlder'],
  keepMine: ['editDifferent', 'save', 'writerRevision', 'conflict', 'keepMine', 'timerRead', 'loaded:1', 'loaded'],
  checkSaved: ['editDifferent', 'save', 'lostResponse', 'checkSaved', 'timerRead', 'loaded:1', 'loaded'],
  openExisting: ['leaveTopic', 'openTopic:1', 'editDifferent', 'save', 'leaveTopic', 'openTopic:2', 'editKey', 'save', 'conflict', 'openExisting', 'accepted',
    'loadedOlder']});

/** The event budget of the deep profile (depth 12): a sequence holds each of these events at most this number of times. An event with 0
 * occurs in the default profile only; it changes no fact that the other events of a long sequence need. */
export const DEEP = Object.freeze({openTopic: 1, leaveTopic: 1, timerRead: 1, editDifferent: 1, editEqual: 0, editInvalid: 0, editInput: 0, editKey: 1,
  collect: 0, assessVolume: 0, assessEngagement: 0, assessControversy: 0, assessSemanticShift: 0, refused: 1, readFailed: 1, lostRequest: 1, lostResponse: 1, writerRevision: 1, writerActivation: 1,
  writerPause: 1, writerCreate: 1, loadedOlder: 1, cancelActivation: 0, resend: 1, reload: 1, save: 2, openActivation: 1, confirmActivation: 1, pause: 1,
  checkSaved: 1, loadCurrent: 1, keepMine: 1, discardUncertain: 1, openExisting: 1});

// The model owner.

function ownerRead(server, topic) {
  if (topic === NEW) return {version: 0, settings: SAVED.get(60), allowed: ['configure_topic'], suggested: null, activation: null, revisions: [], activations: []};
  const row = server[topic];
  if (row === undefined) return null;
  const active = row.activations.find(item => item.enabled);
  // S23: only topic `a` offers the engagement assessment, so the control table also checks a topic without that offer.
  const allowed = [...(row.version < LIMIT ? ['configure_topic'] : []), ...(active ? ['pause_topic'] : ['activate_topic']), 'collect_offline', 'assess_volume',
    ...(topic === 'a' ? ['assess_engagement'] : []), 'assess_controversy', ...(topic === 'a' ? ['assess_semantic_shift'] : [])];
  return {version: row.version, settings: SAVED.get(row.cadence), allowed, suggested: `end-${row.activations.length % 3}`,
    activation: active ? {id: active.id, version: active.version, at: 't'} : null, revisions: row.revisions, activations: row.activations};
}

function ownerApply(server, topic, kind, body) {
  const row = server[topic], id = body.request_id;
  const put = changes => ({...server, [topic]: {...row, ...changes}});
  const done = row?.done.find(item => item.id === id);
  if (kind === 'save') {
    if (done) return [server, {type: 'duplicate', receipt: {status: 'duplicate', version: done.version}}];
    const current = row?.version ?? 0;
    if ((body.expected_head ?? 0) !== current) return [server, {type: 'conflict', reason: VERSION_CONFLICT, currentVersion: current}];
    if (current >= LIMIT) return [server, {type: 'conflict', reason: 'monitoring_topic_revision_limit', currentVersion: null}];
    const next = {version: current + 1, cadence: body.payload.cadence_minutes, activations: row?.activations ?? [],
      revisions: [...(row?.revisions ?? []), {id: 'm1:configure:' + id, version: current + 1}], done: [...(row?.done ?? []), {id, version: current + 1}]};
    return [{...server, [topic]: next}, {type: 'accepted', receipt: {status: 'configured', version: current + 1}}];
  }
  if (done) return [server, {type: 'duplicate', receipt: {status: 'duplicate', version: done.version}}];
  const accept = (changes, version = null) => [put({...changes, done: [...row.done, {id, version}]}), {type: 'accepted', receipt: {status: 'done', version}}];
  if (kind === 'pause') {
    if (!row.activations.some(item => item.id === body.payload.activation_id && item.enabled)) return [server, {type: 'duplicate', receipt: {status: 'duplicate', version: null}}];
    return [put({activations: row.activations.map(item => (item.id === body.payload.activation_id ? {...item, enabled: false} : item))}),
      {type: 'accepted', receipt: {status: 'paused', version: null}}];
  }
  if (body.expected_head !== undefined && body.expected_head !== row.version) return [server, {type: 'conflict', reason: VERSION_CONFLICT, currentVersion: row.version}];
  if (kind !== 'activate') return accept({});
  if (row.activations.some(item => item.enabled)) return [server, {type: 'conflict', reason: 'monitoring_poll_already_active', currentVersion: null}];
  return accept({activations: [...row.activations, {id: 'act-' + id, request: 'm1:activation:' + id, enabled: true, version: row.version}]}, row.version);
}

// The oracle: the facts of one topic by the text of AC14.

const same = (a, b) => a === b || JSON.stringify(a) === JSON.stringify(b);
const cadence = value => value?.cadence_minutes;
const FACTS0 = {key: NEW, stored: null, allowed: [], suggested: null, activation: null, last: 0, older: 0, edited: null, base: 0, flight: null, unknown: null,
  conflict: null, confirming: null, check: null, failed: false, input: '', shownAfterReceipt: null, later: false};

/** F2: the form differs from the stored settings; the form of a new topic also when it has a key. */
const dirty = (o, topic) => o.stored !== null && (cadence(o.edited) !== cadence(o.stored.settings) || topic === NEW && o.key !== NEW);
const openSave = o => (o.flight?.kind === 'save' ? o.flight : o.unknown?.kind === 'save' ? o.unknown : null);

/** The control table of AC14. */
function table(o, topic) {
  if (o === undefined) return [];
  if (o.flight !== null || o.check !== null) return ['edit'];
  if (o.unknown !== null) {
    if (!PROVABLE.includes(o.unknown.kind)) return ['edit', 'resend', 'discardUncertain'];
    return o.unknown.checked ? ['edit', 'resend', 'checkSaved', 'discardUncertain'] : ['edit', 'resend', 'checkSaved'];
  }
  if (o.conflict !== null) {
    if (o.conflict.kind !== 'save') return ['edit', 'reload'];
    if (topic !== NEW) return ['edit', 'loadCurrent', 'keepMine'];
    return o.conflict.reason === VERSION_CONFLICT ? ['edit', 'openExisting'] : ['edit', 'save'];
  }
  if (o.confirming !== null) return ['confirmActivation', 'cancelActivation'];
  if (o.stored === null) return ['edit'];
  const can = action => o.allowed.includes(action);
  const list = ['edit'];
  if (dirty(o, topic) && can('configure_topic')) list.push('save');
  if (topic === NEW) return list;
  if (dirty(o, topic)) list.push('loadCurrent');
  if (can('activate_topic')) list.push('openActivation');
  if (can('pause_topic')) list.push('pause');
  return [...list, 'collect', 'assessVolume', ...(can('assess_engagement') ? ['assessEngagement'] : []), 'assessControversy',
    ...(can('assess_semantic_shift') ? ['assessSemanticShift'] : [])];
}

class Oracle {
  constructor(facts) { Object.assign(this, facts, {topics: {...facts.topics}, effects: [], rule: null, late: null}); }

  facts() { return {open: this.open, number: this.number, topics: this.topics}; }

  set(topic, changes) { this.topics[topic] = {...(this.topics[topic] ?? {...FACTS0, key: topic, edited: settings('')}), ...changes}; }

  read(topic) { this.effects.push({kind: 'read', topic, seq: ++this.number}); return this.number; }

  start(topic, kind, id, body, extra = {}) {
    const command = {kind, id, key: this.topics[topic].key, body, ...extra};
    this.set(topic, {flight: command, conflict: null});
    this.effects.push({kind: 'command', topic, command: kind, requestId: id, key: command.key, body});
  }

  save(topic, id, head) {
    const o = this.topics[topic];
    if (typeof cadence(o.edited) !== 'number' || topic === NEW && !['a', 'b', 'c'].includes(o.key)) return false;
    this.start(topic, 'save', id, {request_id: id, expected_head: head === 0 ? null : head, payload: o.edited});
    return true;
  }

  /** R1: no newer read of the topic has applied, and no receipt started a newer one. */
  fresh(topic, seq) { return seq >= Math.max(this.topics[topic]?.last ?? 0, this.topics[topic]?.older ?? 0); }

  /** R2 for one read that is not older. */
  applied(topic, seq, read) {
    const o = this.topics[topic] ?? {...FACTS0, key: topic, edited: settings('')};
    const pending = openSave(o);
    // R7: an edit after the send of a save, or after its receipt until a read shows the save, is an edit of the marketer.
    const editedSince = pending !== null && cadence(pending.body.payload) !== cadence(o.edited)
      || o.shownAfterReceipt !== null && cadence(o.shownAfterReceipt) !== cadence(o.edited);
    const unchanged = o.stored === null ? o.shownAfterReceipt === null || !editedSince : !dirty(o, topic) || o.shownAfterReceipt !== null;
    const takes = unchanged && !editedSince || cadence(o.edited) === cadence(read.settings);
    this.rule = editedSince ? 'R7' : 'R2';
    this.set(topic, {stored: {version: read.version, settings: read.settings}, allowed: read.allowed, suggested: read.suggested, activation: read.activation,
      last: seq, shownAfterReceipt: null, ...(takes ? {edited: read.settings, base: read.version} : {}),
      conflict: o.conflict !== null && o.conflict.kind !== 'save' && (o.conflict.current ?? 0) <= read.version ? null : o.conflict});
    if (o.confirming !== null && (o.confirming.version !== read.version || !read.allowed.includes('activate_topic'))) {
      this.set(topic, {confirming: null});
      this.effects.push({kind: 'confirmationClosed', topic});
    }
  }

  /** A save of `command` took effect at `version`; `shown` is true when a read already shows it. */
  effect(topic, command, version, shown) {
    if (topic !== NEW) { this.set(topic, {base: version, shownAfterReceipt: shown ? null : command.body.payload}); return topic; }
    const form = this.topics[NEW], key = command.key;
    const later = cadence(form.edited) !== cadence(command.body.payload);
    if (later || (this.topics[key]?.stored ?? null) === null) {
      this.set(key, {edited: form.edited, base: version, shownAfterReceipt: shown ? null : command.body.payload});
    }
    this.set(NEW, {key: NEW, edited: form.stored.settings, base: 0});
    if (this.open === NEW) { this.open = key; this.effects.push({kind: 'open', topic: key}); }
    return key;
  }

  result(topic, kind, status, more = {}) {
    this.effects.push({kind: 'result', topic, result: {kind, status, reason: null, version: null, activation: null, ...more}});
  }

  /** F7: the read `seq` ends the check that it belongs to. A failed read and an older read (R1) end it as failed and change nothing else. */
  checked(topic, seq, read, fresh) {
    const o = this.topics[topic];
    if (!o || o.check === null || o.check.seq !== seq) return;
    const {purpose, id, key} = o.check;
    this.set(topic, {check: null, failed: false});
    if (read === undefined || !fresh) {
      if (read !== undefined) this.late = 'late' + purpose[0].toUpperCase() + purpose.slice(1);
      this.set(topic, {failed: true});
      return;
    }
    if (purpose === 'checkSaved') {
      this.rule = 'F4';
      const {kind, id: sent, body} = o.unknown;
      const row = read === null ? undefined : kind === 'save' ? read.revisions.find(item => item.id === 'm1:configure:' + sent)
        : kind === 'activate' ? read.activations.find(item => item.request === 'm1:activation:' + sent)
          : read.activations.find(item => item.id === body.payload.activation_id && !item.enabled);
      if (row === undefined) { this.set(topic, {unknown: {...o.unknown, checked: true}}); return; }
      this.set(topic, {unknown: null});
      this.result(kind === 'save' ? this.effect(topic, o.unknown, row.version, true) : topic, kind, 'proved', {version: kind === 'save' ? row.version : null});
      return;
    }
    if (read === null) { this.set(topic, {failed: true}); return; }
    const source = this.topics[key];
    if (purpose === 'keepMine') {
      this.rule = 'R5';
      if (source.allowed.includes('configure_topic') && this.save(topic, id, source.stored.version)) this.set(topic, {base: source.stored.version});
      else this.set(topic, {conflict: {...o.conflict, keep: true}});
      return;
    }
    this.rule = purpose === 'openExisting' ? 'R14' : 'F5';
    this.set(topic, {conflict: null});
    this.set(key, {edited: source.stored.settings, base: source.stored.version, shownAfterReceipt: null});
    if (purpose === 'openExisting') { this.open = key; this.effects.push({kind: 'open', topic: key}); }
  }
}

function check(oracle, topic, purpose, id = null, key = oracle.topics[topic].key) {
  oracle.set(topic, {check: {purpose, seq: oracle.read(key), id, key}, failed: false});
}

/** The expected facts and effects of one event; the caller has checked that a control is offered. */
const ORACLE = {
  readStarted(o) { o.number += 1; },
  loaded(o, {topic, seq, read}) {
    const fresh = o.fresh(topic, seq);
    if (!fresh) o.rule = 'R1';
    else if (read !== null) o.applied(topic, seq, read);
    o.checked(topic, seq, read, fresh);
    if (topic !== NEW) o.checked(NEW, seq, read, fresh);
  },
  readFailed(o, {topic, seq}) { o.checked(topic, seq, undefined, false); if (topic !== NEW) o.checked(NEW, seq, undefined, false); },
  edit(o, {topic, field, value}) {
    const now = o.topics[topic];
    if (field === 'window_end') { if (topic !== NEW) o.set(topic, {input: value}); }
    else if (field === 'topic_key') { if (now.flight === null && now.unknown === null) o.set(topic, {key: value}); }
    else o.set(topic, {edited: SAVED.get(value === '0' ? value : Number(value))});
  },
  save(o, {topic, requestId}) { o.save(topic, requestId, o.topics[topic].base); },
  keepMine(o, {topic, requestId}) { check(o, topic, 'keepMine', requestId); },
  loadCurrent(o, {topic}) { check(o, topic, 'loadCurrent'); },
  checkSaved(o, {topic}) { check(o, topic, 'checkSaved'); },
  openExisting(o, {topic}) { check(o, topic, 'openExisting', null, o.topics[topic].conflict.key); },
  reload(o, {topic}) { o.read(topic); },
  openActivation(o, {topic}) { const {stored, suggested} = o.topics[topic]; o.set(topic, {confirming: {version: stored.version, end: suggested}}); },
  cancelActivation(o, {topic}) { o.set(topic, {confirming: null}); o.effects.push({kind: 'confirmationClosed', topic}); },
  confirmActivation(o, {topic, requestId: id}) {
    const {version, end} = o.topics[topic].confirming;
    o.set(topic, {confirming: null});
    o.start(topic, 'activate', id, {request_id: id, expected_head: version, payload: {first_window_end: end, confirmed: true}});
  },
  pause(o, {topic, requestId: id}) {
    const {activation} = o.topics[topic];
    o.start(topic, 'pause', id, {request_id: id, payload: {activation_id: activation.id}}, {activation});
  },
  collect(o, {topic, requestId: id}) {
    const {input, stored} = o.topics[topic];
    if (input !== '') o.start(topic, 'collect', id, {request_id: id, expected_head: stored.version, payload: {window_end: input}});
  },
  // Only topic `a` has selected windows; a form with no selected window sends nothing.
  assessVolume(o, {topic, requestId: id}) { if (topic === 'a') o.start(topic, 'assessVolume', id, {request_id: id, payload: {detection_window_id: 'd', baseline_window_id: null}}); },
  assessEngagement(o, {topic, requestId: id}) { if (topic === 'a') o.start(topic, 'assessEngagement', id, {request_id: id, payload: {detection_window_id: 'd', baseline_window_id: null}}); },
  assessControversy(o, {topic, requestId: id}) { if (topic === 'a') o.start(topic, 'assessControversy', id, {request_id: id, payload: {window_id: 'w'}}); },
  // S24 AC14: the shift form sends the pair; its empty baseline is null.
  assessSemanticShift(o, {topic, requestId: id}) {
    if (topic === 'a') o.start(topic, 'assessSemanticShift', id, {request_id: id, payload: {detection_window_id: 'd', baseline_window_id: null}});
  },
  resend(o, {topic}) {
    const {checked, ...command} = o.topics[topic].unknown;
    o.set(topic, {unknown: null, flight: command, check: null, failed: false});
    o.effects.push({kind: 'command', topic, command: command.kind, requestId: command.id, key: command.key, body: command.body});
  },
  discardUncertain(o, {topic}) { o.set(topic, {unknown: null, failed: false}); },
  answered(o, {type, topic, receipt}) {
    const command = o.topics[topic].flight;
    o.set(topic, {flight: null});
    const target = command.kind === 'save' ? o.effect(topic, command, receipt.version, false) : topic;
    o.result(target, command.kind, type, {version: receipt.version, activation: command.activation ?? null});
    o.set(target, {older: o.read(target)});           // R1: a read that started before the read of the receipt is older
  },
  refused(o, {topic, reason}) {
    const {kind} = o.topics[topic].flight;
    o.set(topic, {flight: null});
    o.result(topic, kind, 'refused', {reason});
  },
  conflict(o, {topic, reason, currentVersion}) {
    const {kind, key} = o.topics[topic].flight;
    o.set(topic, {flight: null, conflict: {kind, reason, current: currentVersion, key, keep: false}});
    o.result(topic, kind, 'conflict', {reason, version: currentVersion});
  },
  uncertain(o, {topic}) {
    const {flight} = o.topics[topic];
    o.set(topic, {flight: null, unknown: {...flight, checked: false}, failed: false});
    o.result(topic, flight.kind, 'uncertain');
  },
  openTopic(o, {topic}) { o.open = topic; },
  leaveTopic(o, {topic}) { if (o.open === topic) o.open = null; if (o.topics[topic]) o.set(topic, {confirming: null, check: null, failed: false}); },
  localeChanged() {}};
ORACLE.accepted = ORACLE.duplicate = ORACLE.answered;

/** The facts F1-F8 of a reducer state, in the shape of the oracle. */
const FACT_VIEWS = {
  F1: [o => [o.stored, o.allowed, o.suggested, o.activation], f => [f.stored, f.allowed, f.suggested, f.activation]],
  F2: [o => [o.key, o.edited.cadence_minutes, o.base, o.input], f => [f.topic_key, f.edited.cadence_minutes, f.base_version, f.inputs.window_end]],
  F3: [o => o.flight && [o.flight.kind, o.flight.id, o.flight.key, o.flight.body], f => f.in_flight && [f.in_flight.kind, f.in_flight.request_id, f.in_flight.topic_key, f.in_flight.body]],
  F4: [o => o.unknown && [o.unknown.kind, o.unknown.id, o.unknown.key, o.unknown.body, o.unknown.checked],
    f => f.uncertain && [f.uncertain.kind, f.uncertain.request_id, f.uncertain.topic_key, f.uncertain.body, f.uncertain.checked]],
  F5: [o => o.conflict && [o.conflict.kind, o.conflict.reason, o.conflict.current, o.conflict.keep], f => f.conflict && [f.conflict.kind, f.conflict.reason, f.conflict.current_version, f.conflict.keep]],
  F6: [o => o.confirming && [o.confirming.version, o.confirming.end], f => f.confirming && [f.confirming.version, f.confirming.first_window_end]],
  F7: [o => (o.check ? 'pending' : o.failed ? 'failed' : 'idle'), f => f.check.state],
  F8: [o => o.last, f => f.last_read]};
/** The rule of AC14 that an event tests; a wrong fact or effect names it. */
const RULE_OF = {resend: 'R4', conflict: 'R5', keepMine: 'R5', confirmActivation: 'R6', openActivation: 'R6', cancelActivation: 'F6', accepted: 'R7', duplicate: 'R7', leaveTopic: 'R8',
  localeChanged: 'R8', readFailed: 'R8', openTopic: 'R8', refused: 'R12', uncertain: 'F4', checkSaved: 'F7', loadCurrent: 'F7', openExisting: 'R14', discardUncertain: 'F4', reload: 'F5'};

const freeze = value => {
  if (value !== null && typeof value === 'object' && !Object.isFrozen(value)) { Object.freeze(value); for (const item of Object.values(value)) freeze(item); }
  return value;
};

/** The canonical text of a world. */
function keyOf(w) {
  const ids = new Map(), acts = new Map(), numbers = new Set([0]);
  const name = (map, value) => { if (value === null || value === undefined) return null; if (!map.has(value)) map.set(value, map.size); return map.get(value); };
  const command = c => c && [c.kind, name(ids, c.request_id), c.topic_key, c.body.expected_head ?? null, c.kind === 'save' ? c.body.payload.cadence_minutes : null,
    c.kind === 'pause' ? name(acts, c.body.payload.activation_id) : null, c.body.payload.first_window_end ?? c.body.payload.window_end ?? null, c.checked ?? null];
  for (const topic of Object.keys(w.st.topics)) {
    const f = w.st.topics[topic];
    numbers.add(f.last_read).add(f.receipt_seq);
    if (f.check.seq !== null) numbers.add(f.check.seq);
  }
  for (const item of w.net) if (item.seq !== undefined) numbers.add(item.seq);
  const order = [...numbers].sort((a, b) => a - b), rank = value => (value === null ? null : order.indexOf(value));
  const topics = Object.keys(w.st.topics).sort().map(topic => {
    const f = w.st.topics[topic];
    return [topic, f.topic_key, f.stored && [f.stored.version, f.stored.settings.cadence_minutes], f.allowed.length, f.allowed[0], f.allowed[1], f.suggested,
      name(acts, f.activation?.id), rank(f.last_read), rank(f.receipt_seq), f.edited.cadence_minutes, f.base_version, f.known?.cadence_minutes ?? null, f.inputs.window_end,
      command(f.in_flight), command(f.uncertain), f.conflict && [f.conflict.kind, f.conflict.reason, f.conflict.current_version, f.conflict.keep, f.conflict.topic_key],
      f.confirming && [f.confirming.version, f.confirming.first_window_end], f.check.state, f.check.purpose, rank(f.check.seq), name(ids, f.check.requestId), f.check.key];
  });
  const row = value => value && [value.version, value.cadence, value.activations.length % 3,
    value.activations.filter(item => item.enabled || acts.has(item.id) || ids.has(item.request?.slice(14))).map(item => [name(acts, item.id), item.enabled, item.version, ids.get(item.request?.slice(14)) ?? null]),
    value.done.filter(item => ids.has(item.id)).map(item => [ids.get(item.id), item.version])];
  const server = value => ['a', 'b', 'c'].map(topic => row(value[topic]) ?? null);
  const net = w.net.map(item => (item.kind === 'read' ? ['r', item.topic, rank(item.seq), item.from === w.server || item.topic === NEW ? null : row(item.from[item.topic]) ?? 0, item.timer]
    : ['c', item.topic, name(ids, item.requestId)]));
  return JSON.stringify([w.st.open, topics, server(w.server), net]);
}

export function checkMonitoring(form, {depth = 8, limit = 2_000_000, firstOnly = false, most = {}} = {}) {
  const {initialMonitoring, reduceMonitoring, offers, KINDS} = form;
  const started = process.hrtime.bigint();
  const violations = {}, paths = {}, seen = new Set();
  let transitions = 0;

  /** Dispatch one event to the reducer and to the oracle, compare, and perform the effects. */
  function dispatch(w, event, name) {
    const before = w.st;
    const {state, effects} = reduceMonitoring(before, event);
    const fail = text => { w.broken ??= text; };
    freeze(state);
    const oracle = new Oracle(w.facts);
    ORACLE[event.type](oracle, event);
    const rule = oracle.rule ?? RULE_OF[event.type] ?? 'R11';
    const facts = oracle.facts();
    if (state.open !== facts.open) fail(`${event.type === 'openExisting' || event.type === 'loaded' ? 'R14' : 'R8'}: the open view is wrong after ${event.type}`);
    if (state.next_seq !== facts.number) fail('R13: the number of reads is wrong');
    const topics = new Set([...Object.keys(state.topics), ...Object.keys(facts.topics)]);
    for (const topic of topics) {
      const got = state.topics[topic], want = facts.topics[topic];
      if (got === undefined || want === undefined) { fail(`R9: the topic states differ after ${event.type}`); continue; }
      if (got === before.topics[topic] && want === w.facts.topics[topic]) continue;
      const other = topic !== event.topic && ![...effects, ...oracle.effects].some(item => item.kind === 'open' && item.topic === topic);
      for (const [fact, [expected, actual]] of Object.entries(FACT_VIEWS)) {
        if (!same(expected(want), actual(got))) fail(`${other ? 'R9' : rule}: ${fact} is wrong after ${event.type}`);
      }
      if (event.type !== 'edit' && !same(got.inputs, before.topics[topic]?.inputs ?? got.inputs)) fail(`R12: ${event.type} changed the inputs`);
    }
    const reads = list => list.filter(item => item.kind === 'read').length;
    if (reads(effects) !== reads(oracle.effects)) fail(`R13: ${event.type} started ${reads(effects)} reads and not ${reads(oracle.effects)}`);
    const commands = list => list.filter(item => item.kind === 'command').length;
    if (commands(effects) > commands(oracle.effects)) fail(`R11: ${event.type} started a command`);
    if (!same(effects, oracle.effects)) fail(`${rule}: the effects of ${event.type} are wrong`);
    for (const effect of effects) {
      if (effect.kind === 'command') {
        if (!KINDS.includes(effect.command)) fail(`R11: the command ${effect.command} is not one of KINDS`);
        if (w.net.some(item => item.kind === 'command' && item.topic === effect.topic)) fail('R3: two commands of one topic are in flight');
        w.net = [...w.net, effect];
      } else if (effect.kind === 'read') w.net = [...w.net, {kind: 'read', topic: effect.topic, seq: effect.seq, from: w.server, timer: false}];
    }
    w.st = state;
    w.facts = facts;
    seen.add(name);
    if (oracle.late !== null) seen.add(oracle.late);
  }

  /** The checks of one reached state: the control table (R3, R10, R14), the controls that are not offered, and R10. */
  function inspect(w) {
    for (const topic of Object.keys(w.st.topics)) {
      const expected = table(w.facts.topics[topic], topic), got = offers(w.st, topic), f = w.st.topics[topic];
      for (const name of ALL_CONTROLS) {
        if (got[name] !== expected.includes(name)) return `${f.in_flight || f.uncertain ? 'R3' : f.conflict ? 'R5, R14' : 'AC14 table'}: ${name} is ${got[name] ? '' : 'not '}offered`;
        if (got[name]) continue;
        const probe = {type: name, topic, requestId: 'probe', field: 'cadence_minutes', value: '30'};
        const {state, effects} = reduceMonitoring(w.st, probe);
        if (state !== w.st || effects.length > 0) return `R3, R11: ${name} is not offered and changed the state`;
      }
      if ((f.in_flight !== null) !== w.net.some(item => item.kind === 'command' && item.topic === topic)) return 'R10: the command in flight has no request';
      if (f.check.state === 'pending' && !w.net.some(item => item.kind === 'read' && item.seq === f.check.seq)) return 'R10: the open check has no read';
      if (f.in_flight === null && f.check.state !== 'pending' && !Object.values(got).includes(true)) return 'R10: a state has no control';
    }
    const locale = reduceMonitoring(w.st, {type: 'localeChanged'});
    seen.add('localeChanged');
    return locale.state === w.st && locale.effects.length === 0 ? null : 'R8: a language change changed the state';
  }

  function moves(w) {
    const out = [];
    const add = (name, make) => out.push([name, make]);
    const act = (name, event) => add(name, next => dispatch(next, event(next), name));
    const id = next => `r${++next.ids}`;
    const {open} = w.st;
    if (open !== null) {
      const offer = offers(w.st, open), o = w.facts.topics[open];
      const edit = (name, field, value) => act(name, () => ({type: 'edit', topic: open, field, value}));
      if (o !== undefined && offer.edit) {
        if (cadence(o.edited) !== 30) edit('editDifferent', 'cadence_minutes', '30');
        if (cadence(o.edited) !== 60) edit('editEqual', 'cadence_minutes', '60');
        if (cadence(o.edited) !== '0' && open === 'a') edit('editInvalid', 'cadence_minutes', '0');
        if (open === 'a' && o.input === '') edit('editInput', 'window_end', 'e');
        if (open === NEW) for (const key of ['b', 'c']) if (o.key !== key) edit('editKey', 'topic_key', key);
      }
      for (const name of ALL_CONTROLS) {
        // Topic `b` shows the isolation of the topics (R9): its commands are the save and the pause.
        if (name === 'edit' || !offer[name] || open === 'b' && ['openActivation', 'collect', 'assessVolume', 'assessEngagement', 'assessControversy', 'assessSemanticShift'].includes(name)) continue;
        act(name, next => ({type: name, topic: open, requestId: name in REQUESTING || name === 'keepMine' ? id(next) : undefined}));
      }
      act('leaveTopic', () => ({type: 'leaveTopic', topic: open}));
      if (!w.net.some(item => item.timer && item.topic === open)) {
        add('timerRead', next => {
          dispatch(next, {type: 'readStarted', topic: open}, 'timerRead');
          next.net = [...next.net, {kind: 'read', topic: open, seq: next.st.next_seq, from: next.server, timer: true}];
        });
      }
    } else {
      for (const topic of ['a', 'b', NEW]) act('openTopic', () => ({type: 'openTopic', topic}));
    }
    // The second writer.
    const writer = (name, topic, change) => add(name, next => { seen.add(name); next.server = {...next.server, [topic]: change(next.server[topic])}; });
    const {a} = w.server;
    if (a.version < LIMIT) writer('writerRevision', 'a', row => ({...row, version: row.version + 1, cadence: 45}));
    if (!a.activations.some(item => item.enabled) && a.activations.length < 3) {
      writer('writerActivation', 'a', row => ({...row, activations: [...row.activations, {id: `w${row.activations.length}`, request: null, enabled: true, version: row.version}]}));
    }
    if (a.activations.some(item => item.enabled)) writer('writerPause', 'a', row => ({...row, activations: row.activations.map(item => ({...item, enabled: false}))}));
    if (w.server.c === undefined) writer('writerCreate', 'c', () => ({version: 1, cadence: 45, activations: [], revisions: [], done: []}));
    // The network.
    w.net.forEach((item, index) => {
      const take = next => { next.net = next.net.filter((_, i) => i !== index); };
      if (item.kind === 'read') {
        const deliver = (name, server) => add(name, next => {
          take(next);
          const read = ownerRead(server, item.topic);
          dispatch(next, {type: 'loaded', topic: item.topic, seq: item.seq, read}, read === null ? 'loadedMissing' : name);
        });
        deliver('loaded', w.server);
        if (item.topic !== NEW && item.from[item.topic] !== w.server[item.topic]) deliver('loadedOlder', item.from);
        add('readFailed', next => { take(next); dispatch(next, {type: 'readFailed', topic: item.topic, seq: item.seq}, 'readFailed'); });
        return;
      }
      const answer = {topic: item.topic, requestId: item.requestId};
      const [server, reply] = ownerApply(w.server, item.key, item.command, item.body);
      add(reply.type, next => { take(next); next.server = server; dispatch(next, {...reply, ...answer}, reply.type); });
      add('refused', next => { take(next); dispatch(next, {type: 'refused', reason: 'recent_x_fixture_unavailable', ...answer}, 'refused'); });
      add('lostRequest', next => { take(next); dispatch(next, {type: 'uncertain', ...answer}, 'lostRequest'); });
      if (server !== w.server) add('lostResponse', next => { take(next); next.server = server; dispatch(next, {type: 'uncertain', ...answer}, 'lostResponse'); });
    });
    return out;
  }

  /** The start: `a`, `b` and the new-topic form have their first read, and the inputs of the two assessment forms are selected. */
  function start(active) {
    const row = {version: 1, cadence: 60, activations: active ? [{id: 'w0', request: null, enabled: true, version: 1}] : [], revisions: [], done: []};
    const w = {st: freeze(initialMonitoring()), server: {a: row, b: {...row, activations: []}}, net: [], ids: 0, facts: {open: null, number: 0, topics: {}}, broken: null, trail: null, used: {}};
    for (const topic of ['a', 'b', NEW]) {
      dispatch(w, {type: 'readStarted', topic}, 'timerRead');
      dispatch(w, {type: 'loaded', topic, seq: w.st.next_seq, read: ownerRead(w.server, topic)}, 'loaded');
    }
    for (const [field, value] of [['detection_window_id', 'd'], ['engagement_detection_window_id', 'd'], ['window_id', 'w'], ['shift_detection_window_id', 'd']]) w.st = freeze(reduceMonitoring(w.st, {type: 'edit', topic: 'a', field, value}).state);
    dispatch(w, {type: 'openTopic', topic: 'a'}, 'openTopic');
    return w;
  }

  // One JavaScript set holds at most 2 ** 24 entries.
  const visited = Array.from({length: 16}, () => new Set());
  let states = 0;
  const bounded = Object.keys(most).sort();
  const report = (text, w, name) => {
    violations[text] = (violations[text] ?? 0) + 1;
    if (text in paths) return;
    const path = [name];
    for (let at = w?.trail ?? null; at !== null; at = at.from) path.unshift(at.name);
    paths[text] = path;
  };
  const enter = w => {
    const key = createHash('sha1').update(keyOf(w) + bounded.map(name => w.used[name] ?? 0).join()).digest('latin1').slice(0, 12);
    const shard = visited[key.charCodeAt(0) & 15];
    if (shard.has(key)) return false;
    shard.add(key);
    states += 1;
    return true;
  };
  const done = (level, exhausted) => ({states, transitions, depth: level, exhausted, seconds: Number(process.hrtime.bigint() - started) / 1e9,
    violations, paths, seen: [...seen].sort()});
  for (const [purpose, order] of Object.entries(LATE_ORDERS)) {
    let w = start(false);
    for (const step of order) {
      const [name, at = '0'] = step.split(':');
      const make = moves(w).filter(move => move[0] === name)[Number(at)]?.[1];
      const next = {...w, broken: make === undefined ? `order ${purpose}: ${step} is not possible` : null, trail: {name: step, from: w.trail}};
      make?.(next);
      transitions += 1;
      const text = next.broken ?? inspect(next);
      if (text) {
        report(text, w, step);
        if (firstOnly) return done(0, false);
        break;
      }
      w = next;
    }
  }
  let frontier = [start(false), start(true)];
  for (const w of frontier) {
    enter(w);
    const text = w.broken ?? inspect(w);
    if (text) report(text, null, 'start');
  }
  for (let level = 1; level <= depth; level += 1) {
    const following = [];
    for (let index = 0; index < frontier.length; index += 1) {
      const w = frontier[index];
      // A world is not needed after its moves: only its event names stay, for the report.
      frontier[index] = null;
      for (const [name, make] of moves(w)) {
        if (name in most && (w.used[name] ?? 0) >= most[name]) continue;
        const next = {...w, used: name in most ? {...w.used, [name]: (w.used[name] ?? 0) + 1} : w.used, broken: null, trail: {name, from: w.trail}};
        make(next);
        transitions += 1;
        if (next.broken) {
          report(next.broken, w, name);
          if (firstOnly) return done(level, false);
          continue;
        }
        if (!enter(next)) continue;
        const text = inspect(next);
        if (text) {
          report(text, w, name);
          if (firstOnly) return done(level, false);
          continue;
        }
        if (level < depth) following.push(next);
        if (states > limit) return done(level, false);
      }
    }
    frontier = following;
  }
  return done(depth, true);
}

if (process.argv[1] !== undefined && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const deep = process.argv.includes('--deep'), at = process.argv.indexOf('--depth');
  const module = await import(new URL('../../src/smi_review/static/client/monitoring-form.mjs', import.meta.url));
  const depth = at > 0 ? Number(process.argv[at + 1]) : deep ? 12 : 8;
  const {violations, paths, seen, ...values} = checkMonitoring(module, {depth, limit: deep ? 20_000_000 : 2_000_000, most: deep ? DEEP : {}});
  console.log(JSON.stringify(values));
  for (const text of Object.keys(violations)) console.log(`${violations[text]} x ${text}\n    ${paths[text].join(' > ')}`);
  const missing = ALPHABET.filter(name => !seen.includes(name) && !(deep && DEEP[name] === 0));
  if (missing.length > 0) console.log('not seen: ' + missing.join(', '));
  process.exitCode = Object.keys(violations).length > 0 ? 1 : 0;
}
