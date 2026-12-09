/** Task screen T1 (S13): the task list of `/tasks` and the task timeline of `/tasks/{task_id}`.
 *
 * The list reads TR1 with the filters of the URL query (`status`, `outcome`, `origin`, `campaign_id`).
 * The timeline reads TR2 and TR3 through one freshness view. One revalidation reads TR3 from the
 * last cursor, then reads the next page from each returned cursor until the cursor is the head (G24).
 * A `reset` drops the rows and rebuilds them from the returned events.
 *
 * Screens build text nodes only: stored text never becomes markup. Translated text comes from
 * literal keys or the finite task maps of catalogs.mjs; a locale change re-runs the label functions
 * on the same elements and starts no read. The governed lineage (TR4) opens in the shared inspector
 * (workspace.mjs) through the `lineage` URL query key; this module shows no governed value.
 */
import {ERROR} from './registry.mjs';
import {errorText} from './i18n.mjs';
import {TASK_CODE_TEXT, TASK_EXECUTION_TEXT, TASK_FACT_TEXT, TASK_ORIGIN_TEXT, TASK_OUTCOME_TEXT, TASK_PHASE_TEXT, TASK_STATE_TEXT, TASK_STATUS_TEXT,
  TASK_SUPPLEMENTATION_DECISION_TEXT, TASK_SUPPLEMENTATION_REASON_TEXT, TASK_SUPPLEMENTATION_STATE_TEXT, taskCodeText, isUnreadable, taskText,
  taskValue} from './catalogs.mjs';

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
  occurrenceCounts: tr => tr.t('task.allowance.occurrenceCounts'), supplementation: tr => tr.t('task.supplementation.title'),
});
const FILTER_LABEL = Object.freeze({
  status: tr => tr.t('task.filter.status'), outcome: tr => tr.t('task.filter.outcome'), origin: tr => tr.t('task.filter.origin'),
});
/** The interpretation status labels: `[data-i18n key, text function]`; the shell patches these marked elements on a locale change. */
const INTERPRETATION_STATUS = Object.freeze({
  pending: ['task.interpretation.pending', tr => tr.t('task.interpretation.pending')],
  prepared: ['task.interpretation.prepared', tr => tr.t('task.interpretation.prepared')],
  no_catalogs: ['task.interpretation.noCatalogs', tr => tr.t('task.interpretation.noCatalogs')],
  interpretation_failed: ['task.interpretation.failed', tr => tr.t('task.interpretation.failed')],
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
const part = (value, key) => isUnreadable(value) ? value : value && typeof value === 'object' ? value[key] : undefined;
/** The value of each T1 fact, in the order of TASK_FACT_TEXT. An unreadable parent gives the unreadable value. */
export const FACT_VALUES = Object.freeze({
  status: item => item.status, outcome: item => item.outcome,
  workspace: task => task.workspace_id, origin: task => task.origin, initiator: task => task.initiator,
  submitted: task => task.submitted_at, finished: task => task.finished_at, scope_version: task => task.scope_version,
  scope: task => task.scope, limits: task => task.limits, attempt_limit: task => task.attempt_limit,
  proposal_approval: task => task.proposal_approval, execution: task => part(task.execution, 'state'),
  execution_owner: task => { const owner = part(task.execution, 'owner'); return owner === undefined ? null : part(owner, 'actor_id') ?? null; },
  progress: task => part(task.progress, 'phase'), coverage: task => task.historical_coverage, failure: task => task.failure,
  waiting: task => task.waiting, attempts: task => task.attempts,
});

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

/** The catalog maps of the coded list values and T1 facts (C12); the code itself stays in the `data-value` attribute. */
const VALUE_TEXT = Object.freeze({status: TASK_STATUS_TEXT, outcome: TASK_OUTCOME_TEXT, origin: TASK_ORIGIN_TEXT});
const FACT_CODES = Object.freeze({status: [TASK_STATUS_TEXT], outcome: [TASK_OUTCOME_TEXT], origin: [TASK_ORIGIN_TEXT],
  execution: [TASK_EXECUTION_TEXT], progress: [TASK_PHASE_TEXT, TASK_STATUS_TEXT]});
const rawValue = value => ({'data-value': typeof value === 'string' ? value : ''});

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
      for (const value of values) select.append(filters.text('option', VALUE_TEXT[name][value], {value}));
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
        row.append(id ? results.value('a', id, {href: `/tasks/${id}`, 'data-task-link': ''}) : results.text('span', tr => taskValue(task?.task_id, tr)),
          results.text('span', taskText(TASK_STATE_TEXT, task?.state), {'data-field': 'state'}));
        for (const field of ['status', 'outcome', 'origin']) {
          row.append(results.text('span', taskCodeText(task?.[field], VALUE_TEXT[field]), {'data-field': field, ...rawValue(task?.[field])}));
        }
        row.append(results.text('span', tr => taskValue(task?.submitted_at, tr), {'data-field': 'submitted'}));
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
      const text = JSON.stringify(query);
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
      row.append(rows.text('span', taskText(TASK_PHASE_TEXT, event.phase), {'data-phase': ''}),
        rows.text('span', tr => event.recorded_at === null || event.recorded_at === undefined ? tr.t('task.timeline.timeUnknown') : taskValue(event.recorded_at, tr),
          {'data-time': ''}));
      if (event.code !== null && event.code !== undefined) row.append(rows.text('span', taskText(TASK_CODE_TEXT, event.code), {'data-code': ''}));
      if (event.publication_id !== null && event.publication_id !== undefined) {
        const pid = event.publication_id;
        row.append(safeId(pid) ? rows.value('a', pid, {href: `/knowledge/publications/${pid}?include_synthetic=yes`, 'data-publication': ''})
          : rows.text('span', tr => taskValue(pid, tr), {'data-publication': ''}));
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
        line.append(notes.text('span', tr => tr.t('task.timeline.accepted', {value: accepted.recorded_at === null || accepted.recorded_at === undefined
          ? tr.t('task.timeline.timeUnknown') : taskValue(accepted.recorded_at, tr)}), {'data-accepted-time': ''}));
      } else {
        line.append(notes.text('span', tr => tr.t('task.timeline.accepted', {value: taskValue(task.submitted_at, tr)}), {'data-accepted-time': ''}),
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
      head.add(head.text('p', taskText(TASK_STATE_TEXT, task.state), {'data-task-state': typeof task.state === 'string' ? task.state : ''}));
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
        const value = FACT_VALUES[key](task);
        const text = FACT_CODES[key] ? taskCodeText(value, ...FACT_CODES[key]) : tr => taskValue(value, tr);
        facts.append(head.text('p', tr => `${label(tr)}: ${text(tr)}`, {'data-fact': key, ...(FACT_CODES[key] ? rawValue(value) : {})}));
      }
      head.add(facts);
      const failure = task.failure, waiting = task.waiting;
      if (failure && !isUnreadable(failure)) head.add(head.text('p', taskText(TASK_CODE_TEXT, failure.code), {'data-failure-code': ''}));
      if (waiting && !isUnreadable(waiting)) head.add(head.text('p', taskText(TASK_CODE_TEXT, waiting.code), {'data-waiting-code': ''}));
      if (task.attempts_truncated === true) {
        head.add(head.text('p', tr => tr.t('task.attempts.truncated', {shown: Array.isArray(task.attempts) ? task.attempts.length : 0,
          count: taskValue(task.attempt_count, tr)}), {'data-attempts-truncated': ''}));
      }
      publications(task);
      interpretation(task.interpretation);
      discovery(task.discovery_history);
      allowance(task.daily_allowance);
      supplementation(task.supplementation);
    }
    function publications(task) {
      const section = head.make('section', {'data-task-publications': ''});
      section.append(head.text('h3', LABEL.publications));
      if (Array.isArray(task.publication_ids)) {
        for (const pid of task.publication_ids) {
          section.append(safeId(pid) ? head.value('a', pid, {href: `/knowledge/publications/${pid}?include_synthetic=yes`, 'data-publication-link': pid})
            : head.text('p', tr => taskValue(pid, tr)));
        }
      } else section.append(head.text('p', tr => taskValue(task.publication_ids, tr)));
      if (task.publications_truncated === true) {
        section.append(head.text('p', tr => tr.t('task.publications.truncated', {shown: Array.isArray(task.publication_ids) ? task.publication_ids.length : 0,
          count: taskValue(task.publication_count, tr)}), {'data-publications-truncated': ''}));
      }
      head.add(section);
    }
    function interpretation(value) {
      if (value === null || value === undefined) return;
      const section = head.make('section', {'data-task-interpretation': ''});
      section.append(head.text('h3', tr => tr.t('task.interpretation.title'), {'data-i18n': 'task.interpretation.title'}));
      if (isUnreadable(value)) {
        section.append(head.text('p', tr => taskValue(value, tr)));
        head.add(section);
        return;
      }
      const status = INTERPRETATION_STATUS[value.status];
      section.append(status ? head.text('span', status[1], {'data-i18n': status[0], 'data-interpretation-status': value.status})
        : head.text('span', tr => tr.t('task.value.unreadable'), {'data-interpretation-status': ''}));
      for (const [key, i18n, fn] of INTERPRETATION_COUNTS) {
        const line = head.make('p', {'data-interpretation-count': key});
        // The count is a sibling element of the label, so that a locale change patches only the label.
        line.append(head.text('span', fn, {'data-i18n': i18n}), head.text('span', tr => `: ${taskValue(value[key], tr)}`));
        section.append(line);
      }
      head.add(section);
    }
    function discovery(value) {
      if (value === null || value === undefined) return;
      const section = head.make('section', {'data-task-discovery': ''});
      section.append(head.text('h3', LABEL.discovery));
      if (isUnreadable(value)) section.append(head.text('p', tr => taskValue(value, tr)));
      else {
        section.append(head.text('p', tr => tr.t('task.discovery.decision', {value: taskValue(value.decision, tr)}), {'data-discovery': 'decision'}),
          head.text('p', tr => tr.t('task.discovery.reason', {value: taskValue(value.reason, tr)}), {'data-discovery': 'reason'}),
          head.text('p', tr => tr.t('task.discovery.decided', {value: taskValue(value.decided_at, tr)}), {'data-discovery': 'decided'}),
          head.text('p', tr => tr.t('task.discovery.processing', {value: taskValue(value.processing_complete, tr)}), {'data-discovery': 'processing'}),
          head.text('p', tr => tr.t('task.discovery.outcome', {value: taskValue(value.outcome, tr)}), {'data-discovery': 'outcome'}));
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
    function counts(section, title, value, name) {
      if (value === undefined) return;
      section.append(head.text('h4', title));
      if (value && typeof value === 'object' && !Array.isArray(value) && !isUnreadable(value)) {
        // Count names are codes of the data; they stay verbatim.
        for (const [key, count] of Object.entries(value)) section.append(head.text('p', tr => `${key}: ${taskValue(count, tr)}`, {[name]: key}));
      } else section.append(head.text('p', tr => taskValue(value, tr)));
    }
    function allowance(value) {
      if (value === null || value === undefined) return;
      const section = head.make('section', {'data-task-allowance': ''});
      section.append(head.text('h3', LABEL.allowance));
      if (isUnreadable(value)) section.append(head.text('p', tr => taskValue(value, tr)));
      else {
        section.append(head.text('p', tr => tr.t('task.allowance.day', {value: taskValue(value.accounting_day, tr)}), {'data-allowance': 'day'}),
          head.text('p', tr => tr.t('task.allowance.timezone', {value: taskValue(value.accounting_timezone, tr)}), {'data-allowance': 'timezone'}),
          head.text('p', tr => tr.t('task.allowance.limit', {value: taskValue(value.limit, tr)}), {'data-allowance': 'limit'}),
          head.text('p', tr => tr.t('task.allowance.used', {value: taskValue(value.used, tr)}), {'data-allowance': 'used'}),
          head.text('p', tr => tr.t('task.allowance.remaining', {value: taskValue(value.remaining, tr)}), {'data-allowance': 'remaining'}),
          head.text('p', tr => tr.t('task.allowance.enforcement', {value: taskValue(value.enforcement, tr)}), {'data-allowance': 'enforcement'}),
          head.text('p', LABEL.allowanceNote, {'data-allowance': 'note'}));
        counts(section, LABEL.counts, value.counts, 'data-allowance-count');
        counts(section, LABEL.occurrenceCounts, value.occurrence_counts, 'data-occurrence-count');
      }
      head.add(section);
    }
    function supplementation(value) {
      if (value === null || value === undefined) return;
      const section = head.make('section', {'data-task-supplementation': ''});
      section.append(head.text('h3', LABEL.supplementation));
      if (isUnreadable(value)) section.append(head.text('p', tr => taskValue(value, tr)));
      else {
        // State, decision and reason are owner codes: each renders through its catalog map (a shared code through TASK_CODE_TEXT);
        // `data-value` keeps the code itself, as `data-task-state` does.
        const state = taskCodeText(value.state, TASK_SUPPLEMENTATION_STATE_TEXT), decision = taskCodeText(value.decision, TASK_SUPPLEMENTATION_DECISION_TEXT);
        const reason = taskCodeText(value.reason, TASK_SUPPLEMENTATION_REASON_TEXT, TASK_CODE_TEXT);
        section.append(head.text('p', tr => tr.t('task.supplementation.state', {value: state(tr)}), {'data-supplementation': 'state', ...rawValue(value.state)}),
          head.text('p', tr => tr.t('task.supplementation.decision', {value: decision(tr)}), {'data-supplementation': 'decision', ...rawValue(value.decision)}),
          head.text('p', tr => tr.t('task.supplementation.reason', {value: reason(tr)}), {'data-supplementation': 'reason', ...rawValue(value.reason)}),
          head.text('p', tr => tr.t('task.supplementation.current', {value: taskValue(value.current_support_count, tr)})),
          head.text('p', tr => tr.t('task.supplementation.available', {value: taskValue(value.available_count, tr)})));
      }
      head.add(section);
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
