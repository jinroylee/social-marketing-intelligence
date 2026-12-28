/** S29 AC16: the display schema of N1 over the recorded bodies (E135, E136, E137, E139, E216, E236). */
import assert from 'node:assert/strict';
import test from 'node:test';
import {catalogs} from '../../src/smi_review/static/client/catalogs.mjs';
import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import {INBOX_DISPLAY, INBOX_FIELDS, INBOX_MAPS, inboxDisplay} from '../../src/smi_review/static/client/inbox-display.mjs';
import {RECORDED} from './inbox-values.mjs';

const EN = createI18n(undefined, 'en'), KO = createI18n(undefined, 'ko'), BOTH = [EN, KO];
const MARKER = {state: 'unreadable', code: 'notification_value_unreadable'};
const D = INBOX_DISPLAY;
const plain = value => value !== null && typeof value === 'object' && !Array.isArray(value);
/** The schema root of each recorded body. */
const ROOT = name => {
  const data = RECORDED[name].data;
  if (RECORDED[name].kind === 'command') return D.receipt;
  return 'items' in data ? D.page : 'item' in data ? D.event : D.channel;
};
const bodies = Object.keys(RECORDED).filter(name => RECORDED[name].kind !== 'error');

function leaves(kind, path = []) {
  if (kind.kind === 'record') return Object.entries(kind.fields).flatMap(([key, field]) => leaves(field, [...path, key]));
  return kind.kind === 'list' ? leaves(kind.item, [...path, '*']) : [[path.join('.'), kind]];
}
function walk(kind, value, path, seen) {
  if (kind.kind === 'list') { assert.ok(Array.isArray(value), path.join('.')); for (const item of value) walk(kind.item, item, [...path, '*'], seen); return; }
  if (kind.kind !== 'record') { seen.add(path.join('.')); return; }
  if (value === null) return;
  assert.ok(plain(value), path.join('.'));
  for (const [key, item] of Object.entries(value)) {
    assert.ok(Object.hasOwn(kind.fields, key), `undeclared ${[...path, key].join('.')}`);
    walk(kind.fields[key], item, [...path, key], seen);
  }
}

test('E135 each recorded leaf is declared and each declared leaf occurs', () => {
  const seen = new Map(Object.entries(D).map(([name]) => [name, new Set()]));
  const rootName = kind => Object.keys(D).find(name => D[name] === kind);
  for (const name of bodies) walk(ROOT(name), RECORDED[name].data, [], seen.get(rootName(ROOT(name))));
  for (const name of Object.keys(RECORDED).filter(key => RECORDED[key].kind === 'error')) walk(D.error, {reason: RECORDED[name].error.reason}, [], seen.get('error'));
  for (const root of ['page', 'event', 'channel', 'receipt', 'error']) {
    const missing = leaves(D[root]).map(([path]) => path).filter(path => !seen.get(root).has(path));
    // A failed or partial task has a failure; the recorded completion has none, so the two leaves have their own test below.
    assert.deepEqual(missing.filter(path => !path.includes('history.failure.')), [], root);
  }
});

test('E135 the failure of a task has a phase and a code text', () => {
  const FAILURE = D.item.fields.history.fields.failure.fields;
  assert.equal(inboxDisplay(FAILURE.phase, 'ingestion').text(EN), 'Ingestion');
  assert.equal(inboxDisplay(FAILURE.code, 'normalization_failed').text(EN), 'The records could not be normalized.');
});

test('E137 each leaf shows a named text for an unknown code, null, the marker and each wrong type', () => {
  for (const [root, schema] of Object.entries(D)) {
    for (const [path, kind] of leaves(schema)) {
      const where = `${root}.${path}`;
      for (const tr of BOTH) {
        const unreadable = tr.t('inbox.value.unreadable');
        const text = value => inboxDisplay(kind, value).text(tr);
        assert.equal(text(MARKER), unreadable, where);
        for (const wrong of [{}, [], {a: 1}, [1]]) assert.equal(text(wrong), unreadable, where);
        const absent = kind.required ? unreadable : tr.t(root !== 'error' && path.includes('history.') && kind.leaf === 'count' ? 'inbox.value.unknown' : 'inbox.value.none');
        assert.equal(text(null), absent, where);
        assert.equal(text(undefined), absent, where);
        if (kind.leaf === 'code') {
          assert.equal(text('new_code'), tr.t('inbox.code.unknown', {code: 'new_code'}), where);
          assert.equal(text('toString'), tr.t('inbox.code.unknown', {code: 'toString'}), where);
          assert.equal(text(7), unreadable, where);
        } else if (['id', 'text'].includes(kind.leaf)) assert.equal(text(7), unreadable, where);
        else { assert.equal(text('text'), unreadable, where); if (kind.leaf !== 'flag') assert.equal(text(true), unreadable, where); }
      }
    }
  }
});

test('E137 a record and a list of a wrong type show the unreadable text and never throw', () => {
  for (const kind of [D.item, D.event, D.channel, D.page.fields.items, D.event.fields.deliveries]) {
    for (const value of [MARKER, 'text', 7, true]) assert.equal(inboxDisplay(kind, value).text(EN), EN.t('inbox.value.unreadable'));
  }
});

test('E136 each code of each map has an EN and a KO text and no code shows raw', () => {
  for (const [name, map] of Object.entries(INBOX_MAPS)) {
    const kind = {kind: 'code', maps: [map], leaf: 'code'};
    for (const code of Object.keys(map)) {
      for (const tr of BOTH) {
        const text = inboxDisplay(kind, code).text(tr);
        assert.equal(text, catalogs[tr.locale][`inbox.${name}.${code}`]);
        if (code.includes('_')) assert.ok(!text.includes(code), `${name}.${code}`);
      }
      assert.deepEqual(inboxDisplay(kind, code).codes, [code]);
    }
  }
  for (const label of Object.values(INBOX_FIELDS)) for (const tr of BOTH) assert.notEqual(label(tr), tr.t('error.unavailable'));
});

test('E139 a stored text with markup stays the same text', () => {
  const markup = '<img src=x onerror=1>';
  for (const [path, kind] of Object.values(D).flatMap(schema => leaves(schema))) {
    if (['id', 'text'].includes(kind.leaf)) assert.equal(inboxDisplay(kind, markup).text(EN), markup, path);
    if (kind.leaf === 'code') assert.equal(inboxDisplay(kind, markup).text(EN), `Unknown code: ${markup}`, path);
  }
});

test('E236 the six state texts are the contract texts, and no uncertain text holds a failure word', () => {
  const table = {waiting: ['Email waiting to be sent', '이메일 전송 대기 중'], sending: ['Email is being sent', '이메일 전송 중'],
    accepted: ['Email accepted by the mail server', '메일 서버가 이메일을 접수함'], failed: ['Email not sent', '이메일을 보내지 못함'],
    uncertain: ['Email result not known', '이메일 전송 결과를 알 수 없음'], cancelled: ['Email cancelled', '이메일 취소됨']};
  assert.deepEqual(Object.fromEntries(Object.entries(INBOX_MAPS.deliveryState).map(([code, text]) => [code, [text(EN), text(KO)]])), table);
  for (const tr of BOTH) {
    const texts = [tr.t('inbox.part.email'), INBOX_MAPS.deliveryState.uncertain(tr), ...Object.values(INBOX_MAPS.deliveryReason).map(text => text(tr))];
    assert.equal(texts.length, 17);
    for (const text of texts) assert.doesNotMatch(text, /fail|error|실패|오류/i);
  }
});

test('E225 E230 the exact texts of AC16', () => {
  const pairs = {'inbox.disposition.before_frontier': ['Before the activation', '활성화 이전'],
    'inbox.channel.unread': ['Unread (registered events only)', '읽지 않음(등록된 이벤트만)'],
    'inbox.channel.senderMissing': ['This configuration runs no email sender. No email leaves.', '이 설정은 이메일 발신 프로세스를 실행하지 않습니다. 이메일이 전송되지 않습니다.'],
    'inbox.channel.senderConfigured': ['The runtime configuration has the email sender.', '런타임 설정에 이메일 발신 구성 요소가 있습니다.']};
  for (const [key, [en, ko]] of Object.entries(pairs)) assert.deepEqual([catalogs.en[key], catalogs.ko[key]], [en, ko]);
});
