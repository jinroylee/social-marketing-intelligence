# S12 agent B report: client screens, decisions catalog, reason map

Goal: a marketer creates a campaign, gets an automatically saved shortlist, can curate it and can regenerate it after new knowledge. All of this goes through the C1 client and `/api/v1` R1–R17. Agent B owns the client part: AC13 screens, AC14 `decisions.*` catalog, the AC3 client reason map, and their Node tests.

## Commits

- `6bdcd69` test(s12): the Node tests, committed first. They failed at that commit because the modules did not exist yet.
- `8944ecb` feat(s12): the client modules, catalog, `api.mjs`, `entry.mjs` and `http.py`.
- This report.

## Files

| File | Change |
| --- | --- |
| `src/smi_review/static/client/decisions.mjs` | new. `mountDecisions` and `readDecisionQuery`. Routes the `view` query key to one screen. With no `view` and a `campaign` key, it shows the campaign history. It finds `[data-decisions]`, or adds that section after `[data-workspace-detail]`. |
| `src/smi_review/static/client/decision-ui.mjs` | new. Query parse (`readDecisionQuery`, `selectionSearch`), text-only `region` with form controls, `errorNodes` (error text plus reason text), `commandOutcome`, `createCommand` (one handle per submit; 409 heads; uncertain keeps the handle and offers "send the same request again"), `readHeads` (S10 `GET /campaigns/{id}`). |
| `src/smi_review/static/client/decision-text.mjs` | new. The finite code-to-message maps: view state, status, disposition, method label, method, outcome, judgment, support, unreadable code (E24), empty reason, coverage reason, field, kind, option, plus `LABEL` and `codeText`. |
| `src/smi_review/static/client/decision-briefs.mjs` | new. Brief draft model (`emptyBrief`, `briefDraft`, `briefDocument`, `briefHints`, `BRIEF_BOUNDS`). Screens: `openBriefForm` (R1/R2), `openCampaign` (R10/R11 paging), `openInterpretation` (R9, R17 pages, R12 detail, "use this interpretation", R3/R4/R5 with no preselected method). |
| `src/smi_review/static/client/decision-results.mjs` | new. Curation model (`createCuration`, `fullUnknowns`, `supportChoices`). Screens: `openComparison` (R13 pages, freshness `comparison:<uuid>`, curation dialog for R6 when the `shortlist` key is set), `openShortlist` (R14, freshness `shortlist:<uuid>`, R7 retry), `openOffer` (R15, R8). |
| `src/smi_review/static/client/catalogs.mjs` | 270 `decisions.*` keys in EN and KO. `REASON_TEXT` (the one AC3 reason map, 71 entries) and `reasonText`. An import-time check: each `decisions.reason.*` key has exactly one map entry, and each entry uses its own key. |
| `src/smi_review/static/client/api.mjs` | The error parser allows `error.reason`: a code `^[a-z][a-z0-9_.]{0,99}$` or null. All other rules are unchanged. |
| `src/smi_review/static/client/entry.mjs` | Mounts the workspace (the default) and the decisions region. Both use one shared `history` wrapper, so a `pushState` from either one routes both. |
| `src/smi_review/http.py` | `BUNDLED_ASSETS` adds the 5 new modules. |
| `tests/client/decisions.test.mjs`, `tests/client/decisions-catalog.test.mjs` | new tests (23). |

Design choices:

- **The reason map is in `catalogs.mjs`, not in a separate module.** The HTTP scripts download a fixed module list and import `catalogs.mjs` (`tests/client/http-integration.mjs:11`, which is R60-protected, `workspace-http.mjs:15` and `task-coverage.mjs`). If `catalogs.mjs` imported a new module, all three scripts would break. A self-contained catalog avoids any existing-test edit.
- **E36 needs no change to `check_client.mjs`.** That script already imports `catalogs.mjs`. If an entry or a key is removed, the import-time check throws, and `check_client.mjs` exits with a non-zero code.
- **Governed values are built only in freshness `show`.** `withhold` clears them. Each command result area and the curation draft live outside the governed area, so they survive expiry. The draft holds only person input, candidate IDs, support IDs and unknown codes.
- **The client reason list equals `smi_review.decisions.faults.REASONS` as of now (71 = 71).** I compared it with the uncommitted A1 file in this worktree. To match it, I added `invalid_brief.known_account_{platform,namespace,kind,native_id}` and `invalid_interpretation_cursor`.

## Row and clause to test map

| Row / clause | Test (file: name) |
| --- | --- |
| E34 (client part) | catalog: `e34 each AC3 reason has one client map entry with its own EN and KO text`, `e34 the error parser accepts reason as a code or null and refuses other values`. Screens: reason text on refusals in `ac13 brief bounds…`, `e60 …` |
| E35 (client text) | catalog: `e35 an unknown or null reason shows the unavailable text` |
| E36 | catalog: `e36 check_client.mjs reads the reason map: removing one entry, or one KO decisions key, makes it fail`. It runs the real `check_client.mjs` on a copy of `tools/` and `src/smi_review`. The unchanged copy passes. Each mutation fails: removed map entry, swapped key, removed KO reason key, removed KO `decisions.state.stale`. |
| E59 | screens: `e59 shortlist view: after a support withdrawal the next successful revalidation removes reason, rationale, gaps and evidence` (focus revalidation; ID and position stay; the other item stays unchanged) |
| E60 | screens: `e60 KO draft with CJK and emoji survives the EN switch and a stale-head 409 with request ID and selection kept` |
| AC13 screens | `ac13 new brief…`, `ac13 interpretation view…`, `ac13 campaign history…`, `ac13 comparison view…`, `ac13 curation…`, `ac13 shortlist view: method, producer, constraints, coverage, each disposition and the successor links`, `ac13 not_recorded disposition…`, `ac13 offer view…` |
| AC13 URL keys, not-found without a request, one history entry per selection, Back | `ac13 query keys…`, `ac13 new brief…`, `ac13 interpretation view…` (3 entries), `ac13 campaign history…` (Back) |
| AC13 commands: one handle per submit, 409 heads and kept drafts, uncertain keeps the handle | `e60 …`, `ac13 a failure after a possible effect keeps the handle…`, `ac13 curation: a confirmed empty selection is sent; a 409 keeps the selection…` |
| AC13 freshness and storage | `e59 …`, `ac13 shortlist view: governed values only while the lease is valid…`, `ac13 screens build text nodes only and keep no value in browser storage` |
| AC13 R6 acknowledged unknowns (wire table) | `ac13 full unknown list…`, `ac13 comparison view…` (exact R6 body) |
| AC8 hints (client) | `ac13 brief bounds (AC8) are hints only…` |
| AC14 | `ac14 decisions keys: identical EN/KO keys and placeholders…`, `ac14 every finite decisions map entry has EN and KO text…`, E36 (KO removal), E60 (locale switch) |
| Served assets | `ac13 every module that entry.mjs loads is in the served bundled asset list of http.py` |

Verification:

- `node --test tests/client/*.test.mjs`: 91 pass, 0 fail (68 existing plus 23 new).
- `node tools/check_client.mjs`: passes, 387 keys.
- `ruff check src/smi_review/http.py`: passes.
- `tools/check.py --static` stops at `lint`. The cause is 2 UP031 findings in `tests/test_decisions_commands.py`, an uncommitted A1 file. The cause is not in a B path. The stages after `lint` (`client_catalog`, `node`) pass when I run them directly.

## Needed changes to existing files (not applied; route them)

**1. `workspace.mjs` legacy links.** I did not apply this change. The legacy routes still work until agent C retires them. If I applied it now, `tests/client/workspace.test.mjs` would fail, and the Node stage of every agent would go red. Apply it in the same commit as the test edit, preferably in C's retirement commit. `workspace.test.mjs` is one of the 15 approved files.

`src/smi_review/static/client/workspace.mjs`:
- line 202: remove `detail.add(detail.text('a', LABEL.openPage, {href: \`/campaigns/${id}\`}));`. The campaign history is now on the same page (`/?campaign=<id>`). `LABEL.openPage` and `campaigns.openPage` can stay or go.
- line 203: `{href: \`/campaigns/${id}/edit\`}` becomes `{href: \`/?view=edit-brief&campaign=${id}\`}`.

`tests/client/workspace.test.mjs`:
- line 113: `assert.ok(links.includes(\`/campaigns/${A}/edit\`) && links.includes(\`/campaigns/${A}/planning\`));` becomes `assert.ok(links.includes(\`/?view=edit-brief&campaign=${A}\`) && links.includes(\`/campaigns/${A}/planning\`));`
- lines 359-365 (test 'detail links to the campaign page…'): replace the body with an assertion that no detail link targets a retired route. For example: `const links = s.document.querySelector('[data-workspace-detail]').querySelectorAll('a').map(a => a.getAttribute('href')); assert.ok(links.length > 0); assert.ok(!links.includes(\`/campaigns/${A}\`) && !links.includes(\`/campaigns/${A}/edit\`));`. Also rename the test.

**2. `tests/client/workspace-http.mjs:15`.** No change is needed. The script loads `workspace.mjs`, which does not import the decision modules, and `catalogs.mjs` stays self-contained. A new parity HTTP script (agent C, E50) that loads `decisions.mjs` must download these modules: `api, catalogs, i18n, freshness, registry, decision-text, decision-ui, decision-briefs, decision-results, decisions`.

**3. `views.py` (agent C).**
- `:138` "Create a brief": `/campaigns/new` becomes `/?view=new-brief`.
- `:112` request_error link: same change.

## Deviations and open points

1. **Wire shapes that A1/A2 must confirm** (the client reads them defensively):
   - R12: producer is `producer` or else `generated_by`. `selectable` is read. Generated additions are `generated_criteria` if present, else the `executable_profile.criteria` entries whose ID is not a human criterion ID.
   - R10 items: `brief_id` or else `id`. R11 items: `shortlist_id` or else `id`. R9/R17 items: `interpretation_id`.
   - R14 human constraints come from `executable_profile.brief_version` and `.criteria`. R14 `evidence[]` shows `span.text`, else `id`.
   - A wrong key shows an empty value. It does not cause an error.
2. **Heads for R2, R5 and R6 come from the S10 read `GET /api/v1/campaigns/{id}`** (`brief_version`, `shortlist_version`, current brief ID). R4 and R3 use R9 `current_brief_version`. R8 uses the R15 `data.campaign` heads.
3. **The curation dialog lives in the comparison view** (`view=comparison&comparison=<id>&shortlist=<source>`). This matches the legacy `/comparisons/{id}?shortlist_id=` form. The dialog starts with an empty selection; it does not start from the source revision's saved order and reasons. AC13 does not require a prefill. Add a prefill from R14 later if parity (E50) needs "starting reasons".
   - The client sends the full derived unknown list as `acknowledged_unknowns`. It shows that list, and the single confirmation checkbox covers it. The client sends nothing without confirmation.
   - The support ID checkboxes start unchecked.
4. **Mounting.** `GET /` has no `[data-decisions]` mount point, so the module adds a `section[data-decisions]` after `[data-workspace-detail]`. Agent C or D may add it to `views.workspace_index()`.
   - When a `view` is set, the workspace index and S10 detail stay visible above the screen.
   - The comparison "inspect" link adds the `candidate` key, so the existing inspector opens beside the view.
5. **What counts as an "uncertain" command outcome:** retry kind `unknown-external-response` or `exact-local-resume`, or code `unavailable`. These keep the handle and show `decisions.uncertain`. Every other error drops nothing from the draft and needs a new deliberate submit.
6. **AC8 hints never block a submit.** The server stays the authority.
7. **E59 is proven in Node with a fake second response,** not with a real server withdrawal. A real-HTTP E59 needs an HTTP script launched by a Python test (agent C parity or a later row).
8. **Server reason list.** If A1 changes `REASONS` again, each new reason needs one `REASON_TEXT` line plus one EN and one KO line in `catalogs.mjs`, and one entry in the `AC3_REASONS` list in `tests/client/decisions-catalog.test.mjs`.
