# S07 review round 2: independent specification review

Reviewer: Orca worker (task `task_3bd7ff56afc7`). Repository `integration/pilot-roadmap`, product range `9677c42..b30b540` (HEAD `37da30c`; the product tree equals `325c200`). No repository file was modified except this report and `.scratch/pilot-roadmap/reviews/S07-r2-benchmark.json`.

## Verdict

**NOT PASS: 0 BLOCKER, 1 MAJOR, 2 MINOR actionable findings.**

The implementation satisfies S07-A01 through A05. All checks I ran passed: the 174-test focused suite, the complete shared check (1200 Python tests, 49 Node tests, lint, docs/ERD/symlinks, catalogs) and my reproduction of the reference benchmark. S07-A06 is not fully satisfied:
- **S07-R2-F1 (MAJOR):** the index and verifier treat every observed field value as free text. That includes the platform, namespace and kind inside `author_account`, URL fields and ISO dates. Common question words such as `TikTok`, `video`, `https`, `2026` or `10` therefore hit every post. An informative non-matching question stops returning an empty result.
- **S07-R2-F2 (MINOR):** user-visible copy and docs still state the old "at most 100 recent publications" bound.
- **S07-R2-F3 (MINOR):** brief derivation removes exclusion values by raw substring, which creates fragment terms and discards real positive terms.

## Per-criterion verification

| Criterion | Verdict | Evidence |
| --- | --- | --- |
| **S07-A01**: ≥1,000 posts / 200 publications, brand only in old publications, no explicit terms, derived scope pinned | **VERIFIED** | My benchmark run (`tools/benchmark_retrieval.py`) builds 1,000 posts in 200 publications through public owners. For `old_ko`, `old_ja`, `old_latin` and `exact_target` the derived-scope query returns exactly the old support (`ids == [expected]`). The installed `assistant.ask` path (no explicit terms) returns the old Latin support, and the comparison path keeps the old account. The pinned `query_scope` carries `compiler_version`, normalization, index and ranking versions, `logical_terms`, `derived_targets`, `catalog_contexts`, `diagnostics`, `selection_mode`, and the digest in coverage and answer configuration (`src/smi_knowledge/queries/scope.py:27-110`, `src/smi_assistant/store.py:77-90`). The CJK rules are in `terms.py:92-109`. Tests: `test_retrieval_terms.py` (NFKC, full-width, decomposed, mixed-script, gram rules), `test_catalog_target_only_matches_chosen_successor_and_questions_pin_catalog_context`, `test_selected_fields_only_and_cjk_fields_do_not_combine_grams`, `test_alias_*`. The precision defect in F1 does not stop the required old-brand retrieval. It is recorded under A06. |
| **S07-A02**: comparison includes the old eligible account despite a competitor with >100 posts; account/unresolved/materialization/inspection bounds reported | **VERIFIED** | My own end-to-end probe through `CampaignStore.prepare_current_comparison`: one old account (captured 2026-01) plus 150 newer posts from one competitor, no date window. Candidates are `['old-eligible','competitor']`. The manifest holds 4 members (1 + 3). Coverage reports `metadata_inspections=151`, `candidate_inspections=151`, `distinct_accounts_considered=2`, `distinct_accounts_selected=2`, `unresolved_account_members=0`, `account_limit=100`, `per_account_evidence_limit=3`, `materialized_members=4`, `result_limit_reached=True`. An exact retry reopens the identical manifest. Code: `selection.py:43-76` (one best bundle per account, then round-robin to 3, 100-account and 100-member caps), `_matches` admits non-matching accounts in `accounts` mode (`selection.py:25-28`). Tests: `test_account_selection_is_distinct_first_then_three_per_account`, `test_account_cap_and_per_account_bound_both_continue`, `test_more_than_100_accounts_preserves_overflow_continuation`, `test_publication_window_precedes_account_caps_and_pins_exact_retries`. |
| **S07-A03**: purge with source, permanent tombstone, process/display denial filters only, historical reopen exact | **VERIFIED** | `purge()` (`retrieval/lifecycle.py:9-14`) is called from revoke (`evidence.py:275`), inherited purge (`dependencies.py:86`), selected-source reconciliation in `LiteralCandidates.inspect` (`candidates.py:87-90`) and `IngestedEvidence.read` (`support/reader.py:186-194`), and `rebuild` (`lifecycle.py:35-38`). `rebuild` skips tombstoned rows. Passing tests: `test_physical_purge_and_rebuild_remap_cannot_resurrect_observation[revoke/retention/expiry]` (physical term arrays emptied, tombstone set, restore, rebuild, remap, migrate and a new mapper cannot repopulate; the saved manifest reopens identically; a genuinely new capture is separate evidence), `test_rebuild_joins_idle_caller_transaction_and_races_with_withdrawal`, `test_inherited_deadline_reconciles_before_index_admission`. My own probe: `can_process=False` (display search), `can_display=False` (display search) and `can_display=False` (process search) each leave `retrieval_purged=False` with index terms intact, and the restored permission makes the post searchable again. New selection requires process, retain and the requested purpose (`candidates.py:97-99`). Materialization rechecks (`queries/store.py:108`), and the assistant guard requires retain for indexed queries (`smi_assistant/store.py:142` and `:168`). |
| **S07-A04**: inspection budget 5,000 default, 1..10,000; members 1..100; answers ≤20; both components reported; bound reached → `result_limit_reached` + progressing continuation; p95 ≤ 2 s benchmark | **VERIFIED** | Bounds are validated in `QueryScope.__post_init__` (`scope.py:58-60`). Assistant `limit ≤ 20` is required in `smi_assistant/store.py:61`. `select_page` charges metadata and candidate inspections separately (`selection.py:94-120`) and counts rejected and duplicate work (`:130-135`). Tests: `test_work_budget_advances_through_rejected_and_duplicate_candidates[1,2,3,7,5000]`, `test_member_cap_preserves_ranked_remainder_and_exact_page_retry`. **I reproduced the benchmark**: exit 0, 0 errors, p95 ≤ 0.269 s in every category (max GIN p95 0.269 s `common`, 0.268 s `unknown_dates`, 0.256 s `prolific_accounts`), every page at 2,000 inspections, 20 fresh samples and 5 warmups per category, alternating GIN/posting backend, PostgreSQL 16.15, Apple M3 Pro, load average at start 6.5/29.9/39.3. Record: `.scratch/pilot-roadmap/reviews/S07-r2-benchmark.json` (plans, settings, index sizes, profile, retry-cache timing). Extra probe at 3,000 posts / 600 publications with the default bound: pages of 2,500 + 2,500 inspections took 0.22–0.42 s. An old rare brand outside the first window correctly returned `result_limit_reached=True` with a continuation, not a completeness claim. |
| **S07-A05**: exact retries stay digest-stable; distinct page request IDs; validated opaque cursors; frozen committed frontier | **VERIFIED** | `search` locks and reopens by workspace/request before selection (`queries/store.py:79-90`). Assistant and campaign callers reopen before consulting current catalogs (`smi_assistant/store.py:66-74`, `smi_campaigns/store.py:345-350`). The cursor is a random UUID that points at `knowledge_query_pages` state. The state is bound to workspace, context digest, actor id and kind, purpose, synthetic flag and method (`selection.py:84-89`). It holds only the integer frontier, the keyset position, owner IDs and flags. Index/normalization/ranking versions are checked (`:81-82`). The frontier is `max(frontier_position)` read after the exclusive workspace publication lock that `publish` also takes (`publications/store.py:36-53`, `selection.py:91-93`). The identity column is allocated only under that lock. Tests: `test_late_committed_backdated_publication_cannot_enter_or_suppress_frozen_frontier`, `test_transaction_started_earlier_but_published_later_stays_outside_cursor`, `test_legacy_retry_does_not_accept_new_controls_or_recompile_context`, `test_installed_callers_pin_70_word_bounded_compilation_and_exact_retries`, plus the page-retry tests. My A02 probe also confirmed an exact retry reopens the pinned manifest. |
| **S07-A06**: pure `derive_scope` wired into question form (incl. blank non-null scope), default current-comparison form, `ask-knowledge`/`prepare-current-comparison`, graph seeds; behaviour; documentation; checks | **FAILED** (F1; related F2, F3) | Wiring is verified. `derive_scope` is called in `KnowledgeAssistant.ask`, which serves the HTTP form (`smi_review/app.py:617`) and the CLI. It is also called in `CampaignStore.prepare_current_comparison` and `KnowledgeGraph.search`. `test_installed_cli_question_current_comparison_and_blank_question_form` passes. Explicit terms stay literal. Generic termless questions are diagnosed browse, and one-character CJK is insufficient and not browse. Generated profiles and exclusion-only criteria are not positive interests. The scope is pinned in the query, and the answer configuration and comparison coverage carry the digest, compiler and context. ADR 0024, owner `AGENTS.md` pairs, `docs/{knowledge,data-model,campaigns,architecture,development}.md` and the ERD are updated, and the docs/ERD/symlink check passes. **Failing sub-requirement:** "informative nonmatches stay empty" for natural questions (F1). The spec's "coverage text in the UI reports the actual bounds" is not met in the static copy (F2). Brief derivation is imprecise for exclusion values (F3). |
| Shared checks | **VERIFIED** | Complete shared check at HEAD: exit 0, 1200 Python tests passed in 773 s, 49 Node tests, lint, documentation links/ERD coverage/instruction symlinks and client catalogs passed. Focused suite: 174 passed. |

## Findings

### S07-R2-F1 — MAJOR — VERIFIED FAILURE
Structural and non-prose field values (identity components, URLs, ISO dates) are indexed and matched as literal text, so common question words match every post.

- **Related requirement:** A06 "informative nonmatches stay empty" and A01 "selected fields only". Product-owner constraint: "Selected observed captions, handles and native IDs have equal literal weight." ADR 0024: "Native identity and observed caption/handle values have equal weight."
- **Code:**
  - `src/smi_ingestion/retrieval/terms.py:55-64` (`strings` flattens every dict value, so the platform, namespace and kind strings of an `author_account` identity become text).
  - `terms.py:67-89` (`index_terms`).
  - `src/smi_ingestion/retrieval/lifecycle.py:47-51` and `candidates.py:146-149`. Both build `values=[native_id, value]` for every observed field, including `url`, `post_url` and `published_at`.
  - `src/smi_knowledge/queries/scope.py:17`: `FUNCTION_WORDS` suppresses `account`, `accounts`, `post`, `posts`, `creator` and `creators`, which hints that the same structural-label leakage was seen and worked around only for those words.
- **Evidence:**
  - A pure-function check: `index_terms(['content-123', {'platform':'tiktok','namespace':'public','kind':'account','native_id':'creator_x'}])` returns `w:account, w:content, w:creator, w:public, w:tiktok, w:x, w:123`. `logical_hits` returns a hit for `tiktok`, `public` and `account`.
  - A public-API probe with posts shaped like the TikTok adapters (`caption`, `author_account`, `published_at`, `url` fields; captions `alpha skincare haul` / `beta lipstick review` / `gamma travel vlog`; none mentions the queried brand):

    | Question | Derived terms | Members returned |
    | --- | --- | --- |
    | `Zzzbrand` (control) | `zzzbrand` | **0** |
    | `Which TikTok posts mention Zzzbrand?` | `tiktok, zzzbrand` | **3** |
    | `Which video mentions Zzzbrand?` | `video, zzzbrand` | **3** |
    | `Zzzbrand in 2026` | `2026, zzzbrand` | **3** |
    | `Show 10 posts about Zzzbrand` | `10, zzzbrand` | **3** |
    | `Zzzbrand https` | `https, zzzbrand` | **3** |

    The same applies to a brand that has no posts and to pilot data that is all TikTok: any question naming the platform returns arbitrary posts.
- **Expected vs actual:** expected an empty, informative non-match (and no padding of ranked results with posts that match only a platform, URL or date token). Actual: derived OR terms hit structural strings, so those posts become matches, consume the 20-member answer bound, and enter the model's supplied facts as support for a question they do not answer.
- **Suggested correction:**
  - Index and verify only human-text values: captions, handles and nicknames, entity native IDs, and for ExternalKey-valued fields only the `native_id` component. Exclude URL, date and key-structure strings (platform, namespace, kind).
  - Bump `INDEX_VERSION` so the migration rebuilds. Rebuild remains idempotent for non-tombstoned rows.
  - Add a regression test that `Which TikTok video mentions <absent brand>?` and `<absent> in 2026` return no members.

### S07-R2-F2 — MINOR — VERIFIED FAILURE
User-visible coverage copy and docs still report the old 100-publication bound.

- **Related requirement:** spec "UI reads": "Coverage text in the UI reports the actual bounds". `CLAUDE.md`: keep docs aligned with implementation.
- **Code:**
  - `src/smi_review/query_views.py:41`: "At most 100 recent publications are examined."
  - `src/smi_review/answer_views.py:21`: "At most 100 recent publications, 20 members and 100 exact facts."
  - `src/smi_review/graph_views.py:126`: "Search examines at most 100 recent publications."
  - `src/smi_monitoring/context/store.py:53` (docstring) and `docs/monitoring.md:122` ("at-most-100 newest committed publications").
- **Evidence:** `git grep` finds these strings, no test pins them, and the campaign page copy was updated in the same change (`src/smi_review/views.py`), so the other pages were missed. Actual behavior is a frozen-frontier window with a 5,000 combined inspection budget (default 2,500 publication-support references), configurable 1..10,000.
- **Expected vs actual:** all pages (search, question, graph) and docs describe the actual bound and window-local, non-complete coverage. Actual: they claim 100 publications.
- **Suggested correction:** replace the sentences with the actual bound (5,000 default combined metadata and candidate inspections, up to 100 members, window-local ranking, `result_limit_reached` plus continuation) in the four places and `docs/monitoring.md`.

### S07-R2-F3 — MINOR — VERIFIED FAILURE
Exclusion values are removed from brief prose by raw substring, creating fragment terms and dropping positive terms.

- **Related requirement:** A06 and product-owner constraint "removal never leaves a fragment of another word as a new term". Generated or exclusion-only criteria must not become positive interests.
- **Code:** `src/smi_knowledge/queries/scope.py:145-148` (`prose.replace(excluded, ' ')`).
- **Evidence** (pure call to `derive_scope`):
  - `objective='skincare for women'` with `exclude: 'men'` gives `logical_terms=('skincare','wo')`.
  - `objective='Find skincare creators'` with `exclude: 'skin'` gives `logical_terms=('care',)`. The real term `skincare` is lost and a fragment is invented.
- **Expected vs actual:** only whole exclusion runs are masked (boundary-aware, as the alias path does), and the positive term `skincare` or `women` is retained. Actual: the fragments `wo` or `care` become derived interests that rank (`logical_hits`) unrelated support.
- **Impact:** limited to brief ranking priority, because accounts mode admits non-matching eligible accounts.
- **Suggested correction:** remove an exclusion only where its normalized runs match whole runs of the normalized prose (same span-masking approach as aliases), and add a regression test with these two inputs.

## Observations (not findings)

- `Database.migrate()` now runs `rebuild` for every workspace. Measured at 3,000 posts: 1.26 s and 1.32 s per call (linear in observations, one transaction holding row locks). Migration is an explicit operator command, so I did not count it as a defect.
- `LiteralCandidates.inspect` takes `FOR UPDATE` on every inspected observation (up to the inspection budget) until commit. This serializes overlapping concurrent searches. It is a deterministic order, and no deadlock cycle was found.
- Graph text seeds use derived typed targets only. Without a catalog alias they fall back to the explicit full-phrase literal, so derived logical terms are not used for graph seeds. The graph node text filter was already a whole-phrase substring.
- The 1,000-post / 200-publication scenario of A01/A04 is exercised by `tools/benchmark_retrieval.py` (manual), not by a pytest; the suite tests the same rules at small scale.
- Korean particles attached to short nouns (for example `삼성이`) do not satisfy the two-distinct-gram rule against `삼성전자`. That is the specified CJK rule, not a defect.

## Commands run

All run from the repository root, one at a time. No live provider calls; no secrets read or printed.

| Command | Result |
| --- | --- |
| `git diff 9677c42..b30b540 -- . ':!.scratch'` and targeted reads of the files above | reviewed |
| `uv run --locked pytest -q tests/test_s07_r1_fixes.py tests/test_pilot_retrieval.py tests/test_retrieval_terms.py tests/test_knowledge_queries.py tests/test_assistant.py tests/test_current_comparisons.py tests/test_graph.py tests/test_knowledge.py tests/test_publications.py tests/test_cli.py tests/test_monitoring_promotion.py --maxfail=3 -p no:cacheprovider` | 174 passed in 93.44 s |
| `uv run --locked python tools/benchmark_retrieval.py --output .scratch/pilot-roadmap/reviews/S07-r2-benchmark.json` | exit 0, 0 errors, max GIN p95 0.269 s |
| `uv run --locked python tools/check.py` | exit 0; 1200 Python tests passed in 773 s; 49 Node tests; lint, docs/ERD/symlinks and catalogs passed |
| Probes (scratchpad `…/scratchpad/probes/`, run with `PYTHONPATH=tests:src uv run --locked pytest -p conftest --import-mode=importlib` against temporary schemas): `probe_scale.py` (3,000-post default-bound page timing and `db.migrate`), `probe_wildcard.py` (F1), `probe_a02.py` (A02 end to end), `probe_denial.py` (process/display denial without tombstone) | scale: 0.22–0.42 s per default page, migrate 1.3 s; wildcard: F1 table above; A02 and denial: passed |
| Pure-function probes of `index_terms`/`logical_hits` and `derive_scope` | F1 and F3 evidence above |
| `git grep` for stale bound wording | F2 evidence above |
