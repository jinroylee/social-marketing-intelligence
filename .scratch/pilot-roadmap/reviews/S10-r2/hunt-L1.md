# S10 round 2 — hunt L1 (spec intent)

Status: complete. 2 candidates: S10-R2-L1-1 (proposed MAJOR, MINOR if its input is judged synthetic) and S10-R2-L1-2 (MINOR). Review head 88dc5235a2a9 (tree at e081f29).

## S10-R2-L1-1 — One observation with two posts: every observed item gets the publish date of one post (proposed MAJOR; see the input note)

- Class tag: spec-intent (also test-gap). Correction range (S10-R1-C1 correction introduced the rule).
- Location: `src/smi_ingestion/support/reader.py:330-333` (the `published_at` query takes the first observed `published_at` assertion of the whole derivation, `ORDER BY id LIMIT 1`, with no link to the entity of the selected assertion); used by `src/smi_campaigns/reads.py:374-376` and `:398` (the one member-level value is copied to every observed item of the member).
- Expected: spec objective "inspects exact permitted evidence"; contract AC4 "Separate dates. Each date is a separate key. A null date stays null; it is never replaced with another date or the import time."; S10-R1-C1 (accepted) "The date must not come from another date". An observed item about post B must carry post B's stored publish date (or null), not the publish date of another post.
- Actual: when one observation (one derivation) holds field assertions of two posts, both observed items carry the same `published_at`: the date of whichever post's `published_at` assertion has the smaller assertion UUID. The item about the other post shows a date that belongs to a different post. Assertion IDs are random, so which post is wrong is not stable between imports. Same class, second instance: when the item's own post has `published_at` in state `not_returned`/`unavailable` and another post of the same observation has an observed date, the item shows that other date instead of null (same query; not run separately).
- Input: the OBSERVATION SHAPE is REAL: the shipped mappers map several posts in one observation, each with its own `published_at` field (`src/smi_ingestion/adapters/tiktok_web.py:427-442` loops over `itemList`; `src/smi_ingestion/adapters/bright_data.py:551-557` loops over rows; `tests/test_tiktok_web.py:55,286` use two-item lists). The CANDIDATE in my probe is assembled with the same SQL technique as the tree's own `big_candidate` helper (`tests/test_workspace_inspector.py:66`), because frozen snapshot datasets hold one post per observation (`evidence_sets/snapshot.py:165-172`). I did not drive a current-knowledge comparison over a profile capture end to end; the Validator should decide REAL or SYNTHETIC on that basis (if SYNTHETIC, this is MINOR).
- Note on the contract text: AC4 `observed` (as amended in round 1) says "the stored value of that observation's `published_at` field assertion ... in the member's derivation". The code follows that sentence for single-post observations. The sentence does not say what to do for two posts; the "Separate dates" rule and C1 "must not come from another date" then apply. `tests/test_workspace_inspector.py:952-958` asserts the observation-level value with single-post observations only (`stored_published_at(db, observation_id)`), so it passes on this code.
- Reproduction: `OUT/work-L1/test_probe_l1.py::test_probe_two_posts_in_one_observation_share_one_published_at`, run with
  `dbtest_lock.sh --managed review -- env PYTHONPATH=tests uv run --locked pytest -c pyproject.toml -p conftest <OUT>/work-L1/test_probe_l1.py -q -s -p no:cacheprovider` (run `review-20261127093232-52035`). Literal output:
  ```
  PROBE1 status 200 governed available
  PROBE1 stored {"post-A.caption": "caption of post A", "post-A.published_at": "2025-01-01T00:00:00+00:00", "post-B.caption": "caption of post B", "post-B.published_at": "2026-06-06T00:00:00+00:00"}
  PROBE1 item caption 'caption of post A' locator $.items[0].desc published_at 2025-01-01T00:00:00+00:00
  PROBE1 item caption 'caption of post B' locator $.items[1].desc published_at 2025-01-01T00:00:00+00:00
  E   {'caption of post B': '2025-01-01T00:00:00+00:00'} != {'caption of post B': '2026-06-06T00:00:00+00:00'}
  ```
- Instances: the one query above (frozen and current-knowledge modes both use it through `_values`).

## S10-R2-L1-2 — MINOR — A stored source link longer than 2,000 characters is returned cut, not as the stored reference and not as null

- Class tag: spec-intent / C2 (a cut applied to a value that must be exact). Full range (excerpt), still present after the round 1 excerpt rewrite.
- Location: `src/smi_review/workspace.py:201-203` (`source_link` runs first, then `excerpt(data, DETAIL_EXCERPT)` cuts the key `source_reference`, which is not in `_EXEMPT` at `:29-32`).
- Expected: contract AC4 "Source links. `source_reference` is the stored reference when it is a string whose scheme is http or https ...; otherwise null." A value that is a link is either exact or absent.
- Actual: the API returns the first 2,000 characters of the reference in `source_reference` with `truncated_fields: ["source_reference"]`. The value is a different URL from the stored one. The S10 client does not render it as a link (`workspace.mjs:291`), but the envelope is the shared contract ("Agent read tools later use the same envelopes", S10 §UI reads), and `docs/local-review.md` (Inspector read) does not state that a link can be cut.
- Input: REAL but rare: `EvidenceStore.save` accepts the 2,123-character reference (no length limit in `SourceReference`); a real source URL of that length is uncommon. MINOR.
- Reproduction: `OUT/work-L1/test_probe_l1.py::test_probe_long_source_reference` (same run). Literal output:
  ```
  PROBE2 status 200 len stored 2123 len returned 2000 truncated_fields ['source_reference']
  E   AssertionError: cut link returned
  ```
- Instances: `observed[].source_reference` only (the one link field of the S10 reads).

## Probes run

Executed:
- `OUT/work-L1/test_probe_l1.py` (2 probes, real PostgreSQL through the managed wrapper, run `review-20261127093232-52035`; output saved in `OUT/work-L1/probe1.out`): two posts in one observation (finding 1); a 2,123-character source reference (finding 2).

Read against the contract, no defect found (code reading only, no reproduction, so nothing reported):
- Correction range: `reads.py` (dataset check order for zero-member candidates, `display_ids` after the knowledge validity, `_decode` depth bound, `_readable_body` reason rule, index brief rule), `support/reader.py` (expiry needs display and retention), `evidence_sets/reader.py` (`check_dataset`), `contracts.py` (`owner_metadata_valid` conversion and overflow), `workspace.py` (`excerpt` path rule and iterative walk, `source_link` host rule), `views.py`/`app.py` (translated `GET /`), `workspace.mjs` (`governedState` fail-closed, `campaigns.openPage` link), `docs/local-review.md` and `docs/user-guide.md` correction text against the code.
- AC1/AC2: limit pattern and bound, cursor decode (alphabet, shape, naive or overflowing time, non-canonical UUID), keyset query and order, unknown and repeated keys, paged against unpaged `list_campaigns`.
- AC3: detail parser, source-free overview, `allowed_actions` order, unreadable brief rule against the shape that `Brief.document()` saves (no valid saved brief fails the rule).
- AC4-AC7: member rule and availability order, body-state precedence, purge over every support row, withheld shapes (`selection` has only `kind` and `candidate_id`), read-time demotion in `_values`, body shape of frozen and current-knowledge comparisons against `_readable_body` (string unknowns, the three judgment states), owner composition, deadline and request time in `envelope`.
- AC8/AC9: `freshness.mjs` outcomes against `withheldState`/`withhold` (loading, stale kept after a later error, 404, invalidated/navigation/closed, source-free), URL selection and history, value rendering through text nodes, cut links not rendered.
- AC10/AC11: bootstrap precedence, `locale_preference` shapes, locale command parser (types, `expected_head`, extra keys), `LocalePreferences.save` (duplicate, conflict, stale head, advisory lock), shell save queue and URL `locale` replacement, router CSRF/query/identity checks, client command body (no `target` key sent).
- AC13/AC14: removed `views.home`, parity fields in the client index, docs section "Campaign workspace and evidence inspector" against the code.

Noted, not reported (no contract or spec sentence is broken, or the input is not reachable):
- `_owner_fault` maps every owner code that ends with `not_found` (for example `knowledge_interpretation_not_found`, `evidence_set_member_not_found`) to 404; reaching it needs deleted owner rows.
- `KnowledgeStore.read_interpretations` accepts at most 1,000 IDs; 100 returned members with more than 10 interpretations each would give 503. No such candidate is producible from the fixtures.
- The client rejects a governed envelope whose deadline equals `checked_at` at millisecond precision; the result is the unavailable state (fails closed).
- After one 409 on the locale save (another tab saved first) the page keeps its old head, so later switches on that page also show `locale.unsaved` until reload; AC10 Save allows the notice on conflict.
