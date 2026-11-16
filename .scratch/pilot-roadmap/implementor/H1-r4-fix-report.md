# H1 correction round 4 report

Correct the six accepted H1 round-4 findings, retain every earlier accepted reproduction/control, and preserve the binding limits on overload classification, markers, defaults, approval, and excluded mechanisms.

All six accepted findings have response **fixed** within the binding decisions. C2/C3 share one production fix. C4 has response **intentional / out of scope** and C6 has response **intentional**. This task grants no human protected-change approval and does not close H1.

## Inputs and decisions

Entry HEAD was `b2f4b3acd7558ea5806bf93153c308a3528aa69a`; the branch remains integration/pilot-roadmap. Coordinator-owned dispatch/decision metadata also appears in the shared history. No push, helper worker, credential-file read, environment-value output, or real trust-store write was performed. The whole-H1 comparison base remains `4403f6cf6310de88da5a727e5bdeee3afec0cfc2` for the actual guard, exported-environment Python checks, and dispatched recorder.

The first worker commit `f6d3b02` merges the accepted Product decisions, clauses 1/5/6, AC3/R64 and AC5/Q15 text, R32/R60/R81 clarifications, and R104–R107. No exception-target detector was added and layered approvals were not changed.

C1 exposed an ambiguity between ordinary title expressions and round-3 unknown position-zero options. Question `msg_866b9487cd19` was routed to the Answerer. The coordinator's initial reply `msg_332caa756601` authorized the other fixes while holding C1. The binding [C1 decision](../answers/H1-r4-C1-decision.md), delivered in `msg_2ff4844a4385` and committed by the coordinator at `b924582`, selects option A. It scopes the broad candidate claim to finite known titles/callbacks and retains unresolved-position-zero refusal. Worker commit `b1f19b1` merges that N4 text and R108/R109, extending retained coverage through R109 before implementation. C1 was implemented last. No earlier unknown-options test was weakened.

Final source, tests, configuration, roadmap output, and durable documentation are committed at `0b1cad332d1c1b95eb88f4e03907a478756bb807`. The full Python run uses that source. Later commits contain only scratch evidence and script-written artifacts.

## Per-finding evidence

Every accepted finding has committed failing evidence before the production fix. Shared C2/C3 regressions precede their single shared change. Test commits include follow-ups for valid import fixtures, changed scope controls, and the bounded C1 categories.

| Finding | Response | Test commits | Fix commit | Actual before | Actual after, including earlier H1 suites |
| --- | --- | --- | --- | --- | --- |
| C2 | fixed | `1887b1d52aa5227ca748be33e5271858da622ce9`, `9d27c75c6e33f6353c82ae58916c7f921e4be9c3` | `8e6f59272d647ddb9fddb755382d8daf41086b00` | [36 failed, 8 passed in 11.69s](H1-r4-fix-C2-validated-before.log) | [698 passed in 200.60s (0:03:20)](H1-r4-fix-C2-C3-after.log) |
| C3 | fixed | `e7fb1979f3ea1c08bf87cd1fc5d8a0019500205f`, `9d27c75c6e33f6353c82ae58916c7f921e4be9c3` | `8e6f59272d647ddb9fddb755382d8daf41086b00` | [54 failed, 12 passed in 20.61s](H1-r4-fix-C3-validated-before.log) | [698 passed in 200.60s (0:03:20)](H1-r4-fix-C2-C3-after.log) |
| C5 | fixed | `d12d857eecec9672fc356ec443b60f097b74a5d4` | `49142882db1991fedb8f739d54404fe6d900a31c` | [10 failed, 3 passed, 117 deselected in 3.83s](H1-r4-fix-C5-before.log) | [606 passed in 171.45s (0:02:51)](H1-r4-fix-C5-after.log) |
| C7 | fixed | `1bc9c2b682ea8bac476d8b86e5f651d68c1a40bb`, `162f118a26852b721b4af77ef74f0e3158a178b3` | `c2029a8b65467fef5dd31af6084fe548cf631002` | [7 failed, 7 passed, 201 deselected in 2.25s](H1-r4-fix-C7-expanded-before.log) | [601 passed in 155.17s (0:02:35)](H1-r4-fix-C7-after.log) |
| C8 | fixed | `3f32a24fffab28d50b89e6a5aee666761b1bd7c4` | `1d8e1aae8f88779707a75e1b290427f739df19d3` | [2 failed, 143 deselected in 0.07s](H1-r4-fix-C8-before.log) | [589 passed in 151.98s (0:02:31)](H1-r4-fix-C8-after.log) |
| C1 | fixed | `be76f8274f7d7e879bfc52319ba6ae4580f3414c`, `853e155fef2c9a0ae1d7c52a593a0e404f83b674`, `60381744b486d9933411d986878bf4be57de9718` | `0b1cad332d1c1b95eb88f4e03907a478756bb807` | [68 failed, 23 passed, 153 deselected in 20.78s](H1-r4-fix-C1-expanded-before.log) | [835 passed in 239.74s (0:03:59)](H1-r4-fix-C1-after.log) |

The original before logs remain retained. C1 initially recorded [48 failing ordinary-title cases](H1-r4-fix-C1-before.log), then the scoped expanded run above recorded 68 failed and 23 passed. Its named-function-expression/parameter shadowing follow-up recorded [4 failed in 1.00s](H1-r4-fix-C1-shadow-before.log), followed by [95 passed in the targeted set](H1-r4-fix-C1-target-final.log). C7 initially recorded [6 failed](H1-r4-fix-C7-before.log); the expanded before log adds the module lambda-body control.

### Intermediate failures and corrections

The first C2/C3 combined run recorded [10 failed, 688 passed](H1-r4-fix-C2-C3-fixture-intermediate.log). A new ESM control used object-destructuring colon syntax instead of import-as syntax. The production predicate remained uncommitted. The fixture was corrected without relaxing expectations, the original predicate was restored, and the corrected regressions were rerun failing. The validated-before logs in the table are the authoritative before evidence. Commit `9d27c75` preserves that fixture correction before the production fix. The final combined run passes 698 tests.

C1's first combined run recorded [7 failed, 828 passed](H1-r4-fix-C1-modifier-intermediate.log). Existing controls exposed that the new canonicalizer stripped test before skip/todo/only, losing those known modifier calls. The production change remained uncommitted. Normalization now strips only a callable namespace prefix before a known definition name and retains modifiers on the test root. [The affected 31 controls pass](H1-r4-fix-C1-modifier-target.log), and the complete focused rerun passes 835. No assertion or earlier test expectation was weakened. Raw intermediate logs remain unedited.

## What changed and what stayed decided

- C2/C3 use one exact suite identity for both ordered-unit collection and executable-site traversal. Default/named-test imports, CommonJS default/destructured/alias forms, and named/namespace controls recognize describe/context consistently. No suffix regex was restored. Independent inner additions remain clean; whole-region suppression still requires SUPPRESSION_ADDED approval; collection callbacks containing listed exits refuse TEST_CHANGE. Ordinary test-body exit remains outside the new collection-site requirement.
- C5 makes Python's leading/trailing marker boundaries use explicit ASCII word characters while preserving the existing Unicode spacing behavior. Exact lowercase colon-bearing markers match after CJK/non-ASCII prose. Node's corresponding controls remain covered. One literal-member helper handles ordinary strings/numbers and valid cooked zero-substitution template strings for the already-listed operations and static destructuring. The underlying AST comparison remains exact. No Unicode normalization, template substitution evaluation, concatenated-member folding, coverage.py dependency, uppercase-marker vocabulary, or colon-less-marker vocabulary is added.
- C7 inspects explicit calls in def/lambda positional and keyword-only defaults at any nesting level. Lambda defaults are visited once, and bodies are skipped as ordinary function-body code. Bare decorator/metaclass references remain outside required implicit-call inference; explicit-call forms remain guarded. No new termination API or helper-call analysis is added.
- C8 changes only the two current-behavior statements in source/gap-analysis.md.tmpl and regenerates gap-analysis.md with the existing writer. Both now state --maxfail=0 and --continue-on-collection-errors. The inherited first-failure run, 51/1 counts, freshness-history explanation, and S01 scope remain unchanged. Regeneration changed only those two files.
- C1 resolves exact test-definition identities before classifying overloads, so mock APIs do not acquire definition-options violations. One predicate remains shared by all suite consumers. Known titles are string literals, untagged templates, + expressions with a known-title operand, unchanged lexical const titles/const aliases, and the specified direct literal-string-array iteration variables. Known callback references require an unchanged same-file function declaration or const function expression. Binding facts are scope-aware, cycle-checked, cached, and invalidated by writes/redefinitions. Generated iteration facts belong to their parameter binding, including a parameter shadowing the named function-expression binding. These are syntax categories, not computed title values or inferred runtime API identity.

C1 keeps unresolved identifiers, members, calls, numeric literals, tagged templates, and the other excluded expression forms as options candidates. Unknown argument-1 options and true/spread options remain refused. Explicit false options remain clean. No array-variable tracing, destructured-record title inference, member-value inference, helper-return inference, or general type analysis is introduced. Interpolated title templates do not expand computed-member resolution, which remains limited to zero substitutions.

C4 response is **intentional / out of scope**. The narrow exception-target and independent broad-handler controls cover R104 without adding target-binding detection. C6 response is **intentional**. The three R106 cases preserve layered TEST_CHANGE plus assertion/exception/parameter diagnostics and require exact approval for every emitted rule. Their [already-passing policy run](H1-r4-fix-C4-C6-intended.log) reports 7 passed in 3.28s. Earlier rejected/intended/out-of-scope findings retain their decisions.

## Required checks before each fix commit

Each command below exports `SMI_CHECK_BASE=4403f6cf6310de88da5a727e5bdeee3afec0cfc2`, uses `uv run --locked pytest -q`, and ends with `--tb=short`. The earlier suite prefix is exactly:

```text
tests/test_h1_guard.py tests/test_h1_record.py tests/test_h1_integration.py tests/test_h1_corrections.py tests/test_h1_round2.py tests/test_h1_round3.py tests/test_repository_checks.py
```

These seven files contain 587 retained tests. The following selections append to that prefix; all ran to completion and passed before their fix commit. C2/C3 are one atomic shared fix with two separate accepted regressions.

| Fix | Additional selection | Result | Log |
| --- | --- | --- | --- |
| C2/C3 | `tests/test_h1_round4.py::test_supported_node_suite_import_forms_allow_inner_additions tests/test_h1_round4.py::test_supported_suite_callbacks_reject_collection_termination tests/test_h1_round4.py::test_C3_ordinary_test_body_exit_remains_outside_collection_sites` | Exit 0, 698 passed in 200.60s. | [C2/C3](H1-r4-fix-C2-C3-after.log) |
| C5 | `tests/test_h1_round4.py::test_suppression_marker_embedded_after_cjk_comment_text tests/test_h1_round4.py::test_no_substitution_template_members_keep_existing_rules tests/test_h1_round4.py::test_C5_marker_vocabulary_controls tests/test_h1_round4.py::test_C5_quoted_and_substituted_member_controls` | Exit 0, 606 passed in 171.45s. | [C5](H1-r4-fix-C5-after.log) |
| C7 | `tests/test_h1_round4.py::test_nested_lambda_default_termination_requires_approval tests/test_h1_round4.py::test_C7_explicit_default_and_implicit_dispatch_boundaries` | Exit 0, 601 passed in 155.17s. | [C7](H1-r4-fix-C7-after.log) |
| C8 | `tests/test_h1_round4.py::test_roadmap_current_check_description_matches_full_run` | Exit 0, 589 passed in 151.98s. | [C8](H1-r4-fix-C8-after.log) |
| C1 | `tests/test_h1_round4.py` | Exit 0, 835 passed in 239.74s. | [C1 and complete focused set](H1-r4-fix-C1-after.log) |

The initial before commands are retained as the first line of each original before log. The validated C2/C3 runs select their respective named function. C1's expanded selection is `tests/test_h1_round4.py -k 'C1 or node_template'`; the shadow run selects its named function. C7's expanded selection is `tests/test_h1_round4.py -k 'nested_lambda or C7_explicit'`. Each uses the same uv/pytest invocation and --tb=short.

The [R01 through R109 test map](H1-r4-fix-row-map.md) retains earlier rows and adds the scoped/intended/new overload rows. An AST/name check verified all 109 row numbers and every named test function. New reproductions and controls live in tests/test_h1_round4.py. Earlier tests were not changed.

## Combined verification

All checks ran sequentially. Only this worker ran database tests. Isolated concurrency tests retain their controlled children. Focused/full Python checks export the same public host baseline so nested synthetic-repository isolation remains exercised.

| Command | Actual result | Log |
| --- | --- | --- |
| `uv run --locked ruff check src tests tools` | Exit 0, all checks passed. | [lint](H1-r4-fix-lint.log) |
| `uv run --locked python tools/check_docs.py` | Exit 0, documentation links, ERD coverage, and instruction symlinks passed. | [docs](H1-r4-fix-docs.log) |
| `python3 implementation-roadmap/source/write_sequence.py` | Exit 0, only the template/rendered gap-analysis statements differ. | [generation](H1-r4-fix-roadmap-generation.log) |
| `node tools/check_client.mjs` | Exit 0, 51 EN/KO keys and 54 references. | [catalog](H1-r4-fix-client-catalog.log) |
| `node --test tests/client/*.test.mjs` | Exit 0, 49 passed, 0 failed or cancelled. | [Node](H1-r4-fix-node.log) |
| `git diff --check b2f4b3a..HEAD -- tools tests docs implementation-roadmap README.md .github` | Exit 0. Raw pytest failure output remains unedited. | [source diff check](H1-r4-fix-source-diff-check.log) |
| `uv run --locked python tools/check_test_integrity.py --base 4403f6cf6310de88da5a727e5bdeee3afec0cfc2` | Exit 1, exactly 22 PROTECTED_CHANGE, 4 TEST_CHANGE, 4 ASSERTION_CHANGE. | [actual guard](H1-r4-fix-guard.log) |
| `SMI_CHECK_BASE=4403f6cf6310de88da5a727e5bdeee3afec0cfc2 uv run --locked pytest -q` | Exit 0, 2081 passed in 1195.40s, with command_exit=0 retained. | [full Python suite](H1-r4-fix-pytest-full.log) |

Source, configuration, tests, roadmap output, and durable documentation remained unchanged during the complete Python run. No narrower comparison or approval bypass is used.

## Known non-protected diagnostics

The eight non-protected diagnostics remain in tests/test_repository_checks.py against the whole-H1 baseline. TEST_CHANGE at base lines 4, 5, and 6 identifies removed imports; line 13 identifies the deterministic preflight test adaptation. ASSERTION_CHANGE at base lines 20–23 identifies its four adapted assertions. Exit 1, one sanitized PostgreSQL message, no traceback, and no password remain asserted. Round 2 judged that change not weakening; this task does not edit the file. That judgment grants no exact human coverage, so these diagnostics remain refused. No other non-protected rule or path appears.

## Limitations and completion

Dynamic/implicit mechanisms excluded by the binding decisions remain excluded. Exception-handler target rebinding can undermine tests without a new additive-binding diagnostic; R104 records that limitation, not a safety claim. Unknown overload expressions remain conservatively refused, including possible runtime string-valued members/calls. Bare decorator/metaclass dispatch is not inferred. Unsupported grammar still fails INPUT_INVALID.

No live GitHub Actions or remote-provider execution was performed. The existing CI timeout is 20 minutes. This local Python run alone took 19m 55s, leaving little margin for the remaining job work; live-runner timing remains unverified. No signing, general DLP, H2 isolation, or application-interface change is added. Human exact protected-change sign-off and a valid green recorded full shared check remain separate H1 completion requirements.

Model the Domain shaped exact definition identities and separate finite overload facts. Attack the Premise shaped resolving the title/options ambiguity through the binding decision rather than treating all unknown expressions as titles. Test Behavior, Not Implementation shaped exit/rule assertions, exact approval controls, and collection-site versus ordinary-body controls. Prove It Works shaped the required earlier-regression runs before each fix and the complete sequential checks.

## Script-written interim result

The dispatched command was `SMI_CHECK_BASE=4403f6cf6310de88da5a727e5bdeee3afec0cfc2 python3 .scratch/pilot-roadmap/tools/check_record.py --label H1-r4-fix`. It completed with exit **1** in **1.3s** at committed executed SHA `58abf7e77ee9328341ddbd088bf723c4a8310b3e`.

- Script-written record is [58abf7e77ee9.json](../harness/check-records/58abf7e77ee9.json).
- Raw log is [58abf7e77ee9-20261116T124013Z.log](../harness/check-records/58abf7e77ee9-20261116T124013Z.log). Its verified SHA-256 is `28eaed7c2b1afedef49c0895184321206ba707248446ad547f05283dab37dfd4`.
- The [interim capture](H1-r4-fix-interim.log) and [artifact validation](H1-r4-fix-record-validation.log) retain the actual result and checked values.
- `head_still_matches` is true and `maxfail_1` is false. The raw-log hash, check-script hash, resolved whole-H1 baseline, and final index entry match the script JSON.
- The guard emits exactly 22 PROTECTED_CHANGE, 4 TEST_CHANGE, and 4 ASSERTION_CHANGE. The eight known non-protected diagnostics are explained above.
- The shared command stops before lint, documentation, Node, database, and Python. Empty interim Python/Node count objects mean those stages were not run, not zero passing tests or green schema-1 evidence. The separate 835-test focused and 2081-test full logs remain the actual standalone test evidence.
- Evidence commit `58abf7e77ee9328341ddbd088bf723c4a8310b3e` preceded recording. The quota-reset follow-up confirmed the record had already finished. No test or recorder was rerun after the reset because source, tests, configuration, roadmap output, and durable documentation remain byte-identical to full-tested `0b1cad332d1c1b95eb88f4e03907a478756bb807`.
- Commit `ac0d97d` retains the four generated record/capture/index files exactly as requested. The final report follow-up changes only worker scratch evidence. The primary JSON, raw log, and appended index entry were not manually edited.

The shared correction range begins after `b2f4b3acd7558ea5806bf93153c308a3528aa69a` and ends at the final HEAD supplied in worker_done. It includes coordinator-authored routing/decision/state metadata as well as worker commits; the worker's file list excludes coordinator-owned files. The production correction ends at `0b1cad332d1c1b95eb88f4e03907a478756bb807`.

No narrower comparison, trust bypass, real trust-store write, or fabricated success record was used. Human exact protected-change approval and a subsequent valid green full recorded shared check remain required to close H1.

## Commit trail

The shared history includes coordinator-authored routing/decision/state metadata, distinguished by its subjects below. Worker commits stage only explicit owned paths.

```text
0b1cad332d1c1b95eb88f4e03907a478756bb807	fix(H1): C1 classify only finite known title and callback overloads
60381744b486d9933411d986878bf4be57de9718	test(H1): failing regression for C1
853e155fef2c9a0ae1d7c52a593a0e404f83b674	test(H1): failing regression for C1
1d8e1aae8f88779707a75e1b290427f739df19d3	fix(H1): C8 align generated roadmap with complete pytest policy
fdf8656659a17e5225a61d091c438b65a76b2de7	test(H1): retain R104 scope and R106 layered-rule policy
c2029a8b65467fef5dd31af6084fe548cf631002	fix(H1): C7 inspect explicit lambda defaults without executing bodies
162f118a26852b721b4af77ef74f0e3158a178b3	test(H1): failing regression for C7
49142882db1991fedb8f739d54404fe6d900a31c	fix(H1): C5 retain embedded markers and literal template members
8e6f59272d647ddb9fddb755382d8daf41086b00	fix(H1): C2 and C3 share supported exact suite identities
9d27c75c6e33f6353c82ae58916c7f921e4be9c3	test(H1): failing regression for C2
be76f8274f7d7e879bfc52319ba6ae4580f3414c	test(H1): failing regression for C1
3f32a24fffab28d50b89e6a5aee666761b1bd7c4	test(H1): failing regression for C8
1bc9c2b682ea8bac476d8b86e5f651d68c1a40bb	test(H1): failing regression for C7
d12d857eecec9672fc356ec443b60f097b74a5d4	test(H1): failing regression for C5
e7fb1979f3ea1c08bf87cd1fc5d8a0019500205f	test(H1): failing regression for C3
1887b1d52aa5227ca748be33e5271858da622ce9	test(H1): failing regression for C2
b1f19b17f710e11ba5878fa35a9b3abc95ff98f3	chore(scratch): pin H1 finite Node overload boundary through R109
d55ee3c77b1e5a3461c974b060eeff03aa056eb5	chore(scratch): log H1 r4 C1 decision delivery
b9245823a9612f3b17614ac7a58077b9fb752a5b	chore(scratch): H1 r4 C1 overload decision (Answerer)
f32c9b8e51a8a5097ba99266d59d24a51339f1ea	chore(scratch): log H1 r4 C1 question routing
c4148c6d104451c7acbde8929a90f92e4da68ac5	chore(scratch): route H1 r4 C1 question to the Answerer
f6d3b02f5b7dbe397af0ba07751d399daa249a75	chore(scratch): merge H1 round 4 scope and layered-rule decisions
78ee59e72e95769a4412761a8b5c93256459fecb	chore(scratch): log H1 r4 decisions and correction dispatch
```
