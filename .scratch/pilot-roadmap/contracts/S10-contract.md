# S10 contract

Lane: full — public /api/v1 routes and command, locale table, protected AGENTS.md files.

Status: plan gate and round-0 decisions merged (S10-L, S10-Q1 to S10-Q8b, S10-G1 to S10-G27; G19 from the spec). The binding rules are in `.scratch/pilot-roadmap/reviews/S10-constraints.md`. The round-0 follow-up answers S10-M1 to S10-M3 are merged. The round-1 decisions S10-R1-C2 and S10-R1-C4 are merged (AC7, AC4). Source spec: `implementation-roadmap/specs/10-workspace-and-evidence.md`, cited below as "S10 §<section>". Shared contract: `implementation-roadmap/architecture-target.md#shared-contract` ("AT §Shared contract"). Client foundation rules: `docs/local-review.md` D1–D4 ("LR D<n>").

## Objective

A marketer opens all saved campaigns and inspects exact permitted evidence through one shared inspector, in EN or KO. S10 delivers the campaign index and detail reads and the shared governed inspector (observed/derived/human bases, independent dates, conflicts, full-input membership, truncation and current availability), with the EN/KO keys for these screens. Shell, navigation, theme, i18n mechanism and adapter framework come from S04. There is no hosted authentication and no arbitrary source embedding. (S10 §User outcome; §Scope and non-goals.)

## Definitions used by this contract

- **Workspace facade**: the new `smi_review` class `ReviewWorkspace`, built by `ReviewApp` from the existing owner instances. It has the public reads `campaigns(context, cursor, limit)`, `campaign(context, campaign_id)` and `evidence(context, selection_id, include_synthetic=False)`. Each returns an `ApiRead`. It holds no SQL.
- **Selection**: one comparison candidate of a frozen-dataset or a current-knowledge comparison, identified by `comparison_candidates.id` (UUID). The client treats the selection ID as an opaque value. [S10-Q1]
- **Support row**: one `comparison_support` row of the selected candidate (`observation_id`, nullable `source_assertion_id`, nullable `interpretation_id`).
- **Member**: one distinct observation among the candidate's support rows. Members are ordered by the smallest `comparison_support.id` of each observation. [S10-G3]
- **Blocked member**: a member whose `availability` is `unavailable` (AC4 member rule).
- **Owner metadata**: the triple `checked_at` (the owner transaction's database time, UTC), `frontier` (an opaque digest string chosen by that owner over the current content-free state of the exact inputs) and `expiries` (the policy `expires_at` values of the members that the policy permits). Owners: `campaigns`, `ingestion` (current-KB and frozen-dataset), and `knowledge` when a member has an interpretation. No table is added for the frontier. [S10-Q5, S10-G5]
- **Request time**: for every S10 route, the `now` that the router uses for `checked_at` checks and the deadline is the database time of the same transaction as the owner read. [S10-G26]
- **Excerpt bound**: every source and human text value (JSON string that is not an ID, code, enum value or date) that an S10 read returns is cut to its first 500 characters (Unicode code points) in the index read and its first 2,000 characters in the detail and inspector reads. Each JSON object that holds a cut value has the key `truncated_fields`: the list of its cut keys, in key order; an object with no cut value has no `truncated_fields` key. A string entry of a list that holds human text (for example `document.platforms[]`) is cut too, and the object that holds the list lists the list's key in `truncated_fields`. The judgment `reason` text in `derived.judgments` and `conflicts` is human text and is cut. IDs, codes and enum values are never cut: member `reason` codes, `*_id` values, `*_ids` lists, `unknowns[]`, `product_ids[]`, `known_accounts[]`, `truncated_fields`, account-key identity fields and criterion `kind` and `id`. The rule depends on the path, not only on the key. [S10-R1-C5] A value at or below the bound is unchanged. Lists keep their count limits. A response that is still over 1 MiB after the cut gives the installed 500 `response_too_large`; this is a documented known limit. [S10-G13, S10-M1]
- **Standard fixture**:
  - Two campaigns, A and B, saved through `CampaignStore.start` by `local-marketer`. A has one current-KB comparison with three candidates. Candidate C1 has two members: M1 (one support row with a caption assertion and an interpretation) and M2 (one support row with a `published_at` assertion and no interpretation). A also has one human shortlist draft. B has no comparison.
  - All sources are offline and non-synthetic. Each policy is `can_process = can_retain = can_display = true` with `expires_at` equal to the trusted clock plus 1 hour.
  - `[review].display_max_age_seconds = 30` and `revalidation_interval_seconds = 15`.
  - One imported dataset `jp-kbeauty` and one registered catalog.

## Acceptance criteria

1. **AC1 — Campaign index read.** `GET /api/v1/campaigns` accepts only the query keys `cursor` and `limit`, each at most once.
   - `limit` matches `[1-9][0-9]{0,2}` and has a value 1–100; default 25. Every other spelling (sign, leading zero, underscore, space, empty, non-ASCII digit) gives 400. [S10-Q6, S10-G17]
   - `cursor` is the opaque value from a previous response, a keyset over `(created_at, id)`.
   - The response is an envelope with `kind: "read"`, `content_state: "source_free"`, `frontier: null`, `display_valid_until: null` and `allowed_actions: ["create_campaign"]`.
   - `data` is `{"campaigns": [...], "next_cursor": str | null, "inputs": {"dataset_count": int, "catalog_count": int}}`. [S10-Q8]
     - A readable campaign item has exactly the keys `campaign_id`, `created_at`, `owner_id`, `brief_version`, `shortlist_version`, `objective`, `brand_id` and `target_market`, plus `truncated_fields` when a value is cut at 500 characters (Excerpt bound).
     - `data` has no campaign total. [S10-M2]
     - A campaign whose current brief document cannot be read has exactly the keys `campaign_id` and `unreadable` (value `campaign_brief_unreadable`). The other items are unchanged. The rule is the detail's document rule, including `criteria`; the profile is not part of the index rule. [S10-G15, S10-R1-C8]
     - The order is `created_at` descending, then `id` ascending.
     - Following `next_cursor` returns each campaign that existed at the first request exactly once. `next_cursor` is null on the last page. A campaign saved between two page requests appears on no later page. A well-formed cursor past the end gives `campaigns: []` and `next_cursor: null`. [S10-G25]
   - Unknown keys, repeated keys, a bad `limit` or an undecodable cursor give HTTP 400 `invalid_request` with retry kind `new-human-request`, before any owner read.
   - After a process restart with the same database, all pages return the same IDs, versions and order. [S10 §Owners; §UI reads; S10-A01.]
2. **AC2 — Campaign owner ports.**
   - `CampaignStore.list_campaigns(actor, *, after=None, limit=None)`:
     - With both arguments omitted, it returns the same list as before S10.
     - With `limit` set (1–100), it returns at most `limit` items strictly after the keyset `after = (created_at, id)` in the AC1 order, using SQL keyset paging.
     - A `limit` outside 1–100 raises `EvidenceError('invalid_campaign_page')` before any database access.
     - A brief document that cannot be read gives the AC1 unreadable item, only on the paged call; the call without `limit` keeps its installed behaviour.
   - `CampaignStore.read_campaign_overview(campaign_id, actor)` is a new source-free read. It performs no governed read (no `read_comparison`, `read_ranking_assessment` or `read_interpretation`), no purge and no write. [S10-G14]
   - Both ports first apply the installed workspace check. [S10 §Owners; AT §Shared contract.]
3. **AC3 — Campaign detail read.** `GET /api/v1/campaigns/{campaign_id}` returns `read_campaign_overview`.
   - It accepts no query keys. `campaign_id` must be a canonical lower-case UUID, otherwise 400 `invalid_request`. A missing or foreign-workspace campaign gives 404 `not_found` with retry kind `same-read`.
   - The response has `content_state: "source_free"` and this `data`:
     - `campaign_id`, `owner_id`, `created_at`, `brief_version` and `shortlist_version`;
     - `briefs`: each brief's `id`, `version`, `document`, `executable_profile`, `recorded_by` and `recorded_at`; a brief whose stored document or profile cannot be read (also when it nests deeper than 32 levels [S10-R1-C6]) has exactly `id`, `version` and `unreadable: "campaign_brief_unreadable"` [S10-G15];
     - `comparisons`: each comparison's `id`, `brief_id`, `prepared_at`, `prepared_by`, `source_mode` (`frozen_dataset` or `current_knowledge`) and `candidates`, a list of `{candidate_id, position}` in `position` order [S10-G23];
     - `shortlists`: each shortlist's `id`, `comparison_id`, `brief_id`, `version`, `status`, `recorded_by`, `actor_kind`, `method_version`, `source_shortlist_id` and `recorded_at`.
   - `data` contains no candidate body, account key, origin, reason, interpretation output or ranking judgment. [S10-Q4]
   - `allowed_actions`, calculated on the server, in this order:
     - `revise_brief` exactly when the request actor kind is `human`;
     - `open_planning` always;
     - `inspect_comparison` exactly when at least one comparison has at least one candidate.
   - After a process restart it returns the same values. [S10 §UI reads; §Invariants; S10-A01.]
4. **AC4 — Inspector read.** `GET /api/v1/evidence/candidates/{candidate_id}` accepts only the query key `synthetic` (`true` or `false`, default `false`). The display purpose is fixed by the route.
   - **Envelope kinds.**
     - At least one member, and at least one returned member not blocked: `content_state: "governed"`, a non-empty `frontier` object keyed by owner (`campaigns`, `ingestion`, and `knowledge` when a returned member has an interpretation) and `display_valid_until` (AC5).
     - Order: for a frozen-dataset candidate the dataset checks (synthetic dataset without `synthetic=true`; member count different from the manifest) run first, also with zero members, and give the withheld envelope of AC7. [S10-R1-C4]
     - Zero members, dataset checks passed: `content_state: "source_free"`, view state `empty`, with the stored judgments (each `state: "unknown"`). [S10-G1]
     - Every returned member blocked, a synthetic member without `synthetic=true`, invalid owner metadata, or a frozen dataset whose member count differs from its manifest: `content_state: "withheld"` (AC7).
   - **`data` fields (governed and source-free):**
     - `selection`: `{kind: "comparison_candidate", candidate_id, comparison_id, campaign_id, account_key, origin}`. A candidate whose stored `account_key` cannot be read gives `selection: {kind, candidate_id, comparison_id, campaign_id, unreadable: "candidate_identity_unreadable"}`. [S10-G15]
     - `availability` (one value, AC4 order rule), or null when there are zero members.
     - `members`: the returned members in member order. Each has exactly `observation_id`, `assertion_ids` (the non-null `source_assertion_id` values of its support rows, in support-row order; `[]` for a metrics-only observation [S10-G4]), `interpretation_ids` (the non-null `interpretation_id` values, in support-row order), `availability` (`available`, `review_required` or `unavailable`) and `reason` (null or a member reason of AC9).
     - `observed`: for each returned member with `availability: "available"`, one item per entry of its `assertion_ids`. Each item has `observation_id`, `assertion_id`, `field`, `state` (the stored value unchanged: `observed`, `not_returned`, `unavailable` or `removed`) [S10-GATE-C1], `value`, `locator`, `source_reference`, `provider` and the dates `published_at`, `captured_at`, `source_as_of`, `ingested_at` and `derived_at`. `published_at` is the stored value of the item's subject's `published_at` field assertion with `state: "observed"` in the member's derivation; the item's subject is the entity (`subject_id`) of the item's assertion. The ingestion owner reads it (`IngestedEvidence.read(..., published_at=True)` puts `published_at` on each returned assertion entry, by the one rule `smi_ingestion.support.subject_published_at`) inside the caller transaction under the display policy check. It is null when that subject has no such assertion, also when a sibling subject of the same observation has one; when the subject's observed values differ; and when a stored value is not text (number, list, object or missing) [S10-R2-Q1]; in both comparison modes. There is no member-level date. [S10-R1-C1, S10-R2-C1] A metrics-only member has no `observed` item. [S10-G4]
     - `derived`: `{interpretations, judgments, unknowns, criteria_profile}`.
       - `interpretations`: for each available member, its supported interpretations, each with `interpretation_id`, `method`, `state`, `supporting_assertion_ids` and `derived_at`.
       - `judgments` and `unknowns`: the candidate body exactly as stored (`criterion_id`, `label`, `state` in `satisfied`, `not_satisfied_on_evidence` or `unknown`, `required`, `unknown_handling`, `support_ids`, `review_status`), only when `body_state` is `shown`; otherwise both are null.
       - `criteria_profile`: when the comparison has `criteria_interpretation_id`, `{interpretation_id, criteria}` with the generated executable criteria; otherwise null. [S10-G12]
     - `body_state`: exactly one of, in this precedence: `purged` (stored body is null), `unreadable` (stored body cannot be read; code `candidate_body_unreadable`) [S10-G15], `withheld_truncated` (`truncated` is true) [S10-G2], `withheld_member_unavailable` (a returned member is blocked), `withheld_review_required` (a returned member is `review_required`), `shown`.
     - `human`: `{brief_id, version, recorded_by, recorded_at, criteria}`, where `criteria` is the exact criteria of the comparison's human brief (`criterion_id`, `label`, `kind`, `value`, `operator`, `required`, `unknown_handling`), also when the comparison ran on generated criteria. A brief that cannot be read gives `human: {brief_id, unreadable: "campaign_brief_unreadable"}`. [S10-G12, S10-G15]
     - `conflicts`: when `body_state` is `shown`, the judgments whose state is `not_satisfied_on_evidence`; otherwise `[]`.
     - `total_members`, `returned_members` and `truncated` (AC6).
   - **Member rule.** In this precedence:
     - policy cannot be read (any key that the policy loader reads is missing, of the wrong type or out of range) → `unavailable`, `source_policy_unreadable`;
     - policy denies display (`can_display` false, `revoked`, or `expires_at` at or before `checked_at`, also when it passes during the request) → `unavailable`, `source_policy_denied` [S10-G5];
     - an interpretation of the member is no longer supported → `unavailable`, `superseded_review_required` [S10-G7];
     - derivation superseded (`current` false) → `review_required`, `superseded_review_required`;
     - otherwise `available`, reason null.
   - **Availability order** (one value) [S10-G6]: `unavailable` when every returned member is blocked; else `partial` when at least one returned member is blocked; else `review_required` when at least one returned member is `review_required`; else `available`. Every member keeps its own reason.
   - **Separate dates.** Each date is a separate key. A null date stays null; it is never replaced with another date or the import time.
   - **Source links.** `source_reference` is the stored reference when it is a string whose scheme is `http` or `https` in any letter case, with a non-empty host name (`urlsplit(reference).hostname`; a port without a host such as `http://:80/p` is refused [S10-R1-C13]) and no user name or password (an empty `@` user name is refused); otherwise null. A loopback host is treated like any other host. The client never fetches or embeds it. [S10-G18]
   - **Errors.** A missing or foreign-workspace candidate gives 404 `not_found`. A bad UUID or query gives 400 `invalid_request`.
   - **No authority.** The response has `allowed_actions: []` and no `receipt`; no S10 response is accepted as input to a command, task, model or source operation. [S10 §Scope; §UI reads; AT §Shared contract.]
5. **AC5 — Owner metadata ports and deadline.**
   - **Ports.** Each contributing owner exposes one public content-free validity read for exact IDs, inside the caller transaction:
     - `IngestedEvidence.validity(references, actor, *, include_synthetic, connection)` for current-KB comparisons, and `EvidenceSetReader.validity(dataset_id, observation_ids, actor, *, include_synthetic, connection)` for frozen-dataset comparisons, with equal results for equal member states;
     - `KnowledgeQueries.validity(interpretation_ids, actor, *, include_synthetic, connection)` for interpretation members;
     - `CampaignStore.read_candidate_evidence(candidate_id, actor, *, include_synthetic, connection)`, which composes them.
   - **Port contents.** Each port returns `checked_at`, `frontier` and `expiries` (the knowledge port returns an empty list), and a per-member state. The ingestion ports take an optional `display_ids`: only these observations' policy deadlines enter `expiries`; the frontier and member states cover every pair. It returns no source value. It reconciles only the nominated observations through the existing lifecycle port. An unreadable policy is a member state, never an exception; a policy field that drives retention (`can_retain`, `revoked`, `expires_at`) that cannot be read denies display and purges nothing. [S10-G16]
   - **Expiries.** The ingestion expiries are the policy `expires_at` values of the returned members that the read reports as `available` or `review_required`. A member that is `unavailable` for any reason adds no expiry: `IngestedEvidence.validity` (and so `EvidenceSetReader.validity`) lists an expiry only when the policy permits display and retention at `checked_at`, and `read_candidate_evidence` reads `KnowledgeQueries.validity` first and nominates as `display_ids` only the returned members whose interpretations are all supported. Each owner's expiry list is still used as the owner returned it. [S10-G5, S10-R1-C3]
   - **Frontier changes** when, for a member of the selection, any of these events happens: `can_process`, `can_display` or `can_retain` changes; `revoked` changes; `expires_at` changes; the observation's retention purge state changes; the derivation `active` state changes; the interpretation support state changes; the candidate body is purged.
   - **Frontier does not change** for: a repeated read with no event; a process restart; any event on an observation that is not a member; a new campaign, brief revision, comparison or shortlist; a locale preference save; a new observation of the same account; the passing of time alone.
   - **Composition.** Each owner result (`campaigns`, `ingestion` current-KB or frozen-dataset, and `knowledge` when a returned member has an interpretation) is checked before composition: `checked_at` is a timezone-aware time, `frontier` is a non-empty string, `expiries` is a list of timezone-aware times each strictly after that owner's `checked_at`; each time converts to UTC and `checked_at + max(display_max_age_seconds, 300 s)` does not overflow [S10-R1-C7]. Any broken value (missing, naive, not a time, not convertible to UTC, an empty frontier, or an expiry at or before the owner's `checked_at`) gives `content_state: "withheld"` with `data` = `{selection: {kind, candidate_id}, reason: "unavailable"}`. The envelope `checked_at` is the earliest owner `checked_at`; the expiry list is all owners' expiries together. [S10-GATE-P1, S10-GATE-P1b]
   - **Deadline.** The envelope `display_valid_until` is `min(checked_at + display_max_age_seconds, every expiry)`. A member with no `expires_at`, or with a capture date of any age, adds no expiry: with only such members, `display_valid_until = checked_at + display_max_age_seconds`.
   - **Request time.** The router checks `checked_at` and the deadline against the request time (Definitions). An owner database clock ahead of the application host clock does not withhold the read. [S10-G26]
   - **Invalid metadata.** A missing or non-UTC-convertible `checked_at`, an empty frontier or a deadline at or before `checked_at` gives `content_state: "withheld"` with `data.reason: "unavailable"` (AC7). [S10 §Owners; LR D4; api/AGENTS.md.]
6. **AC6 — Membership and truncation.**
   - The inspector returns at most 100 members (observations) in member order. [S10-Q7, S10-G3]
   - `total_members` is the exact count of distinct observations of the candidate's support rows. `returned_members` is `min(total_members, 100)`. `truncated` is true exactly when `total_members > 100`.
   - The values and interpretations in `observed`, `derived` and `conflicts` come only from returned members. Members after the first 100 are counted and never read or listed.
   - The body purge and the synthetic check (AC7) use every support row of the candidate, with no value read: a retention loss or a synthetic member after the first 100 has the same effect as one inside the first 100. [S10-M3]
   - When `truncated` is true, `body_state` is `withheld_truncated` (unless `purged` or `unreadable`), and the view shows `inspector.body.truncated`. Known cost: a candidate with more than 100 observations shows no body. [S10-G2]
7. **AC7 — Withdrawal, restriction and withheld envelopes.**
   - **One member display-withdrawn** (`can_display = false`), other members permitted: `content_state: "governed"`, `availability: "partial"`. A revoked or expired member is a retention loss (`body_state: "purged"`); it also counts as withdrawn with `availability: "partial"`, and a later restored policy does not bring the body back. [S10-R1-C2]
     - Absent: the withdrawn member's `observed` items, link and dates; its interpretations; the candidate's `judgments` and `unknowns` (`body_state: "withheld_member_unavailable"`); the body judgments in `conflicts`.
     - Present: the withdrawn member's `members` entry with its IDs, `availability: "unavailable"` and `reason: "source_policy_denied"`; the other members' entries, `observed` items and interpretations; `selection`, `human`, `criteria_profile`, `total_members`, `returned_members` and `truncated`.
     - No other label, excerpt, date or value of the withdrawn member appears in `data`.
   - **Withheld envelope.** `data` has exactly these keys:
     - every returned member blocked: `selection: {kind, candidate_id}`, `reason: "restricted"`, `availability: "unavailable"` and `members` (IDs, availability and reason only);
     - a synthetic member and `synthetic` not `true` (one synthetic member is enough, also after the first 100 [S10-M3]): `selection: {kind, candidate_id}`, `reason: "restricted"`, `exclusion: "synthetic_evidence_excluded"` [S10-G8];
     - invalid owner metadata, or a frozen dataset whose member count differs from its manifest: `selection: {kind, candidate_id}`, `reason: "unavailable"` [S10-G9, S10-G27].
     - `selection` never has `account_key` or `origin` in a withheld envelope. [S10-G11]
   - **Retention loss** of a member (also after the first 100 [S10-M3]) purges the candidate's copied body through the existing campaign purge on this read (`body_state: "purged"`). A later restored policy does not bring it back. An unreadable retention field purges nothing. [S10-G16]
   - In the client DOM after any of these responses, no text node or attribute holds a withdrawn value. [S10 §Failure and recovery; S10-A03.]
8. **AC8 — Client screens, URL and freshness.**
   - **Screens.** New bundled modules render the campaign index, the campaign detail and the inspector in the shell's evidence region of `GET /`. [S10-Q2]
   - **URL scheme.** `GET /` reads the query keys `campaign` and `candidate` (each a selection ID) beside the existing `locale`. [S10-G24]
     - `/` shows the index; `/?campaign=<id>` shows the index and that campaign's detail; `/?campaign=<id>&candidate=<id>` also opens the inspector for that candidate. `candidate` without `campaign` opens the index and the inspector.
     - Selecting a campaign or a candidate adds one history entry with the new query. Back and Forward restore the screens of the query they reach.
     - Reload, a new tab with the same URL and a reload after a server restart reopen the same screens.
     - A `campaign` or `candidate` value that is not a canonical UUID shows `campaigns.notFound` or `inspector.notFound` without an API request; a 404 for either shows the same text.
   - **Candidate entry point.** The detail lists each comparison's candidates from `comparisons[].candidates`; activating one sets `candidate=<candidate_id>` in the URL and opens the inspector. [S10-G23]
   - **Freshness.** The inspector opens one `createFreshness` view per selection key `candidate:<uuid>`, and it renders governed values only in its `show` callback. On `withhold` it removes every dependent text node, attribute value and list entry.
   - **Revocation.** After a member is revoked on the server, the first successful revalidation (timer, focus, navigation or explicit) removes that member's values from the DOM.
   - **Deadline.** At `display_valid_until`, with no successful revalidation, all governed values are cleared.
   - **Old responses.** An older response that completes after a newer withhold restores nothing.
   - **Retained state.** The client keeps no source value in retained state, `localStorage`, `sessionStorage` or IndexedDB. [S10 §UI reads; S10-A05; LR D4.]
9. **AC9 — States and recovery text.**
   - **Inspector view states.** Exactly one at a time, from the latest settled outcome of the current selection key:
     1. `loading` — from `open` until the first outcome [S10-G10];
     2. `stale` — the lease expired;
     3. `unavailable` — an error envelope while no lease is valid, invalid metadata, a withheld envelope with `data.reason: "unavailable"`, or the freshness reasons `invalidated`, `navigation` and `closed` [S10-G10]; a 404 shows `inspector.notFound`, other errors show `inspector.state.unavailable`;
     4. `restricted` — a withheld envelope with `data.reason: "restricted"` [S10-G9];
     5. `empty` — a source-free response with zero members [S10-G1];
     6. `partial`, `review_required` or `available` — a governed response, from its `availability`.
     - An error envelope while the lease is still valid keeps the shown values and the current view state. [S10-G10]
     - `available` has no recovery text. Each other state has its own EN and KO key `inspector.state.<state>`.
   - **Body notices.** `body_state` other than `shown` shows its own key `inspector.body.<body_state>`, beside the view state.
   - **Index states.** `campaigns.empty` on a first page with zero campaigns; `campaigns.noMore` on a later page with zero campaigns (never `campaigns.empty`) [S10-G25]; `campaigns.inputsRequired` ("Load your evidence first" with the offline setup commands) when `dataset_count` is 0 or `catalog_count` is 0 [S10-Q8b]; `campaigns.unreadable` on an unreadable item.
   - **Member reasons.** The member reason codes are exactly `source_policy_denied`, `superseded_review_required` and `source_policy_unreadable`. The selection exclusion code is `synthetic_evidence_excluded`. The unreadable codes are `campaign_brief_unreadable`, `candidate_body_unreadable` and `candidate_identity_unreadable`. Each code has one entry in one finite client map that `tools/check_client.mjs` discovers, with EN and KO text. An unknown code shows `inspector.state.unavailable` text and the member stays listed with its IDs. [S10-G8]
   - **Failed reads.** A failed read keeps the selected `campaign_id`, `candidate_id` and request IDs, and every original human input on the screen. [S10 §Failure and recovery.]
10. **AC10 — Locale.** [S10-Q3, S10-G20, S10-G21]
    - **Switch.** The EN/KO switch on the index, detail and inspector screens and on the legacy brief forms changes the page language at once. It keeps:
      - every input and textarea value, including CJK and emoji text;
      - the selected `campaign_id` and `candidate_id`;
      - criterion IDs, semantic select values and request IDs.

      It changes only catalog-marked text and `document.documentElement.lang`. When the current URL has `locale`, the switch replaces its value with the chosen locale without a new history entry.
    - **Save.** Each switch sends one `POST /api/v1/preferences/locale` (AC11). When the command does not return a receipt (CSRF refused, database unavailable, conflict, transport failure), the page keeps the chosen language and shows `locale.unsaved`; drafts and IDs are kept.
    - **Precedence on page load** (bootstrap): a valid `?locale=` (`en` or `ko`) applies to that page only and leaves the stored row unchanged; an invalid `?locale=` gives 400 `invalid_request` as before S10; with no `?locale=`, the stored locale of the request actor applies; a stored value other than `en`/`ko`, no row, or a preference read that fails gives `en`.
    - **Bootstrap data** adds `locale_preference: {locale: "en" | "ko" | null, version: int | null}` for the request actor. A stored row with a damaged locale (not `en` or `ko`) gives `locale: null` with that row's `version`; both values are null only when no row exists. When the preference read fails, `locale_preference` is null. [S10-GATE-C2]
    - **Actor scope.** The preference row belongs to `(workspace_id, actor_id)`; a server started with another actor reads its own row or the default, and leaves the other row unchanged.
    - **No renewal.** A locale change renews no lease and starts no governed read; the preference command is the only request it sends.
    - **Source text.** Source values keep their original language. [S10-A02; LR D1.]
11. **AC11 — Locale command and boundary protection.**
    - **Command.** `POST /api/v1/preferences/locale` with the JSON body `{"request_id": <uuid>, "expected_head": <int | null>, "payload": {"locale": "en" | "ko"}}` and no other key (a `target` key gives 400).
      - `expected_head` is the current preference version of the request actor (null when no row). An integer below 1, including 0, gives 400 `invalid_request`. [S10-GATE-C3]
      - Success appends version `expected_head + 1` (or 1) and returns a command envelope with `content_state: "source_free"`, `request_id` and `receipt: {"status": "saved", "locale", "version"}`.
      - The same `request_id` with the same locale returns `receipt: {"status": "duplicate", "locale", "version"}` with the original version, also after newer saves and a restart.
      - The same `request_id` with a different locale gives 409 `conflict`; a stale `expected_head` with a new `request_id` gives 409 `conflict`; both leave the rows unchanged.
      - A locale other than `en` or `ko` (`fr`, `KO`, `ko-KR`, `""`, a non-string) gives 400 `invalid_request` with the rows unchanged.
    - Every S10 route rejects:
      - a foreign `Host` with 403 and no handler call;
      - the query keys `actor`, `actor_id`, `workspace`, `workspace_id`, `capabilities` and `correlation_id` with 400 `invalid_request`.
    - The locale command also rejects, with the rows unchanged:
      - a missing or wrong `X-CSRF-Token` with 403 `csrf_required`;
      - a foreign or null `Origin` with 403;
      - forged identity fields in the JSON body with 400 `invalid_request`.
    - Responses keep `Cache-Control: no-store`, the S04 CSP and `Referrer-Policy: same-origin`. Source links are HTTP(S) only and are never fetched or embedded. All of this is checked through public loopback HTTP. [S10-A04; S10 §Invariants.]
12. **AC12 — Catalog completeness.** `catalogs.mjs` adds the `campaigns.*`, `inspector.*` and `locale.*` namespaces with identical EN/KO keys and placeholders. `node tools/check_client.mjs` passes. Removing one KO key from these namespaces makes it fail. [S10-A05; LR D3.]
13. **AC13 — Legacy retirement after parity.** [S10-Q2, S10-Q8b, S10-G22]
    - **Parity list.** With the same database, the new index at `GET /` shows:
      - for each campaign: `objective`, `brand_id`, `target_market`, `brief_version`, `shortlist_version`, `owner_id`, `created_at` and a link to its detail;
      - the empty-campaign text when there are no campaigns;
      - the "Load your evidence first" guidance exactly when the dataset count or the catalog count is zero;
      - the create-brief link to `/campaigns/new`.
    - **Dropped on purpose.** The new index does not show the legacy "Loaded evidence" dataset panel or the legacy total campaign count ("Your campaigns N"); `docs/local-review.md` states both in one place. [S10-G22, S10-M2]
    - **Removed.** The legacy `views.home` body and its route branch are absent from the S10 head; `GET /` returns the shell with the new index, and the parity list above is asserted on it.
    - **Unchanged.** `GET /campaigns/{id}`, `/comparisons/{id}`, `/shortlists/{id}`, `/campaigns/new` and all form POSTs return the same status and body markers as before S10. [S10 §UI reads; S10-A05.]
14. **AC14 — Docs and checklist.** Each file contains the statement given, in this meaning (wording may follow ASD-STE100):
    - `docs/local-review.md`: the routes `GET /api/v1/campaigns`, `GET /api/v1/campaigns/{campaign_id}`, `GET /api/v1/evidence/candidates/{candidate_id}` and `POST /api/v1/preferences/locale`, with their envelopes, limits, view states, body states and codes as AC1–AC11 state them; "The new campaign index replaces the old home page. It does not show the 'Loaded evidence' dataset panel or a total campaign count; both were removed on purpose."; the excerpt bounds (500 characters in the index, 2,000 in the detail and inspector) with `truncated_fields`; "A response that is still over 1 MiB after the cut fails with `response_too_large`. This is a known limit."; and the S04 sentences of R27 rewritten.
    - `docs/architecture.md`: "`smi_review.ReviewWorkspace` is the read facade of the campaign workspace. It composes the public reads of `CampaignStore`, `IngestedEvidence`, `EvidenceSetReader` and `KnowledgeQueries`, holds no SQL, and serves the campaign index, the campaign detail and the evidence inspector. Owner validity reads supply checked time, an opaque frontier and expiries; the router takes its request time from the owner transaction. `smi_review` owns the locale preference table and command."
    - `src/smi_review/AGENTS.md`: "`ReviewWorkspace` composes owner reads only; it holds no SQL and adds no lease. The locale preference is presentation state per local actor."
    - `src/smi_review/api/AGENTS.md`: "S10 installs governed reads. A governed read gets checked time, frontier and expiries only from owner validity reads; request time comes from the owner transaction; a withheld envelope carries only `selection {kind, candidate_id}` and the closed `reason` (`restricted` or `unavailable`). The locale command is the only S10 command."
    - `src/smi_review/static/client/AGENTS.md`: "The inspector renders governed values only in its freshness `show` callback, keeps selection in the URL query, and maps every view state, body state and code through one finite catalog map."
    - `src/smi_campaigns/AGENTS.md`: "`list_campaigns(after=, limit=)` pages by `(created_at, id)`; `read_campaign_overview` is source-free and performs no governed read or write; `read_candidate_evidence` composes owner validity reads for one candidate and applies the existing purge."
    - `src/smi_ingestion/support/AGENTS.md`: "`IngestedEvidence.validity` returns checked time, a content-free frontier, expiries and per-member states for exact references; an unreadable policy is a member state, denies display and purges nothing."
    - `src/smi_ingestion/evidence_sets/AGENTS.md`: "`EvidenceSetReader.validity` gives the same result as `IngestedEvidence.validity` for frozen datasets; a member count that differs from the manifest is an unavailable result."
    - `src/smi_knowledge/AGENTS.md`: "`KnowledgeQueries.validity` returns checked time, a content-free frontier and the support state of exact interpretation IDs."
    - `docs/campaigns.md`: the two new campaign ports and the paging rule.
    - The physical ERD: the locale preference table.
    - `docs/client-review-checklist.md`: an S10 section for S25/S35, which is not a build gate. [S10 §Data migration and documentation; §UI reads.]

## Edge-case table

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
|---|---|---|---|---|
| R1 | C2.1 | `GET /api/v1/campaigns?limit=1` with campaigns A (newer) and B | `campaigns` = [A], `next_cursor` non-null; following it gives [B], `next_cursor` null | AC1 |
| R2 | C2.7 | `limit=0`, `limit=1`, `limit=100`, `limit=101` | 400 `invalid_request`; 1 item; ≤100 items; 400 `invalid_request` before any owner read | AC1, AC2 |
| R3 | C2.8 | 105 campaigns, the wanted campaign at position 104 | reached on the second page with `limit=100`; every campaign exactly once over all pages | AC1, AC2 |
| R4 | C2.2 | Two campaigns with equal `created_at`, IDs `…01` and `…02`, `limit=1` | page 1 `…01`, page 2 `…02`; none repeated or skipped | AC1, AC2 |
| R5 | C2.3 | Same 105 campaigns, `limit=10` against `limit=100` | union of `limit=10` pages = union of `limit=100` pages; order identical | AC1 |
| R6 | C2.4 | Candidate with 101 observations, one support row each | `returned_members` 100, `total_members` 101, `truncated` true, `body_state` `withheld_truncated`, `judgments` null; observation 101 not read or listed; view shows `inspector.body.truncated` | AC4, AC6 |
| R7 | C2.8 | Candidate with 101 observations, observation 101 `can_display=false`; second case `can_retain=false`; third case `expires_at` = now + 5 s while 1–100 expire in 1 h | each: `truncated` true, no reason or value for observation 101, `display_valid_until` = `checked_at + 30 s` [S10-G2]; first and third case `body_state` `withheld_truncated`; second case the existing purge runs, `body_state` `purged`, stored body null [S10-M3] | AC6, AC7 |
| R8 | C2.2 | Member expiry 10 s ahead, `display_max_age_seconds = 30` | `display_valid_until` = `checked_at + 10 s` | AC5 |
| R9 | C2.2 | Member expiries 40 s and 50 s ahead, max age 30 s | `display_valid_until` = `checked_at + 30 s` | AC5 |
| R10 | C2.5 | Interpretation member present, knowledge validity port returns an empty frontier | `content_state: "withheld"`, `data` = `{selection: {kind, candidate_id}, reason: "unavailable"}`; view `unavailable` | AC5, AC7 |
| R11 | C3.5 | `GET /api/v1/campaigns?limit=5&limit=6` | 400 `invalid_request` | AC1 |
| R12 | C3.5 | `GET /api/v1/campaigns?sort=created_at` | 400 `invalid_request` | AC1 |
| R13 | C3.3 | `limit=` followed by 5,000 digits; `limit=-1`; `limit=1e2`; `limit=٣` (Arabic-Indic digit) | each 400 `invalid_request`; no exception | AC1 |
| R14 | C3.5 | `cursor=` empty; `cursor=%%%`; cursor of a valid shape with a non-UUID id; cursor with time `9999-12-31T23:59:59-05:00`; cursor with time `0001-01-01T00:00:00+05:00` | each 400 `invalid_request`; no exception | AC1 |
| R15 | C3.6 | `cursor=` of 9,000 bytes (target over 8,192) | 400 `invalid_request` (existing target bound) | AC1 |
| R16 | C3.4 | `GET /api/v1/campaigns/..%2F..%2Fbootstrap`; `GET /api/v1/evidence/candidates/ABCDEF…` (upper-case UUID) | 400 `invalid_request` | AC3, AC4 |
| R17 | C3.5 | `GET /api/v1/evidence/candidates/<uuid>?synthetic=1`; `?synthetic=true&synthetic=false`; `?purpose=process` | 400 `invalid_request` | AC4 |
| R18 | C3.7 | SQL on real PostgreSQL sets M1 `policy.expires_at` to `"9999-12-31T23:59:59-05:00"`, then `"0001-01-01T00:00:00+05:00"`, then the number `10**400`, then `1e400`, then `true` | 200 governed; M1 `availability: "unavailable"`, `reason: "source_policy_unreadable"`; no M1 values; `availability` `partial`; candidate body not purged; nothing raises | AC4, AC5, AC7 |
| R19 | C3.7 | SQL sets M1 `policy.can_display` to the string `"true"`, then deletes key `can_display` | as R18 | AC4, AC5 |
| R20 | C3.7 | SQL sets M1 `policy` to a JSON array nested 10,000 deep (control: 5,000 deep) | as R18 for both depths | AC5 |
| R21 | C3.7 | SQL sets C1 `body.judgments` to the string `"x"`; sets one judgment `state` to a 5,000-digit integer (control: 4,300 digits); sets `support_ids` to `10**400`; sets `body` to `"x"`, `[]`, `{}`; sets `body.unknowns` to a 5,000-digit integer | each: 200 governed; `body_state` `unreadable`; `judgments` and `unknowns` null; `members`, `observed` and `availability` as with a readable body; nothing raises [S10-G15] | AC4 |
| R22 | C3.9 | Selection ID of a comparison (not a candidate), and of a shortlist | 404 `not_found` | AC4 |
| R23 | C3.2 | Not applicable as argv; HTTP equivalent: `?lim=5`, `?limi=5` | 400 `invalid_request` (no prefix matching) | AC1 |
| R24 | C4.1 | S10 routes, command and envelopes | `docs/local-review.md` "Implemented routes and ownership" lists the three GET routes and `POST /api/v1/preferences/locale` with the AC14 statements | AC14 |
| R25 | C4.1 | New owner ports and facade | each file of AC14 contains its AC14 statement; `docs/architecture.md` names `ReviewWorkspace` | AC14 |
| R26 | C4.2 | Limits and code lists repeated in docs | docs show `limit` 1–100 default 25 plain digits, 100 observations per inspector read, the eight inspector view states, the six body states, the three member reasons, the exclusion code, the three unreadable codes, the excerpt bounds 500/2,000 with `truncated_fields` and the 1 MiB known limit exactly as AC1/AC4/AC6/AC9 and Definitions | AC14 |
| R27 | C4.4 | `git grep -n -E "S10 supplies governed inspection\|truthful empty context\|only production versioned route\|do not yet expose every required expiry\|S04 adds no preference storage\|S04 installs no production API command\|No S04 production route supplies governed" -- docs src` | each hit is rewritten to the installed S10 behaviour, or kept with the reason in the report | AC14 |
| R28 | C4.3 | Frozen-dataset and current-KB comparisons (two modes) | each touched docs sentence about inspector metadata names the mode it applies to, or states that it applies to both | AC5, AC14 |
| R29 | C5.1 | M1 derivation superseded (`current` false), M2 available | M1 `availability: "review_required"`, `reason: "superseded_review_required"`, no M1 values; `availability` `review_required`; `body_state` `withheld_review_required`; client shows `inspector.state.review_required` | AC4, AC9 |
| R30 | C5.2 | A member reason `future_code` and a body state `future_state` injected into a test envelope | the client shows `inspector.state.unavailable` text; the member stays listed with its IDs | AC9 |
| R31 | C5.1 | Each view state, body state and code of AC9 | each has EN and KO keys found by `check_client.mjs` from the actual finite map; deleting `inspector.state.loading` from KO fails the check | AC9, AC12 |
| R32 | C5.4 | Ingestion reasons forwarded by campaigns | `source_policy_denied`, `superseded_review_required` and `source_policy_unreadable` from ingestion validity arrive unchanged in `members[].reason`; `synthetic_evidence_excluded` arrives as `exclusion` | AC7, AC9 |
| R33 | C6.1 | Existing `list_campaigns(actor)` callers (8 test call sites; the app home call is removed with `views.home`) | result unchanged (same list, same order, same `KeyError` on a tampered brief) | AC2 |
| R34 | C6.1 | Existing `read_campaign`, `read_comparison`, `read_shortlist`, `IngestedEvidence.read`, `EvidenceSetReader.statuses` and `KnowledgeQueries.statuses` callers | results unchanged | AC2, AC5 |
| R35 | C6.2 | `ReviewApp` construction and server start with S10 installed | no database write at start; the locale table is created only by the documented migrate step; reads perform only the existing lifecycle reconciliation of nominated observations | AC4, AC5 |
| R36 | C6.2 | `GET /api/v1/campaigns`, `GET /api/v1/campaigns/{id}` and `GET /api/v1/bootstrap` | no row inserted or updated in any table (row counts and `xmin` before = after) | AC1, AC3, AC10 |
| R37 | C6.1 | Legacy `GET /campaigns/{id}`, `/comparisons/{id}`, `/shortlists/{id}`, `/campaigns/new` and all form POSTs | unchanged status and body markers | AC13 |
| R38 | C6.3 | `POST /api/v1/preferences/locale` with missing CSRF; with `Origin: https://evil.test`; with body key `actor_id` | 403 `csrf_required`; 403; 400 `invalid_request`; each: preference rows unchanged, no handler call | AC11 |
| R39 | — | Display withdrawal of M1 with the inspector open, then a timer revalidation | DOM loses M1 caption, M1 dates, M1 interpretation and all C1 judgments and unknowns; M2 `published_at` stays; view `partial`; body notice `inspector.body.withheld_member_unavailable` | AC7, AC8 |
| R40 | — | All members withdrawn | `content_state: "withheld"`; `data` keys exactly `selection`, `reason` (`restricted`), `availability` (`unavailable`), `members`; DOM shows `inspector.state.restricted` with member IDs and reasons only | AC7, AC8, AC9 |
| R41 | — | Lease expires with the server unreachable | at `display_valid_until` the DOM is cleared; view `stale`; selection IDs kept | AC8, AC9 |
| R42 | — | Revalidation A starts, M1 is withdrawn, revalidation B completes (partial), then A completes | after A the DOM still has no M1 value | AC8 |
| R43 | — | Locale switch EN→KO with a Korean brief draft `브랜드 Aster는 新作 😀` in the legacy brief form | the draft is unchanged byte for byte; criterion IDs and request ID unchanged; the only request sent is `POST /api/v1/preferences/locale`; no `/api/v1/evidence` request | AC10 |
| R44 | — | Foreign `Host: evil.test` on each S10 route and the command | 403; handler not called | AC11 |
| R45 | — | `GET /api/v1/campaigns?workspace_id=other` and `?actor=x` | 400 `invalid_request` | AC11 |
| R46 | — | Candidate and campaign saved under workspace `other` (owner instance for `local`) | 404 `not_found`; no IDs or counts returned | AC3, AC4 |
| R47 | — | Candidate whose every member is synthetic, `synthetic` absent; then `synthetic=true` | `withheld`, `data` = `{selection: {kind, candidate_id}, reason: "restricted", exclusion: "synthetic_evidence_excluded"}`; then governed | AC7 |
| R48 | — | Retention loss of M2 (`can_retain=false`), then policy restored to retain | first read: M2 `unavailable` `source_policy_denied`, `body_state` `purged`, stored body null; after the restore `body_state` stays `purged` | AC7 |
| R49 | — | Real loopback server, campaigns A and B, server process restarted on the same database | index, both details, the C1 inspector data and the saved locale are identical before and after restart | AC1, AC3, AC10 |
| R50 | C3.9 | Stored reference `javascript:alert(1)` | `source_reference` null; no link rendered | AC4, AC11 |
| R51 | C2.5 | Frozen-dataset comparison; brief `known_accounts` entry with no post in the dataset; inspector read of that candidate; the dataset passes the synthetic and manifest checks [S10-G1, S10-R1-C4] | 200 `source_free`; `members` []; `total_members` 0; `availability` null; `judgments` as stored, each `state: "unknown"`; view `empty` | AC4, AC9 |
| R52 | C2.2 | Current-KB candidate, 60 observations, each with an author row and an interpretation row (120 support rows) [S10-G3] | `total_members` 60, `returned_members` 60, `truncated` false, `body_state` `shown`; each member has one `assertion_ids` entry and one `interpretation_ids` entry | AC4, AC6 |
| R53 | C2.4 | G2 with G3: 101 observations × 2 support rows (202 rows) | `total_members` 101, `returned_members` 100, `truncated` true, `body_state` `withheld_truncated`; no member is split across the cut | AC6 |
| R54 | C3.5 | Metrics-only member: support row with `source_assertion_id` NULL and `interpretation_id` NULL [S10-G4] | member listed with `assertion_ids: []`, `interpretation_ids: []`, `availability: "available"`; no `observed` item for it | AC4 |
| R55 | C2.2 | M1 `expires_at` = database time − 1 s (not revoked), M2 expires in 1 h [S10-G5] | M1 `unavailable` `source_policy_denied`; `availability` `partial`; `display_valid_until` = `checked_at + 30 s` (M1 expiry not counted) | AC4, AC5, AC7 |
| R56 | C2.2 | M1 `expires_at` = database time + 20 ms; M2 expires in 1 h | if `expires_at` ≤ `checked_at`: as R55; otherwise M1 `available` and `display_valid_until` = M1 `expires_at`; the client then clears at that instant (view `stale`) | AC5, AC8 |
| R57 | C5.1 | M1 withdrawn, M2 superseded, candidate with 101 observations [S10-G6] | `availability` `partial`; M1 `source_policy_denied`, M2 `review_required` `superseded_review_required`; `truncated` true; `body_state` `withheld_truncated` | AC4, AC6 |
| R58 | C5.1 | Every returned member withdrawn and `truncated` true (101 observations, 1–100 withdrawn) | `withheld`, `reason` `restricted`, `availability` `unavailable`, 100 `members` entries | AC4, AC7 |
| R59 | C5.1 | G5 with G6: M1 expired (database time − 1 s), M2 superseded, no other member | `availability` `partial`; M1 `source_policy_denied`; M2 `review_required`; `display_valid_until` = min(`checked_at + 30 s`, M2 `expires_at`) | AC4, AC5 |
| R60 | C5.4 | SQL sets M1's `knowledge_assertions.support_state` to `withdrawn`; source policy unchanged [S10-G7] | M1 `unavailable`, `superseded_review_required`; M1 values absent; `availability` `partial`; `body_state` `withheld_member_unavailable` | AC4 |
| R61 | C5.1 | Candidate with M1 synthetic and M2 non-synthetic, `synthetic` absent [S10-G8] | `withheld`, `data` = `{selection: {kind, candidate_id}, reason: "restricted", exclusion: "synthetic_evidence_excluded"}`; no `members` key | AC7 |
| R62 | C5.2 | R10 input (invalid metadata) and R40 input (all withdrawn), both opened in the client [S10-G9] | R10: `data.reason` `unavailable`, view `unavailable`; R40: `data.reason` `restricted`, view `restricted`; the two texts differ | AC7, AC9 |
| R63 | — | Open the inspector for `candidate:<uuid>` and read the DOM before the first response; then a bfcache restore (`pageshow`); then `setKey` to another candidate; then a 503 revalidation while the lease is valid [S10-G10] | `inspector.state.loading`; then `inspector.state.unavailable` with no governed value (invalidated); then `inspector.state.unavailable` until the new response (navigation); then the shown values and view state are kept | AC9 |
| R64 | C5.2 | G9 with G10: open the inspector; first response is withheld with `reason: "unavailable"`; second case `reason: "restricted"` | `loading` → `unavailable` (not `restricted`); second case `loading` → `restricted` | AC9 |
| R65 | — | Candidate `origin: "retrieved"` whose `account_key` is an observed `author_account` value, every member withdrawn [S10-G11] | withheld `selection` has exactly `kind` and `candidate_id`; the account value appears nowhere in the response or the DOM | AC7 |
| R66 | — | Comparison with `criteria_interpretation_id` set; inspector read of its candidate [S10-G12] | `human.criteria` equals the human brief's criteria (IDs, labels, values); `derived.criteria_profile` = `{interpretation_id, criteria}` with the generated criteria | AC4 |
| R67 | C3.6 | (a) inspector: 100 members with 15,000-character captions; (b) detail: 3 brief revisions with 400 KB objectives; (c) index: `limit=100` with 100 objectives of 12 KB [S10-G13] | (a) each caption cut to 2,000 characters, each observed item `truncated_fields: ["value"]`, 100 members kept; (b) each objective cut to 2,000 characters with `truncated_fields: ["objective"]` on its `document`; (c) each objective cut to 500 characters with `truncated_fields: ["objective"]` on its item, 100 items kept; a response still over 1 MiB after the cut gives 500 `response_too_large` [S10-M1] | AC1, AC3, AC4 |
| R68 | C6.2 | Campaign with a ranking assessment on a synthetic comparison; second case: one support observation `can_retain=false`; `GET /api/v1/campaigns/{id}` [S10-G14] | 200 `source_free`; no row inserted or updated (stored body still present) | AC2, AC3 |
| R69 | C3.7 | SQL deletes `objective` from campaign B's current `campaign_briefs.document`; second case sets `document.criteria` to `"x"` [S10-G15] | index 200: B item = `{campaign_id, unreadable: "campaign_brief_unreadable"}`, A unchanged; detail of B 200 with that brief as `{id, version, unreadable}`; inspector `human` unreadable for a candidate of that brief; client shows `campaigns.unreadable` | AC1, AC3, AC4 |
| R70 | C3.7 | SQL sets C1 `comparison_candidates.account_key` to `10**400`; second case to a JSON array nested 10,000 deep | 200 governed; `selection` = `{kind, candidate_id, comparison_id, campaign_id, unreadable: "candidate_identity_unreadable"}`; rest unchanged | AC4 |
| R71 | C3.7 | SQL sets M1 `policy` to JSON `null`; deletes `context_id`; sets `revoked` to `"false"`; sets `can_retain` to `"true"` [S10-G16] | each: M1 `unavailable` `source_policy_unreadable`; stored body not purged (`body_state` `withheld_member_unavailable`); no exception, the caller transaction stays usable (the same read returns M2) | AC4, AC5, AC7 |
| R72 | C3.3 | `limit=+5`, `limit=05`, `limit=1_0`, `limit=%205`, `limit=5%20`, `limit=` (empty) [S10-G17] | each 400 `invalid_request` | AC1 |
| R73 | C3.9 | Stored reference `https://user:pw@example.com/p`; `//evil.test/p`; `https:evil`; a JSON number [S10-G18] | `source_reference` null | AC4 |
| R74 | C3.9 | Stored reference `HTTPS://EXAMPLE.COM/p`; `http://127.0.0.1:<server port>/campaigns/new`; `https://example.com/a b"onclick=` | `source_reference` equals the stored string; link rendered with `rel="noopener noreferrer"`; no `onclick` attribute; nothing fetched | AC4, AC11 |
| R75 | — | Index with brief objective `"><script>1</script>` and target market `<img src=x onerror=alert(1)>` [S10-G19] | text appears literally; zero `script` and `img` elements and no `onerror` attribute are created | AC8, AC11 |
| R76 | — | Detail of a campaign whose objective is `"><script>1</script>` and criterion label `<img src=x onerror=alert(1)>` | as R75 | AC8, AC11 |
| R77 | — | Inspector with caption value `<img src=x onerror=alert(1)>` and locator `" autofocus onfocus="x` | text appears literally; no `img` element; no `autofocus` or `onfocus` attribute | AC8, AC11 |
| R78 | C5.2 | Command locale `fr`, `KO`, `ko-KR`, `""`, `1` [S10-G20] | each 400 `invalid_request`; preference rows unchanged | AC10, AC11 |
| R79 | C5.2 | Stored `ko`; open `/?locale=en`, then `/`; then open `/?locale=fr` | EN page, row unchanged; next page KO; `?locale=fr` bootstrap 400 `invalid_request` | AC10 |
| R80 | C3.7 | SQL sets the stored locale to `fr`; then to NULL | bootstrap `locale` `en`, `locale_preference` `{locale: null, version: 1}`; no exception | AC10 |
| R81 | C6.3 | Page open across a server restart (new CSRF token), marketer clicks 한국어; second case database stopped [S10-G21] | page switches to KO at once; `locale.unsaved` shown; drafts, IDs and request IDs kept; stored row unchanged | AC10 |
| R82 | C6.3 | Same `request_id` sent twice with `ko`; then the same `request_id` with `en` | second response `receipt.status` `duplicate` with the first version; third gives 409 `conflict`; one row added in total | AC11 |
| R83 | C6.3 | Two commands with new `request_id` values and the same `expected_head` | first `saved`; second 409 `conflict`; rows unchanged by the second | AC11 |
| R84 | — | Server restarted with `--actor other` after `local-marketer` saved `ko` | `other` bootstrap `locale` `en`; `local-marketer` row unchanged | AC10 |
| R85 | C6.1 | Workspace with dataset `jp-kbeauty` (120 posts, 14 accounts); open `/` before and after S10 [S10-G22] | after: the parity list of AC13 is shown; the text `jp-kbeauty` and "Loaded evidence" are absent | AC13 |
| R86 | C6.1 | Dataset count 0 and catalog count 1; then 1 and 0; then 0 and 0; then 1 and 1 [S10-Q8b] | guidance shown; shown; shown; absent | AC9, AC13 |
| R87 | — | Detail of campaign A; activate candidate C1 in its comparison list [S10-G23] | URL becomes `/?campaign=<A>&candidate=<C1>`; the inspector reads `/api/v1/evidence/candidates/<C1>` | AC3, AC8 |
| R88 | — | Select A and C1, restart the server, reload; open the same URL in a new tab; select campaign B, then Back [S10-G24] | reload and new tab show A and C1; Back shows A and C1 again (B detail closed) | AC8 |
| R89 | — | `/?campaign=not-a-uuid`; `/?campaign=<unknown uuid>`; `/?candidate=<unknown uuid>` | `campaigns.notFound` with no API request; `campaigns.notFound` after a 404; `inspector.notFound` after a 404 | AC8, AC9 |
| R90 | C2.4 | Well-formed cursor older than every campaign [S10-G25] | 200, `campaigns` [], `next_cursor` null; client shows `campaigns.noMore`, not `campaigns.empty` | AC1, AC9 |
| R91 | C2.2 | Campaign C saved between page 1 and page 2 (`limit=1`, A and B existing) | page 2 = [B]; C on no later page; no item repeated | AC1 |
| R92 | — | Test router whose process clock is 2 s behind PostgreSQL `now()`; inspector read of C1 [S10-G26] | `content_state: "governed"`; `checked_at` equals the owner transaction time; not withheld | AC5 |
| R93 | C4.3 | Frozen-dataset candidate with M1 withdrawn [S10-G27] | governed, `availability` `partial`, M1 `source_policy_denied`; `frontier` keys `campaigns` and `ingestion` | AC4, AC5 |
| R94 | C4.3 | Frozen-dataset candidate of a synthetic dataset, `synthetic` absent | withheld `reason` `restricted`, `exclusion` `synthetic_evidence_excluded` | AC7 |
| R95 | C4.3 | Frozen dataset whose member count differs from its manifest | withheld, `data` = `{selection: {kind, candidate_id}, reason: "unavailable"}` | AC7 |
| R96 | C5.1 | Each unreadable code and the exclusion code emitted by its owner | the client shows its own catalog text; an unknown code shows `inspector.state.unavailable` | AC9 |
| R97 | — | AC5 must-change events, one at a time on M1: `can_process`, `can_display`, `can_retain`, `revoked`, `expires_at`, retention purge, derivation `active`, interpretation support state, body purge | the `frontier` value of the owner that holds the state differs from the value before the event | AC5 |
| R98 | — | AC5 must-not-change events: repeated read; restart; policy change of an observation outside C1; new campaign, brief revision, comparison and shortlist; locale save; new observation of the same account; 5 s of time | `frontier` equal to the value before the event | AC5 |
| R99 | — | Member with `expires_at` absent and `captured_at` two years old; no other member | `display_valid_until` = `checked_at + 30 s` | AC5 |
| R100 | — | `GET /api/v1/campaigns/{A}` with actor kind `human`; with a trusted automation actor; campaign B without comparison | `allowed_actions` `["revise_brief", "open_planning", "inspect_comparison"]`; `["open_planning", "inspect_comparison"]`; B: `["revise_brief", "open_planning"]` | AC3 |
| R101 | C2.7 | Index objective of 499, 500 and 501 characters; detail and inspector values of 1,999, 2,000 and 2,001 characters (CJK and emoji text, counted in code points) [S10-M1] | 499/500 and 1,999/2,000: unchanged, no `truncated_fields`; 501: first 500 characters and `truncated_fields: ["objective"]`; 2,001: first 2,000 characters and the cut key in `truncated_fields`; no code point is split | AC1, AC3, AC4 |
| R102 | C3.6 | Detail of a brief whose objective and one criterion label are each 3,000 characters | `document.objective` cut to 2,000 with `document.truncated_fields: ["objective"]`; that criterion cut to 2,000 with its own `truncated_fields: ["label"]`; other criteria have no `truncated_fields`; IDs, codes and dates never cut | AC3 |
| R103 | C3.6 | Detail of a campaign with 1,000 brief revisions of 2,000-character values each (over 1 MiB after the cut) | 500 `response_too_large`, retry kind `configuration-required` (documented known limit) | AC3, AC14 |
| R104 | C6.1 | Index read with 105 campaigns [S10-M2] | `data` keys exactly `campaigns`, `next_cursor`, `inputs`; no total; client shows no campaign count | AC1, AC13 |
| R105 | C5.1 | Candidate with 101 observations, observation 101 synthetic, `synthetic` absent [S10-M3] | `withheld`, `data` = `{selection: {kind, candidate_id}, reason: "restricted", exclusion: "synthetic_evidence_excluded"}`; no value of observation 101 read | AC6, AC7 |
| R106 | C6.2 | Candidate with 101 observations, observation 101 `can_retain=false`, then the policy restored [S10-M3] | first read: `body_state` `purged`, stored body null, observation 101 not listed and no value read; after the restore `body_state` stays `purged` | AC6, AC7 |
| R107 | — | Patched owner port (campaigns, ingestion current-KB, ingestion frozen-dataset, knowledge) returns `checked_at` missing, naive or a string; `frontier` empty or missing; `expiries` missing, or with an expiry before or at `checked_at`, naive or a string [S10-GATE-P1] | each: `withheld`, `data` = `{selection: {kind, candidate_id}, reason: "unavailable"}` | AC5 |
| R108 | — | Knowledge owner returns `checked_at` 10 s earlier than the other owners; campaigns owner returns an expiry 12 s ahead while a member expires in 20 s [S10-GATE-P1b] | envelope `checked_at` = the earlier time, `display_valid_until` = it + 30 s; second case `display_valid_until` = the 12 s expiry | AC5 |
| R109 | — | Stored field assertion with `state` `not_returned` (second cases `unavailable`, `removed`) and a null value, on a returned available member [S10-GATE-C1] | the observed item has exactly that `state` and `value` null | AC4 |
| R110 | C3.7 | Stored locale `fr`, `''`, `EN`, `ko-KR` or NULL on version 1; then a save with `expected_head` 1; then a save with `expected_head` 0; no row at all; the preference read fails [S10-GATE-C2, S10-GATE-C3] | `{locale: null, version: 1}`; receipt `saved` version 2 and `{locale: "ko", version: 2}`; 400 `invalid_request`; `{locale: null, version: null}`; `locale_preference` null | AC10, AC11 |
| R111 | — | Fixture frozen candidate whose first member has a stored observed `published_at` assertion `2025-09-12T04:07:52+00:00`; current-knowledge candidate whose observation gains an observed `published_at` assertion; control: a member without such an assertion; control: the member at `can_display=false` [S10-R1-C1] | each `observed` item of that member has `published_at` equal to the stored value of its own subject (the fixture support cites the dated subject in both modes); control: null; control: no item of that member | AC4, AC7 |
| R112 | C6.2 | Candidate with 2 observations; observation 1 `revoked=true` (second case `expires_at` = now − 1 s); read, restore the policy, read again [S10-R1-C2] | first read: governed, `availability: "partial"`, member 1 `source_policy_denied`, `body_state: "purged"`, stored body null; after the restore `body_state` stays `purged` and the stored body stays null | AC7 |
| R113 | C2.1 | Candidate with 2 members; member 1 `can_retain=false` with `expires_at` = now + 10 s; second case: a fixture candidate with 2 members whose member 1 interpretation is `support_state='withdrawn'` and whose observation expires at now + 10 s; control R8 [S10-R1-C3] | each: member 1 `unavailable` (`source_policy_denied`; `superseded_review_required`), `display_valid_until` = `checked_at + 30 s`; control: an available member expiring in 10 s gives `checked_at + 10 s` | AC5 |
| R114 | C6.1 | Zero-member frozen candidate; then `evidence_sets.synthetic=TRUE`; second case manifest `expected_posts` 1000; control: no dataset defect [S10-R1-C4] | synthetic: withheld `{selection: {kind, candidate_id}, reason: "restricted", exclusion: "synthetic_evidence_excluded"}`; mismatch: withheld `{selection: {kind, candidate_id}, reason: "unavailable"}`; no `account_key` or `origin`; control: `source_free`, `empty` | AC4, AC7 |
| R115 | C3.6 | Detail: stored `document.platforms` = `["가😀" × 1500]`; second case one 1,100,000-character entry; inspector: one stored judgment `reason` of 3,000 characters with state `not_satisfied_on_evidence` [S10-R1-C5] | platforms entry cut to 2,000 code points and `"platforms"` in `document.truncated_fields`; second case 200; the judgment and its `conflicts` entry have `reason` of 2,000 characters and `truncated_fields: ["reason"]`; member `reason` codes and `assertion_ids` unchanged | AC3, AC4 |
| R116 | C3.1, C3.7 | SQL on real PostgreSQL sets, at depth 1,200 and 3,000: a `campaign_briefs.document` key, `executable_profile`, and `comparison_candidates.body` `judgments[0].reason`; control depth 10,000 [S10-R1-C6] | 200 each; document and profile: the detail brief is `{id, version, unreadable: "campaign_brief_unreadable"}`, the document tamper also gives `human` unreadable; body: `body_state: "unreadable"`; the index and the other campaigns are unchanged; control: the same results; stored values deeper than 32 levels are unreadable | AC3, AC4 |
| R117 | C3.7 | Patched campaigns or knowledge owner returns `checked_at` `9999-12-31T23:59:59-05:00`; an expiry `0001-01-01T00:00:00+05:00`; `checked_at` `9999-12-31T23:58:00+00:00` (plus 300 s overflows) [S10-R1-C7] | each: 200 `withheld`, `data` = `{selection: {kind, candidate_id}, reason: "unavailable"}`; no `OverflowError` | AC5 |
| R118 | C3.5 | Current brief `criteria` set to `"x"`; second case one criterion's `required` set to `"yes"` [S10-R1-C8] | index item exactly `{campaign_id, unreadable: "campaign_brief_unreadable"}`; the other items unchanged; unpaged `list_campaigns` unchanged (AC2) | AC1 |
| R119 | C5.2 | `governedState({total_members: 2, availability: X})` for X `future_code`, `unavailable`, null and missing; mounted inspector with a governed envelope of availability `future_code` [S10-R1-C9] | `unavailable` each; the DOM shows the EN text of `inspector.state.unavailable`, the member IDs stay listed and no observed or derived value is rendered; `available`, `partial`, `review_required` unchanged; zero members `empty` | AC8 |
| R120 | C4.1 | Mounted detail of campaign A [S10-R1-C10] | an `a` element with `href="/campaigns/A"` and the text of the new key `campaigns.openPage` (EN and KO); `docs/user-guide.md` and `docs/local-review.md` (Marketer workflow) describe that path from `/`; legacy pages unchanged | AC3, AC13 |
| R121 | C4.4 | `git grep -n "S10 workspace/inspector" -- docs` and the S04 port sentence of `docs/local-review.md` [S10-R1-C11] | no hit (the S10 row of the "Later consumer" table is removed); the port sentence names the S10 inspector as the installed governed consumer and states the installed locale preference, continuity and retired `GET /` legacy home; the S12–S29 rows stay | AC14 |
| R122 | C6.1 | `GET /` through the loopback app; control `GET /campaigns/new` [S10-R1-C12] | the elements marked `campaigns.eyebrow`, `campaigns.title`, `campaigns.create` and the `data-workspace-index` and `data-workspace-detail` mounts have no `lang="en"` ancestor below `<html>` (whose `lang` the shell sets to the active locale); no `shell.legacyNote`; control: `class="legacy-content" lang="en"` and the notice stay | AC8, AC13 |
| R123 | C3.9 | `source_link` of `http://:80/p`, `https://:443`, `http://user@:80/p`, `http://@example.com/p`; controls `http://127.0.0.1:8765/campaigns/new`, `HTTPS://EXAMPLE.COM/p` [S10-R1-C13] | `None` for each of the first four; the controls return the reference unchanged | AC4 |
| R124 | C2.1 | Current-knowledge observation with an account (`handle`) and posts `post-a` and `post-b`, each with `author_account`, `caption` and an observed `published_at` (`2025-01-01T00:00:00+00:00`, `2026-06-06T00:00:00+00:00`); published, prepared and inspected [S10-R2-C1] | post-a items `2025-01-01T00:00:00+00:00`; post-b items `2026-06-06T00:00:00+00:00`; account items null | AC4 |
| R125 | C2.1 | As R124, post-b `published_at` `not_returned` with value null [S10-R2-C1] | post-a items `2025-01-01T00:00:00+00:00`; post-b items null (post-a's date is not borrowed); account items null | AC4 |
| R126 | C3.7 | As R124, post-b stored `published_at` value set with SQL to `12345`, a list, an object, and a 5,000-digit integer [S10-R2-Q1] | 200; post-b items null; post-a items `2025-01-01T00:00:00+00:00`; nothing raises at the driver decode | AC4 |
| R127 | C3.5 | `subject_published_at` with no assertion; one observed value; two equal values; two different values; only `not_returned`/`unavailable`; another subject's date; a value 12345, a list, an object, null or `true`; one text and one number [S10-R2-C1, S10-R2-Q1] | None; the value; the value; None; None; None; None each; None | AC4 |
| R128 | C6.1 | `IngestedEvidence.read` without `published_at` (every existing caller) [S10-R2-C1] | no `published_at` key on the member or on any assertion entry; output unchanged | AC4 |

C1 not applicable: S10 matches, splits and normalizes no human text. (Text preservation is row R43.)
C7 not applicable: S10 starts no external program, and no wrapper starts it.

## Interfaces touched

- **Modules:**
  - `smi_review`: new `workspace.py` (`ReviewWorkspace`), new locale preference owner with its migration, route registrations in `api/`, router request time from the owner transaction, bootstrap `locale_preference`, and `app.py` composition (legacy home branch removed);
  - `smi_review/static/client`: new screen modules, URL query handling, catalog namespaces `campaigns.*`, `inspector.*`, `locale.*`, the finite code map, the shell evidence-region mount, and the withheld `reason` passed to the view;
  - `smi_campaigns.CampaignStore`: `list_campaigns` paging, `read_campaign_overview`, `read_candidate_evidence`;
  - `smi_ingestion.support.IngestedEvidence.validity` and `smi_ingestion.evidence_sets.EvidenceSetReader.validity`;
  - `smi_knowledge.KnowledgeQueries.validity`.
- **/api/v1:**
  - `GET /campaigns`;
  - `GET /campaigns/{campaign_id}`;
  - `GET /evidence/candidates/{candidate_id}`;
  - `POST /preferences/locale`;
  - `GET /bootstrap`: added `locale_preference` and stored-locale precedence.
- **Tables:** one new table `review_locale_preferences(workspace_id, actor_id, version, locale, request_id, recorded_at)`, primary key `(workspace_id, actor_id, version)`, unique `(workspace_id, actor_id, request_id)`; append-only. No other DDL.
- **Code lists:** inspector view states (8), body states (6), member reasons (3), the exclusion code (1), unreadable codes (3), withheld reasons (2). There are no new API error codes or retry kinds.
- **Docs:** the files of AC14.
- **Tests:**
  - new `tests/test_workspace_inspector.py`, `tests/test_locale_preference.py` and new `tests/client/*.test.mjs`;
  - edits to existing tests listed under Risk flags.

## Out of scope

- Brief start/revise, interpretation, comparison, recommendation, curation and regeneration commands (S12).
- Hosted authentication.
- Fetching or embedding source URLs.
- Graph, monitoring, conversation and task screens.
- Browser automation.
- Translating source text.
- Retiring legacy campaign routes other than the home page.
- Agent tools (they reuse these envelopes later).

## Risk flags

| Flag | Value |
|---|---|
| Migration/DDL | Yes: one append-only table `review_locale_preferences`, created by the documented migrate step |
| Auth/secrets/credentials/live provider | None; no credential or live provider; the existing loopback/CSRF boundary is reused |
| Public /api/v1 change | Yes: three GET routes, one POST command, one added bootstrap field |
| tools/check.py / CI / agent config / protected file | Yes: the protected-change list below |
| Expected product diff size | About 2,000–2,800 lines including tests (about 800 product Python, 600 client modules and catalogs, 1,000–1,200 tests, 200 docs) |

**Protected-change list (PROTECTED_CHANGE; exact paths; the owner approves at sign-off):**

- `src/smi_review/AGENTS.md`
- `src/smi_review/api/AGENTS.md`
- `src/smi_review/static/client/AGENTS.md`
- `src/smi_campaigns/AGENTS.md`
- `src/smi_ingestion/support/AGENTS.md`
- `src/smi_ingestion/evidence_sets/AGENTS.md`
- `src/smi_knowledge/AGENTS.md`
- `tools/check_client.mjs`, only if its finite-map discovery cannot find the new code map as installed

**Existing-test edit list (TEST_CHANGE/ASSERTION_CHANGE; paths and lines known so far; exact lines at sign-off):**

- `tests/test_review.py:169-170` — `GET /` home marker "Create a brief" moves to the new index.
- `tests/test_review.py:393-394` — `GET /` markers "Load your evidence first" and "No campaigns yet" move to the new index.
- `tests/client/http-integration.mjs` — lines not yet known; only if the shell evidence-region text it asserts changes.
- `tests/test_client_foundation.py:87` — test name only ("production has no command"), if the guard counts the name; the assertions stay true.
