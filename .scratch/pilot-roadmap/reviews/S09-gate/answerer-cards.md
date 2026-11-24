## S09-L — Lane
Situation: S09 is size L, adds 3 database tables, gives the runtime automation authority, and changes protected AGENTS.md files.
Options: (a) full lane: 4 review lenses, holdout tests; (b) standard lane.
Proposal: Implementor and orchestrator: (a) (rule: size L means full lane).

## S09-Q1 — Recent-X collection in a simulated pilot
Situation: The only automatic poll path needs live gates. The offline poll is for humans only.
Requirement: "Compose ScheduledDiscovery.tick and RecentPolling.run_due"
Options: (a) poll only through run_due; tests use provider mode with simulated HTTP; without live gates the poll reports waiting; (b) add a simulated route to polling; (c) give the runtime authority over the offline poll.
Proposal: Implementor: (a), no new owner behaviour.

## S09-Q2 — Per-tick bound for maintenance
Situation: expire, reconcile-orphans and reconcile-knowledge take no limit today.
Requirement: "one bounded lifecycle-maintenance component that calls the existing expire, reconcile and reconcile-knowledge"
Options: (a) add optional limit parameters; the CLI stays identical; (b) bound only the datasets per tick.
Proposal: Implementor: (a).

## S09-Q3 — Expire scope
Situation: expire runs on all workspaces today.
Options: (a) optional workspace filter for the runtime; the CLI stays unchanged; (b) runtime expires all workspaces.
Proposal: Implementor: (a); ingestion rules forbid purging another workspace.

## S09-Q4 — Task-built knowledge runs have no dataset
Situation: reconcile-knowledge never reaches them.
Requirement: "no new lifecycle logic"; S09-A05 "reconciles dependent copies"
Options: (a) keep the 3 operations; test A05 with dataset knowledge; record the gap as a known limit; (b) extend reconcile (new lifecycle logic).
Proposal: Implementor: (a). If A05 needs (b), it conflicts with the scope line.

## S09-Q5 — Volume handler
Situation: Volume detection is human-only and needs a baseline window.
Requirement: "register volume … idempotently by exact windows/method versions"
Options: (a) runtime gets authority; baseline = same topic window one cadence earlier; request ID from method and both windows; no baseline, no call; (b) defer volume; (c) fixed configured baseline.
Proposal: Implementor: (a).

## S09-Q6 — Process model
Options: (a) one process: main loop plus bounded thread pool for tasks; (b) one process per component.
Requirement: "No broker, workflow-engine or microservice requirement"
Proposal: Implementor: (a).

## S09-Q7 — Service packaging
Options: (a) documented launchd and systemd definitions that run the runtime command; a test checks the command equals the tested one; (b) compose service (no image exists); (c) CLI prints a definition.
Proposal: Implementor: (a).

## S09-Q8 — Backoff state
Options: (a) per instance, in memory; restart retries at once; (b) stored in a 4th table.
Proposal: Implementor: (a).

## S09-Q9 — New CLI abbreviations
Options: (a) reject abbreviated flags and subcommands (exit 2); (b) allow unambiguous abbreviations like the S02 parsers.
Proposal: Implementor: (a); new entry point.

## S09-Q10 — Stale instance
Options: (a) lock held but heartbeat older than 3 × tick interval; (b) new configured key.
Proposal: Implementor: (a); no new key.

## S09-Q11 — Tasks waiting on a configuration gate
Options: (a) retry under the capped backoff (safe, no dispatch); (b) retry once per instance start.
Proposal: Implementor: (a).
