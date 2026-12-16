/** Bounded check of the composer reducer (contract AC14): every order of the events of a budget, against a model server.
 *
 * `checkComposer({initialComposer, reduceComposer}, budget)` explores each state one time and returns `{states, violations, paths}`:
 * `violations` maps the text of a broken rule to its number of states, and `paths` maps it to a shortest list of steps.
 * The model has tab A (the reducer, its timer and its requests), tab B (it saves a draft at the stored version) and a server that keeps
 * the draft by AC4 and AC9. Each request can arrive or not, and each reply can be lost. A `readLog` effect with `read` is a CR2 read of its
 * own; one without it uses the CR2 view, which has one read at a time and closes with the thread.
 *
 * Tab A may replace the text of tab B in two cases: after "keep mine", and after "load the saved text" when the person then types or sends
 * in a box that is not locked. `returns` is the number of times that the person puts back the saved text. Its default is 0, because the
 * known issue S15-R3-C2 then breaks rules about the stored draft.
 *
 * Run a larger budget by hand: `node tests/client/composer-check.mjs [--inputs N] [--sends N] [--bsaves N] [--lost N] [--leaves N]
 * [--pages N] [--polls N] [--acts N] [--returns N] [--composer PATH]`.
 */
import {hash} from 'node:crypto';
import {pathToFileURL} from 'node:url';

/** The default budget: the largest number of each event in one run. */
export const BUDGET = Object.freeze({inputs: 2, sends: 2, bsaves: 1, lost: 1, leaves: 1, pages: 1, polls: 1, acts: 0, returns: 0});
const clone = value => JSON.parse(JSON.stringify(value));

export function checkComposer({initialComposer, reduceComposer}, changes = {}) {
  const budget = {...BUDGET, ...changes};
  const start = () => ({st: clone(initialComposer({state: 'empty', version: 0, text: ''}, 0)), timer: false, active: true, net: [], n: 0,
    server: {version: 0, text: '', by: null, head: 0, turns: {}}, observed: [0], chosen: -1, loaded: -1, left: {...budget}, broken: null, lostSave: false,
    lostRead: false, tabB: false, late: false, extra: 0});

  /** Apply one event; `old` is true for the result of a CR2 read that started before the open conflict choice. */
  function apply(w, event, old = false) {
    const choice = w.st.resolving;
    // The loaded text belongs to the person only after input or a send in a box that is not locked.
    if ((event.type === 'input' || event.type === 'send') && !w.st.locked && w.loaded >= 0) Object.assign(w, {chosen: w.loaded, loaded: -1});
    const {state, effects} = reduceComposer(w.st, event);
    w.st = clone(state);
    if (event.type === 'draftConflict') w.late = true;
    else if (event.type === 'sendAccepted') { w.late = false; w.extra = 0; }
    // The person chose an action, and this CR2 value answered it: after "keep mine" a write at this version is wanted.
    if (event.type === 'logLoaded' && choice !== null && w.st.resolving === null) {
      // The newest choice replaces an older load.
      if (choice === 'keepMine') Object.assign(w, {chosen: event.draft.version, loaded: -1});
      else w.loaded = event.draft.version;
      if (old) w.broken ??= 'a conflict choice used a CR2 read that started before it';
    }
    for (const effect of effects) {
      if (effect.kind === 'schedule') w.timer = true;
      else if (effect.kind === 'cancelSchedule') w.timer = false;
      else if (effect.kind === 'send') request(w, {kind: 'CC2', id: effect.requestId, body: clone(effect.body), version: effect.body.draftVersion});
      else if (effect.kind === 'saveDraft') request(w, {kind: 'CC5', text: effect.text, version: effect.expectedVersion});
      else if (effect.kind === 'readLog' && effect.read !== undefined) {
        if (!event.type.startsWith('conflict') && ++w.extra > 1) w.broken ??= 'more than one extra CR2 read for one receipt';
        w.net.push({kind: 'CR2', read: effect.read, reply: null});
      }
      else if (effect.kind === 'readLog') viewRead(w);
    }
  }
  function request(w, value) {
    if (w.net.some(other => other.kind !== 'CR2')) w.broken ??= 'two commands are in flight';
    // The rule of the observed pair: a write names only a version that a CR2 read or an own CC5 receipt gave to this tab.
    if (value.version !== null && !w.observed.includes(value.version)) w.broken ??= `a ${value.kind} names a version that this tab did not observe`;
    w.net.push({...value, reply: null});
  }
  function viewRead(w) {
    if (w.active && !w.net.some(other => other.kind === 'CR2' && other.read === undefined)) w.net.push({kind: 'CR2', reply: null});
  }
  function runOnServer(w, item) {
    const server = w.server;
    const write = (text, by) => {
      if (server.by === 'B' && server.text !== '' && w.chosen !== server.version) w.broken = `a ${item.kind} replaced the text of tab B`;
      Object.assign(server, {version: server.version + 1, text, by});
    };
    if (item.kind === 'CR2') {
      item.reply = {head: server.head, draft: {state: server.text === '' ? 'empty' : 'saved', version: server.version, text: server.text}};
    } else if (item.kind === 'CC5') {
      if (item.version !== server.version) item.reply = {type: 'draftConflict'};
      else { write(item.text, 'A'); item.reply = {type: 'draftSaved', version: server.version}; }
    } else if (!server.turns[item.id] && item.body.expectedHead !== server.head) item.reply = {type: 'sendConflict'};
    else {
      if (!server.turns[item.id]) {
        server.turns[item.id] = true;
        server.head++;
        if (item.version !== null && item.version === server.version) write('', null);
      }
      item.reply = {type: 'sendAccepted', draftVersion: server.version};
    }
  }
  function finish(w, index, lost) {
    const [item] = w.net.splice(index, 1);
    const observe = version => { if (!w.observed.includes(version)) w.observed = [...w.observed, version].sort((a, b) => a - b); };
    if (item.kind === 'CR2') {
      if (lost) w.lostRead = true;
      else observe(item.reply.draft.version);
      if (item.read !== undefined) apply(w, lost ? {type: 'logFailed', read: item.read} : {type: 'logLoaded', ...item.reply, read: item.read}, item.old);
      else if (!lost) apply(w, {type: 'logLoaded', ...item.reply, read: null}, item.old);
    } else if (lost) {
      if (item.kind === 'CC5') w.lostSave = true;
      apply(w, item.kind === 'CC5' ? {type: 'draftFailed'} : {type: 'sendFailed', outcome: 'uncertain'});
    } else {
      if (item.reply.type === 'draftSaved') observe(item.reply.version);
      apply(w, item.reply);
      if (item.reply.type === 'sendAccepted') viewRead(w);
    }
  }
  function moves(w) {
    const out = [], add = (name, step) => out.push([name, step]);
    const use = (key, name, step) => { if (w.left[key] > 0) add(name, x => { x.left[key]--; step(x); }); };
    if (w.active) {
      use('inputs', 'A types', x => apply(x, {type: 'input', text: `a${++x.n}`}));
      if (!w.st.locked && w.st.text !== w.st.saved) use('returns', 'A puts back the saved text', x => apply(x, {type: 'input', text: x.st.saved}));
      if (w.st.text !== '' && !w.st.locked) use('sends', 'A sends', x => apply(x, {type: 'send', requestId: `r${++x.n}`}));
      use('leaves', 'A opens another thread', x => {
        apply(x, {type: 'threadLeave'});
        x.active = false;
        x.net = x.net.filter(item => item.kind !== 'CR2' || item.read !== undefined);
      });
      use('polls', 'a CR2 poll starts', viewRead);
      if (w.st.conflicted && w.st.resolving === null) {
        const choose = type => x => { for (const item of x.net) if (item.kind === 'CR2') item.old = true; apply(x, {type}); };
        use('acts', 'A keeps mine', choose('conflictKeepMine'));
        use('acts', 'A loads the saved text', choose('conflictLoadSaved'));
      }
    } else add('A opens the thread again', x => { x.active = true; viewRead(x); });
    use('pages', 'the page is left', x => apply(x, {type: 'pageLeave'}));
    use('bsaves', 'B saves', x => { Object.assign(x.server, {version: x.server.version + 1, text: `B${x.left.bsaves}`, by: 'B'}); x.tabB = true; });
    if (w.timer) add('1,000 ms pass', x => { x.timer = false; apply(x, {type: 'draftDue'}); });
    for (const [index, item] of w.net.entries()) {
      const name = item.kind + (item.kind === 'CR2' ? '' : ` '${item.text ?? item.body.input}' at ${item.version}`);
      if (item.reply === null) {
        add(`the server runs ${name}`, x => runOnServer(x, x.net[index]));
        use('lost', `${name} does not arrive`, x => finish(x, index, true));
      } else {
        add(`the reply of ${name} arrives`, x => finish(x, index, false));
        use('lost', `the reply of ${name} is lost`, x => finish(x, index, true));
      }
    }
    return out;
  }
  /** The rules of one state; all but the first apply when no request and no timer is left. */
  function rules(w) {
    if (w.broken) return [w.broken];
    if (w.net.length || w.timer) return [];
    const {st, server} = w, out = [];
    const held = st.unproved !== undefined && st.unproved !== null;
    if (st.locked || st.saving || st.resolving !== null) out.push('the composer waits and nothing is in flight');
    if (held && (st.due || st.leaving) && !w.lostRead) out.push('a save waits and no CR2 read is in flight');
    if (st.conflicted && !held && !w.tabB && !w.late) out.push('a conflict shows after a receipt and no other tab wrote');
    if (w.active && !st.conflicted && !held && !w.lostSave && !st.retry && server.by !== 'B' && st.text !== server.text) {
      out.push('the text in the box is not the stored draft');
    }
    if (st.text === '' && !st.conflicted && !held && server.by === 'A' && server.text !== '') out.push('the sent text stays the stored draft');
    return out;
  }
  // A visited state stays only as its digest, its step and the index of the state before it; `queue` keeps the states still to explore.
  const seen = new Set(), queue = [], steps = [], violations = {}, ends = {};
  const visit = (w, from, name) => {
    const key = JSON.stringify(w), digest = hash('sha1', key, 'base64');
    if (seen.has(digest)) return;
    seen.add(digest);
    queue.push(key);
    steps.push([from, name]);
  };
  visit(start(), -1, null);
  for (let index = 0; index < queue.length; index++) {
    const key = queue[index], w = JSON.parse(key);
    queue[index] = null;
    for (const rule of rules(w)) { violations[rule] = (violations[rule] ?? 0) + 1; ends[rule] ??= index; }
    if (w.broken) continue;
    for (const [name, step] of moves(w)) {
      const next = JSON.parse(key);
      step(next);
      visit(next, index, name);
    }
  }
  const paths = {};
  for (const [rule, end] of Object.entries(ends)) {
    paths[rule] = [];
    for (let [from, name] = steps[end]; from >= 0; [from, name] = steps[from]) paths[rule].unshift(name);
  }
  return {states: seen.size, violations, paths};
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const option = name => { const index = process.argv.indexOf(`--${name}`); return index < 0 ? undefined : process.argv[index + 1]; };
  const path = option('composer');
  const composer = await import(path ? pathToFileURL(path).href : '../../src/smi_review/static/client/composer.mjs');
  const changes = {};
  for (const name of Object.keys(BUDGET)) if (option(name) !== undefined) changes[name] = Number(option(name));
  const out = checkComposer(composer, changes);
  console.log(JSON.stringify({budget: {...BUDGET, ...changes}, states: out.states, violations: out.violations}));
  for (const [rule, path] of Object.entries(out.paths)) console.log(`${rule}\n  ${path.join(' > ')}`);
}
