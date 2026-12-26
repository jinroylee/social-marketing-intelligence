# S24 plan notes (implementor)

Status: plan only. No product code, test or tool changed. Written at `e030a736` of this branch, with the installed code and control files read from coord `782dbb90`. The contract is `contracts/S24-contract.md`. It states the recommended option of each question below. No decision on S24 exists yet.

I read the code. I ran no test for this plan, and I made no model call. Each statement about installed behaviour comes from the named file.

## 1. What the spec asks

- Keep the installed controversy method, which has no baseline.
- Add a second semantic method that codes two comparable windows and compares them with integers.
- Pin inputs, vocabulary, spans, model, schema, prompt and thresholds. Check the output with an independent validator.
- One call at most, no reissue, full-input purge.
- Only a human operator starts it. No automatic model spend.
- Extend context, history and notifications through public results.

## 2. Facts that drive the design

- `SemanticAlerts` (`src/smi_monitoring/semantic/store.py`) already has the claim, the dispatch guard, the one call and the finalization. S24 follows the same steps and shares two rules with it: window eligibility and model readiness.
- The Responses port allows at most 10,000 output tokens, 1,000,000 request bytes and 30 seconds for each call (`src/smi_campaigns/responses/__init__.py`). 40 judgments with long quotes can pass a small route limit. The result is then `incomplete`, with a charge.
- The history owner already declares `coded_negative_share` with the unit `percent`. A percent point needs an integer numerator that is not above its denominator. This fixes the statistic: a share of negative posts.
- No installed code detects a language. The live X request asks only for `created_at` and `public_metrics` (`polling/route.py`), so no language field is stored.
- An X native ID grows with time. The model input therefore leaves it out, else the model can see which window is later. The observation IDs are random UUIDs.
- The monitoring context owner has a database CHECK with two alert kinds.
- The catalog texts of five shared semantic codes say "controversy". They must become general when a second method uses them.
- `docs/data-model.md` and `tests/test_graph_pages.py` pin 98 installed tables.

## 3. S19 to S23 interfaces that S24 uses

| Spec | Interface |
| --- | --- |
| S19 | `recent.live_page_sample`, `recent.sample.receipt_projection`, the method version rule (`_OMITTED`, `PRODUCT_METHOD_VERSION`), `collection_saturated`; test builders `save_live_window`, `posts_in`, `live_reply` in `tests/live_x_support.py` |
| S20 | `monitoring_reads`: `METHODS`, `M1_REASONS`, `m1_fault`, `SHAPES`, MR1, MR2, MR7, MR8, `receipt`, `RECEIPT_KEYS`, `result_statement`, `fields`, `text`, `count`, the frontier key `recent_x`, the owner request prefix `m1:<method>:`; `app.MONITORING_ADDRESS`, `views.monitoring_shell`; `RecentSnapshot` (`window`, `window_facts`, `policy`, `allows`, `validity`), `window_readable`, `recorded_window`, `StateUnreadable`; client `monitoring.mjs`, `monitoring-form.mjs`, `monitoring-display.mjs`; catalog keys `monitoring.outcome.*`, `.limitation.*`, `.methodName.*`, `.methodVersion.*`, `.schemaVersion.*`, `.reason.*`, `.storedReason.*`, `.status.*`, `.statement.*`, `.title.*`, `.assessments.*`, `.assessment.*`; the inspector selection kinds `monitoring_window` and `monitoring_alert` |
| S21 | `MonitoringHistory.register`, `valid_point`, `POINT_REASONS`, `COMPARISON_STATES`; MR10; `monitoring-history-view.mjs` (`ASSESSED`), `monitoring-history-display.mjs`; catalog keys `monitoring.historyMetric.*`, `.historyDefinition.*`, `.historyVersion.*`, `.historyUnit.*` |
| S22 | `AlertInvestigations` (`alert`, `save`, `page`, `record`, `migrate`), `window_damaged`, `explanation_state`; `investigation_reads.METHODS`, `M2_REASONS`, IR1, IR2, IC1; `investigation.mjs` (`ALERT_KINDS`, `ALERT_PATHS`), `investigation-form.mjs` (`ALERT_KEY`, `alertTarget`), `investigation-display.mjs`; catalog keys `investigation.*` |
| S23 | the public comparability function of `alerts/store.py`; the table-driven method branches of `monitoring_reads.py` and the client; MR1 method entry form; the inbox label rule; the order of the inbox entries; the number form |
| S09, S02 | `COMPONENTS` (read only), `[monitoring]` in `settings.py`, `composition.py` |
| Shared ports | `execute_request`, `generated_document`, `ResponsesRoute`, `ResponsesTransport`; `UsageAccounting`, `cost_codes.METER_FAILURE_REASONS` |

Fakes: `Model` and `semantic(...)` in `tests/test_semantic_alerts.py`, the `semantic(...)` factory of `tests/test_s19_live_semantic.py`, and `FixtureResponsesTransport` in `smi_review.configuration.simulation`. The last one raises `fixture_schema_unavailable` for a semantic schema. The contract keeps that, so the simulated local mode offers no shift assessment (`model_ready` is false).

## 4. Routes and screen

- New API route: MC8. New method value in MR7, MR8, IR1 and IC1.
- New shell addresses: two in M1, one in M2.
- New screen parts: a form in the topic view, a list, a detail view, an alert view and one chart series.
- S24 retires no page, route or form. No parity rows apply. The recording step of AC17 proves that the installed answers stay equal.

## 5. Files that S23 and S24 both change

S23 is a contract only at coord `782dbb90`; its code is not installed. S24 must start after S23 is merged, not beside it.

| File | S23 | S24 |
| --- | --- | --- |
| `src/smi_monitoring/alerts/store.py` | makes the comparability function public | calls it, no edit |
| `src/smi_monitoring/store.py` | one `migrate` line | one `migrate` line |
| `src/smi_review/monitoring_reads.py` | third method, MC7, reason 54 | fourth method, MC8, reason 55 |
| `src/smi_review/app.py`, `inbox_views.py` | addresses, inbox, registration | the same places |
| `configuration/settings.py`, `composition.py` | `[monitoring.engagement]`, runtime check | `[monitoring.semantic_shift]`, no runtime check |
| `src/smi_runtime/*` | new component | no edit; one test proves zero model calls |
| `monitoring.mjs`, `monitoring-form.mjs`, `monitoring-display.mjs`, `monitoring-history-*.mjs`, `catalogs.mjs` | third method | fourth method |
| `tests/client/monitoring-form-check.mjs`, `monitoring-form.test.mjs`, `monitoring-values.mjs`, `tests/s20_support.py` | E-M1 to E-M5, recordings | S-M1 to S-M5, recordings again |
| Docs, ERD, AGENTS.md of `smi_monitoring`, `history`, `smi_review`, client | engagement text | shift text |
| Semantic owner, context owner, M2 files | no edit | S24 only |

**Three existing-test pins that I did not find in the S23 table.** They matter to S23 first, so the coordinator can pass them to the other writer:

1. `tests/test_graph_pages.py:1836` pins 98 installed tables, and `docs/data-model.md:27` states it. S23 adds three tables.
2. `tests/test_s20_monitoring_limits.py:203` pins 22 `/monitoring/` routes. The S23 table lists only the same count in `tests/test_s21_history_routes.py:21`.
3. `tests/test_s20_docs.py:317-323` compares the installed `monitoring_*` tables with a closed set and with `TABLES` of `tests/s20_support.py`. New monitoring tables reach it if the test schema holds them. I did not run it.

## 6. Questions

Each question has options and a recommendation. No option gives a default threshold.

### S24-Q0 — Edits of existing tests
May S24 edit the 13 entries T1 to T13 and the seven AGENTS.md pairs as the contract lists them?
- A. Yes, with approval of each edit at sign-off. No assertion becomes weaker.
- B. No. Then the counts and closed sets of the installed tests fail.

Recommendation: A.

### S24-Q1 — Coding vocabulary
- A. Five codes for the attitude to the topic: `negative`, `positive`, `neutral`, `ambiguous`, `unresolved`.
- B. Three codes: `negative`, `other`, `unresolved`. It is simpler, but the marketer cannot see mixed cases.
- C. The installed quality positions. It needs no new vocabulary, but it measures product quality and not sentiment.

Recommendation: A. The spec asks M1 to show ambiguous and unresolved cases, and the declared series needs a negative code.

### S24-Q2 — Denominator of the share
- A. Resolved posts only, with a configured maximum of unresolved posts.
- B. All coded posts. An unclear text then lowers the share, and a change of clarity looks like a change of attitude.

Recommendation: A. The screen shows both counts.

### S24-Q3 — Change rule and direction
- A. Both directions, with one configured minimum in percentage points.
- B. Only an increase of the negative share gives an alert.

Recommendation: A. The requirement says "sentiment shift". The alert states the direction. Option B gives fewer alerts, and it hides a recovery.

### S24-Q4 — One call or two
- A. One call codes both windows. The model does not see which post belongs to which window.
- B. One call for each window, with the baseline coding reused in later pairs. It costs less over time. It needs a rule for a half-finished pair and for two charges, and the two windows can get different treatment.

Recommendation: A. One claim, one charge and one validation make S24-A03 simple. The cost is that a window in two pairs is coded two times.

### S24-Q5 — Prompt and output schema
- A. Each judgment has the offsets and the exact quote. The validator compares them. The quote is not stored.
- B. Offsets only, as the installed method. A wrong offset inside the text then passes.

Recommendation: A. Only A can reject an inaccurate span (S24-A02). A model often counts offsets wrong, so more outputs will be refused after a charge. How often is not known before a real call.

### S24-Q6 — Language mix
- A. The model gives a language for each capture from a closed set. The mix of the two windows is compared with a configured maximum difference.
- B. A deterministic script profile (Hangul, kana, Han, Latin). It costs nothing and refuses before the charge, but it does not identify a language. The monitoring guidance already refuses that inference.
- C. Ask X for its language field. It changes the live request, the record schema and stored windows of S19. Older windows would have no value.

Recommendation: A. Its weak point is that a mismatch is found only after the charge, and the label is as provisional as the codes.

### S24-Q7 — Independent validator
- A. A separate deterministic function with its own version. The owner has no way to run without it. "Validator absent" is therefore not a state; an exception of it is a refused output.
- B. A second model call as a judge. It doubles the cost, and it is still no proof of meaning.
- C. An injected validator with a "not configured" refusal. It adds a state that no real setup needs.

Recommendation: A. A human evaluation stays the only check of meaning.

### S24-Q8 — Saturated windows
- A. A saturated detection window is not assessable, as a saturated baseline is.
- B. A saturated detection window can give an alert with a lower-bound label, as the controversy method does.

Recommendation: A. A share of the newest page is not a lower bound of the share of the window. S23-Q5 decided the same for a median.

### S24-Q9 — No baseline
- A. The call runs, and the result is a snapshot: codes and counts with no change.
- B. No call. The result says only that the baseline is missing.

Recommendation: A. The spec says "No baseline yields snapshot only", and the first history point needs it. The form says that a snapshot costs one call. An incomparable baseline makes no call.

### S24-Q10 — Runtime component
- A. No component. A test proves that the runtime makes no semantic call.
- B. A registered component that always refuses.

Recommendation: A. The spec says that the pilot runtime starts no semantic assessment. The closed list then needs no extension, and this sentence of the spec has nothing to change.

### S24-Q11 — Investigation of a shift alert (M2)
- A. Add the kind `semantic_shift` to the context owner, IR1, IR2, IC1 and the alert view. It changes one CHECK and the M2 client.
- B. Keep M2 at two methods and link the notification to the M1 detail view, as S23-Q8 did. It is smaller by about 200 lines (a guess). The spec sentence "Extend context" is then not met.

Recommendation: A, because the S24 spec names the context extension.

### S24-Q12 — Error codes
- A. Reuse the installed semantic codes, make their texts general, and add only `semantic_shift_definition_unconfigured`.
- B. Add five new codes for this method. The texts are more exact, and `M1_REASONS` and `M2_REASONS` grow.

Recommendation: A, as S23-Q10.

### S24-Q13 — A pair that was blocked by the budget
- A. The saved claim stays, and a new request returns it. The same pair can run again only after a change of the definition or the model configuration. This is the installed rule.
- B. A claim that is `blocked` before any dispatch can be tried again with a new request.

Recommendation: A for this ticket, because it is one rule for both semantic methods. It has a real cost for the marketer: a pair that was refused once for its budget cannot be assessed after the budget is raised. If this is not acceptable, B needs a rule for a second operation of one assessment.

### S24-Q14 — Which assessments make the history point
- A. Only assessments with the window as detection window.
- B. Also assessments with the window as baseline. The chart fills faster, and one window can then get two different codings.

Recommendation: A.

### S24-Q15 — ADR and evaluation cases
- A. One new additive ADR, and the case design as a section of `docs/evaluation.md`. The named evaluation runs later (S32, S35).
- B. An amendment of ADR 0020, and no case design in this ticket.

Recommendation: A. The joint blind call and the model-coded language are trade-offs that a later reader will question. The spec names the case design as a decision to chart.

## 7. Behaviour when a dependency is absent

| Absent | Result |
| --- | --- |
| Definition | MC8 503 `semantic_shift_definition_unconfigured`; the form shows the configuration text; the series is `method_not_installed` |
| Model route, credential or enabled transport | refusal before the claim, no row; the action is not offered |
| Cost scope or allowance | the claim is saved as `blocked` with the cost code; no call, no liability |
| Usage in the answer | `meter_failure`; the liability stays; no result |
| Validator | not possible (S24-Q7); an exception gives `invalid`, and the usage is kept |

## 8. Known limits of the design

- At most 20 captures for each window. A share of a few posts moves in large steps: one post of eight is 12.5 points. The contract gives no significance test.
- A live page holds at most ten posts, so a live pair compares at most ten with ten.
- An operator who sets `minimum_resolved_posts` to 1 can get an alert from one post. The screen shows the denominators, but nothing blocks it.
- The model can guess the window from the text itself, for example from a date in a post. Leaving out the role and the times does not prevent that.
- After a purge the stored outcome stays, as in the installed method. It is source-free, and the screen shows it with the withheld state.

## 9. Lessons applied

IMPLEM-010 (all arguments and the owner lock before a write), -011 and -017 (one oracle and one mutation for each rule; lease and focus rows), -014 (search each changed number and phrase), -015 (each untrusted boundary with literals), -016 (rows for each version), -019 (the saved request before each check of the current state), -020 (rows above each cap, the worst reply size), -021 (shared eligibility, readiness and comparability; no copy), -022 (literal expected values, recorded stubs, exact lengths), -023 (one computation for MR8 and MR10).

## 10. Build order

1. The recording step of AC17, then the two shared functions of the controversy owner with its tests unchanged.
2. `method.py` and `validator.py` with pure tests (E3 to E13, E26 to E35).
3. The store with the claim, the call and the finalization (E14 to E25, E36 to E66).
4. Settings, composition, M1 reads and MC8.
5. History registration and the inbox.
6. The context owner and M2.
7. Client: reducers with their checkers first, then the views and the texts.
8. Documents and AGENTS.md, then the counts by `git grep`.
