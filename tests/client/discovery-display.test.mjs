/** S16 AC10 display of D1 values (rows E39 and E41): a walk over every leaf of DISCOVERY_DISPLAY in EN and KO.
 *
 * Each code leaf shows each code of its maps as the catalog text of that code; null, the unreadable value, a wrong JSON
 * type and an unknown code each show their own catalog text. No text holds its own code as a word, and no catalog text
 * equals its code. `tests/test_discovery_display.py` checks that each map holds the owner set, and renders real D1 bodies.
 */
import assert from 'node:assert/strict';
import test from 'node:test';

import {catalogs, DISCOVERY_DISPLAY, DISCOVERY_FIELD_TEXT, DISCOVERY_MAP_PREFIXES, discoveryDisplay, discoveryDisplayAt, discoveryTime,
  discoveryZoneSupported} from '../../src/smi_review/static/client/catalogs.mjs';
import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';

/** The code leaves of DISCOVERY_DISPLAY (a list item is `*`): a new code leaf must be added here, so the walk covers it. */
const CODE_LEAVES = [
  'schedule.cadence', 'schedule.catch_up', 'schedule.mode', 'schedule.live_authority.state', 'schedule.live_authority.reason',
  'schedule.current.route_authority.route', 'schedule.current.route_authority.capability.route',
  'schedule.current.route_authority.selection_policy.method', 'schedule.current.route_authority.selection_policy.recency_rule',
  'schedule.current.route_authority.selection_policy.engagement_rule', 'schedule.current.route_authority.selection_policy.trend_baseline',
  'schedule.current.route_authority.selection_policy.unknown_disposition',
  'schedule.current.route_authority.supplementation_policy.field', 'schedule.current.route_authority.supplementation_policy.route',
  'schedule.allowance.enforcement', 'schedule.allowance.counts',
  'schedule.occurrences.*.status', 'schedule.occurrences.*.reason', 'schedule.occurrences.*.task.status', 'schedule.occurrences.*.task.outcome',
  'schedule.configurations.*.mode', 'schedule.route_basis.route', 'schedule.route_basis.selection_policy.method',
  'schedule.route_basis.selection_policy.recency_rule', 'schedule.route_basis.selection_policy.engagement_rule',
  'schedule.route_basis.selection_policy.trend_baseline', 'schedule.route_basis.selection_policy.unknown_disposition', 'schedule.route_basis.trend',
  'configuration.route_authority.route', 'configuration.route_authority.capability.route', 'configuration.route_authority.selection_policy.method',
  'configuration.route_authority.selection_policy.recency_rule', 'configuration.route_authority.selection_policy.engagement_rule',
  'configuration.route_authority.selection_policy.trend_baseline', 'configuration.route_authority.selection_policy.unknown_disposition',
  'configuration.route_authority.supplementation_policy.field', 'configuration.route_authority.supplementation_policy.route',
  'configuration.mode', 'health.instances.*.state', 'health.instances.*.components.schedule.state', 'health.instances.*.components.schedule.reason',
  'health.instances.*.components.tasks.state', 'health.instances.*.components.tasks.reason', 'health.instances.*.components.polling.state',
  'health.instances.*.components.polling.reason', 'health.instances.*.components.volume.state', 'health.instances.*.components.volume.reason',
  'health.instances.*.components.engagement.state', 'health.instances.*.components.engagement.reason', 'health.instances.*.components.notifications.state', 'health.instances.*.components.notifications.reason', 'health.instances.*.components.maintenance.state', 'health.instances.*.components.maintenance.reason', 'capability.operations.*',
  'capability.task_integration', 'capability.readiness.configuration', 'capability.readiness.permission', 'capability.readiness.access',
  'capability.readiness.activation', 'capability.readiness.manifest_check', 'capability.readiness.missing_prerequisites.*', 'receipt.status',
  'receipt.mode', 'receipt.no_occurrence_reason', 'error.reason'];

const UNREADABLE = Object.freeze({state: 'unreadable', code: 'schedule_value_unreadable'});
/** A value of a wrong JSON type for each leaf kind. */
const WRONG = {data: {}, count: 1.5, flag: 'true', code: 7, time: 7, prerequisite: 7, counts: []};

/** Every leaf of the schema: `{name, kind}`; records and lists are walked, a list item is `*`. */
function leaves() {
  const out = [];
  const walk = (kind, path) => {
    if (kind.kind === 'record') return Object.entries(kind.fields).forEach(([key, field]) => walk(field, [...path, key]));
    if (kind.kind === 'list') return walk(kind.item, [...path, '*']);
    out.push({name: path.join('.'), kind});
  };
  Object.entries(DISCOVERY_DISPLAY).forEach(([root, kind]) => walk(kind, [root]));
  return out;
}

const translator = locale => {
  const i18n = createI18n(undefined, locale);
  return {t: (key, params) => i18n.t(key, params), zone: 'Asia/Seoul'};
};
const text = (kind, value, tr) => discoveryDisplay(kind, value).text(tr);
const word = code => new RegExp(`(^|[^A-Za-z0-9_-])${code.replace(/[.*+?^${}()|[\]\\-]/g, '\\$&')}($|[^A-Za-z0-9_-])`);
/** The codes of a code leaf: each key of its maps. */
const codesOf = kind => [...new Set((kind.maps ?? [kind.map]).flatMap(map => Object.keys(map)))];
const mapText = (kind, code, tr) => (kind.maps ?? [kind.map]).find(map => Object.hasOwn(map, code))[code](tr);

test('E41: the schema has leaves, and its code leaves are the literal list of this test', () => {
  const all = leaves();
  assert.ok(all.length > 100);
  assert.deepEqual(all.filter(leaf => ['code', 'prerequisite', 'counts'].includes(leaf.kind.kind)).map(leaf => leaf.name), CODE_LEAVES);
});

for (const locale of ['en', 'ko']) {
  test(`E41: every leaf shows null, unreadable, wrong type, unknown and each code through the catalog (${locale})`, () => {
    const tr = translator(locale), catalog = catalogs[locale];
    const none = catalog['discovery.value.none'], unreadable = catalog['discovery.value.unreadable'], unknown = catalog['discovery.value.unknown'];
    const visited = new Set();
    let shown = 0;
    for (const {name, kind} of leaves()) {
      visited.add(name);
      assert.equal(text(kind, null, tr), none, name);
      assert.equal(text(kind, undefined, tr), none, name);
      assert.equal(text(kind, UNREADABLE, tr), unreadable, name);
      assert.equal(text(kind, {state: 'unreadable', code: 'runtime_value_unreadable'}, tr), unreadable, name);
      assert.equal(text(kind, WRONG[kind.kind], tr), unreadable, `${name} wrong type`);
      if (kind.kind === 'code' || kind.kind === 'prerequisite') {
        assert.equal(text(kind, 'zzz_unknown_code', tr), unknown, name);
        for (const code of codesOf(kind)) {
          const result = discoveryDisplay(kind, code), value = result.text(tr);
          assert.equal(value, mapText(kind, code, tr), `${name}=${code}`);
          assert.notEqual(value, code, `${name}=${code}`);
          assert.notEqual(value, catalog['error.unavailable'], `${name}=${code} has no catalog key`);
          assert.doesNotMatch(value, word(code), `${name}=${code}: ${value}`);
          assert.deepEqual(result.codes, [code]);
          shown++;
        }
      }
      if (kind.kind === 'prerequisite') {
        const value = text(kind, 'missing_secret:PILOT_TOKEN', tr);
        assert.equal(value, `${mapText(kind, 'missing_secret', tr)}: PILOT_TOKEN`);
        assert.equal(text(kind, 'zzz:PILOT_TOKEN', tr), unknown);
        assert.equal(text(kind, ':missing_secret', tr), unknown);
      }
      if (kind.kind === 'counts') {
        for (const code of codesOf(kind)) assert.equal(text(kind, {[code]: 3}, tr), `${mapText(kind, code, tr)}: 3`, `${name}=${code}`);
        assert.equal(text(kind, {zzz: 1}, tr), `${unknown}: 1`);
        assert.equal(text(kind, {new_posts: 'x'}, tr), `${mapText(kind, 'new_posts', tr)}: ${unreadable}`);
      }
      if (kind.kind === 'count') {
        assert.equal(text(kind, 0, tr), '0');
        assert.equal(text(kind, Number.MAX_SAFE_INTEGER + 1, tr), unreadable, name);
      }
      if (kind.kind === 'flag') assert.deepEqual([text(kind, true, tr), text(kind, false, tr)], [catalog['discovery.value.yes'], catalog['discovery.value.no']]);
      if (kind.kind === 'data') assert.equal(text(kind, '<img src=x>', tr), '<img src=x>', name);
      if (kind.kind === 'time') {
        assert.equal(text(kind, '2026-12-18T00:00:00+00:00', tr), catalog['discovery.time.at'].replace('{time}', '2026-12-18 09:00:00').replace('{zone}', 'Asia/Seoul'));
        assert.equal(text(kind, 'infinity', tr), unreadable, name);
      }
    }
    assert.deepEqual([...visited].sort(), leaves().map(leaf => leaf.name).sort());
    assert.ok(shown > 500);
  });

  test(`E41: no catalog text of a discovery map or label equals its code (${locale})`, () => {
    const tr = translator(locale);
    for (const [prefix, map] of DISCOVERY_MAP_PREFIXES) {
      for (const [code, value] of Object.entries(map)) {
        const shown = value(tr);
        assert.ok(shown && shown !== code && shown !== `${prefix}${code}`, `${prefix}${code}`);
      }
    }
    for (const [field, label] of Object.entries(DISCOVERY_FIELD_TEXT)) assert.notEqual(label(tr), field);
  });
}

test('E39: an unknown code shows the fallback text, and its code stays only in the codes of the result', () => {
  const tr = translator('en');
  const shown = discoveryDisplayAt(DISCOVERY_DISPLAY.health, {instances: [{state: 'paused', components: {schedule: {state: 'sleeping',
    reason: 'new_runtime_reason'}}}]}, ['instances']);
  const value = shown.text(tr);
  for (const code of ['paused', 'sleeping', 'new_runtime_reason']) {
    assert.doesNotMatch(value, word(code));
    assert.ok(shown.codes.includes(code));
  }
  assert.ok(value.includes(catalogs.en['discovery.value.unknown']));
});

test('a record below an unreadable parent shows the unreadable text; a record shows only its declared fields', () => {
  const tr = translator('en');
  assert.equal(discoveryDisplayAt(DISCOVERY_DISPLAY.schedule, {current: UNREADABLE}, ['current', 'document']).text(tr),
    catalogs.en['discovery.value.unreadable']);
  const shown = discoveryDisplay(DISCOVERY_DISPLAY.error, {reason: 'schedule_configuration_conflict', secret: 'x'}).text(tr);
  assert.equal(shown, `${catalogs.en['discovery.field.reason']}: ${catalogs.en['discovery.reason.schedule_configuration_conflict']}`);
});

test('S16-G5: a time shows in the zone with its name; a zone that Intl refuses gives UTC', () => {
  assert.deepEqual(discoveryTime('2026-12-18T15:30:00+00:00', 'America/New_York'), {time: '2026-12-18 10:30:00', zone: 'America/New_York'});
  assert.deepEqual(discoveryTime('2026-12-18T15:30:00+00:00', 'Factory'), {time: '2026-12-18 15:30:00', zone: 'UTC'});
  assert.equal(discoveryTime('not a time', 'UTC'), null);
  assert.equal(discoveryTime(5, 'UTC'), null);
  assert.equal(discoveryZoneSupported('Asia/Seoul'), true);
  assert.equal(discoveryZoneSupported('Factory'), false);
  assert.equal(discoveryZoneSupported(null), false);
  const tr = translator('ko');
  assert.equal(discoveryDisplayAt(DISCOVERY_DISPLAY.schedule, {last_tick_at: '2026-12-18T15:30:00+00:00'}, ['last_tick_at']).text({...tr, zone: undefined}),
    '2026-12-18 15:30:00 (UTC)');
});
