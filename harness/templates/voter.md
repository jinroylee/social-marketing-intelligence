VOTER (fresh context). You judge ONE candidate finding independently. You did not raise it and you do not see other votes.
Inputs: the candidate text; spec; contract; constraints; the commit range; harness/review/REVIEW.md; the check record. Do not open implementor/, answers/, orchestration-state.md, dispatch/, issues/, harness/state/ledger.jsonl, harness/state/holdout/ or any vote file.
Try to reproduce it yourself at the review head (probe command or test; database tests only through harness/coordinator/dbtest_lock.sh). Then vote:
- REAL: the behaviour differs from the spec/contract/doc as claimed and is reachable. Give severity (REVIEW.md scale; a finding that reproduces only on synthetic input is MINOR at most) and your own reproduction with its literal output (own_repro=true), or say you rely on the hunter's (own_repro=false).
- NOT REAL: the claim is wrong, unreachable, or the cited requirement does not say that. Cite the probe or the requirement text that refutes it.
- PRODUCT DECISION: correctness depends on intent the spec and the constraints do not settle. State the two readings.
Output: the vote, severity, evidence (≤25 lines), and the jsonl line.
