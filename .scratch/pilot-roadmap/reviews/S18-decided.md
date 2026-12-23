# S18 decided points, known limits and the expected guard result (do not report these again without new evidence)

## Decided
- S18-Q1 to Q10 and S18-G1 to G41 lines, and S18-GF1 to GF15: reviews/S18-constraints.md (binding). The contract gaps 1 to 41 and the 6 criteria (plus AC2) that could not be tested as written: reviews/S18-contract-gaps.md, merged into the contract.
- S18-Q1: hand-built SVG layout and camera; no library, no network, no CDN.
- S18-Q2/Q3 and S18-G1/G7: GC1 and GR1 are new public routes; the knowledge graph owner gets small public additions (`save`, `header`; `search` is save then read with the same result). The owner tests prove that the old behaviour is unchanged.
- S18-Q7: `GET /knowledge/graph/{id}` answers 303 to `/knowledge/graph?search={id}`; `POST /knowledge/graph` answers 404 for a request that passes the shared CSRF and length checks (S18-GF10).
- S18-Q9 and Q10: the existing-test lines of the contract Risk flags may change (route calls, text source, stated counts; tests/test_graph.py also line 289). The owner decides them at sign-off. No other existing test line changed.
- Holdout gate decisions S18-GF1 to GF15 (replay of `root_unavailable`, bound text, null basis text, first-load seed failure shows F4, transport fails a whole oversized or too deep read, `not_returned` example, trimmed number fields, router order, no abort of a superseded page read, Back to a URL without `search` closes the search, a good replay ends the F4 of its targets, equal coordinates after `relayout`).
- Client bounds (S18-Q5): 24 open branches, 8 pages for each branch and for the seed, 2,000 held entity IDs, 2,000 held relationship IDs, list page 50, camera scale 0.1 to 4. Geometry lives in screen memory only.

## Evidence at the review head
- Full serial pytest run implementor-20261221135612-89313 at 3eae85f9: 7,007 passed, 0 failed (log: inputs/S18-full-suite.log). After it, the correction commits changed only these tests: tests/test_graph_display.py and tests/test_graph_screen.py (focused run: 133 passed) and client files.
- Node stage after the last correction (touched files): 128 of 128; the full Node run at f5a7b4a5: 537 of 537. The checker default profile at depth 10: about 418,000 states, 164 s, no violation.
- Check record S18-gatefix2 at 4e3af7d8 (inputs/S18-check-record.json): guard stop only: 4 PROTECTED_CHANGE (4 AGENTS.md files), 5 TEST_CHANGE, 42 ASSERTION_CHANGE; no other diagnostic. This is expected until the owner approves at sign-off.
- Holdout tests (written by a separate author, not shown to the Implementor): 797 collected, 795 passed and 2 skipped by design (no equal-distance tie pair; seed page with a cursor) at 4e3af7d8; the Node holdout test 8 of 8.

## Known limits
- No real browser was run; the screen is tested with a DOM shim and the real routes. The human checklist (S25) stays open.
- The `tests/test_h1_round6.py` ready-file race and two intermittent database tests of S16 (see reviews/S16-known-issues.md) can fail at random in full runs and pass alone. They are not S18.

## Round 1 (reviews/S18-r1/) outcome
- Accepted and corrected in S18-r1fix (code head e389df91): C1 (replay entries of a collapsed or filter-replaced target), C2 (barred-ID barrier for older sibling and buffered replay pages), C3 (arrow keys on list rows), C4 (URL selection keys), C5 (unreadable header created_at; the owner read `KnowledgeGraph.read` decodes created_at too: an open instance, not changed because the S18 scope does not change `search`, `read` or page), C6 (Back to no search and close clear the inspector), C7 (not_found with same-read shows retry; Answerer S18-R1-C7), C8 (record renderer with a missing required code shows the unreadable text).
- Evidence at e389df91: full serial pytest 7,026 passed, 0 failed (log: inputs/S18-full-suite.log); Node 564 of 564; checker default profile 460,162 states, no violation; check record S18-r1fix: guard stop only (4 PROTECTED_CHANGE, 5 TEST_CHANGE, 42 ASSERTION_CHANGE).

## Round 2 (reviews/S18-r2/) outcome
- Accepted MAJOR and corrected in S18-r2fix (code head 3ee52161): C1 (every ordinary page read applies its governed display deadline: one `lease` effect in `applyPage`, `freshness.shorten`), C2 (hidden root value of an open branch; Answerer rule S18-R2-C2), C3 (Enter and keys on list action buttons do not select the row), C4 (one-neighbor and empty branch texts). An ordinary page with `content_state` `withheld` uses F9 (R8 unchanged).
- Known issue (MINOR, not corrected): C6 (reviews/S18-known-issues.md). C5 was rejected (2 of 3 NOT REAL; PRE-EXISTING S17 owner read on a damaged stored timestamp).
- Evidence at 3ee52161: full serial pytest 7,026 passed, 0 failed; Node 581 of 581; checker default profile 464,931 states, no violation, mutations fail with their rules; check record S18-r2fix guard stop only (4 PROTECTED_CHANGE, 5 TEST_CHANGE, 42 ASSERTION_CHANGE).
- A step-back note exists (implementor/S18-stepback.md; not a review input).

## Round 3 (reviews/S18-r3/) outcome
- Accepted MAJOR and corrected in S18-r3fix (code head 2b38fe70): C1 (replay policy pages are in the replay envelope: checked_at, display_valid_until, frontier), C6 (no label function of `graph.mjs` outlives its element; a withhold leaves no governed value reachable except the branch root value of S18-R2-C2), C7 (the list names only seed members entity matches). Parity finding P6 (assertions of tests/test_graph.py that could not fail) corrected by coordinator decision: only the listed S18-Q9 lines, stronger checks.
- Known issues (MINOR, not corrected): C2, C3, C4, C5 and the parity findings P3, P4, P5 (reviews/S18-known-issues.md).
- Evidence at 2b38fe70 (scratch commits after it): full serial pytest 7,026 passed, 0 failed; Node 587 of 587; checker default profile 466,587 states, no violation, the C1 mutation fails with R10; check record S18-r3fix: guard stop only, 4 PROTECTED_CHANGE, 5 TEST_CHANGE, 46 ASSERTION_CHANGE (42 before; 4 more lines of tests/test_graph.py hold stronger checks, so the guard counts them now).
- No review round 4. A focused Validator check of the round 3 corrections runs before the sign-off pack (reviews/S18-r3-check-vote.md).
