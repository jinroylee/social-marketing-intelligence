# S24 round 1 candidates

Base: b552ca933045fb33e94901b95754d109acc3104d. Review HEAD: 60598d0d49bd9dda7d0ff3929e288d3c1369aa3a. Five candidates after merging three duplicate reports into C1. No votes are included. Three synthetic damage candidates are capped at MINOR; two documentation candidates use real tracked input. One PRE-EXISTING class is tagged, with its new S24 instance identified. None was dropped as decided; new evidence for older-owned files is stated per candidate.

# C1 — Damaged judgments retain a not_assessable comparison

Lenses: L1, L2, L3. Tags: spec-intent, test-gap, hostile-input, composition-order. Proposed severity: MINOR. PRE-EXISTING: no.
Merged sources: S24-R1-L1-1, S24-R1-L2-2, S24-R1-L3-1. Reproduction below retained verbatim from L3; the other probes additionally cover non-list and boolean-item damage. All are synthetic-only corruption of producer-backed rows.
Lead base check: `git show b552ca933045fb33e94901b95754d109acc3104d:src/smi_monitoring/semantic/shift/store.py` reports the path absent at base. Not on the decided list; G30 defines the required damage result, without waiving this combined case.


- Class: composition-order
- Severity: MINOR
- Location: `src/smi_monitoring/semantic/shift/store.py:492-493`
- Expected: AC8 requires a damaged judgment item, or a list failing membership/coverage, to give the unreadable marker, null coding and `comparison.state = withheld` for a pair. S24-G30 explicitly requires `withheld` for a failing stored list. This applies to a successfully coded pair whose result limitation was `language_mix_incomparable`, too.
- Actual: `_comparison` returns `not_assessable` solely from the saved outcome before considering usability. A producer-backed succeeded/not_assessable language-mix pair with one missing judgment or an invalid attitude code reads through real MR8 as `usable: false`, null coding, but comparison `not_assessable`. The old computed classification takes precedence over the damage rule. The existing E63/E143 tests damage only the successful possible-shift example, so they do not exercise this combination.
- Input classification: the windows and the saved assessment are real public-owner products; the subsequent corruption is synthetic SQL injection of the AC8 damage cases. Synthetic-only reproduction; severity capped at MINOR.
- Instances: the single `_comparison` branch affects every pair with saved outcome `not_assessable`, including the three result limitations `coded_sample_below_minimum`, `coding_unresolved_limit_exceeded` and `language_mix_incomparable`, when its judgments later fail the AC8 item/list checks. Public owner `assessment` and MR8 use this same branch; history comparison metadata also maps this returned state through `_point_comparison`.
- Base: the shift package does not exist at `b552ca933045fb33e94901b95754d109acc3104d`; not pre-existing. Not on the decided-finding list.

Reproduction file: `OUT/test_l3_composition_probe.py`. Exact command (DB slot granted by lead, then released):

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/makinarocks/smi-h2/sources/review/1283e6ff60764d8e83bb0f3fe990d73c/tree/src:/Users/makinarocks/smi-h2/sources/review/1283e6ff60764d8e83bb0f3fe990d73c/tree/tests uv run --locked python -m pytest -p no:cacheprovider -q -s --basetemp=/Users/makinarocks/smi-h2/outputs/review/1283e6ff60764d8e83bb0f3fe990d73c/dispatches/S24-r1-review/l3-tmp /Users/makinarocks/smi-h2/outputs/review/1283e6ff60764d8e83bb0f3fe990d73c/dispatches/S24-r1-review/test_l3_composition_probe.py
```

Literal output (run `review-20261228052426-7602`, stdout retained under the generation's `runs/`):

```text
{"coding": {"baseline": null, "detection": null}, "comparison": {"baseline_window_id": "bf8b02ae-3bfe-45b1-810f-9f61a7fb842e", "change_points": null, "direction": null, "state": "not_assessable"}, "damage": "missing_judgment", "outcome": "not_assessable", "status": "succeeded", "usable": false}
F{"coding": {"baseline": null, "detection": null}, "comparison": {"baseline_window_id": "153c6660-fac3-492f-915c-cdb2d4bde88d", "change_points": null, "direction": null, "state": "not_assessable"}, "damage": "invalid_code", "outcome": "not_assessable", "status": "succeeded", "usable": false}
E       AssertionError: assert 'not_assessable' == 'withheld'
2 failed, 2 warnings in 1.94s
```



---

# C2 — Unreadable method metadata is filtered out of history

Lens: L1. Tags: spec-intent, test-gap, hostile-input, composition-order. Proposed severity: MINOR. PRE-EXISTING: no.
Source: S24-R1-L1-2. Lead base check: `git show b552ca933045fb33e94901b95754d109acc3104d:src/smi_monitoring/semantic/shift/store.py` reports the path absent at base. New evidence beyond G27/G28: a damaged method field other than definition/version combined with a readable differing definition/version.


- Class: `spec-intent`, `test-gap` (C3.7 stored damage, C6.9 filter composition).
- Severity: MINOR. Reproduction input: **synthetic** SQL damage to a method document originally produced by `SemanticShift.assess`.
- Location: `src/smi_monitoring/semantic/shift/store.py:534` (filter use at line 558).
- Expected: Contract AC12 includes a finished assessment as a candidate when its method document cannot be read, independently of the normal version/definition equality branch. An unreadable method candidate yields `assessment_not_usable`, rather than `not_assessed`. Only an **intact** different version or definition is excluded. AC8 independently requires a damaged method to make the assessment unusable.
- Actual: `_candidate` detects only a non-object/unbounded method, an unreadable version type, or an unreadable definition. If another required method field is missing or damaged while version and definition remain readable, it applies the normal equality filter. A different version or definition then discards the damaged assessment completely. A public direct assessment read correctly reports unusable, while public history points report it as never assessed.
- Reproduction: `probe_l1.py::test_damaged_method_history_candidate[version]` and `[definition]`. Save fixture G normally under V1/D, remove `method.name` with SQL, and read history using (a) LIVE_PAGE/D, or (b) V1 with `minimum_change_points=38`. Public `owner.assessment` and `owner.points` yield:

```text
damaged_method_history_version: {"direct_usable": false, "value": null, "reason": "not_assessed"}
damaged_method_history_definition: {"direct_usable": false, "value": null, "reason": "not_assessed"}
E       AssertionError: assert 'not_assessed' == 'assessment_not_usable'
```

- All instances: The single `_candidate` filter affects both mismatched readable version and mismatched valid definition. It ignores damage in every method field outside `version` and `definition`: `name`, `vocabulary`, `schema_version`, `prompt_version`, `prompt_digest`, `validator_version`, `unresolved_limit_counts`, `significance`, `uncertainty`, `input_limit`, and `context_byte_limit`, plus unexpected extra keys. The public `_read` recognizes such method documents as unreadable through `method_readable`; `_candidate` does not use that full condition. No second filter for this owner was found.
- Decided list: Not previously decided. S24-G27/G28 cover the intact equality rule and unreadable pinned definitions; this supplies new evidence for a damaged required method field alongside readable but differing version/definition.




The lead granted the DB slot again for exactly the same focused batch. `uv run --locked python` selected the managed review environment (the pytest warning paths identify `/Users/makinarocks/smi-h2/environments/review/1283e6ff60764d8e83bb0f3fe990d73c/lib/python3.14/`). Source bytecode and pytest caches were disabled; temporary test files stayed under OUT. Command:

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/makinarocks/smi-h2/sources/review/1283e6ff60764d8e83bb0f3fe990d73c/tree/src:/Users/makinarocks/smi-h2/sources/review/1283e6ff60764d8e83bb0f3fe990d73c/tree/tests uv run --locked python -m pytest -p conftest -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/1283e6ff60764d8e83bb0f3fe990d73c/dispatches/S24-r1-review/l1-db-tmp-compliant /Users/makinarocks/smi-h2/outputs/review/1283e6ff60764d8e83bb0f3fe990d73c/dispatches/S24-r1-review/probe_l1.py -q -s
```

Literal diagnostic output and final result:

```text
damage_of_not_assessable_non_list: {"judgments_damaged": true, "usable": false, "comparison": "not_assessable", "purged": false}
Fdamage_of_not_assessable_missing_member: {"judgments_damaged": true, "usable": false, "comparison": "not_assessable", "purged": false}
Fdamaged_method_history_version: {"direct_usable": false, "value": null, "reason": "not_assessed"}
Fdamaged_method_history_definition: {"direct_usable": false, "value": null, "reason": "not_assessed"}
4 failed, 2 warnings in 2.54s
```

The same four probe assertions failed with the same actual and expected values recorded above. Exit code 1. Compliant run log: `/Users/makinarocks/smi-h2/outputs/review/1283e6ff60764d8e83bb0f3fe990d73c/runs/review-20261228052706-10381/stdout.log`. The DB slot was released after completion. Findings and scope are unchanged.


---

# C3 — Null recorded time breaks the shift assessment list

Lens: L2. Tags: hostile-input, PRE-EXISTING. Proposed severity: MINOR. PRE-EXISTING: yes (class); the new S24 instance is the reported location.
Source: S24-R1-L2-1. Lead base checks with `git show b552ca933045fb33e94901b95754d109acc3104d:<path>`: monitoring_reads.py already concatenates `row['position'] + '.' + row['assessment_id']`; semantic/store.py and engagement/store.py already return epoch-extracted positions without a NULL fallback. Their table instances therefore contain the same failure pattern at base. The shift package/table did not exist at base. This candidate asks only about the new shift instance; no findings are proposed against the older S23 owner or S21/S22/S26 files. The new real-MR7 reproduction supplies S24-specific evidence. Not decided.


- Class: `hostile-input` (C3.7, stored time).
- Severity: MINOR. Reproduction input is synthetic: a real assessment is produced through `SemanticShift.assess`, then SQL drops the time column's NOT NULL constraint and stores NULL, following the contract's E142 fault-DDL convention.
- Location: `src/smi_monitoring/semantic/shift/store.py:609` (returned at line 615); the returned null position reaches `src/smi_review/monitoring_reads.py:1128`.
- Expected: AC8 requires a typed stored column, including a time, that cannot be read to give a marker or null in its own key, and states: "No such value gives a 503." MR7 must retain the readable assessment fields.
- Actual: NULL `recorded_at` gives a null SQL `position`. MR7 concatenates that value with `'.'` and the assessment ID and returns HTTP 503 `unavailable`, whereas MR8 of the same row returns 200. This is a page failure caused by one stored leaf.
- Every instance found: the new semantic-shift `page()` builds its position from `recorded_at` without a null fallback. This affects MR7 with `method=semantic_shift`, with or without a topic filter; the detail read does not fail.

Reproduction file: `l2_probe.py::test_null_recorded_time`. It creates the windows with `RecentMonitoring.poll` and the assessment with the real owner, then runs:

```sql
ALTER TABLE monitoring_semantic_shift_assessments ALTER COLUMN recorded_at DROP NOT NULL;
UPDATE monitoring_semantic_shift_assessments SET recorded_at=NULL;
```

Command (managed DB slot granted by the lead):

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -s -q /Users/makinarocks/smi-h2/outputs/review/1283e6ff60764d8e83bb0f3fe990d73c/dispatches/S24-r1-review/l2_probe.py --basetemp=/Users/makinarocks/smi-h2/outputs/review/1283e6ff60764d8e83bb0f3fe990d73c/dispatches/S24-r1-review/l2-tmp
```

Literal output, in `runs/review-20261228052451-8327/stdout.log`:

```text
.NULL_RECORDED_AT /assessments/semantic_shift/ef5a0b9e-0884-461f-b245-c12cf862bd23 200 None
NULL_RECORDED_AT /assessments?method=semantic_shift 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
```



---

# C4 — History guidance still says the installed shift series has no method

Lens: L3. Tag: doc-drift. Proposed severity: MINOR. PRE-EXISTING: no.
Source: S24-R1-L3-2. Lead base check: `git show b552ca933045fb33e94901b95754d109acc3104d:src/smi_monitoring/history/AGENTS.md` contains the same sentence, accurate before S24. New evidence for this older S21/S23-owned file: the S24 app.py registration and the new S24 paragraph make that current guidance false at the review head. No decided finding waives this contradiction.


- Class: doc-drift (stale prose)
- Severity: MINOR
- Location: `src/smi_monitoring/history/AGENTS.md:15`
- Expected: AC12 installs `coded_negative_share` when the shift definition is configured; AC16 requires the history AGENTS guidance to describe the contract's current interface and invariants. Harness C4.3 requires a touched section's old-mode rule to name its version or exception.
- Actual: the active guidance still says “`coded_negative_share` has no method.” This was true at the base, but S24 installs and registers its method. The new paragraph at line 17 describes registration, leaving two contradictory statements in the same section. The older sentence has no unconfigured-owner qualification.
- Input classification: real tracked guidance and the documented configured-application path.
- Instances: one stale `has no method` statement in tracked `docs`, `src` and `implementation-roadmap`. `CLAUDE.md` is its sibling symlink and therefore shows the same content.
- Base: this sentence was accurate at the base; its drift is introduced by shipping the method. Not on the decided-finding list.

Reproduction:

```sh
git grep -n -F 'coded_negative_share` has no method' -- docs src implementation-roadmap
git grep -n -F "self.history.register('coded_negative_share'" -- src/smi_review/app.py
```

Literal output:

```text
src/smi_monitoring/history/AGENTS.md:15:The installed registered series is `matched_age_likes` (S23): `ReviewApp` registers it with the version `PRODUCT_METHOD_VERSION` of `smi_monitoring.engagement`, the unit `likes` and `read_points = EngagementAlerts.points`, only when the engagement owner is configured. Otherwise it stays `unavailable` with `method_not_installed`. `coded_negative_share` has no method. This owner does not import the engagement owner, and `POINT_REASONS` does not change.
src/smi_review/app.py:122:            self.history.register('coded_negative_share', shift.PRODUCT_METHOD_VERSION, self.semantic_shift.points, unit='percent')
```



---

# C5 — Current context ADR still states two retained alert methods

Lens: L4. Tag: doc-drift. Proposed severity: MINOR. PRE-EXISTING: no.
Source: S24-R1-L4-1. Lead base checks: `git show b552ca933045fb33e94901b95754d109acc3104d:docs/adr/0021-pinned-local-alert-context.md` shows the same accepted/current sentence; `git show b552ca933045fb33e94901b95754d109acc3104d:src/smi_review/investigation_reads.py` has only volume and controversy. Thus accurate at base. New evidence for this older S22 interface documentation is the newly supported semantic_shift context kind and public M2 method. Not on decided list.


- Class: `doc-drift` (C4.3, C4.8)
- Severity: MINOR
- Location: `docs/adr/0021-pinned-local-alert-context.md:5`
- Expected: S24-Q11 / contract AC11 install `semantic_shift` as the third context/M2 alert method. The repository documentation rule requires architecture/interface documentation to match the implementation; C4.8 specifically includes ADRs that the ticket makes false. The currently accepted context ADR must describe three retained alert methods, or explicitly scope its old two-method statement to the earlier implementation.
- Actual: ADR 0021 has `Status: accepted` at line 3 and says, in the present tense, "An alert investigation composes one of the two retained alert methods with one bounded literal query." There are now three. `src/smi_monitoring/context/store.py:42` defines three `AlertKind` values; its real dispatch at line 109 includes `semantic_shift`, and `src/smi_review/investigation_reads.py:56` maps three public methods. The context owner still directs maintainers to this ADR (`src/smi_monitoring/context/AGENTS.md:3`), and the installed context documentation links it (`docs/monitoring.md:606`).
- Input classification: **real**. This is the tracked accepted ADR and the production context/M2 method registry, not a fabricated stored value.
- New evidence / decided list: this ADR-count inconsistency is not on S24-decided.md. It was accurate at the ticket base (two M2 methods) and becomes false with the S24 third method; it is not a pre-existing defect.
- Reproduction command (no database or provider):

  ```sh
  python -B /Users/makinarocks/smi-h2/outputs/review/1283e6ff60764d8e83bb0f3fe990d73c/dispatches/S24-r1-review/probe-L4-adr-count.py
  ```

  Literal output:

  ```text
  ADR status: Status: accepted
  ADR first sentence: An alert investigation composes one of the two retained alert methods with one bounded literal query.
  Base investigation methods: volume, controversy ; count = 2
  HEAD investigation methods: volume, controversy, semantic_shift ; count = 3
  Newly unsupported ADR count: True
  ```

- All instances found: the unqualified accepted-ADR two-method claim at `docs/adr/0021-pinned-local-alert-context.md:5`. The S23-specific history paragraphs and the sentences referring specifically to volume plus controversy were also inspected; they are not counted as additional instances of this unqualified current-interface claim.

