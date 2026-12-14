# S14 L1 findings

Head `e4df64e208c4157cf53d07d525dbba5fc588088b`; base `7cc96c9efbeb1ce9b158e8fead289be231c24490`. Read the authorized spec, contract, constraints, neutral handoff, decided list, staged check record/full-suite log, REVIEW.md, edge-case catalog and L1 lens. Source remained clean and read-only.

Below, `OUT=/Users/makinarocks/smi-h2/outputs/review/4bb8efe87d0d44febe58b954c749ae5c/dispatches/S14-r1-review` and `SRC=/Users/makinarocks/smi-h2/sources/review/4bb8efe87d0d44febe58b954c749ae5c/tree`.

The focused database command was:

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -c "$SRC/pyproject.toml" -o pythonpath="$SRC/tests" -o addopts='' -p no:cacheprovider -s -q --basetemp="$OUT/l1/tmp2" "$OUT/l1/test_l1_probes.py"
```

## S14-R1-L1-1 — Concurrent tool requests bind one identity to two campaigns

- **Class:** spec-intent; C6 behaviour-change / C8 test-gap.
- **Severity:** MAJOR.
- **Location:** `src/smi_review/tools/__init__.py:256` and `:259`.
- **Expected:** S14-G5, AC11 and the tool-request-identity definition bind a request ID to exact command inputs, target included. A changed target conflicts and creates no second shortlist/admission. E69 checks sequential reuse.
- **Actual:** `request_records` is a preflight outside the owner mutation. The owner locks and deduplicates per campaign. Two calls for different campaigns can both observe no record, then both generate a revision using the same `tool:campaign.recommend:<request_id>`.
- **Input classification:** Real. Both campaigns, briefs, comparisons and shortlist revisions come from installed public producers. A barrier only chooses a possible scheduling order after both real preflight reads; it does not forge an owner result or install records with SQL.
- **Reproduction:** `l1/test_l1_probes.py::test_concurrent_campaign_request_target`, through the command above under the lead's exclusive DB grant. Managed run `review-20261214112512-29613` printed:

```text
campaign 0 isError: False status: generated error: None
campaign 1 isError: False status: generated error: None
shortlists with same tool request: 2
```

- **All instances found:** The cross-campaign binding of `campaign.recommend`. The enrichment proposal/submission owners have workspace/request locks; this specific race is in the campaign adapter preflight. New evidence beyond E69 is simultaneous valid target reuse, rather than sequential reuse.

## S14-R1-L1-2 — The display schema rejects valid owner values

- **Class:** spec-intent; C8 fixture-realism / test-gap.
- **Severity:** MAJOR.
- **Locations:** `src/smi_review/static/client/catalogs.mjs:3101` (`scope_version: COUNT`), `:3086` and `:3125` (scalar-only finding `VALUE`). Consumers: `research.mjs:279`, `workspace.mjs:497`.
- **Expected:** AC2/AC14 require the saved scope version to show in the scope review. AC4 requires the inspector to expose the governed findings/values returned by `KnowledgeAssistant.read`. The spec's UI section requires exact scope/version and evidence before approval. Correct owner values should not be labelled damaged.
- **Actual, instance 1:** `save_proposal` stores string scope version `assistant-offline-v1` (`src/smi_tasks/store.py:324`), which AR2 returns unchanged. The client declares it a count and displays the unreadable text for every real saved proposal. The existing client fixture (`tests/client/research.test.mjs:47`) instead uses integer `1`.
- **Actual, instance 2:** A valid observed `author_account` assertion has an object value (the external account key). A normal assistant relevance selection can select that exact support. AR5 returns the governed object, but `VALUE` accepts only string/number/boolean, so the inspector hides its contents behind the unreadable text. The client fixture uses a string value.
- **Input classification:** Real. The first Node probe consumes a complete AR2 envelope captured from the actual route. The object comes from F12's real ingestion/canonical/publication producers and a saved assistant answer, with simulated model I/O and valid trusted bounds. No SQL tamper.
- **Reproduction, scope version:** The first DB probe above prints:

```text
real AR2 scope_version: assistant-offline-v1
```

It saves that complete envelope in `l1/actual-ar2.json`. Then `node "$OUT/l1/scope-version.mjs"` mounts the production screen with that envelope and prints:

```text
en: Scope version: This value cannot be read.
ko: 범위 버전: 이 값을 읽을 수 없습니다.
```

- **Reproduction, governed object:** Run `l1/test_l1_probes.py::test_object_evidence_value` with the same managed command, `--basetemp="$OUT/l1/tmp4"` and the isolated test selector. Managed run `review-20261214112709-31797` passed and printed:

```text
object answer: succeeded None findings: 1 gap: stale_published_information
object AC1: 200 None
AR5: 200 governed value: {'kind': 'account', 'platform': 'tiktok', 'namespace': 'public', 'native_id': 'a1-creator'}
```

`node "$OUT/l1/structured-value.mjs"` calls the identical finding display function/path used by the inspector, with that value:

```text
en: This value cannot be read.
ko: 이 값을 읽을 수 없습니다.
```

- **All instances found:** AR2 `scope_version`, and AR5 `findings[].value` for object-valued public-owner assertions. Both are producer/schema type mismatches in the one A1 schema. Other inspected scalar/count leaves matched their producer types.

## S14-R1-L1-3 — The proposal list never revalidates

- **Class:** spec-intent; C6 behaviour-change / test-gap.
- **Severity:** MAJOR.
- **Location:** `src/smi_review/static/client/research.mjs:234` (`openList`, lines 225–260).
- **Expected:** AC14 says open A1 views revalidate through the shared S04 freshness utility. `docs/local-review.md`, “A1 screen”, repeats that rule. An open list must pick up later approvals/submissions/new revisions.
- **Actual:** `openList` calls `api.read` only on entry or a next-page click and never registers `freshness.open`. Focus, navigation and periodic freshness events cannot refresh it. Its approval state and task links remain stale until reload. The other A1 views use `openRead`; the list is omitted. The AR1 client test only checks initial rows and cursor paging.
- **Input classification:** Real. Open `/proposals`, approve in another view/tab, then focus the list. The probe mounts the production module with the installed DOM fixture and real freshness controller; its AR1 fields are normal public-producer values.
- **Reproduction:** `node "$OUT/l1/list-freshness.mjs"`. Literal output after changing the server's approval state, dispatching focus and advancing the shared clock 60 seconds:

```text
initial: 1 Approval state: No approval yet
after server approval + focus + 60s: 1 Approval state: No approval yet
```

- **All instances found:** Every displayed AR1 list page. Proposal detail, enrichment context, journey detail and scope-review inspector register shared freshness views.

## S14-R1-L1-4 — Changed bodies lose the saved-request conflict

- **Class:** spec-intent; C6 behaviour-change / test-gap.
- **Severity:** MINOR.
- **Locations:** `src/smi_tasks/store.py:433`, `:483`–`:489`.
- **Expected:** AC5 requires a changed body under an existing request ID to return the command's request-conflict reason (`approval_request_conflict` / `task_request_conflict`). The added check-order text in `docs/tasks.md` and `docs/local-review.md` says saved-request comparison precedes new-work digest/approval checks. AC11 binds every tool-command input to the request identity.
- **Actual:** AC2 checks the proposal digest before comparing the saved approval request. AC3 loads `by_request` but checks approval existence/digest before comparing its request digest. A changed-digest replay gets `proposal_scope_conflict`; another approval UUID gets `proposal_approval_required`. Thus the response describes a new-work refusal instead of the saved request's body conflict. No extra rows were written.
- **Input classification:** Real. Public parsers admit these strings/UUIDs; changed-body retries are explicit contract inputs. All saved records come from public operations.
- **Reproduction:** `l1/test_l1_probes.py::test_changed_body_replays`, managed run `review-20261214112512-29613`, command above:

```text
AC2 changed digest 409 ('conflict', 'proposal_scope_conflict')
AC3 changed digest 409 ('conflict', 'proposal_scope_conflict')
AC3 changed approval 409 ('conflict', 'proposal_approval_required')
rows unchanged: True
tool changed scope_digest {'code': 'conflict', 'reason': 'proposal_scope_conflict'}
tool changed approval_id {'code': 'conflict', 'reason': 'proposal_approval_required'}
```

- **All instances found:** AC2/AC3 for supplied and journey proposals (shared task-owner branches), plus tool `enrichment.submit` (same submission owner). The reproduction exercises journey AC2/AC3 and the tool on a non-synthetic journey. AC1 compares its saved digest before current-state checks.

## Checks, failed probes and limits

- `node --test tests/client/research.test.mjs`: **17 passed, 0 failed**. Independent probes cover inputs those tests miss.
- Managed run `review-20261214112439-28418`: collection error because the wrapper sanitizes inherited `PYTHONPATH`; no probe body ran. Corrected with explicit pytest config/import paths.
- Run `review-20261214112512-29613`: **2 passed, 1 failed**. Successful probes supply findings 1/4 and actual AR2 data. The extra object probe failed in the probe itself: its assistant had a small model-request budget and the wrong requester for this app.
- Isolated run `review-20261214112616-30872` repeated that fixture failure and printed the blocked status. Corrected to valid larger trusted model bounds, one member and the actual app requester. Run `review-20261214112709-31797`: **1 passed**, supplying the AR5 evidence.
- First structured-value Node probe supplied the display helper's wrong path shape and failed. Corrected to the identical finding-schema call used by the inspector; final literal output is above.
- Managed pytest emitted `Unknown config option: cache_dir`: the wrapper adds this override while the probe disables the cache provider. This is probe configuration, not a product finding.
- No full-suite rerun, live provider call or human browser checklist. All DB commands used the specified managed wrapper after the lead's exclusive grant. No DB process remains; slot released. Final `git status --short` was empty.
