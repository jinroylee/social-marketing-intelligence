# H1 round 3 — hunt L4 (contracts and drift)

Review head: bfa2fa8. Probes ran in a detached worktree of bfa2fa8 (outside the repo) against synthetic git repos; the
repository was not modified. No database test, live call or trust-store write was made.

Result: 3 findings (H1-R3-L4-1 MAJOR, H1-R3-L4-2 MINOR, H1-R3-L4-3 MINOR).

## H1-R3-L4-1 — pytest.toml / .pytest.toml gate configuration is not protected
- Tag: registry-drift (spec-intent). Severity: MAJOR.
- Location: `tools/h1/git_inputs.py:143-151` (`protected()`); the same list is documented at `docs/development.md:255`.
  Not in the 4b9fcdf..bfa2fa8 diff; present since the ticket baseline range, found under the accepted spec-intent class.
- Expected: AC4 "Protected configuration includes ... pytest gate settings"; Q06/N2 protect the gate-config files so that
  a diff cannot change which tests the shared check runs; R70/G11 "add alternate gate config" -> exit 1 PROTECTED_CHANGE.
  The code list covers pytest.ini, .pytest.ini, tox.ini, setup.cfg, ruff.toml, .ruff.toml and the pyproject subtrees.
- Actual: the locked pytest (uv.lock: pytest 9.1.1) also reads root `pytest.toml` and `.pytest.toml` (precedence:
  pytest.ini, .pytest.ini, pytest.toml, .pytest.toml, pyproject.toml, tox.ini, setup.cfg). Neither name is in
  `protected()`, so adding one is an unapproved, unreported change of the gate; the guard exits 0.
- Reproduction (literal):
  - Guard, synthetic repo, base = one test, candidate adds the file (same content for each name):
    `pytest.toml (0, [])`, `.pytest.toml (0, [])`, control `pytest.ini (1, [('pytest.ini', 1, 'PROTECTED_CHANGE')])`,
    control `conftest.py (1, [('conftest.py', 1, 'PROTECTED_CHANGE')])`.
  - Effect on pytest 9.1.1 with a `pyproject.toml` that has `[tool.pytest.ini_options] testpaths=["tests"]`, a root
    `.pytest.toml` containing `[pytest]` / `addopts = ["--ignore=tests"]`, and one failing test:
    `no tests ran in 0.00s` (pytest picks `.pytest.toml` over pyproject). With `addopts = ["-k","nomatch"]` in
    `pytest.toml`: `1 deselected in 0.00s`. `--ignore=<one failing file>` while other tests still run removes that file
    from the run with a green exit: it is not counted as deselected, so the recorder's deselected/zero-collected
    checks (evidence.py outcomes) do not catch it either.
- Instances: `pytest.toml`, `.pytest.toml` (root). Nothing else found in the pytest/ruff discovery order
  (ruff.toml/.ruff.toml/pyproject are covered).

## H1-R3-L4-2 — closed-scope star-import table omits the listed `_pytest.outcomes` (and `unittest.case`) modules
- Tag: registry-drift. Severity: MINOR (lower confidence: depends on reading "known pytest/unittest star imports").
- Location: `tools/h1/python_names.py:7-9` (`STARS` has keys `pytest` and `unittest` only); consumer
  `tools/h1/syntax.py:83-84` (`is_api`) and the skip-name set at `syntax.py` (`'_pytest.outcomes.skip'`, `Skipped`, `xfail`).
- Expected: contract "Closed additive detection scope" clause 1 (known pytest/unittest star imports) with clause 2, whose
  Python API set explicitly lists `_pytest.outcomes.skip`, `Skipped`, `xfail`; docs/development.md:230 and the table row
  "Python suppression" repeat that set. A skip spelled through a star import of a module the contract lists is then
  unrecognised although the same names via `from _pytest.outcomes import skip` are recognised (the two registries disagree).
- Actual (guard on synthetic repos; base has one passing test, candidate adds `test_b`):
  - `from pytest import *` + `skip("x")` -> exit 1 SUPPRESSION_ADDED (control).
  - `from _pytest.outcomes import skip` + `skip("x")` -> exit 1 SUPPRESSION_ADDED (control).
  - `from _pytest.outcomes import *` + `skip("x")` -> `(0, [])`; same with `raise Skipped("x")` -> `(0, [])`.
  - `from unittest.case import *` + `@skip("x")` -> `(0, [])` (`import unittest.case as uc; @uc.skip` is detected).
- Note: contract D6 forbids adding mechanisms for a new evasion example; this is raised only because the omitted module is
  one the closed API list itself names. Drop if the Answerer reads "known star imports" as exactly pytest and unittest.

## H1-R3-L4-3 — recorded-run reuse cannot occur in this repository because `check-records/index.jsonl` is tracked
- Tag: doc-drift / behaviour-change (contract integration). Severity: MINOR.
- Location: `tools/h1/recording.py:34-47` (`clean`: any non-`??` status entry -> not clean) and `recording.py:66,260`
  (`_append_index` rewrites `index.jsonl`); docs `docs/development.md:261-267` ("Reuse only the latest completed matching
  attempt", "first repository-recorder attempt appends its new entry while retaining that index byte prefix");
  `tools/AGENTS.md:15` ("Reuse latest matching evidence").
- Expected: AC7/R50/R58/R90: a default request for a clean SHA with a matching valid (or valid failed) record reuses it
  without a child. Q17 makes tracked artifact modification DIRTY_TREE.
- Actual: at bfa2fa8 `.scratch/pilot-roadmap/harness/check-records/index.jsonl` is a tracked file
  (`git ls-files .scratch/pilot-roadmap/harness/check-records | grep index` -> the index). Every schema-1 attempt rewrites
  it, so the working tree is dirty immediately after the first recording and the next default request returns
  `DIRTY_TREE` (exit 2) instead of reusing; committing the evidence changes HEAD, so the recorded SHA is no longer the
  requested one. The unit tests hide this because their synthetic repos leave the index untracked.
- Reproduction (synthetic repo with tracked, initially empty `.scratch/pilot-roadmap/harness/check-records/index.jsonl`,
  controlled child from tests/h1_support):
  `first : (0, 'RECORDED')` ; `git status --porcelain` -> ` M .scratch/pilot-roadmap/harness/check-records/index.jsonl`
  plus `??` artifacts ; `second: (2, 'DIRTY_TREE')`.
- Impact: documented reuse/serialization behaviour is unreachable in the real repository; reuse needs either an untracked
  index or a documented step (the docs do not say that committing artifacts forfeits reuse). Decide whether this is
  intended under Q17; if so the docs should say reuse applies only while the index stays untracked.

## Probes run with no candidate (agreement confirmed)
- Rule/status registry: every literal emitted in tools/ (`ASSERTION_CHANGE`, `EXCEPTION_GUARD_CHANGE`, `PARAMETER_CHANGE`,
  `TEST_CHANGE`, `SUPPRESSION_ADDED`, `BROAD_EXCEPT_ADDED`, `PROTECTED_CHANGE`, `APPROVAL_INVALID`, `INPUT_INVALID`,
  `DIRTY_TREE`, `RECORD_INVALID`, `CHECK_FAILED`) matches `common.RULES`, docs/development.md:224/275 and tools/AGENTS.md.
  Recorder success statuses `RECORDED`/`REUSED` are undocumented (not a drift of stated behaviour).
- Stage registry: check.py emits guard, lint, docs, client_catalog, node, database, python; evidence.STAGES has the same
  order; frame kinds start/end/finish are consistent.
- CLI: `--ba`, `--rep`, `--stat`, `--base` with no value, `--base=` (empty), dash-leading, `--approval-ref` all exit 2 or
  1 as documented; `--head --base` works; docs flag list matches argparse (hidden `--events-file`, `--approval-ref`, `--repo`
  undocumented by design).
- Docs vs code spot probes, all agree: comprehension/JS block locals do not rebind; loop/with/walrus targets do; equivalent
  imports; except-ImportError fallback; global write; class member/`__dict__`/`vars()`/setattr/sys.modules/reload writes;
  `__test__` module/class/function; 27 Python termination sites and 8 JS termination/class-field/default forms;
  Node skip/todo/only/runOnly forms including aliases, namespace, require, destructured and computed members;
  protected-path list (incl. .gitignore, tools/h1/, harness paths); Acorn 8.15.0 in package.json, lock, docs and AGENTS;
  tools/h1/CLAUDE.md is a relative symlink (mode 120000) to AGENTS.md; CI workflow vs docs (fetch-depth 0, `npm ci`,
  `tools.h1.ci`); pytest flags `--maxfail=0 --continue-on-collection-errors` vs docs; README/user-guide guard text.
- Considered, not raised: bare `assert`/`assert/strict` import aliases give TEST_CHANGE without ASSERTION_CHANGE on a
  weakened assertion (no existing test file uses that spelling; exit code still 1); `except ... as x` and `match` captures
  rebinding a baseline name are not in the closed list (D6).
