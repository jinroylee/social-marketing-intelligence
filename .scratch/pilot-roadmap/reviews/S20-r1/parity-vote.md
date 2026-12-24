# S20 parity check: Validator report

role: validator · generation: ea112bf3fd344764a7075502c20e3efa · dispatch_id: S20-parity-check · model: claude-opus-5-5

Activation: `pwd` = /Users/makinarocks/smi-h2/sources/validator/ea112bf3fd344764a7075502c20e3efa/tree; `git rev-parse HEAD` = 40e2890d482d9de1d14a0fd41e1d7c6aa57c5399 (the pinned SHA; product files equal da3067a4); `git branch --show-current` = (empty, detached HEAD).

Result: 1 finding, MINOR (not pre-existing). 0 BLOCKER, 0 MAJOR.

The probes are outside the tree, in /private/tmp/claude-501/s/739997903674/scratchpad/val/: `probe-ko.test.mjs`, `probe-ko2.test.mjs`, `probe-ko3.test.mjs`. I made no database run and no full-suite run. `node --test tests/client/monitoring-parity.test.mjs`: 10 tests, 10 pass.

---

## F1 (MINOR): the KO topic view shows the English capability label "Official X recent search for monitoring topics"

- file:line: src/smi_review/static/client/monitoring-display.mjs:139 (`capability: record({route_id: DATA, label: DATA, …})`). The capability read's `label` is shown as data in the capability panel of the topic view (`[data-monitoring-field="label"]`).
- Expected: AC16: "Each visible text of M1 comes from `catalogs.mjs` keys `monitoring.*` in EN and KO". The only exception is stored text: "Stored text (query, topic key, caption, excerpt, actor ID, policy ID) renders as text nodes". The S11 registry label is not stored text of the user or the source. The route already has a catalog text, `monitoring.route.x-recent-search` (EN "X recent search", KO text present).
- Actual: on every topic-view state in KO (topic-new, topic-active, topic-paused, refused-save, refused-poll, the volume and controversy states, topic-second-page), the English sentence shows. Own probe over all 26 states of `tests/fixtures/s20/m1.json` in KO (search for 3 or more English words in a run of text):
```
EN-RUN topic-new | label | Official X recent search for monitoring topics
NODE SPAN {"data-monitoring-value":"label","data-value":""} Official X recent search for monitoring topics | parent P {"data-monitoring-field":"label"}
```
  No other English run occurs in any KO state. All 940 `monitoring.*` keys exist in EN and KO, and the element counts (values, fields, links, buttons) are equal in EN and KO for each of the 26 states.
- Input: real. It is the recorded real capability response in `tests/client/monitoring-values.mjs:5987`, on every topic view.
- Severity: MINOR. One English registry label on the KO screen; no wrong value. Not pre-existing: M1 is new. Note: the S16 D1 screen also shows the capability `label` as data (`discovery.mjs:560`), so the coordinator may decide it is the accepted convention.
- Correction (if accepted): show `monitoring.route.<route_id>` (or a new `monitoring.capability.label.<route_id>` key in EN and KO) in place of the raw `label`, or drop the `label` row. Test first: `tests/client/monitoring.test.mjs` "AC16: the KO topic view shows no English capability label". Input: the default topic view in `ko`. Expected: the visible text does not contain "Official X recent search for monitoring topics".

---

## 1. Parity (P01–P114, the nine retired pages)

I found no missing fact. What I checked:
- I read every base page function at cda051a8: `recent_views.configuration/index/topic/observation/window`, `alert_views.index/detail`, `semantic_views.index/detail`, and base `app.py` `_recent_topic_page`, the GET handlers and the five POST handlers (303 targets). For each heading, note, label, field, control, link, state, empty state and recovery step, I found its P row:
  - Topics page T: P01–P10, P83–P86.
  - Topic page D: P11–P31, P88–P90, P100, P101.
  - Capture page O: P32–P40, P112.
  - Volume history V: P41–P50, P102, P103.
  - Volume assessment W: P51–P61, P104–P111, P114.
  - Controversy history S: P62–P68.
  - Controversy assessment C: P69–P81, P113.
  - All pages: titles P82; 303 results P92–P95; errors P96–P99; 404 P91.
  - The investigation form that base appended to an assessment with an alert (`context_views.form`) is reached through `monitoring.alert.investigateLink` to the kept alert page (P59, P80).
  - Facts that the map drops each have a named decision (P02, P07, P13, P25, P26, P31, P49, P57, P68, P76, P88, P90, P96, P109).
- The fixtures come from f42c03f8. `git diff f42c03f8 cda051a8` of the five view and app files is empty, and f42c03f8 is an ancestor, so the fixtures equal the ticket-base renders.
- `tests/client/monitoring-parity.test.mjs` has one test for each of the nine retired pages (T, D, O, V, S, W, C, page 8, page 9) and an E83 completeness test. Every ID P01–P114 is covered: P32 through `captureParity({title: 'P32'})`. The tests compare values (activation rows, attempt rows, window IDs and times, thresholds, capture fields, history rows), not only labels.
- EN/KO: the element shape is equal in both languages for all 26 parity states, and there are no raw keys. The only English text is F1.
- Already reported in S20 round 1, not counted again: the kept window page's "Assess volume" link (S20 r1 C3).

## 2. Secrecy and access

I found nothing new.
- Fields: reads project allow-listed fields only (`monitoring_reads.py:239-249`: `ACQUISITION`, `CONFIGURATION`, `USAGE`). There is no credential, file path or route configuration. `model_ready` and `offline_route` are booleans. There is no credential reference in `monitoring_reads.py`.
- Stored state: MR1, MR2 and MR3 read with `reconcile=False` (`monitoring_reads.py:750,783,812`), consistent with "MR1 and MR2 write no row". The governed reads reconcile, and MR8 can purge judgments. The contract allows both: "The installed removal of expired, withdrawn or denied bodies and judgments during a read stays".
- Action gates (`_topic_actions`, `monitoring_reads.py:784-793`): with no operator, no action. Activation needs an empty `activation_blockers`. Pause is not offered in `not_activated` or `paused`. Collection needs the offline route, the owner capacity check and readable activation state. The two assessments use the owner `accepts_assessment`: threshold and limits, plus `model_ready` for controversy (S20-G14).
- Retired form routes: `_post` checks CSRF first (422 `invalid_form`) and then falls to `record_not_found` (404). The shared Origin check gives 403. `tests/test_s20_retirement.py::test_ac18_the_five_form_routes_answer_404_after_the_shared_checks_and_write_no_row` asserts 404, 422 for a forged CSRF and 403 for a foreign Origin for all five routes, and that no row changes (`digest`). GET of the same paths serves the M1 shell (`MONITORING_ADDRESS`, `app.py:56`). The shell holds no `<form method="post" action="/monitoring`.

## 3. Changed existing tests

There is no assertion of a base fact that S20 removed, weakened or made empty without an equivalent check elsewhere. I read all 15 modified pre-S20 test files: one background agent read them diff hunk by hunk, and I re-checked its candidates myself.
- These match their contract Risk-flag rows: `h3_registry_scan.py`, `test_decisions_commands.py`, `test_graph_screen.py`, `test_task_reads_http.py`, `test_pilot_configuration.py`, `test_runtime_config.py`, `test_s19_regression_docs.py`, `test_s19_live_volume.py`, `test_s19_r1_proofs.py`, `test_live_recent.py`, `test_recent_monitoring.py`. Several are stronger: exact counts, `== 400` in place of `in {303, 404, 422}`. GF3 holds: the enablement commit edits only the listed entries and adds `tests/test_s20_enablement.py`.
- Each retired page has a parity test (section 1).

Ambiguous items I checked and do not count as findings:
- `tests/test_quantitative_alerts.py:344-362` and `tests/test_semantic_alerts.py:279-309`. The base asserted that the refused form re-render echoed the window IDs and the request ID. The JSON refusal does not echo the IDs. For a forged `actor_id`, the envelope has no `request_id`, because the shared parser refuses before the identity read. The test documents this, and E36 requires only "each 400; no row". The base fact (the human's inputs and request are kept after a refusal) now belongs to the client: P48, P67 and AC14 F4/F5 are asserted in the parity tests (`again.one('[name="detection_window_id"]').value` etc.). The refusal, the 400 and "no row" (`history == []`) stay.
- `tests/test_quantitative_alerts.py:159`: the caption check moved from the assessment page to MR5, because MR8 has no members (`monitoring_reads.py:331`).
- `tests/test_h3_registries.py:649-663` and `tests/test_h3_registries_db.py:116-150`: the base string-escape checks (`'<script>' not in page`) have no counterpart, because the client builds text nodes. An unknown stored reason now shows `Unrecognized value` with the code in `data-value` (AC16 "unknown code has a catalog text"). The MR2 set and length check is stronger. Small drift: the docstring at `tests/test_h3_registries_db.py:117` still says "rendered escaped by the topic page over HTTP". It is a test docstring and changes no behaviour, so it is not counted.
- The negative checks kept on paths that now serve the shell are trivially true: `test_recent_monitoring.py:250`, `test_quantitative_alerts.py:130,172-173`, `test_semantic_alerts.py:333-334`. Each has an MR6 or MR8 assertion beside it that carries the substance.

NO FINDINGS in parts 2 and 3. Part 1: F1 only (MINOR).
