/** S18 AC5, AC6, AC15: the graph state model. Row IDs refer to `.scratch/pilot-roadmap/contracts/S18-contract.md`.
 *
 * The world pages come from `graph-state-check.mjs` (`serve`); the larger cases build pages with the same keys as a real PR page
 * (`page`). Each expected value is a literal, and each rule test has a near-miss control (C8.4).
 */
import assert from 'node:assert/strict';
import {copyFileSync, mkdtempSync, readFileSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import test from 'node:test';
import {pathToFileURL} from 'node:url';

import {BOUNDS, CONTROLS, SEED, clientBoundNotices, geometryRecord, initialState, offered, offers, reduce, visible} from '../../src/smi_review/static/client/graph-state.mjs';
import {check} from './graph-state-check.mjs';
import {GATE2_MUTATIONS, GATE_MUTATIONS, MUTATIONS, R1FIX_MUTATIONS, R2FIX_MUTATIONS, R3FIX_MUTATIONS} from './graph-state-mutations.mjs';
import {ID, REL, SEARCH, Session, errorEnvelope, page, serve} from './graph-session.mjs';

const CLIENT = new URL('../../src/smi_review/static/client/', import.meta.url);
const hex = n => n.toString(16).padStart(64, '0');
const entity = (id, label = id.slice(0, 6)) => ({entity_id: id, kind: 'account', label, identity: {platform: 'test', namespace: 'public', kind: 'account', native_id: label}});
const link = (id, source, target) => ({relationship_id: id, source, target, predicate: 'author_account', basis: 'observed'});
const pairs = state => offers(state).map(({control, target}) => `${control}(${target ?? ''})`);
const shown = state => [...visible(state).entities.keys()];
const announced = (effects, key) => effects.filter(effect => effect.type === 'announce' && effect.key === key);

// AC15: the checker and its mutations -----------------------------------------------------------------------------------------

test('AC15 the default profile explores depth 10 within the bounds and finds no broken rule', {timeout: 600_000}, async () => {
  const result = await check();
  assert.deepEqual(result.violations, {});
  assert.equal(result.depth, 10);
  assert.ok(result.states > 100_000 && result.states <= 2_000_000, `${result.states}`);
  assert.ok(result.seconds <= 300, `${result.seconds}`);
  for (const key of ['states', 'transitions', 'depth', 'exhausted', 'seconds', 'peakMemory']) assert.ok(key in result, key);
  for (const event of ['answer', 'lost', 'expand', 'collapse', 'loadMore', 'retry', 'reload', 'filters', 'revalidate', 'withhold', 'withdraw',
    'select', 'clearSelection', 'popstate', 'pin', 'unpin', 'drag', 'pan', 'zoom', 'fit', 'resetCamera', 'relayout', 'resetPositions',
    'layoutMode', 'language']) assert.ok(result.seen.includes(event), event);
});

test('AC15 one mutation for each rule R1-R15 makes the checker fail with that rule', {timeout: 600_000}, async () => {
  const source = readFileSync(new URL('graph-state.mjs', CLIENT), 'utf8');
  assert.deepEqual(MUTATIONS.map(([rule]) => rule), Array.from({length: 15}, (_, index) => `R${index + 1}`));
  for (const [rule, depth, old, replacement] of MUTATIONS) {
    assert.equal(source.split(old).length, 2, `${rule}: the mutated text is in the module once`);
    const dir = mkdtempSync(join(tmpdir(), 'graph-mutation-'));
    for (const name of ['graph-layout.mjs', 'registry.mjs']) copyFileSync(new URL(name, CLIENT), join(dir, name));
    writeFileSync(join(dir, 'graph-state.mjs'), source.replace(old, replacement));
    const result = await check({module: pathToFileURL(join(dir, 'graph-state.mjs')).href, firstOnly: true, depth});
    assert.ok(Object.keys(result.violations).some(text => text.startsWith(`${rule} `)), `${rule}: ${JSON.stringify(result.violations)}`);
  }
});

// AC15 controls table (E112, E113) -------------------------------------------------------------------------------------------

test('AC15 table: no search offers only newSearch; seed loading offers filters', () => {
  assert.deepEqual(pairs(initialState()), ['newSearch()']);
  const session = new Session().start({answer: false});
  assert.deepEqual(pairs(session.state), ['newSearch()', 'pan()', 'zoom()', 'fit()', 'resetCamera()', 'layoutMode()', 'listPage()', 'filters()']);
});

test('AC15 table and E112: seed shown with a cursor, without it, empty, failed and restart', () => {
  const session = new Session().start();
  const list = pairs(session.state);
  for (const item of ['loadMore(seed)', `select(e:${ID.A})`, 'filters()', 'relayout()', 'resetPositions()', `drag(${ID.A})`]) assert.ok(list.includes(item), item);
  session.send({type: 'loadMore', target: SEED});
  assert.ok(!pairs(session.state).includes('loadMore(seed)'));
  session.answer('seed');
  assert.ok(!pairs(session.state).includes('loadMore(seed)') && session.state.targets.seed.cursor === null);
  const empty = new Session().start({answer: false});
  empty.answer('seed', read => page(read, {status: 'empty'}));
  assert.deepEqual(pairs(empty.state), ['newSearch()', 'pan()', 'zoom()', 'fit()', 'resetCamera()', 'layoutMode()', 'listPage()', 'filters()']);
  const lost = new Session().start();
  lost.send({type: 'loadMore', target: SEED});
  lost.lose('seed');
  assert.ok(pairs(lost.state).includes('retry(seed)') && !pairs(lost.state).includes('reload(seed)') && !pairs(lost.state).includes('loadMore(seed)'));
  const refused = new Session().start();
  refused.send({type: 'loadMore', target: SEED});
  refused.answer('seed', errorEnvelope('invalid_request', 'new-human-request'));
  assert.ok(pairs(refused.state).includes('reload(seed)') && !pairs(refused.state).includes('retry(seed)'));
  const restart = new Session().start();
  restart.send({type: 'loadMore', target: SEED});
  restart.world.withdrawn = true;
  restart.answer('seed');
  assert.ok(pairs(restart.state).includes('reload(seed)') && restart.state.targets.seed.restart);
});

test('AC15 table: selected entity, branch states, selection unavailable, relationship selected, withheld, revalidating', () => {
  const session = new Session().start();
  session.send({type: 'select', kind: 'entity', id: ID.A});
  for (const item of ['clearSelection()', `expand(${ID.A})`, `pin(${ID.A})`]) assert.ok(pairs(session.state).includes(item), item);
  session.send({type: 'expand', id: ID.A});
  const a = session.key('A');
  assert.ok(pairs(session.state).includes(`collapse(${a})`) && !pairs(session.state).includes(`loadMore(${a})`) && pairs(session.state).includes('filters()'));
  session.answer('A');
  assert.ok(pairs(session.state).includes(`loadMore(${a})`) && !pairs(session.state).includes(`expand(${ID.A})`));
  session.expand('B');
  const b = session.key('B');
  // E113: B has no cursor, so loadMore(B) is not offered while loadMore(A) is.
  assert.ok(!pairs(session.state).includes(`loadMore(${b})`) && pairs(session.state).includes(`collapse(${b})`));
  const before = session.state;
  assert.equal(session.send({type: 'loadMore', target: b}).state, before);
  assert.equal(session.last.length, 0);
  session.send({type: 'loadMore', target: a});
  session.lose('A');
  assert.ok(pairs(session.state).includes(`retry(${a})`) && pairs(session.state).includes(`collapse(${a})`));
  const unchanged = session.state;
  assert.equal(session.send({type: 'retry', target: b}).state, unchanged, 'E113 retry(B) with B idle changes nothing');
  assert.equal(session.send({type: 'collapse', target: 'b:none'}).state, unchanged);
  session.send({type: 'select', kind: 'relationship', id: REL.An});
  assert.ok(pairs(session.state).includes('clearSelection()'));
  session.send({type: 'popstate', search: SEARCH, selection: {kind: 'entity', id: ID.k}});
  assert.ok(!pairs(session.state).includes(`expand(${ID.k})`) && !pairs(session.state).includes(`pin(${ID.k})`) && pairs(session.state).includes('clearSelection()'));
  session.send({type: 'revalidate'});
  assert.ok(!pairs(session.state).some(item => /^(loadMore|retry|reload|expand)\(/.test(item)));
  session.send({type: 'withhold', reason: 'expired'});
  assert.deepEqual(pairs(session.state), ['pan()', 'zoom()', 'fit()', 'resetCamera()']);
});

test('E111 C7 400 offers reload; 404 not_found (same-read), 503 and a lost read offer retry', () => {
  for (const [envelope, control] of [[errorEnvelope('invalid_request', 'new-human-request'), 'reload'], [errorEnvelope('not_found', 'same-read'), 'retry'],
    [errorEnvelope('unavailable', 'same-read'), 'retry'], [null, 'retry']]) {
    const session = new Session().start().expand('A', {answer: false});
    if (envelope) session.answer('A', envelope); else session.lose('A');
    const key = session.key('A');
    assert.equal(session.state.targets[key].failed.retry, control);
    assert.ok(offered(session.state, control, key) && !offered(session.state, control === 'retry' ? 'reload' : 'retry', key));
  }
});

test('E76 each pair that offers does not hold changes nothing in a reached state', () => {
  const session = new Session().start().expand('A');
  const state = session.state;
  for (const event of [{type: 'expand', id: ID.A}, {type: 'loadMore', target: 'b:none'}, {type: 'unpin', id: ID.A}, {type: 'select', kind: 'entity', id: ID.q},
    {type: 'retry', target: SEED}, {type: 'reload', target: session.key('A')}, {type: 'collapse', target: SEED}]) {
    const result = reduce(state, event);
    assert.equal(result.state, state, event.type);
    assert.deepEqual(result.effects, []);
  }
});

// R1 membership by reference (E05, E09, E64, E65, E105, E106) --------------------------------------------------------------------

test('E64 E65 a shared entity stays visible with its selection and pin when one branch collapses, in both orders', () => {
  const run = order => {
    const session = new Session().start();
    for (const name of order) session.expand(name);
    session.send({type: 'select', kind: 'entity', id: ID.n});
    session.send({type: 'pin', id: ID.n});
    session.send({type: 'collapse', target: session.key(order[0])});
    assert.ok(shown(session.state).includes(ID.n));
    assert.deepEqual(session.state.selection, {kind: 'entity', id: ID.n});
    assert.equal(session.state.geometry[ID.n].pinned, true);
    return session.state.geometry[ID.n];
  };
  assert.deepEqual(run(['A', 'B']), run(['B', 'A']));
  // Near miss: collapsing both branches removes n.
  const session = new Session().start().expand('A').expand('B');
  session.send({type: 'collapse', target: session.key('A')});
  session.send({type: 'collapse', target: session.key('B')});
  assert.ok(!shown(session.state).includes(ID.n));
});

test('E105 the root of an open branch stays visible with its branch root value after the branch that brought it collapses', () => {
  const session = new Session().start().expand('A').expand('m');
  session.send({type: 'collapse', target: session.key('A')});
  const view = visible(session.state);
  assert.equal(view.entities.get(ID.m).label, 'm@A');
  assert.ok(view.relationships.has(REL.mq) && session.key('m'));
  assert.ok(!view.entities.has(ID.n));
});

test('E106 E09 E05 value precedence: the seed value wins in each arrival order; items merge by ID only', () => {
  const seedPage = (read, extra = []) => page(read, {nodes: [entity(ID.A, 'A'), entity(ID.B, 'A'), ...extra], cursor: read.query.cursor ? null : 'c1'});
  const branchPage = read => page(read, {nodes: [entity(ID.n, 'n branch value')], branch_id: 'x',
    memberships: {x: {entity_ids: [ID.n], relationship_ids: []}}});
  const early = new Session().start({answer: false});
  early.answer('seed', read => seedPage(read, [entity(ID.n, 'n seed value')]));
  early.send({type: 'expand', id: ID.A});
  early.answer('A', branchPage);
  assert.equal(visible(early.state).entities.get(ID.n).label, 'n seed value');
  const late = new Session().start({answer: false});
  late.answer('seed', read => seedPage(read));
  late.send({type: 'expand', id: ID.A});
  late.answer('A', branchPage);
  assert.equal(visible(late.state).entities.get(ID.n).label, 'n branch value');
  late.send({type: 'loadMore', target: SEED});
  late.answer('seed', read => page(read, {nodes: [entity(ID.n, 'n seed value')]}));
  assert.equal(visible(late.state).entities.get(ID.n).label, 'n seed value');
  late.send({type: 'collapse', target: late.key('A')});
  assert.equal(visible(late.state).entities.get(ID.n).label, 'n seed value');
  // E09 and E05: equal labels with different IDs stay two items.
  assert.equal(visible(early.state).entities.get(ID.A).label, visible(early.state).entities.get(ID.B).label);
  assert.equal(visible(early.state).entities.size, 3);
});

// R2 and R11 (E70, E71, E119) ---------------------------------------------------------------------------------------------------

test('E70 a withdrawn selection stays selected with no substitute', () => {
  const session = new Session().start().expand('A');
  session.send({type: 'select', kind: 'entity', id: ID.n});
  session.send({type: 'loadMore', target: session.key('A')});
  session.world.withdrawn = true;
  session.answer('A');
  assert.deepEqual(session.state.selection, {kind: 'entity', id: ID.n});
  assert.ok(!shown(session.state).includes(ID.n));
  assert.equal(announced(session.last, 'graph.announce.unavailable').length, 1);
});

test('E71 a language change keeps every fact and reads nothing', () => {
  const session = new Session().start().expand('A');
  session.send({type: 'select', kind: 'entity', id: ID.n});
  session.send({type: 'pin', id: ID.n});
  session.send({type: 'zoom', factor: 1.25, px: 10, py: 10});
  const before = session.state;
  const result = session.send({type: 'language'});
  assert.equal(result.state, before);
  assert.deepEqual(result.effects, []);
});

test('E119 select pushes; popstate applies with no push, also while withheld and for a collapsed item', () => {
  const session = new Session().start();
  session.send({type: 'select', kind: 'entity', id: ID.A});
  assert.deepEqual(session.last.filter(effect => effect.type === 'history'), [{type: 'history', search: SEARCH, select: `e:${ID.A}`, push: true}]);
  session.send({type: 'select', kind: 'entity', id: ID.B});
  session.send({type: 'popstate', search: SEARCH, selection: {kind: 'entity', id: ID.A}});
  assert.deepEqual(session.state.selection, {kind: 'entity', id: ID.A});
  assert.equal(session.last.filter(effect => effect.type === 'history').length, 0);
  session.send({type: 'withhold', reason: 'expired'});
  session.send({type: 'popstate', search: SEARCH, selection: {kind: 'entity', id: ID.B}});
  assert.deepEqual(session.state.selection, {kind: 'entity', id: ID.B});
  session.send({type: 'popstate', search: SEARCH, selection: null});
  assert.equal(session.state.selection, null);
});

// R3 geometry (E16, E17, E93, E94, E128) -----------------------------------------------------------------------------------------

test('E16 a pin keeps its coordinates across collapse, filters and revalidation', () => {
  const session = new Session().start().expand('A').expand('B');
  session.send({type: 'pin', id: ID.n});
  session.send({type: 'drag', id: ID.n, x: 500, y: -70, end: true});
  const pin = session.state.geometry[ID.n];
  session.send({type: 'collapse', target: session.key('A')});
  assert.deepEqual(session.state.geometry[ID.n], pin);
  session.send({type: 'filters', filters: {basis: ['observed']}});
  session.answer('B');
  assert.deepEqual(session.state.geometry[ID.n], pin);
  session.send({type: 'revalidate'});
  session.answer('seed');
  session.answer('B');
  session.send({type: 'relayout'});
  assert.deepEqual(session.state.geometry[ID.n], {id: ID.n, x: 500, y: -70, pinned: true});
});

test('E17 E93 withdrawal hides a pinned entity and keeps its geometry record with the four keys only', () => {
  const session = new Session().start().expand('A');
  session.send({type: 'pin', id: ID.n});
  session.send({type: 'loadMore', target: session.key('A')});
  session.world.withdrawn = true;
  session.answer('A');
  assert.ok(!shown(session.state).includes(ID.n));
  assert.deepEqual(Object.keys(session.state.geometry[ID.n]).sort(), ['id', 'pinned', 'x', 'y']);
  assert.equal(session.state.geometry[ID.n].pinned, true);
});

test('E94 the geometry record constructor refuses any other key or type', () => {
  assert.throws(() => geometryRecord({id: ID.n, x: 1, y: 2, pinned: false, label: 'X'}), /invalid_geometry_record/);
  assert.throws(() => geometryRecord({id: ID.n, x: Infinity, y: 2, pinned: false}), /invalid_geometry_record/);
  assert.throws(() => geometryRecord({id: 'n', x: 1, y: 2, pinned: false}), /invalid_geometry_record/);
  assert.deepEqual(geometryRecord({id: ID.n, x: 1, y: 2, pinned: false}), {id: ID.n, x: 1, y: 2, pinned: false});
});

test('E128 a drag of a pinned entity moves the pin; unpin and relayout return it to its layout position', () => {
  const session = new Session().start().expand('A');
  const layoutPosition = {x: session.state.geometry[ID.n].x, y: session.state.geometry[ID.n].y};
  session.send({type: 'pin', id: ID.n});
  session.send({type: 'drag', id: ID.n, x: 100, y: 50, end: true});
  assert.deepEqual(session.state.geometry[ID.n], {id: ID.n, x: 100, y: 50, pinned: true});
  session.send({type: 'unpin', id: ID.n});
  assert.deepEqual(session.state.geometry[ID.n], {id: ID.n, x: 100, y: 50, pinned: false});
  session.send({type: 'relayout'});
  assert.deepEqual(session.state.geometry[ID.n], {id: ID.n, ...layoutPosition, pinned: false});
});

test('E126 dragCancel puts the entity back at its start position and changes no fact', () => {
  const session = new Session().start();
  const start = session.state.geometry[ID.A];
  session.send({type: 'drag', id: ID.A, x: 300, y: 300});
  assert.equal(session.state.geometry[ID.A].x, 300);
  session.send({type: 'dragCancel'});
  assert.deepEqual(session.state.geometry[ID.A], start);
  assert.equal(session.state.drag, null);
  assert.deepEqual(session.state.dragged, {});
});

// R5-R8 (E15, E19, E36, E62, E66, E67, E68, E69, E104, E107, E114) -------------------------------------------------------------

test('E15 three branch pages apply in order with no item twice', () => {
  const ids = [1, 2, 3, 4, 5, 6].map(hex);
  const session = new Session().start().expand('A', {answer: false});
  const branch = (members, cursor) => read => page(read, {nodes: members.map(id => entity(id)), branch_id: 'x', cursor,
    memberships: {x: {entity_ids: members, relationship_ids: []}}});
  session.answer('A', branch(ids.slice(0, 2), 'c1'));
  const key = session.key('A');
  session.send({type: 'loadMore', target: key});
  assert.equal(session.read('A').query.cursor, 'c1');
  session.answer('A', branch(ids.slice(2, 4), 'c2'));
  session.send({type: 'loadMore', target: key});
  session.answer('A', branch(ids.slice(4), null));
  const members = session.state.targets[key].pages.flatMap(item => item.members.entities);
  assert.deepEqual(members, ids);
  assert.equal(new Set(members).size, 6);
  assert.equal(session.state.targets[key].cursor, null);
  assert.ok(!offered(session.state, 'loadMore', key));
});

test('E19 E108 an expired cursor gives restart; Reload reads page 1 only and replaces the membership', () => {
  const session = new Session().start().expand('A');
  const key = session.key('A');
  session.send({type: 'loadMore', target: key});
  session.answer('A');
  assert.equal(session.state.targets[key].pages.length, 2);
  session.send({type: 'loadMore', target: key});
  assert.equal(session.state.targets[key].pending, null, 'A has no cursor after page 2 in the world');
  const restart = new Session().start().expand('A');
  const branch = restart.key('A');
  restart.send({type: 'loadMore', target: branch});
  const generation = restart.state.targets[branch].generation;
  restart.answer('A', read => page(read, {status: 'restart_required', unavailable_ids: {entity_ids: [], relationship_ids: []}}));
  assert.ok(restart.state.targets[branch].restart && restart.state.targets[branch].generation === generation + 1);
  assert.ok(offered(restart.state, 'reload', branch) && !offered(restart.state, 'loadMore', branch));
  restart.send({type: 'reload', target: branch});
  const read = restart.read('A');
  assert.equal(read.query.cursor, undefined);
  assert.equal(read.query.generation, String(generation + 1));
  restart.answer('A');
  assert.equal(restart.state.targets[branch].pages.length, 1);
  assert.equal(restart.state.targets[branch].restart, null);
  assert.ok(offered(restart.state, 'loadMore', branch));
});

test('E36 a page whose generation echo is a string or missing is ignored as stale', () => {
  for (const generation of ['1', undefined]) {
    const session = new Session().start().expand('A', {answer: false});
    const before = session.state;
    session.answer('A', read => {
      const envelope = serve(session.world, read);
      return {...envelope, data: {...envelope.data, generation}};
    });
    assert.equal(session.state, before);
  }
});

test('E62 S18-GF11 a revalidation while a branch page is pending supersedes it without an abort; the old page is ignored', () => {
  const session = new Session().start().expand('A', {answer: false});
  const old = session.take('A');
  session.send({type: 'revalidate'});
  assert.ok(!session.last.some(effect => effect.type === 'abort' && effect.token === old.token));
  assert.equal(session.state.targets[session.key('A')].pending.mode, 'replay');
  session.answer('seed');
  session.answer('A');
  assert.equal(session.state.replay, null);
  const before = session.state;
  session.send({type: 'response', token: old.token, envelope: serve(session.world, old)});
  assert.equal(session.state, before);
});

test('E66 a late page 1 of A after a filter change is ignored', () => {
  const session = new Session().start().expand('A', {answer: false});
  const old = session.take('A');
  session.send({type: 'filters', filters: {basis: ['observed']}});
  // S18-GF11: the filter change supersedes the page read without an abort.
  assert.ok(!session.last.some(effect => effect.type === 'abort' && effect.token === old.token));
  const before = session.state;
  session.send({type: 'response', token: old.token, envelope: serve(session.world, old)});
  assert.equal(session.state, before);
  assert.ok(!shown(session.state).includes(ID.m));
});

test('E67 a page 2 that arrives after the collapse of its branch is ignored', () => {
  const session = new Session().start().expand('A');
  session.send({type: 'loadMore', target: session.key('A')});
  const old = session.read('A');
  session.send({type: 'collapse', target: session.key('A')});
  const before = session.state;
  session.send({type: 'response', token: old.token, envelope: serve(session.world, old)});
  assert.equal(session.state, before);
  assert.equal(session.key('A'), undefined);
});

test('E68 a lost page 2 keeps the members of page 1; Retry sends the same cursor', () => {
  const session = new Session().start().expand('A');
  const key = session.key('A');
  const members = session.state.targets[key].pages[0].members;
  session.send({type: 'loadMore', target: key});
  const cursor = session.read('A').query.cursor;
  session.lose('A');
  assert.deepEqual(session.state.targets[key].pages[0].members, members);
  session.send({type: 'retry', target: key});
  assert.equal(session.read('A').query.cursor, cursor);
  session.answer('A');
  assert.equal(session.state.targets[key].failed, null);
  assert.ok(shown(session.state).includes(ID.k));
  assert.equal(announced(session.last, 'graph.announce.retried').length, 1);
});

test('E69 E107 restart removes n at once; a late older page with n is ignored; a late superseded restart only removes', () => {
  const session = new Session().start().expand('A');
  session.send({type: 'loadMore', target: session.key('A')});
  session.world.withdrawn = true;
  session.answer('A');
  assert.ok(!shown(session.state).includes(ID.n));
  session.world.withdrawn = false;
  const late = {...serve(session.world, {search: SEARCH, query: {root: ID.A, generation: '0'}})};
  const before = session.state;
  session.send({type: 'response', token: 999, envelope: late});
  assert.equal(session.state, before);
  // E107: Load more of A pending; filters; the late restart of the old read with n (n also in the seed).
  const other = new Session().start({answer: false});
  other.answer('seed', read => page(read, {nodes: [entity(ID.A), entity(ID.B), entity(ID.n)], cursor: null}));
  other.expand('A');
  other.send({type: 'loadMore', target: other.key('A')});
  const old = other.read('A');
  other.send({type: 'filters', filters: {basis: ['observed']}});
  other.send({type: 'response', token: old.token, envelope: page(old, {status: 'restart_required', nodes: [entity(ID.q)],
    unavailable_ids: {entity_ids: [ID.n], relationship_ids: []}})});
  assert.ok(!shown(other.state).includes(ID.n) && !shown(other.state).includes(ID.q));
  assert.ok(other.state.targets.seed.pages.length > 0 && other.state.targets.seed.pages.every(item => !item.members.entities.includes(ID.n)));
});

test('E104 generations are per target', () => {
  const session = new Session().start({answer: false});
  session.send({type: 'filters', filters: {}});
  session.answer('seed');
  assert.ok(session.state.targets.seed.pages.length === 1);
  session.expand('A').expand('B', {answer: false});
  session.answer('B', read => page(read, {status: 'restart_required'}));
  const a = session.key('A'), b = session.key('B');
  assert.equal(session.state.targets[b].generation, 1);
  assert.equal(session.state.targets[a].generation, 0);
  session.send({type: 'loadMore', target: a});
  assert.equal(session.read('A').query.generation, '0');
  session.answer('A');
  assert.equal(session.state.targets[a].pages.length, 2);
  session.send({type: 'loadMore', target: SEED});
  assert.deepEqual([session.read('seed').query.cursor, session.read('seed').query.generation], ['seed:1:before', String(session.state.targets.seed.generation)]);
  session.answer('seed');
  session.send({type: 'revalidate'});
  session.answer('seed');
  session.answer('B');
  session.answer('A');
  session.lose('A');
  assert.equal(session.state.targets[a].failed.cursor, 'A:1:before');
  assert.ok(!offered(session.state, 'retry', a), 'no retry while the seed page 2 of the replay is pending');
  session.answer('seed');
  session.send({type: 'retry', target: a});
  assert.deepEqual([session.read('A').query.cursor, session.read('A').query.generation], ['A:1:before', String(session.state.targets[a].generation)]);
  session.answer('A');
  assert.equal(session.state.targets[a].failed, null);
});

test('E114 a superseded GR1 and a GC1 answer after Back open nothing', () => {
  const other = '22222222-2222-4333-8444-555555555555';
  const session = new Session();
  session.send({type: 'open', search: SEARCH});
  const first = session.read('header');
  session.send({type: 'open', search: other});
  assert.ok(session.last.some(effect => effect.type === 'abort' && effect.token === first.token));
  const before = session.state;
  session.send({type: 'header', token: first.token, envelope: {kind: 'read', data: {search_id: SEARCH, status: 'ok', include_synthetic: false, scope: {}}}});
  assert.equal(session.state, before);
  session.send({type: 'newSearch', payload: {text: 'a'}});
  const command = session.read('command');
  session.send({type: 'newSearch', payload: {text: 'a'}});
  assert.equal(session.inflight.filter(read => read.kind === 'command').length, 1, 'a double click sends one request');
  session.send({type: 'popstate', search: other, selection: null});
  const after = session.state;
  session.send({type: 'searchResult', token: command.token, envelope: {kind: 'command', data: {status: 'saved', search_id: SEARCH}}});
  assert.equal(session.state, after);
  assert.equal(session.state.search.id, other);
});

// R8, R9 and R10 (E35, E37, E63, E74, E75, E109, E110, E116, E132, E135) --------------------------------------------------------

test('E35 a branch page with unreadable memberships applies no item and fails its target', () => {
  for (const memberships of [{}, {'branch-A': 'ids'}, {'branch-A': {entity_ids: 'x', relationship_ids: []}}]) {
    const session = new Session().start().expand('A', {answer: false});
    session.answer('A', read => ({...serve(session.world, read), data: {...serve(session.world, read).data, memberships}}));
    const key = session.key('A');
    assert.equal(session.state.targets[key].failed.code, 'branch_unreadable');
    assert.deepEqual(session.state.targets[key].pages, []);
    assert.ok(!shown(session.state).includes(ID.n));
  }
});

test('E37 stored_state_unreadable keeps the members and offers retry', () => {
  const session = new Session().start().expand('A');
  const key = session.key('A');
  session.send({type: 'loadMore', target: key});
  session.answer('A', read => ({kind: 'read', content_state: 'source_free', data: {search_id: SEARCH, workspace_id: 'local',
    status: 'stored_state_unreadable', checked_at: '2026-10-01T00:00:00+00:00'}}));
  assert.equal(session.state.targets[key].failed.code, 'stored_state_unreadable');
  assert.ok(offered(session.state, 'retry', key) && shown(session.state).includes(ID.n));
});

test('E63 E74 E116 withhold clears every value and keeps IDs, memberships and geometry; old pages and filters do nothing', () => {
  const session = new Session().start().expand('A');
  session.send({type: 'loadMore', target: session.key('A')});
  const pending = session.read('A');
  const geometry = session.state.geometry;
  const members = session.state.targets[session.key('A')].pages[0].members;
  session.send({type: 'withhold', reason: 'withheld'});
  assert.equal(visible(session.state).entities.size, 0);
  assert.equal(visible(session.state).relationships.size, 0);
  assert.deepEqual(session.state.geometry, geometry);
  assert.deepEqual(session.state.targets[session.key('A')].pages[0].members, members);
  assert.ok(session.state.targets[session.key('A')].pages.length > 0 && session.state.targets[session.key('A')].pages.every(item => !Object.keys(item.entities).length));
  // S18-GF11: the withhold ends the pending page read without an abort; its late answer changes nothing.
  assert.ok(!session.last.some(effect => effect.type === 'abort' && effect.token === pending.token));
  assert.equal(session.state.targets[session.key('A')].pending, null);
  const before = session.state;
  session.send({type: 'response', token: pending.token, envelope: serve(session.world, pending)});
  assert.equal(session.state, before);
  session.send({type: 'filters', filters: {basis: ['observed']}});
  assert.equal(session.state, before);
});

test('E75 E109 a replay with a failing page keeps the old membership, fails the envelope and keeps F9', () => {
  const session = new Session().start().expand('A');
  const key = session.key('A');
  session.send({type: 'loadMore', target: key});
  session.answer('A');
  const old = session.state.targets[key].pages;
  session.send({type: 'withhold', reason: 'expired'});
  session.send({type: 'revalidate'});
  session.answer('seed');
  session.answer('A');
  session.answer('A', errorEnvelope('unavailable', 'same-read'));
  assert.equal(session.state.replay, null);
  assert.equal(session.state.replayResult.ok, false);
  assert.equal(session.state.replayResult.envelope.kind, 'error');
  assert.equal(session.state.withheld, 'expired');
  assert.deepEqual(session.state.targets[key].pages.map(item => item.members), old.map(item => item.members));
  assert.ok(session.state.targets[key].failed);
  for (const status of ['stored_state_unreadable', 'withheld']) {
    const other = new Session().start();
    other.send({type: 'withhold', reason: 'expired'});
    other.send({type: 'revalidate'});
    other.answer('seed', read => status === 'withheld' ? {kind: 'read', content_state: 'withheld', data: {search_id: SEARCH, status: 'ok'}}
      : {kind: 'read', content_state: 'source_free', data: {search_id: SEARCH, status}});
    assert.equal(other.state.replayResult.ok, false, status);
    assert.equal(other.state.withheld, 'expired');
  }
});

test('E109 the replay envelope has the earliest times and one frontier entry for each applied page', () => {
  const session = new Session().start().expand('A').expand('B').expand('m');
  session.send({type: 'revalidate'});
  const times = {seed: ['2026-10-01T00:00:03+00:00', '2026-10-01T00:09:00+00:00'], A: ['2026-10-01T00:00:01+00:00', '2026-10-01T00:08:00+00:00'],
    B: ['2026-10-01T00:00:02+00:00', '2026-10-01T00:07:00+00:00'], m: ['2026-10-01T00:00:04+00:00', '2026-10-01T00:06:00+00:00']};
  for (const name of ['seed', 'A', 'B', 'm']) {
    session.answer(name, read => ({...serve(session.world, read), checked_at: times[name][0], display_valid_until: times[name][1], frontier: {knowledge: name}}));
  }
  const envelope = session.state.replayResult.envelope;
  assert.equal(session.state.replayResult.ok, true);
  assert.equal(envelope.content_state, 'governed');
  assert.equal(envelope.checked_at, '2026-10-01T00:00:01+00:00');
  assert.equal(envelope.display_valid_until, '2026-10-01T00:06:00+00:00');
  assert.equal(Object.keys(envelope.frontier).length, 4);
  assert.deepEqual(Object.values(envelope.frontier).map(item => item.knowledge).sort(), ['A', 'B', 'm', 'seed']);
});

test('E110 a policy page inside a replay ends only its target; F9 ends when every target has ended', () => {
  const session = new Session().start().expand('A').expand('B');
  session.send({type: 'withhold', reason: 'expired'});
  session.send({type: 'revalidate'});
  session.answer('seed');
  session.answer('B', read => page(read, {status: 'restart_required', unavailable_ids: {entity_ids: [], relationship_ids: []}}));
  assert.equal(session.state.withheld, 'expired');
  session.answer('A');
  assert.equal(session.state.withheld, null);
  assert.ok(session.state.targets[session.key('B')].restart && offered(session.state, 'reload', session.key('B')));
});

test('E132 failure and withheld are announced; an unchanged replay is silent; a replay that adds 2 and removes 1 is announced once', () => {
  const session = new Session().start();
  session.send({type: 'loadMore', target: SEED});
  session.lose('seed');
  assert.equal(announced(session.last, 'graph.announce.failed').length, 1);
  for (let round = 0; round < 3; round++) {
    const from = session.effects.length;
    session.send({type: 'revalidate'});
    session.answer('seed');
    assert.equal(announced(session.effects.slice(from), 'graph.announce.replay').length, 0);
  }
  session.send({type: 'revalidate'});
  session.answer('seed', read => page(read, {nodes: [entity(ID.A), entity(ID.S), entity(ID.k)], cursor: null}));
  assert.deepEqual(announced(session.last, 'graph.announce.replay').map(({added, removed}) => [added, removed]), [[2, 1]]);
  session.send({type: 'withhold', reason: 'withheld'});
  assert.equal(announced(session.last, 'graph.announce.withheld').length, 1);
});

test('E135 one trigger reads at most 200 pages; a trigger during the replay reads nothing', () => {
  const session = new Session().start({answer: false});
  const many = Array.from({length: 30}, (_, index) => hex(index + 1));
  const chain = (root, index) => read => page(read, {nodes: [entity(hex(10_000 + index + (root ? 100 * many.indexOf(root) : 0)))],
    branch_id: 'x', cursor: index < 7 ? `c${index + 1}` : null,
    memberships: root ? {x: {entity_ids: [hex(10_000 + index + 100 * many.indexOf(root))], relationship_ids: []}} : {}});
  session.answer('seed', read => page(read, {nodes: many.map(id => entity(id)), cursor: 'c1'}));
  for (let index = 1; index < 8; index++) { session.send({type: 'loadMore', target: SEED}); session.answer('seed', chain(null, index)); }
  for (const root of many.slice(0, 24)) {
    session.send({type: 'expand', id: root});
    const key = session.state.order.at(-1);
    session.answer(key, chain(root, 0));
    for (let index = 1; index < 8; index++) { session.send({type: 'loadMore', target: key}); session.answer(key, chain(root, index)); }
  }
  assert.equal(session.state.order.length, 24);
  assert.ok(!offered(session.state, 'expand', many[24]), 'E20 a 25th expand is not offered');
  assert.ok(Object.values(session.state.targets).length > 0 && Object.values(session.state.targets).every(item => item.pages.length === 8));
  const start = session.effects.length;
  session.send({type: 'revalidate'});
  let reads = session.last.filter(effect => effect.type === 'read').length;
  assert.equal(reads, 25);
  assert.equal(session.send({type: 'revalidate'}).effects.filter(effect => effect.type === 'read').length, 0);
  while (session.inflight.length) {
    const read = session.inflight[0];
    const root = read.query.root ?? null;
    const index = read.query.cursor ? Number(read.query.cursor.slice(1)) : 0;
    session.answer(read.target, index === 0 && !root ? r => page(r, {nodes: many.map(id => entity(id)), cursor: 'c1'}) : chain(root, index));
    reads += session.last.filter(effect => effect.type === 'read').length;
    if (session.inflight.length) assert.equal(session.send({type: 'revalidate'}).effects.length, 0);
  }
  assert.equal(reads, 200);
  assert.equal(session.effects.slice(start).filter(effect => effect.type === 'read').length, 200);
  assert.equal(session.state.replayResult.ok, true);
});

// R12 client bounds (E21, E115) -----------------------------------------------------------------------------------------------

function heldSession(entities, relationships) {
  const session = new Session().start({answer: false});
  session.answer('seed', read => page(read, {nodes: [entity(ID.A)]}));
  session.expand('A', {answer: false});
  const ids = Array.from({length: entities}, (_, index) => hex(index + 1));
  const links = Array.from({length: relationships}, (_, index) => link(hex(50_000 + index), ids[index % ids.length], ids[(index + 1) % ids.length]));
  session.answer('A', read => page(read, {nodes: ids.map(id => entity(id)), relationships: links, branch_id: 'x', cursor: 'c1',
    memberships: {x: {entity_ids: ids, relationship_ids: links.map(item => item.relationship_id)}}}));
  return {session, ids};
}

test('E21 a page that brings held entities from 1,990 to 2,040 applies 10 and sets bound_reached', () => {
  const {session} = heldSession(1989, 0);
  const key = session.key('A');
  assert.equal(visible(session.state).held.entities.size, 1990);
  const extra = Array.from({length: 50}, (_, index) => hex(90_000 + index));
  session.send({type: 'loadMore', target: key});
  session.answer('A', read => page(read, {nodes: extra.map(id => entity(id)), branch_id: 'x', memberships: {x: {entity_ids: extra, relationship_ids: []}}}));
  assert.equal(visible(session.state).held.entities.size, BOUNDS.entities);
  assert.deepEqual(session.state.targets[key].pages[1].members.entities, extra.slice(0, 10));
  assert.equal(session.state.targets[key].bound, true);
  assert.equal(announced(session.last, 'graph.notice.clientBound').length, 1);
  assert.ok(!offered(session.state, 'loadMore', key));
});

test('E115 relationships are held only with both endpoints held, up to 2,000', () => {
  const {session, ids} = heldSession(1989, 1950);
  const key = session.key('A');
  const extra = Array.from({length: 30}, (_, index) => hex(90_000 + index));
  const kept = extra.slice(0, 10), cut = extra.slice(10);
  const links = [...Array.from({length: 40}, (_, index) => link(hex(70_000 + index), kept[index % 10], ids[index])),
    ...Array.from({length: 60}, (_, index) => link(hex(80_000 + index), cut[index % 20], ids[index]))];
  session.send({type: 'loadMore', target: key});
  session.answer('A', read => page(read, {nodes: extra.map(id => entity(id)), relationships: links, branch_id: 'x',
    memberships: {x: {entity_ids: extra, relationship_ids: links.map(item => item.relationship_id)}}}));
  const admitted = session.state.targets[key].pages[1].members;
  assert.deepEqual(admitted.entities, kept);
  assert.equal(admitted.relationships.length, 40);
  assert.ok(admitted.relationships.length > 0 && admitted.relationships.every(id => Number.parseInt(id, 16) < 80_000));
  assert.equal(session.state.targets[key].bound, true);
  const view = visible(session.state);
  assert.ok(view.relationships.size > 0 && [...view.relationships.values()].every(item => view.entities.has(item.source) && view.entities.has(item.target)));
  assert.ok(view.held.relationships.size <= BOUNDS.relationships);
});

// List page clamp (E131) ----------------------------------------------------------------------------------------------------

test('E131 the list page index clamps to the last page after a withdrawal', () => {
  const session = new Session().start({answer: false});
  const ids = Array.from({length: 80}, (_, index) => hex(index + 1));
  session.answer('seed', read => page(read, {nodes: [entity(ID.A)], cursor: null}));
  session.expand('A', {answer: false});
  const links = Array.from({length: 40}, (_, index) => link(hex(60_000 + index), ids[index], ids[index + 1]));
  session.answer('A', read => page(read, {nodes: ids.slice(0, 79).map(id => entity(id)), relationships: links, branch_id: 'x', cursor: 'c1',
    memberships: {x: {entity_ids: ids.slice(0, 79), relationship_ids: links.map(item => item.relationship_id)}}}));
  assert.equal(visible(session.state).entities.size + visible(session.state).relationships.size, 120);
  session.send({type: 'listPage', page: 2});
  assert.equal(session.state.listPage, 2);
  session.send({type: 'loadMore', target: session.key('A')});
  session.answer('A', read => page(read, {status: 'restart_required', unavailable_ids: {entity_ids: ids.slice(50, 79), relationship_ids: [links[0].relationship_id]}}));
  assert.equal(visible(session.state).entities.size + visible(session.state).relationships.size < 101, true);
  assert.equal(session.state.listPage, 1);
});

// Owner relationship IDs (pages.py `_RELATIONSHIP`): assertion and interpretation UUIDs, or 64-hex digests ----------------------

test('E8 a relationship with a UUID ID (an author assertion) is held, shown and kept by popstate', () => {
  const assertion = '0f8fad5b-d9cb-469f-a165-70867728950e';
  const session = new Session().start().expand('A', {answer: false});
  session.answer('A', read => page(read, {nodes: [entity(ID.n)], relationships: [link(assertion, ID.n, ID.A)], branch_id: 'x',
    memberships: {x: {entity_ids: [ID.n], relationship_ids: [assertion]}}}));
  assert.ok(visible(session.state).relationships.has(assertion));
  session.send({type: 'select', kind: 'relationship', id: assertion});
  assert.deepEqual(session.last.filter(effect => effect.type === 'history').map(effect => effect.select), [`r:${assertion}`]);
  session.send({type: 'clearSelection'});
  session.send({type: 'popstate', search: SEARCH, selection: {kind: 'relationship', id: assertion}});
  assert.deepEqual(session.state.selection, {kind: 'relationship', id: assertion});
  // Near miss: an upper-case UUID is not an owner ID.
  session.send({type: 'popstate', search: SEARCH, selection: {kind: 'relationship', id: assertion.toUpperCase()}});
  assert.equal(session.state.selection, null);
});

// S18 gatefix (S18-GF1, GF2, GF4, GF7, GF11, GF12, GF13) ------------------------------------------------------------------------

test('S18-GF1 E61 a replay where the branch of m gives root_unavailable removes every item that only that branch held', () => {
  const run = withdrawn => {
    const session = new Session().start().expand('A').expand('m');
    assert.ok(shown(session.state).includes(ID.q) && visible(session.state).relationships.has(REL.mq));
    session.world.withdrawn = withdrawn;
    session.send({type: 'revalidate'});
    while (session.inflight.length) session.answer(session.inflight[0].target);
    assert.equal(session.state.replayResult.ok, true);
    return session;
  };
  const after = run(true);
  assert.equal(after.state.targets[after.key('m')].status, 'root_unavailable');
  for (const id of [ID.m, ID.q, ID.n]) assert.ok(!shown(after.state).includes(id), NAME_OF[id]);
  assert.ok(!visible(after.state).relationships.has(REL.mq));
  assert.deepEqual(after.state.targets[after.key('m')].pages, []);
  assert.ok(shown(after.state).includes(ID.A));
  // Control: with no withdrawal the replay keeps q and mq.
  const control = run(false);
  assert.ok(shown(control.state).includes(ID.q) && visible(control.state).relationships.has(REL.mq));
});

test('S18-GF1 a restart page 2 inside a replay keeps only the replayed page 1 of its target; k leaves', () => {
  const session = new Session().start().expand('A');
  const key = session.key('A');
  session.send({type: 'loadMore', target: key});
  session.answer('A');
  assert.ok(shown(session.state).includes(ID.k));
  session.send({type: 'revalidate'});
  session.answer('seed');
  session.answer('A');
  session.answer('A', read => page(read, {status: 'restart_required', root_id: ID.A, branch_id: 'branch-A'}));
  assert.equal(session.state.replayResult.ok, true);
  assert.ok(!shown(session.state).includes(ID.k));
  assert.ok(shown(session.state).includes(ID.n) && shown(session.state).includes(ID.m));
  assert.equal(session.state.targets[key].pages.length, 1);
  assert.ok(session.state.targets[key].restart);
});

const NAME_OF = Object.fromEntries(Object.entries(ID).map(([name, id]) => [id, name]));

test('S18-GF2 E20 24 open branches and 8 pages with a cursor are client bounds that stop an offer and have a notice', () => {
  const session = new Session().start({answer: false});
  const many = Array.from({length: 26}, (_, index) => hex(index + 1));
  session.answer('seed', read => page(read, {nodes: many.map(id => entity(id)), cursor: 'c1'}));
  const empty = read => page(read, {branch_id: 'x', memberships: {x: {entity_ids: [], relationship_ids: []}}});
  for (const root of many.slice(0, 23)) { session.send({type: 'expand', id: root}); session.answer(session.state.order.at(-1), empty); }
  assert.deepEqual(clientBoundNotices(session.state), {branches: false, targets: []}, 'control: 23 branches and 1 seed page');
  assert.ok(offered(session.state, 'expand', many[23]));
  session.send({type: 'expand', id: many[23]});
  session.answer(session.state.order.at(-1), empty);
  assert.equal(session.state.order.length, BOUNDS.branches);
  assert.ok(!offered(session.state, 'expand', many[24]));
  assert.deepEqual(clientBoundNotices(session.state), {branches: true, targets: []});
  for (let index = 1; index < 7; index++) {
    session.send({type: 'loadMore', target: SEED});
    session.answer('seed', read => page(read, {nodes: [entity(hex(500 + index))], cursor: `c${index + 1}`}));
  }
  assert.equal(session.state.targets.seed.pages.length, 7);
  assert.deepEqual(clientBoundNotices(session.state).targets, [], 'control: 7 pages');
  session.send({type: 'loadMore', target: SEED});
  session.answer('seed', read => page(read, {nodes: [entity(hex(600))], cursor: 'c9'}));
  assert.equal(session.state.targets.seed.pages.length, BOUNDS.pages);
  assert.ok(session.state.targets.seed.cursor && !offered(session.state, 'loadMore', SEED));
  assert.deepEqual(clientBoundNotices(session.state), {branches: true, targets: [SEED]});
});

test('S18-GF2 a cut of a held set (bound_reached) is a client bound notice of its target', () => {
  const {session} = heldSession(1989, 0);
  const key = session.key('A');
  assert.deepEqual(clientBoundNotices(session.state).targets, [], 'control: below the entity bound');
  const extra = Array.from({length: 50}, (_, index) => hex(90_000 + index));
  session.send({type: 'loadMore', target: key});
  session.answer('A', read => page(read, {nodes: extra.map(id => entity(id)), branch_id: 'x', memberships: {x: {entity_ids: extra, relationship_ids: []}}}));
  assert.deepEqual(clientBoundNotices(session.state).targets, [key]);
});

test('S18-GF4 a failed first seed read keeps the error state F4 under withhold; retry runs the replay; F9 starts only after values were shown', () => {
  const session = new Session().start({answer: false});
  session.lose('seed');
  assert.equal(session.state.replayResult.ok, false);
  assert.deepEqual(session.state.targets.seed.failed, {retry: 'retry', code: null, cursor: null});
  session.send({type: 'withhold', reason: 'unavailable'});
  assert.equal(session.state.withheld, null);
  assert.equal(session.state.shown, false);
  assert.ok(offered(session.state, 'retry', SEED) && offered(session.state, 'newSearch'));
  const seedGeneration = session.state.targets.seed.generation;
  session.send({type: 'retry', target: SEED});
  assert.notEqual(session.state.replay, null);
  assert.equal(session.read('seed').query.generation, String(seedGeneration + 1));
  session.answer('seed');
  assert.equal(session.state.replayResult.ok, true);
  assert.equal(session.state.targets.seed.failed, null);
  assert.equal(session.state.shown, true);
  assert.deepEqual(shown(session.state).sort(), [ID.A, ID.B].sort());
  // After F11 the loss of the lease is F9.
  session.send({type: 'withhold', reason: 'expired'});
  assert.equal(session.state.withheld, 'expired');
  assert.deepEqual(shown(session.state), []);
});

test('S18-GF4 E111 E37 the first seed read: 404 offers reload, stored_state_unreadable offers retry; a withhold before F11 keeps F4', () => {
  for (const [envelope, control, code] of [[errorEnvelope('not_found', 'new-human-request'), 'reload', 'not_found'],
    [errorEnvelope('invalid_request', 'new-human-request'), 'reload', 'invalid_request'], [errorEnvelope('unavailable', 'same-read'), 'retry', 'unavailable']]) {
    const session = new Session().start({answer: false});
    session.answer('seed', envelope);
    session.send({type: 'withhold', reason: 'unavailable'});
    assert.equal(session.state.withheld, null, code);
    assert.deepEqual([session.state.targets.seed.failed.retry, session.state.targets.seed.failed.code], [control, code]);
    assert.ok(offered(session.state, control, SEED), code);
  }
  const unreadable = new Session().start({answer: false});
  unreadable.answer('seed', read => page(read, {status: 'stored_state_unreadable'}));
  unreadable.send({type: 'withhold', reason: 'unavailable'});
  assert.equal(unreadable.state.withheld, null);
  assert.equal(unreadable.state.targets.seed.failed.code, 'stored_state_unreadable');
  // A withhold while the first replay is still pending: the seed becomes F4, not F9.
  const pending = new Session().start({answer: false});
  pending.send({type: 'withhold', reason: 'expired'});
  assert.equal(pending.state.withheld, null);
  assert.equal(pending.state.targets.seed.failed.retry, 'retry');
  assert.ok(offered(pending.state, 'retry', SEED));
});

test('S18-GF7 each control event without its target changes nothing and throws nothing, in each state class', () => {
  const states = [initialState(), new Session().start({answer: false}).state, new Session().start().expand('A').state];
  const withheld = new Session().start().expand('A');
  withheld.send({type: 'withhold', reason: 'withheld'});
  states.push(withheld.state);
  for (const state of states) {
    for (const control of CONTROLS) {
      for (const event of [{type: control}, {type: control, target: null, id: null}, {type: control, target: undefined, id: undefined}]) {
        if (!['expand', 'collapse', 'loadMore', 'retry', 'reload', 'select', 'pin', 'unpin', 'drag'].includes(control)) continue;
        const result = reduce(state, event);
        assert.equal(result.state, state, JSON.stringify(event));
        assert.deepEqual(result.effects, []);
      }
    }
  }
  // A response or a header event with no envelope throws nothing.
  const session = new Session().start({answer: false});
  const read = session.read('seed');
  assert.doesNotThrow(() => reduce(session.state, {type: 'response', token: read.token}));
  assert.doesNotThrow(() => reduce(session.state, {type: 'response', token: read.token, envelope: 7}));
});

test('S18-GF11 a superseded page read is not aborted: filters and collapse supersede it, its late page only removes', () => {
  const session = new Session().start().expand('A');
  const key = session.key('A');
  session.send({type: 'loadMore', target: key});
  const old = session.read('A');
  session.send({type: 'filters', filters: {basis: ['observed']}});
  assert.ok(!session.last.some(effect => effect.type === 'abort'), 'filters aborts no page read');
  session.answer('A');
  const before = session.state;
  session.send({type: 'response', token: old.token, envelope: serve(session.world, old)});
  assert.equal(session.state, before, 'a late ok page of the superseded read changes nothing');
  session.send({type: 'response', token: old.token, envelope: page(old, {status: 'restart_required', nodes: [entity(ID.q)],
    unavailable_ids: {entity_ids: [ID.n], relationship_ids: []}})});
  assert.ok(!shown(session.state).includes(ID.n) && !shown(session.state).includes(ID.q));
  // Collapse supersedes a pending page read without an abort; a replay read and a GR1 read keep their abort.
  const other = new Session().start().expand('B', {answer: false});
  const branch = other.read('B');
  other.send({type: 'collapse', target: other.key('B')});
  assert.ok(!other.last.some(effect => effect.type === 'abort' && effect.token === branch.token));
  const replay = new Session().start().expand('A');
  replay.send({type: 'revalidate'});
  const seedReplay = replay.read('seed');
  replay.send({type: 'withhold', reason: 'expired'});
  assert.ok(replay.last.some(effect => effect.type === 'abort' && effect.token === seedReplay.token));
});

test('S18-GF12 a second GC1 cannot start while the first has no answer; after a lost answer it can', () => {
  const session = new Session();
  session.send({type: 'newSearch', payload: {text: 'a'}});
  const first = session.read('command');
  const before = session.state;
  const second = session.send({type: 'newSearch', payload: {text: 'b'}});
  assert.equal(second.state, before);
  assert.deepEqual(second.effects, []);
  assert.ok(!offered(session.state, 'newSearch') || session.state.command !== null);
  session.send({type: 'lost', token: first.token});
  assert.equal(session.state.command, null);
  session.send({type: 'newSearch', payload: {text: 'b'}});
  assert.equal(session.inflight.filter(read => read.kind === 'command').length, 2);
});

test('S18-GF13 Back to a URL with no search closes the search, aborts the pending GR1 read and shows the empty form', () => {
  const session = new Session();
  session.send({type: 'open', search: SEARCH});
  const header = session.read('header');
  session.send({type: 'popstate', search: null, selection: null});
  assert.ok(session.last.some(effect => effect.type === 'abort' && effect.token === header.token));
  assert.equal(session.state.search, null);
  assert.deepEqual(offers(session.state).map(item => item.control), ['newSearch']);
  // With a shown search and a pending branch read: every read of the search is aborted, nothing stays visible.
  const open = new Session().start().expand('A', {answer: false});
  const branch = open.read('A');
  open.send({type: 'select', kind: 'entity', id: ID.A});
  open.send({type: 'popstate', search: null, selection: null});
  assert.ok(open.last.some(effect => effect.type === 'abort' && effect.token === branch.token));
  assert.equal(open.state.search, null);
  assert.equal(open.state.selection, null);
  assert.deepEqual(shown(open.state), []);
  // Control: Back to the same search keeps it open.
  const same = new Session().start();
  same.send({type: 'popstate', search: SEARCH, selection: null});
  assert.equal(same.state.search.id, SEARCH);
});

test('S18 gatefix: one mutation of each gate fix makes the checker fail with the rule that holds it', {timeout: 600_000}, async () => {
  const source = readFileSync(new URL('graph-state.mjs', CLIENT), 'utf8');
  assert.ok(GATE_MUTATIONS.length === 5);
  for (const [gate, rule, depth, old, replacement] of GATE_MUTATIONS) {
    assert.equal(source.split(old).length, 2, `${gate}: the mutated text is in the module once`);
    const dir = mkdtempSync(join(tmpdir(), 'graph-gate-mutation-'));
    for (const name of ['graph-layout.mjs', 'registry.mjs']) copyFileSync(new URL(name, CLIENT), join(dir, name));
    writeFileSync(join(dir, 'graph-state.mjs'), source.replace(old, replacement));
    const result = await check({module: pathToFileURL(join(dir, 'graph-state.mjs')).href, firstOnly: true, depth});
    assert.ok(Object.keys(result.violations).some(text => text.startsWith(`${rule} `)), `${gate}: ${JSON.stringify(result.violations)}`);
  }
});

// S18-GF15: each F4 kind of a target (withheld, failed, unreadable, expired cursor), for the seed and for a branch. A replay that
// ends with no failed page ends the F4 of each target that it read, so the target offers no Retry or Reload for the old failure; a
// failed replay keeps each F4.
const F4_KINDS = [
  ['withheld', () => ({kind: 'read', content_state: 'withheld', data: {search_id: SEARCH, status: 'ok'}}), 'retry'],
  ['failed', () => errorEnvelope('unavailable', 'same-read'), 'retry'],
  ['lost', null, 'retry'],
  ['stored_state_unreadable', () => ({kind: 'read', content_state: 'source_free', data: {search_id: SEARCH, status: 'stored_state_unreadable'}}), 'retry'],
  ['page_unreadable', read => page(read, {status: 'not_a_status'}), 'retry'],
  ['expired cursor', () => errorEnvelope('invalid_request', 'new-human-request'), 'reload'],
];

/** A session where the target of `rootName` (null: the seed) has the F4 of `kind`, set by a failed read after F11. */
function failedTarget(rootName, [name, envelope, control]) {
  const session = new Session().start();
  if (rootName) session.expand(rootName);
  const key = rootName ? session.key(rootName) : SEED;
  if (name === 'expired cursor' && rootName) {
    session.send({type: 'loadMore', target: key});
  } else {
    // A failed replay sets the F4 of the target (the state that the gate decision names).
    session.send({type: 'revalidate'});
    for (const other of [SEED, ...session.state.order].filter(item => item !== key)) session.answer(other === SEED ? 'seed' : other);
  }
  const target = key === SEED ? 'seed' : key;
  if (envelope === null) session.lose(target);
  else session.answer(target, envelope);
  assert.equal(session.state.targets[key].failed?.retry, control, `${name}: F4 is set with its control`);
  assert.ok(offered(session.state, session.state.targets[key].failed.retry, key), `${name}: F4 offers its control`);
  return {session, key};
}

test('S18-GF15 a replay with no failed page ends the F4 of each target that it read, for each F4 kind, the seed and a branch', () => {
  for (const kind of F4_KINDS) {
    for (const rootName of [null, 'A']) {
      const label = `${kind[0]} ${rootName ?? 'seed'}`;
      const {session, key} = failedTarget(rootName, kind);
      session.send({type: 'revalidate'});
      for (const target of [SEED, ...session.state.order]) session.answer(target === SEED ? 'seed' : target);
      assert.equal(session.state.replayResult.ok, true, label);
      assert.equal(session.state.targets[key].failed, null, label);
      assert.ok(!offered(session.state, 'retry', key) && !offered(session.state, 'reload', key), label);
      const members = session.state.targets[key].pages.flatMap(item => item.members.entities);
      assert.ok(members.length > 0 && members.every(id => visible(session.state).entities.has(id)), `${label}: the items show again`);
    }
  }
});

test('S18-GF15 a failed replay keeps the F4 of each target, also of a target whose pages it applied', () => {
  for (const kind of F4_KINDS) {
    const {session, key} = failedTarget('A', kind);
    const failed = session.state.targets[key].failed;
    session.send({type: 'revalidate'});
    session.answer(key);
    session.answer('seed', errorEnvelope('unavailable', 'same-read'));
    assert.equal(session.state.replayResult.ok, false, kind[0]);
    assert.deepEqual(session.state.targets[key].failed, failed, kind[0]);
    // The next good replay ends it.
    session.send({type: 'revalidate'});
    for (const target of [SEED, ...session.state.order]) session.answer(target === SEED ? 'seed' : target);
    assert.equal(session.state.targets[key].failed, null, kind[0]);
  }
});

test('S18-GF15 a withhold before F11 sets F4 of the seed; the replay that ends with no failed page ends it', () => {
  const session = new Session().start({answer: false});
  session.send({type: 'withhold', reason: 'withheld'});
  assert.deepEqual(session.state.targets.seed.failed, {retry: 'retry', code: 'withheld', cursor: null});
  session.send({type: 'retry', target: SEED});
  session.answer('seed');
  assert.equal(session.state.targets.seed.failed, null);
  assert.ok(!offered(session.state, 'retry', SEED));
});

test('S18 gatefix2: the mutation of S18-GF15 makes the checker fail with R10', {timeout: 600_000}, async () => {
  const source = readFileSync(new URL('graph-state.mjs', CLIENT), 'utf8');
  assert.equal(GATE2_MUTATIONS.length, 1);
  for (const [gate, rule, depth, old, replacement] of GATE2_MUTATIONS) {
    assert.equal(source.split(old).length, 2, `${gate}: the mutated text is in the module once`);
    const dir = mkdtempSync(join(tmpdir(), 'graph-gate2-mutation-'));
    for (const name of ['graph-layout.mjs', 'registry.mjs']) copyFileSync(new URL(name, CLIENT), join(dir, name));
    writeFileSync(join(dir, 'graph-state.mjs'), source.replace(old, replacement));
    const result = await check({module: pathToFileURL(join(dir, 'graph-state.mjs')).href, firstOnly: true, depth});
    assert.ok(Object.keys(result.violations).some(text => text.startsWith(`${rule} `)), `${gate}: ${JSON.stringify(result.violations)}`);
  }
});

// S18 round 1 (reviews/S18-r1/accepted.md) ----------------------------------------------------------------------------------

/** Answer every read in flight from the world, oldest first, until no read is left (at most 20 answers). */
function drain(session) {
  for (let count = 0; count < 20 && session.inflight.length; count += 1) {
    const read = session.inflight[0];
    session.inflight = session.inflight.slice(1);
    session.send({type: read.kind === 'header' ? 'header' : 'response', token: read.token, envelope: read.kind === 'page' ? serve(session.world, read) : null});
  }
  assert.equal(session.inflight.length, 0, 'every read is answered');
}

test('C1 R10 a collapse during a replay ends the replay entry of that branch', () => {
  const session = new Session().start().expand('A');
  session.send({type: 'revalidate'});
  session.send({type: 'collapse', target: session.key('A') ?? session.state.order[0]});
  session.answer('seed');
  assert.equal(session.state.replay, null);
  assert.equal(session.state.replayResult.ok, true);
  assert.equal(session.send({type: 'revalidate'}).effects.filter(effect => effect.type === 'read').length, 1, 'the next trigger reads the seed');
  // Near-miss control: without the collapse, the replay stays pending until A answers.
  const control = new Session().start().expand('A');
  control.send({type: 'revalidate'});
  control.answer('seed');
  assert.notEqual(control.state.replay, null);
  control.answer('A');
  assert.equal(control.state.replay, null);
  assert.equal(control.state.replayResult.ok, true);
});

test('C1 R10 R15 a filter change during a replay ends the replay entries of the replaced branch keys', () => {
  const session = new Session().start().expand('A');
  session.send({type: 'revalidate'});
  session.send({type: 'filters', filters: {basis: ['observed']}});
  // R15: the new first-page read of A is an ordinary branch read; it does not join the replay.
  assert.deepEqual(session.inflight.filter(read => read.target !== SEED).map(read => session.state.targets[read.target].pending.mode), ['first']);
  drain(session);
  assert.equal(session.state.replay, null);
  assert.equal(session.state.replayResult.ok, true);
  const next = session.send({type: 'revalidate'}).effects.filter(effect => effect.type === 'read');
  assert.deepEqual(next.map(read => read.target), [SEED, session.state.order[0]]);
});

/** A session whose replay entry of the branch `root` is in the state `entry` (C1 table). */
function replayEntry(entry) {
  const session = new Session().start().expand('A');
  if (entry === 'later page pending') { session.send({type: 'loadMore', target: session.key('A')}); session.answer('A'); }
  if (entry === 'done by a policy page') session.expand('m');
  session.send({type: 'revalidate'});
  if (entry === 'later page pending') session.answer('A');
  if (entry === 'done with its pages') session.answer('A');
  if (entry === 'done failed') session.lose('A');
  if (entry === 'done by a policy page') { session.world.withdrawn = true; session.answer('m'); }
  return session;
}

const C1_ENTRIES = ['page 1 pending', 'later page pending', 'done with its pages', 'done failed', 'done by a policy page'];
const C1_EVENTS = {
  collapse: (session, key) => session.send({type: 'collapse', target: key}),
  filters: session => session.send({type: 'filters', filters: {basis: ['observed']}}),
  'popstate with no search': session => session.send({type: 'popstate', search: null, selection: null}),
  'open of another search': session => session.send({type: 'open', search: '99999999-2222-4333-8444-555555555555'}),
  close: session => session.send({type: 'close'}),
};

test('C1 R10 every event that removes or replaces a target, in every replay entry state: the replay ends when the remaining entries end', () => {
  let rows = 0;
  for (const entry of C1_ENTRIES) {
    for (const [name, fire] of Object.entries(C1_EVENTS)) {
      const session = replayEntry(entry);
      const root = entry === 'done by a policy page' ? 'm' : 'A';
      const key = session.key(root);
      assert.ok(session.state.replay?.targets[key], `${entry} ${name}: the entry is in the replay`);
      assert.equal(session.state.replay.targets[key].done, entry.startsWith('done'), `${entry} ${name}`);
      fire(session, key);
      // The entry has left the replay at once; a running replay always has an entry with a pending replay read.
      if (session.state.replay !== null) {
        assert.ok(!(key in session.state.replay.targets), `${entry} ${name}: the entry left`);
        assert.ok(Object.entries(session.state.replay.targets).some(([other, item]) => !item.done
          && session.state.targets[other]?.pending?.mode === 'replay'), `${entry} ${name}: a pending replay read`);
      }
      drain(session);
      assert.equal(session.state.replay, null, `${entry} ${name}: the replay ended`);
      if (['collapse', 'filters'].includes(name)) {
        // The failure of an entry that left is not a failure of the replay (no failure, no F4 effect).
        assert.equal(session.state.replayResult.ok, true, `${entry} ${name}: the remaining entries read with no failure`);
        assert.equal(session.state.withheld, null);
        assert.ok(Object.keys(session.state.targets).length > 0 && Object.values(session.state.targets).every(item => !item.failed), `${entry} ${name}: no F4`);
        const next = session.send({type: 'revalidate'}).effects.filter(effect => effect.type === 'read');
        assert.equal(next.length, 1 + session.state.order.length, `${entry} ${name}: the next trigger reads each target`);
      } else assert.equal(session.state.search === null || session.state.search.id !== SEARCH, true, `${entry} ${name}`);
      rows += 1;
    }
  }
  assert.equal(rows, C1_ENTRIES.length * Object.keys(C1_EVENTS).length);
});

test('C1 S18-G37 the replay announcement after a collapse counts only the changes of the replay', () => {
  const session = new Session().start().expand('A');
  session.send({type: 'revalidate'});
  session.send({type: 'collapse', target: session.key('A')});
  const result = session.answer('seed');
  assert.deepEqual(announced(result.effects, 'graph.announce.replay'), [], 'the seed replay changed nothing');
  // Control: a replay that removes an item says its count.
  const control = new Session().start().expand('A');
  control.world.withdrawn = true;
  control.send({type: 'revalidate'});
  control.answer('seed');
  const changed = control.answer('A');
  assert.equal(announced(changed.effects, 'graph.announce.replay').length, 1);
});

test('S18 round 1: the mutation of C1 makes the checker fail with R10', {timeout: 600_000}, async () => {
  const source = readFileSync(new URL('graph-state.mjs', CLIENT), 'utf8');
  const [[finding, rule, depth, old, replacement]] = R1FIX_MUTATIONS.filter(([name]) => name === 'S18-R1-C1');
  assert.equal(finding, 'S18-R1-C1');
  assert.equal(source.split(old).length, 2, `${finding}: the mutated text is in the module once`);
  const dir = mkdtempSync(join(tmpdir(), 'graph-mutation-'));
  for (const name of ['graph-layout.mjs', 'registry.mjs']) copyFileSync(new URL(name, CLIENT), join(dir, name));
  writeFileSync(join(dir, 'graph-state.mjs'), source.replace(old, replacement));
  const result = await check({module: pathToFileURL(join(dir, 'graph-state.mjs')).href, firstOnly: true, depth});
  assert.ok(Object.keys(result.violations).some(text => text.startsWith(`${rule} `)), `${finding}: ${JSON.stringify(result.violations)}`);
});

const OLD = {withdrawn: false}, NEW = {withdrawn: true};
const isShown = (session, name) => visible(session.state).entities.has(ID[name]);

test('C2 R9 a sibling page sent before a policy removal adds no removed ID', () => {
  const session = new Session().start().expand('A');
  session.send({type: 'loadMore', target: session.key('A')});
  session.send({type: 'expand', id: ID.B});
  session.answer('A', read => serve(NEW, read));
  assert.ok(!isShown(session, 'n') && !isShown(session, 'm'));
  const generation = session.state.targets[session.key('B')].generation;
  session.answer('B', read => serve(OLD, read));
  assert.ok(!isShown(session, 'n') && !isShown(session, 'm'), 'the old B page adds no removed ID');
  assert.ok(isShown(session, 'B'), 'the B root stays visible');
  assert.equal(session.state.targets[session.key('B')].generation, generation, 'S18-G9: the removal changed no other generation');
  assert.ok(session.state.targets[session.key('A')].restart && offered(session.state, 'reload', session.key('A')));
  // Near-miss control: a B page whose read is sent after the removal applies with all its items.
  const control = new Session().start().expand('A');
  control.send({type: 'loadMore', target: control.key('A')});
  control.answer('A', read => serve(NEW, read));
  control.send({type: 'expand', id: ID.B});
  control.answer('B', read => serve(OLD, read));
  assert.ok(isShown(control, 'n') && isShown(control, 'm') && isShown(control, 'B'));
});

test('C2 R10 S18-GF1 buffered replay pages add no root that a sibling root_unavailable removed', () => {
  const session = new Session().start().expand('A');
  session.send({type: 'loadMore', target: session.key('A')});
  session.answer('A');
  session.expand('m');
  session.send({type: 'revalidate'});
  session.answer('seed');
  session.answer('A');
  // A page 2 is answered from the world before the withdrawal; the read of m is answered after it and arrives first.
  const second = session.take('A');
  const late = serve(OLD, second);
  session.answer('m', read => serve(NEW, read));
  assert.ok(!isShown(session, 'm'));
  session.send({type: 'response', token: second.token, envelope: late});
  assert.equal(session.state.replay, null, 'the replay ends');
  assert.ok(!isShown(session, 'm'), 'the buffered A pages add no m');
  assert.ok(isShown(session, 'n') && isShown(session, 'k'), 'the other items of the A pages apply');
  // Near-miss control: with no withdrawal the replay commit shows m.
  const control = new Session().start().expand('A');
  control.send({type: 'loadMore', target: control.key('A')});
  control.answer('A');
  control.expand('m');
  control.send({type: 'revalidate'});
  drain(control);
  assert.ok(isShown(control, 'm'));
});

/** C2 table: a page of the world before the withdrawal, whose read is sent before (or, for the control, after) a policy removal,
 * through each admission path. `removal`: an applied `restart_required` (A Load more), an applied `root_unavailable` (the branch of
 * m), or a late superseded `restart_required` (A Load more after its collapse). */
const C2_REMOVALS = {
  restart_required: {ids: ['n', 'm'], prepare: s => s.send({type: 'loadMore', target: s.key('A')}), apply: s => s.answer('A', read => serve(NEW, read))},
  root_unavailable: {ids: ['m'], prepare: s => s.expand('m', {answer: false}), apply: s => s.answer('m', read => serve(NEW, read))},
  'late restart_required': {ids: ['n', 'm'], prepare: s => s.send({type: 'loadMore', target: s.key('A')}),
    apply: s => { s.send({type: 'collapse', target: s.key('A')}); s.answer('A', read => serve(NEW, read)); }},
};
const oldNode = name => ({entity_id: ID[name], kind: 'content', label: `${name}@old`, identity: {platform: 'test', namespace: 'public', kind: 'account', native_id: name}});
const C2_PATHS = {
  first: {setup: () => {}, send: s => s.send({type: 'expand', id: ID.B}), target: 'B', page: read => serve(OLD, read)},
  more: {setup: () => {}, send: s => s.send({type: 'loadMore', target: SEED}), target: 'seed',
    page: read => page(read, {nodes: ['S', 'n', 'm'].map(oldNode)})},
  retry: {setup: s => s.expand('B', {answer: false}).lose('B'), send: s => s.send({type: 'retry', target: s.key('B')}), target: 'B', page: read => serve(OLD, read)},
  reload: {setup: s => s.expand('B', {answer: false}).answer('B', errorEnvelope('invalid_request', 'new-human-request')),
    send: s => s.send({type: 'reload', target: s.key('B')}), target: 'B', page: read => serve(OLD, read)},
};

test('C2 R9 every admission path and every removal: a page whose read was sent before the removal adds no removed ID', () => {
  let rows = 0;
  for (const [removalName, removal] of Object.entries(C2_REMOVALS)) {
    for (const [pathName, path] of Object.entries(C2_PATHS)) {
      for (const after of [false, true]) {
        const label = `${removalName} ${pathName} ${after ? 'sent after' : 'sent before'}`;
        const session = new Session().start().expand('A');
        path.setup(session);
        removal.prepare(session);
        if (!after) path.send(session);
        const others = Object.fromEntries(Object.entries(session.state.targets).map(([key, item]) => [key, item.generation]));
        removal.apply(session);
        for (const name of removal.ids) assert.ok(!isShown(session, name), `${label}: the removal applied`);
        if (after) path.send(session);
        session.answer(path.target, path.page);
        const shownIds = removal.ids.filter(name => isShown(session, name));
        if (after) assert.deepEqual(shownIds, removal.ids, `${label}: a read sent after the removal brings the IDs back`);
        else assert.deepEqual(shownIds, [], `${label}: no removed ID comes back`);
        // The other items of the page still apply, and a relationship with a barred end is no client bound cut (R12).
        assert.ok(isShown(session, path.target === 'seed' ? 'S' : 'B'), `${label}: the other items apply`);
        assert.equal(Object.values(session.state.targets).filter(item => item.bound).length, 0, `${label}: no bound_reached`);
        // S18-G9: only the generation of the policy target changed.
        if (!after) {
          const policy = removalName === 'root_unavailable' ? session.key('m') : Object.keys(others).find(key => others[key] !== undefined
            && session.state.targets[key]?.root === ID.A);
          for (const [key, generation] of Object.entries(others)) {
            if (key !== policy && session.state.targets[key]) assert.equal(session.state.targets[key].generation, generation, `${label}: ${key}`);
          }
        }
        rows += 1;
      }
    }
  }
  assert.equal(rows, Object.keys(C2_REMOVALS).length * Object.keys(C2_PATHS).length * 2);
});

test('C2 R9 R10 a replay page answered before a sibling policy page adds no removed ID, for each policy status', () => {
  for (const status of ['restart_required', 'root_unavailable']) {
    const session = new Session().start().expand('A');
    if (status === 'restart_required') { session.send({type: 'loadMore', target: session.key('A')}); session.answer('A'); }
    session.expand('B');
    if (status === 'root_unavailable') session.expand('m');
    session.send({type: 'revalidate'});
    session.answer('seed');
    const bRead = session.take('B');
    const oldB = serve(OLD, bRead);
    // The policy page: A page 2 with a cursor of the old world (restart_required [n, m]), or the branch of m (root_unavailable).
    if (status === 'restart_required') { session.answer('A', read => serve(OLD, read)); session.answer('A', read => serve(NEW, read)); }
    else session.answer('m', read => serve(NEW, read));
    const removed = status === 'restart_required' ? ['n', 'm'] : ['m'];
    session.send({type: 'response', token: bRead.token, envelope: oldB});
    drain(session);
    assert.equal(session.state.replay, null, status);
    assert.deepEqual(removed.filter(name => isShown(session, name)), [], `${status}: the old B replay page adds no removed ID`);
    assert.ok(isShown(session, 'B'), status);
  }
});

test('C2 R9 open, close and popstate with no search end the barriers', () => {
  for (const end of [{type: 'close'}, {type: 'popstate', search: null, selection: null}]) {
    const session = new Session().start().expand('A');
    session.send({type: 'loadMore', target: session.key('A')});
    session.answer('A', read => serve(NEW, read));
    session.send(end);
    assert.equal(session.state.search, null);
    assert.deepEqual(session.state, {...initialState(), next: session.state.next}, `${end.type}: the state is the initial state`);
  }
});

test('S18 round 1: the mutation of C2 makes the checker fail with R9', {timeout: 600_000}, async () => {
  const source = readFileSync(new URL('graph-state.mjs', CLIENT), 'utf8');
  const [[finding, rule, depth, old, replacement]] = R1FIX_MUTATIONS.filter(([name]) => name === 'S18-R1-C2');
  assert.equal(source.split(old).length, 2, `${finding}: the mutated text is in the module once`);
  const dir = mkdtempSync(join(tmpdir(), 'graph-mutation-'));
  for (const name of ['graph-layout.mjs', 'registry.mjs']) copyFileSync(new URL(name, CLIENT), join(dir, name));
  writeFileSync(join(dir, 'graph-state.mjs'), source.replace(old, replacement));
  const result = await check({module: pathToFileURL(join(dir, 'graph-state.mjs')).href, firstOnly: true, depth});
  assert.ok(Object.keys(result.violations).some(text => text.startsWith(`${rule} `)), `${finding}: ${JSON.stringify(result.violations)}`);
});

test('C7 R8 a not_found same-read error offers retry', () => {
  // S18-R1-C7: a `not_found` answer with the retry kind `same-read` shows `retry`, like every other `same-read` code.
  const session = new Session().start().expand('A');
  const key = session.key('A');
  session.send({type: 'loadMore', target: key});
  session.answer('A', errorEnvelope('not_found', 'same-read'));
  assert.deepEqual([session.state.targets[key].failed.retry, session.state.targets[key].failed.code], ['retry', 'not_found']);
  assert.ok(offered(session.state, 'retry', key) && !offered(session.state, 'reload', key));
  // The GR1 header read of the seed.
  const header = new Session();
  header.send({type: 'open', search: SEARCH});
  header.send({type: 'header', token: header.take('header').token, envelope: errorEnvelope('not_found', 'same-read')});
  assert.deepEqual([header.state.targets.seed.failed.retry, header.state.search.headerFailed.retry], ['retry', 'retry']);
  assert.ok(offered(header.state, 'retry', SEED) && !offered(header.state, 'reload', SEED));
  // Retry of the seed reads the header again.
  assert.deepEqual(header.send({type: 'retry', target: SEED}).effects.filter(effect => effect.type === 'read').map(effect => effect.kind), ['header']);
  // Control: a retry kind other than same-read gives reload.
  const control = new Session().start().expand('A');
  control.send({type: 'loadMore', target: control.key('A')});
  control.answer('A', errorEnvelope('invalid_request', 'new-human-request'));
  assert.ok(offered(control.state, 'reload', control.key('A')) && !offered(control.state, 'retry', control.key('A')));
  const refused = new Session();
  refused.send({type: 'open', search: SEARCH});
  refused.send({type: 'header', token: refused.take('header').token, envelope: errorEnvelope('not_found', 'new-human-request')});
  assert.ok(offered(refused.state, 'reload', SEED) && !offered(refused.state, 'retry', SEED));
});

// S18-R2-C2 (Answerer S18-R2-C2): the hidden root value of a detached open branch ------------------------------------------------

/** Answer every page read in flight, in order, from the world of the session. */
function answerAll(session) {
  for (let read = session.inflight.find(item => item.kind === 'page'); read; read = session.inflight.find(item => item.kind === 'page')) {
    session.answer(read.target);
  }
}

const WITHHOLD_REASONS = ['withheld', 'expired', 'invalid_metadata', 'unavailable'];

test('C2 E105 R10 the root of a detached open branch is visible after F9 ends', () => {
  for (const reason of WITHHOLD_REASONS) {
    const session = new Session().start().expand('A').expand('m');
    session.send({type: 'collapse', target: session.key('A')});
    assert.ok(isShown(session, 'm'), `${reason}: control, m shows before the withhold`);
    session.send({type: 'withhold', reason});
    assert.equal(session.state.withheld, reason);
    // Control: while F9 holds no value shows (R9, S18-G21).
    assert.equal(visible(session.state).entities.size, 0, reason);
    assert.equal(visible(session.state).relationships.size, 0, reason);
    session.send({type: 'revalidate'});
    answerAll(session);
    assert.equal(session.state.withheld, null, reason);
    const view = visible(session.state);
    assert.equal(view.entities.get(ID.m)?.label, 'm@A', `${reason}: the root m shows with its branch root value`);
    assert.ok(view.entities.has(ID.q) && view.relationships.has(REL.mq), `${reason}: q and m-q show`);
  }
});

test('C2 controls: a root_unavailable replay page removes the hidden root for good', () => {
  const session = new Session().start().expand('A').expand('m');
  session.send({type: 'collapse', target: session.key('A')});
  session.send({type: 'withhold', reason: 'expired'});
  session.world.withdrawn = true;
  session.send({type: 'revalidate'});
  answerAll(session);
  assert.equal(session.state.withheld, null);
  assert.ok(!isShown(session, 'm'), 'the root m whose branch page is root_unavailable does not come back');
  assert.ok(session.key('m'), 'its branch stays open with F3');
  // For good: the world gives m again, and one more withhold and good replay do not show the removed root value.
  session.world.withdrawn = false;
  session.send({type: 'withhold', reason: 'expired'});
  session.send({type: 'revalidate'});
  answerAll(session);
  assert.equal(session.state.withheld, null);
  assert.ok(!isShown(session, 'm'), 'no page holds a value of m, so m stays away');
  // Near miss: a failed replay keeps F9, so the root stays hidden.
  const failed = new Session().start().expand('A').expand('m');
  failed.send({type: 'collapse', target: failed.key('A')});
  failed.send({type: 'withhold', reason: 'expired'});
  failed.send({type: 'revalidate'});
  failed.lose('m');
  answerAll(failed);
  assert.equal(failed.state.withheld, 'expired');
  assert.equal(visible(failed.state).entities.size, 0);
});

test('S18 round 2: each mutation of C1 and C2 makes the checker fail with its rule', {timeout: 900_000}, async () => {
  const source = readFileSync(new URL('graph-state.mjs', CLIENT), 'utf8');
  const mutations = R2FIX_MUTATIONS;
  assert.deepEqual(mutations.map(([name]) => name), ['S18-R2-C1', 'S18-R2-C2 hidden', 'S18-R2-C2 removed']);
  for (const [finding, rule, depth, old, replacement] of mutations) {
    assert.equal(source.split(old).length, 2, `${finding}: the mutated text is in the module once`);
    const dir = mkdtempSync(join(tmpdir(), 'graph-mutation-'));
    for (const name of ['graph-layout.mjs', 'registry.mjs']) copyFileSync(new URL(name, CLIENT), join(dir, name));
    writeFileSync(join(dir, 'graph-state.mjs'), source.replace(old, replacement));
    const result = await check({module: pathToFileURL(join(dir, 'graph-state.mjs')).href, firstOnly: true, depth});
    assert.ok(Object.keys(result.violations).some(text => text.startsWith(`${rule} `)), `${finding}: ${JSON.stringify(result.violations)}`);
  }
});

// S18-R2-C1 (AC7): each applied ordinary page gives the effect `lease` with its envelope -------------------------------------------

const leases = effects => effects.filter(effect => effect.type === 'lease');

test('C1 AC7 an applied ordinary page gives one lease effect with its envelope; a replay, stale, failed or late page gives none', () => {
  const session = new Session().start({answer: false});
  // The first seed page is a replay page: its metadata goes to the replay envelope (R10), not to a lease effect.
  assert.deepEqual(leases(session.answer('seed').effects), []);
  session.expand('A', {answer: false});
  const first = serve(session.world, session.read('A'));
  assert.deepEqual(leases(session.answer('A', first).effects), [{type: 'lease', target: session.key('A'), envelope: first}], 'first page');
  session.send({type: 'loadMore', target: session.key('A')});
  const more = serve(session.world, session.read('A'));
  assert.deepEqual(leases(session.answer('A', more).effects), [{type: 'lease', target: session.key('A'), envelope: more}], 'Load more page');
  // A withheld ordinary page fails its target and gives its envelope, so the freshness view starts F9 (E63).
  session.expand('B', {answer: false});
  const withheld = {kind: 'read', content_state: 'withheld', data: {}};
  assert.deepEqual(leases(session.answer('B', withheld).effects), [{type: 'lease', target: session.key('B'), envelope: withheld}], 'withheld page');
  // An applied root_unavailable page is a policy page that applies.
  session.send({type: 'retry', target: session.key('B')});
  const policy = page(session.read('B'), {status: 'root_unavailable', branch_id: null});
  assert.equal(leases(session.answer('B', policy).effects).length, 1, 'policy page');
  // Near misses: an error, a lost read, a stale generation and the late page of a superseded read give no lease effect.
  session.expand('m', {answer: false});
  assert.deepEqual(leases(session.answer('m', errorEnvelope('unavailable', 'same-read')).effects), [], 'error');
  session.send({type: 'retry', target: session.key('m')});
  assert.deepEqual(leases(session.lose('m').effects), [], 'lost');
  session.send({type: 'retry', target: session.key('m')});
  const pending = session.read('m');
  const stale = serve(session.world, pending);
  assert.deepEqual(leases(session.send({type: 'response', token: pending.token, envelope: {...stale, data: {...stale.data, generation: 99}}}).effects), [], 'stale');
  // The read of m is still pending; `filters` supersedes it, and its late page applies nothing.
  session.send({type: 'filters', filters: {basis: ['observed']}});
  const before = session.state;
  const late = session.send({type: 'response', token: pending.token, envelope: serve(session.world, pending)});
  assert.equal(late.state, before, 'the late page changes nothing');
  assert.deepEqual(leases(late.effects), [], 'late page of a superseded read');
});

// S18-R3-C1 (R10, S18-G14, S18-G15): an applied policy page of a replay is in the replay envelope --------------------------------

const timed = (envelope, checked, until, frontier) => ({...envelope, checked_at: `2026-10-01T00:00:${checked}+00:00`,
  display_valid_until: `2026-10-01T00:00:${until}+00:00`, frontier: {knowledge: frontier}});
const policyPage = (status, read) => page(read, status === 'root_unavailable' ? {status} : {status, unavailable_ids: {entity_ids: [ID.n], relationship_ids: []}});

test('S18-R3-C1 E109 E110 a policy page in a replay is in the replay envelope', () => {
  for (const status of ['root_unavailable', 'restart_required']) {
    const session = new Session().start().expand('A');
    session.send({type: 'revalidate'});
    session.answer('A', read => timed(policyPage(status, read), '00', '30', 'policy'));
    session.answer('seed', read => timed(serve(session.world, read), '05', '35', 'seed'));
    const {ok, envelope} = session.state.replayResult;
    assert.equal(ok, true, status);
    assert.equal(envelope.checked_at, '2026-10-01T00:00:00+00:00', status);
    assert.equal(envelope.display_valid_until, '2026-10-01T00:00:30+00:00', status);
    assert.deepEqual(envelope.frontier, {[`${session.key('A')}:0`]: {knowledge: 'policy'}, [`${SEED}:0`]: {knowledge: 'seed'}}, status);
  }
  // A policy page 2 of a replay: its key has the index 1, after the applied page 1 of the same target.
  const session = new Session().start().expand('A');
  session.send({type: 'loadMore', target: session.key('A')});
  session.answer('A');
  session.send({type: 'revalidate'});
  session.answer('A', read => timed(serve(session.world, read), '10', '40', 'A1'));
  session.answer('A', read => timed(policyPage('restart_required', read), '00', '30', 'policy'));
  session.answer('seed', read => timed(serve(session.world, read), '05', '35', 'seed'));
  const {ok, envelope} = session.state.replayResult;
  assert.equal(ok, true);
  assert.equal(envelope.checked_at, '2026-10-01T00:00:00+00:00');
  assert.equal(envelope.display_valid_until, '2026-10-01T00:00:30+00:00');
  assert.deepEqual(envelope.frontier, {[`${session.key('A')}:0`]: {knowledge: 'A1'}, [`${session.key('A')}:1`]: {knowledge: 'policy'},
    [`${SEED}:0`]: {knowledge: 'seed'}});
});

test('S18-R3-C1 control: a target that leaves the replay after its policy page takes its entry with it', () => {
  const session = new Session().start().expand('A');
  session.send({type: 'revalidate'});
  session.answer('A', read => timed(policyPage('root_unavailable', read), '00', '30', 'policy'));
  session.send({type: 'collapse', target: session.key('A')});
  session.answer('seed', read => timed(serve(session.world, read), '05', '35', 'seed'));
  const {ok, envelope} = session.state.replayResult;
  assert.equal(ok, true);
  assert.equal(envelope.checked_at, '2026-10-01T00:00:05+00:00');
  assert.equal(envelope.display_valid_until, '2026-10-01T00:00:35+00:00');
  assert.deepEqual(envelope.frontier, {[`${SEED}:0`]: {knowledge: 'seed'}});
});

test('S18 round 3: the mutation of C1 makes the checker fail with R10', {timeout: 600_000}, async () => {
  const source = readFileSync(new URL('graph-state.mjs', CLIENT), 'utf8');
  assert.deepEqual(R3FIX_MUTATIONS.map(([name]) => name), ['S18-R3-C1']);
  for (const [finding, rule, depth, old, replacement] of R3FIX_MUTATIONS) {
    assert.equal(source.split(old).length, 2, `${finding}: the mutated text is in the module once`);
    const dir = mkdtempSync(join(tmpdir(), 'graph-mutation-'));
    for (const name of ['graph-layout.mjs', 'registry.mjs']) copyFileSync(new URL(name, CLIENT), join(dir, name));
    writeFileSync(join(dir, 'graph-state.mjs'), source.replace(old, replacement));
    const result = await check({module: pathToFileURL(join(dir, 'graph-state.mjs')).href, firstOnly: true, depth});
    assert.ok(Object.keys(result.violations).some(text => text.startsWith(`${rule} `)), `${finding}: ${JSON.stringify(result.violations)}`);
  }
});
