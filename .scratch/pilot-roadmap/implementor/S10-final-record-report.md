# S10 final green record

The product recorder ran once, through the managed wrapper, from the worktree root on the clean head. It wrote a valid record with exit code 0. Nothing in product code, tests, docs or tools was changed.

## Preconditions (checked before the run)

- `git status` was clean.
- HEAD was `cfebee1beeef067d9101067dbdda46124fd53294`. The commits after `829634d` (`0b6e5c9`, `cfebee1`) change only `.scratch/`.
- `git diff --stat a7c72cd HEAD -- . ':!.scratch'` was empty.
- The approval for decision `S10-signoff-2026-11-27` was installed in the trust store by the human. This task did not read or write the trust store.

## Command

```
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed implementor -- uv run --locked python tools/check_record.py --base 8761748e049098b66ea1279e871ea9cefd6d027e --label S10-final
```

It was run with `PATH="$PATH:/opt/miniconda3/bin"` added. It was one database command, run once, with no rerun.

## Result

| Field | Value |
| --- | --- |
| HEAD (record `sha`, `execution.sha`) | `cfebee1beeef067d9101067dbdda46124fd53294` |
| Managed run id | `implementor-20261127182558-6817` |
| Run outputs | `/Users/makinarocks/smi-h2/outputs/implementor/1a05a042635841a6b68b635b5f453d4c/runs/implementor-20261127182558-6817` |
| Wrapper exit code | 0 |
| Record path | `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/cfebee1beeef-1795771560808001000-11ceea5ffcb04d22b6e75e83ca8eac3e.json` |
| Record log | `.scratch/pilot-roadmap/harness/check-records/cfebee1beeef-1795771560808001000-11ceea5ffcb04d22b6e75e83ca8eac3e.log` (sha256 `8b65638439feacd4ef9deb4adcf54283c995b87ed17ede56ad822f0937a22659`) |
| Record `exit_code` | 0 |
| Record `valid` | true |
| `label` | `S10-final` |
| `base_sha` | `8761748e049098b66ea1279e871ea9cefd6d027e` |
| `execution.mode` | `full` |
| `approval_context` | `af8dda5d82615ba70e6f86021f3a540b50aaab8819f3771b80ec8c5067f4efb8` |
| `source_unchanged` | true |
| `stages.python` / `stages.node` | completed / completed |
| `termination`, `launch_error`, `signal` | null |
| Python counts | 4791 passed, 0 failed, 0 errors, 0 skipped, 0 xfailed, 0 xpassed, 0 deselected |
| Node counts | 68 pass, 0 fail, 0 cancelled |
| Recorder `duration_s` | 2939.37 s (pytest alone was 2932.57 s, 0:48:52) |
| Wall time of the wrapper command | 2942 s |

## Stage output (from the record log)

- **Guard.** It printed only `comparison base=8761748e049098b66ea1279e871ea9cefd6d027e head=working-tree-and-index`, with no diagnostic. The S10 protected changes are covered by the installed approval.
- **Lint and types.** Ruff printed "All checks passed!". mypy printed "Success: no issues found in 17 source files".
- **Imports.** import-linter kept 11 contracts and broke 0.
- **Docs.** The links, physical ERD coverage, instruction symlinks and freshness checks passed. The client catalogs passed with 117 keys in EN/KO and 121 references checked.
- **Node.** 68 pass, 0 fail.
- **Python.** 4791 passed.
- **Diff coverage.** 96.67% (691 lines, 23 missing).

No timing test failed, so no rerun was needed.

Lessons applied:

- **IMPLEM-003.** The evidence comes from the recorder entry point, not from direct pytest.
- **IMPLEM-007.** The documented command was run once for real on the ticket's own range, and its figures are kept above.
