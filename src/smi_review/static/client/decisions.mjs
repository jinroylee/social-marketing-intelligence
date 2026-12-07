/** Campaign decision screens of `GET /` (S12 AC13): one screen for the `view` query key.
 *
 * `view` selects the brief form (`new-brief`, `edit-brief`), the interpretation view, the
 * comparison view, the shortlist view or the regeneration offer view. With no `view` and
 * a `campaign`, the screen is the campaign history. The workspace (index, detail and
 * inspector) stays mounted beside this region; the `candidate` key stays with it.
 *
 * Each selection adds one history entry. A key that is not a canonical UUID shows the
 * not-found text and sends no request, also when the selected screen does not read that key. Screen state (drafts, choices, request IDs) lives
 * in memory only; nothing goes to localStorage, sessionStorage or IndexedDB.
 */
import {LABEL, VIEW_STATE_TEXT} from './decision-text.mjs';
import {DECISION_KEYS, readDecisionQuery, region, selectionSearch} from './decision-ui.mjs';
import {openBriefForm, openCampaign, openInterpretation} from './decision-briefs.mjs';
import {openComparison, openOffer, openShortlist} from './decision-results.mjs';

export {readDecisionQuery} from './decision-ui.mjs';

const SCREENS = Object.freeze({
  'new-brief': openBriefForm, 'edit-brief': openBriefForm, interpretation: openInterpretation,
  comparison: openComparison, shortlist: openShortlist, offer: openOffer,
});

/** Two queries open the same screen when every key matches; the interpretation view takes a new `interpretation` in place.
 * A query with a malformed key never updates a screen in place (S12-R1-C4). */
function sameScreen(a, b) {
  return a !== null && !DECISION_KEYS.some(name => b[name] === 'invalid') && Object.keys(b).every(name => a[name] === b[name] || name === 'interpretation' && b.view === 'interpretation');
}

/** Find or add the decisions mount: `[data-decisions]`, else a new section after the workspace detail. */
function decisionsMount(document) {
  const existing = document.querySelector('[data-decisions]');
  if (existing) return existing;
  const detail = document.querySelector('[data-workspace-detail]');
  const parent = detail?.parentNode ?? document.body;
  if (!parent) return null;
  const mount = document.createElement('section');
  mount.setAttribute('data-decisions', '');
  mount.setAttribute('aria-live', 'polite');
  parent.append(mount);
  return mount;
}

export function mountDecisions({document, api, translator, freshness, location = globalThis.location, history = globalThis.history,
  events = globalThis.window}) {
  const mount = decisionsMount(document);
  if (!mount) return Object.freeze({route() {}, close() {}});
  const ui = region(document, mount, translator);
  let query = null, screen = null, closed = false;
  const setLang = () => mount.setAttribute('lang', translator.locale);
  const unsubscribe = translator.subscribe(() => { setLang(); ui.relabel(); });
  setLang();

  function go(selection) {
    const url = new URL(location.href);
    history.pushState(null, '', url.pathname + selectionSearch(url.search, selection));
    route();
  }
  function link(part, fn, selection, attributes = {}) {
    const url = new URL(location.href);
    const node = part.text('a', fn, {href: url.pathname + selectionSearch(url.search, selection), ...attributes});
    node.addEventListener('click', event => { event.preventDefault?.(); go(selection); });
    return node;
  }
  const ctx = Object.freeze({document, api, translator, freshness, ui, go, link});

  function open(next) {
    // Any malformed key, used by the selected screen or not, shows not found and sends no request (S12-R1-C4).
    if (DECISION_KEYS.some(name => next[name] === 'invalid')) {
      ui.add(ui.text('p', VIEW_STATE_TEXT['not-found'], {'data-view-state': 'not-found'}));
      return null;
    }
    if (next.view !== null) return SCREENS[next.view](ctx, next);
    if (next.campaign === null) {
      ui.add(link(ui, LABEL.newBrief, {view: 'new-brief'}, {'data-new-brief': ''}));
      return null;
    }
    return openCampaign(ctx, next);
  }
  function route() {
    if (closed) return;
    const next = readDecisionQuery(location.search);
    if (sameScreen(query, next)) { query = next; screen?.update?.(next); return; }
    screen?.close();
    ui.clear();
    query = next;
    mount.setAttribute('data-view', next.view ?? (next.campaign ? 'campaign' : 'none'));
    screen = open(next);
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
