# Vote C7 — claude-2

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- `src/smi_tasks/store.py:229` docstring: "None when the next tick admits it, else its refusal code". The body runs only `_scheduled_route(route_authority, True)`; `submit_scheduled` then applies the policy gate at `store.py:289-291` (`source_policy_disallows_discovery`), which `scheduled_live_authority` never checks. DR1 `_live_authority` (`src/smi_review/schedule_reads.py:261-262`, docstring "with the refusal code of the next tick") maps None to `current`.
- Reachable without synthetic data: `OfflineRoute.snapshot()` (`contracts.py:86+`) accepts a live manifest whose `policy.can_process` is boolean `false`, and DC2 `live` (`schedules/__init__.py:333-351`, `_live_authority`) records it with no policy check.
- Own end-to-end probe at the review head through the owner APIs and the managed review database (`scratch-vote-C7-claude-2/test_c7_vote.py`; `dbtest_lock.sh --managed review`, run review-20261220051929-75537): live manifest with `can_process: false`, `save_settings`, DC2 live, then `scheduled_live_authority` and the owner tick:
  ```
  DC2 live -> {'status': 'activated', 'version': 2, 'mode': 'live'}
  scheduled_live_authority -> None
  tick occurrences -> [('refused', 'source_policy_disallows_discovery')]
  scheduled_live_authority after tick -> None
  ```
  So DR1 shows `live_authority {state: current, reason: null}` while each tick refuses each occurrence.
- Requirement: contract E42 requires "DR1 `live_authority` and the result of `submit_scheduled` at the next tick: equal on each version and day". The contract definition "Live authority state" (line 21) is narrower: it compares the recorded authority and lists only the codes `live_discovery_disabled`, `offline_task_route_unconfigured`, `live_schedule_route_configuration_changed` or a route snapshot code. The code matches that definition. The docstring at store.py:229 (and the DR1 docstring) and E42 claim more than the code does. That is doc/contract drift.
- Severity MINOR: this is a wrong docstring and an E42 overclaim. The operator still sees the refusal reason on each occurrence row. The trigger is an operator manifest that disallows processing. No data is damaged and no wrong admission happens.
- Small related drift (not part of this claim): contract line 328 says `submit_scheduled` calls `scheduled_live_authority`. It calls `_scheduled_route`.

{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
