QUESTION
implementor2, worktree /Users/makinarocks/smi-b, branch integration/pilot-roadmap-b at 7413bf0a (clean, not pushed). I did not fast-forward onto coord/pilot-roadmap: the ticket says "change nothing", the record does not use the branch, and earlier S23 tickets forbade that merge (coord holds S27 files). The ff-only is possible (HEAD is an ancestor of coord 1a71f87e) if you want it.
H = 7094243bcff078302ef44de7ab9158489a0609c4. Temporary worktree /private/tmp/claude-501/s23-final-wt at H, clean. I kept it for the answer.

What happened:
1. Run 1 (08:18:31 to 08:18:42 KST): the exact ticket command from the worktree root, through the wrapper. Wrapper exit 2. The guard stopped at once with `"tests/client/discovery-display.test.mjs":1: INPUT_INVALID: … install the locked Node parser with npm ci --prefix tools --ignore-scripts.` The new worktree had no tools/node_modules. This was my setup error: the S22 final records ran `npm ci --prefix tools --ignore-scripts` in the temporary worktree first, and I did not.
   Record: .scratch/pilot-roadmap/harness/check-records/7094243bcff0-1798327114439631000-d146a10a40bc46208b4ebe4b54b7ba89.json, label S23-final, exit_code 2, valid true, source_unchanged true, stages node not_run and python not_run, duration_s 6.7. No test ran. No product finding.
2. I then ran `npm ci --prefix tools --ignore-scripts` in the worktree (tools/node_modules is in .gitignore; the worktree stays clean at H) and ran the same command again (08:19:41 to 08:19:44). Wrapper exit 2, and only `check_record: CHECK_FAILED record=<the same path as run 1>`. tools/h1/recording.py:203-207 reuses the latest attempt with the same identity (SHA, base, trust context, command) unless `--rerun` is given. So no new attempt was made.

Trust store: modification time 2026-12-27 08:15:34 and size 5363 bytes, the same before run 1 and now (stat only). I did not change it.

The ticket says "run the product recorder once" and "If the record does not pass, fix nothing". A real record now needs `--rerun`, which is not in the ticket command. As in S22-final, I do not start it without a decision.

Options:
A (recommended): in the same temporary worktree (clean at H, parser installed), run once `dbtest_lock.sh --env-db H2_IMPLEMENTOR2_DB -- uv run --locked python tools/check_record.py --base 4daf748fb05e375a93d1c20d00dddacedb2e85ce --label S23-final --rerun`. Keep the trust store unchanged for about 2 h 10 min to 3 h. Then follow the ticket as written: rerun failing files alone, remove the worktree, write the report and the result. The report also names the reused run-1 attempt.
B: the same with a new label (for example S23-final2) and `--rerun`. The label does not change the identity, so `--rerun` is still necessary.
C: something else that you name.

Files modified: none (no commit). Python and Node counts: none yet (no stage ran).
