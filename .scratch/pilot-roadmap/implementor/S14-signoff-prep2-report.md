# S14 sign-off preparation 2 report

## Context

- **Ticket:** `S14-signoff-prep2`. It fixes the four weak edited assertions that `S14-signoff-prep-report.md` flagged ("Base assertions removed, weakened or made empty", flags 1–4), then builds the approval commit again for the new head.
- **Product code:** did not change. Each mutation below was applied for one run only, then reverted with `git checkout` of the product file. `git status` showed no product file after each revert.
- **Start:** the tree was clean. `git merge --ff-only coord/pilot-roadmap` moved `2ed14c9` to `d790449`. A fast-forward was possible, so no merge commit was made.
- **Test commit:** `e85f2c86f62ab32f766aae2956179e50d8e44fc2`, `test(s14): stronger approved test lines and markup-as-text test`.
- **Lessons applied** (control checkout `harness/playbook/implementor.jsonl`; IMPLEM-001…023 are active, except retired 005, 006 and 012, and there is no newer lesson):
  - IMPLEM-022: every new assertion takes its expected value from the server or the product. The sources are the inbox route of the real server, the real reply and the stored state, and the client's `routeDescriptionKey` applied to the real AR2 data. No value comes from the test's own data. Each assertion fails under a temporary mutation of its fact.
  - IMPLEM-007: real commands only. The guard ran against a synthetic clone with no stubs, and every figure below comes from those logs.
  - IMPLEM-003: shared entry points. The Python runs used `dbtest_lock.sh --managed`.
  - IMPLEM-010: the worktree branch and the real trust store did not change. I made the approval commit with plumbing and a temporary index file in the session scratchpad.
- **Evidence directory:** `S14-signoff-prep2-evidence/`. It holds:
  - `build_manifest.py` and `synthetic_verify.sh`, copied from `S14-signoff-prep-evidence/` (the verification script differs only in the branch name and the scratchpad label);
  - `guard-head.log`;
  - `check_approvals.json`;
  - `synthetic-verification.log`.

## Step 0: the four fixes

All edits are on the flagged lines or on the import line of the same file, inside the approved ranges:

- `test_assistant_enrichment.py` 77–109 (Q5/Q5b);
- `test_tasks.py` 649–690 (Q5b);
- `test_keyword_discovery.py` 6–11 and 105–116 (Q5);
- `test_live_discovery.py` 7 and 241–243 (Q5).

No line moved: each fix replaces a line in place. The guard list at the new head is identical, line for line, to the list at `65b6e5f` (see "Guard at the head").

Two other files changed:

- `tests/a1_support.py` has the new helper `selected_route_description`.
- `tests/client/research.test.mjs` has the new test.

Both files are new since the base `7cc96c9`, so the guard does not monitor them as existing tests, and they are not in the manifest.

### Fix 1: `tests/test_assistant_enrichment.py` 104 (flag 4)

- **Base (7cc96c9, line 96):** `'Usable update completed.' in page and '/inbox/' in page and 'Ask again' in page`
- **Old (65b6e5f):** `page['completion']['outcome'] == 'usable_update' and page['completion']['event_id'] and page['later_question_href'] == '/knowledge/questions'`
- **New:** `page['completion']['outcome'] == 'usable_update' and request(url, path=f"/inbox/{page['completion']['event_id']}")[0] == 200 and page['later_question_href'] == '/knowledge/questions'`
- **Server fact:** the `event_id` that AR4 returns opens the completion page `/inbox/<event_id>` of the same server (`ReviewApp`, `inbox_views.detail(CompletionInbox.read(...))`). This replaces the `/inbox/` link of the base page.
- **Mutation P1:** AR4 returns a fixed unknown event ID (`research_reads.py` line 306, `'event_id': '00000000-0000-4000-8000-000000000000'`).
  - Result: **fails at `tests/test_assistant_enrichment.py:104`**, `404 == 200`.
  - Run `implementor-20261214195601-99346`.

### Fix 2: `tests/test_tasks.py` 665 (flag 1)

- **Base (line 661):** `'actor_id' not in trusted`. Here `trusted` was the form that the server rendered again.
- **Old:** `'actor_id' not in trusted['payload']`. This checked only the test's own dict.
- **New:** `'forged' not in json.dumps(page) + json.dumps(stored) + json.dumps(tasks.read_proposal(saved['proposal_id'], HUMAN), default=str)`
- **Server fact:** the forged actor value `'forged'` (body `actor_id: 'forged'`) is not returned and not stored. The three checked sources are:
  - the refusal reply;
  - the AR2 read after the refusal;
  - the owner read of the proposal, which includes its approval.

  Line 666 (`'<forged>'` not in the reply) stays unchanged.
- **Mutation P2:** the identity-key refusal in `api/contracts.parse_json` echoes the forged value: `raise ApiFault(detail={'reason': item.get('actor_id')})`.
  - Result: **fails at `tests/test_tasks.py:665`**, `'forged' is contained here: reason": "forged"`.
  - Run `implementor-20261214195731-293`.
- **Two earlier attempts at P2 did not reach line 665.** I record them because they show where the refusal happens:
  1. An echo in `research_reads._body` (run `implementor-20261214195601-99346`). The test passed, because `parse_json` refuses the identity key `actor_id` before the route parser runs. I confirmed this with a temporary traceback log in `router.handle` (one run; reverted).
  2. An echo under a new detail key `rejected` (run `implementor-20261214195717-118`). The test passed, because `ApiFault` allows only the closed `DETAIL_KEYS`. The `ValueError` it raises becomes a plain `invalid_request`.
- **Limit:** the "not stored" part cannot fail alone. Any mutation that stores the forged value must first accept the request, so lines 661–664 (400, `invalid_request` in the request phase, AR2 unchanged) fail first.

### Fix 3: `tests/test_keyword_discovery.py` 106 and 108, `tests/test_live_discovery.py` 242–243 (flag 3)

- **Base:** the page text held `literal-caption-subject-time-v1` and did not hold `does not perform query discovery` (keyword discovery). For live discovery it held `brightdata-keyword-caption-time-v1` and did not hold `pinned synthetic response`.
- **Old:** `route_description('en', 'keywordUnranked')` and `route_description('en', 'live')`. Here the test named the catalog key itself.
- **New:** `selected_route_description('en', review)` and `selected_route_description('en', detail)`. The two imports (keyword line 10, live line 7) import the new helper instead of `route_description`.
  - `tests/a1_support.selected_route_description(locale, review)` returns `route_description(locale, node_json('c.routeDescriptionKey(<AR2 data>)'))`.
  - So the product selection of the client (`catalogs.mjs`) picks the key from the real AR2 data, as step 0 of S14-signoff-prep did in `test_source_capability_docs.py`.
- **Mutation P3a and P4a, the selection (run `implementor-20261214195738-482`):**
  - `routeDescriptionKey` maps `offline-keyword-json` to `fixture` and `brightdata-tiktok-keyword` to `unknown`.
  - Result: **fails at `tests/test_keyword_discovery.py:106`** (the selected text is the fixture text) and **at `tests/test_live_discovery.py:242`** (the selected text is the unknown-route text).
- **Mutation P3b and P4b, the selected text (run `implementor-20261214195742-615`):**
  - The EN text `keywordUnranked` gets "It does not perform query discovery.", and the EN text `live` gets "A pinned synthetic response."
  - Result: **fails at `tests/test_keyword_discovery.py:108`** and **at `tests/test_live_discovery.py:243`**.
- **Limit:** in this keyword test both keyword texts hold the method and lack "does not perform query discovery". So a selection that ignores the selection policy (ranked instead of unranked) does not fail here. That case is covered by `tests/test_source_capability_docs.py` 183–188 (mutation M5 of S14-signoff-prep) and by `tests/client/research.test.mjs` ("the scope review shows the route description of its route and selection policy").

### Fix 4: `tests/test_tasks.py` 534 (flag 2): kept, plus a new Node test

- **Line 534 is unchanged:** `'<script>Fill missing knowledge</script>' not in request(url, path=proposal_path)[2]`.
- **New test:** `tests/client/research.test.mjs` line 826, `a purpose that holds markup shows as text on the scope review, the list and the follow-up, never as elements`. It is a new test function, and no existing assertion changed.
  - The purpose is `<script>Fill missing knowledge</script><b>bold</b>`, in EN and KO, on three screens:
    - the AR2 scope review (`[data-field="purpose"]`);
    - the AR1 list row (`[data-field="purpose"]`);
    - the AR4 follow-up `pending_scope`.
  - For each, the field text is exactly `<label>: <markup>`: not escaped again and not stripped (lines 833 and 837).
  - No `SCRIPT` or `B` element exists in the document (lines 834 and 838).
- **Mutation N1:** the `template` case of `catalogs.mjs` (the purpose kind) shows stored text with `<` and `>` escaped.
  - Result: **fails at `research.test.mjs:833`**, actual `Purpose: &lt;script&gt;…`.
- **Mutation N2:** `research.mjs` `fieldLine` appends an element named by the leading tag of a string field value.
  - Result: **fails at `research.test.mjs:834`**, actual `['SCRIPT']`.

### Checks after the revert (head `e85f2c8`)

| Check | Result |
|---|---|
| Python: `tests/test_assistant_enrichment.py tests/test_tasks.py tests/test_keyword_discovery.py tests/test_live_discovery.py`, under the lock, run `implementor-20261214195754-843` | exit 0: 105 passed, 0 failed, 0 errors, 0 skipped; 95.34 s (wall 97 s) |
| `node --test tests/client/*.test.mjs` | exit 0: 161 passed, 0 failed, 0 cancelled, 0 skipped (160 before, plus the new test) |
| `uv run --locked ruff check src tests tools` | exit 0, All checks passed |

`.hypothesis` was absent after the runs.

## Guard at the head

`uv run --locked python tools/check_test_integrity.py --repo <synthetic clone> --base 7cc96c9efbeb1ce9b158e8fead289be231c24490 --head e85f2c86f62ab32f766aae2956179e50d8e44fc2`, with no trust context:

- exit 1;
- 106 diagnostics: 70 ASSERTION_CHANGE, 26 TEST_CHANGE, 7 PROTECTED_CHANGE, 2 EXCEPTION_GUARD_CHANGE and 1 PARAMETER_CHANGE;
- the full output is `S14-signoff-prep2-evidence/guard-head.log`.

The diagnostic lines are byte-identical to `S14-signoff-prep-evidence/guard-head.log` at `65b6e5f`; only the `comparison` header line differs. The new assertions replace the flagged lines in place, so the guard reports the same lines and rules.

## Approval commit

- **Branch:** `approval/S14-signoff-2026-12-14b`. It is local only and not pushed, and it did not exist before. The old branch `approval/S14-signoff-2026-12-14` (`89d1e15`) is kept.
- **Commit:** `9c395bee6e90f04053d8cc8fea33381291ce24b8`, `approval(S14): request exact protected-path and approved test-change sign-off`.
- **Parent:** `e85f2c86f62ab32f766aae2956179e50d8e44fc2`.
  - `git diff --name-status <parent> 9c395be` gives only `A tools/check_approvals.json` (mode `100644`).
  - The file is absent at the base as well.
- **How it was made**, as in S14-signoff-prep:
  1. `git read-tree e85f2c8` into a temporary `GIT_INDEX_FILE` in the scratchpad.
  2. `git hash-object -w` for the manifest.
  3. `git update-index --add --cacheinfo 100644,<oid>,tools/check_approvals.json`.
  4. `git write-tree`.
  5. `git commit-tree -p e85f2c8`.
  6. `git update-ref refs/heads/approval/S14-signoff-2026-12-14b <commit> ""` (create only).

  The worktree branch stayed `integration/pilot-roadmap`.

## Manifest

- **SHA-256 of the blob bytes:** `f2219d3863de748b4f762b6e82cf76ea9c2c7aab0bf76ac70ab07e0bc045e198`.
  - I checked it again with `git cat-file blob 9c395be:tools/check_approvals.json | shasum -a 256`.
  - `cmp` shows that the blob is byte-identical to the built file. A copy is `S14-signoff-prep2-evidence/check_approvals.json`.
- **Schema:** `schema_version: 1` and one approval: `ticket: "S14"`, `base_sha: "7cc96c9efbeb1ce9b158e8fead289be231c24490"`, 19 path entries, no wildcards.
- **Sources:** paths and rules come from the guard log, and hashes and modes from the Git objects of the base and of `e85f2c8`. Command: `python3 build_manifest.py . <base> <head> guard-head.log <out>`.
- **Independent check:** I recomputed every before and after hash with `git show <rev>:<path>` and SHA-256: 19 paths, 0 mismatches.
- **Change from the S14-signoff-prep manifest (`8dfec3df…`):** only four `after_sha256` values differ. The paths, rules, modes and before hashes are the same. The old entry therefore no longer matches this head.

| Path | old after SHA-256 | new after SHA-256 |
|---|---|---|
| `tests/test_assistant_enrichment.py` | `8a100e77…b779` | `e226b3d6353d88f9627688704be93f81f499053919918825425f1943739b6d0f` |
| `tests/test_keyword_discovery.py` | `ab288a85…4355` | `d52de678c2887203f4be288ba6c7a40098b3f73c4c711327561b9de827ce8831` |
| `tests/test_live_discovery.py` | `b7503e4f…9d5d` | `4ebe066a3861c73c6947b1ac4bcfd773f4f3e92e94e22baba1c1e7637ae5042d` |
| `tests/test_tasks.py` | `1a30c274…3136` | `ef02cd5c6d1b7cd98dd7b3c00135322cedd4638e636b754cf77457f739fea4f3` |

## Covered paths (rule counts from the guard log)

| Path | Rules (count) |
|---|---|
| `src/smi_review/AGENTS.md` | PROTECTED_CHANGE (1) |
| `src/smi_review/api/AGENTS.md` | PROTECTED_CHANGE (1) |
| `src/smi_review/static/client/AGENTS.md` | PROTECTED_CHANGE (1) |
| `src/smi_review/tools/AGENTS.md` | PROTECTED_CHANGE (1); new file, before null |
| `src/smi_review/tools/CLAUDE.md` | PROTECTED_CHANGE (1); new symlink `120000` → `AGENTS.md`, before null |
| `src/smi_tasks/AGENTS.md` | PROTECTED_CHANGE (1) |
| `src/smi_tasks/assistant/AGENTS.md` | PROTECTED_CHANGE (1) |
| `tests/test_assistant_enrichment.py` | ASSERTION_CHANGE (24), TEST_CHANGE (9) |
| `tests/test_campaign_coverage.py` | EXCEPTION_GUARD_CHANGE (1), TEST_CHANGE (1) |
| `tests/test_decisions_commands.py` | ASSERTION_CHANGE (2), TEST_CHANGE (1) |
| `tests/test_keyword_discovery.py` | ASSERTION_CHANGE (5), TEST_CHANGE (2) |
| `tests/test_live_discovery.py` | ASSERTION_CHANGE (2), TEST_CHANGE (1) |
| `tests/test_source_capabilities.py` | PARAMETER_CHANGE (1), TEST_CHANGE (1) |
| `tests/test_source_capability_docs.py` | TEST_CHANGE (1) |
| `tests/test_supplementation.py` | ASSERTION_CHANGE (2), TEST_CHANGE (2) |
| `tests/test_task_callers.py` | TEST_CHANGE (1) |
| `tests/test_task_reads_http.py` | ASSERTION_CHANGE (2), TEST_CHANGE (1) |
| `tests/test_task_retirement.py` | ASSERTION_CHANGE (1), TEST_CHANGE (1) |
| `tests/test_tasks.py` | ASSERTION_CHANGE (32), EXCEPTION_GUARD_CHANGE (1), TEST_CHANGE (5) |

The decision for each test change is in `S14-signoff-prep-report.md`, "Test changes by decision". This task adds no decision: the four fixes are inside ranges that are already approved.

## Exact JSON trust entry (for the owner; not installed)

```json
{"approval_commit": "9c395bee6e90f04053d8cc8fea33381291ce24b8", "manifest_sha256": "f2219d3863de748b4f762b6e82cf76ea9c2c7aab0bf76ac70ab07e0bc045e198", "decision_id": "S14-signoff-2026-12-14"}
```

## Synthetic verification

`S14-signoff-prep2-evidence/synthetic_verify.sh <worktree> <scratchpad>/s14sp2 e85f2c8… 9c395be… f2219d38…`:

- it clones the repository into the scratchpad;
- it refuses to run when the clone's git-common-dir is the real one or lies outside the scratchpad;
- it writes `h1-trust/context.json` only in the clone.

The full log is `S14-signoff-prep2-evidence/synthetic-verification.log`.

| Case | Synthetic context | Exit | Diagnostics |
|---|---|---|---|
| 1 | absent | 1 | 106 |
| 2 | the entry above, `revoked: []` | 0 | 0 |
| 3 | the same entry, `revoked: ["S14-signoff-2026-12-14"]` | 1 | 106 |

## What I did not do

- **The real trust store:** I did not open, create or write the real `<git-common-dir>/h1-trust/`. One `test -e` on its path (a stat, no read) showed that it exists. No guard run read it, because every guard run used the synthetic clone.
- **Other tools:** I ran no `check_record.py` and no holdout tests.
- **Pushing:** I pushed nothing.
- **Approval:** I approved nothing.
