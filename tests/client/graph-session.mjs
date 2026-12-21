/** A test driver for the graph state model: it sends events to `reduce`, keeps the read effects in flight and answers them from the
 * model world of `graph-state-check.mjs` (or from a page that the test gives). */
import {initialState, reduce} from '../../src/smi_review/static/client/graph-state.mjs';
import {ID, REL, SEARCH, serve} from './graph-state-check.mjs';

export {ID, REL, SEARCH, serve};

export class Session {
  constructor({world = {withdrawn: false}, state = initialState(), header = {include_synthetic: false, scope: {neighbor_limit: 20}}} = {}) {
    this.state = state;
    this.world = world;
    this.header = header;
    this.inflight = [];
    this.effects = [];
    this.last = [];
  }

  send(event) {
    const result = reduce(this.state, event);
    this.state = result.state;
    this.last = result.effects;
    this.effects.push(...result.effects);
    const aborted = new Set(result.effects.filter(effect => effect.type === 'abort').map(effect => effect.token));
    this.inflight = [...this.inflight.filter(read => !aborted.has(read.token)), ...result.effects.filter(effect => effect.type === 'read')];
    return result;
  }

  /** Open the search, answer GR1 and run the first replay (the seed page 1). */
  start({answer = true} = {}) {
    this.send({type: 'open', search: SEARCH});
    this.send({type: 'header', token: this.take('header').token, envelope: {kind: 'read', content_state: 'source_free',
      data: {search_id: SEARCH, workspace_id: 'local', status: 'ok', ...this.header}}});
    this.send({type: 'revalidate'});
    if (answer) this.answer('seed');
    return this;
  }

  /** The oldest read in flight for a target (`seed`, a root name or a branch key), or of a kind (`header`, `command`). */
  read(target) {
    const found = this.inflight.find(read => read.kind === target || read.target === target
      || (read.query?.root && read.query.root === ID[target]));
    if (!found) throw new Error(`no read in flight for ${target}`);
    return found;
  }

  take(target) {
    const found = this.read(target);
    this.inflight = this.inflight.filter(read => read !== found);
    return found;
  }

  /** Answer the oldest read of `target` with the world page, or with `envelope(read)` when given. */
  answer(target, envelope) {
    const read = this.take(target);
    const value = typeof envelope === 'function' ? envelope(read) : envelope ?? serve(this.world, read);
    return this.send({type: 'response', token: read.token, envelope: value});
  }

  lose(target) {
    const read = this.take(target);
    return this.send({type: 'lost', token: read.token});
  }

  key(rootName) { return this.state.order.find(key => this.state.targets[key].root === ID[rootName]); }

  expand(rootName, {answer = true} = {}) {
    this.send({type: 'expand', id: ID[rootName]});
    if (answer) this.answer(rootName);
    return this;
  }
}

/** A governed page envelope with the given data over the defaults of a page. */
export function page(read, data) {
  return {kind: 'read', content_state: 'governed', checked_at: '2026-10-01T00:00:00+00:00', display_valid_until: '2026-10-01T00:10:00+00:00',
    frontier: {knowledge: 'f'}, data: {search_id: read.search, root_id: read.query.root ?? null, generation: Number(read.query.generation),
      branch_id: read.query.root ? 'branch-x' : null, status: 'ok', nodes: [], relationships: [], memberships: {}, cursor: null,
      unavailable_ids: {entity_ids: [], relationship_ids: []}, ...data}};
}

export function errorEnvelope(code, retryKind) {
  return {kind: 'error', content_state: 'source_free', data: {}, error: {code, retry_kind: retryKind, phase: 'read'}};
}
