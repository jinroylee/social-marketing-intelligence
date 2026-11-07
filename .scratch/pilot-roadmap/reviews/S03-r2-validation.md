# S03 validation, round 2

Reviewed the specification, neutral handoff, Reviewer report, cumulative product diff `4861924..be5c78d`, and relevant owners, callers, tests, and documentation. The product tree at validation HEAD `a53da33` equals `be5c78d`; the additional commits change scratch artifacts only.

## Verdict

ACCEPTED FINDINGS: S03-R2-F1

Counts: ACCEPT 0, PARTIAL 1, REJECT 0. The accepted concern is minor documentation drift. The proposed correction needs narrower wording. No additional Validator finding was identified.

## Per-finding judgments

### S03-R2-F1

**Judgment: PARTIALLY ACCEPT. Severity: MINOR.**

The two primary locations are stale:

- `docs/development.md:168` says the prerequisites are documented "without introducing its mutation commands early." The shipped parser already registers the commands, and the same document describes them under `#explicit-operator-commands`.
- `docs/user-guide.md:891` delegates the fuller setup sequence to S03 instead of directing the operator to the implemented sequence in section 22.1.

These statements conflict with the repository requirement to distinguish implemented behavior from future design. Correcting two sentences is worthwhile for this MVP because both paragraphs explain how to satisfy readiness prerequisites.

The Reviewer's suggested development wording needs modification. Its phrase "These public prerequisites are what the shipped ... commands create" is too broad for a paragraph that also requires catalog registration and publication. Including `bind-cost-route` there also obscures the binding distinction: the model admits directly against `ResponsesRoute.scope_id`; source routes require separate bindings. The CLI does not create catalogs or publications.

**Modified correction:** link the development paragraph to the installed cost commands, explicitly retain separate catalog/publication setup, and link the user-guide readiness paragraph to section 22.1. State that binding applies to source routes. Exact replacements appear below.

The optional edits in `docs/local-review.md:284` and `src/smi_review/AGENTS.md:66` are unnecessary for this finding. The CLI delegates to the trusted Python owners, and the browser remains read-only for these controls. Those statements do not establish an additional correctness issue.

### Independent acceptance spot verification

The following checks use the actual implementation and tests, rather than the Reviewer's claimed results.

| Criterion or constraint | Independent evidence |
| --- | --- |
| S03-A01: command-created model prerequisites and shipped journeys | Inspected `test_command_created_model_controls_enable_shipped_three_journeys` and its `current_campaign`, `publish`, and `ingest_account` helpers. The parent process migrates accounting but makes no scope, ceiling, or binding writes. Two shipped `python -m smi_ingestion` subprocesses create MODEL scope and ceiling. The test checks missing scope before setup, then uses the shipped server for interpretation, explicit selection, a saved nonempty ranking with exact observation/publication support, and a supported answer. It asserts final readiness and synthetic usage of `0.006`. The independent runtime audit passed with all three parent-process accounting configuration APIs blocked during the test body. Public reads found exactly three operations, each with synthetic usage `0.002`, configured scope ownership, and healthy meters. All three actor/method pairs were distinct. |
| S03-A01: installed source binding | `test_bounded_due_passes_bind_real_route_and_persist_deactivation` reconstructs composition, reads the real `x-recent-search` binding with `max_units=10`, checks readiness, and asserts three counted fake requests and three windows. The binding is separate from model admission. Passed in the full shared check. |
| S03-A02: retries, conflicts, and mutable ceilings | The command tests compare reconstructed immutable scopes and bindings, preserve attribution, and assert zero operations from setup. Changed rate reuse returns `cost_scope_conflict`; invalid binding bounds fail without replacing the original binding. Ceiling tests compare allowance before and after a currency mismatch, require exactly one pause flag, and retain failed-meter health after raising/unpausing. Inspected the owner's transactional conflict checks in `smi_costs/store.py`. Passed in the full shared check. |
| S03-A03: bounded polling and deactivation | The counted fake-HTTP test checks no request before activation, three distinct eligible intervals with automation attribution, the pinned activation/revision, and persisted disabled state after repeated deactivation and reconstruction. A further due command makes no request and retains liability. `RecentPolling.run_due` returns after one selected interval. Passed in the full shared check. |
| Uncertain X requests never redispatch | Inspected `RecentPolling._run`: persisted dispatched/uncertain outcomes return before gates, admission, or HTTP. Both pending-response and lost-response command cases check the original result, one request, retained liability, and no redispatch after ceiling changes, time advancement, reconstruction, or final reconciliation. Passed in the full shared check. |
| S03-A04: identity flags and abbreviations | Ran an independent in-memory parser probe across seven complete commands, 15 forged spellings, and both argument positions: 210 cases. All 208 identity/unknown-flag cases returned exit 2, fixed `invalid_arguments` JSON, and empty stderr before configuration was reached. The other two were legitimate `--a` abbreviations of `--adapter` and `--amount`; neither sets an identity destination. All seven commands require a file. Existing `--conf`, `--sch`, and `--sec` abbreviations still parse to their canonical destinations. The probe performed zero configuration, database, or provider calls. |
| S03-A04: source-free output and owner reasons | Inspected the allowance/status/UUID projections and exception boundary. Independently checked that `safe_reason` retains `cost_scope_conflict` and `recent_x_capture_conflict` and replaces arbitrary sentinel text. Existing command tests inject malformed config, a bad DSN, owner exceptions, source text, a continuation handle, and lost HTTP; they inspect stdout, stderr, and logs. Passed in the full shared check. |
| Round-1 correction `0085486` | Inspected the commit and current code: `recent_x_capture_conflict` is in `REASONS`. Its regression test checks exit 1, `discarded`, the exact owner reason in JSON and persisted state, no sentinel leakage, the original occurrence, and one HTTP request across retry. Passed in the full shared check. |
| Inert definitions and existing behavior | Named scopes validate before selection and contribute canonically to the digest. Configuration loading, composition, and readiness do not apply them. The diff adds no migration, audit table, daemon, provider probe, model adapter, or reconciliation/recovery command. The shared check includes the S02 and live-recent suites. Passed in the full shared check. |

The runtime attribution audit found exactly these operations, all on the command-created `pilot-model` scope owned by the configured human:

| Actor | Kind | Method | Synthetic usage |
| --- | --- | --- | --- |
| `operator` | human | `published-kb-extractive-answer-v1` | `0.002` |
| `local-rule-preparation` | automation | `current-kb-supported-ranking-responses-v1` | `0.002` |
| `campaign-criteria-model` | automation | `campaign-criteria-responses-v1` | `0.002` |

## Implementor instructions

Resolve only the two primary documentation sentences for F1. No runtime change or new test is needed for this correction.

1. In `docs/development.md:168`, replace the final sentence beginning "S03 owns" with:

   > Use the shipped `configure-cost-scope` and `set-cost-ceiling` commands described under [Explicit operator commands](#explicit-operator-commands) for model accounting setup. Catalog registration and publication remain separate explicit prerequisites.

   Keep the existing public-owner explanation and the statement that startup performs no setup. Do not add a model route binding.

2. In `docs/user-guide.md:891`, replace its final sentence with:

   > Explicit migration, catalog registration and accounting setup remain necessary. Follow [section 22.1](#221-explicit-scope-rates-binding-and-allowance) for the shipped scope and ceiling commands and the separate source-route binding.

3. Read both updated paragraphs in context and run `uv run --locked python tools/check_docs.py`. The correction is proven when both paragraphs describe installed commands, the links resolve, catalog/publication setup stays explicit, and source binding remains separate from model admission. The optional local-review/module wording changes are not required.

## Commands run

| Command or probe | Result |
| --- | --- |
| `git diff --stat 4861924..be5c78d -- . ':!.scratch'`; `git diff 4861924..be5c78d -- src`; `git diff 4861924..be5c78d -- docs`; read `tests/test_operator_commands.py` | Inspected all 10 product files, totaling 701 insertions and 7 deletions, and surrounding owner/caller/helper contracts. No schema or migration change. |
| `git diff be5c78d HEAD -- . ':!.scratch'`; `git diff --exit-code be5c78d -- . ':!.scratch'` | Empty; product worktree matches the reviewed commit. |
| `git show --stat --oneline 0085486`; `git show 0085486 -- src/smi_review/configuration/operator.py` | Confirmed the reason allowlist correction and its added regression test. |
| Explicit tracked-path `git grep`, `cat`, `sed`, and `nl` reads | Confirmed both primary F1 locations, the installed CLI/docs, public owner retry/dispatch semantics, composition identities, and model-journey prerequisites. |
| `uv run --locked python -` with the independent parser/reason probe | Passed 210 flag cases, seven missing-config cases, accepted legacy abbreviations, and known/unknown reason checks. No configuration, database, or provider call. |
| `uv run --locked python tools/check.py` | Exit 0. Ruff, documentation links, physical ERD coverage, instruction symlinks, and PostgreSQL preflight passed. All 1026 tests passed in 683.45 seconds. Ran once in the foreground and waited for completion. |
| `uv run --locked python -` with an in-memory pytest plugin, targeting `tests/test_operator_commands.py::test_command_created_model_controls_enable_shipped_three_journeys -q -p no:cacheprovider` | Exit 0, 1 passed in 1.96 seconds after the shared run. During the test body, `unittest.mock.patch.object` made parent-process `UsageAccounting.configure_scope`, `configure_ceiling`, and `configure_route` raise on use. Before fixture teardown, the plugin inspected operations through public `UsageAccounting.list` and verified exact actor/method pairs, scope ownership, synthetic usage, and meter health. |

Test suites run sequentially. No live provider call or real provider secret was used. No secret file or environment value was printed. The forbidden orchestration, implementor, answer, issue, and dispatch artifacts were not opened. Only this report was deliberately written in the repository.
