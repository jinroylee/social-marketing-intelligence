QUESTION
S22-final-Q1: the S22 green record is not valid. Which way to a valid record?

Worker: implementor2. Worktree /Users/makinarocks/smi-b, branch integration/pilot-roadmap-b, head a67e10e5 (report commit, scratch only; worktree clean; not pushed; no fast-forward onto coord, per S22-D5, because the record does not use the branch).
H: 4daf748fb05e375a93d1c20d00dddacedb2e85ce (temporary detached worktree, clean before the run, removed after).
Record: .scratch/pilot-roadmap/harness/check-records/4daf748fb05e-1798248218948686000-033cc5f0e7024da2b58818309cbe1e6d.json
Wrapper exit 2 (RECORD_INVALID). Record exit_code 1, valid false, source_unchanged false. Duration 10100 s (10:23 to 13:12 KST).
Guard (approval accepted, no diagnostics), ruff, mypy, imports (11 kept), docs and client catalogs passed.
Node: 973 tests, 973 pass, 0 fail, 0 cancelled, 0 skipped.
Python: 8823 passed, 4 failed, 16 errors.
Report: /Users/makinarocks/smi-b/.scratch/pilot-roadmap/implementor/S22-final-record-report.md
Files modified: .scratch/pilot-roadmap/implementor/S22-final-record-report.md only. Nothing fixed.

Two independent causes:
1. Lost DB connections (port 6543, "server closed the connection unexpectedly"), in files S22 does not change:
   FAILED test_decisions_regeneration.py::test_b3_r15_lists_the_20_newest_interpretations_and_actions_with_counts (503)
   FAILED test_discovery_rows.py::test_e12_e19_the_owner_maximum_document_with_full_history_fits_and_every_listed_version_reads (line 172)
   FAILED test_discovery_rows.py::test_e70_dr3_follows_a_graceful_stop_a_kill_a_sigstop_and_a_restart (last_tick_at null after the drops; passed in the file rerun)
   FAILED test_graph_pages.py::test_e28_failed_seed_continuation_rolls_back_and_a_retry_pins_once
   ERRORS: test_discovery_rows e18, e42, e68, e80 and the teardowns; test_graph_pages e10, ac8, e22, 6 cases of e13.
   Reruns alone at H: test_graph_pages.py 180 passed; test_discovery_rows.py 1F/23P/5E (drop at line 172 again; e70 passed); test_decisions_regeneration.py 1F/11P/1E (b3_r15 drop again). In the sign-off prep today, e12_e19 and the decisions file passed alone. Every failing test has passed at least once.
2. The trust store changed during the run: context.json mtime 2026-12-26 12:11:45 with backup context.json.bak-20261226121145 (inside the run). recording.py:254 then sets source_unchanged false, so the record is invalid even without cause 1. I read only file times, not the store.

Options:
A. (Recommended) Stabilize first, then rerun: the coordinator keeps the trust store unchanged for about 3 h, and the port 6543 forwarder for H2_IMPLEMENTOR2_DB is restarted or checked; then I rerun `check_record.py --base 1ca76ac7... --label S22-final --rerun` at H in a new temporary worktree.
B. Rerun now with only the trust store frozen. Risk: the drops at test_discovery_rows.py:172 and test_b3_r15 have now come back in 3 runs on this database, so the record is likely invalid again.
C. Run the record on the managed implementor database (as the S21-S26 final record did through `--managed implementor` and a small script that goes to the temporary worktree), with the trust store frozen.
D. Accept the evidence as is under the owner's delegation (as for S18) and close S22 with these failures and reruns recorded.
