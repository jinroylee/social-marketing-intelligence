# Vote on C4 (voter claude-1)

Vote: PRODUCT DECISION
Severity (if judged REAL): MINOR

Evidence:
- My probe is OUT/scratch-vote-C4-1/test_vote_c4.py. It does not use SQL tamper. It writes post-a's `published_at` through `CanonicalWriter` (the `multi_post_observation` fixture with `POST_A_DATE` = `'2025-01-01T00:00:00+00:00 ' + 'z'*4000`, 4,026 code points) and reads the inspector at the review head (run review-20261127160109-54173). Literal output:
  `STATUS 200 governed`
  `ITEM post-b author_account published_at_len 25 value_len dict truncated_fields None`
  `ITEM post-a author_account published_at_len 4026 value_len dict truncated_fields None`
  So the behaviour reproduces: the text is not cut at 2,000 and the item has no `truncated_fields`.
- Code: `src/smi_review/workspace.py` `_text_key` exempts every key that ends in `_at`, by key/path only, not by content.
- Reading A (as implemented, NOT REAL): the contract Definitions say "The rule depends on the path", and they exempt a "date". `docs/local-review.md` says "dates are never cut". AC4 makes `published_at` "the stored value". S10-R2-Q1 (binding) shows any stored text as the date. If the date were cut, the API would return a date that differs from the stored one. That is the defect class of S10-R2-C2 for links, whose agreed fix is null, not a cut. So `published_at` is a date path, and it is exempt whatever its text is.
- Reading B (REAL): the parenthetical exempts only a JSON string that *is* a date. S10-G13 (binding) says "Results are byte-bounded: each text value is cut at a fixed excerpt length". A 4,026-character non-date string is source text, so it must be cut and listed in `truncated_fields`, or it must be given as null.
- The spec, the contract and the constraints do not say which reading applies to non-date text in a date key. S10-R2-Q1 settles only text versus non-text, not length or format. The owner must decide.
- Real or synthetic: real but rare. The writer path is reachable through the registered `fixture-json` adapter (`src/smi_ingestion/adapters/registry.py:32`; `json_fixture.py:53` stores `post.get("published_at")` without a check) and through `html_fixture.py:73`. Both are synthetic-evidence imports, and the inspector shows them only with `?synthetic=true`. The non-synthetic adapters normalize the time. The harm is bounded: the client renders the text as text, and S10-M1 (decided) is the fallback above 1 MiB. If REAL, the severity is MINOR.
- Decided list: this is not a duplicate. S10-M1 is about the 1 MiB limit, and S10-R2-C2 is about cut links. No decided item covers an uncut date key.

{"candidate":"C4","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
