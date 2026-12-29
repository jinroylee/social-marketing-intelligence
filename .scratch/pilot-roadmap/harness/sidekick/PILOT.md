# S28, M2, L1 and D1 check pilot

The owner approves this pilot only. The Orchestrator activates it in new ticket texts after merge.
Do not change a running dispatch. Keep its results. Copy the instructions below into the next
applicable dispatch. Use the normal rules outside these four tickets. The pilot changes the
timing of checks in ORCHESTRATION.md section 6 steps 6 and 9. It gives no file approval.

## Implementor instructions

Keep test-first work, the contract, approval limits and the assigned database wrapper.
Use a clean committed tree. Use the ticket base for the whole ticket, including corrections.
For a split ticket, also check each part against its own base. Repeat on the integrated ticket.
Keep outputs outside the worktree until you prepare the report.

1. Run the integrity guard with `uv run --locked python tools/check_test_integrity.py --base BASE`.
   Save every diagnostic. Stop for an unexpected change. Keep the exact approval request for
   each pending change. A guard failure is never a pass. Keep any required interim recorder
   attempt. If the guard can pass, the recorder starts the full suite. Reserve that call for
   the group unless a full run is mandatory. Never make a focused result an H1 record.
2. Run the following checks separately. Stop on any error. Use the locked project interpreter
   and Node 22 or later. Replace BASE with the full ticket base SHA.

```sh
uv run --locked python -m ruff check src tests tools
uv run --locked python -c 'import subprocess,sys; from tools.check import types_command,imports_command; subprocess.run(types_command(sys.argv[1]),check=True); subprocess.run(imports_command(),check=True)' BASE
uv run --locked python tools/check_docs.py
node tools/check_client.mjs
```

3. From the repository root, run
   `python3 -B .scratch/pilot-roadmap/harness/sidekick/pilot.py TICKET BASE`.
   Save the JSON. The list is a minimum. The script reads committed files only.
   It selects changed suites, ticket tests, names and globs in the contract, shared checks,
   owner suites and references to changed test helpers. It follows references through other helpers.
   Each deferred file keeps every test in that same file in the group run.
   For M2 only, the selector accepts the exact M2-C6 removal in
   `tools/docs_freshness_allowlist.toml` from commit `8bc0d232`. It checks both file versions
   and modes. Keep the path in review, the guard, owner approval, the docs check and
   `tests/test_h3_docs_freshness.py`. Any other change under `tools/` still stops the pilot.
4. For every path in `review_paths`, record the affected rule, callers and their tests.
   Check imports in both directions, dynamic calls, fixtures, SQL, routes, registries, documentation
   and client consumers. Check the contract rows by hand, including tests without a file name.
   Use `--add tests/FILE` once per missing suite and save the new JSON. Attach this mapping to
   the report. The Orchestrator checks the mapping before handoff. A script error, unknown
   impact, missing evidence or an unverified mapping requires the normal full check.
   If a prerequisite is missing, stop until it is available. Never pass an empty list to pytest.
5. Use the JSON arrays as individual path arguments. Use the assigned wrapper for Python.
   Replace OUT with a fresh absolute directory outside the tree. Set COVERAGE_FILE to
   OUT/.coverage for this command. Keep the XML for the ticket. Use only simulated external I/O.

```text
WRAPPER uv run --locked python -m pytest -p xdist -p pytest_cov -p worker_databases -q --tb=short --maxfail=0 --continue-on-collection-errors --cov --cov-report=xml:OUT/coverage.xml PYTHON_PATHS
node --test NODE_PATHS
uv run --locked diff-cover OUT/coverage.xml --compare-branch=BASE --diff-range-notation=.. --include-untracked --total-percent-float --fail-under=90
```

6. Report the base, head, paths, counts, skips, failures, duration and coverage for each attempt.
   Verify that the head and tree stay unchanged. Expand the selection if coverage falls below
   90%. Check any missing data for executable changes. A group average cannot replace a ticket
   result. Keep each failure ID and its cause. Compare a suspected old failure on the same
   interpreter at the base. Rerun database errors alone. Keep both outcomes. Never exclude a
   known failure. Hold unresolved results for the owner. After a correction, add the reproduction
   and rerun the ticket selection on the new head. Do not repeat a full run for sign-off preparation.

## Orchestrator instructions

- Keep each holdout gate, review, independent vote, correction, sign-off and exact file approval.
  Mark each integrated ticket pending group verification. Allow the next pilot ticket to proceed
  after these gates. Do not close a ticket early. Do not show holdout files to a writer.
- Choose the common pre-change base that includes none of the four product changes. Verify
  ancestry, the complete diff and inclusion of each approved result. Account for both writers.
  If integration changes a ticket's code, repeat its affected checks and coverage on the
  resolved delta. If attribution is unclear, split the group and use normal verification.
- Reconcile each deferred file against the final tree and collection. Check every removal,
  rename, change of test IDs, skip and deselection. Record the old ID, rule, replacement check
  and exact approval for any loss. Hold any gap. Require the normal owner process for the
  exact combined base, final bytes and modes. Ticket approvals do not transfer to a new base.
- On the clean combined head, run one serial full check through the assigned wrapper with
  `uv run --locked python tools/check_record.py --base GROUP_BASE --label S28-M2-L1-D1-final`.
  Check for other full runs first. Wait for them. Keep the approval context fixed.
  Verify the ten stages, the source identity, all outcomes and the 90% coverage gate.
  Link all four tickets to this single group record. Do not copy it as four ticket records.
- A failed or missing stage blocks closure. A valid failed record still fails. Python failure
  prevents the coverage stage. Do not infer a pass from a focused rerun. Isolate the fault,
  fix it, repeat the affected gates and obtain a new complete record. Use the recorder's
  explicit rerun option for a retry of the same identity. If a mandatory gate requires a
  separate full record, keep that gate. Return to normal rules after this group.
- Compare elapsed time and cumulative run time separately. List failures first found in the
  group and adjust selection before another pilot. No automatic extension.

## Evidence and limits

Run `python3 -B .scratch/pilot-roadmap/harness/sidekick/test_pilot.py` from the repository root.
The replay checks S20, S21, S23, S24, S27, S29 and S30 failure files against S28.
It uses real S28 and M2 part A commits. It simulates the L1 and D1 inputs on the S28 tree.
It does not run product tests. File references can select extra suites. They cannot prove
runtime reachability. This is why the path review and full group check remain mandatory.

| Replay | Python files | Node files | Files deferred to group |
| --- | ---: | ---: | ---: |
| S28 8cacd7d4 to 79efeaa4 | 201 of 299 | 33 of 49 | 114 |
| M2 part A 44e2e8ac to 0c7c3b58 | 72 of 300 | 12 of 48 | 264 |

These counts precede caller review. The broad S28 selection can exceed the initial 10–40 minute
estimate. Do not cap a run to meet it. S29 took 11,479 seconds in preparation and 14,646
seconds in the final record. Seven failures stopped that record before changed-line coverage.
Keep serial execution under H5-N1. Do not change PostgreSQL for this pilot.
