# M2 review round 1: votes on C1 to C4

Review head: `769909d8a1677194ab34a204585abc01ba13edc9`. Eight votes, two per candidate.

- **C1 and C2: votes of the Codex lead's voters.** Copied from `M2-r1-review`. Vote, severity and own_repro are unchanged.
- **C3 and C4: votes of the voters that the Claude fallback lead started.** Four fresh agents (general-purpose, no inherited context). Each got only its own candidate and the listed inputs, and wrote its own probe.

| Candidate | Voter | Started by | Vote | Severity | own_repro | File |
|---|---|---|---|---|---|---|
| C1 | claude-1 | Codex lead | REAL | MINOR | true | vote-C1-claude-1.md |
| C1 | claude-2 | Codex lead | REAL | MINOR | true | vote-C1-claude-2.md |
| C2 | claude-1 | Codex lead | REAL | BLOCKER | false | vote-C2-claude-1.md |
| C2 | claude-2 | Codex lead | REAL | BLOCKER | true | vote-C2-claude-2.md |
| C3 | claude-1 | Claude fallback lead | NOT REAL | MINOR | true | vote-C3-claude-1.md |
| C3 | claude-2 | Claude fallback lead | NOT REAL | MINOR | true | vote-C3-claude-2.md |
| C4 | claude-1 | Claude fallback lead | REAL | MINOR | true | vote-C4-claude-1.md |
| C4 | claude-2 | Claude fallback lead | REAL | MINOR | true | vote-C4-claude-2.md |

## C3: two NOT REAL

- Both voters reproduced the behaviour: MR8 returns a damaged `endpoint` string unchanged, for controversy and for semantic shift. Managed runs `review-20261229180900-95498` and `review-20261229180957-97614`, each exit 0, 2 passed.
- Both voted NOT REAL because the texts that the candidate cites do not require a check of the address form in the read. AC8 and E55 put the unreadable rule only on `model_contract`, and `docs/local-review.md:689` covers a value "that the reader cannot read". Neighbour fields that M2 did not change (`model`, `provider`, `input_weight`) behave the same way.
- Both name contrary text that the candidate does not cite: the comment at `src/smi_review/monitoring_reads.py:161`, "a value that its owner does not write". claude-2 also names the same rule in `src/smi_review/AGENTS.md:62`, and says that a literal reading makes C3 a real MINOR.
- The severity of a NOT REAL vote applies only if the vote is overruled. The input is synthetic (SQL damage).

## C4: two REAL, MINOR

- Both voters composed an enabled `operator_declared` route with `gpt-5.5` and `max_input_tokens` 12345 at the head, and saw the part A base `5510b8e7` refuse it (`model_verified_bounds_unavailable`). Both say that the finding is not PRE-EXISTING.
- Both confirm the three places: `docs/adr/0008-generated-criteria-preserve-human-constraints.md:9`, `src/smi_campaigns/responses/__init__.py:40` and `docs/user-guide.md:1494`.
- claude-2 names one more instance that the candidate does not have: `docs/costs.md:114`. Only that voter reported it.
- Both say that no acceptance criterion fails: the contract table "Documents" and E59 do not name these sentences.

## Votes

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":false}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
