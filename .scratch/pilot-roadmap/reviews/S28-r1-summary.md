# S28 round 1 summary

Base `8cacd7d4bfa4331551b55ff473bbdcf80806ac1b`. Code head `79efeaa4abb02918c4c833222b350d8b3adf5592` on integration/pilot-roadmap.

## Files

Product code:
- `src/smi_ingestion/adapters/capabilities.py`: the registry entry `brightdata-tiktok-detail`.
- `src/smi_ingestion/adapters/bright_data.py`: `fetch_detail`, `BrightDataDetailCollector`, `BrightDataDetailMapper`, `UNRESOLVED_REASONS`; type annotations of installed helpers.
- `src/smi_ingestion/adapters/tiktok_keyword/__init__.py`: `usable_credential`.
- `src/smi_tasks/supplementation/`: the constants of the detail kinds, `is_installed` and `planned_records`; `SupplementationPolicy.validate` accepts three fields.
- `src/smi_tasks/plans/`: the detail step for three kinds, the column `field_support`, the reads `field_support` and `earlier_unknown`.
- `src/smi_tasks/status.py`, `src/smi_tasks/worker.py`: the two TR2 step keys; the registration of the detail mapper.
- `src/smi_costs/store.py`, `src/smi_costs/schema.sql`: the route binding `brightdata-tiktok-detail` with 10 units.
- `src/smi_review/configuration/readiness.py`, `sources.py`, `src/smi_review/proposal_views.py`: the readiness row, the source facets and the form sentences for the configured kind.
- `src/smi_review/static/client/catalogs.mjs`, `tasks.mjs`: EN and KO texts, four maps, the step schema, one line for each item of a list of records.

Documentation: `GLOSSARY.md`, two ADRs (0016, 0028) and ten files in `docs/`. Seven `AGENTS.md` files (protected).

Tests:
- New: five `tests/test_s28_*.py` files, `tests/s28_support.py`, `tests/client/s28-plan.test.mjs`, `tests/fixtures/s28/plans.json`.
- Changed: the entries T1 to T13 of the contract table.

## Behaviour

- **Detail kinds.** The operator policy can name `nickname`, `profile_metrics` or `post_history`. A task collects one kind in step 2.
- **Request.** The detail route sends at most one HTTP request for the approved profile. `post_history` asks for up to 10 posts.
- **Evidence.** The mapper writes metrics and post facts in `tiktok:public`. Unresolved rows have one of eight reasons.
- **Cost.** The request commits one unit for each requested record. The commitment stays until a final reconciliation.
- **Reads.** Each plan step has the keys `field_support` and `earlier_unknown`. A step from before S28 reads as `legacy_unrecorded`.
- **Storage.** One nullable column and one changed CHECK. No row is backfilled.
- **Screens.** T1 shows the new members. The proposal form shows one sentence for the configured kind.
- **Nickname.** The request, the method, the units and the digests do not change.

## Checks

- Recorder at `79efeaa4`: exit 1 at the guard, valid record. It names 7 `AGENTS.md` files and the test files of T1 to T13.
- Full pytest at `79efeaa4`: 12046 passed, 9 failed, 3 errors. Seven failures are on the known Python 3.14 list. The other two failures and the 3 errors
  are in `test_s20_monitoring_reads.py` (connection drops) and `test_edge_cases_library.py` (a leftover cache directory). Both files passed in a second run.
- Node: 1134 of 1134 passed. Lint, types, imports, docs and client catalog: exit 0.
- Coverage: 17 of 17 criteria; 134 of 134 rows (E170 is the run of the installed suites).
