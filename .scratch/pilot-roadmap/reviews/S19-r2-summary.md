# S19 round 2 summary

Previous head `f1b2749`. Final code head `bf8894b223cd2b7ed1070e5a39cfdf24b80fc24e`. Base `b1f744d27dc1ad14905acaeede913fd83a0e022c`.

## Changes

- **S19-R1-C1:** `src/smi_monitoring/recent/sample.py` catches `OverflowError` in `receipt_projection`:
  - around the `retrieved_at` conversion;
  - around the `elapsed_seconds` range check.

  A stored `elapsed_seconds` integer too large for a float gives `retrieval_bound_seconds: None`. A timezone-aware `retrieved_at` outside the UTC date range gives `metrics_retrieved_at: None`. Each such window has class `incomplete`. `route.instant` and the write paths are unchanged.
- **S19-R1-C2:** `docs/monitoring.md` §Configured quantitative volume assessments. The partial-collection `not_assessable` condition and the `no_change` sentence now state the `distinct-post-volume-live-page-v1` exceptions. Headings are unchanged.
- **S19-R1-C3:** the S19 `interface` sentence changed in three files:
  - `implementation-roadmap/source/plan_source.json`
  - `implementation-roadmap/plan.json`
  - `implementation-roadmap/specs/19-monitoring-depth-and-timing.md`

  It now reads "The live-page versions exist in the owners and are selectable only by a trusted constructor argument; no product composition, configuration, CLI or HTTP path selects them, and product enablement waits for an accepted W02. Installed v1 behavior is unchanged." `build_plan.py` and `write_sequence.py` regenerated the two rendered files, and only that sentence changed. Contract row R92 and constraint 32 were added.
- **S19-R1-C4:** new proof tests only, with no `src/` change. They cover:
  - semantic browser `method_version` form-field and query-parameter refusal;
  - `collection_saturated` in the alert-investigation projection for live-page volume and semantic alerts;
  - refusal of a quantitative-alert kind by the operational packet export.

## Files

- `src/smi_monitoring/recent/sample.py`
- `docs/monitoring.md`
- `implementation-roadmap/source/plan_source.json`
- `implementation-roadmap/plan.json`
- `implementation-roadmap/specs/19-monitoring-depth-and-timing.md`
- `.scratch/pilot-roadmap/contracts/S19-contract.md` (92 rows)
- `.scratch/pilot-roadmap/reviews/S19-constraints.md` (32 constraints)
- `tests/test_s19_r1_fixes.py` (new)
- `tests/test_s19_r1_proofs.py` (new)

## Tests

- **`tests/test_s19_r1_fixes.py`:** 14 cases, which are 4 window cases, 4 pure-function cases and 6 in-range controls. At `c6c69b8`, 8 failed with `OverflowError` and 6 passed. At `ccc2ce9`, all 14 pass.
- **`tests/test_s19_r1_proofs.py`:** 6 tests, all passing on the current code.
- **Full managed pytest at `bf8894b`:** 3327 passed (run `implementor-20261120111310-80238`).
- **Check record `S19-r2`:** valid, exit code 1. The only diagnostics are three `PROTECTED_CHANGE` lines for the S19 AGENTS.md files. The test stages are `not_run`.
- **Static checks:** ruff and `tools/check_docs.py` passed.
