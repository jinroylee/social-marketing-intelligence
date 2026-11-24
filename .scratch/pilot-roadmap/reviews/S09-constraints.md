# S09 binding constraints (neutral; from the plan gate)

1. The runtime polls only through run_due; tests use provider mode with simulated HTTP; when live gates are absent the poll reports waiting and does not collect.
2. Add optional limit parameters to expire, reconcile-orphans and reconcile-knowledge for the runtime, and keep the CLI behaviour identical when no limit is given.
3. The runtime expires only the workspace it is given through an optional workspace filter; the CLI stays unchanged.
4. Keep the 3 existing operations unchanged, test A05 with dataset knowledge, and record in the docs and in a follow-up ticket that task-built knowledge runs are not reconciled.
5. The runtime may register volume detection with the baseline set to the same topic window one cadence earlier, a request ID built from the method and both windows, and no call when no baseline exists.
6. Run the runtime as one process with a main loop and a bounded thread pool for tasks.
7. Ship documented launchd and systemd definitions that run the runtime command, with a test that the command in them equals the tested command.
8. Keep backoff state in memory per instance; a restart retries at once.
9. The new runtime CLI rejects abbreviated flags and subcommands with exit code 2.
10. Treat an instance as stale when it holds the lock and its heartbeat is older than 3 × the tick interval.
11. Retry a task that waits on a configuration gate under the capped backoff, with no dispatch while the gate is closed.
12. The lane is full: 4 review lenses and holdout tests.
13. Give each maintenance stage its own bound of the configured size, counted in items changed, and document that one run may change up to 3 times the bound.
14. On each tick, find saved windows that have a baseline but no volume result and run the volume step for them within the tick bound, with the exact request ID and no new table.
15. Health lists each running instance with its own components, and the top-level next-due is the earliest next-due of all instances.
