# S20 contract gaps

Read: S20 spec, `S20-contract.md`, `S20-constraints.md`, the edge-case catalog, and the owner code at `f42c03f8` (`recent/store.py`, `recent/route.py`, `recent/sample.py`, `polling/store.py`, `polling/route.py`, `polling/codes.py`, `alerts/store.py`, `semantic/store.py`, `semantic/method.py`, `recent_views.py`, `semantic_views.py`, `app.py`, `tools/check_client.mjs`, existing tests that grep the touched names). Spec citations: S20 §Scope, §Owners, §UI, §Invariants, §Failure and recovery, S20-A01 to S20-A05. "Not settled" means the spec has no rule; the question has the same G number.

## Gaps

| Gap | Catalog class or 'new' | Concrete input | Expected output per spec (cite section) | Why reachable (≤15 words) |
|---|---|---|---|---|
| G1 | C5.5 | Topic with 1,000 windows (`MAX_WINDOWS`); MR2 `activation_blockers`; then MC2 with `suggested_first_window_end` | Owner `prepare_collection_in_transaction` refuses `recent_x_window_limit` (409) for a new end, but the contract blocker list has no such code, so `activate_topic` stays offered and MC2 refuses. Rule of E59: action offered exactly when MC2 answers `activated`; so `recent_x_window_limit` must be a blocker (S20 §Owners) | 1,000 windows is reachable by polling or offline collection |
| G2 | C5.5 | Enabled activation plus policy `can_process` false; MR2 `activation_blockers` and MC2 | MC2 owner order returns `recent_x_collection_not_permitted`; the contract list order starts with `monitoring_poll_already_active`. E59 says each blocker equals the MC2 reason, so the list must follow owner order (permission, literal query, recent time, request bytes, already active, limit) | two blockers true at once is an ordinary state |
| G3 | new | Enabled current activation with (a) `next_window_end` older than 7 days (worker off 8 days); (b) `window_minutes` 10,080; (c) 1,000 attempts of the topic; (d) 20,000 observations. Then `run_due` | Owner returns `waiting` with `invalid_recent_x_window`, `live_x_recent_time_limit` (for (b) at every tick: `window_start` is at most `now`−7d−30 s), `monitoring_poll_occurrence_limit`, `recent_x_observation_limit`, and stores no attempt row. MR2 shows `polling_state` `active`, no attempt, no reason, and `activation_blockers` empty. Not settled (S20 §Scope "actual last collection and health") | (b) is a valid MC1 value; (a), (c) need only time |
| G4 | C3.11 | MC2 and MC4 with `expected_head` 0 (in the 0–2,147,483,647 range of step 3) | Owner `activate` requires version > 0 and answers `invalid_recent_x_version`, which is not in `M1_REASONS`, so the fallthrough gives 400 with reason null. Contract step 3 says only a non-integer or out-of-range value is `invalid_monitoring_head`. Not settled | 0 is a legal head for MC1 so a client can send it |
| G5 | C2.9 / C6.9 | Topic, cadence 60; window for end T saved 13 days ago (or end T before a cadence edit to 45); MC4 for T | Owner returns `duplicate` with the window ID (`prior or ...` skips the end rules). The contract order puts "window end rules" before "an existing window", which gives `invalid_recent_x_window`. S20-A02 asks for no duplicate logical interval; E77 covers only an old head | reopening an old window by retry is the purpose of duplicate |
| G6 | C2.9 | MC4 on a database with 20,000 observations and no offline route; and MC4 with a file whose 200 records all exist | Owner checks the observation limit only at save, after the route and the file read, and per new record: first case `recent_x_route_unavailable` (503 `recent_x_fixture_unavailable`), second case succeeds. Contract order says the observation limit comes before the route. Not testable as written | order differs from owner code |
| G7 | C6.9 | MC1 with `request_id` R and topic `a`, then the same R and the same payload on topic `b` | Owner looks the request up inside the topic (`topic_id AND request_id`) and digest has no key: second call is a new revision `configured` on `b`. AC4 says the same ID with another body is `monitoring_topic_request_conflict`; is the path key part of the body? Not settled | a client or API caller can reuse an ID across keys |
| G8 | new | Receipt of MC3 (`paused`), MC2 `duplicate`, MC5 and MC6 | Receipt keys `topic_key`, `version`, `window_id` for these commands are not stated (owner `deactivate` returns no version; MC5 and MC6 know no topic; `activate` duplicate returns no version). "Keys with no value are null" does not say which have a value. Not settled | every command returns a receipt |
| G9 | C6.9 | Tab 1 pauses A, then activates B. Tab 2 sends MC3 for A | `duplicate` and B stays enabled (E76). The live-region text for `duplicate` of MC3 ("already paused") is false for the topic, which is `active`. Not settled (S20-A02, AC16 live region) | two tabs are in the AC14 model |
| G10 | C3.7 / C6.3 | MC3 for a topic whose current revision `document` or policy `document` is damaged (SQL) | AC7 names only MC2 and MC4 for `monitoring_state_unreadable`. Owner `deactivate` calls `read_topic` and the policy read, which fail on a damaged document (TypeError or a reconcile failure). Pause is the safety action (S20 §Failure and recovery "Pause leaves in-flight history intact"). Not settled | a pause must work when state is damaged |
| G11 | C5.5 | MR1 with `topic_count` 50, or `policies` empty (S20 has no policy-write command); AC1 `allowed_actions` | `configure_topic` is offered unconditionally on MR1, but MC1 for a new topic gives `monitoring_topic_limit` (409), or `monitoring_source_policy_not_found` for every default (`offline-x` is not a stored policy). Rule of C5.5: a refused value removes the action. Not settled which text shows for "no policy" | empty database is the S20-A01 start state |
| G12 | C5.5 | MR2 of a topic with 1,000 windows, or a database at 20,000 observations; `collect_offline` | Offered by the contract rule (route, policy) but MC4 for a new end gives `recent_x_window_limit` or `recent_x_observation_limit`. Action should be absent or the refusal text should be a catalog reason | same limits as G1 |
| G13 | C5.5 | 5,000 volume assessments (or 5,000 semantic, or 20,000 request rows); `assess_volume` and `assess_controversy` | Offered by the contract rule (threshold, route) but MC5 and MC6 give `monitoring_assessment_limit`, `monitoring_semantic_assessment_limit` or the request-limit reasons. Not settled whether the action hides | counts only grow |
| G14 | C6.9 / new | `ReviewApp` with a model route but no credential, or a transport with `enabled` false. MC6 for window W; the operator then fixes the credential; MC6 for W again | Owner saves a `blocked` claim (`model_credential_unavailable` or `model_live_disabled`). The key `fingerprint(window, method, asdict(route))` has no credential or transport flag, so the second MC6 reopens the blocked claim and never calls the model. AC5: "a new request for the same window, method and configuration makes none". `assess_controversy` is offered when "a model route is configured". Not settled | credential is outside the digest |
| G15 | C6.9 | MC5 or MC6 request R sent, response lost; server restarts with another threshold, model route, or the AC9 live-page version; the client sends `resend` (R4) | Owner digest holds the method document and configuration: `detection_request_conflict` or `semantic_request_conflict` (409). AC5 says an equal replay gives `duplicate`. Contract and owner disagree | restart and the AC9 commit are planned |
| G16 | C2.1 / C2.3 | MC5 with baseline equal to detection; baseline later than detection; baseline in another topic (saved with `native_publication_incomparable`, `windows_incomparable`, `topic_incomparable`). Then MR7 `topic=<either>` | The meaning of the `topic` filter for a row with two windows is not stated. E09 to E11 have one window per row. Not settled | MC5 takes two free window IDs |
| G17 | C3.5 | MR1 `?x=1`; MR3 `?limit=5&limit=6`; MR7 with no `method`, `method=semantic`, `topic=Cushion`, `topic=unknown`; MR6 `/captures/not-a-uuid`; MR8 `/assessments/volume/not-a-uuid`, `/assessments/other/<id>`; uppercase UUID in a path | The "M1 request errors" list covers POST bodies only. Codes for GET query errors, a bad observation or assessment ID (only `invalid_monitoring_window_id` exists), an unknown topic in MR7 (404 or empty list) and a bad method are not stated. E12 and E29 cover `limit` and `cursor` only. Not settled | the parser meets these as soon as a URL is typed |
| G18 | C6.13 | `checkSaved` after a lost `save`, a lost `collect` of an old end | Proof of effect (AC14) needs `request_id` on MR2 `revisions`, but AC1 revision keys are `{version, settings, recorded_by, recorded_at}`: nothing to compare with `m1:configure:<id>`. `collect` needs "a window of the topic with that end", but MR3 page 1 holds the newest 25 by end, and MR2 has no window list; an old end is off page 1. Expected: the read proves the effect (AC14 F4) | AC14 rules cannot run with the listed keys |
| G19 | C6.13 | MC1 `accepted`, no timer yet; the marketer presses `save` again (edited still differs from stored) | AC14 does not say `accepted` starts an MR2 read. F1 and F2 change only on an applied `loaded`. Without a read, `save` stays offered (dirty) and sends the old `expected_head`, so the app conflicts with itself. AC13 "no other timer or poll" must allow or forbid a post-command read. Not settled (S20 §Invariants, AT conflicts) | a save is followed by another action within one timer period |
| G20 | C6.13 | New-topic form, key `cushion` (exists, head 3); `save` gives `monitoring_topic_version_conflict` `current_head` 3; `keepMine`. Also: key edited from `a` to `b` while the save of `a` is in flight | R5 `keepMine` sends MC1 with the user's text at head 3: it silently overwrites another topic's settings, from the new-topic state. R9 and R7 do not say which state ("one for each topic key and one for the new topic") receives the answer when the key field changed in flight. Not settled | one text field is both identity and draft |
| G21 | C6.13 | Confirmation open for `S`; the marketer edits the first-window field (E109 and E110 have it as a focus place) to `S2`; `confirmActivation` | R6: sends "the version and the end that the confirmation showed". F6 holds `first_window_end` with no edit event. Is the field editable? If yes, the sent value is not the shown one | E109 and E110 name a field |
| G22 | C3.5 | MC2 payload `confirmed` of `false`, `"true"`, `1`, `null` | Step 4 gives both "wrong JSON type is `invalid_monitoring_request`" and "`confirmed` other than `true` is `monitoring_activation_confirmation_required`". For `"true"`, `1`, `null` the two sentences overlap. Recommended: only boolean `false` gives the confirmation reason | step 4 is ambiguous |
| G23 | new | Assessment history views `/monitoring/assessments` and `/monitoring/semantic-assessments` (legacy V and S pages carried the forms P44 to P48, P65 to P67); an ID typed or selected there | AC11 puts "the assessment forms" in the topic view; AC14 state is "one for each topic key and one for the new topic", so a topic-less history view has no state. Legacy page place for P44 to P48, P62 to P68 is not decided; E83 needs a place or a drop. Not settled | legacy pages had a form on the history URL |
| G24 | C5.6 | EN and KO render of: `coverage.limits` ("Only the supplied synthetic fixture ..."), `coverage.field_coverage`, `acquisition.route`/`version`/`declared_coverage`/`sampling.method`/`record_schema`, `method.name`/`metric`/`significance`/`uncertainty` (four stored English sentences), `actor_kind`, `generated_by.kind`, `usage` keys, policy flags, `result_statement` ten values, volume `_message` text | AC16 value list omits these producer-written values (several are English prose, not codes). `result_statement` values are "built from the other fields"; the text language is not stated (server English would show in KO). Required by the lesson: every value a producer writes has an EN and KO text | producers write them on every window |
| G25 | C3.7 / C6.1 | MC2 `first_window_end` `0001-01-01T00:00:00+05:00` and MC4 `window_end` `9999-12-31T23:59:59-05:00`; also `set_policy` `expires_at` and CLI `activate-x-topic` with the same value | E39 expects 400 `invalid_recent_x_time`. `recent.route.instant` catches ValueError, AttributeError and TypeError only; `astimezone` raises OverflowError (as `sample.py` already handles). The fix is a change of `recent/route.py` that "Interfaces touched" does not name, and E61 says other callers keep their results | E39 cannot pass without an owner change |
| G26 | C3.12 / C5.1 | Offline fixture record with `captured_at` after the owner clock (fixed `monitoring_clock`); MC4 | `save_collection_in_transaction` raises `invalid_recent_x_source_time` (not from the file read); fallthrough: 400 reason null. Contract maps only "each code that the offline file read raises" to 503 `recent_x_fixture_unavailable`. The file is server-owned, the marketer cannot fix it. Not settled | the test and real clocks can lag the fixture |
| G27 | C4.7 / C4.4 | `tests/test_s19_r1_proofs.py::test_r92_roadmap_states_the_trusted_constructor_selection` (count of `NEW_SENTENCE` equals 1 in `plan_source.json`, `plan.json`, `specs/19-...md`; `Live-page method versions are enabled only under an accepted W02.` in `plan.json` and spec 19); `tests/test_s19_regression_docs.py::test_r26...` (exact heading list and fact words of `docs/monitoring.md`); `test_r29...` (module AGENTS words) | Contract lists `test_r92` as "Expected without change", while E50 greps `W02`/"not enabled" phrases in `implementation-roadmap/` and rewrites the rendered plan files that `test_r92` pins. Each such pinned test must be in "Existing tests that S20 changes" or E50 must name the sentences that stay | pytest reads these files directly |
| G28 | K1 focus | Escape in the confirmation after an applied read removed `activate_topic` (F6 ends) or after the opening control was re-rendered; after a refused MC2 or MC3 | E109 puts focus "on the opening control". If the control no longer exists, or the result is a refusal, the focus place is not stated ("After an activation or a pause" the focus goes to the polling heading, success or refusal?). Not settled | a revalidation re-renders controls |
| G29 | C3.4 / C6.11 | Shell `GET /monitoring/topics/A`, `/monitoring/topics/a%2Fb`, `/monitoring/topics/<81 chars>`, `/monitoring/observations/NOT-A-UUID` | AC11: "answers 200 also for an unknown or malformed ID". E34 gives "400 for each value that reaches the route, else 404", mixing the API and the shell. Legacy regex `[a-z0-9_-]+` gave 404 for these. Which URLs are 200 shells and which are 404 is not stated. Not settled | typed URLs and old bookmarks |

## ACs and rows not testable as written

- AC3 and AC2 ordering: "newest `recorded_at` first, then ID" and "newest `window_end` first, then ID" give no direction for the ID tie. A fixed `monitoring_clock` makes all `recorded_at` equal (E19 with 120 rows); the page order cannot be asserted. State ascending or descending.
- MR9 (AC8, AC11, S20-Q6): no AC lists the keys of the `data` of `GET /monitoring/snapshots`. The owner list holds the human `question` and `market_context` text with no cap; the shape, order key and the 50 cut are not testable.
- AC3 MR8 `windows`: volume has a baseline that can be null and a detection window; controversy has one window. The key layout (object with `baseline` and `detection`, or a list) and the controversy shape are not stated.
- AC3 `result_statement`: "each value is built from the other fields" gives no exact text, type or language, so the ten values cannot be asserted (see G24).
- AC15 "explores each order of events" has no finite depth; "at most 5 minutes on the managed environment" is a machine measure. Give a depth bound and a state-count bound.
- AC9 bullet 2 and E115: they describe the product "before the recorded acceptance", while `S20-constraints.md` S20-Q1 records the acceptance. After the separate commit E115 has no runnable state; mark it as a test of the first commit only.
- AC4 MC2 and AC1 `activation_blockers`: "the ordered list of codes that MC2 returns now" is not testable until G2 fixes the order.
- E34 (row): "400 for each value that reaches the route, else 404" does not say which values reach the route (see G29).
- E22: "same outcome as version 1" for windows with `sample_kind` `synthetic_sample`; the volume `count_bound` rule says a comparison without the key is `exact`; v1 and live-page v2 comparison keys differ (the live-page row has `detection_count_bound`). The expected `comparison` key set per version is not stated.

## Questions of intent

G3. What does the screen show for an enabled current activation that `run_due` can never advance (`next_window_end` older than 7 days, `window_minutes` 10,080, 1,000 attempts, window or observation limit)?
- Option A: add the cases to `activation_blockers` where the validator can decide at activation (MC1 `window_minutes` 10,080 stays valid but MC2 refuses `live_x_recent_time_limit`), and add a `polling_state` `stalled` with a reason text for the runtime cases.
- Option B: leave `active` and show nothing (today).
- Recommend A. Cheapest form: MC2 and `activation_blockers` run the run-time validator (`activation=False`) at `suggested_first_window_end`, and `polling_state` `stalled` when the enabled activation is older than the 7-day rule.

G4. MC2 and MC4 with `expected_head` 0.
- Option A: `invalid_monitoring_head` for 0 on MC2, MC3-less commands and MC4 (range 1–2,147,483,647).
- Option B: leave the owner code (400, reason null).
- Recommend A; add one catalog text, no new emitter.

G5. MC4 for an existing window outside the end rules.
- Option A: `duplicate` (owner). Option B: refuse with `invalid_recent_x_window`.
- Recommend A; reword the MC4 order to "existing window before the window-end rules", and add an E-row (old window; cadence edited).

G6. Order of the observation limit in MC4.
- Option A: keep the owner order (route, policy, file read, save-time limit) and fix the contract text. Option B: add a pre-check before the route.
- Recommend A; the limit depends on the file content.

G7. MC1 `request_id` reused on a second topic key.
- Option A: keep the owner (new revision on the second key; the digest has no key). Option B: add the path key to the digest, so the same ID on another key is `monitoring_topic_request_conflict`.
- Recommend B; the owner change is one field of the digest (E74 row for it). B needs a change of the MC1 owner and cannot break stored digests only if the change is limited to M1 request IDs (`m1:configure:` prefix with the key).

G8. Receipt values per command.
- Option A: a table of the eight keys per command and status (for example MC3: `topic_key`, `activation_id`, `version` null; MC5 and MC6: `topic_key` null, `window_id` the detection window).
- Option B: leave them to the implementer.
- Recommend A; it costs one table and gives one assertion per cell (C8.4).

G9. Text for MC3 `duplicate` when another activation is enabled.
- Option A: the result text names the activation (`monitoring.pause.alreadyPaused` for that activation) and the next read shows the true state. Option B: the same text as `paused`.
- Recommend A, and the live region should say that this activation is already paused.

G10. MC3 with an unreadable policy or revision document.
- Option A: pause writes `enabled=false` with no read of the settings or the policy; works whenever the activation row exists. Option B: `monitoring_state_unreadable`.
- Recommend A; a stop control must not fail on the same damage that makes a start unsafe. Add an E-row with SQL-damaged documents.

G11–G13. Offered actions that always refuse (`configure_topic` at 50 topics or with no policy; `collect_offline` at the window or observation limit; `assess_*` at the assessment limits).
- Option A: each predicate calls the same count check as its command and hides the action; for "no policy" the screen shows `monitoring.form.noPolicy` ("a trusted operator must store a policy in Python").
- Option B: offer and show the refusal reason.
- Recommend A for the limits (C5.5 rule) and the notice for "no policy" so the S20-A01 empty database does not show a form that cannot save.

G14. `assess_controversy` when the model credential or transport is not usable.
- Option A: offer only when route, credential and an enabled transport (or a simulated mode) are present; the screen shows `monitoring.controversy.configurationRequired` otherwise. Option B: also change the owner digest so a blocked claim is retried after configuration changes.
- Recommend A (no owner change, keeps "one claim, one call"); add an E-row: credential absent gives no claim row.

G15. Replay of MC5 or MC6 after a threshold, route or method-version change.
- Option A: accept the owner `detection_request_conflict` or `semantic_request_conflict` and change AC5 to "equal replay, unchanged configuration". Option B: look up the saved request by ID before the digest.
- Recommend A; the client keeps its inputs (R12) and the marketer sends a new request.

G16. `topic` filter of MR7.
- Option A: the topic of the detection window (volume) or the window (controversy). Option B: either window.
- Recommend A, one rule for both methods; add E-rows for baseline in another topic and baseline equal to detection.

G17. Parser rules for GET reads.
- Option A: every query key at most once and only the listed keys (else 400 `invalid_request`, reason null); a bad ID or `method` gives 404 with the `*_not_found` reason of its read (`monitoring_window_not_found`, `recent_x_observation_not_found`, `monitoring_assessment_not_found`); an unknown topic in MR7 gives 404 `monitoring_topic_not_found`.
- Option B: add `invalid_monitoring_*` codes (changes the 49-code list).
- Recommend A, as the S13 task reads do.

G18. Proof of effect for `save` and `collect`.
- Option A: MR2 `revisions` and `current` carry `request_id`; MR3 gains an optional exact `window_end` key, or MR2 gains `collected_ends`.
- Option B: `checkSaved` for `save` compares settings and version only, and `collect` has no proof (only `resend` or `discardUncertain`).
- Recommend B for `collect` (an owner `duplicate` makes resend safe) and A for `save` (a `request_id` key), so the table rule of AC14 stays true.

G19. Read after a command.
- Option A: each `accepted` or `duplicate` receipt starts one MR2 read of that topic (counts as the revalidation of that key; no timer). Option B: wait for the timer.
- Recommend A, and AC13 states it as the only exception to "no other poll"; F2 and R7 then work from an applied `loaded`.

G20. New-topic form collision and key edit in flight.
- Option A: a `monitoring_topic_version_conflict` on the new-topic state offers `openExisting` (go to topic with its settings loaded; draft kept) and no `keepMine`; the key field is read-only while F3 is set.
- Option B: allow `keepMine` as for a saved topic.
- Recommend A; B overwrites another topic with no warning.

G21. First-window field in the confirmation.
- Option A: read-only text; Option B: editable, F6 holds the edited value and an `editActivationEnd` event is in the alphabet.
- Recommend A; the suggestion is the only safe value and E109 and E110 then need no field.

G22. `confirmed` not a boolean.
- Option A: `invalid_monitoring_request` for any non-boolean; `monitoring_activation_confirmation_required` only for `false`. Option B: both give the confirmation reason.
- Recommend A.

G23. Forms on the history views.
- Option A: the forms live only in the topic view; the history views carry a link to the topic's forms and a `topic` filter control; parity P44 to P48 and P65 to P67 name the topic view as the place. Option B: a history-view form with a topic-less state.
- Recommend A; the AC14 state is per topic.

G24. Language of producer-written text.
- Option A: each stored English sentence (`coverage.limits`, `method.metric`, `method.uncertainty`) and `result_statement` value becomes a catalog key chosen by a registry (version, kind, count bound); `result_statement` is a structured object (code and data per key), not prose. Option B: show stored English with an "English text" mark.
- Recommend A for fixed vocabulary; B only for `method.*` stored sentences, listed as exceptions with a test.

G26. `invalid_recent_x_source_time` in MC4.
- Option A: 503 `recent_x_fixture_unavailable` (the file holds the record; the marketer cannot change it). Option B: keep 400, reason null.
- Recommend A; add the code to the MC4 mapping list.

G28. Focus after a re-render or a refusal.
- Option A: focus goes to the polling panel heading when the opener is gone, and for each command result (success or refusal) of MC2 and MC3. Option B: only for success.
- Recommend A, with one row each.

G29. Shell URLs for a malformed ID.
- Option A: every path of the seven shell patterns with any one non-slash segment is a 200 shell (the client shows `monitoring.notFound`); extra segments are 404. Option B: only a syntactically valid ID gives 200.
- Recommend A, as S13, S15 and S16 did; then fix E34 into two rows (API and shell).
