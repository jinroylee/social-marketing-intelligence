# S30 post-review defect (reviews/S30-r1fix/)

Not a review finding: the full test run of the sign-off prep ticket found it after the focused check of round 1. No finding of this list has an Answerer rule; the coordinator decided under the owner's delegation (S30-D1, reviews/S30-constraints.md, option A of the question).

| ID | Severity | Item |
|---|---|---|
| F1 | MAJOR (a test of the base fails; no data defect) | The ordered lock of E179 in `KnowledgeQueries.read` calls `validity` for every caller. `tests/test_graph_pages.py::test_e25_frontier_comes_from_both_owner_validity_reads` sees 3 calls, expected 1. Correction: the lock is taken only when the caller asks; LR3, LR5 and LC2 ask; all other callers keep the base behaviour. |
