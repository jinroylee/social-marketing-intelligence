# Hunt L3 (composition and regression), S19 round 1

Review head 357833f (implementation 94e2ad9), baseline b1f744d. Findings: 2 (both MINOR).

What I read and compared against `git show b1f744d:` / the diff: `alerts/store.py` (`_comparability`, `_evaluate` v1, `_evaluate_live_page`, `_read`, `notifications`, `_message`, constructor), `semantic/method.py` (`eligible`, `saturation`, `method_document`, `context`), `semantic/store.py` (`detect`, `_read`, `notifications`), `recent/sample.py`, `recent/store.py` (`read_window_in_transaction`, `save_collection_in_transaction`), `polling/route.py` (receipt shape), every `read_window` / `read_window_in_transaction` caller under `src/` (alerts, semantic, promotion, `smi_review/app.py`, `recent_views`, context, quality), every `QuantitativeAlerts(` / `SemanticAlerts(` construction under `src/`, both schema.sql CHECK lists, docs diff, AGENTS.md diff, ADR 002 diff.

Checked and found consistent (no finding): all five src constructions (`smi_review/app.py:121-122`, `context/store.py:34-35`, `smi_monitoring/store.py:47-48`, `quality/store.py:48`) omit `method_version`; v1 `_evaluate` is byte-for-byte the old body with `_comparability` extracted (same limitation order and sort); the semantic model input (`context`) uses an explicit key list so the three projections do not reach the model input or `input_digest`; promotion, context and quality consume only explicit keys or ids, and `recent_views.window` renders explicit keys, so the three new window keys change no existing rendering; DB `outcome` CHECK list is unchanged and `reason`/`limitations` are free-form, so `collection_saturated` and `method_version_unsupported` violate no code list; v1 notification text, v1 method documents and the cost-operation `method` value for the default owner are unchanged; request-ID reuse across versions conflicts because the method document (with `version`) is inside the pair/assessment digest.

Environment note: the managed database wrapper could not start (`uv: command not found` inside `dbtest_lock.sh`); a direct invocation of `tools/manage_role_worktrees.py` with the venv Python was refused by the permission classifier, and I did not work around it. So finding 1 is reproduced on the public pure function `receipt_projection`, whose output `read_window_in_transaction` spreads without a guard (`src/smi_monitoring/recent/store.py:343`). The DB-backed probe I prepared is `probes-L3/test_probe_l3_hostile.py` (not run).

## S19-R1-L3-1  [edge-case C3.3 / C3.5, class d: hostile stored receipt; behaviour-change]  MINOR

- Location: `src/smi_monitoring/recent/sample.py:36` (`instant(retrieved).isoformat()` inside a `try` that catches only `EvidenceError`) and `src/smi_monitoring/recent/sample.py:40` (`math.isfinite(bound)`); called unguarded from `src/smi_monitoring/recent/store.py:343`.
- Expected: AC2 / R16 / R22 / R79: out-of-range or wrong-type stored `elapsed_seconds` and `retrieved_at` give `null` and "no exception"; the function docstring and `src/smi_monitoring/recent/AGENTS.md` (S19 paragraph) say the projections "never raise for legacy or malformed JSON". AC3 / constraint: the read must not change for any stored window.
- Actual: two stored values raise `OverflowError` instead of returning `None`:
  - an integer `elapsed_seconds` too large for a float (JSONB numeric holds it; psycopg returns a Python int): `math.isfinite(10**400)` raises.
  - a `retrieved_at` whose UTC conversion leaves the date range (`'0001-01-01T00:00:00+05:00'`, `'9999-12-31T23:59:59-05:00'`): `instant()` catches `ValueError`, `AttributeError`, `TypeError` only, so `astimezone` raises `OverflowError`.
  Because `read_window_in_transaction` spreads the projection, such a window can no longer be read at all, so every pre-existing consumer fails on it, including v1 paths that never use the new keys: `RecentMonitoring.read_window` (and the review window page), `QuantitativeAlerts._windows` (`detect`, `read_assessment`, `read_alert`, `history`, `notifications`, so one bad window breaks the whole volume history and the inbox), `SemanticAlerts._inputs`, and `MonitoringPromotion.promote`. At base these windows read fine (the old read function never parsed these fields).
- Reproduction (pure function; literal output):
  `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.venv/bin/python -I probes-L3/p1.py` (from the tree root, script `probes-L3/p1.py` under the OUT directory) printed
  ```
  huge int elapsed RAISED OverflowError int too large to convert to float
  retrieved min-year with +offset RAISED OverflowError date value out of range
  retrieved max-year with -offset RAISED OverflowError date value out of range
  retrieved Z-suffix upper {'collection_saturated': False, 'metrics_retrieved_at': None, 'retrieval_bound_seconds': 0.25}
  ```
  Test gap: `tests/test_s19_live_windows.py:148` (R16/R17/R78) covers `1e30`, `-1`, `True`, strings, lists; `:177-188` (R22/R79) covers listed timestamp strings. Neither contains an int beyond float range or a timestamp that overflows on UTC conversion.
- Reachability note: the stored `acquisition` is written by trusted code from a real clock, so only legacy or hand-edited rows can hold these values. The spec's own hostile-content rows use the same route (test-only SQL), which is why this is MINOR.
- Instances of the class: (a) `math.isfinite` on an arbitrarily large int, line 40; (b) `astimezone` overflow in `instant`, line 36. `live_page_sample` (its call to `receipt_projection`) calls `receipt_projection`, so it raises for the same inputs and the `incomplete` class is never reached. No other unguarded parse exists in `sample.py` (`type(...) is int` checks are safe).
- Fix direction (not required by this report): catch `OverflowError` in both places, or use `type(bound) is int` range-compare before `isfinite`.

## S19-R1-L3-2  [behaviour-change doc drift, class f: docs state behaviour the code no longer has]  MINOR

- Location: `docs/monitoring.md:228-237` (volume section) and `docs/monitoring.md:288` (controversy section); also `docs/monitoring.md:269`.
- Expected: AC13 and the REVIEW.md rule "docs ... that state behaviour the code no longer has". The S19 paragraphs (lines 214-226, 290-300) introduce the live-page versions, but the older unqualified rules that follow them were not scoped to v1.
- Actual (all instances):
  - `docs/monitoring.md:231` "The assessment saves `not_assessable` ... The collection is partial or missing." Every live page has `collection_status: partial` (`recent/store.py:267`: live `declared_coverage` is `partial`), so under the live-page version a `complete_sample` live pair is assessable, which this unscoped list contradicts.
  - `docs/monitoring.md:237` "A valid comparison below the threshold saves `no_change`." Under the live-page version a valid but non-crossing comparison with a saturated detection saves `not_assessable` with comparison `null` (`alerts/store.py:130-131`, R6, R53).
  - `docs/monitoring.md:288` "A valid result below the threshold is `no_signal`." Under the live-page version a valid non-crossing result on a saturated window is `succeeded` / `not_assessable` / `collection_saturated` and never `no_signal` (`semantic/store.py:144-146`, R58).
  - `docs/monitoring.md:269` "If a window is larger, empty, incomplete ... the method saves an explicit no-call limitation." Under the live-page version a saturated window is not a no-call limitation (AC8).
  Each sentence is true for v1 only, but the text sits after (or before) the live-page paragraphs and names no version, so a reader of the volume or controversy section gets contradictory rules.
- Reproduction: read the cited lines at the review head (`git show 357833f:docs/monitoring.md | sed -n '228,237p;269p;288p'`) against `src/smi_monitoring/alerts/store.py:130-131` and `src/smi_monitoring/semantic/store.py:144-146`. The doc test `tests/test_s19_regression_docs.py:91` pins strings and headings only, so it cannot catch this.
- Fix direction: add "In v1" (or "Without the live-page version") to the four sentences.

## Probes run

- `probes-L3/p1.py` (pure `receipt_projection`, hostile `elapsed_seconds` and `retrieved_at`): output above.
- Static diff of every changed function against base for v1 paths, plus a grep of all callers and constructions listed at the top.
- Not run: any database test (see environment note).
