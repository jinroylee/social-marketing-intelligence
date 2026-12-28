# S24 known issues (MINOR, left open at close)

Source: the focused Validator check of the round 1 corrections (reviews/S24-r1check/validator-vote.md; head 1b2ef862). Both are documentation statements; neither changes behaviour.

## V1 — the ADR 0021 amendment calls shift "the third retained alert method" (MINOR, doc)
- Where: docs/adr/0021-pinned-local-alert-context.md:20 (the append-only S24 amendment).
- Effect: engagement (S23) also keeps alerts, so shift is the fourth retained alert method; it is the third that an investigation accepts. The sentence is false as written.
- Correction hint: say "the third alert method that an investigation accepts" or "the fourth retained alert method"; the T23 compare removes exactly the amendment, so only the amendment text changes.

## V2 — `src/smi_review/AGENTS.md:73` lists three owners as "each alert owner" of /inbox and omits SemanticShift (MINOR, doc; present before the corrections)
- Where: src/smi_review/AGENTS.md:73.
- Correction hint: add SemanticShift to the list.

Decision S24-D9 (coordinator): known issues, not fixed in S24 (the pattern of S22 V1 to V4 and S23 V1, V2); no further review round.
