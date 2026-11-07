# S03 validation, round 3

Independent validation of the Reviewer's PASS against the specification, neutral handoff, cumulative product diff `4861924..612e146`, and surrounding owners, callers, tests, and documentation. Validation HEAD is `94b87f2`; `git diff --exit-code 612e146 -- . ':!.scratch'` confirms the current product tree matches the review target.

## Verdict

NO ACCEPTED FINDINGS

The Reviewer's PASS is justified. Counts: ACCEPT 0, PARTIAL 0, REJECT 0. The five expressly non-finding notes are assessed below and are not included in finding counts. No additional Validator finding was identified.

## Per-finding judgments

### Reviewer's PASS

No finding IDs were submitted for acceptance, modification, or rejection. Independent inspection and runtime checks support the clean review. The full shared check passed all 1026 tests, including every integration test cited below; the additional command-only model audit also passed.

| Criterion or constraint | Independent evidence |
| --- | --- |
| S03-A01: command-created model controls and shipped journeys | Read `tests/test_operator_commands.py:362` and its `current_campaign`, `publish`, `ingest_account`, configuration, and shipped-server helpers. Domain setup uses public owners; accounting is migrated, but scope and ceiling are created only by two shipped `python -m smi_ingestion` subprocesses. Readiness first reports `cost_scope_missing`. The server test then creates and explicitly selects an interpretation, saves a nonempty ranking with the exact observation/publication support, and renders a supported answer. It checks final model readiness and synthetic actual usage of `0.006`. An independent runtime audit passed with parent-process `configure_scope`, `configure_route`, and `configure_ceiling` blocked throughout the test body. It observed exactly the two shipped setup commands and reopened three operations through public accounting reads: the criteria automation, ranking automation, and human answer each used the command-created scope with synthetic actual usage `0.002` and healthy meters. |
| S03-A01: separate installed source binding | `test_bounded_due_passes_bind_real_route_and_persist_deactivation` applies the X scope, real `x-recent-search` binding with ten declared units, and ceiling through commands. It reconstructs composition, checks the public binding and readiness, and counts three requests and three windows. Model admission uses `ResponsesRoute.scope_id` directly; neither code nor corrected guidance invents a model adapter. |
| S03-A02: immutable retries and conflicts | `UsageAccounting.configure_scope` uses `ON CONFLICT DO NOTHING`, compares immutable configuration, and raises within the transaction on changed reuse. `configure_route` retains the original binding and attribution. The command test at line 97 repeats scope/binding setup across reconstructed compositions, checks the original public reads, rejects changed rates with `cost_scope_conflict`, rejects invalid bounds, and checks that setup creates no operations. |
| Mutable controls and inert definitions | Ceiling updates are owner transactions for the exact scope currency and interval; allowance is a fresh locked owner read. The test at line 281 checks mismatch without mutation and retained failed-meter health after raising/unpausing. Exactly one pause flag is required by the parser. Named definitions validate before selection and remain inert during loading, composition, and readiness. An independent no-I/O probe confirmed equal digests for `0.0010`, `0.001`, and `1E-3`, a changed digest for `0.002`, and rejection of malformed unselected definitions. |
| S03-A03: one bounded pass and persisted deactivation | `RecentPolling.run_due` returns after one selected interval. The test at line 161 verifies no request before activation, duplicate activation identity, changed-payload conflict, the pinned revision, three eligible intervals with exactly three requests/windows, automation attribution, and public disabled state after repeated deactivation and reconstruction. A later due command makes no request and leaves the `0.15` liability. |
| Uncertain requests never redispatch | `src/smi_monitoring/polling/store.py:141` checks persisted dispatched, uncertain, collected, and discarded outcomes before runtime gates, accounting admission, or HTTP. The two cases at test line 250 cover pending HTTP and a lost response. They retain one operation and `0.05` outstanding, reproduce the same uncertain result after reconstruction and ceiling changes, and make no second request even after explicit final accounting reconciliation. |
| S03-A04: trusted identity and abbreviations | The command parsers expose no identity options. Independent runtime probes exercised seven complete command forms, eleven forged actor/workspace/worker spellings, and both argument positions: all 154 cases exited 2 with fixed `invalid_arguments` JSON and empty stderr before configuration loading. All seven missing-file cases returned `configuration_required`. Accepted `--conf`, `--sch`, and `--sec` abbreviations still record their canonical destinations. No configuration, database, or provider call occurred in these probes. |
| S03-A04: sanitized output and retained owner reasons | Inspected `REASONS`, allowance/status allowlists, UUID projection, and the parse/configuration/database/owner exception boundary in `operator.py`. Independent probes retained `cost_scope_conflict`, `monitoring_poll_activation_conflict`, and `recent_x_capture_conflict`, replaced unknown text, and excluded source/provider fields and invalid IDs from polling results. They also verified that activation/deactivation receive the human and due work receives automation. Existing integration cases cover malformed configuration, a bad DSN, unknown owner errors, source text, continuation handles, and lost HTTP with clean diagnostics. |
| Capture-conflict correction | The cumulative code includes `recent_x_capture_conflict` in `REASONS`. The regression at test line 213 sends duplicate native IDs with conflicting source text through fake HTTP; it asserts exit 1, `discarded`, the exact owner reason in JSON and persisted state, no source/secret/handle leakage, and one request across retry. |
| Scope and regressions | Reviewed all ten changed product files. The adapter delegates SQL, validation, and request claims to existing owners. There is no schema/migration, new audit receipt, automatic accounting setup, polling loop, provider probe, or reconciliation/recovery command. The shared check includes the S02 configuration and existing CLI suites. |

### Round-2 documentation correction

Commit `5be40db` changes only `docs/development.md` and `docs/user-guide.md`. An independent script compared both replacement passages with `.scratch/pilot-roadmap/reviews/S03-r2-validation.md`, the committed files, and the current files; both match exactly.

The development paragraph points to the shipped scope/ceiling commands while keeping catalog registration and publication separate. The user-guide readiness paragraph links section 22.1 and explicitly separates source-route binding. No broader runtime or optional documentation change was required. The documentation portion of the shared check passed, including the links.

### Reviewer's five notes

None warrants promotion to a Validator finding.

1. **Legacy parse-error formatting: no spec gap.** The parser now emits sanitized JSON on stdout for legacy parse failures, retaining exit 2. The handoff discloses this and `docs/development.md` documents it. The binding compatibility constraint preserves accepted syntax, defaults, and abbreviations; it does not require raw argparse diagnostics. The independent abbreviation probe passed.
2. **Shared exit 2: no spec gap.** `run` returns 2 for uncertainty, while parser failures return 2 with `code: invalid_arguments`. JSON distinguishes the outcomes, and the documentation explains them. The contract requires nonzero failures and distinct outcomes, not a unique process exit code per outcome.
3. **Deactivation without an activation: no spec gap.** For an existing valid topic, the owner's update can affect zero rows and return `deactivated`. This idempotent disabled state adds no receipt or claim of a separately recorded deactivator. S03 does not require an already-disabled status.
4. **Digest change across versions: no spec gap.** The new canonical `cost_scopes` input changes the digest even when empty. There is no cross-version fixed-digest requirement. Equal effective definitions remain deterministic, as independently probed; immutable accounting and polling identities remain owner-controlled.
5. **Dated accounting example: no spec gap.** Immediately before the TOML example, section 22.1 says to replace its period with an explicit current accounting interval. Readiness checks that interval and reports `cost_period_inactive` when it is stale. The example is not presented as a permanent active period or current commercial rate.

## Implementor instructions

None. No code, test, or documentation correction is required. The round-2 documentation instruction is satisfied exactly, and S03-A01..A04 are supported by independent verification. Live provider acceptance and actual human language-quality evidence remain unclaimed, as required by the handoff.

## Commands run

| Command or probe | Result |
| --- | --- |
| `git diff --stat 4861924..612e146 -- . ':!.scratch'`; scoped source/documentation diffs; full changed-test reads | Inspected the cumulative ten-file product change: 703 insertions and 9 deletions, including surrounding owners, callers, helpers, and local instructions. |
| `git diff --exit-code 612e146 -- . ':!.scratch'`; `git diff --check 4861924..612e146 -- . ':!.scratch'` | Exit 0; the product tree matches the target and the diff has no whitespace errors. |
| Explicit tracked-path `git grep`, `sed`, `cat`, and `git show` reads | Inspected CLI/configuration boundaries, readiness, identities, accounting conflicts, polling retry fences, documentation, and correction commits. A heading search with no match was retried with the actual heading text. |
| `uv run --locked python -` with the independent parser/reason probe | Passed 154 identity spelling/position cases, seven missing-config cases, accepted canonical abbreviations, and known/unknown reason checks; zero configuration/database/provider calls. |
| `uv run --locked python -` with the independent definition/projection probe | Passed decimal/digest normalization, invalid unselected definitions, result field/UUID projection, retained capture-conflict reason, and human/automation selection; zero database/provider calls. |
| `uv run --locked python -` with the round-2 text comparison | Passed exact replacement-text comparisons in Validator instructions, commit `5be40db`, and current documentation; confirmed the commit changes only the two requested documents. |
| `uv run --locked python tools/check.py` | Exit 0; 1026 tests passed in 683.42 seconds. Ruff, documentation links, physical ERD coverage, instruction symlinks, and PostgreSQL preflight passed. Ran once in the foreground and waited for completion. |
| `uv run --locked python -` with an in-memory pytest plugin, targeting `tests/test_operator_commands.py::test_command_created_model_controls_enable_shipped_three_journeys -q -p no:cacheprovider` | Exit 0; 1 test passed in 1.86 seconds after the shared suite. The plugin blocked all three parent-process accounting configuration APIs, recorded the two shipped setup subprocesses, and checked three public operation reads for exact scope ownership, actor/method attribution, synthetic usage `0.002` each, and healthy meters. |

Test suites ran one at a time. No live provider call was made and no real provider secret was set. No secret file or environment value was printed. The forbidden orchestration, implementor, answer, issue, and dispatch artifacts were not opened. Only this report was deliberately written in the repository; the pre-existing orchestration-state modification was left untouched.
