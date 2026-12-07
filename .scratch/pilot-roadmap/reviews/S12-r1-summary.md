# S12 r1 summary: campaign decisions

Base `5460afeec3b5c26901d48767cdc8d208e706d04f`, head ``9aaff6a` (code)`, branch `integration/pilot-roadmap`. 71 files outside `.scratch/` changed.

## API

- `/api/v1` has 17 new routes. R1–R8 are commands: start a campaign, revise a brief, interpret criteria, prepare a comparison, recommend, curate, admit discovery and accept a regeneration. R9–R17 are reads: brief, brief history, shortlist history, interpretation, governed comparison page, governed shortlist view, regeneration offer, regeneration request and interpretation history.
- A command body has exactly the keys `request_id`, `target`, `expected_head` and `payload`.
- On an S12 route, each error has `error.reason`. A head conflict also has `expected_head` and `current_head`. The closed reason list is `smi_review.decisions.faults.REASONS`. S10 and graph errors are unchanged.
- R5 and R8 save the shortlist first. When the discovery admission fails after the save, the disposition is `not_recorded`, and R7 admits it once. A regeneration event has at most one successor.
- Commands do not use synthetic support.
- R13 and R14 return governed values: 500 code-point text cut, 100 code-point account-key cut, pages of 1–23 items (default 20) and a `result_statement` with ten keys.
- Stored values that do not decode as the expected shape are read as null. Counts are integers from 0 to 9,007,199,254,740,991.

## Server code

- New package `src/smi_review/decisions/` (`__init__.py`, `commands.py`, `faults.py`, `governed.py`, `history.py`, `text.py`).
- `src/smi_review/api/contracts.py` and `router.py`: `ApiFault.detail` and `Route.reasons`.
- `src/smi_review/server.py`: transport refusals on S12 paths have `reason` null.
- `src/smi_campaigns/reads.py`: history reads, governed comparison and shortlist reads, `readable_count`, `decode_stored` and the shared support-state rule. `src/smi_campaigns/store.py` calls the shared rule.
- `src/smi_tasks/campaigns/__init__.py`: `recommend_with_disposition`, `disposition`, `admit` and the one-successor rule. `recommend` is unchanged.

## Client

- New modules `decisions.mjs`, `decision-ui.mjs`, `decision-text.mjs`, `decision-briefs.mjs` and `decision-results.mjs` show the screens for new brief, edit brief, interpretation, comparison, shortlist and regeneration offer. `entry.mjs` selects the screen from the `view` query key.
- `catalogs.mjs` has `decisions.*` keys in English and Korean, and one text for each reason.
- `api.mjs` accepts `error.reason`. The decision screens read API codes from `registry.mjs`.

## Retirement

- 14 legacy campaign routes and their views are removed and return 404. `src/smi_review/static/review.js` is deleted.
- New page `GET /campaigns/{id}/dataset-comparison`. The frozen-comparison redirect goes to `/?campaign=<id>&view=comparison&comparison=<cid>`.
- Links on the home, inbox, planning and task pages go to the new screens.

## Docs

- `docs/local-review.md` (new section "Campaign decisions"), `docs/campaigns.md`, `docs/user-guide.md`, `docs/architecture.md`, `docs/client-review-checklist.md`, `docs/planning.md`, `docs/tasks.md` and `docs/development.md`.
- Five `AGENTS.md` files: `src/smi_review`, `src/smi_review/api`, `src/smi_review/static/client`, `src/smi_campaigns` and `src/smi_tasks/campaigns`.

## Tests

- New Python files: `tests/decisions_support.py` and 11 `tests/test_decisions_*.py` files (146 test functions).
- New Node files: `tests/client/decisions.test.mjs`, `decisions-catalog.test.mjs`, `decisions-retirement.test.mjs` and the HTTP script `decisions-http.mjs`.
- 14 of the 15 approved existing test files changed. The exact lines are in `.scratch/pilot-roadmap/implementor/S12-agent-C-test-edits.md`.
- All 17 ACs and all 74 rows have a named test.
- Check record at `9aaff6a`: valid, exit 1 at the guard, diagnostics only PROTECTED_CHANGE and the approved TEST_CHANGE / ASSERTION_CHANGE.
- Full suite at `9aaff6a` (run `implementor-20261207142547-96089`): 5918 passed, 0 failed.
- Node stage: 95 passed, 0 failed.
