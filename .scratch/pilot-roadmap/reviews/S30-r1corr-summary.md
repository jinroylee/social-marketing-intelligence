# S30 correction round 1 summary

Start `cb3c0b9a`. Correction head `17962545` on integration/pilot-roadmap.

## Files

- `src/smi_campaigns/planning/store.py`, `src/smi_ingestion/stored_json.py`, `src/smi_knowledge/queries/store.py`, `src/smi_review/quality/store.py`.
- `src/smi_review/static/client/learning.mjs`, `src/smi_review/static/client/learning-display.mjs`.
- `src/smi_campaigns/planning/AGENTS.md`, `src/smi_review/quality/AGENTS.md`, `src/smi_review/static/client/AGENTS.md` (protected).
- `docs/planning.md`, `docs/evaluation.md`, `docs/local-review.md`, `docs/user-guide.md`, `docs/adr/0027-p1-packet-preview-without-browser-review-records.md`.
- `contracts/S30-contract.md`: tolerant fetch rule, lock order, PO2, AC17, the list of new test files, E24, E33, E86, E87 and E179.
- Tests: `tests/s30_support.py`, `tests/test_s30_{commands,docs,gate,governed,owners,reads}.py`, `tests/client/learning*.test.mjs`, `learning-form-check.mjs`, `learning-render.mjs`, `learning-screen-check.mjs`.

## Behaviour

- **E179.** A read of a saved query over several publications locks its claims in ID order.
- **C1.** The screen shows an LR1 read only when the form reducer applied it.
- **C2.** After a receipt, the first page is read again also when an older read of that page is pending.
- **C3.** A stored time that is not finite, or whose year is not 1 to 9999, is the unreadable value in LR2 to LR5 and in the CLI `read`.
- **C4.** A stored review body without the shape of `records.validate` is the unreadable value. Each attribution key is checked alone.
- **C5.** The form checker sends `planning_reference_mismatch` to a note command.
- **C6.** An ID or text leaf shows only a string. Another value shows the unreadable text.
- **C7.** Each refusal of a stored catalog document gives `planning_state_unreadable`, and LC1 gives 409 `learning_state_unreadable`.
- **C8.** The documents name the four texts that the preview cuts.
- **C9.** The documents state the recovery from a version conflict with a discard.

## Tests

- Python: 755 passed (all S30 files, the existing test files of the contract and the files of the changed owners).
- Node: 853 passed, 0 failed, 0 skipped.
- S30 form checker: 459,482 states to depth 8, exhausted, no broken rule, 32 mutations and one more defect found.
- S30 screen checker: 2,213 runs to depth 4, no broken rule, 3 mutations found.
- ruff, mypy, import contracts, client catalog and documentation checks pass.
- `tools/check.py --static` stops at the guard with exit 1.
- Full pytest did not run.
