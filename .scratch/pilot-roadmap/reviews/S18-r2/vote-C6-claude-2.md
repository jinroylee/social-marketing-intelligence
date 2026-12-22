# Vote C6 — claude-2

Vote: REAL. Severity: MINOR. Input: synthetic for the cap effect (hand-built pages); the precursor (a dangling relationship that is still counted) reproduces with the committed model world.
Requirement (inputs/S18-contract.md):
- Line 25, Client bounds: "held relationship IDs ≤ 2,000 ... A held relationship ID is a relationship ID in a membership whose two endpoint IDs are held."
- Line 96, R12: only "A page that would exceed them" is cut; "a relationship with an endpoint that is not held is not held."
Code: `graph-state.mjs` `admit` adds every `page.members.relationships` ID to `heldRelationships` with no endpoint check. It checks endpoints only for the incoming page. `removeIds` keeps a relationship whose endpoint it removed. `pages.py:495-502` gives `root_unavailable` with `relationship_ids: []`, so the client gets no list of those edges.
Own probe: `node OUT/voters/C6-2/probe.mjs` (5 branches x 8 pages x 50 edges, the owner page bound; M is withdrawn, Expand M, `root_unavailable`, Collapse M, then Expand Z with 5 new edges and a cursor). Literal output:

    {"hub":true,"heldM":false,"countedByCode":2000,"heldByContract":1995,"visibleBefore":1995,"newEdgesShown":0,"bound":true,"loadMore":false,"notice":1}
    {"hub":false,"heldM":true,"countedByCode":1995,"heldByContract":1995,"visibleBefore":1995,"newEdgesShown":5,"bound":false,"loadMore":true,"notice":0}
    {"model":"root_unavailable","mHeld":false,"danglingCounted":1}
    {"afterReplay":true,"danglingCounted":0}

Line 1 is the claim. Line 2 is the control with the same 1,995 qualifying edges and no edge to M. Lines 3 and 4 use the committed `Session`/`serve` model world, without a fixture page.
Reasoning: with 1,995 held relationships by the contract definition, 5 more reach exactly 2,000, so R12 permits all 5. The code shows none, reports the client bound and removes Load more.
Limits: the effect needs about 2,000 relationships on the screen plus a withdrawal between replays. In the model world the next successful replay removed the dangling ID. No case exceeds the bound or shows a wrong edge. I ran no database producer for this volume.
Decided list: no overlap. C2 of round 1 bars additions from older reads; here the Z read is sent after the removal. S18-Q5 fixes the number, not this count. Not PRE-EXISTING by the candidate's baseline check (I did not repeat it).

{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
