# S13 round 5 hunt, lens L4 (contracts and drift)

Source tree HEAD 248050a, code head 7cc96c9. Correction range 2ba4b00..7cc96c9 (src, tests, tools, docs). Probes and copies: `OUT/work/hunt-L4/`.

## S13-R5-L4-1: the R4-C10 test fails in a read-only checkout, because its mutation copy keeps the read-only file modes

- Class tag: test-contract drift (local convention). It is not registry-drift or doc-drift.
- Severity: **MINOR**. Only a test is affected. Product behaviour does not change, and the test passes in a writable worktree: the full suite at 7cc96c9 had 6315 passed.
- Location: `tests/test_task_parity.py:548`. The line is `shutil.copytree(ROOT / 'src', copy / 'src', ignore=shutil.ignore_patterns('__pycache__', '*.pyc', 'static'))`. The test then writes into the copy at `:561` (`target.write_text(original.replace(old, new))`).
- Expected: the test passes where its source checkout is read-only. The R4-C10 instruction says "the mutation check may use a temporary copy in the test", and that copy is what must be written. The repository already copies `src` this way in `tests/test_h5_static_tools.py:446-447` (`shutil.copytree(..., copy_function=shutil.copyfile)`), which gives writable copies.
- Actual: `copytree` uses `copy2` by default, so it copies the file modes. In the review source tree, which is read-only (mode `-r--r--r--`), the first mutation write fails. The `writers == leaves` assertion before it passes, but the mutation half of R4-C10 never runs.
- Is the input real: **yes**. The input is the read-only review tree, run with the documented review command, the managed `dbtest_lock.sh` pytest wrapper. Every reviewer or Validator who reruns this test in this tree gets the failure.
- Reproduction:
  ```
  dbtest_lock.sh --managed review -- uv run --locked pytest -q -p no:cacheprovider tests/test_task_parity.py -k "r4_c10"
  >           target.write_text(original.replace(old, new))
  tests/test_task_parity.py:561:
  E       PermissionError: [Errno 13] Permission denied: '.../test_r4_c10_the_code_maps_equa0/copy/src/smi_tasks/worker.py'
  FAILED tests/test_task_parity.py::test_r4_c10_the_code_maps_equal_the_writer_literals_read_by_ast
  1 failed, 19 deselected
  ```
  Probe `OUT/work/hunt-L4/probe_copy_mode.py`, run with `python3 -I`:
  ```
  default copy2 (test_task_parity.py:548): mode -r--r--r-- -> PermissionError: Permission denied
  copy_function=shutil.copyfile (tests/test_h5_static_tools.py:447): mode -rw-r--r-- -> write ok
  ```
- Instances of the class: this is the only one. In the full range, it is the only S13 test that copies `src` from `ROOT` and writes into the copy (`git grep copytree -- tests`).
- At base 4499aa6: no. The test is new in the correction range (commit 72dd486).

## Probes with no finding

- **R4-C1 (TR4 request time).**
  - `src/smi_review/task_reads.py:118-125` passes the earliest owner `checked_at` as `request_time` when every owner value is valid. The same instant is the envelope `checked_at` in `contracts.py:121`.
  - The docs agree with this code: `docs/tasks.md:854`, `docs/local-review.md:740`, `src/smi_review/api/AGENTS.md:13` and `docs/architecture.md:57`.
  - The new `current.py` docstring matches the returns at `current.py:146,164`: `{'outcome','owners','data'}` or `{'outcome':'withheld','reason'}`. `src/smi_tasks/lineage/AGENTS.md:15` agrees.
  - The withheld and source-free branches compare no owner time.
  - The full range adds no other process-clock against database-time comparison. The only new `now()` is the event `recorded_at` in SQL.
  - Result: `pytest -k "r4_c3 or every_governed_read"` gave 2 passed.
- **R4-C3 (doc).** `docs/local-review.md:650` agrees with the `code` row at `:661` and with `TASK_DISPLAY` `progress: code(TASK_PHASE_TEXT, TASK_STATUS_TEXT)` (`catalogs.mjs:2202`). `static/client/AGENTS.md:19` agrees with both.
- **R4-C9 (Node walk) against `static/client/AGENTS.md:19`.**
  - I ran a copy of the test with the exemptions removed (instrumented copy in `OUT/work/hunt-L4/copy/`). Each of the 16 `CODE_WORDS` exemptions occurs in a rendered screen, and only as part of a catalog sentence. Examples: `partial` in "Completed with a partial update", `failed` in "The provider snapshot failed.", `retrieve` in "Do not retrieve". No exemption is unused, and no screen showed a raw code.
  - The cost of the exemption list: a raw display of one of these 16 codes (for example the run status `partial` or `failed`) would not be detected. This is the accepted non-binding exemption mechanism, so it is not reported.
- **R4-C10 writer read against the real writers.**
  - Run status: `runner.py:147`, `promotion/store.py:101`, `worker.py:353`, `evidence_sets/store.py:106` and the column default. Observation status: `runner.py:72` `mark`, `canonical.py:32,100,145`, `evidence_sets/store.py:105` and the default.
  - Execution states: `store.py:600`, which agrees with `docs/tasks.md:404`.
  - No writer outside the read sets was found. The sets equal the map keys (the test passes up to the mutation step).
- **Guard diagnostics.** The PROTECTED_CHANGE, TEST_CHANGE and ASSERTION_CHANGE lines of the 7cc96c9 check log are identical to those of the 2ba4b00 log after the SHAs are removed (56 lines: 5 PROTECTED_CHANGE, 29 TEST_CHANGE, 22 ASSERTION_CHANGE). The round 5 correction adds no new guard diagnostic.
  - Note: the expected-guard section of `S13-decided.md` still says "ASSERTION_CHANGE (16)", but the log has 22. The difference is unchanged since round 4, and the decided list says the later approvals (S13-Q3c, Q3d, Q3e) added lines. This is a bookkeeping note, not a finding.
