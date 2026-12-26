# S27-g1a decisions (Answerer)

## S27-G1
DECISION: a
RULE: A new `check_checkpoint(checkpoint)` of `TikTokKeywordCollector` refuses the AC16 checkpoint, `_ControlledCollector.collect` calls it right after `require_available` and before the `not_before` check and the cap read, and `collect` calls it too.
WHY: A checkpoint of this shape never becomes valid by waiting, and no second cost operation is dispatched (E138).

## S27-G2
DECISION: a
RULE: When the plan detail step is `returned` and no profile observation is saved, the worker catches the `OSError` from `runner.resume`, writes `evidence_not_saved`, finishes the run (`advance` with `complete=True`, then `finish`), builds the report with `runner.inspect` and goes on to publication, and every other `OSError` is raised again after the AC15 frontier.
WHY: AC15 stays as written, and the broad evidence still publishes (S27-Q9).

## S27-G3
DECISION: a
RULE: A failed `_finish` stops each non-terminal step in the same transaction (broad `broad_source_failure`, detail `primary_source_failure`, class `source_failed`), and the EN and KO texts of both reasons say that the step did not finish and do not claim that the source failed.
WHY: No new code, the task failure code keeps the real cause, and the step text stays honest.

## S27-G6
DECISION: a
RULE: The broad step stores the first limit code, else `processing_not_permitted` when that issue exists, else `broad_source_failure`, with one row for each issue code and one for two issues in one report.
WHY: `policy_denied` is the more exact class for a processing denial.

## S27-G7
DECISION: a
RULE: The detail reason is `approved_profile_not_discovered` when the run has no support member and no member is unavailable, and `source_support_unavailable` only when a member exists and is denied.
WHY: Each reason then means what its text says, as in S27-Q16.

## S27-G9
DECISION: a
RULE: The first writer wins in both tables (the decision insert is `ON CONFLICT DO NOTHING`, and the step row changes only when that insert wrote a row), a move outside the table of legal moves writes nothing and is not an error, and the contract gives the table and one row for each illegal pair.
WHY: A replay writes nothing (S27-Q1), also when it arrives after a later move.

## S27-G11
DECISION: the recommended values
RULE: Skip with no target gives `broad_step_not_executed`, `marginal` is null until the information-value check runs and 0 at `field_already_supported` or `unchanged_evidence`, `bounds` hold the task limits with `basis: "task_limit"` at `planned` and the remaining limits from `selected`, and `support` is `{basis, matched, collected}` with `support_count` and `available_count` from `collected`, else `matched`, else `basis`.
WHY: Each value has one stated meaning at each state, and E21 and E3 stay.

## S27-G15
DECISION: a for the document case, b past collection
RULE: An in-progress legacy task with a document imports as option (a) states (a damaged document gives detail `stopped` with `source_support_unavailable`), and AC10 says "a task whose attempt has `publication_support` gets no plan".
WHY: No step can complete after collection, and no history is invented (S27-Q10).
