# L1-r1 summary of the change

- Ticket base: `d5ebda816668d0c18d617730eabcd89be192923c`. Code head: `228bb037745595757ab2beedc3a08fb226eb9e91`.

## Product code

- `src/smi_ingestion/adapters/tiktok_keyword/__init__.py`: the mapper has the version `v2`. It reads the handle from `account_id` and accepts a `/video/` or `/photo/` URL. With no `Retry-After`, the delay is 30 seconds before a progress request and 10 seconds before a new download request. A `ready` reply does not use the header.
- `src/smi_review/static/client/catalogs.mjs`: the text of `profile_username` in the conversation and graph catalogs, EN and KO.

## Documents

- `docs/source-integrations.md`, `docs/tasks.md`, `docs/data-model.md`, `docs/user-guide.md`, `docs/costs.md` and `src/smi_ingestion/adapters/tiktok_keyword/AGENTS.md`.

## Tests

- New: `tests/l1_support.py`, `tests/test_l1_mapper.py`, `tests/test_l1_versions.py`, `tests/test_l1_requests.py`, `tests/test_l1_docs.py`, `tests/test_l1_display.py` and `tests/client/l1-display-name.test.mjs`.
- Changed: `tests/test_live_discovery.py`, `tests/test_live_schedules.py`, `tests/test_s27_avoidance.py`, `tests/test_s27_checkpoints.py`, `tests/test_s27_plans.py`, `tests/test_s27_reads.py`, `tests/test_source_capability_receipts.py`, `tests/test_source_namespaces.py` and `tests/fixtures/s28/plans.json`.
