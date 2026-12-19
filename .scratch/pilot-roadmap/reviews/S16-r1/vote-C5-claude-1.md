# Vote C5 — voter claude-1

Vote: REAL
Severity: MINOR (documentation drift; the code follows the contract, the docs overclaim)

Evidence (pinned HEAD b3e11fbc):
- Contract "Request identity": "DC3 is idempotent by day and keyword (owner rule); its `request_id` is required and not stored." AC4: DC3 "returns `acknowledged`".
- docs/local-review.md:420 (new in range): DC3 receipt status "`acknowledged` or `duplicate`"; :422 (new, unscoped): "An exact replay of a request ID returns `duplicate` with the saved version. The same request ID with another body is a request conflict."
- src/smi_review/schedule_reads.py:301-306 `tick` ignores `command['request_id']` and always emits `receipt('acknowledged', ...)`.
- Own probe V2-C5-claude-1-probe.py (ReviewApp + public DC1, then DC3 three times with one identical body):
  `dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -c pyproject.toml --rootdir . --basetemp=$OUT/V2-C5-claude-1-pytest -q -s $OUT/V2-C5-claude-1-probe.py`
  run review-20261219215323-62122, literal output:
  DC1 200
  DC3 first 200 acknowledged 1 1 None
  DC3 replay 200 acknowledged 1 0 already_created_today
  DC3 replay2 200 acknowledged 1 0 already_created_today
  1 passed
- So DC3 never returns `duplicate`, and a changed DC3 body under the same request ID can never be a request conflict (ID not stored). Both doc statements are wrong for DC3. Ordinary retry input, reachable; impact limited to docs (AC16/C4 docs-agree-with-implementation), no behavior or data harm, hence MINOR. Not pre-existing: baseline lacks the D1 table. Not covered by S16-decided.md.

{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
