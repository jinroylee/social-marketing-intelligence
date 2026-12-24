# S26 plan notes (implementor2)

Goal: S1 lets the operator see actuals, commitments, forecasts and meter health, and select one scope that the trusted file defines. The smallest change that meets the spec: one new source-free adapter (4 reads, 1 command) over the installed cost owner, one shared ledger computation with a tolerant decoder, one owner claim table for the request ID, and three client modules on the URLs that already exist.

Base: `c04585b2` (coord, S20 installed). I read the S21 and S22 contracts for their file lists.

## Lessons applied

- IMPLEM-011: the facts F1–F7 of AC16 come from the rule text. Each fact has its start and every end event. The checker has a positive oracle for each rule, plus a no-stuck oracle (R9) and a never-returns oracle (R8). Its world answers each producer status.
- IMPLEM-014 and catalog C4.7: I ran `git grep` over `tests/` for the route set, the static file list, the 97-table count, the cost code set, the cost page text and the consumer list. All 17 existing-test edits are in one owner question (Q5).
- IMPLEM-015 and C3.7: each stored field has a reader with the producer bound, and each has a row with the value one above the bound (E28–E39). The ID-list bound is 201 because `target_ids` allows 200 and the bound failure adds one.
- IMPLEM-019 and C6.9: SC1 checks the saved request before every current-state check (E69–E71). The CLI has no request ID, so it does not run this check.
- IMPLEM-020: owner caps. `list` is LIMIT 100, `task_operations` is LIMIT 101, and SR1 has caps of 50. E12–E14 put the wanted item behind each cap.
- IMPLEM-021 and IMPLEM-023: one ledger computation serves the strict and the tolerant reads (AC6, E57). One predicate gives `can_configure`, `allowed_actions` and the SC1 authority (E58).
- IMPLEM-022 and C8.1: one recorded real response feeds the checker, the parity tests and the screen tests (AC21).
- IMPLEM-010 and C6.10: the claim primary key holds the check and the write in one transaction. A refusal leaves both tables byte-identical (E65, E77–E80).
- IMPLEM-001: the refactor of `store.py` changes a shared owner. E62 and E63 record the results of `allowance`, `read`, `list`, `task_operations` and readiness before the refactor, and assert them after it.
- IMPLEM-008: the AC9 structural scan runs on the real tree and lists the one allowed file (`configuration/operator.py`).
- IMPLEM-007: the S1 checklist steps get proofs with the real client module (E49).

## Design choices (reasoning, for the plan gate)

1. **Keep the URLs.** The three cost addresses serve the S1 shell, like S13 did for `/tasks`. Five client modules, two server views and one owner (`lineage/current.py`) link to `/costs/<id>` or `/tasks/<id>/costs`. With the URLs kept, none of them changes, and `monitoring.mjs` (first writer) stays untouched. `tests/test_conversation_http.py:88-89` passes because the shell holds the ID in `data-operation-id`.
2. **Tolerant reads in the owner, one computation.** Rule (3) of the ticket says that a damaged value must not give a 503. The admission path must stay strict, because it must fail closed. So `smi_costs/ledger.py` holds the arithmetic once, with two decoders. I rejected a second copy of the arithmetic in the adapter (catalog C5.5).
3. **Scope reads come from the trusted file.** `UsageAccounting` has no list of scopes. SR1 lists the definitions of the file, and each one shows its stored state. A new owner read `stored_scopes` shows the stored scopes that the file no longer names. They can hold liabilities that are still outstanding, and hiding them would hide those liabilities (experience first).
4. **The scope command reuses the S03 path.** `apply_cost_definition` is the function that the CLI and SC1 both call (S26 §Owners: "instead of a second path"). The CLI keeps `request=None`, so its output does not change (E61).
5. **Command order.** Saved request (3) comes before existence (4) and the digest check (5), so an exact replay over a changed file is `duplicate` (C6.9). The operator check is first, because the shared order puts authority first.
6. **Stale edit.** The browser sends the digest of the document that it showed. A changed file gives 409 `cost_definition_changed` with the current digest. The reducer keeps the selection, and `acceptCurrent` takes the new digest without a send (S26 §Failure: "stale operator edits preserve input and conflict").
7. **Reads are open to the workspace actor.** The legacy cost pages were open to the local actor with no role. S1 reads keep this rule. Only the form needs the spending operator ("protected operator forms", S26 §Scope). I did not make this a question, because it keeps the base behaviour.
8. **No ceiling, pause or route form.** A ceiling amount is spending authority, and S26 §Scope forbids a form that grants it. `set-cost-ceiling` and `bind-cost-route` stay CLI-only. S1 shows their names in `trusted_operations`.
9. **Result statement.** I applied the ten items to the allowance view and to SR3, because these are the results that an operator acts on. `market_coverage` and `source_coverage` are `not_applicable`, because cost reads are source-free.
10. **Catalog placement.** The checker validates only `catalogs.mjs`, so the keys must go there. The `spending.*` block goes before the first `task.` key in each locale. S21 and S22 add `monitoring.*`, `investigation.*` and `promotion.*` near line 2392 and later, so a text merge is not likely to conflict.

## Questions for the product owner

**Q1. Request-ID storage (DDL).** Rule (5) says that each operator form carries a request ID and is idempotent, and catalog C6.9 needs a "same ID, changed body" conflict. Today `configure_scope` keeps no request ID. Options:
- (a) New owner table `cost_scope_requests` in `smi_costs/schema.sql`. Installed tables go from 97 to 98, and 4 test lines and `docs/data-model.md` change. This is the pattern of `monitoring_detection_requests`: an owner claim, not an API receipt table.
- (b) No storage. Idempotency then comes only from document equality, a changed body with the same ID is not detected, and rule (5) and C6.9 are not met.
- (c) A new column on `cost_scopes`. This keeps only the first request, so a replay of a second request that gave `unchanged` cannot be proved.
Recommendation: (a). S21 and S22 keep 97 tables, so the count edit does not conflict with them.

**Q2. Operator context.** No cost operator setting exists. Options:
- (a) New boolean `[review].spending_operator` with the flag `--spending-operator`, the same pattern as `monitoring_operator`. This changes `settings.py`, `entrypoints.py` and `composition.py`; S20 also changed `composition.py`.
- (b) Reuse `monitoring_operator`. This joins two unrelated authorities.
- (c) Any local human actor is the operator, as in the CLI. This conflicts with "explicit configured human operator context" (S26 §Owners).
Recommendation: (a).

**Q3. S26-A05 "source-dependent view of this screen".** All S1 reads are source-free, because cost records keep no source value (`smi_costs/AGENTS.md`). Options:
- (a) The source-dependent view is the `task_lineage` inspector (TR4, governed) that the S1 task view opens in the S1 shell. Revocation removes it at the next revalidation (AC18, E85).
- (b) Return SPEC CONFLICT for A05.
- (c) Drop the clause and keep only the freshness and catalog clauses.
Recommendation: (a). `entry.mjs` already mounts the inspector with URL selection in every shell except the graph shell, so it needs no new client code.

**Q4. "Agent tools can read allowance."** No agent tool reads allowance today. Options:
- (a) Add the read tool `cost.allowance` (AC19). `AgentTools` gets an optional keyword argument, so the six-argument callers stay valid. This changes `tools/__init__.py`, `tools/AGENTS.md` and the tool section of `docs/local-review.md`.
- (b) No tool. The spec sentence then only states that no tool reconciles or recovers, which is already true.
Recommendation: (a). It is small, and it makes the spec sentence true.

**Q5. Approval of the existing-test and protected-file edits.** There are the 17 test entries of the contract table "Existing tests that S26 changes". There are also the protected `AGENTS.md` files of `src/smi_costs/`, `src/smi_review/`, `src/smi_review/api/`, `src/smi_review/configuration/`, `src/smi_review/static/client/` and, with Q4 (a), `src/smi_review/tools/`. No assertion becomes weaker. Options: (a) approve the list as written; (b) approve with changes. Recommendation: (a).

**Q6. Coordination with the first writer (for the coordinator).** These files are also named by S20, S21 or S22:
- `app.py`, `http.py` and `catalogs.mjs`.
- The two client and review `AGENTS.md` files.
- `docs/local-review.md`, `docs/architecture.md`, `docs/data-model.md` (S21 and S22 keep 97; S26 writes 98), `docs/user-guide.md`, `docs/development.md`, `docs/client-review-checklist.md` and `implementation-roadmap/traceability.md`.
- `composition.py`.
- The tests `test_decisions_commands.py::test_e64`, `test_graph_screen.py` `STATIC_FILES`, `test_semantic_alerts.py` (the S22 entry and my lines 321-322) and `h3_registry_scan.py` (S20 changed line 80; I change line 76).

Each S26 edit there is additive (one route tuple entry, three asset names, one key block, one shell branch, new doc sections). Options:
- (a) The ticket that merges second adds both changes, the S22 rule.
- (b) S26 waits until S22 merges.
- (c) The coordinator moves one shared file to one writer.
Recommendation: (a). The ADR number 0026 is free at `c04585b2`; the S21 and S22 contracts add no new ADR.

## Risks I see

- The `store.py` refactor touches the admission path. E57, E62 and E63 guard it, and the full cost test files run before the first S1 code commit.
- SR4 shows up to 100 summaries plus one allowance view for each scope. Each summary needs one owner view (the base `list` already reads 100 operations one at a time). No new performance bound is claimed.
- The display schema must enumerate the keys of the Responses token usage entries. The producer key-tree test of AC15 finds any missing key.
