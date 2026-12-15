# S14 final record report

Ticket: S14-record (harness v2 step 10). Role: implementor. Generation: 1a05a042635841a6b68b635b5f453d4c.

## Result

The product recorder passed on the final head. The record is valid and its exit code is 0.

| Item | Value |
| --- | --- |
| HEAD under test | 31425e9ddd45bda7448bfc9ae59b955cf40256dd |
| Base | 7cc96c9efbeb1ce9b158e8fead289be231c24490 |
| Label | S14-final |
| Managed run id | implementor-20261215082128-84037 |
| Wrapper exit code | 0 (run result.json: code 0, signal null, source_sha 31425e9) |
| Record path | /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/31425e9ddd45-1797290492495497000-82769043632542a29b013c46533bdbaf.json |
| Record exit_code | 0 |
| Record valid | true |
| Record mode | full; stages python and node completed; termination null; launch_error null |
| source_unchanged | true |
| approval_context | 71a4fede73697ec8d44153e7bf4e28231c810f52c8db6a2db17bb5ed4b80de33 |
| Python counts | 6439 passed, 0 failed, 0 errors, 0 skipped, 0 deselected, 0 xfailed, 0 xpassed |
| Node counts | 161 pass, 0 fail, 0 cancelled |
| Record duration_s | 7522.05 |
| Wrapper run time | 7525.35 s (started_at 1797290490.01, ended_at 1797298015.36); wall clock 2026-12-14T23:21:28Z to 2026-12-15T01:26:55Z |
| pytest time | 7508.13 s (2:05:08) |

## Preconditions

- `git status` was clean at 78d6022a0975cd37c8a33a4232889bbcaa14a450.
- `git diff --stat e85f2c86f62ab32f766aae2956179e50d8e44fc2 HEAD -- . ':!.scratch'` was empty.
- `git merge --ff-only coord/pilot-roadmap` moved HEAD from 78d6022 to 31425e9. It changed only `.scratch` files (5 files: the S12 sign-off answer, S14-known-issues.md, S14-signoff-pack.md, and the S14-record ticket files). The non-`.scratch` diff from e85f2c8 to 31425e9 stayed empty.
- The recorder ran once, through the managed wrapper, from the worktree root:
  `PATH="$PATH:/opt/miniconda3/bin" dbtest_lock.sh --managed implementor -- uv run --locked python tools/check_record.py --base 7cc96c9efbeb1ce9b158e8fead289be231c24490 --label S14-final`.
  The run was not killed or interrupted.

## Stage output (from the run stdout.log)

- ruff: all checks passed.
- mypy 2.4.1: no issues in the 11 changed Python files.
- import-linter: 11 contracts kept, 0 broken.
- Documentation links, physical ERD coverage, instruction symlinks and documentation freshness passed.
- Client catalogs: 1087 keys in EN/KO, 501 references checked.
- Node client tests: 161 of 161 passed.
- pytest: 6439 passed in 7508.13 s.
- diff-cover against the base: 746 lines, 34 missing, 95.44%.

## Changes

None to product code, tests, docs or tools. This commit adds only this report.

## Lessons applied

- IMPLEM-003: the full suite ran through the shared recorder entry point, not direct pytest.
- IMPLEM-007: the recorder ran once for real on the ticket's range (base 7cc96c9 to the final head), and its figures are kept here.
