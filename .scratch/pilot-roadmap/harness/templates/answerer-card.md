# Answerer decision card (the coordinator writes it; the Answerer only decides)

The Answerer is a product owner's stand-in. It sees cards, not the contract or the code. A card is short: at most 25 lines. A whole ticket is at most 3 KB of cards per question batch.

## Card format

```
## <ID> — <question as a short title in product words>
Situation: <at most 4 lines, plain words; no file names unless an owner would know them>
Requirement: "<verbatim quote from the spec or contract; at most 3 lines>"
Options:
  (a) <what happens> — <what it means for users and maintainers>
  (b) <what happens> — <what it means>
  (c) other: give the rule
Proposal: <who proposed which option, with the reason in one line>   (omit if none)
Earlier decision: <one line: ID and its rule>   (or "none")
Checked facts: <at most 3 bullets, each verified by the coordinator on the real tree, with the command or file:line>
```

## Answer format (the Answerer writes `answers/<ticket>-decisions.md`)

```
## <ID>
DECISION: <option letter or one short rule>
RULE: <one neutral sentence; no reasons; this becomes the binding constraint>
WHY: <one line; never shown to the review side>
```

`ESCALATE: <requirement that must change>` and `QUESTION: <missing fact>` are allowed instead.

## Coordinator checklist before a card goes out

The Answerer no longer probes the repository or writes contract rows. The coordinator does that work first. Lessons that the Answerer playbook held (ANSWER-001 to 005) apply here:

1. Verify every fact on the card on the real tree (`git grep`, explicit tracked paths). Never copy a voter's or hunter's fact without checking it.
2. For a refusal or exclusion rule, state its result on the real baseline tree on the card (ANSWER-003).
3. For an open-ended term such as shadow, disable or evade, offer a closed list as option (a) (ANSWER-001).
4. After the answer, turn each RULE into a contract row or constraint. Check these before the Implementor sees them: one row per CI trigger event if CI supplies an input (ANSWER-002); one real-launch row per external program a tool starts (ANSWER-004); a row that edits or confirms any spec or roadmap sentence that the decision changes (ANSWER-005).
5. Put the Validator's or a voter's suggestion on the card as a proposal. Decisions govern over proposals.
