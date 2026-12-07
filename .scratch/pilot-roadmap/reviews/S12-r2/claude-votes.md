# S12 round 2 — blind votes (Claude review lead fallback)

Two fresh independent voters per candidate (claude-1, claude-2), at most three running at a time; each got only votes/candidate-C<n>.md, OUT/inputs/*, REVIEW.md, edge-case-catalog.md and templates/voter.md; each wrote its own votes/C<n>-claude-<v>/vote.md (probes and logs in the same directory). Candidates: candidates.md. Votes are copied verbatim below.

---

## C1 — claude-1 (source: votes/C1-claude-1/vote.md)

# C1 — voter claude-1

Vote: REAL
Severity: MINOR

Evidence:
- Requirement: S12-Q3 (binding) "bound any other brief list so that an exact brief read always stays at or below 1 MiB"; AC5 and AC6 (each page at most 1,048,576 bytes); the text-cut rule and S12-R1-C67 say dates are never cut. `check_brief` (src/smi_review/decisions/commands.py:80-101) has no bound on `publication_from` or `publication_to`. `_EXEMPT` (src/smi_review/workspace.py:32-36) keeps them uncut. `json_response` (src/smi_review/api/contracts.py:237) refuses a body over MAX_BYTES with 500 `response_too_large`. The result: R1 saves a brief that the reads cannot return.
- Own reproduction: probe votes/C1-claude-1/probe_c1.py, real F12 producers, public R1/R5, one long `publication_from`:
  `PATH="$PATH:/opt/miniconda3/bin" .../tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests uv run --locked pytest -p no:cacheprovider -p conftest -q -s --basetemp=$D/tmp $D/probe_c1.py`
  ```
  digits 600000 R1 request bytes 600838
  R1 200; R5 200
  R9 200 None bytes 602619 date copies in body 1
  R13?limit=1 200 None bytes 604967 date copies in body 1
  R14?limit=1 200 None bytes 610201 date copies in body 1
  digits 1040000 R1 request bytes 1040838
  R1 200; R5 200
  R9 200 None bytes 1042619 date copies in body 1
  R13?limit=1 200 None bytes 1044967 date copies in body 1
  R14?limit=1 500 response_too_large bytes 374
  2 passed
  ```
  Each read echoes the date one time and adds about 1.8 KB (R9), 4.1 KB (R13) or 9.4 KB (R14) of fixed overhead. A request near the 1 MiB request cap is therefore admitted, but R14 at `limit=1` cannot return it. Paging does not help, because the date is in `result_statement.time_window`, outside the paged list. With a slightly longer date (the hunter's 1,046,000 digits), R9 and R13 also fail. I did not rerun that variant.
- Reachable and real: the documented public R1 path accepts the input (no SQL tamper), so it is not synthetic under REVIEW.md.
- Why MINOR and not MAJOR: a date with about 10^6 fractional digits is a rare input. The enumerated "largest valid input" of AC5, AC6 and AC8 (criteria, product, account and text bounds) is met: the C8 fix and E69/E78 hold. AC8 lists no date bound, and the C7 instruction calls a date write bound "non-binding". This case therefore falls under "wrong result on a rare reachable input" (MINOR). It is not the same enumerated class as the accepted C8 MAJOR, so the PARTIAL rule does not keep MAJOR. The obvious correction is a write-side length bound (400 `invalid_brief.publication_from/_to`). That refuses the input and does not cut it, so it is consistent with "never cut brief input".
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C1 — claude-2 (source: votes/C1-claude-2/vote.md)

# C1 vote — claude-2

Vote: REAL
Severity: MINOR (real but rare input; I do not apply the partial-correction rule, see below)

Evidence:
- Own probe `votes/C1-claude-2/probe_c1.py` runs R1, R5 and the GETs over the loopback HTTP server (`served`), so the server's 1,048,576-byte request check is included. Command (from the tree):
  `PATH="$PATH:/opt/miniconda3/bin" .../tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests uv run --locked pytest -p no:cacheprovider -p conftest -q -s $D/probe_c1.py --basetemp=$D/tmp`
  Literal output (run review-20261208014353-50641, source_sha 9ad03c9):
  600000 R1 (loopback HTTP) 200 600721 brief bytes / R5 200 generated / R9, R13 and R14 at ?limit=1, default and ?limit=23: all 200 None
  1046000 R1 (loopback HTTP) 200 1046721 brief bytes
  1046000 R5 200 generated
  1046000 R9 500 response_too_large
  1046000 R13?limit=1 500 response_too_large / R14?limit=1 500 response_too_large
  1046000 R13 500 response_too_large / R14 500 response_too_large
  1046000 R13?limit=23 500 response_too_large / R14?limit=23 500 response_too_large
- Cause in the code: `check_brief` (`src/smi_review/decisions/commands.py:80-101`) has no bound for `publication_from`/`publication_to`. `workspace.py:36` exempts both dates from the text cut, as C7/S12-R1-C67 require. `json_response` (`api/contracts.py:237`) then refuses the whole body. Paging cannot help, because the date is in the top-level `time_window`/`document` and not in the paged list.
- Why REAL: R1 admits and saves the brief (200, no `invalid_brief.*`). After that, the saved brief and shortlist can never be reopened. This conflicts with AC16 and AC5 (R9, R13 and R14 must return the saved brief and shortlist) and with S12-Q3 ("an exact brief read always stays at or below 1 MiB"). Edge-case catalog class 10 lists "the longest echoed value" at the smallest, default and largest bound, with HTTP 200 expected. A public route makes the input (a documented user path), so it is not synthetic under REVIEW.md.
- Why MINOR, not MAJOR: the input needs a timestamp of more than about 0.5 million characters. That is a rare reachable input (REVIEW.md MINOR). I do not apply the partial-correction rule. The binding C8 sentence covers "the largest valid input (AC6 bounds, 100 selected items)", and AC8's enumerated bounds do not include dates. The round 1 note says "a write-side length bound for dates is not in AC8 and is non-binding". So this is a new composition that the C7 exemption caused, and it does not fail the same binding sentence again. Whether to refuse long dates at R1/R2 or to bound them some other way is a fix choice. It does not change the verdict.
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C2 — claude-1 (source: votes/C2-claude-1/vote.md)

# C2 vote (claude-1)

Vote: REAL
Severity: MINOR

Evidence:
- Binding rule S12-G2 (constraints): "with the largest valid input, each page must stay at or below 1 MiB"; S12-R1-C8: shortlist pages "so that each page stays at or below 1 MiB". The brief validator accepts the input: `text()` at src/smi_campaigns/contracts.py:23-24 is `isinstance(value, str) and bool(value.strip())`, and U+0001 is not stripped. The transport (src/smi_review/api/contracts.py:236) uses `json.dumps(..., ensure_ascii=False)`, so each U+0001 becomes 6 bytes (`\u0001`), and 😀 stays 4 bytes.
- My repro (copy of the hunter's test plus an emoji control test in its own stack), at review head:
  `dbtest_lock.sh --managed review -- uv run --locked python -m pytest -p no:cacheprovider -s -q --basetemp=$D/tmp $D/probe_c2.py`
  ```
  control_request_bytes 336449
  control_start 200 None
  control_recommend 200 None
  control_selected_count 23
  control_read shortlists 1 200 384237 None
  control_read shortlists 20 500 374 {'code': 'response_too_large', ...}
  control_read shortlists 23 500 374 {'code': 'response_too_large', ...}
  control_read comparisons 1 200 375188 None
  control_read comparisons 20 200 1033613 None
  control_read comparisons 23 500 374 {'code': 'response_too_large', ...}
  emoji_start 200
  emoji_read shortlists 20 200 787023
  emoji_read shortlists 23 200 869760
  emoji_read comparisons 20 200 727811
  emoji_read comparisons 23 200 802354
  2 passed
  ```
- A brief that R1 saved gives a saved shortlist that R14 cannot open at its default page (limit 20) or at its maximum (23). R13 also fails at limit 23. This is a wrong result, and the public user path (R1, then R5) reaches it, so the input is not synthetic under the REVIEW.md definition.
- Why MINOR and not MAJOR or BLOCKER: AC5 and AC6 define the largest valid input as "all 4-byte characters". Under that definition the ACs pass (emoji pages are at most 869,760 bytes). The C8 correction instruction also named "four-byte code points", so this is not a PARTIAL of C8 under that instruction. The fault needs criterion text made almost entirely of C0 control characters (other than \t \n \r \b \f), which is rare. The contract's "4-byte" premise is wrong as a worst case, but the binding G2 sentence still covers this input. That makes it a wrong result on a rare reachable input (MINOR).

{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C2 — claude-2 (source: votes/C2-claude-2/vote.md)

# C2 vote — claude-2

Vote: REAL
Severity: MAJOR (PARTIAL of accepted round 1 MAJOR C8; REVIEW.md checkpoint-10 rule keeps MAJOR)

Evidence:
- Binding text: S12-R1-C8 "selected items come in pages (1 to 23, default 20) so that each page stays at or below 1 MiB";
  S12-G2 "with the largest valid input, each page must stay at or below 1 MiB". AC8 limits criteria only by code-point
  count (id <=100, label/value <=500) and R1 has no control-character rule. JSON escapes U+0001 as 6 bytes, so a valid
  brief is byte-larger than the contract's "all 4-byte characters" example. The contract parenthetical is a derived
  test case; it does not narrow the owner's "largest valid input" rule. AC5/AC16 also require R14 to return the saved shortlist.
- Input is real by the REVIEW.md definition: the public R1 API (a documented caller path) accepts it, and R5 saves the shortlist.
  No SQL tamper. Rare in practice (500 control chars per label), but C8 was an accepted MAJOR, and the same
  binding sentence still fails on real input, so the partial-correction rule applies.
- Own reproduction (my probe: 50 criteria, id 98x U+0001 + 2 digits, label/value 500x U+0001, build_f12 large=19;
  control run with U+1F600 in the same layout):
  PATH="$PATH:/opt/miniconda3/bin" dbtest_lock.sh --managed review -- uv run --locked python -m pytest -p no:cacheprovider -s -q \
    --basetemp=OUT/votes/C2-claude-2/tmp OUT/votes/C2-claude-2/probe_c2.py
  ctl_all R1 200 None / ctl_all R5 200 None / ctl_all selected_count 23
  ctl_all shortlists ?limit=1 200 384237 None
  ctl_all shortlists (default) 500 374 response_too_large
  ctl_all shortlists ?limit=20 500 374 response_too_large
  ctl_all shortlists ?limit=23 500 374 response_too_large
  ctl_all comparisons (default) 200 1033612 None
  ctl_all comparisons ?limit=23 500 374 response_too_large
  emoji shortlists (default) 200 787023 / ?limit=23 200 869760; emoji comparisons ?limit=23 200 802354
  2 passed in 11.61s
- Location: src/smi_campaigns/reads.py:710-711 (COMPARISON_PAGE_LIMIT = 23, SHORTLIST_PAGE_LIMIT = 23; the page size assumes
  at most 4 bytes per code point). The default R14 page (no limit) fails, so a saved shortlist cannot be read at its default bound.
  The fix choice (lower the bounds, or refuse control characters at R1) is a remedy decision, not a reason to doubt the defect.

{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}

---

## C3 — claude-1 (source: votes/C3-claude-1/vote.md)

# C3 vote (claude-1)

Vote: REAL
Severity: MAJOR. This is a PARTIAL of the accepted MAJOR S12-R1-C8. It fails the same binding sentence ("each page stays at or below 1 MiB") on real input, so the checkpoint-10 partial-correction rule keeps it MAJOR.

Evidence:
- Requirement: S12-R1-C8, S12-G2 ("with the largest valid input, each page must stay at or below 1 MiB, so lower the maximum page size") and AC5/AC6 ("Each page is at most 1,048,576 bytes for the largest valid input"). docs/local-review.md:84 says "A worst page of 23 items stays at or below 1 MiB". R13/R14 `criteria` is "the criteria of the pinned executable profile", and AC1 lets R4/R5/R8 pin a succeeded interpretation.
- Admitted input: `src/smi_campaigns/interpretation/__init__.py:41-56` admits 1–20 additions, each string ≤ 500 code points. The ID becomes `generated:<uuid>:<id>`, so G1's 100-code-point limit on human IDs does not apply to it. A documented operator path can produce it: `routes.model.criteria` in pilot configuration (`settings.py:277-288` allows up to 20 entries with no ID length limit) through FixtureResponsesTransport. The scripted transport in docs/user-guide.md is a second path. `responses/__init__.py:62` allows `max_output_tokens` up to 10000. So the input is real, not synthetic.
- Fixed bounds: `reads.py:712-713` sets COMPARISON_PAGE_LIMIT = SHORTLIST_PAGE_LIMIT = 23, and R14 defaults to 20. `decision-results.mjs:45` (`readAllSelected`) always sends `limit=23`.
- My probe: OUT/votes/C3-claude-1/c3_probe.py (log c3_probe.log). It uses 50 worst-case human criteria (AC6 bounds, emoji) and F12 with large=19, then sends R3 with 20 additions, then R4 and R5 with that interpretation. Command:
  PATH="$PATH:/opt/miniconda3/bin" dbtest_lock.sh --managed review -- uv run --locked pytest -c pyproject.toml -p no:cacheprovider -s -q --basetemp $D/tmp $D/c3_probe.py
  ID 500 R3 200 succeeded
  ID 500 R13 limit 20 200 994666 70 None
  ID 500 R13 limit 23 500 374 0 response_too_large
  ID 500 R5 200 generated
  ID 500 R14 default 500 374 0 response_too_large
  ID 500 R14 ?limit=1 200 290381 1 None
  ID 500 R14 ?limit=23 500 374 0 response_too_large
  Control, same setup with 100-character generated IDs: R13 limit 23 200 915309; R14 default 200 890094; R14 limit 23 200 987170.
- Conclusion: the page limits fit the 50-criteria human worst case only. With an admitted interpretation, the default R14 page and the R13/R14 limit-23 pages give HTTP 500 `response_too_large`. The shortlist cannot be reopened on its default page, and the curation prefill (limit 23) fails. The failure comes from the generated-ID length (up to 547 code points) that the interpretation owner admits. That ID is repeated in every judgment reference. The hunter's numbers match mine.
- Note on the counter-reading: AC6 lists only the human bounds in its parenthesis. But S12-G2 and S12-R1-C8 bind the largest valid input, and an interpreted profile is a valid input that the contract requires S12 to accept and reopen (AC1, AC16). The list in AC6 does not exempt it.
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

---

## C3 — claude-2 (source: votes/C3-claude-2/vote.md)

# C3 vote: claude-2

Vote: REAL
Severity: MINOR

Evidence:
- Requirement: S12-G2 (binding) says "with the largest valid input, each page must stay at or below 1 MiB". S12-R1-C8 says R14 pages of 1 to 23 must each stay at or below 1 MiB. docs/local-review.md:85 says "A worst page of 23 items stays at or below 1 MiB", with no exception for an interpretation. AC1 lets R4 and R5 select a succeeded interpretation. The owner `_interpret` (src/smi_campaigns/interpretation/__init__.py:41-56) accepts 1 to 20 additions with each field up to 500 code points. It then adds `generated:<uuid>:` to each ID. The 100-code-point ID limit (S12-G1) applies only to human writes. So a profile of 50 + 20 criteria with IDs of about 547 code points is a valid, executable input.
- Contract gap: AC6, E69, E78 and the C8 correction define "largest valid input" as 50 human criteria only. The implementation passes that narrower case. The page bounds (R13 limit up to 50, default 20; R14 limit 1 to 23, default 20) were sized for it.
- My own full-route reproduction uses real PostgreSQL through dbtest_lock. It uses 50 human criteria at the AC8 bounds (all 4-byte characters) and only 8 generated additions. Each addition ID is 500 emoji, with label "Generated optional" and value "x". The simulated transport stays inside the fixture's own max_response_bytes of 20000.
  Command: `PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 .../tools/dbtest_lock.sh --managed review -- uv run --locked pytest -p no:cacheprovider -s -q --basetemp=$D/bt $D/test_c3_vote_probe.py`. Here $D = OUT/votes/C3-claude-2.
  ```
  VOTE transport response bytes 17781 bound 20000
  VOTE R3 200 succeeded None
  VOTE R13 ?limit=1 200 288541 1 58 None
  VOTE R13 default 500 374 0 0 response_too_large
  VOTE R13 ?limit=23 500 374 0 0 response_too_large
  VOTE R5 200 generated
  VOTE R14 ?limit=1 200 297805 1 23 None
  VOTE R14 default 500 374 0 None response_too_large
  VOTE R14 ?limit=23 500 374 0 None response_too_large
  ```
  The R3 and R5 writes succeed, but the default R13 and R14 pages cannot open the saved result. The client's `readAllSelected` (decision-results.mjs:45, limit=23) also fails.
- Severity: MINOR. A static sweep with the same real projections (sweep.py) shows that additions of a realistic size fit easily. With 20 additions, IDs of 40 code points and labels of 100, a page of 23 is about 876 KB for R14. A page fails only when the generated IDs are near the 500-code-point maximum and sit on top of a human brief that is already at the maximum in all 4-byte characters. That model output exists only as simulated (scripted) data, and REVIEW.md caps a synthetic-only reproduction at MINOR. No data is lost: limit=1 still opens each item.

{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C4 — claude-1 (source: votes/C4-claude-1/vote.md)

# C4 vote (claude-1)

Vote: REAL
Severity: MINOR (input is synthetic: a SQL tamper of owner-stored JSON; no file or documented caller writes a 5,000-digit integer into these columns)

Evidence:
- Requirement: contract AC5 "Stored values (all S12 reads): a read decodes each stored JSON value with the installed loader rule ... (`_decode`). A stored value is unreadable when the loader cannot decode it (an integer of more than 4,300 digits) ... The read then returns 200 and puts `{"state": "unreadable", "code": <code>}` in place of the whole stored value". Edge-case catalog (stored-JSON class, item 7): "Cover every loader on the read path, including existing owner loaders that decode in the database driver" (S10-R1-C6/C7, S10-R2-C3..C5).
- Path: `src/smi_campaigns/reads.py:878` calls `KnowledgeQueries.read`, which runs `SELECT * FROM knowledge_query_results` / `knowledge_query_members` (`src/smi_knowledge/queries/store.py:139,144`), so psycopg decodes jsonb in the driver and `_decode` never sees the value.
- Own probe: votes/C4-claude-1/probe_c4.py (F12, R1, R5 deterministic; one column at a time set to '9'*5000, then restored). Command:
  PATH="$PATH:/opt/miniconda3/bin" .scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -m pytest -c pyproject.toml -q -s -p no:cacheprovider --basetemp=$D/tmp $D/probe_c4.py
  Literal output (IDs shortened):
  baseline: /comparisons/{cid}?limit=1 200, /shortlists/{sid}?limit=1 200
  knowledge_query_results.coverage: R13 {"status": 503, "error": "unavailable"}, R14 {"status": 503, "error": "unavailable"}
  knowledge_publications.coverage:  R13 {"status": 503, "error": "unavailable"}, R14 {"status": 503, "error": "unavailable"}
  control shortlist_revisions.coverage_assessment: R13 200; R14 200 with coverage_assessment {"state": "unreadable", "code": "shortlist_unreadable"}
  restored: R13 200, R14 200.   "1 passed in 2.10s"
- So the campaign-owned column follows AC5, and the owner columns that the same reads load in the driver turn the whole read into 503. I did not rerun all 22 columns. Two columns from two owner loaders are enough to show the class. I rely on the hunter for the other 20 columns and for R15.
- Counter-reading I considered: AC5 rows E23/E24/E79 list only campaign-owned columns and give no unreadable code for knowledge, task or ingestion columns. Also, AC3 maps "a database error" to 503 `unavailable`. But AC5 says "each stored JSON value" for "all S12 reads". The catalog rule names owner driver loaders explicitly, and S12 is the ticket that exposes them on new routes. This makes the behaviour a deviation, not an open intent question. The missing code (which `<code>` to use) is a fix detail.
- Pre-existing: the owner loader files are unchanged in 5460afe..6cc9225. The R13/R14/R15 surface that reaches them is new in S12. This is a PARTIAL of the accepted round-1 MINOR C6, so it stays MINOR.

{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C4 — claude-2 (source: votes/C4-claude-2/vote.md)

# C4 vote (claude-2)

Vote: REAL
Severity: MINOR (synthetic input: SQL tamper of owner JSON columns. No tree file or documented path writes a >4,300-digit integer there.)

Evidence:
- Requirement: S12-contract AC5, "Stored values (all S12 reads): ... A stored value is unreadable when the loader cannot decode it (an integer of more than 4,300 digits) ... The read then returns 200 and puts {"state":"unreadable","code":<code>} in place of the whole stored value". docs/local-review.md:83 says the same and adds "A read decodes only the stored values that it returns or uses". Neither text limits the rule to campaign-owned tables. R13 and R14 use knowledge_query_results/knowledge_publications values through KnowledgeQueries.read (src/smi_campaigns/reads.py:878). That read SELECTs native jsonb (src/smi_knowledge/queries/store.py:139,144), so psycopg's driver loader raises ValueError before any _decode, and the router maps the error to 503 `unavailable`.
- Own reproduction (narrow, 3 columns, one at a time, restored after each): OUT/votes/C4-claude-2/probe_c4.py
  cmd: dbtest_lock.sh --managed review -- uv run --locked python -m pytest -c pyproject.toml -q -s -p no:cacheprovider --basetemp=OUT/votes/C4-claude-2/tmp OUT/votes/C4-claude-2/probe_c4.py
  literal output (probe_c4.json, abridged; C=/comparisons/c3b8a4fe-...?limit=1, S=/shortlists/cb2c152d-...?limit=1):
    baseline                               C 200, S 200
    comparison_drafts.coverage (control)   C 200, S 200   (campaign column -> unreadable marker, as contracted)
    knowledge_query_results.coverage       C 503 "unavailable", S 503 "unavailable"
    knowledge_publications.coverage        C 503 "unavailable", S 503 "unavailable"
    restored                               C 200, S 200
  "1 passed, 1 warning in 2.14s" (the probe records results and has no status assertion)
- The control proves that the campaign-owned decode path is correct. The 503 comes only from owner (knowledge) columns that the same read uses.
- Pre-existing loader, new exposure: the owner loaders did not change in the range. The binding rule is the S12 contract for the new R13/R14 surfaces, so the defect is in scope. The decided C6 covered only brief/interpretation columns. It does not cover this class.
- Alternative reading, not adopted: "stored value" could mean only the values that smi_campaigns/reads.py decodes itself ("with the installed loader rule of smi_campaigns/reads.py (_decode)"), with owner-port failures left to 503. But the sentence says "all S12 reads" and the doc says "returns or uses". Also docs/knowledge.md:444 already treats these same knowledge_query_results columns as `stored_state_unreadable` (200) on another governed read. So the broad reading is the documented intent. I did not reproduce the 19 other columns. For the full inventory I rely on the hunter's verify-native-json-inventory.json.

{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C5 — claude-1 (source: votes/C5-claude-1/vote.md)

# C5 vote (claude-1)

Vote: REAL
Severity: MINOR (synthetic input: SQL tamper; `Criterion.validate` in contracts.py only writes `value` str|None, `operator` include|exclude, and `structured_profile` writes `importance` requirement|preference)

Evidence:
- Requirement: S12-contract.md:114 (AC5 stored values, all S12 reads): "A stored value is unreadable when ... a key has the wrong type ... The read then returns 200 and puts `{"state": "unreadable", "code": <code>}` in place of the whole stored value". Accepted C6 names `campaign_brief_unreadable` for a brief executable profile.
- Code: `src/smi_campaigns/reads.py:436` `_readable_profile` checks only `id`, `label`, `kind` (str) and `required` (bool). The sibling `_readable_brief` (reads.py:69-73) of the same module checks `operator`, `unknown_handling` as str and `value` as str|None, so the profile rule is the outlier. `_criteria` (reads.py:949) then copies `value`, `operator`, `importance` as stored.
- Own probe: votes/C5-claude-1/c5_probe.py (F12, R1, recommend; jsonb_set on `campaign_briefs.executable_profile` `{criteria,0,<key>}`, restore after each; control key `required`).
  Command: `PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 .../tools/dbtest_lock.sh --managed review -- uv run --locked python -m pytest -p no:cacheprovider -s -q $D/c5_probe.py --basetemp $D/tmp -c pyproject.toml` (run review-20261208014849-59937, source_sha 9ad03c9)
  Literal output:
  original criterion0 {'id': 'c-brand', 'value': 'b1-orbelle', 'operator': 'include', 'importance': 'requirement', 'required': True}
  tamper required "yes" -> briefs 200 UNREADABLE campaign_brief_unreadable
  tamper required "yes" -> comparisons 200 UNREADABLE campaign_brief_unreadable
  tamper required "yes" -> shortlists 200 UNREADABLE campaign_brief_unreadable
  tamper value true -> briefs 200 readable leaf=True
  tamper value true -> comparisons 200 readable leaf=True
  tamper value true -> shortlists 200 readable leaf=True
  tamper operator 42 -> briefs 200 readable leaf=42
  tamper operator 42 -> comparisons 200 readable leaf=42
  tamper operator 42 -> shortlists 200 readable leaf=42
  tamper importance 9007199254740992 -> briefs 200 readable leaf=9007199254740992
  tamper importance 9007199254740992 -> comparisons 200 readable leaf=9007199254740992
  tamper importance 9007199254740992 -> shortlists 200 readable leaf=9007199254740992
  1 passed
- The control shows the rule works for a checked key; the three unchecked keys stay readable and are emitted literally. Also reaches R9 `data.executable_profile` (not only R13/R14).
- Impact: no 5xx; the read returns a wrong-typed value where the contract requires the unreadable object. Only SQL tamper produces it, so MINOR at most.

{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C5 — claude-2 (source: votes/C5-claude-2/vote.md)

# C5 — voter claude-2

Vote: REAL
Severity: MINOR (reachable only by a SQL tamper of `campaign_briefs.executable_profile`; the brief writer validates these types, `contracts.py:45-55`, `comparison.py:22`)

Evidence:
- Requirement (S12-contract AC5, line 114): "A stored value is unreadable when ... a key has the wrong type ... The read then returns 200 and puts `{"state": "unreadable", "code": <code>}` in place of the whole stored value." The stored criterion shape is `value: str|None`, `operator` in {include, exclude}, `unknown_handling` in {acknowledge, defer}, `importance` a string ("requirement"/"preference").
- Code: `src/smi_campaigns/reads.py:436` `_readable_profile` checks only `id`, `label`, `kind` (str) and `required` (bool). The sibling `_readable_brief` (reads.py:69-72) does check `operator`, `unknown_handling` and `value` for the same criteria in the brief document, so the profile check is inconsistent with the rule and with its sibling.
- Own probe (my copy, F12 deterministic, brief profile only, R9 added, `label` as control):
  `dbtest_lock.sh --managed review -- uv run --locked python -m pytest -p no:cacheprovider -s -q OUT/votes/C5-claude-2/c5_probe.py --basetemp OUT/votes/C5-claude-2/tmp -c pyproject.toml --rootdir .`
  (run review-20261208014931-61229, source_sha 9ad03c9; log OUT/votes/C5-claude-2/c5_probe.log)
  ```text
  tamper value true -> briefs 200 True
  tamper value true -> comparisons 200 True
  tamper value true -> shortlists 200 True
  tamper operator 42 -> briefs 200 42
  tamper operator 42 -> comparisons 200 42
  tamper importance 9007199254740992 -> shortlists 200 9007199254740992
  tamper unknown_handling [1] -> briefs 200 [1]
  tamper unknown_handling [1] -> shortlists 200 [1]
  tamper label true -> briefs 200 {'state': 'unreadable', 'code': 'campaign_brief_unreadable'}
  tamper label true -> comparisons 200 {'state': 'unreadable', 'code': 'campaign_brief_unreadable'}
  1 passed
  ```
- So a wrong-type `value`/`operator`/`importance`/`unknown_handling` stays "readable" and is emitted literally in R9 `data.executable_profile`, R13 `data.criteria` and R14 `data.criteria`, while a wrong-type `label` correctly gives `campaign_brief_unreadable`. No 500, so the impact is a stored-value rule gap on synthetic input only. Extra instances beyond the candidate: R9 and the `unknown_handling` key.
- E24 tests only the whole `{criteria}` leaf, so the gap is not covered by an existing E-row; the general AC5 rule still applies.

{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C6 — claude-1 (source: votes/C6-claude-1/vote.md)

# C6 vote by claude-1

Vote: REAL
Severity: MINOR (it reproduces only with catalog product IDs that contain a comma, a newline or leading/trailing spaces; such IDs are valid but rare, so the input is close to synthetic)

Evidence:
- The revise path at code head 6cc9225, in `src/smi_review/static/client/decision-briefs.mjs`, works like this: `openBriefForm` reads R9 `document`, then runs `Object.assign(draft, briefDraft(document))` (:208). Submit sends `briefDocument(draft)` (:219). `briefDraft` joins `product_ids` with `', '` (:46). `briefDocument` uses `splitList`, which splits on `[,\n]`, trims each item and drops empty items (:26, :62).
- Both docstrings promise that values stay unchanged. `briefDraft` says "every text value stays unchanged" (:44). `briefDocument` says "Text values go unchanged" (:59).
- Such IDs are accepted. `Catalog.from_document` (`src/smi_knowledge/catalog.py:43-48`) requires only that each product `id` is a string that is not empty after strip, and that IDs are unique. It checks no character set and does not strip. AC8 (contract :149) sets only a limit of 100 code points and a catalog membership check.
- At base 5460afe, the legacy revise form (`views.py` brief form) rendered one checkbox per product with the exact `product["id"]`, and `app.py` took `tuple(form.get("product_ids", []))` unchanged. So the change is new in S12, not pre-existing. The planning form already splits on commas, but that is a different screen.
- My own reproduction: a copy of the probe that calls the exported client helpers in the same order as `openBriefForm`:
  `node OUT/votes/C6-claude-1/probe.mjs`
  ```
  {"saved":["launch,2026","plain"],"draftText":"launch,2026, plain","resent":["launch","2026","plain"]}
  {"saved":["launch\n2026"],"draftText":"launch\n2026","resent":["launch","2026"]}
  {"saved":[" launch-2026 "],"draftText":" launch-2026 ","resent":["launch-2026"]}
  {"saved":["a","b"],"draftText":"a, b","resent":["a","b"]}
  ```
  The control row `["a","b"]` round-trips correctly. The rows that contain a comma, a newline or surrounding spaces change the product scope.
- Impact: if a person revises an unrelated field, the product scope changes without notice, or R2 refuses the brief with `brief_product_scope_invalid` because the split IDs are not in the catalog. The create form also cannot express such an ID. AC13 and the E60 test require that draft values stay unchanged.
- I did not confirm the catalog check by running it. Importing `smi_knowledge` without the project venv fails (`ModuleNotFoundError: psycopg`), and I did not create a venv inside the read-only tree. The claim about the catalog comes from reading the validator code.
- Why only MINOR: the only tracked catalog (`examples/catalogs/beauty-v1.json`) has no such IDs (checked with `git grep`). A person would have to configure them on purpose. The common case of plain IDs works correctly.

{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C6 — claude-2 (source: votes/C6-claude-2/vote.md)

# C6 vote: claude-2

Vote: REAL
Severity: MINOR

Evidence:
- My own probe ($D/probe.mjs) imports the shipped `briefDraft` and `briefDocument` at the review head. `openBriefForm` (decision-briefs.mjs:208) uses the same round trip for `view=edit-brief`: R9 document -> `briefDraft` -> form -> `briefDocument` -> R2.
  `node votes/C6-claude-2/probe.mjs`
  {"before":["launch,2026"],"after":["launch","2026"]}
  {"before":["launch\n2026"],"after":["launch","2026"]}
  {"before":[" launch-2026 "],"after":["launch-2026"]}
  {"before":["a","b"],"after":["a","b"]}   (control: ordinary IDs survive the round trip)
- Cause: decision-briefs.mjs:26 `splitList = text => text.split(/[,\n]/).map(item => item.trim()).filter(Boolean)` runs after :46 joins the IDs with `', '`. The docstrings at :42 ("every text value stays unchanged") and :61 ("Text values go unchanged") say the opposite.
- The input is reachable. `Catalog.from_document` (smi_knowledge/catalog.py:43-44) requires only a non-blank str product `id`. `Brief.validate` (smi_campaigns/contracts.py:78-79) requires only non-empty unique text. AC8 limits a product ID to 100 code points and checks catalog membership; it forbids no character. So a catalog and a saved brief can hold `launch,2026`.
- It contradicts the contract. AC15 parity (E50): "brief form fields". The legacy form at 5460afe sent exact IDs: views.py renders one checkbox per `product["id"]`, and app.py:72 uses `tuple(form.get("product_ids", []))` with no split or strip. At the new head, a revise that changes no product field sends different product IDs in R2. Store.py:66 then refuses it with `brief_product_scope_invalid`, or it changes the product scope without notice when the split IDs also exist.
- Severity: MINOR. The fault needs a product ID with a comma, a newline, or space at either end. Such IDs are valid but unusual (a human must register them in the catalog). Data is not lost: the saved brief does not change, the server refuses the command or applies a visible new version, and the person can see the IDs in the form. Platforms use the same splitter, but the legacy platform input also split on commas, so that part existed before S12 and is not in this finding.
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C7 — claude-1 (source: votes/C7-claude-1/vote.md)

# C7 vote (claude-1)

Vote: REAL
Severity: MINOR (contract text that contradicts itself and misstates reachable behaviour; product docs and code agree with each other)

Evidence:
- inputs/S12-contract.md:86 (AC2 bullet 6, GF1) lists "R6, R7 `shortlist_request_conflict`" as the reason for a command that is sent with a request_id that another command holds.
- inputs/S12-contract.md:87 (AC2 bullet 7, S12-R1-C2) says "R7 is never the holder or the target of a request conflict".
- The two bullets cannot both be true. The candidate's reason is partly wrong: R7 DOES send a request_id. Its payload is `{}`, but the command envelope carries request_id (src/smi_review/decisions/commands.py:331 `envelope(document, target=False, head=None)`).
- The code makes R7 a target and never a holder. commands.py:337-338: "# R7 records no request; any record of its request ID belongs to another command." then `self._own_request(command['request_id'], 'shortlist_request_conflict', frozenset(), None)`.
- So bullet 6, E76 ("R5 X then R4 or R7 with X" -> 409) and docs/local-review.md:97 ("R6 and R7 `shortlist_request_conflict`") match the behaviour. The wrong text is the "or the target" part of bullet 7, not bullet 6's R7 entry. The fix is to change bullet 7 to "never the holder". Do not remove R7 from bullet 6.
- My own check: the R7 request-conflict test passes at the review head. This shows that R7 is reachable as a conflict target:
  $ dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q \
      "tests/test_decisions_request_identity.py::test_gf1_r7_with_a_request_id_of_a_shortlist_is_a_shortlist_request_conflict"
  1 passed, 1 warning in 1.78s
  (Test body: an R5 saves a shortlist with X; then an R7 with X -> 409 shortlist_request_conflict, no row change; an R7 with a new ID -> 200.)
- Input: real (the R7 retry link and the client retry button send an envelope with a request_id).
- Impact: only the contract text. The behaviour and docs/local-review.md are consistent with S12-R1-C2 ("R7 records no request ID"). The issue is a contradiction in contract text, so per REVIEW.md it is MINOR doc drift.

{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C7 — claude-2 (source: votes/C7-claude-2/vote.md)

# C7 vote (claude-2)

Vote: REAL
Severity: MINOR (contract text only; installed behaviour is consistent and tested)

Evidence:
- Contract lines 86-87 contradict each other. Line 86 (GF1): "... R6, R7 `shortlist_request_conflict` ..." (R7 is a target).
  Line 87 (C2): "R7 records no request ID ... R7 is never the holder or the target of a request conflict."
- Correction to the hunter's reasoning: R7 DOES send a `request_id`. Its `{}` is the payload (contract line 62,
  payload column); `envelope()` (src/smi_review/decisions/commands.py:111-133) requires all four keys, request_id included.
  So the wrong clause is line 87's "or the target", not line 86's R7 entry.
- Installed behaviour matches line 86: commands.py:336-338
    def admit(self, context, command):
        # R7 records no request; any record of its request ID belongs to another command.
        self._own_request(command['request_id'], 'shortlist_request_conflict', frozenset(), None)
  With kinds=frozenset(), any record of X held by another command refuses R7 with 409 shortlist_request_conflict.
- Contract E76 also expects it: "R5 X then R4 or R7 with X" -> 409 with the reason of the command sent.
- docs/local-review.md:97 lists "R6 and R7 `shortlist_request_conflict`" (agrees with line 86).
- Decided rule S12-R1-C2 (S12-r1-accepted.md:32): "R7 records no request ID, and AC2 states that a reused request ID
  is refused only against commands that save a request record." It settles "never the holder"; it does not say R7
  is never a target. Line 87 goes beyond the decision and contradicts line 86, E76, docs and code.
- Own reproduction (review head 9ad03c9, via dbtest_lock.sh --managed review):
    $ uv run --locked python -m pytest -q "tests/test_decisions_request_identity.py::test_gf1_r7_with_a_request_id_of_a_shortlist_is_a_shortlist_request_conflict"
    1 passed, 1 warning in 1.84s
  (R5 holds X; R7 with X -> 409 shortlist_request_conflict, rows unchanged; R7 with a new ID -> 200.)
- Reachable: a reader of AC2 gets two opposite rules for R7 with a held request ID. No behaviour defect.
- Fix direction: drop "or the target" from line 87 (R7 is never the holder; it is refused when another command holds X).

{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## Final votes

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
