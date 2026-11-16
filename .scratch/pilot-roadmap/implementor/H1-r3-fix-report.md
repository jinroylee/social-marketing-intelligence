# H1 correction round 3 report

Correct the ten accepted H1 round-3 findings while preserving every earlier accepted reproduction, independent ordinary additions, exact human approval, and the closed static-evasion scope.

All ten accepted findings have response **fixed**. C7 has response **intentional** and retains its runtime behavior. C10 was rejected. This report does not confer human protected-change approval or close H1.

## Inputs, scope, and order

The entry read found HEAD `cc9a8f9dbab9d581a05fb96c14e45a7a07bb4b97`. Coordinator-owned start metadata was subsequently committed at `0d674d1`. The branch remains integration/pilot-roadmap. The whole-H1 comparison base remains `4403f6cf6310de88da5a727e5bdeee3afec0cfc2` for the actual guard, exported-environment checks, and dispatched recorder. No push or helper worker was used. No credential file was read, no environment values were printed, and the real trust store was not written.

The first worker commit `54d690e` merges the binding C7 clause-4 text, finite C12 clause-1/2 entries, R102/R103, and retained coverage through R103. Commit `87fb68c` aligns Q06's gate-file list with the accepted C4 correction. Commit `54bf323` places the new rows in the existing edge-case table and documents the reference interface.

All ten initial failing regressions were run and committed before any inspector implementation change. Shared identity/classification repairs therefore followed failing evidence for every accepted finding they affect. Later C5/C8/C11 test commits expanded changed/removed cases and controls before their respective fixes.

The combined focused suite ran at `681b171`. Final source, tests, configuration, and durable documentation are committed at `54bf3237523387e5a6e7dfa34c64ee7f44307124`, the input to the complete Python run. The only source-file change between those points is a reference-method docstring. Subsequent evidence commits are scratch artifacts only.

## Per-finding result

Raw failing logs retain the actual output. Passing selections include related controls and sometimes more tests than the corresponding before selection. Deselection in these explicitly focused commands is not claimed as full-suite evidence.

| Finding | Response | Failing-test commit | Fix commit | Actual failing output | Actual passing output |
| --- | --- | --- | --- | --- | --- |
| C1 | fixed | `f3c47abd518cb855b835cae6c8615bc9b29e2ad7` | `278002f7c1153c227be5a58ebbd99fd976392d1b` | [3 failed in 30.79s](H1-r3-fix-C1-before.log) | [3 passed, 121 deselected in 0.94s](H1-r3-fix-C1-after.log) |
| C2 | fixed | `f123820ef7a13dc68e99f324e646b7943998f47b` | `d772af79a2d52064113109893dfbeb937c05cf04` | [36 failed, 45 deselected in 8.90s](H1-r3-fix-C2-before.log) | [41 passed, 83 deselected in 10.04s](H1-r3-fix-C2-after.log) |
| C3 | fixed | `1e6814dfe9a35fb0134b11d5e67fb930d57ecf63` | `91c96bed08f60e25bc71c273fc0264f3fa237de1` | [20 failed, 6 deselected in 4.34s](H1-r3-fix-C3-before.log) | [23 passed, 110 deselected in 9.04s](H1-r3-fix-C3-after.log) |
| C4 | fixed | `928ddb577dc8b65f9948e799f4aa2e7a54a8d108` | `87fb68c0bd83f492a35f1832fb94b78d6eb97fbb` | [17 failed, 26 deselected in 3.21s](H1-r3-fix-C4-before.log) | [17 passed, 116 deselected in 6.54s](H1-r3-fix-C4-after.log) |
| C5 | fixed | `8fba3e0bf06920ed70e5e04c70e198f3f1a7f575` | `52c98ec1b1946bcc211aa202531fae1ee5132006` | [9 failed, 81 deselected in 3.04s](H1-r3-fix-C5-before.log) | [59 passed, 74 deselected in 23.92s](H1-r3-fix-C5-after.log) |
| C6 | fixed | `0a6cfbdc1deaa8f4eaa24e94ebf766fc6597a602` | `8c9bb4a36007b8cfbb1514ae80e3c92491946992` | [4 failed, 90 deselected in 1.53s](H1-r3-fix-C6-before.log) | [6 passed, 259 deselected in 3.04s](H1-r3-fix-C6-after.log) |
| C8 | fixed | `10c2e7681e4d68d2fcd99c4db4e2073e826841d9` | `f55fbaa3fa9bfe89aa2c6750a2ef65ffb0a3f5ad` | [3 failed, 2 passed, 94 deselected in 1.52s](H1-r3-fix-C8-before.log) | [11 passed, 128 deselected in 3.65s](H1-r3-fix-C8-after.log) |
| C9 | fixed | `33232f07802ca8e70621a5612ae082af08dc366c` | `862300a8dcd844c36f8f5980b01ca7c24f46c1e0` | [4 failed, 3 passed, 99 deselected in 1.97s](H1-r3-fix-C9-before.log) | [7 passed, 132 deselected in 3.12s](H1-r3-fix-C9-after.log) |
| C11 | fixed | `8bf1b59184317c6884c4a23c38c6fda602c5ed0a` | `e53c66592aedc2f0e7207c52d8a622de834f3eb2` | [3 failed, 2 passed, 106 deselected in 1.37s](H1-r3-fix-C11-before.log) | [6 passed, 134 deselected in 2.76s](H1-r3-fix-C11-after.log) |
| C12 | fixed | `5f4348149e2cbc224a88d7b5394d9e0ed2a119a2` | `3b487e5284178c542c6399b4da21866287386b3e` | [13 failed, 111 deselected in 2.30s](H1-r3-fix-C12-before.log) | [13 passed, 127 deselected in 4.36s](H1-r3-fix-C12-after.log) |

The additional failing test commits are `bb6ee9d` for C5, `335c4f0` for C8, and `b523300` for C11. Their logs record [18 failed in the changed/removed expectation matrix](H1-r3-fix-C5-expanded-before.log), [6 failed in capture rebinding](H1-r3-fix-C8-expanded-before.log), and [3 failed with 3 passing suite controls](H1-r3-fix-C11-expanded-before.log). Each precedes its corresponding fix. The after logs above include those cases.

C7 response is **intentional**. Commit `681b171` adds R102's already-passing regression, independent local/new-owner and unlisted CONFIG.update controls, and the Python documentation row. [The intended-policy run](H1-r3-fix-C7-intended.log) reports 13 passed in 3.74s, including finite-resolution controls. No failing-before runtime fix is claimed for C7. Earlier rejected and intended decisions remain unchanged.

## What changed

The bounded repair follows [the step-back recommendation](H1-stepback.md). Git inputs, approval authority, record schema, supported grammar, dynamic-analysis exclusions, and application interfaces retain their contracts.

- C1 evaluates each member object's reference once rather than twice recursively. The regression drives the actual isolated guard CLI and parser on 30-member direct, literal-computed, and call chains, with complete parsed-unit checks and a generous 10-second subprocess timeout. The helper kills its entire isolated process group on timeout, so the failing reproduction leaves no parser child behind. No inspected source is executed and no general performance framework or new input limit is introduced.
- C2 gives JavaScript references distinct API, context, lexical-binding, and unresolved variants. Only recognized callbacks create context identities. Ordinary ctx1/ctxface/ctxfeed names cannot acquire that identity from a regex. API replacement and baseline ownership consume the appropriate facts; the fact/JSON comparison boundary is unchanged.
- C3 interprets both supported Node test-call options positions. Named and unnamed test/describe/it/subtest calls retain unknown/spread-option conservatism, literal-false controls, and ordinary unnamed callback behavior.
- C4 protects root pytest.toml and .pytest.toml through the existing ASCII-case-insensitive registry. Addition, edit, deletion, rename, case variants, exact approvals, and a controlled real runner-discovery example are covered. The latter demonstrates a previously failing synthetic file hidden by alternate configuration, then requires the guard refusal. Existing unrelated pyproject metadata controls remain in the focused suite.
- C5 separates structural expectation spelling from lexical/API identity in Python and Node. Changed or removed old expectations retain ASSERTION_CHANGE or EXCEPTION_GUARD_CHANGE at the base line, even when runtime ownership is unresolved. Known function-local bare assert imports resolve statically. Parameter-only and dynamic receivers do not become proven additive API owners. Exact TEST_CHANGE-only approval cannot suppress the additional expectation rule.
- C6 validates index format under its lock before launching any default or explicit-rerun attempt, and again at publication. An intact invalid matching attempt has a specific internal refusal that permits accurate rerun guidance. Invalid base/trust inputs and corrupt index infrastructure receive repair guidance without a false rerun promise. The existing per-identity lock, immutable artifacts, publication validation, and public statuses/schema remain intact.
- C8 declares MatchAs, MatchStar, and MatchMapping.rest captures in their lexical scope. Module and explicit global capture assignments remain baseline writes. Added truly local captures no longer inherit same-named module owners. No match subject or condition is evaluated.
- C9 routes JavaScript for-in/of assignment targets through the existing target decomposition and lexical ownership checks. Outer identifier and supported destructured writes refuse; let/const shadowing remains clean.
- C11 gives collection and executable-site handling the same exact recognized suite predicate. Imported and aliased describe/context calls allow independent tests. Lookalike user helpers remain ordinary protected executable units. Whole-region suppression association remains unchanged.
- C12 statically adds only the accepted unittest.async_case base and the exact _pytest.outcomes/unittest.case star-export entries. Known class and star tables live with name resolution and are consumed by syntax classification. Named imports, root forms, quoted text, unrelated locals, unknown exports, and synthetic exact approvals retain controls. No runtime export discovery occurs.

Python reference variants distinguish imported targets, lexical bindings, and unresolved expressions. JavaScript context identity is internal data, not a spelling that source names can impersonate. Existing structural expectation classification is separate from additive mutation identity. Both languages continue to return the established Syntax/parser JSON facts to difference reporting. The new node/context labels are not a record-schema change.

## Exact focused commands

Initial before logs begin with their actual command, selecting tests/test_h1_round3.py with `-k` and `--tb=short`. Expanded before runs use the named function family. After commands are listed below. stdout/stderr are redirected to the matching after log linked in the disposition table.

| Finding | Command after the fix |
| --- | --- |
| C1 | `uv run --locked pytest -q tests/test_h1_round3.py -k test_node_long_member_chain_inspection_finishes --tb=short` |
| C2 | `uv run --locked pytest -q tests/test_h1_round3.py -k 'ctx_names or recognized_contexts or long_member' --tb=short` |
| C3 | `uv run --locked pytest -q tests/test_h1_round3.py -k 'unnamed or false_options' --tb=short` |
| C4 | `uv run --locked pytest -q tests/test_h1_round3.py -k test_pytest_toml --tb=short` |
| C5 | `uv run --locked pytest -q tests/test_h1_round3.py -k 'expectation_rules or ctx_names or recognized_contexts or long_member' --tb=short` |
| C6 | `uv run --locked pytest -q tests/test_h1_round3.py tests/test_h1_round2.py -k 'test_rerun or R100' --tb=short` |
| C8 | `uv run --locked pytest -q tests/test_h1_round3.py -k test_match_capture_owner --tb=short` |
| C9 | `uv run --locked pytest -q tests/test_h1_round3.py -k test_node_for_in_of --tb=short` |
| C11 | `uv run --locked pytest -q tests/test_h1_round3.py -k test_describe --tb=short` |
| C12 | `uv run --locked pytest -q tests/test_h1_round3.py -k test_known_python_api_canonical_modules_require_approval --tb=short` |

The C7 intended command is `uv run --locked pytest -q tests/test_h1_round3.py -k 'R102 or unrelated_names_and_unknown' --tb=short`. The complete [R01 through R103 ordinary-test map](H1-r3-fix-row-map.md) retains earlier mappings and adds R102/R103. An AST/name check verified all 103 row numbers and every named test function. New accepted reproductions also have their per-finding entry points above; earlier mapped assertions were not weakened or removed.

## Combined verification

Checks ran sequentially, with database tests owned only by this worker. Isolated concurrency tests retain their controlled child launches. The same public host baseline is exported into focused/full Python runs to preserve the nested synthetic-repository boundary checks.

| Command | Actual result | Log |
| --- | --- | --- |
| `uv run --locked ruff check src tests tools` | Exit 0, all checks passed. | [lint](H1-r3-fix-lint.log) |
| `uv run --locked python tools/check_docs.py` | Exit 0, documentation links, ERD coverage, and instruction symlinks passed. | [docs](H1-r3-fix-docs.log) |
| `SMI_CHECK_BASE=4403f6cf6310de88da5a727e5bdeee3afec0cfc2 uv run --locked pytest -q tests/test_h1_guard.py tests/test_h1_record.py tests/test_h1_integration.py tests/test_h1_corrections.py tests/test_h1_round2.py tests/test_h1_round3.py tests/test_repository_checks.py --tb=short` | Exit 0, 587 passed in 160.68s, with command_exit=0 retained. | [focused](H1-r3-fix-focused.log) |
| `node tools/check_client.mjs` | Exit 0, 51 EN/KO keys and 54 references. | [catalog](H1-r3-fix-client-catalog.log) |
| `node --test tests/client/*.test.mjs` | Exit 0, 49 passed, 0 failed or cancelled. | [Node](H1-r3-fix-node.log) |
| `git diff --check cc9a8f9..HEAD -- tools tests docs README.md .github` | Exit 0. Raw pytest failure output remains unedited. | [source diff check](H1-r3-fix-source-diff-check.log) |
| `uv run --locked python tools/check_test_integrity.py --base 4403f6cf6310de88da5a727e5bdeee3afec0cfc2` | Exit 1, exactly 22 PROTECTED_CHANGE, 4 TEST_CHANGE, 4 ASSERTION_CHANGE. | [actual guard](H1-r3-fix-guard.log) |
| `SMI_CHECK_BASE=4403f6cf6310de88da5a727e5bdeee3afec0cfc2 uv run --locked pytest -q` | Exit 0, 1833 passed in 917.61s, with command_exit=0 retained. | [full Python suite](H1-r3-fix-pytest-full.log) |

The last metadata/docstring follow-up does not change behavior. The complete Python run checks its committed source. No code, configuration, tests, or durable documentation changed while that run executed.

## Known non-protected guard diagnostics

All eight non-protected diagnostics remain in tests/test_repository_checks.py relative to the whole-H1 baseline. TEST_CHANGE at base lines 4, 5, and 6 identifies removed imports; line 13 identifies the adapted preflight test. ASSERTION_CHANGE at base lines 20 through 23 identifies the four assertions adapted to the deterministic failure seam. Exit 1, one sanitized PostgreSQL message, no traceback, and no password remain asserted. Round 2 judged these differences not weakening; this round does not modify the file. That judgment grants no human exact coverage, so the guard still refuses those syntax changes. No unexpected path or rule appears outside PROTECTED_CHANGE.

## Limits and remaining acceptance

The accepted finite static scope remains the boundary. Arbitrary eval/exec, nonliteral dispatch, runtime import inference, external inheritance/export discovery, interprocedural effects, and additional crash/signal APIs remain excluded. Supported dynamic code is not statically proved safe. Unsupported grammar and supported-input parser failures retain fail-closed diagnostics. No signing infrastructure, general DLP, H2 isolation, or application feature change is added.

No live GitHub Actions or remote-provider execution was performed. The existing CI timeout is 20 minutes; local standalone test duration does not prove that a live runner will fit. The full Python run took 917.61s, or 15m 17s, on this local run. Human approval and a valid green full shared record remain separate H1 completion requirements.

Model the Domain shaped separate reference identities and lexical ownership. Attack the Premise shaped the removal of shared name-string classification across unrelated policies. Test Behavior, Not Implementation shaped rule/line assertions, exact approvals, independent-owner controls, and zero-child recorder checks. Prove It Works shaped isolated real guard/parser/runner subprocesses and complete sequential checks. Laziness Protocol shaped reuse of the existing parsers, target decomposition, fact boundary, and record schema.

## Script-written interim result

The dispatched command was `SMI_CHECK_BASE=4403f6cf6310de88da5a727e5bdeee3afec0cfc2 python3 .scratch/pilot-roadmap/tools/check_record.py --label H1-r3-fix`. It completed with exit **1** in **1.3s**, at committed executed SHA `fe5f3ea435f4f8aa6dd337d220c25ec6e3017ce2`.

- Script-written record is [fe5f3ea435f4.json](../harness/check-records/fe5f3ea435f4.json).
- Raw script log is [fe5f3ea435f4-20261116T105247Z.log](../harness/check-records/fe5f3ea435f4-20261116T105247Z.log). Its verified SHA-256 is `28eaed7c2b1afedef49c0895184321206ba707248446ad547f05283dab37dfd4`.
- The [interim capture](H1-r3-fix-interim.log) and [artifact validation](H1-r3-fix-record-validation.log) retain the actual result and checked values.
- `head_still_matches` is true and `maxfail_1` is false. The log starts with the resolved whole-H1 baseline. Its hash, the tools/check.py hash, and the final index entry match the script-written JSON.
- The actual result is exactly 22 PROTECTED_CHANGE, 4 TEST_CHANGE, and 4 ASSERTION_CHANGE. The known non-protected diagnostics are explained above.
- The guard stops the shared command before lint, documentation, Node, database, and Python. Empty interim Python and Node count objects mean those stages were not run. They are not zero passing tests or green schema-1 evidence.
- Evidence commit `fe5f3ea435f4f8aa6dd337d220c25ec6e3017ce2` preceded this actual recorded run. The final follow-up contains only worker evidence and script-generated artifacts. Source, configuration, tests, and durable documentation remain byte-identical to full-tested `54bf3237523387e5a6e7dfa34c64ee7f44307124`.

The JSON, raw log, and appended index entry were not manually edited. No narrower comparison, trust bypass, real trust-store write, or generated green result was used. Human exact protected-change approval and a subsequent valid green recorded full check remain required to close H1.

## Commit trail

```text
54bf3237523387e5a6e7dfa34c64ee7f44307124	docs(H1): retain edge-table rows and reference interface contract
681b1710bbe5e7a87b63905e969979666d5a362f	test(H1): retain intended R102 policy and bounded-resolution controls
3b487e5284178c542c6399b4da21866287386b3e	fix(H1): C12 share the finite canonical unittest and star entries
e53c66592aedc2f0e7207c52d8a622de834f3eb2	fix(H1): C11 share exact resolved suite classification
b52330082bdeeb1520d27117f802591e1565eb60	test(H1): failing regression for C11
8c9bb4a36007b8cfbb1514ae80e3c92491946992	fix(H1): C6 preflight index publication and scope rerun advice
862300a8dcd844c36f8f5980b01ca7c24f46c1e0	fix(H1): C9 inspect lexical for-in and for-of assignment targets
f55fbaa3fa9bfe89aa2c6750a2ef65ffb0a3f5ad	fix(H1): C8 give match captures their lexical ownership
335c4f0c1de235a64effa7657a115efecd0385a1	test(H1): failing regression for C8
87fb68c0bd83f492a35f1832fb94b78d6eb97fbb	fix(H1): C4 protect locked pytest TOML gate configuration
91c96bed08f60e25bc71c273fc0264f3fa237de1	fix(H1): C3 inspect both recognized Node options positions
52c98ec1b1946bcc211aa202531fae1ee5132006	fix(H1): C5 preserve structural expectation rules independently of ownership
bb6ee9d9277d569774eb4432bf4aa083075fadee	test(H1): failing regression for C5
d772af79a2d52064113109893dfbeb937c05cf04	fix(H1): C2 separate callback identities from source names
278002f7c1153c227be5a58ebbd99fd976392d1b	fix(H1): C1 resolve each member object once
5f4348149e2cbc224a88d7b5394d9e0ed2a119a2	test(H1): failing regression for C12
8bf1b59184317c6884c4a23c38c6fda602c5ed0a	test(H1): failing regression for C11
33232f07802ca8e70621a5612ae082af08dc366c	test(H1): failing regression for C9
10c2e7681e4d68d2fcd99c4db4e2073e826841d9	test(H1): failing regression for C8
0a6cfbdc1deaa8f4eaa24e94ebf766fc6597a602	test(H1): failing regression for C6
8fba3e0bf06920ed70e5e04c70e198f3f1a7f575	test(H1): failing regression for C5
f123820ef7a13dc68e99f324e646b7943998f47b	test(H1): failing regression for C2
928ddb577dc8b65f9948e799f4aa2e7a54a8d108	test(H1): failing regression for C4
1e6814dfe9a35fb0134b11d5e67fb930d57ecf63	test(H1): failing regression for C3
f3c47abd518cb855b835cae6c8615bc9b29e2ad7	test(H1): failing regression for C1
54d690e2a9d0932b840c78f19285934ef0dc641b	chore(scratch): merge H1 round 3 binding scope clarifications
```
