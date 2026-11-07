# S03 review — round 3 (final)

Reviewer role: independent, adversarial, specification-focused. Read-only except this report.
Scope: cumulative product range `4861924..612e146` (`git diff 4861924..612e146 -- . ':!.scratch'`: 10 files, 703 insertions, 9 deletions), reviewed against `implementation-roadmap/specs/03-operator-commands.md` and the S03 round-3 handoff. HEAD during review: `473bbf7`.

## Verdict

**PASS — No actionable findings**

Counts by severity: BLOCKER 0, MAJOR 0, MINOR 0.

Every acceptance criterion (S03-A01..A04, with the handoff refinements and product-owner constraints) was verified against the code. I also ran the suites and wrote independent probes that go beyond the Implementor's tests. No verified failure or material risk was found. Observations that are not findings are listed under "Notes (not findings)".

## Per-criterion verification

### S03-A01 — model prerequisite through shipped commands: VERIFIED

- Before setup, readiness names the missing scope.
  - `readiness.py:94-96` reports `cost_scope_missing` for the model route. It uses `config.model_route.scope_id` and the accounting owner's `scope()` read.
  - `test_command_created_model_controls_enable_shipped_three_journeys` asserts this before any command runs. The test is a real PostgreSQL run.
- Setup uses the shipped commands only.
  - The test runs `python -m smi_ingestion --config … configure-cost-scope --section MODEL` and `set-cost-ceiling … --no-paused` as subprocesses. Both exit 0 with empty stderr.
  - The test performs no accounting writes of its own. It calls `costs.migrate()` for the schema only, and the other domain prerequisites go through public owners.
  - `OperatorCommands.execute` (`operator.py:112-124`) calls `UsageAccounting.configure_scope` and `configure_ceiling` with `app.actor`. No SQL lives in the adapter.
- No start-up or unrelated read creates the controls.
  - `test_named_definitions_are_strict_canonical_and_apply_only_explicit_section` composes and reads, then asserts `costs.list == []` and `cost_scope_not_found` before the explicit command.
  - After the command it asserts the configured evidence directory does not exist and the other section (`recent-x`) is still absent.
- After setup, the shipped file-configured server completes all three journeys.
  - The interpretation is created and explicitly selected via `interpretation_id`.
  - The ranked recommendation is saved with a nonempty `selected` set. Its published support manifest matches the real `publication_id` and `observation.id`.
  - The knowledge answer renders the supported text.
  - `/readiness` then reports `local_prerequisites_satisfied`, and `actual_amount == '0.006'`.
- The model uses no route binding.
  - The model binds directly against `ResponsesRoute.scope_id`. `compose` has no model route adapter.
  - Source binding is shown separately in A02/A03.
- I re-ran the Implementor's test myself. It passes within the 28 operator tests.

### S03-A02 — immutability, retries, conflicts and bounds: VERIFIED

- Equal retries preserve configuration.
  - `test_immutable_retries_conflicts_and_invalid_bounds_survive_reconstruction` repeats scope and binding commands, including after `compose` is rebuilt. Scope and `route_control` reads are identical, and `costs.list == []`.
  - My probe repeated scope and binding commands, including `--max-units 10.0` against a prior `10`. State was equal and the cost operation list was unchanged.
- A changed rate under the same scope ID returns `cost_scope_conflict`.
  - The original scope is unchanged; the owner conflict is raised in `configure_scope` after `ON CONFLICT DO NOTHING`, with no partial write.
- Invalid route bounds return the owner's reason without writes.
  - `'2'`, `'1.1'`, `'NaN'` and my `'1e1'` probe return the owner's code.
  - Rebinding with another scope returns `cost_route_conflict`.
  - Wrong-contract scopes and unknown or missing items return `unsupported_cost_route_contract` and `cost_scope_not_found`.
- The ceiling is mutable.
  - `test_ceiling_is_mutable_and_fresh_read_preserves_meter_health_and_validation` checks that updates apply, that currency mismatch returns `cost_ceiling_scope_mismatch` leaving the allowance unchanged, and that meter failure persists (`blocked_reason: cost_coverage_unavailable`) after a ceiling raise and unpause.
  - `read-allowance` is an uncached owner read (`allowance()` with the scope lock). It matches the ceiling result.
- Deactivation and activation retries are verified under A03.

### S03-A03 — bounded X polling: VERIFIED

- Activation pins the exact revision and request ID.
  - `test_bounded_due_passes_bind_real_route_and_persist_deactivation` asserts `{'status': 'duplicate'}` on a same-payload retry with the same `activation_id`.
  - A changed payload returns `monitoring_poll_activation_conflict`.
  - Every occurrence references the activation's `topic_revision_id`.
- Three bounded invocations produce three windows with exactly three counted requests.
  - Each window has one request, ten observations and a distinct window ID.
  - The invocations are separated by controlled clock advances that respect the two-second cooldown.
  - A run before activation and a run after deactivation each return `not_due` with zero HTTP calls.
- Attribution is correct.
  - Occurrences have `initiated_by` and `dispatched_by` equal to the composed automation (`local-rule-preparation`) with kind `automation`.
  - Activation, scope and ceiling use the configured human.
  - `read-allowance` shows `outstanding_amount == '0.15'`.
- Deactivation is the persisted disabled activation.
  - It is verified through `RecentPolling.read` after reconstruction.
  - Repeating it leaves the activation disabled, and later due work makes no request.
  - Liability is unchanged and no new receipt is added.
- Each invocation allows one bounded pass and nothing loops.
  - `run-x-due` requires `--once`; `RecentPolling.run_due` attempts one interval per call.
  - There is no acquisition before activation.
- Pending, unknown and lost-response retries fence redispatch.
  - `test_unknown_dispatch_retry_and_ceiling_update_never_redispatch_or_release[False/True]` covers a 202 pending response and a URLError lost response.
  - Retries return the identical result (exit 2, `uncertain`).
  - HTTP is counted at one call. The operation list holds one entry, the outstanding amount stays `0.05`, and no window is saved.
  - The ceiling pause, raise and unpause, and final reconciliation, leave the response fenced.
- The capture conflict is fixed.
  - `test_capture_conflict_preserves_owner_reason_and_fences_retry` asserts exit 1, status `discarded` and reason `recent_x_capture_conflict`.
  - It also asserts persisted state, clean stderr and logs, and no second HTTP call.
- Waiting outcomes stay distinct from dispatch.
  - In my probes, a due run with a disabled X route returned `waiting/live_x_disabled`.
  - Due runs with a missing binding, a missing ceiling and a paused ceiling returned `live_x_cost_configuration_required`, `cost_control_missing` and `cost_scope_paused`.
  - All exited 0, with zero HTTP calls.

### S03-A04 — identity, secrecy, sanitization and regressions: VERIFIED

- Forged actor or workspace arguments are rejected before any write or HTTP request.
  - The new subparsers define no identity options. Argparse rejects `--actor`, `--act`, `--workspace-id`, `--workspace`, `--work` and `--worker-id`, whether placed before or after the command, with fixed JSON `invalid_arguments` and exit 2.
  - This happens before `compose`, so no accounting write occurs.
  - `run()` also refuses `actor` / `workspace_id` in `explicit_options` as defence in depth.
  - Identity comes only from `app.actor` (the file's `local.actor_id`) and `app.worker` (automation).
- Output and logs are source-free.
  - Projection is an allowlist (`ALLOWANCE_FIELDS`, `STATUSES`, validated UUIDs, `safe_reason`).
  - Unknown owner text becomes `operator_command_failed`.
  - Tests assert that secret and provider-handle sentinels are absent from stdout, stderr and `caplog`, including a malformed config and a DSN containing a secret.
  - My probes covered about 40 failing commands. None echoed submitted values, and stderr was empty throughout.
- Reason coverage.
  - I cross-checked the `REASONS` allowlist against the owner codes reachable from the seven commands (cost store, admission, route, polling store, recent store).
  - The unlisted codes are reachable only through reconciliation/recovery, offline fixture routes and topic/policy configuration, none of which these commands call.
  - The one prior gap (`recent_x_capture_conflict`) is now in the allowlist and tested.
- Parse errors are sanitized.
  - Parse failures exit 2 with fixed JSON, and `--help` is unaffected.
- Regressions: none found.
  - `smi-ingest` defaults, abbreviations (`--conf`, `--sch`, `--sec`) and legacy flags are retained.
  - Start-up and storage behaviour is retained: no evidence directory is created.
  - The S02 acceptance suites pass.
- Named definitions are strict.
  - `[cost_scopes.NAME]` is validated through `CostScope` at load, whether or not it is selected.
  - Unknown keys, floats, booleans, wrong types and bad currency, period or basis are rejected.
  - Definitions enter the digest canonically: `0.0010` and `0.001` give the same digest, and `0.002` differs.
  - Integer `unit_rate` and `1E-3` normalize correctly.
  - `forecast_only` definitions load. `set-cost-ceiling` on one returns `cost_scope_not_metered`.

### Constraints cross-check

All product-owner constraints in the handoff are satisfied. Specific checks:

- All seven commands require `--config`. Without it the command returns `configuration_required` with exit 1.
- `set-cost-ceiling` requires exactly one pause flag. A missing or contradictory flag fails at parse time, before any mutation.
- No monetary defaults are created.
- Raising or unpausing a ceiling does not clear meter failure or settle liabilities.
- `run-x-due` never impersonates the human.
- Deactivation claims no separate deactivator, timestamp or receipt.
- The docs state the same behaviour:
  - Exit codes are 1 for failure and 2 for parse or uncertain.
  - Activation validates bounds, and due dispatch separately checks gates.
  - Examples were checked against the shipped CLI shape, and anchors resolve.
- No migrations, DDL or new tables were added. There is no new receipt or audit model, no daemon, and no provider probe.

## Findings

None. No BLOCKER, MAJOR or MINOR finding was identified, so none is reported.

## Notes (not findings)

These observations carry no failure scenario against the spec:

1. Parse failures on the legacy `smi-ingest` subcommands now emit JSON `invalid_arguments` on stdout with exit 2, instead of argparse usage on stderr.
   - The accepted syntax and exit code are unchanged.
   - The Implementor's handoff and `docs/development.md` disclose this.
   - The existing 1026-test suite passes.
2. Exit code 2 is shared by parse errors and `uncertain` outcomes. The stdout JSON (`code: invalid_arguments` versus `status: uncertain`) distinguishes them, and the docs state it.
3. `deactivate-x-topic` for a topic with no activation returns `deactivated`, because the owner's `UPDATE` matches zero rows. This is owner behaviour behind a thin adapter, and the spec does not ask for a distinct result.
4. The effective digest of every configuration changes with this range, because `cost_scopes` is now part of the canonical input. No requirement or test pins digest values across versions.
5. The docs' example period (`2026-11-07`..`2026-11-08`) is already past on the review date. The docs tell the reader to replace it with the current explicit accounting interval, and readiness would report `cost_period_inactive` otherwise.

## Commands run

All commands were run from the repository root. Suites ran one at a time against the compose-default PostgreSQL (`127.0.0.1:6543`, temporary schemas). No live provider call was made and no provider secret was set.

| Command | Result |
| --- | --- |
| `git diff 4861924..612e146 -- . ':!.scratch'` (plus `--stat`, `git log`) | read; 10 files, 703 insertions, 9 deletions |
| `uv run --locked python tools/check.py --static` | exit 0: ruff passed; documentation links, ERD coverage and instruction symlinks passed |
| `uv run --locked python -m pytest tests/test_operator_commands.py -q -p no:cacheprovider` | 28 passed in 16.58s |
| `uv run --locked python -m pytest tests/test_pilot_configuration.py tests/test_live_recent.py -q -p no:cacheprovider` | 122 passed in 32.17s |
| `uv run --locked python tools/check.py` (full shared check: static checks, PostgreSQL preflight, full suite) | exit 0; 1026 passed in 675.07s (0:11:15) |
| Reason-code cross-check script (scratchpad, not in the repository), run with `uv run --locked python` | compared `REASONS` with owner codes in `smi_costs`, `smi_monitoring/polling` and `smi_monitoring/recent`; the unlisted codes are unreachable from the seven commands |
| Reviewer probe modules (scratchpad, outside the repository) run with `PYTHONPATH=tests uv run --locked python -m pytest <probe> -p conftest -p no:cacheprovider --rootdir=. -c pyproject.toml` | 4 probes passed. They covered about 40 failing and edge invocations (owner reasons, identity-flag spellings before and after the command, integer and exponent rates, forecast-only scopes, disabled X route, waiting outcomes, equal-retry idempotence) with zero HTTP calls |

The probe modules lived in the session scratchpad and wrote only there. The only repository writes were this report and ignored tool caches. The pre-existing modification to `.scratch/pilot-roadmap/orchestration-state.md` predates this review and was not touched.
