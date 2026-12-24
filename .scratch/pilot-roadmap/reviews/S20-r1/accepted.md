# S20 round 1 accepted findings (reviews/S20-r1/)

Tally: `python3 tools/tally.py reviews/S20-r1` (2 Claude-voter votes and 1 Validator vote for each candidate; the Claude lead wrote the hunts, the merge and the 24 votes). Answerer decisions: answers/S20-r1-ans-decisions.md.

| ID | Tally severity | Validator severity | Result |
|---|---|---|---|
| C1 | MINOR | MINOR | fix |
| C2 | MAJOR | MAJOR | fix |
| C4 | MINOR | MINOR | fix |
| C5 | MINOR | MINOR | fix |
| C6 | MINOR | MINOR | fix |
| C7 | MINOR | MINOR | fix |
| C9 | MINOR | MINOR | fix |
| C10 | MINOR | MINOR | fix |
| C11 | MINOR | MINOR | fix |
| C3 | MINOR | MINOR | fix; decided (a) by the Answerer |
| C8 | - | MINOR | fix; decided (a) by the Answerer |
| C12 | - | MINOR | fix; decided (b) by the Answerer |
| P1 | - | MINOR | fix (Validator parity check, reviews/S20-r1/parity-vote.md, finding F1) |

Round 1 corrects every accepted finding, MINOR included. Round 2 and 3 correct only MAJOR and BLOCKER.

Answerer RULE lines (binding):
- S20-R1-C3: The "Assess volume" link on the kept window page and on the window that the kept alert pages embed opens the topic view of the window's topic (`/monitoring/topics/{key}`), and the label stays.
- S20-R1-C8: Correct the false "W02 is open" docstring sentences in tests/test_s19_live_volume.py, tests/test_s19_live_semantic.py and tests/test_s19_r1_proofs.py with no assertion change, and list the three edits in the sign-off pack for the owner.
- S20-R1-C12: Remove `invalid_recent_x_policy` from the M1 reason list (53 reasons), and a non-string `source_policy_id` keeps `invalid_monitoring_topic` like every other setting type error.

Coordinator decisions (binding):
- C1: the contract AC1 key list of MR2 gets one more `data` key `blocking_attempt` (the attempt item shape, or null) so that the behaviour of AC11 and E20 can hold; amend AC1, the AC19 recording and the tests in the same change. The behaviour is binding; the key name is the Validator's proposal and may change if the Implementor lists a reason in the report.
- C12 (Answerer decision b) changes the number of M1 reasons from 54 to 53 in the contract, the catalogs and every test that counts them. The independent acceptance tests count the reasons too; the coordinator updates them after this correction.
- Gate residual (not a review finding): tests/test_s20_monitoring_reads.py, `test_e102_e103_e150_lower_bounds_and_saturated_baselines`, line about `'method_version_unsupported' in data['limitations']`: assert the exact length (or the whole list) of `limitations` in the same function (contract E94). Fix it in this ticket.
- Round 1 correction is focused: no full serial pytest in this ticket. Run the touched test files, the client Node tests, check_client, the checker, ruff, mypy, static checks, docs check and the recorder with the label S20-r2fix (see the ticket).

## Validator correction instructions

C1, C2, C4, C5, C6, C7, C9, C10 and C11 have no Answerer decision. For C3, C8 and C12 every instruction line below is `consistent` with the Answerer rule of the same ID (the rule decides what the code does; the Validator's extra means are marked non-binding).

### C1 — interval_blocked with the blocking attempt older than the newest 100

**CORRECTION INSTRUCTION (C1)**
- Behaviour to reach (binding: AC11, E20): in the E20 state the polling panel shows the `state` field and the `/costs/<operation_id>` link (`monitoring.attempt.costLink`) of the attempt whose `window_end` equals the enabled activation's `next_window_end`. The output is the same whether that attempt is in the newest 100 or not.
- Means (NON-BINDING; needs a coordinator contract amendment of AC1 first): add one MR2 `data` key, for example `blocking_attempt` (the attempt item shape, or null). `RecentPolling.topic_view` (`src/smi_monitoring/polling/store.py:201`) reads it by `(activation_id, window_end = next_window_end)`. `pollingNodes` uses it in place of the search through `data.attempts`. The AC19 recording `tests/client/monitoring-values.mjs` and its Python comparison get the key.
- Failing tests to commit first: (1) `tests/test_s20_polling_owner.py::test_e20_mr2_carries_the_blocking_attempt_beyond_the_newest_hundred`. Input: the E20 setup of `test_e20_the_state_reads_the_attempt_of_the_next_end_and_not_only_the_newest_hundred`. Expected: `attempts` has length 100 and lacks the attempt; the new key equals that attempt (occurrence ID, `state` `uncertain`, `operation_id`). (2) `tests/client/monitoring.test.mjs` "E20: interval_blocked shows the state and the cost link of a blocking attempt older than the newest 100". Input: recorded `topicActive` with 100 later attempts, `attempt_count` 105, `attempts_truncated` true, and the new key. Expected: exactly one `[data-monitoring-value="state"]` and one `/costs/f6a2be5d-…` link in `[data-monitoring-panel="polling-state"]`.
- Scope: no change of `polling_state` derivation, `codes.py`, `attempts` order or limit, or the run_due path (Out of scope).

### C2 — an accepted new-topic save makes two MR2 reads of the new key

**CORRECTION INSTRUCTION (C2)**
- Behaviour to reach (binding: R13, AC13, S20-G19): an `accepted` or `duplicate` receipt of a new-topic save makes exactly one `GET /monitoring/topics/<key>`. The navigation to `/monitoring/topics/<key>` still pushes one history entry (AC14 test "a new topic opens its topic view with one history entry") and opens the other keys of the topic view once each. The receipt read is the revalidation of `monitoring-topic:<key>`; the navigation does not start a second read of that key. R13 still holds for a saved topic (one read), and R14 still gives two reads for `openExisting`.
- Failing test to commit first: `tests/client/monitoring.test.mjs` "R13: an accepted or duplicate new-topic save makes exactly one MR2 read of the new key". Input: path `/monitoring/topics`; type `lip-tint` and `lip tint`; save; the command answers `configured` (and in a second case the duplicate receipt). Expected: `count(m, 'GET /monitoring/topics/lip-tint') === 1` after `settle()`; `m.place.pathname === '/monitoring/topics/lip-tint'`; `history.entries.length === 2`. Add a checker or mutation case in `tests/client/monitoring-form-check.mjs` only if the reducer effect list changes.
- Scope: `monitoring-form.mjs` and/or `monitoring.mjs` only. Do not change GF2/R14 behaviour, the R1 sequence fencing (S20-GF4), or the read counts of other views.

### C4 — the DAMAGED sentinel reaches `json.dumps` (MR7/MR8 controversy 503; kept window page TypeError)

**CORRECTION INSTRUCTION (C4, one class: covers instance A and instance B)**
- Behaviour to reach (binding: AC7, E38, contract "M1 unreadable value", Risk flag):
  1. Semantic owner: `window_readable` (`src/smi_monitoring/recent/documents.py`) returns False when a member's `captured_at`, `published_at` or `imported_at` is `DAMAGED`. `SemanticAlerts._read` then makes no fingerprint (inputs None), does not purge (purge needs a readable window), and MR8/MR7 answer 200. The result is the same as for a damaged window document (compare `tests/test_s20_alert_owners.py::test_e38_a_damaged_window_never_purges_the_judgments`). Check the same path in `SemanticAlerts.history`/`notifications` and in `QuantitativeAlerts._read`.
  2. Existing callers of `RecentMonitoring.read_window` / `read_window_in_transaction` (kept window page, kept alert pages, `promotion/store.py:51` → `_publish` `json.dumps(record)`) receive no `DAMAGED` object where base returned a value. An over-limit integer gives what base gave (its digit text), so the kept page renders. NON-BINDING: for values that base also could not decode (non-finite, too deep, unholdable time), render a fixed text such as "Unknown" on the kept page, not an exception.
- Failing tests to commit first: (a) `tests/test_s20_monitoring_reads.py::test_e38_an_unconvertible_member_time_keeps_the_controversy_reads_200`. Input: the `pair` fixture, `m1.judge(pair[1])`, then SQL `UPDATE recent_x_observations SET <col>='infinity'|'-infinity'` for one member, for each of `captured_at`, `published_at`, `imported_at` (name the producer per S20-GF5). Expected: MR8 and `GET /assessments?method=controversy` are 200, with `assessment_count` 1, and judgments are not purged. (b) `tests/test_s20_recent_owner.py::test_kept_window_page_renders_an_over_limit_integer`. Input: `save_live_window`, then `tamper_sql(recent, id, "repeat('9',5000)")` from `tests/test_s19_r2_fixes.py`, then `recent_views.window(recent.read_window(id, READER))` and `GET /monitoring/windows/{id}`. Expected: no exception, HTTP 200, and `test_s19_r2_fixes` stays green.
- Scope: the tolerant decode stays for M1 reads. No change of `run_due`, the registries or stored values. Keep `retrieval_bound_seconds` None for the over-limit integer.

### C5 — docs/user-guide.md:880 describes the retired topic and timeline pages

**CORRECTION INSTRUCTION (C5)**
- Behaviour to reach (binding: AC17, AC2, AC18): rewrite the paragraph for the M1 screen: the window list and the capture list show one page of 25 by default (limit 1–100); "Next" and "First page" replace the page (AC13); every saved window and capture is reachable through `next_cursor` (AC2). Remove "Topic pages show the latest 100 windows" and the browser "timeline pages". Keep the separate-times sentence.
- Failing test to commit first: `tests/test_s20_docs.py::test_user_guide_states_m1_pages_not_retired_pages`. Input: `docs/user-guide.md`. Expected: no "Topic pages show the latest 100 windows" and no "timeline default is 50"; it contains "25" next to the window/capture list text.
- Scope: docs/user-guide.md only (STE100). `docs/monitoring.md:168` (Python `timeline()`) stays.

### C6 — AGENTS.md and docs/monitoring.md name read_window_in_transaction as the alert/semantic composition

**CORRECTION INSTRUCTION (C6)**
- Behaviour to reach: `src/smi_monitoring/alerts/AGENTS.md:7` names `RecentMonitoring.snapshot(connection)` (the `RecentSnapshot` view, workspace lock held to the caller's commit) as the composition interface. `src/smi_monitoring/recent/AGENTS.md:11` says `read_window_in_transaction` remains for `promotion` and that alert/semantic owners compose `snapshot`. `docs/monitoring.md:249` says the same. Keep the S19 fact words that `tests/test_s19_regression_docs.py::test_r29_module_instructions_name_the_new_interfaces` and `test_r26_r27_r28_r32_r72_r73_…` pin.
- Failing test to commit first: `tests/test_s20_docs.py::test_composition_interface_named_as_snapshot`. Input: the three files. Expected: `alerts/AGENTS.md` contains `snapshot(` and does not name `read_window_in_transaction` as the alert consumption; `docs/monitoring.md` names `snapshot` for the alert and semantic owners.
- Scope: text only. The edits list for sign-off names both AGENTS.md files (S20-Q8). No code change.

### C7 — smi_runtime/codes.py and smi_runtime/AGENTS.md say the alert owner has no registry

**CORRECTION INSTRUCTION (C7)**
- Behaviour to reach (binding: AC16 registry, runtime AGENTS rule): `smi_runtime/codes.py` takes the six detect-refusal constants (and `VOLUME_THRESHOLD_UNCONFIGURED` where it is used) from `smi_monitoring.alerts.codes`. `ALERT_DETECT_REFUSAL_CODES` keeps exactly the same string set. The comment and `src/smi_runtime/AGENTS.md:11` no longer say the alert owner has no registry. NON-BINDING: if an import is unwanted (dependency direction), change only the comment and the AGENTS.md sentence.
- Failing test to commit first: `tests/test_s20_client_display.py` (or a new `tests/test_s20_registries.py`) `::test_runtime_alert_refusals_come_from_the_volume_registry`. Input: `smi_runtime.codes.ALERT_DETECT_REFUSAL_CODES`. Expected: each member `is` (or equals and is imported from) the `smi_monitoring.alerts.codes` constant; the set is unchanged; `tests/test_h3_registry_golden.py` stays green (E158).
- Scope: no string value changes; no STORED_REASONS membership change. The protected AGENTS.md edit needs owner approval (outside S20-Q8).

### C9 — docs/user-guide.md:794 says "Open **Recent X**"; the navigation label is "Market monitoring"

**CORRECTION INSTRUCTION (C9)**
- Behaviour to reach: line 794 says "Open **Market monitoring**" (the EN `nav.monitoring` text), then the two URLs.
- Failing test to commit first: `tests/test_s20_docs.py::test_user_guide_names_the_navigation_label`. Input: `docs/user-guide.md` and `catalogs.mjs` `nav.monitoring` EN. Expected: the guide contains `**Market monitoring**` and not `Open **Recent X**`.
- Scope: one line.

### C10 — docs/local-review.md:588 omits the MC4 fixture-code mapping

**CORRECTION INSTRUCTION (C10)**
- Behaviour to reach: before line 588's fallback sentence, add the contract order: "The listed codes map first. MC4 maps `recent_x_route_unavailable`, `invalid_recent_x_source_time` and each code that the offline file read raises to 503 `recent_x_fixture_unavailable`. Then …".
- Failing test to commit first: `tests/test_s20_docs.py::test_local_review_states_the_mc4_fixture_mapping`. Input: the M1 reasons section of `docs/local-review.md`. Expected: it names `invalid_recent_x_source_time` and the MC4 mapping to `recent_x_fixture_unavailable` before the `invalid_` fallback.
- Scope: docs/local-review.md only. No code change (E66, E152 already pass).

### C11 — docs/local-review.md:537 says each list with a limit gives its count; MR4 has none

**CORRECTION INSTRUCTION (C11)**
- Behaviour to reach: the sentence names the counts that exist (MR3 `window_count`, MR5 `member_count`, MR7 `assessment_count`, plus the MR1/MR2 counts) and states that MR4 has no count. The `next_cursor` clause stays.
- Failing test to commit first: `tests/test_s20_docs.py::test_local_review_does_not_claim_a_count_for_mr4`. Input: `docs/local-review.md`. Expected: no "Each list with a limit gives its count"; the count sentence names the counts above.
- Scope: docs only; MR4 shape unchanged (AC2).

### C3 — kept window page link "Assess volume"

**CORRECTION INSTRUCTION (C3)**
- Behaviour (binding: Answerer rule S20-R1-C3, consistent with E148 and P106): the link on `recent_views.window()` and on the window that the kept alert pages embed opens `/monitoring/topics/{key}` with the topic key of the window; the label stays. This line is consistent with the Answerer rule.
- Failing test first: a page test of each of the three kept pages that reads the href. This line is consistent with the Answerer rule.

### C8 — docstrings that say W02 is open

**CORRECTION INSTRUCTION (C8)**
- Behaviour (binding: Answerer rule S20-R1-C8): correct the false sentences in the module docstrings of tests/test_s19_live_volume.py, tests/test_s19_live_semantic.py and tests/test_s19_r1_proofs.py; no assertion changes; list the three edits in the sign-off prep report. This line is consistent with the Answerer rule.

### C12 — reason code invalid_recent_x_policy

**CORRECTION INSTRUCTION (C12)**
- Behaviour (binding: Answerer rule S20-R1-C12, decision b): remove `invalid_recent_x_policy` from the M1 reason list (53 reasons) in the code, the catalogs (EN and KO), the contract (AC8 or wherever the 54 reasons are counted) and the tests that count them; a non-string `source_policy_id` keeps `invalid_monitoring_topic`. This line is consistent with the Answerer rule.
- The Validator's variant (a) is superseded by the Answerer decision (b).

### P1 — KO topic view shows the English capability label (parity finding F1)

**CORRECTION INSTRUCTION (P1)**
- Behaviour (binding: AC16 "each visible text ... from catalogs.mjs keys"): the capability label of the topic view (monitoring-display.mjs:139) shows through a catalog key (EN and KO) chosen by the capability route, and an unknown route shows the unreadable text; no English data string shows in the KO view. Text: see reviews/S20-r1/parity-vote.md F1.
- Failing test first: a KO render of the topic view with the recorded MR1 answer; no Latin capability sentence in the capability panel.
