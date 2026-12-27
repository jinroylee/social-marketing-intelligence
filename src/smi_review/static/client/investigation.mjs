/** The views M2 of the monitoring workspace (S22 AC10, AC14): window, alert, investigation and promotion, inside the M1 shell.
 *
 * `monitoring.mjs` owns the address, the heading, the live region, the inspector and the freshness views of MR5 and MR8, because the
 * window view and the inspector use the same MR5 key, and the alert view and the inspector use the same MR8 key. This module owns the
 * reducer `investigation-form.mjs` (contract AC11), the freshness views of IR1 to IR4, the panels of the four views and the commands
 * IC1 and IC2. It imports nothing from `monitoring.mjs`: the screen gives its helpers to `mountInvestigation`.
 *
 * Interface with `monitoring.mjs`:
 *   - `readInvestigationAddress(parts)` gives `{view, id, method?}` for the five M2 addresses, else null. A malformed ID gives `id` null.
 *   - The mounted object has `layout` (the panel nodes of each view), `route(address, search)` (gives the shared keys that must read
 *     again, so that the reducer sees the read), `sharedReads()` (the MR5 and MR8 keys and paths of the open view), `started(key)`,
 *     `answered(key, ticket, response)` and `ended(key, reason)` (the shared MR5 read of the open window, for R1), `render(missing)`,
 *     `relabel()`, `close()` and `state`.
 *   - `state` holds each value that the screen keeps between two events: the reducer state, the applied answers and the label
 *     functions (AC10). A withheld read leaves no value in it.
 *
 * Rules: a control is enabled only when `offers` gives it; a focused control that loses its offer keeps the focus and gets
 * `aria-disabled="true"` (the `enable` helper of the screen). Each command result goes to the polite live region of the screen one
 * time; a read announces nothing. One `api.command` handle exists for each request ID, so `resend` sends the same request ID and body.
 * An accepted or duplicate receipt opens the record view with one history entry; the route of that view makes the one read of the
 * opened key, and the receipt makes no other read (the R13 rule of M1).
 */
import {UNAVAILABLE} from './freshness.mjs';
import {INVESTIGATION_DISPLAY as D, INVESTIGATION_FIELD_TEXT as LABEL, INVESTIGATION_MAPS, investigationDisplay, investigationDisplayAt} from './investigation-display.mjs';
import {MAX_SELECTED, alertTarget, initialInvestigation, investigationEvent, offers, reduceInvestigation, targetState, windowTarget} from './investigation-form.mjs';
import {MONITORING_DISPLAY as M, monitoringDisplayAt} from './monitoring-display.mjs';
import {ERROR} from './registry.mjs';

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
// S24: the alert view of a semantic shift alert has its own address segment.
const ALERT_KINDS = Object.freeze({alerts: 'volume', 'semantic-alerts': 'controversy', 'semantic-shift-alerts': 'semantic_shift'});
const ALERT_PATHS = Object.freeze({volume: 'alerts', controversy: 'semantic-alerts', semantic_shift: 'semantic-shift-alerts'});
export const INVESTIGATION_VIEWS = Object.freeze(['window', 'alert', 'investigation', 'promotion']);
const plain = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const items = value => (Array.isArray(value) ? value : []);
/** A record that is not the unreadable value of the adapter (`{state: 'unreadable', code}`). An item state or a freshness state is a field. */
const readable = value => plain(value) && !(value.state === 'unreadable' && typeof value.code === 'string' && Object.keys(value).length === 2);
const id = value => (typeof value === 'string' && UUID.test(value) ? value : null);
const same = (before, after) => (before !== undefined && JSON.stringify(before) === JSON.stringify(after) ? before : after);

/** The M2 view of the path segments `['monitoring', kind, id, …]`, or null for another address. */
export function readInvestigationAddress(parts) {
  const [, kind, record, ...rest] = parts;
  const valid = rest.length === 0 && UUID.test(record ?? '') ? record : null;
  if (kind === 'windows') return {view: 'window', id: valid};
  if (Object.hasOwn(ALERT_KINDS, kind)) return {view: 'alert', method: ALERT_KINDS[kind], id: valid};
  if (kind === 'alert-investigations') return {view: 'investigation', id: valid};
  if (kind === 'promotions') return {view: 'promotion', id: valid};
  return null;
}

/** True only for exactly one `include_synthetic` parameter with the exact value `yes` (AC10, E144). */
export function syntheticRequested(search) {
  const values = new URLSearchParams(search).getAll('include_synthetic');
  return values.length === 1 && values[0] === 'yes';
}

const investigationHref = (investigationId, synthetic) => `/monitoring/alert-investigations/${investigationId}${synthetic ? '?include_synthetic=yes' : ''}`;
const paged = (path, cursor) => (cursor === '' ? path : `${path}?cursor=${encodeURIComponent(cursor)}`);
/** The state of a view after a withhold: the same states as the M1 views. */
function endState(reason, error) {
  if (reason !== UNAVAILABLE) return ['withheld', 'expired', 'invalid_metadata'].includes(reason) ? reason : 'loading';
  if (error === undefined) return 'loading';
  return error === ERROR.NOT_FOUND ? 'missing' : error === ERROR.CONFIGURATION_REQUIRED ? 'configuration' : UNAVAILABLE;
}
/** The source-free part of IR1 and IR3 that stays when the lease ends (AC9, S22-G13): the saved rows, the count and the IDs. */
const ALERT_SOURCE_FREE = ['method', 'alert_id', 'notification_id', 'assessment_id', 'outcome', 'recorded_at', 'topic_key', 'detection_window_id', 'baseline_window_id'];
function keepRows(data) {
  if (!plain(data)) return undefined;
  const kept = Object.fromEntries(Object.entries(data).filter(([name]) => name !== 'alert'));
  if (plain(data.alert)) kept.alert = Object.fromEntries(Object.entries(data.alert).filter(([name]) => ALERT_SOURCE_FREE.includes(name)));
  return kept;
}

const ALERT = D.alertPage.fields.alert, ROW = D.alertPage.fields.investigations.item, RECORD = D.investigation;
const KNOWLEDGE = RECORD.fields.knowledge, MEMBER = KNOWLEDGE.fields.members.item, DEPENDENCY = RECORD.fields.recent_dependencies.item;
const PROMOTION_ROW = D.promotions.fields.promotions.item, ITEM = D.promotion.fields.items.item;
const SUMMARY_FIELDS = ['method', 'alert_id', 'notification_id', 'assessment_id', 'outcome', 'current_support', 'usable', 'recorded_at', 'topic_key',
  'query', 'detection_window_id', 'baseline_window_id'];

export function mountInvestigation({document, api, translator, freshness, newId, nav, go, kit, say, enable, requestRender, syncShared,
  windowRead, cursorOf, turnPage, resource, retry: retryShared, views: {windowNodes, captureNodes, assessmentNodes, stateNodes}}) {
  let form = initialInvestigation(), address = {view: null}, synthetic = false, closed = false, focusNext = null, membersKey = null;
  // `listFocus` names the MR5 list whose heading gets the focus when its next page shows (AC14: a page button).
  let listFocus = null;
  const entries = new Map(), cursors = new Map(), handles = new Map(), assessments = new Map(), resent = new Set(), parts = new Set();

  // Elements ---------------------------------------------------------------------------------------------------------------
  function createPart() {
    let labels = [];
    const make = (tag, attributes = {}) => {
      const node = document.createElement(tag);
      for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
      return node;
    };
    const part = {make, labels: () => labels.map(([, fn]) => fn), clear() { labels = []; },
      text(tag, fn, attributes) { const node = make(tag, attributes); node.textContent = fn(translator); labels.push([node, fn]); return node; },
      relabel() { for (const [node, fn] of labels) node.textContent = fn(translator); }};
    parts.add(part);
    return part;
  }
  const inside = (node, root) => { for (let at = node; at; at = at.parentNode) if (at === root) return true; return false; };
  /** A panel that is built again when an item of `deps` changed. After a rebuild the focus goes to the control with the same
   * `data-key`, else to the heading of the panel (AC14). `controls` keeps the synchronization of each control: its offer and state. */
  function dynamic(name, tag = 'section') {
    const part = createPart(), node = part.make(tag, {'data-monitoring-panel': name}), base = kit(part);
    const panel = {node, controls: [], last: null};
    const k = {...base,
      row: (field, shown) => base.row(field, shown, LABEL[field]),
      base,  // the M1 kit, for the M1 render helpers
      field: (field, kind, data) => base.row(field, investigationDisplayAt(kind, data, [field]), LABEL[field]),
      fields: (kind, data, names) => (readable(data) ? names.filter(field => Object.hasOwn(data, field)) : [])
        .map(field => base.row(field, investigationDisplayAt(kind, data, [field]), LABEL[field])),
      value: (tagName, kind, data, attributes) => base.shown(tagName, investigationDisplay(kind, data), attributes),
      heading: (tagName, fn, attributes = {}) => part.text(tagName, fn, {tabindex: '-1', 'data-panel-heading': '', ...attributes}),
      control: (node, sync) => { panel.controls.push([node, sync]); return node; },
      keyed: (href, fn, key, name = key) => { const link = nav.link(base, href, fn, name); link.setAttribute('data-key', key); return link; }};
    panel.update = (deps, build) => {
      if (panel.last !== null && panel.last.length === deps.length && deps.every((item, index) => Object.is(item, panel.last[index]))) return;
      panel.last = deps;
      const active = document.activeElement, focused = active && inside(active, node), key = focused ? active.getAttribute('data-key') : null;
      part.clear();
      panel.controls = [];
      node.replaceChildren(...build(k));
      if (focused) ((key !== null && node.querySelector(`[data-key="${key}"]`)) || node.querySelector('[data-panel-heading]'))?.focus();
    };
    return panel;
  }
  const panels = {window: dynamic('promotion-window'), promote: dynamic('promotion-form'), promotions: dynamic('promotion-list'),
    alert: dynamic('investigation-alert'), evidence: dynamic('investigation-evidence'), investigate: dynamic('investigation-form'),
    investigations: dynamic('investigation-list'), record: dynamic('investigation-record'), original: dynamic('investigation-original'),
    recordEvidence: dynamic('investigation-evidence'),
    knowledge: dynamic('investigation-knowledge'), explanation: dynamic('investigation-explanation'), promotion: dynamic('promotion-record')};
  const LAYOUT = {window: ['window', 'promote', 'promotions'], alert: ['alert', 'evidence', 'investigate', 'investigations'],
    investigation: ['record', 'original', 'recordEvidence', 'knowledge', 'explanation'], promotion: ['promotion']};
  const layout = Object.freeze(Object.fromEntries(Object.entries(LAYOUT).map(([view, names]) => [view, names.map(name => panels[name].node)])));

  // The reducer and its effects --------------------------------------------------------------------------------------------
  function dispatch(event) {
    const step = reduceInvestigation(form, event);
    if (step.state === form && !step.effects.length) return;
    form = step.state;
    for (const effect of step.effects) EFFECTS[effect.kind](effect, step.effects);
    requestRender();
  }
  const commandPath = target => {
    const [kind, ...rest] = target.split(':');
    return kind === 'window' ? `/monitoring/windows/${rest[0]}/promotions` : `/monitoring/alerts/${rest[0]}/${rest[1]}/investigations`;
  };
  const targetId = target => target.split(':').at(-1);
  const reasonText = reason => investigationDisplayAt(D.error, {reason}, ['reason']).text;
  const RESULT_TEXT = {
    promote: {accepted: ({id: record}) => tr => tr.t('promotion.result.recorded', {id: record}),
      duplicate: ({id: record}) => tr => tr.t('promotion.result.duplicate', {id: record})},
    investigate: {accepted: ({id: record}) => tr => tr.t('investigation.result.recorded', {id: record}),
      duplicate: ({id: record}) => tr => tr.t('investigation.result.duplicate', {id: record})},
  };
  const resultText = effect => (effect.status === 'refused' ? tr => tr.t('monitoring.result.refused', {reason: reasonText(effect.reason)(tr)})
    : effect.status === 'uncertain' ? tr => tr.t('monitoring.result.uncertain') : RESULT_TEXT[effect.command][effect.status](effect));
  const EFFECTS = {
    command({target, requestId, body}) {
      if (!handles.has(requestId)) handles.set(requestId, api.command(commandPath(target), {requestId, payload: body.payload}));
      api.request(handles.get(requestId)).then(response => {
        if (closed) return;
        const event = investigationEvent(response);
        if (event.type !== 'uncertain') { handles.delete(requestId); resent.delete(requestId); }
        dispatch({...event, target, requestId});
      });
    },
    result(effect) {
      const text = resultText(effect);
      say(tr => tr.t('monitoring.result.forTopic', {topic: targetId(effect.target), text: text(tr)}));
    },
    /** Open the record view with one history entry. The route of that view reads its key one time; the receipt reads nothing. */
    open({view, id: record, synthetic: included}) {
      go(view === 'promotion' ? `/monitoring/promotions/${record}` : investigationHref(record, included), {focus: true});
    },
  };
  /** Start one control. `focus` names the element that gets the focus after the render of the event (AC14). */
  function act(event, focus = null) {
    focusNext = focus;
    listFocus = null;
    dispatch(event);
    requestRender();
    focusNext = null;
  }
  const focusKey = (panel, key) => () => panel.node.querySelector(`[data-key="${key}"]`)?.focus();
  const focusMark = (panel, mark) => () => panel.node.querySelector(mark)?.focus();

  // Reads ------------------------------------------------------------------------------------------------------------------
  const promotionsRead = windowId => {
    const cursor = cursors.get(`promotions:${windowId}`) ?? '';
    return [`monitoring-promotions:${windowId}:${cursor}`, paged(`/monitoring/windows/${windowId}/promotions`, cursor), `promotions:${windowId}`];
  };
  const investigationsRead = (method, alertId) => {
    const cursor = cursors.get(`investigations:${method}:${alertId}`) ?? '';
    return [`monitoring-investigations:${method}:${alertId}:${cursor}`, paged(`/monitoring/alerts/${method}/${alertId}/investigations`, cursor),
      `investigations:${method}:${alertId}`];
  };
  const recordRead = investigationId => [`monitoring-investigation:${investigationId}:${synthetic ? 'synthetic' : 'plain'}`,
    `/monitoring/alert-investigations/${investigationId}${synthetic ? '?synthetic=true' : ''}`];
  const promotionRead = promotionId => [`monitoring-promotion:${promotionId}`, `/monitoring/promotions/${promotionId}`];
  const openTarget = () => (address.view === 'window' && address.id ? windowTarget(address.id)
    : address.view === 'alert' && address.id ? alertTarget(address.method, address.id) : null);

  /** The own reads of the shown view, each `[key, {path, target, readKey, keep}]`. */
  function wanted() {
    const reads = new Map(), {view, id: record, method} = address;
    if (!record) return reads;
    if (view === 'window') reads.set(promotionsRead(record)[0], {path: promotionsRead(record)[1], target: windowTarget(record), readKey: 'promotions', keep: keepRows});
    if (view === 'alert') {
      reads.set(investigationsRead(method, record)[0], {path: investigationsRead(method, record)[1], target: alertTarget(method, record), readKey: 'investigations', keep: keepRows});
    }
    if (view === 'investigation') reads.set(recordRead(record)[0], {path: recordRead(record)[1]});
    if (view === 'promotion') reads.set(promotionRead(record)[0], {path: promotionRead(record)[1]});
    return reads;
  }
  function sync() {
    const reads = wanted();
    for (const [key, entry] of [...entries]) if (!reads.has(key)) { entries.delete(key); entry.view.close(); }
    for (const [key, spec] of reads) if (!entries.has(key)) openRead(key, spec);
  }
  /** One freshness view. IR1 and IR3 give the reducer `readStarted`, `loaded`, `withheld` and `expired` (R1); at the end of their
   * lease the source-free rows stay (`keep`). `reason` is the error reason of the last failed read: a code, never a source value. */
  function openRead(key, {path, target = null, readKey = null, keep = null}) {
    const entry = {view: null, state: 'loading', data: undefined, reason: null};
    entries.set(key, entry);
    const current = () => !closed && entries.get(key) === entry;
    entry.view = freshness.open({key,
      async read({signal}) {
        let seq = null;
        if (target !== null) { dispatch({type: 'readStarted', target, key: readKey}); seq = form.next_seq; }
        const response = await api.read(path, {signal});
        if (!current()) return response;
        entry.reason = response.kind === 'error' && typeof response.error?.reason === 'string' ? response.error.reason : null;
        if (seq !== null && response.kind === 'read' && response.content_state !== 'withheld') {
          dispatch({type: 'loaded', target, key: readKey, seq, data: null, allowed: response.allowed_actions});
        }
        return response;
      },
      show(data) {
        if (!current()) return;
        Object.assign(entry, {state: 'shown', data: same(entry.data, data), reason: null});
        remember(key, entry.data);
        requestRender();
      },
      withhold({reason, error}) {
        if (!current()) return;
        const state = endState(reason, error);
        // A failed read after the lease ended keeps the more exact state of the end.
        const ended = ['expired', 'withheld', 'invalid_metadata'].includes(entry.state) && (state === UNAVAILABLE || state === 'loading');
        const next = ended ? entry.state : state;
        const rows = keep !== null && entry.data !== undefined && !['withheld', 'invalid_metadata', 'missing'].includes(next) ? keep(entry.data) : undefined;
        Object.assign(entry, {state: next, data: rows});
        if (target !== null) dispatch({type: reason === 'withheld' || reason === 'invalid_metadata' ? 'withheld' : 'expired', target, key: readKey});
        requestRender();
      }});
    entry.view.refresh('explicit');
  }
  /** Keep the method and the assessment ID of the alert of a record (IDs only), so that its MR8 key stays open with its own lease. */
  function remember(key, data) {
    const alert = plain(data?.alert) ? data.alert : null;
    if (alert && Object.hasOwn(ALERT_PATHS, alert.method) && id(alert.assessment_id)) {
      const before = assessments.get(key);
      if (before?.id !== alert.assessment_id || before?.method !== alert.method) {
        assessments.set(key, {method: alert.method, id: alert.assessment_id});
        syncShared();
      }
    }
  }
  const LOADING = Object.freeze({state: 'loading', data: undefined, reason: null, view: null});
  const own = key => entries.get(key) ?? LOADING;
  const retry = key => () => entries.get(key)?.view.refresh('explicit');
  const turn = (slot, panel, list) => cursor => {
    cursors.set(slot, cursor);
    sync();
    focusNext = focusMark(panel, `[data-list-heading="${list}"]`);
    requestRender();
    focusNext = null;
  };
  const assessmentOf = () => {
    const {view, id: record, method} = address;
    if (view === 'alert' && record) return assessments.get(investigationsRead(method, record)[0]) ?? null;
    if (view === 'investigation' && record) return assessments.get(recordRead(record)[0]) ?? null;
    return null;
  };

  // The shared MR5 read of the open window (R1) ----------------------------------------------------------------------------
  const isMembers = key => address.view === 'window' && address.id !== null && form.open === windowTarget(address.id) && key === windowRead(address.id)[0];
  function started(key) {
    if (!isMembers(key)) return null;
    const target = form.open;
    if (membersKey !== null && membersKey !== key) dispatch({type: 'pageOpened', target});
    membersKey = key;
    dispatch({type: 'readStarted', target, key: 'members'});
    return {target, seq: form.next_seq};
  }
  function answered(key, ticket, response) {
    if (ticket === null || closed || response.kind !== 'read' || response.content_state === 'withheld') return;
    dispatch({type: 'loaded', target: ticket.target, key: 'members', seq: ticket.seq, data: response.data, allowed: response.allowed_actions});
  }
  function ended(key, reason) {
    if (!isMembers(key)) return;
    dispatch({type: reason === 'withheld' || reason === 'invalid_metadata' ? 'withheld' : 'expired', target: form.open, key: 'members'});
  }

  // Shared pieces ----------------------------------------------------------------------------------------------------------
  /** The state text with the record ID, the reason text of a refused read and, for `synthetic_evidence_excluded`, the link with the
   * parameter (AC10, P112, P115). */
  function readState(k, entry, name, record, onRetry) {
    const nodes = [...stateNodes(k.base, entry.state, onRetry), k.row(name, investigationDisplay(D.investigation.fields.investigation_id, record))];
    if (typeof entry.reason === 'string') nodes.push(k.shown('p', investigationDisplayAt(D.error, {reason: entry.reason}, ['reason']), {'data-monitoring-reason': ''}));
    if (entry.reason === 'synthetic_evidence_excluded' && name === 'investigation_id') {
      nodes.push(nav.link(k, investigationHref(record, true), tr => tr.t('investigation.synthetic.link'), 'synthetic-record'));
    }
    return nodes;
  }
  const list = (k, mark, nodes) => { const node = k.make('ul', {[mark]: ''}); node.append(...nodes); return node; };
  const entryItem = (k, ...nodes) => { const node = k.make('li'); node.append(...nodes); return node; };
  /** The refusal (F6), the open command (F4) and the unknown command (F5) with its pending body beside `resend` (S22-G15). */
  function commandNodes(k, target, t, panel) {
    const nodes = [];
    if (t.refusal !== null) {
      const text = reasonText(t.refusal.reason);
      nodes.push(k.text('p', tr => tr.t('monitoring.result.refused', {reason: text(tr)}), {'data-monitoring-refusal': '', 'data-value': t.refusal.reason ?? ''}));
    }
    const pending = t.uncertain ?? (t.in_flight !== null && resent.has(t.in_flight.request_id) ? t.in_flight : null);
    if (t.in_flight !== null) nodes.push(k.note(tr => tr.t('monitoring.command.pending'), 'pending'));
    if (pending === null) return nodes;
    if (t.uncertain !== null) nodes.push(k.note(tr => tr.t('monitoring.command.uncertain'), 'uncertain'));
    const payload = pending.body.payload;
    if (pending.command === 'promote') {
      nodes.push(k.text('p', tr => tr.t('promotion.form.pending', {count: payload.observation_ids.length}), {'data-pending-body': ''}),
        list(k, 'data-pending-ids', payload.observation_ids.map(item => entryItem(k, k.text('span', () => item)))));
    } else {
      nodes.push(payload.include_synthetic ? k.text('p', tr => tr.t('investigation.form.pendingSynthetic'), {'data-pending-body': ''})
        : k.text('p', tr => tr.t('investigation.form.pendingPlain'), {'data-pending-body': ''}));
    }
    const resend = k.button(tr => tr.t('monitoring.command.resend'), 'resend', () => {
      const request = targetState(form, target).uncertain?.request_id;
      if (request !== undefined && offers(form, target).resend) resent.add(request);
      act({type: 'resend', target}, focusKey(panel, 'resend'));
    }, {'data-key': 'resend'});
    const discard = k.button(tr => tr.t('monitoring.command.discardUncertain'), 'discard',
      () => act({type: 'discardUncertain', target}, focusMark(panel, '[data-form-heading]')), {'data-key': 'discard'});
    nodes.push(k.control(resend, () => enable(resend, offers(form, target).resend)),
      k.control(discard, () => enable(discard, offers(form, target).discardUncertain)));
    return nodes;
  }
  function pager(k, slot, cursor, next, panel, name) {
    const step = turn(slot, panel, name), nodes = [];
    if (cursor !== '') nodes.push(k.button(tr => tr.t('monitoring.page.first'), `first-${name}`, () => step(''), {'data-key': `first-${name}`}));
    if (typeof next === 'string') nodes.push(k.button(tr => tr.t('monitoring.page.next'), `next-${name}`, () => step(next), {'data-key': `next-${name}`}));
    return nodes;
  }
  const without = (nodes, name, value) => nodes.filter(node => node.getAttribute(name) !== value);

  // Window view ------------------------------------------------------------------------------------------------------------
  function captureLabel(member) {
    const native = monitoringDisplayAt(M.capture, member, ['native_id']).text;
    const time = typeof member.captured_at === 'string' ? monitoringDisplayAt(M.capture, member, ['captured_at']).text : tr => tr.t('monitoring.value.unknownTime');
    return tr => tr.t('promotion.form.captureLabel', {id: native(tr), time: time(tr)});
  }
  function windowView(k, windowId, entry, key, t, operator) {
    if (entry.state !== 'shown') return [k.heading('h3', tr => tr.t('monitoring.window.title')), ...readState(k, entry, 'window_id', windowId, retryShared(key))];
    const target = windowTarget(windowId), slot = `window:${windowId}`, data = entry.data, cursor = cursorOf(slot);
    const page = cursorNext => { listFocus = 'members'; turnPage(slot)(cursorNext); };
    const summary = without(without(windowNodes(k.base, data, nav, {cursor, turn: page}), 'data-monitoring-link', 'promote'), 'data-monitoring-section', 'members');
    summary[0]?.setAttribute('tabindex', '-1');
    summary[0]?.setAttribute('data-panel-heading', '');
    const members = items(data.members).map(member => {
      const observation = id(member?.observation_id), node = k.make('div', {'data-promotion-member': observation ?? ''});
      // A checkbox for each promotable capture of an operator, and for each selected ID while the operator flag is not known (R10).
      if (observation !== null && (operator && t.shown?.includes(observation) || t.selected.includes(observation))) {
        const label = k.make('label'), box = k.make('input', {type: 'checkbox', 'data-key': `select-${observation}`});
        box.addEventListener('click', () => {
          const chosen = targetState(form, target).selected.includes(observation);
          act({type: chosen ? 'unselect' : 'select', target, id: observation}, focusKey(panels.window, `select-${observation}`));
        });
        label.append(k.control(box, () => {
          const state = targetState(form, target), chosen = state.selected.includes(observation);
          box.checked = chosen;
          enable(box, offers(form, target)[chosen ? 'unselect' : 'select']);
        }), k.text('span', captureLabel(member)));
        node.append(label);
      }
      node.append(captureNodes(k.base, member, nav));
      return node;
    });
    const section = k.make('section', {'data-monitoring-section': 'members'});
    section.append(k.text('h3', tr => tr.t('monitoring.window.members'), {tabindex: '-1', 'data-list-heading': 'members'}),
      k.base.field('member_count', M.window, data),
      ...(members.length ? members : [k.note(tr => tr.t('monitoring.window.noMembers'), 'no-members')]), ...pagerShared(k, cursor, data.next_cursor, page));
    return [...summary, section];
  }
  const pagerShared = (k, cursor, next, step) => [
    ...(cursor !== '' ? [k.button(tr => tr.t('monitoring.page.first'), 'first-members', () => step(''), {'data-key': 'first-members'})] : []),
    ...(typeof next === 'string' ? [k.button(tr => tr.t('monitoring.page.next'), 'next-members', () => step(next), {'data-key': 'next-members'})] : [])];

  function promoteForm(k, target, t, operator) {
    const panel = panels.promote;
    const nodes = [k.heading('h3', tr => tr.t('promotion.form.title'), {'data-form-heading': ''}), k.note(tr => tr.t('promotion.form.limit'), 'limit'),
      k.note(tr => tr.t('promotion.form.inherited'), 'inherited'), k.note(tr => tr.t('promotion.form.noRequest'), 'no-request')];
    if (operator === false) nodes.push(k.note(tr => tr.t('monitoring.operatorRequired'), 'operator'));
    // The selection stays when IR3 leaves (R10): its list and its controls show while one or more IDs are selected.
    if (operator !== true && !t.selected.length) return [...nodes, ...commandNodes(k, target, t, panel)];
    if (t.shown !== null && t.shown.length === 0) nodes.push(k.note(tr => tr.t('promotion.form.empty'), 'empty'));
    nodes.push(k.text('h4', tr => tr.t('promotion.form.selected'), {tabindex: '-1', 'data-list-heading': 'selected'}));
    if (!t.selected.length) nodes.push(k.note(tr => tr.t('promotion.form.noneSelected'), 'none-selected'));
    else {
      nodes.push(list(k, 'data-promotion-selected', t.selected.map((observation, index) => {
        const remove = k.button(tr => tr.t('promotion.form.remove'), 'remove', () => {
          const now = targetState(form, target).selected, at = now.indexOf(observation), next = now[at + 1] ?? now[at - 1] ?? null;
          act({type: 'unselect', target, id: observation},
            next === null ? focusMark(panel, '[data-list-heading="selected"]') : focusKey(panel, `remove-${next}`));
        }, {'data-key': `remove-${observation}`, 'data-index': String(index)});
        return entryItem(k, k.text('span', () => observation, {'data-selected-id': observation}), k.control(remove, () => enable(remove, offers(form, target).unselect)));
      })));
    }
    if (t.selected.length >= MAX_SELECTED) nodes.push(k.note(tr => tr.t('promotion.form.limitReached'), 'limit-reached'));
    if (t.removed.length) {
      nodes.push(k.note(tr => tr.t('promotion.form.removed'), 'removed'), list(k, 'data-promotion-removed', t.removed.map(item => entryItem(k, k.text('span', () => item)))));
    }
    const clear = k.button(tr => tr.t('promotion.form.clear'), 'clear', () => act({type: 'clear', target}, focusMark(panel, '[data-list-heading="selected"]')), {'data-key': 'clear'});
    const promote = k.button(tr => tr.t('promotion.form.submit'), 'promote', () => act({type: 'promote', target, requestId: newId()}, focusKey(panel, 'promote')),
      {'data-key': 'promote'});
    nodes.push(k.control(clear, () => enable(clear, offers(form, target).clear)), k.control(promote, () => enable(promote, offers(form, target).promote)),
      ...commandNodes(k, target, t, panel));
    return nodes;
  }

  function promotionList(k, entry, key, windowId) {
    const panel = panels.promotions, nodes = [k.heading('h3', tr => tr.t('promotion.list.title'), {'data-list-heading': 'promotions'})];
    if (entry.state !== 'shown') nodes.push(...readState(k, entry, 'window_id', windowId, retry(key)));
    const data = entry.data;
    if (!plain(data)) return nodes;
    const rows = data.promotions;
    nodes.push(...k.fields(D.promotions, data, ['promotion_count']));
    if (!Array.isArray(rows)) nodes.push(k.value('p', D.promotions.fields.promotions, rows));
    else if (!rows.length) nodes.push(k.note(tr => tr.t('promotion.list.empty'), 'no-promotions'));
    else {
      nodes.push(list(k, 'data-promotion-rows', rows.map(row => {
        const promotion = id(row?.promotion_id);
        return entryItem(k, ...(promotion ? [k.keyed(`/monitoring/promotions/${promotion}`, tr => tr.t('promotion.list.link', {id: promotion}), `promotion-${promotion}`)] : []),
          ...k.fields(PROMOTION_ROW, row, ['recorded_at', 'recorded_by', 'status', 'item_count']));
      })));
    }
    return [...nodes, ...pager(k, promotionsRead(windowId)[2], cursors.get(promotionsRead(windowId)[2]) ?? '', data.next_cursor, panel, 'promotions')];
  }

  // Alert view -------------------------------------------------------------------------------------------------------------
  function alertSummary(k, alert, names = SUMMARY_FIELDS) {
    const nodes = k.fields(ALERT, alert, names);
    if (plain(alert) && typeof alert.topic_key === 'string' && /^[a-z0-9][a-z0-9_-]{0,62}$/.test(alert.topic_key)) {
      nodes.push(nav.link(k, `/monitoring/topics/${alert.topic_key}`, tr => tr.t('investigation.alert.topicLink'), 'alert-topic'));
    }
    return nodes;
  }
  function alertView(k, entry, key) {
    const nodes = [k.heading('h3', tr => tr.t('investigation.section.alert'))];
    if (entry.state !== 'shown') nodes.push(...readState(k, entry, 'alert_id', address.id, retry(key)));
    if (plain(entry.data?.alert)) nodes.push(...alertSummary(k, entry.data.alert));
    else if (entry.data !== undefined) nodes.push(k.value('p', ALERT, entry.data?.alert));
    return nodes;
  }
  function evidenceView(k) {
    const assessment = assessmentOf(), heading = k.heading('h3', tr => tr.t('investigation.section.assessment'));
    if (assessment === null) return [heading];
    const key = `monitoring-assessment:${assessment.method}:${assessment.id}`, entry = resource(key);
    if (entry.state !== 'shown') return [heading, ...readState(k, entry, 'assessment_id', assessment.id, retryShared(key))];
    return [heading, ...without(assessmentNodes(k.base, entry.data, nav), 'data-monitoring-link', 'investigate')];
  }
  function investigateForm(k, target, t, entry) {
    const panel = panels.investigate, query = entry.state === 'shown' ? entry.data?.alert?.query : undefined;
    const nodes = [k.heading('h3', tr => tr.t('investigation.form.title'), {'data-form-heading': ''})];
    if (typeof query === 'string') nodes.push(k.text('p', tr => tr.t('investigation.form.note', {query}), {'data-monitoring-note': 'note'}));
    nodes.push(k.note(tr => tr.t('investigation.form.gapNote'), 'gap'));
    if (entry.state === 'shown' && !t.allowed) {
      nodes.push(k.shown('p', investigationDisplayAt(D.error, {reason: 'alert_context_support_unavailable'}, ['reason']), {'data-monitoring-note': 'support'}));
    }
    const label = k.make('label'), box = k.make('input', {type: 'checkbox', 'data-key': 'synthetic'});
    box.addEventListener('click', () => act({type: 'setSynthetic', target, value: !targetState(form, target).synthetic}, focusKey(panel, 'synthetic')));
    label.append(k.control(box, () => { box.checked = targetState(form, target).synthetic; enable(box, offers(form, target).setSynthetic); }),
      k.text('span', tr => tr.t('investigation.form.synthetic')));
    const submit = k.button(tr => tr.t('investigation.form.submit'), 'investigate', () => act({type: 'investigate', target, requestId: newId()}, focusKey(panel, 'investigate')),
      {'data-key': 'investigate'});
    return [...nodes, label, k.control(submit, () => enable(submit, offers(form, target).investigate)), ...commandNodes(k, target, t, panel)];
  }
  function investigationList(k, entry, key) {
    const panel = panels.investigations, {method, id: alertId} = address, [, , slot] = investigationsRead(method, alertId);
    const nodes = [k.heading('h3', tr => tr.t('investigation.list.title'), {'data-list-heading': 'investigations'})];
    if (!plain(entry.data)) return nodes;
    const rows = entry.data.investigations;
    nodes.push(...k.fields(D.alertPage, entry.data, ['investigation_count']));
    if (!Array.isArray(rows)) nodes.push(k.value('p', D.alertPage.fields.investigations, rows));
    else if (!rows.length) nodes.push(k.note(tr => tr.t('investigation.list.empty'), 'no-investigations'));
    else {
      nodes.push(list(k, 'data-investigation-rows', rows.map(row => {
        const record = id(row?.investigation_id);
        return entryItem(k, ...(record ? [k.keyed(investigationHref(record, row.include_synthetic === true), tr => tr.t('investigation.list.link', {id: record}),
          `investigation-${record}`)] : []), ...k.fields(ROW, row, ['recorded_at', 'recorded_by', 'actor_kind', 'method_version', 'include_synthetic', 'explanation_state']));
      })));
    }
    return [...nodes, ...pager(k, slot, cursors.get(slot) ?? '', entry.data.next_cursor, panel, 'investigations')];
  }

  // Investigation view -----------------------------------------------------------------------------------------------------
  function recordView(k, entry, key, record) {
    const nodes = [k.heading('h3', tr => tr.t('investigation.list.link', {id: record}))];
    if (entry.state !== 'shown') return [...nodes, ...readState(k, entry, 'investigation_id', record, retry(key))];
    const data = entry.data;
    if (data.include_synthetic === true) nodes.push(k.note(tr => tr.t('investigation.syntheticEnabled'), 'synthetic'));
    return [...nodes, ...k.fields(RECORD, data, ['investigation_id', 'include_synthetic', 'method_version', 'recorded_by', 'actor_kind', 'recorded_at', 'explanation_state'])];
  }
  function originalView(k, data) {
    const nodes = [k.heading('h3', tr => tr.t('investigation.section.alert'))], alert = data.alert;
    if (!readable(alert)) return [...nodes, k.value('p', ALERT, alert)];
    if (Object.hasOwn(ALERT_PATHS, alert.method) && id(alert.alert_id)) {
      nodes.push(nav.link(k, `/monitoring/${ALERT_PATHS[alert.method]}/${alert.alert_id}`, tr => tr.t('investigation.alert.link'), 'alert'));
    }
    nodes.push(...alertSummary(k, alert), k.text('h4', tr => tr.t('investigation.dependencies.title')));
    const dependencies = data.recent_dependencies;
    if (!Array.isArray(dependencies)) return [...nodes, k.value('p', RECORD.fields.recent_dependencies, dependencies)];
    for (const dependency of dependencies) {
      const windowId = id(dependency?.window_id), node = k.make('div', {'data-dependency': windowId ?? ''});
      if (windowId) node.append(k.button(tr => tr.t('investigation.dependencies.window', {id: windowId}), 'select-window', () => nav.select('window', windowId),
        {'data-key': `dependency-${windowId}`}));
      else node.append(k.field('window_id', DEPENDENCY, dependency));
      node.append(...k.fields(DEPENDENCY, dependency, ['observation_count']));
      const captures = dependency?.observation_ids;
      node.append(Array.isArray(captures) ? list(k, 'data-dependency-captures', captures.map(item => entryItem(k, id(item)
        ? k.keyed(`/monitoring/observations/${item}`, tr => tr.t('investigation.dependencies.capture', {id: item}), `capture-${item}`)
        : k.value('span', DEPENDENCY.fields.observation_ids.item, item)))) : k.value('p', DEPENDENCY.fields.observation_ids, captures));
      nodes.push(node);
    }
    return nodes;
  }
  function memberNode(k, member) {
    const observation = id(member?.observation_id), node = k.make('article', {'data-knowledge-member': observation ?? ''});
    node.append(k.shown('h5', investigationDisplayAt(MEMBER, member, ['observation_id'])));
    if (!readable(member)) { node.append(k.value('p', MEMBER, member)); return node; }
    const publication = id(member.publication_id);
    if (publication) node.append(k.keyed(`/knowledge/publications/${publication}`, tr => tr.t('investigation.member.publicationLink', {id: publication}), `publication-${publication}`));
    node.append(...k.fields(MEMBER, member, ['publication_id', 'derivation_id', 'availability']));
    // A known availability code that is not `available` (the map has two codes); an unknown code adds no note.
    if (member.availability !== 'available' && Object.hasOwn(INVESTIGATION_MAPS.availability, member.availability)) node.append(k.note(tr => tr.t('investigation.member.unavailable'), 'member-unavailable'));
    node.append(...k.fields(MEMBER, member, ['support_status']));
    if (member.support_status === 'superseded_review_required') node.append(k.note(tr => tr.t('investigation.member.superseded'), 'superseded'));
    node.append(...k.fields(MEMBER, member, ['freshness']));
    if (Array.isArray(member.unknowns)) {
      node.append(k.text('strong', LABEL.unknowns), list(k, 'data-member-unknowns', member.unknowns.map(item => entryItem(k, k.value('span', MEMBER.fields.unknowns.item, item)))));
    } else node.append(...k.fields(MEMBER, member, ['unknowns']));
    node.append(...k.fields(MEMBER, member, ['unknown_count']));
    if (Object.hasOwn(member, 'source_reference')) {
      const reference = member.source_reference;
      node.append(typeof reference === 'string' && /^https?:\/\//i.test(reference)
        ? k.text('a', tr => tr.t('monitoring.capture.sourceLink'), {href: reference, rel: 'noreferrer', target: '_blank', 'data-monitoring-link': 'source'})
        : k.note(tr => tr.t('investigation.member.sourceUnavailable'), 'no-source'));
    }
    node.append(...k.fields(MEMBER, member, ['provider', 'synthetic', 'captured_at', 'source_as_of', 'ingested_at', 'mapper_key', 'policy_version', 'derived_at']));
    return node;
  }
  /** One capped list of the knowledge read: its title, each item through `item`, its count and its truncated flag. */
  function cappedList(k, knowledge, name, title, countName, flagName, item, empty = null) {
    const values = knowledge[name], nodes = [k.text('h4', title)];
    if (!Array.isArray(values)) nodes.push(k.value('p', KNOWLEDGE.fields[name], values));
    else if (!values.length && empty !== null) nodes.push(k.note(empty, `no-${name}`));
    else nodes.push(...values.map(value => item(value)));
    return [...nodes, ...k.fields(KNOWLEDGE, knowledge, [countName, flagName])];
  }
  function knowledgeView(k, data) {
    const nodes = [k.heading('h3', tr => tr.t('investigation.section.knowledge'))], knowledge = data.knowledge;
    if (!readable(knowledge)) return [...nodes, k.value('p', KNOWLEDGE, knowledge)];
    const result = id(knowledge.result_id);
    if (result) nodes.push(nav.link(k, `/knowledge/results/${result}`, tr => tr.t('investigation.knowledge.resultLink', {id: result}), 'knowledge-result'));
    nodes.push(nav.link(k, '/knowledge/search', tr => tr.t('investigation.knowledge.searchLink'), 'knowledge-search'),
      ...k.fields(KNOWLEDGE, knowledge, ['result_id', 'queried_at', 'producer_id', 'producer_kind', 'method_version', 'purpose', 'scope']),
      k.text('h4', tr => tr.t('investigation.coverage.title')));
    const coverage = KNOWLEDGE.fields.coverage;
    nodes.push(...(readable(knowledge.coverage)
      ? [...k.fields(coverage, knowledge.coverage, Object.keys(coverage.fields).filter(name => name !== 'diagnostics')),
        ...(Array.isArray(knowledge.coverage.diagnostics)
          ? [k.text('strong', LABEL.diagnostics), list(k, 'data-knowledge-diagnostics', knowledge.coverage.diagnostics.map(item => entryItem(k, k.value('span', coverage.fields.diagnostics.item, item))))]
          : k.fields(coverage, knowledge.coverage, ['diagnostics']))]
      : [k.value('p', coverage, knowledge.coverage)]));
    if (Object.hasOwn(knowledge, 'current_coverage')) {
      const current = KNOWLEDGE.fields.current_coverage;
      nodes.push(k.text('h4', tr => tr.t('investigation.coverage.current')), ...(readable(knowledge.current_coverage)
        ? k.fields(current, knowledge.current_coverage, Object.keys(current.fields)) : [k.value('p', current, knowledge.current_coverage)]));
    }
    nodes.push(k.text('strong', LABEL.unknowns), Array.isArray(knowledge.unknowns)
      ? list(k, 'data-knowledge-unknowns', knowledge.unknowns.map(item => entryItem(k, k.value('span', KNOWLEDGE.fields.unknowns.item, item))))
      : k.value('p', KNOWLEDGE.fields.unknowns, knowledge.unknowns));
    nodes.push(...cappedList(k, knowledge, 'members', tr => tr.t('investigation.members.title'), 'member_count', 'member_count',
      member => memberNode(k, member), tr => tr.t('investigation.members.empty')).filter((node, index, all) => all.indexOf(node) === index));
    nodes.push(...cappedList(k, knowledge, 'support', tr => tr.t('investigation.support.title'), 'support_count', 'support_truncated',
      item => k.value('p', KNOWLEDGE.fields.support.item, item, {'data-knowledge-support': ''})));
    const field = (kind, value, names) => { const node = k.make('article'); node.append(...k.fields(kind, value, names)); return node; };
    if (Object.hasOwn(knowledge, 'assertions')) {
      const kind = KNOWLEDGE.fields.assertions.item;
      nodes.push(...cappedList(k, knowledge, 'assertions', tr => tr.t('investigation.assertions.title'), 'assertion_count', 'assertions_truncated',
        item => field(kind, item, ['assertion_id', 'observation_id', 'subject_kind', 'native_id', 'field', 'state', 'value', 'truncated'])));
    }
    if (Object.hasOwn(knowledge, 'metrics')) {
      const kind = KNOWLEDGE.fields.metrics.item;
      nodes.push(...cappedList(k, knowledge, 'metrics', tr => tr.t('investigation.metrics.title'), 'metric_count', 'metrics_truncated',
        item => field(kind, item, ['metric_id', 'observation_id', 'definition', 'value', 'measured_at'])));
    }
    if (Object.hasOwn(knowledge, 'claims')) {
      const kind = KNOWLEDGE.fields.claims.item;
      nodes.push(...cappedList(k, knowledge, 'claims', tr => tr.t('investigation.claims.title'), 'claim_count', 'claims_truncated', item => {
        const node = k.make('article', {'data-knowledge-claim': id(item?.claim_id) ?? ''});
        node.append(k.shown('h5', investigationDisplayAt(kind, item, ['claim_id'])),
          ...k.fields(kind, item, ['observation_id', 'run_id', 'method_version', 'catalog_id', 'state', 'reason', 'predicate', 'value', 'span_text', 'review_status', 'basis', 'truncated']));
        return node;
      }, tr => tr.t('investigation.claims.empty')));
    }
    return nodes;
  }
  function explanationView(k, data) {
    const nodes = [k.heading('h3', tr => tr.t('investigation.explanation.title')), ...k.fields(RECORD, data, ['explanation_state'])];
    const explanation = RECORD.fields.explanation;
    if (data.explanation_state === 'withheld') nodes.push(k.note(tr => tr.t('investigation.explanation.withheld'), 'withheld'));
    else if (readable(data.explanation)) {
      nodes.push(...k.fields(explanation, data.explanation, ['finding', 'selected_context_members', 'alert_outcome', 'basis']));
    } else if (data.explanation !== null && data.explanation !== undefined) nodes.push(k.value('p', explanation, data.explanation));
    nodes.push(k.value('p', RECORD.fields.uncertainty, data.uncertainty, {'data-monitoring-note': 'uncertainty'}));
    if (Array.isArray(data.gaps) && data.gaps.length) {
      nodes.push(k.text('strong', LABEL.gaps), list(k, 'data-investigation-gaps', data.gaps.map(item => entryItem(k, k.value('span', RECORD.fields.gaps.item, item)))));
    } else nodes.push(k.row('gaps', investigationDisplayAt(RECORD, data, ['gaps'])));
    return nodes;
  }

  // Promotion view ---------------------------------------------------------------------------------------------------------
  function promotionView(k, entry, key, record) {
    const nodes = [k.heading('h3', tr => tr.t('promotion.list.link', {id: record}))];
    if (entry.state !== 'shown') return [...nodes, ...readState(k, entry, 'promotion_id', record, retry(key))];
    const data = entry.data, windowId = id(data?.window_id);
    if (!plain(data)) return [...nodes, k.value('p', D.promotion, data)];
    nodes.push(...k.fields(D.promotion, data, ['promotion_id', 'status', 'recorded_by', 'recorded_at', 'window_id']));
    if (windowId) nodes.push(nav.link(k, `/monitoring/windows/${windowId}`, tr => tr.t('promotion.record.windowLink'), 'window'));
    nodes.push(k.note(tr => tr.t('promotion.record.historyNote'), 'history'), k.note(tr => tr.t('promotion.record.syntheticNote'), 'synthetic'),
      ...k.fields(D.promotion, data, ['item_count']), k.text('h4', tr => tr.t('promotion.record.items')));
    if (!Array.isArray(data.items)) return [...nodes, k.value('p', D.promotion.fields.items, data.items)];
    return [...nodes, ...data.items.map(item => {
      const capture = id(item?.monitoring_observation_id), publication = id(item?.publication_id), node = k.make('article', {'data-promotion-item': capture ?? ''});
      if (capture) node.append(k.keyed(`/monitoring/observations/${capture}`, tr => tr.t('promotion.record.captureLink', {id: capture}), `item-${capture}`));
      node.append(...k.fields(ITEM, item, ['monitoring_observation_id', 'state', 'run_id', 'observation_id', 'publication_id']));
      if (publication) {
        node.append(k.keyed(`/knowledge/publications/${publication}?include_synthetic=yes`, tr => tr.t('promotion.record.publicationLink'), `publication-${publication}`));
      }
      return node;
    })];
  }

  // Rendering --------------------------------------------------------------------------------------------------------------
  const EMPTY = [null];
  function render(missing) {
    if (closed) return;
    const {view, id: record, method} = address, shown = missing || !INVESTIGATION_VIEWS.includes(view) ? new Set() : new Set(LAYOUT[view]);
    for (const [name, panel] of Object.entries(panels)) if (!shown.has(name)) panel.update(EMPTY, () => []);
    if (shown.size) {
      if (view === 'window') {
        const target = windowTarget(record), t = targetState(form, target), [membersRead] = windowRead(record), members = resource(membersRead);
        const [key] = promotionsRead(record), ir3 = own(key), operator = typeof ir3.data?.monitoring_operator === 'boolean' ? ir3.data.monitoring_operator : null;
        panels.window.update([membersRead, members.state, members.data, operator, t.shown === null ? null : t.shown.join(), operator === true ? null : t.selected.join()],
          k => windowView(k, record, members, membersRead, t, operator === true));
        panels.promote.update([target, operator, t.selected.join(), t.removed.join(), t.refusal, t.in_flight, t.uncertain, t.shown === null ? null : t.shown.length === 0],
          k => promoteForm(k, target, t, operator));
        if (listFocus === 'members' && members.state === 'shown') {
          listFocus = null;
          panels.window.node.querySelector('[data-list-heading="members"]')?.focus();
        }
        panels.promotions.update([key, ir3.state, ir3.data, ir3.reason], k => promotionList(k, ir3, key, record));
      }
      if (view === 'alert') {
        const target = alertTarget(method, record), t = targetState(form, target), [key] = investigationsRead(method, record), ir1 = own(key);
        panels.alert.update([key, ir1.state, ir1.data, ir1.reason], k => alertView(k, ir1, key));
        panels.investigate.update([target, t.refusal, t.in_flight, t.uncertain, t.allowed, ir1.state, ir1.state === 'shown' ? ir1.data?.alert?.query : null],
          k => investigateForm(k, target, t, ir1));
        panels.investigations.update([key, ir1.state, ir1.data], k => investigationList(k, ir1, key));
      }
      if (view === 'investigation') {
        const [key] = recordRead(record), ir2 = own(key), data = ir2.state === 'shown' && plain(ir2.data) ? ir2.data : null;
        panels.record.update([key, ir2.state, ir2.data, ir2.reason], k => recordView(k, ir2, key, record));
        panels.original.update([key, data], k => (data === null ? [] : originalView(k, data)));
        panels.knowledge.update([key, data], k => (data === null ? [] : knowledgeView(k, data)));
        panels.explanation.update([key, data], k => (data === null ? [] : explanationView(k, data)));
      }
      if (view === 'alert' || view === 'investigation') {
        const assessment = assessmentOf(), key = assessment && `monitoring-assessment:${assessment.method}:${assessment.id}`, entry = key ? resource(key) : null;
        panels[view === 'alert' ? 'evidence' : 'recordEvidence'].update([key, entry?.state, entry?.data], k => evidenceView(k));
      }
      if (view === 'promotion') {
        const [key] = promotionRead(record), ir4 = own(key);
        panels.promotion.update([key, ir4.state, ir4.data, ir4.reason], k => promotionView(k, ir4, key, record));
      }
    }
    for (const panel of Object.values(panels)) for (const [, synchronize] of panel.controls) synchronize();
    const move = focusNext;
    focusNext = null;
    move?.();
  }

  // Address ----------------------------------------------------------------------------------------------------------------
  /** Apply the address of the shell. The reducer opens the target of a window or alert view and leaves the other; the shared MR5 key
   * of a newly opened window reads again, so that the reducer numbers its read (R1). */
  function route(next, search) {
    address = INVESTIGATION_VIEWS.includes(next.view) ? next : {view: null};
    synthetic = address.view === 'investigation' && syntheticRequested(search);
    const target = openTarget(), reopen = [];
    if (form.open !== target) {
      if (form.open !== null) dispatch({type: 'leave'});
      membersKey = null;
      if (target !== null) {
        dispatch({type: 'open', target});
        if (address.view === 'window') reopen.push(windowRead(address.id)[0]);
      }
    }
    sync();
    return reopen;
  }
  /** The MR5 and MR8 reads that the shown view needs from the screen. */
  function sharedReads() {
    const reads = new Map();
    if (address.view === 'window' && address.id) reads.set(...windowRead(address.id));
    const assessment = assessmentOf();
    if (assessment) reads.set(`monitoring-assessment:${assessment.method}:${assessment.id}`, `/monitoring/assessments/${assessment.method}/${assessment.id}`);
    return reads;
  }

  return Object.freeze({layout, route, sharedReads, started, answered, ended, render,
    relabel() { for (const part of parts) part.relabel(); dispatch({type: 'localeChanged'}); },
    close() {
      closed = true;
      dispatch({type: 'close'});
      for (const entry of entries.values()) entry.view.close();
      entries.clear();
    },
    /** Each value that the screen keeps between two events (AC10): the reducer state, the applied answers and the label functions. */
    get state() {
      return {form, answers: Object.fromEntries([...entries].map(([key, entry]) => [key, {state: entry.state, data: entry.data, reason: entry.reason}])),
        assessments: Object.fromEntries(assessments), labels: [...parts].flatMap(part => part.labels())};
    }});
}
