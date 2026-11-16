# H1 implementation report

Make unapproved test weakening and gate edits fail the shared check, and bind full-check evidence to clean committed inputs and independently human-approved exact changes.

Implementation is delivered for review. H1 is **pending human protected-change approval and a subsequent green recorded full check**; this report does not close H1 or grant approval. The dispatched bootstrap exception requires the interim recorder and an additional full pytest run, and permits its actual protected-change refusal to remain visible.

## Scope and commits

Whole-ticket baseline: `4403f6c` (`chore(scratch): start H1 implementation`). Every real H1 guard/check-record invocation uses this baseline, not a later metadata-only parent. Branch: `integration/pilot-roadmap`; no push.

- `69202d3f74af89a47eea617b0ad4ec9d419f3650`: separate first commit finalizes the approved neutral contract, AC amendments, Q01–Q21/N1–N9, R52–R93 and revised R32 before code.
- `a2b6a0985aefe96bbd1209b17b0584b9f0e42ad1`: direct Git snapshots, exact approval validation, Python/locked Acorn inspection, guard CLI, synthetic fixture and guard tests.
- `3f5452d44a8c2e4fdc12207a8b86b7122ac7887c`: framed runner, complete pytest selection, immutable record/reuse/concurrency, shared-check integration, CI/development/owner docs and recorder/integration tests.
- `6dc2f63364604a64c2b49e68b091cadaf33140a8`: direct Node alias rebinding and combined approval/source input budget, with failing-before regressions.
- `06118a9a30237a3852315661e1e015b39725ecca`: recognized interim history retained without green reuse, with failing-before regression.
- `f74b1ad9de93b3c7718e1d2e7a64e0029aba07a2`: committed acceptance evidence, logs, complete row map and neutral handoff before the required recorder invocation. The following metadata-only commit adds its unedited script-written artifacts and this actual result; its HEAD is identified by worker_done, and it changes no check/product input.

Files: `tools/check_test_integrity.py`, `tools/check_record.py`, `tools/h1/{common,git_inputs,syntax,guard,events,evidence,recording}.py`, `tools/h1/parser.mjs`, its package manifest/lock, package instructions/symlink, shared `tools/check.py`, CI workflow, `.gitignore`, development and tools-owner docs, synthetic test support and three new test modules, the existing database-preflight test, and the approved scratch contract/evidence/handoff. No application code or real trust store was written.

## Acceptance evidence

All names below are ordinary pytest tests. Parameterized nodes exercise language/input variants. The complete [R01–R93 test map](H1-r1-row-map.md) maps every retained row to at least one ordinary test.

| AC | Observable verification |
| --- | --- |
| AC1 | `test_R09_R10_R68_R78_direct_base_and_independent_index`, `test_R10_out_of_window_large_deleted_source`, `test_R21_approval_bytes_share_aggregate_budget`, `test_invalid_base_rows`, `test_R76_R77_root_fallback_and_head_only`: explicit/env/fallback selection, direct nonancestor trees, independent index and working views, invalid revisions and selected-window limits. |
| AC2 | `test_guard_source_rows`, `test_guard_allowed_rows`, `test_existing_fixture_rows`, `test_node_rows`, `test_rename_cannot_hide_removal`, `test_R55_new_tests_do_not_rebind_assertion_apis`, `test_R55_node_direct_alias_reassignment_requires_approval`, `test_R55_independent_class_tests_and_comment_region`, `test_R55_node_additive_suite_member_and_scoped_names`: changed existing assertions/exceptions/params/helpers/imports/tests, additive independent definitions, formatting, duplicates/bindings, Node and fixtures. |
| AC3 | `test_guard_source_rows`, `test_node_rows`, `test_R62_R64_commonjs_aliases_and_node_comment_regions`, `test_R54_exact_skip_approval_wrong_rule_path_and_revocation`: Python/Node real suppression APIs/comments, aliases/options, broad handlers including tuple aliases and comment association; quoted fixture data is allowed. |
| AC4 | `test_protected_rows`, `test_R70_pyproject_subtrees_and_gate_config`, `test_R11_two_protected_paths_exact_subset`: gate/agent/harness/holdout surfaces, ASCII lookup, exact approval scope and unrelated project metadata. |
| AC5 | `test_R11_R13_R32_R33_R53_R54_R59_exact_approval`, `test_R11_two_protected_paths_exact_subset`, `test_R54_exact_skip_approval_wrong_rule_path_and_revocation`, `test_R73_R79_exact_unicode_rename_modes_and_absence`, `test_approval_input_rows`, `test_R13_R20_incomplete_manifest_refused`, `test_R79_malformed_paths_and_modes`: synthetic immutable references and human-context model; whole-file/path/mode scopes, revocation, malformed/unknown/self-asserted inputs and rename absence sides. |
| AC6 | `test_diagnostic_paths_and_R81_duplicates`, `test_python_line_positions`, `test_R16_complete_flags_and_R79_authority_flags`, `test_R38_R39_shared_order_static_and_default`, `test_database_preflight_fails_once_without_credentials_or_test_tracebacks`: stable sorted diagnostics, exact parser lines, guard-first/static/default behavior, unknown diagnostic propagation and one sanitized PostgreSQL message. |
| AC7 | `test_R40_R41_R42_R83_R84_dirty_and_output_boundaries`, `test_R40_deleted_tracked_input_and_R42_invalid_repo`, `test_R18_R22_output_label_never_opens_external_target`, `test_R50_R58_R90_latest_failure_reuse_and_concurrency`, `test_R56_R88_execution_identity_and_distinct_reruns`: clean committed-only eligibility, output roots, failed/latest reuse, explicit attempts and one matching default child. |
| AC8 | `test_R18_R22_R43_record_fields_hash_and_label`, `test_R85_linked_worktree_uses_main_artifact_root`, `test_R35_interim_history_never_reused_as_schema_one_evidence`, `test_R86_bounded_byte_stream_and_R87_nested_output`, `test_R56_R88_execution_identity_and_distinct_reruns`: schema/count/hash fields, main-repository artifacts, raw bytes beyond 100 MiB and unique immutable reruns. |
| AC9 | `test_R43_R82_failed_child_counts_and_exit`, `test_python_summary_cases`, `test_node_summary_styles`, `test_invalid_full_success`, `test_R47_conflicting_or_missing_python_terminal_summary`, `test_R46_R34_guard_failure_not_run_and_unknown_diagnostic`, `test_launch_and_publication_errors`: terminal counts, supplemental counts, failed vs invalid/not-run/launch states. |
| AC10 | `test_R44_R57_real_collectable_failures_survive_collection_error_and_inherited_subset`: actual isolated pytest reports two failing nodes plus collection error with inherited subset/early-stop text removed; `test_R93_environment_overrides_are_not_forwarded` verifies all seven removed variables. |
| AC11 | `test_R48_R92_changed_source_and_R56_trust`, `test_R49_R89_artifact_corruption`, `test_R35_R49_R89_latest_and_index_consistency`, `test_R50_R58_R90_latest_failure_reuse_and_concurrency`, `test_R58_interrupted_recorder_releases_lock`, `test_launch_and_publication_errors`: source/trust changes, corruption, concurrency, interrupted locks, I/O and real child exits. |
| AC12 | `test_R23_R24_R25_development_and_owner_contracts`, all retained rows in the linked map, Ruff/docs checks, focused tests and the separate full pytest log. |

## Commands and results

All log paths in this table are relative to `.scratch/pilot-roadmap/implementor/`. Checks ran sequentially against the one shared database; no helper agents or parallel suite processes were used.

| Command | Actual result | Log |
| --- | --- | --- |
| `npm view acorn@8.15.0 version --json` | Exit 0, version 8.15.0. | Tool execution record. |
| `npm install --prefix tools --ignore-scripts --package-lock-only`, then `npm ci --prefix tools --ignore-scripts` | Exit 0; locked tools-only parser installed without lifecycle scripts. | Tool execution record. |
| `uv run --locked ruff check src tests tools` | Exit 0, all checks passed. | `H1-r1-lint.log` |
| `uv run --locked python tools/check_docs.py` | Exit 0, links/ERD/instruction symlinks passed. | `H1-r1-docs.log` |
| `uv run --locked python -c 'from tools.check import database_ready; raise SystemExit(0 if database_ready() else 1)'` | Exit 0, real configured PostgreSQL preflight passed; no connection value printed. | `H1-r1-database.log` |
| `node tools/check_client.mjs` | Exit 0, 51 EN/KO keys and 54 references passed. | `H1-r1-client-catalog.log` |
| `node --test tests/client/*.test.mjs` | Exit 0, 49 passed; 0 failed/cancelled/skipped/todo. | `H1-r1-node.log` |
| `uv run --locked pytest -q tests/test_h1_guard.py tests/test_h1_record.py tests/test_h1_integration.py tests/test_repository_checks.py --tb=short` | Exit 0, 183 passed in 45.84s. | `H1-r1-focused-confirmation.log` |
| `uv run --locked pytest -q tests/test_h1_record.py --tb=short` | Exit 0, 28 passed in 9.79s after atomic index publication change. | `H1-r1-record-confirmation.log` |
| `uv run --locked pytest -q tests/test_h1_integration.py tests/test_repository_checks.py --tb=short` | Exit 0, 5 passed in 1.20s after unfamiliar diagnostic assertion. | `H1-r1-integration-confirmation.log` |
| `uv run --locked pytest -q` (initial committed implementation `3f5452d`) | Exit 0, 1429 passed in 1002.74s (16:42). | `H1-r1-pytest-full.log` |
| `uv run --locked pytest -q` (final committed implementation `06118a9`) | Exit 0, 1432 passed in 986.09s (16:26). | `H1-r1-pytest-final.log` |
| Focused command above, after all boundary/transition fixes | Exit 0, 186 passed in 40.49s. | `H1-r1-focused-release.log` |
| `uv run --locked python tools/check_test_integrity.py --base 4403f6c` | Exit 1; actual pending protected and existing-preflight-test edits refused. | `H1-r1-guard.log` |
| `uv run --locked python tools/check.py --static --base 4403f6c` | Exit 1; same guard-first refusal before later shared stages. | `H1-r1-static.log` |
| `SMI_CHECK_BASE=4403f6cf6310de88da5a727e5bdeee3afec0cfc2 python3 .scratch/pilot-roadmap/tools/check_record.py --label H1-r1` | Exit 1, actual guard refusal; no test stage started. Recorded SHA f74b1ad9de93; 0.9s. | `H1-r1-interim.log`; official artifacts below. |
| `git diff --check 4403f6c..HEAD -- .github .gitignore docs tests tools` | Exit 0 for all source/config/product documentation changes. | `H1-r1-source-diff-check.log` |

Earlier development failures are retained: initial guard 3 failed/130 passed (path case and diagnostic fixture assumptions); initial combined focused run 1 failed/166 passed (missing generated-wrapper sys import); subsequent 169 passed; expanded focused run 2 failed/181 passed (filesystem normalization and split fixture); all corrected in the committed fixtures without weakening production behavior. `H1-r1-unit-initial.log` records 157 passed before later coverage additions. Two final boundary regressions failed before the fix (2 failed in 0.99s, `H1-r1-boundary-before.log`) and passed in the 185-test follow-up (`H1-r1-boundary-after.log`). The interim-history regression failed before its fix (1 failed in 1.53s, `H1-r1-history-before.log`) and passed in the final 186-test focused run. These logs are historical development evidence, not full green check records.

## Decisions and limits

- Model the Domain shaped `Trust`, `Blob`, `Inspection`, language `Syntax`, violation tuples and explicit framed stage/count states; absent, failed and invalid evidence stay distinct.
- Prove It Works shaped synthetic Git/approval fixtures, real controlled children, the actual collectable-failure integration, raw-byte evidence and the additional real full pytest run. Fix Root Causes shaped the wrapper/import and filesystem-fixture corrections. Test Behavior, Not Implementation shaped observable status/count/log/launch assertions. The TDD skill supplied failing-before/passing-after checks for the two boundary repairs and interim-history transition. These are the applied poteto principles whose leaf instructions were read in this session.
- The throughput constraint is the serial real full suite; product/check inputs were frozen at `3f5452d` for the first full run and `06118a9` for the final full run. The required separate final recorder runs afterward. No helpers were started because this dispatch requires self-only work.
- Trust is human-provisioned local operational authority, not same-UID OS isolation. No real trust context was provisioned or modified. All grants/revocations in unit evidence belong to temporary synthetic repositories.
- Known interim-v1 rows remain historical byte prefixes and cannot qualify for schema-1 reuse. The matching legacy latest pointer must agree with its historical row before a fresh repository-recorder attempt is eligible; unrecognized/inconsistent history still refuses.
- Static inspection uses Python AST/tokenize and Acorn 8.15.0 ECMAScript 2022. Unsupported syntax fails closed; arbitrary runtime/eval binding equivalence and general DLP are outside H1. Existing children must emit sanitized output.
- The repository recorder is implemented/tested, but the real H1 bootstrap record must be written by the explicitly requested interim scratch recorder. Its older count/schema format is historical and is not represented as new-recorder evidence.
- A protected refusal is not a successful full shared record. Human sign-off must bind this ticket's exact baseline/paths/whole-file bytes/modes/rules through the fixed context, then a real full recorded check must pass before H1 can close. This implementation run neither bypasses that guard nor claims that approval.

## Actual whole-ticket refusal

The standalone and static shared commands both resolved base `4403f6cf6310de88da5a727e5bdeee3afec0cfc2` and exited 1. Diagnostic counts: ASSERTION_CHANGE=4, PROTECTED_CHANGE=19, TEST_CHANGE=1. The preflight-test seam retains its four observable requirements, while its changed parsed assertion expressions and test/import structure still require exact human coverage (ASSERTION_CHANGE and TEST_CHANGE); the plan does not grant that coverage. The protected scripts/configuration likewise require PROTECTED_CHANGE coverage. No bypass or substitute comparison window was used.

The final pytest run executed committed inputs `06118a9` without tracked changes. The implementation diff stat is [retained separately](H1-r1-implementation-diff-stat.txt).

## Dispatched interim record

- Script-written record: [f74b1ad9de93.json](../harness/check-records/f74b1ad9de93.json).
- Executed committed SHA: `f74b1ad9de93b3c7718e1d2e7a64e0029aba07a2`; child exit **1**, duration **0.9s**, `head_still_matches: true`, `maxfail_1: false`.
- Immutable script log: [f74b1ad9de93-20261116T031742Z.log](../harness/check-records/f74b1ad9de93-20261116T031742Z.log); its exact bytes match recorded SHA-256 `f1460c34ccaabc519398e2abf5a654a9582f276bb8fa8c85445e611479cdc1a1`. The final index entry equals the script's JSON. Artifacts were committed as generated, without manual edits.
- Whole-ticket baseline is `4403f6cf6310de88da5a727e5bdeee3afec0cfc2`, verified in the actual child log and selected via the one explicit public-SHA environment assignment. No environment values were dumped.
- Interim counters are `python: {}`, `node: {}` because the guard stopped the shared check. They are the interim schema's absence of runner counts, not zero passed tests or a new schema-1 success. The separate final pytest and Node results above are independent verification, not substituted check-record evidence.
- The final report/record follow-up changes only scratch evidence. Product/check inputs remain byte-identical to the final full-tested implementation at `06118a9`. H1 still requires actual human exact approval and a subsequent valid green full record before closure.

The broad historical `git diff --cached --check` returned 2 before the evidence commit because pytest's original failing-output blank line has trailing whitespace in H1-r1-focused-initial.log. Raw execution evidence was retained unchanged; the explicit source/config/docs diff check above returns 0.
