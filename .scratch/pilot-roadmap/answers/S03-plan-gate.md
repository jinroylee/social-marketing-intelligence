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
