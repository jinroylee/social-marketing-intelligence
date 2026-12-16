import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {createApi} from '../../src/smi_review/static/client/api.mjs';
import {createFreshness} from '../../src/smi_review/static/client/freshness.mjs';
import {createI18n, applyLocale} from '../../src/smi_review/static/client/i18n.mjs';
import {CONVERSATION_DISPLAY, CONVERSATION_MISSING_STATE_TEXT, CONVERSATION_MISSING_TEXT, CONVERSATION_REASON_TEXT, CONVERSATION_SOURCE_FIELD_TEXT,
  CONVERSATION_TURN_STATE_TEXT, CONVERSATION_DRAFT_STATE_TEXT, CONVERSATION_STATE_TEXT, CONVERSATION_DISPOSITION_TEXT, CONVERSATION_QUESTION_STATE_TEXT,
  CONVERSATION_ANSWER_REASON_TEXT, catalogs, conversationDisplay} from '../../src/smi_review/static/client/catalogs.mjs';
import {BLANK_CODE_POINTS} from '../../src/smi_review/static/client/composer.mjs';
import {POLL_MS, mountConversations, readMount, threadOfPath} from '../../src/smi_review/static/client/conversations.mjs';
import {mountWorkspace, readTurn} from '../../src/smi_review/static/client/workspace.mjs';
import {BASE, clock} from './fixtures.mjs';
import {createDocument, location} from './dom.mjs';
import {A, A2, C, C2, J, P, SU, T1, T2, TK, answer, draft, enrichments, finding, item, list, log, member, page, receipt, sources, turn,
  STATES} from './conversation-values.mjs';

const ORIGIN = 'http://127.0.0.1:1';
const CORRELATION = '12345678-1234-1234-1234-123456789abc';
const STATUS = {not_found: 404, invalid_request: 400, conflict: 409, configuration_required: 503, unavailable: 503};
const NEXT = {'same-read': 'retry-read', 'exact-local-resume': 'resume-local', 'new-human-request': 'new-request', 'configuration-required': 'configure',
  'unknown-external-response': 'inspect'};
const UPPER = 'C0000000-0000-4000-8000-000000000001';
const base = () => ({api_version: 1, correlation_id: CORRELATION, allowed_actions: [], checked_at: new Date(BASE).toISOString()});
const read = data => ({...base(), kind: 'read', data, content_state: 'source_free', frontier: null, display_valid_until: null});
let now = () => BASE;
/** A governed read checked at the current fake wall time (a fresh 30 s lease). */
const governed = data => () => ({...base(), kind: 'read', data, content_state: 'governed', frontier: {knowledge: 'opaque-k'},
  checked_at: new Date(now()).toISOString(), display_valid_until: new Date(now() + 30_000).toISOString()});
const readError = (code, reason = null, retry = 'same-read') => ({...base(), kind: 'error', data: {}, content_state: 'source_free', frontier: null,
  display_valid_until: null, error: {code, phase: 'read', retry_kind: retry, next_action: NEXT[retry], reason}});
const receiptOf = value => (path, body) => ({...base(), kind: 'command', request_id: body.request_id, data: value, receipt: value,
  content_state: 'source_free', frontier: null, display_valid_until: null});
const commandError = (code, reason, retry = 'new-human-request') => (path, body) => ({...base(), kind: 'error', request_id: body.request_id, data: {},
  content_state: 'source_free', frontier: null, display_valid_until: null, error: {code, phase: 'command', retry_kind: retry, next_action: NEXT[retry], reason}});
const held = () => new Promise(() => {});

const settleWith = inFlight => async () => {
  for (let quiet = 0; quiet < 6;) {
    await new Promise(resolve => setImmediate(resolve));
    quiet = inFlight() === 0 ? quiet + 1 : 0;
  }
};

/** The reads of an open thread C with turn T1 (complete, governed CR3) and its AR3 status. */
const threadRoutes = (changes = {}) => ({'/conversations': read(list([item(), item({conversation_id: C2, title: 'Second thread'})])),
  [`/conversations/${C}`]: read(log()), [`/conversation-turns/${T1}`]: governed(sources()),
  [`/answers/${A}/enrichments?synthetic=false`]: read(enrichments()), ...changes});

/** Mount the conversation screen and the shared inspector. `routes` maps `path?query` (GET) or `POST path` to a response, a list
 * (one per call, the last one repeats) or a function `(path, body)`, which may return a promise. */
function setup({view = 'conversation', id = C, synthetic = false, search = '', routes = threadRoutes(), locale = 'en', links = ['/tasks']} = {}) {
  const document = createDocument(['data-conversations', 'data-workspace-detail', 'data-evidence-inspector', 'data-inspector-empty']);
  for (const href of links) {
    const anchor = document.createElement('a');
    anchor.setAttribute('href', href);
    anchor.setAttribute('data-navigation', href);
    document.body.append(anchor);
  }
  const root = document.querySelector('[data-conversations]');
  root.setAttribute('data-conversations-view', view);
  const attribute = {conversation: 'data-conversation-id', answer: 'data-answer-id'}[view];
  if (attribute && id !== null) root.setAttribute(attribute, id);
  if (synthetic) root.setAttribute('data-include-synthetic', 'true');
  const pagePath = {questions: '/knowledge/questions', conversation: `/knowledge/conversations/${id}`, answer: `/knowledge/answers/${id}`}[view] ?? '/knowledge/questions';
  const time = clock(), events = new EventTarget(), place = location(`${ORIGIN}${pagePath}${search}`);
  now = time.wall;
  const translator = createI18n(undefined, locale), calls = [];
  const queues = Object.fromEntries(Object.entries(routes).map(([key, value]) => [key, Array.isArray(value) ? [...value] : [value]]));
  let inFlight = 0;
  const fetch = async (url, init) => {
    inFlight++;
    try {
      const target = new URL(url);
      const path = target.pathname.slice('/api/v1'.length) + target.search;
      const body = init.method === 'POST' ? JSON.parse(init.body) : null;
      const key = init.method === 'POST' ? `POST ${path}` : path;
      calls.push({method: init.method, path, body, keepalive: init.keepalive, at: time.mono()});
      const queue = queues[key];
      let next = !queue ? readError('not_found') : queue.length > 1 ? queue.shift() : queue[0];
      if (typeof next === 'function') next = next(path, body);
      if (next instanceof Promise) { inFlight--; try { next = await next; } finally { inFlight++; } }
      const status = next.kind === 'error' ? STATUS[next.error.code] ?? 503 : 200;
      return new Response(JSON.stringify(next), {status, headers: {'content-type': 'application/json'}});
    } finally { inFlight--; }
  };
  const api = createApi({origin: ORIGIN, fetch, csrf: () => 'csrf-token'});
  const freshness = createFreshness({clock: time, timers: time, events});
  const screens = [];
  const history = {get state() { return place.history.state; },
    pushState(...values) { place.history.pushState(...values); for (const screen of screens) screen.route(); },
    replaceState(...values) { place.history.replaceState(...values); }};
  const options = {document, api, translator, freshness, location: place, history, events, timers: time};
  const workspace = mountWorkspace(options), screen = mountConversations(options);
  screens.push(workspace, screen);
  // The element stub matches one attribute selector; a space separates the selectors of nested elements.
  const one = selector => selector.split(' ').reduce((node, part) => node?.querySelector(part) ?? null, root);
  const all = selector => {
    const parts = selector.split(' '), last = parts.pop();
    const scope = parts.length ? one(parts.join(' ')) : root;
    return scope ? scope.querySelectorAll(last) : [];
  };
  const fire = (node, type, fields = {}) => { const event = new Event(type, {cancelable: true}); Object.assign(event, fields); node.dispatchEvent(event); return event; };
  const box = () => one('[data-composer-input]');
  return {document, root, inspector: document.querySelector('[data-evidence-inspector]'), time, place, translator, calls, events, workspace,
    screen, one, fire, box, all, text: selector => one(selector)?.textContent ?? null,
    click: node => fire(node, 'click'),
    type(text) { box().value = text; fire(box(), 'input'); },
    enter(fields = {}) { return fire(box(), 'keydown', {key: 'Enter', shiftKey: false, isComposing: false, keyCode: 13, ...fields}); },
    gets: path => calls.filter(call => call.method === 'GET' && (path === undefined || call.path === path)),
    posts: path => calls.filter(call => call.method === 'POST' && (path === undefined || call.path === path)),
    settle: settleWith(() => inFlight)};
}

const t = (locale, key, values) => createI18n(undefined, locale).t(key, values);
const words = value => value.split(/[^A-Za-z0-9_-]+/).filter(Boolean);
const missing = (path, body) => readError('not_found', 'conversation_not_found');

test('mount contract: views, IDs and thread paths', () => {
  const node = attributes => ({getAttribute: name => attributes[name] ?? null});
  assert.deepEqual(readMount(node({'data-conversations-view': 'questions'})), {view: 'questions', id: null, synthetic: false});
  assert.deepEqual(readMount(node({'data-conversations-view': 'conversation', 'data-conversation-id': C})), {view: 'conversation', id: C, synthetic: false});
  assert.deepEqual(readMount(node({'data-conversations-view': 'answer', 'data-answer-id': A, 'data-include-synthetic': 'true'})),
    {view: 'answer', id: A, synthetic: true});
  assert.equal(readMount(node({'data-conversations-view': 'conversation', 'data-conversation-id': UPPER})).id, 'invalid');
  assert.equal(readMount(node({'data-conversations-view': 'other'})).view, 'invalid');
  assert.equal(threadOfPath('/knowledge/questions'), null);
  assert.equal(threadOfPath(`/knowledge/conversations/${C}`), C);
  assert.equal(threadOfPath(`/knowledge/conversations/${UPPER}`), 'invalid');
  assert.equal(threadOfPath('/tasks'), undefined);
  assert.equal(readTurn(`?turn=${T1}`), T1);
  assert.equal(readTurn('?turn=x'), 'invalid');
  assert.equal(readTurn(''), null);
});

test('not found: a malformed ID or view sends no request', async () => {
  for (const options of [{id: UPPER}, {view: 'other'}, {view: 'answer', id: 'x'}]) {
    const s = setup({...options, routes: {}});
    await s.settle();
    assert.equal(s.calls.length, 0, JSON.stringify(options));
    assert.equal(s.text('[data-conversation-state="not-found"]'), catalogs.en['conversation.notFound']);
  }
});

// ----- the display schema (AC13) -----

/** The code leaves of a CONVERSATION_DISPLAY kind: `{path, form, maps}`; a list item is index 0. A finding value object is checked by S14. */
function codeLeaves(kind, path = []) {
  switch (kind.kind) {
    case 'code': return [{path, form: 'value', maps: kind.maps}];
    case 'actor': return [{path, form: 'actor', maps: kind.code.maps}];
    case 'missing': return [{path, form: 'missing', kind}];
    case 'record': return Object.entries(kind.fields).flatMap(([key, field]) => codeLeaves(field, [...path, key]));
    case 'list': return codeLeaves(kind.item, [...path, 0]);
    default: return [];
  }
}
/** The literal code leaves of CONVERSATION_DISPLAY (S15 E38): a new code leaf must be added here and to the walk. */
const E38_LEAVES = ['item.draft_state', 'log.state', 'log.draft.state', 'log.turns.0.state', 'sources.state', 'sources.context.members.0.disposition',
  'sources.context.members.0.reason', 'sources.answer.status', 'sources.answer.reason', 'sources.answer.limitation', 'sources.answer.limits.0',
  'sources.answer.findings.0.kind', 'sources.answer.findings.0.freshness.state', 'sources.answer.findings.0.freshness.reason',
  'sources.answer.findings.0.freshness.basis', 'sources.answer.withheld_reason', 'sources.answer.missing_information.0', 'sources.answer.answer_basis',
  'sources.answer.requested_by', 'answer.status', 'answer.reason', 'answer.limitation', 'answer.limits.0', 'answer.findings.0.kind',
  'answer.findings.0.freshness.state', 'answer.findings.0.freshness.reason', 'answer.findings.0.freshness.basis', 'answer.withheld_reason',
  'answer.missing_information.0', 'answer.answer_basis', 'answer.requested_by', 'answer.question_state', 'receipt.status', 'receipt.state', 'error.reason'];
const SCHEMA = Object.entries(CONVERSATION_DISPLAY).flatMap(([root, kind]) => codeLeaves(kind).map(leaf => ({...leaf, root, name: `${root}.${leaf.path.join('.')}`})));
const METRICS = ['views', 'likes', 'comments', 'shares', 'play_count', 'digg_count', 'comment_count', 'collect_count'];
/** The values of a leaf: each code of its maps; for missing information each fixed code, declared field and field state. */
function leafValues(leaf) {
  if (leaf.form !== 'missing') return [...new Set(leaf.maps.flatMap(map => Object.keys(map)))];
  const fields = Object.keys(CONVERSATION_SOURCE_FIELD_TEXT), states = Object.keys(CONVERSATION_MISSING_STATE_TEXT);
  return [...Object.keys(CONVERSATION_MISSING_TEXT), ...fields, ...fields.flatMap(field => states.map(state => `${field}:${state}`)),
    ...METRICS.map(metric => `metric:${metric}:not_returned`), 'metric:bright_dynamic:unavailable', 'nickname_other:removed'];
}
/** The catalog text that a leaf value must show. */
function expectedText(leaf, value, translator) {
  const unknown = translator.t('conversation.value.unknown');
  if (leaf.form !== 'missing') {
    const map = leaf.maps.find(item => Object.hasOwn(item, value));
    return map ? map[value](translator) : unknown;
  }
  if (Object.hasOwn(CONVERSATION_MISSING_TEXT, value)) return CONVERSATION_MISSING_TEXT[value](translator);
  if (Object.hasOwn(CONVERSATION_SOURCE_FIELD_TEXT, value)) return translator.t('conversation.missing.declared', {field: CONVERSATION_SOURCE_FIELD_TEXT[value](translator)});
  const at = value.lastIndexOf(':'), name = value.slice(0, at), state = value.slice(at + 1);
  if (at <= 0 || !Object.hasOwn(CONVERSATION_MISSING_STATE_TEXT, state)) return unknown;
  const metric = name.startsWith('metric:') ? name.slice('metric:'.length) : null;
  const field = Object.hasOwn(CONVERSATION_SOURCE_FIELD_TEXT, name) ? CONVERSATION_SOURCE_FIELD_TEXT[name](translator)
    : metric !== null && Object.hasOwn(CONVERSATION_SOURCE_FIELD_TEXT, metric)
      ? translator.t('conversation.missing.metric', {field: CONVERSATION_SOURCE_FIELD_TEXT[metric](translator)})
      : translator.t('conversation.missing.otherField');
  return translator.t('conversation.missing.field', {field, state: CONVERSATION_MISSING_STATE_TEXT[state](translator)});
}
/** A copy of `value` with `code` at the leaf: as the value, or as the kind of an actor. */
function withLeaf(value, leaf, code) {
  const copy = structuredClone(value);
  let node = copy;
  for (let index = 0; index < leaf.path.length - 1; index++) node = node[leaf.path[index]];
  node[leaf.path.at(-1)] = leaf.form === 'actor' ? {actor_id: 'walk-actor', kind: code} : code;
  return copy;
}
const BASES = {item: item(), log: log(), sources: sources(), answer: page(), receipt: receipt({status: 'saved'}), error: {reason: 'conversation_turn_preparing'}};
/** Mount the screen that shows the root `root` with `value`, and settle it. */
async function screenFor(root, value, locale) {
  let s;
  if (root === 'item') s = setup({view: 'questions', locale, routes: {'/conversations': read(list([value]))}});
  else if (root === 'log') s = setup({locale, routes: threadRoutes({[`/conversations/${C}`]: read(value)})});
  else if (root === 'sources') s = setup({locale, routes: threadRoutes({[`/conversation-turns/${T1}`]: governed(value)})});
  else if (root === 'answer') s = setup({view: 'answer', id: A, locale, routes: {[`/answers/${A}?synthetic=false`]: governed(value),
    [`/answers/${A}/enrichments?synthetic=false`]: read(enrichments())}});
  else if (root === 'error') s = setup({view: 'questions', locale, routes: {'/conversations': readError('conflict', value.reason, 'new-human-request')}});
  else if (root === 'receipt') {
    s = setup({locale, routes: threadRoutes({[`POST /conversations/${C}/turns`]: receiptOf(value), [`POST /conversation-turns/${T1}/answer`]: held})});
    await s.settle();
    s.type('A question');
    s.click(s.one('[data-composer-send]'));
  } else throw new Error(root);
  await s.settle();
  return s;
}
/** The words of every own text of the document; the text `shown` is left out, because a catalog text can hold a code as a word. */
const tokens = (document, shown = null) => new Set(document.elements().flatMap(node => words(shown ? node.ownText.replaceAll(shown, ' ') : node.ownText)));
/** Leaf values that the screen shows as a state of the whole thread, not as a line (AC7: a thread that is gone, storage off). */
const THREAD_STATE = {'log.state': {deleted: 'conversation.cleared.deleted', expired: 'conversation.cleared.expired'},
  'error.reason': {conversation_deleted: null, conversation_expired: null, conversation_not_found: null,
    conversation_persistence_disabled: 'conversation.storageOff'}};

test('E38: every code of every leaf renders through the catalog in EN and KO; visited leaves equal the CONVERSATION_DISPLAY leaves', async t => {
  assert.deepEqual(SCHEMA.map(leaf => leaf.name).sort(), [...E38_LEAVES].sort());
  assert.ok(SCHEMA.length > 0);
  const visited = new Set();
  let renders = 0;
  for (const locale of ['en', 'ko']) {
    const baselines = {};
    for (const root of Object.keys(BASES)) baselines[root] = tokens((await screenFor(root, BASES[root], locale)).document);
    for (const leaf of SCHEMA) {
      for (const value of [...leafValues(leaf), 'zzz']) {
        const s = await screenFor(leaf.root, withLeaf(BASES[leaf.root], leaf, value), locale);
        renders++;
        const where = `${leaf.name}=${value} (${locale})`;
        const special = THREAD_STATE[leaf.name]?.[value];
        if (special !== undefined) {
          // The rail shows the reason line with the error (CR1 is not a thread); a gone thread and storage off show their own text.
          const text = special === null ? expectedText(leaf, value, s.translator) : s.translator.t(special);
          assert.ok(s.document.elements().some(node => node.textContent.includes(text)), where);
          continue;
        }
        const expected = expectedText(leaf, value, s.translator);
        assert.ok(expected && expected !== value, where);
        const shown = s.document.elements().filter(node => (node.getAttribute('data-value') ?? '').split(' ').includes(value));
        assert.ok(shown.some(node => node.textContent.includes(expected)), `${where}: ${shown.map(node => node.textContent).join(' | ')}`);
        const added = [...tokens(s.document, expected)].filter(token => !baselines[leaf.root].has(token));
        assert.ok(!added.includes(value), `${where}: raw code shown`);
      }
      visited.add(leaf.name);
    }
  }
  assert.deepEqual([...visited].sort(), [...E38_LEAVES].sort());
  t.diagnostic(`CONVERSATION_DISPLAY walk: ${visited.size} code leaves, ${renders} renders in EN and KO`);
});

/** Every code of every map of CONVERSATION_DISPLAY, and the parts of each missing-information code. */
const CODE_UNION = new Set(SCHEMA.flatMap(leaf => leaf.form === 'missing'
  ? [...Object.keys(CONVERSATION_MISSING_TEXT), ...Object.keys(CONVERSATION_SOURCE_FIELD_TEXT), ...Object.keys(CONVERSATION_MISSING_STATE_TEXT)]
  : leafValues(leaf)));
/** Codes that are also ordinary words of a catalog text (case-sensitive). Each reason names a catalog text that holds the word. */
const CODE_WORDS = new Map([
  ['unknown', 'EN inspector.state.empty "... Its criteria stay unknown." (shared inspector text)'],
  ['failed', 'EN task.code.provider_snapshot_failed "The provider snapshot failed." (a shared failure code)'],
  ['interpretation', 'EN task.code.interpretation_selection_limit "The interpretation selection limit was reached." (a shared failure code)'],
  ['saved', 'EN error.conflict "The saved version changed. ..." (shared error text)'],
  ['accepted', 'EN error.invalidRequest "The request could not be accepted. ..." (shared error text)'],
  ['profile', 'EN S14 texts use "profile" as a word; the source field `profile` shows "Account page"'],
  ['complete', 'EN conversation.answer.basisNote "... a verified or full answer" family: "complete" is an ordinary word of shared texts'],
  ['empty', 'EN texts use "empty" as a word (conversation.draft.expired "The composer starts empty.")'],
  ['active', 'EN shared texts use "active" as a word'],
  ['removed', 'EN shared texts use "removed" as a word'],
  ['partial', 'EN shared texts use "partial" as a word'],
  ['unavailable', 'EN shared texts use "unavailable" as a word'],
  ['created', 'EN shared texts use "created" as a word'],
  ['included', 'EN shared texts use "included" as a word'],
  ['handle', 'EN shared texts use "handle" as a word'],
  ['caption', 'EN shared texts use "caption" as a word'],
  ['human', 'EN shared texts use "human" as a word (actor kind `human`)'],
  ['automation', 'EN shared texts use "automation" as a word (actor kind `automation`)'],
  ['fresh', 'EN shared texts use "fresh" as a word'],
  ['stale', 'EN shared texts use "stale" as a word'],
  ['blocked', 'EN shared texts use "blocked" as a word'],
  ['succeeded', 'EN shared texts use "succeeded" as a word'],
  ['incomplete', 'EN shared texts use "incomplete" as a word'],
  ['prepared', 'EN shared texts use "prepared" as a word'],
]);
const codeTokens = document => document.elements()
  .flatMap(node => words(node.ownText).filter(token => CODE_UNION.has(token) && !CODE_WORDS.has(token)).map(token => `${token} in "${node.ownText}"`));

test('E38: no code token shows in any element text, and no catalog text equals its code', async () => {
  const catalogWords = new Set(['en', 'ko'].flatMap(locale => Object.values(catalogs[locale]).flatMap(words)));
  // Each CODE_WORDS entry is a code and an ordinary word of some catalog text; a stale entry fails.
  assert.deepEqual([...CODE_WORDS.keys()].filter(word => !catalogWords.has(word) || !CODE_UNION.has(word)), []);
  const named = [];
  for (const locale of ['en', 'ko']) {
    const translator = createI18n(undefined, locale);
    for (const leaf of SCHEMA) {
      for (const value of leafValues(leaf)) {
        const shown = expectedText(leaf, value, translator);
        if (shown === value || words(shown).includes(value) && !CODE_WORDS.has(value)) named.push(`${locale}: ${leaf.name} ${value} -> ${shown}`);
      }
    }
  }
  assert.deepEqual(named, []);
  for (const locale of ['en', 'ko']) {
    for (const root of Object.keys(BASES)) {
      assert.deepEqual(codeTokens((await screenFor(root, BASES[root], locale)).document), [], `${root} (${locale})`);
      for (const leaf of SCHEMA.filter(item => item.root === root)) {
        for (const value of leafValues(leaf).slice(0, 40)) {
          const s = await screenFor(root, withLeaf(BASES[root], leaf, value), locale);
          assert.deepEqual(codeTokens(s.document), [], `${leaf.name}=${value} (${locale})`);
        }
      }
    }
  }
});

test('E38: null, the unreadable value, a wrong type and an unknown code at each leaf give the value texts, never a raw value', async () => {
  for (const locale of ['en', 'ko']) {
    const translator = createI18n(undefined, locale);
    const none = translator.t('conversation.value.none'), unreadable = translator.t('conversation.value.unreadable');
    const unknown = translator.t('conversation.value.unknown');
    for (const leaf of SCHEMA) {
      const kind = leaf.form === 'missing' ? leaf.kind : {kind: 'code', maps: leaf.maps};
      assert.equal(conversationDisplay(kind, null).text(translator), none, leaf.name);
      assert.equal(conversationDisplay(kind, undefined).text(translator), none);
      assert.equal(conversationDisplay(kind, {state: 'unreadable', code: 'k1_value_unreadable'}).text(translator), unreadable);
      assert.equal(conversationDisplay(kind, 4242).text(translator), unreadable);
      assert.equal(conversationDisplay(kind, []).text(translator), unreadable);
      assert.equal(conversationDisplay(kind, 'zzz').text(translator), unknown);
      assert.deepEqual(conversationDisplay(kind, 'zzz').codes, ['zzz']);
    }
    for (const root of ['item', 'log', 'sources', 'answer']) {
      for (const leaf of SCHEMA.filter(item => item.root === root && !THREAD_STATE[item.name])) {
        for (const [value, text] of [[null, none], [{state: 'unreadable', code: 'k1_value_unreadable'}, unreadable], [4242, unreadable], ['zzz', unknown]]) {
          const s = await screenFor(root, withLeaf(BASES[root], leaf, value), locale);
          const where = `${leaf.name}=${JSON.stringify(value)} (${locale})`;
          const keys = leaf.path.filter(key => typeof key === 'string');
          const lines = s.document.elements().filter(node => keys.includes(node.getAttribute('data-field')));
          assert.ok(lines.some(node => node.textContent.includes(text)), `${where}: ${lines.map(node => node.textContent).join(' | ')}`);
          const all = s.document.elements().map(node => node.ownText).join('\n');
          for (const raw of ['4242', 'zzz', 'k1_value_unreadable', '{', '"state"', 'null', 'undefined']) assert.ok(!all.includes(raw), `${where}: ${raw}`);
        }
      }
    }
  }
});

test('E35: unknown codes show the fallback text and no code token', async () => {
  for (const locale of ['en', 'ko']) {
    const unknown = t(locale, 'conversation.value.unknown');
    const s = await screenFor('log', log({draft: draft({state: []}), turns: [turn({state: 'future_state'})]}), locale);
    assert.ok(s.one('[data-turn-state="future_state"]').textContent.includes(unknown));
    assert.ok(s.one('[data-composer-draft]').textContent.includes(t(locale, 'conversation.value.unreadable')));
    const sourcesScreen = await screenFor('sources', sources({answer: answer({reason: 'future_reason', missing_information: ['future_unknown']})}), locale);
    for (const [field, code] of [['reason', 'future_reason'], ['missing_information', 'future_unknown']]) {
      const line = sourcesScreen.all(`[data-field="${field}"]`).find(node => node.getAttribute('data-value') === code);
      assert.ok(line.textContent.includes(unknown), field);
    }
    const error = await screenFor('error', {reason: 'conversation_future_code'}, locale);
    assert.ok(error.one('[data-conversation-reason]').textContent.includes(unknown));
    for (const screen of [s, sourcesScreen, error]) {
      const all = screen.document.elements().map(node => node.ownText).join('\n');
      for (const raw of ['future_state', 'future_reason', 'future_unknown', 'conversation_future_code', '[]']) assert.ok(!all.includes(raw), raw);
    }
  }
});

/** A Python tuple of string constants, resolved through `codes.py` names (`k1.NAME`). */
const tupleOf = (source, name, constants = {}) => {
  const match = source.match(new RegExp(`^${name}(?:: [^=]+)? = \\(([^)]*)\\)`, 'm'));
  if (!match) return null;
  return [...match[1].matchAll(/'([^']+)'|k1\.([A-Z_]+)/g)].map(item => item[1] ?? constants[item[2]]);
};
const optionalSource = async path => { try { return await readFile(new URL(`../../${path}`, import.meta.url), 'utf8'); } catch { return null; } };
/** The contract order of the K1 reasons (S15 contract, K1 errors). */
const K1_REASONS = ['conversation_not_found', 'conversation_turn_not_found', 'knowledge_answer_not_found', 'conversation_request_conflict',
  'conversation_head_conflict', 'conversation_draft_conflict', 'conversation_deleted', 'conversation_expired', 'conversation_turn_limit_reached',
  'conversation_turn_cancelled', 'conversation_turn_preparing', 'conversation_state_unreadable', 'invalid_conversation_request',
  'invalid_conversation_input', 'invalid_conversation_title', 'invalid_conversation_draft', 'invalid_conversation_head', 'invalid_conversation_cursor',
  'deletion_confirmation_required', 'synthetic_evidence_excluded', 'conversation_persistence_disabled', 'human_action_required'];

test('K1_REASONS: CONVERSATION_REASON_TEXT has the 22 reasons in contract order, equal to the server list when it exists', async () => {
  assert.equal(K1_REASONS.length, 22);
  assert.deepEqual(Object.keys(CONVERSATION_REASON_TEXT), K1_REASONS);
  const codes = await optionalSource('src/smi_assistant/conversations/codes.py');
  const reads = await optionalSource('src/smi_review/conversation_reads.py');
  if (codes && reads) {
    const constants = Object.fromEntries([...codes.matchAll(/^([A-Z_]+) = '([^']+)'$/gm)].map(match => [match[1], match[2]]));
    const groups = (reads.match(/^K1_REASONS = \(([^)]*)\)$/m)?.[1] ?? '').split(',').map(part => part.trim().replace(/^\*/, '')).filter(Boolean);
    const parsed = groups.flatMap(name => tupleOf(reads, name, constants) ?? []);
    assert.deepEqual(parsed, K1_REASONS);
  }
  const model = await optionalSource('src/smi_assistant/conversations/model.py');
  if (model) {
    for (const [name, map] of [['TURN_STATES', CONVERSATION_TURN_STATE_TEXT], ['CONVERSATION_STATES', CONVERSATION_STATE_TEXT],
      ['DRAFT_STATES', CONVERSATION_DRAFT_STATE_TEXT], ['DISPOSITIONS', CONVERSATION_DISPOSITION_TEXT], ['QUESTION_STATES', CONVERSATION_QUESTION_STATE_TEXT]]) {
      const values = tupleOf(model, name);
      if (values) assert.deepEqual(Object.keys(map).sort(), [...values].sort(), name);
    }
  }
  for (const locale of ['en', 'ko']) for (const reason of K1_REASONS) assert.ok(t(locale, `conversation.reason.${reason}`));
});

test('E97: the JavaScript BLANK_CODE_POINTS equal the Python list when it exists', async () => {
  const model = await optionalSource('src/smi_assistant/conversations/model.py');
  const python = model?.match(/^BLANK_RANGES[^=]*= \(([\s\S]*?)\)\)$/m);
  if (!python) return;
  const ranges = [...python[1].matchAll(/\(0x([0-9A-Fa-f]+), 0x([0-9A-Fa-f]+)/g)].map(match => [parseInt(match[1], 16), parseInt(match[2], 16)]);
  const points = new Set(ranges.flatMap(([start, end]) => Array.from({length: end - start + 1}, (_, index) => start + index)));
  const ours = new Set(BLANK_CODE_POINTS.flatMap(([start, end]) => Array.from({length: end - start + 1}, (_, index) => start + index)));
  assert.deepEqual([...ours].sort((a, b) => a - b), [...points].sort((a, b) => a - b));
});

test('E61: the stubs have the wire keys of the build plan and a non-null value at every coded field, one stub per state', () => {
  const coded = {item: ['draft_state'], log: ['state'], turn: ['state'], draft: ['state'], member: ['disposition', 'reason'],
    answer: ['status', 'reason', 'limitation', 'withheld_reason', 'answer_basis'], page: ['question_state'], receipt: ['status', 'state']};
  const stubs = {item: item(), log: log(), turn: turn(), draft: draft(), member: member(), answer: answer(), page: page(), receipt: receipt()};
  for (const [name, keys] of Object.entries(coded)) for (const key of keys) assert.notEqual(stubs[name][key], null, `${name}.${key}`);
  assert.deepEqual(Object.keys(item()), ['conversation_id', 'title', 'first_input', 'include_synthetic', 'head', 'created_at', 'last_activity_at',
    'expires_at', 'draft_state']);
  assert.deepEqual(Object.keys(log()), Object.keys(CONVERSATION_DISPLAY.log.fields));
  assert.deepEqual(Object.keys(sources()), Object.keys(CONVERSATION_DISPLAY.sources.fields));
  assert.deepEqual(Object.keys(answer()), Object.keys(CONVERSATION_DISPLAY.sources.fields.answer.fields));
  assert.deepEqual(Object.keys(page()).sort(), Object.keys(CONVERSATION_DISPLAY.answer.fields).sort());
  assert.deepEqual(Object.keys(receipt()), Object.keys(CONVERSATION_DISPLAY.receipt.fields));
  assert.deepEqual(STATES.turn.map(value => value.state), Object.keys(CONVERSATION_TURN_STATE_TEXT));
  assert.equal(STATES.receipt.length, 7);
  assert.ok(answer().missing_information.length > 0 && answer().limits.length > 0);
});

test('E100 and E107: answer reasons and missing information show EN and KO catalog text, or the fallback', async () => {
  for (const locale of ['en', 'ko']) {
    for (const reason of ['answer_context_bound_exceeded', 'model_route_unavailable', 'answer_support_changed']) {
      const value = sources({state: 'unavailable', answer: answer({status: 'blocked', reason, usable: false, findings: [],
        missing_information: ['caption:not_returned', 'metric:play_count:unavailable', 'fees', 'source_as_of_unknown', 'caption_interpretations_not_published']})});
      const s = await screenFor('sources', value, locale);
      const reasonLine = s.all('[data-field="reason"]').find(node => node.getAttribute('data-value') === reason);
      assert.ok(reasonLine.textContent.includes(CONVERSATION_ANSWER_REASON_TEXT[reason](s.translator)), `${reason} ${locale}`);
      const missingLine = s.all('[data-field="missing_information"]')[0];
      assert.ok(missingLine.textContent.includes(t(locale, 'conversation.missing.source_as_of_unknown')));
      assert.ok(missingLine.textContent.includes(t(locale, 'conversation.missing.declared', {field: t(locale, 'conversation.sourceField.fees')})));
      assert.deepEqual(codeTokens(s.document), []);
      const state = s.all('[data-field="state"]').find(node => node.getAttribute('data-value') === 'unavailable');
      assert.ok(state.textContent.includes(t(locale, 'conversation.turnState.unavailable')));
    }
  }
});

// ----- the screen -----

test('rail and thread: CR1 rows, the CR2 log in ordinal order, the CR3 sources inline and the AR3 status (E75)', async () => {
  const s = setup({routes: threadRoutes({[`/conversations/${C}`]: read(log({head: 2, turns: [turn({turn_id: T2, ordinal: 1, answer_id: A2}), turn({ordinal: 2})],
    turn_count: 2})), [`/conversation-turns/${T2}`]: read(sources({turn_id: T2, answer: null})),
    [`/answers/${A2}/enrichments?synthetic=false`]: read(enrichments({answer_id: A2, gap: null, journeys: [], journey_count: 0}))})});
  await s.settle();
  assert.deepEqual(s.all('[data-conversation-row]').map(node => node.getAttribute('data-conversation-row')), [C, C2]);
  assert.deepEqual(s.all('[data-turn]').map(node => node.getAttribute('data-turn')), [T2, T1]);
  assert.equal(s.one(`[data-turn="${T1}"] [data-turn-title]`).textContent, 'Turn 2');
  // CR3 inline: the findings, the context note and the members.
  assert.ok(s.one(`[data-turn="${T1}"] [data-support-id]`));
  assert.ok(s.one(`[data-turn="${T1}"] [data-context-note]`));
  assert.ok(s.one(`[data-turn="${T2}"] [data-no-answer]`));
  // E75: the AR3 gap, the journey status through the S14 codes and the journey link.
  const study = s.one(`[data-turn="${T1}"] [data-turn-research]`);
  const gap = study.querySelector('[data-field="gap"]');
  assert.equal(gap.getAttribute('data-value'), 'missing_published_information');
  assert.ok(gap.textContent.includes(catalogs.en['research.gap.missing_published_information']));
  assert.equal(study.querySelector('[data-field="approval_state"]').getAttribute('data-value'), 'submitted');
  assert.equal(study.querySelector('[data-link="journey"]').getAttribute('href'), `/assistant-enrichments/${J}`);
  assert.equal(study.querySelector('[data-link="task"]').getAttribute('href'), `/tasks/${TK}`);
  assert.equal(study.querySelector('[data-link="enrichment"]').getAttribute('href'), `/knowledge/answers/${A}/enrichment/new`);
  assert.equal(s.one(`[data-turn="${T1}"] [data-link="answer"]`).getAttribute('href'), `/knowledge/answers/${A}`);
  assert.equal(s.one(`[data-turn="${T1}"] [data-link="inspect-turn"]`).getAttribute('href'), `?turn=${T1}`);
  assert.equal(s.gets(`/answers/${A}/enrichments?synthetic=false`).length, 1);
  // Prepare and Cancel show only for `accepted`.
  assert.equal(s.all('[data-prepare]').length, 0);
});

test('E86: a synthetic conversation reads AR3 and CR4 with synthetic=true and keeps include_synthetic=yes in its links', async () => {
  const s = setup({routes: threadRoutes({[`/conversations/${C}`]: read(log({include_synthetic: true})),
    [`/answers/${A}/enrichments?synthetic=true`]: read(enrichments())})});
  await s.settle();
  assert.equal(s.gets(`/answers/${A}/enrichments?synthetic=true`).length, 1);
  assert.equal(s.gets(`/answers/${A}/enrichments?synthetic=false`).length, 0);
  assert.equal(s.one('[data-link="answer"]').getAttribute('href'), `/knowledge/answers/${A}?include_synthetic=yes`);
  assert.equal(s.one('[data-link="journey"]').getAttribute('href'), `/assistant-enrichments/${J}?include_synthetic=yes`);
  assert.ok(s.one('[data-synthetic-note]'));
  const answerView = setup({view: 'answer', id: A, synthetic: true, routes: {[`/answers/${A}?synthetic=true`]: governed(page({include_synthetic: true})),
    [`/answers/${A}/enrichments?synthetic=true`]: read(enrichments())}});
  await answerView.settle();
  assert.equal(answerView.gets(`/answers/${A}?synthetic=true`).length, 1);
  assert.ok(answerView.one('[data-support-id]'));
  assert.equal(answerView.one('[data-link="journey"]').getAttribute('href'), `/assistant-enrichments/${J}?include_synthetic=yes`);
  assert.equal(answerView.one('[data-link="conversation"]').getAttribute('href'), `/knowledge/conversations/${C}`);
});

test('E78: storage off: the rail shows the storage text and hides the form; the answer page still shows CR4', async () => {
  for (const locale of ['en', 'ko']) {
    const s = setup({view: 'questions', locale, routes: {'/conversations': readError('configuration_required', 'conversation_persistence_disabled',
      'configuration-required')}});
    await s.settle();
    assert.equal(s.text('[data-conversation-state="storage-off"]'), catalogs[locale]['conversation.storageOff']);
    assert.ok(s.one('[data-new-conversation]').hasAttribute('hidden'));
    assert.equal(s.text('[data-conversation-state="select"]'), catalogs[locale]['conversation.select']);
  }
  const thread = setup({routes: {'/conversations': read(list([])), [`/conversations/${C}`]: readError('configuration_required',
    'conversation_persistence_disabled', 'configuration-required')}});
  await thread.settle();
  assert.equal(thread.one('[data-conversation-header] [data-conversation-state]').getAttribute('data-conversation-state'), 'storage-off');
  const answerView = setup({view: 'answer', id: A, routes: {[`/answers/${A}?synthetic=false`]: governed(page()),
    [`/answers/${A}/enrichments?synthetic=false`]: read(enrichments())}});
  await answerView.settle();
  assert.ok(answerView.one('[data-support-id]'));
  assert.ok(answerView.one('[data-no-authority]'));
});

test('CC1: a new conversation sends the optional title and the synthetic choice, then opens the thread', async () => {
  const s = setup({view: 'questions', routes: {'/conversations': read(list([])), 'POST /conversations': receiptOf(receipt({status: 'created',
    conversation_id: C2, turn_id: null, answer_id: null, head: 0, draft_version: 0, state: null})),
  [`/conversations/${C2}`]: read(log({conversation_id: C2, turns: [], head: 0, turn_count: 0, draft: draft({state: 'empty', text: '', version: 0})}))}});
  await s.settle();
  s.one('[data-input="title"]').value = 'Launch';
  s.one('[data-input="include_synthetic"]').checked = true;
  s.click(s.one('[data-new-conversation-button]'));
  await s.settle();
  assert.deepEqual(s.posts('/conversations')[0].body.payload, {title: 'Launch', include_synthetic: true});
  assert.ok(!('expected_head' in s.posts('/conversations')[0].body) && !('target' in s.posts('/conversations')[0].body));
  assert.equal(s.place.pathname, `/knowledge/conversations/${C2}`);
  assert.ok(s.one(`[data-conversation-thread="${C2}"]`));
  assert.ok(s.one('[data-log-state="empty"]'));
  // Without a title and a choice the payload is empty.
  const plain = setup({view: 'questions', routes: {'/conversations': read(list([])), 'POST /conversations': commandError('unavailable', null,
    'unknown-external-response')}});
  await plain.settle();
  plain.click(plain.one('[data-new-conversation-button]'));
  await plain.settle();
  assert.deepEqual(plain.posts('/conversations')[0].body.payload, {});
  // A result that is not known offers the same request.
  plain.click(plain.one('[data-retry-same]'));
  await plain.settle();
  assert.equal(plain.posts('/conversations')[1].body.request_id, plain.posts('/conversations')[0].body.request_id);
});

test('E70: IME and Enter on the screen: composition and keyCode 229 never send; Shift+Enter is a newline; a multi-line text sends exactly', async () => {
  const s = setup({routes: threadRoutes({[`POST /conversations/${C}/turns`]: receiptOf(receipt({turn_id: T2})),
    [`POST /conversation-turns/${T2}/answer`]: held})});
  await s.settle();
  s.type('안녕');
  s.fire(s.box(), 'compositionstart');
  assert.equal(s.enter({isComposing: true}).defaultPrevented, false);
  s.enter({keyCode: 229});
  s.enter();
  await s.settle();
  assert.equal(s.posts(`/conversations/${C}/turns`).length, 0);
  s.fire(s.box(), 'compositionend');
  s.type('line 1\nline 2');
  const shifted = s.enter({shiftKey: true});
  assert.equal(shifted.defaultPrevented, false);
  await s.settle();
  assert.equal(s.posts(`/conversations/${C}/turns`).length, 0);
  const sent = s.enter();
  assert.equal(sent.defaultPrevented, true);
  await s.settle();
  const posts = s.posts(`/conversations/${C}/turns`);
  assert.equal(posts.length, 1);
  assert.deepEqual(posts[0].body.payload, {input: 'line 1\nline 2', draft_version: 3});
  assert.equal(posts[0].body.expected_head, 1);
  // The accepted receipt empties the box and starts CC3 without a user action.
  assert.equal(s.box().value, '');
  assert.equal(s.posts(`/conversation-turns/${T2}/answer`).length, 1);
});

test('E71: draft saves with a fake clock: inputs at 0, 400 and 900 ms save once at 1,900 ms; a later input saves after draftSaved', async () => {
  let release;
  const s = setup({routes: threadRoutes({[`POST /conversations/${C}/draft`]: [
    (path, body) => new Promise(resolve => { release = () => resolve(receiptOf(receipt({status: 'saved', draft_version: 4}))(path, body)); }),
    receiptOf(receipt({status: 'saved', draft_version: 5}))]})});
  await s.settle();
  const start = s.time.mono();
  s.type('a');
  await s.time.tick(400);
  s.type('ab');
  await s.time.tick(500);
  s.type('abc');
  await s.time.tick(999);
  assert.equal(s.posts(`/conversations/${C}/draft`).length, 0);
  await s.time.tick(1);
  await s.settle();
  const saves = s.posts(`/conversations/${C}/draft`);
  assert.equal(saves.length, 1);
  assert.equal(saves[0].at - start, 1900);
  assert.deepEqual(saves[0].body.payload, {text: 'abc'});
  assert.equal(saves[0].body.expected_head, 3);
  assert.notEqual(saves[0].keepalive, true);
  // Input during the save: no second save until draftSaved, then one more after the delay.
  s.type('abcd');
  await s.time.tick(2000);
  await s.settle();
  assert.equal(s.posts(`/conversations/${C}/draft`).length, 1);
  release();
  await s.settle();
  await s.time.tick(1000);
  await s.settle();
  const after = s.posts(`/conversations/${C}/draft`);
  assert.equal(after.length, 2);
  assert.deepEqual(after[1].body.payload, {text: 'abcd'});
  assert.equal(after[1].body.expected_head, 4);
});

test('E72: an expired draft shows its message one time and an empty composer; an empty or missing draft shows no message', async () => {
  for (const locale of ['en', 'ko']) {
    const s = setup({locale, routes: threadRoutes({[`/conversations/${C}`]: read(log({draft: draft({state: 'expired', text: null})}))})});
    await s.settle();
    assert.equal(s.box().value, '');
    assert.equal(s.all('[data-composer-message="expired"]').length, 1);
    assert.equal(s.text('[data-composer-message="expired"]'), catalogs[locale]['conversation.draft.expired']);
    // A revalidation does not show it again.
    await s.time.tick(15_000);
    await s.settle();
    assert.equal(s.all('[data-composer-message="expired"]').length, 1);
  }
  for (const value of [draft({state: 'empty', text: ''}), null]) {
    const s = setup({routes: threadRoutes({[`/conversations/${C}`]: read(log({draft: value}))})});
    await s.settle();
    assert.equal(s.box().value, '');
    assert.equal(s.all('[data-composer-message]').length, 0);
  }
});

test('E89: an unknown CC2 outcome keeps the request ID; Enter again with the same text resends it exactly; then CC3', async () => {
  const s = setup({routes: threadRoutes({[`POST /conversations/${C}/turns`]: [commandError('unavailable', null, 'unknown-external-response'),
    receiptOf(receipt({status: 'duplicate', turn_id: T2, state: 'accepted'}))], [`POST /conversation-turns/${T2}/answer`]: held})});
  await s.settle();
  s.type('Same text');
  s.enter();
  await s.settle();
  assert.ok(s.one('[data-uncertain]'));
  assert.equal(s.box().value, 'Same text');
  s.enter();
  await s.settle();
  const posts = s.posts(`/conversations/${C}/turns`);
  assert.equal(posts.length, 2);
  assert.deepEqual(posts[1].body, posts[0].body);
  assert.equal(s.posts(`/conversation-turns/${T2}/answer`).length, 1);
  assert.equal(s.box().value, '');
});

test('E90: a send during a draft save waits, sends with the new draft version and cancels the scheduled save', async () => {
  let release;
  const s = setup({routes: threadRoutes({[`POST /conversations/${C}/draft`]: (path, body) => new Promise(resolve => {
    release = () => resolve(receiptOf(receipt({status: 'saved', draft_version: 4}))(path, body));
  }), [`POST /conversations/${C}/turns`]: receiptOf(receipt({turn_id: T2, draft_version: 5})), [`POST /conversation-turns/${T2}/answer`]: held})});
  await s.settle();
  s.type('Draft');
  await s.time.tick(1000);
  await s.settle();
  s.type('Draft and more');
  s.enter();
  await s.settle();
  assert.equal(s.posts(`/conversations/${C}/turns`).length, 0);
  release();
  await s.settle();
  const posts = s.posts(`/conversations/${C}/turns`);
  assert.equal(posts.length, 1);
  assert.deepEqual(posts[0].body.payload, {input: 'Draft and more', draft_version: 4});
  await s.time.tick(5000);
  await s.settle();
  assert.equal(s.posts(`/conversations/${C}/draft`).length, 1);
  assert.equal(s.box().value, '');
});

test('E91: Enter two times sends one CC2; the box is read-only during the send and accepts input during CC3', async () => {
  let release;
  const s = setup({routes: threadRoutes({[`POST /conversations/${C}/turns`]: (path, body) => new Promise(resolve => {
    release = () => resolve(receiptOf(receipt({turn_id: T2}))(path, body));
  }), [`POST /conversation-turns/${T2}/answer`]: held})});
  await s.settle();
  s.type('Question');
  s.enter();
  s.enter();
  s.type('typed during the send');
  await s.settle();
  assert.equal(s.posts(`/conversations/${C}/turns`).length, 1);
  assert.ok(s.box().hasAttribute('readonly'));
  assert.equal(s.box().value, 'Question');
  assert.ok(s.one('[data-composer-sending]'));
  release();
  await s.settle();
  assert.ok(!s.box().hasAttribute('readonly'));
  assert.equal(s.posts(`/conversation-turns/${T2}/answer`).length, 1);
  s.type('during CC3');
  assert.equal(s.box().value, 'during CC3');
  assert.equal(s.screen.composer.text, 'during CC3');
});

test('E92: a head conflict reads CR2 again and the next send uses the new head', async () => {
  const s = setup({routes: threadRoutes({[`/conversations/${C}`]: [read(log({head: 3})), read(log({head: 4}))],
    [`POST /conversations/${C}/turns`]: [commandError('conflict', 'conversation_head_conflict'), receiptOf(receipt({turn_id: T2, head: 5}))],
    [`POST /conversation-turns/${T2}/answer`]: held})});
  await s.settle();
  s.type('B question');
  s.enter();
  await s.settle();
  assert.equal(s.gets(`/conversations/${C}`).length, 2);
  assert.equal(s.box().value, 'B question');
  assert.ok(s.one('[data-conversation-reason]').textContent.includes(catalogs.en['conversation.reason.conversation_head_conflict']));
  s.enter();
  await s.settle();
  const posts = s.posts(`/conversations/${C}/turns`);
  assert.deepEqual(posts.map(post => post.body.expected_head), [3, 4]);
  assert.notEqual(posts[1].body.request_id, posts[0].body.request_id);
  assert.equal(s.box().value, '');
});

test('E93: a draft conflict stops saves; keep mine saves with the CR2 version; load saved takes the CR2 text', async () => {
  for (const action of ['keep', 'load']) {
    const s = setup({routes: threadRoutes({[`/conversations/${C}`]: [read(log()), read(log({draft: draft({version: 9, text: 'Theirs'})}))],
      [`POST /conversations/${C}/draft`]: [commandError('conflict', 'conversation_draft_conflict'), receiptOf(receipt({status: 'saved', draft_version: 10}))]})});
    await s.settle();
    s.type('Mine');
    await s.time.tick(1000);
    await s.settle();
    assert.equal(s.text('[data-composer-message="conflict"]'), catalogs.en['conversation.draft.conflict']);
    for (const text of ['Mine1', 'Mine12', 'Mine123']) s.type(text);
    await s.time.tick(3000);
    await s.settle();
    assert.equal(s.posts(`/conversations/${C}/draft`).length, 1);
    s.click(s.one(action === 'keep' ? '[data-conflict-keep]' : '[data-conflict-load]'));
    await s.settle();
    const saves = s.posts(`/conversations/${C}/draft`);
    if (action === 'keep') {
      assert.equal(saves.length, 2);
      assert.deepEqual(saves[1].body.payload, {text: 'Mine123'});
      assert.equal(saves[1].body.expected_head, 9);
      assert.equal(s.box().value, 'Mine123');
    } else {
      assert.equal(saves.length, 1);
      assert.equal(s.box().value, 'Theirs');
    }
    assert.equal(s.all('[data-composer-message="conflict"]').length, 0);
    // Saves restart.
    s.type('Restart');
    await s.time.tick(1000);
    await s.settle();
    assert.equal(s.posts(`/conversations/${C}/draft`).length, action === 'keep' ? 3 : 2);
  }
});

test('E94: opening thread B without typing in A sends no CC5, also when A has an expired draft', async () => {
  for (const value of [draft(), draft({state: 'expired', text: null})]) {
    const s = setup({routes: threadRoutes({[`/conversations/${C}`]: read(log({draft: value})),
      [`/conversations/${C2}`]: read(log({conversation_id: C2, turns: [], draft: draft({text: 'B draft'})}))})});
    await s.settle();
    s.click(s.one(`[data-conversation-link="${C2}"]`));
    await s.settle();
    assert.equal(s.place.pathname, `/knowledge/conversations/${C2}`);
    assert.equal(s.box().value, 'B draft');
    assert.equal(s.posts().length, 0);
  }
});

test('E95: a leaving link click, pagehide and visibilitychange to hidden each send one CC5 with keepalive when the text changed', async () => {
  const s = setup({routes: threadRoutes({[`POST /conversations/${C}/draft`]: [receiptOf(receipt({status: 'saved', draft_version: 4})),
    receiptOf(receipt({status: 'saved', draft_version: 5})), receiptOf(receipt({status: 'saved', draft_version: 6}))]})});
  await s.settle();
  s.type('pending note');
  s.click(s.document.querySelector('[data-navigation="/tasks"]'));
  await s.settle();
  let saves = s.posts(`/conversations/${C}/draft`);
  assert.equal(saves.length, 1);
  assert.equal(saves[0].keepalive, true);
  assert.deepEqual(saves[0].body.payload, {text: 'pending note'});
  // No change since the save: no CC5.
  s.events.dispatchEvent(new Event('pagehide'));
  await s.settle();
  assert.equal(s.posts(`/conversations/${C}/draft`).length, 1);
  s.type('pending note 2');
  s.events.dispatchEvent(new Event('pagehide'));
  await s.settle();
  s.type('pending note 3');
  s.document.visibilityState = 'hidden';
  s.document.dispatchEvent(new Event('visibilitychange'));
  await s.settle();
  saves = s.posts(`/conversations/${C}/draft`);
  assert.deepEqual(saves.map(save => [save.body.payload.text, save.keepalive, save.body.expected_head]),
    [['pending note', true, 3], ['pending note 2', true, 4], ['pending note 3', true, 5]]);
  // Close sends the leave-save first.
  s.type('closing text');
  s.screen.close();
  await s.settle();
  assert.equal(s.posts(`/conversations/${C}/draft`).at(-1).body.payload.text, 'closing text');
  assert.equal(s.posts(`/conversations/${C}/draft`).at(-1).keepalive, true);
  // After a return the composer shows the CR2 draft.
  const back = setup({routes: threadRoutes({[`/conversations/${C}`]: read(log({draft: draft({text: 'pending note', version: 4})}))})});
  await back.settle();
  assert.equal(back.box().value, 'pending note');
});

test('E96: 4,001 bytes stay in memory with the tooLong text; no CC2 and no CC5, also across thread switches', async () => {
  const s = setup({routes: threadRoutes({[`/conversations/${C2}`]: read(log({conversation_id: C2, turns: []}))})});
  await s.settle();
  const long = 'a'.repeat(4001);
  s.type(long);
  s.enter();
  await s.time.tick(5000);
  await s.settle();
  assert.equal(s.text('[data-composer-message="tooLong"]'), catalogs.en['conversation.composer.tooLong']);
  s.click(s.one(`[data-conversation-link="${C2}"]`));
  await s.settle();
  s.click(s.one(`[data-conversation-link="${C}"]`));
  await s.settle();
  assert.equal(s.box().value, long);
  assert.ok(s.one('[data-composer-message="tooLong"]'));
  assert.equal(s.posts().length, 0);
});

test('E97: blank inputs do not send; a plus U+FEFF sends', async () => {
  const s = setup({routes: threadRoutes({[`POST /conversations/${C}/turns`]: receiptOf(receipt({turn_id: T2})), [`POST /conversation-turns/${T2}/answer`]: held})});
  await s.settle();
  for (const text of ['﻿', '\u0085', '\u001C', '​']) {
    s.type(text);
    s.enter();
    s.click(s.one('[data-composer-send]'));
  }
  await s.settle();
  assert.equal(s.posts(`/conversations/${C}/turns`).length, 0);
  s.type('a﻿');
  s.enter();
  await s.settle();
  assert.equal(s.posts(`/conversations/${C}/turns`)[0].body.payload.input, 'a﻿');
});

test('E62: text, caret and scroll stay per thread across A→B→A and EN→KO; each CR2 draft text is exact', async () => {
  const s = setup({routes: threadRoutes({[`/conversations/${C}`]: read(log({draft: draft({text: 'draft one 초안'}),
    turns: [turn({turn_id: T2, ordinal: 1, answer_id: null, state: 'cancelled'}), turn({ordinal: 2})], head: 2})),
  [`/conversations/${C2}`]: read(log({conversation_id: C2, turns: [], draft: draft({text: 'draft two 下書き'})})),
  [`/conversation-turns/${T2}`]: read(sources({turn_id: T2, answer: null})), [`POST /conversations/${C}/draft`]: receiptOf(receipt({status: 'saved', draft_version: 4})),
  [`POST /conversations/${C2}/draft`]: receiptOf(receipt({status: 'saved', draft_version: 4}))})});
  await s.settle();
  assert.equal(s.box().value, 'draft one 초안');
  assert.deepEqual(s.all('[data-turn]').map(node => node.getAttribute('data-turn')), [T2, T1]);
  s.type('draft one 초안 more');
  Object.assign(s.box(), {selectionStart: 3, selectionEnd: 7, scrollTop: 40});
  s.one('[data-conversation-log]').scrollTop = 120;
  s.click(s.one(`[data-conversation-link="${C2}"]`));
  await s.settle();
  assert.equal(s.box().value, 'draft two 下書き');
  s.type('draft two 下書き more');
  Object.assign(s.box(), {selectionStart: 1, selectionEnd: 1, scrollTop: 5});
  for (const locale of ['ko', 'en', 'ko']) {
    s.translator.set(locale);
    applyLocale(s.document, s.translator);
  }
  assert.equal(s.box().value, 'draft two 下書き more');
  assert.equal(s.one('[data-composer-send]').textContent, catalogs.ko['conversation.composer.send']);
  s.click(s.one(`[data-conversation-link="${C}"]`));
  await s.settle();
  assert.equal(s.box().value, 'draft one 초안 more');
  assert.deepEqual([s.box().selectionStart, s.box().selectionEnd, s.box().scrollTop], [3, 7, 40]);
  assert.equal(s.one('[data-conversation-log]').scrollTop, 120);
  s.click(s.one(`[data-conversation-link="${C2}"]`));
  await s.settle();
  assert.equal(s.box().value, 'draft two 下書き more');
  assert.deepEqual([s.box().selectionStart, s.box().selectionEnd, s.box().scrollTop], [1, 1, 5]);
  // Each thread switch saved the changed text of the thread that it left, without keepalive.
  assert.deepEqual(s.posts().map(post => [post.path, post.body.payload.text, post.keepalive]),
    [[`/conversations/${C}/draft`, 'draft one 초안 more', undefined], [`/conversations/${C2}/draft`, 'draft two 下書き more', undefined]]);
  // The browser history follows the thread and popstate opens it.
  s.place.history.back(s.events);
  await s.settle();
  assert.equal(s.place.pathname, `/knowledge/conversations/${C}`);
  assert.equal(s.box().value, 'draft one 초안 more');
});

test('E88: CC3 starts without a user action; CR2 every 3,000 ms while a turn is not final; the polling stops', async () => {
  const s = setup({routes: threadRoutes({[`/conversations/${C}`]: [read(log({turns: [], head: 0})), read(log({turns: [turn({turn_id: T2, state: 'accepted', answer_id: null})]})),
    read(log({turns: [turn({turn_id: T2, state: 'preparing', answer_id: null})]})), read(log({turns: [turn({turn_id: T2, state: 'complete'})]}))],
  [`/conversation-turns/${T2}`]: read(sources({turn_id: T2})),
  [`POST /conversations/${C}/turns`]: receiptOf(receipt({turn_id: T2})),
  [`POST /conversation-turns/${T2}/answer`]: commandError('unavailable', null, 'unknown-external-response')})});
  await s.settle();
  s.type('Slow question');
  s.enter();
  await s.settle();
  assert.equal(s.posts(`/conversation-turns/${T2}/answer`).length, 1);
  const reads = () => s.gets(`/conversations/${C}`).length;
  assert.equal(reads(), 2);
  assert.equal(s.one(`[data-turn="${T2}"] [data-turn-state]`).getAttribute('data-turn-state'), 'accepted');
  await s.time.tick(POLL_MS - 1);
  await s.settle();
  assert.equal(reads(), 2);
  await s.time.tick(1);
  await s.settle();
  assert.equal(reads(), 3);
  assert.equal(s.one(`[data-turn="${T2}"] [data-turn-state]`).getAttribute('data-turn-state'), 'preparing');
  assert.equal(s.all('[data-prepare]').length, 0);
  await s.time.tick(POLL_MS);
  await s.settle();
  assert.equal(reads(), 4);
  assert.equal(s.one(`[data-turn="${T2}"] [data-turn-state]`).getAttribute('data-turn-state'), 'complete');
  // Final: no CR2 read until the freshness revalidation interval.
  await s.time.tick(POLL_MS * 2);
  await s.settle();
  assert.equal(reads(), 4);
  assert.equal(s.posts(`/conversation-turns/${T2}/answer`).length, 1);
  s.screen.close();
  s.workspace.close();
  assert.equal(s.time.timers, 0);
});

test('E87: Prepare and Cancel show only for accepted; each click sends CC3 or CC4', async () => {
  for (const state of ['preparing', 'interrupted', 'cancelled', 'complete']) {
    const s = setup({routes: threadRoutes({[`/conversations/${C}`]: read(log({turns: [turn({state, answer_id: null})]})),
      [`/conversation-turns/${T1}`]: read(sources({answer: null}))})});
    await s.settle();
    assert.equal(s.all('[data-prepare]').length + s.all('[data-cancel]').length, 0, state);
  }
  const s = setup({routes: threadRoutes({[`/conversations/${C}`]: read(log({turns: [turn({state: 'accepted', answer_id: null})]})),
    [`/conversation-turns/${T1}`]: read(sources({answer: null})),
    [`POST /conversation-turns/${T1}/answer`]: commandError('conflict', 'conversation_turn_preparing'),
    [`POST /conversation-turns/${T1}/cancellation`]: receiptOf(receipt({status: 'cancelled'}))})});
  await s.settle();
  // S15-G13: the EN labels are exactly "Prepare" and "Cancel".
  assert.equal(s.one(`[data-prepare="${T1}"]`).textContent, 'Prepare');
  assert.equal(s.one(`[data-cancel="${T1}"]`).textContent, 'Cancel');
  s.click(s.one(`[data-prepare="${T1}"]`));
  await s.settle();
  assert.ok(s.one('[data-conversation-reason]').textContent.includes(catalogs.en['conversation.reason.conversation_turn_preparing']));
  s.click(s.one(`[data-cancel="${T1}"]`));
  await s.settle();
  assert.deepEqual(s.posts().map(post => [post.path, post.body.payload]),
    [[`/conversation-turns/${T1}/answer`, {}], [`/conversation-turns/${T1}/cancellation`, {}]]);
  assert.equal(s.one('[data-receipt]').getAttribute('data-value'), 'cancelled');
});

test('E54: each finding shows its label in the inline sources, the turn inspector and the standalone answer, in EN and KO', async () => {
  const metrics = [['d0000000-0000-4000-8000-000000000011', 'tiktok.web.views.v1', 13100], ['d0000000-0000-4000-8000-000000000012', 'tiktok.web.likes.v1', 94]];
  const findings = [finding({support_id: SU, label: 'brand_claim', value: 'Aster'}),
    ...metrics.map(([support_id, label, value]) => finding({support_id, label, value, kind: 'metric'}))];
  for (const [locale, caption] of [['en', 'Finding name'], ['ko', '발견 사항 이름']]) {
    const thread = setup({locale, search: `?turn=${T1}`, routes: threadRoutes({
      [`/conversation-turns/${T1}`]: governed(sources({answer: answer({findings, finding_count: 3})}))})});
    const single = setup({locale, view: 'answer', id: A, routes: {[`/answers/${A}?synthetic=false`]: governed(page({findings, finding_count: 3})),
      [`/answers/${A}/enrichments?synthetic=false`]: read(enrichments())}});
    for (const s of [thread, single]) await s.settle();
    for (const [name, view] of [['inline', thread.one(`[data-turn="${T1}"]`)], ['inspector', thread.inspector], ['standalone', single.root]]) {
      const shown = view.querySelectorAll('[data-support-id]');
      assert.equal(shown.length, 3, `${name} ${locale}`);
      for (const [index, entry] of shown.entries()) {
        assert.equal(entry.querySelector('[data-field="label"]')?.textContent, `${caption}: ${findings[index].label}`, `${name} ${locale} ${index}`);
      }
    }
  }
});

test('E66 and E85(b): after the revalidation the turn label is the unavailable text and its findings leave the document and the inspector', async () => {
  const s = setup({search: `?turn=${T1}`, routes: threadRoutes({[`/conversations/${C}`]: [read(log()), read(log({turns: [turn({state: 'unavailable'})]}))],
    [`/conversation-turns/${T1}`]: [governed(sources()), governed(sources()),
      read(sources({state: 'unavailable', answer: answer({findings: [], usable: false, withheld_reason: 'answer_source_withdrawn'})}))]})});
  await s.settle();
  assert.ok(s.one(`[data-turn="${T1}"] [data-support-id]`));
  assert.equal(s.inspector.getAttribute('data-inspector-kind'), 'conversation_turn');
  assert.ok(s.inspector.querySelector('[data-support-id]'));
  await s.time.tick(15_000);
  await s.settle();
  assert.equal(s.one(`[data-turn="${T1}"] [data-turn-state]`).getAttribute('data-turn-state'), 'unavailable');
  assert.ok(s.one(`[data-turn="${T1}"] [data-turn-state]`).textContent.includes(catalogs.en['conversation.turnState.unavailable']));
  assert.equal(s.document.querySelectorAll('[data-support-id]').length, 0);
  assert.ok(s.one(`[data-turn="${T1}"] [data-field="withheld_reason"]`).textContent.includes(catalogs.en['conversation.withheld.answer_source_withdrawn']));
});

test('E85(a): the standalone answer removes its findings at the next CR4 revalidation and on a withhold', async () => {
  const s = setup({view: 'answer', id: A, routes: {[`/answers/${A}?synthetic=false`]: [governed(page()),
    read(page({findings: [], withheld_reason: 'answer_source_withdrawn', usable: false}))], [`/answers/${A}/enrichments?synthetic=false`]: read(enrichments())}});
  await s.settle();
  assert.ok(s.one('[data-support-id]'));
  await s.time.tick(15_000);
  await s.settle();
  assert.equal(s.document.querySelectorAll('[data-support-id]').length, 0);
  // A withhold (lease expiry with failing reads) clears the findings.
  const w = setup({view: 'answer', id: A, routes: {[`/answers/${A}?synthetic=false`]: [governed(page()), readError('unavailable')],
    [`/answers/${A}/enrichments?synthetic=false`]: read(enrichments())}});
  await w.settle();
  assert.ok(w.one('[data-support-id]'));
  await w.time.tick(30_000);
  await w.settle();
  assert.equal(w.document.querySelectorAll('[data-support-id]').length, 0);
});

test('withhold: inline sources clear their findings when the lease ends and show the unavailable text', async () => {
  const s = setup({routes: threadRoutes({[`/conversation-turns/${T1}`]: [governed(sources()), readError('unavailable')]})});
  await s.settle();
  assert.ok(s.one('[data-support-id]'));
  await s.time.tick(30_000);
  await s.settle();
  assert.equal(s.document.querySelectorAll('[data-support-id]').length, 0);
  assert.equal(s.one('[data-sources-state]').getAttribute('data-sources-state'), 'unavailable');
});

test('E106: a thread deleted in another tab clears at the next revalidation; a send that finds it deleted clears it too', async () => {
  for (const [label, next] of [['state', read(log({state: 'deleted', title: null, draft: null, turns: [], turn_count: 0}))],
    ['not found', readError('not_found', 'conversation_not_found')]]) {
    const s = setup({routes: threadRoutes({[`/conversations/${C}`]: [read(log()), next]})});
    await s.settle();
    assert.ok(s.one('[data-support-id]'));
    const before = s.calls.length;
    await s.time.tick(15_000);
    await s.settle();
    const kind = label === 'state' ? 'deleted' : 'notFound';
    assert.equal(s.text(`[data-conversation-state="${kind}"]`), catalogs.en[`conversation.cleared.${kind}`], label);
    for (const selector of ['[data-conversation-log]', '[data-composer-input]', '[data-support-id]', '[data-turn]']) assert.equal(s.one(selector), null, selector);
    // Only revalidation reads: CR1, CR2 and the CR3 of the shown turn; no other polling.
    assert.ok(s.calls.slice(before).every(call => call.method === 'GET' && ['/conversations', `/conversations/${C}`, `/conversation-turns/${T1}`].includes(call.path)));
  }
  const s = setup({routes: threadRoutes({[`POST /conversations/${C}/turns`]: commandError('conflict', 'conversation_deleted')})});
  await s.settle();
  s.type('send into a deleted thread');
  s.enter();
  await s.settle();
  assert.equal(s.text('[data-conversation-state="deleted"]'), catalogs.en['conversation.cleared.deleted']);
  assert.equal(s.one('[data-composer-input]'), null);
  // An expired thread.
  const expired = setup({routes: threadRoutes({[`/conversations/${C}`]: read(log({state: 'expired'}))})});
  await expired.settle();
  assert.equal(expired.text('[data-conversation-state="expired"]'), catalogs.en['conversation.cleared.expired']);
});

test('CC6: delete needs the explicit confirmation and sends {confirmed: true}; then the thread clears', async () => {
  const s = setup({routes: threadRoutes({[`POST /conversations/${C}/deletion`]: receiptOf(receipt({status: 'deleted', turn_id: null, answer_id: null}))})});
  await s.settle();
  s.click(s.one('[data-delete]'));
  await s.settle();
  assert.equal(s.posts().length, 0);
  assert.ok(s.one('[data-delete]').hasAttribute('disabled'));
  const box = s.one('[data-delete-confirm]');
  box.checked = true;
  s.fire(box, 'change');
  s.click(s.one('[data-delete]'));
  await s.settle();
  assert.deepEqual(s.posts(`/conversations/${C}/deletion`)[0].body.payload, {confirmed: true});
  assert.equal(s.text('[data-conversation-state="deleted"]'), catalogs.en['conversation.cleared.deleted']);
});

test('E77: inspector precedence lineage, scope, turn, candidate; the turn key reads CR3', async () => {
  const L = '60000000-0000-4000-8000-000000000001', S = '70000000-0000-4000-8000-000000000001', K = '80000000-0000-4000-8000-000000000001';
  const cases = [[`?lineage=${L}&scope=${S}&turn=${T1}&candidate=${K}`, 'task_lineage'], [`?scope=${S}&turn=${T1}&candidate=${K}`, 'scope_review'],
    [`?turn=${T1}&candidate=${K}`, 'conversation_turn'], [`?candidate=${K}`, 'candidate']];
  for (const [search, kind] of cases) {
    const s = setup({search, routes: threadRoutes()});
    await s.settle();
    assert.equal(s.inspector.getAttribute('data-inspector-kind'), kind, search);
    if (kind === 'conversation_turn') {
      assert.equal(s.workspace.view.state.key, `conversation-turn:${T1}`);
      assert.ok(s.inspector.querySelector('[data-support-id]'));
      assert.ok(s.inspector.querySelector('[data-context-note]'));
    }
  }
  // The turn link of the screen opens the inspector.
  const s = setup();
  await s.settle();
  s.click(s.one(`[data-turn="${T1}"] [data-link="inspect-turn"]`));
  await s.settle();
  assert.equal(s.place.search, `?turn=${T1}`);
  assert.equal(s.inspector.getAttribute('data-inspector-kind'), 'conversation_turn');
});

test('E81: the turn inspector shows the not-found text for a 404 and for a malformed ID, without a request for the malformed ID', async () => {
  const s = setup({search: `?turn=${T2}`, routes: threadRoutes({[`/conversation-turns/${T2}`]: readError('not_found', 'conversation_turn_not_found')})});
  await s.settle();
  assert.equal(s.inspector.querySelector('[data-state-text="not-found"]').textContent, catalogs.en['inspector.notFound']);
  const bad = setup({search: '?turn=nope', routes: threadRoutes()});
  await bad.settle();
  assert.equal(bad.inspector.querySelector('[data-state-text="not-found"]').textContent, catalogs.en['inspector.notFound']);
  assert.ok(bad.calls.every(call => !call.path.startsWith('/conversation-turns/nope')));
});

test('older turns: show older reads the next page with before and keeps every page current', async () => {
  const s = setup({routes: threadRoutes({[`/conversations/${C}`]: read(log({turns: [turn({ordinal: 21})], next_cursor: '21', head: 21, turn_count: 21})),
    [`/conversations/${C}?before=21`]: read(log({turns: [turn({turn_id: T2, ordinal: 20, answer_id: null, state: 'cancelled'})], next_cursor: null})),
    [`/conversation-turns/${T2}`]: read(sources({turn_id: T2, answer: null}))})});
  await s.settle();
  assert.equal(s.all('[data-turn]').length, 1);
  s.click(s.one('[data-log-older]'));
  await s.settle();
  assert.deepEqual(s.all('[data-turn]').map(node => node.getAttribute('data-turn')), [T2, T1]);
  assert.equal(s.one('[data-log-older]'), null);
  assert.equal(s.gets(`/conversations/${C}?before=21`).length, 1);
});

test('close disposes every view, timer and listener; the screen uses no browser storage, markup API or JSON text', async () => {
  const s = setup({routes: threadRoutes({[`/conversations/${C}`]: read(log({turns: [turn({state: 'preparing', answer_id: null})]}))})});
  await s.settle();
  s.screen.close();
  s.workspace.close();
  const calls = s.calls.length;
  s.events.dispatchEvent(new Event('focus'));
  s.events.dispatchEvent(new Event('pagehide'));
  await s.time.tick(60_000);
  await s.settle();
  assert.equal(s.calls.length, calls);
  assert.equal(s.time.timers, 0);
  for (const name of ['conversations.mjs', 'composer.mjs', 'workspace.mjs']) {
    const source = await readFile(new URL(`../../src/smi_review/static/client/${name}`, import.meta.url), 'utf8');
    assert.ok(!/\b(?:localStorage|sessionStorage|indexedDB)\s*[.[(]|innerHTML|insertAdjacentHTML|outerHTML/.test(source), name);
  }
  for (const name of ['conversations.mjs', 'composer.mjs']) {
    const source = await readFile(new URL(`../../src/smi_review/static/client/${name}`, import.meta.url), 'utf8');
    assert.ok(!source.includes('JSON.stringify'), name);
  }
  const entry = await readFile(new URL('../../src/smi_review/static/client/entry.mjs', import.meta.url), 'utf8');
  assert.match(entry, /\[data-conversations\]/);
  assert.match(entry, /mountConversations/);
});

test('locale switch EN/KO/EN keeps element identity and the composer text, and starts no read', async () => {
  const s = setup();
  await s.settle();
  s.type('Aster는');
  const before = s.document.elements();
  const reads = s.calls.length;
  for (const locale of ['ko', 'en', 'ko']) {
    s.translator.set(locale);
    applyLocale(s.document, s.translator);
    assert.deepEqual(s.document.elements(), before);
    assert.equal(s.one(`[data-turn="${T1}"] [data-turn-title]`).textContent, catalogs[locale]['conversation.turn.title'].replace('{ordinal}', '1'));
    assert.equal(s.root.getAttribute('lang'), locale);
  }
  assert.equal(s.box().value, 'Aster는');
  assert.equal(s.calls.length, reads);
});

test('E75 and S15-H1: a journey row shows only its approval state, the journey link and the task link when the journey has a task ID', async () => {
  const second = '00000000-0000-4000-8000-0000000000aa';
  const journeys = [{journey_id: J, proposal_id: P, scope_digest: 'sha256-scope', created_at: '2026-10-01T00:00:00+00:00', approved: true, task_id: TK},
    {journey_id: second, proposal_id: P, scope_digest: 'sha256-scope', created_at: '2026-10-01T00:00:00+00:00', approved: false, task_id: null}];
  const s = setup({routes: threadRoutes({[`/answers/${A}/enrichments?synthetic=false`]: read(enrichments({journeys, journey_count: 2}))})});
  await s.settle();
  const rows = s.all(`[data-turn="${T1}"] [data-journey-row]`);
  assert.deepEqual(rows.map(row => row.getAttribute('data-journey-row')), [J, second]);
  const parts = row => [...row.children].map(node => node.getAttribute('data-field') ?? `link:${node.getAttribute('data-link')}`);
  assert.deepEqual(parts(rows[0]), ['link:journey', 'approval_state', 'link:task']);
  assert.deepEqual(parts(rows[1]), ['link:journey', 'approval_state']);
  assert.equal(rows[0].querySelector('[data-link="task"]').getAttribute('href'), `/tasks/${TK}`);
  assert.equal(rows[0].querySelector('[data-field="approval_state"]').getAttribute('data-value'), 'submitted');
  assert.equal(rows[1].querySelector('[data-field="approval_state"]').getAttribute('data-value'), 'not_approved');
  // No task status text, no proposal link and no other journey field.
  for (const row of rows) assert.equal(row.querySelectorAll('[data-link="proposal"], [data-field="created_at"], [data-field="status"]').length, 0);
});

test('AC13: each leave event during a held CC5 sends the newest text when the CC5 returns', async () => {
  const LEAVES = {
    thread: s => s.click(s.one(`[data-conversation-link="${C2}"]`)),
    pagehide: s => s.events.dispatchEvent(new Event('pagehide')),
    hidden: s => { s.document.visibilityState = 'hidden'; s.document.dispatchEvent(new Event('visibilitychange')); },
    link: s => s.click(s.document.querySelector('[data-navigation="/tasks"]')),
    close: s => s.screen.close(),
  };
  for (const [name, leave] of Object.entries(LEAVES)) {
    let release;
    const s = setup({routes: threadRoutes({[`/conversations/${C2}`]: read(log({conversation_id: C2, turns: [], draft: draft({text: 'B draft'})})),
      [`POST /conversations/${C}/draft`]: [(path, body) => new Promise(resolve => {
        release = () => resolve(receiptOf(receipt({status: 'saved', draft_version: 4}))(path, body));
      }), receiptOf(receipt({status: 'saved', draft_version: 5}))]})});
    await s.settle();
    s.type('older');
    await s.time.tick(1000);
    await s.settle();
    s.type('newest 초안');
    leave(s);
    await s.settle();
    // Never two CC5 in flight.
    assert.equal(s.posts(`/conversations/${C}/draft`).length, 1, name);
    release();
    await s.settle();
    await s.time.tick(5000);
    await s.settle();
    const saves = s.posts(`/conversations/${C}/draft`);
    assert.deepEqual(saves.map(save => [save.body.payload.text, save.body.expected_head, save.keepalive === true]),
      [['older', 3, false], ['newest 초안', 4, name !== 'thread']], name);
  }
});

/** A CC2 and CC5 stub that keeps the draft text and version as the owner does (AC4, AC9). The first CC2 is lost before the server. */
function draftServer({holdSave = false} = {}) {
  const server = {text: 'A stored draft', version: 3, turns: new Map(), releases: []};
  const saveDraft = (path, body) => {
    const answer = () => {
      if (body.expected_head !== server.version) return commandError('conflict', 'conversation_draft_conflict')(path, body);
      server.text = body.payload.text;
      server.version += 1;
      return receiptOf(receipt({status: 'saved', draft_version: server.version}))(path, body);
    };
    return holdSave ? new Promise(resolve => server.releases.push(() => resolve(answer()))) : answer();
  };
  let lost = false;
  const send = (path, body) => {
    if (!lost) { lost = true; return commandError('unavailable', null, 'unknown-external-response')(path, body); }
    if (!server.turns.has(body.request_id)) {
      server.turns.set(body.request_id, body);
      if (body.payload.draft_version === server.version) { server.text = ''; server.version += 1; }
    }
    return receiptOf(receipt({turn_id: T2, draft_version: server.version}))(path, body);
  };
  return {server, routes: threadRoutes({[`POST /conversations/${C}/draft`]: saveDraft, [`POST /conversations/${C}/turns`]: send,
    [`POST /conversation-turns/${T2}/answer`]: held})};
}

test('E90: after a lost send, an automatic save and an exact resend, the sent text is not the server draft', async () => {
  for (const name of ['save held', 'save finished', 'no save']) {
    const {server, routes} = draftServer({holdSave: name === 'save held'});
    const s = setup({routes});
    await s.settle();
    s.type('question to send');
    s.enter();
    await s.settle();
    if (name !== 'no save') { await s.time.tick(1000); await s.settle(); }
    s.enter();
    await s.settle();
    if (name === 'save held') {
      assert.equal(s.posts(`/conversations/${C}/turns`).length, 1, `${name}: the resend waits for the save`);
      server.releases.shift()();
      await s.settle();
    }
    // Release each later held save (the save that empties the draft after the receipt).
    while (server.releases.length) { server.releases.shift()(); await s.settle(); }
    await s.settle();
    const sends = s.posts(`/conversations/${C}/turns`);
    assert.equal(sends.length, 2, name);
    assert.deepEqual(sends[1].body, sends[0].body, name);
    assert.equal(server.turns.size, 1, name);
    assert.equal(s.box().value, '', name);
    assert.equal(server.text, '', name);
    if (name === 'no save') assert.equal(s.posts(`/conversations/${C}/draft`).length, 0, name);
  }
});

const NOTE_OF_B = 'long unsent note of tab B';
/** A CR2, CC2 and CC5 stub for two tabs: it keeps the draft and the turns as the owner does (AC4, AC9). `otherTab(text)` saves the draft
 * of tab B. `lose` ('before' or 'after' the server) loses the first CC2; `hold` keeps each response of that kind until `release()`. */
function twoTabs({lose = null, hold = null} = {}) {
  const server = {text: '', version: 0, head: 1, turns: new Map(), held: [], hold,
    otherTab(text = NOTE_OF_B) { server.text = text; server.version += 1; },
    release() { server.held.shift()(); }};
  let lost = lose;
  const reply = (kind, value) => server.hold === kind ? new Promise(resolve => server.held.push(() => resolve(value))) : value;
  const uncertain = commandError('unavailable', null, 'unknown-external-response');
  const cr2 = () => reply('read', read(log({head: server.head, draft: draft({state: server.text ? 'saved' : 'empty', version: server.version, text: server.text})})));
  const cc5 = (path, body) => {
    if (body.expected_head !== server.version) return reply('save', commandError('conflict', 'conversation_draft_conflict')(path, body));
    server.text = body.payload.text;
    server.version += 1;
    return reply('save', receiptOf(receipt({status: 'saved', draft_version: server.version}))(path, body));
  };
  const cc2 = (path, body) => {
    const now = lost, known = server.turns.has(body.request_id);
    lost = null;
    if (now === 'before') return reply('send', uncertain(path, body));
    if (!known) {
      server.turns.set(body.request_id, body);
      server.head += 1;
      if (body.payload.draft_version === server.version) { server.text = ''; server.version += 1; }
    }
    if (now === 'after') return reply('send', uncertain(path, body));
    return reply('send', receiptOf(receipt({status: known ? 'duplicate' : 'accepted', turn_id: T2, draft_version: server.version}))(path, body));
  };
  const empty = draft({state: 'empty', version: 0, text: ''});
  return {server, routes: threadRoutes({[`/conversations/${C}`]: cr2, [`/conversations/${C2}`]: read(log({conversation_id: C2, turns: [], draft: empty})),
    [`POST /conversations/${C}/draft`]: cc5, [`POST /conversations/${C}/turns`]: cc2, [`POST /conversation-turns/${T2}/answer`]: held})};
}
const draftSaves = s => s.posts(`/conversations/${C}/draft`).map(({body, keepalive}) => [body.expected_head, body.payload.text, keepalive === true]);
const showsConflict = s => s.one('[data-composer-message="conflict"]') !== null && s.one('[data-conflict-keep]') !== null && s.one('[data-conflict-load]') !== null;

test('E93: a send does not let the next save replace a draft that another tab stored', async () => {
  for (const [name, times, lose] of [['B saves one time', 1, null], ['B saves two times', 2, null], ['the first send is lost, then B saves', 1, 'before']]) {
    const {server, routes} = twoTabs({lose}), s = setup({routes});
    await s.settle();
    s.type('question of A');
    if (lose) { s.enter(); await s.settle(); }
    for (let index = 0; index < times; index++) server.otherTab();
    s.enter();
    await s.settle();
    s.type('n');
    await s.time.tick(1000);
    await s.settle();
    assert.equal(server.turns.size, 1, name);
    assert.equal(server.text, NOTE_OF_B, name);
    assert.ok(showsConflict(s), name);
    assert.equal(s.box().value, 'n', name);
    assert.deepEqual(draftSaves(s), [], name);
  }
  // Control: no save in B.
  const {server, routes} = twoTabs(), s = setup({routes});
  await s.settle();
  s.type('question of A');
  s.enter();
  await s.settle();
  s.type('n');
  await s.time.tick(1000);
  await s.settle();
  assert.deepEqual(draftSaves(s), [[1, 'n', false]]);
  assert.equal(server.text, 'n');
  assert.equal(s.one('[data-composer-message="conflict"]'), null);
});

test('E93: the next send does not empty a draft that another tab stored', async () => {
  const {server, routes} = twoTabs(), s = setup({routes});
  await s.settle();
  s.type('question of A');
  server.otherTab();
  s.enter();
  await s.settle();
  s.type('second question');
  s.enter();
  await s.settle();
  assert.equal(server.turns.size, 2);
  assert.equal(server.text, NOTE_OF_B);
  assert.ok(showsConflict(s));
});

test('E89: a conflict that the same lost send caused ends with its duplicate receipt', async () => {
  for (const withB of [false, true]) {
    const {server, routes} = twoTabs({lose: 'after'}), s = setup({routes});
    await s.settle();
    s.type('question one');
    s.enter();
    await s.settle();
    await s.time.tick(1000);
    await s.settle();
    assert.deepEqual(draftSaves(s), [[0, 'question one', false]]);
    if (withB) server.otherTab('B');
    s.enter();
    await s.settle();
    assert.equal(server.turns.size, 1);
    assert.equal(showsConflict(s), withB);
    s.type('next note');
    await s.time.tick(1000);
    await s.settle();
    assert.equal(showsConflict(s), withB);
    assert.deepEqual(draftSaves(s).slice(1), withB ? [] : [[1, 'next note', false]]);
    assert.equal(server.text, withB ? 'B' : 'next note');
  }
});

test('E93: a conflict choice does not use a CR2 read that started before it; a failed read gives the actions back', async () => {
  for (const action of ['keep', 'load']) {
    const {server, routes} = twoTabs(), s = setup({routes});
    await s.settle();
    server.otherTab('B1');
    s.type('Mine');
    await s.time.tick(1000);
    await s.settle();
    assert.ok(showsConflict(s), action);
    // A revalidation reads `B1`, and its response is late; tab B then saves `B2`.
    server.hold = 'read';
    await s.time.tick(15_000);
    await s.settle();
    assert.equal(server.held.length, 1, action);
    server.hold = null;
    server.otherTab('B2');
    s.click(s.one(`[data-conflict-${action}]`));
    server.release();
    await s.settle();
    assert.equal(s.box().value, action === 'keep' ? 'Mine' : 'B2', action);
    assert.deepEqual(draftSaves(s), action === 'keep' ? [[0, 'Mine', false], [2, 'Mine', false]] : [[0, 'Mine', false]], action);
    assert.ok(!showsConflict(s), action);
  }
  const {server, routes} = twoTabs();
  let down = false;
  const cr2 = routes[`/conversations/${C}`];
  const s = setup({routes: {...routes, [`/conversations/${C}`]: () => down ? readError('unavailable') : cr2()}});
  await s.settle();
  server.otherTab('B1');
  s.type('Mine');
  await s.time.tick(1000);
  await s.settle();
  down = true;
  s.click(s.one('[data-conflict-keep]'));
  await s.settle();
  assert.ok(showsConflict(s));
  down = false;
  s.click(s.one('[data-conflict-keep]'));
  await s.settle();
  assert.equal(server.text, 'Mine');
});

test('E93: load the stored draft together with a send keeps the draft of the other tab', async () => {
  for (const action of ['load', 'keep']) for (const sendFirst of [false, true]) for (const first of ['read', 'send']) {
    const name = `${action}, send first: ${sendFirst}, first response: ${first}`;
    const {server, routes} = twoTabs(), waiting = {read: [], send: []};
    let hold = false;
    /** Keep the response of `handler` until its list runs; the server has already run the request. */
    const late = (kind, handler) => (...args) => {
      const value = handler(...args);
      return hold ? new Promise(resolve => waiting[kind].push(() => resolve(value))) : value;
    };
    const cr2 = `/conversations/${C}`, cc2 = `POST /conversations/${C}/turns`;
    const s = setup({routes: {...routes, [cr2]: late('read', routes[cr2]), [cc2]: late('send', routes[cc2])}});
    await s.settle();
    server.otherTab();
    s.type('Mine');
    await s.time.tick(1000);
    await s.settle();
    assert.ok(showsConflict(s), name);
    hold = true;
    const choose = () => s.click(s.one(`[data-conflict-${action}]`));
    if (sendFirst) { s.enter(); choose(); } else { choose(); s.enter(); }
    await s.settle();
    assert.deepEqual([waiting.read.length, waiting.send.length], [1, 1], name);
    hold = false;
    for (const kind of [first, first === 'read' ? 'send' : 'read']) { waiting[kind].shift()(); await s.settle(); }
    await s.time.tick(5000);
    await s.settle();
    assert.deepEqual([...server.turns.values()].map(body => body.payload.input), ['Mine'], name);
    if (action === 'load') {
      assert.deepEqual([server.text, server.version], [NOTE_OF_B, 1], name);
      assert.deepEqual(draftSaves(s), [[0, 'Mine', false]], name);
      assert.ok(s.box().value === NOTE_OF_B || showsConflict(s), name);
    } else {
      // Control: "keep mine" lets this tab replace the stored draft, and the sent text is no longer a draft.
      assert.deepEqual(draftSaves(s), [[0, 'Mine', false], [1, '', false]], name);
      assert.deepEqual([server.text, s.box().value], ['', ''], name);
    }
  }
});

test('E93: load the stored draft together with a send keeps an equal draft of the other tab', async () => {
  for (const lose of [null, 'after']) for (const action of ['load', 'keep']) for (const sendFirst of [false, true]) for (const first of ['read', 'send']) {
    const name = `${lose ? 'duplicate' : 'accepted'} receipt, ${action}, send first: ${sendFirst}, first response: ${first}`;
    const {server, routes} = twoTabs({lose}), waiting = {read: [], send: []};
    let hold = false;
    /** Keep the response of `handler` until its list runs; the server has already run the request. */
    const late = (kind, handler) => (...args) => {
      const value = handler(...args);
      return hold ? new Promise(resolve => waiting[kind].push(() => resolve(value))) : value;
    };
    const cr2 = `/conversations/${C}`, cc2 = `POST /conversations/${C}/turns`;
    const s = setup({routes: {...routes, [cr2]: late('read', routes[cr2]), [cc2]: late('send', routes[cc2])}});
    await s.settle();
    s.type('Mine');
    // The server accepts the first send, and its response is lost: the later send is its exact resend.
    if (lose) { s.enter(); await s.settle(); }
    server.otherTab('Mine');
    const stored = lose ? 2 : 1;
    await s.time.tick(1000);
    await s.settle();
    assert.ok(showsConflict(s), name);
    assert.deepEqual([server.text, server.version], ['Mine', stored], name);
    hold = true;
    const choose = () => s.click(s.one(`[data-conflict-${action}]`));
    if (sendFirst) { s.enter(); choose(); } else { choose(); s.enter(); }
    await s.settle();
    assert.deepEqual([waiting.read.length, waiting.send.length], [1, 1], name);
    hold = false;
    for (const kind of [first, first === 'read' ? 'send' : 'read']) { waiting[kind].shift()(); await s.settle(); }
    await s.time.tick(5000);
    await s.settle();
    assert.deepEqual([...server.turns.values()].map(body => body.payload.input), ['Mine'], name);
    if (action === 'load') {
      assert.deepEqual([server.text, server.version], ['Mine', stored], name);
      assert.deepEqual(draftSaves(s), [[0, 'Mine', false]], name);
      assert.ok(s.box().value === 'Mine' || showsConflict(s), name);
    } else {
      assert.deepEqual(draftSaves(s), [[0, 'Mine', false], [stored, '', false]], name);
      assert.deepEqual([server.text, s.box().value], ['', ''], name);
    }
  }
});

const PAGE_LEAVES = {
  pagehide: s => s.events.dispatchEvent(new Event('pagehide')),
  hidden: s => { s.document.visibilityState = 'hidden'; s.document.dispatchEvent(new Event('visibilitychange')); },
  link: s => s.click(s.document.querySelector('[data-navigation="/tasks"]')),
  close: s => s.screen.close(),
};

test('AC14: a leave after a receipt and before its CR2 result saves the new text after one CR2 read of its own', async () => {
  const leaves = {thread: s => s.click(s.one(`[data-conversation-link="${C2}"]`)), ...PAGE_LEAVES};
  for (const [name, leave] of Object.entries(leaves)) for (const withB of [false, true]) {
    const {server, routes} = twoTabs(), s = setup({routes});
    await s.settle();
    s.type('question of A');
    if (withB) server.otherTab();
    server.hold = 'read';
    s.enter();
    await s.settle();
    s.type('late note');
    const before = s.gets(`/conversations/${C}`).length;
    leave(s);
    await s.settle();
    assert.equal(s.gets(`/conversations/${C}`).length, before + 1, name);
    assert.deepEqual(draftSaves(s), [], name);
    while (server.held.length) { server.release(); await s.settle(); }
    assert.deepEqual(draftSaves(s), withB ? [] : [[1, 'late note', name !== 'thread']], name);
    assert.equal(server.text, withB ? NOTE_OF_B : 'late note', name);
  }
});

test('AC14: a page leave reaches a thread that is not active', async () => {
  for (const pending of ['save', 'send']) for (const [name, leave] of Object.entries({...PAGE_LEAVES, none: () => {}})) {
    const where = `${pending}, ${name}`;
    const {server, routes} = twoTabs({hold: pending, lose: pending === 'send' ? 'before' : null}), s = setup({routes});
    await s.settle();
    s.type('older');
    if (pending === 'save') {
      await s.time.tick(1000);
      await s.settle();
      s.type('newest');
    } else s.enter();
    await s.settle();
    s.click(s.one(`[data-conversation-link="${C2}"]`));
    await s.settle();
    leave(s);
    await s.settle();
    assert.equal(server.held.length, 1, `${where}: one request in flight`);
    const before = draftSaves(s).length;
    server.hold = null;
    server.release();
    await s.settle();
    await s.time.tick(5000);
    await s.settle();
    // One save of the newest text; `keepalive` only after a page leave.
    assert.deepEqual(draftSaves(s).slice(before).map(([, text, keepalive]) => [text, keepalive]),
      [[pending === 'save' ? 'newest' : 'older', name !== 'none']], where);
    // Control: the open thread has no changed text (E94).
    assert.equal(s.posts(`/conversations/${C2}/draft`).length, 0, where);
  }
});

const AR3 = `/answers/${A}/enrichments?synthetic=false`;
const GAP_TEXT = 'Knowledge gap: Published information is missing';
/** The gap text, the number of enrichment links and the number of AR3 reads. */
const gapOf = (s, scope = '[data-turn-research]') => [s.text(`${scope} [data-field="gap"]`), s.all('[data-link="enrichment"]').length, s.gets(AR3).length];
const gapBody = gap => read(enrichments({gap}));

test('AC13: the gap shows when an answer that was in progress ends', async () => {
  let state = 'preparing';
  const routes = threadRoutes({[`/conversations/${C}`]: () => read(log({turns: [turn({state, answer_id: A})]})),
    [AR3]: () => gapBody(state === 'preparing' ? null : 'missing_published_information')});
  const s = setup({routes});
  await s.settle();
  assert.equal(gapOf(s)[1], 0);
  state = 'partial';
  await s.time.tick(POLL_MS);
  await s.settle();
  const ended = gapOf(s);
  assert.deepEqual(ended.slice(0, 2), [GAP_TEXT, 1]);
  await s.time.tick(60_000);
  await s.settle();
  assert.deepEqual(gapOf(s), ended);
  // Control: a turn that is final at the first read makes exactly one AR3 read.
  const final = setup({routes});
  await final.settle();
  await final.time.tick(60_000);
  await final.settle();
  assert.deepEqual(gapOf(final), [GAP_TEXT, 1, 1]);
});

test('AC13: the standalone answer shows the gap when the answer ends', async () => {
  let status = 'in_progress';
  const s = setup({view: 'answer', id: A, routes: {[`/answers/${A}?synthetic=false`]: () => governed(page({status, usable: false}))(),
    [AR3]: () => gapBody(status === 'in_progress' ? null : 'missing_published_information')}});
  await s.settle();
  assert.equal(gapOf(s, '[data-answer-research]')[1], 0);
  status = 'empty';
  for (let index = 0; index < 2; index++) { await s.time.tick(15_000); await s.settle(); }
  assert.deepEqual(gapOf(s, '[data-answer-research]'), [GAP_TEXT, 1, 2]);
});

test('AC13: an older AR3 response does not replace a newer one, and a turn that comes back shows its research status', async () => {
  let state = 'preparing';
  const late = [];
  const s = setup({routes: threadRoutes({[`/conversations/${C}`]: () => read(log({turns: [turn({state, answer_id: A})]})),
    [AR3]: () => { const body = gapBody(state === 'preparing' ? null : 'missing_published_information'); return new Promise(resolve => late.push(() => resolve(body))); }})});
  await s.settle();
  state = 'partial';
  await s.time.tick(POLL_MS);
  await s.settle();
  assert.equal(late.length, 2);
  for (const index of [1, 0]) { late[index](); await s.settle(); }
  assert.deepEqual(gapOf(s), [GAP_TEXT, 1, 2]);

  let shown = true;
  const back = setup({routes: threadRoutes({[`/conversations/${C}`]: () => read(log({turns: shown ? [turn()] : []}))})});
  await back.settle();
  for (const value of [false, true]) { shown = value; await back.time.tick(15_000); await back.settle(); }
  assert.deepEqual(gapOf(back).slice(0, 2), [GAP_TEXT, 1]);
});

// ----- sign-off: facts that the edited tests of the retired pages no longer check -----

/** The inline sources, the turn inspector and the standalone answer of one turn and its answer, in `locale`. */
async function answerViews({locale = 'en', input = turn().input, answerChanges = {}, context = sources().context, turnChanges = {}} = {}) {
  const thread = setup({locale, search: `?turn=${T1}`, routes: threadRoutes({[`/conversations/${C}`]: read(log({turns: [turn({input, ...turnChanges})]})),
    '/conversations': read(list([item({title: null, first_input: input})])),
    [`/conversation-turns/${T1}`]: governed(sources({input, context, ...turnChanges, answer: answer(answerChanges)}))})});
  const single = setup({locale, view: 'answer', id: A, routes: {[`/answers/${A}?synthetic=false`]: governed(page({question: input, ...answerChanges})),
    [`/answers/${A}/enrichments?synthetic=false`]: read(enrichments())}});
  for (const s of [thread, single]) await s.settle();
  return {thread, single, views: [['inline', thread.one(`[data-turn="${T1}"]`)], ['inspector', thread.inspector], ['standalone', single.root]]};
}

/** Give the element stub an `innerHTML` setter that makes elements from tags, as a browser does, while `run` runs. The stub refuses
 * `innerHTML`; with this setter, a screen that writes markup makes a real element, so the "no element" assertions can fail. */
async function withMarkupElements(run) {
  const prototype = Object.getPrototypeOf(createDocument().body), refused = Object.getOwnPropertyDescriptor(prototype, 'innerHTML');
  Object.defineProperty(prototype, 'innerHTML', {configurable: true, get() { return this.textContent; }, set(html) {
    this.replaceChildren();
    for (const part of String(html).split(/(<\/?[a-z][^>]*>)/i)) {
      const tag = part.match(/^<([a-z]+)/i);
      if (tag) this.append(this.ownerDocument.createElement(tag[1]));
      else if (!part.startsWith('</')) this.append(part);
    }
  }});
  try { await run(); } finally { Object.defineProperty(prototype, 'innerHTML', refused); }
}

test('AC15: a finding name, a finding value and a question that hold markup show as text in the three answer views, never as elements', async () => {
  const MARKUP = '<img src=x onerror=1><script>alert(1)</script>';
  const LABEL = `${MARKUP}name`, VALUE = `${MARKUP}value`, QUESTION = `${MARKUP}question`, EARLIER = `${MARKUP}earlier`;
  const elements = node => ['img', 'script'].flatMap(tag => node.querySelectorAll(tag)).map(found => found.tagName);
  const field = (node, key) => node.querySelector(`[data-field="${key}"]`)?.textContent;
  await withMarkupElements(async () => {
    // Control: the stub makes elements from markup here, so the checks below can fail.
    const probe = createDocument();
    probe.body.innerHTML = MARKUP;
    assert.deepEqual(elements(probe.body), ['IMG', 'SCRIPT']);
    for (const [locale, name, value, question] of [['en', 'Finding name', 'Value', 'Question'], ['ko', '발견 사항 이름', '값', '질문']]) {
      const {thread, single, views} = await answerViews({locale, input: QUESTION, answerChanges: {findings: [finding({label: LABEL, value: VALUE})]},
        context: {...sources().context, members: [member({input: EARLIER})]}});
      const check = step => {
        for (const [view, node] of views) {
          const where = `${view} ${locale} ${step}`, entry = node.querySelector('[data-support-id]');
          assert.equal(field(entry, 'label'), `${name}: ${LABEL}`, where);
          assert.equal(field(entry, 'value'), `${value}: ${VALUE}`, where);
          assert.equal(field(node, view === 'standalone' ? 'question' : 'input'), `${question}: ${QUESTION}`, where);
          if (view !== 'standalone') assert.equal(field(node.querySelector('[data-context-member]'), 'input'), `${question}: ${EARLIER}`, where);
        }
        assert.equal(thread.text('[data-turn-input]'), QUESTION, `${locale} ${step}`);
        assert.equal(thread.text('[data-conversation-link]'), QUESTION, `${locale} ${step}`);
        for (const s of [thread, single]) assert.deepEqual(elements(s.document.body), [], `${locale} ${step}`);
      };
      check('first display');
      // The labels are written again on a language change (a second write path).
      for (const s of [thread, single]) { s.translator.set(locale === 'en' ? 'ko' : 'en'); s.translator.set(locale); }
      check('after a language change');
    }
  });
});

test('AC15: the three answer views show the external search limit, the cost link and the saved search link of the answer', async () => {
  const operation = '60000000-0000-4000-8000-000000000001', result = '70000000-0000-4000-8000-000000000001';
  const texts = {en: ['No external search or enrichment', 'A question gives no approval, scope, task or spending authority.', 'Costs of this answer',
    'Open the saved knowledge search of this answer'],
  ko: ['외부 검색이나 보강이 없습니다', '질문은 승인, 범위, 작업 또는 지출 권한을 주지 않습니다.', '이 답변의 비용', '이 답변의 저장된 지식 검색 열기']};
  for (const [locale, [limit, authority, costs, search]] of Object.entries(texts)) {
    const {views} = await answerViews({locale, answerChanges: {operation_id: operation, query_result_id: result,
      limits: ['not_complete_market_coverage', 'no_external_search_or_enrichment']}});
    for (const [view, node] of views) {
      const where = `${view} ${locale}`;
      assert.ok(node.querySelector('[data-field="limits"]').textContent.includes(limit), where);
      assert.equal(node.querySelector('[data-no-authority]').textContent, authority, where);
      assert.ok(node.querySelector('[data-field="input_support_ids"]').textContent.includes(SU), where);
      for (const [attribute, text, href] of [['data-answer-costs', costs, `/costs/${operation}`], ['data-answer-query', search, `/knowledge/results/${result}`]]) {
        const link = node.querySelector(`[${attribute}]`);
        assert.deepEqual([link.tagName, link.textContent, link.getAttribute('href')], ['A', text, href], where);
      }
    }
  }
});

test('AC15: the enrichment action of an answer with a gap has its visible text in the conversation and on the standalone answer', async () => {
  for (const [locale, text] of [['en', 'Propose bounded enrichment for this answer'], ['ko', '이 답변에 대해 범위가 정해진 보강 제안']]) {
    const {thread, single} = await answerViews({locale});
    for (const [name, link] of [['inline', thread.one(`[data-turn="${T1}"] [data-link="enrichment"]`)], ['standalone', single.one('[data-link="enrichment"]')]]) {
      assert.deepEqual([link?.tagName, link?.textContent, link?.getAttribute('href')], ['A', text, `/knowledge/answers/${A}/enrichment/new`], `${name} ${locale}`);
    }
  }
});

test('AC15: an answer without a finding says so in visible text in the three answer views', async () => {
  // The values of a real empty answer: tests/test_conversation_http.py reads the same ones through the server.
  const empty = {status: 'empty', reason: 'no_permitted_published_facts', usable: false, limitation: 'missing_information', findings: [], finding_count: 0,
    withheld_reason: null, input_support_ids: [], input_support_count: 0, selected_support_ids: []};
  const lines = {en: {status: 'Status: No permitted published facts', reason: 'Reason: No permitted published facts match the question.',
    limitation: 'Limitation: Information is missing', finding_count: 'Finding count: 0'},
  ko: {status: '상태: 허용된 게시 사실이 없습니다', reason: '사유: 질문에 맞는 허용된 게시 사실이 없습니다.', limitation: '한계: 정보가 누락되었습니다',
    finding_count: '발견 사항 수: 0'}};
  for (const locale of ['en', 'ko']) {
    const {views} = await answerViews({locale, answerChanges: empty, turnChanges: {state: 'partial'}});
    for (const [view, node] of views) {
      assert.equal(node.querySelectorAll('[data-support-id]').length, 0, `${view} ${locale}`);
      const part = view === 'standalone' ? node : node.querySelector('[data-turn-answer]');
      for (const [key, text] of Object.entries(lines[locale])) assert.equal(part.querySelector(`[data-field="${key}"]`)?.textContent, text, `${view} ${locale}`);
    }
  }
});
