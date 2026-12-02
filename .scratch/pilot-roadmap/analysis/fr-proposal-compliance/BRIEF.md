# Brief: do the roadmap tickets still comply with FR.md and POPOSAL.md?

You are an analyst. You are READ-ONLY on the repository. You write exactly one file: the report named in your assignment. You change no code, test, doc or tool.

Repo root: /Users/makinarocks/workspace/personal/social-marketing-intelligence (all paths below are relative to it).

## Secrets rule (verbatim, owner standing rule)
Never open, cat, grep or otherwise print .env, .env.* or any other untracked secret/credential file; search with `git grep` or with explicit tracked paths only, and never print environment variable values.
Also: run no network call, no live provider call, no database test, no server. Read only.

## The two authorities (read both fully first; they are short)
- `FR.md` (53 lines): the functional requirements.
- `POPOSAL.md` (183 lines): the product proposal.
Cite them by line number, e.g. `FR.md:45` or `POPOSAL.md:55`. Quote the exact words that matter (short quotes).
Secondary authority (implements the two above, may be stricter or looser; note any difference): `docs/functional-requirements.md`, `docs/roadmap.md`, `implementation-roadmap/decisions/*.md`.

## What a "ticket" is
- The 45 specs: `implementation-roadmap/specs/NN-*.md` (S01..S45; the file number is the S number). Read the whole spec file of each ticket in your group.
- Plan context: `implementation-roadmap/traceability.md` (rows FR-A01.. map the requirement IDs to specs; the IDs derive from FR.md and POPOSAL.md), `implementation-roadmap/architecture-target.md`, `implementation-roadmap/implementation-sequence.md`, `implementation-roadmap/gap-analysis.md`.
- Owner decisions and amendments since the plan: `.scratch/pilot-roadmap/orchestration-state.md` (decision table around lines 380-400: U1..U7, W01, W02; ticket table around lines 405-450), `implementation-roadmap/decisions/`.
- For tickets that are already BUILT (S01, S02, S03, S04, S06, S07, S19, S09, S10, S11), compliance means two things: (1) the spec, and (2) what was actually built and decided. Evidence for (2): `.scratch/pilot-roadmap/contracts/Sxx-contract.md` (S09, S10, S11, S19 only), `.scratch/pilot-roadmap/reviews/Sxx-*` (known issues, decided lists, sign-off packs), `.scratch/pilot-roadmap/answers/` (Answerer product decisions), `.scratch/pilot-roadmap/harness/ledger.jsonl` (use `git grep`/python json reading of tracked files only), the built code under `src/` and its `AGENTS.md`, and the docs under `docs/` (read the docs and code; do not run them).

## Question to answer for EACH ticket in your group
Does the ticket (and, if built, what was built) still comply with FR.md and POPOSAL.md? Check these five things:
1. COVERAGE: which FR.md and POPOSAL.md clauses (by line number) does this ticket claim to deliver or touch? Is each claim backed by the spec's acceptance section, or only by words in its outcome/scope?
2. CONFLICT: does anything in the ticket contradict an FR.md or POPOSAL.md statement (quote both sides)? Includes a narrower or different rule that FR/Proposal state differently.
3. NARROWING: where the ticket delivers less than FR/Proposal says, is the narrowing recorded as a decision (an Answerer decision, owner decision U/W item, an ADR, or the target-versus-installed wording that FR.md and POPOSAL.md themselves use)? An unrecorded narrowing is DRIFT. A recorded one is fine; name the record.
4. OVER-REACH: does the ticket add behaviour that FR/Proposal exclude or do not authorize (for example POPOSAL.md:7 "does not publish content, contact creators, purchase media or change connected marketing systems", server-side approval rules, "no direct answer from fresh fetch")?
5. DRIFT SINCE PLAN (built tickets, and pending tickets whose blockers changed): did a later decision, review round, known issue or Answerer ruling change what the ticket delivers or promises, so that the spec text or the docs no longer match FR/Proposal or each other? Pending tickets: did a built ticket (S09, S10, S11, S19 ...) change an interface or assumption that this spec still relies on?

## Hard constraints extracted from FR.md and POPOSAL.md (check every ticket against the ones it touches; add any I missed)
- Shortlist is saved automatically with no human approval; human curation is optional and separately attributable (FR.md:14, POPOSAL.md:49, 103). Discovery completion notifies and offers regeneration; never changes the saved shortlist.
- Eligible account = stable platform identity + at least one permitted ingested supporting observation; full profile not required (FR.md:14, POPOSAL.md:49).
- Assistant-origin enrichment needs explicit user approval before submission, enforced on the server side, also for agent tools / MCP (FR.md:19, 49; POPOSAL.md:50, 57, 105). Approved search may go beyond registered keywords.
- Newly fetched results never answer directly and are not used before ingestion (FR.md:24; POPOSAL.md:50).
- X monitoring: investigation uses existing KB context only, no more external searches; light path; bounded recent observations and alert evidence kept separate; selective promotion; not full ontology ingestion of every post (FR.md:33-36; POPOSAL.md:51, 162).
- Scheduled discovery: at most 10 keywords per workspace; N = 50 unique eligible new posts per day in total, not per keyword; priority recency/engagement/trend (FR.md:45; POPOSAL.md:55).
- Progressive acquisition: broad first, supplementary selectively, stop when not worth the cost or at bounds (FR.md:46; POPOSAL.md:57).
- Incremental updates: track known posts/entities, freshness, prior retrievals; no duplicate searches (FR.md:47).
- Agent-accessible operations through internal endpoints or MCP-compatible tools; approval enforced server-side (FR.md:49).
- Spending: actual spend and ceilings where reliably derivable; forecasts labelled otherwise; spending controls separate from task approval, per-job bounds and value-based stopping; no double count of retries (FR.md:51; POPOSAL.md:166-168).
- Knowledge graph explorer and pipeline/lineage view (FR.md:40-41; POPOSAL.md:52-53); graph database not required.
- Product supports decisions; it does not publish, contact creators, buy media or change connected systems (POPOSAL.md:7). A monitoring signal does not start a campaign automatically (POPOSAL.md:45).
- Every consequential result states decision, observed population, market and source coverage, time window, metric and method versions, evidence, uncertainty, freshness, limits (POPOSAL.md:89-99). Attribution is not incremental effect (POPOSAL.md:89).
- Provenance and retention: revocation and deletion propagate through observations, canonical fields, indexes, extracts, monitoring and alert copies, rebuilds (POPOSAL.md:164). Source rights and permissions stay attached.
- Deterministic services own metric definitions, joins and constraints; models support retrieval, extraction, ranking, anomaly detection; LLMs support criteria, investigation, explanation grounded in evidence (POPOSAL.md:103).
- Beauty KR/JP first; one multilingual core model; Korean/Japanese models need local evaluation (POPOSAL.md:9-15, 101).
- Ontology contract: stable objects, relationships, curated properties, analytical functions, a small set of internal actions; relationships with dates/roles/evidence become objects (POPOSAL.md:107-138).
- Canonical state is authority for KB queries, recommendations and answers; projections rebuildable; X detection may use its own bounded observations before KB publication but alerts do not make them authoritative KB facts (POPOSAL.md:162).

## How to judge (rules)
- FR.md and POPOSAL.md themselves separate target from the installed pilot (FR.md:53, POPOSAL.md:17-26, 172). A pilot ticket that delivers a bounded part is NOT a conflict if the bound is stated and nothing claims more. It IS drift if a doc, spec or acceptance text claims more than is delivered, or if the bound contradicts a hard constraint above without a recorded decision.
- Be neutral. Do not assume the ticket is fine or broken. Verify by reading the actual texts. Report negative results (checked, no problem) briefly, too.
- Read the real text. Never judge from a title, a summary or the traceability row alone. Cite file:line for every claim (both sides of a conflict).
- Distinguish: VERIFIED (you read both texts) / INFERRED (reasoned, not stated) / NOT CHECKED (say why).
- Keep severity honest. CONFLICT = contradicts a hard constraint or an explicit sentence. DRIFT = unrecorded narrowing or stale/inconsistent claim. NOTE = worth knowing, no action. Do not inflate.

## Report format (write exactly this structure to your assigned file)
```
# Compliance report: <group name>
Analyst scope: <ticket list>. Read: <the files you actually read, short list>.

## Summary table
| Ticket | Status (built/pending) | Verdict | CONFLICT | DRIFT | NOTE | FR/Proposal clauses covered (line numbers) |
Verdict values: COMPLIES | COMPLIES WITH NOTES | DRIFT | CONFLICT

## Ticket sections (one per ticket)
### Sxx name
- Verdict: ...
- Covers: FR.md:.. ; POPOSAL.md:.. (with the spec acceptance item that backs each, or "outcome text only")
- Findings: numbered; each with TYPE (CONFLICT/DRIFT/NOTE), what, evidence (file:line both sides, short quotes), VERIFIED/INFERRED, and the smallest fix (which doc/spec text to change, or which decision is needed from the owner).
- Checked, no problem: one line.

## Group-level findings
Cross-ticket patterns, FR/Proposal clauses in your reading that none of your tickets covers (list line numbers), and questions for the owner.
```
Your final chat message to the coordinator: at most 25 lines: the summary table in plain text, the count of CONFLICT/DRIFT/NOTE, the top 3 findings, and the report path. Do not paste the report.
