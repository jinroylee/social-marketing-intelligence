# Source integrations and readiness

This document describes the implemented acquisition capabilities. It also describes the evidence that the [operational requirements](functional-requirements.md) still need. When an operator enables an integration, the operator must verify the availability and the pricing of the source or provider. Adapter code or a past successful request does not guarantee current access, cost or coverage.

## Implemented routes

| Route | Supported input and result | Important boundary |
| --- | --- | --- |
| Offline snapshot | Import the frozen sample, with exact observation and derivation membership and with the preserved capture times | Supports reproducible downstream development. No live discovery and no fresh source measurement |
| Offline keyword JSON | A deterministic caption query over a pinned synthetic corpus. The query must match all terms, and it has an exact subject and a half-open publication window. A caption is the text that the author publishes with a social media post (an item of content that an account publishes) | Bounded local pages. They go through configured schedule tasks, campaign tasks or approved tasks, and then through normal ingestion and publication. A campaign is an internal plan to promote a brand or product through creators (see the [glossary](../GLOSSARY.md)). Keeps the original capture, the missingness and the lineage of the query and selection. No claim of provider readiness or of a complete market |
| Bright Data TikTok keyword | One authorized keyword query, at most one returned post, gated HTTPS and resume of the snapshot that the source owns | Disabled by default. Unknown capture times and unknown final charges stay unknown. The software tests use simulated HTTP. One [bounded live probe](#bounded-live-tiktok-keyword-discovery) ran on 2026-12-29 and 2026-12-30. Schedules need [explicit recorded operator activation](tasks.md#recorded-live-keyword-schedule-activation) and the current runtime and spending gates |
| TikTok public web | Collect explicitly supplied references and interpret the available source fields in `web:public` | Challenges (anti-bot check pages) and partial coverage are explicit. Success for a selected post does not establish complete profiles or a complete history. A profile is the public account data of a creator, that is, a person or organization that publishes content |
| TikTok oEmbed | Resolve supplied video and profile references as bounded observations of availability and operation | Not a retained feed of creator history or of engagement (the reactions of users to content, for example likes, comments and shares). The system infers no canonical post or account facts from the embed response |
| Bright Data TikTok | Collect a supplied creator profile and the requested posts in `tiktok:public`, with bounded polling and resume of the provider snapshot | Collection of a supplied profile. Not arbitrary discovery of keywords or creators, and not an application job queue |
| X | Bounded synthetic local JSON route | Implemented: separate storage for topics, windows and recent observations, a policy-aware timeline, one configured comparable-window volume method, one provisional metered quality-controversy method (for a public dispute about the quality of a product), and retained distinct local alerts and notifications. These have bounded investigations of existing-KB context and explicit normal ingestion and publication of selected captures. Installed: gated official recent-X polling software, with explicit activation. One [bounded live probe](#gated-official-x-recent-search) ran on 2026-12-29 and 2026-12-30, and live readiness stays open. Installed (S24): one provisional metered semantic shift method that compares a detection window with a comparable baseline window. Future work: richer explanation. See [monitoring](monitoring.md#bounded-offline-recent-x-evidence) |

See the [local source commands](user-guide.md#243-direct-live-adapters-and-queued-live-keywordprofile-work), the [adapter code](../src/smi_ingestion/adapters/registry.py) and the [evidence contracts](evidence-sets.md). The examples under `examples/live/` are explicit network operations. The default snapshot workflow is offline. Load credentials from the local configuration. Do not print or commit them. Existing credentials do not authorize more source calls by themselves, and they do not prove source-use clearance (permission under the source terms to use the data).

## Source capability registry

The module `smi_ingestion.adapters.capabilities` has one entry for each installed route. The registry version is `source-capabilities-v1`. An entry states the facts of the installed software only. It does not state access, permission or activation. The entry digest is the SHA-256 of the canonical JSON of the material entry values. A change of the label text is not material. Each other change of an entry value, or of the registry version, is material.

| Route | Operations | Native namespace | `captured_at` | Task integration | `acquires_task_records` |
| --- | --- | --- | --- | --- | --- |
| `fixture-json` | `reference_lookup` | `fixture:public` | `source_record` | `task_supplied_reference` | `true` |
| `fixture-html` | `reference_lookup` | `fixture:public` | `source_record` | `not_task_integrated` | `false` |
| `snapshot-json` | `snapshot_import` | `web:public` | `source_record` | `not_task_integrated` | `false` |
| `offline-keyword-json` | `keyword_discovery` | `offline-keyword:public` | `source_record` | `task_discovery` | `true` |
| `brightdata-tiktok-keyword` | `keyword_discovery` | `brightdata:tiktok-posts` | `unknown` | `task_discovery` | `true` |
| `brightdata-tiktok` | `profile_lookup` | `tiktok:public` | `retrieval_clock` | `not_task_integrated` | `false` |
| `brightdata-tiktok-profile` | `profile_field_supplement` | `tiktok:public` | `unknown` | `task_supplementation` | `true` |
| `brightdata-tiktok-detail` | `profile_field_supplement` | `tiktok:public` | `unknown` | `task_supplementation` | `true` |
| `tiktok-oembed` | `reference_lookup` | none (no entity) | `retrieval_clock` | `not_task_integrated`: existing for supplied references, not task-integrated | `false` |
| `tiktok-web` | `reference_lookup` | `web:public` | `retrieval_clock` | `not_task_integrated`: existing for supplied references, not task-integrated | `false` |
| `x-recent-search` | `recent_search` | `public` (platform `x`) | `unknown` | `monitoring` | `false` |
| `monitoring-x` | `capture_promotion` | `public` (platform `x`) | `source_record` | `monitoring` | `false` |

- The TikTok oEmbed and TikTok public web adapters are existing for supplied references, not task-integrated. Only `offline-keyword-json` and `brightdata-tiktok-keyword` do keyword discovery. A reference, profile or URL lookup is not keyword discovery.
- `source_record` means the capture time of the source record. A record without a capture time has a null capture time, and it cannot establish freshness.
- Equal handles or equal native numbers in two namespaces are not the same identity. The system never infers namespace equality across routes.
- A discovery task with a [selection policy](tasks.md#bounded-selection-policy) records one omission reason for each sample record that it does not collect: `outside_query_scope`, `not_collected_run_limit` or `not_collected_run_failed`. The task read reports the selection with one of six statuses: `recorded`, `not_started`, `source_response_order`, `not_applicable` (a supplied-reference task), `legacy_unrecorded` or `unreadable`.
- `IngestedEvidence.rank_inputs` returns rank inputs only with the explicit opt-in `include_synthetic=True` for synthetic observations. Offline keyword results are synthetic, so a read of their rank inputs needs the opt-in.
- Each entry also states its fields, unavailable fields, metrics, fixed limits and policy basis. `GET /api/v1/source-capabilities` returns all of them (see [the source capability reads](local-review.md#source-capability-reads)).

### Readiness facets

Each route read has five separate readiness facets. One facet does not change another facet.

The routes `brightdata-tiktok-profile` and `brightdata-tiktok-detail` share the configuration `brightdata_profile`. Their facets follow the configured policy only. When the operator configures an installed kind of `brightdata-tiktok-detail`, this route has the facets of `brightdata_profile`, and `brightdata-tiktok-profile` shows `not_configured`, `unrecorded` and `not_applicable`. With each other policy, and with no policy, the two routes change places. A task with an older pinned policy can still use the other route.

| Facet | Values |
| --- | --- |
| `installed` | `true` for every registry route |
| `configuration` | The S02 `state` of `x_recent`, `brightdata_keyword` and `brightdata_profile` (the last one for the configured detail route) (`disabled`, `uninstalled`, `blocked`, `local_prerequisites_satisfied`). `configured` or `not_configured` for `offline-keyword-json` and `fixture-json` (an `[offline].manifest` path is set or not set). `not_configurable` for the other routes |
| `permission` | `recorded` or `denied` for a provider-mode route (operation and source-use authorization). `not_applicable` for simulated and offline routes. `unrecorded` for routes that have no configuration |
| `access` | `unknown` for each provider-mode route, `not_applicable` for other routes. No build value is `verified` |
| `activation` | `activated` or `not_activated` from the trusted runtime switch of a provider-mode route. `not_applicable` for other routes |

The read also returns `missing_prerequisites` and `manifest_check`. For the two manifest routes, `manifest_check` is `at_task_admission`: the read does not open the manifest file, and the task owner checks the file when it admits a task. Every read calls the same readiness reader as `GET /readiness`, so the facets show the current prerequisites. The read contains no credential, environment variable name, provider dataset or snapshot ID, endpoint path, manifest path, cost scope ID, keyword count or day allowance.

The optional pilot key `[sources].capability_registry` names the expected registry version. A configuration without the key starts with no version check. A value other than `source-capabilities-v1` stops startup with `capability_registry_mismatch`.

## Durable collection progress

`IngestionRunner.resume(run_id, on_commit=...)` gives notifications of evidence commits and canonical commits. `inspect(run_id)` reads counts. It does no I/O and does not advance the state. `CollectedBatch` supports a wait with no observation, with an opaque checkpoint and the actual request attempts. A pending wait promises a safe resume from the checkpoint. An ambiguous operation stays blocked and does not issue the collection again. The saved checkpoint, the reason for the wait and the request usage commit together.

The [task worker](tasks.md) uses this contract with simulated fixture I/O and with the explicitly gated keyword route below. The local verification of the live route behavior uses simulated HTTP. The actual source operation needs its own authorization.

## Retained Bright Data verification evidence

The [redacted API and ingestion receipt](../.scratch/brightdata-source-readiness/api-retry-2026-10-12T092701Z.json) records a successful bounded check of a profile and its posts. Two synchronous HTTP 200 responses produced one account and ten posts. Offline mapper replay resolved their identities and author links. The receipt is a record of operational verification. It is not a current check of service health, and it is not a completed discovery benchmark.

The mapper supports the current and the legacy identity fields of the provider. It rejects author IDs that conflict. Keep native IDs separate from handles (the user names that a platform shows, which can change). Keep the source namespaces. Do not merge Bright Data accounts or metrics with public-web accounts or metrics unless supported rules for equivalence and comparability exist.

The receipt does not establish these items:

- a complete history of the latest posts
- freshness on repeated collection
- coverage of more creators
- the actual consumption of credits (the units of account balance that the provider deducts for usage)
- monetary charges.

These gaps stay relevant to progressive acquisition and to spending control.

### Agent tools and the route boundary

An agent can start acquisition work only through the in-process [agent tools](local-review.md#internal-agent-tools) (`smi_review.tools.AgentTools`, S14). No `/api/v1` route serves a tool, and no tool calls a source or a provider. A tool calls the task owner, and the task owner sends the work to the routes above through the normal task, ingestion and publication path:

- `enrichment.propose` saves a proposal only for the scope that the human requester supplied. Each scope value must be equal to the value that the human entered. The save grants no approval and starts no task.
- An agent cannot approve. The name `proposal.approve` is human-only and gives `human_action_required`. Only a configured human approves, on the A1 screen or with the CLI.
- `enrichment.submit` needs a saved human approval of the exact scope digest. It submits through `AcquisitionTasks.submit_approved` with the agent as the initiator. One approval admits at most one task.

The route, the limits and the cost admission come from the saved proposal and the operator configuration. Text from an agent, a model or a source cannot change them.

## Operational work still required

- Record the live readiness of the keyword route below. The probe of 2026-12-29 and 2026-12-30 gave a bounded live receipt of `brightdata-tiktok-keyword:v2`, with its own authorization and with one published post. The probe, the contract from the primary documentation and the local simulated software checks do not establish current live readiness. Receipts for supplied references stay separate.
- Measure successful and failed requests, returned records, timestamps, missingness, repeat behavior and usable KB updates. HTTP success from the provider alone is not complete evidence or relevant evidence.
- Configure the installed shared admission and reconciliation controls with the applicable current rates (the price for each unit), currency, period and ceilings. Where the system can derive it, get evidence of the actual billable units (the units for which the provider charges) and of the charges. Keep the portions with unknown cost as forecast-only. Bounds for each request are not monetary enforcement.
- The offline keyword route has [explicit capture-based avoidance](tasks.md#capture-based-discovery-avoidance), an exact history of queries and retrievals, and a processing context that an operator can configure. The selected live route keeps capture times as unknown and cannot certify freshness. In the probe of 2026-12-29 and 2026-12-30, the live behavior of `brightdata-tiktok-keyword:v2` was observed for one published post. The stop rule based on expected information value stays unverified. The one optional nickname fill has an explicit policy for value and stopping. A nickname is the display name of a TikTok account. General orchestration based on marginal value and an automatic provider fallback stay future work.
- More source routes must compose the installed durable task authorization, ingestion and KB publication. The assistant cannot use new raw fetch results before publication. X anomaly investigation cannot start external searches.
- Keep the policy, provenance, coverage and source-specific metric semantics through the normal KB path and through the lightweight path for monitoring and alerts. Source permissions and technical access are separate concerns for configuration and validation.

Do not make a full profile or a full history a prerequisite for recommendations (ranked lists of creator accounts for a campaign) again. A stable account identity and one permitted, ingested supporting observation satisfy the accepted minimum admission rule. More evidence improves the assessment. It can trigger enrichment, but it does not make each incomplete account invalid.

## Bounded live TikTok keyword discovery

The installed software supports `brightdata-tiktok-keyword`. Its scope is:

- one explicitly approved on-demand query
- one provider
- TikTok only
- at most **one returned post**.

It uses these fixed values:

- the Bright Data TikTok Posts dataset `gd_lu702nij2f790tmv9h`
- `POST /datasets/v3/scrape?type=discover_new&discover_by=keyword&format=json&include_errors=true`
- Bearer authentication
- `{input:[{search_keyword:QUERY,num_of_posts:1}],limit_per_input:1}`.

A review verified the primary documentation on **2026-10-23**: [individual schema](https://docs.brightdata.com/scrapers/gd_lu702nij2f790tmv9h.json), [sync request/status/bounds](https://docs.brightdata.com/api-reference/scrapers/synchronous-requests.md), [async parameters](https://docs.brightdata.com/api-reference/rest-api/scraper/asynchronous-requests.md), [progress](https://docs.brightdata.com/api-reference/scrapers/management-apis/monitor-progress.md), [download](https://docs.brightdata.com/api-reference/scrapers/delivery-apis/download-snapshot.md), [billing/schema distinctions](https://docs.brightdata.com/products/scrapers/scrapers-library/faqs.md). A live probe of 2026-12-29 returned five rows. It published no post, because the earlier mapper version, `brightdata-tiktok-keyword:v1`, compared the display name of the creator with the handle in the URL. The charges of the probe are not known.

The complete probe of **2026-12-29 and 2026-12-30** used 52 requests. These facts were observed in this sample, and the provider does not guarantee them:

- Ten tasks finished, with one returned row for each task. The rows have nine different posts and the regions JP, KR and US.
- Four rows matched the approved scope. Six rows were outside the scope: five because a word of the query was not in the caption, and one because its publication date was before the approved window.
- The earlier mapper refused three of the four matching rows. After the change to `brightdata-tiktok-keyword:v2`, the repeated task published its post. The probe published no other post with `brightdata-tiktok-keyword:v2`.
- One task used 3 to 10 requests. The two tasks that ran completely with the delay of 30 seconds used 3 and 4 requests and took less than 4 minutes each.
- `account_id` had the handle and `profile_username` had the display name in 10 of 10 rows.
- These fields had a value in 10 of 10 rows: `post_id`, `profile_id`, `description`, `create_time`, `url`, `play_count`, `digg_count`, `comment_count`, `collect_count`, `share_count`, `num_share_count`, `profile_followers` and `region`. The hashtags had a value in 8 rows and the video duration in 6 rows.
- No row had a capture time.

No invoice was read, thus the final charges are unknown. The sample does not show market coverage, usefulness or a permission for more calls.

A 200 response supplies bounded JSON records. A 202 response after the documented 60-second synchronous wait supplies an opaque snapshot handle. The transport has these limits:

- a finite socket timeout of 75 seconds
- a body ceiling of 8192 bytes
- a response ceiling of 65536 bytes. As a conservative rule, the transport rejects a response that is exactly at the cap.

One worker invocation makes at most one HTTP request. Persisted source checkpoints own the handle, phase, step and not-before time. Validated Retry-After seconds of a pending reply control the time of the next request. If Retry-After is absent, the delay is 30 seconds before a progress request and 10 seconds before a new download request. A `ready` reply does not use Retry-After: the download can start immediately. A task that has no request left while the snapshot is pending ends with no result, and its cost commitments stay.

A ready status permits the download of the existing snapshot. A documented download 202 (not ready/building) keeps the same download phase and has the delay of a download request. A failed or canceled status is a terminal source failure. These conditions keep the uncertainty and do not send another POST: an unknown or mismatched status, malformed or oversized output, HTTP errors and lost responses. There is no redirect, retry, poll loop, rerun, fallback provider or background daemon. The response bytes of a response with no observation consume the original cumulative run budget.

The keyword schema lists only the URL and the discovery-input output. Normal discovery can continue to the collection of full pages. Separate documentation describes the optional full fields of that collection. Results with only a URL fail accurately and show the missing fields explicitly.

Publication needs all of these conditions:

- a valid numeric `post_id` and `profile_id`
- an HTTPS TikTok URL with the form `/@<handle>/video/<post_id>` or `/@<handle>/photo/<post_id>`
- a returned `account_id` that equals the handle in this URL, with the same letter case. The provider field `profile_username` is the display name of the creator, and the system does not compare it. A row with no `account_id` can be published. Its handle then shows as not returned
- a caption and a creation time that the system can assess
- local eligibility: the caption contains all terms, and the time is in the half-open approved window
- the normal canonical rules
- the current policy.

Valid rows that are out of scope count as returned, but they give no usable update. Approved subject IDs identify the investigation context. They do not assert a product relationship. Canonical identities use `brightdata:tiktok-posts`. The numeric `play_count`, `digg_count`, `comment_count` and `collect_count` keep their distinct provider definitions. Handles are never native account IDs. Invalid or conflicting rows fail, and the system invents no facts.

The original capture timestamps and the metric measurement timestamps are unknown, because the documented schema does not guarantee them. The retrieval time is separate metadata. The existing exact history of queries and context records the mapper and the processing revision at the time of the decision. The derivation records the mapper that made the values. The two differ when the system decided the task before an upgrade of the mapper and mapped the row after it. Unknown capture times prevent the avoidance of a fresh retrieval. Unchanged valid responses can still produce an honest result with no new publication. Historical task receipts and exact prepared support recover before the system needs the missing source inputs or runtime credentials.

The runtime defaults disable this route. Exact approval of a proposal does not supply any of these items:

- enablement of the process or server
- authorization for live operation
- authorization for source use
- a credential
- the current policy
- a persisted cost binding on the provider basis
- a shared ceiling.

The review server needs `--enable-live-discovery` before it accepts this configured route. The server only acknowledges tasks. The separate worker needs the `LiveDiscoveryConfig` gates or the explicit `run-live-discovery-task` CLI flags, and the transient `BRIGHT_DATA_API_TOKEN`. The source policy can independently deny, expire or revoke use.

Registered schedules are offline by default. They need [explicit recorded operator activation](tasks.md#recorded-live-keyword-schedule-activation) of this exact route. The enablement of the process alone grants no schedule authority.

Before I/O, each HTTP attempt gets one shared, configured reservation of declared units on its task execution transaction. A reservation holds a part of the spending allowance before the final charge is known. The scope needs:

- the provider `brightdata`
- the service `tiktok-keyword`
- the provider-reported basis
- the unit `declared-record-bound`
- explicit rates, period, currency and ceiling.

The system never uses default values for rates and invoice charges. The count of delivered records does not prove the final charges. All source attempts keep their dispatched commitments (the amounts that the system expects to owe for dispatched calls) and their state that waits for the final measurement. An explicit final reconciliation on the provider basis can settle exact liabilities (the amounts owed), including final evidence of zero. It does not restore missing responses and does not grant a dispatch.

The result cap is not a verified cap on commercial charges. The billing lag (the delay between the usage and the bill from the provider) and a guarantee of zero overshoot (no spend above the ceiling) stay unknown. [ADR 0014](adr/0014-live-discovery-response-and-billing-identity.md) records this trade-off.

All implementation verification uses simulated HTTP and an isolated local PostgreSQL. The authorization of the live probe was for its own requests only. For other use, these items stay **unmet external runtime prerequisites**: an actual credential, source-use clearance, operation authorization, and current commercial bounds and rates. Software tests and the probe do not establish service readiness, market completeness, language quality or usefulness for marketers (the end users who plan the promotion of brands and products).

The route has two mapper versions, and they read the handle from different provider fields:

- `brightdata-tiktok-keyword:v2` is the installed mapper. It reads the handle from `account_id`.
- `brightdata-tiktok-keyword:v1` is the earlier mapper. It read the handle from `profile_username`, and it refused a row when the display name was not equal to the handle in the URL.

The results of v1 keep their values and their version. The system does not map a refused v1 row again. A new task can collect the post again, and v2 then maps it. An equal post that v1 published can thus be published one more time under v2.

## Profile-only nickname supplementation

The nickname kind of the optional task extension (route `brightdata-tiktok-profile`) uses the existing TikTok Profiles dataset `gd_l1villgoiiidt09ci` one time. It uses the dataset for one exact profile URL and native ID that a human approved, after the primary keyword evidence corroborates the target. A review verified the primary documentation on **2026-10-27**:

- The [profile schema](https://docs.brightdata.com/scrapers/gd_l1villgoiiidt09ci.json) supplies `id`, `account_id`, `url` and `nickname`.
- The [synchronous API](https://docs.brightdata.com/api-reference/scrapers/synchronous-requests.md) documents requests with one input, the filter for output fields and the semantics of 200 and 202.

Historical profile receipts do not establish current keyword readiness, permission for source use or billing.

`BrightDataTransport.fetch_profile_field` sends one request with these properties:

- only `id|account_id|url|nickname` in the `custom_output_fields` of an object body
- one URL input
- `limit_per_input=1`
- Bearer HTTPS to a fixed host
- the strict remaining cap on response bytes from the parent.

The nickname request does not call the posts dataset. `BrightDataProfileFieldCollector` keeps the actual source response and the retrieval time. `BrightDataNicknameMapper` verifies the exact URL and the stable native identity. It maps only `nickname` under `tiktok:public`, with no metrics.

The transport requests the provider output filter, but it does not assume that the filter is always correct. The original capture time and the source as-of time stay unknown. Source-specific identities and the existing primary metric definitions stay separate. The equivalence of accounts is not established.

This operation is the detail step of an [acquisition plan](tasks.md#acquisition-plans). These items control it: the optional policy that the task owns, the exact approval, the runtime profile authorization, the shared deferred cost binding and the original run limits. See [the complete task contract](tasks.md#one-missing-profile-nickname). If the response is 202, the operation stops as pending and not resumed. It does not poll.

## Profile counts and post history

The route `brightdata-tiktok-detail` collects one of two detail kinds for one approved profile (S28). `BrightDataTransport.fetch_detail` sends one request to the fixed host with one URL input, `format=json`, `include_errors=true` and an output filter:

| Kind | Dataset | Requested names |
| --- | --- | --- |
| `profile_metrics` | TikTok Profiles, `gd_l1villgoiiidt09ci`, one record | `id`, `account_id`, `url`, `followers`, `following`, `likes`, `videos_count` |
| `post_history` | TikTok Posts, `gd_m7n5v2gq296pex2f5m`, up to 10 records in `num_of_posts` and `limit_per_input` | `post_id`, `profile_id`, `profile_url`, `url`, `create_time`, `play_count`, `digg_count`, `comment_count`, `share_count`, `collect_count` |

The names come from the existing direct adapter and from the retained receipts of its two datasets. The behavior of the output filter and of `num_of_posts` together is not verified against the provider. The live probe of 2026-12-29 and 2026-12-30 did not call these two datasets. It saw `play_count`, `digg_count`, `comment_count`, `collect_count` and `share_count` in 10 of 10 rows of the keyword dataset, which does not show the coverage of these two. The byte bound is the smaller of 262,144 and the remaining bytes of the run. The transport follows no redirect.

`BrightDataDetailCollector` returns at most one observation for the whole response. The response is stored as received under the source policy, also when it has a key that was not requested. The retrieval time is recorded, and the capture time is unknown. An empty list of posts gives no observation. The collector does not poll and does not resume a snapshot.

`BrightDataDetailMapper` makes facts only from the requested names, and only in `tiktok:public`. The metrics keep their installed definitions, for example `brightdata.followers.v1`. The facts of a post are `author_account`, `post_url`, `published_at` and its five metrics. A count that is absent is not returned, and a count that is not a number is unavailable. Neither is a zero. A handle alone identifies no account. An integer that is too long or a container that is too deep causes a refusal only under a key that the mapper uses. When one JSON object has a key two times, the last value counts.

A row with a provider error, another profile, another author or a repeated post ID stays unresolved with one reason. A response with one or more rows and no mapped record, or with more rows than the record bound, is refused as a whole. An empty list is refused for `profile_metrics`. For `post_history`, an empty list completes the step with `field_still_unknown`, and it does not show that the account has no posts. The posts are not a complete history of the account.

`tiktok-web`, `tiktok-oembed` and the direct `brightdata-tiktok` adapter do not change and are not task-integrated. Actual credentials, source-use permission, the final charges and a live receipt stay unmet external prerequisites. See [the task contract](tasks.md#other-detail-kinds).

If the identity or the schema is not valid, the response reaches the byte bound, HTTP fails, the payload cannot be saved or the transport is ambiguous, the operation stops. It does not use a fallback and does not issue the request again. The final billing stays unknown. The oEmbed adapter stays reference-only. It is not a retained profile capability. This document claims no actual receipt from a supplementary source and no validation of quality by marketers.

## Gated official X recent search

The installed software supports `x-recent-search`. It uses:

- `GET https://api.x.com/2/tweets/search/recent` to a fixed host, with Bearer authentication
- one literal-phrase query
- an explicit start and end
- `max_results=10`, `sort_order=recency` and `post.fields=created_at,public_metrics`
- no expansions.

The **2026-10-28** [endpoint/OpenAPI reference](https://docs.x.com/x-api/posts/search-recent-posts) names `post.fields`. Its [quickstart](https://docs.x.com/x-api/posts/search/quickstart/recent-search) still shows `tweet.fields`. The software selects the current reference. The provider accepted this request in the live probe of 2026-12-29 and 2026-12-30. These items are dated observations, not a guarantee of current acceptance by the provider. The index below lists the retained primary captures.

The dated [rate-limit reference](https://docs.x.com/x-api/fundamentals/rate-limits) states 450 app requests per 15 minutes, 10–100 results and 512 characters for an ordinary query. The endpoint/OpenAPI schema separately allows 4096. The software selects a smaller local bound. It does not use that difference as more authority.

The installed route uses one page of ten records, a smaller literal query of 200 characters and a cap of 2048 bytes on the encoded URL. The whole start time must stay within seven days. The route waits at least 30 seconds after a cadence boundary. The route validates `data`/`meta.result_count`, numeric native IDs, and bounded text and public metrics (the counts that X shows for each post).

The current `repost_count`, `like_count` and `reply_count` map directly. The route does not substitute the legacy name `retweet_count`. It does not relabel `impression_count` (the count of times that a post was shown) as the distinct, unsupported `view_count`. An empty `meta.result_count=0` is valid. Missing source fields stay unknown. The response gives no measurement time for the public metrics. The [engagement method](monitoring.md#matched-age-native-engagement) therefore uses the receipt time `metrics_retrieved_at` of the window as an upper bound of the measurement time under `matched-age-engagement-live-page-v1`. The post age is then an upper bound, and the result has the label `young_age` (young-age engagement).

The live probe of **2026-12-29 and 2026-12-30** used 12 requests. One request ended with HTTP 402 before the account had credit, and 11 windows were collected. These facts were observed in this sample of 40 posts, and the provider does not guarantee them:

- Like, repost and reply counts were present in 40 of 40 posts.
- No post had a capture time, a measurement time of its metrics or a view count.

The probe did not call the counts endpoint. See [the windows of the probe](monitoring.md#gated-periodic-live-recent-x) for the saturation and the ages.

`next_token` marks pagination that the route did not collect. The route never keeps or follows it. These conditions keep the uncertainty and do not send another request: a pending status, an HTTP, redirect or transport error, malformed data, bytes at the exact cap or above it, extra records and failures because the deadline elapsed. See [all operational bounds](monitoring.md#gated-periodic-live-recent-x).

The dated [pricing page](https://docs.x.com/x-api/getting-started/pricing) describes resource-based pricing for Post reads, configured controls for credit and spending, and soft deduplication for each UTC day. The software does not install a commercial rate (a real price from the provider, not a synthetic test value). It does not assume that repeated resources are free. It does not infer a final invoice from returned posts. Shared declared commitments and the explicit final reconciliation with the provider follow [the cost contract](costs.md#official-x-recent-search-commitments).

The [Developer Policy](https://docs.x.com/developer-terms/policy) sets obligations for permitted use, display, redistribution, current state and deletion. These obligations include fast removal where applicable, within 24 hours of notice. Its restrictions on benchmarks of X performance do not establish permission for the intended market-analysis use of this product (the study of activity in a market). Technical access alone proves no license and no clearance for display or storage. No automatic compliance feed from the provider and no refresh of the current display is installed.

An operator must establish the applicable authorization and compliance before the operator enables the route. The source policy stays an independent current gate. The existing withdrawal and retention propagate to the selected published copies. The live probe is a receipt for its 12 requests only, and no invoice was read. This document claims no actual charges, no service readiness and no permission approval.

## Content-free ingestion lineage

`IngestedEvidence.run_lineage(run_id, actor, include_synthetic=False)` reads the committed source history of one workspace for [task lineage](tasks.md#read-only-task-pipeline-lineage). It returns these items, with truncation flags:

- the run status and the input completion
- the cumulative requests, bytes and records
- the full counts of observation states and of issues
- at most 100 observation identities and the 20 newest derivations for each.

The adapter, provider and format, the mapper and processing versions, and the current derivation health are operational metadata. The source capture dates and as-of dates need current process, display and retention permission and explicit synthetic visibility. The local dates of persistence and derivation have a separate identification.

The operation shows no source wording or reference, no payload, path, checkpoint or provider handle, and no issue or error text. It advances no state and reads no source file. Its projection of pending or ambiguous waits allows only installed codes. It never grants another dispatch.

## Shared model transport contract

The installed bounded route uses OpenAI Responses. The read-only review of the primary contract on **2026-10-20** selected the [create reference](https://developers.openai.com/api/reference/resources/responses/methods/create), the [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs) guide and the [token-counting](https://developers.openai.com/api/docs/guides/token-counting) guide. This is a dated basis for the contract. It is not evidence of current account access, live execution or pricing.

The route sends one HTTPS POST to the configured base address with `/responses` added. The default base address is `https://api.openai.com/v1`. The POST has these properties:

- bearer authentication
- a strict schema under `text.format`
- an explicit `store=false`
- finite bounds on the request, the response and the output
- no tools
- no automatic retry.

All object fields are required. Optional values are explicit nullable values, and there are no extra properties. Refusal, incomplete output and missing usage stay separate outcomes. The route validates the input, output, total, cache and reasoning usage. The generated output includes reasoning and formatting. Local character counts are not exact token counts for the full request.

The route issues no hidden live request to count tokens. The contract for model, input, context and output, and the explicit rates and weights, stay trusted configuration. The mark `verified` or `operator_declared` shows if the product verified this contract. [Campaign interpretation](campaigns.md#bounded-natural-language-interpretation) and [accounting](costs.md#responses-token-measurement-and-provider-provenance) own those details. Schema validity cannot grant authority, weaken human criteria (the creator-selection rules that a marketer wrote) or establish semantic truth or usefulness.

## Reviewed primary-contract sources

The reviews of the primary contracts used the captures of provider documents below. The raw captures, with their manifests, receipts and logs, were in `.scratch/operational-implementation/`. That directory was deliberately removed on 2026-11-05. Only the recorded sizes and SHA-256 fingerprints remain. When you enable a route, fetch the current provider documentation and verify it again. None of these captures is a receipt of live operation or of human review.

| Captured primary source | Captured bytes / SHA-256 |
| --- | --- |
| Bright Data synchronous requests | 14929 / `28ba451249656355f994c54ef6f81e422bb9143f79b839a12589222aca245e6b` |
| X recent endpoint/OpenAPI | 94599 / `e571ade10bad81f413d8eebdb3d40eb830ccd62e0f625d84f5178994ea6a1a99` |
| X quickstart | 6437 / `106dea73e1a90ef8c08e55eb90c480b03946ecee1963653b50d4578de7a14ca9` |
| X rate limits | 14277 / `7ed4cdea57b5c83205ff098c62e899e5bd53eb073ce37e2cddf51e844c1d0aaf` |
| X pricing | 11495 / `4b5bbde372d273e2001e5ea122bec018e30a7c6b9f45a28ec12fa13771618c58` |
| X developer policy | 29747 / `1287c6f859d19daaeb2a9b2e83c9306ebf147a3e945a06b69945b9f845e3fc7e` |
| X query syntax | 8436 / `6b78864969548b0870d1b681c629fdf7b796f5405476610b69702de7c0fd60be` |
| X pagination | 8794 / `b6c71381127b1bc2f4bc779d07902daa863c8c5d3e447e9bcd19d5575391874d` |

## Pilot file credentials

The shared [pilot configuration](development.md#exact-secret-references-and-legacy-precedence) accepts an exact `credential_env` name independently for each of these routes: model, X recent, Bright Data keyword, Bright Data profile and email. In file mode, profile collection gets its own named credential. It gets this credential through the existing direct collector seam and through the task nickname supplementation. If a declared profile secret is missing or not valid, startup fails. It never falls back to the keyword key.

The model route also accepts `model_env` and `endpoint_env`: see [model name and endpoint from the environment](development.md#model-name-and-endpoint-from-the-environment). The credential of the model route goes only to the host of the configured base address. The product cannot establish who operates that host.

Legacy trusted construction with no distinct `profile_api_key` keeps its fallback to the primary key. The configuration-free direct/profile CLI keeps `BRIGHTDATA_API_TOKEN`, and the configuration-free keyword CLI keeps `BRIGHT_DATA_API_TOKEN`. The resolution of a secret supplies no source policy, no topic or schedule activation, no exact target approval and no spending authority. Configuration readiness does not verify provider access or live acceptance.

The email route is an outbound channel and not a source. It supplies no evidence, and `source_use_authorized` has no effect on it. `smi_notifications` sends one message for each submission through the SMTP library of Python, with a checked certificate and host name. An accepted email is not proof of receipt. Actual delivery validation belongs to S31. See [the email channel](user-guide.md#25-inbox-and-email-notifications).
