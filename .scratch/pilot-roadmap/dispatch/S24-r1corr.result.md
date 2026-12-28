DONE
implementor2, worktree /Users/makinarocks/smi-b, branch integration/pilot-roadmap-b. Head 1b2ef862 (report and summary); code head 18f63e19. Start 60598d0d. Clean; not pushed; coord not merged (the ticket says "do not merge coord").

Findings:
- C1: d5a7b3a2 test, f9ec0c9f fix. In shift/store.py `_read`, judgment damage of a pair gives `withheld` for each stored outcome; the outcome key keeps its value; MR10 follows. Siblings checked: MR8, MR10, IR1/IR2, inbox, newest_for_windows and page all read through `_read`, so one fix covers them.
- C2: cb2532ca test, 1bc91e3b fix. In `_candidate`, per S24-D8, a known version with a readable definition and a document that is not its pinned document is a candidate and gives `assessment_not_usable`. The intact other version or definition and `v9` keep `not_assessed`; the older usable candidate still wins (E65/E84/E140/E141 pass).
- C3: 85394288 test, 9dcd538e fix. In `page()`, the position, cursor compare and order use one key, NULL → '-Infinity' (`_POSITION` form). MR7 gives 200 and each row once. There is no other S24 paging instance. The pre-existing class in the older owners stays unchanged and is listed in the report (alerts:390, engagement:357, semantic:301, context:232, promotion:139, recent/snapshot:23).
- C4+C5 class: eb9cf7e5 test (includes T23), 18f63e19 docs. 5 instances: history/AGENTS.md:15 sentence removed; smi_review/AGENTS.md:64, client/AGENTS.md:35 and the monitoring.mjs:401 comment now say "M2 has no engagement method"; ADR 0021 has an append-only amendment naming three methods and ADR 0029. T23 in tests/test_s22_docs.py: ADR 0021 leaves the strict pin and must equal the S22 base without the amendment, which occurs once. The other 3 pinned files stay strict. Line 5 of ADR 0021 stays, because S24-D8 says append-only.
- Existing-test edits: only T23. QUESTIONs: none.

Checks (DB through the H2_IMPLEMENTOR2_DB wrapper):
- tests/test_s24_*.py: 697 passed. Docs set (test_s2*_docs.py + test_conversation_docs.py): 108 passed.
- tests/test_s27_*.py + tests/test_*client*.py + tests/test_s22_docs.py: 619 passed.
- ruff passed; mypy on shift/store.py: no issues; check_docs passed; check_client 4668 keys / 1731 references.
- Node suite (all tests/client/*.test.mjs): 1046 of 1046 pass.
- Recorder S24-r1corr: /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/18f63e197b35-1798406317313808000-5264377b116e4e7abd5bbd2d167c5ad2.json, exit 1, stops at the guard. Lines: 8 PROTECTED_CHANGE, 53 TEST_CHANGE, 29 ASSERTION_CHANGE (the same S24 entries as the b34af4d7 record; nothing else).

Report: /Users/makinarocks/smi-b/.scratch/pilot-roadmap/implementor/S24-r1corr-report.md. Summary: /Users/makinarocks/smi-b/.scratch/pilot-roadmap/reviews/S24-r1corr-summary.md.
Files modified: src/smi_monitoring/semantic/shift/store.py, src/smi_monitoring/history/AGENTS.md, src/smi_review/AGENTS.md, src/smi_review/static/client/AGENTS.md, src/smi_review/static/client/monitoring.mjs (comment), docs/adr/0021-pinned-local-alert-context.md, tests/test_s22_docs.py (T23), tests/test_s24_reads.py, tests/test_s24_app.py, tests/test_s24_docs.py.
