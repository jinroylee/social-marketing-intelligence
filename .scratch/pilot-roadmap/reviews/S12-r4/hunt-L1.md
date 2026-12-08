# S12-R4-L1-1 — Refused regeneration input leaves a claimed request and an action-history row

- Class: `spec-intent` / C6.3.
- Severity: **MINOR**. **PRE-EXISTING: yes** (the owner already committed this request claim before assessment at ticket base). No data loss or duplicate successor was observed.
- Location: `src/smi_review/decisions/commands.py:380`; owner commit at `src/smi_tasks/campaigns/__init__.py:229`–`232`.
- Expected: S12 contract E41 says each HTTP 400/403/409 command refusal leaves table contents byte-identical. AC1 says an explicit interpretation must be succeeded and belong to the same current brief; a blocked interpretation is refused.
- Actual: R3 with no model configuration produces a real `blocked` interpretation. Passing that ID to R8 returns HTTP 400 `invalid_request`, reason `criteria_interpretation_not_executable`, but inserts one `campaign_regeneration_requests` row with no outcome. The rejected action consequently appears in the offer history and the request ID remains claimed. The adapter checks stale heads before the owner writes, but does not check the selected interpretation before the owner's durable request claim.
- Input realism: **real**, produced entirely through the public R1/R3/R5/R8 routes, `completed_offer`, and the documented simulated offline coverage worker. No SQL tamper or owner stub is involved.
- Decided-list relation: not listed as a decided point; the staged no-write tests exercise parser, CSRF and stale-head refusals but not an R8 owner refusal on a real blocked interpretation.
- Instances: R8 is the affected adapter path; its deterministic/ranked owner dispatch shares the request insertion before interpretation resolution. The directly executed instance is deterministic R8 with a blocked interpretation. An unknown interpretation also left the same row on HTTP 404 in the first probe, but E41 explicitly names 400/403/409 and the candidate rests on the 400 reproduction.
- Baseline evidence: `git show 5460afeec3b5c26901d48767cdc8d208e706d04f:src/smi_tasks/campaigns/__init__.py` shows the same `INSERT INTO campaign_regeneration_requests` transaction before `self.recommend(...)`, so the owner defect predates S12. S12 exposes it in its new API without enforcing E41 for that owner refusal.

Reproduction (current probe file; fails only the no-write assertion):

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -B -m pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/L1-tmp-followup /Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/l1_probe.py::test_l1_refused_accept_with_blocked_interpretation
```

Literal output (run `review-20261208084022-46399`, source pinned `4b5030db8eef4f5bc0555e93af16bd6d2a6e36a6`):

```text
blocked interpretation accept: 400 {'code': 'invalid_request', 'phase': 'command', 'retry_kind': 'new-human-request', 'next_action': 'new-request', 'reason': 'criteria_interpretation_not_executable'}
changed tables: ['campaign_regeneration_requests']
FAILED ../../../../outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/l1_probe.py::test_l1_refused_accept_with_blocked_interpretation
1 failed, 1 warning in 2.61s
```

## Other executed probes and scope

Correction range reviewed before the full ticket range. Reviewed the objective, all 17 ACs and E01–E90, binding constraints, decided list, accepted correction instructions, neutral summaries and staged check evidence. No implementor, voter, verifier or other hunter report was read.

- External focused probe `test_l1_ordinary_worst_profile_retains_all_criteria_and_judgments` passed in run `review-20261208083946-45780`: real F12 plus two additional published accounts, 50 human criteria and 20 generated criteria, all at their six-byte JSON character bounds. R13 and R14 walks at limit 1, default and 23 returned each candidate/selection once and retained all 70 judgment/rationale entries; no ordinary input became unreadable. This checks content preservation in addition to the existing size/identity property.
- The initial unknown-interpretation variant returned 404 and changed only `campaign_regeneration_requests`; it failed its exploratory no-write assertion. It was replaced in the probe file by the stronger public-producer blocked-interpretation case above. Its original output is retained in managed run `review-20261208083946-45780/stdout.log`.
- Both database commands used the mandatory managed wrapper and completed; the lead was notified immediately before/after the commands and that no further L1 DB probes are needed.
- No full suite or broad existing module sweep ran. The staged full-suite log records 5,989 passed; the staged shared check stopped at expected guard diagnostics and has Python/Node stages `not_run`. No live provider or human browser run occurred. No product/source file was written.

No new MAJOR/BLOCKER candidate was demonstrated in the correction range.
