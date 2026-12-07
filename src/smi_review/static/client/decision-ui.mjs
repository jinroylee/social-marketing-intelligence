/** Shared parts of the campaign decision screens: the URL query, text-only regions,
 * form controls and the command flow (S12 AC13).
 *
 * Regions build nodes with createElement/textContent only. Translated labels are
 * functions from the finite maps; `relabel` re-runs them on a locale change and does
 * not touch controls, so draft values, request IDs and selections stay unchanged.
 */
import {ERROR, RETRY} from './registry.mjs';
import {errorText} from './i18n.mjs';
import {reasonText} from './catalogs.mjs';
import {LABEL} from './decision-text.mjs';

const UUID = /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/;
const CODE = /^[a-z0-9][a-z0-9_.:-]{0,199}$/;
export const VIEWS = Object.freeze(['new-brief', 'edit-brief', 'interpretation', 'comparison', 'shortlist', 'offer']);
/** The query keys that select a decision screen; `locale` and `candidate` belong to the shell and the workspace. */
export const DECISION_KEYS = Object.freeze(['view', 'campaign', 'brief', 'interpretation', 'comparison', 'shortlist', 'offer']);

/** Read the decision query: each ID key is a canonical UUID, 'invalid' or null; `view` is a known view, 'invalid' or null. */
export function readDecisionQuery(search) {
  const params = new URLSearchParams(search);
  const query = {};
  for (const name of DECISION_KEYS) {
    const value = params.get(name);
    if (value === null) query[name] = null;
    else if (name === 'view') query[name] = VIEWS.includes(value) ? value : 'invalid';
    else query[name] = UUID.test(value) ? value : 'invalid';
  }
  return Object.freeze(query);
}

/** The URL search of a decision selection: every decision key and `candidate` are replaced; other keys stay. */
export function selectionSearch(search, selection) {
  const params = new URLSearchParams(search);
  for (const name of [...DECISION_KEYS, 'candidate']) params.delete(name);
  for (const name of [...DECISION_KEYS, 'candidate']) if (selection[name]) params.set(name, selection[name]);
  const text = params.toString();
  return text ? `?${text}` : '';
}

const display = value => value === null || value === undefined ? '' : typeof value === 'string' ? value : JSON.stringify(value);

/** A text-only region over one mount node. `part` makes a child region whose labels drop when the parent clears. */
export function region(document, mount, translator) {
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
    value(tag, value, attributes) { const node = make(tag, attributes); node.textContent = display(value); return node; },
    /** A code value (status, reason, ID) shown as data; any other value is not shown. */
    code(value, attributes) { return self.value('code', typeof value === 'string' && CODE.test(value) ? value : '', attributes); },
    clear() { labels = []; for (const child of children) child.drop(); children.clear(); mount.replaceChildren(); },
    drop() { labels = []; for (const child of children) child.drop(); children.clear(); },
    add(...nodes) { mount.append(...nodes); },
    part(tag, attributes) { const child = region(document, make(tag, attributes), translator); children.add(child); return child; },
    relabel() { for (const [node, fn] of labels) node.textContent = fn(translator); for (const child of children) child.relabel(); },
    button(fn, onClick, attributes = {}) {
      const node = self.text('button', fn, {type: 'button', ...attributes});
      node.addEventListener('click', event => { event.preventDefault?.(); onClick(); });
      return node;
    },
    /** A labelled control; `control` is an input, textarea, select or checkbox node. */
    field(fn, control, attributes = {}) {
      const label = make('label', attributes);
      label.append(self.text('span', fn), control);
      return label;
    },
    input(value, onInput, attributes = {}) {
      const node = make(attributes.rows ? 'textarea' : 'input', attributes.rows ? attributes : {type: 'text', ...attributes});
      node.value = value;
      node.addEventListener('input', () => onInput(node.value));
      return node;
    },
    checkbox(checked, onChange, attributes = {}) {
      const node = make('input', {type: 'checkbox', ...attributes});
      node.checked = checked;
      node.addEventListener('change', () => onChange(Boolean(node.checked)));
      return node;
    },
    /** A select of finite options; each option is `[value, textFn]`. */
    select(options, value, onChange, attributes = {}) {
      const node = make('select', attributes);
      for (const [option, fn] of options) node.append(self.text('option', fn, {value: option}));
      node.value = value;
      node.addEventListener('change', () => onChange(node.value));
      return node;
    },
  };
  return self;
}

/** Render a refused read or command: the error text, plus the campaign reason text when the error has a reason. */
export function errorNodes(part, error) {
  const nodes = [part.text('p', tr => errorText(error, tr), {'data-error': error?.code ?? ERROR.UNAVAILABLE})];
  if (error?.reason !== undefined && error?.reason !== null) {
    nodes.push(part.text('p', reasonText(error.reason), {'data-reason': error.reason}));
  }
  return nodes;
}

/** Classify a command result: `done`, `conflict` (409), `uncertain` (an effect is possible) or `refused`. */
export function commandOutcome(result) {
  if (result?.kind === 'command') return 'done';
  const error = result?.error;
  if (error?.retry_kind === RETRY.UNKNOWN_EXTERNAL_RESPONSE || error?.retry_kind === RETRY.EXACT_LOCAL_RESUME
      || error?.code === ERROR.UNAVAILABLE) return 'uncertain';
  if (error?.code === ERROR.CONFLICT) return ERROR.CONFLICT;
  return 'refused';
}

/** One command flow in `part`: each `submit` is one deliberate submit with one new handle.
 *
 * The request ID stays on the screen after any outcome. A 409 shows the sent and the
 * current head. A failure after a possible effect keeps the handle and offers to send
 * the same handle again; it never sends one automatically. The caller keeps its draft.
 */
export function createCommand(part, api, {onDone, onConflict = () => {}}) {
  let handle = null, busy = false;
  const status = part.part('div', {'data-command-status': ''});
  part.add(status.mount);
  function showId() {
    status.add(status.text('span', LABEL.requestId), status.value('code', handle.body.request_id, {'data-request-id': ''}));
  }
  async function send(next) {
    if (busy) return null;
    busy = true;
    handle = next;
    status.clear();
    showId();
    const result = await api.request(handle);
    busy = false;
    status.clear();
    showId();
    const outcome = commandOutcome(result);
    status.mount.setAttribute('data-command-state', outcome);
    if (outcome === 'done') {
      status.add(status.text('p', LABEL.saved, {'data-saved': ''}));
      onDone(result.receipt ?? {}, result);
      return outcome;
    }
    status.add(...errorNodes(status, result.error));
    if (outcome === ERROR.CONFLICT) {
      const {expected_head: expected, current_head: current} = result.error;
      if (Number.isSafeInteger(expected) && Number.isSafeInteger(current)) {
        status.add(status.text('p', tr => tr.t('decisions.conflictHeads', {expected, current}), {'data-current-head': String(current)}));
      }
      onConflict(result.error);
    }
    if (outcome === 'uncertain') {
      const kept = handle;
      status.add(status.text('p', LABEL.uncertain, {'data-uncertain': ''}), status.button(LABEL.retrySame, () => send(kept), {'data-retry-same': ''}));
    }
    return outcome;
  }
  return Object.freeze({
    /** Prepare one new command and send it. A body that the client cannot send shows the unavailable text. */
    submit(path, values) {
      let next;
      try { next = api.command(path, values); } catch {
        status.clear();
        status.add(status.text('p', tr => tr.t('error.unavailable'), {'data-error': ERROR.UNAVAILABLE}));
        return Promise.resolve('refused');
      }
      return send(next);
    },
    get handle() { return handle; },
  });
}

/**
 * Read the campaign heads from the newest item of R10 and of R11 (S12-R3-C4): `{brief_version, shortlist_version, current_brief_id}`,
 * with shortlist version 0 when the campaign has no shortlist, or the first error envelope.
 */
export async function readHeads(api, campaignId) {
  const [briefs, shortlists] = await Promise.all([api.read(`/campaigns/${campaignId}/briefs?limit=1`),
    api.read(`/campaigns/${campaignId}/shortlists?limit=1`)]);
  if (briefs.kind !== 'read') return briefs;
  if (shortlists.kind !== 'read') return shortlists;
  const [brief] = briefs.data.briefs, [shortlist] = shortlists.data.shortlists;
  return {kind: 'heads', brief_version: brief?.version ?? null, shortlist_version: shortlist?.version ?? 0, current_brief_id: brief?.brief_id ?? null};
}

/** The current campaign heads as one line. */
export function headsLine(part, heads) {
  return part.text('p', tr => tr.t('decisions.heads', {brief: heads.brief_version ?? '—', shortlist: heads.shortlist_version ?? '—'}), {'data-heads': ''});
}

/** Code-point length; the AC8 bounds count Unicode code points. */
export const codePoints = value => typeof value === 'string' ? [...value].length : 0;
