/** S18 AC14: render the graph screen in each named state of the parity table and print `{state: {en, ko}}` as JSON on stdout.
 * Each value has `text` (the text of the screen and of the shared inspector), `inputs` (the default value of each named input) and
 * `links` (the href of each link). `tests/test_graph_screen.py` runs this script and checks each kept parity row against it.
 * Usage: node tests/client/graph-parity.mjs */
import {ID, SEARCH, serve} from './graph-state-check.mjs';
import {HEADER, errorEnvelope, hex, setup, submit} from './graph-screen.mjs';
import {event} from './graph-dom.mjs';
import {RETRY} from '../../src/smi_review/static/client/registry.mjs';

const A = hex(1), B = hex(2), N = hex(3), R = hex(9);
const SUPPORT = {publication_id: 'p1', observation_id: '33333333-4444-4555-8666-777777777777', derivation_id: null,
  source_reference: 'https://example.test/post', captured_at: '2026-09-01T00:00:00+00:00', source_as_of: null, ingested_at: '2026-09-02T00:00:00+00:00',
  source_published_at: '2026-08-31T00:00:00+00:00', source_subject_id: 's1', synthetic: false,
  method: {derived_at: '2026-09-03T00:00:00+00:00', mapper_key: 'mapper', policy_version: 'policy-v1'}, coverage: {unavailable_fields: []},
  publication_context: {publication_method: 'pub-v1', publication_producer: {actor_id: 'worker', kind: 'automation'}, publication_time: '2026-09-04T00:00:00+00:00'}};
const entity = (id, label, identity) => ({entity_id: id, label, basis: 'observed', identity, attributes: [{assertion_id: 'a1', subject_id: 's1',
  field: 'display_name', state: 'observed', value: label, locator: '$.name', reason: null}], metrics: [], unknowns: ['source_as_of_unknown'],
  support: [SUPPORT], aliases: [], catalogs: []});
const NODES = {[A]: entity(A, 'aster-account', {platform: 'test', namespace: 'public', kind: 'account', native_id: 'aster'}),
  [B]: entity(B, 'Aster', {kind: 'brand', reference_id: 'brand-aster'}),
  [N]: entity(N, 'aster-post', {platform: 'test', namespace: 'public', kind: 'content', native_id: 'post-1'})};
const RELATIONSHIP = {relationship_id: R, source: N, target: A, predicate: 'author_account', basis: 'derived', assertion_id: null,
  interpretation: {id: '44444444-5555-4666-8777-888888888888', run_id: 'run-1', observation_id: SUPPORT.observation_id, subject_id: 's1',
    source_assertion_id: null, catalog_id: 'catalog-1', source_reference: 'https://example.test/post', basis: 'derived', state: 'supported',
    review_status: 'provisional', predicate: 'author_account', method_version: 'caption-literal-rules-v1', captured_at: SUPPORT.captured_at,
    published_at: SUPPORT.source_published_at, recorded_at: null, recorded_by: null, span: {start: 0, end: 5, text: 'aster'},
    value: {brand_id: null, product_id: null, interpretation: null, specificity: null, stance: null}},
  catalog: {catalog_id: 'catalog-1', digest: 'd1', recorded_by: 'local-marketer', recorded_at: '2026-09-05T00:00:00+00:00'}, support: SUPPORT};
const PAGE_PARTS = {
  result_statement: {decision: 'none_exploration_view', observed_population: {seed_ordinals: 1, pinned_members: 1, permitted_members: 1},
    market_coverage: 'not_complete_market_coverage', source_coverage: {scope: 'bounded_committed_publication_window', scan_bound: 5000, publication_frontier: 'f'},
    time_window: {captured_from: null, captured_to: null}, versions: {method_version: 'graph-search-v1', traversal_method_version: 'graph-traversal-v1',
      selection_method_version: 'query-v1', query_method_version: 'query-v1'}, evidence: {nodes: 1, relationships: 1, omitted_oversize: 0, support_digest: 'd'},
    uncertainty: ['not_complete_market_coverage'], freshness: {checked_at: '2026-10-01T00:00:00+00:00', policy_frontier: 'f', cursor_expires_at: null},
    limits: ['bounded_published_support']},
  current_coverage: {permitted_members: 1, unavailable_or_superseded_members: 0, unavailable_or_review_interpretations: 0},
  bounds: {scan: {limit: 5000, actual: 3, reached: false}, members: {limit: 100, actual: 1, reached: false}, projection_members: {limit: 100, actual: 1, reached: false},
    nodes: {limit: 2, actual: 2, reached: true}, relationships: {limit: 50, actual: 1, reached: false}, work: {limit: 5000, actual: 2, reached: false},
    bytes: {limit: 786432, actual: 1000, reached: false}},
  limitations: ['bounded_published_support', 'adjacency_does_not_establish_identity_equivalence'],
};

/** The PR answer of the rich world: seed A and B; branch A has n and the derived relationship R with a cursor; branch B is empty. */
function rich(read, {seedEmpty = false} = {}) {
  const root = read.query.root ?? null;
  const governed = data => ({kind: 'read', content_state: 'governed', checked_at: '2026-10-01T00:00:00+00:00', display_valid_until: '2026-10-01T00:10:00+00:00',
    frontier: {knowledge: 'f'}, data: {search_id: read.search, root_id: root, generation: Number(read.query.generation), branch_id: root ? 'b' : null,
      unavailable_ids: {entity_ids: [], relationship_ids: []}, memberships: {}, cursor: null, relationships: [], nodes: [], ...PAGE_PARTS, ...data}});
  if (!root) return governed(seedEmpty ? {status: 'empty'} : {status: 'ok', nodes: [NODES[A], NODES[B]], seed_truncation: {omitted_matching_entities: 3, truncated: true}});
  if (root === B) return governed({status: 'empty', memberships: {b: {entity_ids: [B], relationship_ids: []}}});
  return governed({status: 'ok', nodes: [NODES[N]], relationships: [RELATIONSHIP], cursor: 'A:1',
    traversal_coverage: {depth_reached: 1, inspected_relationships: 2, hop_limit_reached: false, node_limit_reached: true,
      relationship_limit_reached: false, work_limit_reached: false, truncated: true},
    memberships: {b: {entity_ids: [A, N], relationship_ids: [R]}}});
}

const STATES = {
  form: {path: '/knowledge/graph'},
  formError: {path: '/knowledge/graph', server: {command: body => [400, {...errorEnvelope('invalid_request', RETRY.NEW_HUMAN_REQUEST, 'invalid_graph_scope', 'command'),
    request_id: body.request_id}]}, act: s => { submit(s, '[data-graph-search]'); }},
  search: {server: {header: HEADER({include_synthetic: true}), page: read => rich(read)},
    act: s => { s.click(s.control(s.row(`e:${A}`), 'expand')); }, then: s => { s.click(s.control(s.row(`e:${A}`), 'select')); }},
  noSelection: {server: {page: read => rich(read)}},
  seedEmpty: {server: {page: read => rich(read, {seedEmpty: true})}},
  unavailable: {path: `/knowledge/graph?search=${SEARCH}&select=e:${hex(77)}`, server: {page: read => rich(read)}},
  branchEmpty: {server: {page: read => rich(read)}, act: s => { s.click(s.control(s.row(`e:${B}`), 'expand')); }},
  relationship: {server: {page: read => rich(read)}, act: s => { s.click(s.control(s.row(`e:${A}`), 'expand')); },
    then: s => { s.click(s.control(s.row(`r:${R}`), 'select')); }},
  branchError: {server: {page: read => (read.query.root ? errorEnvelope('invalid_request', RETRY.NEW_HUMAN_REQUEST) : serve({withdrawn: false}, read))},
    act: s => { s.click(s.control(s.row(`e:${ID.A}`), 'expand')); }},
  headerError: {server: {headerStatus: 503, headerError: errorEnvelope('unavailable', RETRY.SAME_READ)}},
};

async function render(name, locale) {
  const spec = STATES[name];
  const s = setup({path: spec.path, server: spec.server ?? {}, locale});
  await s.settle();
  if (spec.act) { spec.act(s); await s.settle(); }
  if (spec.then) { spec.then(s); await s.settle(); }
  const visible = node => { for (let item = node; item; item = item.parentNode) if (item.hasAttribute?.('hidden')) return false; return true; };
  const texts = s.document.elements().filter(node => node.ownText && visible(node)).map(node => node.ownText);
  const inputs = Object.fromEntries(s.document.elements().filter(node => ['INPUT', 'SELECT'].includes(node.tagName) && node.getAttribute('name') && visible(node))
    .map(node => [node.getAttribute('name') + (node.getAttribute('type') === 'checkbox' ? `:${node.getAttribute('value') ?? 'on'}` : ''),
      node.getAttribute('type') === 'checkbox' ? node.checked : node.value]));
  const links = s.document.elements().filter(node => node.tagName === 'A' && visible(node)).map(node => [node.textContent, node.getAttribute('href')]);
  s.screen.close();
  return {text: texts.join('\n'), inputs, links};
}

const result = {};
for (const name of Object.keys(STATES)) result[name] = {en: await render(name, 'en'), ko: await render(name, 'ko')};
process.stdout.write(JSON.stringify(result));
