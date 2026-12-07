# S17 final green record

- HEAD: `ec8aa0832f6839e660554632b51d6bd786548e87`. It descends from `a3f8623`, and `git diff --stat a3f8623 HEAD -- . ':!.scratch'` is empty. The tree was clean before the run.
- Approval: decision S17-signoff-2026-12-07 (the protected paths `src/smi_knowledge/graph/AGENTS.md` and `src/smi_review/api/AGENTS.md`), installed in the trust store by the product owner. The record holds approval context `24b8d755…3478`.
- Command: `dbtest_lock.sh --managed implementor -- uv run --locked python tools/check_record.py --base d952b3da4ddb3351559a86db174db381552596ea --label S17-final` (with `PATH="$PATH:/opt/miniconda3/bin"`), run once from the worktree root.
- Managed run ID: `implementor-20261207084630-36374`. The wrapper exit code was 0.
- Record: `.scratch/pilot-roadmap/harness/check-records/ec8aa0832f68-1796600793315288000-b45d9265d6ef4d8897ac3f5493751d03.json` in the control checkout.
  - `exit_code` 0, `valid` true, `source_unchanged` true, `execution.mode` full. The Python and Node stages both completed.
  - Python: 5,682 passed, 0 failed, 0 errors, 0 skipped, 0 deselected, 0 xfailed, 0 xpassed.
  - Node: 68 passed, 0 failed, 0 cancelled.
  - Diff coverage against `d952b3d`: 98.47% (523 lines, 8 missed, all in `src/smi_knowledge/graph/pages.py`).
- Duration: 3,896 s in the record (`duration_s`). The pytest stage took 3,890 s. The whole wrapper call took 3,900 s.
- No product code, tests, docs or tools changed.
