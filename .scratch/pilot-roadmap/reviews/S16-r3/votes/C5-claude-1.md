# Vote C5 — claude-1

Vote: NOT REAL
Severity: MINOR (if the lead overrules me, it can be no higher: it is a wording issue in docs, not a misstatement of behaviour)

Evidence (probe at tree 0b1e4925, product head 4fc773fc; literal output in scratch-vote-C5-claude-1/probe.txt):
- REVIEW.md counts doc drift only when the doc "state[s] behaviour the code no longer has". None of the three lines does that.
- tasks.md:398 "must explicitly select live execution and save its exact route authority, as a later section describes".
  This is what DC2 does. `change_activation` docstring (src/smi_tasks/schedules/__init__.py:273): "DC2: save the current
  document again with the live route authority". Lines 333-340: `route_authority = self._live_authority()`, then
  `_insert(... route_authority ...)` writes a new version. The operator selects live explicitly (DC2 `live` with a
  confirmation), and that command saves the route authority. The sentence does not say that the DC1 settings save
  selects the mode. The "later section" it points to (tasks.md:603) says that DC2 records the activation and that DC1
  never changes the mode. The trusted Python `configure(..., live=True)` (line 217, unchanged per the contract) also
  still selects live and saves the authority in one call. So the sentence is true for both paths.
- tasks.md:394 "The HTTP schedule views and task views render them ...". "Them" means the daily_allowance and the
  task counts. The D1 screen at `/schedules` is still an HTTP view of the schedule, and it renders the allowance
  (discovery.mjs:182 `renderAllowance();`, :434). "Views" is a generic noun here, not the module name `schedule_views.py`.
  The behaviour it describes (bounded limits and honest outcomes, with no promised fill) is unchanged.
- user-guide.md:730 "schedule configuration is protected by `expected_version` and has no `request_id` parameter".
  It comes right after the Python `schedules.configure(..., expected_version=0)` example and before "Later, use
  `schedules.read(human)["version"]`". It describes that Python call, which has no request_id (line 217). The contract
  says "The owner `configure` does not change". The candidate concedes that the line is true for this example. The
  D1 save request_id is documented in docs/local-review.md, the doc that AC16 names for DC1.
- None of the lines contains an AC16 removed phrase, and E34/E37 do not list them.

The candidate shows wording that predates S16. It does not show a doc that misstates what the code does now.

{"candidate":"C5","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
