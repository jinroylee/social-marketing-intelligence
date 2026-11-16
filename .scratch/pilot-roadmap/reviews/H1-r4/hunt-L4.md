# H1 round 4 - lens L4 (contracts and drift) - findings

Review head `aca807d` (product files unchanged since `54bf323`). Probes ran in throwaway repositories under the session scratchpad (`.../scratchpad/l4/`), never inside the repo. Only `tools/check_test_integrity.py`, `tools/check_docs.py` and `ruff` were run against the repo, read-only.

Result: 3 candidate findings (all MINOR). Everything else in the L4 scope (listed below under "Probes with no finding") agreed.

---

## H1-R4-L4-1 - doc-drift - MINOR

**Where.** `implementation-roadmap/gap-analysis.md:29` and `:48`. Same text in the generator source `implementation-roadmap/source/gap-analysis.md.tmpl:29` and `:48`.

**Doc text.**
- Line 29: "`tools/check.py` runs pytest with `--maxfail=1`".
- Line 48: "The shared check runs pytest with `--maxfail=1`."

Both are present-tense statements about the shared check. Both sentences were true at baseline `4403f6c`.

**Code at the head.** `tools/check.py:95-96` runs `-m pytest -q --tb=short --maxfail=0 --continue-on-collection-errors`.

The H1 requirement (spec Requirement 4, AC10) removed `--maxfail=1`. `docs/development.md:52` was updated for this, but the roadmap pages were not.

The rows also say "Historical planning evidence", but only about the inherited run's results. The statement about what `tools/check.py` runs is not marked historical. The `maxfail=1` words in `implementation-roadmap/plan.json` and `specs/01-stable-verification-clock.md` describe the S01 scope and are not affected.

**Reproduction.**
```
$ git grep -n -e '--maxfail=1' -- implementation-roadmap/gap-analysis.md tools/check.py
implementation-roadmap/gap-analysis.md:29:| Test baseline | [tools/check.py](../tools/check.py) runs pytest with `--maxfail=1`; ...
implementation-roadmap/gap-analysis.md:48:The shared check runs pytest with `--maxfail=1`. As historical planning evidence, ...
$ git grep -n -e 'maxfail' tools/check.py
tools/check.py:96:        '--maxfail=0', '--continue-on-collection-errors'], cwd=root))
```

**All instances.** `implementation-roadmap/gap-analysis.md:29`, `:48`; `implementation-roadmap/source/gap-analysis.md.tmpl:29`, `:48`.

**Not previously decided.** H1-R1-C8 covered `docs/development.md:48`, README and user-guide. Neither mentions the roadmap pages.

---

## H1-R4-L4-2 - registry-drift - MINOR

**Claim.** The guard reports the generic `TEST_CHANGE` rule next to the specific `ASSERTION_CHANGE`, `EXCEPTION_GUARD_CHANGE` or `PARAMETER_CHANGE` rule for the same edit. The contract expects the specific rule. Because approvals are rule-scoped (AC5, Q14), approving only the named specific rule does not clear the change.

**Contract text.**
- R01-R07, R26, R37: edit an assertion; expected `ASSERTION_CHANGE`.
- R27: remove `pytest.raises` gives `EXCEPTION_GUARD_CHANGE`, narrow parametrization gives `PARAMETER_CHANGE`, delete `def test_case` gives `TEST_CHANGE`, "respectively".
- R60: "Exit 1 TEST_CHANGE (or more-specific assertion rule)".
- R32 (as replaced by N1): "An exact trusted approval covers the one changed assertion; first invocation exit 0".
- AC5: "Approval applies only to its exact covered changes ... may cover any listed rule".

**Actual.** `tools/h1/syntax.py:differences()` emits the unit-level `TEST_CHANGE` for the enclosing function, class or decorated unit, in addition to the structural rule. `tools/h1/guard.py:60-61` then requires a separate grant for each rule.

**Reproduction.** Run through `tests/h1_support.py::Repo` with `PYTHONDONTWRITEBYTECODE=1`, on the synthetic repo `tests/test_case.py = "def test_case():\n    assert x == 1\n"`. The probe script is `.../scratchpad/l4/appr.py`.
```
unapproved                     [(1, 'TEST_CHANGE'), (2, 'ASSERTION_CHANGE')]     # assert x == 1 -> assert x == 2
ASSERTION_CHANGE-only approval [(1, 'TEST_CHANGE')]                              # still refused
raises removed                 [(2, 'TEST_CHANGE'), (3, 'EXCEPTION_GUARD_CHANGE')]
param narrowed                 [(2, 'PARAMETER_CHANGE'), (3, 'TEST_CHANGE')]
```
CLI example, `assert 1 == 1` -> `assert 1`, `--base HEAD~1 --head HEAD`:
```
"tests/test_a.py":1: TEST_CHANGE: ...
"tests/test_a.py":2: ASSERTION_CHANGE: ...
rc=1
```
R81 expects exactly two diagnostics ("ASSERTION_CHANGE and SUPPRESSION_ADDED once each") for assertion weakened plus type-ignore on the same line. The guard emits a third, `TEST_CHANGE`. `tests/test_h1_guard.py` checks only set inclusion (`<=`, `in`) and its approval helper defaults to `rules=RULES`, so none of the tests exercise a rule-specific approval.

**Caveat.** AC2 also says "Existing executable test-body ... edits also require approval", which supports a TEST_CHANGE for body edits in general. R60's "(or more-specific assertion rule)" and the exact outputs in R01/R26/R27/R37/R81 read as replacing it. The contract does not say which reading is right. The accepted H1-R3-C5 fix ("rule-scoped assertion/exception diagnostics") points to the specific-rule reading.

---

## H1-R4-L4-3 - doc-drift / registry-drift - MINOR (low confidence, edge of the closed scope)

**Contract (clause 5).** "Detect direct `sys.exit`, `os._exit`, `raise SystemExit`, `os.exec*` ... Inspect module/class conditional branches, decorators, bases/metaclass expressions, annotations, defaults and class fields/static blocks."

**Doc (`docs/development.md`, termination row).** "Module/class branches, decorators, bases/metaclasses, annotations/defaults and class fields/static blocks are inspected conservatively, including the listed sites nested in functions".

**Actual (`tools/h1/syntax.py:executed`).** Termination is recognized only on `ast.Call` nodes, and `headers()` covers only def and class headers. Sites that the closed list names but the code skips (the guard prints only `comparison ...`, rc 0, no violation; the base file has `import os/sys/pytest` and a passing test):

| probe | source added | result |
| --- | --- | --- |
| d11 | `def f():\n    g = lambda x=sys.exit(): 1` (lambda default nested in a function) | not flagged |
| e1 | `@sys.exit\ndef f(): pass` (bare decorator, applied at definition) | not flagged |
| e2 | `class K(metaclass=sys.exit): pass` (bare metaclass expression) | not flagged |

**Controls in the same run that are flagged.**
- d1: `def f():\n    def inner(x=sys.exit()): pass`, TEST_CHANGE at line 8.
- d10: module-level `lambda x=sys.exit(): 1`, TEST_CHANGE at line 7.

So a `def` default nested in a function is detected, while a lambda default at the same depth, with the same listed "defaults" site, is not. Bare `sys.exit` references at the listed decorator and metaclass sites are also not detected, though the call form is.

**Caveat.** Under D6/E2 a new mechanism is not required. These are reported only because the doc states "the listed sites nested in functions" without qualification. If the product owner reads "decorators/metaclass" as call-expressions only, the doc should say so. The JS equivalents (parameter defaults, `static {}` blocks, class fields, computed keys, `extends` clauses, destructured and computed `process` aliases) all passed.

---

## Probes with no finding

- **Docs against code.**
  - Protected-path list: `git_inputs.protected()` matches `docs/development.md:257` and `tools/AGENTS.md`, including `pytest.toml` and `.pytest.toml` added in round 3.
  - Rule IDs in `common.RULES` match the docs, AGENTS files and contract; `CHECK_FAILED`, `DIRTY_TREE` and `RECORD_INVALID` are emitted only by the recorder.
  - The `OVERRIDES` tuple matches Q21's seven variables. `SANITATION` is `h1-runner-overrides-v1` as documented.
  - The `STAGES`, `PYTHON` and `NODE` registries in `evidence.py` match the stage names `tools/check.py` emits, in order.
  - The index-row shape (`INTERIM_FIELDS`) matches the existing tracked `index.jsonl` rows (4 of 4).
  - Acorn 8.15.0 matches `tools/package.json`, `package-lock.json` and the installed module; `ecmaVersion` 2022 with module and script modes as documented.
  - CI workflow (`fetch-depth: 0`, `npm ci --prefix tools --ignore-scripts`, `python -m tools.h1.ci`, `SMI_CHECK_BASE`) matches `docs/development.md:17-21`.
  - `README.md` and `docs/user-guide.md` match the guard prerequisites.
  - `tools/CLAUDE.md` and `tools/h1/CLAUDE.md` are relative symlinks to `AGENTS.md`.
  - `uv run --locked python tools/check_docs.py` passed; `ruff check src tests tools` passed.
- **CLI contract.**
  - `--base ''`, `SMI_CHECK_BASE=''`, `--base -x`, a tree revision and the abbreviated `--ba` all exit 2 INPUT_INVALID.
  - `--head` alone uses the env or `HEAD~1` base; an explicit base wins over the env.
  - `check_record.py` rerun hint paths agree with the round-3 doc text.
- **Round-3 corrections (regression sweep).**
  - R103: `unittest.async_case` via named import, module alias and mixin; `_pytest.outcomes` star (skip, Skipped, xfail); `unittest.case` star (skipIf, SkipTest, expectedFailure, skipUnless, skip). All SUPPRESSION_ADDED. `from unittest.async_case import *` is not in the finite table and is correctly not resolved.
  - R102: baseline-owner writes in added bodies (`os.environ[...]`, `CONFIG[...]=`, `del CONFIG[...]`, `setattr(helper,...)`, `helper.x=`) give TEST_CHANGE. Local owners and `CONFIG.update(...)` are clean.
  - R94/R97: repeated imports, constants and `except ImportError` fallback in existing and new files are clean.
  - R98, R95 and the round-2 replacement forms (`def`/`class`/`for`/`with`/import-as rebinding of `pytest`, `__test__`, `sys.exit`, `sys.modules`, `importlib.reload`, attribute and dunder-dict writes, `setattr`/`del` on test class) all refused.
  - Node suppression forms (calls, options in position 0 and 1, context `skip`/`todo`/`runOnly`, computed and destructured members, namespace import, alias) all flagged. `{skip: false}` is clean.
