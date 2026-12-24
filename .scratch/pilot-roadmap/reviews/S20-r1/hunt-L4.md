# S20 review round 1 — lens L4 (contracts and drift) — hunter findings

Repository HEAD 40e2890d; scope `cda051a8..da3067a4` (src tests tools docs pyproject.toml implementation-roadmap). Probes are under
`OUT/probes-L4/` (a private venv in `probes-L4/.venv`, made through `UV_PROJECT_ENVIRONMENT`, because the worktree is read-only; nothing was written in the tree).

Five candidates. All are MINOR. All inputs are REAL: they are in the tree or a user can make them through a documented path.

---

## S20-RK-L4-1 — doc-drift — MINOR

- **Where:** `docs/user-guide.md:880` (this line did not change in S20; the change of S20 made it wrong).
- **Expected:** after S20 the topic page and its timeline are retired (AC18, S20-Q2). The windows are in M1 MR3: one page with `cursor` and `limit` 1–100, default 25 (contract §Definitions MR3, AC13 "Each list view shows one page"). The capture list is MR4 with default 25 (`docs/local-review.md:639`: "The capture list shows one page of 25 captures"). AC17 says that `docs/user-guide.md` states the installed S20 behavior.
- **Actual:** `docs/user-guide.md:880`: "Window, detail and timeline pages label … The timeline default is 50 captures, with a bound of 100 for each page. Topic pages show the latest 100 windows. Exact older IDs reopen older windows." The browser has no "topic page" and no timeline page now. M1 shows windows in pages of 25 by default and gives a `next_cursor` to every older window (AC2 "Each saved window … is reachable by following `next_cursor`"). It does not show "the latest 100". The guide and `docs/local-review.md:639` now give two different capture-page sizes (50 and 25) for the same screen.
- **Code:** `src/smi_review/static/client/monitoring.mjs:506-507` (one MR3 and one MR4 page per key); `src/smi_review/monitoring_reads.py` `windows_query`/`captures_query` (`limit` default 25); `src/smi_review/app.py` (`MONITORING_ADDRESS`: `/monitoring/topics/{key}` serves the M1 shell, and `_recent_topic_page`/`recent.timeline` were removed).
- **Reproduction:** `git grep -n "Topic pages show the latest 100" -- docs` gives `docs/user-guide.md:880:…`. `git diff cda051a8 da3067a4 -- src/smi_review/app.py` shows that `_recent_topic_page` (the timeline page with `offset`) was deleted.
- **Other instances:** the same paragraph also says "timeline pages" for the browser. `docs/monitoring.md:168` ("Timeline pages contain 1–100 distinct captures") is about the Python `timeline()` owner call, so it is correct.

## S20-RK-L4-2 — registry-drift (link and label of a kept page) — MINOR

- **Where:** `src/smi_review/recent_views.py:22` (`window()`, which S20 kept). The page renders it at `src/smi_review/app.py:238` (`GET /monitoring/windows/{id}`). Two kept alert pages embed it: `src/smi_review/alert_views.py:27` and `src/smi_review/semantic_views.py:31` (`GET /monitoring/alerts/{id}`, `GET /monitoring/semantic-alerts/{id}`).
- **Expected:** S20-G23 and AC11: "These forms … exist only in the topic view". Each history view "has no form", and E148 requires "no form element of MC5 or MC6" on `/monitoring/assessments`. Parity row P106 maps the embedded window link "Assess volume" to `monitoring.window.topicLink`, "the volume form is in that topic view". So the contract agrees that the "Assess volume" action is now in the topic view.
- **Actual:** the kept window HTML still has `<a href="/monitoring/assessments">Assess volume</a>`. That address is now the M1 volume history view, and it has no volume form. A user who follows "Assess volume" from a window page, or from the embedded window of a kept alert page, comes to a page where no assessment can start. Only the "topic forms" link of that page leads on. Before S20 the same link opened the page with the form. Thus the kept pages lost a direct step, and the label states an action that its target does not offer.
- **Reproduction (static):** `sed -n 22p src/smi_review/recent_views.py` contains `<a href="/monitoring/assessments">Assess volume</a>`. `git grep -n "MONITORING_ADDRESS" src/smi_review/app.py` shows that `/monitoring/assessments` matches the shell pattern. The test of E148 (S20 suite) asserts that the history view has no MC5 form.
- **Note for the lead:** S20-Q9 says that the other text of the kept alert pages "does not change", and the embedded window is part of those pages. A fix in `recent_views.window` would also change the alert pages, so the lead may decide whether this is a SPEC CONFLICT for the two alert pages. The standalone window page is not under Q9.

## S20-RK-L4-3 — doc-drift — MINOR

- **Where:** `docs/local-review.md:588` (M1 reasons section).
- **Expected (code and contract):** contract §M1 reasons: "MC4 maps `recent_x_route_unavailable`, `invalid_recent_x_source_time` (S20-G26) and each code that the offline file read raises to `recent_x_fixture_unavailable`", and only then the `not_found`/`invalid_` fallbacks apply. Code: `src/smi_review/monitoring_reads.py:106-110` (`_FIXTURE_CODES`: `invalid_recent_x_fixture`, `invalid_recent_x_coverage`, `invalid_recent_x_record`, `invalid_recent_x_capture_id`, `invalid_recent_x_native_id`, `invalid_recent_x_text`, `invalid_recent_x_metrics`, `invalid_recent_x_source_time`, …) and `:936-938` (they become 503 `configuration_required`, reason `recent_x_fixture_unavailable`).
- **Actual:** the doc says: "Another owner code that ends in `not_found` is 404 with reason null, and another code that starts with `invalid_` is 400 with reason null. Every other failure is 503 `unavailable` with reason null." It does not state the MC4 mapping, so it tells a developer that an MC4 with a bad fixture file (for example `invalid_recent_x_fixture` or `invalid_recent_x_source_time`) answers 400 with reason null. The code answers 503 `recent_x_fixture_unavailable` (E66, E152). The MC4 bullet at `docs/local-review.md:570` does not state the mapping either.
- **Reproduction:** an operator starts `smi-review --monitoring-operator --recent-x-fixture <file with invalid JSON>` (the documented startup) and sends MC4. The S20 tests of E66/E152 assert 503 `configuration_required` with `recent_x_fixture_unavailable`. The doc rule gives 400 null for the `invalid_*` codes.

## S20-RK-L4-4 — doc-drift — MINOR

- **Where:** `docs/local-review.md:537`: "Each list with a limit gives its count, and MR3, MR4, MR5 and MR7 give `next_cursor`".
- **Expected:** contract AC2: MR4 `data` is exactly `topic_key`, `captures`, `next_cursor`, with no count. The code agrees: `src/smi_review/monitoring_reads.py:820-821` builds `{'topic_key', 'captures', 'next_cursor'}`.
- **Actual:** MR4 has a `limit` (1–100) and gives no count, so the doc sentence is false for MR4. A developer who reads it expects a `capture_count` that does not exist. MR3 (`window_count`), MR5 (`member_count`) and MR7 (`assessment_count`) do give a count.
- **Reproduction:** `sed -n 814,823p src/smi_review/monitoring_reads.py`: the MR4 data has no count key. In `tests/client/monitoring-values.mjs` the recorded MR4 response has no count key either (the display schema `captures: record({topic_key, captures, next_cursor})` at `monitoring-display.mjs:113`).

## S20-RK-L4-5 — registry-drift — MINOR

- **Where:** `src/smi_review/monitoring_reads.py:72` (`invalid_recent_x_policy` in `INVALID_REASONS`, and thus in `M1_REASONS`) and its catalog keys `monitoring.reason.invalid_recent_x_policy` (EN/KO) in `catalogs.mjs`.
- **Expected:** contract row E55: "Each code of `M1_REASONS` | one emitter, one `monitoring.reason.<code>` text in EN and KO".
- **Actual:** no M1 route can emit `invalid_recent_x_policy`. The owner gives it only for (a) a `source_policy_id` that is not a string in `settings_refusal` (`src/smi_monitoring/recent/store.py:42`) and (b) the trusted Python `set_policy` (`store.py:79-81`), which no M1 route calls. The MC1 parser checks the JSON type of every setting first (`_exact(payload, SETTING_TYPES, 'invalid_monitoring_topic')`, `monitoring_reads.py:649-654`), so case (a) always gives `invalid_monitoring_topic` before the owner runs. The closed list of 54 thus holds one reason with no emitter, and the client keeps a text that no answer can show. No test proves the "one emitter" half of E55; `tests/test_s20_client_display.py` compares only the client map with the tuple.
- **Reproduction:** `OUT/probes-L4/policy_reason.py` (run with `uv run --locked python`, no database):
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
  `git grep -n "INVALID_RECENT_X_POLICY\|invalid_recent_x_policy" -- src` shows only `recent/store.py:42`, `recent/store.py:79-81` (`set_policy`) and the `M1_REASONS` entry.
- **Note:** the contract itself lists this code among the 54. The fix is a choice for the lead: either the parser leaves the type of `source_policy_id` to the owner, or the contract list drops the code.

---

## Probes run that found no candidate

- `M1_REASONS` (54, no repeat) against `MONITORING_MAPS.reason` (`node tests/client/monitoring-maps.mjs`): equal sets. Each client map was listed and compared with its owner set: polling states 6, stalled 7, blockers 10, text codes 6, statement items 10 with their codes, method versions 4, etc.
- `storedReason` (233) contains every code of `POLLING_CODES`, `RECENT_X_CODES` and `smi_costs.codes.COST_CODES` (probe output: nothing missing).
- 15 routes in `MonitoringReads.routes()` = "15 routes" in `docs/local-review.md:521`. The MR/MC tables of `docs/local-review.md` match the paths, query keys, limits and receipt statuses of the code and contract. The 54-reason lists in the doc equal the code tuple.
- AC13 freshness keys in `monitoring.mjs` `wanted()` equal the contract list.
- AGENTS.md claims checked against code: `XRecentRoute.refusals`, `activation_readable`, `policy_readable`, `capacity_refusals`, `snapshot(..., reconcile=False)`, `moment`, `poll(..., readable=...)`, `accepts_revision`/`accepts_assessment`, `model_ready`, `detect_with_disposition`, `readAddress`, `reduceMonitoring`, `offers`, `countDisplay`, `monitoringDisplay(At)`. All exist. The constructions under `src/` match the alerts/semantic AGENTS text (only `ReviewApp` and `PilotComposition.runtime` pass `PRODUCT_METHOD_VERSION`). The six `CLAUDE.md` files are relative symlinks to `AGENTS.md`.
- W02 text: the last paragraphs of ADR 0019 and 0023 equal the draft text of `decisions/002` at base. `git grep` of "not enabled / W02 is open / until W02 / open decisions W01" in docs, src and implementation-roadmap finds only the allowed places. Docstrings of tests `test_s19_live_volume.py:3` and `test_s19_live_semantic.py:4` still say "W02 is open" (comment-only, like the known limit of `test_s19_r1_proofs.py`; not reported as cleanup).
- UI labels named in `docs/user-guide.md` and `docs/client-review-checklist.md` (Save topic revision, Collect bounded offline window, No baseline, Assess volume, Assess possible quality controversy, Activate/Pause periodic collection, Periodic X polling, and the KO labels) exist in `catalogs.mjs`. Each of the 10 checklist "Proof" test names exists in `tests/client/monitoring.test.mjs`.
- No schema or index change in `src` (ERD unchanged is correct). Doc anchors used by the new text exist.
- Not checked: the content of the owner record file `.scratch/pilot-roadmap/answers/OWNER-2026-12-02-W02-acceptance.md`. hunter-common forbids opening `answers/`, so I only confirmed that the file is tracked.
