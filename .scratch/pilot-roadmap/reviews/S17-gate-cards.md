# S17 plan-gate cards (graph reads: bounded branch pages). Decide each card. Write short rules in ASD-STE100.

Requirement (spec S17 outcome): "A graph client can expand bounded branches without fetching an unrestricted graph or restoring withdrawn support."
Context: a graph client asks for one branch page at a time. Each page has a cursor for the next page. A page stays valid only while the evidence policy stays the same.

## S17-Q1 — How does the client learn that a branch needs a restart?
Situation: the policy changed (some support was withdrawn) after the client got a cursor. The next page cannot continue. The client must start again.
Options:
  (a) A normal answer with status "restart_required" and a list of unavailable IDs; no cursor — no change to the closed list of API error codes.
  (b) A new API error code "restart_required" (HTTP 409) — changes the shared error list and the client registry.
  (c) The existing 409 "conflict" code with a reason — the IDs have no defined place in the shared error shape.
Proposal: the Implementor recommends (a).
Checked facts: the API error codes live in one closed list (src/smi_review/api/codes.py); "restart_required" is not used anywhere yet (git grep).

## S17-Q2 — How long does a page cursor stay valid?
Options: (a) 300 s. (b) 900 s. (c) 3,600 s.
Situation: a person may read a branch for some minutes before they expand it. Each page also checks the policy, so a long life cannot restore withdrawn support.
Proposal: the Implementor recommends (b).

## S17-Q3 — Does S17 add the public API route for pages?
Requirement (spec S17 acceptance A04): the page read works "via public API". The next ticket (S18, the interactive graph) reads pages over HTTP.
Options:
  (a) Yes: one read-only GET route. Graph search creation stays the installed form POST.
  (b) No: only the Python interface now; S18 adds the route.
  (c) Yes: a GET route and a new POST route that creates a search.
Proposal: the Implementor recommends (a).

## S17-Q4 — Who chooses the branch ID?
Options: (a) The server derives it from the search and the seed; a client value is only checked. (b) The client sends an opaque label (1–64 letters, digits, "_" or "-"); the server binds and echoes it.
Proposal: the Implementor recommends (a).

## S17-Q5 — How many members can one branch page project? (limit range and default)
Options: (a) 1–100, default 100. (b) 1–1,000, default 500. (c) 1–10,000.
Situation: with (a), a branch covers only the first seed page of members. With (b), a branch can cross members of later seed pages. The installed per-member field bound keeps each build finite.
Requirement (spec S17 scope): "Graph seeds and continuation use the S07 selection port instead of the newest 100 members."
Proposal: the Implementor recommends (b).

## S17-Q6 — Does the installed whole-graph read follow continued seed pages?
Options: (a) No. The installed read stays as it is (first seed page only). Only the new page read uses continued seeds. (b) Yes. The installed read projects all pinned seed pages; HTML graph results can change.
Proposal: the Implementor recommends (a).

## S17-Q7 — What happens to expired page records?
Options: (a) Keep them. No pruning in S17 (the same as S07 query pages). The later ticket S41 owns cleanup. (b) Delete expired rows of the same search when a new page row is written. (c) Add an operator prune command in S17.
Checked facts: the S07 table knowledge_query_pages has no pruning code today (git grep for prune and DELETE in src/smi_knowledge/queries gives no result).
Proposal: the Implementor recommends (a).
