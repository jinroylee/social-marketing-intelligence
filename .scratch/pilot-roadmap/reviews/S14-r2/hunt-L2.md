NO CANDIDATES

Reviewed correction range `a2b8997..cf7247f` first, then the relevant hostile-input paths in full range `7cc96c9efbeb1ce9b158e8fead289be231c24490..cf7247f`, evaluated at pinned HEAD `2b5c6a1b198c074fa4d2113ffdb5cf176073010b`.

## Probes run

Probe source: `l2-scratch/test_l2_probe.py`. Run from the read-only source root:

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/src:$PWD/tests" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -c pyproject.toml -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/l2-scratch/tmp2 -q -s /Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/l2-scratch/test_l2_probe.py
```

Managed run `review-20261214171926-47747`; literal test output retained in `l2-scratch/probe2.log`:

```text
CLASS_P_SQL_MATRIX_PASS 80
REAL_FILESYSTEM_FIRST_SAVE 503 ('configuration_required', 'invalid_offline_route') durable claim retained
CLASS_D_SQL_MATRIX_PASS 36
FIRST_SAVE_RECOVERY_PASS saved
UNICODE_REAL_TOOL_SCOPE_PASS 15 exact, 9 near misses
UNICODE_ROUTE_VERSIONS_PASS 8
.
1 passed, 1 warning in 18.05s
```

- **Class P, SQL tamper/read path:** all four stored hard-limit fields, `route_version`, and `discovery`; 5,000-digit integers of both signs, 4,300-digit controls of both signs for limits/version, `1e400`, a large negative integer, nesting depth 10,000, object/list/null/boolean/string wrong types, zero/negative limits, blank/oversized versions. Real AR2 reads and AC2/AC3 refusals passed. Rows originate from the public proposal/journey owners; hostile stored values are synthetic SQL tampering explicitly required by C3.7 and the accepted correction scope.
- **Class D, SQL tamper/read/retry path:** every pending-body display field (`purpose`, `intent`, `published_from`, `published_before`, `subject_ids`, `search_queries`), with positive/negative 5,000-digit integers, non-finite magnitude, depth 10,000, boolean and object damage. Real AR4 returned the unreadable value; AR3 remained readable; exact AC1 retry returned `assistant_proposal_not_saved`, with no uncaught exception or numeric-string leak.
- **First save failure and recovery:** after a public AC1 durably saved its journey claim, a scheduling hook changed the configured manifest file into a real directory immediately before the first real `save_proposal` call. The actual filesystem error returned the documented `503 configuration_required / invalid_offline_route`; the pending journey remained readable. Restoring the file and retrying the same request recovered the same journey and saved its proposal. The hook did not manufacture or raise an exception. The filesystem failure is synthetic fault injection; the saved request/recovery path is the documented caller path.
- **Real documented tool inputs:** exact query strings with attached CJK, Korean particles, NFC/NFD accents, full-width text, case-fold-sensitive text, emoji/punctuation, exclusion and negation were preserved through `AgentTools.call` and AR2. Both substring directions and normalization/case/negation near misses were refused as agent-drafted scopes.
- **Operator route versions:** NFC/NFD accents, full-width forms, German/Turkish characters, mixed CJK/Latin, leading whitespace and the 100-character boundary remained readable and approvable through actual saved proposals.

Non-DB display probe:

```sh
node /Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/l2-scratch/probe-display.mjs
```

Literal output (`l2-scratch/display.log`):

```text
PURPOSE_TEMPLATE_PASS 8 exact; 64 Unicode/fragment/negation near misses unchanged; ACCOUNT_UNICODE_PASS 16
```

This exercised the real display function in EN and KO: all four exact system gap templates localized; prefixed/suffixed CJK, particles, trailing newline, case/full-width changes, accents and negation controls stayed verbatim. Account-key native IDs retained the tested Unicode text as labelled values. These are direct display-unit inputs; the producer-backed tool/AR2 checks above cover the executable scope paths.

## Probe correction and limitations

The first matrix run (`l2-scratch/probe.log`) failed because my test incorrectly classified the nonblank route version `"wrong"` as unreadable. Literal assertion excerpt:

```text
E           assert (200 == 200 and 'wrong' == {'state': 'unreadable', 'code': 'a1_value_unreadable'})
1 failed, 1 warning in 9.17s
```

That version is valid under `OfflineRoute.validate` and accepted C9; only the scratch oracle changed. Both pytest runs warned `PytestConfigWarning: Unknown config option: cache_dir` with the cache provider disabled.

No full suite, `tools/check.py`, live provider, browser, or CLI run. The staged check record/full-suite log supplied the shared-check evidence. No new CLI parser is in the scoped correction, so abbreviated flags are not applicable. Long-path resolution and policy-specific range validation outside the corrected route-version/limits/discovery fields were not broadened into new review work. Accepted class D explicitly leaves the pre-existing `read_proposal`/`_row` raw-time siblings out of scope unless the prescribed tests reach them; I did not report or independently expand those siblings. This is a scoped hostile-input review, not evidence that all pre-existing stored-value paths are safe.

Database runs were serial under the lead-granted slot; the slot was released after the passing run. `git status --short` remained empty. All authored probes, logs and this report are under OUT.
