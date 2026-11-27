# Vote C5 (voter claude-2)

Vote: NOT REAL
Severity (if it were real): MINOR
Input: real (documented publish path via test helper `multi_post_observation`). Not the same as any item in S10-decided.md (R2-C8 is a different AGENTS.md sentence).

## Evidence
Own probe `OUT/scratch-vote-C5-2/test_vote_c5.py` (through dbtest_lock.sh --managed review), literal output:
```
all [('caption', 'post-a'), ('published_at', 'post-b'), ('handle', 'multi-account'), ('published_at', 'post-a'), ('author_account', 'post-b'), ('author_account', 'post-a'), ('caption', 'post-b')]
selected ('1edf88ef-52b6-4a51-950b-2445858903e2',)
on  [('1edf88ef-52b6-4a51-950b-2445858903e2', 'caption', '2025-01-01T00:00:00+00:00')]
off [('1edf88ef-52b6-4a51-950b-2445858903e2', 'caption', '<absent>')]
```
So the mechanics are as claimed: the date comes from a `published_at` assertion that is not in `assertion_ids`. But no doc says that this cannot happen, so there is no drift:
- Contract AC4 requires this source: "the stored value of the item's subject's `published_at` field assertion with `state: "observed"` in the member's derivation". It does not say "selected" (the candidate agrees).
- The same `read` docstring (reader.py:250-255), right after the summary line, says: "each returned assertion entry ... also carries `published_at`: the date of that entry's own subject in the nominated derivation, by `subject_published_at`". That is the subject-level, derivation-wide read that the code does.
- support/AGENTS.md:25 says the same: the date is "the common observed text value of that subject's `published_at` assertions", added "by its `subject_id`". docs/local-review.md:527 says "the stored text value of that subject's `published_at` field assertions ... in the member's derivation".
- "Read only exact selected IDs" / "Read pinned IDs" / docs/evidence-sets.md "by exact IDs" are about which entries the read returns and validates. The returned entries are still exactly the selected IDs (output `on` has one entry, the selected caption). The date is an attribute of that entry's subject. It is not an extra returned entry and it does not replace a selected value.
- REVIEW.md doc drift = "state behaviour the code no longer has". None of the cited sentences states that the date comes only from selected assertions. A wording that is clearer is possible, but that is polish, not a misstatement.

{"candidate":"C5","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
