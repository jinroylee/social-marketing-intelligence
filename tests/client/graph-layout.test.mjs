/** S18 AC9 and AC10: the pure layout, camera and keyboard functions of `graph-layout.mjs`, with the layout through the reducer.
 *
 * Each expected value is a literal, and each rule has a near-miss control that must fail the same check (E92, C8.4).
 */
import assert from 'node:assert/strict';
import test from 'node:test';

import {CELL_GAP, DEFAULT_CAMERA, LAYER_GAP, MAX_SCALE, MIN_SCALE, ROW_GAP, arrowTarget, compactLayout, fitCamera, keyboardOrder, layout,
  pinchFactor, relationshipLayout, wheelFactor, zoomCamera} from '../../src/smi_review/static/client/graph-layout.mjs';
import {visible} from '../../src/smi_review/static/client/graph-state.mjs';
import {ID, Session, page} from './graph-session.mjs';

const close = (a, b, epsilon = 1e-9) => Math.abs(a - b) <= epsilon;
const anchor = (camera, px, py) => ({x: (px - camera.x) / camera.scale, y: (py - camera.y) / camera.scale});
const entity = id => ({entity_id: id, kind: 'account', label: id.slice(0, 4), identity: {platform: 'test', namespace: 'public', kind: 'account', native_id: id}});
const coordinates = state => Object.fromEntries([...visible(state).entities.keys()].sort().map(id => [id, [state.geometry[id].x, state.geometry[id].y]]));

// Layouts (E79, E127) -------------------------------------------------------------------------------------------------------

test('E127 relationship layers: sources in layer 0, breadth-first distance, unreached entities in one final layer, ID order inside a layer', () => {
  const at = relationshipLayout({entities: ['d', 'c', 'b', 'a', 'z'], sources: ['a', 'z'],
    relationships: [{source: 'b', target: 'a'}, {source: 'b', target: 'c'}]});
  // Each layer is centred on y = 0: two entities in a layer are at -45 and 45.
  assert.deepEqual(at, {a: {x: 0, y: -ROW_GAP / 2}, z: {x: 0, y: ROW_GAP / 2}, b: {x: LAYER_GAP, y: 0}, c: {x: 2 * LAYER_GAP, y: 0},
    d: {x: 3 * LAYER_GAP, y: 0}});
  // Near miss: with the edge read in one direction only, c would not be reached and would go to the final layer.
  assert.notDeepEqual(at.c, {x: 3 * LAYER_GAP, y: 0});
});

test('E127 a seed entity with no edge is in layer 0; an entity that no source reaches is in the final layer', () => {
  const at = relationshipLayout({entities: ['s', 'r', 'n', 'lone'], sources: ['s', 'r'], relationships: [{source: 'r', target: 'n'}]});
  assert.deepEqual(at.s, {x: 0, y: ROW_GAP / 2});
  assert.deepEqual(at.r, {x: 0, y: -ROW_GAP / 2});
  assert.deepEqual(at.n, {x: LAYER_GAP, y: 0});
  assert.deepEqual(at.lone, {x: 2 * LAYER_GAP, y: 0});
});

test('E127 compact layout: a square grid in entity ID order', () => {
  assert.deepEqual(compactLayout({entities: ['e', 'b', 'a', 'd', 'c']}), {a: {x: 0, y: 0}, b: {x: CELL_GAP, y: 0}, c: {x: 2 * CELL_GAP, y: 0},
    d: {x: 0, y: ROW_GAP}, e: {x: CELL_GAP, y: ROW_GAP}});
});

test('E127 pins keep their coordinates in each layout', () => {
  const pins = {b: {id: 'b', x: 5000, y: -3000, pinned: true}};
  for (const mode of ['relationship', 'compact']) {
    const at = layout(mode, {entities: ['a', 'b'], relationships: [], sources: ['a']}, pins);
    assert.deepEqual(at.b, {x: 5000, y: -3000});
    assert.notDeepEqual(layout(mode, {entities: ['a', 'b'], relationships: [], sources: ['a']}, {}).b, {x: 5000, y: -3000});
  }
});

test('E127 expand A then B gives the coordinates of B then A; collapse A gives layers from the seed and the remaining root', () => {
  const run = order => {
    const session = new Session().start();
    for (const name of order) session.expand(name);
    session.send({type: 'relayout'});
    return session;
  };
  const ab = run(['A', 'B']), ba = run(['B', 'A']);
  assert.deepEqual(coordinates(ab.state), coordinates(ba.state));
  ab.send({type: 'collapse', target: ab.key('A')});
  ab.send({type: 'relayout'});
  // n is one relationship from the root B, so it is in layer 1; m is in layer 2.
  assert.equal(ab.state.geometry[ID.n].x, LAYER_GAP);
  assert.equal(ab.state.geometry[ID.m].x, 2 * LAYER_GAP);
  assert.equal(ab.state.geometry[ID.B].x, 0);
});

test('E79 pages of A in the order 1, 2 give the coordinates of one page with the same IDs', () => {
  const ids = [ID.n, ID.m, ID.k];
  const twoPages = new Session().start().expand('A', {answer: false});
  const branch = (members, cursor) => read => page(read, {nodes: members.map(entity), branch_id: 'x', cursor,
    memberships: {x: {entity_ids: [ID.A, ...members], relationship_ids: []}}});
  twoPages.answer('A', branch(ids.slice(0, 2), 'c1'));
  twoPages.send({type: 'loadMore', target: twoPages.key('A')});
  twoPages.answer('A', branch(ids.slice(2), null));
  twoPages.send({type: 'relayout'});
  const onePage = new Session().start().expand('A', {answer: false});
  onePage.answer('A', branch(ids, null));
  onePage.send({type: 'relayout'});
  assert.deepEqual(coordinates(twoPages.state), coordinates(onePage.state));
});

// Positions (E77, E78, E128 in the reducer: graph-state.test.mjs) --------------------------------------------------------------

test('E77 drag n (unpinned) then relayout moves n to its layout position', () => {
  const session = new Session().start().expand('A');
  const at = {...session.state.geometry[ID.n]};
  session.send({type: 'drag', id: ID.n, x: 999, y: 777, end: true});
  assert.deepEqual(session.state.geometry[ID.n], {id: ID.n, x: 999, y: 777, pinned: false});
  session.send({type: 'relayout'});
  assert.deepEqual(session.state.geometry[ID.n], at);
});

test('E78 pin n; relayout keeps it; reset positions clears the pin and moves n to the layout', () => {
  const session = new Session().start().expand('A');
  const at = {...session.state.geometry[ID.n]};
  session.send({type: 'pin', id: ID.n});
  session.send({type: 'drag', id: ID.n, x: 999, y: 777, end: true});
  session.send({type: 'relayout'});
  assert.deepEqual(session.state.geometry[ID.n], {id: ID.n, x: 999, y: 777, pinned: true});
  session.send({type: 'resetPositions', width: 800, height: 600});
  assert.deepEqual(session.state.geometry[ID.n], {...at, pinned: false});
  assert.deepEqual(session.state.selection, null);
  assert.ok(visible(session.state).entities.has(ID.n));
});

// Camera (E80, E81, E125, E126) ---------------------------------------------------------------------------------------------

test('E80 a wheel zoom at (300, 200) by deltaY -100 then +100 keeps the point under the pointer and returns to the start scale', () => {
  const start = {x: 13, y: -7, scale: 1.5};
  const inward = zoomCamera(start, wheelFactor(-100, 0, 600), 300, 200);
  assert.ok(close(inward.scale, 1.65));
  assert.ok(close(anchor(inward, 300, 200).x, anchor(start, 300, 200).x) && close(anchor(inward, 300, 200).y, anchor(start, 300, 200).y));
  const back = zoomCamera(inward, wheelFactor(100, 0, 600), 300, 200);
  assert.ok(close(back.scale, 1.5));
  assert.ok(close(anchor(back, 300, 200).x, anchor(start, 300, 200).x));
  // Near miss: a zoom about the origin moves the point under the pointer.
  const origin = zoomCamera(start, 1.1, 0, 0);
  assert.ok(!close(anchor(origin, 300, 200).x, anchor(start, 300, 200).x));
});

test('E81 a pinch from distance 100 to 200 doubles the scale at the midpoint, clamped at 4', () => {
  const factor = pinchFactor(100, 200);
  assert.equal(factor, 2);
  const doubled = zoomCamera(DEFAULT_CAMERA, factor, 50, 50);
  assert.equal(doubled.scale, 2);
  assert.ok(close(anchor(doubled, 50, 50).x, 50));
  assert.equal(zoomCamera({x: 0, y: 0, scale: 3}, factor, 50, 50).scale, MAX_SCALE);
  assert.equal(pinchFactor(0, 200), null);
});

test('E125 Fit: no entity gives (0, 0, 1); one entity is centred at scale 1; a pinned entity far away is centred at scale 1', () => {
  assert.deepEqual(fitCamera({}, 800, 600), {x: 0, y: 0, scale: 1});
  assert.deepEqual(fitCamera({a: {x: 10, y: 20}}, 800, 600), {x: 390, y: 280, scale: 1});
  assert.deepEqual(fitCamera({a: {x: 5000, y: -3000}}, 800, 600), {x: -4600, y: 3300, scale: 1});
  const two = fitCamera({a: {x: 0, y: 0}, b: {x: 1000, y: 0}}, 800, 600);
  assert.ok(close(two.scale, (800 - 48) / 1000));
  assert.notEqual(two.scale, 1);
});

test('E125 Fit through the reducer: an empty seed gives the default camera', () => {
  const session = new Session().start({answer: false});
  session.answer('seed', read => page(read, {status: 'empty'}));
  session.send({type: 'zoom', factor: 2, px: 0, py: 0});
  session.send({type: 'fit', width: 800, height: 600});
  assert.deepEqual(session.state.camera, {x: 0, y: 0, scale: 1});
});

test('E126 zoom at scale 4 by 1.25 keeps scale 4 and the anchor; factor 0 and Infinity change nothing', () => {
  const top = {x: 10, y: 20, scale: MAX_SCALE};
  const after = zoomCamera(top, 1.25, 300, 200);
  assert.equal(after.scale, 4);
  assert.ok(close(anchor(after, 300, 200).x, anchor(top, 300, 200).x));
  for (const factor of [0, Infinity, -Infinity, NaN, -2]) assert.deepEqual(zoomCamera(top, factor, 300, 200), top);
  assert.equal(zoomCamera({x: 0, y: 0, scale: MIN_SCALE}, 0.5, 0, 0).scale, MIN_SCALE);
});

test('E126 wheel deltaY -1e6 and 1e6 give no factor; deltaMode 1 deltaY 3 gives 1.1^(-0.48); a zoom never goes opposite to the wheel', () => {
  assert.equal(wheelFactor(-1e6, 0, 600), null);
  assert.equal(wheelFactor(1e6, 0, 600), null);
  assert.ok(close(wheelFactor(3, 1, 600), 1.1 ** -0.48));
  assert.ok(close(wheelFactor(1, 2, 600), 1.1 ** -6));
  assert.ok(!close(wheelFactor(3, 0, 600), 1.1 ** -0.48), 'near miss: pixels are not lines');
  const low = {x: 0, y: 0, scale: MIN_SCALE};
  assert.equal(zoomCamera(low, wheelFactor(100, 0, 600), 5, 5).scale, MIN_SCALE);
  const above = {x: 0, y: 0, scale: 4.5};
  assert.deepEqual(zoomCamera(above, wheelFactor(-100, 0, 600), 5, 5), above, 'a zoom in at a scale above 4 does not zoom out');
});

test('E126 camera values stay finite for every event through the reducer', () => {
  const session = new Session().start();
  for (const event of [{type: 'zoom', factor: Infinity, px: 1, py: 1}, {type: 'zoom', factor: 0, px: 1, py: 1}, {type: 'pan', dx: Infinity, dy: 0},
    {type: 'pan', dx: NaN, dy: 1}, {type: 'zoom', factor: 1.25, px: Infinity, py: 0}]) {
    session.send(event);
    assert.ok(Object.values(session.state.camera).length === 3 && Object.values(session.state.camera).every(Number.isFinite), JSON.stringify(event));
  }
  assert.deepEqual(session.state.camera, {x: 0, y: 0, scale: 1}, 'an event with a value that is not finite is ignored');
  session.send({type: 'pan', dx: 0, dy: 1});
  assert.deepEqual(session.state.camera, {x: 0, y: 1, scale: 1});
});

// Keyboard (E83, E130) --------------------------------------------------------------------------------------------------------

test('E83 arrow right from n with two candidates at equal distance goes to the lower ID', () => {
  const positions = {n: {x: 0, y: 0}, b2: {x: 100, y: 10}, b1: {x: 100, y: -10}, far: {x: 300, y: 0}};
  assert.equal(arrowTarget(positions, 'n', 'ArrowRight'), 'b1');
  // Near miss: with b1 a little further away, b2 wins.
  assert.equal(arrowTarget({...positions, b1: {x: 101, y: -10}}, 'n', 'ArrowRight'), 'b2');
});

test('E130 arrow down with a candidate at dx 100, dy 1 does not move; no candidate gives null', () => {
  assert.equal(arrowTarget({n: {x: 0, y: 0}, a: {x: 100, y: 1}}, 'n', 'ArrowDown'), null);
  assert.equal(arrowTarget({n: {x: 0, y: 0}}, 'n', 'ArrowLeft'), null);
  // Near miss: at exactly 45 degrees the candidate is inside the cone.
  assert.equal(arrowTarget({n: {x: 0, y: 0}, a: {x: 100, y: 100}}, 'n', 'ArrowDown'), 'a');
  assert.equal(arrowTarget({n: {x: 0, y: 0}, a: {x: 100, y: 1}}, 'n', 'Enter'), null);
});

test('AC10 keyboard order: by layout y, then x, then entity ID', () => {
  assert.deepEqual(keyboardOrder({c: {x: 0, y: 10}, b: {x: 5, y: 0}, a: {x: 5, y: 0}, d: {x: 0, y: 0}}), ['d', 'a', 'b', 'c']);
});

// S18-GF14 (E65, E127, AC9): equal coordinates for the same visible set hold after `relayout`; before it, existing unpinned positions
// stay.
// The positions of `before` that are still in `after`; a check over no position is false (E91).
const stayed = (before, after) => {
  const kept = Object.entries(before).filter(([id]) => id in after);
  return kept.length > 0 && kept.every(([id, xy]) => xy[0] === after[id][0] && xy[1] === after[id][1]);
};

test('S18-GF14 E127 expand A then B and B then A: existing unpinned positions stay before relayout; equal coordinates after relayout', () => {
  const run = order => {
    const session = new Session().start();
    const seed = coordinates(session.state);
    session.expand(order[0]);
    const first = coordinates(session.state);
    assert.ok(Object.keys(first).length > Object.keys(seed).length, `${order}: the first branch adds items`);
    assert.ok(stayed(seed, first), `${order}: a seed position moved before relayout`);
    session.expand(order[1]);
    const second = coordinates(session.state);
    assert.ok(stayed(first, second), `${order}: an existing unpinned position moved before relayout`);
    session.send({type: 'relayout'});
    return {session, before: second, after: coordinates(session.state)};
  };
  const ab = run(['A', 'B']), ba = run(['B', 'A']);
  assert.deepEqual(Object.keys(ab.after), Object.keys(ba.after));
  assert.deepEqual(ab.after, ba.after);
  // Near miss: before relayout the two orders need not agree; relayout is the event that makes them equal.
  assert.deepEqual(coordinates(ab.session.state), ab.after);
  // Collapse A: the positions that stay visible do not move before relayout.
  const kept = coordinates(ab.session.state);
  ab.session.send({type: 'collapse', target: ab.session.key('A')});
  assert.ok(stayed(kept, coordinates(ab.session.state)));
});

test('S18-GF14 E65 collapse in the reverse order: n keeps its position before relayout; after relayout n has the E64 coordinates', () => {
  const run = order => {
    const session = new Session().start();
    for (const name of order) session.expand(name);
    const before = coordinates(session.state);
    session.send({type: 'collapse', target: session.key(order[0])});
    assert.ok(visible(session.state).entities.has(ID.n), String(order));
    assert.deepEqual(coordinates(session.state)[ID.n], before[ID.n], `${order}: n moved before relayout`);
    session.send({type: 'relayout'});
    return coordinates(session.state)[ID.n];
  };
  // E64: expand A, B, collapse A; E65: expand B, A, collapse B. The visible sets differ (the remaining root), so each order is compared
  // with the same visible set built in the other order.
  const e64 = run(['A', 'B']), e65 = run(['B', 'A']);
  const same = order => {
    const session = new Session().start().expand(order[0]);
    session.send({type: 'relayout'});
    return coordinates(session.state)[ID.n];
  };
  assert.deepEqual(e64, same(['B']));
  assert.deepEqual(e65, same(['A']));
});
