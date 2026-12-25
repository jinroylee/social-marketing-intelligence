/** Bounded check of the P1 screen over the reads and receipts of one campaign (S30 AC16 R4 and R5, findings C1 and C2).
 *
 * `learning-form-check.mjs` checks the reducer. This checker runs the real screen, the real reducer and the real freshness controller
 * over deferred LR1 and list answers, for each order of the events up to a depth. `checkScreen({mount, depth, firstOnly})` returns
 * `{runs, depth, seconds, violations, paths, seen}`: `violations` maps a broken rule to its count and `paths` to a shortest order.
 *
 * World: one loaded campaign with one stored plan. `focus` starts one read of each open key that has no pending read. `save(plan)`,
 * `save(note)` and `export` send a command and get its receipt. `lr1(oldest)`, `lr1(newest)` and `lr1Failed` end a pending LR1 read;
 * `list(plans)`, `list(notes)` and `list(packets)` end the pending first-page read of a list. Each LR1 answer names its own read
 * number in the shortlist version, so the text of the screen shows which read it used.
 *
 * The oracle uses only the events and the rule text, never the state of the screen:
 * - R5: the screen shows the newest answered LR1 read that was not older than an applied read and not below the floor of a receipt.
 * - R4: a receipt starts exactly one LR1 read, and exactly one read of the first page of its list that starts after the receipt: at
 *   once, or when the older pending read of that page ends. No other event starts a read of a list.
 */
import {pathToFileURL} from 'node:url';
import {setupLearning} from './learning-render.mjs';
import {RECORDED} from './learning-values.mjs';

export const EVENTS = Object.freeze(['focus', 'save(plan)', 'save(note)', 'export', 'lr1(oldest)', 'lr1(newest)', 'lr1Failed',
  'list(plans)', 'list(notes)', 'list(packets)']);
const CAMPAIGN = RECORDED.campaign.data.campaign_id, SHORTLIST = RECORDED.campaign.data.shortlists[0].shortlist_id;
const LR1 = `/learning/campaigns/${CAMPAIGN}`;
const LISTS = {plans: `${LR1}/plans`, notes: `${LR1}/notes`, packets: `/learning/packets?campaign=${CAMPAIGN}`};
const FIRST_VERSION = 100;  // a version that no recorded body has
const SAVES = {'save(plan)': {list: 'plans', edit: 'plan.objective', submit: 'plan.submit', floor: true},
  'save(note)': {list: 'notes', edit: 'note.text', submit: 'note.submit', floor: true},
  export: {list: 'packets', submit: `export:${SHORTLIST}.submit`, floor: false}};

/** The screen and the facts after `path`, or null when an event of `path` cannot occur. */
async function run(mount, path, seen) {
  const waiting = {LR1: [], plans: [], notes: [], packets: []};  // the unanswered requests, oldest first
  const sent = {LR1: 0, plans: 0, notes: 0, packets: 0};
  let live = false;
  const body = (name, number) => {
    const value = structuredClone(RECORDED[{LR1: 'campaign', plans: 'plans', notes: 'notes', packets: 'packetsCampaign'}[name]]);
    if (name === 'LR1') value.data.shortlists[0].version = FIRST_VERSION + number;
    return value;
  };
  const read = name => () => {
    const number = sent[name] += 1;
    if (!live) return body(name, number);
    return new Promise(resolve => waiting[name].push({number, end: ok => resolve(ok ? body(name, number) : structuredClone(RECORDED.unavailable))}));
  };
  const page = setupLearning({view: 'campaign', id: CAMPAIGN, mount, held: () => Object.values(waiting).reduce((sum, items) => sum + items.length, 0),
    routes: {[LR1]: read('LR1'), ...Object.fromEntries(Object.entries(LISTS).map(([name, url]) => [url, read(name)])),
    [`POST ${LISTS.plans}`]: structuredClone(RECORDED.planProposed), [`POST ${LISTS.notes}`]: structuredClone(RECORDED.noteRecorded),
    'POST /learning/packets': structuredClone(RECORDED.packetExported)}});
  await page.settle();
  live = true;
  // The facts of the oracle.
  const want = {...sent};
  let shown = 1, floor = 0, viewRead = null;
  const listRead = {plans: false, notes: false, packets: false}, owed = {plans: false, notes: false, packets: false};
  const startList = name => { want[name] += 1; listRead[name] = true; };
  let broken = null;
  for (const name of path) {
    if (broken !== null) break;
    if (name === 'focus') {
      if (viewRead === null) { want.LR1 += 1; viewRead = want.LR1; }
      for (const list of Object.keys(LISTS)) if (!listRead[list]) startList(list);
      await page.act({focus: true});
    } else if (Object.hasOwn(SAVES, name)) {
      const {list, edit, submit, floor: floors} = SAVES[name];
      if (edit) await page.act({edit, value: 'Sent text'});
      if (page.control(submit) === null) { page.screen.close(); return null; }
      want.LR1 += 1;
      if (floors) floor = want.LR1;
      if (listRead[list]) owed[list] = true; else startList(list);
      await page.act({click: submit});
    } else if (name.startsWith('lr1')) {
      const item = name === 'lr1(newest)' ? waiting.LR1.at(-1) : waiting.LR1[0];
      if (item === undefined || (name === 'lr1(newest)' && waiting.LR1.length === 1)) { page.screen.close(); return null; }
      waiting.LR1.splice(waiting.LR1.indexOf(item), 1);
      if (item.number === viewRead) viewRead = null;
      const ok = name !== 'lr1Failed';
      if (ok && item.number > shown && item.number >= floor) { shown = item.number; floor = 0; }
      item.end(ok);
      await page.settle();
    } else {
      const list = name.slice(5, -1), item = waiting[list].shift();
      if (item === undefined) { page.screen.close(); return null; }
      listRead[list] = false;
      if (owed[list]) { owed[list] = false; startList(list); }
      item.end(true);
      await page.settle();
    }
    seen.add(name);
    const versions = page.snapshot().links.map(([, text]) => /^Revision (\d+) /.exec(text)).filter(Boolean).map(match => Number(match[1]) - FIRST_VERSION);
    if (!versions.includes(shown) || versions.some(number => number !== shown)) broken = `R5: the screen shows the LR1 read ${[...new Set(versions)]}, not ${shown}`;
    for (const key of Object.keys(sent)) if (broken === null && sent[key] !== want[key]) broken = `R4: ${sent[key]} reads of ${key}, not ${want[key]}`;
  }
  page.screen.close();
  return {broken};
}

export async function checkScreen({mount, depth = 4, firstOnly = false} = {}) {
  const started = process.hrtime.bigint();
  const violations = {}, paths = {}, seen = new Set();
  let runs = 0, frontier = [[]];
  const report = level => ({runs, depth: level, seconds: Number(process.hrtime.bigint() - started) / 1e9, violations, paths, seen: [...seen].sort()});
  for (let level = 1; level <= depth; level += 1) {
    const following = [];
    for (const from of frontier) {
      for (const name of EVENTS) {
        const path = [...from, name];
        const result = await run(mount, path, seen);
        if (result === null) continue;
        runs += 1;
        if (result.broken === null) { following.push(path); continue; }
        const rule = result.broken.slice(0, 2);
        violations[rule] = (violations[rule] ?? 0) + 1;
        paths[rule] ??= [...path, result.broken];
        if (firstOnly) return report(level);
      }
    }
    frontier = following;
  }
  return report(depth);
}

if (process.argv[1] !== undefined && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const at = process.argv.indexOf('--depth');
  const report = await checkScreen(at > 0 ? {depth: Number(process.argv[at + 1])} : {});
  console.log(JSON.stringify(report));
  process.exitCode = Object.keys(report.violations).length > 0 ? 1 : 0;
}
