/** S18 AC12 and AC13: the graph display schema and its one total render function (`graphDisplay` of graph-display.mjs).
 *
 * Real owner values are in tests/test_graph_display.py (E48, E124). These tests use the wire shape of a PR item with one damaged
 * leaf each; every expected text is a literal of the EN catalog.
 */
import assert from 'node:assert/strict';
import test from 'node:test';

import {catalogs} from '../../src/smi_review/static/client/catalogs.mjs';
import {GRAPH_CODE_MAPS, GRAPH_DISPLAY, GRAPH_REASON_TEXT, graphDisplay, graphDisplayAt} from '../../src/smi_review/static/client/graph-display.mjs';
import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';

const en = createI18n(undefined, 'en'), ko = createI18n(undefined, 'ko');
const tr = i18n => ({t: (key, params) => i18n.t(key, params), zone: 'UTC'});
const text = (kind, value, i18n = en) => graphDisplay(kind, value).text(tr(i18n));
const entity = {entity_id: 'a'.repeat(64), identity: {platform: 'test', namespace: 'public', kind: 'account', native_id: 'author-1'},
  label: 'alpha-handle', basis: 'observed', attributes: [], metrics: [], unknowns: [], support: []};

test('E46 each code of each graph code map has an EN and a KO text, and no text equals its code', () => {
  let count = 0;
  for (const [prefix, map] of Object.entries(GRAPH_CODE_MAPS)) {
    for (const code of Object.keys(map)) {
      for (const locale of ['en', 'ko']) {
        const value = catalogs[locale][`${prefix}${code}`];
        assert.ok(typeof value === 'string' && value.trim(), `${locale} ${prefix}${code}`);
        assert.notEqual(value, code, `${locale} ${prefix}${code}`);
      }
      count += 1;
    }
  }
  assert.ok(count > 200, `${count}`);
  assert.deepEqual(Object.keys(GRAPH_REASON_TEXT), ['invalid_graph_scope', 'invalid_graph_request', 'graph_request_conflict']);
});

test('E47 an unknown PR status, entity kind and predicate show graph.code.unknown with no raw code', () => {
  assert.equal(text(GRAPH_DISPLAY.page.fields.status, 'later'), 'Unknown value');
  assert.equal(text(GRAPH_DISPLAY.entity.fields.identity.shapes[0].fields.kind, 'robot'), 'Unknown value');
  assert.equal(text(GRAPH_DISPLAY.relationship.fields.predicate, 'likes'), 'Unknown value');
  assert.equal(text(GRAPH_DISPLAY.relationship.fields.predicate, 'likes', ko), '알 수 없는 값');
  // Near miss: a known code shows its text.
  assert.equal(text(GRAPH_DISPLAY.relationship.fields.predicate, 'brand_mention'), 'Brand mention');
  assert.deepEqual(graphDisplay(GRAPH_DISPLAY.page.fields.status, 'later').codes, ['later']);
});

test('E33 an entity kind [] or {} is unreadable and "robot" is unknown; no TypeError', () => {
  for (const kind of [[], {}]) {
    const shown = text(GRAPH_DISPLAY.entity, {...entity, identity: {...entity.identity, kind}});
    assert.ok(shown.includes('Kind: This value cannot be read.'), shown);
  }
  assert.ok(text(GRAPH_DISPLAY.entity, {...entity, identity: {...entity.identity, kind: 'robot'}}).includes('Kind: Unknown value'));
  assert.ok(text(GRAPH_DISPLAY.entity, entity).includes('Kind: Account'));
});

test('E34 a relationship basis null or 7 shows a text, never the value', () => {
  const basis = GRAPH_DISPLAY.relationship.fields.basis;
  // S18-GF3: the owner always writes a basis, so null is unreadable, never "None".
  assert.equal(text(basis, null), 'This value cannot be read.');
  assert.equal(text(basis, 7), 'This value cannot be read.');
  assert.equal(text(basis, 'derived'), 'Derived');
});

test('E31 attributes nested 5,000 levels show the unreadable text; no exception', () => {
  let deep = 'x';
  for (let index = 0; index < 5000; index++) deep = {value: deep};
  const attribute = {assertion_id: 'a', subject_id: 's', field: 'caption', state: 'observed', value: deep, locator: '$.caption'};
  const shown = text(GRAPH_DISPLAY.entity, {...entity, attributes: [attribute]});
  assert.ok(shown.includes('Value: This value cannot be read.'), shown.slice(0, 300));
  let nested = [];
  for (let index = 0; index < 5000; index++) nested = [nested];
  assert.ok(text(GRAPH_DISPLAY.entity, {...entity, attributes: nested}).includes('This value cannot be read.'));
});

test('E32 a metric value of 5,000 digits as a number is unreadable; no exception', () => {
  const huge = JSON.parse(`[${'9'.repeat(5000)}]`)[0];
  assert.equal(huge, Infinity);
  const metric = {metric_id: 'm', subject_id: 's', definition: 'test.views.v1', native_name: 'views', value: huge, raw_display: null,
    precision: 'exact', unit: 'count', measured_at: null, locator: '$.views', platform: 'test', namespace: 'public', kind: 'content',
    native_id: 'post-1'};
  assert.equal(graphDisplayAt(GRAPH_DISPLAY.entity.fields.metrics.item, metric, ['value']).text(tr(en)), 'This value cannot be read.');
  assert.equal(graphDisplayAt(GRAPH_DISPLAY.entity.fields.metrics.item, {...metric, value: 12}, ['value']).text(tr(en)), '12');
});

test('AC12 identity: a source and a catalog shape show labelled parts; another shape is unreadable', () => {
  const identity = GRAPH_DISPLAY.entity.fields.identity;
  assert.equal(text(identity, {kind: 'brand', reference_id: 'brand-aster'}), 'Kind: Brand; Reference ID: brand-aster');
  assert.equal(text(identity, entity.identity), 'Platform: test; Namespace: public; Kind: Account; Native ID: author-1');
  assert.equal(text(identity, {kind: 'brand', reference_id: 'x', extra: 1}), 'This value cannot be read.');
  assert.equal(text(identity, {kind: 'brand'}), 'This value cannot be read.');
});

test('AC12 unknowns: a field state, a declared field, a metric field and a fixed code show catalog texts', () => {
  const unknowns = GRAPH_DISPLAY.entity.fields.unknowns;
  assert.equal(text(unknowns, ['display_name:not_returned', 'biography', 'metric:views:unavailable', 'source_as_of_unknown']),
    'Display name: the source did not return it, Not supplied by the source: Account biography, Metric: Views: it cannot be used, The source date is not known');
  assert.equal(text(unknowns, ['robot:not_returned']), 'Another source field: the source did not return it');
  assert.equal(text(unknowns, ['caption:sleeping']), 'Unknown value');
});

test('AC12 an attribute field metric:<name> shows the metric text; another field the other-field text', () => {
  const field = GRAPH_DISPLAY.entity.fields.attributes.item.fields.field;
  assert.equal(text(field, 'metric:likes'), 'Metric: Likes');
  assert.equal(text(field, 'display_name'), 'Display name');
  assert.equal(text(field, 'robot'), 'Another source field');
  assert.equal(text(field, 3), 'This value cannot be read.');
});

/** Every leaf path of a schema kind whose kind is `code`: a record field adds its key, a list item adds `[]`, an exact shape adds its
 * fields; `[path, kind]` pairs. */
function codeLeaves(kind, path = []) {
  switch (kind.kind) {
    case 'record': return Object.entries(kind.fields).flatMap(([key, field]) => codeLeaves(field, [...path, key]));
    case 'list': return codeLeaves(kind.item, [...path, '[]']);
    case 'entries': return codeLeaves(kind.item, [...path, '*']);
    case 'exact': return kind.shapes.flatMap(shape => codeLeaves(shape, path));
    case 'value': return kind.object ? codeLeaves(kind.object, path) : [];
    case 'code': return [[path.join('.'), kind]];
    default: return [];
  }
}

// The coded fields that the owner may write as null (a literal list; tests/test_graph_display.py checks it against real owner output):
// the reason of an attribute assertion (`field_assertions.reason` is nullable) and the GC1 error reason (null for a body refusal).
const NULLABLE_CODES = new Set(['attributes.[].reason', 'nodes.[].attributes.[].reason', 'reason']);
// The coded fields that only some shapes of their record hold (C8, E90): `specificity` of a product, absent for a brand.
const OPTIONAL_CODES = new Set(['catalogs.[].reference.specificity', 'nodes.[].catalogs.[].reference.specificity', 'interpretation.value.specificity',
  'relationships.[].interpretation.value.specificity']);

test('S18-GF3 E34 a null coded field that the owner always writes shows graph.code.unreadable, not graph.value.none', () => {
  let required = 0, nullable = 0;
  for (const [root, kind] of Object.entries(GRAPH_DISPLAY)) {
    const leaves = root === 'withheld' ? [['', kind]] : codeLeaves(kind);
    for (const [path, leaf] of leaves) {
      const optional = NULLABLE_CODES.has(path) || OPTIONAL_CODES.has(path);
      const expected = optional ? catalogs.en['graph.value.none'] : catalogs.en['graph.code.unreadable'];
      if (optional) nullable += 1; else required += 1;
      for (const value of [null, undefined]) assert.equal(text(leaf, value), expected, `${root} ${path} ${value}`);
    }
  }
  assert.ok(required > 20 && nullable === 3 + 4, `${required} ${nullable}`);
  // The relationship basis through the record and the path read.
  assert.equal(graphDisplayAt(GRAPH_DISPLAY.relationship, {basis: null}, ['basis']).text(tr(en)), 'This value cannot be read.');
  assert.equal(graphDisplayAt(GRAPH_DISPLAY.relationship, {basis: null}, ['basis']).text(tr(ko)), catalogs.ko['graph.code.unreadable']);
  assert.ok(text(GRAPH_DISPLAY.relationship, {relationship_id: 'r', basis: null}).includes('This value cannot be read.'));
  // Control: an absent optional record field stays out of the record text (the required predicate and basis are there, C8).
  assert.ok(!text(GRAPH_DISPLAY.relationship, {relationship_id: 'r', predicate: 'author_account', basis: 'observed'}).includes('This value cannot be read.'));
});

// S18 round 1: C8 (a missing required code inside a record) -------------------------------------------------------------------

const UNREADABLE = 'This value cannot be read.';
const caption = {assertion_id: 'a', subject_id: 's', field: 'caption', value: 'example caption', locator: '$.caption', reason: null};

test('C8 AC13 a missing required code in a record shows the unreadable text', () => {
  const attribute = text(GRAPH_DISPLAY.entity, {entity_id: 'e', label: 'x', basis: 'observed', attributes: [caption]});
  assert.ok(attribute.includes(`State: ${UNREADABLE}`), attribute);
  const korean = text(GRAPH_DISPLAY.entity, {entity_id: 'e', label: 'x', basis: 'observed', attributes: [caption]}, ko);
  assert.ok(korean.includes(`${catalogs.ko['graph.label.state']}: ${catalogs.ko['graph.code.unreadable']}`), korean);
  const basis = text(GRAPH_DISPLAY.entity, {entity_id: 'e', label: 'x'});
  assert.ok(basis.includes(`Basis: ${UNREADABLE}`), basis);
  // Near-miss controls: a missing optional reason stays omitted; a brand reference has no specificity and shows no unreadable text.
  // The owner writes each attribute with its state and the identity keys of its subject (smi_knowledge/graph/store.py).
  const owned = {...caption, state: 'observed', platform: 'test', namespace: 'public', kind: 'content', native_id: 'post-1'};
  const withState = text(GRAPH_DISPLAY.entity, {entity_id: 'e', label: 'x', basis: 'observed', attributes: [owned]});
  assert.ok(!withState.includes(UNREADABLE), withState);
  const { reason: _reason, ...noReason } = owned;
  const omitted = text(GRAPH_DISPLAY.entity, {entity_id: 'e', label: 'x', basis: 'observed', attributes: [noReason]});
  assert.ok(!omitted.includes(UNREADABLE) && !omitted.includes('Reason'), omitted);
  const brand = text(GRAPH_DISPLAY.entity, {...entity, catalogs: [{catalog_id: 'c', digest: 'd', recorded_by: 'h', recorded_at: '2026-10-01T00:00:00+00:00',
    reference: {id: 'b1', name: 'Aster', aliases: ['aster']}}]});
  assert.ok(!brand.includes(UNREADABLE), brand);
  const brandMention = text(GRAPH_DISPLAY.relationship, {relationship_id: 'r', source: 's', target: 't', predicate: 'brand_mention', basis: 'derived',
    interpretation: {basis: 'derived', state: 'supported', review_status: 'unreviewed', predicate: 'brand_mention',
      value: {brand_id: 'b1', interpretation: 'literal_catalog_alias', stance: 'not_assessed'}}});
  assert.ok(!brandMention.includes(UNREADABLE), brandMention);
});

// Every code that the owner writes in every shape of its record (E90): a missing key is unreadable. `specificity` exists only for a
// product (smi_knowledge/catalog.py, extraction.py), so it is optional.
const REQUIRED_CODES = ['page.status', 'page.nodes.[].identity.kind', 'page.nodes.[].basis', 'page.nodes.[].attributes.[].state',
  'page.nodes.[].attributes.[].value.kind', 'page.nodes.[].attributes.[].kind', 'page.nodes.[].metrics.[].precision', 'page.nodes.[].metrics.[].kind',
  'page.nodes.[].support.[].publication_context.publication_producer.kind', 'page.relationships.[].predicate', 'page.relationships.[].basis',
  'page.relationships.[].interpretation.basis', 'page.relationships.[].interpretation.state', 'page.relationships.[].interpretation.review_status',
  'page.relationships.[].interpretation.predicate', 'page.relationships.[].interpretation.value.interpretation',
  'page.relationships.[].interpretation.value.stance', 'page.relationships.[].support.publication_context.publication_producer.kind',
  'page.traversal.direction', 'page.result_statement.decision', 'page.result_statement.market_coverage',
  'page.result_statement.source_coverage.scope', 'entity.identity.kind', 'entity.basis', 'entity.attributes.[].state',
  'entity.attributes.[].value.kind', 'entity.attributes.[].kind', 'entity.metrics.[].precision', 'entity.metrics.[].kind',
  'entity.support.[].publication_context.publication_producer.kind', 'relationship.predicate', 'relationship.basis',
  'relationship.interpretation.basis', 'relationship.interpretation.state', 'relationship.interpretation.review_status',
  'relationship.interpretation.predicate', 'relationship.interpretation.value.interpretation', 'relationship.interpretation.value.stance',
  'relationship.support.publication_context.publication_producer.kind', 'header.status', 'header.producer.kind', 'command.status'];

/** Every record of the schema below `kind`: `[path, record]`. */
function records(kind, path) {
  switch (kind.kind) {
    case 'record': return [[path, kind], ...Object.entries(kind.fields).flatMap(([key, field]) => records(field, [...path, key]))];
    case 'list': return records(kind.item, [...path, '[]']);
    case 'entries': return records(kind.item, [...path, '*']);
    case 'exact': return kind.shapes.flatMap(shape => records(shape, path));
    case 'value': return kind.object ? records(kind.object, path) : [];
    default: return [];
  }
}

test('C8 AC13 every record and field list: a missing required code shows its label and the unreadable text, a missing optional field is omitted', () => {
  const required = new Set();
  let checked = 0;
  for (const [root, kind] of Object.entries(GRAPH_DISPLAY)) {
    for (const [path, record] of records(kind, [root])) {
      const fields = Object.entries(record.fields);
      const expected = fields.filter(([, field]) => field.required).map(([key]) => key);
      expected.forEach(key => required.add([...path, key].join('.')));
      for (const i18n of [en, ko]) {
        const shown = graphDisplay(record, {}).text(tr(i18n));
        const parts = expected.map(key => `${i18n.t(`graph.label.${key}`)}: ${i18n.t('graph.code.unreadable')}`);
        assert.equal(shown, parts.length ? parts.join('; ') : i18n.t('graph.value.none'), `${path.join('.')} ${i18n.locale}`);
      }
      checked += 1;
    }
  }
  assert.ok(checked > 30, `${checked}`);
  assert.deepEqual([...required].sort(), [...REQUIRED_CODES].sort());
});
