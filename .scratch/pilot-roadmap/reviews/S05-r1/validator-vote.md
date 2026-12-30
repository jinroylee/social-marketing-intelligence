# S05-docs focused check: Validator vote

- cwd: `/Users/makinarocks/smi-h2/sources/validator/e1f68c27bb2f4fdb8619d2c5adcebec4/tree`
- HEAD: `d7bbe78ccb68fec677c032a0cd598d8d09612601` (equal to the pinned SHA)
- branch: none (`git branch --show-current` is empty; detached HEAD)
- Range: `3b9b0378..d7bbe78c`, paths `docs`, `implementation-roadmap`, `tests`
- The facts page in OUT/inputs is identical to the tracked `.scratch/pilot-roadmap/reviews/S05-probe-results.md` at HEAD.

Findings: 0 BLOCKER, 0 MAJOR, 3 MINOR.

## S05-RK-docs-1 (MINOR, REAL): S08 says that U1 is no longer a blocker, but its remaining work needs calls that U1 does not cover

- Where: `implementation-roadmap/specs/08-early-marketer-checkpoint.md:11` and `:27`; the same text in `plan.json:389`, `source/plan_source.json:1644`; the U1 row in `implementation-sequence.md:117` (S08 removed from "Affects").
- Text: "This spec waits for three items: a named marketer, a KR/JP reader and the bounded discovery corpus. [...] so U1 is no longer a blocker. The corpus is not complete: one real post is published". The scope then says "The operator runs the bounded live keyword-discovery corpus", and the change removed "Under U1 caps" from that sentence.
- Contradicts: `specs/05-live-feasibility-probes.md:11` "The grant covers no later call", the U1 row "for the caps of the live probes only", and the facts page: a pass does not show "permission for more calls".
- Result: to complete the corpus, S08 needs more live keyword tasks. Those need a new authorization, and no S08 sentence says so. A reader can conclude that the calls are permitted.
- Reproduction: `git grep -nw U1 -- implementation-roadmap/specs/05-live-feasibility-probes.md implementation-roadmap/specs/08-early-marketer-checkpoint.md` shows both statements.
- Correction instruction: in `source/plan_source.json`, replace "so U1 is no longer a blocker" with a statement that the U1 grant covers the S05 caps only and that more live calls for the corpus need a new authorization by the user; put S08 back in the U1 "Affects" list; regenerate `plan.json`, the spec and the sequence; update `S05_SNAPSHOT_CHANGES` in `tests/test_s24_docs.py`.
- Regression test first: a docs test that reads the S08 "Configuration or actual-evidence prerequisites" line. Expected: it has no "U1 is no longer a blocker" and it names the new authorization. It fails at HEAD.
- Scope limit: these texts only. Do not change the S08 acceptance items. (Non-binding: the exact words.)

## S05-RK-docs-2 (MINOR, REAL): two sentences about the model route still deny a live receipt or say that all verification is simulated

- `docs/user-guide.md:1603` (section 24.2, provider model boundary): "No live acceptance receipt and no actual human model-quality gate is complete."
- `docs/local-review.md:509` (section "Bounded campaign criteria"): "All verification uses simulated external connections. The page claims no live receipt, no account readiness and no human quality result."
- Facts: the model row passed. After M2, seven product requests succeeded with valid structured output.
- The change corrected the equal statement about the same route in `docs/campaigns.md:385`, `docs/data-model.md:2225` and `docs/architecture.md:34`, but not in these two places. `docs/local-review.md` is not in the diff, and the sentence in `docs/user-guide.md` is not changed. The documents now contradict each other.
- Partial defence: "acceptance receipt" can mean the later S31 readiness record. The sentence does not say this. The `local-review.md` sentence has no such reading.
- Reproduction: `git grep -nE "No live acceptance receipt|All verification uses simulated" -- docs`.
- Correction instruction: say that the software tests use simulated connections, that the bounded live probe of 2026-12-29 and 2026-12-30 had seven successful model requests of the product, and that live readiness and human model quality stay not established.
- Regression test first: add the two old sentences to the forbidden texts (the `REPLACED_BY_S05` pattern of `tests/test_l1_docs.py`). Expected: absent. It fails at HEAD.
- Scope limit: these two sentences.
- Checked and not reported, because the facts do not make them false: `docs/campaigns.md:14` and `:375` (ranking; the facts page does not say that ranking ran), `docs/source-integrations.md:237` (other detail kinds), `docs/source-integrations.md:67` and `:188` (local and implementation verification), `docs/local-review.md:321`, and `docs/roadmap.md:46-49` (readiness and delivery stay unverified).

## S05-RK-docs-3 (MINOR, REAL): the record gives no cost state for one of the nine model requests

- Where: `.scratch/pilot-roadmap/reviews/S05-probe-results.md`, model row (the record that the S05 status line links to).
- The row has 9 requests: one `transport_uncertain`, one diagnostic outside the product, seven after M2. The cost text covers eight: USD 0.00627525 for seven results and USD 0.222 held for one. The diagnostic request has no amount, and the page does not say "unknown".
- Expected: S05-A04, "reconciles against recorded commitments or is recorded as unknown".
- Limit of this finding: the full records are outside the repository and I did not see them. They can hold the value.
- Correction instruction: add one sentence to the model row with the reported cost of the diagnostic request, or with the word "unknown".
- Regression test: none is useful for a scratch record.
- Scope limit: that one sentence.

## Acceptance S05-A01 to S05-A05 (from the facts page)

| Item | Decision | Reason |
| --- | --- | --- |
| S05-A01 | MET | Each of the four rows has an actual authorized receipt and the outcome "passed": email 1/3, model 9/10, Bright Data keyword 52/54, X 12/12 requests. |
| S05-A02 | MET, with a deviation from the literal text | 11 windows in 12 of 12 authorized requests, recorded deactivation, saturation 4 of 11, receipt minus publication 14.7 to 18.4 hours, metric measurement time recorded as absent, U3 recommendation (c) with (d), W02 evidence. Deviation: the item says "one bounded activation". The page says "Each activation" and reports a broad word and a narrow phrase, so there was more than one. The calls stayed in the cap and each activation has its deactivation, so the purpose of the item is met. |
| S05-A03 | MET | The four count fields and `share_count` are named with coverage 10 of 10 in the keyword dataset. The page says that the two S28 detail datasets were not called, so P1 to P4 stay provisional. |
| S05-A04 | MET at the level of the rows, with the record gap of S05-RK-docs-3 | Bright Data USD 0.078 and X USD 0.60 are held and the invoice is unknown. Model: USD 0.00627525 known and USD 0.222 held. Email: none. One diagnostic model request has no stated cost. |
| S05-A05 | MET | Transport: SMTP submission. Accepted with reply 250, one attempt, 2.1 s, equal Message-ID in the mailbox. |

## Checks

1. Numbers and statements: I compared each added number and statement in the document diff with the facts page. No number differs. Except for S05-RK-docs-1, no added statement claims readiness, permission, a final charge, market coverage or quality.
2. Tests:
   - `tests/test_l1_docs.py` and `tests/test_s24_docs.py`: 48 passed (run `validator-20261230104732-21932`).
   - `tools/check_docs.py`: passed (run `validator-20261230104744-22378`).
   - `test_l1_docs.py`: all 13 old forbidden texts are still forbidden, and there are 9 new ones (22). Each required text that was dropped is now forbidden. One of them, in `docs/tasks.md`, is forbidden as its two parts. `ADDED` is equal, and no test was removed.
   - `test_s24_docs.py`: I changed each line, one at a time, in a copy of each snapshot (`OUT/mutation/probe.py`). `implementation-sequence.md`: 147 of 147 changes failed the test. `plan.json`: 3236 of 3236 failed. The unchanged copies pass. The comparison is complete.
   - Regeneration in a copy gives the same `plan.json`, specs and sequence as the tree. Only `traceability.json` and `traceability.md` differ, and this change did not touch them.
3. Private values: the added lines have no mail address, account name, key, long number, UUID, home path or CJK source text. The only quoted probe text is the word "must".

Not a finding: `implementation-roadmap/verification/verification-results.txt` shows the old U1 default. The verifier already stops at the base commit (`missing evidence src/smi_review/static/review.js`), so this change did not cause it.
