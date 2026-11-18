# H2 acceptance blocker (found by the coordinator during provisioned acceptance, 2026-11-18)

## H2-A1 — BLOCKER — every real managed run refuses `unavailable` before the child starts

Observed (layout /Users/makinarocks/smi-h2, provisioned databases, candidate 7238df5, base b662c7a):
- `tools/accept_role_worktrees.py --layout ... --base b662c7a... --sha 7238df5...` → `{"code": 1, "complete": false}`; both runs `{"origin": "tool", "status": "unavailable", "code": 1}` with successful lock_probe receipts (three acquisitions true, fourth_review false, cleanup true). Evidence: reviews/H2-accept/attempt-1-evidence.json.
- Minimal repro: `uv run --locked python tools/manage_role_worktrees.py run --layout /Users/makinarocks/smi-h2 --role review --run-id probe-1 -- true` → `{"origin": "tool", "status": "unavailable", "code": 1}`, exit 1. Afterwards `outputs/review/<gen>/runs/probe-1/` exists and contains only `bytecode/` (stdlib .pyc of the helper interpreter); no stdout.log/result.json/events.jsonl.

Mechanism as observed: execution.run sets `PYTHONPYCACHEPREFIX=<output>/bytecode` in the managed env, then `starting_pool` launches the real database helper (database.py, `subprocess.Popen([sys.executable, ...])`) with that env; the helper writes bytecode under `<output>/bytecode`, creating `<output>`; then `output.mkdir(parents=True)` raises FileExistsError → path_refusal → `unavailable`. Controlled unit pools never start a real interpreter, so the suite stays green.

CORRECTION INSTRUCTION: a real managed run (and therefore acceptance) must reach the child with a real database helper started under the managed environment. The helper must not create or write anything inside the run's output directory before the tool creates it (and the helper's own bytecode/caches must stay out of the source tree and out of other runs' outputs). Keep all existing behaviour: `run_id_used` still refuses a genuinely pre-existing run directory; pre-child output failures still release unstarted ownership; receipts unchanged. The regression test must fail on the current head through a real interpreter subprocess honouring PYTHONPYCACHEPREFIX (not a controlled pool that skips the launch), with no real database.

---
# Acceptance attempt 2 (2026-11-18 19:33–20:08, candidate c8203e1 = product tree of c2adbd1, base b662c7a)

Result `{"code": 1, "complete": false}`; both reader children ran the full check (origin child, code 1); `overlap_witness` null. Evidence: attempt-2-evidence.json, attempt-2-{review,validator}-{failures.log,events.jsonl,result.json}. Review: 5 failed / 3056 passed (2069 s). Validator: 6 failed / 3055 passed (2086 s). The same suite is green in the full writer record at 8a2d6c9 (3061 passed).

## H2-A2 — BLOCKER — the default H2 suite fails inside a managed reader run

`tests/test_role_worktrees.py::test_R70_R116_acceptance_evaluator_uses_full_commands[None|overlap|child|counts|stage]` fails in both managed reader runs (see the failures logs): the controlled child asserts `all(k not in os.environ for k in ('PYTEST_ADDOPTS', 'PYTEST_PLUGINS', 'PYTEST_DISABLE_PLUGIN_AUTOLOAD', 'PYTHONPATH', 'PYTHONHOME', 'NODE_OPTIONS', 'NODE_PATH'))` and fails; then `KeyError: 'log_sha256'` / `Refused: unavailable`. Passing in the writer record and failing under `manage_role_worktrees.py run` means the test (or the code it drives) depends on the ambient environment that the managed run itself supplies (e.g. its PYTEST_ADDOPTS cache redirect).

CORRECTION INSTRUCTION: the complete default suite must pass both in the clean full writer checkout and inside a managed reader run (`manage_role_worktrees.py run ... -- uv run --locked python tools/check.py --base ...`). Find every H2 test whose outcome depends on inherited managed-run environment and make it hermetic (or fix the product code if it, not the test, is wrong). Do not weaken assertions about what managed children may inherit. Regression: a test that runs the affected test logic under an outer environment equal to a managed run's (PYTEST_ADDOPTS, PYTHONPYCACHEPREFIX, UV_* and RUFF_CACHE_DIR redirects set) and fails on the current head.

## H2-A3 — BLOCKER — the overlap witness can never match a real managed pytest

`python_witness` (tools/role_worktrees/acceptance.py:39) requires process args to start with `<environment>/bin/python -m pytest `. Real runs start `uv run --locked python tools/check.py`, whose `sys.executable` is `<environment>/bin/python3`; check.py launches `[sys.executable, '-m', 'pytest', ...]`, so ps shows `.../environments/<role>/<gen>/bin/python3 -m pytest -q --tb=short ...` (observed during attempt 2 for both roles). In that environment `bin/python3 -> python` and `bin/python -> /opt/miniconda3/bin/python3`. Result: `overlap_witness: null` even though both pytest processes ran concurrently for ~34 minutes, so acceptance cannot complete.

CORRECTION INSTRUCTION: the witness must recognise the actual managed pytest process for each role (the interpreter of that role's environment under any of its names, e.g. python/python3/python3.X, without accepting interpreters outside the role's environment or non-pytest processes) while keeping every other witness condition (same run_id, two process groups, open python frames, live re-observation). Regression: drive `python_witness` against a real child started as `<env>/bin/python3 -m pytest` (and as `python`) and show it is null on the current head.

## H2-A4 — PRODUCT DECISION / PRE-EXISTING — load-sensitive operational review test

`tests/test_operational_reviews.py::test_record_holds_full_input_policy_through_its_commit[recommendation]` failed in the validator run only (`AssertionError: source policy mutation escaped the review commit`, line 403). The test shares one 5-second deadline between waiting for the commit pause and observing the blocked mutation; the two reader suites ran concurrently on one machine (each ~34 min vs. a single-run record). The test was last changed in b677363 (2026-11-08) and is present at b662c7a (PRE-EXISTING). Routed to the Answerer: fix in H2 or not.
