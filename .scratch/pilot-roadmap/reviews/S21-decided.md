# S21 decided points, known limits and the expected guard result (do not report these again without new evidence)

## Decided
- S21-Q1 to Q6 (Q5 with Q5b, Q5c, Q5d), the S21-G lines, S21-D1 to D5 and S21-GF1 to GF6b: reviews/S21-constraints.md (binding). The contract gaps and the items that could not be tested as written: reviews/S21-contract-gaps.md, merged into the contract.
- S21-Q1: one nullable `disabled_at` time on the activation, no person; an older stop with no time shows "stop time not recorded". S21 adds a column and no table (installed tables stay 98, S21-D3).
- S21-Q2: "controversy input count" is the number of distinct posts that the model read in the newest usable assessment, out of the distinct posts of the window; the screen labels it as input, not as a finding.
- S21-Q3: the registration signature is `read_points(moment, topic, window_ids)` (not the signature of the spec). S21-Q4: metric selector, 6, 12 or 24 intervals per page (default 12), Older and Newest; `from` and `to` are API only. S21-Q6: a partial window shows "at least N" with the status "partial".
- S21-G30: S21 replaces no legacy route; the window page and the two alert pages stay until S22 (a recorded spec deviation).
- Gate and Answerer decisions: G1 (`prepared` and `waiting` give `attempt_waiting`; other or unreadable states give `attempt_state_unreadable`), G2 (a due end is at or before the read time minus `INDEXING_DELAY` of the polling owner), G3 (ends behind a blocking attempt keep `due_not_attempted`), G4 (windows one cadence apart are adjacent; `not_scheduled` only without an enabled activation), G5 (a row with no usable length keeps its row, `interval_start` null), G7 (`support_unavailable` wins over `window_unreadable`), G11 (the frontier covers only rows older than the cursor position), G15 and G16 (newest usable assessment; `withheld` over `not_assessable`), G17 and G18 (a line joins only equal `sample_kind` and route; `sample_kind` values), G20 (a failing series gives 200 with `point_unreadable` for that metric only), G24 to G26 (x axis labels, newest point on top, S20 `nav` rule kept), G32 (`stop_time_not_recorded` gap).
- S21-D1: the M1 reason list has 53 reasons; MR2 has the extra key `blocking_attempt`.
- S21-D2: a window also cannot be read when the settings of its pinned revision are not readable (`settings_readable` of the recent owner is false); only the history read uses the clause and no owner changes; E132 stays as written; for E62 a number in `coverage`, `acquisition` or a capture `body` that the installed reader accepts follows the class rule of the installed owner. The edits of the S20 documents and AGENTS.md files start from the S20 final head text (drift row 11).
- S21-D4: two more existing-test edits (route count 15 to 16 in `tests/test_s20_monitoring_limits.py:203`; five new headings in `MONITORING_HEADINGS`).
- S21-D5: E47 with a `from` of 300,000 digits gives 400 `invalid_request` without the key `reason` through the router (the router refuses a target over 8,192 bytes first, S26-G25), and reason null in the MR10 parser; `src/smi_review/api/router.py` stays as at the ticket base.

## Pre-review gate fixes (S21-GF1 to GF6b)
Independent acceptance tests ran at the product head. The differences that they found were decided or fixed before this review:
- GF1: an address of another view is a topic left, and the leave holds no selection (product behavior; no change).
- GF2: the events of the reducer are part of its interface; the lease ends through `ended {key, reason}` (`withheld`, `expired`, `invalid_metadata`, `unavailable`), each sets the failure state with a retry; `failed` with a page shown changes nothing. The event list is in the header of `monitoring-history.mjs` and in the client AGENTS.md (no behavior change).
- GF3: an unknown event type returns the same state object and no effect and does not throw (`Object.hasOwn` guard; product change with a test and one checker oracle).
- GF4: the checker may report FR1 to FR4 as one fact `FR failure state`; each FR rule has a named mutation (no change).
- GF5: the reducer may import the constant `UNAVAILABLE` from `freshness.mjs` and no other name (no change).
- GF6 and GF6b: the attributes of the history panel start with `data-history`, except `data-value` (shared S20 convention) and the shared S20 marker `data-monitoring-panel` on the outer element; `data-window-id` of the panel became `data-history-window-id` (product change, two test lines, docs, contract AC10 bullet 7).

## Evidence at the review head
- Ticket base: `747f505bb0b7d0706a203d44afdca66a5838e9c7`. Reviewed head: the coord head after the merge of the writer 1 integration branch at `e4289bc4` (S21 gate fix 1). Its product code is identical to `e4289bc4`; the scope is `git diff 747f505bb0b7d0706a203d44afdca66a5838e9c7 e4289bc4 -- src tests tools docs pyproject.toml implementation-roadmap`.
- That range also holds the S26 round 1 correction (commits `2e9a7f18` to `1edb0d7a`: S26 spending files, `docs/costs.md`, the mutation count in the client AGENTS.md) and commits of S30. S26 is reviewed and closed: do not report it. Hunt only the S21 paths: `src/smi_monitoring/history/`, `recent/snapshot.py` (`window_spans`, `history_frontier`), `polling/schema.sql` and `polling/store.py` (`disabled_at`, `schedule`), `alerts/store.py` and `semantic/store.py` (`newest_for_windows`), `src/smi_review/history_reads.py`, `monitoring_reads.py` (MR10), the S21 lines of `app.py` and `http.py`; `monitoring-history.mjs`, `monitoring-history-view.mjs`, `monitoring-history-display.mjs`, the S21 lines of `monitoring.mjs`, `catalogs.mjs`, `static/review.css`; `docs/monitoring.md` and the S21 lines of the other docs; `tests/test_s21_*.py`, `tests/s21_support.py`, `tests/client/monitoring-history*`.
- Implementor full pytest at code head `5e7433cf`: 8,108 passed, 7 failed (run `implementor-20261225101813-82046`). The 7 are the known Python 3.14 failures: `tests/test_graph_pages.py` x2, `tests/test_task_status.py` x4, `tests/test_role_worktrees_round3.py` x1. No server connection was lost. Log: inputs/S21-full-suite.log. Gate fix 1 (GF2, GF3, GF6) came after: the full suite did not rerun; focused tests, the Node stage (766 of 766) and the checker did.
- Node: 762 of 762 at `5e7433cf`. Model checker of the history reducer: default profile 146,654 states, 1,414,250 transitions, depth 9, exhausted, no rule broken.
- Check record S21-r1 (inputs/S21-r1-check-record.json), recorder `S21-r1b` at `5e7433cf`: guard stop only. Expected diagnostics (do not report them): 9 PROTECTED_CHANGE (the seven existing AGENTS.md files and the new `src/smi_monitoring/history/AGENTS.md` and `CLAUDE.md` pair) and 21 findings on existing tests (11 TEST_CHANGE, 10 ASSERTION_CHANGE) for the 11 approved existing-test entries (no assertion becomes weaker):
  1. `tests/test_decisions_commands.py` (`S21_ROUTES` in the count and the union)
  2. `tests/test_graph_screen.py` (`STATIC_FILES`, three new client modules)
  3. `tests/test_task_reads_http.py` (count 7 to 8, `history_reads.py`)
  4. `tests/client/monitoring-harness.mjs` (MR10 stub route)
  5. `tests/client/monitoring.test.mjs` exact lists of reads and panels (`stream`)
  6. same file, read count 8 to 9
  7. same file, R13 (the MR10 read of `lip-tint`, S21-Q5b)
  8. same file, AC11 (the two S21 selectors, S21-Q5c)
  9. same file, E107 and E108 (revoked MR10 answer, S21-Q5d)
  10. `tests/test_s20_monitoring_limits.py:203` (15 to 16 routes, S21-D4)
  11. `tests/test_s19_regression_docs.py:28` (`MONITORING_HEADINGS`, S21-D4)
  The recorder also lists 4 TEST_CHANGE and 2 ASSERTION_CHANGE from the S26 merge; they are S26. The stages after the guard are not in the record; they ran one by one (ruff, mypy `types`, import contracts 11 kept, `tools/check_client.mjs`, `tools/check_docs.py` pass).
- Holdout tests (written by separate authors, not shown to the Implementor): not described here.

## Known limits
- No real browser was run; the screen is tested with a DOM shim and the real routes. The checklist in `docs/client-review-checklist.md` has the state "not run" (S25 and S35).
- No live provider request.
- MR10 does not name the method of an assessment: a series that a later spec registers shows its comparison state but the summary has no control that opens the assessment. `posts` and `controversy_inputs` have it. `matched_age_likes` and `coded_negative_share` are declared with no method.
- E111 asks for literal expected values: the tests of E01, E04, E99 and E157 hold them (`H1_TABLE` in `tests/s21_support.py` and `tests/client/monitoring-history.test.mjs`).
- `tests/test_s21_docs.py` was written before the docs but not run against the old docs.
- 16 mutations of the view were tried in scratch copies, not committed.
- Intermittent database tests can fail at random in full runs and pass alone. They are not S21.
- The protected files and the 11 test entries wait for owner approval at sign-off (S21-Q5).
- Round 2 and 3 correct only MAJOR and BLOCKER findings; MINOR findings become known issues.
