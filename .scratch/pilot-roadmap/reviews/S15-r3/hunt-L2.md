# L2 hostile-input hunt

Identity: `/Users/makinarocks/smi-h2/sources/review/34275e8a0c214b2a94772f05c4576b0d/tree`; HEAD `158498aa2c6cfebb90b416acd2b9688802bb00f5`; detached branch (empty `git branch --show-current`). Source was not modified. No live provider or full-suite run. Database token explicitly granted and subsequently released.

## S15-R3-L2-1 — Invalid stored context is validated after committing the permanent preparation claim

- Class: `hostile-input`; severity: **MINOR, synthetic-only**.
- File: `src/smi_assistant/conversations/store.py:380–387`, especially line 386; `_fix_context` lines 408–420; `src/smi_assistant/context.py:59–67`.
- Expected: contract Definitions, **Question context port**, and `docs/knowledge.md:358`: a wrong context shape raises `invalid_question_context` **before any row**. The context has at most ten items with ascending ordinals. AC5 and the conversation owner's local instructions establish damaged-context checks before writes; the byte-total guard implements this for oversized totals. Stored values are untrusted under the L2 brief. Shape validation should likewise precede the preparation/context writes.
- Actual: `_fix_context` checks individual ordinal ranges and the total byte size, writes the fixed members, then `prepare` commits `preparation_started_at`, `context_digest` and conversation activity. Only afterwards does it construct `QuestionContext`. An oversized member question, duplicate member ordinals, or eleven included members then gives HTTP 400 (reason null), but the permanent claim remains. A retry is 409 `conversation_turn_preparing`, with zero model calls. Even repairing the damaged stored context cannot make that turn prepare again.
- Input classification: **synthetic**. These malformed stored states require SQL tampering; the documented send producer cannot create them. This is not a claim about normal accepted contexts, and severity is capped at MINOR.
- All reproduced instances of this incomplete shape-validation class: (1) an included prior question of 4,001 bytes, with total context below 16,384; (2) two included members with `member_ordinal = 1`; (3) eleven included members with in-range ordinals, total context below 16,384. Each reaches the one post-commit constructor at line 386. A one-space stored member is a control and prepares normally.
- Not a repeat of R2 C4/C5/C7: the rows here are the new conversation/member tables, not query/publication/evidence JSON or question-removal times. No earlier accepted finding addresses these invalid context shapes.

Reproduction (probe source contains the SQL and real CC3/CR3 calls; no provider):

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -B -m pytest -q -s -p no:cacheprovider -c /dev/null --basetemp /Users/makinarocks/smi-h2/outputs/review/34275e8a0c214b2a94772f05c4576b0d/dispatches/S15-r3-review/l2-probes/tmp2 /Users/makinarocks/smi-h2/outputs/review/34275e8a0c214b2a94772f05c4576b0d/dispatches/S15-r3-review/l2-probes/test_l2_inputs.py
```

Literal relevant output:

```text
.stored_context_question 4001 CR3 200 CC3 (400, None, None) started False -> True retry (409, 'conversation_turn_preparing', None) model_calls 0
.stored_context_question 1 CR3 200 CC3 (200, None, 'partial') started False -> True retry (200, None, 'partial') model_calls 0
.duplicate_context_ordinal CC3 (400, None, None) started False -> True retry (409, 'conversation_turn_preparing', None) model_calls 0
.context_member_count11 CC3 (400, None, None) started True retry (409, 'conversation_turn_preparing', None) model_calls 0
```

## S15-R3-L2-2 — Damaged selected-support IDs abort every K1 read of the answer

- Class: `hostile-input`; severity: **MINOR, synthetic-only**; **PRE-EXISTING owner defect** (the baseline `KnowledgeAssistant.read` also directly indexes selected IDs).
- File: `src/smi_assistant/store.py:238,260`; new reachability through `src/smi_assistant/conversations/store.py:505–509` and `src/smi_review/conversation_reads.py:307–325`.
- Expected: AC8: CR3 answers 200 for every turn state, and the K1 unreadable-value/read contract represents damaged stored values without aborting the public read. An unreadable answer should make the turn unavailable/source-free. The stored-value trust rule of the assigned lens includes SQL-tampered values.
- Actual: after SQL sets `knowledge_answers.selected_support_ids` to an unknown but syntactically valid UUID, `usable` remains true because it validates only `input_support_ids`. The finding builder then raises `KeyError` on the selected ID. CR2, CR3 and CR4 all answer 503, rather than returning an unavailable/unreadable answer. One damaged answer prevents reading the entire CR2 page containing it.
- Input classification: **synthetic**. SQL can store the value but the validated model-output producer cannot produce it; capped at MINOR.
- All instances in the S15 interface: CR2 conversation log (state calculation), CR3 turn sources, CR4 standalone answer; all share the selected-ID indexing in `KnowledgeAssistant.read`.
- New evidence relative to known R2 C4: this corrupts the answer's typed UUID array `knowledge_answers.selected_support_ids`, not any query, publication or evidence row covered by that decided claim. Nevertheless, the underlying owner indexing is pre-existing and must remain tagged as such.

Reproduction: same probe command above, `test_stored_selected_id`; the concrete tamper is:

```sql
UPDATE knowledge_answers
SET selected_support_ids = ARRAY['00000000-0000-0000-0000-000000000000']::uuid[]
WHERE id = %s;
```

Literal output:

```text
.stored_selected_id CR2 (503, None, None) CR3 (503, None, None) CR4 (503, None, None)
```

## Other probes and limits

- All required neutral inputs, harness REVIEW and edge-case catalog read; corrections inspected first, then whole-range owner/parser changes.
- Focused Node command: `node --test tests/client/composer.test.mjs tests/client/conversations.test.mjs`; **76 tests passed**, zero failures. Includes R1 leave/exact-resend and R2 C1/C2/C3/C6 coverage, non-active threads, stale CR2, conflict choices, and late AR3 responses/returning turns.
- Additional model run: `node tests/client/composer-check.mjs --inputs 2 --sends 1 --bsaves 1 --lost 1 --leaves 0 --pages 0 --polls 1 --acts 1`.

```text
{"budget":{"inputs":2,"sends":1,"bsaves":1,"lost":1,"leaves":0,"pages":0,"polls":1,"acts":1},"states":33501,"violations":{}}
```

- Real SQL probe run `review-20261216125632-29508`: **9 passed**, two configuration/unknown-mark warnings. Log: `/Users/makinarocks/smi-h2/outputs/review/34275e8a0c214b2a94772f05c4576b0d/runs/review-20261216125632-29508/stdout.log`.
- 17 byte-identical HTTP turn round trips: CJK/Latin in each direction, fragments, NFC/NFD, full-width forms, case-folding examples, one-character CJK/particle, punctuation, emoji, exclusion/negation text, and `a` plus FEFF. Nine invalid text cases refused (empty, blank classes, NUL, escaped lone surrogate, multibyte oversize).
- SQL-tampered `configuration.model_version`, `.scope_digest` and `.context_digest` with positive/negative 5,000-digit integers, 4,300-digit control, positive/negative `10**400`, `1e400`, depth 10,000 and depth 5,000, list/object/null/boolean: all CR3/CR4 reads 200 with equal projected fields (36 cases).
- Parser-only probe `l2-probes/parser_probe.py`: abbreviated `--lim`, zero, 10,001, 5,000-digit integer and full-width integer each exit 2 with `{"status": "failed", "code": "invalid_arguments"}`; controls 1 and 10,000 accepted. No DB connection.
- No filesystem-save failure probe: the changed conversation/context/answer and expiry paths save state through PostgreSQL, and contain no file creation/write operation (`git grep` for `write_text|write_bytes|mkdir|open(` in these owners returned no matches). A filesystem-write mock would not exercise such a path. No filesystem permissions or PostgreSQL server files were changed.
- Initial exploratory probe run had two probe defects (surrogate encoded by the test helper before transport, and a missing UUID-array cast); both were corrected in the external probe and rerun. Those are not product findings.
