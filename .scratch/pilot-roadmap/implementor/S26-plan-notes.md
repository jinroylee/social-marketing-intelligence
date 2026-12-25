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

## Gap merge

Inputs: `reviews/S26-contract-gaps.md` (G1–G45, 12 items that cannot be tested, 10 missing existing tests), `reviews/S26-constraints.md` and `answers/S26-g1-decisions.md`. Base `c30ef027`; `src/`, `tests/`, `docs/` and `tools/` equal `c04585b2`. Lessons applied: IMPLEM-001 (read the code before each claim), IMPLEM-011 and IMPLEM-017 (checker alphabet and mutations), IMPLEM-019 (driver-level damage), IMPLEM-022 (stubs from one recorded response).

### Questions of intent (each follows its constraint line)

- G4 → AC7 step 3 and `scope_request`: a claim that cannot be read gives 409 `cost_scope_request_conflict`, no write (E114).
- G11 → AC6 text, currency and cross-currency readers (E121).
- G13 → AC6 stored decimal: only the `amount()` spelling (E123).
- G15 → AC6 last bullet, Risk flags, Out of scope: TR4 stays strict (E125).
- G16 → AC6 and AC15 kind `codeOrText` (E126). The same kind now covers `admission.reason` (G17), because a guard may store any text of 1–200 code points (`admission.py:110-116`).
- G19 → the S1 reason table in Definitions (E129).
- G20 → AC16 outcome-to-event mapping (E130).
- G30 → AC18 SR2 page rule (E140).
- G32 → AC12 allowance view keys and statement keys with scope names (E142).
- G33 → AC12 `decision` order, which copies the order of `admission.py:90-104` (paused, period, blocked, exhausted) (E143).
- G35 → AC2 labelled sides (E145).
- G38 → AC16 row C2 (E148).
- G45 → AC7 and Risk flags: no row limit, with the reason (E155).

### Other gaps (the expected output is now binding)

- G1: `ReviewApp(cost_scopes=...)` from `compose`; default `()` (E111).
- G2: `spending_operator` joins `effective` (`settings.py:356`) only when true, so the digest stays (E112).
- G3: independent flags; E113 is the 2×2.
- G5–G9: one fetch rule in AC6. Tolerant reads select each field with `jsonb_typeof` and `#>>`, numbers as text and times with `isfinite`; Python decodes no stored JSON. SC1 compares the stored document with the jsonb `=` in SQL, so a damaged document is a `cost_scope_conflict`, not a 503 (E115–E119).
- G10: readers for counts (digit string) and actor records (E120).
- G12: null by classification (E122). G14: the 37-digit bound is for stored fields only (E124).
- G17: `GUARD_REASONS` with an AST drift test; values outside it show as stored text (E127).
- G18: the premise is removed. `cost_scope_request_conflict` is an S1 code in `spending_reads.py`, not a `COST_CODES` value. The owner returns `held` with the saved claim, and `apply_cost_definition` decides the conflict. `COST_CODES`, `STORED_REASONS`, `CONTROVERSY_REASONS` and the `discovery.runtimeReason` and `monitoring.storedReason` maps stay unchanged (E128). This also removes the `test_h3_registry_golden.py` edit and the `codes.py` edit, and it keeps S26 out of the monitoring maps of the first writer.
- G21: SC1 before the migration (E131). G22: two definitions, one scope (E132). G23: one `REPEATABLE READ, READ ONLY` snapshot per read, no row lock (E133).
- G24–G27: exact forms of `scope`, `limit`, cursor, digest (E134–E137). The cursor is now defined: base64url JSON `[t, id]` with microseconds or `±infinity`, at most 160 characters, and it must name a stored operation.
- G28: `COLLATE "C"` (E138). G29: paged reply shape and SR4 caps (E139). G31: JSON key `[scope, cursor]` (E141).
- G34: zero against unknown (E144).
- G36: summaries gain `provider`, `service`, `known_charge_bound`, `enforcement_basis`; parity rows P54–P58 map the task page (E146).
- G37: the shell canonicalizes the spellings that `uuid.UUID` reads (the legacy `identifier()` rule); SR4 now calls the task owner read, so an unknown or foreign task stays a 404 (`cost_task_attribution_not_found`). This keeps `test_task_retirement.py:125` and `docs/costs.md:88` true (E147, E161).
- G39: control rows C3, C4, C9 and the R9 exemption (E149). G40: focus rule (E150). G41: AST rule, `configure_scope` and `configure_scope_request` in the list (E151).
- G42: doc lines (E152). G43: table count rows of S21 and S22 (E153, Risk flags). G44: `cost.allowance` takes `{scope_id}` only (E154).

### Items that could not be tested

- AC16 table: rows C1–C10, first match applies. R9 names its exempt rows.
- AC17: fixed alphabet of 21 labels; `exhausted` defined; 25 named mutations (R1–R10, fact ends e1–e15); `seconds` recorded, not asserted.
- AC4: `unresolved_counts` and `unresolved_truncated`; each list at most 200.
- AC12: each statement value names its source field; one test compares them.
- AC6: E156 (one damaged and two good entries, with a near-miss).
- AC13: barrier after the operation insert; two task attempts; the test asserts the count, not the order (E160).
- AC18: `fetch` probe over a fake clock (E159).
- AC20: generator script and `MANIFEST.sha256` (E158); no history claim.
- AC21: key sets, list shapes and JSON types; run values by type only (E157).
- AC9: AST rule with near-miss rows (E151).

### Existing tests

- Added to the change table: `tests/test_discovery_display.py::missing_prerequisites` (it reads `allowance_figures` in `ledger.py`). Removed: `tests/test_h3_registry_golden.py` (G18). The table still has 17 entries; S26-Q5 approved "the 17 entries as the contract lists them", so the coordinator should confirm that the swap is covered.
- Extended entries: `test_costs.py` lines 239-242 and 249-252; `test_task_retirement.py` lines 108-113 and 125; `test_h3_registries_db.py` import at :67 and the `'y' * 5000` case (now the marker, above the producer bound). Each entry names the fact that it keeps.
- Added to the unchanged table: the golden test, the two code-map tests, the repository docs check, and the digest comparisons of `test_conversation_configuration.py`, `test_pilot_configuration.py` and `test_operator_commands.py`.
- `tests/test_task_retirement.py:94` names `cost_views` only in a docstring.

### Statements fixed

- Status line: the S26-Q and S26-G marks are binding (they were "binding after the answer").
- AC1: legacy spellings, statuses and page titles. AC5: the task owner read. AC7: owner returns `held`; no new owner code; check order names the server checks. AC9: forbidden list and AST rule. AC14: modules take API codes from `registry.mjs`. Interfaces: `codes.py` no longer changes; `cost_scopes` argument; `CostDefinitionRefusal`. Risk flags: driver-level damage, TR4 limit, registry scan, table count rows; size estimate raised.
- Counts: 22 ACs; 161 edge rows (E01–E161); 60 parity rows (P01–P60).

## Gate fix 1 (S26-GF1)

- An independent acceptance check found that an F5 of row C6 (`cost_scope_conflict`, `cost_scope_request_conflict`) stayed when a later applied read changed the stored digest of the selected definition. The human then had no `acceptCurrent`, but the server fact was newer than the conflict.
- The Answerer decided option (a) (`answers/S26-gf1-decisions.md`, `reviews/S26-constraints.md` S26-GF1): such a read replaces F5 with the changed-read F5, the row becomes C5, and the draft F2 stays. A scope that still conflicts is refused again on submit.
- Contract changes: AC16 F5 end event e16, rows C5 and C6; AC17 world with three file versions, the S26-GF1 oracle, M26 and the `rules` result; edge row E162.
- Counts after the fix: 22 ACs; 162 edge rows (E01–E162); 60 parity rows (P01–P60); 26 mutations.

## Gate fix 2

Decision lines S26-GF2 to S26-GF5 of `reviews/S26-constraints.md` bind.

- Item 2 (AC6, E33): `ledger.allowance_figures` gives the blocked reason `UNREADABLE` when the resolved IDs or the open commitments are `UNREADABLE`, for each classification. Before, a scope with no unknown entry, or a forecast-only scope, gave `None`.
- Item 4 (AC15, E56, E126, E97): the `COST_CODES` texts move from `spending.costCode.*` to `spending.code.*` in EN and KO; the map is `SPENDING_MAPS.code`. The `spending.*` key count stays 768.
- Item 5 (AC15 G17, E60, E127): `spending-display.mjs` exports `GUARD_REASONS`, which is the map `SPENDING_MAPS.guardReason` (one list).
- Item 6 (S26-GF3, AC4, E15, new E163): `reply.CappedList` accepts a path from the top of `data` for its count and truncated flag. SR3 declares each `unresolved` list as a capped list with its count in `unresolved_counts` and its flag in `unresolved_truncated`, so the budget cuts IDs from the end of each list and the `unresolved` object never becomes the marker. The shapes of other reads do not change (a key form gives the same paths as before).
- S26-GF4 (E59, new E164): contract sentence only; no product change.
- Contract: AC4 capped-list sentence (S26-GF3), the E59 sentence (S26-GF4), rows E163 and E164.
- Items 1 and 3 are not done: each needs an owner choice (see the result QUESTION).

### Gate fix 2, continuation (S26-GF6, S26-GF7)

- Item 1 (S26-GF6): contract only. AC7 says that `apply_cost_definition` and `CostDefinitionRefusal` live in `smi_review/spending_scopes.py` and that `configuration/operator.py` imports them for the CLI (import contract I10). AC9 names the two trusted files that the scan excludes. The Interfaces line follows. No product change.
- Item 3 (S26-GF7): the allowance view loses `rate_version`, `measurement_basis` and `enforcement_basis`. `UsageAccounting._scope_view` gives `ledger.scope_statement` the `versions` of the decoded scope; `operation_statement` takes `measurement_basis` from the allowance statement. The display schema `ALLOWANCE` loses the three leaves. AC12 says that `versions` names the scope configuration.
- Approved edits of S26 test files: `tests/test_s26_rules.py` (`test_e142`, the `versions` lines), `tests/test_s26_damage.py:231` (`test_e122` reads the null rate version from `versions`), the recording `tests/client/spending-values.mjs` (regenerated by `tests/test_s26_client_values.py`; 33 removed allowance key paths, no other shape change).
