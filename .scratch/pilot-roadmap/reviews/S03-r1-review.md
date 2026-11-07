# S03 review, round 1: operator commands for cost controls and bounded X polling

Reviewer scope: specification `implementation-roadmap/specs/03-operator-commands.md`, handoff `S03-r1-handoff.md`, and `git diff 4861924..3123432 -- . ':!.scratch'`. Repository state reviewed: branch `integration/pilot-roadmap` at `b0335ac`, whose product tree equals `3123432`. Read-only review. Only this report was written. Probe scripts lived in the session scratchpad outside the repository.

## Verdict

PASS — No actionable findings

Findings by severity: BLOCKER 0, MAJOR 0, MINOR 0.

## Per-criterion verification

Every criterion below was checked against the code and by running checks. The shared check was reproduced, and extra probes were run beyond the Implementor's tests.

### S03-A01. Command-created accounting enables the shipped model journeys

| Sub-criterion | Verdict | Evidence |
| --- | --- | --- |
| Before setup, readiness names the missing cost scope | VERIFIED | `test_command_created_model_controls_enable_shipped_three_journeys` asserts `cost_scope_missing` in `routes.model.missing_prerequisites` before any command runs. |
| Scope and ceiling come only from the shipped commands, and no start-up or unrelated read creates them | VERIFIED | The test applies `configure-cost-scope --section MODEL` and `set-cost-ceiling ... --no-paused` through `python -m smi_ingestion` subprocesses. `test_named_definitions_are_strict_canonical_and_apply_only_explicit_section` shows that load, compose and readiness leave `costs.list` empty, and `scope('pilot-model')` raises `cost_scope_not_found` until the explicit command runs. |
| Shipped server completes criteria interpretation, explicit selection, a nonempty ranked recommendation with save, and a supported knowledge answer, with exact published support | VERIFIED | The journey test passed (27/27 in the file). It asserts the saved shortlist's support manifest equals the published publication and observation IDs, and the answer page shows the published value. |
| Synthetic usage is attributable | VERIFIED | My own probe (a copy of the journey with extra reads) showed three operations under `pilot-model`. The knowledge answer was recorded as `operator` (human). Ranking was recorded as `local-rule-preparation` (automation) and criteria interpretation as `campaign-criteria-model` (automation). `scope.operator_id` is the configured human, and `actual_amount` is `0.006`. |
| Accounting setup uses shipped commands only | VERIFIED | The scope and ceiling are never written by test-side owner calls. The test calls only schema `migrate()` directly, and `smi-ingest migrate` does the same. |
| Route binding is persisted and controls its route, and is not presented as required for model admission | VERIFIED | `test_bounded_due_passes_bind_real_route_and_persist_deactivation` shows `route_control('x-recent-search')` equals the bound scope with `max_units` 10. Three due passes are admitted and charged under the bound scope, and allowance outstanding is `0.15`. `cost_route_binding_missing` leaves readiness. The docs state that the model needs no source binding (`docs/user-guide.md` section 22.1, `docs/costs.md`). Unsupported bindings (`x-recent-search` with a model scope, a unit bound of 2 or 1.1, an unknown adapter) returned `unsupported_cost_route_contract`, and `NaN` or `-1` returned `invalid_cost_decimal`. In every case `route_control` stayed empty. |

### S03-A02. Retries, conflicts and mutable controls

| Sub-criterion | Verdict | Evidence |
| --- | --- | --- |
| Identical scope and binding retries preserve the configuration and attribution, with no additional operations, including after reconstruction | VERIFIED | The immutable-retries test repeats both commands twice. Each CLI invocation recomposes, and the test also recomposes afterwards. Scope and route control are equal to the originals, and `costs.list == []`. The owner code uses `ON CONFLICT DO NOTHING` plus an equality check. |
| A changed rate under the same scope ID returns `cost_scope_conflict` with nothing written | VERIFIED | The test asserts the code, and the scope read after reconstruction equals the original. The owner raises before any change. |
| Invalid route bounds return the owner's reason without writes | VERIFIED | My probe showed the codes above, and `route_control` was empty afterwards. |
| Ceiling is mutable, allowance is a fresh read, and pause and validation rules hold | VERIFIED | The ceiling test covers a currency mismatch (`cost_ceiling_scope_mismatch`, allowance unchanged) and a pause to unpause round trip. It shows that raising the ceiling does not clear failed-meter health (`blocked_reason` is `cost_coverage_unavailable`). `read-allowance` equals the last ceiling projection. Missing or double pause flags exit 2 before mutation. |
| Activation retry keeps its identity and original authority, and a changed payload conflicts | VERIFIED | The test asserts that the repeat returns `duplicate` with the same `activation_id`. A changed first-window end returns `monitoring_poll_activation_conflict`. My probe showed the activation row pins `request_id='activation-S03'`, `topic_version=1`, `activated_by` as the configured human, and the revision ID. |
| Repeated deactivation leaves the activation disabled | VERIFIED | The test deactivates twice and then reads `enabled is False` after reconstruction. |
| Unknown responses are never re-dispatched | VERIFIED | See A03. |
| Owner reasons named by the spec surface through the CLI | VERIFIED | My probe covered `cost_scope_conflict`, `unsupported_cost_route_contract`, `monitoring_poll_already_active` and `monitoring_topic_version_conflict`. Each came back as its fixed code with exit 1. |

### S03-A03. Bounded polling with fake HTTP

| Sub-criterion | Verdict | Evidence |
| --- | --- | --- |
| Activation pins the exact topic revision and request ID, and there is no acquisition before activation | VERIFIED | The first `run-x-due` before activation returns `not_due` with zero calls. The occurrences' `topic_revision_id` equals the activation's. |
| N invocations produce N distinct windows and exactly N requests, with a cooldown-respecting controlled clock | VERIFIED | With N=3, there are 3 `collected` results, 3 fake HTTP calls, 3 recent windows, and 3 distinct occurrence and operation IDs. Each request is one page with `max_results=10`, no `next_token` and a 15 second timeout. |
| Attribution: due work uses the automation identity, controls use the human, and the worker is not selectable | VERIFIED | The occurrences show `initiated_by` and `dispatched_by` as `local-rule-preparation` with kind `automation`. The cost actor is the same worker, and the scope operator and `activated_by` are the human. `run-x-due` accepts only `--once`, and identity or worker flags are parse errors. |
| Deactivation records the owner state change and a further invocation dispatches nothing | VERIFIED | After deactivation the test advances the clock 10 minutes. `run-x-due` returns `not_due`, calls stay at 3, and outstanding stays `0.15`. |
| One interval per invocation, with no loop or fallback | VERIFIED | The owner's `run_due` handles one occurrence per call. The adapter calls it exactly once, and `--once` is required. |
| Pending, unknown and lost-response retries preserve the original attempt and liability | VERIFIED | `test_unknown_dispatch_retry_and_ceiling_update_never_redispatch_or_release` covers both a pending 202 and a lost response. The first result is `uncertain` with exit 2. After pausing, raising the ceiling, 10 minutes later and final reconciliation, repeating the command returns the identical result and calls stay at 1. Outstanding stays `0.05` until reconciliation, and no window is created. |
| Gates stay independent and nothing is implied | VERIFIED | My probe withdrew `operation_authorized` after activation. The result was `waiting` with `live_x_operation_authorization_required`, exit 0 and zero calls. Restoring the gate gave `collected` with one call. A missing credential environment variable gave `configuration_error` before any dispatch. |

### S03-A04. Identity, secrecy and compatibility

| Sub-criterion | Verdict | Evidence |
| --- | --- | --- |
| Actor and workspace come only from the trusted file and owner composition | VERIFIED | The new subparsers define no identity options. Operator code rejects any identity destination in `explicit_options`. `OperatorCommands` uses `app.actor` (the configured human) or `app.worker`. |
| Forged actor or workspace arguments are rejected before any write or request | VERIFIED | The test parametrization and my extra variants all exited 2 with `invalid_arguments`, empty stderr and no accounting rows: `--actor=evil`, global `--workspace-id`, abbreviations `--work`, `--a` and `--act`, and the flags on `run-x-due` and `deactivate-x-topic`. |
| Output and logs are free of secrets, DSNs, paths and provider handles | VERIFIED | The helper asserts that the secret and handle sentinels are absent from stdout and stderr on every invocation. The fake responses embed the sentinel in post text and `next_token`. The tests also assert absence from `caplog` and from error paths (bad TOML, bad DSN, owner `RuntimeError` and `EvidenceError` text). Projections are allowlists (`ALLOWANCE_FIELDS`, `STATUSES`, `REASONS`, generated UUIDs). I observed the keys for all seven commands. |
| Parse and owner failures are sanitized with nonzero exit and distinct outcomes | VERIFIED | The parser `error()` ignores argparse's message. Unknown exceptions become `operator_command_failed`. Exits are 0 for `not_due`, `busy`, `waiting`, `collected` and `duplicate`, 1 for failures, discarded and ownership lost, and 2 for `uncertain` and parse errors. |
| Defaults, abbreviations, read-only start-up and storage behavior are preserved, and the S02 tests pass | VERIFIED | The shared check ran in full: 1025 passed, exit 0, including `tests/test_pilot_configuration.py`, `tests/test_cli.py` and `tests/test_live_recent.py`. The `--sch` and `--conf` abbreviations work. `--dsn` and `--schema` overrides still apply (my probe), and `local.evidence_dir` is not created by these commands. Static checks (ruff, docs links, ERD coverage, `AGENTS.md`/`CLAUDE.md` symlink pairs) pass. |

### Additional product-owner constraints

| Constraint | Verdict |
| --- | --- |
| All seven commands require `--config`, and the run without it fails with `configuration_required` | VERIFIED |
| Named `[cost_scopes.NAME]` tables validate through `CostScope` at load, including unselected ones | VERIFIED. Unknown keys, floats, booleans, non-text values, a bad currency or basis, and an inverted period are all rejected. A missing-key definition and a non-table `cost_scopes` give `ConfigurationError`. |
| Canonical definitions are part of the effective digest, and `configure-cost-scope --section` applies exactly one | VERIFIED. A rate written as `0.0010` has the same digest as `0.001`, and `0.002` changes it. Applying `MODEL` does not create `recent-x`. |
| `set-cost-ceiling` requires amount, currency, period and exactly one pause flag, with no monetary defaults | VERIFIED |
| No schema, DDL or new receipt table was added | VERIFIED. The diff touches no SQL or schema file. |
| Documentation covers the operator sequence | VERIFIED. `docs/user-guide.md`, `costs.md`, `monitoring.md`, `development.md` and `architecture.md` are updated. The documented commands and flags match the parser. The doc correction that activation does not check runtime gates matches `RecentPolling.activate`. |

## Findings

None. No finding of any severity met the bar of a spec or acceptance-criterion defect, a correctness or reliability failure, or an integration regression.

### Non-actionable observations (informational, not findings)

1. `deactivate-x-topic` on a topic that never had an activation returns `{"status": "deactivated"}` with exit 0 and records nothing. I confirmed this with a probe: `RecentPolling.read` still shows no activations. This is the owner's unconditional return value. The spec asks for a thin adapter, and no acceptance criterion covers a never-activated topic.
2. `REASONS` is a hand-maintained allowlist. A few rarely reachable owner codes (for example `cost_operation_conflict` raised mid-dispatch) project as `operator_command_failed`. This matches the spec's rule that unknown text becomes a fixed reason, and I found none of them reachable in the specified flows.
3. Legacy `smi-ingest` parse failures now emit fixed JSON `invalid_arguments` with exit 2 on stdout instead of argparse usage on stderr. The Implementor disclosed this, and the existing tests pass.
4. Every command resolves all declared credential environment variables at composition, following the S02 rule. For example, a missing `PILOT_X_TOKEN` gives `configuration_error` even for `read-allowance`. This is S02 behavior and is unchanged.
5. The Implementor's tests do not directly assert two properties: attribution of the model-journey usage, and `request_id` on the activation row. I verified both by probe, and the product is correct.

## Commands run

All commands ran one at a time, and none made a live provider call or set a real provider secret. No `.env` or other secret file was opened.

1. `git diff --stat 4861924..3123432 -- . ':!.scratch'`
2. `git diff 4861924..3123432 -- src ':!.scratch'`
3. `git diff 4861924..3123432 -- docs tests`
4. `uv run --locked python -m pytest tests/test_operator_commands.py -q -p no:cacheprovider`: 27 passed in 16.16s.
5. `uv run --locked python tools/check.py --static`: ruff passed, and docs links, ERD coverage and instruction symlinks passed.
6. Owner reason-code audit: a scratchpad script compared codes raised in `src/smi_costs`, `src/smi_monitoring/polling` and `src/smi_monitoring/recent` with `REASONS`. This produced observation 2.
7. Reviewer probes: scratchpad pytest files with `PYTHONPATH=tests:src`, `-p conftest`, `-c pyproject.toml --rootdir .`, and `PYTHONDONTWRITEBYTECODE=1`. They covered:
   - `--dsn` and `--schema` overrides with a named scope.
   - Route-bound codes.
   - Activation error codes (version conflict, unknown topic, already active, naive time, long request ID, missing monitoring role).
   - `run-x-due` with a disabled route.
   - Definition shapes.
   - Identity-forgery variants.
   - Gate withdrawal and resume, and missing credentials.
   - Forecast scope and ceiling.
   - Deactivation with no activation, and the output keys for all seven commands.
   - A copy of the shipped three-journey test with added attribution reads.
   - Activation row contents.
   - All probe tests passed. My first run had five failures caused by a bug in my own harness, where my `print` calls were captured into the JSON output. I fixed that and reran.
8. `PYTHONDONTWRITEBYTECODE=1 uv run --locked python tools/check.py` (static checks plus the full pytest suite): 1025 passed in 704.08s, exit 0.
9. `orca orchestration check`: no coordinator follow-ups before completion.
