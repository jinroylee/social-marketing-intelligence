/** The P1 screen (S30 AC14, AC18, AC19): measurement plans, decision notes and review packets. DOM, events and effects only.
 *
 * `entry.mjs` mounts it on `[data-learning]`. The mount names the view in `data-learning-view` (`campaign`, `packet`, `index`) and,
 * for `campaign` and `packet`, the ID in `data-campaign-id` or `data-packet-id`. An ID that is not a canonical lowercase UUID, or an
 * unknown view, shows `learning.notFound` and sends no read.
 *
 * A link between the three views (`data-learning-link`) changes the address through the shared history and does not load the page, so
 * the reducer state of each campaign (`reduceLearning` of `learning-form.mjs`) stays across the views and Back until a page load
 * (S30-G43). `route()` reads the address again; Back gives a `popstate`.
 *
 * Reads go through freshness with one key for each open read (AC19): `learning-campaign:<id>` (LR1), `learning-plans:<id>:<cursor>`
 * (LR2), `learning-notes:<id>:<cursor>` (LR3), `learning-packets:` + the JSON text of `[campaign, cursor]` (LR4),
 * `learning-packet:<id>` (LR5) and `learning-campaigns:<cursor>` (the campaign list of the index). The cursor of a first page is the
 * empty text. The R4 reads of a receipt are the only reads outside a key: the LR1 read with the read number of the reducer, and the
 * first page of the list, after the later pages of that list close. A withhold clears the values of its view only.
 *
 * Every value shows through `learningDisplay` or `planFact` as a text node; a code stays only in `data-value`. A form shows only the
 * controls that `offers` gives. Field elements are not built again for an edit, so the caret and an open IME composition stay; each
 * other change builds the regions again and puts the focus back with `focusTarget` (AC18).
 */
import {catalogMap} from './catalogs.mjs';
import {UNAVAILABLE} from './freshness.mjs';
import {ERROR} from './registry.mjs';
import {LEARNING_DISPLAY, LEARNING_FIELDS, learningDisplay, planFact, reasonText} from './learning-display.mjs';
import {BOUNDS, PLAN_TEXT_FIELDS, UNTOUCHED_GAPS, briefChanged, exportForms, focusTarget, formState, initialLearning, learningEvent, noteProblems,
  offers, planBase, planProblems, reduceLearning, shortlistGone} from './learning-form.mjs';

export const VIEWS = Object.freeze(['campaign', 'packet', 'index']);
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const D = LEARNING_DISPLAY;
const PLAN = D.plan.fields, NOTE = D.note.fields, SUMMARY = D.packetSummary.fields, ROW = D.campaignRow.fields;
/** The client copy of the server addresses of `views.LEARNING_ADDRESSES`, for a change of view without a page load. */
const ADDRESSES = Object.freeze([[/^\/learning$/, 'index'], [/^\/learning\/packets\/([^/]+)$/, 'packet'], [/^\/campaigns\/([^/]+)\/planning$/, 'campaign']]);
const LIST_PATH = Object.freeze({plans: id => `/learning/campaigns/${id}/plans`, notes: id => `/learning/campaigns/${id}/notes`});
const STATE_TEXT = Object.freeze({missing: tr => tr.t('learning.notFound'), loading: tr => tr.t('learning.loading'),
  failed: tr => tr.t('learning.readFailed'), withheld: tr => tr.t('learning.withheld')});
/** The label of each plan field (`learning.plan.field.<name>`). */
const PLAN_FIELD_TEXT = catalogMap('learning.plan.field.');
const TITLE_TEXT = Object.freeze({campaign: tr => tr.t('learning.title'), packet: tr => tr.t('learning.packet.title'),
  index: tr => tr.t('learning.index.title')});
const SECTION_TEXT = Object.freeze({campaignPackets: tr => tr.t('learning.packets.heading'), workspacePackets: tr => tr.t('learning.index.packets'),
  noPackets: tr => tr.t('learning.packets.empty')});
const OPTIONAL = new Set(PLAN_TEXT_FIELDS.slice(2));

/** The view and the ID of an address or of the mount, or `{view: null}` when the screen must show `learning.notFound` without a read. */
export function readAddress(view, id) {
  if (view === 'index') return {view, id: null};
  return VIEWS.includes(view) && typeof id === 'string' && UUID.test(id) ? {view, id} : {view: null, id: null};
}

/** The view of a path that a `data-learning-link` names; a path outside the three addresses gives null. */
export function pathView(path) {
  for (const [pattern, view] of ADDRESSES) {
    const match = pattern.exec(path);
    if (match) return readAddress(view, match[1] ?? null);
  }
  return null;
}

/** The freshness key of one list page; `cursor` is null for the first page. */
export function pageKey(list, owner, cursor) {
  if (list === 'packets') return 'learning-packets:' + JSON.stringify([owner, cursor]);
  if (list === 'campaigns') return `learning-campaigns:${cursor ?? ''}`;
  return `learning-${list}:${owner ?? ''}:${cursor ?? ''}`;
}

export function mountLearning({document, api, translator, freshness, history, location = globalThis.location, window = globalThis,
  newId = () => globalThis.crypto.randomUUID()}) {
  const mount = document.querySelector('[data-learning]');
  if (!mount) return {close() {}};
  const tr = translator;
  const make = (tag, attributes = {}, text) => {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const status = make('p', {'data-learning-status': '', tabindex: '-1', role: 'status', 'aria-live': 'polite'});
  const header = make('div', {'data-learning-header': ''});
  const content = make('div', {'data-learning-content': ''});
  mount.replaceChildren(header, status, content);

  let closed = false, view = null, id = null;
  /** The reducer state of each campaign (S30-G43), the command handle of each request ID, the open freshness views. */
  const states = new Map();
  const handles = new Map();
  const views = new Map();
  /** The read entries of the open view: `main` (LR1, LR5) and the pages of each list. */
  let main = {state: 'loading', data: undefined}, lists = {};
  /** The receipt status of the last answer of each form, for the status text after its reads end F6. */
  const announced = new Map();
  /** The form whose command answer came last: the status region speaks its status line (P05). */
  let spoken = null;
  const fields = new Map();

  const state = () => states.get(id);
  const valueNode = (kind, value, tag = 'span') => {
    const shown = learningDisplay(kind, value);
    return make(tag, {'data-value': shown.codes.join(' ')}, shown.text(tr));
  };
  const timeNode = value => {
    const node = valueNode(PLAN.recorded_at, value, 'time');
    if (typeof value === 'string') node.setAttribute('datetime', value);
    return node;
  };
  const row = (label, value) => {
    const node = make('div', {'data-learning-fact': ''});
    const detail = make('dd');
    detail.append(value);
    node.append(make('dt', {}, label), detail);
    return node;
  };
  const link = (href, text, internal = false) => {
    const node = make('a', {href, ...(internal ? {'data-learning-link': ''} : {})}, text);
    if (internal) node.addEventListener('click', event => { event.preventDefault?.(); go(href); });
    return node;
  };
  const shortlistHref = shortlist => `/?view=shortlist&campaign=${id}&shortlist=${shortlist}`;
  const readable = value => typeof value === 'string' && UUID.test(value);

  // Lists ------------------------------------------------------------------------------------------------------------------
  /** One list: its pages in order, the count of pages that the marketer opened, and the key and path of a page. */
  function openList(name, owner, path) {
    lists[name] = {owner, path, pages: [], wanted: 1};
    openPage(name, null);
  }
  function openPage(name, cursor) {
    const list = lists[name];
    const entry = {state: 'loading', data: undefined, cursor};
    list.pages = [...list.pages, entry];
    const separator = list.path.includes('?') ? '&' : '?';
    open(pageKey(name, list.owner, cursor), cursor === null ? list.path : `${list.path}${separator}cursor=${encodeURIComponent(cursor)}`, entry, {onShow(data) {
      const index = list.pages.indexOf(entry);
      Object.assign(entry, {state: 'shown', data});
      const next = list.pages[index + 1];
      if (next !== undefined && next.cursor !== data.next_cursor) dropPages(name, index + 1);
      if (list.pages.length < list.wanted && index === list.pages.length - 1 && typeof data.next_cursor === 'string') openPage(name, data.next_cursor);
    }});
  }
  function dropPages(name, from) {
    const list = lists[name];
    for (const later of list.pages.slice(from)) closeView(pageKey(name, list.owner, later.cursor));
    list.pages = list.pages.slice(0, from);
  }
  function moreControl(name) {
    const list = lists[name];
    const last = list?.pages.at(-1);
    if (last?.state !== 'shown' || typeof last.data?.next_cursor !== 'string') return [];
    const more = make('button', {type: 'button', 'data-learning-control': `more-${name}`}, tr.t('learning.more'));
    more.addEventListener('click', () => { list.wanted = list.pages.length + 1; openPage(name, last.data.next_cursor); render(); });
    return [more];
  }
  /** The items of the shown pages of a list, and the state text of each page that is not shown. The note history is governed: when
   * the lease of one of its pages ends or a page is withheld, the history shows no note of any page (E123, R9). */
  function listItems(name, key) {
    const pages = lists[name]?.pages ?? [];
    if (name === 'notes' && pages.some(page => page.state === 'withheld')) return {items: [], states: ['withheld']};
    return {items: pages.flatMap(page => (page.state === 'shown' && Array.isArray(page.data?.[key]) ? page.data[key] : [])),
      states: pages.filter(page => page.state !== 'shown').map(page => page.state)};
  }
  const stateNodes = states => states.map(name => make('p', {'data-learning-state': name}, STATE_TEXT[name](tr)));

  // The campaign view ------------------------------------------------------------------------------------------------------
  const newest = rows => rows.reduce((best, item) => (best === null || (Number.isSafeInteger(item.version) && item.version > best.version) ? item : best), null);
  const shortlistRows = () => (Array.isArray(main.data?.shortlists) ? main.data.shortlists.filter(item => item && readable(item.shortlist_id)) : []);
  const defaultGaps = () => [tr.t('learning.plan.defaultGap.access'), tr.t('learning.plan.defaultGap.baseline')];
  /** The plan form values before an edit (P21-P23): the newest LR2 plan of the current brief, else the brief objective and products. */
  function planShown() {
    const brief = main.data?.brief;
    const plans = listItems('plans', 'plans').items.filter(item => item?.brief_id === brief?.brief_id);
    const relevant = shortlistRows().filter(item => item.brief_id === brief?.brief_id);
    const base = plans.length ? planBase(plans[0]) : {...planBase(null), objective: typeof brief?.objective === 'string' ? brief.objective : '',
      products: Array.isArray(brief?.product_ids) ? brief.product_ids.filter(value => typeof value === 'string').join(', ') : ''};
    if (!plans.length || !relevant.some(item => item.shortlist_id === base.shortlist_id)) base.shortlist_id = newest(relevant)?.shortlist_id ?? null;
    return base;
  }
  function noteShown() {
    const f = formState(state(), 'note');
    return {shortlist_id: f.chosen_shortlist ?? newest(shortlistRows())?.shortlist_id ?? null, text: ''};
  }
  /** E172: the current brief document cannot be read: the brief, its `objective` or its `product_ids` is the marker. */
  const briefUnreadable = brief => [brief, brief?.objective, brief?.product_ids].some(value => value?.state === 'unreadable');
  const shown = form => {
    const f = formState(state(), form);
    if (f.draft !== null) return f.draft;
    return form === 'plan' ? planShown() : noteShown();
  };
  const edit = (form, field, value) => dispatch({type: 'edit', form, field, value, base: shown(form)}, form);

  function problemText(field, problem) {
    if (problem.kind === 'blank') return tr.t('learning.form.required');
    if (problem.kind === 'duplicate') return tr.t('learning.form.duplicate');
    const many = (field === 'products' && problem.limit === BOUNDS.products) || (field === 'gaps' && problem.limit === BOUNDS.gaps);
    const counts = {count: problem.count, limit: problem.limit};
    return many ? tr.t('learning.form.tooMany', counts) : tr.t('learning.form.tooLong', counts);
  }
  function field(form, name, label, element) {
    const node = make('label', {'data-learning-field': `${form}.${name}`});
    const problem = make('span', {'data-learning-problem': `${form}.${name}`});
    node.append(make('span', {}, label), element, problem);
    fields.set(`${form}.${name}`, problem);
    return node;
  }
  function textArea(form, name, value, attributes = {}) {
    const node = make('textarea', {'data-learning-control': `${form}.${name}`, rows: '2', ...attributes});
    node.value = value;
    node.addEventListener('input', () => edit(form, name, node.value));
    return node;
  }
  function select(form, rows, selected) {
    const node = make('select', {'data-learning-control': `${form}.shortlist`});
    for (const item of rows) {
      const statusText = learningDisplay(D.campaign.fields.shortlists.item.fields.status, item.status).text(tr);
      const option = make('option', {value: item.shortlist_id}, tr.t('learning.plan.shortlistOption', {version: item.version, status: statusText}));
      if (item.shortlist_id === selected) option.setAttribute('selected', '');
      node.append(option);
    }
    node.value = selected ?? '';
    node.addEventListener('change', () => edit(form, 'shortlist_id', node.value));
    return node;
  }
  /** The parts of a form that change with an edit: the field problems, the notes, the form status and the controls. */
  function formMeta(form) {
    const node = make('div', {'data-learning-meta': form});
    const s = state(), f = formState(s, form), on = offers(s, form);
    if (form === 'plan' || form === 'note') {
      const draft = shown(form);
      const found = form === 'plan' ? planProblems(draft, draft.gaps === UNTOUCHED_GAPS ? defaultGaps() : undefined) : noteProblems(draft);
      // Before the first edit only a bound problem of the prefilled stored values shows (E174), not a field that is still empty.
      const problems = f.draft !== null ? found : Object.fromEntries(Object.entries(found).filter(([, problem]) => problem.kind === 'tooLong'));
      for (const [key, target] of fields) {
        if (!key.startsWith(`${form}.`)) continue;
        const name = key.slice(form.length + 1), problem = problems[name === 'shortlist' ? 'shortlist_id' : name];
        target.textContent = problem ? problemText(name, problem) : '';
      }
      if (form === 'plan' && briefChanged(s)) node.append(make('p', {'data-learning-note': 'briefChanged'}, tr.t('learning.plan.briefChanged')));
      if (shortlistGone(s, form)) node.append(make('p', {'data-learning-note': 'shortlistGone'}, tr.t('learning.form.shortlistGone')));
    }
    const line = formStatus(form, f);
    if (line) node.append(make('p', {'data-learning-form-status': form}, line));
    const labels = {submit: submitText(form), confirmExport: confirmText(form), resend: tr.t('learning.resend'), discard: tr.t('learning.discard')};
    for (const name of ['submit', 'confirmExport', 'resend', 'discard']) {
      if (!on[name]) continue;
      const button = make('button', {type: 'button', 'data-learning-control': `${form}.${name}`}, labels[name]);
      button.addEventListener('click', () => {
        const event = {type: name, form};
        if (name === 'submit') Object.assign(event, {requestId: newId(), defaultGaps: defaultGaps()});
        dispatch(event, form);
      });
      node.append(button);
    }
    return node;
  }
  function formStatus(form, f) {
    if (f.in_flight !== null) return tr.t('learning.sending');
    if (f.uncertain !== null) return tr.t('learning.uncertain');
    if (f.refusal !== null) return f.refusal.reason === null ? tr.t('learning.refusedTitle') : reasonText(f.refusal.reason)(tr);
    const receipt = announced.get(form);
    return receipt === undefined ? '' : learningDisplay(D.receipt.fields.status, receipt).text(tr);
  }
  const exportRow = form => shortlistRows().find(item => `export:${item.shortlist_id}` === form);
  function submitText(form) {
    if (form === 'plan') return tr.t('learning.plan.submit');
    if (form === 'note') return tr.t('learning.note.submit');
    return tr.t('learning.export.submit', {version: exportRow(form)?.version ?? ''});
  }
  const confirmText = form => tr.t('learning.export.confirm', {count: exportRow(form)?.packet_count ?? ''});

  function planForm() {
    const s = state(), on = offers(s, 'plan');
    if (!on.edit && briefUnreadable(main.data?.brief)) {
      const panel = make('section', {'data-learning-panel': 'briefUnreadable'});
      panel.append(make('h2', {}, tr.t('learning.plan.heading')), make('p', {'data-learning-note': 'briefUnreadable'}, tr.t('learning.plan.briefUnreadable')));
      return panel;
    }
    if (!on.edit) {
      const panel = make('section', {'data-learning-panel': 'needShortlist'});
      panel.append(make('h2', {}, tr.t('learning.plan.needShortlist')), make('p', {}, tr.t('learning.plan.needShortlistBody')));
      return panel;
    }
    const draft = shown('plan'), brief = main.data?.brief;
    const node = make('section', {'data-learning-form': 'plan'});
    node.append(make('h2', {'data-learning-form-heading': 'plan', tabindex: '-1'}, tr.t('learning.plan.heading')));
    const relevant = shortlistRows().filter(item => item.brief_id === (s.forms.plan.draft?.brief_id ?? brief?.brief_id));
    node.append(field('plan', 'shortlist', tr.t('learning.plan.shortlist'), select('plan', relevant, draft.shortlist_id)));
    for (const name of PLAN_TEXT_FIELDS) {
      const attributes = OPTIONAL.has(name) ? {placeholder: tr.t('learning.plan.unknownPlaceholder')} : {required: ''};
      node.append(field('plan', name, PLAN_FIELD_TEXT[name](tr), textArea('plan', name, draft[name], attributes)));
    }
    const products = make('input', {'data-learning-control': 'plan.products'});
    products.value = draft.products;
    products.addEventListener('input', () => edit('plan', 'products', products.value));
    node.append(field('plan', 'products', tr.t('learning.plan.products'), products));
    const gaps = textArea('plan', 'gaps', draft.gaps === UNTOUCHED_GAPS ? defaultGaps().join('\n') : draft.gaps, {rows: '3', required: ''});
    node.append(field('plan', 'gaps', tr.t('learning.plan.gapsInput'), gaps), make('p', {}, tr.t('learning.plan.humanProposals')), formMeta('plan'));
    return node;
  }
  function noteForm() {
    const s = state();
    if (!offers(s, 'note').edit) return null;
    const draft = shown('note');
    const node = make('section', {'data-learning-form': 'note'});
    node.append(make('h2', {'data-learning-form-heading': 'note', tabindex: '-1'}, tr.t('learning.note.heading')));
    node.append(field('note', 'shortlist', tr.t('learning.note.shortlist'), select('note', shortlistRows(), draft.shortlist_id)));
    if (main.data?.shortlists_truncated === true) {
      node.append(make('p', {'data-learning-note': 'moreShortlists'}, tr.t('learning.form.moreShortlists', {count: main.data.shortlist_count})));
    }
    node.append(field('note', 'text', tr.t('learning.note.text'), textArea('note', 'text', draft.text, {rows: '3', required: ''})));
    node.append(make('p', {}, tr.t('learning.note.humanInput')), formMeta('note'));
    return node;
  }
  function contextSection() {
    const data = main.data, node = make('section', {'data-learning-campaign': ''});
    node.append(make('h2', {}, tr.t('learning.campaign.heading')));
    const version = learningDisplay(D.campaign.fields.brief.fields.version, data.brief?.version).text(tr);
    node.append(make('p', {'data-learning-brief': ''}, tr.t('learning.campaign.brief', {version})));
    node.append(make('h3', {}, tr.t('learning.campaign.shortlists')));
    const rows = shortlistRows();
    if (!rows.length) node.append(make('p', {}, tr.t('learning.campaign.noShortlists')));
    const packets = listItems('packets', 'packets').items;
    const forms = exportForms(state());
    const list = make('ul', {'data-learning-shortlists': ''});
    for (const item of rows) {
      const li = make('li', {'data-learning-shortlist': item.shortlist_id});
      const statusText = learningDisplay(D.campaign.fields.shortlists.item.fields.status, item.status).text(tr);
      li.append(link(shortlistHref(item.shortlist_id), tr.t('learning.plan.shortlistOption', {version: item.version, status: statusText})));
      const facts = make('dl');
      for (const key of ['source_mode', 'selected_count']) facts.append(row(learningLabel(key), valueNode(D.campaign.fields.shortlists.item.fields[key], item[key])));
      li.append(facts);
      const form = `export:${item.shortlist_id}`;
      if (forms.includes(form)) li.append(exportControl(form, item, packets));
      list.append(li);
    }
    // An export form whose shortlist left LR1 while its command is in flight or not known stays until its answer (R11).
    for (const form of forms.filter(name => !rows.some(item => `export:${item.shortlist_id}` === name))) {
      const li = make('li');
      li.append(exportControl(form, null, packets));
      list.append(li);
    }
    node.append(list);
    if (data.shortlists_truncated === true) node.append(make('p', {}, tr.t('learning.campaign.shortlistsTruncated', {count: data.shortlist_count})));
    return node;
  }
  function exportControl(form, item, packets) {
    const node = make('div', {'data-learning-form': form});
    node.append(make('h4', {'data-learning-form-heading': form, tabindex: '-1'}, tr.t('learning.export.heading')));
    if (item !== null && item.packet_count !== 0) {
      node.append(make('p', {'data-learning-packet-count': ''}, tr.t('learning.export.count', {count: learningDisplay(D.campaign.fields.shortlists.item.fields.packet_count, item.packet_count).text(tr)})));
      const own = packets.filter(packet => packet?.result_id === item.shortlist_id);
      if (own.length) node.append(packetList(own));
    }
    node.append(formMeta(form));
    return node;
  }
  const learningLabel = key => (Object.hasOwn(LEARNING_FIELDS, key) ? LEARNING_FIELDS[key](tr) : tr.t('learning.value.unknown'));
  function planHistory() {
    const node = make('section', {'data-learning-history': 'plans'});
    node.append(make('h2', {}, tr.t('learning.plan.history')));
    const {items, states: pending} = listItems('plans', 'plans');
    for (const plan of items) node.append(planItem(plan));
    node.append(...stateNodes(pending));
    if (!items.length && !pending.length) node.append(make('p', {}, tr.t('learning.plan.empty')));
    node.append(...moreControl('plans'));
    return node;
  }
  function attribution(item) {
    const node = make('small', {'data-learning-attribution': ''});
    node.append(valueNode(PLAN.recorded_by, item.recorded_by), make('span', {}, ' · '), timeNode(item.recorded_at));
    return node;
  }
  function planItem(plan) {
    const node = make('article', {'data-learning-plan': readable(plan.plan_id) ? plan.plan_id : ''});
    const version = learningDisplay(PLAN.version, plan.version).text(tr);
    node.append(make('h3', {}, `${tr.t('learning.plan.item', {version})} · ${tr.t('learning.plan.proposed')}`), attribution(plan));
    node.append(make('p', {'data-learning-outcomes': '', 'data-value': `${plan.outcome_access ?? ''}`}, tr.t('learning.plan.noOutcomes')));
    const facts = make('dl', {'data-learning-facts': ''});
    const document_ = plan.document !== null && typeof plan.document === 'object' && !Array.isArray(plan.document) ? plan.document : null;
    for (const name of PLAN_TEXT_FIELDS) {
      const value = document_ === null ? plan.document : document_[name];
      const shownValue = planFact(value);
      facts.append(row(PLAN_FIELD_TEXT[name](tr), make('span', {'data-value': shownValue.codes.join(' ')}, shownValue.text(tr))));
    }
    facts.append(row(tr.t('learning.plan.field.product_ids'), valueNode(PLAN.document.fields.product_ids, document_?.product_ids ?? plan.document)));
    node.append(facts, make('h4', {}, tr.t('learning.plan.gaps')));
    const gaps = make('ul', {'data-learning-gaps': ''});
    if (Array.isArray(document_?.gaps)) for (const gap of document_.gaps) gaps.append(valueNode(PLAN.document.fields.gaps.item, gap, 'li'));
    else gaps.append(valueNode(PLAN.document.fields.gaps, document_?.gaps ?? plan.document, 'li'));
    node.append(gaps);
    const pinned = make('p');
    if (readable(plan.shortlist_id)) pinned.append(link(shortlistHref(plan.shortlist_id), tr.t('learning.plan.pinnedShortlist')), make('span', {}, ' · '));
    pinned.append(make('span', {}, tr.t('learning.plan.brief', {brief: learningDisplay(PLAN.brief_id, plan.brief_id).text(tr)})));
    node.append(pinned);
    return node;
  }
  function noteHistory() {
    const node = make('section', {'data-learning-history': 'notes'});
    node.append(make('h2', {}, tr.t('learning.note.history')));
    const {items, states: pending} = listItems('notes', 'notes');
    for (const note of items) node.append(noteItem(note));
    node.append(...stateNodes(pending));
    if (!items.length && !pending.length) node.append(make('p', {}, tr.t('learning.note.empty')));
    node.append(...moreControl('notes'));
    return node;
  }
  function noteItem(note) {
    const node = make('article', {'data-learning-note-item': readable(note.note_id) ? note.note_id : ''});
    const version = learningDisplay(NOTE.version, note.version).text(tr);
    node.append(make('h3', {}, `${tr.t('learning.note.item', {version})} · ${tr.t('learning.note.humanSupplied')}`), attribution(note));
    if (note.support_state === 'available' && typeof note.text === 'string') node.append(valueNode(NOTE.text, note.text, 'p'));
    else node.append(make('p', {'data-learning-note-withheld': '', 'data-value': `${typeof note.support_state === 'string' ? note.support_state : ''}`},
      note.support_state === 'review_required' ? tr.t('learning.note.reviewRequired') : tr.t('learning.note.unavailable')));
    if (readable(note.shortlist_id)) node.append(link(shortlistHref(note.shortlist_id), tr.t('learning.plan.pinnedShortlist')));
    return node;
  }
  function packetList(items) {
    const node = make('ul', {'data-learning-packets': ''});
    for (const packet of items) {
      const li = make('li', {'data-learning-packet': readable(packet?.packet_id) ? packet.packet_id : ''});
      if (readable(packet?.packet_id)) li.append(link(`/learning/packets/${packet.packet_id}`, tr.t('learning.packet.title'), true));
      const facts = make('dl');
      for (const key of ['result_kind', 'exported_by', 'exported_at', 'membership_count', 'record_count']) {
        facts.append(row(learningLabel(key), key === 'exported_at' ? timeNode(packet?.[key]) : valueNode(SUMMARY[key], packet?.[key])));
      }
      li.append(facts);
      node.append(li);
    }
    return node;
  }
  function packetsSection(heading, empty) {
    const node = make('section', {'data-learning-history': 'packets'});
    node.append(make('h2', {}, heading(tr)));
    const {items, states: pending} = listItems('packets', 'packets');
    if (items.length) node.append(packetList(items));
    node.append(...stateNodes(pending));
    if (!items.length && !pending.length) node.append(make('p', {}, empty(tr)));
    node.append(...moreControl('packets'));
    return node;
  }

  // The packet and index views ---------------------------------------------------------------------------------------------
  function recordNode(kind, value) {
    if (value === null || typeof value !== 'object' || Array.isArray(value) || value.state === 'unreadable' || kind.kind !== 'record') return valueNode(kind, value);
    const node = make('dl', {'data-learning-record': ''});
    for (const [key, item] of Object.entries(kind.fields)) {
      if (!Object.hasOwn(value, key)) continue;
      const child = value[key];
      const nested = item.kind === 'record' || (item.kind === 'list' && item.item.kind === 'record');
      if (nested && child !== null && typeof child === 'object' && child.state !== 'unreadable') {
        const list = item.kind === 'list' ? make('ul', {'data-learning-list': key}) : recordNode(item, child);
        if (item.kind === 'list' && Array.isArray(child)) {
          for (const element of child) { const li = make('li'); li.append(recordNode(item.item, element)); list.append(li); }
        }
        node.append(row(learningLabel(key), list));
        continue;
      }
      node.append(row(learningLabel(key), item.leaf === 'time' ? timeNode(child) : valueNode(item, child)));
    }
    return node;
  }
  function packetView() {
    const data = main.data, out = [];
    out.push(make('p', {'data-learning-submission': '', 'data-value': `${data.submission ?? ''}`}, tr.t('learning.packet.submission')));
    if (Array.isArray(data.truncated_fields) && data.truncated_fields.length) out.push(make('p', {'data-learning-truncated': ''}, tr.t('learning.packet.truncated')));
    if (!Array.isArray(data.records) || !data.records.length) out.push(make('p', {}, tr.t('learning.packet.noRecords')));
    out.push(recordNode(D.packet, data));
    return out;
  }
  function campaignList() {
    const node = make('section', {'data-learning-history': 'campaigns'});
    node.append(make('h2', {}, tr.t('learning.index.campaigns')));
    const {items, states: pending} = listItems('campaigns', 'campaigns');
    const list = make('ul', {'data-learning-campaigns': ''});
    for (const campaign of items) {
      const li = make('li');
      if (readable(campaign?.campaign_id)) li.append(link(`/campaigns/${campaign.campaign_id}/planning`, learningDisplay(ROW.objective, campaign.objective).text(tr), true));
      const facts = make('dl');
      for (const key of ['brand_id', 'target_market', 'created_at']) facts.append(row(learningLabel(key), key === 'created_at' ? timeNode(campaign[key]) : valueNode(ROW[key], campaign[key])));
      li.append(facts);
      list.append(li);
    }
    node.append(list, ...stateNodes(pending));
    if (!items.length && !pending.length) node.append(make('p', {}, tr.t('learning.index.noCampaigns')));
    node.append(...moreControl('campaigns'));
    return node;
  }

  // Rendering --------------------------------------------------------------------------------------------------------------
  function renderHeader() {
    header.replaceChildren();
    if (view === 'campaign') header.append(link(`/?campaign=${id}`, tr.t('learning.back')));
    header.append(make('p', {class: 'eyebrow'}, tr.t('learning.eyebrow')), make('h1', {}, TITLE_TEXT[view ?? 'campaign'](tr)));
    const notice = make('div', {class: 'notice', 'data-learning-notice': ''});
    notice.append(make('strong', {}, tr.t('learning.notice.proposedOnly')), make('p', {}, tr.t('learning.notice.proposedOnlyBody')));
    header.append(notice);
    if (view === 'campaign' || view === 'packet') header.append(link('/learning', tr.t('learning.index.title'), true));
  }
  function renderContent() {
    fields.clear();
    content.replaceChildren();
    if (view === null) { content.append(make('p', {'data-learning-state': 'missing'}, tr.t('learning.notFound'))); return; }
    if (view === 'index') { content.append(campaignList(), packetsSection(SECTION_TEXT.workspacePackets, SECTION_TEXT.noPackets)); return; }
    if (main.state !== 'shown') { content.append(make('p', {'data-learning-state': main.state}, STATE_TEXT[main.state](tr))); return; }
    if (view === 'packet') { content.append(...packetView()); return; }
    content.append(contextSection(), planForm());
    const note = noteForm();
    if (note) content.append(note);
    content.append(planHistory(), noteHistory(), packetsSection(SECTION_TEXT.campaignPackets, SECTION_TEXT.noPackets));
  }
  function render() {
    if (closed) return;
    const active = document.activeElement;
    const control = active?.getAttribute?.('data-learning-control') ?? null;
    const selection = typeof active?.selectionStart === 'number' ? [active.selectionStart, active.selectionEnd] : null;
    const owner = control === null ? null : control.startsWith('export:') ? control.slice(0, control.lastIndexOf('.')) : control.split('.')[0];
    renderHeader();
    renderContent();
    renderStatus();
    if (control === null) return;
    const controls = [...mount.querySelectorAll('[data-learning-control]')].map(node => node.getAttribute('data-learning-control'));
    const forms = [...mount.querySelectorAll('[data-learning-form-heading]')].map(node => node.getAttribute('data-learning-form-heading'));
    const target = focusTarget({control, form: ['plan', 'note'].includes(owner) || owner?.startsWith('export:') ? owner : null}, {controls, forms});
    const node = target.kind === 'control' ? [...mount.querySelectorAll('[data-learning-control]')].find(item => item.getAttribute('data-learning-control') === target.control)
      : target.kind === 'heading' ? [...mount.querySelectorAll('[data-learning-form-heading]')].find(item => item.getAttribute('data-learning-form-heading') === target.form)
        : status;
    node?.focus?.();
    if (target.kind === 'control' && selection !== null && typeof node?.setSelectionRange === 'function') node.setSelectionRange(...selection);
  }
  /** After an edit only the changing parts of that form are built again, so the field elements, the caret and an IME composition stay. */
  function renderMeta(form) {
    const old = mount.querySelector(`[data-learning-meta="${form}"]`);
    if (old === null) { render(); return; }
    const fresh = formMeta(form);
    old.replaceChildren(...[...(fresh.childNodes ?? fresh.children)]);
    renderStatus();
  }
  function renderStatus() {
    const s = state();
    status.textContent = spoken === null || s === undefined ? '' : formStatus(spoken, formState(s, spoken));
  }

  // The reducer and its effects --------------------------------------------------------------------------------------------
  /** Apply one reducer event to the state of `campaign` (the open campaign by default) and perform its effects. */
  function dispatch(event, form = null, campaign = id) {
    const before = states.get(campaign);
    if (before === undefined) return;
    const step = reduceLearning(before, event);
    if (step.state === before && !step.effects.length) return;
    if (form !== null && ['submit', 'resend', 'discard', 'confirmExport', 'edit'].includes(event.type)) announced.delete(form);
    if (event.type === 'receipt' && campaign === id) announced.set(event.form, event.status);
    states.set(campaign, step.state);
    for (const effect of step.effects) EFFECTS[effect.kind](effect, campaign);
    if (campaign !== id) return;
    if (event.type === 'edit') renderMeta(form); else render();
  }
  /** Whether the reducer applied the LR1 read `seq`: the screen shows only the data that the forms use (R5). */
  const applied = (campaign, seq) => states.get(campaign).last_read === seq;
  function answer(campaign, seq, response) {
    if (closed || campaign !== id) return;
    if (response.kind === 'read') {
      dispatch({type: 'loaded', seq, data: response.data});
      if (applied(campaign, seq)) Object.assign(main, {state: 'shown', data: response.data});
    } else dispatch({type: 'readFailed', seq});
    render();
  }
  const COMMAND_PATH = Object.freeze({plan: campaign => `/learning/campaigns/${campaign}/plans`, note: campaign => `/learning/campaigns/${campaign}/notes`});
  const EFFECTS = {
    command({form, requestId, body}, campaign) {
      if (!handles.has(requestId)) {
        const path = form.startsWith('export:') ? '/learning/packets' : COMMAND_PATH[form](campaign);
        const values = {requestId, payload: body.payload, ...(Number.isSafeInteger(body.expected_head) ? {expectedHead: body.expected_head} : {})};
        handles.set(requestId, api.command(path, values));
      }
      api.request(handles.get(requestId)).then(response => {
        if (closed) return;
        const event = learningEvent(response);
        if (event.type !== 'uncertain') handles.delete(requestId);
        if (campaign === id) spoken = form;
        dispatch({...event, form, requestId}, form, campaign);
      });
    },
    read({read, seq}, campaign) {
      if (campaign !== id || view !== 'campaign') return;
      if (read === 'LR1') { api.read(`/learning/campaigns/${campaign}`).then(response => answer(campaign, seq, response)); return; }
      const name = {LR2: 'plans', LR3: 'notes', LR4: 'packets'}[read];
      const list = lists[name];
      if (list === undefined) return;
      dropPages(name, 1);
      list.wanted = 1;
      const handle = views.get(pageKey(name, list.owner, null))?.handle;
      if (handle === undefined) return;
      // A read that was pending before the receipt can show the list without the saved item. `refresh` then starts no read and
      // gives the promise of the pending one, so the read of R4 starts when that one ends. A closed view starts no read.
      const {generation} = handle.state;
      const older = handle.refresh('explicit');
      if (handle.state.generation === generation) older.then(() => handle.refresh('explicit'));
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
        const next = reason !== UNAVAILABLE ? 'withheld' : error === undefined ? 'loading' : error === ERROR.NOT_FOUND ? 'missing' : 'failed';
        Object.assign(entry, {state: next, data: undefined});
        render();
      }});
    views.set(key, {handle, entry});
    handle.refresh('explicit');
  }
  function closeView(key) {
    views.get(key)?.handle.close();
    views.delete(key);
  }
  function show(next) {
    for (const key of [...views.keys()]) closeView(key);
    ({view, id} = next);
    main = {state: view === null ? 'missing' : 'loading', data: undefined};
    lists = {};
    announced.clear();
    spoken = null;
    if (view === 'campaign') {
      if (!states.has(id)) states.set(id, initialLearning(id));
      const campaign = id;
      open(`learning-campaign:${id}`, `/learning/campaigns/${id}`, main, {
        async onRead(signal) {
          dispatch({type: 'readStarted'});
          const seq = states.get(campaign).next_seq;
          const response = await api.read(`/learning/campaigns/${campaign}`, {signal});
          if (!closed && campaign === id && response.kind === 'read') dispatch({type: 'loaded', seq, data: response.data});
          else if (!closed && campaign === id) dispatch({type: 'readFailed', seq});
          main.seq = seq;
          return response;
        },
        onShow(data) { if (applied(campaign, main.seq)) Object.assign(main, {state: 'shown', data}); },
      });
      openList('plans', id, LIST_PATH.plans(id));
      openList('notes', id, LIST_PATH.notes(id));
      openList('packets', id, `/learning/packets?campaign=${id}`);
    } else if (view === 'packet') open(`learning-packet:${id}`, `/learning/packets/${id}`, main);
    else if (view === 'index') {
      openList('campaigns', null, '/campaigns?limit=20');
      openList('packets', null, '/learning/packets');
    }
    render();
  }
  /** Open the view of an internal link without a page load; the history entry lets Back return (S30-G43). */
  function go(href) {
    const next = pathView(href);
    if (next === null) { location.assign?.(href); return; }
    dispatch({type: 'navigate'});
    history.pushState(null, '', href);
    route();
  }
  function route() {
    if (closed) return;
    const next = pathView(location.pathname);
    if (next === null || (next.view === view && next.id === id)) return;
    show(next);
  }
  const onPopState = () => { dispatch({type: 'back'}); route(); };

  const mountView = mount.getAttribute('data-learning-view');
  show(readAddress(mountView, mount.getAttribute(mountView === 'packet' ? 'data-packet-id' : 'data-campaign-id')));
  window.addEventListener?.('popstate', onPopState);
  const unsubscribe = translator.subscribe?.(() => { dispatch({type: 'localeChanged'}); render(); });
  return {
    route,
    close() {
      if (closed) return;
      closed = true;
      unsubscribe?.();
      window.removeEventListener?.('popstate', onPopState);
      for (const key of [...views.keys()]) closeView(key);
    },
  };
}
