# S10 review round 1 — hunt L2 (hostile input)

Review head: worktree at `27e777f` (contains code head `a44155c19661`). Base: `8761748e049098b66ea1279e871ea9cefd6d027e`.
Probe environment: Python 3.12.12 through the managed review wrapper. All probe files and logs are in
`/Users/makinarocks/smi-h2/outputs/review/5a70a63bba814086b21a1546aeecdede/dispatches/S10-r1-review/work-L2/`.

Findings: 3 (0 BLOCKER, 0 MAJOR, 3 MINOR). Potential risks: 3.

---

## Findings

### S10-R1-L2-1 — Human text in lists and under exempt key names is never cut; the same size that is cut in `objective` gives 500 in `platforms`

- Class tag: hostile-input (C3.6, very large input)
- Severity: MINOR (rare reachable input; the input class is covered by the contract, rows R67(b) and R102)
- Input: REAL. The legacy brief form (`POST /campaigns`, parser `smi_review.app.brief_from_form`, `src/smi_review/app.py:72` and `:63-69`) takes `platforms` and `known_accounts` as free text with no length rule other than the 1 MiB form bound. `Brief.validate` (`src/smi_campaigns/contracts.py:80-90`) requires only non-empty text.
- File:line: `src/smi_review/workspace.py:42-43` (a string directly inside a list is returned unchanged), `:49-50` with `:29-32` (keys in `_EXEMPT` and keys that end in `_id` are never cut, whatever the value is).
- Expected:
  - S10-M1: "Cut every source and human text value at 500 characters in the index and at 2,000 characters in the detail and inspector reads, give each object with a cut value a truncated-fields list".
  - Contract, Definitions, Excerpt bound: "every source and human text value ... that an S10 read returns is cut".
  - Contract R67(b): a detail with 3 brief revisions that hold 400 KB human values returns 200 with each value cut to 2,000 characters.
  - `docs/local-review.md:521`: "Each source or human text value is cut ... at 2,000 characters in the detail and the inspector".
- Actual: the detail read returns `document.platforms[]`, `document.known_accounts[].namespace`, `.native_id` and `.platform` in full, with no `truncated_fields` entry. Three brief revisions with one 400 KB platform name each give 500 `response_too_large`, so the campaign detail cannot be opened in the new workspace. The control with the same size in `objective` gives 200.
- Reproduction: `work-L2/test_probe_l2.py::test_t1_human_text_outside_the_cut` (real form parser, `CampaignStore.start` / `revise_brief`, real PostgreSQL, `GET /api/v1/campaigns/{id}` through `ReviewApp.api.handle`).
  Command (from the source tree):
  `dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests uv run --locked pytest -c pyproject.toml --rootdir . -p conftest -p no:cacheprovider -q -s <work-L2>/test_probe_l2.py`
  Literal output (`work-L2/probe_db1.stdout.log`):
  ```
  PROBE T1 detail 3000-char platform: status=200 kind=read state=source_free error=None
  PROBE T1 document lengths: {"objective": 2000, "platforms": ["tiktok", 2400], "known_accounts": [{"kind": "account", "platform": "tiktok", "namespace": 3000, "native_id": 3000}], "truncated_fields": ["objective"]}
  PROBE T1 detail 3 revisions x 400KB platform: status=500 kind=error state=source_free error={'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure'}
  PROBE T1 control: 3 revisions x 400KB objective (R67b): status=200 kind=read state=source_free error=None
  ```
  (The platform value is 2,400 code points of mixed Hangul and emoji; the objective in the same document is cut to 2,000.)
- Relation to the decided list: the known limit S10-M1 covers a response that is "still over 1 MiB after the value cuts". Here the cut is not applied to the value. That is the new evidence.
- All instances of the class found:
  1. `briefs[].document.platforms[]` — string in a list (REAL, reproduced above).
  2. `briefs[].document.known_accounts[].namespace` and `.platform` — exempt key names (REAL, reproduced above).
  3. `briefs[].document.known_accounts[].native_id` — `_id` suffix (REAL, reproduced above). This value is an identity by name, but the form accepts any token.
  4. `derived.judgments[].reason` in the inspector — exempt key name `reason` (SYNTHETIC: installed producers write a fixed short text). Output: `PROBE T3 reason length 5000 truncated_fields None`.
  5. `criteria[].kind` and `criteria[].id` — exempt names (function level only; `kind` is limited by `Criterion.validate` on real input). Output in `work-L2/probe_nodb.stdout.log`: `'criteria': [{'id': 3000, 'label': 2000, 'kind': 3000, 'value': 2000, ...}]`.
  6. `docs/local-review.md:521` does not state that strings inside lists are not cut (the `excerpt` docstring at `workspace.py:39-40` does).

### S10-R1-L2-2 — A stored document nested between about 1,000 and 10,000 levels gives 503 instead of an `unreadable` item

- Class tag: hostile-input (C3.7, deep nesting in stored values)
- Severity: MINOR (synthetic input)
- Input: SYNTHETIC. The value is written with SQL; no documented caller writes it. The contract covers this class with SQL-tampered rows (R20, R21, R69, R70).
- File:line: `src/smi_review/workspace.py:35-57` (`excerpt` recurses in Python with no depth bound), reached from `:151` (detail) and `:164` (inspector). The readers accept the value first: `src/smi_campaigns/reads.py:41-49` (`_decode` rejects only what `json.loads` rejects), `:55-59` (`_readable_brief` checks only the named keys), `:147` (the profile check is only "is a dict") and `:327` (`reason` is copied with no type check).
- Expected: S10-G15: "A stored item that cannot be read is returned as unreadable with its code and no fields, and the rest of the result stays." Contract AC3: a brief whose stored document or profile cannot be read has exactly `id`, `version` and `unreadable: "campaign_brief_unreadable"`. Contract R21: a damaged body gives 200 with `body_state` `unreadable`; "nothing raises". `reads.py:5-6` states that deep nesting becomes a documented `unreadable` item.
- Actual: at 900 levels the read is 200. At 1,200 and 3,000 levels `json.loads` succeeds, then `excerpt` raises `RecursionError`, and the router's `except Exception` (`src/smi_review/api/router.py:129`) returns 503 `unavailable` with retry kind `same-read`. The whole detail (or inspector) read is lost, and a retry never succeeds. At 10,000 levels the item is `unreadable` as designed. The existing tests use only 5,000 and 10,000 levels on fields that are type-checked and not returned (policy, `account_key`), so they do not reach this path.
- Reproduction: `work-L2/test_probe_l2.py::test_t2_deep_nesting_in_stored_brief` and `::test_t3_deep_nesting_in_stored_body` (same command as finding 1). Literal output:
  ```
  PROBE T2 detail, document.context nested 900: status=200 kind=read state=source_free error=None
  PROBE T2 detail, document.context nested 1200: status=503 kind=error state=source_free error={'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read'}
  PROBE T2 detail, document.context nested 3000: status=503 kind=error state=source_free error={'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read'}
  PROBE T2 index (document.context nested 3000): status=200 kind=read state=source_free error=None
  PROBE T2 inspector (document.context nested 3000): status=200 kind=read state=governed error=None
  PROBE T2 detail, executable_profile nested 1200: status=503 kind=error state=source_free error={'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read'}
  PROBE T2 control: executable_profile nested 10000: status=200 kind=read state=source_free error=None
  PROBE T2 control brief: {'id': 'f31b37c2-8d23-409e-9512-cdc4e5aba2c5', 'version': 1, 'unreadable': 'campaign_brief_unreadable'}
  PROBE T3 baseline body_state shown
  PROBE T3 inspector, judgments[0].reason nested 1200: status=503 kind=error state=source_free error={'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read'}
  ```
  Function-level proof of the cause (`work-L2/probe_nodb.py`, output in `work-L2/probe_nodb.stdout.log`):
  ```
  depth 1200 decoded True readable_brief True
    excerpt -> RAISED RecursionError maximum recursion depth exceeded
  depth 10000 decoded False readable_brief False
  ```
- All instances of the class found:
  1. `campaign_briefs.document`, any key that `_readable_brief` does not check (`context`, `known_accounts`, `product_ids`, `platforms`, an extra key) → detail 503 (reproduced with `context`).
  2. `campaign_briefs.executable_profile` (any dict) → detail 503 (reproduced).
  3. `comparison_candidates.body.judgments[].reason` → inspector 503 (reproduced).
  4. The index and the inspector `human` basis are not affected by case 1 (they return only checked keys).

### S10-R1-L2-3 — An owner time that is timezone-aware but cannot be converted to UTC raises instead of withholding

- Class tag: hostile-input (C3.3, out-of-range values)
- Severity: MINOR (synthetic input)
- Input: SYNTHETIC. Only a patched owner port returns such a value. The real owners return the database `now()` and expiries that `readable_policy` already converted to UTC. The contract tests this class with patched owner ports (R107).
- File:line: `src/smi_review/api/contracts.py:97-98` and `:100` in `compose_governed` (`utc(...)` and `checked + timedelta(seconds=300)` run outside any guard); `owner_metadata_valid` (`:74-83`) accepts every aware `datetime`.
- Expected: contract AC5, Invalid metadata: "A missing or non-UTC-convertible `checked_at`, an empty frontier or a deadline at or before `checked_at` gives `content_state: "withheld"` with `data.reason: "unavailable"`". S10-GATE-P1: the page is withheld "when any owner's value is broken".
- Actual: `OverflowError` leaves `compose_governed`. `ReviewWorkspace.evidence` (`src/smi_review/workspace.py:167`) does not catch it, so the router returns 503 `unavailable` and not the withheld envelope.
- Reproduction: `work-L2/probe_nodb.py`, section "compose_governed extreme owner values". Command (from the source tree): `dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 uv run --locked python <work-L2>/probe_nodb.py`. Literal output:
  ```
  compose expiry max -> 'governed'
  compose expiry max +(-14) -> RAISED OverflowError date value out of range
  compose checked min +14 -> RAISED OverflowError date value out of range
  compose checked max utc -> RAISED OverflowError date value out of range
  compose owner none -> 'withheld'
  ```
  The inputs are `datetime.max` with offset −14:00 as an expiry, `datetime.min` with offset +14:00 as `checked_at`, and `datetime.max` UTC as `checked_at` with no expiry (the default deadline `checked + 300 s` overflows).
- All instances of the class found: the three calls above (`:97`, `:98`, `:100`). `envelope` (`contracts.py`, the `except (ValueError, TypeError)` branch) has the same gap for `OverflowError`, but it is PRE-EXISTING at the base and is not reached first on this path.

---

## Potential risks (not accepted findings)

1. **Source link with no host (QUESTION, not a defect claim).** `source_link` (`src/smi_review/workspace.py:60-69`) tests `parsed.netloc`, not the host. Reproduced at function level (`probe_nodb.stdout.log`): `'http://:80/x' -> 'http://:80/x'`, `'http://:/x' -> 'http://:/x'`, `'http:// /x' -> 'http:// /x'`, `'http://%20/x' -> 'http://%20/x'`. Contract AC4 says "a non-empty host". S10-G18 says "Keep the installed link check", and the installed check (`src/smi_review/views.py:303-308`, PRE-EXISTING) has the same `netloc` test. The two texts disagree for this input, so the owner must decide. No script scheme passed in any probe; every accepted value has the scheme `http` or `https`.
2. **Frozen-dataset manifest without `expected_posts`** (SYNTHETIC). `EvidenceSetReader.validity` (`src/smi_ingestion/evidence_sets/reader.py:89`) raises `KeyError`, and the inspector returns 503, not the withheld `unavailable` envelope of S10-G27. The index also returns 503, because `list_sets` (`reader.py:45`, PRE-EXISTING) raises for the dataset count. Output: `PROBE T4 inspector, manifest without expected_posts: status=503 ...` and `PROBE T4 index, manifest without expected_posts: status=503 ...`. S10-G27 names only a count that differs, so I do not claim a contract breach.
3. **Generated criteria profile with a non-object `executable_profile`** (not reproduced). `src/smi_campaigns/reads.py:330-333` calls `.get('criteria')` on the stored value after `or {}`. A stored list would raise `AttributeError` and give 503. The read also runs after the owner transaction is closed. I did not build an interpretation row to prove it.

---

## Probes run

No-database probe `work-L2/probe_nodb.py` (log: `work-L2/probe_nodb.stdout.log`; managed run `review-20261126143255-96668`):

- `excerpt`: dict and list nesting at 500, 900, 1,200, 3,000 and 10,000 levels; human text in lists and under exempt key names; a stored key named `truncated_fields`.
- `source_link`: 28 references (no host, IPv6, leading space, tab and newline inside, NUL prefix, C0 prefix before `javascript:`, backslash forms, empty and filled user information, encoded `@`, full-width scheme, bad ports, unbalanced bracket, bidi control, space in host).
- `decode_cursor`: 22 cursors (year 1, year 9999, date only, compact and week dates, full-width digits, `24:00`, lower-case `z`, second offsets, NaN, 700-level nesting, 600-digit integer, invalid UTF-8, padding, NUL, three items, object, length 1 and 1,025, trailing newline). All bad values gave `invalid_request`; no exception.
- Route parsers: `limit` (full-width digit, newline, empty, 100, 101, 999, repeated, Arabic-Indic digit, key case, key with space), campaign and candidate IDs (newline, braces, no hyphens, URN form, full-width digits), the locale body (null, 10**30, bool, float, string and list heads; list and object locale; list payload; missing head; full-width and padded locale; extra payload key; `target`). All as the contract states.
- `readable_policy` against the installed `policy_from_json` on 16 `expires_at` spellings. The strict loader never accepts a value that the installed loader refuses.
- `compose_governed` with extreme aware times (finding 3), a list of owners and a null owner.

Database probe `work-L2/test_probe_l2.py` (log: `work-L2/probe_db1.stdout.log`; managed run `review-20261126143450-98883`, 6 passed, real PostgreSQL):

- T1: real form parser and store; 2,400 to 3,000 code-point CJK, full-width and emoji text in `platforms` and `known_accounts`; three revisions with 400 KB in `platforms`; control with 400 KB in `objective` (finding 1).
- T2: `campaign_briefs.document.context` and `executable_profile` nested 900, 1,200, 3,000 and 10,000 levels; index, detail and inspector (finding 2).
- T3: `body.judgments[0].reason` nested 1,200 levels and as a 5,000-character string (findings 1 and 2).
- T4: manifest without `expected_posts` (potential risk 2).
- T5: 31 hostile queries and paths through `ReviewApp.api.handle`: cursors for year 1, year 9999 and a week date (200, no exception); empty `cursor`; `limit=%31` (200, decodes to `1`), `limit=1%00`, `limit=1;limit=2`, `limit` with no value, encoded key `%6Cimit`, full-width `%EF%BC%91`, `%FF`, 5,000 digits, 150 keys; trailing slash, empty query, `?x`, `?=`, upper-case UUID, braces, `%0A`; `synthetic=TRUE`, `synthetic=`, a campaign ID as candidate, an extra `purpose` key. All gave the documented 200, 400 or 404. Six `GET /` shell URLs with markup in `campaign`, `candidate` and `locale` (nothing reflected in the HTML).
- T6: locale command through `ReviewApp.api.handle`: heads 10**30 and 2**31 (409, no row), duplicate with another head (duplicate, original version), same ID with another locale (409), nil UUID, full-width and upper-case locale, list and nested locale, `-0`, `2e0`, `2.0`, duplicate JSON keys, a 5,000-digit head, a BOM (each 400, rows unchanged); a second actor with a combining mark and emoji in its ID reusing the first actor's request ID (saved as its own version 1; the first actor's rows unchanged).

Code read without a probe: `src/smi_review/static/client/workspace.mjs` and the `shell.mjs`, `freshness.mjs` and `entry.mjs` diffs (all data reaches the DOM through `textContent` or `setAttribute`; finite maps use `Object.hasOwn`; the selection regex accepts only canonical lower-case UUIDs; `i18n.mjs:46` substitutes placeholders in one pass with a function), `src/smi_review/preferences/`, the router and contracts diffs, and the ingestion and knowledge validity ports. I found no defect there for this lens.

Not run: the full suite (the staged check records and `S10-full-suite.log` were used), browser automation, live provider calls.
