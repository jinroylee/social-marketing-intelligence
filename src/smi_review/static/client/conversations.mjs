/** Conversation screen R2-CHAT (S15 AC13): the rail (CR1), the log (CR2), the composer (composer.mjs, CC2 and CC5), the per-turn
 * sources (CR3 inline and in the shared inspector), Prepare (CC3) and Cancel (CC4), deletion (CC6) and the standalone answer (CR4).
 *
 * Mount contract. The server shell (`views.conversation_shell`) renders one mount point:
 *   <section data-conversations data-conversations-view="VIEW" [data-conversation-id="ID"] [data-answer-id="ID"]
 *            [data-include-synthetic="true"]>
 *   - VIEW `questions` (GET /knowledge/questions): the rail and the new-conversation form; no thread is open.
 *   - VIEW `conversation` (GET /knowledge/conversations/{id}): the rail, the form and the thread of `data-conversation-id`.
 *   - VIEW `answer` (GET /knowledge/answers/{id}): the CR4 answer of `data-answer-id`; `data-include-synthetic="true"` reads
 *     `?synthetic=true`.
 *   An unknown VIEW or an ID that is not a canonical lowercase UUID shows the not-found text and sends no request.
 *   In the rail views a rail link opens another thread without a page load (the URL path changes through `history`), so the composer
 *   text, the caret and the scroll position of each thread stay in memory. The client keeps no browser storage.
 *
 * Reads go through the shared freshness utility: CR1 (`conversations:first` and one key for each next page), CR2
 * (`conversation:<id>`), CR3 for each shown turn (`turn-answer:<turn_id>`) and CR4 (`answer:<answer_id>`). Governed values (the
 * findings) exist only in the CR3 and CR4 `show` callbacks; a withhold removes them. While a shown turn is `accepted` or
 * `preparing`, the screen refreshes the CR2 view every 3,000 ms and stops when every shown turn is final; there is no other poll.
 * A draft decision of the composer makes one CR2 read of its own, outside the view, because it must start after the receipt or the click.
 * Every value shows through `conversationDisplay` with its CONVERSATION_DISPLAY entry; the AR3 research status uses the S14
 * display. Screens build text nodes only.
 */
import {ERROR} from './registry.mjs';
import {errorText} from './i18n.mjs';
import {UNAVAILABLE} from './freshness.mjs';
import {CONVERSATION_DISPLAY, CONVERSATION_FIELD_TEXT, RESEARCH_DISPLAY, RESEARCH_FIELD_TEXT, conversationDisplayAt,
  conversationDisplayAttributes, researchDisplayAt, researchDisplayAttributes} from './catalogs.mjs';
import {conversationLine as fieldLine, conversationLines as fieldLines, renderAnswer, renderSources} from './workspace.mjs';
import {approvalState, commandOutcome} from './research.mjs';
import {initialComposer, reduceComposer} from './composer.mjs';

const UUID = /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/;
const uuid = value => typeof value === 'string' && UUID.test(value);
const plain = value => value !== null && typeof value === 'object' && !Array.isArray(value);
/** The views of the mount contract and the ID attribute of each. */
export const VIEWS = Object.freeze({questions: null, conversation: 'data-conversation-id', answer: 'data-answer-id'});
/** The turn states that are not final (contract definition "Turn states"). */
export const NON_FINAL_STATES = Object.freeze(['accepted', 'preparing']);
/** The CR2 read interval while a shown turn is not final. */
export const POLL_MS = 3000;
/** The reasons and CR2 states that clear an open thread, and the CLEARED_TEXT entry of each. */
export const CLEARING = Object.freeze({conversation_deleted: 'deleted', conversation_expired: 'expired', conversation_not_found: 'notFound',
  deleted: 'deleted', expired: 'expired'});
const STORAGE_OFF = 'conversation_persistence_disabled';
const CONVERSATION_PATH = /^\/knowledge\/conversations\/([^/]+)$/;
const ITEM = CONVERSATION_DISPLAY.item, LOG = CONVERSATION_DISPLAY.log, TURN = LOG.fields.turns.item, DRAFT = LOG.fields.draft;
const ANSWER = CONVERSATION_DISPLAY.answer;
const RECEIPT = CONVERSATION_DISPLAY.receipt;

const L = Object.freeze({
  loading: tr => tr.t('conversation.loading'), notFound: tr => tr.t('conversation.notFound'), storageOff: tr => tr.t('conversation.storageOff'),
  railTitle: tr => tr.t('conversation.rail.title'), railLoading: tr => tr.t('conversation.rail.loading'), railEmpty: tr => tr.t('conversation.rail.empty'),
  railNext: tr => tr.t('conversation.rail.next'), untitled: tr => tr.t('conversation.rail.untitled'), newTitle: tr => tr.t('conversation.new.title'),
  newTitleLabel: tr => tr.t('conversation.new.titleLabel'), newSynthetic: tr => tr.t('conversation.new.synthetic'),
  newButton: tr => tr.t('conversation.new.button'), select: tr => tr.t('conversation.select'), logTitle: tr => tr.t('conversation.log.title'),
  older: tr => tr.t('conversation.log.older'), logEmpty: tr => tr.t('conversation.log.empty'), logSynthetic: tr => tr.t('conversation.log.synthetic'),
  prepare: tr => tr.t('conversation.turn.prepare'), cancel: tr => tr.t('conversation.turn.cancel'), sources: tr => tr.t('conversation.turn.sources'),
  inspectTurn: tr => tr.t('conversation.turn.inspect'), answerPage: tr => tr.t('conversation.answer.page'),
  sourcesLoading: tr => tr.t('conversation.turn.sourcesLoading'), sourcesUnavailable: tr => tr.t('conversation.turn.sourcesUnavailable'),
  researchTitle: tr => tr.t('conversation.research.title'), researchUnavailable: tr => tr.t('conversation.research.unavailable'),
  answerLink: tr => tr.t('conversation.link.answer'), journeyLink: tr => tr.t('conversation.link.journey'),
  enrichmentLink: tr => tr.t('conversation.link.enrichment'), conversationLink: tr => tr.t('conversation.link.conversation'),
  questionsLink: tr => tr.t('conversation.link.questions'), composerLabel: tr => tr.t('conversation.composer.label'),
  composerHint: tr => tr.t('conversation.composer.hint'), send: tr => tr.t('conversation.composer.send'),
  sending: tr => tr.t('conversation.composer.sending'), keepMine: tr => tr.t('conversation.draft.keepMine'),
  loadSaved: tr => tr.t('conversation.draft.loadSaved'), deleteConfirm: tr => tr.t('conversation.delete.confirm'),
  deleteButton: tr => tr.t('conversation.delete.button'), uncertain: tr => tr.t('conversation.command.uncertain'),
  retrySame: tr => tr.t('conversation.command.retrySame'), task: tr => tr.t('research.link.task'),
});
/** The composer messages of composer.mjs (`state.message`). */
export const COMPOSER_MESSAGE_TEXT = Object.freeze({
  tooLong: tr => tr.t('conversation.composer.tooLong'), expired: tr => tr.t('conversation.draft.expired'),
  [ERROR.CONFLICT]: tr => tr.t('conversation.draft.conflict'),
});
/** The text of a cleared thread (CLEARING). */
export const CLEARED_TEXT = Object.freeze({
  deleted: tr => tr.t('conversation.cleared.deleted'), expired: tr => tr.t('conversation.cleared.expired'),
  notFound: tr => tr.t('conversation.cleared.notFound'),
});

/** Read the mount contract: `{view, id, synthetic}`; `view` is 'invalid' for an unknown view, `id` 'invalid' for a malformed ID. */
export function readMount(mount) {
  const view = mount.getAttribute('data-conversations-view');
  if (typeof view !== 'string' || !Object.hasOwn(VIEWS, view)) return Object.freeze({view: 'invalid', id: null, synthetic: false});
  const attribute = VIEWS[view];
  const raw = attribute ? mount.getAttribute(attribute) : null;
  return Object.freeze({view, id: attribute ? (uuid(raw) ? raw : 'invalid') : null, synthetic: mount.getAttribute('data-include-synthetic') === 'true'});
}

/** The thread of a URL path: a conversation ID, 'invalid', null for `/knowledge/questions`, or undefined for another path. */
export function threadOfPath(pathname) {
  if (pathname === '/knowledge/questions') return null;
  const match = CONVERSATION_PATH.exec(pathname ?? '');
  if (!match) return undefined;
  return uuid(match[1]) ? match[1] : 'invalid';
}

/** A text-only region over one mount node; `part` makes a child region whose labels drop when the parent clears or releases it. */
function region(document, mount, translator) {
  let labels = [];
  const children = new Set();
  const make = (tag, attributes = {}) => {
    const node = document.createElement(tag);
    for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
    return node;
  };
  const self = {
    mount, make,
    text(tag, fn, attributes) { const node = make(tag, attributes); node.textContent = fn(translator); labels.push([node, fn]); return node; },
    clear() { self.drop(); mount.replaceChildren(); },
    drop() { labels = []; for (const child of children) child.drop(); children.clear(); },
    add(...nodes) { mount.append(...nodes); },
    part(tag, attributes) { const child = region(document, make(tag, attributes), translator); children.add(child); return child; },
    release(child) { child.drop(); children.delete(child); },
    relabel() { for (const [node, fn] of labels) node.textContent = fn(translator); for (const child of children) child.relabel(); },
  };
  return self;
}

/** The error text of a refused read or command, and the K1 reason text when the error has a reason. */
function errorNodes(part, error) {
  const nodes = [part.text('p', tr => errorText(error, tr), {'data-error': typeof error?.code === 'string' ? error.code : ERROR.UNAVAILABLE})];
  if (typeof error?.reason === 'string') {
    const shown = conversationDisplayAt(CONVERSATION_DISPLAY.error, {reason: error.reason}, ['reason']);
    nodes.push(part.text('p', shown.text, {'data-conversation-reason': '', ...conversationDisplayAttributes(shown)}));
  }
  return nodes;
}
const reasonOf = result => typeof result?.error?.reason === 'string' ? result.error.reason : null;
const systemTimers = {set: (callback, ms) => setTimeout(callback, ms), clear: id => clearTimeout(id)};

export function mountConversations({document, api, translator, freshness, location = globalThis.location, history = globalThis.history,
  timers = systemTimers, events = globalThis.window}) {
  const mount = document.querySelector('[data-conversations]');
  if (!mount) return Object.freeze({route() {}, close() {}});
  const ui = region(document, mount, translator);
  const cleanups = [];
  let closed = false, requestCounter = 0;
  const setLang = () => mount.setAttribute('lang', translator.locale);
  cleanups.push(translator.subscribe(() => { setLang(); ui.relabel(); }));
  setLang();
  const listen = (target, type, listener) => {
    if (!target?.addEventListener) return;
    target.addEventListener(type, listener);
    cleanups.push(() => target.removeEventListener(type, listener));
  };

  // ----- composer memory: one entry for each thread of this page, never in browser storage -----
  /** `id -> {id, state, timer, handles, selection, scroll}`; `handles` binds each send request ID to its prepared CC2 command. */
  const memory = new Map();
  let active = null;
  let composer = null;
  /** Apply one composer event to `entry` and perform its effects; returns the effects. */
  function dispatch(entry, event) {
    const {state, effects} = reduceComposer(entry.state, event);
    entry.state = state;
    if (entry === active && !closed) syncComposer();
    for (const effect of effects) perform(entry, effect);
    return effects;
  }
  /** After `close()` only the requests of a leave go (a save, the CR2 read that it needs, or a send that waited for it): no timer, no
   * view refresh, no DOM. */
  function perform(entry, effect) {
    const ownRead = effect.kind === 'readLog' && effect.read !== undefined;
    if (closed && effect.kind !== 'saveDraft' && effect.kind !== 'send' && !ownRead) return;
    if (effect.kind === 'schedule') {
      if (entry.timer !== null) timers.clear(entry.timer);
      entry.timer = timers.set(() => { entry.timer = null; if (!closed) dispatch(entry, {type: 'draftDue'}); }, effect.delayMs);
    } else if (effect.kind === 'cancelSchedule') {
      if (entry.timer !== null) timers.clear(entry.timer);
      entry.timer = null;
    } else if (effect.kind === 'send') sendTurn(entry, effect);
    else if (effect.kind === 'saveDraft') saveDraft(entry, effect);
    else if (ownRead) readStoredDraft(entry, effect.read);
    else if (effect.kind === 'readLog' && thread?.id === entry.id) thread.view.refresh('explicit');
  }
  /** A page leave concerns each thread in memory: one that is not open can still have a save or a send in flight. */
  const pageLeave = () => { if (!closed) for (const entry of [...memory.values()]) dispatch(entry, {type: 'pageLeave'}); };

  async function sendTurn(entry, {requestId, body}) {
    let handle = entry.handles.get(requestId);
    if (!handle) {
      try {
        handle = api.command(`/conversations/${entry.id}/turns`, {expectedHead: body.expectedHead,
          payload: {input: body.input, draft_version: body.draftVersion}});
      } catch {
        dispatch(entry, {type: 'sendFailed', outcome: 'refused'});
        return;
      }
      entry.handles.set(requestId, handle);
    }
    const result = await api.request(handle);
    const outcome = commandOutcome(result), reason = reasonOf(result);
    if (closed) {
      // The composer still learns the result, so that a leave during this send saves the newest text.
      if (outcome === 'done') dispatch(entry, {type: 'sendAccepted', draftVersion: plain(result.receipt) ? result.receipt.draft_version : null});
      else if (reason === 'conversation_head_conflict') dispatch(entry, {type: 'sendConflict'});
      else dispatch(entry, {type: 'sendFailed', outcome: outcome === 'uncertain' ? 'uncertain' : 'refused'});
      return;
    }
    const here = thread?.id === entry.id ? thread : null;
    if (outcome === 'done') {
      const receipt = plain(result.receipt) ? result.receipt : {};
      entry.handles.delete(requestId);
      dispatch(entry, {type: 'sendAccepted', draftVersion: receipt.draft_version});
      here?.showReceipt(receipt);
      // An accepted turn is prepared at once; a duplicate receipt of a turn that did not start is prepared too (S15-G14).
      if (uuid(receipt.turn_id) && (receipt.status === 'accepted' || receipt.state === 'accepted')) prepareTurn(entry.id, receipt.turn_id);
      here?.view.refresh('explicit');
      return;
    }
    if (Object.hasOwn(CLEARING, reason ?? '')) {
      dispatch(entry, {type: 'sendFailed', outcome: 'refused'});
      clearThread(entry.id, CLEARING[reason]);
      return;
    }
    if (reason === 'conversation_head_conflict') dispatch(entry, {type: 'sendConflict'});
    else dispatch(entry, {type: 'sendFailed', outcome: outcome === 'uncertain' ? 'uncertain' : 'refused'});
    here?.showError(result.error, outcome === 'uncertain');
  }

  /** One CR2 read for a draft decision of `entry`, also when its thread is not open: it does not join a view read that started before. */
  async function readStoredDraft(entry, number) {
    const response = await api.read(`/conversations/${entry.id}`);
    if (memory.get(entry.id) !== entry) return;
    const data = response.kind === 'read' && plain(response.data) && plain(response.data.draft) ? response.data : null;
    dispatch(entry, data ? {type: 'logLoaded', head: data.head, draft: data.draft, read: number} : {type: 'logFailed', read: number});
  }

  async function saveDraft(entry, {text, expectedVersion, keepalive}) {
    let handle;
    try { handle = api.command(`/conversations/${entry.id}/draft`, {expectedHead: expectedVersion, payload: {text}}); } catch {
      dispatch(entry, {type: 'draftFailed'});
      return;
    }
    const result = await api.request(handle, keepalive ? {keepalive: true} : {});
    // Also after `close()`: the result reaches the composer, so that a leave during this save can save the newest text (AC13).
    const reason = reasonOf(result);
    if (commandOutcome(result) === 'done') dispatch(entry, {type: 'draftSaved', version: result.receipt?.draft_version});
    else if (reason === 'conversation_draft_conflict') dispatch(entry, {type: 'draftConflict'});
    else {
      dispatch(entry, {type: 'draftFailed'});
      if (!closed && Object.hasOwn(CLEARING, reason ?? '')) clearThread(entry.id, CLEARING[reason]);
    }
  }

  /** CC3 or CC4 of one turn (idempotent by turn): each click or automatic prepare is one new command. */
  async function turnCommand(conversationId, turnId, path) {
    let handle;
    try { handle = api.command(path, {payload: {}}); } catch { return; }
    const result = await api.request(handle);
    if (closed) return;
    const reason = reasonOf(result), here = thread?.id === conversationId ? thread : null;
    if (Object.hasOwn(CLEARING, reason ?? '')) { clearThread(conversationId, CLEARING[reason]); return; }
    if (commandOutcome(result) === 'done') here?.showReceipt(plain(result.receipt) ? result.receipt : {});
    else here?.showError(result.error, false);
    here?.view.refresh('explicit');
  }
  const prepareTurn = (conversationId, turnId) => turnCommand(conversationId, turnId, `/conversation-turns/${turnId}/answer`);
  const cancelTurn = (conversationId, turnId) => turnCommand(conversationId, turnId, `/conversation-turns/${turnId}/cancellation`);

  /** A link that leaves the screen: a click sends the leave-save at once (`keepalive`). */
  function leaveLink(part, fn, href, name) {
    const node = part.text('a', fn, {href, 'data-link': name});
    node.addEventListener('click', pageLeave);
    return node;
  }

  /** One command with a deliberate click (CC1, CC6): a result that is not known keeps the request ID and offers the same request. */
  async function deliberate(part, handle, onDone) {
    part.clear();
    const result = await api.request(handle);
    if (closed) return;
    part.clear();
    const outcome = commandOutcome(result);
    part.mount.setAttribute('data-command-state', outcome);
    if (outcome === 'done') {
      const receipt = plain(result.receipt) ? result.receipt : {};
      const status = conversationDisplayAt(RECEIPT, receipt, ['status']);
      part.add(part.text('p', status.text, {'data-receipt': '', ...conversationDisplayAttributes(status)}));
      onDone(receipt);
      return;
    }
    if (Object.hasOwn(CLEARING, reasonOf(result) ?? '') && thread) { clearThread(thread.id, CLEARING[reasonOf(result)]); return; }
    part.add(...errorNodes(part, result.error));
    if (outcome === 'uncertain') {
      const retry = part.text('button', L.retrySame, {type: 'button', 'data-retry-same': ''});
      retry.addEventListener('click', event => { event.preventDefault?.(); deliberate(part, handle, onDone); });
      part.add(part.text('p', L.uncertain, {'data-uncertain': ''}), retry);
    }
  }

  /** The AR3 research status of one answer (S14 display): the gap and, for each journey, only its approval state, the journey
   * review link and the task screen link when the journey has a task ID (S15-H1: no task status, no generated prose).
   * The returned function reads AR3 when the answer ID or `state` (each code that ends or withholds the answer) changes, because the
   * gap of an answer in progress is null. The CR2 and CR4 reads call it; an AR3 response older than the newest request shows nothing. */
  function researchView(part) {
    let shown = null, newest = 0;
    return (answerId, synthetic, ...state) => {
      const key = [answerId, ...state].join('|');
      if (key === shown) return;
      shown = key;
      const request = ++newest;
      research(part, answerId, synthetic, () => request === newest);
    };
  }
  /** One AR3 read and its display; `isNewest()` is false when a later read of the same part started. */
  async function research(part, answerId, synthetic, isNewest) {
    const response = await api.read(`/answers/${answerId}/enrichments?synthetic=${synthetic}`);
    if (closed || !isNewest()) return;
    part.clear();
    if (response.kind !== 'read' || !plain(response.data)) { part.add(part.text('p', L.researchUnavailable, {'data-research-state': UNAVAILABLE})); return; }
    const data = response.data, CONTEXT = RESEARCH_DISPLAY.enrichments;
    const query = synthetic ? '?include_synthetic=yes' : '';
    const line = (kind, value, key, tag = 'p') => {
      const shown = researchDisplayAt(kind, value, [key]), label = RESEARCH_FIELD_TEXT[key];
      return part.text(tag, tr => `${label(tr)}: ${shown.text(tr)}`, {'data-field': key, ...researchDisplayAttributes(shown)});
    };
    part.add(part.text('h4', L.researchTitle), line(CONTEXT, data, 'gap'), line(CONTEXT, data, 'journey_count'));
    if (typeof data.gap === 'string') part.add(leaveLink(part, L.enrichmentLink, `/knowledge/answers/${answerId}/enrichment/new${query}`, 'enrichment'));
    const list = part.make('ul', {'data-journeys': ''});
    for (const journey of Array.isArray(data.journeys) ? data.journeys : []) {
      const row = part.make('li', {'data-journey-row': uuid(journey?.journey_id) ? journey.journey_id : ''});
      if (uuid(journey?.journey_id)) row.append(leaveLink(part, L.journeyLink, `/assistant-enrichments/${journey.journey_id}${query}`, 'journey'));
      const derived = researchDisplayAt(RESEARCH_DISPLAY.derived, {approval_state: approvalState(journey?.approved, journey?.task_id)}, ['approval_state']);
      row.append(part.text('span', tr => `${RESEARCH_FIELD_TEXT.approval_state(tr)}: ${derived.text(tr)}`,
        {'data-field': 'approval_state', ...researchDisplayAttributes(derived)}));
      if (uuid(journey?.task_id)) row.append(leaveLink(part, L.task, `/tasks/${journey.task_id}`, 'task'));
      list.append(row);
    }
    part.add(list);
  }

  // ----- the rail (CR1) and the new-conversation form (CC1) -----
  let rail = null;
  function openRail(container) {
    const results = container.part('section', {'data-conversation-rail': ''});
    const form = container.part('section', {'data-new-conversation': ''});
    container.add(container.text('h2', L.railTitle), results.mount, form.mount);
    let view = null;
    const title = form.make('input', {type: 'text', name: 'title', 'data-input': 'title'});
    title.value = '';
    const box = form.make('input', {type: 'checkbox', name: 'include_synthetic', 'data-input': 'include_synthetic'});
    box.checked = false;
    const status = form.part('div', {'data-command-status': ''});
    const button = form.text('button', L.newButton, {type: 'button', 'data-new-conversation-button': ''});
    const titleLabel = form.make('label'), boxLabel = form.make('label');
    titleLabel.append(form.text('span', L.newTitleLabel), title);
    boxLabel.append(box, form.text('span', L.newSynthetic));
    form.add(form.text('h3', L.newTitle), titleLabel, boxLabel, button, status.mount);
    button.addEventListener('click', event => {
      event.preventDefault?.();
      const payload = {};
      if (typeof title.value === 'string' && title.value !== '') payload.title = title.value;
      if (box.checked === true) payload.include_synthetic = true;
      let handle;
      try { handle = api.command('/conversations', {payload}); } catch { return; }
      deliberate(status, handle, receipt => {
        title.value = '';
        box.checked = false;
        view?.refresh('explicit');
        if (uuid(receipt.conversation_id)) select(receipt.conversation_id);
      });
    });
    function show(data) {
      results.clear();
      form.mount.removeAttribute('hidden');
      const items = Array.isArray(data.conversations) ? data.conversations : [];
      if (!items.length) results.add(results.text('p', L.railEmpty, {'data-rail-state': 'empty'}));
      const list = results.make('ul', {'data-conversation-list': ''});
      for (const item of items) {
        const id = uuid(item?.conversation_id) ? item.conversation_id : '';
        const row = results.make('li', {'data-conversation-row': id});
        const name = typeof item?.title === 'string' && item.title ? conversationDisplayAt(ITEM, item, ['title']).text
          : typeof item?.first_input === 'string' && item.first_input ? conversationDisplayAt(ITEM, item, ['first_input']).text : L.untitled;
        if (id) {
          const anchor = results.text('a', name, {href: `/knowledge/conversations/${id}`, 'data-conversation-link': id});
          anchor.addEventListener('click', event => { event.preventDefault?.(); select(id); });
          row.append(anchor);
        } else row.append(results.text('span', conversationDisplayAt(ITEM, item, ['conversation_id']).text));
        row.append(...fieldLines(results, ITEM, item, ['draft_state', 'last_activity_at', 'include_synthetic'], 'span'));
        list.append(row);
      }
      results.add(list);
      if (typeof data.next_cursor === 'string' && uuid(data.next_cursor)) {
        const more = results.text('button', L.railNext, {type: 'button', 'data-rail-next': ''});
        more.addEventListener('click', event => { event.preventDefault?.(); open(data.next_cursor); });
        results.add(more);
      }
    }
    function open(cursor) {
      view?.close();
      let lastError = null;
      view = freshness.open({key: `conversations:${cursor ?? 'first'}`,
        read: async ({signal}) => {
          const response = await api.read(cursor === null ? '/conversations' : `/conversations?cursor=${cursor}`, {signal});
          lastError = response.kind === 'error' ? response.error : null;
          return response;
        },
        show: data => show(plain(data) ? data : {}),
        withhold: outcome => {
          if (['closed', 'navigation', 'invalidated'].includes(outcome.reason)) return;
          results.clear();
          if (outcome.reason === UNAVAILABLE && !('error' in outcome)) { results.add(results.text('p', L.railLoading, {'data-rail-state': 'loading'})); return; }
          if (lastError?.reason === STORAGE_OFF) {
            // Storage off: asking needs conversation storage; the form would be refused, so it hides.
            form.mount.setAttribute('hidden', '');
            results.add(results.text('p', L.storageOff, {'data-conversation-state': 'storage-off'}));
            return;
          }
          results.add(...errorNodes(results, lastError ?? {code: outcome.error}));
        }});
      view.refresh('explicit');
    }
    open(null);
    return {refresh() { view?.refresh('explicit'); }, close() { view?.close(); view = null; }};
  }

  // ----- the composer DOM: built once, shown in the open thread -----
  function buildComposer() {
    const part = ui.part('section', {'data-composer': ''});
    const box = part.make('textarea', {name: 'input', 'data-composer-input': ''});
    box.value = '';
    const label = part.make('label');
    label.append(part.text('span', L.composerLabel), box);
    const send = part.text('button', L.send, {type: 'button', 'data-composer-send': ''});
    const draft = part.part('p', {'data-composer-draft': ''});
    const notes = part.part('div', {'data-composer-notes': ''});
    part.add(label, part.text('p', L.composerHint, {'data-composer-hint': ''}), send, draft.mount, notes.mount);
    const nextId = () => `send-${++requestCounter}`;
    box.addEventListener('input', () => { if (active) dispatch(active, {type: 'input', text: String(box.value ?? '')}); });
    box.addEventListener('compositionstart', () => { if (active) dispatch(active, {type: 'compositionstart'}); });
    box.addEventListener('compositionend', () => {
      if (!active) return;
      dispatch(active, {type: 'compositionend'});
      dispatch(active, {type: 'input', text: String(box.value ?? '')});
    });
    box.addEventListener('keydown', event => {
      if (!active) return;
      const effects = dispatch(active, {type: 'keydown', key: event.key, shiftKey: event.shiftKey === true, isComposing: event.isComposing === true,
        keyCode: event.keyCode, requestId: nextId()});
      if (effects.some(effect => effect.kind === 'consumeKey')) event.preventDefault?.();
    });
    send.addEventListener('click', event => { event.preventDefault?.(); if (active) dispatch(active, {type: 'send', requestId: nextId()}); });
    let shown = null;
    function sync() {
      const state = active?.state;
      if (!state) { box.setAttribute('disabled', ''); send.setAttribute('disabled', ''); return; }
      box.removeAttribute('disabled');
      if (box.value !== state.text) box.value = state.text;
      for (const node of [box, send]) { if (state.locked) node.setAttribute(node === box ? 'readonly' : 'disabled', ''); else node.removeAttribute(node === box ? 'readonly' : 'disabled'); }
      const key = [state.message, state.locked, state.conflicted && state.resolving === null].join('|');
      if (key === shown) return;
      shown = key;
      notes.clear();
      if (state.message !== null && Object.hasOwn(COMPOSER_MESSAGE_TEXT, state.message)) {
        notes.add(notes.text('p', COMPOSER_MESSAGE_TEXT[state.message], {'data-composer-message': state.message}));
      }
      if (state.locked) notes.add(notes.text('p', L.sending, {'data-composer-sending': ''}));
      if (state.conflicted && state.resolving === null) {
        const keep = notes.text('button', L.keepMine, {type: 'button', 'data-conflict-keep': ''});
        const load = notes.text('button', L.loadSaved, {type: 'button', 'data-conflict-load': ''});
        keep.addEventListener('click', event => { event.preventDefault?.(); if (active) dispatch(active, {type: 'conflictKeepMine'}); });
        load.addEventListener('click', event => { event.preventDefault?.(); if (active) dispatch(active, {type: 'conflictLoadSaved'}); });
        notes.add(keep, load);
      }
    }
    return {part, box, sync, reset() { shown = null; },
      draft(data) { draft.clear(); if (plain(data) && Object.hasOwn(data, 'draft')) draft.add(fieldLine(draft, LOG, data, 'draft', 'span')); }};
  }
  function syncComposer() { composer?.sync(); }

  // ----- the thread (CR2) -----
  let thread = null, main = null;
  function openThread(id) {
    const part = main.part('section', {'data-conversation-thread': id});
    const header = part.part('header', {'data-conversation-header': ''});
    const actions = part.part('div', {'data-conversation-actions': ''});
    const logPart = part.part('ol', {'data-conversation-log': ''});
    const more = part.part('div', {'data-conversation-more': ''});
    const status = part.part('div', {'data-command-status': ''});
    main.add(part.mount);
    part.add(header.mount, actions.mount, part.text('h3', L.logTitle), logPart.mount, more.mount);
    if (composer) { composer.reset(); part.add(composer.part.mount); }
    part.add(status.mount);
    const turnViews = new Map();
    let pollTimer = null, lastError = null, data = null, shownOnce = false;
    const self = {id, view: null, pages: 1, synthetic: false, cleared: false,
      showReceipt(receipt) {
        status.clear();
        status.mount.setAttribute('data-command-state', 'done');
        const shown = conversationDisplayAt(RECEIPT, receipt, ['status']);
        status.add(status.text('p', shown.text, {'data-receipt': '', ...conversationDisplayAttributes(shown)}));
        if (Object.hasOwn(receipt, 'state') && receipt.state !== null) status.add(fieldLine(status, RECEIPT, receipt, 'state'));
      },
      showError(error, uncertain) {
        status.clear();
        status.mount.setAttribute('data-command-state', uncertain ? 'uncertain' : 'refused');
        if (reasonOf({error}) === STORAGE_OFF) { status.add(status.text('p', L.storageOff, {'data-conversation-state': 'storage-off'})); return; }
        status.add(...errorNodes(status, error));
        if (uncertain) status.add(status.text('p', L.uncertain, {'data-uncertain': ''}));
      },
      stopPoll() { if (pollTimer !== null) timers.clear(pollTimer); pollTimer = null; },
      close() {
        self.stopPoll();
        for (const turn of turnViews.values()) turn.close();
        turnViews.clear();
        self.view?.close();
        main.release(part);
      },
    };
    const turns = () => Array.isArray(data?.turns) ? data.turns.filter(plain) : [];
    /** Poll CR2 every 3,000 ms while a shown turn is not final; stop when all shown turns are final. */
    function schedulePoll() {
      if (self.cleared || closed) return;
      const pending = turns().some(turn => NON_FINAL_STATES.includes(turn.state));
      if (pending && pollTimer === null) pollTimer = timers.set(() => { pollTimer = null; self.view?.refresh('timer'); }, POLL_MS);
      if (!pending) self.stopPoll();
    }

    function turnView(turnId) {
      const view = logPart.part('li', {'data-turn': turnId});
      const head = view.part('div', {'data-turn-head': ''});
      const buttons = view.part('div', {'data-turn-actions': ''});
      const sources = view.part('details', {'data-turn-sources': turnId});
      const content = sources.part('div', {'data-turn-sources-content': ''});
      const study = view.part('section', {'data-turn-research': ''});
      const links = view.part('nav', {'data-turn-links': ''});
      sources.add(sources.text('summary', L.sources), content.mount);
      view.add(head.mount, buttons.mount, sources.mount, study.mount, links.mount);
      const inspect = links.text('a', L.inspectTurn, {href: `?turn=${turnId}`, 'data-link': 'inspect-turn'});
      inspect.addEventListener('click', event => {
        event.preventDefault?.();
        const url = new URL(location.href);
        url.searchParams.set('turn', turnId);
        history.pushState(null, '', url.pathname + url.search);
      });
      links.add(inspect);
      let state, answerId = null, shownSources = false;
      const readResearch = researchView(study);
      // CR3 of this turn through its own freshness view; the findings exist only between `show` and `withhold`.
      const freshView = freshness.open({key: `turn-answer:${turnId}`,
        read: ({signal}) => api.read(`/conversation-turns/${turnId}`, {signal}),
        show: value => { content.clear(); shownSources = true; content.add(...renderSources(content, value)); },
        withhold: outcome => {
          content.clear();
          if (outcome.reason === 'closed') return;
          if (outcome.reason === UNAVAILABLE && outcome.error === ERROR.NOT_FOUND) content.add(content.text('p', L.notFound, {'data-sources-state': 'not-found'}));
          else content.add(content.text('p', shownSources || 'error' in outcome ? L.sourcesUnavailable : L.sourcesLoading,
            {'data-sources-state': shownSources || 'error' in outcome ? UNAVAILABLE : 'loading'}));
        }});
      freshView.refresh('explicit');
      return {node: view.mount,
        update(turn) {
          head.clear();
          const ordinal = conversationDisplayAt(TURN, turn, ['ordinal']);
          const shownState = conversationDisplayAt(TURN, turn, ['state']);
          head.add(head.text('h3', tr => tr.t('conversation.turn.title', {ordinal: ordinal.text(tr)}), {'data-turn-title': ''}),
            head.text('p', conversationDisplayAt(TURN, turn, ['input']).text, {'data-turn-input': ''}),
            head.text('p', tr => `${CONVERSATION_FIELD_TEXT.state(tr)}: ${shownState.text(tr)}`,
              {'data-field': 'state', 'data-turn-state': typeof turn.state === 'string' ? turn.state : '', ...conversationDisplayAttributes(shownState)}),
            ...fieldLines(head, TURN, turn, ['accepted_at', 'preparation_started_at', 'context_included', 'context_omitted', 'context_cancelled',
              'older_omitted_count', 'answer_id'], 'p'));
          if (turn.state !== state) {
            const changed = state !== undefined;
            state = turn.state;
            buttons.clear();
            if (state === 'accepted') {
              const prepare = buttons.text('button', L.prepare, {type: 'button', 'data-prepare': turnId});
              const cancel = buttons.text('button', L.cancel, {type: 'button', 'data-cancel': turnId});
              prepare.addEventListener('click', event => { event.preventDefault?.(); prepareTurn(id, turnId); });
              cancel.addEventListener('click', event => { event.preventDefault?.(); cancelTurn(id, turnId); });
              buttons.add(prepare, cancel);
            }
            if (changed) freshView.refresh('explicit');
          }
          if (uuid(turn.answer_id) && turn.answer_id !== answerId) {
            answerId = turn.answer_id;
            const query = self.synthetic ? '?include_synthetic=yes' : '';
            links.add(leaveLink(links, L.answerLink, `/knowledge/answers/${answerId}${query}`, 'answer'));
          }
          if (answerId !== null) readResearch(answerId, self.synthetic, turn.state);
        },
        close() { freshView.close(); logPart.release(view); }};
    }

    function renderLog() {
      header.clear();
      header.add(...fieldLines(header, LOG, data, ['title', 'state', 'include_synthetic', 'created_at', 'last_activity_at', 'expires_at', 'turn_count', 'head']));
      if (data.include_synthetic === true) header.add(header.text('p', L.logSynthetic, {'data-synthetic-note': ''}));
      composer?.draft(data);
      const shown = turns(), seen = new Set(), nodes = [];
      for (const turn of shown) {
        const turnId = uuid(turn.turn_id) ? turn.turn_id : null;
        if (turnId === null || seen.has(turnId)) continue;
        seen.add(turnId);
        if (!turnViews.has(turnId)) turnViews.set(turnId, turnView(turnId));
        const item = turnViews.get(turnId);
        item.update(turn);
        nodes.push(item.node);
      }
      for (const [turnId, item] of [...turnViews]) if (!seen.has(turnId)) { item.close(); turnViews.delete(turnId); }
      logPart.mount.replaceChildren(...nodes);
      if (!nodes.length) logPart.mount.append(logPart.text('li', L.logEmpty, {'data-log-state': 'empty'}));
      more.clear();
      const cursor = data.next_cursor;
      if (typeof cursor === 'string' && /^\d{1,3}$/.test(cursor)) {
        const older = more.text('button', L.older, {type: 'button', 'data-log-older': ''});
        older.addEventListener('click', event => { event.preventDefault?.(); self.pages++; self.view.refresh('explicit'); });
        more.add(older);
      }
    }
    function deleteControls() {
      actions.clear();
      const box = actions.make('input', {type: 'checkbox', 'data-delete-confirm': ''});
      box.checked = false;
      const label = actions.make('label');
      label.append(box, actions.text('span', L.deleteConfirm));
      const button = actions.text('button', L.deleteButton, {type: 'button', 'data-delete': '', disabled: ''});
      box.addEventListener('change', () => { if (box.checked === true) button.removeAttribute('disabled'); else button.setAttribute('disabled', ''); });
      button.addEventListener('click', event => {
        event.preventDefault?.();
        if (box.checked !== true) return;
        let handle;
        try { handle = api.command(`/conversations/${id}/deletion`, {payload: {confirmed: true}}); } catch { return; }
        deliberate(status, handle, () => clearThread(id, 'deleted'));
      });
      actions.add(label, button);
    }

    function show(value) {
      data = plain(value) ? value : {};
      if (data.state === 'deleted' || data.state === 'expired') { clearThread(id, CLEARING[data.state]); return; }
      self.synthetic = data.include_synthetic === true;
      let entry = memory.get(id);
      if (!entry) {
        entry = {id, state: initialComposer(data.draft ?? null, data.head), timer: null, handles: new Map(), selection: null, scroll: null};
        memory.set(id, entry);
      } else dispatch(entry, {type: 'logLoaded', head: data.head, draft: data.draft, read: null});
      if (!shownOnce) { shownOnce = true; deleteControls(); }
      if (active !== entry) { active = entry; restore(entry); }
      renderLog();
      if (entry.scroll && entry.restoreLog) { logPart.mount.scrollTop = entry.scroll.log; entry.restoreLog = false; }
      schedulePoll();
    }
    self.view = freshness.open({key: `conversation:${id}`,
      read: async ({signal}) => {
        const first = await api.read(`/conversations/${id}`, {signal});
        lastError = first.kind === 'error' ? first.error : null;
        // A thread that is gone clears at once: after a source-free read, freshness keeps the last view on an error.
        if (Object.hasOwn(CLEARING, reasonOf(first) ?? '')) { clearThread(id, CLEARING[reasonOf(first)]); return first; }
        if (first.kind !== 'read' || !plain(first.data) || !Array.isArray(first.data.turns)) { if (first.kind === 'error') schedulePoll(); return first; }
        // Older pages (the "show older turns" action) read again with each revalidation, so every shown turn stays current.
        let all = first.data.turns, cursor = first.data.next_cursor;
        for (let page = 1; page < self.pages && typeof cursor === 'string' && /^\d{1,3}$/.test(cursor); page++) {
          const older = await api.read(`/conversations/${id}?before=${cursor}`, {signal});
          if (older.kind !== 'read' || !plain(older.data) || !Array.isArray(older.data.turns)) break;
          all = [...older.data.turns, ...all];
          cursor = older.data.next_cursor;
        }
        return {...first, data: {...first.data, turns: all, next_cursor: cursor}};
      },
      show,
      withhold: outcome => {
        if (['closed', 'navigation', 'invalidated'].includes(outcome.reason) || self.cleared) return;
        if (outcome.reason === UNAVAILABLE && !('error' in outcome)) {
          if (!shownOnce) { header.clear(); header.add(header.text('p', L.loading, {'data-conversation-state': 'loading'})); }
          return;
        }
        const reason = lastError?.reason ?? null;
        if (Object.hasOwn(CLEARING, reason ?? '')) { clearThread(id, CLEARING[reason]); return; }
        header.clear();
        if (reason === STORAGE_OFF) header.add(header.text('p', L.storageOff, {'data-conversation-state': 'storage-off'}));
        else if (outcome.error === ERROR.NOT_FOUND || outcome.error === ERROR.INVALID_REQUEST) {
          header.add(header.text('p', L.notFound, {'data-conversation-state': 'not-found'}), ...errorNodes(header, lastError).slice(1));
        } else header.add(...errorNodes(header, lastError ?? {code: outcome.error}));
      }});
    self.view.refresh('explicit');
    return self;
  }

  /** Put the remembered text, caret and scroll of `entry` back into the composer. */
  function restore(entry) {
    if (!composer) return;
    composer.reset();
    syncComposer();
    if (entry.selection) { composer.box.selectionStart = entry.selection[0]; composer.box.selectionEnd = entry.selection[1]; }
    if (entry.scroll) { composer.box.scrollTop = entry.scroll.box; entry.restoreLog = true; }
  }
  /** Close the open thread: save its changed text at once and keep its composer state, caret and scroll in memory. */
  function leaveThread() {
    if (!thread) return;
    const entry = memory.get(thread.id);
    if (entry && composer && entry === active) {
      entry.selection = [composer.box.selectionStart ?? 0, composer.box.selectionEnd ?? 0];
      const log = main.mount.querySelector?.('[data-conversation-log]');
      entry.scroll = {box: composer.box.scrollTop ?? 0, log: log?.scrollTop ?? 0};
      dispatch(entry, {type: 'threadLeave'});
    }
    active = null;
    thread.close();
    thread = null;
    syncComposer();
  }
  /** A deleted, expired or missing thread: clear the log, the composer and the sources, and show the text of that state. */
  function clearThread(id, kind) {
    const entry = memory.get(id);
    if (entry?.timer !== null && entry?.timer !== undefined) timers.clear(entry.timer);
    memory.delete(id);
    if (thread?.id !== id) return;
    thread.cleared = true;
    if (active === entry) active = null;
    thread.close();
    thread = null;
    main.clear();
    main.add(main.text('p', CLEARED_TEXT[kind] ?? L.notFound, {'data-conversation-state': kind}));
    rail?.refresh();
  }
  function showPrompt() { main.clear(); main.add(main.text('p', L.select, {'data-conversation-state': 'select'})); }
  /** Open the thread `id` (a canonical UUID) and put its path in the URL. */
  function select(id) {
    if (closed || thread?.id === id) return;
    leaveThread();
    main.clear();
    thread = openThread(id);
    const path = `/knowledge/conversations/${id}`;
    if (location.pathname !== path) history.pushState(null, '', path);
  }

  // ----- the standalone answer (CR4) -----
  function openAnswer(id, synthetic) {
    const part = ui.part('section', {'data-conversation-answer': id});
    const body = part.part('div', {'data-answer-body': ''});
    const study = part.part('section', {'data-answer-research': ''});
    const links = part.part('nav', {'data-answer-links': ''});
    ui.add(ui.text('h2', L.answerPage), part.mount);
    part.add(body.mount, links.mount, study.mount);
    let lastError = null;
    const readResearch = researchView(study);
    const view = freshness.open({key: `answer:${id}`,
      read: async ({signal}) => {
        const response = await api.read(`/answers/${id}?synthetic=${synthetic}`, {signal});
        lastError = response.kind === 'error' ? response.error : null;
        return response;
      },
      show: value => {
        body.clear();
        links.clear();
        body.add(...renderAnswer(body, ANSWER, value));
        const turn = plain(value) && plain(value.turn) ? value.turn : null;
        if (turn && uuid(turn.conversation_id)) links.add(leaveLink(links, L.conversationLink, `/knowledge/conversations/${turn.conversation_id}`, 'conversation'));
        links.add(leaveLink(links, L.questionsLink, '/knowledge/questions', 'questions'));
        readResearch(id, synthetic, value?.status, value?.usable);
      },
      withhold: outcome => {
        body.clear();
        if (outcome.reason === 'closed') return;
        if (outcome.reason === UNAVAILABLE && !('error' in outcome)) { body.add(body.text('p', L.loading, {'data-conversation-state': 'loading'})); return; }
        if (outcome.reason === UNAVAILABLE && (outcome.error === ERROR.NOT_FOUND || outcome.error === ERROR.INVALID_REQUEST)) {
          body.add(body.text('p', L.notFound, {'data-conversation-state': 'not-found'}), ...errorNodes(body, lastError ?? {}).slice(1));
        } else if (outcome.reason === UNAVAILABLE) body.add(...errorNodes(body, lastError ?? {code: outcome.error}));
        else body.add(body.text('p', L.sourcesUnavailable, {'data-conversation-state': 'withheld'}));
      }});
    view.refresh('explicit');
    return {close() { view.close(); }, get view() { return view; }};
  }

  const selected = readMount(mount);
  mount.setAttribute('data-conversations-mode', selected.view);
  let answer = null;
  if (selected.view === 'invalid' || selected.id === 'invalid') ui.add(ui.text('p', L.notFound, {'data-conversation-state': 'not-found'}));
  else if (selected.view === 'answer') answer = openAnswer(selected.id, selected.synthetic);
  else {
    const side = ui.part('aside', {'data-conversation-side': ''});
    main = ui.part('section', {'data-conversation-main': ''});
    composer = buildComposer();
    ui.add(side.mount, main.mount);
    rail = openRail(side);
    if (selected.view === 'conversation') { thread = openThread(selected.id); } else showPrompt();
    syncComposer();
    // Leave-saves (S15-G20): a page hide, a hidden tab and a click on a link that leaves the screen save a changed text at once.
    listen(events, 'pagehide', pageLeave);
    listen(document, 'visibilitychange', () => { if (document.visibilityState === 'hidden') pageLeave(); });
    for (const anchor of document.querySelectorAll('a')) listen(anchor, 'click', pageLeave);
    listen(events, 'popstate', () => route());
  }
  /** Follow a URL path change in the rail views (a rail link or the browser history). A query change needs no work here. */
  function route() {
    if (closed || !main) return;
    const next = threadOfPath(location.pathname);
    if (next === undefined || next === (thread?.id ?? null)) return;
    if (next === null || next === 'invalid') {
      leaveThread();
      if (next === null) showPrompt();
      else { main.clear(); main.add(main.text('p', L.notFound, {'data-conversation-state': 'not-found'})); }
      return;
    }
    select(next);
  }
  return Object.freeze({
    route,
    get thread() { return thread; },
    get composer() { return active?.state ?? null; },
    /** Close the screen: send the leave-save of a changed text first (`keepalive`), then dispose every view, timer and listener. */
    close() {
      if (closed) return;
      pageLeave();
      closed = true;
      for (const cleanup of cleanups) cleanup();
      for (const entry of memory.values()) if (entry.timer !== null) timers.clear(entry.timer);
      thread?.close();
      thread = null;
      rail?.close();
      answer?.close();
    },
  });
}
