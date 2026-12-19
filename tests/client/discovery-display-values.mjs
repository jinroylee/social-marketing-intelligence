/** Launched by tests/test_discovery_display.py: the D1 code maps and real D1 bodies through the one S16 display function.
 *
 * Argument: a JSON file `{zone, values: {root: [value, ...]}}` whose roots are DISCOVERY_DISPLAY roots. The script prints
 * `REPORT <json>`: `maps` (the codes of each discovery map, by catalog prefix), for each locale (`en`, `ko`) and root the text and
 * the codes of `discoveryDisplay` for each value in `zone`, the unreadable and unknown texts of the catalog, `stubs`: the keys
 * of each client stub of `discovery-values.mjs` (the Python test compares them with the keys of the real bodies, row E67), and
 * `schema`: the key tree of the route authority schema of DR2 and of DR1 `current` (S16-R3-C6).
 */
import {readFile} from 'node:fs/promises';
import {catalogs, DISCOVERY_DISPLAY, DISCOVERY_MAP_PREFIXES, discoveryDisplay} from '../../src/smi_review/static/client/catalogs.mjs';
import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import {capabilities, configuration, health, receipt, schedule} from './discovery-values.mjs';

const {zone, values} = JSON.parse(await readFile(process.argv[2], 'utf8'));
const report = {maps: Object.fromEntries(DISCOVERY_MAP_PREFIXES.map(([prefix, map]) => [prefix, Object.keys(map)]))};
for (const locale of ['en', 'ko']) {
  const i18n = createI18n(undefined, locale);
  const tr = {t: (key, params) => i18n.t(key, params), zone};
  const shown = Object.fromEntries(Object.entries(values).map(([root, items]) => [root, items.map(value => {
    const result = discoveryDisplay(DISCOVERY_DISPLAY[root], value);
    return {text: result.text(tr), codes: result.codes};
  })]));
  report[locale] = {shown, unreadable: catalogs[locale]['discovery.value.unreadable'], unknown: catalogs[locale]['discovery.value.unknown'],
    unavailable: catalogs[locale]['error.unavailable']};
}
const keys = value => Object.keys(value).sort();
// The key tree of a display schema: each record field with the tree of its value (null for a leaf), so the Python test can compare
// the keys that the owner writes with the keys that the screen shows (S16-R3-C6).
const tree = kind => (kind.kind === 'record' ? Object.fromEntries(Object.entries(kind.fields).map(([key, field]) => [key, tree(field)])) : null);
report.schema = {route_authority: tree(DISCOVERY_DISPLAY.configuration.fields.route_authority),
  current_route_authority: tree(DISCOVERY_DISPLAY.schedule.fields.current.fields.route_authority)};
const live = schedule({live: true});
report.stubs = {schedule: keys(live), current: keys(live.current), route_authority: keys(live.current.route_authority),
  allowance: keys(live.allowance), occurrence: keys(live.occurrences[0]), occurrence_task: keys(live.occurrences[0].task),
  summary: keys(live.configurations[0]), route_basis: keys(live.route_basis), configuration: keys(configuration()),
  health: keys(health()), instance: keys(health().instances[0]), component: keys(health().instances[0].components.schedule),
  maintenance: keys(health().maintenance), capabilities: keys(capabilities()), route: keys(capabilities().routes[0]),
  readiness: keys(capabilities().routes[0].readiness), receipt: keys(receipt())};
console.log(`REPORT ${JSON.stringify(report)}`);
