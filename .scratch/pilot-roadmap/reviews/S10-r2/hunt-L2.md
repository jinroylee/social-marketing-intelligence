# S10 round 2 — hunt L2 (hostile input)

Review head 88dc5235a2a9 (coord head e081f29). Status: COMPLETE. 3 findings: 1 MAJOR (proposed), 2 MINOR. MINOR findings are marked in their titles.

## S10-R2-L2-1 — MINOR (synthetic input) — the S10 reads return 503 for tampered stored JSON that they read through driver-decoding loaders

- Class tag: hostile-input (edge-case-catalog C3 row 7: "for each read that decodes stored JSON, tamper every field the same loader reads ... the public read returns ... nothing raises at the driver decode, the loader or the projection").
- Severity: **MINOR**. Input is **SYNTHETIC** (SQL tampering of stored rows; no documented caller writes these values).
- Not a re-report of S10-R1-C6: C6 covered `campaign_briefs.document`, `executable_profile` and `comparison_candidates.body` read by `reads._decode`. These are other columns, read by other loaders that the same S10 routes call, and the R1 correction (`_decode` + `STORED_DEPTH`) does not reach them.
- Instances (all at review head 88dc5235a2a9):
  1. `src/smi_ingestion/evidence_sets/reader.py:79-82` (`check_dataset`, new in S10 / S10-R1-C4): `dataset['manifest']['expected_posts']` on the driver-decoded `evidence_sets.manifest`. A manifest without the key, a manifest that is a string or a list, or a 5,000-digit `expected_posts` gives 503 on the inspector, for a candidate with members and for a zero-member candidate. Expected (AC4 "Envelope kinds", AC7, S10-G27, S10-R1-C4): a dataset whose count cannot be matched to its manifest gives 200 withheld `{selection, reason: "unavailable"}` (the string count `"120"` does give that result, so only the non-decodable and wrong-shape cases raise).
  2. `src/smi_review/workspace.py:177` (`ReviewWorkspace.campaigns`): `inputs.dataset_count = len(self.evidence_sets.list_sets(...))`. `list_sets` (`src/smi_ingestion/evidence_sets/reader.py:44-46`, loader PRE-EXISTING, its use by `GET /api/v1/campaigns` is new) reads `manifest["expected_posts"]`/`["expected_accounts"]` only to return values the index never uses. The same four manifest tampers give 503 on the whole index (AC1 expects 200; the count of datasets does not need the manifest).
  3. `src/smi_campaigns/reads.py:352-355` (`read_candidate_evidence`): for a comparison with `criteria_interpretation_id` the read calls `store.read_interpretation` (`src/smi_campaigns/store.py:160-177`, loader PRE-EXISTING, new caller), which driver-decodes `campaign_briefs.document`, `campaign_criteria_interpretations.executable_profile`, `configuration` and `usage`, and then runs `(generated.get('executable_profile') or {}).get('criteria')`.
     - Brief document with a 5,000-digit integer, or document = `"x"`: 503. Expected (AC4 `human`, R69, R116, S10-G15): 200 with `human: {brief_id, unreadable: "campaign_brief_unreadable"}`. The same tamper on a comparison without generated criteria gives the expected 200 (control below), so the contract rows hold only for that comparison shape.
     - `executable_profile` = `[1]`, `"x"` or a 5,000-digit integer: 503. `usage` (a column the inspector does not show) = 5,000-digit integer: 503. Expected (S10-G15): the stored item is unreadable and "the rest of the result stays".
     - `executable_profile.criteria` nested 3,000 deep: 200, and the response carries the 3,000-level value in `derived.criteria_profile.criteria`. Expected (AC3/R116 "stored values deeper than 32 levels are unreadable"): not returned.
- Reproduction (probe file `OUT/work-L2/test_probe_a.py`; real PostgreSQL, routes through `app.api.handle`):
  `dbtest_lock.sh --managed review -- env PYTHONPATH=tests uv run --locked pytest -c pyproject.toml -p conftest <OUT>/work-L2/test_probe_a.py -q -s -x --no-header -p no:cacheprovider` → `15 passed` (the probe prints, it does not assert). Literal output (run `review-20261127093052-50555`):
  ```
  [manifest '{}' ; same for '"x"', '[1]', expected_posts = 5000 digits]
  PROBE control statuses (index, inspector, zero-member inspector): [200, 200, 200]
  PROBE index: status=503 kind=error state=source_free error={"code": "unavailable", "phase": "request", "retry_kind": "same-read", "next_action": "retry-read"} data_keys=[]
  PROBE inspector member candidate: status=503 kind=error state=source_free error={"code": "unavailable", ...}
  PROBE inspector zero-member candidate: status=503 kind=error state=source_free error={"code": "unavailable", ...}
  PROBE detail: status=200 kind=read state=source_free
  [manifest expected_posts = "120" (control)]
  PROBE index: status=200 ...   PROBE inspector member candidate: status=200 kind=read state=withheld data_keys=['reason', 'selection']
  [comparison with criteria_interpretation_id]
  PROBE document 5000-digit int: status=503 kind=error state=source_free error={"code": "unavailable", ...}
  PROBE document 5000-digit int / no generated criteria (control): status=200 kind=read state=governed
  PROBE document string: status=503 ...          / no generated criteria (control): status=200
  PROBE profile list: status=503 ...             / control: status=200
  PROBE profile string: status=503 ...           / control: status=200
  PROBE profile 5000-digit int: status=503 ...   / control: status=200
  PROBE usage 5000-digit int (field not shown): status=503 ... / control: status=200
  PROBE profile criteria depth 3000: status=200 kind=read state=governed
  PROBE human= {... "criteria": [...]} profile= {"interpretation_id": "...", "criteria": [[[[[[[[[[[[[[[[[[[[[[ ...
  ```
  Controls that behave as the contract says with generated criteria: R69 (`objective` deleted, `criteria` = `"x"`) and R116 document depth 3,000 give 200 with `human` unreadable.

## S10-R2-L2-2 — MAJOR (proposed; real capture path) — an observation that holds several posts shows one post's `published_at` on every observed item

- Class tag: hostile-input / composition (a new defect of the S10-R1-C1 correction; C1 itself, "date is always null", is corrected and is not re-reported).
- Severity: **MAJOR** proposed: a wrong source date on a reachable input that AC4 covers. Input is **REAL** for the capture, mapping and policy (the installed Bright Data runner and mapper with a simulated transport, default policy). The comparison rows of the reproduction are installed with SQL, in the same way as the repository helper `big_candidate`; if the tally treats that part as synthetic, the finding is MINOR.
- `file:line`: `src/smi_ingestion/support/reader.py:330-333` (`IngestedEvidence.read(..., published_at=True)`):
  `SELECT value FROM field_assertions WHERE derivation_id=%s AND field='published_at' AND state='observed' ORDER BY id LIMIT 1`, and `src/smi_campaigns/reads.py:395-399` (`_values`), which puts that one value on every observed item of the member.
- Why the input is reachable: one derivation can hold many posts. `src/smi_ingestion/adapters/bright_data.py:451-557` maps every row of a posts response (`$[index]`) into one observation, each with its own `published_at` assertion, under the default policy `SourcePolicy(..., True, True, True)` (`bright_data.py:42`). `src/smi_ingestion/adapters/tiktok_web.py:398-442` does the same for `$.webapp.user-post.itemList[index]`. Assertion IDs are `uuid.uuid4()` (`src/smi_ingestion/canonical.py:122`), so "first by ID" selects an arbitrary post.
- Expected: AC4 `observed` — "`published_at` is the stored value of that observation's `published_at` field assertion with `state: "observed"` in the member's derivation ... otherwise null"; AC4 "Separate dates" — "A null date stays null; it is never replaced with another date"; S10-R1-C1 — "The date must not come from another date". For an item of post N the only stored date that is not "another date" is the `published_at` assertion of post N (same `entity_id`).
- Actual: every observed item of the member carries the `published_at` of the post whose assertion has the smallest random UUID. With 3 posts, 2 of 3 captions show the date of a different post. By the same query, a post without an observed `published_at` in such an observation gets another post's date instead of null (same mechanism; not reproduced separately).
- Test gap (class i): `tests/test_workspace_inspector.py:927-968` (`test_real_candidate_observed_items_carry_stored_published_at`) compares against the helper `stored_published_at`, which uses the same "first by ID in the derivation" query, and every fixture observation holds one post. The test cannot fail on this defect.
- Reproduction: `OUT/work-L2/test_probe_c2.py` (real `runner.ingest` of a Bright Data manifest with a 3-row posts response; one frozen candidate whose 3 support rows are the 3 caption assertions of that one observation).
  `dbtest_lock.sh --managed review -- env PYTHONPATH=tests uv run --locked pytest -c pyproject.toml -p conftest <OUT>/work-L2/test_probe_c2.py -q -s --no-header -p no:cacheprovider` (run `review-20261127093708-57528`), literal output:
  ```
  PROBE ingest report: completed observations 2
  PROBE posts observation policy: {'revoked': False, 'can_retain': True, 'context_id': 'brightdata-unpublished-local-prototype-unverified', 'expires_at': None, 'can_display': True, 'can_process': True} synthetic: False
  PROBE caption assertions in the one derivation: 3
  PROBE inspector status 200 governed availability available members 1
  PROBE observed item post=7553300000000000001 value='caption of post 1' locator=$[0].description published_at(shown)=2025-06-15T12:00:00+00:00 published_at(stored for this post, state observed)=2024-01-01T12:00:00+00:00 WRONG
  PROBE observed item post=7553300000000000002 value='caption of post 2' locator=$[1].description published_at(shown)=2025-06-15T12:00:00+00:00 published_at(stored for this post, state observed)=2025-06-15T12:00:00+00:00 OK
  PROBE observed item post=7553300000000000003 value='caption of post 3' locator=$[2].description published_at(shown)=2025-06-15T12:00:00+00:00 published_at(stored for this post, state observed)=2026-09-01T12:00:00+00:00 WRONG
  PROBE wrong dates: 2 of 3
  1 passed
  ```
  The same result came from the TikTok web profile mapper (`OUT/work-L2/test_probe_c.py`, 3 items in `itemList`, 2 of 3 wrong); there the collector's default policy has `can_retain: false`, so the probe had to permit retention with SQL first.
- Instances: the one query above serves both comparison modes (frozen-dataset and current-knowledge) through `_values`.

## S10-R2-L2-3 — MINOR (synthetic input) — a stored value that the server accepts as readable makes the bundled client reject the whole detail response

- Class tag: hostile-input (C3 rows 1 and 7; value bound mismatch between two modules).
- Severity: **MINOR**. Input is **SYNTHETIC** (SQL tampering of `campaign_briefs.executable_profile`; `Brief.from_document` refuses unknown keys, and no documented writer stores these values).
- `file:line`: `src/smi_campaigns/reads.py:30` and `:43-51` (`STORED_DEPTH = 32` counts levels inside the stored value only, new in the S10-R1-C6 correction) against `src/smi_review/static/client/api.mjs:74-76` (`stack.length > 32` counts the whole response) and `api.mjs:81-84` (a non-finite number fails the response). `docs/local-review.md:532` states the 32-level rule for stored values.
- Expected: S10-G15 / AC3 — "a brief whose stored document or profile cannot be read ... has exactly `id`, `version` and `unreadable`", and "the rest of the result stays"; R116 — "stored values deeper than 32 levels are unreadable", so a value at or below 32 levels is readable and the detail shows it.
- Actual: the server returns 200 with the brief as readable for a profile value nested 28 to 32 levels (response nesting 33 to 36) and for a 401-digit integer (JavaScript reads it as `Infinity`). The bundled client then fails the whole response with its generic `unavailable` error: the campaign detail shows no brief, no comparison and no candidate list, and the damaged brief is not reported as `campaigns.unreadable`. The correction of S10-R1-C6 does not reach this range.
- Reproduction: `OUT/work-L2/test_probe_b.py::test_client_shapes` writes the real route responses to `OUT/work-L2/client_shapes.json`; `node OUT/work-L2/probe_client.mjs` feeds them to the real `createApi` of `src/smi_review/static/client/api.mjs`. Literal output:
  ```
  PROBE client-shape depth28: status=200 brief_unreadable=None bytes=3210
  PROBE client-shape depth32: status=200 brief_unreadable=None bytes=3216
  PROBE client-shape number1e400: status=200 brief_unreadable=None bytes=3555
  PROBE client-shape control: status=200 brief_unreadable=None bytes=3155
  PROBE client depth28 server status 200, response nesting 33 -> client kind: error error: {"code":"unavailable","phase":"read","retry_kind":"same-read","next_action":"retry-read"} briefs: null
  PROBE client depth32 server status 200, response nesting 36 -> client kind: error error: {"code":"unavailable","phase":"read","retry_kind":"same-read","next_action":"retry-read"} briefs: null
  PROBE client number1e400 server status 200, response nesting 7 -> client kind: error error: {"code":"unavailable","phase":"read","retry_kind":"same-read","next_action":"retry-read"} briefs: null
  PROBE client control server status 200, response nesting 7 -> client kind: read error: null briefs: 1
  ```
- Instances: every stored value that `_decode` passes through without a field check: `campaign_briefs.executable_profile` (reproduced), extra keys of `campaign_briefs.document` (detail), and the generated `criteria_profile.criteria` of the inspector (finding L2-1, instance 3).

## Probes run

All Python probes ran through `dbtest_lock.sh --managed review -- env PYTHONPATH=tests uv run --locked pytest -c pyproject.toml -p conftest <file> -q -s`, one at a time, on real PostgreSQL. Probe files are in `OUT/work-L2/`. The full suite was not rerun.

| Probe | Input class | Result |
|---|---|---|
| `test_probe_a.py::test_manifest_tamper` (5 shapes) | C3.7 tamper of `evidence_sets.manifest` | 503 on index and inspector for 4 shapes → L2-1 |
| `test_probe_a.py::test_generated_criteria_candidate_with_tamper` (10 tampers) | C3.7 tamper of brief document and interpretation columns, comparison with generated criteria | 503 for 6 tampers; 3,000-level value returned → L2-1. Controls R69 and R116 hold |
| `test_probe_b.py::test_http_fuzz` | 83 GET targets (35 cursors: non-canonical UUIDs, naive and out-of-range times, full-width digits, NUL, deep and huge JSON, bad base64, 1,025 characters; limit, path and `synthetic` spellings; 150 query fields; invalid percent bytes) and 41 POST bodies (heads `10**30`, `2**31`, `2**63`, floats, strings, lists; locale lists, objects, full-width `ｋｏ`, NUL, case; duplicate keys; 5,000-digit integer; `1e400`; `NaN`; depth 40 and 200,000; BOM; UTF-16; empty) | No 5xx and no exception. Every refusal is 400, 404, 409 or 413. One row saved (the valid `ko` escape). No finding. Notes: a cursor time accepts other ISO spellings that Python reads (basic format, week date, a trailing NUL); harmless. `csrf_tokens` wrong, repeated, empty or non-ASCII → 403 |
| `test_probe_b.py::test_excerpt_against_reference` | 20,000 random JSON values against a recursive statement of the Excerpt bound; input mutation check; root lists; nested lists; stored `truncated_fields` | No mutation. 101 differences, all one shape outside the contract (`judgments` stored as an object, not a list, still cuts `reason`). No finding |
| `test_probe_b.py::test_source_link_shapes` | 39 references (control characters, backslash user info, invalid ports, IPv6, IDN, `data:`, `blob:`, `view-source:`, non-strings) | Only `http`/`https` with a host and no user info pass. No finding (a leading space, an embedded newline or NUL and an invalid port pass unchanged; the scheme stays HTTP(S)) |
| `test_probe_b.py::test_client_shapes` + `probe_client.mjs` (node, real `api.mjs`) | Stored value at 28 and 32 levels; 401-digit integer | Server 200 readable, client rejects the response → L2-3 |
| `test_probe_c.py`, `test_probe_c2.py` | One observation with 3 posts through the real TikTok web mapper and the real Bright Data runner | 2 of 3 observed items show another post's `published_at` → L2-2 |
| `test_probe_d.py::test_root_urls` | 15 page URLs of `GET /` (markup, invalid percent bytes, 9,000 characters, 6,000 fields, repeated keys) | 200 with the mounts, no query text in the body; `//` → 404. No finding |
| `test_probe_d.py::test_hostile_brief_text` | 11 brief texts through `CampaignStore.start` (markup, NFD, full-width, `ß`, `İ`, bidi controls, U+2028/2029, ZWJ emoji × 80, jamo × 300, control characters, `{owner} $&`) | Index and detail return each text unchanged or cut at a code-point boundary with `truncated_fields`. No finding. (`brand_id` must exist in the catalog, so it is a bounded ID.) |

Read without a finding (code reading, no probe): locale command parser and `LocalePreferences.save` (types, head, duplicate and conflict order, advisory lock); `owner_metadata_valid` and `compose_governed`; `check_dataset` order; withheld envelope keys (no `account_key`/`origin`); client `workspace.mjs` rendering (`textContent`/`setAttribute` only, link refused when `source_reference` is cut, UUID check before any API request); `shell.mjs` locale save loop; migration `preferences/schema.sql`.

Not reported (decided or by contract): values under ID and date keys are never cut (S10-R1-C5 rule; a long `published_at` or `native_id` can still give the S10-M1 500); `synthetic=true` is open to the local caller (AC4); a GET of the inspector purges on retention loss (AC7).
