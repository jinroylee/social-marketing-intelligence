# Vote C6 — claude-1

Vote: REAL. Severity: MINOR. Input: synthetic for the wrong result (page fixtures at the cap); the precursor needs only the committed model world.
Requirement (OUT/inputs/S18-contract.md): line 25, Client bounds: "A held relationship ID is a relationship ID in a membership whose two endpoint IDs are held." Line 96, R12: only "A page that would exceed them" is cut; "a relationship with an endpoint that is not held is not held."
Code: `graph-state.mjs` `admit` adds every `page.members.relationships` ID to `heldRelationships` with no endpoint test. `removeIds` leaves a relationship of a removed entity in the membership unless its ID is listed.
Reach: `restart_required` lists only the relationships that its own branch saw (`src/smi_knowledge/graph/pages.py`, `seen_edges`), so relationships of sibling branches stay. This path needs no `root_unavailable` and no collapse; it is a second route to the state that the candidate describes.
Probe (own): `node OUT/voters/C6-1/probe.mjs` (committed `Session`; at most 50 relationships a page, at most 8 pages a branch). I did not run or open the finder's probes. Literal output:

    P1 {"status":"restart_required","nHeld":false,"countedRel":3,"definitionHeld":0}
    P2 removal
      full {"hubHeld":true,"counted":2000,"definitionHeld":2000,"visibleEdges":2000}
      after restart_required {"hubHeld":false,"counted":1950,"definitionHeld":0,"visibleEdges":0}
      new branch, 100 valid edges sent {"hubHeld":false,"counted":2000,"definitionHeld":50,"visibleEdges":50}
       {"bound":true,"cursor":"d2","loadMoreOffered":false,"notice":1}
      after next revalidation {"hubHeld":false,"counted":100,"definitionHeld":100,"visibleEdges":100}
       {"bound":false,"loadMoreOffered":true}
    P2 control (last 2 lines)
      new branch, 100 valid edges sent {"hubHeld":true,"counted":150,"definitionHeld":150,"visibleEdges":150}
       {"bound":false,"cursor":"d2","loadMoreOffered":true,"notice":0}

Reasoning: with 50 relationships held by the definition, a valid page of 50 loses every relationship, shows the bound notice and loses Load more, which R12 does not allow. It stays MINOR: the cap state is synthetic, no withdrawn value shows, and a later good revalidation corrected it in the probe.
Overlap: S18-decided.md has no decision on this. Round 1 C2 is about late additions of removed IDs. The baseline has no `graph-state.mjs`, so it is not pre-existing.
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
