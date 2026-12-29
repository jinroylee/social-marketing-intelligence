DONE

Ticket: M2-gapmerge. Role: implementor2. Branch: integration/pilot-roadmap-b, not pushed.
Head SHA: 44e2e8ace47a1a6329dff284669b6532d8428364 (one commit on top of c59a7e8d).
Files changed: .scratch/pilot-roadmap/contracts/M2-contract.md, .scratch/pilot-roadmap/implementor/M2-plan-notes.md (new section "Gap merge"). No product code, test or tools/ change.

## Counts

- 11 ACs and 71 edge-case rows. G1 to G19 each have a row that names the gap.
- The contract follows M2-C1 to C5, M2-Q1 to Q14, M2-G-Q1 to G-Q6 and M2-G-C1 to G-C9. The two later notes (G-C7, then G-C8 and G-C9) are included.

## Literal names

- Stored keys, equal in all five features: `endpoint` and `model_contract`.
- New codes: `missing_model_setting`, `secret_in_model_setting`, `invalid_model_name`, `invalid_model_endpoint`, `incompatible_model_source`, `model_endpoint_invalid`, `model_http_status_<number>`.
- Assessment digests recorded at c59a7e8d: controversy `d47d2d53...`, shift `b470f8d5...` (full text in row E10).

## Edits of existing tests: one

- T1: `tests/test_s22_docs.py`, the pin of `docs/development.md`. M2 adds `M2_DEVELOPMENT_CHANGES`. S28 also edits this file (T13), thus T1 waits for the S28 merge.
- How I checked: `git grep` at c59a7e8d and a run of the reached tests against a prototype in a scratch copy, now deleted. This was the only test that failed because of the design.
- M2-G-C9 needs no edit of an existing test. The new reason is one text with the number, outside the pinned code sets.

## Files that can start now (the S28 contract does not name them)

- src/smi_campaigns/responses/http.py, src/smi_campaigns/responses/__init__.py
- src/smi_review/configuration/settings.py, credentials.py, composition.py, AGENTS.md
- src/smi_monitoring/semantic/store.py, src/smi_monitoring/semantic/shift/store.py
- src/smi_campaigns/store.py, src/smi_assistant/store.py
- src/smi_review/monitoring_reads.py, src/smi_review/static/client/monitoring-display.mjs
- docs/campaigns.md, docs/monitoring.md, src/smi_campaigns/responses/AGENTS.md
- tools/docs_freshness_allowlist.toml, .env.example, new files under tests/

Wait for the S28 merge: src/smi_review/configuration/readiness.py, src/smi_review/static/client/catalogs.mjs, docs/development.md, user-guide.md, costs.md, source-integrations.md, local-review.md, architecture.md, tests/test_s22_docs.py.

The correction of M2-G-C8 is only in `responses/http.py`. It can start now and does not depend on the other parts.

## Points for the review

- M2-G-C8 is reproduced with `transport_local.py`: the two forms with a close by the server fail. The prototype passes all four forms.
- With only the socket correction, a reply that is shorter than its `Content-Length` becomes `meter_failure`. Row E66 keeps `transport_uncertain`, as today.
- M2-G-C1 says "from the claim on" for all five features. Criteria, ranking and answers write no route configuration in the claim today. AC5 adds it to their claim only when one of the two values is present. This adds `smi_campaigns/store.py` and `smi_assistant/store.py` to the change.
- New document sentences must not have the words every, never, always and both. Two tests hold closed lists of such sentences.

## Limits of the check

- The prototype had no resolution in `compose`, no real readiness values and no change in the claims of criteria, ranking and answers.
- Three client files reached my time limit and have no result: graph-state, schedule-form and monitoring-form. They do not import the two client modules that M2 changes.
- I did not run the full Python suite.
- One static-tool test failed on two unused imports of the prototype (ruff). It is not a result of the design.

Question: none.
