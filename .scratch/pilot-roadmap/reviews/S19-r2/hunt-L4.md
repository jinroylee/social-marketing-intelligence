# S19 round 2 - lens L4 (contracts and drift) - hunt findings

Head 3cee82b (code head bf8894b). Scope: `git diff f1b2749 HEAD` (7 files) plus the round-1 classes over `b1f744d..HEAD`.

## S19-R2-L4-1 - doc-drift - MINOR

Location: `docs/monitoring.md:232` and `docs/monitoring.md:233` (list opened at line 228, §Configured quantitative volume assessments). Code: `src/smi_monitoring/alerts/store.py:104-129` (`_evaluate_live_page`) and `src/smi_monitoring/recent/sample.py:51-79` (`live_page_sample`).

Class: the round-1 accepted class (b), "a v1-only `not_assessable` rule stated without naming the version, next to live-page text". The correction scoped only bullet 1 (line 231) and the `no_change` sentence (line 237). The two bullets directly after it are still unscoped, in the same list, under the same lead-in ("The assessment saves `not_assessable` ... in these conditions", line 228), which applies to both versions.

Expected: the doc must give the right rule for `distinct-post-volume-live-page-v1`, as bullet 1 now does. The contract and the doc itself (lines 216-224) say the live-page version "replaces only the complete-collection rule" and that an unsaturated or saturated live sample is assessable. Round-1 C2 asked that each unscoped v1-only condition in lines 228-237 be scoped to v1 or given the live-page exception.

Actual:
- Line 232 "The sample is truncated." The live-page version assesses a saturated sample, which is a truncated sample (one page of more provider results). A saturated detection that crosses both thresholds gives `significant_change` with an alert. The doc line lists truncation as a condition that saves `not_assessable` with no alert.
- Line 233 "The eligibility or the capture times are unknown." Every live window has unknown capture times (the observations' `captured_at` is `None`; the receipt time is only an upper bound). Under the live-page version such a window is assessable and gives `significant_change` or `no_change`. The doc line lists unknown capture times as a condition that saves `not_assessable`.

Reproduction (probe in my scratch dir; real PostgreSQL via the managed wrapper; builds live pairs with the S19 test builders, assesses with `LIVE` = `distinct-post-volume-live-page-v1`):

```
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -m pytest -p no:cacheprovider -s -q /private/tmp/claude-501/l4r2/test_probe_vol.py -k probe
```

Literal output (trimmed to the relevant keys):

```
CAPTURED [None, None, None] cov {... 'collection_status': 'partial', ... 'record_limit_reached': False, ...} proj False 2026-10-28T10:01:00+00:00
RESULT significant_change []
RESULT2 significant_change ['collection_saturated']
1 passed, 1 warning in 2.98s
```

`CAPTURED [None, None, None]` shows unknown capture times; `RESULT` shows an unsaturated live pair assessed (line 233 says this is `not_assessable`); `RESULT2` shows a saturated, truncated detection that crosses the thresholds as `significant_change` (line 232 says this is `not_assessable`).

New evidence compared with round-1 C2: C2 named only lines 231 and 237; it did not list lines 232-233 as excluded (its exclusion list was 195, 200, 269, 288 and the AGENTS.md sentence). The probe above shows these two bullets are wrong for the live-page version in the same way. Fix: scope both bullets to `distinct-post-volume-v1` or add the live-page exception (for example, "Under `distinct-post-volume-live-page-v1`, a saturated sample is assessable as a lower bound, and unknown capture times alone do not make a live window not assessable").

Every instance found: `docs/monitoring.md:232`, `docs/monitoring.md:233`. No other unscoped v1-only `not_assessable` or `no_change` rule found in `docs/monitoring.md`, `docs/user-guide.md`, `docs/architecture.md` or the three owner AGENTS.md files (the `docs/user-guide.md:799` and `docs/architecture.md:178` sentences describe the installed default and do not mention the live-page version).

## Other probes run (no candidate)

- (a) Totality of receipt values. Pure-function fuzz of `receipt_projection` and `live_page_sample` (script `/private/tmp/claude-501/l4r2/fuzz.py`, run with the review environment's python, `-I`): 6 acquisition fields x 38 values (None, bool, 0, -0.0, 20.0000001, 21, -1, 10**400, -10**400, 10**308, 1e308, inf, nan, strings, lists, dicts, out-of-range aware times such as `9999-12-31T23:59:59-05:00`, `0001-01-01T00:00:00+23:59`, `+99:00`, null byte, 10000-character string) x 2 bases, plus non-dict acquisition and coverage (None, list, str, int, dict). Output: `done raises= 0`. Every other reader of the stored fields goes through `receipt_projection` (`recent/store.py:343` for `read_window` and `read_window_in_transaction`; `git grep` shows no other reader of `retrieved_at`, `elapsed_seconds` or `pagination_remaining` under `src` except the write path `polling/`, which constraint 30 leaves unchanged).
- (c) Roadmap sentence. `git grep -n "registered only when W02" -- implementation-roadmap` gives no match. `git diff f1b2749 HEAD -- implementation-roadmap` shows exactly one changed line in each of `source/plan_source.json`, `plan.json`, `specs/19-monitoring-depth-and-timing.md`, each only the `interface` sentence. No other copy of the old sentence exists (`traceability.*`, `decisions/002`, README, specs 20-32 checked). The new sentence matches R92 and constraint 32 character for character. "Live-page method versions are enabled only under an accepted W02." is unchanged in `plan.json` and the spec.
- (d) Test strength. `tests/test_s19_r1_fixes.py` asserts the affected projection is `None`, the other projection and `collection_saturated` are not `None`, the sample class is `incomplete`, through both read paths; it fails on the old code (8 fail at c6c69b8 per the summary). `tests/test_s19_r1_proofs.py::test_r69...`: I re-ran the query-parameter POST alone: status 303, history holds exactly one `bounded-quality-controversy-v1` row, 0 model calls, so the assertion is not vacuous. `test_r33_volume...` uses invented kind names for the refusal, but `smi_review/quality/store.py:84,120` shows the closed kind set is `answer`, `recommendation`, `semantic_alert`, so the refusal proves the absence of a volume-packet kind; the semantic packet is covered by `tests/test_s19_live_semantic.py:365-377`.
- (e) Regression check by reading: the `sample.py` change adds only `except OverflowError` branches; in-range values keep their projection (6 control cases). New sentences in `docs/monitoring.md` are 19 words or fewer. Code and docs agree on the live-page `not_assessable` + `collection_saturated` result for a saturated non-crossing detection (`alerts/store.py:125-126`).
- Registry check of code lists: method versions and `method_version_unsupported` emitters and consumers (`alerts/store.py:15-17,241`, `semantic/method.py:11-13`, `semantic/store.py:164,181`) match docs/monitoring.md; no consumer outside `smi_monitoring` lists method names.
- Guard: no diagnostics beyond the expected PROTECTED_CHANGE lines were observed; I ran no guard.
