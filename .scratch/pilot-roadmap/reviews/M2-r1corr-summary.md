# M2-r1corr summary: what changed

Base: `769909d8a1677194ab34a204585abc01ba13edc9`. Code head: `0adadb7701fbd47db657cb3ee432a388f0298123`.

## Product code

- `src/smi_review/configuration/credentials.py`: new function `read_references`.
- `src/smi_review/configuration/composition.py`: `compose` calls `read_references` one time at its start.
- `src/smi_review/configuration/readiness.py`: `readiness` calls `read_references` one time at its start.
- `src/smi_campaigns/responses/http.py`: new classes `_DeadlineReader` and `_DeadlineSocket`. The transport puts the connected socket in `_DeadlineSocket`. The transport checks the deadline after `getresponse` and before the status check.
- `src/smi_campaigns/responses/__init__.py`: one sentence in the docstring of `ResponsesRoute`.

## Documents

- One sentence or one short group of sentences in each file: `docs/adr/0008-generated-criteria-preserve-human-constraints.md`, `docs/costs.md`, `docs/local-review.md`, `docs/user-guide.md`, `src/smi_campaigns/interpretation/AGENTS.md`.
- `.scratch/pilot-roadmap/contracts/M2-contract.md`: amendments M2-C7 and M2-C8.

## Tests

- `tests/test_m2_configuration.py`: the number of reads of each model variable, for `compose` and for `readiness`.
- `tests/test_m2_transport.py`: seven more slow replies, and the complete and slow replies with a TLS socket on 127.0.0.1.
- `tests/test_m2_docs.py`, `tests/test_m2_documents.py`: the changed sentences.

## Not changed

C3, `docs/source-integrations.md`, `catalogs.mjs`, `src/smi_ingestion`, the reason codes and the installed limits.
