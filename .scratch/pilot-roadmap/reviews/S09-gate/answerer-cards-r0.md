## S09-G-Q1 — Maintenance bound across three stages
Situation: Maintenance runs expire, then orphan removal, then knowledge reconcile. One shared item bound lets a steady flow of new expired items use all of it, so the later stages never run.
Requirement: "one bounded lifecycle-maintenance component that calls the existing expire, reconcile and reconcile-knowledge"
Options:
  (a) each stage has its own bound of the configured size; counts are items changed — no stage starves; one run may do up to 3 times the bound;
  (b) one shared bound, with a fixed share (a third) reserved for each stage;
  (c) one shared bound, expire first, no reserve (stages can starve; document it).
Proposal: orchestrator: (a), the simplest rule with no starvation.

## S09-G-Q2 — Volume work lost by a restart
Situation: Polling saves a window and moves on. If the process dies before the volume step runs, that window gets no volume check.
Requirement: "Restart reopens durable identities."; "register volume … idempotently by exact windows/method versions"
Options:
  (a) each tick finds saved windows that have a baseline but no volume result and runs them, within the tick bound; the exact request ID makes a repeat safe; no new table;
  (b) no recovery; such a window stays unchecked.
Proposal: orchestrator: (a).

## S09-G-Q3 — Health with two running instances
Situation: Two instances of the runtime may run with different component lists. Health has one component map and one next-due value.
Options:
  (a) health lists each running instance with its own components; the top-level next-due is the earliest of all instances;
  (b) health shows only the newest instance;
  (c) health merges all instances: a component is enabled if any instance enables it.
Proposal: orchestrator: (a).
