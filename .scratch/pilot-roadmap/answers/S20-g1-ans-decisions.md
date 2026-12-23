# S20-g1 decisions (Answerer)

## S20-G3
DECISION: A, with `stalled` for every runtime case
RULE: MC2 and `activation_blockers` run the run-time validator (`activation=False`) at `suggested_first_window_end` and refuse what it refuses, and an enabled activation that `run_due` can never advance (`next_window_end` older than 7 days, 1,000 attempts, window or observation limit) shows `polling_state` `stalled` with an EN and KO reason text for its case.
WHY: The screen must show true health; a stuck topic that reads `active` misleads the marketer.

## S20-G4
DECISION: A
RULE: An `expected_head` outside 1–2,147,483,647, 0 included, gives `invalid_monitoring_head` on every command that carries `expected_head`, with one new catalog text and no new emitter.
WHY: One clear refusal is better than a 400 with no reason.

## S20-G5
DECISION: A
RULE: MC4 checks for an existing window before the window-end rules, and an existing window gives the owner `duplicate`, also after a cadence edit.
WHY: The window exists, so `duplicate` is the true answer and a resend stays safe.

## S20-G6
DECISION: A
RULE: MC4 keeps the owner order (route, policy, file read, save-time limit) and the contract text states that order.
WHY: The limit depends on the file content, so a pre-check cannot decide it.

## S20-G7
DECISION: B
RULE: For M1 request IDs (`m1:configure:` prefix with the key) the MC1 digest includes the topic key, so the same request ID on another key gives `monitoring_topic_request_conflict`, and stored digests of other request IDs do not change.
WHY: One request ID must mean one request; a silent new revision on another key breaks idempotency.

## S20-G8
DECISION: A
RULE: The contract gives a table of the eight receipt keys for each command and status, and each cell has one assertion.
WHY: Receipts are user-visible results and must not depend on the implementer's choice.

## S20-G9
DECISION: A
RULE: MC3 `duplicate` shows `monitoring.pause.alreadyPaused` for the named activation, the live region says that this activation is already paused, and the next read shows the true state.
WHY: The text must not suggest that the topic stopped when another activation is still enabled.

## S20-G10
DECISION: A
RULE: MC3 writes `enabled=false` with no read of the settings or the policy whenever the activation row exists.
WHY: A stop control must work on the same damage that makes a start unsafe.

## S20-G11–G13
DECISION: A
RULE: Each offered-action predicate calls the same count check as its command and hides an action that always refuses, and with no policy the screen shows `monitoring.form.noPolicy` in place of the topic form.
WHY: The user never gets a form that cannot save, and the empty database explains what to do.

## S20-G14
DECISION: A
RULE: `assess_controversy` is offered only when the route, the credential and an enabled transport (or a simulated mode) are present, else the screen shows `monitoring.controversy.configurationRequired`, and an absent credential makes no claim row.
WHY: No owner change, and "one claim, one call" stays true.

## S20-G15
DECISION: A
RULE: A replay of MC5 or MC6 after a threshold, route or method-version change gets the owner request conflict, and AC5 reads "equal replay, unchanged configuration".
WHY: The client keeps the inputs, so the marketer can send a new request at once.

## S20-G16
DECISION: A
RULE: The MR7 `topic` filter matches the topic of the detection window for volume and of the window for controversy.
WHY: One rule for both methods is easy to explain and to test.

## S20-G17
DECISION: A
RULE: GET reads accept only the listed query keys, each at most once (else 400 `invalid_request`, reason null), a bad ID or `method` gives 404 with the `*_not_found` reason of its read, and an unknown MR7 topic gives 404 `monitoring_topic_not_found`.
WHY: Same as the S13 reads, and the code list does not grow.

## S20-G18
DECISION: A for `save`, B for `collect`
RULE: MR2 `revisions` and `current` carry `request_id` as the proof for `save`, and `collect` has no proof read and offers only `resend` or `discardUncertain`.
WHY: An owner `duplicate` makes a collect resend safe, and AC14 stays true.

## S20-G19
DECISION: A
RULE: Each `accepted` or `duplicate` receipt starts one MR2 read of that topic as the revalidation of that key, and this is the only exception to "no other poll".
WHY: The user sees the effect at once with no timer.

## S20-G20
DECISION: A
RULE: A `monitoring_topic_version_conflict` on the new-topic state offers `openExisting` (topic settings loaded, draft kept) and no `keepMine`, and the key field is read-only while F3 is set.
WHY: `keepMine` would overwrite another topic with no warning.

## S20-G21
DECISION: A
RULE: The first-window value in the confirmation is read-only text.
WHY: The suggestion is the only safe value.

## S20-G22
DECISION: A
RULE: A non-boolean `confirmed` gives `invalid_monitoring_request`, and only `false` gives `monitoring_activation_confirmation_required`.
WHY: A malformed request is not a refusal to confirm.

## S20-G23
DECISION: A
RULE: The forms are only in the topic view, the history views give a link to the topic forms and a `topic` filter control, and parity P44 to P48 and P65 to P67 name the topic view.
WHY: The form state is per topic.

## S20-G24
DECISION: A for every producer-written text, `method.*` included
RULE: Each stored producer sentence (`coverage.limits`, `method.metric`, `method.uncertainty`) and each `result_statement` (a structured code and data per key) shows through a catalog key that a registry selects by version, kind and count bound, and a stored value with no registry entry shows unreadable.
WHY: The settled rule requires EN and KO catalog text for every producer value; an English-only exception breaks it.

## S20-G26
DECISION: A
RULE: MC4 maps `invalid_recent_x_source_time` to 503 `recent_x_fixture_unavailable`, and the MC4 mapping list includes it.
WHY: The fault is in the source file, which the marketer cannot change.

## S20-G28
DECISION: A
RULE: Focus goes to the polling panel heading when the opener is gone and after each MC2 or MC3 result, success or refusal.
WHY: A keyboard user never loses focus after a refusal.

## S20-G29
DECISION: A
RULE: Each path of the seven shell patterns with any one non-slash segment gives a 200 shell that shows `monitoring.notFound` for a bad ID, and extra segments give 404.
WHY: Same as S13, S15 and S16.
