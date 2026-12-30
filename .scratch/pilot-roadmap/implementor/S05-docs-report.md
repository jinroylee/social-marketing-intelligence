# S05-docs: the facts of the live probe in the documents

State: the documents are complete. The human must install the approval `S05-docs-signoff-2` (section "Corrections of S05-docs4"). It replaces `S05-docs-signoff`. The sections before that one describe S05-docs2, with two corrected facts.

- BASE: `55b60898de2791ce573115d872e92d1964a40dcc`. It contains `3b9b037897972d18ce1c58f65a53ac00bf38a287`, the guard base.
- Commit 1, `docs/` and its test: `4e14eb83`. Commit 2, `implementation-roadmap/` and its test: `41f3090d1893b95d21dd59ef1d614f53dc2482c8`.
- Source of each live fact: `.scratch/pilot-roadmap/reviews/S05-probe-results.md`. No live call, no push, no full pytest run.

## Changed sentence groups

| Document | Before | Now |
| --- | --- | --- |
| `docs/source-integrations.md`, keyword | no live receipt for mapper v2; the live receipt is an unmet prerequisite | the sample: 52 requests, ten tasks with one row each, four rows in scope and six outside (five for a word of the query that is not in the caption, one for its publication date), one published post with v2, 3 to 10 requests for a task (the two tasks that ran completely with the delay of 30 seconds: 3 and 4 requests, less than 4 minutes each), the handle and the display name in 10 of 10 rows, the fields with their counts, no capture time, charges unknown. The other prerequisites stay for other use |
| `docs/source-integrations.md`, detail route | not verified against the provider | the same, and the probe did not call the two detail datasets. Five counts were present in 10 of 10 rows of the keyword dataset |
| `docs/source-integrations.md`, X | acceptance not verified, no live receipt | the provider accepted the request: 12 requests, one HTTP 402, 11 windows, 40 posts with like, repost and reply counts, no capture time, metric time or view count, counts endpoint not called |
| `docs/monitoring.md` | no live receipt | saturation 4 of 11 (4 of 4 for a broad word, 0 of 7 for a narrow phrase), the last 26 to 41 minutes, 14.7 to 18.4 hours, the evidence for W02, the recommendation for the depth, the recorded deactivations |
| `docs/campaigns.md` | no live receipt of "this change" | the same, and seven model requests of the product succeeded later. This is not a measurement of quality |
| `docs/tasks.md` | the live receipt of v2 is an unmet prerequisite | the probe published one post with v2. The other prerequisites stay for other use |
| `docs/user-guide.md` | the live behavior of v2 is not verified | one post published with v2. Charges and language quality are not verified |
| `docs/architecture.md` | simulated verification only | the software tests are simulated. The four probe rows passed. No receipt of current access, no live readiness |
| `docs/data-model.md` | all verification is simulated, no live receipt | the software tests are simulated. Seven model requests succeeded. No live readiness |
| `docs/functional-requirements.md` | a live receipt for X is an external prerequisite | 11 windows collected. Live readiness stays an external prerequisite |
| Roadmap, S05 | planned; U1 is not granted | complete, with the link to the results. U1 is granted for the caps of S05 only |
| Roadmap, S08 | waits for U1 | waits for a named marketer, a KR/JP reader and the bounded discovery corpus. S05-docs4 adds the authorization of the corpus |
| Roadmap, user decision U1 | the default without an answer; affects S08 | the answer of 2026-12-29 and 2026-12-30; S05-docs4 names S08 again |

`docs/costs.md` and the email text have no wrong sentence and no change. S31 to S34 have no change.

For the roadmap I edited only `source/plan_source.json` and ran the two generators.

## Test edits

| Test | Old check | New check |
| --- | --- | --- |
| `tests/test_l1_docs.py`, `test_e35_a_changed_sentence_has_its_new_text_only`, cases `docs/source-integrations.md-3`, `-5`, `-6`, `-7`, the case of `docs/tasks.md` with the live receipt, and the case of `docs/user-guide.md` | the text from before L1 is absent; the text of L1 is present | the text from before L1 is absent; the text of S05-docs is present |
| `tests/test_l1_docs.py`, new test `test_s05_a_sentence_that_the_live_probe_made_false_is_gone`, 9 cases | none | each replaced text of L1 is absent |
| `tests/test_s24_docs.py`, `test_e102_each_hit_states_the_installed_method_or_is_a_snapshot` | five snapshots are equal to the S24 base | three snapshots are equal to the base. In `implementation-sequence.md` one exact text, and in `plan.json` seven exact texts, must each occur one time. The test puts each one back to its base text, and then the full file must be equal to the base |

No assertion is removed. No other existing test holds one of the five added sentences.

### Controls of the S24 test

| Change | Result |
| --- | --- |
| none | passed |
| `implementation-sequence.md`, line 20 | failed |
| `implementation-sequence.md`, the U3 row | failed |
| `plan.json`, one space on line 3 | failed |
| `plan.json`, the ID of S24 | failed |
| `plan.json`, inside one of the new texts | failed |

## Results at commit 2

| Check | Result |
| --- | --- |
| 15 test files without the database wrapper, three processes | 1139 passed |
| 12 test files through the database wrapper, `implementor-20261230103318-99304`, no lost connection | 288 passed |
| `tools/check_docs.py` with the freshness check, ruff | pass |
| The two generators | they give the committed files, but not the two traceability files (see below) |
| `verify_plan.py` | fails, as at the base |

All tests ran on Python 3.13.9.

**`verify_plan.py`, accepted old failures:** it stops at the missing evidence `src/smi_review/static/review.js` (S04). Behind this are the missing `src/smi_review/graph_views.py` (S18), seven broken links to these two files, and the closed record of W02. A temporary copy of the verifier that tolerates them passed each other check on the draft of the roadmap. Commit 2 has the same roadmap files.

**Traceability:** `build_plan.py` removes hand-written notes from `traceability.md` and one text from `traceability.json`, also without my change. I put the two files back. This is a second item for the backlog.

## Approval (replaced, do not install)

- Approval commit: `449472285887ed8646c368a7d1925dabcf273353` on the local branch `approval/S05-docs-signoff`. Its parent is commit 2. It adds only `tools/check_approvals.json`.
- Manifest SHA-256: `5a3a1b828ee18b661d8b8651f5c2e8ad245d1553532c2b179798bd9e89629e1d`
- One entry, base `3b9b037897972d18ce1c58f65a53ac00bf38a287`, two exact paths with the rule `TEST_CHANGE`, mode `100644`, no wildcard: `tests/test_l1_docs.py` and `tests/test_s24_docs.py`.

Synthetic verification in a temporary clone with its own Git common directory (`S05-docs-evidence/synthetic.log`). I did not open or write the real trust store.

| Case | Exit | Diagnostics |
| --- | ---: | --- |
| without the approval | 1 | 2, one for each of the two paths |
| with the approval | 0 | 0 |
| revoked | 1 | the same 2 |

Replaced by `S05-docs-signoff-2`. The old instruction was: add this object to `approvals` in `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json`. The existing entries stay.

```json
{"approval_commit": "449472285887ed8646c368a7d1925dabcf273353", "manifest_sha256": "5a3a1b828ee18b661d8b8651f5c2e8ad245d1553532c2b179798bd9e89629e1d", "decision_id": "S05-docs-signoff"}
```

## Open points

- The U1 grant covers the caps of S05 only. More live keyword calls for the corpus of S08 need an authorization.
- The generator writes "Assignee: none. The spec is built." for each spec with a status, thus also for S05.
- The premises P1 to P4 of S28 stay provisional until S33.

Lessons used: IMPLEM-014 (each document sentence with the changed fact) and IMPLEM-022 (a control for each changed check).

## Corrections of S05-docs4

Findings: `.scratch/pilot-roadmap/reviews/S05-r1/accepted.md`. BASE `42275de92cd726598346ee32c7eeeb5dd0a19dfd`, commit `c924780350aa45873bd088b980a80b4db071ec65`.

| Finding | Correction |
| --- | --- |
| S05-RK-docs-1 | S08 has no text "U1 is no longer a blocker". It names the grant of U1 (the caps of the live probes only), the approval of up to 80 more keyword requests for the corpus, and the new authorization for each call above that. S05 and the U1 row agree with it. S08 is in the "Affects" list again |
| S05-RK-docs-2 | `docs/user-guide.md` and `docs/local-review.md` name the seven model requests that succeeded, and claim no live readiness and no human model quality |
| Same rule, two more texts | `docs/source-integrations.md`: the count of published posts of v2 is now a fact of the dated probe, because a count can become old |

Regression tests in `tests/test_l1_docs.py`: two more forbidden texts, two cases for the new model sentences, and one test for S08 and the U1 row. At BASE 5 failed and 26 passed. `S05_SNAPSHOT_CHANGES` in `tests/test_s24_docs.py` has the new exact texts: one in the sequence and six in `plan.json`. The "Affects" text is equal to the S24 base again. The full comparison stays.

Controls of the snapshot test: no change passes. One changed line fails in each of these: the sequence at line 20, at the U3 row and with S08 removed from the U1 row; `plan.json` at line 3, at the ID of S24 and inside a new text.

Similar texts that stay, because the facts do not make them false: `docs/campaigns.md:14` and `:375` (ranking; the probe facts do not name a ranking), `docs/source-integrations.md:67`, `:188` and `:237` (local tests; other detail kinds), `docs/local-review.md:321`, `docs/functional-requirements.md:37` and `:39`, `docs/roadmap.md` (readiness).

First run: `tests/test_graph_docs.py::test_e41_each_stale_phrase_hit_is_kept_with_a_reason_and_no_graph_hit_is_stale` failed, because a new sentence had the phrase "is the only". I changed the sentence, not that test.

Results: 33 test files at the commit, 1650 passed (1336 without the wrapper; 314 through it, `implementor-20261230110757-43025`). `tests/test_graph_pages.py`, 180 passed, ran before the change of that one sentence (`implementor-20261230105323-26706`); it does not read the changed files. Python 3.13.9. No lost connection. `verify_plan.py` fails for the accepted old reason.

Approval commit `4ee8f3bfe06d4526eba3189209b9bc34b4ec3e5e` on the local branch `approval/S05-docs-signoff-2`, base `3b9b037897972d18ce1c58f65a53ac00bf38a287`, the same two exact paths, rule `TEST_CHANGE`. Synthetic exit codes: without 1, with 0, revoked 1 (`S05-docs-evidence/signoff-2/synthetic.log`). Add this object to `approvals` in the trust context. The existing entries stay.

```json
{"approval_commit": "4ee8f3bfe06d4526eba3189209b9bc34b4ec3e5e", "manifest_sha256": "ed9866d9945ef6d85912452e133f75d181583f1bffc71155189ab2ed9bc1662f", "decision_id": "S05-docs-signoff-2"}
```
