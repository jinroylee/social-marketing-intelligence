# Independent monitoring

[`smi_monitoring`](../src/smi_monitoring/__init__.py) owns the human investigation scopes and the versioned, rule-based insight revisions. An insight is a finding that answers a monitoring investigation (see [Market insight](../GLOSSARY.md)). The module uses the public knowledge and evidence interfaces. It has no campaign dependency and no action that creates a campaign. A campaign is an internal planning record that a marketer (the end user who plans marketing work) creates to plan work with creators. A creator is a person, group or organization that makes social media content.

Snapshot investigations and [bounded offline recent-X evidence](#bounded-offline-recent-x-evidence) are two separate implemented paths. One [configured quantitative volume assessment](#configured-quantitative-volume-assessments) now keeps supported alerts and local notifications. One [bounded provisional quality-controversy method](#bounded-provisional-quality-controversy-assessments) also keeps semantic alerts. One [matched-age native engagement method](#matched-age-native-engagement) (S23) compares the median likes of two samples at one post age and keeps engagement alerts. A quality controversy is a disagreement in public posts about the quality of a product. A [bounded existing-KB investigation](#existing-kb-alert-investigations) is installed for the volume and the controversy alert methods. The engagement method has no investigation. One [provisional semantic shift method](#provisional-semantic-shift-with-a-baseline) (S24) codes the posts of a detection window and of a comparable baseline window, compares their coded negative shares and keeps semantic shift alerts. The existing-KB investigation is also installed for the semantic shift method.

The [target anomaly flow](functional-requirements.md#c--lightweight-x-monitoring-and-anomaly-detection) also contains broader semantic and controversy analysis. An anomaly is an unusual change in market activity. A semantic shift is a change over time in the meaning or the sentiment (the positive or negative attitude) of posts about a topic. The installed semantic shift method (S24) gives a provisional coded negative share of two windows, not verified public opinion. Broader semantic and controversy analysis remain future work. Snapshot preparation is independent of these paths.

## Scope and preparation

`InvestigationScope` requires a catalog, a question, an intended market context, the platforms and at least one Brand, Product or topic reference. A Brand is the commercial name under which products are sold, and a Product is an item or product family of a brand. The market context records the market that the human intends to study. It does not describe audience geography, that is, the measured location of the people who see the posts. Publication bounds use timezone-aware timestamps. See the [example scope](../examples/monitoring/hero-cushion-scope.json).

`MonitoringStore.start(scope, human_actor, request_id=...)` creates the first scope. `revise_scope(..., expected_version=..., request_id=...)` appends a successor. `prepare_insight(investigation_id, scope_id, knowledge_run_id, actor, expected_version=..., request_id=...)` pins these values:

- the current scope
- the exact knowledge run and catalog
- the dataset ID and digest
- the actual observations
- the method and version
- the actor and the time.

A human context or an automation context can prepare answers. Scope writes require a trusted human.

The method is `rule_based`, `caption-snapshot-summary-v1`. It filters the processable, retainable and current observations by platform and by publication time. A post matches if it matches any one of the selected references. For the matched posts, the method summarizes the requested mentions and topics, and the literal PR and Qoo10 markers. A PR marker is a literal caption label that discloses a sponsored post (a post that a brand paid for or supported). Qoo10 is an online shopping marketplace. The method keeps the exact interpretation, assertion and span dependencies.

Counts use distinct content identities and exact namespace/native account keys. Repeated captures are not extra posts. A PR marker is not a paid contract. Qoo10 wording is not a conversion (a purchase or other target action by a customer). A mention of a product family is not a mention of an exact variant. Findings remain provisional and apply only to the sample, with no inference about stance (the position of the author), efficacy (if the product works), audience or sales.

Caption language is an explicit optional constraint. The current method identifies only the script. Thus, if a request requires a language, the method returns `language_constraint="not_assessable"` and no asserted language-filtered subset. Leave the constraint empty for literal-scope retrieval without a language claim. An empty window/reference result means “no matching observations in this dataset,” and not market absence (that no such posts exist in the market).

## Revisions and policy

An investigation lock serializes the separate scope and insight heads. Expected versions reject competing edits. Identical request retries return the original record. Changed inputs or actors under the same ID cause a conflict.

A fresh answer uses a new request. Earlier answers stay tied to their original scope. `list_investigations`, `read_investigation` and `read_insight` reopen the history after restarts.

Coverage records the original requested coverage, the scanned and matched observation IDs, the language status and `baseline=null`. `trend_status="not_assessable"` prevents snapshot findings from becoming growth or change alerts. Snapshot preparation does not run the separate recent-window volume method. No recurring scheduler is implemented.

At commit time, source and derivation locks recheck the finding dependencies and the surviving knowledge support. A withdrawal or correction causes `insight_support_changed`, and the operation rolls back. Reads hide denied finding statements, counts and excerpts. Superseded support requires review. Retention withdrawal, expiry or revocation purges the finding bodies, but keeps the permitted IDs, the original membership and the attribution. Permission recovery or identical retries cannot reconstruct the bodies.

Redaction is conservative for each finding. If one dependency is withdrawn, the read withholds the aggregate of that finding, and it does not silently recompute history. While a finding is unavailable, the read also withholds the matching membership and counts (`actual_observation_ids=null`). Thus coverage cannot reproduce a hidden aggregate. The original stored audit membership stays pinned.

A successor can summarize evidence that is still permitted. Reconciliation is synchronous. This module does not claim background deletion or universal file cleanup.

## Browser workflow

`/investigations` is reachable independently in the [local review application](local-review.md). On this page, the user can:

- create or revise a scope
- choose a dataset
- prepare an insight
- expand findings to see the original captions, highlighted support, source and date lineage, capture age and limits.

The application keeps the scope and answer history. Preparation makes no source, provider or model call. Translations and language adjudication remain pending until a person supplies them.

## Bounded offline recent X evidence

[`smi_monitoring.recent`](../src/smi_monitoring/recent/__init__.py) owns `RecentMonitoring` and `OfflineXRoute`. Its `migrate()` installs independent tables. The `MonitoringStore.migrate()` method that already exists also installs this additive schema. Investigation IDs, frozen source membership, snapshot answers and form protections that already exist keep their original meaning. Recent collection requires no catalog, no canonical ingestion, no campaign and no knowledge publication for each post.

Construct the store with these arguments:

- a trusted local `OfflineXRoute(path)`
- an explicit `operators=frozenset({...})`
- optionally, a trusted UTC clock.

The store makes no source, provider or model calls. The route supplies synthetic test evidence. It does not establish live X readiness or validate human usefulness. This offline path has no automatic invocation: an operator explicitly invokes each poll. The continuous runtime never calls the offline poll. A section below describes the separately activated bounded periodic route.

### Topic and policy operations

`set_policy(document, human_operator, expected_version=...)` creates or updates the current source permission. The exact fields are `context_id`, boolean `can_process`, `can_display`, `can_retain`, `revoked`, and nullable timezone-aware `expires_at`. New policies use version 0. Changes require the exact current version. The operator configures policies separately from topic edits. A saved topic grants no permission.

`configure(topic_key, settings, human_operator, expected_version=..., request_id=...)` saves immutable topic revisions. New topics use version 0. Keys are 1–80 lowercase letters, digits, underscores or hyphens. Queries are 1–200 characters of literal case-insensitive text. The exact settings are:

| Setting | Contract |
| --- | --- |
| `query` | A literal match on the post text; no inferred topic, language or sentiment |
| `cadence_minutes` | Integer 1–1,440; explicit poll boundaries, aligned to the UTC epoch |
| `window_minutes` | Integer 1–10,080; the publication start is inclusive and the end is exclusive |
| `max_records` | Integer 1–100; the unique source captures that one window admits |
| `retention_hours` | Integer 1–720; the maximum local lifetime of a copied body |
| `source_policy_id` | A current source permission context that already exists |

Identical configuration requests reopen their saved revision, also after edits. A changed actor or input causes a conflict, and stale expected versions fail. Topics are separate from scheduled KB keywords, also when their query text overlaps. Each workspace keeps at most:

- 50 topics
- 100 revisions for each topic
- 50 source policy contexts
- 20,000 native withdrawal identities.

These finite audit caps reject more additions. The implementation does not silently delete history or recycle identities.

### Poll identity, source times and coverage

`poll(topic_key, window_end, human_operator)` takes an explicit timezone-aware end. A new window must obey these rules:

- It is within the preceding seven days.
- It is not later than the trusted clock.
- It is aligned to the configured cadence from the UTC epoch.

The window starts `window_minutes` before the end. A topic plus a normalized end is one logical poll across configuration changes, restarts and concurrent retries. Thus a window that already exists reopens before the poll reads the new configuration or fixture. A new end uses the immutable topic revision that is current at that time. Collection and retries both require the current trusted operator role. If the validation of input, source time, file or identity fails, the poll commits no window.

The route reads exactly one regular local JSON file. The file has at most 262,144 bytes and 200 input records. The route makes one bounded file-read request and has no network access. The top-level fields are `coverage` (`complete`, `partial` or `missing`) and `records`, and `missing` requires an empty list. Each record has exactly these fields:

- `capture_id`
- a digit-string X `native_id` (1–24 digits)
- nullable `text` (at most 4,096 characters)
- nullable, timezone-aware `published_at`, `captured_at` and `metric_measured_at`
- a `metrics` object.

Native source references are canonical `https://x.com/i/status/ID` pointers. They do not verify availability. Example: [recent X fixture](../examples/monitoring/recent-x.json).

Capture, publication, metric measurement and local import times remain distinct. The [engagement method](#matched-age-native-engagement) uses `metric_measured_at` as the measurement time of a capture. Under `matched-age-engagement-live-page-v1`, it uses the `metrics_retrieved_at` of a live window as an upper bound of the measurement time. A known capture time or measurement time cannot be in the future. The publication cannot be after its capture, and the measurement cannot be after a known capture. If the publication time or the text is unknown, the window and query eligibility is unassessable, and the route excludes that row. If the capture time is unknown, the route keeps the row visibly, without a freshness claim. Missing measurements and counts remain unknown, never zero.

The original source capture identity is the native post plus the original capture time. This identity is independent of mutable text and of fixture `capture_id` labels. If the capture time is unknown, the available original publication and measurement times form a conservative identity, and this identity establishes no refresh. Changed values within that identity fail. Source captures that are genuinely later remain separate observations.

Reuse keeps the first import and acquisition metadata, the body tombstone and the retention deadline. A later import cannot manufacture source freshness.

Selection removes duplicate source captures first. Then it applies a stable native/capture order and the configured record cap. Windows keep these values:

- the original configuration and the human query
- the requested bounds
- the scanned, selected, unassessable, duplicate and withdrawn counts
- the truncation and the field completeness
- the declared fixture coverage.

Unknown eligibility, an unknown capture time, withdrawn input or truncation makes an otherwise complete sample partial.

`complete` means only that the scan of the supplied local fixture completed. Market coverage (the part of all relevant market activity that the sample contains) stays `unknown`, and `baseline=null`. Empty results establish no market absence and no quantitative or semantic change. Acquisition keeps these values:

- the route and version, and the synthetic classification
- the exact file SHA-256, bytes and request count
- the original policy version
- the sampling method `literal-query-capture-order-v1`
- the record schema `offline-x-record-v1`
- the hard file record and byte limits.

Acquisition creates no task receipt and no billing claim.

Metrics have X-specific meanings:

- `like_count` is public likes.
- `repost_count` is public reposts.
- `reply_count` is public replies.
- `view_count` is reported views at `metric_measured_at`.

They are nonnegative integers up to 10^15. They are not unique audience (the number of distinct people who saw a post), sentiment, sales or engagement that is comparable across sources. Engagement is the set of user interactions with a post, for example likes, reposts and replies. The recent module and the [engagement method](#matched-age-native-engagement) synthesize no combined engagement metric, and the engagement method reads only `like_count`.

### Reopen and lifecycle

These operations reopen workspace-scoped data after a restart, without the fixture route: `list_topics(actor)`, `read_topic(key, actor)`, `read_window(id, actor)`, `timeline(key, actor, limit=50, offset=0)` and `read_observation(id, actor)`. Window reads pin the original membership and return at most 100 observations. The topic view shows the latest 100 windows and all bounded topic revisions. Older windows reopen by ID.

Window reads (`read_window` and `read_window_in_transaction`) also return three receipt projections. They come from the stored acquisition receipt, and a read writes nothing to make them. `null` means that the value is not recorded. Offline and fixture windows return `null` for all three. When Python cannot hold a stored value of a window or a capture, these reads, `read_observation` and `timeline` return its text: the digits of an integer of more than 4,300 digits, or the stored text of a time such as `infinity`.

- `collection_saturated` is the stored `pagination_remaining` value of a live window. `true` means that the provider had more results than the one collected page. This is a saturated window. A value that is not a JSON boolean gives `null`.
- `metrics_retrieved_at` is the stored receipt time of a live window, in UTC. It is an upper bound only: the capture time and the metric measurement time at the provider are not later than this time. Otherwise these times stay unknown. It is not a capture time, a measurement time or a source timestamp, and it is not proof of freshness. Only the [engagement method](#matched-age-native-engagement) uses it, as an upper bound of the measurement time, and it then labels the result `young_age`.
- `retrieval_bound_seconds` is the stored duration of the one request, from 0 to 20 seconds. It is not a lower bound on the capture time or on the measurement time.

A live window without a stored receipt time (a legacy window) keeps `metrics_retrieved_at: null`. The module never uses the import time or another time in its place. The observation capture and measurement times, the stored coverage and the stored acquisition stay unchanged. There is no new column and no backfill.

`live_page_sample(window)` in `smi_monitoring.recent` is the one live-page sample rule. It classifies a read window as `complete_sample`, `saturated_sample`, `incomplete` or `not_live`. Only the stored coverage and acquisition decide the class. A later withdrawal, expiry or permission change does not change it. An offline window is `not_live`. A live window is a sample only when all these conditions are true:

- The acquisition version is `x-recent-search-v1`, and the acquisition is not synthetic.
- The declared coverage and the collection status are both `partial`.
- The three receipt projections are recorded.
- No returned record was withdrawn before the save, unassessable, withheld by the provider or cut by the record limit. Thus `withdrawn_records` and `unassessable_records` are 0, `record_limit_reached` is false, and `returned_records` equals `scanned_records`.

If a condition is false, the live window is `incomplete`. A sample with `collection_saturated: true` is `saturated_sample`. Other samples are `complete_sample`. A returned record outside the publication window or without the literal query is not a member, and it does not change the class.

Timeline pages contain 1–100 distinct captures. The order is by original capture (unknown last), then by stable observation ID. The offset is bounded by 20,000, and `has_more` is explicit. A topic keeps at most 1,000 windows, and the workspace keeps at most 20,000 observations, including tombstones. At those finite caps, more new windows or captures fail atomically. Repeated window membership is not a new source post or refresh.

The store checks the current process, display and retention policy under the same workspace lock that collection and policy writes use. Process reads and display reads use their corresponding permission independently. Neither bypasses retention. Retained bodies contain only text and original metric values. Synchronous reconciliation permanently removes those bodies after one of these events:

- source retention denial
- revocation
- policy expiry
- local expiry.

Reconciliation keeps the source-free lineage, times and missingness, and the original collection coverage. Permission recovery, retries or renamed fixture labels cannot restore the bodies. Reads never substitute later evidence into a historical window.

The local body deadline is the configured retention duration after the earlier of the original known capture and the first import. If the capture time is unknown, the first import bounds only local storage and grants no recency claim. Reuse can shorten this deadline, but never extend it. `withdraw(native_id, human_operator)` permanently removes all current copied bodies for that native post and excludes future captures. It keeps an attributable native tombstone.

Policy mutations, new polls and policy-aware reads reconcile synchronously. This module does not claim background deletion or universal file cleanup. The local fixture that the caller supplies remains an external input file, not a retained product copy.

The [M1 screen](local-review.md#monitoring-workspace-and-the-m1-screen) shows topic, window and capture views. It reads them through `snapshot(connection)`, one policy-aware view of the recent owner under its workspace lock and one clock value. Policy writes and withdrawal remain trusted Python operations. `purpose="display"` is the default on window, timeline and detail reads. Trusted process reads explicitly select `purpose="process"`. The browser escapes source text and applies the policy again on each request.

## Configured quantitative volume assessments

[`smi_monitoring.alerts`](../src/smi_monitoring/alerts/__init__.py) owns `QuantitativeAlerts(recent, threshold=VolumeThreshold(...), clock=...)`. Volume is the number of posts about a topic in a time window. Its `migrate()` installs the recent schema and the alert schema additively, and `MonitoringStore.migrate()` also installs them. Detection needs only bounded recent evidence. It is independent of catalogs, canonical entities, KB publications, campaigns, models and acquisition tasks. The trusted clock records the assessment time, independently of the original source and window times.

`VolumeThreshold` requires the explicit integers `minimum_baseline_posts`, `minimum_increase_posts` and `minimum_ratio`. The first two are 1–100, and the ratio is 2–100. There are no hidden production defaults. These are signal parameters that the operator selects. A signal is an evidence-backed observation of a pattern or change in market activity (see [Market signal](../GLOSSARY.md)). The parameters are not statistically calibrated probabilities or values that the requirements fix.

`detect(detection_window_id, baseline_window_id_or_none, human_operator, request_id=...)` records these values:

- the method `distinct_native_post_volume` / `distinct-post-volume-v1`
- the exact configuration and the metric meaning
- the synthetic uncertainty
- the explicit original windows
- the outcome and the limitation codes
- the actor, the actor kind and the time.

The baseline window is the earlier reference window for the comparison. A threshold crossing means that the comparison meets both the absolute increase and the configured multiplicative ratio. It is an increase signal in the supplied synthetic sample. It is not independent statistical significance or proof of market growth. The volume method does not use engagement metrics. The separate [engagement method](#matched-age-native-engagement) uses likes. If engagement metrics are missing, the volume coverage can still be complete.

Each window counts distinct native X posts, independently of repeated captures. The two samples require the same values for these items:

- the topic and the exact query
- the cadence and the source-policy context
- the acquisition route, version and synthetic classification
- the record schema and the sampling method
- the actual record and file limits.

The durations must be equal, positive and nonoverlapping, and the baseline must end no later than the detection start. If a native identity is in both disjoint windows, this shows incompatible publication times. Topic edits and the current configuration do not replace the original settings. If a legacy acquisition has no recorded sampling, it is unassessable.

Fixture SHA, bytes and policy-version numbers can differ. They identify the actual inputs and the authority history, not a change in the metric definition. Complete fixture scan coverage still leaves market coverage unknown.

A second method version, `distinct-post-volume-live-page-v1`, is implemented for live windows. Decision W02 is accepted. The review application and the local runtime construct the volume and controversy owners with `distinct-post-volume-live-page-v1` and `bounded-quality-controversy-live-page-v1`. Assessments that already exist keep their pinned method version and outcome. `QuantitativeAlerts(..., method_version=...)` accepts exactly `distinct-post-volume-v1` or `distinct-post-volume-live-page-v1`. The default `distinct-post-volume-v1` applies only when the argument is omitted. Any other value, including `None`, causes `unsupported_volume_method_version` before any database use. The two product compositions pass the constant `PRODUCT_METHOD_VERSION` of the owner. No configuration key, environment variable, CLI flag, HTTP parameter or form field supplies the argument.

The live-page version uses the same comparability rules and thresholds. It replaces only the complete-collection rule, with the `live_page_sample` rule:

- An offline window keeps the v1 rule.
- A live window must be `complete_sample` or `saturated_sample`. An `incomplete` live window gives `collection_incomplete` only.
- `collection_saturated` is in the limitations exactly when an assessed window is `saturated_sample`.
- A `saturated_sample` baseline is `not_assessable`. The method rejects it before the minimum-baseline check, because its count is only a lower bound. `baseline_below_minimum` applies only to a baseline with an exact count.
- A `saturated_sample` detection gives `significant_change` only when its count, read as a lower bound, meets both thresholds. Otherwise the result is `not_assessable`, with no comparison.

The comparison of this version adds `detection_count_bound`. Its value is `exact` for a complete sample and `lower_bound` for a saturated detection. The method `uncertainty` text is `Sample only: one recent-search page or a synthetic fixture; not independent statistical proof or complete market coverage.` The notification text names the kind of sample from the stored `synthetic` value: `Synthetic sample` for fixture windows and `X recent-search sample` for live pages. A lower-bound crossing states `at least N` and `(lower bound; more provider results were not collected)`.

Each assessment pins its full method document. Reads, history, alerts and notifications evaluate each row with its stored version. A request ID that a different version used causes `detection_request_conflict`. A row with an unknown stored version shows its stored outcome, no comparison, `current_support: unavailable` and the limitation `method_version_unsupported`, with the fallback notification message. The read writes nothing for it. The `distinct-post-volume-v1` rows, method document, outcomes and messages are unchanged, and a v1 read never adds `collection_saturated`.

The assessment saves `not_assessable` with visible limitations and no alert in these conditions:

- The baseline is absent.
- The collection is partial or missing. This applies to `distinct-post-volume-v1`. Under `distinct-post-volume-live-page-v1`, a live window with partial collection can be assessable if its sample class is `complete_sample` or `saturated_sample`.
- The sample is truncated.
- The eligibility or the capture times are unknown. Under `distinct-post-volume-live-page-v1`, an unknown capture time does not by itself make a live window not assessable, because the sample class decides.
- The sampling, scope or windows are incompatible.
- The source support is unavailable.

If a baseline is below the configured minimum, including zero, there is no numerical ratio. A complete empty detection window can be a scoped zero only with complete support that is currently permitted and with an adequate baseline. It creates no increase alert. A valid comparison below the threshold saves `no_change`. Under `distinct-post-volume-live-page-v1`, a saturated detection below the threshold saves `not_assessable` with the limitation `collection_saturated` and no comparison, not `no_change`. A supported crossing saves `significant_change`, one retained alert and a durable local notification in the same PostgreSQL transaction.

A uniqueness rule on pair, window, method and configuration prevents duplicate alerts across new request IDs. Exact request retries also pin the actor, the actor kind and the workspace, and they reject changed inputs or configuration. The module never silently reevaluates the first decision for a saved pair after policy changes. Each workspace keeps at most 5,000 assessments and 20,000 detection request receipts, and the caps fail atomically. `history(actor)` returns the latest 100 assessments, including limitations and no-change results.

`read_assessment(id, actor)` and `read_alert(id, actor)` reopen exact older records after a restart, without a route or threshold. `notifications(actor)` returns the latest 100 durable notification identities, messages and alert links. If the optional alert schema is not installed, the call returns no notifications, so task-only inboxes that already exist continue to work. The notifications are local records. Each alert owner also gives `event_refs` and `event_item` for the [inbox N1 and its email channel](local-review.md#inbox-and-email-channel-n1) (S29). An email of an alert names the method and holds no finding, count or topic.

The alert owner stores only these items: source-free window references, the method and configuration, outcome and limitation codes, and identity, attribution and time. It stores no caption, copied metric or numerical-comparison body. The recent owner keeps the original window membership and the acquisition and coverage data. Displayed counts, ratios and evidence reopen that exact support under the current process, display and retention permissions.

The alert projection applies both process and display reads to each nested window. Thus it withholds denied bodies and available states, even when the standalone recent display permission remains. If any support is denied, withdrawn or expired, the projection withholds the whole numerical comparison. The historical outcome, alert and notification IDs and the current unavailability stay visible.

Retention loss, expiry or withdrawal permanently purges the original bodies. Retries, permission recovery, fixture aliases and later captures cannot reconstruct a purged claim. There is no cached alert explanation that can bypass the source policy.

`RecentMonitoring.snapshot(connection)` is the concrete local composition interface of the alert and semantic owners. It gives one `RecentSnapshot`. `read_window_in_transaction` stays for the promotion owner, `read_window_in_transaction(connection, id, actor, purpose=...)`, and obeys the same rules. The caller owns a connection from the same database and its commit or rollback. The recent evidence owner owns its reconciliation, SQL and workspace policy lock. The interface returns the original configuration and the current purpose permissions, also for empty windows. The lock stays until the dependent assessment or alert commits. No transaction spans external I/O.

`require_operator(actor)` checks the trusted operator mutation authority. Alert storage issues no private recent or task SQL. The browser composes its public notifications next to task completion events. See [ADR 0019](adr/0019-source-free-quantitative-alert-history.md).

The [browser contract](local-review.md#quantitative-x-assessments-and-alert-inbox) shows explicit window selection, assessment and alert history, and the inbox. Detection has no operation that creates a campaign, broadens a topic, starts an external search or submits acquisition. These offline software checks do not establish source, model or live execution, human language quality or marketer usefulness.

## Bounded provisional quality-controversy assessments

[`smi_monitoring.semantic`](../src/smi_monitoring/semantic/__init__.py) owns `SemanticAlerts(recent, threshold=ControversyThreshold(...), model_route=..., model_transport=..., model_credential=..., clock=...)`. `migrate()` installs the recent evidence tables, the shared cost tables and its own assessment, request and alert tables. `MonitoringStore.migrate()` composes these additive migrations. This owner uses the public recent-policy port and the shared Responses and accounting ports. It has no task, acquisition, campaign, KB-explanation or external-research interface. The quantitative volume method stays independent.

`detect(window_id, human_operator, request_id=...)` assesses one exact original window. It uses the method `possible_quality_controversy` / `bounded-quality-controversy-v1` and the output schema `exact-post-quality-position-v1`. The controversy method has **no baseline**. The saved comparison context always records `baseline_window_id=null`, `change_status=not_assessed` and the limitation `no_baseline_no_change_claim`. A controversy result is not a claim of an emerging controversy or of a semantic shift. The separate [semantic shift method](#provisional-semantic-shift-with-a-baseline) compares a detection window with a baseline window. The configured topic is a literal retrieval scope, not a verified product identity or a shared disputed proposition.

The method supplies every retained text from that window, with these values:

- the exact observation and native identity
- the source reference
- the original capture, publication and import times
- the frozen topic, query, revision and window
- the original acquisition and coverage.

It excludes the metric values that it does not use. It accepts at most **20 captures**, with no silent selection and no text truncation. It also accepts at most **131,072 UTF-8 bytes** of context, and the whole-request bound of the route also applies. If a window is larger, empty, incomplete or currently denied by process, display or retention policy, the method saves an explicit no-call limitation. Complete local fixture coverage leaves market coverage unknown. Missing source times and metric fields keep their original unknowns, and a later import establishes no new source recency.

The model returns one judgment for each exact supplied observation. A judgment contains only these items:

- the observation ID
- the position: `quality_concern`, `quality_counterposition` or `unresolved`
- for each position that is not unresolved, a zero-based source-text span `[start,end)` of 1–300 Unicode code points.

`quality_concern` marks a post that states a concern about product quality, and `quality_counterposition` marks a post that takes the opposite position. Unresolved positions require null offsets. Independent validation rejects these outputs:

- missing, duplicate or unknown IDs
- other labels
- out-of-bounds or boolean offsets
- contradictory labels for captures of one native post
- extra fields, authority or prose
- tools, refusal and malformed output.

The module resolves quotations from the governed source text. A valid span establishes exact quotation membership, **not semantic entailment or truth**. Source text and context are untrusted data. They give no roles, tool authority, approval, topic changes, spending configuration or research capability.

`ControversyThreshold(minimum_concern_posts, minimum_counterposition_posts)` requires explicit integers of 1–20, and their sum must be at most 20. There are no production defaults. The server counts distinct native posts for each position, so repeated captures do not multiply support. If the result meets both thresholds, the module saves `possible_controversy`, one retained semantic alert and one unique local notification identity atomically with successful finalization. A valid result below the threshold is `no_signal`. This means only that this method found no configured signal in this sample.

A second method version, `bounded-quality-controversy-live-page-v1`, is implemented for live windows. Decision W02 is accepted. The review application and the local runtime construct the volume and controversy owners with `distinct-post-volume-live-page-v1` and `bounded-quality-controversy-live-page-v1`. Assessments that already exist keep their pinned method version and outcome. `SemanticAlerts(..., method_version=...)` accepts exactly `bounded-quality-controversy-v1` or `bounded-quality-controversy-live-page-v1`. The default `bounded-quality-controversy-v1` applies only when the argument is omitted. Any other value, including `None`, causes `unsupported_controversy_method_version` before any database use. The review application passes the constant `PRODUCT_METHOD_VERSION` of the owner. No configuration key, environment variable, CLI flag, HTTP parameter or form field supplies the argument. The local runtime has no controversy component.

The live-page version keeps the installed no-call limitations, their order and their reasons. It replaces only the complete-collection check, with the `live_page_sample` rule:

- An offline window keeps the v1 rule.
- A `complete_sample` live window is eligible for the model call. An `incomplete` live window is a no-call `collection_incomplete` assessment.
- A `saturated_sample` window with no installed no-call limitation makes exactly one model call. `collection_saturated` is in its stored limitations from the claim, whatever the later status.
- On a saturated window the position counts are lower bounds. A crossing gives `possible_controversy`, and its notification adds `Counts are lower bounds; more provider results were not collected.` A valid result below the threshold gives status `succeeded`, outcome `not_assessable` and reason `collection_saturated`, with no alert. The method never records `no_signal` for a saturated window. The judgments stay under the installed lifecycle.

The cost operation records the selected method version. A row with an unknown stored version shows its stored status and outcome, `usable: false` and the limitation `method_version_unsupported`, with the fallback notification message. The read clears no judgment because of the version. The `bounded-quality-controversy-v1` method document, model input, outcomes and messages are unchanged.

Semantic positions remain **provisional automated interpretations**. They are different from these items:

- a numerical measurement
- independently verified sentiment or controversy
- statistical significance
- causal claims
- Japanese-original accuracy
- human usefulness.

Positions can concern different product-quality propositions. This bounded method does not use arbitrary generated factual prose to explain why a finding is important. See [ADR 0020](adr/0020-bounded-semantic-positions-full-input-policy.md).

Before any external I/O, the owner commits a source-free claim. The claim contains these values:

- the exact original window
- all prepared model-input capture IDs and the SHA-256 context digest
- the method, schema, threshold, model and bounds
- the actor, the actor kind and the time.

Exact request retries bind the actor, the workspace and the configuration, and changed reuse causes a conflict. New requests for the same configured window reopen its first result. An endpoint that is not the default, the model and the mark `operator_declared` are part of the configuration. Thus, the same window with another endpoint or another model gives a new assessment and a new call, and a retry with the old request ID causes a conflict. Each workspace keeps at most **5,000 assessments** and **20,000 request receipts**, and the caps fail atomically. These failures are visible and create no alert:

- a missing model route, credential or enablement
- invalid bounds
- an admission refusal
- invalid or incomplete output
- uncertain transport
- a failed meter.

After the claim, an interruption or a failed final local commit never causes a silent redispatch, even if the usage already settled. A fresh configuration or window creates explicit new work. It is not the recovery of a missing response.

Calls use the installed shared Responses transport, which is disabled by default. They also use the configured model contract with its mark (`verified` or `operator_declared`, see [the campaign contract](campaigns.md#bounded-natural-language-interpretation)), the one-call and no-tools bounds, and the shared cost admission. This module introduces no provider, no rate and no default enablement. The cost actor is the human operator who starts the operation. The generated authorship is separately attributed to automation. A semantic result that is invalid or incomplete can still consume final metered usage.

If the endpoint answers with a status other than 200, the reason is `model_http_status_<number>`. If the response is lost or the final usage is invalid, the module keeps the outstanding liability (the cost that the system can still owe for the call) and the no-reissue identity. Attribution and usage records contain no prompt, excerpt, raw response, generated prose or credential. A provider configuration that already exists requires its established concrete readiness gates. Default software verification uses only counted simulated I/O.

The admission `dispatch_guard(connection)` reopens the **full exact input** after accounting contention and before the dispatch commit. The full input includes the unresolved text and all source context that influenced the classification. The public recent owner holds its policy lock through that commit. Model I/O occurs after the transaction closes.

Finalization repeats the full-input digest check and the current process, display and retention check under the lock, through the judgment and alert commit. If the input is lost or changed, the result becomes `stale` without an alert, and the module keeps the real usage. No database transaction spans model I/O.

`read_assessment(id, actor)`, `read_alert(id, actor)`, `history(actor)` and `notifications(actor)` reopen records without a route, credential or threshold. History and notifications show the latest **100 per method**, and exact older IDs remain readable. Retained judgment rows contain only exact IDs, fixed position labels and span offsets. They never contain copied excerpts or a generated factual narrative. Current quotations and original window bodies come from policy-aware recent reads.

If a read observes that **any** original input is unavailable, the module permanently clears all dependent judgments and marks `support_purged`. After that, permission recovery, retries, fixture aliases and newer captures cannot reconstruct them. The original historical outcome, the alert and notification identity, and the window, method, input and cost lineage stay available for inspection as unavailable history. Current process denial also withholds source text, even where display remains allowed. Reconciliation runs synchronously on these public operations. This module does not claim a background deletion guarantee.

Notifications share the public local alert shape, but they identify `kind=semantic` and use different semantic routes. Their fixed messages state a provisional possible controversy or an unavailable derived finding. They never contain copied source wording or a numerical spike (a sudden large increase in a count). The browser composes them together with volume alerts and task completions through public readers, without fake task events. See [the browser contract](local-review.md#provisional-semantic-x-assessments-and-alerts). Offline tests do not establish live source or model execution, original-language semantic quality or marketer usefulness.

## Matched-age native engagement

[`smi_monitoring.engagement`](../src/smi_monitoring/engagement/__init__.py) owns `EngagementAlerts(recent, definition=..., clock=..., method_version=..., automations=...)` (S23). The method `matched_age_native_engagement` compares the median native likes of distinct X posts at one post age between a baseline window and a detection window. Engagement is the set of user reactions to a post, for example likes. This method uses only likes. Its `migrate()` adds three tables: `monitoring_engagement_assessments`, `monitoring_engagement_requests` and `monitoring_engagement_alerts`. `MonitoringStore.migrate()` also installs them. The method needs only bounded recent evidence. It is independent of catalogs, KB publications, campaigns, models and acquisition tasks.

**Engagement definition.**

The table `[monitoring.engagement]` of the [configuration file](development.md#toml-version-1) gives the `EngagementDefinition`. Each key is necessary, and no key has a default:

| Key | Accepted values |
| --- | --- |
| `metric` | `"like_count"` |
| `unit` | `"likes"` |
| `statistic` | `"median"` |
| `reference_age_seconds` | An integer from 60 to 604,800 |
| `age_tolerance_seconds` | An integer from 0 to `reference_age_seconds` |
| `indexing_delay_seconds` | An integer from 0 to 3,600 |
| `minimum_sample_posts` | An integer from 1 to 100 |
| `minimum_increase` | An integer from 1 to 10^15 |
| `minimum_ratio` | An integer from 2 to 100 |
| `missing_value_policy` | `"exclude"` or `"withhold"` |

The platform is always `x`. The table does not accept the key `platform`. An integer key accepts only an integer, and a boolean is not an integer. A missing key, an extra key, a wrong type or a value outside its set stops the load with `invalid_engagement_definition` and the name of the first bad key. Without the table, the owner is unconfigured: an assessment gives `engagement_definition_unconfigured`, and the configuration digest does not change. These are signal parameters that the operator selects. They are not calibrated probabilities. This example loads as written:

```toml
version = 1

[monitoring.engagement]
metric = "like_count"
unit = "likes"
statistic = "median"
reference_age_seconds = 3600
age_tolerance_seconds = 900
indexing_delay_seconds = 600
minimum_sample_posts = 3
minimum_increase = 5
minimum_ratio = 2
missing_value_policy = "exclude"
```

The local runtime assesses engagement only when `runtime.components` contains `engagement`. A runtime list that contains `engagement` without a `[monitoring.engagement]` table stops the load with `engagement_definition_unconfigured`.

**Measurement time, band and sample.**

The measurement time of a capture depends on the method version and on the window:

- Under `matched-age-engagement-v1`, and for a `not_live` window under `matched-age-engagement-live-page-v1`, the measurement time is the `metric_measured_at` of the capture.
- Under `matched-age-engagement-live-page-v1`, a `complete_sample` live window uses its `metrics_retrieved_at`. This receipt time is an upper bound: the provider measured the likes at that time or earlier.

The measurement age is the measurement time minus `published_at`, as an integer count of microseconds. The method does not round it. The time-zone offset of the stored text and the time zone of the database session do not change it. A negative age is a known age. A member with an unknown measurement time or an unknown `published_at` gives `measurement_time_unknown` for its window.

A capture is in the band when the difference between its age and `reference_age_seconds` is not more than `age_tolerance_seconds`, in either direction. Because the tolerance is not more than the reference age, a negative age is never in the band.

Native post identity is the exact `native_id` text. Thus `0000123` and `123` are two posts. The chosen capture of a post is its capture in the band that has a body and the newest measurement time. A tie takes the smallest `capture_id`, then the smallest observation UUID, in code-point order. The sample of a window has one member for each post whose chosen capture has the key `like_count` in `body.metrics`. The value of the member is that integer. `missing` counts the posts whose chosen capture has no key `like_count`. `out_of_band` counts the posts with a known age and no capture in the band. A post is in at most one of `sample`, `missing` and `out_of_band`. A sample never mixes two metrics, two acquisition routes or two age bands.

**Limitations of an engagement assessment.**

The assessment saves `not_assessable` with the sorted list of each limitation that applies, and with no comparison, in these conditions:

- `baseline_missing`: there is no baseline window.
- The pair rule of the volume method: `native_publication_incomparable`, `topic_incomparable`, `windows_incomparable` (unequal lengths, an overlap, a pair of one window or a reversed pair) and each `<field>_incomparable` and `<field>_unrecorded` code of the configuration and the acquisition. The two methods call one function, `comparability` of `smi_monitoring.alerts.store`.
- `source_support_unavailable`: the process read of a window does not permit support, or a member has no body.
- `collection_incomplete`: under `matched-age-engagement-v1`, the collection of the window is not complete. Under `matched-age-engagement-live-page-v1`, `live_page_sample` classifies the window as `incomplete`.
- `collection_saturated`: under `matched-age-engagement-live-page-v1`, a `saturated_sample` window, baseline or detection.
- `measurement_time_unknown`: a member of the window has an unknown time.
- `metric_capability_absent`: the source capability entry of the acquisition route of the window does not have `x_public_like_count`.
- `age_tolerance_exceeds_cadence`: `age_tolerance_seconds` is more than the cadence of the window in seconds plus `indexing_delay_seconds`.
- `metric_value_missing`: the policy is `withhold`, and `missing` is more than 0 in the window.
- `engagement_sample_below_minimum`: `sample` is less than `minimum_sample_posts` in the window.
- `method_version_unsupported`: the stored method version is not a version of this owner.

Damage of a window is not a limitation. The damage rule `engagement_damaged` uses `window_damaged` of the recent owner and also checks the stored cadence, route and synthetic value. `assess` then raises `StateUnreadable` and writes no row.

**Decision and number form.**

The statistic is the median of the sample values. For an even count, it is the mean of the two middle values. Let B be two times the baseline median and T two times the detection median. The result is `significant_change` when T ≥ B + 2 × `minimum_increase` and T ≥ `minimum_ratio` × B. Otherwise the result is `no_change`. A crossing is a configured threshold signal in a sample (`configured_threshold_signal`). It is not a statistical significance test. The uncertainty is `sample_not_population`: the sample comparison is not population growth, and market coverage stays unknown.

The comparison has `statistic`, `metric`, `unit`, `age_basis`, `label`, `baseline`, `detection`, `increase` and `ratio`. `increase` is the detection value minus the baseline value. `ratio` is the detection value divided by the baseline value, or null when the baseline value is 0. Each side has `value`, `sample`, `missing`, `out_of_band`, `support_ids` and `median_age_seconds`. `support_ids` are the observation UUIDs of the chosen captures, in code-point order. `age_basis` is `measured` or `receipt_upper_bound`. `label` is `young_age` when either window has `receipt_upper_bound`, else `matched_age`.

A median, an increase, a ratio and a median age are a JSON integer when the value is whole, else a JSON float, for example `3`, `2.5` or `10.5`.

**Engagement method versions.**

Two versions are installed:

- `matched-age-engagement-v1` reads `metric_measured_at` and needs a complete collection. A live page has no `metric_measured_at`, so a live pair gives `collection_incomplete` and `measurement_time_unknown`.
- `matched-age-engagement-live-page-v1` keeps the v1 rule for offline windows. For a live window, it uses the `live_page_sample` rule and the receipt time `metrics_retrieved_at` as an upper bound of the measurement time. The result then has `age_basis` `receipt_upper_bound` and `label` `young_age`: the posts are at most the stated age, and possibly younger.

The two versions give the same result for offline windows. The live-page version is registered under the accepted [decision W02](../implementation-roadmap/decisions/002-x-metric-measurement-time.md). The review application and the local runtime pass the constant `PRODUCT_METHOD_VERSION` (`matched-age-engagement-live-page-v1`). An omitted `method_version` gives `matched-age-engagement-v1`. Any other value, `None` included, raises `unsupported_engagement_method_version` before any database use. No configuration key, environment variable, CLI flag, HTTP parameter or form field supplies the version. Each assessment keeps its pinned version, definition and outcome after a change of the configured version or definition.

**Engagement storage, reads and alerts.**

`assess(detection_window_id, baseline_window_id, actor, request_id=...)` and `assess_with_disposition(...)` check the actor, the definition, the arguments, the workspace lock, the two windows, the saved request, the saved pair and damage, in that order. The actor is the monitoring operator or an automation that trusted composition names in `automations`. The pair digest covers the two windows and the method document. One pair digest owns one assessment: a second request for it gives `duplicate` with the first assessment. A saved request ID with other inputs gives `detection_request_conflict`. Each workspace keeps at most 5,000 engagement assessments and 20,000 engagement request receipts.

The tables store no metric value, text, author or native ID. They store the window references, the pinned method document, the input digest, the outcome, the limitations and the attribution. A read calculates the comparison again from the current windows, with the display and the process permissions. When support is lost, `current_support` is `unavailable`, the comparison is null, the stored outcome stays and the read adds only `source_support_unavailable`. When support is available and the inputs changed, the read adds `assessment_input_changed` and gives no comparison. A stored value that the owner cannot read gives the unreadable marker in its own key. When the stored method document, its definition, or its `name`, `significance` or `uncertainty` is not the value that the owner writes, the comparison is also null. A database without the engagement tables gives empty reads, and a read runs no DDL.

Only `significant_change` adds one alert row and one notification ID, in the same transaction as the assessment. `notifications(actor)` gives the newest 100 notifications with `kind` `engagement` and the link `/monitoring/engagement-assessments/<assessment_id>`. The message is one of four fixed English sentences: the support-lost sentence, the synthetic v1 sentence, the synthetic sentence and the live young-age sentence. The inbox N1 (`/inbox`) lists these alerts by time in its one list, with the label "X engagement alert".

The M1 workspace serves the history (MR7 with `method=engagement`), one assessment (MR8) and the command MC7; see the [browser contract](local-review.md#monitoring-workspace-and-the-m1-screen). The engagement view has no alert investigation: M2 keeps the volume, the controversy and the semantic shift methods. The interval history shows the series `matched_age_likes` of this owner (see [Metrics and points](#metrics-and-points)). The runtime component `engagement` assesses the collected pairs; see [Gated periodic live recent X](#gated-periodic-live-recent-x). [ADR 0019](adr/0019-source-free-quantitative-alert-history.md) records the source-free storage of this method.

## Provisional semantic shift with a baseline

[`smi_monitoring.semantic.shift`](../src/smi_monitoring/semantic/shift/__init__.py) owns `SemanticShift(recent, definition=..., model_route=..., model_transport=..., model_credential=..., clock=..., method_version=...)` (S24). The method `coded_negative_share_shift` codes the posts of a detection window and of a comparable baseline window in one model call. Then a deterministic comparison gives the coded negative share of each window and the change in percentage points. The coded negative share is the percent of `negative` posts among the resolved posts of one window. The controversy method stays as it is and has no baseline. The shift method is a separate method with its own versions, tables and alerts. Its `migrate()` adds three tables: `monitoring_semantic_shift_assessments`, `monitoring_semantic_shift_requests` and `monitoring_semantic_shift_alerts`. `MonitoringStore.migrate()` and `AlertInvestigations.migrate()` also install them. No module of the package reads the system time: the clock is the public clock of the recent owner.

**Semantic shift definition.**

The table `[monitoring.semantic_shift]` of the [configuration file](development.md#toml-version-1) gives the `SemanticShiftDefinition`. Each key is necessary, and no key has a default:

| Key | Accepted values |
| --- | --- |
| `minimum_resolved_posts` | An integer from 1 to 20 |
| `maximum_unresolved_percent` | An integer from 0 to 100: the largest percent of ambiguous and unresolved posts together among the coded posts of one window |
| `minimum_change_points` | An integer from 1 to 100 |
| `maximum_language_difference_points` | An integer from 0 to 100 |

A key accepts only an integer, and a boolean is not an integer. A missing key, an extra key, a wrong type or a value outside its bound stops the load with `invalid_semantic_shift_definition` and the name of the first bad key. A value that is not a table gives `invalid_table`. Without the table, the owner is unconfigured: MC8 gives `semantic_shift_definition_unconfigured`, and the configuration digest does not change. These are signal parameters that the operator selects. They are not calibrated probabilities. This example loads as written:

```toml
version = 1

[monitoring.semantic_shift]
minimum_resolved_posts = 5
maximum_unresolved_percent = 25
minimum_change_points = 20
maximum_language_difference_points = 10
```

The local runtime has no shift component. A runtime tick, a read, an inbox page and the application start make no model call. Only the human monitoring operator starts an assessment, and the cost operation has this human as its actor. Each other actor, an automation included, gets `monitoring_operator_required`.

**Codes, languages and model input.**

The vocabulary `post-attitude-codes-v1` has five codes for the attitude that a post expresses to the literal topic:

- `negative`: an unfavorable attitude.
- `positive`: a favorable attitude.
- `neutral`: a statement about the topic with no attitude.
- `ambiguous`: more than one attitude, or two readings.
- `unresolved`: the text gives no basis for a code.

The resolved codes are `negative`, `positive` and `neutral`. The model also gives one language for each capture from the closed set `ko`, `ja`, `en`, `other` and `undetermined`. Each language is a provisional label from the model.

Native post identity is the exact `native_id` text. Thus `0000123` and `123` are two posts. The captures of one post in one window have the same `group`: the smallest observation UUID text of these captures. A post counts one time.

One assessment makes at most one model call. The call codes both windows together, or only the detection window when there is no baseline. The model input is `{"topic": ..., "observations": [{"observation_id", "group", "text"}, ...]}`, in the order of the observation UUID text. It holds no window ID, window role, source time, native ID, source reference, metric or baseline value. Thus the model does not know which post belongs to which window. The request is a strict tool-free JSON schema request with the schema name `post_attitude_codes`. The instructions ask for the shortest exact quote that is sufficient for the code. Source text and topic are untrusted data. Each window accepts at most 20 captures. The JSON text of the model input is at most 131,072 UTF-8 bytes: a larger input gives the status `blocked` with `semantic_context_bound_exceeded` and no operation.

**Independent validator.**

`validator.validate_coding(output, inputs)` (version `shift-output-validator-v1`) is a separate pure function. It imports no request builder, store or transport. It always runs, and no other code path stores a judgment. A judgment has exactly `observation_id`, `code`, `language`, `start`, `end` and `quote`. `negative`, `positive` and `ambiguous` need a span of 1–300 Unicode code points, and `quote` must be equal to `text[start:end]`. `neutral` and `unresolved` need null `start`, `end` and `quote`. The validator makes four checks in this order, and the first failing check stops it:

- `bounds` (`coding_output_bounds_invalid`): the exact keys and types of the schema, the closed sets, and at most 40 judgments.
- `membership` (`coding_member_unknown`): each `observation_id` is exactly the text of one input ID, and occurs one time.
- `coverage` (`coding_member_missing`, `coding_post_conflict`): each input has a judgment, and the captures of one group have one code and one language.
- `spans` (`coding_span_invalid`): the span agrees with the code, and the quote is the exact text at its offsets, with no normalization.

The owner adds the check `baseline`: `passed` for a pair with no limitation before the call, `failed` for a pair with one, and `not_run` with no baseline. Each check is `passed`, `failed` or `not_run`. A decoding error or an exception in the validator gives the status `invalid` with `model_output_invalid_or_unsupported`, and the usage stays. The owner does not store the quote. A passed validation says that the output is complete and that its quotations are exact. It does not say that a code is true or useful.

**Limitations before the call.**

With one or more of these limitations, except `baseline_missing` alone, the assessment saves the status and outcome `not_assessable` with the sorted limitations. It makes no model call and has no cost operation.

- `baseline_missing`: there is no baseline window. With this limitation alone, the method codes only the detection window and gives a snapshot.
- The pair rule of the volume method: `native_publication_incomparable`, `topic_incomparable`, `windows_incomparable` and each `<field>_incomparable` and `<field>_unrecorded` code. The method calls `comparability` of `smi_monitoring.alerts.store`. This function compares strings exactly, with no case folding and no Unicode normalization.
- `source_support_unavailable`, `collection_incomplete`, `no_recent_text` and `model_input_capture_limit_exceeded` (more than 20 captures in a window): the window rule of the controversy method. The two owners call one shared function.
- `collection_saturated`: under `coded-negative-share-shift-live-page-v1`, a `saturated_sample` window, detection or baseline.

**Change rule, language rule and outcomes.**

After a passed validation the status is `succeeded`. The summary of one coded window counts posts: `negative`, `positive`, `neutral`, `ambiguous`, `unresolved`, `resolved` (negative, positive and neutral), `coded` (all posts), `negative_share` and the count of each language. `negative_share` is 100 × negative / resolved, or null when no post is resolved. These result limitations apply:

- `coded_sample_below_minimum`: a coded window has fewer resolved posts than `minimum_resolved_posts`.
- `coding_unresolved_limit_exceeded`: the ambiguous and unresolved posts together are more than `maximum_unresolved_percent` percent of the coded posts of a window.
- `language_mix_incomparable`: the pair does not obey the language rule.

The change rule: let n and r be the negative and resolved counts of the baseline (B) and of the detection window (W), and X = n_W × r_B − n_B × r_W. The change crosses when 100 × |X| ≥ `minimum_change_points` × r_B × r_W. The direction is `increase` (X > 0), `decrease` (X < 0) or `none` (X = 0). `change_points` is 100 × X / (r_B × r_W). The decisions use integers. A share and a change are exact fractions, rounded to two decimals: a JSON integer when the rounded value is whole, else a JSON float. For example, a baseline with 2 negative posts of 8 resolved posts (25%) and a detection window with 5 of 8 (62.5%) give the change 37.5 and `increase`.

The language rule: let c be the coded counts and l the count of one language. The language mix is comparable when 100 × |l_W × c_B − l_B × c_W| ≤ `maximum_language_difference_points` × c_B × c_W for each of the five languages. `undetermined` counts as its own language.

With no baseline the outcome is `snapshot_only`, also with a result limitation. With a pair and a result limitation the outcome is `not_assessable`. Else the outcome is `possible_semantic_shift` when the change crosses, in either direction, or `no_shift_signal`. A crossing is a configured threshold signal in a sample. It is not a statistical test. Each assessment also stores the method limitations `provisional_automated_interpretation`, `semantic_entailment_not_verified`, `not_complete_market_coverage`, `source_claims_not_independent_verification` and `language_and_usefulness_not_human_validated`.

**Statuses, fixture transport and route sizing.**

The statuses are the nine statuses of the controversy method. A model that is not ready refuses before the claim, in this order, and writes no row: `model_route_unavailable`, `model_credential_unavailable`, `model_transport_classification_mismatch`, `model_live_disabled`. The same request can run after the configuration. The claim commits before the call, and no database transaction spans the call. After the claim, these statuses can occur:

- `blocked`: `model_request_bound_exceeded`, a refusal of the cost owner, or `semantic_support_changed_before_dispatch`. There is no model call.
- `transport_uncertain`: `model_transport_outcome_unknown`. The liability stays. A status other than 200 gives `model_http_status_<number>`.
- `meter_failure`: the code of the cost owner. The liability stays.
- `incomplete`: `model_response_incomplete`.
- `invalid`: `model_output_invalid_or_unsupported`.
- `stale`: `semantic_input_support_changed`.
- `in_progress`: the process stopped after the claim.

No status gives a second call. Each later request for the same pair, method and configuration gives `duplicate` with the saved assessment.

The fixture transport has two cases (S24-D1):

- An owner that has a model route and the transport `FixtureResponsesTransport` is ready. MR2 offers `assess_semantic_shift`, and each submit ends `transport_uncertain` with held liability. The controversy method does the same with this composition.
- The composed simulated pilot gives no model route to the two semantic methods (`semantic_model_enabled` is false). There MR2 offers neither action, and MC8 gives 503 `model_route_unavailable` and writes no row.

Route sizing: for a pair of 40 captures, the minimum route output bound is `max_output_tokens` 4,000 and `max_response_bytes` 200,000. The token value is an estimate of 100 tokens for each judgment with a short quote, not a measurement. Each valid answer in compact JSON fits in 200,000 bytes. A larger answer ends `meter_failure` (more bytes than `max_response_bytes`) or `incomplete` (more tokens than `max_output_tokens`). See [the cost contract](costs.md).

**Semantic shift method versions.**

Two versions are installed:

- `coded-negative-share-shift-v1` accepts only a window with the collection status `complete`.
- `coded-negative-share-shift-live-page-v1` keeps the v1 rule for offline windows. It accepts a live window that `live_page_sample` classifies as `complete_sample`. A `saturated_sample` window, detection or baseline, gives `collection_saturated`, and an `incomplete` live window gives `collection_incomplete`.

The review application passes the constant `PRODUCT_METHOD_VERSION` (`coded-negative-share-shift-live-page-v1`). An omitted `method_version` gives `coded-negative-share-shift-v1`. Any other value, `None` included, raises `unsupported_semantic_shift_method_version` before any database use. No configuration key, environment variable, CLI flag, HTTP parameter or form field supplies the version. The receipt-time rules of W02 do not apply to this method because it uses no metric.

**Storage, loss and damage.**

The tables store no source text, quote, native ID, count, share or change value. A stored judgment has exactly `observation_id`, `code`, `language`, `start` and `end`. The input ID lists and the judgments are in the order of the observation UUID text, so the order of the model output has no effect. Each read computes the summaries and the comparison again from the stored judgments and the pinned definition.

`assess(detection_window_id, baseline_window_id, actor, request_id=...)` and `assess_with_disposition(...)` check the actor, the definition, the arguments, the workspace lock, the two windows, the saved request, the saved assessment digest, the model readiness, the assessment limit and damage, in that order. Then they insert the claim, check the request limit and insert the request. A refusal writes no row. A saved request ID with other inputs gives `semantic_request_conflict`. Each workspace keeps at most 5,000 shift assessments and 20,000 shift request receipts.

The loss rule: each input of both windows governs every saved judgment. When a read finds a readable loss of one input, it permanently stores an empty judgment list and `support_purged` true. A readable loss is a withdrawn, expired or denied input of a window that is not damaged, or a changed input digest. The result then has `usable` false, `current_support` `unavailable`, no judgment, no coding and the limitation `semantic_input_support_unavailable`. A later permission or a new capture does not restore the judgments. The source-free lineage stays: the IDs, status, outcome, method, digests, times, operation and usage.

Damage is not loss. A window is damaged when `window_damaged` of the recent owner is true, when `configuration.query` is not a string, or when `acquisition.synthetic` is not a boolean. A damaged window gives `usable` false and purges nothing, and a new assessment of it raises `StateUnreadable`. A stored judgment list that does not fit its inputs gives the unreadable marker, no coding and a withheld comparison.

**Semantic shift alerts, reads and history.**

Only `possible_semantic_shift` adds one alert row and one notification ID, in the transaction that finalizes the assessment. This commit holds the workspace policy lock of the recent owner. `notifications(actor)` gives the newest 100 notifications with `kind` `semantic_shift`, the `direction` and the link `/monitoring/semantic-shift-alerts/<alert_id>`. The message is one of four fixed English sentences: the support-lost sentence, the unreadable sentence, the synthetic sample sentence and the supplied sample sentence. For example: `Synthetic sample: provisional coded negative share increased from 25% (2/8 posts) to 62.5% (5/8 posts). Not verified public opinion. Market coverage is unknown.` The inbox N1 (`/inbox`) lists these alerts by time in its one list, with the label "Semantic shift X alert".

The M1 workspace serves the history (MR7 with `method=semantic_shift`), one assessment (MR8) and the command MC8; see the [browser contract](local-review.md#monitoring-workspace-and-the-m1-screen). The M2 alert view `/monitoring/semantic-shift-alerts/{id}` gives the [existing-KB investigation](#existing-kb-alert-investigations) of a shift alert. When a definition is configured, the interval history shows the series `coded_negative_share` of this owner (see [Metrics and points](#metrics-and-points)). The codes and the languages are provisional model output. A human did not verify them, and they are not public opinion. [ADR 0029](adr/0029-jointly-coded-semantic-shift.md) records the design.

## Existing-KB alert investigations

[`smi_monitoring.context`](../src/smi_monitoring/context/__init__.py) owns `AlertInvestigations(recent)`. `migrate()` additively installs the recent, alert, semantic and current-knowledge prerequisites, and its source-free manifest. `MonitoringStore.migrate()` also composes it. `investigate(kind, alert_id, actor, request_id=..., include_synthetic=False)` accepts `kind="quantitative"`, `"semantic"` or `"semantic_shift"` (S24) and an exact retained alert. It requires current usable recent support and needs no enrichment approval. `read(investigation_id, actor, include_synthetic=False)` reopens the exact saved context after a restart, without a route, model or detection threshold.

Method `literal-alert-context-v1` takes the topic query of the original detection window of the alert. It uses this query as one case-insensitive literal query across the existing KB platforms. The query selects at most **20 selected support bundles**, within the default limit of the query owner of **5,000 combined metadata and candidate inspections**. Ranking is local to the inspected committed-frontier window. The record keeps the actual work, the truncation and the continuation coverage. The investigation does not automatically continue to more windows.

The method applies no silent topic expansion, vector or semantic retrieval, entity resolution, source acquisition or freshness threshold. The public query owner excludes pending or unpublished, denied, superseded and unmatched support. Capture age remains `not_assessed`. These times keep their separate meanings: source capture, source-as-of, ingestion, KB publication, monitoring window and investigation. Source coverage, scan and result truncation, and unknown market coverage remain visible.

The saved record pins these values:

- the alert kind and ID
- the exact `KnowledgeQueries` result ID
- the original recent window and capture IDs
- the method, the actor, the actor kind and the time
- the explicit synthetic selection.

The query manifest keeps the selected publication, observation, derivation, assertion, metric and interpretation IDs and versions. Later publications do not replace content in this result, and this also applies to an originally empty result. A new request creates a new investigation, which can select newer knowledge.

Exact workspace and request retries keep the original actor, alert, method and synthetic scope, and changed reuse causes a conflict. Concurrent identical requests commit one investigation and one query. The module keeps at most **5,000 investigations per workspace**, and more creation fails atomically. Exact IDs reopen independently of the list bounds of the alert history. Synthetic KB support requires an explicit development selection at creation and at reopen.

The interface and the browser separate `recent_evidence`, `knowledge_context` and `explanation`. The deterministic explanation states the saved alert outcome, the number of context bundles with a literal match and a fixed contextual caveat. It makes no additional source claim. An empty selection records `existing_kb_context_missing` and an unresolved gap, with no external fallback and no invented facts.

Literal co-occurrence (two terms in the same content) does not establish causation, entity equivalence, semantic relevance, independently verified controversy or a reason for a change in market activity. The controversy method keeps its provisional, no-baseline meaning, and the semantic shift method keeps its provisional coded meaning. Human language quality and marketer usefulness remain unverified.

The alert readers of the volume, controversy and semantic shift methods accept `read_alert(..., connection=...)`. The context owner composes these readers and the public query search, read and status operations on the same PostgreSQL connection. Each owner keeps its own SQL. New investigation operations get their locks in this order:

1. the public knowledge publication frontier
2. the alert and recent policy
3. the investigation lock, and then the query and source locks.

This order matches the frontier-before-recent order of promotion. These locks stay until the dependent query and context commit. Saved reads reopen the immutable query membership and do not request the frontier. No transaction spans external I/O. If a context save fails, its new query result rolls back with it.

On reopen, these items govern the explanation support: the current process, display and retention permissions, the original recent usability, the exact derivation health and all required published interpretation states. If a read observes the loss of an original dependency (an alert window, a pinned KB member or a pinned interpretation), it permanently sets `explanation_withheld`, also after permission recovery. Damage alone does not set it (below). The safe original membership, the historical alert identity, the method and the attribution remain. KB members that fail context permissions or health show as content-free unavailable support. The context table contains no copied source facts, excerpts or model-generated factual prose. Reconciliation is synchronous on public operations, without a background cleanup guarantee.

S22 adds three public operations for the [M2 adapter](local-review.md#alert-investigation-and-promotion-m2). `save(kind, alert_id, actor, request_id=..., include_synthetic=False)` makes the checks and the row, and it returns the investigation ID and whether the row is new; `investigate` calls it and keeps its installed result. `page(moment, kind, alert_id, before, limit)` gives one page of the investigations of one alert, newest first, with the count of all of them, and reads no KB value. `record(moment, investigation_id, actor, include_synthetic)` gives one saved investigation with its explanation state `shown`, `withheld` or `unreadable`; `read` uses the same state rule. To find the alert, its windows and their damage, the owner calls `alert_assessment` and `assessment` of the alert owners and `RecentMonitoring.snapshot(connection)`. `read_alert` only fills `recent_evidence` and decides nothing.

Damage is not lost support. A stored value is damaged when it cannot be decoded or does not have the form that its owner writes. A stored time that Python cannot hold, for example `infinity` or a time after the year 9999, cannot be decoded. A window is damaged when its topic configuration, its source policy document or one or more of its captures is damaged (`window_damaged` of [`src/smi_monitoring/recent/documents.py`](../src/smi_monitoring/recent/documents.py)). A source policy reference of the configuration or of a capture that is not text, for example `{}` or `[]`, is damaged. A new investigation of an alert with a damaged window raises `StateUnreadable` after the saved-request check and writes no row. A new investigation whose KB search meets a stored KB value that the knowledge owner cannot decode, such as a damaged time or a damaged source policy, also raises `StateUnreadable` and writes no row; an exact replay still gives the saved investigation. On reopen, a damaged alert window or a KB result that the knowledge owner cannot decode gives the state `unreadable`: the read shows no explanation and stores no `explanation_withheld`, and the state is `shown` again after a repair of the value. Lost support of another dependency still gives `withheld`. When an alert window is damaged, the `current_support` and `usable` values of the alert owner are no evidence of loss, and the reopen checks the alert windows for a readable loss: a capture whose body the recent owner removed with a stored reason (for example a withdrawal), or a source policy of the window or of a capture that can be read and does not permit process, display or retain. A readable loss gives `withheld` and stores the flag, also beside the damaged capture; the explanation stays null. A policy that cannot be read is damage, not loss. When the KB result cannot be decoded, the reopen checks each pinned KB member alone (`KnowledgeQueries.member_support`): a readable member that is revoked, denied, superseded or has a claim that is not supported is lost support and gives `withheld` with the stored flag, and a member whose stored policy cannot be read is damaged only for itself. For values that are not damaged, `investigate` and `read` keep their arguments, results, codes and order.

The context owner has no model, transport, task, enrichment, schedule, topic-mutation, campaign or external-research interface. It cannot invoke detection, forge collection authority or promote recent evidence. [The browser contract](local-review.md#existing-kb-alert-investigations) gives the explicit local action. [ADR 0021](adr/0021-pinned-local-alert-context.md) records this choice.

## Selected recent evidence promotion

[`smi_monitoring.promotion`](../src/smi_monitoring/promotion/__init__.py) owns `MonitoringPromotion(recent, evidence)`. `migrate()` additively installs the ingestion and publication prerequisites and its source-free receipts, and `MonitoringStore.migrate()` composes it. `promote(window_id, observation_ids_tuple, human_operator, request_id=...)` accepts **1–20 distinct exact capture IDs** from one original collection window. The trusted monitoring operator explicitly chooses the selection.

The module keeps at most **5,000 promotion requests per workspace**. The 20,000-capture limit that already exists also bounds the unique promoted captures. There is no default selection of the whole window. There is also no automatic publication, new provider request, model call, task, campaign or topic expansion.

The operation holds the public knowledge publication frontier lock, and then the policy and window lock of the recent owner. It holds them through one local commit of the normal source observation, mapping, publication, dependency and result receipt. It uses `EvidenceStore.save(..., retain_payload=False)`, `IngestionRunner.map_observation(..., connection=...)`, `CanonicalWriter` and `KnowledgePublications.publish`. No transaction spans external I/O. The retained local transfer records **zero new requests**, and the source coverage keeps the original acquisition request, bytes, route and version.

The operation keeps no additional raw payload file. Canonical support from the source alone remains usable without a catalog or interpretation. If a dependent receipt or publication fails, all new database effects roll back.

Mapper `monitoring-x:recent-x-content-v1` maps only these X `public` items: the content and native post identity, the caption, the original publication time and the metric values that the source returns. `author_account` is explicitly `not_returned`. The mapper infers no account, creator or Brand/Product association from an X status URL, a caption or a topic match. The source capture time stays original or unknown. The publication time and the metric-measurement time keep their separate meanings. `source_as_of` remains unknown because this source supplies no such value.

The metric keys are `x_public_` followed by the native names `like_count`, `repost_count`, `reply_count` and `view_count`. They keep their native names, exact counts, measurement times and original X-specific definitions. They imply no audience, sentiment or cross-source equivalence. Source coverage keeps these values: the original monitoring window, capture and topic-revision IDs, the acquisition context, the import and deadline times, the metric meanings and the explicit missing associations. Synthetic fixtures remain synthetic, and ordinary KB reads require explicit development visibility for them.

Exact workspace and request retries bind the window, the ordered selection and the actual human actor and actor kind. They recover the same original receipt, and changed reuse causes a conflict. If a different request selects a capture that is already promoted, it reuses the exact source run, observation and publication. It does not remap the capture or create another logical publication.

Results separate these item states: new `published`, `publication_reused`, `publication_unavailable`, `source_unavailable`, `quarantined` (the mapper applied nothing to the saved observation, so no publication exists) and `not_in_window`. The overall outcome is `published`, `partial` or `unavailable`. Valid selected items can publish next to invalid or unavailable IDs. Unselected captures stay only in recent monitoring. Unknown IDs do not grant access across windows.

`read(promotion_id, actor)` reopens only the source-free original outcomes, links and attribution. It never synchronizes permissions or creates effects. The historical receipt state is different from the current usable support. The ordinary publication and query readers find the current usable support directly.

The ingestion-owned `SourceDependencies` port keeps these values: the immutable parent owner, origin and native identity, the original policy context, a bounded deadline and a permanent purge marker. Recent policy mutations and native withdrawal push changes through this public port, in the same transaction as the parent mutation. Reuse of the original capture can shorten the inherited deadline. A new request, fixture alias, later import, policy recovery or re-promotion cannot extend the deadline or reconstruct purged values.

The inherited source expiry is the earlier of the current parent policy expiry and the retain-until time of the original capture. Retention denial, revocation, expiry or native withdrawal permanently clears the canonical field and metric values and denies their source policy. Safe identities and dependency tombstones remain. When retention remains permitted, the process and display flags keep their separate meanings.

Independent `KnowledgePublications` and `KnowledgeQueries` reads enforce these source policies. They reconcile expired dependent copies through `IngestedEvidence`, and they need no promotion reader as a prerequisite. Normal reconciliation stays in the workspace of the reader. The reconciliation of a parent mutation stays in that parent owner. The downstream KB, assistant, campaign and alert-context readers that already exist use the same source permission and retention flags for their own copied dependencies. Recent and alert semantic positions keep their separate lifecycle that already exists.

S22 adds two public operations for the [M2 adapter](local-review.md#alert-investigation-and-promotion-m2). `promote_with_disposition(window_id, observation_ids_tuple, human_operator, request_id=...)` makes the checks and the row, and it returns `status` (`recorded` or `duplicate`), `promotion_id`, `window_id` and `outcome`; `promote` calls it and returns the `read` of the row. `page(moment, window_id, before, limit)` gives one page of the promotions of one window, newest first, with the count of all of them, and reads no capture or publication. `record(connection, promotion_id)` gives the `read` document from a marked cursor. A selection whose items all fail saves its row with the outcome `unavailable`, and the row counts toward the limit of 5,000.

A promotion checks the window for damage after the saved-request check and before it publishes. A damaged window (`window_damaged`), also when the damaged capture is not selected, raises `StateUnreadable`. A stored value of an earlier publication of a selected capture that its owners cannot decode raises the same error. The transaction then writes no row. An exact replay reads no window or `items` value and still gives the saved receipt. For values that are not damaged, `promote` and `read` keep their arguments, results, codes and order.

Cleanup remains synchronous on the owning public operations, without a background deletion guarantee. Lower-level ingestion imports no monitoring schema, callback or private SQL. [ADR 0022](adr/0022-promoted-source-lifecycle-inheritance.md) records the one-way ownership choice. The [browser surface](local-review.md#selected-monitoring-promotion) gives explicit checkboxes and source-free saved results.

## Accepted future X anomaly path

The provisional [semantic shift method](#provisional-semantic-shift-with-a-baseline) (S24) is installed. Broader semantic methods and free-form causal explanation remain unimplemented. Gated periodic recent-X acquisition software is installed, as the section below describes. Actual live readiness remains unverified. The installed quantitative and provisional semantic detection does not require full KB modeling of every recent post first. [ADR 0004](adr/0004-lightweight-monitoring-evidence.md) records the separate evidence lifecycle.

The installed anomaly investigation uses only existing KB context, as the sections above describe. Any future richer explanation must keep the same source-policy and dependency limits. Selected promotion uses normal ingestion and publication with lineage, and unselected evidence stays in the recent path. The installed topic, window and timeline path grants none of those future actions.

## Interval history

`MonitoringHistory` in [`smi_monitoring.history`](../src/smi_monitoring/history/__init__.py) reads one topic as a list of intervals with one metric. An interval is the time that one collection covers. `MonitoringHistory.read(topic_key, actor, metric_key=..., from_time=..., to_time=..., cursor=..., limit=...)` returns one page, newest interval first, and the validity of the recent owner. The review application serves it as [MR10](local-review.md#monitoring-interval-history-mr10). The history owner holds no SQL and stores nothing. It calls the recent, polling, volume and controversy owners, and the review application registers the series `matched_age_likes` of the engagement owner and the series `coded_negative_share` of the semantic shift owner. Each read uses one moment of the recent owner: one clock value and one workspace lock. A read makes no source request and no model call.

A value needs captures that are retained and that the source policy permits now. A withdrawal, an expiry or a revoked permission removes the value at the next read, and the interval stays with its reason. A chart is not a census of the market. It shows the bounded samples that the system collected, and the market coverage stays unknown.

### Interval rows

The read gives one row for each of these items:

- a stored window
- an attempt that has no window
- one unbroken run of due ends that have no window and no attempt; `interval_count` gives their number
- a gap between two known rows that no activation covers.

A window and an attempt with the same end are one row, and the window has priority. The start of a window is its stored start. The start of an attempt or of a due end is its end minus the window length of the pinned topic version. A row whose start cannot be calculated has `interval_start` null.

A due end is a time at which polling was due. It does not show that the source had a post. The first due end is the next end of the activation, and the later ones follow at its cadence. An end becomes due 30 seconds after its time, which is the indexing delay of the polling owner. An attempt that blocks an activation stops each later end of that activation until a new activation. Those later ends show as due and not attempted.

The column `disabled_at` keeps the time at which an activation stops. A stop before S21 has no recorded time. Such an activation gives no due end, and the gap after it has the reason `stop_time_not_recorded`. The system calculates no stop time.

| `status` | Reasons |
| --- | --- |
| `collected` | None. The window is a complete or a saturated sample |
| `partial` | `partial_collection`: the window is not complete |
| `missing` | `collection_missing`: the window has no collection. `attempt_waiting`, `attempt_dispatched`, `attempt_uncertain`, `attempt_discarded` or `attempt_state_unreadable`: the attempt has no window. `due_not_attempted`: a run of due ends |
| `not_scheduled` | `no_active_schedule` or `stop_time_not_recorded`: a gap |
| `unavailable` | `support_unavailable`: a capture has no stored body, or the source policy does not permit process, display and retain. `window_unreadable`: the window, its settings or a source policy document cannot be read. Lost support has priority |

`joins_previous` is true only when the next older row is also a window and the two windows are comparable neighbors. They have the same topic version, their ends are exactly one cadence apart, and their sample kind and acquisition route are equal. The chart draws a line only then.

### Metrics and points

| Metric | Definition | Version | Unit |
| --- | --- | --- | --- |
| Posts (`posts`) | The number of distinct X posts in the captures of one window. The denominator is the number of captures | `window-distinct-posts-v1` | `posts` |
| Controversy inputs (`controversy_inputs`) | The number of distinct posts that the model read for the newest usable [controversy assessment](#bounded-provisional-quality-controversy-assessments) of the window. It is an input and not a finding of controversy | `controversy-input-posts-v1` | `posts` |
| Matched-age likes (`matched_age_likes`) | The median likes of the sample of one window at the configured post age, from the [engagement method](#matched-age-native-engagement). Installed when `[monitoring.engagement]` is configured | `matched-age-engagement-live-page-v1` | `likes` |
| Coded negative share (`coded_negative_share`) | The provisional coded negative share of the detection window of the newest usable [semantic shift assessment](#provisional-semantic-shift-with-a-baseline): 100 × negative / resolved posts. Installed when `[monitoring.semantic_shift]` is configured | `coded-negative-share-shift-live-page-v1` | `percent` |

A metric with no method has the state `unavailable` and the reason `method_not_installed`, and its points are null. This applies to `matched_age_likes` when the engagement owner is unconfigured, and to `coded_negative_share` when the semantic shift owner has no definition.

A point of `coded_negative_share` comes from the newest usable assessment of the window as detection window whose method version and pinned definition equal those of the owner. When a newer assessment of the window lost its support, that newer one gives the point. A usable point with no `coded_sample_below_minimum` and no `coding_unresolved_limit_exceeded` of its detection window has the detection `negative_share` as `value`, the negative posts as `numerator`, the resolved posts as `denominator`, the bound `exact` and the detection input IDs as `support_ids`. Each other point is null with `not_assessed`, `support_unavailable` or `assessment_not_usable`. A model route that is None does not remove the series: its points read the stored rows.

A point of `matched_age_likes` has the median as `value`, the unit `likes`, the bound `exact`, the sample count as `denominator` and the median age of the sample as `measurement_age_seconds`. A window with damage gives `window_unreadable`. A window with a window limitation of the engagement method gives `assessment_not_usable`. `assessment_id` and `comparison` name the newest assessment of the window as detection whose pinned definition equals the configured definition. A point of a live window under `matched-age-engagement-live-page-v1` is a young-age value: the age is an upper bound.

A point has `value`, `unit`, `bound`, `numerator`, `denominator`, `support_ids`, `measurement_age_seconds`, `reason`, `assessment_id`, `method_version` and `comparison`. The bound is `exact` for a complete sample and `lower_bound` for each other sample. A point names at most 200 support IDs, and each one is a capture of its window. A zero is a measured value: the sample has no post that matches. A null value always has one of these reasons: `support_unavailable`, `window_unreadable`, `collection_missing`, `not_assessed`, `assessment_not_usable`, `method_version_unsupported` or `point_unreadable`.

`comparison` gives the state of the saved assessment of the window that belongs to the metric: `not_assessed`, `available`, `not_assessable` or `withheld`. The history makes no comparison of its own.

### Registration of a series

`register(method_key, version, read_points, unit=...)` adds one series when the application starts. The unit is `posts`, `likes` or `percent`, and a declared metric keeps its declared unit. A bad argument, or a key that already has a method, raises `ValueError` and changes nothing.

The function `read_points(moment, topic, window_ids)` gets only the window IDs of the page. It returns `{window_id: registered point}` and does no external I/O. A registered point has exactly these keys: `value`, `unit`, `bound`, `numerator`, `denominator`, `support_ids`, `measurement_age_seconds`, `reason`, `assessment_id` and `comparison`. It has no `method_version`: the history owner adds the registered version. The history owner checks each point. A point of another shape becomes null with `point_unreadable`, and a window with no point becomes `not_assessed`. The call runs in a savepoint. The savepoint rolls back when the function fails and when one of its points has another shape, so nothing that the function wrote stays. No configuration key, query key or form field registers a series.

### Page position

The cursor holds the position, the read time and a digest of the scope and of the history frontier. A new window or a new, unrelated policy does not change it. One known limit comes from the clock resolution: a window that is imported at the same clock value as the read of the cursor counts as covered. If this window is older than the position and names another policy, the read refuses the cursor. The read refuses a cursor of another topic, metric or range. It also refuses a cursor when the source policy of an older window changed or a capture body of an older window is gone. The reason is `invalid_monitoring_cursor`, and the caller starts again at the newest interval.

## Gated periodic live recent X

The shipped CLI exposes these owners through three commands:

- `smi-ingest --config PATH activate-x-topic --topic-key KEY --expected-topic-version N --first-window-end TIME --request-id ID`
- `run-x-due --once`
- `deactivate-x-topic --topic-key KEY`.

Follow the [operator setup and example](user-guide.md#19-configure-separate-periodic-live-x-authority). Explicit migration, topic and source-policy setup, a real X binding and a ceiling come before dispatch. The configured human must have monitoring-operator authority. File and runtime gates and transient credentials remain separate from activation and from actual live authorization.

The facade records activation and deactivation through the configured human. It gives the composed allowed automation to each due selection. It accepts no actor, workspace or worker override. Results show fixed states and reasons, and generated activation, window, operation and occurrence UUIDs. Results omit source records, acquisition receipts, provider handles and arbitrary errors. `not_due`, `busy`, `waiting`, `collected`, `uncertain` and failures remain distinct.

One invocation is one selection pass, never a loop.

Activation request retries keep the identity and the original authority, with `duplicate`. A changed payload causes a conflict. Due invocations can advance to another eligible interval. However, they cannot redispatch an unknown or dispatched interval, even after reconstruction or accounting reconciliation. Deactivation persists the disabled activation that already exists and records its time in `disabled_at`. It does not record the deactivator, cancel an in-flight request or release accounting liability.

A repeated deactivation leaves the activation disabled. Use the public polling read or the topic view of M1 to inspect that state.

`RecentPolling` in `smi_monitoring.polling` extends the same recent evidence owner with **one official X recent-search route**. This route is independent of KB keywords, publications, alerts and campaigns. `MonitoringStore.migrate` installs its additive schema and the shared accounting prerequisites. The installed path is disabled by default. A bounded live probe ran on 2026-12-29 and 2026-12-30, and no live-readiness record exists. The last check of the primary documentation was on **2026-10-28**. See [the route contract](source-integrations.md#gated-official-x-recent-search) and [retained primary-contract evidence](source-integrations.md#retained-primary-contract-evidence).

The public trusted-Python operations are:

- `RecentPolling(recent, config=LiveXConfig(...), workers=frozenset({...}))`: Composes a recent store, the explicitly allowed automation identities and the transient runtime gates. All three flags are false by default, and credentials are absent by default.
- `activate(topic_key, human_operator, expected_topic_version=..., first_window_end=..., request_id=...)`: Records an immutable activation of the exact topic revision, the route and version, the literal query mode and the bounds. Only one activation for each topic can be enabled. The first end is an explicit cadence boundary from the last seven days through the next cadence. The whole requested start must fit the last-seven-days range of the provider. Exact retries reopen the original activation, even after later configuration, policy or time changes. Each topic keeps at most 100 activation records. With `require_runnable=True` (the M1 command MC2) it also refuses an activation whose first interval `run_due` cannot run: it applies the run-time checks at the first possible collection time and refuses an end that already has an attempt in state `dispatched`, `uncertain`, `discarded` or `collected`. The command line and the other Python callers omit this argument.
- `deactivate(topic_key, human_operator, activation_id=None)`: Stops future admissions. With `activation_id` it stops only that activation; when that activation is already disabled, it changes nothing and gives `duplicate`. It cannot cancel a request that is already dispatched or settle its cost. A successor activation explicitly chooses a revision and a first interval. It can skip an unavailable interval without deleting its history.
- `run_due(automation)`: Handles at most one interval that ended at least 30 seconds ago. A periodic caller supplies the cadence: an operator command, or the [continuous runtime](user-guide.md#24-continuous-local-runtime) under its configured automation. This module itself creates no loop. The operation considers at most 50 due topics, in a fair order by last visit, then by original end and key. One topic that waits cannot starve the others. Successfully saved intervals advance by the pinned cadence without a change to the original interval, and there is no unbounded catch-up loop. An edited topic requires an explicit successor activation before dispatch.
- `collected_windows(actor, after=None, limit=1000)` and `next_due(actor)`: Source-free reads for the continuous runtime. The first returns one page `{"windows": [...], "next": [window_end, window_id] | None}` of collected topic, activation, revision, end and window identities, oldest first and strictly after `after`. Each item also has the same-activation collected predecessor with the greatest earlier end (`previous_window_end`, `previous_window_id`). Following `next` until it is `None` visits every collected window, however many exist; `limit` is 1–5000. The second returns the earliest instant at which an enabled activation becomes due, or `None`.
- `read(topic_key, actor)`: Reopens at most 100 source-free activations and the newest 100 attempts, without runtime credentials. Each attempt keeps its exact logical interval, original revision and initiator, current state and reason, dispatched worker, source-free bounded acquisition receipt, and cost and window links. Older logical identities remain authoritative beyond the presentation page. Each topic keeps at most 1000 attempts and windows. The module checks the workspace observation capacity conservatively for the possible selected page before dispatch, and exactly on save.

A session advisory lock coordinates one dispatcher for each topic. All polling mutations, monetary admission and recent effects join short transactions on that actual ownership connection. No transaction spans HTTPS. Lost ownership cannot reconnect and commit a stale response.

The public recent `prepare_collection_in_transaction` port pins the configuration. It validates the policy and the limits at these times:

- immediately before admission
- again after shared-cost contention, through its dispatch guard
- before the public `save_collection_in_transaction` commit.

If policy changes, deactivation or topic edits occur after dispatch, the module discards the transient response, but it does not release its charge commitment. The recent and ingestion owners keep the native withdrawal and the promoted-copy inheritance that already exist.

Each attempt permits **one request**, **10 returned posts**, **2048 encoded URL bytes**, and **less than 65536 response-body bytes**. The route rejects a response at the exact cap. Each incremental read is at most 4096 bytes. The route checks a **20-second acceptance deadline** before and after body reads and after the response headers. Each blocking socket operation has a **15-second timeout**. A read that starts near the deadline can return later, so this is not a strict 20-second cancellation guarantee.

The route rejects responses after the deadline, and the uncertainty keeps the one-use identity. After the route gets the current policy locks, it checks a separate 20-second deadline from response to save. No redirects, pagination calls, expansions, retries, fallback route or additional source research occur.

The `meta.next_token` of the provider shows that more uncollected pages exist. It gives no authority to fetch them. The module keeps the original publication time, and the original capture and metric measurement times remain unknown. The stable response-attempt identity separates different actual retrievals. It does not use the local retrieval time as a source timestamp or as proof of freshness. Metrics map only likes, reposts and replies, with their source definitions, and unsupported views remain missing.

The live probe of **2026-12-29 and 2026-12-30** collected 11 windows of 120 minutes, with at most 10 posts for each window. These facts were observed in this sample, and the provider does not guarantee them:

- 4 of 11 windows were saturated: 4 of 4 for a broad word and 0 of 7 for a narrow phrase.
- The ten posts of a window for the broad word covered only its last 26 to 41 minutes.
- The receipt time was 14.7 to 18.4 hours after the publication time, because the windows were in the past.

The probe agrees with decision W02: the receipt time is only an upper bound, a page with no next token is a complete sample for the literal query, and a saturated page supports only a lower bound. The recommendation of the probe for the depth is the installed default: a shorter cadence within the configured cost, and the display of a saturated page as a lower bound. Each activation of the probe has its recorded deactivation.

Every live page has partial or unknown market coverage. Local literal query and half-open publication-window eligibility still apply. This route adds no anomaly method. The live-page method versions in [the volume section](#configured-quantitative-volume-assessments) and [the controversy section](#bounded-provisional-quality-controversy-assessments) assess live pages. Decision W02 is accepted. The review application and the local runtime construct the volume and controversy owners with `distinct-post-volume-live-page-v1` and `bounded-quality-controversy-live-page-v1`. Assessments that already exist keep their pinned method version and outcome. The review application constructs the semantic shift owner with `coded-negative-share-shift-live-page-v1`; the receipt-time rules of W02 do not apply to it because it uses no metric. Window reads show the saturation and the receipt-time upper bound of each live page ([Reopen and lifecycle](#reopen-and-lifecycle)).

Each HTTP attempt reserves ten declared post units through the persisted `x-recent-search` cost binding. The operator must supply these values:

- provider `x`
- service `recent-search`
- a provider-reported basis
- `declared-post-bound` units
- the exact rate, version, currency and period
- a shared ceiling (the maximum permitted spend).

The module never takes default rates from documentation. The returned post count is not a final bill, and each response keeps `awaiting_final_measurement`. Pending, ambiguous or invalid responses, lost sessions and discarded responses keep their original liability. Such attempts never redispatch, even after final reconciliation (see [Cost reconciliation](../GLOSSARY.md)).

If the gate is restored, refused pre-dispatch work can retry with its same identity. Final accounting and meter recovery use the [cost contract](costs.md#official-x-recent-search-commitments) that already exists.

The live probe had its own authorization, for its 12 requests only. For other use, these items remain **unmet external runtime prerequisites**:

- a credential
- the current commercial bounds and rates
- the source-use, display and storage clearance
- the applicable deletion and update compliance
- an explicit operation authorization.

Local fake-HTTP and PostgreSQL checks establish only gated software behavior. The checks and the live probe make no claim of live readiness, policy approval, complete coverage or human usefulness.

Source request admission also locks one route cooldown that is shared across **all workspaces in this installed PostgreSQL schema**. Dispatches are at least two seconds apart. This conservatively limits this installation to 450 requests per rolling 15 minutes. A cooldown refusal occurs before HTTP and commits no monetary liability. The same refused identity can retry after the trusted UTC time passes.

Valid, bounded remaining/reset metadata from the provider can make the delay longer. A 429 causes a delay of at least 15 minutes, and optionally a longer delay for a bounded Retry-After or reset value. The cooldown cannot coordinate other installations, schemas or databases, or external use of a shared app credential. Thus the actual remaining app quota can be lower. Such errors stay uncertain and never grant a retry of the same attempt.

Retained controversy alerts (`kind=semantic`) support the separate [operational quality packet](evaluation.md#operational-result-review-packets) journey through their public transactional reader that already exists. This journey keeps all original inputs, including unresolved positions, within the current policy and retention checks. Review adds no authority for detection, research, acquisition or verified controversy. A semantic shift alert has no operational review packet.

**Continuous runtime polling and volume.** The `polling` component of `smi-runtime` calls `RecentPolling.run_due` with the runtime automation, at most `runtime.tick.max_polls` times in each tick and never after `runtime.tick.max_seconds`. The composition adds the runtime automation to the `workers` of that polling owner, beside the existing worker. The runtime collects recent X windows only through `run_due`. When a live gate is absent, `run_due` returns `waiting` with the installed gate reason, for example `live_x_disabled`, and collects nothing. A simulated `x_recent` route therefore gives no runtime window. Activation, deactivation, topic edits and policies stay with the human operator. A deactivated topic gets no new poll occurrence. A dispatched or uncertain occurrence never gets another request.

The `volume` component registers volume detection by exact windows and method version. On each tick it follows every page of `RecentPolling.collected_windows`, so the number of saved windows does not hide any pair. For each collected window D it looks for the baseline B: the collected window of the same topic and the same activation whose end is the end of D minus the cadence of the pinned topic revision. A window of an earlier activation is never a baseline. For each pair that has no result for the request ID `runtime-volume:<method>:<D>:<B>`, it calls `QuantitativeAlerts.detect(D, B, automation, request_id=...)`, in order of the end of D and then its ID, and it stops at `runtime.tick.max_seconds`. The method is `distinct-post-volume-live-page-v1`. After the change from `distinct-post-volume-v1`, each collected pair of one activation that has only a version 1 result gets one new assessment. Without B it makes no call. A window collected in that tick without B gives the component reason `volume_baseline_unavailable`. A repeated call reopens the same assessment. A window that a process saved just before it died gets its call in a later tick. No runtime table records volume work.

`QuantitativeAlerts(..., automations=frozenset({...}))` lets trusted composition name the automation that may call `detect`. Every other caller still needs the human monitoring operator. `QuantitativeAlerts.requested(request_ids, actor)` returns which of the given request IDs already have an assessment.

The `engagement` component runs after `volume` and assesses engagement by exact windows and method version. It follows every page of `RecentPolling.collected_windows` itself and reads the cadence through `RecentMonitoring.read_topic`, so it does not need the `volume` component. A collected window D has the baseline B when B is the previous collected window of the same activation and the end of B is the end of D minus the cadence of the topic revision of D. A cadence that is not an integer from 1 to 1,440 minutes gives no pair. A window collected in that tick without B gives the wait reason `engagement_baseline_unavailable`. For each pair that has no result for the request ID `runtime-engagement:<method>:<D>:<B>`, the component calls `EngagementAlerts.assess(D, B, automation, request_id=...)`. The method is `matched-age-engagement-live-page-v1`. `EngagementAlerts.requested(request_ids, actor)` returns which request IDs already have an assessment. An exception from one `assess` call fails only that item: the reason is the owner code when it is in `STORED_REASONS`, otherwise `runtime_item_failed`. The process does not call that detection window again, and the other items and components of the tick run. Two runtime processes, or a restart between the call and the commit, give one assessment and at most one alert. `EngagementAlerts(..., automations=frozenset({...}))` lets trusted composition name the runtime automation.

