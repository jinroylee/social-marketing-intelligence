/** Task screen T1 (S13): the task list of `/tasks` and the task timeline of `/tasks/{task_id}`.
 *
 * The list reads TR1 with the filters of the URL query (`status`, `outcome`, `origin`, `campaign_id`).
 * The timeline reads TR2 and TR3 through one freshness view. One revalidation reads TR3 from the
 * last cursor, then reads the next page from each returned cursor until the cursor is the head (G24).
 * A `reset` drops the rows and rebuilds them from the returned events.
 *
 * Screens build text nodes only: stored text never becomes markup. Translated text comes from
 * literal keys, and every task value shows through `taskDisplay` with its TASK_DISPLAY entry of
 * catalogs.mjs, so a code shows only as catalog text and stays in `data-value` (R3-C1). A locale
 * change re-runs the label functions on the same elements and starts no read. The governed lineage (TR4) opens in the shared inspector
 * (workspace.mjs) through the `lineage` URL query key; this module shows no governed value.
 */
import {ERROR} from './registry.mjs';
import {errorText} from './i18n.mjs';
import {TASK_DISPLAY, TASK_FACT_TEXT, TASK_FIELD_TEXT, TASK_INTERPRETATION_STATUS_TEXT, isUnreadable, taskDisplay, taskDisplayAt,
  taskDisplayAttributes} from './catalogs.mjs';

const UUID = /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/;
/** An ID that can be one path segment of a link. */
const SAFE_ID = /^[A-Za-z0-9][A-Za-z0-9_-]{0,199}$/;
const safeId = value => typeof value === 'string' && SAFE_ID.test(value);
/** The live keyword route; every other route shows the synthetic route note. */
export const LIVE_ROUTE = 'brightdata-tiktok-keyword';
/** The TR1 filter values; a URL query value outside these lists shows the invalid-filter text and sends no request. */
export const FILTERS = Object.freeze({
  status: Object.freeze(['queued', 'collecting', 'ingesting', 'publishing', 'waiting', 'completed', 'failed']),
  outcome: Object.freeze(['usable_update', 'partial_update', 'no_usable_update', 'failure']),
  origin: Object.freeze(['campaign', 'assistant', 'schedule']),
});
/** The most TR3 pages of one revalidation. It stops a loop when a server cursor does not move to the head. */
export const MAX_EVENT_PAGES = 1000;

const LABEL = Object.freeze({
  loading: tr => tr.t('task.loading'), notFound: tr => tr.t('task.notFound'), listTitle: tr => tr.t('task.list.title'),
  listLoading: tr => tr.t('task.list.loading'), empty: tr => tr.t('task.list.empty'), next: tr => tr.t('task.list.next'),
  invalidFilter: tr => tr.t('task.list.invalidFilter'), back: tr => tr.t('task.list.back'), any: tr => tr.t('task.filter.any'),
  apply: tr => tr.t('task.filter.apply'), timeline: tr => tr.t('task.timeline.title'), timelineEmpty: tr => tr.t('task.timeline.empty'),
  reset: tr => tr.t('task.timeline.reset'), fromSubmit: tr => tr.t('task.timeline.acceptanceFromSubmit'),
  historyRemoved: tr => tr.t('task.timeline.historyRemoved'), historyNotRecorded: tr => tr.t('task.timeline.historyNotRecorded'),
  routeLive: tr => tr.t('task.route.live'), routeSynthetic: tr => tr.t('task.route.synthetic'),
  costs: tr => tr.t('task.link.costs'), completion: tr => tr.t('task.link.completion'), offer: tr => tr.t('task.link.offer'),
  proposal: tr => tr.t('task.link.proposal'), publications: tr => tr.t('task.publications.title'), openLineage: tr => tr.t('task.lineage.open'),
  discovery: tr => tr.t('task.discovery.title'), skip: tr => tr.t('task.discovery.skip'), priorTask: tr => tr.t('task.discovery.priorTask'),
  priorPublication: tr => tr.t('task.discovery.priorPublication'), discoveryPublication: tr => tr.t('task.discovery.publication'),
  allowance: tr => tr.t('task.allowance.title'), allowanceNote: tr => tr.t('task.allowance.note'), counts: tr => tr.t('task.allowance.counts'),
  occurrenceCounts: tr => tr.t('task.allowance.occurrenceCounts'), plan: tr => tr.t('task.plan.title'),
  planStatement: tr => tr.t('task.plan.statement'),
});
const FILTER_LABEL = Object.freeze({
  status: tr => tr.t('task.filter.status'), outcome: tr => tr.t('task.filter.outcome'), origin: tr => tr.t('task.filter.origin'),
});
/** The six interpretation counts: `[TR2 key, data-i18n key, text function]`. */
const INTERPRETATION_COUNTS = Object.freeze([
  ['catalog_count', 'task.interpretation.catalogs', tr => tr.t('task.interpretation.catalogs')],
  ['processed', 'task.interpretation.processed', tr => tr.t('task.interpretation.processed')],
  ['missing_caption', 'task.interpretation.missingCaption', tr => tr.t('task.interpretation.missingCaption')],
  ['zero_matches', 'task.interpretation.zeroMatches', tr => tr.t('task.interpretation.zeroMatches')],
  ['not_retained', 'task.interpretation.notRetained', tr => tr.t('task.interpretation.notRetained')],
  ['published_claims', 'task.interpretation.published', tr => tr.t('task.interpretation.published')],
]);
const plain = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const part = (value, key) => isUnreadable(value) ? value : value && typeof value === 'object' ? value[key] : undefined;
/** The TR2 path of each T1 fact, in the order of TASK_FACT_TEXT; the fact shows through its TASK_DISPLAY entry. */
export const FACT_PATHS = Object.freeze({
  status: ['status'], outcome: ['outcome'], workspace: ['workspace_id'], origin: ['origin'], initiator: ['initiator'],
  submitted: ['submitted_at'], finished: ['finished_at'], scope_version: ['scope_version'], scope: ['scope'], limits: ['limits'],
  attempt_limit: ['attempt_limit'], proposal_approval: ['proposal_approval'], execution: ['execution', 'state'],
  execution_owner: ['execution', 'owner'], progress: ['progress', 'phase'], coverage: ['historical_coverage'], failure: ['failure'],
  waiting: ['waiting'], attempts: ['attempts'],
});
const LIST = TASK_DISPLAY.list, TASK = TASK_DISPLAY.task, EVENT = TASK_DISPLAY.event;
/** The display of the value at `path` of a TR2 task. */
const at = (task, ...path) => taskDisplayAt(TASK, task, path);

/** Read the T1 path: `{mode: 'list'}`, `{mode: 'task', task}` with `task` a canonical UUID or 'invalid', or null for another path. */
export function readTaskPath(pathname) {
  if (pathname === '/tasks' || pathname === '/tasks/') return {mode: 'list'};
  if (!pathname.startsWith('/tasks/')) return null;
  const id = pathname.slice('/tasks/'.length);
  return {mode: 'task', task: UUID.test(id) ? id : 'invalid'};
}

/** Read the list filters of the URL query: each value, null when absent, or 'invalid' for a value outside its list. */
export function readFilters(search) {
  const params = new URLSearchParams(search);
  const filters = {};
  for (const [name, values] of Object.entries(FILTERS)) {
    const value = params.get(name);
    filters[name] = value === null || value === '' ? null : values.includes(value) ? value : 'invalid';
  }
  const campaign = params.get('campaign_id');
  filters.campaign_id = campaign === null || campaign === '' ? null : UUID.test(campaign) ? campaign : 'invalid';
  return Object.freeze(filters);
}


/** The TR1 query of the filters and an optional cursor. */
export function listQuery(filters, cursor = null) {
  const params = new URLSearchParams();
  for (const name of [...Object.keys(FILTERS), 'campaign_id']) if (filters[name]) params.set(name, filters[name]);
  if (cursor !== null) params.set('cursor', cursor);
  const text = params.toString();
  return text ? `?${text}` : '';
}

/** A text-only region over one mount node; `part` makes a child region whose labels drop when the parent clears. */
function region(document, mount, translator) {
  let labels = [];
  const children = new Set();
  const make = (tag, attributes = {}) => {
    const node = document.createElement(tag);
    for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
    return node;
  };
  const self = {
    mount, make,
    text(tag, fn, attributes) { const node = make(tag, attributes); node.textContent = fn(translator); labels.push([node, fn]); return node; },
    value(tag, value, attributes) { const node = make(tag, attributes); node.textContent = typeof value === 'string' ? value : ''; return node; },
    clear() { self.drop(); mount.replaceChildren(); },
    drop() { labels = []; for (const child of children) child.drop(); children.clear(); },
    add(...nodes) { mount.append(...nodes); },
    part(tag, attributes) { const child = region(document, make(tag, attributes), translator); children.add(child); return child; },
    relabel() { for (const [node, fn] of labels) node.textContent = fn(translator); for (const child of children) child.relabel(); },
  };
  return self;
}

export function mountTasks({document, api, translator, freshness, location = globalThis.location, history = globalThis.history,
  events = globalThis.window}) {
  const mount = document.querySelector('[data-tasks]');
  if (!mount) return Object.freeze({route() {}, close() {}});
  const ui = region(document, mount, translator);
  let current = null, screen = null, closed = false;
  const setLang = () => mount.setAttribute('lang', translator.locale);
  const unsubscribe = translator.subscribe(() => { setLang(); ui.relabel(); });
  setLang();

  function push(path) {
    history.pushState(null, '', path);
    route();
  }

  function openList() {
    const filters = ui.part('form', {'data-task-filters': ''});
    const results = ui.part('section', {'data-task-results': ''});
    ui.add(ui.text('h2', LABEL.listTitle), filters.mount, results.mount);
    const controls = {};
    for (const [name, values] of Object.entries(FILTERS)) {
      const select = filters.make('select', {'data-filter': name, name});
      select.append(filters.text('option', LABEL.any, {value: ''}));
      // The option text is the catalog text; the `value` attribute and so the query value stay the code (AC3).
      for (const value of values) select.append(filters.text('option', taskDisplay(LIST.fields[name], value).text, {value}));
      const label = filters.make('label');
      label.append(filters.text('span', FILTER_LABEL[name]), select);
      filters.add(label);
      controls[name] = select;
    }
    const campaign = filters.make('input', {type: 'text', 'data-filter': 'campaign_id', name: 'campaign_id'});
    const campaignLabel = filters.make('label');
    campaignLabel.append(filters.text('span', tr => tr.t('task.filter.campaign')), campaign);
    controls.campaign_id = campaign;
    const apply = filters.text('button', LABEL.apply, {type: 'button', 'data-apply-filters': ''});
    filters.add(campaignLabel, apply);
    apply.addEventListener('click', event => {
      event.preventDefault?.();
      const params = new URLSearchParams(location.search);
      for (const name of [...Object.keys(FILTERS), 'campaign_id']) {
        const value = String(controls[name].value ?? '').trim();
        if (value) params.set(name, value); else params.delete(name);
      }
      const text = params.toString(), path = `/tasks${text ? `?${text}` : ''}`;
      // The same filters read the list again; changed filters add one history entry and the route reads the list.
      if (path === location.pathname + location.search) update(true); else push(path);
    });
    let token = 0;
    async function load(query, cursor = null) {
      const mine = ++token;
      results.clear();
      if (Object.values(query).includes('invalid')) {
        results.add(results.text('p', LABEL.invalidFilter, {'data-list-state': 'invalid'}));
        return;
      }
      results.add(results.text('p', LABEL.listLoading, {'data-list-state': 'loading'}));
      const response = await api.read(`/tasks${listQuery(query, cursor)}`);
      if (closed || mine !== token) return;
      results.clear();
      if (response.kind !== 'read') {
        results.add(results.text('p', tr => errorText(response.error, tr), {'data-list-state': 'error'}));
        return;
      }
      const tasks = Array.isArray(response.data?.tasks) ? response.data.tasks : [];
      if (!tasks.length) results.add(results.text('p', LABEL.empty, {'data-list-state': 'empty'}));
      const list = results.make('ul', {'data-task-list': ''});
      for (const task of tasks) {
        const id = safeId(task?.task_id) ? task.task_id : '';
        const row = results.make('li', {'data-task-row': '', 'data-task-id': id});
        const field = name => taskDisplayAt(LIST, task, [name]);
        row.append(id ? results.value('a', id, {href: `/tasks/${id}`, 'data-task-link': ''}) : results.text('span', field('task_id').text));
        for (const name of ['state', 'status', 'outcome', 'origin']) {
          const shown = field(name);
          row.append(results.text('span', shown.text, {'data-field': name, ...taskDisplayAttributes(shown)}));
        }
        row.append(results.text('span', field('submitted_at').text, {'data-field': 'submitted'}));
        list.append(row);
      }
      results.add(list);
      const next = response.data?.next_cursor;
      if (typeof next === 'string' && next) {
        const more = results.text('button', LABEL.next, {type: 'button', 'data-next-page': ''});
        more.addEventListener('click', event => { event.preventDefault?.(); load(query, next); });
        results.add(more);
      }
    }
    let loaded = null;
    /** Read TR1 again when the filter query changed (or always with `force`); the controls take the query values. */
    function update(force = false) {
      const query = readFilters(location.search);
      const text = listQuery(query);
      if (!force && text === loaded) return;
      loaded = text;
      for (const name of Object.keys(controls)) controls[name].value = query[name] === 'invalid' ? '' : query[name] ?? '';
      load(query);
    }
    update(true);
    return {update, close() { token++; }};
  }

  function openTask(id) {
    if (id === 'invalid') {
      ui.add(ui.text('p', LABEL.notFound, {'data-task-state-text': 'not-found'}));
      return null;
    }
    const head = ui.part('section', {'data-task-summary': ''});
    const timeline = ui.part('section', {'data-task-timeline': ''});
    const notes = timeline.part('div', {'data-timeline-notes': ''});
    const rows = timeline.part('ol', {'data-task-events': ''});
    timeline.add(notes.mount, rows.mount);
    ui.add(ui.text('a', LABEL.back, {href: '/tasks', 'data-task-list-link': ''}), ui.value('h2', id, {'data-task-id': id}), head.mount, timeline.mount);
    // Timeline state: changed only in `show`, so a fenced or failed revalidation changes nothing.
    // `known` holds the events by sequence; `shown` holds the sequences that have a row.
    let cursor = 0, removedThrough = 0, wasReset = false;
    const known = new Map(), shown = new Set();

    function clearRows() { rows.clear(); shown.clear(); }
    /** Withhold: clear every value and the timeline state, so that the next read starts again from the first event. */
    function withhold(outcome) {
      cursor = 0; removedThrough = 0; wasReset = false; known.clear();
      head.clear(); notes.clear(); clearRows();
      if (outcome.reason === ERROR.UNAVAILABLE && (outcome.error === ERROR.NOT_FOUND || outcome.error === ERROR.INVALID_REQUEST)) {
        head.add(head.text('p', LABEL.notFound, {'data-task-state-text': 'not-found'}));
      } else if (outcome.reason === ERROR.UNAVAILABLE && !('error' in outcome)) {
        head.add(head.text('p', LABEL.loading, {'data-task-state-text': 'loading'}));
      } else if (!['closed', 'navigation', 'invalidated'].includes(outcome.reason)) {
        head.add(head.text('p', tr => errorText({code: outcome.error}, tr), {'data-task-state-text': 'error'}));
      }
    }
    async function read({signal}) {
      const task = await api.read(`/tasks/${id}`, {signal});
      if (task.kind !== 'read' || task.content_state !== 'source_free') return task;
      let after = cursor, added = [], reset = false, last = null;
      for (let page = 0; page < MAX_EVENT_PAGES; page++) {
        const response = await api.read(`/tasks/${id}/events?after=${after}`, {signal});
        if (response.kind !== 'read') return response;
        const data = response.data ?? {};
        if (data.reset) { added = []; reset = true; }
        if (Array.isArray(data.events)) added.push(...data.events);
        last = data;
        // G24: follow each returned cursor until it is the head; stop when a cursor does not move forward.
        if (!Number.isSafeInteger(data.cursor) || !Number.isSafeInteger(data.head) || data.cursor >= data.head
            || data.cursor <= after && !data.reset) break;
        after = data.cursor;
      }
      return {...task, data: {task: task.data, events: {added, reset, cursor: last?.cursor, removed_through: last?.removed_through}}};
    }
    function show({task, events: page}) {
      if (page.reset) { known.clear(); wasReset = true; }
      let rebuild = page.reset;
      const highest = Math.max(0, ...known.keys());
      for (const event of page.added) {
        if (!event || typeof event !== 'object' || !Number.isSafeInteger(event.sequence)) continue;
        if (event.sequence <= highest) rebuild = true;
        known.set(event.sequence, event);
      }
      if (Number.isSafeInteger(page.cursor)) cursor = page.cursor;
      if (Number.isSafeInteger(page.removed_through)) removedThrough = page.removed_through;
      renderSummary(task);
      renderNotes(task);
      if (rebuild) clearRows();
      for (const sequence of [...known.keys()].sort((a, b) => a - b)) {
        if (!shown.has(sequence)) { rows.add(eventRow(known.get(sequence))); shown.add(sequence); }
      }
    }
    function eventRow(event) {
      const row = rows.make('li', {'data-task-event': '', 'data-sequence': String(event.sequence)});
      const field = name => taskDisplayAt(EVENT, event, [name]), phase = field('phase'), time = field('recorded_at');
      row.append(rows.text('span', phase.text, {'data-phase': '', ...taskDisplayAttributes(phase)}),
        rows.text('span', tr => event.recorded_at === null || event.recorded_at === undefined ? tr.t('task.timeline.timeUnknown') : time.text(tr),
          {'data-time': ''}));
      if (event.code !== null && event.code !== undefined) {
        const code = field('code');
        row.append(rows.text('span', code.text, {'data-code': '', ...taskDisplayAttributes(code)}));
      }
      if (event.publication_id !== null && event.publication_id !== undefined) {
        const pid = event.publication_id;
        row.append(safeId(pid) ? rows.value('a', pid, {href: `/knowledge/publications/${pid}?include_synthetic=yes`, 'data-publication': ''})
          : rows.text('span', field('publication_id').text, {'data-publication': ''}));
      }
      if (Number.isSafeInteger(event.attempt_number)) {
        row.append(rows.text('span', tr => tr.t('task.timeline.attempt', {number: event.attempt_number}), {'data-attempt': ''}));
      }
      return row;
    }
    function renderNotes(task) {
      notes.clear();
      notes.add(notes.text('h3', LABEL.timeline));
      if (wasReset) notes.add(notes.text('p', LABEL.reset, {'data-timeline-reset': ''}));
      const accepted = [...known.values()].sort((a, b) => a.sequence - b.sequence).find(event => event.phase === 'accepted');
      const line = notes.make('p', {'data-task-accepted': ''});
      if (accepted) {
        const time = taskDisplayAt(EVENT, accepted, ['recorded_at']);
        line.append(notes.text('span', tr => tr.t('task.timeline.accepted', {value: accepted.recorded_at === null || accepted.recorded_at === undefined
          ? tr.t('task.timeline.timeUnknown') : time.text(tr)}), {'data-accepted-time': ''}));
      } else {
        const submitted = at(task, 'submitted_at');
        line.append(notes.text('span', tr => tr.t('task.timeline.accepted', {value: submitted.text(tr)}), {'data-accepted-time': ''}),
          notes.text('span', LABEL.fromSubmit, {'data-accepted-source': 'submitted'}));
      }
      notes.add(line);
      if (!accepted && removedThrough > 0) notes.add(notes.text('p', LABEL.historyRemoved, {'data-task-history-note': 'removed'}));
      else if (!accepted && known.get(1)?.phase === 'snapshot') notes.add(notes.text('p', LABEL.historyNotRecorded, {'data-task-history-note': 'not-recorded'}));
      if (!known.size) notes.add(notes.text('p', LABEL.timelineEmpty, {'data-timeline-empty': ''}));
    }
    function link(part, fn, href, name) { return part.text('a', fn, {href, 'data-link': name}); }
    function renderSummary(task) {
      head.clear();
      const state = at(task, 'state');
      head.add(head.text('p', state.text, {'data-task-state': typeof task.state === 'string' ? task.state : '', ...taskDisplayAttributes(state)}));
      const route = part(task.scope, 'route');
      head.add(head.text('p', route === LIVE_ROUTE ? LABEL.routeLive : LABEL.routeSynthetic, {'data-route-note': route === LIVE_ROUTE ? 'live' : 'synthetic'}));
      const links = head.make('nav', {'data-task-links': ''});
      links.append(link(head, LABEL.costs, `/tasks/${id}/costs`, 'costs'));
      const completion = task.completion;
      if (completion && !isUnreadable(completion) && safeId(completion.event_id)) {
        links.append(link(head, LABEL.completion, `/inbox/${completion.event_id}`, 'completion'));
        // The offer link only opens the offer screen; that screen owns any accept action.
        if (completion.regeneration_offered === true) links.append(link(head, LABEL.offer, `/?view=offer&offer=${completion.event_id}`, 'offer'));
      }
      const approval = task.proposal_approval;
      if (approval && !isUnreadable(approval) && safeId(approval.proposal_id)) {
        links.append(link(head, LABEL.proposal, `/proposals/${approval.proposal_id}`, 'proposal'));
      }
      head.add(links);
      const lineage = head.text('button', LABEL.openLineage, {type: 'button', 'data-open-lineage': ''});
      lineage.addEventListener('click', event => {
        event.preventDefault?.();
        const url = new URL(location.href);
        url.searchParams.set('lineage', id);
        push(url.pathname + url.search);
      });
      head.add(lineage);
      const facts = head.make('section', {'data-task-facts': ''});
      for (const [key, label] of Object.entries(TASK_FACT_TEXT)) {
        const shown = at(task, ...FACT_PATHS[key]);
        facts.append(head.text('p', tr => `${label(tr)}: ${shown.text(tr)}`, {'data-fact': key, ...taskDisplayAttributes(shown)}));
      }
      head.add(facts);
      const failure = task.failure, waiting = task.waiting;
      for (const [value, name, attribute] of [[failure, 'failure', 'data-failure-code'], [waiting, 'waiting', 'data-waiting-code']]) {
        if (!value || isUnreadable(value)) continue;
        const code = at(task, name, 'code');
        head.add(head.text('p', code.text, {[attribute]: '', ...taskDisplayAttributes(code)}));
      }
      if (task.attempts_truncated === true) {
        const count = at(task, 'attempt_count');
        head.add(head.text('p', tr => tr.t('task.attempts.truncated', {shown: Array.isArray(task.attempts) ? task.attempts.length : 0,
          count: count.text(tr)}), {'data-attempts-truncated': ''}));
      }
      publications(task);
      interpretation(task.interpretation);
      discovery(task.discovery_history);
      allowance(task.daily_allowance);
      plan(task.plan);
    }
    function publications(task) {
      const section = head.make('section', {'data-task-publications': ''});
      section.append(head.text('h3', LABEL.publications));
      if (Array.isArray(task.publication_ids)) {
        for (const pid of task.publication_ids) {
          section.append(safeId(pid) ? head.value('a', pid, {href: `/knowledge/publications/${pid}?include_synthetic=yes`, 'data-publication-link': pid})
            : head.text('p', taskDisplay(TASK.fields.publication_ids.item, pid).text));
        }
      } else section.append(head.text('p', at(task, 'publication_ids').text));
      if (task.publications_truncated === true) {
        const count = at(task, 'publication_count');
        section.append(head.text('p', tr => tr.t('task.publications.truncated', {shown: Array.isArray(task.publication_ids) ? task.publication_ids.length : 0,
          count: count.text(tr)}), {'data-publications-truncated': ''}));
      }
      head.add(section);
    }
    function interpretation(value) {
      if (value === null || value === undefined) return;
      const section = head.make('section', {'data-task-interpretation': ''});
      section.append(head.text('h3', tr => tr.t('task.interpretation.title'), {'data-i18n': 'task.interpretation.title'}));
      const field = name => taskDisplayAt(TASK.fields.interpretation, value, [name]);
      if (isUnreadable(value)) {
        section.append(head.text('p', taskDisplay(TASK.fields.interpretation, value).text));
        head.add(section);
        return;
      }
      // A known status element carries its key in `data-i18n`, so that the shell patches it on a locale change. The map entry
      // called with a translator that returns the key gives that key, so the key list has one source.
      const status = field('status'), known = typeof value.status === 'string' && Object.hasOwn(TASK_INTERPRETATION_STATUS_TEXT, value.status);
      section.append(head.text('span', status.text, {...(known ? {'data-i18n': TASK_INTERPRETATION_STATUS_TEXT[value.status]({t: key => key})} : {}),
        'data-interpretation-status': known ? value.status : '', ...taskDisplayAttributes(status)}));
      for (const [key, i18n, fn] of INTERPRETATION_COUNTS) {
        const line = head.make('p', {'data-interpretation-count': key}), count = field(key);
        // The count is a sibling element of the label, so that a locale change patches only the label.
        line.append(head.text('span', fn, {'data-i18n': i18n}), head.text('span', tr => `: ${count.text(tr)}`));
        section.append(line);
      }
      head.add(section);
    }
    function discovery(value) {
      if (value === null || value === undefined) return;
      const section = head.make('section', {'data-task-discovery': ''});
      section.append(head.text('h3', LABEL.discovery));
      if (isUnreadable(value)) section.append(head.text('p', taskDisplay(TASK.fields.discovery_history, value).text));
      else {
        const lines = [['decision', 'decision', (tr, text) => tr.t('task.discovery.decision', {value: text})],
          ['reason', 'reason', (tr, text) => tr.t('task.discovery.reason', {value: text})],
          ['decided', 'decided_at', (tr, text) => tr.t('task.discovery.decided', {value: text})],
          ['processing', 'processing_complete', (tr, text) => tr.t('task.discovery.processing', {value: text})],
          ['outcome', 'outcome', (tr, text) => tr.t('task.discovery.outcome', {value: text})]];
        for (const [name, key, label] of lines) {
          const shown = taskDisplayAt(TASK.fields.discovery_history, value, [key]);
          section.append(head.text('p', tr => label(tr, shown.text(tr)), {'data-discovery': name, ...taskDisplayAttributes(shown)}));
        }
        if (value.decision === 'skip') section.append(head.text('p', LABEL.skip, {'data-discovery': 'skip'}));
        if (safeId(value.prior_task_id)) section.append(link(head, LABEL.priorTask, `/tasks/${value.prior_task_id}`, 'prior-task'));
        if (safeId(value.prior_publication_id)) {
          section.append(link(head, LABEL.priorPublication, `/knowledge/publications/${value.prior_publication_id}?include_synthetic=yes`, 'prior-publication'));
        }
        if (safeId(value.publication_id)) {
          section.append(link(head, LABEL.discoveryPublication, `/knowledge/publications/${value.publication_id}?include_synthetic=yes`, 'discovery-publication'));
        }
      }
      head.add(section);
    }
    function counts(section, title, kind, value, name) {
      if (value === undefined) return;
      section.append(head.text('h4', title));
      if (value && typeof value === 'object' && !Array.isArray(value) && !isUnreadable(value)) {
        // A count name is a disposition code: it shows through the catalog, and the attribute keeps the code.
        for (const [key, count] of Object.entries(value)) {
          const shown = taskDisplay(kind, {[key]: count});
          section.append(head.text('p', shown.text, {[name]: key, ...taskDisplayAttributes(shown)}));
        }
      } else section.append(head.text('p', taskDisplay(kind, value).text));
    }
    function allowance(value) {
      if (value === null || value === undefined) return;
      const section = head.make('section', {'data-task-allowance': ''});
      section.append(head.text('h3', LABEL.allowance));
      const kind = TASK.fields.daily_allowance;
      if (isUnreadable(value)) section.append(head.text('p', taskDisplay(kind, value).text));
      else {
        for (const [name, key, label] of [['day', 'accounting_day', (tr, text) => tr.t('task.allowance.day', {value: text})],
          ['timezone', 'accounting_timezone', (tr, text) => tr.t('task.allowance.timezone', {value: text})],
          ['limit', 'limit', (tr, text) => tr.t('task.allowance.limit', {value: text})], ['used', 'used', (tr, text) => tr.t('task.allowance.used', {value: text})],
          ['remaining', 'remaining', (tr, text) => tr.t('task.allowance.remaining', {value: text})],
          ['enforcement', 'enforcement', (tr, text) => tr.t('task.allowance.enforcement', {value: text})]]) {
          const shown = taskDisplayAt(kind, value, [key]);
          section.append(head.text('p', tr => label(tr, shown.text(tr)), {'data-allowance': name, ...taskDisplayAttributes(shown)}));
        }
        section.append(head.text('p', LABEL.allowanceNote, {'data-allowance': 'note'}));
        counts(section, LABEL.counts, kind.fields.counts, value.counts, 'data-allowance-count');
        counts(section, LABEL.occurrenceCounts, kind.fields.occurrence_counts, value.occurrence_counts, 'data-occurrence-count');
      }
      head.add(section);
    }
    /** Add the lines of one record: one line for a null, unreadable or plain member, one line `<member>.<key>` for each key of a nested record,
     *  and one line for each item of a list of records. */
    function planLines(parent, kind, value, attribute, prefix = '') {
      for (const [key, field] of Object.entries(kind.fields)) {
        const member = part(value, key);
        if (field.kind === 'record' && member !== null && typeof member === 'object' && !Array.isArray(member) && !isUnreadable(member)) {
          parent.append(head.text('h5', TASK_FIELD_TEXT[key]));
          planLines(parent, field, member, attribute, `${prefix}${key}.`);
          continue;
        }
        const items = field.kind === 'list' && field.item.kind === 'record' && Array.isArray(member) && member.length > 0;
        for (const shown of items ? member.map(item => taskDisplay(field.item, item)) : [taskDisplay(field, member)]) {
          parent.append(head.text('p', tr => `${TASK_FIELD_TEXT[key](tr)}: ${shown.text(tr)}`, {[attribute]: prefix + key, ...taskDisplayAttributes(shown)}));
        }
      }
    }
    /** The acquisition plan (S27): the plan state, its method, each step and, for a finished plan, the ten items of its statement. */
    function plan(value) {
      if (value === null || value === undefined) return;
      const kind = TASK.fields.plan, {state: stateKind, steps: stepsKind, result_statement: statementKind, ...method} = kind.fields;
      const unreadable = !plain(value) || isUnreadable(value);
      const state = taskDisplay(stateKind, unreadable ? 'unreadable' : value.state);
      const section = head.make('section', {'data-task-plan': '', 'data-plan-state': state.codes.join(' ')});
      section.append(head.text('h3', LABEL.plan), head.text('p', state.text, {'data-plan-member': 'state', ...taskDisplayAttributes(state)}));
      head.add(section);
      if (unreadable) return;
      planLines(section, {fields: method}, value, 'data-plan-member');
      if (Array.isArray(value.steps)) value.steps.forEach((step, index) => {
        const number = plain(step) && Number.isSafeInteger(step.number) ? step.number : index + 1;
        const block = head.make('section', {'data-plan-step': String(number)});
        block.append(head.text('h4', tr => tr.t('task.plan.step', {number})));
        if (!plain(step) || isUnreadable(step)) block.append(head.text('p', taskDisplay(stepsKind.item, step).text));
        else {
          const {number: _, ...members} = stepsKind.item.fields;
          planLines(block, {fields: members}, step, 'data-plan-field');
        }
        section.append(block);
      });
      else section.append(head.text('p', taskDisplay(stepsKind, value.steps).text, {'data-plan-member': 'steps'}));
      const statement = value.result_statement;
      if (statement === null || statement === undefined) return;
      section.append(head.text('h4', LABEL.planStatement));
      if (!plain(statement) || isUnreadable(statement)) {
        section.append(head.text('p', taskDisplay(statementKind, statement).text, {'data-plan-member': 'result_statement'}));
        return;
      }
      for (const [item, field] of Object.entries(statementKind.fields)) {
        const code = taskDisplayAt(field, part(statement, item), ['code']), data = taskDisplayAt(field, part(statement, item), ['data']);
        const detail = Object.keys(field.fields.data.fields).length > 0;
        section.append(head.text('p', tr => `${TASK_FIELD_TEXT[item](tr)}: ${code.text(tr)}${detail ? ` ${data.text(tr)}` : ''}`,
          {'data-plan-statement': item, ...taskDisplayAttributes({codes: [...code.codes, ...(detail ? data.codes : [])]})}));
      }
    }

    const view = freshness.open({key: `task:${id}`, read, show, withhold});
    view.refresh('explicit');
    return {close() { view.close(); }, get view() { return view; }};
  }

  function route() {
    if (closed) return;
    const next = readTaskPath(location.pathname);
    const key = next === null ? null : next.mode === 'list' ? 'list' : `task:${next.task}`;
    if (key !== null && key === current) {
      // A list keeps its controls; a changed filter query reads TR1 again. A task screen ignores other query keys.
      if (key === 'list') screen?.update();
      return;
    }
    screen?.close();
    ui.clear();
    current = key;
    mount.setAttribute('data-task-view', next === null ? 'none' : next.mode);
    screen = next === null ? null : next.mode === 'list' ? openList() : openTask(next.task);
  }
  const popstate = () => route();
  events?.addEventListener('popstate', popstate);
  route();
  return Object.freeze({
    route,
    get screen() { return screen; },
    close() { closed = true; unsubscribe(); events?.removeEventListener('popstate', popstate); screen?.close(); screen = null; },
  });
}
