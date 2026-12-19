# S16 round 1 — L2 hostile inputs

Source inspected at pinned activation HEAD b3e11fbcb33f47eb1c1da55674abcfbdb09ac77d; S16 product head 7b91a8525e000b1b5d15b267eb20f26ebcfd82fa. No baseline filtering or voting performed.

Reproduction artifacts are in this directory. Database probes ran exclusively through the managed review wrapper after the lead granted the slot. The two successful runs were `review-20261219213549-39836` (4 probes) and `review-20261219213652-40884` (2 probes). Their exact successful launch commands are retained in `L2-db-commands.sh`; literal output is retained in `L2-probe.log` and `L2-probe2.log`. The first attempted launch failed to import conftest before any test ran; the corrected launches explicitly insert the selected source/tests paths.

For concise reproduction, `L2-db-run.py` packages the same sys.path setup and pytest arguments used in those successful `python -B -c` launches. After obtaining an exclusive database slot, use:

```sh
OUT=/Users/makinarocks/smi-h2/outputs/review/6f2fb8c7d60648e3adf4b76a3f678fac/dispatches/S16-r1-review
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B "$OUT/L2-db-run.py"
```

## S16-R1-L2-1 — An oversized current document is unreadable to the read but executable to every command

- Class: **hostile-input** (C3.6; also C5.5). Severity: **MAJOR**.
- Locations: `src/smi_tasks/schedules/__init__.py:143` (`document_readable`), callers at `:313` (`_command`) and `:473` (`tick`).
- Expected: S16-Q4 and contract AC14 require an oversized stored document to read as unreadable. AC14 then requires DC1, DC2 live and DC3 on unreadable current state to return 409 `schedule_state_unreadable` and write no row; DC2 offline is exempt only when *only the mode* is unreadable. AC4 puts this refusal before current-mode checks. E12 explicitly admits oversized historical documents through the unchanged owner `configure`.
- Actual: `document_view` enforces the byte bound, but `document_readable` only calls `_validate`, which has no byte bound. DC1 saves a new version, DC2 activates/deactivates it, and DC3 creates occurrences using the same document DR1 cannot show. A DC2 offline request on the initially offline oversized document instead returns `schedule_activation_unchanged`, also skipping the required unreadable-state refusal.
- Reachability: **real input**. The probe uses the documented retained `configure` owner, not SQL or a mock, to save four valid keyword entries with 30 distinct 499/500-code-point control-text subject IDs each. Its document is 359,404 encoded bytes; every individual owner field is valid. No provider is called.
- Reproduction: run the managed command above with `-k 'oversized_current or oversized_activation'`. Literal observed output (UUIDs shortened only in the explanatory line below; all literal receipts are in the logs):

```text
VALID_LEGACY_DOCUMENT_BYTES 359404
OVERSIZED_DR1 200 {'state': 'unreadable', 'code': 'schedule_value_unreadable'}
OVERSIZED_DC2 409 {"code": "conflict", "phase": "command", "retry_kind": "new-human-request", "next_action": "new-request", "reason": "schedule_activation_unchanged"}
OVERSIZED_DC1 200 {"status": "saved", "version": 2, "mode": "offline", "created_occurrence_ids": null, "missed_days_not_replayed": null, "no_occurrence_reason": null}
OVERSIZED_DC2_LIVE 200 {"status": "activated", "version": 2, "mode": "live", "created_occurrence_ids": null, "missed_days_not_replayed": null, "no_occurrence_reason": null}
OVERSIZED_DC2_OFFLINE 200 {"status": "deactivated", "version": 3, "mode": "offline", "created_occurrence_ids": null, "missed_days_not_replayed": null, "no_occurrence_reason": null}
OVERSIZED_VERSIONS [{'n': 3}]
```

`OVERSIZED_DC3` in `L2-probe.log` is HTTP 200 `acknowledged` with four actual created occurrence UUIDs. All instances found: DC1, both DC2 directions, D1 DC3, and their shared owner `tick`/state-readability predicate. These cases are new evidence beyond the decided damaged-document fixes: the document passes `_validate` and exceeds only the separately required byte bound.

## S16-R1-L2-2 — Recovery reads bypass stale-response protection

- Class: **hostile-input** (out-of-order response input; C6.12). Severity: **MAJOR**.
- Locations: `src/smi_review/static/client/schedule-form.mjs:238`–`:261` (`resolveRead`, loadCurrent and keepMine branches).
- Expected: AC11 R1/R6 and E58 require an older DR1 response to change nothing and never replace a newer read. R5 requires recovery to use the applied current read, and R9 forbids a save when the newest allowed actions lack `configure_schedule`.
- Actual: both recovery branches ignore the false result of `apply`. Load current replaces the editor and base with an older response while keeping the newer `stored` value. Keep mine sends DC1 with the older head, and even sends after a newer live-state read removed the configure action.
- Reachability: **real event order**. A user with a save conflict requests recovery; the normal freshness timer/focus read starts afterward and answers first. The recovery response arrives last. The probe uses the real exported reducer, with owner-valid documents and versions.
- Reproduction: `node "$OUT/L2-reducer.mjs"`. Literal output:

```text
loadCurrent recovery read [{"kind":"read","seq":1}]
loadCurrent timer read [{"kind":"read","seq":2}]
loadCurrent before old response {"stored":4,"base":1,"edited":8}
loadCurrent after old response {"stored":4,"base":3,"edited":20,"effects":[]}
keepMine recovery read [{"kind":"read","seq":1}]
keepMine timer read [{"kind":"read","seq":2}]
keepMine before old response {"stored":4,"base":1,"edited":8}
keepMine after old response {"stored":4,"base":3,"edited":8,"effects":[{"kind":"command","command":"save","requestId":"00000000-0000-4000-8000-000000000002","body":{"request_id":"00000000-0000-4000-8000-000000000002","expected_head":3,"payload":{"timezone":"UTC","daily_at":"09:00","lookback_days":8,"daily_allowance":50,"keywords":[]}}}]}
keepMine newer live read then older offline read {"stored":4,"allowed":["change_activation","tick_schedule"],"effects":[{"kind":"command","command":"save","requestId":"00000000-0000-4000-8000-000000000002","body":{"request_id":"00000000-0000-4000-8000-000000000002","expected_head":3,"payload":{"timezone":"UTC","daily_at":"09:00","lookback_days":8,"daily_allowance":50,"keywords":[]}}}]}
```

All affected instances found are loadCurrent's unconditional editor/base replacement and keepMine's use of the stale read's version/actions. This differs from decided E90: that decision covered a successfully applied blocking read followed by a successfully applied permissive read; here `apply` explicitly rejects the late response.

## S16-R1-L2-3 — The allowance fallback trusts an invalid cap from the configuration document

- Class: **hostile-input** (C3.7). Severity: **MINOR** (SQL-only synthetic corruption).
- Location: `src/smi_tasks/schedules/allowance.py:137`.
- Expected: AC14/S16-Q7 require each damaged decoded field to read unreadable. The schedule document cap is 1–100,000; the allowance read's docstring explicitly promises unreadable for a damaged configuration cap. This is the fallback from `keyword_schedule_configurations.document`, not E27's intentionally unrestricted positive SQL `scheduled_post_days.allowance_limit`.
- Actual: when no current-day allowance row exists, every positive Python integer is accepted from `document.daily_allowance`, including 100,001 and `10**400`. The same DR1 body marks the current document's cap unreadable but presents that damaged cap as an actual limit and remaining allowance. Negative, text and list controls are correctly unreadable.
- Reachability: **synthetic stored-value tamper**, within the mandated SQL corruption tests. A missing day row normally occurs on a later day before the first tick/save; the probe deletes the existing day row to enter this real fallback path, then tampers the document with SQL and reads the real D1 API.
- Reproduction: managed command with `-k fallback_huge`. Literal excerpt from `L2-probe2.log`:

```text
FALLBACK_CAP 100001 200 current= {'state': 'unreadable', 'code': 'schedule_value_unreadable'} allowance.limit= 100001 remaining= 100001
FALLBACK_CAP -1000000000000 200 current= {'state': 'unreadable', 'code': 'schedule_value_unreadable'} allowance.limit= {'state': 'unreadable', 'code': 'schedule_value_unreadable'} remaining= {'state': 'unreadable', 'code': 'schedule_value_unreadable'}
```

The log also contains the complete 401-digit positive `10**400` in both `allowance.limit` and `remaining`. All instances found: this fallback's limit and its derived remaining value, via both `ScheduledPostAllowance.read` and DR1.

## S16-R1-L2-4 — DC3 crashes when the stored current-version pointer has no configuration

- Class: **hostile-input** (C3.7). Severity: **MINOR** (SQL-only synthetic corruption).
- Location: `src/smi_tasks/schedules/__init__.py:468`.
- Expected: AC4 explicitly requires 409 `schedule_state_unreadable` for an unreadable current version/state before any write. The DC1/DC2 implementation already treats a missing `current` configuration this way at line 313.
- Actual: tick indexes `configuration['document']` immediately after `fetchone()` with no missing-row check, raising instead of producing the named owner refusal. The API returns 503 with an uncertain-result retry. DR1 concurrently presents `version` 123 and `current.version` 1 as though both described the current configuration.
- Reachability: **synthetic SQL corruption**. Save version 1 normally, execute `UPDATE keyword_schedules SET current_version=123`, then call real DR1/DC3.
- Reproduction: managed command with `-k missing_current`. Literal output:

```text
MISSING_CURRENT_DC3 503 {"code": "unavailable", "phase": "command", "retry_kind": "unknown-external-response", "next_action": "inspect", "reason": null}
```

`L2-probe.log` also records the DR1 200 body beginning with `version: 123` and `current.version: 1`. The shared owner tick is affected for both D1 and runtime callers; the D1/DC2 owner path has the missing-row guard.

## Other probes and controls

- `L2-parsers.py`: 11 Unicode/literal-query cases passed (mixed CJK/Latin, fragments versus whole queries, NFC/NFD accents, full width, sharp-s and dotted-I folding, single CJK/particles, blank/punctuation/emoji, exclusion/negation literals). 11 parser cases passed (NUL, lone surrogate, 5,000-digit integer, duplicate JSON key, depth 40, huge/negative/leading-zero/non-ASCII DR2 paths).
- `L2-integers.mjs`: newline, carriage return, U+2028/U+2029, spaces, non-ASCII digits, exponent/hex/leading-zero spelling and 5,000-digit form input all refused with input preserved and no command.
- Real filesystem failure control: replace the configured live route manifest file with a directory before the first attempted activation write. The real snapshot filesystem failure maps to HTTP 400 reason null; configuration count remains unchanged (`FIRST_FS_ERROR_VERSIONS_UNCHANGED True`). S16 persistence itself is PostgreSQL, with no new file-save path.
- Runtime `components` tampered through SQL with a multidimensional text array, empty array and unknown component: real DR3 stayed HTTP 200.
- Stored day cap 100,001 remains a number as intentionally permitted by E27; it is not reported.
- No full suite/shared check rerun. Source `git status --short` stayed empty.
