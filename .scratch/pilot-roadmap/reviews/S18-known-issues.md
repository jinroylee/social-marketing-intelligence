# S18 known issues (harness v2.1 sections 4.2 and 4.4: accepted MINOR findings, not corrected)

Round 2 findings that are MINOR (evidence in reviews/S18-r2/candidates.md and validator-vote.md):
- S18-R2-C6: a relationship whose endpoint is not held can still count against the 2,000 held relationship ID cap in a stress case (synthetic fixture; the contract says a held relationship ID needs two held endpoints).

Known limits (not findings):
- A damaged stored `queried_at` or `created_at` in the knowledge graph owner read (`KnowledgeGraph.read`, the page route) still gives a 503 for that read. This is S17 behaviour before S18 (PRE-EXISTING); S18 fixed the GR1 header. Round 2 candidate C5 was rejected by 2 of 3 votes for this reason.
