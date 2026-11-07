# S01. Restore a complete, time-stable verification baseline

Status: resolved
Assignee: Implementor, Agent 1
Baseline: `f73d93f`
Branch: `integration/pilot-roadmap`
Task: `task_c87c11f85a1e`
Dispatch: `ctx_fd547a93d5da`

## Contract and blockers

- [Assigned spec](../../../implementation-roadmap/specs/01-stable-verification-clock.md).
- [Accepted requirements](../../../docs/functional-requirements.md) and [interface and acceptance contract](../../../docs/implementation-spec.md).
- [OFR-E02 requirement trace](../../../implementation-roadmap/traceability.md) and [shared adapter/evidence contract](../../../implementation-roadmap/architecture-target.md#shared-contract).
- [Development verification owner](../../../docs/development.md), [issue workflow](../../../docs/agents/issue-tracker.md), and [domain documentation rules](../../../docs/agents/domain.md).
- Direct spec blockers and direct decision blockers are both none.

The dispatch explicitly authorizes repairing a failing baseline as the first ticket. This is the exception to the tracker rule that shared checks pass before implementation starts. The plan gate remains required before code changes.

## Gap analysis

At baseline, the enrichment test published a fixed October capture and compared it against the query owner's default real clock. The fixture became stale as the real calendar advanced. Its negative stale scenario uses a one-second freshness threshold and remains negative.

Other affected fixtures read `datetime.now` for accounting admission periods, source-retention and policy-expiry setup, live seven-day-window setup, simulated adapter capture times, and later accounting attestations. Some tests sleep for wall-clock expiry. Existing schedule, discovery-history, campaign coverage, and recent monitoring tests also have explicitly injected historical clocks. Those deterministic calendar and timezone scenarios must retain their actual assertions.

The production code already offers clock injection in polling, schedules, workers, and source adapters. Other owners import `datetime` directly. A shared test helper can control those imports within pytest without adding a production clock API or changing product policies. PostgreSQL keeps its own real clock, including SQL expiry checks.

## Baseline inventory

Prerequisite commands completed before any conversion.

```sh
git switch -c integration/pilot-roadmap f73d93f
docker compose up -d --wait postgres
uv run --locked python -c 'from tools.check import database_ready; raise SystemExit(0 if database_ready() else 1)'
uv run --locked pytest --collect-only -q > .scratch/pilot-roadmap/implementor/S01-collection.log 2>&1
uv run --locked pytest -q --tb=short > .scratch/pilot-roadmap/implementor/S01-baseline-inventory.log 2>&1
```

Branch creation, database startup, connectivity preflight, and collection exited 0. Compose reported PostgreSQL healthy. Collection found 903 tests. The full inventory completed without `--maxfail`, exited 1, and reported `1 failed, 902 passed in 608.13s`.

| Failing test | Classification | Evidence |
| --- | --- | --- |
| `tests/test_assistant_enrichment.py::test_only_supported_kb_gaps_offer_proposals_not_model_failures_or_generic_unknowns` | Clock-aging | At line 261, the expected absent enrichment gap is `stale_published_information`. The publication fixture supplies a fixed `2026-10-01` capture, while the assistant query uses a 30-day threshold and the real calendar is `2026-11-07`. |

There are no other failing tests and no observed non-clock failures to file or bring into this ticket. The complete raw inventory is retained in `.scratch/pilot-roadmap/implementor/S01-baseline-inventory.log`.

## Acceptance criteria

1. S01-A01. Complete a real-PostgreSQL inventory of all collected tests without `--maxfail`, record its exit code and counts, list every failing test, and classify each failure as clock-aging or other. File non-clock failures against their owners and include them in the plan-gate question if they would prevent S01-A05.
2. S01-A02. Every clock-aging failure from that inventory passes after fixture conversion. Preserve existing product policies and assertions. The `src/` diff contains no freshness, retention, or window constant changes. Prefer an entirely unchanged `src/` tree.
3. S01-A03. Run the converted clock-sensitive public-operation subset against real PostgreSQL with the shared helper base advanced by exactly 90 days. Relative capture, retention, rolling-window, and accounting fixtures retain their relationships and pass. Record the exact shift command and counts.
4. S01-A04. Public assistant/query journeys still report stale and unknown capture limitations explicitly. Negative retention/expiry and seven-day-window cases remain negative. No business outcome is patched, and no assertion or policy is weakened to obtain a pass.
5. S01-A05. `uv run --locked python tools/check.py` exits 0 against real PostgreSQL. Update `docs/development.md` with the helper, shift command, full-inventory command, and actual passing result. Remove the documented fixture limitation only after that passing run.

## Approved approach

Add one small test-only clock module under `tests/support/` with an aware UTC session base instant, relative constructors, an injectable mutable clock, and a narrowly scoped adapter for existing module-local `datetime` imports. A pytest fixture creates a fresh mutable clock per test and binds the existing Python clock consumers to it. The base is captured once from UTC and shifted by `SMI_TEST_CLOCK_SHIFT_DAYS`. Explicit historical calendar scenarios continue to use their own injected instants. Convert wall-clock-sensitive fixtures to use the shared base and relative times, preserving public assistant, cost, polling, schedule, and publication journeys. Add a `clock_sensitive` marker for the converted behavioral subset and explicit fresh/stale/unknown query cases. Use relative SQL intervals for fixtures whose expiration is decided by PostgreSQL. Keep `src/` unchanged. Verify converted groups, rerun the marked subset shifted by 90 days, then run the full shared check and update development documentation.

Throughput checkpoint is completion of the unbounded baseline inventory, approval of the helper boundary, then verification of each converted fixture group before the final shared check.

## Plan-gate questions and decisions

The coordinator returned `PLAN APPROVED WITH CONSTRAINTS`. I read the full [Answerer decision](../answers/S01-plan-gate.md) before implementation.

- Capture one real aware UTC session base before binding. Apply the environment offset once. Create a separate mutable clock for each test.
- Prefer existing public `clock=` injection. Bind remaining module-local Python `datetime` inputs through an explicit allowlist only. Preserve parsing, construction, timezone semantics, and datetime type checks. Restore every binding after each test and preserve explicit local overrides.
- Patch time inputs only. Preserve deliberate clock disagreement, especially the later-of rule in `SourceDependencies.reconcile`. Add narrow unbound/default-clock coverage. Threads and reconstructed owners must see the intended clock. Subprocess checks retain their actual time boundary and do not count as shifted evidence.
- Preserve exact calendar, DST, and historical-window scenarios. Convert all identified wall-clock-dependent fixture categories, including currently passing ones.
- Register `clock_sensitive`. Retain node IDs, unshifted base, configured shift, effective base, commands, counts, and category mapping. Both normal and +90-day subsets must be nonempty and meaningfully shift captures, deadlines, window anchors, periods, and attestations.
- The subset must show fresh/stale/unknown capture behavior through public query and assistant journeys, retention/expiry, rolling seven-day acceptance/rejection, and active/inactive accounting admission with counted external calls. Show before/after boundary outcomes, not setup alone.
- Replace expiry sleeps with explicit time advancement, preserving independent reads and permanent withholding after recovery. Preserve synchronization, liveness, backoff, and monotonic waits.
- Use SQL-relative fixtures when PostgreSQL decides expiry. Keep PostgreSQL server time and production SQL unchanged. `EvidenceStore.expire` must still execute its actual SQL `now()` predicate.
- A01 retains the original complete inventory. A02 intends unchanged `src/`, and a genuine production defect requires another gate before any source change. A03 requires shifted-input/category evidence rather than widened periods. A04 preserves all negatives and adds explicit fresh/stale/unknown results. A05 requires an actual exit-0 shared check without new skips, xfails, deselection, or removed assertions.
- Do not edit orchestration state. Include it as-is if modified. No product-policy change, paid calls, or live external providers are authorized.

## Completion

Implementation is complete in commit `8615415` on `integration/pilot-roadmap`. The original failing enrichment test passed after supplying a one-day-old relative capture, with its stale assertions retained. The shared helper and fixture conversion script are installed. The conversion script is idempotent after Ruff cleanup, as verified by hashing all Python test files before and after a rerun.

The first new boundary run reported three fixture setup errors because the new query scope omitted the assistant's limit of 20. That setup was corrected without a production change. A broader run then reported 58 passed and one exact-replay conflict in the separate-process reconciliation test. Passing the original attestation timestamps into both spawned processes corrected that conversion issue. The follow-up run passed all nine selected tests. Complete raw outputs are retained under the implementor directory.

The normal and +90-day verification runs share one recorded real UTC base and select the same 332 node IDs. The selection is `clock_sensitive and not unbound_clock and not process_clock`. Process/default-clock checks remain part of the full suite and are not claimed as shifted evidence.

| Category | Behavioral evidence |
| --- | --- |
| Fresh/stale/unknown capture | `test_public_query_and_assistant_keep_source_capture_freshness`, three parameter cases, plus the original enrichment journey. A saved fresh result becomes stale after 30 days without another model call. |
| Retention/expiry and permanent withholding | `test_time_expiry_is_enforced_by_independent_kb_reads_before_permission_recovery`, `test_expired_other_workspace_does_not_block_an_independent_publication_read`, lifecycle promotion cases, and lineage expiry. |
| Intentional clock disagreement | `test_ingestion_later_clock_purges_support_despite_earlier_parent_clock`. |
| Rolling seven-day accept/reject | `test_live_window_crosses_rolling_seven_day_boundary_without_another_request`, with a counted fake HTTP request and rejection one second past the boundary. |
| Active/inactive accounting | `test_accounting_admission_crosses_start_and_end_without_extra_external_calls`, with zero calls before admission, one during the period, and no additional call at its end. |
| Real PostgreSQL expiry | `test_expired_evidence_is_not_read_or_replayed`, using SQL-relative expiry and the real `EvidenceStore.expire` predicate. |
| Unbound/default clock | `test_unbound_default_clock_and_public_query_follow_real_utc`, excluded from controlled-shift claims and retained in the complete shared check. |

The two sequential modes completed successfully. Normal mode passed all 332 selected tests in 228.07 seconds. The +90-day mode passed all 332 selected tests in 228.20 seconds. Both use unshifted base `2026-11-07T03:08:05.532456+00:00`, with effective bases `2026-11-07T03:08:05.532456+00:00` and `2027-02-05T03:08:05.532456+00:00`. A programmatic evidence check confirmed identical selected node IDs, nonempty selections, and exactly 90 days of difference.

An initial attempt to run the two modes concurrently reported 9 failures/323 passes and 8 failures/324 passes. PostgreSQL advisory locks keyed by workspace/topic span schemas, causing cross-run `busy` outcomes and synchronization interference. The failed logs are retained, a direct two-session database probe confirmed cross-search-path lock exclusion, and the verification driver now serializes the modes. No production code, assertion, synchronization timeout, skip, or xfail was changed to hide this verification-harness issue.

The complete `uv run --locked python tools/check.py` check exited 0 against real PostgreSQL. Ruff and documentation checks passed, and pytest reported `911 passed in 620.99s`. No skips, xfails, or deselection were introduced into this full command. `docs/development.md` now documents the helper, marker selection, exact inventory command, serial database constraint, and actual passing result, with the old limitation removed only after this successful run.

The final static check passed after the development-document result was updated. All five acceptance criteria are addressed. The production `src/` diff is empty, all changes are local, and no push was performed. The implementation report is `.scratch/pilot-roadmap/implementor/S01-r0-report.md`.

### Correction round 1

Accepted finding `S01-R1-F1` is addressed for task `task_f1790c4f4904`, dispatch `ctx_22b21334fdf7`. The operator guide now links to relative fixture time and complete failure inventory, and the completed fixture-repair row is removed from outstanding work. Separate human/provider readiness rows are unchanged. The gap-analysis source template links to the current verified baseline and labels the inherited failed run and counts as historical planning evidence. The rendered page was updated only through the documented generators, and all `{{stable-verification-clock}}` references are preserved.

`python .scratch/pilot-roadmap/implementor/S01-r1-proof.py` passed all five checks, including repeatable regeneration, zero obsolete fragments, actual replacement headings, unchanged readiness gates, and preserved historical evidence/references. `python implementation-roadmap/source/verify_plan.py --frontier` passed, including all 45 specs and 1,598 local links/anchors. The required sequential `uv run --locked python tools/check.py` exited 0 against real PostgreSQL with `911 passed in 630.86s`. Production code, tests, tools and configuration are unchanged from `6db209f`.

The correction report is `.scratch/pilot-roadmap/implementor/S01-r1-fix-report.md`. No accepted finding remains unaddressed, and no push was performed.
