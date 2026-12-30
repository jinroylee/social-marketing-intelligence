# Retain quantitative alert lineage without copied source claims

Status: accepted

A quantitative assessment pins its explicit frozen detection and baseline windows, its configured method and its historical outcome. (The baseline window is the earlier period that the assessment compares with the detection window.) The identities of the alert and of the local notification commit together with the assessment. The assessment keeps no separate caption, metric or numerical-comparison body. (A caption is the text that a creator publishes with a social post.)

Current counts and evidence reopen through the recent evidence owner. This owner holds its current-policy lock until the dependent local commit is complete. This is a tradeoff. The design gives up explanations that it caches independently, and in return it gets a single governed source lifecycle. Thus, a withdrawal can withhold the complete claim. No alert copies stay for the system to purge, and retries cannot reconstruct them.

A configured volume threshold on distinct native posts compares only samples that are complete, have equal duration and do not overlap. The samples must also have the same:

- topic or query
- source context
- cadence
- acquisition route and version
- record schema
- sampling method
- limits.

Repeated captures of a post count as one post. Missing or partial coverage, unavailable support and inadequate baselines produce retained limitations. The system does not infer zero activity from them. This signal is a sample threshold that an operator selects. It is not independent statistical significance, and it is not proof of market change (a real change in activity in the target market).

The separate provisional semantic method follows [ADR 0020](0020-bounded-semantic-positions-full-input-policy.md). Broader semantic methods stay future work. A bounded explanation from the existing KB belongs to the separate [context owner](0021-pinned-local-alert-context.md).

Notifications belong to the alert owner. They keep a source-free identity together with the alert. The browser composes them next to task completions through public readers. If the design models a detection as an acquisition task, it invents an execution and publication history, and it couples unrelated ownership. The assessment and the notification do not grant acquisition, scope expansion or campaign authority. (A campaign is a planned marketing project for a brand. See the [glossary](../../GLOSSARY.md).)

Amendment (engagement versions): the separate engagement owner (`smi_monitoring.engagement`) keeps the same source-free lineage. Its two method versions are `matched-age-engagement-v1` (measurement time `metric_measured_at`) and `matched-age-engagement-live-page-v1` (for a live sample, the receipt time `metrics_retrieved_at` as an upper bound, with the label `young_age`). An engagement assessment pins its method document, definition, input digest, outcome and limitations, and stores no metric value, text, author or native ID. A read calculates the median likes again from the current windows. Lost support or a changed input digest withholds the comparison and keeps the outcome. The engagement signal is a configured threshold in a sample, not population growth. The volume versions and their history are unchanged.

Amendment ([live windows](0031-live-window-receipt-time.md)): the separate method version `distinct-post-volume-live-page-v1` also accepts official recent-search pages that the shared `live_page_sample` rule classifies as complete or saturated samples. A complete sample gives an exact count. A saturated detection gives a lower-bound count that can support only a threshold crossing; a saturated baseline or a saturated non-crossing is not assessable with `collection_saturated`. Market coverage stays unknown. `distinct-post-volume-v1` and its history are unchanged.
