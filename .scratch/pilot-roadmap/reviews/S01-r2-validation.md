# S01 round 2 validation

## Verdict

NO ACCEPTED FINDINGS

The Reviewer's **PASS — No actionable findings** is justified. Counts: **0 ACCEPT / 0 PARTIALLY ACCEPT / 0 REJECT**; no Validator findings.

Validated on 2026-11-07 at `7a112c918c3ef632506c658a3b1425b3d6743377`, branch `integration/pilot-roadmap`, against specification S01 and the binding constraints in `S01-r2-handoff.md`. I inspected the cumulative product diff `f73d93f..7a112c9`, surrounding implementation/tests/docs and the allowed evidence copies, and ran the checks below independently.

## Per-finding judgments

The Reviewer supplied no findings to adjudicate. Independent acceptance spot checks found no correction worth making.

| Criterion | Independent judgment and evidence |
| --- | --- |
| S01-A01 | Satisfied. The retained unbounded inventory reaches 100% and reports exactly `1 failed, 902 passed`; the handoff records `uv run --locked pytest -q --tb=short` and exit 1. Its sole failed node is `tests/test_assistant_enrichment.py::test_only_supported_kb_gaps_offer_proposals_not_model_failures_or_generic_unknowns`. I reproduced that exact assertion failure from an isolated `f73d93f` archive against PostgreSQL: expected no gap, received `stale_published_information`. The old helper supplies an October 1 capture and the unchanged assistant uses a 30-day threshold; on November 7 this is clock aging. No other inventory failure requires owner filing. |
| S01-A02 | Satisfied. `src/` and `tools/` have no changes across the reviewed range. A diff audit found zero removed assertion/`pytest.raises` lines and zero added skip/xfail/deselection/importorskip directives. The formerly failing case now supplies `verification_clock.days_ago(1)` and passes, while its separate one-second stale case remains asserted. The full shared check passes all 911 tests. |
| S01-A03 | Satisfied by the retained paired 332-node evidence plus independent boundary reproduction. I recollected exactly 332 unique selected nodes out of 911. My focused 15-case selection passed normally and at +90 days, using the same real captured UTC base `2026-11-07T07:41:20.903826+00:00`; headers show effective bases `2026-11-07T07:41:20.903826+00:00` and `2027-02-05T07:41:20.903826+00:00`. The selection exercises relative fresh/stale/unknown captures, readable/expired evidence, permanent withholding after clock recovery, seven-day acceptance followed by rejection one second later, and accounting before/start/end with external-call counts 0/1/1. I also independently verified that the configured shift is applied exactly once. |
| S01-A04 | Satisfied. The public query and assistant boundary cases pass for fresh, stale and unknown captures. Unknown remains explicitly unknown, with query reason `capture_time_unknown`; stale answers retain `stale_source_capture`. The converted retention, expiry and rolling-window rejection assertions pass at both bases. `EvidenceStore.expire` still executes its real SQL `now()` predicate; SQL fixture dates are relative to both database and helper clocks. Ingestion's later-of rule and permanent withholding after clock recovery are preserved and exercised. |
| S01-A05 | Satisfied. My `uv run --locked python tools/check.py` exits 0: Ruff, documentation/ERD/symlink checks, real PostgreSQL preflight, and **911 passed in 637.25s**, with no skip/xfail/deselection. `docs/development.md` documents the helper, shift/selection commands, unbounded inventory and dated 911/332 baseline. Obsolete fixture-limitation anchors are absent from docs and roadmap files; the changed generated gap-analysis text matches its source template after token substitution. |

Additional checks supporting the clean review:

- All 16 production modules using `datetime.now` match the explicit binding allowlist exactly. There is no scan-and-patch mechanism or global standard-library replacement.
- A standalone helper check confirmed independent mutable clocks, datetime parsing/construction and type checks, visibility from a worker thread, unchanged standard-library datetime identity, and restoration after an exception.
- The narrow `unbound_clock` contract remains in the full shared check. Process/CLI cases remain in that full check and are excluded only from controlled-shift evidence, as authorized.
- Expiry sleeps became clock advancement. Remaining sleeps concern synchronization or worker-liveness behavior, and monotonic limits and PostgreSQL server time remain independent.
- `tests/support/CLAUDE.md` is a relative `AGENTS.md` symlink.

Scope of reproduction: I reran the complete current shared check, the original failing baseline node, and the paired 15-case boundary selection. I inspected the retained full baseline inventory and paired 332-node evidence; I did not rerun the complete historical baseline or both complete 332-node runs. This is an independent acceptance spot validation, as requested, and does not present the Reviewer's runs as my own.

## Implementor instructions

None. No accepted or partially accepted finding requires a code, fixture or documentation change. Preserve the reviewed implementation; do not directly edit generated roadmap files.

## Commands run

All pytest commands ran sequentially against the local test PostgreSQL database; external providers stayed simulated.

| Command or audit | Result |
| --- | --- |
| `git diff f73d93f..7a112c9 -- . ':!.scratch'`, split into bounded reads | Inspected all 28 changed product paths and surrounding code. |
| `git diff --exit-code f73d93f..7a112c9 -- src tools` | Exit 0; production code and verification runner unchanged. |
| `git diff --check f73d93f..7a112c9 -- . ':!.scratch'` | Exit 0. |
| `uv run --locked python tools/check.py` | Exit 0; 911 passed; static checks and real database preflight passed. |
| `git archive f73d93f \| tar -x -C /tmp/smi-s01-r2-validator.jIoYiV` | Exit 0; isolated baseline copy outside the repository. |
| From that copy: `PYTHONPATH=/tmp/smi-s01-r2-validator.jIoYiV/src /Users/makinarocks/workspace/personal/social-marketing-intelligence/.venv/bin/python -m pytest -q --tb=short tests/test_assistant_enrichment.py::test_only_supported_kb_gaps_offer_proposals_not_model_failures_or_generic_unknowns` | Expected exit 1; 1 failed in 0.96s, exact inventoried stale-gap assertion. |
| `uv run --locked pytest --collect-only -q -m 'clock_sensitive and not unbound_clock and not process_clock'` (captured by a Python wrapper) | Exit 0; 332 unique selected nodes, 579 deselected, 911 total. |
| Focused command below, shift 0 | Exit 0; 15 passed, 1 intentionally deselected unbound-clock case, 7.40s. |
| Same focused command, shift 90 | Exit 0; identical 15 passing nodes and 1 excluded unbound case, 7.26s. |
| `python3 implementation-roadmap/source/verify_plan.py --frontier` | Exit 0. |
| Read-only Python/rg audits over the diff, `src/`, `tests/`, `docs/` and `implementation-roadmap/` | Assertions preserved; 16/16 explicit bindings; no obsolete anchors; relative symlink and source/generated paragraph alignment confirmed. |
| `PYTHONPATH=tests uv run --locked python` inline helper checks, including two subprocess imports with shifts 0 and 90 | Passed identity, construction/parsing/types, independence, thread visibility, exceptional restoration and exact-once shift checks. |
| `git status --short -- docs tests pyproject.toml implementation-roadmap tools src` | Empty; no product-file changes by this validator. |
| `orca orchestration check --terminal term_3095ac6c-2c86-43e5-b1c9-8cb238fa6c40 --json` at checkpoints | No follow-up messages at the recorded checkpoints. |

Exact focused invocation (repeated with `SMI_TEST_CLOCK_SHIFT_DAYS=90`):

```bash
SMI_TEST_CLOCK_BASE='2026-11-07T07:41:20.903826+00:00' SMI_TEST_CLOCK_SHIFT_DAYS=0 uv run --locked pytest -v -m 'clock_sensitive and not unbound_clock and not process_clock' --tb=short 'tests/test_verification_clock.py' 'tests/test_assistant_enrichment.py::test_only_supported_kb_gaps_offer_proposals_not_model_failures_or_generic_unknowns' 'tests/test_pipeline.py::test_expired_evidence_is_not_read_or_replayed' 'tests/test_task_lineage.py::test_expiry_withholds_current_navigation_without_changing_historical_completion' 'tests/test_monitoring_promotion.py::test_time_expiry_is_enforced_by_independent_kb_reads_before_permission_recovery' 'tests/test_monitoring_promotion.py::test_expired_other_workspace_does_not_block_an_independent_publication_read' 'tests/test_alert_investigations.py::test_kb_policy_expiry_withholds_explanation_even_after_trusted_clock_recovery' 'tests/test_ranked_recommendations.py::test_changed_prepared_inputs_refuse_ranking_after_cost_contention_without_liability[expiry]'
```

An initial ad hoc source-template comparison incorrectly expected rendered `S01` in the template; the corrected comparison substitutes `{{stable-verification-clock}}` and passes. That validator assertion error did not identify a repository defect.

Only this report was written in the repository; test tools may update ignored caches. No prohibited isolation source was opened.

