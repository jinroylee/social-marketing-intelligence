# H1 correction round 6 report

Correct the four accepted round-5 findings in the product-owner-authorized final H1 correction round, preserving every earlier reproduction, control, and closed-scope decision.

## Scope and authority

Entry HEAD was `ba973b784b84ae7354383c6126d9f597b2938cad` on integration/pilot-roadmap. The active task is task_faf02e2d3119 / ctx_76e33a5e4170. This extra correction round follows the explicit product-owner grant. The older NEEDS ATTENTION hold in the accepted file is superseded by that grant. No helper agents, pushes, credential-file reads, environment-value output, or real trust-store writes were used.

Contract-only commit `d75e50c` merges the binding C1-suite Product decision into N4 and closed-scope clause 2, adds R110, and extends AC12 through R110. Suite is a finite alias of describe. Earlier R108/R109 overload limits, lexical ownership bounds, hook/mock controls, and suppressed-region policy remain binding. No other API vocabulary, parser, dependency, reflection, dynamic analysis, approval authority, or application behavior is added.

## Evidence policy

Every accepted finding has its own committed failing regression before its production change. The four test commits precede all production fixes. Initial logs retain the original pytest failure output. The new C2 source-construction helper was renamed to avoid accidental pytest collection in the C4 test commit; its assertions and fixtures were not weakened. All generated repositories and approval contexts belong to test-owned temporary roots.

The whole-H1 comparison base is `4403f6cf6310de88da5a727e5bdeee3afec0cfc2`. Python checks export it through SMI_CHECK_BASE, and the actual guard/recorder use that same baseline. Expected human-approval refusal is not replaced with a narrow baseline or treated as green. All test commands run sequentially; no other agent runs database tests.

## Changes

C4 changes only available-byte pipe reads and immediate log/stdout flushing. Both live regressions emit short binary output without a newline, signal readiness externally, and remain alive until an explicit release. Assertions happen before release. Cleanup runs even on failed assertions. Completion checks compare exact bytes, hashes, frame offsets, terminal counts, and recorded status. Existing large-output and failed-child controls remain in the retained H1 suite.

C3 changes only the Client and API verification paragraph and its command sequence. It documents the locked tools-only parser dependency and the npm ci prerequisite. Node version, timeout, package-manager caching policy, and no-build/CDN/font statements retain their meaning. The regression uses the section plus tracked dependency/workflow declarations without exact prose equality.

C1 canonicalizes supported ES default spellings to test and suite to describe inside the existing lexical/API resolver. Known namespace/definition members use that same canonical identity. Unknown member chains, hooks, and mock APIs are not inferred as definitions. All existing suppression, title, callback-context, and suite consumers receive the same identity.

C2 registers exact cooked zero-substitution template strings in the existing scoped static-title domain alongside string literals. The underlying AST dumps still drive structural comparison. Interpolations, concatenations, title identifiers, generated values, and Unicode normalization are not added to duplicate-name evaluation.

## Coverage

The [R01–R110 map](H1-r6-fix-row-map.md) retains the prior R01–R109 map and adds the finite suite-alias coverage. New tests live in tests/test_h1_round6.py. The C1 matrix covers supported default/named-default, namespace/default-member, CJS/destructuring, local aliases, computed literal members, nested describe/it calls, suppression modifiers/options, callback contexts, duplicate title occurrences, independent suite additions, suppressed regions, and hook/mock/unknown-member controls. C2 covers test/it/describe/context/subtest duplicate occurrences, mixed string/template baselines, new files, distinct names, parent scoping, and exact Unicode spellings.

## Limitations

This correction does not authorize protected changes or close H1. Human exact approval and a subsequent valid green full recorded shared check remain separate completion requirements. Earlier rejected, intended, and out-of-scope mechanisms retain their decisions. The local suite is not a claim of live GitHub Actions or provider behavior.

Model the Domain shaped normalization at the existing API-reference owner. Laziness Protocol shaped the finite alias map and the two-reader streaming repair. Test Behavior, Not Implementation shaped assertions on guard results, exact approval controls, observable pre-exit output, and persisted artifacts. Prove It Works shaped actual failing regressions and complete sequential checks.

## Per-finding results

All four accepted findings have response **fixed**. No accepted finding was dismissed as wrong, intentional, or no effect. Every before run exited 1, and each after run exited 0. The original subprocess runner checked those exit codes before committing the corresponding test or allowing a fix commit. Later logs also retain command_exit explicitly.

| Finding | Response | Test commit | Fix commit | Failing output | Passing output before fix commit |
| --- | --- | --- | --- | --- | --- |
| C1 | fixed | `07077eeb09e7d2f492863c4662bfdd8e14d136d6` | `51848666834aff0abf9c615e6ddc73d3b8d1f7d8` | [91 failed, 24 passed in 29.07s](H1-r6-fix-C1-before.log) | [935 passed, 39 deselected in 294.35s; retained complement 18 passed in 7.81s](H1-r6-fix-C1-after.log) |
| C2 | fixed | `3f0bd21d0e1ee2275c7087423165624d310fd3d7` | `faa8d3415250ee18247c965863f92e99001cf3ba` | [15 failed, 122 deselected in 4.89s](H1-r6-fix-C2-before.log) | [974 passed in 341.76s](H1-r6-fix-C2-after.log) |
| C3 | fixed | `34cb44b85fa56b984158f5f726c2b0d33ef7c297` | `b6317b58136573bfb69f783a1ec91136cf7599ed` | [1 failed, 137 deselected in 0.07s](H1-r6-fix-C3-before.log) | [836 passed in 279.27s](H1-r6-fix-C3-after.log) |
| C4 | fixed | `caffb3b8a3294e94072a26b97653e988df19f51e` | `44baee8e9a1330e869168c67a136b98e9e889c6f` | [2 failed, 137 deselected in 20.88s](H1-r6-fix-C4-before.log) | [731 passed, 243 deselected in 254.37s; retained complement 106 passed in 26.80s](H1-r6-fix-C4-after.log) |

C4 and C1 initially used a selection filter that also omitted some earlier H1 cases. Their complementary retained-suite runs completed before the fix commits. C4 covers 729 retained tests plus two live regressions, then the remaining 106 retained cases. C1 covers 817 retained tests plus 118 new cases, then the remaining 18 retained cases. Thus all 835 earlier H1 cases ran before each fix commit. C3 runs all 835 plus its documentation regression. C2 runs all 835 plus every one of the 139 new round-6 cases. No earlier assertion or expectation was changed.

The complements are [C4 retained](H1-r6-fix-C4-retained.log) and [C1 retained](H1-r6-fix-C1-retained.log). Each after/complement run was followed sequentially by the Node command, which passed all 49 tests with no failures or cancellations. [C4 final Node](H1-r6-fix-C4-node-final.log), [C3 Node](H1-r6-fix-C3-node.log), [C1 final Node](H1-r6-fix-C1-node-final.log), and [C2 Node](H1-r6-fix-C2-node.log) retain these results. The earlier C1/C4 Node outputs are retained too.

### Exact commands and selections

All Python test commands below use `SMI_CHECK_BASE=4403f6cf6310de88da5a727e5bdeee3afec0cfc2` for after checks. Initial before runs use the explicit synthetic fixture bases through the public guard interface. The command prefix for each before run is `uv run --locked pytest -q tests/test_h1_round6.py`; each ends with `--tb=short`.

| Before run | Additional arguments |
| --- | --- |
| C1 | `-k 'test_C1 or test_named_and_namespace_default_test_identity_preserves_integrity'` |
| C2 | `-k test_static_template_test_titles_reject_duplicates` |
| C3 | `-k test_client_verification_section_describes_parser_installation` |
| C4 | `-k flushed_output` |

The retained file prefix is exactly:

```text
tests/test_h1_guard.py tests/test_h1_record.py tests/test_h1_integration.py tests/test_h1_corrections.py tests/test_h1_round2.py tests/test_h1_round3.py tests/test_h1_round4.py tests/test_repository_checks.py
```

After commands use `uv run --locked pytest -q`, the following selection, and `--tb=short`. The prefix is expanded literally in the recorded shell commands.

| Run | Selection |
| --- | --- |
| C4 after | Retained file prefix plus `tests/test_h1_round6.py -k 'not C1 and not named_and_namespace and not C2 and not static_template and not client_verification'` |
| C4 retained complement | Retained file prefix plus `-k 'C1 or named_and_namespace or C2 or static_template or client_verification'` |
| C3 after | Retained file prefix plus `tests/test_h1_round6.py::test_client_verification_section_describes_parser_installation` |
| C1 after | Retained file prefix plus `tests/test_h1_round6.py -k 'not C2 and not static_template'` |
| C1 retained complement | Retained file prefix plus `-k 'C2 or static_template'` |
| C2 full focused | `tests/test_h1_*.py tests/test_repository_checks.py` |

Each Node run is `node --test tests/client/*.test.mjs`. All test commits precede the first fix commit. C4 was fixed first, then C3, C1, and C2. The combined focused run after C2 reports **974 passed in 341.76s**, exit 0, with all 139 new cases and all 835 retained cases selected.

## Static and prerequisite checks

| Command | Actual result | Log |
| --- | --- | --- |
| `uv run --locked ruff check src tests tools` | Exit 0, all checks passed. | [lint](H1-r6-fix-lint.log) |
| `uv run --locked python tools/check_docs.py` | Exit 0. | [docs](H1-r6-fix-docs.log) |
| `node tools/check_client.mjs` | Exit 0. | [catalog](H1-r6-fix-client-catalog.log) |
| `uv run --locked python -c 'from tools.check import database_ready; raise SystemExit(0 if database_ready() else 1)'` | Exit 0, real configured test PostgreSQL preflight passed; no connection value printed. | [database](H1-r6-fix-database.log) |
| `uv run --locked python tools/check_test_integrity.py --base 4403f6cf6310de88da5a727e5bdeee3afec0cfc2` | Exit 1: 22 PROTECTED_CHANGE, 4 TEST_CHANGE, 4 ASSERTION_CHANGE. | [guard](H1-r6-fix-guard.log) |
| `git diff --check ba973b7..HEAD -- tools tests docs` | Exit 0. | [source diff](H1-r6-fix-source-diff-check.log) |
| AST/function-name validation of retained row map | All R01 through R110 present; every referenced test exists. | [row validation](H1-r6-fix-row-map-validation.log) |

The eight known non-protected diagnostics remain only in tests/test_repository_checks.py against the whole-H1 base. TEST_CHANGE at base lines 4, 5, 6, and 13 covers the previously accepted preflight adaptation; ASSERTION_CHANGE at base lines 20–23 covers its four assertions. This round does not edit that file. No new unapproved test/assertion diagnostic is introduced. These earlier changes still require human exact approval despite their prior engineering acceptance.

Final source/test/documentation commit is `faa8d3415250ee18247c965863f92e99001cf3ba`. Subsequent edits are scratch evidence only. The complete standalone Python run and dispatched interim record are reported below.

## Source change size

The exact committed diff through the final source commit, measured from entry ba973b7:

```text
 .scratch/pilot-roadmap/contracts/H1-contract.md |  11 +-
 docs/development.md                             |   3 +-
 tests/test_h1_round6.py                         | 278 ++++++++++++++++++++++++
 tools/h1/events.py                              |   2 +-
 tools/h1/js_names.mjs                           |  14 +-
 tools/h1/parser.mjs                             |   8 +-
 tools/h1/recording.py                           |   4 +-
 7 files changed, 307 insertions(+), 13 deletions(-)
```

## Worker commit trail

```text
d75e50ced4abd352dda6b4b014cf0756d12785b0 chore(scratch): merge H1 suite alias decision through R110
07077eeb09e7d2f492863c4662bfdd8e14d136d6 test(H1): failing regression for C1
3f0bd21d0e1ee2275c7087423165624d310fd3d7 test(H1): failing regression for C2
34cb44b85fa56b984158f5f726c2b0d33ef7c297 test(H1): failing regression for C3
caffb3b8a3294e94072a26b97653e988df19f51e test(H1): failing regression for C4
44baee8e9a1330e869168c67a136b98e9e889c6f fix(H1): C4 stream available child bytes and flush recording
b6317b58136573bfb69f783a1ec91136cf7599ed fix(H1): C3 document locked parser installation in client checks
51848666834aff0abf9c615e6ddc73d3b8d1f7d8 fix(H1): C1 canonicalize default test and finite suite alias
faa8d3415250ee18247c965863f92e99001cf3ba fix(H1): C2 compare cooked static string titles in scoped names
```

## Complete standalone Python verification

`SMI_CHECK_BASE=4403f6cf6310de88da5a727e5bdeee3afec0cfc2 uv run --locked pytest -q` completed with **2220 passed in 1346.94s**, exit **0**. The [full raw log](H1-r6-fix-pytest-full.log) retains the terminal summary and command_exit=0. Duration is **22m 26.94s**. There was no early stop, subset selection, test weakening, or concurrent database run. The full run used committed source/test/documentation SHA faa8d3415250ee18247c965863f92e99001cf3ba, which still matches tools/tests/docs after completion.

The existing CI job timeout remains twenty minutes. This local Python-only duration is an observation from this machine, not a measurement of a live GitHub Actions job. No timeout or CI behavior was changed in this task.

## Script-written interim shared check

The exact dispatched command was `SMI_CHECK_BASE=4403f6cf6310de88da5a727e5bdeee3afec0cfc2 python3 .scratch/pilot-roadmap/tools/check_record.py --label H1-r6-fix`. It ran after the full evidence commit on a clean tracked tree and completed with **exit 1** in **1.5s**. Executed SHA is `bceafd19de4702807be37160f7c38afb4c25eda1`. Final HEAD after committing the artifacts/report is supplied in worker_done and is not relabeled as this executed SHA.

- The [script JSON](../harness/check-records/bceafd19de47.json) and [original raw log](../harness/check-records/bceafd19de47-20261117T003825Z.log) are retained unchanged, together with the recorder-appended index row.
- [Interim stdout and real command exit](H1-r6-fix-interim.log) and [artifact validation](H1-r6-fix-record-validation.log) retain the actual result.
- Validation checks the exact SHA/label/command, head_still_matches=true, maxfail_1=false, whole-H1 baseline, raw-log SHA-256 `28eaed7c2b1afedef49c0895184321206ba707248446ad547f05283dab37dfd4`, check-script hash, unchanged previous index byte prefix, and exactly one appended row equal to the script JSON.
- The guard emits exactly **22 PROTECTED_CHANGE, 4 TEST_CHANGE, and 4 ASSERTION_CHANGE**. No new diagnostic rule/path appears. The eight known non-protected diagnostics are described above.
- The shared command stops at the guard. Lint, docs, catalog, Node, database, and Python stages are not run by this record. Its empty interim count objects mean not run; they are not zero passing tests or a green schema-1 record. Separate standalone logs show 974 focused cases, 49 Node tests, and 2220 full Python tests passing.
- Script-written artifacts, capture, index, and validation were committed as `817f535ca2e19723a86ff7703fe5b16bf34fde19`. No primary record, raw log, or index row was hand-edited. No narrower base, approval bypass, or real trust-store write was used.

All four accepted findings have response fixed. Source/test/documentation remain byte-identical to full-tested faa8d3415250ee18247c965863f92e99001cf3ba. Every command has finished. Human exact protected-change approval and a subsequent valid green full recorded shared check remain required to close H1.
