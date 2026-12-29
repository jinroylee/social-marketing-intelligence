# C3 — REAL, MINOR

The stored endpoint reader accepts strings that cannot be endpoint text. Contract Definitions and AC5 require the canonical HTTPS base form, bounded to 200 characters; AC8 exposes that stored value in MR8. `docs/local-review.md:689-691` describes the unreadable marker and the endpoint as a base address. The stored-value section of `monitoring_reads.py` also states that values the owner does not write become unreadable.

The new `CONFIGURATION['endpoint']` at `src/smi_review/monitoring_reads.py:260` uses `text`, whose sole check is `isinstance(value, str)`. Both controversy (`:517`) and semantic shift (`:569`) use that projection. The issue is new in part A and is not excluded by the decided list. The input requires synthetic stored-value damage, so MINOR is appropriate.

Evidence (independent pure probe; no database access):

```text
Command: PYTHONPATH=src /Users/makinarocks/smi-h2/environments/review/754e443bca48412aa66e717c789191f6/bin/python -B /Users/makinarocks/smi-h2/outputs/review/754e443bca48412aa66e717c789191f6/dispatches/M2-r1-review/c3-v2-projection.py
valid accepted "https://gateway.example.com:8443/openai/v1" mark={"state": "unreadable", "code": "monitoring_value_unreadable"}
wrongtype refused {"state": "unreadable", "code": "monitoring_value_unreadable"} mark={"state": "unreadable", "code": "monitoring_value_unreadable"}
null refused {"state": "unreadable", "code": "monitoring_value_unreadable"} mark={"state": "unreadable", "code": "monitoring_value_unreadable"}
arbitrary refused "not_an_endpoint" mark={"state": "unreadable", "code": "monitoring_value_unreadable"}
userinfo refused "https://password@host/v1" mark={"state": "unreadable", "code": "monitoring_value_unreadable"}
unicode refused "https://\ucfe0\uc158.example/v1" mark={"state": "unreadable", "code": "monitoring_value_unreadable"}
oversize refused {"length": 1000, "prefix": "xxxxxxxxxxxxxxxxxxxx"} mark={"state": "unreadable", "code": "monitoring_value_unreadable"}
```

`accepted`/`refused` is the result of the real `endpoint_text` validator; the following value is the result of the real shared MR8 `fields(..., CONFIGURATION)` projection. This independently corroborates the defect. I rely on the candidate's PostgreSQL/full-route reproduction for end-to-end reachability (`own_repro=false`); the requested serial DB slot was not granted, so I ran no database command.

```jsonl
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":false,"evidence":"Independent canonical-validator/shared-MR8-projection probe reproduced arbitrary, userinfo, Unicode and 1000-character strings passing unchanged; valid and wrong-type/null controls behaved as expected. Both changed MR8 methods share the predicate. Candidate PostgreSQL/full-route reproduction supplies end-to-end reachability; no DB grant was received or DB command run."}
```
