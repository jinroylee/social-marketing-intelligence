/** Command and form reducer of the S20 monitoring workspace M1 (contract AC14). Pure: no DOM, no timer, no transport, no random value.
 *
 * `reduceMonitoring(state, event)` returns `{state, effects}`. It never changes the given state. The screen performs each effect in order:
 *   - `{kind: 'command', topic, command, requestId, key, body}`: send one command. `command` is one of `KINDS`; `key` is the topic key of
 *     the path; `body` is the complete request body. One `requestId` always has the same body, so an exact resend sends it again.
 *   - `{kind: 'read', topic, seq}`: start one MR2 read of the topic with this read number; then dispatch `loaded` or `readFailed`.
 *   - `{kind: 'open', topic}`: open the topic view (one history entry).
 *   - `{kind: 'result', topic, result}`: state one command result one time.
 *   - `{kind: 'confirmationClosed', topic}`: the confirmation closed with no command, so the focus moves by rule K1.
 *
 * `topic` is a topic key, or `NEW_TOPIC` for the form of a new topic. Each topic has its own state, kept in screen memory only.
 *
 * Events: `readStarted {topic}` (the caller starts a read of its own; its number is `state.next_seq` after the event),
 * `loaded {topic, seq, read}` (`read` is `topicRead` or `newTopicRead`; null when the topic does not exist), `readFailed {topic, seq}`,
 * `edit {topic, field, value}` (a setting, an input of `INPUTS`, or `topic_key` of the new topic), the controls `save`, `keepMine`,
 * `confirmActivation`, `pause`, `collect`, `assessVolume`, `assessEngagement`, `assessControversy` and `assessSemanticShift` (each with `requestId`), `resend`, `checkSaved`,
 * `discardUncertain`, `loadCurrent`, `reload`, `openExisting`, `openActivation`, `cancelActivation`, the answers `accepted {receipt}`,
 * `duplicate {receipt}`, `refused {reason}`, `conflict {reason, currentVersion}` and `uncertain` (each with `requestId`), and
 * `openTopic`, `leaveTopic` and `localeChanged`.
 *
 * Exports (call shapes): `initialMonitoring()` gives the first state; `reduceMonitoring(state, event)` gives `{state, effects}`;
 * `offers(state, topic)` gives one boolean for each name of `CONTROLS`; `topicRead(data, allowed)` and `newTopicRead(data, allowed)` give the
 * `read` of a `loaded` event from an MR2 or MR1 body and its `allowed_actions`; `settingValue(field, text)`, `isDirty(form, topic)`,
 * `newerVersion(form, topic)` and `fieldErrors(form, topic)` read one topic state; `NEW_TOPIC`, `KINDS`, `CONTROLS`, `INPUTS`, `SETTINGS`,
 * `INTEGER_SETTINGS`, `CONFLICT_EVENT` and `VERSION_CONFLICT` are constants.
 *
 * S23 adds the control `assessEngagement` (MC7, the action `assess_engagement`). It has the rules R1-R14 and the facts F1-F8 of
 * `assessVolume`, with its own inputs `engagement_detection_window_id` and `engagement_baseline_window_id` and the payload
 * `{detection_window_id, baseline_window_id}`. Its state facts:
 *   - F3 `in_flight` of kind `assessEngagement` starts at `assessEngagement` (or at `resend` of its F4). It ends at the response
 *     (`accepted`, `duplicate`, `refused` or `conflict` of its request ID) and at a lost response (`uncertain`, which starts F4). A page
 *     leave (`leaveTopic`), a policy withdrawal (no reducer event: the server answers the command) and a language change (`localeChanged`)
 *     do not end it.
 *   - F4 `uncertain` of kind `assessEngagement` starts at `uncertain`. It ends at the response of its `resend` and at `discardUncertain`.
 *     No read proves its effect. A page leave, a policy withdrawal and a language change do not end it.
 *   - F5 `conflict` of kind `assessEngagement` starts at `conflict`. It offers `reload`, and it ends at an applied `loaded` with a version of at
 *     least its current version (any version when the answer named none). A page leave, a policy withdrawal and a language change do not end it.
 *   - The inputs (F2 `inputs`) start at `edit` and stay after `refused`, `conflict` and `uncertain` (R12).
 *
 * S24 adds the control `assessSemanticShift` (MC8, the action `assess_semantic_shift`). It is one more assessment kind with the rules
 * R1-R14 and the facts F1-F8 of `assessVolume` (S24 AC14 adds no fact and no end event). Its own inputs are `shift_detection_window_id`
 * and `shift_baseline_window_id`, and its payload is `{detection_window_id, baseline_window_id}`: an empty baseline is null, which asks
 * for a snapshot. F3, F4 and F5 of kind `assessSemanticShift` start and end at the same events as those of `assessEngagement` above.
 * `resend` sends the same request ID and body, so the owner answers `duplicate`; the screen starts no other resend.
 *
 * Rules R1-R14 and the facts F1-F8 are those of AC14. Three points need care:
 *   - An edit after the send of a save stays, also when it equals the older stored settings (R7). `untouched` compares the form with
 *     the settings of the open save, and with `known`, the settings of an accepted save that no read shows yet.
 *   - A receipt starts one MR2 read. A read that started before that read is older and changes nothing (R1), so `base_version` never
 *     goes below the version of the receipt. An older read of a control ends its check as `failed`, so the control is offered again; the
 *     step of the control (its proof, its settings, its command, its view) does not start.
 *   - `offers(state, topic)` is the one rule for the controls. The screen shows a control only when it is offered, and the reducer
 *     ignores a control event that it does not offer.
 */

export const NEW_TOPIC = '';
export const KINDS = Object.freeze(['save', 'activate', 'pause', 'collect', 'assessSemanticShift', 'assessVolume', 'assessEngagement', 'assessControversy']);
/** AC14 names this event `conflict`; the spelling equals an API error code (`tools/registry_literal_exceptions.toml`). */
export const CONFLICT_EVENT = 'conflict';
export const VERSION_CONFLICT = 'monitoring_topic_version_conflict';
export const CONTROLS = Object.freeze(['edit', 'save', 'loadCurrent', 'keepMine', 'reload', 'openExisting', 'openActivation', 'confirmActivation',
  'cancelActivation', 'pause', 'collect', 'assessVolume', 'assessEngagement', 'assessControversy', 'assessSemanticShift', 'resend', 'checkSaved',
  'discardUncertain']);
/** The integer settings and their inclusive bounds (the owner rules). */
export const INTEGER_SETTINGS = Object.freeze({cadence_minutes: [1, 1440], window_minutes: [1, 10080], max_records: [1, 100], retention_hours: [1, 720]});
export const SETTINGS = Object.freeze(['query', 'cadence_minutes', 'window_minutes', 'max_records', 'retention_hours', 'source_policy_id']);
/** The inputs of the collection form and of the four assessment forms; an empty baseline means no baseline. The engagement form (S23)
 * and the semantic shift form (S24) have their own two window choices, so a choice in one assessment form does not change another form. */
export const INPUTS = Object.freeze(['window_end', 'detection_window_id', 'baseline_window_id', 'window_id', 'engagement_detection_window_id',
  'engagement_baseline_window_id', 'shift_detection_window_id', 'shift_baseline_window_id']);
const ACTION = Object.freeze({save: 'configure_topic', openActivation: 'activate_topic', pause: 'pause_topic', collect: 'collect_offline',
  assessVolume: 'assess_volume', assessEngagement: 'assess_engagement', assessControversy: 'assess_controversy',
  assessSemanticShift: 'assess_semantic_shift'});
const PROVABLE = Object.freeze(['save', 'activate', 'pause']);
const DIGITS = /^(0|[1-9][0-9]*)$/;
const TOPIC_KEY = /^[a-z0-9_-]{1,80}$/;
const IDLE = Object.freeze({state: 'idle', purpose: null, seq: null, requestId: null, key: null});
const NO_INPUTS = Object.freeze(Object.fromEntries(INPUTS.map(name => [name, ''])));

const own = (value, key) => Object.prototype.hasOwnProperty.call(value, key);
const sameSettings = (a, b) => SETTINGS.every(name => a[name] === b[name]);
const isVersion = value => Number.isInteger(value) && value >= 0;

/** The form value of one typed text: the number of a valid integer setting, else the text as typed. */
export function settingValue(field, text) {
  if (!own(INTEGER_SETTINGS, field)) return text;
  const [low, high] = INTEGER_SETTINGS[field];
  const value = DIGITS.test(text) ? Number(text) : NaN;
  return value >= low && value <= high ? value : text;
}

/** The six form values of a stored settings record; a value that cannot be read is an empty field. */
function formSettings(settings) {
  const record = settings !== null && typeof settings === 'object' ? settings : {};
  return Object.fromEntries(SETTINGS.map(name => {
    const wanted = own(INTEGER_SETTINGS, name) ? 'number' : 'string';
    return [name, typeof record[name] === wanted ? record[name] : ''];
  }));
}

/** What the reducer needs of one MR2 body: `data` with `allowed_actions` of the envelope. */
export function topicRead(data, allowed) {
  const enabled = data.activations.find(row => row.enabled === true);
  return {version: data.version, settings: formSettings(data.current.settings), allowed: [...allowed], suggested: data.suggested_first_window_end,
    activation: enabled === undefined ? null : {id: enabled.activation_id, version: enabled.topic_version, at: enabled.activated_at},
    revisions: [data.current, ...data.revisions].filter(row => typeof row.request_id === 'string').map(row => ({id: row.request_id, version: row.version})),
    activations: data.activations.map(row => ({id: row.activation_id, request: row.request_id, enabled: row.enabled}))};
}

/** The same for the new-topic form: the MR1 defaults at version 0. */
export function newTopicRead(data, allowed) {
  return {version: 0, settings: formSettings(data.defaults), allowed: [...allowed], suggested: null, activation: null, revisions: [], activations: []};
}

/** A copy of the topic states with no prototype. The key grammar admits `constructor` and `__proto__`, which a plain object inherits; a
 * spread copy is a plain object, so it must not be used here (S20-R2-C1). */
const copyTopics = topics => Object.assign(Object.create(null), topics);

/** The state before the first read. */
export function initialMonitoring() {
  return {open: null, next_seq: 0, topics: copyTopics({})};
}

function blank(topic) {
  return {topic_key: topic, stored: null, allowed: [], suggested: null, activation: null, last_read: 0, receipt_seq: 0, edited: formSettings(null), base_version: 0,
    known: null, inputs: NO_INPUTS, in_flight: null, uncertain: null, conflict: null, confirming: null, check: IDLE, notice: null};
}

/** Whether the form differs from the stored settings (a new topic also differs when it has a key). */
export function isDirty(form, topic) {
  if (form.stored === null) return form.known !== null && !sameSettings(form.edited, form.known);
  return !sameSettings(form.edited, form.stored.settings) || topic === NEW_TOPIC && form.topic_key !== '';
}

/** Whether a read may replace the form: the marketer made no edit since the last read, or since the send of the last save (R2, R7). */
function untouched(form, topic) {
  const open = [form.in_flight, form.uncertain].find(command => command !== null && command.kind === 'save');
  if (open !== undefined && !sameSettings(form.edited, open.body.payload)) return false;
  return form.known === null ? !isDirty(form, topic) : sameSettings(form.edited, form.known);
}

/** Whether the form keeps edits over a stored version that is not its base (R2: `monitoring.form.newerVersion`). */
export function newerVersion(form, topic) {
  return form.stored !== null && isDirty(form, topic) && form.stored.version !== form.base_version;
}

/** The fields with an error; `save` sends nothing while one has an error. */
export function fieldErrors(form, topic) {
  const errors = Object.keys(INTEGER_SETTINGS).filter(name => typeof form.edited[name] !== 'number');
  return topic === NEW_TOPIC && !TOPIC_KEY.test(form.topic_key) ? ['topic_key', ...errors] : errors;
}

/** The controls that one topic state offers (the AC14 table). */
export function offers(state, topic) {
  const form = state.topics[topic];
  const on = new Set(form === undefined ? [] : offered(form, topic));
  return Object.freeze(Object.fromEntries(CONTROLS.map(name => [name, on.has(name)])));
}

function offered(form, topic) {
  if (form.in_flight !== null || form.check.state === 'pending') return ['edit'];
  if (form.uncertain !== null) {
    if (!PROVABLE.includes(form.uncertain.kind)) return ['edit', 'resend', 'discardUncertain'];
    return ['edit', 'resend', 'checkSaved', ...(form.uncertain.checked ? ['discardUncertain'] : [])];
  }
  if (form.conflict !== null) {
    if (form.conflict.kind !== 'save') return ['edit', 'reload'];
    if (topic !== NEW_TOPIC) return ['edit', 'loadCurrent', 'keepMine'];
    return ['edit', form.conflict.reason === VERSION_CONFLICT ? 'openExisting' : 'save'];
  }
  if (form.confirming !== null) return ['confirmActivation', 'cancelActivation'];
  const allowed = name => form.stored !== null && isVersion(form.stored.version) && form.allowed.includes(ACTION[name]);
  const dirty = isDirty(form, topic) && form.stored !== null;
  const commands = topic === NEW_TOPIC ? [] : ['pause', 'collect', 'assessSemanticShift', 'assessVolume', 'assessEngagement', 'assessControversy'].filter(allowed);
  return ['edit', ...(dirty && allowed('save') ? ['save'] : []), ...(dirty && topic !== NEW_TOPIC ? ['loadCurrent'] : []),
    ...(topic !== NEW_TOPIC && allowed('openActivation') && typeof form.suggested === 'string' ? ['openActivation'] : []),
    ...commands.filter(name => name !== 'pause' || form.activation !== null)];
}

/** One mutable step: `forms` replaces only the topic states that the event changes. */
function draftOf(state) {
  const effects = [];
  const draft = {...state, topics: copyTopics(state.topics)};
  return {draft, effects,
    get: topic => draft.topics[topic],
    set: (topic, changes) => { draft.topics[topic] = {...(draft.topics[topic] ?? blank(topic)), ...changes}; },
    read: topic => {
      draft.next_seq += 1;
      effects.push({kind: 'read', topic, seq: draft.next_seq});
      return draft.next_seq;
    }};
}

/** Send one new command: F3 starts, and an open conflict or notice of the topic ends. */
function send(step, topic, kind, requestId, payload, head, activation = null) {
  const form = step.get(topic);
  const body = {request_id: requestId, ...(head === undefined ? {} : {expected_head: head}), payload};
  step.set(topic, {in_flight: {kind, request_id: requestId, topic_key: form.topic_key, body, activation}, conflict: null, notice: null});
  step.effects.push({kind: 'command', topic, command: kind, requestId, key: form.topic_key, body});
}

function save(step, topic, requestId) {
  const form = step.get(topic);
  if (fieldErrors(form, topic).length > 0) {
    step.set(topic, {notice: 'monitoring.form.fieldErrors'});
    return false;
  }
  send(step, topic, 'save', requestId, {...form.edited}, form.base_version === 0 ? null : form.base_version);
  return true;
}

/** R1: no newer read of the topic has applied, and no receipt started a newer one. Ask before the read applies. */
function isFresh(step, topic, seq) {
  const form = step.get(topic);
  return seq >= Math.max(form?.last_read ?? 0, form?.receipt_seq ?? 0);
}

/** Apply one fresh read by R2. */
function apply(step, topic, seq, read) {
  const form = step.get(topic) ?? blank(topic);
  const changes = {stored: {version: read.version, settings: read.settings}, allowed: read.allowed, suggested: read.suggested, activation: read.activation,
    last_read: seq, known: null};
  if (untouched(form, topic) || sameSettings(form.edited, read.settings)) Object.assign(changes, {edited: read.settings, base_version: read.version});
  if (form.conflict !== null && form.conflict.kind !== 'save' && read.version >= (form.conflict.current_version ?? 0)) changes.conflict = null;
  if (form.confirming !== null && (form.confirming.version !== read.version || !read.allowed.includes(ACTION.openActivation))) {
    Object.assign(changes, {confirming: null, notice: 'monitoring.activation.versionChanged'});
    step.effects.push({kind: 'confirmationClosed', topic});
  }
  step.set(topic, changes);
}

/** Take the stored settings as the form: the edits end. */
function takeStored(step, topic) {
  const {stored} = step.get(topic);
  step.set(topic, {edited: stored.settings, base_version: stored.version, known: null});
}

/** The version that a `checkSaved` read proves for the unknown command, `null` with no version, or undefined with no proof (S20-G18). */
function proof(unknown, read) {
  if (unknown.kind === 'save') return read.revisions.find(row => row.id === 'm1:configure:' + unknown.request_id)?.version;
  const found = unknown.kind === 'activate' ? read.activations.some(row => row.request === 'm1:activation:' + unknown.request_id)
    : read.activations.some(row => row.id === unknown.body.payload.activation_id && row.enabled === false);
  return found ? null : undefined;
}

function result(step, topic, kind, status, values = {}) {
  step.effects.push({kind: 'result', topic, result: {kind, status, reason: null, version: null, activation: null, ...values}});
}

/** A save took effect at `version`: the edits stay, and the base moves (R7). A new topic gives its later edit to its key and starts again.
 * `known` holds the saved settings until a read shows them; after a proof, the read of the proof has shown them. */
function saved(step, topic, command, version, known) {
  const form = step.get(topic);
  if (topic !== NEW_TOPIC) {
    step.set(topic, {base_version: version, known});
    return topic;
  }
  const key = command.topic_key;
  if (!sameSettings(form.edited, command.body.payload)) step.set(key, {edited: form.edited, base_version: version, known});
  else if ((step.get(key)?.stored ?? null) === null) step.set(key, {edited: command.body.payload, base_version: version, known});
  step.set(topic, {topic_key: '', edited: form.stored.settings, base_version: 0});
  if (step.draft.open === NEW_TOPIC) {
    step.draft.open = key;
    step.effects.push({kind: 'open', topic: key});
  }
  return key;
}

function receipt(step, event) {
  const {topic} = event;
  const command = step.get(topic).in_flight;
  step.set(topic, {in_flight: null, notice: null});
  const target = command.kind === 'save' ? saved(step, topic, command, event.receipt.version, command.body.payload) : topic;
  result(step, target, command.kind, event.type, {version: event.receipt.version, activation: command.activation});
  const seq = step.read(target);
  step.set(target, {receipt_seq: seq});
}

/** End the check of `topic` that the read `seq` belongs to; `read` is null when the topic does not exist, undefined when it failed. A read
 * that is not `fresh` (R1) starts the step of no purpose. */
function resolveCheck(step, topic, seq, read, fresh) {
  const form = step.get(topic);
  if (form === undefined || form.check.state !== 'pending' || form.check.seq !== seq) return;
  const {purpose, requestId, key} = form.check;
  const failed = () => step.set(topic, {check: {...IDLE, state: 'failed', purpose}});
  if (read === undefined || !fresh) return failed();
  step.set(topic, {check: IDLE});
  if (purpose === 'checkSaved') {
    const unknown = form.uncertain;
    const version = read === null ? undefined : proof(unknown, read);
    if (version === undefined) return step.set(topic, {uncertain: {...unknown, checked: true}});
    step.set(topic, {uncertain: null});
    return result(step, unknown.kind === 'save' ? saved(step, topic, unknown, version, null) : topic, unknown.kind, 'proved', {version});
  }
  if (read === null) return failed();
  if (purpose === 'openExisting') {
    step.set(topic, {conflict: null});
    takeStored(step, key);
    step.draft.open = key;
    return step.effects.push({kind: 'open', topic: key});
  }
  if (purpose === 'loadCurrent') {
    takeStored(step, topic);
    return step.set(topic, {conflict: null, notice: null});
  }
  const {stored, allowed, conflict} = step.get(topic);
  if (allowed.includes(ACTION.save)) {
    const before = step.get(topic).base_version;
    step.set(topic, {base_version: stored.version});
    if (save(step, topic, requestId)) return undefined;
    step.set(topic, {base_version: before});
  }
  return step.set(topic, {conflict: {...conflict, keep: true}});
}

function startCheck(step, topic, purpose, {requestId = null, key = step.get(topic).topic_key} = {}) {
  const seq = step.read(key);
  step.set(topic, {check: {state: 'pending', purpose, seq, requestId, key}, notice: null});
}

/** The payload of a window pair from two inputs: null while the detection window is empty; an empty baseline is null. */
const pair = (detection, baseline) => inputs => (inputs[detection] === '' ? null
  : {detection_window_id: inputs[detection], baseline_window_id: inputs[baseline] === '' ? null : inputs[baseline]});
/** The payload builder of each command form: the payload from the inputs, or null while a needed input is empty. */
const PAYLOADS = Object.freeze({
  collect: inputs => (inputs.window_end === '' ? null : {window_end: inputs.window_end}),
  assessVolume: pair('detection_window_id', 'baseline_window_id'),
  assessEngagement: pair('engagement_detection_window_id', 'engagement_baseline_window_id'),
  assessControversy: inputs => (inputs.window_id === '' ? null : {window_id: inputs.window_id}),
  assessSemanticShift: pair('shift_detection_window_id', 'shift_baseline_window_id'),
});

const CONTROL_EVENTS = {
  edit(step, {topic, field, value}) {
    const form = step.get(topic);
    if (INPUTS.includes(field)) {
      if (topic !== NEW_TOPIC) step.set(topic, {inputs: {...form.inputs, [field]: value}});
    } else if (field === 'topic_key') {
      if (topic === NEW_TOPIC && form.in_flight === null && form.uncertain === null) step.set(topic, {topic_key: value});
    } else if (SETTINGS.includes(field)) {
      step.set(topic, {edited: {...form.edited, [field]: settingValue(field, value)}});
    }
  },
  save(step, {topic, requestId}) { save(step, topic, requestId); },
  loadCurrent(step, {topic}) { startCheck(step, topic, 'loadCurrent'); },
  keepMine(step, {topic, requestId}) { startCheck(step, topic, 'keepMine', {requestId}); },
  checkSaved(step, {topic}) { startCheck(step, topic, 'checkSaved'); },
  openExisting(step, {topic}) { startCheck(step, topic, 'openExisting', {key: step.get(topic).conflict.topic_key}); },
  reload(step, {topic}) { step.read(topic); },
  openActivation(step, {topic}) {
    const {stored, suggested} = step.get(topic);
    step.set(topic, {confirming: {version: stored.version, first_window_end: suggested}, notice: null});
  },
  cancelActivation(step, {topic}) {
    step.set(topic, {confirming: null});
    step.effects.push({kind: 'confirmationClosed', topic});
  },
  confirmActivation(step, {topic, requestId}) {
    const {version, first_window_end: end} = step.get(topic).confirming;
    step.set(topic, {confirming: null});
    send(step, topic, 'activate', requestId, {first_window_end: end, confirmed: true}, version);
  },
  pause(step, {topic, requestId}) {
    const {activation} = step.get(topic);
    send(step, topic, 'pause', requestId, {activation_id: activation.id}, undefined, activation);
  },
  resend(step, {topic}) {
    const {checked, ...command} = step.get(topic).uncertain;
    step.set(topic, {in_flight: command, uncertain: null, check: IDLE, notice: null});
    step.effects.push({kind: 'command', topic, command: command.kind, requestId: command.request_id, key: command.topic_key, body: command.body});
  },
  discardUncertain(step, {topic}) { step.set(topic, {uncertain: null, check: IDLE}); }};
for (const kind of ['collect', 'assessSemanticShift', 'assessVolume', 'assessEngagement', 'assessControversy']) {
  CONTROL_EVENTS[kind] = (step, {topic, requestId}) => {
    const payload = PAYLOADS[kind](step.get(topic).inputs);
    if (payload === null) step.set(topic, {notice: 'monitoring.form.inputRequired'});
    else send(step, topic, kind, requestId, payload, kind === 'collect' ? step.get(topic).stored.version : undefined);
  };
}

const ANSWERS = {
  accepted: receipt,
  duplicate: receipt,
  refused(step, {topic, reason}) {
    const {kind} = step.get(topic).in_flight;
    step.set(topic, {in_flight: null});
    result(step, topic, kind, 'refused', {reason});
  },
  [CONFLICT_EVENT](step, {topic, reason, currentVersion}) {
    const {kind, topic_key: key} = step.get(topic).in_flight;
    step.set(topic, {in_flight: null, conflict: {kind, reason, current_version: currentVersion ?? null, topic_key: key, keep: false}});
    result(step, topic, kind, CONFLICT_EVENT, {reason, version: currentVersion ?? null});
  },
  uncertain(step, {topic}) {
    const command = step.get(topic).in_flight;
    step.set(topic, {in_flight: null, uncertain: {...command, checked: false}, check: IDLE});
    result(step, topic, command.kind, 'uncertain');
  }};

const OTHER_EVENTS = {
  readStarted(step) { step.draft.next_seq += 1; },
  loaded(step, {topic, seq, read}) {
    const fresh = isFresh(step, topic, seq);
    if (fresh && read !== null) apply(step, topic, seq, read);
    resolveCheck(step, topic, seq, read, fresh);
    if (topic !== NEW_TOPIC) resolveCheck(step, NEW_TOPIC, seq, read, fresh);
  },
  readFailed(step, {topic, seq}) {
    resolveCheck(step, topic, seq, undefined, false);
    if (topic !== NEW_TOPIC) resolveCheck(step, NEW_TOPIC, seq, undefined, false);
  },
  openTopic(step, {topic}) { step.draft.open = topic; },
  leaveTopic(step, {topic}) {
    if (step.draft.open === topic) step.draft.open = null;
    const form = step.get(topic);
    if (form !== undefined && (form.confirming !== null || form.check.state !== 'idle')) step.set(topic, {confirming: null, check: IDLE});
  }};

/** The reducer: `{state, effects}` for one event. An event that the state does not offer, or that answers no open command, changes nothing. */
export function reduceMonitoring(state, event) {
  const {type, topic} = event;
  const form = state.topics[topic];
  let run;
  if (own(CONTROL_EVENTS, type)) run = offers(state, topic)[type] ? CONTROL_EVENTS[type] : undefined;
  else if (own(ANSWERS, type)) run = form?.in_flight && form.in_flight.request_id === event.requestId ? ANSWERS[type] : undefined;
  else if (own(OTHER_EVENTS, type)) run = OTHER_EVENTS[type];
  if (run === undefined) return {state, effects: []};
  const step = draftOf(state);
  run(step, event);
  return {state: step.draft, effects: step.effects};
}
