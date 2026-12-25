# S26 decided points, known limits and the expected guard result (do not report these again without new evidence)

## Decided
- S26-Q1 to Q6, the S26-G lines and S26-GF1 to GF7: reviews/S26-constraints.md (binding). The contract gaps and the items that could not be tested as written: reviews/S26-contract-gaps.md, merged into the contract.
- S26-Q1: new owner table `cost_scope_requests` in `smi_costs/schema.sql` (installed tables 97 to 98). S26-G45: the table has no row limit; the contract states the reason.
- S26-Q2: new boolean `[review].spending_operator` and flag `--spending-operator`; `monitoring_operator` is not reused.
- S26-Q3: the "source-dependent view" of the spec is the governed `task_lineage` inspector that the S1 task view opens. S26-Q4: new read tool `cost.allowance`; `AgentTools` has an optional keyword argument, so six-argument callers stay valid.
- S26-Q5: S26 may edit the 17 existing test entries and the protected `AGENTS.md` files exactly as the contract lists them; no assertion becomes weaker; the product owner approves them at sign-off.
- S26-Q6: the two writers share app.py, http.py, views.py, entry.mjs, catalogs.mjs, navigation.json, composition.py, AGENTS.md files, docs and four existing tests. Each edit is additive. Writer 2 merged second. ADR 0026 belongs to S26.
- W02 (owner decision D8) does not apply to S26.
- Gate and Answerer decisions: G4 (an exact replay of an unreadable saved claim gives 409 `cost_scope_request_conflict`, writes nothing, keeps the row), G11 and G13 (the reader checks the single-field and cross-field rules of the producer and the exact `amount()` spelling), G15 (TR4 strict, SR4 shows the marker, one row proves SR4 renders), G16 (`entries[].reason` kind `text`), G19 (S1 reasons and retry kinds), G20 (router-level SC1 errors give `refused`; only 5xx, network failure and timeout give `uncertain`), G30 (a changed first-page `next_cursor` drops and reloads the later pages), G32 and G33 (scope-wide counts, `unknown_cost`, `checked_at`, `decision` values `allowance_exhausted` and `period_inactive`), G35 (trusted file and stored allowance side by side), G38 (only `resend` and `discardUncertain` while F4 and F5 are set).

## Pre-review gate fixes (S26-GF1 to GF7)
Independent acceptance tests were run at the product head. The product defects that they found were fixed before this review:
- GF1: an applied read that changes the stored digest of the selected definition replaces F5 with the "digest changed" notice and row C5 (`acceptCurrent`); the draft stays (reducer and checker).
- GF2: `current_digest` of a 409 `cost_definition_changed` sits in the envelope `data`; the `error` object keeps its fixed keys (E76). No product change.
- GF3: when the reply budget cannot hold the worst SR3 page, each `unresolved` list is cut on its own as a capped list (at most 200 IDs, `unresolved_truncated` after the cut); the whole object does not become the marker (E15, E163).
- GF4: the text of a trusted operation may hold the operator CLI command name; the E59 token check applies to the overview codes only (E164). Contract only.
- GF5: the contract wins: texts under `spending.code.*`, the export `GUARD_REASONS`, the allowance view keys of AC12, and a blocked reason over an unreadable value is unreadable (AC6, E33; fixed in `smi_costs/ledger.py`).
- GF6: `apply_cost_definition` and `CostDefinitionRefusal` stay in `src/smi_review/spending_scopes.py`; `configuration/operator.py` imports them. The AC9 scan excludes both trusted files. Contract only.
- GF7: the allowance view loses `rate_version`, `measurement_basis` and `enforcement_basis`; the statement `versions` is built from the scope configuration. Two S26 test files and the recording `tests/client/spending-values.mjs` changed with it (S26 files, not base tests).

## Evidence at the review head
- Product code base: `7987374145f72e799e5345429368349ca5390016`. Reviewed head: the coord head after the merge of integration/pilot-roadmap-b at `a620e9f4`. Its product code is identical to `a620e9f4`; the scope is `git diff 7987374145f72e799e5345429368349ca5390016 a620e9f4 -- src tests tools docs pyproject.toml implementation-roadmap`.
- Writer 2 used Python 3.13.9. The seven failures that occur only on Python 3.14 do not occur there.
- Implementor full pytest at `f2d24732`: 7,781 passed, 6 failed, 109 errors. All 115 carry the error "server closed the connection unexpectedly" (test database, port 6543) or a 503 in the same window, while another writer ran database tests. The 111 test ids run again at `700a64fd`: 111 passed. Log: inputs/S26-full-suite.log. The pre-review gate fixes (GF1 to GF7) came after the implementation head; the full suite was not rerun after them (the gate fixes were checked with focused tests and the Node tests).
- Node: 700 of 700 at `07664c24`; 718 of 718 after gate fix 2. The model checker of the form state model: default profile 4,748 states to depth 8 and deep profile 844,883 states to depth 12 at `07664c24`; after GF1 the world allows two file changes (default 7,072 states, deep 1,397,823 states); both exhausted, no violation.
- Check record S26-r1 (inputs/S26-r1-check-record.json) at the record of the code head: guard stop only. Expected diagnostics: 43 ASSERTION_CHANGE, 19 TEST_CHANGE (the approved S26-Q5 lines), 8 PROTECTED_CHANGE (six AGENTS.md files, `tools/registry_literal_exceptions.toml` with one entry, `tools/docs_freshness_allowlist.toml` with one unused entry removed). Do not report them. The test stages are not in the record.
- Holdout tests (written by separate authors, not shown to the Implementor): not described here.

## Known limits
- No real browser was run; the screen is tested with a DOM shim and the real routes. The checklist in `docs/client-review-checklist.md` has the S1 state "not run".
- No live provider request. HEAD requests to the real server give 501 at base and at head.
- Intermittent database tests (for example the ready-file race in `tests/test_h1_round6.py`) can fail at random in full runs and pass alone. They are not S26.
- The protected files wait for owner approval at sign-off (S26-Q5).
- Round 2 and 3 correct only MAJOR and BLOCKER findings; MINOR findings become known issues.
