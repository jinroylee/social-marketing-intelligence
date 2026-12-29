/** The discovery operations screen D1 (S16): settings, activation, due tasks, allowance, occurrences, history, route capability,
 * selection basis and runtime health of the registered keyword schedule, mounted on `[data-discovery]` at `/schedules`.
 *
 * Reads go through freshness: DR1 (key `schedule`), DR3 (key `runtime-health`) and the capability read (key
 * `source-capabilities`); a DR2 version detail is one read on selection. The settings form is the pure reducer of
 * `schedule-form.mjs`; this module performs its effects and gives each command one transport handle, so an exact resend sends
 * the same request ID and body. The screen offers an action only when DR1 `allowed_actions` holds it, and it enables each control of
 * the form, the status panel, the activation and the tick only when `offers` of the form state gives it (S16-R4-C4).
 *
 * Every D1 value shows through `discoveryDisplay` with its DISCOVERY_DISPLAY entry; times show in the accounting zone of the
 * schedule with the zone name (UTC for an unconfigured schedule or a zone that `Intl` refuses). Elements hold text nodes only.
 * The task lineage of an occurrence opens in the shared inspector through `?lineage=<task_id>` (workspace.mjs).
 *
 * The mount gives `data-runtime-interval-seconds` (the configured runtime tick interval) and
 * `data-revalidation-interval-seconds`; the screen stale bound of the health panel is 3 × the runtime interval plus the
 * revalidation interval.
 */
import {ERROR, RETRY} from './registry.mjs';
import {DISCOVERY_DISPLAY as D, DISCOVERY_FIELD_TEXT, DISCOVERY_REASON_TEXT, discoveryDisplay, discoveryDisplayAt,
  discoveryDisplayAttributes, discoveryTime, discoveryZoneSupported, isUnreadable} from './catalogs.mjs';
import {CONFLICT_EVENT, INTEGER_FIELDS, canonical, fieldErrors, fieldText, initialForm, isDirty, offers, reduceForm} from './schedule-form.mjs';

const UUID = /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/;
/** The live keyword route: its `activation` facet is the route activation fact of the activation panel (AC8). */
export const LIVE_ROUTE = 'brightdata-tiktok-keyword';
const PATHS = Object.freeze({save: '/schedules/configuration', activate: '/schedules/activation', deactivate: '/schedules/activation',
  tick: '/schedules/tick'});
/** The reducer notices: a finite map, so each key is a literal catalog key. */
const NOTICE_TEXT = Object.freeze({
  'discovery.form.liveBlocksSave': tr => tr.t('discovery.form.liveBlocksSave'),
  'discovery.form.fieldErrors': tr => tr.t('discovery.form.fieldErrors'),
});
const FORM_FIELDS = Object.freeze([['timezone', tr => tr.t('discovery.form.timezone')], ['daily_at', tr => tr.t('discovery.form.dailyAt')],
  ['lookback_days', tr => tr.t('discovery.form.lookbackDays')], ['daily_allowance', tr => tr.t('discovery.form.dailyAllowance')]]);
const KEYWORD_PARTS = Object.freeze([['key', tr => tr.t('discovery.form.key')], ['query', tr => tr.t('discovery.form.query')],
  ['subject_ids', tr => tr.t('discovery.form.subjectIds')]]);
const plain = value => value !== null && typeof value === 'object' && !Array.isArray(value);

/** Classify the envelope of a D1 command as a reducer event. */
export function commandEvent(response) {
  if (response.kind === 'command') return {type: response.data.status === 'duplicate' ? 'duplicate' : 'accepted', receipt: response.data};
  const error = response.error ?? {};
  if (error.retry_kind === RETRY.UNKNOWN_EXTERNAL_RESPONSE) return {type: 'uncertain'};
  const reason = typeof error.reason === 'string' ? error.reason : null;
  if (Number.isSafeInteger(error.current_head)) return {type: CONFLICT_EVENT, currentVersion: error.current_head, reason};
  return {type: 'refused', reason};
}

/** The screen stale bound in ms (AC9): 3 × the runtime interval plus the revalidation interval, both in seconds. */
export function staleBoundMs(runtimeSeconds, revalidationSeconds) {
  return (3 * runtimeSeconds + revalidationSeconds) * 1000;
}

const positive = (text, fallback) => (/^[1-9][0-9]{0,4}$/.test(text ?? '') ? Number(text) : fallback);

export function mountDiscovery({document, api, translator, freshness, history = globalThis.history, events = globalThis.window,
  clock = {wall: () => Date.now()}, newId = (() => { let next = 0; return () => `discovery-${++next}`; })()}) {
  const mount = document.querySelector('[data-discovery]');
  if (!mount) return Object.freeze({route() {}, close() {}});
  const bound = staleBoundMs(positive(mount.getAttribute('data-runtime-interval-seconds'), 60),
    positive(mount.getAttribute('data-revalidation-interval-seconds'), 15));
  let zone = 'UTC', zoneUnsupported = false, closed = false;
  // The translator of every text function: the locale of the shell and the accounting zone of the schedule.
  const tr = Object.freeze(Object.create(translator, {zone: {get: () => zone}}));
  const make = (tag, attributes = {}) => {
    const node = document.createElement(tag);
    for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
    return node;
  };
  /** A fixed punctuation text between two values, as its own element so that each part keeps its place. */
  const mark = text => { const node = make('span'); node.textContent = text; return node; };
  /** A panel: one element whose text functions run again on a locale change. `fill` rebuilds its children and drops their labels.
   * A slot is a panel inside another panel; making a slot of the same name again replaces the old one. */
  const panels = new Map();
  function panel(name, tag = 'section', attributes = {'data-discovery-panel': name}) {
    const node = make(tag, attributes);
    const self = {node, labels: [],
      text(tag, fn, attributes) { const item = make(tag, attributes); item.textContent = fn(tr); self.labels.push([item, fn]); return item; },
      value(tag, kind, value, attributes = {}) {
        const shown = discoveryDisplay(kind, value);
        return self.text(tag, shown.text, {...attributes, ...discoveryDisplayAttributes(shown)});
      },
      /** A labelled D1 value: "label: value" with the value element marked by `data-discovery-value`. */
      field(name, kind, value, label = DISCOVERY_FIELD_TEXT[name], path = name) {
        const row = make('p', {'data-discovery-field': path});
        row.append(self.text('span', label), mark(': '), self.value('span', kind, value, {'data-discovery-value': path}));
        return row;
      },
      button(fn, action, onClick, attributes = {}) {
        const item = self.text('button', fn, {type: 'button', 'data-action': action, ...attributes});
        item.addEventListener('click', onClick);
        return item;
      },
      /** Replace the children; keep the labels of the new elements only (their text functions ran while the arguments were made). */
      fill(...nodes) {
        node.replaceChildren(...nodes);
        self.labels = self.labels.filter(([item]) => { let at = item; while (at && at !== node) at = at.parentNode; return at === node; });
      },
      relabel() { for (const [item, fn] of self.labels) item.textContent = fn(tr); },
    };
    panels.set(name, self);
    return self;
  }
  const names = ['header', 'status', 'form', 'activation', 'tick', 'allowance', 'occurrences', 'history', 'capability', 'basis', 'health'];
  for (const name of names) panel(name);
  mount.replaceChildren(...names.map(name => panels.get(name).node));
  const P = name => panels.get(name);
  const slot = (name, tag, attributes) => panel(name, tag, attributes).node;
  const setLang = () => mount.setAttribute('lang', translator.locale);
  setLang();

  // State: the newest DR1 read (by read sequence and version), the form reducer state, and the DR3 and capability results.
  let schedule = null, scheduleSeq = -1, readError = false;
  let form = initialForm({version: 0, current: null, defaults: {}, allowed_actions: []}, 0, translator.locale);
  const handles = new Map();
  let health = {data: null, okAt: null, failed: false};
  let capability = {state: 'pending', data: null};
  let detail = null, conflictReason = null;
  const confirmations = {activate: false, deactivate: false};

  const at = (kind, value, ...path) => discoveryDisplayAt(kind, value, path);
  const allowed = action => form.allowed.includes(action);
  const enable = on => (on ? {} : {disabled: ''});
  const operator = () => schedule?.schedule_operator === true;

  function setZone() {
    const stored = schedule?.accounting_timezone;
    const name = typeof stored === 'string' ? stored : 'UTC';
    zoneUnsupported = !discoveryZoneSupported(name);
    zone = zoneUnsupported ? 'UTC' : name;
  }

  function adopt(seq, read) {
    if (seq <= scheduleSeq || (schedule !== null && !(read.version >= schedule.version))) return false;
    schedule = read;
    scheduleSeq = seq;
    readError = false;
    setZone();
    return true;
  }

  // The reducer and its effects.
  function dispatch(event) {
    if (closed) return;
    const previous = form;
    if (event.type === CONFLICT_EVENT) conflictReason = event.reason;
    const {state, effects} = reduceForm(form, event);
    form = state;
    for (const effect of effects) perform(effect);
    renderStatus();
    if (event.type === 'edit') renderFieldErrors();
    else if (formChanged(previous, form)) renderForm();
    renderActions();
  }
  /** Whether the form must be built again: an edit only updates its error marks, so the typed text and the caret stay. */
  const formChanged = (a, b) => canonical([a.edited, a.texts, a.stored, a.allowed]) !== canonical([b.edited, b.texts, b.stored, b.allowed]);

  function perform(effect) {
    if (effect.kind === 'read') {
      api.read('/schedules').then(response => {
        if (closed) return;
        if (response.kind !== 'read') { dispatch({type: 'readFailed', seq: effect.seq}); return; }
        const read = {...response.data, allowed_actions: response.allowed_actions};
        if (adopt(effect.seq, read)) renderSchedule();
        dispatch({type: 'loaded', seq: effect.seq, read});
      });
      return;
    }
    let handle = handles.get(effect.requestId);
    if (!handle) {
      handle = api.command(PATHS[effect.command], {expectedHead: effect.body.expected_head, payload: effect.body.payload});
      handles.set(effect.requestId, handle);
    }
    api.request(handle).then(response => { if (!closed) dispatch(commandEvent(response)); });
  }

  // Rendering.
  function renderSchedule() {
    renderHeader();
    renderStatus();
    renderForm();
    renderActivation();
    renderTick();
    renderAllowance();
    renderOccurrences();
    renderHistory();
    renderBasis();
    renderHealth();
    renderActions();
  }

  function renderHeader() {
    const p = P('header');
    if (schedule === null) {
      p.fill(p.text('p', readError ? (t => t.t('discovery.error.read')) : (t => t.t('discovery.loading')), {'data-discovery-loading': ''}));
      return;
    }
    const nodes = [p.text('h2', t => t.t('discovery.title'))];
    nodes.push(schedule.mode === null ? p.text('p', t => t.t('discovery.mode.none'), {'data-discovery-mode': ''})
      : p.value('p', D.schedule.fields.mode, schedule.mode, {'data-discovery-mode': ''}));
    nodes.push(p.field('version', D.schedule.fields.version, schedule.version),
      p.field('last_tick_at', D.schedule.fields.last_tick_at, schedule.last_tick_at));
    if (zoneUnsupported) nodes.push(p.text('p', t => t.t('discovery.time.zoneUnsupported'), {'data-discovery-zone-note': ''}));
    if (!operator()) nodes.push(p.text('p', t => t.t('discovery.operatorRequired'), {'data-discovery-operator-required': ''}));
    p.fill(...nodes);
  }

  function renderStatus() {
    const p = P('status');
    if (schedule === null) { p.fill(); return; }
    const nodes = [], offer = offers(form);
    if (form.notice && Object.hasOwn(NOTICE_TEXT, form.notice)) nodes.push(p.text('p', NOTICE_TEXT[form.notice], {'data-discovery-notice': form.notice}));
    if (isDirty(form) && form.stored.version !== form.base_version) {
      nodes.push(p.text('p', t => t.t('discovery.form.newerVersion', {version: String(form.stored.version)}), {'data-discovery-newer': ''}));
    }
    if (form.in_flight) nodes.push(p.text('p', t => t.t('discovery.command.pending'), {'data-discovery-pending': form.in_flight.kind}));
    if (form.uncertain) {
      nodes.push(p.text('p', t => t.t('discovery.command.uncertain'), {'data-discovery-uncertain': form.uncertain.kind}));
      if (form.check === 'failed') nodes.push(p.text('p', t => t.t('discovery.command.checkFailed'), {'data-discovery-check-failed': ''}));
      nodes.push(p.button(t => t.t('discovery.command.checkSaved'), 'checkSaved', () => dispatch({type: 'checkSaved'}), enable(offer.checkSaved)));
      nodes.push(p.button(t => t.t('discovery.command.resend'), 'resend', () => dispatch({type: 'resend'}), enable(offer.resend)));
    }
    if (form.conflict) {
      const version = String(form.conflict.current_version ?? '');
      if (conflictReason !== null && Object.hasOwn(DISCOVERY_REASON_TEXT, conflictReason)) {
        nodes.push(p.value('p', D.error.fields.reason, conflictReason, {'data-discovery-conflict-reason': ''}));
      }
      // R3: while a command result is not known, the conflict text stays and its actions are not shown.
      const actions = !form.uncertain;
      if (form.conflict.kind === 'save') {
        nodes.push(p.text('p', t => t.t('discovery.form.conflict', {version}), {'data-discovery-conflict': 'save'}));
        if (actions) {
          nodes.push(p.button(t => t.t('discovery.form.loadCurrent'), 'loadCurrent', () => dispatch({type: 'loadCurrent'}), enable(offer.loadCurrent)),
            p.button(t => t.t('discovery.form.keepMine'), 'keepMine', () => dispatch({type: 'keepMine', requestId: newId()}), enable(offer.keepMine)));
        }
      } else {
        nodes.push(p.text('p', t => t.t('discovery.command.conflict', {version}), {'data-discovery-conflict': form.conflict.kind}));
        if (actions) nodes.push(p.button(t => t.t('discovery.command.reload'), 'reload', () => dispatch({type: 'reload'}), enable(offer.reload)));
      }
      if (form.conflict.read === 'failed') nodes.push(p.text('p', t => t.t('discovery.error.read'), {'data-discovery-read-failed': ''}));
    }
    if (form.result) nodes.push(...resultNodes(p, form.result));
    p.fill(...nodes);
  }

  function resultNodes(p, result) {
    if (result.status === 'refused') {
      const known = typeof result.reason === 'string' && Object.hasOwn(DISCOVERY_REASON_TEXT, result.reason);
      return [known ? p.value('p', D.error.fields.reason, result.reason, {'data-discovery-result': 'refused'})
        : p.text('p', t => t.t('discovery.error.generic'), {'data-discovery-result': 'refused'})];
    }
    const receipt = result.receipt;
    const nodes = [p.value('p', D.receipt.fields.status, receipt.status, {'data-discovery-result': receipt.status})];
    if (result.kind === 'tick') {
      const created = Array.isArray(receipt.created_occurrence_ids) ? String(receipt.created_occurrence_ids.length) : '0';
      nodes.push(p.text('p', t => t.t('discovery.tick.created', {count: created}), {'data-discovery-tick-created': created}));
      if (Number.isSafeInteger(receipt.missed_days_not_replayed)) {
        const missed = String(receipt.missed_days_not_replayed);
        nodes.push(p.text('p', t => t.t('discovery.tick.missed', {count: missed}), {'data-discovery-tick-missed': missed}));
      }
      if (receipt.no_occurrence_reason !== null) {
        nodes.push(p.value('p', D.receipt.fields.no_occurrence_reason, receipt.no_occurrence_reason, {'data-discovery-no-occurrence': ''}));
      }
    }
    return nodes;
  }

  function renderForm() {
    const p = P('form');
    if (schedule === null) { p.fill(); return; }
    const disabled = !operator() ? {disabled: ''} : {};
    const offer = offers(form);
    const nodes = [p.text('h3', t => t.t('discovery.settings.title')), p.text('p', t => t.t('discovery.settings.independentNote')),
      p.value('p', D.schedule.fields.cadence, schedule.cadence, {'data-discovery-value': 'cadence'}),
      p.text('p', t => t.t('discovery.settings.dayBoundary')), p.text('p', t => t.t('discovery.settings.timezoneFixed'))];
    const document_ = form.stored.document;
    for (const [field, label] of FORM_FIELDS) {
      const row = make('p', {'data-discovery-form-field': field});
      const name = `discovery-${field}`;
      let input;
      if (field === 'timezone') {
        input = make('select', {id: name, 'data-field': field, ...disabled, ...(form.stored.version >= 1 ? {disabled: ''} : {})});
        const zones = Array.isArray(schedule.accounting_timezones) ? schedule.accounting_timezones.filter(item => typeof item === 'string') : [];
        for (const item of zones) { const option = make('option', {value: item}); option.textContent = item; input.append(option); }
      } else {
        input = make('input', {id: name, type: 'text', 'data-field': field, ...disabled, ...(field in INTEGER_FIELDS ? {inputmode: 'numeric'} : {})});
      }
      const shown = fieldText(form, field);
      input.value = typeof shown === 'string' || typeof shown === 'number' ? String(shown) : '';
      input.addEventListener(field === 'timezone' ? 'change' : 'input', () => dispatch({type: 'edit', field, value: input.value}));
      row.append(p.text('label', label, {for: name}), input);
      if (isUnreadable(document_[field])) row.append(p.text('span', t => t.t('discovery.form.unreadable'), {'data-discovery-unreadable': field}));
      row.append(slot(`form.error.${field}`, 'span', {'data-discovery-field-error': field}));
      nodes.push(row);
    }
    nodes.push(p.text('h4', t => t.t('discovery.form.keywords')), p.text('p', t => t.t('discovery.form.keywordsHelp')),
      p.text('p', t => t.t('discovery.form.keepKey')), p.text('p', t => t.t('discovery.form.emptyPauses')));
    const keywords = Array.isArray(form.edited.keywords) ? form.edited.keywords : [];
    const storedKeywords = Array.isArray(document_.keywords) ? document_.keywords : [];
    if (isUnreadable(document_.keywords)) nodes.push(p.text('p', t => t.t('discovery.form.unreadable'), {'data-discovery-unreadable': 'keywords'}));
    keywords.forEach((keyword, index) => {
      const row = make('fieldset', {'data-keyword-row': String(index)});
      for (const [part, label] of KEYWORD_PARTS) {
        const name = `discovery-keyword-${index}-${part}`;
        const input = make(part === 'subject_ids' ? 'textarea' : 'input', {id: name, 'data-keyword-part': part, ...disabled});
        const value = plain(keyword) ? keyword[part] : undefined;
        input.value = part === 'subject_ids' ? (Array.isArray(value) ? value.filter(item => typeof item === 'string').join('\n') : '')
          : typeof value === 'string' ? value : '';
        input.addEventListener('input', () => dispatch({type: 'edit', field: 'keywords', index, part, value: input.value}));
        row.append(p.text('label', label, {for: name}), input);
      }
      const stored = storedKeywords[index];
      if (!form.fields_touched.includes('keywords') && plain(stored) && Array.isArray(stored.subject_ids)
          && stored.subject_ids.some(item => typeof item === 'string' && item.includes('\n'))) {
        row.append(p.text('p', t => t.t('discovery.form.subjectLineBreak'), {'data-discovery-line-break': String(index)}));
      }
      row.append(p.button(t => t.t('discovery.form.removeKeyword'), 'removeKeyword', () => dispatch({type: 'removeKeyword', index}), disabled));
      nodes.push(row);
    });
    if (offer.addKeyword) nodes.push(p.button(t => t.t('discovery.form.addKeyword'), 'addKeyword', () => dispatch({type: 'addKeyword'}), disabled));
    nodes.push(slot('form.save', 'span', {'data-discovery-save-slot': ''}));
    p.fill(...nodes);
    renderFieldErrors();
  }

  function renderFieldErrors() {
    const errors = fieldErrors(form);
    for (const field of Object.keys(INTEGER_FIELDS)) {
      const p = P(`form.error.${field}`);
      if (!p) continue;
      p.fill(...(errors[field] ? [p.text('span', t => t.t('discovery.form.integerRequired'), {'data-discovery-integer-error': field})] : []));
    }
  }

  /** The command controls: each shows when `allowed_actions` holds its action, and it is enabled only when `offers` gives it. */
  function renderActions() {
    if (schedule === null || closed) return;
    const offer = offers(form);
    const save = P('form.save');
    if (save) {
      if (allowed('configure_schedule')) {
        save.fill(save.button(t => t.t('discovery.form.save'), 'save', () => dispatch({type: 'save', requestId: newId()}), enable(offer.save)));
      } else if (operator() && schedule.version >= 1) {
        save.fill(save.text('p', t => t.t('discovery.form.liveBlocksSave'), {'data-discovery-live-blocks-save': ''}));
      } else save.fill();
    }
    renderActivationControls(offer);
    renderTickControls(offer);
  }

  function renderActivation() {
    const p = P('activation');
    if (schedule === null) { p.fill(); return; }
    const nodes = [p.text('h3', t => t.t('discovery.activation.title'))];
    const mode = schedule.mode;
    if (mode === null) {
      const row = make('p', {'data-discovery-field': 'mode'});
      row.append(p.text('span', t => t.t('discovery.activation.recordedMode')), mark(': '),
        p.text('span', t => t.t('discovery.mode.none'), {'data-discovery-value': 'mode'}));
      nodes.push(row);
    } else nodes.push(p.field('mode', D.schedule.fields.mode, mode, t => t.t('discovery.activation.recordedMode')));
    nodes.push(p.text('p', mode === 'live' ? (t => t.t('discovery.activation.liveNote')) : (t => t.t('discovery.activation.offlineNote')),
      {'data-discovery-activation-note': mode === 'live' ? 'live' : 'offline'}));
    nodes.push(p.text('p', t => t.t('discovery.activation.recordNote')));
    if (mode === 'live' && schedule.live_authority?.state === 'out_of_date') {
      nodes.push(p.text('p', t => t.t('discovery.activation.outOfDate'), {'data-discovery-out-of-date': ''}),
        p.value('p', D.schedule.fields.live_authority.fields.reason, schedule.live_authority.reason, {'data-discovery-out-of-date-reason': ''}),
        p.text('p', t => t.t('discovery.activation.outOfDateRecovery')));
    } else {
      nodes.push(p.field('live_authority', D.schedule.fields.live_authority.fields.state, schedule.live_authority?.state));
    }
    // The activation facet of the live keyword route (AC3 slot).
    const facet = make('p', {'data-discovery-route-facet': ''});
    facet.append(p.text('span', t => t.t('discovery.activation.routeFacet')), mark(': '));
    if (capability.state === 'unconfigured') facet.append(p.text('span', t => t.t('discovery.activation.facetUnavailable'), {'data-discovery-value': 'facet'}));
    else if (capability.state === 'read') {
      const route = (Array.isArray(capability.data?.routes) ? capability.data.routes : []).find(item => plain(item) && item.route_id === LIVE_ROUTE);
      facet.append(route ? p.value('span', D.capability.fields.readiness.fields.activation, route.readiness?.activation, {'data-discovery-value': 'facet'})
        : p.text('span', t => t.t('discovery.activation.facetRouteAbsent'), {'data-discovery-value': 'facet'}));
    } else facet.append(p.text('span', t => t.t('discovery.loading'), {'data-discovery-value': 'facet'}));
    nodes.push(facet);
    // The schedule component switch of the runtime instances, with their state.
    const instances = Array.isArray(health.data?.instances) ? health.data.instances : [];
    if (!instances.length) nodes.push(p.text('p', t => t.t('discovery.activation.noInstance'), {'data-discovery-switch': 'none'}));
    switchLines(instances).forEach(({instance, count}, index) => {
      const row = make('p', {'data-discovery-switch': String(index)});
      row.append(p.text('span', t => t.t('discovery.activation.runtimeSwitch')), mark(': '),
        p.value('span', D.health.fields.instances.item.fields.components.fields.schedule.fields.enabled,
          discoveryPart(instance, 'components', 'schedule', 'enabled')), mark(' ('),
        p.value('span', D.health.fields.instances.item.fields.state, discoveryPart(instance, 'state')), mark(')'));
      if (!healthCurrent() || discoveryPart(instance, 'state') !== 'running') row.append(mark(' '), lastRecorded(p, instance));
      if (count > 1) row.append(mark(' '), p.text('span', t => t.t('discovery.activation.stoppedCount', {count})));
      nodes.push(row);
    });
    nodes.push(slot('activation.controls', 'span', {'data-discovery-activation-slot': ''}));
    p.fill(...nodes);
    renderActions();
  }

  function renderActivationControls(offer) {
    const p = P('activation.controls');
    if (!p) return;
    p.fill();
    if (!allowed('change_activation')) return;
    const kind = schedule.mode === 'offline' ? 'activate' : schedule.mode === 'live' || isUnreadable(schedule.mode) ? 'deactivate' : null;
    if (kind === null) return;
    const box = make('input', {type: 'checkbox', id: 'discovery-confirm', 'data-field': 'confirm'});
    box.checked = confirmations[kind];
    const action = p.button(kind === 'activate' ? (t => t.t('discovery.activation.activate')) : (t => t.t('discovery.activation.deactivate')),
      kind, () => {
        if (!confirmations[kind]) return;
        confirmations[kind] = false;
        dispatch({type: kind, requestId: newId()});
      }, enable(offer[kind] && confirmations[kind]));
    box.addEventListener('change', () => {
      confirmations[kind] = box.checked === true;
      if (confirmations[kind] && offer[kind]) action.removeAttribute('disabled');
      else action.setAttribute('disabled', '');
    });
    const label = p.text('label', t => t.t('discovery.activation.confirm'), {for: 'discovery-confirm'});
    p.fill(box, label, action);
  }

  function renderTick() {
    const p = P('tick');
    if (schedule === null) { p.fill(); return; }
    const nodes = [p.text('h3', t => t.t('discovery.tick.title')), p.text('p', t => t.t('discovery.tick.note')),
      p.value('p', D.schedule.fields.catch_up, schedule.catch_up, {'data-discovery-value': 'catch_up'})];
    if (schedule.version === 0) nodes.push(p.text('p', t => t.t('discovery.tick.unconfigured'), {'data-discovery-tick-unconfigured': ''}));
    nodes.push(slot('tick.controls', 'span', {'data-discovery-tick-slot': ''}));
    p.fill(...nodes);
  }

  function renderTickControls(offer) {
    const p = P('tick.controls');
    if (!p) return;
    p.fill(...(allowed('tick_schedule')
      ? [p.button(t => t.t('discovery.tick.action'), 'tick', () => dispatch({type: 'tick', requestId: newId()}), enable(offer.tick))] : []));
  }

  function renderAllowance() {
    const p = P('allowance');
    if (schedule === null) { p.fill(); return; }
    const allowance = at(D.schedule, schedule, 'defaults', 'daily_allowance'), limit = at(D.schedule, schedule, 'keyword_limit');
    const nodes = [p.text('h3', t => t.t('discovery.allowance.title')),
      p.text('p', t => t.t('discovery.allowance.defaultNote', {allowance: allowance.text(t), limit: limit.text(t)}), {'data-discovery-default-note': ''}),
      p.text('p', t => t.t('discovery.allowance.notThroughput')), p.text('p', t => t.t('discovery.allowance.atomicNote')),
      p.text('p', t => t.t('discovery.allowance.fewerRecords')), p.text('p', t => t.t('discovery.allowance.independent'))];
    const value = schedule.allowance;
    if (value === null || value === undefined) nodes.push(p.text('p', t => t.t('discovery.allowance.unconfigured'), {'data-discovery-allowance-empty': ''}));
    else {
      const kind = D.schedule.fields.allowance;
      for (const name of Object.keys(kind.fields)) nodes.push(p.field(name, kind.fields[name], plain(value) ? value[name] : value, undefined, `allowance.${name}`));
    }
    p.fill(...nodes);
  }

  function renderOccurrences() {
    const p = P('occurrences');
    if (schedule === null) { p.fill(); return; }
    const nodes = [p.text('h3', t => t.t('discovery.occurrence.title'))];
    const items = Array.isArray(schedule.occurrences) ? schedule.occurrences : [];
    const kind = D.schedule.fields.occurrences.item;
    if (!items.length) nodes.push(p.text('p', t => t.t('discovery.occurrence.empty'), {'data-discovery-occurrences-empty': ''}));
    const list = make('ul');
    for (const item of items) {
      const row = make('li', {'data-occurrence': ''});
      row.append(p.field('accounting_day', kind.fields.accounting_day, discoveryPart(item, 'accounting_day'), t => t.t('discovery.occurrence.accountingDay')),
        p.field('keyword_key', kind.fields.keyword_key, discoveryPart(item, 'keyword_key'), t => t.t('discovery.occurrence.keywordKey')),
        p.field('configuration_version', kind.fields.configuration_version, discoveryPart(item, 'configuration_version'),
          t => t.t('discovery.occurrence.configurationVersion')),
        p.field('status', kind.fields.status, discoveryPart(item, 'status'), undefined, 'occurrence.status'),
        p.field('reason', kind.fields.reason, discoveryPart(item, 'reason'), undefined, 'occurrence.reason'),
        p.field('recorded_at', kind.fields.recorded_at, discoveryPart(item, 'recorded_at'), undefined, 'occurrence.recorded_at'));
      // The field paths are `occurrence.task_*`: E62 (S13) keeps the agent tool name of the task status read out of the source.
      const linked = discoveryPart(item, 'task');
      if (plain(linked) && typeof linked.task_id === 'string' && UUID.test(linked.task_id)) {
        const taskKind = kind.fields.task.fields;
        row.append(p.field('status', taskKind.status, linked.status, undefined, 'occurrence.task_status'));
        row.append(linked.outcome === null
          ? p.text('p', t => t.t('discovery.occurrence.outcomePending'), {'data-discovery-field': 'occurrence.task_outcome'})
          : p.field('outcome', taskKind.outcome, linked.outcome, undefined, 'occurrence.task_outcome'));
        row.append(p.text('a', t => t.t('discovery.occurrence.openTask'), {href: `/tasks/${linked.task_id}`, 'data-occurrence-task': linked.task_id}));
        row.append(p.button(t => t.t('discovery.occurrence.inspectLineage'), 'inspectLineage',
          () => history.pushState(null, '', `?lineage=${linked.task_id}`), {'data-occurrence-lineage': linked.task_id}));
      }
      list.append(row);
    }
    nodes.push(list);
    if (schedule.occurrences_truncated === true) {
      const shown = String(items.length), count = at(D.schedule, schedule, 'occurrence_count');
      nodes.push(p.text('p', t => t.t('discovery.occurrence.truncated', {shown, count: count.text(t)}), {'data-discovery-occurrences-truncated': ''}));
    }
    p.fill(...nodes);
  }

  function renderHistory() {
    const p = P('history');
    if (schedule === null) { p.fill(); return; }
    const nodes = [p.text('h3', t => t.t('discovery.history.title'))];
    const items = Array.isArray(schedule.configurations) ? schedule.configurations : [];
    const kind = D.schedule.fields.configurations.item;
    if (!items.length) nodes.push(p.text('p', t => t.t('discovery.history.empty'), {'data-discovery-history-empty': ''}));
    const list = make('ul');
    for (const item of items) {
      const row = make('li', {'data-configuration': ''});
      for (const name of Object.keys(kind.fields)) row.append(p.field(name, kind.fields[name], discoveryPart(item, name), undefined, `configuration.${name}`));
      const version = discoveryPart(item, 'version');
      if (Number.isSafeInteger(version) && version >= 1) {
        row.append(p.button(t => t.t('discovery.history.open'), 'openVersion', () => openVersion(version), {'data-configuration-version': String(version)}));
      }
      list.append(row);
    }
    nodes.push(list);
    if (schedule.configurations_truncated === true) {
      const shown = String(items.length), count = at(D.schedule, schedule, 'configuration_count');
      nodes.push(p.text('p', t => t.t('discovery.history.truncated', {shown, count: count.text(t)}), {'data-discovery-history-truncated': ''}));
    }
    nodes.push(slot('history.detail', 'div', {'data-discovery-version-detail': ''}));
    p.fill(...nodes);
    renderDetail();
  }

  function openVersion(version) {
    const token = {version};
    detail = {token, state: 'pending'};
    renderDetail();
    api.read(`/schedules/configurations/${version}`).then(response => {
      if (closed || detail?.token !== token) return;
      detail = response.kind === 'read' ? {token, state: 'read', data: response.data} : {token, state: 'failed', reason: response.error?.reason ?? null};
      renderDetail();
    });
  }

  function renderDetail() {
    const p = P('history.detail');
    if (!p || detail === null) return;
    const nodes = [p.text('h4', t => t.t('discovery.history.detail'))];
    if (detail.state === 'pending') nodes.push(p.text('p', t => t.t('discovery.loading')));
    else if (detail.state === 'failed') {
      const known = typeof detail.reason === 'string' && Object.hasOwn(DISCOVERY_REASON_TEXT, detail.reason);
      nodes.push(known ? p.value('p', D.error.fields.reason, detail.reason) : p.text('p', t => t.t('discovery.error.generic')));
    } else {
      for (const name of Object.keys(D.configuration.fields)) {
        nodes.push(p.field(name, D.configuration.fields[name], discoveryPart(detail.data, name), undefined, `detail.${name}`));
      }
    }
    p.fill(...nodes);
  }

  function renderCapability() {
    const p = P('capability');
    const nodes = [p.text('h3', t => t.t('discovery.capability.title'))];
    if (capability.state === 'unconfigured') nodes.push(p.text('p', t => t.t('discovery.capability.configurationRequired'), {'data-discovery-capability-unconfigured': ''}));
    else if (capability.state === 'failed') nodes.push(p.text('p', t => t.t('discovery.error.generic'), {'data-discovery-capability-failed': ''}));
    else if (capability.state === 'pending') nodes.push(p.text('p', t => t.t('discovery.loading')));
    else {
      const kind = D.capability;
      for (const route of Array.isArray(capability.data?.routes) ? capability.data.routes : []) {
        const row = make('div', {'data-capability-route': plain(route) && typeof route.route_id === 'string' ? route.route_id : ''});
        for (const name of ['label', 'route_id', 'operations', 'task_integration']) row.append(p.field(name, kind.fields[name], discoveryPart(route, name), undefined, `route.${name}`));
        const readiness = kind.fields.readiness.fields, facets = discoveryPart(route, 'readiness');
        for (const name of ['installed', 'configuration', 'permission', 'access', 'activation', 'manifest_check']) {
          row.append(p.field(name, readiness[name], discoveryPart(facets, name), undefined, `readiness.${name}`));
        }
        const missing = discoveryPart(facets, 'missing_prerequisites');
        const list = make('ul', {'data-discovery-field': 'readiness.missing_prerequisites'});
        list.append(p.text('span', DISCOVERY_FIELD_TEXT.missing_prerequisites));
        if (Array.isArray(missing)) for (const item of missing) list.append(p.value('li', readiness.missing_prerequisites.item, item, {'data-prerequisite': ''}));
        else list.append(p.value('li', readiness.missing_prerequisites, missing));
        row.append(list);
        nodes.push(row);
      }
    }
    p.fill(...nodes);
  }

  function renderBasis() {
    const p = P('basis');
    if (schedule === null) { p.fill(); return; }
    const nodes = [p.text('h3', t => t.t('discovery.basis.title'))];
    const basis = schedule.route_basis, kind = D.schedule.fields.route_basis;
    if (basis === null || basis === undefined) nodes.push(p.text('p', t => t.t('discovery.basis.unconfigured'), {'data-discovery-basis-empty': ''}));
    else for (const name of Object.keys(kind.fields)) nodes.push(p.field(name, kind.fields[name], discoveryPart(basis, name), undefined, `basis.${name}`));
    p.fill(...nodes);
  }

  /** The health panel is current when the last DR3 read succeeded within the screen stale bound (AC9). */
  const healthCurrent = () => health.okAt !== null && !health.failed && clock.wall() <= health.okAt + bound;

  function lastRecorded(p, instance) {
    const heartbeat = discoveryDisplayAt(D.health.fields.instances.item, instance, ['heartbeat_at']);
    return p.text('span', t => t.t('discovery.health.lastRecorded', {time: heartbeat.text(t)}), {'data-discovery-last-recorded': ''});
  }

  function renderHealth() {
    if (closed) return;
    const p = P('health');
    const nodes = [p.text('h3', t => t.t('discovery.health.title'))];
    const data = health.data, current = healthCurrent();
    if (data === null) {
      nodes.push(p.text('p', health.failed ? (t => t.t('discovery.error.read')) : (t => t.t('discovery.loading')), {'data-discovery-health-empty': ''}));
      p.fill(...nodes);
      return;
    }
    if (!current) {
      const checked = discoveryDisplayAt(D.health, data, ['checked_at']);
      nodes.push(p.text('p', t => t.t('discovery.health.notCurrent', {time: checked.text(t)}), {'data-discovery-health-not-current': ''}));
    }
    const kind = D.health.fields.instances.item;
    const instances = Array.isArray(data.instances) ? data.instances : [];
    if (!instances.length) nodes.push(p.text('p', t => t.t('discovery.health.empty'), {'data-discovery-instances-empty': ''}));
    for (const instance of instances) {
      const running = current && discoveryPart(instance, 'state') === 'running';
      const row = make('div', {'data-runtime-instance': '', 'data-instance-current': running ? 'true' : 'false'});
      row.append(p.field('state', kind.fields.state, discoveryPart(instance, 'state'), undefined, 'instance.state'));
      if (!running) row.append(lastRecorded(p, instance));
      for (const name of ['instance_id', 'automation_id', 'started_at', 'heartbeat_at', 'last_tick_at', 'last_successful_tick_at', 'stopped_at']) {
        row.append(p.field(name, kind.fields[name], discoveryPart(instance, name), undefined, `instance.${name}`));
      }
      if (running) row.append(p.field('next_due', kind.fields.next_due, discoveryPart(instance, 'next_due'), undefined, 'instance.next_due'));
      const components = discoveryPart(instance, 'components');
      for (const [name, component] of Object.entries(kind.fields.components.fields)) {
        const value = discoveryPart(components, name);
        const box = make('div', {'data-runtime-component': name});
        box.append(p.text('span', DISCOVERY_FIELD_TEXT[name]));
        for (const part of ['enabled', 'state', 'reason', 'last_attempt_at', 'last_success_at']) {
          box.append(p.field(part, component.fields[part], discoveryPart(value, part), undefined, `component.${part}`));
        }
        if (running) box.append(p.field('next_due', component.fields.next_due, discoveryPart(value, 'next_due'), undefined, 'component.next_due'));
        else box.append(lastRecorded(p, instance));
        row.append(box);
      }
      nodes.push(row);
    }
    if (current) nodes.push(p.field('next_due', D.health.fields.next_due, data.next_due, undefined, 'health.next_due'));
    nodes.push(p.field('instance_count', D.health.fields.instance_count, data.instance_count),
      p.field('instances_truncated', D.health.fields.instances_truncated, data.instances_truncated),
      p.field('checked_at', D.health.fields.checked_at, data.checked_at));
    if (data.maintenance !== null && data.maintenance !== undefined) nodes.push(p.field('maintenance', D.health.fields.maintenance, data.maintenance));
    p.fill(...nodes);
  }

  renderSchedule();
  renderCapability();
  renderHealth();

  // DR1 through freshness: each read takes its sequence number from the reducer first.
  async function readSchedule({signal}) {
    renderHealth();
    const started = reduceForm(form, {type: 'readStarted'});
    form = started.state;
    const seq = started.effects[0].seq;
    const response = await api.read('/schedules', {signal});
    if (response.kind !== 'read') {
      readError = schedule === null;
      dispatch({type: 'readFailed', seq});
      renderSchedule();
      return response;
    }
    return {...response, data: {seq, read: {...response.data, allowed_actions: response.allowed_actions}}};
  }
  const scheduleView = freshness.open({key: 'schedule', read: readSchedule,
    show: ({seq, read}) => { if (adopt(seq, read)) renderSchedule(); dispatch({type: 'loaded', seq, read}); },
    withhold: () => { dispatch({type: 'withheld'}); if (schedule === null) renderSchedule(); }});

  async function readHealth({signal}) {
    renderHealth();
    const response = await api.read('/runtime/health', {signal});
    if (response.kind !== 'read') { health = {...health, failed: true}; renderHealth(); renderActivation(); }
    return response;
  }
  const healthView = freshness.open({key: 'runtime-health', read: readHealth,
    show: data => { health = {data, okAt: clock.wall(), failed: false}; renderHealth(); renderActivation(); },
    withhold: () => renderHealth()});

  async function readCapabilities({signal}) {
    renderHealth();
    const response = await api.read('/source-capabilities', {signal});
    if (response.kind !== 'read') {
      capability = {state: response.error?.code === ERROR.CONFIGURATION_REQUIRED ? 'unconfigured' : 'failed', data: null};
      renderCapability();
      renderActivation();
    }
    return response;
  }
  const capabilityView = freshness.open({key: 'source-capabilities', read: readCapabilities,
    show: data => { capability = {state: 'read', data}; renderCapability(); renderActivation(); },
    withhold: () => renderCapability()});
  for (const view of [scheduleView, healthView, capabilityView]) view.refresh();


  // A dirty form asks before the page leaves (S16-Q6); the client keeps no browser storage.
  const beforeUnload = event => { if (isDirty(form)) event.preventDefault(); };
  const navigated = () => dispatch({type: 'navigated'});
  events?.addEventListener('beforeunload', beforeUnload);
  for (const name of ['smi:navigation', 'popstate', 'pageshow']) events?.addEventListener(name, navigated);
  const unsubscribe = translator.subscribe(locale => {
    setLang();
    dispatch({type: 'localeChanged', locale});
    for (const item of panels.values()) item.relabel();
  });

  return Object.freeze({
    route() {},
    get form() { return form; },
    close() {
      if (closed) return;
      closed = true;
      unsubscribe();
      events?.removeEventListener('beforeunload', beforeUnload);
      for (const name of ['smi:navigation', 'popstate', 'pageshow']) events?.removeEventListener(name, navigated);
      for (const view of [scheduleView, healthView, capabilityView]) view.close();
    },
  });
}

/** The switch lines of the activation panel (D1 AC4), each `{instance, count}`, in the order of the first instance of each line.
 * The stopped instances with an equal schedule switch value share one line, and `instance` is the one with the newest "last recorded"
 * time. Each other instance has its own line, also a stopped one whose switch value or "last recorded" time cannot be read. */
function switchLines(instances) {
  const lines = [], shared = new Map();
  for (const instance of instances) {
    const enabled = discoveryPart(instance, 'components', 'schedule', 'enabled'), recorded = discoveryPart(instance, 'heartbeat_at');
    const shares = discoveryPart(instance, 'state') === 'stopped' && typeof enabled === 'boolean' && discoveryTime(recorded, 'UTC') !== null;
    const line = shares ? shared.get(enabled) : undefined;
    if (line) {
      line.count++;
      if (new Date(recorded) > new Date(discoveryPart(line.instance, 'heartbeat_at'))) line.instance = instance;
      continue;
    }
    const first = {instance, count: 1};
    lines.push(first);
    if (shares) shared.set(enabled, first);
  }
  return lines;
}

/** The value at `path` below `value`; an unreadable parent gives the unreadable value, a missing key undefined. */
function discoveryPart(value, ...path) {
  for (const key of path) {
    if (isUnreadable(value)) return value;
    value = plain(value) ? value[key] : undefined;
  }
  return value;
}
