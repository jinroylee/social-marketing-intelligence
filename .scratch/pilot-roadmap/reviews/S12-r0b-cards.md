# S12 round-0 card (conflict found by the holdout author). Decide. Short rules in ASD-STE100.

## S12-E57 — Successor over evidence that a task found
Facts:
- Rule AC1: every S12 command and read runs with `include_synthetic=false`; the commands never accept that key.
- The only discovery route in this repository is an offline fixture route (`offline-keyword-json`). All evidence that a discovery task collects through it is marked synthetic.
- Spec acceptance S12-A05 and contract row E57: a coverage task finishes, the posts it found get published interpretations, and the successor (the follow-up recommendation) lists the brand criterion as `satisfied` with those interpretation IDs as support.
- So with `include_synthetic=false` the successor cannot see the support that the task found, and E57 cannot hold over the offline route.
Options:
  (a) Keep AC1. Synthetic support never counts in a successor. Row E57 is tested with non-synthetic published interpretations (made by the normal ingestion and publication owners). Over the offline route, the successor lists the criterion as `unknown` and the read says the support was synthetic and excluded.
  (b) A command over a campaign whose own evidence is synthetic runs with `include_synthetic=true`. The owner sets it from the campaign, never from the request body. A person sees a synthetic mark on the successor.
Proposal: (a). Synthetic evidence must not become a satisfied criterion in a recommendation.
