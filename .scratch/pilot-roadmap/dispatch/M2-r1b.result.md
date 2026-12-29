QUESTION
head: f6994acb566cff764eca17e365af5f9c4df80792
base: b2beb1b22880b5750b5e3f74287bfe45e8859b11

## Question
The contract form of the edit of `tools/docs_freshness_allowlist.toml` cannot pass E63. Which edit do you approve?

M2-C4 and the contract approve one changed item (`OPENAI_API_KEY` becomes `LLM_API_KEY`) and two new items (`LLM_MODEL`, `LLM_ENDPOINT`).
`tools/docs_freshness.py` refuses an item that it does not need. It reads the Python files of `tests/` that are not `test_*.py`.
`tests/m2_support.py` (part A, lines 194, 212, 217, 218, 267) contains the three names. Thus the names resolve, and the three items are unused.

Measured in a clone of the head:

| Allowlist | Result of `tools/docs_freshness.py` |
| --- | --- |
| Head, no edit | Fails: the item `OPENAI_API_KEY` is unused |
| Contract form | Fails: the items `LLM_API_KEY`, `LLM_MODEL` and `LLM_ENDPOINT` are unused |
| Old item removed, no new item | Passes |
| Contract form, and the names in `tests/m2_support.py` not literal | Fails only for `LLM_MODEL` in `docs/local-review.md:1366` |

Options:
- (a) Recommended. Remove the item `OPENAI_API_KEY` of `docs/user-guide.md` and add no item. The change is 7 deleted lines. It needs your approval, because M2-C4 does not name a removal. If an acceptance test expects the three items of the contract, that test must change too.
- (b) Keep the contract form. Then I also need approval to edit `tests/m2_support.py` (it exists at the ticket base): five lines, so that the names are not literal. I also change the example in `docs/local-review.md:1366`. I did not test this last step.

## State
- I made edit (a) in the worktree before I saw that M2-C4 does not cover it. I did not commit it. The file is restored, and the worktree is clean.
- Commits: 4 on the base (readiness; client texts; documents with T1; tests of the browser reads).
- At this head, `tools/docs_freshness.py` and `tools/check_docs.py` fail for the one unused item. The tests that run them on the real tree fail too (E63).
- Document tests: 669 passed, with edit (a) in the worktree.
- New tests: `test_m2_client_reads` 5 passed. Before the document work, `test_m2_readiness` and `test_m2_configuration` 179 passed.
- Static stages against the base, also with edit (a): lint, types, imports and documents passed. The guard names three files: `src/smi_review/configuration/AGENTS.md`, `tests/test_s22_docs.py` (T1) and the allowlist.
- Not finished: the installed suites (19 groups, no group has a result yet) and the Node files (18 of 50 passed, 0 failed so far). The two runs continue in the background. The worktree changed during the Python run when I restored the allowlist. I will run the document checks again after your answer.
- Not done: part B of the report .scratch/pilot-roadmap/implementor/M2-r1-report.md.

Files modified since the base:
- docs/architecture.md
- docs/costs.md
- docs/development.md
- docs/local-review.md
- docs/source-integrations.md
- docs/user-guide.md
- src/smi_review/configuration/AGENTS.md
- src/smi_review/configuration/credentials.py
- src/smi_review/configuration/readiness.py
- src/smi_review/static/client/catalogs.mjs
- src/smi_review/static/client/monitoring-display.mjs
- tests/client/m2-model.test.mjs
- tests/test_m2_client_reads.py
- tests/test_m2_documents.py
- tests/test_m2_readiness.py
- tests/test_s22_docs.py
