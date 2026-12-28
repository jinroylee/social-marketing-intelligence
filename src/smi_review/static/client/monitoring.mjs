/** The monitoring workspace M1 (S20): topics, one topic, one capture, the three assessment histories and one assessment, mounted on
 * `[data-monitoring]`. S23 adds the engagement method: the list `/monitoring/engagement-assessments` (MR7), the detail
 * `/monitoring/engagement-assessments/{id}` (MR8 with the source-free MR1 method configuration) and the engagement form of the topic view. The address selects the view; the query keys `window` and `assessment` select the inspector value.
 * S24 adds the semantic shift method in the same way: the list `/monitoring/semantic-shift-assessments` (MR7), the detail
 * `/monitoring/semantic-shift-assessments/{id}` (MR8 with the source-free MR1 method configuration) and the shift form of the topic
 * view (MC8). With no definition the shift panel shows only the configuration text and no form control. An address of an unknown
 * kind with an ID is the not-found topic view, so it makes no read.
 *
 * Reads go through freshness, one key for each open read (`wanted`). A list shows one page; "Next" opens the key of the next cursor and
 * closes the key before. The form and command state is the pure reducer of `monitoring-form.mjs`: this module gives it each event and
 * performs its effects, and it enables a control only when `offers` gives it. Its `read` effects (the read after a receipt, and the
 * recovery reads) are the only reads outside a freshness key; they are MR2 reads, which are source-free.
 *
 * `render` updates each panel whose inputs changed. A panel is built again as a whole, so an element that left the page keeps no governed
 * value; the form controls are built once and only synchronized, so an edit, the caret and the focus stay. A governed value shows only
 * while its freshness key has a lease. Every value shows through `monitoringDisplay`; stored text is only text nodes.
 */
import {ERROR, RETRY} from './registry.mjs';
import {UNAVAILABLE} from './freshness.mjs';
import {staleBoundMs} from './discovery.mjs';
import {registerInspectorKind} from './workspace.mjs';
import {METRIC_MEANING, MONITORING_DISPLAY as M, MONITORING_FIELD_TEXT as LABEL, MONITORING_MAPS, SHIFT_DEFINITION_TEXT, STATEMENT_ITEMS, countDisplay, monitoringDisplay,
  monitoringDisplayAt, monitoringDisplayAttributes} from './monitoring-display.mjs';
import {CONFLICT_EVENT, INTEGER_SETTINGS, NEW_TOPIC, SETTINGS, fieldErrors, initialMonitoring, isDirty, newTopicRead, newerVersion, offers,
  reduceMonitoring, topicRead} from './monitoring-form.mjs';
import {mountHistoryPanel} from './monitoring-history-view.mjs';
import {mountInvestigation, readInvestigationAddress} from './investigation.mjs';

const UUID = /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/;
const TOPIC_KEY = /^[a-z0-9_-]{1,80}$/;
const METHODS = Object.freeze({volume: '/monitoring/assessments', controversy: '/monitoring/semantic-assessments', engagement: '/monitoring/engagement-assessments',
  semantic_shift: '/monitoring/semantic-shift-assessments'});
/** The address segment of each assessment list and detail view. */
const METHOD_OF_SEGMENT = Object.freeze({assessments: 'volume', 'semantic-assessments': 'controversy', 'engagement-assessments': 'engagement',
  'semantic-shift-assessments': 'semantic_shift'});
/** The methods whose detail view also shows the source-free method configuration of MR1 (S23 AC12, S24 AC14). */
const CONFIGURED_METHODS = Object.freeze(['engagement', 'semantic_shift']);
/** The two histories that the topic view shows; the engagement history has its own view only. */
const TOPIC_HISTORIES = Object.freeze(['volume', 'controversy']);
/** The method of the assessment that each assessment command records. */
const COMMAND_METHOD = Object.freeze({assessVolume: 'volume', assessEngagement: 'engagement', assessControversy: 'controversy', assessSemanticShift: 'semantic_shift'});
/** The inputs of the engagement form: an edit of one ends the shown refusal of that form (S23 E103). */
const ENGAGEMENT_INPUTS = Object.freeze(['engagement_detection_window_id', 'engagement_baseline_window_id']);
const WORKSPACE_KEYS = Object.freeze(['lineage', 'scope', 'turn', 'candidate']);
const plain = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const items = value => (Array.isArray(value) ? value : []);
const positive = (text, fallback) => (/^[1-9][0-9]{0,4}$/.test(text ?? '') ? Number(text) : fallback);
const code = value => (typeof value === 'string' ? value : null);

// Addresses ----------------------------------------------------------------------------------------------------------------

/** The view of one page address: `{view, topic?, method?, id?}`. A malformed key or ID gives the view with `id` or `topic` null. */
export function readAddress(pathname) {
  let parts;
  try { parts = pathname.split('/').slice(1).map(decodeURIComponent); } catch { parts = pathname.split('/').slice(1).map(() => ''); }
  // S22: the window, alert, investigation and promotion views of M2.
  const m2 = readInvestigationAddress(parts);
  if (m2 !== null) return m2;
  const [, kind, id] = parts;
  const record = UUID.test(id ?? '') ? id : null;
  if (kind === 'observations') return {view: 'capture', id: record};
  const method = Object.hasOwn(METHOD_OF_SEGMENT, kind ?? '') ? METHOD_OF_SEGMENT[kind] : null;
  if (method !== null) return id === undefined ? {view: 'assessments', method} : {view: 'assessment', method, id: record};
  // S24 E153: an address of an unknown kind with an ID is no topic address.
  if (kind !== 'topics' && id !== undefined) return {view: 'topic', topic: null};
  return id === undefined ? {view: 'topics'} : {view: 'topic', topic: TOPIC_KEY.test(id) ? id : null};
}

/** The one value of a query key: null when it is absent, undefined when it is repeated or does not have the form of `pattern`. */
function single(params, name, valid) {
  const values = params.getAll(name);
  if (!values.length) return null;
  return values.length === 1 && valid(values[0]) ? values[0] : undefined;
}

/** The inspector selection of one query: `{kind: 'window'|'assessment', …}` or null. `assessment` comes before `window`; a repeated or
 * invalid key selects nothing; a key of the shared workspace has the inspector (AC12). */
export function readMonitoringSelection(search) {
  const params = new URLSearchParams(search);
  if (WORKSPACE_KEYS.some(name => params.has(name))) return null;
  const assessment = single(params, 'assessment', value => {
    const [method, id, ...rest] = value.split(':');
    return Object.hasOwn(METHODS, method) && rest.length === 0 && UUID.test(id ?? '');
  });
  if (assessment === undefined) return null;
  if (assessment !== null) return {kind: 'assessment', method: assessment.split(':')[0], id: assessment.split(':')[1]};
  const window = single(params, 'window', value => UUID.test(value));
  return typeof window === 'string' ? {kind: 'window', id: window} : null;
}

/** Classify the answer of one command as a reducer event. */
export function monitoringEvent(response) {
  if (response.kind === 'command') return {type: response.data.status === 'duplicate' ? 'duplicate' : 'accepted', receipt: response.data};
  const error = response.error ?? {}, reason = code(error.reason);
  if (error.retry_kind === RETRY.UNKNOWN_EXTERNAL_RESPONSE) return {type: 'uncertain'};
  if (error.code === ERROR.CONFLICT) return {type: CONFLICT_EVENT, reason, currentVersion: Number.isSafeInteger(error.current_head) ? error.current_head : null};
  return {type: 'refused', reason};
}

const PATHS = Object.freeze({
  save: key => `/monitoring/topics/${key}/revisions`,
  activate: key => `/monitoring/topics/${key}/activation`,
  pause: key => `/monitoring/topics/${key}/pause`,
  collect: key => `/monitoring/topics/${key}/collections`,
  assessVolume: () => '/monitoring/assessments/volume',
  assessEngagement: () => '/monitoring/assessments/engagement',
  assessControversy: () => '/monitoring/assessments/controversy',
  assessSemanticShift: () => '/monitoring/assessments/semantic_shift',
});

// Texts --------------------------------------------------------------------------------------------------------------------

const TITLE = Object.freeze({
  topics: tr => tr.t('monitoring.title.topics'),
  topic: tr => tr.t('monitoring.title.topic'),
  capture: tr => tr.t('monitoring.title.capture'),
  volume: tr => tr.t('monitoring.title.volume'),
  controversy: tr => tr.t('monitoring.title.controversy'),
  engagement: tr => tr.t('monitoring.title.engagement'),
  volumeAssessment: tr => tr.t('monitoring.title.volumeAssessment'),
  controversyAssessment: tr => tr.t('monitoring.title.controversyAssessment'),
  engagementAssessment: tr => tr.t('monitoring.title.engagementAssessment'),
  semantic_shift: tr => tr.t('monitoring.shift.listTitle'),
  semantic_shiftAssessment: tr => tr.t('monitoring.shift.assessmentTitle'),
  semantic_shiftAlert: tr => tr.t('monitoring.shift.alertTitle'),
  window: tr => tr.t('promotion.title.window'),
  volumeAlert: tr => tr.t('investigation.title.volumeAlert'),
  controversyAlert: tr => tr.t('investigation.title.controversyAlert'),
  investigation: tr => tr.t('investigation.title.record'),
  promotion: tr => tr.t('promotion.title.record'),
});
const HISTORY_TITLE = Object.freeze({
  volume: tr => tr.t('monitoring.assessments.volumeTitle'),
  controversy: tr => tr.t('monitoring.assessments.controversyTitle'),
  engagement: tr => tr.t('monitoring.assessments.engagementTitle'),
  semantic_shift: tr => tr.t('monitoring.shift.listTitle'),
});
const HISTORY_LINK = Object.freeze({
  volume: tr => tr.t('monitoring.assessments.volumeLink'),
  controversy: tr => tr.t('monitoring.assessments.controversyLink'),
});
const ASSESSMENT_TITLE = Object.freeze({
  volume: tr => tr.t('monitoring.assessment.volumeTitle'),
  controversy: tr => tr.t('monitoring.assessment.controversyTitle'),
  engagement: tr => tr.t('monitoring.assessment.engagementTitle'),
  semantic_shift: tr => tr.t('monitoring.shift.assessmentTitle'),
});
const ASSESSMENT_NOTE = Object.freeze({
  volume: tr => tr.t('monitoring.volume.note'),
  controversy: tr => tr.t('monitoring.controversy.note'),
  engagement: tr => tr.t('monitoring.engagement.note'),
  semantic_shift: tr => tr.t('monitoring.shift.note'),
});
/** The text of an empty limitation list of each method. */
const NO_LIMITATION = Object.freeze({
  volume: tr => tr.t('monitoring.volume.noLimitation'),
  controversy: tr => tr.t('monitoring.value.none'),
  engagement: tr => tr.t('monitoring.engagement.noLimitation'),
  semantic_shift: tr => tr.t('monitoring.shift.noLimitation'),
});
const SETTING_TEXT = Object.freeze({
  query: tr => tr.t('monitoring.form.query'),
  cadence_minutes: tr => tr.t('monitoring.form.cadence_minutes'),
  window_minutes: tr => tr.t('monitoring.form.window_minutes'),
  max_records: tr => tr.t('monitoring.form.max_records'),
  retention_hours: tr => tr.t('monitoring.form.retention_hours'),
  source_policy_id: tr => tr.t('monitoring.form.source_policy_id'),
});
const ERROR_TEXT = Object.freeze({
  topic_key: tr => tr.t('monitoring.form.error.topic_key'),
  cadence_minutes: tr => tr.t('monitoring.form.error.cadence_minutes'),
  window_minutes: tr => tr.t('monitoring.form.error.window_minutes'),
  max_records: tr => tr.t('monitoring.form.error.max_records'),
  retention_hours: tr => tr.t('monitoring.form.error.retention_hours'),
});
const NOTICE_TEXT = Object.freeze({
  'monitoring.form.fieldErrors': tr => tr.t('monitoring.form.fieldErrors'),
  'monitoring.form.inputRequired': tr => tr.t('monitoring.form.inputRequired'),
  'monitoring.activation.versionChanged': tr => tr.t('monitoring.activation.versionChanged'),
});
const VIEW_TEXT = Object.freeze({
  loading: tr => tr.t('monitoring.view.loading'),
  missing: tr => tr.t('monitoring.notFound'),
  configuration: tr => tr.t('monitoring.view.configuration'),
  withheld: tr => tr.t('monitoring.view.withheld'),
  expired: tr => tr.t('monitoring.view.expired'),
  invalid_metadata: tr => tr.t('monitoring.view.invalidMetadata'),
  [UNAVAILABLE]: tr => tr.t('monitoring.view.unavailable'),
});
const STATE_STEPS = Object.freeze({
  reactivation_required: tr => tr.t('monitoring.polling.reactivationSteps'),
  interval_blocked: tr => tr.t('monitoring.polling.blockedSteps'),
});
const outcomeOf = result => monitoringDisplay(M.volume.fields.outcome, result.receipt?.outcome);
const confirmed = Object.freeze({
  save: (tr, result) => tr.t('monitoring.result.saveConfirmed', {version: result.version}),
  activate: tr => tr.t('monitoring.result.activationConfirmed'),
  pause: tr => tr.t('monitoring.result.pauseConfirmed'),
});
/** The text of one command result by its status and command kind. */
const RESULT_TEXT = Object.freeze({
  accepted: Object.freeze({
    save: (tr, result) => tr.t('monitoring.result.configured', {version: result.version}),
    activate: (tr, result) => tr.t('monitoring.result.activated', {version: result.version}),
    pause: tr => tr.t('monitoring.result.paused'),
    collect: tr => tr.t('monitoring.result.collected'),
    assessVolume: (tr, result) => tr.t('monitoring.result.assessed', {outcome: outcomeOf(result).text(tr)}),
    assessEngagement: (tr, result) => tr.t('monitoring.result.assessed', {outcome: outcomeOf(result).text(tr)}),
    assessControversy: (tr, result) => tr.t('monitoring.result.assessed', {outcome: outcomeOf(result).text(tr)}),
    assessSemanticShift: (tr, result) => tr.t('monitoring.result.assessed', {outcome: outcomeOf(result).text(tr)}),
  }),
  duplicate: Object.freeze({
    ...confirmed,
    pause: (tr, result) => tr.t('monitoring.pause.alreadyPaused', {
      version: monitoringDisplay(M.topic.fields.version, result.activation?.version).text(tr),
      time: monitoringDisplay(M.topic.fields.activations.item.fields.activated_at, result.activation?.at).text(tr)}),
    collect: tr => tr.t('monitoring.result.collectedBefore'),
    assessVolume: (tr, result) => tr.t('monitoring.result.assessedBefore', {outcome: outcomeOf(result).text(tr)}),
    assessEngagement: (tr, result) => tr.t('monitoring.result.assessedBefore', {outcome: outcomeOf(result).text(tr)}),
    assessControversy: (tr, result) => tr.t('monitoring.result.assessedBefore', {outcome: outcomeOf(result).text(tr)}),
    assessSemanticShift: (tr, result) => tr.t('monitoring.result.assessedBefore', {outcome: outcomeOf(result).text(tr)}),
  }),
  proved: confirmed,
});
const reasonDisplay = reason => monitoringDisplay(M.error.fields.reason, reason);
function resultText(result) {
  if (result.status === 'uncertain') return tr => tr.t('monitoring.result.uncertain');
  const text = RESULT_TEXT[result.status]?.[result.kind];
  return text ? tr => text(tr, result) : tr => tr.t('monitoring.result.refused', {reason: reasonDisplay(result.reason).text(tr)});
}

// Rendering of values ------------------------------------------------------------------------------------------------------

/** Value helpers over `part` (`make(tag, attributes)` and `text(tag, fn, attributes)` of a panel or of the shared inspector). */
function kit(part) {
  const shown = (tag, value, attributes = {}) => part.text(tag, value.text, {...attributes, ...monitoringDisplayAttributes(value)});
  const value = (tag, kind, data, attributes) => shown(tag, monitoringDisplay(kind, data), attributes);
  const row = (name, display, label = LABEL[name]) => {
    const node = part.make('p', {'data-monitoring-field': name}), mark = part.make('span');
    mark.textContent = ': ';
    node.append(part.text('span', label), mark, shown('span', display, {'data-monitoring-value': name}));
    return node;
  };
  const field = (name, kind, data, label) => row(name, monitoringDisplayAt(kind, data, [name]), label);
  const fields = (kind, data, ...names) => names.map(name => field(name, kind, data));
  /** Each labelled field that a document holds, one row for each leaf; a nested record is a group. */
  function all(kind, data, skip = []) {
    if (!plain(data) || Object.keys(data).every(name => !Object.hasOwn(kind.fields, name))) return [value('p', kind, data)];
    return Object.entries(kind.fields).filter(([name, leaf]) => !skip.includes(name) && LABEL[name] && (Object.hasOwn(data, name) || leaf.required))
      .flatMap(([name, leaf]) => {
        if (leaf.kind !== 'record' || !plain(data[name]) || data[name].state !== undefined) return [field(name, kind, data)];
        const group = part.make('div', {'data-monitoring-group': name});
        group.append(part.text('strong', LABEL[name]), ...all(leaf, data[name]));
        return [group];
      });
  }
  const section = (name, title, ...nodes) => {
    const node = part.make('section', {'data-monitoring-section': name});
    node.append(part.text('h3', title), ...nodes);
    return node;
  };
  const details = (name, title, ...nodes) => {
    const node = part.make('details', {'data-monitoring-details': name});
    node.append(part.text('summary', title), ...nodes);
    return node;
  };
  const link = (href, fn, name) => part.text('a', fn, {href, 'data-monitoring-link': name});
  const button = (fn, name, onClick, attributes = {}) => {
    const node = part.text('button', fn, {type: 'button', 'data-action': name, ...attributes});
    node.addEventListener('click', onClick);
    return node;
  };
  const note = (fn, name) => part.text('p', fn, {'data-monitoring-note': name});
  return {make: part.make, text: part.text, shown, value, row, field, fields, all, section, details, link, button, note};
}

/** The truthful sample lines of one window (AC10). Each window view shows them, with no control that hides them. */
function sampleLines(k, kind, window) {
  // The last collection of MR1 and MR2 has no sample class and no request duration.
  const known = (...names) => k.fields(kind, window, ...names.filter(name => Object.hasOwn(kind.fields, name)));
  const lines = known('sample_kind', 'sample_class', 'collection_saturated');
  if (window?.collection_saturated === true) lines.push(k.note(tr => tr.t('monitoring.window.saturated'), 'saturated'));
  const received = monitoringDisplayAt(kind, window, ['metrics_retrieved_at']);
  lines.push(typeof window?.metrics_retrieved_at === 'string'
    ? k.text('p', tr => tr.t('monitoring.window.retrievedNotLater', {time: received.text(tr)}), {'data-monitoring-value': 'metrics_retrieved_at'})
    : k.row('metrics_retrieved_at', received), ...known('retrieval_bound_seconds'));
  if (window?.sample_kind === 'synthetic_sample') lines.push(k.note(tr => tr.t('monitoring.window.syntheticNote'), 'synthetic'));
  if (window?.sample_kind === 'live_page_sample') lines.push(k.note(tr => tr.t('monitoring.window.liveNote'), 'live'));
  return lines;
}

/** The summary of one MR5 or MR8 window: identity, times, sample lines and coverage. */
function windowSummary(k, kind, window, nav) {
  const coverage = kind.fields.coverage;
  const nodes = [...k.fields(kind, window, 'window_id', 'topic_version', 'window_start', 'window_end'), ...sampleLines(k, kind, window),
    ...k.fields(coverage, window?.coverage, 'collection_status', 'market_coverage'), k.note(tr => tr.t('monitoring.windows.absenceNote'), 'absence')];
  if (TOPIC_KEY.test(window?.topic_key)) nodes.push(nav.link(k, `/monitoring/topics/${window.topic_key}`, tr => tr.t('monitoring.window.topicLink'), 'window-topic'));
  return nodes;
}

/** One capture (MR6, or an item of MR4 or MR5): text and metrics only while its state is available. */
function captureNodes(k, data, nav, {detail = true} = {}) {
  const kind = M.capture, body = data?.body;
  const nodes = [k.text('h4', tr => tr.t('monitoring.capture.title', {id: monitoringDisplayAt(kind, data, ['native_id']).text(tr)}), {'data-capture-title': ''})];
  if (detail && UUID.test(data?.observation_id)) nodes.push(nav.link(k, `/monitoring/observations/${data.observation_id}`, tr => tr.t('monitoring.capture.detailLink'), 'capture'));
  if (typeof data?.source_reference === 'string') {
    nodes.push(k.text('a', tr => tr.t('monitoring.capture.sourceLink'), {href: data.source_reference, rel: 'noreferrer', target: '_blank', 'data-monitoring-link': 'source'}));
  }
  nodes.push(k.value('p', kind.fields.state, data?.state, {'data-capture-state': ''}));
  if (body !== null && body !== undefined) {
    nodes.push(k.text('strong', tr => tr.t('monitoring.capture.text')), k.shown('p', monitoringDisplayAt(kind.fields.body, body, ['text']), {'data-capture-text': ''}),
      k.text('strong', tr => tr.t('monitoring.capture.metrics')), ...Object.keys(METRIC_MEANING).map(name =>
        k.row(name, monitoringDisplayAt(kind.fields.body, body, ['metrics', name]))));
  }
  nodes.push(...k.fields(kind, data, 'captured_at', 'published_at', 'metric_measured_at', 'imported_at', 'retain_until'),
    k.row('missing_fields', monitoringDisplayAt(kind, data, ['missing_fields']), tr => tr.t('monitoring.capture.missingFields')),
    ...k.fields(kind, data, 'capture_id', 'policy_context_id'),
    k.details('acquisition', tr => tr.t('monitoring.capture.acquisition'), ...k.all(kind.fields.acquisition, data?.acquisition),
      ...Object.values(METRIC_MEANING).map(meaning => k.note(meaning, 'metric'))));
  const node = k.make('article', {'data-capture-id': code(data?.observation_id) ?? ''});
  node.append(...nodes);
  return node;
}

function pager(k, name, cursor, next, turn) {
  const nodes = [];
  if (cursor !== '') nodes.push(k.button(tr => tr.t('monitoring.page.first'), `first-${name}`, () => turn(''), {'data-key': `first-${name}`}));
  if (typeof next === 'string') nodes.push(k.button(tr => tr.t('monitoring.page.next'), `next-${name}`, () => turn(next), {'data-key': `next-${name}`}));
  return nodes;
}

/** One MR5 window with one page of its captures. */
function windowNodes(k, data, nav, {cursor, turn}) {
  const kind = M.window, id = code(data?.window_id);
  return [k.text('h3', tr => tr.t('monitoring.window.title'), {'data-monitoring-title': 'window'}), ...windowSummary(k, kind, data, nav),
    ...(id ? [nav.link(k, `/monitoring/windows/${id}`, tr => tr.t('monitoring.window.promoteLink'), 'promote')] : []),
    ...k.fields(kind, data, 'collected_by', 'imported_at', 'support_permitted'),
    k.section('current_permissions', LABEL.current_permissions, ...k.all(kind.fields.current_permissions, data?.current_permissions)),
    k.section('window-settings', LABEL.configuration, ...k.all(kind.fields.configuration, data?.configuration)),
    k.section('coverage', LABEL.coverage, ...k.all(kind.fields.coverage, data?.coverage, ['baseline'])),
    k.section('acquisition', LABEL.acquisition, ...k.all(kind.fields.acquisition, data?.acquisition)),
    k.section('members', tr => tr.t('monitoring.window.members'), ...k.fields(kind, data, 'member_count'),
      ...(items(data?.members).length ? data.members.map(member => captureNodes(k, member, nav)) : [k.note(tr => tr.t('monitoring.window.noMembers'), 'no-members')]),
      ...pager(k, 'members', cursor, data?.next_cursor, turn))];
}

const limitationNodes = (k, codes, kind, empty) => {
  if (!Array.isArray(codes)) return [k.value('p', kind, codes)];
  if (!codes.length) return [k.note(empty, 'no-limitation')];
  const list = k.make('ul', {'data-monitoring-limitations': ''});
  list.append(...codes.map(item => k.value('li', kind.item, item)));
  return [list];
};

/** The ten statement items (AC10): the text of each code and its data; a count shows with the bound of the item. */
function statementNodes(k, kind, statement) {
  return STATEMENT_ITEMS.map(name => {
    const item = kind.fields[name], value = plain(statement) ? statement[name] : undefined;
    const node = k.make('div', {'data-statement-item': name});
    node.append(k.shown('p', monitoringDisplayAt(item, value, ['code']), {'data-statement-code': ''}));
    if (!plain(value?.data)) return node;
    if (name === 'limits') return node;
    const bound = value.code === 'counts_lower_bound' ? 'lower_bound' : 'exact';
    for (const key of Object.keys(value.data).filter(key => Object.hasOwn(item.fields.data.fields, key))) {
      const leaf = item.fields.data.fields[key];
      node.append(k.row(key, name === 'evidence' ? countDisplay(leaf, value.data[key], key === 'baseline_posts' ? 'exact' : bound) : monitoringDisplay(leaf, value.data[key])));
    }
    return node;
  });
}

/** The window sections of one MR8 assessment of a window pair: each window with its summary, or the note of no baseline. */
function pairWindows(k, kind, data, nav) {
  return Object.entries({baseline: tr => tr.t('monitoring.volume.baselineWindow'), detection: tr => tr.t('monitoring.volume.detectionWindow')}).map(([name, title]) => {
    const window = data.windows?.[name];
    return plain(window) ? k.section(`window-${name}`, title, k.text('h4', tr => tr.t('monitoring.window.title')),
      ...windowSummary(k, kind.fields.windows.fields[name], window, nav), selectWindow(k, window, nav, `${name}-window`))
      : k.section(`window-${name}`, title, k.note(tr => tr.t('monitoring.volume.baselineMissing'), 'baseline-missing'));
  });
}

/** The observation IDs of one engagement sample, each a link to its capture view. */
function supportNodes(k, kind, ids, nav) {
  if (!Array.isArray(ids)) return [k.row('support_ids', monitoringDisplay(kind, ids))];
  const list = k.make('ul', {'data-monitoring-support': ''});
  for (const id of ids) {
    const entry = k.make('li');
    entry.append(UUID.test(id) ? nav.link(k, `/monitoring/observations/${id}`, () => id, 'support-capture') : k.value('span', kind.item, id));
    list.append(entry);
  }
  return [k.text('strong', LABEL.support_ids), list];
}

/** One sample of an engagement comparison: value, sample, missing, out of band, median age and the supporting captures. */
function sampleNodes(k, kind, sample, nav) {
  if (!plain(sample) || sample.state !== undefined) return [k.value('p', kind, sample)];
  return [...k.fields(kind, sample, 'value', 'sample', 'missing', 'out_of_band', 'median_age_seconds'), ...supportNodes(k, kind.fields.support_ids, sample.support_ids, nav)];
}

/** One MR8 engagement assessment (S23 AC11): the outcome, both samples with their label, the limitations, the result statement, the
 * method and both windows. A null comparison shows the withheld text; there is no investigation link (M2 has no engagement method). */
function engagementNodes(k, data, nav) {
  const kind = M.engagement, compared = kind.fields.comparison, comparison = data.comparison;
  const nodes = [k.text('h3', ASSESSMENT_TITLE.engagement, {'data-monitoring-title': 'assessment'}),
    nav.link(k, METHODS.engagement, tr => tr.t('monitoring.assessment.back'), 'history'), k.link('/inbox', tr => tr.t('monitoring.assessment.inbox'), 'inbox'),
    k.note(ASSESSMENT_NOTE.engagement, 'method'), ...k.fields(kind, data, 'outcome', 'current_support')];
  if (comparison === null || comparison === undefined) nodes.push(k.note(tr => tr.t('monitoring.engagement.withheld'), 'no-claim'));
  else if (!plain(comparison) || comparison.state !== undefined) nodes.push(k.value('p', compared, comparison, {'data-monitoring-value': 'comparison'}));
  else {
    nodes.push(k.section('comparison', tr => tr.t('monitoring.engagement.comparison'),
      k.row('label', monitoringDisplayAt(compared, comparison, ['label']), tr => tr.t('monitoring.engagement.label')),
      ...(comparison.label === 'young_age' ? [k.note(tr => tr.t('monitoring.engagement.youngAgeNote'), 'young-age')] : []),
      ...k.fields(compared, comparison, 'age_basis', 'statistic', 'metric', 'unit', 'increase', 'ratio'),
      k.section('sample-baseline', tr => tr.t('monitoring.engagement.baselineSample'), ...sampleNodes(k, compared.fields.baseline, comparison.baseline, nav)),
      k.section('sample-detection', tr => tr.t('monitoring.engagement.detectionSample'), ...sampleNodes(k, compared.fields.detection, comparison.detection, nav))));
  }
  nodes.push(k.section('limitations', tr => tr.t('monitoring.assessment.limitations'), ...limitationNodes(k, data.limitations, kind.fields.limitations, NO_LIMITATION.engagement)),
    k.section('statement', tr => tr.t('monitoring.assessment.statement'), ...statementNodes(k, kind.fields.result_statement, data.result_statement)),
    k.section('method', tr => tr.t('monitoring.assessment.method'), ...k.all(kind.fields.method_document, data.method_document)),
    ...k.fields(kind, data, 'recorded_by', 'actor_kind', 'recorded_at', 'assessment_id'));
  nodes.push(...(UUID.test(data.alert_id) ? k.fields(kind, data, 'alert_id', 'notification_id') : [k.note(tr => tr.t('monitoring.alert.none'), 'no-alert')]));
  return [...nodes, ...pairWindows(k, kind, data, nav)];
}

const LANGUAGE_NOTE = tr => tr.t('monitoring.shift.languageNote');
const ATTITUDES = Object.freeze(['negative', 'positive', 'neutral', 'ambiguous', 'unresolved']);
/** The texts of the two coded windows of a semantic shift assessment. */
const SIDE_TEXT = Object.freeze({
  baseline: {share: tr => tr.t('monitoring.shift.baselineShare'), resolved: tr => tr.t('monitoring.shift.baselineResolved'), sample: tr => tr.t('monitoring.shift.baselineSample')},
  detection: {share: tr => tr.t('monitoring.shift.detectionShare'), resolved: tr => tr.t('monitoring.shift.detectionResolved'),
    sample: tr => tr.t('monitoring.shift.detectionSample')},
});
/** The unreadable value of the adapter (`{state: 'unreadable', code}`); a record with its own field `state` is not one. */
const unreadable = value => plain(value) && value.state === 'unreadable' && typeof value.code === 'string' && Object.keys(value).length === 2;

/** The four fields of a semantic shift definition, each with its fixed label (S24 AC13); a null definition shows the none text. */
function shiftDefinition(k, kind, definition) {
  const group = k.make('div', {'data-monitoring-group': 'definition'});
  group.append(k.text('strong', LABEL.definition), ...(plain(definition) && !unreadable(definition)
    ? Object.keys(kind.fields).map(name => k.row(name, monitoringDisplayAt(kind, definition, [name]), SHIFT_DEFINITION_TEXT[name])) : [k.value('p', kind, definition)]));
  return group;
}

/** The language mix of one coded window: each count carries the language note (S24 AC13, E117). */
function languageNodes(k, kind, languages) {
  if (!plain(languages) || unreadable(languages)) return [k.value('p', kind, languages)];
  const group = k.make('div', {'data-monitoring-group': 'languages'});
  group.append(k.text('strong', tr => tr.t('monitoring.shift.languageMix')), ...Object.keys(kind.fields).map(name => {
    const node = k.make('div', {'data-shift-language': name});
    node.append(k.row(name, monitoringDisplayAt(kind, languages, [name]), MONITORING_MAPS.postLanguage[name]), k.note(LANGUAGE_NOTE, 'language'));
    return node;
  }));
  return [group];
}

/** The coding of one window: each count of the summary, the share and the language mix. */
function codingNodes(k, kind, coding) {
  if (!plain(coding) || unreadable(coding)) return [k.value('p', kind, coding)];
  return [...ATTITUDES.map(name => k.row(name, monitoringDisplayAt(kind, coding, [name]), MONITORING_MAPS.attitudeCode[name])),
    ...k.fields(kind, coding, 'resolved', 'coded', 'negative_share'), ...languageNodes(k, kind.fields.languages, coding.languages)];
}

/** One judgment: its window, code and language with the language note, then its span and governed excerpt, or the no-quote note. */
function shiftJudgment(k, kind, judgment, nav) {
  const node = k.make('article', {'data-judgment': code(judgment?.observation_id) ?? ''}), at = name => monitoringDisplayAt(kind, judgment, [name]);
  if (!plain(judgment) || unreadable(judgment)) {
    node.append(k.value('p', kind, judgment));
    return node;
  }
  node.append(k.row('window', at('window'), tr => tr.t('monitoring.shift.judgmentWindow')), k.row('code', at('code'), tr => tr.t('monitoring.shift.code')),
    k.row('language', at('language')), k.note(LANGUAGE_NOTE, 'language'));
  if (judgment.excerpt === null) node.append(k.note(tr => tr.t('monitoring.shift.noSpan'), 'no-span'));
  else {
    node.append(k.shown('p', at('excerpt'), {'data-judgment-excerpt': ''}),
      k.text('p', tr => tr.t('monitoring.shift.span', {start: at('start').text(tr), end: at('end').text(tr)}), {'data-judgment-span': ''}));
  }
  if (UUID.test(judgment.observation_id)) node.append(nav.link(k, `/monitoring/observations/${judgment.observation_id}`,
    tr => tr.t('monitoring.shift.sourceCapture', {id: at('native_id').text(tr)}), 'judgment-capture'));
  return node;
}

/** The two coded shares with their denominators, the change and the direction; a withheld comparison shows only its state and the note. */
function shiftComparison(k, kind, data) {
  const compared = kind.fields.comparison, comparison = data.comparison, coding = data.coding, sides = kind.fields.coding.fields;
  if (!plain(comparison) || unreadable(comparison)) return [k.value('p', compared, comparison, {'data-monitoring-value': 'comparison'})];
  const nodes = [k.field('state', compared, comparison)];
  if (comparison.state === 'withheld') nodes.push(k.note(tr => tr.t('monitoring.shift.withheld'), 'no-claim'));
  for (const side of ['baseline', 'detection']) {
    if (!plain(coding?.[side]) || unreadable(coding[side])) continue;
    nodes.push(k.row(`${side}_share`, monitoringDisplayAt(sides[side], coding[side], ['negative_share']), SIDE_TEXT[side].share),
      k.row(`${side}_resolved`, monitoringDisplayAt(sides[side], coding[side], ['resolved']), SIDE_TEXT[side].resolved));
  }
  if (comparison.state === 'assessed') nodes.push(...k.fields(compared, comparison, 'change_points', 'direction'));
  return [k.section('comparison', tr => tr.t('monitoring.shift.comparison'), ...nodes)];
}

/** The model input of each window role: one list of capture links each. */
function shiftInputs(k, kind, ids, nav) {
  if (!plain(ids) || unreadable(ids)) return [k.value('p', kind, ids)];
  return Object.keys(kind.fields).map(role => {
    const group = k.make('div', {'data-monitoring-group': `inputs-${role}`});
    group.append(k.text('strong', MONITORING_MAPS.windowRole[role]), ...inputList(k, ids[role], nav));
    return group;
  });
}

/** One MR8 semantic shift assessment (S24 AC13) in the order of the contract: the provisional note, the outcome, the comparison, both
 * samples, the missing baseline text, the validation checks, the judgments, both windows, the limitations, the method, the usage with
 * the cost link and the result statement. A withheld comparison shows the withheld note and no code. */
function shiftNodes(k, data, nav) {
  const kind = M.semantic_shift, coding = data.coding, validation = data.validation, checks = kind.fields.validation;
  const nodes = [k.text('h3', ASSESSMENT_TITLE.semantic_shift, {'data-monitoring-title': 'assessment'}),
    nav.link(k, METHODS.semantic_shift, tr => tr.t('monitoring.assessment.back'), 'history'), k.link('/inbox', tr => tr.t('monitoring.assessment.inbox'), 'inbox'),
    k.note(tr => tr.t('monitoring.shift.provisionalNote'), 'provisional'), k.note(ASSESSMENT_NOTE.semantic_shift, 'method'),
    ...k.fields(kind, data, 'status', 'outcome', 'current_support', 'usable', 'reason'), ...shiftComparison(k, kind, data)];
  for (const side of ['baseline', 'detection']) {
    if (plain(coding?.[side])) nodes.push(k.section(`sample-${side}`, SIDE_TEXT[side].sample, ...codingNodes(k, kind.fields.coding.fields[side], coding[side])));
  }
  if (!plain(coding) || unreadable(coding)) nodes.push(k.value('p', kind.fields.coding, coding, {'data-monitoring-value': 'coding'}));
  if (plain(data.comparison) && data.comparison.baseline_window_id === null) nodes.push(k.note(tr => tr.t('monitoring.shift.snapshotNote'), 'snapshot'));
  nodes.push(k.section('validation', tr => tr.t('monitoring.shift.validation'), k.note(tr => tr.t('monitoring.shift.validationNote'), 'validation'),
    ...(plain(validation?.checks) && !unreadable(validation.checks) ? Object.keys(checks.fields.checks.fields).map(name => {
      const node = k.make('div', {'data-shift-check': name});
      node.append(k.row(name, monitoringDisplayAt(checks.fields.checks, validation.checks, [name]), MONITORING_MAPS.validationCheck[name]));
      return node;
    }) : [k.value('p', checks, validation)]), k.field('version', checks, validation)));
  const judgments = data.judgments, item = kind.fields.judgments.item;
  nodes.push(k.section('judgments', tr => tr.t('monitoring.shift.judgments'),
    ...(Array.isArray(judgments) ? judgments.map(judgment => shiftJudgment(k, item, judgment, nav)) : [k.value('p', kind.fields.judgments, judgments)]),
    ...(data.judgments_truncated === true && Array.isArray(judgments) ? [k.note(tr => tr.t('monitoring.shift.judgmentsTruncated', {shown: judgments.length,
      total: monitoringDisplay(kind.fields.judgment_count, data.judgment_count).text(tr)}), 'truncated')] : [])));
  nodes.push(...pairWindows(k, kind, data, nav),
    k.section('limitations', tr => tr.t('monitoring.assessment.limitations'), ...limitationNodes(k, data.limitations, kind.fields.limitations, NO_LIMITATION.semantic_shift)));
  const document = data.method_document, method = kind.fields.method_document;
  nodes.push(k.section('method', tr => tr.t('monitoring.assessment.method'), ...k.all(method, document, ['definition']),
    ...(plain(document) && !unreadable(document) ? [shiftDefinition(k, method.fields.definition, document.definition)] : [])),
  k.section('model', tr => tr.t('monitoring.shift.model'), ...k.all(kind.fields.configuration, data.configuration),
    k.row('generated_by', monitoringDisplayAt(kind.fields.generated_by, data.generated_by, ['actor_id'])),
    k.row('actor_kind', monitoringDisplayAt(kind.fields.generated_by, data.generated_by, ['kind']))),
  k.section('inputs', tr => tr.t('monitoring.shift.inputs'), ...shiftInputs(k, kind.fields.input_observation_ids, data.input_observation_ids, nav),
    ...k.fields(kind, data, 'input_digest', 'support_purged', 'finished_at')),
  k.section('usage', tr => tr.t('monitoring.shift.usage'), ...k.all(kind.fields.usage, data.usage),
    ...(UUID.test(data.operation_id) ? [k.link(`/costs/${data.operation_id}`, tr => tr.t('monitoring.shift.costLink'), 'cost')] : [])),
  k.section('statement', tr => tr.t('monitoring.assessment.statement'), ...statementNodes(k, kind.fields.result_statement, data.result_statement)),
  ...k.fields(kind, data, 'recorded_by', 'actor_kind', 'recorded_at', 'assessment_id'));
  if (UUID.test(data.alert_id)) {
    nodes.push(...k.fields(kind, data, 'alert_id', 'notification_id'),
      nav.link(k, `/monitoring/semantic-shift-alerts/${data.alert_id}`, tr => tr.t('monitoring.alert.investigateLink'), 'investigate'));
  } else nodes.push(k.note(tr => tr.t('monitoring.alert.none'), 'no-alert'));
  return nodes;
}

/** One MR8 assessment with its windows and its result statement. */
function assessmentNodes(k, data, nav) {
  if (data?.method === 'engagement') return engagementNodes(k, data, nav);
  if (data?.method === 'semantic_shift') return shiftNodes(k, data, nav);
  const method = data?.method === 'controversy' ? 'controversy' : 'volume', kind = M[method], volume = method === 'volume';
  const nodes = [k.text('h3', ASSESSMENT_TITLE[method], {'data-monitoring-title': 'assessment'}),
    nav.link(k, METHODS[method], tr => tr.t('monitoring.assessment.back'), 'history'), k.link('/inbox', tr => tr.t('monitoring.assessment.inbox'), 'inbox')];
  if (!volume) nodes.push(k.note(tr => tr.t('monitoring.controversy.provisionalNote'), 'provisional'), k.fields(kind, data, 'status')[0]);
  nodes.push(...k.fields(kind, data, 'outcome', 'current_support'));
  if (!volume) nodes.push(...k.fields(kind, data, 'usable', 'reason'), k.note(tr => tr.t('monitoring.controversy.noBaseline'), 'no-baseline'),
    ...k.all(kind.fields.comparison, data.comparison, ['baseline_window_id']));
  if (volume) {
    const compared = kind.fields.comparison, comparison = data.comparison;
    nodes.push(...(plain(comparison) && comparison.state === undefined
      ? [k.section('comparison', tr => tr.t('monitoring.volume.comparison'), ...['baseline_posts', 'detection_posts', 'increase_posts', 'ratio'].map(name =>
        k.row(name, countDisplay(compared.fields[name], comparison[name], name === 'baseline_posts' ? 'exact' : comparison.count_bound))))]
      : [k.note(tr => tr.t('monitoring.volume.noClaim'), 'no-claim')]));
  } else {
    const counts = data.position_counts, judgments = data.judgments;
    if (plain(counts)) nodes.push(k.section('position_counts', tr => tr.t('monitoring.controversy.positions'),
      ...['quality_concern', 'quality_counterposition', 'unresolved'].map(name => k.row(name, countDisplay(kind.fields.position_counts.fields[name], counts[name], counts.count_bound)))));
    if (data.usable !== true) nodes.push(k.note(tr => tr.t('monitoring.controversy.findingUnavailable'), 'finding-unavailable'));
    if (!Array.isArray(judgments)) nodes.push(k.value('p', kind.fields.judgments, judgments));
    else nodes.push(...judgments.map(judgment => judgmentNode(k, kind.fields.judgments.item, judgment, nav)));
  }
  nodes.push(k.section('limitations', tr => tr.t('monitoring.assessment.limitations'), ...limitationNodes(k, data.limitations, kind.fields.limitations,
    volume ? tr => tr.t('monitoring.volume.noLimitation') : tr => tr.t('monitoring.value.none'))),
  k.section('statement', tr => tr.t('monitoring.assessment.statement'), ...statementNodes(k, kind.fields.result_statement, data.result_statement)),
  k.section('method', tr => tr.t('monitoring.assessment.method'), ...k.all(kind.fields.method_document, data.method_document)));
  if (!volume) {
    nodes.push(k.section('model', tr => tr.t('monitoring.controversy.method'), ...k.all(kind.fields.configuration, data.configuration)),
      k.row('generated_by', monitoringDisplayAt(kind.fields.generated_by, data.generated_by, ['actor_id'])),
      k.row('actor_kind', monitoringDisplayAt(kind.fields.generated_by, data.generated_by, ['kind'])),
      k.section('inputs', tr => tr.t('monitoring.controversy.inputs'), ...inputList(k, data.input_observation_ids, nav), ...k.fields(kind, data, 'input_digest', 'support_purged', 'finished_at')),
      k.section('usage', tr => tr.t('monitoring.controversy.usage'), ...k.all(kind.fields.usage, data.usage),
        ...(UUID.test(data.operation_id) ? [k.link(`/costs/${data.operation_id}`, tr => tr.t('monitoring.controversy.costLink'), 'cost')] : [])));
  }
  nodes.push(...k.fields(kind, data, 'recorded_by', 'actor_kind', 'recorded_at', 'assessment_id'));
  if (UUID.test(data.alert_id)) {
    nodes.push(...k.fields(kind, data, 'alert_id', 'notification_id'),
      nav.link(k, `/monitoring/${volume ? 'alerts' : 'semantic-alerts'}/${data.alert_id}`, tr => tr.t('monitoring.alert.investigateLink'), 'investigate'));
  } else nodes.push(k.note(tr => tr.t('monitoring.alert.none'), 'no-alert'));
  if (volume) return [...nodes, ...pairWindows(k, kind, data, nav)];
  const window = data.windows?.window, title = tr => tr.t('monitoring.assessment.window');
  nodes.push(plain(window) ? k.section('window-window', title, k.text('h4', tr => tr.t('monitoring.window.title')),
    ...windowSummary(k, kind.fields.windows.fields.window, window, nav), selectWindow(k, window, nav, 'window-window'))
    : k.section('window-window', title, k.note(tr => tr.t('monitoring.volume.baselineMissing'), 'baseline-missing')));
  return nodes;
}

function judgmentNode(k, kind, judgment, nav) {
  const node = k.make('article', {'data-judgment': code(judgment?.observation_id) ?? ''}), at = name => monitoringDisplayAt(kind, judgment, [name]);
  node.append(k.row('position', at('position')));
  if (!plain(judgment) || judgment.state !== undefined) return node;
  node.append(k.shown('p', at('excerpt'), {'data-judgment-excerpt': ''}),
    k.text('p', tr => tr.t('monitoring.controversy.span', {start: at('start').text(tr), end: at('end').text(tr)}), {'data-judgment-span': ''}));
  if (UUID.test(judgment.observation_id)) node.append(nav.link(k, `/monitoring/observations/${judgment.observation_id}`,
    tr => tr.t('monitoring.controversy.sourceCapture', {id: at('native_id').text(tr)}), 'judgment-capture'));
  return node;
}

function inputList(k, ids, nav) {
  if (!Array.isArray(ids)) return [k.value('p', M.controversy.fields.input_observation_ids, ids)];
  const list = k.make('ul', {'data-monitoring-inputs': ''});
  for (const id of ids) {
    const entry = k.make('li');
    entry.append(UUID.test(id) ? nav.link(k, `/monitoring/observations/${id}`, () => id, 'input-capture') : k.value('span', M.capture.fields.observation_id, id));
    list.append(entry);
  }
  return [list];
}

const selectWindow = (k, window, nav, name) => k.button(tr => tr.t('monitoring.window.select', {
  time: monitoringDisplay(M.window.fields.window_end, window.window_end).text(tr)}), 'select-window', () => nav.select('window', window.window_id),
  {'data-window-id': code(window.window_id) ?? '', 'data-key': `window-${name}-${code(window.window_id) ?? ''}`});

const stateNodes = (k, state, retry) => [k.text('p', VIEW_TEXT[state], {'data-monitoring-state': state}),
  ...(state === 'loading' || state === 'missing' ? [] : [k.button(tr => tr.t('monitoring.view.retry'), 'retry', retry, {'data-key': 'retry'})])];

function inspectWindow({state, data, retry, nav, page}, part) {
  const k = kit(part);
  part.add(...(state === 'shown' ? windowNodes(k, data, nav, page) : stateNodes(k, state, retry)));
}
function inspectAlert({state, data, retry, nav}, part) {
  const k = kit(part);
  part.add(...(state === 'shown' ? assessmentNodes(k, data, nav) : stateNodes(k, state, retry)));
}

// The screen ---------------------------------------------------------------------------------------------------------------

export function mountMonitoring({document, api, translator, freshness, inspector = null, location = globalThis.location, history = globalThis.history,
  events = globalThis.window, clock = {wall: () => Date.now()}, newId = () => globalThis.crypto.randomUUID()}) {
  const mount = document.querySelector('[data-monitoring]');
  if (!mount) return Object.freeze({route() {}, close() {}});
  registerInspectorKind('monitoring_window', inspectWindow);
  registerInspectorKind('monitoring_alert', inspectAlert);
  const bound = staleBoundMs(positive(mount.getAttribute('data-runtime-interval-seconds'), 60),
    positive(mount.getAttribute('data-revalidation-interval-seconds'), 15));
  let form = initialMonitoring(), address = {view: null}, selection = null, filter = null, closed = false, depth = 0, lastReceipt = null, focusNext = null;
  // `receiptRead` is a receipt read that an opening view can take; `openedSeq` is the last one that a view took.
  let receiptRead = null, openedSeq = null;
  const resources = new Map(), cursors = new Map(), topicData = new Map(), results = new Map(), handles = new Map(), acted = new Map();
  let health = {data: null, okAt: null, failed: false};

  // Elements ---------------------------------------------------------------------------------------------------------------
  function createPart() {
    let labels = [];
    const make = (tag, attributes = {}) => {
      const node = document.createElement(tag);
      for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
      return node;
    };
    return {make,
      text(tag, fn, attributes) { const node = make(tag, attributes); node.textContent = fn(translator); labels.push([node, fn]); return node; },
      clear() { labels = []; }, relabel() { for (const [node, fn] of labels) node.textContent = fn(translator); }};
  }
  const parts = new Set();
  const inside = (node, root) => { for (let at = node; at; at = at.parentNode) if (at === root) return true; return false; };
  const hide = (node, hidden) => { if (hidden) node.setAttribute('hidden', ''); else node.removeAttribute('hidden'); };
  /** Run `build` and put the focus back on the element with the same `data-key`, when the focus was inside `root`. */
  function keepingFocus(root, build) {
    const active = document.activeElement, key = active && root && inside(active, root) ? active.getAttribute('data-key') : null;
    build();
    if (key !== null) root.querySelector(`[data-key="${key}"]`)?.focus();
  }
  /** A panel that is built again when an item of `deps` changed. */
  function dynamic(name, tag = 'section', attributes = {}) {
    const part = createPart(), node = part.make(tag, {'data-monitoring-panel': name, ...attributes}), k = kit(part);
    let last = null;
    parts.add(part);
    return {node, update(deps, build) {
      if (last !== null && last.length === deps.length && deps.every((item, index) => Object.is(item, last[index]))) return;
      last = deps;
      keepingFocus(node, () => { part.clear(); node.replaceChildren(...build(k)); });
    }};
  }
  const fixed = createPart(), K = kit(fixed);
  parts.add(fixed);
  /** Enable or disable a control. A button that has the focus keeps it: it gets only `aria-disabled`, and the reducer ignores its event. */
  function enable(control, on) {
    control.disabled = !on && document.activeElement !== control;
    if (on) control.removeAttribute('aria-disabled'); else control.setAttribute('aria-disabled', 'true');
  }
  const setValue = (control, value) => { if (control.value !== value) control.value = value; };

  // Navigation -------------------------------------------------------------------------------------------------------------
  function go(href, {focus = false} = {}) {
    if (focus) focusNext = () => heading.node.querySelector('[data-view-heading]')?.focus();
    history.pushState(null, '', href);
    route();
  }
  const nav = {
    /** A link inside M1: a plain click pushes one history entry and loads no page. */
    link(k, href, fn, name) {
      const node = k.link(href, fn, name);
      node.addEventListener('click', event => {
        if (event.defaultPrevented || event.button > 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        event.preventDefault?.();
        go(href, {focus: true});
      });
      return node;
    },
    select(name, value) {
      const url = new URL(location.href);
      for (const key of [...WORKSPACE_KEYS, 'synthetic', 'window', 'assessment']) url.searchParams.delete(key);
      url.searchParams.set(name, value);
      if (url.href !== location.href) go(url.pathname + url.search);
    },
  };
  const cursorOf = slot => cursors.get(slot) ?? '';
  const turnPage = slot => cursor => { cursors.set(slot, cursor); sync(); render(); };

  // Reads ------------------------------------------------------------------------------------------------------------------
  const paged = (path, cursor) => (cursor === '' ? path : `${path}${path.includes('?') ? '&' : '?'}cursor=${encodeURIComponent(cursor)}`);
  const historySlot = (method, topic) => `assessments:${method}:${topic ?? ''}`;
  function historyRead(method, topic) {
    const cursor = cursorOf(historySlot(method, topic));
    return [`monitoring-assessments:${method}:${topic ?? ''}:${cursor}`,
      paged(`/monitoring/assessments?method=${method}${topic === null ? '' : `&topic=${topic}`}`, cursor)];
  }
  const windowKey = id => `monitoring-window:${id}:${cursorOf(`window:${id}`)}`;
  const windowRead = id => [windowKey(id), paged(`/monitoring/windows/${id}`, cursorOf(`window:${id}`))];
  /** The freshness key and the path of each read that the shown view needs. A malformed key or ID needs none (AC11). */
  function wanted() {
    const reads = new Map(), {view, topic, method, id} = address;
    if (view === 'topics') reads.set('monitoring-topics', '/monitoring/topics').set('monitoring-snapshots', '/monitoring/snapshots');
    if (view === 'topic' && topic !== null) {
      const windows = cursorOf(`windows:${topic}`), captures = cursorOf(`captures:${topic}`);
      reads.set('monitoring-topics', '/monitoring/topics').set(`monitoring-topic:${topic}`, `/monitoring/topics/${topic}`)
        .set(`monitoring-windows:${topic}:${windows}`, paged(`/monitoring/topics/${topic}/windows`, windows))
        .set(`monitoring-captures:${topic}:${captures}`, paged(`/monitoring/topics/${topic}/captures`, captures))
        .set(...historyRead('volume', topic)).set(...historyRead('controversy', topic))
        .set('runtime-health', '/runtime/health').set('source-capability:x-recent-search', '/source-capabilities/x-recent-search');
    }
    if (view === 'assessments') {
      reads.set('monitoring-topics', '/monitoring/topics');
      if (filter !== undefined) reads.set(...historyRead(method, filter));
    }
    if (view === 'capture' && id !== null) reads.set(`monitoring-capture:${id}`, `/monitoring/captures/${id}`);
    if (view === 'assessment' && id !== null) reads.set(`monitoring-assessment:${method}:${id}`, `/monitoring/assessments/${method}/${id}`);
    // S23 AC12: the engagement detail also shows the source-free method configuration of MR1.
    if (view === 'assessment' && id !== null && CONFIGURED_METHODS.includes(method)) reads.set('monitoring-topics', '/monitoring/topics');
    if (selection?.kind === 'window') reads.set(windowKey(selection.id), paged(`/monitoring/windows/${selection.id}`, cursorOf(`window:${selection.id}`)));
    if (selection?.kind === 'assessment') reads.set(`monitoring-assessment:${selection.method}:${selection.id}`, `/monitoring/assessments/${selection.method}/${selection.id}`);
    for (const [key, path] of investigation.sharedReads()) reads.set(key, path);  // S22: the MR5 and MR8 keys of the M2 views
    return reads;
  }
  /** Close each key that the view no longer needs and open each missing one. */
  function sync() {
    const reads = wanted();
    for (const [key, entry] of [...resources]) if (!reads.has(key)) { resources.delete(key); entry.view.close(); }
    for (const [key, path] of reads) if (!resources.has(key)) openRead(key, path);
  }
  const topicOf = key => (key === 'monitoring-topics' ? NEW_TOPIC : key.startsWith('monitoring-topic:') ? key.slice('monitoring-topic:'.length) : null);

  /** Give one MR1 or MR2 answer to the reducer as the read `seq`; the newest applied MR2 body is the one that the topic view shows. */
  function answerRead(topic, seq, response) {
    if (response.kind === 'read') {
      const read = topic === NEW_TOPIC ? newTopicRead : topicRead;
      dispatch({type: 'loaded', topic, seq, read: read(response.data, response.allowed_actions)});
      if (topic !== NEW_TOPIC && form.topics[topic]?.last_read === seq) topicData.set(topic, same(topicData.get(topic), response.data));
    } else if (response.error?.code === ERROR.NOT_FOUND) dispatch({type: 'loaded', topic, seq, read: null});
    else dispatch({type: 'readFailed', topic, seq});
    render();
  }
  const same = (before, after) => (before !== undefined && JSON.stringify(before) === JSON.stringify(after) ? before : after);

  function openRead(key, path) {
    const entry = {view: null, state: 'loading', data: undefined}, topic = topicOf(key);
    resources.set(key, entry);
    let receipt = null;
    if (topic !== null && receiptRead?.topic === topic) { receipt = receiptRead.seq; receiptRead = null; }
    const current = () => !closed && resources.get(key) === entry;
    entry.view = freshness.open({key,
      async read({signal}) {
        let seq = receipt;
        receipt = null;
        if (topic !== null && seq === null) { dispatch({type: 'readStarted', topic}); seq = form.next_seq; }
        const ticket = investigation.started(key);  // S22 R1: the read number of the MR5 read of the open window view
        const response = await api.read(path, {signal});
        if (closed) return response;
        if (seq !== null) answerRead(topic, seq, response);
        if (current()) investigation.answered(key, ticket, response);
        if (key === 'runtime-health' && response.kind !== 'read' && current()) { health = {...health, failed: true}; render(); }
        return response;
      },
      show(data) {
        if (!current()) return;
        Object.assign(entry, {state: 'shown', data: same(entry.data, data)});
        if (key === 'runtime-health') health = {data: entry.data, okAt: clock.wall(), failed: false};
        render();
      },
      withhold({reason, error}) {
        if (!current()) return;
        const state = reason !== UNAVAILABLE ? (Object.hasOwn(VIEW_TEXT, reason) ? reason : 'loading') : error === undefined ? 'loading'
          : error === ERROR.NOT_FOUND ? 'missing' : error === ERROR.CONFIGURATION_REQUIRED ? 'configuration' : UNAVAILABLE;
        // A failed read after the lease ended keeps the more exact state of the end.
        const ended = ['expired', 'withheld', 'invalid_metadata'].includes(entry.state) && (state === UNAVAILABLE || state === 'loading');
        Object.assign(entry, {state: ended ? entry.state : state, data: undefined});
        investigation.ended(key, reason);
        render();
      }});
    entry.view.refresh('explicit');
  }
  const LOADING = Object.freeze({state: 'loading', data: undefined, view: null});
  const resource = key => resources.get(key) ?? LOADING;
  const retry = key => () => resources.get(key)?.view.refresh('explicit');

  // The reducer and its effects --------------------------------------------------------------------------------------------
  function dispatch(event) {
    const step = reduceMonitoring(form, event);
    if (step.state === form && !step.effects.length) return;
    form = step.state;
    depth += 1;
    for (const effect of step.effects) EFFECTS[effect.kind](effect, step.effects);
    depth -= 1;
    if (depth === 0) render();
  }
  async function readTopic(topic, seq) {
    const response = await api.read(`/monitoring/topics/${topic}`);
    if (!closed) answerRead(topic, seq, response);
  }
  const EFFECTS = {
    command({topic, command: kind, requestId, key, body}) {
      if (!handles.has(requestId)) handles.set(requestId, api.command(PATHS[kind](key), {requestId, payload: body.payload,
        ...(Object.hasOwn(body, 'expected_head') ? {expectedHead: body.expected_head} : {})}));
      results.delete(`${topic}|${kind}`);
      api.request(handles.get(requestId)).then(response => {
        if (closed) return;
        const event = monitoringEvent(response);
        if (event.type !== 'uncertain') handles.delete(requestId);
        lastReceipt = event.receipt ?? null;
        dispatch({...event, topic, requestId});
        lastReceipt = null;
      });
    },
    read({topic, seq}) { if (seq !== openedSeq) readTopic(topic, seq); },
    /** Open the topic view. After the receipt of a new topic, the first read of the opened key is the read of the receipt (R13). */
    open({topic}, effects) {
      const read = effects.find(effect => effect.kind === 'read' && effect.topic === topic) ?? null;
      receiptRead = read;
      go(`/monitoring/topics/${topic}`, {focus: true});
      if (read !== null && receiptRead === null) openedSeq = read.seq;
      receiptRead = null;
    },
    result({topic, result}) {
      const shown = {...result, receipt: lastReceipt};
      results.set(`${topic}|${result.kind}`, shown);
      announce(topic, resultText(shown));
      if ((result.kind === 'activate' || result.kind === 'pause') && form.open === topic) focusNext = () => polling.heading.focus();
    },
    confirmationClosed({topic}) { if (form.open === topic) focusNext = restoreFocus; },
  };
  /** Start one control of the open topic. `acted` names its form, so a notice shows there. */
  function act(type, kind, extra = {}) {
    const topic = form.open;
    if (topic === null || form.topics[topic] === undefined) return;
    acted.set(topic, kind);
    dispatch({type, topic, requestId: newId(), ...extra});
  }
  function edit(field, value) {
    // S23 E103: an edit of a window choice of the engagement form ends the refusal that the form shows.
    const shown = `${form.open}|assessEngagement`;
    if (ENGAGEMENT_INPUTS.includes(field) && results.get(shown)?.status === 'refused') { results.delete(shown); render(); }
    dispatch({type: 'edit', topic: form.open, field, value});
  }

  // The live region: one new element for each command result, and nothing for a read (AC16).
  const live = K.make('div', {role: 'status', 'aria-live': 'polite', 'data-monitoring-live': ''});
  function announce(topic, text) {
    const node = K.make('p');
    node.textContent = topic === form.open || topic === NEW_TOPIC ? text(translator)
      : translator.t('monitoring.result.forTopic', {topic, text: text(translator)});
    live.replaceChildren(node);
  }

  // Command state of one form: the notice, the open or unknown command, the conflict and the last result -------------------
  const KIND_CONTROLS = {checkSaved: tr => tr.t('monitoring.command.checkSaved'), resend: tr => tr.t('monitoring.command.resend'),
    discardUncertain: tr => tr.t('monitoring.command.discardUncertain'), loadCurrent: tr => tr.t('monitoring.command.loadCurrent'),
    keepMine: tr => tr.t('monitoring.command.keepMine'), reload: tr => tr.t('monitoring.command.reload'), openExisting: tr => tr.t('monitoring.command.openExisting')};
  function commandStatus(...kinds) {
    const panel = dynamic(`status-${kinds[0]}`, 'div');
    return {node: panel.node, update(topic) {
      const state = form.topics[topic], offered = offers(form, topic), mine = value => (value && kinds.includes(value.kind) ? value : null);
      const open = mine(state?.in_flight), unknown = mine(state?.uncertain), conflict = mine(state?.conflict);
      const notice = kinds.includes(acted.get(topic)) ? state?.notice ?? null : null;
      const checking = state?.check.state !== 'idle' && (unknown || conflict || acted.get(topic) === kinds[0]) ? state?.check.state : null;
      const result = kinds.map(kind => results.get(`${topic}|${kind}`)).find(Boolean) ?? null;
      const newer = kinds[0] === 'save' && state !== undefined && newerVersion(state, topic) ? state.stored.version : null;
      // `loadCurrent` with no conflict is in the settings form.
      const controls = Object.keys(KIND_CONTROLS).filter(name => offered[name] && (unknown || conflict));
      panel.update([topic, open, unknown, conflict, notice, checking, result, newer, controls.join()], k => [
        ...(notice === null ? [] : [k.text('p', NOTICE_TEXT[notice], {'data-monitoring-notice': ''})]),
        ...(newer === null ? [] : [k.text('p', tr => tr.t('monitoring.form.newerVersion', {version: monitoringDisplay(M.topic.fields.version, newer).text(tr)}), {'data-monitoring-newer': ''})]),
        ...(open ? [k.text('p', tr => tr.t('monitoring.command.pending'), {'data-command-state': 'pending'})] : []),
        ...(checking === 'pending' ? [k.text('p', tr => tr.t('monitoring.command.checking'), {'data-command-state': 'checking'})] : []),
        ...(checking === 'failed' ? [k.text('p', tr => tr.t('monitoring.command.checkFailed'), {'data-command-state': 'check-failed'})] : []),
        ...(result && !unknown && !open ? resultNodes(k, result) : []),
        ...(unknown ? [k.text('p', tr => tr.t('monitoring.command.uncertain'), {'data-command-state': 'uncertain'})] : []),
        ...(unknown?.checked ? [k.text('p', tr => tr.t('monitoring.command.unproved'), {'data-command-state': 'unproved'})] : []),
        ...(conflict?.keep ? [k.text('p', tr => tr.t('monitoring.command.keepFailed'), {'data-command-state': 'keep-failed'})] : []),
        ...controls.map(name => k.button(KIND_CONTROLS[name], name, () => act(name, kinds[0]), {'data-key': name}))]);
    }};
  }
  const OPEN_ASSESSMENT = {volume: tr => tr.t('monitoring.volume.openAssessment'), controversy: tr => tr.t('monitoring.controversy.openAssessment'),
    engagement: tr => tr.t('monitoring.engagement.openAssessment'), semantic_shift: tr => tr.t('monitoring.shift.openAssessment')};
  function resultNodes(k, result) {
    const nodes = [k.text('p', resultText(result), {'data-monitoring-result': result.status, 'data-value': [code(result.reason), code(result.receipt?.outcome)].filter(Boolean).join(' ')})];
    const {window_id: window, assessment_id: assessment} = result.receipt ?? {};
    if (result.kind === 'collect' && UUID.test(window)) nodes.push(k.button(tr => tr.t('monitoring.collect.openWindow'), 'open-window', () => nav.select('window', window), {'data-key': 'open-window'}));
    const method = COMMAND_METHOD[result.kind];
    if (UUID.test(assessment) && method !== undefined) nodes.push(nav.link(k, `${METHODS[method]}/${assessment}`, OPEN_ASSESSMENT[method], 'open-assessment'));
    return nodes;
  }

  // Form controls: built once, then synchronized --------------------------------------------------------------------------
  let sequence = 0;
  function control(tag, name, label, onChange, {required = false, attributes = {}} = {}) {
    const id = `monitoring-field-${++sequence}`, node = K.make('div', {'data-monitoring-control': name}), caption = K.make('label', {for: id});
    caption.append(K.text('span', label));
    if (required) { const gap = K.make('span'); gap.textContent = ' '; caption.append(gap, K.text('span', tr => tr.t('monitoring.form.required'), {'data-required': ''})); }
    const input = K.make(tag, {id, name, ...(tag === 'input' ? {type: 'text', autocomplete: 'off'} : {}), ...(required ? {'aria-required': 'true'} : {}), ...attributes});
    input.addEventListener(tag === 'input' ? 'input' : 'change', () => onChange(input.value));
    const error = Object.hasOwn(ERROR_TEXT, name) ? K.text('p', ERROR_TEXT[name], {id: `${id}-error`, 'data-field-error': name}) : null;
    node.append(caption, input, ...(error ? [error] : []));
    return {node, input, sync(value, on, failed = false) {
      setValue(input, value);
      input.disabled = !on;
      if (error === null) return;
      hide(error, !failed);
      if (failed) { input.setAttribute('aria-invalid', 'true'); input.setAttribute('aria-describedby', `${id}-error`); }
      else { input.removeAttribute('aria-invalid'); input.removeAttribute('aria-describedby'); }
    }};
  }
  /** Replace the options of a select when they changed: `[value, textFn]` rows. An option list is its own part, for the locale. */
  function optionList(field) {
    const part = createPart();
    let last = null;
    parts.add(part);
    return rows => {
      const next = JSON.stringify(rows.map(([value, text]) => [value, text(translator)]));
      if (next === last) return;
      last = next;
      part.clear();
      const value = field.input.value;
      field.input.replaceChildren(...rows.map(([item, text]) => part.text('option', text, {value: item})));
      field.input.value = value;
    };
  }
  const stored = text => () => text;

  function settingsForm(name, title) {
    const node = K.make('section', {'data-monitoring-panel': name}), fields = new Map();
    const body = K.make('div', {'data-monitoring-form': 'settings'}), denied = dynamic(`${name}-denied`, 'div');
    if (name === 'new-topic') fields.set('topic_key', control('input', 'topic_key', tr => tr.t('monitoring.form.topicKey'), value => edit('topic_key', value), {required: true}));
    for (const setting of SETTINGS) {
      fields.set(setting, control(setting === 'source_policy_id' ? 'select' : 'input', setting, SETTING_TEXT[setting], value => edit(setting, value),
        {required: true, attributes: Object.hasOwn(INTEGER_SETTINGS, setting) ? {inputmode: 'numeric'} : {}}));
    }
    const options = optionList(fields.get('source_policy_id')), status = commandStatus('save');
    const save = K.button(tr => tr.t('monitoring.form.save'), 'save', () => act('save', 'save'));
    const load = K.button(tr => tr.t('monitoring.command.loadCurrent'), 'loadCurrent', () => act('loadCurrent', 'save'));
    const truncated = dynamic(`${name}-policies`, 'div');
    body.append(...[...fields.values()].map(field => field.node), truncated.node, K.note(tr => tr.t('monitoring.form.policyNote'), 'policy'),
      K.note(tr => tr.t('monitoring.form.cadenceNote'), 'cadence'), save, load);
    node.append(K.text('h2', title), denied.node, body, status.node);
    return {node, update(topic) {
      const state = form.topics[topic], topics = resource('monitoring-topics').data, offered = offers(form, topic);
      const busy = state !== undefined && (state.in_flight !== null || state.uncertain !== null || state.conflict !== null);
      const allowed = state?.allowed.includes('configure_topic') === true, operator = topics?.monitoring_operator === true;
      const policies = items(topics?.policies), none = topics !== undefined && !policies.length && name === 'new-topic';
      hide(body, none && operator);
      denied.update([topics === undefined, operator, none, allowed || busy], k => (topics === undefined ? []
        : !operator ? [k.note(tr => tr.t('monitoring.operatorRequired'), 'operator')]
          : none ? [k.note(tr => tr.t('monitoring.form.noPolicy'), 'no-policy')]
            : !allowed && !busy && state?.stored ? [name === 'new-topic' ? k.note(tr => tr.t('monitoring.form.topicLimit'), 'topic-limit')
              : k.value('p', M.error.fields.reason, 'monitoring_topic_revision_limit', {'data-monitoring-note': 'revision-limit'})] : []));
      truncated.update([topics?.policies_truncated, topics?.policy_count, policies.length], k => (topics?.policies_truncated === true
        ? [k.note(tr => tr.t('monitoring.form.policiesTruncated', {shown: policies.length, total: topics.policy_count}), 'policies-truncated')] : []));
      const edited = state?.edited ?? {}, errors = state === undefined ? [] : fieldErrors(state, topic), on = offered.edit && (allowed || busy);
      const names = policies.map(policy => code(policy.context_id)).filter(value => value !== null), selected = String(edited.source_policy_id ?? '');
      options([['', tr => tr.t('monitoring.form.choosePolicy')], ...[...names, ...(selected === '' || names.includes(selected) ? [] : [selected])].map(id => [id, stored(id)])]);
      for (const [field, item] of fields) {
        const value = field === 'topic_key' ? state?.topic_key ?? '' : String(edited[field] ?? '');
        item.sync(value, on, errors.includes(field) && (value !== '' || state.notice === 'monitoring.form.fieldErrors'));
        if (field === 'topic_key') {
          if (state?.in_flight || state?.uncertain) item.input.setAttribute('readonly', ''); else item.input.removeAttribute('readonly');
        }
      }
      enable(save, offered.save);
      hide(load, !offered.loadCurrent || state?.conflict !== null);
      status.update(topic);
    }};
  }

  function inputForm({name, title, notes, fields, action, kind, needs}) {
    const node = K.make('section', {'data-monitoring-panel': name}), body = K.make('div', {'data-monitoring-form': name});
    const denied = dynamic(`${name}-denied`, 'div'), facts = dynamic(`${name}-facts`, 'div'), status = commandStatus(kind);
    const start = K.button(action, kind, () => act(kind, kind));
    body.append(...fields.map(field => field.node), start);
    node.append(K.text('h2', title), ...notes, facts.node, denied.node, body, status.node);
    return {node, facts, update(topic) {
      const state = form.topics[topic], offered = offers(form, topic), topics = resource('monitoring-topics').data;
      const busy = [state?.in_flight, state?.uncertain, state?.conflict].some(value => value?.kind === kind);
      // `needs.absent` (optional): the method has no configuration, so the panel shows only the configuration text, also to a reader.
      const absent = !busy && needs.absent?.(topicData.get(topic)) === true;
      const allowed = state?.allowed.includes(needs.action) === true, reason = topics === undefined || state === undefined || state.stored === null ? 'waiting'
        : absent ? 'configuration' : topics.monitoring_operator !== true ? 'operator' : needs.missing(topicData.get(topic)) ? 'configuration' : allowed ? null : 'unavailable';
      hide(body, reason !== null && !busy);
      for (const part of [...notes, facts.node]) hide(part, absent);
      denied.update([busy ? null : reason], k => (busy || reason === null || reason === 'waiting' ? []
        : [k.note(reason === 'operator' ? tr => tr.t('monitoring.operatorRequired') : needs[reason], reason)]));
      for (const field of fields) field.sync(state?.inputs[field.input.getAttribute('name')] ?? '', offered.edit && (allowed || busy));
      enable(start, offered[kind]);
      status.update(topic);
    }};
  }

  // Panels ----------------------------------------------------------------------------------------------------------------
  const heading = dynamic('header', 'header'), message = dynamic('message', 'div');
  const newTopic = settingsForm('new-topic', tr => tr.t('monitoring.form.newTopic'));
  const settings = settingsForm('settings', tr => tr.t('monitoring.form.revise'));

  const polling = (() => {
    const node = K.make('section', {'data-monitoring-panel': 'polling'}), state = dynamic('polling-state', 'div'), attempts = dynamic('attempts', 'div');
    const title = K.text('h2', tr => tr.t('monitoring.polling.title'), {tabindex: '-1', 'data-polling-heading': ''});
    const opener = K.button(tr => tr.t('monitoring.polling.activate'), 'openActivation', () => {
      act('openActivation', 'activate');
      if (form.topics[form.open]?.confirming) question.focus();
    });
    const pause = K.button(tr => tr.t('monitoring.polling.pause'), 'pause', () => act('pause', 'pause'));
    const box = K.make('div', {role: 'group', 'data-activation-confirmation': ''}), values = dynamic('confirmation-values', 'div');
    const question = K.text('h3', tr => tr.t('monitoring.activation.confirmTitle'), {tabindex: '-1'});
    const confirm = K.button(tr => tr.t('monitoring.activation.confirm'), 'confirmActivation', () => act('confirmActivation', 'activate'));
    const cancel = K.button(tr => tr.t('monitoring.activation.cancel'), 'cancelActivation', () => act('cancelActivation', 'activate'));
    box.append(question, values.node, confirm, cancel);
    const status = commandStatus('activate', 'pause');
    node.append(title, K.note(tr => tr.t('monitoring.polling.authorityNote'), 'authority'), K.note(tr => tr.t('monitoring.polling.liveDisabledNote'), 'live-disabled'),
      K.note(tr => tr.t('monitoring.polling.chargesNote'), 'charges'), state.node, opener, pause, box, status.node, attempts.node);
    return {node, heading: title, opener, update(topic) {
      const own = form.topics[topic], data = topicData.get(topic), offered = offers(form, topic), confirming = own?.confirming ?? null;
      state.update([data], k => (data === undefined ? [] : pollingNodes(k, data)));
      attempts.update([data?.attempts, data?.attempt_count], k => (data === undefined ? [] : attemptNodes(k, data)));
      hide(opener, !offered.openActivation && confirming === null);
      enable(opener, offered.openActivation);
      hide(pause, !offered.pause);
      enable(pause, offered.pause);
      hide(box, confirming === null);
      values.update([confirming], k => (confirming === null ? [] : [k.note(tr => tr.t('monitoring.activation.confirmNote'), 'confirm'),
        k.row('confirm_version', monitoringDisplay(M.topic.fields.version, confirming.version), tr => tr.t('monitoring.activation.version')),
        k.row('confirm_first_end', monitoringDisplay(M.topic.fields.suggested_first_window_end, confirming.first_window_end), tr => tr.t('monitoring.activation.firstEnd'))]));
      status.update(topic);
    }};
  })();
  /** Rule K1: the control that opened the confirmation, or the polling heading when that control is not offered. */
  function restoreFocus() {
    const {opener, heading: title} = polling;
    if (opener.isConnected !== false && !opener.hasAttribute('hidden') && !opener.disabled && opener.getAttribute('aria-disabled') === null) opener.focus();
    else title.focus();
  }

  function pollingNodes(k, data) {
    const kind = M.topic, activation = kind.fields.activations.item, state = data.polling_state;
    const nodes = [k.field('polling_state', kind, data)];
    if (state === 'stalled') nodes.push(k.value('p', kind.fields.stalled_reason, data.stalled_reason, {'data-stalled-reason': ''}));
    if (Object.hasOwn(STATE_STEPS, String(state))) nodes.push(k.note(STATE_STEPS[state], 'steps'));
    const blocking = data.blocking_attempt;
    if (blocking) nodes.push(k.field('state', kind.fields.blocking_attempt, blocking), ...costLink(k, blocking));
    nodes.push(k.field('suggested_first_window_end', kind, data));
    if (items(data.activation_blockers).length) {
      const list = k.make('ul', {'data-activation-blockers': ''});
      list.append(...data.activation_blockers.map(item => k.value('li', kind.fields.activation_blockers.item, item)));
      nodes.push(k.note(tr => tr.t('monitoring.polling.blocked'), 'blocked'), list);
    }
    const rows = items(data.activations).map(row => {
      const node = k.make('article', {'data-activation-id': code(row.activation_id) ?? ''});
      node.append(...k.fields(activation, row, 'topic_version', 'enabled', 'next_window_end', 'activated_by', 'activated_at', 'checked_at'));
      return node;
    });
    nodes.push(k.section('activations', tr => tr.t('monitoring.polling.activations'), ...(rows.length ? rows : [k.value('p', kind.fields.polling_state, 'not_activated')]),
      ...(data.activations_truncated === true ? [k.note(tr => tr.t('monitoring.polling.activationsTruncated', {shown: rows.length, total: data.activation_count}), 'truncated')] : [])));
    return nodes;
  }
  const costLink = (k, attempt) => (UUID.test(attempt.operation_id) ? [k.link(`/costs/${attempt.operation_id}`, tr => tr.t('monitoring.attempt.costLink'), 'cost')] : []);
  function attemptNodes(k, data) {
    const kind = M.topic.fields.attempts.item, rows = items(data.attempts).map(row => {
      const node = k.make('article', {'data-attempt-id': code(row.occurrence_id) ?? ''});
      node.append(...k.fields(kind, row, 'window_end', 'state', 'reason', 'topic_version', 'recorded_at', 'requests', 'bytes_read', 'response_status', 'cooldown_seconds'),
        ...(UUID.test(row.window_id) ? [k.button(tr => tr.t('monitoring.attempt.openWindow'), 'select-window', () => nav.select('window', row.window_id),
          {'data-window-id': row.window_id, 'data-key': `attempt-${row.window_id}`})] : []), ...costLink(k, row));
      return node;
    });
    return [k.section('attempts', tr => tr.t('monitoring.attempt.title'), ...(rows.length ? rows : [k.note(tr => tr.t('monitoring.attempt.empty'), 'no-attempts')]),
      ...(data.attempts_truncated === true ? [k.note(tr => tr.t('monitoring.attempt.truncated', {shown: rows.length, total: data.attempt_count}), 'truncated')] : []))];
  }

  const windowRows = () => (address.view === 'topic' ? items(resource(`monitoring-windows:${address.topic}:${cursorOf(`windows:${address.topic}`)}`).data?.windows) : []);
  const endOf = row => tr => monitoringDisplay(M.windows.fields.windows.item.fields.window_end, row.window_end).text(tr);
  /** Select the detection window; a listed window with an available baseline also selects that baseline (AC11). */
  function chooseDetection(id) {
    edit('detection_window_id', id);
    const row = windowRows().find(item => item.window_id === id);
    if (row) edit('baseline_window_id', row.baseline_state === 'available' ? code(row.baseline_window_id) ?? '' : '');
  }
  const collect = inputForm({name: 'collect', kind: 'collect', title: tr => tr.t('monitoring.collect.title'), action: tr => tr.t('monitoring.collect.action'),
    notes: [K.note(tr => tr.t('monitoring.collect.manualNote'), 'manual')],
    fields: [control('input', 'window_end', tr => tr.t('monitoring.collect.windowEnd'), value => edit('window_end', value),
      {required: true, attributes: {placeholder: '2026-10-28T12:00:00+00:00'}})],
    needs: {action: 'collect_offline', missing: () => false, unavailable: tr => tr.t('monitoring.collect.unavailable')}});
  const detection = control('input', 'detection_window_id', tr => tr.t('monitoring.volume.detectionId'), chooseDetection, {required: true});
  const detectionList = control('select', 'detection_choice', tr => tr.t('monitoring.volume.detection'), chooseDetection);
  const baseline = control('select', 'baseline_window_id', tr => tr.t('monitoring.volume.baseline'), value => edit('baseline_window_id', value));
  const volume = inputForm({name: 'volume', kind: 'assessVolume', title: tr => tr.t('monitoring.volume.title'), action: tr => tr.t('monitoring.volume.assess'),
    notes: [K.note(ASSESSMENT_NOTE.volume, 'volume')], fields: [detection, baseline],
    needs: {action: 'assess_volume', missing: data => data?.methods?.volume?.threshold === null, configuration: tr => tr.t('monitoring.volume.thresholdRequired'),
      unavailable: tr => tr.t('monitoring.volume.unavailable')}});
  const judged = control('input', 'window_id', tr => tr.t('monitoring.controversy.windowId'), value => edit('window_id', value), {required: true});
  const judgedList = control('select', 'window_choice', tr => tr.t('monitoring.controversy.window'), value => edit('window_id', value));
  const controversy = inputForm({name: 'controversy', kind: 'assessControversy', title: tr => tr.t('monitoring.controversy.title'), action: tr => tr.t('monitoring.controversy.assess'),
    notes: [K.note(ASSESSMENT_NOTE.controversy, 'controversy'), K.note(tr => tr.t('monitoring.controversy.reopenNote'), 'reopen')], fields: [judged],
    needs: {action: 'assess_controversy', missing: data => data?.methods?.controversy?.threshold === null || data?.methods?.controversy?.model_ready === false,
      configuration: tr => tr.t('monitoring.controversy.configurationRequired'), unavailable: tr => tr.t('monitoring.controversy.unavailable')}});
  // S23: the engagement form has its own pair of window choices; a listed detection window also selects its available baseline.
  function chooseEngagementDetection(id) {
    edit('engagement_detection_window_id', id);
    const row = windowRows().find(item => item.window_id === id);
    if (row) edit('engagement_baseline_window_id', row.baseline_state === 'available' ? code(row.baseline_window_id) ?? '' : '');
  }
  const engagedDetection = control('input', 'engagement_detection_window_id', tr => tr.t('monitoring.engagement.detectionId'), chooseEngagementDetection, {required: true});
  const engagedList = control('select', 'engagement_detection_choice', tr => tr.t('monitoring.engagement.detection'), chooseEngagementDetection);
  const engagedBaseline = control('select', 'engagement_baseline_window_id', tr => tr.t('monitoring.engagement.baseline'), value => edit('engagement_baseline_window_id', value));
  const engagement = inputForm({name: 'engagement', kind: 'assessEngagement', title: tr => tr.t('monitoring.engagement.title'),
    action: tr => tr.t('monitoring.engagement.assess'), notes: [K.note(ASSESSMENT_NOTE.engagement, 'engagement')], fields: [engagedDetection, engagedBaseline],
    needs: {action: 'assess_engagement', missing: data => data?.methods?.engagement?.state !== 'ready', configuration: tr => tr.t('monitoring.reason.engagement_definition_unconfigured'),
      unavailable: tr => tr.t('monitoring.engagement.unavailable')}});
  // S24: the semantic shift form has its own pair of window choices, like the engagement form. It shows the configuration text until
  // the method has a definition and a ready model (AC13), and it says that a submit starts one paid model call (`costNote`).
  function chooseShiftDetection(id) {
    edit('shift_detection_window_id', id);
    const row = windowRows().find(item => item.window_id === id);
    if (row) edit('shift_baseline_window_id', row.baseline_state === 'available' ? code(row.baseline_window_id) ?? '' : '');
  }
  const shiftDetection = control('input', 'shift_detection_window_id', tr => tr.t('monitoring.shift.detectionId'), chooseShiftDetection, {required: true});
  const shiftList = control('select', 'shift_detection_choice', tr => tr.t('monitoring.shift.detection'), chooseShiftDetection);
  const shiftBaseline = control('select', 'shift_baseline_window_id', tr => tr.t('monitoring.shift.baseline'), value => edit('shift_baseline_window_id', value));
  const semanticShift = inputForm({name: 'semantic-shift', kind: 'assessSemanticShift', title: tr => tr.t('monitoring.shift.title'),
    action: tr => tr.t('monitoring.shift.assess'), notes: [K.note(ASSESSMENT_NOTE.semantic_shift, 'semantic-shift'), K.note(tr => tr.t('monitoring.shift.costNote'), 'cost')],
    fields: [shiftDetection, shiftBaseline],
    needs: {action: 'assess_semantic_shift', absent: data => !plain(data?.methods?.semantic_shift?.definition),
      missing: data => data?.methods?.semantic_shift?.definition === null || data?.methods?.semantic_shift?.model_ready !== true,
      configuration: tr => tr.t('monitoring.shift.configurationRequired'), unavailable: tr => tr.t('monitoring.shift.unavailable')}});
  // The two list choices write the same input as the ID field next to them.
  detection.node.append(detectionList.node);
  judged.node.append(judgedList.node);
  engagedDetection.node.append(engagedList.node);
  shiftDetection.node.append(shiftList.node);
  const detectionOptions = optionList(detectionList), judgedOptions = optionList(judgedList), baselineOptions = optionList(baseline);
  const engagedOptions = optionList(engagedList), engagedBaselineOptions = optionList(engagedBaseline);
  const shiftOptions = optionList(shiftList), shiftBaselineOptions = optionList(shiftBaseline);
  function updateChoices(topic) {
    const rows = windowRows(), inputs = form.topics[topic]?.inputs, known = rows.map(row => [row.window_id, endOf(row)]);
    const choices = [['', tr => tr.t('monitoring.volume.chooseWindow')], ...known], listed = id => (rows.some(row => row.window_id === id) ? id : '');
    detectionOptions(choices);
    judgedOptions(choices);
    const baselines = selected => [['', tr => tr.t('monitoring.volume.noBaseline')], ...known,
      ...(selected === '' || listed(selected) !== '' ? [] : [[selected, tr => tr.t('monitoring.volume.baselineId', {id: selected})]])];
    baselineOptions(baselines(inputs?.baseline_window_id ?? ''));
    detectionList.sync(listed(inputs?.detection_window_id), !detection.input.disabled);
    judgedList.sync(listed(inputs?.window_id), !judged.input.disabled);
    engagedOptions(choices);
    engagedBaselineOptions(baselines(inputs?.engagement_baseline_window_id ?? ''));
    engagedList.sync(listed(inputs?.engagement_detection_window_id), !engagedDetection.input.disabled);
    shiftOptions(choices);
    shiftBaselineOptions(baselines(inputs?.shift_baseline_window_id ?? ''));
    shiftList.sync(listed(inputs?.shift_detection_window_id), !shiftDetection.input.disabled);
  }
  function thresholds(panel, kind, method, title) {
    panel.facts.update([method], k => (method === undefined ? [] : [k.section('thresholds', title, ...(method.threshold === null
      ? [k.value('p', kind.fields.threshold, null)] : k.all(kind.fields.threshold, method.threshold)), k.field('version', kind, method))]));
  }

  const panel = Object.fromEntries(['topic-list', 'snapshots', 'last-collection', 'policy', 'health', 'capability', 'windows', 'captures', 'history-volume',
    'history-controversy', 'revisions', 'history', 'capture', 'assessment'].map(name => [name, dynamic(name)]));
  const filterField = control('select', 'topic_filter', tr => tr.t('monitoring.assessments.topicFilter'), value => {
    const url = new URL(location.href);
    if (value === '') url.searchParams.delete('topic'); else url.searchParams.set('topic', value);
    if (url.href !== location.href) go(url.pathname + url.search);
  });
  const filterOptions = optionList(filterField);
  // The interval history (S21) has its own reducer, its own freshness view and its own rendering.
  const stream = mountHistoryPanel({document, api, translator, freshness, nav});
  // S22: the M2 views. They use the shared MR5 and MR8 keys of `resources` and the live region of M1.
  const say = text => { const node = K.make('p'); node.textContent = text(translator); live.replaceChildren(node); };
  const investigation = mountInvestigation({document, api, translator, freshness, newId, nav, go, kit, say, enable, requestRender: () => render(),
    syncShared: () => sync(), windowRead, cursorOf, turnPage, resource, retry, views: {windowNodes, captureNodes, assessmentNodes, stateNodes}});
  const LAYOUT = {
    topics: [panel['topic-list'].node, newTopic.node, panel.snapshots.node],
    topic: [settings.node, polling.node, stream.node, panel['last-collection'].node, collect.node, volume.node, engagement.node, controversy.node, semanticShift.node,
      panel.windows.node, panel.captures.node,
      panel['history-volume'].node, panel['history-controversy'].node, panel.policy.node, panel.health.node, panel.capability.node, panel.revisions.node],
    assessments: [filterField.node, panel.history.node],
    capture: [panel.capture.node],
    assessment: [panel.assessment.node],
    ...investigation.layout,
  };
  mount.replaceChildren(live, heading.node, message.node, ...Object.values(LAYOUT).flat());

  const lastCollection = (k, data) => (data === null ? [k.note(tr => tr.t('monitoring.topic.noCollection'), 'no-collection')]
    : !plain(data) ? [k.value('p', M.topic.fields.last_collection, data)]
      : [...k.fields(M.topic.fields.last_collection, data, 'window_end', 'imported_at'), ...sampleLines(k, M.topic.fields.last_collection, data)]);

  function topicList(k, entry) {
    if (entry.state !== 'shown') return stateNodes(k, entry.state, retry('monitoring-topics'));
    const {data} = entry, kind = M.topics.fields.topics.item, list = k.make('ul', {'data-topic-list': ''});
    for (const row of items(data.topics)) {
      const node = k.make('li', {'data-topic-key': row.topic_key});
      node.append(nav.link(k, `/monitoring/topics/${row.topic_key}`, stored(row.topic_key), 'topic'), ...k.fields(kind, row, 'version', 'query', 'polling_state'),
        k.text('strong', tr => tr.t('monitoring.topic.collected')), ...lastCollection(k, row.last_collection));
      list.append(node);
    }
    return [list, ...(items(data.topics).length ? [] : [k.note(tr => tr.t('monitoring.topics.empty'), 'empty')]),
      ...(data.topics_truncated === true ? [k.note(tr => tr.t('monitoring.topics.truncated', {shown: data.topics.length, total: data.topic_count}), 'truncated')] : [])];
  }
  function snapshotList(k, entry) {
    const nodes = [k.text('h2', tr => tr.t('monitoring.snapshots.title')), k.note(tr => tr.t('monitoring.snapshots.note'), 'snapshots'),
      k.link('/investigations', tr => tr.t('monitoring.snapshots.all'), 'investigations')];
    if (entry.state !== 'shown') return [...nodes, ...stateNodes(k, entry.state, retry('monitoring-snapshots'))];
    const {data} = entry, kind = M.snapshots.fields.investigations.item;
    for (const row of items(data.investigations)) {
      const node = k.make('article', {'data-investigation-id': row.investigation_id}), question = monitoringDisplayAt(kind, row, ['question']);
      node.append(k.shown('a', question, {href: `/investigations/${row.investigation_id}`, 'data-monitoring-link': 'investigation'}),
        k.value('p', kind.fields.market_context, row.market_context), ...(items(row.truncated_fields).length ? [k.note(tr => tr.t('monitoring.snapshots.shortened'), 'shortened')] : []),
        ...k.fields(kind, row, 'scope_version', 'insight_version', 'owner_id', 'created_at'));
      nodes.push(node);
    }
    if (!items(data.investigations).length) nodes.push(k.note(tr => tr.t('monitoring.snapshots.empty'), 'empty'));
    if (data.investigations_truncated === true) nodes.push(k.note(tr => tr.t('monitoring.snapshots.truncated', {shown: data.investigations.length, total: data.investigation_count}), 'truncated'));
    return nodes;
  }
  function windowList(k, entry, key, slot) {
    const nodes = [k.text('h2', tr => tr.t('monitoring.windows.title')), k.note(tr => tr.t('monitoring.windows.absenceNote'), 'absence')];
    if (entry.state !== 'shown') return [...nodes, ...stateNodes(k, entry.state, retry(key)), ...pager(k, 'windows', cursorOf(slot), null, turnPage(slot))];
    const {data} = entry, kind = M.windows.fields.windows.item;
    nodes.push(k.text('p', tr => tr.t('monitoring.windows.count', {count: monitoringDisplay(M.windows.fields.window_count, data.window_count).text(tr)}), {'data-window-count': ''}));
    for (const row of items(data.windows)) {
      const node = k.make('article', {'data-window-row': row.window_id});
      node.append(selectWindow(k, row, nav, 'row'), ...k.fields(kind, row, 'window_start', 'window_end', 'topic_version', 'collection_status'), ...sampleLines(k, kind, row),
        ...k.fields(kind, row, 'collected_by', 'imported_at', 'baseline_state'),
        ...(row.baseline_state === 'unavailable' ? [k.note(tr => tr.t('monitoring.window.baselineUnavailable'), 'baseline-unavailable')] : []));
      nodes.push(node);
    }
    if (!items(data.windows).length) nodes.push(k.note(tr => tr.t('monitoring.windows.empty'), 'empty'));
    return [...nodes, ...pager(k, 'windows', cursorOf(slot), data.next_cursor, turnPage(slot))];
  }
  function captureList(k, entry, key, slot) {
    const nodes = [k.text('h2', tr => tr.t('monitoring.captures.title')), k.note(tr => tr.t('monitoring.captures.note'), 'captures')];
    if (entry.state !== 'shown') return [...nodes, ...stateNodes(k, entry.state, retry(key)), ...pager(k, 'captures', cursorOf(slot), null, turnPage(slot))];
    const rows = items(entry.data.captures);
    return [...nodes, ...(rows.length ? rows.map(row => captureNodes(k, row, nav)) : [k.note(tr => tr.t('monitoring.captures.empty'), 'empty')]),
      ...pager(k, 'captures', cursorOf(slot), entry.data.next_cursor, turnPage(slot))];
  }
  function historyList(k, entry, key, slot, method) {
    // The two semantic methods store a status and a reason.
    const coded = method === 'controversy' || method === 'semantic_shift';
    if (entry.state !== 'shown') return [...stateNodes(k, entry.state, retry(key)), ...pager(k, `history-${method}`, cursorOf(slot), null, turnPage(slot))];
    const {data} = entry, kind = M.assessments.fields.assessments.item, nodes = [k.text('p', tr => tr.t('monitoring.assessments.count', {
      count: monitoringDisplay(M.assessments.fields.assessment_count, data.assessment_count).text(tr)}), {'data-assessment-count': ''})];
    for (const row of items(data.assessments)) {
      const node = k.make('article', {'data-assessment-row': row.assessment_id});
      node.append(nav.link(k, `${METHODS[method]}/${row.assessment_id}`, tr => tr.t('monitoring.assessments.open'), 'assessment'),
        k.button(tr => tr.t('monitoring.assessments.select'), 'select-assessment', () => nav.select('assessment', `${method}:${row.assessment_id}`), {'data-key': `assessment-${row.assessment_id}`}),
        k.button(tr => tr.t('monitoring.assessments.selectWindow'), 'select-window', () => nav.select('window', row.window_id), {'data-window-id': row.window_id, 'data-key': `history-window-${row.assessment_id}`}),
        ...k.fields(kind, row, 'recorded_at', ...(coded ? ['status'] : []), 'outcome', ...(coded ? ['reason'] : []), 'current_support', 'method_version', 'recorded_by', 'actor_kind'),
        ...limitationNodes(k, row.limitations, kind.fields.limitations, NO_LIMITATION[method]));
      nodes.push(node);
    }
    if (!items(data.assessments).length) nodes.push(k.note(tr => tr.t('monitoring.assessments.empty'), 'empty'));
    return [...nodes, ...pager(k, `history-${method}`, cursorOf(slot), data.next_cursor, turnPage(slot))];
  }
  function healthNodes(k, entry, current) {
    const nodes = [k.text('h2', tr => tr.t('monitoring.health.title'))], {data} = health, kind = M.health, instance = kind.fields.instances.item;
    if (data === null) return [...nodes, ...stateNodes(k, entry.state, retry('runtime-health'))];
    if (!current) nodes.push(k.text('p', tr => tr.t('monitoring.health.notCurrent', {time: monitoringDisplayAt(kind, data, ['checked_at']).text(tr)}), {'data-health-not-current': ''}));
    for (const row of items(data.instances)) {
      const node = k.make('article', {'data-instance-id': code(row.instance_id) ?? ''});
      node.append(...k.fields(instance, row, 'instance_id', 'state', 'heartbeat_at'));
      if (!current || row.state !== 'running') node.append(k.text('p', tr => tr.t('monitoring.health.lastRecorded', {time: monitoringDisplayAt(instance, row, ['heartbeat_at']).text(tr)}), {'data-health-last-recorded': ''}));
      for (const [name, title] of [['polling', tr => tr.t('monitoring.component.polling')], ['volume', tr => tr.t('monitoring.component.volume')],
        ['engagement', tr => tr.t('monitoring.component.engagement')]]) {
        // S23: an instance that started before the engagement component has no such entry, so it shows no group.
        if (name === 'engagement' && !Object.hasOwn(plain(row.components) ? row.components : {}, name)) continue;
        const component = instance.fields.components.fields[name], values = row.components?.[name], group = k.make('div', {'data-health-component': name});
        group.append(k.text('strong', title), ...k.fields(component, values, 'enabled', 'state', 'last_attempt_at', 'last_success_at', 'reason', 'next_due'));
        node.append(group);
      }
      nodes.push(node);
    }
    if (!items(data.instances).length) nodes.push(k.note(tr => tr.t('monitoring.health.empty'), 'empty'));
    if (data.instances_truncated === true) nodes.push(k.note(tr => tr.t('monitoring.health.truncated', {shown: items(data.instances).length, total: data.instance_count}), 'truncated'));
    return nodes;
  }
  function capabilityNodes(k, entry) {
    const nodes = [k.text('h2', tr => tr.t('monitoring.capability.title'))], kind = M.capability;
    if (entry.state !== 'shown') return [...nodes, ...stateNodes(k, entry.state, retry('source-capability:x-recent-search'))];
    // The registry label is an English sentence, so the label is the catalog text of the route (AC16).
    const route = entry.data.route_id, label = Object.hasOwn(MONITORING_MAPS.route, String(route)) ? route : null;
    return [...nodes, ...k.fields(kind, {...entry.data, label}, 'route_id', 'label', 'operations', 'task_integration'),
      ...k.fields(kind.fields.readiness, entry.data.readiness, 'installed', 'configuration', 'permission', 'access', 'activation', 'manifest_check', 'missing_prerequisites')];
  }
  function revisionNodes(k, data) {
    const kind = M.topic.fields.revisions.item, rows = items(data.revisions).map(row => {
      const node = k.make('article', {'data-revision': String(typeof row.version === 'number' ? row.version : '')});
      node.append(...k.fields(kind, row, 'version', 'recorded_by', 'recorded_at'), ...k.all(kind.fields.settings, row.settings));
      return node;
    });
    return [k.text('h2', tr => tr.t('monitoring.revisions.title')), ...rows,
      ...(data.revisions_truncated === true ? [k.note(tr => tr.t('monitoring.revisions.truncated', {shown: rows.length, total: data.revision_count}), 'truncated')] : [])];
  }

  // Rendering --------------------------------------------------------------------------------------------------------------
  const titleKey = () => (address.view === 'assessments' ? address.method : address.view === 'assessment' ? `${address.method}Assessment`
    : address.view === 'alert' ? `${address.method}Alert` : address.view);
  const isMissing = () => address.id === null || address.topic === null || filter === undefined
    || address.view === 'topic' && !topicData.has(address.topic) && resource(`monitoring-topic:${address.topic}`).state === 'missing';

  function headerNodes(k) {
    const {view, topic, method} = address, focusable = {tabindex: '-1', 'data-view-heading': ''};
    if (view === 'topics') return [k.text('h2', tr => tr.t('monitoring.topics.title'), focusable), k.note(tr => tr.t('monitoring.topics.independentNote'), 'independent'),
      nav.link(k, METHODS.volume, HISTORY_TITLE.volume, 'history-volume'), nav.link(k, METHODS.controversy, HISTORY_TITLE.controversy, 'history-controversy'),
      nav.link(k, METHODS.engagement, HISTORY_TITLE.engagement, 'history-engagement'),
      nav.link(k, METHODS.semantic_shift, HISTORY_TITLE.semantic_shift, 'history-semantic-shift')];
    if (view === 'topic') return [nav.link(k, '/monitoring/topics', tr => tr.t('monitoring.topic.back'), 'topics'),
      topic === null ? k.text('h2', TITLE.topic, focusable) : k.text('h2', tr => tr.t('monitoring.topic.title', {key: topic}), focusable)];
    if (view === 'assessments') return [k.text('h2', HISTORY_TITLE[method], focusable), k.note(ASSESSMENT_NOTE[method], 'method'),
      nav.link(k, typeof filter === 'string' ? `/monitoring/topics/${filter}` : '/monitoring/topics', tr => tr.t('monitoring.assessments.topicForms'), 'topic-forms')];
    return [k.text('h2', TITLE[titleKey()], focusable)];
  }

  function render() {
    if (closed || depth > 0 || address.view === null) return;
    const {view, topic, method, id} = address, missing = isMissing(), data = topicData.get(topic);
    heading.update([view, topic, method, filter], headerNodes);
    message.update([missing], k => (missing ? stateNodes(k, 'missing', null) : []));
    for (const [name, nodes] of Object.entries(LAYOUT)) for (const node of nodes) hide(node, name !== view || missing);
    if (view === 'topics') {
      const topics = resource('monitoring-topics'), snapshots = resource('monitoring-snapshots');
      panel['topic-list'].update([topics.state, topics.data], k => topicList(k, topics));
      panel.snapshots.update([snapshots.state, snapshots.data], k => snapshotList(k, snapshots));
      newTopic.update(NEW_TOPIC);
    }
    if (view === 'topic' && topic !== null) renderTopic(topic, data);
    if (view === 'assessments' && filter !== undefined) {
      const slot = historySlot(method, filter), [key] = historyRead(method, filter), entry = resource(key), topics = items(resource('monitoring-topics').data?.topics);
      const keys = topics.map(row => row.topic_key);
      filterOptions([['', tr => tr.t('monitoring.assessments.allTopics')], ...[...keys, ...(filter === null || keys.includes(filter) ? [] : [filter])].map(item => [item, stored(item)])]);
      filterField.sync(filter ?? '', true);
      panel.history.update([key, entry.state, entry.data], k => historyList(k, entry, key, slot, method));
    }
    if (view === 'capture' && id !== null) {
      const key = `monitoring-capture:${id}`, entry = resource(key);
      panel.capture.update([key, entry.state, entry.data], k => (entry.state === 'shown' ? [captureNodes(k, entry.data, nav, {detail: false})] : stateNodes(k, entry.state, retry(key))));
    }
    if (view === 'assessment' && id !== null) {
      const key = `monitoring-assessment:${method}:${id}`, entry = resource(key), topics = CONFIGURED_METHODS.includes(method) ? resource('monitoring-topics') : null;
      panel.assessment.update([key, entry.state, entry.data, topics?.state, topics?.data], k => [
        ...(entry.state === 'shown' ? assessmentNodes(k, entry.data, nav) : stateNodes(k, entry.state, retry(key))), ...(topics === null ? [] : configuredNodes(k, topics, method))]);
    }
    investigation.render(missing);
    renderInspector();
    // A focus move waits for the render of its event, so it sees the controls that this state offers.
    const move = focusNext;
    focusNext = null;
    move?.();
  }

  /** The source-free configuration of MR1 beside an engagement (S23 AC12) or a semantic shift (S24 AC14) assessment: the read state, or
   * the method. */
  function configuredNodes(k, entry, method) {
    const shift = method === 'semantic_shift', kind = M.topics.fields.methods.fields[method];
    const title = shift ? tr => tr.t('monitoring.shift.configured') : tr => tr.t('monitoring.engagement.configured');
    if (entry.state !== 'shown') return [k.section('configured', title, ...stateNodes(k, entry.state, retry('monitoring-topics')))];
    const note = k.note(shift ? tr => tr.t('monitoring.shift.configuredNote') : tr => tr.t('monitoring.engagement.configuredNote'), 'configured');
    return [k.section('configured', title, note, ...(shift ? shiftConfiguration(k, kind, entry.data.methods?.semantic_shift) : k.all(kind, entry.data.methods?.engagement)))];
  }
  /** The source-free semantic shift method of MR1 or MR2: its version, whether its model is ready, and its definition. */
  function shiftConfiguration(k, kind, method) {
    if (!plain(method) || unreadable(method)) return [k.value('p', kind, method)];
    return [k.field('version', kind, method), k.row('model_ready', monitoringDisplayAt(kind, method, ['model_ready']), tr => tr.t('monitoring.shift.modelReady')),
      shiftDefinition(k, kind.fields.definition, method.definition)];
  }

  function renderTopic(topic, data) {
    settings.update(topic);
    polling.update(topic);
    collect.update(topic);
    volume.update(topic);
    engagement.update(topic);
    controversy.update(topic);
    // S23 AC11: the engagement form shows only when the method is ready, or while its command is open.
    const engaged = form.topics[topic], busy = [engaged?.in_flight, engaged?.uncertain, engaged?.conflict].some(value => value?.kind === 'assessEngagement');
    hide(engagement.node, data?.methods?.engagement?.state !== 'ready' && !busy);
    engagement.facts.update([data?.methods?.engagement], k => (data?.methods?.engagement === undefined ? []
      : [k.section('definition', tr => tr.t('monitoring.engagement.definition'), ...k.all(M.topic.fields.methods.fields.engagement, data.methods.engagement))]));
    semanticShift.update(topic);
    // S24 AC13 and S24-D5: the shift panel shows when the topic is loaded, or while its command is open. With no definition it shows only
    // the configuration text (`needs.absent`); with a definition it shows the configuration text until its model is ready.
    const shifting = [engaged?.in_flight, engaged?.uncertain, engaged?.conflict].some(value => value?.kind === 'assessSemanticShift');
    hide(semanticShift.node, data === undefined && !shifting);
    const shifted = M.topic.fields.methods.fields.semantic_shift, method = data?.methods?.semantic_shift;
    semanticShift.facts.update([method], k => (method === undefined ? [] : [k.section('definition', tr => tr.t('monitoring.shift.definitionTitle'),
      ...(plain(method) && plain(method.definition) ? Object.keys(shifted.fields.definition.fields).map(name =>
        k.row(name, monitoringDisplayAt(shifted.fields.definition, method.definition, [name]), SHIFT_DEFINITION_TEXT[name]))
        : [k.value('p', shifted.fields.definition, method?.definition)])), k.field('version', shifted, method)]));
    updateChoices(topic);
    thresholds(volume, M.topic.fields.methods.fields.volume, data?.methods?.volume, tr => tr.t('monitoring.volume.thresholds'));
    thresholds(controversy, M.topic.fields.methods.fields.controversy, data?.methods?.controversy, tr => tr.t('monitoring.controversy.thresholds'));
    const own = resource(`monitoring-topic:${topic}`), windowsSlot = `windows:${topic}`, capturesSlot = `captures:${topic}`;
    const windowsKey = `monitoring-windows:${topic}:${cursorOf(windowsSlot)}`, capturesKey = `monitoring-captures:${topic}:${cursorOf(capturesSlot)}`;
    panel['last-collection'].update([data, data === undefined ? own.state : null], k => [k.text('h2', tr => tr.t('monitoring.topic.collected')),
      ...(data === undefined ? stateNodes(k, own.state === 'shown' ? 'loading' : own.state, retry(`monitoring-topic:${topic}`))
        : [k.field('version', M.topic, data), ...lastCollection(k, data.last_collection)])]);
    panel.policy.update([data], k => [k.text('h2', tr => tr.t('monitoring.policy.title')), ...(data === undefined ? []
      : data.policy === null ? [k.note(tr => tr.t('monitoring.policy.none'), 'no-policy')] : k.all(M.topic.fields.policy, data.policy))]);
    panel.revisions.update([data], k => (data === undefined ? [] : revisionNodes(k, data)));
    const windows = resource(windowsKey), captures = resource(capturesKey);
    panel.windows.update([windowsKey, windows.state, windows.data], k => windowList(k, windows, windowsKey, windowsSlot));
    panel.captures.update([capturesKey, captures.state, captures.data], k => captureList(k, captures, capturesKey, capturesSlot));
    for (const method of TOPIC_HISTORIES) {
      const slot = historySlot(method, topic), [key] = historyRead(method, topic), entry = resource(key);
      panel[`history-${method}`].update([key, entry.state, entry.data], k => [k.text('h2', HISTORY_TITLE[method]),
        nav.link(k, `${METHODS[method]}?topic=${topic}`, HISTORY_LINK[method], `history-${method}`), ...historyList(k, entry, key, slot, method)]);
    }
    const healthEntry = resource('runtime-health'), current = health.okAt !== null && !health.failed && clock.wall() <= health.okAt + bound;
    panel.health.update([topic, health.data, current, healthEntry.state], k => healthNodes(k, healthEntry, current));
    const capability = resource('source-capability:x-recent-search');
    panel.capability.update([capability.state, capability.data], k => capabilityNodes(k, capability));
  }

  let inspected = [null];
  function renderInspector() {
    if (inspector === null) return;
    const key = selection === null ? null : selection.kind === 'window' ? windowKey(selection.id) : `monitoring-assessment:${selection.method}:${selection.id}`;
    const entry = key === null ? null : resource(key), deps = [key, entry?.state, entry?.data];
    if (deps.every((item, index) => Object.is(item, inspected[index]))) return;
    inspected = deps;
    if (key === null) { inspector.inspect(null, null); return; }
    const slot = `window:${selection.id}`, payload = {state: entry.state, data: entry.data, retry: retry(key), nav, page: {cursor: cursorOf(slot), turn: turnPage(slot)}};
    keepingFocus(document.querySelector('[data-evidence-inspector]'), () => inspector.inspect(selection.kind === 'window' ? 'monitoring_window' : 'monitoring_alert', payload));
  }

  // Events ----------------------------------------------------------------------------------------------------------------
  function route() {
    if (closed) return;
    const params = new URLSearchParams(location.search);
    address = readAddress(location.pathname);
    selection = readMonitoringSelection(location.search);
    filter = address.view === 'assessments' ? single(params, 'topic', value => TOPIC_KEY.test(value)) : null;
    const target = address.view === 'topics' ? NEW_TOPIC : address.view === 'topic' ? address.topic : null;
    depth += 1;
    if (form.open !== target) {
      if (form.open !== null) dispatch({type: 'leaveTopic', topic: form.open});
      if (target !== null) dispatch({type: 'openTopic', topic: target});
    }
    // S22: a newly opened window view reads its shared MR5 key again, so that the reducer numbers that read.
    for (const key of investigation.route(address, location.search)) { const entry = resources.get(key); resources.delete(key); entry?.view.close(); }
    sync();
    stream.address(address.view === 'topic' ? address.topic : null, selection?.kind === 'window' ? selection.id : null);
    depth -= 1;
    document.title = `${TITLE[titleKey()](translator)} · Social Marketing Intelligence`;
    render();
  }
  const popstate = () => route();
  const keydown = event => {
    if (event.key !== 'Escape' || event.isComposing || event.keyCode === 229 || form.open === null || !form.topics[form.open]?.confirming) return;
    act('cancelActivation', 'activate');
  };
  const beforeunload = event => {
    if (Object.entries(form.topics).some(([topic, state]) => isDirty(state, topic))) event.preventDefault();
  };
  const unsubscribe = translator.subscribe(() => {
    mount.setAttribute('lang', translator.locale);
    live.replaceChildren();
    for (const part of parts) part.relabel();
    stream.relabel();
    investigation.relabel();
    if (address.view !== null) document.title = `${TITLE[titleKey()](translator)} · Social Marketing Intelligence`;
    render();
  });
  mount.setAttribute('lang', translator.locale);
  events?.addEventListener('popstate', popstate);
  events?.addEventListener('keydown', keydown);
  events?.addEventListener('beforeunload', beforeunload);
  route();
  return Object.freeze({
    route,
    /** The form state of the reducer, for the tests. */
    get state() { return form; },
    /** The interval history panel, for the tests. */
    stream,
    /** The M2 views (S22), for the tests: `state` holds each value that they keep. */
    investigation,
    close() {
      closed = true;
      stream.close();
      investigation.close();
      unsubscribe();
      events?.removeEventListener('popstate', popstate);
      events?.removeEventListener('keydown', keydown);
      events?.removeEventListener('beforeunload', beforeunload);
      for (const entry of resources.values()) entry.view.close();
      resources.clear();
    },
  });
}
