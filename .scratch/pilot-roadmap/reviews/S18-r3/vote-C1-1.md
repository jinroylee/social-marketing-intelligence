Vote: REAL. Severity: MAJOR. own_repro=true.
At pinned HEAD 560e3546009ce1631f95d864cb803bcaa43f0309, graph-state.mjs:470–476 ends a policy target without adding its metadata; :459 adds metadata only for outcome.page.
Binding S18-G14 says “a frontier map of all page frontiers”; AC5 R10 requires earliest checked_at, earliest display_valid_until, and one frontier entry for each applied page. S18-G15 lets policy responses end their target successfully, with no metadata exemption.
Independent probe uses the existing serve() world through reducer events: open/header/seed, expand A, expand m, withdraw m, revalidate; separately, apply two A pages, revalidate A page 1, then withdraw before its cursor continuation. PR composition at graph_routes.py:108 and contracts.py:110 supplies governed metadata for these actual policy statuses. This is a documented caller path (E61/E110), not synthetic-only input.
Command: node /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/vote-C1-1/probe.mjs
Literal output:
```text
{"status":"root_unavailable","replay_ok":true,"expected_checked":"2026-10-01T00:00:00Z","actual_checked":"2026-10-01T00:00:05Z","expected_until":"2026-10-01T00:00:30Z","actual_until":"2026-10-01T00:00:35Z","expected_frontiers":3,"actual_frontiers":2}
{"at_required_deadline":"2026-10-01T00:00:30Z","freshness_available":true}
{"status":"restart_required","replay_ok":true,"expected_frontiers":3,"actual_frontiers":2}
```
The probe connects the root-unavailable aggregate to the real createFreshness implementation with deterministic clocks/timers; it remains available at the required aggregate deadline. The continuation restart probe independently confirms its missing frontier entry. No database/provider/full suite used.
```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
```
