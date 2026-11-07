# S01 implementation report

The goal is a complete, attributable verification baseline whose eligibility assertions do not age with the calendar.

Status: complete. Implementation, verification evidence, and issue completion are committed locally on `integration/pilot-roadmap`.

## Implementation summary

Added a shared relative-date and mutable-clock helper under `tests/support/`, with an explicit per-test binding allowlist in `tests/conftest.py`. Converted wall-clock-sensitive capture, retention, rolling-window, accounting-period, and attestation fixtures. The original enrichment scenario now publishes a one-day-old source capture and retains its stale-case assertions. Exact calendar and DST scenarios retain their original controlled instants.

Added public-operation checks for fresh/stale/unknown source capture, later loss of freshness, rolling seven-day eligibility, accounting start/end admission with counted fake external calls, conservative ingestion/parent clock disagreement, and real default clocks. Expiry fixtures retain PostgreSQL's actual SQL `now()` boundary and independent source/KB reads. The `src/` tree is unchanged.

The plan was approved with constraints in [the Answerer decision](../answers/S01-plan-gate.md), and those constraints were recorded in [the claimed issue](../issues/01-stable-verification-clock.md) before implementation.

## Files changed

Exact output of `git diff --stat f73d93f..HEAD` at `6db209fc6fe32221fc448951977f9e9735a547ed`.

```text
 .scratch/pilot-roadmap/implementor/00-readiness.md | 118 +++
 .../implementor/S01-advisory-lock-probe.log        |   1 +
 .../implementor/S01-baseline-inventory.log         |  21 +
 .../pilot-roadmap/implementor/S01-clock-base.txt   |   1 +
 .../implementor/S01-clock-evidence-check.log       |   3 +
 .../implementor/S01-clock-nodeids.log              | 334 ++++++++
 .../implementor/S01-clock-parallel-0.log           | 412 ++++++++++
 .../implementor/S01-clock-parallel-90.log          | 400 +++++++++
 .../implementor/S01-clock-shift-0.log              | 343 ++++++++
 .../implementor/S01-clock-shift-90.log             | 343 ++++++++
 .../pilot-roadmap/implementor/S01-collection.log   | 905 +++++++++++++++++++++
 .../implementor/S01-concurrency-diagnostic.log     |   2 +
 .../implementor/S01-convert-clocks.py              |  69 ++
 .../implementor/S01-final-boundaries.log           |   2 +
 .../pilot-roadmap/implementor/S01-final-static.log |   2 +
 .../implementor/S01-r0-plan-question.md            |  27 +
 .../pilot-roadmap/implementor/S01-shared-check.log |  16 +
 .../pilot-roadmap/implementor/S01-targeted-fix.log |   6 +
 .../pilot-roadmap/implementor/S01-targeted.log     |  44 +
 .../pilot-roadmap/implementor/S01-verify-clocks.py |  21 +
 .../issues/01-stable-verification-clock.md         | 101 +++
 .scratch/pilot-roadmap/orchestration-state.md      | 111 +++
 docs/development.md                                |  35 +-
 pyproject.toml                                     |   5 +
 tests/conftest.py                                  |  34 +
 tests/support/AGENTS.md                            |   9 +
 tests/support/CLAUDE.md                            |   1 +
 tests/support/__init__.py                          |   1 +
 tests/support/clock.py                             |  52 ++
 tests/test_alert_investigations.py                 |   8 +-
 tests/test_assistant.py                            |  14 +-
 tests/test_assistant_enrichment.py                 |   8 +-
 tests/test_cost_admission.py                       |  10 +-
 tests/test_cost_reconciliation.py                  |  26 +-
 tests/test_costs.py                                |  16 +-
 tests/test_criteria_interpretation.py              |  19 +-
 tests/test_live_discovery.py                       |   7 +-
 tests/test_live_recent.py                          |  14 +-
 tests/test_monitoring_promotion.py                 |  24 +-
 tests/test_pipeline.py                             |  10 +-
 tests/test_publications.py                         |   5 +-
 tests/test_ranked_recommendations.py               |  14 +-
 tests/test_semantic_alerts.py                      |   7 +-
 tests/test_supplementation.py                      |   8 +-
 tests/test_task_lineage.py                         |  14 +-
 tests/test_verification_clock.py                   | 139 ++++
 46 files changed, 3687 insertions(+), 75 deletions(-)
```

This report was generated after the two ticket commits and is delivered separately at `.scratch/pilot-roadmap/implementor/S01-r0-report.md`. Coordinator-owned orchestration state was included as-is, without editing it.

## Affected components and blast radius

Changes affect pytest infrastructure and fixtures, marker registration, development verification documentation, and local execution evidence. The explicit Python time-input bindings affect tests that construct default owners, reconstructed owners, and threads. Existing explicit injected clocks and deliberate local overrides retain their priority. Datetime parsing, timezone semantics, type checks, and restoration are covered.

Production schemas, SQL predicates, product policies, source adapters, business decisions, and UI behavior have no code changes. Subprocesses keep their actual clock boundary and receive exact attestation inputs for replay. Their checks remain in the full suite and do not count as controlled-shift evidence.

## Acceptance criteria addressed

| Criterion | Evidence |
| --- | --- |
| S01-A01 | Original no-`--maxfail` inventory against real PostgreSQL completed with `1 failed, 902 passed`. The sole failure is `tests/test_assistant_enrichment.py::test_only_supported_kb_gaps_offer_proposals_not_model_failures_or_generic_unknowns`, classified as clock-aging. Its fixed October capture exceeded the 30-day threshold on November 7. Complete output is in `S01-baseline-inventory.log`, and the issue records the classification. |
| S01-A02 | The original failing test passed after relative fixture conversion. The complete shared check passes all 911 tests. `git diff --exit-code -- src` exits 0. No production policies or constants changed. |
| S01-A03 | The recorded selection is `clock_sensitive and not unbound_clock and not process_clock`. Both sequential runs pass all 332 selected tests from 911 total. Their common unshifted base is `2026-11-07T03:08:05.532456+00:00`; the +90-day effective base is `2027-02-05T03:08:05.532456+00:00`. `S01-clock-evidence-check.log` confirms the same 332 node IDs and exactly 90 days of difference. |
| S01-A04 | `test_public_query_and_assistant_keep_source_capture_freshness` checks one-day fresh, 31-day stale, and unknown captures through public query and assistant operations. It also reopens saved fresh results after 30 days and observes staleness without another model call. Original stale, expiry, withholding, and permission-recovery assertions remain. |
| S01-A05 | `uv run --locked python tools/check.py` exits 0 against real PostgreSQL and reports `911 passed in 620.99s`. There are no skips, xfails, or deselection in that run. `docs/development.md` documents the helper, exact inventory and shift commands, serial execution constraint, and actual passing result. The previous limitation was removed only after this successful run. |

### Controlled-shift category mapping

| Category | Observable test behavior |
| --- | --- |
| Fresh/stale/unknown capture | `test_public_query_and_assistant_keep_source_capture_freshness`, three parameter cases, plus the original enrichment journey. Source capture stays authoritative after ingestion/publication and saved-read aging. |
| Retention/expiry | `test_time_expiry_is_enforced_by_independent_kb_reads_before_permission_recovery`, `test_expired_other_workspace_does_not_block_an_independent_publication_read`, promoted-copy lifecycle cases, and lineage expiry. Python time advances beyond the deadline; independent reads withhold expired values and do not restore them after recovery. |
| Conservative clock disagreement | `test_ingestion_later_clock_purges_support_despite_earlier_parent_clock`. Ingestion advances 25 hours while the parent remains earlier. A public policy save reconciles inherited support, then clock rollback still cannot restore it. |
| Rolling seven days | `test_live_window_crosses_rolling_seven_day_boundary_without_another_request`. A window starting exactly seven days ago obtains one fake HTTP response. One second later, a new activation for that window is rejected with no extra request. |
| Accounting period | `test_accounting_admission_crosses_start_and_end_without_extra_external_calls`. There are zero calls before the period, one at its start, and no additional call at its end. Periods and attestations move with the helper base. |
| Real SQL expiry | `test_expired_evidence_is_not_read_or_replayed`. SQL-relative future/past deadlines bracket both clocks. `EvidenceStore.expire` returns zero before expiry and one after expiry using production SQL. |
| Default/process boundary | The unbound default-clock contract test and process/CLI checks remain in the full suite. They are excluded from controlled-shift claims. |

## Test results and verification evidence

Commands execute from the repository root against the real local PostgreSQL service. External model/source transports remain simulated.

| Command | Result |
| --- | --- |
| `docker compose up -d --wait postgres` | Exit 0. PostgreSQL healthy. |
| `uv run --locked python -c 'from tools.check import database_ready; raise SystemExit(0 if database_ready() else 1)'` | Exit 0. Real PostgreSQL preflight passes. |
| `uv run --locked pytest --collect-only -q` | Exit 0. Original inventory collected 903 tests. |
| `uv run --locked pytest -q --tb=short` | Exit 1. Original inventory has 902 passed and one clock-aging failure, with no other failing tests. |
| `uv run --locked pytest -q tests/test_assistant_enrichment.py::test_only_supported_kb_gaps_offer_proposals_not_model_failures_or_generic_unknowns` | Exit 0. One passed after conversion. |
| `uv run --locked pytest -q tests/test_verification_clock.py tests/test_monitoring_promotion.py::test_time_expiry_is_enforced_by_independent_kb_reads_before_permission_recovery tests/test_monitoring_promotion.py::test_expired_other_workspace_does_not_block_an_independent_publication_read tests/test_pipeline.py::test_expired_evidence_is_not_read_or_replayed` | Initial development run exited 1 with 3 failed and 8 passed. The new assistant fixture's scope limit was corrected from its default 100 to the required 20. |
| `uv run --locked pytest -q tests/test_verification_clock.py tests/test_monitoring_promotion.py tests/test_costs.py tests/test_cost_reconciliation.py tests/test_assistant_enrichment.py --tb=short` | Initial broader run exited 1 with 1 failed and 58 passed. The exact spawned-process attestation inputs were then preserved. Output is retained in `S01-targeted.log`. |
| `uv run --locked pytest -q tests/test_verification_clock.py tests/test_cost_reconciliation.py::test_final_billing_replay_survives_separate_process_restarts --tb=short` | Exit 0. Nine passed. Output in `S01-targeted-fix.log`. |
| `uv run --locked pytest -q tests/test_verification_clock.py tests/test_pipeline.py::test_expired_evidence_is_not_read_or_replayed --tb=short` | Exit 0. Nine passed after the final conservative-clock and SQL boundary assertions. Output in `S01-final-boundaries.log`. |
| `uv run --locked pytest --collect-only -q -m 'clock_sensitive and not unbound_clock and not process_clock'` | Exit 0. 332 selected node IDs retained. |
| `uv run --locked pytest -q tests/test_live_recent.py::test_concurrent_topics_share_exact_allowance_without_extra_http --tb=short` | Exit 0. Two passed in isolation. Output is retained in `S01-concurrency-diagnostic.log`. |
| `uv run --locked python .scratch/pilot-roadmap/implementor/S01-verify-clocks.py` | Exit 0. Normal mode reports `332 passed, 579 deselected in 228.07s`. +90-day mode reports `332 passed, 579 deselected in 228.20s`. Each mode executes `uv run --locked pytest -v -m 'clock_sensitive and not unbound_clock and not process_clock' --tb=short`, with the common `SMI_TEST_CLOCK_BASE` above and `SMI_TEST_CLOCK_SHIFT_DAYS=0` or `90`. Verbose logs retain every selected node ID and the effective bases. |
| `uv run --locked python tools/check.py --static` | Exit 0. Ruff, documentation links, physical ERD coverage, and instruction symlinks pass. |
| `uv run --locked python tools/check.py` | Exit 0. Ruff and documentation checks pass, real PostgreSQL preflight passes, and pytest reports `911 passed in 620.99s`. Complete output is retained in `S01-shared-check.log`. |
| `git diff --exit-code -- src` | Exit 0. No production-code changes. |

The first new boundary run reported three setup failures and eight passes because the new scope omitted the assistant's limit of 20. The corrected scope preserves that public contract. A broader run reported 58 passes and one spawned-process replay conflict because independently captured bases changed exact attestation timestamps. Passing the original attestations into both processes fixed that conversion issue, as the nine-test follow-up confirms.

An initial concurrent execution of the two clock modes reported 9 failures/323 passes and 8 failures/324 passes. These are retained in `S01-clock-parallel-0.log` and `S01-clock-parallel-90.log`. Polling returned `busy` across otherwise separate test schemas, and concurrency synchronization checks also interfered. A real database probe confirmed one advisory-lock key conflicts across different search paths, then succeeds after release. The two concurrency cases pass in isolation. The verification driver now runs the modes sequentially, and development documentation records this shared-database constraint. No production lock, assertion, timeout, or expected business outcome was weakened.

## Remaining limitations or concerns

All S01 acceptance criteria are complete. The local PostgreSQL service remains running for later tickets.

The clock binding allowlist is explicit and must be reviewed when a new default Python time consumer is added. PostgreSQL time and monotonic deadlines remain independent. Parallel suite processes sharing a database can collide on application advisory-lock keys despite isolated schemas. Use sequential verification modes or independent databases.

This ticket provides software verification with simulated provider boundaries. It establishes no live-provider or actual human readiness.

## Commit SHAs

- `8615415852cf537c285b92cc5e04ce39c0097a7f` implements the clock helper, fixture conversions, boundary checks, development documentation, and retained verification evidence.
- `6db209fc6fe32221fc448951977f9e9735a547ed` records the resolved execution issue and its implementation/check references.

Both commits are local on `integration/pilot-roadmap`, based on `f73d93f`. No push was performed.

## Implementor notes (private)

The Prove It Works principle required the complete real-PostgreSQL baseline, public-operation boundary checks, and final shared-check evidence. Test Behavior, Not Implementation kept the assertions on query/assistant freshness, retained support, admission receipts, and counted external calls. Sequence Work into Verifiable Units separated the original reproduction, converted groups, shifted verification, and final complete check.

Build the Lever produced an idempotent pinned conversion script and a repeatable dual-mode verification driver. Separate Before Serializing Shared State exposed database-scoped advisory locks as shared state that schemas do not isolate. The driver serializes the two verification modes against the single configured database.

The helper preserves one session base and creates independent mutable clock objects per test. The default captures real UTC, rather than fixing the repository permanently on an old calendar date. A recorded real base can be replayed for the exact +90-day comparison. The metaclass preserves existing datetime value checks while each named module receives only a scoped time-input adapter.
