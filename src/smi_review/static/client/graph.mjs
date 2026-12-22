/** The graph screen (S18), mounted on `[data-graph-screen]` at `/knowledge/graph`.
 *
 * The screen owns the DOM, the events and the transport. Every decision is in the pure reducer of `graph-state.mjs`: the screen sends
 * each user action and each answer as an event, performs the effects that `reduce` returns (`read`, `abort`, `announce`, `history`,
 * `focus`) and enables a control for a target only when `offers(state)` holds the pair (R13). Layout and camera arithmetic are in
 * `graph-layout.mjs`; each S18 value shows through `graphDisplay` with its `GRAPH_DISPLAY` entry.
 *
 * Reads: GC1 (`POST /graph/searches`, one `api.command` handle for each payload, so an exact resend keeps the request ID), GR1
 * (`GET /graph/searches/{id}`) and PR (`GET /graph/searches/{id}/pages`). After GR1 applies, the screen opens one freshness view
 * `graph:<search_id>`; its `read` runs the R10 replay (the first replay reads seed page 1) and returns the replay envelope, its
 * `withhold` sends `withhold(reason)`. The screen has no other timer that reads.
 *
 * The URL holds only `search`, `select` and the shell key `locale`. Geometry, pins and the camera live only in screen memory. Governed
 * values exist in the DOM only while the screen is not withheld (F9). Elements hold text nodes only; no value becomes markup.
 */
import {ERROR, RETRY} from './registry.mjs';
import {errorText} from './i18n.mjs';
import {UNAVAILABLE} from './freshness.mjs';
import {registerInspectorKind} from './workspace.mjs';
import {BOUNDS, ENTITY_ID, RELATIONSHIP_ID, SEED, clientBoundNotices, initialState, offers, positions, reduce, visible} from './graph-state.mjs';
import {PAN_STEP, ZOOM_IN, ZOOM_OUT, arrowTarget, keyboardOrder, pinchFactor, wheelFactor} from './graph-layout.mjs';
import {GRAPH_BASIS_TEXT, GRAPH_DIRECTION_TEXT, GRAPH_DISPLAY, GRAPH_KIND_TEXT, GRAPH_LABEL_TEXT, GRAPH_PREDICATE_TEXT,
  graphDisplay, graphDisplayAt, graphDisplayAttributes} from './graph-display.mjs';

const SVG = 'http://www.w3.org/2000/svg';
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const plain = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const codePoints = text => [...text].length;
const KINDS = Object.freeze(Object.keys(GRAPH_KIND_TEXT));
/** The F9 reasons of AC5; another freshness outcome (`invalidated` after a page suspend) withholds as unavailable. */
const WITHHOLD_REASONS = Object.freeze(['withheld', 'expired', 'invalid_metadata', UNAVAILABLE]);
const ANIMATION_MS = 300;
const NODE_RADIUS = 18;

// URL (AC2) ---------------------------------------------------------------------------------------------------------------------

/** The screen keys of a URL query: `search` (one canonical lower-case UUID) and `select` (one `e:<entity ID>` or
 * `r:<relationship ID>`, only with a valid search). Each other key is ignored; an invalid or repeated key is dropped. A relationship
 * ID is an owner relationship ID (64 lower-case hex, or the canonical UUID of an author assertion or an interpretation). */
export function readGraphUrl(search) {
  const params = new URLSearchParams(search);
  const searches = params.getAll('search'), selects = params.getAll('select');
  const id = searches.length === 1 && UUID.test(searches[0]) ? searches[0] : null;
  if (id === null || selects.length !== 1) return Object.freeze({search: id, select: null});
  const match = /^([er]):(.*)$/s.exec(selects[0]);
  const valid = match && (match[1] === 'e' ? ENTITY_ID.test(match[2]) : RELATIONSHIP_ID.test(match[2]));
  return Object.freeze({search: id, select: valid ? Object.freeze({kind: match[1] === 'e' ? 'entity' : 'relationship', id: match[2]}) : null});
}

/** The screen URL of `pathname` with `search`, `select` (`e:<id>` or `r:<id>`) and the shell `locale` key, in this order. */
export function graphUrl(pathname, {search, select = null, locale = null}) {
  const params = new URLSearchParams();
  if (search) params.set('search', search);
  if (search && select) params.set('select', select);
  if (locale) params.set('locale', locale);
  const query = params.toString();
  return query ? `${pathname}?${query}` : pathname;
}

// Forms (AC3, AC6) --------------------------------------------------------------------------------------------------------------

const commaList = text => String(text ?? '').split(',').map(entry => entry.trim()).filter(Boolean);
const SEARCH_NUMBERS = Object.freeze({member_limit: [100, 100], entity_limit: [100, 50], neighbor_limit: [50, 20]});

/** The GC1 payload of the search form values, or `{errors}` (the field names that show `graph.search.range`). A list field splits on
 * `,`, trims each entry and drops empty entries (at most 10 entries of at most 100 code points). A blank date is null, a date has at
 * most 40 code points; a blank number takes its default, another number is plain decimal digits in its range. `text` has at most
 * 500 code points and is sent unchanged. */
export function parseSearchForm(values) {
  const errors = [], payload = {};
  const text = String(values.text ?? '');
  if (codePoints(text) > 500) errors.push('text');
  payload.text = text;
  for (const key of ['platforms', 'namespaces']) {
    const list = commaList(values[key]);
    if (list.length > 10 || list.some(entry => codePoints(entry) > 100)) errors.push(key);
    payload[key] = list;
  }
  payload.kinds = KINDS.filter(kind => Array.isArray(values.kinds) && values.kinds.includes(kind));
  for (const key of ['captured_from', 'captured_to']) {
    const value = String(values[key] ?? '').trim();
    if (codePoints(value) > 40) errors.push(key);
    payload[key] = value === '' ? null : value;
  }
  for (const [key, [maximum, fallback]] of Object.entries(SEARCH_NUMBERS)) {
    const value = String(values[key] ?? '').trim();
    if (value === '') { payload[key] = fallback; continue; }
    if (!/^[1-9][0-9]{0,3}$/.test(value) || Number(value) > maximum) errors.push(key);
    payload[key] = Number(value);
  }
  payload.include_synthetic = values.include_synthetic === true;
  return errors.length ? Object.freeze({errors: Object.freeze(errors)}) : Object.freeze({payload: Object.freeze(payload)});
}

const FILTER_NUMBERS = Object.freeze({max_hops: 3, node_limit: 100, relationship_limit: 50, work_limit: 5000});
const FILTER_LISTS = Object.freeze({
  kind: value => Object.hasOwn(GRAPH_KIND_TEXT, value),
  platform: value => codePoints(value) <= 100,
  namespace: value => codePoints(value) <= 100,
  predicate: value => Object.hasOwn(GRAPH_PREDICATE_TEXT, value),
  basis: value => Object.hasOwn(GRAPH_BASIS_TEXT, value),
  observation: value => UUID.test(value),
});

/** The PR filter keys of the filter panel values, or `{errors}` (the fields that show `graph.filters.range`). A number is plain
 * decimal digits with no leading zero in the S17 range; a blank number or list sends no key; `direction` is blank or a direction.
 * The panel never sends `scan_bound`, `projection_member_limit` or `byte_limit`. */
export function parseFilterForm(values) {
  const errors = [], filters = {};
  for (const [key, maximum] of Object.entries(FILTER_NUMBERS)) {
    const value = String(values[key] ?? '').trim();
    if (value === '') continue;
    if (!/^[1-9][0-9]{0,3}$/.test(value) || Number(value) > maximum) errors.push(key);
    else filters[key] = value;
  }
  const direction = String(values.direction ?? '');
  if (direction !== '' && !Object.hasOwn(GRAPH_DIRECTION_TEXT, direction)) errors.push('direction');
  else if (direction !== '') filters.direction = direction;
  for (const [key, valid] of Object.entries(FILTER_LISTS)) {
    const list = commaList(values[key]);
    if (list.length > 10 || !list.every(valid)) errors.push(key);
    else if (list.length) filters[key] = list;
  }
  return errors.length ? Object.freeze({errors: Object.freeze(errors)}) : Object.freeze({filters: Object.freeze(filters)});
}

/** The PR query string of a `read` effect: each key once in key order, a list key once for each value. */
export function pageQuery(query) {
  const params = new URLSearchParams();
  for (const key of Object.keys(query).sort()) for (const value of [query[key]].flat()) params.append(key, String(value));
  return params.toString();
}

// Values (AC8, AC10, AC11) ------------------------------------------------------------------------------------------------------

/** The href of a source reference: only an absolute `http` or `https` URL with a host and no user information (the base
 * `views.source_link` rule); null for each other value. */
export function sourceHref(value) {
  if (typeof value !== 'string' || !/^https?:\/\//i.test(value)) return null;
  let url;
  try { url = new URL(value); } catch { return null; }
  return ['http:', 'https:'].includes(url.protocol) && url.hostname && !url.username && !url.password ? value : null;
}

const ENTITY = GRAPH_DISPLAY.entity, RELATIONSHIP = GRAPH_DISPLAY.relationship;
/** The entity kind code leaf (the identity is an `exact` choice of two records, so the kind shows through its own code leaf). */
const KIND_LEAF = GRAPH_DISPLAY.page.fields.traversal.fields.kinds.item;
const at = (kind, value, ...path) => graphDisplayAt(kind, value, path);
/** The shape of an entity kind (AC11): account circle, content rectangle, brand and product diamond, another value `unknown` (a
 * rectangle with its code text). */
export function entityShape(value) {
  const kind = plain(value) && plain(value.identity) ? value.identity.kind : undefined;
  return {account: 'circle', content: 'rectangle', brand: 'diamond', product: 'diamond'}[typeof kind === 'string' && Object.hasOwn(GRAPH_KIND_TEXT, kind) ? kind : ''] ?? 'unknown';
}
/** The line of a relationship basis (AC11): observed solid, derived dashed, human dotted, another value `plain` (solid, with its code
 * text as a label). */
export function relationshipLine(value) {
  const basis = plain(value) ? value.basis : undefined;
  return typeof basis === 'string' && Object.hasOwn(GRAPH_BASIS_TEXT, basis) ? {observed: 'solid', derived: 'dashed', human: 'dotted'}[basis] : 'plain';
}

const STATE_TEXT = Object.freeze({
  selected: tr => tr.t('graph.state.selected'), pinned: tr => tr.t('graph.state.pinned'), expanded: tr => tr.t('graph.state.expanded'),
  failed: tr => tr.t('graph.state.failed'), restart: tr => tr.t('graph.state.restart'),
});
/** The identity part of an entity name: its label and its identity text. Two entities with one label have different names. */
const entityTitle = (tr, value) => `${at(ENTITY, value, 'label').text(tr)}, ${at(ENTITY, value, 'identity').text(tr)}`;
/** The accessible name of an entity (AC10): label, identity text and the state words that apply. */
export function entityName(tr, value, states = []) {
  return [entityTitle(tr, value), ...states.map(name => STATE_TEXT[name](tr))].join(', ');
}
/** The accessible name of a relationship (AC10): the source name, the predicate text, the basis text and the target name. */
export function relationshipName(tr, value, source, target) {
  const end = entity => (entity === undefined ? tr.t('graph.inspector.notShown') : entityTitle(tr, entity));
  return [end(source), at(RELATIONSHIP, value, 'predicate').text(tr), at(RELATIONSHIP, value, 'basis').text(tr), end(target)].join(', ');
}

// Fixed texts: finite maps of literal catalog keys. ------------------------------------------------------------------------------

const ANNOUNCE_TEXT = Object.freeze({
  'graph.announce.loading': tr => tr.t('graph.announce.loading'),
  'graph.announce.added': (tr, e) => tr.t('graph.announce.added', {entities: e.entities, relationships: e.relationships}),
  'graph.announce.retried': tr => tr.t('graph.announce.retried'),
  'graph.announce.truncated': tr => tr.t('graph.announce.truncated'),
  'graph.announce.removed': (tr, e) => tr.t('graph.announce.removed', {count: e.count}),
  'graph.announce.failed': tr => tr.t('graph.announce.failed'),
  'graph.announce.withheld': tr => tr.t('graph.announce.withheld'),
  'graph.announce.collapsed': tr => tr.t('graph.announce.collapsed'),
  'graph.announce.unavailable': tr => tr.t('graph.announce.unavailable'),
  'graph.announce.replay': (tr, e) => tr.t('graph.announce.replay', {added: e.added, removed: e.removed}),
  'graph.notice.clientBound': tr => tr.t('graph.notice.clientBound'),
  'graph.notice.notRoot': tr => tr.t('graph.notice.notRoot'),
});
const CONTROL_TEXT = Object.freeze({
  loadMore: tr => tr.t('graph.branch.loadMore'), retry: tr => tr.t('graph.branch.retry'), reload: tr => tr.t('graph.branch.reload'),
  collapse: tr => tr.t('graph.branch.collapse'), expand: tr => tr.t('graph.branch.expand'), select: tr => tr.t('graph.list.select'),
  pin: tr => tr.t('graph.inspector.pin'), unpin: tr => tr.t('graph.inspector.unpin'),
});
const SEARCH_FIELDS = Object.freeze([
  ['text', tr => tr.t('graph.search.text'), 'text'], ['platforms', tr => tr.t('graph.search.platforms'), 'text'],
  ['namespaces', tr => tr.t('graph.search.namespaces'), 'text'], ['captured_from', tr => tr.t('graph.search.capturedFrom'), 'text'],
  ['captured_to', tr => tr.t('graph.search.capturedTo'), 'text'], ['member_limit', tr => tr.t('graph.search.memberLimit'), 'number'],
  ['entity_limit', tr => tr.t('graph.search.entityLimit'), 'number'], ['neighbor_limit', tr => tr.t('graph.search.neighborLimit'), 'number']]);
const SEARCH_DEFAULT = Object.freeze({member_limit: '100', entity_limit: '50', neighbor_limit: '20'});
const SEARCH_NOTES = Object.freeze([tr => tr.t('graph.search.budgetNote'), tr => tr.t('graph.search.rankingNote'),
  tr => tr.t('graph.search.workNote'), tr => tr.t('graph.search.filterNote'), tr => tr.t('graph.search.emptyNote')]);
const FILTER_FIELDS = Object.freeze([
  ['max_hops', tr => tr.t('graph.filters.maxHops')], ['node_limit', tr => tr.t('graph.filters.nodeLimit')],
  ['relationship_limit', tr => tr.t('graph.filters.relationshipLimit')], ['work_limit', tr => tr.t('graph.filters.workLimit')],
  ['kind', tr => tr.t('graph.filters.kinds')], ['platform', tr => tr.t('graph.filters.platforms')],
  ['namespace', tr => tr.t('graph.filters.namespaces')], ['predicate', tr => tr.t('graph.filters.predicates')],
  ['basis', tr => tr.t('graph.filters.bases')], ['observation', tr => tr.t('graph.filters.observations')]]);
const CAMERA_BUTTONS = Object.freeze([
  ['zoomIn', tr => tr.t('graph.camera.zoomIn'), 'zoom'], ['zoomOut', tr => tr.t('graph.camera.zoomOut'), 'zoom'],
  ['fit', tr => tr.t('graph.camera.fit'), 'fit'], ['reset', tr => tr.t('graph.camera.reset'), 'resetCamera'],
  ['panLeft', tr => tr.t('graph.camera.panLeft'), 'pan'], ['panRight', tr => tr.t('graph.camera.panRight'), 'pan'],
  ['panUp', tr => tr.t('graph.camera.panUp'), 'pan'], ['panDown', tr => tr.t('graph.camera.panDown'), 'pan'],
  ['relayout', tr => tr.t('graph.camera.relayout'), 'relayout'], ['resetPositions', tr => tr.t('graph.camera.resetPositions'), 'resetPositions']]);
const LAYOUT_TEXT = Object.freeze({relationship: tr => tr.t('graph.layout.relationship'), compact: tr => tr.t('graph.layout.compact')});
const PAGE_PARTS = Object.freeze(['result_statement', 'traversal_coverage', 'current_coverage', 'bounds', 'limitations']);
const PAGE_PART_TITLE = Object.freeze({result_statement: tr => tr.t('graph.result.title'), traversal_coverage: tr => tr.t('graph.coverage.title'),
  current_coverage: tr => tr.t('graph.current.title'), bounds: tr => tr.t('graph.coverage.title'), limitations: tr => tr.t('graph.limitations.title')});
const REACHED = Object.freeze(['hop_limit_reached', 'node_limit_reached', 'relationship_limit_reached', 'work_limit_reached']);

/** The text of a failed target (R8): its page status, the unreadable page text, the withheld text or the API error text. */
function failureText(tr, code) {
  if (code === 'stored_state_unreadable') return graphDisplay(GRAPH_DISPLAY.page.fields.status, code).text(tr);
  if (code === 'page_unreadable' || code === 'branch_unreadable') return tr.t('graph.branch.unreadable');
  if (code === 'withheld') return graphDisplay(GRAPH_DISPLAY.withheld, code).text(tr);
  return errorText({code}, tr);
}

// Inspector (AC8): registered renderers of the shared inspector. ----------------------------------------------------------------

/** One labelled value of the S18 display: the label as its own element, then the value with its codes in `data-value`. */
function line(part, labelFn, shown, attributes = {}) {
  const row = part.make('p', attributes);
  row.append(part.text('span', labelFn, {'data-graph-label': ''}), part.text('span', tr => shown.text(tr), graphDisplayAttributes(shown)));
  return row;
}
function sourceLink(part, value) {
  const href = sourceHref(value);
  return href ? part.text('a', tr => tr.t('graph.inspector.source'), {href, target: '_blank', rel: 'noopener noreferrer', 'data-graph-source': ''})
    : part.text('p', tr => tr.t('graph.inspector.sourceUnavailable'), {'data-graph-source': UNAVAILABLE});
}
function placeholder(part, payload) {
  part.add(part.text('h3', payload.kind === 'relationship' ? tr => tr.t('graph.inspector.relationship') : tr => tr.t('graph.inspector.entity')),
    part.text('p', tr => tr.t('graph.inspector.unavailable'), {'data-graph-inspector': UNAVAILABLE}));
}
function button(part, fn, action, attributes = {}) {
  const node = part.text('button', fn, {type: 'button', ...attributes});
  node.addEventListener('click', action);
  return node;
}
function supportList(part, supports) {
  const items = part.make('ul', {'data-graph-support': ''});
  for (const support of Array.isArray(supports) ? supports : []) {
    const item = part.make('li');
    item.append(part.text('p', tr => graphDisplay(ENTITY.fields.support.item, support).text(tr), graphDisplayAttributes(graphDisplay(ENTITY.fields.support.item, support))),
      sourceLink(part, plain(support) ? support.source_reference : null));
    items.append(item);
  }
  return items;
}

/** Two attribute items with one field and different values (AC8): the field and the value texts, for `graph.inspector.conflict`. */
export function attributeConflicts(attributes) {
  const byField = new Map();
  for (const item of Array.isArray(attributes) ? attributes : []) {
    if (!plain(item) || typeof item.field !== 'string') continue;
    const values = byField.get(item.field) ?? [];
    if (!values.some(value => JSON.stringify(value) === JSON.stringify(item.value))) values.push(item.value);
    byField.set(item.field, values);
  }
  return [...byField].filter(([, values]) => values.length > 1).map(([field, values]) => ({field, values}));
}

function renderEntityInspector(payload, part) {
  if (payload.state === 'none') { part.add(part.text('p', tr => tr.t('graph.inspector.none'), {'data-graph-inspector': 'none'})); return; }
  if (payload.state !== 'shown') { placeholder(part, {kind: 'entity'}); return; }
  const value = payload.value;
  const section = part.make('section', {'data-graph-inspector': 'entity'});
  section.append(part.text('h3', tr => at(ENTITY, value, 'label').text(tr), graphDisplayAttributes(at(ENTITY, value, 'label'))),
    line(part, tr => tr.t('graph.inspector.identity'), at(ENTITY, value, 'identity'), {'data-graph-identity': ''}),
    part.text('p', tr => tr.t('graph.inspector.labelBasis', {basis: at(ENTITY, value, 'basis').text(tr)}), graphDisplayAttributes(at(ENTITY, value, 'basis'))),
    part.text('p', tr => entityName(tr, value, payload.states), {'data-graph-name': ''}));
  const controls = part.make('p', {'data-graph-controls': ''});
  for (const [control, action] of payload.controls) controls.append(button(part, CONTROL_TEXT[control], action, {'data-graph-control': control}));
  section.append(controls);
  for (const [key, title] of [['attributes', tr => tr.t('graph.inspector.attributes')], ['metrics', tr => tr.t('graph.inspector.metrics')],
    ['unknowns', tr => tr.t('graph.inspector.unknowns')], ['catalogs', tr => tr.t('graph.inspector.catalogs')], ['aliases', tr => tr.t('graph.inspector.aliases')]]) {
    const shown = at(ENTITY, value, key);
    section.append(line(part, title, shown, {'data-graph-part': key}));
  }
  for (const conflict of attributeConflicts(value.attributes)) {
    const field = graphDisplay(ENTITY.fields.attributes.item.fields.field, conflict.field);
    const values = conflict.values.map(item => graphDisplay(ENTITY.fields.attributes.item.fields.value, item));
    section.append(part.text('p', tr => `${field.text(tr)}: ${tr.t('graph.inspector.conflict', {values: values.map(shown => shown.text(tr)).join(' | ')})}`,
      {'data-graph-conflict': ''}));
  }
  section.append(part.text('h4', tr => tr.t('graph.inspector.relationships', {hops: payload.hops})));
  const related = part.make('ul', {'data-graph-related': ''});
  for (const item of payload.related) {
    const entry = part.make('li');
    entry.append(button(part, tr => item.name(tr), item.select, {'data-graph-select': `r:${item.id}`}));
    related.append(entry);
  }
  section.append(related, part.text('h4', tr => tr.t('graph.inspector.support')), supportList(part, value.support));
  part.add(section);
}

function renderRelationshipInspector(payload, part) {
  if (payload.state !== 'shown') { placeholder(part, {kind: 'relationship'}); return; }
  const value = payload.value;
  const section = part.make('section', {'data-graph-inspector': 'relationship'});
  section.append(part.text('h3', tr => tr.t('graph.inspector.relationship')),
    part.text('p', tr => payload.name(tr), {'data-graph-name': ''}),
    line(part, GRAPH_LABEL_TEXT.relationship_id, at(RELATIONSHIP, value, 'relationship_id')));
  const ends = part.make('p', {'data-graph-endpoints': ''});
  for (const end of payload.ends) {
    ends.append(end.select ? button(part, tr => end.name(tr), end.select, {'data-graph-select': `e:${end.id}`})
      : part.text('span', tr => tr.t('graph.inspector.notShown')));
  }
  section.append(ends,
    line(part, GRAPH_LABEL_TEXT.predicate, at(RELATIONSHIP, value, 'predicate')),
    line(part, GRAPH_LABEL_TEXT.basis, at(RELATIONSHIP, value, 'basis')));
  if (value.assertion_id !== undefined && value.assertion_id !== null) {
    section.append(part.text('p', tr => tr.t('graph.inspector.assertion', {id: at(RELATIONSHIP, value, 'assertion_id').text(tr)})));
  }
  if (value.interpretation !== undefined && value.interpretation !== null) section.append(line(part, tr => tr.t('graph.inspector.interpretation'), at(RELATIONSHIP, value, 'interpretation')));
  if (value.catalog !== undefined && value.catalog !== null) section.append(line(part, tr => tr.t('graph.inspector.catalogRecord'), at(RELATIONSHIP, value, 'catalog')));
  section.append(line(part, tr => tr.t('graph.inspector.supportDates'), at(RELATIONSHIP, value, 'support'), {'data-graph-part': 'support'}));
  const reference = plain(value.support) ? value.support.source_reference : plain(value.interpretation) ? value.interpretation.source_reference : null;
  section.append(sourceLink(part, reference));
  part.add(section);
}

registerInspectorKind('graph_entity', renderEntityInspector);
registerInspectorKind('graph_relationship', renderRelationshipInspector);

// The screen --------------------------------------------------------------------------------------------------------------------

const reducedMotion = () => globalThis.matchMedia?.('(prefers-reduced-motion: reduce)').matches === true;

/** Mount the graph screen. `inspector` is the mounted workspace (`inspect(kind, payload)`); `motion()` is true for reduced motion;
 * `frame` and `now` drive the ≤ 300 ms camera animation of Fit and Reset (no frame with reduced motion). */
export function mountGraph({document, api, translator, freshness, history = globalThis.history, location = globalThis.location,
  events = globalThis.window, inspector = null, motion = reducedMotion, frame = callback => globalThis.requestAnimationFrame?.(callback),
  now = () => globalThis.performance?.now() ?? Date.now()}) {
  const mount = document.querySelector('[data-graph-screen]');
  if (!mount) return Object.freeze({route() {}, close() {}});
  const tr = translator;
  let state = initialState(), closed = false, view = null, viewSearch = null, opening = false, fitted = null;
  const controllers = new Map(), waiters = [];
  let command = {handle: null, sent: null}, lastSent = null, focusedEntity = null, announcement = null, shownCamera = null;

  const make = (tag, attributes = {}, namespace = null) => {
    const node = namespace && document.createElementNS ? document.createElementNS(namespace, tag) : document.createElement(tag);
    for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
    return node;
  };
  // R9 (S18-R3-C6): only the static elements that the mount builds once keep a label function (`staticText`), and a locale change runs
  // them again. A dynamic region is built again by `render`, also on a locale change, so its elements (`text`) keep no label function:
  // no element that left the screen keeps a closure over a governed value.
  const labels = [];
  const text = (tag, fn, attributes = {}, namespace = null) => { const node = make(tag, attributes, namespace); node.textContent = fn(tr); return node; };
  const staticText = (tag, fn, attributes = {}, namespace = null) => { const node = text(tag, fn, attributes, namespace); labels.push([node, fn]); return node; };
  const part = (name, tag = 'section') => make(tag, {[`data-graph-${name}`]: ''});

  // Search form (AC3) ---------------------------------------------------------------------------------------------------------
  const form = part('search', 'form');
  form.setAttribute('novalidate', '');
  const inputs = {};
  form.append(staticText('p', tr => tr.t('graph.search.intro')), staticText('p', tr => tr.t('graph.search.creatorNote')));
  for (const [name, labelFn, type] of SEARCH_FIELDS) {
    const label = make('label');
    inputs[name] = make('input', {name, type: 'text', ...(type === 'number' ? {inputmode: 'numeric'} : {})});
    inputs[name].value = SEARCH_DEFAULT[name] ?? '';
    label.append(staticText('span', labelFn), inputs[name], make('span', {'data-graph-field-error': name}));
    form.append(label);
  }
  const kinds = make('fieldset');
  kinds.append(staticText('legend', tr => tr.t('graph.search.kinds')));
  const kindBoxes = {};
  for (const kind of KINDS) {
    const label = make('label');
    kindBoxes[kind] = make('input', {type: 'checkbox', name: 'kinds', value: kind});
    label.append(kindBoxes[kind], staticText('span', GRAPH_KIND_TEXT[kind]));
    kinds.append(label);
  }
  const synthetic = make('input', {type: 'checkbox', name: 'include_synthetic'});
  const syntheticLabel = make('label');
  syntheticLabel.append(synthetic, staticText('span', tr => tr.t('graph.search.synthetic')));
  form.append(kinds, syntheticLabel);
  for (const note of SEARCH_NOTES) form.append(staticText('p', note, {'data-graph-note': ''}));
  const submit = staticText('button', tr => tr.t('graph.search.submit'), {type: 'submit', 'data-graph-control': 'newSearch'});
  const formStatus = make('div', {'data-graph-search-status': '', role: 'status'});
  form.append(submit, formStatus);

  // Header, status, filters, camera, canvas, targets, list and the live region. --------------------------------------------------
  const status = make('p', {'data-graph-status': ''});
  const header = part('header');
  const filters = part('filters', 'form');
  filters.setAttribute('novalidate', '');
  const filterInputs = {};
  filters.append(staticText('h2', tr => tr.t('graph.filters.title')), staticText('p', tr => tr.t('graph.filters.intro')));
  for (const [name, labelFn] of FILTER_FIELDS) {
    const label = make('label');
    filterInputs[name] = make('input', {name, type: 'text'});
    label.append(staticText('span', labelFn), filterInputs[name], make('span', {'data-graph-field-error': name}));
    filters.append(label);
  }
  const directionLabel = make('label');
  filterInputs.direction = make('select', {name: 'direction'});
  const anyDirection = staticText('option', tr => tr.t('graph.filters.directionAny'), {value: ''});
  filterInputs.direction.append(anyDirection);
  for (const direction of Object.keys(GRAPH_DIRECTION_TEXT)) filterInputs.direction.append(staticText('option', GRAPH_DIRECTION_TEXT[direction], {value: direction}));
  filterInputs.direction.value = '';
  directionLabel.append(staticText('span', tr => tr.t('graph.filters.direction')), filterInputs.direction);
  const applyFilters = staticText('button', tr => tr.t('graph.filters.apply'), {type: 'submit', 'data-graph-control': 'filters'});
  const filterStatus = make('p', {'data-graph-filter-status': '', role: 'status'});
  filters.append(directionLabel, staticText('p', tr => tr.t('graph.filters.note')), applyFilters, filterStatus);

  const camera = part('camera');
  camera.append(staticText('h2', tr => tr.t('graph.camera.title')));
  const cameraButtons = {};
  for (const [name, labelFn] of CAMERA_BUTTONS) {
    cameraButtons[name] = staticText('button', labelFn, {type: 'button', 'data-graph-camera-control': name});
    camera.append(cameraButtons[name]);
  }
  const layoutSelect = make('select', {'data-graph-layout': ''});
  for (const mode of Object.keys(LAYOUT_TEXT)) layoutSelect.append(staticText('option', LAYOUT_TEXT[mode], {value: mode}));
  const layoutLabel = make('label');
  layoutLabel.append(staticText('span', tr => tr.t('graph.camera.layout')), layoutSelect);
  camera.append(layoutLabel);

  const canvas = make('svg', {'data-graph-canvas': '', tabindex: '0', role: 'group'}, SVG);
  const canvasLabel = () => canvas.setAttribute('aria-label', tr.t('graph.canvas.label'));
  canvasLabel();
  const world = make('g', {'data-graph-world': ''}, SVG);
  canvas.append(world);
  const targetsPanel = part('targets');
  const list = part('list');
  const live = make('p', {'data-graph-live': '', 'aria-live': 'polite', role: 'status'});
  const errorTitle = staticText('h2', tr => tr.t('graph.error.title'), {'data-graph-error-title': '', hidden: ''});
  // P16: a new entity search starts from the empty screen (a page load without the search key).
  const newSearch = staticText('a', tr => tr.t('graph.search.new'), {href: location.pathname, 'data-graph-new-search': '', hidden: ''});
  mount.append(newSearch, form, errorTitle, status, header, filters, camera, canvas, targetsPanel, list, live);

  // Dispatch and effects -------------------------------------------------------------------------------------------------------
  function dispatch(event) {
    if (closed && event.type !== 'close') return;
    const result = reduce(state, event);
    const changed = result.state !== state;
    state = result.state;
    for (const effect of result.effects) perform(effect);
    const said = result.effects.filter(effect => effect.type === 'announce' && ANNOUNCE_TEXT[effect.key]);
    // One live text for each event: the announcements of its effects in order.
    if (said.length) announce(said);
    if (changed || result.effects.length) { syncView(); settle(); render(event); }
    // AC7 (S18-R2-C1): an applied ordinary page bounds the lease of the view after this event is on the screen; the view can then
    // withhold at once (an earlier deadline that passed, invalid metadata or a withheld page, E63), which dispatches `withhold`.
    for (const effect of result.effects) if (effect.type === 'lease' && viewSearch === state.search?.id) view?.shorten(effect.envelope);
  }

  function perform(effect) {
    if (effect.type === 'read') read(effect);
    else if (effect.type === 'abort') { controllers.get(effect.token)?.abort(); controllers.delete(effect.token); }
    else if (effect.type === 'history') {
      const select = effect.select ?? null;
      history.pushState(null, '', graphUrl(location.pathname, {search: effect.search, select, locale: localeKey()}));
    } else if (effect.type === 'focus') pendingFocus = true;
  }
  let pendingFocus = false;
  const localeKey = () => { const values = new URLSearchParams(location.search).getAll('locale'); return values.length === 1 ? values[0] : null; };

  function read(effect) {
    const controller = new AbortController();
    controllers.set(effect.token, controller);
    const done = (type, envelope) => {
      if (controllers.get(effect.token) !== controller) return;
      controllers.delete(effect.token);
      dispatch(envelope === null ? {type: 'lost', token: effect.token} : {type, token: effect.token, envelope});
    };
    if (effect.kind === 'command') {
      api.request(command.handle, {signal: controller.signal}).then(envelope => {
        // A 200 result ends this request ID; a refusal, a 503 or a lost result keeps it for an exact resend (AC3, S18-G5).
        if (envelope?.kind === 'command') command = {handle: null, sent: null};
        done('searchResult', envelope);
      });
      return;
    }
    const path = effect.kind === 'header' ? `/graph/searches/${effect.search}` : `/graph/searches/${effect.search}/pages?${pageQuery(effect.query)}`;
    api.read(path, {signal: controller.signal}).then(envelope => done(effect.kind === 'header' ? 'header' : 'response', envelope));
  }

  function announce(effects) {
    announcement = tr => effects.map(effect => ANNOUNCE_TEXT[effect.key](tr, effect)).join(' ');
    live.textContent = announcement(tr);
  }

  // Freshness (AC7): one view `graph:<search_id>` after GR1 applies; its read is the R10 replay. --------------------------------
  function syncView() {
    const id = state.search?.header ? state.search.id : null;
    if (id === viewSearch) return;
    view?.close();
    view = null;
    viewSearch = id;
    for (const resolve of waiters.splice(0)) resolve(null);
    if (id === null) return;
    opening = true;
    view = freshness.open({key: `graph:${id}`, read: replayRead, show: () => render(), withhold: outcome => {
      if (opening || closed || outcome.key !== `graph:${viewSearch}` || ['closed', 'navigation'].includes(outcome.reason)) return;
      dispatch({type: 'withhold', reason: WITHHOLD_REASONS.includes(outcome.reason) ? outcome.reason : UNAVAILABLE});
    }});
    opening = false;
    view.refresh('explicit');
  }
  function replayRead({signal}) {
    return new Promise(resolve => {
      waiters.push(resolve);
      signal?.addEventListener('abort', () => { const index = waiters.indexOf(resolve); if (index >= 0) waiters.splice(index, 1); resolve(null); }, {once: true});
      dispatch({type: 'revalidate'});
      settle();
    });
  }
  /** Give each waiting freshness read the envelope of the replay that ended (R10). A failed replay is an error or `withheld`
   * envelope, so freshness never renews the lease of a failed replay. */
  function settle() {
    if (state.replay !== null || state.replayResult === null || !waiters.length) return;
    const {ok, envelope} = state.replayResult;
    const result = ok || envelope?.kind === 'error' || envelope?.content_state === 'withheld' ? envelope
      : {kind: 'error', content_state: 'source_free', data: {}, error: {code: null, retry_kind: RETRY.SAME_READ}};
    for (const resolve of waiters.splice(0)) resolve(result);
    if (ok && fitted !== state.search?.id) { fitted = state.search.id; dispatch({type: 'fit', ...viewport()}); }
  }

  // Render ---------------------------------------------------------------------------------------------------------------------
  const viewport = () => ({width: canvas.clientWidth > 0 ? canvas.clientWidth : 800, height: canvas.clientHeight > 0 ? canvas.clientHeight : 480});
  let offerSet = new Set();
  const has = (control, target = null) => offerSet.has(`${control}\u0000${target}`);

  function render(event = null) {
    if (closed) return;
    const focused = document.activeElement ?? null;
    const focusInside = focused && focused !== canvas && contains(mount, focused);
    offerSet = new Set(offers(state).map(item => `${item.control}\u0000${item.target}`));
    const shown = visible(state);
    const withheld = state.withheld !== null;
    toggle(form, !withheld);
    toggle(newSearch, Boolean(state.search) && has('newSearch'));
    submit.disabled = !has('newSearch') || state.command !== null;
    renderFormStatus();
    renderStatus(withheld);
    toggle(header, Boolean(state.search) && !withheld);
    renderHeader();
    toggle(filters, Boolean(state.search) && !withheld);
    applyFilters.disabled = !has('filters');
    toggle(camera, Boolean(state.search));
    for (const [name, , control] of CAMERA_BUTTONS) cameraButtons[name].disabled = !has(control);
    layoutSelect.disabled = !has('layoutMode');
    layoutSelect.value = state.layout;
    toggle(canvas, Boolean(state.search));
    renderCanvas(shown, event);
    toggle(targetsPanel, Boolean(state.search) && !withheld);
    renderTargets(shown);
    toggle(list, Boolean(state.search) && !withheld);
    renderList(shown);
    renderInspector(shown);
    if ((pendingFocus || focusInside) && !connected(focused)) canvas.focus?.();
    pendingFocus = false;
  }
  const toggle = (node, show) => { if (show) node.removeAttribute('hidden'); else node.setAttribute('hidden', ''); };
  const contains = (root, node) => { for (let item = node; item; item = item.parentNode) if (item === root) return true; return false; };
  const connected = node => node && (node.isConnected ?? contains(document.body ?? mount, node));

  function renderFormStatus() {
    formStatus.replaceChildren();
    if (state.command) { formStatus.append(text('p', tr => tr.t('graph.search.sending'))); return; }
    const error = state.commandError;
    if (!error) return;
    if ([RETRY.SAME_READ, RETRY.UNKNOWN_EXTERNAL_RESPONSE].includes(error.retryKind) && command.handle) {
      const resend = text('button', tr => tr.t('graph.search.resend'), {type: 'button', 'data-graph-control': 'resend'});
      resend.addEventListener('click', () => send(lastSent));
      formStatus.append(text('p', tr => tr.t('graph.search.uncertain'), {role: 'alert'}), resend);
      return;
    }
    const reason = typeof error.reason === 'string' ? graphDisplay(GRAPH_DISPLAY.error.fields.reason, error.reason) : null;
    formStatus.append(text('p', tr => `${reason ? reason.text(tr) : errorText({code: error.code}, tr)} ${tr.t('graph.search.retry')}`,
      {role: 'alert', 'data-graph-reason': error.reason ?? ''}));
  }

  function renderStatus(withheld) {
    status.replaceChildren();
    toggle(errorTitle, false);
    if (withheld) { status.append(text('span', tr => graphDisplay(GRAPH_DISPLAY.withheld, state.withheld).text(tr), {'data-graph-withheld': state.withheld})); return; }
    const search = state.search;
    if (!search) return;
    const seed = state.targets[SEED];
    if (search.headerToken !== null && !search.header) status.append(text('span', tr => tr.t('graph.header.loading')));
    else if (search.headerUnreadable) status.append(text('span', tr => tr.t('graph.header.unreadable'), {'data-graph-header-state': 'unreadable'}));
    else if (search.header && !state.shown && seed?.failed) {
      // R8 (S18-GF4, P72): the failed first seed read is the error state F4 of the screen: the title, the code text and the control.
      toggle(errorTitle, true);
      const code = seed.failed.code;
      status.append(text('span', tr => failureText(tr, code), {'data-graph-seed-state': 'failed'}));
      for (const control of ['retry', 'reload']) if (has(control, SEED)) status.append(controlButton(control, SEED));
    } else if (search.headerFailed) {
      toggle(errorTitle, true);
      const code = search.headerFailed.code;
      status.append(text('span', tr => (code === ERROR.NOT_FOUND ? tr.t('graph.header.notFound') : errorText({code}, tr)), {'data-graph-header-state': 'failed'}));
      for (const control of ['retry', 'reload']) if (has(control, SEED)) status.append(controlButton(control, SEED));
    }
  }

  function renderHeader() {
    header.replaceChildren();
    const data = state.search?.header ? state.search.data : null;
    if (!data) return;
    const H = GRAPH_DISPLAY.header;
    header.append(text('h2', tr => tr.t('graph.header.title')),
      text('p', tr => tr.t('graph.header.saved', {time: at(H, data, 'created_at').text(tr), actor: at(H, data, 'producer', 'actor_id').text(tr),
        kind: at(H, data, 'producer', 'kind').text(tr)}), graphDisplayAttributes(at(H, data, 'producer', 'kind'))),
      text('p', tr => tr.t('graph.header.method', {method: at(H, data, 'method_version').text(tr)})),
      text('p', tr => tr.t('graph.header.traversalMethod', {method: at(H, data, 'traversal_method_version').text(tr)})),
      text('p', tr => tr.t('graph.header.selectionMethod', {method: at(H, data, 'selection_method_version').text(tr)})));
    if (typeof data.query_result_id === 'string' && UUID.test(data.query_result_id)) {
      const href = `/knowledge/results/${data.query_result_id}${data.include_synthetic === true ? '?include_synthetic=yes' : ''}`;
      header.append(text('a', tr => tr.t('graph.header.originalSelection'), {href, 'data-graph-original': ''}));
    }
    const scope = at(H, data, 'scope');
    const filtersLine = make('p', {'data-graph-original-filters': ''});
    filtersLine.append(text('span', tr => tr.t('graph.header.filters')), text('span', tr => scope.text(tr), graphDisplayAttributes(scope)));
    header.append(filtersLine, text('p', tr => tr.t('graph.note.identity')));
    if (data.include_synthetic === true) header.append(text('p', tr => tr.t('graph.note.synthetic'), {'data-graph-synthetic': ''}));
  }

  // Canvas (AC9, AC10, AC11) ---------------------------------------------------------------------------------------------------
  function statesOf(id) {
    const result = [];
    if (state.selection?.kind === 'entity' && state.selection.id === id) result.push('selected');
    if (state.geometry[id]?.pinned) result.push('pinned');
    const branch = state.order.map(key => state.targets[key]).find(item => item.root === id);
    if (branch) result.push('expanded');
    if (branch?.failed) result.push('failed');
    if (branch?.restart) result.push('restart');
    return result;
  }

  function renderCanvas(shown, event) {
    world.replaceChildren();
    const animate = event && ['fit', 'resetCamera', 'resetPositions'].includes(event.type) && !motion();
    placeWorld(animate);
    if (state.withheld !== null) return;
    const where = positions(state);
    for (const [id, value] of shown.relationships) {
      const from = where[value.source], to = where[value.target];
      if (!from || !to) continue;
      const kind = relationshipLine(value);
      const edge = make('g', {'data-graph-edge': id, 'data-line': kind, 'aria-label': relationshipName(tr, value, shown.entities.get(value.source), shown.entities.get(value.target))}, SVG);
      edge.append(make('line', {x1: String(from.x), y1: String(from.y), x2: String(to.x), y2: String(to.y)}, SVG));
      const basis = at(RELATIONSHIP, value, 'basis');
      const words = [at(RELATIONSHIP, value, 'predicate').text(tr), ...(kind === 'plain' ? [basis.text(tr)] : [])].join(', ');
      const label = make('text', {x: String((from.x + to.x) / 2), y: String((from.y + to.y) / 2), 'data-graph-edge-label': ''}, SVG);
      label.textContent = words;
      edge.append(label);
      if (state.selection?.kind === 'relationship' && state.selection.id === id) edge.setAttribute('data-selected', '');
      world.append(edge);
    }
    for (const [id, value] of shown.entities) {
      const at0 = where[id];
      if (!at0) continue;
      const shape = entityShape(value);
      const names = statesOf(id);
      const node = make('g', {'data-graph-node': id, 'data-shape': shape, tabindex: '-1', role: 'button', transform: `translate(${at0.x} ${at0.y})`,
        'aria-label': entityName(tr, value, names)}, SVG);
      for (const name of names) node.setAttribute(`data-${name}`, '');
      node.append(shapeElement(shape));
      const label = make('text', {y: String(NODE_RADIUS + 16), 'data-graph-node-label': ''}, SVG);
      label.textContent = at(ENTITY, value, 'label').text(tr);
      node.append(label);
      if (shape === 'unknown') {
        const kind = make('text', {y: '4', 'data-graph-kind': ''}, SVG);
        kind.textContent = graphDisplay(KIND_LEAF, plain(value.identity) ? value.identity.kind : value.identity).text(tr);
        node.append(kind);
      }
      world.append(node);
    }
    if (focusedEntity && !shown.entities.has(focusedEntity)) focusedEntity = null;
  }
  function shapeElement(shape) {
    const r = NODE_RADIUS;
    if (shape === 'circle') return make('circle', {r: String(r), 'data-graph-shape': ''}, SVG);
    if (shape === 'diamond') return make('polygon', {points: `0,${-r} ${r},0 0,${r} ${-r},0`, 'data-graph-shape': ''}, SVG);
    return make('rect', {x: String(-r), y: String(-r * 0.7), width: String(2 * r), height: String(1.4 * r), 'data-graph-shape': ''}, SVG);
  }
  /** Put the camera on the world element; Fit, Reset camera and Reset positions animate for at most 300 ms unless reduced motion. */
  function placeWorld(animate) {
    const target = state.camera;
    const put = value => world.setAttribute('transform', `translate(${value.x} ${value.y}) scale(${value.scale})`);
    if (!animate || !shownCamera) { shownCamera = target; put(target); return; }
    const from = shownCamera, start = now();
    shownCamera = target;
    const step = () => {
      if (closed || shownCamera !== target) return;
      const t = Math.min(1, (now() - start) / ANIMATION_MS);
      put({x: from.x + (target.x - from.x) * t, y: from.y + (target.y - from.y) * t, scale: from.scale + (target.scale - from.scale) * t});
      if (t < 1) frame(step);
    };
    if (frame(step) === undefined) put(target);
  }

  // Targets (AC6, AC12): status, notices and the page parts of the seed and of each branch. -----------------------------------
  function controlButton(control, target) {
    const node = text('button', CONTROL_TEXT[control], {type: 'button', 'data-graph-control': control, 'data-graph-target': target});
    node.addEventListener('click', () => act(control, target));
    return node;
  }
  /** Perform an offered control. Before F11 a retry or reload of the seed is a read of the freshness view, so the replay that it runs
   * gives the view its lease (R8, S18-GF4); the reducer then starts the same replay. */
  function act(control, target) {
    if (target === SEED && ['retry', 'reload'].includes(control) && !state.shown && state.search?.header && view && has(control, SEED)) {
      view.refresh('explicit');
      return;
    }
    dispatch({type: control, target});
  }

  function renderTargets(shown) {
    targetsPanel.replaceChildren();
    if (!state.search || state.withheld !== null) return;
    // R12 (S18-GF2): each client bound that stops an offer has the notice: the branch bound here, a page bound in its target.
    const bounds = clientBoundNotices(state);
    if (bounds.branches) targetsPanel.append(text('p', tr => tr.t('graph.notice.clientBound'), {'data-graph-notice': 'client_bound'}));
    for (const key of [SEED, ...state.order]) {
      const item = state.targets[key];
      if (!item) continue;
      const section = make('section', {'data-graph-target': key});
      const rootValue = key === SEED ? null : shown.entities.get(item.root);
      section.append(key === SEED ? text('h2', tr => tr.t('graph.seed.title'))
        : text('h2', tr => tr.t('graph.branch.title', {label: rootValue ? at(ENTITY, rootValue, 'label').text(tr) : tr.t('graph.inspector.notShown')})));
      const data = item.info?.data;
      const notice = (fn, name) => section.append(text('p', fn, {'data-graph-notice': name}));
      if (item.pending) notice(tr => tr.t('graph.announce.loading'), 'loading');
      // P17: a branch read that the same request cannot repeat names the traversal bounds and filters as the recovery step.
      const recovery = key !== SEED && item.failed?.retry === 'reload' ? tr => ` ${tr.t('graph.filters.retry')}` : () => '';
      if (item.failed) notice(tr => `${tr.t('graph.branch.failed')} ${failureText(tr, item.failed.code)}${recovery(tr)}`, 'failed');
      else if (item.restart && data?.status === 'root_unavailable') notice(tr => tr.t('graph.branch.rootUnavailable'), 'root_unavailable');
      else if (item.restart) notice(tr => tr.t('graph.branch.restart'), 'restart_required');
      const members = item.pages.reduce((sum, page) => sum + page.members.entities.length, 0);
      // P37, E88 (S18-R2-C4): the items of a branch are its member entities other than the root and its member relationships; a PR
      // membership holds no root, but this count is also correct with it. A page whose items the client bound cut has the client
      // bound notice, not the empty notice.
      const items = item.pages.reduce((sum, page) => sum + page.members.entities.filter(id => id !== item.root).length + page.members.relationships.length, 0);
      if (plain(data) && !item.failed && !item.restart) {
        const status = graphDisplay(GRAPH_DISPLAY.page.fields.status, data.status);
        section.append(text('p', tr => status.text(tr), {'data-graph-page-status': '', ...graphDisplayAttributes(status)}));
        if (key === SEED && (data.status === 'empty' || members === 0) && !item.cursor) notice(tr => tr.t('graph.seed.empty'), 'seed_empty');
        if (key !== SEED && items === 0 && !item.cursor && !item.bound) notice(tr => tr.t('graph.branch.empty'), 'branch_empty');
        if (key !== SEED && item.pages.length === 1 && items === 0 && item.cursor) notice(tr => tr.t('graph.branch.noItemsMore'), 'no_items_more');
        if (key === SEED && plain(data.seed_truncation) && data.seed_truncation.truncated === true) {
          const count = at(GRAPH_DISPLAY.page, data, 'seed_truncation', 'omitted_matching_entities');
          notice(tr => tr.t('graph.seed.truncated', {count: count.text(tr)}), 'seed_truncated');
        }
        if (item.cursor) {
          const coverage = plain(data.traversal_coverage) ? data.traversal_coverage : {};
          const reached = REACHED.filter(name => coverage[name] === true);
          const relationships = item.pages.reduce((sum, page) => sum + page.members.relationships.length, 0);
          notice(tr => tr.t('graph.branch.more', {nodes: members, relationships,
            bounds: reached.length ? reached.map(name => GRAPH_LABEL_TEXT[name](tr)).join(', ') : tr.t('graph.branch.noBound')}), 'more');
        }
        for (const id of Array.isArray(data.omitted_oversize) ? data.omitted_oversize : []) {
          section.append(text('p', tr => `${tr.t('graph.item.oversize')} ${graphDisplay(GRAPH_DISPLAY.page.fields.omitted_oversize.item, id).text(tr)}`, {'data-graph-oversize': ''}));
        }
        for (const name of PAGE_PARTS) {
          if (data[name] === undefined) continue;
          const shownPart = at(GRAPH_DISPLAY.page, data, name);
          const row = make('div', {'data-graph-page-part': name});
          row.append(text('h3', PAGE_PART_TITLE[name]), text('p', tr => shownPart.text(tr), graphDisplayAttributes(shownPart)));
          section.append(row);
        }
      }
      if (bounds.targets.includes(key)) notice(tr => tr.t('graph.notice.clientBound'), 'client_bound');
      const controls = make('p', {'data-graph-controls': ''});
      for (const control of ['loadMore', 'retry', 'reload', 'collapse']) if (has(control, key)) controls.append(controlButton(control, key));
      section.append(controls);
      targetsPanel.append(section);
    }
  }

  // List (AC10) ----------------------------------------------------------------------------------------------------------------
  /** The list rows: the visible entities in keyboard order, then the visible relationships by ID. */
  function rows(shown) {
    const where = positions(state);
    const ordered = keyboardOrder(Object.fromEntries([...shown.entities.keys()].filter(id => where[id]).map(id => [id, where[id]])));
    return [...ordered.map(id => ({kind: 'entity', id})), ...[...shown.relationships.keys()].sort().map(id => ({kind: 'relationship', id}))];
  }

  function renderList(shown) {
    list.replaceChildren();
    if (!state.search || state.withheld !== null) return;
    list.append(text('h2', tr => tr.t('graph.list.title')));
    const seedControls = make('p', {'data-graph-controls': SEED});
    for (const control of ['loadMore', 'retry', 'reload']) if (has(control, SEED)) seedControls.append(controlButton(control, SEED));
    list.append(seedControls);
    const all = rows(shown);
    const pages = Math.max(1, Math.ceil(all.length / BOUNDS.listPage));
    const page = Math.min(state.listPage, pages - 1);
    // P31, P71 (S18-R3-C7): one neutral heading keeps the AC10 order; only a row of a seed member names it an entity match.
    list.append(text('h3', tr => tr.t('graph.list.items')));
    const items = make('ul', {'data-graph-rows': ''});
    for (const row of all.slice(page * BOUNDS.listPage, (page + 1) * BOUNDS.listPage)) items.append(row.kind === 'entity' ? entityRow(shown, row.id) : relationshipRow(shown, row.id));
    const nav = make('p', {'data-graph-list-nav': ''});
    const previous = text('button', tr => tr.t('graph.list.previous'), {type: 'button', 'data-graph-list': 'previous'});
    const next = text('button', tr => tr.t('graph.list.next'), {type: 'button', 'data-graph-list': 'next'});
    previous.disabled = page === 0 || !has('listPage');
    next.disabled = page >= pages - 1 || !has('listPage');
    previous.addEventListener('click', () => dispatch({type: 'listPage', page: page - 1}));
    next.addEventListener('click', () => dispatch({type: 'listPage', page: page + 1}));
    nav.append(previous, text('span', tr => tr.t('graph.list.page', {page: page + 1, pages})), next);
    list.append(items, nav);
  }

  function entityRow(shown, id) {
    const value = shown.entities.get(id);
    const row = make('li', {'data-graph-row': `e:${id}`, tabindex: '0'});
    row.append(text('span', tr => entityName(tr, value, statesOf(id)), {'data-graph-name': ''}));
    if (state.targets[SEED]?.pages.some(page => page.members.entities.includes(id))) row.append(text('span', tr => tr.t('graph.list.seed'), {'data-graph-match': ''}));
    for (const [control, target] of [['select', `e:${id}`], ['expand', id], ['pin', id], ['unpin', id]]) {
      if (!has(control, target)) continue;
      const node = text('button', CONTROL_TEXT[control], {type: 'button', 'data-graph-control': control});
      node.addEventListener('click', () => dispatch(control === 'select' ? {type: 'select', kind: 'entity', id} : {type: control, id}));
      row.append(node);
    }
    const branch = state.order.find(key => state.targets[key].root === id);
    if (branch) for (const control of ['loadMore', 'retry', 'reload', 'collapse']) if (has(control, branch)) row.append(controlButton(control, branch));
    return row;
  }

  function relationshipRow(shown, id) {
    const value = shown.relationships.get(id);
    const row = make('li', {'data-graph-row': `r:${id}`, tabindex: '0'});
    row.append(text('span', tr => relationshipName(tr, value, shown.entities.get(value.source), shown.entities.get(value.target)), {'data-graph-name': ''}));
    if (has('select', `r:${id}`)) {
      const node = text('button', CONTROL_TEXT.select, {type: 'button', 'data-graph-control': 'select'});
      node.addEventListener('click', () => dispatch({type: 'select', kind: 'relationship', id}));
      row.append(node);
    }
    return row;
  }

  // Inspector (AC8) ------------------------------------------------------------------------------------------------------------
  // C6 (S18-GF13, AC7): a graph value in the shared inspector exists only while a search is open. With no search, a graph kind that
  // this screen showed is cleared to the empty inspector; a URL selection of the workspace stays (`inspect` refuses it).
  let graphInspected = false;
  const show = (kind, payload) => { if (inspector.inspect(kind, payload)) graphInspected = true; };
  function renderInspector(shown) {
    if (!inspector) return;
    if (!state.search) {
      if (graphInspected && inspector.inspect(null, null)) graphInspected = false;
      return;
    }
    const selection = state.selection;
    if (!selection) { show('graph_entity', {state: 'none'}); return; }
    if (selection.kind === 'entity') {
      const value = shown.entities.get(selection.id);
      if (!value) { show('graph_entity', {state: UNAVAILABLE}); return; }
      const id = selection.id;
      const controls = [['expand', id], ['pin', id], ['unpin', id]].filter(([control]) => has(control, id))
        .map(([control]) => [control, () => dispatch({type: control, id})]);
      const branch = state.order.find(key => state.targets[key].root === id);
      if (branch && has('collapse', branch)) controls.push(['collapse', () => dispatch({type: 'collapse', target: branch})]);
      const related = [...shown.relationships].filter(([, item]) => item.source === id || item.target === id).map(([rid, item]) => ({id: rid,
        name: t => relationshipName(t, item, shown.entities.get(item.source), shown.entities.get(item.target)),
        select: () => dispatch({type: 'select', kind: 'relationship', id: rid})}));
      const hops = plain(state.filters) && typeof state.filters.max_hops === 'string' ? state.filters.max_hops : '1';
      show('graph_entity', {state: 'shown', value, states: statesOf(id), controls, related, hops});
      return;
    }
    const value = shown.relationships.get(selection.id);
    if (!value) { show('graph_relationship', {state: UNAVAILABLE}); return; }
    const end = id => {
      const entity = shown.entities.get(id);
      return entity ? {id, name: t => entityTitle(t, entity), select: () => dispatch({type: 'select', kind: 'entity', id})} : {id, name: null, select: null};
    };
    show('graph_relationship', {state: 'shown', value,
      name: t => relationshipName(t, value, shown.entities.get(value.source), shown.entities.get(value.target)),
      ends: [end(value.source), end(value.target)]});
  }

  // User actions ---------------------------------------------------------------------------------------------------------------
  function formValues() {
    const values = Object.fromEntries(SEARCH_FIELDS.map(([name]) => [name, inputs[name].value]));
    values.kinds = KINDS.filter(kind => kindBoxes[kind].checked === true);
    values.include_synthetic = synthetic.checked === true;
    return values;
  }
  function showErrors(root, errors, key) {
    for (const node of root.querySelectorAll('[data-graph-field-error]')) {
      const failed = errors.includes(node.getAttribute('data-graph-field-error'));
      node.textContent = !failed ? '' : key === 'search' ? tr.t('graph.search.range') : tr.t('graph.filters.range');
    }
  }
  /** Send GC1 with the request ID rule of AC3: a payload equal to the last sent payload keeps the handle (an exact resend); another
   * payload, or the first send after a 200 result, prepares a new handle. */
  function send(payload) {
    if (!payload || state.command !== null || !has('newSearch')) return;
    const canonical = JSON.stringify(payload);
    if (!command.handle || command.sent !== canonical) command = {handle: api.command('/graph/searches', {payload}), sent: canonical};
    lastSent = payload;
    dispatch({type: 'newSearch', payload});
  }
  form.addEventListener('submit', event => {
    event.preventDefault?.();
    const parsed = parseSearchForm(formValues());
    showErrors(form, parsed.errors ?? [], 'search');
    if (parsed.payload) send(parsed.payload);
  });
  filters.addEventListener('submit', event => {
    event.preventDefault?.();
    const values = Object.fromEntries(Object.entries(filterInputs).map(([name, input]) => [name, input.value]));
    const parsed = parseFilterForm(values);
    showErrors(filters, parsed.errors ?? [], 'filters');
    filterStatus.textContent = parsed.errors ? tr.t('graph.filters.range') : '';
    if (parsed.filters && has('filters')) dispatch({type: 'filters', filters: parsed.filters});
  });

  const center = () => { const size = viewport(); return {px: size.width / 2, py: size.height / 2}; };
  const CAMERA_ACTIONS = {
    zoomIn: () => ({type: 'zoom', factor: ZOOM_IN, ...center()}), zoomOut: () => ({type: 'zoom', factor: ZOOM_OUT, ...center()}),
    fit: () => ({type: 'fit', ...viewport()}), reset: () => ({type: 'resetCamera'}),
    panLeft: () => ({type: 'pan', dx: PAN_STEP, dy: 0}), panRight: () => ({type: 'pan', dx: -PAN_STEP, dy: 0}),
    panUp: () => ({type: 'pan', dx: 0, dy: PAN_STEP}), panDown: () => ({type: 'pan', dx: 0, dy: -PAN_STEP}),
    relayout: () => ({type: 'relayout'}), resetPositions: () => ({type: 'resetPositions', ...viewport()}),
  };
  for (const [name, action] of Object.entries(CAMERA_ACTIONS)) cameraButtons[name].addEventListener('click', () => dispatch(action()));
  layoutSelect.addEventListener('change', () => dispatch({type: 'layoutMode', mode: layoutSelect.value}));

  // Pointer: drag a node, pan the empty canvas, pinch with two pointers (a third pointer is ignored), wheel zoom at the pointer.
  const pointers = new Map();
  let gesture = null;
  const point = event => {
    const box = canvas.getBoundingClientRect?.() ?? {left: 0, top: 0};
    return {x: event.clientX - box.left, y: event.clientY - box.top};
  };
  const nodeOf = target => { for (let item = target; item && item !== canvas; item = item.parentNode) if (item.getAttribute?.('data-graph-node')) return item; return null; };
  const edgeOf = target => { for (let item = target; item && item !== canvas; item = item.parentNode) if (item.getAttribute?.('data-graph-edge')) return item; return null; };
  canvas.addEventListener('pointerdown', event => {
    if (pointers.size >= 2) return;
    pointers.set(event.pointerId, point(event));
    if (pointers.size === 2) {
      if (gesture?.type === 'drag' && gesture.moved) dispatch({type: 'dragCancel'});
      const [a, b] = [...pointers.values()];
      const distance = Math.hypot(a.x - b.x, a.y - b.y);
      gesture = distance > 0 ? {type: 'pinch', distance} : null;
      return;
    }
    const node = nodeOf(event.target), edge = edgeOf(event.target);
    const id = node?.getAttribute('data-graph-node');
    const start = point(event);
    if (id && has('drag', id)) gesture = {type: 'drag', id, start, origin: state.geometry[id], moved: false};
    else if (edge) gesture = {type: 'edge', id: edge.getAttribute('data-graph-edge'), start, moved: false};
    else gesture = {type: 'pan', last: start, moved: false};
    canvas.setPointerCapture?.(event.pointerId);
  });
  canvas.addEventListener('pointermove', event => {
    if (!pointers.has(event.pointerId) || !gesture) return;
    const at1 = point(event);
    pointers.set(event.pointerId, at1);
    if (gesture.type === 'pinch') {
      const [a, b] = [...pointers.values()];
      const distance = Math.hypot(a.x - b.x, a.y - b.y);
      const factor = pinchFactor(gesture.distance, distance);
      if (factor !== null) { gesture.distance = distance; dispatch({type: 'zoom', factor, px: (a.x + b.x) / 2, py: (a.y + b.y) / 2}); }
      return;
    }
    if (gesture.type === 'drag') {
      const dx = (at1.x - gesture.start.x) / state.camera.scale, dy = (at1.y - gesture.start.y) / state.camera.scale;
      if (!gesture.moved && Math.hypot(dx, dy) < 3) return;
      gesture.moved = true;
      dispatch({type: 'drag', id: gesture.id, x: gesture.origin.x + dx, y: gesture.origin.y + dy});
    } else if (gesture.type === 'pan') {
      if (!has('pan')) return;
      gesture.moved = true;
      dispatch({type: 'pan', dx: at1.x - gesture.last.x, dy: at1.y - gesture.last.y});
      gesture.last = at1;
    } else gesture.moved = gesture.moved || Math.hypot(at1.x - gesture.start.x, at1.y - gesture.start.y) >= 3;
  });
  const end = event => {
    if (!pointers.delete(event.pointerId) || !gesture) return;
    const current = gesture;
    gesture = null;
    if (event.type === 'pointercancel') { if (current.type === 'drag' && current.moved) dispatch({type: 'dragCancel'}); return; }
    if (current.type === 'drag') {
      if (current.moved) {
        const at1 = point(event);
        dispatch({type: 'drag', id: current.id, x: current.origin.x + (at1.x - current.start.x) / state.camera.scale,
          y: current.origin.y + (at1.y - current.start.y) / state.camera.scale, end: true});
      } else dispatch({type: 'select', kind: 'entity', id: current.id});
    } else if (current.type === 'edge' && !current.moved) dispatch({type: 'select', kind: 'relationship', id: current.id});
  };
  canvas.addEventListener('pointerup', end);
  canvas.addEventListener('pointercancel', end);
  canvas.addEventListener('wheel', event => {
    event.preventDefault?.();
    const factor = wheelFactor(event.deltaY, event.deltaMode, viewport().height);
    if (factor === null || !has('zoom')) return;
    const at1 = point(event);
    dispatch({type: 'zoom', factor, px: at1.x, py: at1.y});
  }, {passive: false});

  // Keyboard (AC10): keys act on the canvas or a list row only, never in a field, and never with Ctrl, Meta or Alt.
  const FIELD_TAGS = new Set(['INPUT', 'SELECT', 'TEXTAREA', 'OPTION']);
  canvas.addEventListener('focusin', event => { const node = nodeOf(event.target); if (node) focusedEntity = node.getAttribute('data-graph-node'); });
  mount.addEventListener('keydown', event => {
    if (event.ctrlKey || event.metaKey || event.altKey || state.withheld !== null) return;
    const target = event.target;
    if (!target || FIELD_TAGS.has(String(target.tagName).toUpperCase())) return;
    const row = (() => { for (let item = target; item && item !== mount; item = item.parentNode) if (item.getAttribute?.('data-graph-row')) return item; return null; })();
    if (!row && !contains(canvas, target)) return;
    // AC10, AC16 (S18-R2-C3): Enter and Space on a button inside a list row belong to that button (its native activation), not to
    // the row: no select and no preventDefault.
    if (row && row !== target && String(target.tagName).toUpperCase() === 'BUTTON' && (event.key === 'Enter' || event.key === ' ')) return;
    const rowId = row?.getAttribute('data-graph-row') ?? null;
    const entity = rowId ? (rowId.startsWith('e:') ? rowId.slice(2) : null) : focusedEntity;
    if (Object.hasOwn({ArrowRight: 1, ArrowLeft: 1, ArrowUp: 1, ArrowDown: 1}, event.key)) {
      // S18-G35: a relationship is selected in the inspector or the list, not by an arrow; an entity row moves like its node and the
      // focus goes to the row of the target when it is on this list page (C3).
      if (rowId?.startsWith('r:')) return;
      const where = positions(state);
      const next = entity ? arrowTarget(where, entity, event.key) : keyboardOrder(where)[0] ?? null;
      if (next) { event.preventDefault?.(); if (row) focusRow(next); else focusNode(next); }
      return;
    }
    if (event.key === 'Enter') {
      if (rowId?.startsWith('r:') && has('select', rowId)) dispatch({type: 'select', kind: 'relationship', id: rowId.slice(2)});
      else if (entity && has('select', `e:${entity}`)) dispatch({type: 'select', kind: 'entity', id: entity});
    } else if (event.key === 'e') {
      if (entity && has('expand', entity)) dispatch({type: 'expand', id: entity});
    } else if (event.key === 'c') {
      const branch = state.selection?.kind === 'entity' ? state.order.find(key => state.targets[key].root === state.selection.id) : undefined;
      if (branch && has('collapse', branch)) dispatch({type: 'collapse', target: branch});
      else announce([{key: 'graph.notice.notRoot'}]);
    } else if (event.key === 'p') {
      if (entity && has('pin', entity)) dispatch({type: 'pin', id: entity});
      else if (entity && has('unpin', entity)) dispatch({type: 'unpin', id: entity});
    } else return;
    event.preventDefault?.();
  });
  function focusRow(id) {
    const target = [...list.querySelectorAll('[data-graph-row]')].find(item => item.getAttribute('data-graph-row') === `e:${id}`);
    if (target) { focusedEntity = id; target.focus?.(); } else focusNode(id);
  }
  function focusNode(id) {
    focusedEntity = id;
    [...world.querySelectorAll('[data-graph-node]')].find(item => item.getAttribute('data-graph-node') === id)?.focus?.();
  }

  // URL and lifecycle ----------------------------------------------------------------------------------------------------------
  const popstate = () => {
    const url = readGraphUrl(location.search);
    dispatch({type: 'popstate', search: url.search, selection: url.select});
  };
  events?.addEventListener('popstate', popstate);
  const unsubscribe = translator.subscribe(() => {
    for (const [node, fn] of labels) node.textContent = fn(tr);
    canvasLabel();
    if (announcement) live.textContent = announcement(tr);
    dispatch({type: 'language'});
    render();
  });
  const initial = readGraphUrl(location.search);
  if (initial.search) {
    dispatch({type: 'open', search: initial.search});
    if (initial.select) dispatch({type: 'popstate', search: initial.search, selection: initial.select});
  }
  render();

  return Object.freeze({
    route() {},
    get state() { return state; },
    close() {
      if (closed) return;
      dispatch({type: 'close'});
      closed = true;
      unsubscribe();
      events?.removeEventListener('popstate', popstate);
      view?.close();
      view = null;
      for (const resolve of waiters.splice(0)) resolve(null);
      for (const controller of controllers.values()) controller.abort();
      controllers.clear();
    },
  });
}
