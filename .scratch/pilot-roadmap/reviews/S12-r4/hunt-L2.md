# S12-R4-L2-1 — admitted header consumes the room for ordinary evidence

- Class: hostile-input, composition-order. Proposed severity: MAJOR.
- Location: `src/smi_review/decisions/reply.py:97`, `:105`; admission estimate `src/smi_review/decisions/reply.py:181`.
- Expected: S12-R2-C2 requires that, with the largest valid input, one item and the page header always fit in 1 MiB. AC5/AC6 and the round-3 correction require readable ordinary admitted values; the reply module's reader rule says only an old or hand-edited stored value that no command admits can need replacement. AC5 requires the selected item's support manifest and evidence. A brief accepted through R1 must not cause normal F12 evidence to be labeled unreadable.
- Actual: R1 accepts a valid `publication_from` with 1,039,785 fractional digits (1,039,811 code points total). R9 returns it normally (HTTP 200, 1,042,404 bytes, no unreadable markers). R5 saves a supported deterministic shortlist. At R14 default, `limit=1`, and `limit=23`, its first ordinary F12 selected item's `support_manifest` (987 bytes) and `evidence` (796 bytes) become `{"state":"unreadable","code":"shortlist_unreadable"}`. The normal item is 2,951 bytes; the header reserves only marker-sized room and the fitter discards these small, valid fields to accommodate the admitted date. The underlying evidence and support state remain available.
- Real input / producer: the brief is submitted through documented R1, followed by R5 and R14. F12 support is produced by EvidenceStore/CanonicalWriter, KnowledgeStore and KnowledgePublications using the documented fixture. There is no SQL tamper in this reproduction.
- Decided-list distinction / new evidence: S12-R2-C1 already permits a known display problem for very long dates, and the round-3 summary says its **header values** show unreadable. This reproduction instead proves that an R1-admitted date stays readable while the new budget replaces small, otherwise ordinary **selected evidence and support-manifest values**. It is evidence against the correction's one-ordinary-item guarantee, not a request to normalize or cut the date.
- All reproduced instances: R14 `data.selected[0].support_manifest` and `data.selected[0].evidence`, at default limit 20 and explicit limits 1 and 23. R13 and later cursors were not claimed as failing.

Reproduction command (run from the source worktree):

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests python -B -m pytest -p conftest -p no:cacheprovider -s -q --basetemp=/Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/l2-boundary-control-tmp /Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/l2-boundary-control.py::test_l2_boundary_control
```

Literal relevant output (`runs/review-20261208084314-48597/stdout.log`):

```text
pre-budget ordinary support_manifest_bytes 987 evidence_bytes 796 item_bytes 2951 data_bytes 17589
public-read ordinary default 200 18113 selected 4 manifest list evidence list manifest_marker None evidence_marker None
public-read ordinary ?limit=1 200 10207 selected 1 manifest list evidence list manifest_marker None evidence_marker None
public-read ordinary ?limit=23 200 18113 selected 4 manifest list evidence list manifest_marker None evidence_marker None
pre-budget admitted-boundary support_manifest_bytes 987 evidence_bytes 796 item_bytes 2951 data_bytes 1057368
public-read admitted-boundary default 200 1048307 selected 1 manifest dict evidence dict manifest_marker {'state': 'unreadable', 'code': 'shortlist_unreadable'} evidence_marker {'state': 'unreadable', 'code': 'shortlist_unreadable'}
public-read admitted-boundary ?limit=1 200 1048307 selected 1 manifest dict evidence dict manifest_marker {'state': 'unreadable', 'code': 'shortlist_unreadable'} evidence_marker {'state': 'unreadable', 'code': 'shortlist_unreadable'}
public-read admitted-boundary ?limit=23 200 1048307 selected 1 manifest dict evidence dict manifest_marker {'state': 'unreadable', 'code': 'shortlist_unreadable'} evidence_marker {'state': 'unreadable', 'code': 'shortlist_unreadable'}
1 passed, 1 warning in 3.00s
```

The earlier boundary search (`l2-stored-probe.py`, run `review-20261208084102-47107`) printed:

```text
admitted-date 1039785 R5 200 None
admitted-date-read R9 200 1042404 markers 0
admitted-date-read R14 200 1048307 markers 2
```

# S12-R4-L2-2 — finite PostgreSQL decimals overflow to infinity before the new reply measure

- Class: hostile-input. Severity: MINOR (synthetic stored tamper only).
- Location: `src/smi_campaigns/reads.py:59` / `:62` and new `src/smi_review/decisions/reply.py:75`.
- Expected: AC8's text-safe stored-value decoder and E24/E79 unreadable-value rule return HTTP 200 with an unreadable stored value when the loader cannot represent it; the common S12 read must remain usable. The hostile-input catalog explicitly treats stored values as untrusted and requires numeric conversion overflow to produce unreadable values rather than read failures.
- Actual: a valid JSONB numeric decimal consisting of 400 nines followed by `.1` (and its negative) becomes Python float infinity in `json.loads`. `_decode` accepts that value. The shallow shape predicate also accepts it within an otherwise valid document/profile, and the new byte measure's `encoded(..., allow_nan=False)` raises. R9 returns 503 `unavailable` rather than an unreadable document/profile.
- Synthetic input: injected by SQL into an R1-produced row. No documented writer produces an out-of-type context budget/importance numeric value; severity is capped at MINOR.
- Decided-list distinction / new evidence: S12-R2-C4 concerns pre-existing native JSON owner loaders reached by R13/R14/R15; this is R9's text decoder and its new reply-budget serialization. S12-R2-C5 concerns wrong-type criterion leaves remaining readable; the context-budget instance is outside a criterion, and both demonstrated instances make the whole read fail with HTTP 503 rather than merely displaying a wrong-type leaf. Positive and negative oversized fractional decimals are the new evidence. Ordinary whole-column 400-digit integers / 1e400 / 5,000-digit integers were separately exercised and returned 200.
- All reproduced instances: `campaign_briefs.document` at `{context,budget}` and `campaign_briefs.executable_profile` at `{criteria,0,importance}`, positive and negative decimal, read through R9. Other routes/leaves are not claimed as independently reproduced.

Reproduction command:

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests python -B -m pytest -p conftest -p no:cacheprovider -s -q --basetemp=/Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/l2-followup-tmp /Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/l2-followup-probe.py::test_l2_followup
```

Literal relevant output (`runs/review-20261208084203-47852/stdout.log`):

```text
nested-stored document positive-decimal 503 355 unavailable markers []
nested-stored document negative-decimal 503 355 unavailable markers []
nested-stored document long-key 200 1882 None markers ['data.document:campaign_brief_unreadable']
nested-stored executable_profile positive-decimal 503 355 unavailable markers []
nested-stored executable_profile negative-decimal 503 355 unavailable markers []
nested-stored executable_profile long-key 200 1468 None markers ['data.executable_profile:campaign_brief_unreadable']
1 passed, 1 warning in 2.12s
```

# Other probes and limitations

- `l2-parser-probe.py`: actual S12 route parsers behind ApiRouter, with executors replaced by an acceptance sentinel to guarantee no database access. Mixed CJK/Latin, NFC/NFD accents, full-width letters, ß/İ, punctuation/emoji and negation text were preserved; empty/whitespace objectives rejected. U+0000/lone surrogate rejected; 2,000 non-BMP code points accepted and 2,001 rejected. 4,300- and 5,000-digit integer bodies, 1e400 and 10,000-level nesting refused. Cursor 0 / 2,147,483,647 accepted; 2,147,483,648, negative, leading-zero, full-width, empty, exponential and 5,000-digit values refused. This checks preservation/bounds, not the unchanged matching algorithm.
- `l2-stored-probe.py`: one managed DB execution, real F12 producer setup, then SQL tampering of brief document/profile, interpretation profile and comparison coverage; NULL, boolean, string, empty object, ±5,000-digit integers, 4,300-digit control, 400-digit integer, 1e400 and depth 10,000. All exercised R9/R12/R13/R14 reads returned 200. Original columns were restored after each target. Log: `runs/review-20261208084102-47107/stdout.log`.
- No full suite, broad module sweep, live provider call or source-tree write was performed. All probe files/dependency environment/temp paths are under OUT. The managed wrapper supplied the DB test interpreter; no credential values were inspected or printed.
- S12's changed state writes are PostgreSQL writes; no changed command writes a filesystem artifact, so a first-file-save OSError probe was not applicable. CLI abbreviation/path parsing is unchanged in this ticket and was not probed. Malformed JSON cannot be stored in these JSONB columns; wrong JSON shapes and SQL NULL were tested instead.
- The full SQL leaf/route cross-product was not exhausted. Findings enumerate only reproduced instances. No baseline classification is claimed here; the lead performs the required baseline check.
