Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- Doc at HEAD a98f08d3, docs/local-review.md:422 (absent at baseline b1220cd7, `grep -c` = 0): "A retry is idempotent by day and keyword: it returns `acknowledged` with no new occurrence (`already_created_today` on the same day)." The first clause matches contract AC4 ("DC3 is idempotent by day and keyword (owner rule); its `request_id` is required and not stored"). The second clause is a universal claim that the owner does not keep. src/smi_tasks/schedules/__init__.py:493-524 checks only for an earlier occurrence row per (day, keyword) when `now >= due`. It does not check for an earlier acknowledgement of the request.
- Own probe (different from the hunter's: Asia/Seoul, 2 keywords, public DC1 then DC3 with one identical body sent 3 times):
  voter-probes/C8-claude-1/test_c8_retry.py
  PATH="$PATH:/opt/miniconda3/bin" .../dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=<tree>/src:<tree>/tests uv run --locked --project <tree> python -B -m pytest -p no:cacheprovider -s -q --basetemp=<probe>/tmp <probe>/test_c8_retry.py
  (first attempt: wrapper `busy`; retried after 30 s, run review-20261220010222-99846, source_sha a98f08d3)
  C8PROBE {"at_utc": "2026-10-04T23:30:00+00:00", "created": 0, "http": 200, "reason": "before_daily_at", "status": "acknowledged"}
  C8PROBE {"at_utc": "2026-10-05T00:05:00+00:00", "created": 2, "http": 200, "reason": null, "status": "acknowledged"}
  C8PROBE {"at_utc": "2026-10-05T00:10:00+00:00", "created": 0, "http": 200, "reason": "already_created_today", "status": "acknowledged"}
  1 passed, 1 warning in 1.32s
- All three ticks fall on accounting day 2026-10-05 KST. The identical retry at 09:05 KST creates 2 occurrences, and the reason is null, not `already_created_today`. The code behaviour is correct under AC4/E110. Only the doc sentence misstates it: the parenthetical holds only after an earlier tick of that day created the occurrences.
- Input is real: an operator resends a lost-response DC3 later in the same day through the documented public route. No tampering is needed.
- Severity is MINOR by REVIEW.md ("doc drift that misstates behaviour"). The doc misleads, but no data is wrong and no AC fails. The wording came from the R1-C5 correction instruction. This is new evidence against that wording, not a repeat of the original duplicate-status finding, which is fixed.
{"candidate":"C8","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true,"evidence":"An own managed probe at a98f08d3 sent one identical DC3 body on 2026-10-05 KST: before_daily_at/0, then 2 created/null at 09:05, then already_created_today/0, so the docs/local-review.md:422 claim that a retry returns no new occurrence misstates the AC4/E110 per-day-and-keyword owner rule."}
