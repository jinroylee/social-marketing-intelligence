/** S22 AC15, rows E91 and E93: the parity of the five retired monitoring pages (the parity map P01–P125 of the S22 contract).
 *
 * `tests/fixtures/s22/legacy-<state>.html` are the old pages, rendered by the server at the S22 base commit
 * (`tests/fixtures/s22/make_legacy.py`). The test has two parts:
 *
 * 1. The map (E91). `extract` reads each text node, link, field, control and form of each old page, and the empty states of the window
 *    and promotion pages. `RULES` gives each item exactly one P row; an item with no row, or with two rows, fails. A text node that holds
 *    the texts of two rows is cut into segments, and each segment has its own row. Each mapped row must be a row of its page in the
 *    contract ("Rows for each page"). A text node with only the separator " · " is glue between two links and has no row. A row that
 *    the old pages show only by an absence has a condition on the old pages (`CONDITIONS`), and a row that the old server cannot show
 *    has its reason (`UNREACHABLE`).
 * 2. The places (E91). Each P row has a check that its M2 place renders in the M2 views over the recorded M2 answers of
 *    `tests/fixtures/s22/m2.json` (`investigation-harness.mjs`). The server rows P82, P83, P114 and P125 are also checked on the shell by
 *    `tests/test_s22_parity.py`; P125 (the page frame) is checked only there.
 *
 * The last test requires each row of both parts.
 */
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import test from 'node:test';

import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import {RETRY} from '../../src/smi_review/static/client/registry.mjs';
import {ADDRESS, IDS, M2, PATHS, changed, member, mountedM2, refusal} from './investigation-harness.mjs';
import {IDS as M1, LOST, failure, recorded} from './monitoring-harness.mjs';

const EN = createI18n(undefined, 'en'), KO = createI18n(undefined, 'ko');
const BASE = '1ca76ac785fa34728de4768471ac0b3a241f5586';
const FIXTURES = new URL('../fixtures/s22/', import.meta.url);
const STATES = ['window-operator', 'window-reader', 'window-lost', 'window-refused', 'volume-alert', 'volume-alert-lost', 'volume-refused',
  'controversy-alert', 'controversy-refused', 'investigation-empty', 'investigation-populated', 'investigation-synthetic', 'investigation-withheld',
  'investigation-controversy', 'promotion-published', 'promotion-partial', 'promotion-unavailable', 'window-empty', 'not-found',
  'synthetic-excluded', 'database'];
const STATUSES = JSON.parse(readFileSync(new URL('legacy-statuses.json', FIXTURES), 'utf8'));
const ROWS = Array.from({length: 125}, (_, index) => `P${String(index + 1).padStart(2, '0')}`);
const range = (from, to) => ROWS.slice(from - 1, to);
/** The rows of each page ("Rows for each page" of the contract). The refused form page and the error page have the same frame and
 * notice as the other pages, and the refused form keeps its CSRF field: P82, P83 and P125 are added to their rows. */
const PAGE_ROWS = Object.freeze({
  W: [...range(1, 27), ...range(81, 83), ...range(112, 114), ...range(123, 125)],
  A: ['P28', ...range(30, 38), ...range(82, 102), 'P125'],
  C: [...range(29, 38), ...range(82, 85), ...range(95, 111), 'P125'],
  F: ['P37', ...range(112, 114), 'P82', 'P83', 'P125'],
  I: [...range(39, 71), 'P82', ...range(84, 111), ...range(118, 121), 'P125'],
  R: [...range(72, 80), 'P82', 'P122', 'P125'],
  X: [...range(112, 117), 'P82', 'P125'],
});
const kindOf = state => (state.startsWith('window-') ? 'W' : state.startsWith('volume-alert') ? 'A' : state === 'controversy-alert' ? 'C'
  : state.endsWith('-refused') ? 'F' : state.startsWith('investigation-') ? 'I' : state.startsWith('promotion-') ? 'R' : 'X');
const html = state => readFileSync(new URL(`legacy-${state}.html`, FIXTURES), 'utf8');

// Part 1: the items of the old pages ---------------------------------------------------------------------------------------

const entities = {'&quot;': '"', '&#x27;': "'", '&lt;': '<', '&gt;': '>', '&amp;': '&'};
const unescape = value => value.replace(/&(?:quot|#x27|lt|gt|amp);/g, match => entities[match]);
const VOID = new Set(['input', 'br', 'meta', 'link', 'img', 'hr']);
const BLOCK = new Set(['p', 'h1', 'h2', 'h3', 'h4', 'li', 'dt', 'dd', 'summary', 'blockquote', 'pre', 'label', 'small']);
/** The zone that a heading of the old page starts (the heading itself is in the zone before it). */
const ZONE_AFTER = Object.freeze({'Baseline window': 'ewindow', 'Detection window': 'ewindow', 'Original collection window and current support': 'ewindow',
  'Investigate using existing KB': 'form', 'Derived explanation': 'explanation', 'Recent monitoring evidence': 'evidence',
  'Original recent dependencies': 'dependencies', 'Existing KB context': 'knowledge', 'Actual support manifest': 'manifest',
  'Caption interpretations': 'claims'});
const PANEL_ZONE = Object.freeze({window: 'capture', ewindow: 'ecapture', controversy: 'judgment', manifest: 'member', claims: 'claim', promotion: 'item'});
const FIRST_ZONE = Object.freeze({W: 'window', A: 'volume', C: 'controversy', F: 'form', I: 'record', R: 'promotion', X: 'error'});

/** The items of one old page: `{state, page, scope, kind, …}`. `scope` is `<page>.<zone>`: `frame` and `notice` outside the old body,
 * else the zone of the body (for example `I.member`, a member panel of the support manifest of the investigation page). The kinds are
 * `title`, `text` (the text of one block element, `<br>` as ¶; a link or button inside it is its own item), `link`, `control`, `field`,
 * `form` and `empty` (an empty state of the window and promotion pages that has no text). */
function extract(state) {
  const source = html(state), page = kindOf(state), items = [], stack = [];
  let zone = FIRST_ZONE[page], open = null, head = true, skip = null, title = '';
  const has = (tag, name) => stack.some(entry => entry.tag === tag && (name === undefined || (entry.attrs.class ?? '').split(' ').includes(name)));
  const scope = () => {
    if (!has('div', 'legacy-content')) return has('p', 'legacy-notice') ? 'notice' : 'frame';
    if (has('div', 'notice')) return 'error';
    if (has('form')) return 'form';
    if (has('section', 'panel')) return PANEL_ZONE[zone] ?? `${zone}-panel`;
    return zone;
  };
  const push = item => items.push({state, page, scope: `${page}.${scope()}`, ...item});
  const blockOf = () => [...stack].reverse().find(entry => BLOCK.has(entry.tag)) ?? stack.at(-1);
  const write = value => {
    const entry = blockOf();
    entry.block ??= {parts: [], scope: `${page}.${scope()}`};
    entry.block.parts.push(value);
  };
  const attributes = text => Object.fromEntries([...text.matchAll(/([^\s=]+)(?:="([^"]*)")?/g)].map(match => [match[1], match[2] === undefined ? '' : unescape(match[2])]));
  const pattern = /<!--[\s\S]*?-->|<!doctype[^>]*>|<(\/?)([a-zA-Z0-9]+)((?:\s+[^\s=>]+(?:="[^"]*")?)*)\s*\/?>|([^<]+)/gi;
  for (const [, close, name, raw, text] of source.matchAll(pattern)) {
    if (name === undefined && text === undefined) continue;
    if (text !== undefined) {
      if (skip) continue;
      const value = unescape(text);
      if (head) { if (stack.at(-1)?.tag === 'title') title += value; continue; }
      if (open) { open.text += value; continue; }
      if (value.trim()) write(value);
      continue;
    }
    const tag = name.toLowerCase();
    if (close) {
      if (tag === 'head') { head = false; stack.length = 0; continue; }
      if (skip === tag) { skip = null; continue; }
      if (open?.tag === tag) {
        push({kind: tag === 'a' ? 'link' : 'control', text: open.text.replace(/\s+/g, ' ').trim(), href: open.attrs.href});
        open = null;
        continue;
      }
      while (stack.length && stack.at(-1).tag !== tag) stack.pop();
      const entry = stack.pop();
      if (entry?.block) {
        const joined = entry.block.parts.join('');
        const value = tag === 'pre' ? joined : joined.replace(/\s+/g, ' ').trim();
        items.push({state, page, scope: entry.block.scope, kind: 'text', text: value, tag, attrs: entry.attrs});
        const zoneNext = ['h1', 'h2'].includes(tag) && entry.block.scope.split('.')[1] !== 'frame' ? ZONE_AFTER[value] : undefined;
        if (zoneNext) zone = zoneNext;
        if (tag === 'h1' && zone === 'evidence') zone = {'Quantitative X assessment': 'volume', 'Semantic X assessment': 'controversy'}[value] ?? zone;
      }
      continue;
    }
    const attrs = attributes(raw ?? '');
    if (tag === 'script' || tag === 'style') { skip = tag; continue; }
    if (head) { if (!VOID.has(tag)) stack.push({tag, attrs}); continue; }
    if (tag === 'br') { write(' ¶ '); continue; }
    if (tag === 'input') { push({kind: 'field', type: attrs.type, name: attrs.name, value: attrs.value, checked: Object.hasOwn(attrs, 'checked')}); continue; }
    if (tag === 'a' || tag === 'button') { if (stack.length && blockOf()?.block) write(' '); open = {tag, attrs, text: ''}; continue; }
    if (!VOID.has(tag)) stack.push({tag, attrs});
    if (tag === 'form') push({kind: 'form', action: attrs.action, method: attrs.method});
  }
  items.unshift({state, page, scope: `${page}.title`, kind: 'title', text: title.replace(/ · Social Marketing Intelligence$/, '')});
  return [...items, ...emptyStates(state, page, source)];
}

/** The empty states of the window and promotion pages: a state that the old page shows by a missing checkbox, form or link. */
function emptyStates(state, page, source) {
  const content = source.slice(source.indexOf('<div class="legacy-content"')), found = [];
  const empty = what => found.push({state, page, scope: `${page}.empty`, kind: 'empty', what});
  if (page === 'W') {
    const form = content.match(/<form[\s\S]*?<\/form>/)?.[0] ?? null;
    const boxes = form === null ? [] : [...form.matchAll(/<input type="checkbox" name="selected" value="([^"]+)"( checked)?>/g)];
    const panels = [...content.matchAll(/<section class="panel"><h2>X post \d+<\/h2><p><a href="\/monitoring\/observations\/([^"]+)">[\s\S]*?<\/section>/g)];
    if (form === null) {
      assert.ok(panels.length > 0, `${state}: all captures show without the form`);
      empty('no form for a reader');
    } else {
      if (!boxes.length) empty('form without a checkbox');
      for (const [panel, id] of panels.filter(([panel]) => panel.includes('Evidence unavailable'))) {
        assert.ok(!boxes.some(([, value]) => value === id), `${state}: a capture with no body has no checkbox`);
        assert.ok(panel.includes('Evidence unavailable'));
        empty('no checkbox for a capture with no body');
      }
      if (state !== 'window-refused') { assert.ok(boxes.every(([, , checked]) => checked === undefined)); empty('no checkbox checked'); }
    }
  }
  if (page === 'R') {
    for (const [panel] of content.matchAll(/<section class="panel">[\s\S]*?<\/section>/g)) {
      if (panel.includes('/knowledge/publications/')) continue;
      assert.match(panel, /original result: (not_in_window|source_unavailable|quarantined)</, `${state}: a publication link is missing only for these states`);
      empty('no publication link');
    }
  }
  return found;
}

// The rules: each item of each page to one P row ---------------------------------------------------------------------------

const U = '[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}';
const T = String.raw`\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?\+00:00`;
const RULES = [];
const rule = (kind, row, scope, test, options = {}) => RULES.push({kind, row, scope, test, ...options});
/** A segment of a text block: `source` must match at the position and end at a separator. `tag` limits the block element. */
const segment = (row, scope, source, tag) => rule('text', row, scope, new RegExp(source, 'y'), {tag});
/** The whole text block. */
const block = (row, scope, test) => rule('block', row, scope, test);
const link = (row, scope, text, href) => rule('link', row, scope, item => new RegExp(`^(?:${text})$`).test(item.text) && new RegExp(`^(?:${href})$`).test(item.href ?? ''));
const json = (item, key) => { try { return Object.hasOwn(JSON.parse(item.text), key); } catch { return false; } };
const pre = key => item => item.tag === 'pre' && json(item, key);
/** The capture rows: a capture of the window page has its own rows, and an embedded capture of an alert window is P101 (P102 lost). */
const capture = row => item => (item.scope.endsWith('.ecapture') ? (row === 'P21' ? 'P102' : 'P101') : row);
/** The form of the alert pages (P30–P36); each item of the refused form page is P37. */
const alertForm = row => item => (item.page === 'F' ? 'P37' : row);
const TITLE_ROW = Object.freeze({W: 'P01', A: 'P28', C: 'P29', F: 'P37', I: 'P39', R: 'P72', X: 'P115'});

// W: the window page.
segment('P03', /^W\.window$/, 'Recent X collection window', 'h1');
segment('P03', /^W\.window$/, `Window ID: ${U}`);
segment('P05', /^W\.window$/, `${T} → ${T}`);
segment('P06', /^W\.window$/, String.raw`Market coverage: \w+`);
block('P07', /^W\.window$/, pre('topic_revision_id'));
link('P02', /^W\.window$/, '← Topic', '/monitoring/topics/[a-z0-9_-]+');
link('P04', /^W\.window$/, 'Assess volume', '/monitoring/topics/[a-z0-9_-]+');
segment('P08', /^W\.form$/, 'Promote selected observations', 'h2');
segment('P09', /^W\.form$/, String.raw`Choose at most twenty retained captures for normal knowledge ingestion/publication\.`);
segment('P10', /^W\.form$/, String.raw`Original synthetic status and source restrictions remain applicable\.`);
segment('P11', /^W\.form$/, String.raw`No new source request is made\.`);
segment('P12', /^W\.form$/, String.raw`X post \d+`, 'label');
segment('P12', /^W\.form$/, T, 'label');
segment('P13', /^W\.form$/, 'Unknown capture time', 'label');
rule('field', item => (item.checked ? 'P18' : 'P12'), /^W\.form$/, item => item.type === 'checkbox' && item.name === 'selected');
rule('field', item => (item.state === 'window-refused' ? 'P18' : 'P83'), /^W\.form$/, item => item.type === 'hidden' && item.name === 'request_id');
rule('control', 'P16', /^W\.form$/, item => item.text === 'Promote selected');
rule('form', 'P17', /^W\.form$/, item => /^\/monitoring\/windows\/[^/]+\/promote$/.test(item.action));
// The captures of the window page and the embedded captures of the alert windows.
const CAPTURE = /^(W\.capture|[ACI]\.ecapture)$/;
segment(capture('P19'), CAPTURE, String.raw`X post \d+`, 'h2');
segment(capture('P21'), CAPTURE, String.raw`Evidence unavailable: \w+`);
block(capture('P22'), CAPTURE, item => item.tag === 'p' && item.attrs.class === 'lede');
segment(capture('P22'), CAPTURE, String.raw`Source metrics: \{[^}]*\}`);
segment(capture('P23'), CAPTURE, '(?:captured_at|published_at|metric_measured_at|imported_at|retain_until)', 'dt');
segment(capture('P23'), CAPTURE, `(?:${T}|Unknown)`, 'dd');
segment(capture('P24'), CAPTURE, String.raw`Missing fields: (?:None reported|\w+(?:, \w+)*)`);
segment(capture('P25'), CAPTURE, String.raw`Original capture: \S+ · policy: \S+`);
segment(capture('P26'), CAPTURE, 'Acquisition and metric meanings', 'summary');
block(capture('P26'), CAPTURE, pre('route'));
segment(capture('P124'), CAPTURE, '(?:like_count|repost_count|reply_count|view_count): [^¶]+', 'li');
link(capture('P20'), CAPTURE, 'Capture detail', `/monitoring/observations/${U}`);
link(capture('P20'), CAPTURE, 'Source reference', String.raw`https://x\.com/i/status/\d+`);
// The embedded windows of the alert pages and of the evidence of the investigation page.
const EWINDOW = /^[ACI]\.ewindow$/;
segment('P97', EWINDOW, 'Recent X collection window', 'h1');
segment('P97', EWINDOW, `Window ID: ${U}`);
segment('P99', EWINDOW, `${T} → ${T}`);
segment('P99', EWINDOW, String.raw`Market coverage: \w+`);
block('P100', EWINDOW, pre('topic_revision_id'));
link('P96', EWINDOW, '← Topic', '/monitoring/topics/[a-z0-9_-]+');
link('P98', EWINDOW, 'Assess volume', '/monitoring/topics/[a-z0-9_-]+');
// The error notice of the window page, the refused form page and the error page.
segment('P112', /^[WFX]\.error$/, 'Action needs attention');
segment(item => (item.page === 'X' ? 'P117' : 'P112'), /^[WFX]\.error$/, String.raw`The action could not be completed\. Review the current inputs and try again\.`);
segment('P115', /^X\.error$/, String.raw`This record or reference was not found\.`);
segment('P116', /^X\.error$/, String.raw`The local database is unavailable or needs setup\. Start PostgreSQL and run smi-ingest migrate, then reload\.`);
block('P113', /^[WFX]\.error$/, item => item.tag === 'small' && /^[a-z_]+$/.test(item.text));
link('P114', /^[WFX]\./, 'Open campaign workspace', '/');
// A: the volume alert detail (also the evidence of the investigation page).
const HEAD = /^(A\.volume|C\.controversy|I\.evidence)$/, VOLUME = /^[AI]\.volume$/, CONTROVERSY = /^[CI]\.controversy$/;
link('P84', HEAD, '← (?:Semantic a|A)ssessment history', '/monitoring/(?:semantic-)?assessments');
link('P85', HEAD, 'Inbox', '/inbox');
segment('P86', /^(A\.volume|I\.evidence)$/, 'Quantitative X assessment', 'h1');
segment('P87', VOLUME, String.raw`Historical outcome: \w+ · current support: \w+`);
segment('P88', VOLUME, String.raw`Scoped sample: \d+ → (?:at least )?\d+ distinct X posts; increase (?:at least )?-?\d+; ratio (?:at least )?\d+(?:\.\d+)?\.`);
segment('P89', VOLUME, String.raw`No current quantitative claim\. Evidence or comparison is unavailable or insufficient\.`);
segment('P90', VOLUME, String.raw`Limitations: (?:None for this configured sample comparison|\w+(?:, \w+)*)`);
block('P91', VOLUME, pre('significance'));
segment('P95', VOLUME, String.raw`Recorded by \S+ \(\w+\) at ${T}\.`);
segment('P92', VOLUME, 'Retained alert:');
segment('P92', VOLUME, `local notification ${U}`);
link('P92', VOLUME, U, `/monitoring/alerts/${U}`);
segment('P93', /^[AI]\.(volume|ewindow)$/, '(?:Baseline|Detection) window', 'h2');
segment('P94', /^[AI]\.(volume|ewindow)$/, String.raw`Baseline missing\.`);
// C: the controversy alert detail.
segment('P103', /^(C\.controversy|I\.evidence)$/, 'Semantic X assessment', 'h1');
segment('P103', CONTROVERSY, String.raw`Provisional automated interpretation\. Position labels and exact quotations do not verify semantic entailment, sentiment, controversy, language accuracy or marketer usefulness\. This is distinct from a quantitative measurement\.`);
segment('P104', CONTROVERSY, String.raw`Status: \w+ · historical outcome: \w+ · current support: \w+ · usable finding: (?:True|False) · reason: \w+`);
segment('P105', CONTROVERSY, String.raw`Comparison: \{[^}]*\}`);
segment('P107', CONTROVERSY, String.raw`Derived finding unavailable\. Interrupted claims are never automatically reissued; unavailable source dependencies cannot be restored by a retry\.`);
segment('P108', CONTROVERSY, String.raw`Limitations: \w+(?:, \w+)*`);
segment('P108', CONTROVERSY, 'Pinned method and model', 'h2');
block('P108', CONTROVERSY, pre('method'));
segment('P95', CONTROVERSY, String.raw`Requested by \S+ \(\w+\) at ${T}\.`);
segment('P109', CONTROVERSY, String.raw`Generated by \S+ \(automation\)\.`);
segment('P109', CONTROVERSY, `Full prepared model-input capture IDs: ${U}(?:, ${U})*; exact input digest: [0-9a-f]{64}`);
block('P110', CONTROVERSY, pre('input_tokens'));
link('P110', CONTROVERSY, 'Attributable model cost', `/costs/${U}`);
segment('P111', CONTROVERSY, 'Retained semantic alert:');
segment('P111', CONTROVERSY, `local notification ${U}`);
segment('P111', CONTROVERSY, 'Original collection window and current support', 'h2');
link('P111', CONTROVERSY, U, `/monitoring/semantic-alerts/${U}`);
segment('P106', /^[CI]\.judgment$/, String.raw`Provisional position: \w+`);
block('P106', /^[CI]\.judgment$/, item => item.tag === 'blockquote');
segment('P106', /^[CI]\.judgment$/, String.raw`Exact source span \[\d+, \d+\); source claim remains unverified\.`);
link('P106', /^[CI]\.judgment$/, String.raw`Exact source capture \d+`, `/monitoring/observations/${U}`);
// A, C: the investigation form; F: the refused form page.
const FORM = /^[ACF]\.form$/;
segment(alertForm('P30'), /^([AC]\.ewindow|[ACF]\.form)$/, 'Investigate using existing KB', 'h2');
segment(alertForm('P31'), FORM, String.raw`Save a bounded literal match to the frozen topic wording, with exact context and source dates\.`);
segment(alertForm('P32'), FORM, String.raw`Missing context remains a gap\.`);
segment(alertForm('P33'), FORM, 'Include synthetic development KB inputs', 'label');
rule('field', alertForm('P33'), FORM, item => item.type === 'checkbox' && item.name === 'include_synthetic');
rule('field', alertForm('P83'), FORM, item => item.type === 'hidden' && item.name === 'request_id');
rule('control', alertForm('P34'), FORM, item => item.text === 'Save existing KB investigation');
rule('form', item => (item.page === 'F' ? 'P37' : item.state.endsWith('-lost') ? 'P36' : 'P35'), FORM, item => /\/investigations$/.test(item.action));
rule('field', 'P83', /^[WACF]\.form$/, item => item.type === 'hidden' && item.name === 'csrf');
// I: the saved investigation page.
segment('P39', /^I\.record$/, 'Saved alert investigation', 'h1');
segment('P40', /^I\.record$/, String.raw`Saved ${T} by \S+ \(\w+\)\. Method [\w-]+\.`);
segment('P41', /^I\.record$/, 'Derived explanation', 'h2');
const EXPLANATION = /^I\.explanation$/;
segment('P41', EXPLANATION, String.raw`(?:Existing permitted KB support matches the frozen topic wording; inspect its independent source dates and claims below\.|No matching permitted published KB context was selected\. The knowledge gap remains unresolved\.)`);
segment('P42', EXPLANATION, String.raw`Selected context members: \d+\.`);
segment('P43', EXPLANATION, String.raw`Historical alert outcome: \w+\.`);
segment('P44', EXPLANATION, String.raw`Source-dependent explanation unavailable\. An original dependency was lost; reopening does not reconstruct it\.`);
segment('P45', EXPLANATION, String.raw`Literal topic matching provides possible context only\. Co-occurrence establishes neither causation nor entity equivalence\. No complete market coverage, verified controversy, semantic relevance or change explanation is established\.`);
segment('P46', EXPLANATION, String.raw`Gaps: (?:None established by this bounded selection; other unknowns remain\.|\w+(?:, \w+)*)`);
segment('P47', EXPLANATION, 'Recent monitoring evidence', 'h2');
segment('P48', /^I\.(volume|controversy|ewindow)$/, 'Original recent dependencies', 'h2');
block('P48', /^I\.dependencies$/, item => item.tag === 'pre' && Array.isArray(JSON.parse(item.text)));
segment('P49', /^I\.dependencies$/, 'Existing KB context', 'h2');
const KNOWLEDGE = /^I\.knowledge$/;
segment('P49', KNOWLEDGE, 'Saved knowledge search', 'h1');
segment('P49', KNOWLEDGE, U, 'p');
link('P50', KNOWLEDGE, 'New search', '/knowledge/search');
segment('P51', KNOWLEDGE, String.raw`Queried ${T} by \S+ \(\w+\) ¶ Method: \S+ ¶ Purpose: \w+`);
segment('P52', KNOWLEDGE, String.raw`Filters: \{.*\}`);
segment('P53', KNOWLEDGE, String.raw`Original coverage: \{.*\}`);
segment('P54', KNOWLEDGE, String.raw`Current support: \{.*\}`);
segment('P55', KNOWLEDGE, String.raw`Unknowns: \[.*\]`);
segment('P56', KNOWLEDGE, String.raw`Synthetic development inputs explicitly enabled\.`);
segment('P57', KNOWLEDGE, String.raw`No matching permitted published support\. Unknown information remains unknown\.`);
segment('P58', KNOWLEDGE, String.raw`Observation ${U} · freshness: \{[^¶]*\} ¶ Unknowns: \[[^¶]*\]`);
segment('P59', KNOWLEDGE, 'Actual support manifest', 'h2');
block('P59', /^I\.manifest$/, item => item.tag === 'pre' && Array.isArray(JSON.parse(item.text)));
const MEMBER = /^I\.member$/;
segment('P119', MEMBER, `Observation ${U}`, 'h2');
segment('P60', MEMBER, `Derivation ${U}`);
segment('P60', MEMBER, `Assertion IDs:(?: ${U}(?:, ${U})*)? ¶ Metric IDs:(?: ${U}(?:, ${U})*)?`);
segment('P61', MEMBER, String.raw`Source support unavailable under current policy\.`);
segment('P62', MEMBER, 'Superseded support — review required\\.');
segment('P118', MEMBER, 'Source link unavailable');
link('P118', MEMBER, 'Open original source ↗', 'https?://.+');
segment('P63', MEMBER, `Captured: (?:${T}|Unknown) ¶ Source as of: (?:${T}|Unknown) ¶ Ingested: ${T}`);
segment('P64', MEMBER, String.raw`Source method: \{[^¶]*\}`);
segment('P65', MEMBER, String.raw`Source coverage: \{[^¶]*\}`);
segment('P66', MEMBER, String.raw`(?:account|content) \S+ · \w+: [^¶]+ ¶ ${U}`);
segment('P67', MEMBER, String.raw`[\w.]+: [^¶·]+ · (?:${T}|Unknown) ¶ ${U}`);
segment('P68', /^I\.manifest$/, 'Caption interpretations', 'h2');
segment('P68', /^I\.claims$/, 'Unknown — no caption interpretations were published\\.');
segment('P119', /^I\.claim$/, U, 'h3');
segment('P69', /^I\.claim$/, `Run ${U} · \\S+ · catalog \\S+`);
segment('P69', /^I\.claim$/, String.raw`\w+: [^¶]+ ¶ [^¶]+`);
segment('P70', /^I\.claim$/, String.raw`(?:unavailable|review_required): \w+`);
// R: the promotion result page.
segment('P72', /^R\.promotion$/, 'Monitoring promotion result', 'h1');
segment('P73', /^R\.promotion$/, String.raw`Original outcome: \w+ · selected by \S+ at ${T}`);
segment('P75', /^R\.promotion$/, String.raw`Historical publication links do not establish current support permission\. Open the publication to inspect current availability\.`);
segment('P76', /^R\.promotion$/, String.raw`Synthetic evidence requires explicit development visibility\.`);
link('P74', /^R\.promotion$/, 'Original monitoring window', `/monitoring/windows/${U}`);
segment('P77', /^R\.item$/, 'Monitoring capture');
segment('P77', /^R\.item$/, String.raw`original result: \w+`);
segment('P79', /^R\.item$/, `ingestion run: ${U} · source observation: ${U}`);
link('P77', /^R\.item$/, U, `/monitoring/observations/${U}`);
link('P78', /^R\.item$/, String.raw`Knowledge publication \(include synthetic\)`, String.raw`/knowledge/publications/${U}\?include_synthetic=yes`);
// The empty states.
rule('empty', 'P14', /\.empty$/, item => item.what === 'no checkbox for a capture with no body');
rule('empty', 'P15', /\.empty$/, item => item.what === 'no checkbox checked');
rule('empty', 'P17', /\.empty$/, item => item.what === 'no form for a reader');
rule('empty', 'P123', /\.empty$/, item => item.what === 'form without a checkbox');
rule('empty', 'P80', /\.empty$/, item => item.what === 'no publication link');

const rowOf = (found, item) => (typeof found.row === 'function' ? found.row(item) : found.row);
const SEPARATOR = /[\s·¶]/, GLUE = /[\s·¶]+/y;
/** The P rows of one item: one row, or one row for each segment of a text block. */
function rows(item) {
  const where = `${item.state} ${item.scope} ${item.kind}`;
  if (item.scope.endsWith('.frame')) return ['P125'];
  if (item.scope.endsWith('.notice')) return ['P82'];
  if (item.kind === 'title') return [TITLE_ROW[item.page]];
  const candidates = kind => RULES.filter(found => found.kind === kind && found.scope.test(item.scope) && (found.tag === undefined || found.tag === item.tag));
  if (item.kind !== 'text') {
    const matched = [...new Set(candidates(item.kind).filter(found => found.test(item)).map(found => rowOf(found, item)))];
    assert.equal(matched.length, 1, `${where} ${JSON.stringify(item.text ?? item.name ?? item.action ?? item.what)} maps to ${matched.join(' ') || 'no row'}`);
    return matched;
  }
  const whole = [...new Set(candidates('block').filter(found => found.test(item)).map(found => rowOf(found, item)))];
  if (whole.length) { assert.equal(whole.length, 1, `${where}: ${item.text.slice(0, 80)} maps to ${whole.join(' ')}`); return whole; }
  const text = item.text, found = [];
  for (let at = 0; ;) {
    GLUE.lastIndex = at;
    if (GLUE.exec(text)) at = GLUE.lastIndex;
    if (at >= text.length) break;
    const ends = new Map();
    for (const candidate of candidates('text')) {
      candidate.test.lastIndex = at;
      const match = candidate.test.exec(text);
      const end = match ? at + match[0].length : -1;
      if (match && match[0].length && (end === text.length || SEPARATOR.test(text[end]))) ends.set(rowOf(candidate, item), end);
    }
    assert.equal(ends.size, 1, `${where}: "${text.slice(at, at + 100)}" maps to ${[...ends.keys()].join(' ') || 'no row'}`);
    const [[row, end]] = ends;
    found.push(row);
    at = end;
  }
  // A text node with only separators (" · " between two links) is glue between two items, not an item.
  if (!found.length) assert.match(text, /^[\s·¶]+$/, `${where}: "${text}" maps to no row`);
  return found;
}

/** Rows that the old pages show only by an absence: each has its condition on the old pages. */
const CONDITIONS = Object.freeze({
  P27: () => {
    const page = html('window-operator'), panels = page.match(/<section class="panel"><h2>X post \d+<\/h2>/g).length;
    assert.deepEqual([panels, /cursor=/.test(page), /&quot;selected_records&quot;: 4,/.test(page)], [4, false, true], 'all captures on one page');
  },
  P38: () => { for (const state of ['volume-alert', 'volume-alert-lost', 'controversy-alert']) assert.ok(!html(state).includes('/monitoring/alert-investigations/'), state); },
  P71: () => assert.match(STATUSES['investigation-synthetic'].request, /^GET \/monitoring\/alert-investigations\/[0-9a-f-]{36}\?include_synthetic=yes$/),
  P81: () => { for (const state of STATES.filter(name => kindOf(name) === 'W')) assert.ok(!html(state).includes('/monitoring/promotions/'), state); },
  P120: () => {
    for (const state of STATES.filter(name => kindOf(name) === 'I')) {
      const page = html(state), all = page.match(/href="\/monitoring\/(?:semantic-)?alerts\//g).length;
      assert.equal(page.match(/Retained (?:semantic )?alert: <a href="\/monitoring\/(?:semantic-)?alerts\//g).length, all, state);
    }
  },
  P121: () => { for (const state of STATES.filter(name => kindOf(name) === 'I')) assert.ok(!html(state).includes('/knowledge/publications/'), state); },
  P122: () => {
    const page = html('promotion-unavailable');
    assert.match(page, /Original outcome: unavailable · /);
    assert.deepEqual([page.includes('/knowledge/publications/'), [...page.matchAll(/original result: (\w+)/g)].map(match => match[1])], [false, ['not_in_window', 'source_unavailable']]);
  },
});
/** Rows that the old server cannot show: the row has only its M2 place (part 2). */
const UNREACHABLE = Object.freeze({
  P62: ['Superseded support — review required.', 'The base context owner gives each member that is not current as unavailable (`AlertInvestigations._read`), so the investigation page shows P61.'],
  P94: ['Baseline missing.', 'A retained volume alert needs a baseline window (`QuantitativeAlerts._evaluate`), so the alert page always has one.'],
});
const mapped = new Map();

test('E93: each legacy page is from the S22 base commit, with its status and its digest in the manifest', () => {
  const manifest = readFileSync(new URL('MANIFEST.sha256', FIXTURES), 'utf8').trim().split('\n');
  assert.equal(manifest[0], `# rendered at ${BASE}`);
  const digests = Object.fromEntries(manifest.slice(1).map(line => line.split('  ').reverse()));
  assert.deepEqual(Object.keys(STATUSES).sort(), [...STATES].sort());
  for (const state of STATES) {
    const source = html(state);
    assert.ok(source.startsWith(`<!-- S22 legacy page rendered by ReviewApp at ${BASE};`), state);
    assert.equal(digests[`legacy-${state}.html`], createHash('sha256').update(source).digest('hex'), state);
    assert.equal(source.includes('name="csrf" value="CSRF"') || !source.includes('name="csrf"'), true, `${state}: no real CSRF token`);
  }
  assert.equal(digests['legacy-statuses.json'], createHash('sha256').update(readFileSync(new URL('legacy-statuses.json', FIXTURES))).digest('hex'));
  assert.deepEqual(Object.fromEntries(STATES.map(state => [state, STATUSES[state].status])).database, 503);
});

test('E91: each text node, link, field, control and empty state of each legacy page maps to one P row of its page', () => {
  const frames = new Set();
  for (const state of STATES) {
    const items = extract(state), page = kindOf(state);
    assert.ok(items.length > 20, state);
    const reviewer = html(state).match(/Reviewer:<\/span> <strong>([^<]+)<\/strong>/)[1];
    frames.add(JSON.stringify(items.filter(item => item.scope.endsWith('.frame') && item.text !== reviewer).map(item => [item.kind, item.text, item.href])));
    for (const item of items) {
      for (const row of rows(item)) {
        assert.ok(PAGE_ROWS[page].includes(row), `${state}: ${row} is not a row of page ${page} (${item.kind} ${JSON.stringify(item.text ?? item.name ?? item.what)})`);
        mapped.set(row, [...(mapped.get(row) ?? []), state]);
      }
    }
  }
  assert.equal(frames.size, 1, 'one page frame on each page (P125)');
});

test('E91: the absence rows hold on the legacy pages, and the unreachable rows are on no legacy page', () => {
  for (const check of Object.values(CONDITIONS)) check();
  for (const [text] of Object.values(UNREACHABLE)) for (const state of STATES) assert.ok(!html(state).includes(text), state);
  const known = new Set([...mapped.keys(), ...Object.keys(CONDITIONS), ...Object.keys(UNREACHABLE)]);
  assert.deepEqual(ROWS.filter(row => !known.has(row)), [], 'each P row is on a legacy page, has a condition or has a reason');
  for (const row of Object.keys(CONDITIONS)) assert.ok(!mapped.has(row), `${row} has a condition and an item`);
});

// Part 2: the M2 place of each row -----------------------------------------------------------------------------------------

const placed = new Set();
/** Check the M2 place of the rows `ids` (one or more P IDs separated by spaces). */
async function place(ids, check) {
  await check();
  for (const id of ids.split(' ')) placed.add(id);
}
const TITLE = key => `${EN.t(key)} · Social Marketing Intelligence`;
const value = (node, name) => node.querySelector(`[data-monitoring-value="${name}"]`)?.textContent ?? null;
const labelled = (node, name, key) => {
  const row = node.querySelector(`[data-monitoring-field="${name}"]`);
  assert.ok(row, `${name} is not shown`);
  assert.equal(row.children[0].textContent, EN.t(key), name);
};
const noteOf = (m, name) => m.one(`[data-monitoring-note="${name}"]`)?.textContent ?? null;
const href = node => node?.getAttribute('href') ?? null;
const click = async (m, key) => { m.press(m.keyed(key)); await m.settle(); };
const WINDOW = `window:${IDS.window}`;
const selected = m => m.m2().state.form.targets[WINDOW]?.selected ?? [];
const MEMBERS = M2.MR5.data.members;
const time = iso => `${iso.slice(0, 10)} ${iso.slice(11, 19)} (UTC)`;

test('W: the M2 place of each window page row', async () => {
  const m = await mountedM2(), panel = m.panel('promotion-window'), form = m.panel('promotion-form'), data = M2.MR5.data;
  const articles = m.within(panel, '[data-capture-id]'), first = articles[0], one = MEMBERS[0];
  await place('P01', () => assert.equal(m.document.title, TITLE('promotion.title.window')));
  await place('P02 P04', () => {
    const topic = m.within(panel, '[data-monitoring-link="window-topic"]');
    assert.deepEqual(topic.map(node => [href(node), node.textContent]), [['/monitoring/topics/cushion', EN.t('monitoring.window.topicLink')]]);
  });
  await place('P03', () => {
    assert.equal(m.within(panel, '[data-monitoring-title="window"]')[0].textContent, EN.t('monitoring.window.title'));
    labelled(panel, 'window_id', 'monitoring.field.windowId');
    assert.equal(value(panel, 'window_id'), IDS.window);
  });
  await place('P05', () => {
    labelled(panel, 'window_start', 'monitoring.field.windowStart');
    labelled(panel, 'window_end', 'monitoring.field.windowEnd');
    assert.deepEqual([value(panel, 'window_start'), value(panel, 'window_end')], [time(data.window_start), time(data.window_end)]);
  });
  await place('P06', () => { labelled(panel, 'market_coverage', 'monitoring.field.marketCoverage'); assert.equal(value(panel, 'market_coverage'), EN.t('monitoring.marketCoverage.unknown')); });
  await place('P07', () => {
    const coverage = m.within(panel, '[data-monitoring-section="coverage"]')[0], acquisition = m.within(panel, '[data-monitoring-section="acquisition"]')[0];
    for (const name of ['scanned_records', 'selected_records', 'duplicate_records']) assert.equal(value(coverage, name), String(data.coverage[name]), name);
    assert.deepEqual([value(acquisition, 'requests'), value(panel, 'collected_by')], [String(data.acquisition.requests), data.collected_by]);
    const imported = m.within(panel, '[data-monitoring-field="imported_at"]')[0];
    for (let node = imported; node; node = node.parentNode) assert.ok(!node.hasAttribute?.('data-capture-id'), 'the window time is not a capture time');
    assert.equal(value(imported, 'imported_at'), time(data.imported_at));
    assert.equal(m.within(panel, '[data-monitoring-value="topic_revision_id"]').length, 0, 'the revision ID is dropped');
  });
  await place('P08', () => assert.equal(m.within(form, '[data-form-heading]')[0].textContent, EN.t('promotion.form.title')));
  await place('P09', () => assert.equal(noteOf(m, 'limit'), EN.t('promotion.form.limit')));
  await place('P10', () => assert.equal(noteOf(m, 'inherited'), EN.t('promotion.form.inherited')));
  await place('P11', () => assert.equal(noteOf(m, 'no-request'), EN.t('promotion.form.noRequest')));
  await place('P12', () => {
    assert.deepEqual(m.within(panel, '[type="checkbox"]').map(node => node.getAttribute('data-key')), IDS.members.map(id => `select-${id}`));
    for (const [index, item] of MEMBERS.entries()) {
      assert.equal(m.keyed(`select-${item.observation_id}`).parentNode.textContent,
        EN.t('promotion.form.captureLabel', {id: item.native_id, time: value(articles[index], 'captured_at')}));
    }
  });
  await place('P15', () => { assert.ok(m.within(panel, '[type="checkbox"]').every(node => node.checked === false)); assert.deepEqual(selected(m), []); });
  await place('P16', () => assert.equal(m.keyed('promote').textContent, EN.t('promotion.form.submit')));
  await place('P19', () => assert.deepEqual(articles.map(node => node.getAttribute('data-capture-id')), IDS.members));
  await place('P20', () => {
    const detail = first.querySelector('[data-monitoring-link="capture"]'), source = first.querySelector('[data-monitoring-link="source"]');
    assert.deepEqual([href(detail), detail.textContent], [`/monitoring/observations/${one.observation_id}`, EN.t('monitoring.capture.detailLink')]);
    assert.deepEqual([href(source), source.textContent], [one.source_reference, EN.t('monitoring.capture.sourceLink')]);
  });
  await place('P22', () => {
    assert.equal(first.querySelector('[data-capture-text]').textContent, one.body.text);
    for (const name of ['like_count', 'repost_count', 'reply_count', 'view_count']) assert.ok(first.querySelector(`[data-monitoring-field="${name}"]`), name);
  });
  await place('P23', () => {
    for (const name of ['captured_at', 'published_at', 'metric_measured_at', 'imported_at', 'retain_until']) {
      assert.equal(value(first, name), one[name] === null ? EN.t('monitoring.value.unknownTime') : time(one[name]), name);
    }
  });
  await place('P24', () => assert.equal(value(first, 'missing_fields'), one.missing_fields.length ? one.missing_fields.map(name => EN.t(`monitoring.missingField.${name}`)).join(', ')
    : EN.t('monitoring.capture.noneMissing')));
  await place('P25', () => assert.deepEqual([value(first, 'capture_id'), value(first, 'policy_context_id')], [one.capture_id, one.policy_context_id]));
  await place('P26 P124', () => {
    const details = first.querySelector('[data-monitoring-details="acquisition"]');
    assert.deepEqual([details.tagName, details.hasAttribute('open'), details.children[0].textContent], ['DETAILS', false, EN.t('monitoring.capture.acquisition')]);
    const meanings = m.within(details, '[data-monitoring-note="metric"]').map(node => node.textContent);
    assert.deepEqual(meanings, ['like_count', 'repost_count', 'reply_count', 'view_count'].map(name => EN.t(`monitoring.metric.${name}.meaning`)));
  });
  await place('P81', () => {
    assert.equal(m.within(m.panel('promotion-list'), '[data-list-heading="promotions"]')[0].textContent, EN.t('promotion.list.title'));
    assert.deepEqual(m.all('[data-promotion-rows] li').length, 1);
    assert.equal(href(m.keyed(`promotion-${IDS.promotion}`)), ADDRESS.promotion);
  });
  await click(m, `select-${IDS.members[0]}`);
  await click(m, 'promote');
  await place('P83', () => {
    assert.deepEqual(m.commands.map(item => [item.path, Object.keys(item.body).sort(), item.body.payload]), [[PATHS.promotions, ['payload', 'request_id'], {observation_ids: [IDS.members[0]]}]]);
  });
});

test('W: the window states (P13, P14, P17, P18, P21, P27, P112–P114, P123)', async () => {
  const unknown = changed(M2.MR5, data => { Object.assign(data.members[0], {captured_at: null, missing_fields: []}); Object.assign(data.members[1], {state: 'permission_denied', body: null}); });
  const m = await mountedM2({server: {[PATHS.members]: unknown}}), [a, b] = IDS.members;
  await place('P13', () => assert.equal(m.keyed(`select-${a}`).parentNode.textContent,
    EN.t('promotion.form.captureLabel', {id: MEMBERS[0].native_id, time: EN.t('monitoring.value.unknownTime')})));
  await place('P14 P21', () => {
    assert.equal(m.keyed(`select-${b}`), null);
    const lost = m.one(`[data-capture-id="${b}"]`);
    assert.equal(lost.querySelector('[data-capture-state]').textContent, EN.t('monitoring.captureState.permission_denied'));
    assert.equal(lost.querySelector('[data-capture-text]'), null);
  });
  await place('P23 P24', () => {
    const article = m.one(`[data-capture-id="${a}"]`);
    assert.deepEqual([value(article, 'captured_at'), value(article, 'missing_fields')], [EN.t('monitoring.value.unknownTime'), EN.t('monitoring.capture.noneMissing')]);
  });
  const reader = await mountedM2({server: {[PATHS.promotions]: changed(M2.IR3, data => { data.monitoring_operator = false; }, [])}});
  await place('P17', () => {
    assert.deepEqual([reader.all('[type="checkbox"]').length, reader.keyed('promote'), noteOf(reader, 'operator')], [0, null, EN.t('monitoring.operatorRequired')]);
    assert.equal(reader.within(reader.panel('promotion-window'), '[data-capture-id]').length, MEMBERS.length);
  });
  const refused = await mountedM2({command: () => refusal('conflict', 'promotion_request_conflict')});
  await click(refused, `select-${a}`);
  await click(refused, 'promote');
  await place('P18 P112 P113', () => {
    const shown = refused.one('[data-monitoring-refusal]');
    assert.equal(shown.textContent, EN.t('monitoring.result.refused', {reason: EN.t('promotion.reason.promotion_request_conflict')}));
    assert.equal(shown.getAttribute('data-value'), 'promotion_request_conflict');
    assert.ok(!refused.visible().includes('promotion_request_conflict'), 'the code is not visible text');
    assert.deepEqual(selected(refused), [a], 'the selection stays');
  });
  await click(refused, 'promote');
  await place('P18', () => assert.notEqual(refused.commands[1].body.request_id, refused.commands[0].body.request_id, 'a new promote has a new request ID'));
  const lost = await mountedM2({command: () => LOST});
  await click(lost, `select-${a}`);
  await click(lost, 'promote');
  await click(lost, 'resend');
  await place('P18', () => assert.deepEqual(lost.commands[1].body, lost.commands[0].body, 'resend keeps the request ID'));
  const failed = await mountedM2({server: {[PATHS.members]: failure('unavailable')}});
  await place('P114', () => assert.equal(failed.within(failed.panel('promotion-window'), '[data-key="retry"]')[0].textContent, EN.t('monitoring.view.retry')));
  const empty = await mountedM2({server: {[PATHS.members]: changed(M2.MR5, data => Object.assign(data, {members: [], member_count: 0}))}});
  await place('P123', () => {
    assert.deepEqual([noteOf(empty, 'empty'), noteOf(empty, 'no-members')], [EN.t('promotion.form.empty'), EN.t('monitoring.window.noMembers')]);
    assert.equal(empty.keyed('promote').disabled, true);
    assert.ok(!empty.enabled().includes('promote'));
  });
  const paged = await mountedM2({server: {[PATHS.members]: changed(M2.MR5, data => { data.next_cursor = 'p2'; }),
    [`${PATHS.members}?cursor=p2`]: changed(M2.MR5, data => Object.assign(data, {members: [member(1)], member_count: 1, next_cursor: null}))}});
  await click(paged, `select-${a}`);
  await click(paged, 'next-members');
  await place('P27', () => {
    assert.deepEqual(paged.within(paged.panel('promotion-window'), '[data-capture-id]').map(node => node.getAttribute('data-capture-id')), [member(1).observation_id]);
    assert.deepEqual(selected(paged), [a], 'the selection stays over the pages');
  });
});

/** The alert view of a method: the controversy alert uses the recorded M1 controversy assessment (MR8). */
function alertServer(method, change = () => {}, allowed) {
  if (method === 'volume') return {[PATHS.investigations]: changed(M2.IR1, change, allowed)};
  const ir1 = changed(M2.IR1, data => { Object.assign(data.alert, {method: 'controversy', assessment_id: M1.controversy}); change(data); }, allowed);
  return {[`/monitoring/alerts/controversy/${IDS.alert}/investigations`]: ir1};
}
const CONTROVERSY_ADDRESS = `/monitoring/semantic-alerts/${IDS.alert}`;

test('A, C: the M2 place of the alert form rows (P28–P38)', async () => {
  const m = await mountedM2({path: ADDRESS.alert}), form = m.panel('investigation-form');
  await place('P28', () => assert.equal(m.document.title, TITLE('investigation.title.volumeAlert')));
  const c = await mountedM2({path: CONTROVERSY_ADDRESS, server: alertServer('controversy')});
  await place('P29', () => assert.equal(c.document.title, TITLE('investigation.title.controversyAlert')));
  await place('P30', () => assert.equal(m.within(form, '[data-form-heading]')[0].textContent, EN.t('investigation.form.title')));
  await place('P31', () => assert.equal(noteOf(m, 'note'), EN.t('investigation.form.note', {query: M2.IR1.data.alert.query})));
  await place('P32', () => assert.equal(noteOf(m, 'gap'), EN.t('investigation.form.gapNote')));
  await place('P33', () => assert.deepEqual([m.keyed('synthetic').checked, m.keyed('synthetic').parentNode.textContent], [false, EN.t('investigation.form.synthetic')]));
  await place('P34', () => assert.equal(m.keyed('investigate').textContent, EN.t('investigation.form.submit')));
  await place('P35', () => {
    for (const view of [m, c]) assert.deepEqual(view.enabled().filter(key => ['synthetic', 'investigate'].includes(key)), ['synthetic', 'investigate']);
    assert.equal(noteOf(m, 'operator'), null, 'no operator role is necessary');
  });
  const lost = await mountedM2({path: ADDRESS.alert, server: alertServer('volume', data => { data.alert.current_support = 'unavailable'; }, [])});
  await place('P36', () => {
    assert.ok(!lost.enabled().includes('investigate'));
    assert.equal(noteOf(lost, 'support'), EN.t('investigation.reason.alert_context_support_unavailable'));
  });
  const refused = await mountedM2({path: ADDRESS.alert, command: () => refusal('conflict', 'alert_investigation_request_conflict')});
  await click(refused, 'synthetic');
  await click(refused, 'investigate');
  await place('P37', () => {
    assert.equal(refused.one('[data-monitoring-refusal]').textContent,
      EN.t('monitoring.result.refused', {reason: EN.t('investigation.reason.alert_investigation_request_conflict')}));
    assert.equal(value(refused.panel('investigation-alert'), 'alert_id'), IDS.alert, 'the alert stays visible');
    assert.equal(refused.keyed('synthetic').checked, true, 'F3 stays');
  });
  await place('P38', () => {
    assert.equal(m.all('[data-investigation-rows] li').length, 1);
    assert.equal(href(m.keyed(`investigation-${IDS.investigation}`)), ADDRESS.investigation);
  });
});

test('A: the M2 place of the volume alert detail rows (P84–P102)', async () => {
  const m = await mountedM2({path: ADDRESS.alert}), evidence = m.panel('investigation-evidence'), mr8 = M2.MR8.data;
  await place('P84 P85', () => {
    const back = m.within(evidence, '[data-monitoring-link="history"]')[0], inbox = m.within(evidence, '[data-monitoring-link="inbox"]')[0];
    assert.deepEqual([href(back), back.textContent, href(inbox)], ['/monitoring/assessments', EN.t('monitoring.assessment.back'), '/inbox']);
  });
  await place('P86', () => assert.equal(m.within(evidence, '[data-monitoring-title="assessment"]')[0].textContent, EN.t('monitoring.assessment.volumeTitle')));
  await place('P87', () => {
    labelled(evidence, 'outcome', 'monitoring.field.outcome');
    labelled(evidence, 'current_support', 'monitoring.field.currentSupport');
    assert.deepEqual([value(evidence, 'outcome'), value(evidence, 'current_support')], [EN.t('monitoring.outcome.significant_change'), EN.t('monitoring.currentSupport.available')]);
  });
  await place('P88', () => {
    const comparison = m.within(evidence, '[data-monitoring-section="comparison"]')[0];
    assert.deepEqual(['baseline_posts', 'detection_posts', 'increase_posts'].map(name => value(comparison, name)),
      [String(mr8.comparison.baseline_posts), String(mr8.comparison.detection_posts), String(mr8.comparison.increase_posts)]);
  });
  const bound = await mountedM2({path: ADDRESS.alert, server: {[PATHS.assessment]: changed(M2.MR8, data => { data.comparison.count_bound = 'lower_bound'; })}});
  await place('P88', () => {
    const comparison = bound.one('[data-monitoring-section="comparison"]');
    assert.deepEqual([value(comparison, 'baseline_posts'), value(comparison, 'detection_posts')],
      [String(mr8.comparison.baseline_posts), EN.t('monitoring.value.atLeast', {value: String(mr8.comparison.detection_posts)})]);
  });
  await place('P90', () => assert.equal(noteOf(m, 'no-limitation'), EN.t('monitoring.volume.noLimitation')));
  const claimless = await mountedM2({path: ADDRESS.alert, server: {[PATHS.assessment]: changed(M2.MR8, data => {
    Object.assign(data, {comparison: null, limitations: ['collection_saturated']});
    data.windows.baseline = null;
  })}});
  await place('P89', () => { assert.equal(noteOf(claimless, 'no-claim'), EN.t('monitoring.volume.noClaim')); assert.equal(claimless.all('[data-monitoring-section="comparison"]').length, 0); });
  await place('P90', () => assert.deepEqual(claimless.all('[data-monitoring-limitations] li').map(node => node.textContent), [EN.t('monitoring.limitation.collection_saturated')]));
  await place('P94', () => assert.equal(noteOf(claimless, 'baseline-missing'), EN.t('monitoring.volume.baselineMissing')));
  await place('P91', () => {
    const method = m.within(evidence, '[data-monitoring-section="method"]')[0];
    assert.deepEqual([value(method, 'name'), value(method, 'version')],
      [EN.t(`monitoring.methodName.${mr8.method_document.name}`), EN.t(`monitoring.methodVersion.${mr8.method_document.version}`)]);
  });
  await place('P92', () => {
    const alert = m.panel('investigation-alert');
    assert.deepEqual([value(alert, 'alert_id'), value(alert, 'notification_id')], [IDS.alert, M2.IR1.data.alert.notification_id]);
    assert.equal(m.within(evidence, '[data-monitoring-link="investigate"]').length, 0, 'the link of the page to itself is dropped');
  });
  await place('P93', () => {
    assert.deepEqual(['baseline', 'detection'].map(name => m.within(evidence, `[data-monitoring-section="window-${name}"]`)[0].children[0].textContent),
      [EN.t('monitoring.volume.baselineWindow'), EN.t('monitoring.volume.detectionWindow')]);
  });
  await place('P95', () => {
    assert.deepEqual([value(evidence, 'recorded_by'), value(evidence, 'actor_kind')], [mr8.recorded_by, EN.t(`monitoring.actorKind.${mr8.actor_kind}`)]);
    labelled(evidence, 'recorded_by', 'monitoring.field.recordedBy');
  });
  const detection = m.within(evidence, '[data-monitoring-section="window-detection"]')[0];
  await place('P96 P98', () => {
    const topic = detection.querySelector('[data-monitoring-link="window-topic"]');
    assert.deepEqual([href(topic), topic.textContent], ['/monitoring/topics/cushion', EN.t('monitoring.window.topicLink')]);
  });
  await place('P97', () => { assert.equal(detection.children[1].textContent, EN.t('monitoring.window.title')); assert.equal(value(detection, 'window_id'), M2.IR1.data.alert.detection_window_id); });
  await place('P99', () => {
    const window = mr8.windows.detection;
    assert.deepEqual([value(detection, 'window_start'), value(detection, 'window_end'), value(detection, 'market_coverage')],
      [time(window.window_start), time(window.window_end), EN.t('monitoring.marketCoverage.unknown')]);
  });
  m.press(detection.querySelector('[data-action="select-window"]'));
  await m.settle();
  await place('P100 P101', () => {
    assert.equal(m.inspector.querySelector('[data-monitoring-value="window_id"]').textContent, IDS.window);
    assert.ok(m.inspector.querySelector('[data-monitoring-section="coverage"]'));
    assert.equal(m.inspector.querySelectorAll('[data-capture-id]').length, MEMBERS.length);
  });
  const lost = await mountedM2({path: `${ADDRESS.alert}?window=${IDS.window}`,
    server: {[PATHS.members]: changed(M2.MR5, data => Object.assign(data.members[0], {state: 'source_withdrawn', body: null}))}});
  await place('P102', () => {
    const article = lost.inspector.querySelector(`[data-capture-id="${IDS.members[0]}"]`);
    assert.equal(article.querySelector('[data-capture-state]').textContent, EN.t('monitoring.captureState.source_withdrawn'));
    assert.equal(article.querySelector('[data-capture-text]'), null);
  });
});

test('C: the M2 place of the controversy alert detail rows (P103–P111)', async () => {
  const m = await mountedM2({path: CONTROVERSY_ADDRESS, server: alertServer('controversy')}), evidence = m.panel('investigation-evidence');
  const shown = name => value(evidence, name);
  await place('P84', () => assert.equal(href(m.within(evidence, '[data-monitoring-link="history"]')[0]), '/monitoring/semantic-assessments'));
  await place('P103', () => {
    assert.equal(m.within(evidence, '[data-monitoring-title="assessment"]')[0].textContent, EN.t('monitoring.assessment.controversyTitle'));
    assert.equal(noteOf(m, 'provisional'), EN.t('monitoring.controversy.provisionalNote'));
  });
  await place('P104', () => assert.deepEqual(['status', 'outcome', 'current_support', 'usable', 'reason'].map(shown),
    [EN.t('monitoring.status.succeeded'), EN.t('monitoring.outcome.possible_controversy'), EN.t('monitoring.currentSupport.available'), EN.t('monitoring.value.yes'),
      EN.t('monitoring.value.none')]));
  await place('P105', () => assert.equal(noteOf(m, 'no-baseline'), EN.t('monitoring.controversy.noBaseline')));
  await place('P106', () => {
    const [judgment] = m.within(evidence, '[data-judgment]');
    assert.equal(m.within(evidence, '[data-judgment]').length, 10);
    assert.deepEqual([value(judgment, 'position'), judgment.querySelector('[data-judgment-excerpt]').textContent, judgment.querySelector('[data-judgment-span]').textContent],
      [EN.t('monitoring.position.quality_concern'), 'cushion sample 100', EN.t('monitoring.controversy.span', {start: '0', end: '18'})]);
    const capture = judgment.querySelector('[data-monitoring-link="judgment-capture"]');
    assert.match(href(capture), new RegExp(`^/monitoring/observations/${U}$`));
  });
  await place('P108', () => {
    assert.equal(m.within(evidence, '[data-monitoring-limitations] li').length, 9);
    assert.equal(m.within(evidence, '[data-monitoring-limitations] li')[0].textContent, EN.t('monitoring.limitation.collection_saturated'));
    assert.ok(m.within(evidence, '[data-monitoring-section="model"]')[0].querySelector('[data-monitoring-value="model"]'));
  });
  await place('P95 P109', () => {
    assert.deepEqual([shown('generated_by'), m.within(evidence, '[data-monitoring-inputs] li').length], ['monitoring-quality-model', 10]);
    assert.match(shown('input_digest'), /^[0-9a-f]{64}$/);
    assert.equal(shown('recorded_by'), 'monitoring-operator');
  });
  await place('P110', () => {
    assert.match(href(m.within(evidence, '[data-monitoring-link="cost"]')[0]), new RegExp(`^/costs/${U}$`));
    assert.equal(value(m.within(evidence, '[data-monitoring-section="usage"]')[0], 'input_tokens'), '100');
  });
  await place('P111', () => {
    const section = m.within(evidence, '[data-monitoring-section="window-window"]')[0];
    assert.deepEqual([section.children[0].textContent, Boolean(section.querySelector('[data-action="select-window"]'))], [EN.t('monitoring.assessment.window'), true]);
    assert.match(shown('notification_id'), new RegExp(`^${U}$`));
  });
  const quiet = await mountedM2({path: CONTROVERSY_ADDRESS, server: {...alertServer('controversy'),
    [`/monitoring/assessments/controversy/${M1.controversy}`]: recorded('controversy', data => Object.assign(data, {usable: false, judgments: [], judgment_count: 0}))}});
  await place('P107', () => assert.equal(noteOf(quiet, 'finding-unavailable'), EN.t('monitoring.controversy.findingUnavailable')));
});

const record = change => ({[PATHS.record]: changed(M2.IR2, change)});
const KNOW = M2.IR2.data.knowledge;

test('I: the M2 place of each saved investigation row (P39–P71, P118–P121)', async () => {
  const m = await mountedM2({path: ADDRESS.investigation}), panel = m.panel('investigation-record'), knowledge = m.panel('investigation-knowledge');
  const explanation = m.panel('investigation-explanation'), ir2 = M2.IR2.data;
  await place('P39', () => assert.equal(m.document.title, TITLE('investigation.title.record')));
  await place('P40', () => {
    for (const name of ['recorded_at', 'recorded_by', 'actor_kind', 'method_version']) assert.ok(panel.querySelector(`[data-monitoring-field="${name}"]`), name);
    assert.deepEqual([value(panel, 'recorded_by'), value(panel, 'method_version'), value(panel, 'recorded_at')], [ir2.recorded_by, ir2.method_version, time(ir2.recorded_at)]);
  });
  await place('P41', () => {
    assert.equal(m.within(explanation, '[data-panel-heading]')[0].textContent, EN.t('investigation.explanation.title'));
    assert.equal(value(explanation, 'finding'), EN.t('investigation.finding.existing_support_matches'));
  });
  await place('P42', () => assert.equal(value(explanation, 'selected_context_members'), String(ir2.explanation.selected_context_members)));
  await place('P43', () => assert.equal(value(explanation, 'alert_outcome'), EN.t('monitoring.outcome.significant_change')));
  await place('P45', () => assert.equal(noteOf(m, 'uncertainty'), EN.t('investigation.uncertainty.literal_context_only')));
  await place('P46', () => assert.equal(value(explanation, 'gaps'), EN.t('investigation.gap.none')));
  await place('P47', () => {
    const evidence = m.panel('investigation-evidence');
    assert.equal(m.within(evidence, '[data-panel-heading]')[0].textContent, EN.t('investigation.section.assessment'));
    assert.equal(m.within(evidence, '[data-monitoring-title="assessment"]')[0].textContent, EN.t('monitoring.assessment.volumeTitle'));
  });
  await place('P48', async () => {
    const windows = m.all('[data-dependency]');
    assert.deepEqual(windows.map(node => node.getAttribute('data-dependency')), ir2.recent_dependencies.map(item => item.window_id));
    const [first] = ir2.recent_dependencies;
    assert.equal(href(m.keyed(`capture-${first.observation_ids[0]}`)), `/monitoring/observations/${first.observation_ids[0]}`);
    m.press(m.keyed(`dependency-${first.window_id}`));
    await m.settle();
    assert.equal(new URL(m.place.href).searchParams.get('window'), first.window_id, 'the window ID selects the window');
  });
  await place('P49', () => {
    assert.equal(m.within(knowledge, '[data-panel-heading]')[0].textContent, EN.t('investigation.section.knowledge'));
    assert.equal(href(m.within(knowledge, '[data-monitoring-link="knowledge-result"]')[0]), `/knowledge/results/${KNOW.result_id}`);
  });
  await place('P50', () => assert.equal(href(m.within(knowledge, '[data-monitoring-link="knowledge-search"]')[0]), '/knowledge/search'));
  await place('P51', () => assert.deepEqual(['queried_at', 'producer_id', 'producer_kind', 'method_version', 'purpose'].map(name => value(knowledge, name)),
    [time(KNOW.queried_at), KNOW.producer_id, EN.t('monitoring.actorKind.human'), KNOW.method_version, EN.t('investigation.purpose.display')]));
  await place('P52', () => { const scope = value(knowledge, 'scope'); assert.ok(scope.includes(KNOW.scope.text) && scope.includes(String(KNOW.scope.limit)), scope); });
  await place('P53', () => {
    for (const name of ['publications_scanned', 'matched_members', 'member_limit']) assert.equal(value(knowledge, name), String(KNOW.coverage[name]), name);
    assert.equal(value(knowledge, 'scan_bound'), null, 'the digests and bounds of the result page are dropped');
  });
  await place('P54', () => { for (const name of ['available_members', 'unavailable_members', 'superseded_members']) assert.equal(value(knowledge, name), String(KNOW.current_coverage[name]), name); });
  await place('P55', () => assert.deepEqual(m.all('[data-knowledge-unknowns] li').map(node => node.textContent), KNOW.unknowns.map(code => EN.t(`investigation.unknown.${code}`))));
  const [one] = KNOW.members, article = m.one(`[data-knowledge-member="${one.observation_id}"]`);
  await place('P58 P119', () => {
    assert.equal(article.children[0].textContent, one.observation_id);
    assert.ok(article.querySelector('[data-monitoring-field="freshness"]'));
    assert.equal(m.within(article, '[data-member-unknowns] li').length, one.unknowns.length);
  });
  await place('P59', () => assert.equal(m.all('[data-knowledge-support]').length, KNOW.support.length));
  await place('P60', () => assert.deepEqual([value(article, 'publication_id'), value(article, 'derivation_id')], [one.publication_id, one.derivation_id]));
  await place('P63', () => assert.deepEqual([value(article, 'captured_at'), value(article, 'source_as_of'), value(article, 'ingested_at')],
    [time(one.captured_at), EN.t('monitoring.value.unknownTime'), time(one.ingested_at)]));
  await place('P64', () => assert.deepEqual([value(article, 'mapper_key'), value(article, 'policy_version'), value(article, 'derived_at')],
    [one.mapper_key, one.policy_version, time(one.derived_at)]));
  await place('P65 P121', () => assert.equal(href(m.keyed(`publication-${one.publication_id}`)), `/knowledge/publications/${one.publication_id}`));
  await place('P66', () => {
    const [assertion] = KNOW.assertions, node = m.all('[data-monitoring-field="assertion_id"]').find(row => row.textContent.includes(assertion.assertion_id)).parentNode;
    assert.deepEqual([value(node, 'native_id'), value(node, 'state')], [assertion.native_id, EN.t('investigation.assertionState.not_returned')]);
  });
  await place('P68', () => assert.equal(noteOf(m, 'no-claims'), EN.t('investigation.claims.empty')));
  await place('P118', () => {
    const source = article.querySelector('[data-monitoring-link="source"]');
    assert.deepEqual([href(source), source.textContent], [one.source_reference, EN.t('monitoring.capture.sourceLink')]);
  });
  await place('P120', () => assert.equal(href(m.one('[data-monitoring-link="alert"]')), ADDRESS.alert));
  await place('P83', () => assert.equal(m.calls.filter(call => call.startsWith('POST')).length, 0, 'a read sends no command'));
});

test('I: the investigation states (P44, P46, P53, P56, P57, P61, P62, P67, P69, P70, P71, P118, P119)', async () => {
  const withheld = await mountedM2({path: ADDRESS.investigation, server: record(data => Object.assign(data, {explanation_state: 'withheld', explanation: null,
    gaps: ['existing_kb_context_missing']}))});
  await place('P44', () => assert.equal(noteOf(withheld, 'withheld'), EN.t('investigation.explanation.withheld')));
  await place('P46', () => assert.deepEqual(withheld.all('[data-investigation-gaps] li').map(node => node.textContent), [EN.t('investigation.gap.existing_kb_context_missing')]));
  const claim = id => ({observation_id: KNOW.members[0].observation_id, claim_id: id, run_id: 'cccccccc-0000-4000-8000-000000000001',
    method_version: 'caption-literal-rules-v1', catalog_id: 'k-f12', truncated: false});
  const supported = {...claim('cccccccc-0000-4000-8000-000000000002'), state: 'supported', reason: null, predicate: 'brand_mention', value: 'b1-orbelle',
    span_text: 'Orbelle', review_status: 'provisional', basis: 'derived'};
  const lost = {...claim('cccccccc-0000-4000-8000-000000000003'), state: 'unavailable', reason: 'source_support_withdrawn_or_denied', predicate: null, value: null,
    span_text: null, review_status: null, basis: null};
  const changes = await mountedM2({path: ADDRESS.investigation, server: record(data => {
    const knowledge = data.knowledge, base = knowledge.members[0];
    knowledge.coverage.diagnostics = ['derived_targets_limited'];
    knowledge.members = [{...base, availability: 'unavailable'}, {...base, observation_id: 'dddddddd-0000-4000-8000-000000000001', support_status: 'superseded_review_required'},
      {...base, observation_id: 'dddddddd-0000-4000-8000-000000000002', source_reference: 'local-fixture:cushion-metrics'}];
    knowledge.member_count = 3;
    Object.assign(knowledge, {metrics: [{observation_id: base.observation_id, metric_id: 'eeeeeeee-0000-4000-8000-000000000001', definition: 'test.followers.v1',
      value: '17', measured_at: null}], metric_count: 1, claims: [supported, lost], claim_count: 2});
  })});
  await place('P53', () => assert.deepEqual(changes.all('[data-knowledge-diagnostics] li').map(node => node.textContent), [EN.t('investigation.unknown.derived_targets_limited')]));
  await place('P61', () => assert.equal(noteOf(changes, 'member-unavailable'), EN.t('investigation.member.unavailable')));
  await place('P62', () => assert.equal(noteOf(changes, 'superseded'), EN.t('investigation.member.superseded')));
  await place('P118', () => assert.equal(noteOf(changes, 'no-source'), EN.t('investigation.member.sourceUnavailable')));
  await place('P67', () => {
    const node = changes.all('[data-monitoring-field="metric_id"]')[0].parentNode;
    assert.deepEqual([value(node, 'definition'), value(node, 'value'), value(node, 'measured_at')], ['test.followers.v1', '17', EN.t('monitoring.value.unknownTime')]);
  });
  await place('P68 P69 P119', () => {
    const claims = changes.all('[data-knowledge-claim]');
    assert.deepEqual(claims.map(node => node.children[0].textContent), [supported.claim_id, lost.claim_id]);
    assert.deepEqual(['run_id', 'method_version', 'catalog_id', 'predicate', 'span_text', 'review_status', 'basis'].map(name => value(claims[0], name)),
      [supported.run_id, supported.method_version, supported.catalog_id, EN.t('investigation.predicate.brand_mention'), 'Orbelle',
        EN.t('investigation.reviewStatus.provisional'), EN.t('investigation.claimBasis.derived')]);
    assert.ok(changes.visible().split('\n').includes(EN.t('investigation.claims.title')));
  });
  await place('P70', () => {
    const node = changes.all('[data-knowledge-claim]')[1];
    assert.deepEqual([value(node, 'state'), value(node, 'reason')], [EN.t('investigation.claimState.unavailable'), EN.t('investigation.claimReason.source_support_withdrawn_or_denied')]);
  });
  const empty = await mountedM2({path: ADDRESS.investigation, server: record(data => Object.assign(data.knowledge, {members: [], member_count: 0}))});
  await place('P57', () => assert.equal(noteOf(empty, 'no-members'), EN.t('investigation.members.empty')));
  const synthetic = await mountedM2({path: `${ADDRESS.investigation}?include_synthetic=yes`,
    server: {[`${PATHS.record}?synthetic=true`]: changed(M2.IR2, data => { data.include_synthetic = true; })}});
  await place('P56 P71', () => {
    assert.ok(synthetic.calls.includes(`GET ${PATHS.record}?synthetic=true`));
    assert.equal(noteOf(synthetic, 'synthetic'), EN.t('investigation.syntheticEnabled'));
  });
});

test('R: the M2 place of each promotion result row (P72–P80, P122)', async () => {
  const m = await mountedM2({path: ADDRESS.promotion}), panel = m.panel('promotion-record'), ir4 = M2.IR4.data;
  await place('P72', () => assert.equal(m.document.title, TITLE('promotion.title.record')));
  await place('P73', () => assert.deepEqual([value(panel, 'status'), value(panel, 'recorded_by'), value(panel, 'recorded_at')],
    [EN.t('promotion.status.unavailable'), ir4.recorded_by, time(ir4.recorded_at)]));
  await place('P74', () => assert.deepEqual([href(m.one('[data-monitoring-link="window"]')), m.one('[data-monitoring-link="window"]').textContent],
    [ADDRESS.window, EN.t('promotion.record.windowLink')]));
  await place('P75', () => assert.equal(noteOf(m, 'history'), EN.t('promotion.record.historyNote')));
  await place('P76', () => assert.equal(noteOf(m, 'synthetic'), EN.t('promotion.record.syntheticNote')));
  await place('P122', () => {
    assert.deepEqual(m.all('[data-promotion-item]').map(node => value(node, 'state')), ir4.items.map(item => EN.t(`promotion.itemState.${item.state}`)));
    assert.equal(m.all('[data-key]').filter(node => node.getAttribute('data-key').startsWith('publication-')).length, 0);
  });
  const publication = 'bbbbbbbb-0000-4000-8000-000000000001', run = 'bbbbbbbb-0000-4000-8000-000000000002', observation = 'bbbbbbbb-0000-4000-8000-000000000003';
  const items = [{monitoring_observation_id: IDS.members[0], state: 'published', run_id: run, observation_id: observation, publication_id: publication},
    {monitoring_observation_id: IDS.members[1], state: 'quarantined', run_id: run, observation_id: observation, publication_id: null},
    {monitoring_observation_id: IDS.members[2], state: 'not_in_window', run_id: null, observation_id: null, publication_id: null}];
  const r = await mountedM2({path: ADDRESS.promotion, server: {[PATHS.promotion]: changed(M2.IR4, data => Object.assign(data, {status: 'partial', item_count: 3, items}))}});
  const shown = r.all('[data-promotion-item]');
  await place('P77', () => {
    assert.deepEqual(shown.map(node => node.getAttribute('data-promotion-item')), items.map(item => item.monitoring_observation_id), 'selection order');
    assert.deepEqual(shown.map(node => href(node.querySelector(`[data-key="item-${node.getAttribute('data-promotion-item')}"]`))),
      items.map(item => `/monitoring/observations/${item.monitoring_observation_id}`));
    assert.deepEqual(shown.map(node => value(node, 'state')), items.map(item => EN.t(`promotion.itemState.${item.state}`)));
  });
  await place('P78', () => assert.deepEqual([href(r.keyed(`publication-${publication}`)), r.keyed(`publication-${publication}`).textContent],
    [`/knowledge/publications/${publication}?include_synthetic=yes`, EN.t('promotion.record.publicationLink')]));
  await place('P79', () => assert.deepEqual([value(shown[0], 'run_id'), value(shown[0], 'observation_id')], [run, observation]));
  await place('P80', () => {
    assert.deepEqual(shown.slice(1).map(node => r.within(node, 'a').length), [1, 1], 'only the capture link');
    assert.deepEqual([value(shown[1], 'run_id'), value(shown[1], 'observation_id')], [run, observation], 'a quarantined item shows its run and observation');
  });
});

test('X: the error and state rows (P82, P112–P117)', async () => {
  const missing = await mountedM2({path: ADDRESS.promotion, server: {[PATHS.promotion]: failure('not_found')}});
  await place('P115', () => {
    assert.equal(missing.one('[data-monitoring-state]').textContent, EN.t('monitoring.notFound'));
    assert.equal(value(missing.panel('promotion-record'), 'promotion_id'), IDS.promotion);
  });
  const malformed = await mountedM2({path: '/monitoring/promotions/not-an-id'});
  await place('P115', () => {
    assert.equal(malformed.one('[data-monitoring-state]').textContent, EN.t('monitoring.notFound'));
    assert.ok(!malformed.calls.some(call => call.includes('/monitoring/promotions/')));
  });
  const down = await mountedM2({path: ADDRESS.promotion, server: {[PATHS.promotion]: failure('unavailable')}});
  await place('P116 P114', () => {
    assert.equal(down.one('[data-monitoring-state]').textContent, EN.t('monitoring.view.unavailable'));
    assert.equal(down.keyed('retry').textContent, EN.t('monitoring.view.retry'));
  });
  const excluded = await mountedM2({path: ADDRESS.investigation, server: {[PATHS.record]: refusal('conflict', 'synthetic_evidence_excluded', RETRY.SAME_READ)}});
  await place('P117 P112 P113', () => {
    const reason = excluded.one('[data-monitoring-reason]');
    assert.deepEqual([reason.textContent, reason.getAttribute('data-value')], [EN.t('investigation.reason.synthetic_evidence_excluded'), 'synthetic_evidence_excluded']);
    assert.equal(href(excluded.one('[data-monitoring-link="synthetic-record"]')), `${ADDRESS.investigation}?include_synthetic=yes`);
    assert.ok(!excluded.visible().includes('synthetic_evidence_excluded'));
  });
  const korean = await mountedM2({locale: 'ko'});
  await place('P82', () => {
    assert.notEqual(KO.t('promotion.title.window'), EN.t('promotion.title.window'));
    assert.equal(korean.document.title.startsWith(KO.t('promotion.title.window')), true);
    assert.ok(korean.visible().split('\n').includes(KO.t('promotion.form.title')), 'the window view has its Korean text');
  });
});

test('E91: each P row maps to its M2 place (P125 is checked on the shell by tests/test_s22_parity.py)', () => {
  const server = ['P125'];
  assert.deepEqual(ROWS.filter(row => !placed.has(row) && !server.includes(row)), []);
  assert.deepEqual([...placed].filter(row => !ROWS.includes(row)), []);
  assert.ok(!placed.has('P125'));
});
