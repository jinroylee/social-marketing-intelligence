# S12-R2-L1-1 — Admitted publication dates can make the saved brief and shortlist impossible to reopen

- Class: `spec-intent`, `composition-order` (response-size); **MAJOR — PARTIAL of accepted MAJOR C8**. This is new evidence for the response-budget class, not a repeat of the already corrected repeated-criteria reproduction. The uncut publication-date correction introduces another growing field into the same bounded responses.
- Locations: `src/smi_review/workspace.py:36` (new date exemptions); `src/smi_review/decisions/commands.py:36` and `check_brief` at line 84 (write bounds do not reserve response space for dates); `src/smi_campaigns/reads.py:1025` (date in both governed result statements); `src/smi_review/decisions/history.py:73` (R9 exact projection).
- Expected: contract AC8 says the exact brief response stays at or below 1,048,576 bytes; AC5/AC6 and S12-R1-C8 require a successful bounded R14/R13 page for the largest valid input; AC16 and spec S12-A01 require reopening saved inputs. Text-cut definition, AC8, E80, and S12-R1-C67 require publication dates to remain unchanged. These rules must hold together. AC8 gives no length bound for dates; a valid ISO timestamp below the request cap is accepted.
- Actual: R1 accepts a 1,046,838-byte brief command with a valid ISO `publication_from` having 1,046,000 fractional digits. R5 also saves a shortlist. R9 then fails with HTTP 500 `response_too_large`; R13 and R14 fail identically at the smallest, default, and largest allowed page sizes. The same failure occurs with `publication_to`. Candidate paging cannot fix the date's contribution because it is outside the paged list. A 600,000-fractional-digit control returned HTTP 200 for all three reads.
- Input realism: **real, public documented caller path**. All campaign/comparison/shortlist rows are created through R1/R5 using the real F12 producers. No SQL tamper, owner write bypass, live provider, or synthetic-only database state is involved. The browser's date field is an unrestricted text input (`decision-briefs.mjs`, `briefForm`), and the public API accepts this spelling with `datetime.fromisoformat`.
- All confirmed instances: both `publication_from` and `publication_to`; R9 exact brief; R13 comparison at `limit=1`, default 20 and `limit=23`; R14 shortlist at those same three limits. R1/R2 share the same `check_brief` validation and therefore both admit the field; the concrete producer reproduction uses R1. R10 does not return these dates.

Reproduction artifact: `L1_probe_dates.py` beside this report. It parameterizes both date fields, sends R1 and R5 through the public API, then asserts HTTP 200 for the seven reads. Command (run only after obtaining the exclusive DB slot):

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests uv run --locked pytest -p no:cacheprovider -p conftest -q -s /Users/makinarocks/smi-h2/outputs/review/19427d9bb56241558e051182e2e56bf4/dispatches/S12-r2-review/L1_probe_dates.py
```

Literal output (full log: `/Users/makinarocks/smi-h2/outputs/review/19427d9bb56241558e051182e2e56bf4/runs/review-20261208012449-33301/stdout.log`; wrapper log: `L1_probe_dates.log`):

```text
publication_from R1 request bytes 1046838
publication_from R1 status 200
publication_from R5 200
publication_from R9 status 500 code response_too_large bytes 374
publication_from R13?limit=1 status 500 code response_too_large bytes 374
publication_from R14?limit=1 status 500 code response_too_large bytes 374
publication_from R13 status 500 code response_too_large bytes 374
publication_from R14 status 500 code response_too_large bytes 374
publication_from R13?limit=23 status 500 code response_too_large bytes 374
publication_from R14?limit=23 status 500 code response_too_large bytes 374
Fpublication_to R1 request bytes 1046836
publication_to R1 status 200
publication_to R5 200
publication_to R9 status 500 code response_too_large bytes 374
publication_to R13?limit=1 status 500 code response_too_large bytes 374
publication_to R14?limit=1 status 500 code response_too_large bytes 374
publication_to R13 status 500 code response_too_large bytes 374
publication_to R14 status 500 code response_too_large bytes 374
publication_to R13?limit=23 status 500 code response_too_large bytes 374
publication_to R14?limit=23 status 500 code response_too_large bytes 374
...
FAILED ../../../../outputs/review/19427d9bb56241558e051182e2e56bf4/dispatches/S12-r2-review/L1_probe_dates.py::test_dates[publication_from]
FAILED ../../../../outputs/review/19427d9bb56241558e051182e2e56bf4/dispatches/S12-r2-review/L1_probe_dates.py::test_dates[publication_to]
2 failed, 1 warning in 4.46s
```

Limitations: this is an unusually long but admitted user value. The severity above follows the harness partial-correction rule for C8's still-failing binding byte-budget sentence on real public input; independently of that rule it could be classified MINOR for rarity. No full suite or live provider was run. Exclusive database slot was obtained and released. Source `git status --short` remained empty.
