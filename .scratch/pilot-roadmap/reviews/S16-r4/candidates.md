# S16 round 4 candidates

Review HEAD: e136adcb47dc3afbbabfe52225034bebf21822d4. Product range: b1220cd785d158629ebc7ef236ce2ce43a1cfae5..2e0c487b13eeca1bd3e6eccd774b096fc528952c.
Five independent claims remain after merge; no duplicate claims were found. None is on the staged decided/known list without new evidence. Verification supplied no NOT FIXED/PARTIAL finding. No votes are included in this file.

| ID | Lens | Tag | Proposed severity | PRE-EXISTING |
|---|---|---|---|---|
| C1 | L1 | spec-intent | MINOR | no |
| C2 | L1 | spec-intent | MINOR | no |
| C3 | L2 | hostile-input | MINOR | yes |
| C4 | L3 | composition-order | MAJOR | no |
| C5 | L4 | registry-drift | MINOR | no |

Baseline details are in baseline-checks.md. L1 clarified that CR subject textarea normalization retained a visible separator and the original reducer value; no additional confirmed query-erasure instance was omitted.

---

# C1 — S16 round 4 candidate

Lens(es): L1
Tag: spec-intent
Proposed severity: MINOR
PRE-EXISTING: no
Baseline check: `git show b1220cd785d158629ebc7ef236ce2ce43a1cfae5:<path>`; Baseline schedule_views.py:23-31 used a JSON textarea; query CR/LF were escaped JSON characters. The new single-line per-query input is absent at baseline.
Decided-list check: not a listed decided/known claim; new evidence is described below.

## S16-R4-L1-1 — The query control hides accepted line breaks

- **Class:** spec-intent; text-unicode (C1); test-gap.
- **Severity:** MINOR. Rare **real** input, produced by DC1 on real PostgreSQL; no SQL tampering.
- **Location:** `src/smi_review/static/client/discovery.mjs:299` (assignment at lines 301–302; editing at line 303).
- **Expected:** Contract AC11, “Field round trip”: “each keyword row shows `key`, `query` and `subject_ids`” and “A field keeps its stored value until the user edits that field.” The schedule-document definition accepts any nonblank query of 1–500 code points. AC7/E08 require the literal query to remain the occurrence scope. A query containing a line separator is therefore accepted text that this form must show faithfully.
- **Actual:** Every query uses a native single-line `<input>`. Its value sanitization removes U+000A and U+000D when the stored query is assigned. Thus three distinct stored queries, `aster\nreview`, `aster\rreview`, and `aster\r\nreview`, all visibly become `asterreview`. The reducer still retains the exact stored query until an edit; this is initially a visible-control mismatch, not an immediate database rewrite. Appending `!` in the displayed control then sends the edit as `asterreview!`, because the field has already lost the separator. The existing E97 client test uses a DOM stub and an edge-space query, so it does not exercise native input sanitization.
- **All instances found:** every keyword row’s `query` control, for LF, CR, and CRLF. The `key` control shares the element construction, but the owner key grammar excludes these characters, so it is not an additional reachable instance.
- **Reproduction:** `L1-artifacts/test_native_producer.py::test_native_fields_have_real_producers` submits all three queries through DC1, then writes the real DR1 body to `L1-artifacts/native-real-read.json`. The native Chrome probe imports the real `discovery.mjs` and `i18n.mjs` and renders that saved body. Run:

  ```sh
  bash /Users/makinarocks/smi-h2/outputs/review/700055619f034636a857eefb634630e0/dispatches/S16-r4-review/L1-artifacts/run-native-fields.sh
  ```

  Literal first output line (also in `L1-artifacts/native-results.txt`):

  ```json
  {"case":"native","storedTimezone":"UTC","shownTimezone":"UTC","timezoneSelectedIndex":592,"timezoneDisabled":true,"storedQueries":["aster\nreview","aster\rreview","aster\r\nreview"],"shownQueries":["asterreview","asterreview","asterreview"],"retainedQueries":["aster\nreview","aster\rreview","aster\r\nreview"],"firstQueryAfterAppending":"asterreview!"}
  ```


## Producer evidence

The database slot was granted by the lead and released immediately after this single focused managed run:

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests uv run --locked python -m pytest -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/700055619f034636a857eefb634630e0/dispatches/S16-r4-review/L1-artifacts/pytest-temp -q -s /Users/makinarocks/smi-h2/outputs/review/700055619f034636a857eefb634630e0/dispatches/S16-r4-review/L1-artifacts/test_native_producer.py
```

Sanitized literal result (`L1-artifacts/producer-summary.txt`):

```text
DC1 native-text save: saved DR1 document unchanged: True
.Owner configure Factory; DR1 stored timezone: Factory offered: False
2 passed, 3 warnings in 1.57s
```

Additional focused check: `node --test tests/client/discovery.test.mjs` — 26 tests, 26 passed, 0 failed (`L1-artifacts/discovery-node.log`). Browser DOM captures are `L1-artifacts/native-real-dom.html` and `L1-artifacts/factory-real-dom.html`; reusable extraction is `L1-artifacts/extract-native-results.py`. `git status --short` stayed empty. The full suite and credential-bearing staged full-suite log were not opened or rerun.

---

# C2 — S16 round 4 candidate

Lens(es): L1
Tag: spec-intent
Proposed severity: MINOR
PRE-EXISTING: no
Baseline check: `git show b1220cd785d158629ebc7ef236ce2ce43a1cfae5:<path>`; Baseline schedule_views.py:23-25 used a text input containing the stored timezone, including Factory. The new closed select is absent at baseline.
Decided-list check: not a listed decided/known claim; new evidence is described below.

## S16-R4-L1-2 — A valid legacy timezone is blank in the settings form

- **Class:** spec-intent; behaviour-change (C6.5); test-gap.
- **Severity:** MINOR. Rare **real** legacy input, produced through the trusted public `ScheduledDiscovery.configure` recovery interface; no SQL tampering.
- **Location:** `src/smi_review/static/client/discovery.mjs:277` (options at line 278, value assignment at line 283).
- **Expected:** The contract schedule-document/timezone definition and E103 explicitly retain schedules whose stored timezone is outside `ACCOUNTING_TIMEZONES`, using `Factory` as the concrete example. AC11’s field-round-trip rule keeps a stored field’s value until its edit. AC13 P13 puts the accounting timezone in the settings form. E109/AC10 define the separate UTC fallback for displayed timestamps; they do not discard the stored settings value.
- **Actual:** The timezone select creates options only from `accounting_timezones`, which deliberately excludes `Factory`, then sets `.value = 'Factory'`. Native Chrome gives `selectedIndex === -1` and `.value === ''`. Since version ≥ 1 also disables the select, the operator sees a blank, disabled accounting-timezone field even though the real DR1 document and reducer retain `Factory`. The native behavior is not modeled by the current DOM-stub test for E109.
- **All instances found:** the single settings timezone select, for every valid retained timezone absent from the closed list. `Factory` is verified end to end. The installed owner validator also accepts `utc` and `asia/seoul` on this case-insensitive platform while both are absent from the list; the same select construction blanks them. These are the already documented legacy spelling class, not a new acceptance request for DC1 version 0.
- **Reproduction:** `L1-artifacts/test_native_producer.py::test_legacy_factory_has_real_producer` configures `Factory` through the owner and writes the real DR1 body to `L1-artifacts/factory-real-read.json`. Run the same browser command above. Literal second output line:

  ```json
  {"case":"factory","storedTimezone":"Factory","shownTimezone":"","timezoneSelectedIndex":-1,"timezoneDisabled":true,"storedQueries":["sunscreen review"],"shownQueries":["sunscreen review"],"retainedQueries":["sunscreen review"],"firstQueryAfterAppending":"sunscreen review!"}
  ```


## Producer evidence

The database slot was granted by the lead and released immediately after this single focused managed run:

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests uv run --locked python -m pytest -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/700055619f034636a857eefb634630e0/dispatches/S16-r4-review/L1-artifacts/pytest-temp -q -s /Users/makinarocks/smi-h2/outputs/review/700055619f034636a857eefb634630e0/dispatches/S16-r4-review/L1-artifacts/test_native_producer.py
```

Sanitized literal result (`L1-artifacts/producer-summary.txt`):

```text
DC1 native-text save: saved DR1 document unchanged: True
.Owner configure Factory; DR1 stored timezone: Factory offered: False
2 passed, 3 warnings in 1.57s
```

Additional focused check: `node --test tests/client/discovery.test.mjs` — 26 tests, 26 passed, 0 failed (`L1-artifacts/discovery-node.log`). Browser DOM captures are `L1-artifacts/native-real-dom.html` and `L1-artifacts/factory-real-dom.html`; reusable extraction is `L1-artifacts/extract-native-results.py`. `git status --short` stayed empty. The full suite and credential-bearing staged full-suite log were not opened or rerun.

---

# C3 — S16 round 4 candidate

Lens(es): L2
Tag: hostile-input
Proposed severity: MINOR
PRE-EXISTING: yes
Baseline check: `git show b1220cd785d158629ebc7ef236ce2ce43a1cfae5:<path>`; Baseline schedules/__init__.py:_occurrence already called self.tasks.read(task_id, actor). Baseline task/attempt/history loaders and allowance day-bound computation contain the same dependencies. The new damage-handling requirement does not make their existing failure new.
Decided-list check: not a listed decided/known claim; new evidence is described below.

# S16-R4-L2-1 — DR1 loses its entire response on damage in linked task fields that it does not display

- Class: `hostile-input` (C3.7, existing-owner loaders reached by a new read).
- Severity: **MINOR**. These cases require SQL tampering and are synthetic-only; no normal producer of these damaged values is claimed.
- Location: `src/smi_review/schedule_reads.py:215`, through `src/smi_tasks/schedules/__init__.py:440`. The new route requires a full `AcquisitionTasks.read` before projecting only `task_id`, `status`, and `outcome` at `schedule_reads.py:222`.
- Expected: contract AC14 says “DR1, DR2 and DR3 answer 200 when a stored value that they decode is damaged” and the other fields read normally. S16-Q7 requires field-level handling. Catalog C3.7 explicitly includes existing owner loaders on the read path. AC1 needs only the three task summary fields, all of which remain intact in these probes.
- Actual: one damaged, undisplayed field of the linked task, attempt, or history aborts DR1 with HTTP 503 and reason null. Settings, allowance, configuration history, and intact occurrence/task summary values are all lost from the response. The schedule-specific tolerant loader does not cover this dependency. Restoring each field restores HTTP 200.
- New evidence: this is not the previously decided damaged schedule-document, route-authority, or allowance class. The SQL targets are the linked task's existing owner tables reached by the new DR1, rather than the schedule/runtime columns already covered by E24–E28/E98. None of these instances is listed in the supplied decided/known-issues inputs.

## Reproduction

From the review source worktree, run the checked-in probe artifact through the managed wrapper (obtain the lead's DB slot first):

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/700055619f034636a857eefb634630e0/dispatches/S16-r4-review/l2-artifacts/uv-cache /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python /Users/makinarocks/smi-h2/outputs/review/700055619f034636a857eefb634630e0/dispatches/S16-r4-review/l2-artifacts/probe_task_edges.py
```

The probe makes a disposable schema using the real repository fixture; saves and ticks through `ScheduledDiscovery`; calls the real `/api/v1/schedules` router using `Api(app_for(...))`; then runs one fixture task through `OfflineTaskWorker` to create the attempt and history using simulated external I/O. SQL changes one field at a time and restores it before the next case. No live provider call, schema alteration, or source edit is used.

Literal child output, managed run `review-20261220102646-18796` (exit 0; safe copy in `l2-artifacts/probe_task_edges.stdout.txt`):

```text
DR1 baseline: {"status": 200, "kind": "read", "reason": null}
acquisition_tasks.submitted_at=infinity: {"status": 503, "kind": "error", "reason": null}
acquisition_tasks.finished_at=infinity: {"status": 503, "kind": "error", "reason": null}
acquisition_tasks.scope.schedule.accounting_day=9999-12-31: {"status": 503, "kind": "error", "reason": null}
acquisition_tasks.scope.schedule.accounting_day=0001-01-01: {"status": 503, "kind": "error", "reason": null}
fixture worker outcome: usable_update
DR1 worker baseline: {"status": 200, "kind": "read", "reason": null}
fixture rows: attempts=1, history=1
acquisition_attempts.started_at=infinity: {"status": 503, "kind": "error", "reason": null}
acquisition_attempts.finished_at=infinity: {"status": 503, "kind": "error", "reason": null}
discovery_history.decided_at=infinity: {"status": 503, "kind": "error", "reason": null}
discovery_history.completed_at=infinity: {"status": 503, "kind": "error", "reason": null}
discovery_history.query_scope=5000-digit integer: {"status": 503, "kind": "error", "reason": null}
discovery_history.retrieval_context=5000-digit integer: {"status": 503, "kind": "error", "reason": null}
discovery_history.policy=5000-digit integer: {"status": 503, "kind": "error", "reason": null}
discovery_history.failure=5000-digit integer: {"status": 503, "kind": "error", "reason": null}
discovery_history.support=5000-digit integer: {"status": 503, "kind": "error", "reason": null}
discovery_history.usable_publication_ids=5000-digit integer: {"status": 503, "kind": "error", "reason": null}
DR1 restored: {"status": 200, "kind": "read", "reason": null}
```

## Every confirmed instance of this class

1. `acquisition_tasks.submitted_at` and `finished_at`: the full task `SELECT *` at `src/smi_tasks/store.py:636` still asks the driver to decode timestamptz `infinity`.
2. `acquisition_attempts.started_at` and `finished_at`: the full attempt read at `src/smi_tasks/store.py:649` has the same problem.
3. `discovery_history.decided_at` and `completed_at`: the history `SELECT *` at `src/smi_tasks/discovery/history.py:144` has the same problem (even `completed_at`, which that owner does not project).
4. `discovery_history.query_scope`, `retrieval_context`, `policy`, `failure`, `support`, and `usable_publication_ids`: that same plain history read decodes each jsonb with the driver default. A SQL-stored 5,000-digit integer raises before the D1 projection can run.
5. `acquisition_tasks.scope.schedule.accounting_day`: exact ISO dates `9999-12-31` and `0001-01-01` pass `_accounting_day`, then the linked-task allowance fallback at `src/smi_tasks/schedules/allowance.py:124`–`:125` overflows while computing the UTC day bounds (the schedule's accounting zone in the probe is `Asia/Seoul`).

---

# C4 — S16 round 4 candidate

Lens(es): L3
Tag: composition-order
Proposed severity: MAJOR
PRE-EXISTING: no
Baseline check: `git show b1220cd785d158629ebc7ef236ce2ce43a1cfae5:<path>`; The baseline has no discovery.mjs or schedule-form.mjs. schedule_views.py used separate native POST forms, without this retained client conflict/uncertain state composition.
Decided-list check: not a listed decided/known claim; new evidence is described below.

# S16-R4-L3-1 — Save-conflict recovery stays enabled during an unknown command result

- Class: composition-order (C2.9: save-conflict recovery × uncertain activation/tick).
- Severity: MAJOR.
- Locations: `src/smi_review/static/client/discovery.mjs:222` (renders the conflict actions independently of `form.uncertain`); `src/smi_review/static/client/schedule-form.mjs:383` and `:389` (both recovery events start reads while uncertain).
- Expected: contract AC11 R3 says that while a command result is unknown, the screen offers only `discovery.command.checkSaved` and the exact resend; its successful check clears `uncertain` and applies R1. S16-G4 likewise requires only “check the saved state” plus the retained resend. The earlier save conflict must remain retained, but its recovery actions must not bypass that uncertain-command recovery.
- Actual: a save conflict is intentionally retained when the operator sends `activate`, `deactivate` or `tick`. If that command loses its response, `renderStatus` renders both the unknown-command controls and the enabled `loadCurrent`/`keepMine` buttons. Both buttons start another DR1 read. `loadCurrent` replaces the edited document and clears the conflict while the original command remains uncertain. The operator can therefore discard the conflict's unsaved edits through a recovery action which AC11 R3 says must not be offered in this state; this is not the check-saved path and it does not resolve the unknown result.
- Reachability: real user/network input, not synthetic damaged state. Start an ordinary offline schedule; edit the allowance; another tab moves the head; save gets the documented 409 conflict. Then activate or tick and lose that response. For deactivation, another tab first activates and the normal DR1 revalidation shows the live mode; deactivate and lose its response. No database tamper or unsupported input is needed. The probe uses the real API client, freshness controller, D1 module, translator and the repository DOM/clock fixtures over the same real-owner-shaped bodies used by `tests/client/discovery.test.mjs`.
- New evidence relative to decided findings: none of the decided/known claims covers conflict recovery composed with an uncertain later command. S16-R2-C2 concerns exact resending after edits; S16-R3-C1 concerns when the edited-since-send fact ends. This probe exercises enabled conflict controls in the actual mounted client while `uncertain` remains set.

Reproduction (source is read-only; script is under OUT):

```sh
node /Users/makinarocks/smi-h2/outputs/review/700055619f034636a857eefb634630e0/dispatches/S16-r4-review/L3-uncertain-recovery.mjs
```

Literal output:

```text
{"kind":"activate","recovery":"loadCurrent","enabled":true,"extraRead":1,"editedCap":60,"uncertain":"activate"}
{"kind":"activate","recovery":"keepMine","enabled":true,"extraRead":1,"editedCap":55,"uncertain":"activate"}
{"kind":"deactivate","recovery":"loadCurrent","enabled":true,"extraRead":1,"editedCap":60,"uncertain":"deactivate"}
{"kind":"deactivate","recovery":"keepMine","enabled":true,"extraRead":1,"editedCap":55,"uncertain":"deactivate"}
{"kind":"tick","recovery":"loadCurrent","enabled":true,"extraRead":1,"editedCap":60,"uncertain":"tick"}
{"kind":"tick","recovery":"keepMine","enabled":true,"extraRead":1,"editedCap":55,"uncertain":"tick"}
```

Every instance found: the two save-conflict actions (`loadCurrent`, `keepMine`) after each of `activate`, `deactivate` and `tick` becomes uncertain. `loadCurrent` changes the edited cap from 55 to the read's 60; `keepMine` keeps 55 but still exposes/executes the forbidden recovery and leaves the uncertainty unresolved. Both share the same independent rendering branch and reducer guards above. A new `save` clears the previous save conflict, so it does not leave this pair of controls.

Additional verification: `node --test tests/client/discovery.test.mjs` completed with 26 tests passed, 0 failed. Its existing E91/E108 lost-activation test starts without an existing conflict and therefore does not exercise this composition. Static tracing covered the schedule owner/allowance/runtime read changes and their existing callers against `git show b1220cd785d158629ebc7ef236ce2ce43a1cfae5:<path>`, plus tracked docs/roadmap searches for S16/D1, old schedule/save/activation flow prose and the documented bounds. No additional candidate is reported. No database test or full-suite rerun was performed. `git status --short` remained empty.

---

# C5 — S16 round 4 candidate

Lens(es): L4
Tag: registry-drift
Proposed severity: MINOR
PRE-EXISTING: no
Baseline check: `git show b1220cd785d158629ebc7ef236ce2ce43a1cfae5:<path>`; Baseline contracts.py:111-112 already called parse_time and could emit this reason, but baseline schedule_views.py:40 displayed the stored refusal reason directly. It had no new D1 schema/catalog map that hides this known reason behind an unknown fallback.
Decided-list check: not a listed decided/known claim; new evidence is described below.

# S16-R4-L4-1 — A route-snapshot refusal is absent from the D1 reason catalog

- Class: `registry-drift` (C5.1, C5.6).
- Severity: **MINOR**. Real, rare operator input: a previously valid live manifest is edited to contain a parseable ISO expiry without an offset. This needs no database tampering or fabricated owner result.
- Primary location: `src/smi_review/static/client/catalogs.mjs:5492` (`DISCOVERY_OCCURRENCE_REASON_TEXT`).
- Producer: `src/smi_tasks/contracts.py:111` calls `smi_ingestion.adapters.local.parse_time`; `src/smi_ingestion/adapters/local.py:19` emits `timestamp_requires_timezone`. `AcquisitionTasks.scheduled_live_authority` forwards the code at `src/smi_tasks/store.py:238`; a due tick retains it as the refused occurrence reason at `src/smi_tasks/schedules/__init__.py:517`.

**Expected.** Contract E40 requires EN and KO catalog text for every occurrence refusal emitted by functions reached from `submit_scheduled`/the route snapshot. AC8 requires the catalog text of `live_authority.reason` for an out-of-date live authority. C5.1/C5.6 require agreement between the complete emitter set and the display map. An installed producer code must receive its own reason text; the fallback is for an unknown stored/future code.

**Actual.** The real route snapshot emits `timestamp_requires_timezone`, but the D1 map has no entry and neither locale has its D1 text. Both the live-authority explanation and the retained refusal explanation show only `Unknown value` / `알 수 없는 값`. The committed owner-set check misses this because `occurrence_refusals()` builds its call table only from `smi_tasks/store.py`, `smi_tasks/contracts.py` and `smi_tasks/schedules/__init__.py` (`tests/test_discovery_display.py:110`), so its traversal stops before the imported `parse_time` emitter.

**Reproduction.** Obtain the lead DB slot, then run from the pinned review source:

```sh
PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/700055619f034636a857eefb634630e0/dispatches/S16-r4-review/l4-uv-cache /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python /Users/makinarocks/smi-h2/outputs/review/700055619f034636a857eefb634630e0/dispatches/S16-r4-review/l4-registry-probe.py
node /Users/makinarocks/smi-h2/outputs/review/700055619f034636a857eefb634630e0/dispatches/S16-r4-review/l4-catalog-probe.mjs
```

The Python probe uses the existing real PostgreSQL fixture and public DC1/DC2/DC3/DR1 handlers; it saves and activates a valid live route, edits only its OUT-owned manifest to add `policy.expires_at = "2026-12-31T00:00:00"`, then reads/ticks/reads. It forbids external HTTP. Managed run `review-20261220103313-23078` exited 0. Literal product output:

```text
{"saved": "saved", "activation": "activated"}
{"DR1_http": 200, "live_authority": {"state": "out_of_date", "reason": "timestamp_requires_timezone"}}
{"DC3_status": "acknowledged", "occurrences": [{"status": "refused", "reason": "timestamp_requires_timezone", "task": null}]}
```

The Node probe renders these real results through the actual schema/function used by the screen. Literal output (also retained in `l4-catalog-probe.txt`):

```text
{"reason":"timestamp_requires_timezone","mapped":false}
{"locale":"en","live_authority_reason":"Unknown value","occurrence_reason":"Unknown value"}
{"locale":"ko","live_authority_reason":"알 수 없는 값","occurrence_reason":"알 수 없는 값"}
```

**Every instance found.** One missing producer code, affecting both EN and KO in both `DISCOVERY_DISPLAY.schedule.live_authority.reason` (`catalogs.mjs:6070`, rendered at `discovery.mjs:361`) and `DISCOVERY_DISPLAY.schedule.occurrences.*.reason` (`catalogs.mjs:6076`, rendered at `discovery.mjs:466`). The incomplete producer-set traversal at `tests/test_discovery_display.py:110` leaves both instances undetected. `git grep -n timestamp_requires_timezone -- src tests docs implementation-roadmap` finds its existing ingestion emitters but no D1 map/catalog entry. None of the claims disclosed in the staged decided/known inputs names this code omission; the previously accepted S16-R3-C6 concerns missing authority **fields**, not a missing emitted refusal **code**.

Other completed L4 probes: inspected S16 public adapter/owner/documentation changes; literal-searched each of 358 codes across 27 D1 maps using `git grep`; verified all 47 tracked AGENTS/CLAUDE pairs are relative `CLAUDE.md -> AGENTS.md` symlinks. Evidence: `l4-registry-literal-audit.json`. The existing Node discovery/display tests pass (34/34; `l4-node-tests.log`) despite this omission. Known doc/refusal-order/hard-coded-limit claims were excluded. Source remains unchanged. No full suite was rerun.
