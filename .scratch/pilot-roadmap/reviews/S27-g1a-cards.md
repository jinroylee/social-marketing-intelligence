# S27 gap cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S27: "Plan finite field-capability acquisition steps and stop honestly". Decided already (do not reopen): S27-Q1 to S27-Q16 of reviews/S27-constraints.md (three task tables; `plan` replaces `supplementation`; installed operator points; eighth stop class `source_failed`; fill only for stale captures; exact avoidance identity; no expansion; Python `check_steps`; OSError at detail save gives `partial_update`; no backfill; maintenance fourth stage; and so on). Answer each card with the letter and one line of reason; say if you want another option.

## S27-G1 — Where does the AC16 refusal sit, and what is its order against the retry-not-due gate and the day cap?
Options: (a) a new method `check_checkpoint(checkpoint)` of `TikTokKeywordCollector`. `_ControlledCollector.collect` calls it right after `require_available`, before the cap read; `collect` calls it too. (b) The same check inside `require_available`. (c) Keep it in `collect` (after the admission) and accept a second dispatched operation.
Recommendation: (a), with the refusal before the `not_before` check. A checkpoint with this shape cannot become valid by waiting. Option (c) breaks E138 ("cost operations 1") and the rule of the spec.

## S27-G2 — How does the detail save failure differ from the broad save failure?
Options: (a) the worker catches the `OSError` from `runner.resume` when the plan detail step is `returned` and no profile observation is saved, writes `evidence_not_saved`, finishes the run, and goes on to the publication; every other `OSError` is re-raised after the AC15 frontier. (b) The runner gets a callback from the adapter ID of the draft. (c) The detail save does not use the runner (the plan saves its own evidence).
Recommendation: (a). It keeps AC15 as written and uses the state that the plan already holds. State how the run is finished (`advance` with `complete=True`, then `finish`) and how the report is built (`runner.inspect`).

## S27-G3 — What do the steps of a task show when the task ends by an exception?
Options: (a) `_finish` for a failure also stops each non-terminal step in the same transaction: broad `broad_source_failure`, detail `primary_source_failure` (class `source_failed`). (b) A new reason such as `run_failed`. (c) Leave the steps and let the read show them as they are.
Recommendation: (a). It adds no code to the sets of E23, E108. The task failure code keeps the real cause. Word the EN and KO text of `broad_source_failure` so that it does not claim that the source failed ("The broad step did not finish").

## S27-G6 — Which reason does the broad step store for each report issue?
Options: (a) the first limit code; else `processing_not_permitted` when that issue exists; else `broad_source_failure`. (b) As AC3 says: the limit code or `broad_source_failure` only; remove `processing_not_permitted` from the class table (it stays a projected code).
Recommendation: (a). The table already has the entry and the class `policy_denied` is more exact. Add a row for each issue code and for two issues in one report.

## S27-G7 — What is the detail reason when the broad reply has a record but no support member (outside the window, skipped by the cap, ineligible)?
Options: (a) `approved_profile_not_discovered` whenever the run has no support member and no member is unavailable (as E37); `source_support_unavailable` only when a member exists and is denied. (b) Keep the installed result (`source_support_unavailable`) for every case except the empty reply.
Recommendation: (a). The two reasons then mean what the EN texts say.

## S27-G9 — What happens when a write repeats a key with other content, or asks for a move that is not legal?
Options: (a) The first writer wins in both tables: the decision insert is `ON CONFLICT DO NOTHING`; the step row changes only when that insert wrote a row; a move not in the table (`planned`→`selected`/`stopped`; `selected`→`returned`/`completed`/`stopped`; `returned`→`completed`/`stopped`) writes nothing and is not an error. (b) A conflict raises `acquisition_plan_conflict`.
Recommendation: (a). It is the S27-Q1 rule ("a replay writes nothing"). Add the table of moves and one row for each illegal pair.

## S27-G11 — Values at early states.
Recommended: skip plus no target gives `broad_step_not_executed` (the broad step is the earlier cause). `marginal` is null until the information-value check runs, and 0 when the step stops at `field_already_supported` or `unchanged_evidence` (E21). `bounds` at `planned` holds the task limits with `basis: "task_limit"`, then the remaining limits at `selected`. `support` is `{basis, matched, collected}`; `support_count` and `available_count` use `collected`, else `matched`, else `basis`. If the owner wants other values, change E21 and E3.

## S27-G15 — How does an in-progress legacy task import?
Options: (a) With a legacy document: broad `completed` (`broad_sample_collected`, two decision rows `selected` and `completed`, `recorded_at` = import time); detail takes the saved state, reason, `decided_at` as `recorded_at`; `estimate` from `policy` and `checks` with `marginal` = `expected` for `selected` and `returned`, null otherwise; `bounds` and `avoidance` null; `source_outcome` copied; a damaged document gives detail `stopped` with `source_support_unavailable` (E101). Without a document, and with `publication_support` set, the task is past collection: see (b). (b) Import nothing for a task past collection; its plan reads `legacy` or `not_recorded`.
Recommendation: (a) for the document case, and (b) for a task that already passed collection (no step can complete there). Then AC10 says: "a task whose attempt has `publication_support` gets no plan".
