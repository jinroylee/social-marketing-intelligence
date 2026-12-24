# S20 correction round 1 report

Goal: correct each accepted finding of review round 1 (C1 to C12, P1) and the gate residual, with no other behaviour change.

- Ticket base: `cda051a85a061f876919d46fe15d09f1b7a24448`. Start of this ticket: `4118f55e`. Code, docs and contract head: `d60166b7f08d55e42a0f76bfc9b717d45373bf0c`. The commit of this report changes only `.scratch`.
- Nothing was pushed. The full pytest suite was not run.
- Lessons applied: IMPLEM-001, 002, 011, 014, 017, 019, 021, 022, 023.

## Items for the owner or the coordinator

1. **`src/smi_runtime/AGENTS.md:11` is not edited.** It is protected and it is not in the S20-Q8 list. One clause is now out of date.
   - Now: "and names the alert detect refusals and schedule refusals that have no owner registry."
   - Proposed: "takes the alert detect refusals from `smi_monitoring.alerts.codes`, and names the schedule refusals that have no owner registry."
2. **Three edits of existing tests, approved by S20-R1-C8.** Only module docstrings changed. No assertion changed.
   - `tests/test_s19_live_volume.py:3-4`: "W02 is accepted (S20): `ReviewApp` selects the live-page version. The other owners in this file are trusted test construction."
   - `tests/test_s19_live_semantic.py:4-5`: "W02 is accepted (S20): `ReviewApp` selects the live-page version. The owners in this file are trusted test construction."
   - `tests/test_s19_r1_proofs.py:3-5`: "W02 is accepted (S20): the review application constructs live-page owners; the other owners in this file are trusted test construction."
3. **Later contracts need a check.** `S21-contract.md:95` says that `M1_REASONS` keeps 54 codes. It is now 53. The S22 contract describes the older reads of damaged values, which C4 changes.
4. **The gate residual is in another function than `accepted.md` names.** The `in` assertion was in `test_e68_e69_both_versions_stay_and_an_unknown_version_is_reported`, line 334. `test_e102_e103_e150_…` already asserts whole lists.

## Commits and proofs

| ID | Test commit | Fix commit | Before the fix | After the fix |
|---|---|---|---|---|
| C1 | `6055dca4` | `fd826686` | 3 pytest and 1 Node test failed | passed |
| C2 | `325d89a1` | `e833ebb1` | 2 Node tests failed | passed |
| C3 | `552c3f40` | `11112bf3` | 1 failed: the href was `/monitoring/assessments` | passed |
| C4 | `d7e5dfd8` | `023440bf` | 29 failed, 10 passed | passed |
| C5 | `27074845` | `23e430b9` | 1 failed | passed |
| C6 | `4c215f07` | `501d3398` | 1 failed | passed |
| C7 | `b0be7c6f` | `85f1ca6e` | 1 failed: the volume codes were literals in the runtime registry | passed |
| C8 | `0a21caa4` | `11580236` | 1 failed: it named the three modules | passed |
| C9 | `b57253f0` | `78411df6` | 1 failed | passed |
| C10 | `372bb020` | `6ebc7bc2` | 1 failed | passed |
| C11 | `28366053` | `35e0a372` | 1 failed | passed |
| C12 | `1163ec7b` | `0ca8463e` | 4 failed: `[6, 19, 20, 8] == [6, 19, 19, 8]` and three counts of 54 | passed |
| P1 | `8e8d99a5` | `26bd66e7` | 1 Node test failed | passed |
| E94 residual | none | `d60166b7` | not a defect of the product | the test asserts `['collection_saturated', 'method_version_unsupported']` |

Two notes on C4:

- The first form of `test_s20_r1_c4_a_promotion_keeps_the_digits_and_refuses_an_unreadable_time` failed for a clock reason also with the fix. The fix commit gives it the clock of the promotion tests. Without `as_text` in `recent/store.py` the corrected test fails with `TypeError: Object of type _Damaged is not JSON serializable`. The fix commit also corrects the expected text of `/inbox` in the kept page test.
- The fix commit contains one lint correction of the C1 query in `polling/store.py` (ruff S608). The result of the query is the same.

## Instances of each class

- **C1, a blocking attempt outside the newest 100.** MR2 `data` has the key `blocking_attempt` (the attempt item, or null). The read uses the workspace, the topic and the next window end. Thus it also finds an attempt of an earlier activation. The panel shows the state and the cost link from this key.
- **C2, read counts after a receipt.** An accepted and a duplicate new-topic save now make one MR2 read of the new key. When that read is lost, the topic view shows the failure and **Retry** reads again. The other paths keep their counts: `openExisting` makes two reads (R14). A new topic that `checkSaved` proves makes its recovery read and the read of the new view. The reducer effect list did not change, so the checker did not change.
- **C3, the link of the embedded window.** Four pages are corrected and tested: the window page, the quantitative alert, the semantic alert and the alert investigation page.
- **C4, damaged values outside the M1 bodies.**
  - Member times: `captured_at`, `published_at` and `imported_at` that cannot be read keep the controversy reads at 200. The read purges no judgment.
  - Older reads: `read_window`, `read_window_in_transaction`, `read_observation`, `timeline`, `read_alert`, `read_assessment`, `history`, `notifications` and the `detect` results give text and not the internal marker.
  - Pages: the window page, both alert pages and `/inbox` answer 200 for each damaged document.
  - Promotion: it keeps the digits of a long integer. For a time that cannot be read it refuses with `invalid_recent_x_time` and writes nothing.
- **C5, retired pages in the guide.** One paragraph. `docs/monitoring.md` keeps its text on the Python `timeline()`.
- **C6, the composition interface.** The AGENTS.md files of `alerts`, `semantic` and `recent`, and `docs/monitoring.md`. The test also reads the code: only the promotion owner calls `read_window_in_transaction`.
- **C7, codes without their registry.** The six detect refusals and `volume_threshold_unconfigured`. The set of strings is the same.
- **C8, "W02 is open".** The three docstrings. The test reads the docstring of each test module and finds no other instance.
- **C9, the navigation label.** `docs/user-guide.md` and one more instance in `docs/local-review.md`.
- **C10 and C11.** One sentence each in `docs/local-review.md`. C11 names the counts of MR1, MR2, MR3, MR5, MR7, MR8 and MR9.
- **C12, 53 reasons.** The code, both catalogs, `docs/local-review.md`, `src/smi_review/AGENTS.md`, the S20 contract and four test files. The owner code and its registry stay. A `source_policy_id` that is not a string stays `invalid_monitoring_topic`.
- **P1, an English registry label.** The label is now the catalog text of the route in EN and KO. An unknown route shows the unreadable text. `discovery.mjs` did not change.

## Verification

| Check, at `d60166b7` | Result |
|---|---|
| All `tests/test_s20_*.py` (620 tests) and 15 related files, managed wrapper | 1,012 passed, 0 failed |
| All client Node tests | 664 passed, 0 failed, 0 skipped |
| `node tools/check_client.mjs` | pass, 3,326 keys in EN and KO |
| Model checker, default profile | 780,207 states, depth 8, exhausted, no violation |
| ruff on `src`, `tests` and `tools` | pass |
| mypy on the 10 changed Python source files | pass |
| Import contracts | 11 kept, 0 broken |
| `tools/check_docs.py` | pass |
| `tools/check.py --static` | exit 1 at the guard; the later stages did not run |
| Recorder `S20-r1corr` at `d60166b7` | exit 1 at the guard, `valid` true; stages `node` and `python` not run |

- The recorder has 86 findings: 54 ASSERTION_CHANGE, 25 TEST_CHANGE and 7 PROTECTED_CHANGE. They are the 83 findings of record `S20-r1fix` and one TEST_CHANGE for each of the three docstring edits.
- `tools/check.py --static` compares with the last commit. It names only `tests/test_s20_monitoring_reads.py:320` and `:334`, the E94 edit. This file is new at the ticket base.
- Record: `d60166b7f08d-1798088944084173000-8c68c31b67774a71bf62042d5d33a3b4.json`. The result file names the record at the final head.
- The full pytest suite was not run.
