# S24 round 1 corrections: focused Validator check

- Step 0: `pwd` = `/Users/makinarocks/smi-h2/sources/validator/0dec873622af4d11a8959702791ad295/tree`; HEAD = `1b2ef8629e4d829640d3bc78497a7fcfd94510ba` (equal to the pinned SHA); `git branch --show-current` is empty (detached).
- Range: `60598d0d..1b2ef862` over `src tests tools docs`: 10 files. No product or test file changes after `18f63e19`.
- Result: C1, C2, C3 and C4 are corrected. C5 is corrected for the stale count, but its new text has one false sentence (V1). One more stale guidance sentence remains (V2).
- Counts: BLOCKER 0, MAJOR 0, MINOR 2.

## Findings

### V1 (MINOR, doc-drift, real input): the ADR 0021 amendment says that S24 adds the third retained alert method

- Location: `docs/adr/0021-pinned-local-alert-context.md:20`, first sentence: "S24 adds the third retained alert method."
- Expected: S24-D8 and this ticket ask for a true amendment. Contract E106 requires each sentence about the alert methods to hold "with four methods".
- Actual: three methods kept alerts before S24: volume, controversy and engagement (S23). The shift method is the fourth retained alert method. It is the third method that an alert investigation accepts.
- Evidence:
  - `src/smi_monitoring/engagement/AGENTS.md:3`: "the retained alert and local notification of each assessment (S23)".
  - `src/smi_monitoring/engagement/schema.sql:23`: table `monitoring_engagement_alerts`.
  - `docs/monitoring.md:5`: the engagement method "keeps engagement alerts" and "has no investigation".
  - `docs/architecture.md:187` has the correct form: "The context owner accepts the third alert kind `semantic_shift`".
- The second sentence ("An alert investigation now composes one of three ...") follows S24-D8 and is not part of this finding.
- Correction instruction: replace the first sentence with one that counts only the investigation, for example "S24 adds the third alert method that an alert investigation accepts.", and make the same change in the constant `S24_ADR_0021_AMENDMENT` of `tests/test_s22_docs.py` and `tests/test_s24_docs.py`; the rest of the ADR and the T23 assertions stay.

### V2 (MINOR, doc-drift, real input): the `/inbox` guidance lists three alert owners as "each alert owner"

- Location: `src/smi_review/AGENTS.md:73`: "`/inbox` composes the latest 100 source-free notifications of each alert owner (`QuantitativeAlerts`, `SemanticAlerts`, `EngagementAlerts`)". The same paragraph says "Each volume or semantic notification links to its alert address".
- Expected: AC16 requires this file to give the interface of the contract. AC9 puts the shift entries in `/inbox` after the engagement entries.
- Actual: `src/smi_review/app.py:259-260` adds `self.semantic_shift.notifications(self.actor)`. The sentence was true at the base `b552ca93` (line 71 there), and S24 made it false. Line 66 of the same file states the shift notifications, so the file contradicts itself, as in C4.
- Scope note: this is not one of the two statement forms that S24-D8 names (no method; two alert methods). It is the same kind of drift in a file that this round edited. It was present at `60598d0d`, so the corrections did not cause it.
- Correction instruction: add `SemanticShift` to the list and say that its notifications come after the engagement ones and link to `/monitoring/semantic-shift-alerts/<alert_id>`; keep the text "`EngagementAlerts`) beside the `CompletionInbox`", which `tests/test_s23_engagement_docs.py` requires (for example, put `SemanticShift` before `EngagementAlerts` in the list), so no existing test changes.

## Checks by item

### C1: corrected
- Wire probe, pair with `language_mix_incomparable`, six damaged forms (one item missing, one ID two times, item `true`, value `7`, `[]`, an `end` of 10^30): each gives MR8 200, `usable` false, both `coding` null, `comparison.state` `withheld`, `outcome` `not_assessable`, `support_purged` false. MR7 gives 200. MR10 gives null with `assessment_not_usable` and the point comparison `withheld`.
- The new test covers all three result limitations, the intact pair (`not_assessable`) and the snapshot (`not_assessed`).
- Damaged possible-shift alert: MR8 `withheld`; IR1 200 with `usable` false and no number; the inbox shows "Current derived finding cannot be read."
- Code: only the outcome argument of `_comparison` changed. Pairs that are purged, stopped before the call or have a damaged window keep their state.

### C2: corrected
- Damage of each of the 11 method fields outside `version` and `definition` (removed, then null), and `input_limit` `true`: `assessment_not_usable` for the owner with another version, the owner with another definition and the owner itself.
- `not_assessed` stays for an intact other version, an intact other definition and `v9` (intact or with a field removed). A damaged definition and `method` `true` keep `assessment_not_usable`.
- The older usable candidate wins over the newer damaged one (new test). E65, E84, E140 and E141 pass.

### C3: corrected
- Eight sets of times over three rows (now, NULL, infinity, -infinity, year 1, year 9999, 4713 BC, year 290000), with limits 1, 2 and 50 and with `topic`: MR7 200 and each row once, in one order. MR8 gives 200 for each row.
- A lost connection in `page` gives 503 `unavailable`.
- Other S24 instances: the shift owner has no other cursor page. `notifications` with a NULL `created_at` still gives the inbox page. IR1 and IR3 page tables of older owners, which are outside this correction.
- Observation, not a finding: `newest_for_windows` (`shift/store.py:561`) orders by `recorded_at DESC`, so a NULL time sorts first there and last in MR7. MR10 then names the row with the NULL time as the newest. No row is lost and there is no 503. The contract gives no order for a NULL time, and the input is synthetic.

### C4 and C5
- The five named places are corrected. My search of `docs`, `src`, `GLOSSARY.md` and `README.md` found no other text that says the shift series has no method or that M2 has two methods. `docs/architecture.md:185` is dated ("at S23") and stays. `docs/local-review.md:325` names the shift method in its next sentence.
- ADR 0021: the amendment is append-only. The rest equals the S22 base. See V1 for its first sentence.
- T23: ADR 0021 leaves the strict pin and is compared after removal of the one amendment, which must occur once. The other three files stay in the strict `git diff` pin. No assertion is weaker.

### Tests
- In this range the only edited existing test file is `tests/test_s22_docs.py` (T23). The three `tests/test_s24_*.py` files gain tests and one import; no assertion was removed.
- Each correction reverted alone in a scratch clone under OUT:

| Reverted | Tests that fail |
| --- | --- |
| C1 | `test_e143_damaged_judgments_of_a_not_assessable_pair_are_withheld` (3 of 3) |
| C2 | `test_e141_a_damaged_method_field_of_another_version_or_definition` (4 of 4) and `test_e141_an_older_usable_candidate_wins_over_a_newer_damaged_method` |
| C3 | `test_e142_mr7_lists_a_row_with_a_null_recorded_at` |
| C3, fallback only in the selected column | the same test: 1 row of 3 on the first page |
| C4 and C5 texts | `test_e106_no_current_text_counts_two_m2_methods_or_denies_the_shift_series` and the T23 test in `tests/test_s22_docs.py` |

- Passed at HEAD: `test_s24_reads.py` and `test_s24_investigations.py` (117); `test_s24_app.py` and `test_s24_m1_routes.py` (203); `test_s24_results.py` and `test_s21_history_points.py` (117); `test_s24_docs.py`, `test_s22_docs.py` and `test_s23_engagement_docs.py` (44); the client files `monitoring-shift.test.mjs` and `investigation-form-shift.test.mjs` (28). `ruff check` passes on the changed Python files.

## Limits
- I did not run the full suite, as the ticket says. The check record for `18f63e19` has exit code 1 and `not_run` for both the python and the node stage, so it gives no suite result for this head.
- My probe is `validator_probe.py` in OUT (run `validator-20261228100222-9754`). It prints values and asserts nothing about them. I deleted the scratch clones after use. The source tree is unchanged.
