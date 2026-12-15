# S15-R1-L2-1 — Leaving during a draft save drops the newest text

- Class: `hostile-input` (input/event composition; also C6.10).
- Severity: **BLOCKER** — loss of user draft text; AC14 and S15-G20 fail.
- Input classification: **real**. A user types again while an ordinary draft POST is pending, then changes threads or leaves. The probe runs the actual screen, composer reducer, API client and freshness code with a delayed valid save receipt and the repository DOM/clock test harness; it does not replace the reducer or screen.
- Location: `src/smi_review/static/client/composer.mjs:200`; also `:165–168`, `src/smi_review/static/client/conversations.mjs:216`.
- Expected: contract AC14 says that the newest text wins, at most one save is in flight, and `threadLeave`/`pageLeave` save at once. AC13 / S15-G20 require the leave save for navigation, pagehide and visibility hidden, with `keepalive: true` for page leave. A completed older save must not strand newer changed text.
- Actual: `canSave` is false while `saving` is set. Leave therefore only cancels the newer text's scheduled save, without recording a pending leave save. When the older request completes, `draftSaved` sees `due: false` and emits no save or timer. On `close`, the screen additionally discards the completion. Only `first draft` reaches CC5; `newest 초안` never does. A subsequent page load can recover only the older saved draft.
- All instances found: thread switch (`threadLeave`); pagehide; visibilitychange to hidden; navigation-link click; screen close (`pageLeave`). All five share the reducer branch. The latter four also fail to send a keepalive save for the newest text.

Reproduction (the probe file contains the full setup and sequence):

```sh
node /Users/makinarocks/smi-h2/outputs/review/c8712ee104a64f9db92f61ca3461c9fc/dispatches/S15-r1-review/probes-L2/draft_leave.mjs
```

Literal output:

```text
{"leave":"thread switch","after":"first save resolved + 5000ms","saves":[{"text":"first draft","keepalive":false}]}
{"leave":"pagehide","after":"first save resolved + 5000ms","saves":[{"text":"first draft","keepalive":false}]}
{"leave":"visibility hidden","after":"first save resolved + 5000ms","saves":[{"text":"first draft","keepalive":false}]}
{"leave":"navigation click","after":"first save resolved + 5000ms","saves":[{"text":"first draft","keepalive":false}]}
{"leave":"close","after":"first save resolved + 5000ms","saves":[{"text":"first draft","keepalive":false}]}
```

# S15-R1-L2-2 — Unguarded stored times still abort the new K1 read paths

- Class: `hostile-input` (C3.7).
- Severity: **MINOR** (synthetic-only tampering).
- Input classification: **synthetic**. Conversations, turns and answers are first created through the real public operations with the simulated model; SQL then changes one stored timestamp. PostgreSQL accepts these timestamps, but no normal documented writer produces them.
- Location: `src/smi_assistant/store.py:208` (`SELECT *` decodes every answer timestamp); new consumers `src/smi_assistant/conversations/store.py:493` and `:656`.
- Expected: contract definition “K1 unreadable value” explicitly covers stored `infinity` / year 10000 times with `{state: "unreadable", code: "k1_value_unreadable"}`. AC8 requires CR3 200 for each turn state; the turn-state definition maps an unreadable answer to `unavailable`. A damaged answer should not make the whole log and both answer reads unavailable at the driver boundary.
- Actual: `marked_loads` protects JSON only. A damaged timestamp raises `psycopg.DataError` while fetching the answer, before projection can return an unreadable value. CR2, CR3 and CR4 all return HTTP 503. This includes the **new S15 `question_removed_at` column**, although readers need only its null/non-null state. `_answer` catches only `EvidenceError`.
- All instances found: `knowledge_answers.recorded_at`, `finished_at`, and `question_removed_at`, each with `infinity` and `10000-01-01 00:00+00`, through CR2, CR3 and CR4. The same raw-time decoding class also remains in the new context loaders: `src/smi_assistant/conversations/store.py:329` and `:392` select a prior turn's `cancelled_at` without the guard used by the turn reader. With SQL `cancelled_at = 'infinity'`, that turn's CR3 returns the unreadable marker, while a subsequent send and a dependent prepare return generic 503.

Reproduction commands actually run (one managed command at a time):

```sh
OUT=/Users/makinarocks/smi-h2/outputs/review/c8712ee104a64f9db92f61ca3461c9fc/dispatches/S15-r1-review
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 python -B -m pytest -s -q -p no:cacheprovider --basetemp "$OUT/probes-L2/tmp" "$OUT/probes-L2/test_l2_hostile.py"
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 python -B -m pytest -s -q -p no:cacheprovider --basetemp "$OUT/probes-L2/tmp-final" "$OUT/probes-L2/test_l2_hostile.py::test_answer_all_stored_times" "$OUT/probes-L2/test_l2_hostile.py::test_real_filesystem_failure_at_preparation_boundary"
```

The first command ran before the final two tests were added (2 passed). The second ran those two added tests (2 passed). These are observational probes; their exit status does not mean the printed behavior meets the contract. Full literal logs are `probes-L2/hostile.log` and `probes-L2/stored_times_and_fs.log`.

Literal output from the real read paths:

```text
all-answer-time recorded_at infinity CR2/CR3/CR4 [503, 503, 503]
owner exception recorded_at DataError timestamp too large (after year 10K): 'infinity'
all-answer-time recorded_at 10000-01-01 00:00+00 CR2/CR3/CR4 [503, 503, 503]
owner exception recorded_at DataError timestamp too large (after year 10K): '10000-01-01 00:00:00+00'
all-answer-time finished_at infinity CR2/CR3/CR4 [503, 503, 503]
owner exception finished_at DataError timestamp too large (after year 10K): 'infinity'
all-answer-time finished_at 10000-01-01 00:00+00 CR2/CR3/CR4 [503, 503, 503]
owner exception finished_at DataError timestamp too large (after year 10K): '10000-01-01 00:00:00+00'
all-answer-time question_removed_at infinity CR2/CR3/CR4 [503, 503, 503]
owner exception question_removed_at DataError timestamp too large (after year 10K): 'infinity'
all-answer-time question_removed_at 10000-01-01 00:00+00 CR2/CR3/CR4 [503, 503, 503]
owner exception question_removed_at DataError timestamp too large (after year 10K): '10000-01-01 00:00:00+00'
turn time cancelled_at CR3 200 {'state': 'unreadable', 'code': 'k1_value_unreadable'}
send with prior cancelled_at=infinity: {"status": 503, "result": {"code": "unavailable", "phase": "command", "retry_kind": "unknown-external-response", "next_action": "inspect", "reason": null}}
prepare with member cancelled_at=infinity: {"status": 503, "result": {"code": "unavailable", "phase": "command", "retry_kind": "unknown-external-response", "next_action": "inspect", "reason": null}}
```

No finding above repeats a decided finding.

## Other probes and limits

- SQL tamper probes exercised both answer JSON fields (`configuration`, `usage`) through CR2/CR3/CR4 with signed 5,000/4,300-digit integers, signed `10**400`, `1e400`, nesting 5,000/10,000, boolean, string and object values. All returned 200; no candidate from those probes.
- Real K1 input probes covered blank Unicode characters, U+0000, a lone surrogate, mixed CJK/Latin, NFC/NFD, full-width text, casefold examples, negation spellings, emoji, 4,000 U+0001 characters, oversized CJK text, huge integers and deep JSON. Boundary statuses are in `hostile.log`.
- `non_db.py` / `non_db.log` cover the installed matcher in both directions (CJK whole words and longer-word fragments, accents, NFC/NFD, width and casefold), and the new CLI's abbreviated flag, zero, over-bound and 5,000-digit limit refusals. Matching behavior outside the changed range was not promoted into a finding.
- A first-save failure probe used an actual `Path.write_text` to an existing directory at the pre-answer `ask` boundary, producing a real filesystem error rather than a named-exception mock. CC3 returned the documented 503; the input remained, state was `preparing`, and retry returned 409 `conversation_turn_preparing`. This verifies that preparation boundary. It does **not** verify a failure of PostgreSQL's own first storage write; the changed persistence is SQL and the managed database filesystem was not altered.
- No full suite or live provider was run. The staged check record and full-suite log were read. Source files were not edited; tracked status stayed clean.
