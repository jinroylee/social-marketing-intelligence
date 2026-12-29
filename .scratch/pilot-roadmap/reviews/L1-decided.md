# L1 decided points, known limits and expected checks (do not re-report)

Ticket base `d5ebda816668d0c18d617730eabcd89be192923c`. It holds S28 with its round 1 corrections, M2 parts A and B (without the round 1 corrections of M2) and D1 part A.

## Decisions (they bind; text in L1-constraints.md)

L1-Q1 to Q9, L1-C1, L1-G1 to G12, the two readings and the six document rows.

- `profile_username` and `nickname` have the same text in each catalog (L1-G8). Both are display names.
- The KO text of `graph.sourceField.handle` equals the old text of `profile_username`. It is installed and does not change.
- An equal post is published one more time under v2 (E39). A reply with another `timestamp` also gives a new member (E38).
- A quarantined v1 observation is not mapped again (E20).
- The charge of a progress read or a download is not known (L1-Q7).

## Holdout gate (facts only)

Hidden acceptance tests ran before this review. Do not look for them. This file gives no count and no content.

## Known limits and not findings

- The guard stops at the approved files before sign-off: `src/smi_ingestion/adapters/tiktok_keyword/AGENTS.md` and the nine test, helper and fixture files of the contract table "Existing tests that change". Judge if an edit makes a check weaker.
- Known failures at the base: `test_source_selection_gatefix2` depth10000 (3), and on Python 3.14 `test_graph_pages` (2), `test_task_status` (4), `test_role_worktrees_round3` (1).
- The shared test database drops connections. A lost connection is not evidence: run the command again.
- One full recorded check runs for the group S28, M2, L1 and D1 before a ticket closes. The absence of a full run for L1 is not a finding.
- Defects of S28, M2 or D1 files that L1 does not change are out of scope. The known issue S28-V1 is recorded.
- The sentence of the contract that says that the brief names a real display name is old. The brief has invented values.
- No live provider call was made in the tests.
