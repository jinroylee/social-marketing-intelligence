## S10-L — Lane
Situation: S10 adds public /api/v1 reads, changes owner instructions (protected files) and may add one table. Size M, single pass.
Options: (a) full lane (risk flags set: public API change, protected files, possible new table); (b) standard lane.
Proposal: Implementor and orchestrator: (a).

## S10-Q1 — What the inspector opens
Situation: the inspector shows observed, derived and human evidence together. Today the comparison candidate is the only unit that carries all three bases with exact dependencies and purge rules.
Requirement: "evidence(selection_id, purpose='display') return the common response envelope"
Options: (a) a selection is one comparison candidate, for frozen and current-knowledge comparisons; (b) one prefixed token for candidates, shortlist selections and query members, all three built now; (c) a raw support reference.
Proposal: Implementor: (a).

## S10-Q2 — Legacy screens retired
Requirement: "retire the legacy ... routes this screen replaces"
Situation: the old home page (campaign list, "Load your evidence first") is replaced by the new index. The old campaign, comparison and shortlist pages hold forms that spec S12 owns.
Options: (a) retire only the old home page; (b) also retire the read-only history panel of the old campaign page; (c) retire nothing (needs a decision record).
Proposal: Implementor: (a).

## S10-Q3 — Locale across navigation
Requirement: "Persist only a locale preference if needed, scoped to the local actor."
Situation: the shell keeps the locale in the URL query only for one page; old server links carry no query.
Options: (a) saved preference per actor: one new table and one command `POST /api/v1/preferences/locale`; `?locale=` still overrides for one page; (b) URL query kept by rewriting links, no table, no S10 command; (c) no continuity.
Proposal: Implementor: (a). Earlier rule (S04): keep the locale across navigation.

## S10-Q4 — Campaign detail content
Situation: the stored campaign read also returns generated interpretations and ranking text, which can carry governed source copies.
Options: (a) detail shows only source-free parts (brief history, heads, comparison and shortlist metadata); governed content only through the inspector; (b) detail returns everything as one governed envelope.
Proposal: Implementor: (a).

## S10-Q5 — Frontier and checked time
Situation: no owner exposes a frontier or a check time today. The client never orders frontiers.
Options: (a) each owner returns an opaque digest of the current content-free state of the exact inputs; `checked_at` is the owner's database time; no new table; (b) new stored revision columns on the source tables, used as the frontier.
Proposal: Implementor: (a).

## S10-Q6 — Index paging
Situation: the campaign list has no limit or cursor today.
Options: (a) `limit` 1–100, default 25, opaque cursor over (created time, id); (b) offset paging.
Proposal: Implementor: (a).

## S10-Q7 — Inspector size
Situation: the existing evidence read already stops at 100 observations.
Options: (a) at most 100 members per read, with exact total and a truncated flag; (b) member paging with a cursor.
Proposal: Implementor: (a).

## S10-Q8 — Parity with the old home page
Situation: the old home page shows "Load your evidence first" when there are no datasets or catalogs (checked: src/smi_review/views.py:117; test tests/test_review.py:392).
Options: (a) the index also returns source-free counts of datasets and catalogs; (b) drop that guidance.
Proposal: Implementor: (a).
