# REVIEW.md — what a failure is in this repository

Protected file (harness v2, section 7). Change only with the product owner's approval at a checkpoint,
after a replay run (3 runs; the changed text must not find fewer replay defects).
Last change: checkpoint 10 (owner approval 2026-12-02, theme A): severity of a partial correction. Before that: harness v2.1 section 4.3 (owner approval 2026-11-24): severity on synthetic input, tie rule, Validator severity.
These changes alter severity only, not what a finding is, so no replay run was needed.

## A finding is
A difference between what the spec, the approved contract or a documented interface requires and
what the code at the review head does, shown by a reproduction. In this repository the costly
failures have been:
- Explicit user input silently dropped or overridden by derived or default behaviour.
- A cap, limit or window applied in an order that changes the documented result.
- Text matching that accepts a fragment of a longer word, or rejects a whole-word match next to CJK, accents or particles.
- Exclusion or negation text treated as a positive interest.
- Parsers and CLI that crash or accept input beyond a documented limit (nesting, huge integers, abbreviated flags, long paths).
- A code list (reason, failure, status) that one module emits and another does not know.
- Docs, ADRs, AGENTS.md or ERD that state behaviour the code no longer has.
- Existing callers whose behaviour changed without the spec asking for it.
- Tests that pass because they assert the implementation's own reading instead of the spec.

## Not a finding (do not report)
Style, naming, formatting, refactoring wishes, extra diagnostics or logging, cleanup, speculative
performance without a measurement against a stated budget, and behaviour the spec or the Answerer
constraints explicitly allow.

## Evidence each finding must have
1. ID `SNN-RK-<lens>-<n>`, class tag (edge-case-catalog / harness v2 section 8) and severity:
   - BLOCKER: an acceptance criterion fails, data loss/corruption, secret exposure, or the check fails.
   - MAJOR: wrong result on a reachable input the spec or contract covers.
   - MINOR: wrong result on a rare reachable input, or doc drift that misstates behaviour.
   - A finding that reproduces only on synthetic input is MINOR at most. Synthetic input is input that no file in
     the tree and no documented caller or user path can produce. Say in the finding whether the input is real or synthetic.
   - When the REAL votes do not agree on severity, the tally uses the lower one. `accepted.md` shows the Validator's
     severity next to the tally severity.
   - Severity of a partial correction (owner approval 2026-12-02, checkpoint 10, theme A): when an accepted MAJOR is
     only PARTLY corrected, and the rest of the class still fails the same binding sentence on real input, the finding
     keeps MAJOR. A partial correction does not lower the severity. `accepted.md` shows the Validator severity
     beside the tally severity, and marks a finding as "PARTIAL of an accepted MAJOR" when this rule applies.
2. `file:line` at the review head.
3. Expected behaviour (cite the spec section, contract row or doc) and actual behaviour.
4. A reproduction: a probe command with its literal output, or a failing test (path and output).
   A finding without a reproduction is a POTENTIAL RISK and cannot be accepted.
5. All instances of the class in the range, not only the first.

## Paths to skip
- Do not open: `.env`, `.env.*`, any untracked credential file; `.scratch/pilot-roadmap/orchestration-state.md`,
  `.scratch/pilot-roadmap/implementor/`, `.scratch/pilot-roadmap/answers/`, `.scratch/pilot-roadmap/issues/`,
  `.scratch/pilot-roadmap/dispatch/`, `.scratch/pilot-roadmap/harness/ledger.jsonl`, other roles' files in `harness/playbook/`,
  `harness/holdout/`, earlier review/validation/vote files, `reviews/interrupted/`.
- Do not review: `.scratch/**` changes, `uv.lock`, generated client catalogs, fixtures' bulk data
  (read them only to build a reproduction).
- Search with `git grep` or explicit tracked paths only. Never print environment variable values.

## Running things
- Use the check record (`harness/check-records/<sha>.json`) instead of rerunning the full suite.
- Run focused tests and your own probes. Until H2 is complete, run database tests only when the review lead
  says no other database test is running.
- No live provider calls; no real provider secrets.
