# S15 round 2 — accepted-correction verifier

Source: `/Users/makinarocks/smi-h2/sources/review/119ac075ccb14310be2238828b2ab0aa/tree`, HEAD `86a5c8de3c1a6cfcdf0aa7c3b894f0eeffc7dc1b`. Correction comparison: `git diff 0c57794b..HEAD -- docs src tests`; no source edits or source caches. Final `git status --short` printed nothing. No other agent's output was read.

Read the nine staged `inputs/*` files in full, harness `REVIEW.md`, edge-case catalog and applicable root/assistant/conversation/review/client/test-client AGENTS. The staged full-suite record is evidence only: 6,595 passed, one npm/network-dependent failure; check record is valid, exit 1 at the approved guard, test stages not run. No full suite was run here.

## Dispositions

Original severity below preserves the accepted table's tally and Validator columns; it is not a new severity vote.

| Accepted item | Original tally / Validator | Verification |
|---|---|---|
| C1 leave during draft save | BLOCKER / MAJOR | FIXED |
| C2 exact resend during draft save | MAJOR / MAJOR | FIXED |
| C3 included context reclassification | MAJOR / MINOR | FIXED |
| C4 damaged stored values on K1 paths | MINOR / MINOR | PARTIAL — one same-class MINOR candidate below |
| C5 expiry limit documentation | MINOR / MINOR | FIXED |
| C6 immutable query-scope documentation | MINOR / MINOR | FIXED |

## C1 — FIXED

Binding: AC13, AC14, S15-G20 and accepted C1. `composer.mjs:220–229` retains the leave intent while either a draft save or send is in flight, upgrades thread leave to page leave, and never starts a parallel save. `draftSaved` (`178–186`) starts precisely one latest-text save at the returned version when needed; equal text produces none. `draftConflict` (`188–191`) drops the intent and stops autosaves; `draftFailed` (`193–199`) permits a different latest text after leave but does not retry the same failed text. `unlocked` (`124–126`) handles both send failure and head conflict. Length/conflict guards remain in `canSave` (`80–81`).

The screen forwards results after `close()` (`conversations.mjs:189–194,223–230`); `dispatch` avoids DOM sync after close (`156`), and `perform` permits only save/send effects after close (`160–162`), hence no late timer or read. The follow-up CC5 uses page-leave keepalive. The explicit browser-destruction limitation remains documented and is permitted by the accepted decision.

Coverage: reducer `tests/client/composer.test.mjs:242,370` includes successful/failed saves, unchanged/new/oversized text, both leaves, two leaves, send, retry, conflict and send-loss pairs; screen `tests/client/conversations.test.mjs:1136` exercises held CC5 with thread switch, pagehide, hidden visibility, navigation link and close. Their equal-text/conflict controls remain. AC14, `docs/local-review.md:721` and `src/smi_review/static/client/AGENTS.md` state the leave intent and known limit. Focused Node run passed (below).

## C2 — FIXED

Binding: AC4, AC14, E89, E90 and accepted C2. `composer.mjs:101–104` queues an exact retry behind a save, storing the original command; `release` (`112–115`) releases it unchanged. The original request ID, input, expected head and draft version are preserved. `sendAccepted` (`152–163`) compares the sent draft version with the known version: when the server could not have cleared that saved text, one CC5 clears it at the known version. Normal draft-conflict handling prevents overwriting another tab. Receipt handling empties/unlocks the box.

Coverage: reducer `composer.test.mjs:256,370` proves the unchanged body, wait, held/finished save, no-save control, failed-save/conflict/leave pairs and final draft; screen `conversations.test.mjs:1194` checks both held and finished saves and the no-save control with a version-aware stub. AC14 and the client AGENTS paragraph carry the changed exact-retry rule. Focused Node run passed.

## C3 — FIXED

Binding: S15-R1-C3, AC5, E14, E98, E99, E111. `conversations/model.py:30–32,160–181` reserves 34 bytes when the answer ID is null, the maximum increase from canonical `null` (4 bytes) to quoted UUID (38 bytes). `select_context` admits equality, applies counted bytes newest first, continues after an oversized member and leaves outside-window turns outside. Member storage retains current item bytes (`store.py:347–350`). A present UUID requires no further reserve.

`store.py:398–427` fixes IDs/item bytes without reapplying the configured byte bound; included members change only to cancelled, omitted rows are excluded from the update, and items are sorted by ordinal. An actual total above the 16,384-byte port is refused before any update. The same items produce `context_digest` (`381–382`) and `QuestionContext` for ask. `context.py:38–85` shares canonical bytes/digest. `smi_assistant/store.py:87–96,141–142` binds the digest/configuration/model input and checks the 131,072-byte model input before dispatch; the route bound also yields the named blocked reason.

Contract definitions now distinguish item/count bytes. E14 states counted 120/item 86, two included at 240 under 300 and equality at 240. E99 states counted 120/400/120 with included total 240; E98 retains cancellation-only preparation and the bounded remaining total. The AC5 preparation rule and `docs/knowledge.md:396–398`, conversation AGENTS `23–24` agree.

Coverage: `tests/test_conversations.py:260,300,319,340,366,387,405,419` tests E14/E98/E99, below/equal reserve boundary, already-present IDs, two growing IDs, no second configured bound, full-window preparation, no-write port refusal, digest and actual model input. These tests passed in the focused Python run. No residual accepted C3 failure found.

## C4 — PARTIAL

The requested immediate corrections work. `smi_assistant/store.py:27–40,225–228,251–262` marks damaged answer timestamps and treats any non-null damaged question-removal time as removed. CR3/CR4 project damaged answer dates as the K1 unreadable marker (`conversation_reads.py:286–287`). Answer-question removal avoids decoding the stored timestamp (`store.py:182–189`). Context send and preparation use guarded cancellation reads and reject damaged values before writes (`conversations/store.py:332–337,406–412`). Tests at `test_conversation_unreadable.py:129,152,169,181` passed, including no-row-change/no-model assertions. The prior conversation/draft/turn time guards and integer read bounds are retained. The OUT probe also tested answer times with negative infinity and UTC conversion overflows beyond the committed cases; all CR2/CR3/CR4 responses were 200.

### Candidate S15-R2-verify-r1-1 — unguarded downstream stored-value loaders still abort K1 reads

**Class:** C3.7 hostile-input; **severity:** MINOR (PARTIAL of accepted C4, original MINOR). **Input:** synthetic SQL damage only, not ordinary user input. This is the accepted stored-value class, not a new reachable-input MAJOR.

**Expected:** contract K1 unreadable definition, AC8, E26/E108 and catalog C3.7 require a damaged decoded field to yield a readable K1 response/unreadable value or a named error; never an unhandled driver/loader failure with 503. K1 must include loaders reached through an existing owner, not just its immediate answer row.

**Actual:** the new adapters are registered on one answer cursor only (`smi_assistant/store.py:225–228`). The same method then calls `KnowledgeQueries.read/statuses` on the original connection (`232–233`). Downstream `SELECT *` decodes the query, publication and evidence values without those adapters. Every failure below makes CR2, CR3 and CR4 return `503 unavailable`, reason null.

Observed instances at HEAD:

| Loader and precise code | Stored field(s) reproduced | Damage that produces 503 on all three reads |
|---|---|---|
| `src/smi_knowledge/queries/store.py:139` | `knowledge_query_results.queried_at` | infinity, negative infinity, year 10000, both documented UTC boundary overflows |
| same loader | `query_scope`, `coverage`, `unknowns` | each with a 5,000-digit JSON integer; deep 10,000 nesting also fails for `query_scope` and `unknowns` |
| `src/smi_knowledge/queries/store.py:144,160` | `knowledge_query_members.versions` | 5,000-digit integer; nesting depth 10,000 |
| `src/smi_knowledge/publications/store.py:198` | `knowledge_publications.published_at`, `coverage` | timestamp infinity/year 10000; coverage 5,000-digit integer |
| `src/smi_ingestion/support/reader.py:373–377` | `source_observations.captured_at`, `source_as_of`, `ingested_at`; `derivations.created_at` | timestamp infinity/year 10000 in each column |
| `src/smi_ingestion/support/reader.py:352,373` | source `policy`, `coverage` | 5,000-digit integer and nesting depth 10,000 in each column |

The broader scan also retained non-failing controls: answer-row times above; `1e400` nested in query_scope/coverage/versions returned 200 in the chosen fields, and deep query/publication coverage returned 200. These controls are not claimed to test every possible field shape. No extra candidate is raised for them. The committed C4 test's local `TURN_STATES` list contains `failed` rather than `invalid` (`test_conversation_unreadable.py:117`), but its real `complete` state passes and this does not invalidate the production reproduction.

**Reproduction:** executable probe file `verify_r1_probe.py` in this OUT directory. It imports the repository's public producer fixtures, creates isolated PostgreSQL schemas, produces the conversation/answer normally, tampers one stored field at a time and reads actual CR2/CR3/CR4 routes. It restores fields between cases; source code is unchanged. Its diagnostic tests intentionally print outcomes rather than asserting the expected no-503 condition.

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -q -s /Users/makinarocks/smi-h2/outputs/review/119ac075ccb14310be2238828b2ab0aa/dispatches/S15-r2-review/verify_r1_probe.py
```

Literal excerpts (`[CR2, CR3, CR4]`; each value is `[HTTP status, error.code, error.reason]`):

```text
C4_TIME knowledge_answers recorded_at infinity [[200, None, None], [200, None, None], [200, None, None]]
C4_TIME knowledge_query_results queried_at infinity [[503, 'unavailable', None], [503, 'unavailable', None], [503, 'unavailable', None]]
C4_SIBLING_TIME knowledge_publications published_at infinity [[503, 'unavailable', None], [503, 'unavailable', None], [503, 'unavailable', None]]
C4_SIBLING_TIME source_observations captured_at infinity [[503, 'unavailable', None], [503, 'unavailable', None], [503, 'unavailable', None]]
C4_SIBLING_TIME derivations created_at infinity [[503, 'unavailable', None], [503, 'unavailable', None], [503, 'unavailable', None]]
C4_SIBLING_JSON knowledge_query_results coverage integer5000 [[503, 'unavailable', None], [503, 'unavailable', None], [503, 'unavailable', None]]
C4_SIBLING_JSON knowledge_query_members versions depth10000 [[503, 'unavailable', None], [503, 'unavailable', None], [503, 'unavailable', None]]
C4_SIBLING_JSON source_observations policy depth10000 [[503, 'unavailable', None], [503, 'unavailable', None], [503, 'unavailable', None]]
2 passed, 1 warning in 7.98s
```

Full literal matrix: `verify-r1-probe-full.log`. Wrapper output: `verify-r1-probe.log`. Managed run `review-20261216083053-37220`, source SHA equals pinned HEAD. Earlier narrower probe `review-20261216082943-36527` also reproduced query timestamp failures. No provider calls.

## C5 — FIXED

`docs/development.md:448` and `Conversations.expire` docstring (`store.py:217–222`) now say N conversations, N drafts and N orphan answers, and explicitly say `answers` can exceed N because removed conversations contribute all their turn answers. The expiry implementation/counts are unchanged. `docs/knowledge.md:438` also names the third bounded set as answers with no turn, rather than bounding the total answer count. AC10 already specifies the three sets and the aggregate `answers` definition.

`test_conversation_docs.py:63` pins both corrected texts; `test_conversation_retention.py:135` proves the literal `{'conversations': 1, 'drafts': 0, 'answers': 2}` with limit 1. Both passed in the focused run.

## C6 — FIXED

ADR 0024 Scope and retry (`docs/adr/0024-governed-literal-retrieval.md:35–45`) states the exception without changing the decision/status: deletion/expiry blanks exactly `query_scope.text` and `logical_terms`, keeping other pins, members and scope digest, with the question-removal link. The data model's remaining immutable-scope statement (`docs/data-model.md:2119`) carries the same exception/link; the preceding paragraph no longer calls that scope immutable. `docs/knowledge.md:334,372–374`, data model `1618`, and query AGENTS `3,40` agree. AC10/E79 retain the same operational contract. `test_conversation_docs.py:81` passed.

All authorized document/AGENTS searches used `git grep`, including `docs/`, `implementation-roadmap/`, README, GLOSSARY and tracked source AGENTS. Searches covered expiry command/limit/count terms, immutable/query-scope statements and question-word removal. Unrelated immutable cost/task scopes were checked and excluded by owner. Planning snapshots are explicitly permitted by the staged decided file. The full broad search is retained as `verify-r1-doc-grep.log`; no remaining contradictory active expiry-count or query-word-removal statement was found.

## Verification commands and literal results

```sh
node --test tests/client/composer.test.mjs tests/client/conversations.test.mjs
```

`verify-r1-node.log`:

```text
ℹ tests 59
ℹ suites 0
ℹ pass 59
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
ℹ duration_ms 13754.647708
```

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -q tests/test_conversation_unreadable.py tests/test_conversations.py tests/test_conversation_retention.py tests/test_conversation_docs.py
```

`verify-r1-python.log`, managed run `review-20261216082818-35708`, exit 0:

```text
........................................................................ [ 97%]
..                                                                       [100%]
74 passed in 66.88s (0:01:06)
```

DB runs were serial and the review lead was informed before/after the verification sequence. DB slot released; no test remains running. The synthetic probe's warning concerns an unknown `clock_sensitive` mark when importing a fixture from an OUT test file; it did not skip or xfail any case.
