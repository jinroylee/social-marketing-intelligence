# H3 plan notes (implementor)

Contract: `.scratch/pilot-roadmap/contracts/H3-contract.md` (16 ACs, rows R1–R90). Baseline `fb3552c`. Spec: control checkout `.scratch/pilot-roadmap/harness/tickets/H3-docs-freshness-registries.md`. The spec cites no section of `POPOSAL.md` or `docs/functional-requirements.md`, so I did not use them.

## Lessons applied

- IMPLEM-002: the installed `check_docs(root)` predicate and its messages stay exactly as they are (AC5, R80). Freshness is added beside it, and the existing link checks are not replaced.
- IMPLEM-004: the scanner is linear, and AC7/R52 add a doubling-time test. The TOML parser is the only recursive input, and R32 bounds it.
- IMPLEM-005/006: R74 has one row per emission mechanism for the "one spelling" rule. R33–R38 cover each CLI form (console script, `python path`, `python -m`, `uv run`, abbreviation, subcommand).
- IMPLEM-007/009: R85–R89 (real launches, foreign venv, exported variables).
- IMPLEM-008: AC8/R90 apply the check to the real tree, and the report lists every allowlisted or corrected mention.
- IMPLEM-010: AC6/AC9/R83. Validation finishes before any output, and the check never writes.
- IMPLEM-013: R4, R8, R41, R42. Matching uses the Git listing with exact bytes, not filesystem lookups that fold case.
- IMPLEM-014: AC16 lists every doc and AGENTS.md sentence to update.
- IMPLEM-015: R53–R55 put hostile values into each stored column that a covered consumer reads back (`ingestion_runs.waiting`, `cost_admissions.reason`, polling occurrence `reason`), using SQL.
- IMPLEM-017: at handoff I will map each row to the test that proves it.
- IMPLEM-001/003/011/012/016: these apply to corrections and to the shared-server tests. I will follow them in later rounds. No second method version is added (C4.3 is not applicable).

## Survey facts that shaped the design

- Docs probe (tracked `*.md` without roadmap and scratch, 3,656 inline spans): with a loose resolver, 35 path spans and about 22 name spans do not resolve. Only 2 dotted-symbol spans fail a strict class/member check (`AcquisitionTasks.live_discovery_enabled=True` at `docs/tasks.md:505`, `ResponsesHTTPTransport.connection_factory` at `src/smi_campaigns/interpretation/AGENTS.md:3`). Most failing paths are H2 runtime paths with `<role>` placeholders, runtime file names (`layout.json`, `result.md`, `selections.json`), protected-path examples (`.codex/`, `.cursor/`) and `tools/check_approvals.json` (absent at baseline). A strict check is therefore feasible with an allowlist of about 40–60 entries plus a few doc corrections.
- The ERD has two conceptual diagrams with CamelCase entities ("Product domain model" and "Operational relationships"). Every snake_case entity is a real table. AC4 checks snake_case entities only.
- `tools/h1/evidence.py` `STAGES` fixes the recorder's stage list. A new `check.py` stage would change the record schema, so freshness runs inside the existing `docs` stage. `check.py` stays unchanged.
- The existing test `tests/test_repository_checks.py` calls `check_docs(tmp_path)` on a tree that has no allowlist and asserts exact error counts. So `check_docs()` keeps its contract, freshness is a separate function that `main()` calls, and a missing allowlist means no exemptions, not an error.
- Code-set inventory (subagent sweep, spot-checked by me at `task_views.py:82-90`, `views.py:456-459`, `lineage/__init__.py:96-111`, `operator.py:20-61`, `reader.py:106`, `evidence.py:196`, `api/contracts.py:12-30`): 17 sets cross a module boundary. The spec defines "crosses" as consumed by another module, a document or a test. Read literally, that covers almost every `EvidenceError` vocabulary in every owner (ingestion 82, knowledge 53, tasks 77, costs 48, recent 40, polling 33, configuration 40 distinct literal codes found by an AST scan). That scope would be about 350 codes and 600 sites.

## Design options considered

1. **Where freshness lives.** (a) Inside `check_docs.py`. (b) A sibling `tools/docs_freshness.py` that `check_docs.py` `main()` calls. (c) A new `check.py` stage. I chose (b): it runs alone, keeps `check_docs()` unchanged, and needs no record-schema change. (c) would change `tools/h1/evidence.py`.
2. **What counts as "names".** (a) Every backticked span. (b) Spans, plus shell fences, ERD entities and nested-AGENTS links. (c) A prose parser. I chose (b), with an explicit class order (AC3). Routes, phrases and JSON fragments are not examined. They are listed as not examined so that review can test the boundary.
3. **Resolution strength for names.** (a) Substring of the corpus: almost every word resolves. (b) Token, definition or whole-literal match. I chose (b). Tests are excluded from the corpus except for documents under `tests/`, so a code that survives only in a test assertion still fails.
4. **Signature keywords.** Checking `k=` against parameters catches renamed keyword parameters, which are a common drift. The probe found almost no baseline failures. It is included as kind `parameter`; see Q8.
5. **Registry scope.** (a) Every crossing set (about 350 codes): very large diff and high regression risk. (b) Sets that a consumer outside the owner *enumerates* (allowlist or map) or that a document lists, where one owner emits them: API errors, retry kinds and next actions, ingestion waits, costs, recent, polling. Multi-owner open vocabularies and sets whose consumers drop or crash on unknown values are excluded and listed with reasons. (c) API sets only. I chose (b); see Q1 and Q2.
6. **Registry form.** `StrEnum` members are `str` subclasses. Their `repr` differs, and `type(x) is str` checks exist in places. So the registry uses plain `str` constants plus `frozenset`s (AC10, R78).
7. **Client.** The browser client cannot import Python. Options: (a) a generated `registry.mjs` plus an equality test; (b) a JSON file that both sides read. That would need `import … with {type: 'json'}` and static serving of `.json`, which may change what the server serves. (c) Keep the JS literals and add a parity test only. I chose (a); see Q5.
8. **Emitted-code detection.** Emission uses many mechanisms (`raise`, `require(cond, code)`, dict `reason`, loop tuples such as `polling/route.py:49`, positional `_finish(..., 'live_x_response_unavailable')`). A total static proof is not possible. The contract uses a closed recognition list (AC13), like H1's closed additive scope, and it names what is outside. "One spelling" (AC12) is total: any literal equal to a registered code fails, except entries in the exception file.

## Questions for the product owner

1. **Q1 — Registry scope.** Read literally, §Req 2 covers nearly every `EvidenceError` vocabulary, because the lineage allowlist and the HTML `ERRORS` map enumerate codes from 5+ owners. Options: (a) all crossing sets now (about 350 codes and 600 sites, product diff over 2,000 lines); (b) the contract's covered table (API, ingestion waits, costs, recent, polling; about 190 codes and 200 sites), with the AC11 exclusions and a follow-up ticket for the task-failure/HTML-error vocabularies; (c) API sets and ingestion waits only. **Recommendation: (b).**
2. **Q2 — Unknown-code handling that drops or raises.** For interpretation statuses, the lineage view drops an unknown value and `task_views.interpretation_panel` raises `KeyError`. For campaign coverage reasons, `views.py:459` raises `KeyError`. §Req 3 requires a documented fallback that is "not dropped". §Req 4 forbids any response change. Options: (a) exclude these sets in H3 (the contract's default) and open a follow-up; (b) include them and accept an intended change for unknown values only (a new fallback label or value), with §Req 4 read as "byte-identical for registered codes"; (c) include them and document the current drop or `KeyError` as the fallback. **Recommendation: (a).** If you want them in H3, choose (b) and name the fallback strings.
3. **Q3 — Does a test make a set "cross"?** §Req 2 says a set crosses when "another module, a document or a test" consumes it. Almost every set has a test, so this would remove "module-private" as a category. Options: (a) tests alone do not make a set cross; tests are consumers of covered sets only; (b) literal reading. **Recommendation: (a).**
4. **Q4 — Owner of codes that two modules emit.** The 4 codes that both recent and polling emit (AC10) are placed in the recent registry (polling already imports recent). Options: (a) the lower module owns them (contract); (b) duplicate ownership, which §Req 2 forbids. **Recommendation: (a).**
5. **Q5 — Client registry.** Options: (a) a generated `static/client/registry.mjs` plus an equality test (contract); (b) shared JSON with import attributes, which needs `.json` static serving and browser support; (c) JS literals plus a parity test only. **Recommendation: (a).**
6. **Q6 — Checked documents.** The contract checks `docs/**`, `README.md`, `GLOSSARY.md` and every `AGENTS.md`. It does not check `implementation-roadmap/`, `POPOSAL.md` or `FR.md`, because they describe planned items that do not exist on purpose. Options: (a) as in the contract; (b) also check them, with per-file allowlists. A per-file allowlist is not "narrow". **Recommendation: (a).**
7. **Q7 — Protect the new files.** `tools/docs_freshness.py`, the allowlist, the literal-exception file and the generator are not protected by H1 today. An agent could allowlist drift without your approval. Options: (a) add them to the H1 protected list (`tools/h1/git_inputs.py` `protected()`, the `docs/development.md` list and the new guard tests; this is a protected change); (b) leave them unprotected and rely on review. **Recommendation: (a).**
8. **Q8 — Keyword-parameter check.** Options: (a) check the `k=` keywords in documented calls against parameters (contract, kind `parameter`); (b) check callables only. **Recommendation: (a).**
9. **Q9 — Documented-list marker.** The contract uses `<!-- registry: <name> -->` … `<!-- /registry -->` around the backticked codes in a doc. Options: (a) HTML comment markers (invisible when rendered); (b) a fixed heading convention. **Recommendation: (a).**
10. **Q10 — Drift found (Appendix B).** H3 changes no code values. Options: (a) record each item as a follow-up issue and change only doc lists (contract); (b) fix the behavioural drift in H3, which needs a behaviour change. **Recommendation: (a).**

## Appendix A — baseline codes found by AST scan (lower bound for the golden test)

The scan covers `EvidenceError`/subclass/`ConfigurationError`/`ApiFault`/`require` calls, dict `reason`/`code` values and `*reason` assignments. The implementor's golden test may add codes found by other mechanisms and give their `file:line`.

- **smi_costs (48):** awaiting_final_measurement cost_accounting_period_inactive cost_admission_conflict cost_allowance_exhausted cost_ceiling_scope_mismatch cost_control_missing cost_coverage_unavailable cost_currency_mismatch cost_measurement_basis_mismatch cost_measurement_conflict cost_measurement_outside_period cost_meter_failure_already_recovered cost_meter_failure_unreconciled cost_meter_recovery_conflict cost_operation_already_executed cost_operation_conflict cost_operation_in_flight_or_uncertain cost_operation_not_found cost_rate_version_mismatch cost_reconciliation_conflict cost_reconciliation_target_not_outstanding cost_route_conflict cost_scope_conflict cost_scope_not_found cost_scope_not_metered cost_scope_paused cost_task_attempt_required cost_task_attribution_not_found cost_task_resolver_unconfigured forecast_scope_has_meter invalid_cost_classification invalid_cost_currency invalid_cost_decimal invalid_cost_final_outcome invalid_cost_measurement_basis invalid_cost_pause invalid_cost_period invalid_cost_reconciliation_targets invalid_cost_reconciliation_time invalid_cost_recovery_targets invalid_cost_recovery_time invalid_cost_time invalid_cost_uncertainty invalid_dispatch_guard_reason provider_report_required provider_service_bound_or_meter_violated synthetic_service_bound_violated unsupported_cost_route_contract
- **smi_monitoring/recent (40):** invalid_evidence_purpose invalid_monitoring_topic invalid_monitoring_topic_key invalid_monitoring_topic_query invalid_recent_x_capacity invalid_recent_x_capture_id invalid_recent_x_coverage invalid_recent_x_fixture invalid_recent_x_metrics invalid_recent_x_native_id invalid_recent_x_page invalid_recent_x_policy invalid_recent_x_record invalid_recent_x_request invalid_recent_x_source_time invalid_recent_x_text invalid_recent_x_time invalid_recent_x_version invalid_recent_x_window monitoring_operator_required monitoring_source_policy_not_found monitoring_topic_limit monitoring_topic_not_found monitoring_topic_request_conflict monitoring_topic_revision_limit monitoring_topic_version_conflict monitoring_window_not_found recent_x_capture_conflict recent_x_collection_not_permitted recent_x_file_limit recent_x_file_record_limit recent_x_fixture_unavailable recent_x_observation_limit recent_x_observation_not_found recent_x_policy_limit recent_x_policy_version_conflict recent_x_route_unavailable recent_x_timezone_required recent_x_window_limit recent_x_withdrawal_limit
- **smi_monitoring/polling (33 found, plus 5 known from loop tuples and positional args):** invalid_live_x_credential invalid_live_x_gate live_x_cost_configuration_required live_x_elapsed_limit live_x_indexing_delay live_x_invalid_body live_x_invalid_identity live_x_invalid_json live_x_invalid_metrics live_x_invalid_pagination live_x_literal_query_required live_x_partial_error live_x_pending_or_http_uncertain live_x_recent_time_limit live_x_request_byte_limit live_x_response_byte_limit live_x_response_record_limit live_x_save_deadline live_x_source_cooldown live_x_transport_uncertain live_x_unavailable monitoring_poll_activation_conflict monitoring_poll_activation_limit monitoring_poll_already_active monitoring_poll_authority_changed monitoring_poll_occurrence_limit monitoring_poll_reactivation_required monitoring_poll_session_lost monitoring_poll_worker_required; plus live_x_disabled live_x_operation_authorization_required live_x_source_use_authorization_required live_x_credentials_required (`route.py:49-50`), live_x_response_unavailable (`store.py:143`). Shared with recent and owned there: invalid_recent_x_request invalid_recent_x_version monitoring_topic_version_conflict recent_x_collection_not_permitted.
- Operator `REASONS` at baseline has 69 strings and `STATUSES` has 10 (`operator.py:22-56`).

## Appendix B — drift recorded, not changed by H3

1. `provider_snapshot_pending_limit` is in the lineage allowlist (`lineage/__init__.py:22`), but no code raises it (it is only a Bright Data coverage outcome, `bright_data.py:262`).
2. These emitted task failure codes are missing from the lineage allowlist and show as `unclassified_failure`: `task_configuration_changed` (`worker.py:257`), `live_schedule_authority_required` (`:265`), `invalid_collection_wait`, `response_too_large`, and cost admission errors.
3. Readiness uses `cost_period_inactive` (`readiness.py:118`), and costs uses `cost_accounting_period_inactive` for the same condition.
4. These codes reach the operator from polling but are missing from operator `REASONS` and print as `operator_command_failed`: `invalid_recent_x_source_time`, `cost_operation_conflict`, `cost_measurement_conflict`, `invalid_dispatch_guard_reason`, `invalid_live_x_gate`.
5. The `docs/costs.md` refusal list has 4 items. `cost_coverage_unavailable` is only in prose. AC16 corrects the list (docs only).
6. `response_too_large` is both an API error code and an adapter `EvidenceError` code. This needs an exception-file entry under AC12 if the adapter is ever covered.
7. `ingestion_runs.waiting` stored as a non-object JSON value, or with an unhashable `code` (a list), raises at `reader.py:106` (`.get` on a non-dict, or set membership of a list). This is pre-existing. H3 keeps the behaviour unchanged and adds no row that asserts the crash.
8. Bright Data `unavailable_or_private` (`tiktok_oembed.py:159`) is not in the runner's `source_failures`. This may be intended.

## Plan gate merge (2026-11-22)

Source: control checkout `.scratch/pilot-roadmap/answers/H3-plan-gate.md` (APPROVED WITH CHANGES). I read only its Contract changes, Decisions and CONSTRAINTS sections. The constraints are copied to `.scratch/pilot-roadmap/reviews/H3-constraints.md`. The contract now has 17 ACs and 100 rows (R1–R100). The gap questions are decided separately; a second merge applies them.

### Contract changes pasted

- Definitions: Checked documents (`examples/**/README.md` is now checked), Repository listing (Git index plus existing untracked nonignored paths; equal in a full checkout and a sparse reader projection), Resolution corpus (Markdown never in it), new Crossing set, new Dropped/Masked.
- AC3 (`Name.member/member…` is a Symbol unless it resolves as a path; inserted as a paragraph before class 4), AC4 Symbol keyword rule, AC4 Name, AC6 (`category`, five values, the "existing repository item" rule, and "unknown or missing `category`" is not valid), AC7 (CPU time, minimum of three runs, ratio ≤ 3, also under load), AC8 (real-tree failure list first; stop at more than 80 entries), AC10 (appendix), AC11, AC12, AC13 (inserted after the first sentence, which ends at case (e)), AC15, AC16, new AC17.
- Rows R52 and R90 replaced. Rows R91–R100 added after R90.

### Consistency edits (not in the pasted text)

- Status line: plan gate result and the constraints path.
- AC6 invalid list also names "an unknown category". Rows R12, R19 and R20 now give a category in their allowlist entries (AC6 requires the key).
- AC10 table: the "at least …" code columns point to the appendix.
- AC13 case (d) also fails when an unknown code is dropped or masked (constraint 15).
- AC15: the new tests write nothing into the source tree, no baseline file is edited to add them, and AC17 is covered (constraints 8 and 18).
- AC16: "the allowlist and its categories"; `tools/AGENTS.md` also names the literal-exception file and the generator (constraint 21).
- New section "Consumer table (AC13)" and new "Appendix — registry contents (AC10)". Interfaces touched, Risk flags and Out of scope updated for AC17, `tools/h1/git_inputs.py`, the close sign-off and the follow-up issues.

### How each decision was applied

1. **Q1 (b).** The AC10 table is unchanged in scope. AC10 now requires the exact lists in the contract appendix before the first review round, and later codes by amendment. AC11 requires the report to list each excluded crossing set as a follow-up issue. The appendix is a placeholder now: the exact lists need the baseline emission scan, which is implementation work and is due before the first review round (constraint 11).
2. **Q2 (a).** AC11 keeps interpretation statuses and campaign coverage reasons excluded, and now states that H3 documents no drop or `KeyError` as a fallback and adds no fallback for them. The report records each as a follow-up with its unknown-value behaviour.
3. **Q3 (a).** New "Crossing set" definition. Test files are outside AC12 (constraint 13).
4. **Q4 (a).** AC10 unchanged (recent owns the four shared codes); consumer table row for polling imports (R72).
5. **Q5 (a).** AC12 append: deterministic generator, in-memory equality test, no build step; R97.
6. **Q6 (a) with change.** Checked-documents definition; R100; Interfaces touched.
7. **Q7 (a).** AC17, R98; AC16 protected-path list; Interfaces touched and Risk flags name `tools/h1/git_inputs.py` `protected()`.
8. **Q8 (a), bounded.** AC4 Symbol keyword rule (closed rule; unreadable or unparsable cases are not checked); R94.
9. **Q9 (a).** AC13 marker rule; R96.
10. **Q10 (a).** AC11 and Out of scope: Appendix B items are follow-up issues; H3 changes only document lists.

### Consumer table: what I checked and what is left

- I read the baseline sites cited in the table (`api/contracts.py:28,30,170`, `client/api.mjs:40-43,160`, `client/i18n.mjs:66-71`, `evidence.py:196`, `support/reader.py:106`, `operator.py:59,143`, `polling/store.py:221`, `recent_views.py:62`, the four meter-failure sites and `smi_costs/store.py:375`).
- Not yet located to a file and line: the task progress reader for waits and cost reasons, and the cost-reason pass-through in `smi_campaigns/responses` and supplementation (R69). The table names them by role; their exact paths go into the appendix before the first review round.
- `ApiFault` maps an unknown code to `unavailable` and an unknown retry kind to `unknown-external-response`. Both are registered values, so they are not "masked" only as documented generic fallbacks. The implementation must make sure `docs/local-review.md` states them as generic fallbacks (AC16 marked lists).

### Implementation consequences found while merging

- `src/smi_ingestion/contracts.py:66` types `waiting` as `Literal['provider_pending', 'provider_operation_ambiguous']`. AC12 forbids those literals in the owner module outside the registry. A `Literal` cannot take the `str` constants, so the annotation needs another form (for example a type alias defined in the registry module). The run-time behaviour does not change.
- `src/smi_review/static/client/freshness.mjs:73,101,136` uses `'unavailable'` as a withhold reason (another meaning). It needs an entry in `tools/registry_literal_exceptions.toml` (R77) or an exclusion from the AC12 client scan.

## Round-0 decisions merge (2026-11-22)

Source: control checkout `.scratch/pilot-roadmap/answers/H3-r0-decisions.md` (all sections read; its Rationale was not copied into the contract). After the merge, the contract has 17 ACs, 147 rows (R1–R147) and a 22-row consumer table. `.scratch/pilot-roadmap/reviews/H3-constraints.md` has 42 constraints: 23–42 are copied word for word, and constraint 7 now says 100 (constraint 32).

### Contract text pasted (section 5)

- Definitions: Resolution corpus replaced (test support files are in; skip rules for corpus files). Token, Owner module and AGENTS.md statements added. In Freshness failure line, the sentences about `<document>`, `<line>` and `<item>` are replaced by the pasted text. I also removed the old `<document>` sentence, because the pasted text restates it. I added the T7 detail "(lowercase hexadecimal; a character above U+FFFF is written as two UTF-16 units)".
- AC2 and AC3 replaced. AC4: the Command, Option, Module, Symbol and Name items are replaced, and the Path text is appended to the existing Path item. ERD entity and AGENTS.md link target stay. The (i)–(iii) branches of Symbol are written as a nested list, with the same text.
- Appends: AC1, AC5, AC6 (and the new `runtime_path` words), AC9, AC10, AC12, AC13 (slot table in place of the old emission-site sentences; new marker and documented-list sentence), AC16. AC8: 80 → 100.
- The consumer-table cell for `support/reader.py` is replaced.
- Rows R90 and R98 are replaced. Rows R101–R147 are added after R100.
- Two rows contained raw invisible characters, which I wrote as visible escapes with the same meaning. R131's expected item was written as raw U+2028 and U+202E. T7 requires `\uXXXX`, so I wrote ` ` and `‮`. R133 inputs: `"​"` (U+200B) and `" "` (U+00A0), which are TOML escapes for the same values.

### The three real-tree corrections

1. AC4 Name is now the whole-token rule (C3, T8, T9, constraint 25). R3, R5 and R12 still fail under it. R127 records the stated limit: a token that is only in a comment resolves.
2. AC13 clause (a) is now the per-registry slot table (C5, G36–G40, constraint 35). R146 records the baseline result before any site is edited.
3. The resolution corpus includes the test support files (C4, G5, constraint 25); R106.

### Not-testable items T1–T9

- T1: AC10 append, plus the appendix text. The appendix gives the module path, the constant-set name and the exact codes for each registry and subset, and the cost `text` fields with `file:line`. The first review round does not start before the appendix is complete. Until then, the lower bound applies.
- T2: consumer-table preamble. Clauses (c) and (d) are tested for each row that has a path. A row without a path at the first review round is a contract defect.
- T3: AC12 append names `tools/generate_client_registry.py` and its command (R145). R89 now names that command.
- T4: AC17 and the Interfaces section name `tools/generate_client_registry.py`, and R98 is replaced.
- T5: AC6 has a two-part verification sentence: test (R95, R23) and review (R90). The "existing repository item" rule is checked by review.
- T6: AC1 append and R132.
- T7: Freshness failure line definition and R131.
- T8: AC8 says 100, and so do constraint 7 and constraint 32.
- T9: AC4 Name (token rule) and AC4 Command (static parser reading). AC9 now also says that the check uses no JavaScript parser and reads Python source with the standard library.

### Conflicts C1–C9

- C1: AC3 opening sentence (the hexadecimal test comes first); R101.
- C2: the AC3 insert, scoped to spans that contain `/`; R102.
- C3: AC4 Name.
- C4: the corpus definition.
- C5: AC13 slot table.
- C6: Owner module definition. Interfaces touched already lists the adapters.
- C7: AC10 append (one `Literal` alias in the registry module) and AC12 (defaults); R139.
- C8: R53 is unchanged. Its listed inputs are all JSON scalars, so it already "applies to its listed inputs only". The consumer-table cell and Out of scope record the other shapes as a follow-up issue (constraint 40).
- C9: AC4 Command, where an option resolves when any parser file of the program defines it; R115.

### Questions 1–22 and gaps G1–G45

Each question and gap is applied through the rows and constraints that the decisions name (section 6). The rules are in AC2, AC3, AC4, AC6, AC9, AC10, AC12 and AC13 as pasted. These are the out-of-scope items: G15 (option placement), G26 (prose without a code span), G43 (stored `waiting` shapes), the positional helper arguments in G37, and the reference definitions and targets with `)` in G25. They are now listed under Out of scope. G16 and G42 add rows only (R116, R142).

### Consistency edits (not in the pasted text)

- Status line: the contract is final for implementation, and it states what is due before the first review round.
- R74: the tuple mechanism now names the target `for gate, reason in …`, because the new slot table only recognizes a tuple bound to a target that ends in `reason` or `code`.
- Risk flags: the `.env` sentence has no "because".
- Constraint 33 reading: the general sentence "a literal that equals a code of another owner's registry is outside AC12 for that file" is applied through the AC12 text. AC12 still covers every file that emits or consumes a set. So the four recent codes that polling emits stay under AC12 in polling (R72), and the example `response_too_large` in `src/smi_ingestion` stays outside it (R143).

### Lessons applied in this merge

- IMPLEM-008: R146 records the baseline result of clause (a) on the real tree, and R90 records the real-tree failure list before allowlisting.
- IMPLEM-005/006: the slot table has one row per mechanism. R136, R137 and R140 cover each slot form. R111–R117 cover each CLI form.
- IMPLEM-015: R128–R131 cover hostile corpus files, documents, the environment and output encoding.
- IMPLEM-010: R129, R130 and R133 cover refusal before output.
- IMPLEM-017: each new row names its AC, and the row-to-test map is due at handoff.

### Still due before the first review round (constraint 11)

- The appendix: exact code lists, constant-set names, module paths and the cost `text` fields with `file:line`.
- The three consumer paths named by role: the task progress reader, `smi_campaigns/responses` and supplementation.
