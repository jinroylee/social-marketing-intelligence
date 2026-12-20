/** Settings form reducer of the S16 discovery screen D1 (contract AC11). Pure: no DOM, no timer, no transport, no random value.
 *
 * `reduceForm(state, event)` returns `{state, effects}`. The state is frozen; the screen keeps it and performs each effect in order:
 *   - `{kind: 'command', command, requestId, body}`: send one D1 command. `command` is `save` (DC1), `activate` or `deactivate` (DC2) or
 *     `tick` (DC3); `body` is the complete request body. One `requestId` always has the same body, so an exact resend sends it again.
 *   - `{kind: 'read', seq}`: start one DR1 read with this read sequence number; dispatch `loaded {seq, read}` or `readFailed {seq}`.
 * Every other DR1 read (timer, focus, navigation, after a receipt) first dispatches `readStarted`; its effect gives the number.
 *
 * Events (`type` and fields): `readStarted`, `loaded {seq, read}` (`read` is the DR1 `data` with `allowed_actions`), `readFailed {seq}`,
 * `edit {field, value}` or `edit {field: 'keywords', index, part, value}` (`part` is `key`, `query` or `subject_ids`; a subject value
 * is the text of the field), `addKeyword`, `removeKeyword {index}`, `save {requestId}`, `activate {requestId}`,
 * `deactivate {requestId}`, `tick {requestId}`, `resend`, `accepted {receipt}`, `duplicate {receipt}`, `conflict {currentVersion}`,
 * `refused {reason}`, `uncertain`, `loadCurrent`, `keepMine {requestId}`, `reload`, `checkSaved`, `withheld`, `navigated`,
 * `localeChanged {locale}`. The caller gives each request ID: the reducer never makes one, and it uses a given ID only for a new command.
 *
 * Rules R1-R9 of the contract: an older DR1 result never replaces a newer one; a dirty form keeps its edits and its base version; while a
 * command is in flight or its result is not known, no other command starts, except the exact resend; a conflict keeps the edits and
 * offers "load current" and "keep mine" for a save or one reload for the other commands; locale, withhold and navigation change no field.
 * The form is dirty exactly when its canonical document differs from the stored document. An unconfigured schedule has the DR1
 * `defaults` as its stored document, so the untouched default form is not dirty.
 *
 * `edited_since_send` records a user action as a state fact (S16-R2-C3, S16-R3-C1): null when no command is open; false at the send
 * of a command when it is null; true after an edit, an added row or a removed row while a command is in flight, unknown, or between
 * its receipt and the first DR1 read applied after it. Another command and an exact resend keep it. `receipt` (`{seq, version}` or
 * null) holds the read sequence number of the DR1 read that the last `accepted` or `duplicate` receipt started, and the receipt
 * version. The fact and `receipt` end at the first applied DR1 read whose sequence number is at least `receipt.seq` and that arrives
 * while no command is in flight or unknown; a refusal and a conflict end them only when no receipt read is open. While the fact is
 * true, a DR1 read replaces the edits only when they equal the document of that read (R7). A DR1 read whose version is below
 * `receipt.version` started before the receipt and is older (R6), so `base_version` never goes below the receipt version.
 *
 * `offers(state)` gives the controls that a state offers (S16-R4-C4). The screen renders and enables each control from it, and the
 * reducer ignores a recovery or a check that it does not offer. While a command result is not known, only the check and the resend are
 * offered (R3); the save conflict stays, and its actions show again when the check read succeeds.
 */

export const KINDS = Object.freeze(['save', 'activate', 'deactivate', 'tick']);
/** The contract (AC11) names this event and the state field `conflict`. The spelling equals the API error code `conflict` with another
 * meaning: `tools/registry_literal_exceptions.toml` exempts it in this file only, so the screen imports the event name from here. */
export const CONFLICT_EVENT = 'conflict';
const ACTION = Object.freeze({save: 'configure_schedule', activate: 'change_activation', deactivate: 'change_activation',
  tick: 'tick_schedule'});
/** The integer fields of the settings document and their inclusive bounds (the owner rules). */
export const INTEGER_FIELDS = Object.freeze({lookback_days: [1, 30], daily_allowance: [1, 100000]});
export const INTEGER_REQUIRED = 'discovery.form.integerRequired';
const DIGITS = /^(0|[1-9][0-9]*)$/;

/** Parse one integer field: only ASCII decimal digits with no sign, space or leading zero, from `min` to `max`. */
export function parseInteger(text, min, max) {
  if (typeof text !== 'string' || !DIGITS.test(text)) return {error: INTEGER_REQUIRED};
  const value = Number(text);
  return Number.isSafeInteger(value) && value >= min && value <= max ? {value} : {error: INTEGER_REQUIRED};
}

/** The canonical text of a value: JSON with object keys sorted and lists in their order. */
export function canonical(value) {
  if (Array.isArray(value)) return `[${value.map(canonical).join(',')}]`;
  if (value !== null && typeof value === 'object') {
    return `{${Object.keys(value).sort().map(key => `${JSON.stringify(key)}:${canonical(value[key])}`).join(',')}}`;
  }
  return JSON.stringify(value) ?? 'null';
}

const copy = value => (value === undefined ? undefined : JSON.parse(JSON.stringify(value)));
const deepFreeze = value => {
  if (value !== null && typeof value === 'object' && !Object.isFrozen(value)) {
    Object.freeze(value);
    for (const item of Object.values(value)) deepFreeze(item);
  }
  return value;
};

/** The stored document of a DR1 read: the current document, or the defaults of an unconfigured schedule. */
function storedOf(read) {
  return {document: copy(read.current === null || read.current === undefined ? read.defaults : read.current.document), version: read.version};
}

/** Whether the form differs from the stored document (S16-G3). */
export function isDirty(state) {
  return canonical(state.edited) !== canonical(state.stored.document);
}

/** The text that a field shows: an integer field keeps the typed text; a subject list shows one subject on each line. */
export function fieldText(state, field) {
  return field in state.texts ? state.texts[field] : state.edited[field];
}

/** The integer fields that have an error; the form sends no command while one has an error. */
export function fieldErrors(state) {
  const errors = {};
  for (const field of Object.keys(INTEGER_FIELDS)) if (typeof state.edited[field] !== 'number') errors[field] = INTEGER_REQUIRED;
  return errors;
}

const isText = value => typeof value === 'string';
const isKeyword = item => item !== null && typeof item === 'object' && !Array.isArray(item) && isText(item.key) && isText(item.query)
  && Array.isArray(item.subject_ids) && item.subject_ids.every(isText);

/** The DC1 payload of the form, or null when a field has an error or holds a value that is not of its type (an unreadable value). */
export function formDocument(state) {
  const document = state.edited;
  if (document === null || typeof document !== 'object' || Array.isArray(document)) return null;
  if (Object.keys(fieldErrors(state)).length > 0 || !isText(document.timezone) || !isText(document.daily_at)) return null;
  if (!Array.isArray(document.keywords) || !document.keywords.every(isKeyword)) return null;
  return copy({timezone: document.timezone, daily_at: document.daily_at, lookback_days: document.lookback_days,
    daily_allowance: document.daily_allowance, keywords: document.keywords});
}

/** The first form state of a DR1 read; `seq` is its read sequence number. */
export function initialForm(read, seq = 0, locale = 'en') {
  const stored = storedOf(read);
  return deepFreeze({stored, base_version: stored.version, edited: copy(stored.document), texts: {}, fields_touched: [],
    allowed: [...(read.allowed_actions ?? [])], in_flight: null, uncertain: null, conflict: null, check: 'idle', last_read_seq: seq,
    next_seq: seq, waiting: null, recent: null, notice: null, result: null, locale, edited_since_send: null, receipt: null});
}

/** The controls that a form state offers (AC11 R2-R5, R9, S16-G4). `true` means the screen shows the control enabled.
 *   - `checkSaved` and `resend` only while a command result is not known; the check not while its read is open.
 *   - `save`, `activate`, `deactivate` and `tick` only with their allowed action, while no command is in flight or unknown and no read of
 *     the form is open. The screen shows one of `activate` and `deactivate`, from the DR1 mode.
 *   - `loadCurrent` and `keepMine` for a save conflict, `reload` for a conflict of another command: not while a command result is not
 *     known (R3) and not while the read of the recovery is open. A command in flight does not stop them (R4, R5).
 *   - `addKeyword` while the list has fewer than ten rows, `removeKeyword` while it has a row; not for an unreadable list.
 * The edit fields are not here: they are offered in every state, and the screen disables them for a reader without the operator role. */
export function offers(state) {
  const unknown = state.uncertain !== null;
  const free = state.in_flight === null && !unknown && state.waiting === null;
  const can = kind => free && state.allowed.includes(ACTION[kind]);
  const choice = state.conflict !== null && !unknown && state.conflict.read !== 'pending' ? state.conflict.kind : null;
  const rows = Array.isArray(state.edited.keywords) ? state.edited.keywords.length : null;
  return Object.freeze({checkSaved: unknown && state.check !== 'pending', resend: unknown && state.in_flight === null,
    save: can('save'), activate: can('activate'), deactivate: can('deactivate'), tick: can('tick'),
    loadCurrent: choice === 'save', keepMine: choice === 'save', reload: choice !== null && choice !== 'save',
    addKeyword: rows !== null && rows < 10, removeKeyword: rows !== null && rows > 0});
}

function emptyKeyword() {
  return {key: '', query: '', subject_ids: []};
}

/** One command: the body of the contract for each kind. */
function commandBody(state, kind, requestId) {
  if (kind === 'save') return {request_id: requestId, expected_head: state.base_version, payload: formDocument(state)};
  if (kind === 'tick') return {request_id: requestId, payload: {}};
  return {request_id: requestId, expected_head: state.stored.version, payload: {mode: kind === 'activate' ? 'live' : 'offline', confirmed: true}};
}

function startRead(next, effects, purpose) {
  next.next_seq += 1;
  if (purpose !== null) next.waiting = {purpose, seq: next.next_seq};
  effects.push({kind: 'read', seq: next.next_seq});
}

/** Send one command. A command opens the fact `edited_since_send` and never ends it (R7). */
function send(next, effects, kind, requestId, body) {
  next.in_flight = {kind, request_id: requestId, body};
  next.edited_since_send ??= false;
  next.result = null;
  next.notice = null;
  effects.push({kind: 'command', command: kind, requestId, body: copy(body)});
}

/** Apply a DR1 read by R1: an older read changes nothing; a clean form takes the read; a dirty form keeps its edits and base.
 * A read is older when it started before the last applied read, or when its version is below the stored version or the receipt
 * version: two reads can be served in the other order, and the owner version only grows. After an edit since the send of a command,
 * the form is clean only when the edits equal the document of this read (R7, S16-R2-C3). */
function apply(next, seq, read, keepEdits = false) {
  if (seq < next.last_read_seq || read.version < next.stored.version || read.version < (next.receipt?.version ?? 0)) return false;
  const stored = storedOf(read);
  const equal = canonical(next.edited) === canonical(stored.document);
  const unchanged = next.edited_since_send !== true && canonical(next.edited) === canonical(next.stored.document);
  const clean = !keepEdits && (equal || unchanged);
  if (next.in_flight === null && next.uncertain === null && (next.receipt === null || seq >= next.receipt.seq)) {
    next.edited_since_send = null;
    next.receipt = null;
  }
  next.stored = stored;
  next.allowed = [...(read.allowed_actions ?? [])];
  next.last_read_seq = seq;
  if (clean) {
    next.edited = copy(stored.document);
    next.texts = {};
    next.fields_touched = [];
    next.base_version = stored.version;
  }
  if (next.notice === 'discovery.form.liveBlocksSave' && next.allowed.includes(ACTION.save)) next.notice = null;
  return true;
}

/** Decision S16-gatefix 3 (E90): after keep mine sent nothing, the conflict stays until an applied read allows the save. That read ends
 * the conflict and moves the base to its version, because the user chose to keep the edits over the newer head. */
function release(next) {
  if (next.conflict?.keep === true && next.allowed.includes(ACTION.save) && next.in_flight === null && next.uncertain === null) {
    next.base_version = next.stored.version;
    next.conflict = null;
  }
}

/** One command event. `resend` is the explicit resend of the command whose result is not known: it sends that exact command, whatever
 * the form document is (S16-R2-C2); a `save` event while a result is not known resends only when the form holds the same document. */
function command(next, effects, kind, requestId, resend = false) {
  if (next.waiting !== null && next.waiting.purpose !== 'check') return;
  if (kind === 'save' && !next.allowed.includes(ACTION.save)) {
    // R9: no save while the schedule is live, also not the resend of an unknown save.
    next.notice = 'discovery.form.liveBlocksSave';
    return;
  }
  if (next.uncertain !== null) {
    // R3: only the exact resend; for a save event, the same document is the same command.
    const same = next.uncertain.kind === kind && (resend || kind !== 'save' || canonical(formDocument(next)) === canonical(next.uncertain.body.payload));
    if (same && next.in_flight === null) {
      const {request_id: id, body} = next.uncertain;
      next.uncertain = null;
      next.check = 'idle';
      if (next.waiting?.purpose === 'check') next.waiting = null;
      send(next, effects, kind, id, body);
    }
    return;
  }
  if (next.in_flight !== null) return;
  if (!next.allowed.includes(ACTION[kind])) {
    if (kind === 'save') next.notice = 'discovery.form.liveBlocksSave';
    return;
  }
  if (kind === 'save') {
    if (formDocument(next) === null) {
      next.notice = 'discovery.form.fieldErrors';
      return;
    }
    // A save after a check with the document of the earlier unknown save sends that same request again (R3).
    const recent = next.recent;
    if (recent !== null && recent.kind === 'save' && canonical(formDocument(next)) === canonical(recent.body.payload)) {
      next.recent = null;
      send(next, effects, kind, recent.request_id, recent.body);
      return;
    }
  }
  next.recent = null;
  // A save conflict protects the edits until load current, keep mine or a new save; another command keeps it.
  if (kind === 'save' || next.conflict?.kind !== 'save') next.conflict = null;
  send(next, effects, kind, requestId, commandBody(next, kind, requestId));
}

function edit(next, event) {
  if (event.field === 'keywords') {
    const keywords = Array.isArray(next.edited.keywords) ? next.edited.keywords : [];
    const row = keywords[event.index];
    if (row === undefined || !['key', 'query', 'subject_ids'].includes(event.part)) return;
    const value = event.part === 'subject_ids' ? String(event.value).split('\n').filter(line => line !== '') : String(event.value);
    next.edited.keywords = keywords.map((item, index) => (index === event.index ? {...item, [event.part]: value} : item));
  } else if (event.field in INTEGER_FIELDS) {
    const [min, max] = INTEGER_FIELDS[event.field];
    const parsed = parseInteger(event.value, min, max);
    next.texts = {...next.texts, [event.field]: String(event.value)};
    next.edited[event.field] = parsed.error === undefined ? parsed.value : String(event.value);
  } else if (event.field === 'timezone' || event.field === 'daily_at') {
    next.edited[event.field] = String(event.value);
  } else {
    return;
  }
  if (!next.fields_touched.includes(event.field)) next.fields_touched = [...next.fields_touched, event.field];
  markEdited(next);
}

/** An edit while a command is open stays until a read shows the same document (R7). */
function markEdited(next) {
  if (next.edited_since_send !== null) next.edited_since_send = true;
}

function resolveRead(next, effects, event, ok) {
  const waiting = next.waiting;
  if (waiting === null || waiting.seq !== event.seq) return false;
  next.waiting = null;
  if (waiting.purpose === 'check') {
    if (ok) {
      next.recent = next.uncertain;
      next.uncertain = null;
      next.check = 'idle';
    } else {
      next.check = 'failed';
    }
    return false;
  }
  if (!ok) {
    if (next.conflict !== null) next.conflict = {...next.conflict, read: 'failed'};
    return false;
  }
  const read = event.read;
  // S16-R1-C1: a recovery resolves against the newest applied read. When `apply` rejects an older read, `next.stored` and
  // `next.allowed` still hold the newer read, so no value of the rejected read reaches the form or a command.
  // S16-R3-C1: when the newest applied read is still below the version of a receipt, the recovery has no current read: it counts as a
  // failed read, so the conflict and its actions stay (R5) and the base never goes below the receipt version (R6, R7).
  const floor = next.receipt?.version ?? 0;
  if (waiting.purpose === 'loadCurrent' || waiting.purpose === 'keepMine') {
    apply(next, event.seq, read, waiting.purpose === 'keepMine');
    if (next.stored.version < floor) {
      next.conflict = {...next.conflict, read: 'failed'};
      return true;
    }
  }
  // S16-R4-C4: load current chosen while a command was in flight does not resolve the conflict when that result became unknown (R3):
  // the read applies by R1, the edits and the conflict stay, and the actions show again after the check.
  if (waiting.purpose === 'loadCurrent' && next.uncertain !== null) {
    next.conflict = {kind: next.conflict.kind, current_version: next.conflict.current_version, read: 'idle'};
    return true;
  }
  if (waiting.purpose === 'loadCurrent') {
    next.edited = copy(next.stored.document);
    next.texts = {};
    next.fields_touched = [];
    next.base_version = next.stored.version;
    next.conflict = null;
    return true;
  }
  if (waiting.purpose === 'keepMine') {
    // Keep mine sends the edits that the conflict kept, also when they equal the document that the form had loaded. When it cannot
    // send, the choice stays a state fact: the conflict and its actions stay until a read allows the save (`release`).
    const blocked = !next.allowed.includes(ACTION.save) || next.in_flight !== null || next.uncertain !== null;
    if (blocked || formDocument(next) === null) {
      next.conflict = {kind: 'save', current_version: next.stored.version, read: 'idle', keep: true};
      next.notice = blocked ? 'discovery.form.liveBlocksSave' : 'discovery.form.fieldErrors';
      return true;
    }
    next.conflict = null;
    next.base_version = next.stored.version;
    send(next, effects, 'save', waiting.requestId, commandBody(next, 'save', waiting.requestId));
    return true;
  }
  // reload of a conflict of another command
  apply(next, event.seq, read);
  next.conflict = null;
  return true;
}

/** The reducer: `{state, effects}` for one event. */
export function reduceForm(state, event) {
  const next = copy(state);
  const effects = [];
  switch (event.type) {
    case 'readStarted':
      startRead(next, effects, null);
      break;
    case 'loaded':
      if (!resolveRead(next, effects, event, true) && apply(next, event.seq, event.read)) release(next);
      break;
    case 'readFailed':
      resolveRead(next, effects, event, false);
      break;
    case 'edit':
      edit(next, event);
      break;
    case 'addKeyword':
      if (offers(state).addKeyword) {
        next.edited.keywords = [...next.edited.keywords, emptyKeyword()];
        if (!next.fields_touched.includes('keywords')) next.fields_touched = [...next.fields_touched, 'keywords'];
        markEdited(next);
      }
      break;
    case 'removeKeyword':
      if (Array.isArray(next.edited.keywords) && event.index >= 0 && event.index < next.edited.keywords.length) {
        next.edited.keywords = next.edited.keywords.filter((_, index) => index !== event.index);
        if (!next.fields_touched.includes('keywords')) next.fields_touched = [...next.fields_touched, 'keywords'];
        markEdited(next);
      }
      break;
    case 'save':
    case 'activate':
    case 'deactivate':
    case 'tick':
      command(next, effects, event.type, event.requestId);
      break;
    case 'resend':
      if (next.uncertain !== null && next.in_flight === null) command(next, effects, next.uncertain.kind, next.uncertain.request_id, true);
      break;
    case 'accepted':
    case 'duplicate':
      if (next.in_flight !== null) {
        next.result = {status: event.receipt.status, kind: next.in_flight.kind, receipt: copy(event.receipt)};
        next.in_flight = null;
        const version = typeof event.receipt.version === 'number' ? event.receipt.version : null;
        if (version !== null) next.base_version = version;
        // P31: one DR1 read after each receipt.
        startRead(next, effects, null);
        next.receipt = {seq: next.next_seq, version: Math.max(version ?? 0, next.receipt?.version ?? 0)};
      }
      break;
    case 'conflict':
      if (next.in_flight !== null) {
        next.conflict = {kind: next.in_flight.kind, current_version: event.currentVersion ?? null, read: 'idle'};
        next.in_flight = null;
        if (next.receipt === null) next.edited_since_send = null;
      }
      break;
    case 'refused':
      if (next.in_flight !== null) {
        next.result = {status: 'refused', kind: next.in_flight.kind, reason: event.reason ?? null};
        next.in_flight = null;
        if (next.receipt === null) next.edited_since_send = null;
      }
      break;
    case 'uncertain':
      if (next.in_flight !== null) {
        next.uncertain = next.in_flight;
        next.in_flight = null;
        next.check = 'idle';
      }
      break;
    case 'checkSaved':
      if (offers(state).checkSaved) {
        next.check = 'pending';
        startRead(next, effects, 'check');
      }
      break;
    case 'loadCurrent':
      if (offers(state).loadCurrent) {
        next.conflict = {...next.conflict, read: 'pending'};
        startRead(next, effects, 'loadCurrent');
      }
      break;
    case 'keepMine':
      if (offers(state).keepMine) {
        next.conflict = {...next.conflict, read: 'pending'};
        startRead(next, effects, 'keepMine');
        next.waiting.requestId = event.requestId;
      }
      break;
    case 'reload':
      if (offers(state).reload) {
        next.conflict = {...next.conflict, read: 'pending'};
        startRead(next, effects, 'reload');
      }
      break;
    case 'localeChanged':
      next.locale = event.locale;
      break;
    case 'withheld':
    case 'navigated':
    default:
      return {state, effects};
  }
  return {state: deepFreeze(next), effects};
}
