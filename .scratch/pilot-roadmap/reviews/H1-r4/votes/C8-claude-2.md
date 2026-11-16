# C8 vote (claude-2)

Vote: REAL. Severity: MINOR. own_repro: true.

Evidence (own probe at checked-out HEAD bf31598; product files same as review head aca807d):
$ git grep -n maxfail -- implementation-roadmap/gap-analysis.md tools/check.py
implementation-roadmap/gap-analysis.md:29:| Test baseline | [tools/check.py](../tools/check.py) runs pytest with `--maxfail=1`; ...
implementation-roadmap/gap-analysis.md:48:The shared check runs pytest with `--maxfail=1`. As historical planning evidence, the inherited run stopped ...
tools/check.py:96:        '--maxfail=0', '--continue-on-collection-errors'], cwd=root))
- Same two sentences in implementation-roadmap/source/gap-analysis.md.tmpl:29 and :48 (git grep).
- Spec Requirement 4 and contract AC10 forbid --maxfail=1; docs/development.md was updated (line 275 states --maxfail=0). The roadmap's "historical planning evidence" qualifier covers the inherited run's counts (51 passed / 1 failed), not the present-tense claim about what tools/check.py runs, so it does not excuse the drift.
- Introduced by H1 (baseline 4403f6c tools/check.py had --maxfail=1). Reachable by any reader; CLAUDE.md requires docs aligned with current implementation.
- Impact is documentation only (no behaviour/gate effect), hence MINOR. Fix: reword rows to "inherited run used --maxfail=1" in both gap-analysis.md and the .tmpl (the .tmpl is the generator source).

{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
