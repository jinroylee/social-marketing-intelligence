# S03. Recorded operator commands for cost controls and bounded X polling

Status: resolved
Assignee: Implementor, Agent 1
Baseline: `10db0c4`
Product starting state: `42fbe12`
Branch: `integration/pilot-roadmap`
Task: `task_7a0f788122f8`
Dispatch: `ctx_e3324520fa03`

## Contract and blockers

- [Assigned spec](../../../implementation-roadmap/specs/03-operator-commands.md), [accepted requirements](../../../docs/functional-requirements.md), [interface/acceptance contract](../../../docs/implementation-spec.md), and [shared adapter/evidence contract](../../../implementation-roadmap/architecture-target.md#shared-contract).
- [Requirement trace](../../../implementation-roadmap/traceability.md), especially FR-C01, FR-S01, OFR-S03, OFR-E03 and UD-02.
- [Cost contract](../../../docs/costs.md), [monitoring contract](../../../docs/monitoring.md#gated-periodic-live-recent-x), [operator guide](../../../docs/user-guide.md), [configuration schema](../../../docs/development.md#validated-pilot-configuration), and [architecture](../../../docs/architecture.md).
- Direct blocker [S02](02-pilot-configuration.md) is completed. The coordinator records final review r3 PASS and validation r3 confirmation at `10db0c4`; the product equals `42fbe12`. The completed S02 shared check passed 998 tests against real PostgreSQL. S01 is also completed.
- Relevant durable decisions include [synthetic admission](../../../docs/adr/0006-bounded-synthetic-admission.md), [final billing/recovery](../../../docs/adr/0007-final-cost-evidence-and-meter-recovery.md), and [periodic X authority](../../../docs/adr/0023-bounded-recent-x-poll-authority.md).

Phase 1 changed only this issue. Phase 2 was released by reply `msg_db8d9f1a38b7` after the plan approval recorded at `4861924`. The full constraints are retained below and govern implementation and verification.

## Gap analysis

1. S02 supplies strict immutable `PilotConfig`, explicit-option-aware `PilotArgumentParser`, shared `compose`, source-free readiness, a fixture model transport and current domain owners. `smi-ingest` has no cost mutation/read commands or X activation/deactivation/due command.
2. `CostScope` is a validated immutable owner contract. `UsageAccounting.configure_scope`, `configure_route`, `configure_ceiling` and `allowance` already implement configuration, conflicts, workspace checks and scope-wide admission. The pilot file currently has no named cost-definition sections and rejects unknown root keys.
3. Responses model admission refers directly to `ResponsesRoute.scope_id`; its owner validates basis/unit/rate. `configure_route` supports fixture, offline keyword, Bright Data keyword/profile and X adapters, not a model adapter. A01's scope/binding/ceiling wording therefore needs an explicit owner-correct interpretation rather than an invented model binding.
4. Immutable scope/binding retries preserve their owner records. Activation uses a request ID and returns the same activation identity on retry. Ceiling setting is mutable and currently refreshes `updated_at` even for identical inputs; allowance is a current read. Deactivation sets existing activation `enabled=false` without a separate deactivator/time receipt. `run_due` intentionally handles a new due interval on each eligible invocation. The spec's general retry sentence needs to retain these different semantics without adding command receipt tables.
5. `RecentPolling.activate/deactivate` require an explicitly configured human monitoring operator. `run_due` requires an allowed automation identity; S02 composes `app.worker` as that identity. Activation remains independent of live process gates, credentials, current policy and spending. No file or new CLI command may silently activate a topic at startup.
6. Current polling results are source-free IDs/status/reasons; HTTP bodies, provider continuation tokens and credentials remain with their owners. New command diagnostics must not print raw parser/provider exceptions or arguments. Legacy CLI parse/default/abbreviation behavior must remain functional.
7. Topic/policy registration, evidence/catalog preparation and database migration already have public owners. S03 adds no topic-definition UI, provider probe, daemon, reconciliation/recovery command, new table or hidden setup. Real PostgreSQL tests can prepare those independent prerequisites explicitly and intercept external HTTP.

## Testable acceptance criteria

1. **S03-A01.** In a fresh explicitly migrated PostgreSQL schema, a file-configured simulated model initially reports a missing cost scope through readiness. The documented shipped commands create the selected immutable scope, appropriate installed route binding and matching explicit active ceiling. No startup or unrelated read creates them. After the owner-correct sequence approved under question 2, the shipped file-configured server completes criteria interpretation, explicit interpretation selection, nonempty ranked recommendation/save and a supported knowledge answer, with exact published support and attributable synthetic usage. Accounting setup for this journey uses the shipped commands, not test-only accounting writes; other domain prerequisites use public owners.
2. **S03-A02.** Repeating identical shipped scope/binding commands, including after reconstructing composition, preserves the same owner configuration and creates no additional operations or side effects. Changing a rate under the same scope ID returns `cost_scope_conflict` and leaves the original scope/allowance unchanged. Invalid route bounds return the owner's reason without writes. Mutable ceiling/read/deactivation and activation/due retry semantics follow the approved question-3 decision; no unknown response is re-dispatched.
3. **S03-A03.** With fake external HTTP, valid policy, explicit cost setup and a configured human monitoring role, the shipped activation command pins the exact topic revision and request ID. N bounded `run-x-due --once` invocations with N eligible due intervals and a controlled clock respecting cooldown produce N distinct windows and exactly N requests. Deactivation records the owner state change and a further invocation dispatches no request. Each invocation processes at most one due interval; no implicit loop, source acquisition before activation, changed topic authority or fallback is added. Pending/unknown/lost-response retries preserve the original attempt and liability with zero redispatch.
4. **S03-A04.** Actor/workspace come only from the approved trusted configuration/owner composition, with the approved human/automation distinction. Forged actor/workspace arguments are rejected before domain writes or HTTP. Output/logs contain safe logical IDs, status, named owner reasons and allowed accounting metadata; distinctive secret values, DSNs/private paths, raw input/response/error bodies and provider handles/continuation tokens remain absent. Parse and owner failures are sanitized. Existing CLI defaults, accepted abbreviations, read-only startup/storage behavior and S02 acceptance tests remain passing.

Verification after approval will use sequential focused tests and `uv run --locked python tools/check.py` against real PostgreSQL, with simulated external I/O only. The current quota note favors one complete shared run after focused checks pass. No tests are weakened, skipped or xfail-marked.

## Planned approach and checkpoint

Extend the existing S02 configuration/CLI boundary with optional named immutable cost definitions and a small operator command facade over the already composed accounting/polling owners. Keep argument registration, trusted identity and source-free result/error projection at that boundary. Domain owners retain SQL, validation, cost admission, source permission, authority, retries and persisted scope. Expose the seven specified subcommands on the existing shipped tool, require explicit setup commands and `run-x-due --once`, and preserve S02 startup/secret/default/abbreviation contracts. Update development schema/composition documentation and user/cost/monitoring operator sequences together. No generated roadmap edit, schema migration, provider execution, browser form, receipt cache or daemon is planned.

- **Blocking first steps.** Obtain the Answerer's decisions and plan approval; record them here before application changes. Finalize the immutable named cost-definition shape and trusted command identities first.
- **Independent workstreams.** One authorized application writer handles configuration, command adapters, tests and docs. Existing orchestrated reviewers provide independent review; no nested application writer is needed.
- **Shared mutable state.** Run database test processes sequentially and stage explicit owned paths. Do not modify or stage coordinator state, dispatch, answer or review artifacts.
- **Smallest safe decomposition.** Named definition parsing, one thin public command facade, shipped parser integration, owner-operation/HTTP checks and docs. The command facade can later be called by S26 without moving business rules into the CLI.

## Plan-gate questions

Each recommended decision is a product/interface choice left open by the spec. A yes answer accepts the recommendation.

1. **File format, CLI and trusted identity.** Approve the seven commands as `smi-ingest --config PATH COMMAND`, with `--config` required for this new family, optional `[cost_scopes.NAME]` tables inside that same bounded version-1 pilot TOML, and `configure-cost-scope --section NAME` selecting exactly one validated `CostScope` definition? Recommendation is yes. All definitions validate and contribute to the non-secret digest, but none is applied at load/compose/startup. New commands expose no actor/workspace flags; `local.actor_id/workspace_id` provide the human identity, and existing explicit connection/schema overrides retain their S02 meaning. Existing legacy commands remain unchanged.
2. **A01 model binding mismatch.** Approve model scope plus ceiling as the actual model prerequisite, and exercise the required binding command with a separate installed source scope/route in the documented/tested sequence? Recommendation is yes. Model Responses uses its configured `scope_id` directly; there is no model adapter in `UsageAccounting.configure_route`. Do not invent one or bind a fixture call to weighted-token units merely to satisfy the wording. The complete shipped sequence still covers scope, route binding and ceiling, and then the three model journeys; the guide states which setup enables which route.
3. **Retry and recording semantics.** Approve preserving each existing owner's semantics instead of introducing a universal original-response cache or new receipt model? Recommendation is yes. Scope/binding exact retries are immutable no-ops; activation request retries reopen the original identity with the owner's duplicate status; ceiling is a mutable explicit control and allowance is a fresh read; repeated deactivation keeps existing activation disabled. Each `run-x-due --once` is a distinct bounded pass over due work, while the owner's logical occurrence prevents any uncertain/dispatched attempt from reissuing HTTP. Please identify any stronger same-command/no-write guarantee required beyond scope/binding before implementation.
4. **Automation and deactivation attribution.** Approve `run-x-due` using the existing composed allowed automation identity, while human cost/activation/deactivation commands use the configured operator? Recommendation is yes. Existing activation/attempt/cost records retain their actual owner attribution. Deactivation currently persists `enabled=false` but has no separate deactivator/time receipt; the CLI may identify the configured invoker as invocation context, without claiming that context is a newly persisted receipt. Retain that existing representation and document it rather than adding columns/tables or falsely labeling the worker as a human. If the outcome requires a durable distinct deactivator/time audit, please state the intended exception to the no-schema/no-new-receipt scope.
5. **Command output and errors.** Approve one source-free JSON result/error projection for new operator commands, with fixed parse-error reasons and allowed logical IDs/accounting fields, while legacy parsing behavior outside this family remains functional? Recommendation is yes. Unknown/forged actor/workspace flags must fail without echoing their values, raw parser messages, paths, DSNs, secrets or provider handles. Polling outputs contain owner IDs/status/reasons, never raw windows or HTTP receipts. This remains a thin command boundary and adds no logging/receipt subsystem.
6. **Explicit pause state.** Approve requiring `--paused` or `--no-paused` on `set-cost-ceiling`, alongside explicit amount/currency/period inputs? Recommendation is yes. This makes the full desired control state visible and prevents changing an amount from implicitly unpausing an existing control. The accounting owner still validates and performs the update; no default rate, ceiling, currency or accounting period is invented.

## Plan decisions and completion

Coordinator reply `msg_db8d9f1a38b7` to `msg_4ed0c7b44e99` approves the plan with constraints and releases Phase 2. HEAD `4861924` contains only scratch coordination records since baseline `10db0c4`; product state remains `42fbe12`. All six decisions and acceptance refinements below are binding and recorded before implementation.

## Approved decisions and acceptance refinements

# S03 plan-gate decisions

Reviewed the [questions](S03-plan-gate-question.md), [S03 spec](../../../implementation-roadmap/specs/03-operator-commands.md), claimed issue, delivered S02 composition/parsing, cost and polling interfaces, and ADRs 0006/0007/0023.
S01/S02 completion satisfies the stated build dependency. This approves the implementation plan, not its eventual verification or any real provider execution.

## 1. Commands, named definitions, and trusted identity

DECISION: approve with constraints.
The existing shipped CLI and optional named TOML cost definitions are sufficient for a local operator; no second configuration system is needed.

- Require `--config` for all seven new commands. Validate every named definition through `CostScope`, reject unknown keys/types under the existing bounded parser, and include canonical definitions in the effective non-secret digest.
- `configure-cost-scope --section NAME` applies exactly that definition through the public accounting owner. Loading, composing, readiness, or configuring another section applies nothing else and creates no directories or business setup implicitly.
- Resolve human identity only from the effective trusted file configuration. Reject actor/workspace flags, including accepted abbreviations that would override identity, for this family; retain the S02 connection/schema override rules and legacy behavior elsewhere.

## 2. Model prerequisite and route-binding wording

DECISION: approve with constraints.
The installed model admits directly against `ResponsesRoute.scope_id`; inventing a model route adapter or charging a source request in weighted tokens would misrepresent the accounting contract.
Interpret A01 as a complete shipped setup sequence covering both model prerequisites and an actual installed source binding, with their distinct effects documented.

- Minimal model setup is `configure-cost-scope --section MODEL` followed by `set-cost-ceiling` for that exact scope, currency, period, explicit amount, and active pause state. The scope must match the configured model's basis, weighted-token unit, and rate version.
- Separately configure a valid installed source scope, run `bind-cost-route` with its real adapter and required `max_units`, and set its applicable ceiling. Use an existing offline route, or reuse A03's fake-HTTP X setup, rather than inventing a new adapter.
- Show that the binding persists and controls its corresponding route through public inspection/readiness and a bounded fixture/fake call. A03 can supply that effect proof. Do not treat an unrelated binding as a ritual or falsely report it as necessary for model admission.
- Before setup, readiness names the missing model scope. After setup, the shipped file-configured server must complete all three model journeys using command-created accounting state. No test-only accounting writes may enable those journeys.

## 3. Retry and recording semantics

DECISION: approve with constraints.
Preserve the owners' different retry contracts rather than introducing a universal response cache contrary to S03's no-new-receipt scope.

- Equal immutable scope/binding retries preserve original configuration and attribution with no new logical operation; changed reuse conflicts without partial writes. Test reconstruction as well as same-process retries.
- Activation request retries retain the same activation identity and original authority, with the owner's duplicate status. Changed request payloads conflict. Ceiling updates may refresh existing mutable metadata; allowance returns current state rather than a cached snapshot.
- Repeated deactivation leaves existing activation disabled. Each explicit `run-x-due --once` permits one bounded selection pass, not replay of the last command response; the same logical interval remains fenced against redispatch after unknown/dispatched outcomes.
- No stronger universal byte-identical-response or zero-write guarantee is required. Keep original attempts, commitments, and uncertainty; neither a new invocation nor accounting reconciliation authorizes another uncertain HTTP request.

## 4. Automation and deactivation attribution

DECISION: approve with constraints.
Use the composed allowed automation identity for due work and the configured human for operator controls.
The existing persisted disabled activation satisfies recorded deactivation without adding an audit schema that the spec excludes.

- Preserve actual activation, dispatch, and accounting authorship. Do not impersonate the human for automated work or allow callers to select a worker identity.
- Verify deactivation through the public polling read after reconstruction and prove subsequent due work makes no request. Invocation context may name the configured human, but must not claim a separately persisted deactivator, timestamp, or new receipt.
- Deactivation stops future dispatch and does not cancel an already dispatched provider request or release its liability. Retain existing owner concurrency and scope guards.

## 5. Output and error projection

DECISION: approve with constraints.
A small shared JSON projection for these commands is sufficient; owner records remain authoritative.

- Allowlist safe logical IDs, status, fixed reason codes, and permitted accounting metadata. Do not dump arguments, configs, owner objects, raw exceptions, source windows, acquisition receipts, or provider responses.
- Sanitize parse, configuration, database, and owner failures on stdout/stderr and logs without echoing submitted values. Known safe owner reason codes survive; unknown exception text becomes a fixed error reason. Use nonzero exits for command failures and expose no-work/waiting/uncertain outcomes distinctly.
- Reject forged actor/workspace input before writes or HTTP, while preserving legacy parsing/defaults and unambiguous abbreviations outside the prohibited identity overrides. Do not add a logging or receipt subsystem.

## 6. Explicit pause state

DECISION: approve.
Requiring exactly one of `--paused` and `--no-paused` makes every ceiling command state its intended control state and prevents an amount edit from silently unpausing work.

- Require amount, currency, and exact period as proposed. Missing or contradictory pause flags fail before mutation. Delegate currency/period/classification validation and updates to accounting; create no monetary defaults.
- Raising or unpausing a ceiling cannot clear failed-meter health, settle outstanding commitments, or restore an uncertain response.

## Acceptance coverage and required refinements

All four proposed criteria cover S03-A01 through A04 without weakening them, subject to the decisions above.

| ID | Required evidence or correction |
| --- | --- |
| A01 | Document the owner-correct model-scope/ceiling sequence and separately effective source binding. Run interpretation, explicit selection, nonempty ranked/save, and supported answer through the shipped server with exact support and synthetic usage, using only shipped commands for accounting setup. No startup writes or invented model adapter. |
| A02 | Prove immutable retries/conflicts and invalid bounds leave configuration and logical operations unchanged after reconstruction. Test mutable ceiling pause behavior, original activation identity, and uncertain-attempt non-redispatch; do not impose cached results on fresh allowance/due operations. |
| A03 | Use N actual eligible intervals and counted fake HTTP, preserving cooldown, the one-page ten-post bound, and sufficient declared commitments. Assert N windows/N requests, original revision/activation linkage, persistent disabled state, and zero further requests after deactivation. Also cover no activation and unknown/lost-response retries. |
| A04 | Exercise all new commands' result/error projections with distinctive secret/handle/path/DSN sentinels, rejected identity overrides, and correct human/automation records. Preserve S02's defaults, abbreviations, lazy storage, no-startup-write, and secret-reference contracts. |

Document explicit migration, topic/source-policy prerequisites, setup order, retry distinctions, and safe diagnostic outcomes in the named owner/operator/development docs. Tests may prepare non-accounting domain prerequisites through public owners; keep all HTTP fake and run database suites sequentially before the required full shared check.
Drop daemons, browser controls, new receipt/audit tables, provider probes, automatic setup, reconciliation, and meter-recovery commands from S03; their later obligations remain intact.
ESCALATE: none for this plan. Existing U1 live authorization/credential and W02 method-enable gates remain separate; the commands do not grant them implicitly.

PLAN APPROVED WITH CONSTRAINTS


## Completion

Implementation commit `5022f6dd75847ad055f066cd699da260a50d4c6d` adds the seven explicit controls, immutable named definitions, trusted human/automation selection and safe result/error projection. The [round-0 report](../implementor/S03-r0-report.md) maps all S03-A01 through A04 criteria to public owner, shipped subprocess/server and fake-HTTP evidence.

`uv run --locked python -m pytest tests/test_operator_commands.py tests/test_pilot_configuration.py tests/test_live_recent.py -q` passed 149 tests. `uv run --locked python tools/check.py` passed static checks, real PostgreSQL preflight and all 1025 tests in 683.15 seconds. No test was weakened or skipped, and no external provider was called. A previous shared run was deliberately cancelled for the final unexpected-exception diagnostic fallback; that cancellation is not claimed as a pass. Software implementation is complete for independent review; actual live/provider and human acceptance remain separately gated.


### Correction round 1, V1

The accepted Validator finding reproduces a safe fixed owner reason being lost by the operator projection. The focused fake-HTTP regression failed before the correction with `operator_command_failed` instead of persisted `recent_x_capture_conflict` (1 failed in 1.24 seconds), then passed after adding that single literal (1 passed in 1.49 seconds). The regression also verifies the same persisted discarded occurrence, empty stderr, no response text or sentinel in diagnostics, and no second HTTP request on retry. No owner, schema, receipt or retry behavior changed. All 28 operator-command tests passed in 15.62 seconds. Product correction commit is `0085486011796b773bd1dfbc2dd0a18bb1455c80`. The full shared check ran once after the operator tests and passed all 1026 tests in 697.18 seconds, plus static checks and real PostgreSQL preflight. The original supervised run completed with exit 0, confirmed from tool session `18279`; no suite rerun was needed on re-engagement. The [round-1 report](../implementor/S03-r1-fix-report.md) records all before/after evidence and the delivered diff. V1 is corrected and ready for independent re-review.


### Correction round 2, S03-R2-F1

Applied the Validator's partially accepted correction exactly in `docs/development.md` and `docs/user-guide.md`, committed as `5be40dbbc475ef18f84af1d909d8e2f17b2d9033`. Both readiness paragraphs now link the installed operator setup, preserve explicit catalog/publication prerequisites and separate source binding from direct model admission. The rest of each paragraph is unchanged. Both target headings were inspected in context; `uv run --locked python tools/check_docs.py` and `uv run --locked python tools/check.py --static` passed. No runtime, test, local-review or AGENTS.md change and no full-suite rerun was needed. The [round-2 report](../implementor/S03-r2-fix-report.md) records the exact scope and proof; the correction is ready for final round-3 review.
