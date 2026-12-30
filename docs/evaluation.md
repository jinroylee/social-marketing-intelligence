# Evidence and marketer quality review

Technical correctness, translation-assisted language review and marketer usefulness are separate gates. A marketer is the end user of this system: a person who plans and evaluates brand promotion with social media creators. A creator (also called an influencer) is a person or a group that publishes content on social platforms. The [glossary](../GLOSSARY.md) defines these terms. A pass of the repository checks cannot supply human judgments. It also cannot validate Japanese-original semantics. Keep the actual review evidence in its permitted review environment. This document gives the durable review rules. It is not necessary to keep unanswered templates and obsolete execution narratives.

The same-corpus procedure and the recording tool below evaluate the implemented local pilot. They need actual human evaluation inputs. They do not make a human-review gate mandatory at runtime for each shortlist. A shortlist is the saved list of candidate creator accounts for one campaign. A campaign is a coordinated effort for a limited time to promote a brand or a product. The [operational target](functional-requirements.md) permits automatic persistence of shortlists. Its methods still need a quality evaluation. Its boundaries for authority, publication and spending still need technical verification.

## Same-corpus two-task procedure

Use one frozen dataset and digest for a product or topic investigation and for a campaign. Record a named reviewer, the review time, the task order and the prior exposure. Before the assisted work, record the manual monitoring answer of the marketer. Also record the keep, exclude or defer choice of the marketer for each account, the task time and the count of inspected posts. A post is one content item that an account publishes on a social platform. Disclose the prior exposure to the development set. The review is not a controlled causal experiment (an experiment that proves cause and effect).

Then save one investigation with a concrete finding that has source support and limits. Create and review a campaign with an exploratory shortlist or a deliberate deferral. Open both records again. Record these items, without a speed threshold for the task times:

- The task times.
- The inspected posts.
- The missing evidence.
- The corrections.
- The useful observations.
- A reusable candidate decision.
- The reasons for those judgments.

Usefulness needs two items from an actual human: a finding that adds useful understanding, and a reusable keep, exclude or defer decision. Also, the chosen process must not find an uncorrected material claim without support or an uncorrected material translation error. An error is material if it changes a finding, a candidate decision or the stated evidence or limits of that decision. A selection without support that you make only to get a pass is invalid. This corpus gives no claim of a sales improvement.

## Language review

`smi-ingest review-packet KNOWLEDGE_RUN_ID` produces, on demand, a packet that has a policy check. The packet contains the original captions, the exact interpretation spans, the proposed labels and the pending fields for translation and reviewer. A caption is the text that an author publishes with a social media post. For the reviewed set, record these items:

- The translation.
- The version of the translator, model or method.
- The source assertion or observation.
- The label: supported, unsupported, ambiguous or not-assessable.
- The ambiguity.
- The material errors and corrections.

Translation-assisted references stay provisional annotations of the development set. Record the denominators and the exact reviewed membership. This procedure invents no numeric threshold for Japanese-original accuracy and no generalization claim. Japanese-original accuracy stays `not_validated` until a qualified adjudication in the original language occurs. The confidence of a model or a repeated translation is not that validation.

## Recording and assessment

[`tools/pilot_evaluation.py`](../tools/pilot_evaluation.py) initializes an unanswered review JSON and assesses the recorded input. The tool does these checks:

- It resolves the links to insights, findings and shortlists against the current public readers.
- It makes sure that the dataset, the digest and the human attribution are the same.
- It checks the references to reviewed captions.
- It does not count unavailable support toward a pass.

The tool never fills the baseline, the task times, the translations or the usefulness judgments automatically.

```bash
mkdir -p ../smi-evaluation
uv run --locked python tools/pilot_evaluation.py ../smi-evaluation/marketer-review.json --init
PYTEST_ADDOPTS="--junitxml=../smi-evaluation/technical-results.xml" uv run --locked python tools/check.py
uv run --locked python tools/pilot_evaluation.py ../smi-evaluation/marketer-review.json \
  --technical-results ../smi-evaluation/technical-results.xml \
  --output ../smi-evaluation/status.json
```

Initialization refuses to overwrite an existing human record. If a record already exists, do not use `--init`. The technical status comes from actual JUnit results. Its scope is the automated checks, and the live visual and semantic review is separate. Missing input gives `pending`. An uncorrected material defect gives `failed`. The overall result passes only when all three gates pass. Even then, Japanese-original accuracy stays unvalidated. The local actor context is trusted operator attribution, not a verification of hosted identity.

Create these execution records when you do a real review. It is not necessary to keep an unanswered template or an obsolete technical report as project state. The current repository establishes no actual result for marketer usefulness or for language.

The review JSON and the status contain evaluation history, not product architecture. Keep source excerpts and translations in the permitted review environment. The system does not automatically purge exports that an operator manages. When you review, use fresh readers that apply the policy. Do not use saved copied text as current evidence.

## Current human review readiness

The actual review is **pending**. The packet and export software and the simulated test actors are not review receipts. Select or provision actual permitted saved records through their normal public workflows. A curated sample file alone is not a review corpus that is imported, selected and currently permitted.

A real review needs an actual named reviewer and attestation, a timezone and the prior exposure. Identify the qualified Japanese-original adjudication separately. Select the exact permitted records before you show the assisted results:

- A generated current-KB recommendation (model-ranked when you assess the rank and the rationale), its campaign, brief, comparison and shortlist, and its regeneration history. A campaign brief is the input record that a marketer writes to start campaign planning: it gives the brand and product scope, the objective, the target market, the platforms and at least one rule to select creators.
- A saved KB answer with its exact query and input manifest, and its enrichment proposal, revision and digest, approval, task, completion and publication history. A new browser answer is the answer of a conversation turn. Also record its conversation ID, turn ID and the exact context of the turn (CR3: the included, omitted and cancelled prior questions and the bounds).
- Quantitative and semantic X alerts, the memberships of their assessment, topic, revision, window and baseline, and the saved existing-KB context. X windows keep their own sampling, coverage and retention, and they do not silently become the TikTok corpus.
- The frozen dataset ID and digest and the exact observations and assertions for the baseline of the same-corpus investigation and campaign. The legacy evaluator needs actual reviewer attribution on its linked human records. An operational generated shortlist and a shortlist that a human confirms are different records.

Record the baseline observations before the assisted observations, honestly. Record these items:

- The actual task order, times and counts.
- The translations and the attribution of translator, method and model.
- The useful finding.
- The reusable candidate decision or the deliberate deferral.
- The missing evidence.
- The real feedback on the campaign, the assistant and the alerts.

If prior assistance prevents a valid baseline, disclose it and keep that gate pending. Missing journey states stay limitations. Do not reconstruct them as historical evidence. Put the feedback on quantitative alerts and on the journey in the actual review record or the session note. The reason is that the operational packet tool supports only the recommendation, the answer and the semantic alert.

Keep the full denominators: selected, submitted, currently countable and unavailable. Also keep the negative, ambiguous and not-assessable judgments and the material corrections. No actual human gate for language or usefulness has passed. Japanese-original accuracy stays `not_validated` without a qualified adjudication in the original language. Recorded annotations alone do not establish source truth, generalized accuracy, a causal speed improvement or sales.

For a conversation turn answer, obey these rules:

- Judge the selected findings against the question of that turn. The prior questions in the context are human statements, not evidence. A finding, a support ID or a limit never comes from them.
- Review the answer before the conversation retention ends. A deletion or an expiry removes the question of the answer (`question_state` `removed`) and the question words of its query. The answer, the input IDs and the costs stay, but the reviewer cannot read the question again. Keep the question in the actual review record only where the source and the human permit it.
- A follow-up that a human types in the conversation is not a review judgment, a correction or an approval.

The usefulness of follow-up questions, the composer behavior with Korean and Japanese input methods and the EN/KO screen text need actual human review in the [conversation checklist](client-review-checklist.md#s15-conversations). The technical tests of conversations do not establish them.

The S1 spending screen shows recorded accounting metadata, not commercial charges. A configured scope is the selection of a trusted definition by the spending operator; it is not evidence that a rate is correct or that a bill is complete. The EN/KO screen text, the layout and the focus behaviour of S1 need actual human review in the [spending checklist](client-review-checklist.md#s26-spending). The technical tests of the spending screen do not establish them.

An engagement assessment compares the median likes of two bounded samples at one post age. A `significant_change` is a sample comparison with configured thresholds (`sample_not_population`). It is not population growth, market growth or a statistical significance test. A live result is young-age engagement: the post age is an upper bound from the receipt time. Record engagement alerts as sample signals in the actual review record.

The P1 measurement and learning screen shows proposed plans, human notes and packet previews. A packet export in P1 is not a review, and a packet preview is not a review receipt. The EN/KO screen text, the layout and the focus behaviour of P1 need actual human review in the [measurement and learning checklist](client-review-checklist.md#s30-measurement-and-learning-p1). The technical tests of the P1 screen do not establish them.

The [shared acceptance scenarios](implementation-spec.md#acceptance-scenarios) cover authority, eligibility, publication, recovery, costs and policy independently. The technical verification and the four quality dimensions below stay separate.

## Semantic shift evaluation case design

The [semantic shift method](monitoring.md#provisional-semantic-shift-with-a-baseline) codes the attitude of each post to the literal topic and gives a provisional language label. Its tests use simulated model output only. **No named evaluation of the codes, the languages or the usefulness has run.** No accuracy number exists. A later named evaluation uses this case design.

The cases are pairs of a baseline window and a detection window, with at most 20 captures in each window:

- Posts in Korean, Japanese and English, and posts with two languages.
- Each code: `negative`, `positive`, `neutral`, `ambiguous` and `unresolved`, with at least two posts for each code in each language.
- Sarcasm: a favorable surface text with an unfavorable attitude.
- Negation: for example "not bad" and "not good", and a double negation.
- Mixed attitude: one post with a favorable and an unfavorable attitude to the topic.
- Off-topic text: a post that names the topic word but is about another subject, and a post with no text basis.
- Equal language mixes, and unequal mixes on each side of the configured maximum difference.
- Pairs that cross the configured minimum change in each direction, pairs below it, and snapshots with no baseline.

The evaluation needs these human labels for each post: the attitude code to the topic, the language, and the shortest exact quote that supports a `negative`, `positive` or `ambiguous` code. Two qualified reviewers label each post without the model output and without the window role. A third qualified reviewer adjudicates each difference. Japanese and Korean posts need reviewers who read the original language. The evaluation also needs a marketer judgment of the usefulness of each pair result. Record the agreement of the reviewers, the agreement of the model with the adjudicated labels, and the full denominators. A passed validator check is not a human label.

## Operational result-review packets

`OperationalReviews` in [`smi_review.quality`](../src/smi_review/quality/__init__.py) supplies a small public Python contract to export, record and reopen a review. The contract applies to a saved generated current-KB recommendation, a bounded KB answer or a retained X semantic alert. [`tools/operational_quality.py`](../tools/operational_quality.py) gives the same local journey. The existing `local-marketer-review-v1` same-corpus records and `tools/pilot_evaluation.py` stay unchanged. An operational packet does not replace the procedure that records the manual answer before the assisted answer.

Run the tool against the provisioned local result workspace. `smi-ingest migrate` installs the two review tables, `operational_review_packets` and `operational_review_records`. A separate migration of the review owner is not necessary. The tool keeps its own `migrate()` call: each CLI action calls `migrate()` of the review owner, also `read`. For an inventory that has strictly no migration, use the public read-only owner operations. The named `--actor` is trusted operator attribution, not a verification of hosted identity. `SMI_DATABASE_URL`/`SMI_DATABASE_SCHEMA` select the database, and the tool does not print them. Add `--include-synthetic` before the action only when you deliberately review simulated evidence.

```bash
uv run --locked python tools/operational_quality.py --actor ACTUAL_REVIEWER export answer ANSWER_ID --request-id EXPORT_REQUEST
uv run --locked python tools/operational_quality.py --actor ACTUAL_REVIEWER record PACKET_ID HUMAN_REVIEW.json --request-id REVIEW_REQUEST
uv run --locked python tools/operational_quality.py --actor ACTUAL_REVIEWER read PACKET_ID
```

For the other result types, use `recommendation SHORTLIST_ID` or `semantic_alert ALERT_ID` instead of `answer ANSWER_ID`. Python callers construct `OperationalReviews(db, workspace_id, recent=...)`. After `smi-ingest migrate`, a separate call of `migrate()` is not necessary. They call `export(kind, result_id, actor, request_id=...)`, `record(packet_id, review, actor, request_id=...)` and `read(packet_id, actor)`. A supplied public `RecentMonitoring` must belong to the same database and workspace. It keeps the configured retention clock. Production reads use the actual clock. The review owner accepts no source or model transport and no credentials.

The export pins the exact reviewed membership, all IDs and dependencies of the actual result-input support, the original result IDs and the method, model and schema versions. The public owners read these items again: the original text, the Unicode `[start,end)` spans and the dates of capture, source publication and ingestion. Interpretation spans belong only to the exact selected publication bundle and to the source assertion. Each original text keeps its subject identity and the source publication date of that subject. Absent or conflicting dates stay unknown. The time of the packet export does not refresh the source, and it does not supply a human review time. The results stay provisional observed, derived or generated judgments with their original limitations.

Copy only the returned `review_template` object into the human submission file. All its fields for reviewer, time, translation, translator, label and material error start unanswered. Supply actual values:

- `reviewer` must be equal to the trusted human actor. `attested` must be `true`. Supply an actual timezone-aware `reviewed_at` and the review `method_version`.
- `denominator` must be equal to the complete frozen `membership` count. `items` is a unique nonempty subset of those IDs. A partial review keeps the complete denominator and a pending completion status.
- Each item supplies these fields: `item_id`, the actual `translation`, a `translator` object, `label`, `ambiguity`, `material_error`, `error` and `correction`. The `translator` object has `actor_id`, `kind` (`human` or `automation`), `method_version` and `model_version`. `model_version` is required for automation and explicitly null for human translation.
- Labels use the existing compatible wire vocabulary `supported`, `unsupported`, `ambiguous`, `not_assessable`. A material error needs an explicit description. The optional fields for ambiguity, error and correction are explicitly null when they are absent. A correction is supplied text. The system never infers it from a label or from another model call.
- `marketer_usefulness` stays null unless a human supplies `useful` (boolean), `rationale`, the actual nonnegative `task_seconds` and the actual `inspected_posts`. There is no speed target. Review submissions have a limit of 256 KiB.

Equal request retries open the same packet or record again. While support is available, retry bodies or authors that change cause a conflict. New review requests append attributable serial revisions or corrections. Each packet admits a maximum of 50 records, and each workspace admits a maximum of 5,000 packets. The returned `bounds` states these limits. Exact retries stay recoverable at the limits. The owner refuses a new append or export that goes beyond its limit. These fields give the result:

- `records` keeps the safe attribution, membership and history.
- `review` shows the latest annotation body that is currently permitted.
- `denominators` states these memberships separately: the original selected membership, the submitted membership, the reviewed membership that is currently countable and the unavailable membership.
- `label_counts` counts only the annotations that are currently available, also the ambiguous and not-assessable items.

The owner never silently counts an unsupported or unavailable item as supported.

Export, record and read check these items again through the owning public readers: the current workspace, the full permission of each input for process, display and retention, and the derivation health. The check includes the model inputs that are unselected or unresolved. Source locks stay until the local review commits. Any unavailable input withholds the dependent result bodies, annotation bodies and countable labels. A retention loss permanently clears all retained annotation bodies for the reopened packet. Safe IDs, method and attribution metadata and purge tombstones stay.

An unavailable record returns `recording_status: support_unavailable` before the owner validates the submitted annotations or checks retry conflicts. Thus the required cleanup commits also for an invalid or conflicting submission. It appends no new review. A new unavailable export creates no packet and returns an unavailable outcome that is free of source content. Retention reconciliation also clears the existing review copies for that exact result. Current readers never use saved translations as replacement source evidence. This reconciliation occurs on these public operations, and there is no guarantee of deletion in the background. Exported JSON and human submission files are copies that the operator manages. Keep them only in the environment that the source permits. Remove them when necessary, and open the packet again before you use them.

The four `quality` dimensions deliberately have no automatic overall pass:

- `technical` stays pending in this contract. Assess the actual automated results independently.
- `translation_assisted` is pending for a missing or partial review. It is failed for an explicit uncorrected material error. It is recorded when the selected set has attributed annotations without such an error. "Recorded" describes the supplied review, not verified source truth or a numeric model accuracy.
- `japanese_original` stays `not_validated`. This translation-assisted journey supplies no qualified adjudication in the original language.
- `marketer_usefulness` is pending without actual human input. It is failed for an explicit negative judgment or an uncorrected material error. It is recorded for an explicit positive judgment.

The system infers no claim about source truth, Japanese-original accuracy, generalization, causal speed or sales. Software tests that use synthetic actors and translations are not receipts of actual human review. A real named review stays a separate prerequisite.

### P1 packet export and preview (S30)

The P1 screen of the [browser application](local-review.md#measurement-and-learning-and-the-p1-screen) exports and previews packets. It makes no browser review record. A reviewer records a review only with `tools/operational_quality.py record` or with `OperationalReviews.record`. No P1 command records, edits or deletes a review, a translation, a label, a correction or a usefulness judgment. [ADR 0027](adr/0027-p1-packet-preview-without-browser-review-records.md) gives the reasons.

The P1 adapter `smi_review.learning_reads.LearningReads` uses these owner operations:

- LC3 (`POST /api/v1/learning/packets`) calls `export_with_disposition(kind, result_id, actor, request_id='p1:packet:<request_id>', include_synthetic=False, guard=..., lock=...)` as the server human actor. The owner first runs `lock`, which takes only the P1 request lock, so LC3 takes that lock before any source lock. Then it reads the saved request, so an exact replay returns `duplicate` also after the result changed or became unreadable. Then the owner reads the result, takes the workspace lock, runs `guard` and reads the saved request again. Unavailable support commits the retention cleanup, writes no packet and gives 409 `review_support_unavailable`. The receipt is `{status, packet_id}` with `exported` or `duplicate`. `export` keeps its order and its result.
- LR4 (`GET /api/v1/learning/packets`) calls `packet_page`. It lists the packets of the workspace, newest first by `(exported_at, packet_id)`, with `limit` from 1 to 50, default 20. It does not list a packet exported with `--include-synthetic`, and `packet_count` and the cursor ignore such a packet. The query key `campaign` keeps only the recommendation packets of that campaign.
- LR5 (`GET /api/v1/learning/packets/{packet_id}`) calls `preview`. `preview` returns the `read` projection and the validity metadata of one transaction. It takes the source locks before the packet row lock, as `read` does. Each packet operation asks for the shared interpretation locks of a saved query in ID order ([planning records](planning.md)).
- LR1 counts the packets of each shown shortlist through `packet_counts`, without synthetic packets.

LC3 accepts the three owner kinds. The P1 screen offers the export only for a generated current-KB shortlist of the campaign with at least one selected candidate. If the shortlist has packets, the export control lists them and asks for a confirmation before it makes another packet.

LR5 shows the packet with these bounds. Each capped list has a count and a truncated flag:

- `membership`: at most 200 members.
- `records`: at most 50 records, newest first. Each record shows its reviewer, times, method, reviewed item count, translators and purge flag.
- `review_items`: null, or at most 200 items.
- `sources`: at most 100 observations. `sources` holds every query member of the result, also members that are not selected. `membership`, `denominators` and `review_items` cover the selected members only.

`original_text`, `translation`, `error` and `correction` above 2,000 code points are cut at 2,000 code points, and `truncated_fields` names their paths. Otherwise `original_text` is the owner text with no normalization, translation or case change. `original_language` is `not_recorded` for each text: P1 does not guess a language. `submission` is the fixed value `operator_tool`, and the packet view shows the text that names `tools/operational_quality.py record`.

An export writes no record. After LC3, LR5 shows `records` `[]`, `recording_status` `pending` and the start value of each quality dimension: `technical` `pending`, `translation_assisted` `pending`, `japanese_original` `not_validated` and `marketer_usefulness` `pending`. No P1 value is `passed`. `label_counts` shows `unsupported`, `ambiguous` and `not_assessable` as their own counts. An incomplete review (fewer submitted items than `selected`) with no uncorrected material error keeps `translation_assisted` `pending`. An incomplete review with an uncorrected material error gives `failed`, as the owner assessment does.

LR5 is a governed read: the owner keys are `support` and `knowledge` for a recommendation or an answer, and `recent_x` for a semantic alert. A lost display or retention permission gives governed data with null leaves. The packet keeps `exported_by`, `exported_at` and the reviewer, version and purge flag of each record. `sources[].texts` is empty and `review_items` is null. A retention loss purges the review bodies as the owner does, and LR5 then shows `records[].purged` true. LR5 is withheld only when the owner metadata is broken or the display lease expired. Then the `data` holds only the metadata `{selection, reason}`, and the screen shows the withheld text and no attribution.

The owner fetches stored values with these rules. Each packet and record fetch selects a JSON column as text and a time only when it is finite and its year in the session time zone is 1 to 9999. A damaged stored value becomes `{state: "unreadable", code: "operational_review_state_unreadable"}` at its own leaf. A stored review body is readable only in the full shape that `record` writes, with each reviewed member one time and no other member. If it is not, the marker replaces the review items, the label counts and the quality values that come from the body. Each attribution key that `record` does not write in that form is the marker at that key only. The owner reads each key of a packet manifest alone: a damaged or too deep value of one key is the marker at that key only, and the other keys stay readable. Thus the CLI `read` shows such marker leaves and does not fail. LR4 and LR5 show the P1 marker `{state: "unreadable", code: "learning_value_unreadable"}` at the same leaf. `record` on a packet whose stored membership is not readable raises `operational_review_state_unreadable` and writes nothing. An LC3 replay of a packet with damaged columns still returns `duplicate`.

The same screen saves proposed plans and human notes ([planning](planning.md#p1-screen-s30)). Its form routes `POST /campaigns/{id}/plans` and `POST /campaigns/{id}/notes` are retired (404, no row), and LR1 to LR3 with LC1 and LC2 replace them. A default gap sentence of a new plan is stored in the UI locale that the form shows. Stored text is original human input, and the system does not translate it later.
