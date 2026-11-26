# S10 gate fix 1 — summary of changes

Start head `4036d5e`; final code head `a44155c`. Ticket base `8761748e049098b66ea1279e871ea9cefd6d027e`.

## GF1 — per-owner metadata (S10-GATE-P1, P1b)

- `src/smi_campaigns/reads.py`:
  - New `campaign_validity(connection, candidate_id)` returns `checked_at`, `frontier` and `expiries: []`.
  - `read_candidate_evidence` returns `owners` (`campaigns`, `ingestion`, and `knowledge` when a returned member has an interpretation), with each owner's `checked_at`, `frontier` and `expiries` as returned. It nominates the returned members as `display_ids`. It no longer returns a composed `frontier` or `expiries`.
- `src/smi_review/api/contracts.py`:
  - New `owner_metadata_valid` and `compose_governed`.
  - A missing, naive or non-time `checked_at`, an empty or missing frontier, a missing expiry list, or an expiry that is naive, not a time, or at or before the owner's `checked_at`, gives a withheld read with `{selection: {kind, candidate_id}, reason: "unavailable"}`.
  - Otherwise the envelope `checked_at` is the earliest owner `checked_at`, the expiries are all owners' expiries, and the frontier is keyed by owner.
- `src/smi_review/workspace.py`: `ReviewWorkspace.evidence` uses `compose_governed`.
- `IngestedEvidence.validity` and `EvidenceSetReader.validity` take the optional `display_ids`, which limits `expiries` to those observations. The frontier and member states are unchanged.
- `KnowledgeQueries.validity` returns `expiries: []`.

## GF2 — unhashable stored values

- `src/smi_campaigns/reads.py`: the body check requires a string judgment `state` before the membership test.

## GF3 — unhashable request values

- `src/smi_review/workspace.py`: the locale command parser requires a string `locale` before the membership test.

## GF4 — observed state names (S10-GATE-C1)

- The observed item `state` is the stored value: `observed`, `not_returned`, `unavailable` or `removed`.
- `conflicts` holds the `not_satisfied_on_evidence` judgments when `body_state` is `shown`.

## GF5 — damaged stored locale (S10-GATE-C2, C3)

- `src/smi_review/api/router.py`: when the preference read fails, the bootstrap `locale_preference` is null.
- A row with a damaged locale gives `{locale: null, version: <row version>}`. With no row, both values are null. An `expected_head` below 1, including 0, gives 400.

## Docs and contract

- `docs/local-review.md`: per-owner composition, `display_ids`, the four state names, and the damaged-locale and head rules.
- `.scratch/pilot-roadmap/contracts/S10-contract.md`: AC4, AC5, AC10 and AC11 amended. R80 updated, and rows R107–R110 added.

## Tests

- New regression files:
  - `tests/test_workspace_gf1.py` (53 tests)
  - `tests/test_workspace_gf2.py` (27)
  - `tests/test_workspace_gf3.py` (21)
  - `tests/test_workspace_gf4.py` (3)
  - `tests/test_workspace_gf5.py` (6)
- `tests/test_workspace_http.py:151` (an S10 test file, new against the ticket base) expects a null `locale_preference` when the table is missing.

## Check record

`.scratch/pilot-roadmap/harness/check-records/a44155c19661-1795666003757282000-726333a556a1461a932eae5fb7828fc5.json`: valid, exit 1, test stages `not_run`.

- Diagnostics: 7 PROTECTED_CHANGE (AGENTS.md), plus `tests/test_review.py:384` TEST_CHANGE and `:394` ASSERTION_CHANGE.
