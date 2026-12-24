# S20 round 2 — independent correction verification

Verified detached HEAD `78a2896298f8fbad4c5041079fffa9a65a5b27eb`. Product diff `d60166b7f08d55e42a0f76bfc9b717d45373bf0c..HEAD -- src tests tools docs pyproject.toml implementation-roadmap` is empty. The requested base-to-correction product range is `cda051a85a061f876919d46fe15d09f1b7a24448..d60166b7f08d55e42a0f76bfc9b717d45373bf0c`. Source status remained clean. No source edits, full-suite rerun, live providers, private reports, answers or holdouts were used.

The later accepted/decided instructions govern over the supplied pre-correction contract snapshot. The selected tracked HEAD contract was also checked for the amendments. Plan gate: `plan-gaps.md`.

## All accepted findings

| ID | Original severity | Verdict | Binding behavior and evidence at HEAD |
|---|---|---|---|
| C1 | MINOR | **FIXED** | `polling/store.py:204–238` reads the exact topic/end attempt separately from the newest-100 list; `monitoring_reads.py:783` projects `blocking_attempt`; `monitoring-display.mjs:120–121` declares its shape; `monitoring.mjs:825–846` shows its state/cost link. The lookup intentionally follows durable topic/end identity even if an earlier activation made the attempt (`test_s20_polling_owner.py:117`). Counts/order/cap remain unchanged. Owner/MR2 tests at `test_s20_polling_owner.py:105`, recorded-client comparison, kept contract AC1/AC11/E20 and docs/local-review.md:528 agree. Independent 24-case rendering matrix covers all four blocking states, counts 1/105/1000, EN/KO; one state and one cost link in each. |
| C2 | MAJOR | **FIXED** | `monitoring-form.mjs:251–258` emits one receipt read. `monitoring.mjs:543–557,610–616` gives the opening topic view that same receipt sequence and suppresses the separate effect read. The screen regression at `monitoring.test.mjs:536` asserts the entire new-topic post-receipt call list, both configured/duplicate, one history entry, later timer read and subsequent saved-topic save. Independent 48-case matrix covers all six commands, accepted/duplicate/refused/uncertain, and window/assessment inspectors: exactly one MR2 after accepted/duplicate, none after refused/uncertain, zero reads of all other already-open keys. GF2/openExisting retains its two reads. Stale recovery paths and checker assessed below. |
| C3 | MINOR | **FIXED** | The shared kept-window renderer `recent_views.py:24` keeps “Assess volume” and links `/monitoring/topics/{window.topic_key}`. Both alert details and the alert-investigation page reuse it. `test_s20_retirement.py:114` checks HTTP hrefs/counts for window, volume, controversy and investigation pages (1/2/1/2 embedded windows). Passed. |
| C4 | MINOR | **FIXED** | `recent/documents.py:46–57` rejects damaged window/member captured/published/imported times before semantic context/fingerprint. `semantic/store.py:223–246` does not purge from unreadable support. Volume uses the same readiness check (`alerts/store.py:301–325`). Older readers use `text_cursor` (`stored_json.py:184`) through `RecentSnapshot.window/capture/captures(...,as_text=True)` and alert/semantic `_text` wrappers; no DAMAGED sentinel reaches legacy JSON output. Original over-limit acquisition regression, damaged kept pages/inbox and promotion tests (`test_s20_recent_owner.py:320`, `test_s20_retirement.py:125,146`) passed. Independent SQL-only damage matrix passed 24 cases over all five member times and three window times, ±infinity and year10000, M1 reads and legacy history/notifications/detail rendering. Required captured/published/imported damage retains all 10 stored judgments without purge and withholds current findings. |
| C5 | MINOR | **FIXED** | docs/user-guide.md:879 states separate times, 25 default, limit 1–100, Next/First page replacement and next_cursor reachability; retired “latest 100 windows”/browser timeline text is gone. `test_user_guide_states_m1_pages_not_retired_pages` passed. Python timeline contract remains separate. |
| C6 | MINOR | **FIXED** | alerts/AGENTS.md:7, semantic/AGENTS.md:7 and docs/monitoring.md:249 name `RecentMonitoring.snapshot(connection)` as composition; recent/AGENTS.md:11,17 and monitoring.md preserve `read_window_in_transaction` for promotion. The sole installed caller is promotion/store.py:51. `test_composition_interface_named_as_snapshot` passed. |
| C7 | MINOR | **PARTIAL — already decided pending instruction approval** | Runtime imports `volume_codes` and uses all seven owner constants in `ALERT_DETECT_REFUSAL_CODES`, with the same string set; OWNER_REFUSAL_CODES uses the imported threshold code. `test_s20_registries.py:12` and H3 golden selections passed. The detect-refusal comment is corrected. Runtime AGENTS.md:11 still calls the alert refusals unregistered; `inputs/S20-decided.md` explicitly records this protected sentence as awaiting owner approval and says not to report it. This known residual is disclosed, **not a new candidate**. |
| C8 | MINOR | **FIXED** | All three named S19 module docstrings say W02 accepted and ReviewApp selects live-page owners. `git diff 4118f55e d60166b7 --` those three files shows only the module docstring changes. `test_no_test_module_says_that_w02_is_open` passed. Owner sign-off listing remains an administrative sign-off obligation; no private prep artifact was opened. |
| C9 | MINOR | **FIXED** | docs/user-guide.md:794 now says Open **Market monitoring** and gives both URLs; EN nav.monitoring is “Market monitoring”. `test_user_guide_names_the_navigation_label` passed and checks guide plus local-review. |
| C10 | MINOR | **FIXED** | docs/local-review.md:588 explicitly puts listed codes first, then MC4 mapping of recent_x_route_unavailable, invalid_recent_x_source_time and all offline-file read codes to 503 recent_x_fixture_unavailable, then suffix/prefix fallbacks. `test_local_review_states_the_mc4_fixture_mapping` passed. Adapter `_FIXTURE_CODES` and command mapping retain the same behavior. |
| C11 | MINOR | **FIXED** | docs/local-review.md:537 enumerates actual MR1/MR2/MR3/MR5/MR7/MR8/MR9 counts and expressly says MR4 gives no count; next_cursor clause remains. MR4 schema stays topic_key/captures/next_cursor. `test_local_review_does_not_claim_a_count_for_mr4` passed. |
| C12 | MINOR | **PARTIAL** | Code `monitoring_reads.py:68–81`, EN/KO monitoring.reason catalogs/maps, docs/local-review.md:580, route/map/docs count tests and contract definition/E52 all use 53 and omit invalid_recent_x_policy. Non-string source_policy_id is still invalid_monitoring_topic (`_exact(...SETTING_TYPES...)` at line 661; all eight wrong-type settings cases passed). **One repeated contract instance remains 54 at AC16 line 278. Candidate below.** The owner registry and monitoring.storedReason.invalid_recent_x_policy correctly remain: they describe stored polling/runtime reasons, not M1 error reasons. |
| P1 | MINOR | **FIXED** | `monitoring.mjs:1013–1020` selects the capability label from the catalog route map, ignoring the producer's English label; missing/unknown route gives unreadable. Display schema labels it as required route code. Both locales and unknown controls pass at `monitoring.test.mjs:602`. Broader screen/display/parity tests cover every declared coded leaf, every map code in EN/KO, null/damaged/wrong/unknown values, real recorded bodies, seven screen views and all P01–P114 parity items. No raw fixed English capability sentence remains in KO. This establishes module/element behavior, not human translation quality or browser layout. |

## Remaining candidate

**S20-R2-verify-1 — C12 partial, MINOR, doc-drift / registry-drift.**

Location: `.scratch/pilot-roadmap/contracts/S20-contract.md:278` at pinned HEAD. The explicit selected contract is an authorized verification input; this does not broaden review to other scratch changes.

Expected: binding S20-R1-C12 and coordinator C12 say the number becomes 53 in the contract and every repeated count. Actual: AC16 still says “the 54 reasons”; the same contract definition, runtime tuple and durable docs use 53. This is a real published contract sentence, not synthetic input. It does not change runtime behavior; original MINOR severity retained. Round 2 policy can carry it as a known issue.

Reproduction (read-only, from pinned source):

```sh
git grep -n -o -E '53 codes|54 reasons' -- .scratch/pilot-roadmap/contracts/S20-contract.md docs/local-review.md
```

Literal output:

```text
.scratch/pilot-roadmap/contracts/S20-contract.md:82:53 codes
.scratch/pilot-roadmap/contracts/S20-contract.md:278:54 reasons
docs/local-review.md:580:53 codes
```

A focused search for `54 (codes|reasons)`, `reasons.*54` and `invalid_recent_x_policy` across src/tests/tools/docs/implementation-roadmap plus this selected contract found no second stale M1 count/removal instance. Remaining owner/storedReason uses are required and valid.

## Read-purpose and checker assessment

Read inventory: MR1 topics; MR2 topic; MR3 window list; MR4 capture list; MR5 window/member page; MR6 capture; MR7 each method history; MR8 each method assessment; MR9 snapshots; existing runtime-health and capability. Contract names MR1–MR9, not MR10. All eleven freshness-key families were included in static tracing. A topic screen opens MR1/MR2/MR3/MR4/two MR7/runtime/capability plus its optional MR5/MR8 inspector. MR6/MR9 are views without command forms. No receipt refreshes an unrelated key. Initial opening of a new topic opens each newly required key once, reuses the already-open MR1, consumes the single receipt MR2, and pushes one history entry. OpenExisting remains the explicit two-MR2 recovery/navigation exception.

The committed checker has a positive event-driven oracle, not only invariant counters: separate owner state, `Oracle` facts, independent `table`, and expected effects at monitoring-form-check.mjs:64–309. F1–F8 are compared after each dispatched transition through FACT_VIEWS at :311–320 and :376–386. Effects and counts are compared at :388–403. Each state checks offers, every unoffered control, no orphan in-flight request/check, and at least one control at :405–422. The default test asserts the entire alphabet was observed, depth 8, exhausted and <=2,000,000 states. Four prescribed late orders extend coverage beyond short BFS depth, including openExisting.

| Rule | Positive oracle / assertion | Mutation committed and exercised |
|---|---|---|
| R1 | `fresh`, applied-read sequencing and `checked` stale result; old control read changes only failed F7. Receipt sequence is also a read barrier. | Disable freshness globally; separately bypass it for loadCurrent, keepMine, checkSaved, openExisting. |
| R2 | `applied` computes dirty/pending/later-edit preservation and expected stored/edited/base facts. | Force every read to replace edits. |
| R3 | Independent control table while flight/uncertainty/check pending; command queue uniqueness; fire forbidden controls. | Offer commands while in flight. |
| R4 | `resend` expected effect contains retained request/body; exact effect equality. | Change resent request ID. |
| R5 | Conflict facts/table, `checked keepMine` takes read head and allowed action; conflict stays if save unavailable. | Omit the read version before save. |
| R6 | Confirmation facts and only confirmActivation creates expected MC2 with stored shown version/end. | Send the newer suggestion instead of shown end. |
| R7 | `effect`/`applied` independently track saved body and edits after send, including edit back to older stored value. | Drop known accepted-save handling. |
| R8 | Leave/locale/read failure oracle preserves F2–F5 (except defined read-check end); direct locale no-op assertion. | Clear uncertain on leave. |
| R9 | Compare each topic fact independently, including late answer while another topic open. New-topic transfer is explicitly modeled by `effect`, not skipped. | Apply save receipt to currently open topic. |
| R10 | Independent offers table plus queue correspondence for F3/F7; no state without controls outside pending operations. | Leave a failed check pending. |
| R11 | Exact expected command effects for each event; forbidden controls do nothing; reads/uncertain produce no unsolicited command. | Automatically resend after uncertain. |
| R12 | F2 input fact and full `inputs` equality on non-edit transitions. | Clear inputs on refusal. |
| R13 | Oracle `answered` emits one read; refusal/conflict/unknown emit none; next_seq/read count/effect equality. | Add a read after refusal. |
| R14 | New-topic version conflict table gives openExisting, expected recovery/check/open behavior and retained draft. Screen tests prove the additional navigation read. | Offer save instead of openExisting. |

F2–F7 each have an additional dropped-end-event mutation. Total: 24 mutations (14 rules + four purpose-specific R1 variants + six fact-end variants), all detected. F1/F8 are positively compared; the contract does not require their own mutations.

Bounds/exemptions inspected: second topic's restricted command choices are marked R9 at :443; default still observes every alphabet event and uses no `most` event limits. Deep profile intentionally restricts representative event repetitions, explicitly declared at :54–59; it is supplemental, not substituted for default. Canonicalization abstracts request/activation names/read-number magnitudes while retaining order; comparisons happen before visited-state deduplication. No discovered exemption bypasses a binding correction. The checker covers reducer reads, while actual navigation/freshness read counts require the real screen tests and independent matrix above. It is not an exhaustive browser or all-value proof.

## Executed evidence and exact commands

All PostgreSQL commands used this prefix, one at a time:

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 uv run --locked python -m pytest
```

`OUT=/Users/makinarocks/smi-h2/outputs/review/e806e692c5f34e23883867383b39da9e/dispatches/S20-r2-review` below is notation for the exact external directory, not a required environment value. Logs are under `/Users/makinarocks/smi-h2/outputs/review/e806e692c5f34e23883867383b39da9e/runs/<run-id>/stdout.log` and each managed result records pinned source SHA and successful lease cleanup.

1. Prefix plus:

```text
-p no:cacheprovider --basetemp=OUT/dbtmp -q tests/test_s20_polling_owner.py tests/test_s20_recent_owner.py tests/test_s20_monitoring_reads.py tests/test_s20_docs.py tests/test_s20_registries.py tests/test_s20_client_display.py tests/test_s20_retirement.py tests/test_s20_monitoring_routes.py -k 'blocking_attempt or older_reads or kept_window_page or unconvertible_member_time or composition_interface or user_guide or fixture_mapping or mr4 or runtime_alert_refusals or closed_reason or reason_list or e55 or e60 or kept or w02'
```

Run `review-20261224145047-52784`: **52 passed, 418 deselected, 1 warning in 14.74s**, child exit 0.

2. Independent `OUT/probe_times.py` final invocation, prefix plus:

```text
-c pyproject.toml -p no:cacheprovider --basetemp=OUT/dbtmp-times3 -q OUT/probe_times.py
```

Run `review-20261224145408-54711`: **24 passed, 1 warning in 23.87s**, child exit 0. SQL damage here is synthetic-only; it tests the binding damaged-store contract, not a provider path. First two probe setup attempts are retained honestly: `review-20261224145253-53793` gave **15 failed, 9 passed** because an unrelated `/snapshots` call used the unmigrated snapshot schema; `review-20261224145343-54267` gave **24 failed** because adding snapshot migration without its KB prerequisites raised `UndefinedTable: relation "knowledge_runs" does not exist`. Removed MR9 from the recent-time damage probe since it consumes none of those values. No product code changed or product defect inferred from these setup failures.

3. Prefix plus:

```text
-p no:cacheprovider --basetemp=OUT/dbtmp-final -q tests/test_s20_client_values.py tests/test_s20_client_display.py tests/test_s20_monitoring_routes.py tests/test_h3_registry_golden.py tests/test_s19_r2_fixes.py tests/test_s20_docs.py -k 'e55 or e57 or e58 or setting_of_another_json_type or recording or recorded or client or golden or r2 or e52 or no_test_module'
```

Run `review-20261224145456-55183`: **57 passed, 209 deselected, 1 warning in 5.73s**, child exit 0. This includes real-recording shape equality, all reason/map tests, wrong-type source_policy_id and old-reader S19 huge-number compatibility. The warning is the wrapper's cache_dir setting with the cache plugin deliberately disabled, not a test failure.

4. Non-DB command:

```sh
node --test tests/client/monitoring-form.test.mjs tests/client/monitoring.test.mjs tests/client/monitoring-display.test.mjs tests/client/monitoring-parity.test.mjs
```

Literal summary: **tests 75; pass 75; fail 0; cancelled 0; skipped 0; duration_ms 62964.830125**. Default checker and all 24 mutations passed; nine parity tests cover P01–P114. No deep checker rerun needed; supplied evidence records the prior deep profile.

5. Non-DB independent command:

```sh
node OUT/probe-receipts.mjs
```

Literal output:

```text
receipt matrix: 48 cases; all command results start exactly the allowed MR2 read and zero reads of every other open key
blocking attempt matrix: 24 cases; all blocking states/counts show one localized state and one cost link
```

6. `node tools/check_client.mjs` literal output: **Client catalogs passed: 3326 keys in EN/KO; 1320 references checked.**

The provided full-suite log remains the earlier **7 failed, 7592 passed** evidence; supplied decided input identifies its seven Python 3.14 failures as pre-existing. Supplied full check record is valid but stops at the known approval guard; Node/Python stages are not run there. Neither is represented as a new green full check. Human M1 browser/language checklist remains not run.
