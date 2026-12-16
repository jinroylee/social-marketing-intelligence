# S15 parity correction summary (neutral)

Ticket: S15-pfix. Finding: `.scratch/pilot-roadmap/reviews/S15-p1/accepted.md` (P1). Report: `.scratch/pilot-roadmap/implementor/S15-pfix-report.md`. Start `5f106453`; final code head `c8031a10`.

## What changed

- **P1, server (`conversation_reads.py`).** Each finding of CR3 and CR4 has the new key `label`: the assertion `field`, the interpretation `predicate` or the metric `definition` of `finding['detail']`. The 2,000 code point text cut and the reply budget apply to it. A missing label, or a label that is not a text, is the unreadable value.
- **P1, client (`catalogs.mjs`).** The finding schema of the answer projection has `label` as its first field. The new catalog key is `conversation.field.label` ("Finding name"; KO "발견 사항 이름"). The label text shows as stored.
- **Contract and document.** The projection definition, AC15 and E54 of the S15 contract, and the projection text of `docs/local-review.md`.
- **Tests (S15 test files only).** Two new tests and one new assertion in `tests/test_conversation_parity.py`; one new test in `tests/client/conversations.test.mjs`; the label in `tests/test_conversation_reply_budget.py` and `tests/client/conversation-values.mjs`; one helper in `tests/conversation_support.py`.
- P2 to P5, the known issues, the owner read, the result page and S14 AR5 have no change.

## Checks

- ruff `src tests tools`, mypy `conversation_reads.py`, lint-imports (11 kept), `tools/check_docs.py`, `node tools/check_client.mjs`: passed.
- Node at `c8031a10`: 242 tests, 242 passed.
- Full serial managed pytest at `c8031a10` (run `implementor-20261217002445-7122`): 6,598 passed, 0 failed.
- Recorder `S15-pfix` at `c8031a10` (run `implementor-20261217002421-6534`): exit 1, `CHECK_FAILED`; 7 `PROTECTED_CHANGE`, 16 `TEST_CHANGE`, 32 `ASSERTION_CHANGE`; the same 55 diagnostics as the S15-r4fix record log.
