# S26 round 1 summary

Base `7987374145f72e799e5345429368349ca5390016`. Implementation head `07664c2426a0118798680112fb7b456ab2aeac1a` on integration/pilot-roadmap-b.

## Files

Product code:
- `src/smi_costs/ledger.py` (new): the strict and tolerant decoders, the marker `UNREADABLE`, the allowance and operation figures, the decision and the statements.
- `src/smi_costs/schema.sql`: new table `cost_scope_requests`.
- `src/smi_costs/store.py`: the tolerant views, the operation page, the task operation views, `scope_request` and `configure_scope_request`.
- `src/smi_review/spending_reads.py` (new): SR1 to SR4 and SC1, their parsers, shapes and refusals.
- `src/smi_review/spending_scopes.py` (new): `apply_cost_definition`, which SC1 and `configure-cost-scope --section` both use.
- `src/smi_review/api/contracts.py`: `ApiFault` has an optional `data` mapping.
- `src/smi_review/app.py`, `http.py`, `server.py`, `views.py`: S1 composition and the S1 shell for `/costs`, `/costs/{id}` and `/tasks/{id}/costs`.
- `src/smi_review/configuration/`: `settings.py`, `entrypoints.py`, `composition.py`, `operator.py` for `[review].spending_operator` and `--spending-operator`.
- `src/smi_review/tools/__init__.py`: the agent tool `cost.allowance`.
- `src/smi_review/static/client/`: new `spending.mjs`, `spending-form.mjs` and `spending-display.mjs`; changed `catalogs.mjs` and `entry.mjs`.
- `src/smi_review/cost_views.py`: removed.
- `tools/registry_literal_exceptions.toml` (protected): one entry. `tools/docs_freshness_allowlist.toml` (protected): one entry removed.

Documentation:
- `docs/`: `README.md`, `architecture.md`, `client-review-checklist.md`, `costs.md`, `data-model.md`, `development.md`, `evaluation.md`, `local-review.md`, `user-guide.md`, new ADR 0026.
- `implementation-roadmap/traceability.md`.
- Six `AGENTS.md` files (protected): `src/smi_costs/`, `src/smi_review/`, `src/smi_review/api/`, `src/smi_review/configuration/`, `src/smi_review/static/client/`, `src/smi_review/tools/`.

Tests:
- New: `tests/test_s26_*.py` (12 files), `tests/s26_support.py`, `tests/s26_ledger.py`, `tests/client/spending*.mjs` (5 files), `tests/fixtures/s26/` (16 files).
- Changed: 15 existing files. `implementor/S26-r1-report.md` gives the exact lines.

## Behaviour

- **Reads.** SR1 `/spending` gives the definitions, their stored state and allowance, the stored scopes that no definition names and the operator flag. SR2 `/spending/operations` gives a page of operation summaries with a cursor (optional `scope`, `cursor`, `limit`). SR3 `/spending/operations/{id}` gives one operation with its entries, reconciliations and meter recoveries. SR4 `/spending/tasks/{id}` gives the newest 100 operations of one task and their allowances. Each list has a stated limit.
- **Command.** SC1 `/spending/scopes` configures one scope definition. It is available only when `spending_operator` is true. A changed definition answers `cost_definition_changed` with `current_digest` in the error `data`.
- **Damaged stored values.** A value that cannot be read shows as the unreadable marker. The other values stay. A figure that depends on an unreadable value is also unreadable, never zero. The strict reads of the cost owner are unchanged.
- **Agent tool.** `cost.allowance` reads the allowance of one stored scope.
- **Screen S1.** The spending URLs open the client in English or Korean. The scope form keeps a draft and asks for confirmation. A model checker examines the form reducer (default depth 8, deep depth 12).
- **Retired.** The server-rendered cost pages. `/costs`, `/costs/{id}` and `/tasks/{id}/costs` serve the S1 shell. Each retired page has a parity test against recorded base HTML.

## Checks at the implementation head

- Recorder `S26-r1`: record `07664c2426a0-1798142721663312000-e909f547a6254102ae6959100ab37a32.json`, exit 1, `valid` true. Findings: 43 ASSERTION_CHANGE, 19 TEST_CHANGE, 8 PROTECTED_CHANGE. Test stages not run in the record.
- Full pytest on Python 3.13.9 at `f2d24732`: 7,781 passed, 6 failed, 109 errors. All of them have the database connection error "server closed the connection unexpectedly" or a 503 in the same window. The 111 test ids, run again at `700a64fd`: 111 passed. The S26 test files at the head: 113 passed.
- Node: 700 passed, 0 failed, 0 cancelled. `node tools/check_client.mjs`: pass.
- ruff, mypy (14 changed Python files), import contracts (11 kept) and the docs check: pass.
- Model checker: default profile 4,748 states to depth 8 (0.201 s); deep profile 844,883 states to depth 12 (39.73 s); both exhausted, no violation.

## Not done

- No live provider request and no browser check. The S1 checklist in `docs/client-review-checklist.md` has the state "not run".
- HEAD requests to the real server give 501 at base and head.
