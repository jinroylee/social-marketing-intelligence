/** Scope review screen (S14 AC14): the proposal list (AR1), the scope review (AR2) with the approval (AC2) and submission (AC3)
 * commands, the new-enrichment form of an answer (AR3 and AC1) and the enrichment follow-up (AR4).
 *
 * Mount contract. The server shell (`views.research_shell`) renders one mount point:
 *   <section data-research data-research-view="VIEW" [ID_ATTRIBUTE="ID"] [data-include-synthetic="true"]>
 *   - VIEW `proposals` (GET /proposals): no ID attribute.
 *   - VIEW `proposal` (GET /proposals/{id}): `data-proposal-id`.
 *   - VIEW `enrichment-new` (GET /knowledge/answers/{id}/enrichment/new): `data-answer-id`. `data-include-synthetic="true"` is
 *     present only when the page query has `include_synthetic=yes`; then AR3 reads `?synthetic=true` and AC1 sends
 *     `include_synthetic: true`. Without it, AR3 reads `?synthetic=false` and AC1 sends no synthetic key.
 *   - VIEW `journey` (GET /assistant-enrichments/{id}): `data-journey-id`.
 *   The ID is the raw path segment. An ID that is not a canonical lowercase UUID, and an unknown VIEW, show the not-found text
 *   and send no request. The view does not change on the client: a link opens another server page.
 *
 * Screens build text nodes only: stored text never becomes markup. Every S14 value shows through `researchDisplay` with its
 * RESEARCH_DISPLAY entry of catalogs.mjs, so a code shows only as catalog text and stays in `data-value`. The open list page, the scope
 * review, the enrichment context and the follow-up revalidate through the shared freshness utility. The governed answer evidence (AR5) opens
 * in the shared inspector (workspace.mjs, `?scope=<proposal_id>`); this module shows no governed value.
 *
 * Commands use the shared transport: each deliberate click prepares one new command with a fresh request ID. A result that is
 * not known (a possible effect) keeps the command and offers to send the same request ID again; nothing is sent automatically.
 * `allowed_actions` only decides which controls show; the server checks authority again for each command.
 */
import {ERROR, RETRY} from './registry.mjs';
import {errorText} from './i18n.mjs';
import {UNAVAILABLE} from './freshness.mjs';
import {RESEARCH_DISPLAY, RESEARCH_FIELD_TEXT, RESEARCH_INTENT_TEXT, RESEARCH_ROUTE_DESCRIPTION_TEXT, isUnreadable, researchDisplay,
  researchDisplayAt, researchDisplayAttributes, routeDescriptionKey} from './catalogs.mjs';

const UUID = /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/;
/** A same-origin path without a scheme, host, `..` segment or markup characters (as the inspector). */
const SAFE_PATH = /^\/(?!\/)(?!.*\.\.)[A-Za-z0-9/_?=&.-]{0,500}$/;
const uuid = value => typeof value === 'string' && UUID.test(value);
const plain = value => value !== null && typeof value === 'object' && !Array.isArray(value);
/** The views of the mount contract and the ID attribute of each. */
export const VIEWS = Object.freeze({proposals: null, proposal: 'data-proposal-id', 'enrichment-new': 'data-answer-id', journey: 'data-journey-id'});
/** The gaps for which the form proposes `refresh` first; another gap proposes `fill` (as the retired form). */
const REFRESH_GAPS = Object.freeze(['stale_published_information', 'published_support_unavailable']);
const UNREADABLE = Object.freeze({state: 'unreadable'});

const L = Object.freeze({
  loading: tr => tr.t('research.loading'), notFound: tr => tr.t('research.notFound'), listTitle: tr => tr.t('research.list.title'),
  listLoading: tr => tr.t('research.list.loading'), empty: tr => tr.t('research.list.empty'), next: tr => tr.t('research.list.next'),
  list: tr => tr.t('research.link.list'), task: tr => tr.t('research.link.task'), proposal: tr => tr.t('research.link.proposal'),
  journey: tr => tr.t('research.link.journey'), answer: tr => tr.t('research.link.answer'), laterQuestion: tr => tr.t('research.link.laterQuestion'),
  completion: tr => tr.t('research.link.completion'), reviewTitle: tr => tr.t('research.proposal.title'),
  evidence: tr => tr.t('research.proposal.evidence'), digestNote: tr => tr.t('research.proposal.digestNote'),
  actionsNote: tr => tr.t('research.proposal.actionsNote'), confirm: tr => tr.t('research.approve.confirm'),
  approve: tr => tr.t('research.approve.button'), submitNote: tr => tr.t('research.submit.note'), submit: tr => tr.t('research.submit.button'),
  requestId: tr => tr.t('research.command.requestId'), uncertain: tr => tr.t('research.command.uncertain'),
  retrySame: tr => tr.t('research.command.retrySame'), enrichmentTitle: tr => tr.t('research.enrichment.title'),
  enrichmentNote: tr => tr.t('research.enrichment.note'), noGap: tr => tr.t('research.enrichment.noGap'),
  synthetic: tr => tr.t('research.enrichment.synthetic'), intent: tr => tr.t('research.enrichment.intent'),
  subjects: tr => tr.t('research.enrichment.subjects'), query: tr => tr.t('research.enrichment.query'), from: tr => tr.t('research.enrichment.from'),
  before: tr => tr.t('research.enrichment.before'), save: tr => tr.t('research.enrichment.save'), journeys: tr => tr.t('research.enrichment.journeys'),
  journeyTitle: tr => tr.t('research.journey.title'), answerNote: tr => tr.t('research.journey.answerNote'),
  pending: tr => tr.t('research.journey.pending'), noCompletion: tr => tr.t('research.journey.noCompletion'),
  serviceDown: tr => tr.t('error.unavailable'),
});

/** Read the mount contract: `{view, id, synthetic}`; `view` is 'invalid' for an unknown view, `id` 'invalid' for a malformed ID. */
export function readMount(mount) {
  const view = mount.getAttribute('data-research-view');
  if (typeof view !== 'string' || !Object.hasOwn(VIEWS, view)) return Object.freeze({view: 'invalid', id: null, synthetic: false});
  const attribute = VIEWS[view];
  const raw = attribute ? mount.getAttribute(attribute) : null;
  return Object.freeze({view, id: attribute ? (uuid(raw) ? raw : 'invalid') : null, synthetic: mount.getAttribute('data-include-synthetic') === 'true'});
}

/** The approval state code of a proposal (RESEARCH_APPROVAL_TEXT): `approval` is AR2 `approval` or AR1/AR3 `approved`, `task` is AR2
 * `task` or AR1/AR3 `task_id`. A value of a wrong type gives the unreadable value. */
export function approvalState(approval, task) {
  const present = value => value === null || value === undefined || value === false ? false
    : value === true || typeof value === 'string' || plain(value) && !isUnreadable(value) ? true : null;
  const approved = present(approval), started = present(task);
  if (approved === null || started === null) return UNREADABLE;
  return !approved ? 'not_approved' : started ? 'submitted' : 'approved';
}

/** The subject IDs of the form: one on each line, trimmed, empty lines left out (as the retired form). */
export function parseSubjects(text) {
  return String(text ?? '').split(/\r?\n/).map(line => line.trim()).filter(Boolean);
}

/** Classify a command result: `done`, `conflict` (409), `uncertain` (an effect is possible) or `refused`. */
export function commandOutcome(result) {
  if (result?.kind === 'command') return 'done';
  const error = result?.error;
  if (error?.retry_kind === RETRY.UNKNOWN_EXTERNAL_RESPONSE || error?.retry_kind === RETRY.EXACT_LOCAL_RESUME
      || error?.code === ERROR.UNAVAILABLE) return 'uncertain';
  return error?.code === ERROR.CONFLICT ? ERROR.CONFLICT : 'refused';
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
    /** An ID as text; any value that is not a string shows nothing. */
    value(tag, value, attributes) { const node = make(tag, attributes); node.textContent = typeof value === 'string' ? value : ''; return node; },
    clear() { self.drop(); mount.replaceChildren(); },
    drop() { labels = []; for (const child of children) child.drop(); children.clear(); },
    add(...nodes) { mount.append(...nodes); },
    part(tag, attributes) { const child = region(document, make(tag, attributes), translator); children.add(child); return child; },
    relabel() { for (const [node, fn] of labels) node.textContent = fn(translator); for (const child of children) child.relabel(); },
  };
  return self;
}

/** One "label: value" line of the field `key` of `data` (an S14 record of the schema kind `kind`). */
function fieldLine(part, kind, data, key, tag = 'p') {
  const shown = researchDisplayAt(kind, data, [key]), label = RESEARCH_FIELD_TEXT[key];
  return part.text(tag, tr => `${label(tr)}: ${shown.text(tr)}`, {'data-field': key, ...researchDisplayAttributes(shown)});
}
/** The approval state line of a proposal. */
function approvalLine(part, approval, task, tag = 'p') {
  const shown = researchDisplayAt(RESEARCH_DISPLAY.derived, {approval_state: approvalState(approval, task)}, ['approval_state']);
  const label = RESEARCH_FIELD_TEXT.approval_state;
  return part.text(tag, tr => `${label(tr)}: ${shown.text(tr)}`, {'data-field': 'approval_state', ...researchDisplayAttributes(shown)});
}
/** The error text of a refused read or command, and the S14 reason text when the error has a reason. */
function errorNodes(part, error) {
  const nodes = [part.text('p', tr => errorText(error, tr), {'data-error': typeof error?.code === 'string' ? error.code : ERROR.UNAVAILABLE})];
  if (typeof error?.reason === 'string') {
    const shown = researchDisplayAt(RESEARCH_DISPLAY.error, {reason: error.reason}, ['reason']);
    nodes.push(part.text('p', shown.text, {'data-research-reason': '', ...researchDisplayAttributes(shown)}));
  }
  return nodes;
}
function link(part, fn, href, name) { return part.text('a', fn, {href, 'data-link': name}); }

export function mountResearch({document, api, translator, freshness, location = globalThis.location, history = globalThis.history}) {
  const mount = document.querySelector('[data-research]');
  if (!mount) return Object.freeze({route() {}, close() {}});
  const ui = region(document, mount, translator);
  let closed = false;
  const setLang = () => mount.setAttribute('lang', translator.locale);
  const unsubscribe = translator.subscribe(() => { setLang(); ui.relabel(); });
  setLang();

  /** One command flow in `part`. `onDone(receipt)` runs after a recorded command; `links` names the receipt links to show. */
  function createCommand(part, {onDone, links}) {
    let busy = false;
    const RECEIPT = RESEARCH_DISPLAY.receipt;
    const showId = handle => part.add(part.text('span', L.requestId), part.value('code', handle.body.request_id, {'data-request-id': ''}));
    async function send(handle) {
      if (busy || closed) return null;
      busy = true;
      part.clear();
      part.mount.removeAttribute('data-command-state');
      showId(handle);
      const result = await api.request(handle);
      busy = false;
      if (closed) return null;
      part.clear();
      showId(handle);
      const outcome = commandOutcome(result);
      part.mount.setAttribute('data-command-state', outcome);
      if (outcome === 'done') {
        const receipt = plain(result.receipt) ? result.receipt : {};
        const status = researchDisplayAt(RECEIPT, receipt, ['status']);
        part.add(part.text('p', status.text, {'data-receipt': '', ...researchDisplayAttributes(status)}));
        if (links.includes('journey') && uuid(receipt.journey_id)) part.add(link(part, L.journey, `/assistant-enrichments/${receipt.journey_id}`, 'journey'));
        if (links.includes('proposal') && uuid(receipt.proposal_id)) part.add(link(part, L.proposal, `/proposals/${receipt.proposal_id}`, 'proposal'));
        if (links.includes('task') && uuid(receipt.task_id)) part.add(link(part, L.task, `/tasks/${receipt.task_id}`, 'task'));
        onDone(receipt);
        return outcome;
      }
      part.add(...errorNodes(part, result.error));
      if (outcome === 'uncertain') {
        const retry = part.text('button', L.retrySame, {type: 'button', 'data-retry-same': ''});
        retry.addEventListener('click', event => { event.preventDefault?.(); send(handle); });
        part.add(part.text('p', L.uncertain, {'data-uncertain': ''}), retry);
      }
      return outcome;
    }
    return Object.freeze({
      /** Prepare one new command (a fresh request ID) and send it; a body that the client cannot send shows the unavailable text. */
      submit(path, values) {
        if (busy || closed) return Promise.resolve(null);
        let handle;
        try { handle = api.command(path, values); } catch {
          part.clear();
          part.add(part.text('p', L.serviceDown, {'data-error': ERROR.UNAVAILABLE}));
          return Promise.resolve('refused');
        }
        return send(handle);
      },
      get busy() { return busy; },
    });
  }

  /** Open one source-free S14 read through freshness: `render(data)` on each read; a withhold clears `part` and shows the state
   * (`loading` is the text while no read has returned). */
  function openRead(key, path, part, render, onWithhold = () => {}, loading = L.loading) {
    let lastError = null;
    const view = freshness.open({key,
      read: async ({signal}) => {
        const response = await api.read(path, {signal});
        lastError = response.kind === 'error' ? response.error : null;
        return response;
      },
      show: data => render(plain(data) ? data : {}),
      withhold: outcome => {
        part.clear();
        onWithhold();
        if (outcome.reason === UNAVAILABLE && !('error' in outcome)) part.add(part.text('p', loading, {'data-research-state': 'loading'}));
        else if (outcome.reason === UNAVAILABLE && (outcome.error === ERROR.NOT_FOUND || outcome.error === ERROR.INVALID_REQUEST)) {
          part.add(part.text('p', L.notFound, {'data-research-state': 'not-found'}));
          if (typeof lastError?.reason === 'string') part.add(...errorNodes(part, lastError).slice(1));
        } else if (!['closed', 'navigation', 'invalidated'].includes(outcome.reason)) {
          part.add(...errorNodes(part, lastError ?? {code: outcome.error}));
        }
      }});
    view.refresh('explicit');
    return view;
  }

  /** The AR1 page of `cursor` (null: the first page) through one freshness view; a next-page click opens the view of the next page. */
  function openList() {
    const LIST = RESEARCH_DISPLAY.list;
    const results = ui.part('section', {'data-research-results': ''});
    ui.add(ui.text('h2', L.listTitle), results.mount);
    let view = null;
    function show(data) {
      results.clear();
      const items = Array.isArray(data.proposals) ? data.proposals : [];
      if (!items.length) results.add(results.text('p', L.empty, {'data-research-state': 'empty'}));
      const list = results.make('ul', {'data-proposal-list': ''});
      for (const item of items) {
        const id = uuid(item?.proposal_id) ? item.proposal_id : '';
        const row = results.make('li', {'data-proposal-row': '', 'data-proposal-id': id});
        row.append(id ? results.value('a', id, {href: `/proposals/${id}`, 'data-proposal-link': ''})
          : results.text('span', researchDisplayAt(LIST, item, ['proposal_id']).text));
        for (const key of ['created_at', 'purpose', 'intent', 'route']) row.append(fieldLine(results, LIST, item, key, 'span'));
        row.append(approvalLine(results, item?.approved, item?.task_id, 'span'));
        if (uuid(item?.task_id)) row.append(link(results, L.task, `/tasks/${item.task_id}`, 'task'));
        list.append(row);
      }
      results.add(list);
      const next = data.next_cursor;
      if (uuid(next)) {
        const more = results.text('button', L.next, {type: 'button', 'data-next-page': ''});
        more.addEventListener('click', event => { event.preventDefault?.(); open(next); });
        results.add(more);
      }
    }
    function open(cursor) {
      view?.close();
      view = openRead(`proposals:${cursor ?? 'first'}`, cursor === null ? '/proposals' : `/proposals?cursor=${cursor}`, results, show, () => {},
        L.listLoading);
    }
    open(null);
    return {close() { view?.close(); view = null; }, get view() { return view; }};
  }

  function openProposal(id) {
    const PROPOSAL = RESEARCH_DISPLAY.proposal;
    const head = ui.part('section', {'data-research-review': ''});
    const actions = ui.part('section', {'data-research-actions': ''});
    const status = ui.part('div', {'data-command-status': ''});
    ui.add(link(ui, L.list, '/proposals', 'list'), ui.text('h2', L.reviewTitle), ui.value('p', id, {'data-proposal-id': id}),
      head.mount, actions.mount, status.mount);
    // The controls rebuild only when the allowed actions, the digest or the approval change, so a revalidation keeps a checked box.
    let actionKey = null;
    const command = createCommand(status, {links: ['task'], onDone: () => { actionKey = null; view.refresh('explicit'); }});

    function review(data) {
      head.clear();
      head.add(approvalLine(head, data.approval, data.task));
      for (const key of Object.keys(PROPOSAL.fields)) if (Object.hasOwn(data, key)) head.add(fieldLine(head, PROPOSAL, data, key));
      const description = routeDescriptionKey(data);
      head.add(head.text('p', RESEARCH_ROUTE_DESCRIPTION_TEXT[description], {'data-route-description': description}));
      if (data.references_truncated === true) {
        const count = researchDisplayAt(PROPOSAL, data, ['reference_count']);
        head.add(head.text('p', tr => tr.t('research.proposal.referencesTruncated', {shown: Array.isArray(data.references) ? data.references.length : 0,
          count: count.text(tr)}), {'data-references-truncated': ''}));
      }
      head.add(head.text('p', L.digestNote, {'data-digest-note': ''}));
      const links = head.make('nav', {'data-research-links': ''});
      if (uuid(data.journey_id)) links.append(link(head, L.journey, `/assistant-enrichments/${data.journey_id}`, 'journey'));
      if (uuid(data.answer_id)) links.append(link(head, L.answer, `/knowledge/answers/${data.answer_id}`, 'answer'));
      if (plain(data.task) && uuid(data.task.task_id)) links.append(link(head, L.task, `/tasks/${data.task.task_id}`, 'task'));
      head.add(links);
      if (data.kind === 'journey') {
        const open = head.text('button', L.evidence, {type: 'button', 'data-open-evidence': ''});
        open.addEventListener('click', event => {
          event.preventDefault?.();
          const url = new URL(location.href);
          url.searchParams.set('scope', id);
          history.pushState(null, '', url.pathname + url.search);
        });
        head.add(open);
      }
    }
    function controls(data) {
      const allowed = Array.isArray(data.allowed_actions) ? data.allowed_actions : [];
      const digest = typeof data.scope_digest === 'string' ? data.scope_digest : null;
      const approvalId = plain(data.approval) && uuid(data.approval.approval_id) ? data.approval.approval_id : null;
      const key = [allowed.join(' '), digest, approvalId].join('|');
      if (key === actionKey || command.busy) return;
      actionKey = key;
      actions.clear();
      if (digest === null) return;
      const approve = allowed.includes('approve'), submit = allowed.includes('submit') && approvalId !== null;
      if (!approve && !submit) return;
      actions.add(actions.text('p', L.actionsNote, {'data-actions-note': ''}));
      if (approve) {
        // The approval needs an explicit human confirmation; the box starts unchecked and the button stays disabled until it is checked.
        const box = actions.make('input', {type: 'checkbox', 'data-approve-confirm': ''});
        box.checked = false;
        const label = actions.make('label');
        label.append(box, actions.text('span', L.confirm));
        const button = actions.text('button', L.approve, {type: 'button', 'data-approve': '', disabled: ''});
        box.addEventListener('change', () => { if (box.checked === true) button.removeAttribute('disabled'); else button.setAttribute('disabled', ''); });
        button.addEventListener('click', event => {
          event.preventDefault?.();
          if (box.checked !== true) return;
          command.submit(`/proposals/${id}/approval`, {payload: {scope_digest: digest, confirmed: true}});
        });
        actions.add(label, button);
      }
      if (submit) {
        const button = actions.text('button', L.submit, {type: 'button', 'data-submit': ''});
        button.addEventListener('click', event => {
          event.preventDefault?.();
          command.submit(`/proposals/${id}/submission`, {payload: {scope_digest: digest, approval_id: approvalId}});
        });
        actions.add(actions.text('p', L.submitNote, {'data-submit-note': ''}), button);
      }
    }
    const view = openRead(`proposal:${id}`, `/proposals/${id}`, head, data => { review(data); controls(data); },
      () => { actions.clear(); actionKey = null; });
    return {close() { view.close(); }, get view() { return view; }};
  }

  function openEnrichment(id, synthetic) {
    const CONTEXT = RESEARCH_DISPLAY.enrichments, JOURNEY = CONTEXT.fields.journeys.item, INTENT = RESEARCH_DISPLAY.list.fields.intent;
    const context = ui.part('section', {'data-research-context': ''});
    const form = ui.part('form', {'data-research-form': ''});
    const status = ui.part('div', {'data-command-status': ''});
    ui.add(ui.text('h2', L.enrichmentTitle), ui.text('p', L.enrichmentNote));
    if (synthetic) ui.add(ui.text('p', L.synthetic, {'data-synthetic-note': ''}));
    ui.add(context.mount, form.mount, status.mount);
    // The form is built once: a revalidation, a locale change or a refused command keeps every draft value.
    const intent = form.make('select', {name: 'intent', 'data-input': 'intent'});
    for (const value of Object.keys(RESEARCH_INTENT_TEXT)) intent.append(form.text('option', researchDisplay(INTENT, value).text, {value}));
    intent.value = 'fill';
    let intentChosen = false;
    intent.addEventListener('change', () => { intentChosen = true; });
    const subjects = form.make('textarea', {name: 'subject_ids', 'data-input': 'subject_ids'});
    const query = form.make('input', {type: 'text', name: 'search_query', 'data-input': 'search_query'});
    const from = form.make('input', {type: 'text', name: 'published_from', 'data-input': 'published_from'});
    const before = form.make('input', {type: 'text', name: 'published_before', 'data-input': 'published_before'});
    for (const control of [subjects, query, from, before]) control.value = '';
    for (const [fn, control] of [[L.intent, intent], [L.subjects, subjects], [L.query, query], [L.from, from], [L.before, before]]) {
      const label = form.make('label');
      label.append(form.text('span', fn), control);
      form.add(label);
    }
    // Saving waits for a read that shows a knowledge gap; the server checks the gap again.
    const save = form.text('button', L.save, {type: 'button', 'data-save': '', disabled: ''});
    form.add(save);
    const command = createCommand(status, {links: ['journey', 'proposal'], onDone: () => view.refresh('explicit')});
    save.addEventListener('click', event => {
      event.preventDefault?.();
      if (save.hasAttribute('disabled')) return;
      // The query and the window stay exact literals; the server validates them (S14 E07, E08).
      const payload = {intent: String(intent.value), subject_ids: parseSubjects(subjects.value), search_query: String(query.value ?? ''),
        published_from: String(from.value ?? ''), published_before: String(before.value ?? '')};
      if (synthetic) payload.include_synthetic = true;
      command.submit(`/answers/${id}/enrichments`, {payload});
    });

    function show(data) {
      context.clear();
      context.add(fieldLine(context, CONTEXT, data, 'gap'));
      const gap = typeof data.gap === 'string' ? data.gap : null;
      if (gap === null) context.add(context.text('p', L.noGap, {'data-no-gap': ''}));
      if (gap === null) save.setAttribute('disabled', ''); else save.removeAttribute('disabled');
      if (gap !== null && !intentChosen) intent.value = REFRESH_GAPS.includes(gap) ? 'refresh' : 'fill';
      const section = context.make('section', {'data-research-journeys': ''});
      section.append(context.text('h3', L.journeys), fieldLine(context, CONTEXT, data, 'journey_count'));
      const journeys = Array.isArray(data.journeys) ? data.journeys : [];
      const list = context.make('ul');
      for (const journey of journeys) {
        const row = context.make('li', {'data-journey-row': uuid(journey?.journey_id) ? journey.journey_id : ''});
        row.append(uuid(journey?.journey_id) ? context.value('a', journey.journey_id, {href: `/assistant-enrichments/${journey.journey_id}`, 'data-link': 'journey'})
          : context.text('span', researchDisplayAt(JOURNEY, journey, ['journey_id']).text));
        row.append(fieldLine(context, JOURNEY, journey, 'created_at', 'span'), approvalLine(context, journey?.approved, journey?.task_id, 'span'));
        if (uuid(journey?.proposal_id)) row.append(link(context, L.proposal, `/proposals/${journey.proposal_id}`, 'proposal'));
        if (uuid(journey?.task_id)) row.append(link(context, L.task, `/tasks/${journey.task_id}`, 'task'));
        list.append(row);
      }
      section.append(list);
      if (data.journeys_truncated === true) {
        const count = researchDisplayAt(CONTEXT, data, ['journey_count']);
        section.append(context.text('p', tr => tr.t('research.enrichment.journeysTruncated', {shown: journeys.length, count: count.text(tr)}),
          {'data-journeys-truncated': ''}));
      }
      context.add(section);
    }
    const view = openRead(`answer:${id}`, `/answers/${id}/enrichments?synthetic=${synthetic}`, context, show, () => save.setAttribute('disabled', ''));
    return {close() { view.close(); }, get view() { return view; }};
  }

  function openJourney(id) {
    const JOURNEY = RESEARCH_DISPLAY.journey;
    const head = ui.part('section', {'data-research-journey': ''});
    ui.add(link(ui, L.list, '/proposals', 'list'), ui.text('h2', L.journeyTitle), ui.value('p', id, {'data-journey-id': id}), head.mount);
    function show(data) {
      head.clear();
      for (const key of Object.keys(JOURNEY.fields)) {
        if (key === 'later_question_href' || key === 'answer_href') continue;
        if (key === 'pending_scope' && (data.pending_scope === null || data.pending_scope === undefined)) continue;
        if (Object.hasOwn(data, key)) head.add(fieldLine(head, JOURNEY, data, key));
      }
      if (data.pending_scope !== null && data.pending_scope !== undefined) head.add(head.text('p', L.pending, {'data-pending-scope': ''}));
      if (plain(data.task) && (data.completion === null || data.completion === undefined)) head.add(head.text('p', L.noCompletion, {'data-no-completion': ''}));
      head.add(head.text('p', L.answerNote, {'data-answer-note': ''}));
      const links = head.make('nav', {'data-research-links': ''});
      if (typeof data.answer_href === 'string' && SAFE_PATH.test(data.answer_href)) {
        // The answer page reads synthetic support only when it is asked to, as the saved choice of this follow-up.
        links.append(link(head, L.answer, data.include_synthetic === true ? `${data.answer_href}?include_synthetic=yes` : data.answer_href, 'answer'));
      }
      if (typeof data.later_question_href === 'string' && SAFE_PATH.test(data.later_question_href)) {
        links.append(link(head, L.laterQuestion, data.later_question_href, 'later-question'));
      }
      if (uuid(data.proposal_id)) links.append(link(head, L.proposal, `/proposals/${data.proposal_id}`, 'proposal'));
      if (plain(data.task) && uuid(data.task.task_id)) links.append(link(head, L.task, `/tasks/${data.task.task_id}`, 'task'));
      if (plain(data.completion) && uuid(data.completion.event_id)) links.append(link(head, L.completion, `/inbox/${data.completion.event_id}`, 'completion'));
      head.add(links);
    }
    const view = openRead(`journey:${id}`, `/assistant-enrichments/${id}`, head, show);
    return {close() { view.close(); }, get view() { return view; }};
  }

  const selected = readMount(mount);
  mount.setAttribute('data-research-mode', selected.view);
  let screen = null;
  if (selected.view === 'invalid' || selected.id === 'invalid') ui.add(ui.text('p', L.notFound, {'data-research-state': 'not-found'}));
  else if (selected.view === 'proposals') screen = openList();
  else if (selected.view === 'proposal') screen = openProposal(selected.id);
  else if (selected.view === 'enrichment-new') screen = openEnrichment(selected.id, selected.synthetic);
  else screen = openJourney(selected.id);
  return Object.freeze({
    // The view is fixed by the server page; a query change (for example the `scope` inspector key) needs no work here.
    route() {},
    get screen() { return screen; },
    close() { closed = true; unsubscribe(); screen?.close(); screen = null; },
  });
}
