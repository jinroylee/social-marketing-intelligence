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

`save_plan` and `add_note` check in this order (S30 PO1): the campaign lock, the optional `guard`, the saved request, the shortlist reference, the head, and then the brief, the catalog and the products (plan) or the support state and the citations (note). Thus an exact replay returns `duplicate` before any check of the current state, also after the head moved, the support was withdrawn or the brief was revised. A replay with a changed body or by another actor returns `planning_request_conflict`. `guard` is an optional callable of the caller connection. The P1 adapter uses it to keep one request ID for one P1 command on one campaign. Without `guard`, every result stays the same.

`add_note` inserts its note support rows sorted by interpretation ID. The key check of each row locks its `knowledge_assertions` row, and the knowledge owner reads lock those rows with a shared lock, sorted by ID in each lock statement. Thus two reads do not wait for each other for these rows, and a purge waits for a read (S30-D3). A read of a source that lost retention locks its active copies for update and purges them before it shares them. Another read waits for that first purge. A copy that is already `withdrawn` gets no update lock. A search and a purge lock the rows for update. A saved query result can hold the members of several publications. Then `KnowledgeQueries.read` with `ordered_locks=True` locks all its source rows, purges the copies of each source that lost retention, and then locks all its interpretation rows, each sorted by ID, before it reads the first publication. Note saves (LC2), governed note reads (LR3) and each packet operation (LR5, LC3, and the Python and CLI `export`, `read` and `record`) ask for these locks. Thus they take the rows in the order of a search and a purge (S30 E179). Without the keyword, `read` locks the interpretation rows of one publication after the other.

`save_plan` reads the stored brief document as text (S30 PO2). These states give `planning_state_unreadable`, and the save writes nothing: a brief document that the owner cannot read, a brief without a readable `catalog_id`, `brand_id` or `product_ids`, a catalog that is gone (`knowledge_catalog_not_found`) and a catalog document that `Catalog.from_document` refuses (the `invalid_catalog*` codes, `unsupported_catalog_version`, `duplicate_catalog_reference`, `catalog_brand_not_found` and `invalid_product_specificity`). Another `EvidenceError` passes unchanged.

`add_note` and `note_page` read each shortlist (`CampaignStore.read_shortlist`) before their transaction starts. A frozen knowledge-run shortlist reads through knowledge and ingestion owners that open their own connections. Inside the note transaction, these reads would wait for the support locks and the retention purge of that same transaction. `add_note` raises a refusal of this read at its usual place in the check order. In `note_page`, a shortlist that a newer note adds between the two reads counts as one that requires review.

`CampaignPlanning.read(campaign_id, actor)` returns both histories and both version heads, and applies note cleanup. Public `CampaignStore.shortlist_support(..., connection=...)` supplies content-free pinned dependencies and the current source-policy and derivation statuses. It does this for frozen comparisons and for current-KB comparisons. It holds the source locks until the note commits.

S30 adds four reads for the P1 adapter. `read`, `contracts.py` and the schema do not change.

- `context(campaign_id, actor)` returns the LR1 campaign context from one REPEATABLE READ transaction: `learning_context` of the campaign owner (the current brief, the 50 newest shortlists and the count of all shortlists) and the two heads. It writes nothing.
- `plan_page(campaign_id, actor, before=..., limit=...)` returns plan revisions below the version `before`, newest first.
- `note_page(campaign_id, actor, before=..., limit=...)` returns decision notes in the same order. It also returns the governed owners of each shortlist of the page (`shortlist_owners` of the campaign owner) and keeps the installed retention purge.
- `request_lock(request_id, connection=...)` takes only the request lock `learning-request:<workspace>:<request_id>` until the caller transaction ends. LC3 takes it first in its transaction, before its source locks.
- `request_holder(request_id, connection=...)` takes the request lock and returns each plan or note that holds the P1 request ID.

`plan_page` and `note_page` select each stored JSON column as text and each time only when it is finite and its year in the session time zone is 1 to 9999. A stored value that its producer does not write becomes the unreadable sentinel at its own field. The other fields stay readable.

Support that has only metrics needs no field assertion. Callers do not query ingestion tables. Only a human can write, and reads are limited to one workspace.

## P1 screen (S30)

The browser path to plans and notes is the P1 screen of the [browser application](local-review.md#measurement-and-learning-and-the-p1-screen). The campaign history links to `/campaigns/{id}/planning`. This address serves the P1 shell. The P1 campaign view shows the campaign context, the plan form, the note form, the plan history, the note history and the review packets of the campaign. S30 removes the old server page and retires its two form routes: `POST /campaigns/{id}/plans` and `POST /campaigns/{id}/notes` answer 404 and write no row.

`smi_review.learning_reads.LearningReads` is the P1 adapter. It reads the context through LR1 (`context`), the plan history through LR2 (`plan_page`) and the note history through LR3 (`note_page`). It saves a plan through LC1 (`save_plan`) and a note through LC2 (`add_note`), always as the server human actor. The owner request ID is `p1:plan:<request_id>` or `p1:note:<request_id>`. LR4 lists the review packets, LR5 previews one packet and LC3 exports a packet. P1 makes no browser review record. See [evaluation](evaluation.md#p1-packet-export-and-preview-s30).

The P1 parser adds bounds for new browser commands only (S30-Q3). The owner rules (`MeasurementPlan.document`, `DecisionNote.document`) run after these bounds and stay the rules for Python callers.

- `objective` and `outcome_definition`: a text of 1 to 2,000 code points that is not blank.
- Each of the eight optional plan text fields: null, or a text of 1 to 2,000 code points that is not blank. An empty or blank text gives 400.
- `product_ids`: 0 to 50 unique items, each 1 to 200 code points and not blank.
- `gaps`: 1 to 20 unique items, each 1 to 500 code points and not blank.
- The note `text`: 1 to 4,000 code points, not blank.
- `support_ids`: 0 to 100 unique canonical lowercase UUIDs. The P1 note form sends an empty list.

A blank text is empty or holds only the 29 white-space code points of Python `str.isspace`. The parser counts the code points of the value as it arrives. The owner stores the value unchanged: no strip, no normalization and no case change. A stored value above a P1 bound shows in full in LR2 and LR3.

A refused command keeps the typed text in the draft of the screen. For a note, three refusals remove the text from the draft: `decision_note_support_unavailable`, `planning_reference_mismatch` and `shortlist_not_found`. The shortlist choice stays. The error holds no part of the submitted text.

LR3 is a governed read. If the support of a note loses display or retention permission, the note shows with `text` null. The note keeps `note_id`, `version`, `recorded_by`, `recorded_at` and `support_ids`. LR3 is withheld only when the owner metadata is broken or the display lease expired. Then the `data` holds only the metadata `{selection, reason}`, and the screen shows the withheld text and no attribution.

When the plan form starts a new plan, it shows two default gap sentences in the UI locale. An untouched default gap follows a locale change until the user edits the gap field. The stored gap text is the text that the form shows at the save. Stored text is original human input. The system does not translate it later.
