# S10 review round 2 — blind votes (review head 88dc5235a2a9 in pinned coord head e081f29)

16 votes: 2 fresh, independent voters per candidate (C1..C8). Each voter got the candidate text, the inputs and `.scratch/pilot-roadmap/harness/templates/voter.md` as its brief, and did not see the other voter's vote. Voters C2 claude-1, C2 claude-2 and C5 claude-2 were started again by the interim review lead after the first lead stopped; the stale work directories of the first attempts are kept as `votes/work-*.partial`.

## C1 — claude-1

Source: `votes/C1-claude-1.md` (full text below)

# C1 — vote of claude-1

Vote: REAL. Severity: MAJOR. Input: REAL (full user path, no row installed with SQL). own_repro: true.

Evidence
- Code at head: `src/smi_ingestion/support/reader.py:330-333` reads `field='published_at' AND state='observed' ORDER BY id LIMIT 1` for the whole derivation (no `entity_id` condition); `src/smi_campaigns/reads.py:398` copies that one value to every observed item of the member.
- Requirement: contract AC4 "Separate dates" (S10-contract.md:88) "A null date stays null; it is never replaced with another date"; `docs/local-review.md:527` "it never comes from another date"; `src/smi_review/quality/AGENTS.md:7` "source publication dates belong to their content subject. Do not borrow dates ... from sibling posts". AC4 `observed` (line 72) names "that observation's `published_at` field assertion" in the singular; it gives no rule to pick one of several, and assertion IDs are random, so the shown date is an arbitrary sibling post's date.
- Own probe: `OUT/votes/work-C1-claude-1/test_probe_c1.py`. Path: installed `brightdata-tiktok` collector and mapper through `runner.ingest` (fake transport, 1 profile row, 3 post rows with `author_id` and own `create_time`) -> `KnowledgePublications.publish(IngestedEvidence.select_run(...))` -> `CampaignStore.prepare_current_comparison` -> `GET /api/v1/evidence/candidates/{id}`. The candidate and its support rows come from `prepare_current_comparison` (support = the observed `author_account` assertion of each post, `comparison.py:97-101`).
- Command: `dbtest_lock.sh --managed review -- env PYTHONPATH=tests uv run --locked pytest -c pyproject.toml -p conftest <OUT>/votes/work-C1-claude-1/test_probe_c1.py -q -s -p no:cacheprovider` (run `review-20261127095022-80347`). Literal output:
```
PROBE ingest completed issues []
PROBE observed published_at assertions per observation [3]
PROBE candidates [('retrieved', '123456789')]
PROBE inspector 200 governed available
PROBE item account 123456789 profile_url 'https://www.tiktok.com/@synthetic_fixtu shown None own None OK
PROBE item content 7553300000000000003 author_account {'kind': 'account', 'platform': 'tiktok' shown 2025-06-15T12:00:00+00:00 own 2026-09-01T12:00:00+00:00 WRONG
PROBE item content 7553300000000000002 author_account {'kind': 'account', 'platform': 'tiktok' shown 2025-06-15T12:00:00+00:00 own 2025-06-15T12:00:00+00:00 OK
PROBE item content 7553300000000000001 author_account {'kind': 'account', 'platform': 'tiktok' shown 2025-06-15T12:00:00+00:00 own 2024-01-01T12:00:00+00:00 WRONG
PROBE wrong 2 of 4
1 passed, 1 warning in 1.04s
```
- Limit: the post rows must carry `author_id` (or `profile_id`); the mapper reads both (`bright_data.py:538-546`). Without them (my earlier run of the same probe without `author_id`) the posts observation is not a member and the probe shows 0 wrong of 1. The tree fixture `_posts_response` has no `author_id`; the transport is simulated. Severity MAJOR: wrong source date on a reachable input that AC4 covers; not a BLOCKER because R111 (single-post) passes.

{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

---

## C1 — claude-2

Source: `votes/C1-claude-2.md` (full text below)

# C1 — voter claude-2

Vote: REAL. Severity: MAJOR. Input: REAL (full user path; nothing installed with SQL). own_repro: true.

Evidence:
- Code at head: `src/smi_ingestion/support/reader.py:330-333` reads `SELECT value FROM field_assertions WHERE derivation_id=%s AND field='published_at' AND state='observed' ORDER BY id LIMIT 1` (no entity condition; IDs are random UUIDs); `src/smi_campaigns/reads.py:398` copies that one member value to every observed item.
- Requirement: contract AC4 "Separate dates" (S10-contract.md:88) "A null date stays null; it is never replaced with another date"; S10-R1-C1 instruction "The date must not come from another date"; `docs/local-review.md:527` "it never comes from another date". AC4 `observed` ("that observation's `published_at` field assertion") assumes one such assertion; it does not permit a sibling post's date. No line of S10-constraints.md or S10-decided.md allows it. Repository rule for the same data: `src/smi_review/quality/AGENTS.md:7` "Do not borrow dates or claims from sibling posts".
- Own probe `votes/work-C1-claude-2/test_probe_c1_claude2.py`: `IngestionRunner.ingest` of a Bright Data manifest (installed collector and mapper, fake transport, live identity fields as in `tests/test_bright_data.py:187`, 3 post rows) -> `KnowledgePublications.publish(select_run)` -> `CampaignStore.prepare_current_comparison` -> `GET /api/v1/evidence/candidates/{id}`. The candidate and its support rows are made by the product code (`comparison.py:97-101` adds one `author_account` support row per post).
- Command: `dbtest_lock.sh --managed review -- env PYTHONPATH=tests uv run --locked pytest -c pyproject.toml -p conftest <OUT>/votes/work-C1-claude-2/test_probe_c1_claude2.py -q -s -p no:cacheprovider` (run `review-20261127094355-69925`). Literal output:
```
PROBE ingest completed 2
PROBE comparison current_knowledge candidates 1
PROBE inspector 200 governed available
PROBE item obs 66dfbbdc field handle subject 123456789 shown None own stored None dates in derivation 0 OK
PROBE item obs faaff38c field author_account subject 7553300000000000001 shown 2024-01-01T12:00:00+00:00 own stored 2025-06-15T12:00:00+00:00 dates in derivation 3 WRONG
PROBE item obs faaff38c field author_account subject 7553300000000000002 shown 2024-01-01T12:00:00+00:00 own stored 2026-09-01T12:00:00+00:00 dates in derivation 3 WRONG
PROBE item obs faaff38c field author_account subject 7553300000000000000 shown 2024-01-01T12:00:00+00:00 own stored 2024-01-01T12:00:00+00:00 dates in derivation 3 OK
PROBE wrong 2 of 4
1 passed, 1 warning in 1.26s
```
- Severity reason: a wrong source date on the usual Bright Data capture shape (`num_of_posts` default 10) through the documented current-knowledge path; AC4 covers the field. Not rare, not synthetic, so MAJOR. Not BLOCKER: row R111 (single-post observations) passes. Introduced by the round 1 correction (no `published_at` query at base 8761748).
- Test gap confirmed: `tests/test_workspace_inspector.py:927-968` uses one post per observation and a helper with the same first-by-ID query.

{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}

---

## C2 — claude-1

Source: `votes/C2-claude-1.md` (full text below)

# Vote C2 — voter claude-1

Vote: REAL
Severity: MINOR (rare but real input; the client hides the cut value, so no wrong link is rendered; API/contract mismatch only)
Input: real. My probe stores the reference through the real `EvidenceStore.save` path (`SourceReference(original=...)`, no length limit), not by SQL.

Evidence
- Requirement, contract AC4 Source links: "`source_reference` is the stored reference when it is a string whose scheme is `http` or `https` ...; otherwise null." R74: "`source_reference` equals the stored string". This rule is exhaustive: stored value or null.
- Code: `src/smi_review/workspace.py:201-203` runs `source_link` and then `excerpt(data, DETAIL_EXCERPT)`. `source_reference` is not in `_EXEMPT` (`:29-32`), so it is cut.
- The contract's Excerpt bound can be read to cover this string. But null meets both rules (AC4 "otherwise null" and the bound), so the cut prefix is not needed to meet the bound. The cut prefix is a value that AC4 does not allow: it is not the stored reference and it is not null. `docs/local-review.md:521,534` does not say that a link can be cut.
- Probe: OUT/votes/work-C2-claude-1/test_probe_c2_claude1.py. It patches the test helper `big_candidate`'s `SourceReference` to `https://example.test/post/0?q=` + 'a'*2100, then calls GET /api/v1/evidence/candidates/{id}.
  Command: dbtest_lock.sh --managed review -- env PYTHONPATH=tests uv run --locked pytest -c pyproject.toml -p conftest <probe> -q -s -p no:cacheprovider
  Literal output:
    PROBE status 200 stored_len 2130 stored==long_ref True returned_len 2000 returned==stored False truncated_fields ['source_reference']
    1 passed, 1 warning in 1.74s
- Mitigation (why MINOR, not MAJOR): `static/client/workspace.mjs:291` does not render a link when `truncated_fields` includes `source_reference`. A user sees no wrong URL; the valid link is not shown.
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C2 — claude-2

Source: `votes/C2-claude-2.md` (full text below)

# Vote C2 (voter claude-2)

Vote: PRODUCT DECISION
Severity: MINOR (if the owner picks reading B; rare input, client already suppresses the cut link)
Input: real path but rare (SourceReference has no length limit, `reference TEXT NOT NULL`); my probe stores it by UPDATE on the fixture observation, so the probe input is synthetic.

Evidence (own probe `votes/work-C2-claude-2/test_c2_probe.py`, managed wrapper, review head):
```
C2 stored 1999 status 200 returned 1999 equal True truncated_fields None
C2 stored 2000 status 200 returned 2000 equal True truncated_fields None
C2 stored 2001 status 200 returned 2000 equal False truncated_fields ['source_reference']
C2 stored 3000 status 200 returned 2000 equal False truncated_fields ['source_reference']
1 passed
```
The behaviour reproduces as the candidate states. But the contract has two clauses that disagree for this input:
- Reading A (implemented): Excerpt bound, "every source and human text value (JSON string that is not an ID, code, enum value or date) that an S10 read returns is cut ... IDs, codes and enum values are never cut: <explicit list>". A URL is none of ID/code/enum/date and `source_reference` is not in the never-cut list; G13 "each text value is cut". The cut is marked by `truncated_fields`, and the client deliberately renders no link then (`workspace.mjs:291`, tested at `tests/client/workspace.test.mjs:143`, present since 15cfdce).
- Reading B (candidate): AC4 Source links, "`source_reference` is the stored reference when ... http or https ...; otherwise null" — a link value is exact or null, so `source_reference` should be exempt (or become null when over the bound).
Neither the constraints (G13, G18, M1) nor any contract row (R67, R74, R101) covers a link over 2,000 code points, so which clause governs is owner intent. If B is chosen, it is MINOR: rare input, no security effect (the cut string still passes the http(s) check but is never rendered as a link by the S10 client).
{"candidate":"C2","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

---

## C3 — claude-1

Source: `votes/C3-claude-1.md` (full text below)

# C3 — voter claude-1

Vote: REAL
Severity: MINOR (input is SYNTHETIC: SQL tamper of `field_assertions.value` only; no file or documented caller path stores a field value nested 1,200 levels. REVIEW.md: synthetic-only is MINOR at most.)
own_repro: true

## Evidence

Own probe: `OUT/votes/work-C3-claude-1/test_probe_c3.py` (fixture `workspace` and `candidate_with_support` of `tests/test_workspace_inspector.py`; `UPDATE field_assertions SET value=('['*d + ']'*d)::jsonb` on the first support assertion of the candidate; then `GET /api/v1/evidence/candidates/{id}` and `GET /api/v1/campaigns/{id}`).

Command: `dbtest_lock.sh --managed review -- env PYTHONPATH=tests uv run --locked pytest -c pyproject.toml -p conftest <probe> -q -s -p no:cacheprovider` (run review-20261127094251-65844, 5 passed).

Literal output:
```
PROBE C3 depth 20 before 200 governed after 200 governed None ... detail 200
PROBE C3 depth 40 before 200 governed after 200 governed None ... detail 200
PROBE C3 depth 900 before 200 governed after 200 governed None ... detail 200
PROBE C3 depth 1200 before 200 governed after 503 source_free unavailable ... detail 200
PROBE C3 depth 3000 before 200 governed after 503 source_free unavailable ... detail 200
```

Cause (read at the head): `src/smi_ingestion/support/reader.py:23-31` `_json_value` recurses per nesting level; `src/smi_campaigns/reads.py:374` (`_values`) calls `IngestedEvidence.read` with no depth guard; `_too_deep`/`STORED_DEPTH` (`reads.py:30,43-62`) apply only to values that go through `_decode` (brief document, profile, body, account key).

Requirement: S10-constraints S10-G15 "A stored item that cannot be read is returned as unreadable with its code and no fields, and the rest of the result stays"; S10-r1-accepted S10-R1-C6 binding behaviour "a stored value whose nesting is too deep for the read to process gives 200 with the item unreadable and the rest unchanged". The whole inspector read fails with 503, so "the rest of the result stays" does not hold.

Limits of the claim (why not higher than MINOR, and a note for the correction):
- The S10-R1-C6 list ("This covers:") names only brief document, profile and candidate body; the observed value is a sibling instance, not a listed one, and the contract defines no unreadable code or shape for an observed item (only three unreadable codes exist). The correction needs a decision on the shape (item withheld, member unavailable, or a new code).
- The recursive loader predates the ticket base; only the route that reaches it is new. Contract R34 requires existing `IngestedEvidence.read` callers unchanged.
- Depths 40 and 900 return 200 with the value shown, so the 32-level bound is not applied to observed values at all; only the Python recursion limit makes the read fail.

{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C3 — claude-2

Source: `votes/C3-claude-2.md` (full text below)

# C3 — vote of claude-2

Vote: REAL
Severity: MINOR (input is SYNTHETIC: SQL tamper of `field_assertions.value` only; no file in the tree and no documented caller stores a field value nested about 1,000 levels; adapters parse input with `json.loads`, which refuses that depth)
own_repro: true

## Evidence

Requirement: S10-constraints.md S10-G15 "A stored item that cannot be read is returned as unreadable with its code and no fields, and the rest of the result stays." S10-r1-accepted.md S10-R1-C6 (binding): "a stored value whose nesting is too deep for the read to process gives 200 with the item unreadable and the rest unchanged." Contract rows R20, R70, R116 apply the same class rule to policy, account_key, brief and body. The whole read failing with 503 does not keep "the rest of the result".

Probe (own file `votes/work-C3-claude-2/test_probe_c3.py`; fixture `workspace` and helpers of tests/test_workspace_inspector.py; `UPDATE field_assertions SET value=('[' * depth + ']' * depth)::jsonb` on the first `comparison_support.source_assertion_id` of the candidate, then `GET /api/v1/evidence/candidates/{id}`):

Command: `dbtest_lock.sh --managed review -- env PYTHONPATH=tests uv run --locked pytest -c pyproject.toml -p conftest <OUT>/votes/work-C3-claude-2/test_probe_c3.py -q -s -p no:cacheprovider` (run review-20261127094902-78834)

Literal output (status before, status after, content_state, error code, member count, body_state):

```
PROBE C3 depth 20 before 200 after 200 governed None members 1 body_state shown
PROBE C3 depth 32 before 200 after 200 governed None members 1 body_state shown
PROBE C3 depth 40 before 200 after 200 governed None members 1 body_state shown
PROBE C3 depth 900 before 200 after 200 governed None members 1 body_state shown
PROBE C3 depth 1200 before 200 after 503 source_free unavailable members 0 body_state None
PROBE C3 depth 3000 before 200 after 503 source_free unavailable members 0 body_state None
6 passed, 1 warning in 8.41s
```

Cause (read at the review head): `src/smi_ingestion/support/reader.py:23-31` `_json_value` recurses per nesting level with no depth guard; `src/smi_campaigns/reads.py` `_values` calls `IngestedEvidence.read` without a guard, and `STORED_DEPTH`/`_decode` cover only campaign-owned values. The S10 inspector route is new in the range, so the exposure is in range although the loader predates the base.

Limits of this vote: the contract names no unreadable code for an observed value, so the exact corrected shape (member withheld or value omitted) is not settled; the 503 for the whole read is the difference. S10-decided.md lists no known limit that covers it. Depths 40 and 900 are shown, not unreadable, so the 32 bound does not apply to observed values (not part of this candidate).

{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C4 — claude-1

Source: `votes/C4-claude-1.md` (full text below)

# C4 — voter claude-1

Vote: REAL. Severity: MINOR. Input: SYNTHETIC (SQL tamper of stored rows; no file or documented caller writes these values, so MINOR at most by REVIEW.md).

Evidence (own probe `votes/work-C4-claude-1/test_vote_c4.py`, real PostgreSQL, routes through `app.api.handle`; it prints and asserts nothing):
`dbtest_lock.sh --managed review -- env PYTHONPATH=tests uv run --locked pytest -c pyproject.toml -p conftest <OUT>/votes/work-C4-claude-1/test_vote_c4.py -q -s --no-header -p no:cacheprovider` -> `21 passed` (run `review-20261127094944-79810`). Literal output:
```
[evidence_sets.manifest = '{}' ; identical for '"x"', '[1]', expected_posts = 5001 digits]
VOTE index: status=503 state=source_free error=unavailable data_keys=[]
VOTE inspector member: status=503 state=source_free error=unavailable data_keys=[]
VOTE inspector zero-member: status=503 state=source_free error=unavailable data_keys=[]
[manifest untouched (control)]
VOTE index: status=200 ... data_keys=['campaigns', 'inputs', 'next_cursor'] ; inspector member: status=200 state=governed ; zero-member: status=200 state=source_free
[comparison with criteria_interpretation_id]
VOTE doc-bigint generated=True: status=503 error=unavailable      | generated=False: status=200 governed, human_keys=['brief_id', 'unreadable']
VOTE doc-string generated=True: status=503 error=unavailable      | generated=False: status=200 governed, human_keys=['brief_id', 'unreadable']
VOTE profile-list generated=True: status=503 error=unavailable    | generated=False: status=200 governed
VOTE profile-string generated=True: status=503 error=unavailable  | generated=False: status=200 governed
VOTE profile-bigint generated=True: status=503 error=unavailable  | generated=False: status=200 governed
VOTE usage-bigint generated=True: status=503 error=unavailable    | generated=False: status=200 governed
VOTE profile-deep generated=True: status=200 state=governed  profile_len= 6075 profile_head= {"interpretation_id": "...", "criteria": [[[[[[[[[[[[[[[[
VOTE control generated=True: status=200 state=governed  profile_len= 153
```
Requirement: S10-G27 / AC4 / S10-R1-C4 (a dataset whose count differs from its manifest gives 200 withheld `unavailable`, also for a zero-post candidate); AC1 (the index needs only the dataset count); contract AC4 `human` and S10-G15 ("A brief that cannot be read gives `human: {brief_id, unreadable: ...}`"; "the rest of the result stays"). The same brief tamper gives the contract result without generated criteria and 503 with it, so the difference is in the new callers: `reads.py:352-355` -> `store.read_interpretation` (`row['document'].get`, driver decode of `usage`/`executable_profile`), `reader.py:81` `dataset['manifest']['expected_posts']`, `workspace.py:177` -> `list_sets` (`reader.py:44-45`).
Weaker part: the 3,000-level `criteria_profile.criteria` is returned as claimed, but the contract states the 32-level rule for brief documents and profiles (AC3, S10-R1-C6), not for the generated profile by name; I count it as the same class, not as a separate requirement breach.
The loaders `list_sets` and `read_interpretation` are at the baseline; the S10 routes that call them and `check_dataset` are new in the range, so the 503 on the S10 reads is in scope.

{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C4 — claude-2

Source: `votes/C4-claude-2.md` (full text below)

# C4 — voter claude-2

Vote: REAL. Severity: MINOR. Input: SYNTHETIC (SQL tamper of stored rows; no documented caller writes these values). own_repro: true.

Requirement: S10-G15 "A stored item that cannot be read is returned as unreadable with its code and no fields, and the rest of the result stays"; contract AC4 `human` ("also when the comparison ran on generated criteria ... A brief that cannot be read gives `human: {brief_id, unreadable}`"); R116 "stored values deeper than 32 levels are unreadable"; S10-G27 / S10-R1-C4 (count that does not match the manifest gives 200 withheld `unavailable`); AC1 (index 200).
Code: `evidence_sets/reader.py:84` and `:45` index the driver-decoded manifest; `reads.py:352-355` calls `store.read_interpretation` (`store.py:160-177`), which driver-decodes document/profile/usage outside `_decode`/`STORED_DEPTH`.

Own probe: `votes/work-C4-claude-2/test_vote_c4.py` (real PostgreSQL, `app.api.handle`), run
`dbtest_lock.sh --managed review -- env PYTHONPATH=tests uv run --locked pytest -c pyproject.toml -p conftest <probe> -q -s --no-header -p no:cacheprovider` -> `2 passed` (run review-20261127094308-66804; the probe prints only). Literal output (error tails cut):
```
VOTE control index: status=200 state=source_free      VOTE control inspector: status=200 state=governed
VOTE manifest {} index: status=503 state=source_free error={"code": "unavailable", "phase": "request", "retry_kind": "same-read", ...
VOTE manifest {} inspector: status=503 ...   (same 503 pair for manifest "x" and expected_posts = 5000 digits)
VOTE profile "x" / no generated criteria (control): status=200 state=governed
VOTE profile "x" / generated criteria: status=503 state=source_free error={"code": "unavailable", ...
VOTE profile [1] / generated criteria: status=503     VOTE profile 5000 digits / generated criteria: status=503
VOTE usage 5000 digits / generated criteria: status=503   (controls without generated criteria: all 200 governed)
VOTE profile criteria depth 3000 / generated criteria: status=200 state=governed
   human keys: [brief_id, criteria, recorded_at, recorded_by, version] profile criteria: [[[[[[[[[[[[[[[[[[[[ len 6000
VOTE document "x" / no generated criteria (control): status=200 state=governed   control human keys: ['brief_id', 'unreadable']
VOTE document "x" / generated criteria: status=503 ...
VOTE document 5000 digits / control: 200, human keys ['brief_id', 'unreadable'] ; generated criteria: status=503
```
All three instances reproduce: manifest tampers give 503 on the index and the inspector; with `criteria_interpretation_id` set, document/profile/usage tampers give 503 where the same tamper gives the contract's 200 without it; a 3,000-level `criteria` value is returned in `derived.criteria_profile.criteria`.
Severity: reachable only by SQL tamper, so MINOR at most by REVIEW.md. The loaders are partly pre-existing, but the S10 routes that call them and `check_dataset` are new in the range.

{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C5 — claude-1

Source: `votes/C5-claude-1.md` (full text below)

# Vote C5 — voter claude-1

Vote: REAL. Severity: MINOR. Input: SYNTHETIC (SQL tamper of `campaign_briefs.executable_profile`; no documented writer stores such a value). own_repro: true.

Requirement: contract AC3 / R116 and `docs/local-review.md:532`: only a stored value "nested deeper than 32 levels cannot be read"; S10-G15: an unreadable item is returned as unreadable "and the rest of the result stays". So a profile of 32 levels or less is readable and must be shown, or the brief must be reported as `campaign_brief_unreadable` with the rest of the detail kept.
Code: `src/smi_campaigns/reads.py:30,43-51` counts 32 levels inside the stored value and `_decode` (`:54-62`) accepts any integer `json.loads` accepts; `src/smi_review/static/client/api.mjs:75-76` fails at 32 levels of the whole response (the envelope adds 4 levels above the profile) and `:83` fails on a non-finite number. The catch in `request` turns both into the generic `unavailable` error.

Probe (own files in OUT/votes/work-C5-claude-1/): `test_c5_vote.py` sets the profile by SQL to `{"x": [[...]]}` of N levels in total, or `{"n": 1e400 as a 401-digit integer}`, and reads `GET /api/v1/campaigns/{id}` through `ReviewApp`; `client.mjs` feeds each literal response body to the real `createApi(...).read`.
Command 1: `dbtest_lock.sh --managed review -- env PYTHONPATH=tests uv run --locked pytest -c pyproject.toml -p conftest <work>/test_c5_vote.py -q -s -p no:cacheprovider`
```
VOTE control: status=200 unreadable=None bytes=3139
VOTE levels28: status=200 unreadable=None bytes=3190
VOTE levels32: status=200 unreadable=None bytes=3198
VOTE levels33: status=200 unreadable=campaign_brief_unreadable bytes=2004
VOTE int401: status=200 unreadable=None bytes=3537
1 passed, 1 warning in 2.12s
```
Command 2: `node <work>/client.mjs <tree>/src/smi_review/static/client/api.mjs <work>/shapes.json`
```
VOTE client control: server=200 nesting=7 -> kind=read code=null briefs=1
VOTE client levels28: server=200 nesting=32 -> kind=read code=null briefs=1
VOTE client levels32: server=200 nesting=36 -> kind=error code=unavailable briefs=null
VOTE client levels33: server=200 nesting=6 -> kind=read code=null briefs=1
VOTE client int401: server=200 nesting=7 -> kind=error code=unavailable briefs=null
```
Result: confirmed for the 401-digit integer and for 32 stored levels. Correction of the candidate's range: by my count of levels (the profile object is level 1) the client fails for 29 to 32 stored levels (response nesting 33 to 36); 28 levels still reads. The hunter's "depth 28" most likely counts the nested value below the profile key, so the defect is the same.
Not measured: the document extra-key and inspector `criteria_profile` instances the candidate lists.

{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C5 — claude-2

Source: `votes/C5-claude-2.md` (full text below)

# Vote C5 (voter claude-2)

Vote: REAL. Severity: MINOR. Input: SYNTHETIC (SQL tamper of `campaign_briefs.executable_profile`; no documented writer stores these values). Own reproduction: yes, at e081f29 (contains 88dc5235a2a9).

Evidence. The server bound `STORED_DEPTH = 32` (reads.py:30, `_too_deep`) counts levels inside the stored value only. The client `boundedJson` (api.mjs:74-76) fails at a whole-response nesting above 32, and api.mjs:81-84 fails on a non-finite number. docs/local-review.md:532 says only values deeper than 32 levels are unreadable, and :582 says JSON nesting has a limit of 32. The server therefore emits a 200 "readable" detail that is over its own API nesting limit, and the client drops the whole response. AC3/S10-G15 ("the rest of the result stays") is not met in the client.

Probe 1: `votes/work-C5-claude-2/test_c5_probe.py`. It sets the profile to `{"x": [[...]]}` (N levels in total) or to `{"x": <401-digit int>}`, then calls GET /api/v1/campaigns/{id}. Run with `dbtest_lock.sh --managed review -- env PYTHONPATH=tests uv run --locked pytest -c pyproject.toml -p conftest <probe> -q -s -p no:cacheprovider`:
```
PROBE control: status=200 brief_unreadable=None response_nesting=7
PROBE obj_depth28: status=200 brief_unreadable=None response_nesting=32
PROBE obj_depth32: status=200 brief_unreadable=None response_nesting=36
PROBE obj_depth33: status=200 brief_unreadable=campaign_brief_unreadable response_nesting=6
PROBE obj_bigint401: status=200 brief_unreadable=None response_nesting=7
6 passed
```
Probe 2: `node votes/work-C5-claude-2/probe_client.mjs bodies.json` gives those exact response bodies to the real `createApi` from src/smi_review/static/client/api.mjs:
```
CLIENT control: server=200 -> kind=read error=null briefs=1
CLIENT obj_depth28: server=200 -> kind=read error=null briefs=1
CLIENT obj_depth32: server=200 -> kind=error error=unavailable briefs=null
CLIENT obj_depth33: server=200 -> kind=read error=null briefs=1
CLIENT obj_bigint401: server=200 -> kind=error error=unavailable briefs=null
```
Note: in my fixture, a profile of 28 levels still fits the client limit (response nesting 32). Profile levels 29 to 32 (response nesting 33 to 36) and the huge integer fail the whole detail. The range is a little narrower than the hunter's "28 to 32", but the defect is the same. A depth-33 value, in contrast, is reported as unreadable, and the rest stays.
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C6 — claude-1

Source: `votes/C6-claude-1.md` (full text below)

# C6 vote — voter claude-1

Vote: REAL. Severity: MINOR. Input: REAL (static; every unreadable stored body gives the same result). own_repro: true.

## Evidence

Own probe (source tree, read-only):
`git grep -n -i "candidate_body_unreadable" 88dc5235a2a9 -- src tests docs tools`

Literal output (paths shortened, the commit prefix removed):
- `docs/local-review.md:531`: `body_state` is one of `purged`, `unreadable` (`candidate_body_unreadable`), ...
- `src/smi_campaigns/reads.py:39`: `CANDIDATE_BODY_UNREADABLE = 'candidate_body_unreadable'`
- `src/smi_review/static/client/catalogs.mjs:98` and `:217`: `'inspector.code.candidate_body_unreadable': ...` (EN, KO)
- `src/smi_review/static/client/workspace.mjs:39`: `candidate_body_unreadable: tr => tr.t('inspector.code.candidate_body_unreadable'),`
- `tests/test_workspace_inspector.py:907`: a doc-string presence assertion only.

The constant has a definition and no use. The two sibling codes have emitters (`reads.py:124`, `:163`, `:209` and `:334`).
`reads.py:339-340` gives only `body_state = 'unreadable'` for an unreadable body.
`workspace.mjs:279` shows the body case through `codeText(BODY_TEXT, data.body_state)`; `CODE_TEXT` is read only from
`metadata.exclusion`, `data.selection.unreadable` and `data.human.unreadable` (`:263`, `:277`, `:314`). Thus the
`inspector.code.candidate_body_unreadable` text cannot be shown.

Requirement text:
- Constraint S10-G15: "A stored item that cannot be read is returned as unreadable with its code and no fields".
- Contract AC4: "`unreadable` (stored body cannot be read; code `candidate_body_unreadable`) [S10-G15]".
- Contract R96: "Each unreadable code and the exclusion code emitted by its owner -> the client shows its own catalog text".
  For this code the owner emits nothing, so R96 has no case for it, and no test covers it.

Limits on the severity: contract rows R21 and R116 require only `body_state: "unreadable"`, and the code gives that.
AC9 requires the client map entry, and the entry is there. The EN and KO text of `inspector.code.candidate_body_unreadable`
and `inspector.body.unreadable` are the same, so no user sees a wrong value. The difference is a code list (docs,
contract AC9, client map) that names a code that no response carries: a reader of `docs/local-review.md:531` can expect
that string in the response. This is doc/registry drift, not a wrong result. MINOR.

{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C6 — claude-2

Source: `votes/C6-claude-2.md` (full text below)

# C6 vote — voter claude-2

Vote: REAL. Severity: MINOR. Input: REAL (static; every unreadable stored body takes the same path). own_repro: true.

Evidence (own probe, run in the source tree at the review head):

`git grep -n -i "candidate_body_unreadable" 88dc5235a2a9 -- src tests docs tools`
```
docs/local-review.md:531:- `body_state` is one of `purged`, `unreadable` (`candidate_body_unreadable`), ...
src/smi_campaigns/reads.py:39:CANDIDATE_BODY_UNREADABLE = 'candidate_body_unreadable'
src/smi_review/static/client/catalogs.mjs:98:    'inspector.code.candidate_body_unreadable': 'The saved candidate assessment cannot be read.',
src/smi_review/static/client/catalogs.mjs:217:    'inspector.code.candidate_body_unreadable': '...',
src/smi_review/static/client/workspace.mjs:39:  candidate_body_unreadable: tr => tr.t('inspector.code.candidate_body_unreadable'),
tests/test_workspace_inspector.py:907:   '`campaign_brief_unreadable`', '`candidate_body_unreadable`', '`candidate_identity_unreadable`',
```
- The constant has one occurrence in `src` (its definition). The two sibling codes are emitted (`reads.py:124,163,209` and `:334`); the body branch at `reads.py:339-340` sets only `body_state = 'unreadable'`.
- Client: `workspace.mjs:279` renders `body_state` through `BODY_TEXT` only; `CODE_TEXT` is read only for `metadata.exclusion` (263), `selection.unreadable` (277) and `human.unreadable` (314). The `inspector.code.candidate_body_unreadable` text can never be shown.
- `git grep candidate_body_unreadable 8761748e... -- src docs tests` gives nothing: not pre-existing.

Requirement text:
- Constraint S10-G15: "A stored item that cannot be read is returned as unreadable with its code and no fields". The body is returned as unreadable without its code.
- Contract AC4 `body_state`: "`unreadable` (stored body cannot be read; code `candidate_body_unreadable`) [S10-G15]"; AC9 lists it as one of three unreadable codes; R96 "Each unreadable code ... emitted by its owner" cannot be met for this code because no owner emits it.
- `docs/local-review.md:531` pairs the state with a code that no response holds (doc drift).

Severity reasoning: R21 and R116 (the rows that pin the response) expect only `body_state: "unreadable"` and pass; the user sees the same sentence through `inspector.body.unreadable`. No wrong value reaches a user and no acceptance row fails, so this is a code-list/doc drift: MINOR. Weaker reading that I rejected: AC4 names the code only as a label of the state; S10-G15 ("with its code") and R96 ("emitted by its owner") speak against it.

{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C7 — claude-1

Source: `votes/C7-claude-1.md` (full text below)

# C7 — voter claude-1

Vote: REAL. Severity: MINOR. Reproduction input: SYNTHETIC. own_repro: true (mapping level only).

Evidence
- `src/smi_review/workspace.py:150-151` at 88dc5235a2a9: `if error.code.endswith('not_found'): return ApiFault(NOT_FOUND, 404, RETRY_SAME_READ)`; the fallback for other owner codes is 503 `unavailable`.
- `src/smi_campaigns/reads.py:301-306` catches only `synthetic_evidence_excluded` and `evidence_set_incomplete` and re-raises the rest; the knowledge `validity` call (reads.py:278) and `_values` are outside any catch. So the owner integrity codes reach `_owner_fault` unchanged.
- Requirement: contract AC4 Errors (line 90) "A missing or foreign-workspace candidate gives 404 `not_found`"; AC9 (line 140) "a 404 shows `inspector.notFound`, other errors show `inspector.state.unavailable`". For an existing candidate whose owner rows do not resolve, the candidate is not missing, yet the client would show "not found". REVIEW.md class: a code list one module emits and another does not know.
- Own probe (`votes/work-C7-claude-1/probe_c7.py`: `ReviewWorkspace.evidence` with a stub campaigns owner that raises each code), run as
  `dbtest_lock.sh --managed review -- env PYTHONPATH=src uv run --locked python <probe>`; literal output:
  ```
  comparison_candidate_not_found -> {'code': 'not_found', 'status': 404, 'retry_kind': 'same-read'}
  ingested_support_not_found -> {'code': 'not_found', 'status': 404, 'retry_kind': 'same-read'}
  evidence_set_member_not_found -> {'code': 'not_found', 'status': 404, 'retry_kind': 'same-read'}
  evidence_set_not_found -> {'code': 'not_found', 'status': 404, 'retry_kind': 'same-read'}
  knowledge_interpretation_not_found -> {'code': 'not_found', 'status': 404, 'retry_kind': 'same-read'}
  knowledge_query_member_not_found -> {'code': 'not_found', 'status': 404, 'retry_kind': 'same-read'}
  knowledge_query_result_not_found -> {'code': 'not_found', 'status': 404, 'retry_kind': 'same-read'}
  invalid_support_selection -> {'code': 'unavailable', 'status': 503, 'retry_kind': 'same-read'}
  invalid_interpretation_selection -> {'code': 'unavailable', 'status': 503, 'retry_kind': 'same-read'}
  ```
- Why synthetic, and MINOR at most: `git grep "DELETE FROM" 88dc5235a2a9 -- src` gives nothing; `comparison_support` has foreign keys to `source_observations`, `field_assertions` and `knowledge_assertions`, and `comparison_drafts.knowledge_query_result_id` to `knowledge_query_results` (`src/smi_campaigns/schema.sql:58-64,119`). No tracked writer or documented user path produces a support row whose owner row does not resolve; only direct SQL (for example deleting `evidence_set_members` / `evidence_sets` rows, which `dataset_id TEXT` does not protect) can. The contract does use direct-SQL corruption as test input (R18, R60, R71), so the state is in the class the ticket covers.
- Limit: I did not build a database state that raises these codes through HTTP; my probe shows the mapping and the code path shows the propagation.

{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C7 — claude-2

Source: `votes/C7-claude-2.md` (full text below)

# Vote C7 — voter claude-2

- Vote: REAL
- Severity: MINOR
- Input: SYNTHETIC (mapping-level reproduction only; no documented path produces the database state)

## Evidence

Code at the review head, `src/smi_review/workspace.py:150-155`: `_owner_fault` returns 404 `not_found` for every
`EvidenceError` whose code ends in `not_found`; all other codes except the preference conflict fall to 503 `unavailable`.
`ReviewWorkspace.evidence` passes every `EvidenceError` of `read_candidate_evidence` to it. That read re-raises owner
codes other than `synthetic_evidence_excluded` and `evidence_set_incomplete` (`src/smi_campaigns/reads.py`, the `raise`
after the two withheld cases), and its other owner calls (`KnowledgeQueries.validity`, `read_interpretation`, `_values`) are not guarded.

Requirement: contract AC4 Errors, "A missing or foreign-workspace candidate gives 404 `not_found`." The codes below
are raised after the candidate row was found in the caller's workspace, so the candidate is not missing.

Own probe (`votes/work-C7-claude-2/probe_c7.py`, calls `_owner_fault(EvidenceError(code))`):
`dbtest_lock.sh --managed review -- uv run --locked python <work dir>/probe_c7.py`, literal output:
```
comparison_candidate_not_found -> 404 not_found
campaign_not_found -> 404 not_found
ingested_support_not_found -> 404 not_found
evidence_set_member_not_found -> 404 not_found
evidence_set_not_found -> 404 not_found
knowledge_interpretation_not_found -> 404 not_found
knowledge_query_member_not_found -> 404 not_found
knowledge_query_result_not_found -> 404 not_found
criteria_interpretation_not_found -> 404 not_found
invalid_interpretation_selection -> 503 unavailable
invalid_support_selection -> 503 unavailable
```
`criteria_interpretation_not_found` (`smi_campaigns/store.py:168`, reached through `store.read_interpretation` in the same read) is a seventh instance the candidate does not list.

Limits: I did not raise these codes through HTTP. `comparison_support` has foreign keys to `source_observations`,
`field_assertions` and `knowledge_assertions`, and `git grep` finds no `DELETE FROM` for the owner tables in `src` or `tools`,
so only direct SQL tampering produces the state. That makes the input synthetic, hence MINOR at most (REVIEW.md).
The contract does not name a status for these owner failures; the claim rests on AC4 limiting 404 to a missing candidate.

{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C8 — claude-1

Source: `votes/C8-claude-1.md` (full text below)

# C8 — voter claude-1

Vote: PRODUCT DECISION. Severity: MINOR (doc wording only; no code behaviour is wrong). Input: REAL (R40, R47 inputs).

The facts of the candidate reproduce, but both sides follow the approved contract, and the contract disagrees with itself.

Evidence:
1. `src/smi_review/api/AGENTS.md:13` at the review head: "a withheld envelope carries only `selection {kind, candidate_id}` and the closed `reason` (`restricted` or `unavailable`)". Not in the baseline (`git show 8761748:src/smi_review/api/AGENTS.md | grep -c "carries only"` gives 0; at 88dc523 it gives 1).
2. Contract AC14 (S10-contract.md:192) prescribes this sentence for this file word for word ("Each file contains the statement given, in this meaning"). Row R25 checks that each file contains its AC14 statement. The file complies.
3. Contract AC7 (S10-contract.md:116-119) says the withheld `data` "has exactly these keys": `selection, reason, availability, members` (every member blocked); `selection, reason, exclusion` (synthetic); `selection, reason` (invalid metadata or manifest mismatch). Rows R40, R47, R61 repeat this. The code complies (`src/smi_campaigns/reads.py:201-203`, `:303`, `:305`, `:322`).
4. Own probe (pure helper, no database rows), `OUT/votes/work-C8-claude-1/probe.py`, run as
   `dbtest_lock.sh --managed review -- env PYTHONPATH=src uv run --locked python <probe.py>` (run review-20261127094410-71288, code 0). It prints the sorted `data` keys of `reads._withheld` for the three call shapes of lines 303, 322 and 305:
   ```
   ['exclusion', 'reason', 'selection']
   ['availability', 'members', 'reason', 'selection']
   ['reason', 'selection']
   ```
   So in two of three cases the envelope carries more than the two keys the AGENTS.md sentence names.
5. S10-constraints.md S10-G9 says only that a withheld envelope "carries one closed, source-free reason field"; no constraint or decided point settles the word "only". `docs/local-review.md:534` states the AC7 form (members, `exclusion`).

The two readings:
- A (not a finding): AC14 fixes the sentence; "only" means no source value and no other selection key (the S10-G11 rule: no `account_key`, no `origin`). The implementor wrote what the contract requires, and a change would break R25.
- B (MINOR doc drift): AGENTS.md must state the behaviour of the code; by AC7 the sentence is false for the blocked-member and synthetic cases, and it must name `availability`, `members` and `exclusion`.
The owner must say which AC governs the sentence (keep AC14 verbatim, or amend AC14 to the AC7 key list). If B is chosen, the severity is MINOR.

{"candidate":"C8","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

---

## C8 — claude-2

Source: `votes/C8-claude-2.md` (full text below)

# C8 — vote by claude-2

Vote: REAL. Severity: MINOR (doc drift that misstates behaviour). Input: REAL (R40 and R47 inputs). own_repro: true.

Evidence:
1. Doc at the review head: `git grep -n "carries only" 88dc5235a2a9 -- src/smi_review/api/AGENTS.md` gives line 13:
   "a withheld envelope carries only `selection {kind, candidate_id}` and the closed `reason` (`restricted` or `unavailable`)".
   The baseline 8761748 file has no such sentence (count 0), so the sentence is new in the range.
2. Code: `src/smi_campaigns/reads.py:201-203` `_withheld(..., **fields)` merges extra fields into `data`;
   `:303` passes `exclusion=SYNTHETIC_EVIDENCE_EXCLUDED`; `:322` passes `availability='unavailable', members=members`.
3. Own probe (`votes/work-C8-claude-2/test_probe_c8.py`, asserts `sorted(body['data']) == ['reason','selection']`
   for (a) every member revoked and (b) one synthetic member without `synthetic=true`), run with
   `dbtest_lock.sh --managed review -- env PYTHONPATH=tests uv run --locked pytest -c pyproject.toml -p conftest <probe> -q -s -p no:cacheprovider`:
   ```
   E  AssertionError: assert ['availabilit..., 'selection'] == ['reason', 'selection']
   E    At index 0 diff: 'availability' != 'reason'
   E    Left contains 2 more items, first extra item: 'reason'
   E  AssertionError: assert ['exclusion',..., 'selection'] == ['reason', 'selection']
   E    At index 0 diff: 'exclusion' != 'reason'
   E    Left contains one more item: 'selection'
   FAILED ::test_probe_all_blocked    FAILED ::test_probe_synthetic
   ```
   (The probe star-imports the fixtures of `tests/test_workspace_inspector.py`, so that module's 142 tests also ran and passed.)
4. Why REAL and not PRODUCT DECISION: the behaviour is settled. Contract AC7 "Withheld envelope. `data` has exactly these keys"
   lists `availability` + `members` (every member blocked) and `exclusion` (synthetic); rows R40, R47, R58, R61 pin them;
   constraint S10-G8 requires the synthetic-evidence-excluded reason. Only the envelope with reason `unavailable` has the two keys alone.
   `docs/local-review.md` states the extra fields correctly. So the AGENTS.md word "only" misstates what the code does
   (REVIEW.md: "Docs, ADRs, AGENTS.md ... that state behaviour the code no longer has").
5. Caveat: the sentence is the one contract AC14 prescribes, so the contract conflicts with itself (AC14 against AC7).
   AC14 allows a change of wording ("in this meaning"), so a correct sentence is possible without a behaviour change.
   No runtime effect; one instance. MINOR at most.

{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## Votes (machine-readable)

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
