# S12 round 1 — Validator blind vote and correction instructions

- Role: validator · generation `4d111908c2c141bd859495b46f077364` · dispatch `S12-r1-validate`
- Activation: `pwd` = `/Users/makinarocks/smi-h2/sources/validator/4d111908c2c141bd859495b46f077364/tree`; `git rev-parse HEAD` = `1319fb516133bfeb9d09c196c51f544e5a0722e0` (equals pinned SHA); `git branch --show-current` = empty (detached HEAD).
- Scope: product diff `5460afe..0c9c029`. Inputs read: candidates.md, S12-spec, S12-contract, S12-constraints, S12-decided, both summaries, REVIEW.md, voter.md. No vote, hunt, plan-gate or isolation-list file was opened. I did not rerun the full suite (the record and log exist).
- Own reproductions (all written by me, outside the worktree, in the session scratchpad `/private/tmp/claude-501/s/591072208696/scratchpad/v/`):
  - DB probe `test_validator_probe.py` (8 tests over the real F12 producers, run through the managed wrapper; it loads the repository's `conftest` for the `stack` and clock fixtures). Command:
    `PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 <control>/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed validator -- uv run --locked --no-sync python -m pytest -c pyproject.toml -p conftest -p no:cacheprovider --basetemp <scratch>/v/tmp -s -q <scratch>/v/test_validator_probe.py`
    Managed run `validator-20261207203204-79707` (log: `/Users/makinarocks/smi-h2/outputs/validator/4d111908c2c141bd859495b46f077364/runs/validator-20261207203204-79707/stdout.log`): 8 passed (the probes print, they do not assert).
  - Node probes `url_probe.mjs` (C4) and `offer_probe.mjs` (C10) run with `node` from the worktree over the bundled client modules and the repository DOM fixtures.
- Severity rule that I applied (REVIEW.md scale): BLOCKER when an AC fails on the input that a normal journey produces; MAJOR when the AC or row fails on a real input that the contract covers but that is a caller error or a boundary value; MINOR for a rare hand-made input, a synthetic (SQL tamper) input, or doc drift.

Votes: 8 REAL (MAJOR: C1, C8, C9; MINOR: C4, C5, C6, C7, C10), 0 NOT REAL, 2 PRODUCT DECISION (C2, C3).

No two candidates have one root cause that needs a shared instruction. C5 and C6 are the same class (the AC5 stored-value rule is not applied on every S12 read path), but the layers and fixes are different. I give a separate instruction for each and a note in C6.

---

## C1 — R4 excludes `expected_head` from replay identity — **REAL, MAJOR** (own_repro: true)

Evidence (managed run above):
```text
C1 R4 X head 1: 200 {'status': 'prepared', 'comparison_id': '80f0f417-...'}
C1 R4 X head 1 again: 200 {'status': 'duplicate', 'comparison_id': '80f0f417-...'}
C1 R4 X head 2 (changed body): 200 {'status': 'duplicate', 'comparison_id': '80f0f417-...'} None
C1 rows changed: []
C1 control new request head 2: 409 {... 'reason': 'brief_version_conflict', 'expected_head': 2, 'current_head': 1}
```
Code: `Commands.compare` (`src/smi_review/decisions/commands.py:244-255`) skips its head check when `_replay` is true. `CampaignStore.prepare_current_comparison` hashes `brief_id`, method, `interpretation_id`, `include_synthetic` and `max_age_seconds` but no head (`src/smi_campaigns/store.py:362-371`). R2, R3, R5 and R6 owners all put the expected version in the digest (`store.py:105, 189, 437, 721`). R4 is the only one that does not.

Severity: AC2 says "The same `request_id` with a changed body gives 409 `conflict`, reason `*_request_conflict`". The Definitions make `expected_head` one of the four body keys. The input is real: a public `/api/v1` caller sends it, with no tamper. I grade it MAJOR, not BLOCKER. The bundled client keeps the heads with the handle, so a normal journey never sends this. No row changes, and the replay returns the comparison of the same target brief.

**CORRECTION INSTRUCTION (C1)**
- Behaviour to reach (binding: AC2 bullet 3 and the GF1 sentence "`duplicate` is only the same command with the same body"): an R4 whose `request_id` already holds a comparison of this campaign and whose `expected_head` differs from the original gives 409 `conflict`, reason `comparison_request_conflict`, with no row change. An exact replay stays 200 `duplicate` with the original `comparison_id`.
- Recommended implementation (non-binding): use an adapter-only check in `Commands.compare`. A new R4 is saved only when the sent head equals the current brief version, and the owner requires that the target brief row equals that version. The target `brief_id` is in the owner digest. So the original head equals the `version` of the target brief. After the owner returns `status == 'duplicate'`, compare `command['expected']` with `self._brief_version(command['brief_id'])` (it exists, `commands.py:303`; it calls `campaign_reads.read_brief`). When they differ, raise `campaign_fault(EvidenceError('comparison_request_conflict'))`. Do the check after the owner call, so that a changed target still gives the owner's own conflict first. Alternative (non-binding): add an optional expected-version key to the `prepare_current_comparison` digest only when the caller passes one, so that historical digests (nested `recommend` comparisons, frozen route) stay valid.
- Failing regression test to commit first: `tests/test_decisions_request_identity.py::test_gf1_r4_same_request_with_a_changed_expected_head_is_a_comparison_request_conflict`. Use the existing `journey` fixture and the `refused` and `snapshot` helpers. Input: R4 with request X, target = brief ID, `expected_head` 1, payload `{"interpretation_id": null}` → 200 `prepared`. Then the same body → 200 `duplicate` with the same ID (control). Then X with `expected_head` 2 → expected 409 `conflict`, reason `comparison_request_conflict`, `snapshot` before == after.
- Scope limits: R4 only. Do not change the R4 head check for new requests, the owner method's existing digest of stored rows, or R1–R3 and R5–R8. Do not add a schema change.

---

## C2 — A successful R7 does not claim its request ID — **PRODUCT DECISION** (own_repro: true)

Evidence (managed run above, F12-tiktok, fault seam `fail_calls` {1} `OSError`):
```text
C2 R5: 200 {'status': 'not_recorded', 'reason': None, 'task_id': None}
C2 R7 X: 200 {'disposition': {'status': 'submitted', 'reason': None, 'task_id': '7c59657f-...'}}
C2 R1 with X after R7 X: 200 {'status': 'created', 'campaign_id': 'e78f0e1f-...', ...} None
C2 count changes: {'campaign_briefs': (1, 2), 'campaigns': (1, 2)}
```
The behaviour reproduces, and `Commands.admit` documents it: "R7 records no request" (`commands.py:316-317`). The contract does not settle whether this is wrong:
- Reading A (defect): AC2 says "One request ID names one command in the workspace" and lists R7 with `shortlist_request_conflict`. So after an R7 that admitted, X must not be usable by R1.
- Reading B (intended): AC2 exempts R7 from the replay rule ("except R7 (AC9)"). AC9 says that R7 in every state other than `not_recorded` "returns 200 with the current disposition and changes nothing", so it cannot record its ID in those states. The disposition row is keyed by the shortlist (`campaign_discovery_requests.shortlist_id` PRIMARY KEY; `src/smi_tasks/schema.sql:120-130`) and has no request-ID column. "Interfaces touched" says "Tables: none added or changed". Under these rules R7 can hold an ID only by a schema change, and never in the "changes nothing" states. E76 tests only another command followed by R7.
The input is real but serial: a caller reuses an ID across two commands. The product owner must decide (1) whether R7 holds a request ID and (2) if yes, where it is stored, given the no-DDL rule.

**CORRECTION INSTRUCTION (C2), only if accepted as Reading A**
- Behaviour to reach: after an R7 with X that recorded an admission, every R1–R6 and R8 with X gives 409 `conflict` with the request-conflict reason of the command sent (AC2), before any head check, with no row change. An R7 that changes nothing (AC9) records nothing. Whether the identity is stored in a new column or table needs explicit owner approval (contract: "Tables: none added or changed"), and the data-model docs and ERD must change with it (AC17).
- Failing regression test to commit first: `tests/test_decisions_request_identity.py::test_gf1_r1_with_a_request_id_of_an_admitting_r7_is_a_campaign_request_conflict`. Input: F12-tiktok with `FaultyRoute(route, {1}, OSError())`; R1, R5 → `not_recorded`; R7 with X → `submitted`; R1 with X and a valid W1. Expected: 409 `conflict`, reason `campaign_request_conflict`, `counts` unchanged.
- Scope limits: R7 identity only. AC9 stays as it is (one admission, unchanged states). No change to the GF1 rules of other commands.

---

## C3 — Governed GET purges stored bodies and saved reasons — **PRODUCT DECISION** (own_repro: true)

Evidence (managed run above; normal F12; the test clock `verification_clock.advance(hours=2)` moves past the fixture policies' `expires_at` = clock + 1 h; no SQL tamper):
```text
C3 R5: 200 before advance {'bodies': 4, 'reasons': 4}
C3 R14 after expiry: 200 governed
C3 after GET {'bodies': 0, 'reasons': 0} tables changed: ['comparison_candidates', 'field_assertions', 'knowledge_assertions', 'shortlist_selections', 'source_observations'] row counts equal: True
```
New evidence: the GET also updates rows in the ingestion and knowledge owner tables (`source_observations`, `field_assertions`, `knowledge_assertions`), not only in the campaign tables. Row counts stay equal, so E40 ("row counts before = after") passes. The purge is at the ticket baseline (`git show 5460afe:src/smi_campaigns/store.py` `_purge` with its call in `read_comparison`).
- Reading A (defect): AC5 says "The read writes nothing and performs no assessment". An UPDATE is a write.
- Reading B (intended): the installed retention design is a synchronous purge on reads. `docs/campaigns.md:255` says "Cleanup is synchronous on public reads and commit checks", and `docs/campaigns.md:306` says "A retention withdrawal, expiry or revocation purges the stored ca…". The S10 inspector read (`read_candidate_evidence`) purges too (`docs/local-review.md:651`). E40 makes "writes nothing" concrete as row counts. Removing the purge from reads keeps data past its `can_retain` deadline until some other trigger runs. No such trigger exists in S12, and a new one is outside the contract.
The product owner must decide whether "writes nothing" excludes the owners' retention purge. It is a retention and policy question, not a correctness question I can decide.

**CORRECTION INSTRUCTION (C3), only if accepted as Reading A**
- Behaviour to reach: R13 and R14 (and every S12 GET) leave every table byte-identical (`decisions_support.snapshot` before == after), including after a retention expiry. The values are still withheld by `support_state` (AC11: `reason_state` `unavailable`, values null). The retention purge then needs a non-GET trigger (for example the next command or a trusted reconciliation operation). That trigger is new design, it needs owner approval, and it changes `docs/campaigns.md:255` and the owner AGENTS.md files.
- Failing regression test to commit first: `tests/test_decisions_governed.py::test_e40_governed_reads_write_nothing_after_retention_expiry`. Input: F12, R1, R5 deterministic, then `verification_clock.advance(hours=2)`. Expected: R14 and R13 return 200 `governed` with the expired items unavailable, and `snapshot(db)` before == after.
- Scope limits: this changes S04/S10 owner behaviour (`IngestedEvidence`/`KnowledgeQueries` status reads and `CampaignStore._purge`). Do not do it inside S12 without that approval.

---

## C4 — Malformed auxiliary screen IDs bypass the not-found guard — **REAL, MINOR** (own_repro: true)

Evidence (`node <scratch>/v/url_probe.mjs`, run in the worktree; real `mountDecisions`, every response 503):
```text
{"search":"?campaign=oops","calls":[],"notFound":false}
{"search":"?view=shortlist&shortlist=1111…&campaign=1111…&brief=oops","calls":["GET /api/v1/shortlists/1111…"],"notFound":false}
{"search":"?view=comparison&comparison=1111…&offer=oops","calls":["GET /api/v1/comparisons/1111…"],"notFound":false}
{"search":"?view=new-brief&campaign=oops","calls":[],"notFound":false}
{"search":"?view=shortlist&shortlist=oops","calls":[],"notFound":true}      (control)
```
Code: `readDecisionQuery` marks each bad key `'invalid'` (`decision-ui.mjs:20-30`). `open()` in `decisions.mjs:66-74` and each screen check only their own keys. A campaign value of `'invalid'` with no view returns null and shows nothing.

Severity: AC13 says "A value that is not a canonical UUID shows the not-found text without an API request". The input is real (typed in the address bar) but rare: `selectionSearch` never makes such a URL. So MINOR.

**CORRECTION INSTRUCTION (C4)**
- Behaviour to reach (binding: AC13 sentence above): when any of `campaign`, `brief`, `interpretation`, `comparison`, `shortlist` or `offer` is not a canonical UUID (the `'invalid'` value of `readDecisionQuery`), the decisions region shows `[data-view-state="not-found"]` with `VIEW_STATE_TEXT['not-found']` and sends no API request, for every `view` and for no `view`. Recommended (non-binding): one guard at the start of `open(next)` in `src/smi_review/static/client/decisions.mjs` over `DECISION_KEYS` (exported by `decision-ui.mjs`).
- Failing regression test to commit first: `tests/client/decisions.test.mjs`, test "every malformed decision ID shows not-found without a request". Use the file's `setup` and `settle`. Inputs: `?campaign=oops`, `?view=new-brief&campaign=oops`, `?campaign=${C}&brief=oops`, `?view=shortlist&campaign=${C}&shortlist=${S}&brief=oops`, `?view=comparison&comparison=${X}&offer=oops`, `?view=offer&offer=${E}&shortlist=oops`, `?view=interpretation&campaign=${C}&brief=${B}&comparison=oops`, `?view=edit-brief&campaign=${C}&offer=oops`. Expected for each: the not-found node is present and `calls` is empty.
- Scope limits: client routing only. Do not change `readDecisionQuery` output, `selectionSearch`, valid-URL routing or server routes.

---

## C5 — Malformed stored source dates break governed reads — **REAL, MINOR** (own_repro: true)

Evidence (managed run above; SQL tamper of one available candidate's `body.source_dates`):
```text
C5 control R13 200 R14 200
C5 source_dates null R13 503 {'code': 'unavailable', ... 'reason': None} R14 503 {...}
C5 source_dates [{}] R13 503 {...} R14 503 {...}
C5 source_dates [{"captured_at": true}] R13 503 {...} R14 503 {...}
```
Code: `_readable_candidate_body` (`src/smi_campaigns/reads.py:745-748`) accepts `source_dates` null and dicts without a string `captured_at`. `_freshness` (`reads.py:921-929`) then gives the body to `coverage.assess`, which iterates `body['source_dates']` and calls `d['captured_at'].replace` (`src/smi_campaigns/coverage.py:31-32`).

Severity: AC5 (all S12 reads) says "when a key has the wrong type … The read then returns 200 and puts `{"state": "unreadable", "code": <code>}` in place of the whole stored value; other keys stay unchanged". The input is only synthetic (SQL tamper; the producers always write a list of `{captured_at: str|null}`), so MINOR at most.

**CORRECTION INSTRUCTION (C5)**
- Behaviour to reach (binding: AC5 stored-value rule; E24 code `candidate_body_unreadable` for the R13 item): a current-knowledge candidate body whose `source_dates` is not a list of objects, each with `captured_at` null or an ISO string that `datetime.fromisoformat` (after `Z`→`+00:00`) parses to a timezone-aware time, is unreadable. R13 returns 200 with that item as `{state: "unreadable", code: "candidate_body_unreadable"}` and the other items unchanged. R14 returns 200, and the affected values follow the existing unreadable-body path. The `result_statement.freshness` counts are null (the existing `_freshness` rule: `None` unless every body is readable). Recommended (non-binding): tighten `_readable_candidate_body` in `src/smi_campaigns/reads.py` so that it checks the exact `source_dates` shape that `coverage.assess` reads.
- Failing regression test to commit first: `tests/test_decisions_governed.py::test_e24_candidate_source_dates_of_a_wrong_shape_are_unreadable`. Input: F12, R1, R5 deterministic; SQL `jsonb_set(body,'{source_dates}', v)` on one available candidate for each v in `null`, `[{}]`, `[{"captured_at": true}]`, `[{"captured_at": "x"}]`. Expected: R13 200 with that item's body unreadable code `candidate_body_unreadable`; R14 200; control `[{"captured_at": "9999-12-31T23:59:59-05:00"}]` stays readable.
- Scope limits: the read validator only. Do not change the producer, `coverage.assess`, or the stored rows. Keep the frozen-dataset path (no `source_dates`) readable.

---

## C6 — New read compositions traverse unsafe JSON owner loaders — **REAL, MINOR** (own_repro: true)

Evidence (managed run above; R3 without a model route gives a `blocked` interpretation; SQL tamper of `campaign_briefs.document.objective` to a 5,000-digit integer):
```text
C6 R3: 200 {'status': 'blocked', 'interpretation_id': '96082b6f-...', 'reason': 'model_route_unavailable'}
C6 control R12 200 R9 200
C6 brief.document 5000-digit: R12 503 {'code': 'unavailable', ... 'reason': None} | R9 200 {"state": "unreadable", "code": "campaign_brief_unreadable"}
```
So R9 (which has its own text decoder) follows AC5. R12 does not, because it calls `CampaignStore.read_interpretation` (`store.py:160`), which selects JSON columns that psycopg decodes inside the driver. The `criteria: null` case is at `src/smi_review/decisions/history.py:100` (`profile.get('criteria', ())` iterates None). I confirmed it by reading the code; I did not run it (it needs a succeeded interpretation). I did not re-run the R15 and R14-successor matrix; I rely on the hunter's matrix for those routes (they use `read_shortlist_context`, `store.py:789`).

Severity: AC5 says "Stored values (all S12 reads): … unreadable when the loader cannot decode it (an integer of more than 4,300 digits) … The read then returns 200". The input is only synthetic (SQL tamper), so MINOR. The owner loaders are PRE-EXISTING (at `5460afe`). The S12 routes that use them, and the `criteria: null` iteration, are new.

**CORRECTION INSTRUCTION (C6)** (same class as C5: the AC5 rule not applied on one read path; a different layer)
- Behaviour to reach (binding: AC5 stored-value rule; E24 code `campaign_brief_unreadable` for `campaign_briefs.document` and `executable_profile`): R12, R15 and the R14 successor composition return 200 when a stored JSON value that they read is undecodable, deeper than 32, or of the wrong shape. Each such value is replaced by `{state: "unreadable", code}`, and the other keys stay. A brief document or an executable profile (brief or interpretation) uses `campaign_brief_unreadable`. Columns that the route does not return (interpretation `configuration`, `usage`) must not be decoded at all, so a tamper of them changes nothing in the response. Any new unreadable code beyond E24 is non-binding and needs AC14 catalog keys in EN and KO. Recommended (non-binding): add owner reads in `src/smi_campaigns/reads.py` that select only the needed columns as `::text` and decode them with `decode_stored` (as `_open_comparison` does). Use them in `history.interpretation` (R12) and in the R15 and R14-successor paths in place of `read_interpretation` and `read_shortlist_context`. Guard `history.py:100` with `isinstance(profile.get('criteria'), list)`.
- Failing regression test to commit first: `tests/test_decisions_history.py::test_e24_r12_and_r15_read_undecodable_stored_values_as_unreadable`. Input: (a) F12, R1, R3 (blocked, no model); SQL sets `campaign_briefs.document` key `objective` to the 5,000-digit integer → R12 expected 200 with `human_criteria` (or the brief-derived value) unreadable `campaign_brief_unreadable`, and R9 still 200. (b) A succeeded interpretation (existing `interpretation_options` helper); SQL sets its `executable_profile` to `{"criteria": null}` and, separately, `usage` to a 5,000-digit integer → R12 200 (`generated_criteria` unreadable or empty under the shape rule; the usage tamper does not change the response). (c) F12-tiktok `completed_offer`; the same brief-document tamper → R15 200.
- Scope limits: read paths of R12, R15 and the R14 successor lookup. Do not change the legacy callers of `read_interpretation` and `read_shortlist_context` (keep them as they are, or change them only through the new reads with identical results), write paths, or stored data.

---

## C7 — An admitted publication date is cut by the exact brief read — **REAL, MINOR** (own_repro: true)

Evidence (managed run above; public R1 with a valid W1 and `publication_from = '2025-01-01T00:00:00.' + '1'*3000 + '+00:00'`):
```text
C7 R1: 200 {'status': 'created', ...} None
C7 R9: 200 sent 3026 returned 2000 equal False truncated_fields ['publication_from'] tail 11111111
```
Code: `excerpt` exempts only `*_id`, `*_at` and the `_EXEMPT` names (`src/smi_review/workspace.py:32-45`). `publication_from` and `publication_to` are not exempt. The returned value has lost its `+00:00`.

Severity: the contract's "Text cut" definition says "a JSON string that is not an ID, code, enum value or date". AC8 says R9 returns the "original human `document`". The input is real (the documented R1 body; the date field of the brief form) but rare (a date with a 3,000-digit fraction), so MINOR. The `_text_key` omission is PRE-EXISTING (at `5460afe`). The R9 exact-document promise is new.

**CORRECTION INSTRUCTION (C7)**
- Behaviour to reach (binding: Text cut definition and AC8 R9): `publication_from` and `publication_to` are dates and are never cut in any S12 read. This covers R9 `document`, R10 items if present, and `result_statement.time_window` of R13 and R14. They are never listed in `truncated_fields`. Recommended (non-binding): add both names to `_EXEMPT` in `src/smi_review/workspace.py`. That is the shared S10 rule, and S10 also says dates are never cut, so the S10 overview gets the same correction. A write-side length bound for dates is not in AC8 and is non-binding.
- Failing regression test to commit first: `tests/test_decisions_history.py::test_r9_never_cuts_a_publication_date`. Input: R1 with W1 plus `publication_from` = `'2025-01-01T00:00:00.' + '1'*3000 + '+00:00'`. Expected: R9 200, `data.document.publication_from` equal to the sent string, and `publication_from` not in `data.document.truncated_fields` (key absent or list without it). Control: an `objective` of 2,001 code points is still cut to 2,000 and listed.
- Scope limits: the exempt key set only. No change to the cut bounds, to other keys, or to brief validation.

---

## C8 — R14 cannot reopen a valid maximum-criteria shortlist — **REAL, MAJOR** (own_repro: true)

Evidence (managed run above; `build_f12(..., large=12)`, R1 with 50 optional `brand_mention` criteria, each label 500 × `😀`, distinct IDs and values; R5 deterministic):
```text
C8 R9 bytes 618208
C8 R5: 200 {'status': 'generated', 'shortlist_id': 'e5e7a5a8-...', 'version': 1, 'disposition': {'status': 'not_needed', ...}} None
C8 R14: 500 374 {'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}
C8 selected rows {'n': 16}
```
Code: each `selected[]` item copies all stored judgments, each with its full `label` (≤500 code points after the cut), as `rationale` (`src/smi_campaigns/reads.py:1065`; judgment shape at `src/smi_campaigns/comparison.py:91-95`). The size grows with selected items × criteria × label bytes, and nothing bounds that product.

Severity: AC5 makes R14 the read of the saved shortlist, and AC13 and AC16 reopen it. Here a shortlist that R5 saved from admitted AC8 brief bounds cannot be opened at all (HTTP 500). The input is real: normal producers and admitted bound values. It is a boundary input (it needs many long criteria and about 10 or more selected items), and the contract makes the worst valid input an explicit target (S12-Q3, S12-G2, E13, E69). So MAJOR, not BLOCKER.

**CORRECTION INSTRUCTION (C8)**
- Behaviour to reach (binding: AC5 and AC16 must return the saved shortlist; the 1,048,576-byte response cap of the shared transport; S12-G2's design rule "with the largest valid input, each page must stay at or below 1 MiB" is the binding precedent for governed reads): R14 returns 200, at most 1,048,576 bytes, for a saved shortlist of 100 selected items under a brief at every AC8 bound (50 criteria, `id` 100, `label` and `value` 500 four-byte code points). Recommended (non-binding; it follows the R13 shape of AC6 and S12-G2): project each `selected[].rationale` judgment as the R13 judgment reference `{criterion_id, state, review_status, support_ids}` (`JUDGMENT_KEYS`, `reads.py:671`), and send criterion labels once through the existing top-level `executable_profile`. That is a change of the R14 data shape that AC5 lists as "the `read_shortlist` keys", so the lead must confirm the shape with the contract owner. Paging `selected[]` is the other option, and it needs a contract change.
- Failing regression test to commit first: `tests/test_decisions_governed_bounds.py::test_e13_r14_with_the_largest_valid_brief_stays_within_the_response_bound`. Input: `build_f12(stack, tmp_path, large=12)`; R1 with 50 optional `brand_mention` criteria (IDs `c00`..`c49`, label 500 × `😀`, value `b1-orbelle` for `c00` and distinct values for the others); R5 deterministic (16 selected). Expected: R14 200 and body ≤ 1,048,576 bytes; each selected item still shows its 50 judgment states in criteria order. Add the variant of 100 selected items by the E13 member layout if the fixture allows it.
- Scope limits: the R14 projection (and the client shortlist renderer if the shape changes, with AC13 parity kept). No change to stored bodies, to R5 or R6 semantics, or to R13.

---

## C9 — An unregistered missing-catalog reason escapes the closed map — **REAL, MAJOR** (own_repro: true)

Evidence (managed run above; normal R1 with W1 and `catalog_id: "catalog-does-not-exist"`):
```text
C9 R1 unknown catalog: 404 {'code': 'not_found', 'phase': 'command', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': 'knowledge_catalog_not_found'} reason in REASONS: False
C9 control unknown brand: 404 {... 'reason': 'brief_brand_not_found'}
```
Code: `campaign_fault` forwards every code that ends in `not_found` (`src/smi_review/decisions/faults.py:52-53`). The producer is `KnowledgeStore.catalog` (`src/smi_knowledge/store.py:103`), called through `CampaignStore._brief_document` (`src/smi_campaigns/store.py:62-63`). `REASON_TEXT` (`catalogs.mjs:795`) has no key for it.

Severity: AC3 says "`reason` is always one value of these lists or null", and S12-Q2 (binding) says "a `reason` key from a closed, documented list of campaign codes". The input is real: a mistyped catalog ID in the free-text field of the normal brief form. I grade it MAJOR, not BLOCKER: the status follows AC3 bullet 1, and the client degrades as AC3 says for an unknown reason (the `unavailable` text).

**CORRECTION INSTRUCTION (C9)**
- Behaviour to reach (binding: AC3 "reason is always one value of these lists or null"; S12-Q2): no S12 error has a `reason` outside `smi_review.decisions.faults.REASONS`. An owner `*_not_found` code that is not in `NOT_FOUND_REASONS` gives `reason: null`. The status for such a code is ambiguous in AC3 (bullet 1 maps "every reason that ends in `not_found`" to 404; the last bullet maps "any reason outside these lists" to 503). Recommended (non-binding): keep 404 `not_found`, `same-read`, with `reason: null`, so that both the status rule and the closed list hold. Adding `knowledge_catalog_not_found` to `NOT_FOUND_REASONS`, `REASON_TEXT` and the EN and KO `decisions.reason.*` keys is better for users, but it changes the AC3 list: a contract amendment and an owner decision.
- Failing regression test to commit first: `tests/test_decisions_commands.py::test_r1_with_an_unknown_catalog_gives_a_closed_reason`. Input: F12, R1 with W1 and `catalog_id: "catalog-does-not-exist"`. Expected: `error.reason` is None (or in `REASONS` if the owner approves the list change), status 404 `not_found`, and `counts` unchanged. Add a unit case: `campaign_fault(EvidenceError('something_else_not_found'))` has detail reason None.
- Scope limits: `campaign_fault` (and, only after approval, the reason lists, the client map and the catalogs together). No change to the knowledge owner code, registry codes or `registry.mjs`.

---

## C10 — Offer-screen documentation promises absent brief and criteria — **REAL, MINOR** (own_repro: true)

Evidence (`node <scratch>/v/offer_probe.mjs`: the real `openOffer` with an R15 payload of exactly the AC1 wire keys of R15):
```text
API reads ["/api/v1/regeneration-offers/77777777-7777-4777-8777-777777777777"]
offer section rendered true event shown true
criterion nodes false
```
Code: `openOffer` (`decision-results.mjs:424-499`) reads only R15 and renders the event, outcome, method, task link, source link, heads, an "open brief" link, interpretation IDs and actions. R15 itself carries no brief text or criteria (AC1 wire table, R15 row; `history.py:113-128`). `docs/local-review.md:378` says "This screen shows the current human brief and executable criteria". `docs/local-review.md:382` says "Costs link to the existing accounting view", and the offer renderer has no cost link.

Severity: AC17 requires `docs/local-review.md` to state the installed behaviour (E29: "The AC17 file states it"). This is doc drift that misstates behaviour, so MINOR. The contract's R15 shape is deliberate ("No English message text"), so the fix belongs in the doc, not the screen.

**CORRECTION INSTRUCTION (C10)**
- Behaviour to reach (binding: AC17 and E29): `docs/local-review.md` (Explicit discovery regeneration section) states what the offer screen actually shows. That is the event and outcome, the task link, the source shortlist link, the current brief ID and heads with a link that opens the brief and its criteria on the interpretation screen, the succeeded interpretations of the current brief (ID and time) with the explicit selection, the saved method, and the action history. Remove or correct the cost-link sentence if the screen has no cost link. Write in ASD-STE100.
- Failing regression test to commit first: `tests/test_decisions_docs.py::test_offer_screen_doc_states_installed_content`. Input: the text of the section. Expected: it does not say that the offer screen shows the brief or executable criteria, and it names the open-brief link. If the existing docs tests use a phrase list, add these phrases there.
- Scope limits: docs only (`docs/local-review.md`; `docs/user-guide.md` only if it repeats the same claim). No client or API change.

---

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"PRODUCT DECISION","severity":"n/a","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"PRODUCT DECISION","severity":"n/a","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C9","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C10","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
