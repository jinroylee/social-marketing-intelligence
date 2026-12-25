DONE
S23-plan (contract and plan notes; harness v2 steps 2-4)

Writer: implementor2, worktree /Users/makinarocks/smi-b, branch integration/pilot-roadmap-b. No merge, fast-forward or rebase onto coord (S22-D5). Nothing pushed. No product code, test or tools/ change.
Head: adfe438e5b64cc494c400c628e4681405042f92f (git status clean). Commit adfe438e "chore(scratch): S23 contract and plan notes".
Outcome: succeeded.

Files:
- .scratch/pilot-roadmap/contracts/S23-contract.md (neutral contract)
- .scratch/pilot-roadmap/implementor/S23-plan-notes.md (reasons, the S19/S20/S21/S22 interfaces that S23 uses, the existing-test pins, questions)

Counts: 16 ACs, 116 edge-case rows (C2, C3, C4, C5, C6, C8; C1 and C7 not applicable with reasons), 13 questions (S23-Q1 to S23-Q12 plus S23-Q3b).
Lane: full (migration of 3 new tables, public /api/v1 change, protected AGENTS.md files, runtime component list). Expected product diff about 1,500 to 2,200 lines.

Routes and screen: S23 adds routes and screen changes:
- new command MC7 POST /api/v1/monitoring/assessments/engagement;
- MR7 and MR8 accept method `engagement`;
- MR1 key `methods.engagement` (readiness state and reason);
- the MR10 series `matched_age_likes` becomes available;
- new shell addresses /monitoring/engagement-assessments and /monitoring/engagement-assessments/{id}.
S23 retires no page, route or form, so no parity rows apply (AC15).
Client: no new reducer; one new action `assessEngagement` in the installed M1 command reducer, with the checker extension of AC12.
When the configured capability is absent (contract AC3, AC5):
- V1 (the rejected-decision configuration) gives `measurement_time_unknown` for live captures, which have a null metric_measured_at;
- a route whose S11 metrics lack likes gives `metric_capability_absent`;
- an absent [monitoring.engagement] table gives MR1 state `unconfigured`, MC7 409 `engagement_definition_unconfigured` and history `method_not_installed`.

Existing tests that S23 changes (plan notes §6, 16 items; each needs a contract-table entry before an edit):
- the M1 route list (15→16) and M1_REASONS (53→54) in test_s20_monitoring_routes, test_s20_client_display, test_s20_docs, test_s21_docs and test_s21_history_read;
- the 22 monitoring patterns (→23) in test_s21_history_routes;
- the history versions (2→3) and the recorded MR10 answers in test_s21_client_display, monitoring-history-values.mjs with test_s21_client_values, and monitoring-history.test.mjs;
- the runtime COMPONENTS pins in test_runtime_health, test_runtime_config, runtime_support and test_runtime_tick.

Questions for the Answerer (each has options and a recommendation in the plan notes §7; the contract uses the recommended option and marks each dependent row "(Qn)"):
- S23-Q1 statistic and decision: median + configured increase and ratio (rec.) / mean / share above a value.
- S23-Q2 metric set: like_count only (rec.) / like, repost, reply.
- S23-Q3 age comparability: per-post age band (rec.) / per-window median age.
- S23-Q3b tolerance bound: assessment check against topic cadence + configured indexing delay (rec.) / configuration bounds only.
- S23-Q4 significance: configured threshold signal, no test (rec.) / permutation test.
- S23-Q5 saturated window under live-page: not assessable `collection_saturated` (rec.) / volume rule.
- S23-Q6 missing values: `exclude` or `withhold`, required key (rec.) / withhold only.
- S23-Q7 absent measurement time: V1 needs metric_measured_at, null gives measurement_time_unknown (rec.) / exclude and count.
- S23-Q8 alert link and M2: link to the M1 engagement detail; M2 stays at two methods (rec.) / new M2 alert view with investigations.
- S23-Q9 definition source: constructor configuration [monitoring.engagement] (rec.) / call argument.
- S23-Q10 refusal reasons: reuse 4 generic codes + `engagement_definition_unconfigured`, 54 reasons (rec.) / 5 new codes, 58.
- S23-Q11 runtime order: after the volume step with the previous window (rec.) / own schedule.
- S23-Q12 history point that fails the sample rule: null with `assessment_not_usable` (rec.) / new point reasons.
