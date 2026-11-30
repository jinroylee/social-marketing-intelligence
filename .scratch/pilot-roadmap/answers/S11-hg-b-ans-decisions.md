## S11-HG4
DECISION: a
RULE: R70 calls the facet function directly with live discovery off and expects `configuration: local_prerequisites_satisfied` with `activation: not_activated`.
WHY: R70 exists to show that the facets are computed separately.

## S11-HG5
DECISION: a
RULE: R47 says the method comes from one map in the registry module, and AC1's entry key set stays unchanged.
WHY: The wording then matches the product, with no code change.

## S11-HG6
DECISION: a
RULE: AC2 adds the rule "`captured_at`: it equals the record's `captured_at`, or null when absent".
WHY: Every route then has a checked time rule.

## S11-HG7
DECISION: a
RULE: `ranked_count` is the number of ranked candidates, not the number admitted.
WHY: The name says ranked, and the omissions explain the difference.

## S11-HG8
DECISION: a
RULE: The rank-inputs read keeps the `include_synthetic=True` opt-in, and AC8 and the docs state it, including that offline keyword results need it.
WHY: Synthetic evidence follows one rule across all governed reads.

## S11-HG9
DECISION: a
RULE: R66's graph check covers only the routes whose policy retains data, and S11 does not change web retention.
WHY: Retention is not part of S11.
