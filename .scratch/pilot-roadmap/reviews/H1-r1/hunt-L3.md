# H1 review round 1 — hunt L3 (composition and regression)

Review head eb4b625; baseline 4403f6c. Probes ran from synthetic temporary Git repositories (deleted afterwards) and focused pytest runs; the real trust store was never touched; no full-suite rerun.

## H1-R1-L3-1 — BLOCKER — behaviour-change / composition-order: the shared check exports SMI_CHECK_BASE into its own pytest stage, and 23 of the new H1 tests fail under it

- Location: `tools/check.py:58` (`os.environ['SMI_CHECK_BASE'] = result.base`), `tools/h1/events.py:31` (`Popen(command, cwd=cwd, ...)` inherits that environment), `tools/h1/recording.py:205` (`env['SMI_CHECK_BASE'] = selected` for the recorded child), `.github/workflows/checks.yml:45` (CI exports it for the whole step). Failing tests: `tests/test_h1_record.py` (22 tests) and `tests/test_h1_integration.py::test_R44_R57_real_collectable_failures_survive_collection_error_and_inherited_subset`. They call `record(repo.path, launch=...)` without `base`, which resolves `SMI_CHECK_BASE` (`tools/h1/git_inputs.py:56`) inside a synthetic repository that does not contain the host repository's SHA.
- Expected: AC6/AC9/R38 and docs/development.md ("Nested shared-check invocations retain the resolved baseline"; the python stage runs every collectable test): the guarded shared check, the recorded full run and CI complete the pytest stage green when the tree is approved and healthy. The 1432-pass evidence in H1-evidence was produced by `pytest` run directly (variable unset), not through `tools/check.py` or `tools/check_record.py`; the interim recorder stopped at the guard, so no run through the real entry point ever executed the new tests with the variable that entry point itself sets.
- Actual: with the variable set to a real commit SHA of this repository (what check.py, the recorder and CI export), the H1 tests fail with `tools.h1.common.Invalid` from `resolve_base`. A green `tools/check.py` or `tools/check_record.py` run is therefore not achievable even after product-owner approval (the recorded run would end CHECK_FAILED with python failures; CI fails).
- Reproduction (literal):

```
$ B=$(git rev-parse 4403f6c)    # 4403f6cf6310de88da5a727e5bdeee3afec0cfc2
$ SMI_CHECK_BASE=$B .venv/bin/python -m pytest -q --tb=line -p no:cacheprovider tests/test_h1_record.py tests/test_h1_integration.py
FAILED tests/test_h1_record.py::test_R18_R22_R43_record_fields_hash_and_label
FAILED tests/test_h1_record.py::test_R43_R82_failed_child_counts_and_exit
FAILED tests/test_h1_record.py::test_R46_R34_guard_failure_not_run_and_unknown_diagnostic
FAILED tests/test_h1_record.py::test_R48_R92_changed_source_and_R56_trust
FAILED tests/test_h1_record.py::test_R50_R58_R90_latest_failure_reuse_and_concurrency
FAILED tests/test_h1_record.py::test_R93_environment_overrides_are_not_forwarded
FAILED tests/test_h1_record.py::test_R58_interrupted_recorder_releases_lock
FAILED tests/test_h1_integration.py::test_R44_R57_real_collectable_failures_survive_collection_error_and_inherited_subset
(+15 more in the same two files)
23 failed, 9 passed in 9.84s

$ env -u SMI_CHECK_BASE .venv/bin/python -m pytest -q --tb=line -p no:cacheprovider tests/test_h1_record.py
29 passed in 9.13s

$ SMI_CHECK_BASE=$B .venv/bin/python -m pytest -q --tb=short -p no:cacheprovider tests/test_h1_record.py::test_R93_environment_overrides_are_not_forwarded
tests/test_h1_record.py:250: in test_R93_environment_overrides_are_not_forwarded
    code,_,path=record(repo.path,launch=launched())
tools/h1/recording.py:177: in record
    selected = resolve_base(repo, base)
tools/h1/git_inputs.py:58: in resolve_base
    return commit(repo, selected)
E   tools.h1.common.Invalid
1 failed in 0.35s
```

- Instances: all `tests/test_h1_record.py` tests that call `record(...)` without an explicit base (22 fail; 37 call sites; the 7 that pass do not resolve a default base), plus `tests/test_h1_integration.py:56`. `tests/test_h1_guard.py` and `tests/test_repository_checks.py` are not affected (they set or delete the variable).

## H1-R1-L3-2 — MAJOR — behaviour-change: a green run whose pytest summary mentions warnings cannot be recorded valid (R87 unmet)

- Location: `tools/h1/evidence.py:81` (summary regex accepts only passed/failed/errors/skipped/xfailed/xpassed/deselected terms) and `:74-92` (`python_counts` returns `None`).
- Expected: contract R87 / G28 (AC9): "Terminal output includes xpassed/deselected/cancelled, warnings, no tests ... Parse framed terminal summaries". A completed run with warnings must keep its counts. The row map points R87 at `test_python_summary_cases`, `test_invalid_full_success`, `test_R86_bounded_byte_stream_and_R87_nested_output`; none contains a warnings summary (`git grep -i warning eb4b625 -- tests/test_h1_record.py tests/h1_support.py` is empty).
- Actual: real pytest 9.1.1 prints `1 passed, 1 warning in 0.00s` for a test that raises a DeprecationWarning; the recorder marks the Python stage `unparseable`, counts become null, `valid=False`, so the recorder returns RECORD_INVALID (exit 2) for a fully green exit-0 run. For a failing run with warnings the failed/error counts are dropped (nulls) although the record is "valid" (nonzero exit), contradicting AC9 (all failures in the counts). One dependency deprecation warning in the 1400-test suite makes success unrecordable.
- Reproduction (literal):

```
$ cat test_w.py     # def test_a(): warnings.warn("careful", DeprecationWarning); assert True
$ .venv/bin/python -m pytest -q --tb=short --maxfail=0 --continue-on-collection-errors -p no:cacheprovider 2>&1 | tail -2
-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
1 passed, 1 warning in 0.00s

$ python -c 'from tools.h1.evidence import python_counts; ...'
'1432 passed in 986.09s (0:16:26)' {'passed': 1432, 'failed': 0, 'errors': 0, 'skipped': 0, 'xfailed': 0, 'xpassed': 0, 'deselected': 0}
'1432 passed, 2 warnings in 986.09s (0:16:26)' None
'3 failed, 1429 passed, 1 warning in 5.0s' None
'4 passed, 2 subtests passed in 1.0s' None

$ (tools.h1.evidence.outcomes over a synthetic framed log with all seven stages, child exit 0)
'1432 passed in 986.09s (0:16:26)\n' -> {'python': 'completed', 'node': 'completed'} valid= True 1432
'1432 passed, 1 warning in 986.09s (0:16:26)\n' -> {'python': 'unparseable', 'node': 'completed'} valid= False None
```

- Instances: `python_counts` is the only Python parser; every summary with a `warning(s)` (or pytest 9 `subtests passed`) term is affected.

## H1-R1-L3-3 — MAJOR — behaviour-change: CI baseline from `github.event.before` makes the first push of a new branch fail closed

- Location: `.github/workflows/checks.yml:45` (`SMI_CHECK_BASE: ${{ github.event.pull_request.base.sha || github.event.before }}`; triggers are `push` and `pull_request`).
- Expected: contract Q11 ("CI must ... provide a valid explicit baseline where needed") and docs/development.md ("CI fetches history and supplies its event baseline"). Before H1, CI ran `tools/check.py` for every push with no git/base dependency.
- Actual: on a push that creates a branch GitHub sets `before` to forty zeros, which is not a commit, so the guard returns exit 2 INPUT_INVALID before any other stage and the CI job fails (likewise for a force push whose previous tip is absent from the fetched history). The zero-SHA `before` for branch creation is GitHub's documented behaviour; the guard's rejection is demonstrated locally.
- Reproduction (literal, synthetic repo):

```
$ SMI_CHECK_BASE=0000000000000000000000000000000000000000 tools/check_test_integrity.py --repo <synthetic>
comparison base=unresolved head=working-tree-and-index
"<git>":1: INPUT_INVALID: Restore the change or request exact product-owner approval; agents cannot grant it.
exit=2
$ tools/check_test_integrity.py --repo <synthetic>      # default HEAD~1, two commits
comparison base=64b0c229e6675d8f5cf0aa9e4459116581e6ea77 head=working-tree-and-index
exit=0
```

## H1-R1-L3-4 — MINOR — doc drift: docs/development.md still says the shared check keeps bounded failure output

- Location: `docs/development.md:48` (unchanged sentence under "Complete failure inventory"): "The shared check keeps its bounded failure output for routine local and CI verification."
- Expected: docs match code (CLAUDE.md; REVIEW.md docs-drift class). H1 removed `--maxfail=1` from the shared check (`tools/check.py:95-96`: `--maxfail=0`, `--continue-on-collection-errors`) and rewrote line 12 of the same file ("runs every collectable pytest test").
- Actual: line 48 contradicts line 12 and the code.
- Reproduction:

```
$ git show eb4b625:docs/development.md | grep -n "bounded failure output"
48:Retain every failing node ID and classify it as clock-aging or another defect. The shared check keeps its bounded failure output for routine local and CI verification.
$ git show eb4b625:tools/check.py | grep -n maxfail
96:        '--maxfail=0', '--continue-on-collection-errors'], cwd=root))
```

- Same class, further instances: README.md "Verify" section and docs/user-guide.md section 25.1 describe the shared command's stages without the integrity guard, the `npm ci --prefix tools --ignore-scripts` prerequisite or the base requirement (a single-commit or shallow clone now exits 2).

## H1-R1-L3-5 — MINOR — behaviour-change: rebinding a module-level name in a brand-new test file is reported TEST_CHANGE

- Location: `tools/h1/syntax.py:198` (`new_bindings[value] > max(1, old_bindings[value])` also applies when the old side is empty).
- Expected: docs/development.md ("Independent additions ... remain allowed"; duplicate/rebound existing bindings need review) and the contract syntax section ("newly added code rebinding a known existing assertion/test binding requires approval"). A new file has no existing binding.
- Actual: a new test or helper file that assigns the same module-level name twice (as the repository's own `tests/support/clock.py` does) is refused, so such a file cannot be added without product-owner approval.
- Reproduction (literal, synthetic repo with tests/test_new.py added):

```
import os
import os
try:
    import tomllib
except ImportError:
    tomllib = None
x = 1
x = 2
def test_n():
    assert x == 2

$ tools/check_test_integrity.py --repo . --base base
"tests/test_new.py":1: TEST_CHANGE: ...
"tests/test_new.py":2: TEST_CHANGE: ...
"tests/test_new.py":8: TEST_CHANGE: ...
"tests/test_new.py":9: TEST_CHANGE: ...
exit=1

$ (differences(EMPTY, syntax(f)) over every tracked tests/ source file)
71 1
('tests/support/clock.py', [(7, 'TEST_CHANGE'), (10, 'TEST_CHANGE')])    # SESSION_BASE bound at lines 7 and 10
```

- Instances: any new file or added module-level constant assigned twice; `tests/support/clock.py` is the only current file with the pattern (copying, moving or splitting it hits the rule).

## Probes that found no defect
- Adding an import plus a new test to an existing Python file; a new test appended to `tests/client/api.test.mjs`; a new `.test.mjs` with a reassigned `let`; `try/except ImportError` fallback in a new file: all exit 0.
- `tools/check.py --static --base HEAD` run as a script: guard, Ruff, docs, client catalog and 49 Node tests ran in order (`ℹ pass 49`, `ℹ fail 0`).
- `check_record --base` forwards `--base selected` to the child; explicit `--base` overrides `SMI_CHECK_BASE`; guard-first order matches R38.
