# D1 fresh plan gate

Reviewed the complete supplied D1 spec, contract, constraints, decided list and previous merged gaps, together with the harness review rules and edge-case catalog. This is a contract-only review: no product code, implementor material, hidden tests, database or provider was inspected or run.

No new blocking ambiguity or acceptance criterion without an observable oracle was found. Two new coverage gaps remain; neither needs a product decision because AC4 already determines the result.

| ID | Status / class | Missed concrete input | Required expected output and authority | Plan action |
| --- | --- | --- | --- | --- |
| PG1 | New, nonblocking coverage gap; C2 composition, C8.4 oracle coverage | DR3 contains two readable stopped instances whose schedule switch is **false**, with last-recorded times 12:00 and 18:00 UTC. | One `No (Stopped)` switch line, showing 18:00 UTC converted to the screen zone, followed by `2 stopped instances in this list`; KO uses the specified KO count text. Two health blocks remain. AC4 groups equal switch values without limiting the rule to true. | Add a row that groups false values. E30, E31, E32 and E40 group only true values; their false group is a singleton, so they do not directly catch a truthiness-based grouping rule. |
| PG2 | New, nonblocking coverage gap; C6.12 view freshness, C8.4 oracle coverage | Apply a DR3 reply with two stopped-on instances, then a newer successful reply in which one is running and one remains stopped. Separately, replace the first reply with a reply containing only one of its stopped instances. | After the state change there are two lines in the new DR3 order, each with its own installed text and no count text. After the removal there is one stopped line with no count text. The health panel has one block per instance in the newer reply. AC4's grouping and count apply to the list of the reply; running instances keep their own line. | Add a real client refresh row asserting that obsolete grouping, counts and health blocks disappear. E34 exercises missing DR3 answers and retained groups, rather than replacement by a changed successful reply. |

The new rows above are missing explicit examples, not implementation findings. No reproduction or severity is claimed by this plan-only review.

Already decided and resolved for this gate: D1-Q1–Q5; D1-G1–G12; the section-3 readings; the document exceptions; and the gapmerge answers. In particular, newest readable record time, unreadable-instance exclusion, default simulated mode, request-ID conflicts, truncated-list counts, route-derived screen coverage, count wording and placement, and unchanged health blocks are binding. They are not new gaps. The source's original zone-label, schedule-date and separate-migration questions are likewise resolved by the constraints and AC1–AC5.

No further question of intent is routed to the coordinator.
