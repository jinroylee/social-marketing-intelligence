# S19 round 1 candidates (merged from hunt-L1..L4)

Review head 357833f91512955861d348f7aefbb26875a8d2d8 (implementation head 94e2ad9). Baseline b1f744d. No votes in this file.
Hunt files: hunt-L1.md, hunt-L2.md, hunt-L3.md, hunt-L4.md. Count: 6 candidates (all proposed MINOR; 0 PRE-EXISTING).

Environment note for voters: `uv` is not on PATH in this session, so `dbtest_lock.sh --managed review` cannot start; no hunter ran a database test. Probes below are pure-function probes run with the main checkout venv Python under `-I`.

---

## C1 — `receipt_projection` raises `OverflowError` on two stored receipt values

- Lenses: L1-1, L2-1, L3-1, L4-1 (four lenses found it independently).
- Proposed severity: MINOR (hunters: MINOR x3, "medium" x1). Reachable only through legacy or hand-edited acquisition JSON; the trusted writer stores a clock value and a route-checked duration.
- PRE-EXISTING: no. `b1f744d:src/smi_monitoring/recent/store.py` `read_window_in_transaction` does not parse `elapsed_seconds` or `retrieved_at`; `git grep receipt_projection b1f744d -- src` has no hit. (The root cause for the date case, `route.instant` catching only ValueError/AttributeError/TypeError, is at the baseline, but the read-time call is new.)
- Location: `src/smi_monitoring/recent/sample.py:36` (`instant(retrieved)` inside a `try` that catches only `EvidenceError`) and `:40` (`math.isfinite(bound)`); called with no guard at `src/smi_monitoring/recent/store.py:343` (`**receipt_projection(row['acquisition'])`). `live_page_sample` (`sample.py:60-73`) calls `receipt_projection`, so it raises too.
- Expected: AC2, contract R16 and R22/R79 (out-of-range or wrong-type `elapsed_seconds`, non-usable `retrieved_at` give `null`, "no exception"); `sample.py:3-4` docstring and `src/smi_monitoring/recent/AGENTS.md:13` ("never raise for legacy or malformed ...").
- Actual: `elapsed_seconds` = JSON integer too large for a float (`10**400`) raises `OverflowError` in `math.isfinite`; `retrieved_at` = aware ISO string whose UTC conversion leaves the datetime range (`9999-12-31T23:59:59-05:00`, `0001-01-01T00:00:00+05:00`) raises `OverflowError` in `astimezone`. Because `read_window_in_transaction` spreads the projection, a window holding such a value cannot be read at all: `read_window`, review window pages, volume `detect/history/notifications` (v1 too), semantic `_inputs`, promotion, context all raise. At baseline these windows read fine.
- Reproduction (lead re-ran it, literal output):
  ```
  $ /Users/makinarocks/workspace/personal/social-marketing-intelligence/.venv/bin/python -I <OUT>/probes-L2/repro1.py
  elapsed_seconds 1000000000000000000000000000000000000000 -> RAISES OverflowError int too large to convert to float
  retrieved_at '9999-12-31T23:59:59-05:00' -> RAISES OverflowError date value out of range
  retrieved_at '0001-01-01T00:00:00+05:00' -> RAISES OverflowError date value out of range
  elapsed_seconds 1e+30 -> {'collection_saturated': False, 'metrics_retrieved_at': '2026-10-28T10:01:00+00:00', 'retrieval_bound_seconds': None}
  elapsed_seconds nan -> {'collection_saturated': False, 'metrics_retrieved_at': '2026-10-28T10:01:00+00:00', 'retrieval_bound_seconds': None}
  ```
  Other probes: `probes-L1/p1.py`, `probes-L3/p1.py`, `probes-L4/p1.py`, `probes-L4/p2.py` (same outputs). Database-level tamper tests prepared but not run: `probes-L2/test_probe_l2.py`, `probes-L3/test_probe_l3_hostile.py`; the unguarded call at `store.py:343` is confirmed by reading.
- All instances: (a) `math.isfinite` on an arbitrarily large int (`sample.py:40`, positive and negative); (b) `astimezone` overflow in `instant()` at `sample.py:36` for offsets that push UTC past year 1 or 9999. No other unguarded parse in `sample.py`.
- Test gap: `tests/test_s19_live_windows.py:148` (R16/R17/R78) uses float `1e30`, `-1`, `20.5`, `True`, strings, lists but no huge int; `:174-188` (R22/R79) has no near-boundary offset.

## C2 — Unscoped v1-only sentences next to the live-page text (docs/monitoring.md, alerts/AGENTS.md)

- Lenses: L3-2, L4-2.
- Proposed severity: MINOR (doc drift that misstates behaviour).
- PRE-EXISTING: no. The sentences exist at b1f744d (`docs/monitoring.md` lines 200, 206, 257; `alerts/AGENTS.md:5`) and were true there; they became wrong only because S19 added versions without scoping them.
- Location and instances (review head):
  1. `docs/monitoring.md:231` "The collection is partial or missing." listed as a `not_assessable` condition. Every live page has `collection_status: partial`, so under the live-page version a `complete_sample` or `saturated_sample` pair is assessable (`recent/store.py:267`, `sample.py`).
  2. `docs/monitoring.md:237` "A valid comparison below the threshold saves `no_change`." Under live-page v1 a valid non-crossing comparison on a saturated detection saves `not_assessable` with comparison `null` (`alerts/store.py:130-131`, R6, R53).
  3. `docs/monitoring.md:288` "A valid result below the threshold is `no_signal`." Under live-page controversy a saturated non-crossing is `succeeded`/`not_assessable`/`collection_saturated` (`semantic/store.py:144-146`, R58).
  4. `docs/monitoring.md:269` "If a window is larger, empty, incomplete ... explicit no-call limitation." A saturated window is not a no-call under the live-page version (AC8).
  5. `docs/monitoring.md:195` "the synthetic uncertainty" and `:200` "an increase signal in the supplied synthetic sample"; live-page stores the AC5 `Sample only: one recent-search page or a synthetic fixture; ...` text.
  6. `src/smi_monitoring/alerts/AGENTS.md:5` "compare only complete compatible nonoverlapping equal-duration samples" and "configured synthetic sample signal"; the paragraph added at `:15` says the live-page evaluator replaces the complete-collection check.
- Expected: AC13, constraint 15 and `CLAUDE.md` "keep docs aligned with the current implementation".
- Reproduction: `git show 357833f:docs/monitoring.md | sed -n '195p;200p;231p;237p;269p;288p'` against the cited code lines. `tests/test_s19_regression_docs.py:91` pins strings and headings only.

## C3 — Roadmap spec and plan still say live-page versions are "registered only when W02 is accepted"

- Lens: L4-3.
- Proposed severity: MINOR (stale statement; possibly a product decision on whether the spec or the contract reading governs).
- PRE-EXISTING: no for the defect, yes for the text. The sentence is unchanged from b1f744d (`git show b1f744d:implementation-roadmap/specs/19-monitoring-depth-and-timing.md` line 35 matches); S19 then registered both versions in constructor allowlists (`alerts/store.py:21,173`, `semantic/method.py:14`), which the contract (AC9) and `docs/monitoring.md:214,290` describe.
- Instances: `implementation-roadmap/specs/19-monitoring-depth-and-timing.md:35`; `implementation-roadmap/plan.json:1057`; `implementation-roadmap/source/plan_source.json:1675`. (`plan.json:1040` "enabled only under an accepted W02" remains true.)
- Reproduction: `git grep -n "registered only when W02" 357833f -- implementation-roadmap`.

## C4 — Contract rows name public paths that the new tests do not exercise (test gap)

- Lens: L1-2.
- Proposed severity: MINOR. The code reads correct for each row; this is missing proof.
- PRE-EXISTING: no (new tests).
- Instances:
  1. R69, semantic side: no test POSTs `/monitoring/semantic-assessments` with an extra `method_version` field. `git grep -n "semantic-assessments" tests/test_s19_*.py` has no output. Handler: `src/smi_review/app.py:506-508` (`form.keys() <= {'csrf','request_id','window_id'}`).
  2. R69, query parameter: `tests/test_s19_live_volume.py:482` asserts `status in {303, 404, 422}`, which accepts a 303 that created an assessment; only the volume version set (`:487`) is then checked.
  3. R33 consumers: quality packet for a volume alert and `smi_monitoring.context` (`AlertInvestigations.investigate`) over live-page alerts are untested (`git grep -n "investigate\|AlertInvestigations" tests/test_s19_*.py` has no output).
  4. R41: `tests/test_s19_live_windows.py:137-146` checks the key set of `read_window` and `read_window_in_transaction` only; `src/smi_monitoring/promotion/store.py:51`, context and quality readers have no S19 test.
  5. R62: the one-token closed-list check is split between `tests/test_s19_live_volume.py:409-424` and `tests/test_s19_live_semantic.py:380-395`, each over a subset of tables/outputs (volume omits semantic tables; semantic omits `monitoring_volume_assessments`, `read_window`, `timeline` and the polling read); constraint 25 asks for the full list.
- Reproduction: the two `git grep` commands above plus the cited lines.

## C5 — Acquisition constants duplicated in `sample.py` with no cross-check test

- Lens: L4-4.
- Proposed severity: MINOR (latent; values agree today). Harness REVIEW.md lists cleanup as not a finding, so voters should judge whether a real consumer/emitter drift risk exists.
- PRE-EXISTING: no (`sample.py` is new).
- Location: `src/smi_monitoring/recent/sample.py:14-17` re-declares `'x-recent-search'`, `'x-recent-search-v1'`, 20 (`MAX_RETRIEVAL_SECONDS`) and `SAMPLE_CLASSES`; emitter is `src/smi_monitoring/polling/route.py:19,23,153` (`MAX_SECONDS = 20`, version literal). Dependency direction (polling imports recent) forbids an import. A change in the emitter would silently turn live windows `incomplete` or null the bound.
- Reproduction: `git grep -n "MAX_SECONDS\|MAX_RETRIEVAL_SECONDS" 357833f -- src tests` (no test compares the pairs).

## C6 — One changed sentence in `docs/costs.md` exceeds the documentation writing rule

- Lens: L4-5.
- Proposed severity: MINOR (style-level; constraint 28 says a finding cites the sentence).
- PRE-EXISTING: no for the new text; the base sentence (`b1f744d:docs/costs.md:289`) was shorter: "Its cost operation records the human monitoring operator who started it, method `bounded-quality-controversy-v1`, the configured scope and rates, and the final token usage."
- Location: `docs/costs.md:289` "Its cost operation records the human monitoring operator who started it, the selected method version (`bounded-quality-controversy-v1` in the product; the implemented `bounded-quality-controversy-live-page-v1` is not enabled), the configured scope and rates, and the final token usage." 35 words, parenthesis with a semicolon, three ideas.
- Expected: constraint 15 and the repository documentation rule (ASD-STE100, short sentences).
- Reproduction: `git show 357833f:docs/costs.md | sed -n '289p' | wc -w`.

---

## Probe lists of the lenses (what was checked and found clean)

- L1: AC1-AC13 and rows R1-R91 traced against code and tests; sample rule, live-page volume and controversy, version selection and pinning, v1 unchanged, docs and ADR wording. No other defect.
- L2: Pure probes of `receipt_projection`/`live_page_sample` over naive, date-only, full-width-digit, lowercase-z, leading-space, 100000-char, bytes, NUL-suffixed `retrieved_at`; NaN, inf, -0.0, 20, 20.0000001, bool, str, negative `elapsed_seconds`; `pagination_remaining` 1/"true"/None; non-dict acquisition and coverage; deep nesting. All `None`/`incomplete`/`not_live` except C1. Evaluator rows R10, R52-R54, R74, R87, R88; constructors reject hostile `method_version`; no text matching added.
- L3: Every `read_window*` caller and every `QuantitativeAlerts(`/`SemanticAlerts(` construction (all omit `method_version`: `smi_review/app.py:121-122`, `context/store.py:34-35`, `monitoring/store.py:47-48`, `review/quality/store.py:48`); v1 `_evaluate` unchanged; model input and `input_digest` do not gain the new keys; schema CHECK lists accept new codes; request-ID reuse across versions conflicts.
- L4: every new literal grepped across emitters and consumers; notification strings R36/R37/R38/R66 and AC5 `uncertainty` match docs; unknown-version handling agrees; CLAUDE.md symlinks intact; ADR 0019/0023 not in diff; W02 Status line unchanged; draft marked not accepted; constraint 26 (no freshness claim) holds; the `alert_views.py:35` lower-bound display is S20 scope (constraint 24), not reported.
