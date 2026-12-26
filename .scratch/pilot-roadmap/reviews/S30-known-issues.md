# S30 known issues (round 1 closed; items 1 and 2 are MINOR and need a damaged stored value that the product does not write; items 3 to 5 are lock cases)

Source: reviews/S30-r1check/validator-vote.md (focused Validator check of the round 1 corrections, 2026-12-25).

1. V1 (C3 remainder): `readable_time` in `src/smi_ingestion/stored_json.py` raises for a finite stored time near the PostgreSQL limit when the session time zone is not UTC (`c AT TIME ZONE current_setting('TimeZone')` overflows before the comparison). LR2 to LR5 then give 503. With UTC (the test database zone) or with infinity there is no fault. Correction idea: guard the `AT TIME ZONE` comparison with an outer range check.
2. V2 (C4 remainder): a stored review body that `records.validate` refuses (empty or oversize translation text, wrong denominator, negative numbers, empty actor or method fields) still reads as `recorded` in LR5. Correction idea: the quality readers apply the same text and number checks as `records.validate`.
3. Pre-existing (not S30): a plain read of a saved query beside `KnowledgeQueries.search` gives the search `DeadlockDetected` in 5 of 5 rounds, before and after the S30 lock fix. The search locks rows for update in ID order; the plain read locks one publication after the other. No P1 path is in the pair (LR3 and LR5 beside a search pass). Found by the S30-r1fix4 ticket; needs its own decision and ticket (S30-D3 names two places only). Logged in harness/backlog.md.

## 4. Source expiry between `validity` and `IngestedEvidence.read` (deadlock under two P1 reads)
`validity` judges retention at transaction start; `IngestedEvidence.read` uses the current clock. If an expiry falls between the two, both reads hold the shared source lock and then want the update lock; one read gets DeadlockDetected on `source_observations` (LR3 inferred 503). Owner: ingestion. Correction idea: judge retention at the transaction time in `IngestedEvidence.read`. Evidence: implementor-20261226065001-10866, implementor-20261226065021-10991. Decision S30-D4.

## 5. First purge of copies of two lost sources by a plain read beside LR3
Source rows already purged, copies active; two reads purge in a different order (crossed order of two update locks); LR3 gave 503 in round 1, 200 in round 2. Correction idea: one purge lock per workspace in `_purge_withdrawn` when active copies exist. Evidence: implementor-20261226064600-5236. Decision S30-D4.
