/** Composer and draft reducer of the S15 conversation screen (contract AC14). Pure: no DOM, no timer, no transport, no random value.
 *
 * `reduceComposer(state, event)` returns `{state, effects}`. The state is frozen; the screen keeps it and performs each effect in order:
 *   - `{kind: 'send', requestId, body: {input, expectedHead, draftVersion}}`: send CC2. One `requestId` always has the same body, so
 *     the screen binds each `requestId` to one prepared transport command and sends that command again for an exact resend.
 *   - `{kind: 'saveDraft', text, expectedVersion, keepalive}`: send one CC5 (a fresh command each time).
 *   - `{kind: 'schedule', delayMs}`: (re)start the one draft timer; when it fires, dispatch `draftDue`.
 *   - `{kind: 'cancelSchedule'}`: stop the draft timer.
 *   - `{kind: 'readLog'}`: read CR2 again; dispatch `logLoaded` with its `head` and `draft`.
 *   - `{kind: 'consumeKey'}`: the key press is a send attempt; prevent the default action (no newline).
 *
 * Events (`type` and fields): `input {text}`, `compositionstart`, `compositionend`, `keydown {key, shiftKey, isComposing, keyCode,
 * requestId}`, `send {requestId}`, `sendAccepted {draftVersion}`, `sendConflict`, `sendFailed {outcome: 'uncertain' | 'refused'}`,
 * `draftDue`, `draftSaved {version}`, `draftConflict`, `draftFailed`, `conflictKeepMine`, `conflictLoadSaved`, `threadLeave`,
 * `pageLeave` and `logLoaded {head, draft}` (the result of a `readLog` effect or of any CR2 read). The caller gives each request ID:
 * the reducer never makes one.
 *
 * Rules: a send locks the box until its receipt or error; the text must not be blank and must be at most 4,000 UTF-8 bytes. A save
 * runs 1,000 ms after the last input, at most one save is in flight, the newest text wins, and no save runs when the text equals the
 * last saved or loaded text. A send cancels the scheduled save and waits for a save in flight, then uses its new draft version.
 * A leave during a save or a send keeps its intent (`leaving`): when the save or the send ends, one save of the newest text goes at
 * once, with `keepalive` after a page leave. A draft conflict drops the intent.
 */

import {ERROR} from './registry.mjs';

/** The blank code points (contract definition "Blank text"), as sorted inclusive `[start, end]` ranges. The server holds the same list. */
export const BLANK_CODE_POINTS = Object.freeze([
  [0x0009, 0x000D], [0x001C, 0x001F], [0x0020, 0x0020], [0x0085, 0x0085], [0x00A0, 0x00A0], [0x1680, 0x1680], [0x2000, 0x200B],
  [0x2028, 0x2028], [0x2029, 0x2029], [0x202F, 0x202F], [0x205F, 0x205F], [0x3000, 0x3000], [0xFEFF, 0xFEFF],
].map(range => Object.freeze(range)));

/** Every blank code point as a number, in ascending order. */
export function blankCodePoints() {
  return BLANK_CODE_POINTS.flatMap(([start, end]) => Array.from({length: end - start + 1}, (_, index) => start + index));
}

const BLANK = new Set(blankCodePoints());
/** The largest input and draft text in UTF-8 bytes (the server bound). */
export const MAX_TEXT_BYTES = 4000;
/** The delay of an automatic draft save after the last input. */
export const DRAFT_DELAY_MS = 1000;

/** True when every code point of `text` is blank; the empty text is blank, and a value that is not a string is blank. */
export function isBlank(text) {
  if (typeof text !== 'string') return true;
  for (const character of text) if (!BLANK.has(character.codePointAt(0))) return false;
  return true;
}

/** The UTF-8 byte length of `text`. */
export function utf8Bytes(text) {
  return new TextEncoder().encode(String(text)).byteLength;
}

const tooLong = text => utf8Bytes(text) > MAX_TEXT_BYTES;
const version = value => Number.isSafeInteger(value) && value >= 0 ? value : null;
const plain = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const freeze = state => Object.freeze(state);
const SCHEDULE = Object.freeze({kind: 'schedule', delayMs: DRAFT_DELAY_MS});
const CANCEL = Object.freeze({kind: 'cancelSchedule'});
const READ = Object.freeze({kind: 'readLog'});
const CONSUME = Object.freeze({kind: 'consumeKey'});

/** The server draft text of a CR2 draft: the text of a `saved` draft, else the empty text. */
function draftText(draft) {
  return plain(draft) && draft.state === 'saved' && typeof draft.text === 'string' ? draft.text : '';
}

/** The first composer state of a thread from its CR2 `draft` (or null) and `head`. Only a saved draft gives text; an expired draft
 * gives the empty text and the `expired` message. */
export function initialComposer(draft = null, head = null) {
  const text = draftText(draft);
  return freeze({text, saved: text, version: plain(draft) ? version(draft.version) : null, head: version(head), composing: false,
    locked: false, message: plain(draft) && draft.state === 'expired' ? 'expired' : tooLong(text) ? 'tooLong' : null, conflicted: false,
    resolving: null, saving: null, due: false, leaving: null, waiting: null, sending: null, retry: null});
}

const result = (state, effects = []) => ({state: freeze(state), effects: Object.freeze(effects)});
const canSave = state => !state.conflicted && !state.saving && !state.locked && state.resolving === null && !tooLong(state.text)
  && state.text !== state.saved;
/** Start one save of the current text. */
function save(state, keepalive = false) {
  return {state: {...state, saving: Object.freeze({text: state.text}), due: false, leaving: null},
    effect: Object.freeze({kind: 'saveDraft', text: state.text, expectedVersion: state.version, keepalive})};
}
/** Start the send `command` now. */
function sendNow(state, command) {
  return result({...state, sending: command, waiting: null, retry: null}, [CANCEL, Object.freeze({kind: 'send', ...command})]);
}
const command = (requestId, input, state) => Object.freeze({requestId,
  body: Object.freeze({input, expectedHead: state.head, draftVersion: state.version})});

/** One send attempt of the current text (the Enter key or the send button). */
function trySend(state, requestId, extra = []) {
  if (state.locked || isBlank(state.text)) return result(state, extra);
  if (tooLong(state.text)) return result({...state, message: 'tooLong'}, extra);
  const locked = {...state, locked: true, due: false, message: state.message === ERROR.CONFLICT ? ERROR.CONFLICT : null};
  // An exact resend after an unknown outcome keeps the request ID and the body; a changed text is a new request. It also waits for
  // a save in flight.
  if (state.retry && state.retry.body.input === state.text) {
    if (state.saving) return result({...locked, waiting: Object.freeze({command: state.retry})}, [...extra, CANCEL]);
    const sent = sendNow(locked, state.retry);
    return {state: sent.state, effects: Object.freeze([...extra, ...sent.effects])};
  }
  if (typeof requestId !== 'string' || !requestId) return result(state, extra);
  if (state.saving) return result({...locked, waiting: Object.freeze({requestId, input: state.text})}, [...extra, CANCEL]);
  const sent = sendNow(locked, command(requestId, state.text, state));
  return {state: sent.state, effects: Object.freeze([...extra, ...sent.effects])};
}
/** Send the waiting command, if any, after the save in flight ended: an exact resend as it was, else with the known draft version. */
function release(state, effects = []) {
  if (!state.waiting) return result(state, effects);
  const sent = sendNow(state, state.waiting.command ?? command(state.waiting.requestId, state.waiting.input, state));
  return {state: sent.state, effects: Object.freeze([...effects, ...sent.effects])};
}
/** The save that a leave asked for during a save or a send, now that it can go; else `fallback`. */
function leaveSave(state, effects, fallback) {
  if (!state.leaving || !canSave(state)) return fallback;
  const started = save(state, state.leaving === 'page');
  return result(started.state, [...effects, started.effect]);
}
/** After a send ends without clearing the text: unlock, then save at once after a leave, else schedule a save of an unsaved text. */
const unlocked = (state, effects = []) => {
  const next = {...state, locked: false, sending: null};
  return leaveSave(next, effects, result(next, canSave(next) ? [...effects, SCHEDULE] : effects));
};

/** Apply one event. Unknown events and events that do not apply change nothing. */
export function reduceComposer(state, event) {
  const type = plain(event) ? event.type : undefined;
  switch (type) {
    case 'input': {
      // A locked box refuses input: the screen writes the kept text back.
      if (state.locked || typeof event.text !== 'string') return result(state);
      const text = event.text;
      const message = tooLong(text) ? 'tooLong' : state.conflicted ? ERROR.CONFLICT : null;
      const next = {...state, text, message};
      if (state.conflicted || state.resolving !== null) return result(next);
      if (tooLong(text) || text === state.saved) return result({...next, due: false}, [CANCEL]);
      return result(next, [SCHEDULE]);
    }
    case 'compositionstart': return result({...state, composing: true});
    case 'compositionend': return result({...state, composing: false});
    case 'keydown': {
      if (event.key !== 'Enter' || event.shiftKey === true) return result(state);
      // Enter during an IME composition confirms the composition; it never sends.
      if (event.isComposing === true || event.keyCode === 229 || state.composing) return result(state);
      return trySend(state, event.requestId, [CONSUME]);
    }
    case 'send': return trySend(state, event.requestId);
    case 'sendAccepted': {
      if (!state.locked) return result(state);
      const draftVersion = version(event.draftVersion);
      const next = {...state, locked: false, sending: null, retry: null, text: '', leaving: null, message: state.conflicted ? ERROR.CONFLICT : null};
      if (draftVersion === null) return result(next, [CANCEL]);
      // The server empties the draft in the same transaction when the send carried the current draft version. An exact resend can
      // carry an older version (a save ended after its first try): then the server kept the saved text, and one save empties it
      // at the known version, so a draft that another tab changed gives a conflict and is not overwritten.
      if (state.sending?.body.draftVersion === state.version) return result({...next, version: draftVersion, saved: ''}, [CANCEL]);
      if (!canSave(next)) return result(next, [CANCEL]);
      const started = save(next, state.leaving === 'page');
      return result(started.state, [CANCEL, started.effect]);
    }
    case 'sendConflict':
      if (!state.locked) return result(state);
      return unlocked({...state, retry: null}, [READ]);
    case 'sendFailed':
      if (!state.locked) return result(state);
      return unlocked({...state, retry: event.outcome === 'uncertain' ? state.sending : null});
    case 'draftDue': {
      if (state.conflicted || state.locked || tooLong(state.text) || state.resolving !== null) return result(state);
      if (state.saving) return result({...state, due: true});
      if (state.text === state.saved) return result(state);
      const started = save(state);
      return result(started.state, [started.effect]);
    }
    case 'draftSaved': {
      if (!state.saving) return result(state);
      const saved = {...state, saved: state.saving.text, saving: null, version: version(event.version) ?? state.version};
      if (saved.waiting) return release(saved);
      if ((saved.due || saved.leaving) && canSave(saved)) {
        const started = save(saved, saved.leaving === 'page');
        return result(started.state, [started.effect]);
      }
      return result({...saved, due: false, leaving: null});
    }
    case 'draftConflict': {
      // Automatic saves stop until the person chooses an action; a waiting send goes with the known draft version.
      const stopped = {...state, saving: null, due: false, leaving: null, conflicted: true, message: ERROR.CONFLICT};
      return release(stopped, [CANCEL]);
    }
    case 'draftFailed': {
      if (!state.saving) return result(state);
      // No automatic retry of the failed text; a leave during the save still saves a newer text.
      const failed = {...state, saving: null, due: false};
      if (failed.waiting) return release(failed);
      if (failed.text === state.saving.text) return result({...failed, leaving: null});
      return leaveSave(failed, [], result({...failed, leaving: null}));
    }
    case 'conflictKeepMine':
    case 'conflictLoadSaved':
      if (!state.conflicted || state.resolving !== null) return result(state);
      return result({...state, resolving: type === 'conflictKeepMine' ? 'keepMine' : 'loadSaved'}, [READ]);
    case 'logLoaded': {
      const head = version(event.head) ?? state.head;
      const next = {...state, head};
      if (next.resolving === null) return result(next);
      const draft = plain(event.draft) ? event.draft : null;
      const server = {...next, saved: draftText(draft), version: draft ? version(draft.version) : null, conflicted: false, resolving: null};
      if (next.resolving === 'loadSaved') {
        const text = server.saved;
        return result({...server, text, message: tooLong(text) ? 'tooLong' : null}, [CANCEL]);
      }
      const kept = {...server, message: tooLong(server.text) ? 'tooLong' : null};
      if (!canSave(kept)) return result(kept);
      const started = save(kept);
      return result(started.state, [started.effect]);
    }
    case 'threadLeave':
    case 'pageLeave': {
      if (canSave(state)) {
        const started = save(state, type === 'pageLeave');
        return result(started.state, [CANCEL, started.effect]);
      }
      // A save or a send in flight: keep the intent; the end of that request saves the newest text.
      const holds = (state.saving || state.locked) && !state.conflicted && state.resolving === null && !tooLong(state.text);
      if (!holds) return result(state, [CANCEL]);
      return result({...state, leaving: type === 'pageLeave' || state.leaving === 'page' ? 'page' : 'thread', due: false}, [CANCEL]);
    }
    default: return result(state);
  }
}
