# C3 — REAL, MINOR

Voter: claude-1. own_repro=true. The damage is synthetic SQL input, so MINOR is appropriate.

Evidence:
- AC5 defines the stored endpoint as canonical endpoint text; AC8 exposes it in MR8. `docs/local-review.md:689-691` defines the unreadable marker and calls this field a base address. The stored-value interface comment in `monitoring_reads.py:161` says a value its owner does not write becomes unreadable; edge-case catalog C3.7 requires damaged stored leaves to use that class.
- The new `src/smi_review/monitoring_reads.py:260` instead uses `text`, which accepts any string. `endpoint_text` rejects each malformed string below. Both MR8 methods use this projection. Part A adds this field; the base has none.
- My independent probe `c3-v1-probe.py` creates successful assessments with the real owners and fake transport, changes only the endpoint JSONB field, and invokes the real API router. Valid, wrong-type and null controls were included. No source writes or external network calls.
- Managed wrapper run `review-20261229180320-79218`: exit 0; `2 passed`. Literal selected output:
```text
controversy valid producer_accepts=True 200 "https://gateway.example.com:8443/openai/v1"
controversy wrongtype producer_accepts=False 200 {"state": "unreadable", "code": "monitoring_value_unreadable"}
controversy invalid producer_accepts=False 200 "not_an_endpoint"
controversy userinfo producer_accepts=False 200 "https://password@host/v1"
controversy unicode producer_accepts=False 200 "https://\ucfe0\uc158.example/v1"
controversy oversize producer_accepts=False 200 {"length": 1000}
semantic_shift invalid producer_accepts=False 200 "not_an_endpoint"
semantic_shift userinfo producer_accepts=False 200 "https://password@host/v1"
semantic_shift unicode producer_accepts=False 200 "https://\ucfe0\uc158.example/v1"
semantic_shift oversize producer_accepts=False 200 {"length": 1000}
```

```jsonl
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true,"evidence":"Independent SQL-damage probe c3-v1-probe.py through mandatory managed wrapper, run review-20261229180320-79218, exit 0, two tests passed. Both MR8 methods return malformed, userinfo, Unicode-host and 1000-character endpoint strings as data instead of the documented unreadable marker; valid endpoint and wrong-type/null controls behave correctly. Synthetic input only."}
```
