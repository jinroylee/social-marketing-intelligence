# S30-r1-check: Validator vote

Scope: `git diff 871a9ea4 40358b47 -- src tests tools docs`, S30 files only. HEAD 96dd2e31216d964847fa034943770df50ee72ea8.
Counts: BLOCKER 0, MAJOR 0, MINOR 2. The two findings need a damaged stored value; the product does not write such a value.

## V1 (C3), MINOR: `readable_time` raises for a finite time near the PostgreSQL limit when the session zone is not UTC

- Place: `src/smi_ingestion/stored_json.py:155-161`. Instances: each P1 loader that uses it (`plan_page`, `note_page`, `_PACKET`, `_RECORDS`, `packet_page`).
- Expected (AC11, contract "Tolerant fetch rule"): each time outside the years 1 to 9999 in the session zone gives null, then the marker; never 503.
- Actual: `c AT TIME ZONE current_setting('TimeZone')` itself raises `DatetimeFieldOverflow: timestamp out of range` before the comparison.
- Reproduction (HTTP): `PGTZ=Asia/Seoul`; set the timestamptz columns of `measurement_plan_revisions`, `decision_note_revisions` and `operational_review_packets` to `294276-12-31 23:59:59+00`. LR2, LR3, LR4 and LR5 each give 503. With `UTC`, or with `infinity` in either zone, each gives 200.
- SQL matrix of 8 zones and 19 times: 10 of 152 pairs raise (a zone ahead of UTC at the maximum, a zone behind UTC at `4714-11-24 BC`). The other 142 agree with the driver, year 1 and year 9999 boundaries included. The test database zone is `Etc/UTC`, where no pair raises.
- `record` rows were read in the code, not run with this value.
- Correction: in `readable_time`, first require `c >= '0001-01-01 00:00:00+00'::timestamptz - interval '2 days'` and `c < '10000-01-01 00:00:00+00'::timestamptz + interval '2 days'` in an outer CASE, and evaluate the `AT TIME ZONE` comparison only inside it; add the case to the C3 tests with a session zone that is not UTC.

## V2 (C4), MINOR: a stored review body that `records.validate` refuses still reads as `recorded`

- Place: `src/smi_review/quality/store.py:69-108` (`_translator`, `_item`, `_usefulness`, `_body`, `_attribution`), against `src/smi_review/quality/records.py:32-71`.
- Expected (contract E86): a body or an attribution key that `records.validate` does not write gives the marker, never `translation_assisted` `recorded`. `docs/evaluation.md:172` says the same ("only in the full shape that `record` writes").
- Actual: the readers check types and keys, but not `text()` (nonblank, at most 16,000), the denominator or the nonnegative numbers.
- Reproduction: change one value of a valid stored body, then read LR5. Each of these gives 200, 2 readable items and `translation_assisted` `recorded`: translation empty, blank or 16,001 characters; `denominator` 99 or -1 (2 members); empty `error` with `material_error` true and a correction; empty translator `actor_id` or `model_version`; empty `method_version`. A `marketer_usefulness` with `task_seconds` -1 and `inspected_posts` -2, or with an empty rationale, also gives `marketer_usefulness` `recorded`.
- Attribution: empty `reviewer`, empty `method_version` and `translators` `[]` with 2 reviewed items show as stored, not as the marker. (`reviewer` different from the actor cannot be checked at read time and is not part of this finding.)
- The cases that E86 names in brackets are correct: empty items, wrong type, extra key and naive time give the marker.
- Correction: use `records.text` in place of `isinstance(..., str)` for the required texts and the non-null optional texts, require `denominator == len(membership)` when the membership is readable, nonnegative usefulness numbers, and one translator for each reviewed ID; add these values to `BODY_DAMAGE`.

## Classes with no finding

| Class | Check and result |
|---|---|
| C1 | Both show paths (R4 read, freshness show) use `applied`; the reducer refuses a read below the floor. Screen checker: 2,213 runs, depth 4, 0 violations. |
| C2 | Own probe on the real screen, 144 runs: plan, note and export; first send and lost answer with resend and `duplicate`; older list read pending or not; its end ok or failed; pageshow, second focus, navigation, locale change or second save in between. No stale list. Reducer, adapter and checker read; SM1 to SM3 are found. |
| C5 | `planning_reference_mismatch` is dispatched for e3; a mutant for each of the three reasons is found; the 32 older mutations are found. |
| C6 | 896 leaf checks over every `id` and `text` leaf: no non-string shows as readable text, each string shows as stored. |
| C7 | `CATALOG_REFUSALS` and the `invalid_catalog` prefix cover each refusal of `Catalog.from_document`; the four codes become `learning_state_unreadable`, which has EN and KO texts. |
| C8 | ADR 0027, user guide, evaluation and local review name the 2,000-code-point cut correctly. |
| C9 | `user-guide.md:1095` and `local-review.md:453` say: discard, let LR1 apply, write again. |
| E179 | No 503 and no lock error. 40 free-running rounds for each of 4 mixes, with separate and with shared publications (320 rounds): LR3+LR3+LC2+LR5; LR3+LR5+LC1+LC2+LC3; LC3+LC3+LC2+LR5; LR3+LR3+LR5+LR5. Also 40 rounds of LR3+LR3+LR5+LR5 as the first reads after all sources lose retention (19 sources, query position order different from ID order). |
| Test edits | S30 commits of this round edit only S30 test files and `tests/s30_support.py`; no other existing test is edited. |

Observation, not a finding: `docs/client-review-checklist.md:149` says that after a version conflict "the next save makes a new request". That is true, but it does not say that this save conflicts again without a discard.
