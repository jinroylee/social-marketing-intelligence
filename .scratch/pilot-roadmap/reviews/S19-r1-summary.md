# S19 round 1 summary

Base `b1f744d27dc1ad14905acaeede913fd83a0e022c`. Implementation head `94e2ad94f7f4268d241c3dcf62acaeb93c4efa47` on integration/pilot-roadmap.

## Files

Product code:
- `src/smi_monitoring/recent/sample.py` (new): `receipt_projection(acquisition)` and `live_page_sample(window)`.
- `src/smi_monitoring/recent/store.py`: `read_window_in_transaction` (and so `read_window`) returns `collection_saturated`, `metrics_retrieved_at` and `retrieval_bound_seconds`.
- `src/smi_monitoring/recent/__init__.py`: exports `live_page_sample`.
- `src/smi_monitoring/alerts/store.py`: the `method_version` constructor argument, `method_document`, the live-page evaluator, stored-version dispatch in reads, and notification message selection.
- `src/smi_monitoring/semantic/method.py`: `LIVE_PAGE_VERSION`, a version-aware `method_document` and `eligible`, and the new `saturation`.
- `src/smi_monitoring/semantic/store.py`: the `method_version` constructor argument, the stored saturation limitation, saturated non-crossing finalization, the cost-operation version, the stored-version check in reads, and the saturated notification suffix.

Documentation:
- `docs/monitoring.md`: receipt projections and the sample rule (§Reopen and lifecycle); both live-page versions (volume and controversy sections); the replaced sentence in §Gated periodic live recent X. Headings unchanged.
- `docs/costs.md`: one sentence on the recorded method version.
- `implementation-roadmap/decisions/002-x-metric-measurement-time.md`: new section "Drafted amendment (not accepted)". Status line unchanged.
- `src/smi_monitoring/{recent,alerts,semantic}/AGENTS.md`: one added paragraph each (protected paths); CLAUDE.md symlinks unchanged.

Tests (new files only; no existing test file changed):
- `tests/live_x_support.py`
- `tests/test_s19_live_windows.py`
- `tests/test_s19_live_volume.py`
- `tests/test_s19_live_semantic.py`
- `tests/test_s19_regression_docs.py`

Unchanged: ADR 0019 and ADR 0023; all `schema.sql` files; `polling/`, `smi_review/`, CLI, configuration and `/api/v1`.

## Behaviour

- **Window projections.** Window reads return three projections:
  - `collection_saturated`: the stored boolean `pagination_remaining`.
  - `metrics_retrieved_at`: the stored timezone-aware `retrieved_at`, normalized to UTC.
  - `retrieval_bound_seconds`: the stored finite `elapsed_seconds`, from 0 to 20 inclusive.

  Any other value gives `None`. Offline windows give `None` for all three.
- **Sample rule.** `live_page_sample(window)` returns `not_live` for an offline window. A live window is `incomplete` unless all of these hold:
  - version `x-recent-search-v1` and `synthetic` false;
  - declared coverage and collection status both `partial`;
  - all three projections recorded;
  - zero withdrawn and zero unassessable records;
  - `record_limit_reached` false;
  - `returned_records` equal to `scanned_records`.

  A page that meets them is `saturated_sample` when `collection_saturated` is true, otherwise `complete_sample`.
- **Volume version selection.** `QuantitativeAlerts` accepts `method_version` `distinct-post-volume-v1` (default when omitted) or `distinct-post-volume-live-page-v1`. Any other value raises `unsupported_volume_method_version` in the constructor.
- **Live-page volume evaluator.** It uses the v1 comparability checks plus the sample rule:
  - `collection_saturated` is in the limitations exactly when an assessed window is `saturated_sample`.
  - A saturated baseline gives `not_assessable`.
  - A saturated detection gives `significant_change` only on a crossing, with `detection_count_bound: 'lower_bound'`; otherwise `not_assessable` with comparison `null`.
  - A complete sample gives `detection_count_bound: 'exact'`.
  - The uncertainty text is the exact AC5 string.
  - Notification messages follow the stored `synthetic` value.
- **Volume reads.** Reads evaluate each row by its stored version. An unknown version gives `method_version_unsupported`, `comparison: null`, `current_support: 'unavailable'` and the fallback message. Nothing is written.
- **Controversy version selection.** `SemanticAlerts` accepts `method_version` `bounded-quality-controversy-v1` (default when omitted) or `bounded-quality-controversy-live-page-v1`. Any other value raises `unsupported_controversy_method_version` in the constructor.
- **Live-page controversy.**
  - The sample rule replaces the complete-collection no-call check.
  - For a saturated sample, `collection_saturated` is stored in the limitations at claim time.
  - A saturated sample with no installed no-call limitation makes one model call.
  - A saturated non-crossing gives `succeeded` / `not_assessable` / `collection_saturated`.
  - A saturated crossing notification ends with `Counts are lower bounds; more provider results were not collected.`
  - The cost operation `method` is the selected version.
  - An unknown stored version gives `usable: false` and `method_version_unsupported` and clears no judgment.
- **Product composition.** No owner construction under `src/` passes `method_version`. The review application uses v1.

## Tests

- **New tests:** 87 functions (178 cases with parameters) across the four new modules.
- **Focused run:** the new modules together with the existing recent, live, quantitative, semantic, alert-investigation and promotion suites gave 330 passed.
- **Full Python suite:** 3307 passed in 3113 s (run `implementor-20261120094805-15398`, child exit 0, source `94e2ad9`).
- **Environment:** real PostgreSQL through the managed implementor binding, simulated HTTPS and simulated model I/O. No live provider call was made.
- **Check record:** `S19-r1` is `valid: true`, `exit_code: 1`. The only diagnostics are three `PROTECTED_CHANGE` lines for the three AGENTS.md files. Its Python and Node stages are `not_run`.
