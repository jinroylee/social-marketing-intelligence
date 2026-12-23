# S20 plan-gate cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S20: "Operate independent topics, activation and alert history". A marketer configures and explicitly activates an independent monitoring topic and inspects its windows, alert history and original alert evidence, in the new monitoring screen M1 (no campaign or knowledge base needed). Deliver topic revision, activation and pause, method, cadence, bounds and retention controls, the actual last collection and health, alert history and snapshots. Saving topic settings grants no recurring live authority; configuration edits need a fresh activation. Retire the old pages that M1 replaces once parity tests pass.

Requirement text:
- "Saving topic settings grants no recurring live authority. Configuration edits require fresh activation."
- "Unknown poll response stays waiting with liability. Pause leaves in-flight history intact. A withheld alert keeps source-free historical identity."
- "Monitoring is accessible with no campaign or populated KB. Saturation, receipt-time bounds and live-page method outcomes are shown unconditionally. Use the shared freshness utility."
- Already decided by the product owner: W02 (the three live-page measurement rules) is accepted at this plan; the coordinator records it. The coordinator also allows the listed protected-file and existing-test edits.

**S20-Q2 — Which old pages does S20 retire?**
- (a) All monitoring pages. The promotion and investigation forms then have no place until S22.
- (b) Topic, capture and assessment pages and their five form routes. The window page (promotion form) and the two alert pages (investigation form) stay until S22, and M1 links to them.
- (c) None. This does not agree with S20-A05.
- Recommendation: (b).

**S20-Q3 — Old version 1 pairs after enablement.** Each old same-activation pair gets one new assessment, so an alert can appear for an old window.
- (a) Accept. The alert shows the original window times.
- (b) Limit the runtime to windows collected after the enablement. This needs a stored start time.
- Recommendation: (a).

**S20-Q4 — Request identity of pause and offline collection.** The owners store no request ID for these two commands.
- (a) Keep them idempotent by activation ID and by topic and window end. No table change. The person who paused is not recorded.
- (b) Add columns for the request, the person and the time of a pause. This needs a migration.
- Recommendation: (a) for S20.

**S20-Q5 — Source policy and thresholds.** Do they stay trusted operator work, shown read-only in M1?
- (a) Yes. (b) Add browser commands, with a new authority design.
- Recommendation: (a).

**S20-Q6 — Snapshot investigations in M1.**
- (a) A read-only list of the newest 50 with links to the existing pages. (b) Replace the snapshot pages now.
- Recommendation: (a).

**S20-Q7 — Activation from the browser.** Today only trusted Python and the CLI activate recurring collection.
- (a) The configured monitoring operator can activate and pause in M1, with an explicit confirmation of the version and the first interval. The worker gates, the credentials and the cost limits stay separate.
- (b) Keep activation in the CLI and show only its state. This does not agree with the spec's user outcome.
- Recommendation: (a).

**S20-Q9 — Labels on the kept English alert pages.** May S20 add "at least" before a lower-bound count on these pages?
- (a) Yes. (b) Leave the pages until S22; they then show a lower bound as an exact count after enablement.
- Recommendation: (a).

**S20-Q10 — Resume on an interval that was already attempted.**
- (a) M1 refuses it with `monitoring_poll_interval_attempted` and suggests the next free boundary. The CLI and Python calls do not change.
- (b) Refuse it for all callers. This changes a pinned test.
- (c) Allow it. The topic can stay blocked with no collection.
- Recommendation: (a).
