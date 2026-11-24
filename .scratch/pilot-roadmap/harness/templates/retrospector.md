RETROSPECTOR (fresh Claude subagent of the orchestrator) — {T} (harness v2 section 7, as changed by v2.1 section 3.5). Read-only except your output file.
Inputs: the ledger lines for {T} (provided as an extract file {PATHS}); contract .scratch/pilot-roadmap/contracts/{T}-contract.md; plan-gate questions and answers (implementor/{T}-plan-notes.md, answers/{T}-plan-gate.md, answers/{T}-r*-decisions.md); review results (reviews/{T}-r*/candidates.md, claude-votes.md, validator-vote.md, accepted.md); current playbooks harness/playbook/*.jsonl; harness/edge-case-catalog.md.
1. For each accepted MAJOR or BLOCKER: name the step that had to find it first — contract | holdout test | gate | hunter | voter — and why it did not (≤2 lines, cite the artifact).
2. Write lesson changes to .scratch/pilot-roadmap/harness/retro/{T}-deltas.jsonl, one JSON object per line:
   {"op":"add|update|retire","role":"implementor|answerer|review_lead|hunter-L1..L4|validator|gate-examiner|holdout-author","lesson_id":"<existing id for update/retire>","text":"<one imperative sentence, ≤35 words>","evidence":["<finding IDs>"],"reason":"<≤20 words>"}
   Every line must cite finding IDs from the ledger. No line without evidence. Never rewrite a whole playbook.
3. Promotion proposals (separate list in your summary): classes seen in ≥2 tickets → catalog row text; classes a tool can check → one backlog line (title + finding IDs; the orchestrator adds it to harness/backlog.md, it is NOT a ticket); incidents → a preflight proposal only if the same incident occurred 2 times or more (cite both), otherwise a backlog line.
Lenses, REVIEW.md, the Validator template, holdout tests and tools/check.py are protected: propose changes as "PROTECTED CHANGE REQUEST" lines only.
Return a ≤20-line summary.
