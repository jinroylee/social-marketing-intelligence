REAL — MAJOR — own_repro=true
Voter: claude-2; candidate: C1; pinned HEAD verified: 560e3546009ce1631f95d864cb803bcaa43f0309.
Evidence:
- Binding S18-G14 requires the earliest times and “all page frontiers”; AC5 R10 requires one frontier entry for each applied page. E109 permits differing metadata; G15/E110 explicitly apply policy pages during replay. There is no policy-metadata exception.
- At graph-state.mjs:457–480, only outcome.page appends replay.metas; the policy outcome ends its target without metadata. replayEnvelope at :428 therefore computes its minimum and frontier from an incomplete set. The oracle at graph-state-check.mjs:533 explicitly excludes the two policy statuses.
- Real documented path: expand an existing root, then focus revalidation; the owner emits root_unavailable at pages.py:499 and compose_governed wraps it at graph_routes.py:108. The surviving seed remains governed until 00:00:35 instead of the required policy deadline 00:00:30.
- Independent cursor-path restart_required probe first applies two branch pages, replays page 1, then returns restart_required for its cursor: only 2 frontier entries instead of 3. This avoids depending on a first-page restart response.
- Probe uses existing reducer/session and mounted graph harness with real transport/freshness, simulated server/clock; no DB or provider calls. Both tested statuses are real owner outputs. Wrong reachable behavior is MAJOR.
Reproduction: node /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/vote-C1-2/probe.mjs
Literal output:
```text
{"kind":"reducer","status":"root_unavailable","checked_at":"2026-10-01T00:00:05Z","display_valid_until":"2026-10-01T00:00:35Z","frontier":{"seed:0":{"knowledge":"seed"}}}
{"kind":"mounted","status":"root_unavailable","at":"policy deadline","withheld":null,"nodes":1,"aggregateDeadline":"2026-10-01T00:00:35Z"}
{"kind":"mounted","status":"root_unavailable","at":"seed deadline","withheld":"unavailable","nodes":0}
{"kind":"continuation","status":"restart_required","ok":true,"expectedFrontierEntries":3,"actualFrontierEntries":2,"frontierValues":[{"knowledge":"seed"},{"knowledge":"branch-first"}]}
```
```jsonl
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
```
