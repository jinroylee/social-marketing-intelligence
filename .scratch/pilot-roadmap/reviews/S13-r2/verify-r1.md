# S13 round 2 — verification of round 1 corrections

## Identity and scope

- Source: `/Users/makinarocks/smi-h2/sources/review/c06d67952f1b4571b8bdd09ddbe0b74a/tree`.
- Activation: `pwd` returned that path; `git rev-parse HEAD` returned `002bcebdc835ec1d2fae9ffcf1732b44b90a9a22`; `git branch --show-current` returned an empty line (detached HEAD).
- `git diff --stat 4f7940209f9f HEAD -- src tests tools docs pyproject.toml implementation-roadmap` returned nothing. The pinned source has the requested product code.
- Inspected correction range `1e7657256b4d83e5c49fd5e3a3b8215c13fd42fd..4f7940209f9f` and relevant reader/owner implementations in the full `4499aa6f0cb1b8f15847295e998d1f7ce03073a2..4f7940209f9f` product range. Baseline owner code was read with `git show`, without checkout/worktree creation.
- Inputs: staged spec/contract E01–E84/constraints/accepted/decided/neutral summaries/check records/full-suite log, harness REVIEW/catalog, and the selected H2 operational inputs. No implementor report, answer, vote, validator or holdout material was read. No other agent report was read.
- Source remained read-only; final `git status --porcelain` was empty. Probes, JSON evidence and copied logs are beside this report. Managed wrapper run outputs are in the generation's `runs/` directory. The first focused run used pytest's temporary directory; it has been relocated to `focused-test-tmp/` beside this report. Subsequent runs explicitly set `--basetemp` under this directory.
- The full suite was **not rerun**. Staged check records are valid/source-unchanged records that stop at the guard, with Python/Node stages not run. The separately staged full-suite log ends `6301 passed in 5909.94s (1:38:29)`; supplied neutral evidence says Node 132 passed. The focused failures below are stated independently of that broad evidence.

## Result by accepted finding

| Accepted ID | Result | Original severity | Evidence |
|---|---|---|---|
| C1 | **FIXED** | MINOR | `status.py:204–209,302`: raw SQL JSON type decides unreadable progress before phase projection. Original seven-case regression passed: string/list/number/bool unreadable, object retained, JSON null and `{}` fallback retained. Whole-column matrix also returns 200 for all progress shapes. Owner read behavior is unchanged. |
| C2, contract/docs only | **FIXED** | MINOR / decided PRODUCT DECISION | Staged contract AC1 explicitly says identity is retained only while its event is retained. `docs/tasks.md:773` and `src/smi_tasks/AGENTS.md:38` say the same, with no new identity schema. This verifies the binding R1-C2 decision, not the superseded never-replay-after-retention proposal. |
| C3 | **FIXED** | MINOR | `status.py:192–194` checks string before interpretation-status membership; original wrong-list/object HTTP tests passed. `store.py:646–648` also guards the prepared-publication status membership instance. Wrong interpretation-container recovery failures below belong to C5's loader/shape class, not a remaining unchecked status membership. |
| C4 | **FIXED** | MINOR | `progress.py:78–80` validates `kind` before membership. All three projections call it: TR2 execution owner, TR4 producer and resumed_by. Original resumed_by and helper regressions passed. Regexes/set membership inventory below found no remaining native stored-value unhashable membership in the named modules. |
| C5 | **PARTIAL** | **MINOR**, retained | Original scope/schedule/supplementation/progress-phase fixes and E29 control passed; 144 completed-state whole-column probes returned 200. **Prepared-publication recovery still uses a normal JSON decoder and unchecked coverage/interpretation shapes; 18/19 coverage cases give 503. Nested wrong-type supplementation ID-list members give 400.** See V-C5-A/B. Four existing depth tests also fail in this managed runtime; reported separately below. |
| C6 | **PARTIAL** | **MINOR**, retained | Shared `closed_scope` fixes the original slash-URL/path/prose and wrong-type examples; original all-key regressions passed. **The identifier regex still permits standard `mailto:` URLs, and a real admitted operator route version is echoed in TR2 and TR4. Unclosed `scope_version` also echoes SQL-tampered paths/URLs/prose in both reads.** See V-C6-A/B. |
| C7 | **FIXED** | MINOR | `current.py:49–63,118–135` splits by occurrence of each observation and keeps answers keyed by exact pair. Original two-derivation regression and real 10,001/10,000 controls passed. Independent two-observation/two-derivation case passed with calls 3+2 and correct stored display order. Supplemental 10,000-pair batching property passed. |

**Unresolved accepted finding IDs: 2 (C5, C6), both original MINOR.** These are partial corrections, not new higher-severity versions of the accepted findings. This verifier does not vote or decide whether known issues are corrected in round 2.

## Reproducible unresolved product cases

### V-C5-A — prepared-publication recovery bypasses tolerant row decoding

- Tag: hostile-input; original C5 **MINOR**; input **synthetic** (documented SQL-tamper class, not a producer's valid stored shape). PRE-EXISTING owner defect: **yes**, the corresponding `read_committed_publication` decoder and unchecked `task_coverage.get`/interpretation indexing exist at ticket base `4499aa6`.
- Head locations: `src/smi_tasks/store.py:572–579,620–635`; public entry callers `status.py:284` and `lineage/__init__.py:67`.
- Expected: G20, AC4, AC6, AC13: wrong-type stored coverage reads empty/unreadable; both TR2/TR4 HTTP 200.
- Reproduction: start with F13 producer task and run worker to publication. Apply these literal SQL statements (parameters are the produced task ID):

```sql
UPDATE acquisition_tasks SET status='publishing',outcome=NULL,finished_at=NULL,
 progress='{"phase":"publication_prepared"}'::jsonb WHERE id=%s;
UPDATE acquisition_tasks SET coverage='null'::jsonb WHERE id=%s;
```

Then call `tasks.read(task_id,HUMAN)` and HTTP `GET /api/v1/tasks/{id}` / `GET /api/v1/tasks/{id}/lineage?synthetic=true`.

Literal representative result from `prepared-recovery-matrix.json`:

```json
{"coverage":"null","owner":"AttributeError: 'NoneType' object has no attribute 'get'","TR2":{"status":503,"error":{"code":"unavailable","phase":"request","retry_kind":"same-read","next_action":"retry-read","reason":null}},"TR4":{"status":503,"error":{"code":"unavailable","phase":"request","retry_kind":"same-read","next_action":"retry-read","reason":null}}}
```

All instances reproduced in this branch: null, list, number, boolean, string, 20,000-character string, depth 5,000 and 10,000 lists, positive/negative 4,300-digit integers, positive/negative 5,000-digit integers, positive/negative 10**400, and 1e400 coverage; nonempty list/string `coverage.interpretation`; partial object `{"interpretation":{"status":"prepared"}}`. The empty coverage object is the one returning control. Integers of 5,000 digits fail in the normal driver JSON decoder (`ValueError: Exceeds the limit (4300 digits) ...`); other cases fail on `.get`/indexing. Both prepared phase names enter this same branch; the HTTP matrix ran `publication_prepared`, while the alternate `interpretation_prepared` branch is verified structurally, not rerun.

Full replay: `test_verify_r1_probes.py::test_prepared_recovery_loader_matrix`; exact command below. Full outputs: `prepared-recovery-matrix.json`, `independent-matrices-first.log`.

### V-C5-B — nested supplementation wrong types pass the shallow guard

- Tag: hostile-input; original C5 **MINOR**; input **synthetic**. PRE-EXISTING owner defect: **yes**; baseline constructed `SupportReference` from unchecked stored member fields too.
- Head locations: `src/smi_tasks/store.py:58–61,587–591`; `src/smi_ingestion/support/reader.py:44–59` enforces canonical IDs and rejects these values.
- Expected: G20/AC13 wrong-type support entries are skipped or empty; both new reads HTTP 200.
- Reproduction: use the valid real F13 prepared support entry `s`, change just `s['assertion_ids']` to `[null]` (or its metric counterpart), and write `supplementation={"support":[s]}` with `UPDATE acquisition_tasks SET supplementation=%s::jsonb WHERE id=%s`.
- Actual representative output: `owner="EvidenceError: invalid_support_reference"`; TR2 and TR4 each HTTP **400**, `error.code="invalid_request"`, `retry_kind="new-human-request"`, `next_action="new-request"`, `reason=null`.
- All wrong-member instances: each of `assertion_ids` and `metric_ids` containing null, list, object, number, boolean or invalid string (`"x"`); all 12 give 400. Top-level wrong observation/derivation types and wrong non-list assertion/metric fields are successfully skipped by the new guard. Invalid string observation/derivation IDs also give 400; an empty assertion list with no metrics is rejected. These latter malformed-value controls are additional shape evidence, not necessary to establish the wrong-member-type defect.
- `metric_ids=[]` with otherwise valid synthetic support is a **valid-shape control**, not a wrong-type finding: it gives `synthetic_evidence_excluded` because this existing owner call defaults synthetic visibility off. Do not count that row as evidence for the C5 wrong-type defect.
- Full replay: `test_verify_r1_probes.py::test_supplementation_nested_wrong_types`; output `supplementation-nested-matrix.json` (36 rows) and `independent-matrices-first.log`.

### V-C6-A — identifier shape still admits a URL in closed scope metadata

- Tag: hostile-input / behavior-change; original C6 **MINOR**. Input **real**, a rare admitted operator configuration: `OfflineRoute.validate` accepts any nonblank version of at most 100 characters (`contracts.py:69–71`). No SQL tamper is needed. PRE-EXISTING public defect: **no** (TR2/TR4 are new; the permissive identifier projection is introduced in the correction range).
- Head locations: `src/smi_tasks/status.py:87,90–91,127–134`; TR4 reuses it at `lineage/current.py:84–88`.
- Expected: accepted C6 and R1-C56/AC7 say closed metadata outside the three free-text keys must not hold a URL; an invalid value reads null.
- Literal producer reproduction, in the F13 fixture:

```python
from dataclasses import replace
from smi_tasks import AcquisitionTasks
configured = AcquisitionTasks(tasks.db,
    route=replace(tasks.route, version='mailto:secret@example.com'),
    authority=tasks.authority)
task_id = configured.submit_campaign(campaign['campaign_id'], HUMAN,
    brief_id=campaign['brief_id'], purpose='url-version', request_id='url-version')['task_id']
```

- Actual: both HTTP reads return **200** and `route_version: "mailto:secret@example.com"` in TR2 `scope` and TR4 `authority`. `mailto:` is an absolute URL scheme; `:` and `@` both pass `_IDENTIFIER`.
- Class-wide instances of the same permissive predicate: `route_version`, `coverage_profile`, each `subject_ids`, `platforms`, `unsearched_platforms` member, `discovery.subject_ids`, `schedule.keyword_key` and `schedule.operator_id`. Their use of the same predicate is verified statically; only `route_version` was exercised through the real producer/HTTP path. Original `route` enum, UUID, digest, integer, date and ordinary slash-URL/path/prose filters work.
- Replay: `test_verify_r1_probes.py::test_c6_url_in_operator_route_version`; output `c6-route-version-url.json`, `supplemental-first.log`.

### V-C6-B — the adjacent public scope-version scalar remains an owner copy

- Tag: hostile-input; original C6 **MINOR**; input **synthetic**. PRE-EXISTING public defect: **no** (new S13 reads).
- Head locations: `src/smi_tasks/status.py:289`; `src/smi_tasks/lineage/current.py:87` retains non-scope authority keys, including the `scope_version` copied in `lineage/__init__.py:70`.
- SQL `UPDATE acquisition_tasks SET scope_version=%s WHERE id=%s` with each literal `secret /srv/private.json`, `https://provider.invalid/secret`, `private caption` gives HTTP 200 and echoes the entire value in TR2.scope_version and TR4.authority.scope_version. These are outside AC7's three free-text exemptions. This is the unclosed owner-to-public copy instance adjacent to the now-closed scope keys.
- Output: `scalar-schema-and-public-copies.json`. The same file records initiator IDs: those text values are explicitly permitted by the contract's definition of a known actor, so **do not count the actor rows as an unresolved finding**. Failure phase/code path/URL/prose rows are safely nulled/mapped and not echoed.

## Four existing focused-test failures (separate from the product reproductions)

Managed run `review-20261210065844-94476`: **4 failed, 58 passed, 133 deselected in 189.57s**. Existing test failures:

1. `tests/test_task_status.py:395`, `test_e71_a_coverage_value_of_a_wrong_type_is_unreadable_and_the_reads_return[nested-depth-10000]`: expected the whole historical coverage unreadable; actual `{'requested_inputs': None}`.
2. `tests/test_task_status.py:422`, `test_e71_attempt_json_columns_of_a_wrong_type_read_as_empty[depth-10000-publication_support]`: expected None; actual nested list.
3. Same test/line, `[depth-10000-phases]`: expected []; actual nested list.
4. Same test/line, `[depth-10000-resumed_by]`: expected []; actual nested list.

Exact literal result: `4 failed, 58 passed, 133 deselected, 1 warning in 189.57s (0:03:09)`.

These tests depend on depth 10,000 failing the JSON decoder. In this managed Python 3.14 environment the JSON decoder can return those lists, so `_list_or` keeps them and the nested coverage field becomes null. They reproduce as **test failures**; they do **not independently demonstrate a failed HTTP response**, since each test stops before that later assertion. The independent whole-column matrix confirms 200 for these whole-column deep lists. They are **synthetic** tamper cases. The failed test oracle/decoder portability is recorded for lead triage, without converting it into a higher-severity C5 claim. The first run's `Unknown config option: cache_dir` warning resulted from my use of `-p no:cacheprovider`; it is not a product diagnostic.

Full literal tracebacks are copied in `focused-correction-tests.log`. The staged full-suite result remains the supplied broad regression evidence; this focused contradiction is neither hidden nor treated as a full-suite rerun.

## Coverage inventory and verification limits

- **Every task/attempt JSON column on the new reads:** `acquisition_tasks.scope`, `limits`, `coverage`, `progress`, `execution_actor`, `supplementation`; `acquisition_attempts.phases`, `resumed_by`, `publication_support`. The actual database schema/type inventory is in `scalar-schema-and-public-copies.json`. Each column was SQL-tampered with null, [], {}, 5, true, `"x"`, 20,000-character string, depth 5,000/10,000 lists, positive/negative 4,300/5,000-digit integers, positive/negative 10**400, and 1e400; **144 cases, 288 HTTP reads, all completed-state HTTP 200**. `whole-column-matrix.json` stores every result.
- **Nested scalar projections:** 280 pure checks cover every `_FORMS`, `_DISCOVERY_FORMS`, `_SCHEDULE_FORMS` validator with null/list/object/number/bool/path/URL/prose/nested list; count controls include negative/above-JSON-safe/bool/float/huge-string. Known actor kinds, interpretation statuses and support pair IDs also get wrong types. `pure-shape-matrix.json` is the successful final result. Initial pure-probe assertions incorrectly rejected valid integer versions and `[None]` list fallbacks; those were verifier-oracle errors, corrected in the final probe, **not product findings**.
- **Native scalar columns:** UUIDs, integers and timestamptz are enforced by PostgreSQL native column types; closed origin/status/outcome/actor-kind values also have schema checks. JSON list/object/bool values cannot be stored as native values of the wrong SQL type without changing the schema. Text fields remain text for any stored spelling. Failure phase/code text tampers are sanitized; `scope_version` and explicitly permitted known actor IDs are documented above. I did not remove native types or schema constraints to fabricate wrong Python scalar types.
- **Closed-set/regex inventory:** `status.page_query` validates request types; `_member`, `_identifier`, `_hex64`, `_interpretation`, `_coverage`, `_progress` guard stored JSON scalar types. `_waiting` uses `runnable.waiting_code`, which returns string/None after SQL type checks. `status` terminal/failure-phase checks and `progress.state`/`event_code` receive schema-enforced text columns; `known_actor`/`failure_code` validate JSON/string inputs. TR4 `_pairs`, `_attempt` and interpretation-ID deduplication validate IDs/phase strings before membership or hashing. `_attempt`'s source tuple set receives native text source columns; their text-content policy is a separate owner-copy question. No unchecked non-string set/regex use remains in the named S13 modules for the accepted C3/C4 class.
- **Owner-to-public values:** TR2 scope and TR4 scope-derived authority share `closed_scope`; original all-key slash-path/URL/prose tests passed. Other copied values were inspected: proposal approval, initiator/producer/resumed_by, `scope_version`, discovery history, allowance, supplementation, run source identifiers and waiting/count summaries. The decided list expressly excludes the earlier supplementation status/reason, discovery history and allowance shapes from round-1 correction scope; these were not reopened here. Arbitrary actor-ID text follows the explicit known-actor definition. The remaining closed-metadata URL and scope-version cases are reproduced above. Proposal-approval and every source-owner table's malformed JSON were **not independently SQL-tampered**; no claim of exhaustive testing of those separate owners is made.
- **C7 all-item behavior:** existing real-owner test `test_e78_two_derivations_of_one_observation_are_two_items` passed. Independent real observations/derivations test uses interleaved `[old A, first, current B, old B, current A]`: support_count 5, restricted 2, visible 3, display `[first,current B,current A]`, call sizes `[3,2]`; `c7-multiple-observations.json` records the actual calls and body. Existing real-observation test checks 10,001 total pairs with first 100 checked (98 visible/2 restricted) and 10,000 total pairs all checked in one call; passed. Supplemental pure 10,000 pairs across five observations require 2,000 calls, each observation unique within each call, all pairs accounted for. The combined **>10,000 total plus multiple derivations in the first 100** cross-product was checked by code composition (`checked=items[:100]` before `_calls`), not a separate real-database 10,001-derivation fixture. Multi-call frontier hashing/earliest check-time code was inspected; no clock race or nonempty multi-owner expiry cross-product was separately injected.
- **Valid-data controls:** original C1 object/null/empty controls; untampered E29 literal owner read; original C6 owner equality control; real publication/support control cases all passed. No owner API or validity port was changed by this review.

## Exact commands and output artifacts

All database commands used this prefix, serially, with no concurrent test job:

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review --
```

The argument list following the prefix for each run:

```sh
uv run --locked python -m pytest -q -p no:cacheprovider tests/test_task_status.py tests/test_task_reads_http.py tests/test_task_lineage_support.py -k 'non_object_progress or wrong_type or wrong_type_schedule or untampered_task_read or known_actor or tampered_scope or every_closed_scope or two_derivations or above_10000'
```

Run `review-20261210065844-94476`; copied log `focused-correction-tests.log`.

```sh
uv run --locked python -m pytest -q -s --basetemp=/Users/makinarocks/smi-h2/outputs/review/c06d67952f1b4571b8bdd09ddbe0b74a/dispatches/S13-r2-review/pytest-tmp /Users/makinarocks/smi-h2/outputs/review/c06d67952f1b4571b8bdd09ddbe0b74a/dispatches/S13-r2-review/test_verify_r1_probes.py
```

Run `review-20261210070242-95598`; `3 failed, 2 passed, 1 warning in 41.29s`. Two failures are the reproduced C5 classes; one was the initial pure-probe oracle error described above. Copied log `independent-matrices-first.log`.

```sh
uv run --locked python -m pytest -q -c /Users/makinarocks/smi-h2/sources/review/c06d67952f1b4571b8bdd09ddbe0b74a/tree/pyproject.toml --basetemp=/Users/makinarocks/smi-h2/outputs/review/c06d67952f1b4571b8bdd09ddbe0b74a/dispatches/S13-r2-review/pytest-supplement /Users/makinarocks/smi-h2/outputs/review/c06d67952f1b4571b8bdd09ddbe0b74a/dispatches/S13-r2-review/test_verify_r1_probes.py -k 'closed_scope_shape or c6_url or stored_scalar'
```

Run `review-20261210070444-96350`; `2 failed, 1 passed, 4 deselected in 10.52s`. One is the real C6 URL reproduction; one was the second pure-probe oracle error. Copied log `supplemental-first.log`.

```sh
uv run --locked python -m pytest -q -c /Users/makinarocks/smi-h2/sources/review/c06d67952f1b4571b8bdd09ddbe0b74a/tree/pyproject.toml --basetemp=/Users/makinarocks/smi-h2/outputs/review/c06d67952f1b4571b8bdd09ddbe0b74a/dispatches/S13-r2-review/pytest-supplement-final /Users/makinarocks/smi-h2/outputs/review/c06d67952f1b4571b8bdd09ddbe0b74a/dispatches/S13-r2-review/test_verify_r1_probes.py -k 'closed_scope_shape or stored_scalar'
```

Run `review-20261210070514-96769`; **2 passed, 5 deselected in 9.30s**. Corrected pure oracles and scalar per-case resets are in the final replayable probe. Copied log `supplemental-final.log`.

Managed output directory template: `/Users/makinarocks/smi-h2/outputs/review/c06d67952f1b4571b8bdd09ddbe0b74a/runs/<run-id>/stdout.log`. The final wrapper result states `cleanup.probe_locks_released=true`. **DB lease is released; no further DB commands are pending or planned by this verifier.**
