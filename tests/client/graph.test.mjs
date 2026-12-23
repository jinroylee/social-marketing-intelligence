/** S18 graph screen (`graph.mjs`) through the harness of `graph-screen.mjs`. */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';

import {catalogs} from '../../src/smi_review/static/client/catalogs.mjs';
import {RETRY} from '../../src/smi_review/static/client/registry.mjs';
import {entityName, entityShape, graphUrl, pageQuery, parseFilterForm, parseSearchForm, readGraphUrl, relationshipLine,
  relationshipName, sourceHref} from '../../src/smi_review/static/client/graph.mjs';
import {ID, REL, SEARCH, serve} from './graph-state-check.mjs';
import {event} from './graph-dom.mjs';
import {HEADER, ORIGIN, OTHER, START, T, en, errorEnvelope, field, hex, setup, sourceFree, submit} from './graph-screen.mjs';

// AC2 URL ----------------------------------------------------------------------------------------------------------------------

test('AC2 E22 E25 E29 E30 E39 E118 the URL keys search and select; each invalid or repeated key is dropped', () => {
  const entity = `e:${hex(1)}`;
  assert.deepEqual(readGraphUrl(`?search=${SEARCH}&select=${entity}`), {search: SEARCH, select: {kind: 'entity', id: hex(1)}});
  // E22: a select of 70 hex is dropped; the search opens.
  assert.deepEqual(readGraphUrl(`?search=${SEARCH}&select=e:${'a'.repeat(70)}`), {search: SEARCH, select: null});
  // E25: search twice; select with an x: prefix; another key is ignored.
  assert.deepEqual(readGraphUrl(`?search=${SEARCH}&search=${SEARCH}`), {search: null, select: null});
  assert.deepEqual(readGraphUrl(`?search=${SEARCH}&select=x:${hex(1)}`), {search: SEARCH, select: null});
  assert.deepEqual(readGraphUrl(`?search=${SEARCH}&utm=1`), {search: SEARCH, select: null});
  // E29: upper-case hex; E30: 32 hex without hyphens; E39: a path in the search key.
  assert.deepEqual(readGraphUrl(`?search=${SEARCH}&select=e:${hex(1).toUpperCase().replace(/^0/, 'A')}`), {search: SEARCH, select: null});
  assert.deepEqual(readGraphUrl(`?search=${SEARCH.replaceAll('-', '')}`), {search: null, select: null});
  assert.deepEqual(readGraphUrl('?search=../../api/v1/graph/searches'), {search: null, select: null});
  // E118: locale and search; select without search; select twice.
  assert.deepEqual(readGraphUrl(`?search=${SEARCH}&locale=ko`), {search: SEARCH, select: null});
  assert.deepEqual(readGraphUrl(`?select=${entity}`), {search: null, select: null});
  assert.deepEqual(readGraphUrl(`?search=${SEARCH}&select=${entity}&select=e:${hex(2)}`), {search: SEARCH, select: null});
  // An author assertion relationship ID is an owner UUID; an upper-case UUID is not.
  assert.deepEqual(readGraphUrl(`?search=${SEARCH}&select=r:${OTHER}`).select, {kind: 'relationship', id: OTHER});
  assert.equal(readGraphUrl(`?search=${SEARCH}&select=r:${'abcdef01-2222-4333-8444-555555555555'.toUpperCase()}`).select, null);
  assert.equal(graphUrl('/knowledge/graph', {search: SEARCH, select: entity, locale: 'ko'}), `/knowledge/graph?search=${SEARCH}&select=${encodeURIComponent(entity)}&locale=ko`);
});

test('E39 E30 an invalid search key opens no search and sends no read; E118 the locale key stays', async () => {
  for (const path of ['/knowledge/graph?search=../../api/v1/graph/searches', `/knowledge/graph?search=${SEARCH.replaceAll('-', '')}`]) {
    const s = setup({path});
    await s.settle();
    assert.deepEqual(s.calls, []);
    assert.equal(s.screen.state.search, null);
    assert.equal(s.canvas().hasAttribute('hidden'), true);
  }
  const s = setup({path: `/knowledge/graph?search=${SEARCH}&locale=ko&utm=1`, locale: 'ko'});
  await s.settle();
  assert.equal(s.screen.state.search.id, SEARCH);
  s.click(s.row(`e:${ID.A}`).querySelectorAll('button')[0]);
  assert.equal(s.place.href, `${ORIGIN}/knowledge/graph?search=${SEARCH}&select=e%3A${ID.A}&locale=ko`);
});

// Open, header and seed ---------------------------------------------------------------------------------------------------------

test('AC4 AC7 opening a search reads GR1, then the freshness replay reads seed page 1; the header shows GR1 values', async () => {
  const s = setup();
  await s.settle();
  assert.deepEqual(s.calls, [`GET /graph/searches/${SEARCH}`, `GET /graph/searches/${SEARCH}/pages?generation=1`]);
  assert.deepEqual(s.nodes().sort(), [ID.A, ID.B].sort());
  assert.deepEqual(s.rows(), [`e:${ID.A}`, `e:${ID.B}`].sort((a, b) => (a < b ? -1 : 1)));
  const header = s.q('[data-graph-header]').textContent;
  assert.ok(header.includes('local-marketer'), header);
  assert.ok(header.includes(catalogs.en['graph.producer.human']));
  assert.ok(header.includes(T('graph.note.identity')));
  assert.equal(s.q('[data-graph-original]').getAttribute('href'), '/knowledge/results/22222222-3333-4444-8555-666666666666');
  // Near miss: the seed has a cursor, so Load more is offered for the seed in the list.
  assert.ok(s.control(s.q('[data-graph-list]'), 'loadMore'));
  assert.equal(s.place.href, `${ORIGIN}/knowledge/graph?search=${SEARCH}`);
});

test('AC4 E102 a GR1 include_synthetic true sends synthetic=true on every PR read and shows the synthetic note', async () => {
  const s = setup({server: {header: HEADER({include_synthetic: true})}});
  await s.settle();
  assert.deepEqual(s.pageReads(), [`GET /graph/searches/${SEARCH}/pages?generation=1&synthetic=true`]);
  assert.ok(s.q('[data-graph-synthetic]'));
  assert.equal(s.q('[data-graph-original]').getAttribute('href'), '/knowledge/results/22222222-3333-4444-8555-666666666666?include_synthetic=yes');
});

// GC1 form (AC3) ---------------------------------------------------------------------------------------------------------------

test('E101 the search form converts fields as the base form and refuses out-of-range values before a send', () => {
  const base = {text: '🙂'.repeat(300), platforms: 'tiktok, ,x', namespaces: '', kinds: ['brand'], captured_from: '', captured_to: '',
    member_limit: '', entity_limit: '', neighbor_limit: '', include_synthetic: false};
  assert.deepEqual(parseSearchForm(base).payload, {text: '🙂'.repeat(300), platforms: ['tiktok', 'x'], namespaces: [], kinds: ['brand'],
    captured_from: null, captured_to: null, member_limit: 100, entity_limit: 50, neighbor_limit: 20, include_synthetic: false});
  assert.deepEqual(parseSearchForm({...base, platforms: Array.from({length: 11}, (_, i) => `p${i}`).join(',')}).errors, ['platforms']);
  assert.deepEqual(parseSearchForm({...base, namespaces: 'n'.repeat(101)}).errors, ['namespaces']);
  assert.deepEqual(parseSearchForm({...base, namespaces: 'n'.repeat(100)}).payload.namespaces, ['n'.repeat(100)]);
  assert.deepEqual(parseSearchForm({...base, text: '🙂'.repeat(501)}).errors, ['text']);
  assert.deepEqual(parseSearchForm({...base, captured_from: '2'.repeat(41)}).errors, ['captured_from']);
  for (const value of ['0', '101', '05', '1e2', '-1', 'x']) assert.deepEqual(parseSearchForm({...base, member_limit: value}).errors, ['member_limit'], value);
  assert.deepEqual(parseSearchForm({...base, neighbor_limit: '51'}).errors, ['neighbor_limit']);
  assert.equal(parseSearchForm({...base, neighbor_limit: '50'}).payload.neighbor_limit, 50);
});

test('E100 AC3 a lost GC1 response keeps the request ID for the same payload; an edit makes a new one; a double click sends one', async () => {
  const deferred = () => { let resolve; const promise = new Promise(yes => { resolve = yes; }); return {promise, resolve}; };
  const s = setup({path: '/knowledge/graph', server: {command: body => (body.payload.text === 'lose' ? 'lost'
    : [200, {...sourceFree({status: s.commands.length > 2 ? 'saved' : 'duplicate', search_id: SEARCH}, 'command'), request_id: body.request_id}])}});
  await s.settle();
  field(s, '[data-graph-search]', 'text').value = 'lose';
  submit(s, '[data-graph-search]');
  await s.settle();
  assert.ok(s.q('[data-graph-search-status]').textContent.includes(T('graph.search.uncertain')));
  s.click(s.control(s.q('[data-graph-search]'), 'resend'));
  await s.settle();
  assert.equal(s.commands.length, 2);
  assert.equal(s.commands[0].request_id, s.commands[1].request_id);
  assert.deepEqual(Object.keys(s.commands[0]).sort(), ['payload', 'request_id']);
  // An edited text gets a new request ID; a double click sends one request.
  field(s, '[data-graph-search]', 'text').value = 'aster';
  const held = deferred();
  s.server.hold['/graph/searches'] = held;
  submit(s, '[data-graph-search]');
  submit(s, '[data-graph-search]');
  held.resolve();
  await s.settle();
  assert.equal(s.commands.length, 3);
  assert.notEqual(s.commands[2].request_id, s.commands[1].request_id);
  assert.equal(s.screen.state.search.id, SEARCH);
  assert.equal(s.place.href, `${ORIGIN}/knowledge/graph?search=${SEARCH}`);
  // After a 200 result the same payload gets a new request ID.
  s.screen.close();
});

test('P03 AC3 a 400 with a GC1 reason keeps the inputs and shows the reason text with graph.search.retry', async () => {
  const s = setup({path: '/knowledge/graph', server: {command: body => [400, {...errorEnvelope('invalid_request', RETRY.NEW_HUMAN_REQUEST, 'invalid_graph_scope', 'command'), request_id: body.request_id}]}});
  await s.settle();
  field(s, '[data-graph-search]', 'captured_from').value = 'yesterday';
  submit(s, '[data-graph-search]');
  await s.settle();
  const shown = s.q('[data-graph-search-status]').textContent;
  assert.equal(shown, `${T('graph.reason.invalid_graph_scope')} ${T('graph.search.retry')}`);
  assert.equal(field(s, '[data-graph-search]', 'captured_from').value, 'yesterday');
  assert.equal(s.screen.state.search, null);
});

test('E101 a form value out of range shows graph.search.range on its field and sends nothing', async () => {
  const s = setup({path: '/knowledge/graph'});
  await s.settle();
  field(s, '[data-graph-search]', 'platforms').value = Array.from({length: 11}, (_, i) => `p${i}`).join(',');
  submit(s, '[data-graph-search]');
  await s.settle();
  assert.deepEqual(s.commands, []);
  const errors = s.q('[data-graph-search]').querySelectorAll('[data-graph-field-error]').filter(node => node.textContent);
  assert.deepEqual(errors.map(node => node.getAttribute('data-graph-field-error')), ['platforms']);
  assert.equal(errors[0].textContent, T('graph.search.range'));
});

// Expand, collapse, Load more and the list (AC6, AC10) ------------------------------------------------------------------------

test('E14 E129 list-only traversal: Expand A sends root A; the root row has Collapse; c on a non-root says notRoot and changes nothing', async () => {
  const s = setup();
  await s.settle();
  assert.ok(!s.pageReads().some(call => call.includes('root=')), 'the seed read has no root');
  s.click(s.control(s.row(`e:${ID.A}`), 'expand'));
  await s.settle();
  const branchRead = s.reads.at(-1);
  assert.equal(branchRead.query.root, ID.A);
  assert.equal(branchRead.query.relationship_limit, '20');
  assert.equal(branchRead.query.node_limit, '21');
  assert.ok(s.nodes().includes(ID.n) && s.nodes().includes(ID.m));
  assert.ok(s.control(s.row(`e:${ID.A}`), 'collapse'), 'the root row has Collapse');
  assert.ok(s.control(s.row(`e:${ID.A}`), 'loadMore'), 'the root row has Load more of its branch');
  // Load more of A from its row; the cursor of page 1 goes with the read.
  s.click(s.control(s.row(`e:${ID.A}`), 'loadMore'));
  await s.settle();
  assert.equal(s.reads.at(-1).query.cursor, 'A:1:before');
  assert.ok(s.nodes().includes(ID.k));
  // Select n (a member of A, not a root) and press c on its row.
  s.click(s.control(s.row(`e:${ID.n}`), 'select'));
  const before = s.screen.state;
  s.key(s.row(`e:${ID.n}`), 'c');
  assert.equal(s.screen.state, before);
  assert.equal(s.live(), T('graph.notice.notRoot'));
  // Select A (the root) and press c: the branch collapses.
  s.click(s.control(s.row(`e:${ID.A}`), 'select'));
  s.key(s.row(`e:${ID.A}`), 'c');
  await s.settle();
  assert.equal(s.screen.state.order.length, 0);
  assert.ok(s.live().includes(T('graph.announce.collapsed')));
  assert.deepEqual(s.nodes().sort(), [ID.A, ID.B].sort());
  // Pin and unpin from the row.
  s.click(s.control(s.row(`e:${ID.B}`), 'pin'));
  assert.equal(s.screen.state.geometry[ID.B].pinned, true);
  assert.ok(s.control(s.row(`e:${ID.B}`), 'unpin'));
  s.click(s.control(s.row(`e:${ID.B}`), 'unpin'));
  assert.equal(s.screen.state.geometry[ID.B].pinned, false);
});

test('E129 Retry after a failed branch read is on the root row; it sends the same query and the announcement says retried', async () => {
  let fail = true;
  const s = setup({server: {page: read => (read.query.root && fail ? (fail = false, 'lost') : serve(s.world, read))}});
  await s.settle();
  s.click(s.control(s.row(`e:${ID.A}`), 'expand'));
  await s.settle();
  assert.ok(s.live().includes(T('graph.announce.failed')));
  const target = s.q('[data-graph-targets]').querySelectorAll('[data-graph-notice]').find(node => node.getAttribute('data-graph-notice') === 'failed');
  assert.ok(target.textContent.startsWith(T('graph.branch.failed')));
  assert.equal(s.control(s.row(`e:${ID.A}`), 'reload'), undefined);
  s.click(s.control(s.row(`e:${ID.A}`), 'retry'));
  await s.settle();
  const [first, second] = s.reads.filter(read => read.query.root === ID.A);
  assert.deepEqual(second.query, first.query);
  assert.ok(s.live().includes(T('graph.announce.retried')), s.live());
});

test('E84 E131 the list shows 50 rows a page, entities in keyboard order then relationships by ID, and clamps the page', async () => {
  const seed = Array.from({length: 80}, (_, i) => hex(i + 1));
  const links = seed.slice(1, 41).map((id, i) => ({relationship_id: hex(1000 + i), source: seed[0], target: id, predicate: 'author_account', basis: 'observed'}));
  const removed = new Set();
  const node = id => ({entity_id: id, label: `item-${id.slice(-3)}`, basis: 'observed', identity: {platform: 'test', namespace: 'public', kind: 'account', native_id: id.slice(-6)}});
  const governed = (read, data) => ({kind: 'read', content_state: 'governed', checked_at: '2026-10-01T00:00:00+00:00', display_valid_until: '2026-10-01T00:10:00+00:00',
    frontier: {knowledge: removed.size ? 'after' : 'before'}, data: {search_id: read.search, root_id: read.query.root ?? null, generation: Number(read.query.generation),
      branch_id: read.query.root ? 'branch-0' : null, unavailable_ids: {entity_ids: [], relationship_ids: []}, memberships: {}, cursor: null, status: 'ok', nodes: [], relationships: [], ...data}});
  const s = setup({server: {page: read => (read.query.root
    ? governed(read, {nodes: [], relationships: links, memberships: {'branch-0': {entity_ids: [seed[0], ...links.map(link => link.target)], relationship_ids: links.map(link => link.relationship_id)}}})
    : governed(read, {nodes: seed.filter(id => !removed.has(id)).map(node)}))}});
  await s.settle();
  s.node(seed[0]).focus();
  s.key(s.node(seed[0]), 'e');
  await s.settle();
  const all = [];
  const pages = [];
  for (let page = 0; page < 3; page++) {
    pages.push(s.rows().length);
    all.push(...s.rows());
    const next = s.q('[data-graph-list-nav]').querySelectorAll('button').find(button => button.getAttribute('data-graph-list') === 'next');
    if (page < 2) s.click(next); else assert.equal(next.disabled, true, 'Next is not offered on page 3');
  }
  assert.deepEqual(pages, [50, 50, 20]);
  assert.ok(s.q('[data-graph-list-nav]').textContent.includes('3'));
  assert.ok(all.length === 120 && all.slice(0, 80).every(row => row.startsWith('e:')) && all.slice(80).every(row => row.startsWith('r:')));
  assert.deepEqual(all.slice(80), [...all.slice(80)].sort());
  // Withdrawal of 30 seed entities while on page 3: the replay removes them and the page index is clamped to the last page.
  for (const id of seed.slice(45, 75)) removed.add(id);
  s.events.dispatchEvent(new Event('focus'));
  await s.settle();
  assert.equal(s.screen.state.listPage, 1);
  assert.equal(s.rows().length, 40);
});

test('E02 E03 E06 E122 labels show exactly; names and rows of equal labels differ by identity text', async () => {
  const labels = ['aster', 'asterisk', 'Café', 'Cafe\u0301', '新', '新는', 'Aster', 'Aster'];
  const kinds = ['account', 'account', 'account', 'account', 'account', 'account', 'account', 'brand'];
  const seed = labels.map((_, i) => hex(i + 1));
  const s = setup({server: {page: read => ({kind: 'read', content_state: 'governed', checked_at: '2026-10-01T00:00:00+00:00',
    display_valid_until: '2026-10-01T00:10:00+00:00', frontier: {knowledge: 'f'}, data: {search_id: read.search, root_id: null,
      generation: Number(read.query.generation), branch_id: null, status: 'ok', unavailable_ids: {entity_ids: [], relationship_ids: []}, memberships: {},
      cursor: null, relationships: [], nodes: seed.map((id, i) => ({entity_id: id, label: labels[i], basis: 'observed',
        identity: kinds[i] === 'brand' ? {kind: 'brand', reference_id: 'brand-aster'} : {platform: 'test', namespace: 'public', kind: 'account', native_id: `n${i}`}}))}})}});
  await s.settle();
  const shown = seed.map(id => s.node(id).querySelector('[data-graph-node-label]').textContent);
  assert.deepEqual(shown, labels);
  assert.notEqual(shown[2], shown[3]);
  const names = seed.map(id => s.node(id).getAttribute('aria-label'));
  assert.equal(new Set(names).size, names.length);
  assert.ok(names[7].includes('brand-aster') && names[7].includes(T('graph.kind.brand')));
  assert.equal(new Set(s.rows().map(row => s.row(row).querySelector('[data-graph-name]').textContent)).size, seed.length);
  // E02 E06: keyboard order is by layout y, then x, then entity ID (one layer: y is ±45 steps, so equal y never happens here).
  const where = s.screen.state.geometry;
  const order = s.rows().map(row => row.slice(2));
  const sorted = [...order].sort((a, b) => where[a].y - where[b].y || where[a].x - where[b].x || (a < b ? -1 : 1));
  assert.deepEqual(order, sorted);
});

// Freshness, withdrawal and withheld (AC7, R9) --------------------------------------------------------------------------------

const withheldPage = () => ({kind: 'read', content_state: 'withheld', data: {}, checked_at: '2026-10-01T00:00:00+00:00', frontier: null,
  display_valid_until: null});
/** Every text of the canvas, the list and the inspector (the governed parts of the screen). */
const governedText = s => [s.canvas(), s.q('[data-graph-list]'), s.q('[data-graph-targets]'), s.inspector()].map(node => node.textContent).join('|');

test('E63 E116 a withheld replay clears every label, edge, shape and name at once; one status text; camera controls only', async () => {
  let withheld = false;
  const s = setup({server: {page: read => (withheld ? withheldPage() : serve(s.world, read))}});
  await s.settle();
  s.click(s.control(s.row(`e:${ID.A}`), 'expand'));
  await s.settle();
  s.click(s.control(s.row(`e:${ID.n}`), 'select'));
  assert.ok(governedText(s).includes('n@A'), 'a control: the label shows before the withhold');
  const geometry = s.screen.state.geometry;
  withheld = true;
  s.events.dispatchEvent(new Event('focus'));
  await s.settle();
  assert.equal(s.screen.state.withheld, 'withheld');
  assert.deepEqual([s.nodes(), s.edges(), s.rows()], [[], [], []]);
  assert.equal(s.canvas().querySelectorAll('[data-graph-shape]').length, 0);
  assert.ok(!governedText(s).includes('@'), governedText(s));
  assert.equal(s.q('[data-graph-status]').textContent, T('graph.withheld.withheld'));
  assert.ok(s.live().includes(T('graph.announce.withheld')));
  // IDs and geometry stay; the inspector keeps the selection and shows the placeholder.
  assert.deepEqual(Object.keys(s.screen.state.geometry).sort(), Object.keys(geometry).sort());
  assert.equal(s.screen.state.selection.id, ID.n);
  assert.equal(s.inspector().querySelector('[data-graph-inspector]').getAttribute('data-graph-inspector'), 'unavailable');
  // Camera controls only: the search form, the filters and the list are hidden; the other controls are not offered.
  for (const name of ['zoomIn', 'zoomOut', 'fit', 'reset', 'panLeft']) assert.equal(s.camera(name).disabled, false, name);
  for (const name of ['relayout', 'resetPositions']) assert.equal(s.camera(name).disabled, true, name);
  for (const selector of ['[data-graph-search]', '[data-graph-filters]', '[data-graph-list]', '[data-graph-header]']) {
    assert.equal(s.q(selector).hasAttribute('hidden'), true, selector);
  }
  // E116: filters while withheld are not applied.
  field(s, '[data-graph-filters]', 'basis').value = 'observed';
  submit(s, '[data-graph-filters]');
  await s.settle();
  assert.deepEqual(s.screen.state.filters, {});
  // A replay that succeeds ends F9.
  withheld = false;
  s.events.dispatchEvent(new Event('focus'));
  await s.settle();
  assert.equal(s.screen.state.withheld, null);
  assert.ok(s.nodes().includes(ID.n));
});

test('E61 E117 a withdrawal: one replay on focus removes n, its edges and its inspector values; the focus moves to the canvas', async () => {
  const s = setup();
  await s.settle();
  s.click(s.control(s.row(`e:${ID.A}`), 'expand'));
  await s.settle();
  s.click(s.control(s.row(`e:${ID.n}`), 'select'));
  assert.equal(s.inspector().querySelector('[data-graph-inspector]').getAttribute('data-graph-inspector'), 'entity');
  s.node(ID.n).focus();
  const reads = s.pageReads().length;
  s.world.withdrawn = true;
  s.events.dispatchEvent(new Event('focus'));
  await s.settle();
  assert.equal(s.pageReads().length, reads + 2, 'one replay: the seed and branch A');
  assert.ok(!s.nodes().includes(ID.n));
  assert.ok(!s.edges().includes(REL.An) && !s.edges().includes(REL.r));
  assert.equal(s.inspector().querySelector('[data-graph-inspector]').getAttribute('data-graph-inspector'), 'unavailable');
  assert.ok(!s.inspector().textContent.includes('n@'));
  assert.equal(s.document.activeElement, s.canvas());
  // The model world withdraws n and m together (S18-GF1): n, m, An and r leave the visible set (net 0 added, 4 removed); the selection n
  // is not shown now.
  assert.ok(!s.nodes().includes(ID.m));
  assert.equal(s.live(), `${en.t('graph.announce.replay', {added: 0, removed: 4})} ${T('graph.announce.unavailable')}`);
  // E117: the placeholder makes no claim that the item was withdrawn.
  assert.ok(!/withdr/i.test(s.inspector().textContent));
});

test('E117 collapse of the branch of the focused node moves the focus to the canvas; a deep link to an unshown item shows the placeholder', async () => {
  const s = setup();
  await s.settle();
  s.click(s.control(s.row(`e:${ID.A}`), 'expand'));
  await s.settle();
  s.node(ID.m).focus();
  s.click(s.control(s.row(`e:${ID.A}`), 'collapse'));
  await s.settle();
  assert.equal(s.document.activeElement, s.canvas());
  assert.ok(s.live().includes(T('graph.announce.collapsed')));
  const deep = setup({path: `/knowledge/graph?search=${SEARCH}&select=e:${ID.m}`});
  await deep.settle();
  assert.deepEqual(deep.screen.state.selection, {kind: 'entity', id: ID.m});
  assert.equal(deep.inspector().querySelector('[data-graph-inspector]').getAttribute('data-graph-inspector'), 'unavailable');
  assert.equal(deep.inspector().querySelector('[data-graph-inspector]').textContent, T('graph.inspector.unavailable'));
});

test('E119 Back and Forward apply the select value with no push; Back while withheld changes the selection and shows the placeholder', async () => {
  let withheld = false;
  const s = setup({server: {page: read => (withheld ? withheldPage() : serve(s.world, read))}});
  await s.settle();
  s.click(s.control(s.row(`e:${ID.A}`), 'select'));
  s.click(s.control(s.row(`e:${ID.B}`), 'select'));
  const entries = s.place.history.entries.length;
  s.place.history.back(s.events);
  assert.deepEqual(s.screen.state.selection, {kind: 'entity', id: ID.A});
  assert.equal(s.place.history.entries.length, entries - 1, 'no push');
  withheld = true;
  s.events.dispatchEvent(new Event('focus'));
  await s.settle();
  s.place.history.back(s.events);
  assert.equal(s.screen.state.selection, null);
  assert.equal(s.inspector().querySelector('[data-graph-inspector]').getAttribute('data-graph-inspector'), 'none');
});

// Inspector (AC8) ----------------------------------------------------------------------------------------------------------------

test('E123 only an absolute http or https URL with a host and no user information is a source link', () => {
  for (const value of ['javascript:alert(1)', 'https://u:p@host/', 'ftp://x', '//host', '', 7, null, 'https://', 'http:/x']) {
    assert.equal(sourceHref(value), null, String(value));
  }
  assert.equal(sourceHref('https://example.test/p'), 'https://example.test/p');
  assert.equal(sourceHref('http://example.test/p'), 'http://example.test/p');
});

test('AC8 E123 E90 the entity and relationship inspectors show labelled values, conflicts, support dates and the safe source link', async () => {
  const S1 = hex(1), S2 = hex(2), R1 = OTHER;
  const support = reference => ({publication_id: 'p1', observation_id: 'o1', derivation_id: null, source_reference: reference,
    captured_at: '2026-09-01T00:00:00+00:00', source_as_of: null, ingested_at: '2026-09-02T00:00:00+00:00', source_published_at: null,
    source_subject_id: 's1', synthetic: false, method: {derived_at: '2026-09-03T00:00:00+00:00', mapper_key: 'm', policy_version: 'p'},
    coverage: {unavailable_fields: ['biography']}, publication_context: {publication_method: 'pub-v1', publication_producer: {actor_id: 'worker', kind: 'automation'},
      publication_time: '2026-09-04T00:00:00+00:00'}});
  const entity = (id, label, reference) => ({entity_id: id, label, basis: 'observed', identity: {platform: 'test', namespace: 'public', kind: 'account', native_id: label},
    attributes: [{assertion_id: 'a1', subject_id: 's1', field: 'display_name', state: 'observed', value: 'Aster A', locator: '$.n', reason: null},
      {assertion_id: 'a2', subject_id: 's1', field: 'display_name', state: 'observed', value: 'Aster B', locator: '$.n', reason: null}],
    metrics: [], unknowns: ['display_name:not_returned'], support: [support(reference)], aliases: [], catalogs: []});
  const s = setup({server: {page: read => ({kind: 'read', content_state: 'governed', checked_at: '2026-10-01T00:00:00+00:00',
    display_valid_until: '2026-10-01T00:10:00+00:00', frontier: {knowledge: 'f'}, data: {search_id: read.search, root_id: read.query.root ?? null,
      generation: Number(read.query.generation), branch_id: read.query.root ? 'b' : null, status: 'ok', unavailable_ids: {entity_ids: [], relationship_ids: []},
      cursor: null, nodes: read.query.root ? [entity(S2, 'beta', 'https://u:p@host/')] : [entity(S1, 'alpha', 'https://example.test/p')],
      relationships: read.query.root ? [{relationship_id: R1, source: S2, target: S1, predicate: 'author_account', basis: 'observed', assertion_id: R1,
        support: support('javascript:alert(1)')}] : [],
      memberships: read.query.root ? {b: {entity_ids: [S1, S2], relationship_ids: [R1]}} : {}}})}});
  await s.settle();
  s.click(s.control(s.row(`e:${S1}`), 'select'));
  const panel = () => s.inspector().querySelector('[data-graph-inspector]');
  assert.equal(panel().getAttribute('data-graph-inspector'), 'entity');
  const text = panel().textContent;
  for (const part of [T('graph.inspector.identity'), T('graph.kind.account'), 'alpha', T('graph.labelBasis.observed'),
    catalogs.en['graph.label.captured_at'], catalogs.en['graph.label.ingested_at'], catalogs.en['graph.label.publication_time'],
    T('graph.producer.automation')]) assert.ok(text.includes(part), part);
  assert.ok(panel().querySelector('[data-graph-conflict]').textContent.includes('Aster A | Aster B'));
  const link = panel().querySelector('[data-graph-source]');
  assert.deepEqual([link.tagName, link.getAttribute('href'), link.getAttribute('target'), link.getAttribute('rel')],
    ['A', 'https://example.test/p', '_blank', 'noopener noreferrer']);
  assert.ok(!text.includes('display_name:not_returned'), 'an unknown shows as catalog text');
  // Expand alpha: beta comes with a relationship whose ID is an author assertion UUID.
  s.click(s.control(s.row(`e:${S1}`), 'expand'));
  await s.settle();
  s.click(s.control(s.row(`e:${S2}`), 'select'));
  assert.equal(panel().querySelector('[data-graph-source]').textContent, T('graph.inspector.sourceUnavailable'));
  s.click(s.control(s.row(`r:${R1}`), 'select'));
  assert.equal(panel().getAttribute('data-graph-inspector'), 'relationship');
  assert.equal(s.place.href, `${ORIGIN}/knowledge/graph?search=${SEARCH}&select=r%3A${R1}`);
  assert.ok(panel().textContent.includes(T('graph.predicate.author_account')));
  assert.equal(panel().querySelector('[data-graph-source]').textContent, T('graph.inspector.sourceUnavailable'));
  // Traverse from a relationship: an endpoint link selects that entity.
  s.click(panel().querySelectorAll('[data-graph-select]').find(node => node.getAttribute('data-graph-select') === `e:${S2}`));
  assert.deepEqual(s.screen.state.selection, {kind: 'entity', id: S2});
});

// Names, shapes and lines (AC10, AC11) --------------------------------------------------------------------------------------------

test('E133 a pinned, expanded node name has its label, identity text and state words; a derived relationship name has its parts', async () => {
  const s = setup();
  await s.settle();
  s.click(s.control(s.row(`e:${ID.A}`), 'pin'));
  s.click(s.control(s.row(`e:${ID.A}`), 'expand'));
  await s.settle();
  const name = s.node(ID.A).getAttribute('aria-label');
  for (const part of ['A@seed', T('graph.kind.account'), T('graph.state.pinned'), T('graph.state.expanded')]) assert.ok(name.includes(part), part);
  assert.ok(!name.includes(T('graph.state.selected')), 'near miss: not selected');
  const source = {label: 'alpha', identity: {platform: 'test', namespace: 'public', kind: 'account', native_id: 'a'}};
  const target = {label: 'beta', identity: {kind: 'brand', reference_id: 'brand-b'}};
  assert.equal(relationshipName(en, {predicate: 'brand_mention', basis: 'derived'}, source, target),
    `alpha, ${catalogs.en['graph.label.platform']}: test; ${catalogs.en['graph.label.namespace']}: public; ${catalogs.en['graph.label.kind']}: ${T('graph.kind.account')}; `
    + `${catalogs.en['graph.label.native_id']}: a, ${T('graph.predicate.brand_mention')}, ${T('graph.basis.derived')}, beta, `
    + `${catalogs.en['graph.label.kind']}: ${T('graph.kind.brand')}; ${catalogs.en['graph.label.reference_id']}: brand-b`);
  assert.equal(entityName(en, source, ['selected']).endsWith(`, ${T('graph.state.selected')}`), true);
});

test('AC11 E33 E34 shapes by kind and lines by basis; an unknown or unreadable value has its code text and the plain line', async () => {
  const kinds = {account: 'circle', content: 'rectangle', brand: 'diamond', product: 'diamond', robot: 'unknown'};
  for (const [kind, shape] of Object.entries(kinds)) assert.equal(entityShape({identity: {kind}}), shape, kind);
  for (const kind of [[], {}]) assert.equal(entityShape({identity: {kind}}), 'unknown');
  assert.deepEqual(['observed', 'derived', 'human', null, 7, 'later'].map(basis => relationshipLine({basis})), ['solid', 'dashed', 'dotted', 'plain', 'plain', 'plain']);
  const ids = [hex(1), hex(2), hex(3)];
  const s = setup({server: {page: read => ({kind: 'read', content_state: 'governed', checked_at: '2026-10-01T00:00:00+00:00',
    display_valid_until: '2026-10-01T00:10:00+00:00', frontier: {knowledge: 'f'}, data: {search_id: read.search, root_id: read.query.root ?? null,
      generation: Number(read.query.generation), branch_id: read.query.root ? 'b' : null, status: 'ok', unavailable_ids: {entity_ids: [], relationship_ids: []},
      cursor: null, nodes: [[], 'robot', 'brand'].map((kind, i) => ({entity_id: ids[i], label: `x${i}`, basis: 'observed',
        identity: {platform: 'test', namespace: 'public', kind, native_id: `n${i}`}})),
      relationships: read.query.root ? [{relationship_id: hex(9), source: ids[0], target: ids[1], predicate: 'author_account', basis: 7},
        {relationship_id: hex(8), source: ids[0], target: ids[2], predicate: 'likes', basis: 'human'}] : [],
      memberships: read.query.root ? {b: {entity_ids: ids, relationship_ids: [hex(9), hex(8)]}} : {}}})}});
  await s.settle();
  assert.deepEqual(ids.map(id => s.node(id).getAttribute('data-shape')), ['unknown', 'unknown', 'diamond']);
  assert.equal(s.node(ids[0]).querySelector('[data-graph-kind]').textContent, T('graph.code.unreadable'));
  assert.equal(s.node(ids[1]).querySelector('[data-graph-kind]').textContent, T('graph.code.unknown'));
  assert.equal(s.node(ids[2]).querySelector('[data-graph-kind]'), null);
  s.click(s.control(s.row(`e:${ids[0]}`), 'expand'));
  await s.settle();
  const edge = id => s.all('[data-graph-edge]').find(node => node.getAttribute('data-graph-edge') === id);
  assert.equal(edge(hex(9)).getAttribute('data-line'), 'plain');
  assert.equal(edge(hex(9)).querySelector('[data-graph-edge-label]').textContent, `${T('graph.predicate.author_account')}, ${T('graph.code.unreadable')}`);
  assert.equal(edge(hex(8)).getAttribute('data-line'), 'dotted');
  assert.equal(edge(hex(8)).querySelector('[data-graph-edge-label]').textContent, T('graph.code.unknown'));
});

// Filters (AC6) ------------------------------------------------------------------------------------------------------------------

test('E13 E134 the filter panel checks each field before a read; a blank panel sends the saved neighbor limit as the base default', async () => {
  const values = {max_hops: '', node_limit: '', relationship_limit: '', work_limit: '', direction: '', kind: '', platform: '', namespace: '',
    predicate: '', basis: '', observation: ''};
  for (const [name, value] of [['observation', 'not-a-uuid'], ['platform', Array.from({length: 11}, (_, i) => `p${i}`).join(',')],
    ['predicate', 'likes'], ['kind', 'robot'], ['max_hops', '05'], ['max_hops', '1e3'], ['max_hops', '4'], ['node_limit', '101'], ['work_limit', '-1'],
    ['direction', 'sideways']]) {
    assert.deepEqual(parseFilterForm({...values, [name]: value}).errors, [name], `${name}=${value}`);
  }
  assert.deepEqual(parseFilterForm(values).filters, {});
  assert.deepEqual(parseFilterForm({...values, max_hops: '3', kind: 'brand, account', observation: OTHER, direction: 'incoming'}).filters,
    {max_hops: '3', direction: 'incoming', kind: ['brand', 'account'], observation: [OTHER]});
  assert.equal(pageQuery({root: 'r', kind: ['brand', 'account'], generation: '2'}), 'generation=2&kind=brand&kind=account&root=r');
  const s = setup({server: {header: HEADER({scope: {...HEADER().scope, neighbor_limit: 5}})}});
  await s.settle();
  field(s, '[data-graph-filters]', 'max_hops').value = '4';
  field(s, '[data-graph-filters]', 'node_limit').value = '101';
  submit(s, '[data-graph-filters]');
  await s.settle();
  assert.equal(s.q('[data-graph-filter-status]').textContent, T('graph.filters.range'));
  assert.deepEqual(s.screen.state.filters, {});
  field(s, '[data-graph-filters]', 'max_hops').value = '';
  field(s, '[data-graph-filters]', 'node_limit').value = '';
  s.click(s.control(s.row(`e:${ID.A}`), 'expand'));
  await s.settle();
  const branch = s.reads.at(-1).query;
  assert.deepEqual([branch.relationship_limit, branch.node_limit, branch.max_hops], ['5', '6', undefined]);
  // A filter change reads page 1 of each open branch with its new generation; the seed read stays.
  field(s, '[data-graph-filters]', 'basis').value = 'observed';
  submit(s, '[data-graph-filters]');
  await s.settle();
  assert.deepEqual(s.reads.at(-1).query, {root: ID.A, generation: '1', basis: ['observed'], node_limit: '6', relationship_limit: '5'});
  assert.ok(!s.nodes().includes(ID.m), 'the filtered branch drops m');
});

// Camera and pointer (AC9) -----------------------------------------------------------------------------------------------------

test('E80 E81 E126 E82 wheel and pinch zoom keep the anchor; Fit with reduced motion is one step and no animation frame', async () => {
  const s = setup({motion: true});
  await s.settle();
  s.click(s.camera('reset'));
  const canvas = s.canvas();
  const anchor = camera => [(300 - camera.x) / camera.scale, (200 - camera.y) / camera.scale];
  const start = s.screen.state.camera;
  canvas.dispatchEvent(event('wheel', {deltaY: -100, deltaMode: 0, clientX: 300, clientY: 200}));
  const zoomed = s.screen.state.camera;
  assert.ok(Math.abs(zoomed.scale - start.scale * 1.1) < 1e-9);
  anchor(zoomed).forEach((value, i) => assert.ok(Math.abs(value - anchor(start)[i]) < 1e-9));
  canvas.dispatchEvent(event('wheel', {deltaY: 100, deltaMode: 0, clientX: 300, clientY: 200}));
  assert.ok(Math.abs(s.screen.state.camera.scale - start.scale) < 1e-9);
  // E126: an infinite wheel factor is ignored.
  const before = s.screen.state.camera;
  canvas.dispatchEvent(event('wheel', {deltaY: -1e6, deltaMode: 0, clientX: 300, clientY: 200}));
  assert.equal(s.screen.state.camera, before);
  // E81: pinch from distance 100 to 200 at midpoint (50, 50); a third pointer is ignored.
  s.click(s.camera('reset'));
  canvas.dispatchEvent(event('pointerdown', {pointerId: 1, clientX: 0, clientY: 50}));
  canvas.dispatchEvent(event('pointerdown', {pointerId: 2, clientX: 100, clientY: 50}));
  canvas.dispatchEvent(event('pointerdown', {pointerId: 3, clientX: 400, clientY: 400}));
  canvas.dispatchEvent(event('pointermove', {pointerId: 1, clientX: -50, clientY: 50}));
  canvas.dispatchEvent(event('pointermove', {pointerId: 2, clientX: 150, clientY: 50}));
  const pinched = s.screen.state.camera;
  assert.ok(Math.abs(pinched.scale - 2) < 1e-9, String(pinched.scale));
  canvas.dispatchEvent(event('pointerup', {pointerId: 1, clientX: -50, clientY: 50}));
  canvas.dispatchEvent(event('pointerup', {pointerId: 2, clientX: 150, clientY: 50}));
  // E82: reduced motion: Fit changes the camera in one step and asks for no animation frame.
  s.click(s.camera('fit'));
  assert.equal(s.frames.length, 0);
  assert.equal(s.q('[data-graph-world]').getAttribute('transform'),
    `translate(${s.screen.state.camera.x} ${s.screen.state.camera.y}) scale(${s.screen.state.camera.scale})`);
  // Near miss: without reduced motion, Fit animates through frames and ends on the camera.
  const moving = setup({motion: false});
  await moving.settle();
  moving.click(moving.camera('zoomIn'));
  const asked = moving.frames.length;
  moving.click(moving.camera('fit'));
  assert.equal(moving.frames.length, asked + 1);
  await moving.time.tick(400);
  moving.frames.at(-1)();
  const camera = moving.screen.state.camera;
  assert.equal(moving.q('[data-graph-world]').getAttribute('transform'), `translate(${camera.x} ${camera.y}) scale(${camera.scale})`);
});

test('E126 E128 drag moves a node; pointercancel puts it back; a drag of a pinned node keeps the pin at the new place; pan moves the camera', async () => {
  const s = setup();
  await s.settle();
  const canvas = s.canvas();
  const start = s.screen.state.geometry[ID.A];
  const scale = s.screen.state.camera.scale;
  const shape = s.node(ID.A).querySelector('[data-graph-shape]');
  shape.dispatchEvent(event('pointerdown', {pointerId: 1, clientX: 10, clientY: 10}));
  canvas.dispatchEvent(event('pointermove', {pointerId: 1, clientX: 110, clientY: 60}));
  canvas.dispatchEvent(event('pointercancel', {pointerId: 1, clientX: 110, clientY: 60}));
  assert.deepEqual(s.screen.state.geometry[ID.A], start);
  s.click(s.control(s.row(`e:${ID.A}`), 'pin'));
  s.node(ID.A).querySelector('[data-graph-shape]').dispatchEvent(event('pointerdown', {pointerId: 2, clientX: 10, clientY: 10}));
  canvas.dispatchEvent(event('pointermove', {pointerId: 2, clientX: 110, clientY: 60}));
  canvas.dispatchEvent(event('pointerup', {pointerId: 2, clientX: 110, clientY: 60}));
  assert.deepEqual(s.screen.state.geometry[ID.A], {id: ID.A, x: start.x + 100 / scale, y: start.y + 50 / scale, pinned: true});
  // A click without a move selects the node.
  s.node(ID.B).querySelector('[data-graph-shape]').dispatchEvent(event('pointerdown', {pointerId: 3, clientX: 5, clientY: 5}));
  canvas.dispatchEvent(event('pointerup', {pointerId: 3, clientX: 5, clientY: 5}));
  assert.deepEqual(s.screen.state.selection, {kind: 'entity', id: ID.B});
  // Pan on the empty canvas and the 40 px pan buttons.
  const camera = s.screen.state.camera;
  canvas.dispatchEvent(event('pointerdown', {pointerId: 4, clientX: 0, clientY: 0}));
  canvas.dispatchEvent(event('pointermove', {pointerId: 4, clientX: 30, clientY: -20}));
  canvas.dispatchEvent(event('pointerup', {pointerId: 4, clientX: 30, clientY: -20}));
  assert.deepEqual([s.screen.state.camera.x, s.screen.state.camera.y], [camera.x + 30, camera.y - 20]);
  s.click(s.camera('panLeft'));
  assert.equal(s.screen.state.camera.x, camera.x + 70);
});

// Keyboard (AC10) ----------------------------------------------------------------------------------------------------------------

test('E130 E83 arrows move the focus within 45 degrees; keys in a field or with Ctrl never act; Enter selects and p pins', async () => {
  const s = setup();
  await s.settle();
  // Seed A and B share one layer: one is above the other, so ArrowRight from either has no candidate.
  const [first, second] = s.rows().map(row => row.slice(2));
  s.node(first).focus();
  const announced = s.live();
  s.key(s.node(first), 'ArrowRight');
  assert.equal(s.document.activeElement, s.node(first), 'no candidate: the focus stays');
  assert.equal(s.live(), announced, 'and nothing is announced');
  s.key(s.node(first), 'ArrowDown');
  assert.equal(s.document.activeElement, s.node(second));
  s.key(s.node(second), 'Enter');
  assert.deepEqual(s.screen.state.selection, {kind: 'entity', id: second});
  s.key(s.node(second), 'p');
  assert.equal(s.screen.state.geometry[second].pinned, true);
  // Ctrl+C on a node does nothing; `e` typed in a filter text field does not expand.
  const state = s.screen.state;
  s.key(s.node(second), 'c', {ctrlKey: true});
  s.key(field(s, '[data-graph-filters]', 'platform'), 'e');
  s.node(second).focus();
  s.key(field(s, '[data-graph-filters]', 'platform'), 'e');
  assert.equal(s.screen.state, state);
  s.key(s.node(second), 'e');
  assert.equal(s.screen.state.order.length, 1, 'near miss: e on the node expands');
});

// Announcements (AC10, S18-G37) --------------------------------------------------------------------------------------------------

test('E132 a failure and a withhold are announced; unchanged replays say nothing; a replay with changes says its net counts', async () => {
  let mode = 'ok', loseBranch = true;
  const pages = {seed: [ID.A, ID.B]};
  const governed = (read, nodes) => ({kind: 'read', content_state: 'governed', checked_at: new Date(s.time.wall() - 1000).toISOString(),
    display_valid_until: new Date(s.time.wall() + 600_000).toISOString(), frontier: {knowledge: 'f'}, data: {search_id: read.search, root_id: null,
      generation: Number(read.query.generation), branch_id: null, status: 'ok', unavailable_ids: {entity_ids: [], relationship_ids: []}, memberships: {},
      cursor: null, relationships: [], nodes: nodes.map(id => ({entity_id: id, label: id.slice(0, 4), basis: 'observed',
        identity: {platform: 'test', namespace: 'public', kind: 'account', native_id: id.slice(0, 6)}}))}});
  const s = setup({server: {page: read => (read.query.root ? (loseBranch ? 'lost' : serve(s.world, read))
    : mode === 'withheld' ? withheldPage() : governed(read, pages.seed))}});
  await s.settle();
  s.click(s.control(s.row(`e:${ID.A}`), 'expand'));
  await s.settle();
  assert.equal(s.live(), T('graph.announce.failed'));
  s.click(s.control(s.row(`e:${ID.A}`), 'collapse'));
  mode = 'withheld';
  s.events.dispatchEvent(new Event('focus'));
  await s.settle();
  assert.equal(s.live(), T('graph.announce.withheld'));
  mode = 'ok';
  s.events.dispatchEvent(new Event('focus'));
  await s.settle();
  assert.equal(s.screen.state.withheld, null);
  for (let i = 0; i < 3; i++) {
    s.q('[data-graph-live]').textContent = '';
    const reads = s.pageReads().length;
    await s.time.tick(15_000);
    assert.equal(s.pageReads().length, reads + 1, `replay ${i} ran`);
    assert.equal(s.live(), '', `unchanged replay ${i}`);
  }
  pages.seed = [ID.B, ID.n, ID.m];
  await s.time.tick(15_000);
  assert.equal(s.live(), en.t('graph.announce.replay', {added: 2, removed: 1}));
});

// Modules (AC1, AC8, AC11) -------------------------------------------------------------------------------------------------------

const CLIENT = new URL('../../src/smi_review/static/client/', import.meta.url);
const GRAPH_MODULES = ['graph.mjs', 'graph-state.mjs', 'graph-layout.mjs', 'graph-display.mjs'];

test('E96 each graph module imports only ./<name>.mjs of a bundled module; workspace.mjs imports no graph module', () => {
  const bundled = readFileSync(new URL('../../src/smi_review/http.py', import.meta.url), 'utf8');
  for (const name of GRAPH_MODULES) {
    const source = readFileSync(new URL(name, CLIENT), 'utf8');
    const specifiers = [...source.matchAll(/^\s*(?:import|export)\b[^;]*?\bfrom\s+'([^']+)'/gms)].map(match => match[1]);
    assert.ok(specifiers.length > 0 || name === 'graph-layout.mjs', name);
    for (const specifier of specifiers) {
      assert.match(specifier, /^\.\/[a-z0-9-]+\.mjs$/, `${name}: ${specifier}`);
      assert.ok(!/https?:|\/\//.test(specifier));
      assert.ok(bundled.includes(`'${specifier.slice(2)}'`), `${specifier} is a bundled asset`);
    }
    assert.ok(!/\bimport\s*\(/.test(source), `${name} has no dynamic import`);
  }
  const workspace = readFileSync(new URL('workspace.mjs', CLIENT), 'utf8');
  assert.ok(![...workspace.matchAll(/from\s+'([^']+)'/g)].some(match => match[1].includes('graph')));
});

test('E136 colours in the graph modules and the graph rules of review.css are only the four brand values', () => {
  const allowed = new Set(['#e6002a', '#f4abaf', '#3e3a39', '#ffffff']);
  const named = /\b(?:red|blue|green|black|white|gray|grey|orange|yellow|purple|pink|navy|teal|silver|maroon|olive|lime|aqua|fuchsia|transparent|currentcolor)\b/i;
  for (const name of GRAPH_MODULES) {
    const source = readFileSync(new URL(name, CLIENT), 'utf8');
    assert.deepEqual(source.match(/#[0-9a-f]{3,8}\b|rgba?\(|hsla?\(/gi) ?? [], [], name);
  }
  const css = readFileSync(new URL('../review.css', CLIENT), 'utf8');
  const rules = [...css.matchAll(/([^{}]*\[data-graph[^{}]*)\{([^}]*)\}/g)];
  assert.ok(rules.length > 0, 'review.css has graph rules');
  for (const [, selector, body] of rules) {
    for (const colour of body.match(/#[0-9a-f]{3,8}\b/gi) ?? []) assert.ok(allowed.has(colour.toLowerCase()), `${selector}: ${colour}`);
    assert.deepEqual([body.match(/rgba?\(|hsla?\(/gi) ?? [], body.match(named) ?? []].flat(), [], selector);
  }
});

test('AC8 registerInspectorKind: a kind has one renderer; the workspace shows it only while no URL key of its own selects a kind', async () => {
  const {registerInspectorKind} = await import('../../src/smi_review/static/client/workspace.mjs');
  const renderer = () => {};
  registerInspectorKind('graph_test_kind', renderer);
  registerInspectorKind('graph_test_kind', renderer);
  assert.throws(() => registerInspectorKind('graph_test_kind', () => {}), /inspector_kind_registered/);
  for (const kind of ['', 'Graph', 'graph-entity', 7]) assert.throws(() => registerInspectorKind(kind, renderer), /invalid_inspector_kind/);
  // On the shell of another screen a candidate selection in the URL owns the inspector: a graph kind does not replace it (C4).
  const s = setup({path: `/knowledge/graph?search=${SEARCH}&candidate=${OTHER}`, graph: false});
  await s.settle();
  assert.equal(s.inspector().getAttribute('data-inspector-kind'), 'candidate');
  assert.equal(s.workspace.inspect('graph_entity', {state: 'none'}), false);
  const plainSetup = setup();
  await plainSetup.settle();
  assert.equal(plainSetup.inspector().getAttribute('data-inspector-kind'), 'graph_entity');
  assert.equal(plainSetup.q('[data-inspector-empty]').hasAttribute('hidden'), true);
  assert.equal(plainSetup.inspector().textContent, T('graph.inspector.none'));
});

// Rows E72, E73, E87, E88 and E91 ----------------------------------------------------------------------------------------

const governedPage = (read, data) => ({kind: 'read', content_state: 'governed', checked_at: '2026-10-01T00:00:00+00:00',
  display_valid_until: '2026-10-01T00:10:00+00:00', frontier: {knowledge: 'f'}, data: {search_id: read.search, root_id: read.query.root ?? null,
    generation: Number(read.query.generation), branch_id: read.query.root ? 'b' : null, unavailable_ids: {entity_ids: [], relationship_ids: []},
    memberships: {}, cursor: null, status: 'ok', nodes: [], relationships: [], ...data}});
const notices = s => s.q('[data-graph-targets]').querySelectorAll('[data-graph-notice]').map(node => [node.getAttribute('data-graph-notice'), node.textContent]);

test('E72 two tabs of one search: a pin in tab 1 leaves tab 2 unchanged; no graph module uses browser storage', async () => {
  const one = setup(), two = setup();
  await one.settle(); await two.settle();
  const before = two.screen.state.geometry;
  assert.ok(Object.keys(before).length > 0);
  one.click(one.control(one.row(`e:${ID.A}`), 'select'));
  one.click(one.control(one.row(`e:${ID.A}`), 'pin'));
  assert.equal(one.screen.state.geometry[ID.A].pinned, true);
  assert.equal(two.screen.state.geometry, before);
  assert.equal(two.screen.state.geometry[ID.A].pinned, false);
  for (const name of ['graph.mjs', 'graph-state.mjs', 'graph-layout.mjs', 'graph-display.mjs']) {
    const source = readFileSync(new URL(`../../src/smi_review/static/client/${name}`, import.meta.url), 'utf8');
    assert.ok(!/localStorage|sessionStorage|indexedDB|document\.cookie/.test(source), name);
  }
});

test('E73 two tabs with equal or different filters: each tab reads with its own generations; a filter change in one tab sends nothing in the other', async () => {
  const one = setup(), two = setup();
  await one.settle(); await two.settle();
  one.click(one.control(one.row(`e:${ID.A}`), 'expand'));
  two.click(two.control(two.row(`e:${ID.A}`), 'expand'));
  await one.settle(); await two.settle();
  const reads = two.reads.length;
  const field = name => one.q('[data-graph-filters]').querySelectorAll('input').find(node => node.getAttribute('name') === name);
  field('max_hops').value = '2';
  one.q('[data-graph-filters]').dispatchEvent(event('submit'));
  await one.settle();
  const branch = one.reads.filter(read => read.query.root === ID.A);
  assert.ok(branch.length >= 2);
  assert.ok(Number(branch.at(-1).query.generation) > Number(branch[0].query.generation), 'tab 1 starts a new generation');
  assert.equal(branch.at(-1).query.max_hops, '2');
  assert.equal(two.reads.length, reads, 'tab 2 sends nothing');
  const other = two.reads.filter(read => read.query.root === ID.A);
  assert.ok(other.length > 0 && other.every(read => read.query.generation === '0' && read.query.max_hops === undefined));
});

test('E87 each PR status through the screen has one display state with its catalog text', async () => {
  const statuses = {
    ok: {seed: read => governedPage(read, {nodes: [{entity_id: ID.A, label: 'alpha', basis: 'observed', identity: {platform: 'test', namespace: 'public', kind: 'account', native_id: 'a'}}]})},
    empty: {seed: read => governedPage(read, {status: 'empty'})},
    // A seed replay that fails keeps F9 (E109), so this status goes through a branch read, as row E37 states for a target.
    stored_state_unreadable: {branch: read => ({kind: 'read', content_state: 'source_free', checked_at: '2026-10-01T00:00:00+00:00',
      display_valid_until: null, frontier: null, data: {search_id: read.search, workspace_id: 'local', status: 'stored_state_unreadable',
        checked_at: '2026-10-01T00:00:00+00:00'}})},
    root_unavailable: {branch: read => governedPage(read, {status: 'root_unavailable'})},
    restart_required: {branch: read => governedPage(read, {status: 'restart_required'})},
  };
  const seen = {};
  for (const [status, spec] of Object.entries(statuses)) {
    const s = setup({server: {page: read => (read.query.root ? (spec.branch ?? (r => serve(s.world, r)))(read) : (spec.seed ?? (r => serve(s.world, r)))(read))}});
    await s.settle();
    if (spec.branch) { s.click(s.control(s.row(`e:${ID.A}`), 'expand')); await s.settle(); }
    seen[status] = {status: s.all('[data-graph-page-status]').map(node => [node.getAttribute('data-value'), node.textContent]), notices: notices(s)};
    s.screen.close();
  }
  assert.deepEqual(seen.ok.status, [['ok', T('graph.status.ok')]]);
  assert.deepEqual(seen.empty.status, [['empty', T('graph.status.empty')]]);
  assert.deepEqual(seen.empty.notices, [['seed_empty', T('graph.seed.empty')]]);
  assert.ok(seen.stored_state_unreadable.notices.some(([kind, text]) => kind === 'failed' && text.includes(T('graph.status.stored_state_unreadable'))),
    JSON.stringify(seen.stored_state_unreadable));
  assert.ok(seen.root_unavailable.notices.some(([kind, text]) => kind === 'root_unavailable' && text === T('graph.branch.rootUnavailable')),
    JSON.stringify(seen.root_unavailable));
  assert.ok(seen.restart_required.notices.some(([kind, text]) => kind === 'restart_required' && text === T('graph.branch.restart')),
    JSON.stringify(seen.restart_required));
  // No display state shows a status code as its text.
  for (const status of Object.keys(statuses)) assert.ok(!seen[status].notices.some(([, text]) => text.includes(status)), status);
});

test('E88 a first branch page with no item and a cursor shows graph.branch.noItemsMore and Load more', async () => {
  const s = setup({server: {page: read => (read.query.root
    ? governedPage(read, {cursor: 'A:1', memberships: {b: {entity_ids: [], relationship_ids: []}}})
    : serve(s.world, read))}});
  await s.settle();
  s.click(s.control(s.row(`e:${ID.A}`), 'expand'));
  await s.settle();
  assert.ok(notices(s).some(([kind, text]) => kind === 'no_items_more' && text === T('graph.branch.noItemsMore')), JSON.stringify(notices(s)));
  assert.ok(s.control(s.row(`e:${ID.A}`), 'loadMore'), 'the root row offers Load more');
});

test('E91 each every-item assertion of the graph tests also asserts that its set is not empty', () => {
  const files = ['graph.test.mjs', 'graph-state.test.mjs', 'graph-layout.test.mjs', 'graph-display.test.mjs'];
  let count = 0;
  for (const name of files) {
    const lines = readFileSync(new URL(name, import.meta.url), 'utf8').split('\n');
    for (const [index, line] of lines.entries()) {
      if (!/assert\.ok\(.*\.every\(/.test(line) || line.includes("'assert\\.ok")) continue;
      count += 1;
      const head = line.slice(0, line.indexOf('.every('));
      assert.ok(/\.length (?:>|===) \d|\.size > 0|length > 0/.test(head), `${name}:${index + 1}`);
    }
  }
  assert.ok(count > 0);
});

// S18 gatefix through the screen (S18-GF1 to GF5, GF8, GF12, GF13) ---------------------------------------------------------------

test('S18-GF1 E61 a replay where the branch of m gives root_unavailable removes q and mq from the canvas and the list', async () => {
  const s = setup();
  await s.settle();
  s.click(s.control(s.row(`e:${ID.A}`), 'expand'));
  await s.settle();
  s.click(s.control(s.row(`e:${ID.m}`), 'expand'));
  await s.settle();
  assert.ok(s.nodes().includes(ID.q) && s.edges().includes(REL.mq), 'control: q and mq show before the withdrawal');
  s.world.withdrawn = true;
  s.events.dispatchEvent(new Event('focus'));
  await s.settle();
  assert.equal(s.screen.state.withheld, null);
  for (const id of [ID.m, ID.q, ID.n]) assert.ok(!s.nodes().includes(id) && !s.rows().includes(`e:${id}`), id);
  assert.ok(!s.edges().includes(REL.mq) && !s.rows().includes(`r:${REL.mq}`));
  assert.ok(notices(s).some(([kind, text]) => kind === 'root_unavailable' && text === T('graph.branch.rootUnavailable')), JSON.stringify(notices(s)));
});

test('S18-GF2 E20 at 24 open branches the screen shows graph.notice.clientBound and no Expand; at 8 pages no Load more and the notice', async () => {
  const many = Array.from({length: 26}, (_, index) => hex(index + 1));
  const s = setup({server: {page: read => (read.query.root
    ? governedPage(read, {memberships: {b: {entity_ids: [read.query.root], relationship_ids: []}}})
    : governedPage(read, {nodes: many.map((id, index) => ({entity_id: id, label: `e${index}`, basis: 'observed',
      identity: {platform: 'test', namespace: 'public', kind: 'account', native_id: `e${index}`}}))}))}});
  await s.settle();
  const expands = () => s.all('[data-graph-control]').filter(node => node.getAttribute('data-graph-control') === 'expand');
  for (const id of many.slice(0, 23)) { s.click(s.control(s.row(`e:${id}`), 'expand')); await s.settle(); }
  assert.equal(s.screen.state.order.length, 23);
  assert.ok(!notices(s).some(([kind]) => kind === 'client_bound'), 'control: 23 branches have no notice');
  assert.equal(expands().length, 3);
  s.click(s.control(s.row(`e:${many[23]}`), 'expand'));
  await s.settle();
  assert.equal(s.screen.state.order.length, 24);
  assert.deepEqual(expands(), []);
  assert.deepEqual(notices(s).filter(([kind]) => kind === 'client_bound'), [['client_bound', T('graph.notice.clientBound')]]);
  // Eight seed pages with a cursor: no Load more, and the seed section has the notice.
  const pages = setup({server: {page: read => governedPage(read, {nodes: [{entity_id: hex(700 + Number(read.query.cursor?.slice(1) ?? 0)), label: 'p',
    basis: 'observed', identity: {platform: 'test', namespace: 'public', kind: 'account', native_id: 'p'}}], cursor: `c${Number(read.query.cursor?.slice(1) ?? 0) + 1}`})}});
  await pages.settle();
  for (let index = 1; index < 8; index++) {
    assert.ok(!pages.q('[data-graph-target="seed"]').querySelectorAll('[data-graph-notice]').some(node => node.getAttribute('data-graph-notice') === 'client_bound'));
    pages.click(pages.control(pages.q('[data-graph-list]'), 'loadMore'));
    await pages.settle();
  }
  assert.equal(pages.screen.state.targets.seed.pages.length, 8);
  assert.equal(pages.control(pages.q('[data-graph-list]'), 'loadMore'), undefined);
  assert.ok(pages.q('[data-graph-target="seed"]').querySelectorAll('[data-graph-notice]').some(node => node.getAttribute('data-graph-notice') === 'client_bound'
    && node.textContent === T('graph.notice.clientBound')));
});

test('S18-GF3 E34 a relationship whose basis is null shows graph.code.unreadable on the line, the name and the inspector, never None', async () => {
  const ids = [hex(1), hex(2)];
  const s = setup({server: {page: read => governedPage(read, {
    nodes: ids.map((id, i) => ({entity_id: id, label: `x${i}`, basis: 'observed', identity: {platform: 'test', namespace: 'public', kind: 'account', native_id: `n${i}`}})),
    relationships: read.query.root ? [{relationship_id: hex(9), source: ids[0], target: ids[1], predicate: 'author_account', basis: null}] : [],
    memberships: read.query.root ? {b: {entity_ids: ids, relationship_ids: [hex(9)]}} : {}})}});
  await s.settle();
  s.click(s.control(s.row(`e:${ids[0]}`), 'expand'));
  await s.settle();
  const edge = s.all('[data-graph-edge]').find(node => node.getAttribute('data-graph-edge') === hex(9));
  assert.equal(edge.getAttribute('data-line'), 'plain');
  assert.equal(edge.querySelector('[data-graph-edge-label]').textContent, `${T('graph.predicate.author_account')}, ${T('graph.code.unreadable')}`);
  assert.ok(s.row(`r:${hex(9)}`).textContent.includes(T('graph.code.unreadable')));
  s.click(s.control(s.row(`r:${hex(9)}`), 'select'));
  const basisLine = s.inspector().querySelectorAll('p').find(node => node.querySelector('[data-graph-label]')?.textContent === T('graph.label.basis'));
  assert.ok(basisLine, 'the inspector has the basis line');
  assert.ok(basisLine.textContent.endsWith(T('graph.code.unreadable')), basisLine.textContent);
  for (const node of [edge, s.row(`r:${hex(9)}`), basisLine]) assert.ok(!node.textContent.includes(T('graph.value.none')), node.textContent);
});

test('S18-GF4 P72 E111 a failed first seed read shows the error state F4, not F9; Retry runs the replay and shows the seed', async () => {
  let fail = errorEnvelope('unavailable', RETRY.SAME_READ);
  const s = setup({server: {page: read => (fail ?? serve(s.world, read))}});
  await s.settle();
  assert.equal(s.screen.state.withheld, null);
  assert.equal(s.q('[data-graph-error-title]').hasAttribute('hidden'), false);
  assert.equal(s.q('[data-graph-error-title]').textContent, T('graph.error.title'));
  assert.ok(s.q('[data-graph-status]').textContent.includes(T('error.unavailable')), s.q('[data-graph-status]').textContent);
  assert.equal(s.q('[data-graph-status]').querySelectorAll('[data-graph-withheld]').length, 0);
  const retry = s.control(s.q('[data-graph-status]'), 'retry');
  assert.ok(retry && !s.control(s.q('[data-graph-status]'), 'reload'));
  fail = null;
  const before = s.pageReads().length;
  s.click(retry);
  await s.settle();
  assert.equal(s.pageReads().length, before + 1);
  assert.equal(s.q('[data-graph-error-title]').hasAttribute('hidden'), true);
  assert.deepEqual(s.nodes().sort(), [ID.A, ID.B].sort());
  assert.equal(s.control(s.q('[data-graph-status]'), 'retry'), undefined);
  // A 404 of the first seed read offers Reload; stored_state_unreadable shows its status text with Retry.
  const missing = setup({server: {page: () => errorEnvelope('not_found', RETRY.NEW_HUMAN_REQUEST)}});
  await missing.settle();
  assert.equal(missing.q('[data-graph-error-title]').hasAttribute('hidden'), false);
  assert.ok(missing.control(missing.q('[data-graph-status]'), 'reload') && !missing.control(missing.q('[data-graph-status]'), 'retry'));
  const unreadable = setup({server: {page: read => governedPage(read, {status: 'stored_state_unreadable'})}});
  await unreadable.settle();
  assert.ok(unreadable.q('[data-graph-status]').textContent.includes(T('graph.status.stored_state_unreadable')));
  assert.ok(unreadable.control(unreadable.q('[data-graph-status]'), 'retry'));
  // E47: an unknown page status fails the first seed read with the unreadable page text.
  const later = setup({server: {page: read => governedPage(read, {status: 'later'})}});
  await later.settle();
  assert.ok(later.q('[data-graph-status]').textContent.includes(T('graph.branch.unreadable')), later.q('[data-graph-status]').textContent);
  assert.ok(!later.q('[data-graph-status]').textContent.includes('later'));
  for (const screen of [s, missing, unreadable, later]) screen.screen.close();
});

test('S18-GF4 after values were shown, the loss of the lease is F9 (the withheld status), not the error state', async () => {
  const s = setup({server: {page: read => (s.fail ? withheldPage() : serve(s.world, read))}});
  await s.settle();
  s.fail = true;
  s.events.dispatchEvent(new Event('focus'));
  await s.settle();
  assert.equal(s.screen.state.withheld, 'withheld');
  assert.equal(s.q('[data-graph-error-title]').hasAttribute('hidden'), true);
  assert.equal(s.q('[data-graph-status]').textContent, T('graph.withheld.withheld'));
});

test('S18-GF5 E31 E32 a body that the transport refuses fails the whole read: members stay, Retry shows, nothing throws', async () => {
  const deep = `${'['.repeat(40)}${']'.repeat(40)}`;
  const bodies = {deep: `{"api_version":1,"kind":"read","content_state":"governed","data":${deep}}`,
    digits: `{"api_version":1,"kind":"read","content_state":"governed","data":{"value":${'9'.repeat(5000)}}}`,
    large: `{"api_version":1,"kind":"read","content_state":"governed","data":{"text":"${'a'.repeat(1_048_577)}"}}`};
  for (const [name, raw] of Object.entries(bodies)) {
    const s = setup({server: {page: read => (read.query.root && read.query.cursor ? {raw} : serve(s.world, read))}});
    await s.settle();
    s.click(s.control(s.row(`e:${ID.A}`), 'expand'));
    await s.settle();
    const key = s.screen.state.order[0];
    s.click(s.control(s.row(`e:${ID.A}`), 'loadMore'));
    await s.settle();
    assert.deepEqual(s.screen.state.targets[key].failed, {retry: 'retry', code: 'unavailable', cursor: 'A:1:before'}, name);
    assert.ok(s.nodes().includes(ID.n) && s.nodes().includes(ID.m), `${name}: page 1 members stay`);
    assert.ok(s.control(s.row(`e:${ID.A}`), 'retry'), name);
    s.screen.close();
  }
});

test('S18-GF8 E134 a number field is trimmed first, then digits with no leading zero, in the form and in the filter panel', () => {
  const base = {text: 'a', platforms: '', namespaces: '', kinds: [], captured_from: '', captured_to: '', member_limit: '', entity_limit: '',
    neighbor_limit: '', include_synthetic: false};
  assert.equal(parseSearchForm({...base, member_limit: ' 7 '}).payload.member_limit, 7);
  assert.deepEqual(parseSearchForm({...base, member_limit: '007'}).errors, ['member_limit']);
  assert.deepEqual(parseSearchForm({...base, member_limit: ' 07'}).errors, ['member_limit']);
  const values = {max_hops: '', node_limit: '', relationship_limit: '', work_limit: '', direction: '', kind: '', platform: '', namespace: '',
    predicate: '', basis: '', observation: ''};
  assert.deepEqual(parseFilterForm({...values, max_hops: ' 2 '}).filters, {max_hops: '2'});
  assert.deepEqual(parseFilterForm({...values, node_limit: '007'}).errors, ['node_limit']);
  assert.deepEqual(parseFilterForm({...values, work_limit: ' 07'}).errors, ['work_limit']);
});

test('S18-GF12 E100 E114 Search is disabled and a second submit sends nothing while the first GC1 has no answer', async () => {
  const deferred = () => { let resolve; const promise = new Promise(yes => { resolve = yes; }); return {promise, resolve}; };
  const s = setup({path: '/knowledge/graph'});
  await s.settle();
  field(s, '[data-graph-search]', 'text').value = 'aster';
  const held = deferred();
  s.server.hold['/graph/searches'] = held;
  submit(s, '[data-graph-search]');
  assert.equal(s.q('[data-graph-search]').querySelectorAll('button').find(node => node.getAttribute('type') === 'submit').disabled, true);
  field(s, '[data-graph-search]', 'text').value = 'other';
  submit(s, '[data-graph-search]');
  held.resolve();
  await s.settle();
  assert.equal(s.commands.length, 1);
  assert.equal(s.commands[0].payload.text, 'aster');
});

test('S18-GF13 Back to a URL with no search closes the search, aborts the pending GR1 read and shows the empty form', async () => {
  const deferred = () => { let resolve; const promise = new Promise(yes => { resolve = yes; }); return {promise, resolve}; };
  const s = setup({path: '/knowledge/graph'});
  await s.settle();
  field(s, '[data-graph-search]', 'text').value = 'aster';
  const held = deferred();
  s.server.hold[`/graph/searches/${SEARCH}`] = held;
  submit(s, '[data-graph-search]');
  await s.settle();
  assert.equal(s.place.href, `${ORIGIN}/knowledge/graph?search=${SEARCH}`);
  assert.notEqual(s.screen.state.search.headerToken, null, 'GR1 is pending');
  s.place.history.back(s.events);
  assert.equal(s.screen.state.search, null);
  assert.equal(s.q('[data-graph-search]').hasAttribute('hidden'), false);
  assert.equal(s.canvas().hasAttribute('hidden'), true);
  held.resolve();
  await s.settle();
  assert.equal(s.screen.state.search, null, 'the late GR1 answer opens nothing');
  assert.equal(s.pageReads().length, 0);
  // Control: Back from a selection to the same search keeps the search open.
  const same = setup();
  await same.settle();
  same.click(same.control(same.row(`e:${ID.A}`), 'select'));
  same.place.history.back(same.events);
  assert.equal(same.screen.state.search.id, SEARCH);
});

test('S18-GF15 a good replay ends the F4 of a branch: its items show again and its Retry goes away', async () => {
  let fail = true;
  const s = setup({server: {page: read => (fail && read.query.root === ID.A ? errorEnvelope('unavailable', RETRY.SAME_READ) : serve(s.world, read))}});
  await s.settle();
  s.click(s.control(s.row(`e:${ID.A}`), 'expand'));
  await s.settle();
  const key = s.screen.state.order[0];
  assert.ok(s.screen.state.targets[key].failed);
  assert.ok(s.control(s.row(`e:${ID.A}`), 'retry'));
  assert.ok(!s.nodes().includes(ID.n));
  fail = false;
  s.events.dispatchEvent(new Event('focus'));
  await s.settle();
  assert.equal(s.screen.state.replayResult.ok, true);
  assert.equal(s.screen.state.targets[key].failed, null);
  assert.equal(s.control(s.row(`e:${ID.A}`), 'retry'), undefined);
  assert.ok(s.nodes().includes(ID.n), 'the items of the branch show again');
  // A failed replay keeps the F4 and its Retry.
  fail = true;
  s.click(s.control(s.row(`e:${ID.A}`), 'collapse'));
  await s.settle();
  s.click(s.control(s.row(`e:${ID.A}`), 'expand'));
  await s.settle();
  s.events.dispatchEvent(new Event('focus'));
  await s.settle();
  assert.equal(s.screen.state.replayResult.ok, false);
  assert.ok(s.control(s.row(`e:${ID.A}`), 'retry'));
  s.screen.close();
});

// S18 round 1 (reviews/S18-r1/accepted.md) ----------------------------------------------------------------------------------

test('C1 R10 a collapse of a branch while its replay page is held ends the replay; the next focus reads again and Expand comes back', async () => {
  let release = null;
  const s = setup({server: {holdPage: read => (release === null && read.query.root === ID.A && s.screen.state.replay !== null
    ? new Promise(resolve => { release = resolve; }) : null)}});
  await s.settle();
  s.click(s.control(s.row(`e:${ID.A}`), 'expand'));
  await s.settle();
  s.events.dispatchEvent(new Event('focus'));
  await s.settle();
  assert.ok(release, 'the replay page of A is held');
  assert.notEqual(s.screen.state.replay, null);
  s.click(s.control(s.row(`e:${ID.A}`), 'collapse'));
  await s.settle();
  release('lost');
  await s.settle();
  assert.equal(s.screen.state.replay, null, 'the replay ended with the seed');
  assert.equal(s.screen.state.replayResult.ok, true);
  assert.ok(s.control(s.row(`e:${ID.A}`), 'expand'), 'Expand is offered again');
  const before = s.pageReads().length;
  s.events.dispatchEvent(new Event('focus'));
  await s.settle();
  assert.ok(s.pageReads().length > before, 'the next focus reads the seed again');
  s.screen.close();
});

test('C3 E130 arrows act with focus on an entity list row; a relationship row has no arrow target', async () => {
  const s = setup();
  await s.settle();
  // Literal IDs: the seed rows in keyboard order are B (above) and A (below) (E130, E83).
  const [first, second] = s.rows().map(row => row.slice(2));
  assert.deepEqual([first, second], [ID.B, ID.A]);
  s.row(`e:${first}`).focus();
  const announced = s.live();
  // Near miss: ArrowRight from the row has no candidate within 45 degrees; the focus and the live region stay.
  s.key(s.row(`e:${first}`), 'ArrowRight');
  assert.equal(s.document.activeElement, s.row(`e:${first}`));
  assert.equal(s.live(), announced);
  // Ctrl, Meta or Alt with an arrow changes nothing.
  for (const modifier of ['ctrlKey', 'metaKey', 'altKey']) {
    s.key(s.row(`e:${first}`), 'ArrowDown', {[modifier]: true});
    assert.equal(s.document.activeElement, s.row(`e:${first}`), modifier);
  }
  s.key(s.row(`e:${first}`), 'ArrowDown');
  assert.notEqual(s.document.activeElement, s.row(`e:${first}`));
  assert.equal(s.document.activeElement, s.row(`e:${second}`), 'the focus goes to the row of A');
  s.key(s.row(`e:${second}`), 'ArrowUp');
  assert.equal(s.document.activeElement, s.row(`e:${first}`), 'and back to the row of B');
  // A relationship row: no arrow moves the focus.
  s.click(s.control(s.row(`e:${ID.A}`), 'expand'));
  await s.settle();
  const relationship = s.rows().find(row => row.startsWith('r:'));
  assert.ok(relationship);
  s.row(relationship).focus();
  for (const key of ['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight']) {
    const state = s.screen.state;
    s.key(s.row(relationship), key);
    assert.equal(s.document.activeElement, s.row(relationship), key);
    assert.equal(s.screen.state, state, key);
  }
  s.screen.close();
});

test('C4 AC2 S18-G23 workspace URL keys on a graph URL leave the graph inspector', async () => {
  const rows = [];
  for (const [key, value] of [['candidate', OTHER], ['lineage', OTHER], ['scope', OTHER], ['turn', OTHER], ['candidate', 'x'], ['lineage', 'x'],
    ['scope', 'x'], ['turn', 'x'], ['utm', '1']]) {
    const s = setup({path: `/knowledge/graph?search=${SEARCH}&select=e:${ID.A}&${key}=${value}`});
    await s.settle();
    const label = `${key}=${value}`;
    assert.equal(s.inspector().getAttribute('data-inspector-kind'), 'graph_entity', label);
    assert.deepEqual(s.calls.filter(call => !call.startsWith('GET /graph/')), [], `${label}: no read outside the graph routes`);
    assert.ok(s.inspector().textContent.includes('A@seed'), `${label}: the label of A shows`);
    assert.deepEqual(s.screen.state.selection, {kind: 'entity', id: ID.A}, label);
    s.screen.close();
    rows.push(label);
  }
  assert.equal(rows.length, 9);
});

test('C4 AC8 the workspace of a non-graph shell keeps its URL selection: ?candidate opens the candidate inspector', async () => {
  for (const key of ['candidate', 'lineage', 'scope', 'turn']) {
    const s = setup({path: `/?${key}=${OTHER}`, graph: false});
    await s.settle();
    assert.equal(s.inspector().getAttribute('data-inspector-kind'), {candidate: 'candidate', lineage: 'task_lineage', scope: 'scope_review',
      turn: 'conversation_turn'}[key], key);
    assert.equal(s.calls.filter(call => call.includes(OTHER)).length, 1, `${key}: one read of the selection`);
  }
  // entry.mjs mounts the workspace of the graph shell with no URL selection, and of each other shell with it.
  const entry = readFileSync(new URL('../../src/smi_review/static/client/entry.mjs', import.meta.url), 'utf8');
  assert.ok(entry.includes('mountWorkspace({...options, urlSelection: mountScreen !== mountGraph})'));
});

test('C6 S18-GF13 a history jump from a selection to no search clears the graph inspector', async () => {
  for (const kind of ['entity', 'relationship']) {
    const s = setup({path: '/knowledge/graph'});
    await s.settle();
    field(s, '[data-graph-search]', 'text').value = 'aster';
    submit(s, '[data-graph-search]');
    await s.settle();
    await s.settle();
    let text = 'A@seed';
    if (kind === 'entity') s.click(s.control(s.row(`e:${ID.A}`), 'select'));
    else {
      s.click(s.control(s.row(`e:${ID.A}`), 'expand'));
      await s.settle();
      s.click(s.control(s.row(`r:${REL.An}`), 'select'));
      text = 'n@A';
    }
    await s.settle();
    assert.equal(s.inspector().getAttribute('data-inspector-kind'), `graph_${kind}`, kind);
    assert.ok(s.inspector().textContent.includes(text), `${kind}: the value shows before the jump`);
    // A 2-entry jump: from the selection to /knowledge/graph with no search.
    s.place.history.entries.pop();
    s.place.history.back(s.events);
    assert.equal(s.screen.state.search, null);
    assert.equal(s.inspector().getAttribute('data-inspector-kind'), null, `${kind}: the inspector holds no graph kind`);
    assert.ok(!s.inspector().textContent.includes(text), `${kind}: the governed value is gone`);
    s.events.dispatchEvent(new Event('focus'));
    s.time.tick(20 * 60 * 1000);
    await s.settle();
    assert.ok(!s.inspector().textContent.includes(text), `${kind}: still gone after focus and expiry`);
    s.screen.close();
  }
  // Near-miss control: a single Back to ?search=<S> keeps the search and shows the none inspector state.
  const s = setup({path: '/knowledge/graph'});
  await s.settle();
  field(s, '[data-graph-search]', 'text').value = 'aster';
  submit(s, '[data-graph-search]');
  await s.settle();
  await s.settle();
  s.click(s.control(s.row(`e:${ID.A}`), 'select'));
  s.place.history.back(s.events);
  await s.settle();
  assert.equal(s.screen.state.search.id, SEARCH);
  assert.equal(s.inspector().getAttribute('data-inspector-kind'), 'graph_entity');
  assert.equal(s.inspector().textContent, T('graph.inspector.none'));
  // close() clears it too.
  s.click(s.control(s.row(`e:${ID.A}`), 'select'));
  s.screen.close();
  assert.equal(s.inspector().getAttribute('data-inspector-kind'), null, 'close clears the graph inspector');
});

test('C8 AC13 the inspector shows a missing required attribute state as unreadable text with its label', async () => {
  const caption = {assertion_id: 'a', subject_id: 's', field: 'caption', value: 'example caption', locator: '$.caption', reason: null};
  for (const [locale, expected] of [['en', `${T('graph.label.state')}: ${T('graph.code.unreadable')}`],
    ['ko', `${catalogs.ko['graph.label.state']}: ${catalogs.ko['graph.code.unreadable']}`]]) {
    const s = setup({locale, server: {page: read => {
      const envelope = serve(s.world, read);
      if (!read.query.root) envelope.data.nodes = envelope.data.nodes.map(node => (node.entity_id === ID.A ? {...node, attributes: [caption]} : node));
      return envelope;
    }}});
    await s.settle();
    s.click(s.control(s.row(`e:${ID.A}`), 'select'));
    await s.settle();
    assert.equal(s.inspector().getAttribute('data-inspector-kind'), 'graph_entity');
    assert.ok(s.inspector().textContent.includes(expected), `${locale}: ${s.inspector().textContent}`);
    s.screen.close();
  }
});

// S18-R2-C3: a button inside a list row keeps its own key activation ------------------------------------------------------------

/** Press `key` on `node` as a browser does: a cancelable keydown, then the native activation (a click) only when the keydown was not
 * prevented. The DOM shim has no native activation. Returns `defaultPrevented` of the keydown. */
async function press(s, node, key) {
  const down = event('keydown', {key});
  node.dispatchEvent(down);
  if (!down.defaultPrevented) node.dispatchEvent(event('click'));
  await s.settle();
  return down.defaultPrevented;
}

// Each list row button of the entity row of A: the server, the steps that make the control show, and its effect.
const ROW_BUTTONS = [
  ['expand', {}, async () => {}, s => s.screen.state.order.length === 1],
  ['pin', {}, async () => {}, s => s.screen.state.geometry[ID.A].pinned === true],
  ['unpin', {}, async s => { s.click(s.control(s.row(`e:${ID.A}`), 'pin')); await s.settle(); }, s => s.screen.state.geometry[ID.A].pinned === false],
  ['collapse', {}, async s => { s.click(s.control(s.row(`e:${ID.A}`), 'expand')); await s.settle(); }, s => s.screen.state.order.length === 0],
  ['loadMore', {}, async s => { s.click(s.control(s.row(`e:${ID.A}`), 'expand')); await s.settle(); },
    s => s.reads.at(-1).query.cursor === 'A:1:before' && s.nodes().includes(ID.k)],
  ['retry', {failFirst: 'lost'}, async s => { s.click(s.control(s.row(`e:${ID.A}`), 'expand')); await s.settle(); },
    s => s.reads.filter(read => read.query.root === ID.A).length === 2 && !s.screen.state.targets[s.screen.state.order[0]].failed],
  ['reload', {failFirst: errorEnvelope('unavailable', RETRY.NEW_HUMAN_REQUEST)}, async s => { s.click(s.control(s.row(`e:${ID.A}`), 'expand')); await s.settle(); },
    s => s.reads.filter(read => read.query.root === ID.A).length === 2 && !s.screen.state.targets[s.screen.state.order[0]].failed],
];

test('C3 AC10 AC16 Enter on a list row button runs that button', async () => {
  for (const key of ['Enter', ' ']) {
    for (const [control, {failFirst}, prepare, effect] of ROW_BUTTONS) {
      let failed = false;
      const s = setup({server: {page: read => (failFirst && read.query.root === ID.A && !failed ? (failed = true, failFirst) : serve(s.world, read))}});
      await s.settle();
      await prepare(s);
      const button = s.control(s.row(`e:${ID.A}`), control);
      assert.ok(button, `${control} shows on the row of A`);
      button.focus();
      const prevented = await press(s, button, key);
      assert.equal(prevented, false, `${JSON.stringify(key)} on ${control}: the keydown is left to the button`);
      assert.ok(effect(s), `${JSON.stringify(key)} on ${control}: the control acted`);
      assert.equal(s.screen.state.selection, null, `${JSON.stringify(key)} on ${control}: no selection`);
      s.screen.close();
    }
  }
});

test('C3 controls: Enter on an entity row or a relationship row selects its item; Enter on a node still selects', async () => {
  const s = setup();
  await s.settle();
  s.row(`e:${ID.A}`).focus();
  assert.equal(await press(s, s.row(`e:${ID.A}`), 'Enter'), true);
  assert.deepEqual(s.screen.state.selection, {kind: 'entity', id: ID.A});
  s.click(s.control(s.row(`e:${ID.A}`), 'expand'));
  await s.settle();
  const relationship = s.rows().find(row => row.startsWith('r:'));
  assert.ok(relationship);
  s.row(relationship).focus();
  assert.equal(await press(s, s.row(relationship), 'Enter'), true);
  assert.deepEqual(s.screen.state.selection, {kind: 'relationship', id: relationship.slice(2)});
  s.node(ID.B).focus();
  assert.equal(await press(s, s.node(ID.B), 'Enter'), true);
  assert.deepEqual(s.screen.state.selection, {kind: 'entity', id: ID.B});
  // Near miss: the select button inside the row selects through its own click, not through the row handler; also on a relationship row.
  s.control(s.row(`e:${ID.A}`), 'select').focus();
  assert.equal(await press(s, s.control(s.row(`e:${ID.A}`), 'select'), 'Enter'), false);
  assert.deepEqual(s.screen.state.selection, {kind: 'entity', id: ID.A});
  for (const key of ['Enter', ' ']) {
    s.click(s.control(s.row(`e:${ID.A}`), 'select'));
    s.control(s.row(relationship), 'select').focus();
    assert.equal(await press(s, s.control(s.row(relationship), 'select'), key), false, JSON.stringify(key));
    assert.deepEqual(s.screen.state.selection, {kind: 'relationship', id: relationship.slice(2)}, JSON.stringify(key));
  }
  s.screen.close();
});

// S18-R2-C4: one-neighbour branches (real PR memberships hold no root, E89) ------------------------------------------------------

/** A branch page of A as the real PR route gives it: the nodes and relationships `names`, a membership without the root, `cursor`. */
function branchOfA(read, {entities, relationships, cursor = null}) {
  const world = serve({withdrawn: false}, read).data;
  return governedPage(read, {status: entities.length || relationships.length ? 'ok' : 'empty', cursor,
    nodes: world.nodes.filter(node => entities.includes(node.entity_id)),
    relationships: world.relationships.filter(edge => relationships.includes(edge.relationship_id)),
    memberships: {b: {entity_ids: entities, relationship_ids: relationships}}});
}

const BRANCH_NOTICES = ['branch_empty', 'no_items_more'];

test('C4 P37 a branch with one neighbour shows no empty notice', async () => {
  for (const locale of ['en', 'ko']) {
    const s = setup({locale, server: {page: read => (read.query.root ? branchOfA(read, {entities: [ID.n], relationships: [REL.An]}) : serve(s.world, read))}});
    await s.settle();
    s.click(s.control(s.row(`e:${ID.A}`), 'expand'));
    await s.settle();
    assert.deepEqual(s.edges(), [REL.An], locale);
    const kinds = notices(s).map(([kind]) => kind);
    assert.ok(kinds.length > 0, `${locale}: the branch has notices`);
    assert.deepEqual(kinds.filter(kind => BRANCH_NOTICES.includes(kind)), [], `${locale}: ${JSON.stringify(notices(s))}`);
    s.screen.close();
  }
});

test('C4 E88 a first page with one neighbour and a cursor shows no noItemsMore notice', async () => {
  for (const locale of ['en', 'ko']) {
    const s = setup({locale, server: {page: read => (read.query.root ? branchOfA(read, {entities: [ID.n], relationships: [REL.An], cursor: 'A:1'})
      : serve(s.world, read))}});
    await s.settle();
    s.click(s.control(s.row(`e:${ID.A}`), 'expand'));
    await s.settle();
    assert.deepEqual(s.edges(), [REL.An], locale);
    const kinds = notices(s).map(([kind]) => kind);
    assert.deepEqual(kinds.filter(kind => BRANCH_NOTICES.includes(kind)), [], `${locale}: ${JSON.stringify(notices(s))}`);
    assert.ok(kinds.includes('more'), `${locale}: the more notice shows`);
    assert.ok(s.control(s.row(`e:${ID.A}`), 'loadMore'), `${locale}: Load more shows`);
    s.screen.close();
  }
});

test('C4 controls: an empty membership shows branch_empty with no cursor and no_items_more with a cursor, in EN and KO', async () => {
  for (const locale of ['en', 'ko']) {
    for (const [cursor, kind, key] of [[null, 'branch_empty', 'graph.branch.empty'], ['A:1', 'no_items_more', 'graph.branch.noItemsMore']]) {
      const s = setup({locale, server: {page: read => (read.query.root ? branchOfA(read, {entities: [], relationships: [], cursor}) : serve(s.world, read))}});
      await s.settle();
      s.click(s.control(s.row(`e:${ID.A}`), 'expand'));
      await s.settle();
      assert.deepEqual(s.edges(), [], `${locale} ${kind}`);
      assert.ok(notices(s).some(([name, text]) => name === kind && text === catalogs[locale][key]), `${locale} ${kind}: ${JSON.stringify(notices(s))}`);
      s.screen.close();
    }
  }
});

// S18-R2-C2: the hidden root value of a detached open branch comes back after F9 -------------------------------------------------

test('C2 E105 AC7 after 45 s with no network, a good replay shows the detached root m, q and their edge again', async () => {
  let lost = false;
  const fresh = read => ({...serve(s.world, read), checked_at: new Date(s.time.wall()).toISOString(), display_valid_until: new Date(s.time.wall() + 600_000).toISOString()});
  const s = setup({server: {page: read => (lost ? 'lost' : fresh(read))}});
  await s.settle();
  s.click(s.control(s.row(`e:${ID.A}`), 'expand'));
  await s.settle();
  s.click(s.control(s.row(`e:${ID.m}`), 'expand'));
  await s.settle();
  s.click(s.control(s.row(`e:${ID.A}`), 'collapse'));
  await s.settle();
  assert.ok(s.nodes().includes(ID.m) && s.nodes().includes(ID.q), 'control: m and q show after the collapse of A');
  lost = true;
  await s.time.tick(45_000);
  assert.notEqual(s.screen.state.withheld, null, 'the lease ended while the network was lost');
  assert.deepEqual(s.nodes(), []);
  lost = false;
  s.events.dispatchEvent(new Event('focus'));
  await s.settle();
  assert.equal(s.screen.state.withheld, null);
  assert.ok(s.nodes().includes(ID.m) && s.nodes().includes(ID.q), JSON.stringify(s.nodes()));
  assert.deepEqual(s.edges(), [REL.mq]);
  const title = s.q('[data-graph-targets]').querySelectorAll('[data-graph-target]')
    .find(node => node.getAttribute('data-graph-target') === s.screen.state.order[0]).querySelector('h2').textContent;
  assert.equal(title, T('graph.branch.title').replace('{label}', 'm@A'));
  s.screen.close();
});

// S18-R2-C1: an applied ordinary page bounds the display lease (AC7, R9) ------------------------------------------------------------

const iso = ms => new Date(ms).toISOString();
/** The world page with fresh metadata: checked now, valid until `until` (default 30 s after now). */
const timed = (s, read, until = null) => ({...serve(s.world, read), checked_at: iso(s.time.wall()), display_valid_until: iso(until ?? s.time.wall() + 30_000)});

test('C1 AC7 an ordinary branch page with an earlier deadline ends the lease at that deadline', async () => {
  for (const mode of ['first', 'more']) {
    // The seed lease is 30 s; the first page of A (or its Load more page) is valid until 5 s after START.
    const short = read => read.query.root === ID.A && (mode === 'first' ? !read.query.cursor : Boolean(read.query.cursor));
    const s = setup({server: {page: read => timed(s, read, short(read) ? START + 5000 : null)}});
    await s.settle();
    s.click(s.control(s.row(`e:${ID.A}`), 'expand'));
    await s.settle();
    if (mode === 'more') { s.click(s.control(s.row(`e:${ID.A}`), 'loadMore')); await s.settle(); }
    const value = mode === 'first' ? ID.n : ID.k;
    s.click(s.control(s.row(`e:${value}`), 'select'));
    await s.settle();
    assert.ok(s.nodes().includes(value), `${mode}: control, the page value shows before its deadline`);
    assert.ok(governedText(s).includes('@A'), mode);
    const reads = s.pageReads().length;
    await s.time.tick(4999);
    assert.equal(s.screen.state.withheld, null, `${mode}: 1 ms before the deadline the values show`);
    await s.time.tick(1);
    assert.equal(s.screen.state.withheld, 'expired', mode);
    assert.deepEqual([s.nodes(), s.edges(), s.rows()], [[], [], []], mode);
    assert.ok(!governedText(s).includes('@'), `${mode}: ${governedText(s)}`);
    assert.equal(s.inspector().querySelector('[data-graph-inspector]').getAttribute('data-graph-inspector'), 'unavailable', mode);
    assert.equal(s.pageReads().length, reads, `${mode}: the deadline starts no PR read (R7)`);
    s.screen.close();
  }
});

test('C1 control: an ordinary page with a later deadline does not make the lease longer', async () => {
  let lost = false;
  const s = setup({server: {page: read => (lost ? 'lost' : timed(s, read, read.query.root === ID.A ? START + 60_000 : null))}});
  await s.settle();
  s.click(s.control(s.row(`e:${ID.A}`), 'expand'));
  await s.settle();
  assert.ok(s.nodes().includes(ID.n));
  lost = true;
  await s.time.tick(29_999);
  assert.equal(s.screen.state.withheld, null, 'the seed lease holds until 30 s');
  assert.ok(s.nodes().includes(ID.n));
  await s.time.tick(1);
  assert.notEqual(s.screen.state.withheld, null, 'the seed lease ends at 30 s; the later branch deadline does not extend it');
  assert.deepEqual(s.nodes(), []);
  s.screen.close();
});

test('C1 R15 filters during a held replay: the new first page with the earlier deadline still ends the lease after the replay', async () => {
  const held = [];
  let holding = false;
  const s = setup({server: {
    page: read => timed(s, read, read.query.root === ID.A && read.query.basis ? START + 13_000 : null),
    holdPage: read => (holding && !read.query.basis ? new Promise(resolve => held.push(resolve)) : null)}});
  await s.settle();
  s.click(s.control(s.row(`e:${ID.A}`), 'expand'));
  await s.settle();
  await s.time.tick(10_000);
  holding = true;
  s.events.dispatchEvent(new Event('focus'));
  await s.settle();
  assert.notEqual(s.screen.state.replay, null, 'the replay is held');
  field(s, '[data-graph-filters]', 'basis').value = 'observed';
  submit(s, '[data-graph-filters]');
  await s.settle();
  assert.deepEqual(s.screen.state.filters, {basis: ['observed']});
  assert.ok(s.reads.some(read => read.query.root === ID.A && read.query.basis), 'the new first page of A was read');
  await s.time.tick(1000);
  holding = false;
  for (const resolve of held.splice(0)) resolve(null);
  await s.settle();
  assert.equal(s.screen.state.replay, null, 'the replay ended');
  assert.equal(s.screen.state.withheld, null);
  assert.ok(s.nodes().length > 0);
  await s.time.tick(1999);
  assert.equal(s.screen.state.withheld, null, '1 ms before the deadline of the filters page the values show');
  await s.time.tick(1);
  assert.equal(s.screen.state.withheld, 'expired', 'the end of the replay did not remove the earlier deadline');
  assert.deepEqual(s.nodes(), []);
  s.screen.close();
});

test('C1 E63 an ordinary page with content_state withheld clears every governed value through the freshness view (F9)', async () => {
  for (const locale of ['en', 'ko']) {
    const s = setup({locale, server: {page: read => (read.query.root === ID.A ? withheldPage() : timed(s, read))}});
    await s.settle();
    s.click(s.control(s.row(`e:${ID.B}`), 'select'));
    await s.settle();
    assert.ok(governedText(s).includes('B@seed'), `${locale}: control, the seed label shows`);
    const reads = s.pageReads().length;
    s.click(s.control(s.row(`e:${ID.A}`), 'expand'));
    await s.settle();
    assert.equal(s.screen.state.withheld, 'withheld', locale);
    assert.deepEqual([s.nodes(), s.edges(), s.rows()], [[], [], []], locale);
    assert.ok(!governedText(s).includes('@'), `${locale}: ${governedText(s)}`);
    assert.equal(s.q('[data-graph-status]').textContent, catalogs[locale]['graph.withheld.withheld'], locale);
    assert.equal(s.pageReads().length, reads + 1, `${locale}: only the branch read`);
    s.screen.close();
  }
});

// S18-R3-C6 (R9): no label function of the screen holds a governed value after the element left the screen -----------------------

/** The elements of the screen that hold a governed text: the name of each list row and the title of each branch. */
const governedElements = s => [...s.all('[data-graph-row]').map(row => row.querySelector('[data-graph-name]')),
  ...s.q('[data-graph-targets]').querySelectorAll('[data-graph-target]').map(item => item.querySelector('h2'))].filter(Boolean);
/** Empty each kept element, switch the locale and give each text that a label function wrote into a kept element. */
const relabelled = (s, kept, locale) => {
  for (const node of kept) node.textContent = '';
  s.translator.set(locale);
  return kept.map(node => node.textContent).filter(Boolean);
};

test('R9 a withheld screen keeps no label function of a governed row', async () => {
  let withheld = false;
  const s = setup({server: {page: read => (withheld ? withheldPage() : serve(s.world, read))}});
  await s.settle();
  s.click(s.control(s.row(`e:${ID.A}`), 'expand'));
  await s.settle();
  const name = () => s.row(`e:${ID.n}`).querySelector('[data-graph-name]');
  const english = name().textContent;
  assert.ok(english.includes('n@A'), english);
  s.translator.set('ko');
  assert.ok(name().textContent.includes('n@A') && name().textContent !== english, `control: the shown row is in KO: ${name().textContent}`);
  s.translator.set('en');
  const kept = name();
  withheld = true;
  s.events.dispatchEvent(new Event('focus'));
  await s.settle();
  assert.equal(s.screen.state.withheld, 'withheld');
  assert.equal(kept.isConnected ?? false, false);
  kept.textContent = '';
  s.translator.set('ko');
  assert.equal(kept.textContent, '');
  s.screen.close();
});

test('C6 R9 after a policy removal, a collapse and the close of a search no label function writes a governed value', async () => {
  // A policy removal: the replay page of the branch of m gives root_unavailable (S18-GF1); m, q and their row and title leave.
  {
    const s = setup();
    await s.settle();
    s.click(s.control(s.row(`e:${ID.A}`), 'expand'));
    await s.settle();
    s.click(s.control(s.row(`e:${ID.m}`), 'expand'));
    await s.settle();
    const kept = governedElements(s);
    assert.ok(kept.length >= 6, `${kept.length}`);
    s.world.withdrawn = true;
    s.events.dispatchEvent(new Event('focus'));
    await s.settle();
    assert.ok(!s.nodes().includes(ID.m) && !s.nodes().includes(ID.q), JSON.stringify(s.nodes()));
    const gone = kept.filter(node => !(node.isConnected ?? false));
    assert.ok(gone.length >= 3, `${gone.length}`);
    assert.deepEqual(relabelled(s, gone, 'ko'), [], 'policy removal');
    s.screen.close();
  }
  // A collapse: the rows of n and m and the title of the branch of A leave.
  {
    const s = setup();
    await s.settle();
    s.click(s.control(s.row(`e:${ID.A}`), 'expand'));
    await s.settle();
    // The inspector name of n is in the class too: the workspace region drops its labels at each `inspect`.
    s.click(s.control(s.row(`e:${ID.n}`), 'select'));
    const inspected = s.inspector().querySelector('[data-graph-name]');
    assert.ok(inspected.textContent.includes('n@A'), inspected.textContent);
    const kept = [...governedElements(s), inspected];
    s.click(s.control(s.row(`e:${ID.A}`), 'collapse'));
    await s.settle();
    const gone = kept.filter(node => !(node.isConnected ?? false));
    assert.ok(gone.length >= 3, `${gone.length}`);
    assert.deepEqual(relabelled(s, gone, 'ko'), [], 'collapse');
    // Control: the rows that stay on the screen follow the locale.
    assert.ok(s.row(`e:${ID.A}`).querySelector('[data-graph-name]').textContent.length > 0);
    s.screen.close();
  }
  // The close of a search: Back to a URL with no search (S18-GF13).
  {
    const s = setup({path: '/knowledge/graph'});
    await s.settle();
    s.place.history.pushState(null, '', `/knowledge/graph?search=${SEARCH}`);
    s.events.dispatchEvent(new Event('popstate'));
    await s.settle();
    s.click(s.control(s.row(`e:${ID.A}`), 'expand'));
    await s.settle();
    const kept = governedElements(s);
    assert.ok(kept.length >= 4, `${kept.length}`);
    s.place.history.back(s.events);
    await s.settle();
    assert.equal(s.screen.state.search, null);
    assert.deepEqual(relabelled(s, kept, 'ko'), [], 'close of the search');
    s.screen.close();
  }
});

// S18-R3-C7 (P31, P71, AC10): only the seed members are called entity matches ---------------------------------------------------

test('P31 P71 a reached entity is not listed as an entity match', async () => {
  for (const locale of ['en', 'ko']) {
    const match = catalogs[locale]['graph.list.seed'];
    const s = setup({locale});
    await s.settle();
    s.click(s.control(s.row(`e:${ID.A}`), 'expand'));
    await s.settle();
    const list = s.q('[data-graph-list]');
    const order = s.rows();
    assert.ok(order.includes(`e:${ID.n}`) && order.includes(`r:${REL.An}`), `${locale}: ${JSON.stringify(order)}`);
    // No heading of the list calls every row a match.
    const headings = [...list.querySelectorAll('h2'), ...list.querySelectorAll('h3')].map(node => node.textContent);
    assert.ok(headings.length >= 2, `${locale}: ${JSON.stringify(headings)}`);
    assert.deepEqual(headings.filter(text => text === match), [], locale);
    // The seed members A and B are matches; the reached entities n and m and each relationship are not.
    for (const id of [ID.A, ID.B]) assert.ok(s.row(`e:${id}`).textContent.includes(match), `${locale}: the seed member ${id}`);
    for (const row of [`e:${ID.n}`, `e:${ID.m}`, `r:${REL.An}`, `r:${REL.r}`]) assert.ok(!s.row(row).textContent.includes(match), `${locale}: ${row}`);
    s.screen.close();
  }
});

// S18 sign-off: lost checks of the edited tests/test_graph.py, carried on the screen -------------------------------------------

test('S18-SO1 P35 a label with markup is its exact text in the row and the inspector, and makes no element', async () => {
  // Base journey test: the HTML page held '&lt;script&gt;graph-handle&lt;/script&gt;' and not '<script>graph-handle</script>'. The
  // JSON page now holds the raw label; the screen writes it as text.
  const MARKUP = '<script>graph-handle</script>';
  const relabel = envelope => ({...envelope, data: {...envelope.data,
    nodes: envelope.data.nodes.map(node => (node.entity_id === ID.A ? {...node, label: MARKUP} : node))}});
  const s = setup({server: {page: read => relabel(serve({withdrawn: false}, read))}});
  await s.settle();
  const name = s.row(`e:${ID.A}`).querySelectorAll('[data-graph-name]')[0].textContent;
  assert.ok(name.startsWith(`${MARKUP}, `), name);
  assert.ok(!s.row(`e:${ID.B}`).textContent.includes(MARKUP), 'control: another row keeps its own label');
  s.click(s.control(s.row(`e:${ID.A}`), 'select'));
  await s.settle();
  assert.ok(s.inspector().querySelectorAll('[data-graph-name]').some(node => node.textContent.startsWith(MARKUP)));
  assert.ok(!s.document.elements().some(node => node.tagName === 'SCRIPT'));
  s.screen.close();
});

test('S18-SO2 P17 a refused filter keeps the typed values and the shown rows; a refused branch read names the bounds and filters', async () => {
  // Base multi-hop test: the 422 page kept `max_hops` 99 in its form and still showed the selected entity label.
  const s = setup({server: {page: read => (read.query.root ? errorEnvelope('invalid_request', RETRY.NEW_HUMAN_REQUEST) : serve({withdrawn: false}, read))}});
  await s.settle();
  const rows = s.rows();
  const nameA = s.row(`e:${ID.A}`).querySelectorAll('[data-graph-name]')[0].textContent;
  assert.ok(rows.includes(`e:${ID.A}`) && nameA);
  field(s, '[data-graph-filters]', 'max_hops').value = '99';
  submit(s, '[data-graph-filters]');
  await s.settle();
  assert.equal(s.q('[data-graph-filter-status]').textContent, T('graph.filters.range'));
  assert.equal(field(s, '[data-graph-filters]', 'max_hops').value, '99');
  assert.deepEqual(s.rows(), rows);
  assert.ok(!s.pageReads().some(call => call.includes('max_hops')), 'nothing was sent');
  field(s, '[data-graph-filters]', 'max_hops').value = '';
  field(s, '[data-graph-filters]', 'observation').value = OTHER;
  submit(s, '[data-graph-filters]');
  await s.settle();
  s.click(s.control(s.row(`e:${ID.A}`), 'expand'));
  await s.settle();
  assert.deepEqual(s.reads.at(-1).query.observation, [OTHER]);
  const failed = s.document.elements().filter(node => node.getAttribute?.('data-graph-notice') === 'failed').map(node => node.textContent);
  assert.equal(failed.length, 1);
  assert.ok(failed[0].endsWith(` ${T('graph.filters.retry')}`), failed[0]);
  assert.equal(field(s, '[data-graph-filters]', 'observation').value, OTHER);
  assert.ok(s.row(`e:${ID.A}`).querySelectorAll('[data-graph-name]')[0].textContent.startsWith(nameA.split(', ')[0]));
  s.screen.close();
});
