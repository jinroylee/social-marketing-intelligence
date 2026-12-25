# S22-r1corr report (implementor2)

Correction round 1 of S22 (harness v2.1 step 8, full lane). Worktree `/Users/makinarocks/smi-b`, branch `integration/pilot-roadmap-b`. Start: `git status` clean at `adfe438e`. No merge, fast-forward or rebase onto `coord/pilot-roadmap` (S22-D5).

Inputs: `reviews/S22-r1/accepted.md`, `reviews/S22-r1/candidates.md` (C1 to C4), `reviews/S22-r1/validator-vote.md` (D2), `reviews/S22-constraints.md` (S22-R1D1, S22-R1D2), `contracts/S22-contract.md`, `reviews/S22-decided.md`.

Each finding has a failing-test commit first and then the fix commit. Each failing-test commit was run before its fix: every new test failed at the line that the finding names, and no test failed in setup.

The 22 existing-test entries of the contract table did not change. This round edits no other existing test. The new tests are in the S22 test files only (`tests/s22_support.py`, `tests/test_s22_*.py`), which S22 added. No S30 file was changed. `src/smi_knowledge/queries/store.py` and its AGENTS.md were not changed.

## C2: a stored policy reference of a wrong type

Root cause: `window_damaged` (`src/smi_monitoring/recent/documents.py`) put `configuration['source_policy_id']` into a set before it checked the type. `{}`, `[]`, `{"a":1}` or `["x"]` raised `TypeError` (unhashable). IR1 and IR2 gave 503, and IC1 and IC2 gave 503.

Fix: `window_damaged` checks that each policy reference (the configuration reference and each capture `policy_context_id`) is text or None before it builds the set. A reference that is not text gives a damaged window.

Instances of the class (every set or dictionary key built from a stored policy reference):

| Place | Before | Now |
| --- | --- | --- |
| `recent/documents.py` `window_damaged`, configuration reference and capture references | set built before the type check | fixed |
| `context/store.py` `_readable_loss` (new in C3) | not present | builds the set from text references only |
| `recent/snapshot.py` `policy` (`_policies` key), `_use` (`_used` key), `allows` | `policy` returns None for a reference that is not text before the key is used | no change needed |
| `recent/snapshot.py` `_context`, `window` | gives the reference to `policy`/`allows` only | no change needed |
| `recent/snapshot.py` `history_frontier` | SQL selects `jsonb_typeof(...)='string'` only | no change needed |
| `history/store.py:277-278` | `isinstance(named, str)` check before the set | no change needed |
| `alerts/store.py:69-71` | compares with `!=`, builds no key | no change needed |
| capture `policy_context_id` | column `TEXT NOT NULL` | covered by the same check, cannot be another type |

Commits: `a2b6406c` (failing tests), `323c5858` (fix; also one sentence in `docs/monitoring.md`).

Tests:
- `tests/test_s22_owners.py::test_s22_r1_c2_a_policy_reference_of_a_wrong_type_makes_the_window_damaged` (4 values).
- `tests/test_s22_commands.py::test_s22_r1_c2_a_policy_reference_of_a_wrong_type` (volume and controversy, 4 values). It checks: IR1 200, IR2 `unreadable` with no stored flag, IC1 409 `monitoring_state_unreadable` / `operator-reconciliation`, IC2 409 `monitoring_state_unreadable`.

Before the fix: 12 failed (TypeError, and 503 at IR1).

## C1: a stored KB time that Python cannot hold

Root cause: psycopg raises `psycopg.DataError` when it decodes `infinity` or a time after the year 9999 in a `timestamptz` column. The savepoint handlers of the KB reads caught only the decoder errors. IR2 gave 503 instead of the `unreadable` marker, and IC2 of a promoted capture gave 503 instead of 409.

Fix: `AlertInvestigations._knowledge`, `AlertInvestigations._lost_member` and `MonitoringPromotion._published` catch `psycopg.DataError` inside their savepoints, beside the decoder errors. The context owner keeps the list in one tuple, `_DAMAGE`. `psycopg.Error` and the other database errors are not caught, so a lost connection or a lock failure stays a fault (503).

Instances of the class (every place that decodes a stored timestamp or policy in the S22 damage paths):

| Place | Columns it decodes | Now |
| --- | --- | --- |
| `context/store.py` `_knowledge` (`KnowledgeQueries.read`, `statuses`) | `source_observations.captured_at`, `source_as_of`, `ingested_at`, `derivations.created_at`, `knowledge_publications.published_at`, `metric_observations.measured_at`, `knowledge_query_results.queried_at` | catches `DataError`; the KB result is `DAMAGED` |
| `context/store.py` `_lost_member` (`KnowledgeQueries.member_support`) | the same member columns | catches `DataError`; finds no loss, the result stays damage |
| `promotion/store.py` `_published` (`KnowledgePublications.read`) | the publication member columns | catches `DataError`; `StateUnreadable` |
| `context/store.py` `save` (`KnowledgeQueries.search`) | the KB rows of the scan | D2 below |
| `context/store.py` `alert`, `page`, `record` row read; `recent/snapshot.py` windows and policies; `promotion/store.py` `page`, `record` | recent and investigation times and policies | already `marked_cursor` (`DAMAGED` in place of the value); no change |
| `KnowledgePublications.lock_current` | none (an advisory lock) | no change |

Commits: `38918fb8` (failing tests and the helpers `kb_metric_account`, `KB_TIMES`, `UNREADABLE_TIMES` and `damage_time` in `tests/s22_support.py`), `8652463a` (fix; also one sentence in `docs/monitoring.md`).

Tests:
- `tests/test_s22_reads.py::test_s22_r1_c1_a_stored_time_that_cannot_be_read_is_unreadable`: 7 columns × 2 values. Each case checks IR2 `knowledge` = the unreadable marker, `unreadable`, explanation null and no stored flag; after the repair, IR2 is equal to the first read (`shown`).
- `tests/test_s22_reads.py::test_s22_r1_c1_an_unreadable_time_beside_a_revoked_member_withholds`: `withheld` and the stored flag.
- `tests/test_s22_commands.py::test_s22_r1_c1_a_promoted_capture_with_an_unreadable_time`: 6 columns × 2 values. Each case checks 409 `monitoring_state_unreadable` / `operator-reconciliation`; after the repair, a new IC2 is `recorded`.

Before the fix: 27 failed, at IR2 (503) and at IC2 (503).

## D2 (S22-R1D2): a new IC1 whose KB search meets a damaged row

Root cause: `AlertInvestigations.save` called `KnowledgeQueries.search` with no damage boundary. A KB row with a damaged time or a damaged stored policy raised a decoder error or `DataError`, and IC1 gave 503.

Fix: `save` runs the search in a savepoint. `_DAMAGE` (the decoder errors and `psycopg.DataError`) gives `StateUnreadable` (409 `monitoring_state_unreadable`), and the transaction writes no row. A refusal of the knowledge owner (`EvidenceError`) keeps its code. The order of the checks before the search does not change.

Instances: `save` is the one IC1 path that reads KB rows. IR1 to IR4 read no KB row in a new search. MR5 is not in this owner.

Commits: `92ac4ab9` (failing tests), `955442f5` (fix; also `src/smi_monitoring/context/AGENTS.md`, `docs/monitoring.md` and `docs/local-review.md`).

Test: `tests/test_s22_commands.py::test_s22_r1_d2_a_new_investigation_over_a_damaged_kb_row` with a time of `infinity`, a policy of `true` and a policy that is a 5,000-digit integer. Each case checks 409 `monitoring_state_unreadable` / `operator-reconciliation` and an empty IR1.

Before the fix: 3 failed (503).

## C3 (S22-R1D1, reading A): readable lost support beside a damaged capture

Root cause: `AlertInvestigations._alert_lost` gave false for every damaged alert, so a withdrawn capture or a denying readable policy beside a damaged capture gave `unreadable` and stored no flag.

Fix: for a damaged alert, `_alert_lost(moment, alert)` checks each alert window for a readable loss (`_readable_loss`):
- a capture whose body the recent owner removed with a stored reason (`state` is the stored purge reason, for example `source_withdrawn`);
- a source policy of the window or of a capture that `policy_readable` accepts and that does not permit process, display or retain at the snapshot time.

A policy that cannot be read, and a policy reference that is not text, are damage. The aggregate `current_support` and `usable` values stay unused for a damaged alert. For an alert with no damaged window, the rule does not change. `explanation_state`, `window_damaged` and the alert owners did not change. The IC1 order does not change: a damaged window gives `StateUnreadable` before `_alert_lost`. The explanation stays null while the damage exists.

Instances of the class (every damaged-versus-lost decision for the original dependencies of an alert):

| Place | Now |
| --- | --- |
| `context/store.py` `_alert_lost`, called by `record` (IR2, installed `read`, `investigate`) | fixed |
| `context/store.py` `_alert_lost`, called by `save` (IC1) | same function; `save` refuses a damaged alert first, so only the undamaged branch runs there |
| KB members: `_lost_member` (S22-GF3, S22-GF4) | already per member; no change |
| `investigation_reads.py:409` (IR1 offer of `investigate_alert`) | an offer of the screen, not a loss decision; no change |

Commits: `edd613d5` (failing tests), `84be44d1` (fix; also `src/smi_monitoring/context/AGENTS.md`, `docs/monitoring.md` and `docs/local-review.md`).

Tests:
- `tests/test_s22_lost_support.py::test_s22_r1_c3_readable_lost_support_beside_a_damaged_capture` (volume and controversy). One capture gets the damaged body `5`. The control (damage alone) gives `unreadable` with no flag. Then `RecentMonitoring.withdraw` of another capture gives `withheld`, explanation null and the stored flag. The state stays `withheld` after the repair.
- `tests/test_s22_lost_support.py::test_s22_r1_c3_a_denied_policy_beside_a_damaged_capture_time` (`can_display` false, `can_process` false). A `captured_at` of `9999-12-31T23:59:59-05:00` beside it gives `withheld`, null and the flag. The state stays `withheld` after the policy and the time are repaired.

Before the fix: 4 failed (`unreadable` != `withheld`); both controls passed.

## C4: the documents state what the screen keeps

Root cause: `docs/local-review.md` said "The screen state holds IDs, codes, flags and numbers only" (M2 screen) and "The screen state holds IDs and codes only, never a source value." (Selected monitoring promotion). The screen also keeps the applied answers of the open view in memory.

Fix: both sentences now say:
- the command and selection state holds IDs, codes, flags and numbers only;
- the screen also keeps the applied answers of the open view in memory;
- a withheld read removes all values of its answer, and the end of a lease removes the named values;
- the screen keeps no browser storage.

The client code confirms these facts: `investigation.mjs` keeps `keep` rows at the end of a lease and no value after a withheld read, and no investigation module uses browser storage. The client and AGENTS.md did not change.

Instances (every document that states the same fact about source-free retention): only these two sentences were false. `docs/local-review.md:543` and `:706` (other screens, "no browser storage"), `:662` and `:792` (receipts) and the comment at `investigation-form.mjs:21` (the form state) are true and did not change.

Commits: `e6abac4d` (failing test), `8d5308f2` (fix).

Test: `tests/test_s22_docs.py::test_s22_r1_c4_the_documents_state_what_the_screen_keeps`. Before the fix: 1 failed.

## Verification at `8d5308f2`

All database commands ran through `PATH="$PATH:/opt/miniconda3/bin" .scratch/pilot-roadmap/tools/dbtest_lock.sh --env-db H2_IMPLEMENTOR2_DB -- ...`, one at a time. The lock tool prints no run ID; the recorder record is the run identity of the recorder.

- `uv run --locked pytest -q -p no:cacheprovider tests/test_s22_*.py` (14 files, all touched test files included; Python 3.13.9): **373 passed, 0 failed, 0 errors in 200.19 s**, exit 0.
- `node --test tests/client/investigation*.test.mjs` (5 files): **125 tests, 125 pass, 0 fail**, exit 0.
- `uv run --locked ruff check` on the 9 changed Python files: all checks passed.
- `uv run --locked mypy src/smi_monitoring/context/store.py src/smi_monitoring/promotion/store.py src/smi_monitoring/recent/documents.py`: no issues in 3 source files.
- `uv run --locked python tools/check_docs.py`: links, physical ERD coverage, instruction symlinks and freshness passed.
- `node tools/check_client.mjs`: not run; no catalog changed.
- Full pytest suite: not run (the ticket says so).
- Recorder: `dbtest_lock.sh --env-db H2_IMPLEMENTOR2_DB -- uv run --locked python tools/check_record.py --base 1ca76ac785fa34728de4768471ac0b3a241f5586 --label S22-r1corr` at `8d5308f2`: `check_record: CHECK_FAILED`, exit 1, at the guard before sign-off, as the ticket expects. Diagnostics (93): 55 ASSERTION_CHANGE, 32 TEST_CHANGE, 5 PROTECTED_CHANGE (`src/smi_knowledge/queries/AGENTS.md`, `src/smi_monitoring/context/AGENTS.md`, `src/smi_monitoring/promotion/AGENTS.md`, `src/smi_review/AGENTS.md`, `src/smi_review/static/client/AGENTS.md`), 1 EXCEPTION_GUARD_CHANGE (`tests/test_s20_retirement.py`, entry 21). Every test line is in the 16 contract-table files. Against the S22-r1 record (92), the one added diagnostic is the PROTECTED_CHANGE of `src/smi_knowledge/queries/AGENTS.md`, which S22-gf1b (S22-GF4) wrote; this round did not change that file. There is no SUPPRESSION_ADDED, BROAD_EXCEPT_ADDED or other kind. Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/8d5308f21d56-1798236887880447000-9c49182ab2ba4c7fa97ba2d8ffdc9039.json`.

## Files changed

- Product: `src/smi_monitoring/recent/documents.py`, `src/smi_monitoring/context/store.py`, `src/smi_monitoring/promotion/store.py`.
- Documents: `src/smi_monitoring/context/AGENTS.md` (and its `CLAUDE.md` symlink), `docs/monitoring.md`, `docs/local-review.md`.
- Tests: `tests/s22_support.py`, `tests/test_s22_owners.py`, `tests/test_s22_commands.py`, `tests/test_s22_reads.py`, `tests/test_s22_lost_support.py`, `tests/test_s22_docs.py`.
