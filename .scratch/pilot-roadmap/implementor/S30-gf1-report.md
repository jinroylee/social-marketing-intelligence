# S30 gate fix 1: report

Writer: implementor2, worktree /Users/makinarocks/smi-b, branch `integration/pilot-roadmap-b`. Start: tree clean, `git merge --ff-only coord/pilot-roadmap` to 0e21fb14.

## Commits

| Commit | Content |
|---|---|
| d4949dc0 | Failing tests: `tests/client/learning-gate.test.mjs` (E128, E172, E174), `tests/test_s30_gate.py` (S30-GF1, E179, S30-GF2), and the E135 length asserts in `learning-parity.test.mjs` and `learning-display.test.mjs` |
| a71c2b27 | Product fixes, and one correction of the new E179 test (it reads one page of 20 and checks the versions of that page) |
| 70107c0a | Contract, docs, AGENTS.md files, plan notes ("Gate fix 1") |
| (this commit) | This report |

## Fixes

| Item | Fix | Failing before | Passing after |
|---|---|---|---|
| 1 E128 | `learning-display.mjs`: the reason leaf has a second map with only `unknown` (`learning.reason.unknown`); the view uses `unknownEntry`. No other learning map has `unknown`, so other code leaves keep `learning.code.unknown`. No other reason leaf exists. | `en: A value that this screen does not know.` | pass |
| 2 E172 | `learning.mjs`: a brief, `objective` or `product_ids` that is the marker shows `learning.plan.briefUnreadable` in place of the needShortlist panel. | no notice | pass |
| 3 E174 | `learning.mjs` `formMeta`: before the first edit, the bound problems (`tooLong`, `tooMany`) of the prefilled plan show; empty fields show nothing until an edit; no `submit`. | `tooLong with the count` | pass |
| 4 E135 | `plans.length` 2 and `notes.length` 2 in the P33-P46 test. Class check: the E129 walk now asserts each recorded list length and each `sources[].texts` length. Other walks already assert lengths or only collect values. | (test only) | pass |
| 5 E179 | `planning/store.py` `add_note`: `decision_note_support` rows insert sorted by `interpretation_id`. The key check of each row locks its `knowledge_assertions` row; LR3 locks them FOR UPDATE sorted by ID. | 503 at run 1 (deadlock) | 20 of 20 runs 200 |
| 6 S30-GF1 | `quality/store.py` `manifest`: decode once, `bounded` per key. | membership, count and denominators were the marker | pass |
| 7 S30-GF2 | `CampaignPlanning.request_lock` (lock only); `export_with_disposition(..., lock=None)` runs `lock` first; LC3 passes `LearningReads._lock`. The guard decision stays after the workspace lock (E160 order unchanged). | 503 at run 1 (deadlock) | 20 of 20 runs: one 200, one 409 `learning_request_conflict`, one row |
| 8 S30-GF3 | Contract AC15 lists the `receipt` map, "These are 18 maps". No doc, AGENTS.md file or S30 test stated 17. | n/a | n/a |

I proved the E179 test again after its correction: with the sort removed, LR3 is 503 in run 1; with the sort, 20 of 20 runs pass.

The barrier tests need support with knowledge interpretations; the default S30 build has none. They publish the frozen dataset of the `campaigns` fixture with its supported interpretations, then `recommend`. A barrier stops one command (E179: LC2 after its first support row; GF2: LC2 after it takes the request lock) until `pg_locks` shows the other command in a lock wait.

## Checks

| Check | Result |
|---|---|
| `tests/test_s30_*.py` (wrapper `--env-db H2_IMPLEMENTOR2_DB`) | 253 passed |
| `test_monitoring_planning`, `test_operational_reviews`, `test_shortlist_curation`, `test_current_comparisons` (wrapper) | 72 passed |
| `node --test tests/client/*.test.mjs` | 843 tests, 843 pass, 0 skip |
| `node tools/check_client.mjs` | passed, 4126 keys, 1568 references |
| S30 checker `learning-form-check.mjs` (default depth 8) | exhausted, 452,246 states, no violation |
| ruff, mypy (4 changed Python files) | passed; no issues |
| import contracts | 11 kept, 0 broken |
| `tools/check_docs.py` | passed |
| `check.py --static`, default base (HEAD~1) | stops at the guard: 3 PROTECTED_CHANGE (the AGENTS.md files below) |
| `check.py --static`, base 0e21fb14 (whole ticket) | guard: 3 PROTECTED_CHANGE, 2 TEST_CHANGE (`learning-display.test.mjs:73`, `learning-parity.test.mjs:316`, the E135 asserts); no ASSERTION, SUPPRESSION or BROAD_EXCEPT |
| `check.py --static`, base HEAD 70107c0a (all later stages) | exit 0: guard clean, ruff passed, mypy 0 changed files (the 4 files passed in the separate run above), import contracts 11 kept, docs passed, catalogs passed, Node 843 of 843 (2,367 s) |

Protected paths changed: `src/smi_campaigns/planning/AGENTS.md`, `src/smi_review/AGENTS.md`, `src/smi_review/quality/AGENTS.md` (the new lock order and the manifest rule, as the docs rules require). No full pytest run and no recorder, as the ticket says.

## Notes

- GF2 changes only LC3. LC1 and LC2 keep campaign lock, then request lock, then source locks; LC3 never takes the campaign lock, so the order request lock before source locks is the same for all three.
- E179: the other lockers of `knowledge_assertions` rows (the knowledge owner reads and the purge) already take them in ID order. I did not change `shortlist_support`.
- No file of the other writer's ticket (S21-r1corr) is changed.
