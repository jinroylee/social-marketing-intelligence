NO CANDIDATES

Executed probes:

- Read the correction diff `42079b91db477a82d661098ee43d44940dcc72a2..47ed05442ffe50e27d8986e4f37c1ebf2d7bb6f7` first, then the ticket diff `5460afeec3b5c26901d48767cdc8d208e706d04f..47ed05442ffe50e27d8986e4f37c1ebf2d7bb6f7`. Traced the shared reply budget, each read registration, history and governed cursor composition, the admission check, offer-list ordering/caps, and the changed readHeads callers. Compared the extracted support-state/execution-profile/coverage helpers and existing recommendation/regeneration consumers with the baseline using `git show`.
- `node --test --test-name-pattern='readHeads|readAllSelected|offer' tests/client/decisions.test.mjs`

  Literal outcome: `tests 4`, `pass 4`, `fail 0`, `skipped 0`. Named cases: offer submit with explicitly chosen interpretation; R14 23-item page walk; R14 early-stop page walk; readHeads via R10/R11 rather than S10.
- Real PostgreSQL and real S12 routes, one focused external probe: `l3_date_probe.py::test_long_date_admission_and_page_composition`. Input is real: dates are accepted by the documented R1 brief parser; F12 support is written by normal ingestion/interpretation/publication producers. The probe finds the admission boundary using the actual parser, creates and recommends at five sizes, then reads R9 and R13/R14 through ApiRouter. It does not use SQL tampering or a synthetic result stub.

  Command:

  ```text
  /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests /Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/l2-venv/bin/python -B -m pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/l3-pytest-tmp /Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/l3_date_probe.py
  ```

  Literal selected output:

  ```text
  max_admitted_date_fraction_digits 1039785
  R1 1039785 200 None
  R9 1039785 200 1042404 None True
  R5 1039785 200 None
  R14 1039785 200 1048307 None 1
  comparisons 1039785  200 1047766 None
  comparisons 1039785 ?limit=1 200 1044752 None
  comparisons 1039785 ?limit=23 200 1047766 None
  comparisons 1039785 ?limit=1&cursor=2147483647 200 1043716 None
  shortlists 1039785  200 1048307 None
  shortlists 1039785 ?limit=1 200 1048307 None
  shortlists 1039785 ?limit=23 200 1048307 None
  shortlists 1039785 ?limit=1&cursor=2147483647 200 1047036 None
  1 passed, 1 warning in 7.81s
  ```

  All five sizes (180000, 1035689, 1038761, 1039657, 1039785 fractional digits) returned exact R9 dates, and R13/R14 were 200 and at most 1,048,576 bytes at default/1/23 and the maximum cursor. The warning was pytest's unknown `cache_dir` option. Complete output: `/Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/runs/review-20261208084837-52730/stdout.log`.
- Searched tracked product docs, planning files and relevant source for S12, old cursor values (`0–99`, `0-99`), old page sizes, future/pending/planned descriptions, and the former worst-page claim. No new stale-behavior sentence was established; remaining roadmap planning/acceptance wording was treated as planning context, not an installed-state assertion.
- Consulted `inputs/S12-r3fix-check-record.json` and the staged full-run evidence (`5989 passed, 1 warning`), rather than rerunning shared checks.

Preserved non-success/skipped outcomes and limits:

- Initial system-Python dependency check failed with `ModuleNotFoundError: No module named 'psycopg'`; the actual probe used the external OUT dependency environment and passed.
- No broad suite/module sweep, live provider, browser automation, concurrency test, or additional database run was performed. The known long-date display limitation remains on the decided list; no new projection failure beyond that known limit was reproduced. The focused probe checks transport bounds and exact R9 reopening, not every displayed leaf of every near-cap page.
- Database execution has finished and the exclusive slot was released to the lead. No source file or source cache was written.
