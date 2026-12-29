DONE

head: 1e73ed6ae7a0c72e9840ea1e0cdf889a1d9d9ba7 (integration/pilot-roadmap-b, one chore(scratch) commit on d5cf0e3d, not pushed)
outcome: The L1 contract and the plan notes are ready for the plan gate. No product code, test or tool changed. No SPEC CONFLICT.
report: .scratch/pilot-roadmap/implementor/L1-plan-notes.md
files modified: .scratch/pilot-roadmap/contracts/L1-contract.md, .scratch/pilot-roadmap/implementor/L1-plan-notes.md
counts: 6 acceptance criteria, 36 edge-case rows, 9 questions. Lane: full.

## Questions (the contract uses the recommended answer)

- Q1: Do the display name, `profile_followers` and `region` become fields? Recommended: no, a separate ticket. A new field changes the capability digest and stops open tasks and live schedules one time.
- Q2: `account_id` absent or null? Recommended: publish the post, `handle` is `not_returned` (the installed rule).
- Q3: Compare `account_id` and the URL handle with the letter case? Recommended: yes.
- Q4: Does a different `profile_url` cause a conflict? Recommended: no.
- Q5: Accept a `/photo/` URL? Recommended: yes, with the same ID and handle checks.
- Q6: Does `unavailable_fields` name an absent `account_id`? Recommended: no change, because it changes the capability digest.
- Q7: Which requests hold a commitment? Recommended: each request, as installed. It is not known if the provider charges a progress read or a download. An invoice or usage page for 2026-12-29 can answer it.
- Q8: A longer delay when `Retry-After` is absent? Recommended: 30 s before a progress request; a new download request keeps 10 s. This is a calculation, not a measurement.
- Q9: Can the operator look at the types (no values) of `play_count`, `digg_count`, `comment_count` and `collect_count` in the saved rows before the build? Recommended: yes. The mapper checks them after the handle, so the probe did not prove them. A text there loses the post again.

## Shared files

- S28: `src/smi_ingestion/adapters/tiktok_keyword/__init__.py`, `docs/source-integrations.md`, `docs/tasks.md`, `docs/costs.md`, `tests/test_s27_reads.py`, `tests/fixtures/s28/plans.json`.
- M2 part B: `docs/source-integrations.md`, `docs/costs.md`.
- Build order: after the S28 merge and after M2 part B.

## Approvals for the build

The owner's approval is necessary for edits in 8 existing test files, the fixture `tests/fixtures/s28/plans.json` and `src/smi_ingestion/adapters/tiktok_keyword/AGENTS.md`. The contract lists each edit.

## Evidence and limits

- I measured the list of existing tests on a scratch copy (d5cf0e3d plus S28 at 79efeaa4 plus a trial change), through the managed database wrapper. With the listed edits the changed tests pass.
- One trial run lost its database connection (1 failure, 13 errors: "server closed the connection unexpectedly"). I stopped no server. The same tests passed in a second run.
- Not run: the full suite and `tools/check.py`. Rows E17, E21, E22, E25, E26 and E32 come from a read of the code, not from a probe.
- Privacy: the brief `briefs/L1-live-keyword-handle.md` holds one real display name and one real handle. The new files do not repeat them. You can decide if the brief keeps them.
