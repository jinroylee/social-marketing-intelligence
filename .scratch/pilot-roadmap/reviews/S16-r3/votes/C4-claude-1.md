# C4 vote — claude-1

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- Contract "D1 request errors": "The checks run in this order and only the first failure is returned ... 8. DC1 `timezone`: `invalid_keyword_schedule_timezone`. 9. Then the owner order of AC4." AC4: "After the request errors of the definitions, ... check, in this order: authority; the saved request; ...". The "Accounting time zones" definition makes membership the DC1 timezone rule ("`save_settings` (DC1) at version 0 accepts only a member"; the only exception is a zone equal to the stored one).
- Code at product head 4fc773fc: step 8 in `src/smi_review/schedule_reads.py:160-161` checks only `readable_zone(...)` (ZoneInfo loads). Membership (`ACCOUNTING_TIMEZONE_SET`) is checked in `src/smi_tasks/schedules/__init__.py:310-312`, after `require_schedule_operator` (:287) and the saved-request lookup (:300-305). The docstring at :285 states this order ("authority, the saved request, the timezone"), which is not the contract order.
- Own probe (scratch-vote-C4-claude-1/probe.py, default reviewer without the operator role, db=None, macOS host):
  'Factory'     member=False -> owner HTTP 503 schedule_operator_authority_required
  'posixrules'  member=False -> parser HTTP 400 invalid_keyword_schedule_timezone
  'utc'         member=False -> owner HTTP 503 schedule_operator_authority_required
  'asia/seoul'  member=False -> owner HTTP 503 schedule_operator_authority_required
  'Mars/Base'   member=False -> parser HTTP 400 invalid_keyword_schedule_timezone
  'UTC'         member=True  -> owner HTTP 503 schedule_operator_authority_required
  So a non-member that ZoneInfo loads gets 503 instead of the step-8 400. On Linux, `ZoneInfo('utc')` fails, so the same body gets 400 there: the first code depends on the platform (S16-G5 "same on every platform").
- Reused request ID: by code reading (:300-305 before :310), a non-member zone with a reused ID gives 409 `schedule_request_conflict`; I rely on the hunter's DB probe for the literal output (not rerun).
- Why MINOR: the request is refused in every order and nothing is written; only the first refusal code differs, for a non-operator or a reused ID with a hand-made body (the client select offers only members). The accepted set itself is closed and platform-independent (the owner membership check runs before any write for an operator). Note: the stored-zone exception needs stored state, but the owner could read it before authority; it does not make the step-8 order unimplementable.

{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
