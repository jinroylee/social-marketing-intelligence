# S10 review round 2 — candidates (review head 88dc5235a2a9 in pinned coord head e081f29; baseline 8761748)

8 candidates. No votes in this file. Sources: hunt-L1.md, hunt-L2.md, hunt-L3.md, hunt-L4.md and verify-r1.md (FIXED 12 / NOT FIXED 0 / PARTIAL 1) in this directory.

Merge notes:
- C1 merges S10-R2-L1-1, S10-R2-L2-2 and S10-R2-L3-1 (same query, same rule).
- C3 is the PARTIAL item of verify-r1.md (S10-R1-C6), carried with its original severity. It is kept apart from C4: C4 has other columns and other loaders.
- Decided list (inputs/S10-decided.md): no candidate was dropped. No candidate repeats S10-G2, S10-M1, S10-G16, S10-G18 or the expected guard diagnostics, and none disagrees with a line of S10-constraints.md. C8 concerns two contract sentences (AC14 against AC7), not a constraint.
- Not candidates (hunters checked and did not report; no reproduction or no broken requirement): the 86/90 table count in `docs/data-model.md` (at the baseline: 85/89), the contract key name `inspector.body.truncated` against `inspector.body.withheld_truncated`, 1.1 MB entries in `product_ids`/`known_accounts` (S10-M1), long values under ID and date keys (S10-M1).

| ID | Lens | Proposed severity | Input | PRE-EXISTING |
|---|---|---|---|---|
| C1 | L1, L2, L3 | MAJOR | real observation shape; candidate rows installed with SQL | no |
| C2 | L1 | MINOR | real, rare | no |
| C3 | verify (S10-R1-C6 PARTIAL) | MINOR | synthetic | yes (loader); route new |
| C4 | L2 | MINOR | synthetic | partly (loaders yes; routes and `check_dataset` new) |
| C5 | L2 | MINOR | synthetic | no |
| C6 | L4 | MINOR | real (static) | no |
| C7 | L4 | MINOR | synthetic | no |
| C8 | L4 | MINOR | real | no |

## C1 — `published_at` of an observation that holds several posts is one post's date, shown on every observed item

- Lenses: L1 (S10-R2-L1-1), L2 (S10-R2-L2-2), L3 (S10-R2-L3-1). Three independent reproductions.
- Tag: spec-intent / composition / test-gap; new defect of the S10-R1-C1 correction (correction range).
- Proposed severity: MAJOR (all three hunters; each adds that it is MINOR if the reproduction input is judged synthetic).
- file:line (head 88dc5235a2a9): `src/smi_ingestion/support/reader.py:330-333`; `src/smi_campaigns/reads.py:374-376`, `:395-399`; docs `docs/local-review.md:527`; test `tests/test_workspace_inspector.py:927-968`.
- Expected: contract AC4 `observed` and AC4 "Separate dates" ("A null date stays null; it is never replaced with another date or the import time"); S10-R1-C1 instruction "The date must not come from another date".
- Actual: the read takes the first observed `published_at` assertion of the whole derivation (`ORDER BY id LIMIT 1`, no entity condition) and puts it on every observed item of the member. Items of other posts show a sibling post's date.
- Input: REAL for the observation shape (the Bright Data posts mapper and the TikTok web profile mapper put several posts in one observation; L2 and L3 ingested through the real runner and mapper). In all three reproductions the comparison candidate and its support rows were installed with SQL, as the tree helper `big_candidate` does; no hunter ran an end-to-end current-knowledge comparison over a multi-post run. Voters decide REAL or SYNTHETIC on that basis.
- PRE-EXISTING: no. At the baseline 8761748 `src/smi_campaigns/reads.py` does not exist and `src/smi_ingestion/support/reader.py` has no `published_at` query (`git show 8761748...:src/smi_ingestion/support/reader.py | grep published_at` gives nothing). The query came with the round 1 correction.
- All instances: the one query; it serves frozen-dataset and current-knowledge comparisons through `_values`. Second instance of the class (not reproduced separately): an item whose own post has no observed date shows another post's date instead of null. Test gap: the C1 regression test uses one post per observation and a helper with the same first-by-ID query.

#### Verbatim from hunt-L1.md (S10-R2-L1-1)

> ## S10-R2-L1-1 — One observation with two posts: every observed item gets the publish date of one post (proposed MAJOR; see the input note)
>
> - Class tag: spec-intent (also test-gap). Correction range (S10-R1-C1 correction introduced the rule).
> - Location: `src/smi_ingestion/support/reader.py:330-333` (the `published_at` query takes the first observed `published_at` assertion of the whole derivation, `ORDER BY id LIMIT 1`, with no link to the entity of the selected assertion); used by `src/smi_campaigns/reads.py:374-376` and `:398` (the one member-level value is copied to every observed item of the member).
> - Expected: spec objective "inspects exact permitted evidence"; contract AC4 "Separate dates. Each date is a separate key. A null date stays null; it is never replaced with another date or the import time."; S10-R1-C1 (accepted) "The date must not come from another date". An observed item about post B must carry post B's stored publish date (or null), not the publish date of another post.
> - Actual: when one observation (one derivation) holds field assertions of two posts, both observed items carry the same `published_at`: the date of whichever post's `published_at` assertion has the smaller assertion UUID. The item about the other post shows a date that belongs to a different post. Assertion IDs are random, so which post is wrong is not stable between imports. Same class, second instance: when the item's own post has `published_at` in state `not_returned`/`unavailable` and another post of the same observation has an observed date, the item shows that other date instead of null (same query; not run separately).
> - Input: the OBSERVATION SHAPE is REAL: the shipped mappers map several posts in one observation, each with its own `published_at` field (`src/smi_ingestion/adapters/tiktok_web.py:427-442` loops over `itemList`; `src/smi_ingestion/adapters/bright_data.py:551-557` loops over rows; `tests/test_tiktok_web.py:55,286` use two-item lists). The CANDIDATE in my probe is assembled with the same SQL technique as the tree's own `big_candidate` helper (`tests/test_workspace_inspector.py:66`), because frozen snapshot datasets hold one post per observation (`evidence_sets/snapshot.py:165-172`). I did not drive a current-knowledge comparison over a profile capture end to end; the Validator should decide REAL or SYNTHETIC on that basis (if SYNTHETIC, this is MINOR).
> - Note on the contract text: AC4 `observed` (as amended in round 1) says "the stored value of that observation's `published_at` field assertion ... in the member's derivation". The code follows that sentence for single-post observations. The sentence does not say what to do for two posts; the "Separate dates" rule and C1 "must not come from another date" then apply. `tests/test_workspace_inspector.py:952-958` asserts the observation-level value with single-post observations only (`stored_published_at(db, observation_id)`), so it passes on this code.
> - Reproduction: `OUT/work-L1/test_probe_l1.py::test_probe_two_posts_in_one_observation_share_one_published_at`, run with
>   `dbtest_lock.sh --managed review -- env PYTHONPATH=tests uv run --locked pytest -c pyproject.toml -p conftest <OUT>/work-L1/test_probe_l1.py -q -s -p no:cacheprovider` (run `review-20261127093232-52035`). Literal output:
>   ```
>   PROBE1 status 200 governed available
>   PROBE1 stored {"post-A.caption": "caption of post A", "post-A.published_at": "2025-01-01T00:00:00+00:00", "post-B.caption": "caption of post B", "post-B.published_at": "2026-06-06T00:00:00+00:00"}
>   PROBE1 item caption 'caption of post A' locator $.items[0].desc published_at 2025-01-01T00:00:00+00:00
>   PROBE1 item caption 'caption of post B' locator $.items[1].desc published_at 2025-01-01T00:00:00+00:00
>   E   {'caption of post B': '2025-01-01T00:00:00+00:00'} != {'caption of post B': '2026-06-06T00:00:00+00:00'}
>   ```
> - Instances: the one query above (frozen and current-knowledge modes both use it through `_values`).

#### Verbatim from hunt-L2.md (S10-R2-L2-2)

> ## S10-R2-L2-2 — MAJOR (proposed; real capture path) — an observation that holds several posts shows one post's `published_at` on every observed item
>
> - Class tag: hostile-input / composition (a new defect of the S10-R1-C1 correction; C1 itself, "date is always null", is corrected and is not re-reported).
> - Severity: **MAJOR** proposed: a wrong source date on a reachable input that AC4 covers. Input is **REAL** for the capture, mapping and policy (the installed Bright Data runner and mapper with a simulated transport, default policy). The comparison rows of the reproduction are installed with SQL, in the same way as the repository helper `big_candidate`; if the tally treats that part as synthetic, the finding is MINOR.
> - `file:line`: `src/smi_ingestion/support/reader.py:330-333` (`IngestedEvidence.read(..., published_at=True)`):
>   `SELECT value FROM field_assertions WHERE derivation_id=%s AND field='published_at' AND state='observed' ORDER BY id LIMIT 1`, and `src/smi_campaigns/reads.py:395-399` (`_values`), which puts that one value on every observed item of the member.
> - Why the input is reachable: one derivation can hold many posts. `src/smi_ingestion/adapters/bright_data.py:451-557` maps every row of a posts response (`$[index]`) into one observation, each with its own `published_at` assertion, under the default policy `SourcePolicy(..., True, True, True)` (`bright_data.py:42`). `src/smi_ingestion/adapters/tiktok_web.py:398-442` does the same for `$.webapp.user-post.itemList[index]`. Assertion IDs are `uuid.uuid4()` (`src/smi_ingestion/canonical.py:122`), so "first by ID" selects an arbitrary post.
> - Expected: AC4 `observed` — "`published_at` is the stored value of that observation's `published_at` field assertion with `state: "observed"` in the member's derivation ... otherwise null"; AC4 "Separate dates" — "A null date stays null; it is never replaced with another date"; S10-R1-C1 — "The date must not come from another date". For an item of post N the only stored date that is not "another date" is the `published_at` assertion of post N (same `entity_id`).
> - Actual: every observed item of the member carries the `published_at` of the post whose assertion has the smallest random UUID. With 3 posts, 2 of 3 captions show the date of a different post. By the same query, a post without an observed `published_at` in such an observation gets another post's date instead of null (same mechanism; not reproduced separately).
> - Test gap (class i): `tests/test_workspace_inspector.py:927-968` (`test_real_candidate_observed_items_carry_stored_published_at`) compares against the helper `stored_published_at`, which uses the same "first by ID in the derivation" query, and every fixture observation holds one post. The test cannot fail on this defect.
> - Reproduction: `OUT/work-L2/test_probe_c2.py` (real `runner.ingest` of a Bright Data manifest with a 3-row posts response; one frozen candidate whose 3 support rows are the 3 caption assertions of that one observation).
>   `dbtest_lock.sh --managed review -- env PYTHONPATH=tests uv run --locked pytest -c pyproject.toml -p conftest <OUT>/work-L2/test_probe_c2.py -q -s --no-header -p no:cacheprovider` (run `review-20261127093708-57528`), literal output:
>   ```
>   PROBE ingest report: completed observations 2
>   PROBE posts observation policy: {'revoked': False, 'can_retain': True, 'context_id': 'brightdata-unpublished-local-prototype-unverified', 'expires_at': None, 'can_display': True, 'can_process': True} synthetic: False
>   PROBE caption assertions in the one derivation: 3
>   PROBE inspector status 200 governed availability available members 1
>   PROBE observed item post=7553300000000000001 value='caption of post 1' locator=$[0].description published_at(shown)=2025-06-15T12:00:00+00:00 published_at(stored for this post, state observed)=2024-01-01T12:00:00+00:00 WRONG
>   PROBE observed item post=7553300000000000002 value='caption of post 2' locator=$[1].description published_at(shown)=2025-06-15T12:00:00+00:00 published_at(stored for this post, state observed)=2025-06-15T12:00:00+00:00 OK
>   PROBE observed item post=7553300000000000003 value='caption of post 3' locator=$[2].description published_at(shown)=2025-06-15T12:00:00+00:00 published_at(stored for this post, state observed)=2026-09-01T12:00:00+00:00 WRONG
>   PROBE wrong dates: 2 of 3
>   1 passed
>   ```
>   The same result came from the TikTok web profile mapper (`OUT/work-L2/test_probe_c.py`, 3 items in `itemList`, 2 of 3 wrong); there the collector's default policy has `can_retain: false`, so the probe had to permit retention with SQL first.
> - Instances: the one query above serves both comparison modes (frozen-dataset and current-knowledge) through `_values`.

#### Verbatim from hunt-L3.md (S10-R2-L3-1)

> ## S10-R2-L3-1 — `published_at` of a multi-post observation is one arbitrary post's date, shown on every item (MAJOR)
>
> - Class tag: behaviour-change / composition (date borrowed from a sibling subject). New defect of the S10-R1-C1 correction (before the correction these items had `published_at: null`).
> - Severity: MAJOR (wrong result on a reachable input that AC4 covers). Not a re-report of S10-R1-C1: the C1 correction reaches single-post observations; this is the case its `LIMIT 1` rule gets wrong.
> - Input: REAL for the observation (made by the installed `brightdata-tiktok` collector and mapper through `IngestionRunner.ingest`, with a posts response of 5 rows, the adapter's documented shape; `num_of_posts` is up to 10). The comparison candidate, its dataset membership and its support rows were installed with SQL, in the same way as the tree helper `big_candidate` (`tests/test_workspace_inspector.py:66`). I did not run an end-to-end current-knowledge comparison over that run; see "Reachability".
> - Location:
>   - `src/smi_ingestion/support/reader.py:330-333` — `SELECT value FROM field_assertions WHERE derivation_id=%s AND field='published_at' AND state='observed' ORDER BY id LIMIT 1` (no subject/entity condition; assertion IDs are random UUIDs).
>   - `src/smi_campaigns/reads.py:398` — `'published_at': value['published_at']` is copied to every observed item of the member, whatever entity the item's assertion belongs to.
>   - Docs that state the wrong rule as safe: `docs/local-review.md:527` ("it never comes from another date"), docstring `src/smi_ingestion/support/reader.py:249-253`.
> - Expected:
>   - Contract AC4 `observed` (S10-contract.md:72): `published_at` is the stored value of *that observation's* `published_at` field assertion; AC4 "Separate dates" (S10-contract.md:88): "A null date stays null; it is never replaced with another date". S10-R1-C1 instruction: "The date must not come from another date".
>   - The repository's own rule for the same data: `src/smi_review/quality/AGENTS.md` ("source publication dates belong to their content subject. Do not borrow dates or claims from sibling posts"); `src/smi_review/quality/sources.py:16-24` and `src/smi_knowledge/graph/store.py:156-161` bind the date to the assertion's `subject_id` and return `None` when dates of one member differ.
>   - So an item of post X must show post X's stored `published_at`, or null when the date cannot be attributed; never post Y's date.
> - Actual: one derivation holds one observed `published_at` assertion per post. The read takes the one with the lowest assertion UUID and reports it on all items of the observation. 4 of 5 captions show another post's publication date; which date wins is random per ingestion (UUID order).
> - Reachability (every instance of the class):
>   - `src/smi_ingestion/adapters/bright_data.py:451-557` — one posts observation maps every returned row; each row adds a `published_at` assertion for its own content key.
>   - `src/smi_ingestion/adapters/tiktok_web.py:173-179, 439-442` — one profile observation maps every item of the item list, each with its own `published_at`.
>   - Not affected (one post per observation): frozen snapshot (`evidence_sets/snapshot.py:171`), `offline-keyword-json`, `tiktok_keyword`, html/json fixtures, monitoring promotion. The fixture of the C1 regression test is of this kind, so `test_real_candidate_observed_items_carry_stored_published_at` passes; its helper `stored_published_at` asserts the implementation's own reading.
>   - Current-knowledge comparisons take support from published observations of any adapter (`src/smi_campaigns/AGENTS.md`: "one permitted published observation is sufficient"), so the inspector (both modes use `_values`) reads such members.
> - Reproduction: probe `OUT/work-L3/test_l3_probe.py::test_probe_published_at_multi_post_observation` (5 post rows with `create_time` 2026-01-01 … 2026-05-01 in one Bright Data posts response; support rows on the 5 caption assertions; `GET /api/v1/evidence/candidates/{id}`).
>
>   Command:
>   `dbtest_lock.sh --managed review -- uv run --locked pytest -c pyproject.toml -p conftest <OUT>/work-L3/test_l3_probe.py -q -s -p no:cacheprovider`
>
>   Literal output (run `review-20261127092846-46522`):
>   ```
>   INGEST completed 2
>   POLICY {'can_process': True, 'can_display': True, 'can_retain': True, 'revoked': False, 'expires_at': None}
>   STORED published_at assertions in ONE derivation: 5 {'7553300000000000002': '2026-03-01T12:00:00+00:00', '7553300000000000004': '2026-05-01T12:00:00+00:00', '7553300000000000003': '2026-04-01T12:00:00+00:00', '7553300000000000001': '2026-02-01T12:00:00+00:00', '7553300000000000000': '2026-01-01T12:00:00+00:00'}
>   STATUS 200 governed available None
>   ITEM post 7553300000000000004 value caption of post 4 | reported published_at 2026-03-01T12:00:00+00:00 | stored date of this post 2026-05-01T12:00:00+00:00 | MISMATCH
>   ITEM post 7553300000000000001 value caption of post 1 | reported published_at 2026-03-01T12:00:00+00:00 | stored date of this post 2026-02-01T12:00:00+00:00 | MISMATCH
>   ITEM post 7553300000000000002 value caption of post 2 | reported published_at 2026-03-01T12:00:00+00:00 | stored date of this post 2026-03-01T12:00:00+00:00 | MATCH
>   ITEM post 7553300000000000003 value caption of post 3 | reported published_at 2026-03-01T12:00:00+00:00 | stored date of this post 2026-04-01T12:00:00+00:00 | MISMATCH
>   ITEM post 7553300000000000000 value caption of post 0 | reported published_at 2026-03-01T12:00:00+00:00 | stored date of this post 2026-01-01T12:00:00+00:00 | MISMATCH
>   MISMATCHES 4 of 5
>   ```
> - Limit of this evidence: the policy of the observation was not changed; the candidate was SQL-installed on a frozen dataset row, not produced by `prepare_current_comparison`. A verifier who needs the full user path must build a current-knowledge comparison over a published Bright Data (or tiktok-web) run.

## C2 — A stored source link longer than 2,000 characters is returned cut

- Lens: L1 (S10-R2-L1-2).
- Tag: spec-intent (a cut applied to a value that must be exact); full range.
- Proposed severity: MINOR.
- file:line: `src/smi_review/workspace.py:201-203` (`source_link` then `excerpt(data, DETAIL_EXCERPT)`), exempt keys `:29-32`.
- Expected: contract AC4 Source links: `source_reference` is the stored reference when it is an http/https string, otherwise null.
- Actual: the first 2,000 characters are returned with `truncated_fields: ["source_reference"]`; the client does not render it as a link.
- Input: REAL but rare (`EvidenceStore.save` accepts the 2,123-character reference).
- PRE-EXISTING: no. `src/smi_review/workspace.py` does not exist at the baseline 8761748.
- All instances: `observed[].source_reference` only.

#### Verbatim from hunt-L1.md (S10-R2-L1-2)

> ## S10-R2-L1-2 — MINOR — A stored source link longer than 2,000 characters is returned cut, not as the stored reference and not as null
>
> - Class tag: spec-intent / C2 (a cut applied to a value that must be exact). Full range (excerpt), still present after the round 1 excerpt rewrite.
> - Location: `src/smi_review/workspace.py:201-203` (`source_link` runs first, then `excerpt(data, DETAIL_EXCERPT)` cuts the key `source_reference`, which is not in `_EXEMPT` at `:29-32`).
> - Expected: contract AC4 "Source links. `source_reference` is the stored reference when it is a string whose scheme is http or https ...; otherwise null." A value that is a link is either exact or absent.
> - Actual: the API returns the first 2,000 characters of the reference in `source_reference` with `truncated_fields: ["source_reference"]`. The value is a different URL from the stored one. The S10 client does not render it as a link (`workspace.mjs:291`), but the envelope is the shared contract ("Agent read tools later use the same envelopes", S10 §UI reads), and `docs/local-review.md` (Inspector read) does not state that a link can be cut.
> - Input: REAL but rare: `EvidenceStore.save` accepts the 2,123-character reference (no length limit in `SourceReference`); a real source URL of that length is uncommon. MINOR.
> - Reproduction: `OUT/work-L1/test_probe_l1.py::test_probe_long_source_reference` (same run). Literal output:
>   ```
>   PROBE2 status 200 len stored 2123 len returned 2000 truncated_fields ['source_reference']
>   E   AssertionError: cut link returned
>   ```
> - Instances: `observed[].source_reference` only (the one link field of the S10 reads).

## C3 — S10-R1-C6 PARTIAL: a stored observed value nested about 1,200 levels gives 503 on the inspector read

- Source: verify-r1.md, S10-R1-C6 PARTIAL (the listed instances are FIXED; this is a sibling instance of the same class).
- Tag: hostile-input (stored tamper); carried from round 1 with its original severity.
- Proposed severity: MINOR (original ticket severity of S10-R1-C6; input is synthetic).
- file:line: `src/smi_ingestion/support/reader.py:28-31` (recursive `_json_value`), reached from `src/smi_campaigns/reads.py:374` (`_values`).
- Expected: class rule of S10-R1-C6 / S10-G15: 200, the item unreadable or withheld, the rest unchanged.
- Actual: `GET /api/v1/evidence/candidates/{id}` gives 503 `unavailable` (`RecursionError`). Depths 20 and 40 give 200.
- Input: SYNTHETIC (SQL tamper of `field_assertions.value` only).
- PRE-EXISTING: yes for the loader defect, no for the route. At the baseline 8761748 `src/smi_ingestion/support/reader.py:23-31` has the same recursive `_json_value` and `IngestedEvidence.read` returns `_json_value(members)` (`:246`), with base callers at `src/smi_review/app.py:176`, `:464`, `:491`. The S10 inspector route that now reaches it is new (no `evidence/candidates` route at the baseline). The S10-R1-C6 instruction scoped the correction to "reads and excerpt only".
- All instances: the one loader on the inspector route.

#### Verbatim from verify-r1.md (S10-R1-C6 PARTIAL)

> ## S10-R1-C6 — deeply nested stored value gives 503: PARTIAL
>
> Fixed (all instances the finding lists):
>
> - Code: `src/smi_campaigns/reads.py:30,43-62` (`STORED_DEPTH = 32`, `_too_deep`, `_decode`), `:81` (`reason` must be a string), `src/smi_review/workspace.py` iterative `excerpt`.
> - Test: `test_deeply_nested_stored_document_is_unreadable_not_503` (3 tampers x depths 1,200 / 3,000 / 10,000) and `test_excerpt_walk_returns_at_doubled_depth_in_bounded_time` passed (run 1); real path; depths 1,200 and 3,000 fail on the old code.
> - Probes: boundary `PROBE C6 document extra brackets 31: (200, False, 200, False, 200, None)` (document depth 32, readable), `... brackets 32: (200, True, 200, True, 200, 'campaign_brief_unreadable')`, `... 1200: (200, True, 200, True, 200, 'campaign_brief_unreadable')`; `PROBE C6 account_key depth 40: (200, 'governed', {... 'unreadable': 'candidate_identity_unreadable'})`; a comparison that pins a criteria interpretation (second read path, `CampaignStore.read_interpretation`): `PROBE document depth 3000, comparison pins an interpretation: (200, 'governed', None, 'shown', 'campaign_brief_unreadable', None)`, `PROBE interpretation executable_profile depth 3000: (200, 'governed', None, 'shown', None, None)`.
>
> Still failing (one sibling instance of the same class, not in the finding's list):
>
> - Instance: a too-deep stored **observed value** (`field_assertions.value`, ingestion owner) of a support assertion of the candidate, read by the same inspector route.
> - Expected (class rule of the finding, S10-G15): 200, the item unreadable or withheld, the rest unchanged. Actual: 503 `unavailable` for the whole read.
> - Literal output (run 3): `PROBE field_assertions.value depth 1200: (503, 'source_free', 'unavailable', None, None, 'RecursionError at smi_ingestion/support/reader.py:31 <- smi_ingestion/support/reader.py:31 <- smi_ingestion/support/reader.py:31')`. Controls (run 2): `PROBE C6 observed value depth 20: {'status': 200, ...}`, `depth 40: {'status': 200, 'content_state': 'governed', ...}`.
> - Reproduction (verbatim, `work-verify/test_probe_r2b.py::test_p_observed_value_deep`):
>   ```python
>   app, store, created, view = workspace            # fixture of tests/test_workspace_inspector.py
>   candidate_id, _ = candidate_with_support(store, view)
>   assertion = sql(store.db, 'SELECT source_assertion_id FROM comparison_support WHERE candidate_id=%s AND source_assertion_id IS NOT NULL ORDER BY id', (candidate_id,))[0]['source_assertion_id']
>   sql(store.db, 'UPDATE field_assertions SET value=%s::jsonb WHERE id=%s', ('[' * 1200 + ']' * 1200, assertion))
>   app.api.handle('GET', f'/api/v1/evidence/candidates/{candidate_id}')   # -> 503
>   ```
>   Command: `dbtest_lock.sh --managed review -- uv run --locked pytest -c pyproject.toml --rootdir . -p conftest -s -q OUT/work-verify/test_probe_r2b.py`.
> - Cause: the recursive `_json_value` in `src/smi_ingestion/support/reader.py:28-31` raises `RecursionError` inside `IngestedEvidence.read`, which `reads._values` calls (`src/smi_campaigns/reads.py:374`). `_json_value` predates the ticket base (blame 09f3d18d9), and the finding's scope sentence is "reads and excerpt only", so the correction did what its instruction asked; the exposure through the S10 inspector route remains.
> - Input: synthetic (SQL tamper only, the same kind of input as the three listed tampers). I found no documented caller or user path that stores a field value nested 1,200 levels.

## C4 — S10 reads give 503 for tampered stored JSON read through driver-decoding loaders (dataset manifest; criteria interpretation columns); a 3,000-level profile `criteria` value is returned

- Lens: L2 (S10-R2-L2-1).
- Tag: hostile-input (edge-case catalog C3 row 7); columns that the S10-R1-C6 correction does not reach.
- Proposed severity: MINOR (synthetic input).
- file:line: `src/smi_ingestion/evidence_sets/reader.py:79-82` (`check_dataset`); `src/smi_review/workspace.py:177` with `src/smi_ingestion/evidence_sets/reader.py:44-46` (`list_sets`); `src/smi_campaigns/reads.py:352-355` with `src/smi_campaigns/store.py:160-177` (`read_interpretation`).
- Expected: AC4 "Envelope kinds", AC7, S10-G27, S10-R1-C4 (a dataset that cannot be matched to its manifest gives 200 withheld `unavailable`); AC1 (index 200); AC4 `human`, R69, R116, S10-G15 (unreadable stored item, the rest stays; values deeper than 32 levels are unreadable).
- Actual: 503 `unavailable` on the index and the inspector for four manifest tampers; 503 on the inspector for six tampers of the brief document / `executable_profile` / `usage` when the comparison has `criteria_interpretation_id` (the same tampers give 200 without generated criteria); a `criteria` value nested 3,000 levels is returned in `derived.criteria_profile.criteria`.
- Input: SYNTHETIC (SQL tamper of stored rows).
- PRE-EXISTING: partly. At the baseline 8761748 `list_sets` already indexes `row["manifest"]["expected_posts"]` (`evidence_sets/reader.py:45`) and `read_interpretation` exists (`store.py:159`) with legacy callers, so the loader behaviour on these tampers is at the baseline. New in the ticket: the S10 routes that call them (`GET /api/v1/campaigns`, `GET /api/v1/evidence/candidates/{id}`; `src/smi_review/workspace.py` and `src/smi_campaigns/reads.py` do not exist at the baseline) and `check_dataset` (instance 1; no `check_dataset` at the baseline).
- All instances: the three listed in the hunter text.

#### Verbatim from hunt-L2.md (S10-R2-L2-1)

> ## S10-R2-L2-1 — MINOR (synthetic input) — the S10 reads return 503 for tampered stored JSON that they read through driver-decoding loaders
>
> - Class tag: hostile-input (edge-case-catalog C3 row 7: "for each read that decodes stored JSON, tamper every field the same loader reads ... the public read returns ... nothing raises at the driver decode, the loader or the projection").
> - Severity: **MINOR**. Input is **SYNTHETIC** (SQL tampering of stored rows; no documented caller writes these values).
> - Not a re-report of S10-R1-C6: C6 covered `campaign_briefs.document`, `executable_profile` and `comparison_candidates.body` read by `reads._decode`. These are other columns, read by other loaders that the same S10 routes call, and the R1 correction (`_decode` + `STORED_DEPTH`) does not reach them.
> - Instances (all at review head 88dc5235a2a9):
>   1. `src/smi_ingestion/evidence_sets/reader.py:79-82` (`check_dataset`, new in S10 / S10-R1-C4): `dataset['manifest']['expected_posts']` on the driver-decoded `evidence_sets.manifest`. A manifest without the key, a manifest that is a string or a list, or a 5,000-digit `expected_posts` gives 503 on the inspector, for a candidate with members and for a zero-member candidate. Expected (AC4 "Envelope kinds", AC7, S10-G27, S10-R1-C4): a dataset whose count cannot be matched to its manifest gives 200 withheld `{selection, reason: "unavailable"}` (the string count `"120"` does give that result, so only the non-decodable and wrong-shape cases raise).
>   2. `src/smi_review/workspace.py:177` (`ReviewWorkspace.campaigns`): `inputs.dataset_count = len(self.evidence_sets.list_sets(...))`. `list_sets` (`src/smi_ingestion/evidence_sets/reader.py:44-46`, loader PRE-EXISTING, its use by `GET /api/v1/campaigns` is new) reads `manifest["expected_posts"]`/`["expected_accounts"]` only to return values the index never uses. The same four manifest tampers give 503 on the whole index (AC1 expects 200; the count of datasets does not need the manifest).
>   3. `src/smi_campaigns/reads.py:352-355` (`read_candidate_evidence`): for a comparison with `criteria_interpretation_id` the read calls `store.read_interpretation` (`src/smi_campaigns/store.py:160-177`, loader PRE-EXISTING, new caller), which driver-decodes `campaign_briefs.document`, `campaign_criteria_interpretations.executable_profile`, `configuration` and `usage`, and then runs `(generated.get('executable_profile') or {}).get('criteria')`.
>      - Brief document with a 5,000-digit integer, or document = `"x"`: 503. Expected (AC4 `human`, R69, R116, S10-G15): 200 with `human: {brief_id, unreadable: "campaign_brief_unreadable"}`. The same tamper on a comparison without generated criteria gives the expected 200 (control below), so the contract rows hold only for that comparison shape.
>      - `executable_profile` = `[1]`, `"x"` or a 5,000-digit integer: 503. `usage` (a column the inspector does not show) = 5,000-digit integer: 503. Expected (S10-G15): the stored item is unreadable and "the rest of the result stays".
>      - `executable_profile.criteria` nested 3,000 deep: 200, and the response carries the 3,000-level value in `derived.criteria_profile.criteria`. Expected (AC3/R116 "stored values deeper than 32 levels are unreadable"): not returned.
> - Reproduction (probe file `OUT/work-L2/test_probe_a.py`; real PostgreSQL, routes through `app.api.handle`):
>   `dbtest_lock.sh --managed review -- env PYTHONPATH=tests uv run --locked pytest -c pyproject.toml -p conftest <OUT>/work-L2/test_probe_a.py -q -s -x --no-header -p no:cacheprovider` → `15 passed` (the probe prints, it does not assert). Literal output (run `review-20261127093052-50555`):
>   ```
>   [manifest '{}' ; same for '"x"', '[1]', expected_posts = 5000 digits]
>   PROBE control statuses (index, inspector, zero-member inspector): [200, 200, 200]
>   PROBE index: status=503 kind=error state=source_free error={"code": "unavailable", "phase": "request", "retry_kind": "same-read", "next_action": "retry-read"} data_keys=[]
>   PROBE inspector member candidate: status=503 kind=error state=source_free error={"code": "unavailable", ...}
>   PROBE inspector zero-member candidate: status=503 kind=error state=source_free error={"code": "unavailable", ...}
>   PROBE detail: status=200 kind=read state=source_free
>   [manifest expected_posts = "120" (control)]
>   PROBE index: status=200 ...   PROBE inspector member candidate: status=200 kind=read state=withheld data_keys=['reason', 'selection']
>   [comparison with criteria_interpretation_id]
>   PROBE document 5000-digit int: status=503 kind=error state=source_free error={"code": "unavailable", ...}
>   PROBE document 5000-digit int / no generated criteria (control): status=200 kind=read state=governed
>   PROBE document string: status=503 ...          / no generated criteria (control): status=200
>   PROBE profile list: status=503 ...             / control: status=200
>   PROBE profile string: status=503 ...           / control: status=200
>   PROBE profile 5000-digit int: status=503 ...   / control: status=200
>   PROBE usage 5000-digit int (field not shown): status=503 ... / control: status=200
>   PROBE profile criteria depth 3000: status=200 kind=read state=governed
>   PROBE human= {... "criteria": [...]} profile= {"interpretation_id": "...", "criteria": [[[[[[[[[[[[[[[[[[[[[[ ...
>   ```
>   Controls that behave as the contract says with generated criteria: R69 (`objective` deleted, `criteria` = `"x"`) and R116 document depth 3,000 give 200 with `human` unreadable.

## C5 — A stored value the server accepts as readable (28 to 32 levels, or a 401-digit integer) makes the bundled client reject the whole detail response

- Lens: L2 (S10-R2-L2-3).
- Tag: hostile-input (value bound mismatch between two modules).
- Proposed severity: MINOR (synthetic input).
- file:line: `src/smi_campaigns/reads.py:30`, `:43-51` (`STORED_DEPTH = 32`) against `src/smi_review/static/client/api.mjs:74-76`, `:81-84`; `docs/local-review.md:532`.
- Expected: S10-G15 / AC3 and R116: a value at or below 32 levels is readable and shown; an unreadable brief is reported as unreadable and the rest of the result stays.
- Actual: server 200 "readable"; the client fails the whole response with its generic `unavailable` error.
- Input: SYNTHETIC (SQL tamper of `campaign_briefs.executable_profile`).
- PRE-EXISTING: no. The client limits (`api.mjs:76`, `:83`) are unchanged from the baseline 8761748, but the server bound `STORED_DEPTH` and the reads that return these values are new (`src/smi_campaigns/reads.py` does not exist at the baseline).
- All instances: every stored value `_decode` passes without a field check (see the hunter text).

#### Verbatim from hunt-L2.md (S10-R2-L2-3)

> ## S10-R2-L2-3 — MINOR (synthetic input) — a stored value that the server accepts as readable makes the bundled client reject the whole detail response
>
> - Class tag: hostile-input (C3 rows 1 and 7; value bound mismatch between two modules).
> - Severity: **MINOR**. Input is **SYNTHETIC** (SQL tampering of `campaign_briefs.executable_profile`; `Brief.from_document` refuses unknown keys, and no documented writer stores these values).
> - `file:line`: `src/smi_campaigns/reads.py:30` and `:43-51` (`STORED_DEPTH = 32` counts levels inside the stored value only, new in the S10-R1-C6 correction) against `src/smi_review/static/client/api.mjs:74-76` (`stack.length > 32` counts the whole response) and `api.mjs:81-84` (a non-finite number fails the response). `docs/local-review.md:532` states the 32-level rule for stored values.
> - Expected: S10-G15 / AC3 — "a brief whose stored document or profile cannot be read ... has exactly `id`, `version` and `unreadable`", and "the rest of the result stays"; R116 — "stored values deeper than 32 levels are unreadable", so a value at or below 32 levels is readable and the detail shows it.
> - Actual: the server returns 200 with the brief as readable for a profile value nested 28 to 32 levels (response nesting 33 to 36) and for a 401-digit integer (JavaScript reads it as `Infinity`). The bundled client then fails the whole response with its generic `unavailable` error: the campaign detail shows no brief, no comparison and no candidate list, and the damaged brief is not reported as `campaigns.unreadable`. The correction of S10-R1-C6 does not reach this range.
> - Reproduction: `OUT/work-L2/test_probe_b.py::test_client_shapes` writes the real route responses to `OUT/work-L2/client_shapes.json`; `node OUT/work-L2/probe_client.mjs` feeds them to the real `createApi` of `src/smi_review/static/client/api.mjs`. Literal output:
>   ```
>   PROBE client-shape depth28: status=200 brief_unreadable=None bytes=3210
>   PROBE client-shape depth32: status=200 brief_unreadable=None bytes=3216
>   PROBE client-shape number1e400: status=200 brief_unreadable=None bytes=3555
>   PROBE client-shape control: status=200 brief_unreadable=None bytes=3155
>   PROBE client depth28 server status 200, response nesting 33 -> client kind: error error: {"code":"unavailable","phase":"read","retry_kind":"same-read","next_action":"retry-read"} briefs: null
>   PROBE client depth32 server status 200, response nesting 36 -> client kind: error error: {"code":"unavailable","phase":"read","retry_kind":"same-read","next_action":"retry-read"} briefs: null
>   PROBE client number1e400 server status 200, response nesting 7 -> client kind: error error: {"code":"unavailable","phase":"read","retry_kind":"same-read","next_action":"retry-read"} briefs: null
>   PROBE client control server status 200, response nesting 7 -> client kind: read error: null briefs: 1
>   ```
> - Instances: every stored value that `_decode` passes through without a field check: `campaign_briefs.executable_profile` (reproduced), extra keys of `campaign_briefs.document` (detail), and the generated `criteria_profile.criteria` of the inspector (finding L2-1, instance 3).

## C6 — `candidate_body_unreadable` is a documented and client-mapped code that no response carries

- Lens: L4 (S10-R2-L4-1).
- Tag: registry-drift / doc-drift.
- Proposed severity: MINOR.
- file:line: `src/smi_campaigns/reads.py:39`, `:339-340`; `src/smi_review/static/client/workspace.mjs:39`; `catalogs.mjs:98`, `:217`; `docs/local-review.md:531`.
- Expected: contract AC4 `body_state`, AC9 Member reasons, R96.
- Actual: the constant is never referenced; the body case is signalled only by `body_state: "unreadable"`.
- Input: REAL (static).
- PRE-EXISTING: no. `git grep candidate_body_unreadable 8761748... -- src docs` gives nothing; `reads.py` and `workspace.mjs` do not exist at the baseline.
- All instances: this one code.

#### Verbatim from hunt-L4.md (S10-R2-L4-1)

> ## S10-R2-L4-1 — `candidate_body_unreadable` is a documented and client-mapped code that no response carries (MINOR)
>
> - Class tag: registry-drift (C5.1) with doc-drift (C4.2). Severity: MINOR. Input: REAL (static; every stored body gives the same result).
> - Location:
>   - `src/smi_campaigns/reads.py:39` defines `CANDIDATE_BODY_UNREADABLE`; nothing references it.
>   - `src/smi_campaigns/reads.py:339-340` gives only `body_state = 'unreadable'` for an unreadable body.
>   - `src/smi_review/static/client/workspace.mjs:39` (`CODE_TEXT.candidate_body_unreadable`) and `catalogs.mjs:98`, `:217` (`inspector.code.candidate_body_unreadable`, EN and KO) are a consumer entry with no emitter.
>   - `docs/local-review.md:531` states "`unreadable` (`candidate_body_unreadable`)".
> - Expected: contract AC4 `body_state` ("`unreadable` (stored body cannot be read; code `candidate_body_unreadable`)"), AC9 Member reasons ("The unreadable codes are `campaign_brief_unreadable`, `candidate_body_unreadable` and `candidate_identity_unreadable`") and R96 ("Each unreadable code and the exclusion code emitted by its owner → the client shows its own catalog text"). The two other unreadable codes are emitted as `unreadable` values (`human.unreadable`, `selection.unreadable`, index and detail items).
> - Actual: no S10 response holds the string `candidate_body_unreadable`. The body case is signalled only by `body_state: "unreadable"`, which the client maps through `BODY_TEXT.unreadable` (`inspector.body.unreadable`). The `inspector.code.candidate_body_unreadable` text can never be shown. The doc test `tests/test_workspace_inspector.py:907` only asserts that the string is present in `docs/local-review.md`, so it passes with no emitter.
> - Reproduction:
>   - `git grep -n "candidate_body_unreadable\|CANDIDATE_BODY_UNREADABLE" -- src tests docs` gives only: `docs/local-review.md:531`, `src/smi_campaigns/reads.py:39` (the definition), `catalogs.mjs:98`, `catalogs.mjs:217`, `workspace.mjs:39`, `tests/test_workspace_inspector.py:907`.
>   - Probe `work-L4/probe_codes.py` (managed run `review-20261126221042-23500`) output: `CANDIDATE_BODY_UNREADABLE references in reads.py: 1` and `literal 'candidate_body_unreadable' occurrences in reads.py: 1`.
> - All instances: this one code. The exclusion code and the other two unreadable codes have emitters.
> - Note: no wrong value reaches a user; the drift is between the code list (docs, contract, client map) and the emitter.

## C7 — `_owner_fault` maps every owner code that ends in `not_found` to 404 `not_found`

- Lens: L4 (S10-R2-L4-2). (L1 noted the same mapping and did not report it: "reaching it needs deleted owner rows".)
- Tag: registry-drift (unknown code at the consumer).
- Proposed severity: MINOR (synthetic input).
- file:line: `src/smi_review/workspace.py:150-151`.
- Expected: contract AC4 Errors: 404 `not_found` is for a missing or foreign-workspace candidate.
- Actual: six internal owner integrity codes also map to 404.
- Input: SYNTHETIC. The reproduction shows the mapping only; no database state that raises these codes through HTTP was built.
- PRE-EXISTING: no. `src/smi_review/workspace.py` does not exist at the baseline 8761748 (`git grep _owner_fault 8761748... -- src` gives nothing).
- All instances: the one suffix rule; six owner codes (see the hunter text).

#### Verbatim from hunt-L4.md (S10-R2-L4-2)

> ## S10-R2-L4-2 — `_owner_fault` maps every owner code that ends in `not_found` to 404 `not_found` (MINOR, SYNTHETIC)
>
> - Class tag: registry-drift (C5.2, unknown code at the consumer). Severity: MINOR. Input: SYNTHETIC (needs a support row whose observation, derivation, dataset member or interpretation no longer resolves; no documented path deletes these rows).
> - Location: `src/smi_review/workspace.py:150-151` (`if error.code.endswith('not_found')`).
> - Expected: contract AC4 Errors: "A missing or foreign-workspace candidate gives 404 `not_found`." Other owner failures are not a missing selection; the fallback of `_owner_fault` for them is 503 `unavailable` with retry kind `same-read`.
> - Actual: the suffix match also turns the internal integrity codes of the composed owner reads into 404: `ingested_support_not_found` (`support/reader.py:212`), `evidence_set_member_not_found` (`evidence_sets/reader.py:104`), `evidence_set_not_found` (`:79`), `knowledge_interpretation_not_found` (`queries/store.py:238`), `knowledge_query_member_not_found` (`:213`) and `knowledge_query_result_not_found` (`:205`). For an existing candidate the client then shows `inspector.notFound` ("This evidence selection was not found") and, per `workspace.mjs:255-256`, replaces a `stale` view with not-found.
> - Reproduction: `work-L4/probe_codes.py` through the managed wrapper, literal output:
>   ```
>   comparison_candidate_not_found -> 404 not_found
>   ingested_support_not_found -> 404 not_found
>   evidence_set_member_not_found -> 404 not_found
>   knowledge_interpretation_not_found -> 404 not_found
>   knowledge_query_member_not_found -> 404 not_found
>   evidence_set_not_found -> 404 not_found
>   invalid_interpretation_selection -> 503 unavailable
>   ```
> - All instances: the one suffix rule; the six owner codes above reach it from `read_candidate_evidence`. `campaign_not_found` and `comparison_candidate_not_found` are the two intended codes.
> - Limit of this evidence: I did not build a database state that raises these codes through HTTP; the probe shows the mapping only.

## C8 — `src/smi_review/api/AGENTS.md` says a withheld envelope carries only `selection` and `reason`; the code also returns `availability`, `members` and `exclusion`

- Lens: L4 (S10-R2-L4-3).
- Tag: doc-drift.
- Proposed severity: MINOR (the hunter marks low confidence: the sentence is the one AC14 prescribes, while AC7 lists the extra keys; it may be a question of intent).
- file:line: `src/smi_review/api/AGENTS.md:13` against `src/smi_campaigns/reads.py:303`, `:322`.
- Expected: contract AC7 Withheld envelope; `docs/local-review.md:534`.
- Actual: the AGENTS.md sentence states "only" the two keys.
- Input: REAL (R40 and R47 inputs).
- PRE-EXISTING: no. The baseline `src/smi_review/api/AGENTS.md` (11 lines) has no "carries only" sentence.
- All instances: this one sentence.

#### Verbatim from hunt-L4.md (S10-R2-L4-3)

> ## S10-R2-L4-3 — `src/smi_review/api/AGENTS.md` says a withheld envelope carries only `selection` and `reason`; the code also returns `availability`, `members` and `exclusion` (MINOR, low confidence)
>
> - Class tag: doc-drift (C4.1). Severity: MINOR. Input: REAL (R40 and R47 inputs).
> - Location: `src/smi_review/api/AGENTS.md`, S10 paragraph ("a withheld envelope carries only `selection {kind, candidate_id}` and the closed `reason` (`restricted` or `unavailable`)") against `src/smi_campaigns/reads.py:303` (`exclusion=SYNTHETIC_EVIDENCE_EXCLUDED`) and `:322` (`availability='unavailable', members=members`).
> - Expected: contract AC7 Withheld envelope lists `availability` and `members` (every member blocked) and `exclusion` (synthetic) as keys of the withheld `data`; `docs/local-review.md:534` states the same.
> - Actual: the AGENTS.md sentence states "only" the two keys. It is the sentence that AC14 prescribes, so the contract disagrees with itself (AC14 against AC7); the code follows AC7.
> - Reproduction: `git grep -n "carries only" -- src/smi_review/api/AGENTS.md` gives the sentence; `git grep -n "_withheld(candidate_id" -- src/smi_campaigns/reads.py` gives lines 303, 305 and 322 with the extra fields. Tests R40/R47 (`tests/test_workspace_inspector.py`, in the 4783-pass run) assert the extra keys.
> - Why low confidence: the wording is contract-mandated (AC14). Treat it as a QUESTION if the owner wants the AC14 sentence kept verbatim.
