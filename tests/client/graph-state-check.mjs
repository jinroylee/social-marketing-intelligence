/** Model checker of the graph screen state model (S18 AC15): every order of the events of a budget, breadth first with subsumption.
 *
 * `check({module, profile, firstOnly})` explores the states that the reducer of `module` (default `graph-state.mjs`) reaches over a
 * model world and returns `{states, transitions, depth, exhausted, seconds, peakMemory, violations, paths, seen}`. `violations` maps the
 * text of a broken rule (its ID first, R1–R15) to its count; `paths` maps it to one shortest list of events.
 *
 * The world: a seed with one cursor (page 1: the entities A and B; page 2: S), two roots A and B whose branches share the entity n and
 * the relationship r (A–n, n–m and B–n, n–m), a root X = m on the hop-2 entity m of A, one Load more each (A page 2: k), a filter
 * change (`basis=observed`: the branches lose m and r), a withdrawal of n and of the root m (first pages then omit n, m and their
 * relationships; a read of the branch of m gives `root_unavailable`; a read with a cursor issued before it gives `restart_required` with
 * `unavailable_ids` [n, m]; a read sent before the withdrawal can also get the page of the world before it, S18-R1-C2), lost and late responses (each answer can arrive in any order, or be lost; a superseded page read is not
 * aborted, S18-GF11), a revalidation, a withhold, a popstate with and without a search, and a language change. The server echoes the request generation; a
 * generation is compared relative to the current value of its target, and request tokens are renumbered, so the state set is finite.
 *
 * In every reached state the checker compares `offers(state)` with `offerRule` (written from the AC5 text, R13) and fires each control
 * pair that is not offered, and each control event without its target (S18-GF7): the state must not change, no effect may come and no
 * exception may escape. Each transition is checked against the positive oracle of
 * each rule R1–R15 (see `ORACLES`). Run a profile by hand: `node tests/client/graph-state-check.mjs [--profile deep] [--state PATH]`.
 */
import {createHash} from 'node:crypto';
import {pathToFileURL} from 'node:url';

export const PROFILES = Object.freeze({
  default: {depth: 10, maxStates: 2_000_000},
  deep: {depth: 14, maxStates: 20_000_000},
});
// The largest number of each world or user event in one sequence; answers of reads are not counted against the budget, only the depth.
// Groups share one budget: `camera` (pan, zoom, fit, reset camera), `layout` (relayout, reset positions, layout mode), `geometry` (pin,
// drag, drag cancel) and `selection` (select, popstate). Clear selection and unpin have budgets of their own (`clear`, `unpinning`),
// because each needs a select or a pin first: inside a group of budget 1 they could never run. The deep profile doubles each group budget.
export const BUDGET = Object.freeze({expand: 3, collapse: 1, loadMore: 2, retry: 1, reload: 1, filters: 1, revalidate: 1, withhold: 1,
  withdraw: 1, selection: 1, clear: 1, geometry: 1, unpinning: 1, camera: 1, layout: 1, language: 1, lost: 1});
const GROUP = {pan: 'camera', zoom: 'camera', fit: 'camera', resetCamera: 'camera', relayout: 'layout', resetPositions: 'layout',
  layoutMode: 'layout', pin: 'geometry', unpin: 'unpinning', drag: 'geometry', dragCancel: 'geometry', select: 'selection',
  clearSelection: 'clear', popstate: 'selection'};
const DEEP = new Set(['selection', 'geometry', 'camera', 'layout', 'lost']);

const hex = name => createHash('sha256').update(`s18-check:${name}`).digest('hex');
export const ID = Object.freeze(Object.fromEntries(['A', 'B', 'S', 'n', 'm', 'k', 'q'].map(name => [name, hex(name)])));
export const REL = Object.freeze(Object.fromEntries(['An', 'r', 'Bn', 'nk', 'mq'].map(name => [name, hex(`rel:${name}`)])));
const NAME = Object.fromEntries([...Object.entries(ID), ...Object.entries(REL).map(([key, value]) => [`~${key}`, value])].map(([key, value]) => [value, key]));
const ENDS = {An: ['A', 'n'], r: ['n', 'm'], Bn: ['B', 'n'], nk: ['n', 'k'], mq: ['m', 'q']};
export const SEARCH = '11111111-2222-4333-8444-555555555555';
export const FILTERED = Object.freeze({basis: ['observed']});

const node = (name, from) => ({entity_id: ID[name], kind: name === 'A' || name === 'B' ? 'account' : 'content', label: `${name}@${from}`,
  identity: {platform: 'test', namespace: 'public', kind: 'account', native_id: name}});
const edge = name => ({relationship_id: REL[name], source: ID[ENDS[name][0]], target: ID[ENDS[name][1]], predicate: 'author_account',
  basis: 'observed'});

/** The branch pages of the world: [members, relationships, cursor?] for each page; `filtered` drops m and r. */
function branchPages(root, filtered) {
  if (root === 'A') return filtered ? [[['A', 'n'], ['An']]] : [[['A', 'n', 'm'], ['An', 'r'], true], [['k'], ['nk']]];
  if (root === 'B') return filtered ? [[['B', 'n'], ['Bn']]] : [[['B', 'n', 'm'], ['Bn', 'r']]];
  if (root === 'm') return filtered ? [[['m'], []]] : [[['m', 'q'], ['mq']]];
  return [[[], []]];
}

const TIMES = ['2026-10-01T00:00:00+00:00', '2026-10-01T00:00:01+00:00'];

/** The answer of the world to one PR read, as the reducer receives it (an envelope). */
export function serve(world, read) {
  const query = read.query;
  const generation = Number(query.generation);
  const rootName = query.root ? NAME[query.root] : null;
  const base = {search_id: read.search, root_id: query.root ?? null, generation, branch_id: rootName ? `branch-${rootName}` : null,
    unavailable_ids: {entity_ids: [], relationship_ids: []}, memberships: {}, nodes: [], relationships: [], cursor: null};
  const governed = data => ({kind: 'read', content_state: 'governed', data, checked_at: TIMES[world.withdrawn ? 1 : 0],
    display_valid_until: '2026-10-01T00:10:00+00:00', frontier: {knowledge: world.withdrawn ? 'after' : 'before'}});
  if (query.cursor && world.withdrawn && query.cursor.endsWith(':before')) {
    return governed({...base, status: 'restart_required', unavailable_ids: {entity_ids: [ID.n, ID.m], relationship_ids: []}});
  }
  if (world.withdrawn && rootName === 'm') return governed({...base, status: 'root_unavailable'});
  const index = query.cursor ? Number(query.cursor.split(':')[1]) : 0;
  const cursorFor = next => `${rootName ?? 'seed'}:${next}:${world.withdrawn ? 'after' : 'before'}`;
  if (!rootName) {
    const pages = [['A', 'B'], ['S']];
    return governed({...base, status: 'ok', nodes: pages[index].map(name => node(name, 'seed')), cursor: index === 0 ? cursorFor(1) : null});
  }
  const filtered = query.basis !== undefined;
  const pages = branchPages(rootName, filtered);
  const [members, links, more] = pages[Math.min(index, pages.length - 1)];
  const gone = name => world.withdrawn && (name === 'n' || name === 'm');
  const kept = members.filter(name => !gone(name));
  const keptLinks = links.filter(name => !ENDS[name].some(gone));
  const items = kept.filter(name => name !== rootName);
  return governed({...base, status: items.length || keptLinks.length ? 'ok' : 'empty', nodes: items.map(name => node(name, rootName)),
    relationships: keptLinks.map(edge), cursor: more ? cursorFor(index + 1) : null,
    // E89 (S18-R2-C4): a PR membership holds the items of the page, never the root (`pages.py`).
    memberships: {[base.branch_id]: {entity_ids: items.map(name => ID[name]), relationship_ids: keptLinks.map(name => REL[name])}}});
}

const OLD_WORLD = Object.freeze({withdrawn: false});

/** S18-R1-C2: the entity IDs that a response removes by the rule text of R9 (an applied or late `restart_required` page of this
 * search, or an applied `root_unavailable` page), independent of the reducer. */
function removalOf(before, event) {
  const data = event.envelope?.data;
  if (event.type !== 'response' || event.envelope?.kind === 'error' || !data || data.search_id !== before.state.search?.id) return [];
  if (data.status === 'restart_required') return data.unavailable_ids.entity_ids;
  const key = Object.keys(before.state.targets).find(name => before.state.targets[name].pending?.token === event.token);
  if (data.status === 'root_unavailable' && key !== undefined && data.generation === before.state.targets[key].generation
      && data.root_id === before.state.targets[key].root) return [data.root_id];
  return [];
}

/** The entity IDs that an `ok` or `empty` page carries (its nodes and its membership). */
function carried(event) {
  const data = event.envelope?.data;
  if (event.type !== 'response' || !data || !['ok', 'empty'].includes(data.status)) return [];
  return [...data.nodes.map(item => item.entity_id), ...(data.branch_id ? data.memberships[data.branch_id]?.entity_ids ?? [] : [])];
}

/** The barriers of the model after an event: each ID that an applied policy page removed (`barred`) and, on each read in flight at
 * that time, the IDs removed after it was sent (`pre`). A page whose read was sent after the removal and that carries the ID ends
 * its barrier. A search that closes ends every barrier. */
function barriers(before, event, after) {
  if (after.state.search?.id !== before.state.search?.id) return {...after, barred: []};
  const removed = removalOf(before, event);
  const read = before.inflight.find(item => item.token === event.token);
  const fresh = new Set(carried(event).filter(id => !(read?.pre ?? []).includes(id)));
  const barred = [...new Set([...before.barred.filter(id => !fresh.has(id)), ...removed])].sort();
  const earlier = new Set(before.inflight.map(item => item.token));
  const reads = removed.length ? after.inflight.map(item => (earlier.has(item.token) ? {...item, pre: [...new Set([...(item.pre ?? []), ...removed])].sort()} : item))
    : after.inflight;
  return {...after, barred, inflight: reads};
}

const HEADER = token => ({type: 'header', token, envelope: {kind: 'read', content_state: 'source_free', data: {search_id: SEARCH, workspace_id: 'local',
  status: 'ok', include_synthetic: false, scope: {neighbor_limit: 20}}}});

// The model state ------------------------------------------------------------------------------------------------------------

function start(module) {
  let state = module.initialState();
  const opened = module.reduce(state, {type: 'open', search: SEARCH});
  state = opened.state;
  const read = opened.effects.find(effect => effect.type === 'read');
  state = module.reduce(state, HEADER(read.token)).state;
  const revalidated = module.reduce(state, {type: 'revalidate'});
  return {state: revalidated.state, world: {withdrawn: false}, inflight: inflight([], revalidated.effects), used: {}, shown: false, barred: []};
}

function inflight(list, effects) {
  const aborted = new Set(effects.filter(effect => effect.type === 'abort').map(effect => effect.token));
  return [...list.filter(read => !aborted.has(read.token)), ...effects.filter(effect => effect.type === 'read' && effect.kind === 'page')];
}

/** The independent visibility of the contract definition (R1), from the facts of the state. */
const VISIBLE = new WeakMap();
export function modelVisible(state) {
  if (!VISIBLE.has(state)) VISIBLE.set(state, computeVisible(state));
  return VISIBLE.get(state);
}

function computeVisible(state) {
  if (state.withheld !== null) return {entities: new Map(), relationships: new Map()};
  const values = new Map(), links = new Map(), members = new Set(), memberLinks = new Set();
  const order = [state.targets.seed, ...state.order.map(key => state.targets[key])].filter(Boolean);
  for (const item of order) for (const page of item.pages) {
    for (const id of page.members.entities) members.add(id);
    for (const id of page.members.relationships) memberLinks.add(id);
    for (const [id, value] of Object.entries(page.entities)) if (!values.has(id)) values.set(id, value);
    for (const [id, value] of Object.entries(page.relationships)) if (!links.has(id)) links.set(id, value);
  }
  for (const key of state.order) {
    const branch = state.targets[key];
    members.add(branch.root);
    if (branch.rootValue !== null && !values.has(branch.root)) values.set(branch.root, branch.rootValue);
  }
  const entities = new Map([...members].filter(id => values.has(id)).map(id => [id, values.get(id)]));
  const relationships = new Map([...memberLinks].filter(id => links.has(id) && entities.has(links.get(id).source)
    && entities.has(links.get(id).target)).map(id => [id, links.get(id)]));
  return {entities, relationships};
}

const CAMERA = ['pan', 'zoom', 'fit', 'resetCamera'];
// The controls whose event names a target (an item ID, a selection target or a target key).
const TARGET_CONTROLS = ['expand', 'collapse', 'loadMore', 'retry', 'reload', 'select', 'pin', 'unpin', 'drag'];

/** The offer rule of the contract text (R13 with R4, R7, R8, R9, R10, R14 and the controls table of AC15). */
export function offerRule(state, {control, target}) {
  if (state.withheld !== null) return Boolean(state.search) && CAMERA.includes(control) && target === null;
  if (!state.search) return control === 'newSearch' && target === null;
  if (['newSearch', ...CAMERA, 'layoutMode', 'listPage', 'filters'].includes(control)) return target === null;
  const view = modelVisible(state);
  const replaying = state.replay !== null;
  const item = state.targets[target];
  const branches = state.order.map(key => state.targets[key]);
  switch (control) {
    case 'relayout': case 'resetPositions': return target === null && view.entities.size > 0;
    case 'clearSelection': return target === null && state.selection !== null;
    case 'select': return typeof target === 'string' && (target.startsWith('e:') ? view.entities.has(target.slice(2))
      : target.startsWith('r:') && view.relationships.has(target.slice(2)));
    case 'pin': return view.entities.has(target) && !state.geometry[target]?.pinned;
    case 'unpin': return view.entities.has(target) && Boolean(state.geometry[target]?.pinned);
    case 'drag': return view.entities.has(target);
    case 'expand': return view.entities.has(target) && !branches.some(branch => branch.root === target) && branches.length < 24
      && !replaying && Boolean(state.search.header);
    case 'collapse': return target !== 'seed' && state.order.includes(target);
    case 'loadMore': return Boolean(item) && (target === 'seed' || state.order.includes(target)) && !replaying && !item.pending && !item.failed
      && !item.restart && Boolean(item.cursor) && !item.bound && item.pages.length < 8;
    case 'retry': return Boolean(item) && !replaying && !item.pending && item.failed?.retry === 'retry';
    case 'reload': return Boolean(item) && !replaying && !item.pending && (item.failed?.retry === 'reload' || (!item.failed && Boolean(item.restart)));
    default: return false;
  }
}

/** Every control pair that the checker fires in a state: the offered ones and a fixed set of candidates. */
function candidates(state) {
  const keys = [...Object.keys(state.targets), 'b:none'];
  const entities = Object.values(ID);
  const pairs = [{control: 'newSearch', target: null}, ...['filters', 'layoutMode', 'listPage', 'relayout', 'resetPositions', 'clearSelection', ...CAMERA]
    .map(control => ({control, target: null}))];
  for (const id of entities) for (const control of ['expand', 'pin', 'unpin', 'drag']) pairs.push({control, target: id});
  for (const id of entities) pairs.push({control: 'select', target: `e:${id}`});
  for (const id of Object.values(REL)) pairs.push({control: 'select', target: `r:${id}`});
  for (const key of keys) for (const control of ['collapse', 'loadMore', 'retry', 'reload']) pairs.push({control, target: key});
  return pairs;
}

/** The reducer event of a control pair. */
function controlEvent({control, target}) {
  switch (control) {
    case 'select': return {type: 'select', kind: target.startsWith('r:') ? 'relationship' : 'entity', id: target.slice(2)};
    case 'expand': case 'pin': case 'unpin': return {type: control, id: target};
    case 'drag': return {type: 'drag', id: target, x: 7, y: 9, end: true};
    case 'collapse': case 'loadMore': case 'retry': case 'reload': return {type: control, target};
    case 'filters': return {type: 'filters', filters: FILTERED};
    case 'layoutMode': return {type: 'layoutMode', mode: 'compact'};
    case 'listPage': return {type: 'listPage', page: 1};
    case 'pan': return {type: 'pan', dx: 40, dy: 0};
    case 'zoom': return {type: 'zoom', factor: 1.25, px: 300, py: 200};
    case 'fit': return {type: 'fit', width: 800, height: 600};
    case 'resetPositions': return {type: 'resetPositions', width: 800, height: 600};
    case 'newSearch': return {type: 'newSearch', payload: {text: 'aster'}};
    default: return {type: control};
  }
}


/** The next steps of one model state: `[label, step]` where `step(model)` gives `{model, event}`. */
function steps(model, module, profile) {
  const result = [];
  const used = name => model.used[name] ?? 0;
  const spend = (name, extra = {}) => ({...model, used: {...model.used, [name]: used(name) + 1}, ...extra});
  const allowed = name => used(name) < (BUDGET[name] ?? 0) * (profile === 'deep' && DEEP.has(name) ? 2 : 1);
  for (const pair of module.offers(model.state)) {
    if (['newSearch', 'listPage'].includes(pair.control)) continue;
    const name = GROUP[pair.control] ?? pair.control;
    if (pair.control === 'select' && pair.target !== `e:${ID.n}` && pair.target !== `r:${REL.r}`) continue;
    if (['pin', 'unpin', 'drag'].includes(pair.control) && pair.target !== ID.n) continue;
    if (pair.control === 'expand' && ![ID.A, ID.B, ID.m].includes(pair.target)) continue;
    if (!allowed(name)) continue;
    result.push([`${pair.control}(${NAME[pair.target] ?? pair.target ?? ''})`, () => ({model: spend(name), event: controlEvent(pair)})]);
  }
  for (const read of model.inflight) {
    const label = `${read.target === 'seed' ? 'seed' : NAME[read.query.root]}@${read.query.cursor ? 'more' : 'first'}`;
    result.push([`answer(${label})`, () => ({model, event: {type: 'response', token: read.token, envelope: serve(model.world, read)}})]);
    // S18-R1-C2: a read sent before the withdrawal can still get the page that the server computed before it.
    if (read.old && model.world.withdrawn) result.push([`answer(${label}@old)`, () => ({model, event: {type: 'response', token: read.token, envelope: serve(OLD_WORLD, read)}})]);
    if (allowed('lost')) result.push([`lost(${label})`, () => ({model: spend('lost'), event: {type: 'lost', token: read.token}})]);
  }
  if (allowed('revalidate')) result.push(['revalidate', () => ({model: spend('revalidate'), event: {type: 'revalidate'}})]);
  if (allowed('withhold')) result.push(['withhold', () => ({model: spend('withhold'), event: {type: 'withhold', reason: 'expired'}})]);
  if (allowed('withdraw')) result.push(['withdraw(n)', () => ({model: spend('withdraw', {world: {withdrawn: true},
    inflight: model.inflight.map(read => ({...read, old: true}))}), event: null})]);
  if (allowed('selection')) result.push(['popstate(e:n)', () => ({model: spend('selection'), event: {type: 'popstate', search: SEARCH, selection: {kind: 'entity', id: ID.n}}})]);
  // S18-GF13: Back to a URL with no search closes the open search.
  if (allowed('selection') && model.state.search) result.push(['popstate()', () => ({model: spend('selection'), event: {type: 'popstate', search: null, selection: null}})]);
  if (allowed('language')) result.push(['language', () => ({model: spend('language'), event: {type: 'language'}})]);
  if (allowed('geometry') && model.state.drag) result.push(['dragCancel', () => ({model: spend('geometry'), event: {type: 'dragCancel'}})]);
  return result;
}

// Canonical form for subsumption ----------------------------------------------------------------------------------------------

/** The subsumption key of a model state without its budget use. The camera, the layout mode and the coordinates are left out: no other
 * fact of the reducer reads them (they only feed Fit and the screen), so two states that differ only there reach the same facts. R3,
 * R4 and the AC9 unit tests check them on each transition. A geometry record enters the key only as its pinned flag. */
function canonical(model) {
  const tokens = new Map();
  const tokenName = value => { if (!tokens.has(value)) tokens.set(value, tokens.size); return `t${tokens.get(value)}`; };
  const generations = {};
  for (const [key, item] of Object.entries(model.state.targets)) generations[key] = item.generation;
  const replacer = (key, value) => {
    if (key === 'next') return undefined;
    if (key === 'replayResult') return value && value.ok;
    if (key === 'camera' || key === 'layout') return undefined;
    if (key === 'geometry') return Object.fromEntries(Object.entries(value).map(([id, record]) => [id, record.pinned]));
    if (key === 'drag') return value && value.id;
    if (key === 'token' || key === 'headerToken') return value === null ? null : tokenName(value);
    if (key === 'generation') return undefined;
    if (value && typeof value === 'object' && typeof value.entity_id === 'string') return `E:${value.label}`;
    if (value && typeof value === 'object' && typeof value.relationship_id === 'string') return `R:${NAME[value.relationship_id]}`;
    if (key === 'data' && value && typeof value === 'object' && 'status' in value) return `P:${value.status}:${value.cursor}`;
    return value;
  };
  const inflightKey = model.inflight.map(read => [tokenName(read.token), read.target, read.query.cursor ?? null, read.query.basis ?? null,
    Number(read.query.generation) - (generations[read.target] ?? Number(read.query.generation) + 99), read.old ?? false, (read.pre ?? []).join()]).sort();
  return createHash('sha1').update(JSON.stringify([model.state, inflightKey, model.world, model.shown, model.barred], replacer)).digest('base64');
}

const USED = Object.keys(BUDGET);
const usage = model => USED.map(name => model.used[name] ?? 0);

/** Subsumption: a state already reached with a budget use that is at most the new use, in every event, covers the new state. */
function covered(visited, key, use) {
  const known = visited.get(key);
  if (known?.some(other => other.every((value, index) => value <= use[index]))) return true;
  visited.set(key, [...(known ?? []).filter(other => !other.every((value, index) => value >= use[index])), use]);
  return false;
}

// Oracles ---------------------------------------------------------------------------------------------------------------------

const membersOf = item => ({entities: new Set(item?.pages.flatMap(page => page.members.entities) ?? []),
  relationships: new Set(item?.pages.flatMap(page => page.members.relationships) ?? [])});
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const reads = effects => effects.filter(effect => effect.type === 'read');
const READ_EVENTS = new Set(['open', 'searchResult', 'expand', 'loadMore', 'retry', 'reload', 'filters', 'revalidate']);
const LAYOUT_EVENTS = new Set(['pan', 'zoom', 'fit', 'resetCamera', 'drag', 'dragCancel', 'pin', 'unpin', 'relayout', 'resetPositions', 'layoutMode', 'listPage']);
const PIN_KEEP_EVENTS = new Set(['expand', 'collapse', 'loadMore', 'relayout', 'filters', 'language', 'revalidate', 'response', 'lost', 'withhold', 'layoutMode']);

/** The positive oracle of each rule: `(before, event, after, effects, module) → text of a broken rule or null`. */
export const ORACLES = {
  R1(before, event, after, effects, module) {
    const model = modelVisible(after.state), view = module.visible(after.state);
    if (!same([...model.entities.keys()].sort(), [...view.entities.keys()].sort())
        || !same([...model.relationships.keys()].sort(), [...view.relationships.keys()].sort())) return 'R1 visible items differ from the definition';
    for (const [id, value] of view.entities) if (model.entities.get(id) !== value) return 'R1 value precedence differs from the definition';
    if (event.type === 'collapse') {
      const was = modelVisible(before.state);
      for (const id of was.entities.keys()) {
        const kept = [after.state.targets.seed, ...after.state.order.map(key => after.state.targets[key])].some(item => membersOf(item).entities.has(id)
          || item.root === id);
        if (kept && !model.entities.has(id)) return 'R1 collapse removed an item that another target holds';
      }
    }
    return null;
  },
  R2(before, event, after) {
    const changes = ['select', 'clearSelection', 'popstate', 'open', 'searchResult', 'close'];
    if (!changes.includes(event.type) && !same(before.state.selection, after.state.selection)) return 'R2 selection changed by another event';
    // AC2 History (S18-GF13): Back to a URL with no search closes the open search; its aborts are checked by R6.
    if (event.type === 'popstate' && event.search === null && before.state.search) {
      if (after.state.search !== null || after.state.selection !== null) return 'R2 popstate with no search did not close the search';
      if (Object.values(after.state.targets).some(item => item.pending) || modelVisible(after.state).entities.size) return 'R2 popstate with no search kept a read or an item';
    }
    return null;
  },
  R3(before, event, after) {
    for (const record of Object.values(after.state.geometry)) if (Object.keys(record).sort().join() !== 'id,pinned,x,y') return 'R3 geometry record has another key';
    if (PIN_KEEP_EVENTS.has(event.type)) {
      for (const [id, record] of Object.entries(before.state.geometry)) {
        if (record.pinned && !same(after.state.geometry[id], record)) return 'R3 pin moved';
      }
    }
    if (event.type === 'drag' && before.state.geometry[event.id]?.pinned && !after.state.geometry[event.id]?.pinned) return 'R3 drag unpinned a pin';
    if (event.type === 'dragCancel' && before.state.drag && !same(after.state.geometry[before.state.drag.id], before.state.drag)) return 'R3 dragCancel moved the entity';
    return null;
  },
  R4(before, event, after, effects) {
    if (!LAYOUT_EVENTS.has(event.type)) return null;
    if (reads(effects).length) return 'R4 camera or layout event read';
    for (const key of ['targets', 'order', 'selection', 'replay', 'withheld']) if (!same(before.state[key], after.state[key])) return `R4 camera or layout event changed ${key}`;
    return null;
  },
  R5(before, event, after, effects) {
    const was = before.state.targets, now = after.state.targets;
    // R8 (S18-GF4): before F11, retry(seed) or reload(seed) after a failed first seed read starts the replay of R10.
    const firstLoad = ['retry', 'reload'].includes(event.type) && event.target === 'seed' && !before.shown && Boolean(before.state.search?.header);
    if (firstLoad && after.state.replay === null) return 'R5 retry of the failed first seed read did not start the replay';
    if ((event.type === 'revalidate' || firstLoad) && before.state.replay === null) {
      for (const key of Object.keys(was)) if (now[key].generation !== was[key].generation + 1) return 'R5 revalidate did not add 1 to each generation';
      return null;
    }
    if (event.type === 'filters') {
      if (now.seed.generation !== was.seed.generation) return 'R5 filters changed the seed generation';
      for (const [index, key] of after.state.order.entries()) {
        if (now[key].generation !== was[before.state.order[index]].generation + 1) return 'R5 filters did not add 1 to a branch generation';
      }
      return null;
    }
    for (const key of Object.keys(was)) {
      if (!now[key]) continue;
      const policy = ['restart_required', 'root_unavailable'].includes(now[key].status) && now[key].restart && !same(now[key].restart, was[key].restart ?? null)
        || (now[key].restart && was[key].restart && now[key].generation === was[key].generation + 1);
      if (now[key].generation !== was[key].generation && !(policy && now[key].generation === was[key].generation + 1)) return 'R5 an event changed a generation';
    }
    if (event.type === 'loadMore') {
      const read = reads(effects)[0];
      if (!read || read.query.cursor !== was[event.target].cursor || read.query.generation !== String(was[event.target].generation)) return 'R5 loadMore did not send the target cursor and generation';
    }
    if (event.type === 'retry' && !firstLoad) {
      const read = reads(effects)[0];
      if (!read || (read.query.cursor ?? null) !== was[event.target].failed.cursor || read.query.generation !== String(was[event.target].generation)) {
        return 'R5 retry did not send the same cursor with the current generation';
      }
    }
    return null;
  },
  R6(before, event, after, effects, module, extra) {
    for (const read of extra.dropped) {
      if (read.abort && !extra.aborted.has(read.token)) return `R6 a superseded ${read.kind} read got no abort effect`;
      if (!read.abort && extra.aborted.has(read.token)) return `R6 a superseded ${read.kind} read was aborted`;
    }
    if (event.type !== 'response') return null;
    const pending = Object.values(before.state.targets).some(item => item.pending?.token === event.token);
    const data = event.envelope?.data;
    const key = Object.keys(before.state.targets).find(name => before.state.targets[name].pending?.token === event.token);
    const mismatch = key !== undefined && event.envelope?.kind !== 'error' && (data.generation !== before.state.targets[key].generation
      || (data.root_id ?? null) !== before.state.targets[key].root || data.search_id !== before.state.search.id);
    if (!pending || mismatch) {
      const was = modelVisible(before.state), now = modelVisible(after.state);
      for (const id of now.entities.keys()) if (!was.entities.has(id)) return 'R6 a stale response added an item';
      for (const id of now.relationships.keys()) if (!was.relationships.has(id)) return 'R6 a stale response added a relationship';
      if (data?.status !== 'restart_required' && !same(before.state, after.state)) return 'R6 a stale response changed the state';
    }
    return null;
  },
  R7(before, event, after, effects) {
    const sent = reads(effects);
    if (!sent.length) return null;
    if (READ_EVENTS.has(event.type)) return null;
    if ((event.type === 'response' || event.type === 'lost') && sent.every(read => after.state.targets[read.target]?.pending?.mode === 'replay')) return null;
    return `R7 ${event.type} sent a read`;
  },
  R8(before, event, after) {
    if (event.type !== 'lost' && !(event.type === 'response' && event.envelope?.kind === 'error')) return null;
    const key = Object.keys(before.state.targets).find(name => before.state.targets[name].pending?.token === event.token);
    if (key === undefined) return null;
    const was = membersOf(before.state.targets[key]), now = membersOf(after.state.targets[key]);
    if (!same([...was.entities].sort(), [...now.entities].sort())) return 'R8 a failure changed the members of its target';
    if (!after.state.targets[key].failed) return 'R8 a failure did not set F4';
    return null;
  },
  R9(before, event, after) {
    // S18-R1-C2: an ID that an applied policy page removed becomes visible again only through a page whose read was sent after the
    // removal (that page ends the barrier in the model).
    const read = before.inflight.find(item => item.token === event.token);
    const was = modelVisible(before.state), now = modelVisible(after.state);
    for (const id of before.barred) {
      const fresh = carried(event).includes(id) && !(read?.pre ?? []).includes(id);
      if (!was.entities.has(id) && now.entities.has(id) && !fresh) return 'R9 a page answered before a policy removal added a removed ID';
    }
    // S18-R2-C2: an ID that an applied or late policy page removes is not visible after it, also as a branch root (removed for good;
    // only a page whose read was sent after the removal brings it back, see above).
    for (const id of removalOf(before, event)) if (now.entities.has(id)) return 'R9 an ID that a policy page removed stays visible';
    if (event.type === 'withhold' && before.state.search) {
      if (modelVisible(after.state).entities.size) return 'R9 withhold left a visible item';
      // S18-GF4: F9 only after a lease held values (F11); before that the failed first seed read keeps the error state F4.
      if (before.shown && after.state.withheld === null) return 'R9 withhold after F11 did not start F9';
      if (!before.shown && after.state.withheld !== null) return 'R9 withhold before F11 started F9';
      if (!before.shown && !after.state.targets.seed?.failed) return 'R9 withhold before F11 did not keep the seed failed (F4)';
      if (!same(before.state.geometry, after.state.geometry)) return 'R9 withhold changed the geometry';
      for (const key of Object.keys(after.state.targets)) {
        if (!same([...membersOf(before.state.targets[key]).entities].sort(), [...membersOf(after.state.targets[key]).entities].sort())) return 'R9 withhold changed a membership';
      }
    }
    if (event.type === 'response' && event.envelope?.data?.status === 'restart_required') {
      const removed = new Set(event.envelope.data.unavailable_ids.entity_ids);
      const applied = Object.values(before.state.targets).some(item => item.pending?.token === event.token);
      for (const item of Object.values(after.state.targets)) {
        if ([...membersOf(item).entities].some(id => removed.has(id))) return 'R9 a removed ID stays in a membership';
        if (item.pages.some(page => Object.keys(page.entities).some(id => removed.has(id)))) return 'R9 a removed ID keeps a value';
      }
      if (applied) {
        const key = Object.keys(before.state.targets).find(name => before.state.targets[name].pending?.token === event.token);
        const data = event.envelope.data;
        const matched = data.generation === before.state.targets[key].generation;
        if (matched && after.state.targets[key] && !after.state.targets[key].restart) return 'R9 a policy page did not set F3';
      }
    }
    return null;
  },
  R10(before, event, after, effects) {
    // S18-R2-C1 (AC7): a response that applies to the pending ordinary read of its target (first, more, retry, reload; matched echo,
    // a page status, or a withheld envelope) gives one `lease` effect with its envelope; every other event gives none.
    const leases = effects.filter(effect => effect.type === 'lease');
    const key = event.type === 'response' ? Object.keys(before.state.targets).find(name => before.state.targets[name].pending?.token === event.token) : undefined;
    const request = key === undefined ? null : before.state.targets[key].pending;
    const data = event.envelope?.data;
    const applies = request !== null && request.mode !== 'replay' && (event.envelope?.content_state === 'withheld'
      || (event.envelope?.kind !== 'error' && data?.search_id === before.state.search?.id && (data.root_id ?? null) === before.state.targets[key].root
        && data.generation === before.state.targets[key].generation && ['ok', 'empty', 'restart_required', 'root_unavailable'].includes(data.status)));
    if (applies && (leases.length !== 1 || leases[0].envelope !== event.envelope)) return 'R10 an applied ordinary page gave no lease effect with its envelope';
    if (!applies && leases.length) return 'R10 an event that applies no ordinary page gave a lease effect';
    // S18-R1-C1 (F10 end events): a running replay has an entry that has not ended with a pending replay read; an entry of a target
    // that `collapse` removes or `filters` replaces has ended.
    if (after.state.replay !== null && !Object.entries(after.state.replay.targets).some(([key, entry]) => !entry.done
        && after.state.targets[key]?.pending?.mode === 'replay')) return 'R10 a running replay has no pending replay read';
    if (event.type === 'revalidate') {
      if (before.state.replay !== null) return reads(effects).length ? 'R10 a trigger during a replay read' : null;
      const need = Object.values(before.state.targets).reduce((sum, item) => sum + 1, 0);
      if (reads(effects).length !== need) return 'R10 revalidate did not read the first page of each target';
    }
    if (before.state.replay !== null && after.state.replay === null && after.state.replayResult) {
      const envelope = after.state.replayResult.envelope;
      if (after.state.replayResult.ok) {
        if (after.state.withheld !== null) return 'R10 a successful replay did not end F9';
        // S18-GF1: an ID that no replayed membership holds is removed, also when a policy page ended its target.
        const held = {entities: new Set(), relationships: new Set()};
        const hold = members => { members.entities.forEach(id => held.entities.add(id)); members.relationships.forEach(id => held.relationships.add(id)); };
        for (const entry of Object.values(before.state.replay.targets)) for (const page of entry.pages) hold(page.members);
        // R15 (S18-R1-C1): a target that is not in the replay (a new branch key of `filters`) keeps its own membership. R1: the root
        // of each open branch stays visible; a PR membership never holds the root (E89, S18-R2-C4).
        for (const [key, item] of Object.entries(after.state.targets)) {
          if (item.root) held.entities.add(item.root);
          if (!Object.hasOwn(before.state.replay.targets, key)) hold(membersOf(item));
        }
        const data = event.type === 'response' ? event.envelope?.data : null;
        if (data && ['ok', 'empty'].includes(data.status)) {
          if (data.root_id === null) hold({entities: data.nodes.map(item => item.entity_id), relationships: []});
          else hold({entities: data.memberships[data.branch_id].entity_ids, relationships: data.memberships[data.branch_id].relationship_ids});
        }
        const view = modelVisible(after.state);
        if ([...view.entities.keys()].some(id => !held.entities.has(id)) || [...view.relationships.keys()].some(id => !held.relationships.has(id))) {
          return 'R10 an item that no replayed membership holds stays visible';
        }
        // S18-R2-C2 (Answerer): the screen keeps the value of each open branch root hidden while F9 holds; a replay with no failed page
        // shows the root of each open branch without F3 again. A root that a policy page removed stays away (R9, the model barrier).
        for (const key of after.state.order) {
          const item = after.state.targets[key];
          if (!item.restart && !after.barred.includes(item.root) && !view.entities.has(item.root)) {
            return 'R10 a replay with no failed page left the root of an open branch hidden';
          }
        }
        // S18-GF15: a replay with no failed page ends the F4 of each target that it read; the target offers no Retry or Reload for it.
        if (Object.keys(before.state.replay.targets).some(key => after.state.targets[key]?.failed)) return 'R10 a successful replay kept the F4 of a target';
        // The frontier has one entry for each applied page of a target that is still open (S18-R1-C1: a removed target leaves).
        const metas = before.state.replay.metas.filter(meta => Object.hasOwn(after.state.targets, meta.key.slice(0, meta.key.lastIndexOf(':'))));
        if (envelope.content_state === 'governed' && Object.keys(envelope.frontier).length !== metas.length + (event.type === 'response' && event.envelope?.content_state === 'governed' && !['restart_required', 'root_unavailable'].includes(event.envelope.data.status) ? 1 : 0)) {
          return 'R10 the replay frontier does not have one entry for each applied page';
        }
      } else {
        if (before.state.withheld !== null && after.state.withheld === null) return 'R10 a failed replay ended F9';
        // S18-GF15: a failed replay ends no F4.
        if (Object.keys(before.state.targets).some(key => before.state.targets[key].failed && after.state.targets[key] && !after.state.targets[key].failed)) {
          return 'R10 a failed replay ended the F4 of a target';
        }
      }
    }
    return null;
  },
  R11(before, event, after, effects) {
    if (event.type === 'language' && (!same(before.state, after.state) || effects.length)) return 'R11 language changed a fact';
    return null;
  },
  R12(before, event, after) {
    const held = {entities: new Set(), relationships: new Set()};
    for (const item of Object.values(after.state.targets)) {
      const members = membersOf(item);
      members.entities.forEach(id => held.entities.add(id));
      members.relationships.forEach(id => held.relationships.add(id));
    }
    if (held.entities.size > 2000 || held.relationships.size > 2000) return 'R12 a held set exceeds the client bounds';
    // The world never reaches a bound and each relationship of a page has held endpoints, so no target may report `bound_reached`.
    if (Object.values(after.state.targets).some(item => item.bound)) return 'R12 bound_reached without a cut';
    return null;
  },
  R13() { return null; },
  R14(before, event, after) {
    if (event.type !== 'response') return null;
    const key = Object.keys(before.state.targets).find(name => before.state.targets[name].pending?.token === event.token);
    if (key === undefined || before.state.targets[key].pending.mode !== 'reload' || after.state.targets[key].pending) return null;
    const data = event.envelope.data;
    if (!['ok', 'empty'].includes(data?.status) || data.generation !== before.state.targets[key].generation) return null;
    if (after.state.targets[key].pages.length !== 1) return 'R14 reload did not replace the membership with page 1';
    return null;
  },
  R15(before, event, after) {
    if (event.type !== 'filters') return null;
    if (!same(before.state.targets.seed.pages, after.state.targets.seed.pages) || !same(before.state.targets.seed.pending, after.state.targets.seed.pending)) {
      return 'R15 filters changed the seed';
    }
    for (const key of after.state.order) if (after.state.targets[key].pages.length) return 'R15 filters kept an old branch membership';
    for (const [index, key] of after.state.order.entries()) {
      const was = before.state.targets[before.state.order[index]];
      if (after.state.targets[key].root !== was.root) return 'R15 filters changed a branch root';
    }
    return null;
  },
};

/** The reads that an event ends without an answer (R6 with S18-GF11): each `{token, kind, abort}` where `abort` is whether the
 * contract requires an `abort` effect. A header, command or replay read gets one; so does every read of a search that `open` of
 * another search, `popstate` with no search or `close` ends. A superseded PR page read gets none: it finishes and applies only
 * removals. `aborted` holds the tokens of the abort effects. */
function dropped(before, event, after, effects) {
  const aborted = new Set(effects.filter(effect => effect.type === 'abort').map(effect => effect.token));
  const ends = ['open', 'close'].includes(event.type) || (event.type === 'popstate' && after.state.search?.id !== before.state.search?.id);
  const still = new Set(Object.values(after.state.targets).map(item => item.pending?.token).filter(Boolean));
  const result = [];
  for (const item of Object.values(before.state.targets)) {
    const token = item.pending?.token;
    if (!token || still.has(token) || token === event.token) continue;
    result.push({token, kind: `page ${item.pending.mode}`, abort: ends || item.pending.mode === 'replay'});
  }
  const header = before.state.search?.headerToken;
  if (header && after.state.search?.headerToken !== header && event.token !== header) result.push({token: header, kind: 'header', abort: true});
  const command = before.state.command?.token;
  if (command && after.state.command?.token !== command && event.token !== command) result.push({token: command, kind: 'command', abort: true});
  return {dropped: result, aborted};
}

// Exploration -----------------------------------------------------------------------------------------------------------------

export async function check({module: path = new URL('../../src/smi_review/static/client/graph-state.mjs', import.meta.url).href, profile = 'default',
  firstOnly = false, depth: depthLimit} = {}) {
  const module = await import(path);
  const {maxStates} = PROFILES[profile];
  const limit = depthLimit ?? PROFILES[profile].depth;
  const started = performance.now();
  let peak = process.memoryUsage().heapUsed;
  const violations = {}, paths = {}, seen = new Set();
  const report = (text, path) => { violations[text] = (violations[text] ?? 0) + 1; if (!paths[text]) paths[text] = path; };
  const first = start(module);
  const visited = new Map();
  covered(visited, canonical(first), usage(first));
  let frontier = [{model: first, path: []}], transitions = 0, depth = 0, exhausted = false;
  const checkState = (model, path) => {
    // S18-GF7: a control event without its target changes nothing and throws nothing.
    for (const control of TARGET_CONTROLS) {
      let fired;
      try { fired = module.reduce(model.state, {type: control}); } catch (error) { report(`R13 ${control} without a target threw`, [...path, control]); continue; }
      if (fired.state !== model.state || fired.effects.length) report(`R13 ${control} without a target changed the state`, [...path, control]);
    }
    const offered = module.offers(model.state);
    for (const pair of candidates(model.state)) {
      const rule = offerRule(model.state, pair), actual = offered.some(item => item.control === pair.control && item.target === pair.target);
      if (rule !== actual) report(`R13 offers ${actual ? 'holds' : 'lacks'} ${pair.control}`, [...path, `${pair.control}(${NAME[pair.target] ?? pair.target ?? ''})`]);
      if (!actual) {
        const fired = module.reduce(model.state, controlEvent(pair));
        if (fired.state !== model.state || fired.effects.length) report(`R13 ${pair.control} that is not offered changed the state`, [...path, pair.control]);
      }
    }
  };
  checkState(first, []);
  while (frontier.length && depth < limit) {
    depth += 1;
    const next = [];
    for (const {model, path} of frontier) {
      for (const [label, step] of steps(model, module, profile)) {
        const {model: stepped, event} = step(model);
        seen.add(label.split('(')[0]);
        let after;
        let effects = [];
        if (event === null) after = stepped;
        else {
          const result = module.reduce(stepped.state, event);
          effects = result.effects;
          const answered = event.type === 'response' || event.type === 'lost';
          after = {...stepped, state: result.state,
            inflight: inflight(answered ? stepped.inflight.filter(read => read.token !== event.token) : stepped.inflight, effects)};
          // F11 (S18-GF4): a lease held values from the end of a replay with no failed page until the search closes.
          const ended = stepped.state.replay !== null && after.state.replay === null && after.state.replayResult?.ok === true;
          const closes = ['open', 'close'].includes(event.type) || (event.type === 'popstate' && after.state.search?.id !== stepped.state.search?.id);
          after = barriers(stepped, event, {...after, shown: closes ? ended : stepped.shown || ended});
          const extra = dropped(stepped, event, after, effects);
          for (const [rule, oracle] of Object.entries(ORACLES)) {
            const broken = oracle(stepped, event, after, effects, module, extra);
            if (broken) report(broken, [...path, label]);
          }
        }
        // S18-GF11: a superseded page read without a cursor stays in flight, but its answer can only be ignored (R6: a late page
        // applies only the removals of `restart_required`, and only a read with a cursor gets one). Its answer and its loss are
        // checked here once, then it leaves the model, so it does not multiply the states.
        if (after.inflight.length) {
          const live = new Set(Object.values(after.state.targets).map(item => item.pending?.token).filter(Boolean));
          const dead = after.inflight.filter(read => !live.has(read.token) && !read.query.cursor);
          for (const read of dead) {
            for (const late of [{type: 'response', token: read.token, envelope: serve(after.world, read)}, {type: 'lost', token: read.token},
              ...(read.old ? [{type: 'response', token: read.token, envelope: serve(OLD_WORLD, read)}] : [])]) {
              const result = module.reduce(after.state, late);
              if (result.state !== after.state || result.effects.length) report(`R6 a late ${late.type} of a superseded read changed the state`, [...path, label, late.type]);
            }
          }
          if (dead.length) after = {...after, inflight: after.inflight.filter(read => !dead.includes(read))};
        }
        transitions += 1;
        if (firstOnly && Object.keys(violations).length) break;
        if (covered(visited, canonical(after), usage(after))) continue;
        checkState(after, [...path, label]);
        if (visited.size >= maxStates) break;
        next.push({model: after, path: [...path, label]});
      }
      if ((firstOnly && Object.keys(violations).length) || visited.size >= maxStates) break;
    }
    peak = Math.max(peak, process.memoryUsage().heapUsed);
    frontier = next;
    if ((firstOnly && Object.keys(violations).length) || visited.size >= maxStates) break;
  }
  exhausted = frontier.length === 0;
  return {states: visited.size, transitions, depth, exhausted, seconds: +((performance.now() - started) / 1000).toFixed(1),
    peakMemory: peak, violations, paths, seen: [...seen].sort()};
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const args = process.argv.slice(2);
  const option = name => { const index = args.indexOf(name); return index >= 0 ? args[index + 1] : undefined; };
  const state = option('--state');
  const result = await check({profile: option('--profile') ?? 'default', depth: option('--depth') ? Number(option('--depth')) : undefined,
    ...(state ? {module: pathToFileURL(state).href} : {})});
  console.log(JSON.stringify(result, null, 1));
  process.exitCode = Object.keys(result.violations).length ? 1 : 0;
}
