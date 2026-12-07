Activation: cwd `/Users/makinarocks/smi-h2/sources/review/36da23197f6547e5a8117f57074f7032/tree`; HEAD `1319fb516133bfeb9d09c196c51f544e5a0722e0`; branch output empty (detached). Source read-only and unchanged (`git status --porcelain` empty). Scoped range inspected: `5460afe..0c9c029`.

## S12-R1-L2-1 — Candidate date shapes pass validation and break both governed reads

- Tag: `hostile-input` (C3.5/C3.7); severity: **MINOR** (synthetic-only SQL tamper).
- Location: `src/smi_campaigns/reads.py:745`–748 and `:928`.
- Expected: `docs/local-review.md:83` states that a stored JSON value with a wrong-type key becomes `{state: "unreadable", code}` and the other keys stay. AC5/AC6 and contract E24 require unreadable candidate bodies to be projected as `candidate_body_unreadable` while the public read returns 200. Catalog C3.7 covers every field a loader reads, including source times converted by bucket rules.
- Actual: `_readable_candidate_body` admits `source_dates: null` and any list of dictionaries without checking `captured_at`. `_freshness` sends that body to `coverage.assess`, which dereferences `captured_at`, calls `.replace`, parses the string and iterates the dates. The exception becomes a whole-route 503, hiding every other item.
- Reproduction input: **synthetic**. Real F12 owners create the campaign, comparison and saved shortlist; SQL replaces one available candidate's `body.source_dates`. Normal producers do not emit these date shapes.
- Probe: `l2/test_hostile.py::test_hostile_read_paths` (all setup, SQL and public API calls in the file). Managed command used:

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked --no-sync python -m pytest -c pyproject.toml -p no:cacheprovider --basetemp /Users/makinarocks/smi-h2/outputs/review/36da23197f6547e5a8117f57074f7032/dispatches/S12-r1-review/l2/tmp2 -s -q /Users/makinarocks/smi-h2/outputs/review/36da23197f6547e5a8117f57074f7032/dispatches/S12-r1-review/l2/test_hostile.py
```

Literal output (full log `l2/probe2-stdout.log`):

```text
candidate dates [{"captured_at":true}] comparisons 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
candidate dates [{"captured_at":true}] shortlists 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
candidate dates [{}] comparisons 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
candidate dates [{}] shortlists 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
candidate dates [{"captured_at":"x"}] comparisons 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
candidate dates [{"captured_at":"x"}] shortlists 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
candidate dates null comparisons 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
candidate dates null shortlists 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
```

All observed route instances: R13 comparison and R14 shortlist, through shared `_statement_inputs`/`_freshness`. Control `[{"captured_at":"9999-12-31T23:59:59-05:00"}]` returned 200 on both routes. Baseline: this validator, freshness recomputation and both governed route adapters are new in S12; the old `read_comparison`/`read_shortlist` did not recompute coverage freshness on read.

## S12-R1-L2-2 — New read compositions still traverse unsafe driver JSON loaders

- Tag: `hostile-input` (C3.7); severity: **MINOR** (synthetic-only SQL tamper).
- Locations in changed code: `src/smi_review/decisions/history.py:97`, `:100`, `:112`; `src/smi_review/decisions/governed.py:144`. Owner loaders: `src/smi_campaigns/store.py:164`–175 and `:798`–815.
- Expected: `docs/local-review.md:83` promises an unreadable sentinel for stored JSON that cannot decode or has a wrong-type key; other keys stay. Catalog C3.7 explicitly requires safe decoding through every loader on the real read path, including existing owner loaders that decode inside the driver. Contract E24 gives the `campaign_brief_unreadable` convention for malformed brief/profile values.
- Actual: R12 calls `read_interpretation` (`SELECT i.*, b.document`) and R15 calls `read_shortlist_context` (JSON columns selected directly, then `read_interpretation` for each succeeded interpretation). R14 calls the same offer composition when a discovery completion exists. A 5,000-digit JSON integer raises during psycopg decoding before the new safe loaders can run; all affected reads return 503. Separately, an interpretation `executable_profile.criteria: null` reaches iteration at history.py:100 and also gives 503.
- Reproduction input: **synthetic** SQL tamper of normal owner-produced rows. The fixture runs only simulated external I/O.
- Probe command: same managed command as above for `l2/test_hostile.py`; additionally substitute `l2/test_more.py` and `l2/tmp3` for the final matrix. Full literal logs: `l2/probe2-stdout.log` and `l2/probe3-stdout.log`.

Literal output from the first matrix:

```text
R12 baseline 200
R12 5000-digit configuration 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
R12 5000-digit usage 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
R12 5000-digit executable_profile 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
R12 criteria null 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
```

All observed field/route instances from the second matrix (every 503 had the identical error object above):

| SQL-tampered field, whole value = 5,000-digit integer | R12 | R15 | R14 of source shortlist with completion |
|---|---:|---:|---:|
| `campaign_briefs.document` of current brief | 503 | 503 | 503 |
| `campaign_briefs.executable_profile` of current brief | 200 control | 503 | 503 |
| `campaign_criteria_interpretations.configuration` of current succeeded interpretation | 503 | 503 | 503 |
| `campaign_criteria_interpretations.usage` of current succeeded interpretation | 503 | 503 | 503 |
| `campaign_criteria_interpretations.executable_profile` of current succeeded interpretation | 503 | 503 | 503 |

Example literal output:

```text
nested loader campaign_briefs.document regeneration-offers 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
nested loader campaign_briefs.executable_profile shortlists 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
nested loader campaign_criteria_interpretations.usage regeneration-offers 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
```

Baseline caveat: **the unsafe owner loaders themselves ARE PRE-EXISTING**. `git show 5460afe:src/smi_campaigns/store.py` has the same direct JSON SELECT in both owner methods. The new S12 R12/R15 adapters and R14 successor composition route through them despite the new documented unreadable-read contract. This finding must retain that pre-existing classification for the loader defect; the new `criteria: null` iteration at history.py:100 is new.

## S12-R1-L2-3 — An admitted date is truncated into an invalid date by the exact brief read

- Tag: `hostile-input` (C3.10); severity: **MINOR** (rare real input).
- Location: `src/smi_review/decisions/history.py:73`; shared rule `src/smi_review/decisions/text.py:18` and `src/smi_review/workspace.py:42`–45.
- Expected: contract Definitions “Text cut” excludes dates; AC8 describes R9 as the exact original human brief document. `text.cut` itself documents that dates are never cut. An admitted date must retain its value or be normalized/refused before saving, not lose its timezone during projection.
- Actual: R1 accepts `publication_from = '2025-01-01T00:00:00.' + '1'*3000 + '+00:00'` because Python accepts the long fractional part and the API has no date length check. R9 cuts `publication_from` to 2,000 code points. The returned value has lost `+00:00`, is a different string and is no longer an admitted timezone-aware brief date. The shared excerpt recognizes `*_at` dates but not the brief's `publication_from`/`publication_to` names.
- Input: **real**, producible by the documented R1 JSON body or the brief screen's publication date text field. No SQL tamper or owner stub.
- Reproduction: `l2/test_hostile.py::test_long_timestamp`, same managed command above.

Literal output:

```text
long timestamp write 200
long timestamp read 200 sent 3026 returned 2000 truncated ['publication_from']
```

All inspected instances: R9 document publication window fields (`publication_from`, `publication_to`) share this cut rule; `publication_from` was run through PostgreSQL and the public routes. R13/R14 result statement `time_window.publication_from`/`publication_to` use the same rule at the smaller 500-point bound. Those additional spellings are source-inspected, not separately route-reproduced.

Baseline caveat: the shared S10 `excerpt` already had this date-key omission at 5460afe, so an old overview with a long date could be cut too. The exact brief R9 adapter and its explicit date-preserving contract are new. Preserve this caveat in merge classification.

## Probe record

- Read all staged inputs, full check record/log, harness REVIEW, edge-case catalog and L2 lens. Did not read plan-gate, other hunt/candidate/vote files or forbidden paths. No live providers or full suite.
- `l2/test_hostile.py`: first run (`l2/probe.log`) had a **probe setup error**: no `original_input`, so the interpretation was blocked with a scalar/null profile and the later `jsonb_set` harness step failed. It is not counted as product evidence. Corrected run `l2/probe2.log`: 2 diagnostic probes passed, actual outputs above.
- `l2/test_more.py`: 1 diagnostic probe passed, `l2/probe3.log`.
- `l2/pure_probe.py`, `l2/pure.log`: real pure parser controls: 15 exact preservation cases (CJK adjacency, Latin fragments, NFC/NFD accents, full-width forms, ß, Turkish İ, single CJK/particle, emoji, negation strings with an explicit exclusion criterion); 3 blank refusals; 5 hostile head refusals; depth-33 JSON, 5,000-digit JSON number and duplicate JSON key refusals. All passed. S12 adds no text-matching algorithm; these controls check no input normalization/drop in the changed parser.
- CLI flags/paths: not applicable (S12 adds neither CLI nor caller-controlled filesystem path). First filesystem save: not applicable to changed implementation (campaign persistence is PostgreSQL; no new file/state save path). Managed PostgreSQL wrapper and slot protocol were used before every DB command; all slots released.
