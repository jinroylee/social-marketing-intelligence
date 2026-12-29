/** D1 AC4 on the screen `/schedules`: the day bounds (E27 to E29) and the switch lines of the stopped instances (E30 to E36, E40, E41).
 * The real client module runs over the recorded bodies of `discovery-values.mjs`, the fake clock and the real freshness controller. */
import assert from 'node:assert/strict';
import test from 'node:test';

import {createApi} from '../../src/smi_review/static/client/api.mjs';
import {mountDiscovery, staleBoundMs} from '../../src/smi_review/static/client/discovery.mjs';
import {createFreshness} from '../../src/smi_review/static/client/freshness.mjs';
import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import {capabilities, health, schedule} from './discovery-values.mjs';
import {createDocument} from './dom.mjs';
import {BASE, clock} from './fixtures.mjs';

const ORIGIN = 'http://127.0.0.1:1';
const SWITCH = {en: 'Schedule component of each runtime instance', ko: '각 런타임 인스턴스의 일정 구성 요소'};
const HOUR = hour => `2026-10-28T${hour}:00+00:00`;

/** One DR3 instance: `on` is its schedule switch and `at` is its "last recorded" time. */
function instance(state, {on = true, at = HOUR('10:00'), start = HOUR('08:00')} = {}) {
  const item = health({state}).instances[0];
  item.components.schedule.enabled = on;
  return Object.assign(item, {heartbeat_at: at, started_at: start});
}
const body = (instances, changes = {}) => health({instances, instance_count: instances.length, ...changes});
const E30 = () => [instance('running'), instance('stale'), instance('stopped', {at: HOUR('09:00')}), instance('stopped', {on: false, at: HOUR('07:00')}),
  instance('stopped', {at: HOUR('06:00')}), instance('stopped', {at: HOUR('05:00')})];

/** Mount D1. `server.schedule` and `server.health` may change; `server.silent` true means that DR3 gives no answer. */
async function mount({locale = 'en', zone = 'Asia/Seoul', instances = [instance('running')], changes = {}} = {}) {
  const document = createDocument(['data-discovery']), root = document.querySelector('[data-discovery]');
  root.setAttribute('data-runtime-interval-seconds', '60');
  root.setAttribute('data-revalidation-interval-seconds', '15');
  const server = {schedule: schedule({accounting_timezone: zone}), health: body(instances, changes), silent: false};
  const reads = {'/schedules': () => server.schedule, '/runtime/health': () => server.health, '/source-capabilities': () => capabilities()};
  let unanswered = 0;
  const fetch = async url => {
    const path = new URL(url).pathname.slice('/api/v1'.length);
    if (path === '/runtime/health' && server.silent) { unanswered++; await new Promise(() => {}); }
    return new Response(JSON.stringify({api_version: 1, correlation_id: '12345678-1234-1234-1234-123456789abc', checked_at: new Date(BASE).toISOString(),
      kind: 'read', data: reads[path](), allowed_actions: [], content_state: 'source_free', frontier: null, display_valid_until: null}),
    {status: 200, headers: {'content-type': 'application/json'}});
  };
  const time = clock(), events = new EventTarget(), translator = createI18n(undefined, locale);
  mountDiscovery({document, api: createApi({origin: ORIGIN, fetch}), translator, freshness: createFreshness({clock: time, timers: time, events}), events, clock: time});
  const settle = async () => { for (let turn = 0; turn < 20; turn++) await new Promise(resolve => setImmediate(resolve)); };
  await settle();
  const all = selector => root.querySelectorAll(selector);
  return {root, server, translator, all, one: selector => all(selector)[0] ?? null, unanswered: () => unanswered,
    text: selector => all(selector)[0]?.textContent ?? null,
    /** The switch lines without their label, and a check that each index is its position. */
    lines: () => {
      const label = `${SWITCH[translator.locale]}: `, nodes = all('[data-discovery-switch]');
      assert.deepEqual(nodes.map(node => node.getAttribute('data-discovery-switch')), nodes.map((_, index) => String(index)));
      return nodes.map(node => { assert.ok(node.textContent.startsWith(label), node.textContent); return node.textContent.slice(label.length); });
    },
    revalidate: async () => { await time.tick(15_000); await settle(); }};
}
const bounds = s => ['day_start', 'day_end'].map(name => s.text(`[data-discovery-field="allowance.${name}"]`));

test('E27, E28: a day bound names one zone, and it is the zone of its value', async () => {
  assert.deepEqual(bounds(await mount()), ['Day start: 2026-10-04 00:00:00 (Asia/Seoul)', 'Day end: 2026-10-05 00:00:00 (Asia/Seoul)']);
  assert.deepEqual(bounds(await mount({locale: 'ko'})), ['하루 시작: 2026-10-04 00:00:00 (Asia/Seoul)', '하루 끝: 2026-10-05 00:00:00 (Asia/Seoul)']);
});

test('E29: the zone UTC, and a zone that the browser refuses, which shows UTC and the installed note', async () => {
  const labels = {en: ['Day start', 'Day end'], ko: ['하루 시작', '하루 끝']};
  const note = {en: 'This browser does not support the stored time zone. Times show in UTC.', ko: '이 브라우저는 저장된 시간대를 지원하지 않습니다. 시간은 UTC로 표시됩니다.'};
  for (const locale of ['en', 'ko']) {
    for (const zone of ['UTC', 'Factory']) {
      const s = await mount({locale, zone});
      assert.deepEqual(bounds(s), [`${labels[locale][0]}: 2026-10-03 15:00:00 (UTC)`, `${labels[locale][1]}: 2026-10-04 15:00:00 (UTC)`]);
      assert.equal(s.text('[data-discovery-zone-note]'), zone === 'UTC' ? null : note[locale]);
    }
  }
});

const E30_LINES = ['Yes (Running now)', 'Yes (Stale: no recent heartbeat) last recorded at 2026-10-28 19:00:00 (Asia/Seoul)',
  'Yes (Stopped) last recorded at 2026-10-28 18:00:00 (Asia/Seoul) 3 stopped instances in this list',
  'No (Stopped) last recorded at 2026-10-28 16:00:00 (Asia/Seoul)'];

test('E30, E35: the stopped instances with one switch value share a line; the health panel keeps each instance', async () => {
  const s = await mount({instances: E30()});
  assert.deepEqual(s.lines(), E30_LINES);
  assert.equal(s.all('[data-runtime-instance]').length, 6);
});

test('E31: the shared line shows the newest "last recorded" time, not the time of the first instance', async () => {
  const s = await mount({instances: [instance('stopped', {start: HOUR('12:00'), at: HOUR('12:00')}), instance('stopped', {start: HOUR('09:00'), at: HOUR('18:00')})]});
  assert.deepEqual(s.lines(), ['Yes (Stopped) last recorded at 2026-10-29 03:00:00 (Asia/Seoul) 2 stopped instances in this list']);
});

test('E31: the newest time is an instant, not the greatest text', async () => {
  // 23:30+09:00 is 14:30 UTC: its text is greater than the text of 18:00 UTC.
  const s = await mount({zone: 'UTC', instances: [instance('stopped', {at: HOUR('18:00')}), instance('stopped', {at: '2026-10-28T23:30:00+09:00'})]});
  assert.deepEqual(s.lines(), ['Yes (Stopped) last recorded at 2026-10-28 18:00:00 (UTC) 2 stopped instances in this list']);
});

test('E32: a shared line has the place of its first instance', async () => {
  const time = ' last recorded at 2026-10-28 19:00:00 (Asia/Seoul)', count = ' 2 stopped instances in this list';
  const switched = await mount({instances: [instance('stopped'), instance('stopped', {on: false}), instance('stopped')]});
  assert.deepEqual(switched.lines(), [`Yes (Stopped)${time}${count}`, `No (Stopped)${time}`]);
  const stale = await mount({instances: [instance('stopped'), instance('stale'), instance('stopped')]});
  assert.deepEqual(stale.lines(), [`Yes (Stopped)${time}${count}`, `Yes (Stale: no recent heartbeat)${time}`]);
});

test('E33: an unknown state and an unreadable switch value keep one line for each instance', async () => {
  const time = {en: 'last recorded at 2026-10-28 19:00:00 (Asia/Seoul)', ko: '마지막 기록 시각: 2026-10-28 19:00:00 (Asia/Seoul)'};
  for (const [locale, paused, damaged] of [['en', 'Yes (Unknown value)', 'Stored value cannot be read (Stopped)'],
    ['ko', '예 (알 수 없는 값)', '저장된 값을 읽을 수 없음 (중지됨)']]) {
    const states = await mount({locale, instances: [instance('paused'), instance('paused')]});
    assert.deepEqual(states.lines(), Array(2).fill(`${paused} ${time[locale]}`));
    const switches = await mount({locale, instances: [instance('stopped', {on: 'yes'}), instance('stopped', {on: 'yes'})]});
    assert.deepEqual(switches.lines(), Array(2).fill(`${damaged} ${time[locale]}`));
  }
});

test('E34: when DR3 gives no answer for longer than the stale bound, only the running line changes', async () => {
  const s = await mount({instances: E30()});
  assert.deepEqual(s.lines(), E30_LINES);
  s.server.silent = true;
  for (let turn = 0; turn <= staleBoundMs(60, 15) / 15_000; turn++) await s.revalidate();
  assert.ok(s.unanswered() > 0);
  assert.ok(s.one('[data-discovery-health-not-current]'));
  assert.deepEqual(s.lines(), ['Yes (Running now) last recorded at 2026-10-28 19:00:00 (Asia/Seoul)', ...E30_LINES.slice(1)]);
});

test('E36: a change of the locale changes the count text and the labels', async () => {
  const s = await mount({instances: E30()});
  s.translator.set('ko');
  assert.deepEqual(s.lines(), ['예 (현재 실행 중)', '예 (오래됨: 최근 하트비트 없음) 마지막 기록 시각: 2026-10-28 19:00:00 (Asia/Seoul)',
    '예 (중지됨) 마지막 기록 시각: 2026-10-28 18:00:00 (Asia/Seoul) 이 목록의 중지된 인스턴스 3개',
    '아니요 (중지됨) 마지막 기록 시각: 2026-10-28 16:00:00 (Asia/Seoul)']);
  assert.ok(!s.root.textContent.includes('{'));
});

test('E40: the count is the number of instances in the list, and the health panel keeps the full count', async () => {
  const instances = Array.from({length: 20}, () => instance('stopped'));
  for (const [locale, count, fields] of [['en', '20 stopped instances in this list', ['Instance count: 25', 'More instances exist: Yes']],
    ['ko', '이 목록의 중지된 인스턴스 20개', ['인스턴스 수: 25', '더 많은 인스턴스가 있음: 예']]]) {
    const s = await mount({locale, instances, changes: {instance_count: 25, instances_truncated: true}});
    assert.equal(s.lines().length, 1);
    assert.ok(s.lines()[0].endsWith(` ${count}`), s.lines()[0]);
    assert.equal(s.all('[data-runtime-instance]').length, 20);
    assert.deepEqual(['instance_count', 'instances_truncated'].map(name => s.text(`[data-discovery-field="${name}"]`)), fields);
  }
});

test('E41: a "last recorded" time that cannot be read keeps its own line and is not in the count', async () => {
  const UNREADABLE = {state: 'unreadable', code: 'schedule_state_unreadable'};
  for (const [locale, unread, shared] of [
    ['en', 'Yes (Stopped) last recorded at Stored value cannot be read', 'Yes (Stopped) last recorded at 2026-10-29 03:00:00 (Asia/Seoul) 2 stopped instances in this list'],
    ['ko', '예 (중지됨) 마지막 기록 시각: 저장된 값을 읽을 수 없음', '예 (중지됨) 마지막 기록 시각: 2026-10-29 03:00:00 (Asia/Seoul) 이 목록의 중지된 인스턴스 2개']]) {
    for (const damaged of [UNREADABLE, 'infinity', 7]) {
      const three = await mount({locale, instances: [instance('stopped', {at: damaged}), instance('stopped', {at: HOUR('18:00')}), instance('stopped', {at: HOUR('08:30')})]});
      assert.deepEqual(three.lines(), [unread, shared]);
      const two = await mount({locale, instances: [instance('stopped', {at: damaged}), instance('stopped', {at: damaged})]});
      assert.deepEqual(two.lines(), [unread, unread]);
    }
  }
});

test('AC4: with no instance the panel keeps its installed text', async () => {
  const s = await mount({instances: []});
  assert.equal(s.text('[data-discovery-switch]'), 'No runtime instance is recorded.');
});
