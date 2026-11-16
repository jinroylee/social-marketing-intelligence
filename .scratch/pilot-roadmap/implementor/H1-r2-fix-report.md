# H1 correction round 2 report

Correct the seven accepted H1 findings within the binding closed static-evasion scope, while preserving human approval and complete recorded evidence.

All seven accepted findings have response **fixed**. C5 and C10 were rejected. C8, C9, and C12 retain their intended behavior. This correction does not grant human protected-change approval or close H1.

## Scope and commit order

The entry HEAD was `a7723f0`. The branch remains `integration/pilot-roadmap`. The whole-H1 comparison base remains `4403f6cf6310de88da5a727e5bdeee3afec0cfc2` throughout actual guard and record invocations. No push, helper agent, real trust-store write, or credential-file read was performed.

The first worker contract commit `e9c4b5772b1600eb32cacd39a7c5887c648c2a26` merges the equivalent-import exception, six closed-scope clauses, and R97 through R101 before correction code. Coordinator-owned start metadata is in `f8fefb6`; it was not authored by this worker.

Final source, tests, and durable documentation are committed at `a7a2bcd9c5babf59a5933460002d7c9a77afe211`. Later commits contain only this report, neutral summary, logs, row map, and script-written record artifacts.

## Per-finding dispositions

Every accepted finding has a committed failing regression before its fix. Raw logs retain actual pytest output. Passing logs include related controls and may select more tests than the corresponding failing run.

| Finding | Response | Test commit | Fix commit | Failing output | Passing output |
| --- | --- | --- | --- | --- | --- |
| C2 | fixed | `4636b08133bfa4a8b7cd76e11eb3aebbd1c32960` | `4e53a7ea2aca9a69adcdec18ee7588c891afa7ce` | [21 failed, 3 passed in 5.12s](H1-r2-fix-C2-before.log) | [56 passed in 23.86s](H1-r2-fix-C2-after.log) |
| C3 | fixed | `552aff3492436e3355d94c9f32ec5e0a29739f1d` | `395818acedbea6488afb8acdb9aadde139a5ff19` | [3 failed, 2 passed in 1.14s](H1-r2-fix-C3-before.log) | [27 passed in 10.57s](H1-r2-fix-C3-after.log) |
| C1 | fixed | `5736bc3f41891290853070fb572273d3b1cf1262` | `3f477da6d02a0c4f70762c40ff9a2ef9ee51ffb6` | [16 failed, 1 passed in 3.10s](H1-r2-fix-C1-before.log) | [36 passed in 11.17s](H1-r2-fix-C1-after.log) |
| C4 | fixed | `00259ca3b455cdc16314fea5868db689ccc5e413` | `4ff70d1a26c4566b55387047ad77c319357405bb` | [18 failed, 4 passed in 4.74s](H1-r2-fix-C4-before.log) | [49 passed in 15.79s](H1-r2-fix-C4-after.log) |
| C6 | fixed | `1c78a50084f60f18dc53406e1fa812c175d9e83d` | `e048eff437b3ecbb8b3681b3c01e9f550a6f1347` | [4 failed, 5 passed in 1.67s](H1-r2-fix-C6-before.log) | [15 passed in 2.64s](H1-r2-fix-C6-after.log) |
| C7 | fixed | `9d8ab9b4ee7339a1fb03af8de392af74b92b5230` | `4625c76606e15f987640e72c6f047dd6e93c0db8` | [7 failed, 5 passed in 2.63s](H1-r2-fix-C7-before.log) | [286 passed in 59.16s](H1-r2-fix-C7-after.log) |
| C11 | fixed | `f1508e210e0e1efff1e251a99ade0ca37afdab87` | `a6c356b92ad6dc47ce883f26417686ac773e27e8` | [2 failed, 10 passed in 3.29s](H1-r2-fix-C11-before.log) | [12 passed in 3.24s](H1-r2-fix-C11-after.log) |

C4 has an additional failing-regression commit `ce70e210a826c2170316e38637dd0f05b8a94aa9` before the same fix. [The nested definition-site log](H1-r2-fix-C4-nested-before.log) records 4 failed and 1 passed in 1.45s. The C4 passing log covers those cases.

C7 has a local-namespace follow-up. Test commit `f02097d7fb5d1f924ec869ae47c9de604126d3d8` records [3 failed in 1.05s](H1-r2-fix-C7-local-before.log). Fix commit `a7a2bcd9c5babf59a5933460002d7c9a77afe211` records [36 passed in 24.57s](H1-r2-fix-C7-local-after.log), including suppression and mutation controls. Local namespaces named pytest or unittest no longer become framework objects solely through their lexical path.

The first C7 combined run found an export-fixture failure because its new helper files were not yet staged for that fixture's tracked-file copy. [The unedited intermediate log](H1-r2-fix-C7-intermediate.log) records 1 failed and 285 passed. Staging the helpers produced the passing 286-test log. No assertion or fixture expectation was weakened.

## Behavior and controls

- C2 refuses the enumerated Python literal setattr, delattr, vars, __dict__, recognized sys.modules entries, known test-module reloads, and explicit global or nonlocal baseline writes. Node computed writes, destructuring, Object.defineProperty, Object.defineProperties, Reflect.set, and Reflect.defineProperty refuse recognized owners. Added function bodies are inspected for these API mutations. Unrelated owners, independent locals, direct-write controls, and synthetic exact approvals remain covered.
- C3 refuses plain, annotated, and tuple module `__test__` writes that disable baseline collection. Unchanged class collection controls, new ordinary constants, independent tests, and exact approvals retain their results.
- C1 recognizes the listed public unittest skip APIs, unittest.case.TestCase, IsolatedAsyncioTestCase, same-file subclasses and mixins, _pytest.outcomes forms, Node computed or destructured skip APIs, and destructured subtest contexts. Quoted text, ordinary tests, literal skip:false, exact approval, and whole-region association retain their controls.
- C4 inspects the listed Python defaults, annotations, decorators, class bases, metaclass expressions, and os exec APIs. Node parameter defaults, class fields, static blocks, process.reallyExit, literal computed calls, and static destructured aliases are covered. Nested listed definition sites are conservative. Ordinary function-body termination remains outside the added requirement. An isolated subprocess demonstrates the failing pytest baseline and the zero-output successful exit caused by a synthetic default os._exit payload. The inspector never runs that payload.
- C6 compares canonical import targets for independently introduced names. Duplicate equivalent pytest imports, unittest followed by unittest.mock, and conditional equivalent imports pass. Different targets, None or no-op replacements, duplicate tests, and extra baseline bindings refuse.
- C7 separates Python comprehension variables and JavaScript lexical locals from enclosing bindings. Module for or with targets, generator walrus writes to enclosing bindings, existing parametrization edits, and outer JavaScript writes retain their refusals. Python and JavaScript name-resolution helpers hold lexical ownership separately from recognized API identity.
- C11 encodes non-finite JavaScript numbers before JSON serialization. Null and infinite literals no longer collide. Negative, finite, BigInt, strings, regex, signed zero, and equivalent-format controls remain under the existing grammar and comparison policy.

The [R01 through R101 ordinary-test map](H1-r2-fix-row-map.md) retains the earlier rows and adds R97 through R101. A Python AST check verified all 101 row numbers and every referenced function name. The tests use synthetic repositories and synthetic trust contexts rather than the real trust store.

## New rows and intended behavior

R97 is covered by the C6 tests. R98 retains refusal of a new __main__ conditional exit and a literal write through a baseline imported os owner. The same ordinary os.environ write in a new file has no baseline-mutation violation.

R99 covers branch creation, tag creation, and default-branch first push at root and descendant commits. The actual CLI returns 2 with a distinct-fork comparison error when no intended window exists. A valid distinct fork is selected. No vacuous or invented comparison is substituted. The original CI selection module is unchanged this round.

R100 preserves invalid-attempt recovery. A source-change or launch-failure invalid attempt blocks default reuse with exit 2, launches zero new children, and retains its immutable files. Explicit --rerun appends a new valid attempt. The next default reuses that valid attempt. The only recorder CLI change adds the binding row's --rerun guidance to the existing RECORD_INVALID error. Record reuse and execution logic are unchanged.

Commits `9dcd43a`, `fc26fbf`, and `8654ff1` add these row controls and operational guidance. [The initial operational log](H1-r2-fix-operations-before.log) records 2 failed and 5 passed because the CLI lacked that guidance. [The passing run](H1-r2-fix-operations-after.log) records 7 passed in 6.89s. [The expanded final operational run](H1-r2-fix-operations-final.log) records 11 passed in 8.30s.

C8, C9, and C12 therefore have response **intentional**. Their runtime policy was not reversed. C5 and C10 received no corrective behavior change.

## Reproduction entry points

Run a named test as `uv run --locked pytest -q tests/test_h1_round2.py::<name> --tb=short`. These committed entry points reproduce the accepted inputs and controls. The linked before and after logs retain the runs made during correction.

| Finding | Entry points in tests/test_h1_round2.py |
| --- | --- |
| C2 | test_literal_api_member_replacement_cannot_hide_failures; test_C2_node_literal_replacement_forms; test_C2_explicit_global_and_nonlocal_baseline_writes; test_C2_unrelated_owners_and_local_bindings_are_clean; test_C2_alias_and_function_api_replacement; test_C2_assignment_aliases_and_baseline_owner_aliases |
| C3 | test_added_module_test_false_cannot_disable_baseline_collection; test_C3_existing_collection_controls_stay_unchanged |
| C1 | test_public_static_skip_spellings_require_approval; test_C1_static_skip_controls_remain_clean |
| C4 | test_definition_time_exit_cannot_turn_failing_pytest_green; test_C4_listed_node_definition_and_process_sites; test_C4_runtime_threat_is_isolated_and_function_bodies_stay_bounded; test_C4_listed_definition_sites_keep_their_conservative_bound |
| C6 | test_new_equivalent_api_imports_are_not_replacement; test_C6_actual_replacement_and_baseline_controls |
| C7 | test_independent_comprehension_and_lexical_loop_bindings_are_clean; test_C7_independent_node_block_locals_are_clean; test_C7_actual_outer_writes_and_parameter_changes_stay_guarded; test_C7_local_namespace_paths_are_not_framework_objects |
| C11 | test_node_infinite_numeric_literal_does_not_collide_with_null |

## Combined verification

Commands ran sequentially. The full Python suite uses no subset or early-stop argument. The public host baseline is exported so synthetic-repository isolation tests exercise the shared-check environment.

| Command | Actual result | Log |
| --- | --- | --- |
| `uv run --locked ruff check src tests tools` | Exit 0, all checks passed. | [lint](H1-r2-fix-lint.log) |
| `uv run --locked python tools/check_docs.py` | Exit 0, documentation links, physical ERD coverage, and instruction symlinks passed. | [docs](H1-r2-fix-docs.log) |
| `SMI_CHECK_BASE=4403f6cf6310de88da5a727e5bdeee3afec0cfc2 uv run --locked pytest -q tests/test_h1_guard.py tests/test_h1_record.py tests/test_h1_integration.py tests/test_h1_corrections.py tests/test_h1_round2.py tests/test_repository_checks.py --tb=short` | 434 passed in 174.17s. | [final focused](H1-r2-fix-focused-final.log) |
| Same focused selection before the final row and namespace controls | 426 passed in 159.45s. | [earlier focused](H1-r2-fix-focused.log) |
| `node tools/check_client.mjs` | Exit 0, 51 EN/KO keys and 54 references. | [catalog](H1-r2-fix-client-catalog.log) |
| `node --test tests/client/*.test.mjs` | Exit 0, 49 passed, 0 failed or cancelled. | [Node](H1-r2-fix-node.log) |
| `git diff --check a7723f0..HEAD -- tools tests docs README.md .github` | Exit 0. Raw pytest logs remain unedited. | [source diff check](H1-r2-fix-source-diff-check.log) |
| `uv run --locked python tools/check_test_integrity.py --base 4403f6cf6310de88da5a727e5bdeee3afec0cfc2` | Exit 1, 22 PROTECTED_CHANGE, 4 TEST_CHANGE, and 4 ASSERTION_CHANGE. | [actual guard](H1-r2-fix-guard.log) |
| `SMI_CHECK_BASE=4403f6cf6310de88da5a727e5bdeee3afec0cfc2 uv run --locked pytest -q` | Exit 0, 1680 passed in 1193.96s, with command_exit=0 captured. | [full Python suite](H1-r2-fix-pytest-full.log) |

The full run is against `a7a2bcd9c5babf59a5933460002d7c9a77afe211`. Source, configuration, and tests remained unchanged throughout that run.

## Known non-protected diagnostics

All eight non-protected diagnostics occur in tests/test_repository_checks.py against the whole-H1 baseline. TEST_CHANGE at base lines 4, 5, and 6 identifies the removed old imports. Line 13 identifies the adapted database preflight test. ASSERTION_CHANGE at base lines 20 through 23 identifies its four rewritten observable assertions. Exit 1, one sanitized PostgreSQL message, no traceback, and no password remain asserted through the binding deterministic failure seam. Round 2 judged these differences not weakening. That verdict grants no exact human approval, so the guard still refuses them. No other rule or path appears outside PROTECTED_CHANGE.

## Limits and remaining acceptance

The six closed scope clauses bound additive-code inspection. Dynamic evaluation, nonliteral dispatch, external inheritance, arbitrary runtime module resolution, interprocedural effects, and further crash or signal APIs remain excluded. Supported out-of-scope code is not proved safe. Unsupported source grammar still fails closed. Whole-region suppression policy and exact existing-code integrity rules remain binding.

No live GitHub Actions run or remote-provider execution was performed. The local full Python suite alone took 19m 53s. The existing CI limit is 20 minutes, so timing on a live runner remains a limitation. Synthetic CI events and local Git histories cover the named operational cases. This task supplies no human product-owner sign-off.

Model the Domain shaped lexical ownership and known API identity. Fix Root Causes shaped the failing-before and passing-after sequence. Test Behavior, Not Implementation shaped guard exits, diagnostics, exact approval controls, and child-count assertions. Prove It Works shaped the isolated runtime threat reproduction and complete checks.

## Script-written interim record

The dispatched command was `SMI_CHECK_BASE=4403f6cf6310de88da5a727e5bdeee3afec0cfc2 python3 .scratch/pilot-roadmap/tools/check_record.py --label H1-r2-fix`. It completed with exit **1** in **1.9s** at committed executed SHA `9fe171958d120d95ce3485610d0fcf59aa218df7`.

- Script-written record is [9fe171958d12.json](../harness/check-records/9fe171958d12.json).
- Raw script log is [9fe171958d12-20261116T080629Z.log](../harness/check-records/9fe171958d12-20261116T080629Z.log). Its verified SHA-256 is `28eaed7c2b1afedef49c0895184321206ba707248446ad547f05283dab37dfd4`.
- The [interim capture](H1-r2-fix-interim.log) and [artifact validation](H1-r2-fix-record-validation.log) retain the actual result and checked values.
- `head_still_matches` is true. `maxfail_1` is false. The log starts with the resolved whole-H1 baseline. Its hash, the tools/check.py hash, and the final index entry match the script-written JSON.
- The actual refusal is exactly 22 PROTECTED_CHANGE, 4 TEST_CHANGE, and 4 ASSERTION_CHANGE. The eight known non-protected diagnostics are explained above.
- The guard stops the shared command before lint, documentation, Node, database, and Python stages. Empty interim Python and Node count objects mean those stages were not run. They do not mean zero passing tests or a green schema-1 record.
- Evidence commit `9fe171958d120d95ce3485610d0fcf59aa218df7` preceded the recorded run. The final follow-up commits only script-generated artifacts and worker evidence. Source, configuration, tests, and durable documentation remain byte-identical to full-tested `a7a2bcd9c5babf59a5933460002d7c9a77afe211`.

The JSON, raw log, and appended index entry were not manually edited. No bypass, narrower baseline, or real trust-store write was used. Actual human exact approval and a subsequent valid green recorded full check remain required to close H1.

## Correction commit trail

```text
a7a2bcd9c5babf59a5933460002d7c9a77afe211	fix(H1): C7 distinguish lexical names from framework identities
f02097d7fb5d1f924ec869ae47c9de604126d3d8	test(H1): failing regression for C7
8654ff158e6184f4700e66f7cdbe7d8d69264f94	test(H1): retain intended creation-window refusal cases
fc26fbf368ec0b6a6f16ec714f7590ee84656da2	docs(H1): expose R100 explicit-rerun recovery guidance
9dcd43ad9ad7372638eb586f431ee52a5c361ed6	test(H1): pin intended R98-R100 behavior and rerun guidance
4ff70d1a26c4566b55387047ad77c319357405bb	fix(H1): C4 inspect only the listed termination and definition sites
ce70e210a826c2170316e38637dd0f05b8a94aa9	test(H1): failing regression for C4
4e53a7ea2aca9a69adcdec18ee7588c891afa7ce	fix(H1): C2 guard the closed literal mutation and baseline-write forms
3f477da6d02a0c4f70762c40ff9a2ef9ee51ffb6	fix(H1): C1 resolve the listed public static skip APIs and mixins
4625c76606e15f987640e72c6f047dd6e93c0db8	fix(H1): C7 separate comprehension and JavaScript lexical bindings
00259ca3b455cdc16314fea5868db689ccc5e413	test(H1): failing regression for C4
4636b08133bfa4a8b7cd76e11eb3aebbd1c32960	test(H1): failing regression for C2
5736bc3f41891290853070fb572273d3b1cf1262	test(H1): failing regression for C1
9d8ab9b4ee7339a1fb03af8de392af74b92b5230	test(H1): failing regression for C7
395818acedbea6488afb8acdb9aadde139a5ff19	fix(H1): C3 guard module collection-control writes
552aff3492436e3355d94c9f32ec5e0a29739f1d	test(H1): failing regression for C3
e048eff437b3ecbb8b3681b3c01e9f550a6f1347	fix(H1): C6 distinguish equivalent imports from API replacement
1c78a50084f60f18dc53406e1fa812c175d9e83d	test(H1): failing regression for C6
a6c356b92ad6dc47ce883f26417686ac773e27e8	fix(H1): C11 preserve non-finite numeric AST values
f1508e210e0e1efff1e251a99ade0ca37afdab87	test(H1): failing regression for C11
e9c4b5772b1600eb32cacd39a7c5887c648c2a26	chore(scratch): merge H1 closed static scope and rows R97-R101
f8fefb6eb897bbcf555c09cc396b79d42e740875	chore(scratch): start H1 correction round 2
```
