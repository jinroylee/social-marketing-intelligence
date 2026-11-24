# S09 plan notes (implementor reasoning, options and questions)

Contract: `.scratch/pilot-roadmap/contracts/S09-contract.md`, with 17 ACs and 56 rows. Spec: `implementation-roadmap/specs/09-local-runtime.md`. The code was surveyed at `69771eb` (read only, no execution).

## Lessons applied

- IMPLEM-002: the readiness, CLI and authority callers have before/after rows (R36–R39).
- IMPLEM-007 and the C7 class: a real `smi-runtime` subprocess kill (R44) and a real `uv run` launch (R43).
- IMPLEM-008: maintenance is applied to the real workspace datasets list (R50).
- IMPLEM-010: argument and configuration validation happens before the first database or file access, with byte-identical refusal (R41).
- IMPLEM-012: the multi-runtime tests use only their own schema's sessions in `pg_locks`, with finite deadlines (R44, R51).
- IMPLEM-014 and IMPLEM-016: the docs and AGENTS.md sentences are changed in the same commit set (AC16). The S02 "kept for S09" and "not installed" sentences are rescoped (R32).
- IMPLEM-015: one C3.7 row per stored JSON field that `runnable` reads (`retry_not_before`, `resumable`, `code`/`reason`) (R24–R27).
- IMPLEM-017: each AC maps to rows. The table header row groups them.
- IMPLEM-018: the runtime reads no other language, so C3.8 does not apply.
- Not applicable: IMPLEM-001 (no earlier rounds), IMPLEM-004 (no recursive helper is planned; `runnable` and health are flat queries), IMPLEM-005/006 (no shadowing or API recognition), IMPLEM-009/011/013 (no new tool environment, no second correction, no path containment).

## Facts from the code that shape the design

1. `RecentPolling.run_due` is live-gated. Whenever `LiveXConfig.unavailable_reason()` is set, it returns `waiting`, and it never uses the offline `OfflineXRoute`. The offline `RecentMonitoring.poll` is human-operator only. With `x_recent.mode = "simulated"`, the runtime can never collect a window. See Q1.
2. `ScheduledDiscovery.tick` allows a non-human only if it is in `TaskAuthority.schedule_automations`. Today `ReviewApp` passes none, so S09 must add the runtime automation, which is an authority change.
3. `AcquisitionTasks` has no cursor or not-before listing, so `runnable` is new. Every `run_one` on a nonterminal task increments `recovery_count` and appends to `resumed_by`. A loop that re-resumes waiting tasks each tick would inflate those counts, so AC7 adds backoff and AC4 makes `runnable` read-only.
4. Worker failures are terminal (`attempt_limit` = 1, never incremented). The spec's "exponential capped retry for safe local/read failures" can therefore only mean: re-resuming waiting tasks whose owner marked them resumable, and re-calling a component after a local database or filesystem error. It never revives a failed task. AC7 states this as a closed classification W.
5. The existing maintenance operations have no bounds:
   - `EvidenceStore.expire()` has no limit and spans every workspace in the schema.
   - `reconcile_orphans()` has no limit.
   - `KnowledgeStore.reconcile(dataset_id, ...)` needs a dataset and has no limit.

   Knowledge runs built from task support have `dataset_id IS NULL`, so dataset-scoped reconcile never reaches them. See Q2–Q4.
6. Volume detection (`QuantitativeAlerts.detect`) is human-only and takes an explicit baseline window. The spec's "monitoring handlers register volume … idempotently by exact windows/method versions" needs automation authority and a baseline rule. See Q5.
7. The S02 TOML has `defaults.runtime_interval_seconds` (1–3600, default 60) documented "kept for S09". The contract reuses it as the loop interval. Every new `[runtime]` key is required, with no default (OFR-E03 "no invented defaults").
8. `/readiness` is a review-app route outside `/api/v1`. Changing its `runtime` section is a behaviour change (R36), not an `/api/v1` change.
9. S16 (health screen) and S29 (inbox/email) are not implemented. Under the shared contract's rule, S09 provides `health()` and the component registry, and the later spec makes the integration unconditional.

## Design (as written in the contract)

- **Process model:**
  - There is one process per runtime instance, `smi-runtime run`.
  - Schedule, polling, volume and maintenance run on the main loop. Task executions run in a bounded thread pool of `max_concurrency` slots that persists across ticks.
  - A slow source therefore holds one slot only, and polling, schedule ticks and heartbeats keep running (S09-A03).
  - Each pool thread opens its own `TaskExecution` session, as `run_one` already does.
- **Identity:** each instance holds a session advisory lock. Death releases it, and health derives `stale` from the missing lock or an old heartbeat. This needs no lease logic.
- **Maintenance:** it runs under a workspace try-lock, so two instances do not double-run it.
- **Configuration:** it is read once at start, and the digest is stored per instance, so a configuration change needs a restart (S09-A04).

## Questions for the product owner

**Q1. How does the runtime collect recent-X windows in a simulated pilot (S09-A01)?**
- (a) The runtime polls only through `RecentPolling.run_due`, the live-gated path. Tests and A01 use `x_recent.mode = "provider"` with gates true and a simulated HTTP transport injected at the trusted test seam that S19 already uses. Without live gates, the polling component reports `waiting` with the installed gate reason.
- (b) Add a simulated route to `RecentPolling`: with `x_recent.mode = "simulated"`, `run_due` collects from the configured `OfflineXRoute` fixture. This is a new polling owner behaviour and needs ADR 0023 text.
- (c) The runtime calls the offline `RecentMonitoring.poll` with new automation authority.
- **Recommendation: (a).** No new owner behaviour, and the live-path proof is closest to real use.

**Q2. How is the maintenance per-tick bound applied to operations that accept no limit?**
- (a) Add keyword-only `limit=None` parameters to `EvidenceStore.expire`, `reconcile_orphans` and `KnowledgeStore.reconcile`. `None` keeps the CLI behaviour byte-identical. The runtime passes the remaining `max_items`. This is a bound, not a new lifecycle rule.
- (b) Bound only the number of datasets reconciled per tick, and leave each call unbounded.
- **Recommendation: (a).** Only (a) gives a real per-tick bound, as the spec requires.

**Q3. Should runtime `expire` cover only the configured workspace?**
- (a) Add an optional `workspace_id` filter that the runtime uses. The CLI keeps its all-workspace behaviour.
- (b) The runtime calls today's cross-workspace `expire`.
- **Recommendation: (a).** Ingestion's AGENTS.md forbids purging another workspace while serving a normal reader. A runtime configured for one workspace should not act on others.

**Q4. Knowledge runs built from task support have no dataset, so reconcile-knowledge never reaches their copies. What does A05 require?**
- (a) Keep the three existing operations exactly. Verify A05 with dataset-backed knowledge. Record the task-run gap as a known limit in docs/tasks.md and the report. Current reads of those runs already recheck policy.
- (b) Extend reconcile to task-built runs. This is new lifecycle logic, which the spec excludes ("no new lifecycle logic"), so it would need a spec change.
- **Recommendation: (a).** If the owner reads A05 as requiring (b), that is a SPEC CONFLICT between §Scope "no new lifecycle logic" and S09-A05 "reconciles dependent copies".

**Q5. Volume handler: authority, baseline and method.**
- (a) Add the runtime automation to the volume owner's allowed automations. After each collected window D, detect with baseline B = the same topic and activation window whose end is D's end minus the cadence. Use method v1 and request ID `runtime-volume:<method>:<D>:<B>`. Without B, make no call.
- (b) Defer the volume handler to a later monitoring ticket and remove `volume` from the components. The spec sentence would then stay unmet in S09.
- (c) As (a), but the baseline is a configured fixed window per topic.
- **Recommendation: (a).** It is idempotent by exact windows and method version, as the spec states, and adds no new detection rule.

**Q6. Process and supervision model.**
- (a) One process, with a main loop plus a bounded task thread pool, as in the design above.
- (b) Separate processes per component, under a supervisor.
- **Recommendation: (a).** The spec excludes a broker and microservices, and (a) meets the fairness requirement.

**Q7. Service packaging.**
- (a) `docs/user-guide.md` documents one launchd plist and one systemd unit that run `uv run --locked smi-runtime run --config <path>`. `restart_policy` maps to `KeepAlive`/`Restart=`. A test checks that the documented argv equals the tested argv.
- (b) Add a runtime service to `compose.yaml`. That needs an image with the project installed, which does not exist today.
- (c) A CLI command prints the service definition.
- **Recommendation: (a).**

**Q8. Is backoff state per instance (memory) or persisted?**
- (a) Per instance. A restart retries at once, and each instance spaces its own retries.
- (b) Persisted per task in the runtime schema. That is a fourth table and is shared across instances.
- **Recommendation: (a).** The owner locks already prevent double effects, and a restart is a natural re-evaluation point.

**Q9. Should the new `smi-runtime` CLI reject abbreviated flags and subcommands?**
- (a) Yes, with `allow_abbrev=False` and exact subcommand names. Rejections exit 2 with `invalid_arguments`.
- (b) Keep the S02 parser behaviour, which preserves unambiguous abbreviations.
- **Recommendation: (a).** This is a new entry point with no existing abbreviation users (catalog C3.2). The configuration AGENTS.md rule applies to the existing `smi-ingest`/`smi-review` parsers.

**Q10. Stale threshold.**
- (a) An instance whose lock is held but whose heartbeat is older than 3 × interval is `stale`.
- (b) A separate configured `stale_after_seconds`.
- **Recommendation: (a).** It adds no new key, and 3 × interval tolerates one slow tick.

**Q11. Should tasks that wait on a configuration gate (for example `live_discovery_disabled`) be retried?**
- (a) Yes, under the AC7 capped backoff. A resume makes no dispatch, so it is safe.
- (b) Only once per instance start, since gates change only with configuration.
- **Recommendation: (a).** (b) is simpler but hides cost-refusal and allowance waits that clear without a restart.

## Risks

- **Diff size:** it can pass 2,000 lines, which triggers the risk-tier sign-off.
- **Authority:** three owners gain an automation actor (AC3).
- **Protected files:** the new and updated AGENTS.md files need exact human approval before the green record. The approval must be prepared before handoff.
- **Real-process tests:** A02 kill tests use real subprocesses and `pg_locks`. Keep them scoped to the test schema's sessions (IMPLEM-012).

## Plan-gate decisions applied (S09-gate-merge)

Source: `answers/S09-ans-gate-decisions.md`, cards S09-L and S09-Q1 to S09-Q11, all option (a). I read only the DECISION and RULE lines. The binding constraints are copied to `reviews/S09-constraints.md` (1–12). Every "(Qn)" marker was removed from the contract. The status line now cites the decisions and constraints.

- **S09-L, full lane (constraint 12):** the header was already `Lane: full`. Unchanged.
- **Q1 (constraint 1):** the marker was removed from the standard configuration.
  - AC5 `polling` now states that windows are collected only through `run_due`, and that an absent live gate gives `waiting` with the installed gate reason and no collection.
  - The draft did not state this case, so one row was added: R57 (`x_recent.mode = "simulated"` gives `waiting`/`live_x_disabled`, no window, no HTTP request).
- **Q2 (constraint 2):** AC9 now states that the `limit` and `workspace_id` parameters are optional and keyword-only, that the operations behave as installed without them, and that the CLI passes neither. The markers were removed from AC9, R39 and Interfaces.
- **Q3 (constraint 3):** covered by the AC9 text above (`expire(limit=..., workspace_id=...)`, CLI unchanged). The markers were removed.
- **Q4 (constraint 4):**
  - AC9 adds a "Known gap" line.
  - AC16 makes `docs/tasks.md` record the exact gap sentence.
  - AC17 makes the final report record it.
  - Out of scope names the follow-up ticket "Reconcile task-built knowledge runs (dataset_id NULL) after source withdrawal or expiry", to be filed in the local tracker.
  - A05 stays tested with dataset-backed knowledge (R50).
  - The rule "keep the 3 existing operations unchanged" is applied together with constraint 2: their installed behaviour is unchanged when no limit or workspace filter is given (AC9, R39).
- **Q5 (constraint 5):** the rule equals the draft AC8 (same topic window one cadence earlier, request ID from the method and both windows, no call without a baseline). Only the markers were removed (AC3, AC8, R55, Interfaces, Risk flags).
- **Q6 (constraint 6):** the rule equals the draft AC6 (one process, main loop, bounded task thread pool). Unchanged.
- **Q7 (constraint 7):** AC13 now states the test that the command in each definition equals the tested command. R46 already verified it. The marker was removed.
- **Q8 (constraint 8):** AC7 now states that backoff is held in memory per instance and that a new instance resumes each due task at once. R42 adds the restart-at-480 s resume.
- **Q9 (constraint 9):** the rule equals the draft AC13 and R16 (exit 2). The markers were removed.
- **Q10 (constraint 10):** the rule equals the draft AC10 (lock held and heartbeat older than 3 × interval gives `stale`). The marker was removed.
- **Q11 (constraint 11):** AC7 now states that a resume of a gate-waiting task makes no source dispatch while the gate is closed. R42 adds "zero provider requests".

The result is 17 ACs (unchanged) and 57 rows (R57 added). No decision was left unapplied. The gap-examination decisions will be applied by a separate merge task.
