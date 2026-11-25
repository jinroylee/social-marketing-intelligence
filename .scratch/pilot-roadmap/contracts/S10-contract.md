# S10 contract

Lane: full — public /api/v1 routes, protected AGENTS.md files, possible preference DDL.

Status: plan-gate draft. Open questions are in `.scratch/pilot-roadmap/implementor/S10-plan-notes.md` (S10-Q1 to S10-Q9). Rows that depend on a question name it in brackets. Source spec: `implementation-roadmap/specs/10-workspace-and-evidence.md`, cited below as "S10 §<section>". Shared contract: `implementation-roadmap/architecture-target.md#shared-contract` ("AT §Shared contract"). Client foundation rules: `docs/local-review.md` D1–D4 ("LR D<n>").

## Objective

A marketer opens all saved campaigns and inspects exact permitted evidence through one shared inspector, in EN or KO. S10 delivers the campaign index and detail reads and the shared governed inspector (observed/derived/human bases, independent dates, conflicts, full-input membership, truncation and current availability), with the EN/KO keys for these screens. Shell, navigation, theme, i18n mechanism and adapter framework come from S04. There is no hosted authentication and no arbitrary source embedding. (S10 §User outcome; §Scope and non-goals.)

## Definitions used by this contract

- **Workspace facade**: the new `smi_review` class `ReviewWorkspace`, built by `ReviewApp` from the existing owner instances. It has the public reads `campaigns(context, cursor, limit)`, `campaign(context, campaign_id)` and `evidence(context, selection_id, purpose='display', include_synthetic=False)`. Each returns an `ApiRead`. It holds no SQL.
- **Selection**: one comparison candidate, identified by `comparison_candidates.id` (UUID) [S10-Q1].
- **Support member**: one `comparison_support` row of the selected candidate. Its observation, source assertion and optional interpretation are the candidate's actual inputs.
- **Owner metadata**: the triple `checked_at` (the owner transaction's database time, UTC), `frontier` (an opaque string chosen by that owner) and `expiries` (the known actual-input deadlines). Every owner that contributes data to the inspector supplies it: `campaigns`, `ingestion`, and `knowledge` when an interpretation is a member [S10-Q5].
- **Standard fixture**:
  - Two campaigns, A and B, saved through `CampaignStore.start` by `local-marketer`. A has one current-KB comparison with three candidates. Candidate C1 has two support members: M1 is a caption assertion with an interpretation; M2 is a `published_at` assertion without one. A also has one human shortlist draft. B has no comparison.
  - All sources are offline and non-synthetic. Each policy is `can_process = can_retain = can_display = true` with `expires_at` equal to the trusted clock plus 1 hour.
  - `[review].display_max_age_seconds = 30` and `revalidation_interval_seconds = 15`.

## Acceptance criteria

1. **AC1 — Campaign index read.** `GET /api/v1/campaigns` accepts only the query keys `cursor` and `limit`, each at most once.
   - `limit` is a decimal integer 1–100, default 25.
   - `cursor` is the opaque value from a previous response.
   - The response is an envelope with `kind: "read"`, `content_state: "source_free"`, `frontier: null`, `display_valid_until: null` and `allowed_actions: ["create_campaign"]`.
   - `data` is `{"campaigns": [...], "next_cursor": str | null, "inputs": {"dataset_count": int, "catalog_count": int}}` [S10-Q8].
     - Each campaign item has exactly the keys `campaign_id`, `created_at`, `owner_id`, `brief_version`, `shortlist_version`, `objective`, `brand_id` and `target_market`.
     - The order is `created_at` descending, then `id` ascending, the existing `list_campaigns` order.
     - Following `next_cursor` returns each campaign exactly once. `next_cursor` is null on the last page.
   - Unknown keys, repeated keys, a bad `limit` or an undecodable cursor give HTTP 400 `invalid_request` with retry kind `new-human-request`.
   - After a process restart with the same database, both pages return the same IDs, versions and order. [S10 §Owners; §UI reads; S10-A01.]
2. **AC2 — Campaign owner page port.** `CampaignStore.list_campaigns(actor, *, after=None, limit=None)`:
   - With both arguments omitted, it returns the same list as before S10.
   - With `limit` set (1–100), it returns at most `limit` items strictly after the keyset `after = (created_at, id)` in the AC1 order, using SQL keyset paging.
   - A `limit` outside 1–100 raises `EvidenceError('invalid_campaign_page')`.
   - It first applies the installed workspace check. [S10 §Owners; AT §Shared contract.]
3. **AC3 — Campaign detail read.** `GET /api/v1/campaigns/{campaign_id}`:
   - It accepts no query keys. `campaign_id` must be a canonical lower-case UUID, otherwise 400 `invalid_request`. A missing or foreign-workspace campaign gives 404 `not_found` with retry kind `same-read`.
   - The response has `content_state: "source_free"` and this `data`:
     - `campaign_id`, `owner_id`, `created_at`, `brief_version` and `shortlist_version`;
     - `briefs`: each brief's id, version, `document`, `executable_profile`, `recorded_by` and `recorded_at`;
     - `comparisons`: each comparison's id, brief_id, prepared_at and prepared_by;
     - `shortlists`: each shortlist's id, comparison_id, brief_id, version, status, recorded_by, actor_kind, method_version, source_shortlist_id and recorded_at.
   - `data` contains no candidate body, reason, interpretation output or ranking judgment [S10-Q4].
   - `allowed_actions` is a subset of `["revise_brief", "open_planning", "inspect_comparison"]`, calculated on the server. `inspect_comparison` is present only when at least one comparison exists.
   - After a process restart it returns the same values. [S10 §UI reads; §Invariants; S10-A01.]
4. **AC4 — Inspector read.** `GET /api/v1/evidence/candidates/{candidate_id}` accepts only the query key `synthetic` (`true` or `false`, default `false`).
   - **Governed response.** It has `content_state: "governed"`, a non-empty `frontier` object keyed by owner (`campaigns`, `ingestion`, and `knowledge` when interpretations are members) and `display_valid_until` (AC5).
   - **`data` fields:**
     - `selection`: `{kind: "comparison_candidate", candidate_id, comparison_id, campaign_id, account_key, origin}`.
     - `availability`: `available`, `partial`, `review_required` or `unavailable`.
     - `observed`: one item for each permitted support member. Each item has `observation_id`, `assertion_id`, `field`, `state` (`observed`, `missing`, `removed`, `unknown` or `conflict`, as stored), `value`, `locator`, `source_reference` (a validated HTTP(S) link, or null), `provider` and the dates `published_at`, `captured_at`, `source_as_of`, `ingested_at` and `derived_at`.
     - `derived`: one item for each permitted supported interpretation of the candidate, with `interpretation_id`, `method`, `state`, `supporting_assertion_ids` and `derived_at`, plus the candidate body's criterion judgments exactly as stored (`criterion_id`, `label`, `state` in `satisfied`, `not_satisfied_on_evidence` or `unknown`, `required`, `unknown_handling`, `support_ids`, `review_status`) and its `unknowns` list.
     - `human`: the exact brief criteria of the comparison's brief, as `criterion_id`, `label`, `kind`, `value`, `operator`, `required` and `unknown_handling`, with that brief's `brief_id`, `version`, `recorded_by` and `recorded_at`.
     - `members`: every support member, permitted or not, in `comparison_support.id` order. Each has `observation_id`, `assertion_id`, `interpretation_id`, `availability` (`available`, `unavailable` or `review_required`) and `reason` (null, or a code from AC9).
     - `conflicts`: the `observed` items whose state is `conflict`, and the criterion judgments whose state is `not_satisfied_on_evidence`.
     - `total_members`, `returned_members` and `truncated` (AC6).
   - **Separate dates.** Each date is a separate key. A null date stays null; it is never replaced with another date or the import time.
   - **Errors.** A missing or foreign-workspace candidate gives 404 `not_found`. A bad UUID or query gives 400 `invalid_request`. A synthetic candidate without `synthetic=true` gives a withheld envelope (AC7).
   - **No authority.** The read grants no source, model, task or decision authority. [S10 §Scope; §UI reads; AT §Shared contract.]
5. **AC5 — Owner metadata ports and deadline.**
   - **Ports.** Each contributing owner exposes one public content-free validity read for exact IDs, inside the caller transaction:
     - `IngestedEvidence.validity(references, actor, *, purpose, include_synthetic, connection)` for current-KB comparisons, and the equal `EvidenceSetReader.validity(dataset_id, observation_ids, actor, *, purpose, include_synthetic, connection)` for frozen-dataset comparisons;
     - `KnowledgeStore.validity` / `KnowledgeQueries.validity` for interpretation members;
     - `CampaignStore.read_candidate_evidence(candidate_id, actor, *, purpose, include_synthetic, connection)`, which composes them.
   - **Port contents.** Each port returns `checked_at`, `frontier` and `expiries`. It reads no source value. It reconciles only the nominated observations through the existing lifecycle port.
   - **Expiries.** Ingestion expiries are the policy `expires_at` of every member observation that has one.
   - **Frontier change.** The frontier changes when any member's process/display/retain flag, revocation, `expires_at`, retention purge state, derivation `active` state or interpretation state changes. It does not change otherwise.
   - **Deadline.** The envelope `display_valid_until` is `min(checked_at + display_max_age_seconds, every expiry)`.
   - **Invalid metadata.** A missing, non-UTC-convertible, future `checked_at`, an empty frontier or a deadline at or before `checked_at` gives `content_state: "withheld"` (S04 `envelope`).
   - **No inferred lease.** No validity comes from capture age, a lock, local time alone or foreign-owner SQL. [S10 §Owners; LR D4; api/AGENTS.md.]
6. **AC6 — Membership and truncation.**
   - The inspector returns at most 100 members, the `IngestedEvidence.read` bound, in `comparison_support.id` order.
   - `total_members` is the exact count of support rows. `truncated` is true exactly when `total_members > 100`.
   - The values, interpretations and judgments in `observed`, `derived` and `conflicts` come only from returned members.
   - Unreturned members are counted, never read. [S10 §Scope; S10-Q7.]
7. **AC7 — Withdrawal and restriction.**
   - **One member withdrawn.** When the display policy of one member is withdrawn (`can_display = false` or `revoked`), its `members` entry has `availability: "unavailable"` and `reason: "source_policy_denied"`. Its observed values, link and dates, every interpretation and judgment that depends on it, and the candidate body are absent.
   - **No leakage.** No label, excerpt, count or aggregate derived from the withdrawn member appears in `data`. `availability` is `partial`.
   - **Every member withdrawn**, or the candidate body purged, gives `content_state: "withheld"`. `data` then holds only `selection`, `availability: "unavailable"` and the `members` IDs with their reasons.
   - **Synthetic.** A synthetic candidate without `synthetic=true` gives `content_state: "withheld"` with `data: {"selection": {kind, candidate_id}, "availability": "unavailable", "reason": "synthetic_evidence_excluded"}`.
   - **Retention loss** purges the candidate's copied body through the existing campaign purge on this read. A later restored policy does not bring it back.
   - In the client DOM after any of these responses, no text node or attribute holds a withdrawn value. [S10 §Failure and recovery; S10-A03.]
8. **AC8 — Client screens and freshness.**
   - **Screens.** New bundled modules render the campaign index, the campaign detail and the inspector in the shell's evidence region. `GET /` serves them [S10-Q2].
   - **Freshness.** The inspector opens one `createFreshness` view per selection key `candidate:<uuid>`, and it renders only in its `show` callback. On `withhold` it removes every dependent text node, attribute value and list entry.
   - **Revocation.** After a support member is revoked on the server, the first successful revalidation (timer, focus, navigation or explicit) removes that member's values from the DOM.
   - **Deadline.** At `display_valid_until`, with no successful revalidation, all governed values are cleared.
   - **Old responses.** An older response that completes after a newer withhold restores nothing.
   - **Retained state.** The client keeps no source value in retained state, `localStorage`, `sessionStorage` or IndexedDB. [S10 §UI reads; S10-A05; LR D4.]
9. **AC9 — States and recovery text.**
   - **View states.** The client distinguishes six view states: `empty`, `partial`, `stale`, `restricted`, `unavailable` and `review_required`. Each has its own EN and KO catalog key (`inspector.state.<state>`) and its own recovery text.
     - `empty`: no campaigns, or zero members.
     - `partial`: `availability: "partial"` or `truncated`.
     - `stale`: the lease expired.
     - `restricted`: withheld by policy or synthetic exclusion.
     - `unavailable`: an error envelope or invalid metadata.
     - `review_required`: a superseded derivation.
   - **Member reasons.** The member reason codes are exactly `source_policy_denied`, `superseded_review_required`, `source_policy_unreadable` and `synthetic_evidence_excluded`, read through one finite client map that `tools/check_client.mjs` discovers. An unknown code shows the `error.unavailable` text.
   - **Failed reads.** A failed read keeps the selected `campaign_id`, `candidate_id` and request IDs, and every original human input on the screen. [S10 §Failure and recovery.]
10. **AC10 — Locale.**
    - **Switch.** The EN/KO switch on the index, detail and inspector screens and on the legacy brief forms keeps:
      - every input and textarea value, including CJK and emoji text;
      - the selected `campaign_id` and `candidate_id`;
      - criterion IDs, semantic select values and request IDs.

      It changes only catalog-marked text and `document.documentElement.lang`.
    - **No renewal.** A locale change renews no lease and starts no governed read.
    - **Continuity.** The chosen locale survives full-page navigation between these screens [S10-Q3].
    - **Source text.** Source values keep their original language. [S10-A02; LR D1.]
11. **AC11 — Boundary protection.**
    - Every S10 route rejects:
      - a foreign `Host` with 403 and no handler call;
      - the query keys `actor`, `actor_id`, `workspace`, `workspace_id`, `capabilities` and `correlation_id` with 400 `invalid_request`.
    - Every S10 command [S10-Q3] also rejects:
      - a missing or wrong `X-CSRF-Token` with 403 `csrf_required`;
      - a foreign or null `Origin` with 403;
      - forged identity fields in the JSON body with 400 `invalid_request`.
    - Responses keep `Cache-Control: no-store`, the S04 CSP and `Referrer-Policy: same-origin`. Source links are HTTP(S) only and are never fetched or embedded. All of this is checked through public loopback HTTP. [S10-A04; S10 §Invariants.]
12. **AC12 — Catalog completeness.** `catalogs.mjs` adds the `campaigns.*` and `inspector.*` namespaces with identical EN/KO keys and placeholders. `node tools/check_client.mjs` passes. Removing one KO key from these namespaces makes it fail. [S10-A05; LR D3.]
13. **AC13 — Legacy retirement after parity** [S10-Q2].
    - A parity test proves that the new index shows every value the legacy `views.home` showed: the campaign heads, the empty-campaign state and the missing-inputs guidance.
    - After the parity test passes, the legacy `views.home` body and its route branch are removed, and their tests move to the new screen.
    - The other legacy campaign HTML routes stay unchanged. [S10 §UI reads; S10-A05.]
14. **AC14 — Docs and checklist.**
    - `docs/local-review.md` states the S10 routes, envelopes, ports and states. It removes the S04 sentences that call the inspector empty or say that the owner ports are absent.
    - These AGENTS.md files state the new owner interfaces:
      - `src/smi_review/AGENTS.md`;
      - `src/smi_review/api/AGENTS.md`;
      - `src/smi_review/static/client/AGENTS.md`;
      - `src/smi_campaigns/AGENTS.md`;
      - `src/smi_ingestion/support/AGENTS.md`;
      - `src/smi_ingestion/evidence_sets/AGENTS.md`;
      - `src/smi_knowledge/AGENTS.md`.
    - `docs/architecture.md` reflects the new facade.
    - `docs/client-review-checklist.md` gets an S10 section for S25/S35, which is not a build gate. [S10 §Data migration and documentation; §UI reads.]

## Edge-case table

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
|---|---|---|---|---|
| R1 | C2.1 | `GET /api/v1/campaigns?limit=1` with campaigns A (newer) and B | `campaigns` = [A], `next_cursor` non-null; following it gives [B], `next_cursor` null | AC1 |
| R2 | C2.7 | `limit=0`, `limit=1`, `limit=100`, `limit=101` | 400 `invalid_request`; 1 item; ≤100 items; 400 `invalid_request` before any owner read | AC1, AC2 |
| R3 | C2.8 | 105 campaigns, the wanted campaign at position 104 | reached on the second page with `limit=100`; every campaign exactly once over all pages | AC1, AC2 |
| R4 | C2.2 | Two campaigns with equal `created_at`, IDs `…01` and `…02`, `limit=1` | page 1 `…01`, page 2 `…02`; none repeated or skipped | AC1, AC2 |
| R5 | C2.3 | Same 105 campaigns, `limit=10` against `limit=100` | union of `limit=10` pages = union of `limit=100` pages; order identical | AC1 |
| R6 | C2.4 | Candidate with 101 support members | `returned_members` = 100, `total_members` = 101, `truncated` = true, view state `partial`; member 101 not read | AC4, AC6 |
| R7 | C2.8 | Candidate with 101 members, member 101 withdrawn | `truncated` = true; member 101 counted, not read; no reason shown for it | AC6 |
| R8 | C2.2 | Member expiry 10 s ahead, `display_max_age_seconds = 30` | `display_valid_until` = `checked_at + 10 s` | AC5 |
| R9 | C2.2 | Member expiries 40 s and 50 s ahead, max age 30 s | `display_valid_until` = `checked_at + 30 s` | AC5 |
| R10 | C2.5 | Interpretation member present, knowledge validity port returns no frontier | `content_state: "withheld"`; no derived or observed values | AC5 |
| R11 | C3.5 | `GET /api/v1/campaigns?limit=5&limit=6` | 400 `invalid_request` | AC1 |
| R12 | C3.5 | `GET /api/v1/campaigns?sort=created_at` | 400 `invalid_request` | AC1 |
| R13 | C3.3 | `limit=` followed by 5,000 digits; `limit=-1`; `limit=1e2`; `limit=٣` (Arabic-Indic digit) | each 400 `invalid_request`; no exception | AC1 |
| R14 | C3.5 | `cursor=` empty; `cursor=%%%`; cursor of a valid shape with a non-UUID id; cursor with a non-UTC-convertible time `9999-12-31T23:59:59-05:00` | each 400 `invalid_request` | AC1 |
| R15 | C3.6 | `cursor=` of 9,000 bytes (target over 8,192) | 400 `invalid_request` (existing target bound) | AC1 |
| R16 | C3.4 | `GET /api/v1/campaigns/..%2F..%2Fbootstrap`; `GET /api/v1/evidence/candidates/ABCDEF…` (upper-case UUID) | 400 `invalid_request` | AC3, AC4 |
| R17 | C3.5 | `GET /api/v1/evidence/candidates/<uuid>?synthetic=1`; `?synthetic=true&synthetic=false` | 400 `invalid_request` | AC4 |
| R18 | C3.7 | SQL on real PostgreSQL sets member M1 `policy.expires_at` to `"9999-12-31T23:59:59-05:00"`, then `"0001-01-01T00:00:00+05:00"`, then the number `10**400`, then `true` | public read returns 200; M1 `availability: "unavailable"`, `reason: "source_policy_unreadable"`; no M1 values; nothing raises | AC5, AC7, AC9 |
| R19 | C3.7 | SQL sets M1 `policy.can_display` to the string `"true"`, then deletes key `can_display` | as R18 | AC5, AC7 |
| R20 | C3.7 | SQL sets M1 `policy` to a JSON array nested 10,000 deep (control: 5,000 deep) | as R18 for both depths | AC5 |
| R21 | C3.7 | SQL sets candidate C1 `body.judgments` to the string `"x"`; sets one judgment `state` to a 5,000-digit integer (control: 4,300 digits); sets `support_ids` to `10**400` | 200; `derived` has no judgments for C1; availability `review_required`; nothing raises | AC4 |
| R22 | C3.9 | Selection ID of a comparison (not a candidate), and of a shortlist | 404 `not_found` | AC4 |
| R23 | C3.2 | Not applicable as argv; HTTP equivalent: `?lim=5`, `?limi=5` | 400 `invalid_request` (no prefix matching) | AC1 |
| R24 | C4.1 | S10 routes and envelopes | `docs/local-review.md` "Implemented routes and ownership" lists `GET /api/v1/campaigns`, `GET /api/v1/campaigns/{id}`, `GET /api/v1/evidence/candidates/{id}` and the S10 command [S10-Q3] | AC14 |
| R25 | C4.1 | New owner ports | each AGENTS.md of AC14 names the port it owns and its purpose; `docs/architecture.md` names `ReviewWorkspace` | AC14 |
| R26 | C4.2 | Limits repeated in docs | docs show `limit` 1–100 default 25, 100 members per inspector read, view states and the four member reasons exactly as AC1/AC6/AC9 | AC14 |
| R27 | C4.4 | `git grep -n -E "S10 supplies governed inspection\|truthful empty context\|only production versioned route\|do not yet expose every required expiry\|S04 adds no preference storage" -- docs src` | each hit is rewritten to the installed S10 behaviour, or kept with the reason in the report | AC14 |
| R28 | C4.3 | Frozen-dataset and current-KB comparisons (two modes) | each touched docs sentence about inspector metadata names the mode it applies to, or states that it applies to both | AC5, AC14 |
| R29 | C5.1 | Member reason `superseded_review_required` (emitted by `IngestedEvidence.read`) | the client shows `inspector.reason.superseded_review_required`; the member has no values | AC9 |
| R30 | C5.2 | A member reason `future_code` injected into a test envelope | the client shows `error.unavailable` text; the member stays listed with its IDs | AC9 |
| R31 | C5.1 | Each view state of AC9 | each has EN and KO keys found by `check_client.mjs` from the actual finite map; deleting `inspector.state.stale` from KO fails the check | AC9, AC12 |
| R32 | C5.4 | Ingestion reasons stored or forwarded by campaigns | `source_policy_denied` and `superseded_review_required` from ingestion arrive unchanged in `members[].reason` | AC7, AC9 |
| R33 | C6.1 | Existing `list_campaigns(actor)` callers (app home, 8 test call sites) | result unchanged (same list, same order) | AC2 |
| R34 | C6.1 | Existing `read_comparison`, `read_shortlist`, `IngestedEvidence.read` and `EvidenceSetReader.statuses` callers | results unchanged | AC5 |
| R35 | C6.2 | `ReviewApp` construction and server start with S10 installed | no database write and no table creation at start; reads perform only the existing lifecycle reconciliation of nominated observations | AC4, AC5 |
| R36 | C6.2 | `GET /api/v1/campaigns` and `GET /api/v1/campaigns/{id}` | no row inserted or updated in any table (row counts before = after) | AC1, AC3 |
| R37 | C6.1 | Legacy `GET /campaigns/{id}`, `/comparisons/{id}`, `/shortlists/{id}` and all form POSTs | unchanged status and body markers [S10-Q2] | AC13 |
| R38 | C6.3 | Rejected S10 command (missing CSRF) [S10-Q3] | 403 `csrf_required`; preference row unchanged | AC11 |
| R39 | — | Display withdrawal of M1 with the inspector open, then a timer revalidation | DOM loses M1 caption, M1 date and the C1 judgment that cites M1; M2 stays; view state `partial` | AC7, AC8 |
| R40 | — | All members withdrawn | `content_state: "withheld"`; DOM shows `inspector.state.restricted` only, with member IDs | AC7, AC8, AC9 |
| R41 | — | Lease expires with the server unreachable | at `display_valid_until` the DOM is cleared; view state `stale`; selection IDs kept | AC8, AC9 |
| R42 | — | Revalidation A starts, M1 is withdrawn, revalidation B completes (withheld), then A completes | after A the DOM still has no M1 value | AC8 |
| R43 | — | Locale switch EN→KO with a Korean brief draft `브랜드 Aster는 新作 😀` in the legacy brief form | the draft is unchanged byte for byte; criterion IDs and request ID unchanged; no `/api/v1/evidence` request is sent | AC10 |
| R44 | — | Foreign `Host: evil.test` on each S10 route | 403; handler not called | AC11 |
| R45 | — | `GET /api/v1/campaigns?workspace_id=other` and `?actor=x` | 400 `invalid_request` | AC11 |
| R46 | — | Candidate of a campaign saved under workspace `other` (owner instance for `local`) | 404 `not_found`; no IDs or counts returned | AC3, AC4 |
| R47 | — | Synthetic candidate, `synthetic` absent; then `synthetic=true` | withheld with reason `synthetic_evidence_excluded`; then governed | AC7 |
| R48 | — | Retention loss of M2, then policy restored to retain | the candidate body is purged on the first read and stays absent after the restore | AC7 |
| R49 | — | Real loopback server, campaigns A and B, server process restarted on the same database | index and both details return identical data before and after restart | AC1, AC3 |
| R50 | — | Source link `javascript:alert(1)` stored as `source_reference` | `source_reference` is null; no link rendered | AC4, AC11 |

C1 not applicable: S10 matches, splits and normalizes no human text. (Text preservation is row R43.)
C7 not applicable: S10 starts no external program, and no wrapper starts it.

## Interfaces touched

- **Modules:**
  - `smi_review`: new `workspace.py` (`ReviewWorkspace`), its route registrations in `api/` and `app.py` composition;
  - `smi_review/static/client`: new screen modules, catalog namespaces and the shell evidence-region mount;
  - `smi_campaigns.CampaignStore` (`list_campaigns` paging and `read_candidate_evidence`);
  - `smi_ingestion.support.IngestedEvidence.validity` and `smi_ingestion.evidence_sets.EvidenceSetReader.validity`;
  - `smi_knowledge` validity for interpretation members.
- **/api/v1:**
  - `GET /campaigns`;
  - `GET /campaigns/{campaign_id}`;
  - `GET /evidence/candidates/{candidate_id}`;
  - the locale preference command and its bootstrap field [S10-Q3].
- **Tables:** none, or one actor-scoped locale preference table [S10-Q3].
- **Code lists:** client view states (6) and member reasons (4). There are no new API error codes or retry kinds.
- **Docs:**
  - `docs/local-review.md`;
  - `docs/architecture.md`;
  - `docs/client-review-checklist.md`;
  - the AGENTS.md files of AC14;
  - `docs/campaigns.md` (page and evidence ports);
  - physical ERD if a table is added.
- **Tests:**
  - new `tests/test_workspace_inspector.py` and new `tests/client/*.test.mjs`;
  - edits to `tests/test_review.py` (home tests) and `tests/client/http-integration.mjs` [S10-Q9].

## Out of scope

- Brief start/revise, interpretation, comparison, recommendation, curation and regeneration commands (S12).
- Hosted authentication.
- Fetching or embedding source URLs.
- Graph, monitoring, conversation and task screens.
- Browser automation.
- Translating source text.
- Retiring legacy campaign routes other than the index [S10-Q2].
- Agent tools (they reuse these envelopes later).

## Risk flags

| Flag | Value |
|---|---|
| Migration/DDL | Conditional: one actor-scoped locale preference table if S10-Q3 is (b); otherwise none |
| Auth/secrets/credentials/live provider | None; no credential or live provider; the existing loopback/CSRF boundary is reused |
| Public /api/v1 change | Yes: three GET routes and, under S10-Q3 (b), one POST command |
| tools/check.py / CI / agent config / protected file | Yes: seven AGENTS.md files (AC14); possibly `tools/check_client.mjs` if the finite-map discovery needs a new shape; existing tests in `tests/test_review.py` and `tests/client/http-integration.mjs` |
| Expected product diff size | About 1,500–2,200 lines including tests (about 600 product Python, 500 client modules and catalogs, 700–1,000 tests, 150 docs) |
