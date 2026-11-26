# S10 round 1 — hunt L3 (composition and regression)

Review head: worktree `27e777f` (the scoped paths are identical to code head `a44155c19661`; `git diff --stat a44155c19661 HEAD -- src tests tools docs pyproject.toml implementation-roadmap` is empty).
Base: `8761748e049098b66ea1279e871ea9cefd6d027e`.
Probe files: `work-L3/test_probe_l3.py`, `work-L3/test_probe2_l3.py` (run through the managed review database wrapper; both runs ended `passed`, the probes print and do not assert).

Summary: 7 findings (1 MAJOR, 6 MINOR, of which 1 is SYNTHETIC) and 6 potential risks.

---

## Findings

### S10-R1-L3-1 — A revoked or expired member purges the candidate body; AC7 requires `withheld_member_unavailable`

- Class tag: composition-order (C2; retention purge applied before the display-withdrawal rule) / behaviour-change
- Severity: MAJOR
- Input: REAL (a policy `expires_at` that passes is routine; `revoked` is set by the documented `EvidenceStore.revoke`)
- File:line: `src/smi_campaigns/reads.py:284-285` (purge map built from the validity flag `can_retain`), `src/smi_ingestion/support/reader.py:232` (`can_retain` = `policy_permits(policy, 'retain', checked_at)`), `src/smi_ingestion/evidence.py:97` (`policy_permits` is false for every purpose when the policy is revoked or expired).
- Expected: contract AC7 "One member withdrawn (`can_display = false`, `revoked`, or expired), other members permitted: `content_state: "governed"`, `availability: "partial"`. Absent: ... the candidate's `judgments` and `unknowns` (`body_state: "withheld_member_unavailable"`)". The purge is stated separately, only for "Retention loss of a member". Constraint S10-G5: an expired member "counts as withdrawn with the source-policy-denied reason". `docs/local-review.md` (Inspector read): "A withdrawn member withholds the whole body".
- Actual: for `revoked` and for an expired `expires_at`, the first inspector read sets the stored body to NULL and returns `body_state: "purged"`. The loss is permanent: after the policy is restored, the member is `available` again and the body stays `purged`. Only the `can_display=false` case gives `withheld_member_unavailable`.
- Reproduction: `work-L3/test_probe2_l3.py::test_q6_revoked_or_expired_member_body_state` (frozen candidate of 2 observations from `big_candidate`; change the policy of observation 1; read; restore the policy; read). Literal output, as `(case, (content_state, availability, body_state, members, stored body is NULL), (after restore, availability, body_state, observed items))`:

  ```
  PROBE Q6: ('display withdrawn', ('governed', 'partial', 'withheld_member_unavailable', [('unavailable', 'source_policy_denied'), ('available', None)], False), ('after restore', 'available', 'shown', 2))
  PROBE Q6: ('revoked', ('governed', 'partial', 'purged', [('unavailable', 'source_policy_denied'), ('available', None)], True), ('after restore', 'available', 'purged', 2))
  PROBE Q6: ('expired', ('governed', 'partial', 'purged', [('unavailable', 'source_policy_denied'), ('available', None)], True), ('after restore', 'available', 'purged', 2))
  ```

- Instances of the class:
  1. `revoked: true` on one member (reproduced).
  2. `expires_at` at or before `checked_at` on one member (reproduced). This is the R55 and R59 input; those rows do not state a `body_state`.
  3. The same map feeds the purge for members after the first 100 (`reads.py:284` uses every member of `validity['members']`), so an expired or revoked observation 101 also purges (not run; same code path as R7 case 2).
- Notes for the vote:
  - The legacy `read_comparison` also purges on revocation (`tests/test_current_comparisons.py:76-79`), because `policy_allows(..., 'retain')` has the same formula. Thus the code follows the installed retention rule and AC5 names `revoked` and `expires_at` as fields that drive retention. But AC7 and the docs state the other result for these two inputs. Either the code or AC7 and `docs/local-review.md` must change; the docs do not say that a revoked or expired member destroys the body.
  - No S10 test asserts `body_state` for a revoked or expired single member: `tests/test_workspace_inspector.py:408` (expired) asserts the reason, availability and deadline only; `:392` revokes every member (withheld). The tests pass with either behaviour.

### S10-R1-L3-2 — The expiry of a blocked member bounds the view deadline

- Class tag: composition-order (C2.2; the expiry list is built before the member rule is complete)
- Severity: MINOR
- Input: REAL but rare (a member that is blocked for a reason other than display denial, with `expires_at` nearer than `display_max_age_seconds`)
- File:line: `src/smi_ingestion/support/reader.py:235-237` (an expiry is added when `can_display` alone is true), `src/smi_campaigns/reads.py:267` and `:272` (`display_ids=order[:MEMBER_LIMIT]`, all returned members, before `_member_state` and `_values` decide which are blocked).
- Expected: constraint S10-G5 "the view deadline comes only from permitted members"; contract AC5 "Expiries. The ingestion expiries are the policy `expires_at` values of the members whose policy permits display at `checked_at` (`available` or `review_required`)"; R55 "`display_valid_until` = `checked_at + 30 s` (M1 expiry not counted)".
- Actual: a member that the read reports as `unavailable` still contributes its `expires_at`. The deadline becomes that expiry (about 10 s) and not `checked_at + 30 s`.
- Reproduction 1 (retention lost, display still permitted): `work-L3/test_probe_l3.py::test_p1_retention_lost_member_expiry_enters_deadline` — 2 observations; observation 1 gets `can_retain=false` and `expires_at = now + 10 s`; observation 2 has no expiry.

  ```
  PROBE P1 status/content: (200, 'governed')
  PROBE P1 members: [('unavailable', 'source_policy_denied'), ('available', None)]
  PROBE P1 deadline-checked seconds: 9.981779
  PROBE P1 blocked member expiry - checked: 9.981779
  ```

- Reproduction 2 (interpretation no longer supported, S10-G7): `work-L3/test_probe2_l3.py::test_q1_knowledge_blocked_member_expiry` — the fixture candidate with one interpretation member plus one metrics-only member; the interpretation gets `support_state='withdrawn'` and its observation gets `expires_at = now + 10 s`.

  ```
  PROBE Q1 status/content: (200, 'governed')
  PROBE Q1 members: [('unavailable', 'superseded_review_required'), ('available', None)]
  PROBE Q1 deadline-checked seconds: 9.9872
  ```

- Instances of the class: (1) `can_retain=false` with `can_display=true`; (2) member blocked by `superseded_review_required` from the knowledge owner; (3) a member that `_values` changes to `unavailable` at read time (`reads.py:355-356`, `:362-363`) after the expiry list exists (not reproduced; same list).
- Effect: the lease is shorter than the contract states (the conservative direction). `docs/local-review.md` ("The ingestion expiries are those of the returned members whose policy permits display") matches the code, so the docs and the contract parenthesis disagree for these members. The existing test (`tests/test_workspace_inspector.py:408`) covers only an expired member.

### S10-R1-L3-3 — A candidate with no support member skips the synthetic check and the manifest check

- Class tag: composition-order (the zero-member default bypasses a selection-level filter)
- Severity: MINOR
- Input: REAL (a marketer-known account with no post in a synthetic dataset; the candidate row has the shape that `build_comparison` saves, inserted by SQL as in `tests/test_workspace_inspector.py:594`)
- File:line: `src/smi_campaigns/reads.py:262` (`if order:` guards both owner validity calls, which hold the dataset `synthetic` check and the manifest count check), `:339-340` (returns `empty`).
- Expected: R94 "Frozen-dataset candidate of a synthetic dataset, `synthetic` absent → withheld `reason` `restricted`, `exclusion` `synthetic_evidence_excluded`"; R95 "Frozen dataset whose member count differs from its manifest → withheld, `data` = `{selection: {kind, candidate_id}, reason: "unavailable"}`"; S10-G11 (a withheld selection has no account key and no origin). Before S10, the only read of such a candidate (`read_comparison`) raises `synthetic_evidence_excluded`.
- Actual: `200`, `content_state: "source_free"`, with `selection.account_key`, `selection.origin`, the human basis and the stored judgments. A candidate of the same dataset that has support is withheld.
- Reproduction: `work-L3/test_probe_l3.py::test_p2_zero_member_candidate_of_synthetic_or_incomplete_dataset`.

  ```
  PROBE P2 synthetic dataset, zero-member candidate: (200, 'source_free', ['availability', 'body_state', 'conflicts', 'derived', 'human', 'members', 'observed', 'returned_members', 'selection', 'total_members', 'truncated'])
  PROBE P2 synthetic dataset, zero-member selection: {'kind': 'comparison_candidate', 'candidate_id': 'a5025a3f-...', 'comparison_id': '028eb3d7-...', 'campaign_id': '0db5d696-...', 'account_key': {'kind': 'account', 'platform': 'tiktok', 'namespace': 'web:public', 'native_id': 'absent'}, 'origin': 'marketer_known'}
  PROBE P2 synthetic dataset, supported candidate: (200, 'withheld', {'selection': {'kind': 'comparison_candidate', 'candidate_id': 'f13238f6-...'}, 'reason': 'restricted', 'exclusion': 'synthetic_evidence_excluded'})
  PROBE P2 legacy read_comparison on synthetic dataset: EvidenceError('synthetic_evidence_excluded')
  PROBE P2 manifest mismatch, zero-member candidate: (200, 'source_free', [... same keys ...])
  PROBE P2 manifest mismatch, supported candidate: (200, 'withheld', {'selection': {'kind': 'comparison_candidate', 'candidate_id': 'f13238f6-...'}, 'reason': 'unavailable'})
  ```

  (IDs shortened here; the full values are in the run log.)
- Instances of the class: (1) synthetic frozen dataset; (2) frozen dataset with a manifest mismatch (S10-G27); (3) a synthetic current-knowledge result with a zero-member candidate (same guard; not run).
- Note for the vote: S10-G1 (zero members → source-free) and S10-G8 ("a selection that contains a synthetic member") can be read to allow this result. R94 and R95 as written, and the pre-S10 reader, do not. The returned values are human input only (account reference, criteria); no source value leaks.

### S10-R1-L3-4 — The new index removes the entry to the campaign workflow page, and the user guide still describes that path

- Class tag: behaviour-change / doc-drift (stale prose, not caught by docs-freshness)
- Severity: MINOR
- Input: REAL (the documented journey of `docs/user-guide.md`)
- File:line: `docs/user-guide.md:295`; `src/smi_review/static/client/workspace.mjs:164` (index link), `:200-201` (the only legacy links of the detail), `src/smi_review/views.py:123-128` (static index).
- Expected: `docs/user-guide.md:295` "Open the campaign from `/` and inspect the frozen comparison. Then try **Compare current knowledge** and **Recommend and save automatically**." Constraint S10-Q2: the old campaign, comparison and shortlist pages stay unchanged. Before S10 each campaign card of `GET /` linked to `/campaigns/{id}` (base `views.home`, `href="/campaigns/{campaign_id}"`).
- Actual: the index links only to `/?campaign=ID` (the new source-free detail). The detail links only to `/campaigns/{id}/edit` and `/campaigns/{id}/planning`. No S10 screen links to `/campaigns/{id}`, `/comparisons/{id}` or `/shortlists/{id}`. The actions that the guide names (compare, recommend, prepare a comparison, shortlist save) are on the legacy campaign page, which the marketer now reaches from `/` only through the back link of the planning page (`src/smi_review/planning_views.py:18`) or by a typed URL.
- Reproduction:

  ```
  $ grep -n -o "href: \`[^\`]*\`\|\`/?campaign[^\`]*\`" src/smi_review/static/client/workspace.mjs
  164:`/?campaign=${item.campaign_id}`
  200:href: `/campaigns/${id}/edit`
  201:href: `/campaigns/${id}/planning`
  223:`/?campaign=${id}&candidate=${candidate.candidate_id}`
  $ git show 8761748e049098b66ea1279e871ea9cefd6d027e:src/smi_review/views.py | grep -c 'class="campaign-card" href="/campaigns/'
  1
  $ git grep -n "Open the campaign from" -- docs
  docs/user-guide.md:295: ... Open the campaign from `/` and inspect the frozen comparison. Then try **Compare current knowledge** and **Recommend and save automatically**. ...
  ```

- Instances: `docs/user-guide.md:295` (stale path). `docs/local-review.md:100-104` ("Marketer workflow" steps 2 to 5: "The campaign page lists the comparisons and every saved shortlist revision") describes the legacy page with no statement of how to reach it from the new index.
- Note: contract AC13 asks only for "a link to its detail", which the new detail satisfies. The finding is the lost navigation path and the stale guide sentence, not a failed AC.

### S10-R1-L3-5 — `docs/local-review.md` still lists S10 as a later consumer with open obligations

- Class tag: doc-drift (stale prose; replay S03-R2-F1 class)
- Severity: MINOR
- Input: REAL (tracked doc)
- File:line: `docs/local-review.md:646-648`, `docs/local-review.md:634`.
- Expected: lens L3 and v2.1 section 4.1: no sentence names the ticket as future or pending work when the change ships it. The paragraph two lines above (`:644`) was rewritten by this change to "S10 adds the public owner validity ports ...".
- Actual: the table under it is unchanged from the base:

  ```
  $ sed -n '646,648p' docs/local-review.md
  | Later consumer | Inherited integration obligation |
  | --- | --- |
  | S10 workspace/inspector | Use D1–D4. Add public metadata ports before governed responses. Keep the locale across navigation, and keep the draft and selection continuity. Retire replaced legacy routes after parity |
  $ git show 8761748e049098b66ea1279e871ea9cefd6d027e:docs/local-review.md | grep -n "S10 workspace/inspector"
  602:| S10 workspace/inspector | Use D1–D4. Add public metadata ports before governed responses. ...
  ```

  The row states the ports, the locale continuity and the legacy retirement as work that S10 still has to do.
- Instances: (1) the table row `:648`; (2) `:634` "Its read, show and withhold callbacks connect future governed consumers" (the S10 inspector is now an installed consumer; unchanged from base line 588).

### S10-R1-L3-6 — `GET /` tells the marketer that the workflow is in English, and marks the translated index as `lang="en"`

- Class tag: doc-drift (user-visible copy made stale by the change)
- Severity: MINOR
- Input: REAL (`GET /` with the locale `ko`)
- File:line: `src/smi_review/views.py:91` (page template: the legacy notice and the `<div class="legacy-content" lang="en">` wrapper are unconditional), `src/smi_review/views.py:123-128` (`workspace_index` puts catalog-marked text and both mounts in that wrapper), `src/smi_review/static/client/catalogs.mjs:25` and `:143`.
- Expected: `docs/local-review.md` D1: "Legacy bodies stay explicitly `lang="en"`" and "The notice states that existing feature bodies stay in English"; `src/smi_review/AGENTS.md`: "untranslated feature bodies remain identified as English". S10 user outcome: the campaign and inspector screens are "in EN or KO". The notice and the English marking are for untranslated legacy bodies only.
- Actual: on `GET /` the body is the translated S10 index, but the page still shows `shell.legacyNote` ("This workflow is currently in English." / "이 워크플로는 현재 영어로 제공됩니다.") and the translated heading, eyebrow and create link are inside the `lang="en"` wrapper.
- Reproduction (no database; `PYTHONPATH=src <review env>/bin/python`, renders `views.page('Campaign workspace', views.workspace_index(), 'local-marketer')`):

  ```
  legacy-notice on GET /: <p class="legacy-notice" data-i18n="shell.legacyNote">This workflow is currently in English. Your original inputs and source text stay unchanged.</p>
  i18n keys inside <div class="legacy-content" lang="en">: ['campaigns.eyebrow', 'campaigns.title', 'campaigns.create']
  workspace mounts inside lang="en" wrapper: ['data-workspace-index', 'data-workspace-detail']
  $ grep -n "'shell.legacyNote'\|'campaigns.title'" src/smi_review/static/client/catalogs.mjs
  25:    'shell.legacyNote': 'This workflow is currently in English. Your original inputs and source text stay unchanged.',
  55:    'campaigns.title': 'Evidence into a considered shortlist.',
  143:    'shell.legacyNote': '이 워크플로는 현재 영어로 제공됩니다. 입력한 원문과 출처의 텍스트는 그대로 유지됩니다.',
  173:    'campaigns.title': '근거를 검토된 후보 목록으로.',
  ```

  `applyLocale` (`src/smi_review/static/client/i18n.mjs`) sets the text of every `[data-i18n]` node, so in KO the Korean heading `근거를 검토된 후보 목록으로.` is a child of an element marked `lang="en"`, under a notice that says the workflow is in English. `workspace.mjs:123` sets `lang` only on the two mounts, not on the static heading block.
- Instances: (1) the notice on `/`; (2) the `lang="en"` wrapper around `campaigns.eyebrow`, `campaigns.title`, `campaigns.create`.

### S10-R1-L3-7 — The excerpt bound skips the judgment `reason` text and every string inside a list

- Class tag: composition-order (an exemption list by key name is applied before the kind of value is known)
- Severity: MINOR
- Input: SYNTHETIC for `reason` (the installed comparison writes fixed reason strings; only a tampered stored body has a long one). List entries (`unknowns`, `platforms`, `product_ids`) are reachable only through a brief or body written outside the browser form.
- File:line: `src/smi_review/workspace.py:29` (`_EXEMPT` holds `reason`, meant for the member reason code), `:43` (strings directly in a list are returned uncut), `src/smi_campaigns/reads.py:326-327` (the judgment projection returns the stored `reason` text).
- Expected: contract Definitions, Excerpt bound: "every source and human text value (JSON string that is not an ID, code, enum value or date) that an S10 read returns is cut to ... its first 2,000 characters in the detail and inspector reads"; S10-M1.
- Actual: with 3,000-character values, `label` and `objective` are cut, but the judgment `reason`, the `unknowns` entries and the `platforms` and `product_ids` entries are returned whole, with no `truncated_fields` entry.
- Reproduction: `work-L3/test_probe_l3.py::test_p6_excerpt_exempt_keys_and_list_strings` (calls `smi_review.workspace.excerpt(data, 2000)`).

  ```
  PROBE P6 judgment lengths: {'criterion_id': 1, 'label': 2000, 'reason': 3000, 'state': 7, 'truncated_fields': ['label']}
  PROBE P6 unknowns[0] length: 3000
  PROBE P6 document lengths: {'objective': 2000, 'platforms': [3000], 'product_ids': [3000], 'brand_id': 3000, 'catalog_id': 3000, 'criteria': [{... 'label': 2000 chars, 'value': 2000 chars, 'truncated_fields': ['label', 'value']}], ...}
  ```

  (`brand_id`, `catalog_id` and the criterion `id` are identities and are correctly not cut.)
- Instances: (1) judgment `reason` in `derived.judgments` and `conflicts`; (2) `derived.unknowns[]`; (3) `document.platforms[]` and `document.product_ids[]` in the detail read.

---

## Potential risks (no reproduction; cannot be accepted as findings)

1. **Owner bounds do not match the member cap.** `KnowledgeStore.read_interpretations` refuses more than 1,000 IDs (`src/smi_knowledge/store.py:418`), `KnowledgeQueries.validity` and `IngestedEvidence.validity` refuse more than 10,000 (`queries/store.py`, `support/reader.py:62-72`). `read_candidate_evidence` passes every interpretation ID of the candidate and every observation, with no cap of its own. A candidate with more than 10 cited interpretations for each of 100 available members, or more than 10,000 observations, would give `503 unavailable`, not the documented truncated result. I did not build such a candidate.
2. **Every owner code that ends in `not_found` becomes `404`.** `src/smi_review/workspace.py:112` maps `evidence_set_member_not_found`, `knowledge_query_member_not_found`, `ingested_support_not_found`, `knowledge_interpretation_not_found` and `criteria_interpretation_not_found` to `404 not_found`. AC4 reserves 404 for a missing or foreign-workspace candidate; an existing candidate with damaged lineage would show `inspector.notFound`. This needs deleted owner rows (synthetic).
3. **Stale head after a conflict.** `src/smi_review/static/client/shell.mjs` keeps `head` from the bootstrap and updates it only from a receipt. After one `409` (for example a second tab saved first), every later switch in that tab sends the same stale `expected_head` and shows `locale.unsaved` until a reload. AC10 allows the unsaved notice on a conflict, so this is a QUESTION, not a defect.
4. **The bootstrap now reads the database on every page.** `ApiRouter._bootstrap` calls `LocalePreferences.read` (`src/smi_review/api/router.py:73-78`); before S10 the bootstrap had no database dependency. With an unreachable database the legacy pages' shell start waits for the connection failure before it shows chrome. Not measured.
5. **Tests that pass on either behaviour** (class i, seen while checking L3-1 and L3-2): `tests/test_workspace_inspector.py:537-549` asserts `body_state == 'purged'` only `if body['content_state'] == 'governed'`; `:515-534` uses `data = body['data'] if ... else body['data']` and a conditional assert on `availability`; no test asserts `body_state` for a single revoked or expired member.
6. **Index paging replaces the list.** `workspace.mjs:145-179`: the Next button clears the index and shows only the next page; the cursor is not in the URL, so Back does not return to the earlier page (a reload does). The contract does not state the paging presentation; the legacy home showed every campaign on one page.

---

## Probes run

Database probes (managed review wrapper, `pytest -p no:cacheprovider`, `PYTHONDONTWRITEBYTECODE=1`):

1. `work-L3/test_probe_l3.py` — run `review-20261126143242-96214`, `5 passed`:
   - P1 retention-lost member with a 10 s expiry → deadline (finding L3-2).
   - P1b interpretation-withdrawn single member with a 10 s expiry → withheld `restricted` (no deadline; led to Q1).
   - P2 zero-member candidate of a synthetic dataset and of a dataset with a manifest mismatch (finding L3-3).
   - P5 current-knowledge candidate with a published interpretation through the real `prepare_current_comparison` path → governed, frontier `campaigns`/`ingestion`/`knowledge`, observed `author_account` and `caption`, one supported interpretation, `body_state` `shown`, `conflicts` `['no-pr']`, deadline 30.0 s (no defect).
   - P6 `excerpt` with exempt keys and list strings (finding L3-7).
2. `work-L3/test_probe2_l3.py` — `2 passed`:
   - Q1 interpretation-withdrawn member beside an available member, 10 s expiry → deadline 9.99 s (finding L3-2).
   - Q6 display-withdrawn, revoked and expired single member: `body_state`, stored body and state after the policy is restored (finding L3-1).

Static probes (no database):

3. Render of `views.page('Campaign workspace', views.workspace_index(), ...)` and grep of the catalogs (finding L3-6).
4. `grep` of the hrefs in `workspace.mjs`, `git show <base>:src/smi_review/views.py` for the old card link, `git grep` of `/campaigns/` hrefs in `src/smi_review` (finding L3-4).
5. Stale-prose greps over `docs`, `src/**/AGENTS.md`, `README.md`, `implementation-roadmap`: `S10`, the seven R27 phrases (no hit left), `home page|Loaded evidence|Your campaigns|list_campaigns`, `future|not yet|later`, `85 tables|86 tables` (count updated to 86), journey phrases (`Open the campaign from`) (findings L3-4, L3-5).
6. `git diff <base> a44155c` read in full for `src/smi_campaigns/store.py`, `src/smi_ingestion/{cli,evidence}.py`, `evidence_sets/reader.py`, `support/reader.py`, `smi_knowledge/queries/store.py`, `smi_review/{app,http,views,__init__}.py`, `api/{contracts,router}.py`, `preferences/`, and the client `entry.mjs`, `freshness.mjs`, `shell.mjs`; full read of `src/smi_campaigns/reads.py`, `src/smi_review/workspace.py`, `static/client/workspace.mjs`, `static/client/i18n.mjs`.
7. Callers and consumers checked by reading, before and after: `list_campaigns` (default path unchanged; `after` without `limit` pages with 25), `CampaignStore._purge`, `EvidenceSetReader.statuses` against `validity` (same manifest and synthetic rules), `IngestedEvidence.read` against `validity` (bounds 100 against 10,000), `KnowledgeStore.read_interpretations` (bound 1,000), `ApiRouter` construction without `preferences`, `_parse_bootstrap`, `envelope` with `request_time`, `compose_governed` default deadline against the `PresentationSettings` maximum of 300 s, `startShell` signature and its `entry.mjs` caller, the freshness `withhold` payload, the `smi-ingest migrate` wiring of `preferences.migrate`.
8. Checked with no defect found: cursor decode before any owner read; keyset order and tie rule; `limit` grammar; index `inputs` counts against the legacy `list_sets`/`list_catalogs` rule (parity for S10-Q8b); member cap before the availability rule (R58); precedence of `body_state`; duplicate-before-stale-head order of the locale save; a URL locale against the stored locale in the bootstrap; URL rewrite on a locale switch; route and history handling of `campaign` and `candidate`; the `stale`/`loading`/`unavailable` mapping of the freshness reasons.

No full-suite run. No write inside the source tree (`git status --short` is empty).
