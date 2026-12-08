/** Result screens of the campaign decisions (S12 AC13): the comparison view with the
 * curation dialog (R13, R6), the shortlist view (R14, R7) and the regeneration offer
 * view (R15, R8).
 *
 * The comparison and shortlist views each open one freshness view (`comparison:<uuid>`,
 * `shortlist:<uuid>`) and build governed values only in its `show` callback; `withhold`
 * removes all of them. The curation draft holds only person input, candidate IDs,
 * support IDs and unknown codes, so it stays when governed values clear.
 */
import {ERROR} from './registry.mjs';
import {UNAVAILABLE} from './freshness.mjs';
import {reasonText} from './catalogs.mjs';
import {
  COVERAGE_REASON_TEXT, DISPOSITION_TEXT, EMPTY_REASON_TEXT, EXECUTION_TEXT, JUDGMENT_TEXT, LABEL, METHOD_LABEL_TEXT, METHOD_TEXT, OUTCOME_TEXT,
  STATUS_TEXT, SUPPORT_TEXT, UNREADABLE_TEXT, VIEW_STATE_TEXT, codeText,
} from './decision-text.mjs';
import {criteriaList} from './decision-briefs.mjs';
import {createCommand, errorNodes, headsLine, readHeads} from './decision-ui.mjs';

const isUnreadable = value => value !== null && typeof value === 'object' && value.state === 'unreadable';
const notFound = part => part.text('p', VIEW_STATE_TEXT['not-found'], {'data-view-state': 'not-found'});

/** The full unknown list of a comparison candidate (wire table, R6 `acknowledged_unknowns`):
 * its `unknowns`, then `criterion:<id>` for each judgment with state `unknown`, in criteria order. */
export function fullUnknowns(candidate) {
  const judgments = Array.isArray(candidate.judgments) ? candidate.judgments : [];
  return [...(Array.isArray(candidate.unknowns) ? candidate.unknowns : []),
    ...judgments.filter(judgment => judgment.state === 'unknown').map(judgment => `criterion:${judgment.criterion_id}`)];
}

/** The saved acknowledgements of one R14 selected item: its `acknowledged_unknowns`, then `criterion:<id>` for each
 * judgment reference with `acknowledged` true, in criteria order (S12-R1-C8: R14 sends each criterion code on its judgment). */
export function savedAcknowledged(item) {
  const rationale = Array.isArray(item.rationale) ? item.rationale : [];
  return [...(Array.isArray(item.acknowledged_unknowns) ? item.acknowledged_unknowns : []),
    ...rationale.filter(judgment => judgment.acknowledged === true).map(judgment => `criterion:${judgment.criterion_id}`)];
}

/** Every selected item of one shortlist revision: R14 page by page (at most 23 items for each page) in rank order.
 * The result is `{kind: 'read', selected}` or the first response that is not a read. */
export async function readAllSelected(api, shortlistId) {
  const selected = [];
  let cursor = null;
  for (;;) {
    const response = await api.read(`/shortlists/${shortlistId}?limit=23` + (cursor === null ? '' : `&cursor=${encodeURIComponent(cursor)}`));
    if (response.kind !== 'read' || !Array.isArray(response.data.selected)) return response;
    selected.push(...response.data.selected);
    if (typeof response.data.next_cursor !== 'string') return {kind: 'read', selected};
    cursor = response.data.next_cursor;
  }
}

/** The support IDs that a person can cite for a candidate: each judgment support ID once, in criteria order. */
export function supportChoices(candidate) {
  const judgments = Array.isArray(candidate.judgments) ? candidate.judgments : [];
  return [...new Set(judgments.flatMap(judgment => judgment.support_ids ?? []))];
}

/** An ordered curation draft. Order is the selection order; `move` changes it. No draft is saved on the server. */
export function createCuration() {
  const items = [];
  const find = id => items.findIndex(item => item.candidate_id === id);
  return Object.freeze({
    get items() { return items; },
    has: id => find(id) >= 0,
    select(candidate) {
      if (find(candidate.candidate_id) >= 0) return;
      items.push({candidate_id: candidate.candidate_id, reason: '', support_ids: [], choices: supportChoices(candidate),
        acknowledged_unknowns: fullUnknowns(candidate)});
    },
    /** Start from the saved selections of the source revision, in their saved order, before any later choice.
     * Only IDs and unknown codes are kept; each reason starts empty, because a person writes it. */
    seed(saved) {
      const fresh = saved.filter(item => typeof item?.candidate_id === 'string' && find(item.candidate_id) < 0).map(item => {
        const supportIds = Array.isArray(item.support_ids) ? [...item.support_ids] : [];
        return {candidate_id: item.candidate_id, reason: '', support_ids: supportIds, choices: [...supportIds],
          acknowledged_unknowns: savedAcknowledged(item)};
      });
      items.unshift(...fresh);
    },
    /** Take the current support choices and full unknown list of a selected candidate from its comparison item. */
    attach(candidate) {
      const item = items[find(candidate.candidate_id)];
      if (!item) return false;
      item.choices = supportChoices(candidate);
      item.acknowledged_unknowns = fullUnknowns(candidate);
      item.support_ids = item.support_ids.filter(id => item.choices.includes(id));
      return true;
    },
    remove(id) { const index = find(id); if (index >= 0) items.splice(index, 1); },
    move(id, delta) {
      const index = find(id), next = index + delta;
      if (index < 0 || next < 0 || next >= items.length) return;
      const [item] = items.splice(index, 1);
      items.splice(next, 0, item);
    },
    setReason(id, text) { const item = items[find(id)]; if (item) item.reason = text; },
    cite(id, supportId, on) {
      const item = items[find(id)];
      if (!item) return;
      item.support_ids = on ? [...new Set([...item.support_ids, supportId])] : item.support_ids.filter(value => value !== supportId);
      item.support_ids.sort((a, b) => item.choices.indexOf(a) - item.choices.indexOf(b));
    },
    /** The R6 payload; an empty reason is null. */
    payload(confirmed) {
      return {selections: items.map(item => ({candidate_id: item.candidate_id, reason: item.reason === '' ? null : item.reason,
        support_ids: [...item.support_ids], acknowledged_unknowns: [...item.acknowledged_unknowns]})), confirmed};
    },
  });
}

/** A freshness read that keeps `allowed_actions` beside the data, so `show` gets both from one response. */
const withActions = response => response.kind === 'error' ? response : {...response, data: {body: response.data, actions: response.allowed_actions}};

/** Map a freshness withhold outcome to a view state. */
export function withheldView(outcome) {
  if (outcome.reason === 'expired') return 'stale';
  if (outcome.reason === UNAVAILABLE && outcome.error === ERROR.NOT_FOUND) return 'not-found';
  if (outcome.reason === UNAVAILABLE && !('error' in outcome)) return 'loading';
  return UNAVAILABLE;
}

function governedView(ctx, part, {key, path, render}) {
  const view = ctx.freshness.open({key,
    read: async ({signal}) => withActions(await ctx.api.read(path(), {signal})),
    show: ({body, actions}) => {
      part.clear();
      part.mount.setAttribute('data-view-state', 'available');
      render(body, actions);
    },
    withhold: outcome => {
      part.clear();
      const state = withheldView(outcome);
      part.mount.setAttribute('data-view-state', state);
      part.add(part.text('p', VIEW_STATE_TEXT[state], {'data-state-text': state}));
    }});
  view.refresh('explicit');
  return view;
}

function limitsList(part, statement) {
  const limits = Array.isArray(statement?.limits) ? statement.limits : [];
  const list = part.make('ul', {'data-limits': ''});
  for (const limit of limits) list.append(part.code(limit));
  return [part.text('h4', LABEL.limits), list];
}

/** The comparison view: one candidate page (R13) with criteria at the top and judgments by criterion ID.
 * With a `shortlist` key it adds the curation dialog for R6 on that source shortlist. */
export function openComparison(ctx, query) {
  const {ui, api} = ctx;
  if (query.comparison === null || query.comparison === 'invalid' || query.shortlist === 'invalid' || query.campaign === 'invalid') {
    ui.add(notFound(ui));
    return {close() {}};
  }
  let closed = false, page = 0, campaignId = query.campaign;
  const cursors = [null];
  const curation = query.shortlist ? createCuration() : null;
  const governed = ui.part('section', {'data-governed': 'comparison', 'aria-live': 'polite'});
  const dialog = curation ? ui.part('section', {'data-curation': '', role: 'dialog'}) : null;
  ui.add(ui.text('h2', LABEL.comparison), governed.mount, ...(dialog ? [dialog.mount] : []));
  let renderCuration = () => {}, shown = [];
  const boxes = new Map();

  function render(data, actions) {
    campaignId = data.campaign_id ?? campaignId;
    const criteria = Array.isArray(data.criteria) ? data.criteria : [];
    const labels = new Map(criteria.map(item => [item.criterion_id, item.label]));
    governed.add(governed.code(data.comparison_id, {'data-comparison-id': ''}),
      governed.text('span', tr => tr.t('decisions.briefVersion', {version: data.brief_version})),
      governed.code(data.source_mode), governed.code(data.method_version), governed.code(data.prepared_by), governed.code(data.actor_kind),
      governed.value('small', data.prepared_at));
    if (data.criteria_interpretation_id) governed.add(governed.text('span', LABEL.interpretation), governed.code(data.criteria_interpretation_id, {'data-interpretation-id': ''}));
    if (data.brief_id && campaignId) {
      governed.add(ctx.link(governed, actions.includes('recommend') ? LABEL.recommendFromBrief : LABEL.openBrief,
        {view: 'interpretation', campaign: campaignId, brief: data.brief_id}, {'data-open-brief': ''}));
    }
    governed.add(governed.text('h3', LABEL.criteria), criteriaList(governed, criteria, {'data-criteria-top': ''}));
    const coverage = data.coverage;
    if (isUnreadable(coverage)) governed.add(governed.text('p', codeText(UNREADABLE_TEXT, coverage.code), {'data-unreadable': 'coverage'}));
    else if (coverage) {
      governed.add(governed.text('p', tr => tr.t('decisions.candidateCount', {count: coverage.candidate_count ?? 0}), {'data-candidate-count': String(coverage.candidate_count ?? '')}));
    }
    governed.add(...limitsList(governed, data.result_statement));
    const list = governed.make('ol', {'data-candidates': ''});
    boxes.clear();
    const candidates = Array.isArray(data.candidates) ? data.candidates : [];
    let attached = false;
    shown = candidates;
    for (const candidate of candidates) {
      const entry = governed.part('li', {'data-candidate-id': candidate.candidate_id ?? '', 'data-position': String(candidate.position ?? '')});
      entry.add(entry.text('strong', tr => tr.t('decisions.position', {position: (candidate.position ?? 0) + 1})), entry.code(candidate.candidate_id));
      if (isUnreadable(candidate)) { entry.add(entry.text('p', codeText(UNREADABLE_TEXT, candidate.code), {'data-unreadable': 'candidate'})); list.append(entry.mount); continue; }
      const key = candidate.account_key;
      if (key) entry.add(entry.value('span', `${key.platform} · ${key.namespace} · ${key.native_id}`, {'data-field': 'account_key'}));
      entry.add(entry.code(candidate.origin), entry.text('span', codeText(SUPPORT_TEXT, candidate.support_state), {'data-support-state': candidate.support_state ?? ''}),
        entry.code(candidate.assessment));
      if (isUnreadable(candidate.judgments)) entry.add(entry.text('p', codeText(UNREADABLE_TEXT, candidate.judgments.code), {'data-unreadable': 'judgments'}));
      else if (Array.isArray(candidate.judgments)) {
        const judgments = entry.make('ul', {'data-judgments': ''});
        for (const judgment of candidate.judgments) {
          const row = entry.part('li', {'data-judgment': judgment.criterion_id ?? '', 'data-state': judgment.state ?? ''});
          row.add(row.value('span', labels.get(judgment.criterion_id) ?? judgment.criterion_id, {'data-field': 'criterion'}),
            row.text('span', codeText(JUDGMENT_TEXT, judgment.state)), row.code(judgment.review_status));
          for (const id of judgment.support_ids ?? []) row.add(row.code(id, {'data-support-id': ''}));
          judgments.append(row.mount);
        }
        entry.add(judgments);
      }
      if (Array.isArray(candidate.unknowns)) entry.add(entry.text('small', LABEL.unknowns), entry.value('span', candidate.unknowns.join(', '), {'data-field': 'unknowns'}));
      if (Array.isArray(candidate.observation_ids)) entry.add(entry.text('small', LABEL.observations), entry.value('span', candidate.observation_ids.join(', '), {'data-field': 'observation_ids'}));
      if (Array.isArray(candidate.source_dates)) {
        for (const date of candidate.source_dates) entry.add(date?.captured_at ? entry.value('small', date.captured_at, {'data-field': 'captured_at'}) : entry.text('small', LABEL.unknownDate));
      }
      if (candidate.truncated_fields?.length) entry.add(entry.text('small', LABEL.shortened));
      if (actions.includes('inspect_candidate') && candidate.candidate_id) {
        entry.add(ctx.link(entry, LABEL.inspectEvidence, {...query, candidate: candidate.candidate_id}, {'data-inspect': candidate.candidate_id}));
      }
      if (curation && candidate.candidate_id) {
        if (curation.attach(candidate)) attached = true;
        const box = entry.checkbox(curation.has(candidate.candidate_id), on => {
          if (on) curation.select(candidate); else curation.remove(candidate.candidate_id);
          renderCuration();
        }, {'data-select': candidate.candidate_id});
        boxes.set(candidate.candidate_id, box);
        entry.add(entry.field(LABEL.select, box));
      }
      list.append(entry.mount);
    }
    governed.add(list);
    if (attached) renderCuration();
    const pager = governed.part('nav', {'data-pager': ''});
    if (page > 0) pager.add(pager.button(LABEL.previous, () => { page--; view.refresh('explicit'); }, {'data-previous': ''}));
    if (data.next_cursor) pager.add(pager.button(LABEL.next, () => { cursors[page + 1] = data.next_cursor; page++; view.refresh('explicit'); }, {'data-next': ''}));
    governed.add(pager.mount);
  }

  const view = governedView(ctx, governed, {key: `comparison:${query.comparison}`, render,
    path: () => cursors[page] === null ? `/comparisons/${query.comparison}` : `/comparisons/${query.comparison}?cursor=${encodeURIComponent(cursors[page])}`});

  if (curation) {
    let heads = null, confirmed = false;
    dialog.add(dialog.text('h3', LABEL.curation), dialog.text('p', LABEL.curationHelp), dialog.code(query.shortlist, {'data-source-shortlist': ''}));
    const headsPart = dialog.part('div', {'data-heads-part': ''});
    const list = dialog.part('ol', {'data-curation-list': ''});
    const hint = dialog.part('p', {'data-confirm-hint': ''});
    const actions = dialog.part('div', {'data-curation-actions': ''});
    dialog.add(headsPart.mount, list.mount);
    const loadHeads = async () => {
      if (!campaignId) return;
      heads = await readHeads(api, campaignId);
      if (closed) return;
      headsPart.clear();
      if (heads.kind === 'heads') headsPart.add(headsLine(headsPart, heads));
      else headsPart.add(...errorNodes(headsPart, heads.error));
      headsPart.add(headsPart.button(LABEL.reload, loadHeads, {'data-reload': ''}));
    };
    renderCuration = () => {
      list.clear();
      if (!curation.items.length) list.add(list.text('p', LABEL.emptySelection, {'data-empty-selection': ''}));
      curation.items.forEach((item, index) => {
        const row = list.part('li', {'data-curated': item.candidate_id, 'data-position': String(index)});
        row.add(row.text('strong', tr => tr.t('decisions.position', {position: index + 1})), row.code(item.candidate_id),
          row.button(LABEL.moveUp, () => { curation.move(item.candidate_id, -1); renderCuration(); }, {'data-move-up': ''}),
          row.button(LABEL.moveDown, () => { curation.move(item.candidate_id, 1); renderCuration(); }, {'data-move-down': ''}),
          row.button(LABEL.removeRow, () => {
            curation.remove(item.candidate_id);
            const box = boxes.get(item.candidate_id);
            if (box) box.checked = false;
            renderCuration();
          }, {'data-remove': ''}),
          row.field(LABEL.reason, row.input(item.reason, value => curation.setReason(item.candidate_id, value), {rows: '2', 'data-input': 'reason'})));
        const support = row.part('fieldset', {'data-support': ''});
        support.add(support.text('legend', LABEL.support));
        if (!item.choices.length) support.add(support.text('p', LABEL.noSupport));
        for (const id of item.choices) {
          support.add(support.field(tr => id, support.checkbox(item.support_ids.includes(id), on => curation.cite(item.candidate_id, id, on), {'data-cite': id})));
        }
        row.add(support.mount, row.text('small', LABEL.acknowledged), row.value('span', item.acknowledged_unknowns.join(', '), {'data-acknowledged': ''}));
        list.add(row.mount);
      });
    };
    renderCuration();
    (async () => {
      const source = await readAllSelected(api, query.shortlist);
      if (closed || source.kind !== 'read') return;
      curation.seed(source.selected);
      for (const candidate of shown) if (candidate?.candidate_id && !isUnreadable(candidate)) curation.attach(candidate);
      for (const item of curation.items) { const box = boxes.get(item.candidate_id); if (box) box.checked = true; }
      renderCuration();
    })();
    const command = createCommand(actions, api, {onDone: receipt => {
      if (receipt.shortlist_id) ctx.go({view: 'shortlist', campaign: campaignId, shortlist: receipt.shortlist_id});
    }});
    actions.add(actions.field(LABEL.confirm, actions.checkbox(false, on => { confirmed = on; }, {'data-confirm': ''})),
      actions.button(LABEL.saveCuration, () => {
        hint.clear();
        if (!confirmed) { hint.add(hint.text('span', LABEL.confirmRequired)); return null; }
        return command.submit(`/shortlists/${query.shortlist}/curations`, {target: null,
          expectedHead: heads?.kind === 'heads' ? heads.shortlist_version : null, payload: curation.payload(true)});
      }, {'data-submit': 'curation'}));
    dialog.add(hint.mount, actions.mount);
    loadHeads();
  }
  return {curation, close() { closed = true; view.close(); }};
}

/** The shortlist view (R14): one page of selected items with labels from the criteria at the top, the disposition,
 * the R7 retry and successor links. */
export function openShortlist(ctx, query) {
  const {ui, api} = ctx;
  if (query.shortlist === null || query.shortlist === 'invalid' || query.campaign === 'invalid') { ui.add(notFound(ui)); return {close() {}}; }
  let page = 0;
  const cursors = [null];
  const commands = ui.part('section', {'data-shortlist-commands': ''});
  const governed = ui.part('section', {'data-governed': 'shortlist', 'aria-live': 'polite'});
  ui.add(ui.text('h2', LABEL.shortlist), commands.mount, governed.mount);
  let view = null;
  const admission = createCommand(commands, api, {onDone: () => view?.refresh('explicit')});

  function render(data, actions) {
    const campaign = data.campaign_id ?? query.campaign;
    governed.add(governed.text('h3', tr => tr.t('decisions.shortlistVersion', {version: data.version})),
      governed.text('span', codeText(STATUS_TEXT, data.status), {'data-status': data.status ?? ''}),
      governed.text('small', tr => tr.t('decisions.recorded', {actor: data.recorded_by, at: data.recorded_at})),
      governed.text('span', tr => tr.t('decisions.currentVersion', {version: data.current_shortlist_version ?? '—'})));
    const method = governed.part('div', {'data-method': ''});
    method.add(method.text('strong', codeText(METHOD_LABEL_TEXT, data.method_label), {'data-method-label': data.method_label ?? ''}),
      method.code(data.method_version), method.text('span', LABEL.order), method.code(data.ordering, {'data-ordering': ''}),
      method.text('span', LABEL.producer), method.code(data.producer?.actor_id, {'data-producer': ''}), method.code(data.producer?.kind, {'data-producer-kind': ''}));
    governed.add(method.mount);
    const brief = governed.part('div', {'data-constraints': ''});
    const profile = data.executable_profile;
    brief.add(brief.text('h4', LABEL.brief));
    if (isUnreadable(profile)) brief.add(brief.text('p', codeText(UNREADABLE_TEXT, profile.code), {'data-unreadable': 'profile'}));
    else if (profile) {
      brief.add(brief.text('span', tr => tr.t('decisions.briefVersion', {version: profile.brief_version ?? '—'}), {'data-brief-version': String(profile.brief_version ?? '')}),
        criteriaList(brief, Array.isArray(data.criteria) ? data.criteria : [], {'data-human-criteria': ''}));
    } else brief.add(brief.text('p', LABEL.legacyProfile));
    if (data.brief_id && campaign) brief.add(ctx.link(brief, LABEL.openBrief, {view: 'interpretation', campaign, brief: data.brief_id}));
    governed.add(brief.mount);
    const summary = data.selection_summary;
    if (isUnreadable(summary)) governed.add(governed.text('p', codeText(UNREADABLE_TEXT, summary.code), {'data-unreadable': 'selection_summary'}));
    else if (summary) {
      if (Number.isSafeInteger(summary.selected_count)) governed.add(governed.text('p', tr => tr.t('decisions.selectedCount', {count: summary.selected_count}), {'data-selected-count': String(summary.selected_count)}));
      if (summary.empty_reason) governed.add(governed.text('p', codeText(EMPTY_REASON_TEXT, summary.empty_reason), {'data-empty-reason': summary.empty_reason}));
    }
    const labels = new Map(Array.isArray(data.criteria) ? data.criteria.map(item => [item.criterion_id, item.label]) : []);
    const list = governed.make('ol', {'data-selected': ''});
    for (const item of Array.isArray(data.selected) ? data.selected : []) {
      const entry = governed.part('li', {'data-selected-id': item.candidate_id ?? '', 'data-position': String(item.position ?? '')});
      entry.add(entry.text('strong', tr => tr.t('decisions.position', {position: Number.isSafeInteger(item.position) ? item.position + 1 : '—'})),
        entry.code(item.candidate_id));
      const key = item.account_key;
      if (key) entry.add(entry.value('span', `${key.platform} · ${key.namespace} · ${key.native_id}`, {'data-field': 'account_key'}));
      entry.add(entry.text('span', codeText(SUPPORT_TEXT, item.reason_state), {'data-reason-state': item.reason_state ?? ''}));
      if (item.review_required) entry.add(entry.text('span', LABEL.reviewRequired, {'data-review-required': ''}));
      if (item.reason !== null && item.reason !== undefined) entry.add(entry.text('small', LABEL.reason), entry.value('p', item.reason, {'data-field': 'reason'}));
      if (Array.isArray(item.rationale)) {
        const rationale = entry.make('ul', {'data-field': 'rationale'});
        for (const judgment of item.rationale) {
          rationale.append(entry.value('li', `${labels.get(judgment.criterion_id) ?? judgment.criterion_id} · ${judgment.state}`,
            {'data-judgment': judgment.criterion_id ?? '', 'data-state': judgment.state ?? ''}));
        }
        entry.add(entry.text('small', LABEL.rationale), rationale);
      }
      if (Array.isArray(item.gaps)) entry.add(entry.text('small', LABEL.gaps), entry.value('span', item.gaps.join(', '), {'data-field': 'gaps'}));
      if (Array.isArray(item.evidence)) {
        const evidence = entry.make('ul', {'data-field': 'evidence'});
        for (const claim of item.evidence) evidence.append(entry.value('li', claim.span?.text ?? claim.id, {'data-evidence-id': claim.id ?? ''}));
        entry.add(entry.text('small', LABEL.evidence), evidence);
      }
      for (const id of item.support_ids ?? []) entry.add(entry.code(id, {'data-support-id': ''}));
      if (item.truncated_fields?.length) entry.add(entry.text('small', LABEL.shortened));
      list.append(entry.mount);
    }
    governed.add(list);
    const pager = governed.part('nav', {'data-pager': ''});
    if (page > 0) pager.add(pager.button(LABEL.previous, () => { page--; view.refresh('explicit'); }, {'data-previous': ''}));
    if (data.next_cursor) pager.add(pager.button(LABEL.next, () => { cursors[page + 1] = data.next_cursor; page++; view.refresh('explicit'); }, {'data-next': ''}));
    governed.add(pager.mount);
    coverageNodes(governed, data.coverage_assessment);
    rankingNodes(governed, data.ranking_assessment);
    const disposition = governed.part('div', {'data-disposition': data.disposition?.status ?? ''});
    disposition.add(disposition.text('h4', LABEL.disposition));
    if (isUnreadable(data.disposition)) disposition.add(disposition.text('p', codeText(UNREADABLE_TEXT, data.disposition.code)));
    else if (data.disposition) {
      const {status, reason, task_id: task} = data.disposition;
      disposition.add(disposition.text('p', codeText(DISPOSITION_TEXT, status), {'data-disposition-status': status ?? ''}));
      if (status === 'refused' && reason) disposition.add(disposition.text('p', reasonText(reason)), disposition.code(reason, {'data-disposition-reason': ''}));
      if (status === 'submitted' && task) disposition.add(disposition.text('a', LABEL.task, {href: `/tasks/${task}`, 'data-task': task}));
      // The task state is the task owner's current execution state, outcome and progress or failure code (S12-parity).
      const progress = data.disposition.task;
      if (progress) {
        disposition.add(disposition.text('span', codeText(EXECUTION_TEXT, progress.execution_state), {'data-task-state': progress.execution_state ?? ''}),
          disposition.text('span', progress.outcome ? codeText(OUTCOME_TEXT, progress.outcome) : EXECUTION_TEXT.pending,
            {'data-task-outcome': progress.outcome ?? 'pending'}));
        if (progress.reason) disposition.add(disposition.code(progress.reason, {'data-task-reason': ''}));
      }
      if (actions.includes('retry_discovery_admission')) {
        disposition.add(disposition.button(LABEL.retryAdmission, () => admission.submit(`/shortlists/${query.shortlist}/discovery-admission`,
          {target: null, expectedHead: null, payload: {}}), {'data-retry-admission': ''}));
      }
    }
    governed.add(disposition.mount);
    const links = governed.part('nav', {'data-shortlist-links': ''});
    if (data.source_shortlist_id) links.add(links.text('span', LABEL.source), ctx.link(links, tr => data.source_shortlist_id, {view: 'shortlist', campaign, shortlist: data.source_shortlist_id}, {'data-source-link': ''}));
    const successors = Array.isArray(data.successor_shortlist_ids) ? data.successor_shortlist_ids : [];
    if (successors.length) links.add(links.text('span', LABEL.successors));
    for (const id of successors) links.add(ctx.link(links, tr => id, {view: 'shortlist', campaign, shortlist: id}, {'data-successor-link': id}));
    if (data.comparison_id && actions.includes('curate')) {
      links.add(ctx.link(links, LABEL.curate, {view: 'comparison', campaign, comparison: data.comparison_id, shortlist: query.shortlist}, {'data-curate': ''}));
    }
    if (data.comparison_id && actions.includes('open_comparison')) {
      links.add(ctx.link(links, LABEL.openComparison, {view: 'comparison', campaign, comparison: data.comparison_id}, {'data-open-comparison': ''}));
    }
    governed.add(links.mount, ...limitsList(governed, data.result_statement));
  }
  view = governedView(ctx, governed, {key: `shortlist:${query.shortlist}`, render,
    path: () => cursors[page] === null ? `/shortlists/${query.shortlist}` : `/shortlists/${query.shortlist}?cursor=${encodeURIComponent(cursors[page])}`});
  return {close() { view.close(); }};
}

const COVERAGE_COUNTS = Object.freeze([
  ['eligible_candidates', 'minimum_candidates', 'quantity', (tr, values) => tr.t('decisions.coverageCount.quantity', values)],
  ['relevant_candidates', 'minimum_relevant_candidates', 'relevance', (tr, values) => tr.t('decisions.coverageCount.relevance', values)],
  ['fresh_candidates', 'minimum_fresh_candidates', 'freshness', (tr, values) => tr.t('decisions.coverageCount.freshness', values)],
]);

function coverageNodes(part, coverage) {
  if (coverage === null || coverage === undefined) return;
  const section = part.part('div', {'data-coverage': ''});
  section.add(section.text('h4', LABEL.coverage));
  if (isUnreadable(coverage)) section.add(section.text('p', codeText(UNREADABLE_TEXT, coverage.code), {'data-unreadable': 'coverage'}));
  else if (coverage.support_state !== 'available' || !coverage.result) section.add(section.text('p', LABEL.coverageUnavailable, {'data-coverage-state': UNAVAILABLE}));
  else {
    const {result, profile = {}} = coverage;
    section.add(section.text('p', result.sufficient ? LABEL.sufficient : LABEL.insufficient, {'data-sufficient': String(Boolean(result.sufficient))}));
    for (const [actual, minimum, name, text] of COVERAGE_COUNTS) {
      const values = {actual: result[actual] ?? '—', minimum: profile[minimum] ?? '—'};
      section.add(section.text('p', tr => text(tr, values), {'data-coverage-count': name}));
    }
    section.add(section.text('p', tr => tr.t('decisions.coverageCount.dates', {stale: result.stale_candidates ?? '—', unknown: result.unknown_capture_candidates ?? '—'})));
    for (const reason of result.reasons ?? []) section.add(section.text('p', codeText(COVERAGE_REASON_TEXT, reason), {'data-coverage-reason': reason}));
  }
  part.add(section.mount);
}

function rankingNodes(part, ranking) {
  if (ranking === null || ranking === undefined) return;
  const section = part.part('div', {'data-ranking': ''});
  section.add(section.text('h4', LABEL.ranking));
  if (isUnreadable(ranking)) section.add(section.text('p', codeText(UNREADABLE_TEXT, ranking.code), {'data-unreadable': 'ranking'}));
  else {
    section.add(section.text('span', codeText(STATUS_TEXT, ranking.status), {'data-ranking-status': ranking.status ?? ''}),
      section.code(ranking.model), section.code(ranking.model_version), section.code(ranking.method_version));
    if (ranking.reason) section.add(section.text('p', reasonText(ranking.reason)), section.code(ranking.reason, {'data-reason-code': ''}));
    if (ranking.review_required) section.add(section.text('span', LABEL.reviewRequired));
  }
  part.add(section.mount);
}

/** The regeneration offer view (R15) with the explicit interpretation choice and accept (R8). */
export function openOffer(ctx, query) {
  const {ui, api} = ctx;
  if (query.offer === null || query.offer === 'invalid' || query.campaign === 'invalid') { ui.add(notFound(ui)); return {close() {}}; }
  let closed = false, chosen = null, data = null, actions = [];
  const body = ui.part('section', {'data-offer': ''});
  const choice = ui.part('div', {'data-choice': ''});
  const accept = ui.part('div', {'data-accept': ''});
  const receiptPart = accept.part('div', {'data-receipt': ''});
  ui.add(ui.text('h2', LABEL.offer), body.mount, choice.mount, accept.mount);
  const command = createCommand(accept, api, {onDone: receipt => {
    receiptPart.clear();
    receiptPart.add(receiptPart.text('span', codeText(STATUS_TEXT, receipt.status), {'data-receipt-status': receipt.status ?? ''}),
      receiptPart.code(receipt.regeneration_request_id, {'data-regeneration-request': ''}));
    if (receipt.reason) receiptPart.add(receiptPart.text('p', reasonText(receipt.reason)), receiptPart.code(receipt.reason, {'data-reason-code': ''}));
    if (receipt.successor_shortlist_id) {
      receiptPart.add(ctx.link(receiptPart, LABEL.successor, {view: 'shortlist', campaign: data?.campaign?.campaign_id, shortlist: receipt.successor_shortlist_id}, {'data-successor-link': receipt.successor_shortlist_id}));
    }
    load();
  }});
  accept.add(receiptPart.mount, accept.button(LABEL.accept, () => {
    if (!data || !actions.includes('accept_regeneration')) return null;
    const campaign = data.campaign ?? {};
    return command.submit(`/regeneration-offers/${query.offer}/accept`, {target: campaign.brief_id ?? null,
      expectedHead: {brief_version: campaign.brief_version, shortlist_version: campaign.shortlist_version}, payload: {interpretation_id: chosen}});
  }, {'data-submit': 'accept'}));
  function renderChoice() {
    choice.clear();
    if (chosen === null) choice.add(choice.text('p', LABEL.chosenHuman, {'data-chosen': 'human'}));
    else choice.add(choice.text('p', tr => tr.t('decisions.chosenInterpretation', {id: chosen}), {'data-chosen': chosen}),
      choice.button(LABEL.useHuman, () => { chosen = null; renderChoice(); }, {'data-use-human': ''}));
  }
  function render() {
    body.clear();
    const campaign = data.campaign ?? {};
    body.add(body.code(data.event_id, {'data-event-id': ''}), body.text('span', codeText(OUTCOME_TEXT, data.outcome), {'data-outcome': data.outcome ?? ''}),
      body.text('span', LABEL.savedMethod), body.text('span', codeText(METHOD_TEXT, data.method), {'data-saved-method': data.method ?? ''}));
    if (data.task_id) body.add(body.text('a', LABEL.task, {href: `/tasks/${data.task_id}`, 'data-task': data.task_id}));
    if (data.source_shortlist_id) body.add(body.text('span', LABEL.source), ctx.link(body, tr => data.source_shortlist_id, {view: 'shortlist', campaign: campaign.campaign_id, shortlist: data.source_shortlist_id}, {'data-source-link': ''}));
    body.add(headsLine(body, campaign), body.button(LABEL.reload, load, {'data-reload': ''}));
    if (campaign.brief_id) body.add(ctx.link(body, LABEL.openBrief, {view: 'interpretation', campaign: campaign.campaign_id, brief: campaign.brief_id}));
    const interpretations = body.make('ul', {'data-offer-interpretations': ''});
    for (const item of Array.isArray(campaign.interpretations) ? campaign.interpretations : []) {
      const entry = body.part('li', {'data-interpretation-id': item.interpretation_id ?? ''});
      entry.add(entry.code(item.interpretation_id), entry.value('small', item.recorded_at),
        entry.button(LABEL.useInterpretation, () => { chosen = item.interpretation_id; renderChoice(); }, {'data-use-interpretation': item.interpretation_id ?? ''}));
      interpretations.append(entry.mount);
    }
    body.add(body.text('h3', LABEL.interpretations), interpretations);
    if (data.successor_shortlist_id) body.add(ctx.link(body, LABEL.successor, {view: 'shortlist', campaign: campaign.campaign_id, shortlist: data.successor_shortlist_id}, {'data-successor-link': data.successor_shortlist_id}));
    const log = body.make('ul', {'data-offer-actions': ''});
    for (const action of Array.isArray(data.actions) ? data.actions : []) {
      const entry = body.part('li', {'data-action-request': action.request_id ?? ''});
      entry.add(entry.code(action.request_id), entry.code(action.initiator?.actor_id), entry.code(action.producer?.actor_id), entry.value('small', action.recorded_at));
      const outcome = action.outcome;
      if (isUnreadable(outcome) || isUnreadable(action)) entry.add(entry.text('span', codeText(UNREADABLE_TEXT, (isUnreadable(outcome) ? outcome : action).code)));
      else if (outcome?.status) entry.add(entry.text('span', codeText(STATUS_TEXT, outcome.status)));
      log.append(entry.mount);
    }
    body.add(body.text('h3', LABEL.actions), log);
    if (actions.includes('accept_regeneration')) accept.mount.removeAttribute('hidden'); else accept.mount.setAttribute('hidden', '');
  }
  async function load() {
    const response = await api.read(`/regeneration-offers/${query.offer}`);
    if (closed) return;
    if (response.kind !== 'read') {
      body.clear();
      body.add(...(response.error?.code === ERROR.NOT_FOUND ? [notFound(body)] : errorNodes(body, response.error)));
      return;
    }
    data = response.data;
    actions = response.allowed_actions;
    render();
  }
  renderChoice();
  load();
  return {close() { closed = true; }};
}
