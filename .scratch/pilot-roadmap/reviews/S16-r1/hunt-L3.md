## S16-R1-L3-1

- Class: `behaviour-change` (C6.12; stale recovery reads compose incorrectly with the freshness read).
- Severity: MAJOR.
- Locations: `src/smi_review/static/client/schedule-form.mjs:239` and `:251`; consumer `src/smi_review/static/client/discovery.mjs:158`.
- Expected: Contract AC11 R1 says a `loaded` event below `last_read_seq` changes nothing; R6 and E58 say an older DR1 response never replaces a newer response. R9/E90 say that after a live read removes `configure_schedule`, `keepMine` sends nothing and keeps the edits. These apply to the reducer's documented recovery-read events as well as timer reads.
- Actual: `resolveRead` ignores the false result from `apply` in both recovery branches. `loadCurrent` then copies the rejected old response into `edited` and `base_version`. `keepMine` takes `allowed_actions` and `version` from that rejected response and sends DC1 even if the already-applied newer response removed `configure_schedule`. The screen can show current version 3 while its form has cap 65/base 2 from an older version; the keep-mine path can send a save with `expected_head: 2` while its current `allowed` contains no configure action.
- Input is real: a human edits a schedule, gets a conflict, and clicks Load current or Keep my edits. `discovery.mjs:158` performs this as a direct DR1 read, while the independently open shared freshness key can start its normal timer/focus read. A second tab saving or activating between the two reads produces the two version snapshots. Network response order can deliver the later freshness response first. No malformed stored state, SQL tampering, or synthetic-only input is needed.
- Decided list: this is new evidence, not the decided E90 case. E90 covers a blocked keep-mine read followed by a later read that permits saving; this reproduction covers an older recovery response arriving after a newer response and bypassing its stale-response guard.
- Reproduction:

  ```sh
  node /Users/makinarocks/smi-h2/outputs/review/6f2fb8c7d60648e3adf4b76a3f678fac/dispatches/S16-r1-review/L3-recovery-order.mjs
  ```

  Literal output:

  ```text
  {"purpose":"loadCurrent","recoverySeq":2,"newerSeq":3,"before":{"stored":3,"base":1,"edited":60,"allowed":["configure_schedule","change_activation","tick_schedule"]},"after":{"stored":3,"base":2,"edited":65,"allowed":["configure_schedule","change_activation","tick_schedule"]},"effects":[]}
  {"purpose":"keepMine","recoverySeq":2,"newerSeq":3,"before":{"stored":3,"base":1,"edited":60,"allowed":["change_activation","tick_schedule"]},"after":{"stored":3,"base":2,"edited":60,"allowed":["change_activation","tick_schedule"]},"effects":[{"kind":"command","command":"save","requestId":"22222222-2222-4222-8222-222222222222","body":{"request_id":"22222222-2222-4222-8222-222222222222","expected_head":2,"payload":{"timezone":"UTC","daily_at":"09:00","lookback_days":7,"daily_allowance":60,"keywords":[]}}}]}
  ```

- Every confirmed instance of this class: (1) `loadCurrent`, lines 239–245, overwrites edited document and base using a rejected response; (2) `keepMine`, lines 251–261, uses rejected permissions/head and can issue DC1. The checker also fails to enforce the same rule for these paths: `tests/client/schedule-form-check.mjs:99` explicitly excludes `loadCurrent` and `keepMine` from its older-read assertion; line 152 checks permission against `event.read.allowed_actions` instead of the current applied permission. The focused installed tests pass despite the reproduction:

  ```text
  node --test --test-name-pattern='R1 and R6|R5' tests/client/schedule-form.test.mjs
  ✔ R1 and R6: an older read changes nothing and a dirty form keeps its edits and base
  ✔ R4 and R5: a save conflict keeps the edits; keep mine saves them at the version of its read with a new ID
  ✔ E90, R5: keep mine while the schedule is live keeps the conflict and sends nothing; the deactivation read releases it
  ✔ E79: the checker finds the mutation of R5
  ℹ tests 4
  ℹ pass 4
  ℹ fail 0
  ```

Review probes: inspected the full-range diff inventory, changed owner/adapter/client code, existing-test edits, affected docs, and baseline schedule/route callers; searched ticket/legacy/live-save prose and repeated bounds; read the staged shared-check/full-suite records. Ran the recovery-order probe and the focused reducer tests above. No database command or full-suite rerun was performed. No additional confirmed candidate from the composition/regression/doc-prose checks.
