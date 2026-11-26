# S10 round 1 — summary of changes

Base `8761748e049098b66ea1279e871ea9cefd6d027e`; head `16fb1a5`.

## Product behaviour

- `GET /` renders the shell with static mount points for the client campaign index and detail and for the evidence inspector. The server no longer renders the legacy home body, the "Loaded evidence" dataset panel or the total campaign count. `GET /` returns 503 `database_unavailable` when the campaign store cannot be read.
- New `/api/v1` routes:
  - `GET /campaigns`: source-free keyset page (`cursor`, `limit` 1–100 in plain digits, default 25) with `inputs.dataset_count` and `inputs.catalog_count`.
  - `GET /campaigns/{campaign_id}`: source-free detail with the comparison candidates (`candidate_id`, `position`).
  - `GET /evidence/candidates/{candidate_id}`: governed inspector read of one comparison candidate, with `synthetic`.
  - `POST /preferences/locale`: appends a locale revision and returns a receipt with the status `saved` or `duplicate`.
- The bootstrap returns `locale_preference`. Without `?locale=`, it applies the stored locale.
- Text values are cut at 500 code points (index) or 2,000 code points (detail, inspector), and each object with a cut value lists the cut keys in `truncated_fields`.
- Inspector:
  - A member is one observation; at most 100 are returned.
  - `availability` is one of `available`, `partial`, `review_required` and `unavailable`.
  - The member reasons are `source_policy_denied`, `superseded_review_required` and `source_policy_unreadable`.
  - `body_state` is one of `purged`, `unreadable`, `withheld_truncated`, `withheld_member_unavailable`, `withheld_review_required` and `shown`.
  - A withheld envelope has the closed `reason` (`restricted` or `unavailable`) and, for synthetic members, `exclusion` `synthetic_evidence_excluded`.
  - The unreadable codes are `campaign_brief_unreadable`, `candidate_body_unreadable` and `candidate_identity_unreadable`.
- The router takes its request time from the owner transaction (`ApiRead.request_time`).

## Owner interfaces

- `smi_ingestion`:
  - `readable_policy` and `policy_permits` (`evidence.py`).
  - `IngestedEvidence.validity(references, actor, *, include_synthetic, connection)`.
  - `EvidenceSetReader.validity(dataset_id, observation_ids, actor, *, include_synthetic, connection)`.
- `smi_knowledge`: `KnowledgeQueries.validity(interpretation_ids, …)` and `KnowledgeQueries.support_references(result_id, observation_ids, …)`.
- `smi_campaigns`:
  - `CampaignStore.list_campaigns(actor, *, after=None, limit=None)`.
  - `campaign_page`.
  - `read_campaign_overview`.
  - `read_candidate_evidence` (implemented in `reads.py`).
- `smi_review`:
  - `ReviewWorkspace` (`workspace.py`, also exported from the package).
  - `preferences.LocalePreferences` with the table `review_locale_preferences` (`preferences/schema.sql`), created by `smi-ingest migrate`.
- Typing-only edits in `store.py`, `cli.py`, `evidence.py` and `queries/store.py`.

## Client

- New `static/client/workspace.mjs`: index, detail and inspector screens, URL query selection (`campaign`, `candidate`) and finite text maps.
- `shell.mjs`: bootstrap without a locale parameter when the URL has none, a locale save per switch with one save in flight, and the `[data-locale-status]` notice.
- `freshness.mjs`: exports `UNAVAILABLE`, and withhold outcomes carry `error` or `metadata`.
- `entry.mjs`: mounts the workspace.
- `catalogs.mjs`: adds 65 EN/KO keys in `campaigns.*`, `inspector.*` and `locale.*`.

## Docs and instructions

- `docs/local-review.md`: a new section "Campaign workspace and evidence inspector", new routes table rows, and rewritten S04 sentences.
- `docs/architecture.md`, `docs/campaigns.md`, `docs/data-model.md` (new table, 86 tables) and `docs/client-review-checklist.md` (S10 section).
- Seven AGENTS.md files.

## Tests

- New Python tests:
  - `tests/test_workspace_inspector.py`
  - `tests/test_workspace_http.py` (real loopback HTTP; launches `tests/client/workspace-http.mjs`)
  - `tests/test_workspace_current.py`
- New Node tests: `tests/client/workspace.test.mjs`, with the element-tree stub `tests/client/dom.mjs`.
- Existing test edit: `tests/test_review.py:394`.

## Check record

`.scratch/pilot-roadmap/harness/check-records/16fb1a5e8d63-1795658500031318000-e490a6f86ff749319ae41e500e38ea4c.json`: valid, exit 1, test stages `not_run`.
- Diagnostics: 7 PROTECTED_CHANGE (the AGENTS.md files), plus `tests/test_review.py:384` TEST_CHANGE and `:394` ASSERTION_CHANGE.
