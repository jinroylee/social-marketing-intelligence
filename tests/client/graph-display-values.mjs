/** Launched by tests/test_graph_display.py: real PR, GR1 and GC1 values through the one S18 display function (AC12, E48, E124).
 *
 * Argument: a JSON file `{values: {root: [value, ...]}}` whose roots are GRAPH_DISPLAY roots. The script prints `REPORT <json>`:
 * `maps` (the codes of each graph code map, by catalog prefix), `schema` (every leaf path of each root, `[]` for a list item),
 * `visited` (the leaf paths that the values hold, with `codes` the code leaves that hold a string and `nulls` the code leaves that hold
 * null), and for each locale (`en`, `ko`)
 * and root the text and the codes of `graphDisplay` for each value.
 */
import {readFile} from 'node:fs/promises';
import {GRAPH_CODE_MAPS, GRAPH_DISPLAY, graphDisplay} from '../../src/smi_review/static/client/graph-display.mjs';
import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';

const {values} = JSON.parse(await readFile(process.argv[2], 'utf8'));
const plain = value => value !== null && typeof value === 'object' && !Array.isArray(value);

/** Every leaf path below `kind`: a record field adds its key, a list item adds `[]`, an exact shape adds its fields. */
function leaves(kind, path = []) {
  switch (kind.kind) {
    case 'record': return Object.entries(kind.fields).flatMap(([key, field]) => leaves(field, [...path, key]));
    case 'list': return leaves(kind.item, [...path, '[]']);
    case 'entries': return leaves(kind.item, [...path, '*']);
    case 'exact': return [...new Set(kind.shapes.flatMap(shape => leaves(shape, path)))];
    case 'value': return [path.join('.'), ...(kind.object ? leaves(kind.object, path) : [])];
    default: return [path.join('.')];
  }
}

/** The leaf paths that `value` holds under `kind`, and the code leaves that hold a string. */
function visit(kind, value, path, found) {
  if (value === undefined) return;
  switch (kind.kind) {
    case 'record':
      if (plain(value)) for (const [key, field] of Object.entries(kind.fields)) visit(field, value[key], [...path, key], found);
      return;
    case 'list':
      if (Array.isArray(value)) for (const item of value) visit(kind.item, item, [...path, '[]'], found);
      return;
    case 'entries':
      if (plain(value)) for (const item of Object.values(value)) visit(kind.item, item, [...path, '*'], found);
      return;
    case 'exact': {
      const shape = plain(value) && kind.shapes.find(item => Object.keys(item.fields).sort().join() === Object.keys(value).sort().join());
      if (shape) visit(shape, value, path, found);
      return;
    }
    case 'value':
      found.leaves.add(path.join('.'));
      if (plain(value) && kind.object) visit(kind.object, value, path, found);
      return;
    default:
      found.leaves.add(path.join('.'));
      if (['code', 'field', 'missing'].includes(kind.kind) && typeof value === 'string') found.codes.add(path.join('.'));
      if (kind.kind === 'code' && value === null) found.nulls.add(path.join('.'));
  }
}

const report = {maps: Object.fromEntries(Object.entries(GRAPH_CODE_MAPS).map(([prefix, map]) => [prefix, Object.keys(map)]))};
report.schema = Object.fromEntries(Object.entries(GRAPH_DISPLAY).map(([root, kind]) => [root, leaves(kind)]));
report.visited = Object.fromEntries(Object.entries(values).map(([root, items]) => {
  const found = {leaves: new Set(), codes: new Set(), nulls: new Set()};
  for (const value of items) visit(GRAPH_DISPLAY[root], value, [], found);
  return [root, {leaves: [...found.leaves].sort(), codes: [...found.codes].sort(), nulls: [...found.nulls].sort()}];
}));
for (const locale of ['en', 'ko']) {
  const i18n = createI18n(undefined, locale);
  const tr = {t: (key, params) => i18n.t(key, params), zone: 'UTC'};
  report[locale] = Object.fromEntries(Object.entries(values).map(([root, items]) => [root, items.map(value => {
    const shown = graphDisplay(GRAPH_DISPLAY[root], value);
    return {text: shown.text(tr), codes: shown.codes};
  })]));
}
console.log(`REPORT ${JSON.stringify(report)}`);
