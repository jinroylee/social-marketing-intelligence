/** The inbox screen N1 (S29 AC16, AC17, AC19): the events of the five owners, their read state, their email state and the email channel.
 * DOM, events and effects only.
 *
 * `entry.mjs` mounts it on `[data-inbox]`. The mount names the view in `data-inbox-view` (`list`, `event`) and, for `event`, the ID in
 * `data-event-id`. An ID that is not a canonical lowercase UUID, or an unknown view, shows `inbox.notFound` and sends no read.
 *
 * Reads go through freshness with one key for each open read (AC19): `inbox:` + the JSON text of the cursor (one NR1 page; the cursor of
 * the first page is null), `inbox-item:<event_id>` (NR2 of the page `/inbox/{id}` or of the inspector) and `inbox-channel` (NR3). The
 * R5 read effects of the reducer are the only reads outside a key: the screen reads each open page in order, gives the answer to the
 * reducer with the number of the effect and shortens the lease of the view. A view that holds no lease starts its own read again in
 * place of it. When a page gives another `next_cursor`, the later pages close and open again in order, up to the count of pages that
 * were open. When a page is withheld, the later pages close with it.
 *
 * The governed values are in the reducer state (F1, F2) and in the inspector entry only, and only while a lease holds. The list, the
 * page `/inbox/{id}` and the inspector kind `outcome_link` share `itemParts` and `eventNodes`; the inspector shows a link to the page
 * in place of the control "Send again".
 *
 * Every value shows through `inboxDisplay` as a text node; a code stays only in `data-value`. A control shows only when `offers` gives
 * it. The two headings and the status line are static elements, so the focus can stay on them. Each other element is built again, and
 * the focus goes to the first place of `focusPlaces` that is on the screen.
 */
import {isUnreadable} from './catalogs.mjs';
import {UNAVAILABLE} from './freshness.mjs';
import {ERROR} from './registry.mjs';
import {COUNT_NAMES, INBOX_DISPLAY, INBOX_FIELDS, INBOX_MAPS, inboxDisplay} from './inbox-display.mjs';
import {GAPS, focusPlaces, inboxEvent, initialInbox, offered, offers, reduceInbox} from './inbox-form.mjs';
import {registerInspectorKind} from './workspace.mjs';

export const VIEWS = Object.freeze(['list', 'event']);
export const OUTCOME_LINK = 'outcome_link';
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const TASK = 'task_completion';
const D = INBOX_DISPLAY, ITEM = D.item.fields, DELIVERY = D.event.fields.deliveries.item.fields, ATTEMPT = DELIVERY.attempts.item.fields;
const CHANNEL = D.channel.fields, NEED = CHANNEL.attention_needed.item.fields, STATEMENT = D.event.fields.result_statement.fields;
const PUBLICATION = ITEM.availability.fields.publications.item.fields;
const PATHS = Object.freeze({channel: '/notifications/channel', page: cursor => (cursor === null ? '/inbox' : `/inbox?cursor=${encodeURIComponent(cursor)}`),
  event: id => `/inbox/${id}`});
const COMMAND_PATH = Object.freeze({markRead: id => `/inbox/${id}/attention`, markUnread: id => `/inbox/${id}/attention`,
  activate: () => PATHS.channel, disable: () => PATHS.channel, reissue: id => `/notifications/deliveries/${id}/reissue`});
const CONTROL_TEXT = Object.freeze({markRead: tr => tr.t('inbox.control.markRead'), markUnread: tr => tr.t('inbox.control.markUnread'),
  activate: tr => tr.t('inbox.control.activate'), disable: tr => tr.t('inbox.control.disable'), reissue: tr => tr.t('inbox.control.reissue'),
  resend: tr => tr.t('inbox.control.resend'), discardUncertain: tr => tr.t('inbox.control.discardUncertain'),
  dismissNotice: tr => tr.t('inbox.control.dismissNotice')});
const LIST_GAP = Object.freeze({[GAPS.LOADING]: tr => tr.t('inbox.loading'), [GAPS.FAILED]: tr => tr.t('inbox.readFailed'),
  [GAPS.WITHHELD]: tr => tr.t('inbox.withheld'), [GAPS.MISSING]: tr => tr.t('inbox.notFound')});
const CHANNEL_GAP = Object.freeze({[GAPS.LOADING]: tr => tr.t('inbox.channel.loading'), [GAPS.FAILED]: tr => tr.t('inbox.channel.readFailed'),
  [GAPS.WITHHELD]: tr => tr.t('inbox.channel.withheld'), [GAPS.MISSING]: tr => tr.t('inbox.channel.readFailed')});
const PART_TEXT = Object.freeze({outcome: tr => tr.t('inbox.part.outcome'), history: tr => tr.t('inbox.part.history'),
  availability: tr => tr.t('inbox.part.availability'), attention: tr => tr.t('inbox.part.attention'), email: tr => tr.t('inbox.part.email')});
/** The fixed sentences under the facts of the two methods with provisional output. */
const FACT_NOTE = Object.freeze({controversy: tr => tr.t('inbox.note.controversy'), semantic_shift: tr => tr.t('inbox.note.semantic_shift')});
const TASK_COUNTS = Object.freeze(['requested_inputs', 'collected_observations', 'ingested_observations', 'quarantined_observations']);

const readable = value => value !== null && typeof value === 'object' && !Array.isArray(value) && !isUnreadable(value);
const rows = value => (Array.isArray(value) ? value : []);
/** An address of this application from a reply; another value gives null and shows no link. */
const local = href => (typeof href === 'string' && /^\/(?!\/)/.test(href) ? href : null);
const isId = value => typeof value === 'string' && UUID.test(value);

/** The view and the ID of the mount, or `{view: null}` when the screen must show `inbox.notFound` without a read. */
export function readMount(mount) {
  const view = mount.getAttribute('data-inbox-view');
  if (view === 'list') return {view, id: null};
  const id = mount.getAttribute('data-event-id');
  return VIEWS.includes(view) && isId(id) ? {view, id} : {view: null, id: null};
}

/** The freshness key of one NR1 page; `cursor` is null for the first page. */
export const pageKey = cursor => 'inbox:' + JSON.stringify(cursor);
export const itemKey = id => `inbox-item:${id}`;

// Shared nodes ------------------------------------------------------------------------------------------------------------
// `part` has `make(tag, attributes)` and `text(tag, fn, attributes)`: the kit of this screen or the part of the shared inspector.
// `controls` has `attention(item)` and `reissue(delivery, item)`; each gives the nodes for its place.

const valueNode = (part, kind, value, tag = 'span', attributes = {}) => {
  const shown = inboxDisplay(kind, value);
  return part.text(tag, shown.text, {...attributes, 'data-value': shown.codes.join(' ')});
};
/** One row "label: value" for each key of a record that the reply holds. */
function facts(part, kinds, record, keys, {skipNull = []} = {}) {
  const list = part.make('dl', {'data-inbox-facts': ''});
  for (const key of keys) {
    if (!Object.hasOwn(record, key) || (record[key] === null && skipNull.includes(key))) continue;
    list.append(part.text('dt', INBOX_FIELDS[key]), valueNode(part, kinds[key], record[key], 'dd', {'data-inbox-field': key}));
  }
  return list;
}
const link = (part, href, text, attributes = {}) => part.text('a', text, {href, 'data-inbox-control': 'link', 'data-inbox-target': href, ...attributes});
const note = (part, name, text) => part.text('p', text, {'data-inbox-note': name});
const unreadableNode = part => part.text('p', tr => tr.t('inbox.value.unreadable'), {'data-inbox-note': 'unreadable'});

function historyNodes(part, item) {
  if (item.history === null) return [part.text('p', tr => tr.t('inbox.history.none'), {'data-inbox-note': 'noHistory'})];
  if (!readable(item.history)) return [unreadableNode(part)];
  const history = item.history, kinds = ITEM.history.fields;
  const published = history.published_members === null || history.published_members === 0;
  const nodes = [facts(part, kinds, history, [...TASK_COUNTS, ...(published ? [] : ['published_members']), 'remaining_inputs'])];
  if (published) nodes.push(note(part, 'noPublication', tr => tr.t('inbox.history.noPublication')));
  if (readable(history.failure)) nodes.push(facts(part, kinds.failure.fields, history.failure, ['phase', 'code']));
  else if (history.failure !== null && history.failure !== undefined) nodes.push(unreadableNode(part));
  nodes.push(note(part, 'requestedCoverage', tr => tr.t('inbox.note.requestedCoverage')));
  return nodes;
}

function publicationNodes(part, availability) {
  const list = part.make('ul', {'data-inbox-publications': ''});
  for (const publication of rows(availability.publications)) {
    const node = part.make('li'), href = local(publication?.href), id = inboxDisplay(PUBLICATION.publication_id, publication?.publication_id).text;
    node.append(href === null ? part.text('span', tr => tr.t('inbox.publication.lost', {id: id(tr)}), {'data-inbox-publication': 'lost'})
      : link(part, href, tr => tr.t('inbox.publication.link', {id: id(tr)}), {'data-inbox-publication': 'available'}));
    list.append(node);
  }
  const nodes = [list];
  if (availability.publications_truncated === true) {
    const count = inboxDisplay(ITEM.availability.fields.publication_count, availability.publication_count).text;
    nodes.push(note(part, 'publicationsTruncated', tr => tr.t('inbox.publication.truncated', {shown: rows(availability.publications).length, count: count(tr)})));
  }
  return nodes;
}

function campaignNodes(part, item) {
  const campaign = item.campaign, kinds = ITEM.campaign.fields;
  if (campaign === null || campaign === undefined) return [];
  if (!readable(campaign)) return [unreadableNode(part)];
  const nodes = [];
  if (isId(campaign.campaign_id)) nodes.push(link(part, `/?campaign=${campaign.campaign_id}`, tr => tr.t('inbox.campaign.link')));
  if (isId(campaign.campaign_id) && isId(campaign.shortlist_id)) {
    nodes.push(link(part, `/?view=shortlist&campaign=${campaign.campaign_id}&shortlist=${campaign.shortlist_id}`, tr => tr.t('inbox.campaign.shortlist')));
  } else nodes.push(facts(part, kinds, campaign, ['campaign_id', 'shortlist_id']));
  if (campaign.offer_open === true && isId(item.event_id)) {
    nodes.push(note(part, 'offer', tr => tr.t('inbox.campaign.offer')),
      link(part, `/?view=offer&offer=${item.event_id}`, tr => tr.t('inbox.campaign.offerLink'), {'data-inbox-offer': ''}));
  } else {
    const reason = inboxDisplay(kinds.reason, campaign.reason);
    nodes.push(part.text('p', tr => tr.t('inbox.campaign.noOffer', {reason: reason.text(tr)}), {'data-inbox-note': 'noOffer', 'data-value': reason.codes.join(' ')}),
      note(part, 'noEvidence', tr => tr.t('inbox.campaign.noEvidence')));
  }
  return nodes;
}

function availabilityNodes(part, item) {
  const availability = item.availability, kinds = ITEM.availability.fields;
  if (!readable(availability)) return [unreadableNode(part), ...campaignNodes(part, item)];
  if (Object.hasOwn(availability, 'publications')) {
    const lost = availability.unavailable_members;
    const nodes = [facts(part, kinds, availability, ['available_members'])];
    if (lost !== 0) {
      const count = inboxDisplay(kinds.unavailable_members, lost).text;
      nodes.push(note(part, 'supportLost', tr => tr.t('inbox.availability.lost', {count: count(tr)})));
    }
    return [...nodes, ...publicationNodes(part, availability), ...campaignNodes(part, item)];
  }
  const nodes = [valueNode(part, kinds.current_support, availability.current_support, 'p', {'data-inbox-field': 'current_support'})];
  if (readable(availability.facts)) {
    nodes.push(facts(part, kinds.facts.fields, availability.facts, Object.keys(kinds.facts.fields)));
    if (Object.hasOwn(FACT_NOTE, item.owner_kind)) nodes.push(note(part, item.owner_kind, FACT_NOTE[item.owner_kind]));
  } else if (availability.current_support !== UNAVAILABLE) nodes.push(note(part, 'factsUnreadable', tr => tr.t('inbox.availability.factsUnreadable')));
  return nodes;
}

/** The two sentences about an accepted delivery: it is not received, and a simulated one was not sent. */
function acceptedNotes(part, {state, simulated}) {
  if (state !== 'accepted') return [];
  return [note(part, 'acceptedNotReceived', tr => tr.t('inbox.note.acceptedNotReceived')),
    ...(simulated === true ? [note(part, 'simulated', tr => tr.t('inbox.note.simulated'))] : [])];
}

function emailNodes(part, email) {
  if (!readable(email)) return [unreadableNode(part)];
  const kinds = ITEM.email.fields;
  if (email.state === null || email.state === undefined) return [valueNode(part, kinds.disposition, email.disposition, 'p', {'data-inbox-field': 'disposition'})];
  const nodes = [valueNode(part, kinds.state, email.state, 'p', {'data-inbox-field': 'state'})];
  if (email.reason !== null) nodes.push(valueNode(part, kinds.reason, email.reason, 'p', {'data-inbox-field': 'reason'}));
  nodes.push(facts(part, kinds, email, ['attempt_count', 'next_attempt_at', 'finished_at'], {skipNull: ['next_attempt_at', 'finished_at']}));
  return [...nodes, ...acceptedNotes(part, email)];
}

/** The five parts of one item, each with its own label (AC16). */
export function itemParts(part, item, controls) {
  const attention = readable(item.attention) ? item.attention : null;
  const content = {
    outcome: [valueNode(part, ITEM.outcome, item.outcome, 'p', {'data-inbox-field': 'outcome'}), facts(part, ITEM, item, ['created_at'])],
    history: historyNodes(part, item),
    availability: availabilityNodes(part, item),
    attention: attention === null ? [unreadableNode(part)] : [valueNode(part, ITEM.attention.fields.state, attention.state, 'p', {'data-inbox-field': 'attention'}),
      facts(part, ITEM.attention.fields, attention, ['changed_at'], {skipNull: ['changed_at']}), ...controls.attention(item)],
    email: emailNodes(part, item.email),
  };
  const nodes = Object.entries(content).map(([name, children]) => {
    const section = part.make('section', {'data-inbox-part': name});
    section.append(part.text('h4', PART_TEXT[name]), ...children);
    return section;
  });
  return [...nodes, note(part, 'marketCoverage', tr => tr.t('inbox.note.marketCoverage'))];
}

/** The link of an item to its task or its alert. */
function subjectLink(part, item) {
  const href = local(item.href), id = inboxDisplay(ITEM.subject_id, item.subject_id).text;
  if (href === null) return [unreadableNode(part)];
  return [link(part, href, item.owner_kind === TASK ? tr => tr.t('inbox.item.task', {id: id(tr)}) : tr => tr.t('inbox.item.alertLink'), {'data-inbox-subject': ''})];
}

function deliveryNode(part, delivery, item, controls) {
  const node = part.make('li', {'data-inbox-delivery': isId(delivery?.delivery_id) ? delivery.delivery_id : ''});
  if (!readable(delivery)) { node.append(unreadableNode(part)); return node; }
  node.append(valueNode(part, DELIVERY.state, delivery.state, 'p', {'data-inbox-field': 'state'}),
    facts(part, DELIVERY, delivery, ['kind', 'number', 'reason', 'attempt_count', 'next_attempt_at', 'created_at', 'finished_at', 'message_id', 'template_version',
      'preference_version', 'requested_by'], {skipNull: ['reason', 'next_attempt_at', 'finished_at', 'requested_by']}),
    ...acceptedNotes(part, {state: delivery.state, simulated: rows(delivery.attempts).at(-1)?.simulated}));
  if (delivery.attempts_purged === true) node.append(note(part, 'attemptsPurged', tr => tr.t('inbox.attempts.purged')));
  if (isUnreadable(delivery.attempts)) node.append(unreadableNode(part));
  if (rows(delivery.attempts).length) {
    const list = part.make('ol', {'data-inbox-attempts': ''});
    for (const attempt of delivery.attempts) {
      const entry = part.make('li');
      entry.append(readable(attempt) ? facts(part, ATTEMPT, attempt, Object.keys(ATTEMPT), {skipNull: ['code', 'reply_code', 'simulated', 'dispatched_at', 'finished_at']})
        : unreadableNode(part));
      list.append(entry);
    }
    node.append(part.text('h5', tr => tr.t('inbox.attempts.heading')), list);
  }
  if (delivery.attempts_truncated === true) node.append(note(part, 'attemptsTruncated', tr => tr.t('inbox.attempts.truncated')));
  node.append(...controls.reissue(delivery, item));
  return node;
}

function statementNodes(part, statement) {
  const section = part.make('section', {'data-inbox-statement': ''});
  section.append(part.text('h3', tr => tr.t('inbox.statement.heading')));
  if (!readable(statement)) { section.append(unreadableNode(part)); return section; }
  const groups = Object.entries(STATEMENT).filter(([, kind]) => kind.kind === 'record');
  section.append(facts(part, STATEMENT, statement, Object.keys(STATEMENT).filter(key => STATEMENT[key].kind !== 'record')));
  for (const [key, kind] of groups) {
    const group = part.make('section', {'data-inbox-field': key});
    group.append(part.text('h4', INBOX_FIELDS[key]), readable(statement[key]) ? facts(part, kind.fields, statement[key], Object.keys(kind.fields)) : unreadableNode(part));
    section.append(group);
  }
  return section;
}

/** The content of one NR2 body: the item, its deliveries, its result statement and its links. */
export function eventNodes(part, data, controls) {
  const item = data?.item;
  if (!readable(item)) return [unreadableNode(part)];
  const deliveries = part.make('section', {'data-inbox-deliveries': ''});
  deliveries.append(part.text('h3', tr => tr.t('inbox.deliveries.heading')));
  if (isUnreadable(data.deliveries)) deliveries.append(unreadableNode(part));
  else if (!rows(data.deliveries).length) deliveries.append(note(part, 'noDelivery', tr => tr.t('inbox.deliveries.none')));
  const list = part.make('ul');
  list.append(...rows(data.deliveries).map(delivery => deliveryNode(part, delivery, item, controls)));
  deliveries.append(list);
  if (data.deliveries_truncated === true) {
    const count = inboxDisplay(D.event.fields.delivery_count, data.delivery_count).text;
    deliveries.append(note(part, 'deliveriesTruncated', tr => tr.t('inbox.deliveries.truncated', {shown: rows(data.deliveries).length, count: count(tr)})));
  }
  return [...subjectLink(part, item), ...itemParts(part, item, controls), deliveries, statementNodes(part, data.result_statement)];
}

/** The renderer of the inspector kind `outcome_link`. The payload is `{state, data, controls, close}`; `data` is there only for `shown`. */
function renderOutcomeLink(payload, part) {
  const kind = readable(payload.data?.item) ? inboxDisplay(ITEM.owner_kind, payload.data.item.owner_kind).text : tr => tr.t('inbox.title');
  const close = part.text('button', CONTROL_TEXT.dismissNotice, {type: 'button', 'data-inbox-control': 'closeInspector'});
  close.addEventListener('click', payload.close);
  part.add(part.text('h3', kind), close);
  if (payload.state === 'shown') part.add(...eventNodes(part, payload.data, payload.controls));
  else part.add(part.text('p', LIST_GAP[payload.state], {'data-inbox-state': payload.state}));
}
registerInspectorKind(OUTCOME_LINK, renderOutcomeLink);

// The screen --------------------------------------------------------------------------------------------------------------

/** The gap that a freshness withhold means, or null for a view that closes. */
function gapOf({reason, error}) {
  if (reason !== UNAVAILABLE) return GAPS.WITHHELD;
  return error === undefined ? GAPS.LOADING : error === ERROR.NOT_FOUND ? GAPS.MISSING : GAPS.FAILED;
}

/** Mount the screen. `inspector` is the mounted workspace (`inspect(kind, payload)`). */
export function mountInbox({document, api, translator, freshness, inspector = null, newId = () => globalThis.crypto.randomUUID()}) {
  const mount = document.querySelector('[data-inbox]');
  if (!mount) return {close() {}};
  const {view, id} = readMount(mount);
  const make = (tag, attributes = {}) => {
    const node = document.createElement(tag);
    for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
    return node;
  };
  const kit = Object.freeze({make, text(tag, fn, attributes) { const node = make(tag, attributes); node.textContent = fn(translator); return node; }});
  const title = make('h1', {'data-inbox-title': '', tabindex: '-1'});
  const status = make('p', {'data-inbox-status': '', tabindex: '-1', role: 'status', 'aria-live': 'polite'});
  const actions = make('div', {'data-inbox-actions': ''});
  const channelRegion = make('section', {'data-inbox-channel': ''});
  const channelTitle = make('h2', {'data-inbox-channel-title': '', tabindex: '-1'});
  const channelBody = make('div');
  const content = make('div', {'data-inbox-content': ''});
  channelRegion.append(channelTitle, channelBody);
  mount.replaceChildren(title, status, actions, ...(view === null ? [] : [channelRegion]), content);
  const inspectorMount = document.querySelector('[data-evidence-inspector]');

  let closed = false, state = initialInbox();
  /** The open views by freshness key: `{handle, entry}`. An entry is `{path, state, seq}` of the newest read of its key; that of the
   * inspector also has `applied`, the number of its newest applied read, and `floor`, the lowest number that can hold the result of the last receipt. */
  const views = new Map(), handles = new Map();
  /** The entries of the open NR1 pages in order, or of the one NR2 page, and the count of pages that the user opened. */
  let pages = [], wanted = 1;
  /** The item that the inspector shows: `{id, entry, data}`. Its read numbers are its own, because the reducer holds no inspector fact. */
  let inspected = null, inspectorReads = 0;
  /** The place that holds the focus: a control `{control, target}` or `{place}`, and whether its command has a receipt. */
  let anchor = null, sent = false, focusPage = null;
  /** The node that holds the focus for `anchor` while a page that can hold its place loads again, else null. */
  let standIn = null;

  // Controls -------------------------------------------------------------------------------------------------------------
  function button(name, target, action, text = CONTROL_TEXT[name]) {
    const node = kit.text('button', text, {type: 'button', 'data-inbox-control': name, 'data-inbox-target': target ?? ''});
    node.addEventListener('click', () => { node.focus?.(); sent = false; action(); });  // some browsers do not focus a clicked button
    return node;
  }
  const commandButton = (name, target) => (offered(state, name, target)
    ? [button(name, target, () => dispatch({type: 'submit', command: name, target, requestId: newId()}))] : []);
  const attentionControl = item => commandButton(item.attention?.state === 'read' ? 'markUnread' : 'markRead', item.event_id);
  const pageControls = {attention: attentionControl, reissue: delivery => (delivery.can_reissue === true ? commandButton('reissue', delivery.delivery_id) : [])};
  const eventAddress = item => (isId(item?.event_id) ? PATHS.event(item.event_id) : null);
  const inspectorControls = {attention: attentionControl, reissue: (delivery, item) => (delivery.can_reissue === true && eventAddress(item) !== null
    ? [link(kit, eventAddress(item), tr => tr.t('inbox.deliveries.sendAgainLink'), {'data-inbox-send-again': ''})] : [])};

  // Rendering ------------------------------------------------------------------------------------------------------------
  function statusText() {
    const command = name => CONTROL_TEXT[name](translator), tr = translator;
    if (state.in_flight !== null) return tr.t('inbox.status.inFlight', {command: command(state.in_flight.command)});
    if (state.uncertain !== null) return tr.t('inbox.status.uncertain', {command: command(state.uncertain.command)});
    if (state.notice !== null) {
      const {reason, code} = state.notice;
      const text = reason !== null ? inboxDisplay(D.error.fields.reason, reason).text(tr)
        : code === ERROR.CSRF_REQUIRED ? tr.t('inbox.status.reload') : tr.t('inbox.status.refused');
      return tr.t('inbox.status.notice', {command: command(state.notice.command), reason: text});
    }
    if (state.receipt === null) return '';
    return tr.t('inbox.status.receipt', {command: command(state.receipt.command), status: inboxDisplay(D.receipt.fields.status, state.receipt.status).text(tr)});
  }
  function renderChannel() {
    channelTitle.textContent = translator.t('inbox.channel.heading');
    const data = state.channel;
    if (data === null) { channelBody.replaceChildren(kit.text('p', CHANNEL_GAP[state.channel_gap], {'data-inbox-state': state.channel_gap})); return; }
    const nodes = [valueNode(kit, CHANNEL.state, data.state, 'p', {'data-inbox-field': 'state'})];
    if (data.reason !== null) nodes.push(valueNode(kit, CHANNEL.reason, data.reason, 'p', {'data-inbox-field': 'reason'}));
    if (data.notification_operator !== true) nodes.push(note(kit, 'operatorRequired', tr => tr.t('inbox.channel.operatorRequired')));
    if (data.state === 'not_configured') nodes.push(note(kit, 'configurationRequired', tr => tr.t('inbox.channel.configurationRequired')));
    nodes.push(facts(kit, CHANNEL, data, ['mode', 'sender', 'recipient', 'language', 'frontier_at', 'version', 'recorded_by', 'recorded_at']));
    if (data.mode === 'simulated') nodes.push(note(kit, 'simulatedMode', tr => tr.t('inbox.note.simulatedMode')));
    nodes.push(data.sender_configured === true ? note(kit, 'senderConfigured', tr => tr.t('inbox.channel.senderConfigured'))
      : note(kit, 'senderMissing', tr => tr.t('inbox.channel.senderMissing')));
    nodes.push(...commandButton('activate', null), ...commandButton('disable', null));
    nodes.push(kit.text('h3', tr => tr.t('inbox.channel.counts')),
      readable(data.counts) ? facts(kit, CHANNEL.counts.fields, data.counts, COUNT_NAMES) : unreadableNode(kit));
    nodes.push(kit.text('h3', tr => tr.t('inbox.channel.attentionNeeded')));
    const needed = kit.make('ul', {'data-inbox-needed': ''});
    for (const row of rows(data.attention_needed)) {
      const entry = kit.make('li', {'data-inbox-delivery': isId(row?.delivery_id) ? row.delivery_id : ''});
      if (!readable(row)) entry.append(unreadableNode(kit));
      else {
        entry.append(facts(kit, NEED, row, ['state', 'reason', 'finished_at']), ...pageControls.reissue(row));
        if (eventAddress(row) !== null) entry.append(link(kit, eventAddress(row), tr => tr.t('inbox.item.open')));
      }
      needed.append(entry);
    }
    if (isUnreadable(data.attention_needed)) nodes.push(unreadableNode(kit));
    else nodes.push(rows(data.attention_needed).length ? needed : note(kit, 'noneNeeded', tr => tr.t('inbox.channel.noneNeeded')));
    if (data.attention_needed_truncated === true) {
      nodes.push(note(kit, 'needTruncated', tr => tr.t('inbox.channel.needTruncated', {shown: rows(data.attention_needed).length})));
    }
    channelBody.replaceChildren(...nodes);
  }
  function itemNode(item) {
    const node = kit.make('li', {'data-inbox-item': isId(item?.event_id) ? item.event_id : '', tabindex: '-1'});
    if (!readable(item)) { node.append(unreadableNode(kit)); return node; }
    const time = inboxDisplay(ITEM.created_at, item.created_at).text, kind = inboxDisplay(ITEM.owner_kind, item.owner_kind).text;
    const task = item.owner_kind === TASK, href = task ? eventAddress(item) : local(item.href);
    const label = task ? tr => tr.t('inbox.item.completion', {time: time(tr)}) : tr => tr.t('inbox.item.alert', {kind: kind(tr), time: time(tr)});
    const heading = kit.make('h3', {'data-inbox-kind': typeof item.owner_kind === 'string' ? item.owner_kind : ''});
    heading.append(href === null ? kit.text('span', label) : link(kit, href, label));
    node.append(heading);
    if (task) node.append(...subjectLink(kit, item));
    else if (eventAddress(item) !== null) node.append(link(kit, eventAddress(item), tr => tr.t('inbox.item.open')));
    if (isId(item.event_id) && inspector !== null) node.append(button('showBeside', item.event_id, () => openInspector(item.event_id), tr => tr.t('inbox.item.inspect')));
    node.append(...itemParts(kit, item, pageControls));
    return node;
  }
  function renderList() {
    const nodes = [note(kit, 'availability', tr => tr.t('inbox.note.availability'))], shown = state.items?.pages ?? [];
    for (const [kind, text] of Object.entries(INBOX_MAPS.ownerKind)) {
      if (shown.some(data => data.owners?.[kind]?.state === UNAVAILABLE)) {
        nodes.push(kit.text('p', tr => tr.t('inbox.ownerUnavailable', {kind: text(tr)}), {'data-inbox-owner-unavailable': kind}));
      }
    }
    const list = kit.make('ul', {'data-inbox-list': ''});
    for (const [index, data] of shown.entries()) {
      for (const item of rows(data.items)) { const node = itemNode(item); node.setAttribute('data-inbox-page', String(index)); list.append(node); }
    }
    nodes.push(list);
    const gap = pages.length > shown.length ? pages[shown.length].state : null;
    if (shown.length === 0) nodes.push(kit.text('p', LIST_GAP[state.items_gap ?? GAPS.LOADING], {'data-inbox-state': state.items_gap ?? GAPS.LOADING}));
    else if (gap !== null && gap !== 'shown') nodes.push(kit.text('p', LIST_GAP[gap], {'data-inbox-state': gap, tabindex: '-1'}));
    else if (offers(state).loadMore) nodes.push(button('loadMore', null, () => { wanted = pages.length + 1; focusPage = pages.length; syncPages(pages.length - 1); render(); }, tr => tr.t('inbox.more')));
    else if (!shown.some(data => rows(data.items).length)) nodes.push(note(kit, 'empty', tr => tr.t('inbox.empty')));
    content.replaceChildren(...nodes);
  }
  function renderEvent() {
    const nodes = [link(kit, '/inbox', tr => tr.t('inbox.title'), {'data-inbox-back': ''})], data = state.items?.pages[0];
    if (view === null) nodes.push(kit.text('p', LIST_GAP[GAPS.MISSING], {'data-inbox-state': GAPS.MISSING}));
    else if (data === undefined) nodes.push(kit.text('p', LIST_GAP[state.items_gap], {'data-inbox-state': state.items_gap}));
    else nodes.push(...eventNodes(kit, data, pageControls));
    content.replaceChildren(...nodes);
  }
  function renderActions() {
    const on = offers(state);
    actions.replaceChildren(...['resend', 'discardUncertain', 'dismissNotice'].filter(name => on[name])
      .map(name => button(name, null, () => dispatch({type: name}))));
  }
  function renderInspector() {
    if (inspected === null) return;
    inspector.inspect(OUTCOME_LINK, {state: inspected.entry.state, data: inspected.data, close: closeInspector, controls: inspectorControls});
  }
  const inside = (root, node) => { for (let at = node; at; at = at.parentNode) if (at === root) return true; return false; };
  const placeOf = node => (node === title ? 'screenHeading' : node === channelTitle ? 'channelHeading' : node === status ? 'notice' : null);
  /** Learn the place that has the focus. The status line can hold it for a control that is not on the screen now. */
  function noteFocus() {
    const active = document.activeElement, control = active?.getAttribute?.('data-inbox-control');
    if (standIn !== null && active === standIn) return;
    // The region is a part of the place: the channel panel and the list can both have a control for one event or delivery.
    const root = active ? [inspectorMount, channelRegion, content, actions, mount].find(region => region !== null && inside(region, active)) : undefined;
    if (root === undefined) {
      anchor = null;
      if (active !== null && active !== document.body) focusPage = null;  // the user went to another part of the page
      return;
    }
    if (typeof control === 'string') {
      const target = active.getAttribute('data-inbox-target') || null;
      if (anchor === null || anchor.control !== control || anchor.target !== target) sent = false;
      anchor = {control, target, root};
    } else if (active.hasAttribute?.('data-inbox-item')) anchor = {item: active.getAttribute('data-inbox-item'), root};
    else if (placeOf(active) !== 'notice' || anchor === null) anchor = placeOf(active) === null ? null : {place: placeOf(active), root};
  }
  function findPlace(place) {
    if (place.item !== undefined) return [...content.querySelectorAll('[data-inbox-item]')].find(node => node.getAttribute('data-inbox-item') === place.item) ?? null;
    if (place.place === 'notice') return status.textContent === '' ? null : status;
    if (place.place === 'channelHeading') return view === null ? null : channelTitle;
    if (place.place === 'screenHeading') return title;
    const match = root => [...root.querySelectorAll(`[data-inbox-control="${place.control}"]`)].find(node => (node.getAttribute('data-inbox-target') || null) === place.target);
    return match(anchor.root) ?? match(mount) ?? null;
  }
  function restoreFocus() {
    if (focusPage !== null && (anchor === null || anchor.control === 'loadMore')) {
      // "Load more": the first new item, and the state text of the page until it loads.
      const first = content.querySelector(`[data-inbox-page="${focusPage}"]`) ?? content.querySelector('[data-inbox-state]');
      if (state.items === null || state.items.pages.length > focusPage) focusPage = null;
      if (first) { first.focus?.(); return; }
    } else focusPage = null;
    standIn = null;
    if (anchor === null) return;
    const places = anchor.item !== undefined ? [anchor, {place: 'screenHeading'}]
      : anchor.place !== undefined ? [anchor, {place: 'channelHeading'}, {place: 'screenHeading'}] : focusPlaces(anchor, {sent});
    for (const [index, place] of places.entries()) {
      const node = findPlace(place);
      if (!node) continue;
      if (index > 0 && pages.some(entry => entry.state === GAPS.LOADING)) standIn = node;
      if (document.activeElement !== node) node.focus?.();
      return;
    }
  }
  function render() {
    if (closed) return;
    noteFocus();
    const item = view === 'event' ? state.items?.pages[0]?.item : undefined;
    title.textContent = readable(item) ? inboxDisplay(ITEM.owner_kind, item.owner_kind).text(translator) : translator.t('inbox.title');
    const line = statusText();
    if (status.textContent !== line) status.textContent = line;  // the live region speaks a new text only
    renderActions();
    if (view !== null) renderChannel();
    if (view === 'list') renderList(); else renderEvent();
    renderInspector();
    restoreFocus();
  }

  // The reducer and its effects ------------------------------------------------------------------------------------------
  function apply(event) {
    const step = reduceInbox(state, event);
    state = step.state;
    for (const effect of step.effects) EFFECTS[effect.kind](effect);
    return step;
  }
  function dispatch(event) { apply(event); render(); }
  const EFFECTS = {
    command({command, target, requestId, body}) {
      if (!handles.has(requestId)) handles.set(requestId, api.command(COMMAND_PATH[command](target), {requestId, payload: body.payload}));
      api.request(handles.get(requestId)).then(response => {
        if (closed) return;
        const event = {...inboxEvent(response), requestId};
        if (event.type !== 'uncertain') handles.delete(requestId);
        const {effects} = apply(event);
        if (state.receipt !== null) sent = true;
        // R5: the inspector is one more open read of the same event.
        if (effects.length && inspected !== null) rereadInspector();
        render();
      });
    },
    read({read, seq}) { if (read === 'items') rereadItems(seq); else rereadChannel(seq); },
  };
  /** One read outside its key. `take(data)` applies the answer. A view with no lease, before the read or after it, starts
   * its own read again in place of it (AC19); `shorten` goes first, so a body whose deadline has passed ends the lease and is not applied.
   * `newest()` is rule R1 for this read: when it is false, a newer read was applied, and neither the body nor its envelope changes anything. */
  async function reread(key, newest, take, failed) {
    const open = views.get(key);
    if (open === undefined) return false;
    const leased = () => {
      if (open.handle.state.available) return true;
      open.handle.invalidate();
      open.handle.refresh();
      return false;
    };
    if (!leased()) return false;
    const response = await api.read(open.entry.path);
    if (closed || views.get(key) !== open) return false;
    if (response.kind === 'error') { failed(response.error?.code ?? null); render(); return false; }
    if (!newest()) return true;
    if (response.content_state === 'withheld') { open.handle.shorten(response); return false; }
    if (!leased()) return false;
    if (response.content_state === 'governed') { open.handle.shorten(response); if (!leased()) return false; }
    take(response.data);
    render();
    return views.get(key) === open;
  }
  async function rereadItems(seq) {
    for (const [index, entry] of [...pages.entries()]) {
      if (pages[index] !== entry) return;
      const missing = code => { if (code === ERROR.NOT_FOUND) gone(entry); else apply({type: 'readFailed', read: 'items'}); };
      if (!await reread(entry.key, () => newestPage(entry, seq), data => loadPage(entry, seq, data), missing)) return;
    }
  }
  const rereadChannel = seq => reread('inbox-channel', () => seq >= Math.max(state.last_channel_read, state.floor.channel),
    data => apply({type: 'channelLoaded', seq, data}), () => apply({type: 'readFailed', read: 'channel'}));
  function rereadInspector() {
    const shown = inspected, seq = ++inspectorReads;
    shown.entry.floor = seq;
    return reread(itemKey(shown.id), () => newestInspector(shown, seq), data => applyInspector(shown, seq, 'shown', data),
      code => { if (code === ERROR.NOT_FOUND) applyInspector(shown, seq, GAPS.MISSING); });
  }

  // Freshness views ------------------------------------------------------------------------------------------------------
  /** Open the freshness view of an entry. `started()` gives the number of a read, `show(seq, data)` applies an answer and `lost(gap, seq)` ends
   * it; `seq` is there only when the 404 of that read is the cause. `leaseSourceFree` is the option of `freshness.open`. */
  function open(key, entry, {started, show, lost, leaseSourceFree = false}) {
    const current = () => !closed && views.get(key)?.entry === entry;
    const handle = freshness.open({key, leaseSourceFree,
      async read({signal}) {
        const seq = started();
        entry.seq = seq;
        const response = await api.read(entry.path, {signal});
        // AC19: a 404 of NR2 clears the values at once, also while the lease holds.
        if (current() && entry.seq === seq && response.kind === 'error' && response.error?.code === ERROR.NOT_FOUND) { lost(GAPS.MISSING, seq); render(); }
        return response;
      },
      show(data) { if (current()) { show(entry.seq, data); render(); } },
      withhold(outcome) {
        if (!current() || (entry.state === GAPS.MISSING && outcome.reason !== 'invalidated')) return;
        lost(gapOf(outcome));
        render();
      }});
    views.set(key, {handle, entry});
    handle.refresh('explicit');
  }
  function closeView(key) { const open = views.get(key); views.delete(key); open?.handle.close(); }

  const itemsStarted = () => { apply({type: 'readStarted'}); return state.next_seq; };
  /** Whether a body of this read may show: the reducer applies it (R1), and no newer read gave a 404. */
  function newestPage(entry, seq) {
    const index = pages.indexOf(entry);
    return index >= 0 && seq >= Math.max(state.last_items_read[index] ?? 0, state.floor.items, entry.missing);
  }
  /** Apply one body of an NR1 page or of the NR2 page. An older read changes nothing (R1). */
  function loadPage(entry, seq, data) {
    const index = pages.indexOf(entry);
    if (index < 0) return;
    apply({type: 'itemsLoaded', seq, page: index, data});
    if (state.items?.pages[index] !== data) return;
    entry.state = 'shown';
    if (view === 'list') syncPages(index);
  }
  /** Close the pages after `index` that start at another place, and open the next page while the user wants more. */
  function syncPages(index) {
    const next = state.items?.pages[index]?.next_cursor ?? null;
    if (pages[index + 1] !== undefined && pages[index + 1].cursor !== next) dropPages(index + 1);
    if (next === null) wanted = Math.min(wanted, index + 1);
    if (pages.length === index + 1 && pages.length < wanted && typeof next === 'string') openPage(next);
  }
  function dropPages(from) {
    const later = pages.slice(from);
    pages = pages.slice(0, from);
    for (const entry of later) closeView(entry.key);
  }
  /** End the values of a page. `seq` is there only when the 404 of a read of its view is the cause; the receipt floor covers the 404 of a
   * receipt read. */
  function gone(entry, gap = GAPS.MISSING, seq = 0) {
    entry.missing = Math.max(entry.missing, seq);
    const index = pages.indexOf(entry);
    if (index < 0) return;
    entry.state = gap;
    dropPages(index + 1);
    apply({type: 'itemsWithheld', page: index, reason: gap});
  }
  function openPage(cursor) {
    const entry = {key: view === 'event' ? itemKey(id) : pageKey(cursor), path: view === 'event' ? PATHS.event(id) : PATHS.page(cursor), cursor, state: GAPS.LOADING, seq: 0, missing: 0};
    pages = [...pages, entry];
    open(entry.key, entry, {started: itemsStarted, show: (seq, data) => loadPage(entry, seq, data), lost: (gap, seq) => gone(entry, gap, seq)});
  }

  // The inspector --------------------------------------------------------------------------------------------------------
  function setInspector(shown, state, data) { shown.entry.state = state; shown.data = data; }
  /** Rule R1 of AC17 also holds here: a read with a number below the newest applied one, or below the floor of the last receipt, changes
   * nothing. */
  const newestInspector = (shown, seq) => seq >= Math.max(shown.entry.applied, shown.entry.floor);
  /** Apply one read answer: a body, or the gap of a 404. */
  function applyInspector(shown, seq, state, data) {
    if (!newestInspector(shown, seq)) return;
    shown.entry.applied = seq;
    setInspector(shown, state, data);
  }
  function openInspector(eventId) {
    if (inspected?.id === eventId) { render(); return; }
    if (inspected !== null) closeView(itemKey(inspected.id));
    const entry = {path: PATHS.event(eventId), state: GAPS.LOADING, seq: 0, applied: 0, floor: 0}, shown = {id: eventId, entry, data: undefined};
    inspected = shown;
    open(itemKey(eventId), entry, {started: () => ++inspectorReads, show: (seq, data) => applyInspector(shown, seq, 'shown', data),
      lost(gap, seq) { if (seq === undefined) setInspector(shown, gap); else applyInspector(shown, seq, gap); }});
    render();
  }
  function closeInspector() {
    if (inspected === null) return;
    const eventId = inspected.id;
    inspected = null;
    closeView(itemKey(eventId));
    inspector.inspect(null);
    render();
    anchor = {control: 'showBeside', target: eventId, root: mount};
    sent = false;
    restoreFocus();
  }

  if (view !== null) {
    const channel = {path: PATHS.channel, state: GAPS.LOADING, seq: 0};
    openPage(null);
    open('inbox-channel', channel, {started: itemsStarted, show: (seq, data) => apply({type: 'channelLoaded', seq, data}),
      lost: reason => apply({type: 'channelWithheld', reason}), leaseSourceFree: true});  // AC19: NR3 is source-free and has a lease
  }
  render();
  const unsubscribe = translator.subscribe?.(() => dispatch({type: 'localeChanged'}));
  return {
    get state() { return state; },
    close() {
      if (closed) return;
      if (inspected !== null) inspector.inspect(null);
      closed = true;
      unsubscribe?.();
      for (const key of [...views.keys()]) closeView(key);
    },
  };
}
