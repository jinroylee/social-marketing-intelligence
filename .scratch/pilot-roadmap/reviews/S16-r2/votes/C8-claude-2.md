Vote: REAL
Severity: MINOR
own_repro: true

Evidence (own probe voter-probes/C8-claude-2/test_c8_voter.py; Asia/Seoul, daily_at 09:00, 2 keywords, one DC3 body resent unchanged; differs from hunter's UTC/1-keyword probe):
$ PATH="$PATH:/opt/miniconda3/bin" .../dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$T/src:$T/tests uv run --locked python -B -m pytest -p no:cacheprovider -s -q --basetemp=$P/tmp $P/test_c8_voter.py
managed run review-20261220010146-99105, source_sha a98f08d3d0256daf459d4b1b8ad897703528531b
PROBE {"created": 0, "http": 200, "reason": "before_daily_at", "status": "acknowledged", "utc": "2026-10-04T23:30:00+00:00"}
PROBE {"created": 2, "http": 200, "reason": null, "status": "acknowledged", "utc": "2026-10-05T01:00:00+00:00"}
PROBE {"created": 0, "http": 200, "reason": "already_created_today", "status": "acknowledged", "utc": "2026-10-05T01:05:00+00:00"}
1 passed, 1 warning in 1.29s
(08:30 KST first send, 10:00 KST identical resend, same accounting day 2026-10-05: the resend creates 2 occurrences.)

Doc (head a98f08d3, docs/local-review.md:422): "A retry is idempotent by day and keyword: it returns `acknowledged` with no new occurrence (`already_created_today` on the same day)."
Baseline b1220cd7: sentence absent (count 0) -> not PRE-EXISTING; introduced by the C5 correction.
Requirement: contract "DC3 is idempotent by day and keyword (owner rule); its request_id is required and not stored"; AC4/E110 and the no-occurrence order (no_keywords, before_daily_at, already_created_today); E91 only promises "at most one occurrence for each keyword and day".
Code: src/smi_tasks/schedules/__init__.py:493-495 checks per keyword/day for a prior occurrence; :524 picks no_keywords / before_daily_at before already_created_today. The retry is not tied to its first acknowledgement.
Judgment: behaviour follows the contract; the doc's colon clause overgeneralizes "idempotent by day and keyword" into "no new occurrence" and a fixed reason. A lost-response resend across the due time (E91's scenario) is a real operator path, so the doc misleads.
Not PRODUCT DECISION: the C5 instruction dictated the doc wording, not tick semantics; the contract settles the semantics and the doc must describe them. Doc-only drift, no data or safety effect -> MINOR.
{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true,"evidence":"Own managed probe at a98f08d3: an identical DC3 resend (same request_id) at 10:00 KST after an 08:30 KST before_daily_at acknowledgement creates 2 occurrences, contradicting docs/local-review.md:422 'no new occurrence (already_created_today on the same day)', while the behaviour matches contract AC4/E110."}
