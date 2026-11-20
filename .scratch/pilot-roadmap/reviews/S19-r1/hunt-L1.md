# S19 round 1, hunter L1 (spec intent): findings

Review head 357833f (implementation 94e2ad9, base b1f744d). Two candidates, both MINOR. No acceptance criterion fails and no row R1-R91 was found wrong in the code that I traced.

## S19-R1-L1-1 | spec-intent / hostile stored content | MINOR

- Location: `src/smi_monitoring/recent/sample.py:36` (`instant(retrieved)`), `src/smi_monitoring/recent/sample.py:40` (`math.isfinite(bound)`), called without a guard at `src/smi_monitoring/recent/store.py:343` (`**receipt_projection(row['acquisition'])`). Root cause for the first case: `src/smi_monitoring/recent/route.py:29` (`instant` catches only ValueError, AttributeError, TypeError; PRE-EXISTING).
- Expected: AC2 says any stored value that is not a timezone-aware timestamp / not a finite number from 0 to 20 gives `null`. Contract R22 says "`metrics_retrieved_at: null` for each; no exception". The module docstring (`sample.py:4`) and `src/smi_monitoring/recent/AGENTS.md:13` state that the projections "never raise for legacy or malformed JSON". Constraint 4 and AC3 treat the read as a pure projection.
- Actual: two stored values make `receipt_projection` raise `OverflowError`, so `read_window`, `read_window_in_transaction`, every volume/semantic read and `history` that reads that window raise instead of returning `null`.
  1. `elapsed_seconds` = a very large JSON integer (for example 10**400): `math.isfinite(int)` raises before the range test.
  2. `retrieved_at` = a timezone-aware string that overflows on conversion to UTC (for example `0001-01-01T00:00:00+05:00` or `9999-12-31T23:59:59-05:00`): `datetime.astimezone` raises `OverflowError`, which `instant` does not convert to `EvidenceError`, so the `except EvidenceError` at `sample.py:37` does not catch it.
- Reachability: only through stored acquisition JSON that the trusted save port does not validate (`save_collection_in_transaction` stores the acquisition as given, `store.py:236`). The installed poll path writes a clock value and a route-checked duration, so normal polling cannot produce it. This is why it is MINOR. The class is "stored receipt content that is hostile or unusual", brief class (d).
- Reproduction (pure function, no database; the function is the one that `read_window_in_transaction` calls):

  ```
  $ /Users/makinarocks/workspace/personal/social-marketing-intelligence/.venv/bin/python -I \
      /Users/makinarocks/smi-h2/outputs/review/0b19341ce8504c74b34948ea7b04968d/dispatches/S19-r1-review/probes-L1/p1.py
  hugeint RAISED OverflowError int too large to convert to float
  year1 +offset RAISED OverflowError date value out of range
  year9999 -offset RAISED OverflowError date value out of range
  nonstr {'collection_saturated': False, 'metrics_retrieved_at': None, 'retrieval_bound_seconds': 0.5}
  negzero {'collection_saturated': False, 'metrics_retrieved_at': '2026-10-28T10:01:00+00:00', 'retrieval_bound_seconds': -0.0}
  bigstr {'collection_saturated': False, 'metrics_retrieved_at': None, 'retrieval_bound_seconds': 0.5}
  ```

  The probe builds `{'route': 'x-recent-search', 'pagination_remaining': False, 'elapsed_seconds': 0.5, 'retrieved_at': '2026-10-28T10:01:00+00:00'}` and overrides one key per case.
- Test gap that let it pass: `tests/test_s19_live_windows.py:148` (R16/R17/R78 list: 1e30, -1, 20.5, True, '0.25', ... but no huge integer) and `:174` (R22/R79 list: no year-boundary offset). Both lists use a float 1e30 only, which `math.isfinite` accepts.
- Other instances of the class: none found. `live_page_sample` itself (`sample.py:55-67`) is guarded by `type(...) is int` checks and does not raise for non-dict `coverage`, missing keys or wrong types.
- Note: the docs claim ("never raise") is itself part of the drift: `src/smi_monitoring/recent/AGENTS.md:13` and `sample.py:4` state a guarantee the code does not give.

## S19-R1-L1-2 | test-gap | MINOR

Several contract rows name a public path that the new tests do not exercise. Each row's behaviour looks right when I read the code, so this is a gap in proof, not a wrong result.

Instances:

1. R69, semantic side. The row requires POST `/monitoring/semantic-assessments` with an extra form field `method_version` to give `invalid_form` and create no assessment/request row, and a `method_version` query parameter never to give a live-page assessment. `tests/test_s19_live_volume.py:460-491` tests only POST `/monitoring/assessments`. `git grep -n "semantic-assessments" tests/test_s19_*.py` returns no hit. The handler is `src/smi_review/app.py:506-508` (`form.keys() <= {'csrf','request_id','window_id'}`), so the installed check applies, but no S19 test shows it.
2. R69, query parameter. `tests/test_s19_live_volume.py:482` asserts only `status in {303, 404, 422}`. This accepts a 303 that created an assessment; the later check `versions == {V1}` (line 487) covers volume only, and only because the earlier forged-field requests were rejected.
3. R33 consumers. The row names `alert_views`, `semantic_views`, the `smi_review.quality` packet and `smi_monitoring.context` as consumers of `collection_saturated`. Covered: `semantic_views` and the quality packet for a semantic alert (`tests/test_s19_live_semantic.py:365-377`) and `alert_views` (R86). Not covered: the quality packet for a volume alert, and `smi_monitoring.context` (`AlertInvestigations.investigate`, which reads live-page volume and semantic alerts through v1-constructed owners). `git grep -n "investigate\|AlertInvestigations" tests/test_s19_*.py` returns no hit.
4. R41. The row requires each result of the `smi_review` app, `context`, `promotion` and `quality` callers of window reads to gain only the three projection keys. `tests/test_s19_live_windows.py:137-146` checks the key set of `read_window` and `read_window_in_transaction` only. `src/smi_monitoring/promotion/store.py:51` and the context/quality readers have no S19 test.
5. R62 split. The one-token check for the closed list is run in two tests, each over a subset of the tables and outputs: the volume test omits the semantic tables and the semantic test omits `monitoring_volume_assessments`, `read_window`, `timeline` and the polling read (`tests/test_s19_live_volume.py:409-424`, `tests/test_s19_live_semantic.py:380-395`). Constraint 25 asks for the full closed list; each omitted item is covered elsewhere only for a different window/token.

Reproduction: the two `git grep` commands above (literal result: no output) plus the line references.

## Traced with no finding

- Window projections (AC1-AC3, R16-R22, R46-R48, R78-R80): code and tests agree for the stated inputs; reads write nothing; `imported_at` is never substituted.
- Sample rule (AC4, R3, R4, R23, R49-R51, R67, R75-R77, R82, R89): conditions match the closed list; class uses stored coverage/acquisition only.
- Live-page volume (AC5, AC7, R1, R2, R5-R10, R36-R38, R52-R54, R74, R84, R87, R88): the evaluator returns the limitations, comparison and `detection_count_bound` that the rows give. Probes were by code reading plus the test parameters, not by running new DB tests.
- Live-page controversy (AC8, R12, R23, R55-R60, R66, R70, R71, R75, R81-R83): claim-time `collection_saturated`, one model call for a saturated sample, `collection_saturated` reason only for a valid non-crossing, source-support precedence.
- Version selection and pinning (AC9, R11, R14, R18, R34, R39, R40, R43, R44, R85, R90, R91): constructor checks use `type(x) is str`, so `None`, bool, bytes, other-owner and case variants raise; unknown stored versions read with the fallback message and `method_version_unsupported`; all four owner constructions under `src/` omit `method_version` (`git grep` over `QuantitativeAlerts(` / `SemanticAlerts(`: app.py:121-122, context/store.py:34-35, store.py:47-48, quality/store.py:48).
- Unchanged v1: `_comparability` was extracted from the base `_evaluate` with identical statements and order; v1 method document, message and limitations are unchanged; `context(window)` for the model input is unchanged.
- Docs (AC13, R26-R32, R72, R73): `docs/monitoring.md`, `docs/costs.md`, the decision-file draft and the three AGENTS.md paragraphs state the projections as an upper bound only, give no earliest-time or freshness claim (the only "fresh" mentions deny it), state that W02 is open and that the versions are not enabled. ADR 0019 and ADR 0023 are not in the diff. The sentence in `src/smi_monitoring/recent/AGENTS.md:13` "never raise" is the only doc statement I found that the code contradicts (L1-1).
