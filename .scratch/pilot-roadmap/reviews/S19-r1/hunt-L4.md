# Hunt L4 (contracts and drift), S19 review round 1

Review HEAD 357833f, implementation head 94e2ad9, baseline b1f744d. Lens question: do the things that must agree, agree?

## Probes run (all read-only)

- `git diff b1f744d HEAD -- src docs implementation-roadmap` read in full (code, docs, ADR draft, three AGENTS.md).
- `git grep` of every new literal across `src`, `docs`, `implementation-roadmap` (excluding tests): `collection_saturated`, `method_version_unsupported`, `saturated_sample`, `complete_sample`, `lower_bound`, `exact`, `detection_count_bound`, both live-page version strings, `unsupported_volume_method_version`, `unsupported_controversy_method_version`. Emitters are `alerts/store.py`, `semantic/method.py`, `semantic/store.py`, `recent/sample.py`. Consumers checked: `alert_views.py`, `semantic_views.py`, `recent_views.py`, `context/store.py`, `quality/store.py`. No consumer keeps a closed code list that misses a new literal. The registry matches the docs for the notification strings of R36, R37, R38 and R66 and for the `uncertainty` string of AC5.
- `git grep "QuantitativeAlerts(\|SemanticAlerts("` over `src`: `smi_review/app.py:121,122`, `context/store.py:34,35`, `monitoring/store.py:47,48` and `quality/store.py:48` all omit `method_version`. Constraint 1 holds. No env var, config key, CLI flag or form field names `method_version`.
- Symlinks `src/smi_monitoring/{recent,alerts,semantic}/CLAUDE.md -> AGENTS.md` are intact. ADR 0019 and ADR 0023 are not in the diff. W02 Status line unchanged. The draft section is marked "drafted, not accepted".
- Probe scripts `probes-L4/p1.py` and `probes-L4/p2.py` (run with `python -I` from `/private/tmp`, no database).
- Checked the cost operation `method` field: `text()` allows 200 characters, the new version string has 40. Checked the `semantic/store.py` `_read` and `_current` calls of `eligible(window)` (default v1): they test only `source_support_unavailable`, so the version default is harmless.

## S19-R1-L4-1 — `receipt_projection` and `live_page_sample` raise on malformed stored JSON, against the code docstring, AGENTS.md and AC2

- Class: doc-drift (a stated invariant that the code does not have). Severity: medium.
- Location: `src/smi_monitoring/recent/sample.py:36-41` (`receipt_projection`) and `:60-73` (`live_page_sample`, which calls it).
- Expected: `sample.py:3-4` docstring "never raise for legacy or malformed values"; `src/smi_monitoring/recent/AGENTS.md` (added paragraph) "never raise for legacy or malformed JSON"; AC2 and R22/R79 "no exception"; R16 `1e30` gives `null`. Out-of-range values give `null`.
- Actual: two stored values raise `OverflowError`.
  - `elapsed_seconds` as a JSON integer too large for a float. `math.isfinite(10**400)` raises.
  - `retrieved_at` whose UTC conversion leaves the datetime range. `instant()` (`recent/route.py:23-30`) catches only `ValueError`, `AttributeError` and `TypeError`, so `astimezone` raises `OverflowError` and `receipt_projection` does not catch it.
- Effect: `read_window`/`read_window_in_transaction` return the projection for every read, so one such stored window makes its own read raise. The volume `_read`, `history()`, the semantic `detect` and `read` paths and the context and promotion readers call it for each window, so they raise too. A volume `history()` that lists a row for such a window raises for the whole list. JSONB stores 400-digit integers. The route validates `elapsed_seconds <= 20`, so only legacy or hand-edited rows reach this state. It is a hostile-stored-content gap.
- Reproduction (`probes-L4/p1.py`, `probes-L4/p2.py`):

```
1e30 float {'collection_saturated': False, 'metrics_retrieved_at': '2026-10-28T10:01:00+00:00', 'retrieval_bound_seconds': None}
10**400 int RAISES OverflowError int too large to convert to float
-10**400 RAISES OverflowError int too large to convert to float
live_page_sample RAISES OverflowError int too large to convert to float
9999-12-31T23:59:59-01:00 RAISES OverflowError date value out of range
0001-01-01T00:00:00+01:00 RAISES OverflowError date value out of range
```
- Instances: (a) integer `elapsed_seconds` of 10**400 or -10**400; (b) `retrieved_at` `9999-12-31T23:59:59-01:00` and `0001-01-01T00:00:00+01:00`. No test in `tests/test_s19_*` covers either (the R16 rows use `1e30`, `-1`, `20.5`, `true`).

## S19-R1-L4-2 — v1-only sentences in `docs/monitoring.md` and `alerts/AGENTS.md` now read as general rules next to the live-page text

- Class: doc-drift. Severity: low.
- Locations and instances:
  - `docs/monitoring.md:231` "The collection is partial or missing." is in the list of conditions under which "the assessment saves `not_assessable`". This list follows the live-page paragraphs (`:214-226`) and applies the live-page method to nothing in particular. For the live-page version a live window has `coverage.collection_status: partial` by definition (`sample.py` requires `partial`). A `complete_sample` or `saturated_sample` live window is assessable. The sentence is true only for v1 and for offline windows.
  - `docs/monitoring.md:195` "the synthetic uncertainty" (list of stored items) and `:200` "It is an increase signal in the supplied synthetic sample." For the live-page version the stored `uncertainty` text is `Sample only: one recent-search page or a synthetic fixture; ...` (`alerts/store.py:18`, `:224` in the docs), and the sample can be a live page.
  - `src/smi_monitoring/alerts/AGENTS.md:5` "compare only complete compatible nonoverlapping equal-duration samples" and "Threshold crossing is a configured synthetic sample signal". The new paragraph at `:15` says the live-page evaluator replaces the complete-collection check, so the earlier sentence is no longer true of this module.
- Expected: AC13 "describe ... both live-page versions"; `CLAUDE.md` "keep `docs/` aligned with ... the current implementation".
- Actual: the older sentences are unqualified. A reader of the volume section or AGENTS.md line 5 learns the opposite of the live-page rule.

## S19-R1-L4-3 — roadmap spec and plan still say the live-page versions are "registered only when W02 is accepted"

- Class: doc-drift. Severity: low.
- Locations: `implementation-roadmap/specs/19-monitoring-depth-and-timing.md:35`, `implementation-roadmap/plan.json:1057`, `implementation-roadmap/source/plan_source.json:1675`.
- Expected: the contract (header and AC9, plan-gate decision) and `docs/monitoring.md:214,290` say both versions are implemented and selectable by trusted owner construction, and not enabled in product composition.
- Actual: `alerts/store.py:21,173` and `semantic/method.py:14` register both strings in the constructor allowlist now, regardless of W02. The spec/plan sentence is stale, and the diff touches no file that restates it. The plan `config` line (`plan.json:1040`, "enabled only under an accepted W02") is still true. The files are generated from `source/` and the contract set the new reading, so this is a one-line follow-up.
- Instances: the three lines above.

## S19-R1-L4-4 — duplicated acquisition constants in `sample.py` with no cross-check

- Class: registry-drift (latent, values agree today). Severity: low.
- Location: `src/smi_monitoring/recent/sample.py:14-16` vs `src/smi_monitoring/polling/route.py:19,23,153`.
- Expected: the emitter and the consumer of `acquisition.route`, `acquisition.version` and the 20-second bound agree (catalog C5).
- Actual: `sample.py` re-declares `'x-recent-search'`, `'x-recent-search-v1'` and `20` (`MAX_RETRIEVAL_SECONDS`), while the emitter writes literals `ROUTE`, `'x-recent-search-v1'` (`route.py:153`) and `MAX_SECONDS = 20` (also stored as `sampling.max_seconds`). The dependency direction (polling imports recent) forbids an import, so a value change in the emitter would silently turn every live window `incomplete` or null the bound. No test compares the three pairs (`git grep "MAX_SECONDS\|MAX_RETRIEVAL_SECONDS" tests` is empty). `SAMPLE_CLASSES` (`sample.py:17`) has no reader.
- Instances: route string, version string, seconds bound.

## S19-R1-L4-5 — one changed sentence in `docs/costs.md` exceeds the STE100 length rule

- Class: doc-drift (writing rule, constraints 15 and 28). Severity: low.
- Location: `docs/costs.md:289`, sentence "Its cost operation records the human monitoring operator who started it, the selected method version (`bounded-quality-controversy-v1` in the product; the implemented `bounded-quality-controversy-live-page-v1` is not enabled), the configured scope and rates, and the final token usage." It has 35 words and holds a parenthesis with a semicolon. The base sentence had about 25.
- Expected: short sentences, one idea each (ASD-STE100 per `docs/` writing rule).
- Actual: three ideas in one sentence. I counted the other changed sentences in `docs/monitoring.md` and the draft ADR section. The draft paragraph at `implementation-roadmap/decisions/002-x-metric-measurement-time.md:49` is at 26 words, and I report no others.

## Checked and found consistent

- Message strings in `alerts/store.py:_message` and `semantic/store.py` (`SATURATED_MESSAGE_SUFFIX`) equal R36, R37, R38 and R66 byte for byte. The docs quote the same fragments.
- `docs/monitoring.md:153-166` (projection and sample rule conditions) match `sample.py` condition by condition, including `returned_records == scanned_records` and the 0 to 20 bound.
- The semantic limitation order is unchanged. `collection_saturated` is appended at claim time and is the finalization `reason` only for a succeeded non-crossing result, as in docs `:296-297`.
- Unknown stored version: volume gives `current_support: unavailable` and `method_version_unsupported` with no comparison. Semantic gives `usable: false` plus `method_version_unsupported`. Both agree with docs `:226` and `:299` and with the contexts that check `current_support` and `usable` (`context/store.py:78,102`).
- W02 draft restates the three rules in the order of the W02 Question, limits them to the new versions, keeps v1 and history unchanged, and states the upper-bound-only rule. ADR 0019 and 0023 hashes are asserted by `tests/test_s19_regression_docs.py`.
- Constraint 26: S19-added sentences deny freshness and give no earliest time (searched `docs/monitoring.md`, the three AGENTS.md files and the draft for `earliest`, `no earlier`, `fresh`).
- Out of scope per constraint 24 and not reported: `alert_views.py:35` prints `2 → 10 distinct X posts` for a lower-bound detection without a qualifier. S20 owns the HTML labels.
