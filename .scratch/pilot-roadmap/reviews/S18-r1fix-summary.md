# S18 r1fix summary

Range: `cd2725b8..e389df91` on `integration/pilot-roadmap`, plus the report commit.

- Contract: rows E111, R8, R9, R10 and F10 and two AC15 checker bullets (`bd07f4b3`).
- C1: `collapse` and `filters` end the replay entry of each target that they remove or replace; `replay.failures` holds each failure
  with its target (`graph-state.mjs`). Tests `C1 ...` in `graph-state.test.mjs` and `graph.test.mjs`; checker R10 oracle; mutation
  `S18-R1-C1`.
- C2: the state has `barred`; a policy removal sets a barrier for each removed ID; `applyPage` and `replaceWithReplay` drop a barred
  ID, and a relationship with a barred end, from a page whose read was sent before the removal (`graph-state.mjs`). Tests `C2 ...`;
  checker old-world answers and R9 oracle; mutation `S18-R1-C2`.
- C3: an arrow on an entity list row moves the focus to the row of the target entity; a relationship row has no arrow target
  (`graph.mjs`). Test `C3 E130 ...`.
- C4: `mountWorkspace` has the option `urlSelection`; `entry.mjs` sets it false for the graph shell (`workspace.mjs`, `entry.mjs`).
  Tests `C4 ...`; the harness `setup` has `graph`.
- C5: `KnowledgeGraph.header` selects `created_at` as NULL outside the decodable range and gives the unreadable header
  (`smi_knowledge/graph/store.py`). Tests `test_c5_...` in `test_graph_owner_s18.py` and `test_graph_screen.py`.
- C6: `renderInspector` clears a graph inspector kind when the state has no search (`graph.mjs`). Test `C6 ...`.
- C7: `errorRetry` uses only the retry kind (`graph-state.mjs`). Tests `E111 C7 ...` and `C7 R8 ...`.
- C8: the `record` kind of `createDisplay` shows a missing required field as its label and the unreadable text (`catalogs.mjs`);
  `specificity` is optional (`graph-display.mjs`). Tests `C8 ...` in `graph-display.test.mjs`, `graph.test.mjs` and
  `test_graph_display.py`.
- Docs: `src/smi_review/static/client/AGENTS.md`, `src/smi_knowledge/graph/AGENTS.md`, ADR 0025, `docs/local-review.md`,
  `docs/knowledge.md`, `docs/client-review-checklist.md`.
- Other: the R9 mutation text (`graph-state-mutations.mjs`) and a type annotation in `test_graph_owner_s18.py`.
- Report: `.scratch/pilot-roadmap/implementor/S18-r1fix-report.md`.
