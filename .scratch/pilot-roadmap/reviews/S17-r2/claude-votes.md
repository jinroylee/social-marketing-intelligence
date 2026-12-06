# S17 round 2 — blind votes (step 3)

Review lead for this step: Claude (claude-opus-5-5). A Codex review lead did step 0, verify, plan gate, hunt and merge earlier in this dispatch.
Source: read-only worktree at 59021c06974bb875fb17d1f7fe91db234e071044 (product code is the same as 29c0fa3b9fbf; `git diff --stat` between them for src tests tools docs pyproject.toml implementation-roadmap is empty).

Each voter was a fresh `general-purpose` subagent, not a fork. Each got only its candidate file (candidate-C1.md or candidate-C2.md, which match the sections in candidates.md), OUT/inputs/*, harness/templates/voter.md and harness/REVIEW.md. Voters did not see hunt files, verify-r1.md, candidates.md, the other voter or any vote. All four ran their database probes through the managed review wrapper, one at a time.

## C1 — Seed omitted-ID lists still violate the response cap

- claude-1: REAL, MINOR, own_repro=true. Own probe with a different shape: 4×1,000 oversize account subjects (400,000-character coverage) and one 780,000-character caption. Result: 1 node, 4,000 omitted IDs, 1,052,429 page bytes, HTTP 500 response_too_large. Confirms seed ordinal 0 and continued ordinals. Restart pages have an empty omitted list, and branch pages are bounded by walk limits. MINOR because the input needs a 400–800 KB observation coverage copied into every subject, and no adapter in the tree writes one; the only user path is a local import with `--max-bytes` raised. File: claude-vote-C1-claude-1.md.
- claude-2: REAL, MINOR, own_repro=true. Own probe: 16×1,000 account subjects, member_limit=16, default byte_limit. Result: 16,000 omitted IDs, 1,075,042 bytes, HTTP 500 response_too_large. Disputes the candidate's "REAL public-producer input" label: the installed mappers write 1–3 subjects per observation, support selection rejects more than 1,000 assertions per observation, and no adapter writes an ~800 KB coverage. So the input is synthetic and MINOR is the maximum. File: claude-vote-C1-claude-2.md.
- Result: 2/2 REAL. Both voters gave MINOR against the proposed MAJOR. Severity disagreement: the candidate calls the input real; both voters call it synthetic, or reachable only by unusual hand-built input.

## C2 — Stored query values still bypass the fail-closed page contract

- claude-1: REAL, MINOR, own_repro=true. All three instances confirmed on PostgreSQL:
  1. Nested inspection counts give a TypeError at pages.py:440, and HTTP answers 503 unavailable.
  2. Wrong-typed known scope keys give invalid_graph_cursor.
  3. An unknown scope key gives ok on a seed page, on a branch page and on a pinned replay, and the pinned replay writes one more manifest row.
  Not tested by this voter: ordinal 1 and the `{}` value. File: claude-vote-C2-claude-1.md.
- claude-2: REAL, MINOR, own_repro=true. Same three instances confirmed, with 6 of 6 nested-count cases failing. Not confirmed: the `{}` value and the ordinal-1 cases. File: claude-vote-C2-claude-2.md.
- Result: 2/2 REAL MINOR. The input is SQL-tampered (synthetic), which matches the proposed severity.

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
