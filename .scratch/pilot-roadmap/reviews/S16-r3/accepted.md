# S16 round 3 accepted findings (reviews/S16-r3/)

Tally: `python3 tools/tally.py reviews/S16-r3` (2 Claude-voter votes and 1 Validator vote for each candidate; a Claude lead ran verify, hunts, merge and votes because Codex was at its usage limit). Round 3 sends only accepted MAJOR and BLOCKER findings (harness v2.1 4.2). Accepted MINOR findings (C2, C3, C4, C7, C8) become known issues (reviews/S16-known-issues.md); C5 and C9 are rejected (2 of 3 votes NOT REAL). Open MAJOR after the last round with a step-back note that changed the method (implementor/S16-stepback.md): one more round without asking (harness v2.1 4.4). No Answerer decision was needed.

| ID | Tally severity | Validator severity | Result |
|---|---|---|---|
| C1 | MAJOR | MAJOR | fix (partial correction of S16-R2-C3) |
| C2 | MINOR | MINOR | known issue |
| C3 | MINOR | MINOR | known issue |
| C4 | MINOR | MINOR | known issue (position of the time-zone membership check; product decision, S16-G2 order stays) |
| C5 | MINOR | MINOR | rejected |
| C6 | MAJOR | MAJOR | fix |
| C7 | MINOR | MINOR | known issue |
| C8 | MINOR | MINOR | known issue |
| C9 | MINOR | MINOR | rejected |

## Validator correction instructions

### C1: REAL, MAJOR (PARTIAL of the accepted MAJOR S16-R2-C3)

**CORRECTION INSTRUCTION (C1).** Class: the end of the "edited since the send of a save" fact, and the base version after a receipt. Layers: the reducer and the checker oracle.
- **Behaviour to reach** (binding: AC11 R1, R6, R7, S16-G3, the S16-R2-C3 instruction):
  1. An edit, an added row or a removed row made after a save is sent sets the fact. It counts while the save is in flight, while its result is unknown, and from its `accepted` or `duplicate` receipt until the first DR1 read applied after that receipt.
  2. The fact ends only at a `conflict` or `refused` of that save, or at the first DR1 read that is applied, that started after the receipt (its sequence number is at least the one of the receipt's read effect), and that arrives while no command is in flight or uncertain.
  3. Sending another command (`save`, `activate`, `deactivate` or `tick`) does not end the fact.
  4. While the fact holds, an applied read replaces `edited`, `texts` and `fields_touched` only when `canonical(edited) === canonical(<document of the read>)`. Otherwise the edits stay and the form is dirty against that read.
  5. After an `accepted` or `duplicate` receipt, no DR1 read sets `base_version` below that receipt version (R7: "sets `base_version` to the receipt version"; R6: an older response never replaces a newer one).
  6. All other R1 behaviour stays.
  7. The class covers every document field: `timezone`, `daily_at`, both integer fields, keyword `key`, `query` and `subject_ids`, and adding or removing a row.
- **Non-binding mechanism.**
  - Keep the sequence number of the receipt's read effect in the state, for example `receipt_seq`.
  - In `send`, write `false` only when the fact is not already `true`.
  - In `apply`, end the fact only when `seq >= receipt_seq` and no command is open, and never lower `base_version` below the last receipt version in the clean branch.
  - Out of scope and left to the lead (intent not settled): the fact also ends at `conflict` and `refused` (`:343`, `:350`). The DC2 `expected_head = stored.version` side note of the candidate is also not part of this instruction.
- **Failing regression tests first,** in `tests/client/schedule-form.test.mjs` (a new S16 file, so no Risk-flags line). Each starts from `initialForm` at version 1 with cap 50 and all three actions.
  - Test 1: `R7, S16-R2-C3: an edit after the receipt stays when another command starts before the post-receipt read`.
    - Input: edit `daily_allowance` to `'55'`; `save r1`; `accepted {receipt: {status: 'saved', version: 2}}`; edit `daily_allowance` to `'50'`; `tick r2`; `loaded` (the read of the receipt, version 2, cap 55).
    - Expected: `edited.daily_allowance === 50`, `isDirty === true`, `base_version === 2`.
    - Repeat the input with `activate`, `deactivate` and `save` in place of `tick`.
    - Repeat with `readFailed` of the post-receipt read placed before the second edit, then the tick, its receipt and its read (v2, cap 55).
  - Test 2: `R7, R6: a read that started before the receipt neither ends the edit fact nor lowers the base`.
    - Input: edit to `'55'`; `save r1`; `readStarted` (seq 1); edit to `'50'`; `accepted` v2 (read seq 2); `loaded` seq 1 (v1, cap 50); `loaded` seq 2 (v2, cap 55).
    - Expected: `base_version === 2` after each load; at the end, `edited.daily_allowance === 50` and `isDirty === true`.
    - Repeat with `duplicate`, and with an exact `resend` after `uncertain`.
- **Checker** (`tests/client/schedule-form-check.mjs`).
  - Model the fact from the events with the binding boundaries above. It starts at an edit after a save is sent. A new command does not end it. It ends at a conflict or refusal of that save, or at the first applied read that started after the receipt while no command is open.
  - Add the oracle "after a receipt, an applied read never sets `base_version` below that receipt version".
  - At the head (before the fix), the default budget must find both paths (A at depth 6 and B at depth 7 in the hunter's variants).
  - Add one mutation for each new rule: `send` resets the fact; a stale read ends the fact or lowers the base. Expect the checker to fail on each.
- **Scope limits.**
  - Change only `schedule-form.mjs` (`send`, `apply`, the `accepted` and `duplicate` branch), the checker and the new tests.
  - Keep the event alphabet, the default budget, `release` (E90), the S16-R1-C1 recovery rules, the R3 resend (S16-R2-C2), and the E74, E75, E77 and E107 tests unchanged.



### C6: REAL, MAJOR

**CORRECTION INSTRUCTION (C6).** Class: owner keys of a recorded route authority that the D1 display schema lacks. Layers: the client display schema and catalogs, and the schema-to-owner test.
- **Behaviour to reach** (binding: AC13 P23, AC10 "every visible text through `DISCOVERY_DISPLAY`", E41):
  - DR1 `current.route_authority` and DR2 `route_authority` show `supplementation_policy` as labelled fields, in EN and KO: `version`, `field`, `route`, `max_capture_age_seconds`, `expected_information_value` and `minimum_information_value` (the fields of `smi_tasks.supplementation.policy.SupplementationPolicy`).
  - They also show `discovery_policy` with the fields of `smi_tasks.discovery.policy.DiscoveryPolicy`.
  - A code value goes through a finite map with the unknown fallback.
  - Each new label is a `discovery.field.*` key in EN and KO.
- **Non-binding.** Add a test that renders the key set of `OfflineRoute.discovery_authority()`, with every optional policy configured, against `ROUTE_AUTHORITY`, so that a future owner key fails it.
- **Failing regression test first,** in `tests/test_discovery_display.py` (a new S16 file).
  - Input: build a live `OfflineRoute` with `supplementation=SupplementationPolicy()` and the live manifest fixture; run DC2 `live`; read DR2.
  - Expected: each key of `data.route_authority` is a key of `DISCOVERY_DISPLAY.configuration.route_authority`. The Node walk shows the `supplementation_policy` label and values in EN and KO, with no code token.
- **Scope limits.**
  - Change only `catalogs.mjs` (the schema, maps and EN/KO keys) and the S16 display tests.
  - No server or owner change, and no change to `authority_view`.


