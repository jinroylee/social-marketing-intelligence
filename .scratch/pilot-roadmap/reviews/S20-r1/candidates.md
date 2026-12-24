# S20 review round 1 — candidates (review lead merge)

Review head 40e2890d (code range cda051a8..da3067a4). Hunt files: hunt-L1.md (3), hunt-L2.md (1), hunt-L3.md (7), hunt-L4.md (5) = 16 findings, merged into 12 candidates.
Merges: C3 = L1-3 + L3-5 + L4-2; C4 = L2-1 + L3-1 (same class: the DAMAGED sentinel reaches json.dumps); C5 = L3-2 + L4-1.
Decided-list check: none of the 12 is on S20-decided.md. C8 overlaps the known limit (test_s19_r1_proofs.py) and is kept on new evidence (two other files, one edited by S20). C2 is not covered by S20-GF2 (that exemption names only openExisting).
Baseline checks: `git show cda051a85a061f876919d46fe15d09f1b7a24448:<path>` and `git grep ... cda051a8` for each cited path.
Count by tag: PRE-EXISTING 1 (C9); new 11. Proposed severity: 0 BLOCKER, 0 MAJOR, 12 MINOR. Input: 11 REAL, 1 SYNTHETIC (C4).
No votes in this file.

---

# Candidate C1 — interval_blocked: blocking attempt older than the newest 100 attempts shows no attempt state and no cost link
- Lens: L1 (S20-RK-L1-1). Tag: spec-intent / test-gap.
- file:line: src/smi_review/static/client/monitoring.mjs:818-821 (`pollingNodes` looks for the blocking attempt only in `data.attempts`); src/smi_monitoring/polling/store.py `topic_view` (~line 215: attempts `ORDER BY o.window_end DESC LIMIT 100`; MR2 has no other field for the blocking attempt).
- Expected: AC11: "`interval_blocked` shows the attempt state, the cost link and the steps pause and then activate a later interval." Contract row E20 makes the state reachable (an `uncertain` attempt of `next_window_end` older than the newest 100). S20 spec §Failure and recovery: "Unknown poll response stays waiting with liability".
- Actual: in the E20 state the screen shows `interval_blocked` and its steps, but no attempt state and no `/costs/<operation_id>` link of the blocking attempt. When the attempt is in the newest 100, both show.
- Input: REAL in shape (the recorded real `topicActive` MR2 body from tests/client/monitoring-values.mjs, changed to the server values that E20 asserts: 100 attempts without the attempt of `next_window_end`, `attempt_count` 105, `attempts_truncated` true, `polling_state` `interval_blocked`; `tests/test_s20_polling_owner.py::test_e20_the_state_reads_the_attempt_of_the_next_end_and_not_only_the_newest_hundred` makes this server state).
- Reproduction (hunter): OUT/probes-L1/p2-blocked-attempt.test.mjs
```
$ node --test .../probes-L1/p2-blocked-attempt.test.mjs
in-list=true polling_state shown: true cost links: ["/costs/f6a2be5d-31cb-444a-be08-c100bdca3cdf","/costs/f6a2be5d-31cb-444a-be08-c100bdca3cdf","/costs/b5b22128-7344-45aa-ad35-293c344b3402","/costs/f74802e9-be2a-4b1b-a0f1-55b183042570"]
  blocked-attempt state row in polling panel: 7
in-list=false polling_state shown: true cost links: ["/costs/b5b22128-7344-45aa-ad35-293c344b3402","/costs/f74802e9-be2a-4b1b-a0f1-55b183042570"]
  blocked-attempt state row in polling panel: 5
```
- Instances: this one. No screen test covers the truncated case. The hunter notes it may be a contract gap (AC1 gives MR2 no separate field for the blocking attempt).
- Proposed severity: MINOR. Input: REAL (shape from E20). PRE-EXISTING: no (MR2 topic_view and the M1 screen are new in the range; base polling/store.py had LIMIT 100 only in the old read).

---

# Candidate C2 — an accepted new-topic save makes two MR2 reads of the new key, not exactly one (R13)
- Lens: L1 (S20-RK-L1-2). Tag: spec-intent.
- file:line: src/smi_review/static/client/monitoring-form.mjs:236-244 (`receipt` starts the receipt read) with `saved()` lines 229-232 (the `open` effect); monitoring.mjs performs `open` with a navigation, and `wanted()` opens freshness key `monitoring-topic:<key>`, which reads MR2 again.
- Expected: AC14 R13: "Each `accepted` or `duplicate` starts exactly one MR2 read of that topic." AC13: the receipt read "is the revalidation of the key `monitoring-topic:<key>`. … This read is the only exception." The only two-read exemption is `openExisting` (S20-GF2, R14).
- Actual: after a new-topic save is accepted, the screen sends two `GET /monitoring/topics/<key>`; a save of a saved topic sends one.
- Input: REAL (documented journey: type a key and query in the topics view, save; the answer is `configured`).
- Reproduction (hunter): OUT/probes-L1/p1-newtopic-reads.test.mjs
```
$ node --test .../probes-L1/p1-newtopic-reads.test.mjs
calls after save: ["POST /monitoring/topics/lip-tint/revisions","GET /monitoring/topics/lip-tint","GET /monitoring/topics/lip-tint","GET /monitoring/topics/lip-tint/windows","GET /monitoring/topics/lip-tint/captures","GET /monitoring/assessments?method=volume&topic=lip-tint","GET /monitoring/assessments?method=controversy&topic=lip-tint"]
calls after save (saved topic):    ["POST /monitoring/topics/cushion/revisions","GET /monitoring/topics/cushion"]
```
- Test gap: tests/client/monitoring.test.mjs "AC14: a new topic opens its topic view with one history entry" counts history entries only, not MR2 reads.
- Instances: `accepted` and `duplicate` receipts of a new-topic save (same `receipt` path).
- Proposed severity: MINOR. Input: REAL. PRE-EXISTING: no (monitoring-form.mjs and monitoring.mjs are new in the range).

---

# Candidate C3 — the kept window page (and the window embedded in the kept alert pages) still links "Assess volume" to /monitoring/assessments, now a history view with no form
- Lenses: L1 (S20-RK-L1-3), L3 (S20-RK-L3-5), L4 (S20-RK-L4-2). Tag: behaviour-change / spec-intent / stale user-visible copy.
- file:line: src/smi_review/recent_views.py:22 (`window()`): `<a href="/monitoring/assessments">Assess volume</a>`; embedded by src/smi_review/alert_views.py:27 and src/smi_review/semantic_views.py:31. src/smi_review/app.py now routes `/monitoring/assessments` to the M1 shell.
- Expected: S20-G23 and AC11: assessment forms exist only in the topic view; "Each history view has no form" (E148). Parity row P106 maps the embedded window's "Assess volume" link to `monitoring.window.topicLink` (`/monitoring/topics/{key}`), "the volume form is in that topic view". At the base the link opened `alert_views.index`, which held the volume assessment form. The page knows the topic key (`record["topic_key"]`, used by its "← Topic" link). Lesson: "a retirement must not drop a recovery step".
- Actual: the link leads to the M1 volume history view with no MC5 form; reaching a form needs the `topic-forms` link (which is `/monitoring/topics` without a topic query) and then finding the topic again.
- Input: REAL (`GET /monitoring/windows/{id}`, `/monitoring/alerts/{id}`, `/monitoring/semantic-alerts/{id}` for any saved window/alert).
- Reproduction (hunters, static at head):
```
$ grep -n 'Assess volume' src/smi_review/recent_views.py
22:    content = f'<p><a href="/monitoring/topics/{e(record["topic_key"])}">← Topic</a></p><h1>Recent X collection window</h1><p>Window ID: {e(record["window_id"])} · <a href="/monitoring/assessments">Assess volume</a></p>...
$ git show cda051a8:src/smi_review/alert_views.py | grep -n 'action="/monitoring/assessments"\|Assess volume</button>' | cut -c1-160
18:        content += f'<form method="post" action="/monitoring/assessments">{hidden("csrf", csrf)}{hidden("request_id", value(submitted, "request_id", str(uuid
20:        content += f'<label>Baseline window ID (empty records missing baseline)<input name="baseline_window_id" value="{e(value(submitted, "baseline_window_i
```
  E148 (tests/client/monitoring.test.mjs:573-588) asserts `/monitoring/assessments` holds no form and its `topic-forms` link is `/monitoring/topics`.
- Note from L4: S20-Q9 says the other text of the kept alert pages "does not change"; a fix in `recent_views.window` also changes the two alert pages (possible spec tension); the standalone window page is not under Q9. docs/local-review.md:646 says the window page links to `/monitoring/assessments`.
- Instances: one link in `recent_views.window`, rendered on three kept pages.
- Proposed severity: MINOR. Input: REAL. PRE-EXISTING: no. The link text existed at base (base recent_views.py:79), but at base its target served the volume form; S20 changed the target to a formless history view.

---

# Candidate C4 — the DAMAGED sentinel of the marked cursor reaches json.dumps: TypeError becomes 503 on MR7/MR8 controversy, and an exception on the kept window page
- Lenses: L2 (S20-RK-L2-1), L3 (S20-RK-L3-1). Tag: hostile-input / behaviour-change.
- Input: SYNTHETIC (values written with SQL; no file in the tree and no documented caller produces them).
- Instance A (L2, M1 reads): src/smi_monitoring/semantic/store.py:222-223 (`_read` calls `fingerprint(context(recorded))`); src/smi_monitoring/semantic/method.py:48-53 (`context` copies each member's `captured_at`, `published_at`, `imported_at` into JSON); src/smi_monitoring/recent/documents.py:45-54 (`window_readable` checks the window's own times and member bodies, not member times).
  - Expected: contract definition "M1 unreadable value: … a time that the reader cannot convert" → `{state:"unreadable", code:"monitoring_value_unreadable"}`; E38/AC7: each M1 read is HTTP 200, "no 503 and no exception".
  - Actual: member time = `infinity`/`-infinity` → MR8 `GET /api/v1/monitoring/assessments/controversy/{id}` answers 503 `unavailable` (reason null); MR7 `?method=controversy` answers 503 for the whole page. MR5/MR6 and volume reads of the same rows answer 200.
  - Reproduction: OUT/probes-L2/test_l2_db_probe.py::test_l2_infinite_times and ::test_l2_trace_infinite_capture_time, via `dbtest_lock.sh --managed review -- uv run --locked pytest -q -s -p no:cacheprovider -c OUT/probes-L2/pytest.ini --rootdir OUT/probes-L2 OUT/probes-L2/test_l2_db_probe.py::test_l2_trace_infinite_capture_time` (runs review-20261224123621-63282, review-20261224123700-64157):
```
PROBE-FAIL recent_x_observations captured_at infinity [('/assessments?method=controversy', 503, {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}), ('/assessments/controversy/f41dd2c8-…', 503, {… 'reason': None}
PROBE-FAIL recent_x_observations published_at infinity [same two 503s]
PROBE-FAIL recent_x_observations imported_at infinity [same two 503s]
(the same three with -infinity)
PROBE-HTTP captured_at 503 {"code": "unavailable", "phase": "request", "retry_kind": "same-read", "next_action": "retry-read", "reason": null}
PROBE-WINDOW captured_at 200 200
PROBE-TRACE captured_at … TypeError: Object of type _Damaged is not JSON serializable
when serializing dict item 'captured_at'
when serializing list item 0
when serializing dict item 'observations'
```
- Instance B (L3, kept page regression): src/smi_monitoring/recent/store.py:375 (`read_window_in_transaction` now returns `self.snapshot(connection).window(...)`) with src/smi_monitoring/recent/snapshot.py:53 (`marked_cursor`); consumer src/smi_review/recent_views.py:22 (`json.dumps({... 'acquisition': ..., 'imported_at': ...})`), served at `GET /monitoring/windows/{id}` (app.py:238).
  - Expected: S20-Q2 keeps the window page unchanged until S22; contract Risk flags "Each other change is behind a new argument or a new method." Base (`git show cda051a8:src/smi_monitoring/recent/store.py`, `_window_json_loads`, S19 R2-C1): an integer with too many digits "stays as its digit text, so a window read cannot fail at the decode".
  - Actual: oversized integer / non-finite number / too-deep JSON / unholdable timestamptz now decode to `DAMAGED`; the kept page's `json.dumps` raises TypeError.
  - Reproduction: OUT/probes-L3/test_probe_window_page.py (save_live_window, then tamper_sql(..., "repeat('9',5000)") from tests/test_s19_r2_fixes.py, then recent_views.window(recent.read_window(id, READER))):
```
PATH="$PATH:/opt/miniconda3/bin" .../dbtest_lock.sh --managed review -- env PYTHONPATH=tests PYTHONDONTWRITEBYTECODE=1 \
  uv run --locked pytest -q -s -p no:cacheprovider -p conftest OUT/probes-L3/test_probe_window_page.py
E       TypeError: Object of type _Damaged is not JSON serializable
E       when serializing dict item 'elapsed_seconds'
E       when serializing dict item 'acquisition'
1 failed, 1 warning in 1.41s
```
- Other instances (by reading, not run): unholdable `imported_at`/`window_start`/`window_end` on the same kept page; src/smi_monitoring/promotion/store.py:51,83-91 (`promote` reads via `read_window_in_transaction(purpose='process')`, `_publish` calls `json.dumps(record)` and copies `record['acquisition']`). The same `SemanticAlerts._read` serves the kept `/monitoring/semantic-alerts/{id}` and `/inbox`; at the base an infinite time failed there at the driver (not probed).
- Proposed severity: MINOR (synthetic input only). Input: SYNTHETIC. PRE-EXISTING: no. MR7/MR8 are new in the range; the kept window page decoded digit text at base (base recent/store.py:29 _window_json_loads). Partial note: for an infinite member time, the kept semantic alert page and /inbox already failed at base (driver error), per L2 by reading.

---

# Candidate C5 — docs/user-guide.md:880 still describes the retired topic and timeline pages (latest 100 windows, timeline default 50)
- Lenses: L3 (S20-RK-L3-2), L4 (S20-RK-L4-1). Tag: doc-drift (stale number).
- file:line: docs/user-guide.md:880 (line not changed by S20; S20 made it wrong).
- Expected: AC18/S20-Q2 retire the topic page and its timeline. M1 MR3/MR4 use one page with `cursor` and `limit` 1–100, default 25 (contract §Definitions; docs/local-review.md:531-532, :639 "The capture list shows one page of 25 captures"); AC2: every saved window is reachable through `next_cursor`. AC17: docs/user-guide.md states the installed S20 behaviour.
- Actual: "Window, detail and timeline pages label … The timeline default is 50 captures, with a bound of 100 for each page. Topic pages show the latest 100 windows. Exact older IDs reopen older windows." There is no topic page or timeline page in the browser now; docs/user-guide.md and docs/local-review.md give different capture page sizes (50 vs 25).
- Input: REAL (the doc text).
- Reproduction (hunters):
```
git grep -n "Topic pages show the latest 100" -- docs   -> docs/user-guide.md:880:…
git show cda051a8:src/smi_review/recent_views.py | grep -n "Latest 100 windows"   (base source of the sentence)
git diff cda051a8 da3067a4 -- src/smi_review/app.py   (shows `_recent_topic_page`, the timeline page with offset, was deleted)
src/smi_review/monitoring_reads.py:556-570: default `_limited(query, 100)` of 25 and cursor paging
```
- Instances: the same paragraph also says "timeline pages" for the browser. docs/monitoring.md:168 ("Timeline pages contain 1–100 distinct captures") is about the Python `timeline()` owner call and is correct.
- Proposed severity: MINOR. Input: REAL. PRE-EXISTING: no. The sentence is unchanged since base (base docs/user-guide.md:880), but it was true at base and became stale with the S20 retirement.

---

# Candidate C6 — AGENTS.md and docs/monitoring.md say the alert and semantic owners compose read_window_in_transaction; they now use RecentMonitoring.snapshot
- Lens: L3 (S20-RK-L3-3). Tag: doc-drift (interface replaced in code).
- file:line: src/smi_monitoring/alerts/AGENTS.md:7 ("Consume `RecentMonitoring.require_operator` and `read_window_in_transaction` on the same local connection…"; a file S20 edited, line unchanged); src/smi_monitoring/recent/AGENTS.md:11 ("`read_window_in_transaction` supplies frozen configuration … while retaining this owner's workspace lock through the caller's local commit", naming alert and semantic owners as consumers); docs/monitoring.md:249 ("`RecentMonitoring.read_window_in_transaction(connection, id, actor, purpose=...)` is the concrete local composition interface … The lock stays until the dependent assessment or alert commits.").
- Expected: CLAUDE.md: a change of a module interface updates the instruction file and doc in the same change. recent/AGENTS.md:17 (added by S20) calls `snapshot(connection)` "the one public read view for callers that compose … another owner's read".
- Actual: at head `QuantitativeAlerts.detect_with_disposition`, `_read`, `read_assessment`, `read_alert`, `history`, `notifications` (src/smi_monitoring/alerts/store.py:257-260,295-298,344,375,380,388-390) and `SemanticAlerts._window`, `_detect`, `_read`, `read_alert`, `history`, `notifications` (src/smi_monitoring/semantic/store.py:69-72,143-144,206-211,268,276) compose `self.recent.snapshot(connection)` / `moment.window(...)`. Neither calls `read_window_in_transaction`; only promotion/store.py:51 still does.
- Input: REAL (doc text vs code).
- Reproduction (hunter): `git grep -n read_window_in_transaction -- src` at head lists only promotion/store.py:51, recent/store.py:390 (definition and read_window), and the prose lines above. At the base (`git grep -n read_window_in_transaction cda051a8 -- src/smi_monitoring/alerts src/smi_monitoring/semantic`) the two owners called it.
- Proposed severity: MINOR. Input: REAL. PRE-EXISTING: no (at base alerts/store.py called read_window_in_transaction; S20 replaced the composition).

---

# Candidate C7 — smi_runtime/codes.py and smi_runtime/AGENTS.md still say the alert owner has no registry, although S20 added alerts/codes.py
- Lens: L3 (S20-RK-L3-4). Tag: doc-drift / registry-drift.
- file:line: src/smi_runtime/codes.py:109 ("# QuantitativeAlerts.detect refusal codes (the alert owner has no registry module)."); src/smi_runtime/AGENTS.md:11 ("names the alert detect refusals and schedule refusals that have no owner registry").
- Expected: AC16 adds the volume registry smi_monitoring/alerts/codes.py (`VOLUME_CODES`), shipped by S20. Runtime AGENTS.md rule: "`STORED_REASONS` takes owner codes from owner-exported constants".
- Actual: both texts still say the alert owner has no registry; smi_runtime/codes.py keeps its own copies of the six detect refusal literals (`DETECTION_REQUEST_CONFLICT` … `MONITORING_ASSESSMENT_NOT_FOUND`) instead of taking them from `alerts.codes`.
- Note (hunter): src/smi_runtime/ is not in the contract's "Interfaces touched", and S20-Q8 allows only six AGENTS.md files to change; a correction may need an owner decision or a follow-up.
- Input: REAL (text vs code).
- Reproduction (hunter): `sed -n 109,118p src/smi_runtime/codes.py` next to `cat src/smi_monitoring/alerts/codes.py`, both at head. At the base `src/smi_monitoring/alerts/codes.py` did not exist.
- Proposed severity: MINOR. Input: REAL. PRE-EXISTING: no (alerts/codes.py does not exist at base; the comment was true at base). Possible owner routing: smi_runtime is outside 'Interfaces touched' (S20-Q8).

---

# Candidate C8 — test module docstrings still say "W02 is open" after S20 enabled W02 (other files than the decided known limit)
- Lens: L3 (S20-RK-L3-6). Tag: doc-drift (shipped work named as pending).
- file:line: tests/test_s19_live_volume.py:3-4 ("W02 is open: only trusted test construction selects the live-page version; no product path does."; S20 edited this file in the enablement commit adf55e63); tests/test_s19_live_semantic.py:4-5 ("W02 is open: only trusted test construction selects the live-page version.").
- Expected: S20-Q1 and AC9: W02 is accepted; `ReviewApp` and `PilotComposition.runtime` select the live-page versions.
- Actual: both docstrings say W02 is open and no product path selects the live-page version — false at head.
- New evidence vs the decided list: S20-decided.md "Known limits" names only tests/test_s19_r1_proofs.py. These are two other files, and S20 edited one of them.
- Input: REAL (text in the tree).
- Reproduction (hunter): `git grep -n "W02 is open" -- tests` at head lists test_s19_live_semantic.py:4, test_s19_live_volume.py:3, test_s19_r1_proofs.py:3.
- Proposed severity: MINOR. Input: REAL. PRE-EXISTING: no (true at base: git grep at cda051a8 shows the same three docstrings; S20 enablement made them false). Decided-list check: the known limit names only test_s19_r1_proofs.py; new evidence = two other files, one of them edited by S20.

---

# Candidate C9 — docs/user-guide.md:794 says "Open **Recent X**" but the navigation label is "Market monitoring"
- Lens: L3 (S20-RK-L3-7). Tag: doc-drift. Baseline: the base line also said "Open **Recent X**" and the base nav label was already "Market monitoring"; S20 rewrote the line and kept the wrong label.
- file:line: docs/user-guide.md:794 ("Open **Recent X**, `/monitoring/topics` or `/monitoring/topics/cushion` (the M1 screen)…").
- Expected: the navigation label is `nav.monitoring` = "Market monitoring" (src/smi_review/static/client/catalogs.mjs:435), and the M1 shell heading uses the same key (`views.monitoring_shell`).
- Actual: no "Recent X" navigation entry or heading exists.
- Input: REAL (doc text).
- Reproduction (hunter): `git show cda051a8:src/smi_review/static/client/catalogs.mjs | grep "'nav.monitoring'"`; `grep -n "Open \*\*Recent X\*\*" docs/user-guide.md`.
- Proposed severity: MINOR. Input: REAL. PRE-EXISTING: YES (base docs/user-guide.md:794 says 'Open **Recent X**' and base nav.monitoring is 'Market monitoring').

---

# Candidate C10 — docs/local-review.md:588 says every other invalid_* owner code gives 400 reason null; MC4 maps the offline-file codes to 503 recent_x_fixture_unavailable
- Lens: L4 (S20-RK-L4-3). Tag: doc-drift.
- file:line: docs/local-review.md:588 (M1 reasons section, added by S20); code src/smi_review/monitoring_reads.py:106-110 (`_FIXTURE_CODES`: `invalid_recent_x_fixture`, `invalid_recent_x_coverage`, `invalid_recent_x_record`, `invalid_recent_x_capture_id`, `invalid_recent_x_native_id`, `invalid_recent_x_text`, `invalid_recent_x_metrics`, `invalid_recent_x_source_time`, …) and :936-938 (they become 503 `configuration_required`, reason `recent_x_fixture_unavailable`).
- Expected: contract §M1 reasons: "MC4 maps `recent_x_route_unavailable`, `invalid_recent_x_source_time` (S20-G26) and each code that the offline file read raises to `recent_x_fixture_unavailable`", and only then the not_found/invalid_ fallbacks apply (E66, E152).
- Actual: the doc says "Another owner code that ends in `not_found` is 404 with reason null, and another code that starts with `invalid_` is 400 with reason null. Every other failure is 503 `unavailable` with reason null." It does not state the MC4 mapping (nor does the MC4 bullet at docs/local-review.md:570), so it tells a developer that MC4 with a bad fixture file answers 400 null; the code answers 503 `recent_x_fixture_unavailable`.
- Input: REAL (documented startup `smi-review --monitoring-operator --recent-x-fixture <file with invalid JSON>` then MC4).
- Reproduction (hunter): the S20 tests of E66/E152 assert 503 `configuration_required` with `recent_x_fixture_unavailable`; compare with docs/local-review.md:588.
- Proposed severity: MINOR. Input: REAL. PRE-EXISTING: no (docs/local-review.md:588 is in the M1 section added by S20; MC4 mapping is new).

---

# Candidate C11 — docs/local-review.md:537 says "Each list with a limit gives its count"; MR4 has a limit but no count
- Lens: L4 (S20-RK-L4-4). Tag: doc-drift.
- file:line: docs/local-review.md:537 (added by S20): "Each list with a limit gives its count, and MR3, MR4, MR5 and MR7 give `next_cursor`".
- Expected: contract AC2: MR4 `data` is exactly `topic_key`, `captures`, `next_cursor` (no count). Code src/smi_review/monitoring_reads.py:820-821 builds `{'topic_key', 'captures', 'next_cursor'}`.
- Actual: MR4 has `limit` 1–100 and no count, so the doc sentence is false for MR4. MR3 (`window_count`), MR5 (`member_count`), MR7 (`assessment_count`) do give a count.
- Input: REAL (doc text vs code).
- Reproduction (hunter): `sed -n 814,823p src/smi_review/monitoring_reads.py` (no count key in MR4 data); tests/client/monitoring-values.mjs recorded MR4 response has no count; display schema `captures: record({topic_key, captures, next_cursor})` at src/smi_review/static/client/monitoring-display.mjs:113.
- Proposed severity: MINOR. Input: REAL. PRE-EXISTING: no (docs/local-review.md:537 added by S20).

---

# Candidate C12 — invalid_recent_x_policy is one of the 54 M1_REASONS with EN/KO text, but no M1 route can emit it
- Lens: L4 (S20-RK-L4-5). Tag: registry-drift.
- file:line: src/smi_review/monitoring_reads.py:72 (`invalid_recent_x_policy` in `INVALID_REASONS`, hence in `M1_REASONS`); catalog keys `monitoring.reason.invalid_recent_x_policy` (EN/KO) in src/smi_review/static/client/catalogs.mjs; the MC1 parser src/smi_review/monitoring_reads.py:649-654 (`_exact(payload, SETTING_TYPES, 'invalid_monitoring_topic')`).
- Expected: contract row E55: "Each code of `M1_REASONS` | one emitter, one `monitoring.reason.<code>` text in EN and KO".
- Actual: the owner gives `invalid_recent_x_policy` only for (a) a non-string `source_policy_id` in `settings_refusal` (src/smi_monitoring/recent/store.py:42) and (b) trusted Python `set_policy` (store.py:79-81), which no M1 route calls. The MC1 parser checks the JSON type of every setting first, so (a) always gives `invalid_monitoring_topic` before the owner runs. No test proves the "one emitter" half of E55; tests/test_s20_client_display.py compares only the client map with the tuple.
- Input: REAL (an MC1 body with a non-string `source_policy_id` from any caller).
- Reproduction (hunter): OUT/probes-L4/policy_reason.py (`uv run --locked python`, no database; the hunter used UV_PROJECT_ENVIRONMENT under OUT/probes-L4/ because the tree is read-only):
```
5 parser -> 400 invalid_monitoring_topic
   owner settings_refusal would give: invalid_recent_x_policy
None parser -> 400 invalid_monitoring_topic
   owner settings_refusal would give: invalid_recent_x_policy
['x'] parser -> 400 invalid_monitoring_topic
   owner settings_refusal would give: invalid_recent_x_policy
{'a': 1} parser -> 400 invalid_monitoring_topic
   owner settings_refusal would give: invalid_recent_x_policy
invalid_recent_x_policy in M1_REASONS: True
```
  `git grep -n "INVALID_RECENT_X_POLICY\|invalid_recent_x_policy" -- src` shows only recent/store.py:42, recent/store.py:79-81 and the M1_REASONS entry.
- Note: the contract itself lists this code among the 54; a fix is either the parser leaving the type of `source_policy_id` to the owner, or the contract list dropping the code.
- Proposed severity: MINOR. Input: REAL. PRE-EXISTING: no (M1_REASONS and monitoring_reads.py are new in the range).
