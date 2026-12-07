# S12 review fix 1 (S12-r1fix): implementor report

Base of the S12 work: `5460afe`. Base of this round: `8896bcc`. Code head: `888ba6e`. Not pushed.
Run IDs are managed runs under `outputs/implementor/1a05a042635841a6b68b635b5f453d4c/runs/`.

## Per finding

### S12-R1-C1: an R4 replay with a changed `expected_head`

- Test commit `f9359e2`. Fix commit `6c883aa`.
- Failing: `implementor-20261207203852-87165` (the R4 replay gave `duplicate`). After the case reorder: `implementor-20261207203915-87935`, 1 failed (R4 only).
- Passing: `implementor-20261207203937-88214`, 97 passed (`test_decisions_request_identity.py`, `test_decisions_commands.py`).
- Class check: the replay with a changed head for R2, R3, R5 (both methods, both heads), R6 and R8. All of them already gave the request conflict. R4 was the one instance: its owner digest holds no head. Fix: `compare` refuses a `duplicate` whose sent head is not the version of its target brief.

### S12-R1-C8: the R14 shape and its page bounds

- Test commit `9f27584`. Fix commit `c14f39b`.
- Failing: `implementor-20261207204717-98239`, 3 failed (the worst page was above 1 MiB; the old R14 had no `cursor` or `limit`).
- Passing: `implementor-20261207205217-4473`, 10 passed (bounds file). R14 file set after the fix: `implementor-20261207210916-24844`, 22 passed (first `implementor-20261207205700-10470`: 5 failed in my own S12 test files that asserted the old shape; updated in the fix commit). Node 98/98 at that commit.
- Measured: with criterion references and `support_ids` in each R14 judgment, the worst page of 23 was above 1 MiB (top 257,031 bytes, item 38,974 bytes). Without `support_ids` (R13 keeps them) and without `criterion:` codes in `gaps` and `acknowledged_unknowns`, the worst page of 23 is 1,000,469 bytes.
- Instances: R14 read (`read_shortlist_view`, `governed.shortlist`), the shortlist screen (pager, labels from `executable_profile.criteria`), the curation dialog seed (`readAllSelected`, `savedAcknowledged`). The 15 approved non-S12 test files pass unchanged; no other existing-test edit was necessary.

### S12-R1-C9: an unlisted `*_not_found` owner code

- Test commit `a664d62`. Fix commit `68988a6`.
- Failing: `implementor-20261207211015-25711`, 3 failed (an unlisted not-found code gave 503).
- Passing: `implementor-20261207211040-26580`, 88 passed; the 1 failure in that run is the C10 docs test, which was not yet fixed.
- Class check: all 373 owner codes in `src`. 31 codes that end in `not_found` were not in `NOT_FOUND_REASONS` (for example `record_not_found`, `run_not_found`, `insight_not_found`). Each now gives 404 with reason null.

### S12-R1-C5: `source_dates` of a wrong shape

- Test commit `f83be22`. Fix commit `e9d2713` (with C6).
- Failing: `implementor-20261207211221-28815`, 1 failed (R13 gave 503).
- Passing: `implementor-20261207211537-33381` (148 passed; the 1 failure is the C6 test, which then had an envelope compare error in the test; fixed before commit).
- Instance: `_readable_candidate_body` of `smi_campaigns/reads.py` now checks the shape that `coverage.assess` reads. It is the one loader of candidate bodies for R13 and R14.

### S12-R1-C6: undecodable stored values on R12, R15 and the R14 successor lookup

- Test commit `1d3544c`. Fix commit `e9d2713`.
- Failing: `implementor-20261207211445-32465`, 1 failed (`document`: R12 503, R15 503, R14 503, R9 200).
- Passing: `implementor-20261207212039-39086`, 1 passed. History, regeneration and governed files: `implementor-20261207211537-33381`, 148 passed.
- Instances found by the class check (every S12 read loader of stored JSON):
  - R12: `CampaignStore.read_interpretation` decoded the brief document, configuration, usage and profile. Now `reads.read_interpretation_view` reads only the returned columns as text.
  - R15: `regeneration_offer` read `read_shortlist_context`, which decoded the brief document and profile and every interpretation. Now `CampaignRecommendations.offer_view` over `reads.offer_context`, which reads no stored JSON.
  - R14 successor lookup: the same `regeneration_offer` call. Now `offer_view`.
  - R12 profile with `criteria` not a list: now unreadable (`_readable_profile`).
  - Already text-decoded: R9, R10, R11, R13, R14 main read, R16, R17.
  - `regeneration_offer`, `read_interpretation` and `read_shortlist_context` keep their behaviour for their non-S12 callers.

### S12-R1-C7: a publication date is never cut

- Test commit `e5e1bde`. Fix commit `eb3c888`.
- Failing: `implementor-20261207212136-40677`, 2 failed (R9 cut `publication_from` at 2,000).
- Passing: `implementor-20261207212158-41000`, 2 passed. S10 excerpt users: `implementor-20261207212216-41865`, 200 passed.
- Class check: R9, R10, R13 and R14 `time_window`. Fix: the excerpt rule exempts `publication_from`, `publication_to`, `requested_publication_from` and `requested_publication_to`.

### S12-R1-C4: every malformed ID in the URL

- Test commit `c834dc5`. Fix commit `855c0ac`.
- Failing (Node, `tests/client/decisions.test.mjs`): 20 passed, 1 failed (`?campaign=oops` showed no not-found text).
- Passing: 21 passed; all Node files 99 passed.
- Instances: all eight searches of the finding. The guard is in `open` of `decisions.mjs` over `DECISION_KEYS`, and `sameScreen` never updates a screen in place for a query with a malformed key.

### S12-R1-C10: the offer screen docs

- Test commit `a187647`. Fix commit `5414d9d`.
- Failing: `uv run --locked pytest tests/test_decisions_docs.py -k offer_screen`, 1 failed. Passing: 25 passed.
- Instances: `docs/local-review.md` "Explicit discovery regeneration" (content list; cost-link sentence removed) and `docs/user-guide.md` (brief link sentence).

### Contract (S12-R1-C2, S12-R1-C3, S12-R1-C8)

- Commit `38387e2` (`chore(scratch)`, no code): AC2 (C2; also the C1 rule), AC5 (C3, C8 page shape and bounds, C5 shape rule), route table owners for R12, R14, R15, rows E77–E80, E49 covers E01–E80. 80 rows.
- C3 code-side docs: `fc6b770` (`docs/local-review.md`, `src/smi_review/AGENTS.md`).

## Checks

- `tools/check.py --static`: the default base `HEAD~1` flagged my own lint fix of a test line as TEST_CHANGE, and `--base 5460afe` stops at the guard (approved lines). The static stages ran with `--base HEAD` at `888ba6e`: exit 0 (ruff, mypy, import contracts, docs, Node 99/99). The one ruff finding (F841 in my C1 class test) was fixed in `888ba6e`.
- Recorder `--base 5460afeec3b5c26901d48767cdc8d208e706d04f --label S12-r1fix` at `888ba6e`: run `implementor-20261207212916-51526`, record `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/888ba6efa1c9-1796646559374251000-09be4604b33a4434958f4c8ecdfc1a41.json`, exit code 1 (guard stop), valid true, source_unchanged true. Diagnostics: PROTECTED_CHANGE for the 5 AGENTS.md paths and TEST_CHANGE / ASSERTION_CHANGE in the approved files only. The per-file counts are equal to the S12-gatefix1 record. All test files changed this round are S12 files that did not exist at `5460afe`.
- Full serial managed pytest at `888ba6e`: run `implementor-20261207212955-52971`, 5969 passed, 0 failed, 0 errors, 4142.46 s.
- Node (`node --test tests/client/*.test.mjs`) at `888ba6e`: 99 passed, 0 failed.
- IMPLEM-001: the earlier accepted reproductions (GF1, GF2, E13, E66, E69) are in the suite and in the full run.
