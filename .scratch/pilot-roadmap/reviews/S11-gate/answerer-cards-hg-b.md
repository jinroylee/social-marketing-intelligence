## S11-HG4 — R70 has no operator input
Situation: R70 expects `configuration: local_prerequisites_satisfied` with `activation: not_activated` for the provider keyword route with live discovery off. In the shipped configuration the same switch sets both, so a satisfied provider route is always `activated`; the combination exists only when the facet function is called directly.
Requirement: AC4 (readiness facets are computed separately).
Options:
  (a) R70 becomes a direct call of the facet function with the switch off. — tests the separate facets.
  (b) R70 expects `activated`. — tests the shipped configuration only.
Proposal: coordinator (a): it keeps the point of R70 (the facets are separate).
Earlier decision: none.
Checked facts: no hidden test fails; the holdout tests both readings.

## S11-HG5 — R47 says the method comes "from the registry entry", but AC1 gives the entry no method key
Options: (a) R47 reads "from one map in the registry module"; AC1's key set stays. (b) Add a method key to the entry.
Proposal: coordinator (a): no code change; AC1 stays exact.
Checked facts: the method comes from `capabilities.TASK_METHODS`; no test fails.

## S11-HG6 — No captured_at rule for `snapshot-json`
Situation: AC1 gives `snapshot-json` the time rule `captured_at`; AC2 has comparison rules only for `unknown`, `retrieval_clock` and `source_record`.
Options: (a) AC2 adds "`captured_at`: it equals the record's `captured_at`, or null when absent". (b) AC2 says `snapshot-json` capture time is not compared.
Proposal: coordinator (a): every route then has a checked rule.
Checked facts: no test compares it now.

## S11-HG7 — What is `ranked_count`?
Options: (a) the number of ranked candidates (6 in R2, where 3 are admitted). (b) the number admitted.
Proposal: coordinator (a): as built; the omissions show the rest.
Checked facts: built as the length of the ranked list; no test fails.

## S11-HG8 — Does the rank-inputs read need the synthetic opt-in?
Situation: like every other governed evidence read, the rank-inputs read refuses synthetic observations (`synthetic_evidence_excluded`) unless the caller passes `include_synthetic=True`. The offline keyword route makes only synthetic data. AC8 and the docs do not say so.
Options: (a) Keep the opt-in; AC8 and docs name it. (b) Return synthetic rank inputs with no opt-in.
Proposal: coordinator (a): same rule as the other reads.
Checked facts: the same refusal code exists in other reads at the ticket base.

## S11-HG9 — R66 expects a web entity in the graph, but web results are not retained
Situation: R66 expects separate graph entities for the web, Bright Data keyword and offline keyword results. The installed tiktok-web policy does not retain the data, so it never makes a graph entity (S11 did not change this).
Options: (a) R66's graph check covers the retained routes only. (b) Change the web retention.
Proposal: coordinator (a): retention is not part of S11.
Checked facts: the hidden test checks 2 of 3 graph namespaces and passes.
