# S03 review — round 2 (independent, specification-focused)

Reviewed: `implementation-roadmap/specs/03-operator-commands.md`, using the neutral handoff `S03-r2-handoff.md`.
Scope: the cumulative product diff `git diff 4861924..be5c78d -- . ':!.scratch'`, and the code, tests and docs around it.
The product tree at `HEAD` (9eb651c) is identical to `be5c78d`: `git diff be5c78d HEAD -- . ':!.scratch'` is empty.
The range touches no `schema.sql` or migration file, so "no schema change" holds.

## Verdict

**PASS WITH MINOR FINDING.** The implementation satisfies S03-A01..A04 as refined in the handoff and the product-owner constraints.
I found no missing functionality, incorrect behavior, bug or regression risk in the product code.
The one finding is documentation drift.

Finding counts: BLOCKER 0, MAJOR 0, MINOR 1.

I confirmed this independently:
- The full shared check (ruff, docs check, 1026 tests) passes.
- The focused three-file run (150 tests) passes.
- Eight reviewer probes pass. They were written in a scratch copy outside the repository and cover behavior the existing tests only touch indirectly.

## Per-criterion verification

### S03-A01 — VERIFIED

Evidence:
- `test_command_created_model_controls_enable_shipped_three_journeys` passes.
  - Before any command, `readiness()` names `cost_scope_missing` for the model route (asserted in the test).
  - Setup runs only through the shipped entry point, as a `python -m smi_ingestion` subprocess. The commands are `configure-cost-scope --section MODEL`, then `set-cost-ceiling` with explicit amount, currency, period and `--no-paused`.
  - The test makes no accounting writes of its own. It calls `costs.migrate()` for the schema and later reads `allowance`. Domain prerequisites (campaign, publication) go through public owners.
  - The shipped server (`python -m smi_review --config`) then completes criteria interpretation, explicit interpretation selection and a nonempty ranked recommendation with save. It also answers a knowledge question with the published support, and `/readiness` reports `local_prerequisites_satisfied`.
  - The ranking input is pinned to the exact published observation and `publication_id`, and the interpretation is not reissued (`len(interpretations) == 1`).
- **Attributable usage (reviewer probe `test_probe_a01_attribution`):** the three journeys left exactly three operations. Each is a distinct actor and method:
  - `operator` (human), `published-kb-extractive-answer-v1`.
  - `local-rule-preparation` (automation), `current-kb-supported-ranking-responses-v1`.
  - `campaign-criteria-model` (automation), `campaign-criteria-responses-v1`.
  - All three record `usage` of 0.002 with `synthetic=True` on scope `pilot-model`. The scope's `operator_id` is the configured human, and meter health is `no_failure_recorded`.
- The model admits against `ResponsesRoute.scope_id` with no binding. No model route adapter was invented (`configure_route` is untouched).
- The source binding is shown to persist and to control its route in `test_bounded_due_passes_bind_real_route_and_persist_deactivation`:
  - `route_control('x-recent-search')` returns the bound scope and `max_units` 10 after reconstruction.
  - Readiness no longer lists `cost_route_binding_missing`.
  - A counted fake call dispatches only under that binding.

### S03-A02 — VERIFIED

Evidence:
- `test_immutable_retries_conflicts_and_invalid_bounds_survive_reconstruction` repeats the scope and binding commands in-process and after a fresh `compose`.
  - The configuration and attribution are unchanged, and `costs.list == []` (no operations created).
  - A changed rate under the same scope ID gives `cost_scope_conflict`, and the original scope is unchanged.
  - A rebind to another scope gives `cost_route_conflict`.
- **Reviewer probe `test_changed_rate_conflict_leaves_allowance_unchanged`:** after a conflicting rate change the code is exactly `cost_scope_conflict`. The stored `unit_rate` stays `0.001` and `read-allowance` output is byte-equal to before.
- **Reviewer probe `test_invalid_bounds_write_nothing_and_name_owner_reason`:** bounds 2, 1.1, NaN, X with 9 units, an unknown adapter, and X bound to a synthetic scope all exit 1.
  - The reasons are `unsupported_cost_route_contract` or `invalid_cost_decimal`.
  - `route_control` stays `None` for both adapters afterwards.
  - An unknown scope gives `cost_scope_not_found`.
- `test_ceiling_is_mutable_and_fresh_read_preserves_meter_health_and_validation`:
  - A ceiling update refreshes the amount and pause state.
  - A currency mismatch gives `cost_ceiling_scope_mismatch` and leaves the allowance unchanged.
  - Raising or unpausing keeps `blocked_reason=cost_coverage_unavailable`, so meter failure is not cleared.
- `test_ceiling_requires_exactly_one_pause_state_before_mutation`: a missing or contradictory pause flag fails at argument parsing (`SystemExit`) and the ceiling stays unset. The exit code 2 comes from `OperatorArgumentParser.error`; this test does not assert the code itself, but the neighbouring parse-failure test does.
- `test_bounded_due_passes_...`:
  - An activation retry returns `duplicate` with the same `activation_id`.
  - A changed payload gives `monitoring_poll_activation_conflict`.
  - Repeated deactivation leaves the single activation disabled.
- `test_unknown_dispatch_retry_and_ceiling_update_never_redispatch_or_release`, for both a 202 and a lost response:
  - The retry returns the original result, with exactly one HTTP call.
  - A ceiling update and explicit final reconciliation do not authorize another dispatch.

### S03-A03 — VERIFIED

Evidence:
- `test_bounded_due_passes_bind_real_route_and_persist_deactivation`:
  - Before activation, `run-x-due --once` returns `not_due` with zero HTTP calls. Activation itself makes no call.
  - N=3 invocations under a controlled clock produce 3 `collected` results, 3 distinct windows and exactly 3 requests.
  - All occurrences carry the pinned activation and topic revision, and all use the automation actor `local-rule-preparation`.
  - The activation records the configured human.
  - After deactivation, the persisted activation reads `enabled=False` through the public `read` after reconstruction. A later invocation returns `not_due` with no new request, and outstanding liability is unchanged.
- **Reviewer probe `test_owner_reasons_for_activation_and_pin`:**
  - The activation row has `request_id == 'activation-S03'`, `topic_version == 1`, and `topic_revision_id` equal to the topic's latest revision.
  - The CLI preserves the spec's owner codes with no write: `monitoring_topic_version_conflict`, `monitoring_topic_not_found` and `monitoring_poll_already_active`.
- **Reviewer probe `test_no_monitoring_role_is_refused_before_write`:** `monitoring_operator_required`, with zero activations.
- **Reviewer probe `test_cooldown_waiting_then_next_interval`:**
  - A second invocation at the same instant returns `waiting` / `live_x_source_cooldown` with exit 0 and no extra HTTP call.
  - After 3 seconds the next invocation collects a distinct window.
  - The run is one pass per invocation, with no loop and no fallback.
- **Reviewer probe `test_disabled_live_gate_waits_without_http`:** with the route disabled, the result is `waiting` / `live_x_disabled` with zero HTTP calls and no window.
- Uncertain and lost responses exit 2 with the original attempt retained and no redispatch. `test_capture_conflict_preserves_owner_reason_and_fences_retry` shows `discarded` / `recent_x_capture_conflict` (exit 1), preserved in persisted state, with no second HTTP call.

### S03-A04 — VERIFIED

Evidence:
- **Reviewer parse probe** (no database; the DB environment reference was deliberately unset, so an accepted parse would show as exit 1 `configuration_error` instead of exit 2):
  - It covered 7 commands × 14 forged spellings (`--actor`, `--act`, `--ac`, `--a`, `--workspace-id`, `--workspace`, `--work`, `--w`, `--worker-id`, `--worker`, `--operator`, `--actor-id`, `--actor=x`, `--workspace-id=x`) × 2 positions (before and after the subcommand), 196 combinations.
  - 194 of the 196 were rejected with exit 2, the fixed JSON `{"status":"failed","code":"invalid_arguments"}` and empty stderr.
  - The other two were `--a FORGED` after `bind-cost-route` and `set-cost-ceiling`. Those are legitimate unambiguous abbreviations of `--adapter` and `--amount`, not identity overrides, so they do not breach the constraint.
  - All seven commands fail with `configuration_required` (exit 1) without `--config`.
- Identity comes only from `local.actor_id` / `local.workspace_id` in the composed file (`ReviewApp(db, config.actor_id, config.workspace_id, …)`). The new subparsers define no actor, workspace or worker option, and `run()` additionally rejects `actor` / `workspace_id` in `explicit_options` (`operator.py:160-161`).
- Output and logs are source-free:
  - Success projections are allowlisted: `ALLOWANCE_FIELDS` (`operator.py:50`), `STATUSES` (`operator.py:55`), and UUID-validated IDs.
  - Failures project fixed codes only. Owner codes survive only if listed in `REASONS` (`safe_reason`, `operator.py:59`); anything else becomes `operator_command_failed`.
  - The tests assert that secret and handle sentinels are absent from stdout, stderr and logs on success, parse failure, malformed file, bad DSN, unknown owner exception and lost HTTP.
  - `EvidenceError` and `RuntimeError` carrying sentinel text both collapse to `operator_command_failed`.
- **Allowlist completeness (static AST audit):** I enumerated every `EvidenceError` / `require` / `XCollectionError` code in `smi_costs`, `smi_monitoring/{polling,recent,contracts}` and `evidence_sets`, and compared them with `REASONS`.
  - Every code reachable from the seven commands is covered, including all `live_x_*`, `cost_*` refusal, `monitoring_poll_*`, `invalid_recent_x_*` record and time, and `recent_x_*` window, limit and conflict codes.
  - The codes absent from the allowlist belong to other owners' operations, such as reconciliation, policy, topic configuration and investigations.
  - One near-miss, `invalid_recent_x_source_time`, is unreachable on this path: the live route always sets `captured_at` and `metric_measured_at` to `None`, so the save-time check cannot fail.
- Existing behavior is preserved:
  - Abbreviations `--conf`, `--sch` and `--sec` work.
  - The S02 override rules are unchanged, and no evidence directory is created.
  - `tests/test_pilot_configuration.py` (S02) passes: 150 focused tests and 1026 full-suite tests.
  - The only behavior change to legacy commands is the parse-error projection (fixed JSON on stdout, exit 2, instead of argparse usage on stderr). It is sanctioned by the product-owner constraints and documented in `docs/development.md`.

### Constraint checks outside the A01–A04 headings — VERIFIED

- **Named definitions:**
  - `[cost_scopes.NAME]` is validated at load for every section, selected or not (`settings.py:225-236`).
  - A config probe confirmed rejection of unknown keys, float or bool rates, naive timestamps, wrong types, and a forecast scope with a meter. Integer and string rates are accepted. Rejections carry no echoed values.
  - Digests are canonical (`1.000` equals `1`, and `+02:00` equals the UTC form) and differ from a config with no scopes.
  - `override()` preserves definitions.
  - Loading, composing and readiness apply nothing (`test_named_definitions_are_strict_canonical_and_apply_only_explicit_section`).
- **Documentation:**
  - The docs example `[cost_scopes.MODEL]` block in `docs/user-guide.md` loads through `PilotConfig`.
  - The command flags in `docs/user-guide.md`, `docs/costs.md` and `docs/monitoring.md` match the parser, and the anchors exist.
  - Exit-code claims match `run()` (1 for failure, `discarded` and `ownership_lost`; 2 for parse and `uncertain`; 0 for `not_due`, `busy` and `waiting`).
  - See F1 for stale sentences left in two other docs.
- **No additions:** the range adds no daemon, browser control, receipt or audit table, migration, provider probe, reconciliation or recovery command. Live authorization and the X method-enable gate are not granted implicitly: the live gates stay in `routes.x_recent`, and `waiting` / `live_x_disabled` is shown without HTTP.

## Findings

### S03-R2-F1 — MINOR — VERIFIED FAILURE (documentation drift)

- **Requirement:** repository rule "Keep `docs/` aligned with … the current implementation" (`CLAUDE.md`), and spec section "Data migration and documentation".
- **Locations:**
  - `docs/development.md:168`, final sentence: "S03 owns the shipped operator setup sequence; these public prerequisites explain current readiness without introducing its mutation commands early."
  - `docs/user-guide.md:891` (readiness section): "… public accounting scope/ceiling/binding operations remain necessary; S03 owns the fuller shipped setup sequence."
  - Lesser, optional context: `docs/local-review.md:284` ("Activation/deactivation and periodic worker invocation are trusted Python operations") and `src/smi_review/AGENTS.md:66` ("only trusted Python activation and an explicitly gated worker grant periodic source execution").
- **Evidence:** both primary sentences were written before S03 and were not updated. They describe the shipped commands as future work, though the same change set adds the commands and documents them in `docs/user-guide.md` §22.1 and `docs/development.md` ("Explicit operator commands"). The two lesser items are not wrong, since the CLI delegates to those Python owners, but they do not mention the new CLI path.
- **Expected vs actual:**
  - Expected: statements that distinguish implemented behavior from future design.
  - Actual: two sentences read as though the S03 commands do not exist yet.
- **Impact:** operator-facing confusion only. No runtime behavior is affected, and all documented commands are accurate.
- **Suggested correction:**
  - Reword `docs/development.md:168` to something like: "These public prerequisites are what the shipped `configure-cost-scope`, `set-cost-ceiling` and `bind-cost-route` commands create; see [Explicit operator commands](#explicit-operator-commands)."
  - Reword `docs/user-guide.md:891` to link to §22.1 instead of saying S03 owns the sequence.
  - Optionally add one clause to `docs/local-review.md:284` noting the CLI adapters, as `docs/monitoring.md` does.

### Considered and not reported

These are not findings. I list them so they are not re-raised.
- **Exit code 0 for `waiting`, `busy` and `not_due`.** The spec asks that these outcomes be "distinct". They are distinct `status` values, documented, with exit 2 reserved for `uncertain`. The spec does not require distinct exit codes.
- **Parse errors on legacy `smi-ingest` subcommands now print fixed JSON on stdout.** This is within the product-owner constraints and documented.
- **A missing declared credential variable blocks even non-provider commands at `compose` (for example `set-cost-ceiling`).** This is S02's "resolve every declared reference at startup" behavior, which the constraints retain. It is not an S03 regression.
- **`bind-cost-route` and `configure-cost-scope` return only `{"status": ...}` plus `max_units`.** The spec requires source-free output, and the retry semantics and conflict reasons are unaffected.

## Commands run

All commands were run read-only against the repository. Probes ran from a scratch copy of `tests/`, `examples/` and `pyproject.toml` outside the repository. Test runs were sequential. No live provider call was made and no real secret was set.

| # | Command | Result |
| --- | --- | --- |
| 1 | `git log --oneline 4861924..be5c78d`; `git diff --stat 4861924..be5c78d -- . ':!.scratch'`; `git diff 4861924..be5c78d -- src docs` | 10 files, 701 insertions, 7 deletions, matching the handoff. No schema or migration file. |
| 2 | `git diff be5c78d HEAD -- . ':!.scratch'` | Empty: the product tree at HEAD equals `be5c78d`. |
| 3 | `uv run --locked python -m pytest tests/test_operator_commands.py -q -p no:cacheprovider` | 28 passed in 15.99s |
| 4 | `uv run --locked python -m pytest tests/test_operator_commands.py tests/test_pilot_configuration.py tests/test_live_recent.py -q -p no:cacheprovider` | 150 passed in 46.90s |
| 5 | `uv run --locked python tools/check.py` (ruff, `tools/check_docs.py`, PostgreSQL preflight, `pytest -q --tb=short --maxfail=1`) | exit 0: all checks passed, docs links, ERD coverage and instruction symlinks passed, 1026 passed in 671.29s (11:11) |
| 6 | Reviewer config probe (`python -I`, no database): the docs TOML block and 13 invalid or edge named-definition cases, digest canonicality, `override()` | Docs block loads. All invalid cases raise `ConfigurationError` with no echoed value. Digests are canonical. Definitions survive `override()`. |
| 7 | Reviewer parse probe (`python -I`, database environment reference deliberately unset): 7 commands × 14 forged flag spellings × 2 positions, plus no-`--config` runs | 194 of 196 rejected (exit 2, fixed JSON, empty stderr). The 2 exceptions were `--a` as an abbreviation of `--adapter` / `--amount`, which is legitimate. All seven fail `configuration_required` without `--config`. |
| 8 | Reviewer AST audit of owner reason codes versus `REASONS` | Every code reachable from the seven commands is allowlisted. The only near-miss is unreachable (live X route leaves capture and measurement times `None`). |
| 9 | Reviewer probes `test_probe_s03.py` (scratch copy): 7 tests on owner reason passthrough, activation pinning, cooldown, disabled gate, invalid bounds, conflict-without-write and forecast scope | 7 passed in 5.41s. Setup problems along the way were all mine, with no product involvement: the scratch copy first lacked `examples/`, and one probe wrongly assumed `costs.scope()` nests the document under `configuration` (it returns the fields flat). I corrected the probe. |
| 10 | Reviewer probe `test_probe_a01.py` (scratch copy): A01 journey test plus per-operation attribution assertions | passed. 3 operations, each with a distinct actor and method, all synthetic usage 0.002 on `pilot-model`. My first attempt failed on a wrong assumption about the `costs.read()` entry shape (entry fields are flattened, with no `body` key). I fixed the probe, and no product behavior was involved. |
| 11 | `git grep` for stale statements: `S03 owns`, `no CLI`, `trusted Python`, and similar | Found `docs/development.md:168` and `docs/user-guide.md:891` (F1), plus the two lesser items. |
| 12 | `git status --short` after all runs | Product tree unchanged. The only modified tracked file is `orchestration-state.md`, which was modified before I started and which I never opened. |

Isolation: I did not open `orchestration-state.md`, `implementor/`, `answers/`, `issues/`, `dispatch/` or earlier review or validation reports. A directory listing of `reviews/` printed file names only, and I opened none of them. I did not read, print or search any `.env` or secret file, and I printed no environment variable value.
