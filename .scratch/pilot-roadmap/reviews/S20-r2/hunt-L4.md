# S20 review round 2: hunt L4 (contracts and drift)

Review head 78a28962 (product content equal to d60166b7). Baseline cda051a8. Probes and logs: `probes-L4/`.

Three findings, all MINOR. None is on the decided list.

---

## S20-RK-L4-1: MR2 shows the `monitoring_state_unreadable` blocker when the polling tables are missing, and MC2 then gives 503 with reason null

- Class: registry-drift / doc-drift (contract and owner docstring against the code).
- Severity: **MINOR**. Input: a documented older-database state (`docs/local-review.md:717`: "If the optional polling tables are missing, the panel shows no activated history, and older local databases stay preserved"). The probe makes this state by dropping the two polling tables. It is rare and needs an old database, so it is not MAJOR.
- Location:
  - `src/smi_monitoring/polling/store.py:212-214`: with the polling schema not installed, `topic_view` returns `'activation_blockers': None`.
  - `src/smi_review/monitoring_reads.py:786`: `'activation_blockers': [STATE_UNREADABLE] if blockers is None else blockers`.
- Expected:
  - Contract, "Activation blockers": "the ordered list of codes that MC2 returns now ... The first code equals the MC2 reason". "With `monitoring_state_unreadable` the list has only that code" is for settings or an activation that cannot be read.
  - `src/smi_monitoring/polling/store.py:209` (docstring): "The blockers are `None` when the current settings or the enabled activation cannot be read".
  - `src/smi_monitoring/polling/AGENTS.md` (S20 paragraph): `topic_state`/`topic_view` "give empty values when the polling schema is not installed".
  - Catalog `monitoring.blocker.monitoring_state_unreadable` (EN, `catalogs.mjs:2505`): "The stored settings or the stored activation cannot be read."
- Actual: nothing stored is unreadable. MR2 still gives the blocker `monitoring_state_unreadable`, and M1 shows "The stored settings or the stored activation cannot be read." MC2 does not give that reason: it fails on the missing table and answers 503 `unavailable`, retry `unknown-external-response`, reason null. So the first blocker is not equal to the MC2 reason. `None` also has a meaning (schema not installed) that the docstring does not state.
- Reproduction (managed wrapper, `probes-L4/t/test_l4_polling_missing.py`, log `probes-L4/polling_missing.log`):
  ```
  MR2 polling_state not_activated
  MR2 activation_blockers ['monitoring_state_unreadable']
  MR2 allowed_actions ['configure_topic', 'collect_offline', 'assess_volume', 'assess_controversy']
  MR1 polling_state not_activated
  MC2 503 {'code': 'unavailable', 'phase': 'command', 'retry_kind': 'unknown-external-response', 'next_action': 'inspect', 'reason': None}
  1 passed
  ```
- Instances: this one path (`topic_view` with `_installed` false). `topic_state` gives `not_activated` correctly. Only the blockers value carries the wrong code.

---

## S20-RK-L4-2: Contract AC16 still says "the 54 reasons"

- Class: doc-drift (C4.6 / C8.5: a count changed by a decision and still stated with the old value).
- Severity: **MINOR**. Input: REAL (tracked text). Contract text only. No code or test is wrong.
- Location: `.scratch/pilot-roadmap/contracts/S20-contract.md:278` (AC16 catalog coverage): "... blockers, the 54 reasons, the text codes, ...".
- Expected: 53 reasons (Answerer rule S20-R1-C12; the same contract at `:82` says "53 codes, S20-R1-C12", and E52 at `:352` says "53 reasons"; the decided list says "The count of M1 reasons is now 53 everywhere").
- Actual: `src/smi_review/monitoring_reads.py:81` `M1_REASONS` has 53 codes. `catalogs.mjs` has 106 `monitoring.reason.*` keys (53 EN and 53 KO). `docs/local-review.md:580` says "53 codes". `src/smi_review/AGENTS.md:58` says "53 codes". Line 278 is the only place left with 54.
- Reproduction:
  ```
  $ grep -n "\b54\b" .scratch/pilot-roadmap/contracts/S20-contract.md
  278:    - Each value that an owner can write ... polling states, stalled reasons, blockers, the 54 reasons, the text codes, ...
  $ git grep -c "monitoring.reason\." -- src/smi_review/static/client/catalogs.mjs
  src/smi_review/static/client/catalogs.mjs:106
  ```
  `tests/test_s20_client_display.py:104` and `tests/test_s20_monitoring_routes.py:100` assert 53.
- Instances: one. `git grep "54 reasons|54 codes|the 54"` in `src tests docs` finds nothing.

---

## S20-RK-L4-3: Registry literals that the "one spelling" rule forbids: the new registries are named in the docs but not checked

- Class: registry-drift (C5.5: a second copy of a registered code; a documented registry rule that no check enforces).
- Severity: **MINOR**. Input: REAL (the files in the tree). Today every literal has the same string as its constant, so no response changes. The risk is a silent difference after a later change to the owner code.
- Expected:
  - Contract `:277`: the new registries `smi_monitoring/alerts/codes.py` and `smi_monitoring/semantic/codes.py`; "The owners import their codes from them."
  - `docs/development.md:503`: "Emitters raise, return and store the constants. Consumers import the registry module." S20 adds the two new registries to this table of covered registries (`docs/development.md:511-512`). Rule "One spelling" (`:517`): "In an owner module ... no string literal is equal to a code of its registry."
- Actual:
  1. `src/smi_monitoring/semantic/store.py:320`: the owner writes the controversy registry code `'collection_saturated'` as a literal (`if 'collection_saturated' in assessment['limitations']`) and does not use `codes.COLLECTION_SATURATED`. The S20 change at `:147` (baseline) moved the outcome write to `codes.COLLECTION_SATURATED`. The notification path `:320` still has the literal.
  2. `tests/h3_registry_scan.py:42-56` (`OWNERS`, `MODULES`) still covers only the five H3 registries (api, wait, cost, recent, polling). No check applies the one-spelling rule that `docs/development.md` now states for the volume and controversy registries. So hit 1 passes the check.
  3. `src/smi_review/monitoring_reads.py` emits recent-registry codes as literals: 19 literals in total. Examples: `invalid('invalid_monitoring_topic_key')` at `:620`, `invalid_monitoring_topic` at `:661`, `'monitoring_topic_not_found'` at `:539`/`:605`, `'monitoring_window_not_found'` at `:583`, `'recent_x_observation_not_found'` at `:590`. The hand copy `_FIXTURE_CODES` at `:106-109` copies 11 codes that `OfflineXRoute.collect`/`validate_records` and `poll` raise, and `_FIXTURE_TIME` at `:104` copies 2 more. These literals are not caught because `CONSUMERS['recent']` (`tests/h3_registry_scan.py:79`) does not name `monitoring_reads.py`. S20 added `monitoring_reads.py` only to `CONSUMERS['polling']`, but the module imports `recent_codes`. No test compares `_FIXTURE_CODES` with the codes that the offline route raises (`git grep _FIXTURE_CODES -- tests` finds nothing). If the owner adds a file-read code, MC4 maps it through the `invalid_` fallback (400, reason null) and not to 503 `recent_x_fixture_unavailable` (contract `:88`).
- Reproduction (`probes-L4/literal_probe.py` and `probes-L4/literal_m1.py`, both use only `ast`; the registry files are run as source, as the H3 scanner does):
  ```
  $ python3 probes-L4/literal_probe.py        # owner literals equal to their own new registry
  src/smi_monitoring/semantic/method.py:68: 'incomplete'      (a sample class, other meaning: not counted)
  src/smi_monitoring/semantic/store.py:320: 'collection_saturated'
  $ python3 probes-L4/literal_m1.py           # monitoring_reads.py literals equal to recent/polling codes
  src/smi_review/monitoring_reads.py:104: 'invalid_recent_x_time' ['recent']
  src/smi_review/monitoring_reads.py:104: 'recent_x_timezone_required' ['recent']
  src/smi_review/monitoring_reads.py:107: 'recent_x_route_unavailable' ['recent']
  ... (19 lines in total, probes-L4/literal_m1.log)
  src/smi_review/monitoring_reads.py:661: 'invalid_monitoring_topic' ['recent']
  ```
  No polling literal is in `monitoring_reads.py`: that is the one table that names it.
- Instances: `semantic/store.py:320` (owner), the 19 literals in `monitoring_reads.py` (adapter), and the missing coverage in `tests/h3_registry_scan.py` `OWNERS`/`CONSUMERS`. The alerts owner (`src/smi_monitoring/alerts/`) has no literal equal to a volume registry code.

---

## Probes run with no finding (for the record)

- `M1_REASONS`: 6 + 19 + 1 + 19 + 8 = 53. The code order and the code set equal the contract `:82-87`, `docs/local-review.md:580-588` and the 53 `monitoring.reason.*` keys in EN and in KO. `invalid_recent_x_policy` is out of `M1_REASONS`. Its remaining uses are the owner (`recent/store.py:42`, which MC1 cannot reach because `_exact(..., 'invalid_monitoring_topic')` runs first), `storedReason` and `discovery.runtimeReason`.
- Stalled set (7) and blocker set (10) of `tests/test_s20_client_display.py`: checked against `_run_refusals` and `_blockers`/`_activation_refusals`. `live_x_indexing_delay` cannot occur, because `_due` adds 30 s. `IntervalAttempted` cannot occur in the blockers, because `_next_boundary` skips attempted ends.
- MC4 fixture mapping: `_FIXTURE_CODES` equals the refusals that `OfflineXRoute.collect`, `validate_records` and `poll` raise at the review head.
- `blocking_attempt`: the owner (`polling/store.py:228-231`), MR2 (`monitoring_reads.py:783`), the display schema (`monitoring-display.mjs:112`, and `UNLABELLED_FIELDS`), the client (`monitoring.mjs:830`), the recording (`tests/client/monitoring-values.mjs`), `docs/local-review.md:528` and contract AC1/AC11/E20 all agree.
- Six AGENTS.md files touched; each `CLAUDE.md` is a relative symlink to `AGENTS.md` (also `src/smi_runtime`). Spot checks of their claims (`SENTENCES`, `TEXT_CODES`, inspector kinds `monitoring_window` and `monitoring_alert`, `m1:configure:` digest scope, `require_runnable`, `activation_id` pause) match the code. `src/smi_runtime/AGENTS.md:11` is decided and not reported.
- W02 absence phrases (`W02 is open`, `not enabled in the product`, `until W02`, `open decisions W01`): none in `docs`, `src`, `implementation-roadmap/README.md` or the decision 002. The remaining hits are planning snapshots (`implementation-sequence.md`, `gap-analysis.md`, `decisions/003`).
- `docs/user-guide.md` labels (**Market monitoring**, **Save topic revision**, **Collect bounded offline window**, **No baseline**, **Assess volume**, **Assess possible quality controversy**, **Activate/Pause periodic collection**, **Periodic X polling**, **Next**, **First page**) are equal to EN catalog texts.
- `docs/client-review-checklist.md` S20 proof names: each of the 10 is a test name in `tests/client/monitoring*.test.mjs`.
- The MR limits in `docs/local-review.md` (MR3/MR4/MR5 limit 1–100, MR7 limit 1–50, MR1 50 topics and 50 policies, MR9 50) are equal to `_limited(...)`, `snapshot.py` and `MonitoringStore`.
- `smi_runtime/codes.py` (C7): `ALERT_DETECT_REFUSAL_CODES` keeps the same 7 strings, taken from `smi_monitoring.alerts.codes`.
- `node tools/check_client.mjs`: pass, 3,326 keys. `node --test tests/client/monitoring*.test.mjs`: 75 pass, 0 fail (`probes-L4/node-monitoring.log`).
