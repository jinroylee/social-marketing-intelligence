# S20 known issues (accepted MINOR findings that stay open; closed 2026-12-25)

Source: round 2 of the review (reviews/S20-r2/candidates.md, claude-votes.md, validator-vote.md). Round 1 corrected every accepted finding. Round 2 and 3 correct only MAJOR and BLOCKER findings.

- **S20-R2-C3 (MINOR, doc drift).** Contract AC16 still says "the 54 reasons" (carried round 1 item C12, partial). The code, catalogs and tests use 53.
- **S20-R2-C4 (MINOR).** With the polling tables missing, MR2 shows the `monitoring_state_unreadable` blocker and MC2 answers 503 with reason null. The contract does not settle the value; two options need an Answerer decision first (reviews/S20-r2/validator-vote.md, C4).
- **S20-R2-C5 (MINOR, pre-existing pattern).** MC2 activation replay decodes an unused damaged configuration before the duplicate lookup (reviews/S20-r2/validator-vote.md, C5).
- **S20-R2-C7 (MINOR, registry drift).** Registry literals that the "one spelling" rule forbids; the new registries are documented as covered but no check enforces them (reviews/S20-r2/validator-vote.md, C7, part 1).
- **Round 1 residual (decided).** The three S19 test docstrings were corrected (docstrings only).
- **Environment.** On Python 3.14.9, 7 old tests fail (tests/test_graph_pages.py x2, tests/test_task_status.py x4, tests/test_role_worktrees_round3.py x1); they are not S20 (implementor/S18-interpreter-evidence.md).
- **Not run.** No real browser; the S25 human checklist stays open.
