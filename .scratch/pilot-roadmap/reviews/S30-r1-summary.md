# S30 round 1 summary

Base `e55f11b819a1cb3c94ef3bdf931d0ca009f772c8`. Round 1 code head `4c9b1c83`; final head `a245360c` on integration/pilot-roadmap-b, after a fast-forward to coord `758f9020` (coord holds S30 and S21 together).

## Files

Product code:
- `src/smi_review/learning_reads.py` (new): `LearningReads` with LR1–LR5 and LC1–LC3, their parsers, `SHAPES`, `P1_REASONS` (28 codes) and the marker `{state: "unreadable", code: "learning_value_unreadable"}`.
- `src/smi_campaigns/planning/store.py`: the `guard` keyword of `save_plan` and `add_note`, the PO1 check order, PO2 (`planning_state_unreadable`), the reads `context`, `plan_page`, `note_page` and `request_holder`, and `_shortlist_read` (the shortlist read before the locking transaction of `add_note` and `note_page`).
- `src/smi_campaigns/reads.py`: `learning_context`, `learning_brief` and `shortlist_owners`.
- `src/smi_review/quality/store.py`: QO1–QO4 (`export_with_disposition`, `packet_counts`, `packet_page`, `preview`, `request_holder`, markers for damaged stored values, `operational_review_state_unreadable`).
- `src/smi_review/app.py`, `views.py`, `http.py`: the P1 shell for `/campaigns/{id}/planning`, `/learning` and `/learning/packets/{id}`, the P1 routes and the three bundled modules.
- `src/smi_review/static/client/`: new `learning.mjs`, `learning-form.mjs` and `learning-display.mjs`; changed `catalogs.mjs` (the `learning.*` block in EN and KO), `entry.mjs` and `navigation.json`.
- `src/smi_review/planning_views.py`: removed.
- `tools/registry_literal_exceptions.toml` (protected): two entries (`conflict` in `learning-form.mjs`; `unavailable` in `learning-display.mjs`, S30-Q10). `tools/docs_freshness_allowlist.toml` (protected): one entry removed.

Documentation:
- `docs/`: `README.md`, `architecture.md`, `client-review-checklist.md`, `evaluation.md`, `local-review.md`, `planning.md`, `user-guide.md`, new ADR 0027.
- `implementation-roadmap/traceability.md`.
- Six `AGENTS.md` files (protected): `src/smi_review/`, `src/smi_review/static/client/`, `src/smi_review/api/`, `src/smi_review/quality/`, `src/smi_campaigns/`, `src/smi_campaigns/planning/`.

Tests:
- New: `tests/test_s30_*.py` (9 files), `tests/s30_support.py`, `tests/client/learning*` (8 files), `tests/fixtures/s30/` (12 files).
- Changed: `tests/test_decisions_commands.py`, `tests/test_decisions_retirement.py`, `tests/test_graph_screen.py`, `tests/test_monitoring_planning.py`, `tests/test_task_reads_http.py` (S30-Q9: 9 `compose_governed` calls, `learning_reads.py` in the path set). `implementor/S30-r1-report.md` gives the exact lines.

## Behaviour

- **Reads.** LR1 `/learning/campaigns/{id}`: the campaign context, the 50 newest shortlists with their packet counts and the offered actions. LR2 `.../plans` and LR3 `.../notes`: pages of plan and note revisions, newest first. LR4 `/learning/packets[?campaign=]`: a page of packets. LR5 `/learning/packets/{id}`: the packet preview. LR3 and LR5 are governed; the other reads are source-free.
- **Commands.** LC1 `POST .../plans` saves a proposed plan revision. LC2 `POST .../notes` adds a human decision note. LC3 `POST /learning/packets` exports a review packet. Each runs as the server human actor. One P1 request ID names one command on one target.
- **Damaged stored values.** A stored value that the owner cannot read shows as the marker at its own field. The other fields stay.
- **Screen P1.** The campaign view shows the context, the plan form, the note form, both histories and the packets; the packet view shows the preview; the index lists campaigns and packets. EN and KO. A model checker examines the form reducer (default depth 8; `--deep` of the checker command, depth 12). The status region shows the status line of the last answered form.
- **No browser review record.** P1 exports and previews packets. Records stay with `tools/operational_quality.py`.
- **Retired.** The server planning page. `POST /campaigns/{id}/plans` and `POST /campaigns/{id}/notes` answer 404 and write no row. Each item P01–P74 of the parity map has a parity test against the recorded base pages in `tests/fixtures/s30/`.

## Checks at the final head

- Static check:
  - Base 67d1388e (coord before S30): exit 1 at the guard; 8 PROTECTED_CHANGE, 6 TEST_CHANGE, 12 ASSERTION_CHANGE.
  - Base e55f11b: exit 1 at the guard; 15, 16 and 19 (these also hold the S21 and S26 lines).
  - Default base: exit 0 (ruff, mypy, import-linter 11/11, docs, client catalogs 4126 keys, Node 837 of 837).
- Recorder S30-r1b: `CHECK_FAILED`, exit 1, at the guard.
- Full pytest (round 1, at 4c9b1c83, one run): 13 failed, 7876 passed, 282 errors. Two failures were the scan tests of S30-Q9 and S30-Q10; they pass now. The other 11 failures and the 282 errors were database connection drops (port 6543). They passed in a `--lf` rerun or alone.
- Targeted at the final head: S30 tests and the edited planning tests 277 passed; the scan and registry tests 389 passed; the merge-touched tests 200, 9 and 100 (Node) passed.
- Coverage: 23 ACs; 192 of 199 edge rows have a test. The six documentation rows have the docs check. E179 has no test. All 74 parity items have a test.
