# L1 contract gaps

Read-only examination of `contracts/L1-contract.md` against the brief and the code at `7f55b6d5` (coordinator branch) and `79efeaa4` (`integration/pilot-roadmap`, S28).
"S28:" before a path means the text of the S28 branch. Other line numbers are of the coordinator branch.
Short paths: `keyword` is `src/smi_ingestion/adapters/tiktok_keyword/__init__.py`, `history` is `src/smi_tasks/discovery/history.py`, `plans` is S28: `src/smi_tasks/plans/__init__.py`, `worker` is S28: `src/smi_tasks/worker.py`.
No database test ran. A probe of the collector and of the handle form ran with simulated replies.

## 1. Gaps

| Gap | Catalog class or 'new' | Concrete input | Expected output per brief or code (cite file:line) | Why reachable |
| --- | --- | --- | --- | --- |
| G1 | C8.5, C2.9 | E22 as written: `waiting-snapshot`, replies `ready` and row R only | The expected cell is wrong. The task of this file has an approved profile target and the nickname policy. With `profile_supplementation_authorized`, the worker sends a second POST for the nickname after the download, and it needs a third reply (S28: `tests/test_s27_legacy.py:65-78`: 3 calls after the restore). Without this authorization, step 2 is `stopped` with `profile_supplementation_authorization_required` and there is no POST (`plans:450-456`). E22 must name the worker configuration. For the authorized worker: "no second POST to the posts dataset" | The recorded scope of the file has `profile_supplement` and `supplementation_policy`. |
| G2 | C4.2, C8.5 | E36: `git grep "ten seconds"` in `docs` after the change | The expected cell cannot be true. `docs/local-review.md:1369` (S28: 1379) has "transport reads have a limit of ten seconds", which is not about this route. The new text of the table "Documents" also says "ten seconds before a new download request", and it does not name v1. Limit the grep to the sentence "the delay is ten seconds", or list the two hits | The hits are in the repository and in the contract's own new text. |
| G3 | C6.5 | A v1 publication; the operator revokes its source observation; then an equal task T after the upgrade | `decision` `skip`, reason `prior_support_unavailable`, no request, `no_usable_update` (`history:80-88`; `worker:374-381`). AC2 says that the first equal task has the reason `retrieval_or_processing_context_changed` and the decision `retrieve`. The withdrawal check comes before the context check | `revoke` is an installed command, and retention can expire. |
| G4 | C6.5, C8.1 | E19 with one change: the third reply is row R with another `timestamp` (the provider's collection time) | `usable_update` with one new member, not `no_usable_update`. The content version includes `payload_hash` of the full reply (`src/smi_ingestion/support/reader.py:443-448`). E19 is correct only for a byte-equal reply. State this, or add the row | Brief §Facts: each real row has `timestamp`, so replies differ. |
| G5 | C8.4 | v1 maps a row with `profile_username` `"example"` and `account_id` `"example"`; then the same bytes come under v2 | One new member. Only the mapper key differs, and the key is in the content version (`support/reader.py:443-445`). E18 does not prove this effect: its v1 row and row R have different bytes, so E18 also publishes when the version stays v1. The risk flag "Upgrade effect" cites E18 for it | A creator can have a display name that equals the handle. |
| G6 | C3.3 | A `ready` progress reply with `Retry-After` `0`, empty text or a date; and with `60` | `0`, empty text and a date: `provider_operation_ambiguous`, no download, and the paid snapshot is lost to the task (`keyword:188-189` comes before the `ready` branch at 190). `60`: 0 s (`keyword:191`). AC5 says "A `ready` reply gives no delay", and E31 does not name the reply that has the header. The probe confirms these outputs | The provider or a proxy can send the header with status 200. |
| G7 | C6.4, C2.9 | E21 for a task with an approved profile target; the saved row has no `account_id` | The post is published. Step 2 is `stopped` with `approved_profile_not_discovered`, and no detail request is sent (`plans:584-594`). v1 would give the handle and select the step. E21 has no target, and E24 has no upgrade | The worker stops between two commits; the approved target is in the scope. |
| G8 | C4.4, C5.6 | `profile_username` null, `account_id` `"example"`; open the conversation evidence or the graph detail | The coverage has `profile_username` in `unavailable_fields` (E28), and the readers add each name to the unknown fields (S28: `src/smi_knowledge/queries/store.py:45-50`). The screens show "Account username" as not supplied (S28: `catalogs.mjs:2045`, `:3028`). The handle is known, so the text is false. In Korean, `graph.sourceField.handle` and `graph.sourceField.profile_username` have the same text (S28: `catalogs.mjs:8105`, `:8127`). §Interfaces says that no client file changes. State the decision: keep the text as a known limit, or change four texts | E3 admits a null display name, and the post is published. |
| G9 | C8.4 | E17 as written | AC2 names seven kinds of rows. E17 compares four tables. No row compares `discovery_history`, `ingestion_issues`, `knowledge_publication_support` and the plan of a v1 task. A write to these tables passes E17. Add the tables. The three files have rows in `discovery_history` and `knowledge_publication_support`; two files have a row in `ingestion_issues` | A wrong upgrade step can rewrite the saved mapper key in the history. |
| G10 | C5.1 | E26: the due occurrence of an active schedule after a changed capability entry (the near miss) | The occurrence is `refused` with `live_schedule_route_configuration_changed` (S28: `src/smi_tasks/store.py:248-261`; `tests/test_source_selection_live.py:219-227`). `source_capability_changed` occurs only for a task that is already in the queue (`worker:310-313`). The positive output of E26 is correct, but "no `source_capability_changed`" tests a code that a due occurrence cannot give | Each due occurrence passes admission before a worker reads it. |
| G11 | C2.9 | An active schedule with `daily_allowance` 1 that is already used; v1 published post `1234`; a second occurrence returns `1234` | Published under v2, disposition `known_refreshes`, `used` stays 1 (S28: `src/smi_tasks/schedules/allowance.py:76-85`). The risk flag "Upgrade effect" says this, but no row tests it | A daily schedule often returns the same post on the next day. |
| G12 | C8.5 | E35 on `docs/costs.md` and on `docs/adr/0014-…` | E35 requires "does not have the old text". The new text for `docs/costs.md` is "The same rule, and: …", so the old sentence stays. The ADR row is "No change". Two other rows have no old text or a rule in place of a text. E35 fails for these rows, or a test cannot read it. Give each row its literal old text, or "stays" | The row E35 covers "each row of the table". |

## 2. Rows that are correct at the code

- **E1 to E4, E8 to E12**: correct with the change of AC1. The probe shows that the handle form accepts 64 times `a` and `a.b_1`. A `handle` with no value gives `not_returned`, as `keyword:298` does now.
- **E5, E6, E7**: conflict. The probe of the form refuses the empty text, `"example\n"`, `" example"`, `"@example"`, 65 times `a`, the CJK text and the full-width text. The quarantine gives `failed_records` 1 (`worker:256`).
- **E13**: conflict, because `fullmatch` covers the full URL (`keyword:290`).
- **E14**: `invalid_discovery_metric` (`keyword:308-309`). The check comes after the handle check.
- **E15**: the scope check comes first (`keyword:279-280`), and the counts are 0.
- **E16**: a reply that reaches 65536 bytes is ambiguous (`keyword:148`, `:156-157`).
- **E17**: the output is correct for its four tables. `restore` runs the migration, and the index rebuild changes only rows with another `retrieval_version` (S28: `src/smi_ingestion/retrieval/lifecycle.py:41-53`). The recorded `content_version` values are not null, so a read writes none. See G9.
- **E18**: the reason is correct (`history:93-94`), and `publications.unpublished` gives one member. The v1 derivation stays active, because `canonical.py:102-105` changes only derivations of the same observation. See G3 and G5.
- **E19**: correct for a byte-equal reply. Task T has no discovery policy, so the reason is `freshness_policy_unconfigured` (`history:95-96`). See G4.
- **E20**: the runner maps only `pending` observations (`runner.py:196`). The CLI `replay` uses a registry that does not have this route (`adapters/registry.py:32-37`).
- **E21**: correct for a task with no approved target. `decide` returns the saved decision and writes no row (`history:57-59`), and the pending observation is mapped before a request (`runner.py:196-200`). See G7.
- **E22**: the key v2 and the one download are correct. The rest is G1.
- **E23, E24**: correct (`plans:587-594`, `:688`). Only a step reason `source_failure` changes the outcome (`worker:433-434`).
- **E25**: correct. `plans:584-589` compares the text with the letter case, and the approval accepts `@Example` (S28: `supplementation/policy.py:42-46`).
- **E26**: the digest literal equals `BASELINE_DIGESTS`, and the saved authority holds no mapper key. See G10.
- **E27, E28**: correct. `profile_username` stays in the list at `keyword:220-222`, and the missing handle comes from `runner.py:90-96`.
- **E29, E30**: correct with the change. The due check accepts the equal time (`keyword:114`).
- **E31**: correct for the 202 reply of the start, for `starting` or `running`, and for a 202 reply of the download. See G6.
- **E32**: correct. The saved time of the file is its `clock` plus 10 s, and `require_due` uses the saved value.
- **E33, E34**: correct. The limit check comes before the due check and before the collector (`runner.py:210-214`). A complete reply ends the loop before the limit check (`runner.py:276-278`).
- **Table "Existing tests that change"**: 257 bytes against 225 bytes for the row of `post()`, so 1048351 becomes 1048319, in eight places.

## 3. Texts with two readings

- **AC5, "A valid `Retry-After` … is used without a change" and "A `ready` reply gives no delay"**: for `ready` with `60`, the first sentence gives 60 s and the second gives 0 s. The code gives 0 s. Say that the first sentence is for the 202 replies, `starting` and `running`.
- **AC5 and E33, "ends with `failure`"**: the task does not end at the last reply. After the third reply it is `waiting` with `provider_pending`. The next run of the worker ends it. "One more run" in E33 is then run 4 (it ends the task) or run 5 (it sends nothing). Name the count of runs.
- **AC2, "The first task after the upgrade"**: this can be the first submitted task or the first decided task. A task that has a history row from before the upgrade keeps its v1 context. A task that was only in the queue gets the v2 context.
- **E17, "equal before and after"**: `restore` in `tests/s27_legacy.py` inserts the rows and runs the migration in one call. A test that reads the tables after `restore` does not see the state before the migration. "Before" must be the rows of the JSON file.
- **E21, "with v1"**: no file of `tests/fixtures/s27` has a broad observation with no derivation. The test must make the state. Say how the history row gets the key v1 (a changed class version in the first run, or an SQL edit).
- **AC4, the second item**: the list does not have `share_count`, `post_type` and `profile_url`, but "Out of scope" names the share count. E27 closes the set of fields. Use one list.
- **Line numbers of the documents**: the contract has `docs/source-integrations.md:119` and `:136`. On the S28 branch these lines are 122 and 139. Use the text as the key.

## 4. Lists that are not complete

**Documents** (lines of the S28 branch). The table does not name these sentences:

| File and line | Installed text | Why it changes |
| --- | --- | --- |
| `docs/tasks.md:546` | "A download 202 keeps the same pending GET phase and delay." | The delay changes from 30 s to 10 s. The same claim is in `docs/source-integrations.md:132` ("its retry delay") |
| `docs/data-model.md:1786` | "`discovery_history.retrieval_context` keeps the actual live mapper key" | False for E21, E22 and E32: the history has v1 and the derivation has v2. This is the mapper key at the decision |
| `docs/source-integrations.md:147` | "The existing exact history of queries and context records the actual mapper and processing revision." | The same exception |
| `docs/source-integrations.md:97`, `:100`, `:175` | "Get a bounded live verification …", "Its measured live behavior … stay unverified", "**unmet external runtime prerequisites**: an actual credential, … and a bounded live receipt" | The new text of line 122 reports a live probe. Each sentence needs the same fact, or the words that keep it true (no receipt of v2) |
| `docs/tasks.md:605` | "These items stay unmet runtime prerequisites: actual credentials, … a separately authorized live receipt." | The same reason |
| `docs/user-guide.md:1628` | "The actual requests, usable fields, final charges and live language quality are still not verified here." | The brief (§Facts) reports the requests and the fields of the probe. The charges and the language quality stay unknown |

`src/smi_tasks/discovery/AGENTS.md:7` and `:11` say "actual mapper software". They are true for the decision, so an edit is not necessary.

**Client files**: §Interfaces says "no client file". This is correct only if G8 keeps the installed texts (`catalogs.mjs`, `conversation.sourceField.profile_username` and `graph.sourceField.profile_username`, EN and KO).

**Existing tests**: the trace found no missing test file.
- Each use of `post(profile_username=…)` is in the table, and so is each wait of 10 s or 20 s that a delay of 30 s breaks.
- `tests/test_s27_legacy.py:71` waits 20 s, but the saved time of its file is 10 s, so it needs no edit.
- The other byte limits (`test_supplementation.py:250`, `test_s27_plans.py:166` and `:186`, `test_s28_plans.py:135`) use the length of `post()`.
- `tests/fixtures/s27/make_legacy.py` also imports `post()`. It refuses to run on other product code, so it needs no edit.
- No test pins the changed sentences of the documents.
