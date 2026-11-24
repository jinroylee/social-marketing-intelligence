# Harness v2 — how the agents work

Authority: `harness-v2.1.md` (the product owner's message of 2026-11-24, which reduces the time per ticket), then
`harness-v2.md` (2026-11-16). Each overrides what came before it where they differ; v2.1 wins over v2.
Background: `../../harness-research/2026-11-16-orchestration-guardrails-self-improvement.md`.

## Files
| Path | What | Who writes |
| --- | --- | --- |
| `harness-v2.md`, `harness-v2.1.md` | The rules (v2.1 changes v2) | product owner |
| `ledger.jsonl` | One line per finding, vote result and incident | orchestrator |
| `metrics.md` | One row per ticket | orchestrator |
| `edge-case-catalog.md` | Hostile-input classes and the contract rows each needs | orchestrator (from Retrospector proposals) |
| `REVIEW.md`, `lenses/`, `templates/validator-vote.md`, `replay/` | Review definition and test set — **protected** | product owner approves changes |
| `playbook/<role>.jsonl` | ≤20 active lessons per role, each citing finding IDs | `tools/playbook_merge.py` only |
| `templates/` | Ticket templates; rendered by `tools/render.py` into `tools/tickets/` | orchestrator |
| `tickets/H*.md` | Harness ticket specs (H4, H5 from v2.1 section 3; H6 waits for the owner) | orchestrator |
| `backlog.md` | Retrospector proposals for tools, checks and preflight items, one line each, not yet tickets (v2.1 section 3.5) | orchestrator |
| `check-records/` | Script-written shared-check records | `tools/check_record.py` only |
| `retro/` | Retrospector delta lines | Retrospector |
| `roles.json` | Current Orca handles | orchestrator |
| `../contracts/<T>-contract.md` | Neutral contract per ticket | Implementor |

Transport: herdr since 2026-11-17 (was Orca); see `roles.json` and `templates/COMPLETION.md`.
Tools in `../tools/`: `preflight.py` (before every dispatch), `check_record.py`, `dbtest_lock.sh` (one DB test at a time until H2),
`tally.py` (section 4.3 vote rules), `playbook_merge.py`, `render.py`, plus `dispatch.sh` and `wait.sh` (herdr), `hc.sh` (herdr CLI wrapper); `dispatch_file.sh`, `watch.sh`, `peek.sh` are the retired Orca versions.

## The loop for one ticket
```mermaid
flowchart TD
  P[Preflight script] -->|HOLD| U[Tell product owner]
  P --> C[Implementor: contract + edge-case table + lane]
  C -->|SPEC CONFLICT| A2[Answerer]
  C --> G1[Answerer: approve intent]
  G1 --> G2[Review lead → fresh gap examiner]
  G2 -->|gaps| C
  G2 --> HO[Holdout author: full lane, or standard lane with C1–C3 rows]
  HO --> I[Implementor: implement, check_record.py]
  I --> H[Review lead: lens hunters of the lane → merge + baseline check → 2 blind voters]
  H --> V[Validator: blind 3rd vote + correction instructions]
  V --> T[Orchestrator: tally.py]
  T -->|PRODUCT DECISION / split / PRE-EXISTING| A3[Answerer: intent]
  T -->|accepted| F[Implementor: failing test commit, then fix commit]
  F -->|rounds 2–3: delta + accepted classes; only MAJOR+ is corrected| H
  T -->|no accepted| X[Close: risk-tier check, ledger, metrics, Retrospector]
  F -->|open after round 3| N[NEEDS ATTENTION: v2.1 §4.4 defaults, else one question to the owner]
```

## Lanes and limits (v2.1)

| Lane | When | Lenses | Holdout tests | Review rounds |
| --- | --- | --- | --- | --- |
| Full | a risk-tier condition (v2 section 6) or ticket size L | L1, L2, L3, L4 | yes | at most 3 |
| Standard | every other spec ticket | L1, L2, L3 (H3's checks cover doc and registry drift) | only with rows in catalog classes C1, C2 or C3 | at most 3 |
| Harness | H4, H5 and later harness tickets | L1, L3 | no | at most 2 |

- Round 1 corrects every accepted finding. In later rounds only accepted MAJOR and BLOCKER findings get a correction; accepted MINOR findings become known issues.
- Step-back note after round 2. Series rule: two rounds in sequence with the same class in the same file → the next correction changes the method.
- The plan phase of ticket N+1 may run while ticket N is in review or waits for sign-off; implementation stays one ticket at a time (v2.1 section 6).
- Order: S09, then H5 (check speed, standard static tools), one spec ticket, then H4; then spec tickets only. H6 waits for the owner's decision at the checkpoint.

## Roles and their tasks

### Orchestrator (Claude Opus, this tab)
Owns the loop through Orca; writes no product code, tests or `tools/` code.
- Runs `preflight.py` before every dispatch; holds and reports on any failure.
- Renders tickets, dispatches them, waits with `watch.sh`, verifies every result from files and receipts.
- Builds neutral inputs for the review side: `reviews/<T>-constraints.md` (Answerer constraints without reasons),
  `reviews/<T>-rK-handoff.md` (commit range, neutral summary, check-record path), `reviews/<T>-decided.md` (ID, claim, decision).
- Counts votes with `tally.py`, routes intent questions to the Answerer, writes `reviews/<T>-rK/accepted.md`
  (accepted findings + the Validator's correction instructions + binding decisions).
- Writes ledger lines and the metrics row, runs the Retrospector, merges its deltas with `playbook_merge.py`,
  promotes recurring classes to the catalog and writes tool, check and preflight proposals to `backlog.md` (not tickets;
  the owner chooses at the checkpoint). A preflight check is added only for an incident seen twice.
- Applies risk tiers (section 6) and stops for sign-off with a ≤20-line evidence pack; stops every 10 spec tickets.

### Implementor (Codex GPT-6.1-Sol, retained context) — the only writer
1. **Contract** (`templates/implementor-plan.md`): refined ACs + edge-case table (concrete input → exact output, every
   applicable catalog class), interfaces, out of scope, risk flags — neutral. Reasoning and questions go to `implementor/<T>-plan-notes.md`.
2. **Implement** (`implementor-implement.md`, `/poteto-mode`): satisfy every AC and row; docs/ADRs/AGENTS.md in the same change;
   commit; run `check_record.py`; write its report and a neutral change summary.
3. **Correct** (`implementor-correction.md`): accepted findings only; for each, a failing regression test commit, then the fix commit;
   records its response (fixed / wrong / intentional / no effect).
4. **Step back** after round 2 (`implementor-stepback.md`): is the approach wrong? propose another.
5. **SPEC CONFLICT** at any time: a non-penalized stop when spec, contract and tests cannot all hold.

### Answerer (Codex, retained context) — product owner's proxy, read-only
- Plan gate (`answerer-gate.md`): approves the contract's intent, answers the plan questions, writes neutral CONSTRAINTS
  (copied to the review side) separately from Rationale (never copied).
- Decisions (`answerer-decision.md`): SPEC CONFLICT, PRODUCT DECISION votes, split votes, PRE-EXISTING scope. Decides intent;
  correctness votes are applied after. Escalates to the product owner only when a spec requirement must change.

### Review lead (Claude Sonnet, Reviewer tab, `/clear` per task) — read-only coordinator of fresh Claude subagents
- Plan gate (`gate-examiner.md`): one fresh subagent lists edge cases the contract misses.
- Review round (`review-lead-round.md`): the lens hunters of the ticket's lane in parallel (L1 spec intent, L2 hostile input,
  L3 composition and regression, L4 contracts and drift; see "Lanes and limits"); merges duplicates; checks each candidate at the
  ticket baseline (PRE-EXISTING does not block); drops decided findings without new evidence; 2 blind voter subagents per candidate.
  Round 1 hunts the full range; rounds 2–3 hunt the correction diff and the classes accepted earlier.
- Gets: spec, contract, constraints, neutral handoff, REVIEW.md, check record, decided list. Never gets Implementor reports,
  `answers/` or earlier votes.

### Hunters L1–L4 and Claude voters (fresh Claude subagents of the review lead)
- Hunter: one lens, reports a defect *class* with all instances; each finding has file:line, tag, severity, expected vs actual,
  and a reproduction. No style/diagnostics/cleanup.
- Voter (`voter.md`): one candidate, independent reproduction, REAL / NOT REAL / PRODUCT DECISION with severity and evidence.

### Validator (Codex, `/new` + Full Access per round) — blind third voter, read-only
- `validator-vote.md` (protected): votes on every candidate without seeing the Claude votes; writes a correction instruction for each
  candidate (used if accepted); with no candidates, checks every AC and row and confirms CLEAN.
- One Codex pass per round; reruns the full suite only if the check record is missing or contradicted.

### Holdout test author (fresh Claude subagent of the orchestrator, after H2)
- Writes tests from the contract (and unlisted variants of each row) into a directory outside the Implementor worktree; the gate runs them.

### Retrospector (fresh Claude subagent of the orchestrator, after each ticket)
- For each accepted MAJOR/BLOCKER, names the step that should have caught it first (contract, holdout test, gate, hunter, voter).
- Emits add/update/retire lesson lines citing finding IDs; proposes catalog rows, and tool, check and preflight lines for `backlog.md`.
  It never rewrites a playbook or a protected file.

## Vote rules (v2 section 4.3 as changed by v2.1 section 4.3, implemented in `tools/tally.py`)
ACCEPT: ≥2 REAL and ≥1 REAL with its own reproduction. REJECT: ≥2 NOT REAL. Any PRODUCT DECISION → Answerer, then apply
correctness votes. Anything else → Answerer with reproductions. Severity: most common among REAL votes; tie → lower.
A finding that reproduces only on synthetic input is MINOR at most (voters apply this; see REVIEW.md). `accepted.md` shows the
Validator's severity next to the tally severity.
PASS = no accepted finding; otherwise RETRY. Open after round 3: only MINOR → close with known issues; MAJOR+ with a changed
method after the step-back → one more round; otherwise NEEDS ATTENTION (one two-option question to the owner). A ticket with
open accepted findings is CLOSED WITH KNOWN ISSUES, never PASS.
