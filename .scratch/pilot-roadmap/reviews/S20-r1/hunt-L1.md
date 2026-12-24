# S20 review round 1 — hunter L1 (spec intent)

Review head da3067a4 (code range cda051a8..da3067a4). Probes are under
`/Users/makinarocks/smi-h2/outputs/review/5d816a1ee8cb47b699b50f531debb01c/dispatches/S20-r1-review/probes-L1/`.
No database probe was run. Each probe ran with `node --test <file>` from the review worktree (the real client modules, the shared
harness `tests/client/monitoring-harness.mjs` and the recorded real bodies of `tests/client/monitoring-values.mjs`).

Findings: 0 BLOCKER, 0 MAJOR, 3 MINOR.

---

## S20-RK-L1-1 — a blocked interval whose attempt is older than the newest 100 attempts shows no attempt state and no cost link

- Class: spec-intent / test-gap (C2.8 capped list against a screen rule)
- Severity: MINOR. The input is rare but reachable. Contract row E20 names it, and MC2 can produce it (an activation at an earlier free
  boundary while more than 100 attempts at later ends exist).
- Input: REAL in shape. The probe body is the recorded real `topicActive` MR2 body, changed to the server values that contract row E20
  asserts: `attempts` holds 100 rows without the attempt of `next_window_end`, `attempt_count` 105, `attempts_truncated` true,
  `polling_state` `interval_blocked`. `tests/test_s20_polling_owner.py::test_e20_the_state_reads_the_attempt_of_the_next_end_and_not_only_the_newest_hundred`
  makes this server state.
- Location: `src/smi_review/static/client/monitoring.mjs:818-821` (`pollingNodes` looks for the blocking attempt only in `data.attempts`);
  the root cause is `src/smi_monitoring/polling/store.py` `topic_view`: the attempts are `ORDER BY o.window_end DESC LIMIT 100`, and MR2
  has no other field for the attempt that blocks the interval.
- Expected: AC11: "`interval_blocked` shows the attempt state, the cost link and the steps pause and then activate a later interval."
  E20 makes this state reachable (an `uncertain` attempt of `next_window_end` older than the newest 100). S20 §Failure and recovery:
  "Unknown poll response stays waiting with liability": the cost link is how the liability is shown.
- Actual: in the E20 state the screen shows the `interval_blocked` state and its steps, but no attempt state and no `/costs/<operation_id>`
  link of the blocking attempt anywhere on the page. When the attempt is in the newest 100, both show.
- Reproduction: `probes-L1/p2-blocked-attempt.test.mjs`

  ```
  $ node --test .../probes-L1/p2-blocked-attempt.test.mjs
  in-list=true polling_state shown: true cost links: ["/costs/f6a2be5d-31cb-444a-be08-c100bdca3cdf","/costs/f6a2be5d-31cb-444a-be08-c100bdca3cdf","/costs/b5b22128-7344-45aa-ad35-293c344b3402","/costs/f74802e9-be2a-4b1b-a0f1-55b183042570"]
    blocked-attempt state row in polling panel: 7
  in-list=false polling_state shown: true cost links: ["/costs/b5b22128-7344-45aa-ad35-293c344b3402","/costs/f74802e9-be2a-4b1b-a0f1-55b183042570"]
    blocked-attempt state row in polling panel: 5
  ```

  `f6a2be5d-…` is the operation of the uncertain attempt that blocks the interval. In the E20 state its cost link and its state row are
  missing.
- Instances: only this one. E20 tests only the server values (list length, count, flag, state). No screen test covers the truncated case.
  This is possibly a contract gap (AC1 gives MR2 no separate field for the blocking attempt). If so, the lead can route it as a question.

---

## S20-RK-L1-2 — a new-topic save that is accepted makes two MR2 reads of the new key, not exactly one (R13)

- Class: spec-intent (AC13 / AC14 R13, S20-G19)
- Severity: MINOR. The extra read changes no displayed value. It is a difference from a counted rule on the main new-topic path.
- Input: REAL (the documented new-topic journey: type a key and a query in the topics view, then save; the answer is `configured`).
- Location: `src/smi_review/static/client/monitoring-form.mjs:236-244` (`receipt` starts the receipt read of the key) together with
  `saved()` lines 229-232 (the `open` effect). `monitoring.mjs` performs the `open` with a navigation, and `wanted()` opens the
  freshness key `monitoring-topic:<key>`, which reads MR2 again.
- Expected: AC14 R13: "Each `accepted` or `duplicate` starts exactly one MR2 read of that topic." AC13: the receipt read "is the
  revalidation of the key `monitoring-topic:<key>`. … This read is the only exception." The only case where the contract permits two
  MR2 reads after one action is `openExisting` (S20-GF2, R14), and that needed a separate coordinator decision. The new-topic save has no
  such decision.
- Actual: after a new-topic save is accepted, the screen sends two `GET /monitoring/topics/<key>` reads (the receipt read, then the
  navigation read). A save of a saved topic sends one.
- Reproduction: `probes-L1/p1-newtopic-reads.test.mjs`

  ```
  $ node --test .../probes-L1/p1-newtopic-reads.test.mjs
  calls after save: ["POST /monitoring/topics/lip-tint/revisions","GET /monitoring/topics/lip-tint","GET /monitoring/topics/lip-tint","GET /monitoring/topics/lip-tint/windows","GET /monitoring/topics/lip-tint/captures","GET /monitoring/assessments?method=volume&topic=lip-tint","GET /monitoring/assessments?method=controversy&topic=lip-tint"]
  calls after save (saved topic):    ["POST /monitoring/topics/cushion/revisions","GET /monitoring/topics/cushion"]
  ```
- Test gap: `tests/client/monitoring.test.mjs` "AC14: a new topic opens its topic view with one history entry" counts history entries
  only. It does not count MR2 reads. The checker sees only the reducer effects (one `read`), not the navigation read of the screen.
- Instances: the `accepted` and `duplicate` receipts of a new-topic `save` (the same `receipt` path).

---

## S20-RK-L1-3 — the kept window page (and the window that a kept volume alert page embeds) has an "Assess volume" link to a history view that has no form

- Class: behaviour-change / spec-intent (AC18 retirement, P106, S20-G23; "a retirement must not drop a recovery step")
- Severity: MINOR. The link still opens a page, but the action that its text names is not on that page.
- Input: REAL (`GET /monitoring/windows/{id}` and `GET /monitoring/alerts/{id}` for any saved window or alert).
- Location: `src/smi_review/recent_views.py:22` (`window()`, unchanged from the base at line 79):
  `<a href="/monitoring/assessments">Assess volume</a>`. `alert_views.detail` and `semantic_views.detail` embed this `window()` output.
- Expected: at the base, `GET /monitoring/assessments` served the volume assessment form to the operator (base `alert_views.index`), so
  the link led to the action. S20-G23 and AC11 move every assessment form to the topic view: "Each history view has no form" (E148). The
  parity map gives the same link of the embedded window the M1 place `monitoring.window.topicLink` to `/monitoring/topics/{key}` (P106:
  "the link `monitoring.window.topicLink`; the volume form is in that topic view"). So the contract intends this link to go to the topic
  view of the window's topic. The page knows that key (`record["topic_key"]`; it uses the key in its "← Topic" link).
- Actual: the kept pages still send "Assess volume" to `/monitoring/assessments`. That is now the M1 history view with no MC5 form
  (`tests/client/monitoring.test.mjs` E148 asserts `[data-monitoring-form]` count 0 there). The history view links to the topic forms
  only through `monitoring.assessments.topicForms`. With no `topic` query key, that link is `/monitoring/topics`, so the marketer must also
  find the topic again in the topic list.
- Reproduction (static, at the review head):

  ```
  $ grep -n 'Assess volume' src/smi_review/recent_views.py
  22:    content = f'<p><a href="/monitoring/topics/{e(record["topic_key"])}">← Topic</a></p><h1>Recent X collection window</h1><p>Window ID: {e(record["window_id"])} · <a href="/monitoring/assessments">Assess volume</a></p>...
  $ git show cda051a8:src/smi_review/alert_views.py | grep -n 'action="/monitoring/assessments"\|Assess volume</button>' | cut -c1-160
  18:        content += f'<form method="post" action="/monitoring/assessments">{hidden("csrf", csrf)}{hidden("request_id", value(submitted, "request_id", str(uuid
  20:        content += f'<label>Baseline window ID (empty records missing baseline)<input name="baseline_window_id" value="{e(value(submitted, "baseline_window_i
  ```
  E148 (`tests/client/monitoring.test.mjs:573-588`) shows that `/monitoring/assessments` holds no form and that its `topic-forms` link is
  `/monitoring/topics`.
- Instances: `recent_views.window` (one link). It renders on `/monitoring/windows/{id}`, and also inside `/monitoring/alerts/{id}` and
  `/monitoring/semantic-alerts/{id}`, which embed the window.

---

## Probes that found nothing (for the lead)

- MC1 digest (`recent/store.py` `configure`): `expected_version` is in the digest, so a replay with another `expected_head` is
  `monitoring_topic_request_conflict` (AC4 "another body").
- Activation blockers against MC2 (`polling/store.py` `_blockers` and `_activation_refusals`): the same capacity rule and new-record
  count, the same live validator at `_due(now, end)`, and the same order. The 7-day rule at `now` against the rule at `due` cannot differ
  for an end at or before `now - 30 s`. The stalled codes are the seven of the definition, and LIVE_X_INDEXING_DELAY cannot occur at `due`.
- Action predicates (`snapshot.accepts_*`, `alerts/semantic accepts_assessment`, `_topic_actions`): they match the AC1 action rules and
  the gapmerge points (collect hides at 20,000 observations, `configure_topic` needs a stored policy and fewer than 50 topics).
- Reducer `monitoring-form.mjs` against the AC14 table (F1–F8 end events, R2/R5/R7/R14, the F6 close on another version or without
  `activate_topic`, the MC3 duplicate text with the version and the start of the named activation): no difference found.
- Enablement commit adf55e63 and its parent 54e3a881: the parent compositions omit the argument; the commit changes the two compositions,
  the two constants, the AC17 and E50 files, the listed version, hash and status tests, and adds `tests/test_s20_enablement.py` (S20-GF3).
- Kept English alert page: "at least" before the detection count, the increase and the ratio for `lower_bound` (`alert_views.py:15-17`).
  The semantic alert page shows no count, so S20-Q9 has nothing more to cover there.
- Window and sample texts (AC10): `monitoring.window.retrievedNotLater`, `monitoring.sampleClass.complete_sample` ("not complete market
  coverage"), `countDisplay` with the bound for the increase, the ratio and the position counts.
- Client test runs: `node --test tests/client/monitoring.test.mjs tests/client/monitoring-display.test.mjs tests/client/monitoring-parity.test.mjs`
  gave 54 pass, 0 fail.
