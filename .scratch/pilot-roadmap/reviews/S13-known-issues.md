# S13 known issues (CLOSED WITH KNOWN ISSUES under harness v2.1 sections 4.2 and 4.4)

All items are MINOR. Round 5 had no MAJOR or BLOCKER finding. Each line gives the finding ID, the claim and the evidence file. Round 1 MINOR findings were all corrected. Round 2 MAJOR findings (C7, C10, C12), round 3 MAJOR C1 and round 4 MAJOR C1 were corrected.

## Round 2 (reviews/S13-r2/candidates.md)
- S13-R2-C1: Prepared-publication recovery: a tampered `coverage` makes TR2 and TR4 answer 503
- S13-R2-C2: Supplementation support entries that pass `_support_entry` still make TR2 and TR4 answer 400 or 404
- S13-R2-C3: The closed identifier form `_IDENTIFIER` accepts URL-scheme values; TR2 `scope` and TR4 `authority` echo them
- S13-R2-C4: Stored text columns copied as stored into public bodies: TR2/TR4 `scope_version` and TR3 `events[].phase/status/outcome`
- S13-R2-C5: TR2 `proposal_approval.request_id` and TR4 `authority.approval.request_id` copy free text entered at approval (decided by the Answerer, S13-R2-C5: known issue)
- S13-R2-C6: A tampered `ingestion_runs.waiting` makes TR4 answer 503
- S13-R2-C8: Stale prose: `docs/local-review.md:401` says task details show discovery freshness, policy, query/processing context and capture metadata
- S13-R2-C9: TR2 `waiting.resumable` is true for a wait that `runnable()` excludes as `runtime_wait_unreadable`
- S13-R2-C11: Campaign-discovery task: a wrong-type stored `scope` makes TR2 answer 503 through `CompletionInbox.read_task`
- S13-R2-C13: The E30 no-write oracle runs at only 6 of the 10 T1 states
- S13-R2-C14: Depth-10,000 JSON decodes in the managed runtime: existing E71 tests fail, and the reads keep nested values that E71 says must be empty or unreadable

## Round 3 (reviews/S13-r3/candidates.md)
- S13-R3-C2: Stored-source JSON owner loaders make TR2/TR4 unavailable

## Round 4 (reviews/S13-r4/candidates.md)
- S13-R4-C2: AC11 `[data-task-facts]`: the TR4 G27 facts have `task.lineage.*` labels, not `task.fact.*`, and three sit outside the facts element; docs state the contract wording
- S13-R4-C4: An out-of-range stored timestamp makes TR1 (whole list), TR2, TR3 and TR4 answer 503

## Round 5 (reviews/S13-r5/candidates.md)
- S13-R5-C1: see candidates.md
- S13-R5-C2: see candidates.md
- S13-R5-C3: see candidates.md
- S13-R5-C4: see candidates.md

## Not changed by the round 2 correction (class-check list in implementor/S13-r2fix-report.md)
- scope.schedule.operator_id is never written; live_discovery_request_too_large reads as unclassified_wait; TR2 publication_ids reads the table in the owner conflict branch. The inspector display half of the old list was closed by the round 3 method change.

## Parity check before the sign-off pack (reviews/S13-parity-check-vote.md; MINOR, new in S13)
- S13-PC-F1: T1 and the task_lineage inspector have no control for synthetic support; the retired lineage page linked `?include_synthetic=yes` (base `lineage_views.py:15-17`). TR4 is read with `synthetic=false` from T1. The parity tests seed `?synthetic=true` in the URL. It is not in the AC12 fact list.
- S13-PC-F2: the inspector has no empty-state text for "no attempt" and "no publication receipt" (base `lineage_views.py:50-51` and `:61-62`); it shows only the headings.
