# Local marketer review

[`smi_review`](../src/smi_review/__init__.py) gives independent investigation and campaign workflows. These workflows use the public interfaces for monitoring, campaigns and planning, knowledge and frozen evidence. A campaign is the internal context in which a marketer plans a coordinated, time-limited promotion of a brand (the commercial identity under which a company sells products) or of a product. The [glossary](../GLOSSARY.md) defines this term and the other domain terms. PostgreSQL owns the saved revisions. Browser state is not durable.

This document describes the current local browser application. The application saves shortlists automatically, in a deterministic order or in a bounded model order, and it keeps human selections separate. A shortlist is the saved list of candidate creator accounts that a marketer considers for a campaign. A creator (also called an influencer) is a person or an organization that publishes content on social platforms. A platform account is the identity of a creator on one platform.

The installed browser also gives bounded extractive KB answers and an explicit follow-up from a knowledge gap to approved enrichment. Bounded X alerts, graph traversal and task lineage are also installed. The [target operational UI](functional-requirements.md) adds broader autonomous research, semantic monitoring and operational exploration.

## Knowledge search

The navigation has a link to `GET /knowledge/search`. This is a bounded literal query form. It has these controls:

- Filters for text, platform, subject UUID and capture time.
- An optional freshness threshold.
- A member limit of 1–100.

**Search and preserve result** sends a same-origin, CSRF-protected `POST /knowledge/search`. Then the server redirects to `GET /knowledge/results/RESULT_ID`. A new computation needs process permission and display permission through `KnowledgeQueries`. The browser does not supply the actor identity or the process authority. The search does not start external research or an approval.

After a restart, a result page reopens the exact actual support. The page shows these items:

- The producer and the query method.
- The original scope and coverage.
- The publication and source versions.
- Each missing field.
- The current health.

Freshness by capture age stays separate from withdrawal and supersession. Results show the truncation of the publication scan and the truncation of the result. They also show an explicit limit for incomplete market coverage.

Later publications can appear in a new search, but an old result keeps its membership. For a denied or superseded source, the page shows the IDs and the status without source text. Synthetic inputs need the explicit development checkbox, and a reopen of the result needs `?include_synthetic=yes`. See the [query contract](knowledge.md#bounded-current-knowledge-queries) for limits and filter semantics.

## Knowledge publications

The main navigation has a link to `/knowledge/publications`. This page lists only committed, nonsynthetic publications in the local workspace. `/knowledge/publications/PUBLICATION_ID` reopens the exact selected observations and derivations, the assertion and metric IDs, and optional existing caption interpretations (claims about the text that an author publishes with a social media post). The page shows the actual producer, the publication and source times, the mapper and interpretation versions, the original coverage, the current support health and the unknown fields. For denied or superseded support, the page shows metadata without source text. Later publications do not replace this historical selection.

Publication is an explicit trusted operation. A trusted caller does it through `KnowledgePublications.publish` or through the `smi-ingest publish-knowledge` CLI that the [knowledge contract](knowledge.md#explicit-knowledge-publication) describes. A read of a detail page does not acquire evidence and does not publish anything. The existing form protections and actor boundaries apply without change.

## Bounded model ranking

**Rank and save automatically** sends a POST to the same-origin, CSRF-protected `/campaigns/CAMPAIGN_ID/ranked-recommendations`. The route accepts only the exact identity of the brief, profile and request, and both expected heads. A campaign brief is the input record that a marketer writes to start campaign planning. The server supplies the automation actor. First, the deterministic eligibility check runs. Then one configured, bounded Responses call orders the eligible supported accounts, with constrained judgments in the scope of each candidate.

If the results are valid, the server redirects to a saved generated shortlist. This page shows:

- The actual model, profile, method and schema.
- The exact assessed inputs.
- The generated rationale.
- The unchanged gaps.

The page does not claim a human endorsement or acknowledgement. An empty batch saves without a call. Failed, unavailable, stale and uncertain attempts stay visible on the campaign, and no deterministic success fallback occurs. After a restart, an exact retry reopens the original result. An interrupted claim never dispatches again. A stale form keeps the exact retry, profile and head context.

The current policy hides or purges governed inputs, judgments and reasons, but the permitted order and provenance stay. See [the ranking contract](campaigns.md#bounded-supported-llm-ranking).

## Automatic deterministic recommendations

A campaign page has the action **Recommend and save automatically**. The same-origin, CSRF-protected `POST /campaigns/CAMPAIGN_ID/recommendations` accepts only these inputs:

- The request and brief identity.
- An explicitly selected saved criteria interpretation.
- The expected brief and shortlist heads.

The server calls `CampaignStore.recommend` with its actual `local-rule-preparation` automation actor. This action immediately redirects to the saved `generated` shortlist. There is no checkbox for review, approval or confirmation. Forms cannot claim human authorship, confirmation, origin or method.

The saved page shows the deterministic, unranked comparison order, the actual producer and method, the exact brief and profile, the rationale, the explicit gaps, the pinned support, and the counts and reasons for empty results. Required exclusions and deferred unknown requirements stay unselected. The recommendation can select an incomplete profile that has only source support. The page never shows generated gaps as human acknowledgements. An identical retry reopens the original result, also after a restart and after newer knowledge arrives. A changed payload or a stale new request causes a conflict.

A recoverable error keeps the exact request, brief, profile and both expected heads. The current policy withholds or purges explanations that depend on source data. It keeps the permitted order, membership and producer.

## Current-KB campaign comparisons

A campaign page has the action **Compare current knowledge**. This action is independent of imported datasets. The same-origin, CSRF-protected `POST /campaigns/CAMPAIGN_ID/current-comparisons` accepts only the request and brief identity and an optional, explicitly selected saved criteria interpretation. Server actors prepare the comparison through `CampaignStore.prepare_current_comparison`. Forms cannot choose actors, methods, source or model routes, or task authority. A recoverable error keeps the request, the exact brief and the profile selection.

`GET /comparisons/COMPARISON_ID` reopens the pinned comparison and its view under the current display policy. The page shows the actual retrieval manifests, the source dates and freshness, the unknowns, the discovery gaps, the assessments of required exclusions and deferrals, the empty outcomes and the unranked deterministic method. Support from a source alone shows its provenance, also without a caption. Historical membership, order and explanations stay fixed after later publications. Denied or superseded support withholds the explanation text that depends on it. The preparation does not save a shortlist and does not call a source or a model.

The existing frozen comparison forms and the explicit human draft and confirmation stay available.

## Run the application

Start PostgreSQL and load the offline inputs one time:

```bash
docker compose up -d --wait postgres
uv sync --locked
uv run smi-ingest migrate
uv run smi-ingest import-snapshot examples/curated/jp-kbeauty-tiktok-2026-10-05/snapshot-manifest.json
uv run smi-ingest register-catalog examples/catalogs/beauty-v1.json
uv run smi-review --actor local-marketer
```

Open `http://127.0.0.1:8765`. To use a different local port, use `--port`. `SMI_DATABASE_URL` and `SMI_DATABASE_SCHEMA` select an existing local database and schema, as in the ingestion CLI. The server start does not migrate, import or contact a source. If the setup is missing, the application shows a visible setup or error state. The preparation uses deterministic caption rules and sends no provider or model request.

The server binds only to `127.0.0.1`. The named reviewer is trusted local application context. It is not a login to a hosted account. Human actions use that actor, which the server configures. Caption and comparison preparation uses a separate automation actor. Browser input cannot supply the actor identity or kind, and it cannot directly set the persisted confirmation status.

## Marketer workflow

The steps below describe what the marketer (the end user) does in the browser and what the system does in response. The marketer starts at `/`, selects a campaign in the index and opens its detail. The detail has the link **Open the campaign page (compare current knowledge, recommend and save)** to `/campaigns/{id}`. That campaign page holds the comparison form, **Compare current knowledge** and **Recommend and save automatically**, and the steps below use it. The brief in step 1 uses these marketing terms:

- The objective is the result that the campaign must get, for example more sales.
- The target market is the geographic market that the campaign addresses.
- The audience is the people who follow or view a creator.
- A handle is the account name on a platform. The account owner can change it.

1. **Create a brief.** The marketer chooses a registered catalog, the brand and products, the objective, the target market, the platforms and the visible criteria. A brief for a full brand can have an empty product list. Optional dates, budget, currency and audience detail stay human inputs or unknowns. For known accounts, the marketer must give the exact platform, namespace and native IDs, not mutable handles.
2. **Prepare a comparison.** The marketer chooses a loaded frozen dataset. The application prepares a new rule-based knowledge run and a comparison that is tied to the exact brief. Request identities make retries safe. The screen shows the method, the dataset and digest, the preparation time and the actual count of observations in scope.
3. **Inspect account support.** The screen shows the origin of each candidate relative to the campaign: known, retrieved or both. The criterion judgments separate literal support, contradicted exclusions and unknowns. The marketer expands evidence panels to examine the original permitted captions, the highlighted supported spans, the source links, the publication and capture dates, the capture age and the acquisition lineage. The support-reference details show the exact observation and assertion IDs. External sources are links, and the application does not embed or fetch them.
4. **Save a draft or confirm.** The marketer selects accounts and writes a human reason for each inclusion. The marketer cites relevance interpretations and acknowledges each recorded unknown. An explicit acknowledgement from the reviewer enables confirmation. The store also enforces current support, required criteria and expected versions, and a change to browser controls does not bypass those checks. An empty selection can record a deferral.
5. **Reopen or revise.** The campaign page lists the comparisons and every saved shortlist revision. A saved page keeps the exact brief, the selected account set, the reviewer, the time and the references. “Create successor revision” loads the permitted saved reasons, citations and acknowledgements into a new review form. After the marketer revises the brief, the marketer must prepare a new comparison before the next shortlist save. Older records stay available in the history.

Catalog reference values identify the meaning that a criterion requests. A mention of a product family does not show a variant (for example one shade of a cosmetic product). `script_evidence` with `kana` does not show Japanese language or the geography of the audience. Under this method, fees, availability, sales effectiveness (how much a promotion increases sales) and the complete account history stay unknown. The application labels human reason text as human supplied, not as independently verified.

Translations and language adjudication are pending. The application shows the original texts and a provisional status. It does not imply a translator or validated Japanese-original semantics. A separate evaluation examines the actual usefulness to marketers.

## Independent investigation and campaign planning

Open **Investigations**. It is not necessary to start a campaign first. Save the scope (product, topic, market and platform) and the optional constraints on publication and language. Choose a dataset and prepare a pinned snapshot insight. An insight is a versioned finding that answers an investigation, with its evidence, times and coverage limits. Findings show the counts of distinct posts and accounts, the literal support, the original captions and the limits.

The scope and answer history stays after a restart. If the system cannot assess a language requirement, the page shows this requirement and does not silently ignore it. If the support for a finding is unavailable, the page also withholds the aggregate matching counts. See [monitoring](monitoring.md).

From a campaign, open **Measurement plans and decision notes**. A measurement plan is a proposal for how to measure the objective of the campaign. A proposed plan pins the current brief and a relevant saved shortlist. It records the source and owner, the product, listing and currency, the period and baseline, the matching and attribution, and the gaps. Attribution assigns a result, for example a sale, to the campaign or the content that caused it. A decision note records human feedback for any relevant historical shortlist, also for a generated revision that has no human review.

Plans stay proposed and have no outcomes (measured campaign results). Notes inherit the policy of the selected source. Separate expected version heads and request IDs protect both histories. See [planning](planning.md).

## Optional shortlist curation

Curation means that a human selects and orders the accounts of a shortlist. On any saved generated or human shortlist, **Create successor revision** reopens its exact comparison and the context of the source shortlist. The generated or model order is the initial display order. Reasons show their original basis. In the form, the marketer does these steps:

- Select accounts.
- Give each selected account a distinct positive position.
- Edit the human reasons.
- Cite permitted relevance support.
- Acknowledge the declared unknowns.

**Save draft** creates an attributable, ordered human successor. It does not need a review. **Confirm shortlist** separately needs the review checkbox and the existing checks of support and unknowns. Neither action changes the original recommendation, and neither action calls a model or a source.

The existing `POST /comparisons/COMPARISON_ID/shortlists` carries the source shortlist ID, the retry identity and the expected source head. If a user reopens an older source, the form does not change its target to the current head. An invalid order or a stale save keeps the permitted edits and the original retry and head context. The application withholds unavailable or purged reasons from saved pages and from error forms. Saved curation pages link to their source revision. They show the human order and method, and they show if confirmation actually occurred.

Existing human records without a source or an order keep their historical meaning.

## Save, failure and support behavior

Forms carry a stable request ID and the expected prior version. After a successful action, the server redirects to the saved database record. A retry returns the original revision. A stale or changed request fails visibly. A recoverable error in a brief or a selection keeps the submitted edits and their original expected version, so a conflict cannot silently become an overwrite. Before a successor save, open the campaign history to examine the current head.

Pages render through the current display-policy readers. If candidate support is denied or superseded, the page withholds captions, copied explanations and saved reasons. A retention withdrawal purges copies through campaign and knowledge reconciliation. If support is unavailable, an error page also withholds submitted reasons that depend on the source. Selected references, the saved order and producer metadata stay. A recovery of permission does not reconstruct purged explanations.

The [campaign contract](campaigns.md) defines the durable invariants for policy and versions.

The server accepts only its loopback Host, same-origin writes and its CSRF token in the form or the header. Form requests and versioned JSON requests have bounded body and field counts. The server escapes data for HTML and limits source links to HTTP(S). Responses use `no-store` and a restrictive content policy. Static routes serve only bundled CSS and JavaScript.

A server restart rotates the form token. To get a new form, reopen the saved record. These are local application boundaries. Remote hosting and authentication are not implemented.

Responses use `Referrer-Policy: same-origin`. With this policy, same-origin form submissions keep the Origin that the server requires, and external navigation gets no referrer. With `no-referrer`, the browser serializes the origins of non-CORS form POSTs as `null` under the [Fetch Origin-header algorithm](https://fetch.spec.whatwg.org/#append-a-request-origin-header). The server continues to reject null and foreign origins. They are not exceptions to the same-origin check. After a change to the server policy, reload the forms to get the current document policy and token.

An HTTP boundary error tells the user that the server did not save the request. It gives two recovery actions: **Open campaign workspace** and **Create a brief**. These links use the loopback address that the server configures. They do not depend on the submitted Host, Origin, Referer or path values. The server does not reflect rejected form contents, and it does not resubmit them automatically.

## Implemented routes and ownership

| Route | Purpose |
| --- | --- |
| `GET /proposals`, `GET /proposals/new`, `POST /proposals`, `GET /proposals/{id}` | Supply and reopen an immutable scope (purpose, intent, subject, search and configuration) before acquisition |
| `POST /proposals/{id}/approve` | Explicit approval of the exact scope by a named human, and a task acknowledgment that is safe to retry |
| `GET /costs`, `GET /costs/{id}`, `GET /tasks/{id}/costs` | Source-free detail of synthetic usage, forecasts, unresolved commitments, final reconciliations and meter recovery |
| `GET /inbox/{id}/regenerate`, `POST /inbox/{id}/regenerate` | Examine the current campaign needs and the saved method. Then explicitly assess and save a successor, with exact retry and head protection |
| `GET /inbox`, `GET /inbox/{id}` | Durable completion messages in the workspace scope, actual coverage and publication links under the current policy |
| `GET /tasks`, `GET /tasks/{id}`, `GET /campaigns/{id}/tasks/new`, `POST /campaigns/{id}/tasks` | Durable task status, exact scope, approval and attribution, and configured campaign submission |
| `GET /knowledge/search`, `POST /knowledge/search`, `GET /knowledge/results/{id}` | Bounded knowledge query and exact saved support under the current display policy |
| `GET /knowledge/publications`, `GET /knowledge/publications/{id}` | Committed publication metadata and exact permitted support |
| `GET /` | Shell with the client campaign index, campaign detail and evidence inspector; the `campaign` and `candidate` query keys select the open screens |
| `GET /api/v1/campaigns` | Source-free keyset page of campaign heads and input counts |
| `GET /api/v1/campaigns/{campaign_id}` | Source-free campaign detail with the candidates of each comparison |
| `GET /api/v1/evidence/candidates/{candidate_id}` | Governed inspector read of one comparison candidate |
| `POST /api/v1/preferences/locale` | Save the locale preference of the local actor |
| `GET /api/v1/source-capabilities`, `GET /api/v1/source-capabilities/{route_id}` | Source-free capability entries and readiness facets of the installed source routes |
| `GET /api/v1/graph/searches/{search_id}/pages` | Governed seed or branch page of a saved graph search |
| `GET /campaigns/new`, `POST /campaigns` | Human brief form and campaign start |
| `GET /campaigns/{id}`, `GET /campaigns/{id}/edit`, `POST /campaigns/{id}/briefs` | Current brief, history and successor brief |
| `POST /campaigns/{id}/interpretations` | Save one bounded natural-language interpretation of the exact brief and show its outcome and profile |
| `POST /campaigns/{id}/current-comparisons` | Pin a deterministic current-KB comparison that does not depend on dataset imports |
| `POST /campaigns/{id}/comparisons` | Prepare rule-based knowledge and a comparison, with optional explicit selection of a visible saved interpretation |
| `GET /comparisons/{id}` | Exact comparison, current evidence and versioned selection form |
| `POST /comparisons/{id}/shortlists` | Human draft or confirmation, and optional ordered curation of an exact source revision |
| `POST /campaigns/{id}/ranked-recommendations` | Apply deterministic eligibility, assess one bounded model batch and automatically save a valid order. Failures stay visible |
| `POST /campaigns/{id}/recommendations` | Compare the current KB and automatically save an attributed, ordered generated shortlist |
| `GET /shortlists/{id}` | Exact saved revision with current support health |
| `GET /investigations`, `GET /investigations/new`, `POST /investigations` | List of independent investigations, and scope creation by a human |
| `GET /investigations/{id}`, `GET /investigations/{id}/edit`, `POST /investigations/{id}/scopes` | Scope and answer history, and a revised question |
| `POST /investigations/{id}/insights`, `GET /insights/{id}` | Rule-based snapshot preparation and permitted finding panels |
| `GET /campaigns/{id}/planning`, `POST /campaigns/{id}/plans`, `POST /campaigns/{id}/notes` | Revisions of proposed measurement and of human feedback |

`CampaignStore.campaign_page`, `read_campaign_overview` and the comparison and shortlist metadata in `read_campaign` give navigation without copied reasons. `KnowledgeStore.list_catalogs` lists human configuration. `EvidenceSetReader.list_sets` lists dataset metadata, and by default it excludes synthetic data. Each interface checks the configured workspace. The application does not query or write the tables of another module.

The HTTP boundary returns these responses:

- Visible validation errors.
- `409` for version or request conflicts.
- `404` for missing records.
- Sanitized `503` for database or setup failures.
- `403` for Host or origin failures.
- `413` or `415` for oversized or unsupported request bodies.

The checks of the domain store stay authoritative after every form submission.

The forms that create and revise a brief save optional original prose from the marketer together with stable structured criteria. The campaign panel and the historical brief panels reopen the exact saved executable profile, the brief ID and version, the criteria policies, the installed caption method, the unranked order and the descriptive coverage versions. Prose and structured needs stay human input. Without source support, the audience, the commercial terms and the sales stay unknown. A stale revision keeps the submitted prose, the criterion IDs and the retry and version context. A historical brief from before profiles existed reports visibly that no profile was recorded.

See the [campaign profile contract](campaigns.md#implemented-briefs-and-actors).

## Accepted future application surfaces

Campaign results support bounded, validated LLM ranking together with the deterministic automatic save. They keep the KB support, the rationale, the unknowns and freshness, and the exact attribution. Simulated verification does not establish live receipts or human usefulness. Optional, richer human curation and review is separate. If the coverage is not sufficient, the page shows the status of the discovery that the system queued automatically. On completion, the page offers explicit regeneration, and it does not replace the saved result.

The installed assistant accepts free-form KB questions, as the sections below describe. A saved gap can generate a fixed purpose template for review and approval. The template has an exact keyword, subject and time scope that a human supplies. Supplied proposals keep their separate surface. Approval occurs before task submission, and the server binds the scope of the approval.

Show the acknowledgment, the status and the completion notifications. Answers use published knowledge, not raw tool responses that the system fetched recently. Pauses at the spending ceiling and partial or failed ingestion are visible, independently of the approval state.

The installed surfaces for bounded X volume alerts and provisional quality-controversy alerts (alerts about a possible public dispute about product quality) show the original window support, the method and model configuration, the history and the uncertainty. Bounded investigations of existing KB context are installed for both methods. Semantic shift and richer explanations stay future work. A graph explorer searches, filters and traverses permitted entities and relationships, with source details.

A pipeline and lineage view connects tasks, attempts, runs, failures, observations, transformations, KB publications and attributable cost information. The bounded graph and the read-only task pipeline page are installed. Broader exploration stays target behavior.

## Offline acquisition submission and status

To configure supplied-reference fixture JSON, start with `smi-review --offline-manifest examples/synthetic/json-manifest.json`. For bounded offline keyword discovery, use `examples/synthetic/keyword-discovery-manifest.json`. A campaign links to `/campaigns/CAMPAIGN_ID/tasks/new`. The form shows the exact current brief, the configured references, the digest and the limits. `POST /campaigns/CAMPAIGN_ID/tasks` accepts only the purpose, the request identity and the current brief. The server constructs its named human actor and the campaign origin.

The server rejects supplied origin, actor, approval or collector fields. The existing Origin, Host and CSRF protection applies. A submission redirects immediately to `/tasks/TASK_ID` and does not fetch anything. After a recoverable validation, request or version error, the form shows the escaped purpose and the original request identity again. A stale form keeps its recognized historical campaign brief and links to the current brief for a new submission. If the brief is not recognized, the server replaces it with the current scope that it reads, and it shows a visible error.

Submitted origin, actor, approval and route fields never become hidden authority.

`/tasks` lists at most 100 of the newest workspace tasks. Task details stay available after a restart, without configured route access. The details show these items:

- The phases: queued, collecting, ingesting, publishing and waiting.
- The exact commit progress.
- The result: usable update, partial update, no usable update or failure.
- The actual coverage and remainder counts.
- The recovery actors.
- The stable worker, run and support IDs.
- The synthetic publication links.

To execute at most one admitted task, run `smi-ingest run-offline-task TASK_ID` separately. Published source values reopen through the current policy. Task pages hold no copied source text. To recover interrupted committed work, repeat the same worker command with the same task ID. The execution metadata separates queued, running, recoverable, waiting and completed ownership, independently of the committed phase. Waiting progress shows its sanitized reason and shows if a resume is safe.

If many workers compete, each task keeps one owner, and other tasks progress independently. A disconnected worker cannot commit late local effects. **Inbox** reopens one durable completion for each terminal task at `/inbox` or `/inbox/EVENT_ID`. It separates usable, partial, no-update and failure results, the historical publication coverage and the current permitted support. It withholds unavailable publication links, but the task history stays navigable. It stores no copied source wording or purpose text.

Migration and reconciliation cover older terminal tasks. External transports stay later work. Configured synthetic monetary admission shows the waiting reasons and the allowance in the task progress. **Costs** shows the separate source-free synthetic accounting below. See [the owning task contract](tasks.md).


**Proposals** opens the list and the form for supplied proposals. A save of the purpose, the intent (refresh, fill or expansion) and the subject and search fields commits an immutable revision. This revision has the configured fixture route, the exact references and the limits, and the save submits no task. `/proposals/ID` visibly reopens the workspace, the proposer, the scope digest and the bounds. The search scope can extend outside the scheduled keywords. The supplied-reference capability reports why keyword discovery is unavailable.

With the keyword fixture capability, the form needs one caption query, exact subjects and explicit inclusive and exclusive publication timestamps. Before approval, the review shows the saved method, scope and configuration. When a query route is configured, the campaign task form links to this explicit proposal journey. See [the discovery contract](tasks.md#bounded-offline-keyword-discovery).

The approval POST accepts only the CSRF and request identity, the displayed scope digest and an explicit checked `reviewed=yes` action. The named human of the server must have its configured approver role. Model text and submitted origin, actor or scope fields give no authority. The approval and the task commit separately, and identical retries are safe. After a restart when only the approval exists, the original request identity stays, so the human can complete the submission. A saved approval cannot create a second task with a new request ID.

After a restart, proposal and task pages keep the exact attribution and the links in both directions, without route configuration. A materially different scope needs a new proposal and a new approval. A recoverable proposal error keeps these values in editable fields: the escaped purpose, the intent, the subjects, the searches, the discovery time window and the request identity. An approval or submission error reopens the immutable scope and digest that the server reads. It keeps the reviewed action, and it keeps the durable original approval request identity if it exists. The server derives the CSRF token and the authority.

Conversation generation stays future work.


## Synthetic cost detail

**Costs** lists the newest 100 recorded workspace operations. After a restart, direct detail is available by operation identity. Each task links to its own cost list, after the task owner reopens the exact task. The details show the provider and service, the fixed classification (metered or forecast-only), the currency and period, the actual actor and method of the operation, the optional exact task and attempt, the units and versioned rate, and the provenance and time of the measurement. The values are escaped, and they are independent of restricted source values.

The page labels synthetic measured amounts as development measurements with **No commercial charge**. Forecasts, assumptions and declared outstanding commitments have separate amounts. Missing amounts show **Unknown**. Explicit unknown coverage and meter failures stay visible, and they do not change the classification. Controlled metered details report **Enforced synthetic monetary ceiling**, with the authoritative scope allowance and the status of the one-use operation admission. Forecast and uncontrolled details report **No enforced monetary ceiling**.

Cost detail and the relevant task detail reopen the known charge bounds, the current billing state and the meter health. They give no zero-overshoot guarantee for delayed or unbounded charges. Cost detail keeps the original entries, the named final reconciliations, the unresolved identities and the separate attestations of health recovery. Task waiting progress is historical. An accounting resolution alone does not recover a missing response and does not complete the task.

These pages have no browser forms for configuration, measurement or recovery, and they start no paid calls or worker execution. Configure and record through the trusted public [accounting operations](costs.md). Migration installs their schema.

## Bounded campaign criteria

The campaign page shows the generated criteria and the original human constraints, with the exact brief, model, method and schema, and with cost links. A separate selector explicitly chooses a succeeded interpretation of the current brief for the comparison. The generation never starts a comparison or an acquisition. The trusted `ReviewApp` composition accepts `ResponsesRoute`, `ResponsesTransport` and a credential. By default, `ResponsesHTTPTransport` is disabled. Only an explicit `enabled=True` provider configuration with verified model bounds can dispatch.

No environment credential or browser field enables it. The standard startup shows **Model route unavailable**. All verification uses simulated external connections. The page claims no live receipt, no account readiness and no human quality result.

Forms keep the Origin, CSRF and server actor controls, and they accept only CSRF, request, brief and version inputs. The server rejects authority and configuration fields. A recoverable error keeps the stale retry context. Saved outcomes reopen after a restart, and synthetic costs stay different from costs that a provider reports. These states are visible: failure, blocked, refused, incomplete, stale, meter and uncertain. This includes interrupted attempts, and the system does not silently issue them again.

See [the exact contract](campaigns.md#bounded-natural-language-interpretation).

Both recommendation POSTs now compose automatic coverage discovery that saves first. Coverage shows if the supported candidate set meets the policy of the campaign for quantity, relevance and freshness. Saved shortlist pages show the immutable coverage policy, clock and reasons, and the exact task link and current progress. If the source or the configuration refuses, the pages show the durable refusal. The server gives its preparation automation a distinct configured campaign role. Forms cannot select authority, scope, route, cost controls or coverage thresholds.

A GET reopens the page and does not submit or evaluate again. Existing supported and empty results stay visible while the work is queued, running or cost-waiting. Task completion never changes the shortlist history. See [automatic coverage](campaigns.md#automatic-coverage-and-discovery).


## Explicit discovery regeneration

A usable or partial completion of automatic campaign discovery links to the exact task, the original shortlist and the currently permitted publication. **Offer to regenerate** opens `/inbox/EVENT_ID/regenerate`. This page shows the current human brief and executable criteria, the inspected choices of generated profiles and their provenance, the saved actual method (deterministic or ranked) and the action history. A no-update or failure completion offers no new evidence. Unavailable exact publication support also offers no new evidence. GET requests for the inbox and the offer never assess or replace a shortlist.

**Regenerate and save successor** is one explicit POST with same-origin, CSRF and Host protection. It accepts only the request and current-brief identity, the expected brief and shortlist heads, and an optional, explicitly selected saved interpretation. The server keeps the actual named human and the preparation automation. It derives the method from the original saved recommendation. A successful assessment saves automatically and opens the new revision. Human confirmation stays separate.

If the model is unavailable, fails or is uncertain, the page shows this state and uses no deterministic fallback. Costs link to the existing accounting view.

An exact duplicate action reopens the same outcome after a restart, also after later changes to the brief or the support. A stale brief or head error keeps its request, heads and profile. **Reload current context for a new request** permits a deliberate recovery. An unfinished browser request has **Reopen exact request**. This action keeps the original body and does not create another assessment. The original and the successor stay available in the campaign history and in the action history of the completion.

The server checks the publication and support policy again. It copies no source wording into notifications, action records or retry forms. See [the operation contract](campaigns.md#explicit-regeneration-after-discovery).


## Offline registered keyword schedule

To give the named local human the schedule operator role, start with `smi-review --schedule-operator --offline-manifest examples/synthetic/keyword-discovery-manifest.json --offline-route-version offline-keyword-v1`. The default startup does not give this role. `/schedules` shows the default offline authority, the recorded activation, the immutable settings and history, and the current task links. This page stays independent of monitoring. The operator can save the timezone, the daily local time, the lookback and the allowance. The operator can also save up to ten keyword JSON objects with stable keys, literal queries and explicit subjects.

A stale version keeps the escaped submitted edits. The server rejects authority, route, origin and clock fields. An explicit selection of the execution mode can activate the configured, verified live keyword route, but only with the trusted live mutation opt-in. Each save pins its exact route, version, manifest, limits and policy. See [recorded live activation](tasks.md#recorded-live-keyword-schedule-activation).

The initial UI suggestions are UTC, 09:00, seven calendar days and an allowance of 50. These values become authority only after an explicit save. The first save fixes the timezone.

`POST /schedules/tick` acknowledges due tasks. It uses only the server clock, the configured human and the CSRF token. It never executes the worker. For each link, use the existing separate bounded task command. Repeated or concurrent ticks keep the task identity and status. The tick does not replay earlier missed dates, and refusals stay visible for that keyword and day.

Scheduled canonical ingestion enforces the configurable daily new-post admission allowance atomically. The panels separate the used and remaining allowance, the known refreshes, the deduplicated identities and the exclusions from throughput, costs, request counts and yield for each keyword. The existing same-origin, Host and CSRF controls apply to both POSTs. The review server starts no daemon, provider activation or external cron. The separate `smi-runtime run` process can tick the schedule under its configured automation. See [the owning contract](tasks.md#registered-offline-keyword-schedule).

The registered offline schedule panel and the task detail panels show the configured new-post limit for the shared day, the used and remaining allowance, the counts (deduplicated, known refresh, ineligible and limit-excluded) and the actual task limits. Overlap, source coverage, invalid or denied records, or independent caps can cause fewer records. A decrease of the cap keeps the earlier usage. The task authority stays immutable, and the separate allowance panel reopens the current enforcement. See [the schedule contract](tasks.md#registered-offline-keyword-schedule).

Task details show the retrieval history of discovery, the freshness and policy at decision time, the exact query and processing context, and the governed identity and time metadata of captures. The page labels the navigation to earlier tasks and publications separately from the actual publication links of this task. A skip explicitly reports that it created no new publication. Current permissions can withhold its old basis. The policy and the processing revision are trusted Python configuration, and they are not in the submitted form fields. See [capture-based avoidance](tasks.md#capture-based-discovery-avoidance).


The [live keyword route](source-integrations.md#bounded-live-tiktok-keyword-discovery) needs `--enable-live-discovery` on the trusted server before a proposal save or a new task submission. This flag controls admission only. The separate worker still needs the operation, source-use, credential and cost gates. The existing navigation of tasks, history and publications does not read a manifest at app construction, and it continues to work after source inputs are removed. Live pages separate provider fields and unknown capture and final charges from synthetic fixture data. Browser fields cannot enable execution.

The live proposal form, if configured, can include one exact profile URL or native ID for nickname supplementation. Before human approval, the review shows the pinned policy for the field and the value. Form fields cannot give runtime profile authorization, and they cannot select another field or route. Task detail shows the durable selection or stop reason, the known source outcome and the current health of supplementary support, separately from historical results. Publication pages keep separate namespaces, nickname support and explicit unknown profile attributes and equivalence. See [the bounded contract](tasks.md#one-missing-profile-nickname).

## Free-form KB questions and exact supported findings

**Ask knowledge** opens `GET /knowledge/questions`. `POST /knowledge/questions` accepts only the CSRF and request values, a free-form `question`, an optional literal support `text` and an explicit `include_synthetic=yes`. A read of existing knowledge needs no approval. The trusted constructor supplies the same optional model route, transport and credential that campaign generation uses. The default startup has none. Forms cannot supply the model, rates, actor, tools, approval or acquisition authority.

Invalid or conflicting edits keep the escaped question, filter and request context.

The action redirects to `/knowledge/answers/ANSWER_ID`. If the user selected synthetic visibility, the redirect keeps it explicitly. The saved page labels these items:

- The bounded extractive selection.
- The human who asked.
- The generated authorship and basis.
- The actual model, method and bounds.
- The full actual input IDs and the query manifest.
- The usage and cost link.
- The exact source values, citations and dates.
- The explicit limits: missing, stale, ambiguous and unsupported.

The default scope uses a budget of 5,000 inspections and selects at most 20 members. It sends at most 100 exact facts and assesses capture age against 30 days. It does not supply semantic search or fluent uncited synthesis. A valid selection is not an independent verification or a complete answer.

These states stay visible: empty support, absent model or configuration, cost refusal, invalid or incomplete output, interrupted calls and unknown usage. An exact retry reopens the answer without another model call. In-progress and interrupted pages make that uncertainty explicit. A reopen after a restart needs no transport. The current permission and health of every input, also of unselected inputs, govern the derived selection. A withdrawal withholds the selection but keeps the historical IDs, model, method and accounting.

Later publications need a new question. The page uses the current public evidence panels, never a raw provider response or a cache of source text. The answer operation does no acquisition and no external search. Its supported gaps offer the separate follow-up below. This follow-up does not give approval and does not change the answer. See [the answer contract](knowledge.md#bounded-free-form-knowledge-answers).


## Assistant gap to approved enrichment

The original human who asked a question can follow **Propose bounded enrichment** from a saved answer that is empty, missing, ambiguous, stale or currently unsupported. A failure of the model, the configuration or the accounting alone offers no gap proposal. The installed template asks for the intent (refresh, fill or expansion), exact subject IDs, one keyword query and inclusive and exclusive publication timestamps. It uses the configured bounded keyword capability. It promises only research in that scope, not the return of an absent field.

A save creates an immutable proposal for review, without approval or acquisition. The page shows the exact workspace, the proposer, the query and window, the route and configuration digest, and the limits. The proposal can go beyond the scheduled keywords only under its own exact approval.

| Route | Action |
| --- | --- |
| `GET /knowledge/answers/{id}/enrichment/new` | Render the current gap and an explicit bounded scope form for the original asker |
| `POST /knowledge/answers/{id}/enrichments` | Save one source-free journey claim and an exact proposal revision for review |
| `GET /assistant-enrichments/{id}` | Reopen the original answer, the exact review, the actual task status and the durable completion |
| `POST /assistant-enrichments/{id}/approve` | Require an actual human checkbox action on the saved digest. Then acknowledge one exact approved task |

Protected POSTs keep the Host, Origin and CSRF checks and strict field allowlists. Scope forms accept only the request, intent, subjects, query, window and explicit synthetic visibility. Approval forms accept only the request, digest, reviewed and synthetic context. The server owns the actors, origin, route, limits, models and cost controls. A recoverable error keeps the escaped scope. After a restart, the application can reopen the exact original scope and request of an interrupted proposal and recover its saved revision, also when route inputs are absent.

If an interruption occurs when only the approval exists, the original approval request stays available for a retry. Identical approvals acknowledge the same logical task. Materially broader work gets a new proposal and a new approval.

The journey page immediately shows **Task acknowledged**, with the queued, running or waiting status and the exact task link. The independent worker owns the execution. GET, save and approval do not collect evidence. Later, **Actual completion** shows the durable message (usable, partial, no-update or failure) and the exact inbox link. The current publication support controls its navigation, separately from the historical counts. The **Original answer** stays pinned.

**Ask again** starts an explicit new KB question. Raw fetches and fetches that are pending and unpublished never answer it. A source withdrawal withholds dependent findings and current publication links. It does not invent another event and does not replace historical support. This local journey adds no external notification, no source or model provider and no autonomous tool loop. See [the contract](tasks.md#assistant-knowledge-gap-enrichment).


## Bounded offline recent X topics

**Recent X** opens `/monitoring/topics`. This page is independent of campaigns, scheduled keywords and frozen snapshot investigations. Run the migrations with the existing `smi-ingest migrate`. Its monitoring migration installs the separate recent schema as an addition. Configure the current source policy through the trusted Python `RecentMonitoring.set_policy`, with the exact fields in [the monitoring contract](monitoring.md#topic-and-policy-operations). The default suggestion for the source policy is `offline-x`, and it gives no policy until an operator explicitly creates it.

To give the named human the topic configuration and the explicit bounded offline poll authority, start `smi-review --monitoring-operator --recent-x-fixture examples/monitoring/recent-x.json`. The default startup permits reads of saved data and gives no monitoring operator role. The route path, actor, clock and permission mutations are server or operator configuration. Forms cannot select them.

The fixture contains fixed synthetic source dates. Thus, update the deliberate local test input and window settings as necessary. A later import of the fixture never makes it recent source evidence. No provider or model request and no daemon is enabled.

The topic form saves these values as explicit JSON, with the request identity and the expected revision: the stable key, the literal query, the cadence and window, the record cap, the retention and the existing policy context. The initial form suggestions are the query `cushion` (a cosmetic product type), a 60-minute cadence, a 120-minute window, 50 records and a 24-hour retention. They become configuration only when the operator saves them. A poll needs an exact timezone-aware window end that aligns with the saved UTC cadence. The same topic and end reopen the same historical window after edits, retries or a restart.

A recoverable error keeps the escaped settings, the expected version and request, and the window end. Forged actor, policy-write, route or clock fields fail. The Host, same-origin and CSRF protections stay unchanged.

| Route | Behavior |
| --- | --- |
| `GET /monitoring/topics`, `POST /monitoring/topics` | List bounded independent topics. The operator saves the first revision |
| `GET /monitoring/topics/{key}`, `POST /monitoring/topics/{key}` | Reopen the timeline, the latest 100 windows and the configuration history. The operator saves a successor |
| `POST /monitoring/topics/{key}/poll` | Collect or reopen one explicit bounded offline logical window |
| `GET /monitoring/windows/{id}` | Original configuration, acquisition and coverage, and the currently available member copies |
| `GET /monitoring/observations/{id}` | Original native capture and detail, with the current process, display and retention overlay |

By default, timeline pages show up to 50 captures, with bounded navigation to the next page. The page labels these items separately: the original capture, publication, measurement, import and deadline times, the unknown fields, the metric meanings and the synthetic acquisition context. Partial or missing fixture coverage and unknown market coverage stay visible. Empty results do not show an absence or a trend. A current retention loss, expiry or native withdrawal permanently withholds text and metric copies in topic, window and detail views, also after a restart. Source-free lineage stays.

Policy mutation and native withdrawal stay explicit trusted Python operations. See [the owner contract](monitoring.md#reopen-and-lifecycle) for all finite limits and cleanup behavior. Live X readiness, language quality and marketer usefulness are not established. The section below describes the separate configured quantitative alert path.


## Quantitative X assessments and alert inbox

The **Recent X** topic and window pages link to `/monitoring/assessments`. Migrations install the independent alert schema together with recent evidence. Existing inboxes that have only tasks still work before the optional monitoring migration. A read-only startup reopens the assessment and alert history and `/inbox`, without a fixture route or a detection configuration. The inbox composes the latest 100 task completions and the latest 100 notifications for each monitoring method. It reads each list separately through its owning public reader.

Detection needs the trusted `--monitoring-operator` opt-in and an explicit configuration, for example `--monitoring-volume-threshold '{"minimum_baseline_posts":1,"minimum_increase_posts":3,"minimum_ratio":3}'`. These example values are local sample choices for a signal (a sign that the interest or the behavior of buyers changes). They are not statistically calibrated thresholds or production recommendations. The constructor equivalent is `monitoring_threshold=VolumeThreshold(...)`.

The form shows that server configuration. It accepts only the exact detection and baseline window IDs, the request identity and CSRF. An empty baseline records its absence. Window pages show their stable IDs and their original times and coverage. A GET never detects or collects. The protected POST saves a comparison or a limitation and redirects to its durable assessment.

| Route | Behavior |
| --- | --- |
| `GET /monitoring/assessments` | Latest 100 assessments, including no-change results and limitations. The form is gated by the operator role and the configuration |
| `POST /monitoring/assessments` | Assess an exact frozen window pair with the configured distinct-post volume method |
| `GET /monitoring/assessments/{id}` | Exact saved method, configuration and outcome, and the current original support |
| `GET /monitoring/alerts/{id}` | Exact retained alert and local notification identity, also outside the newest-100 lists |
| `GET /inbox` | Short governed monitoring messages next to independent task completions |

When a supported value crosses the threshold, the system creates one alert and one local notification atomically. An exact retry reopens the saved assessment. A new request for the same pair, method and configuration keeps its first result and notification. Changed inputs, configuration or actor under one request cause a conflict. A recoverable error keeps the original request and window IDs. Forms reject threshold, actor, query and scope, policy, search and campaign authority.

No detection action submits tasks, creates campaigns or acquires source or model evidence.

The detail page shows the method version, the exact threshold configuration, the original windows, query, revisions, sampling, limits and coverage, the original source capture, publication, measurement and import times, and the governed evidence. Complete synthetic fixture coverage is not complete market coverage or an independent statistical proof. An inadequate, missing, partial or incomparable baseline has no numerical spike claim. Missing engagement fields stay explicit and do not become zero metrics. Engagement is the measured interaction of users with a post, for example likes, comments and shares.

A withdrawal, an expiry or a current process, display or retention denial withholds the whole numerical comparison. The historical alert identity and outcome and the visible support limitations stay. Inbox messages contain no copied captions or source metrics. Source-free lineage and dynamic evidence rendering follow [the monitoring contract](monitoring.md#configured-quantitative-volume-assessments). No external notification transport is installed.

## Provisional semantic X assessments and alerts

**Recent X** links to `/monitoring/semantic-assessments`, independently of volume measurements. Trusted Python construction selects `monitoring_operator=True`, `monitoring_controversy_threshold=ControversyThreshold(...)` and the existing explicit shared `model_route`, `model_transport`, `model_credential` configuration. The default startup has no model route and no semantic thresholds, and it enables no paid call. Migrations install the semantic history with the shared cost prerequisites. Reads after a restart need no model access and no fixture access. The CLI can configure volume thresholds, but semantic model execution uses the trusted constructor.

| Route | Behavior |
| --- | --- |
| `GET /monitoring/semantic-assessments` | Latest 100 claims, and an exact-window form that is gated by the operator role and the threshold |
| `POST /monitoring/semantic-assessments` | One bounded provisional quality-controversy assessment, or a saved no-call or failure outcome |
| `GET /monitoring/semantic-assessments/{id}` | Original method, model and bounds, all prepared input IDs and the digest, exact governed excerpts, source timing and coverage, and attributable cost |
| `GET /monitoring/semantic-alerts/{id}` | Exact retained semantic alert. The unavailable history stays preserved |
| `GET /inbox` | Distinct semantic and volume messages next to task completions, up to 100 notifications for each method |

The POST accepts only `window_id`, `request_id` and CSRF. The current server actor, topic, threshold, model and rates, policy, tools and research authority cannot come from forms. Validation and conflict pages keep only the permitted escaped retry and window fields. A GET reopens the policy-aware history and makes no model or collection request. Identical retries and new requests for the same configured window never cause a reissue. This is also true after a lost response or a failed final alert commit.

The page labels all positions as **provisional automated interpretations**. It shows exact source spans with the original governed excerpts. Without a baseline, it records `change_status=not_assessed`. It separates a possible controversy from a quantitative measurement and from an independently verified sentiment (the positive or negative opinion in a text). Labels and quotations do not show semantic entailment, and they do not show Japanese-original or human usefulness.

The original configuration, collection bounds, source times, incomplete or unknown market coverage, unresolved inputs and all method limitations stay available for inspection. The page never hides a missing comparison behind a change claim.

If any actual input is lost, also unresolved text, the public reader withholds and permanently clears the dependent judgments. The retained outcome and alert identities stay visible, with unavailable derived findings. Retries and later support cannot create them again. Inbox messages are fixed source-free templates (provisional or unavailable), with no copied source wording. A model or accounting failure can keep real usage or uncertain liability, independently of usable results. See [the owner contract](monitoring.md#bounded-provisional-quality-controversy-assessments).

These local operations do not submit research or tasks, create campaigns, expand topics or promote recent evidence into the KB.

## Existing-KB alert investigations

Both retained alert detail pages have the action **Save existing KB investigation**. The server uses the original wording of the detection topic for one bounded literal query of committed permitted publications. This local read needs no enrichment approval. The form accepts only `request_id`, CSRF and an optional `include_synthetic=yes`. The server rejects forged query, topic, actor, campaign, enrichment and model authority, and it keeps the recognized retry context. The same-origin, Host and CSRF checks apply.

| Route | Behavior |
| --- | --- |
| `POST /monitoring/alerts/{id}/investigations` | Save the exact quantitative alert context and redirect to its immutable investigation |
| `POST /monitoring/semantic-alerts/{id}/investigations` | Save the same bounded journey for a provisional semantic alert |
| `GET /monitoring/alert-investigations/{id}` | Reopen after a restart. Explicit synthetic KB visibility needs `?include_synthetic=yes` |

Saved pages separate **Derived explanation**, **Recent monitoring evidence** and **Existing KB context**. They show the original window, capture and source dates, the acquisition, publication and query coverage, the exact memberships, the uncertainty and the gaps. Literal matches do not show causation or entity equivalence. New publications affect only new investigations. A current loss of policy withholds the dependent explanation permanently, but the safe lineage stays visible. The system does not reconstruct a denied source fact from stored prose.

The action offers no model, external-search, acquisition, collection, topic-expansion or campaign operation. [The monitoring contract](monitoring.md#existing-kb-alert-investigations) defines the limits of selection and lifecycle. Semantic usefulness and marketer usefulness stay unverified.


## Selected monitoring promotion

An explicitly configured monitoring operator sees unchecked capture checkboxes on `/monitoring/windows/WINDOW_ID`. `POST /monitoring/windows/WINDOW_ID/promote` accepts only CSRF, the request identity and 1–20 selected capture IDs. The named human, source policy, mapper and time authority come from trusted composition. The action does local normal ingestion and publication. It does no collection, makes no model call and creates no task or campaign. A recoverable error keeps the permitted selection and retry context.

The server does not echo denied source bodies into forms.

The redirect target `/monitoring/promotions/PROMOTION_ID` reopens a source-free original result after a restart. This does not depend on the route configuration or the operator status. The page shows partial and unavailable items. It links to the exact monitoring capture and window and to the source, run and publication lineage. New requests can reuse existing logical publications. The page labels denied earlier publications as unavailable, not as newly usable.

Historical outcomes do not show current permission. For current support, open an ordinary publication or query page. The offline fixture evidence needs the explicit `include_synthetic=yes` development visibility. The parent policy and withdrawal already govern those direct KB reads, and no synchronization with the promotion page occurs. See [the owner contract](monitoring.md#selected-recent-evidence-promotion).

## Periodic recent-X collection status

Recent topic pages now reopen **Periodic X polling** through `RecentPolling.read`. This view includes the exact activated topic revision, the operator, the enabled state, the next interval and the newest 100 source-free attempt states and receipts. Successful attempts link to the original governed window. All admitted attempts link to `/costs/OPERATION_ID` for unresolved commitments and final reconciliation. Reads after a restart need no live configuration or credential. If the optional polling tables are missing, the page shows no activated history, and older local databases stay preserved.

Activation, deactivation and periodic worker invocation are trusted Python operations that [the collection contract](monitoring.md#gated-periodic-live-recent-x) describes. Browser forms keep the existing offline manual-poll action and give no live authority. The default runtime startup makes no source request. The original window and observation readers still apply the current display, retention and withdrawal rules to source text. The source-free attempt history stays.


## Knowledge graph

**Graph** opens `GET /knowledge/graph`. Its `POST /knowledge/graph` has same-origin, Host and CSRF protection. It accepts these inputs:

- The request identity and literal text.
- Platforms, native namespaces and kinds.
- Capture dates.
- Bounds for members, entities and immediate relationships.
- Explicit synthetic visibility, which starts unchecked.

The server owns the actor, purpose, policy, method, model and acquisition authority. A recoverable error keeps the escaped recognized filters and drops forged fields. A search redirects to `GET /knowledge/graph/SEARCH_ID`. `?entity=OPAQUE_TOKEN` selects one entity. Development support needs `include_synthetic=yes` again.

The saved page reopens after a restart without provider or model configuration. Matches show the native identity. A selected node shows a directed one-hop adjacency layout, the details of immediate neighbors and the exact source support. Observed authorship, provisional derived mentions and human catalog associations keep distinct bases. They also keep exact spans, methods and catalog registration, and native, source and knowledge dates. Unknowns and the truncation of scan and result stay visible.

Entity filters select search matches. Direct neighbors can have other kinds or namespaces, and the system never infers that they are equivalent. The default stays one hop. The GET traversal form explicitly selects these values:

- 1–3 hops.
- The direction: incoming, outgoing or both.
- Node, relationship and work limits.
- Neighbor kinds, platforms and native namespaces.
- Relationship predicates and bases.
- Exact observation IDs.

Source filters narrow all displayed entity facts and edge support. Neighbor filters apply at each step. “Traversed relationships” keeps the same provenance for each edge and the directed endpoints, with detail panels for the reached entities. An explicit partial-view message and a flag for each bound identify truncation. An empty filtered adjacency stays visible.

Every entity link carries the current traversal controls and the explicit synthetic visibility. A content-free opaque token of the previous selection supplies “Back to previous selection”. After a restart, the browser back action and copied URLs reopen the same search, selection and filters. The navigation context saves no earlier label. Recognized valid filters and the opaque selection stay after recoverable GET errors, also the source filters. Invalid numeric bounds stay editable.

Invalid source IDs fail closed on the error page. The server rejects forged authority fields. The page labels navigation as current exploration, not as an immutable campaign decision. A change to graph filters never writes campaign membership. The work limit bounds the edge inspections after the existing finite support projection. It does not bound all database and projection work.

Every graph render uses the current checks of the owning graph reader for process, display, retention and current derivation. Denied or superseded support cannot leave cached labels or incident relationships. An unavailable selected token shows only an unavailable state. The exact original query link stays a separate, policy-aware view of historical evidence, and new publications need a new search. No graph route collects evidence, calls a model, submits a task or creates a campaign. [The graph contract](knowledge.md#governed-entity-graph) defines bounds and lifecycle semantics. The HTML graph views store no navigation state. Only the page route below stores state: a source-free page manifest in `knowledge_graph_pages` for each issued cursor (IDs, hop depths and counts; the cursor lives 900 seconds) and the pinned seed ordinals in `knowledge_graph_seed_pages`. [Branch and seed pages](knowledge.md#branch-and-seed-pages) gives the full rules.

`GET /api/v1/graph/searches/{search_id}/pages` is the only `/api/v1` graph route. It calls `KnowledgeGraph.page` with the server actor (see [Branch and seed pages](knowledge.md#branch-and-seed-pages)). Graph searches are still created only by the form `POST /knowledge/graph`; no `/api/v1` graph command route exists. Query keys:

- at most one time each: `root`, `cursor`, `generation`, `synthetic` (`true` or `false`), `direction`, `max_hops`, `node_limit`, `relationship_limit`, `work_limit`, `scan_bound`, `projection_member_limit`, `byte_limit`;
- at most ten times each: `predicate`, `basis`, `kind`, `platform`, `namespace`, `observation`.

Numbers are plain decimal digits without a sign or a leading zero. Any other key, a repeated single key, more than ten list values or a value that does not parse gives 400 `invalid_request` before the owner call. The owner codes `invalid_graph_page`, `invalid_graph_cursor`, `invalid_graph_branch`, `invalid_graph_entity`, `invalid_graph_selection` and `invalid_graph_traversal` give 400 `invalid_request` with retry kind `new-human-request`; `graph_search_not_found` gives 404 `not_found`; other owner codes give 503 `unavailable`.

Every page status, `restart_required` included, is HTTP 200 with the status in `data.status`. A page is a governed read: the `knowledge` owner supplies `checked_at`, the policy frontier and the display expiries. When stored search data cannot be read, `data` is only `{search_id, workspace_id, status: "stored_state_unreadable", checked_at}` with `content_state` `source_free`. With `byte_limit` at most 786,432, a response stays below the 1,048,576-byte limit; an oversize item appears only as its ID in `data.omitted_oversize`. The ID lists of a page (`seed_query_results`, `omitted_oversize`, `repeated_entity_ids` and `unavailable_ids`) have at most 2,000 IDs each and, with `memberships`, at most 2,500 IDs together, with a count in `data.list_truncation` ([ID-list cap](knowledge.md#branch-and-seed-pages)). The API error codes and the client registry do not change.

## Task pipeline lineage

Task detail links to the read-only `/tasks/TASK_ID/lineage`, which `TaskLineage.read` composes. The page separates queue acceptance, source collection, ingestion, publication and historical completion. It shows these items:

- The exact original authority and producer.
- Links to the attempt, run, observation and derivation, and to the method, version and date.
- Partial and quarantined input.
- Sanitized failure.
- Prepared support.
- Publication receipts.
- The actual recovery actors and their count.

After an interruption, a committed publication can stay visible next to a pending completion. An unchanged or empty result creates no invented new update.

`?include_synthetic=yes` explicitly enables the visibility of development support. By default, synthetic history is only metadata, and the page withholds source dates and publication navigation. Other query or authority fields and malformed visibility controls fail closed. The page shows content-free history. Source wording stays in the governed publication and evidence pages. Publication navigation needs current process, display and retention permission and current derivation health.

After withdrawal, expiry or supersession, historical published counts never become a claim of current usability.

Attributable cost panels use the existing exact operation detail of the task and attempt. They show actuals, forecasts, unresolved commitments and uncertainty, meter provenance, health and recovery, and unknown final billing, lag and bounds. Missing cost is unknown. The page does not add scopes into a total. Forecasts or declared bounds give no claim of an enforced ceiling or of zero overshoot. No GET executes work or needs a manifest, a source file or a credential.

Reads are independent committed owner frontiers. Source history, recovery arrays and cost-operation limits and truncation are explicit. See [the public contract](tasks.md#read-only-task-pipeline-lineage).

## Campaign workspace and evidence inspector

`GET /` shows the client campaign index, the campaign detail and the shared evidence inspector of S10. `smi_review.workspace.ReviewWorkspace` composes the public owner reads. It holds no SQL and infers no lease. The URL query holds the selection: `/?campaign=ID` opens a campaign, and `/?campaign=ID&candidate=ID` also opens the inspector for that comparison candidate. A `candidate` without `campaign` opens the index and the inspector. Back and Forward follow the query. A reload, a new tab and a reload after a server restart reopen the same screens. A value that is not a canonical UUID, or a `404`, shows the not-found text. `GET /` returns `503` with `database_unavailable` when the campaign store cannot be read. The workspace of `GET /` is translated: it is not wrapped in the English legacy mark (`legacy-content lang="en"`), and the page does not show the "This workflow is currently in English" notice. The legacy pages keep that wrapper and notice.

The new campaign index replaces the old home page. It does not show the "Loaded evidence" dataset panel or a total campaign count; both were removed on purpose. For each campaign it shows the objective, brand, target market, brief and shortlist versions, owner, creation time and a link to the detail. It also shows the empty text, the create-brief link and the "Load your evidence first" guidance when the dataset count or the catalog count is zero. The old campaign, comparison and shortlist pages and all form POSTs stay unchanged.

### Index and detail reads

- `GET /api/v1/campaigns` accepts only `cursor` and `limit`, each at most once. `limit` is plain decimal digits with a value from 1 to 100; the default is 25. A sign, a leading zero, an underscore, a space or an empty value gives `400` `invalid_request` before any owner read. The order is `created_at` descending, then `id`. `next_cursor` is an opaque keyset. Each campaign is returned once over all pages, and a campaign saved between two page requests is on no later page. A well-formed cursor after the end gives an empty list and a null `next_cursor`; the screen then shows the "no more campaigns" text, not the empty-campaign text. `data.inputs` holds `dataset_count` and `catalog_count`. A campaign whose current brief document cannot be read is `{campaign_id, unreadable: "campaign_brief_unreadable"}`, and the other items stay. The index uses the same document rule as the detail, including the criteria; the profile is not part of the index rule.
- `GET /api/v1/campaigns/{campaign_id}` returns `CampaignStore.read_campaign_overview`: the heads, the brief history, each comparison with its `source_mode` and its `candidates` (only `candidate_id` and `position`), and the shortlist metadata. It does no governed read, no purge and no write. `allowed_actions` holds `revise_brief` for a human actor, `open_planning`, and `inspect_comparison` when a comparison has a candidate.

Both reads are source-free. Each source or human text value is cut at 500 characters in the index and at 2,000 characters in the detail and the inspector, counted in Unicode code points. Each object with a cut value has `truncated_fields`, the list of its cut keys. A string entry of a list that holds human text, such as `document.platforms[]`, is cut too, and the object that holds the list lists that key. The judgment `reason` text in `derived.judgments` and `conflicts` is cut. Identities, codes, enum values and dates are never cut: member `reason` codes, `*_id` values, `*_ids` lists, `unknowns`, `product_ids`, `known_accounts`, `truncated_fields`, account-key identity fields and criterion `kind` and `id`. The rule uses the path of the value, so a judgment `reason` and a member `reason` are treated differently. A response that is still over 1 MiB after the cut fails with `response_too_large`. This is a known limit.

### Inspector read

`GET /api/v1/evidence/candidates/{candidate_id}` accepts only `synthetic` (`true` or `false`). The selection is one comparison candidate. This rule applies to both comparison modes, frozen-dataset and current-knowledge. A member is one observation of the candidate's support rows. One read returns at most 100 members, with the exact `total_members`, `returned_members` and `truncated`. Members after the first 100 are counted, and they are never read or listed. Their content-free retention and synthetic states still feed the body purge and the synthetic check. When `truncated` is true, the candidate body is withheld (`body_state` `withheld_truncated`). Thus a candidate with more than 100 observations shows no body. This is a known cost.

The read shows separate bases: `observed` (permitted source values with their stored `state`, one of `observed`, `not_returned`, `unavailable` and `removed`, and each date in its own key; `published_at` is the date of the item's own subject (the entity of the item's assertion) in the member's derivation: the stored text value of that subject's `published_at` field assertions with state `observed`, by `smi_ingestion.support.subject_published_at` through `IngestedEvidence.read(..., published_at=True)` under the display policy check. It is null when that subject has no such assertion (also when another post of the same observation has one), when its values differ, or when a stored value is not text (a number, list or object); it never comes from another date, another subject or the import time), `derived` (supported interpretations, the stored judgments and unknowns when `body_state` is `shown`, and a generated criteria profile), `human` (the exact human brief criteria, also when the comparison ran on generated criteria), `members` and `conflicts`.

- Member rule, in this order: a stored policy that cannot be read gives `unavailable` and `source_policy_unreadable`. A policy that does not permit display and retention, is revoked, or expires at or before the checked time gives `unavailable` and `source_policy_denied`. An interpretation that is no longer supported gives `unavailable` and `superseded_review_required`. A superseded derivation gives `review_required` and `superseded_review_required`.
- `availability` is `unavailable` when every returned member is blocked, `partial` when some are, `review_required` when only superseded members are present, and `available` otherwise.
- `body_state` is one of `purged`, `unreadable` (`candidate_body_unreadable`), `withheld_truncated`, `withheld_member_unavailable`, `withheld_review_required` and `shown`, in this precedence. A display-withdrawn member (`can_display = false`) withholds the whole body, which returns after the policy is restored; a revoked or expired member is a retention loss (`body_state: "purged"`): the stored body is purged and a later restored policy does not bring it back. In both cases the member counts as withdrawn, `availability` is `partial`, and the other members keep their observed values and interpretations.
- A stored account key that cannot be read gives `selection.unreadable` `candidate_identity_unreadable`; a brief that cannot be read gives `human.unreadable` `campaign_brief_unreadable`. A stored brief document, executable profile, candidate body or account key nested deeper than 32 levels cannot be read, and a stored judgment `reason` that is present must be a string. The detail then shows that brief as `{id, version, unreadable}` and the other values stay.

The envelope is governed, with a frontier keyed by `campaigns`, `ingestion`, and `knowledge` when a returned member has an interpretation. The dataset checks run for every frozen-dataset candidate before the member checks, through the content-free `EvidenceSetReader.check_dataset`: a candidate with no support members of a synthetic dataset (without `synthetic=true`) or of a dataset whose member count differs from its manifest is withheld like a candidate with members. Otherwise a candidate with no support members gives a source-free response with the stored judgments (the `empty` view). The envelope is withheld when every returned member is blocked (`reason` `restricted`, with member IDs and reasons), when a member is synthetic and `synthetic` is not `true` (`reason` `restricted`, `exclusion` `synthetic_evidence_excluded`), and for invalid owner metadata or a frozen dataset whose member count differs from its manifest (`reason` `unavailable`). A withheld `selection` has only `kind` and `candidate_id`. Source links are HTTP(S) with a non-empty host name and no user information, in any letter case of the scheme; a port without a host (`http://:80/p`) or an empty user name is refused; they are never fetched or embedded.

The owner validity ports read no source value:

- `IngestedEvidence.validity` (current-knowledge pairs come from `KnowledgeQueries.support_references`) and `EvidenceSetReader.validity` (frozen datasets) give the same result for equal member states: `checked_at` (the owner transaction time), an opaque `frontier`, `expiries` and the member states. A stored policy that cannot be read denies display and purges nothing.
- `KnowledgeQueries.validity` gives the support state of exact interpretation IDs.
- `CampaignStore.read_candidate_evidence` composes them in one transaction and applies the existing campaign purge. It returns the checked time, frontier and expiry list of each owner (`campaigns`, `ingestion`, and `knowledge` when a returned member has an interpretation) as the owner returned them. Only the returned members whose interpretations the knowledge owner still supports are nominated (`display_ids`) for the ingestion expiry list; the knowledge validity is read first for that reason.

Before the composition, `compose_governed` in `src/smi_review/api/contracts.py` checks every owner result: `checked_at` is a timezone-aware time, the frontier is a non-empty string, and each expiry is a timezone-aware time after that owner's `checked_at`. Each of these times must convert to UTC, and `checked_at` plus 300 seconds (the largest display age) must not overflow. A broken value of any owner withholds the read with `reason` `unavailable`. The envelope `checked_at` is the earliest owner checked time, and its expiry list is all owners' expiries together. The deadline is the earliest of `checked_at` plus `display_max_age_seconds` and every expiry. The ingestion expiries are those of the returned members that the read reports as `available` or `review_required`: their policy permits display and retention, and the knowledge owner still supports each of their interpretations. A member that is `unavailable` for any reason adds no expiry. A capture date of any age adds no expiry. The router takes its request time from the owner transaction, so a database clock ahead of the application host does not withhold the read. The frontier changes when, for a member, a process, display or retention flag, the revocation, the expiry, the retention purge, the derivation state or the interpretation state changes, and when the body is purged. It does not change for other events, for a restart or for time alone.

The inspector uses the shared freshness controller with one view per `candidate:ID` key. It shows one view state at a time: `loading`, `stale`, `unavailable`, `restricted`, `empty`, `partial`, `review_required` or `available`. The freshness reasons `invalidated`, `navigation` and `closed` show the unavailable text. An error while the lease is valid keeps the values; an error after the lease expired keeps `stale`. Every view state, body state, member reason and code has one entry in the finite maps of `src/smi_review/static/client/workspace.mjs`, and an unknown code shows the unavailable text. A governed response whose `availability` is not `available`, `partial` or `review_required` (an unknown value, null, missing or `unavailable`) shows the `unavailable` view state: the member IDs stay listed and no governed value is rendered. Screens create text nodes only, so stored text never becomes markup.

### Source capability reads

`GET /api/v1/source-capabilities` and `GET /api/v1/source-capabilities/{route_id}` accept no query key. A query, also an empty `?`, gives 400 `invalid_request` with retry kind `new-human-request`. A `route_id` that does not match `[a-z0-9-]{1,64}` gives 400 `invalid_request`. A well-formed ID that is not installed gives 404 `not_found` with retry kind `same-read`. An empty segment gives the router's 404 `not_found`.

Both reads are source-free, with `frontier: null`, `display_valid_until: null` and no allowed action. The list `data` is `{registry_version, configuration_digest, routes}`, and each route is its registry entry plus `readiness`.

Start a local server with a pilot configuration, then read both routes:

```bash
uv run --locked smi-review --config pilot.toml
curl -s http://127.0.0.1:8765/api/v1/source-capabilities
curl -s http://127.0.0.1:8765/api/v1/source-capabilities/tiktok-oembed
```

The server listens on `[review].port` (default 8765). The first response has `kind`, `content_state`, `allowed_actions` and `data` with `registry_version`, `configuration_digest` and `routes`. The second response has the `tiktok-oembed` entry with its `readiness` object. The registry entries and the readiness facets are described in [the source capability registry](source-integrations.md#source-capability-registry). `ReviewWorkspace` serves them through `SourceCapabilities` from pilot composition. A review app that has no pilot composition returns 503 `configuration_required`. `GET /readiness` is unchanged.

### Locale preference

`POST /api/v1/preferences/locale` takes `{request_id, expected_head, payload: {locale}}` and no other key. `smi_review.preferences.LocalePreferences` saves the locale (`en` or `ko`) of the local actor as an append-only revision in `review_locale_preferences`; `smi-ingest migrate` creates the table. `expected_head` is the current version, or null when there is no row. The receipt is `{status, locale, version}` with the status `saved` or `duplicate`. The same request ID with the same locale returns the original version, also after newer saves and a restart. The same request ID with another locale, or a stale head, gives `409` `conflict`. Another locale value gives `400` `invalid_request`. The command needs the CSRF header and the same Origin, like every API command.

The bootstrap returns `locale_preference`, the stored head of the actor. A row with a damaged locale gives a null `locale` with that row's `version`, and a save with that version as `expected_head` works. Both values are null only when no row exists; `locale_preference` is null when the read fails. An `expected_head` below 1, including 0, gives `400` `invalid_request`. A valid `?locale=` applies to that page only and leaves the saved row unchanged. Without it, the saved locale of the actor applies. A stored value other than `en` or `ko`, no row, or a failed read gives English. The language switch changes the page at once and sends the command; when the save fails, the page shows the unsaved notice and keeps drafts and IDs. A locale change renews no lease and starts no governed read.

## Shared pilot configuration and readiness

`smi-review --config PATH` and `smi-ingest --config PATH` use the same validated composition. See the [TOML schema and exact secret references](development.md#validated-pilot-configuration). `GET /readiness` returns only the configuration digest and, for each route, the source-free mode, installed state, missing local prerequisites and unverified live acceptance. The normal loopback Host, no-store and content protections apply. The route does no provider I/O, migration, catalog or cost setup, task admission or recorded activation. If missing referenced secrets prevent the server start, the read-only CLI also gives pre-start diagnostics.

The configured catalog is the default only for new campaign and investigation forms. Saved briefs keep their own valid pinned catalogs. The defaults for topic cadence and retention fill new forms and do not rewrite revisions. Criteria from the fixture model are visibly simulated, and they stay additive and explicitly selected. The deterministic ranking and the first-support selection of the fixture prove only the composition. Semantic model dispatch is unavailable for that fixture.

Existing constructor injection stays supported.

## Shared client foundation

The installed shell follows the approved layout A. It has destinations on the left, the existing workflows in the center and an evidence region on the right. The evidence region holds the shared governed inspector of S10 ([campaign workspace](#campaign-workspace-and-evidence-inspector)); without a selection it shows its empty text. `src/smi_review/static/client/*.mjs` are bundled ES modules with no build, CDN, downloaded fonts or browser storage. The single `navigation.json` registry defines destinations, groups, keys and English fallback labels. The existing server URLs and form enhancements stay active.

The shell uses Signal `#E6002A`, Petal `#F4ABAF`, Graphite `#3E3A39` and White `#FFFFFF`, system CJK fonts, text states, visible focus and reduced-motion rules. Technical checks do not establish the rendered quality.

### D1. Shell, locale and state

`entry.mjs` starts `shell.mjs`. `startShell(document, options)` consumes the actual bootstrap and marks the active destinations. The EN/KO buttons update the text, the safe attributes and the document language through `i18n.mjs`. They keep the control nodes, the criterion, record and request IDs, the semantic select values and the original human drafts. Legacy bodies stay explicitly `lang="en"`. The original source language does not change.

`?locale=en` or `?locale=ko` supplies the locale of that page only. Without it, the saved [locale preference](#locale-preference) of the actor applies, and English applies when there is no valid saved value. S10 adds this storage and the continuity across navigation. The notice states that existing feature bodies stay in English. This is a bilingual shell. It is not a claim that every legacy workflow is localized.

Client state holds only source-free identities, generations, presentation choices and original human input. Labels, tooltips, results and explanations that depend on source data are governed rendered copies. They do not belong in retained draft or position state, or in an offline snapshot cache. The server owns full page navigation. Future consumer modules own their reducers.

### D2. Versioned adapters and transport

`GET /api/v1/bootstrap` returns source-free navigation, the effective locale, the saved `locale_preference`, the locale choices, configured capability hints, display settings, the trusted workspace and reviewer context, and the process CSRF token. Capability hints give no authority and no claim of live readiness. The existing `/readiness` stays available independently, and the shell does not call a new readiness route. S04 installed no production API command, business receipt or table. S10 adds the campaign workspace reads, the inspector read and the locale preference command with its table ([campaign workspace](#campaign-workspace-and-evidence-inspector)).

`ApiRouter` accepts finite trusted `Route(method, pattern, parse, execute)` entries. Patterns full-match the version-relative path. Each parser validates its DTO and path captures. Handlers receive an immutable `RequestContext` with the configured actor, workspace and capabilities and a new server correlation UUID. Route registration and context do not come from HTTP. Public owners keep all decisions, SQL, concurrency and retry semantics.

Test construction supplies an explicit successful command route. This route is absent from production.

API POSTs need the exact local Host and a matching Origin, one `X-CSRF-Token`, the JSON content type, bounded framing and valid JSON. The server rejects duplicate or unknown command fields and forged identity before the handler. The common command fields are `request_id`, an exact `target`, `expected_head` and a typed `payload` where the route requires them. Requests and responses have a limit of 1 MiB, JSON nesting has a limit of 32, and transport reads have a limit of ten seconds. Client requests refuse foreign origins and redirects.

The form content type, the scalar CSRF and the recovery stay unchanged. All responses keep no-store, the restrictive CSP, escaping and validated external source links. The only CSP addition is `connect-src 'self'` for local API calls. The application does not fetch or embed a source URL.

Version-1 envelopes carry these fields:

- `api_version`.
- `kind` (`read`, `command`, `error`).
- The server `correlation_id`.
- The typed `data`.
- `allowed_actions`.
- The UTC `checked_at`.
- The opaque `frontier`, keyed by owner.
- The UTC `display_valid_until`.
- `content_state` (`source_free`, `governed`, `withheld`).

Source-free envelopes have a null frontier and deadline. Governed envelopes need complete owner metadata. A mixed result is governed, unless it is independently partitioned. Withheld results contain only explicitly permitted metadata. Responses about a command can carry the validated request UUID. Errors before the parse cannot echo an unvalidated identity.

`receipt` is an optional projection from the actual owner, not a new receipt store. The server removes it when its governed content is withheld.

Errors contain the fixed `code`, `phase`, `retry_kind` and `next_action`, and safe record and head metadata where applicable. Raw exceptions, messages, HTML, credentials, paths and provider handles are never UI error text. Unknown codes use a translated fallback. The server changes an unknown error code to the generic fallback `unavailable` and an unknown retry kind to the generic fallback `unknown-external-response`. The error codes are:

<!-- registry: api-error-codes -->
`invalid_request`, `not_found`, `csrf_required`, `unavailable`, `conflict`, `configuration_required`, `response_too_large`.
<!-- /registry -->

Six retry kinds stay distinct:

<!-- registry: api-retry-kinds -->
`same-read`, `exact-local-resume`, `new-human-request`, `operator-reconciliation`, `configuration-required`, `unknown-external-response`.
<!-- /registry -->

`createApi` provides `read(path)`, `command(path, {target, expectedHead, payload})` and `request(handle)`. When the client prepares a command, it takes a snapshot of the inputs, freezes them and generates a UUID. A send or a deliberate retry of the same handle keeps the path, target, heads, payload and UUID. A deliberate new command needs a new handle. The client never retries commands automatically. If an output failure occurs after a possible effect, the client keeps the request identity and reports uncertainty, not a recovery hint for a new operation.

Correlation IDs are only for diagnostics.

### D3. Catalogs and completeness

`catalogs.mjs` contains importable EN/KO objects. `createI18n`, `applyLocale`, `errorText` and `retryText` share the mechanism. Values are plain text with literal `{name}` placeholders. Translations use text and safe attributes, not HTML, and they never contain source captions or original human input. Missing or invalid runtime keys show a fixed translated unavailable text.

`tools/check_client.mjs` validates these items:

- Identical key and placeholder sets.
- Nonempty values.
- Actual literal translator and marker references.
- The complete navigation registry.
- The actual finite error and retry maps.

Unsupported dynamic references fail the check and do not bypass discovery. Consumers add a namespace and use literal keys or a finite map whose actual values the checker discovers. Do not keep a separate partial list of used keys. Before initialization, the source-free English fallback chrome stays usable. It does not claim that the Korean initialization succeeded.

### D4. Governed display validity

`createFreshness({clock, timers, maxAgeMs, intervalMs, events})` opens one controller for each semantic view key. Its read, show and withhold callbacks connect future governed consumers. It keeps only the key, the generation and the metadata, and it limits pending work to two reads. Refreshes for the same key coalesce, and invalidation or key changes fence old completions. Focus, navigation, explicit reads and bounded timers cause a revalidation. Close disposes timers and listeners and ignores late results.

A persisted page suspension clears dependent copies. A restoration causes a revalidation.

The validated configuration uses `[review].display_max_age_seconds = 30` and `revalidation_interval_seconds = 15`. Both are strict integers in 1..300. The interval cannot be greater than the maximum age. These are engineering defaults, not product freshness thresholds or source-retention policy. They are part of the effective configuration digest and the safe bootstrap.

A server deadline is not later than the checked time plus the maximum age. It is also not later than the expiry of each known actual-input dependency. Clients also use the monotonic elapsed time of the request, and they fire at an earlier actual deadline. Delays and backward wall clocks cannot extend validity. Missing, inconsistent or expired metadata, a known invalidation or a newer tombstone clears dependent rendered values. Earlier completions cannot restore them, also while another read is pending.

Locale changes and failed reads never renew the allowance. Selected IDs and original human drafts stay. Use the shared translated unavailable and recovery labels. A status that is genuinely source-free is independent. This is bounded display staleness, not zero-lag withdrawal across disconnected browsers.

S04 shipped source-free endpoints and a tested governed controller, not invented leases for legacy HTML. S10 adds the public owner validity ports for checked time, expiry and frontier (`IngestedEvidence.validity`, `EvidenceSetReader.validity`, `KnowledgeQueries.validity` and `CampaignStore.read_candidate_evidence`) and unconditional integration tests. The S10 evidence inspector (`GET /api/v1/evidence/candidates/{candidate_id}`) is the installed governed consumer of these ports. S10 also installed the locale preference with locale and selection continuity across navigation, and retired the legacy home page of `GET /`. Later governed consumers use or extend these ports. No foreign-owner SQL, capture-age proxy, fabricated policy revision or inferred lease is acceptable.

| Later consumer | Inherited integration obligation |
| --- | --- |
| S12 campaign decisions | Keep the original draft, record and request identity, the exact dependencies on all inputs and the owner heads. Add a catalog namespace and governed read tests |
| S15 conversations | Own the composer and thread reducer and the durable draft contracts. Reuse transport, i18n and freshness, and do not keep source snapshots |
| S18 graph | Own the library, camera and branch reducer. Keep the source-free selection and positions, and clear every governed label, tooltip and edge copy |
| S20 monitoring workspace | Use real topic and window authority and complete recent-policy metadata. Do not use capture time as display validity |
| S21 monitoring history | Own the series reducer, the method registration and the exact denominators. Govern series and summary copies with the same lease |
| S26 spending | Adapt the actual owner controls and reconciliation explicitly, and keep the distinct retry, health and liability semantics. Partition source-free accounting from governed support |
| S29 inbox/email | Separate source-free attention and channel state from governed publication links. No lease or failure can authorize delivery or a task reissue |

Each consumer adds EN/KO keys, replaces only its own legacy routes after parity and supplies its S25/S35 human checklist. See the [client human review checklist](client-review-checklist.md). Node tests, element-contract tests and HTTP tests prove technical behavior. They do not establish the layout, the actual enforcement of browser security, the pointer and focus behavior, the CJK quality at narrow widths or the human acceptance of language. U5 continues to decline browser automation.


### Literal scope adoption

When its optional text filter is blank, the existing question form derives a versioned scope automatically. No extra field or screen is necessary. Current comparison forms derive only from their saved human brief and exact catalog, independently of generated assessment profiles. Graph seeds share the governed query port. Their existing pinned query and coverage renderers show the compiler context, the actual work, member and account limits, and the continuation. They do not add a client cache of source values or provider authority.

The S04 obligations for the API envelope, errors, translation and source expiry stay unchanged. [Retrieval contract](knowledge.md#bounded-current-knowledge-queries).
