# C8 vote (claude-1)
Vote: REAL
Severity: MINOR (REVIEW.md: "doc drift that misstates behaviour")
own_repro: true

Evidence:
- `git grep -n maxfail -- implementation-roadmap/gap-analysis.md tools/check.py` at the review head (product files identical to aca807d):
  - gap-analysis.md:29: "[tools/check.py](../tools/check.py) runs pytest with `--maxfail=1`; ..."
  - gap-analysis.md:48: "The shared check runs pytest with `--maxfail=1`. As historical planning evidence, ..."
  - tools/check.py:96: `'--maxfail=0', '--continue-on-collection-errors'], cwd=root))`
- Same text at implementation-roadmap/source/gap-analysis.md.tmpl:29 and :48 (git grep hit).
- The "Historical planning evidence" qualifier in both rows attaches to the inherited run's results (51 passed / 1 failed, stop at first failure), not to the present-tense claim about what tools/check.py runs. Row 29 sentence 1 and row 48 sentence 1 are unqualified present tense, and they are now false.
- Spec AC10/Requirement 4 removed --maxfail=1 from the recorded run; docs/development.md was updated (line 275 states --maxfail=0), the roadmap pages were not. The doc was true at baseline 4403f6c, so the drift is introduced by H1 (not pre-existing).
- Unaffected: plan.json, specs/01-*.md, implementation-sequence.md only mention "without --maxfail" as S01 scope.
- Fix: reword to the past ("previously ran with --maxfail=1; the shared check now uses --maxfail=0 --continue-on-collection-errors") in gap-analysis.md and the .tmpl.

{"candidate":"C8","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
