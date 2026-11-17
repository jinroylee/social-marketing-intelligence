# H2 round-1 correction summary

Merged contract rows R126–R130. Updated writer projection/refresh, directory-link resolution, document conflict diagnostics, filesystem ancestry checks, credential-token screening, run-ID handling, Unicode/special-file metadata validation, vote exclusions and versioned lifecycle responses.

Dispatch artifacts now use dispatches/ and execution artifacts use runs/. Execution and acceptance retain attempt-bound lock probe receipts with acquisition/control and cleanup observations. Configuration drift refusal remains; docs describe validated retirement/recreation.

Updated ADR 0024 historical provenance, development/module instructions and the coordinator handoff. Added controlled regressions and public test helpers. Documentation rows use independent contract/mutation checks. Default tests no longer read the excluded private handoff.

389 H2 tests, 972 H1 tests and 49 Node tests passed. Lint, docs and catalog checks passed. Read-only candidate projection passed for implementor/review/validator without materialization. The product recorder ran at 5022f4bbee8d87909717d0ee13c4cfddc9c5fddb and returned CHECK_FAILED/1 with exactly the two new module instruction paths reported as PROTECTED_CHANGE. Python/Node stages were not run in that attempt. Real activation/provisioning/paired acceptance and human protected approval remain pending.
