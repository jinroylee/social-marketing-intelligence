# H5 decided points (do not re-report; say what is new if you bring new evidence)

1. Parallel pytest is NOT the default on this machine (owner decision 2026-11-25): the python stage runs serially; `--parallel` is opt-in with min(3, max(1, cpu_count // 4)) workers. Reason: connection resets through Docker Desktop's forwarder under parallel load. Documented in docs/development.md as a known limit; a native test PostgreSQL is the remedy.
2. AC1 and AC4 (15-minute target) are a documented known limit on this machine (serial run about 50 minutes with coverage).
3. Existing load-timing tests (A5/A7 isolation deadlines, test_metadata_fifo_refused_promptly) can fail under heavy parallel load; they are not edited.
4. tests/test_h1_round6.py::test_runner_forwards_flushed_output_before_child_exit has a ready-file race in the existing test (child writes the file before its PID); it is not edited.
5. Ruff: the S rule set has a per-file baseline for files existing at the base, plus one path-scoped entry for all tests ignoring S101 and S603 (decision H5-C5).
6. gitleaks is not added; pip-audit runs in CI only (spec and decision G1).
7. The statement "keep this public seam free of accounting imports" (smi_tasks/AGENTS.md) is not enforced by import-linter (decision H5-A7-Q4); I9 checks direct imports only (H5-A7-Q1); I10 and I11 as in the contract.
8. Edits to existing test files at the listed lines (tests/h1_support.py, tests/test_h1_integration.py, tests/test_h1_round6.py, tests/test_h3_docs_freshness.py, tests/test_h3_registries.py) and to pyproject.toml, tools/check.py, tools/h1/evidence.py, CI, tools/AGENTS.md, tools/h1/AGENTS.md, src/smi_runtime/AGENTS.md are approved for the owner's sign-off at close; do not report them merely as protected changes.
9. tests/conftest.py is unchanged by design; the per-worker database setup is the plugin tests/worker_databases.py (decision H5-B4).
10. The recorder (check_record) exits 1 at the guard until the owner's approval is installed; this is expected before sign-off.
