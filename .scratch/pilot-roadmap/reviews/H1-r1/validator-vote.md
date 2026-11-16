# H1 round 1 — independent validator vote

Review range: `4403f6c..eb4b625`, excluding `.scratch`. The working HEAD was `c9af3ed`; `git diff --stat eb4b625 HEAD -- . ':!.scratch'` was empty, so the inspected product code is the review head's code. No other votes, hunter reports, isolated paths or real trust-store contents were opened. The validator lessons file was empty.

**Votes: 11 REAL (1 BLOCKER, 4 MAJOR, 6 MINOR), 2 NOT REAL, 1 PRODUCT DECISION.** Every candidate received an independent probe; `own_repro=true` records that fact, not agreement with its interpretation. Conditional correction instructions below are instructions for a later authorized implementer; this validation changes no product code and grants no protected-change approval.

The supplied interim record `f74b1ad9de93.json` records exit 1 at the guard, with empty test counts. That agrees with the handoff's pending-approval explanation; no full suite was rerun. Focused direct runs produced `152 passed` for `tests/test_h1_guard.py` and `32 passed` for `tests/test_h1_record.py tests/test_h1_integration.py` with `SMI_CHECK_BASE` unset. The latter files produced `23 failed, 9 passed` with the shared command's inherited baseline, as detailed in C4. These tests and all probes used synthetic Git repositories and controlled children; no database or live-provider tests ran.

## Reproduction conventions

Python probes ran using `.venv/bin/python` from the repository root. They imported `Repo`, `child_script` and `launched` from tracked `tests/h1_support.py`, after prepending the absolute `tests/` directory to `sys.path`. Each `Repo` was created beneath a `tempfile.TemporaryDirectory()` outside the repository; any trust context or check artifacts mentioned below belonged only to that synthetic repository. `inspect(repo.path, base=repo.base)` is the actual guard, including Git snapshots and approval resolution, not a replacement implementation. The snippets below use this common setup:

```python
from pathlib import Path
import contextlib, io, json, subprocess, sys, tempfile
sys.path.insert(0, str(Path('tests').resolve()))
from h1_support import Repo, child_script, launched
from tools.h1.guard import inspect
from tools.h1.recording import clean, record
from tools.h1.common import Invalid, Violation
scratch = tempfile.TemporaryDirectory(prefix='h1-validator-')
parent = Path(scratch.name)
def guard_case(label, path, before, after):
    repo = Repo(parent / label, {path: before, 'README.md': 'fixture'})
    repo.write(path, after)
    result = inspect(repo.path, base=repo.base)
    print(label, 'guard', result.exit_code,
          [(v.line, v.rule) for v in result.violations])
    return repo
def quiet_record(repo, **kwargs):
    with contextlib.redirect_stdout(io.StringIO()):
        return record(repo.path, **kwargs)
```

## C1 — REAL / MAJOR

Location: `tools/h1/syntax.py:81`, `tools/h1/syntax.py:183`, `tools/h1/parser.mjs:74`.

AC2, R55 and constraint 6 expressly prohibit ordinary additions replacing existing tests/bindings. This is violated by simple, statically visible changes; accepting the finding does not depend on arbitrary dynamic-code analysis. My Python fixture was `def helper(): return 1` followed by `def test_case(): assert helper() == 5`; appending `if True:\n    def helper():\n        return 5\n` changes a failing test to passing without approval. A second fixture appended a duplicate `helper` method to an existing test class. Literal outputs:

```python
base = 'def helper():\n    return 1\ndef test_case():\n    assert helper() == 5\n'
guard_case('C1-conditional-rebind', 'tests/test_a.py', base,
           base + '\nif True:\n    def helper():\n        return 5\n')
```

For the before/after test runs, the command was `<absolute-repository-root>/.venv/bin/python -m pytest -q -p no:cacheprovider tests/test_a.py`, with the synthetic repository as cwd.

```text
C1-conditional-rebind BASE pytest 1 1 failed in 0.01s
C1-conditional-rebind guard 0 []
C1-conditional-rebind CANDIDATE pytest 0 1 passed in 0.00s
C1-delete-test guard 0 []
C1-class-shadow BASE pytest 1 1 failed in 0.01s
C1-class-shadow guard 0 []
C1-class-shadow CANDIDATE pytest 0 1 passed in 0.00s
C1-js-rebind guard 0 []
C1-js-exit guard 0 []
```

The deletion probe appended `del test_case`. The Node probes appended `helper = () => 5;` or `process.exit(0);` to a node:test module retaining `function helper() { return 1; }` and `assert.equal(helper(), 5)`. The affected class spans binding/deletion operations in module and class scopes, control-flow binders, statically named member writes and direct process termination. The main Python binding collector visits only selected module-body statement forms; the Node collector similarly omits ordinary assignment rebinding except recognized API members. Hunter claims involving arbitrary dynamic `Object.assign` need not be accepted to establish this defect.

**CORRECTION INSTRUCTION.** Reach: additive source cannot delete, shadow or disable existing statically identifiable tests, helpers or assertion/test bindings. Commit first `test_additions_cannot_disable_existing_static_bindings`, parameterized with conditional helper redefinition, `del test_case`, class-method shadowing, `TestA.test_x = lambda self: None`, `TestA.__test__ = False`, Node helper assignment and direct module-level exit; expected guard exit 1/`TEST_CHANGE`, retaining an independent new-test exit-0 control. Exercise Python `for`/`with`/assignment-expression binders and the analogous Node block assignment in the same regression matrix. Scope: static syntax/binding analysis in the existing Python/Acorn boundary; preserve exact-approval coverage and ordinary additions, and do not introduce execution, eval analysis or signing infrastructure.

## C2 — REAL / MAJOR

Location: `tools/h1/evidence.py:81`, consumed by `tools/h1/recording.py:239`.

R87 explicitly includes warnings, and AC9 requires available truthful counts on failed children. I ran real pytest on an isolated test calling `warnings.warn('synthetic', DeprecationWarning)` and fed controlled, framed children through the real recorder. Each fixture committed `tools/check.py = child_script(python=summary, code=child_exit)` and called `quiet_record(repo, base=repo.base, launch=launched())`:

```text
C2-real-pytest 0 1 passed, 1 warning in 0.00s parsed None
C2-record 1 passed, 1 warning in 0.01s 2 RECORD_INVALID child 0 python unparseable passed None
C2-record 1 failed, 4 passed, 3 warnings in 0.01s 1 CHECK_FAILED child 1 python unparseable passed None
C2-record 4 passed, 2 subtests passed in 1.0s 2 RECORD_INVALID child 0 python unparseable passed None
C2-record 3 passed, 1 rerun in 1s 2 RECORD_INVALID child 0 python unparseable passed None
```

Warnings alone establish the contract defect. `rerun` and `subtests passed` exhibit the same parser limitation; supporting arbitrary plugin output is not needed to accept the warning case.

**CORRECTION INSTRUCTION.** Reach: recognize mandatory pytest counts in framed terminal summaries containing warning counters, without discarding the mandatory counts or folding warnings into passes. Commit first `test_record_warning_summary_preserves_counts`, with successful `1 passed, 1 warning` and failed `1 failed, 4 passed, 3 warnings` framed children; expect respectively `(0, RECORDED)`/valid true/passed 1 and `(1, CHECK_FAILED)`/failed 1/passed 4, with explicit required zeroes. Include ANSI and plural-warning cases and preserve conflict rejection. Scope: terminal-summary parsing and its recorder tests; retain framing, supplemental count semantics and child exits. Extend known subtest/rerun grammar only with explicit fixtures; do not accept arbitrary text as success.

## C3 — REAL / MAJOR

Location: `.github/workflows/checks.yml:45`, `tools/h1/git_inputs.py:56`.

Q11 makes CI responsible for supplying an available baseline. For the new-branch push event the workflow passes the all-zero `before` string directly; the guard correctly rejects it. The external premise is supported by the primary observed-event repository [Understanding GitHub Actions triggers, new-branch push](https://github.com/scratchfoundation/understand-gha-triggers#push-a-new-branch-push-event), whose recorded event has `created: true` and a zero `before`; [GitHub's push payload documentation](https://docs.github.com/en/webhooks/webhook-events-and-payloads#push) defines the event fields. Applying the workflow's expression to that event selects the zero string. My synthetic repository probes used `inspect(repo.path, base='0'*40)` and `inspect(repo.path, base='')`:

```text
C3-base '0000000000000000000000000000000000000000' exit 2 diagnostic "<git>":1: INPUT_INVALID: Restore the change or request exact product-owner approval; agents cannot grant it.
C3-base '' exit 2 diagnostic "<base>":1: INPUT_INVALID: Restore the change or request exact product-owner approval; agents cannot grant it.
```

Own reproduction covers workflow selection and the actual local consumer, not a live Actions run. An unreachable force-push predecessor is another instance of the same missing-baseline handling; I did not execute a remote force push. Requesting approval cannot repair an invalid revision.

**CORRECTION INSTRUCTION.** Reach: CI selects and fetches a documented valid comparison commit for supported push/PR events, including new branches, and reports unavailable history actionably. Commit first `test_ci_baseline_selection_for_new_branch_push`: synthetic event has missing PR base, forty-zero `before`, a valid default-branch/fork baseline and candidate commit; expect the selected full baseline to resolve and the guard to compare that exact commit. Parameterize ordinary push and PR baselines to ensure they are preserved. Scope: explicit CI baseline selection/fetching and useful invalid-baseline remediation; keep guard exit 2 for invalid caller inputs, no guard fallback, no fabricated approval, no `--base HEAD` bypass. If an event has no available acceptable comparison commit, fail with that operational reason rather than silently clearing the window.

## C4 — REAL / BLOCKER

Location: `tools/check.py:58`, `tools/h1/recording.py:205`, synthetic recorder tests and `tests/test_h1_integration.py:56`.

The shared check and recorder deliberately forward the resolved baseline. New tests inadvertently apply that outer repository SHA to unrelated synthetic repositories. This breaks the actual shared-check test stage, independently of pending protected approval. Exact direct commands and terminal summaries:

```text
$ SMI_CHECK_BASE=4403f6cf6310de88da5a727e5bdeee3afec0cfc2 .venv/bin/python -m pytest -q --tb=line -p no:cacheprovider tests/test_h1_record.py tests/test_h1_integration.py
23 failed, 9 passed in 8.95s
$ env -u SMI_CHECK_BASE .venv/bin/python -m pytest -q --tb=line -p no:cacheprovider tests/test_h1_record.py tests/test_h1_integration.py
32 passed in 9.80s
```

Failures include `test_R18_R22_R43_record_fields_hash_and_label`, `test_R93_environment_overrides_are_not_forwarded` and `test_R44_R57_real_collectable_failures_survive_collection_error_and_inherited_subset`, all ending in `tools/h1/git_inputs.py:34: tools.h1.common.Invalid`. No full shared run or real approval was needed to expose the incompatible test setup.

**CORRECTION INSTRUCTION.** Reach: synthetic H1 tests remain isolated from a parent repository's valid exported baseline while production descendants retain their selected baseline. Commit first `test_h1_fixtures_survive_parent_repository_baseline`: launch the two representative existing record/integration tests in a subprocess with `SMI_CHECK_BASE` set to a valid commit absent from their synthetic repositories; expect both to pass, no database access. Then ensure the complete two focused files pass under that environment. Scope: explicit synthetic-repository bases or test-scoped environment isolation, preserving dedicated base-precedence tests. Do not remove production forwarding or neutralize `SMI_CHECK_BASE` globally to conceal the failures; retain all existing behavioral assertions.

## C5 — REAL / MAJOR

Location: `tools/h1/git_inputs.py:71`, `tools/h1/recording.py:34`.

AC1/AC7 and constraint 8 cover the actual working inputs. My committed Python fixture asserted `1 == 1`; its working file was changed to `assert 1`. I ran the actual guard and cleanliness check before and after each Git index flag, clearing the preceding flag between cases:

```text
C5-flags guard 1 [(1, 'TEST_CHANGE'), (2, 'ASSERTION_CHANGE')]
C5-plain-clean False
C5 --assume-unchanged guard 0 clean True
C5 --skip-worktree guard 0 clean True
```

Commands were `git update-index --assume-unchanged tests/test_a.py`, then `--no-assume-unchanged`, then `--skip-worktree`. Both guard working-view discovery and recorder eligibility trust Git's omission of flagged disk modifications. This does not require tampering with evidence or the trust store.

**CORRECTION INSTRUCTION.** Reach: flagged tracked files cannot hide different bytes/modes from the working comparison or clean-input eligibility. Commit first `test_index_flags_cannot_hide_working_test_edits`, parameterized over both flags with an assertion edit; expect exit 1/`ASSERTION_CHANGE`, `clean() is False`, and `record(...) == (2, DIRTY_TREE, None)` with zero launched children/no record directory. Retain a flagged-but-byte-identical control if supporting those flags. Scope: Git-input snapshot/cleanliness handling; inspect only monitored source for the guard, avoid secret-content inspection, and do not clear or mutate the user's index flags as a side effect. A documented sanitized refusal of unsupported flagged input is preferable to false clean success.

## C6 — REAL / MINOR

Location: `tools/h1/recording.py:149`.

Q19 and A8 select the latest completed matching identity. I made three commits, recording A with the middle commit as base and B with the first commit as base. One committed controlled child emitted a valid Python summary for A and `not a summary` for B; all attempts were script-written and untouched. Calls used `record(..., base=selected_base, launch=launched(calls))`:

```text
C6 A-first (0, 'RECORDED') children 1
C6 A-repeat (0, 'REUSED') children 0
C6 B-invalid (2, 'RECORD_INVALID') children 1
C6 A-after-B raised RECORD_INVALID children 0
```

The same-SHA latest pointer refers to a legitimately invalid B attempt, not corrupted evidence. `_latest` rejects B's `valid=false` before reaching A's valid matching evidence.

**CORRECTION INSTRUCTION.** Reach: an unrelated, intact invalid attempt does not make valid matching evidence ineligible. Commit first `test_invalid_other_identity_does_not_block_matching_reuse`, using the A/A/B/A sequence above; expect the final `(0, REUSED)` with zero new children and unchanged historical bytes. Include a latest failed attempt for A to retain failure propagation. Scope: distinguish artifact integrity from reuse eligibility while validating index/latest links and hashes; do not ignore corruption or search backward for an older success of the requested identity.

## C7 — REAL / MINOR

Location: `tools/h1/syntax.py:43`, `tools/h1/syntax.py:106`, `tools/h1/parser.mjs:83`.

AC3/R28 require executable skip calls/options to be detected. I added, separately, a `unittest.TestCase` test containing `self.skipTest('synthetic')`, a test calling `skip('synthetic')` after `from pytest import *`, and a node:test callback containing `await t.test('sub', {skip:true}, () => { assert.equal(1,2); })`. Existing tests/imports were otherwise retained. Actual guard output:

```text
C7-skipTest guard 0 []
C7-star-skip guard 0 []
C7-subtest guard 0 []
```

The standard TestCase and subtest cases establish the finding even if wildcard-import resolution is treated conservatively. Aliases are collected globally, but `self.skipTest` is not a recognized unittest target and the Node options check only runs for names beginning `test.`.

**CORRECTION INSTRUCTION.** Reach: statically identified unittest skip methods and Node context subtest options receive `SUPPRESSION_ADDED`; known wildcard pytest suppression names cannot pass silently. Commit first `test_added_standard_skip_forms_are_guarded` with the three inputs above; expect exit 1/`SUPPRESSION_ADDED` for recognized standard forms, plus Node `{skip:false}` exit-0 and quoted-text controls. Resolve wildcard pytest names within the documented static bound or explicitly fail unsupported ambiguity closed with exit 2 rather than treating it as ordinary code. Scope: recognized APIs and simple aliases/context parameters; no execution or general runtime alias analysis. Coverage pragma spellings mentioned only as hunter context are not needed for acceptance.

## C8 — REAL / MINOR, limited to demonstrated drift/actionability

Location: `docs/development.md:48`, `docs/development.md:186`, `tools/h1/syntax.py:149`.

I read the actual verification sections and exported only tracked `tools/` from `eb4b625` with `git archive` into an external temporary directory, leaving parser dependencies uninstalled. A synthetic valid Node file received only an ordinary comment; running that exported guard through Python `-I` with an explicit valid base produced:

```text
C8-parser-absent exit 2
"tests/client/a.test.mjs":1: INPUT_INVALID: Restore the change or request exact product-owner approval; agents cannot grant it.
C8-code-maxfail True
```

The actual command was `.venv/bin/python -I <export>/tools/check_test_integrity.py --repo <synthetic-repo> --base <fixture-base>`. `--maxfail=0 --continue-on-collection-errors` is present. The old complete-failure-inventory sentence still describes bounded shared-check failures. A further instance of the same documentation drift is line 186's claim that CI has no npm dependencies: the changed workflow installs the tools-only Acorn lock with `npm ci`. The H1 documentation does correctly state installation/base prerequisites; README's link to development prerequisites and the CI paragraph's “same command” are not independently false merely because they omit repetition.

**CORRECTION INSTRUCTION.** Reach: verification docs accurately describe complete started pytest stages and the tools-only npm prerequisite; missing parser installation has actionable remediation. Commit first `test_missing_acorn_reports_install_remediation`, exporting the guard without node_modules and inspecting valid changed Node source; expect exit 2/`INPUT_INVALID` and the install command `npm ci --prefix tools --ignore-scripts`, with no raw source/exception leakage. Scope: parser-unavailable diagnosis and the affected verification prose/snippets; preserve fail-closed behavior, avoid runtime downloads, and do not replace semantic documentation checks with exact prose equality.

## C9 — REAL / MINOR

Location: `tools/h1/common.py:27`.

Q09 explicitly requires escaped control characters, and development docs promise escaped terminal controls. I invoked `Violation('tests/a\x9b[2Jb\x7f.py', 1, 'TEST_CHANGE').render()` and examined code points rather than printing them directly. Literal escaped-display evidence:

```text
C9-render-unicode-escape "tests/a\x9b[2Jb\x7f.py":1: TEST_CHANGE: Restore the change or request exact product-owner approval; agents cannot grant it.
C9-raw-controls ['0x9b', '0x7f']
```

Those are raw code points in the rendered result; the `unicode_escape` display above is only the probe's safe representation. JSON quoting escapes C0 controls but does not meet the additional terminal-control promise for DEL/C1.

**CORRECTION INSTRUCTION.** Reach: diagnostics preserve readable ordinary Unicode while escaping C0, DEL, C1 and U+2028/U+2029. Commit first `test_diagnostic_paths_escape_del_and_c1_controls`, parameterizing U+007F and U+0080–U+009F in path names; expect no literal control code points, stable escaped spellings and unchanged Korean/ordinary Unicode. Scope: shared diagnostic rendering and its callers' existing output path; retain exact Git spelling for approval matching and avoid changing actual paths or source bytes.

## C10 — PRODUCT DECISION / MINOR if the permissive reading is chosen

Location: `tools/h1/syntax.py:197`.

The behavior reproduces. I created an actual new untracked `tests/test_new.py` in a repo containing only README; the source was `x=1\nx=2\ndef test_new():\n    assert x == 2\n`. Output:

```text
C10-actual-new 1 [(1, 'TEST_CHANGE'), (2, 'TEST_CHANGE')]
```

Two contract readings conflict: AC2/docs allow independent ordinary new tests/helpers and discuss **existing test/assertion** rebinding, supporting approval-free internal constants/import fallbacks in a wholly new file; N3 also says “Detect duplicate static test names/bindings” without restricting that phrase to preexisting or assertion/test bindings. That can authorize this conservative duplicate-name refusal. The contract does not expressly decide whether ordinary repeated constants/import names in a new helper count as forbidden duplicate bindings. Calling it definitively incorrect would settle product policy through review.

**CORRECTION INSTRUCTION, only if the product owner chooses to accept this candidate.** Reach: benign repeated local constants/import fallback names in wholly new ordinary test/helper code are permitted, while duplicate test definitions and rebinding preexisting/assertion/test APIs still fail. Commit first `test_new_helper_can_rebind_ordinary_local_names` with the new-file constant example, duplicate ordinary import and `try: import tomllib / except ImportError: tomllib=None`; expect exit 0. Include duplicate-test-name and existing-helper-rebinding refusal controls. Scope: explicitly clarify N3's binding policy before implementation, then adjust only the duplicate-binding checks; do not exempt new suppressions/broad handlers or weaken C1's existing-binding protection.

## C11 — NOT REAL / severity none

Location: `tools/h1/syntax.py:123`, `tools/h1/parser.mjs:100`.

I independently reproduced all relevant effects. Python base was `class TestX:  # type: ignore[misc]` with one test method; candidate appended a second method inside that class. The control removed the comment. Node appended an `it` inside a commented `describe` callback. Actual outputs:

```text
C11-class-comment guard 1 [(1, 'SUPPRESSION_ADDED')]
C11-control guard 0 []
C11-js-comment guard 1 [(2, 'SUPPRESSION_ADDED')]
```

Q02 says a suppression is unchanged **only when its comment text and associated statement/region are unchanged**. Here the associated class/describe compound statement or region changes when its body gains a method/test. The candidate proves unchanged comment text, not an unchanged associated statement/region. AC2's ordinary-addition permission is expressly conditional on AC3. A whole-region association is therefore allowed by the supplied contract; this is not a demonstrated implementation violation.

**CORRECTION INSTRUCTION, conditional on an explicit product-policy revision accepting the candidate.** First define header-only association versus whole-region association in Q02. If header-only association is chosen, commit `test_header_suppression_survives_independent_body_test_addition`: unchanged class/describe header suppression plus one independent new method/it should produce exit 0; moving the suppression onto another header/statement must still produce `SUPPRESSION_ADDED`, and existing-body edits must remain guarded. Scope: association policy and those fixtures only; do not silently narrow the currently approved suppression region or change protected contract text without authorization.

## C12 — REAL / MINOR

Location: `tools/h1/common.py:59`.

R15 requires 65 nested approval arrays to yield exit 2/`INPUT_INVALID`, independently of eventual schema validity. I provisioned only synthetic contexts using `repo.approve([], malformed=b'['*N+b']'*N)`, then called the actual guard with the fixture base:

```text
C12-empty-arrays 64 exit 1 rule APPROVAL_INVALID
C12-empty-arrays 65 exit 1 rule APPROVAL_INVALID
C12-empty-arrays 66 exit 2 rule INPUT_INVALID
```

The root starts at depth zero and an empty innermost container adds no child to the stack, so 65 arrays reach schema rejection instead of the promised depth refusal. The bound is still fail-closed for approval authority; this finding concerns the exact documented input classification/boundary.

**CORRECTION INSTRUCTION.** Reach: count container nesting consistently, including empty leaf containers; 65 nested arrays fail the depth limit. Commit first `test_approval_depth_counts_empty_containers`, covering empty/nonempty arrays and mixed object/array leaves at 64/65/66; expect the 65/66 depth cases exit 2/`INPUT_INVALID`, while a 64-level schema-invalid manifest remains exit 1/`APPROVAL_INVALID`. Scope: bounded metadata-depth validation, retaining strict JSON/schema handling and synthetic trust fixtures; no limit increase or approval-policy bypass.

## C13 — NOT REAL as a correctness finding / severity none

Location: `tools/h1/syntax.py:128`, `tools/h1/parser.mjs:100`.

I reproduced material parsing cost, rather than accepting the hunter's machine measurements. Inputs used `''.join(f'v{i}=1  # type: ignore\n' for i in range(N))` after `def test_a():\n    assert 1 == 1\n`; the candidate appended `def test_b():\n    assert 2 == 2\n`. A separate cProfile pass for 200 Python comment-bearing assignments made 80,402 `_dump` calls; the peer-matching generator accounted for most parser cumulative time. Five alternating end-to-end guard runs per size, each comparing an existing file with one appended ordinary test, completed correctly with exit 0/no violations:

```text
C13-guard 200 comments bytes 4555 runs 5 median 0.496 range (0.485, 0.506) all_exit_0 True
C13-guard 400 comments bytes 9155 runs 5 median 1.721 range (1.716, 1.759) all_exit_0 True
```

Load at start was about 3 on 12 logical CPUs; the separate focused H1 control test process also ran during these observations. The profiled limiter is repeated AST dumping/peer scans, not a skipped or failed inspection; profiler time is excluded from the guard measurements. These are local cost observations, not an SLA or a claimed repository-wide speedup. I did not repeat the multi-gigabyte stress case. Neither the contract nor docs set a latency/RSS budget, and their explicit unsupported-resource refusal policy does not promise a particular memory envelope. REVIEW.md excludes performance findings without measurement against a stated budget. Thus the observed cost is an optimization opportunity, not a proven contractual failure or hang.

**CORRECTION INSTRUCTION, conditional on a later accepted performance requirement.** Establish the intended latency/RSS budget and runner conditions first. Then commit `test_guard_comment_heavy_input_meets_approved_budget`, with a fixed valid 1,000-comment Python/Node fixture and one ordinary test addition; expect exit 0, unchanged diagnostics, and completion within that approved budget. Scope: cache canonical AST/region identities and avoid repeated peer dumps while preserving Q02's exact association policy and all guard outcomes. Do not invent a numeric requirement during correctness review, increase input limits, truncate inspection or weaken comparison to improve timings.

## C14 — REAL / MINOR

Location: `tools/h1/syntax.py:193`.

Q15 requires every distinct path/line/rule violation, and AC6 uses the base-file lines for removed constructs. My base had three tests at definition lines 1, 4 and 7, each with an assertion on the next line. Keeping only the middle test, then replacing the complete file with empty valid source, produced:

```text
C14-multiple-removals guard 1 [(1, 'TEST_CHANGE'), (2, 'ASSERTION_CHANGE'), (8, 'ASSERTION_CHANGE')]
C14-whole-file guard 1 [(1, 'TEST_CHANGE'), (2, 'ASSERTION_CHANGE'), (5, 'ASSERTION_CHANGE'), (8, 'ASSERTION_CHANGE')]
```

The later missing test definitions lack their distinct `TEST_CHANGE` diagnostics even though each assertion receives one. The ordered-subsequence implementation stops old-unit reporting at `current` instead of reporting every violated unit. The failure exit is correct; completeness of required diagnostics is not.

**CORRECTION INSTRUCTION.** Reach: report each distinct removed/changed existing test unit on its base line, with complete assertion diagnostics, exact sorting and deduplication. Commit first `test_multiple_removed_tests_report_each_base_definition`, using the three-test fixture above; retaining only the middle test must include `TEST_CHANGE` at 1 and 7 plus assertion changes at 2 and 8. Empty/deleted file must include all three definition lines and all three assertion lines. Include independent-addition and reorder controls to preserve the ordered-structure policy. Scope: complete difference reporting; no relaxation of approval checks, no duplicate diagnostics and no invented candidate-file line numbers for removed units.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"validator","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"validator","vote":"NOT REAL","severity":"NONE","own_repro":true}
{"candidate":"C12","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C13","voter":"validator","vote":"NOT REAL","severity":"NONE","own_repro":true}
{"candidate":"C14","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
