/** The pure state model of the graph screen (S18 AC5): `initialState()`, `reduce(state, event) → {state, effects}` and `offers(state)`.
 *
 * The reducer holds no DOM, timer or network object and makes no random value: a request token is the next value of the counter
 * `state.next`. Effects: `read` (kind `page`, `header` or `command`, with its token), `abort`, `announce`, `history`, `focus` and
 * `lease` (the envelope of an applied ordinary page, which the screen gives to its freshness view, S18-R2-C1). The
 * screen performs each effect and sends each answer back as an event with the token of its read (`response`, `header`,
 * `searchResult`, `lost`).
 *
 * Facts (the F1–F10 table of AC5) and where they live:
 * - F1 pending read of a target: `targets[key].pending` `{token, cursor, mode}` (`mode` first, more, retry, reload or replay).
 * - F2 branch membership and the seed membership: the `members` of each applied page of `targets[key].pages`.
 * - F3 removed IDs of a target: `targets[key].restart` (the removed IDs); each removed ID also gets a barrier in `barred` (the request
 *   counter at the removal), so a page whose read was sent before the removal never adds it back (R9, S18-R1-C2); F4 failed target: `targets[key].failed`, ended by an applied
 *   `retry` or `reload` page and by a replay with no failed page (S18-GF15).
 * - Branch root value: `targets[key].rootValue`, set by `expand`, in screen memory only. A `withhold` hides it (F9 shows nothing) and
 *   does not clear it; a replay with no failed page shows it again; a policy page that removes the root ID removes it (S18-R2-C2).
 * - F5 selection: `selection` `{kind, id}`; F6 pin and F7 dragged position: `geometry` (records `{id, x, y, pinned}`) and `dragged`.
 * - F8 camera: `camera`; F9 withheld screen: `withheld` (the reason); F10 revalidation replay: `replay` (its entries, metas and
 *   failures). A `collapse` or `filters` that removes or replaces a target ends its replay entry (S18-R1-C1).
 * - F11 values shown: `shown`, true from the end of a replay with no failed page until the search closes. Before it a failed first
 *   seed read is the error state F4 of the screen and a withhold keeps it; after it a withhold starts F9 (S18-GF4).
 *
 * Value precedence (S18-G11): for one item ID the value of the seed wins, then the open branches in expansion order (`order`), then the
 * page order inside a branch, then the branch root value. Arrival order never decides. `visible(state)` is the one computation of the
 * visible items; the screen, the list and the inspector read only it.
 */
import {DEFAULT_CAMERA, fitCamera, layout, panCamera, zoomCamera} from './graph-layout.mjs';
import {RETRY} from './registry.mjs';

export const BOUNDS = Object.freeze({branches: 24, pages: 8, entities: 2000, relationships: 2000, listPage: 50});
export const SEED = 'seed';
export const EVENTS = Object.freeze(['open', 'searchResult', 'header', 'newSearch', 'expand', 'collapse', 'loadMore', 'retry', 'reload',
  'response', 'lost', 'filters', 'revalidate', 'withhold', 'select', 'clearSelection', 'popstate', 'pin', 'unpin', 'drag', 'dragCancel',
  'pan', 'zoom', 'fit', 'resetCamera', 'relayout', 'resetPositions', 'layoutMode', 'listPage', 'language', 'close']);
export const CONTROLS = Object.freeze(['newSearch', 'expand', 'collapse', 'loadMore', 'retry', 'reload', 'select', 'clearSelection', 'pin',
  'unpin', 'drag', 'pan', 'zoom', 'fit', 'resetCamera', 'relayout', 'resetPositions', 'layoutMode', 'filters', 'listPage']);
export const CAMERA_CONTROLS = Object.freeze(['pan', 'zoom', 'fit', 'resetCamera']);
export const LAYOUT_MODES = Object.freeze(['relationship', 'compact']);
export const PAGE_STATUSES = Object.freeze(['ok', 'empty', 'root_unavailable', 'restart_required', 'stored_state_unreadable']);
// Item IDs are 64 lower-case hex; a page item with another ID is not an item.
const ITEM_ID = /^[a-f0-9]{64}$/;
/** A relationship ID of the owner (`pages.py` `_RELATIONSHIP`): an assertion or interpretation UUID, or a 64-hex digest. */
export const RELATIONSHIP_ID = /^(?:[a-f0-9]{64}|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})$/;
export const ENTITY_ID = ITEM_ID;
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const plain = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const freezeDeep = value => { if (value && typeof value === 'object' && !Object.isFrozen(value)) { Object.freeze(value); Object.values(value).forEach(freezeDeep); } return value; };
const without = (object, key) => { const copy = {...object}; delete copy[key]; return copy; };

/** The only constructor of a geometry record: exactly `id`, `x`, `y`, `pinned` (R3). Any other key or type throws. */
export function geometryRecord(value) {
  if (!plain(value) || Object.keys(value).sort().join() !== 'id,pinned,x,y' || !ITEM_ID.test(value.id)
      || !Number.isFinite(value.x) || !Number.isFinite(value.y) || typeof value.pinned !== 'boolean') throw new Error('invalid_geometry_record');
  return Object.freeze({id: value.id, x: value.x, y: value.y, pinned: value.pinned});
}

/** The canonical key of a filter set: sorted keys, each list sorted (the branch key part `filter_digest`). */
export function filterDigest(query) {
  const keys = Object.keys(query).sort();
  return JSON.stringify(keys.map(key => [key, Array.isArray(query[key]) ? [...query[key]].sort() : query[key]]));
}

/** The traversal query of a branch read: the filter panel keys, and the base default limits when both limits are blank (AC6). */
export function traversalQuery(filters, header) {
  const query = {...filters};
  if (!('node_limit' in query) && !('relationship_limit' in query) && Number.isSafeInteger(header?.neighborLimit)) {
    query.relationship_limit = String(header.neighborLimit);
    query.node_limit = String(header.neighborLimit + 1);
  }
  return query;
}

export const branchKey = (root, digest) => `b:${root}:${digest}`;

export function initialState() {
  return freezeDeep({search: null, next: 1, command: null, commandError: null, filters: {}, targets: {}, order: [], selection: null,
    geometry: {}, dragged: {}, drag: null, camera: DEFAULT_CAMERA, layout: 'relationship', withheld: null, replay: null, replayResult: null,
    listPage: 0, shown: false, barred: {entities: {}, relationships: {}}});
}

function target(key, root, rootValue, query) {
  return {key, root, rootValue, query, generation: 0, pages: [], cursor: null, pending: null, failed: null, restart: null, bound: false,
    status: null, info: null};
}

// Visible items ---------------------------------------------------------------------------------------------------------------

/** Every visible item (R1): `{entities, relationships}` as Maps from ID to governed value, `seedIds` (visible seed entity IDs), `roots`
 * (the open branch roots that are visible) and `held` (every held entity and relationship ID, visible or not). While F9 holds nothing
 * is visible. */
export function visible(state) {
  const entityValues = new Map(), relationshipValues = new Map();
  const memberEntities = new Set(), memberRelationships = new Set(), seedMembers = new Set();
  const take = (key, page) => {
    for (const [id, value] of Object.entries(page.entities)) if (!entityValues.has(id)) entityValues.set(id, value);
    for (const [id, value] of Object.entries(page.relationships)) if (!relationshipValues.has(id)) relationshipValues.set(id, value);
    for (const id of page.members.entities) { memberEntities.add(id); if (key === SEED) seedMembers.add(id); }
    for (const id of page.members.relationships) memberRelationships.add(id);
  };
  const keys = [SEED, ...state.order].filter(key => state.targets[key]);
  for (const key of keys) for (const page of state.targets[key].pages) take(key, page);
  const roots = state.order.map(key => state.targets[key]).filter(Boolean);
  for (const branch of roots) {
    memberEntities.add(branch.root);
    if (branch.rootValue !== null && !entityValues.has(branch.root)) entityValues.set(branch.root, branch.rootValue);
  }
  const held = {entities: memberEntities, relationships: memberRelationships};
  const entities = new Map(), relationships = new Map();
  if (state.withheld === null) {
    for (const id of [...memberEntities].sort()) if (entityValues.has(id)) entities.set(id, entityValues.get(id));
    for (const id of [...memberRelationships].sort()) {
      const value = relationshipValues.get(id);
      if (value !== undefined && plain(value) && entities.has(value.source) && entities.has(value.target)) relationships.set(id, value);
    }
  }
  return {entities, relationships, seedIds: [...seedMembers].filter(id => entities.has(id)),
    roots: roots.map(branch => branch.root).filter(id => entities.has(id)), held};
}

export const selectionTarget = selection => `${selection.kind === 'relationship' ? 'r' : 'e'}:${selection.id}`;

// Offers (R13) ----------------------------------------------------------------------------------------------------------------

const pair = (control, target = null) => Object.freeze({control, target});

/** The frozen list of offered pairs `{control, target}` (R13); the screen enables a control for a target only when it is here. */
export function offers(state) {
  const result = [];
  if (state.withheld !== null) {
    if (state.search) for (const control of CAMERA_CONTROLS) result.push(pair(control));
    return Object.freeze(result);
  }
  result.push(pair('newSearch'));
  if (!state.search) return Object.freeze(result);
  for (const control of [...CAMERA_CONTROLS, 'layoutMode', 'listPage', 'filters']) result.push(pair(control));
  const view = visible(state);
  const replaying = state.replay !== null;
  if (view.entities.size) { result.push(pair('relayout'), pair('resetPositions')); }
  for (const id of view.entities.keys()) {
    result.push(pair('select', `e:${id}`), pair('drag', id), pair(state.geometry[id]?.pinned ? 'unpin' : 'pin', id));
    const open = state.order.some(key => state.targets[key].root === id);
    if (!open && !replaying && state.order.length < BOUNDS.branches && state.search.header) result.push(pair('expand', id));
  }
  for (const id of view.relationships.keys()) result.push(pair('select', `r:${id}`));
  if (state.selection) result.push(pair('clearSelection'));
  for (const key of [SEED, ...state.order]) {
    const item = state.targets[key];
    if (!item) continue;
    if (key !== SEED) result.push(pair('collapse', key));
    if (replaying || item.pending) continue;
    if (item.failed) result.push(pair(item.failed.retry, key));
    else if (item.restart) result.push(pair('reload', key));
    else if (item.cursor && !pageBound(item)) result.push(pair('loadMore', key));
  }
  return Object.freeze(result);
}

/** A target whose next page the client bounds stop (R12): a cut of a held set, or a cursor at the page bound. */
const pageBound = item => item.bound || (item.cursor !== null && item.pages.length >= BOUNDS.pages);

/** The client bounds that stop an offer now (R12, S18-GF2): `branches` when the open branches are at their bound (no `expand`), and
 * `targets`, the keys of the targets whose next page is stopped (no `loadMore`). The screen shows `graph.notice.clientBound` for each.
 * The list page bound stops no offer. */
export function clientBoundNotices(state) {
  return {branches: state.order.length >= BOUNDS.branches,
    targets: [SEED, ...state.order].filter(key => state.targets[key] && pageBound(state.targets[key]))};
}

export function offered(state, control, targetKey = null) {
  return offers(state).some(item => item.control === control && item.target === targetKey);
}

const NOT_A_CONTROL = Symbol('not a control');

// The control target of a reducer event, or NOT_A_CONTROL. A control event without its target gives undefined, which no offered pair
// holds, so the event changes nothing (S18-GF7).
function controlTarget(event) {
  switch (event.type) {
    case 'expand': case 'pin': case 'unpin': case 'drag': return event.id;
    case 'collapse': case 'loadMore': case 'retry': case 'reload': return event.target;
    case 'select': return event.kind && event.id ? `${event.kind === 'relationship' ? 'r' : 'e'}:${event.id}` : undefined;
    case 'newSearch': case 'clearSelection': case 'pan': case 'zoom': case 'fit': case 'resetCamera': case 'relayout':
    case 'resetPositions': case 'layoutMode': case 'filters': case 'listPage': return null;
    default: return NOT_A_CONTROL;
  }
}

// Reducer ---------------------------------------------------------------------------------------------------------------------

/** Apply one event. An event for a control pair that `offers` does not hold changes nothing and returns no effect (R13). */
export function reduce(state, event) {
  if (!plain(event) || typeof event.type !== 'string' || !EVENTS.includes(event.type)) return {state, effects: []};
  const pairTarget = controlTarget(event);
  // No offered pair has an undefined target, so a control event without its target changes nothing (S18-GF7).
  if (pairTarget === undefined) return {state, effects: []};
  if (pairTarget !== NOT_A_CONTROL && !offers(state).some(item => item.control === event.type && item.target === pairTarget)) return {state, effects: []};
  const draft = {...state, targets: {...state.targets}};
  const effects = [];
  const before = visible(state);
  HANDLERS[event.type](draft, event, effects);
  normalize(draft, before, effects);
  if (!effects.length && unchanged(state, draft)) return {state, effects: []};
  return {state: freezeDeep(draft), effects: Object.freeze(effects.map(freezeDeep))};
}

/** True when a handler changed no fact: the old state object stays, so "changes nothing" is identity (R6, R11, R13). */
function unchanged(state, draft) {
  const keys = Object.keys(draft);
  if (keys.length !== Object.keys(state).length) return false;
  for (const key of keys) {
    if (key === 'targets') {
      const names = Object.keys(draft.targets);
      if (names.length !== Object.keys(state.targets).length || names.some(name => draft.targets[name] !== state.targets[name])) return false;
    } else if (draft[key] !== state[key]) return false;
  }
  return true;
}

function token(draft) { const value = draft.next; draft.next += 1; return value; }

/** End the pending read of a target (R6, S18-GF11). A superseded page read is not aborted: it finishes, and its answer applies only
 * removals. A replay read, and every read of a search that ends (`end`: `open` of another search, `popstate` with no search,
 * `close`), gets an `abort` effect. */
function abortTarget(draft, key, effects, {end = false} = {}) {
  const item = draft.targets[key];
  if (!item?.pending) return;
  if (end || item.pending.mode === 'replay') effects.push({type: 'abort', token: item.pending.token});
  draft.targets[key] = {...item, pending: null};
}

function abortAll(draft, effects, {header = true, end = false} = {}) {
  for (const key of Object.keys(draft.targets)) abortTarget(draft, key, effects, {end});
  if (header && draft.search?.headerToken) { effects.push({type: 'abort', token: draft.search.headerToken}); draft.search = {...draft.search, headerToken: null}; }
}

function pageRead(draft, key, mode, cursor, effects, {announce = true} = {}) {
  const item = draft.targets[key];
  const sent = token(draft);
  const query = {...(item.root ? {root: item.root, ...item.query} : {}), generation: String(item.generation)};
  if (cursor) query.cursor = cursor;
  if (draft.search.header?.synthetic) query.synthetic = 'true';
  draft.targets[key] = {...item, pending: {token: sent, cursor, mode}};
  effects.push({type: 'read', kind: 'page', token: sent, target: key, search: draft.search.id, query});
  if (announce) effects.push({type: 'announce', key: 'graph.announce.loading', target: key});
}

function headerRead(draft, effects) {
  const sent = token(draft);
  draft.search = {...draft.search, headerToken: sent, headerFailed: null};
  effects.push({type: 'read', kind: 'header', token: sent, search: draft.search.id});
}

function openSearch(draft, id, effects) {
  abortAll(draft, effects, {end: true});
  if (draft.command) { effects.push({type: 'abort', token: draft.command.token}); draft.command = null; }
  Object.assign(draft, {search: {id, header: null, headerToken: null, headerFailed: null, headerUnreadable: false}, targets: {[SEED]: target(SEED, null, null, {})},
    order: [], selection: null, geometry: {}, dragged: {}, drag: null, camera: DEFAULT_CAMERA, withheld: null, replay: null,
    replayResult: null, listPage: 0, commandError: null, shown: false, barred: {entities: {}, relationships: {}}});
  headerRead(draft, effects);
}

/** The removal of R9: each ID leaves every membership and every governed value at once. */
function removeIds(draft, entityIds, relationshipIds) {
  const entities = new Set(entityIds), relationships = new Set(relationshipIds);
  if (!entities.size && !relationships.size) return;
  for (const [key, item] of Object.entries(draft.targets)) {
    draft.targets[key] = {...item, rootValue: entities.has(item.root) ? null : item.rootValue, pages: item.pages.map(page => ({
      ...page,
      entities: Object.fromEntries(Object.entries(page.entities).filter(([id]) => !entities.has(id))),
      relationships: Object.fromEntries(Object.entries(page.relationships).filter(([id]) => !relationships.has(id))),
      members: {entities: page.members.entities.filter(id => !entities.has(id)),
        relationships: page.members.relationships.filter(id => !relationships.has(id))}}))};
  }
}

/** R9 (S18-R1-C2): the barrier of a policy removal. Each removed ID maps to the request counter at the removal, so each read with a
 * lower token was sent before it. */
function bar(draft, entityIds, relationshipIds) {
  const at = ids => Object.fromEntries(ids.map(id => [id, draft.next]));
  draft.barred = {entities: {...draft.barred.entities, ...at(entityIds)}, relationships: {...draft.barred.relationships, ...at(relationshipIds)}};
}

/** The page parts without each ID that a policy removal barred after the read `sent` of the page was sent (R9, S18-R1-C2): such a
 * page was answered before the removal, so it cannot add a removed ID to any target. A relationship of the page with a barred end
 * leaves with it. Its other items apply. */
function withoutBarred(draft, parts, sent) {
  const entity = id => (draft.barred.entities[id] ?? 0) > sent;
  const ends = id => [parts.relationships[id]?.source, parts.relationships[id]?.target].some(end => typeof end === 'string' && entity(end));
  const relationship = id => (draft.barred.relationships[id] ?? 0) > sent || ends(id);
  const keep = (map, test) => Object.fromEntries(Object.entries(map).filter(([id]) => !test(id)));
  return {...parts, entities: keep(parts.entities, entity), relationships: keep(parts.relationships, relationship),
    members: {entities: parts.members.entities.filter(id => !entity(id)), relationships: parts.members.relationships.filter(id => !relationship(id))}};
}

const idList = (value, pattern = ITEM_ID) => (Array.isArray(value) ? value.filter(id => typeof id === 'string' && pattern.test(id)) : []);

/** The page parts that the reducer applies, or null when the page cannot be read (E35). */
function pageParts(data, item) {
  if (!Array.isArray(data.nodes) || !Array.isArray(data.relationships)) return null;
  const entities = {}, relationships = {};
  for (const node of data.nodes) if (plain(node) && typeof node.entity_id === 'string' && ITEM_ID.test(node.entity_id)) entities[node.entity_id] = node;
  for (const edge of data.relationships) {
    if (plain(edge) && typeof edge.relationship_id === 'string' && RELATIONSHIP_ID.test(edge.relationship_id)) relationships[edge.relationship_id] = edge;
  }
  let members;
  if (item.root === null) members = {entities: Object.keys(entities), relationships: []};
  else {
    const membership = plain(data.memberships) && typeof data.branch_id === 'string' ? data.memberships[data.branch_id] : undefined;
    if (!plain(membership) || !Array.isArray(membership.entity_ids) || !Array.isArray(membership.relationship_ids)) return null;
    members = {entities: idList(membership.entity_ids), relationships: idList(membership.relationship_ids, RELATIONSHIP_ID)};
  }
  const info = {cursor: typeof data.cursor === 'string' ? data.cursor : null, data};
  return {entities, relationships, members, info};
}

/** Admit a page under the client bounds (R12): entities in page order up to the entity bound, then relationships in page order whose
 * two endpoints are held, up to the relationship bound. Returns the admitted page and whether something was cut. */
function admit(draft, key, parts, replacing) {
  const heldEntities = new Set(), heldRelationships = new Set();
  for (const [other, item] of Object.entries(draft.targets)) {
    if (other === key && replacing) continue;
    if (item.root) heldEntities.add(item.root);
    for (const page of item.pages) { page.members.entities.forEach(id => heldEntities.add(id)); page.members.relationships.forEach(id => heldRelationships.add(id)); }
  }
  if (replacing && draft.targets[key].root) heldEntities.add(draft.targets[key].root);
  let cut = false;
  const entities = [];
  for (const id of parts.members.entities) {
    if (heldEntities.has(id)) { entities.push(id); continue; }
    if (heldEntities.size >= BOUNDS.entities) { cut = true; continue; }
    heldEntities.add(id); entities.push(id);
  }
  const endpoints = id => parts.relationships[id] ?? Object.values(draft.targets).flatMap(item => item.pages).find(page => page.relationships[id])?.relationships[id];
  const relationships = [];
  for (const id of parts.members.relationships) {
    const value = endpoints(id);
    if (!plain(value) || !heldEntities.has(value.source) || !heldEntities.has(value.target)) { cut = true; continue; }
    if (heldRelationships.has(id)) { relationships.push(id); continue; }
    if (heldRelationships.size >= BOUNDS.relationships) { cut = true; continue; }
    heldRelationships.add(id); relationships.push(id);
  }
  const keepEntities = new Set(entities), keepRelationships = new Set(relationships);
  return {cut, page: {entities: Object.fromEntries(Object.entries(parts.entities).filter(([id]) => keepEntities.has(id))),
    relationships: Object.fromEntries(Object.entries(parts.relationships).filter(([id]) => keepRelationships.has(id))),
    members: {entities, relationships}, info: parts.info}};
}

// R8 (S18-G16, S18-R1-C7): Retry for the retry kind `same-read`, else Reload; the code does not change it, also not `not_found` (E111).
const errorRetry = envelope => (envelope?.error?.retry_kind === RETRY.SAME_READ ? 'retry' : 'reload');

/** F4 (R8): the target keeps every member; `retry` later sends the same cursor (null replaces the membership, a cursor appends). */
function fail(draft, key, request, failure, effects) {
  const item = draft.targets[key];
  draft.targets[key] = {...item, pending: null, failed: {retry: failure.retry, code: failure.code, cursor: request.cursor ?? null}};
  effects.push({type: 'announce', key: 'graph.announce.failed', target: key});
}

/** A withheld page or a `stored_state_unreadable` page of this search: it has no echo, and it can only fail its target, so the token
 * of the pending read is sufficient (R6 compares the echo only of a page that can add an item). */
function failureOnly(draft, envelope) {
  if (!plain(envelope)) return false;
  if (envelope.content_state === 'withheld') return true;
  return plain(envelope.data) && envelope.data.status === 'stored_state_unreadable' && envelope.data.search_id === draft.search?.id;
}

/** AC7 (S18-R2-C1): an ordinary page (not a replay page) that applies gives its envelope to the freshness view of the screen, which can
 * only make the lease shorter; a `withheld` envelope there starts F9 (E63). A replay page goes to the replay envelope (R10). */
function lease(key, request, envelope, effects) {
  if (request.mode !== 'replay') effects.push({type: 'lease', target: key, envelope});
}

/** A response for the pending read of `key` that `responseFor` matched; returns the outcome for the replay. */
function applyPage(draft, key, request, envelope, effects) {
  if (!envelope || envelope.kind === 'error') {
    fail(draft, key, request, {retry: envelope ? errorRetry(envelope) : 'retry', code: envelope?.error?.code ?? null}, effects);
    return {failed: envelope ?? null};
  }
  if (envelope.content_state === 'withheld') {
    fail(draft, key, request, {retry: 'retry', code: 'withheld'}, effects);
    lease(key, request, envelope, effects);
    return {failed: envelope};
  }
  const data = envelope.data;
  if (data.status === 'stored_state_unreadable' || !PAGE_STATUSES.includes(data.status)) {
    fail(draft, key, request, {retry: 'retry', code: data.status === 'stored_state_unreadable' ? data.status : 'page_unreadable'}, effects);
    return {failed: envelope};
  }
  const item = draft.targets[key];
  if (data.status === 'restart_required' || data.status === 'root_unavailable') {
    const unavailable = plain(data.unavailable_ids) ? data.unavailable_ids : {};
    const entities = data.status === 'root_unavailable' ? [item.root] : idList(unavailable.entity_ids);
    const relationships = data.status === 'root_unavailable' ? [] : idList(unavailable.relationship_ids, RELATIONSHIP_ID);
    removeIds(draft, entities, relationships);
    bar(draft, entities, relationships);
    const current = draft.targets[key];
    draft.targets[key] = {...current, pending: null, generation: current.generation + 1, restart: {entities, relationships}, cursor: null,
      status: data.status, info: {cursor: null, data}};
    effects.push({type: 'announce', key: 'graph.announce.removed', target: key, count: entities.length + relationships.length});
    effects.push({type: 'focus', to: 'canvas'});
    lease(key, request, envelope, effects);
    return {ended: true};
  }
  const read = pageParts(data, item);
  if (!read) {
    fail(draft, key, request, {retry: 'retry', code: 'branch_unreadable'}, effects);
    return {failed: envelope};
  }
  // A replay page keeps the token of its read; the barriers apply when the replay commits it (`replaceWithReplay`).
  if (request.mode === 'replay') return {page: {...read, token: request.token}};
  const parts = withoutBarred(draft, read, request.token);
  const replacing = !request.cursor;
  const admitted = admit(draft, key, parts, replacing);
  const pages = replacing ? [admitted.page] : [...item.pages, admitted.page];
  const ended = {pending: null, pages, cursor: parts.info.cursor, status: data.status, info: parts.info, bound: item.bound || admitted.cut};
  if (request.mode === 'retry' || request.mode === 'reload') Object.assign(ended, {failed: null, restart: null});
  draft.targets[key] = {...item, ...ended};
  const added = Object.keys(admitted.page.entities).length, linked = Object.keys(admitted.page.relationships).length;
  if (added || linked) effects.push({type: 'announce', key: 'graph.announce.added', target: key, entities: added, relationships: linked});
  if (request.mode === 'retry') effects.push({type: 'announce', key: 'graph.announce.retried', target: key});
  if (parts.info.cursor) effects.push({type: 'announce', key: 'graph.announce.truncated', target: key});
  if (admitted.cut) effects.push({type: 'announce', key: 'graph.notice.clientBound', target: key});
  lease(key, request, envelope, effects);
  return {ended: true};
}

/** The governed envelope of an ended replay (R10): the earliest `checked_at` and `display_valid_until` and one frontier entry for each
 * applied page; a failed replay gives the failing envelope (an error or `withheld`), or a synthesized error for a lost read. */
function replayEnvelope(replay) {
  if (replay.failures.length) return replay.failures[0].envelope ?? {kind: 'error', error: {code: null, retry_kind: RETRY.SAME_READ}};
  const metas = replay.metas;
  if (!metas.length) return {kind: 'read', content_state: 'source_free', data: {}, frontier: null, checked_at: null, display_valid_until: null};
  const earliest = field => metas.map(meta => meta[field]).sort((a, b) => Date.parse(a) - Date.parse(b))[0];
  return {kind: 'read', content_state: 'governed', data: {}, checked_at: earliest('checked_at'), display_valid_until: earliest('display_valid_until'),
    frontier: Object.fromEntries(metas.map(meta => [meta.key, meta.frontier]))};
}

/** Replace the membership of a target with the pages that the replay read for it, admitted under the client bounds (R10, R12). */
function replaceWithReplay(draft, key, pages, effects) {
  let admittedPages = [], cut = false;
  draft.targets[key] = {...draft.targets[key], pages: []};
  for (const page of pages) {
    const admitted = admit(draft, key, withoutBarred(draft, page, page.token), false);
    admittedPages = [...admittedPages, admitted.page];
    draft.targets[key] = {...draft.targets[key], pages: admittedPages};
    cut = cut || admitted.cut;
  }
  draft.targets[key] = {...draft.targets[key], bound: cut};
  if (cut) effects.push({type: 'announce', key: 'graph.notice.clientBound', target: key});
}

/** The replay envelope entry of an applied page (R10): the key is `<target>:<page index>`, and the index is the number of pages that the
 * replay applied for that target before the page. */
function replayMeta(key, index, envelope) {
  return {key: `${key}:${index}`, target: key, checked_at: envelope.checked_at, display_valid_until: envelope.display_valid_until, frontier: envelope.frontier};
}

function replayStep(draft, key, request, envelope, effects) {
  const replay = draft.replay;
  const entry = replay.targets[key];
  const outcome = applyPage(draft, key, request, envelope, effects);
  if (outcome.failed !== undefined) {
    draft.replay = {...replay, failures: [...replay.failures, {target: key, envelope: outcome.failed}], targets: {...replay.targets, [key]: {...entry, done: true}}};
  } else if (outcome.page) {
    const pages = [...entry.pages, outcome.page];
    const metas = [...replay.metas, replayMeta(key, pages.length - 1, envelope)];
    if (pages.length < entry.need && outcome.page.info.cursor) {
      draft.replay = {...replay, metas, targets: {...replay.targets, [key]: {...entry, pages}}};
      pageRead(draft, key, 'replay', outcome.page.info.cursor, effects, {announce: false});
      return;
    }
    replaceWithReplay(draft, key, pages, effects);
    const last = pages[pages.length - 1];
    draft.targets[key] = {...draft.targets[key], pending: null, cursor: last.info.cursor, status: last.info.data.status, info: last.info};
    draft.replay = {...replay, metas, targets: {...replay.targets, [key]: {...entry, pages, done: true}}};
  } else {
    // A policy page ended the target (R9, S18-GF1): its membership is the pages that this replay applied for it before the policy
    // page, then the removals of R9 apply again, so an item that no replayed membership holds leaves the screen.
    // Its metadata is in the replay envelope like the metadata of each other applied page (S18-G14, S18-R3-C1).
    const removed = draft.targets[key].restart;
    replaceWithReplay(draft, key, entry.pages, effects);
    removeIds(draft, removed.entities, removed.relationships);
    draft.replay = {...replay, metas: [...replay.metas, replayMeta(key, entry.pages.length, envelope)], targets: {...replay.targets, [key]: {...entry, done: true}}};
  }
  finishReplay(draft, effects);
}

/** R10 (S18-R1-C1): the replay entries of the targets `keys`, which `collapse` removed or `filters` replaced, leave the replay with no
 * pages, no failure and no F4 effect, and the replay ends when every remaining entry has ended. `shown` is the visible set before the
 * event: the IDs that the event removed leave the replay's own `before` set, so the replay announcement counts only replay changes. */
function leaveReplay(draft, keys, shown, effects) {
  const replay = draft.replay;
  if (!replay || !keys.some(key => replay.targets[key])) return;
  const gone = new Set(keys);
  const now = visible(draft);
  const kept = (ids, map, was) => ids.filter(id => map.has(id) || !was.has(id));
  draft.replay = {...replay, targets: Object.fromEntries(Object.entries(replay.targets).filter(([key]) => !gone.has(key))),
    metas: replay.metas.filter(meta => !gone.has(meta.target)), failures: replay.failures.filter(failure => !gone.has(failure.target)),
    before: {entities: kept(replay.before.entities, now.entities, shown.entities),
      relationships: kept(replay.before.relationships, now.relationships, shown.relationships)}};
  finishReplay(draft, effects);
}

function finishReplay(draft, effects) {
  const replay = draft.replay;
  if (!replay || Object.values(replay.targets).some(entry => !entry.done)) return;
  const envelope = replayEnvelope(replay);
  draft.replay = null;
  draft.replayResult = {ok: !replay.failures.length, envelope};
  if (replay.failures.length) return;
  // R8, R10 (S18-GF15): a replay with no failed page ends the F4 of each target that it read (also the F4 of the failed first seed
  // read, S18-GF4); a target that a policy page ended keeps F3. A failed replay ends no F4.
  for (const key of Object.keys(replay.targets)) if (draft.targets[key]?.failed) draft.targets[key] = {...draft.targets[key], failed: null};
  draft.withheld = null;
  draft.shown = true;
  // A policy removal cleared the value of a root; a page read after the removal that holds the root gives it again (R1, R9).
  const values = visible(draft).entities;
  for (const key of draft.order) {
    const branch = draft.targets[key];
    if (branch.rootValue === null && values.has(branch.root)) draft.targets[key] = {...branch, rootValue: values.get(branch.root)};
  }
  // S18-G37: announce a replay only when it changes the visible ID set, with its net added and removed counts.
  const now = visible(draft);
  const was = {entities: new Set(replay.before.entities), relationships: new Set(replay.before.relationships)};
  const added = [...now.entities.keys()].filter(id => !was.entities.has(id)).length + [...now.relationships.keys()].filter(id => !was.relationships.has(id)).length;
  const removed = replay.before.entities.filter(id => !now.entities.has(id)).length + replay.before.relationships.filter(id => !now.relationships.has(id)).length;
  if (added || removed) effects.push({type: 'announce', key: 'graph.announce.replay', added, removed});
  if (removed) effects.push({type: 'focus', to: 'canvas'});
}

const HANDLERS = {
  open(draft, event, effects) {
    if (typeof event.search !== 'string' || !UUID.test(event.search) || draft.search?.id === event.search) return;
    openSearch(draft, event.search, effects);
  },
  newSearch(draft, event, effects) {
    if (draft.command || !plain(event.payload)) return;
    const sent = token(draft);
    draft.command = {token: sent};
    draft.commandError = null;
    effects.push({type: 'read', kind: 'command', token: sent, payload: event.payload});
  },
  searchResult(draft, event, effects) {
    if (!draft.command || event.token !== draft.command.token) return;
    draft.command = null;
    const envelope = event.envelope;
    if (envelope?.kind === 'error' || !plain(envelope?.data) || typeof envelope.data.search_id !== 'string' || !UUID.test(envelope.data.search_id)) {
      draft.commandError = {code: envelope?.error?.code ?? null, reason: envelope?.error?.reason ?? null, retryKind: envelope?.error?.retry_kind ?? null};
      return;
    }
    const id = envelope.data.search_id;
    if (draft.search?.id !== id) openSearch(draft, id, effects);
    effects.push({type: 'history', search: id, select: null, push: true});
  },
  header(draft, event, effects) {
    if (!draft.search || event.token !== draft.search.headerToken) return;
    const envelope = event.envelope, data = envelope?.data;
    if (!envelope || envelope.kind === 'error' || !plain(data) || data.search_id !== draft.search.id) {
      draft.search = {...draft.search, headerToken: null, headerFailed: {retry: envelope ? errorRetry(envelope) : 'retry', code: envelope?.error?.code ?? null}};
      draft.targets[SEED] = {...draft.targets[SEED], failed: {retry: envelope ? errorRetry(envelope) : 'retry', code: envelope?.error?.code ?? null, cursor: null}};
      effects.push({type: 'announce', key: 'graph.announce.failed', target: SEED});
      return;
    }
    if (data.status !== 'ok' || !plain(data.scope) || typeof data.include_synthetic !== 'boolean') {
      draft.search = {...draft.search, headerToken: null, headerUnreadable: true, data};
      draft.targets[SEED] = {...draft.targets[SEED], failed: {retry: 'reload', code: 'stored_state_unreadable', cursor: null}};
      return;
    }
    const neighborLimit = Number.isSafeInteger(data.scope.neighbor_limit) ? data.scope.neighbor_limit : null;
    draft.search = {...draft.search, headerToken: null, headerFailed: null, header: {synthetic: data.include_synthetic, neighborLimit}, data};
    draft.targets[SEED] = {...draft.targets[SEED], failed: null};
  },
  expand(draft, event, effects) {
    const view = visible(draft);
    const query = traversalQuery(draft.filters, draft.search.header);
    const key = branchKey(event.id, filterDigest(query));
    draft.targets[key] = target(key, event.id, view.entities.get(event.id) ?? null, query);
    draft.order = [...draft.order, key];
    pageRead(draft, key, 'first', null, effects);
  },
  collapse(draft, event, effects) {
    const shown = visible(draft);
    abortTarget(draft, event.target, effects);
    draft.targets = without(draft.targets, event.target);
    draft.order = draft.order.filter(key => key !== event.target);
    leaveReplay(draft, [event.target], shown, effects);
    effects.push({type: 'announce', key: 'graph.announce.collapsed', target: event.target}, {type: 'focus', to: 'canvas'});
  },
  loadMore(draft, event, effects) {
    pageRead(draft, event.target, 'more', draft.targets[event.target].cursor, effects);
  },
  retry(draft, event, effects) {
    if (event.target === SEED && !draft.search.header) { headerRead(draft, effects); return; }
    // R8 (S18-GF4): before F11 the seed comes back only through the replay, so the freshness view gets its lease.
    if (event.target === SEED && !draft.shown) { HANDLERS.revalidate(draft, event, effects); return; }
    pageRead(draft, event.target, 'retry', draft.targets[event.target].failed.cursor, effects);
  },
  reload(draft, event, effects) {
    if (event.target === SEED && !draft.search.header) { headerRead(draft, effects); return; }
    if (event.target === SEED && !draft.shown) { HANDLERS.revalidate(draft, event, effects); return; }
    pageRead(draft, event.target, 'reload', null, effects);
  },
  response(draft, event, effects) {
    const key = Object.keys(draft.targets).find(name => draft.targets[name].pending?.token === event.token);
    const envelope = event.envelope;
    const data = envelope?.data;
    if (key === undefined || (envelope?.kind !== 'error' && !failureOnly(draft, envelope) && !matches(draft, key, data))) {
      // R6: a superseded or mismatched page never merges; a late `restart_required` page of this search only removes (S18-G12).
      if (envelope?.kind !== 'error' && plain(data) && data.status === 'restart_required' && data.search_id === draft.search?.id
          && plain(data.unavailable_ids)) {
        const entities = idList(data.unavailable_ids.entity_ids), relationships = idList(data.unavailable_ids.relationship_ids, RELATIONSHIP_ID);
        removeIds(draft, entities, relationships);
        bar(draft, entities, relationships);
        if (entities.length || relationships.length) effects.push({type: 'announce', key: 'graph.announce.removed', count: entities.length + relationships.length},
          {type: 'focus', to: 'canvas'});
      }
      return;
    }
    const request = draft.targets[key].pending;
    if (request.mode === 'replay') replayStep(draft, key, request, envelope, effects);
    else applyPage(draft, key, request, envelope, effects);
  },
  lost(draft, event, effects) {
    if (draft.command?.token === event.token) { draft.command = null; draft.commandError = {code: null, reason: null, retryKind: RETRY.SAME_READ}; return; }
    if (draft.search?.headerToken === event.token) { HANDLERS.header(draft, {token: event.token, envelope: null}, effects); return; }
    const key = Object.keys(draft.targets).find(name => draft.targets[name].pending?.token === event.token);
    if (key === undefined) return;
    const request = draft.targets[key].pending;
    if (request.mode === 'replay') replayStep(draft, key, request, null, effects);
    else applyPage(draft, key, request, null, effects);
  },
  filters(draft, event, effects) {
    if (!plain(event.filters)) return;
    const shown = visible(draft);
    draft.filters = event.filters;
    const query = traversalQuery(draft.filters, draft.search.header);
    const order = [];
    for (const old of draft.order) {
      abortTarget(draft, old, effects);
      const item = draft.targets[old];
      const key = branchKey(item.root, filterDigest(query));
      draft.targets = without(draft.targets, old);
      draft.targets[key] = {...target(key, item.root, item.rootValue, query), generation: item.generation + 1};
      order.push(key);
    }
    const replaced = draft.order;
    draft.order = order;
    for (const key of order) pageRead(draft, key, 'first', null, effects);
    // R15: the new first-page reads are ordinary branch reads; the replay entries of the old keys leave the replay (S18-R1-C1).
    leaveReplay(draft, replaced, shown, effects);
  },
  revalidate(draft, event, effects) {
    if (!draft.search?.header || draft.replay !== null) return;
    const shown = visible(draft);
    const replay = {targets: {}, metas: [], failures: [], before: {entities: [...shown.entities.keys()], relationships: [...shown.relationships.keys()]}};
    for (const key of [SEED, ...draft.order]) {
      abortTarget(draft, key, effects);
      const item = draft.targets[key];
      draft.targets[key] = {...item, generation: item.generation + 1};
      replay.targets[key] = {need: Math.min(BOUNDS.pages, Math.max(1, item.pages.length)), pages: [], done: false};
    }
    draft.replay = replay;
    draft.replayResult = null;
    for (const key of [SEED, ...draft.order]) pageRead(draft, key, 'replay', null, effects, {announce: false});
  },
  withhold(draft, event, effects) {
    if (!draft.search) return;
    const reason = typeof event.reason === 'string' ? event.reason : 'invalid_metadata';
    if (draft.replay) {
      for (const key of Object.keys(draft.replay.targets)) {
        if (!draft.replay.targets[key].done) {
          abortTarget(draft, key, effects);
          draft.replay = {...draft.replay, failures: [...draft.replay.failures, {target: key, envelope: {kind: 'read', content_state: 'withheld', data: {}}}],
            targets: {...draft.replay.targets, [key]: {...draft.replay.targets[key], done: true}}};
        }
      }
      finishReplay(draft, effects);
    }
    abortAll(draft, effects, {header: false});
    for (const [key, item] of Object.entries(draft.targets)) {
      // S18-R2-C2 (Answerer): the branch root value stays in screen memory, hidden while F9 holds (`visible` shows nothing); a replay with
      // no failed page shows it again, and a policy page that removes the root ID removes it (`removeIds`).
      draft.targets[key] = {...item, info: null, pages: item.pages.map(page => ({...page, entities: {}, relationships: {}, info: {cursor: page.info.cursor, data: null}}))};
    }
    // R8, R9 (S18-GF4): before F11 no lease held values; the failed first seed read stays the error state F4, and F9 does not start.
    if (!draft.shown) {
      const seed = draft.targets[SEED];
      if (seed && !seed.failed) {
        draft.targets[SEED] = {...seed, failed: {retry: 'retry', code: reason === 'withheld' ? 'withheld' : null, cursor: null}};
        effects.push({type: 'announce', key: 'graph.announce.failed', target: SEED});
      }
      return;
    }
    const announce = draft.withheld === null;
    draft.withheld = reason;
    if (announce) effects.push({type: 'announce', key: 'graph.announce.withheld', reason}, {type: 'focus', to: 'canvas'});
  },
  select(draft, event, effects) {
    const selection = {kind: event.kind, id: event.id};
    if (draft.selection && draft.selection.kind === selection.kind && draft.selection.id === selection.id) return;
    draft.selection = selection;
    effects.push({type: 'history', search: draft.search.id, select: selectionTarget(selection), push: true});
  },
  clearSelection(draft, event, effects) {
    draft.selection = null;
    effects.push({type: 'history', search: draft.search.id, select: null, push: true});
  },
  popstate(draft, event, effects) {
    if (draft.command) { effects.push({type: 'abort', token: draft.command.token}); draft.command = null; }
    if (typeof event.search !== 'string' || !UUID.test(event.search)) {
      // AC2 History (S18-GF13): Back to a URL with no search closes the open search and its reads; the screen shows the empty form.
      if (draft.search) {
        abortAll(draft, effects, {end: true});
        Object.assign(draft, initialState(), {next: draft.next});
      }
      return;
    }
    if (draft.search?.id !== event.search) openSearch(draft, event.search, effects);
    if (!draft.search) return;
    const selection = event.selection;
    draft.selection = plain(selection) && ((selection.kind === 'entity' && ITEM_ID.test(selection.id ?? ''))
      || (selection.kind === 'relationship' && RELATIONSHIP_ID.test(selection.id ?? '')))
      ? {kind: selection.kind, id: selection.id} : null;
  },
  pin(draft, event) {
    draft.geometry = {...draft.geometry, [event.id]: geometryRecord({...draft.geometry[event.id], pinned: true})};
    draft.dragged = without(draft.dragged, event.id);
  },
  unpin(draft, event) {
    draft.geometry = {...draft.geometry, [event.id]: geometryRecord({...draft.geometry[event.id], pinned: false})};
  },
  drag(draft, event) {
    if (!Number.isFinite(event.x) || !Number.isFinite(event.y)) return;
    const record = draft.geometry[event.id];
    if (!draft.drag || draft.drag.id !== event.id) draft.drag = {...record};
    draft.geometry = {...draft.geometry, [event.id]: geometryRecord({...record, x: event.x, y: event.y})};
    if (event.end) {
      if (!record.pinned) draft.dragged = {...draft.dragged, [event.id]: true};
      draft.drag = null;
    }
  },
  dragCancel(draft) {
    if (!draft.drag) return;
    draft.geometry = {...draft.geometry, [draft.drag.id]: geometryRecord(draft.drag)};
    draft.drag = null;
  },
  pan(draft, event) { draft.camera = panCamera(draft.camera, event.dx, event.dy); },
  zoom(draft, event) { draft.camera = zoomCamera(draft.camera, event.factor, event.px, event.py); },
  fit(draft, event) { draft.camera = fitCamera(positions(draft), event.width, event.height); },
  resetCamera(draft) { draft.camera = DEFAULT_CAMERA; },
  relayout(draft) { place(draft, {all: true}); },
  resetPositions(draft, event) {
    draft.geometry = Object.fromEntries(Object.entries(draft.geometry).map(([id, record]) => [id, geometryRecord({...record, pinned: false})]));
    draft.dragged = {};
    place(draft, {all: true});
    draft.camera = fitCamera(positions(draft), event.width, event.height);
  },
  layoutMode(draft, event) {
    if (!LAYOUT_MODES.includes(event.mode) || event.mode === draft.layout) return;
    draft.layout = event.mode;
    place(draft, {all: true, keepDragged: true});
  },
  listPage(draft, event) { if (Number.isSafeInteger(event.page) && event.page >= 0) draft.listPage = event.page; },
  language() {},
  close(draft, event, effects) {
    abortAll(draft, effects, {end: true});
    if (draft.command) effects.push({type: 'abort', token: draft.command.token});
    Object.assign(draft, initialState(), {next: draft.next});
  },
};

function matches(draft, key, data) {
  const item = draft.targets[key];
  return plain(data) && data.search_id === draft.search?.id && (data.root_id ?? null) === item.root && data.generation === item.generation;
}

/** The geometry of the visible entities. */
export function positions(state) {
  const view = visible(state);
  return Object.fromEntries([...view.entities.keys()].filter(id => state.geometry[id]).map(id => [id, state.geometry[id]]));
}

/** Place entities without a record (or every unpinned one with `all`; `keepDragged` keeps the F7 positions) by the current layout. */
function place(draft, {all = false, keepDragged = false} = {}) {
  const view = visible(draft);
  if (!view.entities.size || (!all && [...view.entities.keys()].every(id => draft.geometry[id]))) return;
  const pins = Object.fromEntries(Object.values(draft.geometry).filter(record => record.pinned).map(record => [record.id, record]));
  const computed = layout(draft.layout, {entities: [...view.entities.keys()], relationships: [...view.relationships.values()],
    sources: [...view.seedIds, ...view.roots]}, pins);
  const geometry = {...draft.geometry};
  for (const [id, at] of Object.entries(computed)) {
    const record = geometry[id];
    if (record && (record.pinned || !all || (keepDragged && draft.dragged[id]))) continue;
    geometry[id] = geometryRecord({id, x: at.x, y: at.y, pinned: false});
  }
  draft.geometry = geometry;
  if (all && !keepDragged) draft.dragged = {};
}

/** After each event: place new visible entities, clamp the list page, announce an unavailable selection and a replay change. */
function normalize(draft, before, effects) {
  place(draft);
  const view = visible(draft);
  const total = view.entities.size + view.relationships.size;
  const last = Math.max(0, Math.ceil(total / BOUNDS.listPage) - 1);
  if (draft.listPage > last) draft.listPage = last;
  if (draft.selection && draft.withheld === null) {
    const shown = (draft.selection.kind === 'entity' ? view.entities : view.relationships).has(draft.selection.id);
    const was = (draft.selection.kind === 'entity' ? before.entities : before.relationships).has(draft.selection.id);
    if (was && !shown) effects.push({type: 'announce', key: 'graph.announce.unavailable'});
  }
}
