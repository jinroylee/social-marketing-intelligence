DONE
M1 cancelled by the owner before a contract; no commit
head SHA: c03949f8baaf15a38cee8d3b36888f5e7d8a16ea (integration/pilot-roadmap-b, clean worktree; an uncommitted contract draft was deleted; no product code, test or tool changed)

Facts for a later ticket on the model route:
1. Pins (read): `tests/test_s29_configuration.py:152-161` compares the digest and the full readiness rows with `tests/fixtures/s29/base-configuration.json`. A new readiness field or digest key must be absent when its configuration key is absent.
2. OpenAI is fixed in code at `responses/__init__.py` (`document()`, the allowlisted snapshot), `responses/http.py` (host, path), `smi_costs/admission.py:190` (provenance) and `configuration/readiness.py:109` (scope `openai`/`responses`). The tests also construct `ProviderOperationAdapter`, so a new argument must be optional.
3. Outcomes (read): an invalid usage, model, status or tier, or a response above a bound, becomes `meter_failure` and the reservation stays. A refusal is `refused` for criteria and ranking only; answer, positions and attitudes store `invalid`.
4. Possible installed defect (isolated function calls, not a full run): `decode_json` and the criteria validator raise `RecursionError` for 100,000 nested lists, and their `except` lists do not name it. The criteria validator, with `structured_profile` stubbed, accepts U+0000 and a lone surrogate; storage was not tested.
5. Client (measured in a deleted scratch copy): catalog maps for provider, service and provenance outside `MONITORING_MAPS` and `SPENDING_MAPS` broke none of the tests that I ran (the monitoring and spending client tests without the form model checkers, `test_s20_client_display.py`, `test_s26_client_display.py`). The full suite was not run.
