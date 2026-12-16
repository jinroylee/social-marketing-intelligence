# S15 sign-off preparation report, part 2

## Result

New S15 tests now carry each lost check that has an equal fact on the new screen. No product code and no existing test file changed. The new tests found no product defect. The approval commit has the new head as its parent, and its manifest is byte-identical to the earlier one.

| Item | Value |
| --- | --- |
| Final code head | `dfe3e37c9592e251eed7736f9216d5e62bd9635d` |
| Commit of the new tests | `dfe3e37c` (`test(S15): facts of the retired pages that the edited tests no longer check`) |
| Approval branch (local, not pushed) | `approval/S15-signoff-2026-12-17` |
| Approval commit | `3f4a4f9164c90719286a321470a7245e929a4ccd` (it replaces `bb2235eb` on the branch) |
| Manifest SHA-256 | `03e7199c7a66cffe906bdc98139965e321e7b512f1f5068c332c9b1b41985f5d` |

## New tests by flag

The flags are in `S15-signoff-prep-report.md`. Neither test file exists at the ticket base. Node tests are in `tests/client/conversations.test.mjs`. Python tests are in the new file `tests/test_conversation_http.py`, and each one uses the HTTP server.

| Flag | New test | What it checks |
| --- | --- | --- |
| 1 | Node: "a finding name, a finding value and a question that hold markup show as text…" | EN and KO, in the inline sources, the turn inspector and the standalone answer, also after a language change: the exact text, and no `IMG` or `SCRIPT` element. It also covers an earlier question in the context and the question in the conversation list |
| 1 | Python: `test_markup_in_a_finding_and_a_question_is_returned_unchanged_as_json` | CR1 to CR4 return the raw strings. The reply type is `application/json` with `nosniff` |
| 3 | Node: "the three answer views show the external search limit, the cost link and the saved search link…" | the visible texts and the link addresses, EN and KO |
| 3 | Python: `test_the_cost_page_the_saved_search_and_the_limits_of_an_answer_open_through_the_server` | a real answer has the limit code, and its saved search page and cost page open |
| 4 | Node: "the enrichment action of an answer with a gap has its visible text…" | the visible text and the address, inline and on the standalone answer, EN and KO |
| 5 | Node: "an answer without a finding says so in visible text in the three answer views" | four visible lines, EN and KO |
| 5, 6 | Python: `test_the_enrichment_steps_of_a_turn_run_through_the_server_before_and_after_a_restart` | the values of a real empty answer, and all the enrichment steps through the server |

The element stub of the Node tests refuses `innerHTML`. Only in the markup test, a setter makes elements from tags, as a browser does. A control in that test proves that the setter makes `IMG` and `SCRIPT`. It is not a real browser.

The enrichment test keeps the owner outcomes of the old test: the gap `missing_published_information`; 400 for a forged approval and for an approval that is not confirmed; no proposal or task after them; a `duplicate` receipt for the same approval; one `queued` task; `usable_update` after the worker; the inbox page 200; the saved journey on the old answer and no finding there; `model_route_unavailable` for the later question. The question now comes from a conversation, so the status codes are the ones of the K1 routes (200, not 303).

## Mutation proof

Each mutation changed one product file for one run. I then restored the file, and `git status` showed only the new tests. Before the mutations all new tests passed.

| Mutation | Test that failed |
| --- | --- |
| N1, `conversations.mjs` `text()` writes `innerHTML` | markup: `Finding name: alert(1)name` (inline) |
| N2, `workspace.mjs` `text()` writes `innerHTML` | markup: the same text (inspector) |
| N3 and N4, the language change of each file writes `innerHTML` | markup: after a language change (inline; inspector) |
| N11, `text()` keeps the text and adds an element | markup: six `IMG` elements, none expected |
| N5, the cost link has another text; N6, the limit has another text; N7, the saved search link is gone | limit and links |
| N8, the enrichment link has another text | enrichment action |
| N9, the empty status has another text; N10, no finding count line; N12, no reason line | answer without a finding |
| P1, the label is escaped; P2, the value is escaped; P3, the question of CR4 is escaped | markup in JSON |
| P4, the server does not route `POST /conversation-turns/` to the API | all three Python tests |
| P5, the limit code is gone; P6, the manifest heading is gone | cost page, saved search and limits |
| P7, a blocked answer has no reason | enrichment steps |

In N1 and N2 the other new Node tests fail also, because the stub refuses `innerHTML`.

P4 shows the gap of flag 6: the edited base test `test_http_gap_review_approval_status_completion_and_later_ask_survive_restart` passed with this mutation, and the new test failed.

Runs of P1 to P7: `implementor-20261217050618-52601`, `-050630-52703`, `-050641-52788`, `-050653-52917`, `-050701-53017`, `-050713-53106`, `-050725-53190`.

## Facts of flags 3, 4 and 5 on the new screen

| Flag | Old words | Equal fact on the new screen |
| --- | --- | --- |
| 3 | `Actual support manifest` | yes: the link "Open the saved knowledge search of this answer". Its page has this heading. The answer also shows the input support IDs |
| 3 | `No external search` | yes: the limit "No external search or enrichment" |
| 3 | `Costs` | yes: the link "Costs of this answer" |
| 4 | `Propose bounded enrichment` | yes: the link "Propose bounded enrichment for this answer" |
| 5 | `No usable selected finding.` | yes, in other words: "Status: No permitted published facts", "Reason: No permitted published facts match the question.", "Limitation: Information is missing" and "Finding count: 0" |

**Correction.** My first report said for flag 5 that the old text has no equal text. That was wrong. The sentence itself is gone, but the four lines above give the same fact.

## Dropped facts (for the sign-off pack)

| Flag | Exact words of the old assertion | Record |
| --- | --- | --- |
| 2 | `'extractive' in page and 'no enrichment approval' in page` | E53 gives the intro a place in other words ("A model selected these exact published findings. This is not a verified or full answer."). The exact words are gone. S15-P2 does not name them |
| 2 | `'5,000 combined metadata and candidate inspections' in page` | E53, budget note: dropped; S15-P2 |
| 2 | `'20 members' in page and '100 exact facts' in page` | E53, budget note: dropped; S15-P2 |
| 2 | `'100 recent publications' not in page` | a check that an older wrong text is absent. Its page is gone, so it has no equal |

Flags 3, 4 and 5 have no dropped fact in their assertions. One more point, which no old assertion checked: the old footer said "No external search, tools, acquisition approval or task submission is authorized by this answer." The new screen says "A question gives no approval, scope, task or spending authority." The word "tools" has no place on the new screen (E54, no-authority footer).

## Approval commit

- Parent: `dfe3e37c9592e251eed7736f9216d5e62bd9635d`. The only difference is the new file `tools/check_approvals.json`.
- The manifest is byte-identical to the one of `bb2235eb`. The hashes of all 20 covered files are unchanged at the new head.
- The guard lines at the new head are identical to the lines at `c23a5be5`.

The exact object for `approvals` in `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json` (the existing entries stay; not installed):

```json
{"approval_commit": "3f4a4f9164c90719286a321470a7245e929a4ccd", "manifest_sha256": "03e7199c7a66cffe906bdc98139965e321e7b512f1f5068c332c9b1b41985f5d", "decision_id": "S15-signoff-2026-12-17"}
```

This object replaces the one in `S15-signoff-prep-report.md`. Do not install the old one.

Synthetic verification, in a clone in the scratchpad with its own trust context. The log is `S15-signoff-prep2-evidence/synthetic-verification.log`.

| Case | Exit | Diagnostics |
| --- | --- | --- |
| No approval | 1 | 55 |
| The object above | 0 | 0 |
| The same object, with its `decision_id` revoked | 1 | 55 |

I did not open, create or write the real trust store.

## Checks at the final code head

- ruff `src tests tools`: passed. mypy `tests/test_conversation_http.py`: no issues. lint-imports: 11 kept, 0 broken. `tools/check_docs.py`: passed. `tools/check_client.mjs`: 1,373 keys, 564 references.
- Recorder `--label S15-signoff`, run `implementor-20261217051042-54668`: exit 1, `CHECK_FAILED` at the guard, record valid, stages node and python `not_run`. 55 diagnostics: 7 `PROTECTED_CHANGE`, 16 `TEST_CHANGE`, 32 `ASSERTION_CHANGE`. The log is identical to the S15-pfix log.
  Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/dfe3e37c9592-1797451845134677000-03b0e523e0a744a5b0af22136c90422a.json`.
- Node stage: 246 tests, 246 passed, 0 failed.
- Full serial managed pytest: 6,601 passed, 0 failed, 1 warning in 6,688.33 s (1:51:28), exit 0. Run `implementor-20261217051136-55490`, source `dfe3e37c`. The earlier full run had 6,598 tests; the 3 more are the new Python tests.
- No real browser was run.
- Lessons applied: IMPLEM-007, 011 (each render site and write path), 017, 022.
