/** Bounded check of the settings form reducer (contract AC11): every order of the events of a budget, against a model owner.
 *
 * `checkForm(module, budget)` explores each reached state one time and returns `{states, violations, paths, seen}`: `violations` maps
 * the text of a broken rule to its number of states, `paths` maps it to a shortest list of events, and `seen` lists each event name
 * that occurred in at least one sequence. The model has tab A (the reducer and its requests), tab B (a second writer: one save of an
 * equal or a different document, one activation and one deactivation) and a stub owner with the version, the mode and the saved request
 * IDs, with the D1 command rules of AC4. A request can be applied or not, and its response can arrive or be lost. A DR1 read is served
 * (its snapshot is taken) and later delivered or failed, in any order with other reads.
 *
 * The model records the keep-mine choice of the user as a fact (`keep`, decision S16-gatefix 3, row E90): it starts when tab A chooses
 * keep mine on a save conflict and ends at "load current", at a new conflict or at the next command. While it holds, the form keeps the
 * save conflict until the newest applied DR1 read allows the save (R5); the base then moves to the version of that read, and the first
 * save after it carries that version as `expected_head`.
 *
 * An older DR1 read (its sequence number is below the last applied read, or its version is below the stored version) is rejected by
 * R1 and R6 for every purpose, recovery reads included (S16-R1-C1): its document, version and `allowed_actions` must not change the
 * result. The checker sends the same event again with a different older read (another document, version and action list) and requires
 * the same state and the same effects. A recovery then uses the newest applied read: load current takes its document and version, and
 * keep mine saves at its version only when its actions hold `configure_schedule`.
 *
 * The model also records the fact "the user edited the form after the send" (`phase`, S16-R2-C3, S16-R3-C1) from the events, not from
 * the reducer, with the end points of the contract rule R7. It starts at the send of a command when no phase is open; another command
 * and an exact resend keep it. An edit, an added row or a removed row sets `edited`. An `accepted` or `duplicate` receipt records the
 * sequence number of its DR1 read and its version (`receipt`). The phase ends at a refusal or a conflict while no receipt read is open,
 * and at the first DR1 read that is applied, that started at or after the receipt read, and that arrives while no command is in flight
 * or unknown. R7: while it holds an edit, an applied read keeps the edits unless they equal the document of that read. R6: a read
 * whose version is below the receipt version is older than the receipt, and no applied read sets `base_version` below it. R3
 * (S16-R2-C2): a resend while a result is not known, with no command in flight, no pending recovery read other than a check and (for a
 * save) `configure_schedule`, sends exactly the retained command and keeps the edits.
 *
 * Offers (S16-R4-C4): the screen renders and enables each control from `offers(state)` of the form module. In every reached state the
 * checker compares these offers with the contract text (`offerRule`: R2, R3, R4, R5, R9 and the keyword list), and for every control
 * event that is not offered it requires that the event starts no read or command and changes no field of the form, except the exact
 * resend of R3. A recovery read (load current, keep mine, reload) that resolves while a command result is not known keeps the conflict
 * and the edits and starts no command (R3).
 *
 * A sequence holds at most `depth` events (default 8); the internal steps "the owner applies a command" and "the owner serves a read"
 * are not counted. With `firstOnly` the check stops at the first broken rule (the mutation tests use it). Run a larger budget by hand: `node tests/client/schedule-form-check.mjs [--depth N] [--form PATH]`.
 */
import {hash} from 'node:crypto';
import {pathToFileURL} from 'node:url';
import {deflateRawSync, inflateRawSync} from 'node:zlib';

/** The default budget: the largest number of each event in one sequence. */
export const BUDGET = Object.freeze({depth: 8, editEqual: 1, editDifferent: 1, save: 2, activate: 1, deactivate: 1, tick: 1, keepMine: 1,
  loadCurrent: 1, checkSaved: 1, resend: 1, reload: 1, lostResponse: 1, lostRequest: 1, bSave: 1, bActivate: 1, bDeactivate: 1, timerRead: 2,
  readFailed: 1, row: 1});
export const ALPHABET = Object.freeze(['editEqual', 'editDifferent', 'addKeyword', 'removeKeyword', 'save', 'activate', 'deactivate', 'tick', 'keepMine', 'loadCurrent',
  'checkSaved', 'resend', 'reload', 'accepted', 'duplicate', 'conflict', 'refused', 'uncertain', 'lostRequest', 'bSaveEqual',
  'bSaveDifferent', 'bActivate', 'bDeactivate', 'timerRead', 'loaded', 'readFailed', 'withheld', 'navigated', 'localeChanged']);

const clone = value => JSON.parse(JSON.stringify(value));
const DEFAULTS = {timezone: 'UTC', daily_at: '09:00', lookback_days: 7, daily_allowance: 50, keywords: []};
const D0 = {timezone: 'Asia/Seoul', daily_at: '09:00', lookback_days: 7, daily_allowance: 50,
  keywords: [{key: 'sunscreen', query: 'sunscreen review', subject_ids: ['product:sunscreen']}]};

/** The DR1 data of the owner state (only the keys that the reducer reads). */
function dr1(server) {
  const allowed = [];
  if (server.version === 0 || server.mode === 'offline') allowed.push('configure_schedule');
  if (server.version >= 1) allowed.push('change_activation', 'tick_schedule');
  return {version: server.version, mode: server.version === 0 ? null : server.mode, defaults: DEFAULTS,
    current: server.version === 0 ? null : {version: server.version, document: clone(server.doc)}, allowed_actions: allowed};
}

/** The owner order of AC4 for one command: the saved request, the head, then the command rules. */
function own(server, command, body, canonical) {
  const id = `${command === 'save' ? 'configure' : command === 'tick' ? 'tick' : 'activation'}:${body.request_id}`;
  if (command === 'tick') {
    if (server.version === 0) return {type: 'refused', reason: 'keyword_schedule_unconfigured'};
    return {type: 'accepted', receipt: {status: 'acknowledged', version: server.version, mode: server.mode}};
  }
  const digest = canonical(command === 'save' ? {command: 'configure', document: body.payload, expected_head: body.expected_head}
    : {command: 'activation', expected_head: body.expected_head, mode: body.payload.mode});
  const saved = server.saved[id];
  if (saved !== undefined) {
    return saved.digest === digest ? {type: 'duplicate', receipt: {status: 'duplicate', version: saved.version, mode: saved.mode}}
      : {type: 'refused', reason: 'schedule_request_conflict'};
  }
  if (command !== 'save' && server.version === 0) return {type: 'refused', reason: 'keyword_schedule_unconfigured'};
  if (body.expected_head !== server.version) return {type: 'conflict', currentVersion: server.version};
  if (command === 'save' && server.mode === 'live') return {type: 'refused', reason: 'schedule_live_activation_active'};
  const mode = command === 'save' ? 'offline' : body.payload.mode;
  if (command !== 'save' && mode === server.mode) return {type: 'refused', reason: 'schedule_activation_unchanged'};
  server.version += 1;
  server.mode = mode;
  if (command === 'save') server.doc = clone(body.payload);
  server.saved[id] = {digest, version: server.version, mode};
  return {type: 'accepted', receipt: {status: command === 'save' ? 'saved' : mode === 'live' ? 'activated' : 'deactivated', version: server.version,
    mode}};
}

/** The controls of the form and the status panel; each is an event of the same name. */
export const CONTROLS = Object.freeze(['checkSaved', 'resend', 'save', 'activate', 'deactivate', 'tick', 'loadCurrent', 'keepMine', 'reload',
  'addKeyword', 'removeKeyword']);
const COMMANDS = ['save', 'activate', 'deactivate', 'tick'];
const RECOVERY = ['loadCurrent', 'keepMine', 'reload'];
const ACTION = {save: 'configure_schedule', activate: 'change_activation', deactivate: 'change_activation', tick: 'tick_schedule'};

/** The offers of a form state against the contract text (AC11 R2-R5, R9, S16-G4, the keyword limit): the first broken rule, or null. */
export function offerRule(st, offer) {
  const on = names => names.filter(name => offer[name] === true);
  const open = st.in_flight !== null || st.waiting !== null;
  if (st.uncertain !== null) {
    if (on([...COMMANDS, ...RECOVERY]).length > 0) return 'R3: a control other than the check and the resend is offered while a result is not known';
    if (offer.resend !== true || st.check !== 'pending' && offer.checkSaved !== true) {
      return 'R3: the check or the resend is not offered while a result is not known';
    }
  }
  if (offer.checkSaved === true && (st.uncertain === null || st.check === 'pending') || offer.resend === true && st.uncertain === null) {
    return 'R3: the check or the resend is offered with no unknown result, or the check while its read is open';
  }
  if (open && on(COMMANDS).length > 0) return 'R2: a command is offered while a command or a read of the form is open';
  const kind = st.conflict?.kind ?? null;
  if ((offer.loadCurrent === true || offer.keepMine === true) && kind !== 'save' || offer.reload === true && (kind === null || kind === 'save')) {
    return 'R4: a recovery is offered that does not match the conflict';
  }
  const choosing = kind !== null && st.uncertain === null && st.conflict.read !== 'pending';
  const wanted = kind === 'save' ? ['loadCurrent', 'keepMine'] : kind === null ? [] : ['reload'];
  if (!choosing && on(RECOVERY).length > 0 || choosing && on(wanted).length !== wanted.length) {
    return 'R4, R5: the recovery of a conflict is not offered, or is offered while its read is open';
  }
  if (on(COMMANDS).some(name => !st.allowed.includes(ACTION[name]))) return 'R9: a command is offered without its allowed action';
  if (st.uncertain === null && !open && COMMANDS.some(name => offer[name] !== true && st.allowed.includes(ACTION[name]))) {
    return 'R2, R9: a command with its allowed action is not offered while no command or form read is open';
  }
  const rows = Array.isArray(st.edited?.keywords) ? st.edited.keywords.length : null;
  if (offer.addKeyword !== (rows !== null && rows < 10) || offer.removeKeyword !== (rows !== null && rows > 0)) {
    return 'AC11: a row control does not match the keyword list';
  }
  return null;
}

const PROBES = [() => ({type: 'withheld'}), () => ({type: 'navigated'}), w => ({type: 'localeChanged', locale: w.st.locale === 'en' ? 'ko' : 'en'})];

export function checkForm(form, changes = {}) {
  const budget = {...BUDGET, ...changes};
  const {initialForm, reduceForm, formDocument, canonical, offers} = form;
  const seen = new Set();
  const start = () => {
    const server = {version: 1, mode: 'offline', doc: clone(D0), saved: {}};
    return {st: clone(initialForm(dr1(server), 0)), server, net: [], ids: 0, used: {}, left: {...budget}, broken: null, keep: null,
      phase: null};
  };

  /** Dispatch one event to tab A, perform its effects and check the rules of the transition. */
  function dispatch(w, event) {
    const before = w.st;
    const keep = w.keep;
    const phase = w.phase;
    // S16-R4-C4: a recovery is a choice only while no command result is unknown.
    const choosing = before.conflict?.kind === 'save' && before.conflict.read !== 'pending' && before.uncertain === null;
    const offer = offers(before);
    const {state, effects} = reduceForm(before, clone(event));
    const after = clone(state);
    w.st = after;
    const fail = text => { w.broken ??= text; };
    const same = (a, b) => canonical(a) === canonical(b);
    const pick = (value, keys) => Object.fromEntries(keys.map(key => [key, value[key]]));
    const FORM = ['stored', 'base_version', 'edited', 'texts', 'allowed', 'in_flight', 'uncertain', 'conflict', 'check', 'last_read_seq'];
    if ('dirty' in after) fail('the form keeps a dirty flag');
    if (CONTROLS.includes(event.type) && offer[event.type] !== true) {
      const sent = effects.filter(e => e.kind === 'command');
      const exact = before.uncertain !== null && effects.length === 1 && sent.length === 1 && sent[0].requestId === before.uncertain.request_id
        && same(sent[0].body, before.uncertain.body);
      if (!exact && (effects.length > 0 || !same({...before, notice: null}, {...after, notice: null}))) {
        fail('R2, R3: a control that is not offered started a read or a command, or changed the form');
      }
    }
    if (event.type === 'localeChanged' && !same(pick(before, FORM), pick(after, FORM))) fail('R8: a locale change changed a form field');
    if ((event.type === 'withheld' || event.type === 'navigated' || event.type === 'readFailed' && before.waiting?.seq !== event.seq)
      && !same(before, after)) fail(`R8: ${event.type} changed the form`);
    const floor = phase?.receipt?.version ?? null;
    const older = event.type === 'loaded' && (event.seq < before.last_read_seq || event.read.version < before.stored.version
      || floor !== null && event.read.version < floor);
    // The newest applied read after this event: the event read when it is applied, else the read that the form already holds.
    const newest = event.type !== 'loaded' ? null : older ? {version: before.stored.version, allowed: before.allowed}
      : {version: event.read.version, allowed: event.read.allowed_actions};
    if (older) {
      if (!same(pick(before, ['stored', 'allowed', 'last_read_seq']), pick(after, ['stored', 'allowed', 'last_read_seq']))) {
        fail('R6: an older DR1 result replaced a newer one');
      }
      const version = event.read.version - 1;
      const document = {...(event.read.current?.document ?? DEFAULTS), daily_allowance: 77_777};
      const flipped = event.read.allowed_actions.includes('configure_schedule')
        ? event.read.allowed_actions.filter(name => name !== 'configure_schedule') : [...event.read.allowed_actions, 'configure_schedule'];
      const twin = reduceForm(before, clone({...event, read: {...event.read, version, defaults: document,
        current: event.read.current === null ? null : {version, document}, allowed_actions: flipped}}));
      if (!same(twin.state, state) || !same(twin.effects, effects)) fail('R1: a value of a rejected older DR1 read reached the form');
    }
    // A recovery whose newest applied read is below the receipt version has no current read: it counts as a failed read (S16-R3-C1).
    const recovering = event.type === 'loaded' && before.waiting?.seq === event.seq ? before.waiting.purpose : null;
    const stale = (recovering === 'loadCurrent' || recovering === 'keepMine') && floor !== null && newest.version < floor;
    if (stale && (after.conflict?.kind !== 'save' || after.conflict.read !== 'failed' || !same(before.edited, after.edited)
      || effects.some(e => e.kind === 'command'))) {
      fail('R5, R6: a recovery below the receipt version did not count as a failed read');
    }
    const unknown = recovering !== null && recovering !== 'check' && before.uncertain !== null;
    if (unknown && (after.conflict?.kind !== before.conflict?.kind || after.conflict.read === 'pending' || effects.some(e => e.kind === 'command'))) {
      fail('R3: a recovery read resolved the conflict while a result was not known');
    }
    if (event.type === 'loaded') {
      // S16-R4-C4: a recovery read that resolves while a command result is not known is no recovery: R1 applies to it as to any read.
      const resolving = stale || unknown ? null : recovering;
      const document = event.read.current?.document ?? DEFAULTS;
      if (!older && phase?.edited && resolving !== 'loadCurrent' && !same(before.edited, document) && !same(before.edited, after.edited)) {
        fail('R7: a DR1 read replaced an edit made after the send');
      }
      if (floor !== null && after.base_version < floor) fail('R6, R7: a DR1 read set the base below the receipt version');
      const afterReceipt = phase?.receipt == null || event.seq >= phase.receipt.seq;
      if (!older && afterReceipt && after.in_flight === null && after.uncertain === null) w.phase = null;
      if (resolving === 'loadCurrent' && !(same(after.edited, after.stored.document) && after.base_version === after.stored.version)) {
        fail('R4: load current did not take the newest applied read');
      }
      if (after.stored.version < before.stored.version) fail('R6: the stored version went back');
      const dirtyBefore = !same(before.edited, before.stored.document) && !same(before.edited, event.read.current?.document ?? DEFAULTS);
      if (dirtyBefore && resolving !== 'loadCurrent' && !same(before.edited, after.edited)) fail('R1: a DR1 read replaced the edits of a dirty form');
      const releases = keep !== null && keep.head === null && after.conflict === null && !effects.some(e => e.kind === 'command')
        && after.allowed.includes('configure_schedule');
      if (releases) {
        if (after.base_version !== after.stored.version) fail('R5: the read that released keep mine did not move the base to its version');
        w.keep = {head: after.stored.version};
      }
      if (dirtyBefore && resolving === null && after.base_version !== before.base_version && !releases) {
        fail('R1: a DR1 read moved the base of a dirty form');
      }
    }
    if (keep !== null && keep.head === null && after.conflict?.kind !== 'save' && w.keep === keep
      && !(event.type === 'conflict' && before.in_flight !== null) && !effects.some(e => e.kind === 'command')) {
      fail('R5: the form dropped the conflict after keep mine before a read allowed the save');
    }
    if (event.type === 'conflict' && before.in_flight !== null) {
      if (!same(before.edited, after.edited)) fail('R4: a conflict changed the edits');
      if (after.conflict?.kind !== before.in_flight.kind) fail('R4: the conflict does not name its command');
    }
    if ((event.type === 'accepted' || event.type === 'duplicate') && before.in_flight !== null) {
      if (after.in_flight !== null || after.base_version !== event.receipt.version) fail('R7: a receipt did not end the command at its version');
      if (!same(before.edited, after.edited)) fail('R7: a receipt changed the edits');
    }
    if (event.type === 'uncertain' && before.in_flight !== null && !same(after.uncertain, before.in_flight)) {
      fail('R3: an unknown result did not keep its command');
    }
    if (event.type === 'resend' && before.uncertain !== null && before.in_flight === null
      && (before.waiting === null || before.waiting.purpose === 'check')
      && (before.uncertain.kind !== 'save' || before.allowed.includes('configure_schedule'))) {
      const sent = effects.filter(e => e.kind === 'command');
      if (sent.length !== 1 || sent[0].requestId !== before.uncertain.request_id || !same(sent[0].body, before.uncertain.body)) {
        fail('R3: the resend did not send the retained command');
      }
      if (!same(before.edited, after.edited)) fail('R3: the resend changed the edits');
    }
    const changed = event.type === 'edit' || (event.type === 'addKeyword' || event.type === 'removeKeyword') && !same(before.edited, after.edited);
    if (changed && w.phase !== null) w.phase = {...w.phase, edited: true};
    if ((event.type === 'refused' || event.type === 'conflict') && before.in_flight !== null && w.phase?.receipt == null) w.phase = null;
    if ((event.type === 'accepted' || event.type === 'duplicate') && before.in_flight !== null && w.phase !== null) {
      const version = event.receipt.version;
      const floor = Math.max(typeof version === 'number' ? version : 0, w.phase.receipt?.version ?? 0);
      w.phase = {...w.phase, receipt: {seq: effects.find(e => e.kind === 'read').seq, version: floor}};
    }
    for (const effect of effects) {
      if (effect.kind === 'read') {
        w.net.push({t: 'read', seq: effect.seq, snap: null});
        continue;
      }
      const {command, requestId, body} = effect;
      if (w.net.some(item => item.t === 'cmd')) fail('R2: two commands are in flight');
      if (before.in_flight !== null) fail('R2: a command started while another was in flight');
      if (before.uncertain !== null && !(requestId === before.uncertain.request_id && same(body, before.uncertain.body))) {
        fail('R3: a command other than the exact resend started while a result was not known');
      }
      if (requestId in w.used && !same(w.used[requestId], body)) fail('R3: one request ID has two bodies');
      const given = event.type === 'loaded' ? before.waiting?.requestId : event.requestId;
      if (!(requestId in w.used) && requestId !== given) fail('a new command did not use the request ID of its event');
      if (body.request_id !== requestId) fail('the body names another request ID');
      const resolvesKeepMine = event.type === 'loaded' && before.waiting?.purpose === 'keepMine' && before.waiting.seq === event.seq;
      if (command === 'save' && w.keep?.head != null && !resolvesKeepMine && !(requestId in w.used) && body.expected_head !== w.keep.head) {
        fail('R5: the first save after keep mine did not use the version of the read that allowed it');
      }
      w.keep = null;
      if (command === 'save') {
        const allowed = event.type === 'loaded' ? newest.allowed : before.allowed;
        if (!allowed.includes('configure_schedule')) fail('R9: a save started without configure_schedule');
        if (!(requestId in w.used) && !same(body.payload, formDocument(before))) fail('a save sent a document that is not the form');
        if (before.uncertain !== null && !before.allowed.includes('configure_schedule')) fail('R9: a save resend started without configure_schedule');
      }
      if (event.type === 'loaded') {
        if (before.waiting?.purpose !== 'keepMine' || command !== 'save') fail('R5: a read started a command that is not keep mine');
        else if (body.expected_head !== newest.version || requestId in w.used) fail('R5: keep mine did not save at the newest read version with a new ID');
      }
      w.phase ??= {edited: false, receipt: null};      // another command and an exact resend keep the fact
      w.used[requestId] = clone(body);
      w.net.push({t: 'cmd', command, body: clone(body), applied: null});
    }
    if (event.type === 'loaded' && before.waiting?.purpose === 'keepMine' && before.waiting.seq === event.seq && !stale
      && !newest.allowed.includes('configure_schedule')
      && (effects.some(e => e.kind === 'command') || after.notice !== 'discovery.form.liveBlocksSave')) {
      fail('R5: keep mine without configure_schedule did not show the live block');
    }
    if (event.type === 'loaded' && before.waiting?.purpose === 'keepMine' && before.waiting.seq === event.seq
      && !effects.some(e => e.kind === 'command') && (after.conflict?.kind !== 'save' || after.conflict.read === 'pending')) {
      fail('R5: keep mine that sent nothing did not keep the conflict and its actions');
    }
    if ((after.in_flight !== null) !== w.net.some(item => item.t === 'cmd')) fail('R2: the command in flight is not the one on the network');
    if (event.type === 'keepMine' && choosing) w.keep = {head: null};
    if (event.type === 'loadCurrent' && choosing || event.type === 'conflict' && before.in_flight !== null) w.keep = null;
  }

  function moves(w) {
    const out = [];
    const user = (name, make) => {
      const key = name in w.left ? name : null;
      if (w.left.depth <= 0 || key !== null && w.left[key] <= 0) return;
      out.push([name, next => {
        next.left.depth -= 1;
        if (key !== null) next.left[key] -= 1;
        make(next);
      }]);
    };
    const id = next => `r${++next.ids}`;
    const stored = w.st.stored.document;
    user('editEqual', next => dispatch(next, {type: 'edit', field: 'daily_allowance', value: String(stored?.daily_allowance ?? 50)}));
    user('editDifferent', next => dispatch(next, {type: 'edit', field: 'daily_allowance', value: '7'}));
    for (const kind of ['save', 'activate', 'deactivate', 'tick']) user(kind, next => dispatch(next, {type: kind, requestId: id(next)}));
    user('keepMine', next => dispatch(next, {type: 'keepMine', requestId: id(next)}));
    for (const name of ['loadCurrent', 'checkSaved', 'resend', 'reload']) user(name, next => dispatch(next, {type: name}));
    user('timerRead', next => dispatch(next, {type: 'readStarted'}));
    if (w.left.row > 0) {
      for (const [name, event] of [['addKeyword', {type: 'addKeyword'}], ['removeKeyword', {type: 'removeKeyword', index: 0}]]) {
        user(name, next => { next.left.row -= 1; dispatch(next, event); });
      }
    }
    // Tab B on the same owner.
    if (w.left.bSave > 0) {
      for (const [name, document] of [['bSaveEqual', stored], ['bSaveDifferent', {...D0, daily_allowance: 9}]]) {
        user(name, next => {
          next.left.bSave -= 1;
          own(next.server, 'save', {request_id: `b${name}`, expected_head: next.server.version, payload: clone(document ?? D0)}, canonical);
        });
      }
    }
    user('bActivate', next => own(next.server, 'activate', {request_id: 'bA', expected_head: next.server.version, payload: {mode: 'live', confirmed: true}}, canonical));
    user('bDeactivate', next => own(next.server, 'deactivate', {request_id: 'bD', expected_head: next.server.version, payload: {mode: 'offline', confirmed: true}}, canonical));
    w.net.forEach((item, index) => {
      const take = next => next.net.splice(index, 1)[0];
      if (item.t === 'read') {
        if (item.snap === null) out.push(['serve', next => { next.net[index].snap = dr1(next.server); }]);
        else {
          user('loaded', next => { const read = take(next); dispatch(next, {type: 'loaded', seq: read.seq, read: read.snap}); });
          user('readFailed', next => { const read = take(next); dispatch(next, {type: 'readFailed', seq: read.seq}); });
        }
        return;
      }
      if (item.applied === null) {
        out.push(['apply', next => { next.net[index].applied = own(next.server, item.command, item.body, canonical); }]);
        user('lostRequest', next => { take(next); dispatch(next, {type: 'uncertain'}); });
      } else {
        user(item.applied.type, next => { const done = take(next); dispatch(next, clone(done.applied)); });
        user('lostResponse', next => { take(next); dispatch(next, {type: 'uncertain'}); });
      }
    });
    return out;
  }

  // Subsumption: `visited` maps the key of a state without its remaining budget to the budgets with which it was explored. A state that
  // is reached again with no more budget in any event than one of them is not explored again: the explored copy can make every event
  // sequence that it can make, so it reaches each state and each broken rule that this copy reaches.
  // Memory: the queue holds each state as compressed bytes outside the JavaScript heap, a budget is a string with one character for
  // each count, and the step of each state is two numbers (the state it came from and the index of the event name).
  const visited = new Map(), queue = [], stepFrom = [], stepName = [], stepNames = [], violations = {}, ends = {};
  const names = Object.keys(budget).filter(name => name !== 'firstOnly');
  const encode = left => String.fromCharCode(...names.map(name => 48 + left[name]));
  const covers = (a, b) => { for (let i = 0; i < a.length; i++) if (a.charCodeAt(i) < b.charCodeAt(i)) return false; return true; };
  const nameIndex = name => { let index = stepNames.indexOf(name); if (index < 0) index = stepNames.push(name) - 1; return index; };
  // The key of a state keeps only what a later transition reads: two worlds are the same state when they differ only in the names of
  // the request IDs (renamed in order of first use), in the read sequence numbers with the same order (renamed by rank), in values
  // that only the screen shows (`result`, `notice`, `texts`, `fields_touched`, `locale`), or in saved requests and bodies of IDs that
  // the state no longer names.
  const normal = w => {
    const live = JSON.stringify([w.st, w.net]);
    const named = name => live.includes(`"${name}"`);
    const used = Object.fromEntries(Object.entries(w.used).filter(([name]) => named(name)));
    const saved = Object.fromEntries(Object.entries(w.server.saved).filter(([key]) => named(key.slice(key.indexOf(':') + 1))));
    const {result, notice, texts, fields_touched: touched, locale, ...st} = w.st;
    const seqs = [...new Set([st.last_read_seq, st.next_seq, st.waiting?.seq, st.receipt?.seq, w.phase?.receipt?.seq,
      ...w.net.map(item => item.seq)].filter(Number.isInteger))].sort((a, b) => a - b);
    const rank = value => seqs.indexOf(value);
    const ranked = receipt => (receipt == null ? receipt : {...receipt, seq: rank(receipt.seq)});
    const abstract = {st: {...st, last_read_seq: rank(st.last_read_seq), next_seq: rank(st.next_seq),
      waiting: st.waiting === null ? null : {...st.waiting, seq: rank(st.waiting.seq)}, receipt: ranked(st.receipt)},
      net: w.net.map(item => (item.t === 'read' ? {...item, seq: rank(item.seq)} : item)), server: {...w.server, saved}, used,
      broken: w.broken, keep: w.keep, phase: w.phase === null ? null : {...w.phase, receipt: ranked(w.phase.receipt)}};
    void result; void notice; void texts; void touched; void locale;
    const names = new Map();
    return JSON.stringify(abstract).replace(/(?<=[":])r[0-9]+(?=")/g, name => {
      if (!names.has(name)) names.set(name, `q${names.size}`);
      return names.get(name);
    });
  };
  const visit = (w, from, name) => {
    const digest = hash('sha1', normal(w), 'base64'), left = encode(w.left);
    const seen = visited.get(digest);
    const budgets = seen === undefined ? [] : typeof seen === 'string' ? [seen] : seen;
    if (budgets.some(other => covers(other, left))) return;
    const kept = [...budgets.filter(other => !covers(left, other)), left];
    visited.set(digest, kept.length === 1 ? kept[0] : kept);
    // A copy: the result of `deflateRawSync` is a view of a 16 KiB output chunk, which would stay in memory with each state.
    queue.push(new Uint8Array(deflateRawSync(JSON.stringify(w), {level: 1})));
    stepFrom.push(from);
    stepName.push(name === null ? -1 : nameIndex(name));
  };
  visit(start(), -1, null);
  for (let index = 0; index < queue.length; index++) {
    if (budget.firstOnly && Object.keys(violations).length > 0) break;
    const w = JSON.parse(inflateRawSync(queue[index]).toString());
    queue[index] = null;
    if (w.broken) {
      violations[w.broken] = (violations[w.broken] ?? 0) + 1;
      ends[w.broken] ??= index;
      continue;
    }
    // S16-R4-C4: the offers of each reached state against the contract text.
    const offered = offerRule(w.st, offers(w.st));
    if (offered !== null) { violations[offered] = (violations[offered] ?? 0) + 1; ends[offered] ??= index; }
    // R8 probes: `withheld`, `navigated` and `localeChanged` change no field of the form, so the checker sends each of them in every
    // reached state and checks the transition there, without a branch (a changed locale changes no later rule).
    for (const probe of PROBES) {
      const next = clone(w);
      dispatch(next, probe(next));
      seen.add(probe(next).type);
      if (next.broken) { violations[next.broken] = (violations[next.broken] ?? 0) + 1; ends[next.broken] ??= index; }
    }
    for (const [name, step] of moves(w)) {
      const next = clone(w);
      step(next);
      seen.add(name === 'lostResponse' ? 'uncertain' : name);
      visit(next, index, name);
    }
  }
  const paths = {};
  for (const [rule, end] of Object.entries(ends)) {
    paths[rule] = [];
    for (let at = end; stepFrom[at] >= 0; at = stepFrom[at]) paths[rule].unshift(stepNames[stepName[at]]);
  }
  return {states: queue.length, violations, paths, seen: [...seen].filter(name => name !== 'apply' && name !== 'serve').sort()};
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const option = name => { const index = process.argv.indexOf(`--${name}`); return index < 0 ? undefined : process.argv[index + 1]; };
  const path = option('form');
  const form = await import(path ? pathToFileURL(path).href : '../../src/smi_review/static/client/schedule-form.mjs');
  const changes = option('depth') === undefined ? {} : {depth: Number(option('depth'))};
  const out = checkForm(form, changes);
  console.log(JSON.stringify({budget: {...BUDGET, ...changes}, states: out.states, violations: out.violations}));
  for (const [rule, steps] of Object.entries(out.paths)) console.log(`${rule}\n  ${steps.join(' > ')}`);
}
