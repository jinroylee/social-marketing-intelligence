# S10 round 2 — hunt L3 (composition and regression)

Review head: code `88dc5235a2a9` (tree HEAD `e081f29`). Ticket base `8761748`. Correction range `a44155c19661..88dc5235a2a9`.

Findings: 1 (MAJOR 1, MINOR 0).

## S10-R2-L3-1 — `published_at` of a multi-post observation is one arbitrary post's date, shown on every item (MAJOR)

- Class tag: behaviour-change / composition (date borrowed from a sibling subject). New defect of the S10-R1-C1 correction (before the correction these items had `published_at: null`).
- Severity: MAJOR (wrong result on a reachable input that AC4 covers). Not a re-report of S10-R1-C1: the C1 correction reaches single-post observations; this is the case its `LIMIT 1` rule gets wrong.
- Input: REAL for the observation (made by the installed `brightdata-tiktok` collector and mapper through `IngestionRunner.ingest`, with a posts response of 5 rows, the adapter's documented shape; `num_of_posts` is up to 10). The comparison candidate, its dataset membership and its support rows were installed with SQL, in the same way as the tree helper `big_candidate` (`tests/test_workspace_inspector.py:66`). I did not run an end-to-end current-knowledge comparison over that run; see "Reachability".
- Location:
  - `src/smi_ingestion/support/reader.py:330-333` — `SELECT value FROM field_assertions WHERE derivation_id=%s AND field='published_at' AND state='observed' ORDER BY id LIMIT 1` (no subject/entity condition; assertion IDs are random UUIDs).
  - `src/smi_campaigns/reads.py:398` — `'published_at': value['published_at']` is copied to every observed item of the member, whatever entity the item's assertion belongs to.
  - Docs that state the wrong rule as safe: `docs/local-review.md:527` ("it never comes from another date"), docstring `src/smi_ingestion/support/reader.py:249-253`.
- Expected:
  - Contract AC4 `observed` (S10-contract.md:72): `published_at` is the stored value of *that observation's* `published_at` field assertion; AC4 "Separate dates" (S10-contract.md:88): "A null date stays null; it is never replaced with another date". S10-R1-C1 instruction: "The date must not come from another date".
  - The repository's own rule for the same data: `src/smi_review/quality/AGENTS.md` ("source publication dates belong to their content subject. Do not borrow dates or claims from sibling posts"); `src/smi_review/quality/sources.py:16-24` and `src/smi_knowledge/graph/store.py:156-161` bind the date to the assertion's `subject_id` and return `None` when dates of one member differ.
  - So an item of post X must show post X's stored `published_at`, or null when the date cannot be attributed; never post Y's date.
- Actual: one derivation holds one observed `published_at` assertion per post. The read takes the one with the lowest assertion UUID and reports it on all items of the observation. 4 of 5 captions show another post's publication date; which date wins is random per ingestion (UUID order).
- Reachability (every instance of the class):
  - `src/smi_ingestion/adapters/bright_data.py:451-557` — one posts observation maps every returned row; each row adds a `published_at` assertion for its own content key.
  - `src/smi_ingestion/adapters/tiktok_web.py:173-179, 439-442` — one profile observation maps every item of the item list, each with its own `published_at`.
  - Not affected (one post per observation): frozen snapshot (`evidence_sets/snapshot.py:171`), `offline-keyword-json`, `tiktok_keyword`, html/json fixtures, monitoring promotion. The fixture of the C1 regression test is of this kind, so `test_real_candidate_observed_items_carry_stored_published_at` passes; its helper `stored_published_at` asserts the implementation's own reading.
  - Current-knowledge comparisons take support from published observations of any adapter (`src/smi_campaigns/AGENTS.md`: "one permitted published observation is sufficient"), so the inspector (both modes use `_values`) reads such members.
- Reproduction: probe `OUT/work-L3/test_l3_probe.py::test_probe_published_at_multi_post_observation` (5 post rows with `create_time` 2026-01-01 … 2026-05-01 in one Bright Data posts response; support rows on the 5 caption assertions; `GET /api/v1/evidence/candidates/{id}`).

  Command:
  `dbtest_lock.sh --managed review -- uv run --locked pytest -c pyproject.toml -p conftest <OUT>/work-L3/test_l3_probe.py -q -s -p no:cacheprovider`

  Literal output (run `review-20261127092846-46522`):
  ```
  INGEST completed 2
  POLICY {'can_process': True, 'can_display': True, 'can_retain': True, 'revoked': False, 'expires_at': None}
  STORED published_at assertions in ONE derivation: 5 {'7553300000000000002': '2026-03-01T12:00:00+00:00', '7553300000000000004': '2026-05-01T12:00:00+00:00', '7553300000000000003': '2026-04-01T12:00:00+00:00', '7553300000000000001': '2026-02-01T12:00:00+00:00', '7553300000000000000': '2026-01-01T12:00:00+00:00'}
  STATUS 200 governed available None
  ITEM post 7553300000000000004 value caption of post 4 | reported published_at 2026-03-01T12:00:00+00:00 | stored date of this post 2026-05-01T12:00:00+00:00 | MISMATCH
  ITEM post 7553300000000000001 value caption of post 1 | reported published_at 2026-03-01T12:00:00+00:00 | stored date of this post 2026-02-01T12:00:00+00:00 | MISMATCH
  ITEM post 7553300000000000002 value caption of post 2 | reported published_at 2026-03-01T12:00:00+00:00 | stored date of this post 2026-03-01T12:00:00+00:00 | MATCH
  ITEM post 7553300000000000003 value caption of post 3 | reported published_at 2026-03-01T12:00:00+00:00 | stored date of this post 2026-04-01T12:00:00+00:00 | MISMATCH
  ITEM post 7553300000000000000 value caption of post 0 | reported published_at 2026-03-01T12:00:00+00:00 | stored date of this post 2026-01-01T12:00:00+00:00 | MISMATCH
  MISMATCHES 4 of 5
  ```
- Limit of this evidence: the policy of the observation was not changed; the candidate was SQL-installed on a frozen dataset row, not produced by `prepare_current_comparison`. A verifier who needs the full user path must build a current-knowledge comparison over a published Bright Data (or tiktok-web) run.

## Probes run (no finding)

1. Correction diff read in full (`git diff a44155c19661 88dc5235a2a9 -- src docs`); full-range diff of `store.py`, `app.py`, `router.py`, `http.py`, `evidence.py`, all AGENTS.md and the secondary docs. The test diffs were read only where a probe needed them.
2. `excerpt` path rule (`test_probe_excerpt_shapes`, same run): judgment `reason` cut, nested `detail.reason` / member `reason` / top-level `reason` not cut; list-of-lists cut and marked on the holder; a stored `truncated_fields` key is replaced by the computed list. A list of strings under an exempt or `*_at` key is cut (`{'kind': [2000], 'truncated_fields': ['kind']}`), but no read returns such a shape (`_readable_brief` / `_readable_body` / `_readable_account` require strings there), so not reported.
3. Order of owner reads after C3/C4 (`reads.py:274-306`, by reading): `KnowledgeQueries.validity` now runs before the dataset and ingestion checks and outside the `try`; it has no synthetic check and raises only `knowledge_interpretation_not_found` (rows are never deleted, `support_state` is updated), so the synthetic / incomplete withheld outcomes are unchanged. `display_ids=[]` gives no expiry (`shown` is an empty set, not "all").
4. `check_dataset` for zero-member frozen candidates (by reading): `evidence_sets` rows are never deleted in `src`, so no new 404 path on real data.
5. `_too_deep` bound 32 against the response path (by reading): `json_response` has no depth check, so a readable depth-32 value does not turn into a 500.
6. `campaign_page` with `_readable_brief` (by reading): every document that `Brief.document()` writes satisfies it (catalog_id, criteria fields, `value` null or string); callers are the `GET /` probe and `list_campaigns(after/limit)`.
7. `views.page(translated=True)` (by reading): only `GET /` uses it; `legacy-content`/`legacyNote` consumers (`review.css`, `tests/client/http-integration.mjs`) still get the legacy wrapper on legacy pages.
8. Client `governedState` early return (by reading): the server sends a governed envelope only with `available`, `partial` or `review_required` (all-blocked is withheld), so no real response loses values.
9. Stale prose: `git grep` in `docs`, AGENTS.md and `implementation-roadmap` for `S10` as future work, `legacy-content`, "Loaded evidence", "home page", "permits display", "returned members", key counts (65/66), table count (86). No stale sentence found beyond the `published_at` sentence in finding 1.
10. Not done: the full suite (the staged record and log were used), client Node tests, an end-to-end current-knowledge comparison over a multi-post run, and a row-by-row check of R1–R123 against the tests (classes (e) locale table, (g) legacy parity and most of (i) were not probed in this pass).
