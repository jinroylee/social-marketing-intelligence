# L2 independent completion hunt

Pinned source: `9ad03c9e63efad5312d2faa0f943820d946a6233`; code head `6cc92258862a8d694c039cad0c71bdcebaca074f`; base `5460afeec3b5c26901d48767cdc8d208e706d04f`.

Read own verbatim lens brief, request, harness review rules and edge-case catalog; spec, contract, constraints, decided list, accepted correction instructions and neutral summaries. Did not read any earlier hunter, verifier, candidate, vote, answer or holdout artifact. Inspected the correction diff first, then full-range affected hostile-input/read/boundary code. Source remained read-only; final `git status --short` was empty. All probe source, temporary payload files and copied logs are under OUT with `L2c-` prefixes. No live provider calls or full-suite rerun. DB commands ran serially through the mandated managed wrapper after the lead explicitly granted the exclusive slot; the slot is released.

## S12-R2-L2-1 — Date exemption defeats the corrected shortlist response budget

- Class: `hostile-input`, `composition-order` (response size).
- Severity: **MAJOR — new evidence for the response-budget class of accepted C8**. The accepted R14 paging correction still fails the same at-most-1-MiB binding sentence on real input. This is not the earlier repeated-criteria reproduction.
- Locations: `src/smi_review/workspace.py:36` (new date exemption), `src/smi_review/decisions/commands.py:36` and `:82` (no date spelling bound on writes), `src/smi_review/decisions/governed.py:178` (whole R14 read goes to the fixed response cap). Time-window projection: `src/smi_campaigns/reads.py:1025`.
- Expected: contract AC5 and S12-R1-C8 require an R14 selected-item page to fit 1,048,576 bytes. AC8 requires accepted briefs to remain readable. E80/C7 requires exact publication dates, while the text-cut definition exempts dates. A legitimate brief accepted through R1 must produce a readable saved shortlist; response bounds must include the accepted, uncut date spellings.
- Actual: R1 accepts two ISO timestamps with 520,000 fractional digits each, and R5 saves a generated shortlist. R9 remains under the response budget. R14 fails with HTTP 500 `response_too_large` at `limit=1`, at the default, and at `limit=23`. Reducing the number of selected items cannot eliminate the unbounded top-level time window.
- Real/documented caller: **real**. The probe creates the normal F12 fixture through its real producers, then uses documented public `/api/v1` R1 and R5 routes and reads R9/R14 through the production `ApiRouter`. No SQL tamper is used for this finding. The dates are `2025-01-01T00:00:00.` + 520,000 `1` + `+00:00`, and the corresponding `2027` end date. Both parse as aware ISO times, satisfy the public parser, and fit in the accepted R1 JSON body. This is an in-process production-router reproduction, not a loopback TCP reproduction.
- Decided-list distinction: C7's exact-date fix and C8's selected-item pagination are listed as fixed. The new evidence combines them using a public-write-admitted long date, instead of the decided 3,000-digit E80 control or the earlier repeated-criteria payload. No existing decision permits an accepted timestamp to make R14 return 500.
- Baseline: **not pre-existing**. The baseline has no S12 R14 route, and its `workspace.py` exemption set has none of the four publication-date keys. The offending exemption is in the correction range.
- Instances established: the same generated shortlist at `?limit=1`, no query (default 20), and `?limit=23`. Both `publication_from` and `publication_to` are affected. R1 and R2 share the unbounded-date `check_brief` entry point. R13 shares the exempt time-window projection but was not dynamically tested with the near-cap variant, so no separate R13 failure is claimed.

Reproduction (from the source root):

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 uv run --locked pytest -p no:cacheprovider -q -s /Users/makinarocks/smi-h2/outputs/review/19427d9bb56241558e051182e2e56bf4/dispatches/S12-r2-review/L2c-probes.py::test_long_dates --basetemp=/Users/makinarocks/smi-h2/outputs/review/19427d9bb56241558e051182e2e56bf4/dispatches/S12-r2-review/L2c-date-tmp
```

Literal relevant output, copied from managed run `review-20261208013126-40332` to `L2c-date-complete.log`:

```text
long-date write: HTTP 200; date codepoints 520026
R9 200 1042643 None
R5 200 generated
R14?limit=1 500 374 {'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}
R14 500 374 {'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}
R14?limit=23 500 374 {'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}
E       assert 500 == 200
1 failed, 1 warning in 2.18s
```

## Probe coverage and exact limits

Probe file: `L2c-probes.py`. Wrapper logs: `L2c-probes.log`, `L2c-date.log`. Complete child stdout: `L2c-probes-complete.log`, `L2c-date-complete.log`.

1. **Stored SQL hostile matrix through real reads.** Five columns tested, one at a time and restored: `campaign_briefs.document`, `campaign_briefs.executable_profile`, `campaign_criteria_interpretations.executable_profile`, `campaign_criteria_interpretations.configuration`, `campaign_criteria_interpretations.usage`. For every column, SQL stored 5,000-digit positive and negative integers, exactly 4,300-digit positive and negative controls, positive/negative `10**400`, `1e400`, depth 10,000, depth 5,000 control, boolean, string, JSON null and `{"criteria":null}`. R9 and R12 both returned HTTP 200 for all **65** tampers. Literal sample:

   ```text
   tamper campaign_briefs.document big+ [200, 200]
   tamper campaign_briefs.document big- [200, 200]
   tamper campaign_criteria_interpretations.executable_profile wrongcriteria [200, 200]
   tamper campaign_criteria_interpretations.configuration deep [200, 200]
   tamper campaign_criteria_interpretations.usage wrongcriteria [200, 200]
   ```

   This independent matrix asserts route survival, not every field-by-field unreadable marker or unchanged sibling. It does not cover every stored column of the governed path, R15/R16, SQL NULL where schemas permit it, unknown stored codes, or UTC-overflow source dates. The correction's source-date structural validator and text-select owner ports were inspected; their staged tests were not rerun.

2. **Real filesystem error at the first coverage payload save.** Built F12-tiktok and saved/admitted the S12 shortlist normally. Constructed the actual `OfflineTaskWorker` on its valid OUT-owned evidence root. Renamed that fixture directory to an OUT-owned sibling and replaced its original path with a regular file. The first real `EvidenceStore.save` payload operation therefore encounters a real invalid parent (`temporary.open('xb')` under a file), without an exception mock. Ran the actual admitted task once, observed task failure and zero observations for its task attempts, then read the saved shortlist successfully. Restored the fixture directory in `finally`.

   Literal output:

   ```text
   .first-save-real-filesystem {"outcome": "failure", "status": "failed", "failure_phase": null, "failure_code": null}
   observations-after [{'n': 0}]
   saved-shortlist-after 200 c86780f5-db23-46d5-9f5f-0c6f80ddf5f0
   ```

   The boundary returned normally and preserved the saved shortlist. No finding. Exact limit: this exercises the task-discovery file save reached by the S12 journey, not PostgreSQL's own storage filesystem or a failure of the first campaign transaction. Failure-detail keys printed by the probe are null; it does not assert a specific nested failure code, retry recovery, or the post-failure offer view.

3. **Long-date control and failing boundary.** Initial 300,000-fractional-digit dates returned R9 200 (602,643 bytes), R5 200, and R14 200 at limit 1/default/23 (610,225 / 618,131 / 618,131 bytes). Increasing only the digit count to 520,000 produces the finding above. Initial focused run: `3 passed, 2 warnings in 6.52s`; one near-cap follow-up: `1 failed, 1 warning in 2.18s`.

4. **Static scope.** Reviewed public command envelopes, head/request identity, error boundary, owner stored-value validators, text cut/exemptions, governed page and result composition, source-free interpretation/offer composition, admission save-first logic, and malformed client-ID guard in the correction and full ranges. No further dynamically reproduced candidates. C1 matching classes (CJK adjacency, Latin fragments, NFC/NFD, full-width, casefold, whitespace and negation) were not independently exercised in this completion run; S12 composes existing owner matching. Deep request JSON, abbreviated CLI flags, long URL/path aliases, largest 50-criterion/100-candidate pages, client locale/screen/catalog behavior, withdrawal and every AC/E-row were not independently rerun. No claim of exhaustive completion coverage is made. The staged full-suite evidence was used instead of another suite run, as instructed.
