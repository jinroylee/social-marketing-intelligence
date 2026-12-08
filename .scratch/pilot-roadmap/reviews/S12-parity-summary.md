# S12 parity: summary of changes

Base for the record: `5460afeec3b5c26901d48767cdc8d208e706d04f`. Rules: S12-Q11, AC15, S12-P1, S12-P2, S12-P3 (`reviews/S12-constraints.md`).

## Product

- R18 `GET /api/v1/brief-options`: `default_catalog_id` (the configured default, else the first catalog, else null), `catalogs` (at most 50 `{catalog_id}` items), `catalog_count`, `catalogs_truncated`. A query gives 400 `invalid_request`. (`src/smi_review/decisions/history.py`, `src/smi_review/decisions/__init__.py`, `src/smi_review/app.py`)
- R19 `GET /api/v1/campaigns/{campaign_id}/comparisons?cursor=&limit=`: comparison pages, newest first, `limit` 1 to 50, default 20; an unknown cursor gives 400 with reason `invalid_comparison_cursor` (new code in `REASONS` and `REASON_TEXT`). The same reply lists the 20 newest ranking assessments with `status`, `reason`, `configuration` (six keys), `operation_id`, `recorded_at`, `finished_at`, plus `ranking_assessment_count` and `ranking_assessments_truncated`. (`src/smi_campaigns/reads.py` `comparison_page`, `history.py`, `faults.py`)
- R9 adds `interpretation_route` from `CampaignStore.interpretation_capability`; `reply.brief_fits` measures it at its longest value. (`history.py`, `reply.py`)
- R12 adds `configuration`, `operation_id` and `usage`; an unreadable stored value is `campaign_brief_unreadable`. (`reads.py` `read_interpretation_view`)
- R14 `disposition` adds `task`: null or `{execution_state, outcome, reason}` from `AcquisitionTasks.read`. (`governed.py`)
- Client: the new-brief screen reads R18 (catalog select, setup guidance when no catalog exists, a typed field when R18 is refused); the campaign screen lists the R19 comparisons and ranking assessments; the interpretation screen shows the route, configuration, cost link and usage; the shortlist screen shows the task state, outcome and reason; the workspace detail links to the interpretation screen of the newest brief; the inspector marks a caption `translation pending`. New EN/KO catalog keys. (`decision-briefs.mjs`, `decision-results.mjs`, `decision-text.mjs`, `workspace.mjs`, `catalogs.mjs`)
- Each new read registers through `reply.read` with a `ReplyShape`.
- Commits: `f30cc1a`, `3b7a730` (failing regressions), `487fb6e`, `931abf4`, `7007c38`.

## Tests

- New: `tests/test_decisions_parity_reads.py` (E91–E95); client tests `s12-p1 …`, `s12-p2 s12-p3 …`, `s12-parity …` in `tests/client/decisions.test.mjs` and two in `tests/client/workspace.test.mjs`.
- Existing files of S12-Q11 changed: `tests/test_review.py`, `tests/test_shortlist_curation.py`, `tests/test_campaign_regeneration.py`, `tests/test_current_comparisons.py`, `tests/test_criteria_interpretation.py`, `tests/test_recommendations.py`, `tests/test_ranked_recommendations.py`, `tests/test_campaign_coverage.py`, `tests/test_pilot_configuration.py`, `tests/test_operator_commands.py`, `tests/test_monitoring_planning.py`, `tests/client/workspace.test.mjs`. Each change adds assertions on the new routes or screens, or moves a call from the store or the in-process client to loopback HTTP.
- Files that S12 created, changed for the new fields and routes: `tests/test_decisions_commands.py`, `test_decisions_docs.py`, `test_decisions_governed.py`, `test_decisions_governed_shortlist.py`, `test_decisions_history.py`, `test_decisions_parity.py`, `test_decisions_reply_budget.py`, `tests/client/decisions.test.mjs`, `tests/client/decisions-catalog.test.mjs`.
- The item-by-item list is in `implementor/S12-parity-report.md`.

## Contract and docs

- `contracts/S12-contract.md`: AC1 rows R18 and R19, AC8 clauses, AC5 unreadable codes, an AC13 bullet, rows E91–E98, E64 and E77 name R1–R19, Risk flags "8 commands and 11 reads".
- `docs/local-review.md`, `docs/campaigns.md`, `docs/architecture.md`; `src/smi_campaigns/AGENTS.md`, `src/smi_review/AGENTS.md`, `src/smi_review/api/AGENTS.md`, `src/smi_review/static/client/AGENTS.md`.
