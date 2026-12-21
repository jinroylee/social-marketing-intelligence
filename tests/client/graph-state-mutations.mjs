/** One mutation of `graph-state.mjs` for each rule R1–R15 of the S18 state model (AC15): `[rule, depth, old text, new text]`.
 *
 * `tests/client/graph-state.test.mjs` writes each mutated module beside copies of its imports and runs the checker of
 * `graph-state-check.mjs` with `firstOnly` at the given depth: the report must name the rule. The depth is the least depth at which the
 * checker reaches the broken rule.
 */
export const MUTATIONS = Object.freeze([
  ['R1', 5, '    memberEntities.add(branch.root);\n', '\n'],
  ['R2', 2, '  language() {},', '  language(draft) { draft.selection = draft.selection && null; },'],
  ['R3', 5, 'if (record && (record.pinned || !all || (keepDragged && draft.dragged[id]))) continue;', 'if (record && (!all || (keepDragged && draft.dragged[id]))) continue;'],
  ['R4', 1, '  resetCamera(draft) { draft.camera = DEFAULT_CAMERA; },', '  resetCamera(draft) { draft.camera = DEFAULT_CAMERA; draft.targets.seed = {...draft.targets.seed, generation: draft.targets.seed.generation + 1}; },'],
  ['R5', 3, "draft.targets[key] = {...target(key, item.root, item.rootValue, query), generation: item.generation + 1};", "draft.targets[key] = {...target(key, item.root, item.rootValue, query), generation: item.generation};"],
  ['R6', 1, "  if (item?.pending) { effects.push({type: 'abort', token: item.pending.token}); draft.targets[key] = {...item, pending: null}; }", "  if (item?.pending) { draft.targets[key] = {...item, pending: null}; }"],
  ['R7', 3, "  if (request.mode === 'retry') effects.push({type: 'announce', key: 'graph.announce.retried', target: key});", "  if (request.mode === 'retry') effects.push({type: 'announce', key: 'graph.announce.retried', target: key});\n  if (parts.info.cursor && request.mode === 'first' && key !== SEED) pageRead(draft, key, 'more', parts.info.cursor, effects);"],
  ['R8', 3, "  draft.targets[key] = {...item, pending: null, failed: {retry: failure.retry,", "  draft.targets[key] = {...item, pages: [], pending: null, failed: {retry: failure.retry,"],
  ['R9', 6, "    removeIds(draft, entities, relationships);\n    const current = draft.targets[key];", "    const current = draft.targets[key];"],
  ['R10', 3, "  draft.withheld = null;\n  // A withhold cleared", "  // A withhold cleared"],
  ['R11', 1, '  language() {},', "  language(draft) { draft.layout = 'compact'; },"],
  ['R12', 3, "bound: item.bound || admitted.cut};", "bound: true};"],
  ['R13', 2, '    if (replaying || item.pending) continue;', '    if (replaying) continue;'],
  ['R14', 6, '  const replacing = !request.cursor;', "  const replacing = !request.cursor && request.mode !== 'reload';"],
  ['R15', 4, "    draft.targets[key] = {...target(key, item.root, item.rootValue, query), generation: item.generation + 1};", "    draft.targets[key] = {...target(key, item.root, item.rootValue, query), pages: item.pages, generation: item.generation + 1};"],
]);

/** One mutation of each S18 gate fix (S18-GF1, GF4, GF7, GF11, GF13): `[gate, rule, depth, old text, new text]`. The checker must
 * report the named rule. */
export const GATE_MUTATIONS = Object.freeze([]);
