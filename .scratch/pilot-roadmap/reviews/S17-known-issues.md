# S17 known issues (accepted findings that were not corrected)

Source: review rounds 2 and 3 (harness v2.1 section 4.2: MINOR findings in rounds 2 and 3 are recorded, not corrected; 4.4: only MINOR findings open after round 3 -> CLOSED WITH KNOWN ISSUES). Evidence: reviews/S17-r2/ and reviews/S17-r3/ (candidates.md, claude-votes.md, validator-vote.md, verify-r1.md, verify-r2.md, tally). Code head: a3f8623.

## Round 2
- **S17-R2-C2 (MINOR, synthetic SQL tamper; S17-R1-C4 PARTIAL):** three instances still get past the fail-closed page path: a nested `coverage` inspection count that is not a number (TypeError from the seed page; HTTP 503 on the route), a wrong-typed known saved-scope key (gives `invalid_graph_cursor`), and an unknown saved-scope key that a seed page and a pinned replay accept (the replay writes one more manifest row). One root cause: the page validates the stored ordinal-0 `query_scope` and nested `coverage` only in part. Correction instruction: reviews/S17-r2/validator-vote.md, C2.

## Round 3 (each item has a correction instruction in reviews/S17-r3/validator-vote.md)
- **S17-R3-C1 (MINOR; votes REAL, REAL, REAL; S17-R2-C1 PARTIAL):** the page result echoes `captured_from` and `captured_to` outside the response budget. A valid ISO timestamp with 300,000 fractional digits (public `GraphScope` and the form parser accept it) makes a page of 1,048,576+ bytes and the route answers HTTP 500 `response_too_large`. The ID lists are fixed (R2-C1). Open decision for the owner at the checkpoint: the round-2 tally severity was MINOR (Validator MAJOR), so no further correction round was started.
- **S17-R3-C3 (MINOR, synthetic SQL tamper):** a tampered nested member `versions.interpretation_ids` raises out of `page()` and not `stored_state_unreadable`.
- **S17-R3-C4 (MINOR, doc and status drift):** a first branch page that returns no item but has a cursor (the work limit is used up by filtered or hop-limited edges) reports status `empty`, and `docs/knowledge.md` and contract AC9/E36 do not define this case.
- **S17-R3-C5 (MINOR, doc drift):** `docs/knowledge.md:368` and `:411` still state a 100-member projection bound; a page projection holds up to 1,000.
- **S17-R3-C6 (MINOR; Answerer decision S17-R3-C6, option a):** a branch page request without traversal keys uses its own default bounds (at most 50 relationships and 51 nodes) and not the saved `neighbor_limit`. The code stays. The branch-page section of `docs/knowledge.md` must state these defaults (docs change for a later ticket).
- **S17-R3-C2 (REJECTED, 3 NOT REAL):** a byte-limit stop with a cursor that reports `traversal_coverage.truncated` false. Not a defect.

## Earlier rounds and plan time
- KL1 to KL7 (reviews/S17-decided.md): a seed continuation by another actor or `include_synthetic` value gives `invalid_graph_cursor` when a new ordinal must be pinned; the E46 fixture size; the byte rule per item in traversal order; the traceability files stay a planning snapshot; a seed-page restart uses `page_issued` of the issuing ordinal; a tamper of catalog association values has no row; on the `restart_required` path `seen` and `seen_edges` have only the static bounds.
