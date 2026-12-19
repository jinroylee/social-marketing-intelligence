# Vote C5 — claude-2

Vote: NOT REAL
Severity: MINOR (would be at most doc-drift MINOR if accepted; I find no misstatement)

Evidence (own probes at tree 0b1e4925 / product 4fc773fc):
- tasks.md:394 "The HTTP schedule views and task views render them together with independent hard limits and honest outcomes with fewer records."
  The D1 screen is still an HTTP-served schedule view at `/schedules` and renders exactly this. `src/smi_review/static/client/discovery.mjs:434-446`
  `renderAllowance()` shows `schedule.allowance` fields plus `discovery.allowance.notThroughput`, `.fewerRecords`, `.independent`;
  DR1 also carries `route_basis.limits`. The sentence does not name `schedule_views.py` or any retired route; it stays true.
- tasks.md:398 "The operator must explicitly select live execution and save its exact route authority, as a later section describes."
  This matches DC2: the operator selects the confirmation and Activate live, and the owner saves a new version with the
  live route authority. The owner docstring at `src/smi_tasks/schedules/__init__.py:272-273` says
  "DC2: save the current document again with the live route authority". Contract AC4 uses the same word: "DC2 `live` saves the
  current document with the live route authority". The "later section" it points to (tasks.md:603) now describes DC2 and says
  "A settings save (DC1, save_settings) never changes the mode". Nothing claims that the settings save selects live.
- user-guide.md:730 "schedule configuration is protected by `expected_version` and has no `request_id` parameter".
  It follows the trusted Python `schedules.configure(...)` example, and `configure` still has no `request_id`:
  `src/smi_tasks/schedules/__init__.py:217 def configure(self, document, actor, *, expected_version: int, live: bool = False)`.
  Contract: "The owner `configure` does not change". The same section, line 710, describes the D1 steps separately.
  The sentence is accurate for the API it documents.
- AC16 / E34 / E37 list the stale phrases to change: tasks.md 396 and 603, and user-guide 82, 710 and 732. The diff b1220cd7..4fc773fc
  changed all of them. Lines 394, 398 and 730 are not in those lists, and they do not state behaviour that the code no longer has (REVIEW.md:18).
- At most, the wording at 398 ("select ... and save") could be clearer. That is a style issue, not drift that misstates behaviour.

{"candidate":"C5","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
