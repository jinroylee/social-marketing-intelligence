# S10 round 3 hunt, lens L2 (hostile input)

Range: `git diff 88dc5235a2a9 a7c72cdafca2 -- src tests tools docs pyproject.toml implementation-roadmap`.
Probe file: `OUT/scratch-L2/probe_l2.py`. It is a pytest module that reuses the tree's `stack` fixture and the R124 helper `multi_post_observation`. I ran it with
`dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -q -s <OUT>/scratch-L2/probe_l2.py [-k pN]`. The managed source is the TREE at 10fd76a, with code head a7c72cd.

Two candidates. Both are MINOR.

---

## S10-R3-L2-1: a long `published_at` text skips the 2,000-character excerpt bound (MINOR)

- **Class tag:** hostile-input (very large input), text-unicode (CJK text in a date key)
- **Severity:** MINOR. The input is real only through the synthetic-fixture path (see "Reality"). It may need a PRODUCT DECISION: is a non-date text in a date key a "date"?
- **Location:** `src/smi_review/workspace.py:28-42`: `_text_key` exempts every key that ends in `_at`. `src/smi_campaigns/reads.py:398`: `'published_at': item['published_at']`. `src/smi_ingestion/support/reader.py:333-339` decodes any JSON string as the date.
- **Expected:**
  - Contract, Definitions, "Excerpt bound": every source text value, that is a "JSON string that is not an ID, code, enum value or date", is cut at 2,000 code points in the inspector read, and the holder gets `truncated_fields`.
  - S10-M1: "Cut every source and human text value at 2,000 characters in the detail and inspector reads".
  - `docs/local-review.md:521`.
  - S10-R2-Q1 makes the shown date "its stored value only when that value is text". The correction therefore passes any stored source text through the `published_at` key. A date key is exempt because a date is short and is not source text, but this text is neither.
- **Actual:**
  - The stored `published_at` text comes back uncut and has no `truncated_fields`, on every observed item of that subject.
  - When the date assertion is itself a returned item, the same stored text comes back twice in one item: `value` is cut to 2,000 with `truncated_fields: ["value"]`, and `published_at` carries the full text.
- **Reproduction** (probe, synthetic SQL tamper of one stored value):
  - `-k p2`: post-a `published_at` is set to `'2025-01-01T00:00:00+00:00 ' + '가'*9000` (9,026 code points). Output:
    `P2 200 [('post-a', 'author_account', '2025-01-01T00:00:00+00:00 가가가…len=9026', {...}, None), ('post-b', 'author_account', '2026-06-06T00:00:00+00:00', {...}, None)]`. The last tuple entry is `truncated_fields`: None.
  - `-k p8`: the support row nominates post-a's `published_at` assertion, whose stored value is `'2025年1月1日 ' + 'x'*2990` (3,000 code points). Output:
    `P8 200 stored 3000 value 2000 published_at 3000 truncated_fields ['value'] equal_prefix True`
- **Reality:**
  - The synthetic-fixture adapters store the source text without checking it:
    - `src/smi_ingestion/adapters/json_fixture.py:53` stores `post.get("published_at")`.
    - `src/smi_ingestion/adapters/html_fixture.py:73` stores the `data-published-at` attribute.
  - The inspector shows synthetic evidence with `?synthetic=true`: `reads.py:258-301` passes `include_synthetic` through.
  - The non-synthetic adapters check or normalize the time first (`snapshot.py:95`, `tiktok_keyword/__init__.py:178-180`, `bright_data.py:401`, `tiktok_web.py:441`). With real provider data the text is short.
  - My probe used SQL.
- **Every instance found:** `published_at` is the only S10 `_at` key whose value is unchecked source text. `captured_at`, `source_as_of`, `ingested_at` and `derived_at` are TIMESTAMPTZ columns that `_json_value` formats.
- **PRE-EXISTING (8761748):** no, because the S10 inspector route is new. The defect is also present before the correction range (88dc523: `reads.py:398` `'published_at': value['published_at']`, a member-level date that was also exempt). The correction keeps it, and now repeats it for each subject.

---

## S10-R3-L2-2: a returned `published_at` item whose stored value is a 5,000-digit integer gives 503 for the whole inspector read (MINOR, synthetic)

- **Class tag:** hostile-input (huge integers)
- **Severity:** MINOR. The input is synthetic.
- **Location:** `src/smi_ingestion/support/reader.py:300-304`. This is the nominated-`fields` query, and its `f.value` is decoded by the driver. The correction changed only the separate date query (`reader.py:333-339`).
- **Expected:**
  - S10-R2-Q1: a shown post's date that is not text (number, list, object) is shown as null.
  - Contract R126: for a 5,000-digit integer, "200; post-b items null … nothing raises at the driver decode".
  - Contract fixture M2 and R111 ("a support row with a `published_at` assertion") make a returned `published_at` item a named path.
  - A real current-knowledge comparison can also nominate the date assertion: `comparison.py:102-105` falls back to `member['assertion_ids'][0]`.
- **Actual:** when the `published_at` assertion is a returned item, the 5,000-digit value fails the driver decode in the `fields` query. The whole read then gives 503 `unavailable`, and post-a's values and all other members are lost too. A 4,300-digit control value and `12345` return 200 with `published_at: null`.
- **Reproduction** (`-k p7`, synthetic SQL: the post-b support row is pointed at post-b's `published_at` assertion, then that value is set):
  - `P7 5 200 governed [... ('post-b', 'published_at', None, 12345, None)]`
  - `P7 4300 200 governed [... ('post-b', 'published_at', None, 1111…, None)]`
  - `P7 5000 503 source_free {... 'error': {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read'}}`
- **New evidence compared with the decided S10-R2-C4/C3 (driver decode of tampered stored JSON gives 503):**
  - C4 names `evidence_sets.manifest` and the interpretation profile. This case is `field_assertions.value`, on the exact R126 input.
  - The R124-R126 tests cannot detect it. Probe `-k p1` shows that the helper's candidate nominates only the `author_account` assertions: `P1 support rows [('author_account', 'post-a'), ('author_account', 'post-b')]`.
  - So `test_multi_post_observation_items_carry_their_own_post_published_at[second_integer-5000-digits]` (`tests/test_workspace_inspector.py:1201`) covers only the date query, never a returned date item. That is a test that passes while the R126 guarantee fails on a named path.
  - Voters may merge this with C4.
- **PRE-EXISTING (8761748):** yes for the decode. The `fields` query is unchanged since the base, for every `IngestedEvidence.read` caller. The inspector route is new.

---

## Probes run with no candidate

- **p1 (subject binding, real helper):** post-a items get `2025-01-01…` and post-b items get `2026-06-06…`. The candidate support is `author_account` only.
- **p6:** a 5,000-digit integer in a non-nominated post-b date gives 200, post-b null and post-a kept.
- **Code reading of `subject_published_at` and the date query, checked against the contract:**
  - A JSON `null` and non-string values become SQL NULL, then `None`. The `all(isinstance(str))` test runs before `set()`, so unhashable values never reach `set()`.
  - One subject with several observed `published_at` assertions (allowed by `UNIQUE (derivation_id, entity_id, field, source_locator)`) gives the common value, or null when they differ. The contract states this rule. NFC/NFD or `Z`/`+00:00` spellings of the same instant therefore give null. The real adapters write one normalized form, so I report nothing.
  - An empty `fields` list: the ANY of an empty array has no rows.
  - An account subject gives null.
  - Without the keyword the output is unchanged (`reader.py:332` guard). The only caller with the keyword is `reads.py:374-376`.
- **Purpose and authority:** the date query runs only in the permitted (`availability: available`) branch, after the policy and purge checks. It reads the subject's date assertions that are not nominated in the same derivation, as AC4 and the docs state.
- **Client:** `api.mjs` `boundedJson` has no string-length check, and `workspace.mjs:269` renders the date as text. A non-date text therefore does not break the client.
