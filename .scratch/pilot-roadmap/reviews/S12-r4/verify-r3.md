# S12 round 4: verification of round 3 correction

Activation: source `/Users/makinarocks/smi-h2/sources/review/f39b92968d6346349f98adca099bce37/tree`, HEAD `4b5030db8eef4f5bc0555e93af16bd6d2a6e36a6`, detached (empty branch output). Reviewed correction range `42079b91db477a82d661098ee43d44940dcc72a2..47ed05442ffe50e27d8986e4f37c1ebf2d7bb6f7` and product files at activation HEAD. The lead independently confirmed no product changes between correction head and activation HEAD. Source `git status --short` remains empty. No source files were written; all probes/artifacts are under this dispatch output.

## Outcome

The four accepted MAJOR findings C1, C2, C4 and C5 are FIXED. C10 is FIXED. The earlier MINOR server-size/input findings C3, C6, C7 and C9 are closed by the common rules for their original behaviours. All nine reads and eight commands use the shared registration path. There is one new synthetic-only MINOR candidate in the consumers of the new unreadable shapes; B1 is PARTIAL across server and client integration. No accepted MAJOR is being downgraded: the new candidate concerns hand-edited stored data and is distinct from the ordinary admitted-input failures of C1/C2/C4/C5.

## Accepted finding results

| Round 3 finding / binding rule | Result | Code, contract, docs and test evidence |
|---|---|---|
| C1 (MAJOR): R6 repeats produce oversized R14 | FIXED | `commands.py:328-332` refuses either repeated list before `Selection.from_document` and before execution. `reply.repeats` compares JSON representations; malformed values still receive the parser's refusal. Both R6 repeated-list variants, unchanged snapshot, ordinary curation control and largest accepted R6 walks passed freshly. AC1 R6 and E85 state the refusal. `docs/local-review.md:89` and `docs/campaigns.md:356` state the same rule. `CampaignStore.save_shortlist`, row format and digest remain unchanged in this correction. |
| C2 (MAJOR), S12-R3-C2: R1/R2 admit unreadable exact brief | FIXED | Both parsers call `check_brief` (`commands.py:79-112`, `parse_start`, `parse_revise`) before executor persistence. It normalizes via the owner and calls `reply.brief_fits` (`reply.py:185-197`); admission and R9 share `brief_data`, the same `encoded` serializer and envelope budget. The estimate includes the duplicate structured criteria, uncut original input, maximum readable versions/count, exact author and twenty worst outcome entries. Fresh test `test_r1_and_r2_keep_every_admitted_brief_readable_in_r9` passed including six-byte total refusal/no-save and E15 emoji control. AC8 total rule and E86 are present; `docs/local-review.md:137` and `docs/campaigns.md:368` align. Finite tests do not prove every input, but inspection found no different admission or R9 projection path. |
| C4 (MAJOR): screens use S10 unbounded heads | FIXED | `decision-ui.mjs:180-188` reads R10/R11 with `limit=1`, preserves `{kind, brief_version, shortlist_version, current_brief_id}`, and gives empty-shortlist head zero. All three callers (brief edit, interpretation/recommend, comparison/curation) still use this helper; no S10 campaign-detail read remains in it. Fresh DB test of R1/R2 E15 heads passed. Fresh Node test `s12-r3-c4 readHeads uses the S12 history reads, not the S10 campaign read` passed. AC13/E88 cover this. |
| C5 (MAJOR), S12-R3-B2: frozen comparison next cursor rejected | FIXED | `reply.decimal_cursor` accepts canonical unsigned decimal through 2147483647; both R13 and R14 parsers use it with minimum zero (`governed.py:55-65`), and both owner reads use widened `campaign_reads.MAX_POSITION` (`reads.py:715`). Reply shapes size the header using the same maximum cursor. Fresh >100 frozen comparison walks at limits 1/10/20/23 and both route-domain tests passed. AC5/AC6, E30/E83, `docs/local-review.md:135`, `docs/campaigns.md:366` and campaign AGENTS consistently distinguish the current-only 100-candidate cap. Frozen owner semantics remain unchanged. |
| C10 (MINOR), S12-R3-C10: retired regeneration link documentation | FIXED | `docs/tasks.md:451` and `docs/user-guide.md:572` explicitly say owner value `regeneration_href` is non-null while an offer is open, is not a link to open, and identify `/?view=offer&offer=EVENT_ID`. Fresh two parametrized doc assertions passed. E89 matches. No owner value or CLI projection changed. |
| C3 (MINOR): fifty six-byte brief history rows overflow R10 | FIXED | R10 uses `reply.read` with a `briefs` page shape and last-held `version` cursor (`history.py:157-163`). Fresh `test_r10_page_of_fifty_six_byte_versions_fits` passed, including 43/44/50 limits and complete 50-to-1 walk in two pages. E87 and both history-limit docs match. |
| C6 (MINOR): command strings storage cannot retain | FIXED | Every R1–R8 registration wraps its parser with `Admitted`; recursive `storable` checks string values and object keys before parser/owner work (`reply.py:123-149`). Fresh independent probe exercises NUL, high surrogate and low surrogate on every command wrapper (24 cases), all with correct per-route reason. E86 and AC1 writer rule cover the changed behaviour; documented in local-review and campaign docs. A valid U+0001 control exists in the committed regression test. |
| C7 (MINOR): well-formed oversized stored values cause size 500 | FIXED for original HTTP behaviour; consumer integration PARTIAL under B1 below | Fresh E82 test passed: oversized observations, coverage candidate IDs and acknowledgements return 200 within 1 MiB, with unreadable markers and complete candidate walk. Both governed routes go through `Bounded`. E82 and AC5 reply-budget rules match. New unreadable shapes are not uniformly consumable by the client (candidate V1 below). |
| C9 (MINOR), S12-R3-B3: offer history lists unbounded | FIXED | `history.py:112-126` reverses both owner oldest-first lists, caps each to twenty, reports uncapped total counts and truncation flags, and resolves successor from the full actions list before capping. AC8/E84 and docs/local-review:379 plus campaigns:358 align. Committed test explicitly asserts newest IDs, totals 10001/25, flags, zero/one controls and successor. Fresh bulk test was interrupted for review time, not failed; historical staged full suite at 47ed054 includes its pass. Client count consumption is discussed separately below; the API cap/count binding rule is implemented. |
| C8, C11 (MINOR, no correction required) | Known issues retained | These remain explicitly excluded by S12-decided: model text storage failure and missing client text for candidate_identity_unreadable. No claim that the reply budget fixes them and no re-report. |

## Class coverage of the changed method

- **All reads:** R9 exact brief, R10 brief history, R11 shortlist history, R12 interpretation, R15 offer, R16 regeneration and R17 interpretation history each register via `reply.read` in `History.routes`; R13/R14 via that same function in `Governed.routes`. Each executor is `Bounded` with its route-specific code. Five page lists are explicit: briefs, shortlists, interpretations, candidates and selected. Withheld governed results are already empty and pass unchanged. The fresh structural test enumerating every route passed.
- **All commands:** all eight registrations call `reply.command`, with invalid_brief for R1/R2, invalid_selection for R6 and null for others. The independent 24-case admission probe passed; the wrapper runs before the command-specific parser.
- **Cursor continuation:** R10/R11 use the last held version; R17 last interpretation UUID; R13 last held position; R14 rank offset plus held count. For a full fetched list the owner-provided cursor is retained; otherwise the callback selects the last held identity. Cursor maxima used to budget headers match accepted domains. Fresh governed, frozen and R10 walks passed; existing Node tests for R14 variable-sized pages and all-selected pagination passed.
- **Unreadable replacement vs ordinary input:** `_shrink` returns the exact value when it fits (`reply.py:75-77`); paging stops after held items rather than shrinking subsequent items. Only the first item needs shrinking when it cannot fit alone with the header. Normal brief admission and the established largest-profile bound prevent admitted ordinary brief/profile payloads from requiring replacement. Original C1 and C2 positive controls passed. No new admitted ordinary-input loss was reproduced. The already-decided very long publication-date display limit is excluded.
- **Offer lists and consumers:** API newest-first caps, counts and successor lookup are implemented. `openOffer` displays twenty entries but does not read interpretation_count, interpretations_truncated, action_count or actions_truncated; the probe confirmed no total 21 appears when twenty of twenty-one interpretations are returned. This is a coverage/intent observation, not a separate candidate: B3 explicitly binds the read's output, and no exact client count-display requirement was found. The client unreadable-object crash below has an explicit functional failure.
- **Docs/contract:** AC1, AC5, AC6 and AC8 plus E82–E90 reflect the new common mechanism; C10 is in E89. Source docs and protected module instructions describe the same serializer, bounds and cursor domains. See plan-gate.md for remaining oracle-strength gaps (ordinary-field preservation and consumer coverage).

## Candidate V1 — S12-R4-VERIFY-1

**MINOR**, class **C6 behaviour-change / C5 registry-drift**, new consumer regression of S12-R3-B1. **Synthetic-only input** (the oversized outcome reason requires SQL; the command/provider reason path does not produce it). **PRE-EXISTING: no**: `git show 5460afeec3b5c26901d48767cdc8d208e706d04f:src/smi_review/static/client/decision-briefs.mjs` reports that the file does not exist at the ticket base. It is not a partial MAJOR C2: the ordinary brief admission correction is fixed.

Locations: `src/smi_review/static/client/decision-briefs.mjs:362` and `src/smi_review/static/client/decision-results.mjs:373`; producer `src/smi_review/decisions/reply.py:85,95,105`.

Expected: the AC13 interpretation/shortlist screens can consume successful S12 reads after B1 converts a stored value to the standard unreadable object. The unavailable value is shown as unreadable and other usable screen data/actions remain functional (AC5/B1 standard stored-value shape; AC13 screens). Actual: R9 can now replace the interpretations array with an unreadable object. `renderList` unconditionally iterates that object, raising TypeError before `renderActions` runs. An analogous unguarded loop exists over selected-item support_ids in R14. Existing marker handling for document/profile/coverage does not cover these cases.

Reproduction artifacts: `verify_extra.py`, `verify-r9-reply.json`, `verify-client.mjs`, `verify-client.log`. The Python probe creates real F12 rows through R1/R3, then makes this explicit stored tamper:

```sql
UPDATE campaign_criteria_interpretations
SET reason=repeat('x',1200000)
WHERE id=%s;
```

It reads the real R9 route and persists the exact successful response. Literal output from managed run `review-20261208083458-42176`:

```text
R9 oversized stored outcome: 200 2650 {'state': 'unreadable', 'code': 'campaign_brief_unreadable'}
.All 8 command admission wrappers reject NUL/high-surrogate/low-surrogate before parser
....
5 passed, 1 warning in 1.36s
```

Reproduction command verbatim (the extra structural/doc node IDs are harmless accompanying assertions):

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -B -m pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/verify-extra-tmp /Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/verify_extra.py tests/test_decisions_reply_budget.py::test_every_s12_route_has_a_reply_shape_or_an_admission_check tests/test_decisions_docs.py::test_regeneration_href_is_documented_as_an_open_offer_flag
```

Then:

```sh
node /Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/verify-client.mjs
```

Literal client output:

```jsonl
{"case":"R9 unreadable interpretations list","marker":{"state":"unreadable","code":"campaign_brief_unreadable"},"errors":["TypeError: object is not iterable (cannot read property Symbol(Symbol.iterator))"],"unreadableNodes":0,"actionNodes":0}
{"case":"R14 unreadable support IDs","error":"TypeError: object is not iterable (cannot read property Symbol(Symbol.iterator))"}
{"case":"R15 count consumption","renderedInterpretations":20,"mentionsTotal":false,"errors":["TypeError: object is not iterable (cannot read property Symbol(Symbol.iterator))"]}
```

The R9 case consumes the actual persisted route response. The R14 case is a direct renderer probe of the same permitted marker shape; no second SQL/HTTP R14 reproduction is claimed. These are the two unguarded list iterations reachable with shapes newly emitted by the budget; other consumers commonly use Array.isArray and silently omit marker values rather than crash. The R15 count observation is not part of V1. The error array retained in that last line is the first case's collected rejection, not an offer-render error.

## Verification evidence and limits

- Managed run `review-20261208083007-36696`: **8 passed**, then intentional SIGINT during bulk B3 database work, **276.21 seconds**, exit 2. No failed assertion. Remaining structural/docs tests in that first selection did not run and are not counted as passed. The eight completed tests are precisely the first eight node IDs in its recorded argv: C1 repeats; C2 admission; E15 heads; largest accepted R6; frozen comparison walk; widened cursor domains; E82 oversized stored values; R10 fifty-version history.
- Managed run `review-20261208083458-42176`: **5 passed**, **1.36 seconds**, exit 0: independent real-R9 SQL probe, all-eight admission wrapper probe, structural registration test and two C10 doc cases. Its database/helper cleanup completed; no DB command remains running.
- `verify-client-existing.log`: **3 passed**, zero failures: R1-C8 pagination, R2-C2 variable-sized page pagination and C4 bounded heads.
- `verify-client.log`: independent actual-response consumer reproduction above.
- Historical `inputs/S12-r3fix-check-record.json` is valid for 47ed054 but exits at the expected guard; Python/Node stages are **not_run**. It is not represented as a fresh pass. `inputs/S12-full-suite.log` reports **5989 passed** with one cache_dir warning; task-provided neutral evidence states Node 101 passed. No full suite rerun.
- No provider calls, worktree changes, source writes, trust-store changes or credential reads. Probe scripts and data are only in OUT. Final source status was clean.
