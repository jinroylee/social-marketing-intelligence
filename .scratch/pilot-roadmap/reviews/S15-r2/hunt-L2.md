# S15 round 2 — L2 hostile input

Reviewed pinned HEAD `86a5c8de3c1a6cfcdf0aa7c3b894f0eeffc7dc1b`, correction product diff `d69552cc..HEAD`, accepted classes C1–C6, and the authorized staged inputs. Source was not changed. All database commands used the managed review wrapper with a lead-granted exclusive slot; final slot released 2026-12-16 08:36:32 KST.

## S15-R2-L2-1 — A damaged removal time makes deletion succeed while retaining the question and its visible query words

- Class: **hostile-input (C3.7), partial correction of accepted C4**.
- Severity: **MINOR — known issue in round 2; synthetic-only SQL tamper**. The conversation/question/query come from documented K1 operations, but no documented producer writes `question_removed_at = 'infinity'`; that value is deliberately installed by SQL under the stored-untrusted-input review rule.
- Location: `src/smi_assistant/store.py:182–187` (new correction query and early return); consumers `src/smi_assistant/conversations/store.py:267–276` and orphan selection `:255–258`.
- Expected: S15 constraints Q4/G2 and contract AC10 require deletion/expiry to remove all conversation prose, the turn answer question, and `query_scope.logical_terms`. E79 specifically requires the saved-query page to contain none of `jiyeon`, `rash`, `cushion` afterward. The C4 correction may treat a damaged non-null removal time as a removed question **in reads**; this does not authorize retaining the original question and publicly visible query words after a successful deletion/expiry.
- Actual: the corrected `question_removed_at IS NOT NULL AS removed` bypasses the driver error, then `if row['removed']: return False` skips both physical question removal and `remove_question_words`. CC6 returns `deleted`; expiry changes the conversation to expired; both remove the turns. The original `knowledge_answers.question` and query logical terms survive. `GET /knowledge/results/{query_result_id}` still displays those words. A subsequent orphan sweep cannot repair it because it selects only `question_removed_at IS NULL`.
- New evidence relative to decided C4: C4 reported driver exceptions and requested successful CC6 over the damaged timestamp. This probe checks the durable and public result **after CC6 succeeds**, plus expiry and a subsequent orphan sweep. It finds a distinct remaining failure of the same damaged-time correction; it does not repeat the now-correct CR2/CR3/CR4 status test.
- All instances found: explicit CC6 deletion and expired-conversation removal share `_remove` → `remove_question`; `expire()` is also called by every CC1–CC6 begin and by the documented expiry CLI. After either removal, the orphan-cleanup query permanently excludes the surviving row. The same early return is used by the post-ask missing-turn cleanup (`store.py:389`). Delete, expiry and orphan behavior were independently reproduced below.

Reproduction file: `l2-probes/test_l2.py::test_removed_time_both_paths` (under this OUT). It uses `Journey`/the real K1 routes to create, send and prepare `Jiyeon rash after cushion`, executes only the timestamp tamper with SQL, deletes or expires via the real owner, reads stored question/terms, opens the real saved-query page, then calls expiry again. No provider calls.

Command (from pinned source tree):

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -q -s /Users/makinarocks/smi-h2/outputs/review/119ac075ccb14310be2238828b2ab0aa/dispatches/S15-r2-review/l2-probes/test_l2.py -k removed_time_both_paths
```

Literal probe output (run `review-20261216083624-41836`):

```text
operation delete 200 deleted
residue delete question 'Jiyeon rash after cushion' logical_terms ['after', 'cushion', 'jiyeon', 'rash'] legacy-page 200 visible_words ['jiyeon', 'rash', 'cushion']
orphan-sweep {'conversations': 0, 'drafts': 0, 'answers': 0} question-kept True
.operation expire {'conversations': 1, 'drafts': 0, 'answers': 0}
residue expire question 'Jiyeon rash after cushion' logical_terms ['after', 'cushion', 'jiyeon', 'rash'] legacy-page 200 visible_words ['jiyeon', 'rash', 'cushion']
orphan-sweep {'conversations': 0, 'drafts': 0, 'answers': 0} question-kept True
.
2 passed, 11 deselected, 2 warnings in 2.17s
```

## Other probes and scope exclusions

All custom probes are in `l2-probes/test_l2.py`; tests print observations rather than converting every wrong observation into a pytest assertion. Wrapper logs are the corresponding managed run `stdout.log` files.

- Run `review-20261216083408-40190`: `test_times` stored `infinity`, `-infinity`, year 10000, high UTC overflow `9999-12-31T23:59:59-05:00`, and low UTC overflow `0001-01-01T00:00:00+05:00` in each of `recorded_at`, `finished_at`, `question_removed_at`; all 15 cases returned CR3/CR4/CR2 statuses `[200, 200, 200]`. `7 passed` including the initial removal and malformed-context probes.
- Run `review-20261216083507-40780`: `test_hostile_json` stored positive/negative 5,000-digit and control 4,300-digit integers, `1e400`, depth-10,000 arrays, `[]`, `null`, and an unknown string into answer configuration/usage. Each returned CR3/CR4/CR2 `[200, 200, 200]`; no decode exception.
- Same run: `test_context_bytes_unicode` sent 15 exact inputs (`Aster는`, `Asterの新作`, `新作Aster`, `asterisk`, NFC/NFD Café, full-width ASTER, `STRASSE`, `İstanbul`, `新는`, `not Aster`, `-Aster`, emoji, punctuation, BOM plus `a`). CR2 echoed every input exactly and the included item bytes plus 34-byte per-unanswered-item reserve stayed within 100. This checks the corrected context byte accounting, not the unchanged S07 matching implementation.
- Same run: `test_real_filesystem_failure` made the simulated model's first response-file save call `Path.write_bytes` on a real directory (`IsADirectoryError`, not an exception-only mock). Literal result: `real-filesystem-directory 200 None state interrupted repeat-status 200 calls 1 input Aster skincare`. The real answer/turn boundary retained the input and unknown state without a second model call. No changed conversation operation writes a filesystem save itself; durable conversation writes use PostgreSQL.
- `node --test tests/client/composer.test.mjs`: 17 passed, covering the correction event-pair matrix, exact resend waiting and leave intent, including IME/blank/byte-limit controls.
- Excluded from findings under the narrow round-2 correction scope: SQL changing two included member ordinals to the same valid ordinal, and SQL growing one prior question to 4,002 UTF-8 bytes. Both yield 400 `invalid_request` with `preparation_started_at` committed and state `preparing`. These shapes also reached `QuestionContext` after the commit before r1fix; they are not evidence that the corrected 16,384-byte total guard or damaged-time guard fails its stated binding rule. Literal observations are retained in the probe logs for audit, without an additional candidate.
- Source status after probing: `git status --short` empty. No full suite was run; the supplied check record and full-suite log were read.
