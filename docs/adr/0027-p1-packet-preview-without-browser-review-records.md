# P1 packet preview without browser review records

Status: accepted for the local pilot.

## Context

An operational quality review packet is an exact saved result that a reviewer reviews for language and relevance (see the [glossary](../../GLOSSARY.md)). A review record of a packet attests a named reviewer. It holds the review time, the translations with the translator attribution, the labels, the material errors and the corrections, and an optional usefulness judgment. `OperationalReviews.record` accepts a record only from a human actor that is equal to the reviewer of the submission, with `attested` true. The submission is a JSON file of at most 256 KiB that the operator keeps in the review environment that the source permits.

The P1 screen shows proposed measurement plans, human decision notes and review packets in the browser. The local server has one configured human actor, and the browser has no stronger identity than that actor. The P1 screen must let the marketer start a review from a shortlist and see what the reviewer will review.

## Decision

The P1 screen exports and previews packets. It makes no browser review record.

- LC3 (`POST /api/v1/learning/packets`) exports one packet through `OperationalReviews.export_with_disposition` as the server human actor, with `include_synthetic=False`. An export writes no review record.
- LR4 (`GET /api/v1/learning/packets`) lists the packets of the workspace. LR5 (`GET /api/v1/learning/packets/{packet_id}`) shows the preview: the `read` projection of the owner and the validity metadata of one transaction.
- The packet view shows the pending recording status, each quality dimension at the value of the owner assessment and the fixed text that names `tools/operational_quality.py record`. No P1 value is `passed`.
- No P1 command records, edits or deletes a review, a translation, a label, a correction or a usefulness judgment. A reviewer records with `tools/operational_quality.py record` or with `OperationalReviews.record`.

### Why a record stays a trusted operation

- A record attests a named reviewer. The CLI names the reviewer with `--actor` for each record. In the browser, every user of the local page acts as the one server actor, so a browser record could not name the actual reviewer.
- A record is a document of up to 256 KiB with translations and corrections. The operator keeps that file in the permitted review environment and removes it when necessary. A browser form would put these copies in browser memory and in request bodies, outside that environment.
- The owner commits the retention cleanup before it validates a submission when support is unavailable. One write path keeps this order. A second path would have to repeat it.
- A record changes the quality results (`translation_assisted` `recorded` or `failed`). A quality result must come from an attested review, not from a control of the screen.

### Preview rules

- LR5 caps its lists: `membership` 200, `records` 50, `review_items` 200 and `sources` 100, each with a count and a truncated flag. `original_text`, `translation`, `error` and `correction` above 2,000 code points are cut at 2,000 code points, and `truncated_fields` names their paths. No other text is cut.
- `original_language` is `not_recorded` for each text. P1 does not guess the language of a source text.
- LR5 is governed. A lost display or retention permission gives null leaves: the texts and the review items go, and the exporter and the reviewer, version and purge flag of each record stay. A withheld read occurs only for broken owner metadata or an expired lease, and the screen then shows the withheld text and no attribution.
- The owner reads each stored JSON value as text. A damaged value becomes a marker at its leaf in LR4, LR5 and the CLI `read`. `record` refuses a packet whose stored membership is not readable (`operational_review_state_unreadable`) and writes nothing.

## Alternatives

- A browser review form: rejected for the reasons above.
- A preview with no export: rejected. An export pins the exact membership and is not a judgment. The owner makes an exact retry safe, and the screen asks for a confirmation before a second packet of the same shortlist.
- A separate setting that permits a browser export: rejected. The server human actor exports a packet as it saves plans and notes.
- A language guess for each source text: rejected. A guess would look like a recorded fact, and Japanese-original adjudication stays `not_validated`.

## Consequences

- A review needs a CLI step after the browser export. The packet view names the command.
- `tools/operational_quality.py` keeps its commands. Its `record` can now raise `operational_review_state_unreadable`, and its `read` shows marker leaves for damaged stored values.
- LR4 and the packet counts of LR1 ignore packets exported with `--include-synthetic`.
- The same screen replaces the old server page of `/campaigns/{id}/planning`: `POST /campaigns/{id}/plans` and `POST /campaigns/{id}/notes` answer 404 and write no row, and LR1 to LR3 with LC1 and LC2 replace them. A default gap sentence of a new plan is stored in the UI locale that the form shows. Stored text is original human input and is not translated later.
- The human browser check of the P1 screen stays with the human acceptance of the screens ([checklist](../client-review-checklist.md#s30-measurement-and-learning-p1)).
