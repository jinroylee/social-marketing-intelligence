# H4 decided points (do not re-report unless you bring new evidence; say what)

Binding decisions: see H4-constraints.md (H4-L, H4-Q1..Q6, H4-R0-1..R0-4).

## Known limits (recorded; no fix in H4 per H4-Q4)
- KL1: question text `not Aster`, `-Aster`, `without Aster` and `exclude Aster` derives the positive target `T`. Only human brief exclusions are resolved.
- KL2: `strict_json` counts the minus sign in its 4,300-character integer bound, so a negative integer of 4,300 digits is `Invalid`.
- KL3: `CATALOG_ROWS` lists the catalog row IDs as literals. A catalog row added later is not detected automatically.
- KL4: "without network access" is shown by `uv run --locked --offline` and by the absence of network calls in Hypothesis. There is no socket-level block.
- KL5: a CJK compatibility character whose NFKC form has Latin letters (U+3393 `㎓` → `ghz`, U+3250 `㉐` → `pte`) joins an attached Latin alias into one word. `Aster㎓` gives no target.
- KL6: emoji with a compatibility decomposition give logical terms (`🈁` → `ココ`, `™` → `tm`, `ℹ️` → `i`, `Ⓜ️` → `m`, `1️⃣` → `1`) or `insufficient` (`🈚`, `🉐`), not `browse`.
- KL7: explicit control text that consists only of characters that Python counts as whitespace (`\x1c`–`\x1f`, `\x85`, U+2028) is dropped, and the question is derived.
- KL8: `contains` normalizes the whole literal. A suffix that starts with a combining mark or a conjoining jamo joins the last character, so the extended literal can match more values (`contains('café', 'café')` is `True`, `contains('café', 'cafe')` is `False`).
- KL9: a brief exclusion that masks one word of a multi-word alias hides that alias, and the other word becomes a new logical term.
- KL10: with `offline.manifest`, an absent limit takes two different defaults. `PilotConfig.limits.max_records` is 100, and `offline_route.limits.max_records` is 10.
- KL11: `_path` accepts case aliases (`A/B`), Unicode-form aliases (NFD `é/x`) and a backslash form (`..\\a`). These are distinct names lexically, but can be aliases or traversal on a case-insensitive or Windows volume.
- KL12: `uv sync --locked --offline` needs a cached wheel of each locked package for the selected interpreter. Hypothesis has per-version wheels, so a fresh environment on another Python minor version needs one online sync. The repository has no `.python-version` that pins the interpreter.

## Expected guard result
- The H4-r1 record stops at the guard stage with exactly two PROTECTED_CHANGE diagnostics: tests/edge_cases/AGENTS.md and tests/edge_cases/CLAUDE.md. These need the owner's sign-off at close; they are not findings.

## Round 1 (reviews/H4-r1/tally.txt)
- Rejected by vote (2 of 3 NOT REAL): H4-R1-C3 (PostgreSQL tamper test `::text` read has no exact value), H4-R1-C4 (E16 near-miss does not control the E16 claim), H4-R1-C5 (E10 cannot detect a cap before the overlong-run and single-CJK filters). Do not re-report without new evidence.
- Decided by the Answerer: H4-R1-C7 (no new strategies; rows E6/E9 state generated part vs fixed examples) and H4-R1-C8 (E29 checks only lasting facts; the H4-range absence check is one-time). See H4-constraints.md.
