# Vote C5 — claude-2

Vote: REAL
Severity: MINOR (doc-drift; code conforms to the contract, the installed operator doc overclaims)

Evidence:
- Contract, Definitions "Request identity": "DC3 is idempotent by day and keyword (owner rule); its `request_id` is required and not stored." Contract AC4 DC3: "Else it returns `acknowledged` ..."
- New in review range (absent at baseline b1220cd7): `docs/local-review.md:420` DC3 row "`acknowledged` or `duplicate`"; `:422` unscoped "An exact replay of a request ID returns `duplicate` with the saved version. The same request ID with another body is a request conflict."
- Code at b3e11fbc `src/smi_review/schedule_reads.py:301-306`: `tick` never passes `request_id` to the owner and always builds `receipt('acknowledged', ...)`.
- Own probe (`V2-C5-claude-2-probe.py`, real API router, real PostgreSQL via managed wrapper, run review-20261219215403-63370):
  PYTHONDONTWRITEBYTECODE=1 dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -c pyproject.toml --basetemp=OUT/V2-C5-claude-2-pytest -q -s OUT/V2-C5-claude-2-probe.py
  V2-C5 DC3 first: http=200 status=acknowledged version=1 created=1 reason=None
  V2-C5 DC3 replay: http=200 status=acknowledged version=1 created=0 reason=already_created_today
  V2-C5 DC1 control: first=saved replay=duplicate
  1 passed
- So DC3 never emits `duplicate`, and the same DC3 request_id with another body cannot be a request conflict (nothing is stored). The doc row and the unscoped replay sentence disagree with both code and contract (AC16 docs-agree-with-implementation). Reachable by an ordinary client retry; no damaged input. Impact is limited to documentation (no data or safety effect), so MINOR.

{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
