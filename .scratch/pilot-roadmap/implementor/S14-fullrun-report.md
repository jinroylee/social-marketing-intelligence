# S14 final full run: test evidence for the sign-off pack

- Ticket: S14-fullrun. Role: implementor. Generation: `1a05a042635841a6b68b635b5f453d4c`.
- Head SHA under test: `813f157114a85f9a0d7e0411eb536fd2e11f9a78`. It was reached by `git merge --ff-only coord/pilot-roadmap` from a clean worktree.
- No file under `src/`, `tests/`, `docs/` or `tools/` was changed. There was no guard run, no `check_record.py` and no holdout tests.
- Lessons applied:
  - IMPLEM-003: run through the shared entry points, so the Python suite ran under `dbtest_lock.sh --managed`.
  - IMPLEM-007: run real commands and keep the figures, so every number below comes from the logs that are named.

Evidence directory (outside the repository): `/Users/makinarocks/smi-h2/outputs/implementor/1a05a042635841a6b68b635b5f453d4c/dispatches/S14-fullrun/`. In it:

| File | Contents |
| --- | --- |
| `full.log` | Python suite. The last two lines are `exit` and `wall`. |
| `junit.xml` | junit XML of the Python suite. |
| `node.log` | Node tests of the client. |
| `static.log` | ruff, mypy, lint-imports, check_docs and check_client, with an `exit … wall …` line after each one. |

## Summary

| # | Command | Exit | Run ID | Passed | Failed | Errors | Skipped | Wall | Test time |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Python suite (serial, managed lock) | 0 | `implementor-20261214180643-84648` | 6439 | 0 | 0 | 0 | 6117 s | 6114.04 s (1:41:54) |
| 2 | `node --test tests/client/*.test.mjs` | 0 | n/a (no database) | 160 | 0 | n/a | 0 (cancelled 0, todo 0) | 3 s | 2584.7 ms |
| 3a | `uv run --locked ruff check src tests tools` | 0 | n/a | All checks passed | | | | 0 s | n/a |
| 3b | `uv run --locked mypy src tools` (whole tree) | **1** | n/a | 213 files checked | 93 errors in 17 files | | | 1 s | n/a |
| 3b′ | `uv run --locked mypy <150 .py files under src/ and tools/ changed since main f73d93fa>` | **1** | n/a | 150 files checked | 63 errors in 11 files | | | 1 s | n/a |
| 3c | `uv run --locked lint-imports --no-cache` | 0 | n/a | 11 contracts kept | 0 broken | | | 0 s | n/a |
| 3d | `uv run --locked python tools/check_docs.py` | 0 | n/a | links, ERD, symlinks and freshness passed | | | | 1 s | n/a |
| 3e | `node tools/check_client.mjs` | 0 | n/a | 1087 keys in EN/KO, 501 references | | | | 0 s | n/a |

Node is v25.2.1. The commands ran one after the other, in the order 1, 2 and then 3a to 3e. Row 3b′ was added after 3b to give scope; it is explained below.

## 1. Python suite

Command, from the worktree root:

```
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh \
  --managed implementor -- uv run --locked python -m pytest -q --tb=short --maxfail=0 -p no:cacheprovider \
  --junitxml=<evidence dir>/junit.xml
```

- **Result:** `6439 passed, 14 warnings in 6114.04s (1:41:54)`, exit 0.
- **Wall time:** 6117 s, measured outside the lock wrapper.
- **junit totals:** `tests="6439" failures="0" errors="0" skipped="0" time="6113.627"`.
- **Managed run record:** `/Users/makinarocks/smi-h2/outputs/implementor/1a05a042635841a6b68b635b5f453d4c/runs/implementor-20261214180643-84648/`. Its `result.json` has `code 0`, `signal null` and `source_sha 813f157114a85f9a0d7e0411eb536fd2e11f9a78`. The run's own stdout is `stdout.log` in that directory.
- **Full log:** `/Users/makinarocks/smi-h2/outputs/implementor/1a05a042635841a6b68b635b5f453d4c/dispatches/S14-fullrun/full.log`.
- **Warnings (14):**
  - 1 × `PytestConfigWarning: Unknown config option: cache_dir`. It comes from `-p no:cacheprovider`.
  - 13 × `tests/test_edge_cases_database.py:53: PytestWarning: record_property is incompatible with junit_family 'xunit2'`. It comes from `--junitxml`.
  - Both kinds come from the options of this run. Neither is a test result.
- **`.hypothesis`:** absent before the run and absent after it. Nothing was removed.

## 2. Node tests of the client

- **Result:** `tests 160, pass 160, fail 0, cancelled 0, skipped 0, todo 0`.
- **Times:** `duration_ms 2584.7`. Wall time 3 s.
- **Exit:** 0.
- **Log:** `node.log`.

## 3. Static checks

- **ruff:** exit 0 (`All checks passed!`). The scope `src tests tools` is the same as the lint stage of `tools/check.py`.
- **lint-imports:** exit 0. It analyzed 181 files and 770 dependencies. The contracts are I1 to I11: 11 kept, 0 broken.
- **check_docs:** exit 0. The output is "Documentation links, physical ERD coverage and instruction symlinks passed." and "Documentation freshness passed."
- **check_client:** exit 0. The output is "Client catalogs passed: 1087 keys in EN/KO; 501 references checked."

### mypy: fails on the whole tree (not fixed, as the ticket says)

The ticket names mypy without a scope. The types stage of `tools/check.py` runs mypy only on the Python files under `src/` and `tools/` that changed against the check base. Its base precedence is `--base`, then `SMI_CHECK_BASE`, then `HEAD~1`.

At this head, `HEAD~1..HEAD` changes no `.py` file under `src/` or `tools/`. A default `check.py` run would therefore type-check 0 files. That was not run here, because `check.py` starts with the guard, and the ticket excludes the guard.

To give a real figure, I ran mypy on two scopes with the configuration in `pyproject.toml`:

- **Whole tree (`mypy src tools`):** exit 1, `Found 93 errors in 17 files (checked 213 source files)`.
  - First error: `src/smi_campaigns/coverage.py:35: error: No overload variant of "__sub__" of "datetime" matches argument type "None"  [operator]`.
- **Files changed on this branch since main `f73d93fa`:** 150 `.py` files under `src/` and `tools/`. Exit 1, `Found 63 errors in 11 files (checked 150 source files)`.
  - First error in the output: `tools/check_docs.py:66: error: Item "TextIO" of "TextIO | Any" has no attribute "reconfigure"  [union-attr]`.
- **Main, for comparison:** a `git archive` copy of main `f73d93fa` (src, tools and pyproject.toml only), checked with the same locked environment and the same command. Exit 1, `Found 132 errors in 24 files (checked 128 source files)`.
- **HEAD compared with main:** I compared the error messages of the two whole-tree runs by file and message, ignoring line numbers.
  - 69 messages of main are gone at HEAD.
  - 30 messages are only at HEAD:
    - `src/smi_knowledge/store.py`: 5;
    - `tools/docs_freshness.py`: 18;
    - `tools/generate_client_registry.py`: 6;
    - `tools/check_docs.py`: 1.
  - The three `tools/` files are protected gate files, so this ticket cannot change them in any case.

So the whole-tree mypy failure is older than this branch: main has more errors than this head. The gate's changed-files mypy stage never checks the tree as a whole. Mypy is the only command in this run with a nonzero exit.

"Whether the same test fails alone" does not apply here. mypy is a static check, and the result is deterministic for a given tree.

## Worktree state

- The whole-tree mypy run used mypy's default cache, `.mypy_cache` in the worktree root. Git ignores that directory, so it did not show in `git status`. I removed it after the run. `check.py` keeps its own caches in a temporary directory.
- The other mypy caches were in the session scratchpad.
- The only committed change is this report. The worktree is clean after the commit.
