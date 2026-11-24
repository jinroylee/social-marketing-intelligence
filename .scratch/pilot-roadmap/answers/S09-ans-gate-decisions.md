## S09-L
DECISION: (a)
RULE: Run S09 in the full lane with 4 review lenses and holdout tests.
WHY: Size L, new tables, new automation authority and protected-file changes all call for the strongest review.

## S09-Q1
DECISION: (a)
RULE: The runtime polls only through run_due; tests use provider mode with simulated HTTP; when live gates are absent the poll reports waiting and does not collect.
WHY: The requirement names run_due only, and the offline poll stays a human tool.

## S09-Q2
DECISION: (a)
RULE: Add optional limit parameters to expire, reconcile-orphans and reconcile-knowledge for the runtime, and keep the CLI behaviour identical when no limit is given.
WHY: The requirement says "bounded", and a bound on datasets alone leaves the work in one tick open-ended.

## S09-Q3
DECISION: (a)
RULE: The runtime expires only the workspace it is given through an optional workspace filter; the CLI stays unchanged.
WHY: An automated process must not purge data that belongs to another workspace.

## S09-Q4
DECISION: (a)
RULE: Keep the 3 existing operations unchanged, test A05 with dataset knowledge, and record in the docs and in a follow-up ticket that task-built knowledge runs are not reconciled.
WHY: The gap exists today and "no new lifecycle logic" is explicit; closing it is separate, visible work.

## S09-Q5
DECISION: (a)
RULE: The runtime may register volume detection with the baseline set to the same topic window one cadence earlier, a request ID built from the method and both windows, and no call when no baseline exists.
WHY: It meets the idempotency text with no new configuration, and it never guesses a baseline.

## S09-Q6
DECISION: (a)
RULE: Run the runtime as one process with a main loop and a bounded thread pool for tasks.
WHY: It is the smallest model that meets the "no broker, no microservice" line.

## S09-Q7
DECISION: (a)
RULE: Ship documented launchd and systemd definitions that run the runtime command, with a test that the command in them equals the tested command.
WHY: Operators get a ready service on both platforms, and no image has to be built first.

## S09-Q8
DECISION: (a)
RULE: Keep backoff state in memory per instance; a restart retries at once.
WHY: A retry after a restart is harmless, and a 4th table can be added later if the need appears.

## S09-Q9
DECISION: (a)
RULE: The new runtime CLI rejects abbreviated flags and subcommands with exit code 2.
WHY: Strict input can be relaxed later without breaking anyone; the reverse cannot.

## S09-Q10
DECISION: (a)
RULE: Treat an instance as stale when it holds the lock and its heartbeat is older than 3 × the tick interval.
WHY: It needs no new configuration key and follows the interval the operator already set.

## S09-Q11
DECISION: (a)
RULE: Retry a task that waits on a configuration gate under the capped backoff, with no dispatch while the gate is closed.
WHY: The task starts by itself when the operator opens the gate; no restart is needed.
