# S10 gate fix 1 report

Dispatch S10-gatefix1. Start head `4036d5e`, ticket base `8761748e049098b66ea1279e871ea9cefd6d027e`.

- Inputs: constraints S10-GATE-P1, P1b, C1, C2 and C3; decisions `S10-g1-ans-decisions.md` and `S10-g1b-ans-decisions.md`.
- Final code head: `a44155c`.
- Lessons applied:
  - IMPLEM-011: one total boundary per class, each instance found.
  - IMPLEM-015: one row per untrusted boundary (owner result, stored body, request body).
  - IMPLEM-017: each gate rule has a test assertion.
  - IMPLEM-014: docs and contract sentences change in the same commit as the fix.
  - IMPLEM-001: the earlier rows R7, R10, R92, R97 and R98 are re-run against each fix.

## Before state

All five regression files ran on the product code of `4036d5e`, before any fix (managed run `implementor-20261126124302-19407`): 58 failed, 52 passed.

| Item | Failing tests before the fix | Typical failure |
| --- | --- | --- |
| GF1 | 50 of 53 | `assert ('governed' == 'withheld'`; `module 'smi_campaigns.reads' has no attribute 'campaign_validity'`; `EvidenceSetReader.validity() got an unexpected keyword argument 'display_ids'`; the earliest-time assertion (`… 3, 43, 50 …` != `… 3, 43, 40 …`) |
| GF2 | 4 of 27 | `assert (503 == 200)` for a judgment `state` of `[]`, `{}`, `["satisfied"]` or `{"satisfied": true}` |
| GF3 | 4 of 21 | `assert (503 == 400)` for a locale of `[]`, `{}`, `["ko"]` or `{"ko": 1}` |
| GF4 | 0 of 3 | none: the read already passes the stored state through; the defect was the contract's list of names |
| GF5 | 0 of 6 | none: the read already returns the row's version for a damaged locale; the defect was the contract's AC10 wording |

## Items

### GF1 (S10-GATE-P1, P1b): per-owner metadata

- Test commit `0f47d70`: `tests/test_workspace_gf1.py`. The tests cover:
  - 3 owners (campaigns, ingestion frozen-dataset, knowledge) × 10 damages on the frozen fixture.
  - 2 owners (campaigns, ingestion current-KB) × 10 damages on the current-knowledge fixture. The damages are: checked time missing, naive or a string; frontier empty or missing; expiries missing; and an expiry before or at the checked time, naive or a string.
  - The earliest-owner-time rule and the joined expiry lists of all owners.
  - The nominated `display_ids`.
- Fix commit `9fa6d3f`:
  - `reads.campaign_validity` gives the campaigns owner metadata.
  - `read_candidate_evidence` returns `owners` exactly as each owner returned them and no longer builds its own expiries or frontier.
  - New `compose_governed` and `owner_metadata_valid` in `src/smi_review/api/contracts.py` check every owner and compose the result: earliest `checked_at`, all expiries, frontier by owner. Any broken value withholds with `{selection: {kind, candidate_id}, reason: "unavailable"}`.
  - `IngestedEvidence.validity` and `EvidenceSetReader.validity` take `display_ids`, so only returned members' deadlines enter the owner's expiry list. This keeps R7: the expiry of member 101 does not count.
  - `KnowledgeQueries.validity` returns `expiries: []`.
  - `ReviewWorkspace.evidence` uses `compose_governed`.
  - Contract AC5 and rows R107 and R108; `docs/local-review.md`.
- After: managed run `implementor-20261126124650-20754` passed 170 (GF1, inspector and current-KB files). Rows R7, R10, R92, R97 and R98 still pass.
- Composed reads found by the class check: the inspector read is the only S10 governed composition. The index and detail reads are source-free and carry no owner metadata.

### GF2: unhashable stored values

- Test commit `4bd5573`: `tests/test_workspace_gf2.py`. It covers:
  - 21 body damages, including the judgment fields `state`, `criterion_id`, `label`, `unknown_handling`, `review_status`, `required` and `support_ids` as lists or objects, a list in place of a judgment, `unknowns` items, and `judgments` as an object.
  - Brief criteria fields `kind`, `operator`, `unknown_handling` and `id`, and `objective` in the index and detail.
  - The account key.
- Fix commit `71115fa`: `_readable_body` requires a string `state` before the `JUDGMENT_STATES` membership test.
- After: managed run `implementor-20261126125056-21857` passed 27.
- Class check over all new and changed S10 code. Instances fixed: 1, `src/smi_campaigns/reads.py:65` (`state in JUDGMENT_STATES`). Checked and safe:
  - Every other field check uses `isinstance` or `type(...) is` before any comparison: `_strings`, `_readable_brief`, `_readable_account`, `readable_policy` and `owner_metadata_valid`.
  - The other membership tests run on internal constants (`policy_permits`), database text (`states`, `LocalePreferences.read`), query strings or JSON object keys (`_EXEMPT`, `set(document)`). JSON object keys are always strings.

### GF3: unhashable request values

- Test commit `c15082d`: `tests/test_workspace_gf3.py`. It covers:
  - 18 command bodies: locale `[]`, `{}`, `["ko"]` or `{"ko": 1}`; payload `[]`, a string, null, or with a null locale; request_id `[]`, `{}` or `[uuid]`; expected_head `[]`, `{}`, `"1"`, `1.5`, `true`, `0` or `-1`.
  - Repeated query values on the index and the inspector.
- Fix commit `59ae30e`: the locale parser requires a string before `in {'en', 'ko'}`.
- After: managed run `implementor-20261126125143-22188` passed 47 (GF3 and `tests/test_workspace_http.py`).
- Class check. Instances fixed: 1, `src/smi_review/workspace.py:206` (locale membership). Checked and safe:
  - The locale command is the only S10 POST. `request_identity` checks `isinstance(str)` before `uuid.UUID`. `expected_head` uses `type(...) is int`. `payload` uses `isinstance(dict)`, and its key set holds only strings.
  - Every query parameter value is a string from `parse_qs`: `limit` (regex), `cursor` (alphabet regex) and `synthetic` (string membership).

### GF4 (S10-GATE-C1): observed state names

- Test commit `b6ac608`: `tests/test_workspace_gf4.py`. It stores `not_returned`, `unavailable` or `removed` with a null value, and the observed item shows that exact state.
- Fix commit `e852ccb`:
  - Contract AC4: the state is the stored value unchanged, one of `observed`, `not_returned`, `unavailable` and `removed`. New row R109.
  - `docs/local-review.md` states the names.
  - `conflicts` now holds only the `not_satisfied_on_evidence` judgments. No stored state is named `conflict`, so the dead observed filter is removed; the output is unchanged.
  - Rows R107 and R108 are moved after R106.
- After: passed in managed run `implementor-20261126125414-23135`.

### GF5 (S10-GATE-C2, C3): damaged stored locale

- Test commit `bc78944`: `tests/test_workspace_gf5.py`. A damaged locale (`fr`, `''`, `EN`, `ko-KR` or NULL) gives `{locale: null, version: 1}` from both the bootstrap and `LocalePreferences.read`. A save with `expected_head` 1 then gives receipt `saved` version 2, and `expected_head` 0 gives 400. With no row, both values are null.
- Fix commit `a44155c`:
  - Contract AC10 and AC11, R80 and a new row R110; `docs/local-review.md`.
  - A failed preference read now gives `locale_preference: null`, not two null values, so both values are null only when no row exists. `tests/test_workspace_http.py:151` (a test file added in S10, not at the ticket base) changes accordingly.
- After: managed run `implementor-20261126125414-23135` passed 87 (GF4, GF5, `tests/test_workspace_http.py` and `tests/test_client_foundation.py`).

## Checks

- Focused run at `a44155c`: managed run `implementor-20261126125707-24453`, 1088 passed, 0 failed. It covered all S10 files (inspector, http, current and gf1–gf5) plus `test_review`, `test_client_foundation`, `test_h3_registries`, `test_h3_docs_freshness`, `test_cli`, `test_campaigns` and `test_current_comparisons`.
- Static:
  - ruff: all checks passed.
  - mypy on the 15 changed Python files under `src/` and `tools/`: no issues.
  - import-linter: 11 kept.
  - `check_docs.py` with freshness: passed.
  - `node tools/check_client.mjs`: 116 keys, 120 references.
  - Node tests: 66 pass.
- Guard against the ticket base: the same 9 diagnostics as S10-r1. These are 7 PROTECTED_CHANGE (AGENTS.md), plus `tests/test_review.py:384` TEST_CHANGE and `:394` ASSERTION_CHANGE. No existing test, helper or fixture was edited in this dispatch.
- `tools/check.py --static` uses its default base HEAD~1 and therefore also reports the `tests/test_workspace_http.py` edit of GF5. Against the ticket base that file is new and reports nothing.
- Recorder at `a44155c`, label S10-gf1, managed run `implementor-20261126130641-28642`: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/a44155c19661-1795666003757282000-726333a556a1461a932eae5fb7828fc5.json`. Wrapper exit 1, `valid: true`, `exit_code: 1`, stages `{node: not_run, python: not_run}`. The only diagnostics are the 9 above.
- Full serial managed pytest at `a44155c`: managed run `implementor-20261126130701-29201`, `uv run --locked pytest -q --tb=short`. Result: **4749 passed**, 0 failed, 0 errors, in 2737.45 s (45 min 37 s). Wrapper exit 0. No lease was left.
