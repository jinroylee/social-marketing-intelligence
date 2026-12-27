# S22 round 1 candidates

Review head: `dfd355e439dc01bfb38fd7c86be80a96e655f7fc`.
Baseline: `1ca76ac785fa34728de4768471ac0b3a241f5586`; S22 branch: `a5e01948`.
Four independent full-lane hunters completed. Four candidates remain, with distinct causes: timestamp decoding, structured policy reference, recent dependency loss/damage grouping, and screen-state documentation. No duplicate candidate requires an additional ID. C3 retains the independently reproduced recent-dependency evidence and its explicit interpretation caveat; the decided KB-member GF3/GF4 case is not re-reported.

Counts: MINOR 4; MAJOR 0; BLOCKER 0. PRE-EXISTING 1 (C1).
Tags: hostile-input 2; spec-intent 1; test-gap 1; composition-order 1; behaviour-change 1; doc-drift 1. Tags overlap.

This file contains candidate evidence only. Votes are recorded separately in `claude-votes.md`.

# C1 — S22-R1-L1-1 — Stored timestamp decode errors escape the S22 damage paths

- Lens(es): L1
- Tag: hostile-input (C3.7); spec-intent; test-gap
- Proposed severity: MINOR
- Real-or-synthetic input: SYNTHETIC stored damage on owner-produced records
- PRE-EXISTING: YES
- Baseline verification: Baseline context/store.py:97–98 directly calls KnowledgeQueries.read/statuses without a damage boundary. Baseline promotion/store.py:68 directly calls KnowledgePublications.read. Baseline app.py:180–182 converts psycopg.Error from the old investigation GET and promotion POST into HTTP 503. Therefore the underlying stored-timestamp decoding defect is PRE-EXISTING, while S22 introduces IR2/IC2 and explicitly requires controlled damage handling. Source checked with git show 1ca76ac785fa34728de4768471ac0b3a241f5586:<path>; no baseline checkout or execution.
- Decided-list disposition: retained with the new evidence described below; no known-limit check failure is being re-reported.

## Candidate evidence (reproduction commands and literal outputs preserved)

# S22-R1-L1-1 — Stored timestamp decode errors escape the S22 damage paths

- Class: C3.7 hostile-input; spec-intent; test-gap.
- Severity: **MINOR**. The affected records are made by real owners, but setting their timestamps to `infinity` requires SQL corruption; the reproduction input is **synthetic**.
- Locations: `src/smi_monitoring/context/store.py:205`; `src/smi_monitoring/promotion/store.py:114`. The read error becomes 503 at `src/smi_review/investigation_reads.py:371`.
- Expected: approved contract AC8 says a damaged stored value never produces 500 or 503, and the other fields stay. AC4 says a value that the knowledge owner cannot decode gives the knowledge unreadable marker and `explanation_state: unreadable` when there is no lost support. AC6 requires a damaged stored value of the publication of a selected capture promoted earlier to refuse new IC2 with 409 `monitoring_state_unreadable`, with no row written. C3.7 specifically includes timestamps outside Python's range and every loader on the read path.
- Actual: the new `_knowledge` and `_published` boundaries handle Python decoding/shape exceptions but omit the PostgreSQL driver's timestamp decoding failure. IR2 returns 503 `unavailable` with retry `same-read`. A new IC2 selecting an already promoted capture returns 503 `unavailable` with retry `unknown-external-response`.
- All reproduced instances: IR2 fails for `source_observations.captured_at`, `source_observations.source_as_of`, `source_observations.ingested_at`, `derivations.created_at`, `knowledge_publications.published_at`, and `knowledge_query_results.queried_at`. IC2 fails for the first five fields of its existing publication. Each field was tested separately. The investigation/promotion/capture/publication/query rows were created by `volume_case`, `kb_account`, `promotion_case` and the normal M2 command owners before the one timestamp was corrupted. No manual row assembled the owner state.
- Decided-list status: this is new timestamp evidence, rather than the decided GF3/GF4 damaged-policy/lost-support case or the JSON-only E133 case.

Reproduction tests: `L1/test_l1_probe.py::test_existing_publication_damaged_time` (five parameters) and `L1/test_l1_probe.py::test_ir2_damaged_time` (six parameters). Full literal output: `L1/db-times-stdout.log`; wrapper receipt: `L1/db-times.log`.

Command used (the managed wrapper selects the review database and external virtual environment):

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/makinarocks/smi-h2/sources/review/520c6e8315b549c89db4b708776d74e3/tree/src:/Users/makinarocks/smi-h2/sources/review/520c6e8315b549c89db4b708776d74e3/tree/tests uv run --locked python -B -m pytest -p no:cacheprovider --rootdir=/Users/makinarocks/smi-h2/outputs/review/520c6e8315b549c89db4b708776d74e3/dispatches/S22-r1-review/L1 --basetemp=/Users/makinarocks/smi-h2/outputs/review/520c6e8315b549c89db4b708776d74e3/dispatches/S22-r1-review/L1/tmp2 -q -s /Users/makinarocks/smi-h2/outputs/review/520c6e8315b549c89db4b708776d74e3/dispatches/S22-r1-review/L1/test_l1_probe.py
```

Literal representative output (the log contains each field):

```text
prior_publication_infinity_time source_observations ingested_at 503 {'code': 'unavailable', 'phase': 'command', 'retry_kind': 'unknown-external-response', 'next_action': 'inspect', 'reason': None}
ir2_infinity_time source_observations ingested_at 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
ir2_infinity_time knowledge_query_results queried_at 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
```


---

# C2 — S22-R1-L2-1 — a structured stored policy reference crashes the new damage predicate

- Lens(es): L2
- Tag: hostile-input (C3.7)
- Proposed severity: MINOR
- Real-or-synthetic input: SYNTHETIC stored damage on owner-produced records
- PRE-EXISTING: NO
- Baseline verification: Baseline recent/documents.py has no window_damaged predicate. Baseline recent/snapshot.py:65–72 rejects non-string policy IDs before dictionary lookup; window uses that guarded policy/permission path, and _use:244–246 first calls policy. The unvalidated set construction at current recent/documents.py:124–125 is new in S22. Source checked with git show 1ca76ac785fa34728de4768471ac0b3a241f5586:<path>; no baseline checkout or execution.
- Decided-list disposition: retained with the new evidence described below; no known-limit check failure is being re-reported.

## Candidate evidence (reproduction commands and literal outputs preserved)

## S22-R1-L2-1 — a structured stored policy reference crashes the new damage predicate

- Class: `hostile-input` (C3.7).
- Severity: **MINOR**. Input is **synthetic stored damage**: the real recent owner produces the topic revision, windows, captures and alert, then the probe changes the stored revision's `source_policy_id` to `{}` or `[]` with SQL. Neither value is produced by the documented configuration writer.
- Location: `src/smi_monitoring/recent/documents.py:124` (the set spans lines 124–125). This predicate is new in S22; it is absent at base `1ca76ac785fa34728de4768471ac0b3a241f5586`.
- Expected: contract AC8: “A damaged stored value never gives 500 or 503. The field shows the unreadable marker, and the other fields stay.” AC1 requires IR1 to remain HTTP 200 with damage; AC4 requires IR2 to remain readable with explanation state `unreadable` for damage alone and no stored withheld flag. AC2 and AC6 require a new command over a damaged window to give 409 `monitoring_state_unreadable`, with no row written. The contract definition includes a damaged topic configuration in the damaged-window predicate.
- Actual: `window_damaged` constructs a Python set containing the unvalidated JSON `source_policy_id`. `{}` and `[]` raise `TypeError: unhashable type` before `RecentSnapshot.policy` can reject their type. IR1, IR2, IC1 and IC2 all return HTTP 503 with reason null. Null, numeric and blank references correctly give reads 200 and commands 409, so the failure is specific to the structured forms.
- Instances: IR1 (`InvestigationReads.alert_investigations` → `AlertInvestigations.alert`), IR2 (`investigation` → `record` → `alert`), IC1 (`save` → `alert`), and IC2 (`promote_with_disposition` → `window_damaged`). The first three share `context/store.py:101`, and IC2 calls the predicate at `promotion/store.py:79`. The same predicate is used for both alert methods; the SQL-backed reproduction below exercises the volume path.
- Decided list: not listed; this is not a re-report of S22-GF3/GF4 or the agreed damaged-window semantics.

Reproduction file: `L2/test_stored.py`, test `test_policy_reference`. It uses `s22_support.volume_case` (real producer path) and saves a real investigation before tampering. The SQL is:

```sql
UPDATE monitoring_topic_revisions
SET document=jsonb_set(document,'{source_policy_id}',%s::jsonb)
```

The parameter is separately `"{}"` and `"[]"`. It then reads IR1 and the saved IR2 and sends new IC1 and IC2 requests through the real `ApiRouter` and `InvestigationReads` routes.

Command (run once, serially through the authorized managed wrapper):

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -m pytest -s -q -o pythonpath=tests -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/520c6e8315b549c89db4b708776d74e3/dispatches/S22-r1-review/L2/tmp /Users/makinarocks/smi-h2/outputs/review/520c6e8315b549c89db4b708776d74e3/dispatches/S22-r1-review/L2/test_stored.py
```

Literal output (the probe prints observations; it does not assert that these erroneous statuses are expected):

```text
policy-reference {} {'IR1': [503, None], 'IR2': [503, None], 'IC1': [503, None], 'IC2': [503, None]}
.policy-reference [] {'IR1': [503, None], 'IR2': [503, None], 'IC1': [503, None], 'IC2': [503, None]}
.policy-reference None {'IR1': [200, None], 'IR2': [200, None], 'IC1': [409, 'monitoring_state_unreadable'], 'IC2': [409, 'monitoring_state_unreadable']}
.policy-reference 0 {'IR1': [200, None], 'IR2': [200, None], 'IC1': [409, 'monitoring_state_unreadable'], 'IC2': [409, 'monitoring_state_unreadable']}
.policy-reference '' {'IR1': [200, None], 'IR2': [200, None], 'IC1': [409, 'monitoring_state_unreadable'], 'IC2': [409, 'monitoring_state_unreadable']}
.policy-reference 'offline-x' {'IR1': [200, None], 'IR2': [200, None], 'IC1': [200, None], 'IC2': [200, None]}
```

Full literal log: `L2/stored.log`; managed run `review-20261226051115-50086` (13 probe cases, 10.41 seconds). Database slot was released after this batch. The optional controversy-method extension was not run; its queued database request was canceled on the lead's instruction.


---

# C3 — S22-R1-L3-1

- Lens(es): L3
- Tag: composition-order; behaviour-change
- Proposed severity: MINOR
- Real-or-synthetic input: SYNTHETIC stored damage on owner-produced records
- PRE-EXISTING: NO
- Baseline verification: Baseline context/store.py:102–106 has no aggregate damaged guard: it derives withheld from the unavailable alert state and stores the flag. Current _alert_lost suppresses aggregate alert loss when alert damage is true. This is a new damage/loss grouping behavior; source checked with git show 1ca76ac785fa34728de4768471ac0b3a241f5586:src/smi_monitoring/context/store.py; no baseline checkout or execution.
- Decided-list disposition: retained with the new evidence described below; no known-limit check failure is being re-reported.

## Candidate evidence (reproduction commands and literal outputs preserved)

# S22-R1-L3-1

- Class: `composition-order` / `behaviour-change`.
- Proposed severity: **MINOR** (the reproduction needs an injected damaged stored value).
- Location: `src/smi_monitoring/context/store.py:107`, with the aggregate damage at line 101 and the decision/write at lines 250–261.
- Expected: AC4 first bullet says lost support of one or more original dependencies gives `withheld`; its second bullet and S22-G8 require the owner to store the flag also beside another damaged dependency. The definitions retain exact original window/capture dependencies, and E106 expressly covers a withdrawn alert window. A readable, publicly withdrawn capture must still establish its loss when a different capture cannot be decoded. The exception in AC4 avoids mistaking a damage-induced aggregate alert status for loss; the probe supplies an independent known withdrawal rather than relying on that status alone.
- Actual: `alert()` merges damage across every window into one boolean. `_alert_lost()` returns false for the entire alert whenever that boolean is true. `record()` does not inspect the other readable recent dependencies for loss. Both a withdrawn baseline beside a damaged detection capture and two different withdrawn/damaged detection captures produce `unreadable`, leave `explanation` null and keep `explanation_withheld` false.
- Interpretation caveat for the blind vote: AC4 also says that, when an alert window is damaged, its aggregate `current_support`/`usable` values are not lost support **of the alert**. If the intended unit of dependency is the entire alert including every window/capture, even where a separate readable native withdrawal is certain, this is a product decision rather than a defect. The evidence below separates those cases and does not infer loss merely from the damage-induced summary.
- Input classification: real alert, windows, investigation and native withdrawal are produced by public owners; the second capture's `body=5` is a synthetic SQL damage injection (the same damage form as E135). Synthetic-only severity is capped at MINOR.
- New evidence relative to decided points: this is recent support lost beside recent damage, without any KB damage or lost KB member. S22-GF3/GF4 address per-KB-member checking. Their test file covers damaged KB policies; this reproduction exercises the earlier aggregate recent-alert check.
- All instances found: the one `_alert_lost()` predicate feeds `record()` for both alert kinds. IR2 calls `record()`; the installed `AlertInvestigations.read()` and the result read of `investigate()` also use it. The probe executes IR2 for volume with loss in a different window and in a different capture of the same window. IC1's new-request damage-first refusal is explicitly specified and is not part of this finding.
- Base comparison: the baseline `context/store.py` `_read()` had no aggregate `damaged` guard; it treated the unavailable alert as lost and stored the flag. This suppression is introduced by S22. This source comparison was read with `git show 1ca76ac785fa34728de4768471ac0b3a241f5586:src/smi_monitoring/context/store.py`; no baseline checkout or run was made.

Reproduction file: `L3/test_alert_loss_damage.py`. Run from the managed review source:

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 uv run --locked pytest -c /Users/makinarocks/smi-h2/sources/review/520c6e8315b549c89db4b708776d74e3/tree/pyproject.toml -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/520c6e8315b549c89db4b708776d74e3/dispatches/S22-r1-review/L3/pytest-temp /Users/makinarocks/smi-h2/outputs/review/520c6e8315b549c89db4b708776d74e3/dispatches/S22-r1-review/L3/test_alert_loss_damage.py
```

Literal output (full output in `L3/loss-damage-pytest.log`, wrapper metadata in `L3/loss-damage.log`):

```text
baseline: current_support=unavailable explanation_state=unreadable stored_flag=False
Fdetection: current_support=unavailable explanation_state=unreadable stored_flag=False
F
E       AssertionError: assert 'unreadable' == 'withheld'
E         - withheld
E         + unreadable
FAILED ::test_readable_lost_capture_beside_damaged_capture[baseline] - Assert...
FAILED ::test_readable_lost_capture_beside_damaged_capture[detection] - Asser...
2 failed, 1 warning in 1.88s
```


---

# C4 — Screen-state documentation overstates source-free retention

- Lens(es): L4
- Tag: doc-drift (C4.1, C4.8)
- Proposed severity: MINOR
- Real-or-synthetic input: REAL recorded owner response from the tracked M2 fixture
- PRE-EXISTING: NO
- Baseline verification: git show 1ca76ac785fa34728de4768471ac0b3a241f5586:docs/local-review.md contains neither new sentence; its Selected monitoring promotion section instead says the server does not echo denied source bodies into forms. The S22 diff adds both whole-screen-state claims.
- Decided-list disposition: not decided; active documentation agreement is required by AC16 and E40.

## Candidate evidence (reproduction command and literal output preserved)

# S22-R1-L4-1 — documentation applies the reducer's source-free rule to the whole screen state

- Class: `doc-drift` (C4.1, C4.8).
- Severity: MINOR.
- Locations: `docs/local-review.md:829` and `docs/local-review.md:927`; actual storage at `src/smi_review/static/client/investigation.mjs:242` and `src/smi_review/static/client/investigation.mjs:741`.
- Expected: AC16 requires the active documentation to describe M2, and E40 checks absolute statements in the changed sections. AC11 R12 makes the **reducer** state source-free. AC10 separately defines the screen's `state` property as the reducer state, the applied answers and the label functions, and requires source values to leave that property after withholding. The documentation must preserve that distinction.
- Actual: line 829 says "The screen state holds IDs, codes, flags and numbers only"; line 927 says "The screen state holds IDs and codes only, never a source value." The screen stores the entire shown IR2 answer in `entry.data` and exposes it through `state.answers`, including the frozen wording and source-reference fields. These are governed values retained in screen memory while the lease holds. The new documentation's unconditional source-free claim is false; the narrower reducer claim would agree with both the implementation and AC10.
- Input realism: real recorded input, using `tests/fixtures/s22/m2.json` through the existing `mountedM2` harness; no invented response value or SQL damage is used in this reproduction.
- Reproduction:

  ```sh
  node /Users/makinarocks/smi-h2/outputs/review/520c6e8315b549c89db4b708776d74e3/dispatches/S22-r1-review/L4/probe-doc-state.mjs
  ```

  Literal output:

  ```text
  {"state":"shown","scope_text":"cushion","source_reference":"https://example.test/account/cushion-context"}
  ```

  The probe opens the existing recorded investigation, then reads `m.m2().state.answers["monitoring-investigation:<id>:plain"].data`.
- All instances in the S22 range: the two `docs/local-review.md` sentences above. The client AGENTS.md correctly distinguishes the reducer from the wider `state` property. This is not on the decided list.


---

