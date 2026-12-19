# Vote C7 — claude-1

Vote: REAL
Severity: MINOR (doc drift that misstates behaviour; REVIEW.md:31)
own_repro: true

Evidence:
- Own run at tree 0b1e4925 (venv in my scratch dir, nothing written in the tree):
  `UV_PROJECT_ENVIRONMENT=<scratch>/venv uv run --locked --offline python probe_live_authority.py live-manifest-noprocess.json`
  ```
  scheduled_live_authority -> None
  submit_scheduled policy gate passes -> False
  ```
- Reachable on a real operator path, not only via the probe:
  - `OfflineRoute.snapshot` (contracts.py:99-111) accepts a live manifest with `can_process: false` (it checks only that it is a bool).
  - DC2 `live` -> `ScheduledDiscovery._live_authority` (schedules/__init__.py:342-351) -> `route.discovery_authority()` records it; it has no policy gate.
  - DR1 `_live_authority` (schedule_reads.py:255-262) -> `scheduled_live_authority` -> only `_scheduled_route` -> None -> `{state: current, reason: null}`.
  - Each tick: `submit_scheduled` (store.py:290-292) raises `source_policy_disallows_discovery`; tick (schedules/__init__.py:513-517) records the occurrence `refused` with that code.
- The texts that are wrong:
  - store.py:229 docstring: "None when the next tick admits it, else its refusal code". The next tick does not admit it.
  - schedule_reads.py:256 docstring also says "`out_of_date` (with the refusal code of the next tick)" (same drift).
  - Contract E42: "DR1 `live_authority` and the result of `submit_scheduled` at the next tick: equal on each version and day". Not equal here.
- Why MINOR and not MAJOR: the contract's own definition "Live authority state" (S16-G7) says None "when the recorded authority equals the authority that `submit_scheduled` builds now" and lists the codes (`live_discovery_disabled`, `offline_task_route_unconfigured`, `live_schedule_route_configuration_changed`, route snapshot codes). `source_policy_disallows_discovery` is not in it. So the DR1 value matches the definition; only the docstrings and E42 overclaim. The refusal is still visible in DR1 `occurrences[].reason`.

{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
