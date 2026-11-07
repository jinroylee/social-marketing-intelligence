# S03 review handoff — round 3 (final)

Prepared by the orchestrator. It contains only what the specification requires, what changed and what evidence exists. Verify everything yourself.

## Scope under review

- Specification: [`implementation-roadmap/specs/03-operator-commands.md`](../../../implementation-roadmap/specs/03-operator-commands.md).
- Branch `integration/pilot-roadmap`, cumulative commit range `4861924..612e146`. Review the whole range, not only the latest change. This is the final review round allowed for this ticket.
  - Product commits: `5022f6d` (implementation), `0085486` (correction) and `5be40db` (documentation correction).
  - `3123432`, `b0335ac`, `607b5f3`, `d158de4`, `a6543fe`, `be5c78d`, `9eb651c`, `a53da33`, `99484a8` and `612e146` touch `.scratch/` only.
  - The product state at `4861924` equals completed S02 (`42fbe12`); commits between them touch `.scratch/` only.
- Review the product diff with `git diff 4861924..612e146 -- . ':!.scratch'`. Paths under `.scratch/` are tracking artifacts and out of scope, except the evidence copies listed below.

## Acceptance criteria

These are the spec's S03-A01..A04, refined before implementation. A refinement may only make a criterion stricter.

1. **S03-A01:** in a fresh, explicitly migrated PostgreSQL schema, a file-configured simulated model first reports a missing cost scope through readiness.
   - The documented shipped commands create the selected immutable scope, an installed route binding and a matching explicit active ceiling. No start-up or unrelated read creates them.
   - After the setup sequence, the shipped file-configured server completes criteria interpretation, explicit interpretation selection, a nonempty ranked recommendation and save, and a supported knowledge answer, with exact published support and attributable synthetic usage.
   - Accounting setup for this journey uses the shipped commands only, never test-only accounting writes. Other domain prerequisites may be prepared through public owners.
2. **S03-A02:** repeating identical shipped scope and binding commands, including after reconstructing composition, preserves the same owner configuration and creates no additional operations or side effects.
   - Changing a rate under the same scope ID returns `cost_scope_conflict` and leaves the original scope and allowance unchanged.
   - Invalid route bounds return the owner's reason without writes.
   - Mutable ceiling, read, deactivation and activation/due retries follow the semantics listed under the constraints below. No unknown response is re-dispatched.
3. **S03-A03:** with fake external HTTP, a valid policy, explicit cost setup and a configured human monitoring role, the shipped activation command pins the exact topic revision and request ID.
   - N bounded `run-x-due --once` invocations, over N eligible due intervals with a controlled clock that respects cooldown, produce N distinct windows and exactly N requests.
   - Deactivation records the owner state change, and a further invocation dispatches no request.
   - Each invocation processes at most one due interval. There is no implicit loop, no source acquisition before activation, no changed topic authority and no fallback.
   - Pending, unknown and lost-response retries preserve the original attempt and liability, with zero redispatch.
4. **S03-A04:** actor and workspace come only from the trusted configuration and owner composition, with the human/automation distinction below.
   - Forged actor or workspace arguments are rejected before any domain write or HTTP request.
   - Output and logs contain safe logical IDs, status, named owner reasons and allowed accounting metadata. Distinctive secret values, DSNs, private paths, raw input/response/error bodies and provider handles or continuation tokens are absent.
   - Parse and owner failures are sanitized.
   - Existing CLI defaults, accepted abbreviations, read-only start-up and storage behaviour, and the S02 acceptance tests keep passing.

## Product-owner constraints in force

These were decided before implementation and are binding refinements.

**Commands, named definitions and identity**
- All seven new commands require `--config`. They are invoked as `smi-ingest --config PATH COMMAND`.
- Optional named `[cost_scopes.NAME]` tables live in the same bounded version-1 pilot TOML.
  - Every named definition validates through `CostScope`. Unknown keys and wrong types are rejected by the existing bounded parser.
  - Canonical definitions are included in the effective non-secret digest.
- `configure-cost-scope --section NAME` applies exactly that one definition through the public accounting owner. Loading, composing, readiness, or configuring another section applies nothing else and creates no directories or business setup implicitly.
- The human identity comes only from the effective trusted file configuration (`local.actor_id` / `local.workspace_id`).
  - Actor and workspace flags are rejected for this command family, including accepted abbreviations that would override identity.
  - The S02 connection/schema override rules and legacy behaviour elsewhere are retained.

**Model prerequisite and route binding**
- The installed model admits directly against `ResponsesRoute.scope_id`. There is no model route adapter, and none may be invented. A source request may not be charged in weighted-token units.
- Minimal model setup is `configure-cost-scope --section <model scope>`, then `set-cost-ceiling` for that exact scope with currency, period, an explicit amount and an active pause state. The scope must match the configured model's basis, weighted-token unit and rate version.
- Separately, a valid installed source scope is configured, `bind-cost-route` is run with its real adapter and required `max_units`, and its ceiling is set. This uses an existing route, either offline or the fake-HTTP X setup.
- The binding must be shown to persist and to control its route, through public inspection or readiness plus a bounded fixture or fake call. It must not be presented as necessary for model admission.
- Before setup, readiness names the missing model scope. After setup, the shipped file-configured server completes all three model journeys using accounting state the commands created.

**Retry and recording semantics**
- Equal immutable scope or binding retries preserve the original configuration and attribution, with no new logical operation. A changed reuse conflicts without partial writes. This holds both in the same process and after reconstruction.
- An activation request retry keeps the same activation identity and original authority, with the owner's duplicate status. A changed request payload conflicts.
- Ceiling updates may refresh existing mutable metadata. Allowance returns current state, not a cached snapshot.
- Repeated deactivation leaves the existing activation disabled.
- Each explicit `run-x-due --once` allows one bounded selection pass. It is not a replay of the last command response.
- The same logical interval stays fenced against redispatch after unknown or dispatched outcomes. Neither a new invocation nor accounting reconciliation authorizes another uncertain HTTP request.
- No universal byte-identical-response or zero-write guarantee is required.

**Attribution**
- `run-x-due` uses the composed allowed automation identity. Human cost, activation and deactivation commands use the configured operator. Callers cannot choose a worker identity, and automated work never impersonates the human.
- Recorded deactivation is the existing persisted disabled activation. It is verified through the public polling read after reconstruction, and later due work makes no request.
  - Invocation context may name the configured human. It must not claim a separately persisted deactivator, timestamp or receipt.
- Deactivation stops future dispatch. It does not cancel an already dispatched provider request or release its liability.

**Output and errors**
- The new commands share one source-free JSON result and error projection.
  - It allowlists safe logical IDs, status, fixed reason codes and permitted accounting metadata.
  - It never dumps arguments, configs, owner objects, raw exceptions, source windows, acquisition receipts or provider responses.
- Parse, configuration, database and owner failures are sanitized on stdout, stderr and logs, without echoing submitted values.
  - Known safe owner reason codes survive. Unknown exception text becomes a fixed error reason.
  - Command failures exit nonzero. No-work, waiting and uncertain outcomes are distinct.
- Legacy parsing, defaults and unambiguous abbreviations outside the prohibited identity overrides are preserved. No logging or receipt subsystem is added.

**Pause state**
- `set-cost-ceiling` requires amount, currency, exact period, and exactly one of `--paused` or `--no-paused`. A missing or contradictory pause flag fails before any mutation.
- Accounting validates and performs the update. No monetary defaults are created.
- Raising or unpausing a ceiling does not clear failed-meter health, settle outstanding commitments or restore an uncertain response.

**Out of scope for S03:** daemons, browser controls, new receipt or audit tables, schema migrations, provider probes, automatic setup, reconciliation and meter-recovery commands. Live provider authorization and the X method-enable gate stay separate, and the commands do not grant them implicitly.

## Implementation summary (facts)

- `src/smi_review/configuration/settings.py`: named immutable `CostScope` definitions, validation and digest input.
- `src/smi_review/configuration/operator.py` (new): registers and executes the seven subcommands, selects the trusted human and automation identities, and projects results and failures to JSON.
- `src/smi_ingestion/cli.py`: installs the subcommands on the shipped `smi-ingest` entry point.
  - Ingestion parse failures now return fixed JSON `invalid_arguments` and exit 2. This also applies to the legacy subcommands.
- `tests/test_operator_commands.py` (new): command, owner, counted fake-HTTP and shipped-server tests on real PostgreSQL.
- Docs: `docs/{architecture,costs,development,monitoring,user-guide}.md` and `src/smi_review/configuration/AGENTS.md`.
- No migrations, DDL or new tables were added.

Earlier correction (`0085486`):
- `src/smi_review/configuration/operator.py`: `recent_x_capture_conflict` is added to the `REASONS` allowlist. The fallback for unknown reasons is unchanged.
- `tests/test_operator_commands.py`: new `test_capture_conflict_preserves_owner_reason_and_fences_retry`.
  - Fake HTTPS returns two records with the same native ID and different text.
  - The test asserts exit 1, status `discarded`, reason `recent_x_capture_conflict` in the JSON and in persisted polling state, clean stderr and logs, and no second HTTP call on retry.

Change since the previous round (`5be40db`, documentation only):
- `docs/development.md` (readiness prerequisites paragraph): the final sentence now reads "Use the shipped `configure-cost-scope` and `set-cost-ceiling` commands described under [Explicit operator commands](#explicit-operator-commands) for model accounting setup. Catalog registration and publication remain separate explicit prerequisites."
- `docs/user-guide.md` (readiness section): the final sentence now reads "Explicit migration, catalog registration and accounting setup remain necessary. Follow [section 22.1](#221-explicit-scope-rates-binding-and-allowance) for the shipped scope and ceiling commands and the separate source-route binding."
- No runtime, test or other file changed.

`git diff --stat 4861924..612e146 -- . ':!.scratch'` reports 10 files, 703 insertions and 9 deletions.

**Blast radius:**
- `smi-ingest` argument parsing and error output, for the new commands and the existing ones.
- Pilot TOML schema and digest.
- Accounting configuration and polling activation, deactivation and due execution, reached through public owners.
- Operator, cost, monitoring and development documentation.

## Verification evidence reported by the Implementor (reproduce what you need)

| Command | Reported result |
| --- | --- |
| `uv run --locked python tools/check.py --static` at `5be40db` | exit 0: ruff passed; documentation links, ERD coverage and instruction symlinks passed. Full suite not rerun for the docs-only change |
| `uv run --locked python tools/check_docs.py` at `5be40db` | exit 0 |
| `uv run --locked python tools/check.py` at `0085486` | exit 0: 1026 passed in 697.18s. Log: `S03-evidence/S03-r1-shared-check.log` |
| `uv run --locked python -m pytest tests/test_operator_commands.py::test_capture_conflict_preserves_owner_reason_and_fences_retry -q`, before and after `0085486` | before: 1 failed (`operator_command_failed` vs `recent_x_capture_conflict`); after: 1 passed. Logs: `S03-evidence/S03-r1-regression-{before,after}.log` |
| `uv run --locked python -m pytest tests/test_operator_commands.py -q` at `0085486` | 28 passed in 15.62s. Log: `S03-evidence/S03-r1-operator.log` |
| `uv run --locked python tools/check.py` at `5022f6d` | exit 0: 1025 passed in 683.15s, with static checks and PostgreSQL preflight. Log: `S03-evidence/S03-r0-shared-check.log` |
| `uv run --locked python -m pytest tests/test_operator_commands.py tests/test_pilot_configuration.py tests/test_live_recent.py -q` | 149 passed in 47.45s. Log: `S03-evidence/S03-r0-focused.log` |
| `uv run --locked python tools/check.py --static` | reported passing |

An earlier full shared run was interrupted before completion. It is not claimed as a pass.

The Implementor maps the acceptance criteria to the following tests, all in `tests/test_operator_commands.py`:

| Criterion | Tests |
| --- | --- |
| A01 | `test_command_created_model_controls_enable_shipped_three_journeys`; `test_bounded_due_passes_bind_real_route_and_persist_deactivation` (source binding effect) |
| A02 | `test_immutable_retries_conflicts_and_invalid_bounds_survive_reconstruction`, `test_ceiling_is_mutable_and_fresh_read_preserves_meter_health_and_validation`, `test_named_definitions_are_strict_canonical_and_apply_only_explicit_section`, `test_all_named_definitions_validate_before_any_command` |
| A03 | `test_bounded_due_passes_bind_real_route_and_persist_deactivation`, `test_unknown_dispatch_retry_and_ceiling_update_never_redispatch_or_release`, `test_capture_conflict_preserves_owner_reason_and_fences_retry` |
| A04 | `test_capture_conflict_preserves_owner_reason_and_fences_retry`, `test_parse_failures_reject_identity_and_never_echo_input`, `test_ceiling_requires_exactly_one_pause_state_before_mutation`, `test_safe_configuration_database_owner_failures_and_cli_abbreviations`; S02 suite `tests/test_pilot_configuration.py` |

The Implementor states these limitations:
- Actual provider account authority, source rights, commercial pricing, provider acceptance and human language-quality validation remain unverified and separately gated. Rates in the simulated examples are fictional.
- There is no daemon, browser form, billing probe, reconciliation or recovery command, and no separate deactivation audit receipt.

## Operational notes for running checks

- PostgreSQL runs locally (compose default, `127.0.0.1:6543`). Tests use temporary schemas.
- **Run test commands one at a time, never in parallel.** Application advisory-lock keys are database-scoped, so concurrent pytest processes against the same database interfere even across schemas. No other agent is running tests during your review.
- The full suite takes about 11–12 minutes. The focused three-file command takes under a minute. Targeted runs are fine.
- Live external providers stay simulated. Make no live calls, and set no real provider secrets.
