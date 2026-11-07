# S03 implementor report, round 0

## Implementation summary

Operators need an attributable shipped path to configure accounting and invoke one bounded X polling pass. S03 adds the seven file-configured `smi-ingest` controls through the existing public accounting and polling owners. Named TOML definitions remain inert until explicitly applied. Human controls use the configured human, while due work uses the composed allowed automation.

The approved plan is recorded in [the execution issue](../issues/03-operator-commands.md), including the coordinator's complete decisions. Work started from `4861924`, whose product state equals the assigned baseline `10db0c4` and completed S02 `42fbe12`. No external provider was called.

## Files changed

`git diff --stat 10db0c4..HEAD` at the delivered tree follows. It also includes the coordinator's pre-existing plan approval records from `4861924`; this worker did not modify or stage those records.

```text
 .../answers/S03-plan-gate-question.md              |  26 ++
 .scratch/pilot-roadmap/answers/S03-plan-gate.md    |  78 +++++
 .../dispatch/ctx_e3324520fa03-S03-implementor.md   | 101 ++++++
 .../pilot-roadmap/implementor/S03-r0-focused.log   |   4 +
 .../pilot-roadmap/implementor/S03-r0-report.md     | 102 ++++++
 .../implementor/S03-r0-shared-check.log            |  18 +
 .../pilot-roadmap/issues/03-operator-commands.md   | 150 ++++++++
 .scratch/pilot-roadmap/orchestration-state.md      |  12 +-
 docs/architecture.md                               |   2 +
 docs/costs.md                                      |   4 +
 docs/development.md                                |  12 +
 docs/monitoring.md                                 |   6 +
 docs/user-guide.md                                 |  51 ++-
 src/smi_ingestion/cli.py                           |   8 +-
 src/smi_review/configuration/AGENTS.md             |   2 +
 src/smi_review/configuration/operator.py           | 178 ++++++++++
 src/smi_review/configuration/settings.py           |  20 +-
 tests/test_operator_commands.py                    | 389 +++++++++++++++++++++
 18 files changed, 1155 insertions(+), 8 deletions(-)
```

- `src/smi_review/configuration/settings.py` adds immutable named `CostScope` definitions, strict owner validation and canonical digest input.
- `src/smi_review/configuration/operator.py` registers and executes the seven controls, projects safe results, selects trusted identities and sanitizes failures.
- `src/smi_ingestion/cli.py` installs the controls on the shipped entry point.
- `tests/test_operator_commands.py` exercises commands, owners, counted fake HTTP and the shipped server against real PostgreSQL.
- `docs/{development,user-guide,costs,monitoring,architecture}.md` and the configuration module's `AGENTS.md` document the installed interfaces, sequence, authority and diagnostics.
- The implementor issue/report retain the approved decisions and verification evidence.

## Affected components and blast radius

The change adds a configuration root section and one command facade. Accounting and monitoring keep all SQL, validation, locking, retry identities, liabilities and failure state. No schema or receipt/audit model changes.

Ingestion parse failures now return fixed JSON `invalid_arguments` and exit 2, including legacy subcommands. Accepted legacy syntax, explicit-option tracking, abbreviations, defaults, connection overrides and lazy storage remain covered by the S02 configuration suite. The review server's parsing stays unchanged. Source payload directories are not needed or created by these operator controls.

Model admission still uses `ResponsesRoute.scope_id` directly. A source binding controls its actual source adapter with the owner's unit bound. No model adapter or mismatched source/model unit was introduced. Fixture responses establish local wiring and synthetic accounting only.

## Acceptance criteria addressed

| Criterion | Evidence |
| --- | --- |
| S03-A01 | `test_command_created_model_controls_enable_shipped_three_journeys` starts from a fresh explicitly migrated schema, observes `cost_scope_missing`, invokes the shipped `python -m smi_ingestion` scope and ceiling commands, then starts the shipped file-configured review server. HTTP interpretation, explicit selection, ranked nonempty save and supported answer succeed. The saved ranking pins the exact observation/publication support and selected interpretation. Three fixture calls total exactly `0.006` synthetic amount. `test_bounded_due_passes_bind_real_route_and_persist_deactivation` separately proves command-created real X scope/binding/ceiling and its bounded route effect. |
| S03-A02 | `test_immutable_retries_conflicts_and_invalid_bounds_survive_reconstruction` preserves immutable scope/configuration/time/attribution and binding after repeated calls, changed-rate conflict, changed-binding conflict and invalid bounds, with zero logical operations. Named definitions are canonical and explicit-only. Activation duplicate retains identity, changed payload conflicts, ceiling state is mutable, and allowance is fresh. `test_ceiling_is_mutable_and_fresh_read_preserves_meter_health_and_validation` proves invalid currency leaves the ceiling unchanged and raising/unpausing does not recover failed meter health. |
| S03-A03 | `test_bounded_due_passes_bind_real_route_and_persist_deactivation` proves no request without activation, N=3 cadence-aligned eligible intervals, exactly three requests/windows, one page and ten returned posts per request, original activation/revision lineage and automation dispatch/accounting authorship. Reconstructed public reads show persistent disabled activation after repeated deactivation, and another due invocation makes zero requests without releasing `0.15` outstanding. Parametrized pending/lost-response tests preserve the original one-use identity and `0.05` liability, then prove no redispatch even after final provider accounting reconciliation. |
| S03-A04 | All seven result/error paths are exercised with distinctive credential, provider handle, path and DSN sentinels. Forged actor, abbreviated actor, workspace and worker options fail before writes or HTTP. Outputs omit source records/receipts and arbitrary owner text. Parse/configuration/database failures use fixed JSON codes. Public reads confirm original configured human attribution and composed automation records. The existing S02 configuration tests cover legacy defaults, abbreviations, secret references, no startup writes and lazy storage. |

## Test results and verification evidence

All PostgreSQL suites run sequentially against the real local test service. Fake HTTPS is intercepted at `OpenerDirector.open`; loopback-only guards prevent real external I/O. The model fixture uses no provider transport. The shipped CLI and review server execute as actual subprocesses in A01.

| Command | Result |
| --- | --- |
| `uv run --locked python tools/check.py --static` | Passed Ruff and documentation/ERD/instruction-symlink checks. |
| `uv run --locked python -m pytest tests/test_operator_commands.py tests/test_pilot_configuration.py tests/test_live_recent.py -q` | 149 passed in 47.45 seconds. |
| `uv run --locked python tools/check.py` | Passed lint, documentation/ERD/instruction-symlink checks, PostgreSQL preflight and all 1025 tests in 683.15 seconds. |

Earlier fixture iterations used the following commands. They are not final acceptance results.

| Command and iteration | Result and correction |
| --- | --- |
| `uv run --locked python -m pytest tests/test_operator_commands.py -q`, initial | 22 passed, 3 failed. Align test window ends to the owner's cadence. |
| `uv run --locked python -m pytest tests/test_operator_commands.py tests/test_pilot_configuration.py -q` | 111 passed, 1 failed. Include the required fake X result count. |
| `uv run --locked python -m pytest tests/test_operator_commands.py -q`, next | 24 passed, 1 failed. Include the configured literal query in fake source text so the owner retains the observations. |
| Focused three-file command before final additional coverage | 147 passed, then 148 passed after adding mutable ceiling/reconciliation and subprocess assertions. |

The first full shared run was deliberately interrupted before completion to add coverage and a fixed fallback for unexpected owner exception classes. That interrupted run is not a passing verification result. SIGINT also interrupted pytest fixture setup/teardown and printed a stash-key traceback; no product failure was diagnosed from that cancellation. The final focused run covers both `EvidenceError` and unexpected `RuntimeError` sentinels without raw output.

Final raw outputs are retained in the [focused pass log](S03-r0-focused.log) and [shared pass log](S03-r0-shared-check.log). Earlier raw iteration/cancellation logs remain local and untracked; the counts and reasons below record their limits. Coordinator-owned scratch state and pre-existing S02 raw logs were left untouched and unstaged.

The initial fixture iterations exposed cadence-alignment and literal-query/result-count requirements. The fixtures were corrected to satisfy those existing owner contracts; no production policy, test assertion or expected bound was weakened. The final focused run covers those paths successfully. No unrelated product failure was observed.

## Remaining limitations or concerns

Actual provider account authority, current source rights, commercial pricing, provider acceptance and human language/quality validation remain unverified and separately gated. Rates in the simulated examples are fictional. No daemon, browser mutation form, billing probe, reconciliation/recovery command or separate deactivation audit receipt is supplied by S03.

A waiting/no-work JSON status is not dispatch success. Unknown/dispatched intervals remain fenced even after accounting settlement. A new ceiling cannot restore missing responses or clear meter health. Mutable ceiling metadata can refresh on repetition; immutable scope/binding retries preserve their records. Public owner readers remain the full authoritative record; command output intentionally omits user-submitted identifiers and source-bearing details.

## Commit SHAs

- Implementation and aligned documentation/tests are committed at `5022f6dd75847ad055f066cd699da260a50d4c6d`.
- Approved starting record is `4861924`; assigned comparison baseline is `10db0c4`.
- This report, the resolved execution issue and final pass logs are committed separately. Its commit identifier is supplied in `worker_done`.

No push was performed.

## Implementor notes (private)

Model the Domain shaped the use of immutable owner `CostScope` values in a named tuple collection rather than a second configuration schema. Prove It Works shaped the actual CLI/server subprocess journeys, public reconstructed owner reads and counted fake HTTP. The seven adapters add no SQL or new domain authority.

The JSON projection omits user-submitted section/topic/scope identifiers and full owner documents. Generated UUIDs, bounded status/reason vocabulary and selected accounting metadata provide the needed outcomes without reflecting arbitrary source/provider input. A root ingestion parser diagnostic boundary sanitizes failures that occur before a subcommand can be selected while preserving argparse's accepted syntax.
