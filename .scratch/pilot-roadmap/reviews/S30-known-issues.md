# S30 known issues (round 1 closed; MINOR; both need a damaged stored value that the product does not write)

Source: reviews/S30-r1check/validator-vote.md (focused Validator check of the round 1 corrections, 2026-12-25).

1. V1 (C3 remainder): `readable_time` in `src/smi_ingestion/stored_json.py` raises for a finite stored time near the PostgreSQL limit when the session time zone is not UTC (`c AT TIME ZONE current_setting('TimeZone')` overflows before the comparison). LR2 to LR5 then give 503. With UTC (the test database zone) or with infinity there is no fault. Correction idea: guard the `AT TIME ZONE` comparison with an outer range check.
2. V2 (C4 remainder): a stored review body that `records.validate` refuses (empty or oversize translation text, wrong denominator, negative numbers, empty actor or method fields) still reads as `recorded` in LR5. Correction idea: the quality readers apply the same text and number checks as `records.validate`.
