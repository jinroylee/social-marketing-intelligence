/** The inbox screen N1 over recorded reads (S29 AC16, AC17, AC19; E138, E140, E141, E144, E147, E149 to E152, E217, E225, E230). */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';
import {catalogs} from '../../src/smi_review/static/client/catalogs.mjs';
import {INBOX_MAPS} from '../../src/smi_review/static/client/inbox-display.mjs';
import {controlRows} from '../../src/smi_review/static/client/inbox-form.mjs';
import {createFreshness} from '../../src/smi_review/static/client/freshness.mjs';
import {OUTCOME_LINK, itemKey, pageKey} from '../../src/smi_review/static/client/inbox.mjs';
import {mountInbox} from '../../src/smi_review/static/client/inbox.mjs';
import {clockAt} from './graph-dom.mjs';
import {askedKeys, setupInbox} from './inbox-render.mjs';
import {RECORDED} from './inbox-values.mjs';

const en = (key, values = {}) => Object.entries(values).reduce((text, [name, value]) => text.replaceAll(`{${name}}`, value), catalogs.en[key]);
const copy = value => structuredClone(value);
/** A copy of a recorded envelope whose `data` the callback changes. */
const changed = (name, change) => { const envelope = copy(RECORDED[name]); change(envelope.data); return envelope; };
const ITEMS = RECORDED.inbox.data.items, TASK = ITEMS[0], ALERTS = ITEMS.slice(1);
const EVENTS = Object.fromEntries(ITEMS.map(item => [`/inbox/${item.event_id}`, RECORDED[`event_${item.owner_kind}`]]));
const ROUTES = {'/inbox': RECORDED.inbox, '/notifications/channel': RECORDED.channelActive, ...EVENTS};
const MARK = `POST /inbox/${TASK.event_id}/attention`, CHANNEL = 'POST /notifications/channel';
const UNCERTAIN = RECORDED.channelActive.data.attention_needed[0], REISSUE = `POST /notifications/deliveries/${UNCERTAIN.delivery_id}/reissue`;
const FAILED = RECORDED.unavailable, NETWORK = null;

/** Mount the screen, run `check(page)` and close it. */
async function on(options, check) {
  const page = setupInbox({...options, routes: {...ROUTES, ...options.routes}});
  try { await page.settle(); return await check(page); } finally { page.screen.close(); }
}
const list = (routes, check, options = {}) => on({routes, ...options}, check);
const opened = (id, routes, check, options = {}) => on({view: 'event', id, routes, ...options}, check);
const inbox = change => changed('inbox', change);
const part = (page, name, item = TASK.event_id, root = page.root) => {
  const node = root.querySelector(`[data-inbox-item="${item}"]`) ?? root;
  return page.texts(node.querySelector(`[data-inbox-part="${name}"]`));
};
/** An answer that waits for `release()`. */
function held(value) {
  let release;
  const gate = new Promise(resolve => { release = resolve; });
  return {answer: async () => { await gate; return typeof value === 'function' ? value() : value; }, release: () => release()};
}

test('the list shows the heading, the channel panel before the items and one item for each event (P1, P3, AC16)', () => list({}, page => {
  const shown = page.snapshot();
  assert.equal(shown.title, 'Completion inbox');
  assert.deepEqual(shown.items.map(item => item.id), ITEMS.map(item => item.event_id));
  assert.ok(shown.text.indexOf(en('inbox.channel.heading')) < shown.text.indexOf(en('inbox.part.outcome')));
  assert.ok(shown.text.includes(en('inbox.note.availability')));
  assert.deepEqual([...page.keys].sort(), [pageKey(null), 'inbox-channel'].sort());
  assert.deepEqual([...page.reads].sort(), ['/inbox', '/notifications/channel']);
}));

test('E138 each outcome with each email state shows five labelled parts, and the email state does not change the outcome text', async () => {
  const labels = ['outcome', 'history', 'availability', 'attention', 'email'].map(name => en(`inbox.part.${name}`));
  const emails = [...Object.keys(INBOX_MAPS.deliveryState).map(state => ({disposition: 'planned', state})),
    ...Object.keys(INBOX_MAPS.disposition).map(disposition => ({disposition, state: null}))];
  assert.equal(Object.keys(INBOX_MAPS.deliveryState).length, 6);
  assert.ok('not_registered' in INBOX_MAPS.disposition);
  for (const outcome of Object.keys(INBOX_MAPS.outcome)) {
    const from = outcome === 'alert_created' ? ALERTS[0] : TASK, seen = new Set(), emailTexts = new Set();
    const items = emails.map((email, index) => ({...copy(from), outcome, event_id: `00000000-0000-4000-9000-${String(index).padStart(12, '0')}`,
      email: {...copy(from.email), ...email, reason: null}}));
    await list({'/inbox': inbox(data => { data.items = items; })}, page => {
      for (const [index, item] of items.entries()) {
        const node = page.root.querySelector(`[data-inbox-item="${item.event_id}"]`);
        assert.deepEqual(node.querySelectorAll('[data-inbox-part]').map(section => section.querySelector('h4').textContent), labels);
        seen.add(part(page, 'outcome', item.event_id).join('|'));
        const text = part(page, 'email', item.event_id).join('|');
        emailTexts.add(text);
        const {disposition, state} = emails[index];
        assert.ok(text.includes(catalogs.en[state === null ? `inbox.disposition.${disposition}` : `inbox.deliveryState.${state}`]), text);
      }
    });
    assert.equal(seen.size, 1, outcome);
    assert.equal(emailTexts.size, emails.length, outcome);
  }
});

test('E140 the inspector kind outcome_link shows the content of /inbox/{id} with a link in place of "Send again"', async () => {
  for (const item of ITEMS) {
    const pageText = await opened(item.event_id, {}, page => {
      assert.deepEqual([...page.keys].sort(), ['inbox-channel', itemKey(item.event_id)].sort());
      const content = page.root.querySelector('[data-inbox-content]'), back = content.querySelector('[data-inbox-back]');
      assert.equal(back.getAttribute('href'), '/inbox');
      return {text: page.texts(content).slice(1), links: page.links(content).slice(1), again: content.querySelectorAll('[data-inbox-control="reissue"]').length};
    });
    await list({}, async page => {
      await page.click('showBeside', item.event_id);
      assert.equal(page.aside.getAttribute('data-inspector-kind'), OUTCOME_LINK);
      assert.ok(page.keys.includes(itemKey(item.event_id)));
      const kind = catalogs.en[`inbox.ownerKind.${item.owner_kind}`];
      const text = page.texts(page.aside).filter(value => value !== en('inbox.deliveries.sendAgainLink'));
      assert.deepEqual(text, [kind, en('inbox.control.dismissNotice'), ...pageText.text.filter(value => value !== en('inbox.control.reissue'))]);
      assert.equal(page.aside.querySelectorAll('[data-inbox-control="reissue"]').length, 0);
      assert.equal(page.aside.querySelectorAll('[data-inbox-send-again]').length, pageText.again);
      assert.deepEqual(page.links(page.aside).filter(([href]) => href !== `/inbox/${item.event_id}`), pageText.links);
      assert.ok(page.links(page.aside).some(([href]) => href === item.href));
    });
  }
  const {again} = {again: RECORDED.event_task_completion.data.deliveries.filter(row => row.can_reissue).length};
  assert.ok(again > 0, 'the recorded task event has a delivery that can be sent again');
});

test('E141 an accepted delivery states that it is not received, and a simulated one that it was not sent', async () => {
  const email = simulated => inbox(data => { data.items = [{...data.items[0], email: {...data.items[0].email, state: 'accepted', reason: null, simulated}}]; });
  const mode = value => changed('channelActive', data => { data.mode = value; });
  for (const locale of ['en', 'ko']) {
    const text = catalogs[locale];
    await list({'/inbox': email(true), '/notifications/channel': mode('simulated')}, page => {
      assert.ok(part(page, 'email').includes(text['inbox.note.acceptedNotReceived']));
      assert.ok(part(page, 'email').includes(text['inbox.note.simulated']));
      assert.ok(page.snapshot().text.includes(text['inbox.note.simulatedMode']));
    }, {locale});
    await list({'/inbox': email(false), '/notifications/channel': mode('provider')}, page => {
      assert.ok(part(page, 'email').includes(text['inbox.note.acceptedNotReceived']));
      assert.ok(!page.snapshot().text.includes(text['inbox.note.simulated']) && !page.snapshot().text.includes(text['inbox.note.simulatedMode']));
    }, {locale});
  }
});

test('E225, E230 the panel shows the label of the unread count, the frontier disposition and the two sender texts', async () => {
  const before = inbox(data => { data.items = [{...data.items[0], email: {...data.items[0].email, disposition: 'before_frontier', state: null}}]; });
  const TEXT = {en: ['Unread (registered events only)', 'Before the activation', 'This configuration runs no email sender. No email leaves.',
    'The runtime configuration has the email sender.'], ko: ['읽지 않음(등록된 이벤트만)', '활성화 이전',
    '이 설정은 이메일 발신 프로세스를 실행하지 않습니다. 이메일이 전송되지 않습니다.', '런타임 설정에 이메일 발신 구성 요소가 있습니다.']};
  for (const [locale, [unread, frontier, missing, configured]] of Object.entries(TEXT)) {
    for (const sender of [false, true]) {
      const channel = changed('channelActive', data => { data.sender_configured = sender; data.counts.unread = 3; });
      await list({'/inbox': before, '/notifications/channel': channel}, page => {
        const text = page.snapshot().text;
        assert.equal(text[text.indexOf(unread) + 1], '3');
        assert.ok(part(page, 'email').includes(frontier));
        assert.equal(text.includes(missing), !sender);
        assert.equal(text.includes(configured), sender);
      }, {locale});
    }
  }
});

// Commands and focus --------------------------------------------------------------------------------------------------------

/** A stub server that keeps the read state, the channel state and the reissue, so a read after a receipt shows the result. */
function world({marked = false, disabled = false} = {}) {
  const facts = {marked, disabled, reissued: false};
  const attention = item => (item.event_id === TASK.event_id ? {...item, attention: {state: facts.marked ? 'read' : 'unread', changed_at: null}} : item);
  const channel = () => (facts.disabled ? RECORDED.channelDisabled : changed('channelActive', data => {
    if (facts.reissued) data.attention_needed = data.attention_needed.filter(row => row.delivery_id !== UNCERTAIN.delivery_id);
  }));
  return {facts, routes: {
    '/inbox': () => inbox(data => { data.items = data.items.map(attention); }),
    [`/inbox/${TASK.event_id}`]: () => (facts.reissued ? RECORDED.eventReissued : changed('event_task_completion', data => { data.item = attention(data.item); })),
    '/notifications/channel': channel,
    [MARK]: body => { facts.marked = body.payload.state === 'read'; return RECORDED.markedRead; },
    [CHANNEL]: body => { facts.disabled = body.payload.action === 'disable'; return RECORDED.activated; },
    [REISSUE]: () => { facts.reissued = true; return RECORDED.reissued; },
  }};
}

test('E144 the focus follows each row of the focus table', async () => {
  const run = (options, steps) => { const {facts, routes} = world(options); return list(routes, page => steps(page, facts)); };
  await run({}, async page => {
    await page.click('markRead', TASK.event_id);
    assert.equal(page.focused(), `markUnread:${TASK.event_id}`);
    await page.click('markUnread', TASK.event_id);
    assert.equal(page.focused(), `markRead:${TASK.event_id}`);
    await page.click('dismissNotice');
    assert.equal(page.focused(), 'title');
    page.control('markRead', TASK.event_id).focus();
    await page.act({tick: 15_000});
    assert.equal(page.focused(), `markRead:${TASK.event_id}`);
    await page.click('disable');
    assert.equal(page.focused(), 'activate:');
    await page.click('activate');
    assert.equal(page.focused(), 'disable:');
    await page.click('reissue', UNCERTAIN.delivery_id);
    assert.equal(page.focused(), 'status');
  });
  await run({}, async page => {
    await page.click('showBeside', TASK.event_id);
    page.control('closeInspector').focus();
    await page.act({tick: 15_000});
    assert.equal(page.focused(), 'closeInspector:');
    await page.click('closeInspector');
    assert.equal(page.focused(), `showBeside:${TASK.event_id}`);
  });
  const lost = world();
  const answers = [NETWORK, lost.routes[MARK]];
  await list({...lost.routes, [MARK]: body => { const next = answers.shift(); return next === NETWORK ? NETWORK : next(body); }}, async page => {
    await page.click('markRead', TASK.event_id);
    assert.equal(page.focused(), 'status');
    await page.click('resend');
    assert.equal(page.focused(), 'status');
    assert.equal(page.commands.length, 2);
    assert.deepEqual(page.commands[0], page.commands[1], 'the exact resend has the same request ID and body');
  });
  await list({[MARK]: NETWORK}, async page => {
    await page.click('markRead', TASK.event_id);
    await page.click('discardUncertain');
    assert.equal(page.focused(), 'channel');
  });
});

test('E144 a revalidation keeps the focus on each control', async () => {
  const kept = async (page, name, target = null) => {
    const node = page.control(name, target);
    node.focus();
    const reads = page.reads.length, where = page.focused();
    assert.equal(where, `${name}:${target ?? ''}`);
    await page.act({tick: 15_000});
    assert.ok(page.reads.length > reads, name);
    assert.equal(page.focused(), where);
  };
  await list(world({marked: true}).routes, async page => {
    await kept(page, 'markUnread', TASK.event_id);
    await kept(page, 'disable');
    await kept(page, 'reissue', UNCERTAIN.delivery_id);
  });
  await list(world({disabled: true}).routes, page => kept(page, 'activate'));
  await list(world().routes, async page => { await page.click('markRead', TASK.event_id); await kept(page, 'dismissNotice'); });
  await list({[MARK]: NETWORK}, async page => {
    await page.click('markRead', TASK.event_id);
    await kept(page, 'resend');
    await kept(page, 'discardUncertain');
  });
  await list(paged(ITEMS).routes, page => kept(page, 'loadMore'));
});

test('the focus stays in its region when the channel panel has a link to the same event', () => list({}, async page => {
  const target = `/inbox/${TASK.event_id}`, place = page.root.querySelector(`[data-inbox-item="${TASK.event_id}"]`);
  place.querySelectorAll('a').find(node => node.getAttribute('href') === target).focus();
  await page.act({tick: 15_000});
  const active = page.document.activeElement;
  assert.ok(active.isConnected && page.root.querySelector('[data-inbox-list]').querySelectorAll('a').includes(active));
}));

test('a command in progress shows its text and no command control, and an accepted one reads each open view one time (R2, R5)', async () => {
  const {routes} = world(), gate = held(RECORDED.markedRead);
  let waiting = 0;
  await list({...routes, [MARK]: body => { routes[MARK](body); waiting = 1; return gate.answer().finally(() => { waiting = 0; }); }}, async page => {
    await page.click('showBeside', TASK.event_id);
    page.reads.length = 0;
    await page.click('markRead', TASK.event_id);
    assert.equal(page.snapshot().status, en('inbox.status.inFlight', {command: en('inbox.control.markRead')}));
    assert.equal(page.focused(), 'status');
    assert.deepEqual(page.snapshot().controls.filter(name => !['link', 'showBeside'].includes(name)), []);
    assert.equal(page.reads.length, 0);
    gate.release();
    await page.settle();
    assert.deepEqual([...page.reads].sort(), ['/inbox', `/inbox/${TASK.event_id}`, '/notifications/channel']);
    assert.equal(page.snapshot().status, en('inbox.status.receipt', {command: en('inbox.control.markRead'), status: en('inbox.receipt.recorded')}));
    assert.ok(page.control('markUnread', TASK.event_id));
    assert.ok(page.aside.querySelectorAll('[data-inbox-control="markUnread"]').length === 1, 'the inspector shows the new state');
  }, {held: () => waiting});
});

test('each command sends its route and exact body', async () => {
  const {routes} = world();
  await list(routes, async page => {
    await page.click('markRead', TASK.event_id);
    await page.click('disable');
    await page.click('activate');
    await page.click('reissue', UNCERTAIN.delivery_id);
    const [mark, disable, activate, reissue] = page.commands.map(([route, body]) => [route, JSON.parse(body)]);
    assert.deepEqual([mark[0], mark[1].payload], [`/inbox/${TASK.event_id}/attention`, {state: 'read'}]);
    assert.equal(disable[0], '/notifications/channel');
    assert.equal(disable[1].payload.action, 'disable');
    assert.equal(activate[1].payload.action, 'activate');
    assert.equal(activate[1].payload.expected_version, RECORDED.channelDisabled.data.version);
    assert.equal(activate[1].payload.configuration_digest, RECORDED.channelDisabled.data.configuration_digest);
    assert.equal(reissue[0], `/notifications/deliveries/${UNCERTAIN.delivery_id}/reissue`);
    assert.equal(new Set(page.commands.map(([, body]) => JSON.parse(body).request_id)).size, 4);
  });
});

test('a refusal, a conflict and an answer with no reason each show a named text and never a code', async () => {
  const csrf = copy(RECORDED.unavailable), other = copy(RECORDED.invalidPayload), unknown = copy(RECORDED.versionConflict);
  Object.assign(csrf.error, {code: 'csrf_required', phase: 'request'});
  other.error.reason = null;
  unknown.error.reason = 'a_future_reason';
  const cases = [[RECORDED.versionConflict, en('inbox.refusal.channel_version_changed')], [RECORDED.operatorRequired, en('inbox.refusal.notification_operator_required')],
    [csrf, en('inbox.status.reload')], [other, en('inbox.status.refused')], [unknown, en('inbox.code.unknown', {code: 'a_future_reason'})]];
  for (const [answer, reason] of cases) {
    await list({[CHANNEL]: answer}, async page => {
      page.reads.length = 0;
      await page.click('disable');
      assert.equal(page.snapshot().status, en('inbox.status.notice', {command: en('inbox.control.disable'), reason}));
      assert.equal(page.reads.length, answer.error.code === 'conflict' ? 2 : 0, 'R5: only a conflict reads again');
      await page.click('dismissNotice');
      assert.equal(page.snapshot().status, '');
    });
  }
});

test('E147 a language change in each control row keeps the facts and the offers and changes the texts', async () => {
  const gate = held(RECORDED.markedRead), channel = change => changed('channelActive', change);
  let waiting = 0;
  const ROWS = {
    C1: [{[MARK]: () => { waiting = 1; return gate.answer().finally(() => { waiting = 0; }); }}, page => page.click('markRead', TASK.event_id)],
    C2: [{[MARK]: NETWORK}, page => page.click('markRead', TASK.event_id)],
    C3: [{'/inbox': FAILED, '/notifications/channel': FAILED}],
    C4: [{'/notifications/channel': FAILED}],
    C5: [{'/notifications/channel': RECORDED.channelNotActivated}],
    C6: [{'/notifications/channel': RECORDED.channelChanged}],
    C7: [{}],
    C8: [{'/notifications/channel': channel(data => { data.notification_operator = false; })}],
    C9: [{'/notifications/channel': changed('channelNotConfigured', data => { data.notification_operator = true; })}],
    C10: [{'/notifications/channel': RECORDED.channelBlocked}],
  };
  for (const [row, [routes, act]] of Object.entries(ROWS)) {
    await list(routes, async page => {
      await act?.(page);
      assert.ok(controlRows(page.screen.state).includes(row), `${row}: ${controlRows(page.screen.state)}`);
      const facts = copy(page.screen.state), before = page.snapshot(), focus = page.focused();
      const reads = page.reads.length;
      await page.act({locale: 'ko'});
      const after = page.snapshot();
      assert.deepEqual(copy(page.screen.state), facts, row);
      assert.deepEqual(after.controls, before.controls, row);
      assert.deepEqual(after.values, before.values, row);
      assert.equal(page.focused(), focus, row);
      assert.equal(page.reads.length, reads, row);
      assert.notEqual(after.title, before.title);
      assert.notDeepEqual(after.text, before.text);
      if (row === 'C1') { gate.release(); await page.settle(); }
    }, {held: () => waiting});
  }
});

test('each of the rows C1 to C7 shows its named text and exactly its controls, and the links stay', async () => {
  const gate = held(RECORDED.markedRead), pages = paged(ITEMS).routes, mark = en('inbox.control.markRead');
  let waiting = 0;
  const commands = ['markRead', 'markUnread', 'activate', 'disable', 'reissue', 'resend', 'discardUncertain', 'loadMore'];
  const click = page => page.click('markRead', TASK.event_id);
  const off = channel => ({'/inbox': RECORDED.inboxEmpty, '/notifications/channel': channel});
  const reissues = RECORDED.channelActive.data.attention_needed.filter(row => row.can_reissue).map(() => 'reissue');
  const cases = [
    ['C1', {...pages, [MARK]: () => { waiting = 1; return gate.answer().finally(() => { waiting = 0; }); }}, click, en('inbox.status.inFlight', {command: mark}), ['loadMore']],
    ['C2', {...pages, [MARK]: NETWORK}, click, en('inbox.status.uncertain', {command: mark}), ['resend', 'discardUncertain', 'loadMore']],
    ['C3', {'/inbox': FAILED, '/notifications/channel': FAILED}, null, en('inbox.readFailed'), []],
    ['C5', off(RECORDED.channelNotActivated), null, en('inbox.control.activate'), ['activate']],
    ['C5', off(RECORDED.channelDisabled), null, en('inbox.control.activate'), ['activate']],
    ['C6', off(RECORDED.channelChanged), null, en('inbox.control.disable'), ['activate', 'disable']],
    ['C7', off(RECORDED.channelActive), null, en('inbox.control.reissue'), ['disable', ...reissues]],
  ];
  assert.ok(reissues.length > 0);
  for (const [row, routes, act, text, expected] of cases) {
    await list(routes, async page => {
      await act?.(page);
      const shown = page.snapshot();
      assert.ok(controlRows(page.screen.state).includes(row), row);
      assert.ok(shown.text.includes(text) || shown.status.includes(text), `${row}: ${text}`);
      assert.deepEqual(shown.controls.filter(name => commands.includes(name)).sort(), [...expected].sort(), row);
      if (row === 'C1' || row === 'C2') assert.ok(shown.items.every(item => item.links.some(([href]) => href === `/inbox/${item.id}`)), 'the links stay');
      if (row === 'C1') { gate.release(); await page.settle(); }
    }, {held: () => waiting});
  }
  await list({'/inbox': () => new Promise(() => {}), '/notifications/channel': () => new Promise(() => {})}, page => {  // both reads never end
    assert.deepEqual(controlRows(page.screen.state), ['C3']);
    assert.ok(page.snapshot().text.includes(en('inbox.loading')));
    assert.deepEqual(page.snapshot().controls.filter(name => commands.includes(name)), []);
  }, {held: () => 2});
});

test('the rows C8, C9 and C10 show their named text and no channel command', async () => {
  const cases = [[changed('channelActive', data => { data.notification_operator = false; }), en('inbox.channel.operatorRequired'), []],
    [changed('channelNotConfigured', data => { data.notification_operator = true; }), en('inbox.channel.configurationRequired'), []],
    ...[['active', ['disable']], ['configuration_changed', ['disable']], ['not_activated', []], ['disabled', []]].map(([state, controls]) => [
      state === 'active' ? RECORDED.channelBlocked : changed('channelBlocked', data => { data.state = state; }), en('inbox.channelReason.channel_route_disabled'), controls])];
  for (const [answer, text, controls] of cases) {
    await list({'/notifications/channel': answer}, page => {
      assert.ok(page.snapshot().text.includes(text), text);
      assert.deepEqual(page.snapshot().controls.filter(name => ['activate', 'disable', 'reissue'].includes(name)), controls);
    });
  }
});

// Freshness -----------------------------------------------------------------------------------------------------------------

test('E149 each read keeps its values after a failure until the lease ends, then withholds them', async () => {
  for (const failure of [FAILED, NETWORK]) {
    for (const [address, gone, stays] of [['/inbox', page => page.root.querySelectorAll('[data-inbox-item]').length, 'inbox.channel.counts'],
      ['/notifications/channel', page => page.root.querySelector('[data-inbox-channel]').querySelectorAll('[data-inbox-field]').length, 'inbox.note.availability']]) {
      const routes = {[address]: [ROUTES[address], failure]};
      await list(routes, async page => {
        const full = gone(page);
        assert.ok(full > 0);
        await page.act({tick: 15_000});
        assert.equal(gone(page), full, `${address} keeps its values while the lease holds`);
        await page.act({tick: 45_000});
        assert.equal(gone(page), 0, `${address} withholds`);
        assert.ok(page.snapshot().text.includes(en(stays)), 'the other read stays');
      });
    }
    await opened(TASK.event_id, {[`/inbox/${TASK.event_id}`]: [EVENTS[`/inbox/${TASK.event_id}`], failure]}, async page => {
      await page.act({tick: 15_000});
      assert.ok(page.root.querySelector('[data-inbox-statement]'));
      await page.act({tick: 45_000});
      assert.equal(page.root.querySelector('[data-inbox-statement]'), null);
      assert.ok(!JSON.stringify(page.screen.state.items).includes(TASK.subject_id));
    });
  }
});

test('E149 the channel panel withholds at the end of its lease, offers no channel command then and shows again after a good read', async () => {
  const answers = [RECORDED.channelActive, FAILED, FAILED, RECORDED.channelActive], commands = page => page.snapshot().controls.filter(name => ['disable', 'reissue'].includes(name));
  await list({'/notifications/channel': answers}, async page => {
    await page.act({tick: 29_999});
    assert.ok(commands(page).includes('disable') && commands(page).includes('reissue'));
    await page.act({tick: 1});
    assert.deepEqual([commands(page), page.screen.state.channel], [[], null]);
    assert.ok(!page.snapshot().text.includes(RECORDED.channelActive.data.recipient), 'the addresses leave the screen');
    await page.act({tick: 15_000});
    assert.ok(commands(page).includes('disable') && page.snapshot().text.includes(RECORDED.channelActive.data.recipient));
  });
});

test('E149 only a view with leaseSourceFree gives a source-free answer a lease, from the start of its read', async () => {
  const time = clockAt(Date.parse('2026-12-28T06:00:00Z')), factory = createFreshness({clock: time, timers: time, events: new EventTarget(), intervalMs: 30_000});
  const seen = {leased: [], plain: [], late: []};
  let answer;
  const late = new Promise(resolve => { answer = resolve; });
  const view = (key, options, read = async () => (seen[key].includes('shown') ? FAILED : RECORDED.channelActive)) => factory.open({key, read, ...options,
    show: () => seen[key].push('shown'), withhold: outcome => seen[key].push(outcome.reason)}).refresh();
  await Promise.all([view('leased', {leaseSourceFree: true}), view('plain', {})]);
  const reading = view('late', {leaseSourceFree: true}, () => late);
  await time.tick(29_999);
  assert.deepEqual([seen.leased.at(-1), seen.plain.at(-1)], ['shown', 'shown']);
  await time.tick(1);
  assert.ok(seen.leased.includes('expired') && seen.leased.at(-1) !== 'shown');
  assert.equal(seen.plain.at(-1), 'shown');
  answer(RECORDED.channelActive);  // the answer is as old as the maximum age
  await reading;
  assert.ok(!seen.late.includes('shown') && seen.late.includes('expired'));
  factory.close();
});

test('E149 a changed body replaces the values, and a 404 of NR2 clears them at once and shows not found', async () => {
  await list({'/inbox': [RECORDED.inbox, inbox(data => { data.items = [data.items[2]]; })]}, async page => {
    await page.act({tick: 15_000});
    assert.deepEqual(page.snapshot().items.map(item => item.id), [ITEMS[2].event_id]);
  });
  const missing = {[`/inbox/${TASK.event_id}`]: [EVENTS[`/inbox/${TASK.event_id}`], RECORDED.eventNotFound]};
  await opened(TASK.event_id, missing, async page => {
    await page.act({tick: 15_000});
    assert.equal(page.root.querySelector('[data-inbox-statement]'), null);
    assert.ok(page.snapshot().text.includes(en('inbox.notFound')));
    assert.equal(page.snapshot().title, 'Completion inbox');
  });
  await list(missing, async page => {
    await page.click('showBeside', TASK.event_id);
    assert.ok(page.aside.querySelector('[data-inbox-statement]'));
    await page.act({tick: 15_000});
    assert.equal(page.aside.querySelector('[data-inbox-statement]'), null);
    assert.ok(page.texts(page.aside).includes(en('inbox.notFound')));
    assert.ok(page.root.querySelector(`[data-inbox-item="${TASK.event_id}"]`), 'the list keeps its item');
  });
});

test('E150 a withdrawal removes the publication link, the facts and the offer from the list, the page and the inspector', async () => {
  const id = RECORDED.eventWithdrawn.data.item.event_id, publication = '/knowledge/publications/';
  // The recording marks one event and sends one email again before the withdrawal, so the first answer takes those two parts from it.
  const before = inbox(data => { for (const [index, item] of RECORDED.inboxWithdrawn.data.items.entries()) Object.assign(data.items[index], {attention: item.attention, email: item.email}); });
  const routes = {'/inbox': [before, RECORDED.inboxWithdrawn], [`/inbox/${id}`]: [ROUTES[`/inbox/${id}`], RECORDED.eventWithdrawn]};
  const has = links => [links.some(([href]) => href.startsWith(publication)), links.some(([href]) => href.startsWith('/?view=offer'))];
  await list(routes, async page => {
    await page.click('showBeside', id);
    const before = page.snapshot(), facts = () => page.root.querySelectorAll('[data-inbox-field="sample"]').length;
    assert.deepEqual([has(before.links), has(before.inspector.links)], [[true, true], [true, true]]);
    assert.equal(facts(), ALERTS.length);
    const kept = ['outcome', 'history', 'attention', 'email'].map(name => part(page, name));
    await page.act({tick: 15_000});
    const after = page.snapshot();
    assert.deepEqual([has(after.links), has(after.inspector.links)], [[false, false], [false, false]]);
    assert.equal(facts(), RECORDED.inboxWithdrawn.data.items.filter(item => item.availability.facts).length);
    assert.deepEqual(['outcome', 'history', 'attention', 'email'].map(name => part(page, name)), kept);
    assert.equal(page.document.querySelector('[data-inbox]'), page.root, 'no page load');
  });
  await opened(id, routes, async page => {
    assert.deepEqual(has(page.snapshot().links), [true, true]);
    await page.act({tick: 15_000});
    assert.deepEqual(has(page.snapshot().links), [false, false]);
    assert.ok(page.snapshot().text.includes(en('inbox.outcome.usable_update')));
  });
  for (const alert of ALERTS) {  // the facts of an alert, on its page and in the inspector
    const path = `/inbox/${alert.event_id}`, sample = node => node.querySelectorAll('[data-inbox-field="sample"]').length;
    const lost = changed(`event_${alert.owner_kind}`, data => { data.item.availability = {current_support: 'unavailable', facts: null}; });
    await opened(alert.event_id, {[path]: [ROUTES[path], lost]}, async page => {
      const kept = ['outcome', 'attention', 'email'].map(name => part(page, name));
      assert.equal(sample(page.root), 1);
      await page.act({tick: 15_000});
      assert.equal(sample(page.root), 0);
      assert.ok(page.snapshot().text.includes(en('inbox.support.unavailable')));
      assert.deepEqual(['outcome', 'attention', 'email'].map(name => part(page, name)), kept);
    });
    await list({[path]: [ROUTES[path], lost]}, async page => {
      await page.click('showBeside', alert.event_id);
      assert.equal(sample(page.aside), 1);
      await page.act({tick: 15_000});
      assert.equal(sample(page.aside), 0);
    });
  }
});

/** NR2 answers `bodies` in turn (a function gives its body at the time of the read). The read with the index `late` waits for `release()`. */
function lateRead(late, bodies) {
  const gate = held(null);
  let reads = 0, waiting = 0;
  return {held: () => waiting, release: gate.release, route: async () => {
    const index = reads++, next = bodies[Math.min(index, bodies.length - 1)], body = typeof next === 'function' ? next() : next;
    if (index === late) { waiting++; await gate.answer(); waiting--; }
    return body;
  }};
}
const NR2 = `/inbox/${TASK.event_id}`;
/** The inspector: its count of publication and offer links, its result statement, and the targets of its attention controls. */
const beside = page => ({
  links: ['/knowledge/publications/', '/?view=offer'].map(start => page.links(page.aside).filter(([href]) => href.startsWith(start)).length),
  shown: page.aside.querySelector('[data-inbox-statement]') !== null,
  attention: ['markRead', 'markUnread'].map(name => page.aside.querySelectorAll(`[data-inbox-control="${name}"]`).map(node => node.getAttribute('data-inbox-target')))});

test('E150 an older receipt read does not bring back withdrawn values in the inspector', async () => {
  assert.equal(RECORDED.eventWithdrawn.data.item.event_id, TASK.event_id);
  const answers = lateRead(1, [RECORDED.event_task_completion, RECORDED.event_task_completion, RECORDED.eventWithdrawn]);
  await list({[MARK]: RECORDED.markedRead, [NR2]: answers.route}, async page => {
    await page.click('showBeside', TASK.event_id);
    assert.deepEqual(beside(page).links, [1, 1]);
    await page.click('markRead', TASK.event_id);
    assert.equal(answers.held(), 1, 'the receipt read waits');
    page.events.dispatchEvent(new Event('focus'));
    await page.settle();
    assert.deepEqual(beside(page).links, [0, 0]);
    answers.release();
    await page.settle();
    assert.equal(answers.held(), 0);
    assert.deepEqual([beside(page).links, beside(page).shown], [[0, 0], true]);
  }, {held: answers.held});
});

test('an older receipt read does not replace the attention of a newer one in the inspector', async () => {
  const {routes} = world(), answers = lateRead(1, [routes[NR2]]);
  await list({...routes, [NR2]: answers.route}, async page => {
    await page.click('showBeside', TASK.event_id);
    await page.click('markRead', TASK.event_id);
    assert.equal(answers.held(), 1, 'the receipt read of the first command waits');
    await page.click('markUnread', TASK.event_id);
    // The receipt read with the newest number replaces the values (R5); the older one then changes nothing (R1).
    assert.deepEqual(beside(page).attention, [[TASK.event_id], []]);
    answers.release();
    await page.settle();
    assert.equal(answers.held(), 0);
    assert.deepEqual(beside(page).attention, [[TASK.event_id], []]);
    assert.ok(page.root.querySelector('[data-inbox-control="markRead"]'), 'the list has the same state');
  }, {held: answers.held});
  const marked = world(), newest = lateRead(1, [marked.routes[NR2]]);
  await list({...marked.routes, [NR2]: newest.route}, async page => {  // the control: the newest receipt read is the late one
    await page.click('showBeside', TASK.event_id);
    await page.click('markRead', TASK.event_id);
    assert.deepEqual(beside(page).attention, [[], []], 'the old body offers no command that the list does not offer');
    newest.release();
    await page.settle();
    assert.deepEqual(beside(page).attention, [[], [TASK.event_id]]);
  }, {held: newest.held});
});

test('while the read of the newest receipt waits, an older read does not change the inspector', async () => {
  const {routes} = world(), gates = [held(null), held(null)];
  let reads = 0, waiting = 0;
  await list({...routes, [NR2]: async () => {
    const body = routes[NR2](), gate = gates[reads++ - 1];
    if (gate !== undefined) { waiting++; await gate.answer(); waiting--; }
    return body;
  }}, async page => {
    await page.click('showBeside', TASK.event_id);
    await page.click('markRead', TASK.event_id);
    await page.click('markUnread', TASK.event_id);
    assert.equal(waiting, 2, 'both receipt reads wait');
    for (const [index, gate] of gates.entries()) {
      gate.release();
      await page.settle();
      assert.equal(waiting, 1 - index);
      assert.deepEqual(beside(page).attention, [[TASK.event_id], []]);
    }
  }, {held: () => waiting});
});

test('an older not-found answer does not clear the newer values of the inspector, and an older body does not come back after one', async () => {
  const receipt = page => page.click('markRead', TASK.event_id);
  const revalidation = async page => { page.events.dispatchEvent(new Event('focus')); await page.settle(); };
  const found = RECORDED.event_task_completion, lost = RECORDED.eventNotFound;
  // The read that starts first answers last: the receipt read and then the freshness read, and the two in the other order.
  for (const [name, steps] of Object.entries({receiptFirst: [receipt, revalidation], revalidationFirst: [revalidation, receipt]})) {
    for (const [older, newer, shown] of [[lost, found, true], [found, lost, false]]) {
      const answers = lateRead(1, [found, older, newer]);
      await list({[MARK]: RECORDED.markedRead, [NR2]: answers.route}, async page => {
        await page.click('showBeside', TASK.event_id);
        await steps[0](page);
        assert.equal(answers.held(), 1, name);
        await steps[1](page);
        assert.equal(beside(page).shown, shown, name);
        answers.release();
        await page.settle();
        assert.equal(answers.held(), 0, name);
        assert.equal(beside(page).shown, shown, `${name}: the older answer changes nothing`);
        assert.equal(page.texts(page.aside).includes(en('inbox.notFound')), !shown, name);
      }, {held: answers.held});
    }
  }
});

/** The routes and options of a page where `bodies` answer `path` in turn, and the answer with the index `late` reaches the screen only after
 * `release()`. The API client has read that answer before, so its `checked_at` is the time of the read and not the time of its arrival. */
function arriving(path, late, bodies) {
  const gate = held(null);
  let reads = 0;
  const mount = given => mountInbox({...given, api: {...given.api, read: async (address, options) => {
    const index = address === path ? reads++ : -1, response = await given.api.read(address, options);
    if (index === late) await gate.answer();
    return response;
  }}});
  return {routes: {[MARK]: RECORDED.markedRead, [path]: bodies}, options: {mount}, release: gate.release, reads: () => reads};
}
/** The same body with a support that ends `ms` after the read. */
const ending = (envelope, ms) => ({...envelope, display_valid_until: new Date(Date.parse(envelope.checked_at) + ms).toISOString()});
const WITHHELD = {...RECORDED.inbox, content_state: 'withheld', data: {}, frontier: null, display_valid_until: null, allowed_actions: []};
const publications = (page, root) => page.links(root).filter(([href]) => href.startsWith('/knowledge/publications/')).length;
const focusRead = async page => { page.events.dispatchEvent(new Event('focus')); await page.settle(); };
/** The places that a receipt reads again: the address, a body, the body after a withdrawal, and what the place shows. */
const GOVERNED = {
  inspector: {path: NR2, body: RECORDED.event_task_completion, withdrawn: RECORDED.eventWithdrawn, open: (routes, check, options) => list(routes, async page => {
    await page.click('showBeside', TASK.event_id);
    await check(page);
  }, options), links: page => publications(page, page.aside), shown: page => page.aside.querySelector('[data-inbox-statement]') !== null},
  event: {path: NR2, body: RECORDED.event_task_completion, withdrawn: RECORDED.eventWithdrawn, open: (routes, check, options) => opened(TASK.event_id, routes, check, options),
    links: page => publications(page, page.root), shown: page => page.root.querySelector('[data-inbox-statement]') !== null},
  list: {path: '/inbox', body: RECORDED.inbox, withdrawn: RECORDED.inboxWithdrawn, open: list,
    links: page => publications(page, page.root), shown: page => page.root.querySelector(`[data-inbox-item="${TASK.event_id}"]`) !== null},
};
const PANEL = {path: '/notifications/channel', body: RECORDED.channelActive, open: list, shown: page => page.screen.state.channel !== null};

const ENDED = Object.entries(GOVERNED).map(([name, place]) => [`${name}, support ended`, place, ending(place.body, 3_000)]);
const REFUSED = Object.entries({...GOVERNED, channel: PANEL}).map(([name, place]) => [`${name}, withheld`, place, WITHHELD]);
for (const [name, place, older] of [...ENDED, ...REFUSED]) {
  test(`an older receipt read does not clear the newer values (${name})`, async () => {
    const late = arriving(place.path, 1, [place.body, older, place.body]);
    await place.open(late.routes, async page => {
      await page.click('markRead', TASK.event_id);
      assert.equal(late.reads(), 2, 'the receipt read waits');
      await focusRead(page);
      await page.act({tick: 4_000});
      assert.deepEqual([late.reads(), place.shown(page)], [3, true], 'the newer answer shows');
      late.release();
      await page.settle();
      assert.deepEqual([late.reads(), place.shown(page)], [3, true], 'the older answer changes nothing');
    }, late.options);
  });
}
for (const [name, place] of REFUSED) {
  test(`the newest receipt read clears the values when it is withheld (${name})`, async () => {
    const newest = arriving(place.path, 1, [place.body, WITHHELD]);
    await place.open(newest.routes, async page => {
      await page.click('markRead', TASK.event_id);
      assert.equal(place.shown(page), true);
      newest.release();
      await page.settle();
      assert.equal(place.shown(page), false);
    }, newest.options);
  });
}

/** What happens while the receipt read (index 1) waits: the answers of the place in turn, the steps, and the number of reads before the release. */
const LEASES = {
  'the support ends': place => ({bodies: [ending(place.body, 3_000), ending(place.body, 3_000), place.withdrawn], steps: page => page.act({tick: 3_000}), reads: 2, shown: false}),
  'only the support of the late body ends': place => ({bodies: [place.body, ending(place.body, 3_000), place.withdrawn], steps: page => page.act({tick: 4_000}), reads: 2, shown: true}),
  'a newer answer is withheld': place => ({bodies: [place.body, place.body, WITHHELD, place.withdrawn], steps: focusRead, reads: 3, shown: false}),
};
for (const [name, place] of Object.entries(GOVERNED)) {
  for (const [event, plan] of Object.entries(LEASES)) {
    test(`AC19 a receipt read shows no value without a lease and starts the read of its view again (${name}, ${event})`, async () => {
      const {bodies, steps, reads, shown} = plan(place), late = arriving(place.path, 1, bodies);
      await place.open(late.routes, async page => {
        assert.equal(place.links(page), 1);
        await page.click('markRead', TASK.event_id);
        await steps(page);
        assert.deepEqual([late.reads(), place.shown(page)], [reads, shown], 'before the late answer');
        late.release();
        await page.settle();
        assert.deepEqual([late.reads(), place.shown(page), place.links(page)], [reads + 1, true, 0], 'the values are those of the new read');
      }, late.options);
    });
  }
}

test('AC19 a receipt read of the channel shows no value after the end of the lease', async () => {
  const late = arriving(PANEL.path, 1, [PANEL.body, PANEL.body, FAILED]);
  await list(late.routes, async page => {
    await page.click('markRead', TASK.event_id);
    await page.act({tick: 30_000});
    const before = late.reads();
    assert.equal(PANEL.shown(page), false);
    late.release();
    await page.settle();
    assert.deepEqual([late.reads(), PANEL.shown(page)], [before + 1, false]);
  }, late.options);
});

test('an older receipt read does not come back on the event page after a newer not-found answer', async () => {
  const {path, body, shown, links} = GOVERNED.event, late = arriving(path, 1, [body, body, RECORDED.eventNotFound]);
  await opened(TASK.event_id, late.routes, async page => {
    await page.click('markRead', TASK.event_id);
    await focusRead(page);
    assert.equal(shown(page), false);
    late.release();
    await page.settle();
    assert.deepEqual([shown(page), links(page)], [false, 0]);
    assert.ok(page.snapshot().text.includes(en('inbox.notFound')));
  }, late.options);
});

test('E139 a stored text with markup is one text node and adds no element', async () => {
  const markup = '<img src=x onerror=1>', needed = changed('channelActive', data => { data.sender = markup; });
  const elements = page => page.root.descendants().length;
  const plain = await list({'/inbox': RECORDED.inboxEmpty}, elements);
  await list({'/inbox': RECORDED.inboxEmpty, '/notifications/channel': needed}, page => {
    assert.ok(page.snapshot().text.includes(markup));
    assert.equal(elements(page), plain);
    assert.equal(page.root.querySelectorAll('img').length, 0);
  });
});

/** A server with pages of two items over a list that can grow at its start. */
function paged(items) {
  const facts = {items};
  const at = cursor => inbox(data => {
    const start = cursor === null ? 0 : facts.items.findIndex(item => item.event_id === cursor) + 1;
    data.items = facts.items.slice(start, start + 2);
    data.next_cursor = start + 2 < facts.items.length ? data.items.at(-1).event_id : null;
  });
  return {facts, routes: {'/inbox': () => at(null), ...Object.fromEntries(items.map(item => [`/inbox?cursor=${item.event_id}`, () => at(item.event_id)]))}};
}

test('E151 "Load more" opens the next page with the focus on its first item, and a new event loads both pages again in order', async () => {
  const fresh = {...copy(ALERTS[0]), event_id: '00000000-0000-4000-9000-0000000000ff'}, server = paged([fresh, ...ITEMS].slice(1));
  server.routes[`/inbox?cursor=${fresh.event_id}`] = server.routes['/inbox'];
  await list(server.routes, async page => {
    const ids = () => page.snapshot().items.map(item => item.id);
    assert.deepEqual(ids(), ITEMS.slice(0, 2).map(item => item.event_id));
    await page.click('loadMore');
    assert.equal(page.focused(), `item:${ITEMS[2].event_id}`);
    assert.deepEqual(ids(), ITEMS.slice(0, 4).map(item => item.event_id));
    server.facts.items = [fresh, ...ITEMS];
    page.reads.length = 0;
    await page.act({tick: 15_000});
    assert.deepEqual(ids(), [fresh, ...ITEMS.slice(0, 3)].map(item => item.event_id));
    assert.equal(new Set(ids()).size, ids().length);
    const lists = page.reads.filter(route => route.startsWith('/inbox'));
    assert.ok(lists.indexOf('/inbox') < lists.indexOf(`/inbox?cursor=${ITEMS[0].event_id}`), lists.join(' '));
    assert.equal(page.focused(), `item:${ITEMS[2].event_id}`);
    await page.click('loadMore');
    assert.deepEqual(ids(), [fresh, ...ITEMS].map(item => item.event_id));
    assert.equal(page.control('loadMore'), null);
  });
});

test('a receipt reads each open page again in order, and a failed next page keeps the first page with its text', async () => {
  const server = paged(ITEMS);
  await list({...server.routes, [MARK]: RECORDED.markedRead}, async page => {
    await page.click('loadMore');
    page.reads.length = 0;
    await page.click('markRead', TASK.event_id);
    assert.deepEqual(page.reads.filter(route => route.startsWith('/inbox')), ['/inbox', `/inbox?cursor=${ITEMS[1].event_id}`]);
  });
  await list({...server.routes, [`/inbox?cursor=${ITEMS[1].event_id}`]: FAILED}, async page => {
    await page.click('loadMore');
    assert.equal(page.snapshot().items.length, 2);
    assert.equal(page.root.querySelector('[data-inbox-content]').querySelector('[data-inbox-state]').textContent, en('inbox.readFailed'));
  });
});

test('a withheld channel read shows its named text and no channel value', async () => {
  const withheld = {...copy(RECORDED.channelActive), content_state: 'withheld', data: {}};
  await list({'/notifications/channel': withheld}, page => {
    assert.ok(page.snapshot().text.includes(en('inbox.channel.withheld')));
    assert.equal(page.screen.state.channel, null);
  });
});

test('E152 the next channel revalidation shows a delivery that the runtime finished', () => list({'/notifications/channel': [RECORDED.channelActive,
  changed('channelActive', data => { data.counts.waiting = 0; data.attention_needed = []; })]}, async page => {
  assert.ok(page.control('reissue', UNCERTAIN.delivery_id));
  await page.act({tick: 15_000});
  assert.equal(page.control('reissue', UNCERTAIN.delivery_id), null);
  assert.ok(page.snapshot().text.includes(en('inbox.channel.noneNeeded')));
}));

test('E211 the panel shows the number of emails that are being sent, with its text', async () => {
  const sending = changed('channelActive', data => { Object.assign(data.counts, {unread: 0, waiting: 0, sending: 1, failed: 0, uncertain: 0}); });
  for (const [locale, labels] of [['en', ['Unread (registered events only)', 'Waiting to be sent', 'Email is being sent', 'Not sent', 'Result not known']],
    ['ko', ['읽지 않음(등록된 이벤트만)', '전송 대기', '이메일 전송 중', '보내지 못함', '결과를 알 수 없음']]]) {
    await list({'/notifications/channel': sending}, page => {
      const text = page.snapshot().text, start = text.indexOf(catalogs[locale]['inbox.channel.counts']) + 1;
      assert.ok(start > 0);
      assert.deepEqual(text.slice(start, start + 10), labels.flatMap((label, index) => [label, index === 2 ? '1' : '0']));
    }, {locale});
  }
});

test('E236 the rendered email part of an uncertain delivery names no failure for each reason', async () => {
  for (const reason of Object.keys(INBOX_MAPS.deliveryReason)) {
    const items = inbox(data => { data.items = [{...data.items[0], email: {...data.items[0].email, disposition: 'planned', state: 'uncertain', reason}}]; });
    for (const locale of ['en', 'ko']) {
      await list({'/inbox': items}, page => {
        const text = part(page, 'email');
        assert.ok(text.includes(catalogs[locale]['inbox.deliveryState.uncertain']) && text.length > 2, reason);
        for (const line of text) assert.doesNotMatch(line, /fail|error|실패|오류/i);
      }, {locale});
    }
  }
});

test('E217 an ID that is not a canonical UUID and an unknown view show not found and send no read', async () => {
  for (const [view, id] of [['event', 'not-a-uuid'], ['event', '%3Cscript%3E'], ['event', TASK.event_id.toUpperCase()], ['event', null], ['other', TASK.event_id]]) {
    await on({view, id, routes: {}}, page => {
      assert.ok(page.snapshot().text.includes(en('inbox.notFound')));
      assert.deepEqual([page.reads.length, page.keys.length], [0, 0]);
      assert.deepEqual(page.snapshot().links, [['/inbox', en('inbox.title')]]);
    });
  }
});

// Named texts and damaged values ----------------------------------------------------------------------------------------------

const unreadable = {state: 'unreadable', code: 'inbox_value_unreadable'};

test('the lost, truncated, unreadable and unavailable cases show their named texts', async () => {
  const cases = inbox(data => {
    const [task, alert] = data.items;
    const publication = task.availability.publications[0];
    data.items = [
      {...copy(task), event_id: '00000000-0000-4000-9000-000000000001', history: {...task.history, published_members: 0, failure: {phase: 'collection', code: 'a_future_code'}},
        availability: {...task.availability, unavailable_members: 2, publications: [{...publication, href: null}], publication_count: 40, publications_truncated: true},
        campaign: {...task.campaign, offer_open: false, reason: 'no_new_usable_evidence'}},
      {...copy(alert), event_id: '00000000-0000-4000-9000-000000000002', availability: {current_support: 'available', facts: unreadable}},
      {...copy(alert), event_id: '00000000-0000-4000-9000-000000000003', availability: {current_support: 'unavailable', facts: null}},
      {...copy(task), event_id: '00000000-0000-4000-9000-000000000004', history: unreadable, availability: unreadable, attention: unreadable, email: unreadable, campaign: unreadable, href: unreadable},
      {...copy(task), event_id: '00000000-0000-4000-9000-000000000005', outcome: 'a_future_outcome', history: {...task.history, failure: unreadable, published_members: null},
        campaign: {...task.campaign, campaign_id: unreadable}, availability: {...task.availability, unavailable_members: unreadable}}];
  });
  await list({'/inbox': cases}, page => {
    const text = page.snapshot().text, has = key => assert.ok(text.includes(key), key);
    [en('inbox.history.noPublication'), en('inbox.availability.lost', {count: 2}), en('inbox.publication.truncated', {shown: 1, count: 40}),
      en('inbox.publication.lost', {id: TASK.availability.publications[0].publication_id}), en('inbox.campaign.noOffer', {reason: en('inbox.campaignReason.no_new_usable_evidence')}),
      en('inbox.campaign.noEvidence'), en('inbox.availability.factsUnreadable'), en('inbox.support.unavailable'), en('inbox.value.unreadable'),
      en('inbox.code.unknown', {code: 'a_future_code'}), en('inbox.code.unknown', {code: 'a_future_outcome'})].forEach(has);
    assert.ok(!text.some(value => value.includes('[object') || value.includes('inbox_value_unreadable')));
  });
  const deliveries = changed('event_task_completion', data => {
    Object.assign(data, {deliveries_truncated: true, delivery_count: 30, deliveries: [{...data.deliveries[0], attempts_purged: true, attempts_truncated: true},
      {...data.deliveries[0], attempts: unreadable}, unreadable]});
    data.result_statement.population = unreadable;
  });
  await opened(TASK.event_id, {[`/inbox/${TASK.event_id}`]: deliveries}, page => {
    const text = page.snapshot().text;
    for (const value of [en('inbox.attempts.purged'), en('inbox.attempts.truncated'), en('inbox.deliveries.truncated', {shown: 3, count: 30}), en('inbox.value.unreadable')]) {
      assert.ok(text.includes(value), value);
    }
  });
  await opened(TASK.event_id, {[`/inbox/${TASK.event_id}`]: changed('event_task_completion', data => { Object.assign(data, {deliveries: [], result_statement: unreadable}); })}, page => {
    assert.ok(page.snapshot().text.includes(en('inbox.deliveries.none')));
  });
  await opened(TASK.event_id, {[`/inbox/${TASK.event_id}`]: changed('event_task_completion', data => { data.item = unreadable; data.deliveries = unreadable; })}, page => {
    assert.ok(page.snapshot().text.includes(en('inbox.value.unreadable')));
  });
  const channel = changed('channelActive', data => { data.attention_needed_truncated = true; data.attention_needed.push(unreadable); data.counts = unreadable; data.sender = unreadable; });
  await list({'/inbox': RECORDED.inboxEmpty, '/notifications/channel': channel}, page => {
    const text = page.snapshot().text;
    for (const value of [en('inbox.empty'), en('inbox.channel.needTruncated', {shown: 3}), en('inbox.value.unreadable')]) assert.ok(text.includes(value), value);
  });
  await list({'/notifications/channel': changed('channelActive', data => { data.attention_needed = unreadable; })}, page => {
    assert.ok(!page.snapshot().text.includes(en('inbox.channel.noneNeeded')));
  });
  await list({'/inbox': RECORDED.inboxOwnerUnavailable}, page => {
    const kind = Object.entries(RECORDED.inboxOwnerUnavailable.data.owners).find(([, value]) => value.state === 'unavailable')[0];
    const text = page.snapshot().text, named = en('inbox.ownerUnavailable', {kind: catalogs.en[`inbox.ownerKind.${kind}`]});
    assert.ok(text.indexOf(named) > 0 && text.indexOf(named) < text.indexOf(en('inbox.part.outcome')));
  });
});

test('every unreadable leaf of the recorded bodies renders without an error', async () => {
  const paths = [];
  const walk = (value, path) => { if (path.length) paths.push(path); if (value !== null && typeof value === 'object') for (const key of Object.keys(value)) walk(value[key], [...path, key]); };
  const replaced = (name, path) => changed(name, data => { path.slice(0, -1).reduce((node, key) => node[key], data)[path.at(-1)] = unreadable; });
  for (const [name, address, options] of [['event_task_completion', `/inbox/${TASK.event_id}`, {view: 'event', id: TASK.event_id}],
    ['event_semantic_shift', `/inbox/${TASK.event_id}`, {view: 'event', id: TASK.event_id}], ['channelActive', '/notifications/channel', {}]]) {
    paths.length = 0;
    walk(RECORDED[name].data, []);
    assert.ok(paths.length > 20);
    for (const path of paths) {
      await on({...options, routes: {'/inbox': RECORDED.inboxEmpty, [address]: replaced(name, path)}}, page => {
        const text = page.snapshot().text;
        assert.ok(!text.some(value => /\[object|undefined|NaN/.test(value)), `${name} ${path.join('.')}`);
        assert.equal(page.root.querySelector(`[data-inbox-state="failed"]`), null);
      });
    }
  }
});

test('E217 the entry gives the workspace of the inbox page an address with no query', () => {
  const entry = readFileSync(new URL('../../src/smi_review/static/client/entry.mjs', import.meta.url), 'utf8');
  assert.ok(entry.includes("if (mountScreen === mountInbox) options.location = {href: globalThis.location.origin + globalThis.location.pathname, search: ''};"));
  assert.ok(entry.indexOf('options.location =') < entry.indexOf('mountWorkspace({'));
});

test('the screen has no storage, no markup sink and no regenerate control', () => {
  const source = readFileSync(new URL('../../src/smi_review/static/client/inbox.mjs', import.meta.url), 'utf8');
  for (const word of ['localStorage', 'sessionStorage', 'innerHTML', 'JSON.stringify(item', 'setTimeout', 'setInterval', '/regenerate']) assert.ok(!source.includes(word), word);
});

test('the tests of this file render each named text of the screen module', () => {
  const source = readFileSync(new URL('../../src/smi_review/static/client/inbox.mjs', import.meta.url), 'utf8');
  const named = [...source.matchAll(/tr\.t\('(inbox\.[^']+)'/g)].map(match => match[1]);
  assert.ok(named.length > 60);
  assert.deepEqual([...new Set(named)].filter(key => !askedKeys.has(key)), []);
});
