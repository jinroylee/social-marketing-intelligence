# Campaign measurement and decision feedback

[`smi_campaigns.planning`](../src/smi_campaigns/planning/__init__.py) owns `CampaignPlanning`, `MeasurementPlan` and `DecisionNote`. It adds internal decision records to a campaign (an internal planning record that a marketer makes for a planned marketing activity of a brand). It does not activate campaigns, get commerce data (sales and order data from shops) or calculate outcomes (measured business results, for example sales). See the [glossary](../GLOSSARY.md) for the marketing terms in this file.

The plan and note write operations below are the implemented interfaces, and only a human can use them. The [automatic-shortlist operation](campaigns.md#automatic-deterministic-shortlist-persistence) lets plans and notes refer to generated saved recommendations before a human reviews them. A shortlist is a saved list of candidate creator accounts for a campaign. The automation authority of that operation does not change proposed plans or human notes into observed results. It also does not change the current write permissions for plans and notes.

## Proposed plans

`save_plan(campaign_id, brief_id, shortlist_id, plan, human_actor, expected_version=..., request_id=...)` appends a plan for the exact current brief and a related saved shortlist. A campaign brief is the input record that a marketer writes to start campaign planning. The shortlist can be a draft, empty or deferred. If a reference is not related, the operation fails. Each product must be in the brand and product scope of the brief.

A plan must have an objective, a proposed outcome definition and known gaps. The objective is the business goal of the campaign. The outcome definition describes the result that the marketer intends to measure. Optional fields record these items:

- the product, the listing (the product page in a shop) and the currency
- the intended data source and its owner
- the measurement period and the baseline (the comparison value from before the campaign)
- the method that matches accounts and orders to the campaign
- the attribution assumptions and the attribution window. Attribution is the set of rules that assigns a sale to a marketing activity. The attribution window is the time after a post in which a sale can count for it.

Missing prerequisites stay unknown. See the [example plan](../examples/campaigns/sales-measurement-plan.json).

Plans stay `proposed`, with outcome access `not_verified` and `outcomes=null`. Input cannot add revenue, conversion or lift results. A conversion is a user action that the campaign wants, for example a purchase. Lift is the increase in a result that the campaign causes.

The source and owner text shows human intent. It does not show verified access. The module uses no default attribution window. Engagement counts (counts of likes, comments, shares and other interactions with a post) do not become sales. If a future version records attributed outcomes, these outcomes will still not establish causal lift (the part of a change that the campaign caused).

## Human notes

`add_note(campaign_id, shortlist_id, note, human_actor, expected_version=..., request_id=...)` appends feedback or learning (a lesson that a marketer records) for a historical shortlist. Each note is `human_supplied` and keeps its original actor and time. A note can cite interpretations. Each cited interpretation must be part of the available cited evidence of the selected set. A citation does not independently verify the note text.

The dependencies of all selected candidates govern the copied note text, also when the note has no explicit citation. To save a note, the support must be permitted and current, and the shortlist must be readable. A note on an empty selection has no source dependencies. It stays only human input.

A current read hides the note text if display is denied or if the support is stale. A retention withdrawal, expiry or revocation purges the text. The module keeps the revision, the shortlist link, the reviewer and time, and the permitted support IDs. Permission recovery or a retry cannot reconstruct a purged note. The intent in a measurement plan contains no copied source excerpts. The module does not represent it as a source observation.

## Versioned actions

Plan heads and note heads are separate sequences for each campaign. A save locks the campaign, checks the expected versions and commits atomically. An identical request returns the original IDs. A changed retry or a stale save fails. A successor keeps the history.

`CampaignPlanning.read(campaign_id, actor)` returns both histories and both version heads, and applies note cleanup. Public `CampaignStore.shortlist_support(..., connection=...)` supplies content-free pinned dependencies and the current source-policy and derivation statuses. It does this for frozen comparisons and for current-KB comparisons. It holds the source locks until the note commits.

Support that has only metrics needs no field assertion. Callers do not query ingestion tables. Only a human can write, and reads are limited to one workspace.

The campaign detail of the [browser application](local-review.md) links to the measurement plans and notes. The planning page shows proposals and unknowns, human feedback and revision history separately. If an error is recoverable, the page keeps the edits and the intended version. If the support is unavailable, the page withholds the note text. The HTTP boundary supplies the named human actor.
