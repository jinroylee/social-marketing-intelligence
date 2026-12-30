# Campaign decision contract

[`smi_campaigns`](../src/smi_campaigns/__init__.py) currently owns these items:

- Internal campaigns. In marketing, a campaign is a planned set of promotion activities for a brand. In this system, a campaign is an internal planning record that a marketer makes.
- Immutable briefs. A campaign brief is the input record that a marketer writes to start campaign planning. The next section gives its fields.
- Visible criteria interpretations from a simulated model. A criterion is one rule that a brief uses to select creators. A creator is a person, group or organization that publishes content on social media platforms.
- Rule-based comparison drafts. A comparison evaluates candidate creator accounts against the criteria of one brief.
- Bounded supported LLM ranking.
- Attributed shortlist revisions from automation or from a human. A shortlist is a saved list of candidate creator accounts for a campaign.

See the [glossary](../GLOSSARY.md) for the full definitions of these terms. The public interface consists of `CampaignStore`, `Brief`, `Criterion` and `Selection`. The sections below describe this implemented contract.

The recommendation operation over the current knowledge base (current KB) saves deterministic ordered shortlists automatically, without human review or approval. If an operator explicitly configures a model route, the module also supports [bounded LLM ranking](#bounded-supported-llm-ranking). This ranking is verified with simulated I/O. Live receipts and human usefulness are not established.

## Implemented briefs and actors

`CampaignStore.start(brief, actor, request_id=...)` creates a campaign that a human writes, and its first brief. A brief must have these fields:

- the brand and product scope. A brand is the commercial identity under which a company sells products.
- the objective (the business goal of the campaign)
- the target market (the geographic market that the campaign addresses)
- the platform scope (the social media platforms that the campaign uses)
- at least one criterion

The catalog binds the Brand and Product references that a human configures. Each product ID must belong to the stated brand. A brief for a full brand can leave `product_ids` empty.

Each criterion has these values:

- a stable ID and a visible label
- a typed kind and an expected value
- an inclusion or exclusion operator
- a requirement flag
- an unknown handling

`unknown_handling="acknowledge"` permits an exploratory decision with an explicit gap. If a required criterion is unknown, `"defer"` blocks confirmation. Optional campaign dates, budget, currency and audience details stay human context or explicit unknowns. The audience is the group of people who see the content of a creator. Publication filters use a separate timezone-aware window.

`Brief.original_input` can keep the exact prose of the marketer together with those structured choices. The prose is human context. It is not an interpreted assessment or source evidence. When a caller edits the same need, the caller submits the same stable criterion ID again. If a caller adds or removes needs, the criteria of the successor change, but the historical IDs do not change. The browser keeps the IDs when a user edits rows or adds or removes neighboring rows.

When the module saves a new brief, it atomically records `campaign_briefs.executable_profile`. This is an immutable structured snapshot that `brief_id` and `brief_version` pin. `read_campaign` returns it together with the original brief document, author and time. `read_comparison` exposes the snapshot from its exact pinned brief.

Requirements, preferences, exclusions and explicit unknown policies keep the existing effects on caption judgments and human confirmation that the sections below describe. A caption is the text that a creator publishes with a post. Changed prose or changed structured choices are part of the request conflict checks. They create attributable successors through `revise_brief`. The application cannot supply or overwrite execution-version metadata.

The installed profile versions describe these bounded capabilities:

| Profile | Recorded version | Installed behavior |
| --- | --- | --- |
| Criteria | `structured-caption-criteria-v1` | Structured choices from a human, with the basis `human_structured_input`. The literal caption method is `campaign-caption-comparison-v1` |
| Ranking | `unranked-caption-comparison-v1` | Explicitly `unranked`. Accounts that the marketer knows come first, then other accounts in the dataset encounter order. There is no fit score and no ranked assessment |
| Fixed-observation coverage | `fixed-selected-observations-v1` | The historical configuration for descriptive comparisons. The sufficiency of a new generated shortlist is pinned separately under `supported-campaign-coverage-v1`. See [automatic coverage](#automatic-coverage-and-discovery). |

By default, the profile records these attributes as unknown:

- audience geography (the countries where the audience of a creator lives)
- fees (the price that a creator asks for the work)
- availability (if the creator can do the work in the campaign period)
- sales effectiveness (how well the posts of a creator cause sales)
- recent-post history

A structured need about audience, fees, availability or sales stays a need, even if its label looks like a fact. It cannot supply source support. For revisions from before the profile, the migration keeps `executable_profile=null`. Reads never reconstruct their historical method versions. A new brief revision records the installed profile. If a brief has no separate prose, its structured fields stay its original input, and the brief keeps its existing request identity.

Known accounts use exact platform, namespace and native string IDs. Handles (the user names that an account owner can change) are not identity keys. In the legacy frozen-dataset path, unsupported references can stay requested candidates with no observed evidence. In the current-KB path, they stay only discovery gaps. Creator discovery is the search for candidate creators that the marketer does not already know.

`revise_brief(..., expected_version=..., request_id=...)` appends a successor. It does not change an earlier question. If the expected version is stale, the operation raises `brief_version_conflict`. Only a trusted human actor in the configured workspace can start or revise a campaign. Automation can read and prepare a comparison for an existing campaign that a human started. Automation cannot save a human selection or confirmation.

`require_current_brief(campaign_id, brief_id, actor, expected_version=..., connection=...)` returns the exact current document and version of the human brief. It holds the share lock on the campaign until the transaction of the caller commits. Dependent task admission joins this transaction. Thus a concurrent brief revision cannot change the authorized campaign question between validation and acknowledgment. Historical or foreign combinations of brief and version fail with `brief_version_conflict`. Task retries reopen their original acknowledgment before this check for new admission.

The trusted application boundary supplies the local actor context. It is not hosted authentication. The local browser server makes the actor kind and identity itself, and submitted fields cannot grant them.

## Comparison preparation

### Reading comparison states


- **Satisfied:** Literal evidence matches an inclusion criterion. Semantic review stays provisional.
- **Not satisfied on evidence:** Literal evidence matches something that the criterion excludes.
- **Unknown:** The selected evidence cannot establish the criterion. If a mention is absent, this does not prove that an account fails the criterion.
- **Required:** A confirmation constraint. If a required criterion is unknown and its handling is `defer`, it blocks confirmation. If its handling is `acknowledge`, an exploratory selection is permitted with an explicit acknowledgement. If evidence contradicts a required exclusion, it blocks confirmation.
- **Marketer known / retrieved / both:** The brief supplies the account, the system gets it from the chosen dataset, or both. “Retrieved” does not mean that the system discovered the account online autonomously.
- **Provisional:** An interpretation still needs semantic review. This status is separate from the draft or confirmed status of a shortlist.
- **Review required:** The supporting evidence is unavailable or superseded. The historical identity and permitted audit information can stay, but the dependent wording is withheld.


```mermaid
flowchart LR
    Human[Marketer] --> Brief[Exact brief revision]
    Brief --> Compare[Rule-based comparison]
    Evidence[Frozen evidence process view] --> Compare
    Knowledge[Exact knowledge run] --> Compare
    Compare --> Draft[(Pinned comparison draft)]
    Draft --> Review[Human review and unknown acknowledgement]
    Review --> Save[Transactional version-checked save]
    Save --> Shortlist[(Draft or confirmed shortlist revision)]
```

`prepare_comparison(campaign_id, brief_id, knowledge_run_id, actor, request_id=...)` pins these items:

- the current brief
- the exact knowledge run
- the dataset ID and digest
- the enumerated actual membership of observations
- the method and version
- the actor and time of the preparation

The catalog must match the brief. Comparisons for an old brief stay readable. After the campaign question changes, they cannot confirm a new decision.

The method is explicitly `rule_based`, version `campaign-caption-comparison-v1`. Candidates come from two sources: exact references that the marketer knows, and accounts that are observed in the supplied scope of dataset, platform and publication. The origin is `marketer_known`, `retrieved` or `both`, relative to that campaign. The module does not show a requested account without evidence as successfully discovered. If a publication window has no records, the result has no retrieved candidates. This is not an assertion that the market has no activity.

Each criterion has one of three states:

| State | Meaning |
| --- | --- |
| `satisfied` | A current, unambiguous interpretation supports the requested literal inclusion criterion in the selected captions |
| `not_satisfied_on_evidence` | An observed matching mention or marker contradicts a requested literal exclusion |
| `unknown` | The bounded evidence and method do not establish the criterion. If no match is found, this is not automatically a negative claim |

The supported kinds are these:

- mentions of a Brand, a Product or a topic
- evidence of kana script (the Japanese phonetic characters)
- literal PR markers and Qoo10 markers. A PR marker is a text label in a caption that marks the post as advertising. Qoo10 is an online marketplace.

The [knowledge method](knowledge.md) gives the exact meaning:

- A mention of a product family (a product line) does not establish a variant (one specific version of the product, for example one shade).
- Kana does not prove the caption language or the audience geography.
- A PR marker does not establish a paid contract.

Semantic review stays provisional. With this method, other typed needs stay unknown: caption language, audience, fees, availability, sales, history and custom criteria.

By default, every candidate shows these items as unknown: audience geography, fees, availability, sales effectiveness and complete recent-post history. It also shows the unknown criteria that are not met. The method does not calculate a global creator score, a creator-average performance (an average result over all posts of a creator) or a sales prediction. Evidence panels use policy-aware readers to return these items: exact IDs of interpretations and source assertions, original spans, source references, and publication and capture times.

Before preparation commits source-dependent copies, it checks the process and retention permissions and the current derivations. It locks the source support. If a withdrawal or correction races with it, preparation rejects the request with `comparison_support_changed`. New work uses a new request ID and can pin a newly prepared knowledge run. If a caller repeats an identical request, the operation returns the original draft.

## Current-KB comparison

`prepare_current_comparison(campaign_id, brief_id, actor, request_id=..., interpretation_id=None, include_synthetic=False, max_age_seconds=None, connection=None)` prepares an additional comparison over the current committed knowledge. It uses these inputs:

- the exact current human brief
- optionally, the successful immutable model criteria interpretation for that same brief, if a caller explicitly selects it
- the existing deterministic caption criteria

It does no acquisition, model dispatch, ranking or automatic shortlist save. Legacy `prepare_comparison` and its frozen-dataset behavior stay supported.

The campaign owner calls public `KnowledgeQueries.search` and `account_support`. It never queries knowledge or ingestion tables. Retrieval derives interests from the original human brief and the exact catalog. Then it examines a bounded window of the committed frontier, with a default of 5,000 combined inspections of metadata and candidates.

Retrieval pins at most 100 support bundles. It first admits the best supported bundle for each account. Then it admits more bundles in round-robin order, up to three for each account.

Relevance gives priority to support, and an earlier brand mention is not necessary. Account candidates have a maximum of 100. The result reports association inspections, continuation and truncation separately. Generated executable profiles stay assessment input and cannot expand retrieval terms.

Retrieval and account selection enforce the platform scope. The inclusive publication window of the brief applies to the observed source publication dates. A configured window excludes observations whose publication date is unknown. The module evaluates brand and product needs through the recorded criteria. It does not infer them from language or geography.

The result contains at most 100 stable account identities, each with a platform, namespace, kind and native ID. The pinned account-support selection gives their order. The result is explicitly **unranked** for campaign fitness (how well a creator fits the campaign). The comparison coverage pins the scope digest, the compiler and catalog contexts and the exact query reference. Retries reopen before catalog reads. The result reports candidate bounds and retrieval bounds independently.

One current ingested observation that supports an account identity is sufficient, if process and retention are permitted for it. Two kinds of items establish identity. The first kind is account subjects on assertions (also with missing profile fields) or on metrics. The second kind is observed assertions about the author account of a post. Mutable handles and URLs do not establish identity. Full profiles, captions, interpretations, fees and history are not prerequisites.

Caption claims must belong to the account or author subject of the candidate and to the exact catalog. The module records unsupported or out-of-scope marketer references as `coverage.discovery_seeds`, never as supported candidates. Missing attributes stay explicit gaps, and unknown contracts are also gaps. Kana, language and PR markers do not establish audience, contracts or sales.

Each candidate keeps its exact actual support manifest and its source capture, as-of and ingestion dates. The linked `knowledge_query` exposes these items:

- the IDs of publications, observations, derivations, assertions, metrics and interpretations
- the method, catalog and publication versions
- the original retrieval coverage
- the current health

Freshness uses the source capture time. If the threshold is omitted, freshness is `not_assessed`. Ingestion and publication do not renew it. Candidate explanations keep the selected freshness assessment. The original human and generated profiles stay exact. `execution_profile` separately records the actual items of this run: the `current-kb-caption-comparison-v1` method, the brief and profile versions, the unranked order and the bounded coverage.

A required observed exclusion gives `excluded_on_required_evidence`. A required unknown with `defer` gives `deferred_unknown_requirements`.

In all other cases, the displayed assessment is `eligible_with_explicit_gaps`. It keeps the acknowledge or defer policy of each criterion and its status as a requirement or preference. These states do not imply human acknowledgment or ranking. If there are zero candidates, the module records `no_eligible_supported_accounts_in_campaign_scope`, keeps the discovery gaps and saves a readable empty comparison. It does not assert that the market is empty.

Preparation holds these locks until the draft and the result commit: the campaign head, the workspace publication frontier, the source policy and the exact derivations. A concurrent publication or withdrawal serializes before the selection or after that commit. An identical retry returns the original draft before it checks for a newer brief or KB. A changed retry conflicts.

A reopen never refreshes the membership, order, explanations, brief, profile or support. The current display and process permissions and supersession still govern visibility. A retention withdrawal permanently purges copied bodies and dependent human reasons. An explicit new request can reconsider the support that is currently permitted.

## Automatic deterministic shortlist persistence

`recommend(campaign_id, brief_id, automation_actor, expected_brief_version=..., expected_shortlist_version=..., request_id=..., interpretation_id=None, include_synthetic=False, max_age_seconds=None)` compares the current permitted KB support. In the same transaction, it automatically saves an ordered `generated` shortlist revision. It needs an existing campaign that a human started, and a trusted automation actor. There is no action for human save, review, approval, confirmation or unknown acknowledgement. The browser makes its actual producer on the server. Strings from forms or models cannot select the identity, status or method.

The operation uses `prepare_current_comparison(..., connection=...)` again. It keeps these parts of its behavior: exact query membership, source-only eligibility, the selected profile (human or generated), freshness and policy locks. It selects only `eligible_with_explicit_gaps` candidates and keeps their relative order from the comparison.

Required observed exclusions and required unknowns with `defer` stay in the pinned comparison, but the operation does not select them. Unknowns with `acknowledge` stay explicit gaps. Automation never represents them as human acknowledgements. The operation adds no reference that is not ingested to make a result nonempty.

The revision pins these items:

- the actual `actor_kind=automation`
- the producer and time
- the exact brief, comparison and profile
- the method `current-kb-deterministic-shortlist-v1`
- `ordering=comparison_order`

Ordered selections use zero-based positions, `reason_basis=automated_deterministic`, a deterministic rationale, interpretation support IDs and empty `acknowledged_unknowns`. The rationale, explicit gaps, exact support manifests and query and source versions reopen through the immutable comparison, with its current policy overlay. The execution profile stays explicitly **unranked**. Positions show the deterministic encounter order. They are not an LLM assessment or a global creator score.

Every successful request saves a revision, also when the revision is empty. Its source-free `selection_summary` keeps the counts of candidate, selected, excluded and deferred accounts. It also keeps the empty reason (`no_supported_candidates_in_scope` or `required_criteria_not_met`). The linked comparison keeps the discovery seeds and the bounded coverage. An empty result does not establish an empty market and does not start acquisition.

The outer shortlist request owns retries. Its nested comparison gets a fresh identity that the server creates. Thus a comparison request that a client selects cannot supply a historical assessment. The campaign head, query selection, comparison, selections and revision commit atomically while the publication and source locks are held. If a write fails, no partial comparison or shortlist stays.

A new request checks both expected heads and the exact current brief. An identical request reopens the original saved revision before reassessment. This is also true after a restart, a newer brief, a successor shortlist or later publications. Under that identity, a change to one of these items raises `shortlist_request_conflict`: the body, expected versions, profile, freshness, synthetic visibility or actor. A stale new request raises the related brief or shortlist version conflict. For the tool caller (`unique_in_workspace=True`), one request identity names one revision in the workspace. Under a lock on the request identity, a revision of another campaign that holds it raises `shortlist_request_conflict`. This is also true for two concurrent requests. For other callers, request IDs stay scoped to the campaign.

The migration keeps the existing human statuses, authors, timestamps, IDs, reasons, acknowledgements and history. Legacy rows get the factual human producer kind, because the prior interface was only for humans. For historical rows, the method, order, selection summary and positions stay null. The migration invents no earlier order or endorsement. `read_campaign` exposes the actual provenance of the revision. `read_shortlist` adds the order, the selected outcome, the exact profiles and the rationale, gaps and manifests that are currently permitted.

## Bounded supported LLM ranking

`recommend_ranked(campaign_id, brief_id, automation_actor, expected_brief_version=..., expected_shortlist_version=..., request_id=..., interpretation_id=None, include_synthetic=False, max_age_seconds=None)` adds one bounded journey in which a model assesses candidates. It first prepares the same deterministic current-KB comparison as `recommend`, with the same required exclusions and required unknowns with `defer`. Supported accounts with incomplete data stay eligible if their unknown policy accepts the unknown as a gap. Unsupported references stay discovery gaps. It uses one installed profile (`supported-criteria-order-v1`), at most 100 eligible candidates and the existing explicitly configured Responses transport. It does no discovery and no acquisition, and it uses no tools and no secondary judge.

The model gets these inputs:

- the exact brief
- the immutable human or generated criteria profile that is explicitly selected
- the inputs of eligible candidates: account identities, deterministic criterion states, their permitted interpretation IDs, unknowns, exact support manifests and source dates

The model orders every eligible candidate exactly once. The installed schema `campaign-supported-ranking-v1` permits one constrained reason for each criterion:

- `supported_fit` only for a satisfied criterion with its own nonempty support subset
- `contradicted_preference` only for an observed optional exclusion with its own citations
- `limited_evidence` only for an unknown criterion without citations

Each of these items makes the full assessment invalid:

- duplicate, missing or invented accounts
- foreign or invented citations
- omitted or foreign criteria
- factual prose
- fields that carry authority

The server renders the reasons from validated codes. Citation membership alone never validates arbitrary model prose.

This is a relative judgment of fit that a model generates over existing provisional caption criteria. It is not independent verification, a universal creator score or a richer semantic analysis of accounts. Audience geography, fees, availability, contracts, sales effectiveness and complete recent history stay unknown. The model cannot remove recorded gaps, weaken deterministic eligibility or create human acknowledgements.

The actual request has no tools, state or storage. It has finite bounds for bytes, deadline and output, and it has no paid preflight or retry. Shared `smi_campaigns.responses` owns the concrete mechanics of the route, HTTP, envelope and usage. Criteria interpretation keeps its public imports. Both consumers use the same `UsageAccounting` contracts for admission, metering and reconciliation of final evidence.

Before provider I/O, a `campaign_ranking_assessments` claim that the campaign owns and a fresh comparison identity that the server owns commit. Its exact request and producer identity owns every retry. Concurrent identical requests reopen the in-flight attempt. While that campaign has an in-flight or interrupted claim, another generation is blocked.

After monetary contention, the shared admission `dispatch_guard(connection)` reopens the exact persisted eligible inputs. It applies the current process, display and retention permissions and the current health of derivations and required interpretations. The source locks stay held until the dispatch commits. A refusal records `ranking_support_changed_before_dispatch` with no model call, no usage and no outstanding liability. The durable blocked claim owns retries. No database transaction or lock spans provider I/O.

Before the save, the owner repeats all input checks and checks the current brief and shortlist heads again. Stale or withdrawn results cannot publish a shortlist. If the model output is invalid, incomplete, refused or stale, the owner still records valid reported usage in accounting. If the transport is uncertain or metering is missing, the existing cost liability stays.

A valid result automatically saves a `generated` shortlist with these items:

- the actual automation producer
- the zero-based model order
- the method `current-kb-supported-ranking-responses-v1`
- the exact criteria and ranking profiles
- the model, schema and configuration
- the validated reasons, the gaps and the governed assessed inputs

The original comparison keeps its truthful deterministic unranked execution. The execution profile of the shortlist separately records the actual validated model ranking. A batch can be empty, or all its candidates can be excluded or deferred. In that case, the operation saves a truthful empty revision with `ranking=not_assessed_empty_batch` and `model_status=not_called_empty_batch` and `ordering=empty_eligible_batch`. This needs no model route and creates no cost operation. It does not claim a successful nonempty LLM assessment.

`read_ranking_assessment` exposes the source-free outcome of the attempt, configuration, cost and producer. It also exposes the candidate inputs and judgments that are currently permitted. `read_campaign` lists attempts. `read_shortlist` links its exact assessment. Malformed, unavailable, failed, refused, incomplete, stale and uncertain outcomes stay visible, with no fallback shortlist.

If a crash occurs after dispatch or during the final save, the durable claim stays in progress with an unknown outcome. The owner never automatically reissues the request, recovers a missing response or invents a completed ranking. A completed retry reopens the original saved revision. This is also true after a restart, new KB publications or new brief or shortlist heads. A change to the identity payload or actor conflicts. A fresh request checks both heads and can save an attributable successor.

The candidate copies `ranking_input` and `ranking_judgment` inherit the exact dependencies of the comparison. If the current display policy denies display, the owner hides them and the dependent reasons. If support is superseded, review is necessary. A retention withdrawal purges them together with the comparison body and the saved reason.

The permitted membership and order, the producer and the source-free provenance of the method and cost stay pinned. Restoration or retry never reconstructs purged copies from another store. Cleanup is synchronous on public reads and commit checks, with the same limits as comparison cleanup. Live credentials, rates, account readiness, receipts and human validation of language and usefulness stay separate prerequisites or results. Default verification uses only synthetic rates and credentials and intercepted external I/O.

## Human shortlist persistence

`save_shortlist(comparison_id, selections, actor, confirmed=..., expected_version=..., request_id=..., source_shortlist_id=None)` saves an unconfirmed human draft or appends a confirmed revision. The initial expected shortlist version is zero. Each later save must name the current head. A stale competing edit raises `shortlist_version_conflict`.

Curation is optional. In curation, a human selects and orders accounts from an existing shortlist. Curation supplies `source_shortlist_id`, the exact current shortlist revision from the same campaign and comparison. The submitted `Selection` tuple defines the new order of accounts. An empty tuple is permitted as a deliberate deferral. The save records a new human revision with these items:

- that nullable predecessor link
- the method `human-shortlist-curation-v1`
- `ordering=human_selected_order`
- zero-based positions
- reasons and acknowledgements that the human supplies

The execution profile labels the order `human_selection`. These items do not change: the original comparison, the generated order and producer, the model assessment, the exact support and the absence of human review. Curation does no acquisition and no model I/O. A draft asserts no human review. `confirmed=True` stays a separate human decision with the requirements below.

A new curation checks the current shortlist head, the version of the source revision and the current brief of the comparison. A caller cannot retarget a historical source to a newer head through a change of the expected version. An identical retry reopens the original before those checks for a new save. Under that identity, a change to one of these items conflicts:

- the source
- the ordered selections, reasons, citations or acknowledgements
- the synthetic visibility or the confirmation
- the expected head or the human actor

The shortlist readers and the campaign-history readers both return the source link. If a save omits it, the save keeps the retry identity of the prior human operation, and the order and method stay unrecorded. The migration adds only the nullable source link. It never infers a predecessor or an order for historical rows.

Copied and edited human reasons inherit every pinned dependency of the candidate. This includes source-only support without caption interpretations. A new curation can keep the membership of an unavailable account without a reason, citations or acknowledgements. It cannot submit source-dependent text again when the candidate is unavailable, superseded, unprocessable or undisplayable. Confirmed selections still need positive relevance support. Public reads and retries never reconstruct purged text.

For each confirmed account:

- It must be a candidate of this exact comparison.
- A nonempty human reason must cite at least one current positive relevance interpretation from the judgments of that candidate. The module rejects invented support and support from a different candidate.
- The human must acknowledge all recorded unknowns. Submitted acknowledgements can refer only to those declared unknowns. A required contradicted exclusion or a required unknown set to `defer` prevents confirmation.
- Its support must still be processable and displayable. The brief of the comparison must still be current.

The module labels a human reason `human_supplied`. Confirmation records an internal selection. It does not independently validate each sentence of that reason or its supporting semantic interpretation. An empty selected set can record a deliberate deferral. Automation cannot set the confirmation state through this action.

A save locks the campaign head and validates the expected versions. Then it commits these items together:

- the revision and the selected membership
- the exact links to the brief and the comparison
- the supporting interpretation IDs and the acknowledged unknowns
- the human actor and the timestamp

An identical request retry returns the original revision, even if the head moved forward after the save. If a caller uses an ID again with a different payload or actor, the module raises a request conflict. The scope of a request ID is the related action and campaign. The scope of a campaign-start ID is the workspace.

Edits, new evidence or changed judgments create successor records for the brief, comparison and shortlist. The old selected membership and the reviewer attribution stay available for inspection. `read_campaign`, `read_comparison` and `read_shortlist` reopen the records from the database after process restarts.

## Source-policy overlays and cleanup

Comparison candidates keep explicit dependencies on observations, source assertions and interpretations. Copied candidate bodies, assessed ranking inputs, validated judgments and automated or human reasons inherit the policy of that support. A current read checks the permission for the purpose, the derivation health and the knowledge interpretations that still exist.

If support is denied, the read hides the candidate body, the reason, the evidence excerpts and the dependent explanations. It returns metadata that shows them as unavailable. A superseded derivation needs review. A retention withdrawal, expiry or revocation purges the stored candidate body and the related saved reasons. These items stay: account references, membership, order, producer, method, source-free selection counts, times and permitted audit and support IDs. A retry of the same request never rebuilds a purged explanation.

Redaction is conservative at the scope of a candidate. If any cited observation is withdrawn, the module withholds the copied candidate explanation and its saved reasons. It does not guess which sentences can stay. An explicit successor comparison can reconsider evidence that is still permitted, with its own provenance. Reconciliation runs synchronously on reads and saves of comparisons and shortlists. It does not claim a background deletion service or a complete cleanup of files that the operator manages.

## Local operator workflow

Migrate the database and prepare the knowledge of the frozen sample. Then run these commands:

```bash
uv run smi-ingest migrate
uv run smi-ingest start-campaign examples/campaigns/hero-cushion-brief.json --request-id campaign-1
uv run smi-ingest prepare-comparison CAMPAIGN_ID BRIEF_ID KNOWLEDGE_RUN_ID --request-id comparison-1
uv run smi-ingest inspect-comparison COMPARISON_ID
uv run smi-ingest save-shortlist COMPARISON_ID selections.json --expected-version 0 --request-id selection-draft
uv run smi-ingest save-shortlist COMPARISON_ID selections.json --confirm --expected-version 1 --request-id selection-confirmed
uv run smi-ingest inspect-shortlist SHORTLIST_ID
```

The IDs come from the results of the preceding commands. `selections.json` is a list of `candidate_id`, `reason`, `support_ids` and `acknowledged_unknowns` values. A human takes these values from the review of that comparison.

An empty selection is `[]`. Submitted selection JSON cannot supply actor or confirmation fields. The console commands run as the named trusted local human operator. `--actor` records the attribution.

The [local browser surface](local-review.md) implements this workflow over the same public actions. `list_campaigns` returns the heads and the human brief context. With `limit` (1 to 100) and an optional `after` keyset `(created_at, campaign_id)` it returns one page; `campaign_page` returns the same page with its transaction time and next keyset, and marks a brief that cannot be read as `campaign_brief_unreadable`. `read_campaign_overview` is the source-free detail: heads, briefs, comparison candidates (ID and position) and shortlist metadata, with no governed read or write. `read_candidate_evidence` composes the owner validity reads for one candidate's display evidence and applies the existing purge; see [the inspector contract](local-review.md#inspector-read). `read_campaign` includes the history metadata of comparisons and shortlists and the saved outcomes of original-input interpretations.

[Monitoring](monitoring.md) (the continuous observation of market evidence) operates independently. [Campaign planning](planning.md) adds proposed plans and human notes. It uses public `shortlist_support` for content-free dependencies. No action contacts creators, activates campaigns (starts the real external campaign) or calculates outcomes (measured business results, for example sales).

## Campaign decision routes

S12 serves the campaign decision journey through the routes R1 to R19 of [local review](local-review.md#campaign-decisions). `smi_review.decisions.DecisionWorkspace` maps each route to one public owner call. It holds no SQL, and the owners keep their rules, locks and retry semantics. The configured human reviewer starts commands and saves curation. The server automation actor prepares comparisons, recommends, regenerates and admits discovery. No request field selects an actor, a producer, a model, a provider, a cost control or an acquisition authority. Every S12 command uses `include_synthetic=False`.

| Row | Route | Owner call |
| --- | --- | --- |
| R1 | `POST /api/v1/campaigns` | `CampaignStore.start` (human) |
| R2 | `POST /api/v1/campaigns/{campaign_id}/briefs` | `revise_brief` (human) |
| R3 | `POST /api/v1/campaigns/{campaign_id}/interpretations` | `interpret_criteria` (human) |
| R4 | `POST /api/v1/campaigns/{campaign_id}/comparisons` | `prepare_current_comparison` (server automation) |
| R5 | `POST /api/v1/campaigns/{campaign_id}/recommendations` | `CampaignRecommendations.recommend_with_disposition` (server automation) |
| R6 | `POST /api/v1/shortlists/{shortlist_id}/curations` | `save_shortlist` with `source_shortlist_id` and `confirmed=True` (human) |
| R7 | `POST /api/v1/shortlists/{shortlist_id}/discovery-admission` | `CampaignRecommendations.admit` (server automation) |
| R8 | `POST /api/v1/regeneration-offers/{event_id}/accept` | `CampaignRecommendations.regenerate` (human initiator, server automation producer) |
| R9 to R12, R17 | Brief, history and interpretation reads | `read_brief`, `brief_page`, `shortlist_page`, `read_interpretation_view`, `interpretation_page` of `smi_campaigns.reads` |
| R13, R14 | `GET /api/v1/comparisons/{comparison_id}`, `GET /api/v1/shortlists/{shortlist_id}` | `read_comparison` and `read_shortlist` with the owner validity ports (governed); the R14 `disposition.task` reads `AcquisitionTasks.read` |
| R15, R16 | `GET /api/v1/regeneration-offers/{event_id}`, `GET /api/v1/regenerations/{request_id}` | `CampaignRecommendations.offer_view` (over `smi_campaigns.reads.offer_context`) and `read_regeneration` |
| R18 | `GET /api/v1/brief-options` | `KnowledgeStore.list_catalogs`, the configured `default_catalog_id` of `ReviewApp` and `KnowledgeStore.catalog` of the chosen catalog (S12-P1, S12-P4) |
| R19 | `GET /api/v1/campaigns/{campaign_id}/comparisons` | `comparison_page` of `smi_campaigns.reads`: comparisons newest first and the 20 newest ranking assessments with their count (S12-P2, S12-P3) |

**Explicit interpretation selection.** R4, R5 and R8 take `interpretation_id`. Null uses the structured human profile. An ID uses that succeeded interpretation of the same current brief. Nothing selects an interpretation by default. R12 reports `selectable` true only for a succeeded interpretation of the current brief.

**Method.** R5 needs `payload.method`, `deterministic` or `ranked`, as the person chose. The server has no default method. A ranked status other than `succeeded` saves no shortlist and runs no deterministic recommendation. R8 has no method field and uses the saved method of the original shortlist.

**Save first, then disposition.** R5 commits the shortlist before the discovery admission. `recommend_with_disposition` catches every failure of the admission after that commit: an owner code, a database error, `OSError` or another exception. R5 then returns the saved shortlist with the disposition `not_recorded`, and `allowed_actions` holds `retry_discovery_admission`. `CampaignRecommendations.disposition` returns `not_applicable` for a human revision, `not_recorded` when a generated revision has no disposition row, and else the stored `not_needed`, `refused` (with its reason) or `submitted` (with `task_id`). R7 (`POST /api/v1/shortlists/{shortlist_id}/discovery-admission`) records an admission only when the disposition is `not_recorded`. In every other state it returns the current disposition and writes nothing. R7 never makes a second admission. An exact replay of R5 makes no admission. The installed `CampaignRecommendations.recommend` keeps its behavior: it raises an admission failure for a later retry.

**Curation.** R6 saves only a confirmed human revision of the named source shortlist. R6 refuses repeated `support_ids` or `acknowledged_unknowns` with the reason `invalid_selection`. Without `payload.confirmed` true, R6 saves nothing. The legacy browser draft save is retired. The owner operation `save_shortlist` with `confirmed=False` and the `smi-ingest save-shortlist` command still save an unconfirmed draft.

**Regeneration offer.** R15 (`GET /api/v1/regeneration-offers/{event_id}`) reads `offer_view`: the `regeneration_offer` items with a source-free campaign context that reads no brief document, profile or interpretation JSON. R15 lists the 20 newest succeeded interpretations and the 20 newest actions, newest first, each with a count of all entries and a truncated flag. It offers `accept_regeneration` only while the completion offers regeneration and no successor exists. R8 (`POST /api/v1/regeneration-offers/{event_id}/accept`) calls `regenerate` with the current heads. An event has at most one successor. When an R8 of an event has saved a successor, a later R8 of the same event with a new request ID and the current heads returns that first outcome as `duplicate` and saves nothing. The offer never changes the saved shortlist.

### Decision route limits

- Heads: each `expected_head` value is an integer from 1 (brief) or 0 (shortlist) to 9,007,199,254,740,991. A larger value gives 400 `invalid_request` and saves nothing.
- Request IDs: one request ID names one S12 command in the workspace. The facade reads every record of the ID through `smi_tasks.campaign_request_records` before the owner call. A record of another command, the other R5 method or another campaign gives 409 with the request-conflict reason of the command that was sent.
- Reply budget: every S12 reply is at most 1,048,576 bytes. A read shows a stored item or value that cannot fit in these bytes as `{"state": "unreadable", "code": <code>}` and answers 200, never 500 for size. A capped list of a read (R9 and R15 interpretations, R15 actions, R18 catalogs, brands, products, topics and markers, R19 ranking assessments) stays a list: the values of its items become unreadable first, the identity keys stay, an oldest item leaves only when that is not sufficient, and the truncated flag is true when the list holds fewer items than its count. Every command refuses a body string with U+0000 or a lone surrogate with 400 `invalid_request`.
- History pages (R10, R11, R17 and R19): `limit` is from 1 to 50, default 20, newest first. The R19 cursor is the ID of the last comparison of the campaign (`invalid_comparison_cursor` for another ID). A version cursor is an integer from 1 to 2,147,483,647. A page holds fewer items when the next item would make the response larger than 1,048,576 bytes.
- Comparison and selected-item pages (R13, R14): `limit` is from 1 to 23, default 20, in candidate position or rank order. The `cursor` is an integer from 0 to 2,147,483,647. A current-knowledge comparison has at most 100 candidates; a frozen-dataset comparison can have more. Each page is at most 1,048,576 bytes. A page holds at most `limit` candidates, and fewer when the next candidate would make the response larger than 1,048,576 bytes. A page always holds at least one candidate. When a page stops early, `next_cursor` is the position of its last candidate, so the next page starts at the first candidate that it did not hold.
- Text cut: governed reads cut each text value to 500 code points, and source-free reads cut each text value to 2,000 code points. R9 returns `original_input` uncut (at most 20,000 code points).
- Brief bounds: `objective`, `target_market` and each `context` value have at most 2,000 code points, and `original_input` has at most 20,000 code points. A criterion `label` and `value` have at most 500 code points, and a criterion `id` has at most 100 code points. A brief has at most 50 criteria, 50 product IDs, 10 platforms and 100 known accounts. The API refuses a longer value with the reason `invalid_brief.<field>` and never cuts it. R1 and R2 refuse a brief whose exact read (R9) would pass 1,048,576 bytes, with room for 20 interpretation outcomes, with the reason `invalid_brief`.
- Current-knowledge comparisons keep the scan bound of 5,000 combined metadata or candidate inspections.

## Accepted future recommendation extensions

These installed items keep the exact producer, support and retry contracts: the deterministic method, the bounded supported-model method, automatic persistence, coverage discovery and explicit regeneration. These items stay separate future verification: live model receipts and account readiness, richer semantic assessment and actual human usefulness. Eligibility needs a stable account identity and at least one permitted ingested supporting observation.

Full profiles and history are not necessary. Missing or stale attributes stay visible, and unsupported references are discovery inputs. The current policy governs pinned source-dependent text. Optional human curation (select and reorder) and the separate confirmation keep their own attribution.

Automatic persistence is internal decision support. It is not the activation of an external campaign. It is also not permission to get more evidence that the assistant requests. Assistant enrichment approval and hybrid spending checks stay separate contracts.

## Bounded natural-language interpretation

`CampaignStore(..., model_route=ResponsesRoute(...), model_transport=..., model_credential=...)` composes one explicitly configured OpenAI Responses route. `ResponsesHTTPTransport(enabled=False)` is a concrete HTTPS adapter with one endpoint. The default endpoint is `https://api.openai.com/v1`. The adapter is disabled by default. The trusted server composition must opt in with `enabled=True`, the provider execution mode and an explicit credential and configuration.

The store does no lookup of environment keys. The pilot composition reads only the variables that the configuration file names. There is no default model or rate, no implicit retry and no paid preflight. If the CLI or server starts without this composition, it visibly reports that the route is unavailable. **All verification in this change uses simulated external connections**. This change establishes no live receipt, no account readiness and no result for language or marketer quality. Later, in the live probe of 2026-12-29 and 2026-12-30, seven model requests of the product succeeded with valid structured output. Single examples had errors of meaning, for example "must" became a preference. The probe is not a measurement of quality and does not establish readiness.

Provider mode has two marks for the model contract. The mark shows who states the bounds and the weights of the model:

| Mark | Condition | Stored value |
| --- | --- | --- |
| `verified` | The model is the snapshot `gpt-5.4-mini-2026-03-17`, and the bounds and the cache-write weight equal the installed contract | No key `model_contract` |
| `operator_declared` | The operator selects another model, or other bounds, with the key `model_env` of the configuration file | `model_contract` is `operator_declared`, and `model_contract_version` is null |

A route that names its model in the file must be `verified`. With `model_env`, the environment variable selects the model, and the file gives the bounds and the weights. The software cannot check these values for an `operator_declared` model. Thus, the operator must compare them with the documentation of that model.

The software does not infer a model alias. The response must name exactly the requested model. If it names another model, the attempt becomes `meter_failure`, although the call can have a cost. Thus, use the exact dated name of the model.

The installed contract `openai-gpt-5.4-mini-2026-03-17:2026-10-20` pins the [official model documentation](https://developers.openai.com/api/docs/models/gpt-5.4-mini), which was verified on 2026-10-20. The documentation gives 400,000 context tokens, 272,000 maximum input tokens and 128,000 maximum generated output tokens.

A `verified` route must declare the full 272,000 input bound and a finite configured output cap. An `operator_declared` route must declare an input bound of 1 to 1,000,000 tokens and a finite output cap. This journey sets the cap to 10,000. `truncation=disabled` prevents the silent loss of constraints. This is a conservative bound for the admission of model input. It is **not** an exact token estimate that is calculated from characters. These conditions block the request before transport: a contract or bounds that do not agree with the mark, or a missing model, credential, rate classification or enablement.

No commercial rates are installed. The operator explicitly supplies the rate version, the scope unit rate and the weights for input, cached and output tokens. In the `verified` contract, cache-write input uses the uncached-input weight. An `operator_declared` route can have another cache-write weight. The module does not invent a separate price class.

The single request uses strict structured text (`text.format`), `service_tier=default`, `store=false`, `background=false`, no tools and no streaming. The concrete adapter does these things:

- It sends one request to the configured base address with `/responses` added. The default is the host `api.openai.com` and the path `/v1/responses`.
- It uses verified TLS.
- It refuses non-200 responses and does not follow redirects. The attempt becomes `transport_uncertain` with the reason `model_http_status_<number>`. The reason holds only the status number, and the reservation stays held.
- It returns a complete reply when the server closes the connection after it.
- It closes on every outcome.
- It enforces finite byte caps for request and response, and timeouts for connection, socket and deadline.

A base address has this form: `https://`, a host name in lowercase, an optional port and a path. It has at most 200 characters. The last part of the path cannot be `responses`, because the adapter adds this part. The software removes one slash at the end and the port 443. It refuses each other form with `model_endpoint_invalid`.

An interpretation, a ranking and an answer store the endpoint and the mark from the claim on. The key `endpoint` is present only for an address that is not the default. The key `model_contract` is present only for the mark `operator_declared`. The campaign, comparison and conversation reads do not show these two keys. A [quality packet](local-review.md) of an answer holds the stored configuration, thus it can hold the endpoint address.

No secondary retrieval, polling or hidden request occurs. Timeouts and lost acknowledgments stay uncertain consumption. Client limits do not establish provider cancellation or a deadline for final billing.

`interpret_criteria(campaign_id, brief_id, human_actor, expected_version=..., request_id=...)` reads the original prose from an existing brief that a human started. It commits one attempt before I/O. A retry with an identical body and actor reopens that outcome, also after a restart or a later brief revision. It does not dispatch again. A changed reuse conflicts.

New requests need the exact current brief and version of the workspace. Interrupted `in_progress` attempts stay visibly in flight or uncertain. New identities are explicit new work. They are not permission to recover an earlier possible charge.

Successful profiles keep these items:

- requirements and preferences
- inclusion and exclusion
- the acknowledge or defer unknown policies
- the method `campaign-criteria-responses-v1`
- the schema `campaign-generated-criteria-v1`
- the link to the original brief and prose
- the exact profile revision

Generated IDs are in a namespace under the interpretation identity. The profile **appends** independently validated generated criteria to the unchanged human structured constraints. The human input and the `model_generated` basis stay visible.

Generated values are campaign needs. They are never source facts, task authority or approval. They cannot replace platforms, market, product scope, candidates or limits on external actions. Unsupported or extra fields, objects that forge authority and malformed criteria are invalid. The existing limitations of the caption method do not change.

`read_interpretation` and the campaign history expose the input, requester, model automation, configuration, outcome, validated profile, usage and cost-operation link. The interpretation screen shows the saved interpretation first. Then it offers a separate explicit selection (R4, R5 and R8 `interpretation_id`, or `prepare_comparison(..., interpretation_id=...)` for a frozen dataset). The selection needs a success for that exact campaign and brief. Comparison drafts pin the immutable profile.

Checks of the current brief protect the commit and the confirmation. If a successor races with the transport, the result becomes `stale` and has no executable profile. Historical comparisons do not change. A comparison that uses this interpretation stays rule-based and unranked. The separate installed `recommend_ranked` operation does the bounded model assessment.

Durable outcomes include success, invalid, refused or incomplete results, blocked, meter failure, transport uncertainty, stale and interrupted in-progress. Only a `completed` or `incomplete` response envelope from the matching model with valid final usage can settle. Provider mode also needs the returned standard service tier. These conditions keep the reservation and fail the expected meter:

- queued, in-progress or unknown statuses
- unsupported terminal statuses
- a mismatch of model or tier
- missing or invalid usage

No partial count releases a full bound. Valid final usage settles, also for malformed, refused, incomplete or stale interpretations. The module does not keep raw responses, refusal strings or provider exceptions. Explicit final reconciliation by the operator and separate recovery of meter health stay with [the cost owner](costs.md#responses-token-measurement-and-provider-provenance).

A simulated execution mode stays available for local fixtures with `synthetic-transport-input-bound-v1`. Its input bound is a declared contract for a fake service. It is not proof for commercial dispatch.

The transport execution mode must match the route and the immutable basis of the cost scope. A real HTTP adapter cannot run under synthetic classification. `interpretation_capability` inspects the configuration and enablement without I/O, credentials or admission. All test keys and rates are clearly synthetic, also in tests of the provider-shaped accounting path.

## Automatic coverage and discovery

Every new deterministic recommendation and every successful model recommendation atomically saves a `coverage_assessment` on its shortlist revision. A campaign coverage assessment is a recorded judgment of whether the supported candidate set meets an explicit policy for quantity, relevance and freshness. The only installed sufficiency policy is `supported-campaign-coverage-v1`. It requires all of these:

- **three deterministically eligible supported accounts**
- **three eligible accounts with at least one satisfied include criterion backed by pinned interpretation support**
- **three eligible accounts whose entire pinned source support has known, nonfuture captures at most 30 days old**

These values are explicit local operational thresholds. They are not verified marketing targets, and they do not show market completeness. Literal relevance stays provisional.

The model order does not change missing relevance into supported relevance. Audience, fees, contracts, availability, sales and full history stay independent unknowns. Missing or future capture times count as unknown. Stale captures stay stale after a new import or publication.

The saved object pins these items:

- the complete policy
- the UTC assessment instant and the clock basis
- the exact comparison ID and candidate IDs
- the actual counts
- the sufficiency
- separate reasons for quantity, relevance and freshness

The immutable comparison owns the exact input bodies, criterion states, source dates and support manifests. Coverage stores no duplicate source text or dates. The older descriptive fixed-observation profile of the brief stays the historical comparison configuration. The saved sufficiency profile describes the actual assessment of the recommendation. Legacy and human revisions keep null or unrecorded assessments.

`read_shortlist(..., purpose='display'|'process')` applies the current support policy as an overlay. If any assessed candidate is unavailable, superseded or purged, the read withholds the aggregate coverage inputs and the result. The source-free policy and clock stay visible. Retention cleanup stays with the candidate bodies. A retry never reconstructs them.

`CampaignRecommendations(campaigns, tasks).recommend(..., ranked=False|True)` is the public application journey for the deterministic and the ranked method. R5 uses `recommend_with_disposition`, which returns the saved result also when the admission fails ([decision routes](#campaign-decision-routes)). It first commits the recommendation through `CampaignStore`. Then it calls `AcquisitionTasks.submit_campaign_discovery(shortlist_id, actor)`. The server configures the campaign role of the exact automation identity in `TaskAuthority`.

Text from sources, forms or models grants no role. `require_current_brief` returns the exact document and version of the human brief. It holds a share lock on the campaign in the task admission transaction. Assistant proposals keep their separate journey for exact human approval. Ordinary campaign tasks with supplied references cannot infer a keyword scope from purpose prose.

If coverage is insufficient, one declared derivation (`first_human_product_else_brand_catalog_name_30_days_intersect_human_window_v1`) selects the **first human product's exact catalog name** and the `product:ID` subject. If a brief has no products, the derivation uses its exact brand name and `brand:ID`. The module saves the catalog digest and the derivation version. The derivation uses the 30 days before the saved assessment instant, intersected with any human publication bounds. It conservatively treats the upper bound as exclusive.

If the intersection is empty, the module refuses the derivation. The derivation does not derive scope from objectives, generated criteria, audience claims or free-form assistant text. It also does not search every product, alias or platform. This source adapter emits TikTok records.

If a brief does not include TikTok, the module refuses it. For a brief with more than one platform, the module records TikTok as the searched subset and the other platforms as unsearched. The configured `offline-keyword-json` route, the manifest and corpus digests and the operator hard limits stay explicit. Each of these conditions records a sanitized refusal:

- missing configuration
- a capability that supports only supplied references
- a denial of source process or retention
- a stale brief
- unavailable saved support

The server establishes this campaign need, so the module requests no human assistant approval for it.

`campaign_discovery_requests` owns one immutable disposition for each saved shortlist: `not_needed`, `refused` with a reason, or `submitted` with the related task. The task creation and the disposition commit together. A fresh nested task request that the server creates prevents collisions with client requests. Exact concurrent or restarted retries reopen the disposition before they inspect changed clocks, briefs, sources or configuration.

If an interruption occurs before admission commits, the retry uses the already saved coverage and checks the current human brief again. If the second transaction fails, the saved recommendation stays available, and its missing disposition stays explicit (`not_recorded`) until a retry or one R7 admission. Missing authority raises an authorization error and grants no task. Owners in the same workspace and the configured campaign actor are trusted application composition, not user fields.

`CampaignRecommendations.read` joins public shortlist and acquisition views. The saved supported shortlist stays available, also when it is empty, while discovery is queued, running, waiting, failed or refused. The existing worker accounting owns monetary admission. An exhausted configured allowance stays a resumable waiting task with its actual reason. This operation invents no budget, price, free classification or duplicate admission layer. A correction of the cost control can resume that same task.

A durable refusal from a source or configuration stays historical. It is never silently retried under a different configuration. Task completion or publication does not regenerate or change any shortlist. Explicit regeneration and keyword due ticks are installed. The optional `smi-runtime run` process ticks the keyword schedules and executes admitted tasks continuously under its configured automation, as the [operator guide](user-guide.md#24-continuous-local-runtime) describes. A hosted scheduler or dispatcher stays future work. See [ADR 0010](adr/0010-save-before-coverage-discovery-admission.md).


## Explicit regeneration after discovery

`CompletionInbox` joins the exact automatic campaign discovery task, the original shortlist and the publication outcomes. A usable or partial completion offers regeneration only while some exact published support stays current and displayable. A no-update or failure event offers no new usable evidence. A withdrawal, expiry, display denial or supersession removes the publication navigation and the regeneration offer. Events still keep only the identity, task and time. A read of completion pages or campaign pages does no assessment and no shortlist mutation.

`CampaignRecommendations.regeneration_offer(event_id, actor)` composes these items:

- the current human brief and profile
- the visible succeeded interpretations of the current brief
- the saved actual method (deterministic or ranked)
- the source-free action history

`CampaignStore.read_shortlist_context` owns this navigation contract, which has no evidence. The contract gives the exact saved method and ranked identity, and the views of the current brief, head and interpretations. It reads no support bodies. It grants no permission for synthetic or source display or process. Thus a withdrawn original, or a nonempty synthetic ranked original, can keep its method. The module does not try to open excluded evidence only for navigation.

`regenerate(event_id, human, producer=trusted_automation, brief_id=..., expected_brief_version=..., expected_shortlist_version=..., request_id=..., interpretation_id=None, include_synthetic=False)` needs an explicit human action. A new request also needs the campaign authority of the configured producer and a completion that is currently offered. Before assessment, these items commit in `campaign_regeneration_requests`, which the task owner owns:

- the exact workspace request and body
- the actual human and producer
- the links to the event and the original shortlist
- the actual saved method
- a fresh identity for the recommendation request, which the server owns

Command fields cannot choose actors, methods, provider, cost controls or acquisition authority. The default is the current structured human profile. To use a succeeded interpretation, a human must visibly inspect it and explicitly select it for that same current brief.

The action delegates to the existing deterministic or ranked recommendation operation. The original saved method selects the operation. If an operator configures a model later, this does not silently change a deterministic recommendation. If the ranked configuration is missing, the action never falls back. Both campaign heads and the actual current support keep their existing contracts for fencing, bounded assessment, cost admission and no reissue.

No transaction spans model or source I/O. A valid result automatically saves a new attributed `generated` shortlist. It follows the existing composition in which the save comes before coverage discovery. The source link of the action and the saved successor link connect the histories. They do not use the predecessor field for human curation for a different purpose. Confirmation is optional and separate.

A retry of a completed action returns the same source-free outcome before it checks changed clocks, briefs, support or model configuration. The recording of a receipt can be interrupted. In that case, the action uses the persisted nested identity again to reopen the exact result or claim of the campaign owner. It cannot dispatch the model again. In-flight, failed, blocked or uncertain ranked outcomes stay truthful and have no successful fallback. Changed bodies, actors or producers conflict.

A new action with a stale brief or head fails visibly. R8 gives 409 with both heads, and the offer screen keeps the request and offers a reload for a fresh request. The same request ID and body reopen an unfinished request exactly after a restart. Saved outcomes link the successor and the cost operation, if they exist. Python callers keep their explicit synthetic visibility context when they retry. S12 commands always use `include_synthetic=False`, and no request field can grant synthetic visibility.

Regeneration can give an unchanged membership or an empty result. A completion establishes a bounded publication outcome. It does not establish an improved ranking, full market coverage, human review, creator availability or campaign effectiveness (how well a campaign achieves its objective). The old membership, order, methods and support stay pinned under the current policy.

A separate optional review journey can select a generated current-KB shortlist for an [operational quality packet](evaluation.md#operational-result-review-packets). `read_shortlist`, `read_comparison` and `read_ranking_assessment` accept `connection=None`. If a caller supplies a local transaction that it owns, the readers keep their source-policy locks through the dependent review writes. Normal calls own their transaction. This grants no model or acquisition authority. It changes no semantics of historical same-corpus shortlists or human shortlists.

Current comparisons pass the inclusive source-publication window of their saved human brief into the pinned retrieval scope. Ingestion tests the exact selected observed dates before knowledge uses the account and member caps. Thus inspected support outside the window cannot push out an inspected eligible account. Unknown or unselected dates fail a configured window.

The default eligibility without a window does not change. This adds no campaign paging loop and no boost for known accounts. Automatic compiler overflow gives bounded interests and pinned diagnostics. It does not make an otherwise valid saved brief invalid.