/** Campaign index, campaign detail and the shared evidence inspector of `GET /`.
 *
 * Screens render data with createElement/textContent only: data never becomes markup.
 * Translated text comes from the finite maps below (literal keys, discovered by
 * tools/check_client.mjs); a locale change re-runs those functions and starts no read.
 * Governed values exist only in the DOM between the freshness `show` and `withhold`
 * callbacks. Selection lives in the URL query (`campaign`, `candidate`).
 */
import {ERROR} from './registry.mjs';
import {errorText} from './i18n.mjs';
import {UNAVAILABLE} from './freshness.mjs';

const UUID = /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/;

export const VIEW_STATE_TEXT = Object.freeze({
  loading: tr => tr.t('inspector.state.loading'),
  empty: tr => tr.t('inspector.state.empty'),
  partial: tr => tr.t('inspector.state.partial'),
  stale: tr => tr.t('inspector.state.stale'),
  restricted: tr => tr.t('inspector.state.restricted'),
  [UNAVAILABLE]: tr => tr.t('inspector.state.unavailable'),
  review_required: tr => tr.t('inspector.state.review_required'),
});
export const BODY_TEXT = Object.freeze({
  purged: tr => tr.t('inspector.body.purged'),
  unreadable: tr => tr.t('inspector.body.unreadable'),
  withheld_truncated: tr => tr.t('inspector.body.withheld_truncated'),
  withheld_member_unavailable: tr => tr.t('inspector.body.withheld_member_unavailable'),
  withheld_review_required: tr => tr.t('inspector.body.withheld_review_required'),
});
export const REASON_TEXT = Object.freeze({
  source_policy_denied: tr => tr.t('inspector.reason.source_policy_denied'),
  superseded_review_required: tr => tr.t('inspector.reason.superseded_review_required'),
  source_policy_unreadable: tr => tr.t('inspector.reason.source_policy_unreadable'),
});
export const CODE_TEXT = Object.freeze({
  synthetic_evidence_excluded: tr => tr.t('inspector.code.synthetic_evidence_excluded'),
  campaign_brief_unreadable: tr => tr.t('inspector.code.campaign_brief_unreadable'),
  candidate_body_unreadable: tr => tr.t('inspector.code.candidate_body_unreadable'),
  candidate_identity_unreadable: tr => tr.t('inspector.code.candidate_identity_unreadable'),
});
export const AVAILABILITY_TEXT = Object.freeze({
  available: tr => tr.t('inspector.availability.available'),
  [UNAVAILABLE]: tr => tr.t('inspector.availability.unavailable'),
  review_required: tr => tr.t('inspector.availability.review_required'),
});
const LABEL = Object.freeze({
  heading: tr => tr.t('campaigns.heading'), empty: tr => tr.t('campaigns.empty'), noMore: tr => tr.t('campaigns.noMore'),
  next: tr => tr.t('campaigns.next'), inputsRequired: tr => tr.t('campaigns.inputsRequired'),
  inputsHelp: tr => tr.t('campaigns.inputsHelp'), unreadable: tr => tr.t('campaigns.unreadable'),
  campaignNotFound: tr => tr.t('campaigns.notFound'), revise: tr => tr.t('campaigns.revise'), planning: tr => tr.t('campaigns.planning'),
  briefs: tr => tr.t('campaigns.briefs'), comparisons: tr => tr.t('campaigns.comparisons'), modeFrozen: tr => tr.t('campaigns.modeFrozen'),
  modeCurrent: tr => tr.t('campaigns.modeCurrent'), noCandidates: tr => tr.t('campaigns.noCandidates'),
  shortened: tr => tr.t('campaigns.shortened'), evidenceNotFound: tr => tr.t('inspector.notFound'),
  emptyInspector: tr => tr.t('shell.emptyInspector'), truncated: tr => tr.t('inspector.truncated'), members: tr => tr.t('inspector.members'),
  observed: tr => tr.t('inspector.observed'), derived: tr => tr.t('inspector.derived'), human: tr => tr.t('inspector.human'),
  conflicts: tr => tr.t('inspector.conflicts'), unknowns: tr => tr.t('inspector.unknowns'), generated: tr => tr.t('inspector.generated'),
  link: tr => tr.t('inspector.link'), translationPending: tr => tr.t('inspector.translationPending'),
  openPage: tr => tr.t('campaigns.openPage'),
});
const DATE_TEXT = Object.freeze({
  published_at: tr => tr.t('inspector.date.published'), captured_at: tr => tr.t('inspector.date.captured'),
  source_as_of: tr => tr.t('inspector.date.sourceAsOf'), ingested_at: tr => tr.t('inspector.date.ingested'),
  derived_at: tr => tr.t('inspector.date.derived'),
});
const unknownDate = tr => tr.t('inspector.date.unknown');
const fallback = VIEW_STATE_TEXT[UNAVAILABLE];
/** The offline sample setup commands that the index and the new brief form show when inputs are missing. */
export const SETUP_COMMANDS = ['uv run smi-ingest migrate',
  'uv run smi-ingest import-snapshot examples/curated/jp-kbeauty-tiktok-2026-10-05/snapshot-manifest.json',
  'uv run smi-ingest register-catalog examples/catalogs/beauty-v1.json'].join('\n');

/** Return the text function of a code, or the unavailable text for a code outside the map. */
export function codeText(map, code) { return Object.hasOwn(map, code) ? map[code] : fallback; }

/** Read the selection query: a canonical UUID, 'invalid' for any other value, or null when absent. */
export function readSelection(search) {
  const params = new URLSearchParams(search);
  const pick = name => { const value = params.get(name); return value === null ? null : UUID.test(value) ? value : 'invalid'; };
  return {campaign: pick('campaign'), candidate: pick('candidate')};
}

/** One view state per settled freshness outcome; `loading` only before the first outcome. */
export function withheldState(outcome) {
  if (outcome.reason === 'withheld') return outcome.metadata?.reason === 'restricted' ? 'restricted' : UNAVAILABLE;
  if (outcome.reason === 'expired') return 'stale';
  if (outcome.reason === UNAVAILABLE && !('error' in outcome)) return 'loading';
  return UNAVAILABLE;
}

const GOVERNED_STATES = new Set(['available', 'partial', 'review_required']);

export function governedState(data) {
  if (data.total_members === 0) return 'empty';
  return GOVERNED_STATES.has(data.availability) ? data.availability : UNAVAILABLE;
}

const show = value => value === null || value === undefined ? '' : typeof value === 'string' ? value : JSON.stringify(value);

function region(document, mount, translator) {
  let labels = [];
  const make = (tag, attributes = {}) => {
    const node = document.createElement(tag);
    for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
    return node;
  };
  return {
    mount,
    make,
    text(tag, fn, attributes) { const node = make(tag, attributes); node.textContent = fn(translator); labels.push([node, fn]); return node; },
    value(tag, value, attributes) { const node = make(tag, attributes); node.textContent = show(value); return node; },
    clear() { labels = []; mount?.replaceChildren(); },
    add(...nodes) { mount?.append(...nodes); },
    relabel() { for (const [node, fn] of labels) node.textContent = fn(translator); },
  };
}

export function mountWorkspace({document, api, translator, freshness, location = globalThis.location, history = globalThis.history,
  events = globalThis.window}) {
  const index = region(document, document.querySelector('[data-workspace-index]'), translator);
  const detail = region(document, document.querySelector('[data-workspace-detail]'), translator);
  const inspector = region(document, document.querySelector('[data-evidence-inspector]'), translator);
  const placeholder = document.querySelector('[data-inspector-empty]');
  if (!index.mount) return Object.freeze({close() {}});
  let selection = {campaign: null, candidate: undefined}, view = null, detailToken = 0, indexToken = 0, closed = false;

  const setLang = () => { for (const part of [index, detail, inspector]) part.mount?.setAttribute('lang', translator.locale); };
  const unsubscribe = translator.subscribe(() => { setLang(); index.relabel(); detail.relabel(); inspector.relabel(); });
  setLang();

  function go(changes) {
    const url = new URL(location.href);
    for (const [name, value] of Object.entries(changes)) {
      if (value === null) url.searchParams.delete(name); else url.searchParams.set(name, value);
    }
    history.pushState(null, '', url.pathname + url.search);
    route();
  }
  function link(part, href, fn, changes) {
    const node = fn ? part.text('a', fn, {href}) : part.make('a', {href});
    node.addEventListener('click', event => { event.preventDefault?.(); go(changes); });
    return node;
  }
  function shortened(part, item, node) {
    if (Array.isArray(item?.truncated_fields) && item.truncated_fields.length) node.append(part.text('small', LABEL.shortened));
    return node;
  }

  async function loadIndex(cursor = null) {
    const token = ++indexToken;
    const response = await api.read(cursor === null ? '/campaigns' : `/campaigns?cursor=${encodeURIComponent(cursor)}`);
    if (closed || token !== indexToken) return;
    index.clear();
    if (response.kind === 'error') { index.add(index.text('p', tr => errorText(response.error, tr), {'data-index-state': 'error'})); return; }
    const data = response.data;
    if (data.inputs?.dataset_count === 0 || data.inputs?.catalog_count === 0) {
      const guidance = index.make('section', {'data-inputs-required': ''});
      guidance.append(index.text('h2', LABEL.inputsRequired), index.text('p', LABEL.inputsHelp), index.value('pre', SETUP_COMMANDS));
      index.add(guidance);
    }
    index.add(index.text('h2', LABEL.heading));
    if (!data.campaigns.length) index.add(index.text('p', cursor === null ? LABEL.empty : LABEL.noMore, {'data-index-state': cursor === null ? 'empty' : 'no-more'}));
    const list = index.make('ul', {'data-campaign-list': ''});
    for (const item of data.campaigns) {
      const entry = index.make('li', {'data-campaign-id': item.campaign_id});
      if (item.unreadable) entry.append(index.text('p', LABEL.unreadable));
      else {
        const anchor = link(index, `/?campaign=${item.campaign_id}`, null, {campaign: item.campaign_id, candidate: null});
        anchor.append(index.value('span', item.target_market, {'data-field': 'target_market'}),
          shortened(index, item, index.value('h3', item.objective, {'data-field': 'objective'})),
          index.value('span', item.brand_id, {'data-field': 'brand_id'}),
          index.text('span', tr => tr.t('campaigns.versions', {brief: item.brief_version, shortlist: item.shortlist_version})),
          index.text('small', tr => tr.t('campaigns.created', {owner: item.owner_id, created: item.created_at})));
        entry.append(anchor);
      }
      list.append(entry);
    }
    index.add(list);
    if (data.next_cursor) {
      const more = index.text('button', LABEL.next, {type: 'button', 'data-next-page': ''});
      more.addEventListener('click', () => loadIndex(data.next_cursor));
      index.add(more);
    }
  }

  async function loadDetail(id) {
    const token = ++detailToken;
    detail.clear();
    if (id === null) return;
    if (id === 'invalid') { detail.add(detail.text('p', LABEL.campaignNotFound, {'data-detail-state': 'not-found'})); return; }
    const response = await api.read(`/campaigns/${id}`);
    if (closed || token !== detailToken) return;
    detail.clear();
    if (response.kind === 'error') {
      detail.add(response.error?.code === ERROR.NOT_FOUND ? detail.text('p', LABEL.campaignNotFound, {'data-detail-state': 'not-found'})
        : detail.text('p', tr => errorText(response.error, tr), {'data-detail-state': 'error'}));
      return;
    }
    const data = response.data, actions = response.allowed_actions;
    const current = [...data.briefs].reverse().find(brief => !brief.unreadable);
    if (current) detail.add(shortened(detail, current.document, detail.value('h2', current.document.objective, {'data-field': 'objective'})));
    detail.add(detail.text('p', tr => tr.t('campaigns.created', {owner: data.owner_id, created: data.created_at})),
      detail.text('p', tr => tr.t('campaigns.versions', {brief: data.brief_version, shortlist: data.shortlist_version})));
    if (actions.includes('revise_brief')) detail.add(detail.text('a', LABEL.revise, {href: `/?view=edit-brief&campaign=${id}`}));
    if (actions.includes('open_planning')) detail.add(detail.text('a', LABEL.planning, {href: `/campaigns/${id}/planning`}));
    // The decision screen of the newest brief holds the comparison and recommendation actions of the retired campaign page.
    const newest = data.briefs.at(-1);
    if (newest?.id) detail.add(detail.text('a', LABEL.openPage, {href: `/?view=interpretation&campaign=${id}&brief=${newest.id}`}));
    const briefs = detail.make('ul', {'data-briefs': ''});
    briefs.append(detail.text('h3', LABEL.briefs));
    for (const brief of data.briefs) {
      const entry = detail.make('li');
      entry.append(detail.text('strong', tr => tr.t('campaigns.brief', {version: brief.version})));
      if (brief.unreadable) entry.append(detail.text('p', LABEL.unreadable));
      else {
        entry.append(shortened(detail, brief.document, detail.value('p', brief.document.objective)));
        for (const criterion of brief.document.criteria ?? []) entry.append(shortened(detail, criterion, detail.value('p', criterion.label, {'data-criterion-id': criterion.id})));
      }
      briefs.append(entry);
    }
    detail.add(briefs);
    const comparisons = detail.make('section', {'data-comparisons': ''});
    comparisons.append(detail.text('h3', LABEL.comparisons));
    for (const comparison of data.comparisons) {
      const entry = detail.make('div', {'data-comparison-id': comparison.id});
      entry.append(detail.text('p', tr => tr.t('campaigns.comparison', {prepared: comparison.prepared_at})),
        detail.text('small', comparison.source_mode === 'current_knowledge' ? LABEL.modeCurrent : LABEL.modeFrozen));
      if (!comparison.candidates.length) entry.append(detail.text('p', LABEL.noCandidates));
      for (const candidate of comparison.candidates) {
        const anchor = link(detail, `/?campaign=${id}&candidate=${candidate.candidate_id}`,
          tr => tr.t('campaigns.candidate', {position: candidate.position + 1}), {campaign: id, candidate: candidate.candidate_id});
        anchor.setAttribute('data-candidate-id', candidate.candidate_id);
        entry.append(anchor);
      }
      comparisons.append(entry);
    }
    detail.add(comparisons, detail.text('p', tr => tr.t('campaigns.shortlists', {count: data.shortlists.length})));
  }

  function state(name) {
    inspector.mount?.setAttribute('data-view-state', name);
    if (name !== 'available') inspector.add(inspector.text('p', VIEW_STATE_TEXT[name], {'data-state-text': name}));
  }
  function memberList(members) {
    const list = inspector.make('ul', {'data-members': ''});
    list.append(inspector.text('h3', LABEL.members));
    for (const member of members ?? []) {
      const entry = inspector.make('li', {'data-observation-id': member.observation_id});
      entry.append(inspector.value('code', member.observation_id), inspector.text('span', codeText(AVAILABILITY_TEXT, member.availability)));
      if (member.reason !== null && member.reason !== undefined) entry.append(inspector.text('span', codeText(REASON_TEXT, member.reason), {'data-reason': ''}));
      list.append(entry);
    }
    return list;
  }
  function withhold(outcome) {
    // A failed revalidation after the lease expired keeps the stale state (the expiry is the earlier, more specific outcome).
    const stale = inspector.mount?.getAttribute('data-view-state') === 'stale';
    inspector.clear();
    if (stale && outcome.reason === UNAVAILABLE && 'error' in outcome && outcome.error !== ERROR.NOT_FOUND) { state('stale'); return; }
    if (outcome.reason === UNAVAILABLE && outcome.error === ERROR.NOT_FOUND) {
      inspector.mount?.setAttribute('data-view-state', UNAVAILABLE);
      inspector.add(inspector.text('p', LABEL.evidenceNotFound, {'data-state-text': 'not-found'}));
      return;
    }
    state(withheldState(outcome));
    const metadata = outcome.reason === 'withheld' ? outcome.metadata : null;
    if (metadata?.exclusion) inspector.add(inspector.text('p', codeText(CODE_TEXT, metadata.exclusion), {'data-exclusion': ''}));
    if (Array.isArray(metadata?.members)) inspector.add(memberList(metadata.members));
  }
  function dates(item) {
    const list = inspector.make('dl');
    for (const [key, fn] of Object.entries(DATE_TEXT)) {
      list.append(inspector.text('dt', fn), item[key] === null || item[key] === undefined ? inspector.text('dd', unknownDate) : inspector.value('dd', item[key]));
    }
    return list;
  }
  function render(data) {
    inspector.clear();
    const name = governedState(data);
    state(name);
    if (data.selection?.unreadable) inspector.add(inspector.text('p', codeText(CODE_TEXT, data.selection.unreadable)));
    else if (data.selection?.account_key) inspector.add(inspector.value('h3', `${data.selection.account_key.platform}:${data.selection.account_key.native_id}`));
    if (data.body_state !== 'shown') inspector.add(inspector.text('p', codeText(BODY_TEXT, data.body_state), {'data-body-state': data.body_state}));
    inspector.add(inspector.text('p', tr => tr.t('inspector.counts', {returned: data.returned_members, total: data.total_members})));
    if (data.truncated) inspector.add(inspector.text('p', LABEL.truncated, {'data-truncated': ''}));
    inspector.add(memberList(data.members));
    // An availability the client does not know fails closed: member IDs stay, governed values are not rendered.
    if (name === UNAVAILABLE) return;
    const observed = inspector.make('section', {'data-observed': ''});
    observed.append(inspector.text('h3', LABEL.observed));
    for (const item of data.observed ?? []) {
      const entry = inspector.make('article', {'data-assertion-id': item.assertion_id, 'data-observed-observation': item.observation_id});
      entry.append(inspector.value('strong', item.field), inspector.value('span', item.state),
        shortened(inspector, item, inspector.value('p', item.value, {'data-field': 'value'})), inspector.value('small', item.locator, {'data-field': 'locator'}));
      if (item.source_reference && !(item.truncated_fields ?? []).includes('source_reference')) {
        entry.append(inspector.text('a', LABEL.link, {href: item.source_reference, target: '_blank', rel: 'noopener noreferrer'}));
      }
      // No caption is translated: its original-language interpretation stays provisional.
      if (item.field === 'caption') entry.append(inspector.text('p', LABEL.translationPending, {'data-translation-pending': ''}));
      entry.append(dates(item));
      observed.append(entry);
    }
    inspector.add(observed);
    const derived = inspector.make('section', {'data-derived': ''});
    derived.append(inspector.text('h3', LABEL.derived));
    for (const item of data.derived?.interpretations ?? []) {
      derived.append(inspector.value('p', `${item.predicate} ${show(item.value)}`, {'data-interpretation-id': item.interpretation_id}));
    }
    for (const judgment of data.derived?.judgments ?? []) {
      derived.append(shortened(inspector, judgment, inspector.value('p', `${judgment.label} · ${judgment.state}`, {'data-criterion-id': judgment.criterion_id})));
    }
    if (data.derived?.unknowns?.length) derived.append(inspector.text('h4', LABEL.unknowns), inspector.value('p', data.derived.unknowns.join(', ')));
    if (data.derived?.criteria_profile) {
      derived.append(inspector.text('h4', LABEL.generated));
      for (const criterion of data.derived.criteria_profile.criteria ?? []) derived.append(inspector.value('p', criterion.label));
    }
    inspector.add(derived);
    const human = inspector.make('section', {'data-human': ''});
    human.append(inspector.text('h3', LABEL.human));
    if (data.human?.unreadable) human.append(inspector.text('p', codeText(CODE_TEXT, data.human.unreadable)));
    for (const criterion of data.human?.criteria ?? []) {
      human.append(shortened(inspector, criterion, inspector.value('p', `${criterion.label} · ${criterion.kind} · ${show(criterion.value)} · ${criterion.operator}`,
        {'data-criterion-id': criterion.criterion_id})));
    }
    inspector.add(human);
    if (data.conflicts?.length) {
      const conflicts = inspector.make('section', {'data-conflicts': ''});
      conflicts.append(inspector.text('h3', LABEL.conflicts));
      for (const item of data.conflicts) conflicts.append(inspector.value('p', item.label ?? item.field));
      inspector.add(conflicts);
    }
  }

  function openInspector(candidate) {
    if (placeholder) { if (candidate === null) placeholder.removeAttribute('hidden'); else placeholder.setAttribute('hidden', ''); }
    if (candidate === null || candidate === 'invalid') {
      view?.close();
      view = null;
      inspector.clear();
      inspector.mount?.removeAttribute('data-view-state');
      if (candidate === 'invalid') inspector.add(inspector.text('p', LABEL.evidenceNotFound, {'data-state-text': 'not-found'}));
      return;
    }
    const key = `candidate:${candidate}`;
    if (view) { view.setKey(key); return; }
    view = freshness.open({key, show: render, withhold,
      read: ({key: current, signal}) => api.read(`/evidence/candidates/${current.slice('candidate:'.length)}`, {signal})});
    view.refresh('explicit');
  }

  function route() {
    if (closed) return;
    const next = readSelection(location.search);
    if (next.campaign !== selection.campaign) loadDetail(next.campaign);
    if (next.candidate !== selection.candidate) openInspector(next.candidate);
    selection = next;
  }
  const popstate = () => route();
  events?.addEventListener('popstate', popstate);
  loadIndex();
  route();
  return Object.freeze({
    route,
    get view() { return view; },
    close() { closed = true; unsubscribe(); events?.removeEventListener('popstate', popstate); view?.close(); view = null; },
  });
}
