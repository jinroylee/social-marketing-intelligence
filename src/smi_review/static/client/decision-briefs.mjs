/** Brief screens of the campaign decisions (S12 AC13): the brief form (create and revise,
 * with the catalog options and the catalog choices of R18), the campaign history (R10, R11, R19) and the
 * interpretation view with the explicit interpretation choice and the recommend action
 * (R3, R4, R5, R9, R12, R17).
 *
 * The brief draft holds the person's text exactly as typed. The client checks the AC8
 * bounds only as hints; the server decides and never cuts brief input.
 */
import {ERROR} from './registry.mjs';
import {reasonText} from './catalogs.mjs';
import {
  CHOICE_TRUNCATED_TEXT, DISPOSITION_TEXT, EMPTY_REASON_TEXT, FIELD_TEXT, KIND_TEXT, LABEL, MARKER_TEXT, METHOD_LABEL_TEXT, METHOD_TEXT,
  OPTION_TEXT, ROUTE_TEXT, SOURCE_MODE_TEXT, SPECIFICITY_TEXT, STATUS_TEXT, UNREADABLE_TEXT, VIEW_STATE_TEXT, codeText,
} from './decision-text.mjs';
import {codePoints, createCommand, errorNodes, headsLine, readHeads} from './decision-ui.mjs';
import {SETUP_COMMANDS} from './workspace.mjs';

export const CRITERION_KINDS = Object.freeze(['brand_mention', 'product_mention', 'topic_mention', 'script_evidence', 'literal_marker',
  'caption_language', 'audience_geography', 'fee', 'availability', 'sales', 'recent_history', 'custom']);
export const CONTEXT_FIELDS = Object.freeze(['campaign_dates', 'budget', 'currency', 'audience_detail']);
/** AC8 bounds in code points and list lengths; the client shows them as hints only. */
export const BRIEF_BOUNDS = Object.freeze({
  objective: 2000, target_market: 2000, context: 2000, original_input: 20000, criterion_label: 500, criterion_value: 500,
  criterion_id: 100, catalog_id: 100, brand_id: 100, product_id: 100, account_field: 100, platform: 50,
  criteria: 50, product_ids: 50, platforms: 10, known_accounts: 100,
});

const splitList = text => text.split(/[,\n]/).map(item => item.trim()).filter(Boolean);
const orNull = text => text === '' ? null : text;
const orEmpty = value => typeof value === 'string' ? value : '';

export function newCriterion(index) {
  return {id: `criterion-${index + 1}`, label: '', kind: 'custom', value: '', required: true, operator: 'include', unknown_handling: 'acknowledge'};
}
export function newAccount() { return {platform: '', namespace: '', native_id: ''}; }

/** An empty brief draft. List fields of IDs are comma or line separated text. */
export function emptyBrief() {
  return {catalog_id: '', brand_id: '', product_ids: '', objective: '', target_market: '', platforms: '', criteria: [newCriterion(0)],
    known_accounts: [], context: Object.fromEntries(CONTEXT_FIELDS.map(name => [name, ''])), publication_from: '', publication_to: '',
    original_input: ''};
}

/** A draft from a brief document (R9 `document`); every text value stays unchanged. */
export function briefDraft(document) {
  return {
    catalog_id: orEmpty(document.catalog_id), brand_id: orEmpty(document.brand_id),
    product_ids: (document.product_ids ?? []).join(', '), objective: orEmpty(document.objective),
    target_market: orEmpty(document.target_market), platforms: (document.platforms ?? []).join(', '),
    criteria: (document.criteria ?? []).map(item => ({id: orEmpty(item.id), label: orEmpty(item.label), kind: orEmpty(item.kind),
      value: orEmpty(item.value), required: item.required !== false, operator: item.operator ?? 'include',
      unknown_handling: item.unknown_handling ?? 'acknowledge'})),
    known_accounts: (document.known_accounts ?? []).map(item => ({platform: orEmpty(item.platform), namespace: orEmpty(item.namespace),
      native_id: orEmpty(item.native_id)})),
    context: Object.fromEntries(CONTEXT_FIELDS.map(name => [name, orEmpty(document.context?.[name])])),
    publication_from: orEmpty(document.publication_from), publication_to: orEmpty(document.publication_to),
    original_input: orEmpty(document.original_input),
  };
}

/** The brief document of a draft for R1 and R2. Text values go unchanged; an empty optional value is null or absent. */
export function briefDocument(draft) {
  const document = {
    catalog_id: draft.catalog_id, brand_id: draft.brand_id, product_ids: splitList(draft.product_ids), objective: draft.objective,
    target_market: draft.target_market, platforms: splitList(draft.platforms),
    criteria: draft.criteria.map(item => ({id: item.id, label: item.label, kind: item.kind, value: orNull(item.value),
      required: item.required, operator: item.operator, unknown_handling: item.unknown_handling})),
    known_accounts: draft.known_accounts.map(item => ({platform: item.platform, namespace: item.namespace, kind: 'account', native_id: item.native_id})),
    context: Object.fromEntries(CONTEXT_FIELDS.map(name => [name, orNull(draft.context[name])])),
    publication_from: orNull(draft.publication_from), publication_to: orNull(draft.publication_to),
  };
  if (draft.original_input !== '') document.original_input = draft.original_input;
  return document;
}

const VALUES_LIST = 'decision-catalog-values';
const CHOICE_LISTS = Object.freeze({brands: 'brand_id', products: 'product_id', topics: 'topic_id', markers: 'marker'});

/** The items of one R18 choice list whose identity is a string; a list that is not a list (unreadable) gives none. */
function choiceItems(choices, list) {
  const items = choices?.[list];
  return Array.isArray(items) ? items.filter(item => typeof item?.[CHOICE_LISTS[list]] === 'string') : [];
}
const nameOf = (item, key) => typeof item.name === 'string' ? item.name : item[key];

/** The starting document of the retired form for R18 `choices`: the first brand, its first product and one
 * required relevance criterion; null when the catalog has no brand. Labels are in the current locale. */
export function startingBrief(choices, translator) {
  const [brand] = choiceItems(choices, 'brands');
  if (!brand) return null;
  const product = choiceItems(choices, 'products').find(item => item.brand_id === brand.brand_id);
  return {brand_id: brand.brand_id, product_ids: product ? product.product_id : '', platforms: 'tiktok', criteria: [{id: 'relevance',
    label: (product ? LABEL.startProduct : LABEL.startBrand)(translator), kind: product ? 'product_mention' : 'brand_mention',
    value: product ? product.product_id : brand.brand_id, required: true, operator: 'include', unknown_handling: 'acknowledge'}]};
}
const startKey = draft => JSON.stringify([draft.brand_id, draft.product_ids, draft.platforms, draft.criteria]);

/** The AC8 bounds that the draft goes above, as `{field, limit}` once per field, in form order. */
export function briefHints(draft) {
  const hints = new Map();
  const over = (field, limit, length) => { if (length > limit && !hints.has(field)) hints.set(field, limit); };
  const products = splitList(draft.product_ids), platforms = splitList(draft.platforms);
  over('catalog_id', BRIEF_BOUNDS.catalog_id, codePoints(draft.catalog_id));
  over('brand_id', BRIEF_BOUNDS.brand_id, codePoints(draft.brand_id));
  over('product_ids', BRIEF_BOUNDS.product_ids, products.length);
  for (const item of products) over('product_ids', BRIEF_BOUNDS.product_id, codePoints(item));
  over('objective', BRIEF_BOUNDS.objective, codePoints(draft.objective));
  over('target_market', BRIEF_BOUNDS.target_market, codePoints(draft.target_market));
  over('platforms', BRIEF_BOUNDS.platforms, platforms.length);
  for (const item of platforms) over('platforms', BRIEF_BOUNDS.platform, codePoints(item));
  over('criteria', BRIEF_BOUNDS.criteria, draft.criteria.length);
  for (const item of draft.criteria) {
    over('criterion_id', BRIEF_BOUNDS.criterion_id, codePoints(item.id));
    over('criterion_label', BRIEF_BOUNDS.criterion_label, codePoints(item.label));
    over('criterion_value', BRIEF_BOUNDS.criterion_value, codePoints(item.value));
  }
  over('known_accounts', BRIEF_BOUNDS.known_accounts, draft.known_accounts.length);
  for (const item of draft.known_accounts) for (const name of ['platform', 'namespace', 'native_id']) over(name, BRIEF_BOUNDS.account_field, codePoints(item[name]));
  for (const name of CONTEXT_FIELDS) over(name, BRIEF_BOUNDS.context, codePoints(draft.context[name]));
  over('original_input', BRIEF_BOUNDS.original_input, codePoints(draft.original_input));
  return [...hints].map(([field, limit]) => ({field, limit}));
}

/** Render the brief form for `draft` (changed in place) into `part`.
 *
 * With `catalogs` (the catalog IDs of R18) the catalog is a choice of those IDs and of the
 * draft value, and `onCatalog` gets a changed choice; without them it is typed text. With
 * `choices` (R18 data of one catalog) the form also offers its brands, products and criterion
 * values by name (S12-P4); the typed fields stay and stay the source of the draft.
 */
function briefForm(part, draft, {catalogs = null, choices = null, onCatalog = () => {}} = {}) {
  const form = part.part('form', {'data-brief-form': '', novalidate: ''});
  const hints = form.part('div', {'data-brief-hints': '', role: 'status'});
  const showHints = () => {
    hints.clear();
    for (const {field, limit} of briefHints(draft)) {
      hints.add(hints.text('p', tr => tr.t('decisions.hint', {field: codeText(FIELD_TEXT, field)(tr), limit}), {'data-hint': field}));
    }
  };
  const text = (name, target = draft, attributes = {}) => form.field(FIELD_TEXT[name],
    form.input(target[name], value => { target[name] = value; showHints(); }, {'data-input': name, ...attributes}));
  const catalog = catalogs?.length
    ? form.field(FIELD_TEXT.catalog_id, form.select([...new Set([...catalogs, draft.catalog_id].filter(Boolean))].map(id => [id, () => id]),
      draft.catalog_id, value => { draft.catalog_id = value; showHints(); onCatalog(value); }, {'data-input': 'catalog_id'}))
    : text('catalog_id');
  const brands = choiceItems(choices, 'brands'), products = choiceItems(choices, 'products');
  const listed = value => brands.some(item => item.brand_id === value) ? value : '';
  let brandChoice = null;
  const brandInput = form.input(draft.brand_id, value => {
    draft.brand_id = value;
    if (brandChoice) brandChoice.value = listed(value);
    showHints();
  }, {'data-input': 'brand_id'});
  const productBoxes = [];
  const productInput = form.input(draft.product_ids, value => {
    draft.product_ids = value;
    const chosen = new Set(splitList(value));
    for (const box of productBoxes) box.checked = chosen.has(box.getAttribute('data-product-choice'));
    showHints();
  }, {'data-input': 'product_ids'});
  form.add(form.text('h2', LABEL.briefForm), catalog);
  if (brands.length) {
    brandChoice = form.select([['', LABEL.typedChoice], ...brands.map(item => [item.brand_id, () => nameOf(item, 'brand_id')])],
      listed(draft.brand_id), value => {
        if (value === '') return;
        draft.brand_id = value;
        brandInput.value = value;
        showHints();
      }, {'data-brand-choice': ''});
    form.add(form.field(LABEL.brandChoice, brandChoice));
  }
  form.add(form.field(FIELD_TEXT.brand_id, brandInput), form.text('small', LABEL.listHelp));
  if (products.length) {
    const box = form.part('fieldset', {'data-product-choices': ''});
    box.add(box.text('legend', LABEL.productChoices));
    const chosen = new Set(splitList(draft.product_ids));
    for (const item of products) {
      const choice = box.checkbox(chosen.has(item.product_id), checked => {
        const ids = splitList(draft.product_ids).filter(id => id !== item.product_id);
        if (checked) ids.push(item.product_id);
        draft.product_ids = ids.join(', ');
        productInput.value = draft.product_ids;
        showHints();
      }, {'data-product-choice': item.product_id});
      productBoxes.push(choice);
      const label = box.make('label', {'data-brand': typeof item.brand_id === 'string' ? item.brand_id : ''});
      label.append(choice, box.text('span', tr => `${nameOf(item, 'product_id')} · ${codeText(SPECIFICITY_TEXT, item.specificity)(tr)}`));
      box.add(label);
    }
    form.add(box.mount);
  }
  form.add(form.field(FIELD_TEXT.product_ids, productInput));
  for (const list of Object.keys(CHOICE_LISTS)) {
    const count = choices?.[`${list.slice(0, -1)}_count`];
    if (choices?.[`${list}_truncated`] === true && Number.isInteger(count)) {
      form.add(form.text('p', CHOICE_TRUNCATED_TEXT[list](choiceItems(choices, list).length, count), {'data-truncated': list}));
    }
  }
  const values = [...brands.map(item => [item.brand_id, nameOf(item, 'brand_id')]), ...products.map(item => [item.product_id, nameOf(item, 'product_id')]),
    ...choiceItems(choices, 'topics').map(item => [item.topic_id, nameOf(item, 'topic_id')])];
  const markers = choiceItems(choices, 'markers').map(item => item.marker);
  const suggested = values.length + markers.length > 0;
  if (suggested) {
    const list = form.part('datalist', {id: VALUES_LIST, 'data-catalog-values': ''});
    for (const [value, name] of values) list.add(list.value('option', name, {value}));
    for (const marker of markers) list.add(list.text('option', codeText(MARKER_TEXT, marker), {value: marker}));
    form.add(list.mount);
  }
  form.add(text('objective', draft, {rows: '3'}), text('target_market'), text('platforms'));
  const criteria = form.part('fieldset', {'data-criteria': ''});
  const accounts = form.part('fieldset', {'data-known-accounts': ''});
  function renderCriteria() {
    criteria.clear();
    criteria.add(criteria.text('legend', LABEL.criteria));
    draft.criteria.forEach((item, index) => {
      const row = criteria.part('div', {'data-criterion-row': String(index)});
      const input = name => row.field(FIELD_TEXT[`criterion_${name}`] ?? FIELD_TEXT[name],
        row.input(item[name], value => { item[name] = value; showHints(); },
          {'data-input': `criterion_${name}`, ...(name === 'value' && suggested ? {list: VALUES_LIST} : {})}));
      row.add(input('id'), input('label'),
        row.field(FIELD_TEXT.criterion_kind, row.select(CRITERION_KINDS.map(kind => [kind, KIND_TEXT[kind]]), item.kind,
          value => { item.kind = value; }, {'data-input': 'criterion_kind'})),
        input('value'),
        row.field(FIELD_TEXT.required, row.checkbox(item.required, value => { item.required = value; }, {'data-input': 'criterion_required'})),
        row.field(FIELD_TEXT.operator, row.select(['include', 'exclude'].map(name => [name, OPTION_TEXT[name]]), item.operator,
          value => { item.operator = value; }, {'data-input': 'criterion_operator'})),
        row.field(FIELD_TEXT.unknown_handling, row.select(['acknowledge', 'defer'].map(name => [name, OPTION_TEXT[name]]), item.unknown_handling,
          value => { item.unknown_handling = value; }, {'data-input': 'criterion_unknown_handling'})),
        row.button(LABEL.removeRow, () => { draft.criteria.splice(index, 1); renderCriteria(); showHints(); }, {'data-remove-criterion': ''}));
      criteria.add(row.mount);
    });
    criteria.add(criteria.button(LABEL.addCriterion, () => {
      const ids = new Set(draft.criteria.map(item => item.id));
      let index = draft.criteria.length;
      while (ids.has(newCriterion(index).id)) index++;
      draft.criteria.push(newCriterion(index));
      renderCriteria();
      showHints();
    }, {'data-add-criterion': ''}));
  }
  function renderAccounts() {
    accounts.clear();
    accounts.add(accounts.text('legend', FIELD_TEXT.known_accounts));
    draft.known_accounts.forEach((item, index) => {
      const row = accounts.part('div', {'data-account-row': String(index)});
      for (const name of ['platform', 'namespace', 'native_id']) {
        row.add(row.field(FIELD_TEXT[name], row.input(item[name], value => { item[name] = value; showHints(); }, {'data-input': `account_${name}`})));
      }
      row.add(row.button(LABEL.removeRow, () => { draft.known_accounts.splice(index, 1); renderAccounts(); showHints(); }));
      accounts.add(row.mount);
    });
    accounts.add(accounts.button(LABEL.addAccount, () => { draft.known_accounts.push(newAccount()); renderAccounts(); }, {'data-add-account': ''}));
  }
  renderCriteria();
  renderAccounts();
  const context = form.part('fieldset', {'data-context': ''});
  context.add(context.text('legend', LABEL.context));
  for (const name of CONTEXT_FIELDS) {
    context.add(context.field(FIELD_TEXT[name], context.input(draft.context[name], value => { draft.context[name] = value; showHints(); }, {'data-input': name})));
  }
  const window = form.part('fieldset', {'data-window': ''});
  window.add(window.text('legend', LABEL.window));
  for (const name of ['publication_from', 'publication_to']) {
    window.add(window.field(FIELD_TEXT[name], window.input(draft[name], value => { draft[name] = value; }, {'data-input': name})));
  }
  form.add(criteria.mount, accounts.mount, context.mount, window.mount, text('original_input', draft, {rows: '6'}), hints.mount);
  showHints();
  part.add(form.mount);
}

function refusedNodes(part, response) {
  return response.error?.code === ERROR.NOT_FOUND ? [part.text('p', VIEW_STATE_TEXT['not-found'], {'data-view-state': 'not-found'})]
    : errorNodes(part, response.error);
}

/** The brief form screen for a new campaign (R1) or a new version of the current brief (R2). */
export function openBriefForm(ctx, query) {
  const {ui, api} = ctx;
  const revise = query.view === 'edit-brief';
  let closed = false;
  const draft = emptyBrief();
  let catalogs = null, choices = null, started = null, formPart = null;
  ui.add(ui.text('h2', revise ? LABEL.editBrief : LABEL.newBrief));
  const notice = ui.part('div', {'data-choices-notice': ''});
  ui.add(notice.mount);
  if (!revise) { loadOptions(); return {close() { closed = true; }}; }
  if (query.campaign === null || query.campaign === 'invalid') { ui.add(ui.text('p', VIEW_STATE_TEXT['not-found'], {'data-view-state': 'not-found'})); return {close() {}}; }
  let heads = null;
  const headsPart = ui.part('div', {'data-heads-part': ''});
  ui.add(headsPart.mount);
  async function loadHeads() {
    const next = await readHeads(api, query.campaign);
    if (closed) return null;
    headsPart.clear();
    if (next.kind !== 'heads') { headsPart.add(...refusedNodes(headsPart, next)); return null; }
    heads = next;
    headsPart.add(headsLine(headsPart, heads), headsPart.button(LABEL.reload, loadHeads, {'data-reload': ''}));
    return heads;
  }
  (async () => {
    const first = await loadHeads();
    if (!first?.current_brief_id) return;
    const response = await api.read(`/briefs/${first.current_brief_id}`);
    if (closed) return;
    if (response.kind !== 'read') { ui.add(...refusedNodes(ui, response)); return; }
    const document = response.data.document;
    if (document?.state === 'unreadable') { ui.add(ui.text('p', codeText(UNREADABLE_TEXT, document.code), {'data-unreadable': ''})); return; }
    Object.assign(draft, briefDraft(document));
    // The revise form offers the choices of the brief's catalog; without them the typed fields stay.
    const options = draft.catalog_id ? await api.read(`/brief-options?catalog_id=${encodeURIComponent(draft.catalog_id)}`) : null;
    if (closed) return;
    if (options?.kind === 'read') choices = options.data;
    start();
  })();
  /** R18: fill the default catalog and offer the others; with no catalog show the setup guidance; a refused read keeps typed text. */
  async function loadOptions() {
    const response = await api.read('/brief-options');
    if (closed) return;
    if (response.kind !== 'read') { ui.add(...refusedNodes(ui, response)); start(); return; }
    const ids = (response.data.catalogs ?? []).map(item => item?.catalog_id).filter(id => typeof id === 'string');
    if (!ids.length) {
      const setup = ui.part('section', {'data-setup': ''});
      setup.add(setup.text('h3', LABEL.setupTitle), setup.text('p', LABEL.setupHelp), setup.value('pre', SETUP_COMMANDS));
      ui.add(setup.mount);
      return;
    }
    const fallback = response.data.default_catalog_id;
    draft.catalog_id = typeof fallback === 'string' ? fallback : ids[0];
    catalogs = ids;
    if (response.data.catalog_id === draft.catalog_id) useChoices(response.data);
    start();
  }
  /** Take the R18 choices of the chosen catalog; an unchanged starting document follows the catalog (S12-P4). */
  function useChoices(data) {
    choices = data;
    const begin = startingBrief(data, ctx.translator);
    if (started === null || started === startKey(draft)) {
      if (begin) Object.assign(draft, begin);
      started = startKey(draft);
    }
  }
  async function chooseCatalog(id) {
    if (choices?.catalog_id === id) return;
    const response = await api.read(`/brief-options?catalog_id=${encodeURIComponent(id)}`);
    if (closed || draft.catalog_id !== id) return;
    notice.clear();
    if (response.kind === 'read') useChoices(response.data);
    else { choices = null; notice.add(...refusedNodes(notice, response)); }
    render();
  }
  function render() {
    formPart.clear();
    briefForm(formPart, draft, {catalogs, choices, onCatalog: chooseCatalog});
  }
  function start() {
    if (started === null) started = startKey(draft);
    formPart = ui.part('div', {'data-brief-form-part': ''});
    ui.add(formPart.mount);
    render();
    const actions = ui.part('div', {'data-brief-actions': ''});
    ui.add(actions.mount);
    const command = createCommand(actions, api, {onDone: receipt => {
      ctx.go({view: 'interpretation', campaign: revise ? query.campaign : receipt.campaign_id, brief: receipt.brief_id});
    }});
    actions.add(actions.button(LABEL.submitBrief, () => {
      const payload = {brief: briefDocument(draft)};
      if (!revise) return command.submit('/campaigns', {target: null, expectedHead: null, payload});
      return command.submit(`/campaigns/${query.campaign}/briefs`, {target: null, expectedHead: heads?.brief_version ?? null, payload});
    }, {'data-submit': ''}));
  }
  return {draft, close() { closed = true; }};
}

/** Campaign history: brief versions (R10), shortlist revisions (R11) and comparisons (R19), newest first, with
 * paging; the first R19 page also gives the newest ranking assessments with their count (S12-P2, S12-P3). */
export function openCampaign(ctx, query) {
  const {ui, api} = ctx;
  let closed = false;
  const id = query.campaign;
  ui.add(ui.text('h2', LABEL.campaign));
  ui.add(ctx.link(ui, LABEL.editBrief, {view: 'edit-brief', campaign: id}, {'data-edit-brief': ''}),
    ctx.link(ui, LABEL.newBrief, {view: 'new-brief'}, {'data-new-brief': ''}));
  // Server pages of the campaign that stay outside the decision screens.
  const pages = ui.part('nav', {'data-campaign-pages': ''});
  pages.add(pages.text('a', LABEL.taskForm, {href: `/campaigns/${id}/tasks/new`, 'data-page': 'task-form'}),
    pages.text('a', LABEL.planning, {href: `/campaigns/${id}/planning`, 'data-page': 'planning'}),
    pages.text('a', LABEL.datasetComparison, {href: `/campaigns/${id}/dataset-comparison`, 'data-page': 'dataset-comparison'}));
  ui.add(pages.mount);
  const briefs = ui.part('section', {'data-brief-history': ''});
  const shortlists = ui.part('section', {'data-shortlist-history': ''});
  const comparisons = ui.part('section', {'data-comparison-history': ''});
  const rankings = ui.part('section', {'data-ranking-history': ''});
  briefs.add(briefs.text('h3', LABEL.briefHistory));
  shortlists.add(shortlists.text('h3', LABEL.shortlistHistory));
  comparisons.add(comparisons.text('h3', LABEL.comparisonHistory));
  rankings.add(rankings.text('h3', LABEL.rankingHistory));
  ui.add(briefs.mount, shortlists.mount, comparisons.mount, rankings.mount);
  const briefItem = (part, item) => {
    const entry = part.part('li', {'data-brief-id': item.brief_id ?? item.id ?? ''});
    entry.add(entry.text('strong', tr => tr.t('decisions.briefVersion', {version: item.version})),
      entry.value('span', item.objective, {'data-field': 'objective'}), entry.value('span', item.target_market, {'data-field': 'target_market'}),
      entry.text('small', tr => tr.t('decisions.recorded', {actor: item.recorded_by, at: item.recorded_at})),
      ctx.link(entry, LABEL.openBrief, {view: 'interpretation', campaign: id, brief: item.brief_id ?? item.id}));
    return entry.mount;
  };
  const shortlistItem = (part, item) => {
    const shortlistId = item.shortlist_id ?? item.id;
    const entry = part.part('li', {'data-shortlist-id': shortlistId ?? ''});
    entry.add(entry.text('strong', tr => tr.t('decisions.shortlistVersion', {version: item.version})),
      entry.text('span', codeText(STATUS_TEXT, item.status), {'data-status': item.status ?? ''}),
      entry.text('span', codeText(METHOD_LABEL_TEXT, item.method_label), {'data-method-label': item.method_label ?? ''}),
      entry.text('small', tr => tr.t('decisions.recorded', {actor: item.recorded_by, at: item.recorded_at})));
    const summary = item.selection_summary;
    if (summary && Number.isSafeInteger(summary.selected_count)) entry.add(entry.text('span', tr => tr.t('decisions.selectedCount', {count: summary.selected_count})));
    if (summary?.empty_reason) entry.add(entry.text('span', codeText(EMPTY_REASON_TEXT, summary.empty_reason)));
    if (item.source_shortlist_id) entry.add(entry.text('span', LABEL.source), entry.code(item.source_shortlist_id));
    entry.add(ctx.link(entry, LABEL.openShortlist, {view: 'shortlist', campaign: id, shortlist: shortlistId}));
    return entry.mount;
  };
  const comparisonItem = (part, item) => {
    const entry = part.part('li', {'data-comparison-id': item.comparison_id ?? ''});
    entry.add(entry.text('span', codeText(SOURCE_MODE_TEXT, item.source_mode), {'data-source-mode': item.source_mode ?? ''}),
      entry.text('small', tr => tr.t('decisions.prepared', {actor: item.prepared_by, at: item.prepared_at})),
      ctx.link(entry, LABEL.openComparison, {view: 'comparison', campaign: id, comparison: item.comparison_id}));
    return entry.mount;
  };
  const rankingItem = item => {
    const entry = rankings.part('li', {'data-assessment-id': item.assessment_id ?? ''});
    entry.add(entry.text('span', codeText(STATUS_TEXT, item.status), {'data-status': item.status ?? ''}));
    if (item.reason) entry.add(entry.code(item.reason, {'data-reason-code': ''}));
    const configuration = item.configuration;
    if (configuration?.state === 'unreadable') entry.add(entry.text('p', codeText(UNREADABLE_TEXT, configuration.code), {'data-unreadable': ''}));
    else if (configuration) {
      const facts = entry.part('span', {'data-configuration': ''});
      facts.add(facts.text('small', LABEL.configuration), facts.code(configuration.method_version), facts.value('code', configuration.model),
        facts.value('code', configuration.model_version), facts.code(configuration.execution_mode));
      entry.add(facts.mount);
    }
    if (item.operation_id) entry.add(entry.text('a', LABEL.cost, {href: `/costs/${item.operation_id}`, 'data-cost': ''}));
    if (item.shortlist_id) entry.add(ctx.link(entry, LABEL.savedResult, {view: 'shortlist', campaign: id, shortlist: item.shortlist_id}, {'data-saved-result': ''}));
    entry.add(entry.value('small', item.recorded_at, {'data-recorded-at': ''}));
    return entry.mount;
  };
  const showRankings = data => {
    const items = data.ranking_assessments ?? [];
    const list = rankings.make('ul');
    for (const item of items) list.append(rankingItem(item));
    rankings.add(items.length ? list : rankings.text('p', LABEL.noRankings, {'data-view-state': 'empty'}));
    if (data.ranking_assessments_truncated) {
      rankings.add(rankings.text('p', tr => tr.t('decisions.rankingTruncated', {shown: items.length, count: data.ranking_assessment_count}),
        {'data-ranking-truncated': ''}));
    }
  };
  const EMPTY = {shortlists: LABEL.noShortlists, comparisons: LABEL.noComparisons};
  async function page(part, path, key, render, list, cursor = null) {
    const response = await api.read(cursor === null ? path : `${path}?cursor=${encodeURIComponent(cursor)}`);
    if (closed) return;
    if (response.kind !== 'read') { part.add(...refusedNodes(part, response)); return; }
    if (key === 'comparisons' && cursor === null) showRankings(response.data);
    const items = response.data[key] ?? [];
    if (!items.length && cursor === null) part.add(part.text('p', EMPTY[key] ?? VIEW_STATE_TEXT.empty, {'data-view-state': 'empty'}));
    for (const item of items) list.append(render(part, item));
    if (response.data.next_cursor) {
      const more = part.button(LABEL.more, () => { more.setAttribute('hidden', ''); page(part, path, key, render, list, response.data.next_cursor); }, {'data-more': ''});
      part.add(more);
    }
  }
  const briefList = briefs.make('ul'), shortlistList = shortlists.make('ul'), comparisonList = comparisons.make('ul');
  briefs.add(briefList);
  shortlists.add(shortlistList);
  comparisons.add(comparisonList);
  page(briefs, `/campaigns/${id}/briefs`, 'briefs', briefItem, briefList);
  page(shortlists, `/campaigns/${id}/shortlists`, 'shortlists', shortlistItem, shortlistList);
  page(comparisons, `/campaigns/${id}/comparisons`, 'comparisons', comparisonItem, comparisonList);
  return {close() { closed = true; }};
}

function criterionNodes(part, criterion) {
  const id = criterion.criterion_id ?? criterion.id;
  const entry = part.part('li', {'data-criterion-id': id ?? ''});
  entry.add(entry.value('strong', criterion.label, {'data-field': 'label'}), entry.code(id),
    entry.text('span', codeText(KIND_TEXT, criterion.kind)), entry.value('span', criterion.value, {'data-field': 'value'}),
    entry.text('small', criterion.required === false || criterion.importance === 'preference' ? LABEL.preference : LABEL.required));
  if (criterion.truncated_fields?.length) entry.add(entry.text('small', LABEL.shortened));
  return entry.mount;
}
export function criteriaList(part, criteria, attributes = {}) {
  const list = part.make('ul', attributes);
  for (const criterion of criteria ?? []) list.append(criterionNodes(part, criterion));
  return list;
}

/** The exact brief (R9), its interpretations (R9 list, R17 pages, R12 detail), the explicit
 * interpretation choice and the brief actions R3, R4 and R5. The choice starts at the human
 * criteria and changes only on "use this interpretation"; no method is preselected. */
export function openInterpretation(ctx, query) {
  const {ui, api} = ctx;
  let closed = false, chosen = null, method = null, heads = null, briefData = null, detailToken = 0;
  if (query.campaign === null || query.campaign === 'invalid' || query.brief === null || query.brief === 'invalid'
      || query.interpretation === 'invalid') {
    ui.add(ui.text('p', VIEW_STATE_TEXT['not-found'], {'data-view-state': 'not-found'}));
    return {close() {}};
  }
  const briefPart = ui.part('section', {'data-brief': ''});
  const listPart = ui.part('section', {'data-interpretations': ''});
  const detailPart = ui.part('section', {'data-interpretation': ''});
  const actionPart = ui.part('section', {'data-brief-actions': ''});
  ui.add(briefPart.mount, listPart.mount, detailPart.mount, actionPart.mount);

  function renderBrief(data) {
    briefPart.clear();
    briefPart.add(briefPart.text('h2', tr => tr.t('decisions.briefVersion', {version: data.version})),
      briefPart.text('small', tr => tr.t('decisions.recorded', {actor: data.recorded_by, at: data.recorded_at})));
    const document = data.document;
    if (document?.state === 'unreadable') { briefPart.add(briefPart.text('p', codeText(UNREADABLE_TEXT, document.code), {'data-unreadable': ''})); }
    else if (document) {
      const facts = briefPart.make('dl');
      for (const name of ['catalog_id', 'brand_id', 'objective', 'target_market']) {
        facts.append(briefPart.text('dt', FIELD_TEXT[name]), briefPart.value('dd', document[name], {'data-field': name}));
      }
      facts.append(briefPart.text('dt', FIELD_TEXT.product_ids), briefPart.value('dd', (document.product_ids ?? []).join(', '), {'data-field': 'product_ids'}),
        briefPart.text('dt', FIELD_TEXT.platforms), briefPart.value('dd', (document.platforms ?? []).join(', '), {'data-field': 'platforms'}));
      for (const name of CONTEXT_FIELDS) facts.append(briefPart.text('dt', FIELD_TEXT[name]), briefPart.value('dd', document.context?.[name], {'data-field': name}));
      for (const name of ['publication_from', 'publication_to']) facts.append(briefPart.text('dt', FIELD_TEXT[name]), briefPart.value('dd', document[name], {'data-field': name}));
      facts.append(briefPart.text('dt', FIELD_TEXT.known_accounts), briefPart.value('dd',
        (document.known_accounts ?? []).map(item => `${item.platform}:${item.namespace}:${item.native_id}`).join(', '), {'data-field': 'known_accounts'}));
      facts.append(briefPart.text('dt', FIELD_TEXT.original_input), briefPart.value('dd', document.original_input, {'data-field': 'original_input'}));
      briefPart.add(facts, briefPart.text('h3', LABEL.humanCriteria), criteriaList(briefPart, document.criteria, {'data-human-criteria': ''}));
      if (document.truncated_fields?.length) briefPart.add(briefPart.text('small', LABEL.shortened));
    }
    const profile = data.executable_profile;
    briefPart.add(briefPart.text('h3', LABEL.profile));
    if (profile === null || profile === undefined) briefPart.add(briefPart.text('p', LABEL.legacyProfile, {'data-profile': 'legacy'}));
    else if (profile.state === 'unreadable') briefPart.add(briefPart.text('p', codeText(UNREADABLE_TEXT, profile.code), {'data-unreadable': ''}));
    else {
      briefPart.add(briefPart.code(profile.criteria_profile_version, {'data-profile': 'criteria'}), briefPart.code(profile.comparison_method_version),
        briefPart.code(profile.ranking_profile?.version), briefPart.code(profile.coverage_profile?.version));
    }
    // R9 route state: the current server configuration of interpretation, not a saved value.
    const route = data.interpretation_route;
    if (route) {
      const state = route.status === 'configured' ? route.execution_mode : route.status;
      briefPart.add(briefPart.text('p', codeText(ROUTE_TEXT, state), {'data-interpretation-route': state ?? ''}));
      if (route.reason) briefPart.add(briefPart.code(route.reason, {'data-route-reason': ''}));
    }
  }
  function interpretationItem(part, list, item) {
    const id = item.interpretation_id;
    const entry = part.part('li', {'data-interpretation-id': id ?? ''});
    entry.add(ctx.link(entry, LABEL.interpretation, {...query, interpretation: id}), entry.code(id),
      entry.text('span', codeText(STATUS_TEXT, item.status), {'data-status': item.status ?? ''}));
    if (item.reason) entry.add(entry.code(item.reason, {'data-reason-code': ''}));
    list.append(entry.mount);
  }
  function renderList(data) {
    listPart.clear();
    listPart.add(listPart.text('h3', LABEL.interpretations));
    const list = listPart.make('ul');
    for (const item of data.interpretations ?? []) interpretationItem(listPart, list, item);
    listPart.add(list, listPart.text('p', tr => tr.t('decisions.interpretationCount', {shown: (data.interpretations ?? []).length,
      count: data.interpretation_count ?? 0}), {'data-interpretation-count': String(data.interpretation_count ?? 0)}));
    if (data.interpretations_truncated) listPart.add(listPart.button(LABEL.allInterpretations, () => loadHistory(null, true), {'data-all-interpretations': ''}));
  }
  async function loadHistory(cursor, replace) {
    const path = `/briefs/${query.brief}/interpretations`;
    const response = await api.read(cursor === null ? path : `${path}?cursor=${encodeURIComponent(cursor)}`);
    if (closed) return;
    if (replace) { listPart.clear(); listPart.add(listPart.text('h3', LABEL.interpretations)); }
    listPart.mount.querySelector?.('[data-more]')?.setAttribute('hidden', '');
    if (response.kind !== 'read') { listPart.add(...errorNodes(listPart, response.error)); return; }
    const list = listPart.make('ul', {'data-history-page': cursor ?? 'first'});
    for (const item of response.data.interpretations ?? []) interpretationItem(listPart, list, item);
    listPart.add(list);
    if (response.data.next_cursor) listPart.add(listPart.button(LABEL.more, () => loadHistory(response.data.next_cursor, false), {'data-more': ''}));
  }
  async function loadDetail(id) {
    const token = ++detailToken;
    detailPart.clear();
    if (id === null) return;
    const response = await api.read(`/interpretations/${id}`);
    if (closed || token !== detailToken) return;
    if (response.kind !== 'read') { detailPart.add(...refusedNodes(detailPart, response)); return; }
    const data = response.data;
    const producer = data.producer ?? data.generated_by;
    detailPart.add(detailPart.text('h3', LABEL.interpretation), detailPart.code(data.interpretation_id ?? id, {'data-detail-id': ''}),
      detailPart.text('span', codeText(STATUS_TEXT, data.status), {'data-status': data.status ?? ''}));
    if (data.reason) detailPart.add(detailPart.text('p', reasonText(data.reason)), detailPart.code(data.reason, {'data-reason-code': ''}));
    if (producer) detailPart.add(detailPart.text('small', LABEL.producer), detailPart.code(producer.actor_id), detailPart.code(producer.kind));
    const configuration = data.configuration;
    if (configuration?.state === 'unreadable') detailPart.add(detailPart.text('p', codeText(UNREADABLE_TEXT, configuration.code), {'data-unreadable': ''}));
    else if (configuration) {
      const facts = detailPart.part('p', {'data-configuration': ''});
      facts.add(facts.text('small', LABEL.configuration), facts.value('code', configuration.model), facts.value('code', configuration.model_version),
        facts.code(configuration.method_version), facts.code(configuration.schema_version), facts.code(configuration.execution));
      detailPart.add(facts.mount);
    }
    if (data.operation_id) detailPart.add(detailPart.text('a', LABEL.cost, {href: `/costs/${data.operation_id}`, 'data-cost': ''}));
    const usage = data.usage;
    if (usage && usage.state !== 'unreadable' && Number.isSafeInteger(usage.input_tokens) && Number.isSafeInteger(usage.output_tokens)) {
      detailPart.add(detailPart.text('p', tr => tr.t('decisions.usage', {input: usage.input_tokens, output: usage.output_tokens}), {'data-usage': ''}));
    }
    const human = briefData?.data.document?.criteria ?? [];
    const humanIds = new Set(human.map(item => item.id));
    const profile = Array.isArray(data.executable_profile?.criteria) ? data.executable_profile.criteria : [];
    const generated = Array.isArray(data.generated_criteria) ? data.generated_criteria
      : profile.filter(item => !humanIds.has(item.criterion_id ?? item.id));
    detailPart.add(detailPart.text('h4', LABEL.humanCriteria), criteriaList(detailPart, human, {'data-human-criteria': ''}),
      detailPart.text('h4', LABEL.generatedCriteria), criteriaList(detailPart, generated, {'data-generated-criteria': ''}));
    if (data.selectable === true) {
      detailPart.add(detailPart.button(LABEL.useInterpretation, () => { chosen = data.interpretation_id ?? id; renderActions(); }, {'data-use-interpretation': ''}));
    } else detailPart.add(detailPart.text('p', LABEL.notSelectable, {'data-not-selectable': ''}));
  }

  let actionsBuilt = false, choice = null, receiptPart = null;
  function renderChoice() {
    choice.clear();
    if (chosen === null) choice.add(choice.text('p', LABEL.chosenHuman, {'data-chosen': 'human'}));
    else {
      choice.add(choice.text('p', tr => tr.t('decisions.chosenInterpretation', {id: chosen}), {'data-chosen': chosen}),
        choice.button(LABEL.useHuman, () => { chosen = null; renderChoice(); }, {'data-use-human': ''}));
    }
  }
  function renderActions() {
    if (actionsBuilt) { renderChoice(); return; }
    actionsBuilt = true;
    const allowed = briefData.actions;
    const target = query.brief, briefVersion = () => briefData.data.current_brief_version ?? briefData.data.version;
    choice = actionPart.part('div', {'data-choice': ''});
    const headsPart = actionPart.part('div', {'data-heads-part': ''});
    actionPart.add(choice.mount, headsPart.mount);
    renderChoice();
    const showHeads = () => {
      headsPart.clear();
      if (heads?.kind === 'heads') headsPart.add(headsLine(headsPart, heads));
      else if (heads) headsPart.add(...errorNodes(headsPart, heads.error));
      headsPart.add(headsPart.button(LABEL.reload, async () => { heads = await readHeads(api, query.campaign); if (!closed) showHeads(); }, {'data-reload': ''}));
    };
    showHeads();
    if (allowed.includes('interpret_criteria')) {
      const part = actionPart.part('div', {'data-action': 'interpret_criteria'});
      actionPart.add(part.mount);
      const command = createCommand(part, api, {onDone: receipt => {
        part.add(part.text('span', codeText(STATUS_TEXT, receipt.status), {'data-receipt-status': receipt.status ?? ''}));
        load();
        if (receipt.interpretation_id) ctx.go({...query, interpretation: receipt.interpretation_id});
      }});
      part.add(part.button(LABEL.interpret, () => command.submit(`/campaigns/${query.campaign}/interpretations`,
        {target, expectedHead: briefVersion(), payload: {}}), {'data-submit': 'interpret'}));
    }
    if (allowed.includes('prepare_comparison')) {
      const part = actionPart.part('div', {'data-action': 'prepare_comparison'});
      actionPart.add(part.mount);
      const command = createCommand(part, api, {onDone: receipt => {
        if (receipt.comparison_id) ctx.go({view: 'comparison', campaign: query.campaign, comparison: receipt.comparison_id});
      }});
      part.add(part.button(LABEL.prepareComparison, () => command.submit(`/campaigns/${query.campaign}/comparisons`,
        {target, expectedHead: briefVersion(), payload: {interpretation_id: chosen}}), {'data-submit': 'prepare_comparison'}));
    }
    if (allowed.includes('recommend')) {
      const part = actionPart.part('fieldset', {'data-action': 'recommend'});
      actionPart.add(part.mount);
      part.add(part.text('legend', LABEL.chooseMethod));
      for (const name of ['deterministic', 'ranked']) {
        const radio = part.make('input', {type: 'radio', name: 'recommendation-method', value: name, 'data-method': name});
        radio.checked = false;
        radio.addEventListener('change', () => { if (radio.checked) method = name; });
        part.add(part.field(METHOD_TEXT[name], radio));
      }
      const hint = part.part('p', {'data-method-hint': ''});
      receiptPart = part.part('div', {'data-receipt': ''});
      part.add(hint.mount);
      const command = createCommand(part, api, {onDone: receipt => {
        receiptPart.clear();
        receiptPart.add(receiptPart.text('span', codeText(STATUS_TEXT, receipt.status), {'data-receipt-status': receipt.status ?? ''}));
        if (receipt.reason) receiptPart.add(receiptPart.text('p', reasonText(receipt.reason)), receiptPart.code(receipt.reason, {'data-reason-code': ''}));
        if (receipt.disposition) receiptPart.add(receiptPart.text('span', codeText(DISPOSITION_TEXT, receipt.disposition.status), {'data-disposition': receipt.disposition.status ?? ''}));
        if (receipt.shortlist_id) ctx.go({view: 'shortlist', campaign: query.campaign, shortlist: receipt.shortlist_id});
      }});
      part.add(receiptPart.mount, part.button(LABEL.recommend, () => {
        hint.clear();
        if (method === null) { hint.add(hint.text('span', LABEL.methodRequired)); return null; }
        const expectedHead = heads?.kind === 'heads' ? {brief_version: heads.brief_version, shortlist_version: heads.shortlist_version} : null;
        return command.submit(`/campaigns/${query.campaign}/recommendations`, {target, expectedHead, payload: {method, interpretation_id: chosen}});
      }, {'data-submit': 'recommend'}));
    }
  }

  async function load() {
    const [response, nextHeads] = await Promise.all([api.read(`/briefs/${query.brief}`), readHeads(api, query.campaign)]);
    if (closed) return;
    heads = nextHeads;
    if (response.kind !== 'read') { briefPart.clear(); briefPart.add(...refusedNodes(briefPart, response)); return; }
    briefData = {data: response.data, actions: response.allowed_actions};
    renderBrief(response.data);
    renderList(response.data);
    renderActions();
  }
  load().then(() => { if (!closed && query.interpretation) loadDetail(query.interpretation); });
  let current = query.interpretation;
  return {
    update(next) {
      if (next.interpretation === current) return;
      current = next.interpretation;
      if (current === 'invalid') { detailPart.clear(); detailPart.add(detailPart.text('p', VIEW_STATE_TEXT['not-found'], {'data-view-state': 'not-found'})); return; }
      loadDetail(current);
    },
    close() { closed = true; },
  };
}
