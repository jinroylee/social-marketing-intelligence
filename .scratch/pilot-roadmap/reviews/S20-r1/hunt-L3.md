# S20 review round 1 — hunter L3 (composition and regression)

Scope: `git diff cda051a8..da3067a4 -- src tests tools docs pyproject.toml implementation-roadmap`, checked against the base with `git show cda051a8:<path>`.
Probe directory: `OUT/probes-L3/`. One database probe ran through `dbtest_lock.sh --managed review`.

Summary: 7 candidates, all MINOR (1 SYNTHETIC behaviour change, 5 REAL doc-drift or stale-copy items, 1 PRE-EXISTING).

---

## S20-RK-L3-1 — behaviour-change — MINOR (SYNTHETIC input)

**Where:** `src/smi_monitoring/recent/store.py:375` (`read_window_in_transaction` now returns `self.snapshot(connection).window(...)`) together with `src/smi_monitoring/recent/snapshot.py:53` (`marked_cursor`). The consumer is the kept page `src/smi_review/recent_views.py:22` (`json.dumps({... 'acquisition': ..., 'imported_at': ...})`), which `src/smi_review/app.py:238` serves at `GET /monitoring/windows/{id}`.

**Expected:** S20-Q2 keeps the window page unchanged until S22. Contract Risk flags: "Each other change is behind a new argument or a new method." The base behaviour comes from S19 R2-C1 (`git show cda051a8:src/smi_monitoring/recent/store.py`, `_window_json_loads`): "An integer with more digits than the interpreter converts … stays as its digit text, so a window read cannot fail at the decode." AC7 also says a damaged stored value is shown as unreadable and never causes an exception.

**Actual:** the shared window read now decodes through `marked_loads`. An oversized integer, a non-finite number, too deep JSON, and a `timestamptz` that Python cannot hold all become the sentinel object `DAMAGED`. These cases used to decode as digit text, or as a driver error for the time case. The kept English window page passes the record to `json.dumps`, which raises `TypeError`. So `GET /monitoring/windows/{id}` breaks for a window that rendered at the base. The base decoder returned the digit string, which `json.dumps` accepts. The M1 read MR5 of the same row answers 200, so the regression affects only the kept page and the other legacy consumers.

**Reproduction:** `OUT/probes-L3/test_probe_window_page.py`. It uses the S19 test row: `save_live_window`, then `tamper_sql(..., "repeat('9',5000)")` from `tests/test_s19_r2_fixes.py`, then `recent_views.window(recent.read_window(id, READER))`.
```
PATH="$PATH:/opt/miniconda3/bin" .../dbtest_lock.sh --managed review -- env PYTHONPATH=tests PYTHONDONTWRITEBYTECODE=1 \
  uv run --locked pytest -q -s -p no:cacheprovider -p conftest OUT/probes-L3/test_probe_window_page.py
...
E       TypeError: Object of type _Damaged is not JSON serializable
E       when serializing dict item 'elapsed_seconds'
E       when serializing dict item 'acquisition'
1 failed, 1 warning in 1.41s
```
**Input class:** SYNTHETIC. It needs a SQL-tampered row, the same input that `tests/test_s19_r2_fixes.py` uses. No documented producer writes such a value.

**Other instances of the class (found by reading, not run):**
- A stored `imported_at`, `window_start` or `window_end` that Python cannot hold (for example `infinity`) now loads as `DAMAGED`. `json.dumps` on the same page then raises in the same way.
- `src/smi_monitoring/promotion/store.py:51,83-91`. `promote` reads through `read_window_in_transaction(..., purpose='process')`. `_publish` then calls `json.dumps(record)` and copies `record['acquisition']` into the draft metadata. A capture whose `acquisition` or `missing_fields` holds such a value now raises `TypeError` instead of using the digit text.

---

## S20-RK-L3-2 — doc-drift (a stale number) — MINOR (REAL)

**Where:** `docs/user-guide.md:880` (S20 did not touch this line).

**Expected:** after S20 retired the topic page (AC18), the topic view of M1 shows windows and captures in cursor pages. MR3 and MR4 use `limit` 1–100 with default 25 (contract §Definitions; `docs/local-review.md:531-532`), and every window is reachable through `next_cursor` (AC2).

**Actual:** the guide still says: "The timeline default is 50 captures, with a bound of 100 for each page. Topic pages show the latest 100 windows. Exact older IDs reopen older windows." "Topic pages" and the cap of the latest 100 windows describe the retired `recent_views.topic` page: `read_topic` uses `LIMIT 100`, and the page rendered `timeline(..., limit=50)`. M1 has no 100-window cap, and its default page holds 25 windows or captures.

**Reproduction:** `git show cda051a8:src/smi_review/recent_views.py | grep -n "Latest 100 windows"` shows the base source of the sentence. At head, `src/smi_review/monitoring_reads.py:556-570` gives the default `_limited(query, 100)` of 25 and the cursor paging.

---

## S20-RK-L3-3 — doc-drift (an interface replaced in code) — MINOR (REAL)

**Where:**
- `src/smi_monitoring/alerts/AGENTS.md:7`: "Consume `RecentMonitoring.require_operator` and `read_window_in_transaction` on the same local connection…". This is one of the six protected files that S20 edited, but S20 did not change this line.
- `src/smi_monitoring/recent/AGENTS.md:11`: "`read_window_in_transaction` supplies frozen configuration … while retaining this owner's workspace lock through the caller's local commit". It names the alert and semantic owners as its consumers.
- `docs/monitoring.md:249`: "`RecentMonitoring.read_window_in_transaction(connection, id, actor, purpose=...)` is the concrete local composition interface … The lock stays until the dependent assessment or alert commits."

**Expected:** CLAUDE.md asks that a change of a module interface update the instruction file and the doc in the same change. `recent/AGENTS.md:17` (added by S20) calls `snapshot(connection)` "the one public read view for callers that compose … another owner's read".

**Actual:** at head, `QuantitativeAlerts.detect_with_disposition`, `_read`, `read_assessment`, `read_alert`, `history` and `notifications` (`src/smi_monitoring/alerts/store.py:257-260,295-298,344,375,380,388-390`) all compose `self.recent.snapshot(connection)` and `moment.window(...)`. So do `SemanticAlerts._window`, `_detect`, `_read`, `read_alert`, `history` and `notifications` (`src/smi_monitoring/semantic/store.py:69-72,143-144,206-211,268,276`). Neither owner calls `read_window_in_transaction` any more. Only `promotion/store.py:51` still uses it. The three texts above now describe the alert and semantic owners with an interface that they no longer use.

**Reproduction:** `git grep -n read_window_in_transaction -- src` at head lists only `promotion/store.py:51`, `recent/store.py:390` (the definition and `read_window`), and the prose lines above. At the base (`git grep ... cda051a8 -- src/smi_monitoring/alerts src/smi_monitoring/semantic`) the two owners called it.

---

## S20-RK-L3-4 — doc-drift (a registry that S20 added) — MINOR (REAL; outside the approved edit list)

**Where:** `src/smi_runtime/codes.py:109`: "# QuantitativeAlerts.detect refusal codes (the alert owner has no registry module)." Also `src/smi_runtime/AGENTS.md:11`: "names the alert detect refusals and schedule refusals that have no owner registry".

**Expected:** AC16 adds the volume registry `smi_monitoring/alerts/codes.py` (`VOLUME_CODES`), and S20 ships it.

**Actual:** both texts still say that the alert owner has no registry. `smi_runtime/codes.py` still keeps its own copies of the six detect refusal literals (`DETECTION_REQUEST_CONFLICT` … `MONITORING_ASSESSMENT_NOT_FOUND`) instead of taking them from `alerts.codes`. The runtime AGENTS.md rule is "`STORED_REASONS` takes owner codes from owner-exported constants". Note: `src/smi_runtime/` is not in "Interfaces touched", and S20-Q8 allows only six AGENTS.md files. So a correction may need an owner decision, or it may be recorded as a follow-up.

**Reproduction:** `sed -n 109,118p src/smi_runtime/codes.py` next to `cat src/smi_monitoring/alerts/codes.py`, both at head.

---

## S20-RK-L3-5 — behaviour-change / stale user-visible copy — MINOR (REAL)

**Where:** `src/smi_review/recent_views.py:21` (the kept English window page): `<a href="/monitoring/assessments">Assess volume</a>`.

**Expected:** S20-G23 and AC11: "Each history view has no form"; the volume form exists only in the topic view. Parity P106 maps the embedded window's "Assess volume" link to `monitoring.window.topicLink`, because "the volume form is in that topic view".

**Actual:** at the base this link opened `alert_views.index`, which held the volume pair form for an operator. At head the same URL serves the M1 volume history view, which by contract has no assess control. The kept page still labels the link "Assess volume", which promises an action that the destination no longer has. The window page is the only kept page that the M1 parity map does not cover. `docs/local-review.md:646` states that "the window page link[s] to `/monitoring/assessments`" but does not deal with the label.

**Reproduction:** `sed -n 21p src/smi_review/recent_views.py` at head. Then `git show cda051a8:src/smi_review/alert_views.py | sed -n 12,25p` shows the base form behind that link. `src/smi_review/app.py:224` now routes `/monitoring/assessments` to `views.monitoring_shell`.

---

## S20-RK-L3-6 — doc-drift (the ticket shipped, but the text says the work is pending) — MINOR (REAL; new evidence beyond a known limit)

**Where:**
- `tests/test_s19_live_volume.py:3-4`: "W02 is open: only trusted test construction selects the live-page version; no product path does." S20 edited this file in the enablement commit (three Risk-flag entries).
- `tests/test_s19_live_semantic.py:4-5`: "W02 is open: only trusted test construction selects the live-page version."

**Expected:** S20-Q1 and AC9: W02 is accepted, and `ReviewApp` and `PilotComposition.runtime` select the live-page versions. This matches the replay of S03-R2-F1, a sentence that names shipped work as pending.

**Actual:** both module docstrings still say that W02 is open and that no product path selects the live-page version. That is false at head. **New evidence:** the decided "Known limits" names only `tests/test_s19_r1_proofs.py`. These two files are other instances, and S20 edited one of them (`test_s19_live_volume.py`) while leaving its docstring stale.

**Reproduction:** `git grep -n "W02 is open" -- tests` at head lists `test_s19_live_semantic.py:4`, `test_s19_live_volume.py:3` and `test_s19_r1_proofs.py:3`.

---

## S20-RK-L3-7 — doc-drift — MINOR (REAL, PRE-EXISTING)

**Where:** `docs/user-guide.md:794`, which S20 rewrote: "Open **Recent X**, `/monitoring/topics` or `/monitoring/topics/cushion` (the M1 screen)…".

**Expected:** the navigation label is `nav.monitoring` = "Market monitoring" (`catalogs.mjs:435`), and the M1 shell heading uses the same key (`views.monitoring_shell`).

**Actual:** no "Recent X" navigation entry or heading exists. The base line said the same thing, and the base label was already "Market monitoring" (`git show cda051a8:src/smi_review/static/client/catalogs.mjs | grep "'nav.monitoring'"`). So this drift is PRE-EXISTING, but S20 rewrote the line and kept it.

---

## Probes with no candidate

These are listed so that the lead can see the coverage.

- **`activate` without `require_runnable`.** The new `_activation_refusals` with `runnable=False` keeps the base order: version, permission, literal query, recent-time limit, byte limit (no indexing delay for an activation), already active, activation limit. The base `validate` raised the first of the same list (`git show cda051a8:src/smi_monitoring/polling/store.py`).
- **`poll` existing window first.** The only callers of `RecentMonitoring.poll` in `src/` are M1 (`monitoring_reads.py:933`) and the retired form route (`git grep "\.poll(" -- src`). For a readable row the outcome equals the base.
- **New `settings_readable` and `policy_readable` gates.** These could make old stored rows unreadable and stall `run_due` or `poll`. The `configure` setting rules are identical in `4aa3535e`, `2132df92` and head. `set_policy` has always written exactly the six keys with a normalized `expires_at`, and it is the only writer of `monitoring_source_policies`.
- **MR7 `topic` filter.** The filter is in the `WHERE` before `LIMIT`, and `assessment_count` uses the same filter (`alerts/store.py:349-363`, `semantic/store.py:262-278`). The client cursor slot is keyed by method and topic (`monitoring.mjs:494`), so a filter change does not reuse another filter's cursor.
- **GET check order** (query keys, path and method, limit, cursor, topic) in `windows_query`, `captures_query`, `window_query` and `assessments_query` matches the contract.
- **MR3 `baseline_state` against the runtime pairing.** Both rules mean "same activation, collected, exactly one pinned cadence earlier" (`polling/store.py window_lineage` and `smi_runtime/runtime.py:_volume`).
- **Changes to shared client modules.** In `api.mjs`, the `requestId` option is additive, and the default is still `newId()`. In `entry.mjs`, the mount order adds M1 last. The new selectors in `review.css` (`[data-attempt-id]`, `[data-activation-id]`) occur only in `monitoring.mjs`.
- **Runtime volume item.** `QuantitativeAlerts.detect` can now raise `StateUnreadable`, which is not an `EvidenceError`. `LocalRuntime._call` treats any `Exception` from the `ITEM` site `alerts.detect` as a failure of that one item (`runtime.py:372`), so the tick continues.
- **`docs/monitoring.md` W02 sentences.** They say that the local runtime constructs the controversy owner. This is the decided W02 draft text (AC17), so it is not reported.
