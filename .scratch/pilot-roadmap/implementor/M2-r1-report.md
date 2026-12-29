# M2-r1 report: part A of the model name and the endpoint from the environment

Role: IMPLEMENTOR (`implementor2`). Branch: `integration/pilot-roadmap-b`. Base: `5510b8e7f659cb16beb75a7e29f95cdf8fb9f29d`.

Goal: the operator can change the model and the endpoint with environment variables, and a file that names no variable changes in no way.
Part A is complete. Part B needs the S28 merge.

## Commits

| Commit | Content |
| --- | --- |
| `b0dd255c` | Failing loopback tests of M2-G-C8 (12 failed, 12 passed before the correction) |
| `9c4a8a18737105a74bfd7cdee374f0269b14c9bb` | **The M2-G-C8 correction**, only `responses/http.py`. It can be taken alone, with `b0dd255c` |
| `988bf121` | M2-G-C9: `model_http_status_<number>` |
| `bfc5c968` | The base form, the endpoint of the transport, the two marks of the route |
| `b54a87ca` | `model_env`, `endpoint_env`, the resolution and the digest |
| `47e23ce4` | The claims and the two stored keys of the five features, the MR8 projection |
| `79b597bf` | `docs/campaigns.md`, `docs/monitoring.md`, two `AGENTS.md`, `.env.example` |
| `fb5388ca` | More tests for E37, E47 and E48 |

## Files

- Code: `responses/{http,__init__}.py`, `configuration/{settings,credentials,composition}.py`, `smi_campaigns/store.py`, `smi_assistant/store.py`, `semantic/store.py`, `semantic/shift/store.py`, `monitoring_reads.py`.
- New tests: `tests/m2_support.py`, six files `tests/test_m2_*.py`, `tests/fixtures/m2/`.
- No existing test, helper or fixture changed. No file of part B changed.
- Protected edits, approved by M2-C4: `src/smi_campaigns/responses/AGENTS.md` and `src/smi_review/configuration/AGENTS.md`. M2-C3: `.env.example` got 4 appended lines (one blank line and three comment lines). I did not read or print it.

## Evidence for each AC

| AC | Rows with a passing test | Test file |
| --- | --- | --- |
| AC1 | E13, E14, E15, E16, E17, E36 | `test_m2_configuration.py` |
| AC2 | E18 to E32, E33; E34 without its readiness row | `test_m2_configuration.py` |
| AC3 | E2, E5, E6, E47, E52 | `test_m2_endpoint.py`, `test_m2_features.py` |
| AC4 | E30, E35, E37, E48 | `test_m2_endpoint.py`, `test_m2_configuration.py`, `test_m2_features.py` |
| AC5 | E6 to E12, E53, E56, E64 | `test_m2_features.py` |
| AC6 | E1, E42, E43, E45, E46; E44 without the comparison of the full readiness reply | `test_m2_configuration.py` |
| AC7 | E48, E49, E50, E51 | `test_m2_features.py` |
| AC8 | E57; the JSON half of E55 | `test_m2_features.py` |
| AC9 | E1, E2, E3, E4, E9, E10, E11, E37, E56 | `test_m2_configuration.py`, `test_m2_features.py` |
| AC10 | The part of E59 and E61 for the documents of part A | `test_m2_docs.py` |
| AC11 | E65 to E69, E71 | `test_m2_transport.py`, `test_m2_status_reason.py` |

Notes about the evidence:

- E9, E11 and E56 compare with a record of the base. `tests/fixtures/m2/make_base.py` ran with the source of `5510b8e7` and wrote the five stored configurations, eight reads and the answer packet. Repeated runs gave the same bytes. UUIDs, digests and times are masks, and the lists of the reads are in text order.
- E9 uses rows that the new code makes with file F, not rows that the base code wrote in the same database. The equality comes from two facts: the stored configurations equal the base record, and the two literal digests of E10 are equal.
- E10 also proves that the owners store the digest of the same document.
- The digest of file F is a literal that I recorded with the source of the base.
- The process tests of E34 run `uv run --locked`.

## Rows left for part B

- Readiness: E38, E39, E40, E41, the readiness row of E34, the full reply of E44.
- Client: E54, the page of E55, E70.
- Documents: E58, E60, E62, the rest of E59 and E61, the final run of E63.
- T1 (`tests/test_s22_docs.py`).

Steps of part A that I left for part B, because they cannot pass without a part B file:

1. `monitoring-display.mjs`: the leaves `endpoint` and `model_contract`, and the reason `model_http_status_<number>`. Each leaf needs a label in `catalogs.mjs`, else the import check stops the page. Until then MR8 sends the two keys and the page does not show them. A probe with `monitoringDisplay` gave the same text with and without the keys.
2. `tools/docs_freshness_allowlist.toml`: its items belong to `docs/user-guide.md`.
3. The four codes in `secret_errors`: `tests/test_discovery_display.py` compares the codes of this function with the map in `catalogs.mjs`. The codes are now in `model_settings` of `credentials.py`. Part B moves them together with the texts and `readiness.py`.

Until part B, `smi-ingest readiness` of a file with a model reference does not show a missing or refused variable. The start does stop with its reason.

## Checks

| Check | Result |
| --- | --- |
| New tests | 360 passed (24, 12, 95, 163, 55, 11) |
| Installed suites that the change reaches: interpretation, ranking, answers, controversy, shift, S20, S24, S29 configuration, pilot configuration, cost admission and reconciliation | 1787 tests, no failure. The first run reached my time limit in `test_s24_m1_routes.py`; I ran that file and each later file again in full (439 passed) |
| Campaign, conversation, enrichment and operator suites | 300 passed |
| Costs, pilot evaluation and retrieval, decisions | 208 passed |
| Nine installed document suites, with `test_s22_docs.py` | passed, in one run of 491 with the new tests |
| `tools/check.py --static` | **exit 1**, `PROTECTED_CHANGE` for the two `AGENTS.md` files of M2-C4 and no other finding. It stops there |
| The later static stages, one by one against the ticket base | lint, types (mypy on the changed files), imports (12 contracts), docs, client catalog: passed |
| `node --test tests/client` | **not complete**: 721 passed and 0 failed when my limit of 560 s stopped it. No client file changed |
| Recorder, full pytest | not run, as the ticket says |

## Known limits

- A reply that is cut inside its headers, before `Content-Length`, arrives as an empty complete reply from `http.client`. The attempt becomes `meter_failure`, not `transport_uncertain`. The liability stays held.
- The commits of the endpoint, the configuration and the five features hold test and code together. For M2-G-C8 and M2-G-C9 I saw the tests fail before the code. The tests of the configuration and of the five features came after the code, so I did not see them fail first.
- For `operator_declared` the product cannot check the bounds and the weights. The documents say this.
- An `in_progress` row of criteria, ranking or answer now has a configuration when one of the two keys is present. Its older reads thus show the model name earlier than before. Without the keys, the row stays as it was.
