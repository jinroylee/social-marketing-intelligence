# S18 round 3 correction: summary of changes (neutral)

Base of the round: 3ee52161 (S18-r2fix code), fast-forwarded to cf2855ea. Findings: reviews/S18-r3/accepted.md C1, C6, C7 and P6. C2 to C5 and P3 to P5 (known issues) are not changed.

| Commit | Kind | Change |
|---|---|---|
| 8fb87949 | test | C1: replay policy page tests in `tests/client/graph-state.test.mjs`; R10 oracle frontier count without the policy exclusion |
| 4cbf31ea | fix | C1: `replayStep` of `graph-state.mjs` (`replayMeta`); mutation `R3FIX_MUTATIONS`; contract R10 and AC15; client AGENTS.md |
| fc379a7a | test | C6: detached governed elements after a withhold, a policy removal, a collapse and the close of a search |
| ecd26309 | fix | C6: `graph.mjs` label helpers (`staticText`, `text`); client AGENTS.md |
| ad6a11c7 | test | C7: the match word in EN and KO |
| 62a3199f | fix | C7: `graph.mjs` `renderList` and `entityRow`; `catalogs.mjs`; contract P31 and AC10; `docs/user-guide.md`; client AGENTS.md |
| 2b38fe70 | test | P6: the listed S18-Q9 lines of `tests/test_graph.py` |
| 2f515464 | note | `.scratch/pilot-roadmap/implementor/S18-stepback.md`, section "After round 3" |

## Behaviour after the change

- C1: the envelope of a replay with no failed page includes the `checked_at`, `display_valid_until` and `frontier` of each applied policy page (`restart_required` or `root_unavailable`; first or later page; seed or branch), with the key `<target>:<page index>`. The index is the number of pages that the replay applied for that target before the page. The policy page ends only its own target. A target that leaves the replay takes its entries with it.
- C6: only the 22 static elements that the mount builds once keep a label function for a locale change. The dynamic regions (form status, status, header, canvas, targets, list rows, branch titles) keep none; `render` builds them again on a locale change. The inspector region drops its labels at each `inspect` (unchanged).
- C7: the list has one heading, `graph.list.items` (EN "Entities and relationships", KO "엔티티와 관계"). Each row of a seed member has the word `graph.list.seed` (EN "Entity match", KO "엔티티 일치 항목"). A reached entity and a relationship do not. The AC10 order, the 50 rows a page and the row controls do not change. The unused key `graph.list.relationships` is removed.
- P6: no product change. In `tests/test_graph.py`, the listed lines read the labelled branch, the branch of the neighbor in both directions, the seed page after the revocation, and the support observation IDs of the items. Each negative assertion has a positive control on the same path before the revocation or with no observation filter. The 400 body check reads that the body holds no submitted observation ID.

## Checker

- R10 oracle: the frontier count of a replay with no failed page includes each applied policy page.
- New mutation: S18-R3-C1 (R10, depth 7), the metadata of a replay policy page dropped.

## Guard

- `check_test_integrity.py --base 6ae04fc7`: 4 PROTECTED_CHANGE, 5 TEST_CHANGE, 46 ASSERTION_CHANGE. The 4 new ASSERTION_CHANGE entries are the base lines 287, 508, 523 and 524 of `tests/test_graph.py` (P6).
