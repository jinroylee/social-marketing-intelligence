# S20 review round 1: Validator vote (blind third voter)

role: validator · generation: ea112bf3fd344764a7075502c20e3efa · dispatch_id: S20-r1-validate · model: claude-opus-5-5

Activation: `pwd` = /Users/makinarocks/smi-h2/sources/validator/ea112bf3fd344764a7075502c20e3efa/tree; `git rev-parse HEAD` = 40e2890d482d9de1d14a0fd41e1d7c6aa57c5399 (equals the pinned SHA); `git branch --show-current` = (empty, detached HEAD). The product files equal da3067a4.

Own probes (all outside the tree): Node probe `/private/tmp/claude-501/s/739997903674/scratchpad/val/probe-c1-c2.test.mjs` (real client modules over `tests/client/monitoring-harness.mjs`); database probe `/private/tmp/claude-501/s/739997903674/scratchpad/val/test_val_c4.py` run with `dbtest_lock.sh --managed validator -- env PYTHONPATH=tests PYTHONDONTWRITEBYTECODE=1 uv run --locked pytest -q -s -p no:cacheprovider -p conftest --rootdir <scratch> <scratch>/test_val_c4.py` (8 passed; the probes print and do not assert); Python probe `/private/tmp/claude-501/s/739997903674/scratchpad/val/c12.py` (no database). I did not rerun the full suite.

Summary: REAL 10 (1 MAJOR, 9 MINOR), PRODUCT DECISION 2 (C8, C12), NOT REAL 0.

---

## C1: interval_blocked with the blocking attempt older than the newest 100
**Vote: REAL · MINOR · own_repro=true**

Evidence: `monitoring.mjs:818-821` looks for the blocking attempt only in `data.attempts`. `polling/store.py:215` returns only the newest 100 attempts (`ORDER BY o.window_end DESC LIMIT 100`). The recorded `topicActive` MR2 body was changed to the E20 server state (100 later attempts, `attempt_count` 105, `attempts_truncated` true):
```
inList=true  polling-state panel cost links: ["/costs/f6a2be5d-31cb-444a-be08-c100bdca3cdf"] attempt state rows: 1
inList=false polling-state panel cost links: [] attempt state rows: 0
```
Severity: AC11 says "`interval_blocked` shows the attempt state, the cost link and the steps pause and then activate a later interval". This fails in the state that row E20 asserts the server produces. The input is real: CLI and Python `activate` do not change (S20-Q10), so a later activation at an earlier, unattempted boundary can sit behind 100 newer attempts. It is rare, so MINOR.
Note: this is also a contract gap. AC1 gives MR2 an exact key list with no field for the blocking attempt, and AC13 allows no extra read. A correction that stays inside the contract is not possible.

**CORRECTION INSTRUCTION (C1)**
- Behaviour to reach (binding: AC11, E20): in the E20 state the polling panel shows the `state` field and the `/costs/<operation_id>` link (`monitoring.attempt.costLink`) of the attempt whose `window_end` equals the enabled activation's `next_window_end`. The output is the same whether that attempt is in the newest 100 or not.
- Means (NON-BINDING; needs a coordinator contract amendment of AC1 first): add one MR2 `data` key, for example `blocking_attempt` (the attempt item shape, or null). `RecentPolling.topic_view` (`src/smi_monitoring/polling/store.py:201`) reads it by `(activation_id, window_end = next_window_end)`. `pollingNodes` uses it in place of the search through `data.attempts`. The AC19 recording `tests/client/monitoring-values.mjs` and its Python comparison get the key.
- Failing tests to commit first: (1) `tests/test_s20_polling_owner.py::test_e20_mr2_carries_the_blocking_attempt_beyond_the_newest_hundred`. Input: the E20 setup of `test_e20_the_state_reads_the_attempt_of_the_next_end_and_not_only_the_newest_hundred`. Expected: `attempts` has length 100 and lacks the attempt; the new key equals that attempt (occurrence ID, `state` `uncertain`, `operation_id`). (2) `tests/client/monitoring.test.mjs` "E20: interval_blocked shows the state and the cost link of a blocking attempt older than the newest 100". Input: recorded `topicActive` with 100 later attempts, `attempt_count` 105, `attempts_truncated` true, and the new key. Expected: exactly one `[data-monitoring-value="state"]` and one `/costs/f6a2be5d-…` link in `[data-monitoring-panel="polling-state"]`.
- Scope: no change of `polling_state` derivation, `codes.py`, `attempts` order or limit, or the run_due path (Out of scope).

---

## C2: an accepted new-topic save makes two MR2 reads of the new key
**Vote: REAL · MAJOR · own_repro=true**

Evidence (own Node probe, real modules):
```
new topic: MR2 reads of lip-tint after save = 2 ["POST /monitoring/topics/lip-tint/revisions","GET /monitoring/topics/lip-tint","GET /monitoring/topics/lip-tint", …windows, captures, two MR7…]
saved topic: MR2 reads of cushion after save = 1 ["POST /monitoring/topics/cushion/revisions","GET /monitoring/topics/cushion"]
```
Cause: `receipt()` (`monitoring-form.mjs:236-244`) starts the receipt read (`step.read(target)`). `saved()` (`:229-232`) also pushes the `open` effect. `EFFECTS.open` (`monitoring.mjs:605`) navigates, and `wanted()` (`:500`) opens `monitoring-topic:<key>` again.
Severity: AC14 R13 says "Each `accepted` or `duplicate` starts exactly one MR2 read of that topic". AC13 says the receipt read "is the revalidation of the key `monitoring-topic:<key>` … This read is the only exception". S20-GF2 exempts only `openExisting`. The input is the main documented journey (save a new topic), so it is reachable and common: a wrong result on a reachable input the contract covers, MAJOR. There is no data effect (an extra idempotent GET). If the coordinator extends GF2 to this path, that is a contract change, not a code fix.

**CORRECTION INSTRUCTION (C2)**
- Behaviour to reach (binding: R13, AC13, S20-G19): an `accepted` or `duplicate` receipt of a new-topic save makes exactly one `GET /monitoring/topics/<key>`. The navigation to `/monitoring/topics/<key>` still pushes one history entry (AC14 test "a new topic opens its topic view with one history entry") and opens the other keys of the topic view once each. The receipt read is the revalidation of `monitoring-topic:<key>`; the navigation does not start a second read of that key. R13 still holds for a saved topic (one read), and R14 still gives two reads for `openExisting`.
- Failing test to commit first: `tests/client/monitoring.test.mjs` "R13: an accepted or duplicate new-topic save makes exactly one MR2 read of the new key". Input: path `/monitoring/topics`; type `lip-tint` and `lip tint`; save; the command answers `configured` (and in a second case the duplicate receipt). Expected: `count(m, 'GET /monitoring/topics/lip-tint') === 1` after `settle()`; `m.place.pathname === '/monitoring/topics/lip-tint'`; `history.entries.length === 2`. Add a checker or mutation case in `tests/client/monitoring-form-check.mjs` only if the reducer effect list changes.
- Scope: `monitoring-form.mjs` and/or `monitoring.mjs` only. Do not change GF2/R14 behaviour, the R1 sequence fencing (S20-GF4), or the read counts of other views.

---

## C3: the kept window page (also embedded in the kept alert pages) links "Assess volume" to the formless history view
**Vote: REAL · MINOR · own_repro=true (static)**

Evidence: `src/smi_review/recent_views.py:22` holds `<a href="/monitoring/assessments">Assess volume</a>`. `alert_views.py:27` and `semantic_views.py:31` embed `recent_views.window`. At the base, `/monitoring/assessments` was `alert_views.index` with the volume form (base fixture `tests/fixtures/s20/legacy-*` and base `alert_views.py:18`). At head it is the M1 history view, which "has no form" (AC11, E148). Its `topic-forms` link goes to `/monitoring/topics` with no topic. Parity P106 maps the same link on the retired assessment pages to `monitoring.window.topicLink` ("the volume form is in that topic view"). `docs/local-review.md:646` describes the current link.
Severity: no AC row binds the kept page's link target. The link label now promises an action that its target no longer offers: a behaviour change of a kept page that the spec did not ask for. The input is real (any `GET /monitoring/windows/{id}`, `/monitoring/alerts/{id}`, `/monitoring/semantic-alerts/{id}`), so MINOR. There is a tension with contract line 192 / S20-Q9 ("Their other text does not change"). A change of the `href` only keeps the text unchanged.

**CORRECTION INSTRUCTION (C3)**
- Behaviour to reach (derived from P106 and AC11's "forms … exist only in the topic view"): the "Assess volume" link of `recent_views.window` points to `/monitoring/topics/{e(record["topic_key"])}`. The link text, all other text of the window page and the two kept alert pages stay byte-identical (S20-Q9, S20-Q2). Update `docs/local-review.md:646` to say the window page links to the topic view.
- Failing test to commit first: `tests/test_s20_retirement.py::test_kept_window_page_assess_volume_link_opens_the_topic_view`. Input: a saved window of topic `cushion`; `GET /monitoring/windows/{id}`, and the alert pages of a saved volume and controversy alert. Expected: each body contains `<a href="/monitoring/topics/cushion">Assess volume</a>` and no `href="/monitoring/assessments">Assess volume`.
- Scope: one `href` in `recent_views.window` plus the doc line. NON-BINDING alternative if the coordinator reads Q9 as freezing the target too: keep it and record a known limit until S22.

---

## C4: the DAMAGED sentinel reaches `json.dumps` (MR7/MR8 controversy 503; kept window page TypeError)
**Vote: REAL · MINOR · own_repro=true**

Own database probe (managed validator wrapper):
```
VAL-C4A captured_at infinity [('assessments', 503, 'unavailable'), ('assessments?', 503, 'unavailable'), ('windows', 200, 'ok'), ('captures', 200, 'ok')]
VAL-C4A captured_at -infinity  [same]   VAL-C4A published_at ±infinity [same]   VAL-C4A imported_at ±infinity [same]
VAL-C4B elapsed_seconds type: _Damaged
VAL-C4B repeat('9',5000) EXC TypeError Object of type _Damaged is not JSON serializable
VAL-C4B '1e400' page rendered        (jsonb normalizes 1e400 to a 401-digit integer, inside the digit limit)
8 passed
```
Instance A: one member time is ±infinity → MR8 of the controversy assessment and MR7 `?method=controversy` are 503. MR5 and MR6 of the same rows are 200. Cause: `SemanticAlerts._read` → `context()` copies member times → `fingerprint` → `json.dumps`. `window_readable` (`recent/documents.py:45-54`) checks only the window's own times. Instance B: `read_window` now returns `DAMAGED` for an over-limit integer; `recent_views.window` `json.dumps(...)` raises. At base `_window_json_loads` kept the digit text and the page rendered.
Severity: AC7 / E38 say "each M1 read … is HTTP 200 … no 503 and no exception". The contract defines "a time that the reader cannot convert" as the M1 unreadable value. The Risk flag says "Each other change is behind a new argument or a new method". All values are written with SQL; no file in the tree or documented path produces them. Synthetic only, so MINOR at most.
One root cause for both: a `DAMAGED` value from the tolerant decode is passed to a serializer.

**CORRECTION INSTRUCTION (C4, one class: covers instance A and instance B)**
- Behaviour to reach (binding: AC7, E38, contract "M1 unreadable value", Risk flag):
  1. Semantic owner: `window_readable` (`src/smi_monitoring/recent/documents.py`) returns False when a member's `captured_at`, `published_at` or `imported_at` is `DAMAGED`. `SemanticAlerts._read` then makes no fingerprint (inputs None), does not purge (purge needs a readable window), and MR8/MR7 answer 200. The result is the same as for a damaged window document (compare `tests/test_s20_alert_owners.py::test_e38_a_damaged_window_never_purges_the_judgments`). Check the same path in `SemanticAlerts.history`/`notifications` and in `QuantitativeAlerts._read`.
  2. Existing callers of `RecentMonitoring.read_window` / `read_window_in_transaction` (kept window page, kept alert pages, `promotion/store.py:51` → `_publish` `json.dumps(record)`) receive no `DAMAGED` object where base returned a value. An over-limit integer gives what base gave (its digit text), so the kept page renders. NON-BINDING: for values that base also could not decode (non-finite, too deep, unholdable time), render a fixed text such as "Unknown" on the kept page, not an exception.
- Failing tests to commit first: (a) `tests/test_s20_monitoring_reads.py::test_e38_an_unconvertible_member_time_keeps_the_controversy_reads_200`. Input: the `pair` fixture, `m1.judge(pair[1])`, then SQL `UPDATE recent_x_observations SET <col>='infinity'|'-infinity'` for one member, for each of `captured_at`, `published_at`, `imported_at` (name the producer per S20-GF5). Expected: MR8 and `GET /assessments?method=controversy` are 200, with `assessment_count` 1, and judgments are not purged. (b) `tests/test_s20_recent_owner.py::test_kept_window_page_renders_an_over_limit_integer`. Input: `save_live_window`, then `tamper_sql(recent, id, "repeat('9',5000)")` from `tests/test_s19_r2_fixes.py`, then `recent_views.window(recent.read_window(id, READER))` and `GET /monitoring/windows/{id}`. Expected: no exception, HTTP 200, and `test_s19_r2_fixes` stays green.
- Scope: the tolerant decode stays for M1 reads. No change of `run_due`, the registries or stored values. Keep `retrieval_bound_seconds` None for the over-limit integer.

---

## C5: docs/user-guide.md:880 describes the retired topic and timeline pages
**Vote: REAL · MINOR · own_repro=true**

Evidence: `docs/user-guide.md:880` says "Window, detail and timeline pages … The timeline default is 50 captures, with a bound of 100 for each page. Topic pages show the latest 100 windows. Exact older IDs reopen older windows." At head the topic page is retired (AC18). MR3 and MR4 are one page with `cursor` and `limit` 1–100, default 25 (`monitoring_reads.py:556-570`, `docs/local-review.md:531-532`). Only the Python `timeline()` keeps `limit=50` (`recent/store.py:407`).
Severity: AC17 says "`docs/user-guide.md` … state[s] the installed S20 behavior"; this text misstates it. Doc drift on real text, so MINOR.

**CORRECTION INSTRUCTION (C5)**
- Behaviour to reach (binding: AC17, AC2, AC18): rewrite the paragraph for the M1 screen: the window list and the capture list show one page of 25 by default (limit 1–100); "Next" and "First page" replace the page (AC13); every saved window and capture is reachable through `next_cursor` (AC2). Remove "Topic pages show the latest 100 windows" and the browser "timeline pages". Keep the separate-times sentence.
- Failing test to commit first: `tests/test_s20_docs.py::test_user_guide_states_m1_pages_not_retired_pages`. Input: `docs/user-guide.md`. Expected: no "Topic pages show the latest 100 windows" and no "timeline default is 50"; it contains "25" next to the window/capture list text.
- Scope: docs/user-guide.md only (STE100). `docs/monitoring.md:168` (Python `timeline()`) stays.

---

## C6: AGENTS.md and docs/monitoring.md name read_window_in_transaction as the alert/semantic composition
**Vote: REAL · MINOR · own_repro=true**

Evidence: `git grep -n read_window_in_transaction -- src docs` at head finds only `promotion/store.py:51`, `recent/store.py:390,392`, the prose in `alerts/AGENTS.md:7`, `recent/AGENTS.md:11` and `docs/monitoring.md:151,249`. The alert and semantic owners call `self.recent.snapshot(connection)` (`alerts/store.py:257,344,373,380,390`; `semantic/store.py:72,142,255,284,291`). At base both called `read_window_in_transaction` (`alerts/store.py:189`, `semantic/store.py:63`). `recent/AGENTS.md:17` (S20) calls `snapshot(connection)` "the one public read view for callers that compose … another owner's read", which contradicts line 11 of the same file.
Severity: CLAUDE.md requires interface docs to follow an interface change. REVIEW.md lists "AGENTS.md … that state behaviour the code no longer has". Doc drift on real text, so MINOR. Both AGENTS.md files are among the six S20-Q8 files.

**CORRECTION INSTRUCTION (C6)**
- Behaviour to reach: `src/smi_monitoring/alerts/AGENTS.md:7` names `RecentMonitoring.snapshot(connection)` (the `RecentSnapshot` view, workspace lock held to the caller's commit) as the composition interface. `src/smi_monitoring/recent/AGENTS.md:11` says `read_window_in_transaction` remains for `promotion` and that alert/semantic owners compose `snapshot`. `docs/monitoring.md:249` says the same. Keep the S19 fact words that `tests/test_s19_regression_docs.py::test_r29_module_instructions_name_the_new_interfaces` and `test_r26_r27_r28_r32_r72_r73_…` pin.
- Failing test to commit first: `tests/test_s20_docs.py::test_composition_interface_named_as_snapshot`. Input: the three files. Expected: `alerts/AGENTS.md` contains `snapshot(` and does not name `read_window_in_transaction` as the alert consumption; `docs/monitoring.md` names `snapshot` for the alert and semantic owners.
- Scope: text only. The edits list for sign-off names both AGENTS.md files (S20-Q8). No code change.

---

## C7: smi_runtime/codes.py and smi_runtime/AGENTS.md say the alert owner has no registry
**Vote: REAL · MINOR · own_repro=true**

Evidence: `src/smi_runtime/codes.py:109` says "# QuantitativeAlerts.detect refusal codes (the alert owner has no registry module)." The file keeps its own literals for the six codes. `src/smi_runtime/AGENTS.md:11` names "the alert detect refusals … that have no owner registry". At head `src/smi_monitoring/alerts/codes.py` exports `DETECTION_REQUEST_CONFLICT`, `INVALID_DETECTION_REQUEST`, `INVALID_MONITORING_WINDOW_ID`, `MONITORING_ASSESSMENT_LIMIT`, `MONITORING_ASSESSMENT_NOT_FOUND`, `MONITORING_DETECTION_REQUEST_LIMIT`, `VOLUME_THRESHOLD_UNCONFIGURED` (AC16). The runtime rule is "`STORED_REASONS` takes owner codes from owner-exported constants".
Severity: doc and registry drift that S20 caused (true at base); real text, so MINOR. Routing: `src/smi_runtime/` is not in "Interfaces touched", and its AGENTS.md is a protected file outside the six of S20-Q8. The owner must approve the AGENTS.md edit at sign-off, or the coordinator records it as a follow-up.

**CORRECTION INSTRUCTION (C7)**
- Behaviour to reach (binding: AC16 registry, runtime AGENTS rule): `smi_runtime/codes.py` takes the six detect-refusal constants (and `VOLUME_THRESHOLD_UNCONFIGURED` where it is used) from `smi_monitoring.alerts.codes`. `ALERT_DETECT_REFUSAL_CODES` keeps exactly the same string set. The comment and `src/smi_runtime/AGENTS.md:11` no longer say the alert owner has no registry. NON-BINDING: if an import is unwanted (dependency direction), change only the comment and the AGENTS.md sentence.
- Failing test to commit first: `tests/test_s20_client_display.py` (or a new `tests/test_s20_registries.py`) `::test_runtime_alert_refusals_come_from_the_volume_registry`. Input: `smi_runtime.codes.ALERT_DETECT_REFUSAL_CODES`. Expected: each member `is` (or equals and is imported from) the `smi_monitoring.alerts.codes` constant; the set is unchanged; `tests/test_h3_registry_golden.py` stays green (E158).
- Scope: no string value changes; no STORED_REASONS membership change. The protected AGENTS.md edit needs owner approval (outside S20-Q8).

---

## C8: test module docstrings say "W02 is open" (test_s19_live_volume.py, test_s19_live_semantic.py)
**Vote: PRODUCT DECISION · MINOR · own_repro=true**

Evidence: `tests/test_s19_live_volume.py:3-4` "W02 is open: only trusted test construction selects the live-page version; no product path does." and `tests/test_s19_live_semantic.py:4-5` say W02 is open. This is false at head (S20-Q1, AC9). `git diff --stat cda051a8 da3067a4` shows S20 edited `test_s19_live_volume.py` (listed entries) and `test_s19_r1_proofs.py`. It did not edit `test_s19_live_semantic.py`.
Two readings: (a) S20-Q8 allows edits to existing tests only "exactly as the contract lists them". A module docstring is not a listed entry, so these two files are the same class as the decided known limit (`test_s19_r1_proofs.py`, "not in the approved edit list"). The known limit is then extended to all three files, with no code change. (b) Treat it as doc drift and have the product owner approve three docstring edits at sign-off. The drift is factual. Whether S20 may fix it depends on the owner's edit list, which the constraints settle as (a) unless the owner extends it.

**CORRECTION INSTRUCTION (C8, if accepted under reading b)**
- Behaviour to reach: the module docstrings of `tests/test_s19_live_volume.py`, `tests/test_s19_live_semantic.py` and `tests/test_s19_r1_proofs.py` say W02 is accepted (S20-Q1) and that both compositions select the live-page versions. No assertion changes.
- Test: `tests/test_s20_docs.py::test_no_test_module_says_w02_is_open`. Input: `git grep -n "W02 is open" -- tests`. Expected: no match.
- Scope: docstrings only. The three edits go on the sign-off list as test edits (owner approval, S20-Q8).

---

## C9: docs/user-guide.md:794 says "Open **Recent X**"; the navigation label is "Market monitoring"
**Vote: REAL · MINOR · own_repro=true · PRE-EXISTING**

Evidence: head `docs/user-guide.md:794` says "Open **Recent X**, `/monitoring/topics` …". `nav.monitoring` is 'Market monitoring' (`catalogs.mjs:435`; KO '시장 모니터링'), and it was the same at base. Base line 794 had the same wrong label. S20 rewrote the line and kept it.
Severity: AC17 says user-guide "state[s] the installed S20 behavior", and S20 edited this line. The doc names a UI label that does not exist. Real text, so MINOR. PRE-EXISTING in origin, but carried into an S20-edited line.

**CORRECTION INSTRUCTION (C9)**
- Behaviour to reach: line 794 says "Open **Market monitoring**" (the EN `nav.monitoring` text), then the two URLs.
- Failing test to commit first: `tests/test_s20_docs.py::test_user_guide_names_the_navigation_label`. Input: `docs/user-guide.md` and `catalogs.mjs` `nav.monitoring` EN. Expected: the guide contains `**Market monitoring**` and not `Open **Recent X**`.
- Scope: one line.

---

## C10: docs/local-review.md:588 omits the MC4 fixture-code mapping
**Vote: REAL · MINOR · own_repro=true**

Evidence: `docs/local-review.md:588` says "Another owner code that ends in `not_found` is 404 with reason null, and another code that starts with `invalid_` is 400 with reason null." `monitoring_reads.py:106-110` `_FIXTURE_CODES` (`invalid_recent_x_fixture`, `invalid_recent_x_coverage`, `invalid_recent_x_record`, `invalid_recent_x_capture_id`, `invalid_recent_x_native_id`, `invalid_recent_x_text`, `invalid_recent_x_metrics`, `invalid_recent_x_source_time`, `recent_x_route_unavailable`, `recent_x_file_limit`, `recent_x_file_record_limit`) and `collect()` (`:930-938`) map these to 503 `recent_x_fixture_unavailable`. The MC4 bullet (`:570`) does not say this either.
Severity: the contract §M1 reasons says "MC4 maps `recent_x_route_unavailable`, `invalid_recent_x_source_time` (S20-G26) and each code that the offline file read raises to `recent_x_fixture_unavailable`. Then …". The doc gives a developer 400 null for an invalid fixture file, but the code answers 503. Doc drift on real text, so MINOR.

**CORRECTION INSTRUCTION (C10)**
- Behaviour to reach: before line 588's fallback sentence, add the contract order: "The listed codes map first. MC4 maps `recent_x_route_unavailable`, `invalid_recent_x_source_time` and each code that the offline file read raises to 503 `recent_x_fixture_unavailable`. Then …".
- Failing test to commit first: `tests/test_s20_docs.py::test_local_review_states_the_mc4_fixture_mapping`. Input: the M1 reasons section of `docs/local-review.md`. Expected: it names `invalid_recent_x_source_time` and the MC4 mapping to `recent_x_fixture_unavailable` before the `invalid_` fallback.
- Scope: docs/local-review.md only. No code change (E66, E152 already pass).

---

## C11: docs/local-review.md:537 says each list with a limit gives its count; MR4 has none
**Vote: REAL · MINOR · own_repro=true**

Evidence: `docs/local-review.md:537` says "Each list with a limit gives its count, and MR3, MR4, MR5 and MR7 give `next_cursor`". MR4 (`monitoring_reads.py:814-823`) returns only `{'topic_key','captures','next_cursor'}`; AC2 says MR4 `data` is exactly `topic_key`, `captures`, `next_cursor`, and line 532 lists `limit` (1–100) for MR4.
Severity: doc text misstates the MR4 shape that AC2 fixes; real text, so MINOR.

**CORRECTION INSTRUCTION (C11)**
- Behaviour to reach: the sentence names the counts that exist (MR3 `window_count`, MR5 `member_count`, MR7 `assessment_count`, plus the MR1/MR2 counts) and states that MR4 has no count. The `next_cursor` clause stays.
- Failing test to commit first: `tests/test_s20_docs.py::test_local_review_does_not_claim_a_count_for_mr4`. Input: `docs/local-review.md`. Expected: no "Each list with a limit gives its count"; the count sentence names the counts above.
- Scope: docs only; MR4 shape unchanged (AC2).

---

## C12: invalid_recent_x_policy is in M1_REASONS but no M1 route can emit it
**Vote: PRODUCT DECISION · MINOR · own_repro=true**

Own probe (`c12.py`, real modules, no database):
```
source_policy_id type in parser: str
5 parser -> ('ApiFault', 'invalid_request', {'code': 'invalid_request', 'status': 400, 'retry_kind': 'new-human-request', 'detail': {'reason': 'invalid_monitoring_topic'}}) | owner settings_refusal -> invalid_recent_x_policy
(None, ['x'], {'a': 1}, True: same)
in M1_REASONS: True 54
```
`git grep` finds the owner emitters only at `recent/store.py:42` (`settings_refusal`, which M1 never reaches with a non-string after the parser) and `:79-81` (`set_policy`, not an M1 route). Stored non-string settings give `monitoring_state_unreadable`.
Two readings: the contract contradicts itself. M1 request error step 4 says "a value of the wrong JSON type is `invalid_monitoring_request` (MC1: `invalid_monitoring_topic`)". The code follows that binding sentence, so `invalid_recent_x_policy` cannot reach an M1 reply. Yet §M1 reasons lists it among the 54, and E55 requires "one emitter" for each code. (a) Drop the code from `M1_REASONS` (53 codes; contract list, E55 count, catalog key and `tests/test_s20_client_display.py` change). (b) Let the MC1 parser pass any JSON type for `source_policy_id` to the owner, which contradicts step 4 for that key. The code is right under step 4, so this is a contract decision, not a code defect. If the coordinator treats it as REAL, it is MINOR (registry drift, no wrong reply).

**CORRECTION INSTRUCTION (C12, after the coordinator picks a reading)**
- (a) Change the contract §M1 reasons to 53 codes and remove `recent_codes.INVALID_RECENT_X_POLICY` from `INVALID_REASONS` (`monitoring_reads.py:72`) and the client map. Keep `monitoring.reason.invalid_recent_x_policy` only if another view uses it (`monitoring.storedReason.*` stays). (b) Exempt `source_policy_id` from the MC1 type check and amend step 4.
- Failing test to commit first: `tests/test_s20_monitoring_commands.py::test_e55_each_m1_reason_has_an_emitter_path`. Input: for each code of `M1_REASONS`, the documented request that produces it (for this code: MC1 with `source_policy_id` 5). Expected under (a): `invalid_recent_x_policy` not in `M1_REASONS` and MC1 gives 400 `invalid_monitoring_topic`. Under (b): MC1 gives 400 `invalid_recent_x_policy` and writes no row.
- Scope: no change of the recent registry (S20-Q-gapmerge (5); `tests/test_h3_registry_golden.py`).

---

## Class notes
- C4 instances A and B share one root cause (a tolerant-decode `DAMAGED` value passed to a serializer). One instruction covers both.
- C5, C9, C10, C11 are separate doc lines with separate causes. C6 and C7 are interface/registry doc drift in different owners.
- C8 and C12 depend on contract or owner scope (S20-Q8 edit list; the contract's self-contradiction between step 4 and E55).

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"validator","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C12","voter":"validator","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
```
