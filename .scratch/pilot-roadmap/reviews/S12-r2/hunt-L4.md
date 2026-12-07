# S12-R2-L4-1 — generated criterion IDs exceed the governed page budget

- Class: registry-drift / composition-order (response-size).
- Proposed severity: MAJOR. New evidence for the R1-C8 response-budget class: the normal additive interpretation path, rather than only the 50 human criteria used by E69/E78. Both R13 and R14 are affected.
- Locations: `src/smi_campaigns/reads.py:712`–713 (fixed page bounds), `src/smi_campaigns/reads.py:950` (criteria projection), `src/smi_campaigns/reads.py:982` (judgment references), `src/smi_campaigns/reads.py:1095` (rationale references). The other side of the contract is `src/smi_campaigns/interpretation/__init__.py:41`–56: up to 20 generated additions, IDs up to 500 code points before the generated namespace is prepended. The API limits only the human-written IDs to 100 (`src/smi_review/decisions/commands.py:37`, 99–102).
- Expected: AC1 explicitly permits selection of a succeeded additive interpretation for R4/R5. S12 §Scope and §Acceptance A01 require that journey to reopen its saved profile and results. AC5/AC6 and S12-R1-C8 require bounded successful pages; `docs/local-review.md:85` promises a worst R14 page of 23 items within 1 MiB. The largest admitted executable profile must include the generated additions that the owner accepts.
- Actual: a valid 50-criterion human brief plus eight valid generated optional criteria produces a succeeded 58-criterion profile. Each generated ID has 498 emoji and two digits (500 code points), and the owner adds its identity namespace. At the default page size 20, just `criteria` plus each item's required judgment/rationale references already exceeds the entire 1,048,576-byte response cap. The extra actual item fields, result statement and envelope can only increase the size. The real serializer refuses these values with HTTP status 500 / `response_too_large`; size 23 also fails. There is no smaller automatic default or method-specific profile budget.
- Input classification: REAL / producible by a documented caller. `docs/user-guide.md:1338`–1353 documents scripted criteria output through `CampaignStore.interpret_criteria`; the shipped simulated model also accepts explicitly configured additions. The probe calls the real write validator and interpretation validator with those allowed values, then the real owner projections and shared serializer. No SQL tamper or impossible stored value is involved. This reproduction is a deterministic lower-bound composition probe, not a completed PostgreSQL/loopback journey; the corresponding full route test is prepared in `OUT/L4_probe.py::test_generated_id_budget` but was not run because the lead did not grant the queued database slot before its agent stopped.
- Reproduction command:

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/smi-h2/environments/review/19427d9bb56241558e051182e2e56bf4/bin/python -B /Users/makinarocks/smi-h2/outputs/review/19427d9bb56241558e051182e2e56bf4/dispatches/S12-r2-review/L4_budget_static.py
```

Literal output:

```text
interpretation_status succeeded
candidates page_size 1 required_fields_only_bytes 286347 cap 1048576 over_budget False
selected page_size 1 required_fields_only_bytes 286577 cap 1048576 over_budget False
candidates page_size 20 required_fields_only_bytes 1068159 cap 1048576 over_budget True
real_json_response_refusal 500 response_too_large
selected page_size 20 required_fields_only_bytes 1072797 cap 1048576 over_budget True
real_json_response_refusal 500 response_too_large
candidates page_size 23 required_fields_only_bytes 1191603 cap 1048576 over_budget True
real_json_response_refusal 500 response_too_large
selected page_size 23 required_fields_only_bytes 1196937 cap 1048576 over_budget True
real_json_response_refusal 500 response_too_large
```

- Instances: R13 default 20 and maximum 23; R14 default 20 and maximum 23. A one-item page is the near-miss control. Generated profiles may have 20 additions, so eight is below the actual supported count. R8 can also produce a successor pinned to such a selected interpretation; its R13/R14 reopening uses the same projections.
- Baseline: these S12 governed-page interfaces do not exist at `5460afe`; the generated-criteria owner predates S12, but this failure is the composition with the new S12 response shapes and page defaults.

## Other probes and limits

- Pinned source HEAD verified as `9ad03c9e63efad5312d2faa0f943820d946a6233`; detached branch output was empty.
- Reviewed the correction diff first, then the full product diff/stat and relevant owner/client/public documentation paths. No other hunter or voter artifact was opened.
- Traced all 71 `faults.REASONS` through the client EN/KO catalog keys and `docs/local-review.md`: no missing keys or documented reasons. The four unreadable/status/disposition/method maps and emitting owners were inspected; no additional proven registry finding.
- Checked all 38 tracked `src/**/AGENTS.md` pairs: every sibling `CLAUDE.md` is a relative symlink to `AGENTS.md`.
- `node tools/check_client.mjs`: `Client catalogs passed: 389 keys in EN/KO; 328 references checked.`
- `node --test tests/client/decisions.test.mjs`: 21 tests, 21 pass, 0 fail. This includes all malformed auxiliary URL IDs and the revised R14 paging/label/acknowledgement consumers.
- Tracked-source searches checked retired route literals, public paths, limit/version text, and offer-screen claims against implementations.
- R15 interpretation/action history and R14 successor-link growth remain coverage limits; they were not reproduced and are not submitted as findings.
- No database command ran. The requested slot was queued after L3 and no explicit lead grant arrived. The prepared database tests are not counted as evidence.
- A non-DB direct `uv run --locked --no-sync` import probe refused because this reader has no writable `.venv`; reran the actual static probe with the already prepared role interpreter. No source entry was created; final `git status --short` was empty. No live provider calls or full-suite rerun.
