# Vote C4 — claude-2

Vote: PRODUCT DECISION
Severity (if ruled real): MINOR
own_repro: true

Evidence:
- Code at 4fc773fc: parser step 8 (`src/smi_review/schedule_reads.py:160`) refuses only names `ZoneInfo` cannot load; membership in `ACCOUNTING_TIMEZONES` is checked in `_command` (`src/smi_tasks/schedules/__init__.py:310-312`) after `require_schedule_operator` (:287) and the saved-request lookup (:300-305). Docstring :285 states this order on purpose.
- Own probe (copy of scratch-L4/probe_tz_owner_order.py plus a membership print, in scratch-vote-C4-claude-2/, db=None, macOS):
  'Factory'     -> HTTP 503 reason schedule_operator_authority_required
  'utc'         -> HTTP 503 reason schedule_operator_authority_required
  'asia/seoul'  -> HTTP 503 reason schedule_operator_authority_required
  'Mars/Base'   -> HTTP 400 reason invalid_keyword_schedule_timezone (parser)
  platform darwin members 597
  'Factory' member=False readable_zone=True; 'utc' member=False readable_zone=True; 'asia/seoul' member=False readable_zone=True
  I did not rerun the DB probe for the reused-request-ID case; the code path (saved lookup before the membership test) confirms it.
- So the described behaviour is accurate. But the contract cannot be met literally:
  - "D1 request errors" puts step 8 (DC1 `timezone`) before step 9 (owner order: authority, then the saved request).
  - The same contract (Accounting time zones, S16-G5) says "A DC1 whose `timezone` equals the stored accounting timezone is accepted also when the stored name is not a member". So the membership refusal depends on stored state.
  - AC4 says the owner takes the lock and checks "authority; the saved request; ..." in that order. To read the stored zone before authority, the code would have to break that order.
  - For an operator with a fresh request ID, the result is the same on every platform (E103 holds: `utc`, `asia/seoul`, `Factory` -> 400; the accepted set is the exact 597). Only the first code of a request that fails two checks changes (503/409 instead of 400). No write happens in either case.
- Reading A: step 8 includes the exact membership test, which comes before authority and the saved request. This needs a read of the stored zone before authority, or a narrower stored-zone exception. Under this reading, C4 is REAL MINOR.
- Reading B: step 8 is the stateless check (the zone loads). Membership depends on state through the contract's own exception, so it belongs to the owner rules after authority and the saved request. Under this reading, the code is correct. The macOS/Linux difference affects only the code of a request that is already refused.
- The spec and the constraints do not choose between A and B (S16-G2 lists only the validation order, not where authority goes), so a product decision is needed.

{"candidate":"C4","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
