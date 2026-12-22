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
  ['R6', 1, "  if (end || item.pending.mode === 'replay') effects.push(", "  if (end) effects.push("],
  ['R7', 3, "  if (request.mode === 'retry') effects.push({type: 'announce', key: 'graph.announce.retried', target: key});", "  if (request.mode === 'retry') effects.push({type: 'announce', key: 'graph.announce.retried', target: key});\n  if (parts.info.cursor && request.mode === 'first' && key !== SEED) pageRead(draft, key, 'more', parts.info.cursor, effects);"],
  ['R8', 3, "  draft.targets[key] = {...item, pending: null, failed: {retry: failure.retry,", "  draft.targets[key] = {...item, pages: [], pending: null, failed: {retry: failure.retry,"],
  ['R9', 6, "    removeIds(draft, entities, relationships);\n    bar(draft, entities, relationships);\n    const current = draft.targets[key];",
    "    bar(draft, entities, relationships);\n    const current = draft.targets[key];"],
  ['R10', 6, "  draft.withheld = null;\n  draft.shown = true;\n", "  draft.shown = true;\n"],
  ['R11', 1, '  language() {},', "  language(draft) { draft.layout = 'compact'; },"],
  ['R12', 3, "bound: item.bound || admitted.cut};", "bound: true};"],
  ['R13', 2, '    if (replaying || item.pending) continue;', '    if (replaying) continue;'],
  ['R14', 6, '  const replacing = !request.cursor;', "  const replacing = !request.cursor && request.mode !== 'reload';"],
  ['R15', 4, "    draft.targets[key] = {...target(key, item.root, item.rootValue, query), generation: item.generation + 1};", "    draft.targets[key] = {...target(key, item.root, item.rootValue, query), pages: item.pages, generation: item.generation + 1};"],
]);

/** One mutation of each S18 gate fix (S18-GF1, GF4, GF7, GF11, GF13): `[gate, rule, depth, old text, new text]`. The checker must
 * report the named rule. */
export const GATE_MUTATIONS = Object.freeze([
  ['S18-GF1', 'R10', 10, "    replaceWithReplay(draft, key, entry.pages, effects);\n    removeIds(draft, removed.entities, removed.relationships);\n", ''],
  ['S18-GF4', 'R9', 1, "    if (!draft.shown) {\n      const seed = draft.targets[SEED];", "    if (false) {\n      const seed = draft.targets[SEED];"],
  ['S18-GF7', 'R13', 1, "  if (pairTarget === undefined) return {state, effects: []};\n  if (pairTarget !== NOT_A_CONTROL &&", "  if (pairTarget !== NOT_A_CONTROL && pairTarget !== undefined &&"],
  ['S18-GF11', 'R6', 3, "  if (end || item.pending.mode === 'replay') effects.push(", "  effects.push("],
  ['S18-GF13', 'R2', 1, "      if (draft.search) {\n        abortAll(draft, effects, {end: true});\n        Object.assign(draft, initialState(), {next: draft.next});\n      }\n", ''],
]);

/** One mutation of the S18 gate 2 fix (S18-GF15): `[gate, rule, depth, old text, new text]`. The checker must report the named rule. */
export const GATE2_MUTATIONS = Object.freeze([
  ['S18-GF15', 'R10', 6, "  for (const key of Object.keys(replay.targets)) if (draft.targets[key]?.failed) draft.targets[key] = {...draft.targets[key], failed: null};\n", ''],
]);

/** One mutation of each S18 round 1 reducer fix (S18-R1-C1, S18-R1-C2): `[finding, rule, depth, old text, new text]`. The checker
 * must report the named rule. */
export const R1FIX_MUTATIONS = Object.freeze([
  ['S18-R1-C1', 'R10', 5, '    leaveReplay(draft, [event.target], shown, effects);\n', ''],
  ['S18-R1-C2', 'R9', 6, 'function withoutBarred(draft, parts, sent) {\n', 'function withoutBarred(draft, parts, sent) {\n  return parts;\n'],
]);

/** One mutation of each S18 round 2 reducer rule (S18-R2-C1, S18-R2-C2): `[finding, rule, depth, old text, new text]`. The checker must
 * report the named rule. */
export const R2FIX_MUTATIONS = Object.freeze([
  ['S18-R2-C1', 'R10', 3, "  if (admitted.cut) effects.push({type: 'announce', key: 'graph.notice.clientBound', target: key});\n  lease(key, request, envelope, effects);\n",
    "  if (admitted.cut) effects.push({type: 'announce', key: 'graph.notice.clientBound', target: key});\n"],
  ['S18-R2-C2 hidden', 'R10', 10, '      draft.targets[key] = {...item, info: null, pages: item.pages.map(page => ({...page, entities: {}',
    '      draft.targets[key] = {...item, rootValue: null, info: null, pages: item.pages.map(page => ({...page, entities: {}'],
  ['S18-R2-C2 removed', 'R9', 6, 'rootValue: entities.has(item.root) ? null : item.rootValue, pages:', 'rootValue: item.rootValue, pages:'],
]);

/** S18 round 3: the mutation of C1 drops the metadata of a replay policy page from the replay envelope and must fail with R10. */
export const R3FIX_MUTATIONS = Object.freeze([
  ['S18-R3-C1', 'R10', 7, 'draft.replay = {...replay, metas: [...replay.metas, replayMeta(key, entry.pages.length, envelope)], targets:',
    'draft.replay = {...replay, targets:'],
]);
