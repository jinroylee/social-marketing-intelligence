# S10 round 1 — hunt L4 (contracts and drift)

Review head: worktree HEAD `27e777f` (contains code head `a44155c19661`). Base `8761748e`.
Paths below are relative to the source tree. Probe files are in `work-L4/`.

Summary: 3 findings (0 BLOCKER, 0 MAJOR, 3 MINOR), 4 potential risks, 1 question.

The code lists agree across emitter, client map, catalog and docs (member reasons 3, exclusion 1, unreadable codes 3, body states 6, view states 8, withheld reasons 2). The R27 grep returns no hit. The 14 AC14 statements are present in their files. The 44 `CLAUDE.md` files are symlinks to `AGENTS.md`. `node tools/check_client.mjs` passes. The locale command and the response shapes match AC4, AC10 and AC11 on real PostgreSQL.

## Findings

### S10-R1-L4-1 — doc-drift — MINOR

- **Where:** `docs/user-guide.md:295` against `src/smi_review/static/client/workspace.mjs:164,200-201,223`.
- **Expected:** The doc line says: "Open the campaign from `/` and inspect the frozen comparison. Then try **Compare current knowledge** and **Recommend and save automatically**." Root `CLAUDE.md` requires `docs/` to stay aligned with the current implementation. Before S10, the home card linked to `/campaigns/{id}` (base `src/smi_review/views.py:129`), the page that holds both actions.
- **Actual:** A campaign opened from `/` now opens the source-free client detail (`/?campaign=ID`). That screen has no comparison view, neither action, and no link to `/campaigns/{id}`, `/comparisons/{id}` or `/shortlists/{id}`. A saved shortlist appears only as a count. The two actions exist only in `src/smi_review/views.py` (legacy pages). The legacy campaign page is reachable from `/` only through the planning page (`src/smi_review/planning_views.py:18`) or a typed URL.
- **Reproduction (REAL: any saved campaign with a comparison and a shortlist):** `node work-L4/probe2.mjs` (real `mountWorkspace`, the test element tree, index with one campaign and its detail with one comparison and one shortlist):
  ```
  hrefs: [
    '/?campaign=11111111-1111-4111-8111-111111111111',
    '/campaigns/11111111-1111-4111-8111-111111111111/edit',
    '/campaigns/11111111-1111-4111-8111-111111111111/planning',
    '/?campaign=11111111-1111-4111-8111-111111111111&candidate=33333333-3333-4333-8333-333333333333'
  ]
  detail text: Objective textCreated by local-marketer · 2026-11-01T00:00:00+00:00Brief 1 · 1 saved shortlist revisionsRevise briefMeasurement plans and decision notesBrief historyBrief 1Objective textLComparisonsComparison prepared 2026-11-01T00:00:00+00:00Frozen datasetInspect candidate 1Saved shortlist revisions: 1
  mentions shortlist id: false links to legacy campaign page: false
  ```
  `git grep -c "Compare current knowledge\|Recommend and save automatically" -- src` gives only `src/smi_review/views.py:4`.
- **Instances:** `docs/user-guide.md:295` is the only doc line found that sends the reader from `/` to the legacy campaign actions. `docs/local-review.md:104` (step 5, "The campaign page lists the comparisons and every saved shortlist revision") is still true for `/campaigns/{id}`, but the docs no longer say how to reach that page from `/`.

### S10-R1-L4-2 — doc-drift (contract C3.9, source links) — MINOR

- **Where:** `src/smi_review/workspace.py:66` against `docs/local-review.md:534` and contract AC4 "Source links".
- **Expected:** AC4: the reference is kept only "with a non-empty host and no user name or password". The doc says: "Source links are HTTP(S) with a host and no user information".
- **Actual:** `source_link` tests `bool(parsed.netloc)`, not the host. A reference with a port and no host is returned, and the client renders it as an `href` (`workspace.mjs:286-287`).
- **Reproduction:** `dbtest_lock.sh --managed review -- uv run --locked python -B work-L4/probe1.py` (run `review-20261126143137-93154`):
  ```
  'http://:80/p' -> new 'http://:80/p' | legacy link
  'https://:443' -> new 'https://:443' | legacy link
  'https://@example.com/p' -> new None | legacy link
  ```
- **Input:** REAL but rare. `SourceReference.original` (`src/smi_ingestion/contracts.py:13`) has no URL check, so an imported snapshot can store this value. No file in the tree holds one.
- **Instances:** `workspace.py:66` (new). The legacy check `src/smi_review/views.py:306` has the same host gap and is PRE-EXISTING. The two checks also disagree on an empty user name (`https://@example.com/p`): the new one refuses it, the legacy one links it.
- **Note:** S10-G18 says to keep the installed link check, and the installed check has this gap. The defect is that the contract and the doc state a host rule that neither check applies.

### S10-R1-L4-3 — registry-drift (C5.2, unknown status shown as the good state) — MINOR

- **Where:** `src/smi_review/static/client/workspace.mjs:89-92` (`governedState`).
- **Expected:** AC9: an unknown code shows the `inspector.state.unavailable` text. R30 requires this for an unknown member reason and an unknown body state. `docs/local-review.md` says: "an unknown code shows the unavailable text".
- **Actual:** A governed envelope whose `availability` is not `partial` or `review_required` maps to the view state `available`, which has no recovery text. This includes an unknown value, null and `unavailable`. The other four maps fall back to the unavailable text through `codeText`; this value does not.
- **Reproduction (SYNTHETIC: the server emits only the four known values):** `node work-L4/probe3.mjs`:
  ```
  "available" -> available
  "partial" -> partial
  "review_required" -> review_required
  "unavailable" -> available
  "future_availability" -> available
  null -> available
  undefined -> available
  withheld future reason -> unavailable
  ```
- **Instances:** only `governedState`. `withheldState` fails closed for an unknown withheld reason.

## Potential risks (no reproduction of a wrong result)

1. **Catalog key name in the contract.** AC6 and R6 name the key `inspector.body.truncated`. AC9 names `inspector.body.<body_state>`. The code follows AC9 (`inspector.body.withheld_truncated`) and adds `inspector.truncated`. `git grep "inspector.body.truncated" -- src docs tests` has no hit. The shown text is the same, so this is an inconsistency inside the contract.
2. **Every owner code that ends in `not_found` becomes 404.** `src/smi_review/workspace.py:112` maps by suffix. An existing candidate whose dependency is missing (`evidence_set_not_found`, `evidence_set_member_not_found`, `ingested_support_not_found`, `knowledge_query_result_not_found`, `knowledge_query_member_not_found`, `knowledge_interpretation_not_found`) would show `inspector.notFound`, not the unavailable state. AC4 gives 404 only to a missing or foreign-workspace candidate. I did not build such a state.
3. **`docs/architecture.md:57` names owners that the facade does not call directly.** The sentence is the AC14 wording. `ReviewWorkspace` calls `CampaignStore`, `EvidenceSetReader.list_sets` and `KnowledgeStore.list_catalogs`. `IngestedEvidence` and `KnowledgeQueries` are composed inside `smi_campaigns/reads.py`.
4. **Two doc lists omit the new table owner.** `docs/user-guide.md:69` lists what `smi-ingest migrate` installs, without the locale preference. The schema-owner list at `docs/data-model.md:5-20` does not link `src/smi_review/preferences/schema.sql` (the new section at line 1636 does). Both are omissions, not false statements.

## Question (not a defect; the constraints may intend it)

- S10-Q2 and S10-Q4 keep the legacy campaign, comparison and shortlist pages. After S10, `/` has no link to them (see finding 1). Is the missing link from the new detail to `/campaigns/{id}` intended until S12?

## Probes run

- `git diff 8761748e a44155c19661 -- docs 'src/**/AGENTS.md'`, and the code diffs of `smi_review`, `smi_campaigns`, `smi_ingestion` and `smi_knowledge`. Full read of `workspace.py`, `preferences/`, `reads.py`, `workspace.mjs`, `freshness.mjs`, `router.py` and `contracts.py`.
- R27 grep over `docs src`: no hit.
- `git grep` of each code literal (3 member reasons, exclusion, 3 unreadable codes, 6 body states, `locale_preference_conflict`, `invalid_campaign_page`, `evidence_set_incomplete`, `database_unavailable`) over `src docs tools`: emitters, client maps, catalogs and docs agree.
- Table count: 86 dictionary rows and section sums in `docs/data-model.md`. The SQL has 90 distinct `CREATE TABLE` names; the difference of 4 is the same at the base (PRE-EXISTING, not reported).
- `node tools/check_client.mjs`: "Client catalogs passed: 116 keys in EN/KO; 120 references checked."
- Symlink check of all `AGENTS.md`/`CLAUDE.md` pairs: 44 symlinks, none broken.
- `pyproject.toml` wheel packages: `preferences/schema.sql` and `workspace.mjs` ship with `src/smi_review`.
- `work-L4/probe1.py` (managed run `review-20261126143137-93154`): `source_link` against the legacy check, and `excerpt` exemptions. Strings in lists and under `id`, `*_id`, `recorded_by` keys are not cut, which the contract allows for identities.
- `work-L4/test_probe_l4.py` (managed run `review-20261126143350-97567`, 2 passed, real PostgreSQL):
  - Inspector and detail response shapes match AC3 and AC4. Interpretation items carry the extra keys `predicate` and `value`, and judgments carry the stored `reason`.
  - A member with `can_process=false` stays `available`, as the AC4 member rule states.
  - Locale command matrix: saved, duplicate (also with another head), 409 for another locale, a stale head and a head of 2**70; 400 for head 0, 1.0, true, "1", a missing head, a `target` key and an upper-case request ID. Bootstrap gives `locale_preference` `{locale: 'en', version: 2}`; `?locale=` gives 400.
- `work-L4/probe2.mjs` and `work-L4/probe3.mjs` (Node, no database): the outputs in findings 1 and 3.
- Doc greps for stale home-page, bootstrap, "production" and "future" statements in `docs`, `README.md` and the AGENTS files: only finding 1 came out.
- Not run: the full suite (the staged run log shows 4749 passed at `a44155c`).
