# S15 sign-off preparation report

## Result

The approval request for S15 is ready for the owner. It covers 20 paths, and it is not installed. The synthetic verification gave exit 1 without the approval, exit 0 with it, and exit 1 after its revocation.

The test review found 13 existing test files with changes. All the changes are inside the S15-Q10 list. Six points need your attention, because a base assertion is removed or weaker: see "Base assertions removed, weakened or made empty". Flag 1 is the most important.

| Item | Value |
| --- | --- |
| Ticket base | `0c17ac1c4cef7995c941dc4943cdbb42b757868c` |
| Head after the fast-forward | `c23a5be566e8acbd19c201d396ae8f1c873214b0` |
| Approval branch (local, not pushed) | `approval/S15-signoff-2026-12-17` |
| Approval commit | `bb2235eb7d923c4bf3dce520076189ae25e5fc27` |
| Manifest path | `tools/check_approvals.json` in the approval commit |
| Manifest SHA-256 | `03e7199c7a66cffe906bdc98139965e321e7b512f1f5068c332c9b1b41985f5d` |
| Git common directory | `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git` |

No product code, test or protected file changed in this ticket. Between the last code head `c8031a10` and this head, only `.scratch` files changed.

## Guard at the head

The guard ran with base `0c17ac1c` and head `c23a5be5`, without a trust context: exit 1, 55 diagnostics (7 `PROTECTED_CHANGE`, 16 `TEST_CHANGE`, 32 `ASSERTION_CHANGE`). The diagnostic lines are identical to the lines of the S15-pfix record at `c8031a10`. No other rule and no other path occurs.

## Covered paths

The paths and rules of the manifest are equal to the paths and rules of the guard log. Hashes and modes come from the Git objects. I calculated each hash a second time with `git show`: 20 paths, 0 differences.

| Path | Rules (count) | Change |
| --- | --- | --- |
| `src/smi_assistant/AGENTS.md` | PROTECTED_CHANGE (1) | question context, question removal, link to the conversation owner |
| `src/smi_assistant/conversations/AGENTS.md` | PROTECTED_CHANGE (1) | new file (before: null) |
| `src/smi_assistant/conversations/CLAUDE.md` | PROTECTED_CHANGE (1) | new symlink `120000` to `AGENTS.md` (before: null) |
| `src/smi_knowledge/queries/AGENTS.md` | PROTECTED_CHANGE (1) | the `remove_question_words` exception |
| `src/smi_review/AGENTS.md` | PROTECTED_CHANGE (1) | `conversation_reads`; text of the retired pages removed |
| `src/smi_review/api/AGENTS.md` | PROTECTED_CHANGE (1) | routes CR1 to CR4 and CC1 to CC6 |
| `src/smi_review/static/client/AGENTS.md` | PROTECTED_CHANGE (1) | conversation screen, composer, display rules |
| `tests/client/dom.mjs` | TEST_CHANGE (1) | stub features |
| `tests/client/http-integration.mjs` | TEST_CHANGE (1) | sample page |
| `tests/test_assistant.py` | TEST_CHANGE (1), ASSERTION_CHANGE (14) | retired form and answer page |
| `tests/test_assistant_enrichment.py` | TEST_CHANGE (1), ASSERTION_CHANGE (4) | retired form and answer page |
| `tests/test_decisions_commands.py` | TEST_CHANGE (1), ASSERTION_CHANGE (2) | route set |
| `tests/test_decisions_docs.py` | TEST_CHANGE (1), ASSERTION_CHANGE (1) | document row |
| `tests/test_decisions_retirement.py` | TEST_CHANGE (1) | probe route |
| `tests/test_graph_pages.py` | TEST_CHANGE (2), ASSERTION_CHANGE (2) | table count |
| `tests/test_operator_commands.py` | TEST_CHANGE (2), ASSERTION_CHANGE (2) | retired form |
| `tests/test_pilot_configuration.py` | TEST_CHANGE (2), ASSERTION_CHANGE (2) | retired form |
| `tests/test_pilot_retrieval.py` | TEST_CHANGE (1), ASSERTION_CHANGE (3) | retired form |
| `tests/test_review.py` | TEST_CHANGE (1) | probe form |
| `tests/test_task_reads_http.py` | TEST_CHANGE (1), ASSERTION_CHANGE (2) | caller count and set |

## Changed lines of the existing tests

The source is `git diff 0c17ac1c HEAD -- tests`. No existing test file is deleted or renamed. The decision for all 13 files is S15-Q10: the coordinator decided it under the owner's delegation, not the owner.

Classes: **R** route call, **T** text source, **S** expected status or code, **C** count or set, **O** other (setup, import, comment or new check).

### Retired question form and answer page

`tests/test_assistant.py`

| Base lines | New lines | Class | Change |
| --- | --- | --- | --- |
| none | 163-168 | O | comment, imports, an app with conversation settings, its migration |
| 165 to 168 | 171 | T | texts of the form replaced by the mount of the conversation screen (flag 2) |
| 169 to 171 | 172-175 | R | form POST with forged fields replaced by CC1 and CC2 with the extra keys `actor_id` and `approved` |
| 172 | 176 | S | 422 to 400; `model.calls == []` stays |
| 173 | 177-178 | T, S | no forged input in the form, to code `invalid_request` and no `admin` in the reply |
| 174 to 175 | 179-180 | R | form POST to CC2 |
| 176 | 181 | S | 303 to 200 |
| 177 to 178 | 182-185 | R | redirect and page read to CC3 and CR3; a new check that CC3 gives `prepared` |
| 179 to 180 | 186-187 | T | escaped text in the page to the exact list of finding values; the date to `captured_at` (flag 1) |
| 181 | 188 | T | the manifest heading to `query_result_id` (flag 3); the model version is now an exact comparison |
| 182 | 189 | T | page notes to the exact `answer_basis` and `operation_id` (flag 3) |
| 183 to 185 | 190-194 | R, T | the read after a restart: page to CR3 (flag 1) |
| 187 to 189 | 196-198 | R, T | `withheld` in the page to the exact `withheld_reason` and no findings |

`tests/test_assistant_enrichment.py`

| Base lines | New lines | Class | Change |
| --- | --- | --- | --- |
| 71, 74 | 71, 74 | R | answer page to CR4 |
| 75 | 75 | T | the text `Propose bounded enrichment` to the status `empty` and the AR3 gap (flag 4) |
| none | 106-110 | O | comment, imports, an in-process client with conversation settings (flag 6) |
| 106 to 107 | 111-113 | R, T | journey link in the page to the exact AR3 journey list; `No usable selected finding.` to `findings == []` (flag 5) |
| none | 114 | O | new check, with line 115: the form is gone |
| 108 to 110 | 115-119 | R | form POST to CC1, CC2 and CC3 |
| 111 | 120 | S | 303 to 200 and the state `unavailable` |
| 114 | 123 | R, T | `model_route_unavailable` in the page to the exact answer `reason` |

`tests/test_operator_commands.py` and `tests/test_pilot_configuration.py` (the same change in both)

| Base lines | New lines | Class | Change |
| --- | --- | --- | --- |
| none | 382 / 142 | O | a `conversations` section in the test configuration |
| none | 416-419 / 167-171 | O | comment, import, the `migrate` command and its exit code check |
| none | 420-421 / 172-173 | O | new check: the form is gone |
| 415 to 418 / 166 to 169 | 422, 424-426, 428-429 / 174, 176-178, 180-181 | R | form POST to CC1, CC2 and CC3 |
| 419 / 170 | 423, 427, 430 / 175, 179, 182 | S | one 303 to three 200 |
| 420 / 171 | 431 / 183 | R | redirect page to CR3 |
| 421 / 172 | 432 / 184 | T | two texts in the page to the exact list of finding values and the exact `model_version` (stronger) |

`tests/test_pilot_retrieval.py`

| Base lines | New lines | Class | Change |
| --- | --- | --- | --- |
| 297 | 297-300 | O | imports, comment, an app with conversation settings |
| none | 302 | O | new check: the mount of the conversation screen |
| 299 to 301 | 303-306 | R | form POST with a blank `text` filter to CC1 and CC2. No blank filter exists now; S15 dropped the filter |
| 302 | 307 | S | 303 to 200, on CC3 |
| 303 | 308 | R | redirect page to CR3 |
| 304 | 309 | T | one word in the page to the exact `input` |
| 305 | 310 | T | text in the page to the exact `scope_compiler` |

### Probe routes

| File | Lines | Class | Change |
| --- | --- | --- | --- |
| `tests/test_review.py` | 274-277 | R | the probe form `/knowledge/questions` (field `question`) to `/knowledge/search` (field `text`). Each assertion and the 5 cases stay |
| `tests/test_decisions_retirement.py` | 90 | R | the foreign Origin probe goes to the kept route `POST /proposals`. The 403 assertion stays |
| `tests/client/http-integration.mjs` | 20, 25, 27, 37 | R, T | the sample page to `/knowledge/search`; its controls `question` and `text` to `text` and `platforms`. Each other assertion stays |

The contract Risk flags name `/proposals/new` for the first and the third file. The tests use `/knowledge/search`, as the ticket says.

### Counts, sets and the document row

| File | Lines | Class | Change |
| --- | --- | --- | --- |
| `tests/test_graph_pages.py` | 1265, 1833 | C | table count in the document text and in the SQL |
| `tests/test_decisions_commands.py` | 401-404 | C | the new set `S15_ROUTES` with 10 routes |
| `tests/test_decisions_commands.py` | 410-411, now 414-415 | C | the count and the union include `S15_ROUTES` |
| `tests/test_task_reads_http.py` | 485, 487-488 | C | caller count and the path set |
| `tests/test_decisions_docs.py` | 145 | T | the S15 row of the document |

### Stub document

| File | Lines | Class | Change |
| --- | --- | --- | --- |
| `tests/client/dom.mjs` | 50-56 | O | additions only: document events and `visibilityState` |

## Expected results that changed

| Place | Old value | New value |
| --- | --- | --- |
| `test_graph_pages.py` 1265 and 1833 | 93 tables | 97 tables |
| `test_decisions_commands.py` 414-415 | routes of S10 to S14 | the same routes and the 10 S15 routes |
| `test_task_reads_http.py` 485-488 | 5 callers in 5 files | 6 callers in 6 files (`smi_review/conversation_reads.py` added) |
| `test_decisions_docs.py` 145 | the S15 row has no `Installed` | the S15 row starts with `Installed in S15.` |
| `test_assistant.py` 176 | 422 | 400 |
| `test_assistant.py` 181, `test_assistant_enrichment.py` 120, `test_pilot_retrieval.py` 307 | 303 | 200 |
| `test_operator_commands.py` 423, 427, 430 and `test_pilot_configuration.py` 175, 179, 182 | 303 (one POST) | 200 (three POSTs) |
| `test_assistant.py` 198 | `withheld` in the page | `answer_source_withdrawn` and no findings |

## Base assertions removed, weakened or made empty

1. **Markup in a finding value (weaker).** `test_assistant.py`, base 179, 180 and 185. The base test proved that a source value with `<script>` was escaped on the answer page. The new lines 186 and 194 check only the raw value in JSON.
   - I found no S15 test that shows a finding value with markup on the conversation screen.
   - A static S15 test (`conversations.test.mjs`, "the screen uses no browser storage, markup API or JSON text") checks that the client source has no `innerHTML`, `insertAdjacentHTML` or `outerHTML`. Thus a defect is not probable, but no test proves the shown result.
   - S14 closed an equal gap with a new Node test.
2. **Notes of the question form (removed).** `test_assistant.py`, base 165 to 168: `extractive`, `no enrichment approval`, `5,000 combined metadata and candidate inspections`, `20 members`, `100 exact facts`, and the absence of `100 recent publications`. The page is retired. The budget note has a drop decision in the E53 parity test and is known issue S15-P2.
3. **Notes of the answer page (weaker).** `test_assistant.py`, base 181 and 182. `Actual support manifest`, `No external search` and `Costs` became checks that `query_result_id` and `operation_id` have a value, with the exact `answer_basis`. The E54 parity test compares both IDs and `limits` with the owner read. No edited line checks the external search note.
4. **Enrichment link (weaker in this test).** `test_assistant_enrichment.py`, base 75. The base line checked the text of the follow-up action. The new line checks the gap, and line 77 already has that same check. `conversations.test.mjs` line 477 checks the link address.
5. **Empty answer (almost empty assertion).** `test_assistant_enrichment.py` 111, `findings == []`. The projection always gives `[]` for an answer with the status `empty`, so this line cannot find much. The text `No usable selected finding.` has no equal text on the new screen; the screen shows the status and an empty list. The known issue S15-P2 does not name this text.
6. **No loopback server for the last part (weaker).** `test_assistant_enrichment.py` 109 to 123. The later question ran through the HTTP server before. Now it uses the in-process client `Api`. Other S15 tests run the same commands through HTTP, for example `test_assistant.py` 172 to 184.

All the other changed assertions are equal to the base or stronger. The message of commit `8e233461` says "No owner assertion is removed". That is correct for the owner facts, but flags 1 to 6 show that page assertions are removed or weaker.

**Recommendation.** Add one Node test for flag 1 in `tests/client/conversations.test.mjs`, in a new ticket. That file is new in S15 and the manifest does not cover it, so the approval stays valid. S15-Q10 says that no assertion may become weaker, so the coordinator must decide about flags 2 to 6. A change of a covered test file makes a new manifest necessary.

## Approval commit

- Parent: `c23a5be566e8acbd19c201d396ae8f1c873214b0`. The only difference is the new file `tools/check_approvals.json` (mode `100644`).
- I made it with plumbing and a temporary index: `read-tree`, `hash-object`, `update-index`, `write-tree`, `commit-tree`, `update-ref` (create only). The branch of the worktree did not change.
- Schema: `schema_version` 1, ticket `S15`, the full base SHA, 20 paths, no wildcard.
- The blob in the commit is byte-identical to the built file and has the SHA-256 above.

## Exact JSON object for `approvals`

Target: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json`. The existing entries stay. Only the owner decides. This ticket did not install it.

```json
{"approval_commit": "bb2235eb7d923c4bf3dce520076189ae25e5fc27", "manifest_sha256": "03e7199c7a66cffe906bdc98139965e321e7b512f1f5068c332c9b1b41985f5d", "decision_id": "S15-signoff-2026-12-17"}
```

## Synthetic verification

`synthetic_verify.sh` clones the repository into the scratchpad. It stops if the common directory of the clone is the real one. It writes `h1-trust/context.json` only in the clone and then deletes the clone.

| Case | Synthetic context | Exit | Diagnostics |
| --- | --- | --- | --- |
| 1 | absent | 1 | 55 |
| 2 | the entry above | 0 | 0 |
| 3 | the same entry, with its `decision_id` in `revoked` | 1 | 55 |

Output of the run:

```text
synthetic git-common-dir: <scratchpad>/s15sp/synth/.git
== case 1: synthetic context absent (no S15 approval)
ls: <scratchpad>/s15sp/synth/.git/h1-trust: No such file or directory
comparison base=0c17ac1c4cef7995c941dc4943cdbb42b757868c head=c23a5be566e8acbd19c201d396ae8f1c873214b0
diagnostics: 55
  32 ASSERTION_CHANGE
   7 PROTECTED_CHANGE
  16 TEST_CHANGE
exit=1
== case 2: synthetic context with the S15 approval
{"schema_version": 1, "approvals": [{"approval_commit": "bb2235eb7d923c4bf3dce520076189ae25e5fc27", "manifest_sha256": "03e7199c7a66cffe906bdc98139965e321e7b512f1f5068c332c9b1b41985f5d", "decision_id": "S15-signoff-2026-12-17"}], "revoked": []}
comparison base=0c17ac1c4cef7995c941dc4943cdbb42b757868c head=c23a5be566e8acbd19c201d396ae8f1c873214b0
diagnostics: 0
exit=0
== case 3: synthetic context with the S15 decision_id revoked
{"schema_version": 1, "approvals": [{"approval_commit": "bb2235eb7d923c4bf3dce520076189ae25e5fc27", "manifest_sha256": "03e7199c7a66cffe906bdc98139965e321e7b512f1f5068c332c9b1b41985f5d", "decision_id": "S15-signoff-2026-12-17"}], "revoked": ["S15-signoff-2026-12-17"]}
comparison base=0c17ac1c4cef7995c941dc4943cdbb42b757868c head=c23a5be566e8acbd19c201d396ae8f1c873214b0
diagnostics: 55
  32 ASSERTION_CHANGE
   7 PROTECTED_CHANGE
  16 TEST_CHANGE
exit=1
```

In cases 1 and 3 the guard reports the 7 `PROTECTED_CHANGE` paths that the manifest covers.

## Evidence

`S15-signoff-prep-evidence/` has `build_manifest.py`, `synthetic_verify.sh`, `guard-head.log`, `check_approvals.json` and `synthetic-verification.log`. The two scripts are the S14 scripts with the S15 values. `build_manifest.py` now accepts only the three expected rules.

## Limits

- I did not open, create or write the real `h1-trust` directory.
- I did not run `check_record.py`, a test suite or a holdout test, and I did not push.
- Lessons applied: IMPLEM-002 (old and new result of each replaced assertion), IMPLEM-007 (each command ran for real), IMPLEM-017 (each changed line has a class), IMPLEM-022 (a check that cannot fail is a flag).
