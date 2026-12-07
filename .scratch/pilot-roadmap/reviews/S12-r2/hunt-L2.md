# L2 hostile-input findings

Pinned HEAD: `9ad03c9e63efad5312d2faa0f943820d946a6233`; code head: `6cc92258862a8d694c039cad0c71bdcebaca074f`.

## S12-R2-L2-1 — admitted escaped text exceeds the governed page budget

- Class: **hostile-input**, composition-order / response-size.
- Severity: **MAJOR — PARTIAL of accepted MAJOR C8** for R14. R13 is another observed instance of the same byte-budget error.
- Locations: `src/smi_campaigns/reads.py:713` (`SHORTLIST_PAGE_LIMIT = 23` and the neighboring comparison limit); `src/smi_review/decisions/governed.py:169` (R14 builds the complete page before transport serialization).
- Expected: AC5, S12-R1-C8 and AC6 require each admitted R14/R13 page to return 200 within 1,048,576 bytes for the largest valid brief. AC8 allows 50 criteria, IDs of 100 code points, labels and values of 500 code points. These bounds do not prohibit JSON-escaped control characters. The review harness explicitly preserves MAJOR severity when the remaining class of an accepted MAJOR still fails its binding sentence on real input.
- Actual: the public API accepts and saves a brief with 50 custom criteria. Each ID is 98 U+0001 characters plus a two-digit suffix; each label and value is 500 U+0001 characters. The serialized start request is only 336,449 bytes. After a deterministic recommendation over 23 real producer-created candidates, the default R14 page (20 items) and maximum R14 page (23 items) return 500 `response_too_large`. R13 with 23 items also returns 500. JSON escapes cost six bytes per such code point; four-byte emoji are not the maximum serialized text cost.
- Input classification: **real, documented caller**. `L2-probe.py::test_control_character_page_budgets` uses the normal F12 ingestion/publication owners (`build_f12(..., large=19)`) and the real `/api/v1` command/read router. There is no SQL tamper in this probe. Every criterion is submitted through R1 at or below the documented code-point bounds; R5 creates the saved shortlist.
- New evidence beyond the decided C8 correction: the correction tests use four-byte characters. This reproduction uses accepted six-byte JSON escapes, fails at R14's default bound as well as its maximum, and also demonstrates the R13 instance. It is not the original unpaged-shortlist reproduction.
- All observed instances: R14 `limit=20`, R14 `limit=23`, and R13 `limit=23`. Controls: R14 `limit=1`, R13 `limit=1` and R13 `limit=20` return 200.

Reproduction command (the granted exclusive DB slot was held for this command; it has completed and is released):

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -m pytest -p no:cacheprovider -s -q /Users/makinarocks/smi-h2/outputs/review/19427d9bb56241558e051182e2e56bf4/dispatches/S12-r2-review/L2-probe.py
```

Literal relevant output from managed run `review-20261208012548-34413`:

```text
control_request_bytes 336449
control_start 200 None
control_recommend 200 None
control_selected_count 23
control_read shortlists 1 200 384237 None
control_read shortlists 20 500 374 {'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}
control_read shortlists 23 500 374 {'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}
control_read comparisons 1 200 375188 None
control_read comparisons 20 200 1033612 None
control_read comparisons 23 500 374 {'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}
```

## S12-R2-L2-2 — wrong-type nested stored-profile fields remain readable

- Class: **hostile-input**.
- Severity: **MINOR — known-issue candidate; synthetic SQL tamper**.
- Location: `src/smi_campaigns/reads.py:436`, `_readable_profile`.
- Expected: AC5's stored-value rule applies to all S12 reads: a key with the wrong type makes the whole stored value unreadable, returns 200 with the documented unreadable object, and leaves other values unchanged. E79 and accepted C6 require safe stored profile reads; a brief executable profile uses `campaign_brief_unreadable`.
- Actual: `_readable_profile` checks each criterion's ID, label, kind and required flag, but does not reject wrong types for the other returned criterion fields. SQL changes of `campaign_briefs.executable_profile.criteria[0].value` to `true`, `operator` to `42`, and `importance` to `9007199254740992` remain readable and are emitted literally in R13 and R14 `data.criteria`. They are not replaced by an unreadable value.
- Input classification: **synthetic**. The tamper is stored with SQL in real PostgreSQL and read back through the actual public router; the normal brief writer does not produce these wrong types. Severity is capped at MINOR by REVIEW.md.
- New evidence beyond decided C6: nested criterion values are tested, rather than the already-covered whole-profile huge integer or `criteria: null`. No claim is made that the corrected whole-value cases still fail.
- All observed instances of the demonstrated wrong-type projections: R13 and R14, for the three fields above. R9 was also called but the probe did not print its nested leaf, so this report makes no R9 projection claim. The interpretation-profile part of the exploratory probe changed a human criterion that R12 does not return as a generated addition; it is not evidence of an additional R12 defect.

Reproduction: the same managed command above, test `L2-probe.py::test_nested_tamper`. Each changed field is restored before the next tamper. Relevant literal output:

```text
tamper campaign_briefs value true
tamper_read comparisons 200 list True None
tamper_read shortlists 200 list True None
tamper campaign_briefs operator 42
tamper_read comparisons 200 list 42 None
tamper_read shortlists 200 list 42 None
tamper campaign_briefs importance 9007199254740992
tamper_read comparisons 200 list 9007199254740992 None
tamper_read shortlists 200 list 9007199254740992 None
```

## Probe record and limits

- Probe source: `OUT/L2-probe.py`. Wrapper log: `OUT/L2-probe.log`. Complete child output: `/Users/makinarocks/smi-h2/outputs/review/19427d9bb56241558e051182e2e56bf4/runs/review-20261208012548-34413/stdout.log`.
- The completed exploratory run reports `3 passed, 2 warnings in 10.36s`; its tests print observations rather than assert that every observed response is correct. That pass count does not negate the literal 500 responses above.
- `test_date_budget` submitted publication dates with 1,042,000 and 1,045,000 fractional digits through R1. Both R1 and R9 returned 200; R9 preserved the full dates. Literal largest control: `date_request_bytes 1045000 1045838`, `date_start 1045000 200 None`, `date_read 1045000 200 1047619 None`, `date_returned_length 1045026`. No larger-date failure was tested or claimed.
- The initial managed collection attempt `review-20261208012533-33942` stopped before tests with `ModuleNotFoundError: No module named 'conftest'`; the external probe then added the explicit tracked tests directory to `sys.path`, and the completed run above used the managed environment.
- No first-write real-filesystem-error probe was performed. No filesystem write-failure behavior is claimed verified. A planned admission-manifest filesystem probe and additional near-cap date cases were not run.
- This is not exhaustive coverage of E01–E80, every JSON column, all Unicode normalization/matching cases, every route/page combination, or the complete full-range diff. No full suite or live-provider call was run. Source files were not modified. The lead instructed this hunter to stop further probing and finish from existing evidence.
