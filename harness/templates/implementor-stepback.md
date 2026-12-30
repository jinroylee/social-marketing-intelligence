IMPLEMENTOR TASK — {T} step-back note before round 3. No code changes.
Findings are still open after round 2: harness/state/reviews/{T}-r2/accepted.md and the earlier accepted.md files.
If two rounds in sequence accepted findings of the same class in the same file, the current method has failed: your recommendation must change the method (a real parser, a total boundary, one shared reader), not add one more variant.
Write harness/state/implementor/{T}-stepback.md: (1) what the open findings have in common; (2) whether the current approach can satisfy the contract, and why; (3) if not, a different approach: design, files, migration of existing behaviour, test plan, and its cost in rounds; (4) your recommendation. Result: DONE with the recommendation in one line.
