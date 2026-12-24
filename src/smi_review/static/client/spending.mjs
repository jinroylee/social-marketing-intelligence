/** The S1 screen (S26 AC14, AC18): usage, costs and the one scope selection form. DOM, events and effects only.
 *
 * `entry.mjs` mounts it on `[data-spending]`. The mount names the view in `data-spending-view` (`overview`, `operation`, `task`) and,
 * for `operation` and `task`, the canonical lowercase UUID in `data-operation-id` or `data-task-id`. A missing or malformed ID, or an
 * unknown view, shows `spending.notFound` and sends no read.
 *
 * Reads go through freshness with one key for each open read (AC18): `spending` (SR1), `spending-operations:` + the JSON text of
 * `[scope, cursor]` (one SR2 page), `spending-operation:<id>` (SR3) and `spending-task:<id>` (SR4). The reducer `read` effect (R6) is
 * the only read outside a key. When a revalidation of an SR2 page gives another `next_cursor`, the later pages close and open again
 * in order, up to the count of pages that were open (S26-G30). A withhold clears the content of its view as a whole.
 *
 * Every value shows through `spendingDisplay` as a text node; a code stays only in `data-value`. The scope form shows only the controls
 * that `offers` holds. Focus (G40): after a rebuild the focus goes to the control with the same `data-spending-control`, else to the
 * status element `[data-spending-status]`. The screen has no key handler of its own.
 */
import {UNAVAILABLE} from './freshness.mjs';
import {ERROR} from './registry.mjs';
import {SPENDING_DISPLAY, SPENDING_FIELDS, SPENDING_MAPS, spendingDisplay} from './spending-display.mjs';
import {CHANGED_READ, CONTROLS, controlRow, definitionGone, initialSpending, offers, reduceSpending, spendingEvent, spendingRead} from './spending-form.mjs';

export const VIEWS = Object.freeze(['overview', 'operation', 'task']);
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const ROW_TEXT = Object.freeze({C1: tr => tr.t('spending.form.sending'), C2: tr => tr.t('spending.form.uncertain'),
  C4: tr => tr.t('spending.operatorRequired'), C9: tr => tr.t('spending.form.nothingToConfigure')});
const CONTROL_TEXT = Object.freeze({clearSelection: tr => tr.t('spending.form.clear'), acceptCurrent: tr => tr.t('spending.form.acceptCurrent'),
  submit: tr => tr.t('spending.form.submit'), resend: tr => tr.t('spending.form.resend'), discardUncertain: tr => tr.t('spending.form.discard')});
const TITLE_TEXT = Object.freeze({overview: tr => tr.t('spending.title.overview'), operation: tr => tr.t('spending.title.operation'),
  task: tr => tr.t('spending.title.task')});
const LINK_TEXT = Object.freeze({operation: tr => tr.t('spending.link.operation'), task: tr => tr.t('spending.link.task'),
  taskCosts: tr => tr.t('spending.link.taskCosts')});
const NOT_FOUND_TEXT = Object.freeze({operation: tr => tr.t('spending.notFound'), task: tr => tr.t('spending.task.notFound')});
/** A list of records shows one item for each record; its truncation note uses the sibling count and flag keys. */
const LIST_KEYS = Object.freeze({definitions: ['definition_count', 'definitions_truncated'], other_scopes: ['other_scope_count', 'other_scopes_truncated'],
  entries: ['entry_count', 'entries_truncated'], reconciliations: ['reconciliation_count', 'reconciliations_truncated'],
  meter_recoveries: ['meter_recovery_count', 'meter_recoveries_truncated'], operations: ['operation_count', 'operations_truncated'],
  allowances: ['allowance_count', 'allowances_truncated']});

/** The view and the ID of the mount, or `{view: null}` when the screen must show `spending.notFound` without a read. */
export function readMount(mount) {
  const view = mount.getAttribute('data-spending-view');
  if (view === 'overview') return {view, id: null};
  const id = mount.getAttribute(view === 'operation' ? 'data-operation-id' : 'data-task-id');
  return VIEWS.includes(view) && typeof id === 'string' && UUID.test(id) ? {view, id} : {view: null, id: null};
}

/** The freshness key of one SR2 page; `scope` and `cursor` are null for all scopes and the first page (G31). */
export function operationsKey(scope, cursor) {
  return 'spending-operations:' + JSON.stringify([scope, cursor]);
}

export function mountSpending({document, api, translator, freshness, history, newId = () => globalThis.crypto.randomUUID()}) {
  const mount = document.querySelector('[data-spending]');
  if (!mount) return {close() {}};
  const {view, id} = readMount(mount);
  const tr = translator;
  const make = (tag, attributes = {}, text) => {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const title = make('h1', {'data-spending-title': ''});
  const status = make('p', {'data-spending-status': '', tabindex: '-1', role: 'status', 'aria-live': 'polite'});
  const formRegion = make('section', {'data-spending-form': ''});
  const content = make('div', {'data-spending-content': ''});
  const pagesRegion = make('div', {'data-spending-pages': ''});
  mount.replaceChildren(title, status, formRegion, content, pagesRegion);

  // `announced` keeps the receipt status of the last result for the status text after its read ends F6; a control clears it.
  let closed = false, form = initialSpending(), shownSeq = 0, focusNext = null, announced = null;
  const handles = new Map();
  const views = new Map();
  const main = {state: 'loading', data: undefined};
  /** The open SR2 pages in order and the count of pages that the marketer opened (G30). */
  let pages = [], wanted = 1;

  // Rendering -------------------------------------------------------------------------------------------------------------
  const valueNode = (kind, value, tag = 'span') => {
    const shown = spendingDisplay(kind, value);
    return make(tag, {'data-value': shown.codes.join(' ')}, shown.text(tr));
  };
  const label = key => (Object.hasOwn(SPENDING_FIELDS, key) ? SPENDING_FIELDS[key](tr) : tr.t('spending.value.unknown'));
  const nested = kind => kind.kind === 'record' || kind.kind === 'list' && kind.item.kind === 'record';

  /** One record below its schema kind: a scalar field is a row "label: value"; a record or a list of records is a nested section. */
  function recordNode(kind, value, extra = () => []) {
    const node = make('div', {'data-spending-record': ''});
    if (value === null || typeof value !== 'object' || Array.isArray(value) || value.state === 'unreadable') {
      node.append(valueNode(kind, value));
      return node;
    }
    for (const [key, field] of Object.entries(kind.fields)) {
      if (!Object.hasOwn(value, key)) continue;
      if (nested(field) && value[key] !== null && typeof value[key] === 'object' && value[key].state !== 'unreadable') {
        const section = make('section', {'data-spending-field': key});
        section.append(make('h3', {}, label(key)));
        if (field.kind === 'record') section.append(recordNode(field, value[key], extra));
        else section.append(listNode(key, field, value[key], value, extra));
        node.append(section);
        continue;
      }
      const row = make('div', {'data-spending-field': key});
      row.append(make('span', {}, label(key)), make('span', {}, ': '), valueNode(field, value[key]));
      node.append(row);
    }
    node.append(...extra(value));
    return node;
  }
  function listNode(key, kind, items, holder, extra) {
    const node = make('ul', {'data-spending-list': key});
    if (!Array.isArray(items)) return valueNode(kind, items);
    if (!items.length) node.append(make('li', {}, key === 'operations' ? tr.t('spending.operations.empty') : tr.t('spending.list.empty')));
    for (const item of items) {
      const li = make('li');
      li.append(recordNode(kind.item, item, extra));
      node.append(li);
    }
    const [countKey, flagKey] = LIST_KEYS[key] ?? [];
    if (flagKey && holder[flagKey] === true) {
      node.append(make('li', {'data-spending-truncated': ''}, tr.t('spending.list.truncated', {shown: items.length, count: holder[countKey]})));
    }
    return node;
  }
  const link = (href, text) => make('a', {href}, text(tr));
  /** The links of an operation summary and of an operation: the cost detail, the task and the task costs. */
  function links(value) {
    const out = [];
    if (typeof value.operation_id === 'string' && UUID.test(value.operation_id) && view !== 'operation') {
      out.push(link(`/costs/${value.operation_id}`, LINK_TEXT.operation));
    }
    if (typeof value.task_id === 'string' && UUID.test(value.task_id) && Object.hasOwn(value, 'operation_id')) {
      out.push(link(`/tasks/${value.task_id}`, LINK_TEXT.task));
      if (view !== 'task') out.push(link(`/tasks/${value.task_id}/costs`, LINK_TEXT.taskCosts));
    }
    return out;
  }

  function stateText(entry, notFound) {
    if (entry.state === 'missing') return notFound(tr);
    if (entry.state === 'loading') return tr.t('spending.loading');
    if (entry.state === 'failed') return tr.t('spending.readFailed');
    return tr.t('spending.withheld');
  }
  function renderContent() {
    content.replaceChildren();
    if (view === null) { content.append(make('p', {'data-spending-state': 'missing'}, tr.t('spending.notFound'))); return; }
    const root = {overview: SPENDING_DISPLAY.overview, operation: SPENDING_DISPLAY.operation, task: SPENDING_DISPLAY.task}[view];
    const notFound = NOT_FOUND_TEXT[view === 'task' ? 'task' : 'operation'];
    if (main.state !== 'shown') { content.append(make('p', {'data-spending-state': main.state}, stateText(main, notFound))); return; }
    const data = main.data;
    if (view === 'operation') {
      if (data.task_wait !== null && typeof data.task_wait === 'object') content.append(make('p', {'data-spending-wait': ''}, tr.t('spending.wait.note')));
      content.append(make('p', {'data-spending-trusted': ''}, tr.t('spending.trusted.note')));
      content.append(...links(data));
    }
    if (view === 'task' && typeof data.task_id === 'string' && UUID.test(data.task_id)) {
      const lineage = make('a', {href: `?lineage=${data.task_id}`, 'data-spending-lineage': ''}, tr.t('spending.link.lineage'));
      lineage.addEventListener('click', event => {
        event.preventDefault?.();
        history.pushState(null, '', `?lineage=${data.task_id}`);
      });
      content.append(lineage);
    }
    content.append(recordNode(root, data, value => (Object.hasOwn(value, 'operation_id') ? links(value) : [])));
  }
  function renderPages() {
    pagesRegion.replaceChildren();
    if (view !== 'overview') return;
    pagesRegion.append(make('h2', {}, tr.t('spending.section.operations')));
    for (const page of pages) {
      if (page.state !== 'shown') { pagesRegion.append(make('p', {'data-spending-state': page.state}, stateText(page, NOT_FOUND_TEXT.operation))); continue; }
      pagesRegion.append(listNode('operations', SPENDING_DISPLAY.operations.fields.operations, page.data.operations, {}, value => links(value)));
    }
    const last = pages.at(-1);
    if (last?.state === 'shown' && typeof last.data.next_cursor === 'string') {
      const more = make('button', {type: 'button', 'data-spending-control': 'loadMore'}, tr.t('spending.loadMore'));
      more.addEventListener('click', () => { wanted = pages.length + 1; openPage(last.data.next_cursor); });
      pagesRegion.append(more);
    }
  }

  function statusText() {
    const row = controlRow(form);
    if (row === 'C3') return form.failed ? tr.t('spending.readFailed') : tr.t('spending.loading');
    if (form.receipt !== null) return spendingDisplay(SPENDING_DISPLAY.receipt.fields.status, form.receipt.status).text(tr);
    if (Object.hasOwn(ROW_TEXT, row)) {
      const changed = row === 'C2' && form.conflict !== null ? ` ${tr.t('spending.form.digestChanged')}` : '';
      return ROW_TEXT[row](tr) + changed;
    }
    if (form.conflict !== null) {
      return form.conflict.reason === CHANGED_READ ? tr.t('spending.form.digestChanged')
        : spendingDisplay(SPENDING_DISPLAY.error.fields.reason, form.conflict.reason).text(tr);
    }
    if (form.refusal !== null) {
      if (form.refusal.reason !== null && Object.hasOwn(SPENDING_MAPS.reason, form.refusal.reason)) return SPENDING_MAPS.reason[form.refusal.reason](tr);
      return form.refusal.code === ERROR.CSRF_REQUIRED ? tr.t('spending.form.reloadRequired') : tr.t('spending.form.requestRefused');
    }
    if (definitionGone(form)) return tr.t('spending.form.definitionGone');
    return announced === null ? '' : spendingDisplay(SPENDING_DISPLAY.receipt.fields.status, announced).text(tr);
  }
  function renderForm() {
    formRegion.replaceChildren();
    if (view !== 'overview') return;
    formRegion.append(make('h2', {}, tr.t('spending.section.form')));
    const on = offers(form);
    if (on.select) {
      const choice = make('select', {'data-spending-control': 'select', 'aria-label': tr.t('spending.form.choice')});
      choice.append(make('option', {value: ''}, tr.t('spending.form.choose')));
      for (const row of form.stored.definitions.filter(item => item.can_configure)) {
        const option = make('option', {value: row.definition}, row.definition);
        if (form.selected?.definition === row.definition) option.setAttribute('selected', '');
        choice.append(option);
      }
      choice.addEventListener('change', () => {
        if (choice.value) dispatch({type: 'select', definition: choice.value});
        else dispatch({type: 'clearSelection'});
      });
      formRegion.append(choice);
    }
    const shown = form.selected === null ? undefined : main.data?.definitions?.find?.(row => row?.definition === form.selected.definition);
    if (shown !== undefined) {
      const documentNode = make('div', {'data-spending-document': ''});
      documentNode.append(make('h3', {}, tr.t('spending.form.document')));
      const {allowance: _allowance, ...definition} = shown;
      documentNode.append(recordNode(SPENDING_DISPLAY.overview.fields.definitions.item, definition));
      formRegion.append(documentNode);
    }
    for (const name of Object.keys(CONTROL_TEXT)) {
      if (!on[name]) continue;
      const button = make('button', {type: 'button', 'data-spending-control': name}, CONTROL_TEXT[name](tr));
      button.addEventListener('click', () => dispatch(name === 'submit' ? {type: name, requestId: newId()} : {type: name}));
      formRegion.append(button);
    }
  }
  function render() {
    if (closed) return;
    const active = document.activeElement;
    const focused = active?.getAttribute?.('data-spending-control') ?? null;
    title.textContent = TITLE_TEXT[view ?? 'operation'](tr);
    status.textContent = view === 'overview' ? statusText() : '';
    renderForm();
    renderContent();
    renderPages();
    if (focusNext !== null || focused !== null) {
      const wantedControl = focusNext ?? focused;
      const target = mount.querySelector(`[data-spending-control="${wantedControl}"]`) ?? status;
      target.focus?.();
    }
    focusNext = null;
  }

  // The reducer and its effects --------------------------------------------------------------------------------------------
  function dispatch(event) {
    const step = reduceSpending(form, event);
    if (step.state === form && !step.effects.length) return;
    if (CONTROLS.includes(event.type)) announced = null;
    if (step.state.receipt !== null && step.state.receipt !== form.receipt) announced = step.state.receipt.status;
    form = step.state;
    for (const effect of step.effects) EFFECTS[effect.kind](effect);
    render();
  }
  /** An SR1 answer for read number `seq`: the reducer event, and the shown overview when it is not older than the shown one. */
  function answer(seq, response) {
    if (response.kind === 'read') {
      dispatch({type: 'loaded', seq, read: spendingRead(response.data)});
      if (seq >= shownSeq) { shownSeq = seq; Object.assign(main, {state: 'shown', data: response.data}); }
    } else dispatch({type: 'readFailed', seq});
  }
  const EFFECTS = {
    command({requestId, body}) {
      if (!handles.has(requestId)) handles.set(requestId, api.command('/spending/scopes', {requestId, payload: body.payload}));
      api.request(handles.get(requestId)).then(response => {
        if (closed) return;
        const event = spendingEvent(response);
        if (event.type !== 'uncertain') handles.delete(requestId);
        dispatch({...event, requestId});
      });
    },
    read({seq}) {
      api.read('/spending').then(response => { if (!closed) { answer(seq, response); render(); } });
    },
  };

  // Freshness views --------------------------------------------------------------------------------------------------------
  function open(key, path, entry, {onRead, onShow} = {}) {
    const current = () => !closed && views.get(key)?.entry === entry;
    const handle = freshness.open({key,
      async read({signal}) { return onRead ? onRead(signal) : api.read(path, {signal}); },
      show(data) {
        if (!current()) return;
        if (onShow) onShow(data); else Object.assign(entry, {state: 'shown', data});
        render();
      },
      withhold({reason, error}) {
        if (!current()) return;
        const state = reason !== UNAVAILABLE ? 'withheld' : error === undefined ? 'loading' : error === ERROR.NOT_FOUND ? 'missing' : 'failed';
        Object.assign(entry, {state, data: undefined});
        render();
      }});
    views.set(key, {handle, entry});
    handle.refresh('explicit');
  }
  function openPage(cursor) {
    const entry = {state: 'loading', data: undefined, cursor};
    pages = [...pages, entry];
    const key = operationsKey(null, cursor);
    open(key, `/spending/operations${cursor === null ? '' : `?cursor=${encodeURIComponent(cursor)}`}`, entry, {onShow(data) {
      const index = pages.indexOf(entry);
      Object.assign(entry, {state: 'shown', data});
      const next = pages[index + 1];
      if (next !== undefined && next.cursor !== data.next_cursor) {
        for (const later of pages.slice(index + 1)) closeView(operationsKey(null, later.cursor));
        pages = pages.slice(0, index + 1);
      }
      if (pages.length < wanted && index === pages.length - 1 && typeof data.next_cursor === 'string') openPage(data.next_cursor);
    }});
    render();
  }
  function closeView(key) {
    views.get(key)?.handle.close();
    views.delete(key);
  }

  if (view === 'overview') {
    let seq = 0;
    open('spending', '/spending', main, {
      async onRead(signal) {
        dispatch({type: 'readStarted'});
        seq = form.next_seq;
        const response = await api.read('/spending', {signal});
        if (!closed) answer(seq, response);
        return response;
      },
      onShow(data) { if (seq >= shownSeq) { shownSeq = seq; Object.assign(main, {state: 'shown', data}); } },
    });
    openPage(null);
  } else if (view === 'operation') open(`spending-operation:${id}`, `/spending/operations/${id}`, main);
  else if (view === 'task') open(`spending-task:${id}`, `/spending/tasks/${id}`, main);
  else main.state = 'missing';
  render();

  const unsubscribe = translator.subscribe?.(() => { dispatch({type: 'localeChanged'}); render(); });
  return {
    close() {
      if (closed) return;
      closed = true;
      unsubscribe?.();
      for (const key of [...views.keys()]) closeView(key);
    },
  };
}
