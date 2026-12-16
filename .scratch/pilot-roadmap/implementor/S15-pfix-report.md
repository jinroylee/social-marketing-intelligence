# S15 parity correction report

Ticket: S15-pfix. Finding: `.scratch/pilot-roadmap/reviews/S15-p1/accepted.md` (P1). Start `5f106453` (fast-forward). Final code head `c8031a10`.

Only P1 is fixed. P2 to P5 and the known issues have no change. The owner read, the selection, the result page and S14 AR5 have no change.

## Commits

| Commit | Content |
| --- | --- |
| `c4ff58c5` | Failing tests for P1 |
| `c8031a10` | The fix, the contract rows and the document |

## Cause and fix

`conversation_reads.py` cut each governed finding to a key list that had no name for the value. The display schema used the same list, so no view could show a name.

- Each finding of CR3 and CR4 now has the key `label`. It is the text of `finding['detail']` from the owner read: `field` for an assertion, `predicate` for an interpretation, `definition` for a metric.
- The label exists only in the governed read. A withdrawal removes it with the findings.
- The 2,000 code point text cut and the reply budget apply to it.
- A missing label, or a label that is not a text, reads as the unreadable value.
- The views show it first in each finding, as "Finding name" (KO: "발견 사항 이름"). The label text is the stored text in both languages, as on the retired page.

## Failing, then passing

| Step | Command | Result |
| --- | --- | --- |
| `c4ff58c5` | Managed pytest on the parity, display and reply budget files (run `implementor-20261217001807-4801`) | 10 passed, 4 failed |
| `c4ff58c5` | `node --test tests/client/*.test.mjs` | 242 tests, 241 passed, 1 failed |
| `c8031a10` | Managed pytest on all `test_conversation*.py`, research display, reads and reply budget, and assistant files (run `implementor-20261217001956-5320`) | 200 passed |
| `c8031a10` | `node --test tests/client/*.test.mjs` | 242 tests, 242 passed |

The failures before the fix:

- `test_e54_each_fact_of_the_retired_answer_page_is_in_the_k1_reads`
- `test_e54_each_finding_has_the_label_of_the_owner_read_in_both_answer_views`
- `test_e54_two_fields_with_one_value_have_different_labels`
- `test_e61_every_client_stub_has_the_keys_of_the_real_body`
- Node: `E54: each finding shows its label in the inline sources, the turn inspector and the standalone answer, in EN and KO` (the label was `undefined`; `Finding name: brand_claim` was expected)

## Instances

| Finding kind | Label | CR3, inline sources | CR3, turn inspector | CR4, standalone answer |
| --- | --- | --- | --- | --- |
| Metric | `definition` | fixed | fixed | fixed |
| Assertion | `field` | fixed | fixed | fixed |
| Interpretation | `predicate` | fixed | fixed | fixed |

The Python test uses one observation with four metrics, three assertions and one interpretation. It compares each label with the owner read and with the EN and KO display texts of CR3 and CR4. The client test covers the three views. A second Python test has `display_name` and `brand_claim` with the same value "Aster", the second reproduction of the Validator.

## Class checks

- `renderAnswer` is the only function that shows a finding of a conversation answer. The three views use it.
- The `scope_review` inspector shows S14 AR5 findings. They still have no label. The finding puts AR5 outside this ticket.
- Four temporary mutations, each restored: the metric label from another key, the interpretation label from another key, the client schema without the label, and the label outside the text cut. Each made a new test fail.

## Documents

- Changed: the projection definition, AC15 and E54 of the contract, and `docs/local-review.md`.
- Not changed: `docs/knowledge.md` and the AGENTS.md files. They do not list the finding keys.
- No test from before S15 pins the finding key set. All test edits are in S15 files.

## Checks

- ruff `src tests tools`: passed. mypy `conversation_reads.py`: no issues. lint-imports: 11 kept, 0 broken. `tools/check_docs.py`: passed. `tools/check_client.mjs`: 1,373 keys, 564 references.
- Node stage at `c8031a10`: 242 tests, 242 passed, 0 failed.
- Full serial managed pytest at `c8031a10`, run `implementor-20261217002445-7122`: 6,598 passed, 0 failed, 1 warning, in 1:52:39.
- Recorder: `--base 0c17ac1c4cef7995c941dc4943cdbb42b757868c --label S15-pfix` at `c8031a10`, run `implementor-20261217002421-6534`: exit 1, `CHECK_FAILED`; 7 `PROTECTED_CHANGE`, 16 `TEST_CHANGE`, 32 `ASSERTION_CHANGE`. The log is identical to the S15-r4fix log (55 diagnostics).
- The intermittent failure of the S15-r4fix run (`tests/test_workspace_http.py::test_real_modules_show_and_then_remove_revoked_support`) did not occur in this run. Its cause is still not known.
- No real browser was run.
- Lessons applied: IMPLEM-001, 011, 014, 017, 020, 022.
