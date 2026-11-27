# Vote on C4 (voter claude-2)

Vote: NOT REAL. Severity: MINOR (if the owner reads it otherwise, it is still MINOR at most because the input is synthetic only).

Evidence (my own reproduction at the review head 10fd76a / code a7c72cd, probe `OUT/scratch-vote-C4-2/probe_c4.py`, run through dbtest_lock.sh --managed review):
```
UNIT 2500 2000 ['caption_like']
.N 2001 200 [('post-a', 'author_account', 25, None), ('post-b', 'author_account', 2001, None)]
.N 5000 200 [('post-a', 'author_account', 25, None), ('post-b', 'author_account', 5000, None)]
.N 600000 200 [('post-a', 'author_account', 25, None), ('post-b', 'author_account', 600000, None)]
4 passed in 2.58s
```
(tuples are subject, field, len(published_at), truncated_fields). The behaviour is as the candidate says: `_text_key` (`src/smi_review/workspace.py:39-42`) exempts every `*_at` key, so a long stored `published_at` text comes back uncut, with no `truncated_fields`.

Why this is not a defect:
- Contract Definitions, Excerpt bound: the cut applies to a "JSON string that is not an ID, code, enum value or date", and "The rule depends on the path, not only on the key". AC4 names the key itself as a date: items carry "the dates `published_at`, `captured_at`, `source_as_of`, `ingested_at` and `derived_at`". So the `published_at` path is a date path and is exempt by the contract.
- AC4 and S10-R2-Q1 (a binding constraint) define that date as the stored text value, with no date-format check; only non-text gives null. The contract therefore accepts any stored text as the date. Cutting it would also change the shown date, which the "Separate dates" rule (a date is never replaced) works against.
- `docs/local-review.md:521` says the same: "Identities, codes, enum values and dates are never cut".
- The byte-bound purpose of S10-G13 still holds: a response over 1 MiB after the cut gives `response_too_large`, which is the decided known limit S10-M1. The 600,000-character case stays under 1 MiB and returns 200; a larger one hits M1.
- A different reading ("a non-date text inside a date key is source text and must be cut") is possible, but the contract wording above settles it. If the owner wants that reading, it is a contract change, not a code defect.

Input: synthetic only. The probe used SQL tamper. The only write path without a check is the synthetic fixture adapters (`json_fixture.py:53`, `html_fixture.py:73`), shown only with `?synthetic=true`; the real adapters check or normalize the time. Per REVIEW.md this is MINOR at most.

Decided list: not the same as a decided item. It is close to S10-M1 (an oversize response is the known limit) and is the same pattern as S10-R2-C2 (a long stored reference), but neither covers the `published_at` exemption, so there is no duplicate to cite.

{"candidate":"C4","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
