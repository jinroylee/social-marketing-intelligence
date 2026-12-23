# S20 gap cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S20: "Operate independent topics, activation and alert history". A marketer configures and explicitly activates an independent monitoring topic and inspects its windows, alert history and original alert evidence, in the new monitoring screen M1 (no campaign or knowledge base needed). Deliver topic revision, activation and pause, method, cadence, bounds and retention controls, the actual last collection and health, alert history and snapshots. Saving topic settings grants no recurring live authority; configuration edits need a fresh activation. Retire the old pages that M1 replaces once parity tests pass.

Requirement text and decided rules (already settled; do not reopen): M1 is the new monitoring screen; topic settings never grant recurring live authority; activation is explicit with a confirmation of the version and the first interval; the monitoring operator may activate and pause in M1; source policy and thresholds are read-only in M1; the old topic, capture and assessment pages and their five form routes are retired after parity tests pass; "at least" labels stay on the kept alert pages; a resume on an interval that was already attempted is refused with `monitoring_poll_interval_attempted`. Every value that a producer can write shows in EN and KO with a catalog text; a read of a damaged stored value shows unreadable, never a 503. Commands carry a request ID and are idempotent.
Each card below is a gap that the contract examiner found. Decide: pick option A or B (or one short rule). The proposal is the recommended option unless you see a requirement that it misses.

## S20-G3 — What does the screen show for an enabled current activation that `run_due` can never advance (`next_window_end` older than 7 days, `window_minutes` 10,080, 1,000 attempts, window or observation limit)?
- Option A: add the cases to `activation_blockers` where the validator can decide at activation (MC1 `window_minutes` 10,080 stays valid but MC2 refuses `live_x_recent_time_limit`), and add a `polling_state` `stalled` with a reason text for the runtime cases.
- Option B: leave `active` and show nothing (today).
- Recommend A. Cheapest form: MC2 and `activation_blockers` run the run-time validator (`activation=False`) at `suggested_first_window_end`, and `polling_state` `stalled` when the enabled activation is older than the 7-day rule.

## S20-G4 — MC2 and MC4 with `expected_head` 0.
- Option A: `invalid_monitoring_head` for 0 on MC2, MC3-less commands and MC4 (range 1–2,147,483,647).
- Option B: leave the owner code (400, reason null).
- Recommend A; add one catalog text, no new emitter.

## S20-G5 — MC4 for an existing window outside the end rules.
- Option A: `duplicate` (owner). Option B: refuse with `invalid_recent_x_window`.
- Recommend A; reword the MC4 order to "existing window before the window-end rules", and add an E-row (old window; cadence edited).

## S20-G6 — Order of the observation limit in MC4.
- Option A: keep the owner order (route, policy, file read, save-time limit) and fix the contract text. Option B: add a pre-check before the route.
- Recommend A; the limit depends on the file content.

## S20-G7 — MC1 `request_id` reused on a second topic key.
- Option A: keep the owner (new revision on the second key; the digest has no key). Option B: add the path key to the digest, so the same ID on another key is `monitoring_topic_request_conflict`.
- Recommend B; the owner change is one field of the digest (E74 row for it). B needs a change of the MC1 owner and cannot break stored digests only if the change is limited to M1 request IDs (`m1:configure:` prefix with the key).

## S20-G8 — Receipt values per command.
- Option A: a table of the eight keys per command and status (for example MC3: `topic_key`, `activation_id`, `version` null; MC5 and MC6: `topic_key` null, `window_id` the detection window).
- Option B: leave them to the implementer.
- Recommend A; it costs one table and gives one assertion per cell (C8.4).

## S20-G9 — Text for MC3 `duplicate` when another activation is enabled.
- Option A: the result text names the activation (`monitoring.pause.alreadyPaused` for that activation) and the next read shows the true state. Option B: the same text as `paused`.
- Recommend A, and the live region should say that this activation is already paused.

## S20-G10 — MC3 with an unreadable policy or revision document.
- Option A: pause writes `enabled=false` with no read of the settings or the policy; works whenever the activation row exists. Option B: `monitoring_state_unreadable`.
- Recommend A; a stop control must not fail on the same damage that makes a start unsafe. Add an E-row with SQL-damaged documents.

G11–G13. Offered actions that always refuse (`configure_topic` at 50 topics or with no policy; `collect_offline` at the window or observation limit; `assess_*` at the assessment limits).
- Option A: each predicate calls the same count check as its command and hides the action; for "no policy" the screen shows `monitoring.form.noPolicy` ("a trusted operator must store a policy in Python").
- Option B: offer and show the refusal reason.
- Recommend A for the limits (C5.5 rule) and the notice for "no policy" so the S20-A01 empty database does not show a form that cannot save.

## S20-G14 — `assess_controversy` when the model credential or transport is not usable.
- Option A: offer only when route, credential and an enabled transport (or a simulated mode) are present; the screen shows `monitoring.controversy.configurationRequired` otherwise. Option B: also change the owner digest so a blocked claim is retried after configuration changes.
- Recommend A (no owner change, keeps "one claim, one call"); add an E-row: credential absent gives no claim row.

## S20-G15 — Replay of MC5 or MC6 after a threshold, route or method-version change.
- Option A: accept the owner `detection_request_conflict` or `semantic_request_conflict` and change AC5 to "equal replay, unchanged configuration". Option B: look up the saved request by ID before the digest.
- Recommend A; the client keeps its inputs (R12) and the marketer sends a new request.

## S20-G16 — `topic` filter of MR7.
- Option A: the topic of the detection window (volume) or the window (controversy). Option B: either window.
- Recommend A, one rule for both methods; add E-rows for baseline in another topic and baseline equal to detection.

## S20-G17 — Parser rules for GET reads.
- Option A: every query key at most once and only the listed keys (else 400 `invalid_request`, reason null); a bad ID or `method` gives 404 with the `*_not_found` reason of its read (`monitoring_window_not_found`, `recent_x_observation_not_found`, `monitoring_assessment_not_found`); an unknown topic in MR7 gives 404 `monitoring_topic_not_found`.
- Option B: add `invalid_monitoring_*` codes (changes the 49-code list).
- Recommend A, as the S13 task reads do.

## S20-G18 — Proof of effect for `save` and `collect`.
- Option A: MR2 `revisions` and `current` carry `request_id`; MR3 gains an optional exact `window_end` key, or MR2 gains `collected_ends`.
- Option B: `checkSaved` for `save` compares settings and version only, and `collect` has no proof (only `resend` or `discardUncertain`).
- Recommend B for `collect` (an owner `duplicate` makes resend safe) and A for `save` (a `request_id` key), so the table rule of AC14 stays true.

## S20-G19 — Read after a command.
- Option A: each `accepted` or `duplicate` receipt starts one MR2 read of that topic (counts as the revalidation of that key; no timer). Option B: wait for the timer.
- Recommend A, and AC13 states it as the only exception to "no other poll"; F2 and R7 then work from an applied `loaded`.

## S20-G20 — New-topic form collision and key edit in flight.
- Option A: a `monitoring_topic_version_conflict` on the new-topic state offers `openExisting` (go to topic with its settings loaded; draft kept) and no `keepMine`; the key field is read-only while F3 is set.
- Option B: allow `keepMine` as for a saved topic.
- Recommend A; B overwrites another topic with no warning.

## S20-G21 — First-window field in the confirmation.
- Option A: read-only text; Option B: editable, F6 holds the edited value and an `editActivationEnd` event is in the alphabet.
- Recommend A; the suggestion is the only safe value and E109 and E110 then need no field.

## S20-G22 — `confirmed` not a boolean.
- Option A: `invalid_monitoring_request` for any non-boolean; `monitoring_activation_confirmation_required` only for `false`. Option B: both give the confirmation reason.
- Recommend A.

## S20-G23 — Forms on the history views.
- Option A: the forms live only in the topic view; the history views carry a link to the topic's forms and a `topic` filter control; parity P44 to P48 and P65 to P67 name the topic view as the place. Option B: a history-view form with a topic-less state.
- Recommend A; the AC14 state is per topic.

## S20-G24 — Language of producer-written text.
- Option A: each stored English sentence (`coverage.limits`, `method.metric`, `method.uncertainty`) and `result_statement` value becomes a catalog key chosen by a registry (version, kind, count bound); `result_statement` is a structured object (code and data per key), not prose. Option B: show stored English with an "English text" mark.
- Recommend A for fixed vocabulary; B only for `method.*` stored sentences, listed as exceptions with a test.

## S20-G26 — `invalid_recent_x_source_time` in MC4.
- Option A: 503 `recent_x_fixture_unavailable` (the file holds the record; the marketer cannot change it). Option B: keep 400, reason null.
- Recommend A; add the code to the MC4 mapping list.

## S20-G28 — Focus after a re-render or a refusal.
- Option A: focus goes to the polling panel heading when the opener is gone, and for each command result (success or refusal) of MC2 and MC3. Option B: only for success.
- Recommend A, with one row each.

## S20-G29 — Shell URLs for a malformed ID.
- Option A: every path of the seven shell patterns with any one non-slash segment is a 200 shell (the client shows `monitoring.notFound`); extra segments are 404. Option B: only a syntactically valid ID gives 200.
- Recommend A, as S13, S15 and S16 did; then fix E34 into two rows (API and shell).
